"""Phim mẫu "danh-nhau-5s" (25/12/2026): cô gái nón lá đánh người đá khổng lồ, 5 giây, 120 khung.

Đây là cách viết tay bằng Python: mọi khoá chuyển động, máy quay và hiệu ứng đặt từng khung. Phim mới thì viết file cảnh JSON
(docs/anime3d.md), không cần chép file này.
Diễn biến theo khung: 14 nắm đấm xuống đất; 28-39 chạy lên tay; 41 người đá tự đập vai, nón bay; 44-62 quay chậm trước trăng;
66 gậy trúng trán; 77 vỡ; 86 tiếp đất; 104 nón rơi về đầu.
"""

import math

import numpy as np

import fx
import giant
import human
import shade
import stage
from engine import Cam, Rx, Ry, Rz, Scene, eul, nrm, tube
from render import shake
from rig import Keys, cloth, ease

NF = 120
CR = np.array([0.38, -1.62, 0.0])  # hố nứt của cú đấm
HIT = 66
BREAK = 77
LAND = 86
HERO = 3000
HK = Keys()
GK = Keys()
# ---------------------------------------------------------------- khoá của cô gái
HK.k(
    0,
    P=(0.30, -2.05, 0.80),
    R=(-28, -8, 0),
    C=(14, -6, 0),
    N=(18, 20, 0),
    sc=(0.30, -0.12, 0.08),
    sd=(0.18, -0.82, 0.40),
    gR=0.05,
    gL=None,
    hL=('l', -0.20, 0.40, 0.42),
    fR=('w', 0.58, -2.40, 0.07),
    fL=('w', 0.02, -1.66, 0.07),
    ex=1,
)
HK.k(
    9,
    P=(0.36, -2.15, 0.62),
    R=(-34, -14, 0),
    C=(18, -10, 0),
    N=(20, 32, 0),
    sc=(0.30, -0.16, 0.10),
    sd=(0.2, -0.8, 0.42),
    hL=('l', -0.24, 0.36, 0.36),
    fR=('w', 0.58, -2.40, 0.07),
    fL=('w', 0.02, -1.66, 0.07),
)
HK.k(11, 'i', P=(0.05, -2.12, 0.60), R=(20, -18, -26), fR=('w', 0.44, -2.32, 0.07), fL=('l', -0.48, 0.05, -0.50))
HK.k(
    14,
    'o',
    P=(-0.98, -2.02, 0.50),
    R=(-32, -10, 16),
    C=(-12, -8, 6),
    N=(-10, 20, 0),
    fR=('w', -0.42, -2.12, 0.07),
    fL=('w', -1.42, -1.80, 0.07),
    sc=(0.34, -0.12, 0.12),
    sd=(0.3, -0.7, 0.45),
    hL=('l', -0.42, 0.20, -0.28),
)
HK.k(
    20,
    'o',
    P=(-1.18, -2.0, 0.52),
    R=(-62, -12, 8),
    C=(-6, -8, 0),
    N=(0, 18, 0),
    fR=('w', -0.80, -2.12, 0.07),
    fL=('w', -1.42, -1.72, 0.07),
    hL=('l', -0.30, 0.30, -0.10),
)
HK.k(
    24,
    's',
    P=(-1.12, -1.98, 0.43),
    R=(-72, -28, 0),
    N=(0, 34, 0),
    fR=('w', -0.86, -2.10, 0.07),
    fL=('w', -1.40, -1.74, 0.07),
    hL=('l', -0.40, -0.12, 0.02),
)
HK.k(
    27,
    'l',
    P=(-0.42, -1.86, 1.30),
    R=(-60, -24, 0),
    fR=('l', 0.10, -0.32, -0.62),
    fL=('l', -0.10, 0.34, -0.42),
    hL=('l', -0.36, 0.30, 0.42),
)
# shot B: feet are procedural while running (see run())
HK.k(
    29,
    'l',
    P=(0.25, -1.62, 1.66),
    R=(-22, -30, 0),
    C=(0, -4, 0),
    N=(0, 26, 0),
    sc=(0.32, -0.14, 0.06),
    sd=(0.12, -0.9, 0.16),
    fR=('l', 0.1, 0.2, -0.7),
    fL=('l', -0.1, -0.3, -0.6),
)
HK.k(38, 'l', R=(-14, -28, 0), ex=1)
HK.k(39, 'l', P=(1.05, 1.05, 3.92), fR=('l', 0.12, 0.06, -0.58), fL=('l', -0.12, 0.02, -0.52))
HK.k(40, 'o', P=(1.05, 1.08, 3.78), R=(4, -10, 0), N=(0, 10, 0), C=(0, -10, 0), ex=2, hL=('l', -0.40, -0.10, 0.05))
HK.k(
    43,
    'o',
    P=(0.72, 0.62, 5.35),
    R=(26, 22, -10),
    C=(8, 16, 0),
    N=(0, -6, 0),
    sc=(0.20, 0.02, 0.66),
    sd=(-0.25, -0.88, 0.35),
    hL=('l', -0.42, 0.26, 0.55),
    fR=('l', 0.14, -0.30, -0.62),
    fL=('l', -0.12, 0.36, -0.36),
    gL=None,
)
# shot C: slow, coil against the moon
HK.k(
    44,
    'l',
    P=(0.34, 0.10, 5.55),
    R=(30, 8, -16),
    C=(16, 10, 0),
    N=(-14, -10, 0),
    sc=(0.22, 0.02, 0.60),
    sd=(-0.80, -0.35, 0.50),
    gR=-0.18,
    hL=('l', -0.48, 0.30, 0.52),
    fR=('l', 0.18, -0.34, -0.58),
    fL=('l', -0.16, 0.34, -0.30),
    ex=1,
)
HK.k(
    54,
    'o',
    P=(0.22, 0.12, 6.02),
    R=(18, 14, -10),
    C=(22, 20, 0),
    N=(-14, -30, 0),
    sc=(0.14, -0.10, 0.74),
    sd=(-0.86, -0.30, 0.42),
    hL=('l', -0.36, 0.36, 0.60),
    fR=('l', 0.26, -0.46, -0.46),
    fL=('l', -0.15, 0.10, -0.46),
)
HK.k(
    60,
    's',
    P=(0.16, 0.14, 5.98),
    R=(-24, 16, 12),
    C=(-22, 24, -6),
    N=(14, -34, 0),
    sc=(0.08, -0.16, 0.84),
    sd=(-0.80, -0.52, 0.30),
    gR=-0.12,
    gL=0.10,
    fR=('l', 0.24, -0.56, -0.36),
    fL=('l', -0.20, -0.04, -0.52),
    ex=2,
)
HK.k(62, 'i', P=(0.12, 0.10, 5.90), R=(-18, 8, 8), C=(-14, 18, 0), fR=('l', 0.22, -0.54, -0.42), fL=('l', -0.18, -0.10, -0.54))
# shot D: dive and hit (tip lands on the gem at f66)
HK.k(
    63,
    'l',
    P=(0.06, -0.05, 5.95),
    R=(0, 6, 0),
    C=(0, 20, 0),
    N=(0, -26, 0),
    sc=(0.0, -0.20, 0.88),
    sd=(0, -0.86, 0.2),
    gR=-0.12,
    gL=0.12,
    fR=('l', 0.12, -0.44, -0.44),
    fL=('l', -0.12, -0.30, -0.58),
)
HK.k(
    66,
    'i',
    P=(0.02, 0.42, 4.86),
    R=(0, -26, 0),
    C=(0, -26, 0),
    N=(0, 18, 0),
    sc=(0.0, 0.62, 0.12),
    sd=(0, 0.93, -0.36),
    gR=-0.50,
    gL=-0.28,
    fR=('l', 0.12, -0.50, -0.50),
    fL=('l', -0.12, -0.12, -0.70),
    ex=2,
)
HK.k(
    76,
    'o',
    P=(0.02, 0.46, 4.82),
    R=(0, -32, 0),
    C=(0, -28, 0),
    sc=(0.0, 0.61, 0.10),
    sd=(0, 0.93, -0.36),
    gR=-0.50,
    gL=-0.28,
    fR=('l', 0.12, -0.42, -0.56),
    fL=('l', -0.12, -0.04, -0.70),
    N=(0, 14, 0),
    hL=('l', -0.4, 0.3, 0.2),
)
# shot E: back flip with a half twist, landing towards the camera
HK.k(
    77,
    'h',
    P=(0.0, 0.05, 4.9),
    R=(110, -10, 0),
    C=(0, -20, 0),
    N=(0, 10, 0),
    sc=(0.30, 0.0, 0.2),
    sd=(0.7, -0.5, 0.35),
    gR=0.0,
    gL=None,
    hL=('l', -0.45, 0.1, 0.35),
    fR=('l', 0.14, 0.26, -0.42),
    fL=('l', -0.12, 0.38, -0.34),
    ex=1,
)
HK.k(
    80,
    'o',
    P=(-0.05, -1.1, 4.35),
    R=(178, -6, 8),
    C=(0, -12, 0),
    N=(0, 4, 0),
    fR=('l', 0.24, -0.18, -0.60),
    fL=('l', -0.14, 0.36, -0.32),
    sc=(0.42, -0.05, 0.25),
    sd=(0.9, -0.3, 0.35),
    hL=('l', -0.55, 0.10, 0.50),
)
HK.k(84, 'i', P=(-0.05, -2.45, 1.65), R=(184, -14, 4), fR=('l', 0.34, -0.10, -0.62), fL=('l', -0.12, 0.26, -0.58))
HK.k(
    86,
    'l',
    P=(-0.05, -2.85, 0.50),
    R=(186, -20, 0),
    C=(0, -20, 0),
    N=(0, 10, 0),
    fR=('w', -0.74, -2.82, 0.07),
    fL=('w', 0.16, -3.02, 0.07),
    sc=(0.42, -0.12, 0.22),
    sd=(0.95, 0.26, 0.30),
    hL=('l', -0.20, 0.42, -0.20),
)
HK.k(
    89,
    'o',
    P=(-0.05, -2.95, 0.34),
    R=(186, -26, 0),
    C=(4, -24, 0),
    N=(0, 4, 0),
    fR=('w', -0.80, -2.96, 0.07),
    fL=('w', 0.20, -3.22, 0.07),
    sc=(0.44, -0.12, 0.28),
    sd=(0.95, 0.26, 0.28),
    hL=('w', 0.02, -3.62, 0.05),
)
HK.k(
    96,
    'o',
    P=(-0.05, -3.08, 0.37),
    R=(185, -22, 0),
    C=(4, -20, 0),
    N=(0, 12, 0),
    fR=('w', -0.80, -3.10, 0.07),
    fL=('w', 0.20, -3.36, 0.07),
    hL=('w', 0.02, -3.74, 0.05),
)
HK.k(101, 's', P=(-0.05, -3.08, 0.40), N=(0, 20, 0), hL=('w', 0.04, -3.66, 0.12), ex=0)
HK.k(
    106,
    's',
    P=(-0.05, -3.08, 0.46),
    R=(183, -14, 0),
    C=(4, -10, 0),
    N=(-6, 20, 5),
    sc=(0.44, -0.12, 0.30),
    hL=('l', -0.21, 0.20, 0.60),
)
HK.k(120, 's', P=(-0.05, -3.08, 0.47), N=(-8, 22, 7), hL=('l', -0.21, 0.20, 0.60))
HK.k(120, ex=0)


