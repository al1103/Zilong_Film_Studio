"""Người thường và người khổng lồ, vẽ phẳng 2D từ khớp xương 3D (bones.solve hoặc fight.py đưa vào).

Mỗi nhân vật là dữ liệu (`cast`): dáng người, vũ khí, kiểu tóc, nón, dấu trên má và bảng màu. Hàm vẽ đọc màu ở các biến viết hoa
bên dưới; `wearing` đổi chúng theo từng người ngay trước khi vẽ.
"""

import contextlib
import math

import numpy as np
import skia

from bones import CAST, V, nrm
from pen import *
from weapons import WEAPONS, ends

COLORS = {  # tên màu trong catalog.json -> biến màu ở đây
    'skin': 'SKIN', 'hair': 'HAIR', 'robe': 'TUNIC', 'trim': 'TUNIC2', 'trousers': 'PANT', 'sash': 'SASH', 'wrap': 'WRAP',
    'cloak': 'CAPE', 'cloak2': 'CAPE2', 'giant-skin': 'UPSKIN', 'giant-legs': 'UPPANT', 'mask': 'MASK', 'rope': 'ROPE',
}  # fmt: skip
HAIR_AT = {  # gốc bó tóc trên đầu (tính theo cỡ đầu), bề rộng
    'flame': ((-0.16, 0, 0.44), 1.0),
    'tail': ((-0.44, 0, 0.26), 0.72),
}


def cast(name, kind='person', weapon=None, hair='flame', hat=None, mark=False, colors=None):
    """Khai một nhân vật; tên này là `who` của Track và khoá của Shot.tracks."""
    CAST[name] = {'kind': kind, 'weapon': weapon, 'hair': hair, 'hat': hat, 'mark': mark, 'colors': colors or {}}
    return CAST[name]


@contextlib.contextmanager
def wearing(look):
    """Tạm đổi bảng màu sang của nhân vật này."""
    old = {COLORS[k]: globals()[COLORS[k]] for k in look['colors']}
    globals().update({COLORS[k]: tuple(v) for k, v in look['colors'].items()})
    try:
        yield
    finally:
        globals().update(old)


SKIN = (236, 176, 132)
HAIR = (38, 30, 44)
TUNIC = (236, 170, 48)
TUNIC2 = (250, 214, 120)
PANT = (44, 62, 104)
SASH = (196, 48, 40)
WRAP = (236, 224, 200)
FACE0 = dict(open=1.0, brow=0.35, browy=0.0, gaze=(0, 0), mouth='line', smile=0.25, sweat=0, squint=0)


def headpts(J, S):
    C0 = J['head']
    R = J['HR']
    h = S
    return lambda f, l, u: C0 + R @ np.array([f, l, u]) * h


