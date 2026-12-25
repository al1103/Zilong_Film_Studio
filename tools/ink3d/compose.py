"""Ghép một khung: ánh sáng cho nhân vật, bóng đổ, tóc và vải bay, vệt vung, rồi xếp các lớp vẽ tay theo chiều sâu lên nền 3D.

`frame` không biết phim viết bằng file cảnh hay viết tay: nơi gọi (fight.py, shots.py) đưa máy quay, người (Fig) và hiệu ứng.
"""

import math
from dataclasses import dataclass, field

import numpy as np
import skia

import places
import spray as fx
from bones import CAST, V, nrm
from people import HAIR_AT, draw
from pen import Pen, hullc, spline
from weapons import WEAPONS, ends

FPS = 24
WARM = (1, 0.80, 0.55)  # màu đèn và lửa rọi lên người


@dataclass
class Fig:
    """Một người trong khung. size: phóng to so với cỡ gốc của kiểu vẽ; before: khớp ở vài khung trước, để tô vệt vung."""

    who: str
    J: dict
    st: dict = field(default_factory=dict)
    size: float = 1.0
    before: list = field(default_factory=list)

    @property
    def look(self):
        return CAST[self.who]


# ------------------------------------------------------------------ tóc, dải lưng, vải
class Flow:
    """Tóc, dải lưng (người thường) và áo tơi (người khổng lồ) trễ theo chuyển động. Gọi step lần lượt từng khung."""

    def __init__(self, look):
        self.look = look
        self.hair = self.last = None
        self.sash = [None, None]
        self.a, self.v = np.zeros(3), np.zeros(3)  # độ trễ của vải hoặc đầu vũ khí, và tốc độ của nó

    def step(self, J, i, dt):
        return self._person(J, i, dt) if self.look['kind'] == 'person' else self._giant(J, i, dt)

    def _hair(self, J, i, dt):
        up, back = J['HR'][:, 2], -J['HR'][:, 0]
        tail = self.look['hair'] == 'tail'
        at = HAIR_AT.get(self.look['hair'], HAIR_AT['flame'])[0]
        root, L = J['head'] + J['HR'] @ V(*at) * 0.285, 0.098 if tail else 0.082
        sway = V(math.sin(i * 0.21) * 0.05, 0, 0)
        if tail:
            way = lambda k: back * (1.0 - 0.13 * k) + V(0, 0, 0.30 - 0.36 * k) + sway
        else:
            way = lambda k: up * (1.0 - 0.10 * k) + back * (0.14 + 0.13 * k) + sway
        if tail:
            rest, p = [], root
            for k in range(5):
                p = p + nrm(way(k)) * L
                rest.append(p)
        else:
            rest = [root + nrm(way(k)) * L * (k + 1) for k in range(5)]
        if self.hair is None:
            self.hair, self.hv = [r.copy() for r in rest], [np.zeros(3) for _ in rest]
        h, step = self.hair, max(dt, 0.15)
        for _ in range(2):
            for k, pull in enumerate((0.50, 0.32, 0.22, 0.16, 0.13)):
                self.hv[k] = self.hv[k] * 0.62 + (rest[k] - h[k]) * pull * step
                h[k] = h[k] + self.hv[k] * step
            p = root
            for k in range(5):
                h[k] = p = p + nrm(h[k] - p) * L
        return [p.copy() for p in h]

    def _tail(self, J, i, dt, q):
        a, n, L = J['waist'] + J['CR'] @ V(-0.10, 0.05 - 0.10 * q, -0.01), 7, (0.085, 0.070)[q]
        if self.sash[q] is None:
            hang = np.array([a + V(0, 0, -L * k) - J['H'][:, 0] * 0.02 * k for k in range(n)])
            self.sash[q] = [hang, hang.copy()]
        X, old = self.sash[q]
        for _ in range(2 if dt >= 0.05 else 0):
            v = (X - old) * 0.90
            old = X.copy()
            X = X + v + V(0, 0, -0.0042) * dt + V(math.sin(i * 0.17 + q) * 0.0010, 0.0012 * math.cos(i * 0.13), 0.0004)
            for _ in range(5):
                X[0] = a
                for k in range(1, n):
                    d = X[k] - X[k - 1]
                    c = d * (1 - L / max(np.linalg.norm(d), 1e-6))
                    if k == 1:
                        X[k] -= c
                    else:
                        X[k - 1] += c * 0.5
                        X[k] -= c * 0.5
            X[:, 2] = np.maximum(X[:, 2], 0.02)
        self.sash[q] = [X, old]
        return X.copy()

    def _person(self, J, i, dt):
        tip = J['grip'] + J['wd'] * 1.2
        vel = tip - (tip if self.last is None else self.last)
        self.last = tip
        self.v = self.v * 0.55 + (-np.clip(vel * 1.3, -1, 1) - self.a) * 0.45 * max(dt, 0.2)
        self.a = np.clip(self.a + self.v * max(dt, 0.2), -0.55, 0.55)
        return {'hair': self._hair(J, i, dt), 'sash': [self._tail(J, i, dt, q) for q in (0, 1)], 'swing': self.a.copy()}

    def _giant(self, J, i, dt):
        c = J['chest']
        vel = c - (c if self.last is None else self.last)
        self.last = c
        aim = -np.clip(vel * 4.5, -0.75, 0.75) + V(math.sin(i * 0.12) * 0.03, math.cos(i * 0.1) * 0.02, 0)
        self.v = self.v * 0.70 + (aim - self.a) * 0.24 * max(dt, 0.15)
        self.a = self.a + self.v * max(dt, 0.15)
        return {'lag': self.a.copy()}


