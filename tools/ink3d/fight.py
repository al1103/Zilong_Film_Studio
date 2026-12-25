"""File cảnh JSON -> phim ink3d. Dàn trận, tính tầm đòn, đặt máy và làm tiếng là của tools/anime3d (cùng một khuôn file cảnh); ở đây
đổi khớp xương của nó sang dáng vẽ 2D (people.py), đổi bối cảnh, và vẽ hiệu ứng bằng nét mực (spray.py).
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.join(os.path.dirname(HERE), 'anime3d')
if ANIME not in sys.path:
    sys.path.append(ANIME)

import director  # noqa: E402  (của anime3d)
import places  # noqa: E402
import spray as fx  # noqa: E402
import stage as scenery  # noqa: E402  (của anime3d)
from bones import V, nrm, rot  # noqa: E402
from compose import DARK, RED, Fig, Flow, frame, lighting, state  # noqa: E402
from glview import Cam  # noqa: E402
from people import cast  # noqa: E402

FPS = director.FPS
GIANT = 1.9  # dáng khổng lồ gốc cao 2,1 m, phóng lên cho vừa trận của anime3d


def catalog():
    """Bộ từ vựng của anime3d, thay nơi, màu trời và nhân vật bằng của ink3d."""
    with open(os.path.join(ANIME, 'catalog.json'), encoding='utf-8') as f:
        base = json.load(f)
    with open(os.path.join(HERE, 'catalog.json'), encoding='utf-8') as f:
        mine = json.load(f)
    return {**base, **{k: v for k, v in mine.items() if k != 'about'}}


CATALOG = catalog()


def adopt():
    """Cho director của anime3d dùng bộ từ vựng và vật cản của ink3d. Mỗi tiến trình chỉ dựng một kiểu nên đổi thẳng."""
    director.CATALOG.clear()
    director.CATALOG.update(CATALOG)
    for name, info in CATALOG['cast'].items():
        look = info['look']
        cast(
            name,
            'person' if info['kind'] == 'human' else 'giant',
            look.get('weapon'),
            look.get('hair'),
            look.get('hat'),
            look.get('mark', False),
            look.get('colors'),
        )
        if info['kind'] == 'human':
            director.SKINS[name] = {}
    for name in CATALOG['sets']:
        p = places.PLACES[name]
        scenery.SETS[name] = lambda p=p: ([], p['lamps'], p['blocks'])


adopt()
turned = lambda R: np.stack([R[:, 1], -R[:, 0], R[:, 2]], 1)  # anime3d: x phải, y trước; ở đây: x trước, y trái


def _feet(J, d, n, toe):
    """Hướng mũi và mu bàn chân."""
    toe = nrm(np.asarray(toe, float))
    shin = nrm(d['K' + n] - d[('A' if 'A' + n in d else 'F') + n])
    up = shin - toe * (shin @ toe)
    if np.linalg.norm(up) < 0.2:
        up = V(0, 0, 1) - toe * toe[2]
    J['fd' + n.lower()], J['fu' + n.lower()] = toe, nrm(up)


def person_joints(d, weapon):
    """Khớp của anime3d.human.solve -> khớp của bones.solve."""
    ch, hips = turned(d['Ch']), turned(d['R'])
    flat = nrm(np.array([hips[0, 0], hips[1, 0], 0]) + 1e-9)
    J = {
        'pel': d['P'], 'waist': d['P'] + hips[:, 2] * 0.155, 'chest': d['c'], 'neck': d['c'] + ch[:, 2] * 0.205,
        'head': d['h'] + turned(d['Hd'])[:, 2] * 0.050, 'hipR': hips, 'CR': ch, 'HR': turned(d['Hd']), 'up': ch[:, 2],
        'H': np.stack([flat, [-flat[1], flat[0], 0], [0, 0, 1]], 1), 'root': d['P'] * [1, 1, 0], 'grip': d['WR'], 'wd': d['sd'],
    }  # fmt: skip
    for n in 'LR':
        s = n.lower()
        for mine, theirs in (('sh', 'S'), ('el', 'E'), ('ha', 'W'), ('hip', 'H'), ('kn', 'K'), ('an', 'A')):
            J[mine + s] = d[theirs + n]
        _feet(J, d, n, d['F' + n])
    lo, hi = {'sword': (0.16, 0.90), 'broom': (1.12, 1.08)}.get(weapon, (0.92, 0.92))
    mid = d['WR'] if weapon == 'sword' else d['sc']
    J['ends'] = (mid - d['sd'] * lo, mid + d['sd'] * hi)
    return J


def _level(R, down, up):
    """Giữ độ ngẩng của đầu trong khoảng [down, up] độ: ngẩng quá thì mặt nạ chỉ còn cái cằm."""
    f = R[:, 0]
    el = math.degrees(math.asin(np.clip(f[2], -1, 1)))
    turn = math.radians(np.clip(el, down, up) - el)
    axis = nrm(np.cross(f, [0, 0, 1.0]) + 1e-9)
    return rot(axis, turn) @ R


def giant_joints(d):
    """Khớp của anime3d.giant.solve -> khớp của bones.solve: vai thu lại cho vừa áo tơi."""
    ch, hips, hd = turned(d['C']), turned(d['R']), _level(turned(d['Hd']), -34, 10)
    neck = d['c'] + ch @ V(0.10, 0, 0.55)
    J = {
        'pel': d['P'], 'waist': d['P'] + hips[:, 2] * 0.42, 'chest': d['c'], 'neck': neck, 'head': neck + ch @ V(0.22, 0, 0.10) + hd @ V(0.05, 0, 0.32),
        'hipR': hips, 'CR': ch, 'HR': hd, 'up': ch[:, 2], 'H': hips, 'root': d['P'] * [1, 1, 0], 'grip': d['WR'],
    }  # fmt: skip
    for n in 'LR':
        s = n.lower()
        for mine, theirs in (('el', 'E'), ('ha', 'W'), ('hip', 'H'), ('kn', 'K'), ('an', 'F')):
            J[mine + s] = d[theirs + n]
        J['sh' + s] = d['S' + n] + (d['c'] + ch[:, 2] * 0.42 - d['S' + n]) * 0.16
        out = -1 if n == 'R' else 1
        toe = hips @ V(1, 0.25 * out, 0)
        _feet(J, d, n, toe * [1, 1, 0])
    J['wd'] = nrm(np.cross(nrm(d['WR'] - d['ER']), ch[:, 1]))
    return J


class Fight(director.Film):
    """Phim từ file cảnh. `problems`, `notes`, `events`, `beats`, `sound` như của anime3d; thêm `render`."""

    def __init__(self, spec):
        self.place = places.use(spec['set'], spec['light'])
        super().__init__(spec)
        self.flows = None
        self.rng = np.random.default_rng(int(spec.get('seed', 1)) + 3)
        self.leaf = self.rng.random((46, 6))

    # ---------------------------------------------------------------- dáng
    def outline(self, who, f, part):
        """Đầu vẽ to hơn và có búi tóc hay nón, nên phải chừa khung nhiều hơn."""
        pts = super().outline(who, f, part)
        a, d = self.actors[who], self.pose(who, f)
        if a.kind == 'giant':
            return [*pts, d['h'] + [0, 0, 1.1]]
        up = d['Hd'][:, 2]
        extra = 0.34 if part == 'close' else 0.48 if CATALOG['cast'][a.cast]['look'].get('hair') == 'flame' else 0.36
        side = [d['h'] + [x, y, 0] for x, y in ((0.30, 0), (-0.30, 0), (0, 0.30), (0, -0.30))] if part == 'close' else []
        return [*pts, d['h'] + up * extra, *side]

    def joints(self, who, f):
        a = self.actors[who]
        d = self.pose(who, f)
        return giant_joints(d) if a.kind == 'giant' else person_joints(d, CATALOG['cast'][a.cast]['look']['weapon'])

    def _flow(self):
        if self.flows is None:
            self.flows = {}
            for a in self.actors.values():
                q, out = Flow(self.look(a)), []
                for i in range(-16, self.frames):
                    r = q.step(self.joints(a.id, max(i, 0)), i, 1.0 if i <= 0 else self.speed(i))
                    if i >= 0:
                        out.append(r)
                self.flows[a.id] = out
        return self.flows

    @staticmethod
    def look(a):
        from bones import CAST

        return CAST[a.cast]

    def blows(self, f, before, after, who=None, on=None):
        """Các đòn đang ở gần khung f: từ `before` khung trước lúc chạm tới `after` khung sau."""
        return [
            e
            for e in self.events
            if e['kind'] == 'blow'
            and e['f'] - before <= f <= e['f'] + after
            and who in (None, e['who'])
            and on in (None, e['on'])
        ]

    def drawn(self, f):
        """Hai khung một hình; quanh cú đòn thì mỗi khung một hình."""
        n = self.shot_of(f)
        first = math.ceil(self.starts[n] * FPS - 1e-6)
        return f if self.blows(f, 4, 3) else max(first, f - (f - first) % 2)

    def face(self, a, f):
        """Nét mặt theo việc đang làm."""
        do = a.seg(self.clock[int(f)] / FPS).do
        if self.blows(f, 5, 4, who=a.id):
            return {'brow': 1.0, 'mouth': 'yell', 'smile': 0}
        if do in ('hurt',):
            return {'brow': -0.6, 'mouth': 'oh', 'open': 0.5, 'browy': 0.04}
        if do == 'down':
            return {'brow': -0.4, 'mouth': 'oh', 'open': 0.08}
        if do in ('block', 'dodge') or self.blows(f, 3, 8, on=a.id):
            return {'brow': 0.9, 'mouth': 'grit'}
        if do == 'tip-hat':
            return {'brow': 0.2, 'mouth': 'smirk', 'open': 0.7}
        if do == 'stand':
            return {'brow': 0.25, 'mouth': 'line', 'smile': 0.1, 'open': 0.05 if (int(f) + a.lid // 7) % 61 < 3 else 1.0}
        return {'brow': 0.8, 'mouth': 'line' if do in ('guard', 'kneel') else 'grit', 'smile': -0.1}

    def fig(self, a, f):
        J, r = self.joints(a.id, f), self._flow()[a.id][int(f)]
        swinging = self.blows(f, 5, 3, who=a.id)
        before = [self.joints(a.id, x) for x in np.linspace(max(f - 2, 0), f, 9)] if swinging else []
        if a.kind == 'human':
            st = {
                'two': bool(self.pose(a.id, f)['grip'][1]),
                'ex': self.face(a, f),
                'hair': r['hair'],
                'sash': r['sash'],
                'swing': {'lag': r['swing']},
            }
            return Fig(a.cast, J, st, before=before)
        cu = self.pose(a.id, f)['cu']
        st = {'lag': r['lag'], **{f'hand_{n}': 'fist' if c > 0.4 else 'open' for n, c in zip('lr', cu)}}
        now = self.clock[int(f)] / FPS
        s = a.seg(now)
        if s.do == 'cracking':
            st['crack'] = min(1.0, 0.2 + (now - s.t0) / s.dur)
        return Fig(a.cast, J, st, GIANT, before)

    # ---------------------------------------------------------------- máy và trời
    def _camera(self, n, s, f0, f1):
        """Đền có mái vành khuyên: nhìn từ trên thì phải nhìn dốc qua khoảng trời giữa mái."""
        old = director.CAMERA['high']
        if self.place['columns']:
            director.CAMERA['high'] = (66, 64, 0.84)
        try:
            return super()._camera(n, s, f0, f1)
        finally:
            director.CAMERA['high'] = old

    def _hidden(self, view, path, who, times):
        """Thêm mái đền vào những thứ che người."""
        bad, awkward = super()._hidden(view, path, who, times)
        if self.place['columns']:
            for t in (times[0], times[len(times) // 2], times[-1]):
                c, D = self._aim({**view, 'path': path}, t)
                eye = c + view['back'] * D
                line = eye + (c - eye) * np.linspace(0, 0.9, 40)[:, None]
                r = np.hypot(line[:, 0], line[:, 1])
                if ((r > 5.8) & (r < 9.8) & (line[:, 2] > 5.2) & (line[:, 2] < 7.0)).any():
                    bad = min(1.0, bad + 0.34)
        return bad, awkward

    def view(self, f, W, H):
        c = self.camera(f)
        out = Cam(c.pos, c.pos + c.f, c.fov, 0, W, H)
        out.r, out.u = c.r, c.u
        return out

    def disc(self, f):
        """Mặt trăng luôn ở sau lưng người theo hướng máy, như cách vẽ tranh của anime3d; không quá cao kẻo mái che."""
        n = self.shot_of(f)
        v = self.cams[n]
        cam = self._steady(v)
        rise, size = places.SKIES[self.sky]['at']
        pitch = math.degrees(math.asin(np.clip(cam.f[2], -1, 1)))
        top = 20 if self.place['columns'] else 38
        return (
            math.degrees(math.atan2(cam.f[1], cam.f[0])) + (8 if n % 2 else -8),
            float(np.clip(pitch + v['fov'] * 0.22, rise * 0.7, top)),
            size * v['fov'] / 48,
        )

    # ---------------------------------------------------------------- hiệu ứng
    def age(self, e, f):
        """Tuổi hiệu ứng tính theo giờ truyện: quay chậm thì nước và bụi cũng chậm."""
        now = float(np.interp(f, range(self.frames + 1), self.clock))
        return now - e['t'] * FPS

    def _dust(self, p, size, seed, life=16, rise=0.35):
        """Nước bắn trên sân ướt, bụi trên đất khô."""
        p = np.array([p[0], p[1], 0.0])
        if self.place['wet']:
            return 15, p, lambda pn, age: fx.splash(pn, p, age, size, None, seed)
        col = {'night': (150, 158, 150), 'dusk': (206, 160, 128), 'dawn': (206, 200, 168)}[self.sky]
        return (
            life,
            p,
            lambda pn, age: fx.puff(
                pn, p + [0, 0, 0.08], age, size, seed, life, col, V(0, 0, 0), max(4, int(5 + size * 2)), rise
            ),
        )

    def effects(self, e, n):
        """[(sống bao nhiêu khung, chỗ, hàm vẽ(bút, tuổi), lấn ra trước)] của một sự kiện."""
        k, out = e['kind'], []
        add = lambda t, front=0.3: out.append((*t, front))
        if k == 'blow' and e['at'] is not None:
            p = np.asarray(e['at'], float)
            if e['do'] == 'smash':
                add(self._dust(p, 1.9, n, 22, 0.5), 0.5)
                for i in range(5):
                    a = i * 1.26 + n
                    add(self._dust(p + V(math.cos(a), math.sin(a), 0) * 1.15, 0.9, n + i, 20), 0.2)
                add((26, p, lambda pn, age: fx.shards(pn, p, age, 14, 1.2, n, (112, 116, 118), V(0, 0, 1.2), 26, 0.12)))
            size = 0.95 if e['heavy'] else 0.30 if e['result'] == 'block' else 0.52
            add((6 if e['result'] != 'block' else 5, p, lambda pn, age: fx.star(pn, p, age, size, n)), 0.9)
            if self.actors[e['on']].kind == 'giant':
                add((20, p, lambda pn, age: fx.puff(pn, p, age, 0.9, n, 20, (108, 92, 128), e['away'] * 0.6, 7, 0.3)), 0.4)
        elif k == 'burst':
            j = self.joints(e['who'], e['f'] - 0.5)
            p, away = j['chest'], np.array([*e['away'], 0.0])
            body = [
                j[q] for q in ('head', 'chest', 'neck', 'waist', 'pel', 'shl', 'shr', 'ell', 'elr', 'hal', 'har', 'knl', 'knr')
            ]
            for i, q in enumerate(body[1:11:2]):
                add(
                    (
                        30,
                        q,
                        lambda pn, age, q=q, i=i: fx.puff(pn, q, age + 2, 1.7, n + i, 32, (86, 72, 108), away * 1.4, 8, 0.6),
                    ),
                    0.1,
                )
            add((70, p, lambda pn, age: fx.tatters(pn, body, age, away, n)), 0.8)
            add((7, p, lambda pn, age: fx.star(pn, p, age, 2.3, n, life=7)), 1.2)
            add((40, p, lambda pn, age: fx.embers(pn, p, age, 30, 1.8, n)), 1.0)
        elif k in ('land', 'fall'):
            add(self._dust(self.actors[e['who']].root(e['t']), 1.0 if k == 'fall' else 0.65, n))
        elif k == 'step':
            where = self.actors[e['who']].root(e['t'])
            if e['giant']:
                add(self._dust(where, 1.0, n, 18))
            else:
                add(self._dust(where, 0.34 if e['run'] else 0.18, n, 11, 0.2), 0.1)
        return out

    def _items(self, f, cam, g):
        out = []
        zz = lambda p: (np.asarray(p, float) - cam.eye) @ cam.f
        for n, e in enumerate(self.events):
            if not 0 <= f - e['f'] or f - e['f'] > 160:
                continue
            age = self.age(e, f)
            for life, p, paint, front in self.effects(e, n):
                if 0 <= age < life:
                    out.append((zz(p) - front, lambda pn, paint=paint, age=age: paint(pn, age), lighting(g, p), 'fx', None))
        if self.place['flame'] is not None:
            q = V(*self.place['flame']) - [0, 0, 0.46]
            out.append(
                (
                    zz(q),
                    lambda pn: (
                        fx.flame(pn, q, 0.62, f, wind=V(0.10 * math.sin(f * 0.2), 0.05, 0)),
                        fx.embers(pn, q + [0, 0, 0.14], f, 8, 0.7),
                    ),
                    lighting(g, q),
                    'fx',
                    None,
                )
            )
        out += self._drift(f, zz, g)
        return out

    def _drift(self, f, zz, g):
        """Lá rơi (rừng tre) hoặc tàn lửa bay (đền), quanh chỗ người đứng."""
        now = float(np.interp(f, range(self.frames + 1), self.clock)) / FPS
        mid, near, far = self.centre(f), [], []
        for a, b, c, d, e, h in self.leaf:
            fall = (c * 5.5 - now * (0.55 + 0.35 * d)) % 5.5
            p = V(mid[0] + (a - 0.5) * 13 + 0.5 * math.sin(now * 1.3 + e * 9) + now * 0.35, mid[1] + (b - 0.5) * 13, fall)
            p[0] = mid[0] + (p[0] - mid[0] + 6.5) % 13 - 6.5
            if zz(p) > 1.2:
                (near if zz(p) < zz(mid) - 0.6 else far).append((p, now * (2 + 3 * d) + h * 6.28, e))
        leafy = not self.place['wet']
        draw = lambda some: lambda pn: fx.leaves(pn, some) if leafy else fx.motes(pn, some, f)
        return [
            (zz(mid) + (-0.7 if some is near else 2.2), draw(some), lighting(g, mid), 'fx', None)
            for some in (near, far)
            if some
        ]

    def _flash(self, f):
        """Đèn loé ở chỗ chạm, sáng cả nền."""
        out = []
        for e in self.events:
            t = f - e['f']
            if e['kind'] == 'burst' and 0 <= t < 14:
                out.append((e['at'], tuple(np.array([1.0, 0.62, 0.30]) * 12 * math.exp(-t / 4))))
            elif e['kind'] == 'blow' and e['at'] is not None and 0 <= t < 6:
                k = 7 if e['heavy'] or e['do'] == 'smash' else 2.2
                out.append((np.asarray(e['at']) + [0, 0, 0.25], tuple(np.array([1.0, 0.80, 0.55]) * k * math.exp(-t / 1.8))))
        return sorted(out, key=lambda q: -q[1][0])[:3]

    def render(self, f, stage):
        W, H = stage.OW, stage.OH
        df = self.drawn(f)
        cam = self.view(f, W, H)
        now = float(np.interp(f, range(self.frames + 1), self.clock))
        flicker = 1 + 0.07 * math.sin(f * 1.9) + 0.05 * math.sin(f * 3.1 + 1)
        g = state(stage, self.sky, t=now, seed=f % 97, md=self.disc(f), dyn=self._flash(f), c=flicker)
        if self.place['wet']:
            g['rip'] = [
                (
                    *self.actors[e['who']].root(e['t'])[:2],
                    self.age(e, f) / 14,
                    1.6 if e.get('giant') or e['kind'] == 'fall' else 0.8,
                )
                for e in self.events
                if e['kind'] in ('step', 'land', 'fall') and 0 <= self.age(e, f) < 70
            ]
        away = self._offstage(f)
        figs = [self.fig(a, df) for a in self.actors.values() if a.id not in away and self.alive(a, df)]
        mono = over = None
        for e in self.blows(f, 3, 9):
            t = int(f) - int(e['f'])
            if e['at'] is None or not e['heavy'] and t != 0:
                continue
            spot = cam.proj(np.asarray(e['at'], float))[0]
            if e['heavy'] and t in (0, 1):
                mono = (*(DARK if t == 0 else RED), e['at'])
            elif e['heavy'] and t < 0:
                over = lambda cv, spot=spot: fx.speedlines(cv, W, H, spot, f, 90, 0.40, (255, 250, 236), 210, 9 * H / 1080)
            elif t > 1 and e['heavy']:
                g['zb'], g['zc'] = 0.10 * math.exp(-(t - 1) / 2.2), (spot[0] / W, 1 - spot[1] / H)
        for e in self.events:
            if e['kind'] == 'roar' and 0 <= f - e['f'] < 12:
                spot = cam.proj(self.joints(e['who'], f)['head'])[0]
                over = lambda cv, spot=spot: fx.speedlines(cv, W, H, spot, f, 60, 0.46, (240, 236, 255), 130, 7 * H / 1080)
            if e['kind'] == 'burst' and 0 <= f - e['f'] < 5:
                g['flash'] = 1.4 * math.exp(-(f - e['f']) / 2)
        items = [] if mono else self._items(df, cam, g)
        return frame(stage, cam, g, figs, items, df, None, mono, over)


def load(path):
    with open(path, encoding='utf-8') as f:
        return Fight(json.load(f))
