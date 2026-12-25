"""Biến file cảnh JSON (docs/anime3d.md) thành phim vẽ được: xếp động tác lên đồng hồ truyện, tự tính khoảng cách để đòn chạm,
tự đặt máy quay cho đủ người trong khung, rồi sinh bụi, tia lửa, khung chớp, rung máy và tiếng theo từng cú đòn.

Có ba thứ thời gian: giây phim (`at` trong file cảnh), khung phim, và giây truyện (chậm lại khi quay chậm, khựng lúc trúng đòn).
Mọi lỗi mà chỉ dàn cảnh mới thấy (hụt tầm, hai việc đè nhau, chạy xuyên người, bị che) nằm trong `Film.problems`.
"""

import json
import math
import os

import numpy as np

import fx
import giant
import human
import moves
import shade
import stage
from engine import Cam, Rz, Scene, eul, nrm
from render import FPS, shake
from rig import cloth, ease

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'catalog.json'), encoding='utf-8') as _f:
    CATALOG = json.load(_f)

HUMAN_GAP = 0.12  # nửa bề dày thân người nơi vũ khí chạm
GIANT_GAP = 0.50
WEAPON_REACH = {'staff': human.STAFF_HALF, 'sword': human.SWORD_TIP}
SKINS = {
    'wanderer': {},
    'swordsman': {
        'tunic': ((0.20, 0.23, 0.42), (0.86, 0.84, 0.78)),
        'trousers': ((0.12, 0.12, 0.17), None),
        'accent': ((0.62, 0.64, 0.70), None),
        'hair': ((0.09, 0.09, 0.13), None),
        'wrap': ((0.24, 0.22, 0.26), None),
        'blade': ((0.86, 0.92, 1.0), None),
        'guard': ((0.78, 0.60, 0.26), None),
    },
    'swordsman-red': {
        'tunic': ((0.50, 0.11, 0.12), (0.90, 0.80, 0.62)),
        'trousers': ((0.15, 0.10, 0.11), None),
        'accent': ((0.86, 0.66, 0.28), None),
        'hair': ((0.09, 0.09, 0.13), None),
        'wrap': ((0.26, 0.18, 0.18), None),
        'blade': ((0.86, 0.92, 1.0), None),
        'guard': ((0.78, 0.60, 0.26), None),
    },
}
KIND = {
    'skin': shade.SKIN,
    'face': shade.FACE,
    'hair': shade.HAIR,
    'tunic': shade.TUNIC,
    'trousers': shade.TROU,
    'accent': shade.RED,
    'hat': shade.HAT,
    'wrap': shade.WRAP,
    'blade': shade.STAFF,
    'guard': shade.STAFF,
}
LIGHTS = {
    # màu sáng chính, sương, độ ướt sân, cỡ mặt trăng
    'night': ((1.0, 1.02, 1.05), (0.22, 0.42, 0.52), 1.0, 0.19),
    'dusk': ((1.22, 0.98, 0.78), (0.62, 0.36, 0.34), 0.7, 0.23),
}
CAMERA = {
    # góc nâng (độ), góc mở, phần khung dành cho người
    'wide': (7, 50, 0.84),
    'low': (-9, 60, 0.86),
    'profile': (5, 46, 0.84),
    'medium': (3, 40, 0.86),
    'close': (2, 30, 0.80),
    'high': (38, 48, 0.84),
    'over': (0, 50, 0.90),
}
SIDE = {'front': (0, -1), 'back': (0, 1), 'left': (-1, -0.3), 'right': (1, -0.3)}


def bearing(d):
    """Góc xoay để mặt (+y) nhìn theo hướng d."""
    return math.degrees(math.atan2(-d[0], d[1]))


def wrap(a):
    return (a + 180) % 360 - 180


class Seg:
    """Một động tác của một người, từ giây truyện t0."""

    def __init__(self, do, t0, dur, origin, yaw, prev, **p):
        self.do, self.t0, self.dur, self.prev, self.p = do, t0, dur, prev, p
        self.origin, self.yaw = np.asarray(origin, float), yaw
        self.end = p.pop('end', moves.END.get(do, (0, 0)))
        self.push = p.pop('push', 0.0)
        self.hit = p.get('hit')

    def slide(self, t):
        """Lướt thêm về phía trước để đòn chạm đúng tầm."""
        return self.push * ease((t - self.hit * 0.35) / (self.hit * 0.65), 's') if self.push else 0.0

    def place(self, t, end=None):
        """Chỗ đứng trên sân ở giây t của động tác."""
        e = np.asarray(self.end if end is None else end, float)
        q = ease(t / self.dur, 's') if self.dur > 0 else 1.0
        R = Rz(self.yaw)[:2, :2]
        return self.origin + R @ (e * q + [0, self.slide(min(t, self.dur))])

    def local(self, t):
        """Kênh của động tác ở giây t, chưa đổi ra toạ độ sân; bàn chân kèm hai đầu khoá để nội suy đúng hệ."""
        do, p = self.do, self.p
        t = min(t, self.dur)
        if do in ('walk', 'run'):
            return moves.gait(t, self.dur, p['dist'], do == 'run')
        if do == 'dodge':
            return moves.dodge(t, p['side'])
        if do == 'leap':
            return moves.jump(moves.LEAP, t, p['times'], self.end, None, p['apex'])
        if do == 'leap-strike':
            return moves.jump(moves.LEAP_STRIKE, t, p['times'], self.end, p['hips'], p['apex'])
        K = moves.HUMAN[do]
        ch = {n: K.v(n, t) for n in K.c if n not in ('fR', 'fL')}
        for n in ('fR', 'fL'):
            ch[n] = K.seg(n, t)
        return ch