# ---------------------------------------------------------------- khoá của người đá
GK.k(0, P=(0, 3.0, 1.78), R=(180, 4, 0), C=(8, 10, 0), N=(-4, -22, 0), hL=(1.35, 1.9, 5.25), hR=(-1.7, 2.3, 1.5), cu=(1, 0.35))
GK.k(9, P=(0.05, 3.15, 1.74), R=(184, 8, 0), C=(20, 20, 0), N=(-14, -34, 0), hL=(1.65, 2.9, 5.75), hR=(-1.75, 2.1, 1.7))
GK.k(14, 'i', P=(0.0, 2.35, 1.58), R=(172, -12, 0), C=(-16, -36, 0), N=(6, 8, 0), hL=(0.38, -1.50, 0.62), hR=(-1.9, 2.7, 2.0))
GK.k(17, 'o', P=(0.0, 2.40, 1.62), C=(-15, -33, 0), N=(6, 12, 0), hL=(0.38, -1.50, 0.60))
GK.k(27, P=(0.0, 2.40, 1.62), C=(-14, -32, 0), N=(24, 16, 0), hL=(0.38, -1.50, 0.60), hR=(-2.0, 2.6, 2.3), cu=(1, 0.2))
GK.k(34, 's', C=(-4, -30, 0), N=(-26, 14, 0), hL=(0.38, -1.50, 0.60), hR=(-3.0, 1.7, 4.3), cu=(1, 0))
GK.k(37, 's', hR=(-3.1, 1.6, 4.6), C=(-2, -29, 0), hL=(0.38, -1.50, 0.60), P=(0.0, 2.40, 1.62))
GK.k(41, 'i', hR=(0.62, 0.72, 4.15), C=(-18, -32, 0), hL=(0.38, -1.50, 0.60), N=(-30, 26, 0), cu=(1, 0))
GK.k(43, 'o', hR=(0.75, 0.78, 3.98), C=(-20, -34, 0), hL=(0.38, -1.45, 0.66))
GK.k(
    44,
    'l',
    P=(0.0, 2.55, 1.70),
    R=(178, -4, 0),
    C=(-10, -16, 0),
    N=(0, 26, 0),
    hL=(1.9, 1.8, 1.6),
    hR=(-1.0, 1.25, 3.95),
    cu=(0.4, 0.1),
)
GK.k(62, 'l', P=(0.0, 2.60, 1.74), C=(0, -6, 0), N=(0, 38, 0), hL=(1.9, 1.8, 1.6), hR=(-0.78, 0.80, 4.42))
GK.k(
    63, 'l', P=(0.0, 2.60, 1.74), R=(180, -2, 0), C=(0, -4, 0), N=(0, 20, 0), hL=(1.7, 2.2, 1.5), hR=(-1.9, 0.5, 3.6), cu=(0.3, 0)
)
GK.k(66, 's', P=(0.0, 2.60, 1.72), C=(0, -4, 0), N=(0, 16, 0), hL=(1.8, 2.2, 1.6), hR=(-1.8, 0.2, 4.0))
GK.k(68, 'o', P=(0.0, 2.78, 1.60), C=(0, 4, 0), N=(0, -12, 0), hL=(2.3, 2.5, 2.0), hR=(-2.3, 1.2, 4.0))
GK.k(75, 's', P=(0.0, 2.84, 1.58), C=(0, 7, 0), N=(0, -16, 0), hL=(2.35, 2.6, 1.9), hR=(-2.35, 1.4, 3.9))
GK.k(120, P=(0.0, 2.84, 1.58))


