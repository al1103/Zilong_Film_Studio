"""Vũ khí cầm tay: mỗi thứ là một hàm vẽ từ đuôi `a` tới ngọn `end` (điểm 3D), và các số để tô vệt vung, đổ bóng."""

import numpy as np

from bones import V, nrm
from pen import INK, mix, perp, poly, spline, un

STRAW = (214, 170, 92)
WOOD = (146, 96, 52)
BAMBOO = (178, 168, 92)
STEEL = (206, 214, 226)


def ends(J, name):
    """Đuôi và ngọn vũ khí. fight.py đưa thẳng `ends`; phim viết tay thì tính từ tay phải theo `reach`."""
    if 'ends' in J:
        return J['ends']
    lo, hi = WEAPONS[name]['reach']
    return J['grip'] + J['wd'] * lo, J['grip'] + J['wd'] * hi


def broom(pn, a, end, st):
    """Chổi tre. st: lag (đầu chổi trễ theo đà), stub 0..1 (cháy cụt)."""
    d = nrm(end - a)
    b = end - d * 0.70
    sc = pn.S(b)
    pa, pb = pn.P(a), pn.P(b)
    D = un(pb - pa)
    N = perp(D)
    wa, wb = 0.017 * pn.S(a), 0.017 * pn.S(b)
    lag = st.get('lag', V(0, 0, 0))
    stub = st.get('stub', 0)
    L = 0.70 * (1 - 0.72 * stub)
    tip = b + nrm(d + lag * 0.55) * L
    pt = pn.P(tip)
    st_ = pn.S(tip)
    D2 = pt - pb
    n = 9
    n2 = perp(un(D2)) if np.hypot(*D2) > 3 else N
    face = abs(d @ pn.cam.f)
    wid = (0.21 * (1 - 0.45 * stub)) * st_
    r = np.random.default_rng(5)
    bul = 0.080 * pn.S(b)
    mid = pb + D2 * 0.35 + (perp(D) * 0)
    top = []
    for i in range(n * 2 + 1):
        u = i / (n * 2) * 2 - 1
        long = (1.0 - 0.10 * u * u) * (1.0 if i % 2 else 0.74 + 0.12 * r.random())
        top.append(pb + D2 * long + n2 * wid * u * (1.05 if i % 2 else 0.93) + un(D2) * (face * wid * 0.5 if i % 2 else 0))
    C0 = [pb + N * bul * 0.55, mid + n2 * bul * 1.55]
    C1 = [mid - n2 * bul * 1.55, pb - N * bul * 0.55]
    pts = np.array(C0 + top[::-1] + C1) if (np.array(top[-1]) - np.array(top[0])) @ n2 > 0 else np.array(C0 + top + C1)
    path = spline(pts, True, 0.5, range(2, 2 + len(top)))
    col = mix(STRAW, (60, 40, 34), 0.85 * stub)
    pn.shape(path, col, sc * 1.2, 0.045, 1.0)
    lit, sh, _ = pn.tone(col)
    for i in range(6):
        u = (i + 0.5) / 6 * 2 - 1
        q0 = pb + n2 * bul * 0.7 * u + D2 * 0.16
        q1 = pb + D2 * (0.62 + 0.2 * r.random()) + n2 * wid * 0.86 * u
        pn.stroke([q0, (q0 + q1) / 2 + n2 * bul * 0.15 * u, q1], pn.lw(sc) * 0.8, 0.4, mix(sh, INK, 0.45))
    shaft = poly([pa + N * wa, pb + N * wb, pb - N * wb, pa - N * wa])
    pn.shape(shaft, WOOD, sc, 0.012, 0.85, rim=0.007)
    for k in (0.18, 0.34, 0.52, 0.72):
        q = pa + (pb - pa) * k
        w = wa + (wb - wa) * k
        pn.stroke([q + N * w, q - N * w], 1.4, 1.4, mix(INK, WOOD, 0.3), 0)
    for k, c in ((0.02, (178, 40, 38)), (0.10, (178, 40, 38))):
        q = pb + D2 * k
        w = bul * (0.72 + k * 4)
        pn.shape(
            spline(
                [q + N * w - D * w * 0.35, q + N * w + D * w * 0.3, q - N * w + D * w * 0.3, q - N * w - D * w * 0.35],
                True,
                0.3,
            ),
            c,
            sc,
            0.02,
            0.7,
        )
    return pt


