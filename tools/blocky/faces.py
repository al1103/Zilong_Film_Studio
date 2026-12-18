#!/usr/bin/env python3
"""faces.py OUT_DIR — face decals for the town cast (original, made in code).

One 512x512 transparent PNG per expression, black marks only, used on the front of every blocky
head: calm, happy, shock, scared, angry, sad, sleepy, cry, sly, blush, sweat. Expressions change by swapping the
decal (no face rig), big ones only at turning points.
"""
import os
import sys

from PIL import Image, ImageDraw

S = 512
INK = (24, 20, 22, 255)
WHITE = (255, 255, 255, 255)
BLUSH = (255, 120, 120, 110)
TEAR = (80, 170, 255, 230)


def eyes(d, w=30, h=44, y=235, gap=68, shine=True):
    for cx in (256 - gap, 256 + gap):
        d.ellipse([cx - w, y - h, cx + w, y + h], fill=INK)
        if shine:
            r = w * 0.38
            d.ellipse([cx - r - w * 0.25, y - h * 0.5 - r, cx + r - w * 0.25, y - h * 0.5 + r], fill=WHITE)


def brows(d, tilt=0, y=160, gap=68, w=22):
    """tilt > 0: angry (inner ends down), tilt < 0: worried (inner ends up)."""
    for side in (-1, 1):
        cx = 256 + side * gap
        inner = (cx - side * 42, y + tilt)
        outer = (cx + side * 42, y - tilt)
        d.line([inner, outer], fill=INK, width=w)


def blush(d):
    for cx in (256 - 120, 256 + 120):
        d.ellipse([cx - 34, 300, cx + 34, 330], fill=BLUSH)


def calm(d):
    eyes(d)
    brows(d, 0)
    d.arc([206, 290, 306, 350], 20, 160, fill=INK, width=18)


def happy(d):
    for cx in (188, 324):
        d.arc([cx - 36, 200, cx + 36, 270], 200, 340, fill=INK, width=20)
    brows(d, -4, y=150)
    d.chord([186, 280, 326, 400], 0, 180, fill=INK)
    d.chord([216, 340, 296, 398], 0, 180, fill=(220, 90, 90, 255))
    blush(d)


def shock(d):
    eyes(d, 36, 52)
    brows(d, -14, y=140)
    d.ellipse([222, 305, 290, 395], fill=INK)


def scared(d):
    eyes(d, 30, 46)
    brows(d, -22, y=150)
    d.line([(196, 350), (226, 335), (256, 350), (286, 335), (316, 350)], fill=INK, width=16, joint='curve')


def angry(d):
    eyes(d, 30, 36, y=245)
    brows(d, 24, y=170, w=26)
    d.arc([206, 330, 306, 390], 200, 340, fill=INK, width=18)


def sad(d):
    eyes(d, 28, 38, y=245)
    brows(d, -20, y=165)
    d.arc([206, 340, 306, 400], 200, 340, fill=INK, width=16)


def sleepy(d):
    for cx in (188, 324):
        d.line([(cx - 34, 245), (cx + 34, 245)], fill=INK, width=16)
    d.ellipse([240, 330, 272, 362], fill=INK)
    d.text((372, 120), 'z', fill=INK)


def cry(d):
    sad(d)
    for cx in (188, 324):
        d.polygon([(cx - 12, 290), (cx + 12, 290), (cx + 18, 420), (cx - 18, 420)], fill=TEAR)


def sly(d):
    for cx in (188, 324):                                   # half-shut eyes looking aside
        d.chord([cx - 30, 205, cx + 30, 275], 0, 180, fill=INK)
        d.line([(cx - 36, 238), (cx + 36, 238)], fill=INK, width=12)
    brows(d, 10, y=172)
    d.line([(212, 340), (262, 352), (304, 326)], fill=INK, width=16, joint='curve')


def blush_face(d):
    for cx in (188, 324):
        d.arc([cx - 30, 215, cx + 30, 265], 200, 340, fill=INK, width=16)
    brows(d, -8, y=160)
    d.arc([226, 320, 286, 360], 20, 160, fill=INK, width=14)
    for cx in (256 - 120, 256 + 120):                       # big blush + 3 hatch lines
        d.ellipse([cx - 46, 290, cx + 46, 340], fill=(255, 110, 120, 170))
        for k in (-22, 0, 22):
            d.line([(cx + k - 8, 300), (cx + k + 8, 330)], fill=(210, 60, 80, 220), width=6)


def sweat(d):
    eyes(d, 28, 40)
    brows(d, -12, y=150)
    d.line([(206, 345), (306, 345)], fill=INK, width=16)    # flat nervous mouth
    d.polygon([(392, 120), (372, 175), (392, 195), (412, 175)], fill=TEAR)


EXPRESSIONS = {'calm': calm, 'happy': happy, 'shock': shock, 'scared': scared, 'angry': angry,
               'sad': sad, 'sleepy': sleepy, 'cry': cry,
               'sly': sly, 'blush': blush_face, 'sweat': sweat}


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, fn in EXPRESSIONS.items():
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im))
        im.save(os.path.join(out, f'{name}.png'))
    print(f'[blocky-faces] {out}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/town/faces')