def head_person(pn, J, ex, hair, look):
    E = dict(FACE0)
    E.update(ex or {})
    s = 0.285
    H = headpts(J, s)
    R = J['HR']
    cam = pn.cam
    view = nrm(cam.eye - J['head'])
    fz = view @ R[:, 0]
    lz = view @ R[:, 1]
    sc = pn.S(J['head'])
    lw = pn.lw(sc)
    P = lambda *a: pn.P(H(*a))

    # tai
    def ear(sd):
        if (sd * lz) < -0.35:
            return
        q = [P(-0.02, sd * 0.42, 0.06), P(-0.08, sd * 0.56, 0.10), P(-0.10, sd * 0.55, -0.06), P(-0.02, sd * 0.42, -0.16)]
        pn.shape(spline(q, True, 0.55), SKIN, sc, 0.012, 0.8)

    def tuft():
        if look['hair'] not in HAIR_AT:
            return
        at, wide = HAIR_AT[look['hair']]
        root = H(*at)
        N = [root] + list(hair)
        q = np.array([pn.P(p) for p in N])
        np.random.default_rng(3)
        w = s * sc
        T = np.gradient(q, axis=0)
        T /= np.maximum(np.hypot(*T.T), 1e-6)[:, None]
        Nn = np.stack([-T[:, 1], T[:, 0]], -1)
        W = np.array([0.15, 0.36, 0.46, 0.38, 0.20, 0.03])[: len(q)] * w * wide
        L = []
        Rr = []
        for i in range(len(q)):
            L.append(q[i] + Nn[i] * W[i])
            Rr.append(q[i] - Nn[i] * W[i])
            if 0 < i < len(q) - 1:
                t = q[i + 1] - q[i]
                L.append(q[i] + Nn[i] * W[i] * 1.30 + t * 0.42 + T[i] * w * 0.10)
                Rr.append(q[i] - Nn[i] * W[i] * 1.24 + t * 0.30 + T[i] * w * 0.08)
        cs = [i for i in range(len(L)) if i % 2 == 0 and i > 0]
        pts = L + [q[-1] + T[-1] * w * 0.22] + Rr[::-1]
        n = len(L)
        cor = cs + [n] + [2 * n - i for i in cs]
        pa = spline(pts, True, 0.5, cor)
        pn.shape(pa, HAIR, sc, 0.05, 1.05, rim=0.022)
        hl = mix(pn.tone(HAIR)[0], (120, 110, 150), 0.35)
        for k in (-0.35, 0.12):
            pn.inside(
                pa,
                spline(
                    np.concatenate(
                        [
                            q[1:-1] + Nn[1:-1] * (W[1:-1] * (k + 0.10))[:, None],
                            (q[1:-1] + Nn[1:-1] * (W[1:-1] * k)[:, None])[::-1],
                        ]
                    ),
                    True,
                    0.5,
                ),
                hl,
            )
        b = pn.P(root + (np.asarray(hair[0]) - root) * 0.35)
        D = un(q[1] - q[0])
        M = perp(D)
        ww = 0.19 * w * (1.0 if wide == 1.0 else 0.8)
        pn.shape(
            spline(
                [b + M * ww - D * w * 0.09, b + M * ww + D * w * 0.07, b - M * ww + D * w * 0.07, b - M * ww - D * w * 0.09],
                True,
                0.35,
            ),
            SASH,
            sc,
            0.02,
            0.85,
        )

    upz = view @ R[:, 2]
    if look['hat'] and upz < 0:
        leaf_hat(pn, J, s, 'inside')
    if fz > -0.15 or upz < 0:
        tuft()
    # sọ và hàm
    cs = [
        (-0.08, 0, 0.10, 0.44),
        (0.10, 0, 0.14, 0.38),
        (0.02, 0.20, -0.20, 0.20),
        (0.02, -0.20, -0.20, 0.20),
        (0.20, 0.10, -0.34, 0.12),
        (0.20, -0.10, -0.34, 0.12),
        (0.30, 0, -0.44, 0.085),
    ]
    base = spline(hullc([(*P(f, l, u), r * s * sc) for f, l, u, r in cs], 16), True, 0.5)
    ear(1 if lz < 0 else -1)
    pn.shape(base, SKIN, sc, 0.050, 1.05, rim=0.012)
    ear(1 if lz > 0 else -1)
    lit, sh, _ = pn.tone(SKIN)
    # mũi: khi nghiêng thì nhô ra
    if fz > -0.25 and abs(lz) > 0.55:
        q = [P(0.42, 0, 0.02), P(0.60, 0, -0.14), P(0.40, 0, -0.20)]
        pn.cv.drawPath(poly(q), pn.paint(lit))
        pn.stroke([q[0], (q[0] + q[1]) / 2 + 0 * q[0], q[1]], lw * 0.6, lw * 0.9)
        pn.stroke([q[1], q[2]], lw * 0.9, lw * 0.3)
    elif fz > 0.1:
        pn.stroke(
            [
                P(0.52, -0.02 * np.sign(lz or 1), -0.10),
                P(0.55, 0.03 * np.sign(lz or 1), -0.17),
                P(0.50, -0.05 * np.sign(lz or 1), -0.19),
            ],
            0.8,
            lw * 0.75,
        )
    brows = []
    pn.cv.save()
    pn.cv.clipPath(base, True)
    if fz > -0.3:
        for sd in (1, -1):
            n = R @ nrm(V(0.80, sd * 0.52, 0))
            vis = n @ view
            if vis < 0.10:
                continue
            o = E['open'] * (0.55 if E['squint'] else 1)
            F = lambda l, u: H(0.475 - 1.05 * max(abs(l) - 0.02, 0) ** 1.9 * 0.9, sd * l, u - 0.02)
            T = lambda l, u: pn.P(F(l, u))
            up = [
                T(0.075, -0.02),
                T(0.13, 0.055 + 0.045 * o),
                T(0.21, 0.075 + 0.055 * o),
                T(0.29, 0.055 + 0.03 * o),
                T(0.325, 0.03),
            ]
            lo = [T(0.27, -0.055 * o + 0.0), T(0.18, -0.085 * o), T(0.10, -0.06 * o)]
            if o > 0.12:
                e = spline(up + lo, True, 0.5, (0, 4))
                white = mix((250, 246, 236), sh, 0.12)
                pn.cv.drawPath(e, pn.paint(white if pn.mono is None else pn.mono))
                g = E['gaze']
                c = T(0.195 + sd * 0 + g[0] * sd * 0.07, 0.012 + g[1] * 0.05)
                cu = T(0.195, 0.10)
                rr = np.hypot(*(cu - T(0.195, 0)))
                wr = max(np.hypot(*(T(0.27, 0) - T(0.12, 0))) * 0.36, 1.0)
                iris = skia.Path().addOval(
                    skia.Rect.MakeLTRB(float(c[0] - wr), float(c[1] - rr * 1.02), float(c[0] + wr), float(c[1] + rr * 0.88))
                )
                pn.inside(e, iris, (74, 34, 30))
                pu = skia.Path().addOval(
                    skia.Rect.MakeLTRB(
                        float(c[0] - wr * 0.52), float(c[1] - rr * 0.65), float(c[0] + wr * 0.52), float(c[1] + rr * 0.5)
                    )
                )
                pn.inside(e, pu, (12, 8, 14))
                glow = E.get('glow', 0)
                if glow:
                    pn.inside(
                        e,
                        skia.Path().addOval(
                            skia.Rect.MakeLTRB(
                                float(c[0] - wr * 0.8), float(c[1] + rr * 0.05), float(c[0] + wr * 0.8), float(c[1] + rr * 0.8)
                            )
                        ),
                        (255, 150, 40),
                        int(230 * glow),
                    )
                pn.cv.drawCircle(
                    float(c[0] - wr * 0.35), float(c[1] - rr * 0.42), float(max(wr * 0.30, 0.8)), pn.paint((255, 255, 255))
                )
                pn.stroke(up, lw * 1.5, lw * 1.9, mid=1.2)
                pn.stroke([up[4], T(0.37, 0.075)], lw * 1.6, 0.4)
                pn.stroke(lo, lw * 0.5, lw * 0.35, mix(INK, SKIN, 0.25))
            else:
                pn.stroke([T(0.075, -0.03), T(0.19, -0.07), T(0.33, -0.01)], lw * 1.2, lw * 1.6, mid=1)
            b = E['brow']
            by = 0.225 + E['browy']
            brows.append([T(0.05, by - 0.13 * b), T(0.17, by + 0.01 - 0.02 * b), T(0.35, by - 0.03 + 0.07 * b)])
        # miệng
        M = lambda l, u: pn.P(H(0.44 - 0.9 * abs(l) ** 1.7, l, u - 0.30))
        m = E['mouth']
        k = E['smile']
        if fz > 0.02 or abs(lz) > 0.6:
            sg = np.sign(lz or 1)
            if m == 'line':
                pn.stroke(
                    [
                        M(-0.10, 0.035 * k * (0.2 if sg > 0 else 1)),
                        M(0, -0.02 * k),
                        M(0.10, 0.035 * k * (1 if sg > 0 else 0.2)),
                    ],
                    lw * 0.7,
                    lw * 0.8,
                    mid=0.8,
                )
            elif m == 'smirk':
                pn.stroke([M(-0.09 * sg, -0.012), M(0.03 * sg, -0.015), M(0.15 * sg, 0.055)], lw * 0.6, lw * 1.1, mid=0.8)
                pn.stroke([M(0.155 * sg, 0.075), M(0.16 * sg, 0.03)], lw * 0.5, lw * 0.5)
            elif m in ('yell', 'grit', 'oh'):
                W, Hh = (0.15, 0.105) if m == 'yell' else ((0.15, 0.055) if m == 'grit' else (0.055, 0.05))
                cy = 0.035 if m != 'grit' else -0.012
                q = spline(
                    [M(-W, cy), M(0, 0.02 + Hh * 0.25), M(W, cy), M(W * 0.7, -Hh), M(0, -Hh * 1.25), M(-W * 0.7, -Hh)],
                    True,
                    0.5,
                )
                pn.cv.drawPath(q, pn.paint((78, 20, 26)))
                if m == 'yell':
                    pn.inside(q, spline([M(-0.09, -Hh * 1.3), M(0, -Hh * 0.55), M(0.09, -Hh * 1.3)], True, 0.5), (206, 84, 72))
                    pn.inside(q, poly([M(-W, 0.09), M(W, 0.09), M(W, 0.012), M(0, -0.004), M(-W, 0.012)]), (250, 246, 236))
                if m == 'grit':
                    pn.cv.drawPath(q, pn.paint((250, 246, 236)))
                    pn.stroke([M(-W, -0.012), M(0, -0.02), M(W, -0.012)], 1, 1)
                    [pn.stroke([M(x, 0.04), M(x, -Hh)], 0.9, 0.9) for x in (-0.08, 0, 0.08)]
                pn.cv.drawPath(
                    q, skia.Paint(Color=C(INK), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=lw * 0.8)
                )
        if look['mark'] and (R @ nrm(V(0.7, -0.75, 0))) @ view > 0.15:  # miếng dán má: dấu hiệu riêng
            c = lambda a, b: T_(a, b)
            T_ = lambda l, u: pn.P(H(0.475 - 1.05 * max(abs(l) - 0.02, 0) ** 1.9 * 0.9, l, u))
            pn.shape(
                poly([c(-0.17, -0.20), c(-0.31, -0.14), c(-0.335, -0.205), c(-0.195, -0.265)]),
                (248, 238, 214),
                sc,
                0.0,
                0.55,
                rim=0,
                flat=True,
            )
            pn.stroke([c(-0.235, -0.17), c(-0.26, -0.235)], lw * 0.4, lw * 0.4, mix(INK, SKIN, 0.5), 0)
    pn.cv.restore()
    # chỏm tóc: vùng tóc trên sọ (ô lưới mặt cầu nhìn thấy được)
    na, nu = 26, 12
    g = skia.Path()
    rr = 0.485

    def hl(az):
        a = abs(az)
        return (
            0.40
            - 0.06 * max(0, 1 - a / 0.9)
            - 0.50 * min(max((a - 1.05) / 0.25, 0), 1)
            - 0.42 * min(max((a - 1.6) / 0.5, 0), 1)
        )  # chân tóc theo góc

    az = np.linspace(-math.pi, math.pi, na + 1)
    G = []
    for i, a in enumerate(az):
        lo = hl(a)
        us = np.linspace(lo, 1.0, nu + 1)
        us = np.clip(us * math.pi / 2, -1.4, math.pi / 2)
        G.append(
            np.stack([np.cos(us) * math.cos(a) * rr * 1.0, np.cos(us) * math.sin(a) * rr * 0.97, np.sin(us) * rr * 1.04], -1)
            + V(-0.06, 0, 0.10)
        )
    G = np.array(G)
    W3 = J['head'] + (G @ R.T) * s
    N3 = (G - V(-0.06, 0, 0.10)) @ R.T
    q = pn.P(W3.reshape(-1, 3)).reshape(na + 1, nu + 1, 2)
    vis = ((cam.eye - W3) * N3).sum(-1) > 0
    for i in range(na):
        for j in range(nu):
            if vis[i, j] or vis[i + 1, j] or vis[i, j + 1] or vis[i + 1, j + 1]:
                g.moveTo(*map(float, q[i, j]))
                g.lineTo(*map(float, q[i + 1, j]))
                g.lineTo(*map(float, q[i + 1, j + 1]))
                g.lineTo(*map(float, q[i, j + 1]))
                g.close()
    pc = pn.tone(HAIR)[1 if pn.back > 0.55 else 0]
    pn.cv.drawPath(g, skia.Paint(Color=C(pc), AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=2.2))
    # mái nhọn trên trán và hai bên
    for a, L, dx in (
        (-1.05, 0.26, 0.10),
        (-0.66, 0.20, 0.10),
        (-0.30, 0.30, 0.13),
        (0.08, 0.17, 0.10),
        (0.40, 0.29, 0.10),
        (0.78, 0.20, 0.10),
        (1.10, 0.28, 0.06),
        (1.42, 0.22, 0),
        (-1.40, 0.22, 0),
    ):
        i = (a + math.pi) / (2 * math.pi) * na
        c = np.array([math.cos(a) * math.cos(hl(a) * 1.5), math.sin(a) * math.cos(hl(a) * 1.5), math.sin(hl(a) * 1.5)])
        pt = J['head'] + R @ (c * rr + V(-0.06, 0, 0.10)) * s
        if (cam.eye - pt) @ (R @ c) < 0.02:
            continue
        t = V(-math.sin(a), math.cos(a), 0)
        f = lambda k, d: pn.P(
            J['head'] + R @ (c * rr * 1.03 + V(-0.06, 0, 0.10) + t * k - V(-0.03 * math.cos(a), 0, 1) * d) * s
        )
        pn.cv.drawPath(
            spline([f(-0.13, -0.08), f(-0.10, L * 0.35), f(dx, L), f(0.12, L * 0.30), f(0.14, -0.08)], True, 0.45, (2,)),
            skia.Paint(Color=C(pc), AntiAlias=True),
        )
    for q_ in brows:
        pn.stroke(q_, lw * 2.1, lw * 0.7, mix(HAIR, INK, 0.6), mid=1.2)
    # vệt sáng tóc
    if pn.back < 0.55:
        c2 = mix(pn.tone(HAIR)[0], (150, 140, 180), 0.4)
        for a in (-0.7, -0.3, 0.35, 0.8):
            c = [
                J['head']
                + R
                @ (
                    np.array([math.cos(a + k) * math.cos(e), math.sin(a + k) * math.cos(e), math.sin(e)]) * 0.505
                    + V(-0.06, 0, 0.10)
                )
                * s
                for k, e in ((-0.10, 0.70), (-0.03, 0.95), (0.0, 1.1))
            ]
            if (cam.eye - c[1]) @ (c[1] - J['head']) > 0:
                pn.stroke(pn.P(np.array(c)), lw * 1.6, 0.3, c2)
    if not (fz > -0.15 or upz < 0):
        tuft()
    if look['hat']:
        leaf_hat(pn, J, s, 'rim' if upz < 0 else 'top')


