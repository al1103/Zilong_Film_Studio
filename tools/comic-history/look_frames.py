#!/usr/bin/env python3
"""look_frames.py — measures the preview frames for tools/review-look.mjs.

Usage: python3 tools/comic-history/look_frames.py BRIEF.json PREVIEW_DIR
Reads PREVIEW_DIR/shot-NN.png (habit.py --preview) and prints JSON:
  {"shots": [{"shot": 1, "luma": 92.1, "small": ".../small-01.jpg"}, ...],
   "changes": [{"shot": 21, "against": 2, "diff": 18.4}, ...],
   "sheet": ".../sheet.jpg"}
"diff" is the mean absolute pixel difference (0-255) between a day-100 body3d
shot and the same set's earliest shot, both cut to the middle band so the
words and the HUD don't count: a change that shows needs a clear difference.
small-NN.jpg (540 px wide) is what the reviewer agent sees; sheet.jpg puts
every shot side by side with its number for a person to look over.
"""
import json
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat


def main(brief_path, folder):
    shots = json.load(open(brief_path))['habit']['shots']
    out = {'shots': [], 'changes': []}
    images = []
    for k, shot in enumerate(shots):
        path = os.path.join(folder, f'shot-{k + 1:02d}.png')
        img = Image.open(path).convert('RGB')
        luma = ImageStat.Stat(img.convert('L')).mean[0]
        small = img.resize((540, 960))
        small_path = os.path.join(folder, f'small-{k + 1:02d}.jpg')
        small.save(small_path, quality=82)
        images.append(small)
        out['shots'].append({'shot': k + 1, 'luma': round(luma, 1), 'small': small_path})

    def band(img):
        w, h = img.size
        return img.crop((0, int(0.42 * h), w, int(0.80 * h))).convert('L')

    first = {}
    for k, shot in enumerate(shots):
        if shot.get('scene') != 'body3d':
            continue
        key = shot.get('set')
        if key not in first:
            first[key] = k
            continue
        if shot.get('change') and (shot.get('morph') or float(shot.get('state', 0)) >= 0.8):
            a, b = band(images[first[key]]), band(images[k])
            diff = ImageStat.Stat(ImageChops.difference(a, b)).mean[0]
            out['changes'].append({'shot': k + 1, 'against': first[key] + 1, 'diff': round(diff, 1)})

    cols = 6
    rows = (len(images) + cols - 1) // cols
    tw, th = 270, 480
    sheet = Image.new('RGB', (cols * tw, rows * (th + 28)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for k, img in enumerate(images):
        x, y = (k % cols) * tw, (k // cols) * (th + 28)
        sheet.paste(img.resize((tw, th)), (x, y + 28))
        d.text((x + 6, y + 6), f'{k + 1}. {shots[k].get("text", "")}', fill=(255, 255, 255))
    out['sheet'] = os.path.join(folder, 'sheet.jpg')
    sheet.save(out['sheet'], quality=85)
    print(json.dumps(out))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
