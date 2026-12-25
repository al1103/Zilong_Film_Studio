"""Tô màu kiểu anime (docs/anime3d.md): hai mức sáng phẳng, viền sáng mặt trăng, trời, sương và nét mực đen.

Mỗi điểm ảnh mang một số chất liệu. 21 chất liệu đầu là chất liệu gốc; nhân vật khác thêm dòng của mình vào bảng
(xem Table): `kind` trỏ về chất liệu gốc (cách vẽ vân), `rgb` là màu riêng, `expr` là nét mặt của người đó.
Các hàm numba để chung một file: bộ nhớ đệm của numba chỉ nhìn thấy thay đổi trong đúng file chứa hàm.
"""

import math

import numpy as np
from numba import njit

(
    SKY,
    TILE,
    STONE,
    EMBER,
    EYE,
    SKIN,
    FACE,
    HAIR,
    TUNIC,
    TROU,
    RED,
    HAT,
    STAFF,
    WRAP,
    DUST,
    ROOF,
    LSTONE,
    LGLOW,
    LEAF,
    CARVED,
    WOOD,
) = range(21)
BASE = np.array(
    [
        [0, 0, 0],
        [0.25, 0.31, 0.42],
        [0.50, 0.56, 0.62],
        [1, 0.5, 0.12],
        [1, 0.62, 0.2],
        [0.93, 0.66, 0.49],
        [0.96, 0.70, 0.53],
        [0.115, 0.10, 0.15],
        [0.93, 0.86, 0.70],
        [0.17, 0.21, 0.37],
        [0.88, 0.14, 0.12],
        [0.93, 0.74, 0.40],
        [0.70, 0.66, 0.30],
        [0.46, 0.31, 0.22],
        [0.50, 0.51, 0.60],
        [0.33, 0.20, 0.20],
        [0.40, 0.46, 0.52],
        [1, 0.66, 0.28],
        [0.16, 0.33, 0.27],
        [0.50, 0.56, 0.62],
        [0.30, 0.17, 0.14],
    ],
    np.float32,
)

TRIM = (0.80, 0.20, 0.16)  # nẹp cổ áo


class Table:
    """Bảng chất liệu của một phim: 21 dòng gốc, mỗi nhân vật thêm dòng màu và nét mặt của mình."""

    def __init__(self):
        self.kind = list(range(len(BASE)))
        self.rgb = [[*c, *TRIM] for c in BASE]
        self.expr = [0] * len(BASE)

    def add(self, kind, rgb=None, trim=TRIM):
        self.kind.append(kind)
        self.rgb.append([*(BASE[kind] if rgb is None else rgb), *trim])
        self.expr.append(0)
        return len(self.kind) - 1

    def arrays(self):
        return np.array(self.kind, np.int16), np.array(self.rgb, np.float32), np.array(self.expr, np.int64)


# Bảng màu trời: thấp, cao, trăng (mặt trời), quầng, mây tối, mây sáng thêm, núi xa, núi gần, chân núi, nền sáng nhân vật
SKIES = {
    'night': [
        (0.12, 0.36, 0.52),
        (0.022, 0.075, 0.24),
        (1.16, 1.06, 0.80),
        (0.9, 0.95, 0.75),
        (0.20, 0.33, 0.47),
        (0.75, 0.62, 0.40),
        (0.13, 0.27, 0.40),
        (0.08, 0.18, 0.30),
        (0.26, 0.44, 0.55),
        (0.25, 0.32, 0.50),
    ],
    'dusk': [
        (0.95, 0.46, 0.26),
        (0.20, 0.13, 0.34),
        (1.30, 0.78, 0.38),
        (1.0, 0.55, 0.25),
        (0.50, 0.24, 0.32),
        (0.75, 0.45, 0.20),
        (0.42, 0.20, 0.30),
        (0.24, 0.12, 0.24),
        (0.85, 0.42, 0.32),
        (0.42, 0.32, 0.46),
    ],
}
STARS = {'night': 1.0, 'dusk': 0.0}


def sky_table(name):
    return np.array(SKIES[name] + [(STARS[name],) * 3], np.float64)


@njit(fastmath=True, cache=True, inline='always')
def hsh(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 1274126177) & 0x7FFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


