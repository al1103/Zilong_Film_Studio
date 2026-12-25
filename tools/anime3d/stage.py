"""Bối cảnh: sân gạch (nứt được khi bị đấm), cổng đình, đèn đá, bụi tre, và bộ dựng sẵn theo tên."""

import math

import numpy as np

from engine import Rx, Ry, Rz, ball, box, nrm, tube, xf
from shade import LEAF, LGLOW, LSTONE, ROOF, WOOD

T = 0.9


def tiles():
    r = np.random.default_rng(5)
    I = [(i, j) for i in range(-13, 13) for j in range(-9, 19)]
    h = T / 2 - 0.018
    b = 0.03
    v = np.array(
        [
            (-h, -h, -b),
            (h, -h, -b),
            (h, h, -b),
            (-h, h, -b),
            (-h + b, -h + b, 0),
            (h - b, -h + b, 0),
            (h - b, h - b, 0),
            (-h + b, h - b, 0),
            (-h, -h, -0.2),
            (h, -h, -0.2),
            (h, h, -0.2),
            (-h, h, -0.2),
        ]
    )
    F = [(4, 5, 6), (4, 6, 7)]
    for k in range(4):
        a, c = k, (k + 1) % 4
        F += [(a, c, c + 4), (a, c + 4, a + 4), (a + 8, c + 8, c), (a + 8, c, a)]
    F = np.array(F)
    V = v[F].reshape(-1, 3)
    fn = np.cross(V[1::3] - V[0::3], V[2::3] - V[0::3])
    fn = nrm(fn)
    N = np.repeat(fn, 3, 0)
    N *= np.where((N @ np.array([0, 0, 1.0]))[:, None] < -0.01, -1, 1)
    return I, V, N, r.normal(0, 1, (len(I), 6)), np.arange(len(V)).reshape(-1, 3)


TI = tiles()


def ground(f, craters=()):
    """Sân gạch ở khung f. craters: [(tâm, khung nứt, bán kính, độ mạnh)]."""
    I, V, N, r, F = TI
    Vs = []
    Ns = []
    Os = []
    for k, (i, j) in enumerate(I):
        c = np.array([(i + 0.5) * T, (j + 0.5) * T, 0])
        R = np.eye(3)
        z = r[k, 0] * 0.006
        tilt = r[k, 1:3] * 0.35
        for cen, f0, rad, am in craters:
            d = c[:2] - cen[:2]
            L = np.linalg.norm(d)
            if L < rad * 1.6 and f >= f0 + L * 0.8:
                t = f - f0 - L * 0.8
                q = (1 - math.exp(-t / 1.2)) * (1 + 0.7 * math.exp(-t / 3.0) * math.cos(t * 0.9))
                fo = math.exp(-((L / rad) ** 2) * 1.3)
                if L < 0.62:
                    z -= 0.16 * q * am
                    tilt = tilt + r[k, 1:3] * 7 * q
                else:
                    z += (0.17 * fo + 0.05 * r[k, 3] * fo) * q * am
                    u = d / (L + 1e-6)
                    tilt = tilt + np.array([u[1], -u[0]]) * (-27 * fo * q * am) + r[k, 1:3] * 6 * fo * q * am
        R = Rx(tilt[0]) @ Ry(tilt[1]) @ Rz(r[k, 4] * 0.5)
        Vs.append(V @ R.T + c + [0, 0, z])
        Ns.append(N @ R.T)
        Os.append(np.c_[(V[:, :2] / T * 0.96) + [i + 0.5, j + 0.5], V[:, 2]])
    n = len(V)
    return (
        np.concatenate(Vs),
        np.concatenate(Ns),
        np.concatenate([F + n * k for k in range(len(I))]).astype(np.int32),
        np.concatenate(Os),
    )


def roof(w, d, h, z, up=0.55, n=28):
    a = np.linspace(-1, 1, n)
    X, Y = np.meshgrid(a, a, indexing='ij')
    Z = z + h * (1 - np.abs(Y)) ** 1.35 + up * (np.abs(X) ** 5) * (abs(Y) ** 2) + 0.12 * abs(X) ** 4
    P = np.stack([X * w / 2, Y * d / 2, Z], -1)
    du = np.gradient(P, axis=0)
    dv = np.gradient(P, axis=1)
    N = nrm(np.cross(du, dv))
    id = np.arange(n * n).reshape(n, n)
    f = np.concatenate(
        [
            np.stack([id[:-1, :-1], id[1:, :-1], id[1:, 1:]], -1).reshape(-1, 3),
            np.stack([id[:-1, :-1], id[1:, 1:], id[:-1, 1:]], -1).reshape(-1, 3),
        ]
    )
    P = P.reshape(-1, 3)
    return P, N.reshape(-1, 3), f.astype(np.int32), P.copy()


