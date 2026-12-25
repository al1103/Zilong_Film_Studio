"""Bút vẽ: mỗi khung vẽ lại nhân vật bằng nét mực dày mỏng và mảng màu phẳng, theo khớp xương chiếu qua máy quay."""

import skia, numpy as np, math
from bones import nrm

INK = (18, 13, 26)


def C(c, a=255):
    return skia.Color(int(max(0, min(255, c[0]))), int(max(0, min(255, c[1]))), int(max(0, min(255, c[2]))), int(a))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def spline(P, closed=True, ten=0.5, corners=()):
    P = np.asarray(P, float)
    n = len(P)
    p = skia.Path()
    p.moveTo(*P[0])
    rng = n if closed else n - 1
    cs = set(corners)
    for i in range(rng):
        a, b = P[i], P[(i + 1) % n]
        q0 = P[(i - 1) % n] if closed or i > 0 else a
        q3 = P[(i + 2) % n] if closed or i + 2 < n else b
        t1 = (b - q0) * ten / 3 * 1.0
        t2 = (q3 - a) * ten / 3 * 1.0
        if i in cs:
            t1 = (b - a) * 0.12
        if (i + 1) % n in cs:
            t2 = (b - a) * 0.12
        p.cubicTo(*(a + t1 * 1.0), *(b - t2 * 1.0), *b)
    if closed:
        p.close()
    return p


def poly(P, closed=True):
    p = skia.Path()
    p.moveTo(*map(float, P[0]))
    [p.lineTo(*map(float, q)) for q in P[1:]]
    if closed:
        p.close()
    return p


def hull(P):
    P = sorted(map(tuple, np.round(np.asarray(P, float), 2)))
    P = [p for i, p in enumerate(P) if i == 0 or p != P[i - 1]]
    if len(P) < 3:
        return np.array(P)

    def half(Q):
        o = []
        for p in Q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 0:
                o.pop()
            o.append(p)
        return o

    a, b = half(P), half(P[::-1])
    return np.array(a[:-1] + b[:-1])


def hullc(cs, n=14):  # bao lồi các vòng tròn (x, y, r)
    a = np.arange(n) * 2 * math.pi / n
    o = np.stack([np.cos(a), np.sin(a)], -1)
    return hull(np.concatenate([np.array([x, y]) + o * r for x, y, r in cs]))


def perp(d):
    return np.array([-d[1], d[0]])


def un(d):
    return d / max(np.hypot(*d), 1e-6)


def limb_pts(p, w, out=0.0, sharp=1.12):
    """p: 3 điểm (gốc, khớp, ngọn); w: bán kính [gốc, bắp trên, khớp, bắp dưới, ngọn]. Trả về hai bên."""
    a, k, b = [np.asarray(q, float) for q in p]
    d1, d2 = un(k - a), un(b - k)
    n1, n2 = perp(d1), perp(d2)
    nb = un(n1 + n2 + 1e-3 * n1)
    cr = d1[0] * d2[1] - d1[1] * d2[0]
    g = min(1 / max(nb @ n1, 0.45), 1.7)
    L = [
        a + n1 * w[0],
        a + (k - a) * 0.45 + n1 * w[1] * (1.12 if cr < 0 else 0.95),
        k + nb * w[2] * (g * sharp if cr < 0 else 0.92 * g),
        k + (b - k) * 0.38 + n2 * w[3] * (1.15 if cr < 0 else 0.92),
        b + n2 * w[4],
    ]
    R = [
        a - n1 * w[0],
        a + (k - a) * 0.45 - n1 * w[1] * (1.12 if cr > 0 else 0.95),
        k - nb * w[2] * (g * sharp if cr > 0 else 0.92 * g),
        k + (b - k) * 0.38 - n2 * w[3] * (1.15 if cr > 0 else 0.92),
        b - n2 * w[4],
    ]
    return np.array(L), np.array(R)


