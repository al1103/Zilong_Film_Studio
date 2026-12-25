"""Bối cảnh: mỗi nơi có phần số liệu (đèn ở đâu, chỗ nào cao, vật nào chắn máy) và hàm dựng hình khối bằng bake.Kit.

Thêm nơi mới: viết hàm dựng, thêm một mục vào PLACES, ghi tên vào catalog.json, rồi chạy `run.py --place <tên>` để nướng sáng và xem.
Hàm dựng nhận `K` (bake.Kit): `K.box`, `K.lathe`, `K.bevel`, `K.mesh`. Vật gọi sau `K.far()` không nướng sáng, chỉ tô hai mức.
"""

import math

import numpy as np

import bones

ROUND = [math.radians(22.5 + 45 * k) for k in range(8)]
MOON = (80, 30)  # hướng trăng lúc nướng: phương vị, độ cao (độ)


# ------------------------------------------------------------------ đền giữa hồ
def _steps(cx, cy):
    """Bệ lửa hai bậc: cao độ mặt sân tại (x, y)."""

    def height(x, y):
        r = math.hypot(x - cx, y - cy)
        return 0.36 if r < 1.33 else 0.17 if r < 1.88 else 0.0

    return height


def temple(K, cx=0.0, cy=0.0):
    """Sân tròn ngập nước, tám cột đỏ, mái vành khuyên, đèn giấy, bệ lửa, cầu đá và núi đá vôi ngoài hồ."""
    cos8 = math.cos(math.pi / 8)
    K.disc(11.0)
    K.lathe([(11.0, -1.2), (11.35, -1.2), (11.35, 0.10), (11.25, 0.16), (11.0, 0.16), (11.0, -0.05)], 96, 'stone', smooth=False)
    posts = [(7 * math.cos(a), 7 * math.sin(a)) for a in ROUND]
    for k, (a, (x, y)) in enumerate(zip(ROUND, posts)):
        foot = [(0.72, 0), (0.72, 0.22), (0.56, 0.30), (0.56, 0.42), (0.46, 0.50)]
        K.bevel(K.lathe(foot, 8, 'stone', (x, y, 0), smooth=False, phase=0.5), 0.02)
        shaft = [(0.36, 0.50), (0.37, 1.2), (0.37, 2.4), (0.355, 3.6), (0.33, 5.0), (0.33, 5.25)]
        K.lathe(shaft, 28, 'column', (x, y, 0), tag=1 + k)
        K.box((x, y, 5.35), (0.85, 0.85, 0.2), 'wood', a, tag=1 + k)
        K.box((x, y, 5.55), (1.5, 0.24, 0.22), 'wood', a)
        K.box((x, y, 5.55), (0.24, 1.5, 0.22), 'wood', a)
    for k in range(8):
        (x0, y0), (x1, y1) = posts[k], posts[(k + 1) % 8]
        L, a = math.dist((x0, y0), (x1, y1)), math.atan2(y1 - y0, x1 - x0)
        K.box(((x0 + x1) / 2, (y0 + y1) / 2, 5.82), (L + 0.5, 0.30, 0.34), 'wood', a)
        K.box(((x0 + x1) / 2, (y0 + y1) / 2, 4.75), (L - 0.5, 0.14, 0.26), 'wood', a)
    top = [(6.0, 6.75, 0), (6.8, 6.45, 0), (7.6, 6.05, 0.03), (8.4, 5.75, 0.12), (9.1, 5.58, 0.35), (9.5, 5.55, 0.6)]
    under = [(9.5, 5.43, 0.6), (9.1, 5.45, 0.35), (8.4, 5.6, 0.12), (7.6, 5.88, 0.03), (6.8, 6.25, 0), (6.0, 6.55, 0)]
    K.eaves(top + under + [(6.0, 6.75, 0)], 'roof')
    for a in ROUND:
        ridge = [(r / cos8, z + lift) for r, z, lift in top] + [(10.6, 6.75)]
        v, f = [], []
        for j, (r, z) in enumerate(ridge):
            w = 0.13 if j < len(ridge) - 1 else 0.04
            for dx, dz in ((-w, -0.05), (w, -0.05), (w * 0.7, 0.2), (-w * 0.7, 0.2)):
                v.append((r * math.cos(a) - dx * math.sin(a), r * math.sin(a) + dx * math.cos(a), z + dz))
        for j in range(len(ridge) - 1):
            for i in range(4):
                n = (i + 1) % 4
                f.append((j * 4 + i, j * 4 + n, (j + 1) * 4 + n, (j + 1) * 4 + i))
        f += [(0, 1, 2, 3), tuple(len(v) - 4 + i for i in range(4))]
        K.mesh(v, f, 'roof')
    for k, (a, (x, y, z)) in enumerate(zip(ROUND, HANGING)):
        K.box((6.35 * math.cos(a), 6.35 * math.sin(a), 3.52), (1.0, 0.07, 0.09), 'iron', a, bevel=0.01, tag=1 + k)
        paper = [(0.10, -0.36), (0.20, -0.31), (0.275, -0.12), (0.285, 0.05), (0.24, 0.24), (0.12, 0.33)]
        K.lathe(paper, 16, 'lantern', (x, y, z), tag=20 + k)
        K.lathe(
            [(0.13, 0.32), (0.13, 0.39), (0.03, 0.43), (0.012, 0.45), (0.012, 0.76)], 10, 'iron', (x, y, z), False, tag=1 + k
        )
        tassel = [(0.012, -0.75), (0.05, -0.55), (0.03, -0.42), (0.11, -0.40), (0.11, -0.35)]
        K.lathe(tassel, 10, 'iron', (x, y, z), False, tag=1 + k)
    c = (cx, cy, 0)
    K.bevel(K.lathe([(1.9, 0), (1.9, 0.17)], 8, 'altar', c, False, phase=0.5), 0.03)
    K.bevel(K.lathe([(1.35, 0.17), (1.35, 0.36)], 8, 'altar', c, False, phase=0.5), 0.03)
    stem = [(0.30, 0.36), (0.34, 0.42), (0.22, 0.50), (0.19, 0.62), (0.19, 0.86), (0.26, 0.95), (0.34, 1.0)]
    K.bevel(K.lathe(stem, 8, 'altar', c, False, phase=0.5), 0.015)
    bowl = [(0.16, 1.0), (0.30, 1.06), (0.37, 1.16), (0.38, 1.21), (0.33, 1.21), (0.27, 1.13), (0.0001, 1.10)]
    K.lathe(bowl, 24, 'bowl', c)
    r = K.rng
    for k in range(24):  # lan can vỡ, chừa lối ra cầu
        a = 2 * math.pi * (k + 0.5) / 24
        if abs(((math.degrees(a) - 90 + 180) % 360) - 180) < 14:
            continue
        h = 0.85 if r.random() > 0.25 else 0.35 + 0.3 * r.random()
        K.box((11.17 * math.cos(a), 11.17 * math.sin(a), 0.12 + h / 2), (0.26, 0.26, h), 'stone', a)
        if h > 0.8 and r.random() > 0.35:
            b = a + 2 * math.pi / 48
            K.box((11.17 * math.cos(b), 11.17 * math.sin(b), 0.72), (0.13, 2.62, 0.16), 'stone', b)
    for j in range(9):  # cầu đá và cổng phía bắc
        slab = (r.normal() * 0.04, 12.3 + j * 2.02, -0.12 + r.normal() * 0.02)
        K.box(slab, (3.4, 1.96, 0.32), 'stone', r.normal() * 0.012)
        if j % 2 == 1:
            for s in (-1, 1):
                K.box((s * 1.55, 12.3 + j * 2.02, 0.42), (0.24, 0.24, 0.9), 'stone')
    gy = 31.5
    for s in (-1, 1):
        K.lathe([(0.5, -0.3), (0.5, 0.4), (0.36, 0.5), (0.34, 5.2)], 16, 'gate', (s * 2.5, gy, 0))
    K.box((0, gy, 5.1), (7.2, 0.5, 0.42), 'gate')
    K.box((0, gy, 4.2), (5.4, 0.3, 0.3), 'gate')
    v, f = [], []
    for yy, zz in ((-1.3, 5.45), (-0.6, 5.85), (0, 6.4), (0.6, 5.85), (1.3, 5.45)):
        for i in range(17):
            u = (i / 16 - 0.5) * 2
            v.append((u * 4.6, gy + yy, zz + 0.8 * abs(u) ** 4))
    for j in range(4):
        for i in range(16):
            f.append((j * 17 + i, j * 17 + i + 1, (j + 1) * 17 + i + 1, (j + 1) * 17 + i))
    K.mesh(v, f, 'roof', True)
    K.far()
    for i, s in enumerate(PEAKS):
        K.peak(*s, seed=i * 3.7)


