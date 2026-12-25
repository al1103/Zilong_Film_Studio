"""Dáng người: khớp xương 3D chỉ để giữ phối cảnh, bàn chân và tầm đòn; hình nhân vật do people.py vẽ lại từng khung."""

import numpy as np, math

V = lambda *a: np.array(a, float)


def nrm(v):
    return v / max(np.linalg.norm(v), 1e-9)


def rot(axis, a):
    x, y, z = nrm(np.asarray(axis, float))
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array(
        [
            [c + x * x * C, x * y * C - z * s, x * z * C + y * s],
            [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
            [z * x * C - y * s, z * y * C + x * s, c + z * z * C],
        ]
    )


def adir(az, el):
    a, e = math.radians(az), math.radians(el)
    return V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))


def ik(a, b, l1, l2, pole, stretch=1.35):
    d = b - a
    L = np.linalg.norm(d)
    mx = (l1 + l2) * 0.998
    if L > mx:
        k = min(L / mx, stretch)
        l1 *= k
        l2 *= k
    L2 = min(max(L, abs(l1 - l2) + 0.02), (l1 + l2) * 0.9995)
    u = d / max(L, 1e-6)
    b2 = a + u * L2 if L > (l1 + l2) else b
    x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    p = pole - u * (pole @ u)
    p = nrm(p)
    return a + u * x + p * h, b2


SPEC = {
    'person': dict(hip=0.085, sh=0.17, spine=0.44, neck=0.075, head=0.285, ua=0.27, fa=0.27, th=0.41, sn=0.42, ank=0.07),
    'giant': dict(hip=0.19, sh=0.50, spine=0.92, neck=0.03, head=0.50, ua=0.56, fa=0.58, th=0.47, sn=0.47, ank=0.10),
}
CAST = {}  # tên nhân vật -> {'kind': 'person' hoặc 'giant', 'weapon', 'hair', 'hat', 'mark', 'colors'}; people.py ghi vào


def kind(who):
    return CAST[who]['kind'] if who in CAST else who


DEF = dict(
    p=(0, 0),
    h=0,
    z=0.82,
    air=0,
    lean=5,
    side=0,
    tw=0,
    ht=0,
    bend=8,
    hd=(0, 0, 0),
    g=(0.35, -0.05, 1.0),
    d=(20, 30),
    lo=-0.45,
    lh=None,
    fl=(0.12, 0.14, 0, 10, 0),
    fr=(-0.12, -0.14, 0, -25, 0),
    sq=1.0,
    el=0.0,
    er=0.0,
    spin=0.0,
    flip=0.0,
    gz=0.0,
)
NUM = [
    'p',
    'h',
    'z',
    'air',
    'lean',
    'side',
    'tw',
    'ht',
    'bend',
    'hd',
    'g',
    'd',
    'lo',
    'lh',
    'fl',
    'fr',
    'sq',
    'el',
    'er',
    'spin',
    'flip',
    'gz',
]


