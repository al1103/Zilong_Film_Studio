#!/usr/bin/env python3
"""render.py — frames for a film in the Lemo-Opuscar "comic-history" style
(shotcraft/lemo-opuscar/styles/comic-history/STYLE.md), 30 fps: 1080x1920 for
Shorts, or 1920x1080 for long-form films with COMIC_FORMAT=long (make-comic.sh
sets it from the brief's "format"; docs/longform.md).

The film is one comic page on a table. Each panel is a printed map (an atlas
map cut from Natural Earth, or a local "field" map drawn from the brief's roads,
ridges, woods and villages). Land changes hands only through paper actions:
patches slapped down, arrows, routes, a cut along the dotted line, tears,
stamps and pins. Paper moves on twos (12 poses a second); camera and shadows
move every frame; transitions are page moves only (push, slide, drop, whip,
pull back).

Puppets: with --puppets DIR (DIR/<side>/index.json from extract.py, cut from
part sheets an image generator made: sheets.py) "puppet" events put rigged paper
puppets on the map. Without a rig for a side its puppet events are skipped. make-comic.sh fills the
gap with flat 2D characters drawn in code (flatcast.py, comic.characters "flat",
the owner's choice for the history lane), written as the same kind of rig.
A film with more characters than sides lists them in comic.cast ({"meredith":
{"side": "A", ...}}); a puppet event with "who": "meredith" uses DIR/meredith/.

Scenes: a panel with "kind": "scene" is a flat stage instead of a map (a
classroom, an office, a dam): the user's own backdrop picture ("image", looked
up beside the brief or in $BACKDROPS), or flat colour with a ground strip and a
few simple props. Points on a scene panel are [x, y] fractions of the panel
(0..1 from the top left); "...Km" sizes there are percent of the panel height.
History sets (owner, Dec 18: maps and arrows alone don't hold viewers): scene props
also take histprops.py set pieces (wall, tower, ship, boat, tent, house, hill-town,
ice, sea, chain, logs, cannon, sun, moon, fire), a scene panel with "split" shows then
and now side by side, "prop" events drop a close-up object (letter, coin, cannonball,
calendar, clock, hourglass, crate, key) and "counter" events tick a big number up.

Usage:
  python3 tools/comic-history/render.py BRIEF.json CHUNKS.json REGION.json OUT_DIR [--puppets DIR] [--only 0,30] [--every N] [--missing] [--layout]
--layout writes timeline.json with the phone layout report (safe zones, overlaps,
smallest text) and stops before drawing frames.
BRIEF is the narrated brief (beats carry durationSeconds and narrationSeconds,
see tools/narrate-brief.mjs) with a "comic" section; docs/comic-history.md
describes it. OUT_DIR gets frames/frame-00001.png ... and timeline.json, which
tools/comic-history/audio.py reads.
Needs numpy, scipy and Pillow.
"""
import itertools
import json
import math
import re
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from puppet import Puppet, has_rig, pose_at  # noqa: E402
import flatcast  # noqa: E402
import histprops  # noqa: E402
import motion  # noqa: E402
import scenery  # noqa: E402
import shots  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, '..', '..', 'shotcraft', 'retention-rules.json')
FPS = 30
FORMATS = {'short': (1080, 1920), 'long': (1920, 1080)}   # Shorts; long-form (docs/longform.md)
FORMAT = os.environ.get('COMIC_FORMAT', 'short')
W, H = FORMATS.get(FORMAT, FORMATS['short'])
S = 1.15                                   # world px per screen px at 1:1: room for a slow push
PW, PH = round(W * S), round(H * S)        # one panel
NARRATION_LEAD = 0.25                      # src/briefVideoUtils.js

# palette (STYLE.md §3)
PAPER = (241, 232, 210)
INK = (43, 34, 25)
TABLE = (123, 106, 87)
SEA = (166, 204, 211)
SIDES = {'A': (110, 147, 214), 'B': (93, 102, 114), 'C': (126, 143, 106), 'D': (168, 112, 88)}
RED = (200, 70, 58)                        # scissors handles only
BRASS = (217, 177, 88)
CARD = (245, 233, 196)
FIELD = (226, 216, 182)
BLOTS = {'mud': (139, 112, 78), 'beer': (188, 112, 38), 'smoke': (150, 146, 140), 'water': (140, 178, 190), 'fire': (196, 128, 70)}
NEIGHBOURS = [(214, 196, 156), (206, 184, 140), (196, 186, 160), (200, 184, 160)]

FONTS = os.path.join(HERE, 'fonts')
SC = 'IMFeENsc28P.ttf'
NUM_B = 'OldStandard-Bold.ttf'
NUM_R = 'OldStandard-Regular.ttf'
NUM_I = 'OldStandard-Italic.ttf'
SHOUT = 'Inter-Black.otf'                   # speech bubbles: one heavy face (OFL)
_fonts = {}
# Phone legibility (Shorts lessons, shotcraft/retention-rules.json safeZone): map words are
# printed bigger, never under LABEL_MIN, with a paper halo so they read on any fill.
LABEL_SCALE = 1.2
LABEL_MIN = 30
HALO = 0.09                                 # halo width as a share of the font size
CAPTION_Y = 0.745 if FORMAT != 'long' else 0.86   # caption centre: above the phone's bottom 20%; low centre in 16:9
CAPTION_SIZE = 68
CAPTION_CLEAR = 0.04                        # cards end this far above the caption centre
# Frame 0 of a Short (docs/retention-rules.md, Khung mở đầu): the film opens already
# inside the first panel with a punch-in, a shake and a big bright hook card centred
# in the safe zone, so a viewer scrolling the feed sees colour, motion and the hook
# in the very first frame instead of an empty page.
HOOK_Y = 0.40                               # hook card centre, share of the height
HOOK_SIZE = 150                             # hook text size in screen px; shrinks to fit, never under HOOK_MIN
HOOK_MIN = 96
HOOK_MAX_WORDS = 5
PUNCH = 0.45                                # seconds of the opening punch-in
DETAIL = json.load(open(os.path.join(HERE, '..', '..', 'opuscraft.config.json'), encoding='utf-8')).get('comic', {}).get('detail', True)
PUNCH_ZOOM = 1.14                           # frame 0 starts this much tighter, then settles


def font(name, size, scale=S):
    key = (name, int(size * scale))
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(FONTS, name), int(size * scale))
    return _fonts[key]


def lighter(c, k=0.16):
    return tuple(int(v + (255 - v) * k) for v in c)


def deeper(c, k=0.14):
    return tuple(int(v * (1 - k)) for v in c)


def side_colour(side):
    return SIDES.get(side, SIDES['D'])


def safe_zone(rules):
    """The safe zone of this film's format: the phone's for Shorts, a wider one for 16:9 long-form."""
    return rules.get('formats', {}).get(FORMAT, {}).get('safeZone') or rules.get('safeZone', {})


def rig_key(e):
    """Which puppet rig a puppet event uses: its cast member ("who") or its side."""
    return e.get('who') or e.get('side')