HANGING = [(5.95 * math.cos(a), 5.95 * math.sin(a), 2.75) for a in ROUND]
COLUMNS = [(7 * math.cos(a), 7 * math.sin(a), 0.5) for a in ROUND]
PEAKS = [
    (-30, 45, 26, 8), (-17, 62, 38, 9), (24, 52, 30, 9), (44, 38, 20, 8), (-52, 28, 24, 11), (-60, -10, 34, 14), (-38, -40, 22, 9),
    (0, -60, 30, 13), (34, -46, 26, 10), (62, -6, 36, 14), (58, 60, 46, 16), (-34, 95, 30, 14), (-70, 70, 52, 20), (22, -90, 44, 20),
    (-90, -60, 60, 26), (100, 40, 60, 28), (17, 34, 7, 3.4), (-20, 24, 5, 2.6), (26, -20, 6, 3.2), (-25, -17, 7, 3),
]  # fmt: skip


# ------------------------------------------------------------------ rừng tre
STONE_LAMPS = [(-5.3, 4.6), (5.6, 3.6), (-5.6, -3.9), (5.2, -4.8)]
ROCKS = [(-6.6, 1.0, 0.75), (6.8, -0.6, 0.95), (-3.2, 6.9, 0.7), (3.4, 7.1, 1.05), (6.9, -1.9, 0.5), (-6.2, -1.6, 0.45)]