def gate(y=15.0, x0=0.0, yaw=0):
    m = []
    for x in (-3.6, -1.6, 1.6, 3.6):
        m.append((xf(box((0.55, 0.55, 4.6 if abs(x) < 2 else 3.4)), None, (x, 0, 2.3 if abs(x) < 2 else 1.7)), LSTONE))
    m += [
        (roof(4.9, 2.6, 1.0, 4.5), ROOF),
        (xf(box((3.9, 0.6, 0.5)), None, (0, 0, 4.35)), WOOD),
        (roof(3.4, 2.1, 0.95, 5.9), ROOF),
        (xf(box((2.4, 1.2, 0.8)), None, (0, 0, 5.5)), WOOD),
    ]
    for s in (-1, 1):
        m += [
            (xf(roof(2.9, 2.2, 0.8, 3.3), None, (s * 2.75, 0, 0)), ROOF),
            (xf(box((2.2, 0.5, 0.4)), None, (s * 2.7, 0, 3.2)), WOOD),
            (xf(box((9, 0.4, 1.5)), None, (s * 8.4, 0, 0.75)), LSTONE),
        ]
    R = Rz(yaw)
    return [((xf(a, R, R @ np.array([0, 0, 0]) + np.array([x0, y, 0]))), b) for a, b in m]


def lantern(p):
    m = [
        (xf(box((0.62, 0.62, 0.22)), None, (0, 0, 0.11)), LSTONE),
        (tube([(0, 0, 0.2), (0, 0, 0.85)], [0.15, 0.12], 8), LSTONE),
        (xf(box((0.55, 0.55, 0.10)), None, (0, 0, 0.9)), LSTONE),
        (xf(ball(1, 8, 0), None, (0, 0, 1.13), 0.15), LGLOW),
    ]
    for a in (-1, 1):
        for b in (-1, 1):
            m.append((xf(box((0.08, 0.08, 0.36)), None, (a * 0.2, b * 0.2, 1.13)), LSTONE))
    m += [(xf(roof(0.95, 0.95, 0.30, 1.30, 0.12, 12)), LSTONE), (xf(ball(1, 8, 0), None, (0, 0, 1.62), 0.09), LSTONE)]
    return [(xf(a, None, p), b) for a, b in m]


def bamboo(p, seed, n=7):
    r = np.random.default_rng(seed)
    m = []
    Vs = []
    for i in range(n):
        b = np.array([p[0] + r.normal(0, 0.7), p[1] + r.normal(0, 0.7), 0])
        h = r.uniform(5.5, 9)
        l = r.normal(0, 0.9, 2)
        t = np.linspace(0, 1, 9)
        pts = b + np.c_[l[0] * t**2, l[1] * t**2, h * t - 0.5 * t**3]
        m.append((tube(pts, np.linspace(0.055, 0.018, 9), 7), LEAF))
        for k in range(46):
            q = r.uniform(0.35, 1)
            c = np.array([np.interp(q, t, pts[:, a]) for a in range(3)])
            d = nrm(np.array([r.normal(), r.normal(), -0.55]))
            c = c + d * r.uniform(0.05, 0.5)
            L = r.uniform(0.35, 0.7)
            s = nrm(np.cross(d, r.normal(size=3))) * L * 0.10
            Vs += [c, c + d * L * 0.4 + s, c + d * L, c + d * L * 0.4 - s]
    V = np.array(Vs)
    k = np.arange(len(V) // 4)[:, None] * 4
    F = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]]).astype(np.int32)
    N = np.repeat(nrm(np.cross(V[1::4] - V[0::4], V[2::4] - V[0::4])), 4, 0)
    m.append(((V, N, F, V.copy()), LEAF))
    return m


LANTERNS = [(-3.3, 5.2, 0), (3.5, 5.6, 0), (-3.9, -0.4, 0), (-3.1, 9.5, 0), (3.1, 9.5, 0)]


def temple_yard():
    """Sân đình: hai cổng, năm đèn đá, tre hai bên, tường bên trái. Trả về (vật, đèn, vật cản [(x, y, bán kính)])."""
    q = gate(15.0) + gate(-15.0, 0, 180)
    for p in LANTERNS:
        q += lantern(p)
    for k, p in enumerate([(-8, 3), (-8.5, -2), (-9, 7.5), (7.8, 8), (-7, 11), (8.6, 3.5), (7.5, 12), (-9.5, 0.5)]):
        q += bamboo(p, k)
    q += [(xf(box((0.4, 40, 1.4)), None, (-11.5, 0, 0.7)), LSTONE), (xf(roof(1.2, 40, 0.4, 1.4, 0), None, (-11.5, 0, 0)), ROOF)]
    return q, [(x, y, 1.15) for x, y, _ in LANTERNS], [(x, y, 0.45) for x, y, _ in LANTERNS]


def bamboo_grove():
    """Rừng tre: vòng tre kín quanh khoảng sân trống, hai đèn đá ở xa."""
    lamps = [(-4.6, 6.2, 0), (4.9, -5.4, 0)]
    q = []
    for p in lamps:
        q += lantern(p)
    n = 22
    for k in range(n):
        a = 2 * math.pi * k / n
        far = 8.2 if k % 2 else 10.4
        q += bamboo((far * math.cos(a), far * math.sin(a)), 40 + k, 6)
    return q, [(x, y, 1.15) for x, y, _ in lamps], [(x, y, 0.45) for x, y, _ in lamps]


SETS = {'temple-yard': temple_yard, 'bamboo-grove': bamboo_grove}
