"""Người: khung xương, thân, tóc, nón, khăn và vũ khí. Toạ độ mét, z lên trên, mặt hướng +y khi xoay = 0.

`solve` nhận tư thế (hông ở đâu, xoay ra sao, vũ khí chỉ đâu, tay chân đặt đâu) và trả về mọi khớp; `build` vẽ thân.
"""

import math

import numpy as np
from scipy.interpolate import CubicSpline

from engine import basis, blob, cone, eul, join, nrm, revolve, tube, xf
from rig import ik

ARM = (0.265, 0.255)
LEG = 0.415
STAFF_HALF = 0.92


def torso(P, e, C, N):
    """Hông P xoay e, ngực vặn C, đầu quay N (độ: ngang, ngửa, nghiêng)."""
    R = eul(e)
    ch = R @ eul(np.asarray(C, float) * np.array([1, 0.6, 1]))
    c = P + R @ np.array([0, 0, 0.12]) + ch @ np.array([0, 0, 0.17])
    neck = c + ch @ np.array([0, -0.005, 0.185])
    hd = ch @ eul(N)
    return {'P': P, 'R': R, 'Ch': ch, 'c': c, 'neck': neck, 'Hd': hd, 'h': neck + hd @ np.array([0, 0.015, 0.15])}


def solve(P, e, C, N, sc, sd, gR, hL, grip, feet, ex=0, brim=0.0, pinch=False, snap=False):
    """sc, sd: tâm và hướng vũ khí tính theo hông; gR: tay phải nắm cách tâm bao nhiêu mét.
    hL: chỗ tay trái, hoặc hàm (tâm, hướng) -> chỗ; grip: tay trái có nắm vũ khí không; brim: 0..1 tay trái chạm vành nón.
    feet: {'R': (chỗ, 0 chạm đất..1 trên không, hướng mũi chân hoặc None), 'L': ...}
    snap: kéo vũ khí theo tay khi tay không với tới, để tay không rời vũ khí.
    """
    d = torso(P, e, C, N)
    R, ch, c = d['R'], d['Ch'], d['c']
    sd = nrm(R @ nrm(sd))
    sc = P + R @ np.asarray(sc, float)
    pole = {s: ch @ nrm([s * 0.8, -0.5, -0.75]) for s in (1, -1)}
    shoulder = {s: c + ch @ np.array([s * 0.150, -0.005, 0.115]) for s in (1, -1)}
    hR = sc + sd * gR
    if snap:
        sc = sc + ik(shoulder[1], hR, *ARM, pole[1])[1] - hR
        hR = sc + sd * gR
    d['sd'] = sd
    d['sc'] = sc
    hL = hL(sc, sd) if callable(hL) else hL
    if brim > 0:
        hL = hL * (1 - brim) + (d['h'] + d['Hd'] @ np.array([-0.235, 0.115, 0.055])) * brim
    d['grip'] = (True, grip)
    d['pinch'] = pinch
    for s, h, n in ((1, hR, 'R'), (-1, hL, 'L')):
        S = shoulder[s]
        E, h = ik(S, np.asarray(h, float), *ARM, pole[s])
        d['S' + n], d['E' + n], d['W' + n] = S, E, h
    for s, n in ((1, 'R'), (-1, 'L')):
        A, air, toe = feet[n]
        Hp = P + R @ np.array([s * 0.085, 0, -0.03])
        K, A = ik(Hp, A, LEG, LEG, R @ nrm([s * 0.22, 1.0, 0.15]))
        d['H' + n], d['K' + n], d['A' + n] = Hp, K, A
        sh = nrm(A - K)
        fw = R @ np.array([s * 0.18, 1.0, 0])
        gd = nrm(np.array([fw[0], fw[1], 0]) + 1e-6)
        af = nrm(np.cross(np.cross(sh, fw), sh) * 0.75 + sh * 0.65)
        d['F' + n] = nrm(gd * (1 - air) + af * air) if toe is None else toe
    d['ex'] = ex
    return d


