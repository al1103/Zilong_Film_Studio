"""Tiếng của "Giữ lửa", tổng hợp bằng code (tools/anime3d/sound.py). run.py gọi mix(mixer, music).

Bản đã gửi chủ kênh ngày 25/12 dùng tiếng thật lấy từ earshot (https://github.com/Leonxlnx/earshot), nghe dày hơn bản này.
Muốn làm thế: tự cài earshot, ghép tiếng theo đúng các số khung dưới đây rồi gắn vào bản dựng `--silent`.
"""

import math

import numpy as np

FPS = 24
# (khung, loại, độ to, trái phải). Khung là khung của cả phim, đúng lúc hai vật chạm nhau.
HITS = [
    (198, 'metal', 0.8, 0.3), (300, 'metal', 1.0, 0), (333, 'metal', 0.6, -0.5), (434, 'straw', 0.9, 0), (479, 'thud', 0.8, 0),
    (535, 'wood', 1.0, -0.2), (576, 'wood', 0.9, -0.2), (644, 'thud', 0.5, 0), (680, 'heavy', 1.0, 0), (707, 'heavy', 0.9, 0),
    (754, 'metal', 0.5, -0.6), (772, 'metal', 0.5, -0.2), (778, 'metal', 0.5, 0.4), (784, 'metal', 0.5, 0.6), (856, 'bell', 1.0, 0),
    (995, 'heavy', 1.0, 0), (1018, 'metal', 0.5, 0.3), (1060, 'metal', 0.9, 0), (1080, 'heavy', 0.8, 0), (1099, 'heavy', 0.9, 0),
    (1148, 'metal', 1.0, 0), (1174, 'mask', 1.0, 0), (1209, 'heavy', 0.8, 0), (1245, 'bell', 1.0, 0),
]  # fmt: skip
SWINGS = [
    119, 194, 226, 241, 256, 270, 289, 298, 392, 433, 477, 507, 513, 527, 572, 638, 676, 692, 748, 851, 993, 1057, 1069, 1078,
    1091, 1097, 1144, 1163, 1172, 1277,
]  # fmt: skip
STEPS = [144, 162, 180, 907]  # kẻ úp đèn, nặng
FEET = [228, 234, 240, 364, 368, 372, 376, 380, 384, 451, 616, 620, 623, 627, 630, 634, 809, 814, 1037, 1041, 1045, 1049, 1118]
SPLASH = [(301, 0.4), (333, 0.7), (389, 0.6), (551, 0.9), (707, 1.0), (995, 0.5), (1018, 0.5), (1209, 1.0), (1245, 0.7)]
CHAIN = [186, 287, 306, 376, 568, 583, 597, 741, 818, 999, 1102, 1130]
SWEEP = [9, 27, 45, 63, 1384, 1401, 1418]
FIRE = [(0, 332), (640, 855), (995, 1200), (1287, 1440)]  # những đoạn có lửa cháy
HEART = [930, 944, 958, 970, 980]


def _splash(a, t, g):
    n = int(0.7 * 48000)
    u = np.arange(n) / 48000
    a.put(a.noise(n, 900, 7000) * np.minimum(1, u / 0.02) * np.exp(-u / 0.16), t, 0.85 * g, 0, 0.3)
    a.boom(t, 0.28 * g, 90, 0.08)


def _chain(a, t):
    for i in range(9):
        a.crack(
            t + i * 0.045 + a.rng.uniform(0, 0.02), 0.30 * a.rng.uniform(0.5, 1), 0.012, 2500, 11000, a.rng.uniform(-0.4, 0.4)
        )


def _fire(a, f0, f1):
    n = int((f1 - f0) / FPS * 48000)
    ramp = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 9600)
    a.put(a.noise(n, 60, 500) * ramp, f0 / FPS, 0.10, 0, 0.05)
    for t in a.rng.uniform(f0 / FPS, f1 / FPS, int((f1 - f0) / FPS * 7)):
        a.crack(t, a.rng.uniform(0.05, 0.16), 0.006, 1200, 8000, a.rng.uniform(-0.3, 0.3))


def mix(a, music=False):
    a.night()
    for f0, f1 in FIRE:
        _fire(a, f0, f1)
    for f in SWEEP:
        a.whoosh(f / FPS + 0.2, 0.55, 0.60, 1200, 6000, 0.2, 0.5)
    for f in STEPS:
        a.boom(f / FPS, 0.42, 48, 0.09)
        a.crack(f / FPS, 0.34, 0.05, 200, 1800)
    for i, f in enumerate(FEET):
        a.crack(f / FPS, 0.38, 0.03, 600, 4500, 0.15 if i % 2 else -0.15)
    for f in SWINGS:
        a.whoosh(f / FPS, 0.24, 0.80, 400, 3200, 0, 0.8)
    for f in CHAIN:
        _chain(a, f / FPS)
    for f, g in SPLASH:
        _splash(a, f / FPS, g)
    for f in HEART:
        a.boom(f / FPS, 0.5, 46, 0.06)
        a.boom(f / FPS + 0.16, 0.3, 42, 0.06)
    for f, kind, g, pan in HITS:
        t = f / FPS
        if kind in ('metal', 'bell'):
            a.ring(t, 1.0 * g)
            a.crack(t, 0.9 * g, 0.03, 900, 9000, pan)
        if kind == 'bell':
            a.boom(t, 0.7, 62, 0.22)
            a.tone(t, (110, 164, 233), 0.45, 2.6, 0.005)
        if kind in ('wood', 'straw'):
            a.knock(t, 1.2 * g)
            a.crack(t, 0.9 * g, 0.05, 500, 5000, pan)
        if kind in ('heavy', 'thud', 'mask'):
            a.boom(t, 0.72 * g, 56, 0.14 if kind != 'thud' else 0.07)
            a.crack(t, 1.0 * g, 0.08, 300, 7500, pan)
        if kind == 'mask':  # mặt nạ nứt rồi vỡ vụn
            for i in range(14):
                a.crack(
                    t + 0.02 + 0.45 * a.rng.beta(1.3, 3),
                    0.5 * a.rng.uniform(0.4, 1),
                    0.012,
                    1800,
                    12000,
                    a.rng.uniform(-0.5, 0.5),
                )
    if music:
        _music(a)


def _music(a):
    """Trống và dây ở hai đoạn đánh chính, 144 nhịp mỗi phút (một phách 10 khung). Chỉ khi chạy với --music."""
    note = lambda k: 146.8 * math.pow(2, k / 12)
    for f0, f1 in ((330, 430), (577, 642), (1030, 1125)):
        for i, f in enumerate(range(f0, f1, 5)):
            t, b = f / FPS, i % 8
            if b in (0, 3, 6):
                a.drum(t, 0.55 if b == 0 else 0.38)
            a.pluck(t, note((0, 7, 5, 7, 10, 7, 5, 3)[b]), 0.16, 0.8, 0.15 * (-1) ** i)
    for f in (995, 1002, 1174, 1298, 1306, 1314):
        a.pluck(f / FPS, note((f % 5) * 2), 0.3, 2.2)