class Actor:
    def __init__(self, spec, n, table):
        self.id, self.cast = spec['id'], spec['cast']
        info = CATALOG['cast'][self.cast]
        self.kind, self.weapon = info['kind'], info['weapon']
        self.lid = 3000 + 100 * n if self.kind == 'human' else 200
        self.span = (self.lid, self.lid + (100 if self.kind == 'human' else 110))
        self.segs = []
        self.gone = None  # giây truyện mà người đá vỡ
        self.facing = None  # id hoặc điểm mà người này đang nhìn khi đứng yên
        if self.kind == 'human':
            skin = SKINS[self.cast]
            self.mats = {}
            for part, kind in KIND.items():
                rgb, trim = skin.get(part, (None, None))
                self.mats[part] = table.add(kind, rgb, trim or shade.TRIM)
            self.staff = table.add(shade.STAFF)

    # ---- vị trí và tư thế
    def seg(self, t):
        for s in reversed(self.segs):
            if s.t0 <= t + 1e-9:
                return s
        return self.segs[0]

    def root(self, t):
        s = self.seg(t)
        return s.place(t - s.t0)

    def turn(self, s, t, world):
        """Khi đã xong việc: xoay dần theo đối thủ. Trả về (góc thêm, tâm xoay)."""
        rest = t - s.t0 - s.dur
        if rest <= 0 or self.facing is None or s.do in ('down', 'kneel', 'tip-hat', 'cracking'):
            return 0.0
        here = s.place(s.dur)
        aim = world(self.facing, t) - here
        if np.linalg.norm(aim) < 0.3:
            return 0.0
        return wrap(bearing(aim) - s.yaw) * ease(rest / 0.45, 's')

    def state(self, t, world):
        s = self.seg(t)
        now = self.human_state(s, t, world) if self.kind == 'human' else self.giant_state(s, t, world)
        tb = 0.13 if self.kind == 'human' else 0.28
        if s.prev is not None and t - s.t0 < tb:
            q = ease((t - s.t0) / tb, 's')
            out = {}
            for n, b in now.items():
                a = s.prev[n]
                if n in ('e', 'R') and np.ndim(b):
                    a = b - np.array([wrap(b[0] - a[0]), b[1] - a[1], b[2] - a[2]])
                out[n] = b if n == 'ex' else a * (1 - q) + b * q
            return out
        return now

    def human_state(self, s, t, world):
        tau = t - s.t0
        ch = s.local(tau)
        extra = self.turn(s, t, world)
        here = s.place(s.dur) if extra else None
        yaw = s.yaw + extra
        M = Rz(yaw)
        base = np.array([*s.origin, 0.0])
        fwd = np.array([0, s.slide(min(tau, s.dur)), 0])

        def ground(v):
            v = np.asarray(v, float) + fwd
            if not extra:
                return base + M @ v
            c = np.array([*here, 0.0])
            return c + M @ (Rz(s.yaw).T @ (base + Rz(s.yaw) @ v - c))

        idle = max(0.0, tau - s.dur)
        P = ground(ch['P'])
        e = np.array(ch['R'], float) + [yaw, 0, 0]
        if s.do not in ('down',):
            breath = math.sin(t * 3.1 + self.lid)
            k = ease(idle / 0.4, 's')
            P = P + [0, 0, 0.008 * breath * k]
            ch['C'] = ch['C'] + np.array([0, 1.2 * breath * k, 0])
        if self.weapon == 'sword':
            if s.do in ('guard', 'stand') or idle > 0:
                if s.do not in ('down', 'kneel', 'stand', 'challenge', 'block', 'tip-hat'):
                    k = ease(idle / 0.35, 's') if s.dur else 1.0
                    for n, v in moves.SWORD_GUARD.items():
                        ch[n] = ch[n] * (1 - k) + np.asarray(v, float) * k
            if s.do == 'block':
                k = ease(tau / 0.14, 'o')
                for n, v in moves.SWORD_BLOCK.items():
                    ch[n] = moves.guard()[n] * np.array(1 - k) + np.asarray(v, float) * k
        R = eul(e)
        feet = {}
        for n in ('fR', 'fL'):
            v = ch[n]
            a, b, q = v if isinstance(v, tuple) else (v, v, 0.0)
            spot = lambda w: P + R @ np.asarray(w[:3], float) if w[3] > 0.5 else ground(w[:3])
            A = spot(a) * (1 - q) + spot(b) * q
            if extra:  # nhấc chân khi xoay tại chỗ, không trượt
                w = idle / 0.45 + (0.25 if n == 'fL' else 0)
                A[2] += 0.10 * min(1, abs(extra) / 40) * max(0, math.sin(math.pi * min(1, w)))
            feet[n] = np.array([*A, a[3] * (1 - q) + b[3] * q])
        ex = ch['ex'] if np.ndim(ch['ex']) == 0 else ch['ex'][0]
        keep = {n: np.asarray(ch[n], float) for n in ('C', 'N', 'rh', 'sd', 'gR', 'lg', 'gap', 'hL', 'brim')}
        return {'P': P, 'e': e, **keep, 'fR': feet['fR'], 'fL': feet['fL'], 'ex': float(round(float(ex)))}

    def solve(self, st):
        """Trạng thái -> mọi khớp xương."""
        sd = nrm(st['sd'])
        sword = self.weapon == 'sword'
        gR = 0.0 if sword else float(st['gR'])
        gap = -0.10 if sword else float(st['gap'])
        lg = float(st['lg'])
        free = st['P'] + eul(st['e']) @ st['hL']
        left = lambda sc, d: (sc + d * (gR + gap)) * lg + free * (1 - lg)
        feet = {n: (st['f' + n][:3], float(st['f' + n][3]), None) for n in 'RL'}
        grip = lg > 0.6
        return human.solve(
            st['P'], st['e'], st['C'], st['N'], st['rh'] - sd * gR, sd, gR, left, grip, feet,
            int(st['ex']), float(st['brim']), float(st['brim']) > 0.6, snap=True,
        )  # fmt: skip

    def tip(self, d):
        return d['WR'] + d['sd'] * WEAPON_REACH['sword'] if self.weapon == 'sword' else d['sc'] + d['sd'] * human.STAFF_HALF

    def giant_state(self, s, t, world):
        tau = t - s.t0
        if s.do == 'walk':
            ch = moves.g_gait(min(tau, s.dur), s.dur, s.p['dist'])
        else:
            K = moves.GIANT[s.do]
            ch = {}
            for n in K.c:
                a, b, q = K.seg(n, min(tau, s.dur))
                a, b = (s.p['aim'] if isinstance(v, str) else np.asarray(v, float) for v in (a, b))
                ch[n] = a * (1 - q) + b * q
        extra = self.turn(s, t, world)
        yaw = s.yaw + extra
        M0, M = Rz(s.yaw), Rz(yaw)
        base = np.array([*s.origin, 0.0])
        here = np.array([*s.place(s.dur), 0.0])

        def ground(v):
            w = base + M0 @ np.asarray(v, float)
            return here + M @ (M0.T @ (w - here)) if extra else w

        idle = max(0.0, tau - s.dur)
        k = ease(idle / 0.5, 's')
        sway = math.sin(t * 1.9)
        out = {n: ground(ch[n]) for n in ('P', 'hL', 'hR', 'fL', 'fR')}
        out['P'] = out['P'] + [0, 0, 0.03 * sway * k]
        out['hL'] = out['hL'] + [0, 0, 0.05 * sway * k]
        out['hR'] = out['hR'] + [0, 0, 0.05 * math.sin(t * 1.9 + 0.7) * k]
        if s.do == 'cracking':
            out['P'] = out['P'] + np.array([math.sin(t * 71), math.cos(t * 83), math.sin(t * 97)]) * 0.015
        out['R'] = np.asarray(ch['R'], float) + [yaw, 0, 0]
        out['C'] = np.asarray(ch['C'], float) + [0, 1.5 * sway * k, 0]
        out['N'], out['cu'] = np.asarray(ch['N'], float), np.asarray(ch['cu'], float)
        return out


def _strike_reach(weapon):
    """Đầu vũ khí vươn xa bao nhiêu mét về trước lúc đòn chạm, đo trên chính tư thế của từng đòn."""
    table = shade.Table()
    a = Actor({'id': 'x', 'cast': 'wanderer' if weapon == 'staff' else 'swordsman'}, 0, table)
    out = {}
    for do in ('strike', 'sweep', 'thrust'):
        a.segs = [Seg(do, 0.0, CATALOG['moves']['human'][do]['dur'], (0, 0), 0.0, None)]
        out[do] = float(a.tip(a.solve(a.state(CATALOG['moves']['human'][do]['hit'], None)))[1])
    return out


REACH = {w: _strike_reach(w) for w in ('staff', 'sword')}
LUNGE = 0.7  # đòn đứng được lướt thêm tối đa bấy nhiêu mét
STEP_BACK = 0.95  # hoặc lùi lại khi quá gần


