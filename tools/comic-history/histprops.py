#!/usr/bin/env python3
"""histprops.py — the history lane's sets and close-up objects, drawn in code.

The owner (Dec 18): "mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem".
A history Short leaves the map for real places and things: a wall, ships, a camp,
one person living the consequence, a letter, a coin, a cannonball, a clock.

Two kinds, both flat fills with a thick ink outline like the rest of the comic page:

  setpiece(d, kind, x, y, w, h, line, rng, colour)
      drawn into a scene panel (render.py build_scene), feet at (x, y), w and h in
      panel px. Kinds: wall, tower, ship, boat, tent, house, ice, sea, chain, logs,
      cannon, sun, moon, fire, hill-town; and (Dec 18, batch 1) stakes / stakes-hidden
      (a stake field in a river bed at low tide / under the high tide), elephant /
      elephant-trumpet / elephant-back (a war elephant standing, trumpeting, backing off;
      never hurt), camel, altars (a receding row of twelve plain stone altars), parasol
      (a royal parasol with a small bird on top), scale / scale-light (a balance: one gold
      pile against 25 / 22 silver coins), headframe (a mine winding tower), chimney (a
      works chimney with smoke), mountains (a range of snow-capped peaks). A trailing "-r" on elephant or camel faces it right.
  object_card(kind, text, size, seed, colour)
      a close-up paper object for a "prop" event, size = its width in screen px.
      Kinds: letter, coin, cannonball, calendar, clock, hourglass, crate, key.

No flags, badges, religious or political symbols, no real faces: colours come from
the side colours in the brief, writing is the brief's own short text.
"""
import math

from PIL import Image, ImageDraw, ImageFont
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INK = (43, 34, 25)
STONE = (196, 184, 160)
WOOD = (150, 108, 70)
SAIL = (240, 232, 212)
SEA = (128, 176, 196)
ICE = (226, 238, 244)
CLOTH = (214, 196, 156)
GOLD = (222, 180, 74)
IRON = (70, 70, 78)
FIRE = (236, 134, 52)
PAPER = (246, 238, 214)
SILVER = (204, 208, 214)
HIDE = (150, 146, 150)                              # elephant grey
CAMEL = (196, 156, 104)
MUD = (122, 98, 70)
SETPIECES = ('wall', 'tower', 'ship', 'boat', 'tent', 'house', 'ice', 'sea', 'chain', 'logs',
             'cannon', 'sun', 'moon', 'fire', 'hill-town',
             'stakes', 'stakes-hidden', 'elephant', 'elephant-trumpet', 'elephant-back', 'camel',
             'altars', 'parasol', 'scale', 'scale-light', 'headframe', 'chimney', 'mountains',
             'volcano', 'corn', 'corn-snow', 'snowfall', 'globe', 'globe-ball', 'caravel', 'wall-calendar', 'almanac',
             'sign', 'slate', 'poster', 'form', 'survey-line', 'tripod', 'tripod-down', 'wall-map', 'scale-land',
             'pines', 'forest', 'adit', 'ore-cart', 'musket-stack', 'yurt', 'yurt-frame', 'reeds', 'spring', 'birds',
             'riders', 'riders-many-r', 'caravel-l', 'survey-row', 'scroll-cushion', 'candles', 'papers', 'ox-cart', 'chart', 'chart-table',
             'archive-box', 'sundial', 'clock-face', 'bed', 'banner-torn', 'painting', 'books', 'ledger', 'barrel')
TEXTS = {'wall-calendar': 'September 1752/1-2,14-30', 'almanac': '1751/March 25/to December 31', 'sign': 'TOLEDO',
         'slate': 'OATS/BREAD/FLOUR', 'poster': 'FAIR/Michaelmas', 'form': 'Tax year/ends 5 April',
         'archive-box': 'TREATY/1494', 'banner-torn': 'Give us our/eleven days'}
OBJECTS = ('letter', 'coin', 'cannonball', 'calendar', 'clock', 'hourglass', 'crate', 'key')
K = 2


def _shade(c, k):
    return tuple(max(0, min(255, int(v * (1 - k)))) for v in c)


def _font(size, name='OldStandard-Bold.ttf'):
    path = os.path.join(HERE, 'fonts', name)
    try:
        return ImageFont.truetype(path, int(size))
    except OSError:
        return ImageFont.load_default()