# ------------------------------------------------------------------ ánh sáng
def moon_dir(g):
    """Hướng trăng nhìn thấy trên trời: viền sáng và bóng của người theo nó."""
    az, el = (g.get('md') or (places.MOON[0], *places.SKIES[g['sky']]['at']))[:2]
    el = max(el, 24)  # trăng thấp quá thì bóng dài hết sân
    a, e = math.radians(az), math.radians(el)
    return V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))


def lighting(g, p):
    """Hai mức màu, hướng sáng và viền cho một người (hay hiệu ứng) đứng ở p."""
    p = np.asarray(p, float)
    amb, moon, sky, far = g['amb'], g['moon'], places.SKIES[g['sky']], g['moonDir']
    lights = [(np.asarray(q), 1.25 * k, WARM) for q, k in zip(g['lampAt'], g['lamps'])]
    if g['flameAt'] is not None:
        lights.append((np.asarray(g['flameAt']) - [0, 0, 0.02], 2.6 * g['c'], WARM))
    lights += [(np.asarray(q, float), 0.30 * c[0], (1, 0.72, 0.42)) for q, c in g['dyn']]
    warm, d, total = np.zeros(3), np.zeros(3), 0.0
    for q, k, c in lights:
        if k > 0:
            v = q - p
            e = k / (1 + v @ v * 0.22)
            total += e
            d += nrm(v) * e * e
            warm += np.array(c) * e
    w = min(total / 1.5, 1.0) ** 0.7 if total > 0 else 0.0
    warm = warm / max(warm.max(), 1e-6)
    key = np.array(sky['key']) * (0.35 + 0.65 * moon) * (1 - w) + np.array([1.05, 0.97, 0.86]) * warm**0.35 * w
    shade = np.array(sky['shade']) * amb * (1 - w) + np.array([0.52, 0.45, 0.58]) * w
    side = nrm(nrm(d) * w + far * (1 - w) * 0.8) if total > 0 else far
    return {
        'key': tuple(np.minimum(key + g.get('flash', 0) * 0.4, 1.3)),
        'shade': tuple(shade),
        'dir': nrm(side + V(0, 0, 0.25)),
        'rdir': far,
        'rim': tuple(np.array(sky['rim']) * (0.30 + 0.70 * moon)),
        'rimw': 0.012 + 0.006 * moon,
    }


def tinted(L, c):
    return tuple(np.clip(np.array(c, float) * np.array(L['key']), 0, 255))


BONES = {  # đoạn xương và bề dày hai đầu, để đổ bóng
    'person': [
        ('pel', 'neck', 0.13, 0.12), ('neck', 'head', 0.06, 0.14), ('hipl', 'knl', 0.11, 0.10), ('knl', 'anl', 0.08, 0.05),
        ('hipr', 'knr', 0.11, 0.10), ('knr', 'anr', 0.08, 0.05), ('shl', 'ell', 0.06, 0.05), ('ell', 'hal', 0.05, 0.05),
        ('shr', 'elr', 0.06, 0.05), ('elr', 'har', 0.05, 0.05),
    ],
    'giant': [
        ('pel', 'chest', 0.62, 0.55), ('chest', 'neck', 0.55, 0.42), ('neck', 'head', 0.30, 0.28), ('hipl', 'knl', 0.22, 0.19),
        ('knl', 'anl', 0.18, 0.11), ('hipr', 'knr', 0.22, 0.19), ('knr', 'anr', 0.18, 0.11), ('shl', 'ell', 0.18, 0.14),
        ('ell', 'hal', 0.17, 0.15), ('shr', 'elr', 0.18, 0.14), ('elr', 'har', 0.17, 0.15),
    ],
}  # fmt: skip
SHADOW, SPAN = 1024, 22.4


