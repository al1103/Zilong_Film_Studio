"""Người đá khổng lồ: 40 khối đá đẽo ghép quanh lõi than hồng, và cảnh nó vỡ tung."""

import numpy as np

from engine import Rx, Ry, Rz, ball, basis, chunk, eul, nrm, tube, xf
from rig import ik
from shade import CARVED, EMBER, EYE, STONE

SHAPES = {}


def sh(name, size, seed, **k):
    SHAPES[name] = chunk(size, seed, **k)
    return name


for a in [
    ('pel', (1.15, 0.85, 0.62), 1),
    ('bel', (0.98, 0.78, 0.5), 2),
    ('chest', (1.95, 1.0, 1.05), 3),
    ('pecL', (0.92, 0.46, 0.86), 4),
    ('pecR', (0.92, 0.46, 0.86), 5),
    ('hump', (1.45, 0.75, 0.95), 6),
    ('shL', (1.0, 1.0, 0.88), 7),
    ('shR', (1.0, 1.0, 0.88), 8),
    ('head', (0.88, 0.80, 0.80), 9),
    ('brow', (1.02, 0.34, 0.22), 10),
    ('jaw', (0.76, 0.64, 0.30), 11),
    ('nose', (0.20, 0.22, 0.30), 12),
    ('cr0', (0.34, 0.34, 0.56), 13),
    ('cr1', (0.26, 0.26, 0.40), 14),
    ('cr2', (0.26, 0.26, 0.40), 15),
    ('earL', (0.17, 0.42, 0.58), 16),
    ('earR', (0.17, 0.42, 0.58), 17),
    ('ua1', (0.56, 0.56, 0.66), 18),
    ('ua2', (0.50, 0.50, 0.50), 19),
    ('fa', (0.74, 0.72, 1.0), 20),
    ('fb', (0.66, 0.64, 0.26), 21),
    ('palm', (0.80, 0.56, 0.62), 22),
    ('f0', (0.19, 0.40, 0.34), 23),
    ('f1', (0.20, 0.42, 0.36), 24),
    ('f2', (0.20, 0.42, 0.36), 25),
    ('f3', (0.18, 0.38, 0.32), 26),
    ('th', (0.22, 0.26, 0.46), 27),
    ('tg', (0.66, 0.68, 0.74), 28),
    ('sn', (0.62, 0.62, 0.74), 29),
    ('ft', (0.74, 1.05, 0.36), 30),
]:
    sh(*a, res=34 if a[0] in ('chest', 'fa', 'head', 'shL', 'shR', 'pecL', 'pecR', 'palm') else 24)
_eye = ball(1, 14, 0.0)
_gem = chunk((0.24, 0.13, 0.30), 77, cuts=14, res=22, bev=0.02, rough=0)


def solve(v, pole_left=None):
    """v: P hông, R, C, N xoay hông, ngực, đầu; hL, hR cổ tay; fL, fR bàn chân; cu (0 xoè..1 nắm) hai tay. Toạ độ sân."""
    P = v['P']
    R = eul(v['R'])
    C = R @ eul(v['C'])
    c = P + R @ np.array([0, 0, 0.40]) + C @ np.array([0, 0.05, 0.55])
    j = {'P': P, 'R': R, 'C': C, 'c': c, 'cu': v['cu']}
    j['Hd'] = C @ eul(v['N'])
    j['h'] = c + C @ np.array([0, 0.30, 0.72]) + j['Hd'] @ np.array([0, 0.08, 0.42])
    for s, n in ((-1, 'L'), (1, 'R')):
        S = c + C @ np.array([s * 1.16, 0.02, 0.42])
        pole = pole_left if n == 'L' and pole_left is not None else C @ nrm([s * 0.9, -0.35, -0.25])
        E, W = ik(S, v['h' + n], 1.35, 1.40, pole, 1.5)
        j['S' + n], j['E' + n], j['W' + n] = S, E, W
        Hp = P + R @ np.array([s * 0.42, 0, -0.18])
        K, F = ik(Hp, v['f' + n], 0.86, 0.86, nrm(R @ np.array([s * 0.35, 1, 0.1])), 1.4)
        j['H' + n], j['K' + n], j['F' + n] = Hp, K, F
    j['gem'] = j['h'] + j['Hd'] @ np.array([0, 0.45, 0.33])
    return j


