#!/usr/bin/env python3
"""kinetic.py — the "kinetic" look for a comic brief (comic.look: "kinetic"): bold
kinetic type and a live infographic instead of the paper map. Same brief, same
narration, captions, sound, kit and QA as the paper look (docs/comic-history.md,
"Look: kinetic"); only the picture differs.

Usage: python3 tools/comic-history/kinetic.py BRIEF.json CHUNKS.json OUT_DIR
           [--only 0,30,90] [--every N] [--layout] [--plan] [--plate DIR]

The "3d" look (comic.look: "3d") uses this file twice around Blender: --plan
writes OUT_DIR/plan3d.json (the fold count and 3D set per frame) for fold3d.py,
and --plate DIR draws the cards, numbers, labels and captions over the frames
Blender rendered in DIR (plate-00001.jpg ..., proj.json) instead of the flat
colour and the 2D gauge.

BRIEF is the narrated brief (beats carry durationSeconds and narrationSeconds).
Writes OUT_DIR/frames/frame-00001.png ... and OUT_DIR/timeline.json in the same
shape render.py writes, so audio.py, kit.py and qa-video.mjs read it unchanged.

The picture, 1080x1920 at 30 fps:
  - a flat colour field per beat (beat "kinetic": {"bg": "yellow"}) with slow
    diagonal stripes, so nothing is ever a still; beats change by "cut", "slide"
    (a colour wipe), "whip" (a fast wipe), "tear" (the old colour rips apart) or
    "punch" (frame 0 pops in);
  - big words that slam in one at a time in one card slot: "stamp" (a word or
    two), "number" (a big figure with its everyday comparison under it),
    "title" (a name and a date), "tag" (a small label). On a plain beat a card
    sits in the "top" or "mid" slot ("slot", mid by default) and only a card in
    the same slot replaces it, so two can stand together;
  - on beats with "stage": "gauge", a live stack of paper: the fold counter, the
    stack (every sheet drawn while they still fit), its height read out at the
    top, and comic.marks (everyday heights: a mug, a house, a mountain) sliding
    past as the camera zooms out by tens. "gauge" events grow it to a fold count
    ({"do": "gauge", "to": 23, "at": 0.2, "until": 1.6}; "from" restarts it);
  - "strip": a paper strip that keeps getting longer, for "it needs more paper";
  - explainer props (docs/explainer.md, drawn by props.py): "prop" puts an
    everyday object on screen ({"do": "prop", "prop": "phone" | "satellite" |
    "clock" | "earth" | "pedometer", "x": 0.5, "y": 0.48, "size": 0.3, "label": "...",
    "bob": true, "drift": {"at": 1, "until": 4, "to": 1}}; x, y are the centre as
    a share of the frame, size the width as a share of the frame width); "ring"
    draws a circle growing to "r" around a point ("pulse": true repeats it, for
    a signal); "beam" a dashed line "from" one point "to" another with a pulse
    running along it; "versus" two panels side by side, each with a clock and a
    read-out, for a test the viewer guesses ("ahead": "left" | "right" names the
    winner and counts its "result" up). Props stay until their "until" or the
    end of their beat;
  - a step rail at the top when the brief has "explainer.steps" and beats carry
    "step": the current step big in the accent colour, the done ones ticked, the
    next ones small and grey;
  - the challenge lane (docs/challenge.md), when the brief has "challenge":
    a live HUD top left, "DAY x/N" over the running count ("challenge.per" times
    the day, in "challenge.unit"), counting up to each beat's "day" and back to
    day 1 in the closing pull back; "calendar" crosses the days off a grid of N
    with red X marks up to its "day" ({"do": "calendar", "day": 30, "at": 0.3,
    "until": 2.4}), milestone days outlined in gold; "curve" draws a line chart
    that grows point by point ({"do": "curve", "points": [[3500, 100, "100%"],
    ...], "xRange": [2000, 12000], "yRange": [0, 110], "xLabel": "...", "yLabel": "...",
    "ticks": [4000, 8000, 12000], "bands": [{"from": 6000, "to": 8000,
    "text": "60+"}]}), for the evidence beat. A beat's "tone" (pain, mechanism,
    reward) colours its captions red, cyan or gold;
  - captions low centre, white on an ink pill, and the hook card on frame 0.
Needs Pillow.
"""
import json
import math
import os
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import props as PROPS  # noqa: E402
import figure as FIG  # noqa: E402

# WALKER_SHEETS=<dir with walker.png and walker_xray.png> swaps the code-drawn walker for the owner's
# drawn character in every scene (tools/comic-history/sheetwalker.py). Set before the worker pool forks.
if os.environ.get('WALKER_SHEETS'):
    import sheetwalker as SHEET  # noqa: E402
    SHEET.from_dir(os.environ['WALKER_SHEETS']).use()
if os.environ.get('WALKER3D'):        # the 3D walker (walker3d.py sprites); x-rays stay on the sheet
    import walker3dsprite as W3D  # noqa: E402
    W3D.Walker3D(os.environ['WALKER3D']).use()

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
RULES_PATH = os.path.join(HERE, '..', '..', 'shotcraft', 'retention-rules.json')
BLACK, BOLD = 'Inter-Black.otf', 'Inter-ExtraBold.otf'
W, H, FPS = 1080, 1920, 30
NARRATION_LEAD = 0.25                       # src/briefVideoUtils.js
PALETTE = {
    'yellow': (255, 207, 51), 'blue': (52, 120, 246), 'coral': (255, 94, 91), 'green': (16, 190, 140),
    'purple': (124, 77, 230), 'orange': (255, 140, 40), 'ink': (24, 24, 36), 'cream': (250, 242, 222),
}
INK = (20, 20, 30)
WHITE = (255, 255, 255)
PAPER = (252, 250, 244)
CAPTION_Y = 0.745                           # caption centre, above the phone's bottom 20%
CAPTION_SIZE = 60
CARD_Y = 0.215                              # card slot centre over a gauge
CARD_Y_TOP, CARD_Y_PLAIN = 0.22, 0.43       # the two card slots on a plain beat
STAGE_TOP, GROUND = 0.315, 0.665            # the gauge stage, as a share of the height
BAR_X = (0.08, 0.30)
ZOOM_STEP = 3                               # the camera zooms out three times at a step
MARK_RIGHT = 0.86
HOOK_SIZE, HOOK_MIN = 150, 96
STAMP_SIZE, NUMBER_SIZE = 150, 170
SAFE_BOTTOM, SAFE_RIGHT, RAIL = 0.8, 0.88, (0.45, 0.85)
STEP_Y = 0.07                               # the step rail of an explainer
VS_TOP, VS_BOTTOM = 0.31, 0.665             # the two panels of a "versus" test
ACCENT = (235, 64, 64)
ACCENT_ON = {'coral': (24, 24, 36)}         # the accent on a background of the same colour
METRE = 1e-4                                # one sheet: a tenth of a millimetre
TONES = {'pain': (255, 92, 92), 'mechanism': (90, 220, 255), 'reward': (255, 205, 60)}
GOLD = (255, 196, 40)
HUD_X, HUD_Y = 0.06, 0.045                  # the challenge HUD, top left
CAL_TOP, CAL_W = 0.295, 0.70                # the calendar grid of a challenge



def caps(text):
    """Upper-case for cards and thumbnails, but keep micro units: "µs".upper() is "ΜS"."""
    # a unit written after the micro sign stays as written: "38 µs" -> "38 µs", not "38 µS" (siemens)
    return ' '.join(w if w.startswith('\u00b5') else w.upper() for w in str(text).split(' '))

def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


_MEASURE = ImageDraw.Draw(Image.new('L', (1, 1)))


def text_w(text, f):
    return _MEASURE.textlength(text, font=f)


def fit(text, name, size, width, least):
    while size > least and text_w(text, font(name, size)) > width:
        size -= 4
    return font(name, max(size, least))


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def spring(dt, dur=0.35, amp=0.25, freq=3.2):
    """Overshoot for a slam: 0 at rest, a damped wobble after dt=0."""
    if dt < 0 or dt > dur * 3:
        return 0.0
    return amp * math.exp(-dt / dur * 3) * math.cos(dt * freq * 2 * math.pi)


def colour(name):
    return PALETTE.get(name, PALETTE['yellow']) if isinstance(name, str) else tuple(name)


def human(m):
    """A height in the unit a viewer would say."""
    if m < 0.01:
        return f'{m * 1000:.1f} mm'
    if m < 1:
        return f'{m * 100:.0f} cm' if m >= 0.1 else f'{m * 1000:.0f} mm'
    if m < 1000:
        return f'{m:.0f} m'
    km = m / 1000
    return f'{km:,.1f} km' if km < 100 else f'{km:,.0f} km'


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