# ------------------------------------------------------------------ paper texture
def paper_texture(w, h, seed):
    rng = np.random.default_rng(seed)
    hs, ws = max(1, h // 8 + 1), max(1, w // 8 + 1)
    mottle = ndimage.gaussian_filter(rng.standard_normal((hs, ws)), 6)
    mottle = np.kron(mottle / (np.abs(mottle).max() + 1e-6), np.ones((8, 8)))[:h, :w]
    grain = rng.standard_normal((h, w)) * 0.35
    tex = 0.5 + 0.10 * mottle + 0.025 * grain
    fib = Image.new('L', (w, h), 128)
    d = ImageDraw.Draw(fib)
    for _ in range(int(w * h / 900)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a, L = rng.uniform(0, math.tau), rng.uniform(6, 26) * S
        pts = [(x + math.cos(a + 0.4 * math.sin(k)) * L * k / 4, y + math.sin(a + 0.4 * math.sin(k)) * L * k / 4) for k in range(5)]
        d.line(pts, fill=int(rng.choice([150, 108])), width=1)
    fib = (np.asarray(fib, np.float32) - 128) / 255.0 * 0.6
    return np.clip(tex + fib, 0, 1)[..., None]


def textured(img, seed, amount=0.55):
    """Bake the paper texture (overlay, about 55 %) into an RGB or RGBA image."""
    rgb, a = (img.convert('RGB'), img.split()[3]) if img.mode == 'RGBA' else (img, None)
    b = np.asarray(rgb, np.float32) / 255.0
    tex = paper_texture(rgb.width, rgb.height, seed)
    o = np.where(b < 0.5, 2 * b * tex, 1 - 2 * (1 - b) * (1 - tex))
    out = Image.fromarray(np.clip((b * (1 - amount) + o * amount) * 255, 0, 255).astype(np.uint8))
    if a is not None:
        out.putalpha(a)
    return out


# ------------------------------------------------------------------ drawing helpers
def dashed(d, pts, dash, gap, fill, width):
    for p0, p1 in zip(pts, pts[1:]):
        L = math.dist(p0, p1)
        if L < 1e-3:
            continue
        for k in range(int(L // (dash + gap)) + 1):
            a0 = k * (dash + gap) / L
            a1 = min(1, (k * (dash + gap) + dash) / L)
            if a0 >= 1:
                break
            d.line([(p0[0] + (p1[0] - p0[0]) * a0, p0[1] + (p1[1] - p0[1]) * a0),
                    (p0[0] + (p1[0] - p0[0]) * a1, p0[1] + (p1[1] - p0[1]) * a1)], fill=fill, width=width)


def text_width(text, f, track=0.0, size=0):
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    return sum(d.textlength(c, font=f) for c in text) + track * size * S * max(0, len(text) - 1)


def map_size(size):
    """A printed map word's size for a phone screen."""
    return max(LABEL_MIN, round(size * LABEL_SCALE))


def tracked(d, text, centre, size, face=SC, track=0.14, fill=INK, anchor='m', halo=False):
    """Engraved small caps, tracked out, in ink; with halo, a paper rim so the word reads on any fill."""
    f = font(face, size)
    total = text_width(text, f, track, size)
    x = centre[0] - total / 2 if anchor == 'm' else centre[0]
    sw = max(2, int(size * S * HALO)) if halo else 0
    for c in text:
        if sw:
            d.text((x, centre[1]), c, font=f, fill=fill, anchor='lm', stroke_width=sw, stroke_fill=PAPER)
        else:
            d.text((x, centre[1]), c, font=f, fill=fill, anchor='lm')
        x += d.textlength(c, font=f) + track * size * S
    return total


def polyline_partial(pts, u):
    if u <= 0 or len(pts) < 2:
        return pts[:1]
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    goal = sum(seg) * min(1, u)
    out, acc = [pts[0]], 0
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if acc + L >= goal:
            k = (goal - acc) / L if L else 0
            out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
            return out
        out.append(b)
        acc += L
    return out


def smooth(pts, n=6):
    """Catmull-Rom through the points, so a route reads as drawn by hand."""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        return pts
    p = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(2)))
    out.append(pts[-1])
    return out


def arrowhead(d, a, b, size, fill, outline=INK):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    tip = (b[0] + math.cos(ang) * size * 0.6, b[1] + math.sin(ang) * size * 0.6)
    l = (b[0] + math.cos(ang + 2.5) * size, b[1] + math.sin(ang + 2.5) * size)
    r = (b[0] + math.cos(ang - 2.5) * size, b[1] + math.sin(ang - 2.5) * size)
    d.polygon([tip, l, r], fill=fill, outline=outline)


def compass(d, cx, cy, R):
    for ang, long_ in ((0, 1), (90, 0), (180, 1), (270, 0)):
        a = math.radians(ang - 90)
        L = R if long_ else R * 0.6
        tip = (cx + math.cos(a) * L, cy + math.sin(a) * L)
        s1 = (cx + math.cos(a + 1.5708) * R * 0.14, cy + math.sin(a + 1.5708) * R * 0.14)
        s2 = (cx + math.cos(a - 1.5708) * R * 0.14, cy + math.sin(a - 1.5708) * R * 0.14)
        d.polygon([tip, s1, (cx, cy)], fill=INK)
        d.polygon([tip, s2, (cx, cy)], fill=PAPER, outline=INK)
    d.ellipse((cx - R * 0.75, cy - R * 0.75, cx + R * 0.75, cy + R * 0.75), outline=INK, width=int(1.5 * S))
    d.text((cx, cy - R - 26 * S), 'N', font=font(SC, 38), fill=INK, anchor='mm')


def nice_step(km):
    for step in (0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000):
        if step >= km:
            return step
    return 1000


def scale_bar(d, sx, sy, km_px):
    step = nice_step(180 * S / km_px)
    seg = step * km_px
    for k in range(2):
        d.rectangle((sx + k * seg, sy, sx + (k + 1) * seg, sy + 9 * S), fill=INK if k == 0 else PAPER,
                    outline=INK, width=int(1.5 * S))
    fmt = (lambda v: f'{v:g}')
    for k, label in enumerate(('0', fmt(step), f'{fmt(step * 2)} km')):
        d.text((sx + k * seg, sy + 16 * S), label, font=font(NUM_R, 24), fill=INK, anchor='ma')


# ------------------------------------------------------------------ projection
class Proj:
    """Equirectangular, longitude compressed by cos(centre latitude); one panel tall = spanDeg."""

    def __init__(self, centre, span):
        self.kx = math.cos(math.radians(centre[1]))
        self.ppd = PH / span
        self.km = self.ppd / 111.32
        self.lat_top = centre[1] + span / 2
        self.lon0 = centre[0] - PW / (self.kx * self.ppd) / 2

    def __call__(self, lon, lat=None):
        if lat is None:
            lon, lat = lon
        return ((lon - self.lon0) * self.kx * self.ppd, (self.lat_top - lat) * self.ppd)

    def km_px(self, km):
        return km * self.km


class Stage:
    """A scene panel: [x, y] fractions of the panel, 0..1 from the top left; a "km" is 1% of its height."""

    def __call__(self, x, y=None):
        if y is None:
            x, y = x
        return (x * PW, y * PH)

    def km_px(self, km):
        return km * PH / 100


# ------------------------------------------------------------------ printed maps
def polygons(geom):
    return [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']


def print_labels(d, proj, panel):
    for item in panel.get('labels', []):
        text, size, at = item[0], item[1], item[2]
        size = map_size(size)
        tracked(d, text.upper(), proj(at), size, track=0.16 if size > 40 else 0.1, halo=True)


def print_towns(d, proj, panel):
    for item in panel.get('towns', []):
        name, at = item[0], item[1]
        where = item[2] if len(item) > 2 else 'below'
        x, y = proj(at)
        r = 7 * S
        d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER, outline=INK, width=int(2 * S))
        d.ellipse((x - r / 3, y - r / 3, x + r / 3, y + r / 3), fill=INK)
        f = font(SC, map_size(34))
        halo = dict(fill=INK, stroke_width=max(2, int(f.size * HALO)), stroke_fill=PAPER)
        if where == 'above':
            d.text((x - 14 * S, y - 6 * S), name.upper(), font=f, anchor='rb', **halo)
        elif where == 'right':
            d.text((x + 14 * S, y), name.upper(), font=f, anchor='lm', **halo)
        else:
            d.text((x - 14 * S, y + 12 * S), name.upper(), font=f, anchor='ra', **halo)


def map_furniture(d, proj, panel):
    cx, cy = panel.get('compass', [PW / S - 120, 330])
    compass(d, cx * S, cy * S, 58 * S)
    sx, sy = panel.get('scaleBar', [80, H - 560])
    scale_bar(d, sx * S, sy * S, proj.km)


def build_atlas(panel, proj, region, seed):
    arr = np.zeros((PH, PW, 3), np.float32) + np.array(SEA, np.float32)
    land = np.zeros((PH, PW), bool)
    outlines, masks = [], {}
    owners = panel.get('owners', {})
    for iso, geom in region.items():
        m = Image.new('L', (PW, PH), 0)
        d = ImageDraw.Draw(m)
        for poly in polygons(geom):
            ring = [proj(*p[:2]) for p in poly[0]]
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            if max(xs) < -80 or min(xs) > PW + 80 or max(ys) < -80 or min(ys) > PH + 80:
                continue
            d.polygon(ring, fill=255)
            for hole in poly[1:]:
                d.polygon([proj(*p[:2]) for p in hole], fill=0)
            outlines.append(ring)
        mk = np.asarray(m) > 127
        if mk.any():
            masks[iso] = mk
            land |= mk
    for n, (iso, mk) in enumerate(sorted(masks.items())):
        inside = ndimage.distance_transform_edt(mk)
        k = np.clip(1 - inside / (22 * S), 0, 1)[..., None] * 0.36      # the plate inked thin at the edge
        col = side_colour(owners[iso]) if iso in owners else NEIGHBOURS[(sum(map(ord, iso))) % len(NEIGHBOURS)]
        arr[mk] = (np.array(col, np.float32) * (1 - k) + np.array(PAPER, np.float32) * k)[mk]
    sea_d = ndimage.distance_transform_edt(~land)
    for i in range(1, 7):                    # six engraved ripples outside each coast
        line = (np.abs(sea_d - i * 8 * S) < 0.8 * S) & ~land
        a = 0.55 * (1 - i / 8)
        arr[line] = arr[line] * (1 - a) + np.array(INK, np.float32) * a
    img = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(img)
    span = PH / proj.ppd
    step = 2 if span > 6 else 1 if span > 2 else 0.5
    lat0 = math.floor((proj.lat_top - span) / step) * step
    lon_w = PW / (proj.kx * proj.ppd)
    lon = math.floor(proj.lon0 / step) * step
    while lon < proj.lon0 + lon_w + step:
        dashed(d, [proj(lon, proj.lat_top + 1), proj(lon, proj.lat_top - span - 1)], 14 * S, 10 * S, (96, 86, 72), 1)
        lon += step
    lat = lat0
    while lat < proj.lat_top + step:
        dashed(d, [proj(proj.lon0 - 1, lat), proj(proj.lon0 + lon_w + 1, lat)], 14 * S, 10 * S, (96, 86, 72), 1)
        x, y = proj(proj.lon0, lat)
        if 40 * S < y < PH - 420 * S:
            d.text((x + 8 * S, y - 26 * S), f'{lat:g}°', font=font(NUM_R, 22), fill=INK)
        lat += step
    for ring in outlines:
        d.line(ring + ring[:1], fill=INK, width=max(2, int(2.4 * S)))
    print_labels(d, proj, panel)
    print_towns(d, proj, panel)
    map_furniture(d, proj, panel)
    return textured(img, seed)


def build_field(panel, proj, seed):
    """A local engraved map: field patchwork, woods, ridges with hachures, roads, villages."""
    rng = np.random.default_rng(seed)
    img = Image.new('RGB', (PW, PH), FIELD)
    d = ImageDraw.Draw(img)
    tints = [(218, 210, 172), (230, 220, 186), (212, 206, 170), (224, 212, 176)]
    for _ in range(70):
        x, y = rng.uniform(-100, PW), rng.uniform(0, PH)
        w, h = rng.uniform(140, 380) * S, rng.uniform(90, 260) * S
        a = rng.uniform(-0.3, 0.3)
        cx, cy = x + w / 2, y + h / 2
        pts = [(cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a))
               for px, py in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        d.polygon(pts, fill=tints[rng.integers(len(tints))])
        if rng.random() < 0.5:
            ang = a + rng.choice([0.0, 1.57])
            for k in range(-12, 13):
                ox, oy = math.cos(ang + 1.57) * k * 11 * S, math.sin(ang + 1.57) * k * 11 * S
                d.line([(cx + ox - math.cos(ang) * w * 0.4, cy + oy - math.sin(ang) * w * 0.4),
                        (cx + ox + math.cos(ang) * w * 0.4, cy + oy + math.sin(ang) * w * 0.4)], fill=(196, 186, 150), width=1)
    for water in panel.get('water', []):
        d.polygon([proj(p) for p in water], fill=SEA, outline=INK)
    for river in panel.get('rivers', []):
        d.line(smooth([proj(p) for p in river], 6), fill=SEA, width=int(10 * S), joint='curve')
    for wood in panel.get('woods', []):       # stippled trees inside each wood polygon
        poly = [proj(p) for p in wood]
        m = Image.new('L', (PW, PH), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        mk = np.asarray(m) > 0
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        area = mk.sum()
        for _ in range(int(area / (900 * S * S))):
            x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
            if not (0 <= int(y) < PH and 0 <= int(x) < PW and mk[int(y), int(x)]):
                continue
            r = rng.uniform(9, 15) * S
            d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 160, 120), outline=INK, width=max(1, int(1.2 * S)))
            d.arc((x - r * 0.6, y - r * 0.2, x + r * 0.9, y + r * 0.9), 20, 160, fill=INK, width=1)
    for ridge in panel.get('ridges', []):    # engraved hachures down the slope ("south" by default)
        line = ridge['path'] if isinstance(ridge, dict) else ridge
        down = (ridge.get('slope', 'south') if isinstance(ridge, dict) else 'south')
        pts = smooth([proj(p) for p in line], 8)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.dist((x0, y0), (x1, y1))
            if L < 1e-3:
                continue
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            if (down == 'south' and ny < 0) or (down == 'north' and ny > 0):
                nx, ny = -nx, -ny
            for k in range(int(L / (7 * S))):
                u = k * 7 * S / L
                px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                ln = rng.uniform(30, 52) * S
                d.line([(px + nx * 34 * S, py + ny * 34 * S), (px + nx * (34 * S + ln), py + ny * (34 * S + ln))], fill=INK, width=1)
    for road in panel.get('roads', []):
        line = road['path'] if isinstance(road, dict) else road
        wid = road.get('width', 7) if isinstance(road, dict) else 7
        pts = smooth([proj(p) for p in line], 6)
        d.line(pts, fill=INK, width=int((wid + 4) * S), joint='curve')
        d.line(pts, fill=(236, 226, 200), width=int(wid * S), joint='curve')
    for village in panel.get('villages', []):
        at, n = village[1], village[2] if len(village) > 2 else 10
        x0, y0 = proj(at)
        size = 18 * S
        for _ in range(n):
            x = x0 + rng.normal(0, size * 1.3)
            y = y0 + rng.normal(0, size)
            d.rectangle((x, y, x + rng.uniform(0.6, 1.2) * size, y + rng.uniform(0.5, 1.0) * size), fill=(110, 92, 72), outline=INK)
    for farm in panel.get('farms', []):
        x, y = proj(farm[1])
        d.rectangle((x - 16 * S, y - 12 * S, x + 16 * S, y + 12 * S), fill=(110, 92, 72), outline=INK, width=int(2 * S))
        d.rectangle((x - 30 * S, y - 24 * S, x + 30 * S, y + 24 * S), outline=INK, width=int(2 * S))
    for item in panel.get('placeNames', []):     # names on a paper ground so roads don't cut them
        text, size, at = item[0].upper(), item[1], item[2]
        x, y = proj(at)
        f = font(SC, size)
        tw = text_width(text, f, 0.1, size)
        d.rectangle((x - tw / 2 - 6 * S, y - size * 0.62 * S, x + tw / 2 + 6 * S, y + size * 0.62 * S), fill=PAPER)
        tracked(d, text, (x, y), size, track=0.1)
    print_labels(d, proj, panel)
    map_furniture(d, proj, panel)
    return textured(img, seed)


SKY = (205, 222, 214)
GROUND = (196, 170, 118)
WHEAT = (222, 190, 110)
WALL = (226, 208, 170)


def backdrop_path(name, brief_dir):
    for base in (os.environ.get('BACKDROPS'), brief_dir):
        if base and os.path.exists(os.path.join(base, name)):
            return os.path.join(base, name)
    return None


def scenery_on(comic):
    return comic.get('detail', DETAIL) and os.environ.get('COMIC_DETAIL', '1') != '0'


def split_labels(d, split):
    """The divider of a then | now panel and a printed label on each half."""
    if split:
        d.rectangle((PW / 2 - 7 * S, 0, PW / 2 + 7 * S, PH), fill=INK)
        for half, cx in (('left', PW * 0.25), ('right', PW * 0.75)):
            label = str(split.get(half, {}).get('label', '')).upper()
            if label:
                f = font(NUM_B, 74)
                tw = text_width(label, f)
                box = (cx - tw / 2 - 30 * S, PH * 0.17, cx + tw / 2 + 30 * S, PH * 0.17 + 110 * S)
                d.rectangle(box, fill=CARD, outline=INK, width=int(4 * S))
                d.text((cx, (box[1] + box[3]) / 2), label, font=f, fill=INK, anchor='mm')


def look_offset(brief):
    """Each video draws its own clouds, trees and ground (owner 23/12: no looping pictures): the panel seeds
    move with the brief's name, so two films of the same setting are not the same painting."""
    return sum(map(ord, str(brief.get('name', '')))) % 997 * 13


def build_scene(panel, proj, seed, brief_dir=None, comic=None):
    """A flat stage: the user's backdrop picture if there is one, else flat colour, a ground strip and props.
    Props are setting only (fence, wheat, water, bush, hill, desk, screen, shelf, window); characters are
    always the user's puppets, never drawn here."""
    found = backdrop_path(panel['image'], brief_dir) if panel.get('image') else None
    if found:
        pic = Image.open(found).convert('RGB')
        k = max(PW / pic.width, PH / pic.height)
        pic = pic.resize((math.ceil(pic.width * k), math.ceil(pic.height * k)), Image.LANCZOS)
        x0, y0 = (pic.width - PW) // 2, (pic.height - PH) // 2
        return textured(pic.crop((x0, y0, x0 + PW, y0 + PH)), seed, 0.3)
    if panel.get('image'):
        print(f"[comic-history] backdrop {panel['image']} not found: flat stage for panel {panel['id']}", file=sys.stderr)
    indoor = panel.get('indoor', False)
    sky = tuple(panel.get('sky', WALL if indoor else SKY))
    ground = tuple(panel.get('ground', (150, 112, 78) if indoor else GROUND))
    horizon = float(panel.get('horizon', 0.78 if indoor else 0.6))
    comic = comic or {}
    if scenery_on(comic):
        # The detailed stage (scenery.py, owner 23/12 "Nâng cả ba loại"): same props, same places.
        img, unknown = scenery.paint((PW, PH), {**panel, 'sky': sky, 'ground': ground, 'horizon': horizon}, scenery.setting_of(comic, panel),
                                     seed, proj, histprops.setpiece, side_colour)
        for kind in unknown:
            print(f"[comic-history] unknown scene prop {kind!r} on panel {panel['id']}", file=sys.stderr)
        split_labels(ImageDraw.Draw(img), panel.get('split'))
        return textured(img, seed, 0.35)
    img = Image.new('RGB', (PW, PH), sky)
    d = ImageDraw.Draw(img)
    hy = horizon * PH
    d.rectangle((0, hy, PW, PH), fill=ground)
    split = panel.get('split')
    if split:                                     # then | now: each half has its own sky and ground
        for half, x0 in (('left', 0), ('right', PW / 2)):
            h_ = split.get(half, {})
            d.rectangle((x0, 0, x0 + PW / 2, hy), fill=tuple(h_.get('sky', sky)))
            d.rectangle((x0, hy, x0 + PW / 2, PH), fill=tuple(h_.get('ground', ground)))
    d.line([(0, hy), (PW, hy)], fill=INK, width=int(4 * S))
    rng = np.random.default_rng(seed)
    line = max(2, int(3 * S))
    for prop in panel.get('props', []):
        kind = prop['kind']
        x, y = proj(prop.get('at', [0.5, horizon]))
        w = float(prop.get('w', 0.2)) * PW
        h = float(prop.get('h', 0.12)) * PH
        if kind == 'hill':
            d.ellipse((x - w / 2, y - h, x + w / 2, y + h), fill=lighter(ground, 0.12), outline=INK, width=line)
        elif kind == 'water':
            d.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=SEA, outline=INK, width=line)
        elif kind == 'wheat':
            d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=WHEAT)
            for _ in range(int(w / (9 * S))):
                sx = rng.uniform(x - w / 2, x + w / 2)
                d.line([(sx, y), (sx + rng.uniform(-6, 6) * S, y - h * rng.uniform(0.7, 1.0))], fill=(176, 140, 70), width=max(1, int(2 * S)))
        elif kind == 'bush':
            for k in range(3):
                r = h * (0.5 + 0.2 * k % 2)
                cx = x - w / 3 + k * w / 3
                d.ellipse((cx - r, y - r * 1.6, cx + r, y + r * 0.2), fill=(128, 140, 96), outline=INK, width=line)
        elif kind == 'fence':
            n = max(2, int(prop.get('posts', 6)))
            for k in range(n):
                px = x - w / 2 + k * w / (n - 1)
                d.rectangle((px - 6 * S, y - h, px + 6 * S, y), fill=(150, 116, 80), outline=INK, width=max(1, line - 1))
            for f in (0.35, 0.7):
                d.line([(x - w / 2, y - h * f), (x + w / 2, y - h * f)], fill=INK, width=line)
        elif kind == 'desk':
            d.rectangle((x - w / 2, y - h, x + w / 2, y - h * 0.82), fill=(140, 100, 66), outline=INK, width=line)
            d.rectangle((x - w / 2 + 10 * S, y - h * 0.82, x - w / 2 + 30 * S, y), fill=(120, 86, 58), outline=INK, width=line)
            d.rectangle((x + w / 2 - 30 * S, y - h * 0.82, x + w / 2 - 10 * S, y), fill=(120, 86, 58), outline=INK, width=line)
        elif kind == 'screen':
            d.rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=(236, 232, 218), outline=INK, width=line * 2)
        elif kind == 'shelf':
            d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=(140, 100, 66), outline=INK, width=line)
            for r in range(1, 4):
                yy = y - h * r / 4
                d.line([(x - w / 2, yy), (x + w / 2, yy)], fill=INK, width=line)
                bx = x - w / 2 + 8 * S
                while bx < x + w / 2 - 20 * S:
                    bw = rng.uniform(10, 22) * S
                    d.rectangle((bx, yy - h / 4 * rng.uniform(0.6, 0.9), bx + bw, yy), fill=NEIGHBOURS[rng.integers(4)], outline=INK)
                    bx += bw + 2 * S
        elif kind == 'window':
            d.rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=SKY, outline=INK, width=line * 2)
            d.line([(x, y - h / 2), (x, y + h / 2)], fill=INK, width=line)
            d.line([(x - w / 2, y), (x + w / 2, y)], fill=INK, width=line)
        elif not histprops.setpiece(d, kind, x, y, w, h, line, rng,
                                    prop.get('colour') or (side_colour(prop['side']) if prop.get('side') else None)):
            print(f"[comic-history] unknown scene prop {kind!r} on panel {panel['id']}", file=sys.stderr)
    split_labels(d, split)
    return textured(img, seed)


