"""Hiệu ứng vẽ tay, neo vào điểm 3D: nước, bụi, lửa, tia sáng, vệt vung, mảnh vỡ, lá rơi. `age` là tuổi tính bằng khung."""

import skia, numpy as np, math
from bones import V, nrm
from pen import *

WAT = (196, 236, 236)
WATD = (74, 140, 160)
WATI = (16, 40, 58)


def _drop(pn, a, b, w, c, ink=None, k=1.0):
    d = b - a
    n = perp(un(d))
    q = spline(
        [
            a,
            a + d * 0.55 + n * w * 0.8,
            b - un(d) * w * 0.2 + n * w,
            b + un(d) * w * 0.9,
            b - un(d) * w * 0.2 - n * w,
            a + d * 0.55 - n * w * 0.8,
        ],
        True,
        0.5,
        (0,),
    )
    if ink:
        pn.cv.drawPath(
            q,
            skia.Paint(Color=C(ink), AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=max(1.4, w * 0.32 * k)),
        )
    pn.cv.drawPath(q, pn.paint(c))


def watc(pn):
    L = pn.L
    w = np.array(L['key']) * 0.45 + 0.42
    return tuple(np.array(WAT) * np.minimum(w, 1.05)), tuple(np.array(WATD) * np.minimum(w, 1.0))


def splash(pn, p, age, size=1.0, d=None, seed=0, n=9, life=15):
    """Nước toé: vương miện nước liền mảng lúc đầu, rồi rách thành giọt."""
    if age < 0 or age > life:
        return
    u = (age + 0.6) / life
    r = np.random.default_rng(seed)
    c1, c2 = watc(pn)
    sc = pn.S(p)
    g = np.zeros(3) if d is None else np.asarray(d, float)
    P = pn.P
    if u < 0.62:
        rise = math.sin(min(u / 0.42, 1.35) * math.pi / 2)
        for lay in ((math.pi / 2, 1), (-math.pi / 2, 0)):  # vách sau trước
            vw = math.atan2(pn.cam.eye[1] - p[1], pn.cam.eye[0] - p[0])
            a0 = vw + (math.pi if lay[1] else 0)
            m = max(n - 3, 4)
            R0 = size * (0.20 + 0.62 * u)
            pts = []
            cor = []
            mid = []
            lo = [
                p + V(math.cos(a0 + x), math.sin(a0 + x), 0) * R0 * 0.92 + g * u * 0.3 * size
                for x in np.linspace(-1.62, 1.62, m * 2 + 1)
            ]
            for i, x in enumerate(np.linspace(-1.62, 1.62, m * 2 + 1)):
                tall = i % 2
                h = size * rise * ((0.62 + 0.65 * r.random()) if tall else 0.22 + 0.12 * r.random()) * (1 - 0.25 * abs(x) / 1.6)
                q = lo[i] + V(math.cos(a0 + x), math.sin(a0 + x), 0) * h * (0.38 + 0.5 * u) + V(0, 0, h) + g * h * 0.8
                pts.append(P(q))
                mid.append(P(lo[i] + (q - lo[i]) * (0.45 + 0.2 * r.random())))
                if tall:
                    cor.append(i)
            L0 = [P(q) for q in lo]
            pa = spline(pts + L0[::-1], True, 0.62)
            pn.cv.drawPath(
                pa,
                skia.Paint(
                    Color=C(WATI if pn.mono is None else pn.bg),
                    AntiAlias=True,
                    Style=skia.Paint.kStrokeAndFill_Style,
                    StrokeWidth=max(pn.lw(sc) * 1.5, 2),
                ),
            )
            pn.cv.drawPath(pa, pn.paint(c2 if not lay[1] else mix(c2, WATI, 0.45)))
            if not lay[1]:
                for i in cor:
                    a, b = mid[i], pts[i]
                    w = np.hypot(*(np.array(pts[i - 1]) - pts[i + 1])) * 0.16
                    pn.inside(
                        pa,
                        spline(
                            [a, (a + b) / 2 + perp(un(b - a)) * w, b, (a + b) / 2 - perp(un(b - a)) * w * 0.8],
                            True,
                            0.5,
                            (0, 2),
                        ),
                        c1,
                    )
    for i in range(n + 3):
        a = r.random() * 6.283
        out = V(math.cos(a), math.sin(a), 0)
        vz = size * (2.3 + 1.9 * r.random())
        vo = size * (0.5 + 1.0 * r.random())
        t = u * 1.05
        q = p + (out * vo + g * 1.6 * size) * t + V(0, 0, vz * t - 3.2 * size**0.5 * t * t)
        k = size * (0.030 + 0.035 * r.random()) * (1.15 - u * 0.8) * sc
        if q[2] < 0.02 or u < 0.12:
            continue
        vel = out * vo + g * 1.6 * size + V(0, 0, vz - 6.4 * size**0.5 * t)
        b = P(q)
        a_ = P(q - vel * 0.055)
        _drop(pn, a_, b, k, c1, WATI if pn.mono is None else None)


