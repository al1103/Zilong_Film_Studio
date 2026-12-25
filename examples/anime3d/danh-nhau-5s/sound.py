"""Tiếng của phim mẫu. Mặc định chỉ có tiếng động (luật giao file của repo); music=True thêm trống và đàn như bản thử 25/12."""

import numpy as np

from sound import SR, env, secs


def F(f):
    return f / 24


class _Silent:
    def __getattr__(self, name):
        return lambda *a, **k: None


def mix(a, music=False):
    m = a if music else _Silent()
    a.night()
    # A: stone arm winds up, falls
    a.rumble(0, 0.35, 0.30, 40, 320)
    for x in (0.04, 0.13, 0.22, 0.31, 0.37):
        a.rock(x, 0.10, 0.4)
    m.drum(0.0, 0.50)
    m.drum(F(5), 0.42)
    m.drum(F(9), 0.5, 92)
    m.tone(0, [55, 82.4], 0.16, 0.62, 0.1)
    a.whoosh(F(14) - 0.015, 0.34, 0.55, 160, 1700, 0.3, 0.93)
    a.whoosh(F(12.5), 0.20, 0.35, 600, 4200, -0.4)
    a.boom(F(14), 0.95, 46, 0.42)
    a.crack(F(14), 0.75, 0.07, 400, 7000, 0.15)
    a.rumble(F(14), 0.75, 0.40)
    for _ in range(26):
        a.rock(F(14) + a.rng.uniform(0.06, 0.75), a.rng.uniform(0.06, 0.2), a.rng.uniform(-0.7, 0.7))
    a.whoosh(F(16), 0.24, 0.16, 1500, 6000, -0.5, 0.2)
    m.drum(F(20), 0.35, 70)
    m.drum(F(23), 0.40, 78)
    a.whoosh(F(26.5), 0.22, 0.30, 500, 3800, -0.2, 0.5)
    # B: run up the arm, a drum under each step
    for k, (f, p) in enumerate(zip((28.6, 31.2, 33.8, 36.2, 38.4), (100, 108, 116, 126, 138))):
        m.drum(F(f), 0.50 + 0.05 * k, p, 0.12, -0.3 + 0.15 * k)
        a.crack(F(f), 0.16, 0.02, 900, 5000, -0.3 + 0.15 * k)
        m.drum(F(f + 1.25), 0.22, p * 1.5, 0.06)
    a.whoosh(F(41.3), 0.36, 0.60, 140, 1900, -0.2, 0.92)
    a.whoosh(F(41), 0.20, 0.28, 800, 5000, 0.1)
    a.boom(F(41.3), 0.55, 60, 0.18)
    a.crack(F(41.3), 0.55, 0.05, 400, 6500)
    for _ in range(7):
        a.rock(F(41.3) + a.rng.uniform(0.02, 0.25), 0.10, 0.2)
    # C: air, moon, strings
    i, j = int(F(43.6) * SR), int(F(63) * SR)
    duck = np.ones(a.n)
    duck[:i] = 0.80
    duck[i:j] = 0.20
    duck = np.convolve(duck, np.ones(1200) / 1200, 'same')
    a.dry *= duck[:, None]
    m.tone(F(43.5), [110, 164.8, 220, 329.6], 0.17, F(19.5), 0.18)
    t = secs(0.8)
    a.put(np.sin(2 * np.pi * (150 * t - 68 * t * t)) * env(t, 0.01, 0.3), F(43.5), 0.35)
    for k, f in enumerate((440, 523.3, 587.3, 659.3, 784, 880, 1046.5, 1174.7)):
        m.pluck(F(44.4) + k * 0.062, f, 0.20, 1.2, -0.5 + k * 0.13)
    m.drum(F(51), 0.42, 52, 0.12)
    m.drum(F(54), 0.30, 48, 0.12)
    m.drum(F(59), 0.46, 52, 0.12)
    a.whoosh(F(65.8), 0.42, 0.85, 300, 4200, -0.1, 0.95)
    t = secs(F(66) - F(59))
    a.put(np.sin(2 * np.pi * (220 * t + 500 * t**2)) * (t / t[-1]) ** 2, F(59), 0.10)
    # D: the hit, a breath of ringing, cracks spreading
    a.dry[int(F(65.55) * SR) : int(F(66) * SR)] *= 0.12
    a.boom(F(66), 1.25, 42, 0.55)
    a.crack(F(66), 1.05, 0.09, 250, 9500)
    a.crack(F(66) + 0.02, 0.5, 0.18, 90, 900)
    m.drum(F(66), 0.9, 64, 0.35)
    t = secs(1.2)
    a.put(
        sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((1318, 0.35), (1980, 0.25), (2794, 0.18))) / 3,
        F(66),
        0.22,
        0.1,
        0.5,
    )
    for k in range(22):
        u = (k / 22) ** 0.75
        a.crack(F(68) + u * F(9), 0.10 + 0.26 * u, 0.012, 1200, 8000, a.rng.uniform(-0.5, 0.5))
    t = secs(F(9.2))
    a.put(a.noise(len(t), 60, 1300) * (t / t[-1]) ** 2, F(68), 0.40)
    # E: it bursts, she lands, the hat comes back
    a.boom(F(77), 1.05, 40, 0.6)
    a.crack(F(77), 0.85, 0.14, 200, 8000)
    a.rumble(F(77), 0.85, 0.50)
    for k in range(46):
        d = a.rng.beta(1.6, 2.4) * 1.15
        a.rock(F(79) + d, 0.30 * np.exp(-d * 1.1) * a.rng.uniform(0.4, 1.2), a.rng.uniform(-0.8, 0.8))
    a.boom(F(90), 0.35, 52, 0.2)
    m.drum(F(86), 0.70, 82, 0.14)
    a.crack(F(86), 0.28, 0.03, 500, 4000)
    t = secs(0.36)
    a.put(a.noise(len(t), 900, 4200) * (1 - t / 0.36) ** 1.3, F(86.3), 0.14, -0.2)
    a.whoosh(F(101), 0.40, 0.07, 900, 3600, 0.3, 0.5)
    a.crack(F(104), 0.30, 0.012, 900, 4200)
    m.drum(F(104), 0.22, 210, 0.03)
    m.drum(F(107), 0.75, 66, 0.40)
    a.boom(F(107), 0.4, 44, 0.35)
    for k, f in enumerate((220, 329.6, 440, 659.3, 880)):
        m.pluck(F(107) + k * 0.028, f, 0.26, 0.56, -0.3 + k * 0.15)
    m.tone(F(107), [110, 164.8, 220], 0.12, 0.54, 0.03)
