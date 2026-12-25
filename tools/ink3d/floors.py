"""Tranh vẽ mặt sân: vân dùng chung và màu từng loại sân, ghi thành floor.npz cạnh dữ liệu nướng sáng. Kênh thứ tư là độ ướt."""

import math
import os

import cv2
import numpy as np


def fbm(n, oct=6, base=4, gain=0.55, seed=0, tile=True):
    r = np.random.default_rng(seed)
    a = np.zeros((n, n), 'f4')
    g = 1
    s = 0
    for o in range(oct):
        k = base * 2**o
        if k > n:
            break
        t = r.random((k, k)).astype('f4')
        t = np.pad(t, 2, mode='wrap')
        b = cv2.resize(t, None, fx=n / k, fy=n / k, interpolation=cv2.INTER_CUBIC)
        p = int(2 * n / k)
        a += g * b[p : p + n, p : p + n]
        s += g
        g *= gain
    a /= s
    return (a - a.min()) / (a.max() - a.min())


def brush(n, cnt, seed, lmin, lmax, w):
    """Vệt cọ vẽ tay, lặp được bốn phía."""
    r = np.random.default_rng(seed)
    a = np.full((n, n), 0.5, 'f4')
    for i in range(cnt):
        x, y = r.random(2) * n
        L = r.uniform(lmin, lmax)
        th = r.normal(0, 0.5) + (math.pi / 2 if r.random() < 0.35 else 0)
        v = float(r.random())
        ww = int(r.uniform(*w))
        dx, dy = math.cos(th) * L / 2, math.sin(th) * L / 2
        al = 0.5
        x0, x1 = int(min(x - dx, x + dx) - ww - 2), int(max(x - dx, x + dx) + ww + 3)
        y0, y1 = int(min(y - dy, y + dy) - ww - 2), int(max(y - dy, y + dy) + ww + 3)
        m = np.zeros((y1 - y0, x1 - x0), 'f4')
        cv2.line(
            m,
            (int((x - dx - x0) * 8), int((y - dy - y0) * 8)),
            (int((x + dx - x0) * 8), int((y + dy - y0) * 8)),
            1.0,
            ww,
            cv2.LINE_AA,
            3,
        )
        ix = np.arange(x0, x1) % n
        iy = np.arange(y0, y1) % n
        g = np.ix_(iy, ix)
        a[g] = a[g] * (1 - m * al) + v * m * al
    return a


SIZE = 3072
SPAN = 22.4  # tấm vẽ phủ ô vuông 22,4 m


def rings(big, x, y):
    """Đá lát theo vòng tròn, có kẽ mực, rêu, vết nứt; ngập nước nên phản chiếu."""
    n1, n2, n3, n4 = big(0, 2), big(1, 3), big(2, 3), big(3, 4)
    wob = (n1 - 0.5) * 0.10 + (n2 - 0.5) * 0.03
    r = np.hypot(x, y) + wob
    a = (np.arctan2(y, x) / (2 * math.pi)) % 1
    edges = np.array([0, 1.95, 2.9, 3.9, 4.9, 6.0, 6.45, 7.55, 8.0, 9.0, 10.0, 11.2])
    cnt = np.array([8, 16, 20, 26, 32, 48, 32, 48, 40, 44, 48])
    k = np.clip(np.searchsorted(edges, r) - 1, 0, 10)
    u = a * cnt[k] + (k % 2) * 0.5 + wob * 0.35 * cnt[k] / (2 * math.pi * np.maximum(r, 1))
    i = np.floor(u)
    fu = u - i
    dr = np.minimum(r - edges[k], edges[k + 1] - r)
    da = np.minimum(fu, 1 - fu) * 2 * math.pi * r / cnt[k]
    d = np.minimum(dr, da)
    rnd = np.random.default_rng(3).random((11, 64, 3)).astype('f4')
    q = rnd[k, (i.astype(int)) % 64]
    joint = np.clip((d - 0.012 - 0.02 * (n4 - 0.5)) / 0.03, 0, 1)
    bev = np.clip(d / 0.14, 0, 1)
    base = np.array([0.40, 0.43, 0.46], 'f4')
    tone = 0.72 + 0.40 * q[..., 0] + 0.30 * (n3 - 0.5) + 0.35 * (n1 - 0.5) + 0.16 * (n4 - 0.5)
    band = np.isin(k, [5, 7])
    tone = tone * np.where(band, 0.72, 1)
    col = base * tone[..., None]
    col *= 1 + 0.12 * (q[..., 1:2] - 0.5) * np.array([1.2, 0.1, -1.2], 'f4')
    moss = np.clip((n1 * 0.6 + n2 * 0.4 - 0.55) * 4, 0, 1) * np.clip(1 - bev * 0.8, 0, 1)
    col = col * (1 - moss[..., None] * 0.75) + np.array([0.12, 0.22, 0.14], 'f4') * moss[..., None] * 0.75
    # nét mực giữa các viên
    col *= (0.22 + 0.78 * joint)[..., None] * (0.80 + 0.20 * bev)[..., None]
    edge = np.exp(-(((d - 0.055) / 0.02) ** 2)) * (n4 > 0.42)
    col *= 1 + 0.22 * edge[..., None]
    # vết nứt
    ck = np.abs(fbm(SIZE, 6, 6, 0.62, 9) - 0.5)
    ck = np.clip(ck / 0.0035, 0, 1)
    msk = q[..., 2] > 0.72
    col *= np.where(msk, 0.45 + 0.55 * ck, 1)[..., None]
    dry = np.clip((q[..., 0] * 0.55 + n1 * 0.6 - 0.62) * 5, 0, 1) * bev * 0.65  # viên nhô cao thì bớt nước
    return np.dstack([col, 1 - dry])