# ---- rigid parts
_h = blob(
    [
        cone((0, -0.012, 0.012), (0, 0.006, 0.012), 0.126, 0.122),
        cone((0, 0.02, -0.03), (0, 0.052, -0.092), 0.082, 0.040),
        cone((-0.05, 0.045, -0.045), (0.05, 0.045, -0.045), 0.055, 0.055),
        cone((0, -0.03, -0.05), (0, -0.03, -0.16), 0.045, 0.042),
    ],
    0.05,
    0.008,
)
_ear = join([blob([cone((s * 0.122, -0.01, -0.02), (s * 0.130, -0.02, 0.012), 0.018, 0.022)], 0.01, 0.006) for s in (1, -1)])
_nose = blob([cone((0, 0.118, -0.026), (0, 0.133, -0.036), 0.008, 0.011)], 0.02, 0.0045)


def _tuft(a, b, ra=0.036):
    return cone(a, b, ra, 0.006)


_HP = [
    cone((0, -0.03, 0.045), (0, -0.005, 0.05), 0.128, 0.122),
    cone((0, -0.06, -0.03), (0, -0.05, 0.02), 0.095, 0.115),
    _tuft((0.0, 0.085, 0.105), (-0.055, 0.142, 0.030)),
    _tuft((0.05, 0.08, 0.10), (0.030, 0.142, 0.040)),
    _tuft((-0.05, 0.08, 0.10), (-0.098, 0.106, 0.012)),
    _tuft((0.085, 0.05, 0.085), (0.092, 0.108, 0.005)),
    _tuft((0.11, 0.02, 0.05), (0.125, 0.045, -0.085), 0.028),
    _tuft((-0.11, 0.02, 0.05), (-0.125, 0.045, -0.085), 0.028),
]
_hair = blob(_HP + [cone((0, -0.11, 0.09), (0, -0.17, 0.115), 0.040, 0.036)], 0.022, 0.007)
_hair_low = blob(
    _HP + [cone((0, -0.10, -0.05), (0, -0.15, -0.075), 0.040, 0.030)], 0.022, 0.007
)  # tied at the nape under the hat
_fist = blob(
    [
        cone((-0.030, 0, 0), (0.030, 0, 0), 0.030, 0.028),
        cone((-0.030, 0.022, 0.018), (-0.030, 0.022, -0.014), 0.0165, 0.0165),
        cone((-0.010, 0.027, 0.018), (-0.010, 0.027, -0.014), 0.017, 0.017),
        cone((0.010, 0.027, 0.018), (0.010, 0.027, -0.014), 0.0165, 0.0165),
        cone((0.028, 0.022, 0.016), (0.028, 0.022, -0.012), 0.015, 0.015),
        cone((-0.03, -0.005, -0.026), (-0.006, 0.026, -0.032), 0.015, 0.013),
    ],
    0.012,
    0.006,
)
_open = blob(
    [cone((-0.018, 0, 0.0), (0.018, 0, 0.0), 0.028, 0.028), cone((-0.020, 0, 0.045), (0.020, 0, 0.045), 0.021, 0.021)]
    + [
        cone((x, 0, 0.05), (x * 1.7, -0.012, 0.05 + l), 0.0125, 0.010)
        for x, l in ((-0.027, 0.062), (-0.009, 0.074), (0.009, 0.070), (0.026, 0.055))
    ]
    + [cone((-0.028, 0, 0.01), (-0.066, -0.014, 0.046), 0.014, 0.011)],
    0.012,
    0.006,
)
_foot = blob(
    [cone((0, -0.045, -0.012), (0, 0.02, -0.018), 0.044, 0.042), cone((0, 0.02, -0.026), (0, 0.125, -0.036), 0.040, 0.030)],
    0.03,
    0.009,
)
_sole = xf(blob([cone((0, -0.05, 0), (0, 0.13, 0), 0.046, 0.044)], 0.01, 0.011), s=(1.08, 1.05, 0.28), t=(0, 0, -0.058))
HAT_MESH = revolve(
    [
        (0.001, 0.185),
        (0.03, 0.172),
        (0.09, 0.128),
        (0.17, 0.066),
        (0.268, -0.010),
        (0.272, -0.016),
        (0.262, -0.014),
        (0.17, 0.052),
        (0.09, 0.114),
        (0.001, 0.17),
    ],
    48,
)