LEAF = (226, 200, 132)


def leaf_hat(pn, J, s, part):
    """Nón lá. Nhìn từ dưới lên: lòng nón vẽ trước đầu, vành vẽ sau đầu."""
    H = headpts(J, s)
    th = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    rim = pn.P(np.array([H(-0.06 + 1.02 * math.cos(a), 1.02 * math.sin(a), 0.24) for a in th]))
    tip = pn.P(H(-0.10, 0, 0.98))
    sc = pn.S(J['head'])
    mouth = spline(rim, True, 0.5)
    if part == 'inside':
        pn.shape(mouth, mix(LEAF, (60, 40, 40), 0.62), sc, 0.02, 1.0, rim=0, flat=True)
        return
    shell = hull(np.concatenate([rim, [tip]]))
    path = poly(shell)
    if part == 'rim':
        path = skia.Op(path, mouth, skia.PathOp.kDifference_PathOp) or path
    pn.shape(path, LEAF, sc, 0.06, 1.05, rim=0.02)
    lit, sh, _ = pn.tone(LEAF)
    pn.cv.save()
    pn.cv.clipPath(path, True)
    for k in (0.36, 0.60, 0.82):
        ring = tip + (rim - tip) * k
        near = [
            i
            for i in range(40)
            if (pn.cam.eye - H(math.cos(th[i]), math.sin(th[i]), 0.5)) @ (J['HR'] @ V(math.cos(th[i]), math.sin(th[i]), 0.7))
            > 0
        ]
        runs = [i for i in near if (i - 1) % 40 not in near]
        first = runs[0] if runs else 0
        arc = [ring[(first + i) % 40] for i in range(len(near))]
        if len(arc) > 3:
            pn.stroke(arc, pn.lw(sc) * 0.45, pn.lw(sc) * 0.45, mix(sh, INK, 0.25), 0.4)
    for i in range(0, 40, 4):
        pn.stroke([tip + (rim[i] - tip) * 0.2, rim[i]], 0.4, pn.lw(sc) * 0.35, mix(sh, INK, 0.12), 0.4)
    pn.cv.restore()


