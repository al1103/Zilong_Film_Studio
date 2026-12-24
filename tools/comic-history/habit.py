#!/usr/bin/env python3
"""habit.py — the 20-second "100 days" Short with words instead of a voice
(docs/habit.md). One shot every ~0.85 s, cut on the music; each shot carries
1-3 big words coloured by meaning (white, red for the pain, cyan for how it
works, gold for the reward), a HUD with the day and a session clock, and a set
behind it: the walker on the street, an x-ray, a close look inside the body
(blood vessel, leg muscle, brain), a crossed-off calendar, a bar chart, or day 1
against day 100. The track is our own (habit.sound sets the tempo) and lives in
the music stem; the last shot is a new picture, not shot 1 again.

Learned from the format of a 100-day Short (references/ironpep-cold-shower/):
only the format. The character is the owner's (WALKER_SHEETS=<dir with
walker.png and walker_xray.png>), or the code-drawn walker when it isn't set.

Usage: python3 tools/comic-history/habit.py BRIEF.json WORK_DIR
       python3 tools/comic-history/habit.py --preview BRIEF.json OUT_DIR   (one frame per shot)
       python3 tools/comic-history/habit.py --frames BRIEF.json            (their plate numbers)
Writes WORK_DIR/frames/frame-%05d.png, WORK_DIR/music.wav (music + effects, not normalised),
WORK_DIR/sfx.wav (ambience, foley and hard SFX only: the delivered sound, owner 18/12),
WORK_DIR/music-stem.wav (the music alone, never delivered),
WORK_DIR/timeline.json (captions, layout report, the shots' times) and
WORK_DIR/kit-brief.json (a brief kit.py can read). make-habit.sh runs the rest.

Brief: {"name", "genre": "habit", "style": "habit",
        "habit": {"daily": "11-minute brisk walk", "days": 100, "session": 660,
                  "bpm": 140, "shots": [
           {"text": "11 MIN BRISK WALK.", "tone": "neutral", "day": 1,
            "scene": "street", "sky": "day", "mood": "steady", "beats": 2},
           ...]},
        "publish": {...}}
A shot: "text" (1-4 words; "/" breaks the line), "tone" neutral|pain|mechanism|
reward, "day" (carried over when left out), "scene" (street, feet, xray, split,
vessel, muscle, brain, calendar, bars, body3d, plus the set's own keys; body3d
is a Blender close-up from body3d.py, read from PLATES=<dir>), "beats" (music
beats it lasts, 2 by default), "label" (a small tag on an inside view),
"flash" (a white flash on the cut), "hud": {"total": [0, 1100], "unit": "MIN"}
(the clock becomes a running total), "see" (one line: what the frame shows,
checked by tools/review-look.mjs before the full render), "change" (the body
changes a day-100 shot shows: posture, stride, breathing, heart, vessel,
muscle-endurance).
"""
import hashlib
import json
import math
import os
import random
import sys
import wave
from multiprocessing import Pool, Process

# One BLAS thread per worker, set before numpy loads: the pool already fills every core, and numpy's own
# threads only fight over them (grade()'s matmul: 0.47 s a frame that way on 2 cores, 0.02 s with one; 23/12).
for _k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_k, '1')

import numpy as np  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import backdrop as BACK  # noqa: E402  (the detailed sets, habit.detail, owner 23/12)
import figure as FIG  # noqa: E402
import habitstyle as HS  # noqa: E402  (habit.sound / habit.format / habit.layout, owner 18/12)

if os.environ.get('WALKER_SHEETS'):
    import sheetwalker as SHEET  # noqa: E402
    SHEET.from_dir(os.environ['WALKER_SHEETS']).use()
if os.environ.get('WALKER3D'):        # the 3D walker (walker3d.py sprites); x-rays stay on the sheet
    import walker3dsprite as W3D  # noqa: E402
    W3D.Walker3D(os.environ['WALKER3D']).use()

W, H, FPS = FIG.W, FIG.H, 30
# PNG compression of the intermediate frames (0-9): ffmpeg re-encodes them to h264, so the PNG is
# lossless either way. zlib level 3 is ~40% faster to write than the default 6 and only ~5% bigger.
PNG_LEVEL = int(os.environ.get('PNG_LEVEL', '3'))
BLACK, BOLD = 'Inter-Black.otf', 'Inter-ExtraBold.otf'
INK = (14, 14, 22)
WHITE = (255, 255, 255)
TONES = {'neutral': WHITE, 'pain': (255, 84, 84), 'mechanism': (90, 220, 255), 'reward': (255, 205, 60)}
GOLD = (255, 196, 40)
CYAN = (90, 220, 255)
SQUEEZE = 0.84                     # a heavy sans pressed narrow, for the condensed caps look
SAFE_BOTTOM = 0.8                  # nothing written below 80% of the height (the button zone)
TAG_Y = 0.405                      # an inside view's small label, just under the big words
font, text_w, ease, mix = FIG.font, FIG.text_w, FIG.ease, FIG.mix


def lerp(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------ plan
UPGRADES = ('steps', 'countdown', 'spark', 'sky',   # the end split is a brief rule, checked in QA
            'breath', 'drop', 'ghost')                 # picked by the main agent on 18/12 (suggest-upgrades.mjs)


class Plan:
    def __init__(self, brief):
        h = brief['habit']
        self.days = int(h.get('days', 100))
        self.session = float(h.get('session', 60))
        # Sound profile, format and layout (shotcraft/habit-formats.json; repo owner 18/12: "mỗi 1 video
        # âm thanh khác nhau và format làm khác nhau của 100day"). The tempo is the profile's unless
        # the brief pins "habit.bpm".
        self.sound = HS.sound(brief)
        self.format = HS.format_name(brief)
        self.layout = HS.layout(brief)
        self.bpm = HS.bpm(brief)
        self.beat = 60.0 / self.bpm
        # The five upgrades the repo owner picked on 18/12 (docs/habit.md), on by default for
        # 100-day videos; "habit": {"upgrades": {"steps": false, ...}} turns one off.
        on = self.days >= 100
        self.up = {k: on for k in UPGRADES}
        self.up.update(h.get('upgrades', {}))
        self.accent = set_accent(brief)   # the habit's own colour (shotcraft/body-subjects.json, 18/12)
        # this video's part of town and day tracker (owner 23/12: no looping pictures)
        self.place, self.tracker, seed = BACK.pick_look(brief)
        BACK.set_look(self.place, seed)
        self.shots = []
        t, day, calendars = 0.0, 1, 0
        for k, s in enumerate(h['shots']):
            s = dict(s)
            day = int(s.get('day', day))
            s['day'] = day
            s['t'] = t
            s['dur'] = float(s.get('beats', 2)) * self.beat
            s['t_end'] = t + s['dur']
            s['index'] = k
            if s.get('scene') == 'calendar':     # which tracker, and every second one close on today
                s['tracker'], s['close'] = self.tracker, calendars % 2 == 1
                calendars += 1
            t = s['t_end']
            self.shots.append(s)
        self.end = t
        # the clock: within each run of shots on the same day, the session runs 0 -> full
        runs, seg = {}, 0                  # contiguous runs: an opening on day 100 is its own run
        for k, s in enumerate(self.shots):
            if k and s['day'] != self.shots[k - 1]['day']:
                seg += 1
            runs.setdefault(seg, []).append(s)
        for day, group in runs.items():
            a, b = group[0]['t'], group[-1]['t_end']
            for s in group:
                s['clock_span'] = (a, b)
        for k, s in enumerate(self.shots):
            s['prev_day'] = self.shots[k - 1]['day'] if k else s['day']

    def shot_at(self, t):
        for s in self.shots:
            if t < s['t_end']:
                return s
        return self.shots[-1]


# ------------------------------------------------------------------ words
def stroke_text(text, size, fill, stroke):
    f = font(BLACK, size)
    sw = max(4, int(size * 0.085))
    tw = int(text_w(text, f)) + 2 * sw + 8
    th = int(size * 1.25) + 2 * sw
    img = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((tw / 2, th / 2), text, font=f, fill=fill, anchor='mm', stroke_width=sw, stroke_fill=stroke)
    img = img.resize((max(1, int(tw * SQUEEZE)), th), Image.LANCZOS)
    return img


def word_lines(text):
    if '/' in text:
        return [p.strip() for p in text.split('/') if p.strip()]
    words = text.split()
    if len(text) <= 13 or len(words) < 2:
        return [text]
    best = None
    for k in range(1, len(words)):
        a, b = ' '.join(words[:k]), ' '.join(words[k:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1]


def fit_size(lines, width, start=210, least=110):
    size = start
    while size > least:
        if max(text_w(line, font(BLACK, size)) * SQUEEZE + size * 0.17 for line in lines) <= width:
            break
        size -= 6
    return size


def draw_words(out, s, lt, first, report, style='center', top=0.165):
    """The big words. style (habit.layout.words, the format's layout): "center" (white or the tone's
    colour, centred), "left" (flush left, ragged right) or "band" (dark words on a band in the tone's
    colour, one band a line)."""
    lines = word_lines(s['text'].upper())
    size = fit_size(lines, (0.84 if style != 'center' else 0.90) * W)
    col = TONES.get(s.get('tone', 'neutral'), WHITE)
    pop = 1.0 if first and lt < 1e-6 else 1.0 + 0.22 * (1 - ease(lt / 0.12))
    y = top * H
    lh = size * (1.12 if style == 'band' else 1.02)
    for k, line in enumerate(lines):
        img = stroke_text(line, size, INK, col) if style == 'band' else stroke_text(line, size, col, INK)
        if pop != 1.0:
            img = img.resize((int(img.width * pop), int(img.height * pop)), Image.BICUBIC)
        cy = y + lh * (k + 0.5)
        x = 0.07 * W if style != 'center' else W / 2 - img.width / 2
        if style == 'band':                               # the band runs in from the left edge
            grow = ease(min(1.0, lt / 0.12)) if not (first and lt < 1e-6) else 1.0
            d = ImageDraw.Draw(out)
            x1 = (x + img.width + 0.03 * W) * grow
            d.rectangle((0, cy - img.height * 0.52, x1, cy + img.height * 0.52), fill=col + (240,))
        else:
            sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
            sh.putalpha(img.getchannel('A').point(lambda v: int(v * 0.55)))
            out.alpha_composite(sh, (int(x + 10), int(cy - img.height / 2 + 12)))
        out.alpha_composite(img, (int(x), int(cy - img.height / 2)))
    report['textPx'] = min(report.get('textPx', 999), size)
    report['wordsBottom'] = max(report.get('wordsBottom', 0), (y + lh * len(lines)) / H)


def tag(out, text, cy, col=CYAN, size=38):
    f = font(BOLD, size)
    tw = text_w(text, f)
    d = ImageDraw.Draw(out)
    x0, x1 = W / 2 - tw / 2 - 26, W / 2 + tw / 2 + 26
    d.rounded_rectangle((x0, cy - 34, x1, cy + 34), 16, fill=(8, 10, 20, 235), outline=col, width=4)
    d.text((W / 2, cy), text, font=f, fill=(235, 245, 255), anchor='mm')
    return cy + 34


def state_pill(out, text, cy, col):
    """A small BEFORE / AFTER badge above a 3D close-up's label so the change reads at a glance."""
    f = font(BOLD, 30)
    tw = text_w(text, f)
    d = ImageDraw.Draw(out)
    x0, x1 = W / 2 - tw / 2 - 20, W / 2 + tw / 2 + 20
    d.rounded_rectangle((x0, cy - 22, x1, cy + 22), 11, fill=(8, 10, 20, 235), outline=col, width=3)
    d.text((W / 2, cy), text, font=f, fill=col, anchor='mm')


def organ_look(layer, state):
    """Before/after contrast for a 3D close-up: dim, cool and greyed on the low state, vivid and
    warmly glowing on the high state (same geometry and size; only light and colour change)."""
    st = float(state or 0.0)
    if st <= 0.45:
        k = max(0.0, min(1.0, (0.45 - st) / 0.45))
        img = ImageEnhance.Color(layer).enhance(1.0 - 0.70 * k)
        img = ImageEnhance.Brightness(img).enhance(1.0 - 0.22 * k)
        img = ImageEnhance.Contrast(img).enhance(1.0 + 0.10 * k)
        img.alpha_composite(Image.new('RGBA', img.size, (26, 52, 108, int(78 * k))))
        return img
    if st >= 0.80:
        k = max(0.75, min(1.0, (st - 0.80) / 0.20) if st > 0.80 else 1.0)
        img = ImageEnhance.Color(layer).enhance(1.0 + 0.32 * k)
        img = ImageEnhance.Brightness(img).enhance(1.0 - 0.26 * k)
        img = ImageEnhance.Contrast(img).enhance(1.0 + 0.28 * k)
        glow = img.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.10))
        img = ImageChops.screen(img.convert('RGB'), glow.convert('RGB')).convert('RGBA')
        img.alpha_composite(Image.new('RGBA', img.size, ACCENT + (10,)))
        return img
    return layer