def build(S, d, m, pony, hat, lid=100, worn=False):
    """Thân người. m: chất liệu theo tên (bảng màu của nhân vật), pony: dây tóc, hat: (xoay, chỗ) của nón hoặc None."""
    P, R, ch, c = d['P'], d['R'], d['Ch'], d['c']
    w = lambda M, o, v: o + M @ np.array(v, float)
    # trousers, baggy
    pr = [cone(w(R, P, (-0.05, 0, 0.02)), w(R, P, (0.05, 0, 0.02)), 0.112, 0.112)]
    for n in 'RL':
        H_, K, A = d['H' + n], d['K' + n], d['A' + n]
        mid = K + (A - K) * 0.52
        pr += [cone(H_, K, 0.098, 0.086), cone(K, mid, 0.092, 0.106)]
    v, nn, f, o = blob(pr, 0.045, 0.0135)
    S.add((v, nn, f, (v - P) @ R), m['trousers'], lid)
    # wraps, feet
    for i, n in enumerate('RL'):
        K, A, F = d['K' + n], d['A' + n], d['F' + n]
        mid = K + (A - K) * 0.5
        S.add(tube([mid, K + (A - K) * 0.72, A + (K - A) * 0.02], [0.066, 0.052, 0.043], 14), m['wrap'], lid + 1 + i)
        x = nrm(np.cross(F, nrm(K - A) * 0.6 + np.array([0, 0, 0.4])))
        M = np.stack([x, F, np.cross(x, F)], 1)
        S.add(xf(_foot, M, A), m['skin'], lid + 3 + i)
        S.add(xf(_sole, M, A), m['wrap'], lid + 5 + i)
    # tunic
    pr = [
        cone(w(ch, c, (-0.052, -0.005, 0.05)), w(ch, c, (0.052, -0.005, 0.05)), 0.106, 0.106),
        cone(w(ch, c, (0, 0, -0.02)), w(R, P, (0, 0, 0.14)), 0.104, 0.088),
        cone(w(ch, c, (0, -0.01, 0.10)), w(ch, c, (0, -0.01, 0.165)), 0.085, 0.062),
    ]
    for s, n in ((1, 'R'), (-1, 'L')):
        pr += [
            cone(w(ch, c, (s * 0.06, -0.005, 0.10)), d['S' + n], 0.076, 0.064),
            cone(d['S' + n], d['S' + n] + (d['E' + n] - d['S' + n]) * 0.92, 0.062, 0.080),
        ]
        th = d['K' + n] - d['H' + n]
        for y in (0.055, -0.055):
            pr.append(
                cone(
                    w(R, P, (s * 0.055, y * 0.8, 0.10)),
                    w(R, P, (s * 0.085, y * 1.35, -0.02)) + th * 0.26 + R @ np.array([s * 0.02, y * 0.5, 0]),
                    0.092,
                    0.108,
                )
            )
    for y in (0.06, -0.06):
        pr.append(cone(w(R, P, (0, y, 0.08)), w(R, P, (0, y * 1.5, -0.10)), 0.095, 0.100))
    v, nn, f, o = blob(pr, 0.05, 0.0125, (w(R, P, (0, 0, -0.115)), -R[:, 2]))
    S.add((v, nn, f, (v - c) @ ch), m['tunic'], lid + 7)
    pr = [
        cone(
            w(R, P, (0.122 * math.cos(a), 0.112 * math.sin(a), 0.135)),
            w(R, P, (0.122 * math.cos(a + 0.7), 0.112 * math.sin(a + 0.7), 0.135)),
            0.037,
            0.037,
        )
        for a in np.arange(0, 6.28, 0.7)
    ]
    v, nn, f, o = blob([q[:6] + [q[6] + 0.012, q[7] + 0.012] for q in pr], 0.05, 0.0125, (w(R, P, (0, 0, 0.128)), R[:, 2], 0.034))
    S.add((v, nn, f, (v - c) @ ch), m['accent'], lid + 8)
    kn = w(R, P, (-0.045, 0.125, 0.125))
    S.add(blob([cone(kn - ch[:, 0] * 0.012, kn + ch[:, 0] * 0.012, 0.026, 0.026)], 0.01, 0.008), m['accent'], lid + 16)
    for q in (-1, 1):
        S.add(
            tube(
                [kn, kn + R @ np.array([q * 0.03 - 0.01, 0.03, -0.08]), kn + R @ np.array([q * 0.045 - 0.015, 0.02, -0.17])],
                [0.012, 0.020, 0.024],
                8,
            ),
            m['accent'],
            lid + 17,
        )
    for i, n in enumerate('RL'):
        E, W = d['E' + n], d['W' + n]
        S_ = d['S' + n]
        fd = nrm(W - E)
        S.add(tube([S_ + (E - S_) * 0.86, E, E + fd * 0.05, W], [0.040, 0.044, 0.043, 0.030], 14), m['skin'], lid + 9 + i)
        S.add(tube([E + fd * 0.11, E + fd * 0.215], [0.0455, 0.037], 14), m['wrap'], lid + 11 + i)
        if d['grip'][i]:
            x = d['sd']
            z = nrm(fd - x * (fd @ x))
            M = np.stack([x, z, np.cross(x, z)], 1)
            S.add(xf(_fist, M, W, 1.12), m['skin'], lid + 13 + i)
        else:
            M = basis(fd, ch @ np.array([1.0, 0, 0]))
            S.add(xf(_fist if d['pinch'] else _open, M, W, 1.12), m['skin'], lid + 13 + i)
    # head
    h, Hd = d['h'], d['Hd']
    S.add(xf(_h, Hd, h), m['face'], lid + 20)
    S.add(xf(_ear, Hd, h), m['skin'], lid + 21)
    S.add(xf(_nose, Hd, h), m['face'], lid + 20)
    S.add(xf(_hair_low if worn else _hair, Hd, h), m['hair'], lid + 22)
    if pony is not None:
        S.add(tube(pony, np.interp(np.linspace(0, 1, len(pony)), [0, 0.25, 1], [0.030, 0.048, 0.006]), 12), m['hair'], lid + 23)
    if hat is not None:
        S.add(xf(HAT_MESH, hat[0], hat[1]), m['hat'], lid + 24)