@njit(fastmath=True, cache=True)
def noise(x, y, z):
    i = int(math.floor(x))
    j = int(math.floor(y))
    k = int(math.floor(z))
    u = x - i
    v = y - j
    w = z - k
    u = u * u * (3 - 2 * u)
    v = v * v * (3 - 2 * v)
    w = w * w * (3 - 2 * w)

    def l(a, b, t):
        return a + (b - a) * t

    return l(
        l(l(hsh(i, j, k), hsh(i + 1, j, k), u), l(hsh(i, j + 1, k), hsh(i + 1, j + 1, k), u), v),
        l(l(hsh(i, j, k + 1), hsh(i + 1, j, k + 1), u), l(hsh(i, j + 1, k + 1), hsh(i + 1, j + 1, k + 1), u), v),
        w,
    )


@njit(fastmath=True, cache=True)
def fbm(x, y, z, o=3):
    s = 0.0
    a = 0.5
    for _ in range(o):
        s += a * noise(x, y, z)
        x = x * 2.03 + 7.1
        y = y * 2.03 + 3.3
        z = z * 2.03 + 1.7
        a *= 0.5
    return s / (1 - 0.5**o)


@njit(fastmath=True, cache=True, inline='always')
def ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)


@njit(fastmath=True, cache=True)
def sky(dx, dy, dz, md, mr, out, moonI, sk):
    e = dz
    h = ss(-0.05, 0.75, e)
    r = sk[0, 0] + (sk[1, 0] - sk[0, 0]) * h
    g = sk[0, 1] + (sk[1, 1] - sk[0, 1]) * h
    b = sk[0, 2] + (sk[1, 2] - sk[0, 2]) * h
    c = dx * md[0] + dy * md[1] + dz * md[2]
    c = min(1.0, max(-1.0, c))
    a = math.acos(c)
    gl = math.exp(-a * 3.2) * 0.55 * moonI
    r += gl * sk[3, 0]
    g += gl * sk[3, 1]
    b += gl * sk[3, 2]
    # stars
    s = hsh(int(math.floor(dx * 260)), int(math.floor(dy * 260)), int(math.floor(dz * 260)))
    if s > 0.9985 and e > 0.1 and sk[10, 0] > 0:
        r += 0.5
        g += 0.5
        b += 0.55
    if a < mr:
        n = fbm(dx * 9 / mr * 0.32 + 3, dy * 9 / mr * 0.32, dz * 9 / mr * 0.32 + 5, 3)
        m = 0.80 + 0.2 * ss(0.42, 0.58, n)
        lim = 1 - 0.12 * ss(0.6, 1.0, a / mr)
        r = sk[2, 0] * m * lim
        g = sk[2, 1] * m * lim
        b = sk[2, 2] * m * lim
    # clouds: long brush strokes
    if e > -0.02:
        az = math.atan2(dx * md[1] - dy * md[0], dx * md[0] + dy * md[1])
        q = fbm(az * 2.2 + 4, e * 9.0 + 1.5, 2.2, 4)
        cl = ss(0.52, 0.64, q) * ss(0.0, 0.12, e) * (1 - 0.75 * ss(0.45, 0.9, e))
        lit = math.exp(-a * 2.2) * moonI
        q2 = ss(0.60, 0.70, q)
        cr = sk[4, 0] + sk[5, 0] * lit - 0.10 * q2
        cg = sk[4, 1] + sk[5, 1] * lit - 0.10 * q2
        cb = sk[4, 2] + sk[5, 2] * lit - 0.08 * q2
        cl *= 0.85 * (1 - 0.72 * ss(mr * 1.25, mr * 0.95, a))
        r += (cr - r) * cl
        g += (cg - g) * cl
        b += (cb - b) * cl
        for k in range(3):
            hh = 0.245 - 0.07 * k + (0.12 - 0.03 * k) * (fbm(az * (2.6 + k) + k * 9.3, k * 3.1, 0.5, 4) - 0.5) * 2
            if e < hh:
                f = ss(hh - 0.22, hh, e)
                t = k / 2.0
                mr_ = sk[6, 0] + (sk[7, 0] - sk[6, 0]) * t
                mg_ = sk[6, 1] + (sk[7, 1] - sk[6, 1]) * t
                mb_ = sk[6, 2] + (sk[7, 2] - sk[6, 2]) * t
                r = mr_ + (sk[8, 0] - mr_) * (1 - f) * 0.7
                g = mg_ + (sk[8, 1] - mg_) * (1 - f) * 0.7
                b = mb_ + (sk[8, 2] - mb_) * (1 - f) * 0.7
    out[0] = r
    out[1] = g
    out[2] = b