def how_line(out, text, top, u, col):
    """The mechanism caption under an inside view's label: an arrow and the line, typed on in the
    first third of the shot so the eye reads it after the big words."""
    f = font(BOLD, 40)
    n = max(1, int(round(len(text) * min(1.0, u / 0.3))))
    shown = text[:n]
    tw = text_w(text, f)
    d = ImageDraw.Draw(out)
    x0 = W / 2 - tw / 2 - 30
    d.rounded_rectangle((x0 - 26, top, W / 2 + tw / 2 + 30, top + 66), 14, fill=(0, 0, 0, 200))
    d.polygon([(x0 - 10, top + 22), (x0 + 6, top + 33), (x0 - 10, top + 44)], fill=col)
    d.text((x0 + 16, top + 33), shown, font=f, fill=col, anchor='lm')
    return top + 66


def clock_text(sec):
    sec = int(round(sec))
    return f'{sec // 60}:{sec % 60:02d}'


def hud_values(plan, s, t):
    """The clock box: the big text, its small line and colour (a running total, the countdown,
    hours slept or the session clock)."""
    lt = t - s['t']
    hud = s.get('hud') or {}
    if 'total' in hud:
        a, b = hud['total']
        val = lerp(a, b, ease(min(1.0, lt / max(0.2, s['dur'] * 0.8))))
        return f'{int(round(val)):,}', 'TOTAL ' + str(hud.get('unit', 'MIN')), GOLD
    a, b = s['clock_span']
    u = min(1.0, max(0.0, (t - a) / max(0.1, b - a)))
    if plan.up['countdown']:                       # 11:00 down to 0:00, gold once the session is done
        left = (1 - u) * plan.session
        return clock_text(left), 'LEFT', GOLD if left < 0.5 else WHITE
    if plan.session >= 3600:                       # a night's sleep (18/12, same-bedtime-100-days): hours slept
        slept = int(u * plan.session) // 60
        return f'{slept // 60}:{slept % 60:02d}', 'HOURS', GOLD if u > 0.99 else WHITE
    return clock_text(u * plan.session), f'/ {clock_text(plan.session)}', WHITE


def draw_hud_strip(out, plan, s, t, report):
    """One slim bar across the top: DAY x/N on the left, the clock on the right, the days filling it."""
    d = ImageDraw.Draw(out)
    lt = t - s['t']
    x0, x1, y0, hh = 0.04 * W, 0.96 * W, 0.03 * H, 112
    prev, cur = s['prev_day'] / plan.days, s['day'] / plan.days
    u = lerp(prev, cur, ease(lt / 0.4))
    d.rounded_rectangle((x0, y0, x1, y0 + hh + 18), 22, fill=(10, 10, 18, 230), outline=WHITE, width=4)
    if u > 0.01:                                       # the days fill a thin bar along the strip's foot
        d.rounded_rectangle((x0 + 14, y0 + hh - 2, x0 + 14 + (x1 - x0 - 28) * u, y0 + hh + 8), 5,
                            fill=GOLD if s['day'] >= plan.days else ACCENT)
    hh -= 6
    pop = 1.0 + (0.25 * (1 - ease(lt / 0.18)) if s['day'] != s['prev_day'] else 0)
    done = s['day'] >= plan.days
    fl, fn = font(BOLD, 40), font(BLACK, int(84 * pop))
    d.text((x0 + 28, y0 + hh / 2), 'DAY', font=fl, fill=(200, 200, 215), anchor='lm')
    xx = x0 + 28 + text_w('DAY', fl) + 14
    d.text((xx, y0 + hh / 2), f"{s['day']}", font=fn, fill=GOLD if done else WHITE, anchor='lm')
    d.text((xx + text_w(str(s['day']), fn) + 8, y0 + hh / 2 + 10), f'/{plan.days}', font=font(BOLD, 34),
           fill=(190, 190, 205), anchor='lm')
    big, small, col = hud_values(plan, s, t)
    fb, fsm = font(BLACK, 64), font(BOLD, 30)
    d.text((x1 - 28, y0 + hh / 2), small, font=fsm, fill=(190, 190, 205), anchor='rm')
    d.text((x1 - 28 - text_w(small, fsm) - 16, y0 + hh / 2), big, font=fb, fill=col, anchor='rm')
    report['hudBottom'] = max(report.get('hudBottom', 0), (y0 + hh + 24) / H)


def draw_hud_corner(out, plan, s, t, report):
    """A round badge top left: the day inside a ring that fills to day N, the clock under it."""
    d = ImageDraw.Draw(out)
    lt = t - s['t']
    cx, cy, r = 0.15 * W, 0.035 * H + 116, 112
    prev, cur = s['prev_day'] / plan.days, s['day'] / plan.days
    u = lerp(prev, cur, ease(lt / 0.4))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(10, 10, 18, 230), outline=(80, 80, 95), width=14)
    if u > 0.005:
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * u, fill=GOLD if s['day'] >= plan.days else ACCENT, width=14)
    pop = 1.0 + (0.25 * (1 - ease(lt / 0.18)) if s['day'] != s['prev_day'] else 0)
    d.text((cx, cy - 40), 'DAY', font=font(BOLD, 34), fill=(200, 200, 215), anchor='mm')
    d.text((cx, cy + 18), str(s['day']), font=font(BLACK, int(88 * pop)), fill=GOLD if s['day'] >= plan.days else WHITE, anchor='mm')
    big, small, col = hud_values(plan, s, t)
    f = font(BLACK, 64)
    w = text_w(big, f) + text_w(small, font(BOLD, 30)) + 76
    x1 = 0.95 * W
    y0 = 0.035 * H
    d.rounded_rectangle((x1 - w, y0, x1, y0 + 100), 24, fill=(10, 10, 18, 225), outline=col, width=4)
    d.text((x1 - w + 26, y0 + 50), big, font=f, fill=col, anchor='lm')
    d.text((x1 - 26, y0 + 58), small, font=font(BOLD, 30), fill=(190, 190, 205), anchor='rm')
    report['hudBottom'] = max(report.get('hudBottom', 0), (cy + r) / H)


def draw_hud(out, plan, s, t, report):
    style = getattr(plan, 'layout', {}).get('hud', 'boxes')
    if style == 'strip':
        return draw_hud_strip(out, plan, s, t, report)
    if style == 'corner':
        return draw_hud_corner(out, plan, s, t, report)
    d = ImageDraw.Draw(out)
    lt = t - s['t']
    x0, y0 = 0.05 * W, 0.035 * H
    # day box
    pop = 1.0 + (0.25 * (1 - ease(lt / 0.18)) if s['day'] != s['prev_day'] else 0)
    fl, fn, fs = font(BOLD, 38), font(BLACK, int(92 * pop)), font(BOLD, 44)
    day = str(s['day'])
    wn = text_w(day, fn)
    box_w = 46 + text_w('DAY', fl) + 18 + wn + 10 + text_w(f'/{plan.days}', fs) + 40
    d.rounded_rectangle((x0 + 8, y0 + 8, x0 + box_w + 8, y0 + 128), 26, fill=(0, 0, 0, 120))
    d.rounded_rectangle((x0, y0, x0 + box_w, y0 + 120), 26, fill=(10, 10, 18, 230), outline=WHITE, width=5)
    x = x0 + 30
    d.text((x, y0 + 60), 'DAY', font=fl, fill=(190, 190, 205), anchor='lm')
    x += text_w('DAY', fl) + 18
    done = s['day'] >= plan.days
    d.text((x, y0 + 60), day, font=fn, fill=GOLD if done else WHITE, anchor='lm')
    x += wn + 10
    d.text((x, y0 + 72), f'/{plan.days}', font=fs, fill=(170, 170, 185), anchor='lm')
    # clock (or running total) on the right
    big, small, col = hud_values(plan, s, t)
    fb, fsm = font(BLACK, 84), font(BOLD, 36)
    bw = max(text_w(big, fb), text_w(small, fsm)) + 64
    x1 = 0.95 * W
    d.rounded_rectangle((x1 - bw + 8, y0 + 8, x1 + 8, y0 + 158), 26, fill=(0, 0, 0, 120))
    d.rounded_rectangle((x1 - bw, y0, x1, y0 + 150), 26, fill=(10, 10, 18, 230), outline=col, width=5)
    d.text((x1 - bw / 2, y0 + 58), big, font=fb, fill=col, anchor='mm')
    d.text((x1 - bw / 2, y0 + 120), small, font=fsm, fill=(170, 170, 185), anchor='mm')
    # days bar under the day box
    by = y0 + 140
    bx0, bx1 = x0, x0 + box_w
    prev = s['prev_day'] / plan.days
    cur = s['day'] / plan.days
    u = lerp(prev, cur, ease(lt / 0.4))
    d.rounded_rectangle((bx0, by, bx1, by + 16), 8, fill=(10, 10, 18, 220), outline=WHITE, width=3)
    if u > 0.01:
        d.rounded_rectangle((bx0 + 3, by + 3, bx0 + 3 + (bx1 - bx0 - 6) * u, by + 13), 6, fill=GOLD)
    report['hudBottom'] = max(report.get('hudBottom', 0), (y0 + 158) / H)