def staff(S, d, mat, lid):
    L = np.linspace(-STAFF_HALF, STAFF_HALF, 40)
    rr = np.array([0.0175 + (0.0045 if abs((x * 3.8 + 0.02) % 1 - 0.0) < 0.07 else 0) for x in L])
    V = tube([d['sc'] + d['sd'] * x for x in L], rr, 12)
    along = np.repeat(np.c_[(L * 3.8 / 7), L * 0, L * 0], 12, 0)
    S.add((V[0], V[1], V[2], np.concatenate([along, [[0.05, 0, 0], [0.05, 0, 0]]])), mat, lid)


def _plain(m):
    """Toạ độ gốc cố định: chất liệu gậy không vẽ đốt tre lên lưỡi kiếm."""
    return m[0], m[1], m[2], np.zeros_like(m[0]) + [0.05, 0, 0]


_blade = _plain(
    xf(tube([(0, 0, 0.10), (0, 0, 0.55), (0, 0, 0.80), (0, 0, 0.90)], [0.034, 0.032, 0.026, 0.003], 4), s=(1, 0.32, 1))
)
_guard = blob([cone((-0.055, 0, 0.085), (0.055, 0, 0.085), 0.016, 0.016)], 0.01, 0.007)
_hilt = tube([(0, 0, -0.17), (0, 0, 0.08)], [0.017, 0.015], 10)
SWORD_TIP = 0.90  # tính từ tay phải


