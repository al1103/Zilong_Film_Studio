#!/usr/bin/env python3
"""histprops.py — the history lane's sets and close-up objects, drawn in code.

The owner (Dec 18): "mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem".
A history Short leaves the map for real places and things: a wall, ships, a camp,
one person living the consequence, a letter, a coin, a cannonball, a clock.

Two kinds, both flat fills with a thick ink outline like the rest of the comic page:

  setpiece(d, kind, x, y, w, h, line, rng, colour)
      drawn into a scene panel (render.py build_scene), feet at (x, y), w and h in
      panel px. Kinds: wall, tower, ship, boat, tent, house, ice, sea, chain, logs,
      cannon, sun, moon, fire, hill-town.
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
SETPIECES = ('wall', 'tower', 'ship', 'boat', 'tent', 'house', 'ice', 'sea', 'chain', 'logs',
             'cannon', 'sun', 'moon', 'fire', 'hill-town')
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
    if kind == 'palisade':                          # sharpened timbers in a row
        n = max(4, int(w / max(14.0, h * 0.18)))
        step = w / n
        for k in range(n):
            x0 = x - w / 2 + k * step
            top = y - h + (0 if k % 2 == 0 else step * 0.7)
            d.polygon([(x0, y), (x0, top), (x0 + step / 2, top - step * 0.5), (x0 + step, top), (x0 + step, y)], fill=col or WOOD, outline=INK, width=line)
        d.line([(x - w / 2, y - h * 0.5), (x + w / 2, y - h * 0.5)], fill=INK, width=line + 2)
        return True
    if kind == 'trench':
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=(84, 62, 44), outline=INK, width=line)
        return True
    if kind == 'stakes':
        n = max(4, int(w / max(20.0, h * 0.6)))
        for k in range(n):
            sx = x - w / 2 + (k + 0.5) * w / n
            d.polygon([(sx - h * 0.14, y), (sx, y - h), (sx + h * 0.14, y)], fill=col or WOOD, outline=INK, width=line)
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
            f = _font(w * 0.32 * K)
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
    sheet = Image.new('RGB', (1600, 1400), (241, 232, 210))
    d = ImageDraw.Draw(sheet)
    rng = np.random.default_rng(1)
    for i, k in enumerate(SETPIECES):
        setpiece(d, k, 120 + (i % 5) * 300, 220 + (i // 5) * 250, 220, 160, 4, rng, None)
    for i, k in enumerate(OBJECTS):
        spr = object_card(k, {'letter': 'Dear sister,/the ships/crossed the hill', 'coin': '7.2M', 'cannonball': '600 KG',
                              'calendar': 'Monday/14', 'clock': '11:00', 'crate': 'ALASKA'}.get(k, ''), 260, i)
        sheet.paste(spr, (40 + (i % 4) * 390, 900 + (i // 4) * 260 - spr.height // 2 + 100), spr)
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else 'histprops-sheet.png')
