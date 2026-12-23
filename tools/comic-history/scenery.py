"""scenery.py — the detailed stage of a history scene (render.py build_scene).

Owner 23/12: "Nâng cả ba loại". The old stage was one flat sky, one flat ground and bare
shapes. This one draws the same brief (same props, same places) with depth: a graded sky with
cloud banks or stars, far ridges and trees, ground with drifts, grass, cobbles or planks that
grow towards the viewer, water with reflections, and buildings, boats and tents of the right
time and place.

  panel["scene"] needs nothing new. comic.setting picks the time and place:
    "setting": {"style": "colonial-1776", "season": "winter", "weather": "snow"}
  Styles, what they look like and the web sources they were drawn from: scene-styles.json.
  A brief with no setting gets the neutral "plain" style; panel.setting overrides one panel.
  comic.detail false (or COMIC_DETAIL=0) draws the old flat stage.

Everything is drawn once per panel at SS times its size and scaled down, so a film pays a few
seconds a panel and nothing per frame. Same seed, same picture. The setting stays quieter than
the puppets: no people, no flags or signs, contrast falls with distance.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 2
INK = (43, 34, 25)
HERE = os.path.dirname(os.path.abspath(__file__))
STYLES = json.load(open(os.path.join(HERE, 'scene-styles.json'), encoding='utf-8'))['styles']
SNOW = (238, 243, 248)
WOOD = (134, 96, 64)
STONE = (186, 176, 156)
GLOW = (255, 214, 122)


# ------------------------------------------------------------------ small helpers
def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def arch(u):
    """0 at both ends, 1 in the middle, never below 0 (rounding can step past the ends)."""
    return max(0.0, math.sin(math.pi * min(1.0, max(0.0, u))))


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def dark(c, k):
    return mix(c, (24, 24, 40), k)


def light(c, k):
    return mix(c, (255, 252, 244), k)


def setting_of(comic, panel):
    s = dict(comic.get('setting') or {})
    s.update(panel.get('setting') or {})
    style = STYLES.get(s.get('style'), STYLES['plain'])
    return {**style, **{k: v for k, v in s.items() if k != 'sources'}}


def ground_kind(ground, indoor, setting):
    if indoor:
        return 'floor'
    if setting.get('ground'):
        return setting['ground']
    r, g, b = ground
    if min(ground) > 196 and b >= r - 6:
        return 'snow'
    if b > r + 16 and b >= g:
        return 'water'                               # a scene out at sea or on a lake
    if g > r + 4 and g > b + 14:
        return 'grass'
    return 'dirt'


LAND = ('house', 'hill-town', 'tent', 'wall', 'tower', 'fence', 'bush', 'wheat', 'fire', 'palisade', 'trench', 'stakes')


class Canvas:
    """The panel at SS times its size: x, y, w, h everywhere are canvas px."""

    def __init__(self, w, h, rng):
        self.img = Image.new('RGB', (w, h))
        self.d = ImageDraw.Draw(self.img)
        self.w, self.h, self.rng = w, h, rng
        self.ln = max(2, round(h / 1100))            # the ink line of a near thing

    def soft(self, draw, box, colour, alpha, blur):
        """A blurred shape (shadow, glow) painted only inside its own box."""
        pad = int(blur * 2.5) + 2
        x0, y0, x1, y1 = (int(v) for v in (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return
        k = max(1, int(blur / 5))                    # big blurs on a small mask: same look, far cheaper
        m = Image.new('L', (max(1, (x1 - x0) // k), max(1, (y1 - y0) // k)), 0)
        draw(ImageDraw.Draw(m), lambda x, y: ((x - x0) / k, (y - y0) / k))
        m = m.filter(ImageFilter.GaussianBlur(blur / k)).resize((x1 - x0, y1 - y0), Image.BILINEAR)
        self.img.paste(Image.new('RGB', m.size, colour), (x0, y0), m.point(lambda v: int(v * alpha)))

    def shadow(self, x, y, w, h, alpha=0.32, colour=(30, 34, 58)):
        self.soft(lambda d, p: d.ellipse([*p(x - w / 2, y - h / 2), *p(x + w / 2, y + h / 2)], fill=255),
                  (x - w / 2, y - h / 2, x + w / 2, y + h / 2), colour, alpha, max(2, h * 0.35))

    def glow(self, x, y, r, colour, alpha):
        self.soft(lambda d, p: d.ellipse([*p(x - r, y - r), *p(x + r, y + r)], fill=255), (x - r, y - r, x + r, y + r), colour, alpha, r * 0.5)


def noise(w, h, cell, rng):
    g = rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2))).astype(np.float32)
    return np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))


def wavy(x0, x1, y, amp, step, rng, octaves=3):
    """A ridge line: a few sine waves with random phases."""
    ph = rng.uniform(0, math.tau, octaves)
    f = [1.0, 2.3, 5.1, 9.7][:octaves]
    span = max(1.0, x1 - x0)
    out = []
    x = x0
    while x <= x1 + step:
        u = (x - x0) / span * math.tau
        out.append((x, y - amp * sum(math.sin(u * f[i] * 1.3 + ph[i]) / (i + 1) for i in range(octaves))))
        x += step
    return out


# ------------------------------------------------------------------ sky and distance
def sky(c, hy, base, night, storm, x0=0, x1=None):
    x1 = c.w if x1 is None else x1
    rng, n = c.rng, int(hy) + 4
    top, low = (dark(base, 0.42), light(base, 0.12)) if night else (dark(base, 0.2 if not storm else 0.3), light(base, 0.34 if not storm else 0.16))
    u = np.linspace(0, 1, n)[:, None] ** 1.3
    col = np.array(top)[None] * (1 - u) + np.array(low)[None] * u
    band = np.repeat(col[:, None, :], x1 - x0, 1).astype(np.float32)
    haze = noise(x1 - x0, n, c.h / 9, rng)[..., None] - 0.5
    band += haze * (10 if night else 16)
    c.img.paste(Image.fromarray(np.clip(band, 0, 255).astype(np.uint8)), (x0, 0))
    if night and not storm:
        for _ in range(int((x1 - x0) * n / 26000)):
            sx, sy = rng.uniform(x0, x1), rng.uniform(0, n * 0.86)
            r = rng.choice([1.2, 1.8, 3.0], p=[0.6, 0.32, 0.08]) * c.h / 2400
            c.d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=light(base, rng.uniform(0.45, 0.9)))
    # cloud banks: cut-paper shapes, bigger and clearer near the top, thin and pale near the horizon
    rows = 7 if storm else 5
    for k in range(rows):
        yy = n * (0.06 + 0.8 * k / rows) + rng.uniform(-0.02, 0.02) * n
        size = (1.0 - 0.62 * k / rows) * c.h / 13 * (1.25 if storm else 1.0)
        tone = (mix(base, (60, 66, 84), 0.32 - 0.03 * k) if storm else dark(base, 0.12) if night else light(base, 0.42 - 0.03 * k))
        for _ in range(3 if storm else 2):
            cx = rng.uniform(x0, x1)
            cloud(c, cx, yy + rng.uniform(-0.03, 0.03) * n, size * rng.uniform(2.6, 5.2), size, tone, night, storm, (x0, x1))


def cloud(c, x, y, w, h, tone, night, storm, clip):
    rng = c.rng
    puffs = [(x + u * w / 2, h * (1 - abs(u) ** 1.7) * rng.uniform(0.5, 1.0)) for u in np.linspace(-0.78, 0.78, 9)]
    box = (int(max(clip[0], x - w * 0.62)), int(y - h * 1.3), int(min(clip[1], x + w * 0.62)), int(y + h * 0.3))
    if box[2] <= box[0] or box[3] <= 0:
        return
    m = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
    d = ImageDraw.Draw(m)
    for px, r in puffs:
        r = max(4, r * 0.62)
        d.ellipse((px - r * 1.25 - box[0], y - r * 1.5 - box[1], px + r * 1.25 - box[0], y + r * 0.5 - box[1]), fill=255)
    d.rectangle((0, int(y + h * 0.12 - box[1]), m.width, m.height), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(max(1, h * 0.02)))
    grad = Image.new('L', (1, m.height))
    grad.putdata([int(255 * min(1, max(0, 1.25 - 1.1 * i / m.height))) for i in range(m.height)])
    lit = light(tone, 0.1 if night or storm else 0.34)
    body = Image.composite(Image.new('RGB', m.size, lit), Image.new('RGB', m.size, tone), grad.resize(m.size))
    c.img.paste(body, box[:2], m.point(lambda v: int(v * (0.62 if storm else 0.55 if night else 0.8))))


def bare_tree(c, x, y, h, col, depth=5, snow=False):
    rng, d = c.rng, c.d

    def limb(px, py, a, L, w, k):
        qx, qy = px + math.sin(a) * L, py - math.cos(a) * L
        d.line((px, py, qx, qy), fill=col, width=max(1, int(w)))
        if snow and w > 3 and abs(math.sin(a)) > 0.25:
            d.line((px, py - w * 0.5, qx, qy - w * 0.4), fill=SNOW, width=max(1, int(w * 0.35)))
        if k:
            for s in (-1, 1):
                limb(qx, qy, a + s * rng.uniform(0.25, 0.62), L * rng.uniform(0.62, 0.8), w * 0.62, k - 1)
    limb(x, y, rng.uniform(-0.06, 0.06), h * 0.34, h * 0.05, depth)


def conifer(c, x, y, h, col, snow=False):
    for k in range(5):
        u = k / 5
        w = h * (0.10 + 0.36 * (1 - u) * 0.62)
        yy = y - h * (0.1 + 0.72 * u)
        c.d.polygon([(x - w, yy), (x, yy - h * 0.3), (x + w, yy)], fill=mix(col, (0, 0, 0), 0.06 * (k % 2)))
        if snow:
            c.d.polygon([(x - w * 0.55, yy - h * 0.12), (x, yy - h * 0.3), (x + w * 0.4, yy - h * 0.15), (x, yy - h * 0.11)], fill=mix(col, SNOW, 0.75))
    c.d.rectangle((x - h * 0.03, y - h * 0.1, x + h * 0.03, y), fill=mix(col, (60, 40, 30), 0.5))


def leafy(c, x, y, h, col):
    rng = c.rng
    c.d.rectangle((x - h * 0.035, y - h * 0.4, x + h * 0.035, y), fill=mix(col, (70, 48, 34), 0.6))
    for tone, off in ((dark(col, 0.18), 0), (col, -0.03), (light(col, 0.16), -0.08)):
        for _ in range(7):
            r = h * rng.uniform(0.1, 0.2) * (1 + off * 3)
            px, py = x + rng.uniform(-0.24, 0.2) * h, y - h * (0.62 - off) + rng.uniform(-0.18, 0.18) * h
            c.d.ellipse((px - r, py - r, px + r, py + r), fill=tone)


def distance(c, hy, base, ground, gkind, night, x0=0, x1=None):
    """Two far ridges and a tree line between sky and ground, fading into the sky."""
    x1 = c.w if x1 is None else x1
    rng = c.rng
    snow = gkind == 'snow'
    land = mix(ground, (96, 112, 120), 0.45) if snow else ground
    for k, (rise, fade, amp) in enumerate(((0.062, 0.74, 0.020), (0.036, 0.52, 0.012))):
        tone = mix(land, light(base, 0.1), fade)
        tone = dark(tone, 0.1 if night else 0.06)
        pts = wavy(x0, x1, hy - rise * c.h, amp * c.h, c.w / 90, rng, 4)
        pts = [(min(max(px, x0), x1 - 1), py) for px, py in pts]
        c.d.polygon([(x0, hy + 4), *pts, (x1 - 1, hy + 4)], fill=tone)
        if snow:                                     # snow lies on the upper slopes
            c.d.line([(px, py + c.h * 0.002) for px, py in pts], fill=mix(tone, SNOW, 0.5), width=max(2, int(c.h * 0.004)))
        step = c.w / (46 if k == 0 else 30)
        x = x0 + rng.uniform(0, step)
        while x < x1 - 4:
            u = int((x - x0) / (c.w / 90))
            py = pts[min(max(u, 0), len(pts) - 1)][1] + c.h * 0.004
            h = c.h * (0.016 if k == 0 else 0.030) * rng.uniform(0.7, 1.35)
            col = dark(tone, 0.16 if k == 0 else 0.24)
            if x0 + h * 0.4 < x < x1 - h * 0.4 and rng.random() < 0.78:
                if snow and k and rng.random() < 0.45:
                    bare_tree(c, x, py, h * 1.5, col, 3)
                elif snow or rng.random() < 0.3:
                    conifer(c, x, py, h, col, snow and k == 1)
                else:
                    r = h * 0.42
                    c.d.ellipse((x - r, py - h, x + r, py - h * 0.1), fill=col)
            x += step * rng.uniform(0.5, 1.4)


# ------------------------------------------------------------------ ground
def grade_ground(c, hy, ground, night, x0=0, x1=None):
    x1 = c.w if x1 is None else x1
    n = c.h - int(hy)
    u = np.linspace(0, 1, n)[:, None]
    far, near = mix(ground, (170, 182, 200), 0.24), dark(ground, 0.10 if not night else 0.2)
    col = np.array(far)[None] * (1 - u ** 0.6) + np.array(near)[None] * u ** 0.6
    band = np.repeat(col[:, None, :], x1 - x0, 1).astype(np.float32)
    band += (noise(x1 - x0, n, c.h / 30, c.rng)[..., None] - 0.5) * 9
    c.img.paste(Image.fromarray(np.clip(band, 0, 255).astype(np.uint8)), (x0, int(hy)))


def rows(c, hy, n, bias=1.7):
    """n depths from the horizon to the bottom, denser far away: (y, scale 0..1)."""
    for k in range(n):
        u = ((k + 0.5) / n) ** bias
        yield hy + (c.h - hy) * u, 0.12 + 0.88 * u


def snow_ground(c, hy, ground, night, x0, x1):
    rng = c.rng
    shade = mix(ground, (98, 124, 178), 0.46 if not night else 0.52)
    hi = light(ground, 0.65)
    for y, s in rows(c, hy, 15):
        for _ in range(3):                           # wind drifts: a lit crest over a long blue shadow
            w = c.w * rng.uniform(0.28, 0.62) * (0.35 + s)
            cx = rng.uniform(x0, x1)
            a, b = max(x0, cx - w / 2), min(x1, cx + w / 2)
            if b - a < 40:
                continue
            th = c.h * 0.019 * s * rng.uniform(0.8, 1.6)
            crest = [(px, y - th * 0.9 * arch((px - a) / (b - a)) ** 0.8) for px in np.linspace(a, b, 24)]
            under = [(px, y + th * math.sin(math.pi * (px - a) / (b - a)) * (0.7 + 0.3 * math.sin(px / 60))) for px in np.linspace(b, a, 24)]
            c.soft(lambda d, p: d.polygon([p(*q) for q in crest + under], fill=255), (a, y - th, b, y + th), shade, 0.62, max(2, 9 * s))
            c.d.line(crest, fill=hi, width=max(1, int(5 * s)), joint='curve')
    for y, s in rows(c, hy, 26, 1.4):                # dry stalks and small stones poking through
        x = rng.uniform(x0 + 10, x1 - 10)
        if rng.random() < 0.62:
            tuft(c, x, y, 78 * s, mix((150, 124, 84), ground, 0.3 * (1 - s)), 6)
            c.shadow(x, y + 3 * s, 50 * s, 10 * s, 0.28)
        else:
            r = 15 * s
            c.d.ellipse((x - r * 1.5, y - r, x + r * 1.5, y + r * 0.6), fill=(134, 132, 136))
            c.d.chord((x - r * 1.5, y - r * 1.25, x + r * 1.5, y + r * 0.5), 180, 360, fill=hi)
    for _ in range(int((x1 - x0) * (c.h - hy) / 14000)):   # sparkle and grain
        px, py = rng.uniform(x0, x1), rng.uniform(hy + 8, c.h)
        r = 0.8 + 2.4 * (py - hy) / (c.h - hy)
        c.d.ellipse((px - r, py - r, px + r, py + r), fill=hi if rng.random() < 0.6 else shade)
    trail(c, hy, x0, x1, mix(shade, (74, 94, 142), 0.45))


def trail(c, hy, x0, x1, col):
    """Two lines of footprints winding to the horizon."""
    ph = c.rng.uniform(0, 6)
    for k in range(40):
        u = (k / 40) ** 1.7
        y = hy + (c.h - hy) * (0.03 + 0.97 * u)
        s = 0.1 + 0.9 * u
        x = (x0 + x1) / 2 + (x1 - x0) * (0.30 * math.sin(u * 3.0 + ph) * (0.3 + u)) + (16 if k % 2 else -16) * s
        c.d.ellipse((x - 15 * s, y - 9 * s, x + 15 * s, y + 9 * s), fill=col)
        c.d.arc((x - 16 * s, y - 8 * s, x + 16 * s, y + 13 * s), 20, 160, fill=(250, 252, 254), width=max(1, int(4 * s)))


def tuft(c, x, y, h, col, n=6):
    for k in range(n):
        a = (k / max(1, n - 1) - 0.5) * 1.2 + c.rng.uniform(-0.12, 0.12)
        L = h * c.rng.uniform(0.6, 1.0)
        bx, tx, ty, w = x + a * h * 0.18, x + math.sin(a) * L, y - math.cos(a) * L, h * 0.026
        tone = mix(col, (255, 255, 255), 0.1 * (k % 3))
        if w < 1.2:
            c.d.line((bx, y, tx, ty), fill=tone, width=max(1, int(w * 2)))
        else:                                        # a blade: wide at the root, bent, sharp at the tip
            mx, my = bx + (tx - bx) * 0.42, y + (ty - y) * 0.55
            c.d.polygon([(bx - w, y), (mx - w * 0.8, my), (tx, ty), (mx + w * 0.8, my), (bx + w, y)], fill=tone)


def grass_ground(c, hy, ground, night, x0, x1):
    rng = c.rng
    for y, s in rows(c, hy, 12):                     # rolling bands of light and shade
        tone = (dark if rng.random() < 0.5 else light)(ground, 0.17)
        w = c.w * rng.uniform(0.4, 0.9) * (0.4 + s)
        cx = rng.uniform(x0, x1)
        c.soft(lambda d, p: d.ellipse([*p(cx - w / 2, y - 26 * s), *p(cx + w / 2, y + 26 * s)], fill=255), (max(x0, cx - w / 2), y - 26 * s, min(x1, cx + w / 2), y + 26 * s), tone, 0.6, 18 * s)
    for y, s in rows(c, hy, 60, 1.35):
        for _ in range(int(5 - 3 * s)):
            x = rng.uniform(x0 + 8, x1 - 8)
            tuft(c, x, y, 74 * s, dark(ground, rng.uniform(0.12, 0.34)) if rng.random() < 0.6 else light(ground, 0.24), 6)
        if rng.random() < 0.4:
            x = rng.uniform(x0 + 10, x1 - 10)
            col = [(244, 238, 214), (232, 196, 92), (214, 150, 140)][rng.integers(3)]
            for a in range(3):
                r = 9 * s
                px, py = x + rng.uniform(-26, 26) * s, y - rng.uniform(8, 26) * s
                c.d.ellipse((px - r, py - r, px + r, py + r), fill=col)
    path(c, hy, x0, x1, mix(ground, (196, 170, 128), 0.55))


def path(c, hy, x0, x1, col):
    ph, mid = c.rng.uniform(0, 6), (x0 + x1) / 2
    L, R = [], []
    for k in range(30):
        u = k / 29
        y = hy + (c.h - hy) * u ** 1.5
        cx = mid + (x1 - x0) * 0.22 * math.sin(u * 2.6 + ph) * (0.2 + u)
        w = (x1 - x0) * (0.01 + 0.13 * u)
        L.append((max(x0, cx - w), y))
        R.append((min(x1, cx + w), y))
    c.soft(lambda d, p: d.polygon([p(*q) for q in L + R[::-1]], fill=255), (x0, hy, x1, c.h), col, 0.75, 5)
    for y, s in rows(c, hy, 26, 1.4):
        i = min(29, int(((y - hy) / (c.h - hy)) ** (1 / 1.5) * 29))
        x = c.rng.uniform(L[i][0], R[i][0])
        r = 7 * s
        c.d.ellipse((x - r * 1.4, y - r * 0.7, x + r * 1.4, y + r * 0.7), fill=dark(col, 0.18))


def dirt_ground(c, hy, ground, night, x0, x1):
    rng = c.rng
    for k in (-1, 1):                                # cart ruts converging on the horizon
        pts = [((x0 + x1) / 2 + k * (x1 - x0) * (0.02 + 0.16 * u) + (x1 - x0) * 0.05 * math.sin(u * 4), hy + (c.h - hy) * u ** 1.4) for u in np.linspace(0, 1, 24)]
        for a, b, u in zip(pts, pts[1:], np.linspace(0, 1, 23)):
            c.d.line((a, b), fill=dark(ground, 0.16), width=max(1, int(3 + 26 * u)))
            c.d.line(((a[0] + 10 * u, a[1]), (b[0] + 10 * u, b[1])), fill=light(ground, 0.12), width=max(1, int(1 + 5 * u)))
    for y, s in rows(c, hy, 90, 1.35):
        x = rng.uniform(x0 + 6, x1 - 6)
        r = rng.uniform(4, 13) * s
        tone = mix(ground, STONE, 0.5)
        c.d.ellipse((x - r * 1.5, y - r * 0.4, x + r * 1.7, y + r * 0.9), fill=dark(ground, 0.24))
        c.d.ellipse((x - r * 1.4, y - r * 0.8, x + r * 1.4, y + r * 0.6), fill=light(tone, 0.12 * rng.random()))
        if rng.random() < 0.16:
            tuft(c, rng.uniform(x0 + 8, x1 - 8), y, 34 * s, mix((132, 138, 84), ground, 0.35), 5)


def cobble_ground(c, hy, ground, night, x0, x1):
    """A paved street: rows of setts that grow towards the viewer, seen low."""
    rng = c.rng
    d = c.d
    d.rectangle((x0, hy, x1, c.h), fill=dark(ground, 0.2))
    y, k = hy + 2, 0
    while y < c.h:
        u = (y - hy) / (c.h - hy)
        rh = 7 + 42 * u
        cw = 20 + 96 * u
        x = x0 - (k % 2) * cw / 2 - rng.uniform(0, 8)
        while x < x1:
            w = cw * rng.uniform(0.82, 1.12)
            fade = 0.55 + 0.45 * u                   # quieter far away
            t = rng.uniform(-1, 1) * 0.10 * fade
            tone = light(ground, t) if t > 0 else dark(ground, -t)
            g = 2 + 3 * u
            a, b = max(x0, x + g / 2), min(x1, x + w - g / 2)
            if b - a > 4:
                d.rounded_rectangle((a, y + g / 2, b, y + rh - g / 2), radius=rh * 0.3, fill=tone)
                if rh > 14:
                    d.line((a + rh * 0.3, y + g / 2 + 1, b - rh * 0.3, y + g / 2 + 1), fill=light(tone, 0.16), width=max(1, int(rh * 0.07)))
            x += w
        y += rh
        k += 1


def water_ground(c, hy, ground, night, x0, x1):
    water(c, (x0 + x1) / 2, c.h + 30, x1 - x0, c.h + 30 - hy, ground, night, False)


def floor_ground(c, hy, ground, night, x0, x1):
    """Boards running away from the viewer, a skirting shadow and a worn, lit middle."""
    rng, d, n = c.rng, c.d, 11
    vx = (x0 + x1) / 2
    span = (x1 - x0)
    for k in range(-n, n):
        t = rng.uniform(-0.1, 0.1)
        tone = light(ground, t) if t > 0 else dark(ground, -t)
        a0, a1 = vx + k * span / n * 0.55, vx + (k + 1) * span / n * 0.55
        b0, b1 = vx + k * span / n * 1.35, vx + (k + 1) * span / n * 1.35
        d.polygon([(a0, hy), (a1, hy), (b1, c.h), (b0, c.h)], fill=tone)
        for _ in range(3):                           # grain
            u = rng.random()
            d.line((a0 + (a1 - a0) * u, hy, b0 + (b1 - b0) * u, c.h), fill=dark(tone, 0.09), width=2)
        d.line((a0, hy, b0, c.h), fill=dark(ground, 0.42), width=4)
        for _ in range(2):
            u = rng.uniform(0.05, 0.95)
            yy = hy + (c.h - hy) * u
            d.line((a0 + (b0 - a0) * u, yy, a1 + (b1 - a1) * u, yy), fill=dark(ground, 0.42), width=3)
            for e in (0.2, 0.8):
                nx = a0 + (b0 - a0) * u + ((a1 + (b1 - a1) * u) - (a0 + (b0 - a0) * u)) * e
                d.ellipse((nx - 3, yy + 9, nx + 3, yy + 15), fill=dark(ground, 0.5))
    c.soft(lambda q, p: q.rectangle([*p(x0, hy), *p(x1, hy + 26)], fill=255), (x0, hy, x1, hy + 26), (30, 22, 18), 0.5, 16)
    c.soft(lambda q, p: q.ellipse([*p(vx - span * 0.36, hy + (c.h - hy) * 0.2), *p(vx + span * 0.36, hy + (c.h - hy) * 0.8)], fill=255),
           (vx - span * 0.36, hy + 40, vx + span * 0.36, c.h), light(ground, 0.4), 0.3, 60)


def indoor_wall(c, hy, wall, setting, x0, x1):
    """Plaster with stains, posts and beams of the style, and a skirting."""
    rng, d = c.rng, c.d
    n = int(hy)
    tex = (noise(x1 - x0, n, c.h / 14, rng) - 0.5) * 22 + (noise(x1 - x0, n, c.h / 90, rng) - 0.5) * 10
    v = np.linspace(-12, 8, n)[:, None]
    band = np.array(wall, np.float32)[None, None] + (tex + v)[..., None]
    c.img.paste(Image.fromarray(np.clip(band, 0, 255).astype(np.uint8)), (x0, 0))
    beam = dark(WOOD, 0.18)
    kind = setting.get('interior', 'beams')
    if kind == 'beams':
        for u in (0.0, 0.5, 1.0):
            bx = x0 + (x1 - x0) * u
            timber(c, bx - 26, 0, bx + 26, hy, beam, True)
        timber(c, x0, hy * 0.115, x1, hy * 0.155, beam, False)
        for u in (0.25, 0.75):                       # braces up to the beam
            bx = x0 + (x1 - x0) * u
            for s in (-1, 1):
                d.line((bx + s * (x1 - x0) * 0.25, hy * 0.3, bx + s * (x1 - x0) * 0.13, hy * 0.155), fill=beam, width=34)
    elif kind == 'panels':
        d.rectangle((x0, 0, x1, hy * 0.05), fill=light(wall, 0.4))
        d.rectangle((x0, hy * 0.05, x1, hy * 0.058), fill=dark(wall, 0.3))
    elif kind == 'masonry':
        courses(c, x0, 0, x1, hy, wall, 74, 190, 0.10)
    if kind != 'masonry':                            # boarding up to the elbow
        top = hy * (0.72 if kind == 'panels' else 0.80)
        tone = mix(wall, WOOD, 0.45) if kind != 'panels' else light(wall, 0.25)
        d.rectangle((x0, top, x1, hy), fill=tone)
        d.rectangle((x0, top - 14, x1, top), fill=light(tone, 0.2))
        d.rectangle((x0, top, x1, top + 6), fill=dark(tone, 0.35))
        step = (x1 - x0) / (6 if kind == 'panels' else 15)
        x = x0
        while x < x1:
            if kind == 'panels':
                d.rectangle((x + 24, top + 34, x + step - 24, hy - 46), outline=dark(tone, 0.22), width=6)
                d.line((x + 24, hy - 46, x + step - 24, hy - 46), fill=light(tone, 0.4), width=5)
            else:
                d.line((x, top + 6, x, hy), fill=dark(tone, 0.28), width=4)
                d.line((x + 5, top + 6, x + 5, hy), fill=light(tone, 0.14), width=2)
            x += step
        d.rectangle((x0, hy - 28, x1, hy), fill=dark(tone, 0.2))


def timber(c, x0, y0, x1, y1, col, vertical):
    d = c.d
    x0, x1 = max(-4, x0), min(c.w + 4, x1)
    d.rectangle((x0, y0, x1, y1), fill=col, outline=dark(col, 0.5), width=3)
    for _ in range(4):
        u = c.rng.uniform(0.15, 0.85)
        if vertical:
            d.line((x0 + (x1 - x0) * u, y0, x0 + (x1 - x0) * u, y1), fill=dark(col, 0.2), width=2)
        else:
            d.line((x0, y0 + (y1 - y0) * u, x1, y0 + (y1 - y0) * u), fill=dark(col, 0.2), width=2)
    if vertical:
        d.line((x0 + 5, y0, x0 + 5, y1), fill=light(col, 0.18), width=4)
    else:
        d.line((x0, y0 + 5, x1, y0 + 5), fill=light(col, 0.18), width=4)


def courses(c, x0, y0, x1, y1, col, rh, bw, vary=0.09, joint=None, every=None, band=None):
    """Stone or brick courses; every nth rows can be bands of another colour (brick in a stone wall)."""
    rng, d = c.rng, c.d
    joint = joint or dark(col, 0.3)
    d.rectangle((x0, y0, x1, y1), fill=joint)
    y, k = y1, 0
    while y > y0:
        thin = bool(every and k % every >= every - 2)
        h = rh * (0.55 if thin else 1)
        base = band if thin else col
        x = x0 - (k % 2) * bw / 2
        while x < x1:
            w = bw * rng.uniform(0.8, 1.15)
            t = rng.uniform(-vary, vary)
            a, b, top = max(x0, x + 2), min(x1, x + w - 2), max(y0, y - h + 2)
            if b - a > 2 and y - 2 > top:
                tone = light(base, t) if t > 0 else dark(base, -t)
                d.rectangle((a, top, b, y - 2), fill=tone)
                if h > 16:
                    d.line((a, top, b, top), fill=light(tone, 0.2), width=2)
            x += w
        y -= h
        k += 1


# ------------------------------------------------------------------ water
def water(c, x, y, w, h, col, night, snow):
    """A body of water from y - h down to y: it darkens towards the viewer, waves grow."""
    rng, d = c.rng, c.d
    x0, x1, y0, y1 = int(max(0, x - w / 2)), int(min(c.w, x + w / 2)), int(max(0, y - h)), int(min(c.h, y))
    if x1 <= x0 or y1 <= y0:
        return
    n = y1 - y0
    u = np.linspace(0, 1, n)[:, None]
    far, near = light(col, 0.24), dark(col, 0.28)
    band = np.repeat((np.array(far)[None] * (1 - u) + np.array(near)[None] * u)[:, None, :], x1 - x0, 1).astype(np.float32)
    ripple = np.asarray(Image.fromarray(rng.random((max(2, n // 9), 26)).astype(np.float32)).resize((x1 - x0, n), Image.BICUBIC))
    band += (ripple[..., None] - 0.5) * 26
    c.img.paste(Image.fromarray(np.clip(band, 0, 255).astype(np.uint8)), (x0, y0))
    for k in range(int(n / 6)):
        v = rng.random() ** 0.8
        yy = y0 + n * v
        s = 0.25 + 0.75 * v
        cx, L = rng.uniform(x0, x1), rng.uniform(40, 170) * s
        a, b = max(x0, cx - L), min(x1, cx + L)
        if b - a < 12:
            continue
        pts = [(px, yy - 7 * s * math.sin(math.pi * (px - a) / (b - a)) + 3 * s * math.sin(px / (30 * s))) for px in np.linspace(a, b, 12)]
        d.line(pts, fill=light(col, 0.34) if k % 3 else dark(col, 0.36), width=max(1, int(5 * s)))
    edge = SNOW if snow else mix(col, (214, 200, 164), 0.65)
    for yy, s in ((y0, 0.4), (y1, 1.0)):             # the two banks: ice and snow, or wet sand
        pts = [(min(max(px, x0), x1), py) for px, py in wavy(x0, x1, yy, 8 * s, 24, rng, 4)]
        d.line([(px, py + 9 * s) for px, py in pts], fill=dark(col, 0.4), width=max(2, int(10 * s)))
        d.line(pts, fill=edge, width=max(2, int(12 * s)), joint='curve')


def reflection(c, x, y, w, h, col):
    """A broken mirror image under something that floats."""
    for k in range(9):
        u = k / 9
        yy = y + h * u
        L = w * (0.5 - 0.22 * u) * c.rng.uniform(0.7, 1.0)
        dx = c.rng.uniform(-0.05, 0.05) * w
        c.d.line((x - L + dx, yy, x + L + dx, yy), fill=col, width=max(2, int(h * 0.05)))


def ice(c, x, y, w, h):
    rng, d = c.rng, c.d
    n = max(5, int(w / (h * 2.6)))
    for k in range(n):
        fx = x - w / 2 + (k + rng.uniform(0.1, 0.9)) * w / n
        fy = y - rng.uniform(0, 0.55) * h
        fw, fh = rng.uniform(0.7, 1.35) * w / n * 0.9, h * rng.uniform(0.28, 0.5)
        m = 7
        top = [(fx + math.cos(a) * fw / 2 * rng.uniform(0.82, 1.1), fy + math.sin(a) * fh / 2 * rng.uniform(0.82, 1.1))
               for a in np.linspace(0, math.tau, m, endpoint=False)]
        thick = h * 0.16
        d.polygon([(px, py + thick) for px, py in top], fill=(126, 164, 190), outline=INK, width=c.ln)
        d.polygon(top, fill=(222, 234, 242), outline=INK, width=c.ln)
        cx, cy = fx, fy
        d.polygon([((px - cx) * 0.66 + cx - fw * 0.05, (py - cy) * 0.56 + cy - fh * 0.08) for px, py in top], fill=(244, 249, 252))
        d.line((cx - fw * 0.2, cy + fh * 0.1, cx, cy, cx + fw * 0.12, cy + fh * 0.2), fill=(168, 198, 216), width=c.ln)


# ------------------------------------------------------------------ buildings
def roof_rows(c, poly_at, n, col, scale):
    """Tiles or shingles: rows between two edges; poly_at(v) gives the left and right x and y at height v."""
    rng, d = c.rng, c.d
    for k in range(n):
        v0, v1 = k / n, (k + 1) / n
        (a0, y0, b0), (a1, y1, b1) = poly_at(v0), poly_at(v1)
        d.polygon([(a0, y0), (b0, y0), (b1, y1), (a1, y1)], fill=dark(col, 0.05 * (k % 2)))
        x = a1 + (k % 2) * scale / 2
        while x < b1:
            t = rng.uniform(-0.12, 0.12)
            tone = light(col, t) if t > 0 else dark(col, -t)
            if b1 - x > 4 and y1 - y0 > 3:
                d.rectangle((x + 1, y0 + 1, min(b1, x + scale - 1), y1 - 1), fill=tone)
            x += scale
        d.line((a1, y1, b1, y1), fill=dark(col, 0.34), width=max(1, c.ln // 2))


def window(c, x, y, w, h, lit, shutters=None, panes=(2, 3), frame=(236, 230, 214)):
    d = c.d
    if shutters:
        for s in (-1, 1):
            a = x + s * w * 0.76
            d.rectangle((a - w * 0.24, y - h / 2, a + w * 0.24, y + h / 2), fill=shutters, outline=INK, width=max(1, c.ln // 2))
            for k in range(1, 5):
                yy = y - h / 2 + h * k / 5
                d.line((a - w * 0.18, yy, a + w * 0.18, yy), fill=dark(shutters, 0.3), width=max(1, c.ln // 2))
    if lit:
        c.glow(x, y, max(w, h) * 0.9, GLOW, 0.35)
    d.rectangle((x - w * 0.56, y - h * 0.56, x + w * 0.56, y + h * 0.56), fill=frame, outline=INK, width=max(1, c.ln // 2))
    glass = GLOW if lit else (92, 112, 130)
    d.rectangle((x - w * 0.44, y - h * 0.46, x + w * 0.44, y + h * 0.46), fill=glass)
    d.polygon([(x - w * 0.44, y - h * 0.1), (x + w * 0.1, y - h * 0.46), (x + w * 0.34, y - h * 0.46), (x - w * 0.44, y + h * 0.16)], fill=light(glass, 0.3))
    for k in range(1, panes[0]):
        xx = x - w * 0.44 + w * 0.88 * k / panes[0]
        d.line((xx, y - h * 0.46, xx, y + h * 0.46), fill=frame, width=max(1, c.ln // 2 + 1))
    for k in range(1, panes[1]):
        yy = y - h * 0.46 + h * 0.92 * k / panes[1]
        d.line((x - w * 0.44, yy, x + w * 0.44, yy), fill=frame, width=max(1, c.ln // 2 + 1))
    d.rectangle((x - w * 0.62, y + h * 0.54, x + w * 0.62, y + h * 0.64), fill=light(frame, 0.2), outline=INK, width=max(1, c.ln // 2))


def door(c, x, y, w, h, col, arch=False):
    d = c.d
    d.rectangle((x - w * 0.62, y - h * 1.06, x + w * 0.62, y), fill=light(mix(col, STONE, 0.7), 0.2), outline=INK, width=max(1, c.ln // 2))
    if arch:
        d.pieslice((x - w * 0.62, y - h * 1.3, x + w * 0.62, y - h * 0.8), 180, 360, fill=light(mix(col, STONE, 0.7), 0.2), outline=INK, width=max(1, c.ln // 2))
        d.pieslice((x - w / 2, y - h * 1.22, x + w / 2, y - h * 0.76), 180, 360, fill=col)
    d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=col, outline=INK if not arch else None, width=max(1, c.ln // 2))
    for k in range(1, 4):
        d.line((x - w / 2 + w * k / 4, y - h, x - w / 2 + w * k / 4, y), fill=dark(col, 0.3), width=max(1, c.ln // 2))
    for yy in (0.3, 0.78):
        d.line((x - w * 0.42, y - h * yy, x + w * 0.24, y - h * yy), fill=(50, 46, 48), width=max(2, c.ln))
    d.ellipse((x + w * 0.26, y - h * 0.5, x + w * 0.38, y - h * 0.42), fill=(214, 176, 88))
    d.rectangle((x - w * 0.78, y - h * 0.05, x + w * 0.78, y + h * 0.04), fill=STONE, outline=INK, width=max(1, c.ln // 2))


def smoke(c, x, y, h, base):
    for k in range(6):
        u = k / 5
        r = h * (0.05 + 0.12 * u)
        c.glow(x + h * 0.32 * u * u + h * 0.03 * math.sin(k * 2.1), y - h * 0.8 * u, r * 1.5, light(base, 0.35), 0.42 * (1 - 0.7 * u))


def snow_cap(c, pts, th):
    """Snow lying along an edge."""
    low = [(px, py + th * (0.5 + 0.5 * math.sin(i * 1.9) ** 2)) for i, (px, py) in enumerate(pts)]
    c.d.polygon([(px, py - th * 0.55) for px, py in pts] + low[::-1], fill=SNOW, outline=(150, 170, 200), width=max(1, c.ln // 2))


def terrace(c, x, y, w, h, st, tint, env):
    """A London brick terrace front: flat face, a party wall standing above the roof, sash windows, a cellar hatch."""
    rng, d, ln = c.rng, c.d, c.ln
    walls = st.get('walls', [[170, 112, 90]])
    wall = tuple(walls[int(rng.integers(len(walls)))])
    if tint:
        wall = mix(wall, tint, 0.25)
    trim = tuple(st.get('trim', [236, 228, 208]))
    roof = tuple(st.get('roof', [88, 84, 92]))
    lit = env['lit']
    c.shadow(x + w * 0.1, y + h * 0.01, w * 1.3, h * 0.10, 0.34)
    top = y - h
    d.polygon([(x - w * 0.46, top + h * 0.1), (x - w * 0.34, top - h * 0.04), (x + w * 0.34, top - h * 0.04), (x + w * 0.46, top + h * 0.1)],
              fill=roof, outline=INK, width=ln)
    for s in (-1, 1):                                # party walls and chimneys above the roof
        cx = x + s * w * 0.44
        d.rectangle((cx - w * 0.06, top - h * 0.12, cx + w * 0.06, top + h * 0.1), fill=dark(wall, 0.2), outline=INK, width=ln)
        for k in (-1, 1):
            d.rectangle((cx + k * w * 0.025 - w * 0.016, top - h * 0.17, cx + k * w * 0.025 + w * 0.016, top - h * 0.12), fill=(186, 116, 82), outline=INK, width=max(1, ln // 2))
    courses(c, x - w / 2, top + h * 0.08, x + w / 2, y, wall, max(8, h * 0.028), max(20, w * 0.11), 0.10)
    d.rectangle((x - w / 2, top + h * 0.08, x + w / 2, y), outline=INK, width=ln)
    d.rectangle((x - w * 0.52, top + h * 0.06, x + w * 0.52, top + h * 0.11), fill=trim, outline=INK, width=max(1, ln // 2))
    for row, v in enumerate((0.76, 0.51)):
        for u in (-0.28, 0.0, 0.28):
            wx, wy = x + w * u, y - h * v
            d.rectangle((wx - w * 0.095, wy - h * 0.022, wx + w * 0.095, wy), fill=dark(wall, 0.35))   # brick arch
            window(c, wx, wy, w * 0.15, h * 0.15, lit and (row + int(u * 10)) % 2 == 0, None, (3, 4), trim)
    door(c, x - w * 0.27, y, w * 0.19, h * 0.27, tint and dark(tint, 0.1) or (62, 78, 70), True)
    for u in (0.06, 0.3):
        window(c, x + w * u, y - h * 0.27, w * 0.15, h * 0.15, lit, None, (3, 3), trim)
    d.rectangle((x + w * 0.04, y - h * 0.075, x + w * 0.38, y), fill=(38, 30, 30), outline=INK, width=ln)      # cellar window
    for k in range(1, 6):
        bx = x + w * (0.04 + 0.34 * k / 6)
        d.line((bx, y - h * 0.075, bx, y), fill=(96, 92, 96), width=max(2, ln // 2 + 1))


AMBER = (188, 112, 38)
FOAM = (244, 232, 204)
HOOP = (72, 70, 78)


def vat(c, x, y, w, h, env, slipped=False, burst=False):
    """A brewery porter vat: a tall wooden cask bound with iron hoops, base at (x, y).
    slipped: one hoop has dropped at one end, leaving a pale mark. burst: the front has given way."""
    d, ln, rng = c.d, c.ln, c.rng
    col = mix(WOOD, env['ground'], 0.06)

    def half(v):                                     # half width at height v (0 base .. 1 rim): wider at the foot
        return w * (0.5 - 0.09 * v)

    c.shadow(x, y, w * 1.25, h * 0.08, 0.42)
    vs = np.linspace(0, 1, 16)
    left = [(x - half(v), y - h * v) for v in vs]
    d.polygon(left + [(x + half(v), y - h * v) for v in vs[::-1]], fill=col, outline=INK, width=ln * 2)
    n = 17
    for k in range(n):
        u = -1 + 2 * (k + 0.5) / n
        tone = dark(col, 0.05 + 0.3 * max(0.0, u) ** 1.5) if k % 2 else light(col, 0.05 * max(0.0, -u))
        d.polygon([(x + half(0) * (u - 1 / n), y - 4), (x + half(1) * (u - 1 / n), y - h + 4),
                   (x + half(1) * (u + 1 / n), y - h + 4), (x + half(0) * (u + 1 / n), y - 4)], fill=tone)
        d.line((x + half(0) * (u - 1 / n), y - 4, x + half(1) * (u - 1 / n), y - h + 4), fill=dark(col, 0.42), width=max(2, ln))
    th = h * 0.042
    heights = (0.07, 0.22, 0.40, 0.58, 0.76, 0.92)

    def hoop(va, vb, colour=HOOP):
        a, b = half(va) + w * 0.012, half(vb) + w * 0.012
        pts = [(x - a + (a + b) * t, y - h * (va + (vb - va) * t) + h * 0.018 * arch(t)) for t in np.linspace(0, 1, 18)]
        d.polygon(pts + [(px, py - th) for px, py in pts[::-1]], fill=colour, outline=INK, width=ln)
        for t in range(1, 17, 3):
            px, py = pts[t]
            d.ellipse((px - th * 0.14, py - th * 0.64, px + th * 0.14, py - th * 0.36), fill=light(colour, 0.35))

    for i, v in enumerate(heights):
        if slipped and i == 2:
            d.line((x - half(v), y - h * v - th * 0.5, x + half(v), y - h * v - th * 0.5), fill=light(col, 0.3), width=int(th * 0.7))
            hoop(v + 0.005, v - 0.15)
            continue
        if burst and i in (1, 2, 3):
            continue
        hoop(v, v)
    d.ellipse((x - half(1), y - h - h * 0.028, x + half(1), y - h + h * 0.028), fill=dark(col, 0.2), outline=INK, width=ln * 2)
    d.ellipse((x - half(1) * 0.9, y - h - h * 0.018, x + half(1) * 0.9, y - h + h * 0.018), fill=dark(col, 0.45))
    lx = x - half(0) - w * 0.085                     # a ladder to the top, for scale
    for off in (-w * 0.04, w * 0.04):
        d.line((lx + off, y, lx + off + w * 0.09, y - h * 1.04), fill=dark(WOOD, 0.25), width=ln * 4)
    for k in range(1, 15):
        v = k / 15
        d.line((lx - w * 0.04 + w * 0.09 * v, y - h * 1.04 * v, lx + w * 0.04 + w * 0.09 * v, y - h * 1.04 * v), fill=dark(WOOD, 0.25), width=ln * 3)
    if burst:
        cy = y - h * 0.4
        hole = [(x + w * (0.05 + (0.30 + 0.09 * (k % 2)) * math.cos(k / 14 * math.tau)), cy - h * (0.23 + 0.07 * (k % 2)) * math.sin(k / 14 * math.tau)) for k in range(14)]
        d.polygon(hole, fill=(60, 34, 20), outline=INK, width=ln * 2)
        gush = [(x - w * 0.14, cy - h * 0.06), (x + w * 0.24, cy - h * 0.09), (x + w * 0.52, y - h * 0.16), (x + w * 0.74, y + h * 0.03),
                (x - w * 0.62, y + h * 0.03), (x - w * 0.42, y - h * 0.18)]
        d.polygon(gush, fill=AMBER, outline=INK, width=ln * 2)
        for k in range(46):
            px, py = x + rng.uniform(-0.64, 0.72) * w, y - abs(rng.normal(0, 0.09)) * h
            r = rng.uniform(0.012, 0.042) * w
            d.ellipse((px - r, py - r * 0.7, px + r, py + r * 0.7), fill=FOAM, outline=INK, width=max(1, ln // 2))
        for k in range(8):                           # staves thrown out
            px, py = x + rng.uniform(-0.6, 0.62) * w, cy + rng.uniform(-0.2, 0.34) * h
            a = rng.uniform(-1.3, 1.3)
            ex, ey = math.cos(a) * w * 0.13, math.sin(a) * w * 0.13
            d.line((px - ex, py - ey, px + ex, py + ey), fill=INK, width=int(w * 0.045))
            d.line((px - ex, py - ey, px + ex, py + ey), fill=col, width=int(w * 0.045) - ln * 2)


def flood(c, x, y, w, h, env):
    """A wave of porter across the street: amber water with a foam crest, carrying casks, planks and bricks."""
    d, ln, rng = c.d, c.ln, c.rng

    def crest(t):
        return y - h * (0.55 + 0.42 * math.exp(-((t - 0.3) / 0.2) ** 2) + 0.07 * math.sin(t * 19))

    top = [(x - w / 2 + w * t, crest(t)) for t in np.linspace(0, 1, 48)]
    d.polygon(top + [(x + w / 2, c.h), (x - w / 2, c.h)], fill=AMBER, outline=INK, width=ln * 2)
    for off, k in ((0.2, 0.14), (0.42, 0.24), (0.66, 0.34)):
        d.line([(px, py + h * off) for px, py in top], fill=dark(AMBER, k), width=max(6, ln * 3), joint='curve')
    for px, py in top[::2]:
        for _ in range(3):
            qx, qy = px + rng.uniform(-0.03, 0.03) * w, py + rng.uniform(-0.05, 0.06) * h
            r = rng.uniform(0.016, 0.034) * w
            d.ellipse((qx - r, qy - r, qx + r, qy + r), fill=FOAM, outline=INK, width=max(1, ln // 2))
    for k in range(34):                              # bricks of the broken wall
        px, py = x + rng.uniform(-0.48, 0.48) * w, y - rng.uniform(-0.25, 0.42) * h
        bw, bh = w * 0.032, w * 0.016
        a = rng.uniform(-1.2, 1.2)
        ca, sa = math.cos(a), math.sin(a)
        d.polygon([(px + ca * i * bw - sa * j * bh, py + sa * i * bw + ca * j * bh) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                  fill=(164, 90, 68), outline=INK, width=ln)
    for k in range(5):                               # planks and staves
        px, py = x + rng.uniform(-0.45, 0.45) * w, y - rng.uniform(0.0, 0.34) * h
        a = rng.uniform(-0.6, 0.6)
        ex, ey = math.cos(a) * w * 0.085, math.sin(a) * w * 0.085
        d.line((px - ex, py - ey, px + ex, py + ey), fill=INK, width=int(w * 0.026))
        d.line((px - ex, py - ey, px + ex, py + ey), fill=WOOD, width=int(w * 0.026) - ln * 2)
    barrel(c, x + w * 0.22, y - h * 0.12, h * 0.34, env)
    barrel(c, x - w * 0.34, y + h * 0.1, h * 0.28, env)


def tea_table(c, x, y, w, h, env):
    """A small table with a cloth, a teapot and two cups."""
    d, ln = c.d, c.ln
    top = y - h
    c.shadow(x, y, w * 1.15, h * 0.18, 0.34)
    for s_ in (-1, 1):
        d.rectangle((x + s_ * w * 0.36 - w * 0.03, top, x + s_ * w * 0.36 + w * 0.03, y), fill=dark(WOOD, 0.2), outline=INK, width=ln)
    d.polygon([(x - w / 2, top), (x + w / 2, top), (x + w * 0.46, top + h * 0.34), (x - w * 0.46, top + h * 0.34)], fill=(236, 228, 208), outline=INK, width=ln)
    for k in range(1, 6):
        xx = x - w * 0.46 + w * 0.92 * k / 6
        d.line((xx, top + 4, xx, top + h * 0.33), fill=(196, 150, 140), width=max(2, ln))
    pw, ph = w * 0.22, h * 0.34
    d.ellipse((x - pw / 2, top - ph, x + pw / 2, top), fill=(92, 108, 150), outline=INK, width=ln)
    d.line((x + pw * 0.45, top - ph * 0.5, x + pw * 0.86, top - ph * 0.9), fill=(92, 108, 150), width=max(5, int(ph * 0.14)))
    d.arc((x - pw * 0.86, top - ph * 0.82, x - pw * 0.3, top - ph * 0.22), 90, 270, fill=INK, width=max(4, ln * 2))
    d.ellipse((x - pw * 0.12, top - ph * 1.14, x + pw * 0.12, top - ph * 0.96), fill=(92, 108, 150), outline=INK, width=ln)
    for s_ in (-1, 1):
        cx = x + s_ * w * 0.3
        d.chord((cx - w * 0.07, top - ph * 0.62, cx + w * 0.07, top + ph * 0.02), 0, 180, fill=(246, 242, 232), outline=INK, width=ln)


def jetty(c, x, y, w, h, st, tint, env):
    """A timber-framed house whose upper floors step out over the street (London before 1666)."""
    rng, d, ln = c.rng, c.d, c.ln
    wall = tuple(st['walls'][int(rng.integers(len(st['walls'])))])
    if tint:
        wall = mix(wall, tint, 0.25)
    beam = tuple(st.get('trim', [88, 62, 46]))
    roof = tuple(st.get('roof', [120, 82, 66]))
    lit = env['lit']
    c.shadow(x + w * 0.1, y + h * 0.01, w * 1.35, h * 0.10, 0.34)
    bw = max(4, int(w * 0.04))
    floors = ((0.0, 0.34, 0.40), (0.34, 0.62, 0.47), (0.62, 0.88, 0.54))   # bottom, top, half width (grows upwards)
    for i, (a, b, half) in enumerate(floors):
        x0, x1, y1, y0 = x - w * half, x + w * half, y - h * a, y - h * b
        d.rectangle((x0, y0, x1, y1), fill=wall, outline=INK, width=ln)
        for u in np.linspace(0, 1, 5):
            d.line((x0 + (x1 - x0) * u, y0, x0 + (x1 - x0) * u, y1), fill=beam, width=bw)
        for u in (0.0, 0.75):                        # braces in the end bays
            a0, a1 = x0 + (x1 - x0) * u, x0 + (x1 - x0) * (u + 0.25)
            d.line((a0, y1, a1, y0) if u else (a0, y0, a1, y1), fill=beam, width=max(3, bw - 2))
        for yy in (y0, y1):
            d.line((x0, yy, x1, yy), fill=beam, width=bw + 2)
        if i:                                        # the overhang throws a shadow on the floor below
            d.rectangle((x0 + w * 0.05, y1 + 2, x1 - w * 0.05, y1 + 2 + max(1.0, h * 0.025)), fill=dark(wall, 0.42))
            for u in (0.375, 0.625):
                window(c, x0 + (x1 - x0) * u, y1 - (y1 - y0) * 0.22, w * 0.17, (y1 - y0) * 0.56, lit, None, (3, 3), beam)
    door(c, x - w * 0.14, y, w * 0.2, h * 0.2, dark(WOOD, 0.2), True)
    window(c, x + w * 0.2, y - h * 0.09, w * 0.2, h * 0.11, lit, None, (3, 2), beam)
    peak = y - h * 1.14
    d.polygon([(x - w * 0.6, y - h * 0.88), (x, peak), (x + w * 0.6, y - h * 0.88)], fill=roof, outline=INK, width=ln)
    d.polygon([(x - w * 0.4, y - h * 0.89), (x, peak + h * 0.07), (x + w * 0.4, y - h * 0.89)], fill=wall, outline=INK, width=ln)
    d.line((x, peak + h * 0.07, x, y - h * 0.89), fill=beam, width=bw)


def house(c, x, y, w, h, st, tint, env):
    """One building of the style, base at (x, y). tint: the colour of the side that holds it."""
    rng, d, ln = c.rng, c.d, c.ln
    kind = st.get('house', 'plain')
    if kind == 'terrace':
        terrace(c, x, y, w, h, st, tint, env)
        return
    if kind == 'jetty':
        jetty(c, x, y, w, h, st, tint, env)
        return
    snow, lit = env['snow'], env['lit']
    wall = tuple(st.get('walls', [[222, 206, 176]])[int(rng.integers(len(st.get('walls', [0]))))])
    roof = tuple(st.get('roof', [168, 92, 68]))
    trim = dark(tint, 0.05) if tint else tuple(st.get('trim', [104, 84, 70]))
    if tint:
        wall = mix(wall, tint, 0.38)
    c.shadow(x + w * 0.1, y + h * 0.01, w * 1.35, h * 0.10, 0.34)
    sw = w * 0.16                                    # the shaded side wall that gives the box its depth
    if kind in ('timber', 'thatch', 'plain'):        # gable to the street
        by = y - h * {'timber': 0.56, 'thatch': 0.36, 'plain': 0.56}[kind]
        peak = y - h * (1.12 if kind == 'timber' else 1.0)
        over = w * (0.60 if kind != 'thatch' else 0.66)
        d.polygon([(x + w / 2, by), (x + w / 2 + sw, by - h * 0.03), (x + w / 2 + sw, y - h * 0.02), (x + w / 2, y)], fill=dark(wall, 0.3), outline=INK, width=ln)
        d.rectangle((x - w / 2, by, x + w / 2, y), fill=wall, outline=INK, width=ln)
        d.polygon([(x, peak), (x + sw, peak - h * 0.02), (x + over + sw, by + h * 0.03), (x + over, by + h * 0.05)], fill=dark(roof, 0.12), outline=INK, width=ln)
        for k in range(1, 9):                        # tile rows on the slope we see from the side
            u = k / 9
            d.line((x + over * u, peak + (by + h * 0.05 - peak) * u, x + over * u + sw, peak - h * 0.02 + (by + h * 0.05 - peak) * u), fill=dark(roof, 0.36), width=max(1, ln // 2))
        d.polygon([(x - w / 2, by + 2), (x, peak + h * 0.07), (x + w / 2, by + 2)], fill=light(wall, 0.06), outline=INK, width=ln)
        if kind == 'timber':
            beam = dark(WOOD, 0.34)
            bw = max(4, int(w * 0.045))
            mid = y - h * 0.28
            courses(c, x - w / 2 + ln, mid, x + w / 2 - ln, y - ln, mix(STONE, wall, 0.35), h * 0.035, w * 0.13)
            for yy in (by, mid, (by + mid) / 2):
                d.line((x - w * 0.53, yy, x + w * 0.53, yy), fill=beam, width=bw)
            for u in (-0.48, -0.17, 0.17, 0.48):
                d.line((x + w * u, by, x + w * u, mid), fill=beam, width=bw)
            for s in (-1, 1):
                d.line((x + s * w * 0.46, mid, x + s * w * 0.19, (by + mid) / 2), fill=beam, width=max(3, bw - 2))
                d.line((x + s * w * 0.40, by - h * 0.005, x + s * w * 0.05, peak + h * 0.17), fill=beam, width=max(3, bw - 2))
            d.line((x, peak + h * 0.1, x, by), fill=beam, width=bw)
            d.line((x - w * 0.27, by - h * 0.20, x + w * 0.27, by - h * 0.20), fill=beam, width=bw)
            for u in (-0.325, 0.325):
                window(c, x + w * u, by + (mid - by) * 0.27, w * 0.15, h * 0.075, lit, None, (3, 3), beam)
            window(c, x, by - h * 0.11, w * 0.17, h * 0.085, lit, trim if tint else None, (2, 2), beam)
            d.rectangle((x - w * 0.09, peak + h * 0.19, x + w * 0.09, peak + h * 0.25), fill=(56, 42, 36), outline=beam, width=max(2, ln))   # open loft
            door(c, x - w * 0.2, y, w * 0.2, h * 0.17, trim if tint else dark(WOOD, 0.15), True)
            window(c, x + w * 0.24, y - h * 0.15, w * 0.2, h * 0.09, lit, None, (3, 2), beam)
        elif kind == 'thatch':
            beam = dark(WOOD, 0.25)
            for u in (-0.46, 0.0, 0.46):
                d.line((x + w * u, by, x + w * u, y), fill=beam, width=max(4, int(w * 0.04)))
            for _ in range(26):                      # daub: hand-smeared patches and straw
                px, py = rng.uniform(x - w * 0.44, x + w * 0.44), rng.uniform(by + h * 0.03, y - h * 0.02)
                d.line((px, py, px + rng.uniform(-14, 14), py + rng.uniform(-6, 6)), fill=dark(wall, 0.14), width=max(1, ln // 2))
            door(c, x - w * 0.22, y, w * 0.2, h * 0.26, trim if tint else dark(WOOD, 0.1))
            sx, sy = x + w * 0.23, y - h * 0.2      # a wooden shutter, no glass, no chimney
            d.rectangle((sx - w * 0.1, sy - h * 0.06, sx + w * 0.1, sy + h * 0.05), fill=(52, 42, 36), outline=INK, width=ln)
            d.polygon([(sx - w * 0.1, sy - h * 0.06), (sx + w * 0.1, sy - h * 0.06), (sx + w * 0.12, sy - h * 0.005), (sx - w * 0.08, sy - h * 0.005)], fill=WOOD, outline=INK, width=max(1, ln // 2))
        else:
            for u in (-0.27, 0.27):
                window(c, x + w * u, y - h * 0.36, w * 0.17, h * 0.13, lit, trim)
            window(c, x, by - h * 0.12, w * 0.15, h * 0.09, lit, None, (2, 2))
            door(c, x, y, w * 0.2, h * 0.27, trim if tint else dark(WOOD, 0.05))
            d.rectangle((x - w / 2, y - h * 0.045, x + w / 2, y), fill=mix(STONE, wall, 0.2), outline=INK, width=max(1, ln // 2))
        bargew = max(6, int(w * (0.055 if kind != 'thatch' else 0.16)))
        for s in (-1, 1):                            # the roof edge
            d.line((x, peak, x + s * over, by + h * 0.05), fill=INK, width=bargew + 2 * ln)
        for s in (-1, 1):
            d.line((x, peak, x + s * over, by + h * 0.05), fill=dark(roof, 0.04 if s < 0 else 0.16), width=bargew)
        if kind == 'thatch':
            for s in (-1, 1):
                for k in range(34):
                    u = k / 34
                    px, py = x + s * over * u, peak + (by + h * 0.05 - peak) * u
                    a = rng.uniform(-1, 1) * bargew * 0.45
                    d.line((px, py + a - bargew * 0.3, px + s * w * 0.05, py + a + bargew * 0.35), fill=light(roof, 0.2) if k % 2 else dark(roof, 0.25), width=max(1, ln // 2 + 1))
            smoke(c, x + w * 0.02, peak, h * 0.55, env['sky'])
        else:
            cx = x + w * 0.26
            cy = peak + (by - peak) * 0.42
            d.rectangle((cx - w * 0.055, cy - h * 0.16, cx + w * 0.055, cy + h * 0.02), fill=(150, 92, 74), outline=INK, width=ln)
            d.rectangle((cx - w * 0.075, cy - h * 0.18, cx + w * 0.075, cy - h * 0.15), fill=(120, 74, 62), outline=INK, width=max(1, ln // 2))
            if env['smoke']:
                smoke(c, cx, cy - h * 0.18, h * 0.6, env['sky'])
        if snow:
            for s in (-1, 1):
                snow_cap(c, [(x + s * over * u, peak + (by + h * 0.05 - peak) * u - bargew * 0.5) for u in np.linspace(0, 1, 12)], h * 0.030)
    else:                                            # eaves to the street: clapboard, brick farm, Roman
        roman = kind == 'roman'
        by = y - h * (0.62 if not roman else 0.70)
        peak = y - h * (0.98 if not roman else 0.88)
        d.polygon([(x + w / 2, by), (x + w / 2 + sw * 0.5, peak + h * 0.03), (x + w / 2 + sw, by - h * 0.01), (x + w / 2 + sw, y - h * 0.02), (x + w / 2, y)], fill=dark(wall, 0.32), outline=INK, width=ln)
        d.rectangle((x - w / 2, by, x + w / 2, y), fill=wall, outline=INK, width=ln)
        if kind == 'clapboard':
            step = max(7, h * 0.024)
            yy = by + step
            while yy < y - h * 0.05:
                d.line((x - w / 2 + ln, yy, x + w / 2 - ln, yy), fill=dark(wall, 0.18), width=max(1, ln // 2 + 1))
                d.line((x + w / 2 + ln, yy, x + w / 2 + sw - ln, yy - h * 0.012), fill=dark(wall, 0.42), width=max(1, ln // 2))
                yy += step
            for s in (-1, 1):
                d.rectangle((x + s * (w / 2 - w * 0.02) - w * 0.018, by, x + s * (w / 2 - w * 0.02) + w * 0.018, y), fill=light(wall, 0.35))
            courses(c, x - w / 2 + ln, y - h * 0.05, x + w / 2 - ln, y - ln, (150, 144, 134), h * 0.022, w * 0.1)
            for u in (-0.33, 0.33):
                window(c, x + w * u, y - h * 0.24, w * 0.125, h * 0.125, lit, trim)
            for u in (-0.33, 0.0, 0.33):
                window(c, x + w * u, y - h * 0.485, w * 0.115, h * 0.105, lit and u != 0.0, trim)
            door(c, x, y, w * 0.15, h * 0.24, trim if tint else (110, 58, 46))
        elif kind == 'farm':
            for _ in range(16):                      # whitewash worn off the brick
                px, py = rng.uniform(x - w * 0.44, x + w * 0.4), rng.uniform(by + h * 0.05, y - h * 0.06)
                for k in range(3):
                    d.rectangle((px + (k % 2) * w * 0.02, py + k * h * 0.014, px + w * 0.05, py + k * h * 0.014 + h * 0.010), fill=mix((176, 104, 82), wall, 0.35))
            d.rectangle((x - w / 2, y - h * 0.07, x + w / 2, y), fill=(92, 86, 84), outline=INK, width=max(1, ln // 2))
            window(c, x - w * 0.32, y - h * 0.36, w * 0.13, h * 0.13, lit, trim)
            window(c, x + w * 0.02, y - h * 0.36, w * 0.13, h * 0.13, lit, trim)
            door(c, x + w * 0.31, y, w * 0.24, h * 0.36, trim if tint else (86, 98, 84), True)
        else:
            d.rectangle((x - w / 2 + ln, y - h * 0.22, x + w / 2 - ln, y), fill=mix((150, 62, 48), wall, 0.12))   # the red lower wall
            d.line((x - w / 2, y - h * 0.22, x + w / 2, y - h * 0.22), fill=INK, width=max(1, ln // 2))
            door(c, x, y, w * 0.2, h * 0.36, trim if tint else dark(WOOD, 0.2))
            for u in (-0.33, 0.33):                  # small, high windows
                wx, wy = x + w * u, y - h * 0.52
                d.rectangle((wx - w * 0.06, wy - h * 0.05, wx + w * 0.06, wy + h * 0.05), fill=GLOW if lit else (58, 46, 40), outline=INK, width=ln)
                d.line((wx, wy - h * 0.05, wx, wy + h * 0.05), fill=INK, width=max(1, ln // 2))
        o = w * 0.05

        def at(v):
            k = v
            return (x - w / 2 + w * 0.05 * (1 - k) - o * k, peak + (by + h * 0.015 - peak) * k, x + w / 2 + sw * 0.45 * (1 - k) + o * k)
        if roman:
            a0, y0, b0 = at(0)
            a1, y1, b1 = at(1)
            d.polygon([(a0, y0), (b0, y0), (b1, y1), (a1, y1)], fill=roof, outline=INK, width=ln)
            n = 15
            for k in range(n + 1):                   # rounded cover tiles running down over flat ones
                u = k / n
                d.line((a0 + (b0 - a0) * u, y0, a1 + (b1 - a1) * u, y1), fill=dark(roof, 0.38), width=max(3, int(w * 0.026)))
                d.line((a0 + (b0 - a0) * u - 2, y0, a1 + (b1 - a1) * u - 2, y1), fill=light(roof, 0.12), width=max(2, int(w * 0.015)))
                d.ellipse((a1 + (b1 - a1) * u - w * 0.017, y1 - w * 0.012, a1 + (b1 - a1) * u + w * 0.017, y1 + w * 0.022), fill=dark(roof, 0.1), outline=INK, width=1)
        else:
            roof_rows(c, at, 9, roof, max(8, w * 0.055))
            a0, y0, b0 = at(0)
            a1, y1, b1 = at(1)
            d.line((a0, y0, b0, y0, b1, y1, a1, y1, a0, y0), fill=INK, width=ln, joint='curve')
            for u in ((-0.36, 0.4) if kind == 'clapboard' else (0.3,)):
                cx = x + w * u
                courses(c, cx - w * 0.055, peak - h * 0.13, cx + w * 0.055, peak + h * 0.03, (158, 90, 72), h * 0.016, w * 0.04)
                d.rectangle((cx - w * 0.055, peak - h * 0.13, cx + w * 0.055, peak + h * 0.03), outline=INK, width=ln)
                d.rectangle((cx - w * 0.072, peak - h * 0.15, cx + w * 0.072, peak - h * 0.125), fill=(130, 80, 66), outline=INK, width=max(1, ln // 2))
                if snow:
                    d.ellipse((cx - w * 0.07, peak - h * 0.168, cx + w * 0.07, peak - h * 0.138), fill=SNOW)
            if env['smoke']:
                smoke(c, x + w * (-0.36 if kind == 'clapboard' else 0.3), peak - h * 0.16, h * 0.7, env['sky'])
        if snow and not roman:                       # snow on the upper two thirds of the roof
            m = 44
            top, low = [], []
            for i in range(m + 1):
                u = i / m
                v = 0.60 + 0.12 * math.sin(i * 0.55 + x) + 0.06 * math.sin(i * 1.15)
                a, yy, b = at(0)
                top.append((a + (b - a) * u, yy - h * 0.012))
                a, yy, b = at(v)
                low.append((a + (b - a) * u, yy))
            d.polygon(top + low[::-1], fill=SNOW, outline=(150, 170, 200), width=max(1, ln // 2))
            snow_cap(c, [(at(1)[0] + (at(1)[2] - at(1)[0]) * u, at(1)[1]) for u in np.linspace(0, 1, 18)], h * 0.018)
    if snow:                                         # a bank against the wall
        d.polygon([(x - w * 0.6, y + h * 0.02)] + [(x - w * 0.6 + w * 1.3 * u, y - h * 0.035 * abs(math.sin(u * 7 + x))) for u in np.linspace(0, 1, 16)] + [(x + w * 0.72, y + h * 0.02)], fill=SNOW)


def far_town(c, hy, spots, st, env):
    """A second row of roofs behind the houses, small and pale, so a town is more than three houses."""
    rng, d = c.rng, c.d
    x0, x1 = min(s[0] - s[2] for s in spots), max(s[0] + s[2] for s in spots)
    x0, x1 = max(-40, x0 - c.w * 0.25), min(c.w + 40, x1 + c.w * 0.25)
    wall = mix(tuple(st.get('walls', [[222, 206, 176]])[0]), env['sky'], 0.42)
    wall = dark(wall, 0.08)
    roof = mix(tuple(st.get('roof', [168, 92, 68])), env['sky'], 0.42)
    hh = max(s[3] for s in spots)
    steep = st.get('house') in ('timber', 'jetty')
    base = hy
    x = x0
    while x < x1:
        w = hh * rng.uniform(0.42, 0.62)
        h = hh * rng.uniform(0.62, 0.95)
        by, peak = base - h * (0.5 if steep else 0.6), base - h * (1.15 if steep else 0.95)
        d.rectangle((x, by, x + w, base + 6), fill=wall)
        d.polygon([(x - w * 0.05, by + 3), (x + w * 0.5, peak), (x + w * 1.05, by + 3)] if steep or rng.random() < 0.4 else
                  [(x - w * 0.05, by + 3), (x + w * 0.1, peak), (x + w * 0.9, peak), (x + w * 1.05, by + 3)], fill=mix(roof, SNOW, 0.5) if env['snow'] else roof)
        for k in range(2):
            for j in range(2):
                wx, wy = x + w * (0.22 + 0.4 * k), by + (base - by) * (0.16 + 0.42 * j)
                d.rectangle((wx, wy, wx + w * 0.14, wy + h * 0.07), fill=mix(GLOW, wall, 0.25) if env['lit'] and rng.random() < 0.6 else dark(wall, 0.22))
        x += w * rng.uniform(0.95, 1.25)


# ------------------------------------------------------------------ boats, tents, walls and the rest
def boat(c, x, y, w, h, st, tint, env, big):
    d, ln, rng = c.d, c.ln, c.rng
    kind = st.get('ship' if big else 'boat', 'rowing')
    hull = dark(WOOD, 0.3)
    paint = tint or (150, 96, 66)
    if env['afloat']:
        reflection(c, x, y + 4, w, h * (0.28 if big else 0.4), dark(env['water'], 0.42))

    def shell(x0, x1, top, sheer, rake):
        """A hull seen from the side: sheer lifts the ends, rake slopes them; planks and a painted top strake."""
        up = [(x0 + (x1 - x0) * u, top - sheer * abs(2 * u - 1) ** 2.4) for u in np.linspace(0, 1, 26)]
        lo = [(x0 + (x1 - x0) * (rake + (1 - 2 * rake) * u), y - (y - top) * 0.16 * abs(2 * u - 1) ** 3) for u in np.linspace(0, 1, 26)]
        d.polygon(up + lo[::-1], fill=hull, outline=INK, width=ln)
        for k in range(1, 5):
            v = k / 5
            pts = [(a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v) for a, b in zip(up, lo)]
            d.line(pts, fill=dark(hull, 0.35), width=max(1, ln // 2))
            d.line([(px, py + ln) for px, py in pts], fill=light(hull, 0.12), width=max(1, ln // 2))
        strake = [(a[0] + (b[0] - a[0]) * 0.1, a[1] + (b[1] - a[1]) * 0.1) for a, b in zip(up, lo)]
        d.line(strake, fill=paint, width=max(5, int((y - top) * 0.17)))
        d.line(up, fill=light(WOOD, 0.2), width=max(3, ln + 1))
        d.line([(px, py - ln) for px, py in up], fill=INK, width=max(1, ln // 2))
        return up
    if kind == 'durham':                             # about 60 x 8 ft, pointed and decked at both ends, poles, a long stern sweep
        top = y - h * 0.52
        d.line((x - w * 0.36, top, x - w * 0.62, y + h * 0.16), fill=light(WOOD, 0.1), width=max(5, int(h * 0.05)))   # the sweep
        d.polygon([(x - w * 0.60, y + h * 0.02), (x - w * 0.68, y + h * 0.2), (x - w * 0.64, y + h * 0.26), (x - w * 0.57, y + h * 0.08)], fill=WOOD, outline=INK, width=max(1, ln // 2))
        for u in (-0.2, 0.02, 0.24):                 # iron-tipped setting poles
            px = x + w * u
            d.line((px, y - h * 0.1, px + w * 0.05, y - h * 1.25), fill=INK, width=max(6, int(h * 0.055)))
            d.line((px, y - h * 0.1, px + w * 0.05, y - h * 1.25), fill=light(WOOD, 0.25), width=max(3, int(h * 0.03)))
        for u, s in ((-0.12, 1.0), (-0.02, 0.8), (0.12, 0.95)):   # barrels and bundles amidships
            bx, bw, bh = x + w * u, h * 0.3 * s, h * 0.42 * s
            d.rounded_rectangle((bx - bw / 2, top - bh * 0.75, bx + bw / 2, top + bh * 0.4), radius=bw * 0.2, fill=light(WOOD, 0.05), outline=INK, width=ln)
            for v in (0.2, 0.55):
                d.line((bx - bw / 2, top - bh * 0.75 + bh * v, bx + bw / 2, top - bh * 0.75 + bh * v), fill=(70, 66, 68), width=max(2, ln))
        up = shell(x - w / 2, x + w / 2, top, h * 0.10, 0.10)
        for s in (0, 1):                             # decked ends
            seg = up[:6] if s == 0 else up[-6:]
            d.polygon(seg + [(seg[-1 if s == 0 else 0][0], seg[-1 if s == 0 else 0][1] + h * 0.05)], fill=light(WOOD, 0.14), outline=INK, width=max(1, ln // 2))
        if env['snow']:
            snow_cap(c, up[8:18], h * 0.05)
    elif kind == 'ferry':                            # a flat scow with a ramp at each end, hauled along a rope
        top = y - h * 0.34
        d.line((x - w * 0.9, top - h * 0.62, x + w * 0.9, top - h * 0.66), fill=(196, 180, 148), width=max(3, ln + 1))
        for u in (-0.42, 0.42):
            d.line((x + w * u, top, x + w * u, top - h * 0.66), fill=INK, width=max(7, int(h * 0.07)))
            d.line((x + w * u, top, x + w * u, top - h * 0.66), fill=light(WOOD, 0.1), width=max(4, int(h * 0.045)))
        for s in (-1, 1):
            d.polygon([(x + s * w * 0.40, top), (x + s * w * 0.56, top - h * 0.16), (x + s * w * 0.58, top - h * 0.10), (x + s * w * 0.42, y - h * 0.02)], fill=light(WOOD, 0.12), outline=INK, width=ln)
        d.polygon([(x - w * 0.42, top), (x + w * 0.42, top), (x + w * 0.38, y), (x - w * 0.38, y)], fill=hull, outline=INK, width=ln)
        for v in (0.36, 0.68):
            d.line((x - w * 0.40, top + (y - top) * v, x + w * 0.40, top + (y - top) * v), fill=dark(hull, 0.35), width=max(1, ln // 2 + 1))
        d.line((x - w * 0.42, top + h * 0.03, x + w * 0.42, top + h * 0.03), fill=paint, width=max(5, int(h * 0.06)))
        for k in range(9):
            d.line((x + w * (-0.4 + 0.1 * k), top, x + w * (-0.4 + 0.1 * k), top + h * 0.05), fill=INK, width=max(1, ln // 2 + 1))
    elif kind == 'galley':                           # long and low, a raised stern, a row of oars, a lateen sail
        top = y - h * (0.2 if big else 0.34)
        mx, mt = x - w * 0.02, y - h * 1.0
        d.line((mx, top, mx, mt), fill=INK, width=max(8, int(w * 0.018)))
        d.line((mx, top, mx, mt), fill=WOOD, width=max(5, int(w * 0.012)))
        a, b = (x - w * 0.34, y - h * 0.48), (x + w * 0.27, y - h * 1.06)
        sail = [a, b, (x + w * 0.19, top - h * 0.05)]
        d.polygon(sail, fill=(238, 228, 204), outline=INK, width=ln)
        for k in range(1, 6):
            u = k / 6
            d.line((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[0] + (sail[2][0] - a[0]) * u, a[1] + (sail[2][1] - a[1]) * u), fill=(204, 190, 160), width=max(2, ln))
        d.line((a, b), fill=dark(WOOD, 0.2), width=max(6, int(w * 0.014)))
        for s in (-0.3, 0.3):
            d.line((mx, mt, x + w * s, top), fill=(80, 66, 54), width=max(1, ln // 2 + 1))
        up = shell(x - w / 2, x + w / 2, top, h * 0.10, 0.07)
        d.polygon([(x - w / 2, up[0][1]), (x - w * 0.53, up[0][1] - h * 0.10), (x - w * 0.38, up[0][1] - h * 0.10), (x - w * 0.36, top)], fill=paint, outline=INK, width=ln)
        d.line((x + w / 2, up[-1][1], x + w * 0.6, up[-1][1] - h * 0.02), fill=WOOD, width=max(6, int(h * 0.02)))     # the spur
        for k in range(13):
            u = x - w * 0.32 + k * w * 0.055
            d.line((u, top + (y - top) * 0.45, u - w * 0.05, y + h * 0.05), fill=INK, width=max(5, int(w * 0.011)))
            d.line((u, top + (y - top) * 0.45, u - w * 0.05, y + h * 0.05), fill=light(WOOD, 0.3), width=max(3, int(w * 0.006)))
    elif big:                                        # square-rigged
        top = y - h * 0.24
        for mx, s in ((-0.24, 0.84), (0.02, 1.0), (0.27, 0.76)):
            px, pt = x + w * mx, top - h * 0.74 * s
            d.line((px, top, px, pt), fill=INK, width=max(6, int(w * 0.016)))
            d.line((px, top, px, pt), fill=WOOD, width=max(3, int(w * 0.009)))
            for s2 in (-1, 1):
                d.line((px, pt, px + s2 * w * 0.10, top), fill=(92, 78, 64), width=max(1, ln // 2))
            for k, (v, ww) in enumerate(((0.10, 0.09), (0.36, 0.115), (0.64, 0.13))):
                y0, y1 = pt + (top - pt) * v, pt + (top - pt) * (v + 0.23)
                a = w * ww * s
                belly = [(px - a, y0), (px + a, y0), (px + a * 1.12, (y0 + y1) / 2), (px + a * 0.95, y1), (px, y1 - (y1 - y0) * 0.16), (px - a * 0.95, y1), (px - a * 0.9, (y0 + y1) / 2)]
                d.polygon(belly, fill=(240, 232, 212), outline=INK, width=ln)
                d.polygon([(px + a * 0.35, y0), (px + a, y0), (px + a * 1.12, (y0 + y1) / 2), (px + a * 0.95, y1), (px + a * 0.45, y1 - (y1 - y0) * 0.08)], fill=(218, 206, 180))
                d.line((px - a * 1.08, y0, px + a * 1.08, y0), fill=dark(WOOD, 0.2), width=max(3, ln + 1))
        d.line((x + w * 0.46, top - h * 0.02, x + w * 0.64, top - h * 0.16), fill=WOOD, width=max(4, int(h * 0.014)))
        shell(x - w / 2, x + w / 2, top, h * 0.07, 0.08)
        for k in range(6):
            ox = x - w * 0.32 + k * w * 0.125
            d.rectangle((ox - w * 0.016, top + (y - top) * 0.36, ox + w * 0.016, top + (y - top) * 0.58), fill=(40, 32, 28), outline=light(hull, 0.3), width=max(1, ln // 2))
    else:
        top = y - h * 0.5
        d.line((x - w * 0.05, top, x - w * 0.05, y - h), fill=dark(WOOD, 0.1), width=max(4, int(h * 0.05)))
        d.polygon([(x - w * 0.04, y - h * 0.98), (x + w * 0.27, top - h * 0.06), (x - w * 0.04, top - h * 0.05)], fill=(238, 228, 204), outline=INK, width=ln)
        shell(x - w / 2, x + w / 2, top, h * 0.12, 0.12)
        for u in (-0.2, 0.16):
            d.line((x + w * u, top + h * 0.05, x + w * (u - 0.14), y + h * 0.14), fill=light(WOOD, 0.2), width=max(4, int(h * 0.05)))
    if env['afloat']:
        c.d.line([(px, y + 5 * math.sin(px / 26)) for px in np.arange(x - w * 0.52, x + w * 0.52, 18)], fill=light(env['water'], 0.5), width=max(3, ln + 1))


def tent(c, x, y, w, h, st, tint, env):
    d, ln = c.d, c.ln
    leather = st.get('tent') == 'leather'
    base = (150, 112, 78) if leather else (228, 218, 194)
    cloth = mix(base, tint, 0.45) if tint else base
    c.shadow(x + w * 0.12, y, w * 1.5, h * 0.14, 0.34)
    dx = w * 0.42                                    # a wedge tent: the open end and one long slope
    d.polygon([(x, y - h), (x + dx, y - h * 0.96), (x + w / 2 + dx, y - h * 0.05), (x + w / 2, y)], fill=dark(cloth, 0.22), outline=INK, width=ln)
    for k in range(1, 5):                            # seams between the strips
        u = k / 5
        d.line((x + dx * u, y - h * (1 - 0.04 * u), x + w / 2 + dx * u, y - h * 0.05 * u), fill=dark(cloth, 0.38), width=max(1, ln // 2 + 1))
    if leather:
        for v in (0.33, 0.66):
            d.line((x + w / 2 * v, y - h * (1 - v), x + w / 2 * v + dx, y - h * (0.96 - 0.91 * v)), fill=dark(cloth, 0.38), width=max(1, ln // 2 + 1))
    d.polygon([(x - w / 2, y), (x, y - h), (x + w / 2, y)], fill=cloth, outline=INK, width=ln)
    d.polygon([(x - w * 0.02, y - h * 0.90), (x + w * 0.16, y), (x - w * 0.14, y)], fill=(52, 42, 38))
    d.polygon([(x - w * 0.02, y - h * 0.90), (x - w * 0.14, y), (x - w * 0.30, y), (x - w * 0.10, y - h * 0.45)], fill=light(cloth, 0.22), outline=INK, width=max(1, ln // 2 + 1))   # a flap tied back
    d.polygon([(x - w * 0.02, y - h * 0.90), (x + w * 0.16, y), (x + w * 0.25, y), (x + w * 0.08, y - h * 0.5)], fill=dark(cloth, 0.12), outline=INK, width=max(1, ln // 2 + 1))
    for k in range(5):                               # creases
        u = -0.42 + k * 0.05
        d.line((x + w * u * 0.35, y - h * 0.6, x + w * u, y - h * 0.03), fill=dark(cloth, 0.13), width=max(1, ln // 2))
    d.line((x, y - h * 0.97, x, y - h * 1.09), fill=dark(WOOD, 0.2), width=max(4, int(w * 0.02)))
    for a, b in (((x, y - h), (x - w * 0.78, y + h * 0.03)), ((x + dx, y - h * 0.96), (x + w * 1.12, y - h * 0.02))):
        d.line((a, b), fill=(112, 96, 74), width=max(1, ln // 2 + 1))
        d.line((b[0], b[1] - h * 0.05, b[0] + 4, b[1] + h * 0.03), fill=dark(WOOD, 0.2), width=max(4, ln * 2))
    if env['snow']:
        snow_cap(c, [(x + dx * u + w * 0.03, y - h * (1 - 0.04 * u) + h * 0.02) for u in np.linspace(0, 1, 9)], h * 0.05)


def wall_piece(c, x, y, w, h, st, tint, tower):
    d, ln = c.d, c.ln
    col = tint and mix(STONE, tint, 0.4) or tuple(st.get('stone', STONE))
    bands = st.get('bands')
    kw = dict(every=8, band=tuple(bands)) if bands else {}
    x0, x1, top = x - w / 2, x + w / 2, y - h
    sw = w * (0.24 if tower else 0.0)
    if tower:
        d.polygon([(x1, top), (x1 + sw, top + h * 0.02), (x1 + sw, y - h * 0.01), (x1, y)], fill=dark(col, 0.36), outline=INK, width=ln)
    rh = max(12, h / (22 if not tower else 26))
    courses(c, x0, top, x1, y, col, rh, rh * 2.2, 0.10, **kw)
    d.rectangle((x0, top, x1, y), outline=INK, width=ln)
    if st.get('beams'):                              # murus gallicus: the ends of the timber frame show in the face
        gap = max(34.0, h / 6)
        for row, yy in enumerate(np.arange(top + gap * 0.6, y - gap * 0.3, gap)):
            for xx in np.arange(x0 + gap * (0.5 + 0.5 * (row % 2)), x1 - gap * 0.3, gap * 1.15):
                r = gap * 0.16
                d.rectangle((xx - r, yy - r, xx + r, yy + r), fill=dark(WOOD, 0.1), outline=INK, width=max(1, ln // 2 + 1))
    m = max(16, min(w, c.w) / (17 if not tower else 6))
    mx, k = x0, 0
    while mx < x1 - 2:
        if k % 2 == 0:
            b = min(mx + m, x1)
            courses(c, mx, top - m * 0.85, b, top, light(col, 0.05), m * 0.28, m * 0.5)
            d.rectangle((mx, top - m * 0.85, b, top), outline=INK, width=ln)
            d.line((mx, top - m * 0.85, b, top - m * 0.85), fill=light(col, 0.4), width=ln * 2)
        mx += m
        k += 1
    d.line((x0, top + 3, x1, top + 3), fill=light(col, 0.35), width=ln * 2)
    c.soft(lambda q, p: q.rectangle([*p(x0, top + 8), *p(x1, top + h * 0.10)], fill=255), (x0, top + 8, x1, top + h * 0.1), (40, 34, 40), 0.35, h * 0.03)
    for u in ((0.5,) if tower else tuple(np.arange(0.09, 1, 0.16))):
        for v in ((0.3, 0.62) if tower else (0.42,)):
            sx, sy = x0 + w * u, top + h * v
            d.rectangle((sx - m * 0.09, sy - m * 0.45, sx + m * 0.09, sy + m * 0.45), fill=(38, 32, 30), outline=light(col, 0.25), width=max(1, ln // 2))
    c.shadow(x, y + 4, w * 1.06, max(14, h * 0.05), 0.35)
    for _ in range(int(w / 60)):                     # weeds and fallen stones at the foot
        px = c.rng.uniform(x0, x1)
        tuft(c, px, y + 8, m * 0.35, (110, 118, 76), 5)


def plank(c, x0, y0, x1, y1, col, point=0.0):
    """One upright timber, with a sharpened top when point > 0 and a little grain."""
    d, ln, rng = c.d, c.ln, c.rng
    tone = mix(col, (60, 40, 30), float(rng.uniform(0.0, 0.22)))
    mid = (x0 + x1) / 2
    pts = [(x0, y1), (x0, y0 + point), (mid, y0), (x1, y0 + point), (x1, y1)] if point else [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
    d.polygon(pts, fill=tone, outline=INK, width=max(1, ln // 2 + 1))
    d.line((x0 + (x1 - x0) * 0.28, y0 + point + ln * 2, x0 + (x1 - x0) * 0.28, y1 - ln * 2), fill=light(tone, 0.16), width=max(2, ln))
    gx = x0 + (x1 - x0) * float(rng.uniform(0.55, 0.8))
    gy = y0 + (y1 - y0) * float(rng.uniform(0.2, 0.6))
    d.line((gx, gy, gx, gy + (y1 - y0) * 0.22), fill=dark(tone, 0.3), width=max(1, ln // 2))


def palisade(c, x, y, w, h, tint, env):
    """A Roman siege line: an earth bank, a row of timbers on it and a breastwork with battlements."""
    d, ln, rng = c.d, c.ln, c.rng
    earth = mix(env['ground'], (110, 82, 56), 0.45)
    bank = h * 0.30
    x0, x1 = x - w / 2, x + w / 2
    pts = [(x0 - bank, y), *[(px, y - bank - rng.uniform(0, bank * 0.16)) for px in np.linspace(x0, x1, 24)], (x1 + bank, y)]
    c.shadow(x, y + 4, w * 1.05, max(14, h * 0.07), 0.35)
    d.polygon(pts, fill=earth, outline=INK, width=ln)
    for _ in range(int(w / 26)):
        px, py = rng.uniform(x0, x1), y - rng.uniform(bank * 0.1, bank * 0.8)
        d.line((px, py, px + rng.uniform(8, 22), py + rng.uniform(-3, 3)), fill=dark(earth, 0.28), width=max(2, ln))
    wood = mix(light(WOOD, 0.08), tint, 0.18) if tint else light(WOOD, 0.08)
    step = max(18.0, min(w, c.w) / 30)
    px, k = x0, 0
    while px < x1 - step * 0.4:
        top = y - h - (step * 0.9 if k % 2 == 0 else 0) + float(rng.uniform(-4, 4))
        plank(c, px, top, min(px + step, x1), y - bank * 0.8, wood, point=step * 0.45)
        px += step
        k += 1
    for v in (0.46, 0.80):                           # the lashed rails
        yy = y - h * v
        d.line((x0, yy, x1, yy), fill=INK, width=max(8, int(h * 0.055)))
        d.line((x0, yy, x1, yy), fill=dark(wood, 0.14), width=max(5, int(h * 0.036)))
    if env['snow']:
        snow_cap(c, [(px, y - bank) for px in np.linspace(x0, x1, 16)], h * 0.05)


def timber_tower(c, x, y, w, h, tint, env):
    """A wooden turret on four posts with cross braces and a plank parapet."""
    d, ln = c.d, c.ln
    wood = mix(light(WOOD, 0.05), tint, 0.18) if tint else light(WOOD, 0.05)
    c.shadow(x + w * 0.1, y + 4, w * 1.4, max(14, h * 0.05), 0.35)
    deck = y - h * 0.68
    post = max(10.0, w * 0.11)
    for u in (-0.44, 0.44):
        plank(c, x + w * u - post / 2, deck, x + w * u + post / 2, y, wood)
    for a, b in ((-0.44, 0.44), (0.44, -0.44)):
        for y0, y1 in ((deck + h * 0.03, y - h * 0.34), (y - h * 0.34, y - h * 0.02)):
            d.line((x + w * a, y0, x + w * b, y1), fill=INK, width=max(7, int(w * 0.07)))
            d.line((x + w * a, y0, x + w * b, y1), fill=dark(wood, 0.08), width=max(4, int(w * 0.045)))
    d.rectangle((x - w * 0.6, deck - h * 0.03, x + w * 0.6, deck + h * 0.03), fill=dark(wood, 0.2), outline=INK, width=ln)
    step = w * 1.12 / 7
    for k in range(7):
        px = x - w * 0.56 + k * step
        plank(c, px, deck - h * (0.22 if k % 2 == 0 else 0.16), px + step, deck - h * 0.03, wood, point=step * 0.3)
    for u in (-0.5, 0.5):
        d.line((x + w * u, deck - h * 0.15, x + w * u, y - h * 0.98), fill=INK, width=max(6, int(w * 0.05)))
    d.polygon([(x - w * 0.66, y - h * 0.94), (x, y - h * 1.14), (x + w * 0.66, y - h * 0.94)], fill=dark(wood, 0.28), outline=INK, width=ln)


def trench(c, x, y, w, h, env):
    """A ditch seen from the near side: a dark cut with a lit far wall and spoil along the edge."""
    d, ln, rng = c.d, c.ln, c.rng
    earth = mix(env['ground'], (104, 78, 54), 0.5)
    x0, x1 = x - w / 2, x + w / 2
    far = [(px, y - h + rng.uniform(-3, 3)) for px in np.linspace(x0, x1, 26)]
    near = [(px, y + rng.uniform(-3, 3)) for px in np.linspace(x1, x0, 26)]
    d.polygon(far + near, fill=dark(earth, 0.5), outline=INK, width=ln)
    d.polygon([*far, (x1, y - h * 0.55), (x0, y - h * 0.55)], fill=earth)
    d.line(far, fill=light(earth, 0.25), width=max(4, ln + 1))
    for _ in range(int(w / 30)):
        px = rng.uniform(x0, x1)
        r = rng.uniform(4, 11)
        d.ellipse((px - r, y - r * 0.6, px + r, y + r * 0.8), fill=mix(earth, (170, 150, 120), 0.4), outline=INK, width=max(1, ln // 2))


def stakes(c, x, y, w, h, env):
    """Sharpened stakes in staggered rows of shallow pits (the 'lilies')."""
    d, ln, rng = c.d, c.ln, c.rng
    wood = light(WOOD, 0.16)
    for row, (dy, s) in enumerate(((-0.55, 0.7), (-0.25, 0.85), (0.08, 1.0))):
        step = max(26.0, h * 0.62 * s)
        px = x - w / 2 + (row % 2) * step / 2
        while px <= x + w / 2:
            by = y + h * dy + rng.uniform(-3, 3)
            d.ellipse((px - step * 0.34, by - step * 0.09, px + step * 0.34, by + step * 0.11), fill=(74, 56, 40), outline=INK, width=max(1, ln // 2))
            plank(c, px - step * 0.09, by - h * 0.55 * s, px + step * 0.09, by, wood, point=h * 0.2 * s)
            px += step


def hill(c, x, y, w, h, ground, env):
    d, rng = c.d, c.rng
    if h < c.h * 0.075 and w > c.w * 0.6:            # a low far bank: a wooded shore
        pts = [(x - w / 2 + w * u, y - h * arch(u) ** 0.5 * (1 + 0.12 * math.sin(u * 23))) for u in np.linspace(0, 1, 60)]
        tone = mix(ground, env['sky'], 0.35)
        d.polygon([(x - w / 2, y + h * 0.25), *pts, (x + w / 2, y + h * 0.25)], fill=tone)
        for px, py in pts[2:-2]:
            hh = h * rng.uniform(0.45, 1.0)
            col = dark(mix((74, 84, 84) if env['snow'] else (90, 108, 74), env['sky'], 0.35), 0.12)
            if rng.random() < 0.8:
                (conifer(c, px, py + h * 0.1, hh, col, env['snow']) if rng.random() < 0.55 else bare_tree(c, px, py + h * 0.1, hh * 1.3, col, 3) if env['snow'] else leafy(c, px, py + h * 0.1, hh, col))
        return
    base = mix(ground, (170, 182, 200), 0.10)
    prof = [(x - w / 2 + w * u, y - h * arch(u) ** 0.8 * (1 + 0.05 * math.sin(u * 11 + x))) for u in np.linspace(0, 1, 50)]
    foot = [(x + w / 2 - w * u, y + h * 0.12 * arch(u)) for u in np.linspace(0, 1, 30)]
    c.soft(lambda q, p: q.polygon([p(*z) for z in prof + foot], fill=255), (x - w / 2, y - h, x + w / 2, y + h * 0.12), dark(base, 0.3), 0.5, h * 0.06)
    d.polygon([*prof, *foot], fill=base)
    d.line(prof, fill=INK, width=c.ln, joint='curve')
    for k in range(1, 7):                            # the slope falls away in soft folds
        v = k / 7
        pts = [(x + (px - x) * (1 - 0.1 * v) , y - (y - py) * (1 - v) + h * 0.05 * math.sin(i / 5 + k)) for i, (px, py) in enumerate(prof)][4:-4]
        d.line(pts, fill=dark(base, 0.10), width=max(3, int(h * 0.02)), joint='curve')
        d.line([(px, py + h * 0.02) for px, py in pts], fill=light(base, 0.12), width=max(2, int(h * 0.012)), joint='curve')
    c.soft(lambda q, p: q.polygon([p(px, py) for px, py in prof[25:]] + [p(x + w * 0.4, y), p(x + w * 0.1, y)], fill=255), (x, y - h, x + w / 2, y), dark(base, 0.4), 0.4, h * 0.08)
    for _ in range(int(w / 34)):
        u = rng.random()
        px, py = prof[int(u * 49)]
        yy = py + (y - py) * rng.random()
        if env['snow']:
            tuft(c, px, yy, h * 0.06, (150, 128, 90), 5)
        elif rng.random() < 0.2:
            leafy(c, px, yy, h * rng.uniform(0.12, 0.22), dark(base, 0.25))
        else:
            tuft(c, px, yy, h * 0.05, dark(base, rng.uniform(0.15, 0.3)), 5)


def sun_moon(c, x, y, r, moon, base):
    if moon:
        c.glow(x, y, r * 3.4, light(base, 0.55), 0.4)
        disc = Image.new('L', (int(r * 2.2), int(r * 2.2)), 0)
        q, o = ImageDraw.Draw(disc), r * 0.1
        q.ellipse((o, o, o + 2 * r, o + 2 * r), fill=255)
        q.ellipse((o + r * 0.62, o - r * 0.12, o + r * 2.5, o + r * 1.72), fill=0)      # a true crescent, no dark disc over the sky
        face = Image.new('RGB', disc.size, (244, 238, 216))
        f = ImageDraw.Draw(face)
        for a, b, s in ((0.3, 0.9, 0.16), (0.55, 1.5, 0.2), (0.42, 1.25, 0.09), (0.7, 1.78, 0.1)):
            f.ellipse((o + r * a - r * s, o + r * b - r * s, o + r * a + r * s, o + r * b + r * s), fill=(218, 210, 184))
        c.img.paste(face, (int(x - r - o), int(y - r - o)), disc.filter(ImageFilter.GaussianBlur(1)))
        return
    c.glow(x, y, r * 3.2, (255, 236, 170), 0.55)
    for k in range(16):
        a = k * math.tau / 16
        L = r * (1.62 if k % 2 else 1.42)
        c.d.polygon([(x + math.cos(a - 0.07) * r * 1.16, y + math.sin(a - 0.07) * r * 1.16), (x + math.cos(a) * L, y + math.sin(a) * L), (x + math.cos(a + 0.07) * r * 1.16, y + math.sin(a + 0.07) * r * 1.16)], fill=(250, 220, 136))
    c.d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 208, 98), outline=INK, width=c.ln)
    c.d.ellipse((x - r * 0.78, y - r * 0.82, x + r * 0.5, y + r * 0.46), fill=(254, 226, 142))


def fire(c, x, y, w, h, env):
    d, rng = c.d, c.rng
    c.glow(x, y - h * 0.3, w * 2.6, (255, 176, 84), 0.55)
    c.soft(lambda q, p: q.ellipse([*p(x - w * 1.8, y - h * 0.12), *p(x + w * 1.8, y + h * 0.42)], fill=255), (x - w * 1.8, y - h * 0.12, x + w * 1.8, y + h * 0.42), (255, 190, 104), 0.5, h * 0.12)
    for k in range(9):                               # a ring of stones
        a = k / 9 * math.tau
        px, py, r = x + math.cos(a) * w * 0.62, y + h * 0.06 + math.sin(a) * h * 0.10, w * 0.085
        d.ellipse((px - r * 1.3, py - r, px + r * 1.3, py + r), fill=(120, 114, 112), outline=INK, width=max(1, c.ln // 2))
    for a in (-0.42, 0.42, 0.1):
        d.line((x - w * a * 1.1, y + h * 0.08, x + w * a, y - h * 0.24), fill=INK, width=max(9, int(h * 0.12)))
        d.line((x - w * a * 1.1, y + h * 0.08, x + w * a, y - h * 0.24), fill=dark(WOOD, 0.12), width=max(6, int(h * 0.085)))
    for col, s in (((214, 92, 44), 1.0), ((240, 146, 58), 0.76), ((252, 210, 104), 0.5), ((255, 244, 200), 0.24)):
        for ox, hs in ((-0.24, 0.62), (0.0, 1.0), (0.22, 0.72)):
            ww, hh = w * 0.27 * s, h * hs * s
            cx = x + w * ox * (0.6 + 0.4 * s)
            pts = [(cx - ww, y), (cx - ww * 0.9, y - hh * 0.36), (cx - ww * 0.2, y - hh * 0.62), (cx + ww * 0.12, y - hh), (cx + ww * 0.42, y - hh * 0.58), (cx + ww * 0.95, y - hh * 0.32), (cx + ww, y)]
            d.polygon(pts, fill=col)
    for _ in range(14):
        px, py, r = x + rng.uniform(-0.7, 0.7) * w, y - h * rng.uniform(0.8, 2.0), rng.uniform(2, 5)
        d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 206, 110))
    smoke(c, x, y - h * 1.1, h * 1.8, env['sky'])


def logs(c, x, y, w, h, env):
    d, ln = c.d, c.ln
    r = h * 0.5
    n = max(2, int(w / (r * 1.9)))
    c.shadow(x, y, w * 1.25, h * 0.4, 0.34)
    for row in range(2 if n > 2 else 1):
        for k in range(n - row):
            lx = x - (n - row - 1) * r * 0.95 + k * r * 1.9
            ly = y - r - row * r * 1.6
            d.polygon([(lx, ly - r), (lx + r * 1.7, ly - r * 1.12), (lx + r * 1.7, ly + r * 0.72), (lx, ly + r)], fill=dark(WOOD, 0.2), outline=INK, width=ln)
            for v in (-0.5, 0.0, 0.5):
                d.line((lx + r * 0.6, ly + r * v, lx + r * 1.65, ly + r * (v - 0.12)), fill=dark(WOOD, 0.42), width=max(1, ln // 2 + 1))
            d.ellipse((lx - r, ly - r, lx + r, ly + r), fill=light(WOOD, 0.34), outline=INK, width=ln)
            for q in (0.7, 0.42, 0.16):
                d.ellipse((lx - r * q, ly - r * q, lx + r * q, ly + r * q), outline=dark(WOOD, 0.05), width=max(1, ln // 2 + 1))
            if env['snow'] and row == (1 if n > 2 else 0):
                d.chord((lx - r, ly - r * 1.25, lx + r * 1.2, ly + r * 0.1), 190, 350, fill=SNOW)


def cannon(c, x, y, w, h, tint, env):
    d, ln = c.d, c.ln
    c.shadow(x, y, w * 1.2, h * 0.22, 0.36)
    iron = mix((74, 76, 84), tint, 0.25) if tint else (74, 76, 84)
    r = h * 0.40
    wx = x - w * 0.08
    d.line((wx, y - r, x - w * 0.62, y - h * 0.04), fill=INK, width=max(12, int(h * 0.17)))
    d.line((wx, y - r, x - w * 0.62, y - h * 0.04), fill=WOOD, width=max(8, int(h * 0.12)))
    a, b = (x - w * 0.34, y - h * 0.66), (x + w * 0.54, y - h * 0.94)
    n = (b[1] - a[1], a[0] - b[0])
    L = math.hypot(*n)
    n = (n[0] / L, n[1] / L)
    ta, tb = h * 0.17, h * 0.11
    d.polygon([(a[0] + n[0] * ta, a[1] + n[1] * ta), (b[0] + n[0] * tb, b[1] + n[1] * tb), (b[0] - n[0] * tb, b[1] - n[1] * tb), (a[0] - n[0] * ta, a[1] - n[1] * ta)], fill=iron, outline=INK, width=ln)
    d.line((a[0] + n[0] * ta * 0.5, a[1] + n[1] * ta * 0.5, b[0] + n[0] * tb * 0.5, b[1] + n[1] * tb * 0.5), fill=light(iron, 0.4), width=max(3, int(h * 0.04)))
    for u in (0.0, 0.28, 0.6, 0.97):
        px, py, t = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, ta + (tb - ta) * u + h * 0.03
        d.line((px + n[0] * t, py + n[1] * t, px - n[0] * t, py - n[1] * t), fill=dark(iron, 0.3), width=max(5, int(h * 0.055)))
    d.ellipse((a[0] - h * 0.13, a[1] - h * 0.07, a[0] - h * 0.01, a[1] + h * 0.09), fill=iron, outline=INK, width=ln)
    d.ellipse((wx - r, y - 2 * r, wx + r, y), outline=INK, width=max(10, int(r * 0.26)))
    d.ellipse((wx - r + ln, y - 2 * r + ln, wx + r - ln, y - ln), outline=light(WOOD, 0.1), width=max(6, int(r * 0.17)))
    for k in range(6):
        q = k * math.pi / 6
        d.line((wx - math.cos(q) * r * 0.86, y - r - math.sin(q) * r * 0.86, wx + math.cos(q) * r * 0.86, y - r + math.sin(q) * r * 0.86), fill=dark(WOOD, 0.05), width=max(4, int(r * 0.09)))
    d.ellipse((wx - r * 0.2, y - r * 1.2, wx + r * 0.2, y - r * 0.8), fill=iron, outline=INK, width=ln)


def fence(c, x, y, w, h, n, env):
    d, ln, rng = c.d, c.ln, c.rng
    for f in (0.36, 0.72):
        pts = [(x - w / 2 + w * u, y - h * f + rng.uniform(-0.02, 0.02) * h) for u in np.linspace(0, 1, 7)]
        d.line(pts, fill=INK, width=max(9, int(h * 0.13)))
        d.line(pts, fill=(158, 122, 86), width=max(6, int(h * 0.09)))
        d.line([(px, py - h * 0.025) for px, py in pts], fill=(190, 154, 114), width=max(2, int(h * 0.02)))
    for k in range(n):
        px, pw = x - w / 2 + k * w / max(1, n - 1), max(9, h * 0.075)
        t = rng.uniform(-0.03, 0.03) * h
        d.polygon([(px - pw, y), (px - pw + t, y - h * 0.94), (px + t, y - h * 1.03), (px + pw + t, y - h * 0.94), (px + pw, y)], fill=(144, 108, 74), outline=INK, width=ln)
        d.line((px + pw * 0.2, y - h * 0.05, px + pw * 0.2 + t, y - h * 0.85), fill=(112, 82, 56), width=max(1, ln))
        if env['snow']:
            d.ellipse((px - pw * 1.1 + t, y - h * 1.10, px + pw * 1.1 + t, y - h * 0.95), fill=SNOW)
        tuft(c, px + pw, y + 4, h * 0.2, (120, 124, 76) if not env['snow'] else (150, 126, 88), 5)


def interior_window(c, x, y, w, h, st, env, hy):
    """A window with the day outside and its light on the wall and the floor."""
    d, ln = c.d, c.ln
    fy, fh = hy + (c.h - hy) * 0.22, (c.h - hy) * 0.42  # the panes of light it lays on the floor
    for i in range(2):
        for j in range(2):
            u0, u1, v0, v1 = i * 0.5 + 0.03, i * 0.5 + 0.47, j * 0.5 + 0.03, j * 0.5 + 0.47

            def on(u, v):
                return (x + w * (u - 0.35) * (1.1 + 0.5 * v) + w * 0.25 * v, fy + fh * v)
            quad = [on(u0, v0), on(u1, v0), on(u1, v1), on(u0, v1)]
            c.soft(lambda q, p: q.polygon([p(*z) for z in quad], fill=255), (min(z[0] for z in quad), quad[0][1], max(z[0] for z in quad), quad[2][1]), (255, 232, 180), 0.30, 7)
    day = tuple(st.get('daylight', [186, 212, 222]))
    d.rectangle((x - w * 0.60, y - h * 0.60, x + w * 0.60, y + h * 0.58), fill=light(WOOD, 0.02), outline=INK, width=ln)
    d.rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=day)
    cx0 = int(x - w / 2)
    d.ellipse((cx0 + w * 0.1, y - h * 0.34, cx0 + w * 0.55, y - h * 0.18), fill=light(day, 0.6))
    d.ellipse((cx0 + w * 0.3, y - h * 0.40, cx0 + w * 0.8, y - h * 0.20), fill=light(day, 0.6))
    d.polygon([(cx0, y + h * 0.5), (cx0, y + h * 0.22), (x - w * 0.2, y + h * 0.12), (x + w * 0.1, y + h * 0.25), (x + w / 2, y + h * 0.14), (x + w / 2, y + h * 0.5)], fill=mix(day, (110, 138, 110), 0.55))
    if st.get('house') == 'timber':                  # leaded diamonds
        step = w / 5
        for k in range(-8, 14):
            for s in (-1, 1):
                a = (x - w / 2 + k * step, y - h / 2)
                L = h
                pts = [(a[0] + s * v * L * 0.62, a[1] + v * L) for v in np.linspace(0, 1, 40)]
                seg = [q for q in pts if x - w / 2 < q[0] < x + w / 2]
                if len(seg) > 1:
                    d.line(seg, fill=(84, 82, 84), width=max(2, ln))
    for k in range(0, 3):
        xx = x - w / 2 + w * k / 2
        d.line((xx, y - h / 2, xx, y + h / 2), fill=dark(WOOD, 0.1), width=max(8, int(w * 0.045)))
    for k in range(0, 3):
        yy = y - h / 2 + h * k / 2
        d.line((x - w / 2, yy, x + w / 2, yy), fill=dark(WOOD, 0.1), width=max(8, int(w * 0.045)))
    d.rectangle((x - w * 0.68, y + h * 0.55, x + w * 0.68, y + h * 0.63), fill=light(WOOD, 0.2), outline=INK, width=ln)


def shelf(c, x, y, w, h, env):
    d, ln, rng = c.d, c.ln, c.rng
    c.soft(lambda q, p: q.rectangle([*p(x - w * 0.4, y - h * 0.96), *p(x + w * 0.62, y)], fill=255), (x - w * 0.4, y - h, x + w * 0.62, y), (40, 28, 22), 0.4, w * 0.06)
    d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=dark(WOOD, 0.12), outline=INK, width=ln)
    d.rectangle((x - w * 0.44, y - h * 0.96, x + w * 0.44, y - h * 0.04), fill=dark(WOOD, 0.5))
    d.rectangle((x - w * 0.55, y - h * 1.03, x + w * 0.55, y - h * 0.98), fill=light(WOOD, 0.1), outline=INK, width=ln)
    tones = [(150, 74, 60), (86, 104, 92), (176, 140, 84), (98, 86, 110), (196, 178, 140), (120, 92, 66)]
    n = 4
    for r in range(n):
        yy = y - h * 0.04 - h * 0.92 * r / n
        ch = h * 0.92 / n
        bx = x - w * 0.42
        while bx < x + w * 0.38:
            if rng.random() < 0.18:                  # a jar or a scroll
                jr = min(ch * 0.26, w * 0.07)
                d.ellipse((bx, yy - jr * 2.2, bx + jr * 2, yy), fill=(172, 150, 118), outline=INK, width=max(1, ln // 2 + 1))
                d.rectangle((bx + jr * 0.5, yy - jr * 2.7, bx + jr * 1.5, yy - jr * 2.0), fill=(140, 116, 88), outline=INK, width=max(1, ln // 2))
                bx += jr * 2.3
                continue
            bw, bh = rng.uniform(0.045, 0.085) * w, ch * rng.uniform(0.55, 0.82)
            tone = tones[rng.integers(6)]
            if bx + bw > x + w * 0.43:
                break
            d.rectangle((bx, yy - bh, bx + bw, yy), fill=tone, outline=INK, width=max(1, ln // 2))
            for v in (0.2, 0.8):
                d.line((bx + 2, yy - bh * v, bx + bw - 2, yy - bh * v), fill=light(tone, 0.4), width=max(1, ln // 2 + 1))
            bx += bw + 2
        d.rectangle((x - w * 0.46, yy, x + w * 0.46, yy + h * 0.022), fill=light(WOOD, 0.12), outline=INK, width=max(1, ln // 2))


def desk(c, x, y, w, h, st, env):
    d, ln, rng = c.d, c.ln, c.rng
    c.shadow(x, y, w * 1.05, h * 0.16, 0.42)
    top = y - h
    for s in (-1, 1):
        lx = x + s * w * 0.42
        d.polygon([(lx - w * 0.032, top + h * 0.1), (lx + w * 0.032, top + h * 0.1), (lx + w * 0.022, y), (lx - w * 0.022, y)], fill=dark(WOOD, 0.1), outline=INK, width=ln)
        d.line((lx - w * 0.012, top + h * 0.14, lx - w * 0.012, y - 6), fill=light(WOOD, 0.14), width=max(2, ln))
    d.rectangle((x - w * 0.42, top + h * 0.14, x + w * 0.42, top + h * 0.3), fill=dark(WOOD, 0.2), outline=INK, width=ln)
    d.line((x - w * 0.42, y - h * 0.2, x + w * 0.42, y - h * 0.2), fill=INK, width=max(8, int(h * 0.07)))
    d.line((x - w * 0.42, y - h * 0.2, x + w * 0.42, y - h * 0.2), fill=WOOD, width=max(5, int(h * 0.045)))
    d.polygon([(x - w / 2, top + h * 0.14), (x - w * 0.46, top), (x + w * 0.46, top), (x + w / 2, top + h * 0.14)], fill=light(WOOD, 0.12), outline=INK, width=ln)
    for k in range(1, 4):
        d.line((x - w * 0.48, top + h * 0.14 * k / 4, x + w * 0.48, top + h * 0.14 * k / 4), fill=dark(WOOD, 0.05), width=max(1, ln // 2 + 1))
    s = min(w * 0.14, h * 0.5)
    px, py = x - w * 0.26, top + h * 0.07
    d.polygon([(px - s, py), (px - s * 0.8, py - s * 0.2), (px + s * 0.9, py - s * 0.2), (px + s, py)], fill=(242, 232, 206), outline=INK, width=max(1, ln // 2 + 1))
    d.line((px + s * 0.4, py - s * 0.1, px + s * 0.95, py - s * 1.15), fill=(236, 232, 224), width=max(4, int(s * 0.12)))        # a quill
    d.rectangle((px + s * 1.15, py - s * 0.35, px + s * 1.5, py), fill=(60, 58, 70), outline=INK, width=max(1, ln // 2 + 1))
    cx = x + w * 0.3                                 # a candle
    c.glow(cx, top - s * 0.75, s * 0.9, (255, 210, 120), 0.55)
    d.rectangle((cx - s * 0.12, top - s * 0.55, cx + s * 0.12, top + h * 0.05), fill=(240, 230, 200), outline=INK, width=max(1, ln // 2 + 1))
    d.ellipse((cx - s * 0.34, top + h * 0.02, cx + s * 0.34, top + h * 0.10), fill=(186, 150, 84), outline=INK, width=max(1, ln // 2 + 1))
    d.polygon([(cx - s * 0.09, top - s * 0.58), (cx, top - s * 0.95), (cx + s * 0.09, top - s * 0.58)], fill=(255, 196, 84))


def bush(c, x, y, w, h, ground, env):
    col = (120, 136, 88) if not env['snow'] else (130, 128, 108)
    c.shadow(x, y, w * 1.1, h * 0.3, 0.32)
    for tone, dy, n, r in ((dark(col, 0.24), 0.0, 7, 0.36), (col, 0.16, 6, 0.30), (light(col, 0.18), 0.30, 5, 0.17)):
        for k in range(n):
            px = x + (k / max(1, n - 1) - 0.5) * w * (0.78 - dy)
            rr = h * r * c.rng.uniform(0.8, 1.25)
            py = y - h * (0.34 + dy) + c.rng.uniform(-0.06, 0.06) * h
            c.d.ellipse((px - rr * 1.1, py - rr, px + rr * 1.1, py + rr), fill=tone)
    for _ in range(26):
        px, py = x + c.rng.uniform(-0.45, 0.45) * w, y - c.rng.uniform(0.15, 0.85) * h
        c.d.arc((px - 9, py - 7, px + 9, py + 7), 190, 340, fill=dark(col, 0.34), width=max(2, c.ln))
    if env['snow']:
        for k in range(4):
            px = x + (k / 3 - 0.5) * w * 0.6
            c.d.chord((px - h * 0.24, y - h * 0.98, px + h * 0.24, y - h * 0.62), 185, 355, fill=SNOW)


def wheat(c, x, y, w, h):
    rng, d = c.rng, c.d
    d.rectangle((x - w / 2, y - h * 0.55, x + w / 2, y), fill=(196, 158, 82))
    for layer, tone in enumerate(((172, 134, 64), (210, 172, 92), (232, 200, 120))):
        for _ in range(int(w / 13)):
            px = rng.uniform(x - w / 2, x + w / 2)
            L = h * rng.uniform(0.72, 1.0) * (1 - 0.12 * layer)
            lean = rng.uniform(-0.05, 0.12) * L
            d.line((px, y, px + lean, y - L), fill=tone, width=max(2, c.ln))
            for k in range(4):
                yy = y - L + k * h * 0.05
                d.ellipse((px + lean - 6, yy - 7, px + lean + 6, yy + 7), fill=light(tone, 0.12))


def barrel(c, x, y, h, env):
    d, ln = c.d, c.ln
    w = h * 0.68
    col = mix(WOOD, env['ground'], 0.12)
    c.shadow(x + w * 0.12, y, w * 1.4, h * 0.16, 0.36)
    side = [(x - w * (0.42 + 0.08 * arch(v)), y - h * v) for v in np.linspace(0, 1, 12)]
    d.polygon(side + [(2 * x - px, py) for px, py in side[::-1]], fill=col, outline=INK, width=ln)
    for u in (-0.3, -0.12, 0.08, 0.28):
        d.line([(x + w * u * (1 + 0.18 * arch(v)), y - h * v) for v in np.linspace(0, 1, 9)], fill=dark(col, 0.3), width=max(1, ln // 2 + 1))
    d.polygon([(x + w * 0.24, y), (x + w * 0.27, y - h * 0.5), (x + w * 0.24, y - h), (x + w * 0.40, y - h), (x + w * 0.48, y - h * 0.5), (x + w * 0.40, y)], fill=dark(col, 0.26))
    for v in (0.14, 0.32, 0.70, 0.88):
        ww = w * (0.42 + 0.08 * arch(v))
        d.line((x - ww, y - h * v, x + ww, y - h * v), fill=(74, 70, 72), width=max(3, int(h * 0.05)))
    d.ellipse((x - w * 0.42, y - h * 1.07, x + w * 0.42, y - h * 0.93), fill=light(col, 0.18) if not env['snow'] else SNOW, outline=INK, width=ln)


def crate(c, x, y, h, env):
    d, ln = c.d, c.ln
    w = h * 1.25
    col = mix(light(WOOD, 0.12), env['ground'], 0.12)
    c.shadow(x, y, w * 1.25, h * 0.16, 0.36)
    d.polygon([(x - w / 2, y - h), (x - w * 0.36, y - h * 1.18), (x + w * 0.64, y - h * 1.18), (x + w / 2, y - h)], fill=light(col, 0.2) if not env['snow'] else SNOW, outline=INK, width=ln)
    d.polygon([(x + w / 2, y - h), (x + w * 0.64, y - h * 1.18), (x + w * 0.64, y - h * 0.14), (x + w / 2, y)], fill=dark(col, 0.3), outline=INK, width=ln)
    d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=col, outline=INK, width=ln)
    for v in (0.25, 0.5, 0.75):
        d.line((x - w / 2, y - h * v, x + w / 2, y - h * v), fill=dark(col, 0.32), width=max(2, ln))
    for u in (-0.42, 0.42):
        d.line((x + w * u, y - h, x + w * u, y), fill=dark(col, 0.12), width=max(6, int(w * 0.09)))
        for v in (0.12, 0.88):
            d.ellipse((x + w * u - 4, y - h * v - 4, x + w * u + 4, y - h * v + 4), fill=(60, 54, 50))


def woodpile(c, x, y, w, h, env):
    logs(c, x, y, w, h, env)


def street_things(c, spots, env):
    """Barrels, crates and stacked wood by the doors: a lived-in street, nothing dated."""
    for i, (x, y, w, h) in enumerate(spots):
        k = (i + int(c.rng.integers(3))) % 3
        s = -1 if x > c.w / 2 else 1
        px = x + s * w * 0.66
        if k == 0:
            barrel(c, px, y + h * 0.05, h * 0.17, env)
            barrel(c, px + s * w * 0.13, y + h * 0.075, h * 0.15, env)
        elif k == 1:
            crate(c, px, y + h * 0.06, h * 0.13, env)
        else:
            woodpile(c, px, y + h * 0.06, w * 0.28, h * 0.11, env)


def foreground(c, hy, gkind, env, x0=0, x1=None):
    """Something close to the lens in the bottom corners: it frames the shot and gives depth.
    Below the captions and out of the middle, where the puppets stand."""
    rng = c.rng
    x1 = c.w if x1 is None else x1
    if gkind == 'cobble':                            # a paved street: a barrel and crates at one side instead of grass
        barrel(c, x0 + (x1 - x0) * 0.07, c.h * 0.992, c.h * 0.075, env)
        crate(c, x1 - (x1 - x0) * 0.06, c.h * 0.995, c.h * 0.06, env)
        return
    if gkind == 'water':
        return
    for s in (-1, 1):
        ex = x0 if s < 0 else x1
        if gkind == 'snow':
            pts = [(ex - s * (x1 - x0) * u, c.h - c.h * 0.055 * (1 - (u / 0.42)) ** 1.6 - c.h * 0.006 * math.sin(u * 40)) for u in np.linspace(0, 0.42, 20)]
            c.d.polygon([(ex, c.h), *pts, (ex - s * (x1 - x0) * 0.42, c.h)], fill=mix(SNOW, (150, 172, 208), 0.24))
            c.d.line(pts, fill=SNOW, width=12, joint='curve')
        for k in range(6):
            x = ex - s * rng.uniform(0.0, 0.24) * (x1 - x0)
            if x0 < x < x1:
                col = (116, 92, 62) if gkind in ('snow', 'dirt') else (70, 92, 52)
                tuft(c, x, c.h + 6, c.h * rng.uniform(0.04, 0.085), dark(col, 0.12) if k % 2 else mix(col, env['ground'], 0.25), 11)


# ------------------------------------------------------------------ the stage
def paint(size, panel, st, seed, project, old_setpiece, side_colour):
    """The whole detailed scene as an RGB picture of the panel's size, before the paper texture."""
    PW, PH = size
    rng = np.random.default_rng(seed * 7919 + 17)
    c = Canvas(PW * SS, PH * SS, rng)
    indoor = bool(panel.get('indoor'))
    split = panel.get('split')
    horizon = float(panel['horizon'])
    hy = horizon * c.h
    props = panel.get('props', [])
    halves = [(0, c.w, panel['sky'], panel['ground'])] if not split else [
        (0, c.w // 2, (split.get('left') or {}).get('sky', panel['sky']), (split.get('left') or {}).get('ground', panel['ground'])),
        (c.w // 2, c.w, (split.get('right') or {}).get('sky', panel['sky']), (split.get('right') or {}).get('ground', panel['ground']))]
    envs = []
    houses = sum(p['kind'] in ('house', 'hill-town') for p in props)
    for x0, x1, sk, gr in halves:
        sk, gr = tuple(sk), tuple(gr)
        night = not indoor and lum(sk) < 122
        gkind = ground_kind(gr, indoor, st)
        if gkind == 'dirt' and houses >= 2 and st.get('street') == 'cobble':
            gkind = 'cobble'
        storm = st.get('weather') in ('storm', 'snow', 'rain') and not night or (not indoor and not night and lum(sk) < 150 and max(sk) - min(sk) < 40)
        sea = next((tuple(p.get('colour') or (128, 176, 196)) for p in props if p['kind'] in ('sea', 'water')), (120, 160, 180))
        env = dict(snow=gkind == 'snow' or st.get('season') == 'winter', night=night, lit=night or storm or gkind == 'snow', sky=sk, water=sea,
                   smoke=True, ground=gr, kind=gkind, x0=x0, x1=x1)
        envs.append(env)
        if indoor:
            indoor_wall(c, hy, sk, st, x0, x1)
        else:
            sky(c, hy, sk, night, storm, x0, x1)
            distance(c, hy, sk, gr, gkind, night, x0, x1)
        grade_ground(c, hy, gr, night, x0, x1)
        {'snow': snow_ground, 'grass': grass_ground, 'dirt': dirt_ground, 'cobble': cobble_ground, 'floor': floor_ground, 'water': water_ground}[gkind](c, hy, gr, night, x0, x1)
    seas = [(float(p.get('at', [0.5, horizon])[1]) * c.h - float(p.get('h', 0.12)) * c.h * (1 if p['kind'] == 'sea' else 0.5), float(p.get('at', [0.5, horizon])[1]) * c.h + (0 if p['kind'] == 'sea' else float(p.get('h', 0.12)) * c.h * 0.5)) for p in props if p['kind'] in ('sea', 'water')]
    spots = []
    for p in props:
        if p['kind'] == 'house':
            px, py = project(p.get('at', [0.5, horizon]))
            for a, b in seas:
                if a < py * SS < b:
                    py = (a + 6 if py * SS - a < (b - a) * 0.6 else b + 10) / SS
            spots.append((px * SS, py * SS, float(p.get('w', 0.2)) * c.w, float(p.get('h', 0.12)) * c.h))
    if len(spots) >= 2 and not split and st.get('house') != 'terrace':
        far_town(c, hy, spots, st, envs[0])
    unknown = []
    # things on the water stand in it, so the water is laid first whatever the order in the brief
    first = [p for p in props if p['kind'] in ('sun', 'moon')] + [p for p in props if p['kind'] in ('hill',)] + [p for p in props if p['kind'] in ('sea', 'water')]
    for p in first + [q for q in props if q not in first]:
        kind = p['kind']
        x, y = (v * SS for v in project(p.get('at', [0.5, horizon])))
        w, h = float(p.get('w', 0.2)) * c.w, float(p.get('h', 0.12)) * c.h
        tint = tuple(p['colour']) if p.get('colour') else side_colour(p['side']) if p.get('side') else None
        env = envs[-1] if split and x > c.w / 2 else envs[0]
        ps = {**st, **(STYLES.get(p.get('style'), {}))}
        if p.get('boat'):
            ps['boat'] = p['boat']
        if kind in LAND:                             # a house whose foot is in the river goes to the nearer bank
            for a, b in seas:
                if a < y < b:
                    y = a + 6 if y - a < (b - a) * 0.6 else b + 10
        if kind == 'house':
            house(c, x, y, w, h, ps, tint, env)
        elif kind == 'tea':
            tea_table(c, x, y, w, h, env)
        elif kind == 'vat':
            vat(c, x, y, w, h, env, bool(p.get('slipped')), bool(p.get('burst')))
        elif kind == 'flood':
            flood(c, x, y, w, h, env)
        elif kind == 'hill-town':
            for k in range(6):
                hh = y - h * 0.5 * (1 - abs(k - 3) / 3)
                house(c, x - w / 2 + (k + 0.5) * w / 6, hh, w / 6 * 0.8, h * 0.42, ps, tint, {**env, 'smoke': k % 2 == 0})
        elif kind == 'sea':
            water(c, x, y, w, h, tint or (128, 176, 196), env['night'], env['snow'])
        elif kind == 'water':
            pond(c, x, y, w, h, tint or (150, 190, 200), env)
        elif kind == 'ice':
            ice(c, x, y, w, h)
        elif kind in ('boat', 'ship'):
            afloat = any(a <= y <= b - h * 0.05 for a, b in seas)
            if not afloat:                           # drawn up on the bank
                c.shadow(x, y, w, h * 0.2, 0.4)
            boat(c, x, y, w, h, ps, tint, {**env, 'afloat': afloat}, kind == 'ship')
        elif kind == 'tent':
            tent(c, x, y, w, h, ps, tint, env)
        elif kind == 'tower' and ps.get('tower') == 'timber':
            timber_tower(c, x, y, w, h, tint, env)
        elif kind in ('wall', 'tower'):
            wall_piece(c, x, y, w, h, ps, tint, kind == 'tower')
        elif kind == 'palisade':
            palisade(c, x, y, w, h, tint, env)
        elif kind == 'trench':
            trench(c, x, y, w, h, env)
        elif kind == 'stakes':
            stakes(c, x, y, w, h, env)
        elif kind == 'hill':
            hill(c, x, y, w, h, env['ground'], env)
        elif kind in ('sun', 'moon'):
            sun_moon(c, x, y - min(w, h) / 2, min(w, h) / 2, kind == 'moon', env['sky'])
        elif kind == 'fire':
            fire(c, x, y, w, h, env)
        elif kind == 'logs':
            logs(c, x, y, w, h, env)
        elif kind == 'cannon':
            cannon(c, x, y, w, h, tint, env)
        elif kind == 'fence':
            fence(c, x, y, w, h, max(2, int(p.get('posts', 6))), env)
        elif kind == 'window':
            interior_window(c, x, y, w, h, ps, env, hy)
        elif kind == 'shelf':
            if indoor and y < hy:                    # a brief puts it on the wall: stand it on the floor, same top
                h, y = h + (hy + 14 - y), hy + 14
            shelf(c, x, y, w, h, env)
        elif kind == 'desk':
            desk(c, x, y, w, h, ps, env)
        elif kind == 'bush':
            bush(c, x, y, w, h, env['ground'], env)
        elif kind == 'wheat':
            wheat(c, x, y, w, h)
        elif kind == 'screen':
            c.d.rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=(236, 232, 218), outline=INK, width=c.ln * 3)
        elif not old_setpiece(c.d, kind, x, y, w, h, c.ln, rng, tint):
            unknown.append(kind)
    if len(spots) >= 2 and not split:
        street_things(c, spots, envs[0])
    if not indoor:
        for env in envs:
            foreground(c, hy, env['kind'], env, env['x0'], env['x1'])
    return c.img.resize((PW, PH), Image.LANCZOS), unknown


def pond(c, x, y, w, h, col, env):
    m = Image.new('L', c.img.size, 0)
    ImageDraw.Draw(m).ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=255)
    keep = c.img.copy()
    water(c, x, y + h / 2, w, h, col, env['night'], env['snow'])
    c.img.paste(keep, (0, 0), ImageChops.invert(m))
    c.d.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), outline=INK, width=c.ln)
