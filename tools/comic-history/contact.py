#!/usr/bin/env python3
"""contact.py — one PNG with every Nth frame of a render, to check a film at a glance.

Usage: python3 tools/comic-history/contact.py FRAMES_DIR OUT.png [--every 30] [--cols 10]
"""
import os
import sys

from PIL import Image


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if len(args) < 2:
        print(__doc__)
        return 2

    def opt(name, default):
        return int(argv[argv.index(name) + 1]) if name in argv else default
    every, cols = opt('--every', 30), opt('--cols', 10)
    frames_dir, out = args[0], args[1]
    files = sorted(f for f in os.listdir(frames_dir) if f.endswith('.png'))[::every]
    if not files:
        print(f'[contact] no frames in {frames_dir}', file=sys.stderr)
        return 1
    first = Image.open(os.path.join(frames_dir, files[0]))
    w = 216
    h = round(first.height * w / first.width)
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w, rows * h), 'white')
    for i, f in enumerate(files):
        img = Image.open(os.path.join(frames_dir, f)).convert('RGB').resize((w, h))
        sheet.paste(img, ((i % cols) * w, (i // cols) * h))
    sheet.save(out)
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