# ------------------------------------------------------------------ inside views
class Inside:
    def __init__(self, detail=False):
        self.cache = {}
        self.detail = detail

    def bg(self, top, bot):
        key = ('bg', top, bot)
        if key not in self.cache:
            img = Image.new('RGB', (1, H))
            for yy in range(H):
                img.putpixel((0, yy), mix(top, bot, yy / H))
            self.cache[key] = img.resize((W, H)).convert('RGBA')
        return self.cache[key]

    def glow(self, r, col, a=150):
        key = ('glow', r, col, a)
        if key not in self.cache:
            img = Image.new('RGBA', (r * 2, r * 2), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            for k in range(r, 0, -3):
                d.ellipse((r - k, r - k, r + k, r + k), fill=col + (int(a * (1 - k / r) ** 2),))
            self.cache[key] = img
        return self.cache[key]

    # a blood vessel seen lengthwise: the lumen widens, red cells speed up
    def vessel(self, out, t, lt, p):
        out.alpha_composite(self.bg((44, 6, 18), (18, 2, 8)))
        d = ImageDraw.Draw(out)
        cy = 0.63 * H
        u = ease(lt / 0.55) if p.get('open') else (1.0 if p.get('wide') else 0.0)
        r = lerp(120, 230, u)
        warm = float(p.get('warm', 0))
        wall = 95
        wall_col = mix((210, 96, 112), (255, 170, 90), warm)
        d.rectangle((0, cy - r - wall, W, cy + r + wall), fill=mix((120, 30, 50), (150, 70, 40), warm))
        d.rectangle((0, cy - r - wall + 10, W, cy - r), fill=wall_col)
        d.rectangle((0, cy + r, W, cy + r + wall - 10), fill=wall_col)
        for k in range(0, W, 46):                          # muscle rings in the wall
            x = (k - t * 40) % (W + 46) - 23
            d.line((x, cy - r - wall + 14, x + 16, cy - r - 4), fill=mix(wall_col, (90, 20, 30), 0.4), width=5)
            d.line((x, cy + r + 4, x + 16, cy + r + wall - 14), fill=mix(wall_col, (90, 20, 30), 0.4), width=5)
        d.rectangle((0, cy - r, W, cy + r), fill=mix((70, 8, 22), (110, 40, 20), warm))
        if warm > 0:
            g = self.glow(int(r * 2.2), (255, 170, 60), int(90 * warm))
            for gx in (0.25, 0.75):
                out.alpha_composite(g, (int(gx * W - g.width / 2), int(cy - g.height / 2)))
        rnd = random.Random(5)
        speed = lerp(260, 900, u) * (1 + 0.6 * warm)
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        for k in range(58):
            x0 = rnd.uniform(0, W + 200)
            yy = cy + rnd.uniform(-0.82, 0.82) * r
            x = (x0 + t * speed * rnd.uniform(0.8, 1.2)) % (W + 200) - 100
            rx, ry = 44, 26 + 8 * rnd.random()
            dl.ellipse((x - rx, yy - ry, x + rx, yy + ry), fill=(225, 40, 50), outline=(120, 10, 20), width=3)
            dl.ellipse((x - rx * 0.45, yy - ry * 0.4, x + rx * 0.45, yy + ry * 0.4), fill=(190, 25, 38))
        out.alpha_composite(layer)
        if p.get('open'):                                   # arrows pushing the walls apart
            a = int(255 * min(1, lt / 0.2) * (1 - ease(max(0, lt - 0.5) / 0.3)))
            for side in (-1, 1):
                for x in (0.3 * W, 0.7 * W):
                    yy = cy + side * (r + wall + 40)
                    d.polygon([(x - 30, yy - side * 30), (x + 30, yy - side * 30), (x, yy + side * 20)], fill=(255, 255, 255, max(0, a)))
        return tag(out, p.get('label', 'BLOOD VESSEL'), TAG_Y * H, GOLD if warm else CYAN)

    # a leg muscle: bundles of fibres that pulse with each step and glow stronger
    def muscle(self, out, t, lt, p):
        out.alpha_composite(self.bg((30, 8, 14), (12, 4, 8)))
        strength = float(p.get('strength', 0.3))
        grow = ease(lt / 0.6) * float(p.get('grow', 0))
        s = strength + grow
        cx, cy = 0.5 * W, 0.62 * H
        length = 0.90 * W
        thick = lerp(200, 300, min(1, s))
        pump = 0.5 + 0.5 * math.sin(t * 2 * math.pi / FIG.CYCLE * 2)
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        n = 9
        base = mix((170, 40, 50), (240, 110, 80), min(1, s))
        for k in range(n):
            v = (k + 0.5) / n * 2 - 1
            half = thick * (1 + 0.06 * pump * s) * math.sqrt(max(0.0, 1 - v * v * 0.55))
            yy = cy + v * thick * 0.95
            fh = thick * 0.23
            pts = []
            for j in range(41):
                x = -0.5 + j / 40
                bulge = math.cos(x * math.pi) ** 1.5 if abs(x) < 0.5 else 0
                pts.append((cx + x * length, yy - fh * bulge * (half / thick)))
            for j in range(40, -1, -1):
                x = -0.5 + j / 40
                bulge = math.cos(x * math.pi) ** 1.5 if abs(x) < 0.5 else 0
                pts.append((cx + x * length, yy + fh * bulge * (half / thick)))
            col = mix(base, (255, 255, 255), 0.08 * ((k % 3) - 1) + 0.04)
            dl.polygon(pts, fill=col, outline=(80, 14, 24))
            for j in range(6):                              # fibre streaks
                x = cx + (-0.36 + j * 0.14) * length
                dl.line((x - 40, yy - fh * 0.3, x + 40, yy - fh * 0.3), fill=mix(col, (255, 230, 220), 0.35), width=3)
        # tendons at both ends
        for side in (-1, 1):
            x = cx + side * length * 0.5
            dl.rounded_rectangle((min(x, x + side * 90), cy - 30, max(x, x + side * 90), cy + 30), 20, fill=(236, 226, 210), outline=(120, 110, 100), width=3)
        out.alpha_composite(layer)
        if s > 0.6:
            g = self.glow(360, (255, 190, 70), int(110 * min(1, s - 0.5)))
            out.alpha_composite(g, (int(cx - 360), int(cy - 360)))
        # a power meter: ten bars filling to the muscle's strength
        d = ImageDraw.Draw(out)
        bars = int(round(10 * min(1, s)))
        for k in range(10):
            x = 0.18 * W + k * 0.066 * W
            col = (GOLD if s > 0.8 else (255, 120, 90)) if k < bars else (60, 40, 46)
            d.rounded_rectangle((x, 0.455 * H, x + 0.05 * W, 0.47 * H), 8, fill=col)
        return tag(out, p.get('label', 'LEG MUSCLE'), TAG_Y * H, GOLD if s > 0.8 else CYAN)

    # the brain: a network whose links light up, cyan to gold
    def brain(self, out, t, lt, p):
        out.alpha_composite(self.bg((8, 14, 40), (4, 6, 16)))
        cx, cy, rw, rh = 0.5 * W, 0.62 * H, 0.46 * W, 0.165 * H
        lift = float(p.get('lift', 0))
        u = ease(lt / 0.7)
        shape = Image.new('L', (W, H), 0)
        ds = ImageDraw.Draw(shape)
        for ox, oy, sx, sy in ((-0.45, -0.1, 0.62, 0.92), (0.2, -0.25, 0.7, 0.85), (0.5, 0.15, 0.5, 0.7), (-0.2, 0.35, 0.75, 0.6)):
            ds.ellipse((cx + ox * rw - sx * rw, cy + oy * rh - sy * rh, cx + ox * rw + sx * rw, cy + oy * rh + sy * rh), fill=255)
        ds.ellipse((cx + 0.35 * rw - 0.32 * rw, cy + 0.55 * rh, cx + 0.35 * rw + 0.32 * rw, cy + 1.05 * rh), fill=255)  # the cerebellum
        body = Image.new('RGBA', (W, H), (34, 44, 92, 255))
        out.paste(body, (0, 0), shape)
        edge = shape.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(7))
        col = mix(CYAN, GOLD, lift * u)
        out.paste(Image.new('RGBA', (W, H), col + (255,)), (0, 0), edge)
        d = ImageDraw.Draw(out)
        rnd = random.Random(9)
        for k in range(9):                                  # folds
            x = cx + rnd.uniform(-0.85, 0.8) * rw
            y = cy + rnd.uniform(-0.6, 0.4) * rh
            d.arc((x - 70, y - 40, x + 70, y + 40), rnd.uniform(0, 180), rnd.uniform(200, 340), fill=(54, 66, 126), width=6)
        nodes = []
        while len(nodes) < 28:
            x, y = cx + rnd.uniform(-1.05, 1.05) * rw, cy + rnd.uniform(-1, 1) * rh
            if not (0 <= x < W and 0 <= y < H - 21):
                continue
            if shape.getpixel((int(x), int(y))) and shape.getpixel((int(x), int(min(H - 1, y + 20)))):
                nodes.append((x, y))
        links = [(a, b) for a in range(len(nodes)) for b in range(a + 1, len(nodes))
                 if math.dist(nodes[a], nodes[b]) < 0.27 * W]
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        on = int(len(links) * (0.25 + 0.75 * u))
        for k, (a, b) in enumerate(links):
            lit = k < on
            c = col if lit else (60, 80, 140)
            dl.line((nodes[a], nodes[b]), fill=c + ((220,) if lit else (120,)), width=5 if lit else 3)
            if lit:                                         # a spark travelling along the link
                f = (t * 1.6 + k * 0.137) % 1
                x, y = lerp(nodes[a][0], nodes[b][0], f), lerp(nodes[a][1], nodes[b][1], f)
                dl.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 255, 255, 255))
        for k, (x, y) in enumerate(nodes):
            beat = 0.5 + 0.5 * math.sin(t * 6 + k)
            rr = 10 + 6 * beat * u
            dl.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col + (255,))
        out.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1)))
        g = self.glow(int(rw * 1.3), col, int(70 + 60 * u))
        out.alpha_composite(g, (int(cx - g.width / 2), int(cy - g.height / 2)))
        out.alpha_composite(layer)
        return tag(out, p.get('label', 'BRAIN'), TAG_Y * H, col)

    # a paper calendar of N days, crossed off with red X's
    def trail(self, out, lt, p, a, b, days, shape):
        """The other two day trackers: a winding path of dots, or a ring of ticks. Returns where today is."""
        d = ImageDraw.Draw(out)
        span = max(0.3, float(p.get('until', 0.75)) * float(p.get('dur', 0.85)))
        new = max(1, b - a)
        spots = []
        for n in range(days):
            if shape == 'path':                     # snake: left to right, then back, ten a row
                row, col = n // 10, n % 10
                col = col if row % 2 == 0 else 9 - col
                rows = max(1, (days - 1) // 10)
                x = 0.14 * W + col * 0.08 * W + 0.012 * W * math.sin(n * 0.9)
                y = 0.42 * H + row * (0.40 * H / rows) + 0.008 * H * math.sin(n * 0.7)
            else:
                ang = -math.pi / 2 + 2 * math.pi * n / days
                x, y = W / 2 + math.cos(ang) * 0.36 * W, 0.62 * H + math.sin(ang) * 0.36 * W
            spots.append((x, y))
        if shape == 'path':
            d.line(spots, fill=(120, 130, 160), width=8, joint='curve')
        for n, (x, y) in enumerate(spots, start=1):
            done = 1.0 if n <= a else (ease((lt - span * (n - a - 1) / new) / max(0.05, span / new * 2)) if n <= b else 0.0)
            col = tuple(int(lerp(u, v, done)) for u, v in zip((74, 82, 110), ACCENT))
            if shape == 'path':
                r = 17 + 7 * done
                d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=INK, width=4)
            else:
                ang = -math.pi / 2 + 2 * math.pi * (n - 1) / days
                k = 1.07 + 0.08 * done
                d.line((x, y, W / 2 + (x - W / 2) * k, 0.62 * H + (y - 0.62 * H) * k), fill=col, width=13)
        x, y = spots[max(0, min(days, b) - 1)]
        d.ellipse((x - 34, y - 34, x + 34, y + 34), outline=GOLD, width=9)
        if shape == 'ring':
            d.text((W / 2, 0.60 * H), str(b), font=font(BLACK, 190), fill=WHITE, anchor='mm')
            d.text((W / 2, 0.67 * H), f'OF {days}', font=font(BOLD, 48), fill=(190, 195, 215), anchor='mm')
        return x, y

    def calendar(self, out, t, lt, p, days=100):
        a, b = int(p.get('from', 0)), int(p.get('upto', 1))
        if p.get('tracker') in ('path', 'ring'):
            prog = min(1.0, max(0.0, (p.get('day', 1) - 1) / max(1, days - 1)))
            if self.detail:                                  # the same wall and desk, another tracker on it
                out.alpha_composite(BACK.room(prog))
                BACK._paste(out, BACK.desk(prog), 0, H - 330)
                out.alpha_composite(BACK.board())
            else:
                out.alpha_composite(self.bg((20, 30, 52), (8, 10, 22)) if p['tracker'] == 'path' else self.bg((34, 22, 48), (12, 8, 20)))
            x, y = self.trail(out, lt, p, a, b, days, p['tracker'])
            return x / W, y / H
        side = 0.80 * W
        x0, y0 = (W - side) / 2, 0.415 * H
        cell = side / 10
        if self.detail:                                     # hung on a wall over a desk (backdrop.py)
            prog = min(1.0, max(0.0, (p.get('day', 1) - 1) / max(1, days - 1)))
            out.alpha_composite(BACK.room(prog))
            sheet, gx, gy = BACK.calendar_sheet(days, side, 96, prog, font)
            BACK._paste(out, sheet, x0 - gx, y0 - gy)
            self.crosses(out, lt, p, a, b, x0, y0, cell)
            BACK._paste(out, BACK.desk(prog), 0, H - 330)
            return (x0 + ((b - 1) % 10 + 0.5) * cell) / W, (y0 + ((b - 1) // 10 + 0.5) * cell) / H
        out.alpha_composite(self.bg((54, 40, 34), (26, 18, 16)))
        d = ImageDraw.Draw(out)
        d.rectangle((x0 - 30 + 14, y0 - 96 + 14, x0 + side + 30 + 14, y0 + side + 30 + 14), fill=(0, 0, 0, 120))
        d.rectangle((x0 - 30, y0 - 96, x0 + side + 30, y0 + side + 30), fill=(246, 238, 222), outline=INK, width=6)
        d.rectangle((x0 - 30, y0 - 96, x0 + side + 30, y0 - 20), fill=(220, 60, 60), outline=INK, width=6)
        d.text((W / 2, y0 - 58), f'{days} DAYS', font=font(BLACK, 54), fill=WHITE, anchor='mm')
        for k in range(11):
            d.line((x0 + k * cell, y0, x0 + k * cell, y0 + side), fill=(180, 170, 150), width=3)
            d.line((x0, y0 + k * cell, x0 + side, y0 + k * cell), fill=(180, 170, 150), width=3)
        self.crosses(out, lt, p, a, b, x0, y0, cell)
        return (x0 + ((b - 1) % 10 + 0.5) * cell) / W, (y0 + ((b - 1) // 10 + 0.5) * cell) / H

    def crosses(self, out, lt, p, a, b, x0, y0, cell):
        """The red X's drawn one after another, and the gold box on today."""
        d = ImageDraw.Draw(out)
        new = max(1, b - a)
        span = max(0.3, float(p.get('until', 0.75)) * float(p.get('dur', 0.85)))
        for n in range(1, b + 1):
            cx = x0 + ((n - 1) % 10 + 0.5) * cell
            cy = y0 + ((n - 1) // 10 + 0.5) * cell
            f = 1.0 if n <= a else ease((lt - span * (n - a - 1) / new) / max(0.05, span / new * 2))
            if f <= 0:
                continue
            q = cell * 0.34
            d.line((cx - q, cy - q, cx - q + 2 * q * min(1, f * 2), cy - q + 2 * q * min(1, f * 2)), fill=(220, 40, 40), width=9)
            if f > 0.5:
                g = (f - 0.5) * 2
                d.line((cx + q, cy - q, cx + q - 2 * q * g, cy - q + 2 * q * g), fill=(220, 40, 40), width=9)
        if b >= 1:
            n = b
            cx = x0 + ((n - 1) % 10 + 0.5) * cell
            cy = y0 + ((n - 1) // 10 + 0.5) * cell
            d.rectangle((cx - cell / 2, cy - cell / 2, cx + cell / 2, cy + cell / 2), outline=GOLD, width=8)

    # two bars: the risk with no activity against the risk with the habit
    def bars(self, out, t, lt, p):
        out.alpha_composite(BACK.studio(ACCENT) if self.detail else self.bg((12, 16, 36), (6, 8, 18)))
        d = ImageDraw.Draw(out)
        tag(out, p.get('title', 'RISK OF EARLY DEATH'), 0.385 * H, WHITE, 40)
        base_y, top = 0.70 * H, 0.47 * H
        full = base_y - top
        rise = float(p.get('rise', 0)) / 100            # a gain (18/12, slow-breathing-100-days): the habit bar grows
        drop = 0.0 if rise else float(p.get('drop', 23)) / 100
        u = ease((lt - 0.1) / 0.45)
        cols = [(150, 150, 165), GOLD]
        names = p.get('names', ['WITHOUT', 'WITH THE HABIT'])   # say what the study compared
        low = 1 / (1 + rise)
        right = lerp(low, 1.0, u) if rise else lerp(1.0, 1 - drop, u)
        for k, (x, frac) in enumerate(((0.32 * W, low if rise else 1.0), (0.68 * W, right))):
            h = full * frac
            if self.detail:
                BACK.bar(out, x, base_y, h, 210, cols[k], glow=1.0 if k else 0.0)
                d = ImageDraw.Draw(out)
                d.text((x, base_y + 48), names[k], font=font(BOLD, 40), fill=WHITE, anchor='mm', stroke_width=5, stroke_fill=INK)
                continue
            d.rounded_rectangle((x - 110 + 10, base_y - h + 10, x + 110 + 10, base_y + 10), 18, fill=(0, 0, 0, 120))
            d.rounded_rectangle((x - 110, base_y - h, x + 110, base_y), 18, fill=cols[k], outline=INK, width=6)
            d.text((x, base_y + 44), names[k], font=font(BOLD, 40), fill=WHITE, anchor='mm')
        if u > 0.6:
            a = int(255 * ease((u - 0.6) / 0.4))
            x = 0.68 * W
            yy = base_y - full * (1.0 if rise else 1 - drop) - 70
            label = f'+{int(round(rise * 100))}%' if rise else f'-{int(round(drop * 100))}%'
            img = stroke_text(label, 120, GOLD + (a,), INK + (a,))
            out.alpha_composite(img, (int(x - img.width / 2), int(yy - img.height / 2)))
        d.text((W / 2, base_y + 100), p.get('source', ''), font=font(BOLD, 34), fill=(170, 175, 200), anchor='mm')
        return None


# ------------------------------------------------------------------ frames
DETAIL = BACK.enabled()             # habit.detail in opuscraft.config.json, HABIT_DETAIL=0/1 for one run
SCENES = FIG.Scenes(DETAIL)
INSIDE = Inside(DETAIL)


def draw_set(out, s, t, lt, plan):
    scene = s.get('scene', 'street')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    p = dict(s)
    p['dur'] = s['dur']
    if s.get('rewind'):                         # time runs backwards, twice as fast
        t = s['t'] - 2.0 * lt
    fn = getattr(INSIDE, scene, None) if scene in ('vessel', 'muscle', 'brain', 'calendar', 'bars') else None
    if scene == 'body3d':                       # a Blender plate from body3d.py (PLATES=<its OUT_DIR>)
        n = int(round(t * FPS))
        path = os.path.join(os.environ.get('PLATES', ''), f'plate-{n + 1:05d}.jpg')
        if not os.path.exists(path):
            raise SystemExit(f'missing 3D plate {path}: run body3d.py first (docs/habit.md)')
        layer.alpha_composite(Image.open(path).convert('RGBA').resize((W, H), Image.LANCZOS))
        layer = organ_look(layer, s.get('state', 0.0))
        fn = None
    elif fn:
        if scene == 'calendar':
            p.setdefault('from', s['prev_day'] if s['prev_day'] != s['day'] else s['day'] - 1)
            p.setdefault('upto', s['day'])
            today = fn(layer, t, lt, p, plan.days)
            if p.get('close') and today:          # the same tracker again: come in close on today
                z = 1.75
                cw, ch = W / z, H / z
                x0 = min(max(0, today[0] * W - cw / 2), W - cw)
                y0 = min(max(0, today[1] * H - ch * 0.62), H - ch)
                layer = layer.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
        else:
            fn(layer, t, lt, p)
    else:
        if scene == 'xray':
            p.setdefault('labels', [])
        if plan.up['sky'] and scene in ('street', 'feet', 'split', 'bike', 'swim', 'squat', 'eat'):
            p['sky_f'] = min(1.0, max(0.0, (s['day'] - 1) / max(1, plan.days - 1)))
        if plan.up['ghost'] and scene == 'street' and s['day'] >= plan.days and s.get('cam') != 'dive':
            p['ghost'] = True
        SCENES.draw(layer, scene, t, lt, p)
        if plan.up['spark'] and s.get('cam') == 'dive' and s['day'] >= plan.days:
            sparks(layer, lt, s)
    z, fx, fy, at = camera_move(s, lt)
    if s['index'] and lt < 0.12:
        z *= 1.0 + 0.09 * (1 - ease(lt / 0.12))
    if s.get('tone') == 'pain' and lt < 0.35:          # a short shake on the hard part
        k = 1 - lt / 0.35
        ox, oy = 12 * k * math.sin(lt * 90), 9 * k * math.cos(lt * 77)
    else:
        ox = oy = 0
    if z > 1.001 or ox or oy:
        cw, ch = W / z, H / z
        if at:                                          # a point to fly into (the "dive")
            x0, y0 = at[0] * W - cw / 2 + ox, at[1] * H - ch / 2 + oy
        else:
            x0, y0 = (W - cw) * fx + ox, (H - ch) * fy + oy
        x0, y0 = min(max(0, x0), W - cw), min(max(0, y0), H - ch)
        layer = layer.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    u = lt / max(0.3, s['dur'])
    if s.get('cam') == 'dive' and u > 0.7:              # the last frames glow red: the cut lands inside
        layer.alpha_composite(Image.new('RGBA', (W, H), (190, 30, 40, int(235 * ((u - 0.7) / 0.3) ** 1.5))))
    if s.get('cam') == 'emerge' and u < 0.3:            # coming out of the body: the red clears
        layer.alpha_composite(Image.new('RGBA', (W, H), (190, 30, 40, int(235 * (1 - u / 0.3) ** 1.5))))
    if s.get('through') and s['dur'] - lt < 0.2:       # fly on through into the next shot (one move)
        k = 1 - (s['dur'] - lt) / 0.2
        zt = 1 + 0.6 * k ** 2
        cw, ch = W / zt, H / zt
        layer = layer.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        layer.alpha_composite(Image.new('RGBA', (W, H), (255, 120, 110, int(150 * k))))
    prev = plan.shots[s['index'] - 1] if s['index'] else None
    if prev is not None and prev.get('through') and lt < 0.15:   # ... and arrive out of the same glow
        layer.alpha_composite(Image.new('RGBA', (W, H), (255, 120, 110, int(150 * (1 - lt / 0.15)))))
    if s.get('rewind'):
        rewind_overlay(layer, lt)
    layer = grade(layer, s, plan)
    out.alpha_composite(layer)
    if scene == 'body3d' and s.get('label'):
        st = float(s.get('state', 0.0) or 0.0)
        lbl = s['label']
        col = GOLD if s.get('tone') == 'reward' else CYAN
        if st <= 0.30:
            lbl = 'BEFORE · ' + lbl
            col = (150, 205, 255)
        elif st >= 0.80:
            lbl = 'AFTER · ' + lbl
        bottom = tag(out, lbl, TAG_Y * H, col)
        if s.get('how'):                                  # what the habit does to this part (owner 18/12)
            how_line(out, s['how'], bottom + 22, lt / max(0.3, s['dur']), how_colour())



CAMS = ('push', 'pull', 'pan-left', 'pan-right', 'tilt-up', 'tilt-down', 'dive', 'emerge', 'still')


# The day-100 colour follows the habit (repo owner 18/12: the 100-day videos looked the same):
# gold for walking, teal for jogging, coral for stairs, violet for sleep ... as body3d.py uses.
ACCENT_RGB = {'gold': (255, 190, 60), 'teal': (20, 242, 200), 'coral': (255, 92, 66), 'violet': (158, 92, 255),
              'lime': (140, 255, 46), 'aqua': (46, 178, 255), 'magenta': (255, 72, 184), 'blue': (82, 128, 255),
              'peach': (255, 150, 110)}
ACCENT = ACCENT_RGB['gold']


def accent_name(brief):
    h = brief.get('habit', {})
    if h.get('accent') in ACCENT_RGB:
        return h['accent']
    try:
        table = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shotcraft',
                                            'body-subjects.json')))
    except OSError:
        return 'gold'
    kinds = table.get('habits', {})
    kind = h.get('kind') if h.get('kind') in kinds else None
    text = f"{h.get('daily', '')} {brief.get('name', '')}".lower()
    for k, row in kinds.items():
        if kind is None and any(w in text for w in row.get('match', [])):
            kind = k
    a = kinds.get(kind, {}).get('accent', 'gold')
    return a if a in ACCENT_RGB else 'gold'


def how_colour():
    """The how caption in the habit's colour, lightened so it reads on the dark box."""
    return tuple(min(255, int(v * 0.55 + 115)) for v in ACCENT)


def set_accent(brief):
    global ACCENT
    ACCENT = ACCENT_RGB[accent_name(brief)]
    return ACCENT


def grade(layer, s, plan):
    """Colour that tells the story (docs/habit.md): day 1 cold and grey, warming shot by shot
    to a gold day 100. Only the picture is graded; the HUD and the words stay as they are.
    Returns the graded layer (a new image; the input is left untouched)."""
    if plan.days < 2 or s.get('grade') is False:
        return layer
    f = min(1.0, max(0.0, (s['day'] - 1) / (plan.days - 1)))
    sat = 0.72 + 0.43 * f
    warm = np.array([1.07, 1.0, 0.88], dtype=np.float32)
    acc = getattr(plan, 'accent', ACCENT_RGB['gold'])
    if acc != ACCENT_RGB['gold']:                 # lean the day-100 light toward the habit's colour
        c = np.array(acc, dtype=np.float32) / 255.0
        warm = 0.55 * warm + 0.45 * (0.86 + 0.24 * c / max(1e-3, float(c.max())))
    tint = np.array([0.93, 0.98, 1.08], dtype=np.float32) * (1 - f) + warm * f
    expo = (0.95 + 0.25 * f) * float(s.get('bright', 1.0))   # a shot may open the film brighter ("bright", "lift")
    # The same grade folded into one 3x3 matrix + offset: out_c = sum_j M[c,j] * in_j + lift, with
    # M = diag(sat*k) + outer((1-sat)*k, L), k = tint*expo, L the luma weights. One float32 matmul on
    # the RGB channels instead of six elementwise passes over the whole RGBA frame (~3x faster,
    # within 1/255 of the old result).
    k = tint * expo
    L = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    M = (np.diag(sat * k) + np.outer((1.0 - sat) * k, L)).astype(np.float32)
    lift = float(s.get('lift', 0.0))
    a = np.asarray(layer)
    rgb = a[..., :3].reshape(-1, 3).astype(np.float32)
    out = rgb @ M.T
    if lift:
        out += lift
    np.clip(out, 0, 255, out=out)
    res = a.copy()
    res[..., :3] = out.astype(np.uint8).reshape(a.shape[0], a.shape[1], 3)
    return Image.fromarray(res, 'RGBA')


def sparks(layer, lt, s):
    """Gold sparks rise from the feet into the chest on the day-100 dive (docs/habit.md):
    the walk turns into what changes inside."""
    ax, ay = (s.get('at') or [0.47, 0.5])
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    rnd = random.Random(11)
    pts = []
    for i in range(44):
        x0 = (ax + rnd.uniform(-0.10, 0.10)) * W
        y0 = 0.69 * H + rnd.uniform(-0.01, 0.02) * H
        sway = rnd.uniform(-0.06, 0.06) * W
        u = (lt * rnd.uniform(1.0, 1.6) + i / 44) % 1.0
        e = u * u * (3 - 2 * u)
        x = x0 + (ax * W - x0) * e + sway * math.sin(math.pi * u)
        y = y0 + (ay * H - y0) * e
        a = math.sin(math.pi * u) * min(1.0, lt / 0.15)
        r = 7 + 9 * (1 - u)
        pts.append((x, y, r, a))
        d.ellipse((x - 3 * r, y - 3 * r, x + 3 * r, y + 3 * r), fill=ACCENT + (int(150 * a),))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(glow)
    core = (255, 236, 150) if ACCENT == ACCENT_RGB['gold'] else tuple(min(255, int(v * 0.4 + 153)) for v in ACCENT)
    for x, y, r, a in pts:
        d.ellipse((x - r, y - r, x + r, y + r), fill=core + (int(255 * a),))
    layer.alpha_composite(glow)


def rewind_overlay(layer, lt):
    """The tape running back: scan lines, a tear band and a big rewind sign."""
    d = ImageDraw.Draw(layer, 'RGBA')
    for y in range(0, H, 6):
        d.line((0, y, W, y), fill=(0, 0, 0, 40))
    band = int((lt * 2.3 % 1) * H)
    d.rectangle((0, band, W, band + 26), fill=(255, 255, 255, 50))
    cx, cy, r = W * 0.80, H * 0.40, 46            # beside the walker, under the words
    if int(lt * 6) % 2 == 0:
        for k in (0, 1):
            x0 = cx - r + k * r
            d.polygon([(x0 + r, cy - r), (x0 + r, cy + r), (x0, cy)], fill=(255, 255, 255, 215))



def camera_move(s, lt):
    """The 2D camera of one shot (docs/habit.md, camera rules): each shot moves one clear way,
    eased, never shaken at random. Captions are drawn after, so they never move.
    Returns zoom, the crop's x/y anchor (0..1) and an optional point to fly into."""
    cam = s.get('cam', 'push')
    u = ease(lt / max(0.3, s['dur']))
    zoom = float(s.get('zoom', 1.07 if cam == 'push' else 1.16))
    fx, fy = float(s.get('fx', 0.5)), float(s.get('fy', 0.5))
    if cam == 'push':
        return 1.0 + (zoom - 1.0) * u, fx, fy, None
    if cam == 'pull':
        return zoom - (zoom - 1.0) * u, fx, fy, None
    if cam in ('pan-left', 'pan-right'):
        a = 0.1 + 0.8 * (u if cam == 'pan-right' else 1 - u)
        return zoom, a, fy, None
    if cam in ('tilt-up', 'tilt-down'):
        a = 0.1 + 0.8 * (u if cam == 'tilt-down' else 1 - u)
        return zoom, fx, a, None
    if cam == 'emerge':                                 # the dive played backwards: out of the chest
        k = 1 - (1 - min(1.0, lt / max(0.3, s['dur']))) ** 2.2
        z = float(s.get('zoom', 3.2)) - (float(s.get('zoom', 3.2)) - 1.0) * k
        return z, fx, fy, s.get('at', [0.47, 0.51])
    if cam == 'dive':                                   # speeds up into the point, like falling in
        k = min(1.0, lt / max(0.3, s['dur'])) ** 2.2
        z = 1.0 + (float(s.get('zoom', 3.2)) - 1.0) * k
        return z, fx, fy, s.get('at', [0.47, 0.51])
    return 1.0, fx, fy, None

def cut_in(out, style, lt, s):
    """How a shot arrives (habit.layout.cut): "flash" (a white flash, drawn after the words),
    "whip" (the picture slides in from the side, blurred), "glitch" (colour channels torn apart
    for a few frames) or "iris" (the picture opens from a circle in the middle). The HUD and the
    words are drawn after, so they never move."""
    if style == 'whip' and lt < 0.10:
        k = 1 - ease(lt / 0.10)
        side = 1 if s['index'] % 2 else -1
        moved = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        moved.alpha_composite(out.filter(ImageFilter.BoxBlur(int(4 + 26 * k))), (int(side * 0.35 * W * k), 0))
        return moved
    if style == 'glitch' and lt < 0.10:
        a = np.asarray(out.convert('RGB')).copy()
        sh = int(26 * (1 - lt / 0.10)) + 4
        a[..., 0] = np.roll(a[..., 0], sh, axis=1)
        a[..., 2] = np.roll(a[..., 2], -sh, axis=1)
        rnd = random.Random(s['index'])
        for _ in range(4):                                  # a few torn bands
            y0 = rnd.randrange(0, H - 80)
            y1 = y0 + rnd.randrange(20, 80)
            a[y0:y1] = np.roll(a[y0:y1], rnd.randrange(-90, 90), axis=1)
        return Image.fromarray(a, 'RGB').convert('RGBA')
    if style == 'iris' and lt < 0.14:
        r = (0.06 + 0.94 * ease(lt / 0.14)) * math.hypot(W, H) / 2
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).ellipse((W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r), fill=255)
        black = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        black.paste(out, (0, 0), mask)
        return black
    return out


def render_frame(args):
    brief, n, frames_dir = args[:3]
    clean = args[3] if len(args) > 3 else None
    plan = Plan(brief)
    t = n / FPS if clean is None else clean[0]
    s = plan.shot_at(t)
    lt = t - s['t']
    out = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    report = {}
    draw_set(out, s, t, lt, plan)
    if clean is not None:                       # a thumbnail's source: the set alone
        out.convert('RGB').save(clean[1])
        return report
    # a soft dark band behind the top so the HUD and the words always read
    top = Image.new('RGBA', (W, int(0.40 * H)), (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for yy in range(top.height):
        td.line((0, yy, W, yy), fill=(0, 0, 0, int(120 * (1 - yy / top.height) ** 1.6)))
    out.alpha_composite(top)
    lay = plan.layout
    if s['index']:
        out = cut_in(out, lay.get('cut', 'flash'), lt, s)
    draw_hud(out, plan, s, t, report)
    draw_words(out, s, lt, s['index'] == 0, report, lay.get('words', 'center'),
               0.12 if lay.get('hud') == 'strip' else 0.165)
    if s['index'] and lt < 0.08 and (lay.get('cut', 'flash') == 'flash' or s.get('flash')):
        a = 190 if s.get('flash') else 70
        out.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(a * (1 - lt / 0.08)))))
    out.convert('RGB').save(os.path.join(frames_dir, f'frame-{n + 1:05d}.png'), compress_level=PNG_LEVEL)
    return report


# ------------------------------------------------------------------ music
SR = 48000


# Music variety (docs/youtube-policy.md): YouTube's spam policy gives "channels that use the exact
# same background music ... across many videos" as its example of mass production, so every brief
# gets its own take on the track: key, chord loop, hat feel and stab sound are picked from the brief's
# name. "habit": {"music": "classic"} plays the old fixed track (A minor, Am F C G, off-beat hats, saw);
# "habit": {"music": {"key": "D minor", "loop": "Am G F G", "hats": "shuffle", "stab": "pluck"}} pins one.
MUSIC_KEYS = {'A minor': 0, 'B minor': 2, 'C minor': 3, 'D minor': 5, 'E minor': -5, 'G minor': -2}
# chord loops written in A minor (transposed by the key): bass root per bar, triad per two bars
MUSIC_LOOPS = {
    'Am F C G': ((55.0, 43.65, 65.41, 49.0),
                 ((220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7))),
    'Am G F G': ((55.0, 49.0, 43.65, 49.0),
                 ((220.0, 261.6, 329.6), (196.0, 246.9, 293.7), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7))),
    'Am Dm F E': ((55.0, 73.42, 43.65, 41.2),
                  ((220.0, 261.6, 329.6), (146.8, 174.6, 220.0), (174.6, 220.0, 261.6), (164.8, 207.7, 246.9))),
    'F G Am Am': ((43.65, 49.0, 55.0, 55.0),
                  ((174.6, 220.0, 261.6), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (220.0, 261.6, 329.6))),
}
MUSIC_HATS = ('offbeat', 'shuffle', 'sixteenths')
MUSIC_STABS = ('saw', 'square', 'pluck')
MUSIC_CLASSIC = {'key': 'A minor', 'loop': 'Am F C G', 'hats': 'offbeat', 'stab': 'saw'}


