"""figure.py — the walker and the moving sets behind a kinetic beat's "shots"
(docs/challenge.md, "Shots"). Drawn in code with Pillow: no images, no fonts
from outside the repo.

The walker is our own character, not the stick figure of any channel: a cream
figure with a thick ink outline, a coral headband and orange sneakers, seen from
the side. A real walk cycle (hips, knees, ankles, arm swing, a bob), always
standing on the ground, in three moods: "tired" (bent forward, head down,
sweat), "steady" and "strong" (upright, a gold glow). "xray" draws the same
walker as a scan: a see-through body, bones, the leg muscles and a beating
heart, with the points that labels can point at.

Sets, one per shot (Scenes.draw):
  street  a city pavement at night (or "sky": "dusk" | "day", or a list of two
          to fade from one to the other); far buildings, lamp posts and paving
          scroll past at the walker's speed, so the feet never slide; "rain"
          adds rain and splashes; "dim" darkens it for a panel on top;
          "count" runs a step counter over the walker's head
  feet    the same street from shoe height: two sneakers striking the
          pavement, a puff of dust on each step
  xray    the walker as a scan on a dark grid, a scan line sweeping, labels
          ("heart", "thigh", "calf") pointing at the body
  route   a long road by day with a flag every marathon going past faster and
          faster ("flags": 19), the walker speeding up with it
  retro   the street as an old film: sepia, grain, flicker, the walker stopped;
          "dial" adds a big 1960s step-counter dial
  split   day 1 against day 100: the tired walker in the rain on the left, the
          strong walker at dusk on the right
  flat    the beat's flat colour field (for a chart or a calendar)
Every set takes "mood", "walk" (false stands the walker still) and "zoom" (a
slow push in, 1.06 by default).
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import actions as ACT
import backdrop as BACK

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
_FONTS = {}
_MEASURE = ImageDraw.Draw(Image.new('L', (1, 1)))


def font(name, size):
    key = (name, int(size))
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(os.path.join(FONTS, name), int(size))
    return _FONTS[key]


def text_w(text, f):
    return _MEASURE.textlength(text, font=f)

W, H = 1080, 1920
SS = 2                                          # supersampling for the walker
INK = (20, 20, 30)
BODY, BODY_FAR = (242, 238, 228), (198, 194, 186)
SHOE, SHOE_FAR = (255, 122, 48), (205, 95, 40)
BAND = (235, 64, 64)
CYAN, RED, GOLD = (90, 220, 255), (240, 70, 80), (255, 196, 40)
GREY_HAIR = (205, 205, 210)
CYCLE = 1.05                                    # seconds per stride (two steps)
CYCLES = {'walk': CYCLE, 'run': 0.75, 'climb': 1.2}   # jogging ~160 steps/min, stairs ~100
# stairs under a climbing walker, in figure heights (walker3dsprite sets them from the 3D sprites):
# step k's top at height rise*k, its tread from riser - tread + tread*k to riser + tread*k, at phase 0
STAIRS = dict(tread=0.15, rise=0.09, riser=0.272, sx=1.0, sy=0.0)

P = dict(head=0.078, neck=0.035, torso=0.29, thigh=0.25, shin=0.24, foot=0.12, heel=0.03,
         uarm=0.17, farm=0.16, leg_w=0.072, arm_w=0.056, torso_w=0.135, hip_w=0.15)
MOODS = {
    'tired': dict(lean=15, head=16, swing=10, stride=17, glow=None),
    'steady': dict(lean=6, head=2, swing=22, stride=24, glow=None),
    'strong': dict(lean=3, head=-3, swing=30, stride=27, glow=GOLD),
}


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def mix(a, b, u):
    return tuple(int(a[k] + (b[k] - a[k]) * u) for k in range(len(a)))


# ---------------------------------------------------------------- the walker
def _leg(th, kn, ang_foot):
    """Joints of one leg, hip at (0, 0), y down, in figure heights."""
    t = math.radians(th)
    k = math.radians(th - kn)
    knee = (P['thigh'] * math.sin(t), P['thigh'] * math.cos(t))
    ankle = (knee[0] + P['shin'] * math.sin(k), knee[1] + P['shin'] * math.cos(k))
    a = math.radians(ang_foot if ang_foot is not None else -0.6 * math.degrees(k))
    toe = (ankle[0] + P['foot'] * math.cos(a), ankle[1] + P['foot'] * math.sin(a) + 0.02)
    heel = (ankle[0] - P['heel'] * math.cos(a), ankle[1] - P['heel'] * math.sin(a) + 0.02)
    return knee, ankle, toe, heel


def gait(phase, mood='steady', walk=True):
    """Every joint at a point of the stride: phase 0..1 is one stride. Hip at x 0,
    the lowest foot on y 0 (the ground)."""
    m = MOODS.get(mood, MOODS['steady'])
    legs = []
    for off in (0.0, 0.5):                       # near leg, far leg
        f = 2 * math.pi * (phase + off)
        if walk:
            th = m['stride'] * math.sin(f)
            kn = 4 + 55 * max(0.0, math.cos(f + 0.5)) ** 1.6
            legs.append(_leg(th, kn, None))
        else:
            legs.append(_leg(5 if off == 0 else -5, 3, 0))
    low = max(max(p[1] for p in leg[1:]) for leg in legs)
    hip = (0.0, -low)
    lean = math.radians(m['lean'])
    shoulder = (hip[0] + P['torso'] * math.sin(lean), hip[1] - P['torso'] * math.cos(lean))
    hd = math.radians(m['lean'] + m['head'])
    head = (shoulder[0] + (P['neck'] + P['head']) * math.sin(hd) + 0.01,
            shoulder[1] - (P['neck'] + P['head']) * math.cos(hd))
    arms = []
    for off in (0.5, 0.0):                       # near arm swings with the far leg
        f = 2 * math.pi * (phase + off)
        a = math.radians((m['swing'] * math.sin(f) if walk else 0) + m['lean'] * 0.4)
        e = (shoulder[0] + P['uarm'] * math.sin(a), shoulder[1] + P['uarm'] * math.cos(a))
        b = a + math.radians(32 if walk else 12)
        w = (e[0] + P['farm'] * math.sin(b), e[1] + P['farm'] * math.cos(b))
        arms.append((e, w))
    def shift(p):
        return (p[0], p[1] + hip[1])
    legs = [tuple(shift(p) for p in leg) for leg in legs]
    return {'hip': hip, 'shoulder': shoulder, 'head': head, 'legs': legs, 'arms': arms, 'mood': mood}


def stride_length(mood='steady', gait_name='walk'):
    """How far the ground moves in one stride, in figure heights, so a stance foot stays put."""
    if gait_name == 'climb':
        return 2 * STAIRS['tread'] * STAIRS['sx']
    if gait_name == 'run':
        return 2.0 * stride_length(mood)
    m = MOODS.get(mood, MOODS['steady'])
    _, front, _, _ = _leg(m['stride'], 4, 0)
    _, back, _, _ = _leg(-m['stride'], 4, 0)
    return 2 * (front[0] - back[0]) * 0.92


def _capsule(d, pts, width, fill):
    d.line(pts, fill=fill, width=int(width), joint='curve')
    r = width / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


FEET_HF, FEET_X = 1.6, 0.40   # shoe close-up: figure height (frame heights) and x (frame widths)


def walker(out, x, y, hf, phase, mood='steady', walk=True, xray=False, hair=None, flip=False, alpha=1.0, sweat_t=0.0, **kw):
    """Draw the walker onto out (RGBA) with the ground point under the hip at (x, y)
    and a height of hf pixels. Returns frame points for labels."""
    g = gait(phase, mood, walk)
    sx = -1 if flip else 1
    pts = [g['hip'], g['shoulder'], g['head']] + [p for leg in g['legs'] for p in leg] + [p for arm in g['arms'] for p in arm]
    pad = 0.16
    x0 = min(p[0] for p in pts) - pad
    x1 = max(p[0] for p in pts) + pad
    y0 = min(p[1] for p in pts) - P['head'] - pad
    y1 = max(p[1] for p in pts) + pad * 0.6
    if flip:
        x0, x1 = -x1, -x0
    fx0, fy0 = x + x0 * hf, y + y0 * hf          # the sprite's box in frame pixels
    fx1, fy1 = x + x1 * hf, y + y1 * hf
    cx0, cy0 = max(0, int(fx0)), max(0, int(fy0))
    cx1, cy1 = min(out.width, int(fx1) + 1), min(out.height, int(fy1) + 1)
    if cx1 <= cx0 or cy1 <= cy0:
        return {}
    layer = Image.new('RGBA', ((cx1 - cx0) * SS, (cy1 - cy0) * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def F(p):
        return ((x + sx * p[0] * hf - cx0) * SS, (y + p[1] * hf - cy0) * SS)
    u = hf * SS
    ow = max(3, 0.014 * u)                       # outline width
    near_leg, far_leg = g['legs']
    near_arm, far_arm = g['arms']
    hip, sh, head = F(g['hip']), F(g['shoulder']), F(g['head'])
    if xray:
        skin, skin_far, line = (34, 70, 120, 150), (30, 60, 100, 120), CYAN + (255,)
    else:
        skin, skin_far, line = BODY + (255,), BODY_FAR + (255,), INK + (255,)

    def limb(seq, wid, fill):
        _capsule(d, seq, wid * u + 2 * ow, line)
        _capsule(d, seq, wid * u, fill)

    def leg(lg, fill, shoe):
        knee, ankle, toe, heel = (F(p) for p in lg)
        limb([hip, knee, ankle], P['leg_w'], fill)
        if not xray:
            _capsule(d, [heel, toe], 0.062 * u + 2 * ow, line)
            _capsule(d, [heel, toe], 0.062 * u, shoe + (255,))
            d.line([(heel[0], heel[1] + 0.022 * u), (toe[0], toe[1] + 0.022 * u)], fill=(255, 255, 255, 255), width=int(0.012 * u))
        else:
            _capsule(d, [heel, toe], 0.05 * u, fill)
            d.line([heel, toe], fill=line, width=int(ow * 0.7))

    def arm(am, fill):
        e, w = (F(p) for p in am)
        limb([sh, e, w], P['arm_w'], fill)

    arm(far_arm, skin_far)
    leg(far_leg, skin_far, SHOE_FAR)
    limb([hip, sh], P['torso_w'], skin)
    r = P['head'] * u
    d.ellipse((head[0] - r - ow, head[1] - r - ow, head[0] + r + ow, head[1] + r + ow), fill=line)
    d.ellipse((head[0] - r, head[1] - r, head[0] + r, head[1] + r), fill=skin)
    leg(near_leg, skin, SHOE)
    arm(near_arm, skin)
    marks = {}
    if xray:
        bone = (200, 245, 255, 230)
        bw = max(2, int(0.011 * u))
        for lg in (far_leg, near_leg):
            knee, ankle, toe, heel = (F(p) for p in lg)
            d.line([hip, knee, ankle], fill=bone, width=bw, joint='curve')
        for am in (far_arm, near_arm):
            e, w = (F(p) for p in am)
            d.line([sh, e, w], fill=bone, width=bw, joint='curve')
        d.line([hip, sh], fill=bone, width=bw)                         # spine
        for k in range(4):                                             # ribs
            v = 0.25 + 0.13 * k
            cx, cy = sh[0] + (hip[0] - sh[0]) * v, sh[1] + (hip[1] - sh[1]) * v
            rr = 0.05 * u * (1 - 0.1 * k)
            d.arc((cx - rr, cy - rr * 0.55, cx + rr, cy + rr * 0.55), 200, 340, fill=bone, width=bw)
        d.ellipse((head[0] - r * 0.75, head[1] - r * 0.8, head[0] + r * 0.75, head[1] + r * 0.65), outline=bone, width=bw)
        strong = mood == 'strong'
        mus = GOLD if strong else RED
        for lg, a in ((far_leg, 120), (near_leg, 230)):
            knee, ankle, _, _ = (F(p) for p in lg)
            _blob(d, hip, knee, 0.055 * u, 0.0, mus + (a,))                  # thigh
            _blob(d, knee, ankle, 0.04 * u, 0.012 * u * sx, mus + (a,))     # calf
        nk, na, _, _ = (F(p) for p in near_leg)
        marks['thigh'] = ((hip[0] + nk[0]) / 2, (hip[1] + nk[1]) / 2)
        marks['calf'] = ((nk[0] + na[0]) / 2, (nk[1] + na[1]) / 2)
        hx, hy = sh[0] + (hip[0] - sh[0]) * 0.33 + 0.02 * u * sx, sh[1] + (hip[1] - sh[1]) * 0.33
        beat = 1 + 0.18 * max(0.0, math.sin(2 * math.pi * sweat_t * (2.4 if not strong else 1.6))) ** 6
        _heart(d, hx, hy, 0.042 * u * beat, (GOLD if strong else RED) + (255,))
        marks['heart'] = (hx, hy)
        marks['head'] = head
    else:
        ex, ey = head[0] + 0.45 * r * sx, head[1] - 0.12 * r
        d.ellipse((ex - 0.12 * r, ey - 0.12 * r, ex + 0.12 * r, ey + 0.12 * r), fill=INK + (255,))
        d.arc((head[0] + 0.05 * r * sx - 0.45 * r, head[1] - 0.05 * r, head[0] + 0.05 * r * sx + 0.45 * r, head[1] + 0.55 * r),
              (20 if sx > 0 else 100), (80 if sx > 0 else 160), fill=INK + (255,), width=int(ow * 0.8))
        top = (head[0] - r, head[1] - 0.62 * r, head[0] + r, head[1] - 0.30 * r)
        if hair:
            d.chord((head[0] - r, head[1] - r, head[0] + r, head[1] + r), 180, 360, fill=hair + (255,))
            d.arc((head[0] - r, head[1] - r, head[0] + r, head[1] + r), 180, 360, fill=INK + (255,), width=int(ow))
        else:
            d.rectangle(top, fill=BAND + (255,))
            d.line([(head[0] - r * 0.95 * sx, head[1] - 0.46 * r), (head[0] - r * 1.45 * sx, head[1] - 0.25 * r + 0.08 * r * math.sin(sweat_t * 9))],
                   fill=BAND + (255,), width=int(0.1 * r))
        if mood == 'tired':
            for k in range(2):
                ph = (sweat_t * 1.3 + k * 0.5) % 1
                dx = head[0] - (0.6 + 0.3 * k) * r * sx
                dy = head[1] - 0.2 * r + ph * 1.4 * r
                s = 0.16 * r * (1 - 0.4 * ph)
                d.polygon([(dx, dy - 2 * s), (dx - s, dy), (dx + s, dy)], fill=(120, 190, 255, int(255 * (1 - ph))))
                d.ellipse((dx - s, dy - s, dx + s, dy + s), fill=(120, 190, 255, int(255 * (1 - ph))))
    small = layer.resize((cx1 - cx0, cy1 - cy0), Image.LANCZOS)
    if xray:                                     # the scan glow
        glow = small.getchannel('A').filter(ImageFilter.GaussianBlur(14))
        tint = Image.new('RGBA', small.size, CYAN + (0,))
        tint.putalpha(glow.point(lambda v: int(v * 0.55)))
        out.alpha_composite(tint, (cx0, cy0))
    elif MOODS.get(mood, {}).get('glow'):
        glow = small.getchannel('A').filter(ImageFilter.GaussianBlur(18))
        tint = Image.new('RGBA', small.size, GOLD + (0,))
        tint.putalpha(glow.point(lambda v: min(255, int(v * 0.9))))
        out.alpha_composite(tint, (cx0, cy0))
    if alpha < 1:
        small.putalpha(small.getchannel('A').point(lambda v: int(v * alpha)))
    out.alpha_composite(small, (cx0, cy0))
    return {k: (cx0 + v[0] / SS, cy0 + v[1] / SS) for k, v in marks.items()}


def _blob(d, a, b, wid, side, fill):
    """A muscle: a fat ellipse along a bone, pushed to one side."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = []
    for k in range(24):
        q = 2 * math.pi * k / 24
        px, py = math.cos(q) * ln * 0.42, math.sin(q) * wid
        py += side
        pts.append((mx + px * math.cos(ang) - py * math.sin(ang), my + px * math.sin(ang) + py * math.cos(ang)))
    d.polygon(pts, fill=fill)