def joints(f):
    v = {n: GK.v(n, f) for n in ('P', 'R', 'C', 'N', 'hL', 'hR', 'cu')}
    v['fL'] = np.array([0.78, 2.95 + 0.15, 0.20])
    v['fR'] = np.array([-0.78, 2.95 - 0.55, 0.20])
    return giant.solve(v, pole_left=np.array([0.75, 0.1, 0.65]) if 10 < f < 43.5 else None)


# ---------------------------------------------------------------- chạy lên cánh tay đá
STEPS = [(28.6, 0.05, 'R'), (31.2, 0.34, 'L'), (33.8, 0.60, 'R'), (36.2, 0.82, 'L'), (38.4, 1.0, 'R')]
SURF = {}


def arm(f):
    """Đường gấp khúc dọc mặt trên cánh tay đang chống đất."""
    j = joints(f)
    return np.array([j['WL'] + [0, 0.05, 0.42], j['EL'] + [0, 0, 0.36], j['SL'] + [0.0, -0.45, 0.36]])


def arm_at(line, u):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    q = min(1.0, max(0.0, u)) * s[-1]
    return np.array([np.interp(q, s, line[:, i]) for i in range(3)])


def surf(q):
    if q[0] not in SURF:
        p = arm_at(arm(q[0]), q[1])
        z = []
        for n, R, t, s, m in giant.stones(joints(q[0])):
            V = giant.SHAPES[n][0] * np.asarray(s, float) @ R.T + t
            k = (np.hypot(V[:, 0] - p[0], V[:, 1] - p[1]) < 0.10) & (V[:, 2] < p[2] + 0.35)
            if k.any():
                z.append(V[k, 2].max())
        SURF[q[0]] = np.array([p[0], p[1], max(z) if z else p[2]])
    return SURF[q[0]]