class Film:
    def __init__(self, spec):
        self.spec = spec
        self.problems = []
        self.notes = []
        self.format = spec.get('format', '9:16')
        self.aspect = 9 / 16 if self.format == '9:16' else 16 / 9
        self.sky = spec.get('light', 'night')
        self.table = shade.Table()
        self.shots = spec['shots']
        self.seconds = sum(s['dur'] for s in self.shots)
        self.frames = int(round(self.seconds * FPS))
        self.starts = [0.0]
        for s in self.shots:
            self.starts.append(self.starts[-1] + s['dur'])
        self.scenery, self.lamps, self.blocks = stage.SETS[spec['set']]()
        self.actors = {a['id']: Actor(a, n, self.table) for n, a in enumerate(spec['actors'])}
        stops = []
        for _ in range(5):  # khựng hình khi trúng đòn đổi đồng hồ, đồng hồ lại đổi khung chạm đòn: lặp tới khi yên
            self.problems = []
            self._clock(stops)
            self._schedule()
            fresh = [(int(self.frame_at(e['t'])), e['stop']) for e in self.events if e.get('stop')]
            if fresh == stops:
                break
            stops = fresh
        self.poses = {}
        self._cameras()
        self._effects()
        self._ready = False

    # ------------------------------------------------------------ đồng hồ
    def shot_of(self, f):
        t = f / FPS
        for n in range(len(self.shots) - 1, -1, -1):
            if t >= self.starts[n] - 1e-6:
                return n
        return 0

    def _clock(self, stops):
        rate = np.array([float(self.shots[self.shot_of(f)].get('speed', 1)) for f in range(self.frames)])
        for f0, n in stops:
            for f in range(f0 + 1, min(self.frames, f0 + 1 + n)):
                rate[f] = min(rate[f], 0.12)
        self.rate = rate
        self.clock = np.concatenate([[0], np.cumsum(rate)])

    def speed(self, f):
        return float(self.rate[min(self.frames - 1, max(0, int(f)))])

    def story(self, film_seconds):
        """Giây phim -> giây truyện."""
        return float(np.interp(film_seconds * FPS, range(self.frames + 1), self.clock)) / FPS

    def frame_at(self, t):
        """Giây truyện -> khung phim (số thực)."""
        return float(np.interp(t * FPS, self.clock, range(self.frames + 1)))

    def when(self, t):
        """Giây truyện -> "cảnh n, giây x" để báo lỗi."""
        s = self.frame_at(t) / FPS
        n = self.shot_of(self.frame_at(t) + 1e-3)
        return n, s - self.starts[n]

    # ------------------------------------------------------------ dàn cảnh
    def someone(self, name):
        return isinstance(name, str) and name in self.actors

    def spot(self, name):
        return np.array(CATALOG['marks'][name] if isinstance(name, str) else name, float)

    def world(self, who, t):
        return self.actors[who].root(t) if self.someone(who) else self.spot(who)

    def standoff(self, a, b):
        """Khoảng cách dừng lại khi đi tới một người: vừa tầm đánh."""
        if a.kind == 'giant':
            return 3.1
        if b.kind == 'giant':
            return REACH[a.weapon]['strike'] + GIANT_GAP + 0.25
        return REACH[a.weapon]['strike'] + HUMAN_GAP + 0.20

    def _schedule(self):
        self.events = []
        for a in self.actors.values():
            spec = next(x for x in self.spec['actors'] if x['id'] == a.id)
            at = self.spot(spec['at'])
            face = spec.get('face')
            others = [x for x in self.spec['actors'] if x['id'] != a.id]
            face = face or (others[0]['id'] if others else 'front')
            a.facing = face
            to = self.spot(next((x['at'] for x in others if x['id'] == face), face)) - at
            pose = 'stand' if spec.get('pose') == 'stand' and a.kind == 'human' else 'guard'
            a.segs = [Seg(pose, -9.0, 0.0, at, bearing(to if np.linalg.norm(to) > 0.1 else (0, -1)), None)]
            a.gone = None
        queue = []
        for n, s in enumerate(self.shots):
            for m, act in enumerate(s.get('acts', [])):
                queue.append(
                    (self.story(self.starts[n] + act.get('at', 0)), len(queue), {**act, 'where': f'cảnh {n + 1}, việc {m + 1}'})
                )
        while queue:
            queue.sort(key=lambda q: (q[0], q[1]))
            t, _, act = queue.pop(0)
            for extra in self._act(t, act):
                queue.append((extra.pop('t'), 1000 + len(queue), extra))
        self._paths()

    def fail(self, act, text):
        self.problems.append(f'{act["where"]}: {text}')

    def _act(self, t, act):
        """Đặt một việc lên dòng thời gian; trả về các việc nó gây ra (đỡ, lùi, ngã, vỡ)."""
        a = self.actors[act['who']]
        do = act['do']
        last = a.segs[-1]
        if a.gone is not None or last.do in ('down', 'cracking'):
            self.fail(act, f'{a.id} đã {"ngã" if last.do == "down" else "vỡ"} trước đó, không làm gì được nữa')
            return []
        busy = last.t0 + last.dur
        if t < busy - 0.02 and do not in ('hurt', 'down', 'stagger', 'cracking'):
            n, s = self.when(busy)
            self.fail(
                act, f'{a.id} còn đang "{last.do}" tới giây {s:.2f} của cảnh {n + 1}: cho việc "{do}" bắt đầu từ lúc đó trở đi'
            )
            return []
        here = a.root(t)
        prev = a.state(t, self.world)
        yaw = a.seg(t).yaw + a.turn(last, t, self.world)
        info = CATALOG['moves'][a.kind].get(do, {})
        out = []
        aimed = act.get('target') or act.get('to')
        if self.someone(aimed):
            a.facing = aimed
        elif do in ('walk', 'run', 'leap') and act.get('to') is not None:
            a.facing = a.facing if self.someone(a.facing) else act['to']
        if do in ('walk', 'run', 'leap'):
            goal = self.world(act['to'], t)
            d = goal - here
            gap = float(np.linalg.norm(d))
            if self.someone(act['to']):
                gap -= self.standoff(a, self.actors[act['to']])
            if gap < 0.35:
                self.fail(act, f'{a.id} đã ở sát "{act["to"]}" rồi, bỏ việc "{do}" này')
                return []
            yaw = bearing(d)
            if do == 'leap':
                up, fly = 0.14, 0.34 + 0.07 * gap
                times = (up, up + fly * 0.4, up + fly * 0.8, up + fly, up + fly + 0.36)
                a.segs.append(Seg(do, t, times[-1], here, yaw, prev, end=(0, gap), times=times, apex=0.55 + 0.12 * gap))
                self.events += [{'kind': 'whoosh', 't': t + up + fly * 0.4}, {'kind': 'land', 't': t + up + fly, 'who': a.id}]
            else:
                a.segs.append(Seg(do, t, gap / info['speed'], here, yaw, prev, end=(0, gap), dist=gap))
                self._steps(a, a.segs[-1])
            return out
        if do in ('strike', 'sweep', 'thrust', 'leap-strike', 'smash', 'swipe'):
            return self._attack(t, act, a, info, here, prev)
        p = {}
        if do == 'challenge':
            yaw = bearing(self.world(act['target'], t) - here)
        if do == 'dodge':
            p = {'side': act['side'], 'end': moves.SHIFT[act['side']]}
            if self.someone(a.facing):
                yaw = bearing(self.world(a.facing, t) - here)
            self.events.append({'kind': 'whoosh', 't': t + 0.15, 'soft': True})
        if act.get('from') is not None:
            yaw = bearing(act['from'] - here)
        dur = act.get('dur') or info.get('dur') or {'hurt': 0.55, 'down': 1.0, 'stagger': 0.9, 'cracking': 0.60}[do]
        a.segs.append(Seg(do, t, dur, here, yaw, prev, **p))
        if do == 'roar':
            self.events.append({'kind': 'roar', 't': t + 0.60, 'who': a.id})
        if do == 'cracking':
            a.gone = t + dur
            self.events.append({'kind': 'burst', 't': t + dur, 'who': a.id, 'away': act['away'], 'stop': 2})
        if do == 'down':
            self.events.append({'kind': 'fall', 't': t + 0.42, 'who': a.id})
        return out

    def _attack(self, t, act, a, info, here, prev):
        do = act['do']
        b = self.actors[act['target']]
        result = act.get('result', 'hit')
        if b.gone is not None or b.segs[-1].do in ('down', 'cracking'):
            self.fail(act, f'{b.id} đã {"vỡ" if b.kind == "giant" else "ngã"} trước đó, không đánh nữa')
            return []
        if b.kind == 'giant' and 'giant' in info:
            info = {**info, **info['giant']}
        dur, hit = info['dur'], info['hit']
        t_hit = t + hit
        goal = b.root(t)
        d = goal - here
        dist = float(np.linalg.norm(d))
        yaw = bearing(d)
        p = {'hit': hit}
        if a.kind == 'giant':
            lo, hi = 2.0, 4.5
            if not lo <= dist <= hi:
                self._range(act, a, b, dist, lo, hi, 'walk')
                return []
            p['aim'] = np.array([-0.15, dist - 0.45, 0.62]) if do == 'smash' else np.array([0.1, dist - 0.55, 1.15])
        elif do == 'leap-strike':
            lo, hi = 1.6, 4.4
            if not lo <= dist <= hi:
                self._range(act, a, b, dist, lo, hi, 'run')
                return []
            up = 0.16
            if b.kind == 'giant':
                gem = giant.solve(b.state(t_hit, self.world))['gem']
                local = Rz(yaw).T @ (gem - np.array([*here, 0]))
                tip = local + [0, 0.0, 0.10]
                land = max(0.0, dist - 2.6)
            else:
                tip = np.array([0, dist - 0.10, 1.35])
                land = dist - REACH[a.weapon]['strike'] + 0.15
            times = (up, up + (hit - up) * 0.5, hit, dur - 0.36, dur)
            seg = Seg(do, t, dur, here, yaw, None, hit=hit, times=times, hips=(0, 0, 0), end=(0, land), apex=0.5)
            a.segs.append(seg)
            zero = a.tip(a.solve(a.state(t_hit, self.world))) - np.array([*here, 0])
            seg.p['hips'] = tuple(tip - Rz(yaw).T @ zero)
            seg.p['apex'] = 0.35 + 0.30 * max(0, 2.6 - seg.p['hips'][2] / 2)
            seg.prev = prev
        else:
            near = GIANT_GAP if b.kind == 'giant' else HUMAN_GAP
            want = dist - near - REACH[a.weapon][do]
            if not -STEP_BACK <= want <= LUNGE:
                base = REACH[a.weapon][do] + near
                self._range(act, a, b, dist, base - STEP_BACK, base + LUNGE, 'run')
                return []
            p['push'] = want
        if do != 'leap-strike':
            a.segs.append(Seg(do, t, dur, here, yaw, prev, **p))
        if do in ('leap-strike',):
            self.events.append({'kind': 'land', 't': t + dur - 0.36, 'who': a.id})
        heavy = bool(act.get('heavy'))
        at = self._touch(a, t_hit, do)
        if result == 'miss' and do != 'smash':
            at = None
        away = nrm(np.array([*(goal - here), 0.0]))
        blow = {
            'kind': 'blow',
            't': t_hit,
            'who': a.id,
            'on': b.id,
            'do': do,
            'result': result,
            'at': at,
            'away': away,
            'heavy': heavy,
        }
        blow['begin'] = t
        blow['stop'] = 0 if result == 'miss' else (4 if heavy else 1 if result == 'block' else 2)
        blow['where'] = act['where']
        self.events.append(blow)
        self.events.append({'kind': 'whoosh', 't': t_hit, 'big': a.kind == 'giant' or heavy})
        next_ = {'who': b.id, 'where': act['where'], 'from': here}
        if result == 'block':
            return [{**next_, 't': t_hit - 0.16, 'do': 'block', 'dur': 0.6}]
        if result == 'hit':
            return [{**next_, 't': t_hit, 'do': 'stagger' if b.kind == 'giant' else 'hurt'}]
        if result == 'down':
            return [{**next_, 't': t_hit, 'do': 'down'}]
        if result == 'shatter':
            return [{**next_, 't': t_hit, 'do': 'cracking', 'away': (away[0], away[1])}]
        return []

    def _range(self, act, a, b, dist, lo, hi, step):
        if dist > hi:
            tip = f'thêm việc "{step}" với "to": "{b.id}" ngay trước'
        else:
            tip = f'cho {a.id} hoặc {b.id} lùi ra trước' + (' (dodge "back")' if a.kind == 'human' else '')
        self.fail(act, f'{a.id} cách {b.id} {dist:.1f} m, đòn "{act["do"]}" cần từ {lo:.1f} đến {hi:.1f} m: {tip}')

    def _touch(self, a, t, do):
        """Điểm chạm của đòn."""
        st = a.state(t, self.world)
        if a.kind == 'human':
            return a.tip(a.solve(st))
        j = giant.solve(st)
        n = 'L' if do == 'smash' else 'R'
        p = j['W' + n] + nrm(j['W' + n] - j['E' + n]) * 0.6
        return np.array([p[0], p[1], 0.0]) if do == 'smash' else p

    def _steps(self, a, s):
        """Tiếng và bụi của từng bước chân."""
        human_ = a.kind == 'human'
        step = (1.05 if s.do == 'run' else 0.62) if human_ else 0.95
        n = max(2, round(s.p['dist'] / step))
        for k in range(1, n + 1):
            u = k / n if not human_ else (k - 0.15) / n
            t = s.t0 + s.dur * min(1, u)
            self.events.append({'kind': 'step', 't': t, 'who': a.id, 'run': s.do == 'run', 'giant': not human_, 'n': k})

    def _paths(self):
        """Đòn phải trúng người đứng đó, đòn hụt phải hụt thật, và không ai đi xuyên ai."""
        for e in self.events:
            if e['kind'] != 'blow':
                continue
            b = self.actors[e['on']]
            was, now = b.root(e['begin']), b.root(e['t'])
            moved = float(np.linalg.norm(now - was))
            if e['result'] == 'miss' and moved < 0.6:
                n, s = self.when(e['t'])
                self.problems.append(
                    f'{e["where"]}: đòn ghi "miss" nhưng {b.id} vẫn đứng đó: cho {b.id} "dodge" trước giây {s:.2f}, cảnh {n + 1}'
                )
            elif e['result'] != 'miss' and moved > 0.35:
                self.problems.append(
                    f'{e["where"]}: {b.id} đang di chuyển lúc đòn tới: để {b.id} đứng yên, hoặc ghi "result": "miss"'
                )
        ids = list(self.actors.values())
        seen = set()
        for f in range(0, self.frames, 2):
            t = self.clock[f] / FPS
            for i, a in enumerate(ids):
                for b in ids[i + 1 :]:
                    if (a.gone is not None and t > a.gone) or (b.gone is not None and t > b.gone) or (a.id, b.id) in seen:
                        continue
                    high = [x for x in (a, b) if x.kind == 'human' and x.state(t, self.world)['P'][2] > 1.5]
                    need = 1.0 if 'giant' in (a.kind, b.kind) else 0.42
                    lying = [x for x in (a, b) if x.seg(t).do == 'down']
                    if not high and not lying and np.linalg.norm(a.root(t) - b.root(t)) < need:
                        seen.add((a.id, b.id))
                        n, s = self.when(t)
                        self.problems.append(
                            f'cảnh {n + 1}, giây {s:.1f}: {a.id} và {b.id} đè lên nhau; đổi điểm đến hoặc đổi chỗ đứng'
                        )
            for a in ids:
                x, y = a.root(t)
                if (abs(x) > 5.2 or not -6.5 < y < 6.5) and a.id not in seen:
                    seen.add(a.id)
                    n, s = self.when(t)
                    self.problems.append(f'cảnh {n + 1}, giây {s:.1f}: {a.id} ra khỏi sân; dùng các chỗ có tên')

    # ------------------------------------------------------------ tư thế theo khung
    def alive(self, a, f):
        return a.gone is None or f < self.frame_at(a.gone)

    def pose(self, who, f):
        key = (who, round(f * 8))
        if key not in self.poses:
            a = self.actors[who]
            t = float(np.interp(f, range(self.frames + 1), self.clock)) / FPS
            st = a.state(min(t, a.gone) if a.gone is not None else t, self.world)
            self.poses[key] = a.solve(st) if a.kind == 'human' else giant.solve(st)
        return self.poses[key]

    def outline(self, who, f, part):
        """Các điểm phải nằm trong khung hình."""
        a, d = self.actors[who], self.pose(who, f)
        if a.kind == 'giant':
            top = d['h'] + [0, 0, 0.9]
            if part == 'close':
                return [top, d['h'] - [0, 0, 0.5], d['h'] + [0.6, 0, 0], d['h'] - [0.6, 0, 0]]
            pts = [top, d['SL'], d['SR'], d['P']]
            return pts if part == 'medium' else [*pts, d['WL'], d['WR'], d['FL'] - [0, 0, 0.2], d['FR'] - [0, 0, 0.2]]
        up = d['Hd'][:, 2]
        top = d['h'] + up * (0.24 if a.cast == 'wanderer' else 0.20)
        if part == 'close':
            return [
                top,
                d['h'] - up * 0.24,
                d['h'] + [0.26, 0, 0],
                d['h'] - [0.26, 0, 0],
                d['h'] + [0, 0.26, 0],
                d['h'] - [0, 0.26, 0],
            ]
        if part == 'medium':
            return [top, d['P'], d['ER'], d['EL'], d['WL'], d['WR']]
        foot = [d['AR'] - [0, 0, 0.1], d['AL'] - [0, 0, 0.1]]
        return [
            top,
            *foot,
            d['WR'],
            d['WL'],
            d['P'] + [0.2, 0, 0],
            d['P'] - [0.2, 0, 0],
            d['P'] + [0, 0.2, 0],
            d['P'] - [0, 0.2, 0],
        ]

    # ------------------------------------------------------------ máy quay
    def _cameras(self):
        self.cams = []
        for n, s in enumerate(self.shots):
            first = lambda k: math.ceil(self.starts[k] * FPS - 1e-6)  # khớp với shot_of
            f0, f1 = min(first(n), self.frames - 1), min(self.frames, first(n + 1)) - 1
            self.cams.append(self._camera(n, s, f0, max(f0, f1)))

    def _camera(self, n, s, f0, f1):
        c = s['camera']
        on = c['on']
        kind = c['type']
        el, fov, fill = CAMERA[kind]
        if self.aspect > 1 and kind in ('wide', 'profile', 'low'):
            fov *= 0.8
        times = sorted({f0, f1, *range(f0, f1 + 1, 4)})
        part = kind if kind in ('close', 'medium') else 'all'
        who = [w for w in on if self.alive(self.actors[w], f0)] or on
        cloud = {f: np.array([p for w in who for p in self.outline(w, f, part)]) for f in times}
        mids = {f: (cloud[f].min(0) + cloud[f].max(0)) / 2 for f in times}
        still = kind in ('wide', 'high')  # hai kiểu này đứng yên và lấy trọn cảnh; các kiểu khác bám theo người
        k = len(times) if still else 3
        near = lambda i: range(max(0, i - k), min(len(times), i + k + 1))
        raw = np.array([np.mean([mids[times[x]] for x in near(i)], 0) for i in range(len(times))])
        path = lambda f: np.array([np.interp(f, times, raw[:, a]) for a in range(3)])
        side = np.array(SIDE[c.get('side', 'front')], float)
        if kind in ('profile', 'over') and len(on) > 1:
            pa, pb = (self.pose(w, f0)['P'][:2] for w in on[:2])
            line = nrm(pb - pa)
            if kind == 'over':
                return self._over(n, s, f0, f1, line)
            normal = np.array([-line[1], line[0]])
            side = normal if normal @ side >= 0 else -normal
        elif kind == 'close' or (kind == 'medium' and 'side' not in c):
            a = self.pose(who[0], (f0 + f1) // 2)  # nhìn mặt, lệch 25 độ
            face = a['Hd'][:2, 1]
            q = math.radians(25 if n % 2 else -25)
            face = np.array([[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]]) @ nrm(face)
            side = face if 'side' not in c or c['side'] == 'front' else nrm(face * 0.7 + np.array(SIDE[c['side']]))
        az0 = math.degrees(math.atan2(side[1], side[0]))
        views = []
        for off in (0, 14, -14, 28, -28, 42, -42, 56, -56):
            view = self._fit(path, cloud, times, az0 + off, el, fov, fill, k)
            size = max(view['fit'](t)[0] for t in times)
            hidden, awkward = self._hidden(view, path, who, times)
            views.append((hidden, awkward + abs(off) / 300, size, view))
        closest = min(v[2] for v in views)
        # ít bị che nhất, rồi người to (góc chéo khi hai người đứng xa nhau trong khung dọc), rồi đúng phía đã xin
        best = min(views, key=lambda v: v[0] + v[1] + 0.35 * (v[2] / closest - 1))
        if best[0] > 0.34:
            where = f'cảnh {n + 1}'
            self.problems.append(
                f'{where}: {", ".join(who)} bị che khuất {best[0]:.0%} cảnh; đổi "side", đổi "type" hoặc đổi chỗ đứng'
            )
        return {**best[3], 'path': path, 'f0': f0, 'f1': f1, 'move': c.get('move', 'still'), 'kind': kind, 'who': who}

    def _fit(self, path, cloud, times, az, el, fov, fill, k, lift=0):
        """Khoảng cách và độ lệch nhỏ nhất, theo thời gian, để mọi điểm trong ±k mốc nằm trong khung; chừa 1/6 dưới cho chữ."""
        a, e = math.radians(az), math.radians(el)
        back = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
        f = -back
        r = nrm(np.cross(f, [0, 0, 1]))
        u = np.cross(r, f)
        ty = math.tan(math.radians(fov) / 2)
        tx = ty * self.aspect
        lo = -(2 * fill - 1) * 0.95
        fits = []
        for i in range(len(times)):
            q = np.concatenate([cloud[times[x]] for x in range(max(0, i - k), min(len(times), i + k + 1))]) - path(times[i])
            nearest = 0.8 - (q @ f).min()  # không ai được sát hơn 0,8 m trước ống kính
            D, shift = max(1.5, nearest), np.zeros(2)
            for _ in range(60):
                z = q @ f + D
                X, Y = (q @ r - shift[0]) / (z * tx), (q @ u - shift[1]) / (z * ty)
                tall, room = Y.max() - Y.min(), fill - lo
                rest = (fill + lo) / 2 - max(0.0, room - tall) * 0.36  # người thấp hơn khung thì hạ xuống, nhường chỗ cho trời
                move = np.array([(X.max() + X.min()) / 2 * D * tx, ((Y.max() + Y.min()) / 2 - rest) * D * ty])
                grow = max((X.max() - X.min()) / (2 * fill), tall / room)
                shift = shift + move * 0.6
                D = max(nearest, D * (1 + 0.6 * (grow - 1)))
                if abs(grow - 1) < 0.004 and np.abs(move).max() < 0.004 * D:
                    break
            fits.append([D, *shift])
        fits = np.array(fits)
        wide = np.array([fits[max(0, i - 1) : i + 2, 0].max() for i in range(len(times))])
        fits = np.array([fits[max(0, i - 1) : i + 2].mean(0) for i in range(len(times))])
        fits[:, 0] = np.convolve(np.pad(wide, 1, 'edge'), np.ones(3) / 3, 'valid')
        floor = min(path(t)[2] + u[2] * y + back[2] * D for t, (D, _, y) in zip(times, fits))
        if floor < (0.6 if fov <= 40 else 0.24) and lift < 5:  # máy sẽ chui xuống sân: nâng góc máy rồi tính lại
            return self._fit(path, cloud, times, az, el + 3, fov, fill, k, lift + 1)
        return {'back': back, 'r': r, 'u': u, 'fit': lambda x: [np.interp(x, times, fits[:, a]) for a in range(3)], 'fov': fov}

    @staticmethod
    def _aim(v, f):
        """(điểm nhìn, khoảng cách) của máy ở khung f."""
        D, x, y = v['fit'](f)
        return v['path'](f) + v['r'] * x + v['u'] * y, D

    def _hidden(self, view, path, who, times):
        """(phần thời gian bị đèn, người khác hoặc rìa sân chắn, phần thời gian góc máy khó coi)."""
        bad = total = awkward = 0
        for t in times[:: max(1, len(times) // 6)]:
            c, D = self._aim({**view, 'path': path}, t)
            eye = c + view['back'] * D
            total += len(who)
            pits = [e['at'] for e in self.events if e.get('do') == 'smash' and e['kind'] == 'blow' and self.frame_at(e['t']) < t]
            if any(np.hypot(*(eye[:2] - p[:2])) < 2.2 for p in pits) and eye[2] < 1.6:
                awkward += len(who) * 0.6  # gạch vênh quanh hố nằm sát ống kính
            big = [self.pose(w, t)['P'] for w in who if self.actors[w].kind == 'giant']
            small = [self.pose(w, t)['P'] for w in who if self.actors[w].kind == 'human']
            if big and small and np.linalg.norm(big[0] - eye) < np.linalg.norm(small[0] - eye):
                awkward += len(who) * 0.3  # người đá đứng trước thì người thường lọt thỏm phía sau
            limit = 7.0 if self.spec['set'] == 'bamboo-grove' else 11.0
            if np.linalg.norm(eye[:2]) > limit and eye[2] < 6:
                bad += len(who)
                continue
            for w in who:
                d = self.pose(w, t)
                balls = [(np.array([x, y, z]), r) for x, y, r in self.blocks for z in (0.3, 0.9, 1.5)]
                for o in self.actors.values():
                    if o.id != w and self.alive(o, t):
                        balls += self._bulk(o, t)
                for p in (d['c'], d['h']):
                    ray = p - eye
                    if any(self._crosses(eye, ray, ball, r) for ball, r in balls):
                        bad += 0.5
        return bad / max(1, total), awkward / max(1, total)

    def _bulk(self, o, f):
        """Thân một người thành vài quả cầu, để biết ai che ai."""
        d = self.pose(o.id, f)
        if o.kind == 'human':
            return [(d['c'], 0.24), (d['P'], 0.20), (d['h'], 0.18)]
        size = {'c': 1.0, 'P': 0.8, 'SL': 0.6, 'SR': 0.6, 'EL': 0.45, 'ER': 0.45, 'WL': 0.6, 'WR': 0.6, 'KL': 0.4, 'KR': 0.4}
        return [(d[n], r) for n, r in size.items()]

    @staticmethod
    def _crosses(eye, ray, ball, r):
        k = np.clip((ball - eye) @ ray / (ray @ ray + 1e-9), 0, 1)
        return k < 0.97 and np.linalg.norm(eye + ray * k - ball) < r

    def _over(self, n, s, f0, f1, line):
        """Qua vai người thứ nhất, nhìn về người thứ hai."""
        a, b = self.actors[s['camera']['on'][0]], self.actors[s['camera']['on'][1]]
        big = a.kind == 'giant'
        pa = lambda f: self.pose(a.id, f)['c']
        pb = lambda f: self.pose(b.id, f)['c']
        side = 1 if (n % 2 == 0) else -1
        if s['camera'].get('side') in ('left', 'right'):
            side = -1 if s['camera']['side'] == 'left' else 1
        right = np.array([line[1], -line[0], 0]) * side
        back = np.array([-line[0], -line[1], 0])
        rise = np.array([0, 0, 1.3 if big else 0.42])
        off = back * (3.0 if big else 1.45) + right * (1.7 if big else 0.62) + rise
        smooth = lambda fn, f: (fn(max(f0, f - 4)) + fn(f) + fn(min(f1, f + 4))) / 3
        fov = 50 if big else 62 if b.kind == 'giant' else 44
        look = lambda f: smooth(pb, f) * 0.80 + smooth(pa, f) * 0.20 + right * (0.25 if not big else 0.5) - [0, 0, 0.1]
        move = s['camera'].get('move', 'still')
        base = {'fixed': lambda f: (smooth(pa, f) + off, look(f)), 'fov': fov, 'f0': f0, 'f1': f1, 'move': move, 'kind': 'over'}
        return {**base, 'who': [b.id]}

    def camera(self, f):
        v = self.cams[self.shot_of(f)]
        u = (f - v['f0']) / max(1, v['f1'] - v['f0'])
        q = ease(u, 's') * 2 - 1  # -1 đầu cảnh..1 cuối cảnh
        zoom = {'push': 1.07 - 0.07 * q, 'pull': 1.07 + 0.07 * q, 'orbit': 1.05}.get(v['move'], 1.0)  # chật nhất vẫn vừa khung
        if v['kind'] == 'over':
            zoom = 1 + (zoom - 1.07) * 0.35  # đi nhiều quá thì vượt qua vai người đứng trước
        roll = {'low': 3.0, 'over': -2.0}.get(v['kind'], 0.0)
        if 'fixed' in v:
            eye, look = v['fixed'](f)
            eye = look + (eye - look) * zoom
            if v['move'] == 'orbit':
                eye = look + Rz(7 * q) @ (eye - look)
        else:
            look, D = self._aim(v, f)
            back = Rz(9 * q) @ v['back'] if v['move'] == 'orbit' else v['back']
            eye = look + back * D * zoom
        if eye[2] < 0.24:  # không chui xuống sân: nâng máy, vẫn nhìn điểm cũ
            eye = np.array([eye[0], eye[1], 0.24])
        s = sum(
            (shake(f, self.frame_at(e['t']), e['shake'], 4.0, k) for k, e in enumerate(self.events) if e.get('shake')),
            np.zeros(3),
        )
        far = np.linalg.norm(eye - look) / 5
        return Cam(eye + s * min(1.2, far), look + s * 1.4 * min(1.2, far), v['fov'], roll)

    def light(self, f):
        """Trăng luôn nằm sau lưng nhân vật theo hướng máy, sáng chính chếch một bên: mẹo của tranh, không phải vật lý."""
        n = self.shot_of(f)
        v = self.cams[n]
        cam = self._steady(v)
        color, fog, wet, size = LIGHTS[self.sky]
        flat = nrm(np.array([cam.f[0], cam.f[1], 0.0]))
        turn = 9 if n % 2 else -9
        pitch = math.degrees(math.asin(np.clip(cam.f[2], -1, 1)))
        rise = math.radians(np.clip(pitch + v['fov'] * 0.20, 15, 48))
        if v['kind'] == 'high':
            rise = math.radians(24)
        moon = nrm(Rz(turn) @ flat * math.cos(rise) + np.array([0, 0, math.sin(rise)]))
        key = nrm(Rz(48 if n % 2 else -48) @ -flat * 0.8 + np.array([0, 0, 0.75]))
        return key, color, moon, size * v['fov'] / 52, np.array(fog), wet

    def _steady(self, v):
        mid = (v['f0'] + v['f1']) / 2
        if 'fixed' in v:
            return Cam(*v['fixed'](mid), v['fov'])
        look, D = self._aim(v, mid)
        return Cam(look + v['back'] * D, look, v['fov'])

    def centre(self, f):
        live = [self.pose(a.id, f)['P'] for a in self.actors.values()]
        return np.mean(live, 0) * [1, 1, 0.5] + [0, 0, 0.9]

    # ------------------------------------------------------------ hiệu ứng
    def _effects(self):
        """Mỗi cú đòn thành rung máy, bụi, mảnh vụn, hố nứt."""
        em = fx.Emitters(int(self.spec.get('seed', 1)) + 7)
        self.em = em
        self.craters = []
        self.events.sort(key=lambda e: e['t'])
        near = lambda a, c: 0.8
        for e in self.events:
            f = e['f'] = self.frame_at(e['t'])
            if f >= self.frames - 0.01:
                e['f'] = 1e6
                continue
            k = e['kind']
            if k == 'blow':
                p = e['at']
                if e['do'] == 'smash':
                    self.craters.append((p, f, 1.5, 1.0))
                    em.ring(f, p, 30, 6.5, 0.24, 13, near=near)
                    em.ring(f, p, 12, 2.8, 0.26, 13, 1.4, near=near)
                    em.chips(f, p + [0, 0, 0.1], 34, 2.0, 5.5, 0.7)
                    e['shake'] = 0.13
                elif p is not None:
                    e['shake'] = 0.10 if e['heavy'] else 0.03 if e['result'] == 'block' else 0.055
                    if self.actors[e['on']].kind == 'giant':
                        em.chips(f, p, 24 if e['heavy'] else 14, 1.6, 2.6, 0.5)
                        em.ring(f, p, 7, 1.6, 0.16, 9, 0.6, near=near)
                    elif e['do'] == 'swipe':
                        em.ring(f, (p[0], p[1], 0), 12, 3.4, 0.18, 10, 0.4, near=near)
            elif k == 'burst':
                j = self.pose(e['who'], f - 0.5)
                p, away = j['c'], e['away']
                e['shake'] = 0.12
                e['at'] = p
                em.chips(f + 1, p, 40, 2.8, 4.2, 0.9)
                em.ring(f + 1.5, p - [0, 0, 0.3], 14, 2.6, 0.45, 10, 0.8, near=near)
                far = (p[0] + away[0] * 1.2, p[1] + away[1] * 1.2, 0)
                em.ring(f + 13, far, 30, 4.2, 0.5, 24, 0.7, near=near)
                self.craters.append((np.array([*far[:2], 0.0]), f + 13, 2.2, 0.45))
                e['rubble'] = giant.shatter(j, int(f), self.frames, away, rate=self.speed)
            elif k in ('land', 'fall', 'step', 'roar'):
                who = self.actors[e['who']]
                x, y = who.root(e['t'])
                p = np.array([x, y, 0.0])
                if k == 'step' and who.kind == 'giant':
                    em.ring(f, p, 8, 1.8, 0.20, 10, 0.3, near=near)
                    e['shake'] = 0.035
                elif k == 'step' and e['run']:
                    em.ring(f, p, 3, 0.8, 0.09, 7, 0.3, near=near)
                elif k in ('land', 'fall'):
                    em.ring(f, p, 14, 2.8, 0.14, 10, 0.3, near=near)
                elif k == 'roar':
                    em.ring(f, p, 16, 4.5, 0.18, 12, 0.3, near=near)
                    e['shake'] = 0.06

    def _breeze(self, n):
        """Gió thổi ngang khung hình và ra sau người, để khăn không che mặt."""
        cam = self._steady(self.cams[n])
        return cam.r * (3.0 if n % 2 else -3.0) + nrm([cam.f[0], cam.f[1], 0]) * 1.8 + [0, 0, 0.9]

    def _cloths(self):
        """Khăn và tóc phải mô phỏng cả phim một lượt; chỉ cần khi vẽ."""
        blow = [self._breeze(n) for n in range(len(self.shots))]
        wind = lambda f: blow[self.shot_of(f)] * (1 + 0.25 * math.sin(f * 0.13))
        self.cloths = {}
        for a in self.actors.values():
            if a.kind != 'human':
                continue
            hat = a.cast == 'wanderer'
            wave = lambda n, seg, anchor, g, wk, damp, side: cloth(
                n, seg, anchor, self.frames, g, wk, damp, side, self.speed, wind
            )
            pony = wave(7, 0.062, lambda f, a=a: human.pony_anchor(self.pose(a.id, f), hat), 8.0, 0.4, 0.97, 0.6 + a.lid)
            tails = []
            if hat:
                for n, seg, s, wk, side in ((15, 0.098, 1, 0.8, 0.0), (12, 0.095, -1, 0.85, 1.7)):
                    tails.append(
                        wave(n, seg, lambda f, a=a, s=s: human.scarf_anchor(self.pose(a.id, f), s), 5.0, wk, 0.985, side)
                    )
            self.cloths[a.id] = (pony, tails)
        self._ready = True

    def faces(self, f):
        out = {}
        for a in self.actors.values():
            if a.kind == 'human':
                ex = self.pose(a.id, f)['ex']
                blink = (int(f) + a.lid // 7) % 61 in (0, 1, 2) and ex in (0, 1)
                out[a.mats['face']] = 3 if blink else ex
        return out

    def _offstage(self, f):
        """Người không được quay mà đứng gần ống kính hơn người được quay: giấu đi, khỏi lọt nửa thanh kiếm vào khung."""
        on = self.shots[self.shot_of(f)]['camera']['on']
        eye = self.camera(f).pos
        far = {a.id: np.linalg.norm(self.pose(a.id, f)['c'] - eye) for a in self.actors.values()}
        nearest = min(far[w] for w in on)
        return {w for w, d in far.items() if w not in on and d < nearest}

    def build(self, f):
        if not self._ready:
            self._cloths()
        F = int(f)
        S = Scene()
        S.add(stage.ground(f, self.craters), shade.TILE, 1)
        for i, (m, k) in enumerate(self.scenery):
            S.add(m, k, 10 + i)
        pl = [[*p, 1.1, 1.0, 0.62, 0.25] for p in self.lamps]
        crack, gem, dim = 0.0, np.zeros(3), 1.0
        away = self._offstage(f)
        for a in self.actors.values():
            if a.id in away:
                continue
            if a.kind == 'human':
                d = self.pose(a.id, f)
                pony, tails = self.cloths[a.id]
                worn = a.cast == 'wanderer'
                human.build(S, d, a.mats, pony[F], human.hat_on(d) if worn else None, a.lid, worn)
                if a.weapon == 'staff':
                    human.staff(S, d, a.staff, a.lid + 25)
                else:
                    human.sword(S, d, a.mats, a.lid + 25)
                if tails:
                    human.scarf(S, d, [t[F] for t in tails], F, a.mats['accent'], a.lid + 40)
                continue
            burst = next((e for e in self.events if e['kind'] == 'burst' and e['who'] == a.id), None)
            if burst and f >= int(burst['f']):
                t = f - burst['f']
                giant.draw(S, burst['rubble'][F - int(burst['f'])])
                j = self.pose(a.id, burst['f'] - 0.5)
                gem, crack, dim = j['gem'], 5 * max(0, 1 - t / 15), max(0.0, 1.6 * (1 - t / 3.0))
                if t < 3:
                    giant.core(S, j)
                if t < 16:
                    pl.append([*j['c'], 16 * math.exp(-max(0, t) / 4.2), 1.0, 0.62, 0.28])
                continue
            j = self.pose(a.id, f)
            giant.draw(S, giant.stones(j))
            giant.core(S, j)
            gem = j['gem']
            s = a.seg(self.clock[F] / FPS)
            if s.do == 'cracking':
                age = max(0.0, self.clock[F] / FPS - s.t0) / s.dur
                crack, dim = 0.25 + 4.4 * age, 1 + 0.45 * age
            hot = 1.8 if s.do == 'roar' else 1.0
            pl.append([*(j['c'] + j['C'] @ np.array([0, 0.75, 0.14])), 1.1 * dim * hot, 1.0, 0.50, 0.18])
            pl.append([*(gem + j['Hd'] @ np.array([0, 0.3, 0])), 0.6 * dim * hot, 1.0, 0.52, 0.2])
        for e in self.events:
            t = f - e['f']
            if e['kind'] == 'blow' and e['at'] is not None and 0 <= t < 5:
                k = 5.0 if e['do'] == 'smash' else 2.4 if e['heavy'] else 1.2
                pl.append([*(e['at'] - e['away'] * 0.3 + [0, 0, 0.3]), k * math.exp(-t / 1.6), 1.0, 0.92, 0.78])
        fx.particles(S, self.em, f, self.clock)
        now = float(np.interp(f, range(self.frames + 1), self.clock)) / FPS
        fx.leaves(S, now, np.array([3.0, 1.0, 0.9]), self.camera(f).pos)
        return S, pl, crack, gem, dim

    def trails(self, f):
        out = []
        for e in self.events:
            if e['kind'] != 'blow':
                continue
            a = self.actors[e['who']]
            span = 2.6 if a.kind == 'human' else 3.4
            lo, hi = max(e['f'] - 4.5, f - span), min(f, e['f'])
            if not e['f'] - 3.5 <= f <= e['f'] + 1.5 or hi - lo < 0.2:
                continue
            ds = [self.pose(a.id, x) for x in np.linspace(lo, hi, 18)]
            power = (1.2 if e['heavy'] else 0.75) * (1 if f <= e['f'] else 0.55)
            if a.kind == 'human':
                start = [d['WR'] + d['sd'] * 0.25 for d in ds]
                out.append(
                    (fx.trail(start, [a.tip(d) for d in ds]), (1.0, 0.93, 0.70) if e['heavy'] else (0.85, 0.97, 1.0), power)
                )
            else:
                n = 'L' if e['do'] == 'smash' else 'R'
                P = np.array([d['W' + n] + nrm(d['W' + n] - d['E' + n]) * 0.35 for d in ds])
                s = nrm(np.cross(nrm(np.gradient(P, axis=0)), P - self.camera(f).pos))
                out.append((fx.trail(P - s * 0.6, P + s * 0.6), (0.75, 0.93, 1.0), 0.8 if f <= e['f'] else 0.4))
        return out

    def glow(self, f, pic):
        now = float(np.interp(f, range(self.frames + 1), self.clock)) / FPS
        for n, e in enumerate(self.events):
            since = now - e['t']
            if e['kind'] == 'blow' and e['at'] is not None and since >= 0:
                big = self.actors[e['on']].kind == 'giant' or e['do'] == 'smash'
                pale = (1.0, 0.95, 0.8) if e['result'] != 'block' else (1.0, 0.86, 0.50)
                count = 110 if e['heavy'] else 60 if big or e['result'] == 'block' else 34
                pic.sparks(
                    since,
                    e['at'],
                    count,
                    14 if e['heavy'] else 9,
                    0.7 if e['heavy'] else 0.38,
                    n + 1,
                    pale if not big else (1.0, 0.75, 0.35),
                )
                if e['do'] == 'smash':
                    pic.shock_ring(f - e['f'], e['at'], 5.2, 9, 0.5)
            if e['kind'] == 'burst' and f >= e['f']:
                pic.sparks(since, e['at'], 150, 17, 0.9, n + 1)
                if f - e['f'] < 9:
                    pic.shafts(pic.at(e['at']), math.exp(-(f - e['f']) / 4), 0.02 * f)
                if f - e['f'] >= 4:
                    fade = min(1, (f - e['f'] - 4) / 6)
                    pic.embers((f - e['f']) / FPS, fade, e['at'][:2] + np.array(e['away']) * 0.8)
            if e['kind'] == 'roar' and 0 <= f - e['f'] < 10:
                pic.shock_ring(f - e['f'], self.actors[e['who']].root(e['t']), 6.0, 10, 0.45)

    def hits(self, f, pic):
        F = int(f)
        amt, centre = 0.0, None
        for n, e in enumerate(self.events):
            if e['kind'] == 'burst':
                t = F - int(e['f'])
                if t == 0:
                    pic.wash(0.45, (1.0, 0.86, 0.62), 0.55)
                if t == 1:
                    pic.wash(0.75, (1.0, 0.80, 0.5), 0.35)
                if 0 <= t < 8 and 0.035 * math.exp(-t / 3) > amt:
                    amt, centre = 0.035 * math.exp(-t / 3), e['at']
            if e['kind'] != 'blow' or e['at'] is None:
                continue
            t = F - int(e['f'])
            spot = pic.at(e['at'])
            if not np.isfinite(spot).all():
                continue
            if e['heavy'] and -3 <= t < 0:
                pic.speed_lines(spot, 0.36, 130, 0.26, F)
            if e['heavy'] and t in (0, 1):
                pic.impact(spot, t == 0, t + 1 + n, self.actors[e['who']].span, self.actors[e['on']].span)
                return
            if not e['heavy'] and t == 0 and e['result'] != 'miss':
                pic.flash(spot, 0.10 if e['result'] == 'block' else 0.13)
            if e['do'] == 'smash' and t == 0:
                pic.flash(spot, 0.20)
            power = 0.045 if e['heavy'] or e['do'] == 'smash' else 0.018
            if 0 <= t < 8 and power * math.exp(-t / 2.5) > amt:
                amt, centre = power * math.exp(-t / 2.5), e['at']
        if amt > 0.003:
            c = pic.at(centre)
            if np.isfinite(c).all():
                pic.zoom_blur(c, amt)

    def finish(self, f, pic):
        pass

    # ------------------------------------------------------------ để người duyệt và để làm tiếng
    def beats(self):
        """[(khung, nhãn)]: giữa mỗi cảnh và ngay sau mỗi cú đòn."""
        out = {}
        for n in range(len(self.shots)):
            out[int((self.starts[n] + self.shots[n]['dur'] / 2) * FPS)] = f'{n + 1}'
        for e in self.events:
            if e['kind'] in ('blow', 'burst') and e['f'] < self.frames:
                f = min(self.frames - 1, int(e['f']) + (3 if e.get('heavy') or e['kind'] == 'burst' else 1))
                out[f] = f'{self.shot_of(f) + 1} {e.get("do", "burst")}'
        return sorted(out.items())

    def sound(self, a):
        """Nền đêm, bước chân, vút, đòn, đá vỡ. Không nhạc (luật giao file)."""
        a.night()
        for e in self.events:
            if e['f'] >= self.frames:
                continue
            t = e['f'] / FPS
            k = e['kind']
            if k == 'whoosh':
                if e.get('big'):
                    a.whoosh(t - 0.01, 0.36, 0.55, 150, 1800, 0.1, 0.92)
                else:
                    a.whoosh(t - 0.01, 0.20, 0.18 if e.get('soft') else 0.32, 600, 4200, -0.1, 0.8)
            elif k == 'step':
                if e['giant']:
                    a.boom(t, 0.50, 50, 0.22)
                    a.crack(t, 0.16, 0.05, 200, 1800)
                else:
                    pan = 0.15 if e['n'] % 2 else -0.15
                    a.crack(t, 0.15 if e['run'] else 0.08, 0.02, 500, 3500, pan)
            elif k in ('land', 'fall'):
                a.boom(t, 0.42, 72, 0.12)
                a.crack(t, 0.24, 0.03, 400, 3500)
            elif k == 'roar':
                a.rumble(t - 0.05, 0.85, 0.35, 45, 420)
                a.rumble(t, 0.45, 0.30, 120, 900)
            elif k == 'burst':
                a.boom(t, 1.05, 40, 0.6)
                a.crack(t, 0.85, 0.14, 200, 8000)
                a.rumble(t, 0.85, 0.50)
                for _ in range(40):
                    d = a.rng.beta(1.6, 2.4) * 1.15
                    a.rock(t + 0.08 + d, 0.30 * np.exp(-d * 1.1) * a.rng.uniform(0.4, 1.2), a.rng.uniform(-0.8, 0.8))
            elif k == 'blow' and e['at'] is not None:
                g = 1.0 if e['heavy'] else 0.62
                if e['do'] == 'smash':
                    a.boom(t, 0.95, 46, 0.42)
                    a.crack(t, 0.75, 0.07, 400, 7000, 0.15)
                    a.rumble(t, 0.70, 0.40)
                    for _ in range(18):
                        a.rock(t + a.rng.uniform(0.06, 0.7), a.rng.uniform(0.06, 0.18), a.rng.uniform(-0.7, 0.7))
                elif e['result'] == 'block':
                    a.crack(t, 0.45, 0.02, 1200, 9000)
                    metal = 'sword' in (self.actors[e['who']].weapon, self.actors[e['on']].weapon)
                    a.ring(t, 0.24 if metal else 0.05)
                    a.knock(t, 0.40)
                else:
                    a.boom(t, 0.9 * g, 58, 0.22 if not e['heavy'] else 0.5)
                    a.crack(t, 0.9 * g, 0.06, 300, 7000)
                    if self.actors[e['on']].kind == 'giant':
                        for _ in range(8):
                            a.rock(t + a.rng.uniform(0.02, 0.3), 0.12, a.rng.uniform(-0.4, 0.4))
