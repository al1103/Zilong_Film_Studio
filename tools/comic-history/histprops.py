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
             'altars', 'parasol', 'scale', 'scale-light', 'headframe', 'chimney', 'mountains')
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
def setpiece(d, kind, x, y, w, h, line, rng, colour=None):
    """Draw one set piece with its base at (x, y). Unknown kinds draw nothing and return False."""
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
    return _extra(d, kind, x, y, w, h, line, rng, col)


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


def _extra(d, kind, x, y, w, h, line, rng, col):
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
        setpiece(d, k, 160 + (i % 5) * 300, 220 + (i // 5) * 250, 220, 160, 4, rng, None)
    for i, k in enumerate(OBJECTS):
        spr = object_card(k, {'letter': 'Dear sister,/the ships/crossed the hill', 'coin': '7.2M', 'cannonball': '600 KG',
                              'calendar': 'Monday/14', 'clock': '11:00', 'crate': 'ALASKA'}.get(k, ''), 260, i)
        sheet.paste(spr, (40 + (i % 4) * 390, top + (i // 4) * 260 - spr.height // 2 + 60), spr)
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else 'histprops-sheet.png')