def pt(v, P, R):
    return np.array(v[1:], float) if v[0] == 'w' else P + R @ np.array(v[1:], float)


def pose(f):
    P = HK.v('P', f)
    e = HK.v('R', f)
    run = 28.6 <= f < 39.0
    if run:
        ln = arm(f)
        u = np.interp(f, [s[0] for s in STEPS], [s[1] for s in STEPS])
        q = (f - 28.6) / 2.5 % 1
        P = arm_at(ln, u) + np.array([0, 0, 0.70 + 0.09 * math.sin(math.pi * q) - 0.05])
        if f > 38.4:
            t = (f - 38.4) / 0.6
            P = P * (1 - t) + HK.c['P'][[k[0] for k in HK.c['P']].index(39)][1] * np.array(t)
    R = eul(e)
    a, b, t = HK.seg('gL', f)
    h2 = None
    if a is not None and b is not None:
        gl = a * (1 - t) + b * t
        h2 = lambda sc, sd: sc + sd * gl
    x, y, t2 = HK.seg('hL', f)
    fr = pt(x, P, R) * (1 - t2) + pt(y, P, R) * t2
    if a is None and b is None:
        hL = fr
    elif h2 is not None:
        hL = h2
    else:
        near = b if b is not None else a
        q = 1 - t if a is not None else t
        hL = lambda sc, sd: (sc + sd * near) * q + fr * (1 - q)
    feet = {}
    for s, n in ((1, 'R'), (-1, 'L')):
        x, y, t = HK.seg('f' + n, f)
        A = pt(x, P, R) * (1 - t) + pt(y, P, R) * t
        air = (x[0] == 'l') * (1 - t) + (y[0] == 'l') * t
        if run:
            side = [q for q in STEPS if q[2] == n]
            pr = [q for q in side if q[0] <= f]
            nx = [q for q in side if q[0] > f]
            ln = arm(f)
            o = np.array([s * 0.05, 0, 0.065])
            up = lambda q: surf(q) + o
            if pr and f - pr[-1][0] < 1.3:
                A = up(pr[-1])
                air = 0
            elif pr and nx:
                t = (f - pr[-1][0] - 1.3) / (nx[0][0] - pr[-1][0] - 1.3)
                A = up(pr[-1]) * (1 - t) + up(nx[0]) * t + np.array([0, -0.10, 0.42]) * math.sin(math.pi * t)
                air = 1
            elif nx:
                t = max(0, (f - 28.6) / (nx[0][0] - 28.6))
                A = (
                    (P + R @ np.array([s * 0.1, -0.45, -0.35])) * (1 - t)
                    + up(nx[0]) * t
                    + np.array([0, 0, 0.2]) * math.sin(math.pi * t)
                )
                air = 1
            else:
                t = (f - pr[-1][0] - 1.3) / 2
                A = up(pr[-1]) * (1 - t) + (P + R @ np.array([s * 0.1, 0.1, -0.55])) * t
                air = 1
        toe = nrm(nrm(arm(f)[-1] - arm(f)[0])) if run and air == 0 else None
        feet[n] = (A, air, toe)
    return human.solve(
        P,
        e,
        HK.v('C', f),
        HK.v('N', f),
        HK.v('sc', f),
        HK.v('sd', f),
        HK.v('gR', f),
        hL,
        h2 is not None,
        feet,
        int(HK.seg('ex', f)[0]) if f < HK.c['ex'][-1][0] else 0,
        ease((f - 100) / 5, 's') if f >= 100 else 0.0,
        f >= 103,
    )


