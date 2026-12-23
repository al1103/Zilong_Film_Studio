#!/usr/bin/env python3
"""faces.py OUT_DIR — draw the blocky runner's face decals (original, made in code).

Writes determined.png, scared.png and happy.png: 512x512, transparent, black marks only,
so the same files work as a Blender decal and as a Roblox Decal on the head's front face.
Also crust.png: a seamless tile of cooling lava crust for tools/roblox/obby_short.py (lava_crust).
"""
import os
import sys

from PIL import Image, ImageDraw

S = 512
INK = (20, 20, 24, 255)


def eye(d, cx, cy, w, h, brow=None, pupil=True):
    d.ellipse([cx - w, cy - h, cx + w, cy + h], fill=INK)
    if pupil:
        r = w * 0.42
        d.ellipse([cx - r - w * 0.2, cy - h * 0.55 - r, cx + r - w * 0.2, cy - h * 0.55 + r], fill=(255, 255, 255, 255))
    if brow:
        (x0, y0), (x1, y1) = brow
        d.line([(x0, y0), (x1, y1)], fill=INK, width=26)


def determined(d):
    eye(d, 190, 230, 34, 46, brow=((140, 160), (235, 185)))
    eye(d, 322, 230, 34, 46, brow=((277, 185), (372, 160)))
    d.arc([180, 300, 332, 390], 20, 160, fill=INK, width=24)


def scared(d):
    eye(d, 190, 225, 40, 58, brow=((140, 170), (235, 145)))
    eye(d, 322, 225, 40, 58, brow=((277, 145), (372, 170)))
    d.ellipse([226, 320, 286, 400], fill=INK)
    d.ellipse([240, 335, 272, 360], fill=(150, 40, 40, 255))


def happy(d):
    eye(d, 190, 230, 32, 44)
    eye(d, 322, 230, 32, 44)
    d.chord([170, 270, 342, 410], 0, 180, fill=INK)
    d.chord([200, 345, 312, 405], 0, 180, fill=(200, 70, 70, 255))


def crust(n=1024, cells=24, seed=7):
    """Seamless grey tile, value/3 stored as 0..1: thin bright cracks between uneven plates, soot over them."""
    import numpy as np
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * cells / n

    def cloud(freqs, amp=0.55):                      # noise that wraps: sums of whole waves across the tile
        out = np.zeros((n, n), np.float32)
        for f in freqs:
            for _ in range(7):
                kx, ky = rng.integers(-f, f + 1, 2)
                out += (amp / f ** 0.55) * np.sin(2 * np.pi * (kx * x + ky * y) / cells + rng.uniform(0, 6.283))
        return out
    x, y = x + 0.42 * cloud((3, 7, 13)), y + 0.42 * cloud((3, 7, 13))
    cx, cy = rng.random((2, cells, cells)).astype(np.float32)
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    best = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j, i = iy + dy, ix + dx
            vx, vy = i + cx[j % cells, i % cells] - x, j + cy[j % cells, i % cells] - y
            best.append((vx, vy, vx * vx + vy * vy))
    d = np.stack([b[2] for b in best])
    k = d.argmin(0)[None]
    nx, ny = (np.take_along_axis(np.stack([b[q] for b in best]), k, 0)[0] for q in (0, 1))
    edge = np.full((n, n), 9.0, np.float32)
    for vx, vy, _ in best:                           # distance to the nearest cell wall
        ex, ey = vx - nx, vy - ny
        ln = np.hypot(ex, ey)
        edge = np.minimum(edge, np.where(ln > 1e-4, ((vx + nx) * ex + (vy + ny) * ey) / (2 * np.maximum(ln, 1e-4)), 9.0))
    hot = np.interp(edge, (0.0, 0.10), (2.3, 0.62))
    soot = np.interp(cloud((5, 11, 23, 60, 120, 200), 0.6), (-0.6, 0.7), (0.45, 1.25))
    return Image.fromarray(np.clip(hot * soot / 3 * 255, 0, 255).astype(np.uint8))


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, fn in (('determined', determined), ('scared', scared), ('happy', happy)):
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im))
        im.save(os.path.join(out, f'{name}.png'))
    crust().save(os.path.join(out, 'crust.png'))
    print(f'[faces] {out}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/roblox/faces')