def bamboo_grove(K):
    """Bãi đất trống giữa rừng tre: vòng đá lát, bốn đèn đá, tảng rêu, hàng rào tre thấp, tre dày dần ra xa."""
    r = K.rng
    K.disc(24.0)
    for k, (x, y) in enumerate(STONE_LAMPS):
        a = r.uniform(0, 1.5)
        K.box((x, y, 0.10), (0.72, 0.72, 0.20), 'stone', a)
        K.lathe([(0.17, 0.2), (0.13, 0.32), (0.13, 0.78), (0.19, 0.88)], 8, 'stone', (x, y, 0), False)
        K.box((x, y, 0.94), (0.60, 0.60, 0.11), 'stone', a)
        K.box((x, y, 1.17), (0.30, 0.30, 0.34), 'lantern', a, tag=20 + k)
        for sx in (-1, 1):
            for sy in (-1, 1):
                px, py = 0.19 * sx, 0.19 * sy
                K.box(
                    (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), 1.17),
                    (0.08, 0.08, 0.36),
                    'stone',
                    a,
                    bevel=0.01,
                )
        K.lathe(
            [(0.52, 1.35), (0.50, 1.42), (0.22, 1.58), (0.07, 1.66), (0.10, 1.76), (0.03, 1.86)], 8, 'stone', (x, y, 0), False
        )
    for i, (x, y, s) in enumerate(ROCKS):
        K.rock(x, y, s, seed=i * 5.1)
    for a0, a1 in ((0.35, 1.25), (1.95, 2.85), (3.6, 4.3), (5.1, 5.9)):  # rào tre thấp
        for a in np.arange(a0, a1, 0.13):
            h = 0.72 + 0.05 * r.normal()
            K.lathe([(0.032, 0), (0.030, h)], 7, 'cane', (8.1 * math.cos(a), 8.1 * math.sin(a), 0))
        for z in (0.28, 0.58):
            for a in np.arange(a0, a1 - 0.1, 0.13):
                x0, y0, x1, y1 = 8.1 * math.cos(a), 8.1 * math.sin(a), 8.1 * math.cos(a + 0.13), 8.1 * math.sin(a + 0.13)
                K.box(((x0 + x1) / 2, (y0 + y1) / 2, z), (1.07, 0.035, 0.05), 'cane', math.atan2(y1 - y0, x1 - x0), bevel=0)
    K.far()
    n = 210
    for k in range(n):
        q = (k / n) ** 0.75
        d = 8.9 + 13.5 * q + r.normal() * 0.4
        a = k * 2.39996 + r.normal() * 0.05
        K.bamboo(d * math.cos(a), d * math.sin(a), r.uniform(8.0, 12.5), leaves=46 if d < 15 else 30)