# ------------------------------------------------------------------ paper sprites
def card(size, draw_fn, seed, fill=CARD):
    w, h = int(size[0] * S), int(size[1] * S)
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w - 1, h - 1), fill=fill + (255,), outline=INK + (255,), width=int(3 * S))
    draw_fn(d, w, h)
    return textured(img, seed)


def is_numeric(text):
    return any(c.isdigit() for c in text)


def year_tag(text, seed):
    """Year tags: bold lining figures with a thin printed rule under them."""
    size = 96 if len(text) <= 5 else 70
    f = font(NUM_B, size)
    w = max(300, text_width(text, f) / S + 80)

    def draw(d, w_, h_):
        d.text((w_ / 2, h_ * 0.43), text, font=f, fill=INK, anchor='mm')
        d.line((w_ * 0.16, h_ * 0.8, w_ * 0.84, h_ * 0.8), fill=INK, width=int(2 * S))
    return card((w, 150), draw, seed)


def slip(text, seed, size=54):
    face = NUM_B if is_numeric(text) and len(text) < 12 else NUM_I if is_numeric(text) else SC
    f = font(face, size)

    def draw(d, w, h):
        d.text((w / 2, h / 2), text, font=f, fill=INK, anchor='mm')
    return card((text_width(text, f) / S + 70, 80), draw, seed)


def big_number(text, sub, seed, compare=None):
    """A big number card; 'compare' adds one everyday scale line under it
    (docs/retention-rules.md: every big number gets a comparison)."""
    f = font(NUM_B, 118)
    fc = font(NUM_I, 44)
    base = 206 if sub else 160
    h_ = base + (72 if compare else 0)
    sub_w = text_width(sub.upper(), font(SC, 42), 0.08, 42) / S if sub else 0   # the sub line never runs off the card
    w_ = max(text_width(text, f) / S, 220, sub_w, (text_width(compare, fc) / S + 30) if compare else 0) + 70

    def draw(d, w, h):
        top = base * S
        d.text((w / 2, top * 0.40), text, font=f, fill=INK, anchor='mm')
        if sub:
            tracked(d, sub.upper(), (w / 2, top * 0.79), 42, track=0.08)
        if compare:
            d.line((w * 0.1, top + 4 * S, w * 0.9, top + 4 * S), fill=INK, width=int(2 * S))
            d.text((w / 2, top + 32 * S), compare, font=fc, fill=INK, anchor='mm')
    return card((w_, h_), draw, seed)


def stamp_sprite(text, size=66, light=False):
    """A rubber stamp on its own slip of paper, so it reads over a busy, detailed scene on a phone."""
    size = max(size, 72)
    f = font(SC, size)
    tw = text_width(text, f)
    while tw > W * 0.74 * S and size > 56:
        size -= 4
        f = font(SC, size)
        tw = text_width(text, f)
    w, h = int(tw + 64 * S), int(size * S * 1.55)
    paper, ink = ((44, 34, 30), (248, 236, 208)) if light else ((246, 234, 204), (132, 34, 28))
    img = Image.new('RGBA', (w, h), paper + (238,))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w - 1, h - 1), outline=INK + (255,), width=int(3 * S))
    d.rectangle((7 * S, 7 * S, w - 7 * S, h - 7 * S), outline=ink + (255,), width=int(5 * S))
    d.text((w / 2, h / 2), text, font=f, fill=ink + (255,), anchor='mm', stroke_width=max(1, int(1.2 * S)), stroke_fill=ink + (255,))
    return img.rotate(-5, expand=True, resample=Image.BICUBIC)


def pin_sprite(label, seed, left=False):
    """A brass pin with its label card to the right (or, with left, to the left) of the pin."""
    f = font(SC, 44)
    tw = text_width(label, f)
    w, h = int(70 * S + tw + 40 * S), int(80 * S)
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if left:
        d.rectangle((0, 14 * S, w - 46 * S, h - 14 * S), fill=CARD + (255,), outline=INK + (255,), width=int(2.5 * S))
        d.text((20 * S, h / 2), label, font=f, fill=INK, anchor='lm')
        cx, r = w - 40 * S, 22 * S
    else:
        d.rectangle((46 * S, 14 * S, w - 1, h - 14 * S), fill=CARD + (255,), outline=INK + (255,), width=int(2.5 * S))
        d.text((66 * S, h / 2), label, font=f, fill=INK, anchor='lm')
        cx, r = 40 * S, 22 * S
    d.ellipse((cx - r, h / 2 - r, cx + r, h / 2 + r), fill=BRASS + (255,), outline=INK + (255,), width=int(2.5 * S))
    d.ellipse((cx - r * 0.55, h / 2 - r * 0.6, cx - r * 0.05, h / 2 - r * 0.1), fill=(236, 214, 150, 255))
    return textured(img, seed), (cx, h / 2)


def title_card(text, sub, seed):
    size = 80                                   # shrink a long title so the card stays inside the panel (18/12: cut off)
    tw = text_width(text.upper(), font(SC, size), 0.16, size) / S
    while tw + 120 > W - 80 and size > 44:
        size -= 4
        tw = text_width(text.upper(), font(SC, size), 0.16, size) / S

    def draw(d, w, h):
        tracked(d, text.upper(), (w / 2, h * 0.36), size, track=0.16)
        d.line((w * 0.2, h * 0.58, w * 0.8, h * 0.58), fill=INK, width=int(2 * S))
        if sub:
            d.text((w / 2, h * 0.75), sub, font=font(NUM_I, 44), fill=INK, anchor='mm')
    return card((max(520, tw + 120), 250), draw, seed)


def wrap_words(text, f, max_w):
    lines, line = [], ''
    for word in text.split():
        trial = (line + ' ' + word).strip()
        if line and text_width(trial, f) > max_w:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