def solve(P, who):
    """P: tư thế đã nội suy; chân ở toạ độ thế giới nếu có 'FL', 'FR' (x, y, z, yaw, pitch)."""
    S = SPEC[kind(who)]
    h = math.radians(P['h'])
    H = rot((0, 0, 1), h + math.radians(P['spin']))
    lambda v: H @ np.asarray(v, float)
    root = V(P['p'][0], P['p'][1], P.get('gz', 0))
    pel = root + V(0, 0, P['z'] + P['air'])
    B = rot(H @ V(0, 1, 0), math.radians(P['flip']))  # lộn vòng
    hipR = B @ rot((0, 0, 1), math.radians(P['ht'])) @ H
    side = rot(H @ V(1, 0, 0), math.radians(P['side']))
    lean = rot(H @ V(0, 1, 0), math.radians(P['lean']))
    sp0 = B @ side @ lean
    bend = rot(H @ V(0, 1, 0), math.radians(P['bend']))
    up1 = sp0 @ V(0, 0, 1)
    up2 = B @ side @ bend @ lean @ V(0, 0, 1)
    L = S['spine'] * P['sq']
    waist = pel + up1 * L * 0.36
    chest = waist + nrm(up1 + up2) * L * 0.38
    neck = chest + up2 * L * 0.26
    CR = B @ side @ bend @ lean @ rot((0, 0, 1), math.radians(P['tw'])) @ H  # khung ngực
    J = dict(pel=pel, waist=waist, chest=chest, neck=neck, hipR=hipR, CR=CR, root=root, up=up2, H=H)
    for s, n in ((1, 'l'), (-1, 'r')):
        J['hip' + n] = pel + hipR @ V(0, s * S['hip'], -0.02)
        J['sh' + n] = neck + CR @ V(0, s * S['sh'], -0.05 * S['spine'] / 0.44)
    yaw, pit, rol = [math.radians(a) for a in P['hd']]
    HR = B @ (rot((0, 0, 1), h + yaw + math.radians(P['spin'])) @ rot((0, 1, 0), pit) @ rot((1, 0, 0), rol))
    J['HR'] = HR
    J['head'] = neck + nrm(up2 * 0.6 + HR @ V(0.25, 0, 0.75)) * (S['neck'] + S['head'] * 0.42)
    # vũ khí: tay phải nắm tại g, hướng d
    g = root + V(0, 0, P['air']) + H @ np.asarray(P['g'], float)
    if P['flip']:
        g = pel + B @ (g - pel)
    wd = B @ H @ adir(*P['d']) if 'WD' not in P else np.asarray(P['WD'], float)
    J['grip'] = g
    J['wd'] = wd
    lh = P['lh']
    t = (g + wd * P['lo']) if P.get('two', 1) else root + V(0, 0, P['air']) + H @ np.asarray(lh, float)
    if P['flip'] and not P.get('two', 1):
        t = pel + B @ (t - pel)
    for n, s, tg, el in (('r', -1, g, P['er']), ('l', 1, t, P['el'])):
        pole = CR @ V(-0.35, s * (0.55 + el), -0.8 + el * 1.2)
        J['el' + n], J['ha' + n] = ik(J['sh' + n], tg, S['ua'], S['fa'], pole)
    for n, s, k in (('l', 1, 'FL'), ('r', -1, 'FR')):
        f = P[k]
        an = V(f[0], f[1], f[2] + S['ank'])
        fd = V(math.cos(f[3]), math.sin(f[3]), 0)
        pt = math.radians(f[4])
        J['kn' + n], a2 = ik(J['hip' + n], an, S['th'], S['sn'], nrm(fd + hipR @ V(0.5, s * 0.25, 0.15)), 1.25)
        J['an' + n] = a2
        J['fd' + n] = fd * math.cos(pt) - V(0, 0, 1) * math.sin(pt)
        J['fu' + n] = fd * math.sin(pt) + V(0, 0, 1) * math.cos(pt)
    return J


EASE = {
    'lin': lambda t: t,
    'io': lambda t: t * t * (3 - 2 * t),
    'in': lambda t: t**2.6,
    'out': lambda t: 1 - (1 - t) ** 2.6,
    'snap': lambda t: 1 - (1 - t) ** 5,
    'whip': lambda t: t**4.5,
    'over': lambda t: 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2,
    'hold': lambda t: 0.0 if t < 1 else 1.0,
}
PLACE = {'height': lambda x, y: 0.0}  # places.use() đổi: cao độ mặt sân tại (x, y)


def ground(x, y):
    return PLACE['height'](x, y)