def sheet_water(pn, pts, h, age, life=16, seed=0, d=V(0, 0, 0)):
    """Bức tường nước quét: pts là đường chân 3D."""
    if age < 0 or age > life:
        return
    u = age / life
    r = np.random.default_rng(seed)
    c1, c2 = watc(pn)
    pts = np.asarray(pts, float)
    n = len(pts)
    m = n * 2
    t = np.linspace(0, n - 1, m)
    B = np.stack([np.interp(t, np.arange(n), pts[:, i]) for i in range(3)], -1) + d * u * 1.1
    env = np.sin(np.linspace(0.12, math.pi - 0.05, m)) ** 0.7
    H = h * env * (math.sin(math.pi * min(u * 1.15 + 0.12, 1)) ** 0.8)
    J = 0.62 + 0.38 * r.random(m)
    J[::2] *= 0.70
    T = B + np.stack([0 * t, 0 * t, H * J], -1) + d * (H * J)[:, None] * 0.35
    lo = pn.P(B + V(0, 0, 0.01))
    hi = pn.P(T)
    sc = pn.S(B[m // 2])
    split = u > 0.5
    if not split:
        q = list(hi) + list(lo[::-1])
        pa = spline(q, True, 0.5, range(1, m, 2))
        pn.cv.drawPath(
            pa, skia.Paint(Color=C(WATI), AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=pn.lw(sc) * 1.8)
        )
        pn.cv.drawPath(pa, pn.paint(c2, 240))
        hi2 = lo + (hi - lo) * np.linspace(0.70, 0.80, m)[:, None] * (0.8 + 0.35 * r.random(m))[:, None]
        pn.inside(pa, spline(list(hi2) + list(hi[::-1]), True, 0.5), c1)
        for i in range(1, m - 1, 2):
            pn.inside(pa, _line(lo[i] + (hi[i] - lo[i]) * 0.1, hi[i], sc * 0.018), c1)
    for i in range(m):
        k = 1.05 + u * 0.8 + 0.3 * r.random()
        q = pn.P(B[i] + V(0, 0, max(H[i], h * env[i] * 0.5) * J[i] * k) + d * u * (0.5 + r.random()))
        w = (0.018 + 0.03 * r.random()) * sc * (1.2 - u * 0.6)
        _drop(pn, q + np.array([0, w * (2.0 + 3 * r.random())]), q, w, c1, WATI)


def _line(a, b, w):
    n = perp(un(b - a)) * w
    return poly([a + n * 0.3, b + n, b - n, a - n * 0.3])


def star(pn, p, age, size=1.0, seed=0, c=((255, 250, 226), (255, 196, 84)), life=6, n=11):
    if age < 0 or age >= life:
        return
    u = age / life
    q = pn.P(p)
    sc = pn.S(p) * size
    r = np.random.default_rng(seed + int(age // 2))
    a0 = r.random() * 6
    if u < 0.67:
        for k, (cc, s0, o) in enumerate(((INK, 1.12, 0), (c[1], 1.0, 0), (c[0], 0.64, 0.12))):
            pts = []
            r2 = np.random.default_rng(seed + int(age // 2) + 5)
            for i in range(n * 2):
                a = a0 + i * math.pi / n + 0.10 * r2.normal()
                R = (
                    (1.0 if i % 2 == 0 else 0.36 + 0.25 * u)
                    * s0
                    * (0.62 + 0.5 * r2.random() if i % 2 == 0 else 1)
                    * sc
                    * (0.75 + 0.5 * u)
                )
                pts.append(q + R * np.array([math.cos(a), math.sin(a)]))
            pn.cv.drawPath(poly(pts), pn.paint(cc))
    for i in range(9):
        a = r.random() * 6.28
        d = np.array([math.cos(a), math.sin(a)])
        R0 = (0.75 + 1.3 * u + 0.3 * r.random()) * sc
        L = (0.7 * (1 - u) + 0.15) * sc * (0.5 + r.random())
        pn.stroke([q + d * R0, q + d * (R0 + L)], sc * 0.045, 0.3, c[0] if i % 2 else c[1])


def puff(pn, p, age, size=1.0, seed=0, life=18, col=(168, 190, 192), d=V(0, 0, 0), n=6, rise=0.4):
    if age < 0 or age >= life:
        return
    u = age / life
    r = np.random.default_rng(seed)
    it = []
    for i in range(n):
        a = r.random() * 6.28
        o = V(math.cos(a), math.sin(a), 0.35 * r.random())
        q = p + o * size * (0.18 + 0.62 * u**0.6) * (0.6 + 0.6 * r.random()) + d * u + V(0, 0, rise * u * size)
        R = size * (0.26 + 0.16 * r.random()) * (min(u * 5, 1)) * (1 - max(u - 0.35, 0) / 0.65 * 0.98)
        it.append((q, R))
    lit, sh, _ = pn.tone(col)
    cs = [(*pn.P(q), max(R * pn.S(q), 0.1)) for q, R in it]
    for x, y, R in cs:
        pn.cv.drawCircle(float(x), float(y), float(R + pn.lw(pn.S(p)) * 0.9), pn.paint(INK))
    for x, y, R in cs:
        pn.cv.drawCircle(float(x), float(y), float(R), pn.paint(sh))
    for x, y, R in cs:
        pn.cv.drawCircle(float(x + pn.ld[0] * R * 0.22), float(y + pn.ld[1] * R * 0.22), float(R * 0.76), pn.paint(lit))


FIRE = ((214, 58, 22), (255, 142, 28), (255, 220, 96), (255, 250, 214))


def flame(pn, p, size, t, wind=V(0, 0, 0), seed=0, layers=4, up=V(0, 0, 1), n=5, w=0.5, only=None):
    """Lưỡi lửa vẽ theo nhịp 2, wind kéo ngọn."""
    k = int(t // 2)
    sc = pn.S(p)
    for L in range(layers) if only is None else [only]:
        f = 1 - 0.24 * L
        r = np.random.default_rng(seed * 31 + k * 7 + L)
        wv = lambda i: 0.5 + 0.5 * math.sin(k * 1.7 + i * 2.1 + seed)
        base = pn.P(p)
        U = pn.P(p + up * 0.5) - base
        U = U / 0.5
        X = np.array([1.0, 0]) * sc if np.hypot(*U) < 0.1 * sc else perp(un(U)) * sc
        W = pn.P(p + wind) - base
        pts = []
        cor = []
        m = n
        for i in range(m * 2 + 1):
            x = i / (m * 2) * 2 - 1
            tall = i % 2 == 1
            env = math.sqrt(max(1 - x * x * 0.85, 0))
            h = size * f * (env * (0.55 + 0.75 * wv(i) * env) if tall else env * (0.22 + 0.16 * r.random()))
            if i in (0, m * 2):
                h = 0
            q = base + X * x * size * w * f * (1.0 - 0.35 * (h / size if tall else 0)) + U * h + W * (h / size) ** 1.5 * 1.2
            pts.append(q)
            if tall:
                cor.append(i)
        pts.append(base - U * size * 0.16 * f)
        pn.cv.drawPath(spline(pts, True, 0.55, cor), pn.paint(FIRE[L]))


def embers(pn, p, t, n=14, size=1.0, seed=0, wind=V(0, 0, 0), life=26):
    for i in range(n):
        r = np.random.default_rng(seed * 97 + i)
        ph = r.random() * life
        a = (t + ph) % life
        u = a / life
        ang = r.random() * 6.28
        q = (
            p
            + V(math.cos(ang), math.sin(ang), 0) * size * (0.15 + 0.5 * u * r.random())
            + V(0, 0, 1) * size * (0.2 + 1.8 * u) * (0.6 + 0.7 * r.random())
            + wind * u * (1 + r.random())
            + V(math.sin(t * 0.3 + i), math.cos(t * 0.27 + i), 0) * 0.05
        )
        x, y = pn.P(q)
        R = (0.016 * (1 - u) + 0.004) * pn.S(q) * size**0.3
        pn.cv.drawCircle(float(x), float(y), float(min(max(R, 0.7), 6.0)), pn.paint(FIRE[1] if i % 3 else FIRE[2]))


def shards(pn, p, age, n=10, size=1.0, seed=0, col=(110, 120, 126), d=V(0, 0, 0), life=26, s0=0.10):
    if age < 0 or age > life:
        return
    r = np.random.default_rng(seed)
    t = age / 24
    for i in range(n):
        a = r.random() * 6.28
        v = V(math.cos(a) * (1 + 2 * r.random()), math.sin(a) * (1 + 2 * r.random()), 2.5 + 3 * r.random()) * size + d
        q = p + v * t + V(0, 0, -4.9 * t * t * 1.4)
        R = s0 * (0.5 + r.random()) * size
        if q[2] < 0:
            continue
        c = pn.P(q)
        w = R * pn.S(q)
        an = r.random() * 6 + t * 14 * (r.random() - 0.5)
        m = 5
        pn.shape(
            poly(
                [
                    c + w * (0.7 + 0.5 * r.random()) * np.array([math.cos(an + k * 6.28 / m), math.sin(an + k * 6.28 / m)])
                    for k in range(m)
                ]
            ),
            col,
            pn.S(q),
            0.03 * size,
            0.8,
        )


def ribbon(pn, A, B, cols, streak=6, seed=0, fade=1.0, ink=True):
    """Vệt vung: A đường ngoài (cũ tới mới), B đường trong."""
    a, b = pn.P(np.asarray(A)), pn.P(np.asarray(B))
    n = len(a)
    t = np.linspace(0, 1, n)[:, None]
    b2 = a + (b - a) * (t**0.8)
    if max(np.ptp(a, axis=0)) < 6:
        return
    pa = spline(list(a) + list(b2[::-1]), True, 0.5, (0, n - 1, n))
    if ink:
        pn.cv.drawPath(
            pa,
            skia.Paint(
                Color=C(INK if pn.mono is None else pn.mono),
                AntiAlias=True,
                Style=skia.Paint.kStrokeAndFill_Style,
                StrokeWidth=3.0,
            ),
        )
    pn.cv.drawPath(pa, pn.paint(cols[0]))
    r = np.random.default_rng(seed)
    for i in range(streak):
        k = (i + 0.3 + 0.4 * r.random()) / streak
        s = r.random() * 0.45
        j = max(int(s * n), 0)
        q = (a + (b2 - a) * k)[j:]
        if len(q) > 2:
            pn.cv.save()
            pn.cv.clipPath(pa, True)
            pn.stroke(q, 0.5, np.hypot(*(a[-1] - b[-1])) / streak * 0.55, cols[1 + i % (len(cols) - 1)], 0.8)
            pn.cv.restore()


def speedlines(cv, W, H, c, seed, n=60, r0=0.42, col=(255, 255, 255), a=200, w=9):
    r = np.random.default_rng(seed)
    R = math.hypot(W, H) * 0.62
    for i in range(n):
        th = (i + r.random()) / n * 6.283
        d = np.array([math.cos(th), math.sin(th) * 0.72])
        k = (r0 + 0.22 * r.random()) * max(W, H) * 0.62
        ww = w * (0.4 + r.random())
        p0 = c + d * k
        p1 = c + d * R * 1.6
        m = perp(un(d)) * ww
        cv.drawPath(poly([p0, p1 + m, p1 - m]), skia.Paint(Color=C(col, a), AntiAlias=True))


def ribbon2(pn, A, B, cols, seed=0):
    a, b = pn.P(np.asarray(A)), pn.P(np.asarray(B))
    n = len(a)
    m = (a + b) / 2
    t = np.linspace(0, 1, n)[:, None]
    w = 0.35 + 0.65 * t
    a2 = m + (a - m) * w
    b2 = m + (b - m) * w
    r = np.random.default_rng(seed)
    pa = spline(list(a2) + list(b2[::-1]), True, 0.5, (0, n - 1, n, 2 * n - 1))
    pn.cv.drawPath(pa, skia.Paint(Color=C(INK), AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=3.5))
    pn.cv.drawPath(pa, pn.paint(cols[0]))
    pn.cv.save()
    pn.cv.clipPath(pa, True)
    for i in range(8):
        k = (i + 0.2 + 0.6 * r.random()) / 8
        q = (a2 + (b2 - a2) * k)[int(r.random() * 2.5) :]
        pn.stroke(q, 0.5, np.hypot(*(a2[-1] - b2[-1])) / 8 * 0.5, cols[1 + i % 2], 0.8)
    pn.cv.restore()


def leaves(pn, some):
    """Lá tre rơi: [(chỗ, góc xoay, hạt giống)]."""
    for p, turn, e in some:
        q, s = pn.P(p), pn.S(p)
        L = 0.075 * s * (0.7 + 0.6 * e)
        d = np.array([math.cos(turn), math.sin(turn) * 0.6]) * L
        n = perp(un(d)) * L * 0.22 * (0.35 + abs(math.sin(turn * 1.7)))
        col = pn.tone(((196, 176, 84), (150, 164, 74), (214, 196, 120))[int(e * 3) % 3])[0]
        pn.cv.drawPath(spline([q - d, q + n, q + d, q - n], True, 0.5, (0, 2)), pn.paint(col))


def motes(pn, some, t):
    """Tàn lửa và bụi nước lấp lánh."""
    for p, turn, e in some:
        q = pn.P(p)
        k = 0.5 + 0.5 * math.sin(t * 0.21 + turn)
        r = min(max(0.011 * pn.S(p) * (0.4 + k), 0.6), 5)
        pn.cv.drawCircle(
            float(q[0]), float(q[1]), float(r), pn.paint((255, 206, 120) if e < 0.6 else (186, 232, 232), int(70 + 150 * k))
        )


def tatters(pn, spots, age, away, seed=0, n=44, life=70):
    """Áo tơi rách tung: mảnh vải nhọn bay ra từ khắp người, chậm dần rồi rơi xuống sân nằm lại."""
    if age < 0 or age > life:
        return
    r = np.random.default_rng(seed)
    spots, t = np.asarray(spots, float), age / 24
    mid, bits = spots.mean(0), []
    for i in range(n):
        p = spots[i % len(spots)] + r.normal(0, 0.18, 3)
        v = nrm(p - mid + r.normal(0, 0.5, 3)) * r.uniform(2.6, 6.2) + away * 1.8 + V(0, 0, r.uniform(1.5, 4.5))
        k = (1 - math.exp(-2.2 * t)) / 2.2  # sức cản: bật nhanh rồi trôi
        q = p + v * k - V(0, 0, 2.6 * t * t)
        turn, size, mask = r.random() * 6.28, r.uniform(0.20, 0.46), i % 6 == 0
        spin = r.uniform(-7, 7) * k * 1.6
        flat = q[2] < 0.04
        q[2] = max(q[2], 0.04)
        bits.append((float((q - pn.cam.eye) @ pn.cam.f), q, turn + spin, size * (0.6 if mask else 1), mask, flat, r.random(3)))
    for z, q, a, size, mask, flat, e in sorted(bits, key=lambda b: -b[0]):
        if z < 0.3:
            continue
        c, s = pn.P(q), pn.S(q)
        u = np.array([math.cos(a), math.sin(a) * (0.35 if flat else 1)])
        w = np.array([-u[1], u[0] * (0.35 if flat else 1)]) * (0.35 + 0.5 * e[0])
        L = size * s * (1 - 0.5 * max(0, age / life - 0.6))
        if mask:
            shape = [c + (u * 0.9 + w * 0.3) * L, c + w * L, c - u * L * 0.8, c - (w - u * 0.2) * L * 0.9]
            pn.shape(poly(shape), (238, 230, 208), s, 0.03, 0.9)
        else:
            shape = [
                c - u * L,
                c - u * L * 0.5 + w * L * 0.5,
                c + u * L * 0.5 + w * L * 0.6,
                c + u * L * 1.1,
                c + u * L * 0.35 + w * L * 0.05,
                c + u * L * 0.75 - w * L * 0.5,
                c - u * L * 0.3 - w * L * 0.55,
            ]
            pn.shape(poly(shape), ((92, 70, 116), (70, 52, 92))[int(e[1] * 2)], s, 0.04, 0.9)