def music_variant(brief):
    """The take on our track this brief gets: picked from its name unless habit.music pins one."""
    spec = brief.get('habit', {}).get('music')
    if spec == 'classic':
        return dict(MUSIC_CLASSIC)
    seed = int(hashlib.sha1(str(brief.get('name', '')).encode()).hexdigest(), 16)
    pick = {}
    for field, options in (('key', list(MUSIC_KEYS)), ('loop', list(MUSIC_LOOPS)),
                           ('hats', list(MUSIC_HATS)), ('stab', list(MUSIC_STABS))):
        pick[field] = options[seed % len(options)]
        seed //= len(options)
    if isinstance(spec, dict):
        pick.update({k: v for k, v in spec.items() if k in pick})
    if pick['key'] not in MUSIC_KEYS or pick['loop'] not in MUSIC_LOOPS or pick['hats'] not in MUSIC_HATS \
            or pick['stab'] not in MUSIC_STABS:
        raise ValueError(f'habit.music: unknown choice in {pick}')
    return pick


def music_label(v):
    return f"{v['key']} · {v['loop']} · {v['hats']} hats · {v['stab']} stab"


def music(plan, path, variant=None):
    """Our own track, made in code. The sound profile (habit.sound, shotcraft/habit-formats.json;
    repo owner 18/12: "mỗi 1 video âm thanh khác nhau") picks the groove (drive, halftime,
    strings, clock, tribal, synthwave), the sound on each new day, on each cut, the riser into
    day 100, the ending, the heartbeat's timbre and the ground the footsteps land on. The key,
    chord loop, hat feel and stab come from `variant` (music_variant). Every profile opens up by
    day 7, rises into day 100 and stops hard on the last downbeat (the loop point)."""
    v = variant or dict(MUSIC_CLASSIC)
    prof = getattr(plan, 'sound', None) or {'name': 'drive', 'drums': 'four', 'dayHit': 'sub', 'cut': 'whoosh',
                                            'riser': 'noise', 'end': 'stop', 'heart': 'deep', 'steps': 'asphalt'}
    shift = 2 ** (MUSIC_KEYS[v['key']] / 12)
    roots, triads = MUSIC_LOOPS[v['loop']]
    N = int(SR * plan.end)
    t = np.arange(N) / SR
    rng = np.random.default_rng(7)
    beat = plan.beat

    def env(start, attack, decay):
        e = np.zeros(N)
        i0 = max(0, min(N, int(start * SR)))
        u = t[i0:] - start
        e[i0:] = np.minimum(1, u / attack) * np.exp(-u / decay)
        return e

    def noise_band(lo, hi):
        x = rng.standard_normal(N)
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(N, 1 / SR)
        X[(f < lo) | (f > hi)] = 0
        y = np.fft.irfft(X, N)
        return y / (np.abs(y).max() + 1e-9)

    hat_n, clap_n, air = noise_band(7000, 14000), noise_band(900, 5000), noise_band(400, 9000)
    scuff_n, click_n = noise_band(500, 2400), noise_band(2200, 8000)
    low_n = noise_band(60, 400)
    # Two stems (owner 18/12, delivery.audio in opuscraft.config.json): `score` is the music, `fx`
    # the foley and hard SFX. `out` points at the one being written; `add` and every `out +=` follow it.
    score = np.zeros(N)
    out = score

    # --- short sounds, computed only where they ring (cheap enough for 16th-note parts)
    def add(start, dur, fn):
        i0, i1 = max(0, int(start * SR)), min(N, int((start + dur) * SR))
        if i1 > i0:
            u = np.arange(i1 - i0) / SR + (i0 / SR - start)
            out[i0:i1] += fn(u, i0, i1)

    def thump(start, f0, f1, dec, g, bend=0.03, att=0.002):
        """A pitched drum: kick, tom, timpani, 808, heartbeat."""
        add(start, dec * 7, lambda u, a, b: g * np.sin(2 * np.pi * np.cumsum(f0 + f1 * np.exp(-np.maximum(u, 0) / bend)) / SR)
            * np.minimum(1, np.maximum(u, 0) / att) * np.exp(-np.maximum(u, 0) / dec))

    def hiss(start, band, dec, g, att=0.001, gate=None):
        def fn(u, a, b):
            e = np.minimum(1, np.maximum(u, 0) / att) * np.exp(-np.maximum(u, 0) / dec)
            if gate:
                e = e * (u < gate)
            return g * band[a:b] * e
        add(start, gate or dec * 7, fn)

    def tone(start, f, dur, g, kind='sine', att=0.004, dec=None):
        dec = dec or dur

        def fn(u, a, b):
            uu = np.maximum(u, 0)
            ph = 2 * np.pi * f * uu
            if kind == 'saw':
                w = sum(np.sin(n * ph) / n for n in range(1, 9)) * 0.6
            elif kind == 'soft':                      # a string: few harmonics, bowed attack
                w = sum(np.sin(n * ph + n) / (n * n) for n in range(1, 6))
            elif kind == 'square':
                w = sum(np.sin(n * ph) / n for n in (1, 3, 5, 7)) * 0.9
            elif kind == 'bell':                      # inharmonic partials
                w = np.sin(ph) + 0.5 * np.sin(2.76 * ph) * np.exp(-uu / 0.3) + 0.25 * np.sin(5.4 * ph) * np.exp(-uu / 0.12)
            elif kind == 'piano':
                w = np.sin(ph) + 0.45 * np.sin(2 * ph) * np.exp(-uu / 0.4) + 0.2 * np.sin(3 * ph) * np.exp(-uu / 0.2)
            elif kind == 'pluck':
                w = (np.sin(ph) + 0.4 * np.sin(2 * ph)) * np.exp(-uu / 0.08) + 0.3 * np.sin(ph)
            else:
                w = np.sin(ph)
            return g * w * np.minimum(1, uu / att) * np.exp(-uu / dec) * (u >= 0)
        add(start, dur, fn)

    bass_notes = [r * shift for r in roots for _ in (0, 1)]          # one root per bar
    chords = [tuple(f * shift for f in ch) for ch in triads]
    full_from = next((s['t'] for s in plan.shots if s['day'] >= 7), 0.0)
    drums = prof.get('drums', 'four')

    # ------------------------------------------------ the groove
    k, x = 0, 0.0
    while x < plan.end - 1e-6:
        full = x >= full_from
        chord = chords[(k // 8) % 4]
        root = bass_notes[(k // 2) % 8]
        if drums == 'four':                                   # the old 140 BPM drive
            ph = 2 * np.pi * np.cumsum(45 + 120 * np.exp(-np.maximum(0, t - x) / 0.03)) / SR
            out += 0.55 * np.sin(ph) * env(x, 0.002, 0.18)
            if k % 2 == 1:
                out += 0.22 * clap_n * env(x, 0.001, 0.07)
            hat_at = {'offbeat': 0.5, 'shuffle': 2 / 3, 'sixteenths': 0.5}[v['hats']]
            out += 0.07 * hat_n * env(x + beat * hat_at, 0.001, 0.035)
            if full or v['hats'] == 'sixteenths':
                out += 0.04 * hat_n * env(x + beat / 4, 0.001, 0.02) + 0.04 * hat_n * env(x + 3 * beat / 4, 0.001, 0.02)
            for h in (0, 0.5):
                w = x + h * beat
                seg = (t >= w) & (t < w + beat * 0.45)
                out[seg] += 0.20 * np.tanh(2.5 * np.sin(2 * np.pi * root * (t[seg] - w))) * np.exp(-(t[seg] - w) / 0.25)
            if k % 4 == 0:                                    # a stab, brighter after day 7
                g = 0.05 if not full else 0.08
                for fr in chord:
                    seg = (t >= x) & (t < x + beat * 1.6)
                    tt = t[seg] - x
                    if v['stab'] == 'square':
                        wave_ = np.sign(np.sin(2 * np.pi * fr * tt)) * 0.8
                    else:
                        wave_ = 2 * ((fr * tt) % 1) - 1
                    out[seg] += g * wave_ * np.exp(-tt / (0.14 if v['stab'] == 'pluck' else 0.35))
        elif drums == 'half':                                 # half-time: the snare on 3, a gliding 808
            if k % 4 == 0:
                thump(x, 48, 110, 0.2, 0.55)
            if k % 4 == 2:
                hiss(x, clap_n, 0.11, 0.30)
                thump(x, 185, 40, 0.06, 0.18)
            if k % 4 == 2 and full:
                thump(x + beat * 0.5, 48, 110, 0.18, 0.45)
            roll = full and k % 8 == 7                        # a hat roll at the end of each phrase
            for q in range(6 if roll else 2):
                hiss(x + q * beat / (6 if roll else 2), hat_n, 0.025, 0.06 if q % 2 == 0 else 0.04)
            if k % 8 == 0:                                    # the 808: one long note a phrase, sliding in
                f8 = root * 0.5 * 2 ** (0 if root > 40 else 1)
                add(x, beat * 7.5, lambda u, a, b, f8=f8: 0.30 * np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f8 * (1 + 0.5 * np.exp(-np.maximum(u, 0) / 0.05))) / SR))
                    * np.minimum(1, np.maximum(u, 0) / 0.004) * np.exp(-np.maximum(u, 0) / 1.6))
            if k % 2 == 0 and full:                           # a bell answering on the off-beat
                tone(x + beat * 0.5, chord[(k // 2) % 3] * 2, beat * 1.4, 0.05, 'bell', dec=0.35)
        elif drums == 'timpani':                              # orchestral: strings, pizzicato, timpani
            for q in range(2):                                # staccato string 8ths over the chord
                tone(x + q * beat / 2, chord[(2 * k + q) % 3] * (1 if q == 0 else 2), beat * 0.4, 0.06, 'saw', att=0.006, dec=0.07)
            if k % 2 == 0:
                tone(x, root * 2, beat * 1.2, 0.20, 'pluck', att=0.002, dec=0.22)
            if k % 8 == 0:
                thump(x, 70, 30, 0.35, 0.30, bend=0.08)
            if full and k % 8 == 0:                           # a sustained string pad, bar by bar
                for fr in chord:
                    tone(x, fr, beat * 8, 0.035, 'soft', att=beat * 2, dec=beat * 10)
            if full and k % 4 == 3:
                hiss(x + beat * 0.5, clap_n, 0.05, 0.06)
        elif drums == 'tick':                                 # minimal: a clock, a soft kick, a piano
            hiss(x, click_n if k % 2 == 0 else scuff_n, 0.012, 0.12 if k % 2 == 0 else 0.08)
            if k % 4 == 0:
                thump(x, 50, 60, 0.16, 0.38)
            for q in range(2):
                note = chord[(2 * k + q) % 3] * (2 if (k // 4) % 2 else 1)
                tone(x + q * beat / 2, note, beat * 1.5, 0.11, 'piano', att=0.002, dec=0.45)
            if full and k % 2 == 0:
                tone(x, root * 2, beat * 2, 0.16, 'sine', att=0.01, dec=0.6)
        elif drums == 'toms':                                 # a drum circle with a drone
            thump(x, 82, 50, 0.16, 0.42)
            if k % 2 == 1:
                thump(x + beat * 0.5, 150, 60, 0.10, 0.25)
            if k % 4 == 3:
                thump(x + beat * 0.75, 120, 60, 0.10, 0.22)
            for q in range(4):
                hiss(x + q * beat / 4, hat_n, 0.03, 0.05 if q != 2 else 0.08, att=0.004)
            if full and k % 2 == 1:
                hiss(x, clap_n, 0.07, 0.20)
            if k % 8 == 0:                                    # the drone: root and fifth, slowly beating
                for fr, g in ((root * 2, 0.07), (root * 3, 0.04)):
                    add(x, beat * 8.2, lambda u, a, b, fr=fr, g=g: g * np.sin(2 * np.pi * fr * np.maximum(u, 0))
                        * (0.75 + 0.25 * np.sin(2 * np.pi * 0.7 * np.maximum(u, 0))) * np.minimum(1, np.maximum(u, 0) / 0.4)
                        * np.minimum(1, np.maximum(beat * 8.2 - u, 0) / 0.2))
        else:                                                 # 'gated': synthwave
            if k % 2 == 0:
                thump(x, 50, 100, 0.18, 0.50)
            else:
                hiss(x, clap_n, 0.25, 0.26, gate=0.20)
                hiss(x, low_n, 0.12, 0.10, gate=0.20)
            for q in range(4 if full else 2):                 # the arpeggio
                note = chord[(4 * k + q) % 3] * (2 if q % 2 else 1) * 2
                tone(x + q * beat / (4 if full else 2), note, beat * 0.3, 0.045, 'saw', att=0.003, dec=0.06)
            tone(x, root * 2, beat * 0.45, 0.14, 'square', att=0.003, dec=0.15)
            tone(x + beat * 0.5, root * 2, beat * 0.45, 0.10, 'square', att=0.003, dec=0.15)
            if k % 8 == 0:
                for fr in chord:
                    for det in (0.997, 1.003):
                        tone(x, fr * det, beat * 8, 0.018, 'saw', att=beat, dec=beat * 12)
        x += beat
        k += 1

    # ------------------------------------------------ a sound on each new day and on each cut
    fx = np.zeros(N)
    out = fx                                                  # from here on: foley and hard SFX
    day_hit, cut = prof.get('dayHit', 'sub'), prof.get('cut', 'whoosh')
    for s in plan.shots:
        if s['index'] and s['day'] != s['prev_day']:
            a = s['t']
            if day_hit == 'sub':
                ph = 2 * np.pi * np.cumsum(38 + 90 * np.exp(-np.maximum(0, t - a) / 0.08)) / SR
                out += 0.45 * np.sin(ph) * env(a, 0.002, 0.45)
                out += 0.12 * air * env(a, 0.002, 0.25)
            elif day_hit == 'boom':
                thump(a, 36, 70, 0.7, 0.5, bend=0.06)
                add(a - 0.3, 0.3, lambda u, aa, b: 0.10 * air[aa:b] * (np.clip(u, 0, 0.3) / 0.3) ** 2)
            elif day_hit == 'timpani':
                thump(a, 66, 40, 0.55, 0.5, bend=0.1)
                thump(a + 0.09, 66, 40, 0.4, 0.3, bend=0.1)
            elif day_hit == 'bell':
                tone(a, 1046.5, 1.4, 0.16, 'bell', att=0.001, dec=0.8)
                tone(a, 1568.0, 1.0, 0.06, 'bell', att=0.001, dec=0.5)
            elif day_hit == 'gong':
                for fr, g, d in ((110, 0.20, 1.4), (163, 0.12, 1.1), (227, 0.09, 0.9), (301, 0.06, 0.7)):
                    tone(a, fr, 2.0, g, 'sine', att=0.01, dec=d)
                hiss(a, low_n, 0.3, 0.12)
            else:                                             # 'reverse': a swell that stops on the cut
                add(a - 0.35, 0.35, lambda u, aa, b: 0.20 * hat_n[aa:b] * (np.clip(u, 0, 0.35) / 0.35) ** 3
                    + 0.12 * clap_n[aa:b] * (np.clip(u, 0, 0.35) / 0.35) ** 4)
                thump(a, 45, 80, 0.3, 0.35)
        elif s['index']:
            a = s['t']
            if cut == 'whoosh':
                out += 0.05 * air * env(a - 0.04, 0.03, 0.08)
            elif cut == 'tick':
                hiss(a, click_n, 0.01, 0.10)
            elif cut == 'swell':
                hiss(a - 0.1, air, 0.06, 0.04, att=0.08)
            elif cut == 'flick':
                hiss(a, scuff_n, 0.015, 0.08)
            elif cut == 'shaker':
                hiss(a - 0.05, hat_n, 0.02, 0.06, att=0.01)
                hiss(a, hat_n, 0.02, 0.05, att=0.005)
            else:                                             # 'zap': a fast falling blip
                add(a, 0.07, lambda u, aa, b: 0.06 * np.sin(2 * np.pi * np.cumsum(1400 * np.exp(-np.maximum(u, 0) / 0.02) + 180) / SR)
                    * np.exp(-np.maximum(u, 0) / 0.03))
        if s.get('sfx') == 'heart':                         # two thumps a beat
            for d0 in np.arange(0, s['dur'], beat / 1.2):
                for dd, gg in ((0, 1.0), (0.16, 0.6)):
                    w = s['t'] + d0 + dd
                    ph = 2 * np.pi * np.cumsum(50 + 25 * np.exp(-np.maximum(0, t - w) / 0.05)) / SR
                    out += 0.35 * gg * np.sin(ph) * env(w, 0.003, 0.14)

    # ------------------------------------------------ the heartbeat by day (docs/habit.md)
    # On the beat grid, day 1 fast and weak (every beat), day 100 slow and strong (every other
    # beat), louder on the heart close-ups. Its timbre follows the profile.
    heart = prof.get('heart', 'deep')
    if plan.days >= 2:
        for s in plan.shots:
            f = min(1.0, max(0.0, (s['day'] - 1) / (plan.days - 1)))
            every = 1 if f < 0.5 else 2
            gain = (0.10 + 0.16 * f) * (2.0 if s.get('set') == 'heart' else 1.0)
            k0 = int(np.ceil(s['t'] / beat - 1e-6))
            for kk in range(k0, int(s['t_end'] / beat - 1e-6) + 1):
                w = kk * beat
                if kk % every or w >= s['t_end']:
                    continue
                for dd, gg in ((0.0, 1.0), (0.14 + 0.04 * f, 0.55 + 0.2 * f)):
                    if heart == 'electronic':
                        thump(w + dd, 62, 20, 0.07 + 0.04 * f, gain * gg)
                        hiss(w + dd, click_n, 0.004, 0.25 * gain * gg)
                    elif heart == 'muffled':
                        thump(w + dd, 38, 22, 0.12 + 0.06 * f, gain * gg * 1.1, att=0.012)
                        hiss(w + dd, low_n, 0.06, 0.35 * gain * gg, att=0.01)
                    else:
                        thump(w + dd, 46, 30, 0.10 + 0.06 * f, gain * gg, bend=0.04, att=0.003)

    # ------------------------------------------------ footsteps by day, on the profile's ground
    # Day 1 a dragging step a little behind the beat, day 100 a crisp one right on it.
    ground = prof.get('steps', 'asphalt')
    gravel_n = noise_band(1500, 7000) if ground == 'gravel' else None
    if plan.up['steps']:
        for s in plan.shots:
            if s.get('scene', 'street') not in ('street', 'feet', 'split') or s.get('walk') is False:
                continue
            f = min(1.0, max(0.0, (s['day'] - 1) / max(1, plan.days - 1)))
            near = 1.5 if s.get('scene') == 'feet' else 1.0
            # a walk steps on the beat; a run or a climb steps on its own legs' heel strikes
            # (figure.CYCLES: two strikes a cycle, at phase .22 and .72)
            gcyc = FIG.CYCLES.get(s.get('gait', 'walk'))
            step = beat if s.get('gait', 'walk') == 'walk' or not gcyc else gcyc / 2
            lead = 0.0 if step == beat else 0.22 * gcyc
            for kk in range(int(np.ceil((s['t'] - lead) / step - 1e-6)), int((s['t_end'] - lead) / step - 1e-6) + 1):
                w = lead + kk * step + 0.035 * (1 - f)
                if w < s['t'] or w >= s['t_end']:
                    continue
                if ground == 'gravel':                        # a crunch: a few grains
                    for gi in range(4):
                        hiss(w + gi * 0.012, gravel_n, 0.018, near * (0.07 + 0.04 * f) * (1 - gi * 0.18))
                    thump(w, 90, 30, 0.04, near * (0.05 + 0.08 * f))
                elif ground == 'wood':                        # a hollow knock
                    tone(w, 190, 0.12, near * (0.06 + 0.10 * f), 'sine', att=0.001, dec=0.05)
                    tone(w, 410, 0.08, near * 0.04, 'sine', att=0.001, dec=0.03)
                    hiss(w, scuff_n, 0.03, near * 0.06 * (1 - f))
                elif ground == 'track':                       # rubber on a running track: a soft thud
                    thump(w, 120, 40, 0.035, near * (0.08 + 0.10 * f))
                    hiss(w, scuff_n, 0.02, near * 0.05)
                else:                                         # asphalt: scuff on day 1, heel click on day 100
                    out += near * 0.11 * (1 - f) * scuff_n * env(w, 0.012, 0.10)
                    out += near * 0.10 * f * click_n * env(w, 0.001, 0.022)
                    ph = 2 * np.pi * np.cumsum(85 + 40 * np.exp(-np.maximum(0, t - w) / 0.02)) / SR
                    out += near * (0.06 + 0.12 * f) * np.sin(ph) * env(w, 0.002, 0.05)
    # Breathing by day (upgrade "breath"): day 1 a short, loud pant on every beat, day 100 one slow,
    # soft breath every four beats, while the walker is on screen.
    if plan.up['breath']:
        breath_n = noise_band(300, 1600)
        for s in plan.shots:
            if s.get('scene', 'street') not in ('street', 'feet', 'split') or s.get('walk') is False:
                continue
            f = min(1.0, max(0.0, (s['day'] - 1) / max(1, plan.days - 1)))
            every = 1 if f < 0.35 else (2 if f < 0.7 else 4)
            for kk in range(int(np.ceil(s['t'] / beat - 1e-6)), int(s['t_end'] / beat - 1e-6) + 1):
                w = kk * beat + beat * 0.5
                if kk % every or w >= s['t_end'] - 0.05:
                    continue
                ln = beat * (0.35 + 0.9 * f)                    # a pant is short, a calm breath long
                out += (0.07 - 0.04 * f) * breath_n * env(w, ln * 0.35, ln * 0.45)

    # ------------------------------------------------ the riser into the final day
    low = next((s['index'] for s in plan.shots if s['day'] < plan.days), 0)   # skip an opening on the result
    last = [s for s in plan.shots[low:] if s['day'] >= plan.days]
    riser = prof.get('riser', 'noise')
    if last:
        a = last[0]['t']
        if riser == 'noise':
            seg = (t > a - 2.2) & (t < a)
            u = (t[seg] - (a - 2.2)) / 2.2
            out[seg] += 0.10 * air[seg] * u ** 2 + 0.06 * np.sin(2 * np.pi * (300 + 1500 * u ** 2) * t[seg]) * u ** 2
        elif riser in ('snare-roll', 'ticks', 'toms-roll'):   # hits closing in on the day
            n_hits, span = 16, 2.0
            for i in range(n_hits):
                w = a - span * (1 - (i / n_hits) ** 0.6)
                g = 0.05 + 0.20 * i / n_hits
                if riser == 'snare-roll':
                    hiss(w, clap_n, 0.05, g)
                elif riser == 'ticks':
                    hiss(w, click_n, 0.01, g * 0.8)
                else:
                    thump(w, 90 + 6 * i, 40, 0.08, g * 1.4)
        elif riser == 'crescendo':                            # the strings swell (music)
            out = score
            for fr in chords[0]:
                add(a - 2.4, 2.4, lambda u, aa, b, fr=fr: 0.05 * sum(np.sin(2 * np.pi * n * fr * 2 * np.maximum(u, 0)) / n for n in range(1, 6))
                    * (np.clip(u, 0, 2.4) / 2.4) ** 2.5)
            out = fx
        else:                                                 # 'sweep': a rising tone through the air
            seg = (t > a - 2.0) & (t < a)
            u = (t[seg] - (a - 2.0)) / 2.0
            out[seg] += 0.08 * air[seg] * u ** 3 + 0.05 * np.sin(2 * np.pi * np.cumsum(200 + 2200 * u ** 2) / SR) * u ** 2
    if plan.up['drop'] and last:                            # one beat of silence before day 100 lands
        a = last[0]['t']
        seg = (t >= a - beat) & (t < a)
        fade = np.clip((t[seg] - (a - beat)) / 0.02, 0, 1)
        for buf in (score, fx):
            buf[seg] *= 1 - 0.94 * fade

    # ------------------------------------------------ the ending: every profile stops hard (the loop point)
    end = prof.get('end', 'stop')
    tail = max(0.0, plan.end - beat)
    if end == 'tapestop':                                    # the tape slows to a stop over the last beat
        i0 = int(tail * SR)
        for buf in (score, fx):
            seg = buf[i0:].copy()
            n = len(seg)
            if n > 10:
                u = np.arange(n) / n
                pos = np.cumsum(1 - u) / max(1e-9, np.sum(1 - u)) * n * 0.5
                buf[i0:] = np.interp(pos, np.arange(n), seg) * (1 - u ** 3)
    elif end in ('chord', 'ding', 'gong'):
        for buf in (score, fx):
            buf[int(tail * SR):] *= {'chord': 0.15, 'ding': 0.2, 'gong': 0.3}[end]
        if end == 'chord':                                   # the band stops, one big chord rings to the cut
            out = score
            for fr in chords[0]:
                tone(tail, fr, beat * 1.2, 0.09, 'saw', att=0.004, dec=0.6)
            out = fx
            thump(tail, 66, 40, 0.5, 0.4, bend=0.1)
        elif end == 'ding':
            tone(tail, 1318.5, beat * 1.2, 0.2, 'bell', att=0.001, dec=0.7)
        else:
            for fr, g, d in ((98, 0.22, 1.4), (145, 0.13, 1.1), (203, 0.09, 0.9)):
                tone(tail, fr, beat * 1.2, g, 'sine', att=0.006, dec=d)
    elif end == 'reverse':
        add(tail, beat, lambda u, aa, b: 0.22 * hat_n[aa:b] * (np.clip(u, 0, beat) / beat) ** 3)
    stop = np.linspace(1, 0, int(0.006 * SR))
    for buf in (score, fx):
        buf[-len(stop):] *= stop                              # the hard stop

    # Ambience under every shot, by place: air outside, a low body rumble inside, a quiet room on the
    # calendar and charts. Only in the no-music stem (the full mix keeps its old sound).
    outside, inside, room = noise_band(150, 2500), noise_band(40, 260), noise_band(100, 900)
    amb = np.zeros(N)
    for s in plan.shots:
        scene = s.get('scene', 'street')
        w = np.clip(np.minimum((t - s['t'] + 0.05) / 0.1, (s['t_end'] + 0.05 - t) / 0.1), 0, 1)
        if scene in ('street', 'feet', 'split', 'bike', 'swim', 'squat'):
            amb += 0.05 * outside * w
        elif scene in ('body3d', 'vessel', 'muscle', 'brain', 'xray'):
            amb += 0.09 * inside * (0.75 + 0.25 * np.sin(2 * np.pi * t / (beat * 2))) * w
        else:
            amb += 0.035 * room * w
    if plan.up['drop'] and last:
        a = last[0]['t']
        seg = (t >= a - beat) & (t < a)
        amb[seg] *= 0.2
    amb[-len(stop):] *= stop

    def write(where, x):
        x = x / (np.abs(x).max() * 1.05 + 1e-9)
        with wave.open(where, 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.repeat(x[:, None], 2, axis=1) * 32767).astype(np.int16).tobytes())

    write(path, score + fx)                                  # music + effects, as before
    folder = os.path.dirname(os.path.abspath(path))
    write(os.path.join(folder, 'music-stem.wav'), score)     # the music alone, never delivered
    write(os.path.join(folder, 'sfx.wav'), amb + fx)         # the delivered sound: ambience, foley, hard SFX


# ------------------------------------------------------------------ main
def kit_brief(brief, plan):
    """The shots as beats, so kit.py can write the .srt, the kit and the thumbnails."""
    beats = []
    for s in plan.shots:
        role = 'hook' if s['index'] == 0 else ('payoff' if s['index'] == len(plan.shots) - 1 else 'reveal')
        beats.append({'role': role, 'narration': s['text'].replace('/', ' ')})
    out = json.loads(json.dumps({k: v for k, v in brief.items() if k != 'habit'}))
    out['beats'] = beats
    return out


def jobs():
    """Worker processes for the frame pool (JOBS env, else every logical CPU)."""
    return max(1, int(os.environ.get('JOBS', os.cpu_count() or 2)))


def _music_track(brief, path):
    """Top-level so main() can synthesise the track in a second process while the frame
    pool is busy (the music is single-threaded numpy and took ~6 s of wall time on its own)."""
    music(Plan(brief), path, music_variant(brief))


def main(brief_path, work):
    brief = json.load(open(brief_path))
    plan = Plan(brief)
    frames_dir = os.path.join(work, 'frames')
    os.makedirs(frames_dir, exist_ok=True)
    for name in os.listdir(frames_dir):
        if name.startswith('frame-') and name.endswith('.png'):
            os.remove(os.path.join(frames_dir, name))
    count = int(round(plan.end * FPS))
    variant = music_variant(brief)
    # The soundtrack does not depend on the frames: synthesise it in a child process while the
    # pool renders, so its ~6 s run alongside the frames instead of after them.
    track = Process(target=_music_track, args=(brief, os.path.join(work, 'music.wav')))
    track.start()
    try:
        with Pool(jobs()) as pool:
            # chunksize 2: frames differ ~2x in cost (a split or a 3D plate is heavier than a
            # street shot), so hand them out in small batches and let idle workers pick up more.
            reports = pool.map(render_frame, [(brief, n, frames_dir) for n in range(count)], chunksize=2)
    finally:
        track.join()
    if track.exitcode != 0:
        raise SystemExit(f'music synthesis failed (exit {track.exitcode})')
    kb = kit_brief(brief, plan)
    for k, spec in enumerate(kb.get('publish', {}).get('thumbnails', [])):
        if spec.get('clean') and 'at' in spec:
            path = os.path.abspath(os.path.join(work, f'thumbsrc-{k + 1}.png'))
            render_frame((brief, 0, frames_dir, (float(spec['at']), path)))
            spec['frame'] = path
    issues = []
    text_px = min(r.get('textPx', 999) for r in reports)
    words_bottom = max(r.get('wordsBottom', 0) for r in reports)
    if words_bottom > 0.40:
        issues.append({'kind': 'overlap', 'text': f'big words reach {words_bottom:.2f}H: keep shots to 1-3 words'})
    for s in plan.shots:
        n = len(s['text'].replace('/', ' ').split())
        if n > 4:
            issues.append({'kind': 'words', 'text': f'shot {s["index"] + 1} "{s["text"]}" has {n} words: keep 1-4'})
        if s['dur'] > 1.8:
            issues.append({'kind': 'still', 'text': f'shot {s["index"] + 1} lasts {s["dur"]:.1f}s: cut within 1.8s'})
    first = plan.shots[0]
    timeline = {
        'look': 'kinetic', 'end': plan.end, 'bpm': plan.bpm,
        'music': {'source': 'original, made in code (tools/comic-history/habit.py)', 'variant': music_label(variant),
                  'sound': plan.sound['name']},
        'format': plan.format, 'layout': plan.layout,
        'beats': [s['t'] for s in plan.shots],
        'shots': [{k: s[k] for k in ('t', 't_end', 'text', 'tone', 'day', 'scene') if k in s} for s in plan.shots],
        'captions': [[s['t'], s['t_end'], s['text'].replace('/', ' ')] for s in plan.shots],
        'layout': {'issues': issues, 'smallestTextPx': min(text_px, 34),
                   'opening': {'hook': first['text'], 'hookTextPx': text_px}},
    }
    with open(os.path.join(work, 'timeline.json'), 'w') as fh:
        json.dump(timeline, fh, indent=1)
    with open(os.path.join(work, 'kit-brief.json'), 'w') as fh:
        json.dump(kb, fh, indent=1)
    print(json.dumps({'frames': count, 'seconds': round(plan.end, 3), 'shots': len(plan.shots), 'issues': issues}))


def preview_frames(brief):
    """The frame number (0-based) in the middle of each shot: one still per shot for the look check."""
    plan = Plan(brief)
    return [int(round((s['t'] + s['t_end']) / 2 * FPS)) for s in plan.shots]


def preview(brief_path, out_dir):
    """One finished frame (HUD and words included) from the middle of each shot,
    as OUT_DIR/shot-NN.png, for tools/review-look.mjs to check against each shot's "see".
    Rendered in parallel: the look check sits on the critical path before the full render."""
    brief = json.load(open(brief_path))
    os.makedirs(out_dir, exist_ok=True)
    numbers = preview_frames(brief)
    tasks = [(brief, n, out_dir) for n in numbers]
    if len(tasks) > 1:
        with Pool(min(jobs(), len(tasks))) as pool:
            pool.map(render_frame, tasks, chunksize=1)
    else:
        for task in tasks:
            render_frame(task)
    for k, n in enumerate(numbers):
        os.replace(os.path.join(out_dir, f'frame-{n + 1:05d}.png'), os.path.join(out_dir, f'shot-{k + 1:02d}.png'))
    print(json.dumps({'preview': out_dir, 'shots': len(numbers)}))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--frames':      # plate numbers to render for a preview
        print(','.join(str(n + 1) for n in preview_frames(json.load(open(sys.argv[2])))))
    elif len(sys.argv) == 4 and sys.argv[1] == '--preview':
        preview(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3:
        main(sys.argv[1], sys.argv[2])
    else:
        print(__doc__)
        sys.exit(1)