@njit(fastmath=True, cache=True)
def shade(
    zb,
    mb,
    nb,
    ob,
    cam,
    k,
    L,
    keyc,
    D,
    sr,
    su,
    sc,
    so,
    md,
    mr,
    moonI,
    pl,
    fog,
    crackR,
    gem,
    kind,
    rgb,
    expr,
    sk,
    time,
    out,
    wet,
    dim,
):
    H, W = zb.shape
    cp = cam[0]
    cf = cam[1]
    cr = cam[2]
    cu = cam[3]
    tmp = np.zeros(3)
    dh, dw = D.shape
    for y in range(H):
        for x in range(W):
            vx = (x + 0.5 - W / 2) / k
            vy = (H / 2 - y - 0.5) / k
            dx = cf[0] + cr[0] * vx + cu[0] * vy
            dy = cf[1] + cr[1] * vx + cu[1] * vy
            dz = cf[2] + cr[2] * vx + cu[2] * vy
            dl = math.sqrt(dx * dx + dy * dy + dz * dz)
            row = mb[y, x]
            m = kind[row]
            iz = zb[y, x]
            if m == 0:
                sky(dx / dl, dy / dl, dz / dl, md, mr, tmp, moonI, sk)
                if dz / dl < -0.015:  # far ground
                    z = -cp[2] / dz
                    gx = cp[0] + dx * z
                    gy = cp[1] + dy * z
                    n = fbm(gx * 0.8, gy * 0.8, 0.0, 3)
                    f = 1 - math.exp(-z * dl * 0.05)
                    for c in range(3):
                        tmp[c] = (0.11 + 0.10 * n) * (1.0 + 0.35 * c) * (1 - f) + fog[c] * f
                for c in range(3):
                    out[y, x, c] = tmp[c]
                continue
            z = 1 / iz
            px = cp[0] + dx * z
            py = cp[1] + dy * z
            pz = cp[2] + dz * z
            dx /= dl
            dy /= dl
            dz /= dl
            nx, ny, nz = nb[y, x, 0], nb[y, x, 1], nb[y, x, 2]
            q = 1 / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
            nx *= q
            ny *= q
            nz *= q
            ndv = nx * dx + ny * dy + nz * dz
            if ndv > 0 and (m == RED or m == HAT or m == LEAF or m == TUNIC):
                nx = -nx
                ny = -ny
                nz = -nz
                ndv = -ndv
            ox, oy, oz = ob[y, x, 0], ob[y, x, 1], ob[y, x, 2]
            r, g, b = rgb[row, 0], rgb[row, 1], rgb[row, 2]
            em = 0.0
            br = 0.0
            edge = 0.0
            soft = 0.035
            rimk = 1.0
            if m == STONE or m == CARVED:
                n = fbm(ox * 2.3 + 11, oy * 2.3, oz * 5.0, 3)
                br = (n - 0.5) * 0.75
                v = 0.80 + 0.42 * n
                r *= v
                g *= v
                b *= v
                sp = ss(0.60, 0.66, noise(ox * 7, oy * 7, oz * 7 + 4))
                r *= 1 - 0.16 * sp
                g *= 1 - 0.14 * sp
                b *= 1 - 0.10 * sp
                ms = ss(0.52, 0.62, fbm(ox * 1.7 + 3, oy * 1.7, oz * 1.7, 3)) * ss(0.25, 0.7, nz)
                r += (0.27 - r) * ms * 0.8
                g += (0.45 - g) * ms * 0.8
                b += (0.33 - b) * ms * 0.8
                if m == CARVED:
                    rr = math.sqrt(ox * ox + (oz - 0.02) ** 2)
                    an = math.atan2(oz, ox)
                    w = math.sin(rr * 26 - an * 2)
                    if oy > 0.05 and rr < 0.62 and w > 0.55:
                        r *= 0.50
                        g *= 0.52
                        b *= 0.60
                if crackR > 0:
                    dd = math.sqrt((px - gem[0]) ** 2 + (py - gem[1]) ** 2 + (pz - gem[2]) ** 2)
                    if dd < crackR:
                        w = abs(fbm(ox * 2.6 + 5, oy * 2.6, oz * 2.6 + 9, 2) - 0.5)
                        th = 0.030 * ss(crackR, crackR * 0.45, dd) + 0.004
                        if w < th:
                            em = 1.0
            elif m == TILE:
                ti = hsh(int(math.floor(ox)), int(math.floor(oy)), 7)
                n = fbm(px * 1.9, py * 1.9, pz * 2, 4)
                v = 0.62 + 0.28 * ti + 0.40 * n
                r *= v
                g *= v
                b *= v
                br = (n - 0.5) * 0.5
                ms = ss(0.55, 0.68, fbm(px * 0.9 + 4, py * 0.9, 1.0, 3))
                r += (0.22 - r) * ms * 0.55
                g += (0.38 - g) * ms * 0.55
                b += (0.32 - b) * ms * 0.55
                if nz < 0.5:
                    r *= 0.55
                    g *= 0.55
                    b *= 0.6
            elif m == HAT:
                rr = math.sqrt(ox * ox + oy * oy)
                an = math.atan2(oy, ox)
                w = math.sin(rr * 170)
                if w > 0.55:
                    r *= 0.80
                    g *= 0.76
                    b *= 0.66
                if abs(math.sin(an * 8)) < 0.055 / (rr * 6 + 0.2):
                    r *= 0.84
                    g *= 0.80
                    b *= 0.72
                if rr > 0.258:
                    r *= 0.62
                    g *= 0.5
                    b *= 0.4
            elif m == STAFF:
                w = abs((ox * 7 + 0.02) % 1 - 0.0)
                if w < 0.075:
                    r *= 0.5
                    g *= 0.48
                    b *= 0.45
            elif m == TUNIC:
                # chest-local: crossed collar, trim
                if oy > 0.02 and oz > -0.24:
                    q1 = ox * 0.86 + (oz - 0.045) * 0.42
                    if abs(q1 - 0.0) < 0.013 and oz < 0.16:
                        r, g, b = rgb[row, 3], rgb[row, 4], rgb[row, 5]
                    q2 = -ox * 0.86 + (oz - 0.045) * 0.42
                    if abs(q2) < 0.012 and ox < 0 and oz < 0.17:
                        r, g, b = rgb[row, 3], rgb[row, 4], rgb[row, 5]
                n = noise(ox * 14, oy * 14, oz * 4)
                br = (n - 0.5) * 0.22
            elif m == TROU or m == RED or m == WRAP:
                n = noise(ox * 9, oy * 9, oz * 9)
                br = (n - 0.5) * 0.2
            elif m == ROOF:
                if math.sin(ox * 20) > 0.72:
                    r *= 0.62
                    g *= 0.62
                    b *= 0.66
            elif m == LEAF:
                v = 0.7 + 0.7 * noise(ox * 2, oy * 2, oz * 2)
                r *= v
                g *= v
                b *= v
            elif m == DUST:
                n = noise(ox * 2.2, oy * 2.2, oz * 2.2)
                br = (n - 0.5) * 0.5
                rimk = 0.55
            face = False
            if m == FACE:
                express = expr[row]
                soft = 0.05
                br = 0.0
                fx = ox
                fz = oz
                if oy > 0.03:
                    a = abs(fx)
                    s = 1.0 if fx > 0 else -1.0
                    ex = (a - 0.050) / 0.0275
                    op = [0.030, 0.022, 0.034, 0.006][express]
                    ez = (fz + 0.012) / op
                    if ex * ex + ez * ez < 1 and express != 3:
                        r = 0.98
                        g = 0.97
                        b = 0.95
                        face = True
                        ix = (a - 0.047) / 0.0165
                        iz2 = (fz + 0.012) / (0.0255 if express != 1 else 0.022)
                        if ix * ix + iz2 * iz2 < 1:
                            r = 0.23
                            g = 0.11
                            b = 0.10
                            if fz < -0.018:
                                r = 0.62
                                g = 0.28
                                b = 0.16
                            jx = (fx - 0.047 * s + 0.006) / 0.006
                            jz = (fz - 0.0) / 0.007
                            if jx * jx + jz * jz < 1:
                                r = g = b = 1.0
                    # lids
                    lz = -0.012 + op * math.sqrt(max(0.0, 1 - min(1.0, ex * ex)))
                    if -1.25 < ex < 1.35 and abs(fz - lz - 0.004 - 0.005 * max(0.0, ex)) < 0.0066:
                        r = 0.10
                        g = 0.05
                        b = 0.07
                        face = True
                    # brows: inner end low = resolve
                    bz = 0.030 + (a - 0.045) * (0.55 if express != 0 else 0.30) + (0.012 if express == 2 else 0)
                    if 0.018 < a < 0.082 and abs(fz - bz) < 0.0068 * (1.15 - (a - 0.018) * 7):
                        r = 0.10
                        g = 0.07
                        b = 0.09
                        face = True
                    if express == 2:
                        q1 = fx / 0.026
                        q2 = (fz + 0.072) / 0.017
                        if q1 * q1 + q2 * q2 < 1:
                            r = 0.42
                            g = 0.09
                            b = 0.10
                            face = True
                            if fz > -0.066:
                                r = g = b = 0.97
                    else:
                        cz = -0.071 + (0.16 * fx if express in (1, 3) else 0) + (5.5 * fx * fx if express == 0 else 0)
                        if a < (0.027 if express == 0 else 0.022) and abs(fz - cz) < 0.0032:
                            r = 0.40
                            g = 0.14
                            b = 0.14
                            face = True
                    if a < 0.006 and -0.045 < fz < -0.036:
                        r *= 0.78
                        g *= 0.68
                        b *= 0.68
                    cx = (a - 0.074) / 0.02
                    cz2 = (fz + 0.044) / 0.011
                    if cx * cx + cz2 * cz2 < 1 and not face:
                        r = 0.95
                        g = 0.55
                        b = 0.44
            if m == EMBER or m == EYE or m == LGLOW:
                fl = 0.92 + 0.08 * math.sin(time * 31 + ox * 3)
                hot = ss(0.2, 1.0, -ndv)
                e = (1.15 + 0.95 * hot) * fl * dim
                out[y, x, 0] = 1.25 * e
                out[y, x, 1] = (0.42 + 0.45 * hot) * e
                out[y, x, 2] = (0.09 + 0.28 * hot) * e
                continue
            # key light with shadow map
            ndl = nx * L[0] + ny * L[1] + nz * L[2]
            sh = 1.0
            if ndl > -0.1:
                off = 0.03 + 0.04 * (1 - max(0.0, ndl))
                qx = px + nx * off - so[0]
                qy = py + ny * off - so[1]
                qz = pz + nz * off - so[2]
                u = (qx * sr[0] + qy * sr[1] + qz * sr[2]) * sc + dw / 2
                v = (qx * su[0] + qy * su[1] + qz * su[2]) * sc + dh / 2
                dep = -(qx * L[0] + qy * L[1] + qz * L[2])
                iu = int(u)
                iv = int(v)
                if 0 < iu < dw - 1 and 0 < iv < dh - 1:
                    c = 0.0
                    for a_ in range(2):
                        for b_ in range(2):
                            w = (u - iu if b_ else 1 - u + iu) * (v - iv if a_ else 1 - v + iv)
                            if D[iv + a_, iu + b_] > dep - 0.03:
                                c += w
                    sh = ss(0.35, 0.65, c)
            t = ndl + br * 0.55
            s1 = ss(edge - soft, edge + soft, t) * sh
            s2 = ss(0.52 - soft, 0.52 + soft, t + br * 0.3) * sh
            amb = 0.5 + 0.5 * nz
            ar_ = sk[9, 0] + 0.10 * amb
            ag_ = sk[9, 1] + 0.15 * amb
            ab_ = sk[9, 2] + 0.17 * amb
            if m == SKIN:
                ar_ += 0.14
                ag_ += 0.05
            if m == FACE:
                ar_ += 0.36
                ag_ += 0.24
                ab_ += 0.06
            cr_ = r * (ar_ + s1 * (keyc[0] * 0.80) + s2 * keyc[0] * 0.22)
            cg_ = g * (ag_ + s1 * (keyc[1] * 0.76) + s2 * keyc[1] * 0.22)
            cb_ = b * (ab_ + s1 * (keyc[2] * 0.62) + s2 * keyc[2] * 0.22)
            # point lights (ember, lanterns, flashes)
            for i in range(pl.shape[0]):
                lx = pl[i, 0] - px
                ly = pl[i, 1] - py
                lz_ = pl[i, 2] - pz
                d2 = lx * lx + ly * ly + lz_ * lz_ + 0.05
                d1 = math.sqrt(d2)
                w = (nx * lx + ny * ly + nz * lz_) / d1 + br * 0.5
                it = pl[i, 3] / (1 + d2 * 0.55)
                if it < 0.01:
                    continue
                w = (ss(0.02, 0.12, w) * 0.65 + ss(0.5, 0.6, w) * 0.35) * it
                cr_ += (r * 0.8 + 0.12) * w * pl[i, 4]
                cg_ += (g * 0.8 + 0.10) * w * pl[i, 5]
                cb_ += (b * 0.8 + 0.08) * w * pl[i, 6]
            # rim from the moon behind
            fr = 1 + ndv
            rl = nx * md[0] + ny * md[1] + nz * md[2]
            rm = ss(0.52, 0.60, fr + 0.25 * (rl - 0.4) + br * 0.15) * ss(0.0, 0.25, rl) * rimk * moonI
            if m == TILE:
                rm = 0.0
                rx = dx - 2 * ndv * nx
                ry = dy - 2 * ndv * ny
                rz = dz - 2 * ndv * nz
                w = rx * md[0] + ry * md[1] + rz * md[2]
                n = fbm(px * 2.7, py * 2.7, 3.0, 3)
                rm = ss(0.86, 1.0, w + (n - 0.5) * 0.30) * wet * 0.50
            cr_ += rm * (0.60 + 0.4 * r) * 0.72
            cg_ += rm * (0.68 + 0.35 * g) * 0.78
            cb_ += rm * (0.78 + 0.25 * b) * 0.80
            if em > 0:
                cr_ = 1.7
                cg_ = 0.80
                cb_ = 0.20
            # fog and low mist
            dd = z * dl
            f = 1 - math.exp(-max(0.0, dd - 5.0) * 0.035)
            f += (1 - f) * 0.35 * ss(1.2, 0.0, pz) * ss(5.0, 16.0, dd) * (0.5 + fbm(px * 0.35 + time * 0.3, py * 0.35, pz, 3))
            f = min(0.93, f)
            out[y, x, 0] = cr_ + (fog[0] - cr_) * f
            out[y, x, 1] = cg_ + (fog[1] - cg_) * f
            out[y, x, 2] = cb_ + (fog[2] - cb_) * f


