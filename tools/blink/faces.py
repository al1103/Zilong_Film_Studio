#!/usr/bin/env python3
"""faces.py OUT_DIR — face decals for the Blink family: the shared blocky set plus `blink`.

`blink` is the mechanic's own face: both eyes shut as two downward arcs and a small round mouth,
used for the few frames around every blink (docs/blink.md). Everything else comes from
tools/blocky/faces.py so both channels draw faces the same way.
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'blocky'))
import faces as blocky  # noqa: E402


def blink(d):
    for cx in (188, 324):
        d.arc([cx - 36, 205, cx + 36, 265], 20, 160, fill=blocky.INK, width=16)   # shut lids
        for k in (-26, 0, 26):                                                     # lashes
            d.line([(cx + k, 262), (cx + k * 1.3, 286)], fill=blocky.INK, width=8)
    blocky.brows(d, 6, y=170)
    d.ellipse([238, 318, 274, 354], fill=blocky.INK)


def main(out):
    blocky.main(out)
    im = Image.new('RGBA', (blocky.S, blocky.S), (0, 0, 0, 0))
    blink(ImageDraw.Draw(im))
    im.save(os.path.join(out, 'blink.png'))
    print(f'[blink-faces] {out}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/blink/faces')