# height: cao độ mặt sân; lamps: tâm từng đèn (nhiều nhất 8); flame: tâm lửa giữa sân hoặc None; together: nướng chung mọi đèn;
# blocks: vật chắn máy (x, y, bán kính); limit: máy không ra xa hơn; wet: chân làm bắn nước hay tung bụi; below: ngoài sân là gì
PLACES = {
    'temple': {
        'build': temple, 'height': _steps(0, 0), 'floor': 'rings', 'lamps': HANGING, 'flame': (0, 0, 1.62), 'together': False,
        'columns': COLUMNS, 'blocks': [*COLUMNS, (0, 0, 1.0)], 'limit': 11.0, 'wet': True, 'below': 'lake',
    },
    'lamp-court': {
        'build': lambda K: temple(K, 0, 5.2), 'height': _steps(0, 5.2), 'floor': 'rings', 'lamps': HANGING, 'flame': (0, 5.2, 1.62),
        'together': True, 'columns': COLUMNS, 'blocks': [*COLUMNS, (0, 5.2, 1.0)], 'limit': 11.0, 'wet': True, 'below': 'lake',
    },
    'bamboo-grove': {
        'build': bamboo_grove, 'height': lambda x, y: 0.0, 'floor': 'earth', 'lamps': [(x, y, 1.17) for x, y in STONE_LAMPS],
        'flame': None, 'together': True, 'columns': [], 'blocks': [(x, y, 0.45) for x, y in STONE_LAMPS], 'limit': 7.2,
        'wet': False, 'below': 'ground', 'canopy': True,
    },
}  # fmt: skip


# ------------------------------------------------------------------ màu trời
# fog, fog2: sương xa và sương phía mặt trăng; low, high: chân trời và đỉnh trời; halo, disc: quầng và mặt trăng (mặt trời);
# cloud, cloud2: mây tối và mây gần trăng; amb, sun: màu hai lớp sáng nướng sẵn; key, shade, rim: màu tô nhân vật
SKIES = {
    'night': {
        'fog': (0.030, 0.085, 0.115), 'fog2': (0.15, 0.23, 0.22), 'low': (0.045, 0.125, 0.165), 'high': (0.008, 0.024, 0.055),
        'halo': (0.42, 0.42, 0.33), 'disc': (0.95, 0.93, 0.78), 'cloud': (0.045, 0.105, 0.14), 'cloud2': (0.22, 0.30, 0.29),
        'amb': (0.13, 0.26, 0.33), 'sun': (0.62, 0.78, 0.80), 'stars': 1.0, 'at': (16, 5.5),
        'key': (0.60, 0.72, 0.86), 'shade': (0.23, 0.28, 0.43), 'rim': (0.45, 0.72, 0.82),
    },
    'dusk': {
        'fog': (0.085, 0.045, 0.075), 'fog2': (0.40, 0.165, 0.080), 'low': (0.33, 0.125, 0.095), 'high': (0.030, 0.026, 0.080),
        'halo': (0.62, 0.24, 0.08), 'disc': (1.45, 0.60, 0.20), 'cloud': (0.105, 0.045, 0.085), 'cloud2': (0.62, 0.23, 0.12),
        'amb': (0.185, 0.135, 0.215), 'sun': (0.80, 0.39, 0.19), 'stars': 0.12, 'at': (11, 6.5),
        'key': (0.98, 0.78, 0.62), 'shade': (0.42, 0.29, 0.43), 'rim': (1.0, 0.62, 0.34),
    },
    'dawn': {
        'fog': (0.13, 0.17, 0.165), 'fog2': (0.44, 0.36, 0.22), 'low': (0.36, 0.32, 0.23), 'high': (0.10, 0.17, 0.225),
        'halo': (0.42, 0.32, 0.17), 'disc': (1.5, 1.25, 0.80), 'cloud': (0.20, 0.23, 0.24), 'cloud2': (0.55, 0.46, 0.31),
        'amb': (0.21, 0.27, 0.27), 'sun': (0.80, 0.66, 0.43), 'stars': 0.0, 'at': (14, 4.0),
        'key': (0.98, 0.93, 0.82), 'shade': (0.50, 0.52, 0.60), 'rim': (1.0, 0.90, 0.62),
    },
}  # fmt: skip
NOW = {'place': 'temple', 'sky': 'night'}


def use(place, sky='night'):
    """Chọn nơi và màu trời cho phim đang nạp. Phim viết tay phải gọi trước khi tạo Track, vì chân tự đặt theo cao độ mặt sân."""
    if place not in PLACES or sky not in SKIES:
        raise SystemExit(
            f'[ink3d] không có nơi "{place}" hay trời "{sky}" (nơi: {", ".join(PLACES)}; trời: {", ".join(SKIES)})'
        )
    NOW.update(place=place, sky=sky)
    bones.PLACE['height'] = PLACES[place]['height']
    return PLACES[place]