def stones(j):
    """[(hình, xoay, chỗ, cỡ, chất liệu)] của từng khối đá."""
    o = []
    a = lambda n, R, t, s=1.0, m=STONE: o.append((n, R, np.asarray(t, float), s, m))
    P, R, C, c, h, Hd = j['P'], j['R'], j['C'], j['c'], j['h'], j['Hd']
    L = lambda M, b, v: b + M @ np.array(v, float)
    a('pel', R, L(R, P, (0, 0, -0.05)))
    a('bel', R, L(R, P, (0, 0.02, 0.45)))
    a('chest', C, L(C, c, (0, -0.10, 0.10)))
    a('pecL', C, L(C, c, (-0.50, 0.46, 0.16)), 1.0, CARVED)
    a('pecR', C, L(C, c, (0.50, 0.46, 0.16)), 1.0, CARVED)
    a('hump', C, L(C, c, (0, -0.55, 0.48)))
    a('head', Hd, L(Hd, h, (0, 0, 0.06)))
    a('brow', Hd, L(Hd, h, (0, 0.36, 0.13)))
    a('jaw', Hd, L(Hd, h, (0, 0.20, -0.38)))
    a('nose', Hd, L(Hd, h, (0, 0.45, -0.07)))
    a('cr0', Hd, L(Hd, h, (0, -0.08, 0.62)))
    a('cr1', Hd @ Ry(-18), L(Hd, h, (-0.30, -0.08, 0.50)))
    a('cr2', Hd @ Ry(18), L(Hd, h, (0.30, -0.08, 0.50)))
    a('earL', Hd, L(Hd, h, (-0.54, -0.05, 0.0)))
    a('earR', Hd, L(Hd, h, (0.54, -0.05, 0.0)))
    for s, n in ((-1, 'L'), (1, 'R')):
        S, E, W = j['S' + n], j['E' + n], j['W' + n]
        q = np.linalg.norm(E - S) / 1.35
        q2 = np.linalg.norm(W - E) / 1.40
        a('sh' + n, C, L(C, S, (s * 0.10, 0, 0.14)))
        M = basis(E - S, C @ np.array([1.0, 0, 0]))
        a('ua1', M, S + (E - S) * 0.48, (1, 1, q))
        a('ua2', M, S + (E - S) * 0.88, (1, 1, q))
        M = basis(W - E, C @ np.array([1.0, 0, 0]))
        d = nrm(W - E)
        a('fa', M, E + (W - E) * 0.50, (1, 1, q2))
        a('fb', M, E + (W - E) * 0.93, (1, 1, q2), CARVED)
        k = j['cu'][0 if n == 'L' else 1]
        fs = 1.2
        a('palm', M, W + d * 0.40, fs)
        fy = -1 if n == 'L' else 1
        for i in range(4):
            x = (i - 1.5) * 0.205
            ang = k * 82
            Rf = M @ Ry((i - 1.5) * 13 * (1 - k)) @ Rx(ang * fy)
            base = np.array([x * (1 + 0.25 * (1 - k)), 0, 0.66]) * fs
            t = W + M @ base + Rf @ np.array([0, 0, 0.20 * fs])
            a('f%d' % i, Rf @ Rx(90), t, (fs, fs * (1.0 + 0.35 * (1 - k)), fs))
        a('th', M @ Ry(-s * (38 - 30 * k)), W + M @ np.array([-s * (0.46 - 0.05 * k), fy * -0.12 * k, 0.52]) * fs, fs)
        a('tg', basis(j['K' + n] - j['H' + n], R @ np.array([1.0, 0, 0])), (j['H' + n] + j['K' + n]) / 2)
        a('sn', basis(j['F' + n] - j['K' + n], R @ np.array([1.0, 0, 0])), j['K' + n] + (j['F' + n] - j['K' + n]) * 0.52)
        a('ft', R @ Rz(s * -10), j['F' + n] + R @ np.array([0, 0.16, -0.02]))
    return o


def draw(S, o, lid=200):
    for i, (n, R, t, s, m) in enumerate(o):
        S.add(xf(SHAPES[n], R, t, s), m, lid + i)