def _rod(pn, a, end, r, col, knots=()):
    pa, pb = pn.P(a), pn.P(end)
    D = un(pb - pa)
    N = perp(D)
    wa, wb = max(r * pn.S(a), 1.0), max(r * pn.S(end), 1.0)
    sc = pn.S((a + end) / 2)
    pn.shape(
        poly([pa + N * wa - D * wa * 0.4, pb + N * wb + D * wb * 0.4, pb - N * wb + D * wb * 0.4, pa - N * wa - D * wa * 0.4]),
        col,
        sc,
        r * 0.7,
        0.9,
        rim=0.008,
    )
    for k in knots:
        q = pa + (pb - pa) * k
        w = wa + (wb - wa) * k
        pn.stroke([q + N * w * 1.25, q - N * w * 1.25], pn.lw(sc) * 0.6, pn.lw(sc) * 0.6, mix(INK, col, 0.25), 0)
    return pa, pb, D, N, wa, wb, sc


def staff(pn, a, end, st):
    """Gậy tre, hai đầu bọc đồng."""
    pa, pb, D, N, wa, wb, sc = _rod(pn, a, end, 0.021, BAMBOO, (0.14, 0.30, 0.47, 0.63, 0.79, 0.92))
    for p, w, s in ((pa, wa, 1), (pb, wb, -1)):
        q = p + D * s * w * 3.2
        pn.shape(
            poly([p + N * w * 1.15, q + N * w * 1.15, q - N * w * 1.15, p - N * w * 1.15]), (196, 138, 62), sc, 0.01, 0.7, rim=0
        )


def sword(pn, a, end, st):
    """Kiếm thẳng: chuôi quấn vải, chắn tay, lưỡi có đường sáng. a là đuôi chuôi, chắn tay cách a 0,26 m."""
    d = nrm(end - a)
    g = a + d * 0.26
    _rod(pn, a, g, 0.019, (70, 46, 60), (0.25, 0.5, 0.75))
    pg, pe = pn.P(g), pn.P(end)
    D = un(pe - pg)
    N = perp(D)
    sc = pn.S(g)
    w0, w1 = max(0.027 * pn.S(g), 1.2), max(0.021 * pn.S(end), 1.0)
    L = np.hypot(*(pe - pg))
    tip = pe - D * min(w1 * 4, L * 0.3)
    blade = poly([pg + N * w0, tip + N * w1, pe, tip - N * w1, pg - N * w0])
    pn.shape(blade, STEEL, sc, 0.012, 0.9, rim=0.006)
    pn.stroke([pg + D * w0 * 2, tip], max(w0 * 0.35, 0.8), 0.6, (248, 252, 255) if pn.mono is None else pn.mono, 0.2)
    h = 0.062 * sc
    c = 0.016 * sc
    pn.shape(
        spline([pg + N * h - D * c, pg + N * h + D * c, pg - N * h + D * c, pg - N * h - D * c], True, 0.4),
        (206, 160, 74),
        sc,
        0.012,
        0.8,
        rim=0,
    )


# reach: đuôi và ngọn cách tay phải bao nhiêu mét theo hướng `d` (phim viết tay); smear: đoạn tính từ ngọn để tô vệt vung;
# tip: bề dày đầu ngọn khi đổ bóng; burn: đoạn bén lửa tính từ ngọn (0 là không cháy); cols: màu vệt vung
WEAPONS = {
    'broom': {
        'draw': broom,
        'reach': (-0.80, 1.32),
        'smear': (0.62, 0.02),
        'tip': 0.16,
        'burn': 0.70,
        'cols': ((226, 190, 116), (250, 228, 170), (150, 108, 60)),
    },
    'staff': {
        'draw': staff,
        'reach': (-0.72, 1.12),
        'smear': (0.42, 0.0),
        'tip': 0.02,
        'burn': 0,
        'cols': ((206, 196, 128), (246, 240, 196), (120, 112, 66)),
    },
    'sword': {
        'draw': sword,
        'reach': (-0.16, 0.98),
        'smear': (0.62, 0.0),
        'tip': 0.02,
        'burn': 0,
        'cols': ((206, 226, 238), (252, 254, 255), (112, 136, 164)),
    },
}