class Pen:
    def __init__(s, cv, cam, light, seed=0, ink=1.0, mono=None):
        s.cv = cv
        s.cam = cam
        s.L = light
        s.r = np.random.default_rng(seed)
        s.ink = ink
        s.mono = mono[0] if mono else None
        s.bg = mono[1] if mono else None
        d = light['dir']
        v = np.array([d @ cam.r, -(d @ cam.u)])
        s.ld = un(v) if np.hypot(*v) > 0.05 else np.array([0.4, -0.9])
        s.back = float(d @ cam.f)  # >0: nguồn sáng ở sau lưng nhân vật
        rd = light.get('rdir')
        s.rd = None if rd is None else un(np.array([rd @ cam.r, -(rd @ cam.u)]))

    def P(s, p):
        q, z = s.cam.proj(p)
        return q

    def S(s, p):
        return s.cam.scale(p)

    def lw(s, sc):
        return float(np.clip(0.0105 * sc * s.ink, 1.1, 9))

    def paint(s, c, a=255):
        if s.mono is not None:
            c = s.mono if (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) < 150 else s.bg
        return skia.Paint(Color=C(c, a), AntiAlias=True)

    def tone(s, c):
        L = s.L
        if s.mono is not None:
            m = s.mono if (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) < 185 else s.bg
            return m, m, m
        c = np.array(c, float) / 255
        lit = c * np.array(L['key'])
        sh = (
            c * np.array(L['shade']) * (np.array([1.12, 0.98, 0.92]) if c[0] > 0.8 and c[2] < 0.62 else 1.0)
            + np.array(L.get('fill', (0, 0, 0))) * 0.5
        )
        k = 0.60 if (c[0] > 0.8 and 0.55 < c[1] < 0.75 and c[2] < 0.62 and c[2] > 0.4) else 0.12
        sh = sh + (lit - sh) * k
        lit = np.clip(lit, 0, 1.05)
        return (
            tuple(np.clip(lit, 0, 1) * 255),
            tuple(np.clip(sh, 0, 1) * 255),
            tuple(np.clip(c * 0.45 * np.array(L['rim']) + np.array(L['rim']) * 0.62, 0, 1) * 255),
        )

    def shape(s, path, col, sc, shade=0.05, line=1.0, rim=None, flat=False, ink=INK):
        """Nét mực dày ở bên khuất sáng, rồi mảng tối, mảng sáng, viền sáng ngược."""
        cv = s.cv
        w = s.lw(sc) * line
        lit, sh, rm = s.tone(col)
        if line > 0:
            pi = skia.Paint(
                Color=C(s.bg if s.mono is not None else ink),
                AntiAlias=True,
                Style=skia.Paint.kStrokeAndFill_Style,
                StrokeWidth=w * 1.7,
                StrokeJoin=skia.Paint.kMiter_Join,
                StrokeMiter=3,
            )
            cv.drawPath(path, pi)
            o = -s.ld * w * 0.75
            cv.save()
            cv.translate(*map(float, o))
            cv.drawPath(path, pi)
            cv.restore()
        cv.save()
        cv.clipPath(path, True)
        if flat:
            cv.drawPaint(s.paint(lit))
        else:
            cv.drawPaint(s.paint(sh))
            d = s.ld * shade * sc
            if s.back < 0.55:
                cv.save()
                cv.translate(*map(float, d))
                cv.drawPath(path, s.paint(lit))
                cv.restore()
            else:
                cv.save()
                cv.translate(*map(float, d * 3.2))
                cv.drawPath(path, s.paint(mix(sh, lit, 0.5)))
                cv.restore()
        r = s.L.get('rimw', 0.018) if rim is None else rim
        if r > 0 and s.rd is not None:
            q = skia.Path(path)
            q.offset(*map(float, -s.rd * min(max(r * sc, 1.2), 8.0)))
            cv.clipPath(q, skia.ClipOp.kDifference, True)
            cv.drawPaint(s.paint(rm))
        cv.restore()

    def inside(s, path, sub, c, a=255):
        s.cv.save()
        s.cv.clipPath(path, True)
        s.cv.drawPath(sub, s.paint(c, a))
        s.cv.restore()

    def stroke(s, P, w0, w1=0.0, c=INK, mid=1.0, a=255):
        """Nét thon hai đầu: w0 ở đầu, w1 ở cuối (px)."""
        P = np.asarray(P, float)
        if len(P) == 2:
            P = np.array([P[0], (P[0] + P[1]) / 2, P[1]])
        t = np.linspace(0, 1, len(P))
        T = np.gradient(P, axis=0)
        N = np.stack([-T[:, 1], T[:, 0]], -1)
        N /= np.maximum(np.hypot(*N.T), 1e-6)[:, None]
        w = (w0 + (w1 - w0) * t + mid * np.sin(math.pi * t) * max(w0, w1) * 0.35) * 0.5
        w = np.maximum(w, 0.25)
        s.cv.drawPath(
            spline(
                np.concatenate([P + N * w[:, None], (P - N * w[:, None])[::-1]]),
                True,
                0.5,
                (0, len(P) - 1, len(P), 2 * len(P) - 1),
            ),
            s.paint(c, a),
        )