def _capsule(A, B, ra, rb, L, near):
    """Bóng một đoạn xương trên mặt sân. L: hướng trăng, hoặc chỗ đặt đèn khi near."""
    o = []
    for p, r in ((A, ra), (B, rb)):
        if near:
            k = min(max(p[2], 0) / max(L[2] - p[2], 0.12), 6)
            o.append((p[:2] - (L[:2] - p[:2]) * k, r * (1 + k * 0.6)))
        else:
            o.append((p[:2] - L[:2] / L[2] * max(p[2], 0), r))
    if max(np.abs(o[0][0]).max(), np.abs(o[1][0]).max()) > 40:
        return None
    px = [((q[0] / SPAN + 0.5) * SHADOW, (q[1] / SPAN + 0.5) * SHADOW, r * SHADOW / SPAN) for q, r in o]
    return spline(hullc(px, 8), True, 0.5)


def shadows(figs, cone, g):
    """Bốn kênh nhìn từ trên xuống: bóng trăng, bóng lửa giữa sân, bóng nguồn sáng động, và quầng tối sát chân."""
    lights = [(g['moonDir'], False), (np.asarray(g['flameAt']) + [0, 0, 0.13] if g['flameAt'] is not None else None, True)]
    lights.append((np.asarray(g['dyn'][0][0], float) if g['dyn'] else None, True))
    out = np.zeros((SHADOW, SHADOW, 4), 'u1')
    white = skia.Paint(Color=skia.ColorWHITE, AntiAlias=True)
    for i, (L, near) in enumerate(lights):
        if L is None:
            continue
        a = np.zeros((SHADOW, SHADOW, 4), 'u1')
        cv = skia.Surface(a).getCanvas()
        parts = []
        for f in figs:
            parts += [(f.J[A], f.J[B], ra * f.size, rb * f.size) for A, B, ra, rb in BONES[f.look['kind']]]
            if f.look['weapon'] and f.st.get('weapon', 1):
                p, q = ends(f.J, f.look['weapon'])
                w = WEAPONS[f.look['weapon']]['tip']
                parts += [(p, q, 0.02, 0.02), (p + (q - p) * 0.75, q, w * 0.4, w)]
        if cone is not None:
            parts.append((cone[0], cone[0] + cone[1], 0.08, 0.5))
        for A, B, ra, rb in parts:
            path = _capsule(A, B, ra, rb, L, near)
            if path:
                cv.drawPath(path, white)
        out[..., i] = a[..., 0]
    a = np.zeros((SHADOW, SHADOW, 4), 'u1')
    cv = skia.Surface(a).getCanvas()
    K, mid = SHADOW / SPAN, SHADOW / 2

    def spot(p, r, alpha, blur=0):
        paint = skia.Paint(Color=skia.Color(255, 255, 255, int(alpha)), AntiAlias=True)
        if blur:
            paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        cv.drawCircle(float(p[0] * K + mid), float(p[1] * K + mid), float(r * K), paint)

    for f in figs:
        person = f.look['kind'] == 'person'
        for n in 'lr':
            p = f.J['an' + n]
            if p[2] < 0.35 * f.size:
                r = (0.16 if person else 0.30 * f.size) * (1 + p[2] / f.size)
                spot(p + f.J['fd' + n] * 0.05, r, 255 * max(1 - p[2] / 0.35 / f.size * 0.9, 0))
        p = f.J['pel']
        spot(p, 0.45 if person else 0.95 * f.size, 90 * max(1 - p[2] / 3 / f.size, 0), 6)
    if cone is not None:
        low = min(cone[0][2], (cone[0] + cone[1])[2])
        if low < 0.6:
            spot(cone[0] + cone[1] * 0.8, 0.62, 210 * (1 - low / 0.6), 4)
    out[..., 3] = a[..., 0]
    return out