def sword(S, d, m, lid):
    M = basis(d['sd'], d['Ch'][:, 0])
    S.add(xf(_blade, M, d['WR']), m['blade'], lid)
    S.add(xf(_guard, M, d['WR']), m['guard'], lid + 1)
    S.add(xf(_hilt, M, d['WR']), m['wrap'], lid + 2)


def ribbon(S, pts, side, wd, mat, lid):
    pts = np.asarray(pts)
    n = len(pts)
    V = []
    O = []
    for i in range(n):
        t = nrm(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        s = side[i] - t * (side[i] @ t)
        s = nrm(s)
        w = wd * np.interp(i / (n - 1), [0, 0.15, 0.8, 1], [0.45, 0.9, 1.0, 0.75])
        nn = nrm(np.cross(t, s)) * 0.007
        V += [pts[i] - s * w - nn * 0.3, pts[i] + nn, pts[i] + s * w - nn * 0.3]
        O += [[i / n, -1, 0], [i / n, 0, 0], [i / n, 1, 0]]
    F = []
    for i in range(n - 1):
        for j in range(2):
            p = i * 3 + j
            F += [(p, p + 1, p + 3), (p + 1, p + 4, p + 3)]
    V = np.array(V)
    F = np.array(F, np.int32)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    S.add((V, nrm(N), F, np.array(O)), mat, lid)


def scarf(S, d, tails, phase, mat, lid):
    """Vòng khăn quanh cổ và hai đuôi khăn (dây của rig.cloth ở khung đang vẽ)."""
    n, ch = d['neck'], d['Ch']
    ring = [
        n + ch @ np.array([0.090 * math.cos(a), 0.088 * math.sin(a) - 0.004, -0.026 - 0.030 * math.sin(a)])
        for a in np.linspace(0, 6.283, 15)
    ]
    S.add(blob([cone(ring[i], ring[i + 1], 0.043, 0.043) for i in range(14)], 0.015, 0.010), mat, lid)
    for k, P in enumerate(tails):
        side = [
            ch @ np.array([0.25, 0.1, 1.0]) if i < 3 else np.array([0.12 * math.sin(i * 0.8 + phase * 0.25 + k), 0.1, 1.0])
            for i in range(len(P))
        ]
        i = range(len(P))
        u = np.linspace(0, len(P) - 1, 44)
        side = np.stack([np.interp(u, i, np.asarray(side)[:, a]) for a in range(3)], 1)
        ribbon(S, CubicSpline(i, P)(u), side, 0.085 - 0.015 * k, mat, lid + 1 + k)


def hat_on(d):
    """Chỗ của nón khi đội trên đầu: (xoay, chỗ)."""
    a = math.radians(-7)
    tilt = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    return d['Hd'] @ tilt, d['h'] + d['Hd'] @ np.array([0, -0.012, 0.062])


def scarf_anchor(d, s):
    return d['neck'] + d['Ch'] @ np.array([s * 0.05, -0.085, -0.03]), nrm(d['Ch'] @ np.array([s * 0.35, -0.9, 0.25]))


def pony_anchor(d, worn):
    """Tóc buộc: dưới nón thì buộc thấp ở gáy, không đội nón thì buộc cao."""
    if worn:
        return d['h'] + d['Hd'] @ np.array([0, -0.150, -0.075]), nrm(d['Hd'] @ np.array([0, -0.8, -0.6]))
    return d['h'] + d['Hd'] @ np.array([0, -0.165, 0.115]), nrm(d['Hd'] @ np.array([0, -1, 0.45]))