# ---- chụp đèn và dây xích


IRON = (92, 88, 112)


def cone(pn, apex, ax, size=1.0, op=None):
    """Chụp dập đèn: apex là đỉnh, ax là hướng từ đỉnh tới miệng."""
    H = 1.02 * size
    0.50 * size
    u = nrm(np.cross(ax, [0.13, 0.2, 1.0]))
    v = np.cross(ax, u)
    th = np.arange(28) * 2 * math.pi / 28

    def ringp(t, r):
        return pn.P(apex + ax * H * t + (u * np.cos(th)[:, None] + v * np.sin(th)[:, None]) * r * size)

    c = apex + ax * H
    sc = pn.S(apex + ax * H * 0.6)
    see = (pn.cam.eye - c) @ ax > 0
    prof = [(0.0, 0.07), (0.10, 0.11), (0.30, 0.20), (0.55, 0.30), (0.80, 0.385), (0.93, 0.46), (1.0, 0.52)]
    body = spline(hull(np.concatenate([ringp(t, r) for t, r in prof])), True, 0.45)

    def ring_():
        q = pn.P(apex - ax * 0.05 * size)
        r = 0.06 * size * sc
        pn.cv.drawCircle(
            *map(float, q),
            float(r),
            skia.Paint(
                Color=C(INK if pn.mono is None else pn.mono),
                AntiAlias=True,
                Style=skia.Paint.kStroke_Style,
                StrokeWidth=r * 1.05,
            ),
        )
        pn.cv.drawCircle(
            *map(float, q),
            float(r),
            skia.Paint(Color=C(pn.tone(IRON)[0]), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=r * 0.55),
        )

    if see:
        ring_()
    pn.shape(body, IRON, sc, 0.13, 1.15, rim=0.028)
    lit, sh, rm = pn.tone(IRON)
    for t, r in ((0.30, 0.20), (0.80, 0.388)):
        q = ringp(t, r)
        P3 = apex + ax * H * t + (u * np.cos(th)[:, None] + v * np.sin(th)[:, None]) * r * size
        vis = ((pn.cam.eye - P3) * (P3 - (apex + ax * H * t))).sum(1) > 0
        k = np.where(vis)[0]
        if 0 < len(k) < 28:
            j = np.where(~np.roll(vis, 1) & vis)[0]
            j = int(j[0]) if len(j) else 0
            o = [(j + i) % 28 for i in range(len(k))]
            pn.stroke(q[o], pn.lw(sc) * 0.7, pn.lw(sc) * 0.7, mix(INK, sh, 0.15), 0.6)
            pn.stroke(q[o] + pn.ld * 2.5, 1.6, 1.6, mix(lit, (255, 255, 255), 0.15), 0.6, 200)
    # hoa văn: các ô tam giác chạm nổi quanh thân
    for i in range(0, 28, 4):
        f = lambda t, r, a: apex + ax * H * t + (u * math.cos(a) + v * math.sin(a)) * r * size
        a = th[i]
        m = f(0.55, 0.30, a)
        if (pn.cam.eye - m) @ (m - (apex + ax * H * 0.55)) > 0.02:
            pn.cv.drawPath(
                poly(
                    pn.P(np.array([f(0.38, 0.235, a), f(0.70, 0.352, a - 0.20), f(0.62, 0.325, a), f(0.70, 0.352, a + 0.20)]))
                ),
                pn.paint(mix(sh, INK, 0.55)),
            )
    if see:
        rim = ringp(1.0, 0.52)
        inn = ringp(1.0, 0.455)
        pn.shape(spline(rim, True, 0.5), mix(IRON, (150, 150, 170), 0.4), sc, 0.02, 0.9)
        pn.cv.drawPath(spline(inn, True, 0.5), pn.paint((10, 7, 16)))
        if op:
            op(pn, inn)
    if not see:
        ring_()


