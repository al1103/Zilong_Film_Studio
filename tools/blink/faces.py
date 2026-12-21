#!/usr/bin/env python3
"""faces.py OUT_DIR — face decals for the Blink family: the shared blocky set plus `blink`.

`yawn` (eyes squeezed, mouth a tall open oval) is for the contagious yawns of the night chapters.
`squint` (narrow slits, brows down, mouth pressed flat) is for peering at something far, small or blurry.
`happy-open` (big smile, eyes wide open with their shine) is `happy` for lines about open eyes: `happy` draws its
eyes as closed arcs, which reads as a blink here.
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


RED = (225, 60, 60, 255)


def strain(d):
    """Fighting the blink: eyes forced wide, red veins, a tear on each side."""
    for cx in (188, 324):
        d.ellipse([cx - 44, 175, cx + 44, 285], fill=blocky.WHITE, outline=blocky.INK, width=10)
        d.ellipse([cx - 14, 214, cx + 14, 246], fill=blocky.INK)
        for a, b in (((cx - 40, 220), (cx - 20, 228)), ((cx + 40, 236), (cx + 20, 230)),
                     ((cx - 34, 252), (cx - 16, 244))):
            d.line([a, b], fill=RED, width=5)
        d.ellipse([cx + 30, 280, cx + 52, 318], fill=blocky.TEAR)
    blocky.brows(d, -16, y=138)
    d.rectangle([214, 330, 298, 350], fill=blocky.INK)       # gritted mouth
    for x in (235, 256, 277):
        d.line([(x, 330), (x, 350)], fill=blocky.WHITE, width=4)


def droop(d):
    """Losing the fight: lids half down, eyes still open underneath."""
    for cx in (188, 324):
        d.ellipse([cx - 32, 215, cx + 32, 275], fill=blocky.INK)
        d.rectangle([cx - 40, 190, cx + 40, 240], fill=(0, 0, 0, 0))
        d.line([(cx - 40, 240), (cx + 40, 240)], fill=blocky.INK, width=12)
        d.ellipse([cx + 26, 282, cx + 44, 312], fill=blocky.TEAR)
    blocky.brows(d, 4, y=185)
    d.arc([226, 320, 286, 360], 200, 340, fill=blocky.INK, width=12)


def shout(d):
    """Dad's warning: brows up, eyes wide, mouth a big open shout."""
    blocky.eyes(d, 30, 40, y=225)
    blocky.brows(d, -12, y=145)
    d.rounded_rectangle([200, 300, 312, 410], radius=40, fill=blocky.INK)
    d.rectangle([218, 300, 294, 322], fill=blocky.WHITE)


def yawn(d):
    """A big yawn: eyes squeezed into tight arcs with a tear in the corner, brows up, mouth a tall open oval."""
    for cx in (188, 324):
        d.arc([cx - 38, 200, cx + 38, 250], 200, 340, fill=blocky.INK, width=14)    # squeezed lids, curved up
        d.ellipse([cx + (30 if cx > 256 else -50), 238, cx + (50 if cx > 256 else -30), 270], fill=blocky.TEAR)
    blocky.brows(d, -10, y=160)
    d.ellipse([214, 282, 298, 430], fill=blocky.INK)                                 # wide open mouth
    d.ellipse([234, 372, 278, 418], fill=(230, 110, 120, 255))                       # tongue


def squint(d):
    """Peering hard at something far or small: eyes narrowed to slits under heavy lids, brows pulled down and
    together, mouth pressed flat. Not shut (that is `blink`) and not sleepy: the pupils still show."""
    for cx in (188, 324):
        d.ellipse([cx - 30, 222, cx + 30, 246], fill=blocky.INK)                         # the narrow eye
        d.ellipse([cx - 9, 226, cx + 3, 236], fill=blocky.WHITE)                         # glint: still looking
        d.line([(cx - 44, 218), (cx + 44, 214)], fill=blocky.INK, width=12)              # upper lid pressed down
        d.line([(cx - 36, 254), (cx + 36, 252)], fill=blocky.INK, width=7)               # lower lid pushed up
    blocky.brows(d, 10, y=186)
    d.line([(228, 340), (288, 334)], fill=blocky.INK, width=11)                         # mouth pressed flat, a bit askew


def happy_open(d):
    """A big smile with the eyes wide open (shining pupils), brows up, blushing cheeks. `happy` draws its eyes
    as closed arcs, which reads as a blink in a channel about blinking: use this when the eyes must read open."""
    blocky.eyes(d, 30, 42, y=228)                                                       # open, with the shine
    blocky.brows(d, -6, y=148)
    d.chord([186, 290, 326, 410], 0, 180, fill=blocky.INK)                             # open smile
    d.chord([216, 350, 296, 408], 0, 180, fill=(220, 90, 90, 255))                     # tongue
    blocky.blush(d)


def main(out):
    blocky.main(out)
    for name, fn in (('blink', blink), ('strain', strain), ('droop', droop), ('shout', shout), ('yawn', yawn),
                     ('squint', squint), ('happy-open', happy_open)):
        im = Image.new('RGBA', (blocky.S, blocky.S), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im))
        im.save(os.path.join(out, name + '.png'))
    print(f'[blink-faces] {out}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/blink/faces')
