"""props.py — everyday objects drawn in code for the kinetic look's explainer lane
(docs/explainer.md): the "object in hand" and the containers that stand for an
invisible idea. Each function returns an RGBA sprite drawn at twice the size and
scaled down, so edges stay smooth. Flat fills, a thick ink outline and a hard
drop shadow, like the kinetic cards. No images or fonts from outside the repo.

  phone(width, t, drift=0, truth=False)   a phone showing a little map and the
                                          blue "you are here" dot (drift slides
                                          the dot off along the road; truth
                                          marks where it should be)
  pedometer(width, t, value, goal, unit)  a phone whose screen is a step counter:
                                          the count, a ring filling to the goal,
                                          two footprints that take turns
  satellite(width, t)                     a body with two solar panels and a dish
  clock(radius, t, rate=1, accent=None)   a wall clock whose second hand sweeps
  earth(width)                            the top of the globe, for a horizon
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'Inter-Black.otf')

INK = (20, 20, 30)
WHITE = (255, 255, 255)
SCREEN = (238, 234, 222)
ROAD = (255, 255, 255)
PARK = (150, 214, 150)
WATER = (120, 180, 240)
DOT = (42, 110, 240)
RED = (235, 64, 64)
GOLD = (255, 190, 60)
PANEL = (52, 96, 200)
K = 2                                           # supersampling


def _canvas(w, h):
    img = Image.new('RGBA', (int(w * K), int(h * K)), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _done(img):
    return img.resize((max(1, img.width // K), max(1, img.height // K)), Image.LANCZOS)


def phone(width, t, drift=0.0, truth=False):
    w = width * K
    h = w * 1.92
    pad = 16 * K
    img, d = _canvas(width + 32, width * 1.92 + 32)
    d.rounded_rectangle((pad + 12 * K, pad + 12 * K, pad + w + 12 * K, pad + h + 12 * K), int(w * 0.16), fill=(0, 0, 0, 120))
    d.rounded_rectangle((pad, pad, pad + w, pad + h), int(w * 0.16), fill=INK)
    m = w * 0.065
    x0, y0, x1, y1 = pad + m, pad + h * 0.06, pad + w - m, pad + h * 0.94
    d.rounded_rectangle((x0, y0, x1, y1), int(w * 0.09), fill=SCREEN)
    sw, sh = x1 - x0, y1 - y0
    # a little map: a park, a river and three roads
    d.rounded_rectangle((x0 + sw * 0.08, y0 + sh * 0.08, x0 + sw * 0.46, y0 + sh * 0.30), int(sw * 0.05), fill=PARK)
    river = [(x0 + sw * f, y0 + sh * (0.70 + 0.07 * math.sin(f * 6))) for f in [i / 20 for i in range(21)]]
    d.line(river, fill=WATER, width=int(sw * 0.07), joint='curve')
    d.line((x0, y0 + sh * 0.44, x1, y0 + sh * 0.40), fill=ROAD, width=int(sw * 0.07))
    d.line((x0 + sw * 0.62, y0, x0 + sw * 0.56, y1), fill=ROAD, width=int(sw * 0.07))
    d.line((x0 + sw * 0.05, y1 - sh * 0.02, x1 - sw * 0.02, y0 + sh * 0.05), fill=ROAD, width=int(sw * 0.05))
    d.rounded_rectangle((pad + w * 0.38, pad + h * 0.018, pad + w * 0.62, pad + h * 0.042), int(w * 0.03), fill=(60, 60, 75))
    cx, cy = x0 + sw * 0.59, y0 + sh * 0.42                   # where the roads cross: you are here
    if truth and drift > 0.02:                                  # the right spot, marked
        r = sw * 0.07
        d.line((cx - r, cy - r, cx + r, cy + r), fill=RED, width=int(sw * 0.04))
        d.line((cx - r, cy + r, cx + r, cy - r), fill=RED, width=int(sw * 0.04))
    dx, dy = cx + drift * sw * 0.55, cy - drift * sh * 0.30    # off along the diagonal road
    dx, dy = min(dx, x1 - sw * 0.1), max(dy, y0 + sh * 0.08)
    ph = (t % 1.4) / 1.4
    rr = sw * (0.08 + 0.22 * ph)
    d.ellipse((dx - rr, dy - rr, dx + rr, dy + rr), outline=DOT + (int(200 * (1 - ph)),), width=int(sw * 0.02))
    r = sw * 0.085
    d.ellipse((dx - r * 1.35, dy - r * 1.35, dx + r * 1.35, dy + r * 1.35), fill=WHITE)
    d.ellipse((dx - r, dy - r, dx + r, dy + r), fill=DOT)
    return _done(img)


def pedometer(width, t, value, goal=10000, unit='steps'):
    w = width * K
    h = w * 1.92
    pad = 16 * K
    img, d = _canvas(width + 32, width * 1.92 + 32)
    d.rounded_rectangle((pad + 12 * K, pad + 12 * K, pad + w + 12 * K, pad + h + 12 * K), int(w * 0.16), fill=(0, 0, 0, 120))
    d.rounded_rectangle((pad, pad, pad + w, pad + h), int(w * 0.16), fill=INK)
    m = w * 0.065
    x0, y0, x1, y1 = pad + m, pad + h * 0.06, pad + w - m, pad + h * 0.94
    d.rounded_rectangle((x0, y0, x1, y1), int(w * 0.09), fill=(30, 32, 46))
    d.rounded_rectangle((pad + w * 0.38, pad + h * 0.018, pad + w * 0.62, pad + h * 0.042), int(w * 0.03), fill=(60, 60, 75))
    sw, sh = x1 - x0, y1 - y0
    cx, cy, r = x0 + sw / 2, y0 + sh * 0.36, sw * 0.38
    ring = int(sw * 0.075)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(70, 72, 92), width=ring)
    frac = max(0.0, min(1.0, value / goal)) if goal else 0
    if frac > 0:
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * frac, fill=GOLD if frac >= 1 else (90, 220, 255), width=ring)
    text = f'{int(value):,}'
    size = int(sw * 0.24)
    f = ImageFont.truetype(FONT, size)
    while f.getlength(text) > r * 1.55 and size > 10:
        size -= 2
        f = ImageFont.truetype(FONT, size)
    d.text((cx, cy), text, font=f, fill=WHITE, anchor='mm')
    fu = ImageFont.truetype(FONT, int(sw * 0.1))
    d.text((cx, cy + r + sh * 0.09), unit.upper(), font=fu, fill=(150, 152, 170), anchor='mm')
    # two footprints, taking turns
    for k, side in enumerate((-1, 1)):
        on = int(t * 2.4) % 2 == k
        fx, fy = cx + side * sw * 0.16, y0 + sh * (0.83 if side < 0 else 0.76)
        col = WHITE if on else (90, 92, 110)
        d.ellipse((fx - sw * 0.07, fy - sh * 0.065, fx + sw * 0.07, fy + sh * 0.05), fill=col)
        for j in range(4):
            tx = fx - sw * 0.06 + j * sw * 0.04
            d.ellipse((tx - sw * 0.017, fy - sh * 0.1, tx + sw * 0.017, fy - sh * 0.075), fill=col)
    return _done(img)


def satellite(width, t):
    w = width * K
    h = w * 0.62
    img, d = _canvas(width + 24, width * 0.62 + 24)
    p = 12 * K
    bw, bh = w * 0.26, h * 0.46
    bx0, by0 = p + (w - bw) / 2, p + h * 0.12
    pw, ph = w * 0.34, h * 0.30
    py0 = by0 + bh / 2 - ph / 2
    for x0 in (p, p + w - pw):                                  # solar panels with their cells
        d.rectangle((x0 + 6 * K, py0 + 6 * K, x0 + pw + 6 * K, py0 + ph + 6 * K), fill=(0, 0, 0, 110))
        d.rectangle((x0, py0, x0 + pw, py0 + ph), fill=PANEL, outline=INK, width=int(4 * K))
        for k in range(1, 4):
            xx = x0 + pw * k / 4
            d.line((xx, py0 + 3 * K, xx, py0 + ph - 3 * K), fill=(150, 180, 255), width=int(2 * K))
        d.line((x0 + 3 * K, py0 + ph / 2, x0 + pw - 3 * K, py0 + ph / 2), fill=(150, 180, 255), width=int(2 * K))
    d.line((p + pw, py0 + ph / 2, bx0, py0 + ph / 2), fill=INK, width=int(5 * K))
    d.line((bx0 + bw, py0 + ph / 2, p + w - pw, py0 + ph / 2), fill=INK, width=int(5 * K))
    d.rectangle((bx0 + 8 * K, by0 + 8 * K, bx0 + bw + 8 * K, by0 + bh + 8 * K), fill=(0, 0, 0, 120))
    d.rectangle((bx0, by0, bx0 + bw, by0 + bh), fill=GOLD, outline=INK, width=int(5 * K))
    d.line((bx0 + bw * 0.2, by0 + bh * 0.35, bx0 + bw * 0.8, by0 + bh * 0.35), fill=(200, 140, 30), width=int(3 * K))
    dish = (bx0 + bw * 0.12, by0 + bh * 0.95, bx0 + bw * 0.88, by0 + bh * 1.45)
    d.chord(dish, 0, 180, fill=WHITE, outline=INK, width=int(4 * K))
    blink = 1 if (t * 2) % 1 < 0.5 else 0                       # a light that blinks while it talks
    lr = bw * 0.09
    lx, ly = bx0 + bw * 0.5, by0 + bh * 0.68
    d.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=(255, 80, 80) if blink else (120, 40, 40))
    return _done(img)


def clock(radius, t, rate=1.0, accent=None):
    r = radius * K
    img, d = _canvas(radius * 2 + 24, radius * 2 + 24)
    c = 12 * K + r
    d.ellipse((c - r + 10 * K, c - r + 10 * K, c + r + 10 * K, c + r + 10 * K), fill=(0, 0, 0, 110))
    d.ellipse((c - r, c - r, c + r, c + r), fill=WHITE, outline=accent or INK, width=int(r * 0.1))
    for k in range(12):
        a = k * math.pi / 6
        r0 = r * (0.70 if k % 3 == 0 else 0.78)
        d.line((c + r0 * math.sin(a), c - r0 * math.cos(a), c + r * 0.84 * math.sin(a), c - r * 0.84 * math.cos(a)),
               fill=INK, width=int(r * (0.06 if k % 3 == 0 else 0.03)))
    sec = t * rate * 2 * math.pi / 3.0                          # one sweep every three seconds, so it reads as time passing
    mins = 0.8 + sec / 60
    for a, ln, wd, col in ((mins / 12 * 5, 0.42, 0.08, INK), (mins, 0.62, 0.055, INK), (sec, 0.72, 0.025, accent or RED)):
        d.line((c, c, c + r * ln * math.sin(a), c - r * ln * math.cos(a)), fill=col, width=max(2, int(r * wd)))
    d.ellipse((c - r * 0.07, c - r * 0.07, c + r * 0.07, c + r * 0.07), fill=INK)
    return _done(img)


def earth(width):
    w = width * K
    h = w * 0.34
    img, d = _canvas(width, width * 0.34)
    R = w * 1.1
    cx, cy = w / 2, R * 1.0 + h * 0.12                          # a cap of a big globe
    d.ellipse((cx - R - 10 * K, cy - R - 10 * K, cx + R + 10 * K, cy + R + 10 * K), fill=(160, 210, 255, 90))
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(40, 110, 220), outline=WHITE, width=int(6 * K))
    for x, y, a, b in ((0.18, 0.55, 0.20, 0.30), (0.55, 0.42, 0.26, 0.25), (0.82, 0.70, 0.16, 0.30)):
        d.ellipse((w * (x - a / 2), h * y, w * (x + a / 2), h * (y + b * 2)), fill=(70, 180, 110))
    return _done(img)
