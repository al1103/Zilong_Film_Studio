"""backdrop.py — detailed sets for the 100-day videos (repo owner 23/12: "Nâng cả ba loại").

The flat backgrounds of the habit Shorts, drawn richer: a layered city (far skyline, blocks with
rooftops, windows and balconies, a row of shops and trees), a sky with clouds, paving, kerb, road
and a near verge, wet reflections in the rain, a room wall behind the calendar and a lit floor
behind the bar chart.

Rules the code keeps:
  - the walker, the HUD and the words stay the clearest things in the frame: everything here is
    low in contrast, hazed toward the sky, without ink outlines, a little out of focus;
  - every layer is drawn once from a fixed seed and only slid sideways after that, so nothing
    flickers and a frame costs about what the flat one did;
  - strips wrap: each is drawn on a ring, so a scroll never shows a seam;
  - no lettering, logos or flags on the signs.

"habit": {"detail": true} in opuscraft.config.json turns it on (HABIT_DETAIL=0 draws the old flat
sets for one run). figure.py's Scenes and habit.py's Inside use it when their .detail is set.
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'opuscraft.config.json')


def enabled(env=None):
    """habit.detail in opuscraft.config.json, or HABIT_DETAIL=0/1 for one run."""
    v = (os.environ if env is None else env).get('HABIT_DETAIL', '')
    if v != '':
        return v not in ('0', 'false', 'off')
    try:
        with open(CONFIG, encoding='utf-8') as fh:
            return bool(json.load(fh).get('habit', {}).get('detail', True))
    except (OSError, ValueError):
        return True


# Owner 23/12, "cải thiện workflow và hình ảnh để không loop": every 100-day video showed the same street and the
# same calendar. A video now has a place and a tracker ("habit.place", "habit.tracker", else picked from its name),
# and the place's own seed, so two "shops" videos do not get the same row of shops either.
PLACES = ('shops', 'park', 'river', 'houses')
TRACKERS = ('wall', 'path', 'ring')
_LOOK = {'place': 'shops', 'seed': 0}


def pick_look(brief):
    """(place, tracker, seed) of a brief. tools/variety-check.mjs makes the same choice."""
    h = brief.get('habit', {})
    total = sum(map(ord, str(brief.get('name', ''))))
    place = h.get('place') if h.get('place') in PLACES else PLACES[total % len(PLACES)]
    tracker = h.get('tracker') if h.get('tracker') in TRACKERS else TRACKERS[total % len(TRACKERS)]
    return place, tracker, total % 9973


def set_look(place, seed):
    _LOOK.update(place=place, seed=int(seed))


def look_key():
    return _LOOK['place'], _LOOK['seed']


def mix(a, b, u):
    return tuple(int(round(a[k] + (b[k] - a[k]) * u)) for k in range(3))


def shade(c, k):
    """Lighter (k > 0) or darker (k < 0) by a share of the way to white / black."""
    return mix(c, (255, 255, 255), k) if k >= 0 else mix(c, (0, 0, 0), -k)


# ------------------------------------------------------------------ helpers
_CACHE = {}


def cached(key, make):
    if key not in _CACHE:
        _CACHE[key] = make()
    return _CACHE[key]


def slide(out, img, scroll, y):
    """Composite a wrapping strip so that `scroll` pixels of it have gone past on the left."""
    y = int(round(y))
    h = min(img.height, out.height - y)
    if h <= 0:
        return
    top = max(0, -y)
    off = int(scroll) % img.width
    x = 0
    while x < W:
        w = min(img.width - off, W - x)
        out.alpha_composite(img.crop((off, top, off + w, h)), (x, y + top))
        x += w
        off = 0


def ring(w, h, seed, cells):
    """Smooth noise 0..1 that repeats every w pixels sideways."""
    rng = np.random.RandomState(seed)
    out = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    for k in range(4):
        cx = cells * 2 ** k
        cy = max(2, int(round(cx * h / w)) + 1)
        g = rng.rand(cy + 1, cx).astype(np.float32)
        g = np.concatenate([g[:, -2:], g, g[:, :3]], 1)
        im = Image.fromarray(g, 'F')
        im = im.resize((w, h), Image.BICUBIC, box=(2, 0.2, 2 + cx, cy + 0.8))
        out += amp * np.asarray(im)
        total += amp
        amp *= 0.5
    return out / total


def rgba(col, alpha):
    """A flat colour with a float alpha map 0..1."""
    a = np.zeros(alpha.shape + (4,), np.uint8)
    a[..., :3] = col
    a[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def ramp(top, bot, h, dither=1.0):
    """A vertical gradient with a breath of grain, so big skies and walls do not band."""
    u = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a = np.array(top, np.float32) * (1 - u) + np.array(bot, np.float32) * u
    a = np.repeat(a, W, 1) + np.random.RandomState(5).uniform(-dither, dither, (h, W, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')
    return im.convert('RGBA')


class Ring:
    """Draws on a strip that wraps: a shape near the right edge also shows on the left. 2x supersampled."""

    def __init__(self, w, h, ss=2):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def _xs(self, x0, x1):
        for k in (-1, 0, 1):
            if x1 + k * self.w > 0 and x0 + k * self.w < self.w:
                yield k * self.w

    def rect(self, x0, y0, x1, y1, fill, r=0):
        s = self.ss
        for o in self._xs(x0, x1):
            box = ((x0 + o) * s, y0 * s, (x1 + o) * s - 1, y1 * s - 1)
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            if r:
                self.d.rounded_rectangle(box, r * s, fill=fill)
            else:
                self.d.rectangle(box, fill=fill)

    def oval(self, x0, y0, x1, y1, fill):
        s = self.ss
        for o in self._xs(x0, x1):
            self.d.ellipse(((x0 + o) * s, y0 * s, (x1 + o) * s, y1 * s), fill=fill)

    def poly(self, pts, fill):
        s = self.ss
        xs = [p[0] for p in pts]
        for o in self._xs(min(xs), max(xs)):
            self.d.polygon([((x + o) * s, y * s) for x, y in pts], fill=fill)

    def line(self, pts, fill, width):
        s = self.ss
        xs = [p[0] for p in pts]
        for o in self._xs(min(xs) - width, max(xs) + width):
            self.d.line([((x + o) * s, y * s) for x, y in pts], fill=fill, width=max(1, int(round(width * s))))

    def done(self, blur=0.0):
        im = self.img
        if self.ss > 1:
            im = im.reduce(self.ss)
        if blur:                                    # blur on the ring, so the seam stays shut
            pad = int(blur * 4) + 2
            wide = Image.new('RGBA', (self.w + 2 * pad, self.h))
            wide.paste(im, (pad, 0))
            wide.paste(im.crop((self.w - pad, 0, self.w, self.h)), (0, 0))
            wide.paste(im.crop((0, 0, pad, self.h)), (self.w + pad, 0))
            im = premul_blur(wide, blur).crop((pad, 0, pad + self.w, self.h))
        return im


def premul_blur(im, r):
    """Blur without dark fringes where the picture meets transparency."""
    a = im.split()[3]
    back = Image.new('RGB', im.size)
    back.paste(im.convert('RGB'), (0, 0), a)
    rgb = np.asarray(back.filter(ImageFilter.GaussianBlur(r)), np.float32)
    al = np.asarray(a.filter(ImageFilter.GaussianBlur(r)), np.float32)
    out = np.zeros(rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(rgb * 255.0 / np.maximum(al, 1.0)[..., None], 0, 255)
    out[..., 3] = al
    return Image.fromarray(out, 'RGBA')


def haze(im, col, top, bot):
    """Air between us and a layer: mixes it toward `col`, `top` at its top to `bot` at its foot."""
    a = np.asarray(im).copy()
    k = np.linspace(top, bot, a.shape[0], dtype=np.float32)[:, None, None]
    a[..., :3] = (a[..., :3] * (1 - k) + np.array(col, np.float32) * k).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


# ------------------------------------------------------------------ colours by time of day
TIMES = {
    #        far blocks       near blocks      air at the horizon  glass          lit window       leaves
    'day':  dict(far=(160, 184, 222), near=(136, 160, 200), air=(200, 218, 242), glass=(104, 134, 184),
                 lit=None, leaf=(104, 150, 128), walls=((206, 178, 160), (190, 200, 206), (214, 204, 176), (172, 188, 198), (200, 168, 168)),
                 pave=(152, 152, 163), road=(92, 93, 105), kerb=(204, 204, 210), ink=(70, 82, 112)),
    'dusk': dict(far=(128, 74, 122), near=(82, 50, 102), air=(226, 124, 96), glass=(56, 36, 80),
                 lit=(255, 206, 120), leaf=(62, 52, 82), walls=((118, 70, 96), (96, 66, 108), (132, 82, 92), (84, 62, 104), (110, 62, 86)),
                 pave=(74, 62, 84), road=(44, 38, 58), kerb=(120, 100, 118), ink=(38, 26, 58)),
    'night': dict(far=(42, 40, 80), near=(30, 30, 62), air=(56, 50, 98), glass=(20, 22, 46),
                  lit=(255, 210, 130), leaf=(28, 40, 56), walls=((54, 48, 78), (44, 48, 80), (62, 52, 74), (40, 44, 72), (52, 42, 70)),
                  pave=(58, 58, 76), road=(32, 32, 46), kerb=(92, 92, 114), ink=(18, 18, 36)),
    'rain': dict(far=(48, 55, 76), near=(38, 45, 65), air=(60, 70, 94), glass=(26, 32, 50),
                 lit=(240, 204, 138), leaf=(36, 50, 60), walls=((58, 56, 74), (48, 56, 74), (64, 62, 74), (44, 52, 70), (56, 52, 68)),
                 pave=(62, 66, 84), road=(36, 40, 54), kerb=(98, 104, 124), ink=(20, 24, 38)),
}


# ------------------------------------------------------------------ the sky
def clouds(kind):
    """Two banks of soft cloud on a ring: (strip, height on screen, drift in px a second)."""
    def make():
        w, h = 2 * W, int(0.46 * H)
        n = ring(w, h, 21, 5)
        fine = ring(w, h, 22, 14)
        v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        cover = {'day': 0.50, 'dusk': 0.50, 'night': 0.54, 'rain': 0.36}[kind]
        body = np.clip((n * 0.72 + fine * 0.28 - cover) / 0.16, 0, 1) ** 1.3
        body *= np.clip(v / 0.12, 0, 1) * np.clip((1 - v) / 0.35, 0, 1)
        lit, under = {'day': ((255, 255, 255), (214, 224, 242)), 'dusk': ((255, 190, 140), (150, 84, 128)),
                      'night': ((92, 92, 140), (54, 54, 98)), 'rain': ((84, 94, 118), (40, 48, 68))}[kind]
        up = np.clip((n - np.roll(n, -14, 0)) * 9 + 0.45, 0, 1)[..., None]     # tops catch the light
        a = np.zeros((h, w, 4), np.uint8)
        a[..., :3] = np.array(under, np.float32) * (1 - up) + np.array(lit, np.float32) * up
        a[..., 3] = (body * {'day': 150, 'dusk': 150, 'night': 120, 'rain': 190}[kind]).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return cached(('clouds', kind), make)


def sun(kind):
    def make():
        r = 330
        yy, xx = np.mgrid[0:2 * r, 0:2 * r].astype(np.float32)
        q = np.hypot(xx - r, yy - r)
        col = {'day': (255, 246, 214), 'dusk': (255, 214, 140)}.get(kind, (214, 222, 255))
        disc = {'day': 62, 'dusk': 84}.get(kind, 40)
        a = 0.42 * np.clip(1 - q / r, 0, 1) ** 2.4 + 0.62 * np.clip((disc - q) / 3 + 0.5, 0, 1)
        return rgba(col, np.clip(a, 0, 0.9))
    return cached(('sun', kind), make)


def stars():
    def make():
        im = Image.new('RGBA', (W, int(0.5 * H)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rnd = random.Random(19)
        for _ in range(110):
            x, y, r = rnd.uniform(0, W), rnd.uniform(0, im.height) , rnd.choice((1, 1, 1.6, 2.2))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(226, 232, 255, int(150 * (1 - y / im.height))))
        return im
    return cached(('stars',), make)


def sky(out, kind, t, scroll):
    """Everything over the plain sky colour: a low sun or moon and slow cloud."""
    if kind == 'night':
        out.alpha_composite(stars())
    if kind != 'rain':
        s = sun(kind)
        cx, cy = {'day': (0.80, 0.33), 'dusk': (0.76, 0.47)}.get(kind, (0.82, 0.31))
        x, y = int(cx * W - s.width / 2), int(cy * H - s.height / 2)
        out.alpha_composite(s.crop((0, 0, min(s.width, W - x), s.height)), (x, y))
    slide(out, clouds(kind), t * 14 + scroll * 0.02, int(0.10 * H))


# ------------------------------------------------------------------ the city
def _roof(r, rnd, x, y, w, col):
    """What stands on a flat roof: parapet, water tank, air units, aerials, a stair house."""
    r.rect(x - 3, y - 7, x + w + 3, y + 5, shade(col, 0.10))
    k = rnd.random()
    if k < 0.28:                                    # water tank on legs
        tx = x + w * rnd.uniform(0.25, 0.6)
        for lx in (4, 30):
            r.rect(tx + lx, y - 26, tx + lx + 4, y - 6, shade(col, -0.18))
        r.rect(tx, y - 60, tx + 38, y - 24, shade(col, -0.10), 4)
        r.poly([(tx - 3, y - 58), (tx + 19, y - 74), (tx + 41, y - 58)], shade(col, -0.20))
    elif k < 0.55:                                  # stair house and an aerial
        tx = x + w * rnd.uniform(0.1, 0.5)
        r.rect(tx, y - 34, tx + 0.34 * w, y - 6, shade(col, -0.08))
        r.rect(tx + 8, y - 24, tx + 22, y - 6, shade(col, -0.24))
        ax = x + w * rnd.uniform(0.6, 0.85)
        r.line([(ax, y - 6), (ax, y - 78)], shade(col, -0.2), 3)
        for j in range(3):
            r.line([(ax - 12 + 3 * j, y - 70 + 14 * j), (ax + 12 - 3 * j, y - 70 + 14 * j)], shade(col, -0.2), 2)
    elif k < 0.8:                                   # air units
        for j in range(rnd.randint(2, 3)):
            ux = x + 12 + j * 34
            if ux + 26 < x + w:
                r.rect(ux, y - 25, ux + 26, y - 6, shade(col, 0.05), 3)
                r.oval(ux + 5, y - 22, ux + 21, y - 8, shade(col, -0.16))
    else:                                           # a set-back top floor
        r.rect(x + 0.18 * w, y - 46, x + 0.82 * w, y - 6, shade(col, 0.03))
        r.rect(x + 0.16 * w, y - 52, x + 0.84 * w, y - 44, shade(col, 0.10))
        for j in range(3):
            r.rect(x + (0.26 + 0.19 * j) * w, y - 36, x + (0.36 + 0.19 * j) * w, y - 16, shade(col, -0.2))


def _block(r, rnd, x, w, h, base, c, col, lit):
    """One building: a lit side and a shaded side, floors, one of four window patterns, a roof."""
    y = base - h
    r.rect(x, y, x + w, base, col)
    side = max(14, int(w * 0.16))
    r.rect(x + w - side, y, x + w, base, shade(col, -0.10))     # the face turned from the light
    r.rect(x, y, x + 5, base, shade(col, 0.10))
    _roof(r, rnd, x, y, w, col)
    glass = mix(col, c['glass'], 0.62)
    style = rnd.randrange(4)
    x0, x1 = x + 16, x + w - side - 8
    step = 44 if style != 1 else 52
    for fy in range(int(y + 26), int(base - 30), step):
        if style == 1:                              # ribbon windows with mullions
            r.rect(x0, fy, x1, fy + 24, glass)
            r.rect(x0, fy, x1, fy + 5, shade(glass, 0.14))
            mx = x0 + 24
            while mx < x1 - 6:
                r.rect(mx, fy, mx + 3, fy + 24, col)
                if lit and rnd.random() < 0.16:
                    r.rect(mx - 21, fy + 2, mx - 1, fy + 22, lit)
                mx += 26
            r.rect(x0 - 5, fy + 26, x1 + 5, fy + 30, shade(col, 0.08))
            continue
        n = max(2, int((x1 - x0) // (34 if style == 0 else 40)))
        gap = (x1 - x0) / n
        for j in range(n):
            wx = x0 + j * gap + 0.18 * gap
            ww, wh = gap * 0.62, 28 if style != 3 else 34
            on = lit and rnd.random() < 0.30
            r.rect(wx, fy, wx + ww, fy + wh, mix(glass, lit, 0.86) if on else glass)
            if on:
                if rnd.random() < 0.5:              # a half-drawn curtain
                    r.rect(wx, fy, wx + ww * 0.4, fy + wh, mix(lit, col, 0.45))
            else:
                r.poly([(wx, fy + wh * 0.7), (wx + ww * 0.6, fy), (wx + ww, fy), (wx, fy + wh)], shade(glass, 0.10))
            r.rect(wx - 2, fy + wh, wx + ww + 2, fy + wh + 4, shade(col, 0.12))
            if style == 2 and j % 2 == 0:           # balcony with a rail and sometimes a plant
                r.rect(wx - 7, fy + wh - 2, wx + ww + 7, fy + wh + 4, shade(col, -0.16))
                for q in range(5):
                    r.rect(wx - 6 + q * (ww + 10) / 4, fy + wh - 14, wx - 4 + q * (ww + 10) / 4, fy + wh, shade(col, -0.2))
                r.rect(wx - 7, fy + wh - 16, wx + ww + 7, fy + wh - 13, shade(col, -0.2))
                if rnd.random() < 0.4:
                    r.oval(wx, fy + wh - 22, wx + 14, fy + wh - 8, c['leaf'])


SKY_H = int(0.40 * H)                               # height of the skyline strips; the horizon is their foot


def far_city(kind):
    def make():
        c = TIMES[kind]
        r = Ring(int(1.6 * W), SKY_H, 1)
        rnd = random.Random(31 + _LOOK['seed'])
        x = 0
        while x < r.w - 60:
            w = rnd.randint(64, 130)
            if x + w > r.w - 60:
                w = r.w - x
            h = int(H * rnd.uniform(0.12, 0.27))
            col = shade(c['far'], rnd.uniform(-0.05, 0.05))
            y = SKY_H - h
            r.rect(x, y, x + w, SKY_H, col)
            r.rect(x + w * 0.8, y, x + w, SKY_H, shade(col, -0.06))
            k = rnd.random()
            if k < 0.25:
                r.poly([(x, y), (x + w / 2, y - 40), (x + w, y)], shade(col, -0.03))
            elif k < 0.5:
                r.rect(x + w * 0.3, y - 26, x + w * 0.7, y, col)
                r.rect(x + w * 0.48, y - 76, x + w * 0.52, y - 26, col)
            for fy in range(y + 18, SKY_H, 22):
                for wx in range(x + 9, x + w - 12, 15):
                    if rnd.random() < 0.7:
                        on = c['lit'] and rnd.random() < 0.20
                        r.rect(wx, fy, wx + 7, fy + 10, mix(col, c['lit'], 0.6) if on else shade(col, -0.09))
            x += w - rnd.randint(0, 8)
        return haze(r.done(0.9), c['air'], 0.12, 0.72)
    return cached(('far', kind, look_key()), make)


def _gable(r, rnd, x, w, h, base, c, s, night):
    """A low house with a pitched roof, two windows and a door."""
    wall = rnd.choice(c['walls'])
    y = base - h
    r.rect(x, y, x + w, base, wall)
    r.poly([(x - 14 * s, y + 4), (x + w / 2, y - rnd.uniform(56, 92) * s), (x + w + 14 * s, y + 4)],
           shade(rnd.choice(c['walls']), -0.22))
    warm = c['lit'] or (244, 232, 204)
    for q in (0.18, 0.62):
        on = night and rnd.random() < 0.5
        r.rect(x + q * w, y + h * 0.22, x + (q + 0.2) * w, y + h * 0.50, warm if on else mix(wall, c['glass'], 0.6))
    r.rect(x + 0.41 * w, base - h * 0.38, x + 0.57 * w, base, shade(wall, -0.3), 3)


def near_park(kind):
    """A tree line in place of the near buildings."""
    def make():
        c = TIMES[kind]
        r = Ring(2 * W, SKY_H)
        rnd = random.Random(53 + _LOOK['seed'])
        x = 0
        while x < r.w - 150:
            _tree(r, rnd, x + 75, SKY_H - rnd.uniform(0, 60), rnd.uniform(1.5, 2.6),
                  shade(c['leaf'], rnd.uniform(-0.12, 0.10)), shade(c['ink'], 0.1))
            x += rnd.uniform(90, 190)
        r.rect(0, SKY_H - 90, r.w, SKY_H, shade(c['leaf'], -0.16))
        return haze(r.done(0.8), c['air'], 0.0, 0.34)
    return cached(('nearpark', kind, look_key()), make)


def near_river(kind):
    """Water up to the horizon with light on it; the far town stands on the other bank."""
    def make():
        c = TIMES[kind]
        r = Ring(2 * W, SKY_H)
        rnd = random.Random(59 + _LOOK['seed'])
        top = SKY_H - int(0.13 * H)
        water = mix(c['glass'], c['air'], 0.25)
        r.rect(0, top, r.w, SKY_H, water)
        r.rect(0, top, r.w, top + 12, shade(water, -0.22))
        light = c['lit'] or (255, 248, 226)
        for _ in range(230):
            y = rnd.uniform(top + 20, SKY_H - 6)
            x = rnd.uniform(0, r.w - 90)
            r.rect(x, y, x + rnd.uniform(24, 80), y + 3, mix(water, light, rnd.uniform(0.2, 0.55)))
        return r.done(0.7)
    return cached(('nearriver', kind, look_key()), make)


def near_houses(kind):
    def make():
        c = TIMES[kind]
        r = Ring(2 * W, SKY_H)
        rnd = random.Random(67 + _LOOK['seed'])
        x = 20
        while x < r.w - 280:
            w = rnd.uniform(170, 260)
            _gable(r, rnd, x, w, H * rnd.uniform(0.09, 0.14), SKY_H, c, 1.0, c['lit'] is not None)
            x += w + rnd.uniform(30, 90)
            if rnd.random() < 0.4:
                _tree(r, rnd, x - 30, SKY_H, rnd.uniform(1.2, 1.7), shade(c['leaf'], rnd.uniform(-0.08, 0.08)), shade(c['ink'], 0.1))
                x += 40
        return haze(r.done(0.6), c['air'], 0.0, 0.40)
    return cached(('nearhouses', kind, look_key()), make)


NEAR = {'park': near_park, 'river': near_river, 'houses': near_houses}


def near_city(kind):
    def make():
        c = TIMES[kind]
        r = Ring(2 * W, SKY_H)
        rnd = random.Random(7 + _LOOK['seed'])
        x = 0
        while x < r.w - 40:
            w = rnd.randint(130, 236)
            if x + w > r.w - 90:
                w = r.w - x
            h = int(H * rnd.uniform(0.15, 0.315))
            _block(r, rnd, x, w, h, SKY_H, c, shade(c['near'], rnd.uniform(-0.07, 0.10)), c['lit'])
            x += w + rnd.choice((0, 0, 6, 26))
        return haze(r.done(0.6), c['air'], 0.0, 0.42)
    return cached(('near', kind, look_key()), make)


def city(out, kind, horizon, scroll, rise=0):
    """The two far layers of the town, the back one slower."""
    y = horizon - SKY_H + rise
    slide(out, far_city(kind), scroll * 0.55, y)
    slide(out, NEAR.get(_LOOK['place'], near_city)(kind), scroll, y)


def _tree(r, rnd, x, base, s, leaf, trunk):
    h = 190 * s
    r.poly([(x - 6 * s, base), (x + 6 * s, base), (x + 4 * s, base - h * 0.55), (x - 4 * s, base - h * 0.55)], trunk)
    r.line([(x, base - h * 0.42), (x + 26 * s, base - h * 0.64)], trunk, 5 * s)
    blobs = [(rnd.uniform(-46, 46) * s, -h * rnd.uniform(0.55, 1.0), rnd.uniform(26, 44) * s) for _ in range(13)]
    for tone, dx, dy, k in ((-0.16, 5, 9, 1.0), (0.0, 0, 0, 0.92), (0.12, -7, -9, 0.6)):
        for bx, by, br in blobs:
            q = br * k
            r.oval(x + bx + dx * s - q, base + by + dy * s - q * 0.86, x + bx + dx * s + q, base + by + dy * s + q * 0.86,
                   shade(leaf, tone))
    for _ in range(26):                             # single leaves on the lit side
        bx, by, br = rnd.choice(blobs)
        px, py = x + bx + rnd.uniform(-br, br * 0.5), base + by + rnd.uniform(-br, br * 0.4) * 0.8
        r.oval(px - 4 * s, py - 3 * s, px + 4 * s, py + 3 * s, shade(leaf, 0.2))


def _shop(r, rnd, x, w, h, base, c, s, night):
    """A two-storey shop: windows and shutters above, a sign board, striped awning, lit shop window, door."""
    wall = rnd.choice(c['walls'])
    y = base - h
    r.rect(x, y, x + w, base, wall)
    r.rect(x + w - 10 * s, y, x + w, base, shade(wall, -0.12))
    r.rect(x - 4 * s, y - 9 * s, x + w + 4 * s, y + 6 * s, shade(wall, 0.16))
    r.rect(x, y + 6 * s, x + w, y + 12 * s, shade(wall, -0.10))
    glass = mix(wall, c['glass'], 0.55)
    warm = c['lit'] or (244, 232, 204)
    n = max(2, int(w // (62 * s)))
    up_h = h * 0.26
    for j in range(n):                              # upper floor
        gx = x + (j + 0.5) * w / n
        ww = 13 * s
        uy = y + h * 0.13
        on = night and rnd.random() < 0.4
        r.rect(gx - ww - 3 * s, uy - 3 * s, gx + ww + 3 * s, uy + up_h + 3 * s, shade(wall, 0.18))
        r.rect(gx - ww, uy, gx + ww, uy + up_h, mix(glass, warm, 0.7) if on else glass)
        r.rect(gx - 1.5 * s, uy, gx + 1.5 * s, uy + up_h, shade(wall, 0.18))
        sh = shade(wall, -0.2)
        for q in (-1, 1):
            a = gx + q * (ww + 10 * s)
            r.rect(a - 6 * s, uy, a + 6 * s, uy + up_h, sh)
            for v in range(5):
                r.rect(a - 5 * s, uy + (v + 0.4) * up_h / 5, a + 5 * s, uy + (v + 0.62) * up_h / 5, shade(sh, 0.1))
    sy = y + h * 0.47                               # sign board: a plain shape, never letters
    tint = mix(wall, rnd.choice(((180, 84, 70), (70, 120, 118), (196, 150, 74), (92, 98, 150))), 0.45 if not night else 0.3)
    r.rect(x + 8 * s, sy, x + w - 16 * s, sy + h * 0.085, tint, 3 * s)
    r.rect(x + 20 * s, sy + h * 0.034, x + w * 0.6, sy + h * 0.052, shade(tint, 0.35), 2 * s)
    r.oval(x + w - 46 * s, sy + h * 0.02, x + w - 32 * s, sy + h * 0.066, shade(tint, 0.35))
    ay, ah = sy + h * 0.095, h * 0.085              # striped awning with a scalloped edge
    cols = max(5, int(w // (17 * s)))
    cw = (w - 8 * s) / cols
    for j in range(cols):
        fill = shade(tint, 0.42) if j % 2 else tint
        a = x + 2 * s + j * cw
        r.poly([(a + 4 * s, ay), (a + cw + 4 * s, ay), (a + cw, ay + ah), (a, ay + ah)], fill)
        r.oval(a, ay + ah - cw * 0.35, a + cw, ay + ah + cw * 0.4, fill)
    r.rect(x + 4 * s, ay + ah + cw * 0.4, x + w - 12 * s, ay + ah + cw * 0.4 + 9 * s, shade(wall, -0.22))
    gy = ay + ah + cw * 0.4 + 6 * s                 # shop window with goods, then the door
    dw = 40 * s
    left = rnd.random() < 0.5
    dx = x + 14 * s if left else x + w - dw - 22 * s
    wx0, wx1 = (dx + dw + 12 * s, x + w - 20 * s) if left else (x + 14 * s, dx - 12 * s)
    inside = mix(glass, warm, 0.72 if night else 0.22)
    r.rect(wx0 - 3 * s, gy, wx1 + 3 * s, base - 16 * s, shade(wall, -0.25))
    r.rect(wx0, gy + 3 * s, wx1, base - 20 * s, inside)
    qx = wx0 + 8 * s
    while qx < wx1 - 20 * s:                        # goods on two shelves
        for shelf in (0.52, 0.94):
            fy = gy + (base - 20 * s - gy) * shelf
            gh = rnd.uniform(10, 24) * s
            r.rect(qx, fy - gh, qx + rnd.uniform(9, 15) * s, fy, mix(inside, rnd.choice(c['walls']), 0.8), 2 * s)
        qx += 20 * s
    r.rect(wx0, gy + (base - 20 * s - gy) * 0.52, wx1, gy + (base - 20 * s - gy) * 0.52 + 3 * s, shade(wall, -0.2))
    r.poly([(wx0 + 6 * s, base - 22 * s), (wx0 + 40 * s, gy + 4 * s), (wx0 + 56 * s, gy + 4 * s), (wx0 + 22 * s, base - 22 * s)],
           shade(inside, 0.14))
    door = shade(tint, -0.18)
    r.rect(dx - 3 * s, gy, dx + dw + 3 * s, base - 3 * s, shade(wall, 0.12))
    r.rect(dx, gy + 3 * s, dx + dw, base - 3 * s, door)
    r.rect(dx + 7 * s, gy + 10 * s, dx + dw - 7 * s, gy + (base - gy) * 0.55, mix(door, inside, 0.7))
    r.oval(dx + dw - 9 * s, base - 34 * s, dx + dw - 4 * s, base - 29 * s, shade(door, 0.45))
    if rnd.random() < 0.7:                          # a pot by the door
        px = dx + (dw + 12 * s if left else -12 * s)
        r.poly([(px - 9 * s, base - 20 * s), (px + 9 * s, base - 20 * s), (px + 7 * s, base), (px - 7 * s, base)], shade(wall, -0.3))
        for a in range(6):
            r.oval(px - 15 * s + a * 4 * s, base - (34 + 9 * (a % 3)) * s, px - 1 * s + a * 4 * s, base - (18 + 6 * (a % 2)) * s,
                   shade(c['leaf'], 0.06 * (a % 3)))


def row_behind(kind, s=1.0, blur=0.9):
    """What stands right behind the pavement in this video's place (shops() is the town-centre one)."""
    place = _LOOK['place']
    if place == 'shops':
        return shops(kind, s, blur)

    def make():
        c = TIMES[kind]
        night = c['lit'] is not None
        h = int(330 * s)
        r = Ring(int(max(2.4 * W, 1500 * s)), h, 2 if s <= 1.2 else 1)
        rnd = random.Random(71 + _LOOK['seed'])
        base = h - 1
        x = 0
        if place == 'park':                         # hedge, trees and a bench now and then
            while x < r.w - 180 * s:
                g = rnd.uniform(120, 240) * s
                for q in range(int(g // (18 * s))):
                    r.oval(x + q * 18 * s, base - rnd.uniform(52, 70) * s, x + q * 18 * s + 34 * s, base - 8 * s,
                           shade(c['leaf'], rnd.uniform(-0.14, 0.06)))
                _tree(r, rnd, x + g * 0.5, base - 14 * s, rnd.uniform(0.9, 1.35) * s,
                      shade(c['leaf'], rnd.uniform(-0.08, 0.10)), shade(c['ink'], 0.1))
                x += g
                if rnd.random() < 0.35 and x < r.w - 180 * s:
                    wood = shade(c['walls'][0], -0.35)
                    for yy in (58, 40):
                        r.rect(x + 14 * s, base - yy * s, x + 134 * s, base - (yy - 10) * s, wood, 3)
                    for xx in (26, 118):
                        r.rect(x + xx * s, base - 32 * s, x + (xx + 7) * s, base, shade(c['ink'], 0.1))
                    x += 160 * s
        elif place == 'river':                      # a railing: the water shows through
            rail = shade(c['ink'], 0.16)
            step = 74 * s
            r.rect(0, base - 118 * s, r.w, base - 106 * s, rail)
            r.rect(0, base - 66 * s, r.w, base - 60 * s, rail)
            r.rect(0, base - 14 * s, r.w, base, shade(c['pave'], -0.16))
            for q in range(int(r.w // step)):
                r.rect(q * step, base - 126 * s, q * step + 9 * s, base, rail)
                if q % 7 == 3:
                    r.oval(q * step - 6 * s, base - 144 * s, q * step + 15 * s, base - 124 * s, shade(rail, 0.12))
        else:                                       # houses behind a picket fence
            while x < r.w - 300 * s:
                w = rnd.uniform(200, 270) * s
                _gable(r, rnd, x + 24 * s, w - 48 * s, rnd.uniform(150, 215) * s, base, c, s, night)
                x += w + rnd.uniform(10, 60) * s
            for q in range(int(r.w // (30 * s))):
                px = q * 30 * s
                r.poly([(px, base - 56 * s), (px + 8 * s, base - 68 * s), (px + 16 * s, base - 56 * s)], shade(c['walls'][0], 0.14))
                r.rect(px, base - 56 * s, px + 16 * s, base, shade(c['walls'][0], 0.14))
        im = haze(r.done(blur), c['air'], 0.30, 0.16)
        return haze(im, c['pave'], 0.0, 0.12)
    return cached(('row', place, kind, round(s, 2), blur, _LOOK['seed']), make)


def shops(kind, s=1.0, blur=0.9):
    """The row behind the pavement: shops, trees, a garden wall with a hedge, a bench. Returns the strip; its foot
    is the back edge of the pavement."""
    def make():
        c = TIMES[kind]
        night = c['lit'] is not None
        h = int(330 * s)
        r = Ring(int(max(2.4 * W, 1500 * s)), h, 2 if s <= 1.2 else 1)
        rnd = random.Random(12 + _LOOK['seed'])
        base = h - 1
        x, k = 0, 0
        while x < r.w - 40 * s:
            w = rnd.uniform(190, 262) * s
            last = x + w > r.w - 250 * s
            if last:
                w = r.w - x
            if k % 3 == 2 and not last:             # a gap: garden wall, hedge, trees
                g = rnd.uniform(200, 250) * s
                r.rect(x, base - 52 * s, x + g, base, shade(c['walls'][1], -0.14))
                for q in range(int(g // (30 * s)) + 1):
                    r.rect(x + q * 30 * s, base - 52 * s, x + q * 30 * s + 2 * s, base, shade(c['walls'][1], -0.24))
                r.rect(x - 3 * s, base - 60 * s, x + g + 3 * s, base - 51 * s, shade(c['walls'][1], 0.06))
                for q in range(int(g // (15 * s))):
                    r.oval(x + q * 15 * s - 5 * s, base - rnd.uniform(86, 96) * s, x + q * 15 * s + 24 * s, base - 54 * s,
                           shade(c['leaf'], rnd.uniform(-0.12, 0.08)))
                _tree(r, rnd, x + g * 0.3, base - 20 * s, 1.25 * s, shade(c['leaf'], -0.04), shade(c['ink'], 0.1))
                _tree(r, rnd, x + g * 0.78, base - 20 * s, 1.0 * s, shade(c['leaf'], 0.05), shade(c['ink'], 0.1))
                x += g
            else:
                _shop(r, rnd, x, w, rnd.uniform(232, 286) * s, base, c, s, night)
                x += w + (0 if last else rnd.choice((0, 0, 5)) * s)
            k += 1
        im = haze(r.done(blur), c['air'], 0.30, 0.16)
        return haze(im, c['pave'], 0.0, 0.12)
    return cached(('shops', kind, round(s, 2), blur, _LOOK['seed']), make)


# ------------------------------------------------------------------ the ground
def pavement(kind, tile, h, lean=40):
    """Paving on a ring: slabs with their own tone, joints that follow the old slant, grit, a drain
    cover, leaves, the shade of the shops at the back."""
    def make():
        c = TIMES[kind]
        n = max(4, int(math.ceil(1.7 * W / tile)))
        n += n % 2
        w = n * tile
        r = Ring(w, h)
        rnd = random.Random(4)
        rows = [0, 0.26, 0.58, 1.0]
        for a, b in zip(rows, rows[1:]):
            for k in range(-1, n + 1):
                x = k * tile + (tile / 2 if a == 0.26 else 0)
                col = shade(c['pave'], random.Random((k % n) * 31 + int(a * 100)).uniform(-0.07, 0.06))
                pts = [(x - lean * a, a * h), (x + tile - lean * a, a * h), (x + tile - lean * b, b * h), (x - lean * b, b * h)]
                r.poly(pts, col)
                r.line([pts[0], pts[3]], shade(c['pave'], -0.17), 2.4)
                r.line([(pts[0][0] + 3, pts[0][1]), (pts[3][0] + 3, pts[3][1])], shade(c['pave'], 0.09), 1.4)
            r.rect(0, a * h - 1, w, a * h + 1.6, shade(c['pave'], -0.16))
            r.rect(0, a * h + 1.6, w, a * h + 3, shade(c['pave'], 0.08))
        for _ in range(int(w / 260)):               # hair cracks
            x, y = rnd.uniform(0, w), rnd.uniform(0.3, 0.9) * h
            pts = [(x, y)]
            for _ in range(4):
                pts.append((pts[-1][0] + rnd.uniform(8, 22), pts[-1][1] + rnd.uniform(-7, 9)))
            r.line(pts, shade(c['pave'], -0.18), 1.4)
        dx = 0.63 * w                               # a cast-iron cover
        r.oval(dx, 0.62 * h, dx + 120, 0.62 * h + 34, shade(c['pave'], -0.28))
        for q in range(5):
            r.line([(dx + 22 + q * 18, 0.62 * h + 8), (dx + 16 + q * 18, 0.62 * h + 26)], shade(c['pave'], -0.12), 3)
        for _ in range(int(w / 90)):                # fallen leaves
            x, y = rnd.uniform(0, w), rnd.uniform(0.12, 0.95) * h
            r.poly([(x, y), (x + 8, y - 4), (x + 15, y + 1), (x + 7, y + 4)], mix(c['pave'], (196, 140, 70), 0.40))
        im = r.done()
        a = np.asarray(im).copy().astype(np.float32)
        g = np.random.RandomState(8).normal(0, 1, (h, w)).astype(np.float32)
        blot = ring(w, h, 9, 9) - 0.5
        edge = np.clip(1 - np.linspace(0, 1, h, dtype=np.float32) / 0.30, 0, 1)[:, None] ** 1.5
        a[..., :3] *= (1 + 0.022 * g + 0.20 * blot - 0.26 * edge)[..., None]
        a[..., 3] = 255
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return cached(('pave', kind, tile, h), make)


def kerb(kind, tile):
    """Kerb stones, 34 px: a lit top edge, a front face, the gutter's shade."""
    def make():
        c = TIMES[kind]
        w = tile * 2 * max(3, int(math.ceil(0.8 * W / tile)))
        r = Ring(w, 40)
        r.rect(0, 0, w, 9, shade(c['kerb'], 0.10))
        r.rect(0, 9, w, 27, shade(c['kerb'], -0.14))
        for x in range(0, w, tile * 2):
            r.rect(x, 0, x + 3, 27, shade(c['kerb'], -0.34))
            r.rect(x + 3, 0, x + 5, 27, shade(c['kerb'], 0.16))
        r.rect(0, 27, w, 40, shade(c['road'], -0.30))
        return r.done()
    return cached(('kerb', kind, tile), make)


def road(kind, h):
    """Asphalt from the gutter down: grain, worn wheel tracks, a patch, a broken centre line, a drain."""
    def make():
        c = TIMES[kind]
        w = 1920
        r = Ring(w, h)
        r.rect(0, 0, w, h, c['road'])
        r.poly([(300, 0.02 * h), (620, 0.02 * h), (590, 0.15 * h), (250, 0.15 * h)], shade(c['road'], -0.10))
        ly, lh = 0.36 * h, max(12, 0.045 * h)
        mark = mix(c['road'], (236, 232, 214), 0.50)
        for x in range(0, w, 384):
            r.poly([(x + 18, ly), (x + 226, ly), (x + 208, ly + lh), (x, ly + lh)], mark)
        for x in (1080,):                           # drain grate at the gutter
            r.rect(x, 4, x + 150, 34, shade(c['road'], -0.45), 4)
            for q in range(9):
                r.rect(x + 9 + q * 16, 7, x + 14 + q * 16, 31, shade(c['road'], 0.16))
        rnd = random.Random(14)
        for _ in range(9):
            x, y = rnd.uniform(0, w), rnd.uniform(0.05, 0.9) * h
            pts = [(x, y)]
            for _ in range(6):
                pts.append((pts[-1][0] + rnd.uniform(18, 46), pts[-1][1] + rnd.uniform(-12, 14)))
            r.line(pts, shade(c['road'], -0.22), 2.2)
        im = r.done()
        a = np.asarray(im).astype(np.float32).copy()
        rs = np.random.RandomState(15)
        fine = rs.normal(0, 1, (h, w)).astype(np.float32)
        chips = (rs.rand(h, w) > 0.994).astype(np.float32)
        blot = ring(w, h, 16, 8) - 0.5
        v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        wear = np.exp(-((v - 0.20) / 0.06) ** 2) + np.exp(-((v - 0.62) / 0.09) ** 2)
        a[..., :3] *= (1 + 0.035 * fine + 0.24 * blot + 0.07 * wear - 0.26 * v ** 2)[..., None]
        a[..., :3] += (chips * 26)[..., None]
        a[..., 3] = 255
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return cached(('road', kind, h), make)


def verge(kind):
    """The near side of the street, closest to the lens and out of focus: grass, stalks and flowers
    along the bottom edge (nothing is written that low), sliding faster than the walker."""
    def make():
        c = TIMES[kind]
        w, h = 1800, 260
        r = Ring(w, h, 1)
        rnd = random.Random(23)
        leaf = mix(c['leaf'], c['ink'], 0.36)
        for x in range(-20, w, 26):                 # a low hedge in clumps, darker at the root
            q = rnd.uniform(34, 58)
            y = h - 62 - 26 * math.sin(x / w * 6.283 * 4) ** 2
            r.oval(x - q, y - q * 0.8, x + q, y + q * 1.2, shade(leaf, rnd.uniform(-0.20, -0.06)))
            r.oval(x - q * 0.7, y - q * 0.74, x + q * 0.5, y + q * 0.2, shade(leaf, rnd.uniform(0.0, 0.12)))
        r.rect(0, h - 60, w, h, shade(leaf, -0.18))
        for _ in range(230):                        # blades and stalks over it
            x = rnd.uniform(0, w)
            tall, bend, q = rnd.uniform(90, 190), rnd.uniform(-34, 34), rnd.uniform(6, 11)
            r.poly([(x - q, h), (x + q, h), (x + bend, h - tall)], shade(leaf, rnd.uniform(-0.18, 0.18)))
        for _ in range(26):
            x, y = rnd.uniform(0, w), h - rnd.uniform(100, 180)
            col = mix(leaf, rnd.choice(((250, 214, 120), (244, 160, 150), (236, 236, 244))), 0.55)
            r.oval(x - 12, y - 10, x + 12, y + 10, col)
        return r.done(4.5)
    return cached(('verge', kind), make)


def _lamp(kind, on, tall):
    """A lamp post with a base, a curved arm and a lantern; origin (90, tall) is the foot."""
    def make():
        im = Image.new('RGBA', (440, (tall + 140) * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ink = (30, 30, 46) if kind != 'day' else (62, 70, 94)
        x, y0, y1 = 180, 140, (tall + 70) * 2
        d.rectangle((x - 14, y0, x + 14, y1), fill=ink)
        d.rectangle((x - 14, y0, x - 7, y1), fill=shade(ink, 0.18))
        for yy, r, h in ((y1 - 90, 24, 90), (y1 - 104, 30, 18), (y1 - 14, 34, 14), (y0 + 150, 20, 12), (y0 + 40, 20, 12)):
            d.rounded_rectangle((x - r, yy, x + r, yy + h), 6, fill=ink)
            d.rectangle((x - r + 3, yy + 2, x - r + 9, yy + h - 2), fill=shade(ink, 0.18))
        d.line([(x, y0 + 60), (x + 30, y0 + 4), (x + 90, y0 - 34), (x + 150, y0 - 40)], fill=ink, width=20, joint='curve')
        d.polygon([(x + 100, y0 - 38), (x + 124, y0 - 66), (x + 190, y0 - 66), (x + 214, y0 - 38)], fill=ink)
        d.rounded_rectangle((x + 108, y0 - 40, x + 206, y0 + 4), 18, fill=(255, 230, 170) if on else shade(ink, 0.45))
        return im.reduce(2)
    return cached(('lamp', kind, on, tall), make)


def furniture(kind, s=1.0):
    """What stands at the back of the pavement between two lamp posts: a bench, a bin, a planter, a bicycle."""
    def make():
        c = TIMES[kind]
        w, h = int(640 * s), int(150 * s)
        r = Ring(w, h, 2)
        ink = mix(c['ink'], c['air'], 0.18)
        wood = mix((164, 116, 80), c['air'], 0.30) if c['lit'] is None else mix((110, 76, 70), c['ink'], 0.35)
        b = h - 2
        for y in (-86, -70, -54):                   # bench
            r.rect(20 * s, b + y * s, 210 * s, b + (y + 11) * s, wood, 3 * s)
            r.rect(20 * s, b + y * s, 210 * s, b + (y + 3) * s, shade(wood, 0.16))
        r.rect(12 * s, b - 40 * s, 218 * s, b - 30 * s, shade(wood, 0.08), 3 * s)
        for x in (32, 190):
            r.rect(x * s, b - 88 * s, (x + 7) * s, b, ink)
            r.rect((x - 8) * s, b - 5 * s, (x + 16) * s, b, ink)
        r.rect(262 * s, b - 78 * s, 308 * s, b, mix(ink, c['leaf'], 0.35), 5 * s)      # bin
        r.rect(257 * s, b - 86 * s, 313 * s, b - 74 * s, ink, 4 * s)
        for q in range(4):
            r.rect((270 + q * 10) * s, b - 64 * s, (273 + q * 10) * s, b - 10 * s, shade(ink, 0.12))
        r.poly([(352 * s, b - 46 * s), (462 * s, b - 46 * s), (450 * s, b), (364 * s, b)], shade(c['walls'][0], -0.18))   # planter
        r.rect(346 * s, b - 54 * s, 468 * s, b - 42 * s, shade(c['walls'][0], -0.06), 3 * s)
        rnd = random.Random(2)
        for _ in range(34):
            x, y = rnd.uniform(350, 464), rnd.uniform(56, 104)
            q = rnd.uniform(8, 17)
            r.oval((x - q) * s, b - (y + q * 0.7) * s, (x + q) * s, b - (y - q * 0.7) * s, shade(c['leaf'], rnd.uniform(-0.18, 0.14)))
        for _ in range(9):
            x, y = rnd.uniform(356, 458), rnd.uniform(66, 112)
            r.oval((x - 5) * s, b - (y + 5) * s, (x + 5) * s, b - (y - 5) * s, mix((240, 150, 130), c['air'], 0.25))
        return r.done(0.5)
    return cached(('furn', kind, round(s, 2)), make)


def street(out, t, kind, dist, hf, foot_y, lamps_on, glow, near):
    """The set of Scenes.street from the shops down, everything sliding with the walker's `dist`.
    `near` is how close the lens is (hf against the usual figure height): the shoe close-up sees the
    shops bigger and softer."""
    pave_top = int(foot_y - 0.07 * hf)
    curb = int(foot_y + 0.05 * H)
    tile = max(60, int(0.28 * hf))
    s = min(2.1, max(0.86, near))
    row = row_behind(kind, s, 0.9 if near < 1.5 else 5.0)
    slide(out, row, dist * 0.46, pave_top - row.height + 2)
    # the pavement and all that stands on it move together, exactly with the planted foot
    slide(out, pavement(kind, tile, curb - pave_top), dist, pave_top)
    slide(out, kerb(kind, tile), dist, curb)
    r = road(kind, H - curb - 38)
    slide(out, r, dist * 1.04, curb + 38)
    gap = int(1.7 * hf)
    o2 = (dist * 0.96) % gap
    d = ImageDraw.Draw(out)
    f = furniture(kind, min(1.6, hf / 640)) if near < 1.5 else None
    for k in range(-1, W // gap + 3):
        lx = k * gap - o2 + 0.2 * W
        tall = int(1.45 * hf)
        if f is not None:
            _paste(out, f, lx + 0.24 * gap, pave_top + 12 - f.height + 2)
        if near < 1.5:
            im = _lamp(kind, lamps_on, tall)
            _paste(out, im, lx - 90, pave_top + 8 - (tall + 70))
            hx, hy = lx - 90 + 168, pave_top + 8 - (tall + 70) + 60
        else:
            d.rectangle((lx - 20, 0, lx + 20, pave_top + 10), fill=TIMES[kind]['ink'])
            d.rectangle((lx - 20, 0, lx - 10, pave_top + 10), fill=shade(TIMES[kind]['ink'], 0.14))
            d.rounded_rectangle((lx - 34, pave_top - 40, lx + 34, pave_top + 16), 8, fill=TIMES[kind]['ink'])
            hx, hy = lx + 77, -200
        if lamps_on:
            if hy > -100:
                _paste(out, glow, hx - glow.width / 2, hy - glow.height / 2)
            _paste(out, _pool(), hx - 280, foot_y - 62)
    if kind == 'rain':
        wet(out, pave_top)
    v = verge(kind)
    slide(out, v, dist * 1.7, H - v.height - 6)


def _paste(out, im, x, y):
    """alpha_composite that may hang over any edge."""
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(out.width, x + im.width), min(out.height, y + im.height)
    if x1 > x0 and y1 > y0:
        out.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def _pool():
    """Lamp light on the ground, with a soft edge."""
    def make():
        yy, xx = np.mgrid[0:150, 0:560].astype(np.float32)
        q = np.hypot((xx - 280) / 280, (yy - 75) / 75)
        return rgba((255, 204, 128), 0.34 * np.clip(1 - q, 0, 1) ** 1.4)
    return cached(('pool',), make)


def wet(out, y0):
    """Rain on the ground: the picture above y0 mirrored, stretched and blurred over the paving."""
    h = min(y0, H - y0)
    band = out.crop((0, y0 - h, W, y0)).convert('RGB').resize((W // 8, h // 8), Image.BOX)
    band = band.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(1.2)).resize((W, h), Image.BICUBIC)
    band = band.convert('RGBA')
    band.putalpha(cached(('wetmask', h), lambda: _wet_mask(h)))
    out.alpha_composite(band, (0, y0))


def _wet_mask(h):
    v = np.linspace(1, 0, h, dtype=np.float32)[:, None]
    n = ring(W, h, 27, 6)
    puddle = np.clip((n - 0.47) / 0.10, 0, 1)
    return Image.fromarray((255 * (0.20 + 0.46 * puddle) * v ** 0.5).astype(np.uint8), 'L')


# ------------------------------------------------------------------ the stairs (climb)
def hillside(kind):
    """Park trees below the horizon, so a climb never shows bare sky under the town."""
    def make():
        c = TIMES[kind]
        w, h = int(1.8 * W), int(0.46 * H)
        r = Ring(w, h, 1)
        rnd = random.Random(41 + _LOOK['seed'])
        r.rect(0, 120, w, h, shade(c['leaf'], -0.10))
        for row in range(7):
            y = 84 + row * 104
            col = mix(c['leaf'], c['air'], max(0.0, 0.42 - 0.08 * row))
            for x in range(-40, w, 74):
                q = rnd.uniform(48, 82)
                xx, yy = x + rnd.uniform(-22, 22), y + rnd.uniform(-22, 22)
                tone = rnd.uniform(-0.07, 0.05)
                r.oval(xx - q, yy - q * 0.8 + 12, xx + q, yy + q * 0.9 + 12, shade(col, tone - 0.09))
                r.oval(xx - q, yy - q * 0.8, xx + q * 0.9, yy + q * 0.6, shade(col, tone))
                r.oval(xx - q * 0.7, yy - q * 0.72, xx + q * 0.3, yy + q * 0.05, shade(col, tone + 0.08))
        return r.done(2.0)
    return cached(('hill', kind, look_key()), make)


def concrete(kind, a, b):
    """A tile of rough concrete, a x b px, that repeats both ways."""
    def make():
        w, h = max(8, int(round(a))), max(8, int(round(b)))
        n = ring(w, h, 51, 3)
        n = 0.5 * (n + n[::-1])                     # top meets bottom
        g = np.random.RandomState(52).normal(0, 1, (h, w)).astype(np.float32)
        pits = np.random.RandomState(53).rand(h, w) > 0.9965
        v = 0.5 + 1.1 * (n - 0.5) + 0.05 * g - 0.25 * pits
        im = np.zeros((h, w, 4), np.uint8)
        im[..., :3] = np.where(v > 0.5, 255, 0)[..., None]
        im[..., 3] = np.clip(np.abs(v - 0.5) * 210, 0, 90)
        return Image.fromarray(im, 'RGBA')
    return cached(('concrete', kind, int(a), int(b)), make)


# ------------------------------------------------------------------ the calendar's room
def _light_shape(w, h, col, a, blur=16):
    """Window light thrown on a wall: four slanted panes, with the shadow of leaves across them."""
    m = Image.new('L', (w // 2, h // 2), 0)
    d = ImageDraw.Draw(m)
    q = lambda x, y: (x * w / 2, y * h / 2)
    for i in range(2):
        for j in range(3):
            x0, y0 = 0.14 + 0.36 * i, 0.10 + 0.27 * j
            d.polygon([q(x0, y0 + 0.05 * i), q(x0 + 0.33, y0 + 0.05 * i + 0.045), q(x0 + 0.33, y0 + 0.05 * i + 0.285), q(x0, y0 + 0.05 * i + 0.24)], fill=255)
    rnd = random.Random(61)
    for _ in range(46):
        x, y = rnd.uniform(0.40, 0.95) * w / 2, rnd.uniform(0.0, 0.55) * h / 2
        ang, r = rnd.uniform(0, 3.14), rnd.uniform(16, 34)
        dx, dy = math.cos(ang) * r, math.sin(ang) * r
        d.polygon([(x - dx, y - dy), (x + dy * 0.3, y - dx * 0.3), (x + dx, y + dy), (x - dy * 0.3, y + dx * 0.3)], fill=60)
    m = m.filter(ImageFilter.GaussianBlur(blur / 2)).resize((w, h), Image.BICUBIC)
    im = Image.new('RGBA', (w, h), col + (0,))
    im.putalpha(m.point(lambda v: int(v * a / 255)))
    return im


def room(prog):
    """The wall the calendar hangs on, and the desk under it: a grey morning at prog 0, warm evening
    sun at 1. Quiet and dark enough for white words."""
    f = round(min(1.0, max(0.0, prog)) * 4) / 4

    def make():
        top, bot = mix((84, 92, 112), (112, 78, 66), f), mix((62, 68, 86), (84, 56, 50), f)
        a = np.asarray(ramp(top, bot, H)).astype(np.float32).copy()
        rough = ring(W, H, 62, 10) - 0.5              # rolled paint
        fine = np.random.RandomState(63).normal(0, 1, (H, W)).astype(np.float32)
        xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
        yy = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
        fall = 1.10 - 0.34 * np.clip(np.hypot(xx * 0.8 - 0.25, yy * 0.9 + 0.12), 0, 1.4) ** 1.6
        a[..., :3] *= (fall * (1 + 0.10 * rough + 0.012 * fine))[..., None]
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
        out.alpha_composite(_light_shape(int(1.05 * W), int(0.74 * H), mix((196, 214, 246), (255, 190, 112), f), int(50 + 34 * f))
                            .crop((0, 0, W, int(0.74 * H))), (0, int(0.12 * H)))
        r = Ring(2 * W, H, 1)                        # wainscot rail, desk and what stands on it (drawn on the left half)
        wood = mix((74, 62, 62), (124, 76, 50), f)
        r.rect(0, 0.925 * H, W, H, wood)
        r.rect(0, 0.925 * H, W, 0.931 * H, shade(wood, 0.26))
        rnd = random.Random(64)
        for _ in range(60):
            y, x = rnd.uniform(0.935, 1.0) * H, rnd.uniform(-60, W)
            r.line([(x, y), (x + rnd.uniform(120, 420), y + rnd.uniform(-3, 3))], shade(wood, rnd.uniform(-0.18, 0.05)), 2)
        return Image.alpha_composite(out, r.done().crop((0, 0, W, H)))
    return cached(('room', f), make)


def desk(prog):
    """The things on the desk, in front of the calendar's lower edge: a mug, books, a bottle, a plant."""
    f = round(min(1.0, max(0.0, prog)) * 4) / 4

    def make():
        h = 330
        r = Ring(2 * W, h, 2)
        b = h - 24
        dim = lambda c: mix(shade(c, -0.24), mix(c, (255, 190, 120), 0.12), f)
        for x0, x1 in ((40, 250), (760, 900), (900, 1050)):       # contact shadows
            r.oval(x0 - 14, b - 14, x1 + 34, b + 16, (14, 10, 14, 120))
        for k, (bw, col) in enumerate(((206, (74, 104, 128)), (188, (170, 116, 72)), (196, (112, 126, 100)))):    # books
            y = b - 34 * (k + 1)
            x = 44 + (0, 10, 4)[k]
            col = dim(col)
            r.rect(x, y, x + bw, y + 32, col, 4)
            r.rect(x, y, x + bw, y + 6, shade(col, 0.16), 3)
            r.rect(x + bw - 26, y + 5, x + bw, y + 28, dim((226, 216, 196)))
            r.rect(x + 26, y, x + 32, y + 32, shade(col, 0.24))
        mug = dim((206, 92, 74))                                 # mug on the books
        y = b - 102
        r.oval(168, y - 62, 214, y - 14, mug)
        r.oval(177, y - 53, 205, y - 23, dim((96, 104, 120)))
        r.rect(98, y - 78, 190, y, mug, 10)
        r.rect(98, y - 78, 116, y, shade(mug, 0.16), 8)
        r.oval(98, y - 88, 190, y - 68, shade(mug, -0.35))
        r.oval(102, y - 85, 186, y - 71, dim((72, 48, 40)))
        water = dim((92, 150, 176))                              # bottle
        r.rect(800, b - 176, 866, b, water, 14)
        r.rect(808, b - 168, 820, b - 14, shade(water, 0.30), 6)
        r.rect(816, b - 202, 850, b - 172, dim((60, 70, 92)), 5)
        r.rect(800, b - 110, 866, b - 64, shade(water, -0.18))
        pot = dim((188, 122, 88))                                # plant
        rnd = random.Random(65)
        for k in range(16):
            ang = -1.5 + 3.0 * k / 15 + rnd.uniform(-0.1, 0.1)
            ln = rnd.uniform(84, 128)
            tx, ty = 976 + math.sin(ang) * ln * 0.72, b - 92 - math.cos(ang) * ln
            leaf = shade(dim((84, 132, 92)), rnd.uniform(-0.22, 0.12))
            nx, ny = math.cos(ang) * 14, math.sin(ang) * 14
            r.poly([(970, b - 86), ((970 + tx) / 2 - nx, (b - 86 + ty) / 2 - ny), (tx, ty), ((970 + tx) / 2 + nx, (b - 86 + ty) / 2 + ny), (984, b - 86)], leaf)
            r.line([(976, b - 88), (tx, ty)], shade(leaf, 0.16), 2)
        r.poly([(922, b - 92), (1032, b - 92), (1014, b), (940, b)], pot)
        r.poly([(922, b - 92), (948, b - 92), (958, b), (940, b)], shade(pot, 0.12))
        r.rect(914, b - 108, 1040, b - 86, shade(pot, 0.08), 5)
        return r.done().crop((0, 0, W, h))
    return cached(('desk', f), make)


def board():
    """A dark pinboard with a grain of pin holes, under the path and ring day trackers."""
    def make():
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        box = (int(0.07 * W), int(0.385 * H), int(0.93 * W), int(0.845 * H))
        d.rounded_rectangle((box[0] + 16, box[1] + 18, box[2] + 16, box[3] + 18), 34, fill=(0, 0, 0, 120))
        d.rounded_rectangle(box, 34, fill=(30, 36, 58, 255), outline=(150, 118, 84, 255), width=14)
        rnd = random.Random(83 + _LOOK['seed'])
        for y in range(box[1] + 34, box[3] - 24, 30):
            for x in range(box[0] + 34, box[2] - 24, 30):
                tone = rnd.randint(-14, 20)
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(52 + tone, 60 + tone, 88 + tone, 255))
        # cork grain, so the board is a surface and not a flat card (brief-gate "picture")
        grain = np.random.RandomState(89 + _LOOK['seed']).normal(0, 7, (H // 3, W // 3)).astype(np.float32)
        grain = np.asarray(Image.fromarray(grain, 'F').resize((W, H), Image.BILINEAR))[..., None]
        px = np.asarray(im).astype(np.float32)
        px[..., :3] += grain
        return Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), 'RGBA')
    return cached(('board', _LOOK['seed']), make)


def calendar_sheet(days, side, head, prog, font):
    """The paper calendar with nothing crossed off: page edges, ring binding, a nail and string, the
    red header, the grid and small day numbers. Returns (image, x and y of cell 1's corner in it)."""
    f = round(min(1.0, max(0.0, prog)) * 4) / 4

    def make():
        pad, up = 90, 210
        w, h = int(side + 60 + 2 * pad), int(side + head + 34 + up + 100)
        x0, y0 = pad, up
        x1, y1 = x0 + side + 60, y0 + head + side + 34
        sh = Image.new('L', (w // 2, h // 2), 0)
        ImageDraw.Draw(sh).rounded_rectangle(((x0 + 20) / 2, (y0 + 34) / 2, (x1 + 30) / 2, (y1 + 44) / 2), 8, fill=175)
        im = Image.new('RGBA', (w, h), (8, 6, 12, 0))
        im.putalpha(sh.filter(ImageFilter.GaussianBlur(11)).resize((w, h), Image.BICUBIC))
        d = ImageDraw.Draw(im)
        paper = mix((226, 226, 232), (250, 238, 214), f)
        for k in (12, 8, 4):                                    # the pages still to come
            d.rounded_rectangle((x0 + k * 0.5, y0 + k, x1 + k * 0.7, y1 + k), 6, fill=shade(paper, -0.10 - 0.012 * k), outline=shade(paper, -0.3))
        d.rounded_rectangle((x0, y0, x1, y1), 6, fill=paper)
        a = np.asarray(im).copy()
        box = a[int(y0):int(y1), int(x0):int(x1), :3].astype(np.float32)
        bh, bw = box.shape[:2]
        fib = ring(bw, bh, 71, 12) - 0.5
        lx = np.linspace(1.03, 0.93, bw, dtype=np.float32)[None, :]
        box *= (lx + 0.05 * fib + 0.008 * np.random.RandomState(72).normal(0, 1, (bh, bw)))[..., None]
        a[int(y0):int(y1), int(x0):int(x1), :3] = np.clip(box, 0, 255)
        im = Image.fromarray(a, 'RGBA')
        d = ImageDraw.Draw(im)
        red = mix((190, 60, 66), (216, 58, 52), f)
        d.rounded_rectangle((x0, y0, x1, y0 + head - 18), 6, fill=red)
        d.rectangle((x0, y0 + 6, x1, y0 + 14), fill=shade(red, 0.14))
        d.rectangle((x0, y0 + head - 30, x1, y0 + head - 18), fill=shade(red, -0.20))
        d.text(((x0 + x1) / 2, y0 + head / 2 - 6), f'{days} DAYS', font=font('Inter-Black.otf', 52), fill=(255, 255, 255), anchor='mm')
        gx, gy = x0 + 30, y0 + head
        cell = side / 10
        for k in range(10):
            if k % 2:
                d.rectangle((gx, gy + k * cell, gx + side, gy + (k + 1) * cell), fill=shade(paper, -0.035))
        num = font('Inter-ExtraBold.otf', 20)
        for n in range(1, 101):
            cx, cy = gx + ((n - 1) % 10) * cell, gy + ((n - 1) // 10) * cell
            d.text((cx + 8, cy + 6), str(n), font=num, fill=shade(paper, -0.40))
        for k in range(11):
            d.line((gx + k * cell, gy, gx + k * cell, gy + side), fill=shade(paper, -0.28), width=3)
            d.line((gx, gy + k * cell, gx + side, gy + k * cell), fill=shade(paper, -0.28), width=3)
        mid = (x0 + x1) / 2                                     # string and nail, then the wire rings
        d.line([(mid - 190, y0 + 6), (mid, y0 - 116), (mid + 190, y0 + 6)], fill=(38, 30, 32), width=7, joint='curve')
        d.line([(mid - 190, y0 + 3), (mid, y0 - 119), (mid + 190, y0 + 3)], fill=(186, 168, 146), width=4, joint='curve')
        d.ellipse((mid - 13, y0 - 131, mid + 13, y0 - 105), fill=(60, 58, 66))
        d.ellipse((mid - 9, y0 - 129, mid + 7, y0 - 113), fill=(206, 206, 214))
        n = 22
        for k in range(n):
            x = x0 + 34 + k * (x1 - x0 - 68) / (n - 1)
            d.ellipse((x - 7, y0 + 8, x + 7, y0 + 22), fill=shade(red, -0.5))
            d.rounded_rectangle((x - 5, y0 - 18, x + 5, y0 + 18), 5, fill=(64, 64, 74))
            d.rounded_rectangle((x - 4, y0 - 18, x, y0 + 15), 3, fill=(198, 200, 210))
        return im, gx, gy
    return cached(('cal', days, int(side), f), make)


# ------------------------------------------------------------------ the chart's room
def studio(accent):
    """A dark studio for the bar chart: a wall with the chart's own grid, a spotlight in the habit's
    colour, a glossy floor with the horizon at 0.70 H."""
    def make():
        fy = int(0.70 * H)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        base = np.array((20, 26, 52), np.float32)
        spot = np.exp(-(((xx - 0.5 * W) / (0.52 * W)) ** 2 + ((yy - 0.55 * H) / (0.27 * H)) ** 2))
        warm = np.exp(-(((xx - 0.68 * W) / (0.27 * W)) ** 2 + ((yy - 0.56 * H) / (0.20 * H)) ** 2))
        a = base * (0.42 + 1.15 * spot[..., None]) + np.array(accent, np.float32) * 0.13 * warm[..., None]
        floor = yy >= fy
        v = np.clip((yy - fy) / (H - fy), 0, 1)
        fl = np.array((30, 34, 58), np.float32) * (0.40 + 1.0 * np.exp(-(((xx - 0.5 * W) / (0.55 * W)) ** 2)) * (1 - v) ** 1.6)[..., None]
        a = np.where(floor[..., None], fl, a)
        a += np.random.RandomState(81).uniform(-1.2, 1.2, (H, W, 1))
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        x0, x1, top = 0.115 * W, 0.90 * W, 0.47 * H
        for k in range(21):                                     # wall grid: fine squares, stronger quarters
            y = fy - (fy - top) * k / 20
            q = k % 5 == 0
            d.line((x0, y, x1, y), fill=(168, 186, 232, 78 if q else 22), width=3 if q else 2)
            if q:
                d.line((x0 - 22, y, x0, y), fill=(200, 212, 240, 170), width=4)
        for k in range(13):
            x = x0 + (x1 - x0) * k / 12
            d.line((x, top - 20, x, fy), fill=(168, 186, 232, 18), width=2)
        d.line((x0, top - 34, x0, fy), fill=(210, 220, 244, 190), width=5)
        d.polygon([(x0 - 13, top - 30), (x0 + 13, top - 30), (x0, top - 54)], fill=(210, 220, 244, 190))
        d.line((0, fy, W, fy), fill=(150, 166, 210, 120), width=4)
        for k in range(-9, 10):                                 # floor lines running to the eye
            d.line((W / 2 + k * 86, fy, W / 2 + k * 330, H), fill=(150, 166, 210, 26), width=2)
        for k in range(1, 7):
            y = fy + (H - fy) * (k / 6.0) ** 1.9
            d.line((0, y, W, y), fill=(150, 166, 210, 26), width=2)
        out.alpha_composite(lay)
        return out
    return cached(('studio', tuple(accent)), make)


def bar(out, x, base, h, w, col, glow=0.0):
    """One solid bar standing on the studio floor: lit front, dark side, bright top, its reflection."""
    h = max(2, int(h))
    dx, dy = 34, 20
    face = cached(('barface', tuple(col), int(w)), lambda: _face(col, int(w)))
    if glow > 0:
        g = cached(('barglow', tuple(col)), lambda: _soft(330, col))
        gh = int(min(700, h * 1.7 + 160))
        _paste(out, g.resize((620, gh)), x - 310, base - h / 2 - gh / 2)
    d = ImageDraw.Draw(out)
    x0, x1 = int(x - w / 2), int(x + w / 2)
    ref = face.crop((0, 0, face.width, min(150, h))).copy()   # reflection on the floor
    m = np.linspace(96, 0, ref.height, dtype=np.float32)[:, None].repeat(ref.width, 1)
    ref.putalpha(Image.fromarray(m.astype(np.uint8), 'L'))
    _paste(out, ref.filter(ImageFilter.GaussianBlur(2)), x0, base + 3)
    _paste(out, cached(('barsh', int(w)), lambda: _soft(1, (0, 0, 0), (int(w * 1.7), 46), 170)), x - w * 0.80, base - 20)
    d.polygon([(x1, base), (x1 + dx, base - dy), (x1 + dx, base - h - dy), (x1, base - h)], fill=shade(col, -0.46))
    d.polygon([(x0, base - h), (x0 + dx, base - h - dy), (x1 + dx, base - h - dy), (x1, base - h)], fill=shade(col, 0.42))
    out.paste(face.crop((0, face.height - h, face.width, face.height)), (x0, int(base) - h))
    d.line((x0, base - h, x1, base - h), fill=shade(col, 0.6), width=4)


def _face(col, w):
    h = 700
    u = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    v = np.linspace(1.08, 0.70, h, dtype=np.float32)[:, None, None]
    k = v * (0.90 + 0.22 * np.exp(-((u - 0.24) / 0.16) ** 2) - 0.10 * u)
    a = np.clip(np.array(col, np.float32) * k, 0, 255).astype(np.uint8)
    for y in range(h - 58, 0, -58):                             # brushed seams every tenth
        a[y:y + 2] = (a[y:y + 2] * 0.86).astype(np.uint8)
    return Image.fromarray(a, 'RGB').convert('RGBA')


def _soft(r, col, size=None, a=120):
    w, h = size or (2 * r, 2 * r)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    q = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    return rgba(tuple(col), a / 255 * np.clip(1 - q, 0, 1) ** 1.8)