def chain(pn, P3, lk=0.115):
    P3 = np.asarray(P3, float)
    seg = np.linalg.norm(np.diff(P3, axis=0), axis=1)
    s_ = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(s_[-1] / lk), 1)
    t = np.linspace(0, s_[-1], n + 1)
    Q = np.stack([np.interp(t, s_, P3[:, i]) for i in range(3)], -1)
    q, z = pn.cam.proj(Q)
    lit, sh, rm = pn.tone((128, 122, 146))
    ink = C(INK if pn.mono is None else pn.mono)
    for ps in (0, 1):
        for i in range(n):
            if z[i] < 0.1 or z[i + 1] < 0.1:
                continue
            a, b = q[i], q[i + 1]
            d = b - a
            L = np.hypot(*d)
            sc = pn.cam.F / ((z[i] + z[i + 1]) / 2)
            wd = (0.036 if i % 2 else 0.014) * sc
            if max(abs(a)) > 6000:
                continue
            m = (a + b) / 2
            ang = math.degrees(math.atan2(d[1], d[0]))
            pn.cv.save()
            pn.cv.translate(*map(float, m))
            pn.cv.rotate(ang)
            rc = skia.Rect.MakeLTRB(-L * 0.62, -wd, L * 0.62, wd)
            lw = max(0.024 * sc, 1.6)
            if ps == 0:
                pn.cv.drawRoundRect(
                    rc,
                    wd,
                    wd,
                    skia.Paint(
                        Color=ink,
                        AntiAlias=True,
                        Style=skia.Paint.kStroke_Style if i % 2 else skia.Paint.kStrokeAndFill_Style,
                        StrokeWidth=lw + pn.lw(sc) * 1.5,
                    ),
                )
            else:
                pn.cv.drawRoundRect(
                    rc,
                    wd,
                    wd,
                    skia.Paint(
                        Color=C(lit if i % 2 else sh),
                        AntiAlias=True,
                        Style=skia.Paint.kStroke_Style if i % 2 else skia.Paint.kStrokeAndFill_Style,
                        StrokeWidth=lw,
                    ),
                )
            pn.cv.restore()


# ------------------------------------------------ bàn tay
def fist(pn, h, shaft, fore, size, col):
    """Nắm quanh cán: 4 đốt ngón dọc theo cán."""
    sc = pn.S(h)
    p = pn.P(h)
    s2 = pn.P(h + shaft * 0.1) - pn.P(h - shaft * 0.1)
    D = un(s2) if np.hypot(*s2) > 0.02 * sc else un(perp(pn.P(h + fore * 0.1) - p))
    N = perp(D)
    f = pn.P(h + fore * 0.1) - p
    if f @ N < 0:
        N = -N
    r = size * sc
    pal = spline(
        [
            p - N * r * 0.75 - D * r * 0.8,
            p - N * r * 0.85 + D * r * 0.7,
            p + N * r * 0.35 + D * r * 1.0,
            p + N * r * 0.62,
            p + N * r * 0.35 - D * r * 1.0,
        ],
        True,
        0.6,
    )
    pn.shape(pal, col, sc, size * 0.35, 0.9)
    for i in range(4):
        c = p + D * r * (-0.78 + 0.52 * i) + N * r * 0.30
        a = r * 0.60
        b = r * 0.33
        e = spline(
            [
                c - N * a * 0.9 - D * b * 0.8,
                c + N * a * 0.75 - D * b * 0.95,
                c + N * a * 0.95,
                c + N * a * 0.75 + D * b * 0.95,
                c - N * a * 0.9 + D * b * 0.8,
            ],
            True,
            0.55,
        )
        pn.shape(e, col, sc, size * 0.16, 0.62)