def bubble_sprite(text, box, mouth, size=68, seed=0):
    """A speech bubble (STYLE.md §4): an opaque card with an ink border, the shout in one heavy face,
    and a tail that grows from the bubble edge toward the speaker's mouth. box = (x, y, w, h) of the
    body in panel px, mouth = (x, y) in panel px. Returns the sprite and its top-left in panel px."""
    f = font(SHOUT, size)
    lines = wrap_words(text, f, 560 * S)
    lw = max(text_width(l, f) for l in lines)
    bx, by, bw, bh = box
    tip = None
    if mouth is not None:                    # the tail ends part of the way to the mouth, never on it
        cx, cy = bx + bw / 2, by + bh / 2
        dx, dy = mouth[0] - cx, mouth[1] - cy
        dist = math.hypot(dx, dy) or 1
        edge = min(bw / 2 / max(abs(dx) / dist, 1e-3), bh / 2 / max(abs(dy) / dist, 1e-3))
        reach = min(dist - edge - 40 * S, 120 * S)
        if reach > 20 * S:
            tip = (cx + dx / dist * (edge + reach), cy + dy / dist * (edge + reach))
    xs = [bx, bx + bw] + ([tip[0]] if tip else [])
    ys = [by, by + bh] + ([tip[1]] if tip else [])
    pad = int(12 * S)
    ox, oy = min(xs) - pad, min(ys) - pad
    img = Image.new('RGBA', (int(max(xs) - ox + pad), int(max(ys) - oy + pad)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw_ = int(5 * S)
    r = min(bh / 2, 46 * S)
    body = (bx - ox, by - oy, bx - ox + bw, by - oy + bh)
    if tip:                                  # the tail: a wedge from the body's centre out to the tip
        cx, cy = (body[0] + body[2]) / 2, (body[1] + body[3]) / 2
        tx, ty = tip[0] - ox, tip[1] - oy
        a = math.atan2(ty - cy, tx - cx)
        half = min(bw, bh) * 0.16
        base = [(cx + math.cos(a + math.pi / 2) * half, cy + math.sin(a + math.pi / 2) * half),
                (cx + math.cos(a - math.pi / 2) * half, cy + math.sin(a - math.pi / 2) * half)]
        d.polygon(base + [(tx, ty)], fill=INK + (255,))
        shrink = lw_ * 1.6
        d.polygon([(base[0][0] - math.cos(a + math.pi / 2) * shrink * 0.5, base[0][1] - math.sin(a + math.pi / 2) * shrink * 0.5),
                   (base[1][0] - math.cos(a - math.pi / 2) * shrink * 0.5, base[1][1] - math.sin(a - math.pi / 2) * shrink * 0.5),
                   (tx - math.cos(a) * shrink * 1.4, ty - math.sin(a) * shrink * 1.4)], fill=(252, 247, 234, 255))
    d.rounded_rectangle(body, radius=r, fill=INK + (255,))
    d.rounded_rectangle((body[0] + lw_, body[1] + lw_, body[2] - lw_, body[3] - lw_), radius=max(1, r - lw_), fill=(252, 247, 234, 255))
    if tip:                                   # cover the seam so the tail grows out of the bubble
        cx, cy = (body[0] + body[2]) / 2, (body[1] + body[3]) / 2
        tx, ty = tip[0] - ox, tip[1] - oy
        a = math.atan2(ty - cy, tx - cx)
        half = min(bw, bh) * 0.16 - lw_
        d.polygon([(cx + math.cos(a + math.pi / 2) * half, cy + math.sin(a + math.pi / 2) * half),
                   (cx + math.cos(a - math.pi / 2) * half, cy + math.sin(a - math.pi / 2) * half),
                   (tx - math.cos(a) * lw_ * 2.2, ty - math.sin(a) * lw_ * 2.2)], fill=(252, 247, 234, 255))
    lh = size * S * 1.12
    top = (body[1] + body[3]) / 2 - lh * (len(lines) - 1) / 2
    for k, line in enumerate(lines):
        d.text(((body[0] + body[2]) / 2, top + k * lh), line, font=f, fill=INK + (255,), anchor='mm')
    return textured(img, seed, 0.35), (ox, oy)


def bubble_box(text, size=68):
    f = font(SHOUT, size)
    lines = wrap_words(text, f, 560 * S)
    lw = max(text_width(l, f) for l in lines)
    return lw + 90 * S, size * S * 1.12 * len(lines) + 62 * S


def patch_sprite(poly, colour, seed, label=None, label_size=34, dash=True, label_at=None):
    """Opaque card cut to a polygon (panel px): a dashed line printed inside the
    edge and a thin cream rim. Returns the sprite and its top-left in the panel."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    pad = int(12 * S)
    x0, y0 = int(min(xs)) - pad, int(min(ys)) - pad
    w, h = int(max(xs)) - x0 + pad, int(max(ys)) - y0 + pad
    local = [(x - x0, y - y0) for x, y in poly]
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).polygon(local, fill=255)
    img = Image.composite(Image.new('RGBA', (w, h), colour + (255,)), Image.new('RGBA', (w, h), (244, 236, 214, 255)),
                          m.filter(ImageFilter.MinFilter(5)))
    if dash:
        e = np.asarray(m.filter(ImageFilter.MinFilter(int(13 * S) | 1))) > 127
        contour = e & ~ndimage.binary_erosion(e, iterations=2)
        yy, xx = np.nonzero(contour)
        sel = ((xx + yy) // int(10 * S)) % 2 == 0
        arr = np.asarray(img).copy()
        arr[yy[sel], xx[sel], :3] = deeper(colour, 0.45)
        img = Image.fromarray(arr)
    if label:
        d = ImageDraw.Draw(img)
        if label_at is not None:
            cx, cy = label_at[0] - x0, label_at[1] - y0
        else:
            cx = sum(p[0] for p in local) / len(local)
            cy = sum(p[1] for p in local) / len(local)
        size = map_size(label_size)
        while size > label_size and text_width(label.upper(), font(SC, size), 0.18, size) > w - 2 * pad:
            size -= 2                            # a narrow patch keeps its word inside
        tracked(d, label.upper(), (cx, cy), size, track=0.18, halo=True)
    img.putalpha(m)
    return textured(img, seed), (x0, y0)


def scissors_sprite(open_):
    w = int(180 * S)
    img = Image.new('RGBA', (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = (w * 0.5, w * 0.5)
    for sgn in (1, -1):
        a = math.radians(sgn * open_)
        tip = (c[0] + math.cos(a) * 80 * S, c[1] + math.sin(a) * 80 * S)
        side = (c[0] + math.cos(a + sgn * 1.4) * 9 * S, c[1] + math.sin(a + sgn * 1.4) * 9 * S)
        d.polygon([c, side, tip], fill=(196, 198, 196, 255), outline=INK + (255,))
        hc = (c[0] - math.cos(a) * 44 * S, c[1] - math.sin(a) * 44 * S)
        r = 20 * S
        d.ellipse((hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r), outline=INK + (255,), width=int(9 * S))
        d.ellipse((hc[0] - r + 2 * S, hc[1] - r + 2 * S, hc[0] + r - 2 * S, hc[1] + r - 2 * S), outline=RED + (255,), width=int(6 * S))
    d.ellipse((c[0] - 6 * S, c[1] - 6 * S, c[0] + 6 * S, c[1] + 6 * S), fill=BRASS + (255,), outline=INK + (255,))
    return img


def tear_pieces(sprite, n, seed, across=False):
    """Split an opaque patch into n torn pieces with jagged edges and white fibres.
    Returns [(piece, (cx, cy))], each piece the size of the sprite."""
    rng = np.random.default_rng(seed)
    w, h = sprite.size
    alpha = np.asarray(sprite.split()[3]) > 0
    along_x = (w >= h) != across            # cut lines run across the long side
    length, cross = (w, h) if along_x else (h, w)
    cuts = [None] + [length * (k + 1) / n + ndimage.uniform_filter1d(rng.uniform(-9, 9, cross) * S, 6) for k in range(n - 1)] + [None]
    grid = np.arange(length)[None, :]
    pieces = []
    for k in range(n):
        lo = -1e9 if cuts[k] is None else cuts[k][:, None]
        hi = 1e9 if cuts[k + 1] is None else cuts[k + 1][:, None]
        band = (grid >= lo) & (grid < hi)    # rows: cross, cols: length
        m = (band if along_x else band.T) & alpha
        if not m.any():
            continue
        arr = np.asarray(sprite).copy()
        rim = m & ~ndimage.binary_erosion(m, iterations=max(1, int(3 * S)))
        torn_edge = rim & ndimage.binary_erosion(alpha, iterations=max(1, int(3 * S)))
        arr[torn_edge, :3] = (250, 246, 236)
        arr[..., 3] = np.where(m, 255, 0)
        ys, xs = np.nonzero(m)
        pieces.append((Image.fromarray(arr), (xs.mean(), ys.mean())))
    return pieces


# ------------------------------------------------------------------ motion
def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def spring(t, amp=0.08, freq=3.2, decay=5.5):
    return 0.0 if t < 0 else -amp * math.exp(-decay * t) * math.cos(freq * math.tau * t)


def drop_state(t, t_land, fall=0.35):
    if t >= t_land:
        return 0.0
    if t < t_land - fall:
        return 1.0
    u = (t_land - t) / fall
    return u * u


def paste_paper(base, sprite, xy, height, scale=1.0, angle=0.0, centre=None):
    """Opaque paper with its shadow. height 1 = held in the air (30-45 px soft
    shadow), 0 = lying down (3-4 px paper-edge shadow). Height is shadow."""
    if scale != 1.0 or angle:
        cx, cy = (centre if centre is not None else (xy[0] + sprite.width / 2, xy[1] + sprite.height / 2))
        if scale != 1.0:
            sprite = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))), Image.BICUBIC)
        if angle:
            sprite = sprite.rotate(angle, expand=True, resample=Image.BICUBIC)
        xy = (cx - sprite.width / 2, cy - sprite.height / 2)
    elif centre is not None:
        xy = (centre[0] - sprite.width / 2, centre[1] - sprite.height / 2)
    x, y = int(xy[0]), int(xy[1])
    off = (3.5 + 38 * height) * S
    blur = (1.5 + 13 * height) * S
    alpha = sprite.split()[3]
    pad = int(blur * 3 + 4)
    sh = Image.new('L', (sprite.width + 2 * pad, sprite.height + 2 * pad), 0)
    sh.paste(alpha, (pad, pad))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * (0.45 - 0.13 * height)))
    base.paste((40, 30, 22), (int(x - pad + off), int(y - pad + off)), sh)
    base.paste(sprite, (x, y), alpha)


def carried(base, sprite, xy, t, tp, t_land, carry=650, from_dir=(0.3, -1), landed=False):
    """Carry a sprite in from off the panel and slap it down at t_land, with spring overshoot."""
    if landed:
        paste_paper(base, sprite, xy, 0)
        return
    if tp < t_land - 0.55:
        return
    h = drop_state(t, t_land)
    lift = max(0.0, (t_land - 0.3 - tp) / 0.25)
    s = 1 + 0.16 * drop_state(tp, t_land) + spring(tp - t_land)
    paste_paper(base, sprite, (xy[0] + from_dir[0] * lift * carry * S, xy[1] + from_dir[1] * lift * carry * S), h, s)


DIRS = {'up': (0.3, -1), 'down': (0, 1), 'left': (-1, 0.1), 'right': (1, -0.2)}


def rain(d, tp, seed, density=150):
    rng = np.random.default_rng(seed + int(tp * 12))
    for _ in range(density):
        x, y = rng.uniform(-200, PW), rng.uniform(-100, PH - 380 * S)
        L = rng.uniform(30, 64) * S
        d.line([(x, y), (x + L * 0.35, y + L)], fill=(60, 70, 84), width=max(1, int(2.2 * S)))


def snowfall(d, tp, seed, density=230):
    """Falling snow in three depths, blown sideways; the setting's weather decides rain or snow."""
    rng = np.random.default_rng(seed)
    for k in range(density):
        z = rng.choice([0.45, 0.7, 1.0], p=[0.5, 0.33, 0.17])
        x0, y0, sway = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0, math.tau)
        x = ((x0 - tp * 0.10 * z + 0.012 * math.sin(tp * 2.2 + sway)) % 1.0) * PW
        y = ((y0 + tp * 0.26 * z) % 1.0) * PH
        r = 5.5 * z * S
        d.ellipse((x - r, y - r, x + r, y + r), fill=(244, 248, 252))


def grade_dark(img):
    """A serious panel: darker and colder, no new colours (STYLE.md §3)."""
    a = np.asarray(img, np.float32)
    grey = a.mean(axis=2, keepdims=True)
    a = (grey + (a - grey) * 0.55) * np.array([0.66, 0.70, 0.80], np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ the film
PROP_TEXT = {'letter': 0.115, 'coin': 0.32, 'cannonball': 0.13, 'calendar': 0.13, 'crate': 0.14}   # printed text size per prop width
# A ticking number shows values that are not true ("$3.0 million" for a $7.2 million sale) until it lands, so the
# tick is short however long the brief asks for (owner 23/12: low trust).
COUNTER_DELAY = 0.3
COUNTER_MAX = 0.6


def counter_progress(age, count=None):
    """0..1 through a counter that appeared `age` seconds ago; "count" may only shorten the tick."""
    seconds = max(0.1, min(COUNTER_MAX, float(count if count is not None else COUNTER_MAX)))
    return min(1.0, max(0.0, (age - COUNTER_DELAY) / seconds))


CARD_KINDS = {'tag', 'slip', 'number', 'pin', 'stamp', 'title', 'prop', 'counter', 'bubble'}
SLAP_SHAKE = {'tag': 3, 'pin': 6, 'patch': 6, 'band': 7, 'arrow': 8, 'stamp': 9, 'number': 0, 'title': 3}


class Film:
    def __init__(self, brief, chunks, region, puppets=None):
        self.brief = brief
        self.rigs = {}
        if puppets:
            for key in list(brief['comic'].get('sides', {})) + list(brief['comic'].get('cast', {})):
                if has_rig(os.path.join(puppets, key)):
                    self.rigs[key] = os.path.join(puppets, key)
        comic = brief['comic']
        self.passers = [os.path.join(puppets, f'passer{i}') for i in range(1, 5)] if puppets and comic.get('extras') is not False else []
        self.passers = [d for d in self.passers if has_rig(d)]
        self._passer_puppets = {}
        beats = brief['beats']
        starts, frame = [], 0                 # beats start on whole frames, as in src/briefVideoUtils.js
        for beat in beats:
            starts.append(frame / FPS)
            frame += max(1, round(float(beat['durationSeconds']) * FPS))
        t = frame / FPS
        self.seg = starts
        self.B = [s + NARRATION_LEAD for s in starts]
        self.vo = [float(b.get('narrationSeconds', b['durationSeconds'] - 0.7)) for b in beats]
        ending = comic.get('ending', {})
        self.pull = None
        if ending.get('do', 'pullback') == 'pullback':
            at = self.B[-1] + self.vo[-1] + float(ending.get('at', -0.6))   # relative to the end of the last line
            self.pull = (at, at + 1.5)
        self.end = max(t, (self.pull[1] if self.pull else 0) + 0.6) + float(ending.get('hold', 0.8))
        self.frames = int(round(self.end * FPS))
        # panels and their maps
        self.panels = {p['id']: p for p in comic['panels']}
        self.order = [p['id'] for p in comic['panels']]
        self.proj = {}
        for p in comic['panels']:
            src = self.panels[p['copyOf']] if p.get('copyOf') else p
            self.proj[p['id']] = Stage() if src.get('kind') == 'scene' else Proj(src['center'], src['spanDeg'])
        self.layout()
        # events, timed
        self.events = []
        for i, beat in enumerate(beats):
            cam = beat.get('camera', {})
            panel = cam.get('panel') or (self.cam_panel(i - 1) if i else self.order[0])
            for k, ev in enumerate(beat.get('events', [])):
                e = dict(ev)
                e['panel'] = e.get('panel', panel)
                e['t'] = self.B[i] + float(e.get('at', 0))
                if 'until' in e:
                    e['t_end'] = self.B[i] + float(e['until'])
                e['seed'] = 100 + i * 20 + k
                e['beat'] = i
                self.events.append(e)
        if brief.get('genre') == 'longform':
            self.leave_panels(beats)
        skipped = sorted({rig_key(e) or '?' for e in self.events if e['do'] == 'puppet' and rig_key(e) not in self.rigs})
        if skipped:
            print(f'[comic-history] no puppet rig for {", ".join(skipped)}: its puppet events are left out', file=sys.stderr)
        self.events = [e for e in self.events if e['do'] != 'puppet' or rig_key(e) in self.rigs]
        self.events.sort(key=lambda e: e['t'])
        self.by_id = {e['id']: e for e in self.events if 'id' in e}
        for e in self.events:
            if e['do'] == 'tear':
                self.by_id[e['target']]['torn'] = e
        self.enter = {}
        self.camera_plan()
        self.captions = self.caption_times(chunks)
        self.hook = self.hook_plan()
        self.region = region

    def leave_panels(self, beats):
        """Long form goes back to the same scene many times (the farm, the
        Wheatbelt map): a puppet put on a panel without its own 'until' is
        taken off when the film cuts away from that panel, so a later visit
        starts clean instead of with every earlier puppet still standing.
        Only puppets: for routes, arrows and stamps 't_end' is the length of
        their animation, not when they leave."""
        panels = [self.cam_panel(i) for i in range(len(beats))]
        for e in self.events:
            if 't_end' in e or e['do'] != 'puppet':
                continue
            nxt = next((j for j in range(e['beat'] + 1, len(beats)) if panels[j] != e['panel']), None)
            if nxt is not None:
                e['t_end'] = self.B[nxt]

    def cam_panel(self, i):
        for j in range(i, -1, -1):
            p = self.brief['beats'][j].get('camera', {}).get('panel')
            if p:
                return p
        return self.order[0]

    # -------------------------------------------------------------- page
    def layout(self):
        M, G = round(170 * S), round(70 * S)
        cols = 2 if len(self.order) > 1 else 1
        rows = math.ceil(len(self.order) / cols)
        self.P = {}
        for n, pid in enumerate(self.order):
            r, c = divmod(n, cols)
            self.P[pid] = (M + c * (PW + G), M + r * (PH + G))
        self.PAGE = (M - round(64 * S), M - round(64 * S), M + cols * PW + (cols - 1) * G + round(64 * S),
                     M + rows * PH + (rows - 1) * G + round(130 * S))
        self.TW, self.TH = self.PAGE[2] + M - round(40 * S), self.PAGE[3] + M - round(40 * S)
        self.page_view = ((self.PAGE[0] + self.PAGE[2]) / 2, (self.PAGE[1] + self.PAGE[3]) / 2,
                          max(self.PAGE[3] - self.PAGE[1], (self.PAGE[2] - self.PAGE[0]) * H / W) * 1.05)

    def panel_view(self, pid, zoom=1.0, focus=(0.5, 0.5)):
        x0, y0 = self.P[pid]
        h = PH / zoom
        w = h * W / H
        return (x0 + min(max(PW * focus[0], w / 2), PW - w / 2), y0 + min(max(PH * focus[1], h / 2), PH - h / 2), h)

    def first_enter(self):
        """A Short opens inside its first panel with a punch-in; long form keeps the page."""
        return 'punch' if FORMAT == 'short' else 'page'

    def hook_plan(self):
        """The hook card on frame 0 (comic.hook: {"text", "sub", "until"}, a string, or false).
        Without one, a Short uses the hook's first sentence when it is short, else the first
        thumbnail text, else the title."""
        hook = self.brief['comic'].get('hook')
        if hook is False or (hook is None and FORMAT != 'short'):
            return None
        if isinstance(hook, str):
            hook = {'text': hook}
        hook = dict(hook or {})
        if not hook.get('text'):
            first = re.split(r'(?<=[.!?])\s+', (self.brief['beats'][0].get('narration') or '').strip())[0]
            thumbs = (self.brief.get('publish') or {}).get('thumbnails') or []
            if first and len(first.split()) <= HOOK_MAX_WORDS:
                hook['text'] = first
            elif thumbs and thumbs[0].get('text'):
                hook['text'] = thumbs[0]['text']
            else:
                hook['text'] = self.brief.get('title', '')
        if not hook['text'].strip():
            return None
        if 'until' in hook:
            until = float(hook['until'])
        else:                                     # leave before the first big card of the hook beat lands
            big = [e['t'] for e in self.events if e['beat'] == 0 and e['do'] in ('number', 'title', 'stamp')]
            until = min([1.8] + [t - 0.1 for t in big])
        hook['until'] = max(1.0, until)
        return hook

    def camera_plan(self):
        """Per beat: a page move into the beat's panel, then a slow push or drift inside it."""
        plan = []
        prev_end = None
        prev_panel = None
        for i, beat in enumerate(self.brief['beats']):
            cam = beat.get('camera', {})
            pid = cam.get('panel') or prev_panel or self.order[0]
            zoom = cam.get('zoom', [1, 1])
            focus = cam.get('focus', [[0.5, 0.5], [0.5, 0.5]])
            if focus and not isinstance(focus[0], (list, tuple)):
                focus = [focus, focus]
            start_v = self.panel_view(pid, zoom[0], focus[0])
            end_v = self.panel_view(pid, zoom[1], focus[1])
            enter = cam.get('enter', self.first_enter() if i == 0 else ('stay' if pid == prev_panel else 'slide'))
            if pid != prev_panel and pid not in self.enter:
                self.enter[pid] = self.seg[i]
            plan.append({'panel': pid, 'enter': enter, 'from': prev_end, 'start': start_v, 'end': end_v,
                         't0': self.seg[i], 't1': self.seg[i + 1] if i + 1 < len(self.seg) else self.end})
            prev_end, prev_panel = end_v, pid
        self.plan = plan

    def cut_shots(self):
        """camera.shots of a beat (shots.py): several shot sizes and moves inside its panel."""
        for i, (beat, step) in enumerate(zip(self.brief['beats'], self.plan)):
            if i:
                step['from'] = self.plan[i - 1]['end']
            listed = (beat.get('camera') or {}).get('shots')
            pid = step['panel']
            if not listed or (self.panels[self.panels[pid].get('copyOf') or pid].get('kind') != 'scene'):
                continue
            listed = sorted(listed, key=lambda s: float(s.get('at', 0)))
            starts = [step['t0']] + [max(step['t0'], min(step['t1'] - 0.3, self.B[i] + float(s.get('at', 0)))) for s in listed[1:]]
            out = []
            for spec, t0, t1 in zip(listed, starts, starts[1:] + [step['t1']]):
                start, end, roll = self.frame_shot(spec, pid, t0, t1)
                x0, y0 = self.P[pid]
                out.append({'t0': t0, 't1': t1, 'roll': roll, 'start': (x0 + start[0], y0 + start[1], start[2]),
                            'end': (x0 + end[0], y0 + end[1], end[2])})
            step['shots'] = out
            for e in self.events:                   # the year tag is the viewer's, not the panel's: cuts never crop it
                if e['do'] == 'tag' and e['panel'] == pid and 'sprite' in e:
                    e['screen'] = (e['xy'][0] * W / PW, e['xy'][1] * H / PH)
            for s in out[1:]:                       # a cut clears the cards that were leaving: none flies across the new frame
                for e in self.events:
                    if e['panel'] == pid and 'sprite' in e and e.get('t_end') is not None and e['t_end'] <= s['t0'] + 0.05 < e['t_end'] + 0.6:
                        e['leave_by'] = min(e.get('leave_by', 1e9), s['t0'] - 1 / 12)
            step['start'], step['end'] = out[0]['start'], out[-1]['end']

    def frame_shot(self, spec, pid, t0, t1):
        """Panel-pixel views for one shot: who it is on, and which cards are up while it runs."""
        size = spec.get('size', 'wide')
        people = [e for e in self.events if e['do'] == 'puppet' and e['panel'] == pid and 'puppet' in e
                  and e['t'] < t1 and e.get('t_end', self.end) > t0]

        def where(e, t):
            here = e['xy']
            for m0, dur, a, b in e['moves']:
                if t >= m0:
                    u = min(1.0, (t - m0) / dur)
                    here = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            return here

        def boxes(e, part):                       # everywhere the puppet is while the shot runs
            h = e['puppet'].height
            seen = [where(e, t0 + (t1 - t0) * u) for u in (0.15, 0.5, 0.9)]
            seen = [p for p in seen if 0 <= p[0] <= PW] or seen[-1:]
            return shots.union([shots.body(x, y, h, part) for x, y in seen])

        cards = []
        for e in self.events:
            if e['do'] in ('number', 'stamp', 'title', 'prop', 'counter', 'bubble', 'slip') and e['panel'] == pid and 'sprite' in e \
                    and e['t'] < t1 - 0.1 and e.get('t_end', self.end) > t0 + 0.2:
                if 'body' in e:
                    x, y, w, h = e['body']
                else:
                    (x, y), w, h = e['xy'], e['sprite'].width, e['sprite'].height
                cards.append((x, y, x + w, y + h))
        named = {e.get('who'): e for e in people}
        one = named.get(spec.get('on'))
        part = 'close' if size in ('close', 'detail') else size
        extra = [e for e in self.events if e['panel'] == pid and e['do'] == {'geese': 'geese', 'fire': 'blaze'}.get(spec.get('on'))]
        if extra:
            fx, fy = self.proj[pid](extra[0]['where'])
            half = 0.3 if spec['on'] == 'geese' else 0.14
            subject, heads = (fx - PW * half, fy - PH * 0.1, fx + PW * half, fy + PH * 0.03), []
        elif one:
            subject, heads = boxes(one, part), [boxes(one, 'head')]
        elif people:
            subject = shots.union([boxes(e, 'medium' if size != 'wide' else 'wide') for e in people])
            heads = [boxes(e, 'head') for e in people]
        else:
            subject, heads = (0, 0, PW, PH), []
        other = None
        if spec.get('move') == 'tilt' and one:
            other = (boxes(one, 'legs'), [])
        elif spec.get('move') == 'pan' and named.get(spec.get('to')):
            to = named[spec['to']]
            other = (boxes(to, part), [boxes(to, 'head')])
        top = 0.3 if self.hook and t0 < self.hook['until'] else shots.SAFE[1]    # the hook card owns the top
        others = [boxes(e, 'head') for e in people if e is not one] if one else []
        return shots.views(spec, subject, heads, cards, PW, PH, W / H, top, other, others)

    def shot_at(self, step, t):
        return next((s for s in reversed(step['shots']) if t >= s['t0']), step['shots'][0])

    def roll(self, t):
        if self.pull and t >= self.pull[0]:
            return 0.0
        step = next(p for p in reversed(self.plan) if t >= p['t0'] or p is self.plan[0])
        if 'shots' not in step:
            return 0.0
        return self.shot_at(step, t)['roll']

    def camera(self, t):
        if self.pull and t >= self.pull[0]:
            last = self.plan[-1]
            return self.lerp(self.view_in(last, self.pull[0]), self.page_view, ease((t - self.pull[0]) / (self.pull[1] - self.pull[0])))
        step = next(p for p in reversed(self.plan) if t >= p['t0'] or p is self.plan[0])
        return self.view_in(step, t)

    def view_in(self, step, t):
        dur = {'page': 1.2, 'slide': 0.55, 'drop': 0.7, 'whip': 0.35, 'punch': PUNCH, 'cut': 0.0, 'stay': 0.0}[step['enter']]
        k = t - step['t0']
        if step['enter'] == 'punch':
            if k < dur:                           # starts tighter and snaps back out: motion from frame 0
                s0 = step['start']
                u = 1 - (1 - max(0.0, k) / dur) ** 3
                return self.lerp((s0[0], s0[1], s0[2] / PUNCH_ZOOM), s0, u)
        elif step['enter'] == 'page':
            if k < 0.3:
                return self.page_view
            if k < dur:
                return self.lerp(self.page_view, step['start'], ease((k - 0.3) / (dur - 0.3)))
        elif dur and k < dur and step['from'] is not None:
            u = (k / dur) if step['enter'] == 'whip' else ease(k / dur)
            return self.lerp(step['from'], step['start'], u)
        if 'shots' in step:                        # hard cuts between shots, each one moving
            shot = self.shot_at(step, t)
            begin = max(shot['t0'], step['t0'] + dur)
            return self.lerp(shot['start'], shot['end'], ease((t - begin) / max(0.001, shot['t1'] - begin)))
        inner = max(0.001, step['t1'] - step['t0'] - dur)
        return self.lerp(step['start'], step['end'], ease((k - dur) / inner))

    @staticmethod
    def lerp(a, b, u):
        return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] * (b[2] / a[2]) ** u)

    def whip_amount(self, t):
        for step in self.plan:
            if step['enter'] == 'whip' and step['t0'] <= t < step['t0'] + 0.35:
                return 1 - abs((t - step['t0']) / 0.35 - 0.5) * 2, step
        return 0, None

    def caption_times(self, chunks):
        out = []
        for i, lines in enumerate(chunks):
            words = [len(c.split()) for c in lines]
            total = sum(words) or 1
            t = self.B[i]
            for c, n in zip(lines, words):
                d = self.vo[i] * n / total
                out.append([t, t + d, c])
                t += d
        if out:                                   # the first line is on screen (and in the .srt) from frame 0
            out[0][0] = 0.0
        for k in range(len(out)):
            nxt = out[k + 1][0] if k + 1 < len(out) else self.end
            if nxt - out[k][1] < 0.8:
                out[k][1] = nxt
            else:
                out[k][1] += 0.3
        return out

    def shakes(self):
        out = []
        for e in self.events:
            amp = e.get('shake', SLAP_SHAKE.get(e['do'], 0))
            if e.get('big'):
                amp = max(amp, 13)
            if amp:
                out.append((e['t'], amp))
        if self.plan and self.plan[0]['enter'] == 'punch':
            out.append((0.0, 10))                 # the opening hit lands on frame 0
        return out

    # -------------------------------------------------------------- assets
    def build(self):
        self.statics = {}
        for n, pid in enumerate(self.order):
            p = self.panels[pid]
            if p.get('copyOf'):
                continue
            proj = self.proj[pid]
            kind = p.get('kind', 'atlas')
            if kind == 'scene':
                self.statics[pid] = build_scene(p, proj, 20 + n + look_offset(self.brief), self.brief.get('_dir'), self.brief['comic'])
            else:
                self.statics[pid] = build_atlas(p, proj, self.region, 20 + n) if kind == 'atlas' else build_field(p, proj, 20 + n)
        for pid in self.order:
            p = self.panels[pid]
            if p.get('copyOf'):
                self.statics[pid] = self.statics[p['copyOf']]
        slots = {}
        for e in self.events:
            proj = self.proj[e['panel']]
            kind = e['do']
            if kind == 'tag':
                e['sprite'] = year_tag(e['text'], e['seed'])
                slots[e['panel']] = [e['sprite'].height]
                e['xy'] = (130 * S, 190 * S)          # inside the view when the camera is pushed in
            elif kind == 'slip':
                e['sprite'] = slip(e['text'], e['seed'])
                stack = slots.setdefault(e['panel'], [])
                y = 100 * S + sum(h + 20 * S for h in stack)
                stack.append(e['sprite'].height)
                e['xy'] = (80 * S, y)
            elif kind == 'number':
                e['sprite'] = big_number(e['text'], e.get('sub'), e['seed'], e.get('compare'))
                x, y = proj(e['where'])
                e['xy'] = (x - e['sprite'].width / 2, y - e['sprite'].height / 2)
            elif kind == 'pin':
                e['sprite'], anchor = pin_sprite(e['text'].upper(), e['seed'], e.get('label') == 'left')
                x, y = proj(e['where'])
                e['xy'] = (x - anchor[0], y - anchor[1])
                e['pinned'] = (x, y)
            elif kind == 'stamp':
                e['sprite'] = stamp_sprite(e['text'].upper(), e.get('size', 66), bool(e.get('light')))
                x, y = proj(e['where'])
                e['xy'] = (x - e['sprite'].width / 2, y - e['sprite'].height / 2)
            elif kind == 'prop':                      # a close-up object dropped on the panel
                colour = side_colour(e['side']) if e.get('side') else None
                e['sprite'] = histprops.object_card(e['object'], e.get('text', ''), float(e.get('size', 420)) * S, e['seed'], colour)
                x, y = proj(e.get('where', [0.5, 0.45]))
                e['xy'] = (x - e['sprite'].width / 2, y - e['sprite'].height / 2)
            elif kind == 'counter':                   # a big number that ticks from "from" to "to" over "count" seconds
                a, b = float(e['from']), float(e['to'])
                n = int(min(40, abs(b - a) + 1)) if float(a).is_integer() and float(b).is_integer() else 30
                fmt = e.get('format', '{:,.0f}')
                e['sprites'] = [big_number(e.get('prefix', '') + fmt.format(a + (b - a) * k / max(1, n - 1)) + e.get('suffix', ''),
                                           e.get('sub'), e['seed'], e.get('compare')) for k in range(n)]
                e['sprite'] = e['sprites'][-1]
                x, y = proj(e.get('where', [0.5, 0.45]))
                e['xy'] = (x - e['sprite'].width / 2, y - e['sprite'].height / 2)
            elif kind == 'title':
                e['sprite'] = title_card(e['text'], e.get('sub'), e['seed'])
                e['xy'] = (PW / 2 - e['sprite'].width / 2, PH * e.get('y', 0.735) - e['sprite'].height / 2)
            elif kind in ('patch', 'band', 'arrow', 'blot'):
                poly = self.shape(e, proj)
                colour = BLOTS.get(e.get('colour', 'mud'), BLOTS['mud']) if kind == 'blot' else side_colour(e.get('side'))
                if kind == 'patch' or kind == 'band':
                    colour = lighter(colour, 0.12)              # a new patch: one step off the printed colour
                elif kind == 'arrow':
                    colour = deeper(colour, float(e.get('deeper', 0.05)))
                label_at = None
                if kind == 'band':                  # a band's label sits on the band, half way along
                    mid = polyline_partial(smooth([proj(p) for p in e['path']], 8), 0.5)[-1]
                    label_at = mid
                e['sprite'], e['xy'] = patch_sprite(poly, colour, e['seed'], e.get('label'), e.get('labelSize', 34 if kind != 'arrow' else 26),
                                                    dash=kind != 'blot', label_at=label_at)
            elif kind == 'cut':
                e['poly'] = [proj(p) for p in e['poly']]
            elif kind == 'route':
                e['pts'] = smooth([proj(p) for p in e['path']], 8)
            elif kind == 'puppet':
                self.rig_puppet(e, proj)
        for e in self.events:
            if e['do'] == 'bubble':
                self.place_bubble(e, self.proj[e['panel']])
            elif e['do'] == 'stack':
                self.build_stack(e, self.proj[e['panel']])
        for e in self.events:
            if e['do'] == 'tear':
                target = self.by_id[e['target']]
                e['pieces'] = tear_pieces(target['sprite'], int(e.get('pieces', 3)), e['seed'], e.get('across', False))
        self.scissors = {k: scissors_sprite(k) for k in (4, 22)}
        self.clear_heads()
        self.keep_safe()
        self.cut_shots()                          # after the cards have their places: frames are built round them
        for e in self.events:                         # counters keep their centre while the number widens
            if e['do'] == 'counter':
                e['centre'] = (e['xy'][0] + e['sprite'].width / 2, e['xy'][1] + e['sprite'].height / 2)
        self.world = self.build_world()

    SAFE_KINDS = ('number', 'stamp', 'title', 'prop', 'counter')

    def clear_heads(self):
        """A puppet stood further up the ground (above_caption) can reach a card that used to hang clear of it:
        lift that card just over the head or the bubble, if there is free wall above."""
        gap = 18 * S
        def span(e):
            return e['t'], e.get('t_end', self.end)

        def together(a, b):
            return a['panel'] == b['panel'] and max(span(a)[0], span(b)[0]) < min(span(a)[1], span(b)[1]) + 0.8   # still flying in or out

        def box(e):
            return e['xy'][0], e['xy'][1], e['xy'][0] + e['sprite'].width, e['xy'][1] + e['sprite'].height

        def hit(a, b):
            return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap
        solid = []
        for e in self.events:
            if e['do'] == 'bubble' and 'sprite' in e:
                solid.append((e, box(e)))
            elif e['do'] == 'puppet' and e.get('lifted'):
                (x, y), h = e['xy'], e['puppet'].height
                solid.append((e, (x - h * 0.2, y - h * 1.04, x + h * 0.2, y - h * 0.6)))
        cards = [e for e in self.events if e['do'] in ('prop', 'number', 'counter', 'stamp') and 'sprite' in e]
        for c in cards:
            b = box(c)
            tops = [q[1] for e, q in solid if together(c, e) and hit(b, q) and q[1] > b[1]]
            if not tops:
                continue
            y = min(tops) - gap - c['sprite'].height
            moved = (b[0], y, b[2], y + c['sprite'].height)
            others = [e for e in self.events if e is not c and e['do'] in ('prop', 'number', 'counter', 'stamp', 'tag', 'slip', 'title') and 'sprite' in e]
            if y >= PH * 0.09 and not any(together(c, e) and hit(moved, box(e)) and not hit(b, box(e)) for e in others):
                c['xy'] = (c['xy'][0], y)
                c['nudged'] = True

    def in_rail(self, e, right, rail):
        """Does the card run under the right button rail while it is read?"""
        x0, y0 = self.P[e['panel']]
        for ts in (e['t'] + 0.5, e['t'] + 1.5, e['t'] + 2.5):
            ts = min(ts, self.end - 0.05)
            if self.pull and ts >= self.pull[0]:
                continue
            cx, cy, h = self.camera(ts)
            w = h * W / H
            k = W / w
            bx = (x0 + e['xy'][0] - (cx - w / 2)) * k
            by = (y0 + e['xy'][1] - (cy - h / 2)) * k
            bw, bh = e['sprite'].width * k, e['sprite'].height * k
            if bx < W and bx + bw > W * right and by + bh > H * rail[0] and by < H * rail[1]:
                return True
        return False     # free cards: a small nudge keeps their meaning

    def keep_safe(self, rules=None):
        """Nudge free cards (numbers, stamps, the end title) so that, while they are read, they sit above
        the bottom zone and left of the button rail (shotcraft/retention-rules.json safeZone). Pins stay
        on their places; the layout report flags them instead."""
        if rules is None:
            rules = json.load(open(RULES_PATH)) if os.path.exists(RULES_PATH) else {}
        zone = safe_zone(rules)
        bottom, right = zone.get('bottom', 0.8), zone.get('right', 0.88)
        rail = zone.get('rightRail', [0.45, 0.85])
        top, margin = 0.13, 24                        # under the colour key; off the screen edge
        bottom = min(bottom, CAPTION_Y - CAPTION_CLEAR)  # cards stay clear of the caption box too
        if self.brief['comic'].get('safeZone') is False:
            return
        for e in self.events:
            if e['do'] == 'pin' and 'label' not in e and self.in_rail(e, right, rail):
                e['sprite'], anchor = pin_sprite(e['text'].upper(), e['seed'], True)
                e['xy'] = (e['pinned'][0] - anchor[0], e['pinned'][1] - anchor[1])
                e['flipped'] = True
        for e in self.events:
            if e['do'] not in self.SAFE_KINDS or 'sprite' not in e:
                continue
            x0, y0 = self.P[e['panel']]
            ex, ey = e['xy']
            dxp = dyp = 0.0                           # the nudge, in panel px
            for ts in (e['t'] + 0.5, e['t'] + 1.5, e['t'] + 2.5):
                ts = min(ts, self.end - 0.05)
                beat = e.get('beat')                  # judged in its own shot: the next beat's camera is elsewhere
                if beat is not None and beat + 1 < len(self.B):
                    ts = min(ts, max(e['t'], self.B[beat + 1] - 0.4))
                if self.pull and ts >= self.pull[0]:
                    ts = max(e['t'], self.pull[0] - 0.1)
                cx, cy, h = self.camera(ts)
                w = h * W / H
                k = W / w
                sw, sh = e['sprite'].width * k, e['sprite'].height * k
                bx, by = (x0 + ex + dxp - (cx - w / 2)) * k, (y0 + ey + dyp - (cy - h / 2)) * k
                if bx + sw < 0 or bx > W or by + sh < 0 or by > H:
                    continue
                dx = dy = 0.0
                if by + sh > H * bottom - 6:
                    dy = H * bottom - 6 - (by + sh)
                if by + dy < H * top:
                    dy = H * top - by
                if bx + sw > W * right - 6 and by + dy + sh > H * rail[0] and by + dy < H * rail[1]:
                    dx = W * right - 6 - (bx + sw)
                if bx + dx < margin:
                    dx = margin - bx
                dxp += dx / k
                dyp += dy / k
            if dxp or dyp:
                dx, dy = dxp, dyp
                k = 1
                nx = min(max(ex + dx / k, 0), PW - e['sprite'].width)
                ny = min(max(ey + dy / k, 0), PH - e['sprite'].height)
                e['xy'] = (nx, ny)
                e['nudged'] = [round(dx), round(dy)]

    def speaker(self, e):
        """The puppet a bubble belongs to: the latest one of that side (or cast member) on the panel."""
        want = e.get('who') or e.get('side')
        best = None
        for q in self.events:
            if q['do'] != 'puppet' or q['panel'] != e['panel'] or 'puppet' not in q:
                continue
            if want is not None and want not in (q.get('who'), q.get('side')):
                continue
            if q['t'] - 0.9 <= e['t'] and (q.get('t_end') is None or q['t_end'] > e['t']):
                if best is None or q['t'] >= best['t']:
                    best = q
        return best

    def place_bubble(self, e, proj):
        """A speech bubble above its speaker's head (STYLE.md §4: upper half, tail to the mouth).
        Only what a character says; narration stays in the captions."""
        size = float(e.get('size', 60))
        bw, bh = bubble_box(e['text'], size)
        who = self.speaker(e)
        top_limit = PH * 0.15
        if who is not None:
            fx, fy = who['xy']
            h = who['puppet'].height
            head = fy - h                                   # top of the hat
            mouth = (fx, fy - h * 0.74)
            x = fx - bw / 2
            y = head - bh - 30 * S
            if y < top_limit:                               # no room above: beside the head, toward the middle
                y = top_limit
                if y + bh > head + h * 0.08:
                    toward = 1 if fx < PW / 2 else -1
                    x = fx + toward * (h * 0.22) + (0 if toward > 0 else -bw)
        else:
            cx, cy = proj(e.get('where', [0.5, 0.25]))
            x, y, mouth = cx - bw / 2, cy - bh / 2, None
        x = min(max(x, PW * 0.05), PW * 0.86 - bw)
        y = max(y, top_limit)
        e['sprite'], e['xy'] = bubble_sprite(e['text'], (x, y, bw, bh), mouth, size, e['seed'])
        e['body'] = (x, y, bw, bh)

    def build_stack(self, e, proj):
        """Layer on layer (STYLE.md §8): the same piece of land pasted again and again, one slab per
        owner, oldest at the bottom, rising out of the map so the pile itself is the count."""
        poly = [proj(p) for p in e['poly']]
        layers = e.get('layers') or ['A', 'B']
        lift = float(e.get('lift', 26)) * S
        slabs = []
        for k, side in enumerate(layers):
            colour = lighter(side_colour(side), 0.12)
            top, xy = patch_sprite(poly, colour, e['seed'] + k, None, 34, dash=True)
            a = np.asarray(top, np.float32)
            edge = a.copy()
            edge[..., :3] = edge[..., :3] * 0.55 + np.array(INK, np.float32) * 0.2
            slabs.append((top, Image.fromarray(edge.clip(0, 255).astype(np.uint8)), xy))
        e['slabs'] = slabs
        e['lift'] = lift
        every = float(e.get('every', 0.22))
        e['times'] = [round(e['t'] + k * every, 3) for k in range(len(layers))]
        e['sprite'], e['xy'] = slabs[-1][0], slabs[-1][2]

    def draw_stack(self, img, e, t, tp, landed):
        lift = e['lift']
        for k, (top, edge, xy) in enumerate(e['slabs']):
            t_land = e['times'][k]
            if not landed and tp < t_land - 0.45:
                break
            x, y = xy[0], xy[1] - k * lift
            for j in range(int(lift), 0, -max(1, int(3 * S))):   # the slab's thickness, dark paper edge
                img.paste(edge, (int(x), int(y + j)), edge.split()[3])
            if landed or tp >= t_land:
                paste_paper(img, top, (x, y), 0)
            else:
                carried(img, top, (x, y), t, tp, t_land, 420, DIRS['up'], False)

    def above_caption(self, e, fy):
        """On a detailed scene the caption used to sit across the puppet's body: stand it further up the
        ground, feet just above the caption, when the ground there reaches that far (owner 23/12)."""
        panel = self.panels[e['panel']]
        panel = self.panels[panel['copyOf']] if panel.get('copyOf') else panel
        comic = self.brief['comic']
        if e.get('close') or FORMAT != 'short' or panel.get('kind') != 'scene' or not scenery_on(comic):
            return fy
        line = PH * (0.5 + (CAPTION_Y - 0.034 - 0.5) / S)
        horizon = float(panel.get('horizon', 0.78 if panel.get('indoor') else 0.6)) * PH
        shore = max([PH * (float(p.get('at', [0.5, 0])[1]) + 0.012) for p in panel.get('props', []) if p['kind'] == 'sea' and float(p.get('at', [0.5, 0])[1]) * PH < fy] or [0])
        return max(line, horizon + PH * 0.045, shore) if fy > line else fy      # on the bank, never in the water

    def rig_puppet(self, e, proj):
        """A puppet event: feet at 'where', acts over time, hops in at 'at' and out at 'until'."""
        if e.get('close'):                     # a close-up: the puppet fills the panel, feet below the frame
            e.setdefault('size', 1500)
            e.setdefault('where', [0.5, 1.18])
        fx, fy = proj(e['where'])
        stood = fy
        fy = self.above_caption(e, fy)
        e['lifted'] = fy < stood
        e['xy'] = (fx, fy)
        face = e.get('face') or ('right' if fx < PW / 2 else 'left')
        height = float(e.get('size', 380 * (1.3 if self.brief['comic'].get('look') == 'page' else 1.0))) * S
        pup = Puppet(self.rigs[rig_key(e)], height, face)
        e['puppet'] = pup
        root = (fx, fy - pup.leg_len)
        rest = (pup.sign * height * 0.3, -height * 0.1)

        def rel(target):
            if target is None:
                return None
            tx, ty = proj(target)
            return (tx - root[0], ty - root[1])
        acts = [(e['t'], e.get('act', 'stand'), rel(e.get('target')))]
        for a in e.get('then', []):
            acts.append((self.B[e['beat']] + float(a['at']), a.get('act', 'stand'), rel(a.get('target'))))
        e['acts'] = sorted(acts, key=lambda a: a[0])
        e['act_times'] = [round(a[0], 3) for a in e['acts']]
        e['hop'] = e.get('enter', 'hop') == 'hop'
        e['rest'] = rest
        e['travel'] = -pup.sign * PW * 0.45
        e['moves'], at_ = [], (fx, fy)                # "move": [{"at": s, "to": [x, y], "dur": s}] walks or runs there
        for m in e.get('move', []):
            tx, ty = proj(m['to'])
            ty = self.above_caption(e, ty)            # a walk ends clear of the caption, as a standing puppet does
            e['moves'].append((self.B[e['beat']] + float(m['at']), float(m.get('dur', 1.0)), at_, (tx, ty)))
            at_ = (tx, ty)

    _poses = {}

    def draw_puppet(self, img, e, tp):
        enter = e['t'] if e['hop'] else None
        leave = e.get('t_end')
        if tp < e['t'] - (0.8 if e['hop'] else 0) or (leave is not None and tp >= leave + 0.8):
            return
        key = (id(e), tp)
        here, moving = e['xy'], None
        for t0, dur, a, b in e['moves']:
            if tp >= t0:
                u = min(1.0, (tp - t0) / dur)
                here = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                moving = tp - t0 if u < 1 else None
        talk = any(b['do'] == 'bubble' and b['panel'] == e['panel'] and rig_key(b) == rig_key(e)
                   and b['t'] <= tp < min(b['t'] + 1.3, b.get('t_end', 1e9)) for b in self.events)
        if key not in self._poses:
            if len(self._poses) > 48:
                self._poses.clear()
            pose, dx = pose_at(e['acts'], tp, e['puppet'].height, e['rest'], enter, leave, e['travel'], (e['seed'] % 97) / 9.0, talk)
            if moving is not None and not e.get('wings'):    # legs and arms go while the feet travel
                gait = 'run' if any(a[1] == 'run' for a in e['acts'] if a[0] <= tp) else 'walk'
                step = pose_at([(tp - moving, gait, None)], tp, e['puppet'].height, e['rest'])[0]
                pose.update({k: step[k] for k in ('arms', 'legs', 'knees', 'lean', 'lift', 'bob', 'sway') if k in step})
            self._poses[key] = (*e['puppet'].draw(pose), dx, pose.get('lift', 0))
        sprite, feet, dx, lift = self._poses[key]
        height = 0.33 + 0.5 * min(1.0, lift / (0.28 * e['puppet'].height + 1e-6))
        if e.get('wings'):
            flying = moving is not None
            motion.wings(ImageDraw.Draw(img), here[0] + dx, here[1], e['puppet'].height, tp, flying, S)
        paste_paper(img, sprite, (here[0] + dx - feet[0], here[1] - feet[1]), height)

    def draw_passers(self, img, panel, tp):
        """Small people going about their day behind the story, so a street is never empty."""
        feet_y = (float(panel['horizon']) + 0.118) * PH
        haze = tuple(int(v) for v in panel['sky'])
        for i, rig in enumerate(self.passers):
            face = 'right' if i % 2 == 0 else 'left'
            key = (rig, face)
            if key not in self._passer_puppets:
                self._passer_puppets[key] = Puppet(rig, (300 + 26 * (i % 3)) * S, face)
            pup = self._passer_puppets[key]
            speed = 0.042 if face == 'right' else -0.031                 # two each way, spaced, so they do not bunch
            x = (((0.02, 0.34, 0.67, 0.99)[i % 4] + speed * tp) % 1.3 - 0.15) * PW
            pose = pose_at([(0.0, 'walk', None)], tp + 0.37 * i, pup.height, (pup.sign * pup.height * 0.3, -pup.height * 0.1), phase=i * 1.7)[0]
            sprite, feet = pup.draw(pose)
            far = Image.blend(sprite.convert('RGB'), Image.new('RGB', sprite.size, haze), 0.12)   # a little further off
            img.paste(far, (round(x - feet[0]), round(feet_y + 14 * S * (i % 3) - feet[1])), sprite.split()[3])

    def shape(self, e, proj):
        kind = e['do']
        if kind == 'patch':
            return [proj(p) for p in e['poly']]
        if kind == 'band':
            pts = smooth([proj(p) for p in e['path']], 8)
            half = proj.km_px(float(e.get('widthKm', 0.5))) / 2
            top, bot = [], []
            for i, (x, y) in enumerate(pts):
                a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
                L = math.dist(a, b) or 1
                nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
                top.append((x + nx * half, y + ny * half))
                bot.append((x - nx * half, y - ny * half))
            return top + bot[::-1]
        if kind == 'arrow':
            a, b = proj(e['from']), proj(e['to'])
            L = math.dist(a, b) or 1
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, ny = -uy, ux
            w = proj.km_px(float(e.get('widthKm', 0.6))) / 2
            head = min(L * 0.4, w * 2.2)
            neck = (b[0] - ux * head, b[1] - uy * head)
            return [(a[0] + nx * w, a[1] + ny * w), (neck[0] + nx * w, neck[1] + ny * w), (neck[0] + nx * w * 2, neck[1] + ny * w * 2), b,
                    (neck[0] - nx * w * 2, neck[1] - ny * w * 2), (neck[0] - nx * w, neck[1] - ny * w), (a[0] - nx * w, a[1] - ny * w)]
        if kind == 'blot':
            c = proj(e['where'])
            r = proj.km_px(float(e.get('radiusKm', 0.4)))
            rng = np.random.default_rng(e['seed'])
            return [(c[0] + math.cos(k / 18 * math.tau) * r * 1.5 * (1 + 0.28 * math.sin(3 * k / 18 * math.tau + e['seed']) + rng.uniform(-0.12, 0.12)),
                     c[1] + math.sin(k / 18 * math.tau) * r * (1 + 0.28 * math.sin(3 * k / 18 * math.tau + e['seed']) + rng.uniform(-0.12, 0.12)))
                    for k in range(18)]
        raise ValueError(kind)

    def build_world(self):
        world = Image.new('RGB', (self.TW, self.TH), TABLE)
        sh = Image.new('L', (self.TW, self.TH), 0)
        P = self.PAGE
        ImageDraw.Draw(sh).rectangle((P[0] + 16 * S, P[1] + 20 * S, P[2] + 16 * S, P[3] + 20 * S), fill=130)
        world.paste((60, 50, 40), (0, 0), sh.filter(ImageFilter.GaussianBlur(20 * S)))
        world = textured(world, 11)
        world.paste(textured(Image.new('RGB', (P[2] - P[0], P[3] - P[1]), PAPER), 7), P[:2])
        d = ImageDraw.Draw(world)
        for n, pid in enumerate(self.order):     # panels not played yet: pale printed hatching
            x0, y0 = self.P[pid]
            if n == 0:
                continue
            hatch = Image.new('RGB', (PW, PH), (222, 212, 188))
            hd = ImageDraw.Draw(hatch)
            for j in range(0, PW + PH, int(28 * S)):
                hd.line([(j, 0), (j - PH, PH)], fill=(206, 194, 168), width=int(2 * S))
            world.paste(textured(hatch, 30 + n), (x0, y0))
        fw = int(6 * S)
        for pid in self.order:
            x0, y0 = self.P[pid]
            d.rectangle((x0 - fw, y0 - fw, x0 + PW + fw - 1, y0 + PH + fw - 1), outline=INK, width=fw)
        credit = self.brief['comic'].get('credits')
        if credit:
            d.text(((P[0] + P[2]) / 2, P[3] - 58 * S), credit, font=font(NUM_I, 26), fill=INK, anchor='mm')
        return world

    # -------------------------------------------------------------- a panel at time t
    def panel(self, pid, t, tp):
        p = self.panels[pid]
        enter = self.enter.get(pid, 0)
        if pid != self.order[0] and t < enter - 0.01:
            return None
        img = self.statics[pid].copy()
        d = ImageDraw.Draw(img)
        src = p.get('copyOf')
        mine = [e for e in self.events if e['panel'] == pid or (src and e['panel'] == src and e['t'] < enter and e['do'] not in CARD_KINDS - {'number', 'pin'})]
        cards, puppets = [], []
        for e in mine:
            landed = e['panel'] != pid           # copied from the source panel: already lying down
            kind = e['do']
            if kind == 'puppet':
                if not landed:
                    puppets.append(e)
                continue
            if kind in CARD_KINDS:
                if 'screen' not in e:            # a screen tag is drawn over the finished frame instead
                    cards.append((e, landed))
                continue
            if kind == 'route':
                u = 1.0 if landed else ease((tp - e['t']) / max(0.1, e.get('t_end', e['t'] + 1.5) - e['t']))
                if u <= 0:
                    continue
                pts = polyline_partial(e['pts'], u)
                if len(pts) < 2:
                    continue
                if e.get('style', 'march') == 'trail':
                    dashed(d, pts, 16 * S, 10 * S, INK, int(4 * S))
                    if u >= 1:
                        arrowhead(d, pts[-2], pts[-1], 18 * S, INK)
                else:
                    col = lighter(side_colour(e.get('side')), 0.25)
                    d.line(pts, fill=INK, width=int(20 * S), joint='curve')
                    d.line(pts, fill=col, width=int(13 * S), joint='curve')
                    arrowhead(d, pts[-2], pts[-1], 30 * S, col)
            elif kind in ('patch', 'band', 'arrow', 'blot'):
                torn = e.get('torn')
                if torn and (landed and torn['t'] < enter or tp >= torn['t']):
                    self.draw_torn(img, e, torn, t, tp, landed and torn['t'] < enter)
                    continue
                if kind == 'arrow' and e.get('advance') and not landed:
                    u = ease((tp - e['t']) / max(0.1, e.get('t_end', e['t'] + 1) - e['t']))
                    a, b = self.proj[pid](e['from']), self.proj[pid](e['to'])
                    back = 0.45 * (1 - u)
                    if tp >= e['t'] - 0.3:
                        paste_paper(img, e['sprite'], (e['xy'][0] - (b[0] - a[0]) * back, e['xy'][1] - (b[1] - a[1]) * back), 0.08 if u < 1 else 0)
                    continue
                direction = DIRS.get(e.get('from_dir', 'down' if kind == 'arrow' else 'up'), DIRS['up'])
                carried(img, e['sprite'], e['xy'], t, tp, e['t'], 900 if e.get('big') else 500, direction, landed)
            elif kind == 'cut':
                self.draw_cut(img, d, e, t, tp, landed)
            elif kind == 'stack':
                self.draw_stack(img, e, t, tp, landed)
            elif kind == 'rain' and not landed and e['t'] <= tp <= e.get('t_end', e['t'] + 2):
                (snowfall if self.brief['comic'].get('setting', {}).get('weather') == 'snow' and scenery_on(self.brief['comic']) else rain)(d, tp, e['seed'])
        if self.passers and flatcast.is_street(p) and not any(e['do'] in flatcast.STREET_LIQUID for e in mine):
            self.draw_passers(img, p, tp)
        for e in mine:                           # fire in the houses burns behind the people
            if e['do'] in motion.BEHIND and e['t'] <= tp < e.get('t_end', 1e9):
                motion.draw(ImageDraw.Draw(img), e, tp - e['t'], (PW, PH), S)
        for e in puppets:                        # puppets stand on the map, under the cards
            self.draw_puppet(img, e, tp)
        for e in mine:
            if e['do'] in motion.KINDS and e['do'] not in motion.BEHIND and e['t'] <= tp < e.get('t_end', 1e9):
                motion.draw(ImageDraw.Draw(img), e, tp - e['t'], (PW, PH), S)
        for e, landed in cards:
            kind = e['do']
            if kind == 'counter':
                u = 1.0 if landed else counter_progress(tp - e['t'], e.get('count'))
                spr = e['sprites'][round(ease(u) * (len(e['sprites']) - 1))]
                e = dict(e, sprite=spr, xy=(e['centre'][0] - spr.width / 2, e['centre'][1] - spr.height / 2))
            end = e.get('t_end')
            if end is not None and tp >= end:
                # 'until': the card is lifted off the way it came, then gone
                taken = any(o is not e and o['do'] in ('stamp', 'number', 'counter', 'title') and end - 0.05 <= o['t'] <= tp for o, _ in cards)
                if tp < end + 0.6 and not landed and kind != 'bubble' and not taken and tp < e.get('leave_by', 1e9):      # a bubble just goes; so does a card whose place is taken
                    carried(img, e['sprite'], e['xy'], t, e['t'] - (tp - end), e['t'], 650, DIRS['up'], False)
                continue
            if kind == 'bubble':
                if landed or tp < e['t']:
                    continue
                u = min(1.0, (tp - e['t']) / 0.18)
                s_ = 0.55 + 0.45 * u + spring(tp - e['t'] - 0.18, 0.06) if u >= 1 else 0.55 + 0.45 * ease(u)
                spr = e['sprite'] if abs(s_ - 1) < 0.01 else e['sprite'].resize((max(1, int(e['sprite'].width * s_)), max(1, int(e['sprite'].height * s_))), Image.BICUBIC)
                bx, by, bw, bh = e['body']
                cx, cy = bx + bw / 2, by + bh / 2          # grows from the body's centre
                ox, oy = e['xy']
                px, py = cx - (cx - ox) * s_, cy - (cy - oy) * s_
                paste_paper(img, spr, (px, py), 0.12)
                continue
            if kind == 'stamp' and not landed:
                if tp >= e['t'] - 0.2:
                    s = 1 + 0.25 * drop_state(tp, e['t'], 0.2)
                    spr = e['sprite'] if s == 1 else e['sprite'].resize((int(e['sprite'].width * s), int(e['sprite'].height * s)), Image.BICUBIC)
                    cx, cy = e['xy'][0] + e['sprite'].width / 2, e['xy'][1] + e['sprite'].height / 2
                    img.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)), spr)
            elif kind == 'stamp':
                img.paste(e['sprite'], (int(e['xy'][0]), int(e['xy'][1])), e['sprite'])
            elif kind in ('tag', 'slip') and landed:
                continue
            else:
                carried(img, e['sprite'], e['xy'], t, tp, e['t'], 650 if kind != 'tag' else 400, DIRS['up'], landed)
        return grade_dark(img) if p.get('dark') else img

    def draw_cut(self, img, d, e, t, tp, landed):
        poly = e['poly'] + e['poly'][:1]
        if not landed and tp < e['t']:
            return
        t_end = e.get('t_end', e['t'] + 1.2)
        u = 1.0 if landed else ease((tp - e['t'] - 0.25) / max(0.1, t_end - e['t'] - 0.25))
        if u >= 1:                                # the cut land greys and hatches
            m = Image.new('L', (PW, PH), 0)
            ImageDraw.Draw(m).polygon(e['poly'], fill=255)
            img.paste((178, 172, 160), (0, 0), m)
            xs = [q[0] for q in e['poly']]
            ys = [q[1] for q in e['poly']]
            hatch = Image.new('L', (PW, PH), 0)
            hd = ImageDraw.Draw(hatch)
            span = max(ys) - min(ys)
            for k in range(int(min(xs) - span), int(max(xs)), int(14 * S)):
                hd.line([(k, max(ys)), (k + span, min(ys))], fill=255, width=1)
            img.paste(INK, (0, 0), Image.fromarray(np.minimum(np.asarray(hatch), np.asarray(m))))
        dashed(d, poly, 14 * S, 9 * S, INK, int(3 * S))
        if not landed and 0 < u < 1:
            d.line(polyline_partial(poly, u), fill=PAPER, width=int(2 * S))
        if not landed and e['t'] <= tp <= t_end + 0.3:     # scissors along the dotted line, on twos
            pts = polyline_partial(poly, max(u, 0.001))
            x, y = pts[-1]
            a = pts[-2] if len(pts) > 1 else poly[1]
            ang = math.degrees(math.atan2(y - a[1], x - a[0])) if len(pts) > 1 else 0
            sc = self.scissors[4 if int(tp * 12) % 2 else 22].rotate(-ang, resample=Image.BICUBIC)
            paste_paper(img, sc, None, 0.45, centre=(x, y))

    def draw_torn(self, img, e, torn, t, tp, done):
        k = 10.0 if done else tp - torn['t']
        dx, dy = torn.get('dir', [0, 1])
        dist = float(torn.get('distance', 320)) * S
        keep = int(torn.get('keep', 0))          # pieces that stay where they were (the rear)
        n = len(torn['pieces'])
        for i, (spr, (cx, cy)) in enumerate(torn['pieces']):
            if i < keep:
                paste_paper(img, spr, e['xy'], 0)
                continue
            kk = max(0.0, k - (i - keep) * 0.12)
            fly = ease(kk / 0.8)
            hgt = max(0.0, 1 - abs(kk - 0.4) / 0.4) if kk < 0.8 else 0
            spread = (i - (n - 1) / 2) * 60 * S * fly
            centre = (e['xy'][0] + cx + dx * dist * fly + spread * abs(dy), e['xy'][1] + cy + dy * dist * fly + spread * abs(dx))
            ang = (i - (n - 1) / 2) * 9 * fly
            sx, sy = spr.width / 2 - cx, spr.height / 2 - cy
            paste_paper(img, spr, None, hgt, 1 + 0.06 * hgt, ang, centre=(centre[0] + sx, centre[1] + sy))

    # -------------------------------------------------------------- a frame
    def render(self, i, frames_dir):
        t = i / FPS
        tp = math.floor(t * 12) / 12             # paper on twos
        cx, cy, h = self.camera(t)
        for at, amp in self.SHAKES:
            if at <= t <= at + 0.32:
                k = (1 - (t - at) / 0.32) ** 2
                cx += amp * S * k * math.sin(91 * (t - at))
                cy += amp * S * k * math.cos(67 * (t - at))
        w = h * W / H
        roll = self.roll(t)
        k = shots.roll_scale(roll, W, H) if roll else 1.0
        box = (cx - w * k / 2, cy - h * k / 2, cx + w * k / 2, cy + h * k / 2)
        ib = (int(math.floor(box[0])) - 2, int(math.floor(box[1])) - 2, int(math.ceil(box[2])) + 2, int(math.ceil(box[3])) + 2)
        frame = self.world.crop(ib)
        for pid in self.order:
            x0, y0 = self.P[pid]
            if x0 > ib[2] or x0 + PW < ib[0] or y0 > ib[3] or y0 + PH < ib[1]:
                continue
            img = self.panel(pid, t, tp)
            if img is not None:
                frame.paste(img, (x0 - ib[0], y0 - ib[1]))
        out = frame.resize((round(W * k), round(H * k)), Image.LANCZOS, box=(box[0] - ib[0], box[1] - ib[1], box[2] - ib[0], box[3] - ib[1]))
        if roll:                                  # a tilted camera: turn the wider crop, keep the middle
            left, upper = (out.width - W) // 2, (out.height - H) // 2
            out = out.rotate(roll, Image.BICUBIC).crop((left, upper, left + W, upper + H))
        amount, _ = self.whip_amount(t)
        if amount > 0.05:                         # speed lines across a gutter
            d = ImageDraw.Draw(out)
            rng = np.random.default_rng(int(t * 12))
            for _ in range(int(40 * amount)):
                y = rng.uniform(0, H)
                x = rng.uniform(-200, W)
                d.line([(x, y), (x + rng.uniform(200, 600) * amount, y)], fill=INK, width=int(rng.uniform(2, 5)))
        self.screen_tags(out, t)
        self.legend(out, t)
        self.hook_card(out, t)
        self.caption(out, t)
        # written under another name first: a stopped run leaves no half frame for --missing to keep
        path = os.path.join(frames_dir, f'frame-{i + 1:05d}.png')
        out.save(path + '.part', format='PNG', compress_level=1)
        os.replace(path + '.part', path)
        return i

    def screen_tags(self, out, t):
        for e in self.events:
            if 'screen' in e and e['t'] <= t < e.get('t_end', e['t'] + 3.3):
                k = W / PW
                sprite = e['sprite'].resize((round(e['sprite'].width * k), round(e['sprite'].height * k)), Image.LANCZOS)
                out.paste(sprite, (round(e['screen'][0]), round(e['screen'][1])), sprite)

    _caps = {}

    def caption(self, out, t):
        """Narration in a pale-yellow caption box, ink border, low centre above the button zone, one line."""
        for a, b, text in self.captions:
            if a <= t < b:
                if text not in self._caps:
                    size = CAPTION_SIZE
                    f = ImageFont.truetype(os.path.join(FONTS, NUM_B), size)
                    tw = ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f)
                    while tw + 72 > W * 0.86 and size > 40:      # one line, never wider than the safe width
                        size -= 2
                        f = ImageFont.truetype(os.path.join(FONTS, NUM_B), size)
                        tw = ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f)
                    bh = int(size * 1.9)
                    img = Image.new('RGB', (int(tw + 72), bh), CARD)
                    d = ImageDraw.Draw(img)
                    d.rectangle((0, 0, img.width - 1, bh - 1), outline=INK, width=4)
                    d.text((img.width / 2, bh / 2 + 2), text, font=f, fill=INK, anchor='mm')
                    self._caps[text] = textured(img, sum(map(ord, text)) % 1000, 0.4)
                cimg = self._caps[text]
                s = 1 + spring(t - a, 0.05, 3.0, 7)
                if s != 1:
                    cimg = cimg.resize((int(cimg.width * s), int(cimg.height * s)), Image.BICUBIC)
                x, y = int(W / 2 - cimg.width / 2), int(H * CAPTION_Y - cimg.height / 2)
                sh = Image.new('L', (cimg.width + 24, cimg.height + 24), 0)
                ImageDraw.Draw(sh).rectangle((12, 12, cimg.width + 12, cimg.height + 12), fill=110)
                out.paste((40, 30, 22), (x - 8, y - 8), sh.filter(ImageFilter.GaussianBlur(3)))
                out.paste(cimg, (x, y))
                return

    _hook = None

    def hook_sprite(self):
        """Big bright hook card in screen px: bold upper-case words (modern figures, so a 1 never reads as an I) on the pale card, thick ink border,
        a brass band on top; one or two lines, as big as fits the safe width."""
        if self._hook is None:
            words = self.hook['text'].upper().split()
            meas = ImageDraw.Draw(Image.new('L', (1, 1)))

            def split(f, n):
                """The most even split of the words into n lines: (widest line px, lines)."""
                best = None
                for cut in itertools.combinations(range(1, len(words)), n - 1):
                    edges = (0,) + cut + (len(words),)
                    lines = [' '.join(words[edges[k]:edges[k + 1]]) for k in range(n)]
                    wid = max(meas.textlength(x, font=f) for x in lines)
                    if best is None or wid < best[0]:
                        best = (wid, lines)
                return best
            fits = None
            for size in range(HOOK_SIZE, HOOK_MIN - 1, -6):
                f = ImageFont.truetype(os.path.join(FONTS, NUM_B), size)
                for n in range(1, min(3, len(words)) + 1):
                    wid, lines = split(f, n)
                    if wid <= W * 0.8:
                        fits = (size, f, lines)
                        break
                if fits:
                    break
            if fits is None:                      # too many letters: smallest size, three lines; the layout report flags it
                size = HOOK_MIN
                f = ImageFont.truetype(os.path.join(FONTS, NUM_B), size)
                lines = split(f, min(3, len(words)))[1]
                self.hook['tooLong'] = True
            else:
                size, f, lines = fits
            sub = self.hook.get('sub')
            fs = ImageFont.truetype(os.path.join(FONTS, NUM_I), 56) if sub else None
            pad, band, lh = 54, 22, int(size * 1.08)
            wid = max([meas.textlength(x, font=f) for x in lines] + ([meas.textlength(sub, font=fs)] if sub else []))
            w = int(wid + pad * 2)
            h = int(band + pad * 0.8 + lh * len(lines) + (80 if sub else 0) + pad * 0.7)
            img = Image.new('RGB', (w, h), CARD)
            d = ImageDraw.Draw(img)
            d.rectangle((0, 0, w - 1, band), fill=BRASS)
            y = band + pad * 0.8 + lh / 2
            for x in lines:
                d.text((w / 2, y), x, font=f, fill=INK, anchor='mm')
                y += lh
            if sub:
                d.text((w / 2, y - lh / 2 + 70), sub, font=fs, fill=INK, anchor='mm')
            d.rectangle((0, 0, w - 1, h - 1), outline=INK, width=8)
            self._hook = (textured(img, 11, 0.35), size)
        return self._hook

    def hook_card(self, out, t):
        """On screen from frame 0: already full size, settling from a slight pop; flies up and out at 'until'."""
        if not self.hook or t >= self.hook['until'] + 0.2:
            return
        img, _ = self.hook_sprite()
        s = 1.08 - 0.08 * min(1.0, 1 - (1 - min(1.0, t / 0.3)) ** 3)
        angle, dy, alpha = -2.0 + 1.0 * min(1.0, t / 0.3), 0.0, 1.0
        if t > self.hook['until']:
            u = (t - self.hook['until']) / 0.2
            s *= 1 - 0.25 * u
            dy, alpha = -H * 0.12 * u * u, 1 - u
        im = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC).convert('RGBA')
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
        x, y = int(W / 2 - im.width / 2), int(H * float(self.hook.get('y', HOOK_Y)) + dy - im.height / 2)
        a = im.getchannel('A').point(lambda v: int(v * alpha))
        sh = a.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.5))
        out.paste((40, 30, 22), (x + 10, y + 14), sh)
        out.paste(im.convert('RGB'), (x, y), a)

    _legend = None

    def legend(self, out, t):
        """One fixed colour key for the whole film (side swatch + name), top right, under the app bar."""
        sides = self.brief['comic'].get('sides', {})
        if not self.brief['comic'].get('legend', True) or len(sides) < 2:
            return
        if t < self.B[0] + 0.8 or (self.pull and t >= self.pull[0]):
            return
        # a scene panel (classroom, title card, field) needs no side key: it is for the map
        i = max(0, sum(1 for b in self.B if b <= t) - 1)
        if isinstance(self.proj.get(self.plan[min(i, len(self.plan) - 1)]['panel']), Stage):
            return
        if self._legend is None:
            f = ImageFont.truetype(os.path.join(FONTS, SC), 40)
            items = [(side_colour(k), str(v.get('name', k)).upper()) for k, v in sides.items()]
            sw, gap, pad = 34, 34, 22
            meas = ImageDraw.Draw(Image.new('L', (1, 1)))
            widths = [sw + 12 + meas.textlength(name, font=f) for _, name in items]
            w, h = int(sum(widths) + gap * (len(items) - 1) + pad * 2), 70
            # Too wide to sit beside the year tag (three or more sides): one side per line.
            stacked = w > W * 0.5
            if stacked:
                row = 58
                w, h = int(max(widths) + pad * 2), int(row * len(items) + 12)
            img = Image.new('RGB', (w, h), CARD)
            d = ImageDraw.Draw(img)
            d.rectangle((0, 0, w - 1, h - 1), outline=INK, width=3)
            x = pad
            for k, ((col, name), wd) in enumerate(zip(items, widths)):
                if stacked:
                    x, cy = pad, 6 + row * k + row / 2
                else:
                    cy = h / 2
                d.rectangle((x, cy - sw / 2, x + sw, cy + sw / 2), fill=col, outline=INK, width=3)
                d.text((x + sw + 12, cy + 1), name, font=f, fill=INK, anchor='lm')
                x += wd + gap
            self._legend = textured(img, 7, 0.4)
        img = self._legend
        out.paste(img, (int(W * 0.96 - img.width), int(H * 0.075)))

    # -------------------------------------------------------------- layout report
    READ_KINDS = {'number': lambda e: 92, 'pin': lambda e: 44, 'stamp': lambda e: e.get('size', 66),
                  'slip': lambda e: 44, 'tag': lambda e: 60, 'bubble': lambda e: e.get('size', 60), 'title': lambda e: 80, 'counter': lambda e: 92,
                  'prop': lambda e: float(e.get('size', 420)) * PROP_TEXT.get(e.get('object'), 0) if e.get('text') and PROP_TEXT.get(e.get('object')) else 60}

    def layout_report(self, rules):
        """Where each text card sits on the phone screen while it is read (0.5-2.5 s after it lands):
        cards in the bottom zone or the right button rail, cards that cover each other, and the smallest
        word on screen. Transitions and the closing pullback are left out."""
        zone = safe_zone(rules)
        bottom, right = zone.get('bottom', 0.8), zone.get('right', 0.88)
        rail = zone.get('rightRail', [0.45, 0.85])
        min_px = zone.get('minLabelPx', 30)
        card_bottom = min(bottom, CAPTION_Y - CAPTION_CLEAR)
        issues, smallest = [], None

        def screen_box(e, ts):
            if 'screen' in e:
                (sx, sy), k = e['screen'], W / PW
                return (sx, sy, sx + e['sprite'].width * k, sy + e['sprite'].height * k), k
            cx, cy, h = self.camera(ts)
            w = h * W / H
            x0, y0 = self.P[e['panel']]
            ex, ey = e['xy']
            k = W / w
            box = ((x0 + ex - (cx - w / 2)) * k, (y0 + ey - (cy - h / 2)) * k,
                   (x0 + ex + e['sprite'].width - (cx - w / 2)) * k, (y0 + ey + e['sprite'].height - (cy - h / 2)) * k)
            return box, k

        def steady(ts):
            if self.pull and ts >= self.pull[0] - 0.1:
                return False
            if self.whip_amount(ts)[0] > 0:
                return False
            step = next(p for p in reversed(self.plan) if ts >= p['t0'] or p is self.plan[0])
            return ts - step['t0'] > 0.75 or step['enter'] in ('stay', 'cut')

        def on_screen(b):
            return b[2] > 0 and b[0] < W and b[3] > 0 and b[1] < H

        shown = {}
        for e in self.events:
            if e['do'] not in self.READ_KINDS or 'sprite' not in e:
                continue
            label = e.get('text', e['do'])
            leave = e.get('t_end', self.end)     # a card that has lifted off is no longer read
            for ts in (e['t'] + 0.5, e['t'] + 1.5, e['t'] + 2.5):
                if ts >= min(leave, self.end) or not steady(ts):
                    continue
                b, k = screen_box(e, ts)
                if not on_screen(b):
                    continue
                shown.setdefault(round(ts * 2) / 2, []).append((e, b))
                px = self.READ_KINDS[e['do']](e) * S * k
                if e['do'] != 'title':
                    smallest = px if smallest is None else min(smallest, px)
                if b[3] > H * card_bottom + 4:
                    issues.append({'kind': 'bottom', 'event': label, 't': round(ts, 2),
                                   'text': f'"{label}" reaches {b[3] / H:.0%} of the height at {ts:.1f}s: keep cards above {card_bottom:.0%} (caption, buttons and title)'})
                    break
                if b[2] > W * right + 4 and b[3] > H * rail[0] and b[1] < H * rail[1]:
                    issues.append({'kind': 'right', 'event': label, 't': round(ts, 2),
                                   'text': f'"{label}" runs under the like/comment buttons at {ts:.1f}s: keep cards left of {right:.0%} of the width'})
                    break
        # Puppets on screen while they stand still: the smallest one says whether
        # a viewer can still tell who is who when the frame shrinks to feed size.
        puppet_px = None
        for e in self.events:
            if e['do'] != 'puppet' or 'puppet' not in e:
                continue
            leave = e.get('t_end', self.end)
            for ts in (e['t'] + 0.5, e['t'] + 1.5, e['t'] + 2.5):
                if ts >= min(leave, self.end) or not steady(ts):
                    continue
                cx, cy, h = self.camera(ts)
                k = W / (h * W / H)
                x0, y0 = self.P[e['panel']]
                fx, fy = x0 + e['xy'][0], y0 + e['xy'][1]
                if not (cx - h * W / H / 2 < fx < cx + h * W / H / 2 and cy - h / 2 < fy < cy + h / 2):
                    continue
                px = e['puppet'].height * k
                puppet_px = px if puppet_px is None else min(puppet_px, px)
        seen = set()
        for ts, items in sorted(shown.items()):
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    (a, ba), (c, bc) = items[i], items[j]
                    if a is c or a['panel'] != c['panel']:
                        continue
                    iw = min(ba[2], bc[2]) - max(ba[0], bc[0])
                    ih = min(ba[3], bc[3]) - max(ba[1], bc[1])
                    if iw <= 0 or ih <= 0:
                        continue
                    small = min((ba[2] - ba[0]) * (ba[3] - ba[1]), (bc[2] - bc[0]) * (bc[3] - bc[1]))
                    key = (id(a), id(c))
                    if iw * ih > 0.2 * small and key not in seen:
                        seen.add(key)
                        issues.append({'kind': 'overlap', 't': ts, 'event': a.get('text', a['do']),
                                       'text': f'"{a.get("text", a["do"])}" and "{c.get("text", c["do"])}" cover each other at {ts:.1f}s'})
        if smallest is not None and smallest < min_px:
            issues.append({'kind': 'small', 'text': f'the smallest card text is {smallest:.0f}px on screen: keep it at {min_px}px or more'})
        opening = self.opening_report(rules)
        issues += opening.pop('issues')
        return {'issues': issues, 'opening': opening, 'smallestTextPx': None if smallest is None else round(smallest, 1),
                'smallestPuppetPx': None if puppet_px is None else round(puppet_px, 1),
                'captionY': CAPTION_Y, 'cardBottom': card_bottom, 'safeZone': {'bottom': bottom, 'right': right, 'rightRail': rail}}

    def opening_report(self, rules):
        """What frame 0 shows (Khung mở đầu): the hook card's text and size, how the camera
        enters, when the first caption starts."""
        rule = rules.get('opening', {})
        issues = []
        hook_px = self.hook_sprite()[1] if self.hook else None
        enter = self.plan[0]['enter'] if self.plan else None
        cap0 = self.captions[0][0] if self.captions else None
        if FORMAT == 'short':
            if not self.hook:
                issues.append({'kind': 'opening', 'text': 'no hook card on frame 0: give comic.hook a 2-5 word hook'})
            elif hook_px < rule.get('hookTextMinPx', HOOK_MIN):
                issues.append({'kind': 'opening', 'text': f'the hook card text is {hook_px}px on frame 0: keep it at {rule.get("hookTextMinPx", HOOK_MIN)}px or more (fewer words)'})
            elif self.hook.get('tooLong'):
                issues.append({'kind': 'opening', 'text': f'the hook card "{self.hook["text"]}" does not fit the width at {HOOK_MIN}px: use fewer or shorter words'})
            elif len(self.hook['text'].split()) > rule.get('hookMaxWords', HOOK_MAX_WORDS):
                issues.append({'kind': 'opening', 'text': f'the hook card has {len(self.hook["text"].split())} words: keep it to {rule.get("hookMaxWords", HOOK_MAX_WORDS)}'})
            if enter in ('page', 'slide', 'drop', 'whip'):
                issues.append({'kind': 'opening', 'text': f'the first beat enters with "{enter}": a Short opens inside its first panel ("punch" or "cut")'})
            if cap0 is not None and cap0 > rule.get('captionStartsBy', 0.1):
                issues.append({'kind': 'opening', 'text': f'the first caption starts at {cap0:.2f}s: start it on frame 0'})
        return {'issues': issues, 'hook': (self.hook or {}).get('text'), 'hookTextPx': hook_px,
                'hookUntil': (self.hook or {}).get('until'), 'enter': enter, 'captionStart': cap0}

    def timeline(self):
        keep = ('do', 't', 't_end', 'panel', 'side', 'who', 'big', 'id', 'beat', 'advance', 'act_times', 'hop', 'text', 'nudged', 'flipped', 'count', 'object', 'times')
        return {'beats': self.B, 'segments': self.seg, 'vo': self.vo, 'end': self.end, 'frames': self.frames,
                'pull': self.pull, 'captions': self.captions,
                'opening': {'enter': self.plan[0]['enter'] if self.plan else None,
                            'hook': (self.hook or {}).get('text'), 'until': (self.hook or {}).get('until')},
                'transitions': [{'t': s['t0'], 'enter': s['enter']} for s in self.plan],
                'dark': [i for i, s in enumerate(self.plan) if self.panels[s['panel']].get('dark')],
                'sides': self.brief['comic'].get('sides', {}), 'music': self.brief['comic'].get('music', 'march'), 'puppets': sorted(self.rigs), 'format': FORMAT,
                'events': [{k: e[k] for k in keep if k in e} for e in self.events]}