def core(S, j, lid=300):
    """Mắt, đá quý trên trán và lõi than nối các khớp."""
    h, Hd = j['h'], j['Hd']
    hd = lambda v: h + Hd @ np.array(v, float)
    for i, s in enumerate((-1, 1)):
        S.add(xf(_eye, Hd @ Ry(s * 14), hd((s * 0.225, 0.40, -0.045)), (0.125, 0.075, 0.050)), EYE, lid + i, False)
    S.add(xf(_gem, Hd, hd((0, 0.45, 0.33))), EYE, lid + 2, False)
    c, C, P = j['c'], j['C'], j['P']
    S.add(
        tube([P, P + (c - P) * 0.5, c, c + C @ np.array([0, 0.2, 0.6]), h], [0.30, 0.34, 0.36, 0.26, 0.22], 14),
        EMBER,
        lid + 3,
        False,
    )
    S.add(xf(_eye, C, c + C @ np.array([0, 0.50, 0.14]), 0.20), EMBER, lid + 4, False)
    for n in 'LR':
        S.add(
            tube([c + (j['S' + n] - c) * 0.4, j['S' + n], j['E' + n], j['W' + n]], [0.18, 0.17, 0.15, 0.16], 12),
            EMBER,
            lid + 5,
            False,
        )
        S.add(tube([j['H' + n], j['K' + n], j['F' + n]], 0.15, 12), EMBER, lid + 6, False)


def shatter(j, start, frames, away=(0.0, 1.0), seed=12, rate=None):
    """Vỡ tung từ khung `start`: mỗi khung một danh sách khối đá như stones(). away: hướng bay trên sân (đơn vị);
    rate(khung): tốc độ truyện ở khung đó (quay chậm), mặc định 1."""
    st = stones(j)
    r = np.random.default_rng(seed)
    n = len(st)
    aw = np.array([away[0], away[1], 0.0])
    sim = []
    pos = np.array([s[2] for s in st])
    R = [s[1] for s in st]
    rad = np.array([0.38 * np.mean(SHAPES[s[0]][0].max(0) - SHAPES[s[0]][0].min(0)) for s in st])
    d = pos - j['gem']
    L = np.linalg.norm(d, axis=1)
    V = nrm(d + aw * 0.55 + [0, 0, 0.25]) * (5.2 / (1 + L * 0.55))[:, None] + r.normal(0, 0.5, (n, 3))
    V += aw * 1.7
    V[:, 2] += 1.9 * np.exp(-L * 0.5)
    V += 0.25 * np.outer(V @ [aw[1], -aw[0], 0], [aw[1], -aw[0], 0])  # toả thêm sang hai bên
    W = r.normal(0, 1.0, (n, 3)) * (150 / (rad + 0.3))[:, None] * 0.6
    ang = np.zeros((n, 3))
    delay = start + 1 + L * 0.55
    leg = np.array([s[0] in ('tg', 'sn', 'ft', 'pel') for s in st])
    V[leg] *= 0.35
    W[leg] *= 0.4
    for f in range(start, frames):
        k_ = 1.0 if rate is None else rate(f)
        for s in range(4):
            dt = 1 / 96 * k_
            a = (f + s / 4) >= delay
            V[a, 2] -= 9.8 * dt * 1.15
            pos[a] += V[a] * dt
            ang[a] += W[a] * dt
            for k in np.where(a & (pos[:, 2] < rad) & (V[:, 2] < 0))[0]:
                pos[k, 2] = rad[k]
                V[k] *= [0.55, 0.55, -0.26]
                W[k] *= 0.45
                if abs(V[k, 2]) < 0.5:
                    V[k, 2] = 0
                    W[k] *= 0.3
                    V[k] *= 0.6
            if s == 0:  # tách các khối để đá không lún vào nhau
                D = pos[:, None] - pos[None]
                q = np.linalg.norm(D, axis=2) + np.eye(n) * 9
                ov = np.clip((rad[:, None] + rad[None]) * 0.80 - q, 0, None) * (a[:, None] & a[None]) * 0.16
                pos += (D / q[..., None] * ov[..., None]).sum(1) * min(1, (f - start) / 8)
                pos[:, 2] = np.maximum(pos[:, 2], rad * 0.75)
        jit = 0.018 * (f <= delay)[:, None] * r.normal(size=(n, 3))
        sim.append([(s[0], eul(ang[k]) @ R[k], pos[k] + jit[k], s[3], s[4]) for k, s in enumerate(st)])
    return sim