# ------------------------------------------------------------------ người và vệt vung
POINTS = 'pel waist chest neck head root grip hal har ell elr shl shr hipl hipr knl knr anl anr'.split()


def _resized(cam, J, st, k):
    """Kiểu vẽ có bề dày cố định. Người to gấp k: thu máy và khớp lại k lần quanh gốc toạ độ, hình chiếu không đổi."""
    if k == 1:
        return cam, J, st
    c = object.__new__(type(cam))
    c.__dict__.update(cam.__dict__)
    c.eye, c.look = cam.eye / k, cam.look / k
    J = {n: v / k if n in POINTS else v for n, v in J.items()}
    if 'ends' in J:
        J['ends'] = tuple(p / k for p in J['ends'])
    return c, J, {**st, 'lag': st.get('lag', np.zeros(3)) / k}


def _burning(pn, f, df):
    """Đầu vũ khí đang cháy: từng lớp màu tô hết mọi lưỡi lửa rồi mới tới lớp sau."""
    fi, burn, lag = f.st['fire'], WEAPONS[f.look['weapon']]['burn'], f.st.get('swing', {}).get('lag', np.zeros(3))
    a, end = ends(f.J, f.look['weapon'])
    d = nrm(end - a)
    root, along, wind = end - d * burn, nrm(d + lag * 0.55), lag * 0.35
    for layer in range(4):
        for k in range(5):
            u = 0.10 + 0.90 * k / 4
            at = root + along * 0.66 * u
            fx.flame(pn, at, fi * (0.24 + 0.30 * u), df + k * 3, wind=wind * (0.4 + 0.6 * u), seed=k, w=0.62, only=layer)
    fx.embers(pn, root + along * burn, df, n=int(12 * fi), size=0.8 * fi, seed=4, wind=wind)