class Track:
    """Khoá tư thế: (khung, dict, kiểu đi tới khoá này). fl/fr=None: giữ chân đang dậm ở đất."""

    def __init__(s, who, keys, base=None):
        s.who = who
        s.k = []
        cur = dict(DEF)
        cur.update(base or {})
        foot = {}

        def G(x, y, z, a, b):
            return (
                x,
                y,
                z
                + (q['air'] if q['air'] > 0.02 else 0)
                + (q['gzz'] if q.get('gzz') is not None else ground(x, y) if q['air'] < 0.02 and z < 0.5 else 0),
                a,
                b,
            )

        for t, d, e in keys:
            cur = dict(cur)
            cur.update({k: v for k, v in d.items()})
            q = dict(cur)
            H = math.radians(q['h'])
            c, sn = math.cos(H), math.sin(H)
            for a, A in (('fl', 'FL'), ('fr', 'FR')):
                if a in d and d[a] is not None or A not in foot:
                    f = cur[a] if cur[a] is not None else DEF[a]
                    foot[A] = G(
                        q['p'][0] + c * f[0] - sn * f[1], q['p'][1] + sn * f[0] + c * f[1], f[2], H + math.radians(f[3]), f[4]
                    )
                elif q['air'] > 0.02 and not d.get('plant'):  # đang bay: chân theo người
                    f = cur[a] or DEF[a]
                    foot[A] = G(
                        q['p'][0] + c * f[0] - sn * f[1], q['p'][1] + sn * f[0] + c * f[1], f[2], H + math.radians(f[3]), f[4]
                    )
                q[A] = foot[A]
            q['gz'] = q['gzz'] if q.get('gzz') is not None else ground(*q['p'])
            s.k.append((t, q, e))

    def at(s, t):
        K = s.k
        if t <= K[0][0]:
            return dict(K[0][1])
        for i in range(1, len(K)):
            if t <= K[i][0]:
                t0, a, _ = K[i - 1]
                t1, b, e = K[i]
                u = EASE[e]((t - t0) / (t1 - t0))
                lin = (t - t0) / (t1 - t0)
                o = {}
                for n in NUM:
                    x, y = a[n], b[n]
                    if n in ('fl', 'fr'):
                        continue
                    if n == 'd':
                        p, q = adir(*x), adir(*y)
                        w = math.acos(max(-1, min(1, p @ q)))
                        if w > 3.0:
                            q = nrm(q + V(0, 0, 0.3))
                            w = math.acos(max(-1, min(1, p @ q)))
                        v = p if w < 1e-3 else (math.sin((1 - u) * w) * p + math.sin(u * w) * q) / math.sin(w)
                        if b.get('arc'):
                            v = nrm(v + V(*b['arc']) * math.sin(math.pi * min(max(u, 0), 1)))
                        o['d'] = (math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(max(-1, min(1, v[2])))))
                    elif x is None or y is None:
                        o[n] = y if x is None else x
                    elif isinstance(x, (tuple, list)):
                        o[n] = tuple(p + (q - p) * u for p, q in zip(x, y))
                    else:
                        o[n] = x + (y - x) * u
                for A in ('FL', 'FR'):
                    f, g = a[A], b[A]
                    mv = math.hypot(g[0] - f[0], g[1] - f[1])
                    w = min(max((u if e != 'lin' else lin), 0), 1)
                    lift = (
                        0.10 * min(mv / 0.5, 1.6) * math.sin(math.pi * w)
                        if o['air'] < 0.02 and mv > 0.04 and not b.get('slide')
                        else 0
                    )
                    dy = (g[3] - f[3] + math.pi) % (2 * math.pi) - math.pi
                    o[A] = (
                        f[0] + (g[0] - f[0]) * w,
                        f[1] + (g[1] - f[1]) * w,
                        f[2] + (g[2] - f[2]) * w + lift,
                        f[3] + dy * w,
                        f[4] + (g[4] - f[4]) * w,
                    )
                if o['air'] > 0 and b.get('jump'):
                    pass
                for n in ('two', 'ex', 'hand', 'state'):
                    o[n] = (b if u >= 0.5 else a).get(n, 1 if n == 'two' else None)
                if b.get('hop'):
                    h = b['hop'] * 4 * lin * (1 - lin)
                    o['air'] += h
                    o['FL'] = (*o['FL'][:2], o['FL'][2] + h, *o['FL'][3:])
                    o['FR'] = (*o['FR'][:2], o['FR'][2] + h, *o['FR'][3:])
                return o
        return dict(K[-1][1])