def palm(pn, h, fore, spread, size, col, curl=0.0, up=None):
    sc = pn.S(h)
    p = pn.P(h)
    f = pn.P(h + fore * 0.1) - p
    D = un(f) if np.hypot(*f) > 0.01 * sc else np.array([0, -1.0])
    N = perp(D)
    r = size * sc
    if up is not None and (pn.P(h + up * 0.1) - p) @ N < 0:
        N = -N
    for i in range(4):
        a = (-0.42 + 0.28 * i) * spread
        d = D * math.cos(a) + N * math.sin(a)
        b = p + D * r * 0.55 + N * r * (-0.62 + 0.42 * i)
        L = r * (1.35 if i in (1, 2) else 1.1)
        m = b + d * L * 0.5
        t = m + un(d - N * curl) * L * 0.5
        l, rr = limb_pts((b, m, t), (r * 0.27, r * 0.26, r * 0.24, r * 0.21, r * 0.13))
        pn.shape(spline(np.concatenate([l, [t + d * r * 0.12], rr[::-1]]), True, 0.5), col, sc, size * 0.2, 0.8)
    b = p + N * r * 0.55 - D * r * 0.1
    m = b + un(N + D * 0.5) * r * 0.6
    t = m + un(N * 0.5 + D) * r * 0.5
    l, rr = limb_pts((b, m, t), (r * 0.34, r * 0.32, r * 0.27, r * 0.24, r * 0.15))
    pn.shape(spline(np.concatenate([l, [t + un(t - m) * r * 0.12], rr[::-1]]), True, 0.5), col, sc, size * 0.2, 0.8)
    pn.shape(
        spline(
            [
                p - D * r * 0.5 + N * r * 0.55,
                p + D * r * 0.6 + N * r * 0.75,
                p + D * r * 0.85,
                p + D * r * 0.6 - N * r * 0.75,
                p - D * r * 0.5 - N * r * 0.5,
            ],
            True,
            0.55,
        ),
        col,
        sc,
        size * 0.35,
        0.7,
    )


def foot(pn, an, fd, fu, size, col, wrap=None, shoe=False):
    sd = np.cross(fu, fd)
    s_ = size
    pts = [
        (an + fu * s_ * 0.10, s_ * 0.26),
        (an - fu * s_ * 0.32 - fd * s_ * 0.22, s_ * 0.26),
        (an - fu * s_ * 0.40 + fd * s_ * 0.62 + sd * s_ * 0.10, s_ * 0.22),
        (an - fu * s_ * 0.40 + fd * s_ * 0.62 - sd * s_ * 0.14, s_ * 0.20),
        (an - fu * s_ * 0.45 + fd * s_ * 1.08 + sd * s_ * 0.04, s_ * 0.15),
    ]
    sc = pn.S(an)
    cs = [(*pn.P(p), r * pn.S(p)) for p, r in pts]
    path = spline(hullc(cs, 10), True, 0.45)
    pn.shape(path, col, sc, s_ * 0.16, 0.95)
    if not shoe:
        for k in (-0.10, 0.02, 0.12):
            a = pn.P(an - fu * s_ * 0.34 + fd * s_ * 1.10 + sd * s_ * k)
            b = pn.P(an - fu * s_ * 0.28 + fd * s_ * 0.92 + sd * s_ * k)
            if (pn.cam.eye - an) @ fu > 0 or (pn.cam.eye - an) @ fd > 0:
                pn.stroke([a, b], pn.lw(sc) * 0.6, 0.3)