def earth(big, x, y):
    """Đất nện giữa bãi, cỏ rêu dần ra ngoài, lá tre rụng, một vòng đá phẳng."""
    n1, n2, n3, n4 = big(0, 2), big(1, 3), big(2, 3), big(3, 4)
    r = np.hypot(x, y) + (n1 - 0.5) * 2.2 + (n2 - 0.5) * 0.7
    open_ = np.clip((5.2 - r) / 1.6, 0, 1)[..., None]
    green = np.clip((r - 6.0) / 2.2 + (n4 - 0.5) * 1.2, 0, 1)[..., None]
    col = np.array([0.34, 0.29, 0.21], 'f4') * (1 - open_) + np.array([0.47, 0.41, 0.31], 'f4') * open_
    col = col * (1 - green) + np.array([0.20, 0.27, 0.14], 'f4') * green
    col = col * (0.74 + 0.34 * n3 + 0.30 * (n1 - 0.5) + 0.22 * n4)[..., None]
    pic = (np.clip(col, 0, 1) * 255).astype('u1').copy()
    at = lambda p: (int((p[0] / SPAN + 0.5) * SIZE * 8), int((p[1] / SPAN + 0.5) * SIZE * 8))
    rng = np.random.default_rng(11)
    for k in range(30):  # vòng đá phẳng quanh bãi
        a = 2 * math.pi * k / 30 + rng.normal() * 0.03
        c = np.array([math.cos(a), math.sin(a)]) * (5.55 + rng.normal() * 0.10)
        w = rng.uniform(0.30, 0.46)
        spots = [
            c + w * rng.uniform(0.82, 1.1) * np.array([math.cos(a + q), math.sin(a + q)])
            for q in np.linspace(0, 2 * math.pi, 9)[:-1]
        ]
        shape = np.array([at(p) for p in spots], 'i4')
        grey = 0.42 + 0.16 * rng.random()
        cv2.fillPoly(pic, [shape], (int(grey * 240), int(grey * 250), int(grey * 238)), cv2.LINE_AA, 3)
        cv2.polylines(pic, [shape], True, (40, 36, 34), 5, cv2.LINE_AA, 3)
    for _ in range(5200):  # lá tre rụng
        d = 11.2 * math.sqrt(rng.random())
        if d < 5.0 and rng.random() < 0.72:
            continue
        a, t, L = rng.random() * 6.283, rng.random() * 6.283, rng.uniform(0.07, 0.17)
        c, u = np.array([math.cos(a), math.sin(a)]) * d, np.array([math.cos(t), math.sin(t)])
        s = np.array([-u[1], u[0]]) * L * 0.13
        tone = [(196, 172, 96), (160, 138, 74), (128, 140, 66), (212, 190, 128)][int(rng.integers(4))]
        leaf = np.array([at(p) for p in (c - u * L, c + s, c + u * L, c - s)], 'i4')
        cv2.fillConvexPoly(pic, leaf, tuple(int(q * rng.uniform(0.6, 1)) for q in tone), cv2.LINE_AA, 3)
    return np.dstack([pic.astype('f4') / 255, np.full((SIZE, SIZE), 0.05, 'f4')])


FLOORS = {'rings': rings, 'earth': earth}


def ensure(kind, folder):
    """Vẽ mặt sân nếu chưa có (chừng 20 giây)."""
    out = os.path.join(folder, 'floor.npz')
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(os.path.abspath(__file__)):
        return out
    n = 1024
    T = np.stack([fbm(n, 7, 4, 0.6, 1), fbm(n, 4, 16, 0.6, 2), brush(n, 2600, 3, 40, 150, (5, 16)), fbm(n, 7, 8, 0.75, 5)], -1)
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype('f4')
    x, y = ((q + 0.5) / SIZE * SPAN - SPAN / 2 for q in (x, y))
    big = lambda i, s=4: cv2.resize(np.tile(T[..., i], (s, s)), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
    pic = FLOORS[kind](big, x, y)
    np.savez(out, gen=(T * 255).astype('u1'), floor=(np.clip(pic, 0, 1) * 255).astype('u1'))
    return out
