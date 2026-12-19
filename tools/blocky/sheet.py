#!/usr/bin/env python3
"""sheet.py TIMELINE PREVIEW_DIR OUT.jpg — the look sheet sent for approval before a full render.

One tile per shot (shot-NN.png from --preview), labelled with its number, time, speaker and the
`see` line, so the owner can check every image against the script in one picture.
"""
import json
import os
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'comic-history', 'fonts', 'Inter-Black.otf')


def main(tl_path, prev, out, cols=None):
    tl = json.load(open(tl_path))
    shots = tl['shots']
    w, h = tl.get('size', [1080, 1920])
    vertical = h > w
    tw = 240 if vertical else 400
    th = round(tw * h / w)
    cols = cols or (9 if vertical else 5)
    cap = 74
    rows = -(-len(shots) // cols)
    sheet = Image.new('RGB', (cols * tw, rows * (th + cap)), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    f1 = ImageFont.truetype(FONT, 15)
    f2 = ImageFont.truetype(FONT, 11)
    lines = {l['n']: l for l in tl['lines']}
    for i, s in enumerate(shots):
        x, y = (i % cols) * tw, (i // cols) * (th + cap)
        p = os.path.join(prev, f'shot-{i + 1:02d}.png')
        if os.path.exists(p):
            sheet.paste(Image.open(p).convert('RGB').resize((tw, th)), (x, y))
        who = lines.get(s['line'], {}).get('who') or ''
        d.text((x + 6, y + th + 4), f"{i + 1}  {s['start']:.1f}s  {who}", font=f1, fill=(255, 214, 60))
        for k, ln in enumerate(textwrap.wrap(s.get('see', ''), 44 if not vertical else 30)[:4]):
            d.text((x + 6, y + th + 24 + k * 12), ln, font=f2, fill=(230, 230, 230))
    sheet.save(out, quality=86)
    print(f'[sheet] {out}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