def _heart(d, x, y, s, fill):
    pts = []
    for k in range(40):
        q = 2 * math.pi * k / 40
        hx = 16 * math.sin(q) ** 3
        hy = -(13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q))
        pts.append((x + hx * s / 16, y + hy * s / 16))
    d.polygon(pts, fill=fill)


# ---------------------------------------------------------------- the sets
SKIES = {
    'night': ((12, 16, 38), (52, 44, 92)),
    'dusk': ((44, 32, 92), (255, 138, 92)),
    'day': ((96, 160, 236), (206, 228, 250)),
    'rain': ((18, 24, 40), (56, 66, 88)),
}
# The sky by progress (100-day videos, docs/habit.md): early morning on day 1, midday, a gold sunset on day 100.
SKY_PATH = (((150, 170, 215), (252, 214, 196)), SKIES['day'], ((64, 52, 128), (255, 160, 70)))


class Scenes:
    def __init__(self, detail=False):
        self._cache = {}
        self.detail = detail                        # the richer sets of backdrop.py (habit.detail, owner 23/12)

    def city(self, out, name, horizon, scroll, rise=0):
        """The town behind a scene, `scroll` pixels gone past."""
        if self.detail:
            BACK.city(out, name, horizon, scroll, rise)
            return
        city = self._skyline(name, horizon)
        off = int(scroll) % city.width
        out.alpha_composite(city, (-off, rise))
        out.alpha_composite(city, (city.width - off, rise))

    def _sky(self, name):
        key = ('sky', name)
        if key not in self._cache:
            top, bot = SKIES[name]
            img = Image.new('RGB', (1, H))
            for yy in range(H):
                img.putpixel((0, yy), mix(top, bot, min(1.0, yy / (H * 0.66))))
            self._cache[key] = img.resize((W, H)).convert('RGBA')
        return self._cache[key]

    def _sky_at(self, f):
        f = round(min(1.0, max(0.0, f)), 2)
        key = ('skyf', f)
        if key not in self._cache:
            k = min(1, int(f * 2))
            u = f * 2 - k
            (t0, b0), (t1, b1) = SKY_PATH[k], SKY_PATH[k + 1]
            top, bot = mix(t0, t1, u), mix(b0, b1, u)
            img = Image.new('RGB', (1, H))
            for yy in range(H):
                img.putpixel((0, yy), mix(top, bot, min(1.0, yy / (H * 0.66))))
            self._cache[key] = img.resize((W, H)).convert('RGBA')
        return self._cache[key]

    def _skyline(self, name, horizon):
        key = ('city', name, horizon)
        if key not in self._cache:
            rnd = random.Random(7)
            sw = W * 2
            img = Image.new('RGBA', (sw, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            base = {'night': (28, 26, 54), 'dusk': (70, 40, 90), 'day': (150, 170, 205), 'rain': (34, 40, 58)}[name]
            far = {'night': (40, 36, 74), 'dusk': (120, 70, 120), 'day': (175, 195, 228), 'rain': (44, 50, 70)}[name]
            lit = name in ('night', 'dusk', 'rain')
            for layer, col, hmin, hmax in ((0, far, 0.10, 0.22), (1, base, 0.14, 0.32)):
                xx = -40
                while xx < sw:
                    bw = rnd.randint(110, 230)
                    bh = int(H * rnd.uniform(hmin, hmax))
                    d.rectangle((xx, horizon - bh, xx + bw, horizon), fill=col)
                    if layer and lit:
                        for wy in range(horizon - bh + 30, horizon - 20, 46):
                            for wx in range(xx + 18, xx + bw - 24, 38):
                                if rnd.random() < 0.38:
                                    d.rectangle((wx, wy, wx + 16, wy + 22), fill=(255, 214, 130, 220))
                    xx += bw + rnd.randint(-10, 30)
            self._cache[key] = img
        return self._cache[key]

    def _glow(self, r, col):
        key = ('glow', r, col)
        if key not in self._cache:
            img = Image.new('RGBA', (r * 2, r * 2), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            for k in range(r, 0, -4):
                a = int(150 * (1 - k / r) ** 2)
                d.ellipse((r - k, r - k, r + k, r + k), fill=col + (a,))
            self._cache[key] = img
        return self._cache[key]

    def _grain(self):
        key = ('grain',)
        if key not in self._cache:
            rnd = random.Random(3)
            small = Image.new('L', (W // 3 + 40, H // 3 + 40))
            small.putdata([rnd.randint(0, 255) for _ in range(small.width * small.height)])
            self._cache[key] = small.resize((small.width * 3, small.height * 3))
        return self._cache[key]

    # ---------------------------------------------------------- street
    def street(self, out, t, lt, p, hf=None, foot_y=None, walker_x=None):
        mood = p.get('mood', 'steady')
        walk = p.get('walk', True)
        sky = p.get('sky', 'night')
        rain = bool(p.get('rain'))
        names = sky if isinstance(sky, list) else [sky]
        if rain and not isinstance(sky, list):
            names = ['rain']
        gname = p.get('gait', 'walk')
        cyc = CYCLES.get(gname, CYCLE)
        hf = hf or 0.34 * H
        foot_y = foot_y or 0.69 * H
        wx = walker_x if walker_x is not None else 0.46 * W
        horizon = int(0.66 * H)
        prog = p.get('sky_f') if not rain else None
        if prog is not None:                      # the sky follows the day count, not the brief's sky
            names = ['day' if prog < 0.6 else 'dusk']
        u = ease(lt / float(p.get('fade', 2.0))) if len(names) > 1 else 0.0
        out.alpha_composite(self._sky(names[0]) if prog is None else self._sky_at(prog))
        if u > 0:
            s2 = self._sky(names[1]).copy()
            s2.putalpha(int(255 * u))
            out.alpha_composite(s2)
        speed = stride_length(mood, gname) * hf / cyc if walk else 0.0
        dist = speed * t
        kind = names[-1] if u > 0.5 else names[0]
        rise = int(min(0.12 * H, dist * 0.04)) if gname == 'climb' else 0   # the city sinks as we climb
        if self.detail:
            BACK.sky(out, kind, t, dist)
        self.city(out, kind, horizon, dist * 0.12, rise)
        d = ImageDraw.Draw(out)
        night = kind != 'day'
        lamps_on = night and (len(names) == 1 or u > 0.6)
        if gname == 'climb':
            if self.detail:
                hill = BACK.hillside(kind)
                BACK.slide(out, hill, dist * 0.2, horizon + rise - 70)
            self.stairs(out, t, hf, foot_y, wx, night, walk, cyc, kind)
            if p.get('dim'):
                out.alpha_composite(Image.new('RGBA', (W, H), (8, 8, 18, int(255 * float(p['dim'])))))
                return {}
            phase = (t / cyc) if walk else 0.0
            self.ghost(out, t, p, wx, foot_y, hf, walk, gname, cyc)
            marks = walker(out, wx, foot_y, hf, phase, mood, walk, hair=p.get('hair'), sweat_t=t, gait=gname)
            if rain:
                self.rain(out, t, foot_y)
            return marks
        if self.detail:
            BACK.street(out, t, kind, dist, hf, foot_y, lamps_on, self._glow(240, (255, 200, 120)), hf / (0.34 * H))
        else:
            self._flat_ground(out, d, dist, hf, foot_y, night, lamps_on)
        if p.get('dim'):
            out.alpha_composite(Image.new('RGBA', (W, H), (8, 8, 18, int(255 * float(p['dim'])))))
            return {}
        # the walker's shadow: a squashed dark ellipse under the feet
        sh = Image.new('RGBA', (int(hf * 0.7), int(hf * 0.09)), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((0, 0, sh.width - 1, sh.height - 1), fill=(0, 0, 0, 110))
        out.alpha_composite(sh, (int(wx - sh.width / 2), int(foot_y - sh.height / 2 + 4)))
        phase = (t / cyc) if walk else 0.0
        self.ghost(out, t, p, wx, foot_y, hf, walk, gname, cyc)
        marks = walker(out, wx, foot_y, hf, phase, mood, walk, hair=p.get('hair'), sweat_t=t, gait=gname)
        if rain:
            self.rain(out, t, foot_y)
        return marks

    def _flat_ground(self, out, d, dist, hf, foot_y, night, lamps_on):
        """The plain pavement, kerb, road and lamp posts (habit.detail off, and the other genres)."""
        pave_top = int(foot_y - 0.07 * hf)
        pave = (58, 58, 74) if night else (150, 150, 160)
        road = (30, 30, 42) if night else (90, 90, 100)
        d.rectangle((0, pave_top, W, H), fill=pave)
        curb = int(foot_y + 0.05 * H)
        d.rectangle((0, curb, W, curb + 18), fill=(90, 90, 110) if night else (200, 200, 205))
        d.rectangle((0, curb + 18, W, H), fill=road)
        tile = max(60, int(0.28 * hf))
        o = dist % tile
        for k in range(-1, W // tile + 3):
            xx = k * tile - o
            d.line((xx, pave_top, xx - 40, curb), fill=(44, 44, 58) if night else (128, 128, 140), width=3)
        gap = int(1.7 * hf)                       # lamp posts go by at the walker's speed
        o2 = (dist * 0.96) % gap
        for k in range(-1, W // gap + 3):
            lx = k * gap - o2 + 0.2 * W
            top = foot_y - 1.45 * hf
            d.rectangle((lx - 9, top, lx + 9, pave_top + 6), fill=(26, 26, 40))
            d.line((lx, top, lx + 70, top - 20), fill=(26, 26, 40), width=14)
            d.ellipse((lx + 50, top - 34, lx + 104, top + 2), fill=(255, 226, 160) if lamps_on else (80, 80, 96))
            if lamps_on:
                g = self._glow(240, (255, 200, 120))
                out.alpha_composite(g, (int(lx + 77 - 240), int(top - 16 - 240)))
                pool = Image.new('RGBA', (500, 120), (0, 0, 0, 0))
                ImageDraw.Draw(pool).ellipse((0, 0, 500, 120), fill=(255, 200, 120, 46))
                out.alpha_composite(pool, (int(lx + 77 - 250), int(foot_y - 50)))

    def ghost(self, out, t, p, wx, foot_y, hf, walk, gname, cyc):
        """Day 1 as a faint ghost a step behind the day-100 walker (p["ghost"], habit upgrade
        "ghost"): the same street, the old tired pace beside the new one."""
        if not p.get('ghost'):
            return
        dx = 0.2 * W
        gy = foot_y
        if gname == 'climb':                       # a step lower down the same flight
            gy += dx * STAIRS['rise'] / STAIRS['tread'] * STAIRS['sx']
        phase = (t / cyc + 0.37) if walk else 0.0
        walker(out, wx - dx, gy, hf, phase, 'tired', walk, alpha=0.36, sweat_t=t, gait=gname)

    def stairs(self, out, t, hf, foot_y, wx, night, walk=True, cyc=1.2, kind='day'):
        """Outdoor concrete steps going up to the right, moving back and down under the climber's
        planted feet (STAIRS from the 3D sprites), with a rail and a soft top face for the 3/4 view."""
        S = STAIRS
        k_px = hf * getattr(walker, 'scale_k', 1.0)
        ph = ((t / cyc) % 1.0) if walk else 0.0   # one cycle = two treads, so the flight repeats seamlessly
        sx, sy = S['sx'], S['sy']

        def P(x, z):
            return (wx + x * k_px * sx, foot_y - z * k_px + x * k_px * sy)
        top = (120, 118, 134) if night else (222, 214, 200)
        face = (70, 68, 84) if night else (168, 158, 146)
        nose = (150, 148, 166) if night else (246, 240, 228)
        side = (48, 46, 60) if night else (128, 120, 112)
        depth = 0.075 * k_px                     # the visible top face of each tread (3/4 view)
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        ks = range(-16, 17)
        # the mass under the flight, then each step: riser, tread top, lit nose
        poly = []
        for k in ks:
            z = S['rise'] * k - 2 * S['rise'] * ph
            x0 = S['riser'] - S['tread'] + S['tread'] * k - 2 * S['tread'] * ph
            poly += [P(x0, z), P(x0 + S['tread'], z)]
        poly += [(poly[-1][0], H + 10), (poly[0][0], H + 10)]
        d.polygon(poly, fill=side)
        if self.detail:
            self._stair_wall(layer, P, ph, poly, side, k_px, kind)
        for k in ks:
            z = S['rise'] * k - 2 * S['rise'] * ph
            x0 = S['riser'] - S['tread'] + S['tread'] * k - 2 * S['tread'] * ph
            a, b = P(x0, z), P(x0 + S['tread'], z)
            c = P(x0 + S['tread'], z + S['rise'])
            d.polygon([(b[0], b[1] + depth * 0.45), (c[0], c[1] + depth * 0.45), (c[0], c[1] - depth * 0.55),
                       (b[0], b[1] - depth * 0.55)], fill=face)
            d.polygon([(a[0], a[1] - depth * 0.55), (b[0], b[1] - depth * 0.55), (b[0], b[1] + depth * 0.45),
                       (a[0], a[1] + depth * 0.45)], fill=top)
            d.line([(a[0], a[1] + depth * 0.45), (b[0], b[1] + depth * 0.45)], fill=nose, width=max(3, int(0.012 * k_px)))
            if self.detail:                      # a grip strip near the nose, the shade under it, wear on the tread
                g = depth * 0.30
                d.line([(a[0] + 0.02 * k_px, a[1] + g), (b[0] - 0.01 * k_px, b[1] + g)], fill=mix(top, side, 0.45), width=max(2, int(0.008 * k_px)))
                d.line([(a[0], a[1] + depth * 0.45 + 0.012 * k_px), (b[0], b[1] + depth * 0.45 + 0.012 * k_px)],
                       fill=mix(side, (0, 0, 0), 0.30), width=max(2, int(0.009 * k_px)))
                d.line([(a[0], a[1] - depth * 0.5), (b[0], b[1] - depth * 0.5)], fill=mix(top, side, 0.55), width=max(2, int(0.01 * k_px)))
        # handrail on the far side: posts every two steps, a rail parallel to the flight
        rail_h = 0.55
        steel = (60, 64, 80)
        if self.detail:                          # thin balusters and a lower rail between the posts
            for q in range(-48, 51):
                xq = S['riser'] - S['tread'] * 0.5 + S['tread'] * (q / 3) - 2 * S['tread'] * ph
                zq = (xq - S['riser'] + S['tread'] * 0.5) / S['tread'] * S['rise']
                p0, p1 = P(xq, zq + 0.07), P(xq, zq + rail_h)
                if -20 < p0[0] < W + 20:
                    d.line([(p0[0], p0[1] - depth * 0.5), (p1[0], p1[1] - depth * 0.5)], fill=steel + (125,), width=max(3, int(0.008 * k_px)))
            lo = [P(x, (x - S['riser'] + S['tread'] * 0.5) / S['tread'] * S['rise'] + 0.07) for x in (-3.0, 3.0)]
            d.line([(x, y - depth * 0.5) for x, y in lo], fill=steel, width=max(4, int(0.014 * k_px)))
        for k in range(-16, 17, 2):
            z = S['rise'] * k - 2 * S['rise'] * ph
            x0 = S['riser'] - S['tread'] * 0.5 + S['tread'] * k - 2 * S['tread'] * ph
            p0, p1 = P(x0, z), P(x0, z + rail_h)
            d.line([(p0[0], p0[1] - depth * 0.5), (p1[0], p1[1] - depth * 0.5)], fill=(60, 64, 80), width=max(6, int(0.02 * k_px)))
        ra = P(-3.0, -3.0 * S['rise'] / S['tread'] + rail_h)
        rb = P(3.0, 3.0 * S['rise'] / S['tread'] + rail_h)
        d.line([(ra[0], ra[1] - depth * 0.5), (rb[0], rb[1] - depth * 0.5)], fill=(60, 64, 80), width=max(10, int(0.03 * k_px)))
        if self.detail:                          # light along the top of the hand rail
            e = 0.010 * k_px
            d.line([(ra[0], ra[1] - depth * 0.5 - e), (rb[0], rb[1] - depth * 0.5 - e)], fill=mix(steel, (255, 255, 255), 0.38), width=max(3, int(0.007 * k_px)))
        out.alpha_composite(layer)

    def _stair_wall(self, layer, P, ph, poly, side, k_px, kind):
        """The mass under the flight: stone courses with staggered joints and rough concrete, all
        repeating every two steps like the flight itself, so it moves with the steps and never jumps."""
        S = STAIRS
        tr, rs = S['tread'], S['rise']
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        dark, lite = mix(side, (0, 0, 0), 0.26), mix(side, (255, 255, 255), 0.12)
        w1 = max(3, int(0.009 * k_px))
        x_off, z_off = -2 * tr * ph, -2 * rs * ph
        for j in range(-34, 18):                 # courses one step high; joints two treads apart
            z = rs * j + z_off
            (xa, ya), (xb, yb) = P(-4.0, z), P(4.0, z)
            if max(ya, yb) < -40 or min(ya, yb) > H + 200:
                continue
            d.line([(xa, ya), (xb, yb)], fill=dark, width=w1)
            d.line([(xa, ya + w1), (xb, yb + w1)], fill=lite, width=max(2, w1 // 2))
            for q in range(-14, 15):
                x = tr * (2 * q + (j % 2)) + x_off
                a, b = P(x, z), P(x, z + rs)
                if -20 < a[0] < W + 20:
                    d.line([a, b], fill=dark, width=w1)
        a, b = 2 * tr * k_px * S['sx'], 2 * rs * k_px
        tile = BACK.concrete(kind, a, b)
        ox, oy = P(0.0, 0.0)                     # whole tiles per cycle, so the end meets the start exactly
        ox, oy = ox - ph * tile.width, oy + ph * tile.height
        x = (ox % tile.width) - tile.width
        while x < W:
            y = (oy % tile.height) - tile.height
            while y < H:
                BACK._paste(img, tile, x, y)
                y += tile.height
            x += tile.width
        shade_ = BACK.cached(('stairshade', kind), lambda: BACK.ramp((0, 0, 0), (0, 0, 0), H))
        shade_ = shade_.copy()
        shade_.putalpha(Image.linear_gradient('L').resize((W, H)).point(lambda v: int(max(0, v - 90) * 0.55)))
        img.alpha_composite(shade_)
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).polygon(poly, fill=255)
        img.putalpha(ImageChops.multiply(img.split()[3], mask))
        layer.alpha_composite(img)

    def rain(self, out, t, ground):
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
        for k in range(26):
            ph = (rnd.random() + t * 2.5) % 1
            x = rnd.uniform(0, W)
            y = ground + rnd.uniform(-20, 0.06 * H)
            r = 6 + 30 * ph
            d.ellipse((x - r, y - r * 0.3, x + r, y + r * 0.3), outline=(200, 220, 255, int(160 * (1 - ph))), width=3)
        out.alpha_composite(layer)
        out.alpha_composite(Image.new('RGBA', (W, H), (20, 40, 80, 34)))

    # ---------------------------------------------------------- feet
    def feet(self, out, t, lt, p):
        hf = FEET_HF * H
        foot_y = 0.62 * H
        p = dict(p)
        p.setdefault('sky', 'night')
        self.street(out, t, lt, p, hf=hf, foot_y=foot_y, walker_x=FEET_X * W)
        if p.get('gait', 'walk') != 'walk':
            return {}
        # a puff of dust on each heel strike: the near foot at phase .25, the far one at .75
        ph = (t / CYCLE) % 1
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        g = gait(t / CYCLE, p.get('mood', 'steady'))
        for strike, lg in ((0.22, g['legs'][0]), (0.72, g['legs'][1])):
            age = (ph - strike) % 1 * CYCLE
            if age < 0.35:
                heel = lg[3]
                hx, hy = FEET_X * W + heel[0] * hf, foot_y + 0.01 * H
                for k in range(5):
                    r = 20 + age * 260 * (0.6 + 0.15 * k)
                    cx = hx - 60 + k * 34 - age * 120
                    d.ellipse((cx - r, hy - r * 0.45, cx + r, hy + r * 0.25), fill=(200, 200, 220, int(70 * (1 - age / 0.35))))
        out.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6)))
        return {}

    # ---------------------------------------------------------- xray
    def xray(self, out, t, lt, p):
        out.paste((10, 16, 34, 255), (0, 0, W, H))
        d = ImageDraw.Draw(out)
        foot_y = 0.70 * H
        hf = float(p.get('size', 0.46)) * H
        for k in range(0, W + 1, 90):            # the scan grid
            d.line((k, 0, k, foot_y), fill=(24, 44, 78), width=2)
        for k in range(0, int(foot_y), 90):
            d.line((0, k, W, k), fill=(24, 44, 78), width=2)
        for k in range(12):                       # a floor in perspective, moving under the feet
            v = ((k + (t / CYCLE) * 1.2) % 12) / 12
            yy = foot_y + (0.05 * H) * v ** 1.6 + 4
            d.line((0, yy, W, yy), fill=(40, 90, 140), width=2)
        d.line((0, foot_y + 2, W, foot_y + 2), fill=CYAN, width=4)
        mood = p.get('mood', 'steady')
        wx = float(p.get('x', 0.42)) * W
        marks = walker(out, wx, foot_y, hf, t / CYCLE, mood, p.get('walk', True), xray=True, sweat_t=t)
        sy = (lt % 1.8) / 1.8 * (foot_y + 60) - 30          # the scan line
        band = Image.new('RGBA', (W, 120), (0, 0, 0, 0))
        bd = ImageDraw.Draw(band)
        for k in range(60):
            bd.line((0, k * 2, W, k * 2), fill=CYAN + (int(70 * (k / 60) ** 2),), width=2)
        out.alpha_composite(band, (0, int(sy - 120)))
        d.line((0, sy, W, sy), fill=(200, 250, 255), width=4)
        names = {'heart': 'HEART', 'thigh': 'THIGH', 'calf': 'CALF', 'head': 'BRAIN'}
        labels = p.get('labels', ['heart', 'thigh', 'calf'])
        f = font('Inter-ExtraBold.otf', 40)
        for k, name in enumerate(labels):
            if name not in marks:
                continue
            show = lt - 0.25 - 0.3 * k
            if show <= 0:
                continue
            a = ease(show / 0.2)
            mx, my = marks[name]
            lx = 0.74 * W
            ly = my
            text = names.get(name, name.upper())
            tw = text_w(text, f)
            col = (GOLD if mood == 'strong' else CYAN)
            d.line((mx, my, lx - tw / 2 - 26, ly), fill=col + (int(255 * a),), width=4)
            d.ellipse((mx - 10, my - 10, mx + 10, my + 10), fill=col + (int(255 * a),))
            d.rounded_rectangle((lx - tw / 2 - 22, ly - 34, lx + tw / 2 + 22, ly + 34), 18, fill=(10, 16, 34, int(240 * a)), outline=col + (int(255 * a),), width=4)
            d.text((lx, ly), text, font=f, fill=(235, 250, 255, int(255 * a)), anchor='mm')
        return marks

    # ---------------------------------------------------------- route
    def route(self, out, t, lt, p):
        out.alpha_composite(self._sky('day'))
        d = ImageDraw.Draw(out)
        horizon = int(0.60 * H)
        foot_y = 0.68 * H
        hf = 0.22 * H
        n = int(p.get('flags', 19))
        dur = float(p.get('until', 3.0))
        gap = 0.62 * W
        u = ease(min(1.0, lt / dur))
        dist = u * (n * gap + 0.25 * W)
        for col, base, amp, per, sp in (((160, 196, 170), 0.0, 70, 760, 0.05), ((110, 170, 120), 0.04, 50, 520, 0.15)):
            pts = [(0, H)]
            for xx in range(0, W + 41, 40):
                ph = (xx + dist * sp) / per
                pts.append((xx, horizon - base * H - amp * (0.5 + 0.5 * math.sin(ph * 2 * math.pi) * math.cos(ph * 1.3))))
            pts.append((W, H))
            d.polygon(pts, fill=col)
        d.rectangle((0, horizon, W, H), fill=(96, 160, 100))
        d.rectangle((0, int(foot_y - 30), W, int(foot_y + 50)), fill=(70, 70, 84))
        dash = 140
        o = dist % dash
        for k in range(-1, W // dash + 2):
            xx = k * dash - o
            d.line((xx, foot_y + 10, xx + 70, foot_y + 10), fill=(240, 240, 240), width=6)
        ff = font('Inter-Black.otf', 56)
        wx = 0.30 * W
        passed = 0
        for k in range(1, n + 1):
            fx = wx + k * gap - dist + 0.25 * W
            if fx < wx:
                passed = k
            if -120 < fx < W + 120:
                top = foot_y - 0.27 * H
                d.rectangle((fx - 6, top, fx + 6, foot_y - 26), fill=INK)
                last = k == n
                fw, fh = 170, 112
                wave = 8 * math.sin(t * 7 + k)
                cloth = [(fx + 6, top), (fx + 6 + fw, top + wave), (fx + 6 + fw, top + fh + wave), (fx + 6, top + fh)]
                d.polygon(cloth, fill=GOLD if last else (235, 64, 64), outline=INK)
                d.text((fx + 6 + fw / 2, top + fh / 2 + wave / 2), str(k), font=ff, fill=INK if last else (255, 255, 255), anchor='mm')
        strides = dist / (stride_length('strong') * hf)
        walker(out, wx, foot_y, hf, strides, 'strong' if u > 0.5 else 'steady', True, sweat_t=t)
        if lt > 0.2:
            f = font('Inter-Black.otf', 48)
            text = f'MARATHON {max(1, passed)}/{n}'
            tw = text_w(text, f)
            cx, cy = 0.5 * W, 0.40 * H
            d.rounded_rectangle((cx - tw / 2 - 28, cy - 44, cx + tw / 2 + 28, cy + 44), 22, fill=INK, outline=(255, 255, 255), width=5)
            d.text((cx, cy), text, font=f, fill=GOLD if passed >= n else (255, 255, 255), anchor='mm')
        return {}

    # ---------------------------------------------------------- retro
    def retro(self, out, t, lt, p):
        q = dict(p)
        q.setdefault('walk', False)
        q.setdefault('sky', 'day')
        frozen = t if q['walk'] else float(p.get('freeze', t - lt))
        base = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        self.street(base, frozen, lt, q)
        g = ImageOps.grayscale(base.convert('RGB'))
        g = ImageOps.autocontrast(g, cutoff=1)
        sep = ImageOps.colorize(g, (36, 24, 14), (246, 226, 186)).convert('RGBA')
        out.alpha_composite(sep)
        if p.get('dial'):
            a = ease((lt - float(p.get('dialAt', 0))) / 0.3)
            if a > 0:
                out.alpha_composite(Image.new('RGBA', (W, H), (30, 20, 10, int(90 * a))))
                spr = dial(0.62 * W, lt - float(p.get('dialAt', 0)))
                s = 0.6 + 0.4 * a
                spr = spr.resize((int(spr.width * s), int(spr.height * s)), Image.BICUBIC)
                out.alpha_composite(spr, (int(W / 2 - spr.width / 2), int(0.47 * H - spr.height / 2)))
        grain = self._grain()
        rnd = random.Random(int(t * 30))
        ox, oy = rnd.randint(0, 39), rnd.randint(0, 39)
        gl = grain.crop((ox, oy, ox + W, oy + H))
        noise = Image.new('RGBA', (W, H), (255, 240, 210, 0))
        noise.putalpha(gl.point(lambda v: max(0, v - 200)))
        out.alpha_composite(noise)
        vig = self._vignette()
        out.alpha_composite(vig)
        flick = 18 * (0.5 + 0.5 * math.sin(t * 47)) * (0.5 + 0.5 * math.sin(t * 13))
        out.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(flick))))
        d = ImageDraw.Draw(out)
        if rnd.random() < 0.3:                   # a scratch now and then
            xx = rnd.random() * W
            d.line((xx, 0, xx + rnd.uniform(-20, 20), H), fill=(250, 235, 200, 50), width=2)
        return {}

    def _vignette(self):
        key = ('vig',)
        if key not in self._cache:
            w, h = W // 8, H // 8
            m = Image.new('L', (w, h), 0)
            for yy in range(h):
                for xx in range(w):
                    r = math.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
                    m.putpixel((xx, yy), int(190 * min(1.0, max(0.0, (r - 0.62) / 0.7)) ** 1.4))
            img = Image.new('RGBA', (W, H), (14, 8, 2, 0))
            img.putalpha(m.resize((W, H), Image.BICUBIC))
            self._cache[key] = img
        return self._cache[key]

    # ---------------------------------------------------------- split
    def split(self, out, t, lt, p):
        action = p.get('action')
        if action:
            left = Image.new('RGBA', (W, H), (0, 0, 0, 255))
            pl = dict(p)
            pl.update(mood='tired', sky_f=0.0, x_center=0.25)
            ACT.DRAW[action](self, left, t, lt, pl)
            right = Image.new('RGBA', (W, H), (0, 0, 0, 255))
            pr = dict(p)
            pr.update(mood='strong', sky_f=1.0, x_center=0.73)
            ACT.DRAW[action](self, right, t, lt, pr)
            g = ImageOps.grayscale(left.convert('RGB')).convert('RGBA')
            left = Image.blend(left, g, 0.85)
            left = ImageEnhance.Brightness(left).enhance(0.96)
            left.alpha_composite(Image.new('RGBA', (W, H), (26, 52, 108, 22)))
            right = ImageEnhance.Color(right).enhance(1.25)
            right = ImageEnhance.Brightness(right).enhance(1.07)
            u = ease(lt / 0.35)
            cut = int(W * (0.5 + 0.5 * (1 - u)))
            out.alpha_composite(left)
            mask = Image.new('L', (W, H), 0)
            md = ImageDraw.Draw(mask)
            pts = [(cut + (22 if k % 2 else -22), H * k / 20) for k in range(21)]
            md.polygon([(W, 0)] + pts + [(W, H)], fill=255)
            right.putalpha(mask)
            out.alpha_composite(right)
            d = ImageDraw.Draw(out)
            d.line(pts, fill=(255, 255, 255), width=10, joint='curve')
            f = font('Inter-Black.otf', 44)
            for text, cx, col in (('BEFORE · DAY 1', 0.25 * W, (150, 205, 255)), ('AFTER · DAY 100', 0.74 * W, GOLD)):
                tw = text_w(text, f)
                cy = 0.73 * H
                d.rounded_rectangle((cx - tw / 2 - 26, cy - 50, cx + tw / 2 + 26, cy + 50), 24, fill=INK, outline=col, width=6)
                d.text((cx, cy), text, font=f, fill=col, anchor='mm')
            return {}
        left = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        gname = p.get('gait', 'walk')
        prog = 'sky_f' in p                       # sky by progress: day-1 morning against the day-100 sunset
        self.street(left, t, lt, {'mood': 'tired', 'sky_f': 0.0, 'gait': gname} if prog
                    else {'mood': 'tired', 'rain': True, 'gait': gname}, walker_x=0.25 * W, hf=0.30 * H)
        right = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        self.street(right, t, lt, {'mood': 'strong', 'sky_f': 1.0, 'gait': gname} if prog
                    else {'mood': 'strong', 'sky': 'dusk', 'gait': gname}, walker_x=0.73 * W, hf=0.30 * H)
        g = ImageOps.grayscale(left.convert('RGB')).convert('RGBA')
        left = Image.blend(left, g, 0.85)
        left = ImageEnhance.Brightness(left).enhance(0.96)
        left.alpha_composite(Image.new('RGBA', (W, H), (26, 52, 108, 22)))
        right = ImageEnhance.Color(right).enhance(1.25)
        right = ImageEnhance.Brightness(right).enhance(1.07)
        u = ease(lt / 0.35)
        cut = int(W * (0.5 + 0.5 * (1 - u)))
        out.alpha_composite(left)
        mask = Image.new('L', (W, H), 0)
        md = ImageDraw.Draw(mask)
        pts = [(cut + (22 if k % 2 else -22), H * k / 20) for k in range(21)]
        md.polygon([(W, 0)] + pts + [(W, H)], fill=255)
        right.putalpha(mask)
        out.alpha_composite(right)
        d = ImageDraw.Draw(out)
        d.line(pts, fill=(255, 255, 255), width=10, joint='curve')
        f = font('Inter-Black.otf', 44)
        for text, cx, col in (('BEFORE · DAY 1', 0.25 * W, (150, 205, 255)), ('AFTER · DAY 100', 0.74 * W, GOLD)):
            tw = text_w(text, f)
            cy = 0.73 * H  # under the feet, clear of a two-line caption
            d.rounded_rectangle((cx - tw / 2 - 26, cy - 50, cx + tw / 2 + 26, cy + 50), 24, fill=INK, outline=col, width=6)
            d.text((cx, cy), text, font=f, fill=col, anchor='mm')
        return {}

    # ------------------------------------------- the habit-action scenes
    def bike(self, out, t, lt, p):
        return ACT.draw_bike(self, out, t, lt, p)

    def swim(self, out, t, lt, p):
        return ACT.draw_swim(self, out, t, lt, p)

    def squat(self, out, t, lt, p):
        return ACT.draw_squat(self, out, t, lt, p)

    def eat(self, out, t, lt, p):
        return ACT.draw_eat(self, out, t, lt, p)

    def plank(self, out, t, lt, p):
        return ACT.draw_plank(self, out, t, lt, p)

    def draw(self, out, scene, t, lt, p):
        fn = getattr(self, scene, None)
        if not fn or scene.startswith('_'):
            raise ValueError(f'unknown scene "{scene}"')
        return fn(out, t, lt, p)


def dial(width, lt):
    """A 1960s clip-on step counter: a cream dial in a bakelite case, the needle
    sweeping round to 10,000."""
    K = 2
    w = int(width * K)
    h = int(width * 1.18 * K)
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, r = w / 2, h * 0.55, w * 0.44
    d.rounded_rectangle((w * 0.36, 0, w * 0.64, h * 0.16), int(w * 0.04), fill=(60, 40, 28), outline=INK, width=int(8 * K))
    d.ellipse((cx - r - 14 * K, cy - r - 14 * K, cx + r + 14 * K, cy + r + 14 * K), fill=(60, 40, 28), outline=INK, width=int(8 * K))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(244, 232, 206), outline=(40, 30, 20), width=int(4 * K))
    fnum = font('Inter-Black.otf', int(w * 0.075))
    for k in range(11):
        a = math.radians(-225 + 270 * k / 10)
        x0, y0 = cx + math.cos(a) * r * 0.88, cy + math.sin(a) * r * 0.88
        x1, y1 = cx + math.cos(a) * r * 0.74, cy + math.sin(a) * r * 0.74
        d.line((x0, y0, x1, y1), fill=(40, 30, 20), width=int(6 * K))
        tx, ty = cx + math.cos(a) * r * 0.58, cy + math.sin(a) * r * 0.58
        d.text((tx, ty), str(k), font=fnum, fill=(190, 40, 30) if k == 10 else (40, 30, 20), anchor='mm')
    flab = font('Inter-Black.otf', int(w * 0.05))
    d.text((cx, cy + r * 0.26), 'x 1,000', font=flab, fill=(160, 40, 30), anchor='mm')
    d.text((cx, cy + r * 0.40), 'STEPS', font=flab, fill=(160, 40, 30), anchor='mm')
    sweep = ease(lt / 1.6)
    a = math.radians(-225 + 270 * sweep * 0.999)
    d.line((cx, cy, cx + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8), fill=(30, 20, 12), width=int(10 * K))
    d.ellipse((cx - 20 * K, cy - 20 * K, cx + 20 * K, cy + 20 * K), fill=(30, 20, 12))
    return img.resize((int(width), int(width * 1.18)), Image.LANCZOS)
