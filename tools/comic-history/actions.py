"""actions.py — the habit-action scenes of a 100-day Short: the owner's character
doing the habit instead of walking: cycling, swimming, squatting, eating a bowl
of vegetables at a table and holding a plank. Drawn in code with Pillow at 2x
and downsampled for smooth ink lines, in the same palette and design as the 3D
walker (skin, brown hair, coral headband, cream shirt, navy shorts, white socks,
orange sneakers). Every scene moves from the first frame.
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
S = 2

INK = (24, 20, 26)
SKIN = (246, 200, 165)
SKIN_D = (214, 168, 136)
SHIRT = (244, 234, 214)
SHIRT_D = (214, 202, 182)
SHORTS = (36, 46, 78)
SHORTS_D = (28, 36, 62)
SOCK = (250, 250, 248)
SHOE = (240, 108, 46)
SHOE_D = (198, 84, 34)
SOLE = (250, 248, 244)
HAIR = (52, 38, 32)
HAIR_D = (38, 28, 24)
BAND = (222, 78, 62)
BAND_D = (178, 54, 42)
WHITE = (255, 255, 255)
GOLD = (255, 196, 40)
RED = (236, 74, 84)
CYAN = (90, 220, 255)
LIME = (140, 255, 46)
AQUA = (46, 178, 255)
TEAL = (32, 150, 160)


def _mix(a, b, u):
    return tuple(int(a[k] + (b[k] - a[k]) * u) for k in range(3))


class _SD:
    """A 2x supersampled drawing proxy: every coordinate and width scales by S."""
    def __init__(self, layer):
        self.img = layer
        self.d = ImageDraw.Draw(layer)

    def _xy(self, xy):
        if xy and isinstance(xy[0], (tuple, list)):
            return [(p[0] * S, p[1] * S) for p in xy]
        return tuple(v * S for v in xy)

    def _box(self, box):
        return tuple(v * S for v in box)

    def line(self, xy, fill=None, width=1, joint=None):
        self.d.line(self._xy(xy), fill=fill, width=max(1, int(round(width * S))), joint=joint)

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self._box(box), fill=fill, outline=outline, width=max(1, int(round(width * S))))

    def rectangle(self, box, fill=None, outline=None, width=1):
        self.d.rectangle(self._box(box), fill=fill, outline=outline, width=max(1, int(round(width * S))))

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(self._box(box), radius * S, fill=fill, outline=outline,
                                 width=max(1, int(round(width * S))))

    def polygon(self, pts, fill=None, outline=None, width=1):
        pts2 = [(p[0] * S, p[1] * S) for p in pts]
        self.d.polygon(pts2, fill=fill)
        if outline:
            self.d.line(pts2 + [pts2[0]], fill=outline, width=max(1, int(round(width * S))), joint='curve')

    def arc(self, box, start, end, fill=None, width=1):
        self.d.arc(self._box(box), start, end, fill=fill, width=max(1, int(round(width * S))))

    def chord(self, box, start, end, fill=None, outline=None, width=1):
        self.d.chord(self._box(box), start, end, fill=fill, outline=outline,
                     width=max(1, int(round(width * S))))

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        self.d.pieslice(self._box(box), start, end, fill=fill, outline=outline,
                        width=max(1, int(round(width * S))))


def _start():
    layer = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    return layer, _SD(layer)


def _present(out, layer, p, t):
    out.alpha_composite(layer.resize((W, H), Image.LANCZOS))
    if p.get('rain'):
        _rain(out, t)


_ACTION3D = os.environ.get('ACTION3D') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'out', 'action3d')
_SPRITE_INFO = {}


def _has_sprite(action, mood):
    return os.path.exists(os.path.join(_ACTION3D, action, mood, 'meta.json'))


def _composite_sprite(out, action, mood, t, x_center=0.5):
    d = os.path.join(_ACTION3D, action, mood)
    meta = _SPRITE_INFO.get((action, mood))
    if meta is None:
        try:
            meta = json.load(open(os.path.join(d, 'meta.json')))
        except Exception:
            return False
        _SPRITE_INFO[(action, mood)] = meta
    n = max(1, int(meta.get('frames', 24)))
    period = max(0.05, float(meta.get('period', 1.0)))
    idx = int(((t / period) % 1.0) * n) % n
    path = os.path.join(d, f'{idx:04d}.png')
    if not os.path.exists(path):
        return False
    img = Image.open(path).convert('RGBA')
    dx = int(round((x_center - 0.5) * W))
    if dx > 0:
        out.alpha_composite(img.crop((0, 0, W - dx, H)), (dx, 0))
    elif dx < 0:
        out.alpha_composite(img.crop((-dx, 0, W, H)), (0, 0))
    else:
        out.alpha_composite(img)
    return True


def _cap(d, pts, width, fill, outline=INK, ow=7, hi=True):
    w = int(width)
    o = int(width + 2 * ow)
    d.line(pts, fill=outline, width=o, joint='curve')
    for x, y in (pts[0], pts[-1]):
        r = o / 2
        d.ellipse((x - r, y - r, x + r, y + r), fill=outline)
    d.line(pts, fill=fill, width=w, joint='curve')
    for x, y in (pts[0], pts[-1]):
        r = w / 2
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    if hi and w > 18:
        light = _mix(fill, WHITE, 0.28)
        d.line(pts, fill=light, width=max(3, int(w * 0.18)), joint='curve')


def _dot(d, x, y, r, fill, outline=None, ow=0):
    if outline and ow:
        d.ellipse((x - r - ow, y - r - ow, x + r + ow, y + r + ow), fill=outline)
    d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    if r > 10:
        hx, hy = x - r * 0.32, y - r * 0.34
        d.ellipse((hx - r * 0.22, hy - r * 0.22, hx + r * 0.22, hy + r * 0.22), fill=_mix(fill, WHITE, 0.45))


def _ik(hip, ankle, l1, l2, bend=-1.0):
    hx, hy = hip
    ax, ay = ankle
    dx, dy = ax - hx, ay - hy
    dist = math.hypot(dx, dy) or 1e-6
    dd = min(l1 + l2 - 1e-3, max(abs(l1 - l2) + 1e-3, dist))
    ux, uy = dx / dist, dy / dist
    a = (l1 * l1 - l2 * l2 + dd * dd) / (2 * dd)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    px, py = -uy, ux
    return (hx + ux * a + px * h * bend, hy + uy * a + py * h * bend)


def _sky(scenes, out, p):
    if 'sky_f' in p:
        out.alpha_composite(scenes._sky_at(p['sky_f']))
        return 'day' if p['sky_f'] < 0.6 else 'dusk', p['sky_f']
    name = p.get('sky', 'day')
    out.alpha_composite(scenes._sky(name))
    return name, None


def _city(scenes, out, name, horizon, scroll):
    scenes.city(out, name, horizon, scroll)


def _warm_glow(out, x, y, r, col=GOLD, strength=0.8):
    g = Image.new('RGBA', (int(r * 2), int(r * 2)), (0, 0, 0, 0))
    dg = ImageDraw.Draw(g)
    for k in range(int(r), 0, -6):
        a = int(90 * strength * (1 - k / r) ** 2)
        dg.ellipse((r - k, r - k, r + k, r + k), fill=col + (a,))
    out.alpha_composite(g, (int(x - r), int(y - r)))


def _rain(out, t):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rnd = random.Random(11)
    for k in range(170):
        x0 = rnd.uniform(0, W + 300)
        ph = (rnd.random() + t * rnd.uniform(1.6, 2.2)) % 1
        y = ph * (H + 200) - 100
        x = x0 - ph * 260
        ln = rnd.uniform(40, 80)
        d.line((x, y, x - ln * 0.3, y + ln), fill=(190, 210, 240, 120), width=3)
    out.alpha_composite(layer)
    out.alpha_composite(Image.new('RGBA', (W, H), (20, 40, 80, 34)))


def _shadow(d, x, y, rx, ry, a=70):
    d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(0, 0, 0, a))


_VIG_CACHE = {}


def _vignette_img(strength, warm):
    key = (round(strength, 2), round(warm, 2))
    if key not in _VIG_CACHE:
        w, h = 135, 240
        m = Image.new('L', (w, h), 0)
        px = m.load()
        for y in range(h):
            for x in range(w):
                dx = (x - (w - 1) / 2) / ((w - 1) / 2)
                dy = (y - (h - 1) / 2) / ((h - 1) / 2)
                r = min(1.0, math.hypot(dx * 0.92, dy * 0.86))
                px[x, y] = int(255 * strength * (max(0.0, r - 0.42) / 0.58) ** 1.6)
        mask = m.resize((W, H), Image.BILINEAR)
        col = (8, 8, 20) if warm < 0.4 else (34, 14, 6)
        img = Image.new('RGBA', (W, H), col + (0,))
        img.putalpha(mask)
        _VIG_CACHE[key] = img
    return _VIG_CACHE[key]


def _soft_glow(out, x, y, r, col, alpha=120):
    g = Image.new('RGBA', (int(r * 2), int(r * 2)), (0, 0, 0, 0))
    dg = ImageDraw.Draw(g)
    for k in range(int(r), 0, -8):
        a = int(alpha * (1 - k / r) ** 2.2)
        dg.ellipse((r - k, r - k, r + k, r + k), fill=col + (a,))
    out.alpha_composite(g, (int(x - r), int(y - r)))


def _clouds(out, t, prog, y0=0.10 * H, seed=3, count=4, scroll=8.0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(lay)
    rnd = random.Random(seed)
    for k in range(count):
        cx = (rnd.uniform(0, W * 1.3) - t * scroll * rnd.uniform(0.6, 1.4)) % (W * 1.4) - W * 0.2
        cy = y0 + rnd.uniform(-0.04, 0.10) * H + k * 0.035 * H
        s = rnd.uniform(0.8, 1.35)
        col = _mix((255, 255, 255), (255, 214, 170), prog)
        a = 140 if prog < 0.5 else 110
        for dx, dy, rr in ((0, 0, 72), (66, 10, 54), (-64, 12, 50), (24, -28, 48), (-30, -20, 42)):
            dc.ellipse((cx + dx * s - rr * s, cy + dy * s - rr * 0.62 * s,
                        cx + dx * s + rr * s, cy + dy * s + rr * 0.62 * s), fill=col + (a,))
    out.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))


def _finish(out, p, t, prog, strength=0.34, motes=True, beams=None):
    """Shared lighting pass: warm/cool wash, window light shafts, dust motes and vignette."""
    out.alpha_composite(Image.new('RGBA', (W, H), (255, 190, 110, int(26 * prog))))
    out.alpha_composite(Image.new('RGBA', (W, H), (110, 150, 215, int(20 * (1 - prog)))))
    if beams:
        bl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        for spec in beams:
            x0, y0, x1, y1, w0, w1, col, a = spec
            bd.polygon([(x0, y0), (x0 + w0, y0), (x1 + w1, y1), (x1, y1)], fill=col + (a,))
        out.alpha_composite(bl.filter(ImageFilter.GaussianBlur(20)))
    if motes:
        ml = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        md = ImageDraw.Draw(ml)
        rnd = random.Random(77)
        for k in range(26):
            bx = rnd.uniform(0, W)
            by = rnd.uniform(0.12 * H, 0.80 * H)
            sp = rnd.uniform(0.025, 0.07)
            ph = rnd.random()
            rr = rnd.uniform(2, 5)
            yy = (by - ((t * sp + ph) % 1.0) * 0.32 * H)
            yy = max(0.08 * H, min(0.84 * H, yy))
            xx = bx + 34 * math.sin(t * 0.65 + ph * 6.2)
            md.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(255, 238, 198, int(50 + 45 * prog)))
        out.alpha_composite(ml)
    out.alpha_composite(_vignette_img(strength, prog))


def _sneaker(d, ankle, ang, scale, far=False):
    """Orange running sneaker: sole with tread, heel counter, toe cap, toe box,
    side stripe, tongue, three lace pairs with eyelets and a highlight."""
    col = SHOE_D if far else SHOE
    dark = _mix(col, INK, 0.28)
    light = _mix(col, WHITE, 0.28)
    ca, sa = math.cos(ang), math.sin(ang)
    k = scale / 60.0
    def P(u, v):
        return (ankle[0] + (u * ca - v * sa) * scale, ankle[1] + (u * sa + v * ca) * scale)
    # outsole with tread notches
    sole = [P(-0.25, 0.20), P(0.38, 0.20), P(0.38, 0.31), P(-0.25, 0.31)]
    d.polygon(sole, fill=SOLE, outline=INK, width=max(4, 7 * k))
    for i in range(4):
        a = -0.18 + i * 0.14
        d.line([P(a, 0.22), P(a + 0.05, 0.29)], fill=(196, 196, 204), width=max(2, 4 * k))
    # upper
    upper = [P(-0.21, -0.06), P(-0.05, -0.13), P(0.16, -0.11), P(0.33, 0.05), P(0.37, 0.19), P(-0.22, 0.20)]
    d.polygon(upper, fill=col, outline=INK, width=max(4, 7 * k))
    # heel counter
    d.polygon([P(-0.21, -0.03), P(-0.11, -0.11), P(-0.08, 0.17), P(-0.22, 0.18)], fill=dark,
              outline=INK, width=max(3, 5 * k))
    # toe cap
    d.pieslice((P(0.17, -0.1)[0], P(0.17, -0.1)[1], P(0.38, 0.22)[0], P(0.38, 0.22)[1]), 250, 90,
               fill=light, outline=INK, width=max(3, 5 * k))
    # side stripe (simple chevron, not a brand)
    d.polygon([P(-0.06, 0.02), P(0.06, -0.02), P(0.20, 0.13), P(0.10, 0.15)], fill=WHITE,
              outline=INK, width=max(2, 3 * k))
    # tongue
    tongue = [P(-0.09, -0.10), P(0.02, -0.22), P(0.12, -0.13), P(0.05, 0.0)]
    d.polygon(tongue, fill=_mix(col, WHITE, 0.16), outline=INK, width=max(3, 4 * k))
    # laces
    for i in range(3):
        u = -0.06 + i * 0.055
        d.line([P(u - 0.03, -0.06 + i * 0.035), P(u + 0.06, -0.09 + i * 0.04)], fill=WHITE, width=max(2, 5 * k))
        ex, ey = P(u - 0.02, -0.055 + i * 0.035)
        d.ellipse((ex - 2 * k, ey - 2 * k, ex + 2 * k, ey + 2 * k), fill=INK)
    # top highlight and ankle collar
    d.line([P(-0.14, -0.02), P(0.02, -0.08)], fill=light, width=max(2, 4 * k))
    d.rounded_rectangle((P(-0.22, -0.14)[0], P(-0.22, -0.14)[1], P(0.0, -0.02)[0], P(0.0, -0.02)[1]),
                        max(4, 8 * k), fill=dark, outline=INK, width=max(3, 4 * k))


def _sock_band(d, ankle, shin_pt, far=False):
    ux, uy = ankle[0] - shin_pt[0], ankle[1] - shin_pt[1]
    ln = math.hypot(ux, uy) or 1
    ux, uy = ux / ln, uy / ln
    px, py = -uy, ux
    a = (ankle[0] - ux * 18, ankle[1] - uy * 18)
    b = (ankle[0] - ux * 62, ankle[1] - uy * 62)
    sock_col = _mix(SOCK, SKIN_D, 0.22 if far else 0.0)
    _cap(d, [a, b], 40, sock_col, ow=6, hi=False)
    for f in (0.24, 0.42):
        c = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        p0 = (c[0] - px * 18, c[1] - py * 18)
        p1 = (c[0] + px * 18, c[1] + py * 18)
        d.line([p0, p1], fill=BAND if f < 0.3 else SHORTS, width=max(3, 7))
    d.line([(a[0] + px * 12, a[1] + py * 12), (b[0] + px * 12, b[1] + py * 12)], fill=_mix(sock_col, WHITE, 0.5), width=4)


def _eye(d, ex, ey, r, s, mood, blink=0.0, k=1.0):
    ew, eh = r * 0.245 * k, r * 0.205 * k
    if blink > 0.5:
        d.arc((ex - ew, ey - eh * 0.7, ex + ew, ey + eh * 0.6), 200, 340, fill=INK, width=max(3, r * 0.065))
        d.line([(ex - ew, ey), (ex + ew, ey)], fill=INK, width=max(3, r * 0.06))
        return
    if mood == 'tired':
        # half-closed lid
        d.ellipse((ex - ew, ey - eh * 0.85, ex + ew, ey + eh * 1.0), fill=SKIN)
        d.ellipse((ex - ew, ey - eh * 0.02, ex + ew, ey + eh * 0.90), fill=WHITE, outline=INK, width=max(3, r * 0.05))
        iy = ey + eh * 0.42
        ir = eh * 0.62
        d.line([(ex - ew * 1.08, ey - eh * 0.02), (ex + ew * 1.08, ey - eh * 0.05)], fill=INK, width=max(4, r * 0.075))
        # under-eye bag
        d.arc((ex - ew * 0.9, ey + eh * 1.05, ex + ew * 0.9, ey + eh * 1.85), 200, 340, fill=SKIN_D, width=max(2, r * 0.045))
    else:
        d.ellipse((ex - ew, ey - eh, ex + ew, ey + eh), fill=WHITE, outline=INK, width=max(3, r * 0.05))
        iy = ey + eh * 0.04
        ir = eh * 0.68
        d.arc((ex - ew * 1.05, ey - eh * 1.05, ex + ew * 1.05, ey + eh * 0.92), 195, 345, fill=INK,
              width=max(4, r * 0.075))
    ix = ex + s * ew * 0.16
    # iris with warm brown gradient ring and dark pupil
    d.ellipse((ix - ir, iy - ir, ix + ir, iy + ir), fill=(118, 76, 46), outline=INK, width=max(2, r * 0.03))
    d.ellipse((ix - ir * 0.72, iy - ir * 0.72, ix + ir * 0.72, iy + ir * 0.72), fill=(150, 100, 58))
    pr = ir * 0.48
    d.ellipse((ix - pr, iy - pr * 0.92, ix + pr, iy + pr * 0.92), fill=(22, 18, 20))
    # catchlights
    d.ellipse((ix - ir * 0.55, iy - ir * 0.62, ix - ir * 0.12, iy - ir * 0.18), fill=WHITE)
    d.ellipse((ix + ir * 0.18, iy + ir * 0.16, ix + ir * 0.42, iy + ir * 0.40), fill=(255, 255, 255))
    # lower lash line
    d.arc((ex - ew * 0.85, ey - eh * 0.2, ex + ew * 0.85, ey + eh * 0.95), 20, 160, fill=INK, width=max(2, r * 0.035))


def _brow(d, ex, ey, r, s, mood, k=1.0):
    w = r * 0.27 * k
    by = ey - r * 0.30
    if mood == 'tired':
        d.line([(ex - w, by - r * 0.09), (ex + w, by + r * 0.04)], fill=HAIR, width=max(4, r * 0.095), joint='curve')
    elif mood == 'strong':
        d.line([(ex - w, by + r * 0.07), (ex + w, by - r * 0.13)], fill=HAIR, width=max(4, r * 0.095), joint='curve')
    else:
        d.arc((ex - w, by - r * 0.10, ex + w, by + r * 0.16), 200, 340, fill=HAIR, width=max(4, r * 0.08))


def _mouth(d, mx, my, r, s, mood, mouth_open, chew):
    if mouth_open > 0.15:
        h = r * (0.20 + 0.16 * mouth_open)
        d.ellipse((mx - r * 0.24, my - h * 0.35, mx + r * 0.28, my + h), fill=(112, 30, 42), outline=INK,
                  width=max(3, r * 0.065))
        # teeth strip and tongue
        d.rounded_rectangle((mx - r * 0.17, my - h * 0.28, mx + r * 0.21, my + h * 0.08), r * 0.05,
                            fill=WHITE, outline=INK, width=max(2, r * 0.03))
        d.ellipse((mx - r * 0.12, my + h * 0.34, mx + r * 0.18, my + h * 0.84), fill=(224, 104, 112))
        lip = (200, 96, 104)
        d.arc((mx - r * 0.26, my - h * 0.45, mx + r * 0.30, my + h * 0.2), 200, 340, fill=lip, width=max(3, r * 0.055))
    else:
        lift = chew * r * 0.045
        lip = (200, 96, 104)
        if mood == 'tired':
            d.arc((mx - r * 0.22, my - r * 0.02, mx + r * 0.24, my + r * 0.24), 20, 160, fill=INK,
                  width=max(3, r * 0.07))
            d.arc((mx - r * 0.15, my + r * 0.06, mx + r * 0.17, my + r * 0.30), 25, 155, fill=lip,
                  width=max(2, r * 0.045))
        else:
            d.arc((mx - r * 0.26, my - r * 0.24 - lift, mx + r * 0.28, my + r * 0.22 - lift), 15, 165, fill=INK,
                  width=max(3, r * 0.075))
            # lower lip
            d.arc((mx - r * 0.17, my - r * 0.04 - lift, mx + r * 0.19, my + r * 0.30 - lift), 20, 160, fill=lip,
                  width=max(3, r * 0.06))
            if mood == 'strong':
                d.arc((mx - r * 0.16, my - r * 0.16 - lift, mx + r * 0.18, my + r * 0.10 - lift), 20, 160, fill=WHITE,
                      width=max(2, r * 0.045))
                # smile dimple
                d.arc((mx + r * 0.24, my - r * 0.22, mx + r * 0.44, my + r * 0.06), 100, 210, fill=SKIN_D, width=max(2, r * 0.04))


def _head(d, cx, cy, r, mood, face_right=True, chew=0.0, mouth_open=0.0, sweat_t=0.0, blink=0.0):
    s = 1 if face_right else -1
    # back hair + small tuft
    d.ellipse((cx - r * 1.08, cy - r * 1.26, cx + r * 1.08, cy + r * 0.34), fill=HAIR, outline=INK, width=max(5, r * 0.11))
    tx0, tx1 = sorted((cx - s * r * 1.05, cx - s * r * 1.50))
    d.ellipse((tx0, cy - r * 0.34, tx1, cy + r * 0.30), fill=HAIR, outline=INK, width=max(4, r * 0.09))
    # neck with chin shadow
    _cap(d, [(cx - s * r * 0.02, cy + r * 0.82), (cx - s * r * 0.10, cy + r * 1.56)], r * 0.62, SKIN,
         ow=max(4, r * 0.09), hi=False)
    d.ellipse((cx - r * 0.40, cy + r * 0.82, cx + r * 0.40, cy + r * 1.16), fill=SKIN_D)
    # ear with inner fold and lobe
    ex0, ey0 = cx - s * r * 0.88, cy + r * 0.06
    d.ellipse((ex0 - r * 0.24, ey0 - r * 0.29, ex0 + r * 0.24, ey0 + r * 0.29), fill=SKIN, outline=INK,
              width=max(4, r * 0.085))
    d.arc((ex0 - r * 0.10, ey0 - r * 0.17, ex0 + r * 0.13, ey0 + r * 0.14), 250, 110, fill=SKIN_D,
          width=max(3, r * 0.06))
    d.ellipse((ex0 - r * 0.07, ey0 + r * 0.13, ex0 + r * 0.07, ey0 + r * 0.24), fill=_mix(SKIN, (236, 130, 120), 0.25))
    # face, oval with soft jaw
    d.ellipse((cx - r * 1.0, cy - r * 1.06, cx + r * 1.0, cy + r * 1.05), fill=SKIN, outline=INK,
              width=max(5, r * 0.115))
    d.ellipse((cx - s * r * 0.18 - r * 0.62, cy + r * 0.55, cx - s * r * 0.18 + r * 0.62, cy + r * 1.08),
              fill=SKIN)
    # jaw shadow + cheek highlight
    d.arc((cx - r * 0.86, cy - r * 0.50, cx + r * 0.86, cy + r * 0.98), 25 if s > 0 else 155,
          155 if s > 0 else 335, fill=SKIN_D, width=max(3, r * 0.05))
    d.ellipse((cx - r * 0.36, cy - r * 0.86, cx + r * 0.16, cy - r * 0.63), fill=_mix(SKIN, WHITE, 0.30))
    # hair cap, quiff, fringe locks and sideburn
    d.pieslice((cx - r * 1.08, cy - r * 1.22, cx + r * 1.08, cy + r * 0.42), 184, 357, fill=HAIR, outline=INK,
               width=max(5, r * 0.11))
    d.ellipse((cx + s * r * 0.10 - r * 0.58, cy - r * 1.20, cx + s * r * 0.10 + r * 0.58, cy - r * 0.56),
              fill=HAIR, outline=INK, width=max(4, r * 0.075))
    d.ellipse((cx - s * r * 0.32 - r * 0.44, cy - r * 1.06, cx - s * r * 0.32 + r * 0.44, cy - r * 0.52),
              fill=HAIR)
    d.ellipse((cx + s * r * 0.58 - r * 0.30, cy - r * 0.95, cx + s * r * 0.58 + r * 0.30, cy - r * 0.45),
              fill=HAIR)
    d.rounded_rectangle((cx - s * r * 0.99, cy - r * 0.38, cx - s * r * 0.70, cy + r * 0.30), r * 0.10,
                        fill=HAIR, outline=INK, width=max(3, r * 0.06))
    d.arc((cx - r * 0.58, cy - r * 1.14, cx + r * 0.40, cy - r * 0.72), 205, 300, fill=(98, 76, 58),
          width=max(3, r * 0.06))
    d.line([(cx + s * r * 0.20, cy - r * 1.16), (cx + s * r * 0.42, cy - r * 0.78)], fill=(88, 68, 52),
           width=max(2, r * 0.045))
    # coral headband with folded highlight, knot and two wavy tails
    kx, ky = cx - s * r * 0.98, cy - r * 0.34
    for k, (dx, dy, curve) in enumerate(((-0.95, 0.20, 0.12), (-0.78, 0.50, -0.10))):
        pts = [(kx, ky)]
        for i in range(1, 6):
            u = i / 5.0
            pts.append((kx + s * (dx * u) * r, ky + (dy * u + curve * math.sin(math.pi * u)) * r))
        d.line(pts, fill=INK, width=max(7, r * 0.22), joint='curve')
        d.line(pts, fill=BAND, width=max(4, r * 0.13), joint='curve')
        d.line(pts, fill=BAND_D, width=max(2, r * 0.04), joint='curve')
    band = [(cx - r * 1.06, cy - r * 0.57), (cx + r * 1.06, cy - r * 0.62),
            (cx + r * 1.04, cy - r * 0.24), (cx - r * 1.05, cy - r * 0.19)]
    d.polygon(band, fill=BAND, outline=INK, width=max(4, r * 0.09))
    d.line([(cx - r * 0.88, cy - r * 0.47), (cx + r * 0.45, cy - r * 0.51)], fill=_mix(BAND, WHITE, 0.35),
           width=max(3, r * 0.06))
    d.line([(cx - r * 0.92, cy - r * 0.28), (cx + r * 0.55, cy - r * 0.32)], fill=BAND_D, width=max(2, r * 0.045))
    d.ellipse((kx - r * 0.16, ky - r * 0.16, kx + r * 0.16, ky + r * 0.16), fill=BAND, outline=INK,
              width=max(4, r * 0.08))
    d.arc((kx - r * 0.09, ky - r * 0.09, kx + r * 0.09, ky + r * 0.09), 30, 200, fill=_mix(BAND, WHITE, 0.35),
          width=max(2, r * 0.035))
    # eyes and brows: far eye slightly smaller for a 3/4 view
    ey = cy - r * 0.02
    far_x = cx - s * r * 0.18
    near_x = cx + s * r * 0.44
    _brow(d, far_x, ey, r, s, mood, k=0.82)
    _brow(d, near_x, ey, r, s, mood, k=1.0)
    _eye(d, far_x, ey, r, s, mood, blink=blink, k=0.84)
    _eye(d, near_x, ey, r, s, mood, blink=blink, k=1.0)
    # nose: bridge highlight, rounded tip, nostril shadow
    nx, ny = cx + s * r * 0.16, cy + r * 0.30
    d.ellipse((nx - r * 0.14, ny - r * 0.22, nx + r * 0.10, ny - r * 0.02), fill=_mix(SKIN, WHITE, 0.22))
    d.ellipse((nx - r * 0.14, ny - r * 0.08, nx + r * 0.16, ny + r * 0.14), fill=_mix(SKIN, (226, 150, 120), 0.28),
              outline=SKIN_D, width=max(2, r * 0.035))
    d.arc((nx - r * 0.13, ny + r * 0.02, nx + r * 0.15, ny + r * 0.17), 20, 130, fill=INK, width=max(2, r * 0.04))
    # blush and freckles
    for bx in (cx + s * r * 0.48, cx - s * r * 0.22):
        d.ellipse((bx - r * 0.22, cy + r * 0.26, bx + r * 0.22, cy + r * 0.46), fill=_mix(SKIN, (238, 126, 112), 0.28))
    for k in range(3):
        fx = cx + s * r * (0.02 + k * 0.07)
        fy = cy + r * (0.34 - (k % 2) * 0.05)
        d.ellipse((fx - r * 0.022, fy - r * 0.022, fx + r * 0.022, fy + r * 0.022), fill=(188, 128, 98))
    # mouth
    _mouth(d, cx + s * r * 0.18, cy + r * 0.58, r, s, mood, mouth_open, chew)
    # sweat drops when tired
    if mood == 'tired':
        for k in range(2):
            ph = (sweat_t * 1.2 + k * 0.5) % 1
            sx = cx - s * (r * 0.55 + r * 0.28 * k)
            sy = cy - r * 0.15 + ph * r * 1.1
            q = max(2, r * 0.08)
            d.ellipse((sx - q, sy - q, sx + q, sy + q), fill=(126, 200, 255), outline=(90, 160, 220, 180), width=max(1, r * 0.02))


def _torso(d, hip, shoulder, width=86, shirt=True, accent=None):
    """Cream collared shirt with side shading, chest pocket, seams and fabric folds."""
    col = SHIRT if shirt else SKIN
    col_d = SHIRT_D if shirt else SKIN_D
    _cap(d, [hip, shoulder], width, col, ow=8, hi=False)
    dx, dy = shoulder[0] - hip[0], shoulder[1] - hip[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    # side shadow
    d.line([(hip[0] - nx * width * 0.30, hip[1] - ny * width * 0.30),
            (shoulder[0] - nx * width * 0.30, shoulder[1] - ny * width * 0.30)], fill=col_d, width=max(7, width * 0.17))
    # shoulder highlight
    d.line([(hip[0] + nx * width * 0.26, hip[1] + ny * width * 0.26),
            (shoulder[0] + nx * width * 0.24, shoulder[1] + ny * width * 0.24)], fill=_mix(col, WHITE, 0.45),
           width=max(4, width * 0.08))
    if shirt:
        # hem band
        hx0, hy0 = hip[0] - nx * width * 0.44, hip[1] - ny * width * 0.44
        hx1, hy1 = hip[0] + nx * width * 0.44, hip[1] + ny * width * 0.44
        d.line([(hx0, hy0 + 4), (hx1, hy1 + 4)], fill=col_d, width=max(6, width * 0.14))
        # collar ring and open V
        cx = shoulder[0] - nx * 4
        cy = shoulder[1] - ny * 4
        d.ellipse((cx - 26, cy - 10, cx + 26, cy + 16), fill=_mix(SKIN, SKIN_D, 0.25), outline=INK, width=max(3, width * 0.08))
        d.line([(cx - 27, cy + 6), (cx + 2, cy + 34), (cx + 29, cy + 2)], fill=col_d, width=max(7, width * 0.16), joint='curve')
        d.line([(cx - 27, cy + 6), (cx + 2, cy + 34), (cx + 29, cy + 2)], fill=_mix(col, WHITE, 0.55), width=max(3, width * 0.07), joint='curve')
        # chest pocket
        mx, my = (hip[0] + shoulder[0]) / 2, (hip[1] + shoulder[1]) / 2
        px = mx + nx * width * 0.04
        py = my + ny * width * 0.04
        d.rounded_rectangle((px - 16, py - 20, px + 16, py + 18), 5, outline=col_d, width=max(3, width * 0.06))
        d.line([(px - 14, py - 14), (px + 14, py - 14)], fill=col_d, width=max(3, width * 0.055))
        # fabric folds
        for t0, sgn in ((0.28, 1), (0.62, -1)):
            fx = hip[0] + (shoulder[0] - hip[0]) * t0 + nx * sgn * width * 0.25
            fy = hip[1] + (shoulder[1] - hip[1]) * t0 + ny * sgn * width * 0.25
            d.arc((fx - 16, fy - 12, fx + 16, fy + 12), 200 if sgn > 0 else 20, 340 if sgn > 0 else 160,
                  fill=col_d, width=max(2, width * 0.045))


def _arm(d, shoulder, hand, far=False, sleeve=True, bend=30):
    """Upper arm (sleeve with cuff), forearm with wristband, and a hand with thumb."""
    sx, sy = shoulder
    hx, hy = hand
    ex = (sx + hx) / 2 + bend * 0.4
    ey = (sy + hy) / 2 + abs(bend) * 0.8
    elbow = (ex, ey)
    skin = SKIN_D if far else SKIN
    shirt = SHIRT_D if far else SHIRT
    if sleeve:
        mid = (sx + (ex - sx) * 0.60, sy + (ey - sy) * 0.60)
        _cap(d, [shoulder, mid], 36, shirt, ow=7)
        # sleeve cuff
        ux, uy = mid[0] - sx, mid[1] - sy
        ln = math.hypot(ux, uy) or 1
        nx, ny = -uy / ln, ux / ln
        d.line([(mid[0] - nx * 17, mid[1] - ny * 17), (mid[0] + nx * 17, mid[1] + ny * 17)],
               fill=_mix(shirt, INK, 0.25), width=max(5, 8))
        _cap(d, [mid, elbow, hand], 28, skin, ow=7)
        # wristband near the hand
        wx, wy = hand[0] - (hand[0] - elbow[0]) * 0.22, hand[1] - (hand[1] - elbow[1]) * 0.22
        ux2, uy2 = hand[0] - elbow[0], hand[1] - elbow[1]
        ln2 = math.hypot(ux2, uy2) or 1
        px, py = -uy2 / ln2, ux2 / ln2
        d.line([(wx - px * 16, wy - py * 16), (wx + px * 16, wy + py * 16)], fill=INK, width=18)
        d.line([(wx - px * 13, wy - py * 13), (wx + px * 13, wy + py * 13)], fill=BAND, width=11)
    else:
        _cap(d, [shoulder, elbow, hand], 31, skin, ow=7)
        wx, wy = hand[0] - (hand[0] - elbow[0]) * 0.22, hand[1] - (hand[1] - elbow[1]) * 0.22
        ux2, uy2 = hand[0] - elbow[0], hand[1] - elbow[1]
        ln2 = math.hypot(ux2, uy2) or 1
        px, py = -uy2 / ln2, ux2 / ln2
        d.line([(wx - px * 16, wy - py * 16), (wx + px * 16, wy + py * 16)], fill=INK, width=18)
        d.line([(wx - px * 13, wy - py * 13), (wx + px * 13, wy + py * 13)], fill=BAND, width=11)
    # hand + thumb
    _dot(d, hand[0], hand[1], 20, skin, INK, 7)
    tx = hand[0] + (hand[0] - elbow[0]) * 0.05 - (hand[1] - elbow[1]) * 0.04
    ty = hand[1] + (hand[1] - elbow[1]) * 0.05 + (hand[0] - elbow[0]) * 0.04
    d.ellipse((tx - 8, ty - 8, tx + 8, ty + 8), fill=skin, outline=INK, width=4)
    return elbow


def _leg(d, hip, foot, toe_ang, far=False, bend=-1.0):
    """Shorts with side stripe and cuff, skin leg, striped sock, detailed sneaker."""
    l1, l2 = 0.145 * H, 0.145 * H
    ankle = (foot[0], foot[1] - 28)
    knee = _ik(hip, ankle, l1, l2, bend=bend)
    skin = SKIN_D if far else SKIN
    shorts = SHORTS_D if far else SHORTS
    _cap(d, [knee, ankle], 40 if far else 44, skin, ow=7)
    _cap(d, [hip, knee], 48 if far else 54, shorts, ow=7)
    # knee highlight
    _dot(d, knee[0], knee[1], 12 if far else 14, _mix(skin, WHITE, 0.25))
    # shorts leg with side stripe and hem cuff
    midc = ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2)
    _cap(d, [hip, midc], 52 if far else 58, shorts, ow=7)
    dx, dy = midc[0] - hip[0], midc[1] - hip[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    # side stripe
    d.line([(hip[0] + nx * 24, hip[1] + ny * 24), (midc[0] + nx * 26, midc[1] + ny * 26)],
           fill=(236, 226, 204) if not far else (188, 180, 162), width=max(3, 6))
    # hem cuff
    d.line([(midc[0] - dx / ln * 6 - nx * 24, midc[1] - dy / ln * 6 - ny * 24),
            (midc[0] - dx / ln * 6 + nx * 24, midc[1] - dy / ln * 6 + ny * 24)],
           fill=_mix(shorts, WHITE, 0.20), width=max(3, 6))
    _sock_band(d, ankle, knee, far)
    _sneaker(d, ankle, toe_ang, 72, far)
    return knee


def _apron(d, hip, shoulder, width=92):
    """A simple pale-blue apron over the shirt, with neck strap and pocket."""
    dx, dy = shoulder[0] - hip[0], shoulder[1] - hip[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    col = (186, 210, 222)
    col_d = (150, 178, 194)
    # neck strap
    d.line([(shoulder[0] - nx * 28, shoulder[1] - ny * 28 - 4), (shoulder[0] + nx * 8, shoulder[1] + ny * 8 + 10)],
           fill=INK, width=12)
    d.line([(shoulder[0] - nx * 28, shoulder[1] - ny * 28 - 4), (shoulder[0] + nx * 8, shoulder[1] + ny * 8 + 10)],
           fill=col, width=7)
    # bib + skirt
    top = (shoulder[0] - dx / ln * 26, shoulder[1] - dy / ln * 26)
    pts = [(top[0] - nx * width * 0.30, top[1] - ny * width * 0.30),
           (top[0] + nx * width * 0.30, top[1] + ny * width * 0.30),
           (hip[0] + nx * width * 0.38, hip[1] + ny * width * 0.38 + 8),
           (hip[0] - nx * width * 0.38, hip[1] - ny * width * 0.38 + 8)]
    d.polygon(pts, fill=col, outline=INK, width=7)
    # pocket
    mx = (top[0] + hip[0]) / 2
    my = (top[1] + hip[1]) / 2
    d.rounded_rectangle((mx - 20, my - 14, mx + 20, my + 26), 7, outline=col_d, width=5)
    d.line([(mx - 16, my + 2), (mx + 16, my + 2)], fill=col_d, width=4)
    # ties at waist
    d.line([(hip[0] - nx * width * 0.38, hip[1] - ny * width * 0.38 + 8),
            (hip[0] + nx * width * 0.38, hip[1] + ny * width * 0.38 + 8)], fill=col_d, width=6)


# ------------------------------------------------------------------ cycling
def draw_bike(scenes, out, t, lt, p):
    mood = p.get('mood', 'steady')
    cx = float(p.get('x_center', 0.5)) * W
    sky, prog = _sky(scenes, out, p)
    if prog is None:
        prog = 0.0 if mood == 'tired' else (1.0 if mood == 'strong' else 0.5)
    horizon = int(0.66 * H)
    speed = 380.0 if mood == 'tired' else (620.0 if mood == 'strong' else 500.0)
    scroll = speed * t
    _clouds(out, t, prog, y0=0.10 * H, seed=3, count=4, scroll=speed * 0.015)
    hills = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(hills)
    hcol = _mix((116, 132, 168), (150, 104, 104), prog)
    pts = [(-40, horizon)]
    for k in range(9):
        x0 = -40 + k * (W + 80) / 8
        y0 = horizon - (0.10 + 0.06 * math.sin(k * 1.7 + t * 0.15)) * H
        pts += [(x0 - 70, horizon - 0.03 * H), (x0, y0)]
    pts += [(W + 40, horizon), (W + 40, horizon + 20), (-40, horizon + 20)]
    dh.polygon(pts, fill=hcol + (255,))
    out.alpha_composite(hills)
    _city(scenes, out, sky, horizon, scroll * 0.18)
    if scenes.detail:                               # shops and trees along the road, where bare sky showed
        import backdrop as BACK
        row = BACK.shops(sky)
        BACK.slide(out, row, scroll * 0.42, 0.717 * H - row.height)
    layer, d = _start()
    # sun glow and disk
    if sky in ('day', 'dusk'):
        sx = 0.82 * W - (scroll * 0.02) % (W * 1.4)
        sun = (172, 118, 84) if sky == 'dusk' else (255, 238, 170)
        _soft_glow(out, sx, 0.16 * H, 250 if prog > 0.5 else 170, sun, 120)
        d.ellipse((sx - 96, 0.16 * H - 96, sx + 96, 0.16 * H + 96), fill=sun)
        d.ellipse((sx - 68, 0.16 * H - 74, sx + 30, 0.16 * H - 30), fill=_mix(sun, WHITE, 0.35))
    gy = 0.735 * H
    d.rectangle((0, gy - 0.02 * H, W, H), fill=(96, 96, 112))
    d.rectangle((0, gy + 0.035 * H, W, H), fill=(58, 58, 74))
    # wet road reflection streaks
    for k in range(7):
        rx = (k * 170 - scroll * 0.55) % (W + 240) - 120
        col = _mix((140, 156, 190), (255, 186, 110), prog)
        d.rounded_rectangle((rx, gy + 0.045 * H, rx + 120, gy + 0.056 * H), 8, fill=_mix(col, (58, 58, 74), 0.42))
    for k in range(5):
        rx = (k * 260 - scroll * 0.35) % (W + 300) - 150
        d.line([(rx, gy + 0.13 * H), (rx + 150, gy + 0.13 * H)], fill=_mix((100, 104, 126), (160, 110, 78), prog),
               width=7)
    d.line((0, gy - 0.02 * H, W, gy - 0.02 * H), fill=(214, 214, 224), width=8)
    for k in range(-2, 12):
        xx = (k * 180 - scroll) % (W + 360) - 180
        d.rounded_rectangle((xx, gy + 0.082 * H, xx + 96, gy + 0.093 * H), 6, fill=(246, 226, 136))
    # roadside bollards
    for k in range(-1, 5):
        bx = (k * 420 - scroll * 0.85) % (W + 460) - 230
        d.rounded_rectangle((bx, gy - 0.085 * H, bx + 16, gy - 0.02 * H), 6, fill=(228, 228, 234), outline=INK, width=5)
        d.rectangle((bx, gy - 0.066 * H, bx + 16, gy - 0.05 * H), fill=BAND)
    # lamp posts scrolling
    for k in range(-1, 5):
        lx = (k * 380 - scroll * 0.9) % (W + 420) - 210
        d.rectangle((lx - 9, 0.36 * H, lx + 9, gy - 0.02 * H), fill=(44, 46, 62))
        d.arc((lx - 10, 0.32 * H, lx + 96, 0.40 * H), 180, 300, fill=(44, 46, 62), width=14)
        d.ellipse((lx + 62, 0.335 * H, lx + 96, 0.365 * H), fill=(255, 226, 160))
    if mood == 'strong':
        _warm_glow(out, cx, gy - 0.20 * H, 360, GOLD, 0.8)
    if _has_sprite('bike', mood):
        _present(out, layer, p, t)
        _composite_sprite(out, 'bike', mood, t, float(p.get('x_center', 0.5)))
        _finish(out, p, t, prog, 0.34, True,
                beams=[(0.78 * W, 0.10 * H, 0.48 * W, 0.80 * H, 150, 330, (255, 232, 184), 34)] if prog > 0.55 else None)
        return {}
    R = 0.098 * H
    rear = (cx - 0.155 * W, gy - R)
    front = (cx + 0.185 * W, gy - R)
    # soft ground shadow
    _shadow(d, cx, gy + 8, 0.26 * W, 34, 60)
    # wheels
    for wx, wy in (rear, front):
        d.ellipse((wx - R, wy - R, wx + R, wy + R), fill=(32, 32, 42), outline=INK, width=24)
        d.ellipse((wx - R + 26, wy - R + 26, wx + R - 26, wy + R - 26), outline=(210, 214, 224), width=10)
        for k in range(12):
            a = -t * speed / R + k * math.pi / 6
            d.line((wx, wy, wx + (R - 34) * math.cos(a), wy + (R - 34) * math.sin(a)), fill=(236, 238, 244), width=4)
        _dot(d, wx, wy, 18, (150, 154, 170), INK, 6)
    # frame with highlight and outline
    crank = (cx - 0.005 * W, gy - R - 0.015 * H)
    seat = (cx - 0.085 * W, gy - R - 0.235 * H)
    headt = (cx + 0.115 * W, gy - R - 0.225 * H)
    bar = (cx + 0.155 * W, gy - R - 0.275 * H)
    frame_col = (34, 162, 176) if mood != 'tired' else (92, 122, 152)
    segs = [(rear, seat), (seat, crank), (crank, rear), (seat, headt), (headt, crank), (headt, front),
            (headt, bar), (bar, (bar[0] + 0.05 * W, bar[1] + 0.022 * H))]
    for a, b in segs:
        d.line((a, b), fill=INK, width=22)
    for a, b in segs:
        d.line((a, b), fill=frame_col, width=12)
    for a, b in segs[1::2]:
        d.line((a, b), fill=_mix(frame_col, WHITE, 0.35), width=4)
    # chainring and chain
    d.ellipse((crank[0] - 58, crank[1] - 58, crank[0] + 58, crank[1] + 58), fill=(200, 204, 214), outline=INK, width=9)
    d.ellipse((crank[0] - 26, crank[1] - 26, crank[0] + 26, crank[1] + 26), fill=(120, 124, 138), outline=INK, width=6)
    d.line((rear[0], rear[1] - 26, crank[0], crank[1] - 50), fill=INK, width=7)
    d.line((rear[0], rear[1] + 26, crank[0], crank[1] + 50), fill=INK, width=7)
    # seat
    d.rounded_rectangle((seat[0] - 58, seat[1] - 24, seat[0] + 48, seat[1] + 8), 14, fill=INK)
    d.rounded_rectangle((seat[0] - 52, seat[1] - 20, seat[0] + 40, seat[1] + 2), 10, fill=(64, 52, 48))
    # handlebar grip
    d.line((bar[0], bar[1], bar[0] + 0.05 * W, bar[1] + 0.022 * H), fill=INK, width=24)
    d.line((bar[0] + 4, bar[1] + 4, bar[0] + 0.045 * W, bar[1] + 0.023 * H), fill=(70, 70, 84), width=12)
    # pedals and legs
    cad = 3.6 if mood == 'tired' else (6.2 if mood == 'strong' else 5.0)
    ang = t * cad
    r_crank = 0.048 * H
    p_near = (crank[0] + r_crank * math.cos(ang), crank[1] + r_crank * math.sin(ang))
    p_far = (crank[0] - r_crank * math.cos(ang), crank[1] - r_crank * math.sin(ang))
    for pp in (p_far, p_near):
        d.line((crank, pp), fill=INK, width=16)
        d.rounded_rectangle((pp[0] - 34, pp[1] - 8, pp[0] + 34, pp[1] + 8), 6, fill=(56, 56, 70), outline=INK, width=5)
    hip = (seat[0] + 8, seat[1] - 22)
    lean = 0.115 if mood == 'tired' else (0.065 if mood == 'strong' else 0.085)
    shoulder = (hip[0] + lean * W, hip[1] - 0.19 * H)
    hand_pos = (bar[0] + 0.022 * W, bar[1] + 0.012 * H)
    # far arm
    _arm(d, (shoulder[0] - 12, shoulder[1] - 8), (hand_pos[0] - 10, hand_pos[1] - 10), far=True, bend=-10)
    # far leg
    _leg(d, (hip[0] - 6, hip[1] - 4), p_far, 0.12, far=True)
    # torso and shorts
    _torso(d, hip, shoulder, width=84)
    # head
    hx = shoulder[0] + 0.036 * W + (0.02 * W if mood == 'tired' else 0.0)
    hy = shoulder[1] - 0.052 * H + (0.012 * H if mood == 'tired' else 0.0)
    _head(d, hx, hy, 0.050 * H, mood, face_right=True, mouth_open=0.55 if mood == 'tired' else 0.0, sweat_t=t)
    # near leg and near arm
    _leg(d, hip, p_near, 0.12, far=False)
    _arm(d, shoulder, hand_pos, far=False, bend=-14)
    # motion lines
    if mood == 'tired':
        for k in range(3):
            x0 = hx + 0.065 * W + 16 * k
            y0 = hy - 46 - 16 * k
            d.line((x0, y0, x0 + 40, y0 - 22), fill=RED, width=7)
    elif mood == 'strong':
        for k in range(4):
            y0 = gy - 0.27 * H + k * 48
            d.line((cx - 0.35 * W - 34 * k, y0, cx - 0.24 * W - 34 * k, y0), fill=GOLD, width=8)
    _present(out, layer, p, t)
    _finish(out, p, t, prog, 0.34, True,
            beams=[(0.78 * W, 0.10 * H, 0.48 * W, 0.80 * H, 150, 330, (255, 232, 184), 34)] if prog > 0.55 else None)
    return {}


# ------------------------------------------------------------------ swimming
def draw_swim(scenes, out, t, lt, p):
    mood = p.get('mood', 'steady')
    cx = float(p.get('x_center', 0.5)) * W
    prog = p.get('sky_f', 0.5 if mood != 'tired' else 0.0)
    top = _mix((170, 232, 240), (255, 206, 160), prog * 0.55)
    bot = _mix((30, 124, 176), (58, 132, 158), prog * 0.4)
    img = Image.new('RGB', (1, H))
    for yy in range(H):
        img.putpixel((0, yy), _mix(top, bot, min(1.0, yy / H)))
    out.alpha_composite(img.resize((W, H)).convert('RGBA'))
    # soft daylight from the hall windows
    for k in range(3):
        _soft_glow(out, 175 + k * 340, 0.10 * H, 190, _mix((200, 235, 255), (255, 220, 160), prog), 80)
    layer, d = _start()
    # pool hall wall with windows
    d.rectangle((0, 0, W, 0.20 * H), fill=_mix((236, 244, 246), (255, 228, 196), prog * 0.5))
    for x0 in range(0, W, 120):
        d.line((x0, 0, x0 + 50, 0.20 * H), fill=(216, 228, 232), width=5)
    for k in range(3):
        wx0 = 80 + k * 340
        d.rounded_rectangle((wx0, 36, wx0 + 190, 0.16 * H), 20, fill=_mix((180, 225, 245), (255, 190, 130), prog * 0.7), outline=INK, width=9)
        d.line(((wx0 + wx1) / 2 if False else wx0 + 95, 36, wx0 + 95, 0.16 * H), fill=INK, width=6)
        d.line((wx0 + 8, 0.09 * H, wx0 + 182, 0.09 * H), fill=INK, width=5)
        d.arc((wx0 + 30, 40, wx0 + 140, 0.15 * H), 200, 340, fill=(255, 255, 255), width=6)
    # hanging ceiling lamps with warm bulbs
    for k in range(4):
        lx = 135 + k * 270
        d.line((lx, 0, lx, 0.044 * H), fill=INK, width=8)
        d.rounded_rectangle((lx - 46, 0.040 * H, lx + 46, 0.070 * H), 16, fill=(42, 52, 66), outline=INK, width=7)
        d.ellipse((lx - 30, 0.058 * H, lx + 30, 0.090 * H), fill=(255, 236, 178), outline=INK, width=5)
    # pool deck edge with tiles
    d.rectangle((0, 0.945 * H, W, H), fill=(228, 224, 212), outline=INK, width=8)
    for k in range(0, W + 60, 120):
        d.line((k, 0.945 * H, k - 28, H), fill=(192, 188, 178), width=5)
    d.line((0, 0.945 * H, W, 0.945 * H), fill=INK, width=8)
    surf = 0.50 * H
    # lane ropes
    for yy, col in ((0.245 * H, RED), (0.83 * H, (250, 190, 50))):
        d.line((0, yy, W, yy), fill=(236, 244, 248), width=7)
        for k in range(12):
            x0 = (k * 120 - t * 90 * (1 if mood != 'tired' else -1)) % (W + 120) - 60
            _dot(d, x0, yy, 25, col, INK, 5)
    # water surface waves and caustics
    pts = []
    for xx in range(0, W + 20, 20):
        yy = surf + 16 * math.sin(xx / 130.0 + t * 5.0)
        pts.append((xx, yy))
    d.line(pts, fill=(234, 252, 255), width=9)
    for k in range(5):
        yy = surf + 74 + k * 128
        cx0 = (k * 150 + t * 60) % 400
        d.arc((-200 + cx0, yy, W + 200, yy + 110), 200, 340, fill=(150, 222, 240), width=6)
    # shimmering caustic patches on the water
    for k in range(12):
        ph = (t * 0.35 + k * 0.137) % 1.0
        px = (k * 173 + 40 * math.sin(t * 0.9 + k)) % W
        py = surf + 46 + (k % 5) * 82 + 10 * math.sin(t * 2.1 + k)
        rw = 30 + 40 * ph
        d.arc((px - rw, py - rw * 0.32, px + rw, py + rw * 0.32), 200, 340,
              fill=_mix((190, 240, 250), (255, 236, 200), prog), width=4)
    # rope lane number tiles on the wall
    for k, label in enumerate(('1', '2', '3')):
        lx = 250 + k * 300
        d.rounded_rectangle((lx - 26, 0.185 * H, lx + 26, 0.215 * H), 8, fill=(40, 52, 66), outline=INK, width=5)
        d.rectangle((lx - 8, 0.193 * H, lx + 8, 0.207 * H), fill=(250, 230, 160))
    if _has_sprite('swim', mood):
        _present(out, layer, p, t)
        _composite_sprite(out, 'swim', mood, t, float(p.get('x_center', 0.5)))
        _finish(out, p, t, prog, 0.32, True,
                beams=[(60, 0.14 * H, 360, 0.86 * H, 170, 430, (255, 248, 224), 44),
                       (400, 0.14 * H, 650, 0.86 * H, 150, 380, (255, 248, 224), 34),
                       (760, 0.14 * H, 930, 0.86 * H, 130, 330, (255, 240, 206), 36)])
        return {}
    # swimmer
    T = 1.15 if mood == 'tired' else (1.5 if mood == 'strong' else 1.35)
    a = 2 * math.pi * (t / T)
    by = surf + 28 + (14 * math.sin(a * 2) if mood == 'tired' else 4 * math.sin(a))
    kick = math.sin(a * 2)
    _shadow(d, cx, by + 230, 0.28 * W, 28, 40)
    # legs behind
    for k, (off, far) in enumerate(((20, True), (-20, False))):
        hx, hy = cx - 0.13 * W, by + 20 + off
        ank = (cx - 0.34 * W, by + 34 + off * 0.5 + kick * 48 * (1 if k == 0 else -1))
        knee = ((hx + ank[0]) / 2, (hy + ank[1]) / 2 + 10 + (kick * 20 if k == 0 else -kick * 20))
        _cap(d, [(hx, hy), knee, ank], 48 if far else 54, SHORTS_D if far else SHORTS, ow=7)
        _cap(d, [knee, ank], 38 if far else 42, SKIN_D if far else SKIN, ow=7)
        _sneaker(d, ank, 0.25, 60, far)
    # torso (swimsuit)
    _cap(d, [(cx - 0.145 * W, by + 26), (cx + 0.02 * W, by + 6)], 90, SKIN_D, ow=8)
    _cap(d, [(cx - 0.145 * W, by + 26), (cx - 0.03 * W, by + 12)], 78, SHORTS, ow=8)
    # shoulders and neck
    sh = (cx + 0.015 * W, by + 2)
    # arms: windmill stroke
    for k, (ph, far) in enumerate(((math.pi, True), (0.0, False))):
        th = a + ph
        ux, uy = math.cos(th), math.sin(th)
        if uy < 0:
            elbow = (sh[0] + 0.10 * W * (0.4 + 0.6 * max(0, ux)), sh[1] - 0.115 * H * (0.35 + abs(uy)))
            hand = (elbow[0] + 0.095 * W * max(0.1, ux + 0.4), elbow[1] - 0.05 * H * (0.4 + abs(uy)))
        else:
            elbow = (sh[0] - 0.085 * W * ux, sh[1] + 0.065 * H * uy)
            hand = (sh[0] - 0.175 * W * ux, sh[1] + 0.045 * H * uy + 28)
        skin = SKIN_D if far else SKIN
        _cap(d, [sh, elbow, hand], 34 if far else 38, skin, ow=7)
        _dot(d, hand[0], hand[1], 20, skin, INK, 7)
    # head with red cap/headband and goggles
    head_lift = 54 if mood == 'tired' else (8 if mood == 'strong' else 24)
    hx = cx + 0.115 * W
    hy = by - 30 - head_lift * (0.5 + 0.5 * math.sin(a + 1.2))
    _head(d, hx, hy, 0.050 * H, mood, face_right=True, mouth_open=0.9 if mood == 'tired' else 0.1, sweat_t=t)
    # goggles
    d.line((hx - 36, hy - 2, hx + 58, hy - 2), fill=INK, width=12)
    d.rounded_rectangle((hx + 22, hy - 22, hx + 66, hy + 12), 12, fill=(150, 235, 255), outline=INK, width=6)
    d.line((hx + 30, hy - 12, hx + 44, hy - 4), fill=WHITE, width=5)
    # splash / bubbles
    rnd = random.Random(5)
    for k in range(18 if mood == 'tired' else 9):
        px = cx + rnd.uniform(-0.34, 0.27) * W
        ph = (t * (1.7 if mood == 'tired' else 0.8) + rnd.random()) % 1
        py = surf - 22 * math.sin(ph * math.pi) - 44 * ph * (2 if mood == 'tired' else 1)
        r = 6 + 18 * ph * (1.2 if mood == 'tired' else 0.8)
        d.ellipse((px - r, py - r, px + r, py + r), outline=(240, 252, 255), width=4)
    if mood == 'strong':
        _warm_glow(out, cx + 0.02 * W, by - 0.02 * H, 300, GOLD, 0.7)
    elif mood == 'tired':
        d.line((hx + 50, hy - 70, hx + 96, hy - 112), fill=RED, width=8)
    _present(out, layer, p, t)
    _finish(out, p, t, prog, 0.32, True,
            beams=[(60, 0.14 * H, 360, 0.86 * H, 170, 430, (255, 248, 224), 44),
                   (400, 0.14 * H, 650, 0.86 * H, 150, 380, (255, 248, 224), 34),
                   (760, 0.14 * H, 930, 0.86 * H, 130, 330, (255, 240, 206), 36)])
    return {}


# ------------------------------------------------------------------ squats
def draw_squat(scenes, out, t, lt, p):
    mood = p.get('mood', 'steady')
    cx = float(p.get('x_center', 0.5)) * W
    sky, prog = _sky(scenes, out, p)
    if prog is None:
        prog = 0.0 if mood == 'tired' else (1.0 if mood == 'strong' else 0.5)
    horizon = int(0.68 * H)
    _clouds(out, t, prog, y0=0.08 * H, seed=8, count=3, scroll=6.0)
    _soft_glow(out, 0.80 * W, 0.14 * H, 240, _mix((255, 232, 170), (255, 176, 100), prog), 110)
    _city(scenes, out, sky, horizon, t * 12)
    layer, d = _start()
    gy = 0.765 * H
    d.rectangle((0, gy - 0.015 * H, W, H), fill=(114, 110, 124))
    d.rectangle((0, gy + 0.03 * H, W, H), fill=(68, 66, 82))
    # terrace railing, string lights and plants
    for k in range(-1, 9):
        rx = k * 150
        d.line((rx, 0.585 * H, rx, 0.68 * H), fill=(54, 58, 74), width=8)
    d.line((0, 0.60 * H, W, 0.60 * H), fill=(62, 66, 84), width=9)
    d.line((0, 0.645 * H, W, 0.645 * H), fill=(52, 56, 72), width=6)
    for k in range(8):
        lx0, lx1 = 20 + k * 150, 170 + k * 150
        d.arc((lx0, 0.42 * H, lx1, 0.54 * H), 15, 165, fill=(42, 44, 58), width=5)
        bx = (lx0 + lx1) / 2
        d.line((bx, 0.48 * H, bx, 0.505 * H), fill=(42, 44, 58), width=4)
        d.ellipse((bx - 13, 0.50 * H, bx + 13, 0.53 * H), fill=(255, 232, 168), outline=(120, 100, 60), width=4)
    for sx in (cx - 0.42 * W, cx + 0.44 * W):
        d.rounded_rectangle((sx - 44, gy - 112, sx + 44, gy - 38), 14, fill=(176, 108, 72), outline=INK, width=8)
        for k in range(5):
            ang = -0.8 + k * 0.4
            d.ellipse((sx + 44 * math.sin(ang) - 26, gy - 168 + 22 * math.cos(ang) - 16,
                       sx + 44 * math.sin(ang) + 26, gy - 168 + 22 * math.cos(ang) + 16),
                      fill=(74, 156, 82), outline=INK, width=5)
    # perspective floor tiles
    for k in range(-4, 10):
        x0 = cx + (k - 2.5) * 140
        d.line((x0, gy - 0.015 * H, cx + (k - 2.5) * 260, H), fill=(96, 92, 108), width=4)
    for ry in (0.80 * H, 0.85 * H, 0.91 * H, 0.975 * H):
        d.line((0, ry, W, ry), fill=(96, 92, 108), width=4)
    # towel, water bottle and kettlebell
    d.rounded_rectangle((cx + 0.31 * W, gy + 40, cx + 0.43 * W, gy + 106), 10, fill=(236, 136, 112), outline=INK, width=7)
    d.line((cx + 0.33 * W, gy + 62, cx + 0.41 * W, gy + 62), fill=(255, 220, 206), width=5)
    bx0 = cx - 0.40 * W
    d.rounded_rectangle((bx0, gy - 118, bx0 + 54, gy - 18), 14, fill=(120, 198, 236), outline=INK, width=8)
    d.rounded_rectangle((bx0 + 10, gy - 150, bx0 + 44, gy - 108), 10, fill=(64, 72, 92), outline=INK, width=7)
    d.rectangle((bx0 + 8, gy - 78, bx0 + 46, gy - 46), fill=(232, 246, 252))
    kx = cx - 0.25 * W
    d.ellipse((kx - 58, gy - 18, kx + 58, gy + 52), fill=(52, 58, 74), outline=INK, width=8)
    d.arc((kx - 42, gy - 86, kx + 42, gy + 6), 190, 350, fill=INK, width=22)
    d.arc((kx - 42, gy - 86, kx + 42, gy + 6), 190, 350, fill=(98, 106, 126), width=11)
    # detailed mat
    d.rounded_rectangle((cx - 0.32 * W, gy - 28, cx + 0.34 * W, gy + 62), 34, fill=(36, 156, 148), outline=INK, width=10)
    d.rounded_rectangle((cx - 0.29 * W, gy - 16, cx + 0.31 * W, gy + 48), 24, outline=(90, 224, 210), width=5)
    for k in range(-3, 4):
        d.line((cx + k * 92, gy - 10, cx + k * 92, gy + 44), fill=(28, 132, 126), width=4)
    if mood == 'strong':
        _warm_glow(out, cx, gy - 0.24 * H, 380, GOLD, 0.75)
    if _has_sprite('squat', mood):
        _present(out, layer, p, t)
        _composite_sprite(out, 'squat', mood, t, float(p.get('x_center', 0.5)))
        _finish(out, p, t, prog, 0.34, True,
                beams=[(0.86 * W, 0.05 * H, 0.58 * W, 0.82 * H, 170, 440, (255, 236, 190), 36)] if prog > 0.3 else None)
        return {}
    T = 1.9 if mood == 'tired' else (1.55 if mood == 'strong' else 1.7)
    depth = 0.5 + 0.5 * math.sin(2 * math.pi * t / T)
    if mood == 'tired':
        depth *= 0.86
        depth += 0.03 * math.sin(t * 23)
    foot_far = (cx + 0.028 * W, gy - 28)
    foot_near = (cx + 0.082 * W, gy - 16)
    hip = (cx - 0.055 * W + 0.07 * W * depth, gy - 0.36 * H + 0.155 * H * depth)
    _shadow(d, cx + 0.03 * W, gy + 4, 0.20 * W * (1 - depth * 0.25), 24, 70)
    lean = math.radians(8 + 34 * depth + (10 if mood == 'tired' else 0))
    torso_len = 0.19 * H
    sh = (hip[0] + torso_len * math.sin(lean), hip[1] - torso_len * math.cos(lean))
    # far leg
    _leg(d, (hip[0] - 14, hip[1] - 8), foot_far, -0.05, far=True)
    # arms: far arm
    arm_ang = math.radians(12 - 82 * depth + (8 if mood == 'tired' else 0))
    def arm_points(sh0):
        e = (sh0[0] + 0.095 * H * math.cos(arm_ang), sh0[1] + 0.085 * H * math.sin(arm_ang) + 18 * depth)
        w = (e[0] + 0.085 * H * math.cos(arm_ang + 0.4), e[1] + 0.075 * H * math.sin(arm_ang + 0.4))
        return e, w
    ef, wf = arm_points((sh[0] - 12, sh[1] + 6))
    _cap(d, [(sh[0] - 12, sh[1] + 6), ef, wf], 30, SKIN_D, ow=7)
    _dot(d, wf[0], wf[1], 18, SKIN_D, INK, 6)
    # torso
    _torso(d, hip, sh, width=88)
    head = (sh[0] + 0.036 * H * math.sin(lean + 0.3), sh[1] - 0.068 * H)
    # near arm
    en, wn = arm_points(sh)
    _cap(d, [sh, en, wn], 34, SKIN, ow=7)
    _dot(d, wn[0], wn[1], 20, SKIN, INK, 7)
    _head(d, head[0], head[1], 0.052 * H, mood, face_right=True, sweat_t=t,
          mouth_open=0.55 * depth if mood == 'tired' else 0.0)
    # near leg
    knee = _leg(d, hip, foot_near, -0.05, far=False)
    if mood == 'tired':
        for k in range(2):
            d.arc((knee[0] - 56 - 18 * k, knee[1] - 56, knee[0] + 56 + 18 * k, knee[1] + 56),
                  200, 330, fill=RED, width=7)
    elif mood == 'strong' and depth > 0.75:
        for k in range(2):
            d.line((head[0] + 74, head[1] - 12 + k * 26, head[0] + 132, head[1] - 22 + k * 26), fill=GOLD, width=7)
    _present(out, layer, p, t)
    _finish(out, p, t, prog, 0.34, True,
            beams=[(0.86 * W, 0.05 * H, 0.58 * W, 0.82 * H, 170, 440, (255, 236, 190), 36)] if prog > 0.3 else None)
    return {}


# ------------------------------------------------------------------ eating
def draw_eat(scenes, out, t, lt, p):
    mood = p.get('mood', 'steady')
    prog = p.get('sky_f', 1.0 if mood == 'strong' else 0.0)
    day = int(p.get('day', 1))
    cx = float(p.get('x_center', 0.5)) * W
    wall_top = _mix((242, 230, 212), (255, 218, 174), prog * 0.6)
    wall_bot = _mix((212, 196, 178), (238, 184, 136), prog * 0.6)
    img = Image.new('RGB', (1, H))
    for yy in range(H):
        img.putpixel((0, yy), _mix(wall_top, wall_bot, yy / H))
    out.alpha_composite(img.resize((W, H)).convert('RGBA'))
    lamp_x = cx + 0.20 * W
    lamp_y = 0.235 * H
    _soft_glow(out, lamp_x, lamp_y + 40, 300, _mix((255, 224, 168), (255, 196, 120), prog), 125)
    layer, d = _start()
    # tiled backsplash behind the table
    for ty0 in range(int(0.47 * H), int(0.585 * H), 46):
        d.line((0, ty0, W, ty0), fill=_mix((226, 214, 196), (238, 206, 172), prog), width=3)
    for k in range(0, W + 80, 86):
        d.line((k, 0.47 * H, k + 26, 0.585 * H), fill=_mix((226, 214, 196), (238, 206, 172), prog), width=3)
    # wall shelf with jars, plates and a little plant
    shx0, shx1, shy = cx - 0.40 * W, cx - 0.06 * W, 0.325 * H
    d.rounded_rectangle((shx0, shy, shx1, shy + 18), 6, fill=(158, 104, 66), outline=INK, width=7)
    for k, (jw, jh, col) in enumerate(((44, 70, (214, 156, 96)), (38, 52, (150, 190, 140)), (34, 82, (196, 112, 92)))):
        jx = shx0 + 34 + k * 62
        d.rounded_rectangle((jx, shy - jh, jx + jw, shy), 8, fill=col, outline=INK, width=6)
        d.rounded_rectangle((jx + 5, shy - jh - 10, jx + jw - 5, shy - jh + 4), 4, fill=(92, 82, 72), outline=INK, width=5)
        d.rectangle((jx + 6, shy - jh * 0.58, jx + jw - 6, shy - jh * 0.38), fill=(244, 236, 218))
    for k in range(3):
        d.ellipse((shx1 - 110 + k * 16, shy - 72 - k * 4, shx1 - 42 + k * 16, shy - 12 - k * 4),
                  fill=(244, 244, 238), outline=INK, width=6)
    # framed picture on the wall
    fx0, fy0, fx1, fy1 = cx - 0.40 * W, 0.13 * H, cx - 0.12 * W, 0.27 * H
    d.rounded_rectangle((fx0, fy0, fx1, fy1), 10, fill=_mix((118, 154, 186), (236, 160, 96), prog), outline=INK, width=10)
    d.polygon([(fx0 + 12, fy1 - 12), (fx0 + 86, fy0 + 92), (fx0 + 148, fy1 - 62), (fx0 + 210, fy0 + 80),
               (fx1 - 12, fy1 - 12)], fill=(86, 140, 104), outline=INK, width=5)
    d.ellipse((fx1 - 74, fy0 + 26, fx1 - 40, fy0 + 60), fill=(255, 238, 176), outline=INK, width=4)
    # wainscot
    d.rectangle((0, 0.645 * H, W, 0.70 * H), fill=_mix((222, 208, 190), (230, 194, 158), prog))
    d.line((0, 0.645 * H, W, 0.645 * H), fill=INK, width=8)
    # window with sky, curtains, plant
    wx0, wy0, wx1, wy1 = cx + 0.115 * W, 0.14 * H, cx + 0.405 * W, 0.43 * H
    sky_col = _mix((150, 192, 236), (255, 172, 98), prog)
    d.rounded_rectangle((wx0, wy0, wx1, wy1), 16, fill=sky_col, outline=INK, width=16)
    d.line(((wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1), fill=INK, width=10)
    d.line((wx0, (wy0 + wy1) / 2, wx1, (wy0 + wy1) / 2), fill=INK, width=10)
    # little clouds
    d.ellipse((wx0 + 28, wy0 + 44, wx0 + 104, wy0 + 96), fill=(255, 255, 255))
    d.ellipse((wx0 + 74, wy0 + 26, wx0 + 160, wy0 + 92), fill=(255, 255, 255))
    if prog > 0.5:
        d.ellipse((wx1 - 116, wy0 + 54, wx1 - 34, wy0 + 136), fill=(255, 226, 150))
    # curtains
    for sx0, sx1 in ((wx0 - 42, wx0 + 16), (wx1 - 16, wx1 + 42)):
        d.rounded_rectangle((sx0, wy0 - 18, sx1, wy1 + 22), 14, fill=_mix((190, 92, 72), (214, 112, 76), prog), outline=INK, width=9)
    # potted plant on sill
    d.rounded_rectangle((wx0 + 24, wy1 - 6, wx0 + 92, wy1 + 44), 8, fill=(170, 104, 72), outline=INK, width=7)
    for k in range(4):
        ang = -0.6 + k * 0.4
        d.ellipse((wx0 + 50 + 34 * math.sin(ang) - 20, wy1 - 70 + 16 * math.cos(ang) - 12,
                   wx0 + 50 + 34 * math.sin(ang) + 20, wy1 - 70 + 16 * math.cos(ang) + 12),
                  fill=(74, 156, 82), outline=INK, width=5)
    # floor and chair
    d.rectangle((0, 0.735 * H, W, H), fill=(160, 118, 86))
    d.line((0, 0.735 * H, W, 0.735 * H), fill=INK, width=10)
    for k in range(0, W, 150):
        d.line((k, 0.735 * H, k - 80, H), fill=(140, 100, 70), width=5)
    for ry in (0.84 * H, 0.90 * H, 0.96 * H):
        d.line((0, ry, W, ry), fill=(140, 100, 70), width=4)
    # pendant lamp above the table
    d.line((lamp_x, 0, lamp_x, lamp_y - 46), fill=INK, width=7)
    d.polygon([(lamp_x - 26, lamp_y - 50), (lamp_x + 26, lamp_y - 50), (lamp_x + 76, lamp_y + 24),
               (lamp_x - 76, lamp_y + 24)], fill=_mix((214, 118, 86), (238, 148, 86), prog), outline=INK, width=9)
    d.ellipse((lamp_x - 36, lamp_y + 2, lamp_x + 36, lamp_y + 46), fill=(255, 240, 190), outline=INK, width=6)
    if _has_sprite('eat', mood):
        _present(out, layer, p, t)
        if mood == 'strong':
            _warm_glow(out, cx, 0.56 * H, 360, GOLD, 0.65)
        _composite_sprite(out, 'eat', mood, t, float(p.get('x_center', 0.5)))
        _finish(out, p, t, prog, 0.33, True,
                beams=[(cx + 0.115 * W, 0.15 * H, cx + 0.10 * W, 0.86 * H, 190, 430, (255, 246, 220), 46),
                       (cx - 0.08 * W, 0.24 * H, cx + 0.14 * W, 0.82 * H, 90, 260, (255, 224, 164), 32)])
        return {}
    chair_x = cx - 0.16 * W
    d.rounded_rectangle((chair_x - 96, 0.60 * H, chair_x + 86, 0.64 * H), 18, fill=(132, 92, 62), outline=INK, width=10)
    d.rounded_rectangle((chair_x - 112, 0.37 * H, chair_x - 72, 0.805 * H), 16, fill=(132, 92, 62), outline=INK, width=10)
    d.line((chair_x - 98, 0.40 * H, chair_x - 98, 0.77 * H), fill=(168, 124, 88), width=6)
    for lx in (chair_x - 84, chair_x + 62):
        d.rounded_rectangle((lx, 0.64 * H, lx + 24, 0.805 * H), 8, fill=(112, 76, 50), outline=INK, width=7)
    # table
    tx0, tx1, ty = cx + 0.02 * W, cx + 0.48 * W, 0.585 * H
    d.rounded_rectangle((tx0, ty, tx1, ty + 46), 12, fill=(166, 112, 70), outline=INK, width=11)
    d.line((tx0 + 16, ty + 14, tx1 - 16, ty + 14), fill=(204, 150, 102), width=6)
    # checkered table runner
    for k in range(6):
        col = (236, 226, 204) if k % 2 == 0 else _mix((214, 118, 92), (238, 144, 96), prog)
        d.rectangle((tx0 + 60 + k * 54, ty - 6, tx0 + 114 + k * 54, ty + 8), fill=col, outline=INK, width=3)
    for lx in (tx0 + 38, tx1 - 70):
        d.rounded_rectangle((lx, ty + 46, lx + 30, 0.805 * H), 8, fill=(132, 86, 54), outline=INK, width=9)
    # soft shadow of the bowl on the table
    d.ellipse((cx + 0.055 * W, ty - 8, cx + 0.415 * W, ty + 26), fill=(126, 84, 52, 120))
    # person: seated
    hip = (cx - 0.13 * W, 0.555 * H)
    slump = 0.03 * H if mood == 'tired' else 0.0
    shoulder = (hip[0] + 0.035 * W + slump, hip[1] - 0.175 * H + slump)
    # far leg
    knee_f = (cx + 0.012 * W, 0.605 * H)
    foot_f = (cx + 0.055 * W, 0.75 * H)
    _cap(d, [hip, knee_f, foot_f], 44, SKIN_D, ow=8)
    _sock_band(d, foot_f, knee_f, True)
    _sneaker(d, foot_f, 0.04, 66, True)
    # torso
    _torso(d, hip, shoulder, width=92)
    _apron(d, hip, shoulder, width=92)
    # near leg
    knee_n = (cx + 0.004 * W, 0.62 * H)
    foot_n = (cx + 0.042 * W, 0.772 * H)
    _cap(d, [hip, knee_n, foot_n], 50, SKIN, ow=8)
    _cap(d, [hip, ((hip[0] + knee_n[0]) / 2, (hip[1] + knee_n[1]) / 2)], 60, SHORTS, ow=8)
    _sock_band(d, foot_n, knee_n, False)
    _sneaker(d, foot_n, 0.04, 72, False)
    # bowl of vegetables (day1 plain beige, day100 colourful)
    bowl = (cx + 0.235 * W, ty - 8)
    full = 1 if (day >= 100 or mood == 'strong') else 0.7
    d.ellipse((bowl[0] - 150, bowl[1] - 40, bowl[0] + 150, bowl[1] + 74), fill=(210, 210, 204), outline=INK, width=9)
    d.ellipse((bowl[0] - 144, bowl[1] - 68, bowl[0] + 144, bowl[1] + 48), fill=(250, 250, 244), outline=INK, width=10)
    d.ellipse((bowl[0] - 120, bowl[1] - 52, bowl[0] + 120, bowl[1] + 28), fill=_mix((236, 222, 180), (250, 246, 234), 0.55 if full < 1 else 0.9))
    rnd = random.Random(21)
    if full < 1:
        # plain beige meal: pasta/potato pieces
        for k in range(10):
            fx = bowl[0] + rnd.uniform(-90, 90)
            fy = bowl[1] - 14 + rnd.uniform(-22, 8)
            r = rnd.uniform(16, 24)
            d.ellipse((fx - r, fy - r * 0.7, fx + r, fy + r * 0.7), fill=(228, 208, 154), outline=INK, width=5)
    else:
        cols = [(76, 172, 78), (44, 140, 66), (250, 158, 56), (238, 88, 76), (168, 210, 84), (96, 190, 96)]
        for k in range(22):
            ang = k * 0.9
            rad = (k / 22) ** 0.5 * 104
            fx = bowl[0] + rad * math.cos(ang)
            fy = bowl[1] - 18 + rad * 0.35 * math.sin(ang)
            col = cols[k % len(cols)]
            r = rnd.uniform(15, 24)
            if k % 4 == 0:
                d.ellipse((fx - r, fy - r, fx + r, fy + r), fill=col, outline=INK, width=5)
                d.ellipse((fx - r * 0.4, fy - r * 0.45, fx + r * 0.15, fy - r * 0.05), fill=_mix(col, WHITE, 0.35))
            else:
                d.ellipse((fx - r, fy - r * 0.65, fx + r, fy + r * 0.65), fill=col, outline=INK, width=5)
    # steam
    for k in range(3):
        ph = (t * 0.7 + k / 3.0) % 1
        sx = bowl[0] - 60 + 60 * k
        sy = bowl[1] - 90 - ph * 160
        rr = 22 + 24 * ph
        d.arc((sx - rr, sy - rr, sx + rr, sy + rr), 200, 340, fill=(255, 255, 255), width=7)
    # glass of water
    gx = tx0 + 70
    d.rounded_rectangle((gx, ty - 104, gx + 58, ty - 6), 8, fill=(206, 236, 248), outline=INK, width=8)
    d.rectangle((gx + 6, ty - 62, gx + 52, ty - 12), fill=(140, 206, 236))
    d.line((gx + 16, ty - 90, gx + 16, ty - 36), fill=WHITE, width=5)
    # fork
    d.line((bowl[0] - 196, ty - 10, bowl[0] - 108, ty - 34), fill=INK, width=10)
    d.line((bowl[0] - 196, ty - 10, bowl[0] - 108, ty - 34), fill=(214, 218, 228), width=4)
    # head and spoon arm
    head = (shoulder[0] + 0.045 * W, shoulder[1] - 0.055 * H)
    mouth = (head[0] + 0.050 * H, head[1] + 0.012 * H)
    T = 1.9 if mood == 'tired' else 2.2
    cyc = (t / T) % 1.0
    if cyc < 0.45:
        u = cyc / 0.45
        sm = u * u * (3 - 2 * u)
    else:
        u = (cyc - 0.45) / 0.55
        sm = 1 - u * u * (3 - 2 * u)
    mouth_open = 0.95 if cyc > 0.33 else 0.0
    chew = 0.5 + 0.5 * math.sin(t * 9)
    blink = 1.0 if (t % 3.4) > 3.25 else 0.0
    _head(d, head[0], head[1], 0.052 * H, mood, face_right=True, mouth_open=mouth_open, chew=chew,
          sweat_t=t, blink=blink)
    bowl_hand = (bowl[0] - 100, bowl[1] - 64)
    target = (mouth[0] + 10, mouth[1] + 4)
    hand = (bowl_hand[0] + (target[0] - bowl_hand[0]) * sm,
            bowl_hand[1] + (target[1] - bowl_hand[1]) * sm - 34 * math.sin(math.pi * sm))
    elbow = _ik(shoulder, (hand[0] - 26, hand[1] + 6), 0.105 * H, 0.105 * H, bend=1.0)
    _cap(d, [shoulder, elbow, hand], 34, SKIN, ow=7)
    _dot(d, hand[0], hand[1], 19, SKIN, INK, 7)
    # spoon and bite
    d.line((hand[0], hand[1], hand[0] + 94, hand[1] - 26), fill=INK, width=15)
    d.line((hand[0], hand[1], hand[0] + 92, hand[1] - 25), fill=(220, 222, 230), width=6)
    d.ellipse((hand[0] + 76, hand[1] - 48, hand[0] + 124, hand[1] - 12), fill=(220, 222, 230), outline=INK, width=6)
    if sm > 0.5:
        d.ellipse((hand[0] + 92, hand[1] - 54, hand[0] + 124, hand[1] - 26), fill=(74, 172, 78), outline=INK, width=5)
    if mood == 'strong':
        _warm_glow(out, cx, 0.56 * H, 360, GOLD, 0.65)
    _present(out, layer, p, t)
    _finish(out, p, t, prog, 0.33, True,
            beams=[(cx + 0.115 * W, 0.15 * H, cx + 0.10 * W, 0.86 * H, 190, 430, (255, 246, 220), 46),
                   (cx - 0.08 * W, 0.24 * H, cx + 0.14 * W, 0.82 * H, 90, 260, (255, 224, 164), 32)])
    return {}


# ------------------------------------------------------------------ plank
def draw_plank(scenes, out, t, lt, p):
    mood = p.get('mood', 'steady')
    cx = float(p.get('x_center', 0.5)) * W
    sky, prog = _sky(scenes, out, p)
    if prog is None:
        prog = 0.0 if mood == 'tired' else (1.0 if mood == 'strong' else 0.5)
    horizon = int(0.66 * H)
    _clouds(out, t, prog, y0=0.08 * H, seed=12, count=3, scroll=5.0)
    _soft_glow(out, 0.18 * W, 0.14 * H, 240, _mix((255, 232, 170), (255, 174, 98), prog), 105)
    _city(scenes, out, sky, horizon, t * 8)
    layer, d = _start()
    gy = 0.735 * H
    d.rectangle((0, gy - 0.02 * H, W, H), fill=(108, 104, 118))
    d.rectangle((0, gy + 0.03 * H, W, H), fill=(66, 64, 80))
    # terrace railing, string lights and plant
    for k in range(-1, 9):
        rx = k * 150
        d.line((rx, 0.585 * H, rx, 0.68 * H), fill=(54, 58, 74), width=8)
    d.line((0, 0.60 * H, W, 0.60 * H), fill=(62, 66, 84), width=9)
    d.line((0, 0.645 * H, W, 0.645 * H), fill=(52, 56, 72), width=6)
    for k in range(8):
        lx0, lx1 = 20 + k * 150, 170 + k * 150
        d.arc((lx0, 0.42 * H, lx1, 0.54 * H), 15, 165, fill=(42, 44, 58), width=5)
        bx = (lx0 + lx1) / 2
        d.line((bx, 0.48 * H, bx, 0.505 * H), fill=(42, 44, 58), width=4)
        d.ellipse((bx - 13, 0.50 * H, bx + 13, 0.53 * H), fill=(255, 232, 168), outline=(120, 100, 60), width=4)
    for k in range(-4, 10):
        x0 = cx + (k - 2.5) * 140
        d.line((x0, gy - 0.015 * H, cx + (k - 2.5) * 260, H), fill=(92, 88, 104), width=4)
    for ry in (0.80 * H, 0.85 * H, 0.91 * H, 0.975 * H):
        d.line((0, ry, W, ry), fill=(92, 88, 104), width=4)
    # timer, towel, bottle and plant beside the mat
    d.rounded_rectangle((cx + 0.33 * W, gy - 74, cx + 0.42 * W, gy + 4), 14, fill=(40, 46, 60), outline=INK, width=8)
    d.rounded_rectangle((cx + 0.345 * W, gy - 60, cx + 0.405 * W, gy - 18), 8, fill=(112, 220, 190), outline=INK, width=5)
    d.line((cx + 0.355 * W, gy - 48, cx + 0.395 * W, gy - 48), fill=INK, width=5)
    d.line((cx + 0.355 * W, gy - 36, cx + 0.385 * W, gy - 36), fill=INK, width=5)
    d.rounded_rectangle((cx + 0.29 * W, gy + 44, cx + 0.41 * W, gy + 104), 10, fill=(236, 136, 112), outline=INK, width=7)
    d.line((cx + 0.31 * W, gy + 66, cx + 0.39 * W, gy + 66), fill=(255, 220, 206), width=5)
    bx0 = cx - 0.40 * W
    d.rounded_rectangle((bx0, gy - 116, bx0 + 54, gy - 16), 14, fill=(120, 198, 236), outline=INK, width=8)
    d.rounded_rectangle((bx0 + 10, gy - 148, bx0 + 44, gy - 106), 10, fill=(64, 72, 92), outline=INK, width=7)
    d.rectangle((bx0 + 8, gy - 76, bx0 + 46, gy - 44), fill=(232, 246, 252))
    sx = cx - 0.30 * W
    d.rounded_rectangle((sx - 44, gy - 112, sx + 44, gy - 38), 14, fill=(176, 108, 72), outline=INK, width=8)
    for k in range(5):
        ang = -0.8 + k * 0.4
        d.ellipse((sx + 44 * math.sin(ang) - 26, gy - 168 + 22 * math.cos(ang) - 16,
                   sx + 44 * math.sin(ang) + 26, gy - 168 + 22 * math.cos(ang) + 16),
                  fill=(74, 156, 82), outline=INK, width=5)
    d.rounded_rectangle((cx - 0.35 * W, gy - 26, cx + 0.37 * W, gy + 60), 34, fill=(36, 156, 148), outline=INK, width=10)
    d.rounded_rectangle((cx - 0.32 * W, gy - 14, cx + 0.34 * W, gy + 46), 24, outline=(90, 224, 210), width=5)
    for k in range(-4, 5):
        d.line((cx + k * 82, gy - 6, cx + k * 82, gy + 42), fill=(28, 132, 126), width=4)
    if mood == 'strong':
        _warm_glow(out, cx, gy - 0.16 * H, 360, GOLD, 0.75)
    if _has_sprite('plank', mood):
        _present(out, layer, p, t)
        _composite_sprite(out, 'plank', mood, t, float(p.get('x_center', 0.5)))
        _finish(out, p, t, prog, 0.34, True,
                beams=[(0.18 * W, 0.06 * H, 0.44 * W, 0.82 * H, 160, 420, (255, 238, 194), 36)] if prog > 0.3 else None)
        return {}
    shake = (1.0 if mood == 'tired' else (0.15 if mood == 'strong' else 0.4)) * (
        7 * math.sin(t * 25) + 4 * math.sin(t * 41 + 1.0))
    breath = (10 if mood == 'tired' else 5) * math.sin(t * 3.4)
    hip = (cx - 0.045 * W, gy - 0.165 * H + shake * 0.35)
    shoulder = (cx + 0.145 * W, gy - 0.205 * H + shake + breath * 0.12)
    head = (cx + 0.235 * W, gy - 0.212 * H + shake)
    _shadow(d, cx, gy + 6, 0.28 * W, 26, 65)
    # far leg / arm
    ank_f = (cx - 0.275 * W, gy - 0.085 * H - shake * 0.2)
    _cap(d, [(hip[0] - 6, hip[1] - 12), (ank_f[0], ank_f[1] - 10)], 40, SKIN_D, ow=7)
    _sneaker(d, ank_f, 0.14, 58, True)
    sh_f = (shoulder[0] - 12, shoulder[1] - 8)
    el_f = (sh_f[0] - 22, gy - 0.085 * H)
    hand_f = (sh_f[0] + 64, gy - 0.058 * H)
    _cap(d, [sh_f, el_f, hand_f], 30, SKIN_D, ow=7)
    _dot(d, hand_f[0], hand_f[1], 18, SKIN_D, INK, 6)
    # torso, shorts, near leg
    _torso(d, hip, shoulder, width=88)
    _cap(d, [hip, ((hip[0] + shoulder[0]) / 2, (hip[1] + shoulder[1]) / 2)], 52, SHORTS, ow=7)
    knee = ((hip[0] + cx - 0.28 * W) / 2, (hip[1] + gy - 0.11 * H) / 2 + 4)
    ank_n = (cx - 0.28 * W, gy - 0.092 * H - shake * 0.2)
    _cap(d, [hip, knee, ank_n], 44, SKIN, ow=7)
    _sock_band(d, ank_n, knee, False)
    _sneaker(d, ank_n, 0.14, 62, False)
    # near arm
    elbow = (shoulder[0] - 10, gy - 0.088 * H)
    hand = (shoulder[0] + 80, gy - 0.056 * H)
    _cap(d, [shoulder, elbow, hand], 34, SKIN, ow=7)
    _dot(d, hand[0], hand[1], 19, SKIN, INK, 7)
    _head(d, head[0], head[1], 0.050 * H, mood, face_right=True,
          mouth_open=0.45 if mood == 'tired' else 0.0, sweat_t=t)
    if mood == 'tired':
        for k in range(3):
            x0 = hip[0] - 60 + k * 72
            y0 = hip[1] - 74 - 18 * (k % 2)
            d.line((x0, y0, x0 + 34, y0 - 24), fill=RED, width=7)
    elif mood == 'strong':
        for k in range(3):
            d.arc((cx - 120 - 56 * k, gy - 0.14 * H - 34 * k, cx + 380 + 56 * k, gy + 64), 200, 340,
                  fill=GOLD, width=7)
    _present(out, layer, p, t)
    _finish(out, p, t, prog, 0.34, True,
            beams=[(0.18 * W, 0.06 * H, 0.44 * W, 0.82 * H, 160, 420, (255, 238, 194), 36)] if prog > 0.3 else None)
    return {}


DRAW = {'bike': draw_bike, 'swim': draw_swim, 'squat': draw_squat, 'eat': draw_eat, 'plank': draw_plank}
