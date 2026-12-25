"""Khung xương dùng chung: khoá chuyển động, xương hai khúc (tay, chân) và dây vải bay (khăn, tóc)."""

import math

import numpy as np

from engine import nrm


def ease(t, e):
    t = min(1.0, max(0.0, t))
    return {
        's': t * t * (3 - 2 * t),
        'i': t**2.4,
        'o': 1 - (1 - t) ** 2.4,
        'l': t,
        'h': 0.0 if t < 1 else 1.0,
        'b': 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2 if t > 0 else 0.0,
    }[e]


class Keys:
    """Khoá chuyển động theo tên kênh: k(khung, kiểu, kênh=giá trị), v(kênh, khung)."""

    def __init__(s):
        s.c = {}

    def k(s, f, e='s', **kw):
        for n, v in kw.items():
            s.c.setdefault(n, []).append((f, v, e))

    def seg(s, n, f):
        c = s.c[n]
        if f <= c[0][0]:
            return c[0][1], c[0][1], 0.0
        for a, b in zip(c, c[1:]):
            if f <= b[0]:
                return a[1], b[1], ease((f - a[0]) / (b[0] - a[0]), b[2])
        return c[-1][1], c[-1][1], 0.0

    def v(s, n, f):
        a, b, t = s.seg(n, f)
        return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def ik(a, c, l1, l2, pole, stretch=1.0):
    """Khớp giữa của đoạn a-c, gập về phía pole. Đích quá xa thì kéo đích lại trong tầm (hoặc duỗi thêm tới `stretch`)."""
    d = c - a
    L = np.linalg.norm(d)
    mx = (l1 + l2) * 0.999
    if L > mx:
        if stretch > 1 and L < mx * stretch:
            q = L / mx
            l1 *= q * 1.0005
            l2 *= q * 1.0005
        else:
            c = a + d / L * mx
            L = mx
    d = nrm(c - a)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(0, l1 * l1 - x * x))
    p = pole - d * (pole @ d)
    p = nrm(p)
    return a + d * x + p * h, c


def cloth(n, seg, anchor, frames, g, wk, damp, side, speed, wind, cuts=(), reset=()):
    """Dây n mắt gắn ở anchor(khung) -> (điểm, hướng). speed(khung) là tốc độ truyện (quay chậm), wind(khung) là gió.

    cuts: khung cắt cảnh, dây dịch theo khi người nhảy chỗ; reset: khung vẽ lại dây từ đầu theo (hướng, độ gợn).
    """
    X = np.array([anchor(0)[0] + anchor(0)[1] * seg * i for i in range(n)])
    V = X.copy()
    out = []
    reset = dict(reset)
    i = np.arange(n)
    for f in range(-40, frames):
        F = max(f, 0)
        sub = 6
        dt = speed(F) / 24 / sub
        a1, d1 = anchor(F)
        a0, _ = anchor(max(F - 1, 0))
        if F in cuts and np.linalg.norm(a1 - a0) > 0.5:
            sh = a1 - a0
            X = X + sh
            V = V + sh
            a0 = a1
        if F in reset:
            wave = np.stack([np.zeros(n), np.zeros(n), 0.07 * np.sin(i * 0.75 + side)], 1)
            X = a1 + nrm(reset[F]) * seg * i[:, None] + wave
            V = X.copy()
            a0 = a1
        for s in range(sub):
            A = a0 + (a1 - a0) * (s + 1) / sub
            T = (f * speed(F) + s / sub) * 0.33
            w = wind(F) * wk
            gust = [np.sin(T * 2.2 - i * 0.55 + side), np.sin(T * 1.7 - i * 0.7 + 1 + side * 2), np.cos(T * 2.6 - i * 0.6 + side)]
            gust = np.stack(gust, 1) * 2.4 * wk
            N = X + (X - V) * damp + ((w + gust) * 3.2 + np.array([0, 0, -g])) * dt * dt
            V = X
            X = N
            X[0] = A
            X[1] = A + d1 * seg
            for _ in range(14):
                d = X[1:] - X[:-1]
                L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                c = d * (1 - seg / L) * 0.5
                X[1:] -= c
                X[:-1] += c
                X[0] = A
            X[:, 2] = np.maximum(X[:, 2], 0.03)
        if f >= 0:
            out.append(X.copy())
    return np.array(out)