@njit(fastmath=True, cache=True)
def ink(zb, mb, lb, nb, img, k, wd, fog, lcol):
    """outline: neighbour of another id or a depth jump; thinner crease lines on the same id"""
    H, W = zb.shape
    out = img.copy()
    cs = [(1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0), (0.707, 0.707), (-0.707, 0.707), (0.707, -0.707), (-0.707, -0.707)]
    for y in range(H):
        for x in range(W):
            m = mb[y, x]
            # nearest thing around decides the width
            iz = zb[y, x]
            if m == EMBER or m == LGLOW:
                continue
            r = min(wd * 2.0, max(0.8, wd * (0.35 + iz * 3.2))) if m != 0 else wd
            e = 0.0
            zz = iz
            for t in range(2):
                rr = r if t == 0 else r * 0.5
                for a, b in cs:
                    X = int(x + a * rr + 0.5)
                    Y = int(y + b * rr + 0.5)
                    if X < 0 or Y < 0 or X >= W or Y >= H:
                        continue
                    m2 = mb[Y, X]
                    i2 = zb[Y, X]
                    if m2 == EMBER or m2 == LGLOW:
                        continue
                    if m == 0 or i2 > iz:  # line sits on the farther side at the nearer thing's width
                        rn = min(wd * 2.0, max(0.8, wd * (0.35 + i2 * 3.2)))
                        if rr > rn + 0.6:
                            continue
                    if m == DUST and m2 == DUST:
                        if abs(i2 - iz) > 0.10 * max(iz, i2):
                            e = max(e, 0.30)
                        continue
                    soft = 0.45 if (m == DUST or m2 == DUST) else 1.0
                    if lb[Y, X] != lb[y, x]:
                        e = max(e, soft)
                        zz = max(zz, i2)
                    elif m != TILE and abs(i2 - iz) > 0.05 * max(iz, i2):
                        e = max(e, 0.95 * soft)
                        zz = max(zz, i2)
                    elif t == 1 and m != 0 and m != TILE and m != FACE and m != TUNIC and m != TROU and m != SKIN and m != HAIR:
                        dt = nb[Y, X, 0] * nb[y, x, 0] + nb[Y, X, 1] * nb[y, x, 1] + nb[Y, X, 2] * nb[y, x, 2]
                        if dt < 0.72:
                            e = max(e, 0.42)
            if e > 0:
                d = 1 / max(zz, 1e-3)
                f = min(0.9, 1 - math.exp(-max(0.0, d - 5.0) * 0.05)) if zz > 0 else 0.0
                for c in range(3):
                    lc = lcol[c] + (fog[c] * 0.7 - lcol[c]) * f
                    out[y, x, c] = img[y, x, c] + (lc - img[y, x, c]) * e
    return out