class Film:
    def __init__(self, brief, chunks):
        self.brief = brief
        comic = brief['comic']
        beats = brief['beats']
        starts, frame = [], 0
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
            at = self.B[-1] + self.vo[-1] + float(ending.get('at', -0.6))
            self.pull = (at, at + 1.5)
        self.end = max(t, (self.pull[1] if self.pull else 0) + 0.6) + float(ending.get('hold', 0.8))
        self.frames = int(round(self.end * FPS))
        self.kin = [b.get('kinetic', {}) for b in beats]
        self.enter = [b.get('camera', {}).get('enter', 'cut' if i else 'punch') for i, b in enumerate(beats)]
        self.events = []
        for i, beat in enumerate(beats):
            for k, ev in enumerate(beat.get('events', [])):
                e = dict(ev)
                e['t'] = self.B[i] + float(e.get('at', 0))
                if 'until' in e:
                    e['t_end'] = self.B[i] + float(e['until'])
                e['beat'] = i
                e['seed'] = 100 + i * 20 + k
                self.events.append(e)
            if any(e.get('do') == 'tear' for e in beat.get('events', [])):
                self.enter[i] = 'tear'
        self.events.sort(key=lambda e: e['t'])
        self.shots = self.shot_plan()
        self.scenes = FIG.Scenes()
        self.cards = self.card_plan()
        self.props = self.prop_plan()
        self.step_names = list((brief.get('explainer') or {}).get('steps') or [])
        self.step = [int(b['step']) if isinstance(b.get('step'), int) and b['step'] > 0 else 0 for b in beats]
        self.marks = [dict(m) for m in comic.get('marks', [])]
        self.challenge = brief.get('challenge') if isinstance(brief.get('challenge'), dict) else None
        self.tone = [b.get('tone', 'neutral') for b in beats]
        self.day_plan()
        self.fold_plan()
        self.captions = self.caption_times(chunks)
        hook = comic.get('hook')
        text = hook if isinstance(hook, str) else (hook or {}).get('text')
        if hook is not False and not text:
            text = ' '.join((beats[0].get('narration') or '').split()[:4])
        self.hook = {'text': text, 'until': float((hook or {}).get('until', 1.8)) if isinstance(hook, dict) else 1.8} if text else None
        self._cache = {}
        self.look = comic.get('look', 'kinetic')
        self.plate = None                        # 3d look: Blender's frames and where things land on them
        self.proj = {}
        self.fold3 = None

    def shot_plan(self):
        """A beat's "kinetic": {"shots": [{"scene": "street", "at": 0}, ...]}: moving sets
        drawn by figure.py, each until the next shot of its beat. The first shot
        starts at the cut, not after the narration lead."""
        out = []
        for i, k in enumerate(self.kin):
            shots = k.get('shots') or []
            beat_end = self.seg[i + 1] if i + 1 < len(self.seg) else self.end
            row = []
            for n, sh in enumerate(sorted(shots, key=lambda x: float(x.get('at', 0)))):
                e = dict(sh)
                e['t'] = self.seg[i] if n == 0 else self.B[i] + float(e.get('at', 0))
                row.append(e)
            for n, e in enumerate(row):
                e['t_end'] = row[n + 1]['t'] if n + 1 < len(row) else beat_end
                e['first'] = n == 0
            out.append(row)
        return out

    def shot_at(self, i, t):
        for e in self.shots[i]:
            if e['t'] <= t < e['t_end'] + 1e-6:
                return e
        return self.shots[i][-1] if self.shots[i] else None

    def draw_shot(self, out, i, t, bg):
        """The moving set behind a beat with shots: a slow push in, a punch and a
        flash on each cut inside the beat."""
        e = self.shot_at(i, t)
        lt = t - e['t']
        scene = e.get('scene', 'street')
        if scene == 'flat':
            self.background(out, bg, t)
            return
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        marks = self.scenes.draw(layer, scene, t, lt, e)
        z = 1.0 + (float(e.get('zoom', 1.06)) - 1.0) * ease(lt / max(0.5, e['t_end'] - e['t']))
        if not e['first'] and lt < 0.14:
            z *= 1.0 + 0.08 * (1 - ease(lt / 0.14))
        if z > 1.001:
            cw, ch = W / z, H / z
            fx, fy = float(e.get('fx', 0.5)), float(e.get('fy', 0.5))
            x0, y0 = (W - cw) * fx, (H - ch) * fy
            layer = layer.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
        out.alpha_composite(layer)
        if e.get('count'):
            self.draw_count(out, e['count'], i, t)
        if not e['first'] and lt < 0.09:
            out.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(110 * (1 - lt / 0.09)))))
        return marks

    def draw_count(self, out, c, i, t):
        """A live step counter beside the walker: {"from": 0, "to": 10000, "at": 0.2, "until": 2.8}."""
        a, b = self.B[i] + float(c.get('at', 0)), self.B[i] + float(c.get('until', 2))
        val = float(c.get('from', 0)) + (float(c.get('to', 0)) - float(c.get('from', 0))) * ease((t - a) / max(0.1, b - a))
        val = int(round(val / 10) * 10)
        done = t >= b
        fn, fu = font(BLACK, 92), font(BOLD, 40)
        text = f'{val:,}'
        unit = caps(str(c.get('unit', 'steps')))
        bw = max(text_w(text, fn), text_w(unit, fu)) + 70
        cx, cy = float(c.get('x', 0.70)) * W, float(c.get('y', 0.44)) * H
        d = ImageDraw.Draw(out)
        d.rounded_rectangle((cx - bw / 2 + 10, cy - 80 + 10, cx + bw / 2 + 10, cy + 80 + 10), 28, fill=(0, 0, 0, 110))
        d.rounded_rectangle((cx - bw / 2, cy - 80, cx + bw / 2, cy + 80), 28, fill=INK, outline=GOLD if done else WHITE, width=6)
        d.text((cx, cy - 18), text, font=fn, fill=GOLD if done else WHITE, anchor='mm')
        d.text((cx, cy + 50), unit, font=fu, fill=(170, 170, 185), anchor='mm')

    def set3d(self, i):
        return self.kin[i].get('set3d', 'climb')

    def plan3d(self):
        """Per frame for fold3d.py: the fold count, the beat's 3D set, the time into
        the beat, and whether the count races too fast to show each fold."""
        gauges = [e for e in self.events if e['do'] == 'gauge']
        spans = []
        for g in gauges:
            a = int(round(g['t'] * FPS))
            b = int(round(g.get('t_end', g['t'] + 1.0) * FPS))
            a, b = max(0, min(a, self.frames - 1)), max(0, min(b, self.frames - 1))
            rate = abs(self.fold[b] - self.fold[a]) / max(1e-3, (b - a) / FPS)
            spans.append((a, b, rate))
        restart = {}
        for g in gauges:                         # a beat that restarts the count shows it from its first frame
            if 'from' in g and g['beat'] not in restart:
                restart[g['beat']] = (g['t'], float(g['from']))
        frames = []
        for n in range(self.frames):
            t = n / FPS
            i = self.beat_at(t)
            race = any(a <= n <= b and rate > 6.0 for a, b, rate in spans)
            fv = self.fold[n]
            if i in restart and t < restart[i][0]:
                fv = restart[i][1]
            frames.append({'f': round(fv, 5), 'set': self.set3d(i), 'tb': round(t - self.seg[i], 4),
                           'beat': i, **({'race': True} if race else {})})
        return {'fps': FPS, 'size': [W, H], 'frames': frames}

    # ------------------------------------------------------------ timing
    def beat_at(self, t):
        i = 0
        for k, s in enumerate(self.seg):
            if t >= s:
                i = k
        return i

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
        if out:
            out[0][0] = 0.0
        for k in range(len(out)):
            nxt = out[k + 1][0] if k + 1 < len(out) else self.end
            if nxt - out[k][1] < 0.8:
                out[k][1] = nxt
            else:
                out[k][1] += 0.3
        return out

    def card_plan(self):
        """One card slot: a card stays until the next card of its beat lands, its
        own "until", or the end of its beat."""
        kinds = ('stamp', 'number', 'title', 'tag')
        cards = [e for e in self.events if e['do'] in kinds]
        for e in cards:
            gauge = self.kin[e['beat']].get('stage') == 'gauge'
            e['slot'] = 'gauge' if gauge else e.get('slot', 'mid')
        for n, e in enumerate(cards):
            beat_end = self.seg[e['beat'] + 1] if e['beat'] + 1 < len(self.seg) else self.end
            nxt = next((c['t'] for c in cards[n + 1:] if c['beat'] == e['beat'] and c['slot'] == e['slot']), beat_end)
            e['t_end'] = min(e.get('t_end', nxt), nxt, beat_end)
        return cards

    def prop_plan(self):
        """Explainer props stay until their own "until" or the end of their beat."""
        out = []
        for e in self.events:
            if e['do'] not in ('prop', 'ring', 'beam', 'versus', 'calendar', 'curve'):
                continue
            beat_end = self.seg[e['beat'] + 1] if e['beat'] + 1 < len(self.seg) else self.end
            e['t_end'] = min(e.get('t_end', beat_end), beat_end)
            out.append(e)
        return out

    def day_plan(self):
        """The challenge counter: for each beat, when the day count climbs from the
        day the last beat reached to this beat's "day" (with its calendar when the
        beat has one, else over the first part of its narration)."""
        self.days = []
        if not self.challenge:
            return
        prev = 1
        for i, beat in enumerate(self.brief['beats']):
            day = int(beat.get('day') or prev)
            cal = next((e for e in self.events if e['beat'] == i and e['do'] == 'calendar'), None)
            if cal:
                a, b = cal['t'] + 0.15, cal.get('t_end', cal['t'] + 2.4) - 0.4
            else:
                a = self.B[i] + 0.1
                b = a + max(0.6, min(2.2, 0.55 * self.vo[i]))
            self.days.append((a, max(a + 0.3, b), prev, day))
            prev = day

    def day_at(self, t):
        if not self.days:
            return 0
        val = self.days[0][2]
        for a, b, d0, d1 in self.days:
            if t < a:
                break
            val = d0 + (d1 - d0) * ease((t - a) / (b - a))
        if self.pull and t > self.pull[0] + 0.3:      # the loop: back to day one
            u = ease((t - self.pull[0] - 0.3) / 0.9)
            val = val + (1 - val) * u
        return max(1, int(round(val)))

    def fold_plan(self):
        """The fold count over time, sampled per frame, and the camera's scale
        (metres per pixel), which zooms out by tens with a short ease."""
        gauges = [e for e in self.events if e['do'] == 'gauge']
        f = [0.0] * self.frames
        cur = 0.0
        gi = 0
        start_val = 0.0
        for n in range(self.frames):
            t = n / FPS
            while gi < len(gauges) and t >= gauges[gi]['t']:
                g = gauges[gi]
                start_val = float(g['from']) if 'from' in g else cur
                gi += 1
            g = gauges[gi - 1] if gi else None
            if g is None:
                cur = 0.0
            else:
                end = g.get('t_end', g['t'] + 1.0)
                u = (t - g['t']) / max(1e-3, end - g['t'])
                cur = start_val + (float(g['to']) - start_val) * ease(u)
            f[n] = cur
        self.fold = f
        stage_px = (GROUND - STAGE_TOP) * H
        level = []
        for n in range(self.frames):
            T = METRE * 2 ** f[n]
            level.append(math.ceil(math.log(T / (0.82 * stage_px), ZOOM_STEP) + 1e-9))
        # ease the zoom: log scale follows the level at about 8 per second
        s = []
        cur = level[0] if level else 0
        for n in range(self.frames):
            target = level[n]
            if abs(target - cur) > 6:            # a restart jumps, a climb glides
                cur = target
            cur += (target - cur) * min(1.0, 9.0 / FPS)
            s.append(ZOOM_STEP ** cur)
        self.scale = s
        # marks: when the top of the stack passes each one
        for m in self.marks:
            m['passed'] = None
            for n in range(1, self.frames):
                if METRE * 2 ** f[n - 1] < m['h'] <= METRE * 2 ** f[n] and self.kin[self.beat_at(n / FPS)].get('stage') == 'gauge':
                    if m['passed'] is None or n / FPS - m['passed'] > 1.0:
                        m.setdefault('passes', []).append(n / FPS)
                    m['passed'] = n / FPS
        # fold ticks for the sound, only when the count climbs slowly enough to hear each one
        self.ticks = []
        last = None
        for n in range(1, self.frames):
            if int(f[n] + 1e-6) != int(f[n - 1] + 1e-6) and f[n] > f[n - 1]:
                t = n / FPS
                if last is None or t - last > 0.28:
                    self.ticks.append(t)
                    last = t

    # ------------------------------------------------------------ pieces
    def stripes(self, bg):
        key = ('stripes', bg)
        if key not in self._cache:
            S = int(H * 1.6)
            img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            dark = lum(bg) > 90
            fill = (0, 0, 0, 16) if dark else (255, 255, 255, 14)
            for x in range(-S, S * 2, 120):
                d.polygon([(x, 0), (x + 48, 0), (x + 48 - S, S), (x - S, S)], fill=fill)
            self._cache[key] = img
        return self._cache[key]

    def background(self, out, bg, t):
        out.paste(bg, (0, 0, W, H))
        st = self.stripes(bg)
        off = int((t * 40) % 120)
        out.alpha_composite(st, (-int(H * 0.3) + off, -int(H * 0.3)))

    def card_sprite(self, e, plain):
        key = ('card', e['seed'], plain)
        if key in self._cache:
            return self._cache[key]
        width = W * (0.74 if plain else 0.80)     # clear of the button rail on the right
        kind = e['do']
        text = str(e.get('text', ''))
        if kind == 'number':
            f = fit(text, BLACK, NUMBER_SIZE + (20 if plain else 0), width - 80, 96)
            sub = e.get('compare')
            fs = fit(sub, BOLD, 58, width - 80, 44) if sub else None
            tw = max(text_w(text, f), text_w(sub, fs) if sub else 0)
            bw, bh = int(tw + 90), int(f.size * 1.12 + (fs.size * 1.5 if sub else 0) + 60)
            fill, ink = WHITE, INK
        elif kind == 'stamp':
            f = fit(caps(text), BLACK, STAMP_SIZE + (10 if plain else 0), width - 110, 90)
            text = caps(text)
            fs, sub = None, None
            bw, bh = int(text_w(text, f) + 80), int(f.size * 1.2 + 40)
            fill, ink = INK, WHITE
        elif kind == 'title':
            f = fit(text, BLACK, 96, width - 70, 60)
            fs, sub = None, None
            bw, bh = int(text_w(text, f) + 80), int(f.size * 1.3 + 40)
            fill, ink = WHITE, INK
        else:                                    # tag
            f = fit(text, BOLD, 64, width - 60, 44)
            fs, sub = None, None
            bw, bh = int(text_w(text, f) + 60), int(f.size * 1.4 + 24)
            fill, ink = INK, WHITE
        pad = 22
        img = Image.new('RGBA', (bw + pad, bh + pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((pad, pad, bw + pad - 1, bh + pad - 1), 26, fill=(0, 0, 0, 120))
        d.rounded_rectangle((0, 0, bw - 1, bh - 1), 26, fill=fill, outline=INK, width=8)
        if kind == 'number' and sub:
            d.text((bw / 2, 30 + f.size * 0.56), text, font=f, fill=ink, anchor='mm')
            d.text((bw / 2, 30 + f.size * 1.12 + fs.size * 0.75), sub, font=fs, fill=(90, 90, 105), anchor='mm')
        else:
            d.text((bw / 2, bh / 2), text, font=f, fill=ink, anchor='mm')
        sizes = [f.size] + ([fs.size] if fs else [])
        self._cache[key] = (img, min(sizes))
        return self._cache[key]

    def card_box(self, e, at):
        """Where a card sits on screen (x0, y0, x1, y1), for drawing and the layout check."""
        plain = self.kin[e['beat']].get('stage') != 'gauge'
        img, _ = self.card_sprite(e, plain)
        cy = {'gauge': CARD_Y, 'top': CARD_Y_TOP, 'mid': CARD_Y_PLAIN}[e['slot']] * H
        x0 = int(W / 2 - img.width / 2)
        y0 = int(cy - img.height / 2)
        if self.challenge and e['slot'] == 'top':   # a tall card (a number with its comparison) clears the HUD
            y0 = max(y0, int(self.hud_bottom() + 0.012 * H))
        return x0, y0, x0 + img.width, y0 + img.height

    def hud_bottom(self):
        """Lowest pixel of the challenge HUD box, shadow included (same sizes as draw_hud)."""
        return HUD_Y * H + 150 + (74 if (self.challenge or {}).get('per') else 0) + 10

    def draw_cards(self, out, t):
        for e in self.cards:
            if not (e['t'] <= t < e['t_end'] + 0.18):
                continue
            plain = self.kin[e['beat']].get('stage') != 'gauge'
            img, _ = self.card_sprite(e, plain)
            dt = t - e['t']
            s = 1.0
            if dt < 0.12:                        # slam: from big to size
                s = 1.6 - 0.6 * ease(dt / 0.12)
            else:
                s = 1.0 + spring(dt - 0.12, 0.3, 0.06, 3.0)
            lift = t - e['t_end']
            alpha = 1.0
            dy = 0
            if lift > 0:                         # lifts away
                alpha = max(0.0, 1 - lift / 0.18)
                dy = -int(160 * ease(lift / 0.18))
            sprite = img
            if abs(s - 1) > 1e-3:
                sprite = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BICUBIC)
            if alpha < 1:
                a = sprite.getchannel('A').point(lambda v: int(v * alpha))
                sprite = sprite.copy()
                sprite.putalpha(a)
            x0, y0, x1, y1 = self.card_box(e, t)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + dy
            rot = e.get('tilt', (-2.5 if e['seed'] % 2 else 2.0) if e['do'] == 'stamp' else 0)
            if rot:
                sprite = sprite.rotate(rot, Image.BICUBIC, expand=True)
            out.alpha_composite(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)))

    def draw_gauge(self, out, n, t, bg):
        d = ImageDraw.Draw(out)
        f = self.fold[n]
        T = METRE * 2 ** f
        s = self.scale[n]
        top_y, ground = STAGE_TOP * H, GROUND * H
        x0, x1 = BAR_X[0] * W, BAR_X[1] * W
        ink_on = INK if lum(bg) > 90 else WHITE
        # ground
        d.rectangle((0, ground, W, ground + 10), fill=ink_on)
        # marks: a dashed line and a label chip, sliding down as the camera zooms out
        fm = font(BOLD, 44)
        for m in self.marks:
            y = ground - m['h'] / s
            if y < top_y - 10 or ground - y < 18:
                continue
            fade = min(1.0, (ground - y - 18) / 60)
            col = ink_on
            for xx in range(int(x1 + 20), int(MARK_RIGHT * W), 34):
                d.line((xx, y, xx + 18, y), fill=col, width=5)
            label = f"{m['text']}  {human(m['h'])}"
            lw = text_w(label, fm)
            bx1 = MARK_RIGHT * W
            bx0 = bx1 - lw - 36
            pop = 0.0
            for p in m.get('passes', []):
                pop = max(pop, spring(t - p, 0.3, 0.25, 2.5) if t >= p else 0)
            sc = 1 + pop
            h2 = 60 * sc
            chip = (bx0 - (sc - 1) * lw / 2, y - 8 - h2, bx1 + (sc - 1) * lw / 2, y - 8)
            passed = T >= m['h']
            fill = WHITE if passed else (lum(bg) > 90 and (255, 255, 255) or (60, 60, 80))
            if fade < 1:
                fill = tuple(int(c * fade + b * (1 - fade)) for c, b in zip(fill, bg))
            d.rounded_rectangle(chip, 14, fill=fill, outline=INK if passed else None, width=4)
            d.text(((chip[0] + chip[2]) / 2, (chip[1] + chip[3]) / 2), label, font=fm, fill=INK if passed or lum(bg) > 90 else WHITE, anchor='mm')
        # the stack
        bh = T / s
        y_top = ground - bh
        d.rectangle((x0 + 12, y_top + 12, x1 + 12, ground), fill=(0, 0, 0))
        d.rectangle((x0, y_top, x1, ground), fill=PAPER, outline=INK, width=6)
        sheets = 2 ** f
        gap = bh / sheets if sheets > 0 else bh
        if gap >= 5 and sheets > 1:
            k = 1
            while ground - k * gap > y_top + 2:
                yy = ground - k * gap
                d.line((x0 + 6, yy, x1 - 6, yy), fill=(190, 185, 170), width=2)
                k += 1
        elif sheets > 1:
            for yy in range(int(y_top) + 6, int(ground), 7):
                d.line((x0 + 6, yy, x1 - 6, yy), fill=(232, 228, 215), width=2)
        # height read-out above the stack
        fr = font(BLACK, 58)
        label = human(T)
        lw = text_w(label, fr)
        cx = max(x0 + lw / 2, (x0 + x1) / 2)
        ry = y_top - 54
        chip, txt = (INK, WHITE) if lum(bg) > 90 else (WHITE, INK)
        d.rounded_rectangle((cx - lw / 2 - 22, ry - 38, cx + lw / 2 + 22, ry + 38), 18, fill=chip)
        d.text((cx, ry), label, font=fr, fill=txt, anchor='mm')
        # fold counter, top left
        k = int(f + 1e-6)
        last = max([tt for tt in self.ticks if tt <= t] or [-9])
        pop = spring(t - last, 0.25, 0.18, 3) if t - last < 1 else 0
        fl = font(BLACK, 62)
        fnum = font(BLACK, int(150 * (1 + pop)))
        d.text((0.07 * W, 0.055 * H), 'FOLDS', font=fl, fill=ink_on, anchor='lt', stroke_width=0)
        d.text((0.07 * W + text_w('FOLDS', fl) + 30, 0.055 * H + 66), str(k), font=fnum, fill=WHITE,
               anchor='ls', stroke_width=8, stroke_fill=INK)

    # ------------------------------------------------------------ explainer props
    def prop_sprite(self, e, t):
        kind = e.get('prop', 'phone')
        size = float(e.get('size', 0.3)) * W
        lt = t - e['t']
        if kind == 'phone':
            drift = 0.0
            dr = e.get('drift')
            if dr:
                a, b = self.B[e['beat']] + float(dr.get('at', 0)), self.B[e['beat']] + float(dr.get('until', 3))
                drift = float(dr.get('to', 1)) * ease((t - a) / max(0.1, b - a))
            return PROPS.phone(size, lt, drift, truth=bool(dr))
        if kind == 'pedometer':
            c = e.get('count', {})
            a, b = self.B[e['beat']] + float(c.get('at', 0)), self.B[e['beat']] + float(c.get('until', 2))
            val = float(c.get('from', 0)) + (float(c.get('to', 0)) - float(c.get('from', 0))) * ease((t - a) / max(0.1, b - a))
            return PROPS.pedometer(size, lt, round(val / 10) * 10, float(c.get('goal', 10000)), str(c.get('unit', 'steps')))
        if kind == 'satellite':
            return PROPS.satellite(size, lt + e['seed'] * 0.37)
        if kind == 'clock':
            return PROPS.clock(size / 2, lt, float(e.get('rate', 1)))
        key = ('earth', int(size))
        if key not in self._cache:
            self._cache[key] = PROPS.earth(size)
        return self._cache[key]

    def pop(self, e, t):
        """Scale and alpha for a prop: pops in with a little overshoot, shrinks away."""
        dt = t - e['t']
        s = 0.55 + 0.45 * ease(dt / 0.16) + (spring(dt - 0.16, 0.3, 0.08, 2.5) if dt > 0.16 else 0)
        a = 1.0
        left = e['t_end'] - t
        if left < 0.15:
            a = max(0.0, left / 0.15)
            s *= 0.85 + 0.15 * a
        return s, a

    def put(self, out, spr, cx, cy, s=1.0, a=1.0):
        if abs(s - 1) > 1e-3:
            spr = spr.resize((max(1, int(spr.width * s)), max(1, int(spr.height * s))), Image.BICUBIC)
        if a < 1:
            spr = spr.copy()
            spr.putalpha(spr.getchannel('A').point(lambda v: int(v * a)))
        out.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))

    def chip(self, out, text, cx, cy, size=42, fill=INK, ink=WHITE):
        f = font(BOLD, size)
        tw = text_w(text, f)
        d = ImageDraw.Draw(out)
        d.rounded_rectangle((cx - tw / 2 - 24, cy - size * 0.85, cx + tw / 2 + 24, cy + size * 0.85), int(size * 0.8), fill=fill)
        d.text((cx, cy), text, font=f, fill=ink, anchor='mm')

    def prop_box(self, e):
        """Where a prop sits at rest (x0, y0, x1, y1), for the layout check."""
        if e['do'] in ('versus', 'curve'):
            return 0.07 * W, VS_TOP * H, 0.87 * W, VS_BOTTOM * H
        if e['do'] == 'calendar':
            _, _, _, _, x0, y0, gw, gh = self.cal_geom()
            return x0 - 30, y0 - 30, x0 + gw + 30, y0 + gh + 30
        x, y = float(e.get('x', 0.5)) * W, float(e.get('y', 0.48)) * H
        if e['do'] == 'ring':
            r = float(e.get('r', 0.2)) * W
            return x - r, y - r, x + r, y + r
        if e['do'] == 'beam':
            (ax, ay), (bx, by) = e.get('from', [0.3, 0.3]), e.get('to', [0.6, 0.6])
            return min(ax, bx) * W, min(ay, by) * H, max(ax, bx) * W, max(ay, by) * H
        size = float(e.get('size', 0.3)) * W
        hgt = {'phone': 1.92, 'pedometer': 1.92, 'satellite': 0.62, 'clock': 1.0, 'earth': 0.34}.get(e.get('prop', 'phone'), 1.0) * size
        y1 = y + hgt / 2 + (70 if e.get('label') else 0)
        return x - size / 2, y - hgt / 2, x + size / 2, y1

    def draw_props(self, out, t, bg):
        ink_on = INK if lum(bg) > 90 else WHITE
        for e in self.props:
            if not (e['t'] <= t < e['t_end']):
                continue
            s, a = self.pop(e, t)
            x, y = float(e.get('x', 0.5)) * W, float(e.get('y', 0.48)) * H
            if e['do'] == 'prop':
                if e.get('bob'):
                    y += 10 * math.sin(2 * math.pi * t / 2.6 + e['seed'])
                spr = self.prop_sprite(e, t)
                self.put(out, spr, x, y, s, a)
                if e.get('label') and a > 0.5:
                    self.chip(out, str(e['label']), x, y + spr.height / 2 + 34, 40,
                              *((INK, WHITE) if lum(bg) > 90 else (WHITE, INK)))
            elif e['do'] == 'ring':
                r = float(e.get('r', 0.2)) * W
                d = ImageDraw.Draw(out)
                col = tuple(e.get('colour', ink_on))
                if e.get('pulse'):
                    for k in range(3):
                        ph = ((t - e['t']) / 1.2 + k / 3) % 1
                        rr = r * (0.15 + 0.85 * ph)
                        layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
                        ImageDraw.Draw(layer).ellipse((x - rr, y - rr, x + rr, y + rr), outline=col + (int(220 * (1 - ph) * a),), width=7)
                        out.alpha_composite(layer)
                else:
                    rr = r * ease((t - e['t']) / float(e.get('grow', 0.8)))
                    if rr > 4:
                        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=col, width=8)
            elif e['do'] == 'beam':
                (ax, ay), (bx, by) = e.get('from', [0.3, 0.3]), e.get('to', [0.6, 0.6])
                ax, ay, bx, by = ax * W, ay * H, bx * W, by * H
                d = ImageDraw.Draw(out)
                n = int(math.hypot(bx - ax, by - ay) / 36)
                for k in range(n):
                    u0, u1 = k / n, (k + 0.55) / n
                    d.line((ax + (bx - ax) * u0, ay + (by - ay) * u0, ax + (bx - ax) * u1, ay + (by - ay) * u1),
                           fill=(255, 214, 80), width=8)
                u = ((t - e['t']) / float(e.get('period', 1.2))) % 1
                px, py = ax + (bx - ax) * u, ay + (by - ay) * u
                d.ellipse((px - 22, py - 22, px + 22, py + 22), fill=(255, 236, 140), outline=INK, width=5)
            elif e['do'] == 'versus':
                self.draw_versus(out, e, t)
            elif e['do'] == 'calendar':
                self.draw_calendar(out, e, t)
            elif e['do'] == 'curve':
                self.draw_curve(out, e, t)

    def draw_hud(self, out, t):
        """The challenge HUD, top left: DAY x/N over the running count."""
        if not self.challenge:
            return
        day = self.day_at(t)
        days = int(self.challenge.get('days', 100))
        per = self.challenge.get('per')
        unit = caps(str(self.challenge.get('unit', '')))
        hits = [b for a, b, d0, d1 in self.days if d1 != d0 and d1 in self.milestones()]
        pop = max([spring(t - b, 0.3, 0.22, 2.6) for b in hits if 0 <= t - b < 1] or [0])
        x, y = HUD_X * W, HUD_Y * H
        d = ImageDraw.Draw(out)
        fl, fn, fs = font(BLACK, 46), font(BLACK, int(118 * (1 + pop))), font(BLACK, 54)
        num = str(day)
        total = f'{per * day:,} {unit}'.strip() if per else ''
        ft = font(BLACK, 50)
        w1 = text_w('DAY', fl) + 22 + text_w(num, fn) + 10 + text_w(f'/{days}', fs)
        bw = max(w1, text_w(total, ft) if total else 0) + 60
        bh = 150 + (74 if total else 0)
        d.rounded_rectangle((x + 10, y + 10, x + bw + 10, y + bh + 10), 28, fill=(0, 0, 0, 110))
        d.rounded_rectangle((x, y, x + bw, y + bh), 28, fill=INK, outline=WHITE, width=5)
        base = y + 122
        cx = x + 30
        d.text((cx, base - 12), 'DAY', font=fl, fill=GOLD, anchor='ls')
        cx += text_w('DAY', fl) + 22
        d.text((cx, base), num, font=fn, fill=WHITE, anchor='ls')
        cx += text_w(num, fn) + 10
        d.text((cx, base - 4), f'/{days}', font=fs, fill=(150, 150, 165), anchor='ls')
        if total:
            d.text((x + 30, y + bh - 26), total, font=ft, fill=TONES['mechanism'], anchor='ls')

    def milestones(self):
        return [int(b['milestone']) for b in self.brief['beats'] if isinstance(b.get('milestone'), int) and b['milestone'] > 0]

    def cal_geom(self):
        days = int((self.challenge or {}).get('days', 100))
        cols = 10 if days > 30 else 7
        rows = math.ceil(days / cols)
        cell = min(CAL_W * W / cols, (GROUND - CAL_TOP - 0.03) * H / rows)
        gw, gh = cell * cols, cell * rows
        x0 = W * 0.47 - gw / 2
        return days, cols, rows, cell, x0, CAL_TOP * H + 0.03 * H, gw, gh

    def calendar_times(self, e):
        """When each newly crossed day gets its X: spread over the event."""
        prev = 0
        for f in self.events:
            if f['do'] == 'calendar' and f['t'] < e['t']:
                prev = max(prev, int(f.get('day', 0)))
        day = int(e.get('day', prev))
        a, b = e['t'] + 0.15, e.get('t_end', e['t'] + 2.4) - 0.4
        n = max(1, day - prev)
        return prev, day, [a + (b - a) * ease((k + 1) / n) for k in range(n)]

    def draw_calendar(self, out, e, t):
        days, cols, rows, cell, x0, y0, gw, gh = self.cal_geom()
        prev, day, times = self.calendar_times(e)
        s, a = self.pop(e, t)
        if e.get('settled'):
            s = 1.0
        panel = Image.new('RGBA', (int(gw + 60), int(gh + 60)), (0, 0, 0, 0))
        d = ImageDraw.Draw(panel)
        d.rounded_rectangle((0, 0, panel.width - 1, panel.height - 1), 26, fill=WHITE, outline=INK, width=8)
        gold = set(self.milestones())
        for k in range(days):
            r, c = divmod(k, cols)
            cx0, cy0 = 30 + c * cell, 30 + r * cell
            box = (cx0 + 4, cy0 + 4, cx0 + cell - 4, cy0 + cell - 4)
            num = k + 1
            d.rounded_rectangle(box, 8, fill=(238, 236, 228), outline=GOLD if num in gold else (200, 198, 190), width=6 if num in gold else 2)
            if num <= prev:
                u = 1.0
            elif num <= day:
                at = times[num - prev - 1]
                u = 0.0 if t < at else min(1.0, (t - at) / 0.12)
            else:
                u = 0.0
            if u > 0:
                m = cell * 0.2
                ax, ay, bx, by = box[0] + m, box[1] + m, box[2] - m, box[3] - m
                w = max(5, int(cell * 0.11))
                d.line((ax, ay, ax + (bx - ax) * min(1, u * 2), ay + (by - ay) * min(1, u * 2)), fill=ACCENT, width=w)
                if u > 0.5:
                    v = (u - 0.5) * 2
                    d.line((bx, ay, bx - (bx - ax) * v, ay + (by - ay) * v), fill=ACCENT, width=w)
        self.put(out, panel, x0 + gw / 2, y0 + gh / 2, s, a)

    def draw_curve(self, out, e, t):
        s, a = self.pop(e, t)
        if e.get('settled'):                     # the same chart carried on from the beat before
            s = 1.0
        x0, y0, x1, y1 = 0.07 * W, VS_TOP * H, 0.87 * W, VS_BOTTOM * H
        panel = Image.new('RGBA', (int(x1 - x0), int(y1 - y0)), (0, 0, 0, 0))
        d = ImageDraw.Draw(panel)
        pw, ph = panel.size
        d.rounded_rectangle((0, 0, pw - 1, ph - 1), 30, fill=WHITE, outline=INK, width=8)
        L, R, T, B = 110, pw - 50, 110, ph - 120
        (xa, xb), (ya, yb) = e.get('xRange', [0, 1]), e.get('yRange', [0, 1])
        X = lambda v: L + (R - L) * (v - xa) / (xb - xa)
        Y = lambda v: B - (B - T) * (v - ya) / (yb - ya)
        dt = t - e['t']
        for k, band in enumerate(e.get('bands', [])):
            u = ease((dt - float(band.get('at', 1.6 + 0.5 * k))) / 0.3)
            if u <= 0:
                continue
            bx0, bx1 = X(band['from']), X(band['to'])
            col = tuple(band.get('colour', TONES['reward'] if k else TONES['mechanism']))
            layer = Image.new('RGBA', panel.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).rectangle((bx0, T - 10, bx1, B), fill=col + (int(110 * u),))
            panel.alpha_composite(layer)
            label = caps(band.get('text', ''))
            fb = fit(label, BLACK, 42, max(bx1 - bx0 + 120, 160), 30)
            lx = min(max((bx0 + bx1) / 2, L + text_w(label, fb) / 2 + 10), R - text_w(label, fb) / 2 - 10)
            ly = T + 30 + k * 62                  # one row per band, so neighbours never overlap
            tw = text_w(label, fb)
            d.rounded_rectangle((lx - tw / 2 - 14, ly - 27, lx + tw / 2 + 14, ly + 27), 14, fill=col + (255,), outline=INK, width=4)
            d.text((lx, ly), label, font=fb, fill=INK, anchor='mm')
        d.line((L, T - 10, L, B, R, B), fill=INK, width=6)
        fa = font(BOLD, 40)
        for v in e.get('ticks', []):
            d.line((X(v), B, X(v), B + 14), fill=INK, width=5)
            d.text((X(v), B + 40), f'{v / 1000:g}K' if v >= 1000 else str(v), font=fa, fill=INK, anchor='mm')
        if e.get('xLabel'):
            d.text(((L + R) / 2, ph - 34), caps(e['xLabel']), font=fit(caps(e['xLabel']), BOLD, 40, R - L, 30), fill=(90, 90, 105), anchor='mm')
        if e.get('yLabel'):
            lab = caps(e['yLabel'])
            fy = fit(lab, BOLD, 40, B - T, 30)
            tmp = Image.new('RGBA', (int(text_w(lab, fy) + 20), int(fy.size * 1.4)), (0, 0, 0, 0))
            ImageDraw.Draw(tmp).text((tmp.width / 2, tmp.height / 2), lab, font=fy, fill=(90, 90, 105), anchor='mm')
            tmp = tmp.rotate(90, expand=True)
            panel.alpha_composite(tmp, (int(L / 2 - tmp.width / 2 - 6), int((T + B) / 2 - tmp.height / 2)))
        pts = e.get('points', [])
        grow = float(e.get('grow', 1.4))
        u = max(0.0, min(1.0, (dt - float(e.get('delay', 0.25))) / grow)) * max(1, len(pts) - 1)
        line = [(X(p[0]), Y(p[1])) for p in pts]
        shown = line[:int(u) + 1]
        if int(u) + 1 < len(line):
            fr = u - int(u)
            (ax, ay), (bx, by) = line[int(u)], line[int(u) + 1]
            shown.append((ax + (bx - ax) * fr, ay + (by - ay) * fr))
        if len(shown) > 1:
            d.line(shown, fill=ACCENT, width=12, joint='curve')
        fv = font(BLACK, 44)
        for k, (px, py) in enumerate(line):
            if k > u + 1e-6:
                break
            d.ellipse((px - 16, py - 16, px + 16, py + 16), fill=ACCENT, outline=INK, width=5)
            label = pts[k][2] if len(pts[k]) > 2 else ''
            if label:
                tw = text_w(label, fv)
                lx = min(max(px, L + tw / 2 + 20), R - tw / 2 - 10)
                d.rounded_rectangle((lx - tw / 2 - 16, py - 92, lx + tw / 2 + 16, py - 36), 16, fill=INK)
                d.text((lx, py - 64), label, font=fv, fill=WHITE, anchor='mm')
        hf = 0.085 * H
        if e.get('walker') and len(shown) > 1 and dt < float(e.get('grow', 1.4)) + float(e.get('delay', 0.25)) + 3:
            px, py = shown[-1]                   # the walker rides the head of the growing line
            FIG.walker(panel, px - 20, py - 8, hf, t / FIG.CYCLE, 'steady', True, sweat_t=t)
        for k, wk in enumerate(e.get('walkers', [])):
            st = float(wk.get('at', 0.6))
            if dt < st:
                continue
            go = ease((dt - st) / float(wk.get('time', 1.6)))
            xv = xa + (float(wk['to']) - xa) * go
            px, py = X(xv), self.curve_y(line, X(xv))
            FIG.walker(panel, px, py - 8 - 2 * k, hf, t / FIG.CYCLE + 0.3 * k, 'steady', go < 1, hair=FIG.GREY_HAIR if wk.get('hair') == 'grey' else None, sweat_t=t)
        self.put(out, panel, (x0 + x1) / 2, (y0 + y1) / 2, s, a)

    @staticmethod
    def curve_y(line, x):
        if x <= line[0][0]:
            return line[0][1]
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            if ax <= x <= bx:
                return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
        return line[-1][1]

    def draw_versus(self, out, e, t):
        dt = t - e['t']
        slide = 1 - ease(dt / 0.3)
        d = ImageDraw.Draw(out)
        top, bottom = VS_TOP * H, VS_BOTTOM * H
        ahead = e.get('ahead')
        win = ease((dt - float(e.get('reveal', 0.4))) / 1.2) if ahead else 0
        for side, (x0, x1) in (('left', (0.07, 0.45)), ('right', (0.49, 0.87))):
            off = (-1 if side == 'left' else 1) * slide * W * 0.6
            x0, x1 = x0 * W + off, x1 * W + off
            spec = e.get(side, {})
            lead = ahead == side
            edge = ACCENT if lead and win > 0 else INK
            d.rounded_rectangle((x0 + 14, top + 14, x1 + 14, bottom + 14), 30, fill=(0, 0, 0, 120))
            d.rounded_rectangle((x0, top, x1, bottom), 30, fill=WHITE, outline=edge, width=14 if lead and win > 0 else 8)
            cx = (x0 + x1) / 2
            fl = fit(caps(spec.get('label', '')), BLACK, 52, x1 - x0 - 50, 34)
            d.text((cx, top + 62), caps(spec.get('label', '')), font=fl, fill=INK, anchor='mm')
            self.put(out, PROPS.clock(0.135 * W, dt + (0.4 if side == 'right' else 0), accent=ACCENT if lead and win > 0 else None),
                     cx, (top + bottom) / 2 + 10)
            fr = font(BLACK, 72)
            if ahead:
                res = str(spec.get('result', '+0'))
                num = ''.join(c for c in res if c.isdigit() or c == '.')
                if lead and num:
                    val = float(num) * win
                    res = res.replace(num, f'{val:.0f}' if '.' not in num else f'{val:.1f}')
                d.text((cx, bottom - 64), res, font=fr, fill=ACCENT if lead else (140, 140, 150), anchor='mm')
            else:
                bounce = 1 + spring(t - e['t'] - 0.5 - (0.15 if side == 'right' else 0), 0.3, 0.3, 2.5)
                self.chip(out, '?', cx, bottom - 64, int(62 * bounce), ACCENT, WHITE)

    def draw_steps(self, out, t, i):
        """The step rail: every step in order, the current one big."""
        if not self.step_names or not any(self.step):
            return
        first = next(k for k, s in enumerate(self.step) if s)
        if i < first:
            return
        cur = self.step[i] or (len(self.step_names) + 1 if i > first else 1)
        prev = self.step[i - 1] if i > 0 and self.step[i - 1] else (cur if i == first else len(self.step_names) + 1)
        u = ease((t - self.seg[i]) / 0.35) if prev != cur else 1.0
        n = len(self.step_names)
        x0, x1, gap = 0.05 * W, 0.95 * W, 16
        avail = x1 - x0 - gap * (n - 1)

        def widths(c):
            if 1 <= c <= n:
                big = avail * (0.56 if n > 2 else 0.6)
                small = (avail - big) / (n - 1) if n > 1 else 0
                return [big if k + 1 == c else small for k in range(n)]
            return [avail / n] * n
        wa, wb = widths(prev), widths(cur)
        ws = [a + (b - a) * u for a, b in zip(wa, wb)]
        d = ImageDraw.Draw(out)
        cy = STEP_Y * H
        x = x0
        for k, wdt in enumerate(ws):
            num = k + 1
            now = num == cur
            hgt = 112 if now else 84
            pop = 1 + (spring(t - self.seg[i] - 0.1, 0.3, 0.12, 2.5) if now and prev != cur else 0)
            hh = hgt * pop
            box = (x, cy - hh / 2, x + wdt, cy + hh / 2)
            d.rounded_rectangle((box[0] + 8, box[1] + 8, box[2] + 8, box[3] + 8), 22, fill=(0, 0, 0, 110))
            if now:
                fill, ink = ACCENT_ON.get(self.kin[i].get('bg'), ACCENT), WHITE
            elif num < cur:
                fill, ink = INK, WHITE
            else:
                fill, ink = (214, 214, 222), (120, 120, 132)
            d.rounded_rectangle(box, 22, fill=fill, outline=INK, width=5)
            if now:
                label = f'{num}  {caps(self.step_names[k])}'
                f = fit(label, BLACK, 58, wdt - 40, 34)
                d.text(((box[0] + box[2]) / 2, cy), label, font=f, fill=ink, anchor='mm')
            elif num < cur:                      # a tick, drawn, so no font needs the glyph
                cx = (box[0] + box[2]) / 2
                d.line((cx - 20, cy + 2, cx - 6, cy + 16, cx + 22, cy - 16), fill=ink, width=9, joint='curve')
            else:
                d.text(((box[0] + box[2]) / 2, cy), str(num), font=font(BLACK, 46), fill=ink, anchor='mm')
            x += wdt + gap

    def draw_strip(self, out, e, t):
        if not (e['t'] <= t < e.get('t_end', e['t'] + 3) + 1.2):
            return
        d = ImageDraw.Draw(out)
        u = ease((t - e['t']) / max(0.1, e.get('t_end', e['t'] + 3) - e['t']))
        y = 0.52 * H
        length = 0.2 * W * (16 ** u)            # grows far past the edge of the screen
        x0 = 0.08 * W
        d.rectangle((x0 + 10, y - 50, x0 + length + 10, y + 70), fill=(0, 0, 0))
        d.rectangle((x0, y - 60, x0 + length, y + 60), fill=PAPER, outline=INK, width=6)
        creases = int(2 + 30 * u)
        for k in range(1, creases):
            xx = x0 + length * k / creases
            if xx < W:
                d.line((xx, y - 54, xx, y + 54), fill=(200, 194, 178), width=3)
        if e.get('text'):
            ft = fit(e['text'], BOLD, 62, W * 0.84, 44)
            d.text((W / 2, y + 140), e['text'], font=ft, fill=WHITE, anchor='mm', stroke_width=6, stroke_fill=INK)

    def caption(self, out, t):
        for a, b, text in self.captions:
            if a <= t < b:
                ink = TONES.get(self.tone[self.beat_at(a + 0.01)], WHITE)
                key = ('cap', text, ink)
                if key not in self._cache:
                    f = fit(text, BOLD, CAPTION_SIZE, W * 0.80, 44)
                    tw = text_w(text, f)
                    img = Image.new('RGBA', (int(tw + 64), int(f.size * 1.75)), (0, 0, 0, 0))
                    dd = ImageDraw.Draw(img)
                    dd.rounded_rectangle((0, 0, img.width - 1, img.height - 1), img.height // 2, fill=INK + (235,))
                    dd.text((img.width / 2, img.height / 2 + 2), text, font=f, fill=ink, anchor='mm')
                    self._cache[key] = (img, f.size)
                img, _ = self._cache[key]
                s = 1 + spring(t - a, 0.06, 0.08, 6)
                if abs(s - 1) > 1e-3:
                    img = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC)
                out.alpha_composite(img, (int(W / 2 - img.width / 2), int(H * CAPTION_Y - img.height / 2)))
                return

    def hook_sprite(self):
        key = ('hook',)
        if key not in self._cache:
            words = caps(self.hook['text']).split()
            best = None
            for size in range(HOOK_SIZE, HOOK_MIN - 1, -6):
                f = font(BLACK, size)
                for cut in range(1, len(words)):
                    lines = [' '.join(words[:cut]), ' '.join(words[cut:])]
                    wid = max(text_w(x, f) for x in lines)
                    if wid <= W * 0.78 and (best is None or best[0] < size):
                        best = (size, lines, wid)
                if best:
                    break
            size, lines, wid = best or (HOOK_MIN, [' '.join(words)], text_w(' '.join(words), font(BLACK, HOOK_MIN)))
            f = font(BLACK, size)
            lh = size * 1.08
            bw, bh = int(wid + 100), int(lh * len(lines) + 70)
            img = Image.new('RGBA', (bw + 24, bh + 24), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((24, 24, bw + 23, bh + 23), 30, fill=(0, 0, 0, 150))
            d.rounded_rectangle((0, 0, bw - 1, bh - 1), 30, fill=INK, outline=WHITE, width=8)
            for k, line in enumerate(lines):
                d.text((bw / 2, 35 + lh * k + lh / 2), line, font=f, fill=(255, 214, 60) if k == len(lines) - 1 else WHITE, anchor='mm')
            self._cache[key] = (img, size)
        return self._cache[key]

    def draw_hook(self, out, t):
        if not self.hook or t >= self.hook['until'] + 0.2:
            return
        img, _ = self.hook_sprite()
        s = 1.0 + spring(t, 0.3, 0.12, 2.2) if t > 0 else 1.12
        lift = t - self.hook['until']
        a = 1.0 if lift < 0 else max(0, 1 - lift / 0.2)
        spr = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC) if abs(s - 1) > 1e-3 else img
        if a < 1:
            spr = spr.copy()
            spr.putalpha(spr.getchannel('A').point(lambda v: int(v * a)))
        hy = 0.26 if self.shots and self.shots[0] else 0.40   # over a moving set, clear of the walker
        out.alpha_composite(spr, (int(W / 2 - spr.width / 2), int(hy * H - spr.height / 2 - (1 - a) * 120)))

    def draw_3d_labels(self, out, n, t, i):
        """3d look: the height read-out over the top of the stack, a label on each
        landmark the camera is framing, and the fold counter, all placed where
        Blender says they land on screen."""
        p = self.proj.get(str(n + 1))
        st = self.set3d(i)
        if not p or st not in ('climb', 'orbit'):
            return
        d = ImageDraw.Draw(out)
        f = self.fold3[n] if self.fold3 else self.fold[n]
        T = METRE * 2 ** f
        V = min(max(0.55, T * 1.75), 9e7)
        fm = font(BOLD, 42)
        for m in self.marks:
            q = (p.get('marks') or {}).get(m['text'])
            if not q or q[2] <= 0 or not (0.06 <= m['h'] / V <= 1.4) or st == 'orbit' and m['text'] != 'The Moon':
                continue
            x, y = q[0] * W, q[1] * H
            if not (-0.02 * W < x < 1.02 * W and 0.1 * H < y < 0.7 * H):
                continue
            pop = 0.0
            for pt in m.get('passes', []):
                pop = max(pop, spring(t - pt, 0.3, 0.25, 2.5) if t >= pt else 0)
            label = f"{m['text']}  {human(m['h'])}"
            lw = text_w(label, fm) * (1 + pop)
            cx = min(max(x, 0.05 * W + lw / 2 + 18), 0.82 * W - lw / 2 - 18)
            cy = y - 52
            d.line((x, y, cx, cy + 30), fill=WHITE, width=4)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=WHITE, outline=INK, width=3)
            passed = T >= m['h']
            h2 = 30 * (1 + pop)
            d.rounded_rectangle((cx - lw / 2 - 18, cy - h2, cx + lw / 2 + 18, cy + h2), 14,
                                fill=WHITE if passed else INK, outline=INK if passed else WHITE, width=4)
            d.text((cx, cy), label, font=font(BOLD, int(42 * (1 + pop))), fill=INK if passed else WHITE, anchor='mm')
        if st == 'climb':
            sx, sy = p['stack'][0] * W, p['stack'][1] * H
            fr = font(BLACK, 58)
            label = human(T)
            lw = text_w(label, fr)
            cx = min(max(sx, 0.06 * W + lw / 2 + 22), 0.8 * W - lw / 2 - 22)
            cy = min(max(sy - 60, 0.3 * H), 0.66 * H)
            d.rounded_rectangle((cx - lw / 2 - 22, cy - 38, cx + lw / 2 + 22, cy + 38), 18, fill=INK, outline=WHITE, width=4)
            d.text((cx, cy), label, font=fr, fill=WHITE, anchor='mm')
            k = int(f + 1e-6)
            last = max([tt for tt in self.ticks if tt <= t] or [-9])
            pop = spring(t - last, 0.25, 0.18, 3) if t - last < 1 else 0
            fl = font(BLACK, 62)
            fnum = font(BLACK, int(150 * (1 + pop)))
            d.text((0.07 * W, 0.055 * H), 'FOLDS', font=fl, fill=WHITE, anchor='lt', stroke_width=6, stroke_fill=INK)
            d.text((0.07 * W + text_w('FOLDS', fl) + 30, 0.055 * H + 66), str(k), font=fnum, fill=WHITE,
                   anchor='ls', stroke_width=8, stroke_fill=INK)

    def transition(self, out, i, t):
        """Wipes and tears into beat i, drawn over the new beat's picture."""
        if i == 0:
            return
        if self.plate:                           # 3d: the camera cuts; a tear flashes white
            if self.enter[i] in ('tear', 'whip') and t - self.seg[i] < 0.16:
                a = int(255 * (1 - (t - self.seg[i]) / 0.16) * (0.85 if self.enter[i] == 'tear' else 0.4))
                out.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, a)))
            return
        kind = self.enter[i]
        t0 = self.seg[i]
        if self.shots[i] or self.shots[i - 1]:   # moving sets cut on a white flash, the tear a little longer
            dur = 0.16 if kind == 'tear' else 0.1
            if t - t0 < dur:
                out.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(200 * (1 - (t - t0) / dur)))))
            return
        old = colour(self.kin[i - 1].get('bg'))
        dur = {'slide': 0.32, 'whip': 0.18, 'tear': 0.45}.get(kind)
        if not dur or t - t0 >= dur:
            return
        u = ease((t - t0) / dur)
        d = ImageDraw.Draw(out)
        if kind == 'tear':                       # the old colour rips down the middle and falls apart
            gap = u * W * 0.7
            pts = []
            for k in range(25):
                y = H * k / 24
                pts.append((W / 2 + (28 if k % 2 else -28), y))
            left = [(0, 0)] + [(x - gap / 2, y) for x, y in pts] + [(0, H)]
            right = [(W, 0)] + [(x + gap / 2, y) for x, y in pts] + [(W, H)]
            d.polygon(left, fill=old)
            d.polygon(right, fill=old)
        else:                                    # a diagonal wipe in the new colour: the old colour shrinks away
            edge = -0.3 * W + u * 1.6 * W
            d.polygon([(edge, 0), (W + 400, 0), (W + 400, H), (edge - 400, H)], fill=old)

    # ------------------------------------------------------------ frames
    def render(self, n, frames_dir):
        t = n / FPS
        i = self.beat_at(t)
        bg = colour(self.kin[i].get('bg'))
        if self.plate:
            out = Image.open(os.path.join(self.plate, f'plate-{n + 1:05d}.jpg')).convert('RGBA')
            if out.size != (W, H):
                out = out.resize((W, H), Image.LANCZOS)
            bg = INK
            self.draw_3d_labels(out, n, t, i)
        else:
            out = Image.new('RGBA', (W, H), bg + (255,))
            if self.shots[i]:
                self.draw_shot(out, i, t, bg)
            else:
                self.background(out, bg, t)
            if self.kin[i].get('stage') == 'gauge':
                self.draw_gauge(out, n, t, bg)
            self.draw_props(out, t, bg)
            self.draw_steps(out, t, i)
            self.draw_hud(out, t)
        for e in self.events:
            if e['do'] == 'strip' and e['beat'] == i:
                self.draw_strip(out, e, t)
        self.draw_cards(out, t)
        self.transition(out, i, t)
        self.draw_hook(out, t)
        self.caption(out, t)
        img = out.convert('RGB')
        # shake on each slam
        amp = 0.0
        for e in self.cards:
            if e['do'] in ('stamp', 'number') and 0 <= t - e['t'] < 0.3:
                amp = max(amp, (16 if e.get('big') else 9) * (1 - (t - e['t']) / 0.3))
        if t < 0.3:
            amp = max(amp, 10 * (1 - t / 0.3))
        if amp > 0.5:
            dx = int(amp * math.sin(t * 91))
            dy = int(amp * math.cos(t * 77))
            img = img.transform(img.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR, fillcolor=bg)
        if self.pull and t >= self.pull[0]:      # the closing pull back: the whole frame steps back
            u = ease((t - self.pull[0]) / (self.pull[1] - self.pull[0]))
            s = 1 - 0.14 * u
            small = img.resize((int(W * s), int(H * s)), Image.BICUBIC)
            frame = Image.new('RGB', (W, H), INK)
            frame.paste(small, ((W - small.width) // 2, int((H - small.height) * 0.42)))
            img = frame
        img.save(os.path.join(frames_dir, f'frame-{n + 1:05d}.png'), compress_level=1)

    # ------------------------------------------------------------ reports
    def layout_report(self, rules):
        safe = rules.get('safeZone', {})
        bottom = safe.get('bottom', SAFE_BOTTOM)
        right = safe.get('right', SAFE_RIGHT)
        rail = safe.get('rightRail', list(RAIL))
        issues = []
        smallest = [CAPTION_SIZE, 44]
        card_bottom = 0.0
        for e in self.cards:
            x0, y0, x1, y1 = self.card_box(e, e['t'])
            _, px = self.card_sprite(e, self.kin[e['beat']].get('stage') != 'gauge')
            smallest.append(px)
            card_bottom = max(card_bottom, y1 / H)
            if y1 / H > bottom:
                issues.append({'kind': 'bottom', 'text': f'"{e.get("text")}" at {e["t"]:.1f}s reaches into the bottom zone'})
            if x1 / W > right and y1 / H > rail[0] and y0 / H < rail[1]:
                issues.append({'kind': 'rail', 'text': f'"{e.get("text")}" at {e["t"]:.1f}s runs under the button rail'})
            if self.challenge and x0 < (HUD_X * W + 520) and y0 < self.hud_bottom():
                issues.append({'kind': 'hud', 'text': f'"{e.get("text")}" at {e["t"]:.1f}s covers the DAY counter: use slot "top" or "mid"'})
            if x0 < 0.03 * W or x1 > 0.97 * W:
                issues.append({'kind': 'wide', 'text': f'"{e.get("text")}" at {e["t"]:.1f}s is wider than the frame: shorten it'})
        for e in self.props:
            if e['do'] not in ('prop', 'versus', 'calendar', 'curve'):    # rings and beams are thin lines that may leave the frame
                continue
            x0, y0, x1, y1 = self.prop_box(e)
            card_bottom = max(card_bottom, y1 / H)
            name = e.get('prop') or e['do']
            if y1 / H > bottom:
                issues.append({'kind': 'bottom', 'text': f'the {name} at {e["t"]:.1f}s reaches into the bottom zone'})
            if name != 'earth' and x1 / W > right and y1 / H > rail[0] and y0 / H < rail[1]:   # the globe is a backdrop
                issues.append({'kind': 'rail', 'text': f'the {name} at {e["t"]:.1f}s runs under the button rail'})
        for a, b, text in self.captions:
            f = fit(text, BOLD, CAPTION_SIZE, W * 0.80, 44)
            smallest.append(f.size)
        hook_px = self.hook_sprite()[1] if self.hook else None
        o_issues = []
        if not self.hook:
            o_issues.append({'kind': 'opening', 'text': 'no hook card on frame 0: give comic.hook a 2-5 word hook'})
        elif hook_px < rules.get('opening', {}).get('hookTextMinPx', HOOK_MIN):
            o_issues.append({'kind': 'opening', 'text': f'the hook card text is {hook_px}px: use fewer words'})
        if self.enter[0] not in ('punch', 'cut'):
            o_issues.append({'kind': 'opening', 'text': f'the first beat enters with "{self.enter[0]}": a Short opens on its first picture'})
        cap0 = self.captions[0][0] if self.captions else None
        return {'issues': issues + o_issues,
                'opening': {'hook': (self.hook or {}).get('text'), 'hookTextPx': hook_px,
                            'hookUntil': (self.hook or {}).get('until'), 'enter': self.enter[0], 'captionStart': cap0},
                'smallestTextPx': float(min(smallest)), 'smallestPuppetPx': None,
                'captionY': CAPTION_Y, 'cardBottom': round(card_bottom, 3),
                'safeZone': {'bottom': bottom, 'right': right, 'rightRail': rail}}

    def timeline(self):
        sound = {'stamp': 'stamp', 'number': 'number', 'title': 'title', 'tag': 'tag', 'tear': 'tear'}
        events = []
        for e in self.events:
            if e['do'] in sound:
                events.append({'do': sound[e['do']], 't': e['t'], 'beat': e['beat'], 'text': e.get('text'),
                               **({'t_end': e['t_end']} if 't_end' in e else {}), **({'big': True} if e.get('big') else {})})
            elif e['do'] in ('gauge', 'strip'):
                events.append({'do': 'arrow', 'advance': True, 't': e['t'], 't_end': e.get('t_end', e['t'] + 1), 'beat': e['beat']})
            elif e['do'] in ('prop', 'ring'):
                events.append({'do': 'pin', 't': e['t'], 'beat': e['beat'], 'text': e.get('prop') or 'ring'})
            elif e['do'] == 'versus':
                events.append({'do': 'title', 't': e['t'], 'beat': e['beat'], 'text': 'versus'})
                if e.get('ahead'):
                    events.append({'do': 'stamp', 't': e['t'] + float(e.get('reveal', 0.4)) + 1.2, 'beat': e['beat'], 'text': 'ahead'})
            elif e['do'] == 'calendar':
                _, _, times = self.calendar_times(e)
                events.append({'do': 'tick', 't': e['t'], 'beat': e['beat'], 'times': times[::math.ceil(len(times) / 24)] if times else []})
                events.append({'do': 'stamp', 't': (times[-1] if times else e['t']) + 0.15, 'beat': e['beat'], 'text': f"day {e.get('day')}"})
            elif e['do'] == 'curve' and not e.get('settled'):
                events.append({'do': 'arrow', 'advance': True, 't': e['t'] + 0.25, 't_end': e['t'] + 0.25 + float(e.get('grow', 1.4)), 'beat': e['beat']})
            elif e['do'] == 'beam':
                events.append({'do': 'arrow', 'advance': True, 't': e['t'], 't_end': e['t'] + float(e.get('period', 1.2)), 'beat': e['beat']})
        for m in self.marks:
            for p in m.get('passes', []):
                events.append({'do': 'pin', 't': p, 'beat': self.beat_at(p), 'text': m['text']})
        events.sort(key=lambda e: e['t'])
        return {'beats': self.B, 'segments': self.seg, 'vo': self.vo, 'end': self.end, 'frames': self.frames,
                'pull': self.pull, 'captions': self.captions,
                'opening': {'enter': self.enter[0], 'hook': (self.hook or {}).get('text'), 'until': (self.hook or {}).get('until')},
                'transitions': [{'t': self.seg[i], 'enter': {'tear': 'cut'}.get(k, k)} for i, k in enumerate(self.enter)],
                'dark': [], 'sides': self.brief['comic'].get('sides', {}), 'music': self.brief['comic'].get('music', 'march'),
                'puppets': [], 'format': 'short', 'look': self.look, 'events': events}


FILM = None
FRAMES_DIR = None


def _render(i):
    return FILM.render(i, FRAMES_DIR)


def main(argv):
    global FILM, FRAMES_DIR
    args = [a for a in argv if not a.startswith('--')]

    def flag(name):
        return argv[argv.index(name) + 1] if name in argv else None
    for name in ('--only', '--every', '--plate'):
        if name in argv:
            args.remove(flag(name))
    if len(args) < 3:
        print(__doc__)
        return 1
    brief_path, chunks_path, out_dir = args[:3]
    brief = json.load(open(brief_path))
    chunks = json.load(open(chunks_path))
    FRAMES_DIR = os.path.join(out_dir, 'frames')
    os.makedirs(FRAMES_DIR, exist_ok=True)
    FILM = Film(brief, chunks)
    if '--plan' in argv:
        json.dump(FILM.plan3d(), open(os.path.join(out_dir, 'plan3d.json'), 'w'))
        print(json.dumps({'plan': os.path.join(out_dir, 'plan3d.json'), 'frames': FILM.frames}))
        return 0
    if flag('--plate'):
        FILM.plate = flag('--plate')
        FILM.proj = {}
        FILM.fold3 = [fr['f'] for fr in FILM.plan3d()['frames']]
        for name in sorted(os.listdir(FILM.plate)):
            if name.startswith('proj') and name.endswith('.json'):
                FILM.proj.update(json.load(open(os.path.join(FILM.plate, name))))
    timeline = FILM.timeline()
    rules = json.load(open(RULES_PATH)) if os.path.exists(RULES_PATH) else {}
    timeline['layout'] = FILM.layout_report(rules)
    for issue in timeline['layout']['issues']:
        print(f"[kinetic] layout: {issue['text']}", file=sys.stderr)
    json.dump(timeline, open(os.path.join(out_dir, 'timeline.json'), 'w'), indent=1)
    if '--layout' in argv:
        print(json.dumps({'layout': timeline['layout']}))
        return 0
    frames = list(range(FILM.frames))
    if flag('--only'):
        frames = [int(x) for x in flag('--only').split(',')]
    elif flag('--every'):
        frames = frames[::int(flag('--every'))]
    else:
        for f in os.listdir(FRAMES_DIR):
            if f.startswith('frame-') and int(f[6:11]) > FILM.frames:
                os.remove(os.path.join(FRAMES_DIR, f))
    workers = int(os.environ.get('COMIC_WORKERS', os.cpu_count() or 2))
    with Pool(workers) as pool:
        for n, _ in enumerate(pool.imap_unordered(_render, frames, chunksize=4)):
            if n % 150 == 0:
                print(f'[kinetic] frame {n}/{len(frames)}', file=sys.stderr, flush=True)
    print(json.dumps({'frames': FILM.frames, 'seconds': round(FILM.end, 3)}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