# ---------------------------------------------------------------- máy quay, ánh sáng, gió
def lerp(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def camera(f):
    if f < 27:
        t = ease(f / 13, 's')
        p = lerp((-0.62, -5.05, 0.42), (-0.70, -4.85, 0.36), t)
        l = lerp((0.10, 0.8, 2.45), (-0.02, 0.4, 2.0), t)
        fov = 64
        t = ease((f - 13) / 12, 'o') if f > 13 else 0
        p = lerp(p, (-0.95, -5.1, 0.42), t)
        l = lerp(l, (-0.32, 0.3, 1.65), t)
        s = shake(f, 14, 0.13, 4.5)
        return Cam(p + s, l + s * 1.6, fov, 3 * math.exp(-max(0, f - 14) / 5) * (f >= 14) - 3)
    if f < 44:
        t = (f - 27) / 16
        p = lerp((5.4, -2.5, 1.5), (5.0, 0.2, 3.4), ease(t, 's'))
        l = lerp((0.2, -0.45, 1.85), (0.35, 0.95, 4.05), ease(t, 's'))
        s = shake(f, 42, 0.09, 3)
        return Cam(p + s, l + s, 58, -5 + 3 * t)
    if f < 63:
        t = (f - 44) / 18
        p = lerp((0.95, 3.15, 4.75), (0.60, 2.85, 4.70), t)
        l = lerp((0.12, 0.0, 5.38), (0.06, 0.0, 5.66), t)
        return Cam(p, l, 52 - 4 * t, 7 - 9 * t)
    if f < BREAK:
        t = ease((f - 63) / 3, 'o')
        p = lerp((3.5, -2.3, 3.9), (3.3, -2.0, 3.7), t)
        l = lerp((0.0, 0.45, 5.15), (0.0, 0.85, 4.55), t)
        t2 = max(0, f - 66) / 10
        p = lerp(p, (2.95, -1.7, 3.75), t2)
        l = lerp(l, (0, 0.95, 4.45), t2)
        s = shake(f, 66, 0.11, 4)
        return Cam(p + s, l + s * 1.4, 56, -7 + 4 * t2)
    t = ease((f - BREAK) / 12, 'o')
    p = lerp((-0.75, -7.2, 0.75), (-0.62, -6.6, 0.62), t)
    l = lerp((-0.05, 0, 2.25), (-0.12, -0.4, 1.75), t)
    t = ease((f - 92) / 26, 's') if f > 92 else 0
    p = lerp(p, (-0.42, -5.75, 0.60), t)
    l = lerp(l, (-0.02, -1.0, 1.24), t)
    s = shake(f, LAND, 0.05, 3) + shake(f, BREAK + 1, 0.05, 6, 2)
    return Cam(p + s, l + s * 1.4, 56 - 4 * t, 0)


def light(f):
    """key dir (towards light), key colour, moon dir (sky + rim), moon angular radius, fog, wet"""
    fog = np.array([0.22, 0.42, 0.52])
    if f < 27:
        return nrm([-0.75, -0.35, 0.95]), (1.0, 1.02, 1.05), nrm([-0.05, 1.0, 0.56]), 0.20, fog, 1.0
    if f < 44:
        return nrm([0.55, -0.75, 0.95]), (1.0, 1.02, 1.05), nrm([-1.0, 0.55, 0.42]), 0.17, fog, 1.0
    if f < 63:
        return nrm([0.95, 0.30, 0.50]), (1.06, 1.03, 0.98), nrm([-0.10, -1.0, 0.36]), 0.27, fog, 0.6
    if f < BREAK:
        return nrm([0.55, -0.55, 0.95]), (0.92, 0.94, 0.98), nrm([-1.0, 1.0, 0.30]), 0.17, fog, 0.6
    return nrm([-0.60, -0.95, 0.62]), (1.02, 1.02, 1.03), nrm([0.20, 1.0, 0.40]), 0.165, fog, 1.0


def speed(f):
    return 0.38 if 45 <= f < 62 else (0.25 if 67 <= f < 75 else 1.0)


def wind(f):
    if f < 27:
        return np.array([-3.2, 0.6, 0.8])
    if f < 44:
        return np.array([-1.5, -2.5, 0.8])
    if f < 63:
        return np.array([4.8, -4.0, 1.6])
    if f < BREAK:
        return np.array([-0.8, -4.2, 2.4])
    return np.array([4.6, 2.0, 1.1])


def NEAR(a, c):
    """Bụi phía ống kính nhỏ lại để không che người."""
    return 0.55 if math.sin(a) < -0.2 and c[1] < 0 else 1


def emitters():
    em = fx.Emitters(8)
    em.ring(14, CR, 34, 7.5, 0.26, 13, near=NEAR)
    em.ring(14.3, CR, 16, 3.2, 0.30, 13, 1.5, near=NEAR)
    em.chips(14, CR + [0, 0, 0.1], 38, 2.0, 6.0, 0.72)
    em.ring(12, (-0.5, -2.1, 0), 6, 1.0, 0.16, 9, 0.3, near=NEAR)
    em.ring(25, (-1.1, -1.95, 0), 7, 1.2, 0.16, 8, 0.3, near=NEAR)
    for s in STEPS[:4]:
        p = arm_at(arm(s[0]), s[1])
        em.ring(s[0], p - [0, 0, 0.05], 5, 0.9, 0.10, 7, 0.5, near=NEAR)
        em.chips(s[0], p, 4, 0.8, 1.8, 0.35)
    em.ring(41.3, (0.72, 0.85, 3.7), 12, 2.4, 0.26, 12, 1.2, near=NEAR)
    em.chips(41.3, (0.75, 0.8, 3.8), 18, 1.6, 3.0, 0.6)
    em.chips(66, (0, 1.6, 4.35), 34, 1.7, 3.0, 0.55)
    k0 = len(em.bits)
    em.chips(BREAK + 1, (0, 2.2, 3.6), 40, 3.0, 4.5, 0.9)
    em.bits[k0:] = [
        (a, b, np.array([v[0], abs(v[1]) * (1 if i % 3 else -0.45), v[2]]), s_, k_, w_)
        for i, (a, b, v, s_, k_, w_) in enumerate(em.bits[k0:])
    ]
    em.ring(BREAK + 1.5, (0, 2.8, 3.0), 14, 2.6, 0.50, 10, 0.8, near=NEAR)
    em.ring(BREAK + 13, (0, 3.4, 0), 34, 4.4, 0.62, 26, 0.7, near=NEAR)
    em.ring(BREAK + 17, (0.8, 3.8, 0), 14, 2.6, 0.70, 26, 1.2, near=NEAR)
    em.ring(LAND, (-0.05, -2.9, 0), 18, 3.6, 0.17, 11, 0.3, near=NEAR)
    for q in range(6):
        em.ring(LAND + 1 + q, (-0.55, -3.05 - 0.05 * q, 0), 2, 1.1, 0.10, 8, 0.4, near=NEAR)
    return em


def hat_path(poses):
    """Nón: đội tới khung 41, bị hất bay, rơi lại lên đầu ở khung 104."""
    hat = []
    for f in range(NF):
        d = poses[f]
        on = human.hat_on(d)
        if f < 41 or f >= 104:
            if f >= 104:
                k = math.exp(-(f - 104) / 2.0) * math.cos((f - 104) * 1.5)
                on = (on[0] @ Rx(-6 + 10 * k), on[1] + np.array([0, 0, -0.012 * k]))
            hat.append(on)
        elif f < 44:
            t = f - 41
            a = hat[40][1]
            hat.append((Rz(60 * t) @ Rx(35 * t + 20), a + np.array([0.30 * t + 0.2, 0.42 * t + 0.1, 0.22 * t + 0.12])))
        elif f < 63:
            t = (f - 44) / 18
            hat.append((Rz(80 * t + 20) @ Rx(60 + 110 * t), np.array([0.95 + 0.45 * t, -0.55 - 0.2 * t, 4.95 + 0.75 * t])))
        elif f < BREAK:
            t = (f - 63) / 14
            hat.append((Rz(40) @ Rx(150 + 80 * t), np.array([-1.2, 0.2, 16.0])))
        else:
            e = poses[104]
            tg = human.hat_on(e)[1]
            t = (f - BREAK) / (104 - BREAK)
            q = 1 - t
            sw = math.sin(t * 9.5) * q**0.6
            hat.append(
                (
                    Rz(200 * q) @ Ry(38 * sw) @ Rx(-14 * (1 - q) + 20 * q * math.cos(t * 8)),
                    tg + np.array([0.75 * sw + 0.1 * q, 0.55 * q + 0.2 * math.cos(t * 9) * q, 4.6 * q**1.15]),
                )
            )
    return hat


def trails(f):
    o = []

    def st(a, b, n=22):
        return [pose(x) for x in np.linspace(a, b, n)]

    def staff(a, b, c, k, lo=0.25):
        if b - a < 0.2:
            return
        q = st(a, b)
        o.append((fx.trail([p['sc'] + p['sd'] * lo for p in q], [p['sc'] + p['sd'] * 0.92 for p in q]), c, k))

    if 63 <= f <= 67.5:
        staff(max(63, f - 2.6), min(f, 66), (1.0, 0.93, 0.70), 1.25)
    if 41 <= f < 44:
        staff(max(39.5, f - 2), f, (0.9, 1.0, 1.0), 0.5)

    def fist(n, a, b, k, c, w=0.55):
        if b - a < 0.2:
            return
        J = [joints(x) for x in np.linspace(a, b, 18)]
        P = np.array([j['W' + n] + nrm(j['W' + n] - j['E' + n]) * 0.35 for j in J])
        v = nrm(np.gradient(P, axis=0))
        cv = camera(f).pos
        s = nrm(np.cross(v, P - cv))
        o.append((fx.trail(P - s * w, P + s * w), c, k))

    if 10.5 <= f < 16:
        fist('L', max(9.8, f - 2.6), min(f, 14), 0.85 * (1 if f <= 14 else 0.5), (0.75, 0.93, 1.0), 0.62)
    if 38 <= f < 44:
        fist('R', max(37, f - 2.6), min(f, 41.5), 0.7, (0.75, 0.93, 1.0), 0.6)
    return o


class Film:
    frames = NF
    seconds = NF / 24
    sky = 'night'

    def __init__(self):
        self.table = shade.Table()
        self.mats = {
            'skin': shade.SKIN,
            'face': shade.FACE,
            'hair': shade.HAIR,
            'tunic': shade.TUNIC,
            'trousers': shade.TROU,
            'accent': shade.RED,
            'hat': shade.HAT,
            'wrap': shade.WRAP,
        }
        self.poses = [pose(f) for f in range(NF)]
        self.clock = [sum(speed(k) for k in range(f)) for f in range(NF + 1)]
        self.scenery, self.lamps, _ = stage.temple_yard()
        self.em = emitters()
        self.hat = hat_path(self.poses)
        cuts = (27, 44, 63, BREAK)
        reset = {44: (0.86, -0.42, 0.22)}
        tail = lambda n, seg, s, wk, side: cloth(
            n, seg, lambda f: human.scarf_anchor(self.poses[f], s), NF, 5.0, wk, 0.985, side, speed, wind, cuts, reset
        )
        self.scarf = [tail(15, 0.098, 1, 1.0, 0.0), tail(12, 0.095, -1, 1.05, 1.7)]
        pony = lambda f: human.pony_anchor(self.poses[f], f < 41 or f >= 102)
        self.pony = cloth(7, 0.062, pony, NF, 8.0, 0.5, 0.97, 0.6, speed, wind, cuts, reset)
        self.rubble = giant.shatter(joints(BREAK - 1), BREAK, NF)
        self.gem = joints(BREAK - 1)['gem']

    def camera(self, f):
        return camera(f)

    def light(self, f):
        return light(f)

    def centre(self, f):
        return HK.v('P', f) * 0.5 + np.array([0, 1.2, 1.5])

    def faces(self, f):
        return {shade.FACE: 3 if 104 <= f < 106 else self.poses[int(f)]['ex']}

    def trails(self, f):
        return trails(f)

    def build(self, f):
        F = int(f)
        S = Scene()
        S.add(stage.ground(f, ((CR, 14, 1.55, 1.0), (np.array([0.1, 3.2, 0]), BREAK + 13, 2.4, 0.45))), shade.TILE, 1)
        for i, (m, k) in enumerate(self.scenery):
            S.add(m, k, 10 + i)
        d = dict(self.poses[F])
        if 68 <= f < BREAK:  # rung bần bật khi gậy ghì vào đá
            q = np.array([math.sin(f * 2.6), math.cos(f * 3.3), math.sin(f * 4.1)]) * 0.009
            for n in d:
                if isinstance(d[n], np.ndarray) and d[n].shape == (3,) and n != 'sd' and n[0] != 'F':
                    d[n] = d[n] + q
        human.build(S, d, self.mats, self.pony[F], self.hat[F], HERO, F < 41 or F >= 102)
        human.staff(S, d, shade.STAFF, HERO + 25)
        human.scarf(S, d, [t[F] for t in self.scarf], F, shade.RED, HERO + 40)
        j = joints(f)
        crack = 0.0
        dim = 1.0
        near = 44 <= f < 63  # cảnh qua vai: chỉ cánh tay đang với nằm trước ống kính
        if f < BREAK:
            st = giant.stones(j)
            if near:
                i0 = [k for k, q in enumerate(st) if q[0] == 'shR'][0]
                giant.draw(S, st[i0:], 200 + i0)
                hand = j['WR'] + nrm(j['WR'] - j['ER']) * 0.75
                S.add(tube([j['SR'], j['ER'], j['WR'], hand], [0.2, 0.2, 0.24, 0.20], 12), shade.EMBER, 305, False)
            else:
                giant.draw(S, st)
                giant.core(S, j)
            if f >= HIT:
                crack = 0.25 + (f - HIT) * 0.42
                dim = 1.0 + 0.04 * (f - HIT)
        else:
            t = f - BREAK
            giant.draw(S, self.rubble[F - BREAK])
            crack = 5 * max(0, 1 - t / 15)
            dim = max(0.0, 1.6 * (1 - t / 3.0))
            if t < 3:
                giant.core(S, joints(BREAK - 1))
        hide = lambda f0: 44 <= f < BREAK and f0 < 63
        rest = lambda p, v: not (f >= BREAK and p[1] + v[1] * 1.2 < -2.0)
        fx.particles(S, self.em, f, self.clock, hide, rest)
        fx.leaves(S, np.interp(f, range(NF + 1), self.clock) / 24, wind(f), camera(f).pos)
        pl = [[*p, 1.1, 1.0, 0.62, 0.25] for p in self.lamps]
        glow = 0.0 if near else 1.0
        if f < BREAK:
            pl.append([*(j['c'] + j['C'] @ np.array([0, 0.75, 0.14])), 1.1 * glow * dim, 1.0, 0.50, 0.18])
            pl.append([*(j['gem'] + j['Hd'] @ np.array([0, 0.3, 0])), 0.6 * glow * dim, 1.0, 0.52, 0.2])
        if HIT <= f < HIT + 8:
            g = j['gem'] + j['Hd'] @ np.array([0, 0.25, 0.15])
            pl.append([*g, 2.2 * math.exp(-(f - HIT) / 3.0) + 0.2, 1.0, 0.80, 0.5])
        if BREAK <= f < BREAK + 16:
            pl.append([0, 1.9, 3.2, 16 * math.exp(-(f - BREAK) / 4.2), 1.0, 0.62, 0.28])
        if 14 <= f < 18:
            pl.append([*(CR + [0, -0.4, 0.5]), 6 * math.exp(-(f - 14) / 1.4), 1.0, 0.95, 0.85])
        return S, pl, crack, j['gem'], dim

    def glow(self, f, pic):
        since = lambda f0: (np.interp(f, range(NF + 1), self.clock) - self.clock[f0]) / 24
        gem = joints(min(f, BREAK - 1))['gem']
        pic.sparks(since(66), gem + np.array([0, -0.3, 0.1]), 110, 15, 0.75, 1)
        pic.sparks(since(77), np.array([0, 2.0, 3.4]), 150, 17, 0.9, 2)
        pic.sparks(since(41), np.array([0.75, 0.75, 4.0]), 40, 8, 0.4, 3)
        pic.sparks(since(14), CR + np.array([0, 0, 0.2]), 60, 11, 0.35, 4, (1.0, 0.95, 0.8))
        pic.sparks(since(LAND), np.array([-0.55, -3.0, 0.06]), 24, 5, 0.3, 5)
        if f >= BREAK + 4:
            pic.embers((f - BREAK) / 24, min(1, (f - BREAK - 4) / 6))
        pic.shock_ring(f - 14, CR, 5.5, 9, 0.55)
        pic.shock_ring(f - BREAK - 13, (0, 3.2), 7, 10, 0.35)
        if BREAK <= f < BREAK + 9:
            pic.shafts(pic.at(np.array([0, 2.0, 3.3])), math.exp(-(f - BREAK) / 4), 0.02 * f)
        elif HIT + 3 <= f < BREAK:
            pic.shafts(pic.at(gem), 0.10 * (f - HIT - 2) / 8 * 1.4, 0.02 * f)

    def hits(self, f, pic):
        gem = joints(min(f, BREAK - 1))['gem']
        F = int(f)
        if 63 <= f < 66:
            pic.speed_lines(pic.at(gem), 0.42, 150, 0.24, F)
        if 11 <= f < 14:
            pic.speed_lines(pic.at(CR + np.array([0, 0, 0.6])), 0.30, 110, 0.34, F)
        if 39 <= f < 42:
            pic.speed_lines(pic.at(np.array([0.8, 0.9, 4.2])), 0.22, 90, 0.36, F)
        if F in (66, 67):
            pic.impact(pic.at(gem), F == 66, F - 65, (HERO, HERO + 100), (200, 310))
        if F == 14:
            pic.flash(pic.at(CR + np.array([0, 0, 0.3])))
        if F == BREAK:
            pic.wash(0.45, (1.0, 0.86, 0.62), 0.55)
        if F == BREAK + 1:
            pic.wash(0.75, (1.0, 0.80, 0.5), 0.35)
        amt = 0
        for f0, a, dec in ((14, 0.05, 2.5), (68, 0.045, 2.5), (BREAK, 0.035, 3), (41, 0.02, 1.5)):
            if 0 <= f - f0 < 8:
                amt = max(amt, a * math.exp(-(f - f0) / dec))
        if 63 <= f < 66:
            amt = 0.03
        if amt > 0.003 and F not in (66, 67):
            pic.zoom_blur(pic.at(gem if f > 60 else CR + np.array([0, 0, 0.4]) if f < 30 else np.array([0.75, 0.8, 4.0])), amt)

    def finish(self, f, pic):
        if f < 2:  # mở từ tối
            pic.img *= [0.55, 0.85][int(f)]


def make():
    return Film()
