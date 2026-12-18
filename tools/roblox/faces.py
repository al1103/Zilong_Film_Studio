#!/usr/bin/env python3
"""faces.py OUT_DIR — draw the blocky runner's face decals (original, made in code).

Writes determined.png, scared.png and happy.png: 512x512, transparent, black marks only,
so the same files work as a Blender decal and as a Roblox Decal on the head's front face.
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


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, fn in (('determined', determined), ('scared', scared), ('happy', happy)):
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im))
        im.save(os.path.join(out, f'{name}.png'))
    print(f'[faces] {out}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/roblox/faces')