def _smear(f, cam, L, df):
    """Vệt vung vũ khí hoặc nắm đấm, khi nó đi đủ nhanh giữa hai lần vẽ."""
    if len(f.before) < 3 or not f.st.get('smear', 1):
        return None
    zz = lambda p: (p - cam.eye) @ cam.f
    name = f.look['weapon']
    if name and f.st.get('weapon', 1):
        far, near = WEAPONS[name]['smear'][1], WEAPONS[name]['smear'][0]
        A, B = [], []
        for J in f.before:
            a, end = ends(J, name)
            d = nrm(end - a)
            A.append(end - d * far)
            B.append(end - d * near)
        if np.linalg.norm(A[-1] - A[0]) <= 0.55:
            return None
        fi = f.st.get('fire', 0)
        cols = ((255, 150, 40), (255, 226, 120), (226, 70, 24)) if fi else tuple(tinted(L, c) for c in WEAPONS[name]['cols'])
        front = (A[len(A) // 2] - f.J['chest']) @ cam.f <= 0
        return zz(f.J['pel']) - (0.03 if front else -0.02), lambda pn: fx.ribbon(pn, A, B, cols, 6, df, ink=not fi)
    if f.look['kind'] != 'giant':
        return None
    n = max('lr', key=lambda n: np.linalg.norm(f.before[-1]['ha' + n] - f.before[0]['ha' + n]))
    P = [J['ha' + n] + nrm(J['ha' + n] - J['el' + n]) * 0.12 * f.size for J in f.before]
    if np.linalg.norm(P[-1] - P[0]) < 0.6 * f.size:
        return None
    side = nrm(np.cross(P[-1] - P[0], cam.f)) * 0.20 * f.size
    cols = tuple(tinted(L, c) for c in ((150, 138, 178), (222, 214, 240), (76, 66, 104)))
    return zz(P[-1]) + 0.05, lambda pn: fx.ribbon2(pn, [p + side for p in P], [p - side for p in P], cols, df)


def person_items(f, cam, g, H, df):
    """[(chiều sâu, hàm vẽ, ánh sáng, tên, cách chân lấn ra trước)] của một người."""
    zz = lambda p: (np.asarray(p) - cam.eye) @ cam.f
    L = lighting(g, f.J['chest'])
    f.st['look'] = f.look

    def paint(pn):
        c, J, st = _resized(pn.cam, f.J, f.st, f.size)
        keep, pn.cam = pn.cam, c
        draw(pn, J, st)
        pn.cam = keep
        if f.st.get('fire', 0) > 0 and f.look['weapon'] and WEAPONS[f.look['weapon']]['burn']:
            _burning(pn, f, df)

    z, back = zz(f.J['pel']), f.st.get('zb', 0)
    feet = min(zz(f.J['anl']), zz(f.J['anr'])) - 0.32 * f.size
    ys = [cam.proj(f.J[q])[0][1] / H for q in ('pel', 'anl', 'anr')]
    slope = (feet - back, ys[0], max(ys[1], ys[2], ys[0] + 0.01), 1.0) if z - back > 0.6 else None
    out = [(z - back, paint, L, f.who, slope)]
    smear = _smear(f, cam, L, df)
    if smear:
        out.append((*smear, L, f.who, None))
    return out


# ------------------------------------------------------------------ một khung
def state(stage, sky, **extra):
    """Trạng thái ánh sáng mặc định của một khung; `extra` ghi đè (tên biến ở docs/ink3d.md)."""
    g = {
        'sky': sky,
        't': 0.0,
        'lamps': [1] * 8,
        'c': 1.0,
        'amb': 1.0,
        'moon': 1.0,
        'dyn': [],
        'lampAt': stage.lamps,
        'flameAt': stage.flame,
    }
    g.update(extra)
    if g['flameAt'] is None:
        g['c'] = 0.0
    g['moonDir'] = moon_dir(g)
    return g


def _stack(items, cam, W, H, scale, df, mono, mirror=False):
    """Gộp người và hiệu ứng thành ít lớp ảnh nhất mà thứ tự che nhau vẫn đúng."""
    groups, cur = [], None
    for z, d, L, name, slope in items:
        if z < 0.08:
            continue
        main = name != 'fx'
        if cur is None or cur['low'] - z > 0.45 or (main and cur['main']):
            cur = {'low': z, 'main': main, 'it': [], 'slope': None, 'z': None}
            groups.append(cur)
        cur['low'] = min(cur['low'], z)
        cur['main'] |= main
        if slope:
            cur['slope'], cur['z'] = slope, z
        cur['it'].append((d, L, z))
    out = []
    for G in groups:
        a = np.zeros((H, W, 4), 'u1')
        cv = skia.Surface(a).getCanvas()
        if mirror:
            cv.translate(0, H)
            cv.scale(1, -1)
        cv.scale(scale, scale)
        for d, L, _ in G['it']:
            d(Pen(cv, cam, L, df, ink=1.25 if mirror else 1.0, mono=mono))
        z = G['z'] or np.mean([q[2] for q in G['it']])
        slope = G['slope'] if G['slope'] and not mirror else (0, 0, 1, 0)
        out.append({'img': a, 'z': z, 'soft': 0.10, 'zy': slope, 'fog': min(max(z - 9, 0) * 0.012, 0.35)})
    return out


def frame(stage, cam, g, figs, items=(), df=0, cone=None, mono=None, over=None):
    """Khung RGB. items: hiệu ứng thêm [(chiều sâu, hàm vẽ, chỗ, ...)]; mono: (mực, nền, tâm) cho khung chớp hai màu;
    over: hàm vẽ thẳng lên khung sau cùng."""
    W, H = stage.OW, stage.OH
    every = []
    for f in figs:
        every += person_items(f, cam, g, H, df)
    every += items
    every.sort(key=lambda q: -q[0])
    g['shm'] = shadows(figs, cone, g)
    layers = _stack(every, cam, W, H, 1.0, df, mono)
    below = _stack(every, cam.mirror(), stage.rw, stage.rh, 0.5, df, None, True) if not mono and stage.wet else []
    for q in below:
        q['gain'] = 0.62
    if over:
        a = np.zeros((H, W, 4), 'u1')
        over(skia.Surface(a).getCanvas())
        layers.append({'img': a, 'z': 0})
    if mono:
        a = np.zeros((H, W, 4), 'u1')
        a[..., :3], a[..., 3] = mono[1], 255
        centre = np.array(cam.proj(np.asarray(mono[2]))[0])
        fx.speedlines(skia.Surface(a).getCanvas(), W, H, centre, df, 70, 0.30, mono[0], 255, 16 * H / 1080)
        layers = [{'img': a, 'z': 0}] + [{**q, 'z': 0} for q in layers]
    return stage.render(cam, g, layers, below)


DARK = ((16, 10, 24), (255, 244, 214))  # khung chớp: mực đen nền kem
RED = ((255, 240, 205), (150, 28, 26))  # mực kem nền đỏ
COLD = ((10, 16, 34), (150, 214, 220))
