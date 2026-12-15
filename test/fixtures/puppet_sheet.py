#!/usr/bin/env python3
"""A plain test sheet for the puppet tests: flat shapes on chroma green in the
layout tools/comic-history/sheets.py asks for. It exists to test keying, cutting
and rigging only; films never use code-drawn puppets (STYLE.md section 7).
Usage: python3 test/fixtures/puppet_sheet.py OUT.png [--green 00B140] [--open-hat]
--open-hat draws an open-faced helmet (dome, dark lining, cheek guards) instead of a cap."""
import sys

from PIL import Image, ImageDraw

out = sys.argv[1]
green = '#' + (sys.argv[sys.argv.index('--green') + 1] if '--green' in sys.argv else '00FF00')
img = Image.new('RGB', (1024, 1024), green)
d = ImageDraw.Draw(img)
INK, SKIN, COAT, BOOT, HAT = (43, 34, 25), (236, 196, 160), (110, 147, 214), (70, 52, 40), (160, 60, 50)
for i, x in enumerate([150, 385, 620, 855]):
    d.ellipse((x - 92, 60, x + 92, 244), fill=SKIN, outline=INK, width=5)
    d.ellipse((x - 45, 130, x - 25, 150), fill=INK)
    d.ellipse((x + 25, 130, x + 45, 150), fill=INK)
    mouth = [(x - 30, 195, x + 30, 205), (x - 30, 190, x + 30, 215), (x - 35, 180, x + 35, 215), (x - 15, 185, x + 15, 220)][i]
    d.rectangle(mouth, fill=INK)
if '--open-hat' in sys.argv:
    METAL, LINING = (190, 190, 200), (45, 40, 40)
    d.rectangle((170, 450, 225, 525), fill=METAL, outline=INK, width=5)
    d.rectangle((315, 450, 370, 525), fill=METAL, outline=INK, width=5)
    d.rectangle((170, 425, 370, 462), fill=LINING, outline=INK, width=5)
    d.chord((170, 330, 370, 520), 180, 360, fill=METAL, outline=INK, width=5)
else:
    d.polygon([(170, 470), (370, 470), (330, 390), (210, 390)], fill=HAT, outline=INK, width=5)
d.rounded_rectangle((600, 320, 820, 610), 40, fill=COAT, outline=INK, width=5)
d.rounded_rectangle((180, 700, 250, 900), 25, fill=COAT, outline=INK, width=5)
d.rounded_rectangle((470, 690, 530, 880), 22, fill=COAT, outline=INK, width=5)
d.ellipse((462, 850, 538, 930), fill=SKIN, outline=INK, width=5)
d.rounded_rectangle((740, 660, 820, 900), 20, fill=(90, 80, 70), outline=INK, width=5)
d.rounded_rectangle((730, 880, 870, 950), 18, fill=BOOT, outline=INK, width=5)
img.save(out)