FILM = None
FRAMES_DIR = None


def _render(i):
    return FILM.render(i, FRAMES_DIR)


def main(argv):
    global FILM, FRAMES_DIR
    args = [a for a in argv if not a.startswith('--')]
    if len(args) < 4:
        print(__doc__)
        return 1
    brief_path, chunks_path, region_path, out_dir = args[:4]

    def flag(name):
        return argv[argv.index(name) + 1] if name in argv else None
    brief = json.load(open(brief_path))
    brief.setdefault('_dir', os.path.dirname(os.path.abspath(brief_path)))
    chunks = json.load(open(chunks_path))
    region = json.load(open(region_path))
    FRAMES_DIR = os.path.join(out_dir, 'frames')
    os.makedirs(FRAMES_DIR, exist_ok=True)
    FILM = Film(brief, chunks, region, flag('--puppets'))
    FILM.build()
    FILM.SHAKES = FILM.shakes()
    timeline = FILM.timeline()
    rules = json.load(open(RULES_PATH)) if os.path.exists(RULES_PATH) else {}
    timeline['layout'] = FILM.layout_report(rules)
    for issue in timeline['layout']['issues']:
        print(f"[comic-history] layout: {issue['text']}", file=sys.stderr)
    json.dump(timeline, open(os.path.join(out_dir, 'timeline.json'), 'w'), indent=1)
    if '--layout' in argv:                      # the phone layout check only, no frames
        print(json.dumps({'layout': timeline['layout']}))
        return 0
    frames = list(range(FILM.frames))
    if flag('--only'):
        frames = [int(x) for x in flag('--only').split(',')]
    elif flag('--every'):
        frames = frames[::int(flag('--every'))]
    if '--missing' in argv:
        frames = [i for i in frames if not os.path.exists(os.path.join(FRAMES_DIR, f'frame-{i + 1:05d}.png'))]
    else:
        for f in os.listdir(FRAMES_DIR):
            if f.startswith('frame-') and int(f[6:11]) > FILM.frames:
                os.remove(os.path.join(FRAMES_DIR, f))
    workers = int(os.environ.get('COMIC_WORKERS', os.cpu_count() or 2))
    with Pool(workers) as pool:
        for n, _ in enumerate(pool.imap_unordered(_render, frames, chunksize=4)):
            if n % 150 == 0:
                print(f'[comic-history] frame {n}/{len(frames)}', file=sys.stderr, flush=True)
    print(json.dumps({'frames': FILM.frames, 'seconds': round(FILM.end, 3)}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