# ------------------------------------------------------------------ sets in a scene
def setpiece(d, kind, x, y, w, h, line, rng, colour=None, text=''):
    """Draw one set piece with its base at (x, y). Unknown kinds draw nothing and return False.
    text: the words on a sign, slate, poster, form, wall calendar, almanac, archive box or banner."""
    col = tuple(colour) if colour else None
    if kind == 'wall':                              # a city wall with battlements and stone courses
        top = y - h
        d.rectangle((x - w / 2, top, x + w / 2, y), fill=col or STONE, outline=INK, width=line)
        merlon = max(8.0, w / 14)
        k = 0
        mx = x - w / 2
        while mx < x + w / 2 - 1:
            if k % 2 == 0:
                d.rectangle((mx, top - merlon * 0.8, min(mx + merlon, x + w / 2), top), fill=col or STONE, outline=INK, width=line)
            mx += merlon
            k += 1
        rows = 5
        for r in range(1, rows):
            yy = top + h * r / rows
            d.line([(x - w / 2, yy), (x + w / 2, yy)], fill=_shade(col or STONE, 0.25), width=max(1, line // 2))
            off = (r % 2) * w / 16
            bx = x - w / 2 + off
            while bx < x + w / 2:
                d.line([(bx, yy - h / rows), (bx, yy)], fill=_shade(col or STONE, 0.25), width=max(1, line // 2))
                bx += w / 8
        return True
    if kind == 'tower':
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=col or STONE, outline=INK, width=line)
        d.polygon([(x - w * 0.62, y - h), (x, y - h * 1.32), (x + w * 0.62, y - h)], fill=_shade(col or STONE, 0.3), outline=INK, width=line)
        d.rectangle((x - w * 0.12, y - h * 0.7, x + w * 0.12, y - h * 0.5), fill=INK)
        return True
    if kind in ('ship', 'boat'):                   # hull in the side's colour, one or two sails
        hull = col or WOOD
        hh = h * (0.28 if kind == 'ship' else 0.5)
        d.polygon([(x - w / 2, y - hh), (x + w / 2, y - hh), (x + w * 0.36, y), (x - w * 0.4, y)], fill=hull, outline=INK, width=line)
        d.line([(x - w / 2, y - hh), (x + w / 2, y - hh)], fill=INK, width=line)
        if kind == 'ship':
            for mx, s in ((x - w * 0.15, 1.0), (x + w * 0.18, 0.8)):
                top = y - hh - h * 0.72 * s
                d.line([(mx, y - hh), (mx, top)], fill=INK, width=line)
                d.polygon([(mx, top + h * 0.05), (mx + w * 0.2 * s, y - hh - h * 0.16), (mx, y - hh - h * 0.1)], fill=SAIL, outline=INK, width=line)
            for k in range(4):
                ox = x - w * 0.33 + k * w * 0.2
                d.ellipse((ox - 5, y - hh * 0.62 - 5, ox + 5, y - hh * 0.62 + 5), fill=INK)
        else:
            d.line([(x, y - hh), (x, y - h)], fill=INK, width=line)
            d.polygon([(x, y - h), (x + w * 0.3, y - hh - 4), (x, y - hh - 4)], fill=SAIL, outline=INK, width=line)
        return True
    if kind == 'tent':
        d.polygon([(x - w / 2, y), (x, y - h), (x + w / 2, y)], fill=col or CLOTH, outline=INK, width=line)
        d.polygon([(x - w * 0.1, y), (x, y - h * 0.55), (x + w * 0.1, y)], fill=_shade(col or CLOTH, 0.45), outline=INK, width=line)
        d.line([(x, y - h), (x, y - h * 1.15)], fill=INK, width=line)
        return True
    if kind == 'house':
        body = col or (222, 204, 170)
        d.rectangle((x - w / 2, y - h * 0.62, x + w / 2, y), fill=body, outline=INK, width=line)
        d.polygon([(x - w * 0.58, y - h * 0.62), (x, y - h), (x + w * 0.58, y - h * 0.62)], fill=(170, 92, 70), outline=INK, width=line)
        d.rectangle((x - w * 0.12, y - h * 0.34, x + w * 0.12, y), fill=WOOD, outline=INK, width=line)
        d.rectangle((x + w * 0.2, y - h * 0.5, x + w * 0.38, y - h * 0.34), fill=(250, 220, 120), outline=INK, width=max(1, line // 2))
        return True
    if kind == 'hill-town':                        # a row of small houses up a slope
        n = 6
        for k in range(n):
            hx = x - w / 2 + (k + 0.5) * w / n
            hy = y - h * 0.5 * (1 - abs(k - n / 2) / (n / 2))
            setpiece(d, 'house', hx, hy, w / n * 0.85, h * 0.4, max(1, line - 1), rng, colour)
        return True
    if kind == 'ice':                               # broken floes, flat white with blue edges
        for k in range(int(max(3, w / 120))):
            fx = x - w / 2 + rng.uniform(0, w)
            fw = rng.uniform(0.18, 0.32) * w
            fh = rng.uniform(0.35, 0.7) * h
            d.polygon([(fx, y - fh * 0.2), (fx + fw * 0.2, y - fh), (fx + fw * 0.8, y - fh * 0.9), (fx + fw, y - fh * 0.1),
                       (fx + fw * 0.6, y)], fill=ICE, outline=INK, width=line)
            d.line([(fx + fw * 0.2, y - fh), (fx + fw * 0.8, y - fh * 0.9)], fill=(150, 196, 220), width=line)
        return True
    if kind == 'sea':                               # a band of water with printed wave marks
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=col or SEA)
        for r in range(3):
            yy = y - h * (0.25 + 0.25 * r)
            wx = x - w / 2 + (r % 2) * 30
            while wx < x + w / 2:
                d.arc((wx, yy - 10, wx + 40, yy + 10), 200, 340, fill=_shade(col or SEA, 0.3), width=max(1, line // 2))
                wx += 70
        return True
    if kind == 'chain':                             # a harbour chain across the water, sagging a little
        link = min(max(14.0, h * 0.5), w / 8)
        n = max(4, int(w / (link * 0.8)))
        for k in range(n):
            u = (k + 0.5) / n
            cx = x - w / 2 + u * w
            cy = y - h + math.sin(math.pi * u) * h * 0.6
            if k % 2:
                d.ellipse((cx - link * 0.62, cy - link * 0.22, cx + link * 0.62, cy + link * 0.22), outline=IRON, width=line + 2)
            else:
                d.ellipse((cx - link * 0.6, cy - link * 0.36, cx + link * 0.6, cy + link * 0.36), outline=INK, width=line + 2)
                d.ellipse((cx - link * 0.6, cy - link * 0.36, cx + link * 0.6, cy + link * 0.36), outline=IRON, width=line)
        return True
    if kind == 'logs':                              # greased logs laid as rollers
        n = max(3, int(w / max(18.0, h * 1.4)))
        for k in range(n):
            lx = x - w / 2 + (k + 0.5) * w / n
            d.ellipse((lx - h * 0.5, y - h, lx + h * 0.5, y), fill=WOOD, outline=INK, width=line)
            d.ellipse((lx - h * 0.22, y - h * 0.72, lx + h * 0.22, y - h * 0.28), outline=_shade(WOOD, 0.35), width=max(1, line // 2))
        return True
    if kind == 'cannon':
        r = h * 0.3
        d.polygon([(x - w / 2, y - h * 0.55), (x + w / 2, y - h * 0.8), (x + w / 2, y - h * 0.45), (x - w / 2, y - h * 0.25)],
                  fill=col or IRON, outline=INK, width=line)
        d.ellipse((x - w * 0.25 - r, y - 2 * r, x - w * 0.25 + r, y), fill=WOOD, outline=INK, width=line)
        return True
    if kind in ('sun', 'moon'):
        r = min(w, h) / 2
        d.ellipse((x - r, y - 2 * r, x + r, y), fill=(250, 214, 110) if kind == 'sun' else (236, 232, 216), outline=INK, width=line)
        if kind == 'moon':
            d.ellipse((x - r * 0.3, y - 2 * r - r * 0.1, x + r * 1.4, y - r * 0.2), fill=tuple(colour) if colour else (40, 48, 74))
        return True
    if kind == 'fire':
        d.polygon([(x - w / 2, y), (x - w * 0.2, y - h * 0.7), (x, y - h * 0.4), (x + w * 0.15, y - h), (x + w / 2, y)], fill=FIRE, outline=INK, width=line)
        d.polygon([(x - w * 0.2, y), (x, y - h * 0.5), (x + w * 0.2, y)], fill=(250, 210, 90))
        for k in (-1, 1):
            d.line([(x - w * 0.5, y + 4), (x + w * 0.5 * k, y - 6 * k)], fill=WOOD, width=line + 2)
        return True
    return _extra(d, kind, x, y, w, h, line, rng, col, text)


def _mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def _stakes(d, x, y, w, h, line, rng, hidden):
    """Sharpened hardwood stakes driven into a river bed, leaning toward the sea (right).
    Low tide: mud and a thin strip of water, every tip in the air. High tide: the same
    stakes seen through the water, tips a hand below a surface with wave marks."""
    n = max(5, int(w / max(14.0, h * 0.32)))
    lean = 0.32                                    # run per rise: the tips point downstream
    wood = (112, 78, 50)
    water_top = y - h * (1.12 if hidden else 0.16)
    if not hidden:
        d.rectangle((x - w / 2, y - h * 0.3, x + w / 2, y), fill=MUD)
        for k in range(int(w / 40)):               # printed ripples in the mud
            mx = x - w / 2 + rng.uniform(0, w)
            d.arc((mx - 16, y - h * 0.26, mx + 16, y - h * 0.18), 200, 340, fill=_shade(MUD, 0.3), width=max(1, line // 2))
    stakes = []
    for k in range(n):
        u = (k + 0.5) / n
        bx = x - w / 2 + u * w + rng.uniform(-0.25, 0.25) * w / n
        sh = h * rng.uniform(0.78, 1.0) * (0.92 if hidden else 1.0)
        sw = max(6.0, w / n * 0.34)
        stakes.append((bx, sh, sw))
    if hidden:                                     # the water first, the stakes seen through it
        d.rectangle((x - w / 2, water_top, x + w / 2, y), fill=SEA)
    for bx, sh, sw in stakes:
        tip = (bx + sh * lean, y - sh)
        top_l = (bx + (sh - sw * 1.6) * lean - sw / 2, y - sh + sw * 1.6)
        top_r = (bx + (sh - sw * 1.6) * lean + sw / 2, y - sh + sw * 1.6)
        body = [(bx - sw / 2, y), top_l, tip, top_r, (bx + sw / 2, y)]
        if hidden:
            d.polygon(body, fill=_mix(wood, SEA, 0.62), outline=_mix(INK, SEA, 0.55))
        else:
            d.polygon(body, fill=wood, outline=INK, width=line)
            d.line([top_l, top_r], fill=_shade(wood, 0.35), width=max(1, line // 2))   # the cut where it was sharpened
    if hidden:                                     # surface line and wave marks over the tips
        d.line([(x - w / 2, water_top), (x + w / 2, water_top)], fill=INK, width=line)
        wx = x - w / 2 + 10
        while wx < x + w / 2 - 40:
            d.arc((wx, water_top + 8, wx + 40, water_top + 24), 200, 340, fill=_shade(SEA, 0.3), width=max(1, line // 2))
            wx += 70
    else:
        d.rectangle((x - w / 2, water_top, x + w / 2, y), fill=SEA)
        d.line([(x - w / 2, water_top), (x + w / 2, water_top)], fill=INK, width=max(1, line // 2))
        for bx, sh, sw in stakes:                  # the stakes stand in that thin water
            d.polygon([(bx - sw / 2, y), (bx - sw / 2 + h * 0.16 * lean, water_top), (bx + sw / 2 + h * 0.16 * lean, water_top),
                       (bx + sw / 2, y)], fill=_mix(wood, SEA, 0.5))


def _animal(d, x, y, w, h, line, colour, kind):
    """A flat paper elephant or camel side view, feet on (x, y), facing left; "-r" faces right.
    The elephant can stand, trumpet (trunk up, sound marks) or back off (reared back on its hind
    legs, trunk curled). No harm comes to any animal drawn here."""
    flip = kind.endswith('-r')
    kind = kind[:-2] if flip else kind
    tilt = 0.17 if kind == 'elephant-back' else 0.0   # radians, rearing back about the hind feet
    px, py = (0.36, 0.0)                              # pivot: the hind feet, in body units

    def P(u, v):                                       # body units: u across (-0.5 head .. 0.5 tail), v up (0 feet .. 1 top)
        if tilt:
            du, dv = u - px, v - py
            u, v = px + du * math.cos(tilt) + dv * math.sin(tilt), py - du * math.sin(tilt) + dv * math.cos(tilt)
        return (x + (-u if flip else u) * w, y - v * h)

    def poly(pts, fill, wid=line):
        d.polygon([P(*p) for p in pts], fill=fill, outline=INK, width=wid)

    def oval(cu, cv, ru, rv, fill, steps=28):
        poly([(cu + ru * math.cos(a), cv + rv * math.sin(a)) for a in (i / steps * math.tau for i in range(steps))], fill)

    if kind == 'camel':                                         # a dromedary under a load
        hide = CAMEL

        def leg(lu, fill):                                      # thigh, knobbly knee, thin shank, pad
            poly([(lu - 0.05, 0.58), (lu + 0.05, 0.58), (lu + 0.03, 0.3), (lu - 0.03, 0.3)], fill)
            oval(lu, 0.3, 0.035, 0.03, fill, 12)
            poly([(lu - 0.022, 0.3), (lu + 0.022, 0.3), (lu + 0.02, 0.03), (lu - 0.02, 0.03)], fill)
            poly([(lu - 0.04, 0.035), (lu + 0.035, 0.035), (lu + 0.04, 0.0), (lu - 0.045, 0.0)], fill)
        leg(0.3, _shade(hide, 0.2))
        leg(-0.12, _shade(hide, 0.2))
        poly([(-0.16, 0.66), (-0.3, 0.82), (-0.36, 0.92), (-0.42, 0.9), (-0.34, 0.76), (-0.24, 0.56)], hide)   # neck
        oval(-0.43, 0.9, 0.09, 0.05, hide)                      # head
        poly([(-0.42, 0.95), (-0.4, 1.0), (-0.37, 0.95)], hide, max(1, line - 1))   # ear
        d.ellipse([*(c - 3 for c in P(-0.44, 0.92)), *(c + 3 for c in P(-0.44, 0.92))], fill=INK)
        oval(0.07, 0.74, 0.15, 0.15, hide)                      # the hump, the body laid over its foot
        oval(0.08, 0.62, 0.32, 0.12, hide)                      # body
        if colour:                                              # saddle bags in the side's colour, either side of the hump
            for bu in (-0.1, 0.24):
                poly([(bu - 0.07, 0.72), (bu + 0.07, 0.72), (bu + 0.06, 0.52), (bu - 0.06, 0.52)], colour)
        if colour:
            d.line([P(-0.1, 0.72), P(0.07, 0.86), P(0.24, 0.72)], fill=INK, width=line)      # the rope over the hump
        leg(0.24, hide)
        leg(-0.18, hide)
        d.line([P(0.39, 0.66), P(0.44, 0.44)], fill=INK, width=line)   # tail
        return True
    hide = HIDE
    for lu in (0.27, -0.16):                                    # far legs
        poly([(lu - 0.07, 0.4), (lu + 0.07, 0.4), (lu + 0.065, 0.0), (lu - 0.065, 0.0)], _shade(hide, 0.22))
    oval(0.06, 0.52, 0.38, 0.24, hide)                          # body
    if colour:                                                  # saddle cloth in the side's colour
        poly([(-0.12, 0.72), (0.22, 0.74), (0.24, 0.4), (-0.14, 0.38)], colour)
    for lu in (0.33, -0.1):                                     # near legs with toenails
        poly([(lu - 0.075, 0.42), (lu + 0.075, 0.42), (lu + 0.07, 0.0), (lu - 0.07, 0.0)], hide)
        for t in (-0.035, 0.0, 0.035):
            oval(lu + t, 0.015, 0.012, 0.012, (236, 230, 214), 10)
    d.line([P(0.43, 0.6), P(0.48, 0.36)], fill=INK, width=line)  # tail
    oval(-0.34, 0.62, 0.17, 0.2, hide)                          # head
    if kind == 'elephant-trumpet':                              # trunk raised and curled back at the tip
        trunk = [(-0.44, 0.62), (-0.53, 0.8), (-0.56, 1.0), (-0.5, 1.12), (-0.44, 1.08)]
    elif kind == 'elephant-back':                               # trunk curled under, out of the way
        trunk = [(-0.46, 0.56), (-0.52, 0.38), (-0.48, 0.26), (-0.42, 0.3)]
    else:                                                       # hanging down to the ground
        trunk = [(-0.45, 0.58), (-0.5, 0.36), (-0.5, 0.14), (-0.46, 0.04)]
    tw = max(6.0, w * 0.07)
    pts = [P(*p) for p in trunk]
    d.line(pts, fill=INK, width=int(tw + line * 2), joint='curve')
    d.line(pts, fill=hide, width=int(tw), joint='curve')
    poly([(-0.42, 0.52), (-0.56, 0.46), (-0.58, 0.5), (-0.44, 0.58)], (244, 238, 220), max(1, line - 1))   # tusk
    oval(-0.22, 0.62, 0.11, 0.17, _shade(hide, 0.18))          # ear
    e = P(-0.38, 0.7)
    d.ellipse((e[0] - 3, e[1] - 3, e[0] + 3, e[1] + 3), fill=INK)
    if kind == 'elephant-trumpet':                              # three printed sound marks off the trunk tip
        tip = P(-0.56, 1.06)
        for k in range(3):
            r = (k + 1) * w * 0.07
            a0, a1 = (150, 230) if not flip else (-50, 30)
            d.arc((tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r), a0, a1, fill=INK, width=line)
    if kind == 'elephant-back':                                 # dust puffs at the hind feet and backing marks
        for k in range(3):
            fx, fy = P(0.46 + k * 0.08, 0.04)
            r = w * (0.03 + 0.01 * k)
            d.ellipse((fx - r, fy - r, fx + r, fy + r * 0.6), fill=(214, 204, 180), outline=INK, width=max(1, line // 2))
        for k in range(2):                                     # two short marks behind it: it is moving back
            ax, ay = P(0.52, 0.5 + k * 0.16)
            dx = -w * 0.07 if flip else w * 0.07
            d.line([(ax, ay), (ax + dx, ay)], fill=INK, width=line)
            d.polygon([(ax + dx, ay - 7), (ax + dx + (-11 if flip else 11), ay), (ax + dx, ay + 7)], fill=INK)
    return True


def _altars(d, x, y, w, h, line, colour):
    """Twelve plain stone altars in a row going back along the bank, big in front, small behind.
    Stone blocks only: no statues, no fire, no carved signs."""
    stone = colour or STONE
    n = 12
    for k in reversed(range(n)):                   # back to front so near ones cover far ones
        u = k / (n - 1)
        s = 1.0 - 0.62 * u                         # scale with distance
        ax = x - w / 2 + w * (0.1 + 0.85 * u ** 0.85)
        ay = y - h * 0.42 * u
        aw, ah = w * 0.075 * s, h * 0.7 * s
        tint = _mix(stone, (190, 200, 214), 0.35 * u)  # far altars fade toward the sky
        lw = max(1, int(line * (1 - 0.5 * u)))
        d.rectangle((ax - aw * 0.62, ay - ah * 0.14, ax + aw * 0.62, ay), fill=_shade(tint, 0.12), outline=INK, width=lw)   # step
        d.rectangle((ax - aw / 2, ay - ah * 0.84, ax + aw / 2, ay - ah * 0.14), fill=tint, outline=INK, width=lw)           # body
        d.rectangle((ax - aw * 0.6, ay - ah, ax + aw * 0.6, ay - ah * 0.84), fill=_shade(tint, 0.08), outline=INK, width=lw)  # top
        d.line([(ax - aw / 2, ay - ah * 0.5), (ax + aw / 2, ay - ah * 0.5)], fill=_shade(tint, 0.28), width=max(1, lw // 2))
        d.line([(ax, ay - ah * 0.84), (ax, ay - ah * 0.5)], fill=_shade(tint, 0.28), width=max(1, lw // 2))
    return True


def _parasol(d, x, y, w, h, line, colour):
    """A royal parasol on a tall pole: a silk dome in the side's colour with a gold fringe and a
    small gold bird standing on the top knob."""
    silk = colour or (176, 64, 52)
    top = y - h
    cr = w / 2
    dh = min(h * 0.24, w * 0.3)                    # dome height: a shallow dome whatever the pole's length
    cy = top + dh + h * 0.04                       # the canopy's rim
    d.line([(x, y), (x, cy - h * 0.02)], fill=WOOD, width=line * 3)
    d.line([(x - line * 1.5, y), (x - line * 1.5, cy)], fill=INK, width=max(1, line // 2))
    d.chord((x - cr, cy - dh, x + cr, cy + dh), 180, 360, fill=silk, outline=INK, width=line)
    for k in range(1, 6):                          # ribs
        a = math.pi + k / 6 * math.pi
        d.line([(x, cy - dh), (x + math.cos(a) * cr, cy)], fill=_shade(silk, 0.3), width=max(1, line // 2))
    n = 9                                          # scalloped gold fringe
    for k in range(n):
        fx = x - cr + (k + 0.5) * 2 * cr / n
        d.chord((fx - cr / n, cy - dh * 0.15, fx + cr / n, cy + dh * 0.2), 0, 180, fill=GOLD, outline=INK, width=max(1, line // 2))
    kx, ky = x, cy - dh                            # the knob
    kr = w * 0.05
    d.ellipse((kx - kr, ky - kr * 1.4, kx + kr, ky + kr * 0.2), fill=GOLD, outline=INK, width=line)
    by = ky - kr * 1.4                              # the bird, standing, facing left
    bw, bh = w * 0.3, min(h * 0.12, w * 0.15)
    d.polygon([(kx + bw * 0.1, by), (kx - bw * 0.05, by - bh * 0.55)], fill=INK)
    d.ellipse((kx - bw * 0.35, by - bh * 0.85, kx + bw * 0.3, by - bh * 0.25), fill=GOLD, outline=INK, width=line)      # body
    d.polygon([(kx + bw * 0.2, by - bh * 0.7), (kx + bw * 0.6, by - bh * 1.0), (kx + bw * 0.55, by - bh * 0.6)], fill=GOLD, outline=INK, width=max(1, line // 2))  # tail
    hx, hy = kx - bw * 0.32, by - bh * 0.95
    d.ellipse((hx - bh * 0.28, hy - bh * 0.28, hx + bh * 0.28, hy + bh * 0.28), fill=GOLD, outline=INK, width=line)     # head
    d.polygon([(hx - bh * 0.25, hy - bh * 0.06), (hx - bh * 0.6, hy + bh * 0.04), (hx - bh * 0.25, hy + bh * 0.14)], fill=INK)  # beak
    d.line([(kx - bw * 0.05, by - bh * 0.3), (kx - bw * 0.05, by)], fill=INK, width=max(1, line // 2))
    d.line([(kx + bw * 0.08, by - bh * 0.3), (kx + bw * 0.08, by)], fill=INK, width=max(1, line // 2))
    return True


def _scale(d, x, y, w, h, line, coins):
    """A balance on a post: one gold pile on the left pan level with a stack of `coins` silver coins
    on the right (25 before the gold arrived, 22 after: the same gold buys fewer silver coins)."""
    d.rectangle((x - w * 0.18, y - h * 0.05, x + w * 0.18, y), fill=WOOD, outline=INK, width=line)
    d.rectangle((x - w * 0.025, y - h * 0.82, x + w * 0.025, y - h * 0.05), fill=WOOD, outline=INK, width=line)
    by = y - h * 0.82
    d.rectangle((x - w * 0.46, by - h * 0.02, x + w * 0.46, by + h * 0.015), fill=IRON, outline=INK, width=line)
    d.ellipse((x - w * 0.04, by - h * 0.045, x + w * 0.04, by + h * 0.035), fill=GOLD, outline=INK, width=line)
    pan_y = y - h * 0.3
    for sx in (-1, 1):
        cx = x + sx * w * 0.4
        for dx in (-0.09, 0.09):
            d.line([(cx, by), (cx + dx * w, pan_y)], fill=INK, width=max(1, line // 2))
        d.chord((cx - w * 0.11, pan_y - h * 0.04, cx + w * 0.11, pan_y + h * 0.05), 0, 180, fill=_shade(GOLD, 0.15), outline=INK, width=line)
    gx = x - w * 0.4                               # a small heap of gold dust and nuggets
    d.pieslice((gx - w * 0.08, pan_y - h * 0.08, gx + w * 0.08, pan_y + h * 0.04), 180, 360, fill=GOLD, outline=INK, width=line)
    sx = x + w * 0.4                               # the silver coins, one thin disc each
    t = h * 0.42 / 26
    for k in range(int(coins)):
        cy = pan_y - k * t
        d.ellipse((sx - w * 0.065, cy - t * 0.9, sx + w * 0.065, cy + t * 0.6), fill=SILVER, outline=INK, width=1)
    return True


def _headframe(d, x, y, w, h, line, colour):
    """A 19th-century mine winding tower: a braced timber trestle with the big wheel on top and the
    engine house beside it."""
    frame = colour or (110, 84, 62)
    ex0, ex1 = x + w * 0.12, x + w / 2             # engine house on the right
    d.rectangle((ex0, y - h * 0.38, ex1, y), fill=(196, 132, 96), outline=INK, width=line)
    d.polygon([(ex0 - w * 0.03, y - h * 0.38), ((ex0 + ex1) / 2, y - h * 0.5), (ex1 + w * 0.03, y - h * 0.38)], fill=(120, 100, 90), outline=INK, width=line)
    for k in range(2):
        wx = ex0 + (ex1 - ex0) * (0.28 + 0.44 * k)
        d.rectangle((wx - w * 0.04, y - h * 0.28, wx + w * 0.04, y - h * 0.14), fill=(250, 220, 120), outline=INK, width=max(1, line // 2))
    top = y - h * 0.86
    lx = x - w * 0.18
    legs = [((lx - w * 0.2, y), (lx - w * 0.05, top)), ((lx + w * 0.2, y), (lx + w * 0.05, top))]
    for a, b in legs:
        d.line([a, b], fill=INK, width=line * 3)
        d.line([a, b], fill=frame, width=line * 2)
    for k in range(1, 5):                          # cross bracing
        u0, u1 = (k - 1) / 4, k / 4
        p = [(legs[i][0][0] + (legs[i][1][0] - legs[i][0][0]) * u, legs[i][0][1] + (legs[i][1][1] - legs[i][0][1]) * u) for i in (0, 1) for u in (u0, u1)]
        d.line([p[0], p[3]], fill=INK, width=line)
        d.line([p[2], p[1]], fill=INK, width=line)
    d.line([(lx - w * 0.06, top), (lx + w * 0.06, top)], fill=INK, width=line * 2)
    r = w * 0.13                                   # the wheel
    cx, cy = lx, top - r * 0.6
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=line * 2)
    for k in range(4):
        a = k / 4 * math.pi
        d.line([(cx - math.cos(a) * r, cy - math.sin(a) * r), (cx + math.cos(a) * r, cy + math.sin(a) * r)], fill=INK, width=max(1, line // 2))
    d.ellipse((cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18), fill=IRON)
    d.line([(cx + r, cy), (ex0, y - h * 0.3)], fill=INK, width=max(1, line // 2))   # the rope to the engine
    d.line([(cx - r, cy), (cx - r, y - h * 0.1)], fill=INK, width=max(1, line // 2))  # the rope down the shaft
    return True


def _chimney(d, x, y, w, h, line, rng, colour):
    """A tall brick works chimney, tapering, with a dark band at the top and three smoke puffs."""
    brick = colour or (170, 92, 70)
    bw, tw = w * 0.36, w * 0.24
    d.polygon([(x - bw / 2, y), (x - tw / 2, y - h * 0.8), (x + tw / 2, y - h * 0.8), (x + bw / 2, y)], fill=brick, outline=INK, width=line)
    d.rectangle((x - tw * 0.62, y - h * 0.86, x + tw * 0.62, y - h * 0.8), fill=_shade(brick, 0.4), outline=INK, width=line)
    for k in range(1, 9):                          # brick courses
        yy = y - h * 0.8 * k / 9
        half = (bw + (tw - bw) * k / 9) / 2
        d.line([(x - half, yy), (x + half, yy)], fill=_shade(brick, 0.25), width=max(1, line // 2))
    sx, sy = x, y - h * 0.9
    for k in range(3):                             # smoke drifting right
        r = w * (0.09 + 0.04 * k)
        cx, cy = sx + w * 0.14 * k + rng.uniform(-3, 3), sy - h * 0.07 * k
        d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=(200, 198, 194), outline=INK, width=max(1, line // 2))
    return True


def _mountains(d, x, y, w, h, line, rng, colour):
    """A range of five peaks behind the horizon, rock in flat blue-grey, each with a snow cap."""
    rock = colour or (140, 150, 168)
    peaks = [(-0.36, 0.72), (0.3, 0.8), (-0.08, 1.0), (0.42, 0.6), (-0.46, 0.5)]
    for k, (u, s) in enumerate(sorted(peaks, key=lambda p: -p[1])):
        px, ph = x + u * w, h * s
        half = w * (0.2 + 0.14 * s)
        top = (px + rng.uniform(-0.02, 0.02) * w, y - ph)
        tint = _shade(rock, 0.06 * k)
        d.polygon([(px - half, y), top, (px + half, y)], fill=tint, outline=INK, width=line)
        c = 0.3                                      # the snow cap: the top 30% with a ragged edge
        l = (top[0] - half * c, top[1] + ph * c)
        r = (top[0] + half * c, top[1] + ph * c)
        d.polygon([top, r, (top[0] + half * c * 0.35, r[1] - ph * 0.06), (top[0], r[1] + ph * 0.02),
                   (top[0] - half * c * 0.4, l[1] - ph * 0.07), l], fill=(244, 246, 250), outline=INK, width=line)
    return True


def _extra(d, kind, x, y, w, h, line, rng, col, text=''):
    if kind == 'mountains':
        return _mountains(d, x, y, w, h, line, rng, col)
    if kind in ('stakes', 'stakes-hidden'):
        _stakes(d, x, y, w, h, line, rng, kind == 'stakes-hidden')
        return True
    base = kind[:-2] if kind.endswith('-r') else kind
    if base in ('elephant', 'elephant-trumpet', 'elephant-back', 'camel'):
        return _animal(d, x, y, w, h, line, col, kind)
    if kind == 'altars':
        return _altars(d, x, y, w, h, line, col)
    if kind == 'parasol':
        return _parasol(d, x, y, w, h, line, col)
    if kind in ('scale', 'scale-light'):
        return _scale(d, x, y, w, h, line, 25 if kind == 'scale' else 22)
    if kind == 'headframe':
        return _headframe(d, x, y, w, h, line, col)
    if kind == 'chimney':
        return _chimney(d, x, y, w, h, line, rng, col)
    return _extra2(d, kind, x, y, w, h, line, rng, col, text)


# ------------------------------------------------------------------ batch 2 sets (Dec 18)
# Toledo 1835, Tambora 1815-16, Ain Jalut 1260, Tordesillas 1494, the calendar of 1752.
# Pieces that carry words ("sign", "slate", "poster", "wall-calendar", "almanac", "form",
# "archive-box", "banner-torn") take the scene prop's "text"; "/" starts a new line.
SNOW = (246, 248, 252)
LEAF = (112, 148, 84)
PINE = (64, 104, 78)
ASH = (112, 106, 102)
COPPER = (184, 96, 60)
FELT = (226, 214, 190)
CHALK = (236, 236, 226)
BOARD = (58, 66, 60)
GILT = (204, 160, 70)


def _lines(text):
    return [s.strip() for s in str(text or '').split('/') if s.strip()]


def _fit(d, s, cx, cy, maxw, size, fill, name='OldStandard-Bold.ttf'):
    """One line of text centred on (cx, cy), shrunk until it fits maxw px."""
    size = max(6.0, size)
    f = _font(size, name)
    while d.textlength(s, font=f) > maxw and size > 8:
        size *= 0.9
        f = _font(size, name)
    d.text((cx, cy), s, font=f, fill=fill, anchor='mm')
    return size


def _text_block(d, text, x0, y0, x1, y1, fill, name='OldStandard-Bold.ttf', size=None):
    """The text's lines spread evenly down the box, each shrunk to the box width."""
    ls = _lines(text)
    if not ls:
        return
    hh = (y1 - y0) / len(ls)
    for k, s in enumerate(ls):
        _fit(d, s, (x0 + x1) / 2, y0 + hh * (k + 0.5), (x1 - x0) * 0.9, size or hh * 0.62, fill, name)


def _volcano(d, x, y, w, h, line, rng, colour):
    """A wide volcano whose top is gone: a flat broken rim with a notch, ash streaking down the
    flanks and a tall grey plume of puffs leaning right. No lava, no people."""
    rock = colour or (122, 104, 92)
    rim = y - h * 0.52
    top_l, top_r = x - w * 0.16, x + w * 0.14
    d.polygon([(x - w / 2, y), (top_l, rim), (x - w * 0.06, rim + h * 0.05), (x + w * 0.02, rim + h * 0.015), (top_r, rim),
               (x + w / 2, y)], fill=rock, outline=INK, width=line)
    for k in range(7):                              # ash streaks down the flanks
        u = -0.13 + k * 0.045
        sx = x + u * w
        ex = x + u * w * 3.1
        d.line([(sx, rim + h * 0.03), (ex, y - h * rng.uniform(0.02, 0.18))], fill=_mix(rock, ASH, 0.6), width=max(2, line))
    d.polygon([(top_l + w * 0.02, rim), (x - w * 0.06, rim + h * 0.05), (x + w * 0.02, rim + h * 0.015), (top_r - w * 0.02, rim)],
              fill=(92, 70, 60), outline=INK, width=max(1, line // 2))
    cx, cy = x, rim                                 # the plume: puffs growing as they rise and drift right
    for k in range(9):
        u = k / 8
        r = w * (0.05 + 0.09 * u)
        for side in ((-0.5, 0.0, 0.5) if k > 2 else (0.0,)):     # each row of the plume is a few round puffs
            px = cx + w * 0.24 * u ** 1.4 + side * r * 1.1 + rng.uniform(-0.02, 0.02) * w
            py = cy - h * (0.04 + 0.5 * u) + abs(side) * r * 0.4
            tint = _mix(ASH, (176, 170, 164), u * 0.7 + 0.1 * side)
            d.ellipse((px - r, py - r * 0.85, px + r, py + r * 0.85), fill=tint, outline=INK, width=max(1, line // 2))
    for k in range(18):                             # ash falling from the plume's underside
        fx = cx + rng.uniform(0.0, 0.42) * w
        fy = cy - h * rng.uniform(0.05, 0.35)
        d.line([(fx, fy), (fx - w * 0.012, fy + h * 0.05)], fill=(96, 90, 86), width=max(1, line // 2))
    return True


def _corn(d, x, y, w, h, line, rng, snow):
    """Rows of young corn stalks; "corn-snow" puts fresh snow on the ground, the leaves and in the air."""
    if snow:
        d.rectangle((x - w / 2, y - h * 0.16, x + w / 2, y), fill=SNOW)
        d.line([(x - w / 2, y - h * 0.16), (x + w / 2, y - h * 0.16)], fill=(176, 196, 214), width=max(1, line // 2))
    n = max(5, int(w / max(18.0, h * 0.2)))
    for row in (0, 1):
        s = 0.72 if row == 0 else 1.0
        for k in range(n):
            sx = x - w / 2 + (k + 0.5 + 0.5 * row) * w / (n + 0.5) + rng.uniform(-4, 4)
            base = y - h * (0.12 if row == 0 else 0.0)
            top = base - h * 0.78 * s * rng.uniform(0.85, 1.0)
            green = _shade(LEAF, 0.18) if row == 0 else LEAF
            d.line([(sx, base), (sx, top)], fill=INK, width=line + 3)
            d.line([(sx, base), (sx, top)], fill=green, width=max(2, line))
            for j in range(3):                     # leaves, left and right in turn
                ly = base + (top - base) * 0.25 * (j + 1)
                dx = (1 if j % 2 else -1) * w / n * 0.42 * s
                leaf = [(sx, ly), (sx + dx * 0.6, ly - h * 0.12 * s), (sx + dx, ly - h * 0.04 * s), (sx + dx * 0.5, ly - h * 0.04 * s)]
                d.polygon(leaf, fill=green, outline=INK, width=max(1, line // 2))
                if snow:
                    d.line([leaf[0], leaf[1], leaf[2]], fill=SNOW, width=max(2, line))
            if snow:
                d.ellipse((sx - 6, top - 6, sx + 6, top + 4), fill=SNOW, outline=INK, width=1)
    if snow:
        for _ in range(int(w * h / 2600)):         # flakes
            fx, fy = x - w / 2 + rng.uniform(0, w), y - rng.uniform(0.2, 1.3) * h
            r = rng.uniform(2.5, 5.5)
            d.ellipse((fx - r, fy - r, fx + r, fy + r), fill=SNOW, outline=(150, 170, 190), width=1)
    return True


def _snowfall(d, x, y, w, h, line, rng):
    """Flakes over the whole box (w by h, base at y)."""
    for _ in range(int(w * h / 2200)):
        fx, fy = x - w / 2 + rng.uniform(0, w), y - rng.uniform(0, h)
        r = rng.uniform(3, 7)
        d.ellipse((fx - r, fy - r, fx + r, fy + r), fill=SNOW, outline=(150, 170, 190), width=1)
    return True


def _globe(d, x, y, w, h, line, rng, stand):
    """A paper globe: blue sea, two printed land masses (the Americas left, Europe and Africa right),
    latitude rings and one bold meridian top to bottom. "globe" stands on a wooden stand with a brass
    ring; "globe-ball" is the ball alone (a patch's "art", so a tear can rip it in two)."""
    r = min(w, h * (0.8 if stand else 1.0)) / 2
    cx, cy = x, y - (h - r if stand else r)
    if stand:
        d.polygon([(x - w * 0.22, y), (x - w * 0.06, y - h * 0.1), (x + w * 0.06, y - h * 0.1), (x + w * 0.22, y)], fill=WOOD, outline=INK, width=line)
        d.rectangle((x - w * 0.03, cy + r * 0.9, x + w * 0.03, y - h * 0.1), fill=WOOD, outline=INK, width=line)
        d.arc((cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 1.12), 100, 440, fill=INK, width=line * 3)
        d.arc((cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 1.12), 100, 440, fill=GOLD, width=line * 2)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=SEA, outline=INK, width=line)
    land = (190, 176, 120)

    def blob(pts):
        d.polygon([(cx + u * r, cy + v * r) for u, v in pts], fill=land, outline=INK, width=max(1, line // 2))
    blob([(-0.72, -0.62), (-0.42, -0.72), (-0.3, -0.48), (-0.46, -0.3), (-0.4, -0.12), (-0.56, -0.18), (-0.7, -0.36)])   # north
    blob([(-0.42, -0.06), (-0.2, 0.02), (-0.12, 0.2), (-0.26, 0.5), (-0.36, 0.7), (-0.42, 0.42), (-0.52, 0.14)])          # south
    blob([(0.12, -0.7), (0.38, -0.74), (0.42, -0.5), (0.28, -0.36), (0.16, -0.42)])                                          # Europe
    blob([(0.1, -0.3), (0.42, -0.3), (0.56, 0.0), (0.44, 0.24), (0.34, 0.56), (0.24, 0.3), (0.08, 0.0)])                     # Africa
    for v in (-0.5, 0.0, 0.5):                     # latitude rings as printed arcs
        hw = r * math.sqrt(max(0.0, 1 - v * v))
        d.arc((cx - hw, cy + v * r - r * 0.12, cx + hw, cy + v * r + r * 0.12), 0, 180, fill=_shade(SEA, 0.35), width=max(1, line // 2))
    mx = cx - r * 0.05                              # the line, pole to pole, a little left of the middle
    k = 0
    yy = cy - r * 0.98
    while yy < cy + r * 0.98:
        if k % 2 == 0:
            d.line([(mx, yy), (mx, min(yy + r * 0.07, cy + r * 0.98))], fill=(170, 52, 44), width=line * 2)
        yy += r * 0.07
        k += 1
    d.ellipse((cx - r * 0.62, cy - r * 0.78, cx - r * 0.36, cy - r * 0.58), fill=(236, 244, 248))   # a shine
    return True


def _caravel(d, x, y, w, h, line, colour, left=False):
    """A 1490s caravel: a small round hull with a raised stern, three masts with plain lateen
    (triangular) sails. No crosses or arms on the sails. Bow to the right; "caravel-l" sails left."""
    sg = -1 if left else 1
    hull = colour or WOOD
    hh = h * 0.24
    d.polygon([(x - sg * w * 0.5, y - hh * 1.35), (x - sg * w * 0.3, y - hh * 1.35), (x - sg * w * 0.28, y - hh), (x + sg * w * 0.46, y - hh * 1.05),
               (x + sg * w * 0.36, y - hh * 0.3), (x + sg * w * 0.2, y), (x - sg * w * 0.34, y), (x - sg * w * 0.46, y - hh * 0.5)],
              fill=hull, outline=INK, width=line)
    d.line([(x - sg * w * 0.46, y - hh * 0.62), (x + sg * w * 0.4, y - hh * 0.62)], fill=_shade(hull, 0.35), width=max(1, line // 2))
    for k in range(5):
        px = x - sg * w * 0.2 + k * sg * w * 0.11
        d.rectangle((px - 4, y - hh * 0.92, px + 4, y - hh * 0.78), fill=INK)
    masts = [(x - sg * w * 0.3, 0.62), (x - sg * w * 0.02, 1.0), (x + sg * w * 0.24, 0.78)]
    for mx, s in masts:
        top = y - hh - h * 0.74 * s
        d.line([(mx, y - hh), (mx, top)], fill=INK, width=line + 1)
        yard_a = (mx - sg * w * 0.2 * s, y - hh - h * 0.06)     # the long slanted yard
        yard_b = (mx + sg * w * 0.1 * s, top + h * 0.02)
        d.polygon([yard_b, yard_a, (mx + sg * w * 0.02, y - hh - h * 0.04)], fill=SAIL, outline=INK, width=line)
        d.line([yard_a, yard_b], fill=INK, width=line + 1)
    d.line([(x + sg * w * 0.46, y - hh * 1.05), (x + sg * w * 0.62, y - hh * 1.6)], fill=INK, width=line)   # bowsprit
    return True


def _wall_calendar(d, x, y, w, h, line, text):
    """A printed wall calendar: a header and a grid of day numbers. text = "HEADER/1-2,14-30"
    (the days printed, default 1-30): September 1752 had only 1, 2 and 14 to 30."""
    ls = _lines(text) or ['CALENDAR']
    head = ls[0]
    days = []
    for part in (ls[1] if len(ls) > 1 else '1-30').split(','):
        a, _, b = part.partition('-')
        try:
            days += list(range(int(a), int(b or a) + 1))
        except ValueError:
            pass
    x0, x1, y0 = x - w / 2, x + w / 2, y - h
    d.rectangle((x0, y0, x1, y), fill=PAPER, outline=INK, width=line)
    d.rectangle((x0, y0, x1, y0 + h * 0.17), fill=(200, 70, 58), outline=INK, width=line)
    _fit(d, head.upper(), x, y0 + h * 0.085, w * 0.86, h * 0.1, PAPER)
    cols = 7
    rows = max(3, math.ceil((len(days) + 3) / cols))
    gx0, gy0, gw, gh = x0 + w * 0.05, y0 + h * 0.22, w * 0.9, h * 0.74
    f = _font(min(gw / cols, gh / rows) * 0.5)
    for i, dd in enumerate(days):
        k = i + 3                                    # the month starts mid-week
        cx = gx0 + gw * ((k % cols) + 0.5) / cols
        cy = gy0 + gh * ((k // cols) + 0.5) / rows
        d.text((cx, cy), str(dd), font=f, fill=INK, anchor='mm')
    for c in range(1, cols):
        d.line([(gx0 + gw * c / cols, gy0), (gx0 + gw * c / cols, gy0 + gh)], fill=(200, 188, 160), width=1)
    d.ellipse((x - 7, y0 - 18, x + 7, y0 - 4), fill=INK)      # the nail
    return True


def _almanac(d, x, y, w, h, line, text):
    """An almanac open on a desk top: two pages, a header on the left page and a short column of
    months, ruled lines on the right. text = "HEADER/line/line..."."""
    ls = _lines(text) or ['ALMANAC']
    top = y - h
    d.polygon([(x - w / 2, y), (x - w * 0.46, top + h * 0.08), (x, top + h * 0.02), (x, y - h * 0.04)], fill=PAPER, outline=INK, width=line)
    d.polygon([(x + w / 2, y), (x + w * 0.46, top + h * 0.08), (x, top + h * 0.02), (x, y - h * 0.04)], fill=PAPER, outline=INK, width=line)
    d.line([(x, top + h * 0.02), (x, y - h * 0.04)], fill=INK, width=line)
    _fit(d, ls[0].upper(), x - w * 0.24, top + h * 0.17, w * 0.36, h * 0.12, INK)
    body = ls[1:] or ['']
    for k, s in enumerate(body[:6]):
        _fit(d, s, x - w * 0.24, top + h * (0.34 + 0.11 * k), w * 0.36, h * 0.08, (90, 70, 52), 'OldStandard-Italic.ttf')
    for k in range(7):
        yy = top + h * (0.18 + 0.1 * k)
        d.line([(x + w * 0.07, yy), (x + w * 0.4 - w * 0.06 * (k % 2), yy)], fill=(140, 120, 96), width=max(1, line // 2))
    return True


def _board(d, x, y, w, h, line, text, kind):
    """sign: a painted board on two posts; slate: a framed chalk board; poster: a printed bill
    pinned to a wall; form: a modern printed form, its last line circled in red."""
    if kind == 'sign':
        for px in (x - w * 0.36, x + w * 0.36):
            d.rectangle((px - w * 0.03, y - h, px + w * 0.03, y), fill=WOOD, outline=INK, width=line)
        bx0, by0, bx1, by1 = x - w / 2, y - h, x + w / 2, y - h * 0.45
        d.rectangle((bx0, by0, bx1, by1), fill=(232, 220, 190), outline=INK, width=line)
        _text_block(d, text, bx0, by0, bx1, by1, INK)
        return True
    if kind == 'slate':
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=WOOD, outline=INK, width=line)
        m = min(w, h) * 0.07
        d.rectangle((x - w / 2 + m, y - h + m, x + w / 2 - m, y - m), fill=BOARD, outline=INK, width=max(1, line // 2))
        _text_block(d, text, x - w / 2 + m, y - h + m, x + w / 2 - m, y - m, CHALK, 'OldStandard-Italic.ttf')
        return True
    if kind == 'poster':
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=(240, 226, 186), outline=INK, width=line)
        d.rectangle((x - w * 0.42, y - h * 0.92, x + w * 0.42, y - h * 0.08), outline=INK, width=max(1, line // 2))
        _text_block(d, text, x - w * 0.42, y - h * 0.9, x + w * 0.42, y - h * 0.1, INK)
        for px in (x - w * 0.42, x + w * 0.42):
            d.ellipse((px - 5, y - h + 4, px + 5, y - h + 14), fill=(170, 52, 44))
        return True
    if kind == 'form':                              # a modern form: white, grey rules, a red ring on the last line
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=(252, 252, 248), outline=INK, width=line)
        d.rectangle((x - w / 2, y - h, x + w / 2, y - h * 0.86), fill=(222, 226, 232), outline=INK, width=line)
        ls = _lines(text)
        if ls:
            _fit(d, ls[0].upper(), x, y - h * 0.93, w * 0.86, h * 0.07, INK, 'Inter-ExtraBold.otf')
        for k in range(5):
            yy = y - h * (0.74 - 0.08 * k)
            d.line([(x - w * 0.4, yy), (x + w * 0.4, yy)], fill=(180, 184, 190), width=max(1, line // 2))
        if len(ls) > 1:
            cy = y - h * 0.22
            sz = _fit(d, ls[-1], x, cy, w * 0.6, h * 0.11, INK, 'Inter-ExtraBold.otf')
            tw = min(w * 0.6, d.textlength(ls[-1], font=_font(sz, 'Inter-ExtraBold.otf')))
            d.ellipse((x - tw / 2 - w * 0.08, cy - h * 0.09, x + tw / 2 + w * 0.08, cy + h * 0.09), outline=(200, 48, 40), width=line * 2)
        return True
    return False


def _survey(d, x, y, w, h, line, rng):
    """A survey line across a field: marker stakes going back to the horizon (big in front, small
    behind) and a surveyor's chain lying on the ground between them."""
    n = 6
    pts = []
    for k in range(n):
        u = k / (n - 1)
        s = 1.0 - 0.7 * u
        sx = x - w / 2 + w * u
        sy = y - h * 0.5 * u
        pts.append((sx, sy, s))
    for (ax, ay, a_s), (bx, by, b_s) in zip(pts, pts[1:]):     # the chain: small oval links
        m = max(3, int(math.dist((ax, ay), (bx, by)) / max(6.0, 12 * a_s)))
        for j in range(m):
            u = (j + 0.5) / m
            cx, cy = ax + (bx - ax) * u, ay + (by - ay) * u
            r = 6 * (a_s + (b_s - a_s) * u)
            d.ellipse((cx - r, cy - r * 0.5, cx + r, cy + r * 0.5), outline=IRON, width=max(1, line // 2))
    for sx, sy, s in reversed(pts):
        sw, sh = 12 * s + 3, h * 0.42 * s
        d.polygon([(sx - sw / 2, sy), (sx - sw / 2, sy - sh), (sx, sy - sh - sw), (sx + sw / 2, sy - sh), (sx + sw / 2, sy)],
                  fill=(214, 190, 150), outline=INK, width=max(1, int(line * s)))
        d.rectangle((sx - sw / 2, sy - sh, sx + sw / 2, sy - sh * 0.8), fill=(200, 70, 58))   # a red rag on top
    return True


def _survey_row(d, x, y, w, h, line):
    """A straight survey line seen side on: equal marker stakes with red rags and the chain between them."""
    n = max(3, int(w / max(40.0, h * 1.2)))
    xs = [x - w / 2 + w * k / (n - 1) for k in range(n)]
    links = max(6, int(w / 14))
    for j in range(links):
        cx = x - w / 2 + w * (j + 0.5) / links
        cy = y - h * 0.12 + math.sin(math.pi * ((cx - x + w / 2) % (w / (n - 1))) / (w / (n - 1))) * h * 0.06
        d.ellipse((cx - 7, cy - 3, cx + 7, cy + 3), outline=IRON, width=max(1, line // 2))
    for sx in xs:
        sw = max(6.0, h * 0.12)
        d.polygon([(sx - sw / 2, y), (sx - sw / 2, y - h * 0.86), (sx, y - h), (sx + sw / 2, y - h * 0.86), (sx + sw / 2, y)],
                  fill=(214, 190, 150), outline=INK, width=max(1, line // 2))
        d.rectangle((sx - sw / 2, y - h * 0.86, sx + sw / 2, y - h * 0.7), fill=(200, 70, 58))
    return True


def _tripod(d, x, y, w, h, line, down):
    """A surveyor's compass on a three-legged stand; "tripod-down" lies knocked over."""
    brass = (206, 166, 82)
    if down:                                         # knocked over: the head on the ground, legs fanned out
        hx, hy = x - w * 0.36, y - h * 0.08
        for fx, fy in ((0.42, -0.02), (0.36, 0.14), (0.46, 0.24)):
            d.line([(hx, hy), (x + fx * w, y - fy * h)], fill=INK, width=line * 3)
            d.line([(hx, hy), (x + fx * w, y - fy * h)], fill=WOOD, width=line * 2)
        d.ellipse((hx - w * 0.14, hy - h * 0.1, hx + w * 0.14, hy + h * 0.06), fill=brass, outline=INK, width=line)
        d.rectangle((hx - w * 0.2, hy - 3, hx - w * 0.12, hy + 3), fill=brass, outline=INK, width=1)
        return True
    head = (x, y - h * 0.78)
    for fx in (-0.36, 0.0, 0.34):
        d.line([head, (x + fx * w, y)], fill=INK, width=line * 3)
        d.line([head, (x + fx * w, y)], fill=WOOD, width=line * 2)
    d.ellipse((x - w * 0.16, head[1] - h * 0.14, x + w * 0.16, head[1] + h * 0.02), fill=brass, outline=INK, width=line)
    for sx in (-0.13, 0.13):                         # the two sight vanes
        d.rectangle((x + sx * w - 3, head[1] - h * 0.24, x + sx * w + 3, head[1] - h * 0.08), fill=brass, outline=INK, width=1)
    return True


def _wall_map(d, x, y, w, h, line):
    """A paper map pinned to a wall: two blue lakes, a coast and a red dashed line between them."""
    d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=(236, 222, 186), outline=INK, width=line)
    d.polygon([(x - w * 0.36, y - h * 0.92), (x - w * 0.2, y - h * 0.9), (x - w * 0.18, y - h * 0.6), (x - w * 0.24, y - h * 0.44),
               (x - w * 0.3, y - h * 0.5), (x - w * 0.34, y - h * 0.7)], fill=SEA, outline=INK, width=max(1, line // 2))   # a long lake
    d.polygon([(x + w * 0.02, y - h * 0.36), (x + w * 0.3, y - h * 0.56), (x + w * 0.44, y - h * 0.6), (x + w * 0.4, y - h * 0.48),
               (x + w * 0.12, y - h * 0.28)], fill=SEA, outline=INK, width=max(1, line // 2))                               # a wide lake
    k = 0
    xx = x - w * 0.3
    while xx < x + w * 0.04:                         # the disputed line
        d.line([(xx, y - h * 0.42), (min(xx + w * 0.03, x + w * 0.04), y - h * 0.42)], fill=(200, 48, 40), width=line)
        xx += w * 0.05
    for px, py in ((x - w * 0.44, y - h * 0.94), (x + w * 0.44, y - h * 0.94), (x - w * 0.44, y - h * 0.06), (x + w * 0.44, y - h * 0.06)):
        d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(170, 52, 44), outline=INK, width=1)
    return True


def _scale_land(d, x, y, w, h, line):
    """A balance tipped hard to the right: a thin strip of land on the high left pan, a big wooded
    peninsula on the low right pan."""
    d.rectangle((x - w * 0.18, y - h * 0.05, x + w * 0.18, y), fill=WOOD, outline=INK, width=line)
    d.rectangle((x - w * 0.025, y - h * 0.82, x + w * 0.025, y - h * 0.05), fill=WOOD, outline=INK, width=line)
    by = y - h * 0.82
    a = 0.2                                          # tilt, right end down
    lx, ly = x - w * 0.44 * math.cos(a), by - w * 0.44 * math.sin(a)
    rx, ry = x + w * 0.44 * math.cos(a), by + w * 0.44 * math.sin(a)
    d.line([(lx, ly), (rx, ry)], fill=INK, width=line * 3)
    d.line([(lx, ly), (rx, ry)], fill=IRON, width=line * 2)
    d.ellipse((x - w * 0.04, by - h * 0.045, x + w * 0.04, by + h * 0.035), fill=GOLD, outline=INK, width=line)
    for (cx, cy), drop in (((lx, ly), h * 0.22), ((rx, ry), h * 0.3)):
        py = cy + drop
        for dx in (-0.09, 0.09):
            d.line([(cx, cy), (cx + dx * w, py)], fill=INK, width=max(1, line // 2))
        d.chord((cx - w * 0.12, py - h * 0.04, cx + w * 0.12, py + h * 0.05), 0, 180, fill=_shade(GOLD, 0.15), outline=INK, width=line)
        if cx < x:                                   # the strip: a thin sliver of green
            d.rectangle((cx - w * 0.1, py - h * 0.022, cx + w * 0.1, py), fill=(150, 176, 104), outline=INK, width=max(1, line // 2))
        else:                                        # the peninsula: a big wooded lump with pines
            d.chord((cx - w * 0.15, py - h * 0.2, cx + w * 0.15, py + h * 0.02), 180, 360, fill=(132, 160, 96), outline=INK, width=line)
            for k in range(5):
                tx = cx - w * 0.1 + k * w * 0.05
                ty = py - h * (0.08 + 0.05 * (1 - abs(k - 2) / 2))
                d.polygon([(tx - w * 0.022, ty), (tx, ty - h * 0.07), (tx + w * 0.022, ty)], fill=PINE, outline=INK, width=1)
    return True


def _pines(d, x, y, w, h, line, rng, colour):
    """A row of dark pines, taller ones behind."""
    green = colour or PINE
    n = max(4, int(w / max(30.0, h * 0.3)))
    for row in (0, 1):
        for k in range(n):
            px = x - w / 2 + (k + 0.5 + 0.5 * row) * w / (n + 0.5)
            ph = h * (0.82 if row == 0 else 1.0) * rng.uniform(0.75, 1.0)
            pw = w / n * 0.62
            base = y - (h * 0.06 if row == 0 else 0)
            tint = _shade(green, 0.18) if row == 0 else green
            d.rectangle((px - pw * 0.07, base - ph * 0.15, px + pw * 0.07, base), fill=WOOD, outline=INK, width=max(1, line // 2))
            for t in range(3):                       # three stacked tiers
                ty = base - ph * (0.12 + 0.28 * t)
                tw = pw * (1 - 0.25 * t)
                d.polygon([(px - tw / 2, ty), (px, ty - ph * 0.42), (px + tw / 2, ty)], fill=tint, outline=INK, width=max(1, line // 2))
    return True


def _forest(d, x, y, w, h, line, rng, colour):
    """A dense coast forest: round crowns in three greens, trunks hidden."""
    greens = [colour or (92, 140, 84), (74, 120, 70), (110, 156, 92)]
    n = max(5, int(w / max(30.0, h * 0.5)))
    for row in range(3):
        for k in range(n):
            px = x - w / 2 + (k + 0.3 * row + 0.5) * w / (n + 1) + rng.uniform(-6, 6)
            r = h * (0.32 - 0.05 * row) * rng.uniform(0.85, 1.1)
            py = y - h * (0.34 + 0.22 * (2 - row)) * rng.uniform(0.9, 1.05) + r * 0.6
            d.ellipse((px - r, py - r, px + r, py + r), fill=greens[(k + row) % 3], outline=INK, width=max(1, line // 2))
    d.rectangle((x - w / 2, y - h * 0.12, x + w / 2, y), fill=_shade(greens[1], 0.2))
    return True


def _adit(d, x, y, w, h, line, rng):
    """A mine entrance cut into a rocky hillside, framed with timber, rails running out of it."""
    d.chord((x - w / 2, y - h, x + w / 2, y + h * 0.9), 180, 360, fill=(150, 140, 126), outline=INK, width=line)
    for _ in range(8):
        rx, ry = x + rng.uniform(-0.36, 0.36) * w, y - rng.uniform(0.15, 0.7) * h
        d.arc((rx - 14, ry - 8, rx + 14, ry + 8), 200, 340, fill=_shade((150, 140, 126), 0.3), width=max(1, line // 2))
    ow, oh = w * 0.22, h * 0.5
    d.rectangle((x - ow / 2, y - oh, x + ow / 2, y), fill=(34, 28, 24))
    d.rectangle((x - ow / 2 - 8, y - oh, x - ow / 2 + 6, y), fill=WOOD, outline=INK, width=line)
    d.rectangle((x + ow / 2 - 6, y - oh, x + ow / 2 + 8, y), fill=WOOD, outline=INK, width=line)
    d.rectangle((x - ow / 2 - 16, y - oh - 14, x + ow / 2 + 16, y - oh + 2), fill=WOOD, outline=INK, width=line)
    for k in (-1, 1):                                # rails out of the mouth, widening toward us
        d.line([(x + k * ow * 0.2, y), (x + k * ow * 0.9, y + h * 0.12)], fill=IRON, width=line)
    return True


def _ore_cart(d, x, y, w, h, line, colour):
    """A small mine cart heaped with copper-red ore, on two rails."""
    ore = colour or COPPER
    d.line([(x - w * 0.6, y), (x + w * 0.6, y)], fill=IRON, width=line * 2)
    d.polygon([(x - w / 2, y - h * 0.72), (x + w / 2, y - h * 0.72), (x + w * 0.4, y - h * 0.22), (x - w * 0.4, y - h * 0.22)],
              fill=(96, 92, 96), outline=INK, width=line)
    d.chord((x - w * 0.48, y - h, x + w * 0.48, y - h * 0.45), 180, 360, fill=ore, outline=INK, width=line)
    for k in range(6):
        ox = x - w * 0.34 + k * w * 0.13
        d.ellipse((ox - w * 0.04, y - h * 0.86, ox + w * 0.04, y - h * 0.74), fill=_shade(ore, 0.25), outline=INK, width=1)
    for wx in (x - w * 0.26, x + w * 0.26):
        r = h * 0.2
        d.ellipse((wx - r, y - 2 * r, wx + r, y), fill=IRON, outline=INK, width=line)
    return True


def _musket_stack(d, x, y, w, h, line):
    """Three muskets stood up leaning together, butts out (a stand of arms at a militia drill)."""
    tip = (x, y - h)
    for fx in (-0.4, 0.05, 0.42):
        butt = (x + fx * w, y)
        d.line([butt, tip], fill=INK, width=line * 3)
        d.line([butt, tip], fill=WOOD, width=line * 2)
        bx, by = butt
        d.polygon([(bx - w * 0.05, by), (bx + w * 0.05, by), (bx + (tip[0] - bx) * 0.18, by - h * 0.2)], fill=WOOD, outline=INK, width=max(1, line // 2))
        d.line([(bx + (tip[0] - bx) * 0.35, by - h * 0.35), tip], fill=IRON, width=max(1, line))
    return True


def _yurt(d, x, y, w, h, line, colour, bare):
    """A round felt yurt with a low dome and a door in the side's colour; "yurt-frame" is the same
    tent half packed: the lattice wall and roof poles with the felt rolled up beside it."""
    wall = y - h * 0.5
    if bare:
        d.line([(x - w / 2, y), (x + w / 2, y)], fill=INK, width=line)
        k = 0
        lx = x - w / 2
        while lx < x + w / 2:                         # the criss-cross lattice wall
            d.line([(lx, y), (min(lx + w * 0.1, x + w / 2), wall)], fill=WOOD, width=max(2, line))
            d.line([(lx, wall), (min(lx + w * 0.1, x + w / 2), y)], fill=WOOD, width=max(2, line))
            lx += w * 0.1
        for k in range(7):                           # roof poles to the crown ring
            px = x - w / 2 + k * w / 6
            d.line([(px, wall), (x, y - h)], fill=WOOD, width=max(2, line))
        d.ellipse((x - w * 0.07, y - h - h * 0.05, x + w * 0.07, y - h + h * 0.05), outline=INK, width=line)
        d.rounded_rectangle((x + w * 0.56, y - h * 0.24, x + w * 0.9, y), radius=h * 0.12, fill=FELT, outline=INK, width=line)
        return True
    wall = y - h * 0.52
    rise = h * 0.42
    d.rectangle((x - w / 2, wall, x + w / 2, y), fill=FELT, outline=INK, width=line)
    d.polygon([(x - w * 0.53, wall), (x - w * 0.4, wall - rise * 0.45), (x - w * 0.2, wall - rise * 0.85), (x - w * 0.07, wall - rise),
               (x + w * 0.07, wall - rise), (x + w * 0.2, wall - rise * 0.85), (x + w * 0.4, wall - rise * 0.45), (x + w * 0.53, wall)], fill=_shade(FELT, 0.08), outline=INK, width=line)
    d.line([(x - w / 2, wall), (x + w / 2, wall)], fill=INK, width=line)
    for f in (0.35, 0.7):                            # the ropes round the wall
        d.line([(x - w / 2, wall + (y - wall) * f), (x + w / 2, wall + (y - wall) * f)], fill=_shade(FELT, 0.35), width=max(1, line // 2))
    d.rectangle((x - w * 0.08, wall - rise - h * 0.04, x + w * 0.08, wall - rise), fill=WOOD, outline=INK, width=max(1, line // 2))
    d.rectangle((x - w * 0.09, y - (y - wall) * 0.82, x + w * 0.09, y), fill=colour or (176, 64, 52), outline=INK, width=line)
    return True


def _reeds(d, x, y, w, h, line, rng):
    """A reed bed: tall thin stems with brown heads."""
    for _ in range(int(w / 9)):
        sx = x - w / 2 + rng.uniform(0, w)
        top = y - h * rng.uniform(0.55, 1.0)
        lean = rng.uniform(-0.12, 0.12) * h
        d.line([(sx, y), (sx + lean, top)], fill=(118, 140, 80), width=max(2, line))
        if rng.random() < 0.5:
            d.ellipse((sx + lean - 4, top - 12, sx + lean + 4, top + 4), fill=(140, 100, 62), outline=INK, width=1)
    return True


def _spring(d, x, y, w, h, line, rng):
    """A spring: a pool ringed with stones, a few rings on the water and a stream running off right."""
    d.polygon([(x + w * 0.2, y - h * 0.4), (x + w * 0.5, y - h * 0.2), (x + w * 0.5, y + h * 0.04), (x + w * 0.24, y - h * 0.24)],
              fill=SEA, outline=INK, width=max(1, line // 2))
    d.ellipse((x - w * 0.34, y - h * 0.8, x + w * 0.3, y), fill=SEA, outline=INK, width=line)
    for k in range(3):
        r = w * (0.05 + 0.05 * k)
        d.ellipse((x - r - w * 0.02, y - h * 0.4 - r * 0.32, x + r - w * 0.02, y - h * 0.4 + r * 0.32), outline=_shade(SEA, 0.3), width=max(1, line // 2))
    for k in range(14):
        a = k / 14 * math.tau
        if abs(math.cos(a) - 0.9) < 0.15 and math.sin(a) > -0.2:
            continue                                  # the gap where the stream runs out
        sx, sy = x - w * 0.02 + math.cos(a) * w * 0.33, y - h * 0.4 + math.sin(a) * h * 0.42
        r = w * rng.uniform(0.03, 0.045)
        d.ellipse((sx - r, sy - r * 0.7, sx + r, sy + r * 0.7), fill=STONE, outline=INK, width=max(1, line // 2))
    return True


def _birds(d, x, y, w, h, line, rng):
    for _ in range(5):
        bx, by = x - w / 2 + rng.uniform(0, w), y - rng.uniform(0, h)
        s = rng.uniform(10, 20)
        d.line([(bx - s, by - s * 0.4), (bx, by), (bx + s, by - s * 0.4)], fill=INK, width=max(2, line), joint='curve')
    return True


def _riders(d, x, y, w, h, line, rng, colour, n, flip):
    """A band of small riders at the gallop, in the side's colour; "-r" rides right. Silhouettes only,
    no faces, no weapons raised."""
    coat = colour or (176, 64, 52)
    horse = (122, 90, 66)
    lw = max(1, line // 2)
    for k in range(n):
        u = (k + 0.5) / n
        hx = x - w / 2 + u * w + rng.uniform(-0.02, 0.02) * w
        hy = y - (k % 2) * h * 0.1
        s = min(h * (0.9 if k % 2 else 1.0), w / n * 1.6)
        dr = 1 if flip else -1                        # +1: the horse faces right

        def P(a, b):
            return (hx + dr * a * s, hy - b * s)

        def leg(top, knee, hoof, fill):
            d.line([P(*top), P(*knee), P(*hoof)], fill=INK, width=int(s * 0.07) + 2, joint='curve')
            d.line([P(*top), P(*knee), P(*hoof)], fill=fill, width=int(s * 0.07), joint='curve')
        far = _shade(horse, 0.25)
        leg((-0.26, 0.36), (-0.42, 0.22), (-0.56, 0.12), far)       # hind leg stretched back
        leg((0.26, 0.36), (0.44, 0.26), (0.56, 0.2), far)           # fore leg stretched forward
        (ax, ay), (bx, by) = P(-0.36, 0.56), P(0.34, 0.3)
        d.ellipse((min(ax, bx), ay, max(ax, bx), by), fill=horse, outline=INK, width=lw)   # body
        d.polygon([P(0.2, 0.52), P(0.38, 0.74), P(0.5, 0.76), P(0.62, 0.62), P(0.56, 0.58), P(0.44, 0.62), P(0.34, 0.4)],
                  fill=horse, outline=INK, width=lw)        # neck and head
        d.polygon([P(0.36, 0.74), P(0.4, 0.82), P(0.43, 0.75)], fill=horse, outline=INK, width=1)   # ear
        d.polygon([P(-0.34, 0.5), P(-0.56, 0.6), P(-0.6, 0.5), P(-0.4, 0.42)], fill=_shade(horse, 0.35), outline=INK, width=1)   # tail
        leg((-0.2, 0.36), (-0.32, 0.16), (-0.44, 0.0), horse)       # near hind
        leg((0.24, 0.36), (0.36, 0.14), (0.3, 0.0), horse)          # near fore, tucked
        d.polygon([P(-0.12, 0.54), P(0.08, 0.54), P(0.12, 0.86), P(-0.04, 0.88)], fill=coat, outline=INK, width=lw)   # rider, leaning in
        hc = P(0.06, 0.96)
        r = s * 0.075
        d.ellipse((hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r), fill=(214, 180, 140), outline=INK, width=lw)
        d.chord((hc[0] - r * 1.1, hc[1] - r * 1.3, hc[0] + r * 1.1, hc[1] + r * 0.6), 180, 360, fill=_shade(coat, 0.35), outline=INK, width=1)  # cap
    back = -1 if flip else 1                          # a low dust trail behind the band
    for k in range(4):
        dx = x + back * (w * 0.5 + h * 0.25 * k)
        r = h * (0.08 + 0.03 * k)
        d.ellipse((dx - r, y - r * 1.1, dx + r, y + r * 0.2), fill=(214, 204, 180), outline=INK, width=lw)
    return True


def _scroll_cushion(d, x, y, w, h, line, colour):
    """A low cushion in the side's colour with a rolled letter on it, sealed with plain red wax."""
    cush = colour or (176, 64, 52)
    d.rounded_rectangle((x - w / 2, y - h * 0.42, x + w / 2, y), radius=h * 0.18, fill=cush, outline=INK, width=line)
    for cx in (x - w / 2, x + w / 2):
        d.ellipse((cx - w * 0.04, y - h * 0.1, cx + w * 0.04, y + h * 0.04), fill=GOLD, outline=INK, width=1)
    sy = y - h * 0.42
    d.rectangle((x - w * 0.34, sy - h * 0.34, x + w * 0.34, sy - h * 0.02), fill=PAPER, outline=INK, width=line)
    for cx in (x - w * 0.34, x + w * 0.34):
        d.ellipse((cx - w * 0.04, sy - h * 0.36, cx + w * 0.04, sy), fill=_shade(PAPER, 0.08), outline=INK, width=line)
    d.line([(x, sy - h * 0.34), (x, sy - h * 0.02)], fill=(170, 52, 44), width=line)
    d.ellipse((x - h * 0.1, sy - h * 0.28, x + h * 0.1, sy - h * 0.08), fill=(170, 52, 44), outline=INK, width=line)   # plain seal
    return True


def _candles(d, x, y, w, h, line, rng):
    """Three candles of different heights in brass holders, each with a flame and a glow."""
    for k, (u, s) in enumerate(((-0.3, 0.7), (0.0, 1.0), (0.3, 0.55))):
        cx = x + u * w
        ch = h * 0.62 * s
        gr = w * 0.16
        d.ellipse((cx - gr, y - ch - h * 0.2 - gr, cx + gr, y - ch - h * 0.2 + gr), fill=(250, 226, 150))
        d.rectangle((cx - w * 0.09, y - h * 0.06, cx + w * 0.09, y), fill=GOLD, outline=INK, width=line)
        d.rectangle((cx - w * 0.04, y - h * 0.06 - ch, cx + w * 0.04, y - h * 0.06), fill=(246, 240, 220), outline=INK, width=line)
        fy = y - h * 0.06 - ch
        d.polygon([(cx - w * 0.03, fy - 2), (cx, fy - h * 0.14), (cx + w * 0.03, fy - 2)], fill=FIRE, outline=INK, width=1)
    return True


def _papers(d, x, y, w, h, line, rng):
    """A pile of handwritten pages, the top one with lines of writing, and a quill in an ink pot."""
    for k in range(6):
        off = rng.uniform(-0.05, 0.05) * w
        yy = y - k * h * 0.05
        d.polygon([(x - w * 0.4 + off, yy), (x + w * 0.3 + off, yy - h * 0.04), (x + w * 0.34 + off, yy - h * 0.2), (x - w * 0.36 + off, yy - h * 0.16)],
                  fill=PAPER, outline=INK, width=max(1, line // 2))
    top = y - 5 * h * 0.05
    for k in range(4):
        yy = top - h * (0.05 + 0.03 * k)
        d.line([(x - w * 0.3, yy), (x + w * (0.2 - 0.08 * (k % 2)), yy - h * 0.015)], fill=(70, 60, 80), width=max(1, line // 2))
    px = x + w * 0.42
    d.rectangle((px - w * 0.06, y - h * 0.16, px + w * 0.06, y), fill=(50, 50, 60), outline=INK, width=line)
    d.polygon([(px, y - h * 0.14), (px + w * 0.14, y - h * 0.9), (px + w * 0.06, y - h * 0.86)], fill=(246, 240, 224), outline=INK, width=max(1, line // 2))
    return True


def _ox_cart(d, x, y, w, h, line, colour):
    """A covered farm wagon heaped with crates, pulled by one ox, heading right (west on our page)."""
    body = colour or WOOD
    cx = x - w * 0.12
    d.rectangle((cx - w * 0.3, y - h * 0.52, cx + w * 0.22, y - h * 0.28), fill=body, outline=INK, width=line)
    d.chord((cx - w * 0.3, y - h * 1.0, cx + w * 0.22, y - h * 0.04), 180, 360, fill=SAIL, outline=INK, width=line)   # canvas
    for k in range(1, 4):
        hx = cx - w * 0.3 + k * w * 0.13
        d.line([(hx, y - h * 0.52), (hx, y - h * 0.92 + abs(k - 2) * h * 0.06)], fill=_shade(SAIL, 0.25), width=max(1, line // 2))
    d.rectangle((cx + w * 0.12, y - h * 0.66, cx + w * 0.26, y - h * 0.52), fill=(196, 160, 110), outline=INK, width=line)  # a crate
    for wx in (cx - w * 0.2, cx + w * 0.12):
        r = h * 0.17
        d.ellipse((wx - r, y - 2 * r, wx + r, y), fill=_shade(WOOD, 0.2), outline=INK, width=line)
        for a in range(4):
            t = a / 4 * math.pi
            d.line([(wx - math.cos(t) * r, y - r - math.sin(t) * r), (wx + math.cos(t) * r, y - r + math.sin(t) * r)], fill=INK, width=max(1, line // 2))
    d.line([(cx + w * 0.22, y - h * 0.4), (x + w * 0.42, y - h * 0.54)], fill=INK, width=line)   # the pole
    ox = x + w * 0.36
    hide = (150, 112, 82)
    for lx in (ox - w * 0.12, ox + w * 0.08):                  # far legs
        d.rectangle((lx - w * 0.018, y - h * 0.3, lx + w * 0.018, y), fill=_shade(hide, 0.3), outline=INK, width=max(1, line // 2))
    d.rounded_rectangle((ox - w * 0.17, y - h * 0.52, ox + w * 0.13, y - h * 0.24), radius=h * 0.1, fill=hide, outline=INK, width=line)
    for lx in (ox - w * 0.14, ox + w * 0.1):                   # near legs
        d.rectangle((lx - w * 0.02, y - h * 0.3, lx + w * 0.02, y), fill=hide, outline=INK, width=max(1, line // 2))
    d.polygon([(ox + w * 0.1, y - h * 0.5), (ox + w * 0.2, y - h * 0.44), (ox + w * 0.24, y - h * 0.3), (ox + w * 0.18, y - h * 0.28),
               (ox + w * 0.1, y - h * 0.36)], fill=hide, outline=INK, width=line)     # head, held low
    d.line([(ox + w * 0.15, y - h * 0.47), (ox + w * 0.13, y - h * 0.58), (ox + w * 0.17, y - h * 0.6)], fill=(236, 226, 200), width=line)  # horn
    d.ellipse((ox + w * 0.18 - 3, y - h * 0.42 - 3, ox + w * 0.18 + 3, y - h * 0.42 + 3), fill=INK)
    d.line([(ox - w * 0.17, y - h * 0.48), (ox - w * 0.2, y - h * 0.3)], fill=INK, width=line)   # tail
    d.rectangle((ox + w * 0.04, y - h * 0.58, ox + w * 0.08, y - h * 0.5), fill=WOOD, outline=INK, width=1)   # the yoke
    for k in range(3):                               # mud ruts
        d.arc((x - w * 0.5 + k * w * 0.3, y - 6, x - w * 0.3 + k * w * 0.3, y + 10), 200, 340, fill=MUD, width=line)
    return True


def _chart(d, x, y, w, h, line, rng, table):
    """A sea chart: a parchment sheet with faint coasts and rhumb lines from a compass rose; "chart-table"
    lays it on a long table with a pair of dividers and a ruler beside it."""
    if table:
        d.rectangle((x - w / 2, y - h * 0.3, x + w / 2, y - h * 0.22), fill=(140, 100, 66), outline=INK, width=line)
        for lx in (x - w * 0.44, x + w * 0.44):
            d.rectangle((lx - w * 0.02, y - h * 0.22, lx + w * 0.02, y), fill=(120, 86, 58), outline=INK, width=line)
        sx0, sy0, sx1, sy1 = x - w * 0.36, y - h * 0.95, x + w * 0.3, y - h * 0.3
        d.polygon([(sx0, sy1), (sx0 + w * 0.06, sy0), (sx1 + w * 0.06, sy0), (sx1, sy1)], fill=(240, 226, 190), outline=INK, width=line)
        for k in range(1, 6):                      # the chart's printed grid, still blank of any coast
            u = k / 6
            d.line([(sx0 + (sx1 - sx0) * u, sy1), (sx0 + w * 0.06 + (sx1 - sx0) * u, sy0)], fill=(214, 196, 160), width=max(1, line // 2))
            yy = sy1 + (sy0 - sy1) * u
            d.line([(sx0 + w * 0.06 * u, yy), (sx1 + w * 0.06 * u, yy)], fill=(214, 196, 160), width=max(1, line // 2))
        rx, ry, rr = sx0 + (sx1 - sx0) * 0.78, sy0 + (sy1 - sy0) * 0.78, min(w, h) * 0.06
        for k in range(8):                         # a small compass rose in one corner
            a = k / 8 * math.tau - math.pi / 2
            L = rr * (1.0 if k % 2 == 0 else 0.55)
            d.polygon([(rx + math.cos(a) * L, ry + math.sin(a) * L), (rx + math.cos(a + 0.5) * rr * 0.22, ry + math.sin(a + 0.5) * rr * 0.22),
                       (rx, ry), (rx + math.cos(a - 0.5) * rr * 0.22, ry + math.sin(a - 0.5) * rr * 0.22)],
                      fill=INK if k % 2 == 0 else (196, 170, 120), outline=INK, width=1)
        d.line([(x + w * 0.36, y - h * 0.34), (x + w * 0.48, y - h * 0.66)], fill=INK, width=line * 3)     # ruler
        d.line([(x + w * 0.36, y - h * 0.34), (x + w * 0.48, y - h * 0.66)], fill=(214, 186, 120), width=line * 2)
        hx, hy = x + w * 0.38, y - h * 0.78                                                              # dividers
        d.line([(hx, hy), (hx - w * 0.05, y - h * 0.4)], fill=IRON, width=line)
        d.line([(hx, hy), (hx + w * 0.04, y - h * 0.42)], fill=IRON, width=line)
        d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), fill=GOLD, outline=INK, width=1)
        return True
    x0, y0, x1, y1 = x - w / 2, y - h, x + w / 2, y
    d.rectangle((x0, y0, x1, y1), fill=(240, 226, 190), outline=INK, width=line)
    rx, ry = x0 + w * 0.7, y0 + h * 0.78                 # the rose and its rhumb lines
    for k in range(16):                              # each rhumb runs to the sheet's edge, not past it
        a = k / 16 * math.tau
        ca, sa = math.cos(a), math.sin(a)
        L = min([t for t in ((x1 - rx) / ca if ca > 1e-6 else None, (x0 - rx) / ca if ca < -1e-6 else None,
                             (y1 - ry) / sa if sa > 1e-6 else None, (y0 - ry) / sa if sa < -1e-6 else None) if t is not None])
        d.line([(rx, ry), (rx + ca * L, ry + sa * L)], fill=(206, 186, 150), width=max(1, line // 2))
    coast = (176, 160, 120)
    d.polygon([(x0, y0 + h * 0.12), (x0 + w * 0.22, y0 + h * 0.16), (x0 + w * 0.28, y0 + h * 0.36), (x0 + w * 0.2, y0 + h * 0.52),
               (x0 + w * 0.32, y0 + h * 0.62), (x0 + w * 0.24, y0 + h * 0.86), (x0, y0 + h * 0.95)], fill=coast, outline=INK, width=max(1, line // 2))
    d.polygon([(x1, y0 + h * 0.08), (x1 - w * 0.2, y0 + h * 0.14), (x1 - w * 0.16, y0 + h * 0.3), (x1 - w * 0.26, y0 + h * 0.44),
               (x1 - w * 0.12, y0 + h * 0.6), (x1, y0 + h * 0.62)], fill=coast, outline=INK, width=max(1, line // 2))
    r = min(w, h) * 0.06
    for k in range(8):
        a = k / 8 * math.tau - math.pi / 2
        L = r * (1.0 if k % 2 == 0 else 0.55)
        d.polygon([(rx + math.cos(a) * L, ry + math.sin(a) * L), (rx + math.cos(a + 0.4) * r * 0.25, ry + math.sin(a + 0.4) * r * 0.25),
                   (rx, ry), (rx + math.cos(a - 0.4) * r * 0.25, ry + math.sin(a - 0.4) * r * 0.25)], fill=INK if k % 2 == 0 else (196, 170, 120), outline=INK, width=1)
    return True


def _archive_box(d, x, y, w, h, line, text):
    """A grey archive box, lid off, with a white label and a folded document standing in it."""
    d.rectangle((x - w * 0.3, y - h * 0.95, x + w * 0.24, y - h * 0.5), fill=(238, 230, 206), outline=INK, width=line)
    for k in range(3):
        yy = y - h * (0.86 - 0.08 * k)
        d.line([(x - w * 0.24, yy), (x + w * 0.16, yy)], fill=(120, 104, 86), width=max(1, line // 2))
    d.rectangle((x - w / 2, y - h * 0.62, x + w / 2, y), fill=(150, 154, 160), outline=INK, width=line)
    d.rectangle((x - w * 0.32, y - h * 0.42, x + w * 0.32, y - h * 0.16), fill=(250, 250, 246), outline=INK, width=max(1, line // 2))
    _text_block(d, text or 'ARCHIVE', x - w * 0.32, y - h * 0.42, x + w * 0.32, y - h * 0.16, INK, 'Inter-ExtraBold.otf')
    return True


def _sundial(d, x, y, w, h, line):
    """A garden sundial on a stone pillar: a round brass plate, hour marks and a gnomon casting a shadow."""
    d.rectangle((x - w * 0.12, y - h * 0.6, x + w * 0.12, y), fill=STONE, outline=INK, width=line)
    d.rectangle((x - w * 0.18, y - h * 0.08, x + w * 0.18, y), fill=_shade(STONE, 0.1), outline=INK, width=line)
    d.ellipse((x - w * 0.5, y - h * 0.8, x + w * 0.5, y - h * 0.52), fill=(206, 166, 82), outline=INK, width=line)
    cy = y - h * 0.66
    for k in range(9):
        a = math.pi + k / 8 * math.pi
        d.line([(x + math.cos(a) * w * 0.36, cy + math.sin(a) * h * 0.1), (x + math.cos(a) * w * 0.44, cy + math.sin(a) * h * 0.125)], fill=INK, width=max(1, line // 2))
    d.polygon([(x - w * 0.02, cy), (x + w * 0.02, cy - h * 0.2), (x + w * 0.05, cy)], fill=IRON, outline=INK, width=1)
    d.polygon([(x, cy), (x + w * 0.4, cy + h * 0.06), (x + w * 0.4, cy + h * 0.09), (x, cy + h * 0.02)], fill=(120, 96, 60))   # shadow
    return True


def _clock_face(d, x, y, w, h, line):
    """A big wall clock face, hands at nearly midnight."""
    r = min(w, h) / 2
    cx, cy = x, y - r
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PAPER, outline=INK, width=line * 2)
    for k in range(12):
        a = k / 12 * math.tau
        d.line([(cx + math.sin(a) * r * 0.78, cy - math.cos(a) * r * 0.78), (cx + math.sin(a) * r * 0.9, cy - math.cos(a) * r * 0.9)], fill=INK, width=line)
    for a, L in ((-0.3, 0.5), (-0.05, 0.75)):
        d.line([(cx, cy), (cx + math.sin(a) * r * L, cy - math.cos(a) * r * L)], fill=INK, width=line * 2)
    return True


def _bed(d, x, y, w, h, line, colour):
    """A plain 18th-century bed seen side on: a wooden frame, a high headboard, a cover in the side's colour."""
    d.rectangle((x - w / 2, y - h, x - w * 0.44, y), fill=WOOD, outline=INK, width=line)
    d.rectangle((x + w * 0.44, y - h * 0.6, x + w / 2, y), fill=WOOD, outline=INK, width=line)
    d.rectangle((x - w * 0.44, y - h * 0.5, x + w * 0.44, y - h * 0.3), fill=_shade(WOOD, 0.15), outline=INK, width=line)
    d.rounded_rectangle((x - w * 0.44, y - h * 0.66, x + w * 0.44, y - h * 0.46), radius=h * 0.06, fill=colour or (180, 120, 104), outline=INK, width=line)
    d.ellipse((x - w * 0.42, y - h * 0.76, x - w * 0.22, y - h * 0.6), fill=PAPER, outline=INK, width=line)   # pillow
    return True


def _banner(d, x, y, w, h, line, text):
    """A cloth banner lying torn on the floor: a long strip with painted words and a ripped end."""
    pts = [(x - w / 2, y - h * 0.7), (x + w * 0.3, y - h * 0.9), (x + w * 0.36, y - h * 0.75), (x + w * 0.42, y - h * 0.82),
           (x + w * 0.46, y - h * 0.4), (x + w * 0.38, y - h * 0.3), (x + w * 0.4, y - h * 0.12), (x - w / 2, y)]
    d.polygon(pts, fill=(240, 232, 210), outline=INK, width=line)
    ls = _lines(text)
    for k, s in enumerate(ls[:2]):
        _fit(d, s.upper(), x - w * 0.08, y - h * (0.58 - 0.3 * k), w * 0.72, h * 0.24, (60, 70, 110))
    d.line([(x - w / 2, y - h * 0.7), (x - w / 2 - w * 0.08, y - h * 0.9)], fill=WOOD, width=line * 2)   # the broken pole
    return True


def _painting(d, x, y, w, h, line, rng):
    """A painting in a heavy gilt frame: a crowd of small figures in front of a building, one long
    pale banner over their heads (the 1755 election scene, redrawn plain, no likenesses)."""
    d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=GILT, outline=INK, width=line)
    m = min(w, h) * 0.09
    x0, y0, x1, y1 = x - w / 2 + m, y - h + m, x + w / 2 - m, y - m
    d.rectangle((x0, y0, x1, y1), fill=(170, 186, 176), outline=INK, width=max(1, line // 2))
    d.rectangle((x0, y0 + (y1 - y0) * 0.35, x0 + (x1 - x0) * 0.4, y1), fill=(190, 160, 120), outline=INK, width=1)   # a building
    for k in range(14):
        px = x0 + (x1 - x0) * rng.uniform(0.05, 0.95)
        py = y1 - (y1 - y0) * rng.uniform(0.02, 0.18)
        s = (y1 - y0) * 0.16
        col = [(150, 70, 60), (70, 80, 120), (110, 100, 70), (60, 60, 60)][k % 4]
        d.rectangle((px - s * 0.18, py - s * 0.7, px + s * 0.18, py), fill=col)
        d.ellipse((px - s * 0.13, py - s * 0.98, px + s * 0.13, py - s * 0.72), fill=(220, 186, 150))
    d.polygon([(x0 + (x1 - x0) * 0.42, y0 + (y1 - y0) * 0.42), (x1 - (x1 - x0) * 0.06, y0 + (y1 - y0) * 0.38),
               (x1 - (x1 - x0) * 0.06, y0 + (y1 - y0) * 0.5), (x0 + (x1 - x0) * 0.42, y0 + (y1 - y0) * 0.54)], fill=(244, 238, 222), outline=INK, width=1)
    return True


def _books(d, x, y, w, h, line, rng):
    """A stack of books, each a different colour and width, the top ones leaning."""
    yy = y
    k = 0
    while yy > y - h and k < 9:
        bh = h * rng.uniform(0.08, 0.13)
        bw = w * rng.uniform(0.7, 1.0)
        off = rng.uniform(-0.06, 0.06) * w
        col = [(150, 70, 60), (70, 90, 120), (110, 120, 80), (160, 130, 80), (90, 70, 100)][k % 5]
        d.rectangle((x - bw / 2 + off, yy - bh, x + bw / 2 + off, yy), fill=col, outline=INK, width=max(1, line // 2))
        d.line([(x - bw / 2 + off + 6, yy - bh / 2), (x + bw / 2 + off - 6, yy - bh / 2)], fill=GOLD, width=1)
        yy -= bh
        k += 1
    return True


def _ledger(d, x, y, w, h, line):
    """A big open ledger: ruled money columns on both pages, a few figures in ink."""
    d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=(120, 70, 50), outline=INK, width=line)
    for sx in (-1, 1):
        px0 = x if sx > 0 else x - w * 0.47
        px1 = x + w * 0.47 if sx > 0 else x
        d.rectangle((px0, y - h * 0.94, px1, y - h * 0.06), fill=PAPER, outline=INK, width=max(1, line // 2))
        for k in range(8):
            yy = y - h * (0.84 - 0.1 * k)
            d.line([(px0 + w * 0.02, yy), (px1 - w * 0.02, yy)], fill=(170, 190, 210), width=1)
        d.line([(px1 - w * 0.12, y - h * 0.9), (px1 - w * 0.12, y - h * 0.1)], fill=(200, 80, 70), width=1)
        for k in range(5):
            yy = y - h * (0.8 - 0.1 * k)
            d.line([(px0 + w * 0.04, yy - 4), (px0 + w * (0.2 + 0.05 * (k % 2)), yy - 4)], fill=(70, 60, 80), width=max(1, line // 2))
    return True


def _barrel(d, x, y, w, h, line):
    d.rounded_rectangle((x - w / 2, y - h, x + w / 2, y), radius=w * 0.3, fill=WOOD, outline=INK, width=line)
    for f in (0.2, 0.8):
        d.line([(x - w / 2 + 2, y - h * f), (x + w / 2 - 2, y - h * f)], fill=IRON, width=line)
    for f in (-0.2, 0.15):
        d.line([(x + f * w, y - h + 4), (x + f * w, y - 4)], fill=_shade(WOOD, 0.3), width=max(1, line // 2))
    return True


def _extra2(d, kind, x, y, w, h, line, rng, col, text):
    if kind == 'volcano':
        return _volcano(d, x, y, w, h, line, rng, col)
    if kind in ('corn', 'corn-snow'):
        return _corn(d, x, y, w, h, line, rng, kind == 'corn-snow')
    if kind == 'snowfall':
        return _snowfall(d, x, y, w, h, line, rng)
    if kind in ('globe', 'globe-ball'):
        return _globe(d, x, y, w, h, line, rng, kind == 'globe')
    if kind in ('caravel', 'caravel-l'):
        return _caravel(d, x, y, w, h, line, col, kind == 'caravel-l')
    if kind == 'survey-row':
        return _survey_row(d, x, y, w, h, line)
    if kind == 'wall-calendar':
        return _wall_calendar(d, x, y, w, h, line, text)
    if kind == 'almanac':
        return _almanac(d, x, y, w, h, line, text)
    if kind in ('sign', 'slate', 'poster', 'form'):
        return _board(d, x, y, w, h, line, text, kind)
    if kind == 'survey-line':
        return _survey(d, x, y, w, h, line, rng)
    if kind in ('tripod', 'tripod-down'):
        return _tripod(d, x, y, w, h, line, kind == 'tripod-down')
    if kind == 'wall-map':
        return _wall_map(d, x, y, w, h, line)
    if kind == 'scale-land':
        return _scale_land(d, x, y, w, h, line)
    if kind == 'pines':
        return _pines(d, x, y, w, h, line, rng, col)
    if kind == 'forest':
        return _forest(d, x, y, w, h, line, rng, col)
    if kind == 'adit':
        return _adit(d, x, y, w, h, line, rng)
    if kind == 'ore-cart':
        return _ore_cart(d, x, y, w, h, line, col)
    if kind == 'musket-stack':
        return _musket_stack(d, x, y, w, h, line)
    if kind in ('yurt', 'yurt-frame'):
        return _yurt(d, x, y, w, h, line, col, kind == 'yurt-frame')
    if kind == 'reeds':
        return _reeds(d, x, y, w, h, line, rng)
    if kind == 'spring':
        return _spring(d, x, y, w, h, line, rng)
    if kind == 'birds':
        return _birds(d, x, y, w, h, line, rng)
    if kind in ('riders', 'riders-r', 'riders-many', 'riders-many-r'):
        return _riders(d, x, y, w, h, line, rng, col, 7 if 'many' in kind else 3, kind.endswith('-r'))
    if kind == 'scroll-cushion':
        return _scroll_cushion(d, x, y, w, h, line, col)
    if kind == 'candles':
        return _candles(d, x, y, w, h, line, rng)
    if kind == 'papers':
        return _papers(d, x, y, w, h, line, rng)
    if kind == 'ox-cart':
        return _ox_cart(d, x, y, w, h, line, col)
    if kind in ('chart', 'chart-table'):
        return _chart(d, x, y, w, h, line, rng, kind == 'chart-table')
    if kind == 'archive-box':
        return _archive_box(d, x, y, w, h, line, text)
    if kind == 'sundial':
        return _sundial(d, x, y, w, h, line)
    if kind == 'clock-face':
        return _clock_face(d, x, y, w, h, line)
    if kind == 'bed':
        return _bed(d, x, y, w, h, line, col)
    if kind == 'banner-torn':
        return _banner(d, x, y, w, h, line, text)
    if kind == 'painting':
        return _painting(d, x, y, w, h, line, rng)
    if kind == 'books':
        return _books(d, x, y, w, h, line, rng)
    if kind == 'ledger':
        return _ledger(d, x, y, w, h, line)
    if kind == 'barrel':
        return _barrel(d, x, y, w, h, line)
    return False


# ------------------------------------------------------------------ close-up objects
def _canvas(w, h):
    img = Image.new('RGBA', (int(w * K), int(h * K)), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _shadowed(img):
    out = Image.new('RGBA', (img.width + 12 * K, img.height + 12 * K), (0, 0, 0, 0))
    shadow = Image.new('RGBA', img.size, (30, 24, 18, 110))
    out.paste(shadow, (10 * K, 12 * K), img.getchannel('A'))
    out.paste(img, (0, 0), img)
    return out.resize((out.width // K, out.height // K), Image.LANCZOS)


def object_card(kind, text='', size=420, seed=0, colour=None):
    """One close-up object as an RGBA sprite about `size` px wide, with a hard drop shadow."""
    w = float(size)
    lw = max(3, int(w / 70)) * K
    col = tuple(colour) if colour else None
    if kind == 'letter':
        h = w * 0.72
        img, d = _canvas(w, h)
        d.rectangle((0, 0, w * K - 1, h * K - 1), fill=PAPER, outline=INK, width=lw)
        lines = [s for s in (text or '').split('/') if s.strip()][:3]
        f = _font(w * 0.085 * K, 'OldStandard-Italic.ttf')
        y = h * K * 0.18
        for s in lines:
            d.text((w * K * 0.1, y), s.strip(), font=f, fill=INK)
            y += w * 0.12 * K
        for k in range(len(lines), 5):              # ruled lines of handwriting below the words
            yy = h * K * (0.22 + 0.14 * k)
            d.line((w * K * 0.1, yy, w * K * (0.9 - 0.15 * (k % 2)), yy), fill=(120, 104, 86), width=max(2, lw // 2))
        d.ellipse((w * K * 0.72, h * K * 0.66, w * K * 0.9, h * K * 0.92), fill=col or (170, 52, 44), outline=INK, width=lw)
        return _shadowed(img)
    if kind == 'coin':
        img, d = _canvas(w, w)
        d.ellipse((0, 0, w * K - 1, w * K - 1), fill=col or GOLD, outline=INK, width=lw)
        d.ellipse((w * K * 0.1, w * K * 0.1, w * K * 0.9, w * K * 0.9), outline=_shade(col or GOLD, 0.35), width=lw)
        if text:
            fs = w * 0.32 * K                       # shrink long text so it stays inside the coin (18/12)
            f = _font(fs)
            while d.textlength(text, font=f) > w * K * 0.74 and fs > w * 0.12 * K:
                fs *= 0.9
                f = _font(fs)
            d.text((w * K / 2, w * K / 2), text, font=f, fill=INK, anchor='mm')
        return _shadowed(img)
    if kind == 'cannonball':
        img, d = _canvas(w, w)
        d.ellipse((0, 0, w * K - 1, w * K - 1), fill=col or IRON, outline=INK, width=lw)
        d.ellipse((w * K * 0.2, w * K * 0.16, w * K * 0.42, w * K * 0.36), fill=(140, 140, 150))
        if text:                                   # a size label on a paper tag
            f = _font(w * 0.13 * K)
            tw = d.textlength(text, font=f)
            d.rectangle((w * K / 2 - tw / 2 - 12 * K, w * K * 0.62, w * K / 2 + tw / 2 + 12 * K, w * K * 0.82), fill=PAPER, outline=INK, width=max(2, lw // 2))
            d.text((w * K / 2, w * K * 0.72), text, font=f, fill=INK, anchor='mm')
        return _shadowed(img)
    if kind == 'calendar':
        h = w * 1.05
        img, d = _canvas(w, h)
        d.rectangle((0, 0, w * K - 1, h * K - 1), fill=PAPER, outline=INK, width=lw)
        d.rectangle((0, 0, w * K - 1, h * K * 0.26), fill=col or (200, 70, 58), outline=INK, width=lw)
        top, _, day = (text or '').partition('/')
        if top.strip():
            d.text((w * K / 2, h * K * 0.13), top.strip().upper(), font=_font(w * 0.13 * K), fill=PAPER, anchor='mm')
        d.text((w * K / 2, h * K * 0.62), (day or top).strip() if day else '', font=_font(w * 0.42 * K), fill=INK, anchor='mm')
        for k in (0.25, 0.75):
            d.ellipse((w * K * k - 10 * K, -8 * K, w * K * k + 10 * K, 12 * K), fill=INK)
        return _shadowed(img)
    if kind == 'clock':
        img, d = _canvas(w, w)
        d.ellipse((0, 0, w * K - 1, w * K - 1), fill=PAPER, outline=INK, width=lw * 2)
        c = w * K / 2
        for k in range(12):
            a = k / 12 * math.tau
            d.line((c + math.sin(a) * c * 0.78, c - math.cos(a) * c * 0.78, c + math.sin(a) * c * 0.9, c - math.cos(a) * c * 0.9), fill=INK, width=lw)
        hh, _, mm = (text or '11:00').partition(':')
        try:
            hv, mv = int(hh) % 12, int(mm or 0)
        except ValueError:
            hv, mv = 11, 0
        for ang, L in (((hv + mv / 60) / 12 * math.tau, 0.5), (mv / 60 * math.tau, 0.75)):
            d.line((c, c, c + math.sin(ang) * c * L, c - math.cos(ang) * c * L), fill=INK, width=lw * 2)
        return _shadowed(img)
    if kind == 'hourglass':
        h = w * 1.4
        img, d = _canvas(w, h)
        W_, H_ = w * K, h * K
        d.rectangle((0, 0, W_ - 1, H_ * 0.08), fill=WOOD, outline=INK, width=lw)
        d.rectangle((0, H_ * 0.92, W_ - 1, H_ - 1), fill=WOOD, outline=INK, width=lw)
        d.polygon([(W_ * 0.12, H_ * 0.08), (W_ * 0.88, H_ * 0.08), (W_ * 0.54, H_ / 2), (W_ * 0.88, H_ * 0.92), (W_ * 0.12, H_ * 0.92),
                   (W_ * 0.46, H_ / 2)], fill=(232, 240, 244), outline=INK)
        d.polygon([(W_ * 0.3, H_ * 0.92), (W_ / 2, H_ * 0.7), (W_ * 0.7, H_ * 0.92)], fill=GOLD)
        return _shadowed(img)
    if kind == 'crate':
        img, d = _canvas(w, w * 0.8)
        W_, H_ = w * K, w * 0.8 * K
        d.rectangle((0, 0, W_ - 1, H_ - 1), fill=WOOD, outline=INK, width=lw)
        for k in (0.33, 0.66):
            d.line((0, H_ * k, W_, H_ * k), fill=INK, width=lw // 2)
        d.line((0, 0, W_, H_), fill=INK, width=lw)
        if text:
            f = _font(w * 0.14 * K)
            tw = d.textlength(text, font=f)
            d.rectangle((W_ / 2 - tw / 2 - 10 * K, H_ * 0.38, W_ / 2 + tw / 2 + 10 * K, H_ * 0.62), fill=PAPER, outline=INK, width=lw // 2)
            d.text((W_ / 2, H_ / 2), text, font=f, fill=INK, anchor='mm')
        return _shadowed(img)
    if kind == 'key':
        img, d = _canvas(w, w * 0.42)
        W_, H_ = w * K, w * 0.42 * K
        d.ellipse((0, 0, H_, H_ - 1), fill=col or GOLD, outline=INK, width=lw)
        d.ellipse((H_ * 0.3, H_ * 0.3, H_ * 0.7, H_ * 0.7), fill=(0, 0, 0, 0), outline=INK, width=lw)
        d.rectangle((H_ * 0.95, H_ * 0.4, W_ - 1, H_ * 0.6), fill=col or GOLD, outline=INK, width=lw)
        for k in (0.72, 0.86):
            d.rectangle((W_ * k, H_ * 0.6, W_ * k + H_ * 0.14, H_ * 0.85), fill=col or GOLD, outline=INK, width=lw)
        return _shadowed(img)
    raise ValueError(f'unknown object {kind!r}; one of {", ".join(OBJECTS)}')


if __name__ == '__main__':                          # a contact sheet of every kind: histprops.py OUT.png
    import sys
    import numpy as np
    rows = (len(SETPIECES) + 4) // 5
    top = 220 + rows * 250
    sheet = Image.new('RGB', (1600, top + 520), (241, 232, 210))
    d = ImageDraw.Draw(sheet)
    rng = np.random.default_rng(1)
    for i, k in enumerate(SETPIECES):
        setpiece(d, k, 160 + (i % 5) * 300, 220 + (i // 5) * 250, 220, 160, 4, rng, None, TEXTS.get(k, ''))
    for i, k in enumerate(OBJECTS):
        spr = object_card(k, {'letter': 'Dear sister,/the ships/crossed the hill', 'coin': '7.2M', 'cannonball': '600 KG',
                              'calendar': 'Monday/14', 'clock': '11:00', 'crate': 'ALASKA'}.get(k, ''), 260, i)
        sheet.paste(spr, (40 + (i % 4) * 390, top + (i // 4) * 260 - spr.height // 2 + 60), spr)
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else 'histprops-sheet.png')