def body_prof(pn, J, levels):
    """levels: (điểm 3D, nửa rộng ngang, nửa dày trước sau). Trả về đường viền trái, phải trên màn hình."""
    CR = J['CR']
    v = pn.cam.f
    L = []
    Rr = []
    q = [pn.P(p) for p, _, _ in levels]
    for i, (p, a, b) in enumerate(levels):
        k = J['hipR'] if i >= len(levels) - 2 else CR
        cs = abs(v @ k[:, 0])
        sn = abs(v @ k[:, 1])
        w = math.sqrt((a * cs) ** 2 + (b * sn) ** 2 + 1e-9) * pn.S(p)
        t = un(q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)])
        n = perp(t)
        L.append(q[i] + n * w)
        Rr.append(q[i] - n * w)
    return L, Rr


def draw_person(pn, J, st):
    """Người thường: áo cộc vạt chéo, quần túm, thắt lưng hai dải."""
    look = st['look']
    cam = pn.cam
    v = cam.f
    CR = J['CR']
    J['hipR']
    pn.S(J['waist'])
    facing = -(CR[:, 0] @ v)
    lside = -(CR[:, 1] @ v)  # >0: bên trái gần máy
    zz = lambda p: (p - cam.eye) @ v

    def leg(n):
        a, k, f = J['hip' + n], J['kn' + n], J['an' + n]
        q = [pn.P(a), pn.P(k), pn.P(f)]
        s = (pn.S(a) + pn.S(k) + pn.S(f)) / 3
        sh = J['kn' + n] + (f - k) * 0.42
        s2 = pn.S(f)
        l, r = limb_pts(
            (pn.P(k + (f - k) * 0.25), pn.P(k + (f - k) * 0.62), pn.P(f)), np.array([0.052, 0.055, 0.045, 0.040, 0.036]) * s2
        )
        foot(pn, f, J['fd' + n], J['fu' + n], 0.135, SKIN)
        pn.shape(spline(np.concatenate([l, r[::-1]]), True, 0.5), WRAP, s2, 0.022, 0.9)
        for t in (0.60, 0.72, 0.84):
            p = pn.P(k + (f - k) * t)
            D = un(q[2] - q[1])
            M = perp(D)
            w = 0.046 * s2
            pn.stroke([p + M * w - D * w * 0.4, p - M * w + D * w * 0.5], 1.6, 1.0, mix(INK, WRAP, 0.35))
        l, r = limb_pts((q[0], q[1], pn.P(sh)), np.array([0.105, 0.120, 0.100, 0.115, 0.080]) * s, sharp=1.1)
        D = un(pn.P(sh) - q[1])
        M = perp(D)
        hem = [
            pn.P(sh) + M * 0.098 * s - D * 0.01 * s,
            pn.P(sh) + M * 0.03 * s + D * 0.035 * s,
            pn.P(sh) - M * 0.04 * s + D * 0.012 * s,
            pn.P(sh) - M * 0.098 * s + D * 0.02 * s,
        ]
        pa = spline(np.concatenate([l[:-1], hem, r[:-1][::-1]]), True, 0.5, (4, 5, 6, 7, 8))
        pn.shape(pa, PANT, s, 0.055, 1.05)
        kk = q[1]
        cr = np.sign(un(q[1] - q[0]) @ perp(un(q[2] - q[1])) + 1e-6)
        c = mix(INK, PANT, 0.25)
        M2 = perp(un(q[2] - q[0]))
        pn.stroke([kk - M2 * cr * -0.07 * s, kk + M2 * cr * 0.0 * s + un(q[0] - kk) * 0.04 * s], pn.lw(s) * 0.9, 0.3, c)
        pn.stroke([kk - M2 * cr * -0.06 * s + D * 0.05 * s, kk + D * 0.10 * s - M2 * cr * 0.03 * s], pn.lw(s) * 0.7, 0.3, c)
        pn.stroke([q[0] + (kk - q[0]) * 0.25 + M2 * 0.05 * s, q[0] + (kk - q[0]) * 0.7 + M2 * 0.03 * s], pn.lw(s) * 0.6, 0.3, c)

    def arm(n, upper=True):
        a, e, h = J['sh' + n], J['el' + n], J['ha' + n]
        s = (pn.S(a) + pn.S(e) + pn.S(h)) / 3
        q = [pn.P(a), pn.P(e), pn.P(h)]
        l, r = limb_pts(q, np.array([0.056, 0.052, 0.042, 0.046, 0.030]) * s)
        pa = spline(np.concatenate([l, r[::-1]]), True, 0.5)
        pn.shape(pa, SKIN, s, 0.030, 1.0)
        D = un(q[2] - q[1])
        l, r = limb_pts(
            (q[1] + (q[2] - q[1]) * 0.42, q[1] + (q[2] - q[1]) * 0.7, q[1] + (q[2] - q[1]) * 0.97),
            np.array([0.050, 0.050, 0.045, 0.041, 0.037]) * s,
        )
        pa = spline(np.concatenate([l, r[::-1]]), True, 0.4, (0, 4, 5, 9))
        pn.shape(pa, WRAP, s, 0.024, 0.9)
        M = perp(D)
        for t in (0.55, 0.68, 0.81):
            p = q[1] + (q[2] - q[1]) * t
            w = 0.045 * s
            pn.stroke([p + M * w - D * w * 0.5, p - M * w + D * w * 0.4], 1.5, 1.0, mix(INK, WRAP, 0.35))
        # áo cộc tay: vạt vai
        k = 0.40
        p = q[0] + (q[1] - q[0]) * k
        D1 = un(q[1] - q[0])
        M = perp(D1)
        w = 0.078 * s
        c0 = q[0] - D1 * 0.03 * s
        pn.shape(
            spline(
                [
                    c0 + M * w * 0.85,
                    q[0] + (p - q[0]) * 0.5 + M * w * 1.12,
                    p + M * w * 1.22,
                    p + M * w * 0.3 + D1 * w * 0.32,
                    p - M * w * 0.4 + D1 * w * 0.05,
                    p - M * w * 1.2 + D1 * w * 0.25,
                    q[0] + (p - q[0]) * 0.5 - M * w * 1.12,
                    c0 - M * w * 0.85,
                ],
                True,
                0.5,
                (2, 3, 4, 5),
            ),
            TUNIC,
            s,
            0.032,
            1.0,
        )

    def hand(n):
        h = J['ha' + n]
        fo = nrm(h - J['el' + n])
        on = (n == 'r' and st.get('rgrip', 1)) or (n == 'l' and st.get('two', 1))
        if on:
            fist(pn, h + fo * 0.03, J['wd'], fo, 0.066, SKIN)
        else:
            palm(pn, h + fo * 0.03, fo, st.get('spread', 1.0), 0.066, SKIN, 0.15, up=V(0, 0, 1))

    def tails():
        for ch, wd in zip(st.get('sash', []), (0.050, 0.040)):
            q = pn.P(np.array(ch))
            s = pn.S(ch[len(ch) // 2])
            T = np.gradient(q, axis=0)
            T /= np.maximum(np.hypot(*T.T), 1e-6)[:, None]
            N = np.stack([-T[:, 1], T[:, 0]], -1)
            w = np.linspace(wd * 0.6, wd * 1.35, len(q))[:, None] * s
            e = q[-1] + T[-1] * wd * s * 0.9
            pts = np.concatenate([q + N * w, [e + N[-1] * w[-1] * 0.9, q[-1], e - N[-1] * w[-1] * 0.9], (q - N * w)[::-1]])
            m = len(q)
            pn.shape(spline(pts, True, 0.5, (m - 1, m, m + 1, m + 2, m + 3)), SASH, s, 0.028, 0.95)

    def neck_():
        up = J['up']
        ne = J['neck']
        s = pn.S(ne)
        nk = pn.P(ne - up * 0.02)
        hd = pn.P(J['head'] - J['HR'][:, 2] * (0.13 if facing < -0.2 else 0.07))
        D = un(hd - nk)
        M2 = perp(D)
        w = 0.046 * s
        pn.shape(poly([nk + M2 * w * 1.25, hd + M2 * w, hd - M2 * w, nk - M2 * w * 1.25]), SKIN, s, 0.05, 1.0)

    def torso():
        pel, wa, ch, ne = J['pel'], J['waist'], J['chest'], J['neck']
        # vạt áo dưới: ôm theo đùi
        s = pn.S(pel)
        dn = nrm(pel - wa)
        thL = J['hipl'] + (J['knl'] - J['hipl']) * 0.50
        thR = J['hipr'] + (J['knr'] - J['hipr']) * 0.50
        fl = st.get('skirt', V(0, 0, 0))
        L, Rr = body_prof(pn, J, [(wa, 0.098, 0.078), (pel, 0.135, 0.110)])
        cands = []
        for t in (thL, thR):
            c = pn.P(t + fl * 0.5 + dn * 0.02)
            cands.append(c)
        ax = un(pn.P(pel) - pn.P(wa))
        M = perp(ax)
        cen = pn.P(pel)
        u = sorted([(c - cen) @ M for c in cands])
        dl = [(c - cen) @ ax for c in cands]
        max(np.mean(dl), 0.10 * s)
        a = cen + M * (u[1] + 0.115 * s) + ax * (dl[0] if (cands[0] - cen) @ M > (cands[1] - cen) @ M else dl[1])
        b = cen + M * (u[0] - 0.115 * s) + ax * (dl[1] if (cands[0] - cen) @ M > (cands[1] - cen) @ M else dl[0])
        md = (a + b) / 2 + ax * 0.05 * s
        sg = 1 if (L[1] - cen) @ M > 0 else -1
        Lq, Rq = (L, Rr) if sg > 0 else (Rr, L)
        slit = md - ax * 0.13 * s + M * 0.04 * s * np.sign(lside + 0.01)
        pts = [
            Lq[0],
            Lq[1],
            a,
            (a + md) / 2 + ax * 0.035 * s,
            md + M * 0.05 * s,
            slit,
            md - M * 0.02 * s,
            (b + md) / 2 + ax * 0.02 * s,
            b,
            Rq[1],
            Rq[0],
        ]
        pa = spline(pts, True, 0.5, (2, 4, 5, 6, 8, 0, 10))
        pn.shape(pa, TUNIC, s, 0.060, 1.05)
        cc = mix(INK, TUNIC, 0.30)
        pn.stroke([Lq[1] * 0.7 + cen * 0.3, (Lq[1] * 0.4 + a * 0.6) * 0.8 + md * 0.2], pn.lw(s) * 0.8, 0.3, cc)
        pn.stroke([Rq[1] * 0.6 + cen * 0.4, (Rq[1] * 0.4 + b * 0.6) * 0.8 + md * 0.2], pn.lw(s) * 0.8, 0.3, cc)
        # thân
        up = J['up']
        L, Rr = body_prof(
            pn,
            J,
            [
                (ne + up * 0.015, 0.055, 0.05),
                (ne - up * 0.035, 0.150, 0.075),
                (ch, 0.150, 0.105),
                ((ch + wa) / 2, 0.128, 0.098),
                (wa, 0.100, 0.080),
                (wa - up * 0.03, 0.104, 0.084),
            ],
        )
        pa = spline(L + Rr[::-1], True, 0.5, (0, 5, 6, 11))
        pn.shape(pa, TUNIC, s, 0.055, 1.05)
        if facing > -0.25:  # cổ áo chéo và viền sáng
            f = lambda a, b, u: pn.P(ch + (ne - ch) * u + CR @ V(b, a, 0))
            q = [f(0.055, 0.03, 1.08), f(0.02, 0.095, 0.55), f(-0.045, 0.105, -0.35), f(-0.085, 0.08, -1.15)]
            q2 = [f(-0.055, 0.03, 1.08), f(-0.02, 0.09, 0.60), f(0.005, 0.10, 0.30)]
            for Q in (q2, q):
                e = spline(
                    np.concatenate(
                        [np.array(Q), (np.array(Q) + perp(un(Q[-1] - Q[0])) * 0.030 * s * (1 if Q is q else -1))[::-1]]
                    ),
                    True,
                    0.5,
                    (0, len(Q) - 1, len(Q), 2 * len(Q) - 1),
                )
                pn.cv.save()
                pn.cv.clipPath(pa, True)
                pn.shape(e, TUNIC2, s, 0.0, 0.7, rim=0, flat=True)
                pn.cv.restore()
            sk = poly([f(0.05, 0.04, 1.15), f(0.012, 0.09, 0.62), f(-0.05, 0.04, 1.15)])
            pn.cv.drawPath(sk, pn.paint(pn.tone(SKIN)[1]))
            pn.stroke([f(0.10, 0.07, -0.2), f(0.04, 0.09, -0.7)], pn.lw(s) * 0.7, 0.3, cc)
        else:
            f = lambda a, b, u: pn.P(ch + (ne - ch) * u + CR @ V(b, a, 0))
            pn.stroke([f(0, -0.09, 0.9), f(0.01, -0.10, 0), f(-0.01, -0.08, -1.0)], pn.lw(s) * 0.8, 0.3, cc)
            pn.stroke([f(0.10, -0.08, 0.3), f(0.05, -0.10, -0.2)], pn.lw(s) * 0.8, 0.3, cc)
            pn.stroke([f(-0.10, -0.08, 0.2), f(-0.06, -0.10, -0.4)], pn.lw(s) * 0.8, 0.3, cc)
        # thắt lưng
        q = pn.P(wa - up * 0.005)
        D = un(pn.P(wa + up * 0.1) - pn.P(wa - up * 0.1))
        M = perp(D)
        wl = np.hypot(*(np.array(L[4]) - Rr[4])) / 2 * 1.10
        h2 = 0.052 * s
        bl = spline(
            [
                q + M * wl + D * h2,
                q + D * h2 * 0.55,
                q - M * wl + D * h2,
                q - M * wl * 1.03 - D * h2,
                q - D * h2 * 1.4,
                q + M * wl * 1.03 - D * h2,
            ],
            True,
            0.4,
            (0, 2, 3, 5),
        )
        pn.shape(bl, SASH, s, 0.030, 1.0)
        pn.stroke(
            [q + M * wl * 0.9 + D * h2 * 0.1, q - D * h2 * 0.35, q - M * wl * 0.9 + D * h2 * 0.2],
            pn.lw(s) * 0.6,
            pn.lw(s) * 0.5,
            mix(INK, SASH, 0.3),
        )
        kn = pn.P(wa + CR @ V(-0.085, 0.03, 0))
        if facing < 0.2:
            r = 0.045 * s
            pn.shape(
                spline([kn + [r, -r * 0.7], kn + [r * 0.8, r], kn + [-r, r * 0.8], kn + [-r * 0.9, -r * 0.9]], True, 0.6),
                SASH,
                s,
                0.02,
                0.9,
            )

    zt = zz(J['chest'])
    legs = sorted('lr', key=lambda n: -zz((J['kn' + n] + J['an' + n] + J['hip' + n]) / 3))
    grip = J['grip']
    wz = zz((grip + J['hal']) / 2 if st.get('two', 1) else grip)
    front = {n: zz((J['ha' + n] + J['el' + n]) / 2) < zt + 0.02 for n in 'lr'}
    wfront = wz < zt - 0.02
    if facing > 0:
        tails()

    def weapon():
        if look['weapon'] and st.get('weapon', 1):
            WEAPONS[look['weapon']]['draw'](pn, *ends(J, look['weapon']), st.get('swing', {}))

    for n in 'lr':
        if not front[n]:
            arm(n)
    if not wfront:
        weapon()
        [hand(n) for n in 'lr' if not front[n]]
    leg(legs[0])
    leg(legs[1])
    headback = (J['head'] - J['neck']) @ v > 0.05
    neck_()
    if headback:
        head_person(
            pn,
            J,
            st.get('ex'),
            st.get('hair', [J['head'] + J['HR'][:, 2] * 0.16 + V(0, 0, 0.09 * i) for i in range(1, 6)]),
            look,
        )
    torso()
    if facing <= 0:
        tails()
    if not headback:
        head_person(
            pn,
            J,
            st.get('ex'),
            st.get('hair', [J['head'] + J['HR'][:, 2] * 0.16 + V(0, 0, 0.09 * i) for i in range(1, 6)]),
            look,
        )
    A = [n for n in 'lr' if front[n]]
    if wfront:
        for n in A:
            arm(n)
        weapon()
        [hand(n) for n in 'lr']
    else:
        for n in A:
            arm(n)
            hand(n)


# ---- người khổng lồ
CAPE = (70, 52, 92)
CAPE2 = (92, 70, 116)
UPSKIN = (104, 94, 120)
UPPANT = (40, 36, 58)
MASK = (238, 230, 208)
ROPE = (150, 44, 46)


def shag(pn, cen, ax, r0, r1, h, R, n, col, sc, seed, lagv, arc=None, openf=0.0, jag=0.16, squash=0.72):
    """Một tầng áo tơi lá: vòng trên r0, vòng dưới r1; vẽ rìa tua theo phía nhìn thấy."""
    th = (np.arange(n) + 0.5) * 2 * math.pi / n
    rr = np.random.default_rng(seed)
    f, l = R[:, 0], R[:, 1]

    def ring(t, r, z, lg=0):
        return cen + ax * z + (f * np.cos(t)[..., None] * squash + l * np.sin(t)[..., None]) * r + lagv * lg

    T = ring(th, r0, 0.0)
    L = 1 + jag * (rr.random(n) - 0.5) * 2
    B = ring(th, r1, -h * 0.80, 0.75)
    Ti = cen - ax * (h * L * 1.06)[:, None] + (f * np.cos(th)[:, None] * squash + l * np.sin(th)[:, None]) * r1 * 1.05 + lagv
    hw = math.pi / n
    Va = ring(th - hw, r1 * 0.99, -h * 0.80, 0.75)
    q0, _qb, qt, qv = pn.P(T), pn.P(B), pn.P(Ti), pn.P(Va)
    nrmv = f * np.cos(th)[:, None] + l * np.sin(th)[:, None] * 1.0
    vis = ((pn.cam.eye - B) * nrmv).sum(1) > -0.02
    return T, B, Ti, Va, q0, qt, qv, vis, th


def tier(pn, cen, ax, r0, r1, h, R, n, col, sc, seed, lagv, sq=0.72, open_=0.0, behind=False):
    T, B, Ti, Va, q0, qt, qv, vis, th = shag(pn, cen, ax, r0, r1, h, R, n, col, sc, seed, lagv, squash=sq)
    a = (th + math.pi) % (2 * math.pi) - math.pi
    keep = np.abs(a) > open_
    ks = [i for i in range(n) if (vis[i] if not behind else not vis[i]) and keep[i]]
    if len(ks) < 2:
        return
    # sắp theo thứ tự liên tục
    st_ = next((i for i in ks if (i - 1) % n not in ks), ks[0])
    runs = []
    cur = []
    for k in range(n):
        j = (st_ + k) % n
        if j in ks:
            cur.append(j)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for rn in runs:
        if len(rn) < 2:
            continue
        pts = []
        cor = []
        for j in rn:
            pts.append(qv[j])
            cor.append(len(pts) - 1)
            pts.append(qt[j])
            cor.append(len(pts) - 1)
        last = (rn[-1] + 1) % n
        pts.append(qv[last])
        cor.append(len(pts) - 1)
        m = len(pts)
        up = [q0[j] for j in rn][::-1]
        pts += up
        cor += [m, len(pts) - 1]
        pa = spline(pts, True, 0.42, cor)
        pn.shape(pa, col, sc, 0.10, 1.05, rim=0.030)
        lit, sh, _ = pn.tone(col)
        c = mix(sh, INK, 0.55)
        r = np.random.default_rng(seed + 9)
        for j in rn:
            k = 0.30 + 0.3 * r.random()
            a_ = q0[j] + (qt[j] - q0[j]) * k
            pn.stroke([a_, qv[j] * 0.35 + qt[j] * 0.65], pn.lw(sc) * 0.5, pn.lw(sc) * 1.0, c)
            k = 0.55 + 0.2 * r.random()
            a_ = q0[j] + (qv[j] - q0[j]) * k
            pn.stroke([a_, qv[j]], 0.4, pn.lw(sc) * 1.1, c)


def head_up(pn, J, st):
    s = 0.53
    H = headpts(J, s)
    R = J['HR']
    sc = pn.S(J['head'])
    view = nrm(pn.cam.eye - J['head'])
    fz = view @ R[:, 0]
    view @ R[:, 1]
    P = lambda *a: pn.P(H(*a))
    lw = pn.lw(sc)
    lag = st.get('lag', V(0, 0, 0))
    ax = nrm(R[:, 2])

    def hood(behind):
        tier(
            pn,
            H(-0.10, 0, 0.98),
            ax,
            0.02,
            0.300,
            0.62,
            R,
            15,
            CAPE2,
            sc,
            31,
            lag * 0.25,
            sq=0.95,
            behind=behind,
            open_=0.0 if not behind else 0.0,
        )

    def mask():
        cs = [(0.18, 0, 0.22, 0.40), (0.22, 0, -0.05, 0.38), (0.30, 0, -0.42, 0.20), (0.30, 0, -0.62, 0.09)]
        path = spline(
            hullc([(*P(f, l, u), r * s * sc * (1.0 if i < 2 else 1.0)) for i, (f, l, u, r) in enumerate(cs)], 16), True, 0.5
        )
        pn.shape(path, MASK, sc, 0.055, 1.15, rim=0.016)
        lit, sh, _ = pn.tone(MASK)
        F = lambda l, u: H(0.60 - 0.85 * abs(l) ** 2.0 - 0.12 * max(-u - 0.2, 0), l, u)
        T = lambda l, u: pn.P(F(l, u))
        crack = st.get('crack', 0)
        pn.cv.save()
        pn.cv.clipPath(path, True)
        # sáp chảy: vệt nhỏ giọt dọc mặt nạ
        for l, u0, u1, w in (
            (0.0, 0.55, 0.06, 0.045),
            (-0.27, 0.42, -0.30, 0.035),
            (0.30, 0.45, -0.12, 0.035),
            (0.13, -0.12, -0.40, 0.028),
            (-0.12, -0.18, -0.52, 0.028),
        ):
            if (R @ nrm(V(0.7, l * 1.6, 0))) @ view < 0.12:
                continue
            r = w * 0.95
            q = [
                T(l - w * 0.45, u0),
                T(l - w * 0.45, (u0 + u1) / 2),
                T(l - r, u1 + 0.02),
                T(l, u1 - r * 1.3),
                T(l + r, u1 + 0.02),
                T(l + w * 0.45, (u0 + u1) / 2),
                T(l + w * 0.45, u0),
            ]
            pn.stroke(q, lw * 0.4, lw * 0.4, mix(INK, MASK, 0.22), 1.2)
            pn.stroke([T(l - r * 0.3, u1 + 0.02), T(l - r * 0.3, u1 + r * 1.2)], 1.0, 0.5, (255, 252, 240))
        g = st.get('gaze', (0, 0))
        an = st.get('angry', 0.5)
        for sd in (1, -1):
            if (R @ nrm(V(0.75, sd * 0.5, 0))) @ view < 0.10:
                continue
            E = lambda l, u: T(sd * l, u + 0.04)
            sq = st.get('eyesq', 1.0)
            e = spline(
                [
                    E(0.06, -0.03 + 0.05 * (1 - an)),
                    E(0.16, 0.11 * sq - 0.03 * an),
                    E(0.31, 0.16 * sq + 0.06 * an),
                    E(0.37, 0.03),
                    E(0.26, -0.11 * sq),
                    E(0.12, -0.10 * sq),
                ],
                True,
                0.5,
                (0, 2),
            )
            pn.cv.drawPath(e, pn.paint((14, 9, 20)))
            c = E(0.215 + g[0] * sd * 0.05, 0.015 + g[1] * 0.04)
            r = max(0.030 * s * sc * st.get('eyer', 1.0), 0.9)
            pn.cv.drawCircle(
                *map(float, c), float(r * 1.7), pn.paint((90, 190, 205) if not st.get('eyec') else st['eyec'], 120)
            )
            pn.cv.drawCircle(*map(float, c), float(r), pn.paint((226, 255, 250)))
        if (R[:, 0] @ view) > 0.0:
            m = [T(-0.13, -0.335), T(-0.05, -0.30), T(0.05, -0.30), T(0.13, -0.335)]
            pn.stroke(m, lw * 1.0, lw * 1.0, mid=0.9)
        if crack > 0:
            q = [T(0.10, 0.62), T(0.02, 0.40), T(0.12, 0.24), T(0.01, 0.05), T(0.09, -0.12), T(-0.02, -0.34), T(0.05, -0.62)]
            k = max(2, int(math.ceil(len(q) * min(crack, 1))))
            pn.stroke(q[:k], lw * 2.4, lw * 1.2, (14, 9, 20))
            for a, b in (((0.12, 0.24), (0.27, 0.32)), ((0.01, 0.05), (-0.16, 0.02)), ((0.09, -0.12), (0.24, -0.20))):
                if crack > 0.6:
                    pn.stroke([T(*a), T(*b)], lw * 1.6, 0.4, (14, 9, 20))
        pn.cv.restore()

    if fz > -0.10:
        # lòng tối trong mũ
        tier(pn, H(-0.10, 0, 0.98), ax, 0.02, 0.300, 0.62, R, 15, mix(CAPE, INK, 0.5), sc, 31, lag * 0.25, sq=0.95, behind=True)
        c0 = [(*P(-0.05, 0, 0.15), 0.52 * s * sc), (*P(0.02, 0, -0.25), 0.40 * s * sc)]
        pn.shape(spline(hullc(c0, 14), True, 0.5), mix(CAPE, INK, 0.45), sc, 0.03, 1.0)
        mask()
        # viền mũ trước trán
        T, B, Ti, Va, q0, qt, qv, vis, th = shag(
            pn, H(-0.12, 0, 1.0), ax, 0.02, 0.285, 0.44, R, 15, CAPE2, sc, 33, lag * 0.2, squash=0.95
        )
        tier(pn, H(-0.16, 0, 1.02), ax, 0.02, 0.33, 0.36, R, 15, CAPE2, sc, 33, lag * 0.2, sq=0.95)
    else:
        tier(pn, H(-0.10, 0, 0.98), ax, 0.02, 0.32, 0.95, R, 15, CAPE2, sc, 31, lag * 0.25, sq=0.95)


def draw_giant(pn, J, st):
    """Người khổng lồ: áo tơi ba tầng, mặt nạ sáp, guốc hai răng, tay quấn xích."""
    cam = pn.cam
    v = cam.f
    CR = J['CR']
    J['hipR']
    zz = lambda p: (p - cam.eye) @ v
    facing = -(CR[:, 0] @ v)
    -(CR[:, 1] @ v)
    lag = st.get('lag', V(0, 0, 0))
    up = J['up']
    s = pn.S(J['chest'])

    def leg(n):
        a, k, f = J['hip' + n], J['kn' + n], J['an' + n]
        q = [pn.P(a), pn.P(k), pn.P(f)]
        sc = pn.S(k)
        fd, fu = J['fd' + n], J['fu' + n]
        sd = np.cross(fu, fd)
        # guốc gỗ hai răng
        c = lambda x, y, z: pn.P(f + fd * x + sd * y + fu * z)
        for x in (-0.06, 0.16):
            pn.shape(
                poly(hull([c(x + a_, b_, z_) for a_ in (-0.03, 0.03) for b_ in (-0.10, 0.10) for z_ in (-0.10, -0.02)])),
                (74, 50, 44),
                sc,
                0.02,
                0.9,
            )
        pn.shape(
            spline(
                hull(
                    [
                        c(a_, b_, z_)
                        for a_, b_ in ((-0.17, -0.09), (-0.17, 0.09), (0.30, -0.11), (0.30, 0.11), (0.34, 0))
                        for z_ in (-0.035, 0.01)
                    ]
                ),
                True,
                0.25,
            ),
            (112, 74, 58),
            sc,
            0.02,
            1.0,
        )
        foot(pn, f + fu * 0.075, fd, fu, 0.19, UPSKIN, shoe=True)
        l, r = limb_pts(q, np.array([0.20, 0.225, 0.19, 0.185, 0.10]) * sc, sharp=1.08)
        pn.shape(spline(np.concatenate([l, r[::-1]]), True, 0.5, (4, 5)), UPPANT, sc, 0.08, 1.1)
        D = un(q[2] - q[1])
        M = perp(D)
        for t in (0.72, 0.82, 0.92):
            p = q[1] + (q[2] - q[1]) * t
            w = 0.125 * sc
            pn.stroke(
                [p + M * w - D * w * 0.2, p - M * w + D * w * 0.2],
                pn.lw(sc) * 1.6,
                pn.lw(sc) * 1.4,
                ROPE if pn.mono is None else pn.mono,
                0,
            )

    def arm(n):
        a, e, h = J['sh' + n], J['el' + n], J['ha' + n]
        sc = (pn.S(a) + pn.S(e) + pn.S(h)) / 3
        q = [pn.P(a), pn.P(e), pn.P(h)]
        l, r = limb_pts(q, np.array([0.17, 0.165, 0.125, 0.175, 0.105]) * sc, sharp=1.1)
        pa = spline(np.concatenate([l, r[::-1]]), True, 0.5)
        pn.shape(pa, UPSKIN, sc, 0.085, 1.15, rim=0.026)
        D = un(q[1] - q[0])
        M = perp(D)
        c = mix(INK, UPSKIN, 0.25)
        p = q[0] + (q[1] - q[0]) * 0.55
        pn.stroke([p + M * 0.09 * sc, p + M * 0.03 * sc + D * 0.12 * sc], pn.lw(sc) * 1.1, 0.4, c)
        # băng tay quấn xích
        D = un(q[2] - q[1])
        M = perp(D)
        a1 = q[1] + (q[2] - q[1]) * 0.45
        b1 = q[1] + (q[2] - q[1]) * 0.95
        pn.shape(
            spline([a1 + M * 0.185 * sc, b1 + M * 0.135 * sc, b1 - M * 0.135 * sc, a1 - M * 0.185 * sc], True, 0.35),
            (66, 52, 60),
            sc,
            0.06,
            1.0,
        )
        for t in (0.54, 0.66, 0.78, 0.88):
            p = q[1] + (q[2] - q[1]) * t
            w = (0.185 - 0.05 * (t - 0.45) * 2) * sc
            pn.stroke([p + M * w - D * w * 0.18, p - M * w + D * w * 0.18], pn.lw(sc) * 2.0, pn.lw(sc) * 2.0, INK, 0)
            pn.stroke(
                [p + M * w * 0.9 - D * w * 0.18, p - M * w * 0.9 + D * w * 0.18],
                pn.lw(sc) * 1.0,
                pn.lw(sc) * 1.0,
                pn.tone((128, 122, 146))[0],
                0,
            )

    def hand(n):
        h = J['ha' + n]
        fo = nrm(h - J['el' + n])
        on = st.get('hand_' + n, 'fist')
        if on == 'fist':
            fist(
                pn, h + fo * 0.05, J['wd'] if n == 'r' else nrm(np.cross(fo, V(0.2, 0.1, 1)) + V(0, 0, 0.3)), fo, 0.165, UPSKIN
            )
        else:
            palm(pn, h + fo * 0.05, fo, st.get('spread', 1.15), 0.165, UPSKIN, 0.25 if on == 'open' else 0.8, up=V(0, 0, 1))

    zt = zz(J['chest'])
    front = {n: zz(J['ha' + n]) < zt + 0.05 for n in 'lr'}
    legs = sorted('lr', key=lambda n: -zz(J['kn' + n] * 0.5 + J['an' + n] * 0.5))
    neck = J['neck']
    neck + up * 0.03
    # tầng áo phía sau (thấy qua khe trước)
    if facing > -0.3:
        tier(pn, neck - up * 0.10, up, 0.36, 0.78, 1.32, CR, 21, mix(CAPE, INK, 0.55), s, 11, lag, sq=0.70, behind=True)
    for n in 'lr':
        if not front[n]:
            arm(n)
            hand(n)
    leg(legs[0])
    leg(legs[1])
    L, Rr = body_prof(
        pn,
        J,
        [
            (neck, 0.34, 0.26),
            (J['chest'], 0.40, 0.33),
            ((J['chest'] + J['waist']) / 2, 0.40, 0.36),
            (J['waist'], 0.39, 0.37),
            (J['pel'] - up * 0.10, 0.36, 0.33),
        ],
    )
    body = spline(L + Rr[::-1], True, 0.5)
    pn.shape(body, mix(UPPANT, CAPE, 0.4), s, 0.13, 1.15)
    if facing > 0.0:  # dây thừng chéo ngực
        f = lambda a, b, u: pn.P(J['waist'] + (neck - J['waist']) * u + CR @ V(b, a, 0))
        for w, c in ((3.4, INK), (1.9, pn.tone(ROPE)[0])):
            pn.stroke([f(0.30, 0.22, 0.95), f(0.05, 0.36, 0.5), f(-0.30, 0.28, 0.02)], pn.lw(s) * w, pn.lw(s) * w, c, 0)
        for w, c in ((4.6, INK), (2.9, pn.tone(ROPE)[0])):
            pn.stroke(
                [f(0.40, 0.05, 0.0), f(0.15, 0.36, -0.06), f(-0.15, 0.36, -0.06), f(-0.40, 0.05, 0.0)],
                pn.lw(s) * w,
                pn.lw(s) * w,
                c,
                0,
            )
    tier(pn, neck - up * 0.12, up, 0.37, 0.80, 1.34, CR, 21, CAPE, s, 12, lag, sq=0.72, open_=0.62 if facing > -0.3 else 0)
    tier(pn, neck - up * 0.04, up, 0.32, 0.76, 0.92, CR, 19, mix(CAPE, CAPE2, 0.5), s, 13, lag * 0.75, sq=0.76, open_=0.42)
    hb = (J['head'] - neck) @ v > 0.12
    if hb:
        head_up(pn, J, st)
    A = [n for n in 'lr' if front[n]]
    if facing > 0:
        for n in A:
            arm(n)
    tier(pn, neck + up * 0.05, up, 0.20, 0.66, 0.50, CR, 17, CAPE2, s, 14, lag * 0.45, sq=0.80)
    if facing <= 0:
        for n in A:
            arm(n)
    if not hb:
        head_up(pn, J, st)
    for n in A:
        hand(n)


def draw(pn, J, st):
    with wearing(st['look']):
        (draw_person if st['look']['kind'] == 'person' else draw_giant)(pn, J, st)
