#!/usr/bin/env python3
"""flatcast.py — flat 2D characters drawn in code for the history lane.

The owner's choice (Dec 18, "2D phẳng"): when a side or cast member has a
"puppet" but no part sheet (PUPPET_SHEETS, Gemini), draw one here instead of
leaving it out. Flat fills with one cel shade that match the flat map.

Dec 18, owner: "vẽ nhân vật đẹp hơn ... có nét với nhân vật ... thực tế trong câu
truyện". So a figure is dressed for its time and place: a period outfit (wig,
tricorne, shako, toga, mail ...) and, for a famous long-dead person, a figure
from figures.json that people know by dress, hair and hat (Louis XIV's wig and
red heels, Napoleon's bicorne, Lincoln's stovepipe hat and chin beard). Never a
portrait face, never a living or modern political person, no flags, no badges,
no symbols.

It writes the same rig a cut sheet gives (OUT_DIR/<key>/index.json and one PNG
per part with its pins), so puppet.py poses and moves it like any other puppet.

Brief: comic.sides.<k>.puppet (or comic.cast.<k>.puppet) = {"flat": {
    "figure": "napoleon"                 a person from figures.json (dress only)
    "outfit": "napoleonic"               a period preset (OUTFITS below)
    and any key to override either:
    "hat":  none|cap|hood|helmet|turban|fez|tricorne|bicorne|shako|wide-brim|crown|
            crest-helmet|kepi|top-hat|bowler|nasal-helmet|laurel|flatcap|bork|widow-crown|mitre|veil|mobcap
    "hair": short|wig-long|queue|long|bald|updo|fringe|curly   "hairColour": "#RRGGBB"
    "beard": none|full|goatee|mustache|curled|thin|chin|sideburns (true = full)
    "coat", "coat2" (lapels, cuffs, collar), "lapelColour" (lapels only), "vest", "trim", "skin", "hatColour",
    "plume", "capeColour", "legsColour", "stockings", "heel": "#RRGGBB"
    "coatLength": short|long|tunic|robe|dress     "collar": none|plain|cravat|ruff|golilla|high|lace|bow|kerchief
    "lapels": true|"plastron"   "epaulettes": true   "crossbelt": "one"|"x"   "sash": "#RRGGBB"
    "armour": cuirass|muscle|mail   "cape": true|"ermine"   "arms": sleeves|bare
    "cuffs": plain|wide|lace   "legs": trousers|breeches|boots|puttees|bare|hose   "feather": true}}
The coat keeps its side's map colour unless the figure or the brief names one, so
each side still reads at a glance. A puppet with no "flat" block gets a plain figure.
comic.characters = "flat" (the default from opuscraft.config.json for genre
history) turns this on; "none" keeps the old rule (no sheet, no puppet).

Usage: python3 tools/comic-history/flatcast.py BRIEF.json OUT_DIR [--skip KEY,...] [--sheet]
       --skip leaves out keys that already have a rig; --sheet also writes OUT_DIR/flatcast-sheet.png
       python3 tools/comic-history/flatcast.py --gallery OUT_DIR   every outfit and figure on one sheet
       python3 tools/comic-history/flatcast.py --check BRIEF.json  research check only (exit 1 if a look has no sources)

Research before drawing (owner, Dec 18): every look rests on web pages that were read. A figure
carries "sources" in figures.json, an outfit in outfit-sources.json, and any key a brief sets itself
needs puppet.flat.sources: [{"url": "https://...", "says": "what the page says"}]. Without them
flatcast refuses to draw (exit 3) and make-comic.sh stops.
"""
import json
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SIDES = {'A': (110, 147, 214), 'B': (93, 102, 114), 'C': (126, 143, 106), 'D': (168, 112, 88)}
INK = (30, 28, 36)
SKINS = [(232, 186, 150), (198, 146, 110), (160, 108, 78)]
TROUSERS = (58, 56, 70)
BOOTS = (36, 32, 40)
WHITE = (246, 242, 232)
GOLD = (222, 178, 74)
STEEL = (160, 166, 176)
BLACKHAT = (38, 34, 42)
K = 4                       # parts are drawn at K x and kept large: puppet.py scales them down
HEADS = ('calm', 'angry', 'happy', 'shocked', 'worried')

# Period presets. Colours left out follow the side; a figure or the brief can override any key.
OUTFITS = {
    'baroque-noble':    {'hair': 'wig-long', 'hat': 'wide-brim', 'feather': True, 'collar': 'cravat',
                         'coatLength': 'long', 'cuffs': 'lace', 'legs': 'breeches', 'belt': False,
                         'buttons': 'row', 'trim': GOLD, 'heel': (190, 48, 44)},
    'baroque-soldier':  {'hair': 'long', 'hat': 'wide-brim', 'beard': 'curled', 'collar': 'lace', 'vest': (196, 160, 110),
                         'coatLength': 'long', 'crossbelt': 'one', 'legs': 'boots', 'cuffs': 'wide'},
    'tricorne-soldier': {'hair': 'queue', 'hairColour': (232, 228, 220), 'hat': 'tricorne', 'collar': 'cravat',
                         'coatLength': 'long', 'lapels': True, 'vest': WHITE, 'crossbelt': 'x',
                         'legs': 'boots', 'cuffs': 'wide', 'belt': False, 'trim': WHITE},
    'napoleonic':       {'hair': 'short', 'hat': 'shako', 'collar': 'high', 'lapels': 'plastron',
                         'epaulettes': True, 'crossbelt': 'x', 'legs': 'boots', 'legsColour': WHITE,
                         'cuffs': 'wide', 'belt': False, 'coat2': (196, 54, 50), 'trim': GOLD},
    'kepi-soldier':     {'hair': 'short', 'beard': 'mustache', 'hat': 'kepi', 'collar': 'high',
                         'coatLength': 'long', 'buttons': 'row', 'legs': 'trousers', 'crossbelt': 'one'},
    'ww1':              {'hair': 'short', 'hat': 'helmet', 'collar': 'high', 'crossbelt': 'one',
                         'legs': 'puttees', 'buttons': 'row'},
    'roman':            {'hair': 'fringe', 'hat': 'crest-helmet', 'armour': 'mail', 'coatLength': 'tunic',
                         'cape': True, 'capeColour': (176, 44, 44), 'arms': 'bare', 'legs': 'bare',
                         'collar': 'none', 'buttons': 'none'},
    'medieval':         {'hair': 'short', 'hat': 'nasal-helmet', 'armour': 'mail', 'coatLength': 'tunic',
                         'legs': 'hose', 'collar': 'none', 'buttons': 'none'},
    'viking':           {'hair': 'long', 'beard': 'full', 'hat': 'nasal-helmet', 'coatLength': 'tunic',
                         'cape': True, 'legs': 'puttees', 'collar': 'none', 'buttons': 'none'},
    'king':             {'hair': 'long', 'beard': 'full', 'hat': 'crown', 'coatLength': 'robe',
                         'cape': 'ermine', 'collar': 'none', 'belt': False, 'buttons': 'row', 'trim': GOLD},
    'queen':            {'hair': 'updo', 'hat': 'crown', 'coatLength': 'dress', 'collar': 'lace',
                         'cape': 'ermine', 'belt': False, 'buttons': 'none', 'trim': GOLD},
    'lady-1800s':       {'hair': 'updo', 'hat': 'none', 'coatLength': 'dress', 'collar': 'lace',
                         'belt': False, 'buttons': 'none', 'cuffs': 'lace'},
    'civilian-1800s':   {'hair': 'short', 'beard': 'sideburns', 'hat': 'top-hat', 'collar': 'cravat',
                         'coatLength': 'long', 'vest': (120, 96, 70), 'lapels': True, 'belt': False,
                         'legs': 'trousers'},
    'gentleman-1900s':  {'hair': 'short', 'beard': 'mustache', 'hat': 'bowler', 'collar': 'bow',
                         'vest': (90, 86, 96), 'lapels': True, 'belt': False, 'legs': 'trousers'},
    'tudor':            {'hair': 'short', 'beard': 'full', 'hat': 'flatcap', 'feather': True, 'collar': 'plain',
                         'coatLength': 'tunic', 'buttons': 'row', 'legs': 'hose', 'trim': GOLD},
    'ottoman':          {'hair': 'short', 'beard': 'mustache', 'hat': 'bork', 'coatLength': 'robe',
                         'sash': (196, 160, 70), 'belt': False, 'collar': 'none', 'buttons': 'none'},
    'sailor':           {'hair': 'short', 'hat': 'cap', 'collar': 'kerchief', 'belt': True,
                         'buttons': 'none', 'legs': 'trousers', 'legsColour': WHITE},
    'arctic':           {'hat': 'hood', 'collar': 'none', 'buttons': 'none', 'belt': True, 'legs': 'boots'},
    'hessian-grenadier': {'hair': 'queue', 'hat': 'mitre', 'collar': 'cravat', 'coatLength': 'long',
                         'lapels': True, 'vest': (232, 210, 120), 'crossbelt': 'x', 'legs': 'boots', 'cuffs': 'wide',
                         'belt': False, 'trim': GOLD},
    'townsfolk-1518':   {'hair': 'short', 'hat': 'flatcap', 'collar': 'plain', 'coatLength': 'tunic',
                         'buttons': 'none', 'legs': 'hose', 'belt': True},
    'townswoman-1518':  {'hair': 'updo', 'hat': 'veil', 'coatLength': 'dress', 'collar': 'plain',
                         'buttons': 'none', 'belt': False},
    'clerk-1814':       {'hair': 'short', 'beard': 'sideburns', 'hat': 'none', 'collar': 'cravat', 'coatLength': 'long',
                         'vest': (206, 178, 124), 'lapels': True, 'belt': False, 'legs': 'boots', 'legsColour': (196, 176, 140)},
    'woman-1814':       {'hair': 'updo', 'hat': 'mobcap', 'coatLength': 'dress', 'collar': 'kerchief', 'buttons': 'none',
                         'belt': False},
    'monk-benedictine': {'hair': 'tonsure', 'hat': 'none', 'collar': 'none', 'buttons': 'none', 'coatLength': 'robe',
                         'coat': '#332e38', 'cowl': True, 'scapular': True, 'belt': False, 'legsColour': '#332e38'},
    'townsman-1666':    {'hair': 'long', 'hat': 'wide-brim', 'collar': 'band', 'coatLength': 'tunic', 'buttons': 'row',
                         'legs': 'breeches', 'legsColour': '#4a3d32', 'stockings': '#bcb09a'},
    'townswoman-1666':  {'hair': 'updo', 'hat': 'coif', 'coatLength': 'dress', 'collar': 'white-kerchief', 'buttons': 'none',
                         'belt': False, 'apron': True},
    'roman-civilian':   {'hair': 'short', 'hat': 'none', 'collar': 'none', 'buttons': 'none', 'coatLength': 'long', 'belt': False,
                         'coat': '#e9e2d0', 'drape': True, 'legs': 'bare'},
    'gaul':             {'hair': 'long', 'beard': 'mustache', 'hat': 'none', 'coatLength': 'tunic', 'collar': 'none',
                         'buttons': 'none', 'belt': True, 'legs': 'trousers', 'legsColour': (112, 96, 76),
                         'cape': True, 'capeColour': (96, 120, 84), 'check': True, 'torc': True},
    'gaul-warrior':     {'hair': 'long', 'beard': 'mustache', 'hat': 'gaul-helmet', 'armour': 'mail',
                         'coatLength': 'tunic', 'collar': 'none', 'buttons': 'none', 'legs': 'trousers',
                         'legsColour': (112, 96, 76), 'cape': True, 'capeColour': (96, 120, 84), 'check': True},
    'gaul-woman':       {'hair': 'long', 'hat': 'none', 'coatLength': 'dress', 'collar': 'plain', 'buttons': 'none',
                         'belt': False, 'cape': True, 'capeColour': (132, 108, 80), 'check': True},
}

HAT_COLOURS = {'turban': (244, 240, 230), 'helmet': (150, 154, 162), 'fez': (178, 52, 48),
               'tricorne': BLACKHAT, 'bicorne': BLACKHAT, 'shako': BLACKHAT, 'wide-brim': (44, 40, 48),
               'crown': GOLD, 'crest-helmet': STEEL, 'top-hat': BLACKHAT, 'bowler': BLACKHAT,
               'nasal-helmet': STEEL, 'laurel': (104, 146, 74), 'flatcap': BLACKHAT, 'bork': (244, 240, 230),
               'widow-crown': (226, 229, 236), 'mitre': GOLD, 'veil': WHITE,
               'gaul-helmet': (184, 140, 76), 'mobcap': WHITE, 'coif': WHITE}
# How far a hat's band sits below the crown pin, so it rests on the brow and not on top of the head.
HAT_DROP = {'tricorne': 12, 'bicorne': 16, 'shako': 14, 'wide-brim': 16, 'crown': 10, 'crest-helmet': 6,
            'kepi': 12, 'top-hat': 14, 'bowler': 14, 'nasal-helmet': 8, 'laurel': 16, 'flatcap': 12, 'bork': 12,
            'widow-crown': 18, 'mitre': 12, 'veil': 18, 'gaul-helmet': 8, 'mobcap': 20, 'coif': 14}
BEARD_NAMES = ('none', 'full', 'goatee', 'mustache', 'curled', 'thin', 'chin', 'sideburns')


def hexcol(v, default):
    if isinstance(v, str) and v.startswith('#') and len(v) == 7:
        return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
    if isinstance(v, (list, tuple)) and len(v) == 3:
        return tuple(int(x) for x in v)
    return default


def deeper(c, k=0.18):
    return tuple(int(x * (1 - k)) for x in c)


def lighter(c, k=0.25):
    return tuple(int(x + (255 - x) * k) for x in c)


def canvas(w, h):
    img = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def S(*v):
    return [x * K for x in v]


def outline_w():
    return 3 * K


def poly(d, pts, fill, w=3, outline=INK):
    """A filled polygon with a rounded ink outline (base units)."""
    d.polygon(S(*[c for p in pts for c in p]), fill=fill)
    if w:
        loop = list(pts) + [pts[0], pts[1]]
        d.line(S(*[c for p in loop for c in p]), fill=outline, width=w * K, joint='curve')


def bar(d, a, b, width, fill, edge=2):
    """A straight band from a to b (a belt, a strap), with an ink edge."""
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang) * width / 2, math.cos(ang) * width / 2
    poly(d, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], fill, edge)


def shade(img, band=7, inner=(3, 8)):
    """One cel shade: a darker band down the right edge of the silhouette and a faint
    light band just inside the left edge, so flat parts read as round at phone size."""
    a = img.split()[3].point(lambda v: 255 if v > 128 else 0)

    def moved(dx):
        m = Image.new('L', a.size, 0)
        m.paste(a, (dx * K, 0))
        return m
    dark = ImageChops.subtract(a, moved(-band))
    light = ImageChops.multiply(ImageChops.subtract(moved(inner[0]), moved(inner[1])), a)
    rgb = img.convert('RGB')
    alpha = img.split()[3]
    darker = Image.merge('RGBA', (*rgb.point(lambda v: int(v * 0.8)).split(), alpha))
    light_img = Image.merge('RGBA', (*rgb.point(lambda v: int(v + (255 - v) * 0.16)).split(), alpha))
    out = Image.composite(darker, img, dark)
    return Image.composite(light_img, out, light)


# ---------------------------------------------------------------- head
HCX, HCY, HR = 85, 88, 44      # head canvas 170 x 200


def hair_back(d, look):
    """Hair that hangs behind the face: drawn before it."""
    style, col = look['hair'], look['hair_col']
    cx, cy, r = HCX, HCY, HR
    if style == 'wig-long':                          # a full-bottomed wig: curls down to the chest
        for sx in (-1, 1):
            for i, y in enumerate(range(cy - 30, cy + 62, 13)):
                x = cx + sx * (r + 6 - abs(i - 2) * 1.5)
                d.ellipse(S(x - 19, y - 17, x + 19, y + 17), fill=col, outline=INK, width=2 * K)
        d.ellipse(S(cx - r - 12, cy - r - 10, cx + r + 12, cy + r - 6), fill=col, outline=INK, width=outline_w())
    elif style == 'long':
        d.rounded_rectangle(S(cx - r - 9, cy - 30, cx + r + 9, cy + r - 4), 20 * K, fill=col, outline=INK, width=outline_w())
        d.ellipse(S(cx - r - 6, cy - r - 6, cx + r + 6, cy + r - 10), fill=col, outline=INK, width=outline_w())
        for sx in (-1, 1):                           # a few strands so it reads as hair
            d.line(S(cx + sx * (r + 3), cy - 6, cx + sx * (r + 4), cy + r - 6), fill=deeper(col, 0.3), width=2 * K)
    elif style == 'updo':
        d.ellipse(S(cx - 22, cy - r - 30, cx + 22, cy - r + 8), fill=col, outline=INK, width=outline_w())
    elif style == 'curly':
        for a in range(200, 341, 28):
            x, y = cx + math.cos(math.radians(a)) * (r + 2), cy + math.sin(math.radians(a)) * (r + 2)
            d.ellipse(S(x - 14, y - 14, x + 14, y + 14), fill=col, outline=INK, width=2 * K)


def hair_front(d, look):
    """Hair over the brow: drawn after the face."""
    style, col = look['hair'], look['hair_col']
    cx, cy, r = HCX, HCY, HR
    if look['hat'] in ('hood', 'helmet', 'turban', 'fez', 'crest-helmet', 'nasal-helmet'):
        if style in ('wig-long', 'long', 'queue', 'curly'):     # the sides still show under the hat
            for sx in (-1, 1):
                d.chord(S(cx + sx * r - 12, cy - 16, cx + sx * r + 12, cy + 26), 90 - sx * 90, 270 - sx * 90, fill=col)
        return
    if style == 'bald':
        for sx in (-1, 1):
            d.chord(S(cx + sx * (r - 4) - 10, cy - 18, cx + sx * (r - 4) + 10, cy + 12), 0, 360, fill=col)
        return
    if style == 'fringe':                            # combed forward, a toothed edge on the brow
        d.chord(S(cx - r - 1, cy - r - 2, cx + r + 1, cy + r - 36), 180, 360, fill=col, outline=INK, width=outline_w())
        teeth = [(cx - r + 4, cy - 26)]
        for i in range(9):
            teeth.append((cx - r + 8 + i * (2 * r - 16) / 8, cy - 20 + (0 if i % 2 else 5)))
        teeth.append((cx + r - 4, cy - 26))
        poly(d, teeth, col, 0)
        return
    top = cy - r - (6 if style in ('wig-long', 'curly', 'updo') else 2)
    low = cy - 0.42 * r
    if style == 'tonsure':                           # a ring of hair round a shaved crown
        d.chord(S(cx - r - 3, cy - r - 2, cx + r + 3, 2 * low - cy + r + 2), 180, 360, fill=col, outline=INK, width=outline_w())
        d.ellipse(S(cx - 25, cy - r - 3, cx + 25, cy - r + 25), fill=look['skin'], outline=INK, width=2 * K)
        for sx in (-1, 1):
            x = cx + sx * (r - 4)
            d.rectangle(S(x - 5, low - 2, x + 5, cy + 6), fill=col)
        return
    d.chord(S(cx - r - 1, top, cx + r + 1, 2 * low - top), 180, 360, fill=col, outline=INK, width=outline_w())
    if style in ('wig-long', 'curly'):               # a row of curls along the hairline
        for i in range(5):
            x = cx - 30 + i * 15
            d.arc(S(x - 8, low - 10, x + 8, low + 6), 20, 200, fill=INK, width=2 * K)
    elif style in ('updo', 'long'):                  # a centre parting
        d.line(S(cx, top + 4, cx + 2, low - 2), fill=deeper(col, 0.35), width=3 * K)
    else:
        d.line(S(cx - 18, low - 4, cx + 10, top + 12), fill=deeper(col, 0.3), width=2 * K)
    if style == 'queue':                             # rolled side curls over the ears
        for sx in (-1, 1):
            for j in range(2):
                y = cy - 4 + j * 13
                x = cx + sx * (r - 1)
                d.rounded_rectangle(S(x - 11, y - 6, x + 11, y + 6), 6 * K, fill=col, outline=INK, width=2 * K)
    elif style == 'short':                           # sideburn
        for sx in (-1, 1):
            x = cx + sx * (r - 5)
            d.rectangle(S(x - 4, low - 2, x + 4, cy + 4), fill=col)


def beard_of(d, look):
    style, col = look['beard'], look['hair_col']
    cx, cy, r = HCX, HCY, HR
    my = cy + 24
    if style in ('full', 'chin'):
        pts = [(cx - r + 3, cy - 2), (cx - r + 8, cy + 26), (cx - 24, cy + r + 6), (cx, cy + r + 12),
               (cx + 24, cy + r + 6), (cx + r - 8, cy + 26), (cx + r - 3, cy - 2)]
        if style == 'chin':                          # a chin curtain: a band along the jaw, lip bare
            inner = [(cx + r - 12, cy + 4), (cx + 26, cy + 34), (cx, cy + r - 2), (cx - 26, cy + 34), (cx - r + 12, cy + 4)]
        else:
            inner = [(cx + r - 14, cy + 6), (cx + 14, my - 4), (cx, my - 8), (cx - 14, my - 4), (cx - r + 14, cy + 6)]
        poly(d, pts + inner, col, 2)
    elif style == 'sideburns':
        for sx in (-1, 1):
            poly(d, [(cx + sx * (r - 2), cy - 10), (cx + sx * (r - 1), cy + 22), (cx + sx * (r - 16), cy + 30),
                     (cx + sx * (r - 12), cy - 8)], col, 2)
    if style == 'goatee':
        poly(d, [(cx - 10, my + 10), (cx + 10, my + 10), (cx + 4, cy + r + 8), (cx - 4, cy + r + 8)], col, 2)
    if style in ('full', 'goatee', 'mustache'):
        for sx in (-1, 1):
            poly(d, [(cx, my - 6), (cx + sx * 20, my - 3), (cx + sx * 24, my + 4), (cx + sx * 8, my + 1)], col, 2)
    elif style == 'curled':                          # turned-up ends
        for sx in (-1, 1):
            d.line(S(cx, my - 3, cx + sx * 14, my - 2, cx + sx * 22, my - 10, cx + sx * 20, my - 16),
                   fill=col, width=4 * K, joint='curve')
        d.line(S(cx - 3, my + 10, cx, my + 16, cx + 3, my + 10), fill=col, width=4 * K)
    elif style == 'thin':
        for sx in (-1, 1):
            d.line(S(cx + sx * 3, my - 4, cx + sx * 15, my - 3), fill=col, width=3 * K)


def head(look, mood, blink=False, talk=False):
    """A round head with a face that reads on a phone: large eyes with a coloured iris and lids, thick brows,
    a shaped nose and a mouth that say the mood, a cel shade down one side, the hair and beard of the period.
    blink and talk give the extra frames puppet.py swaps in. Hats are their own part, except a hood."""
    img, d = canvas(170, 200)
    skin = look['skin']
    cx, cy, r = HCX, HCY, HR
    hat = look['hat']
    woman = look.get('coat_len') == 'dress'
    if hat == 'hood':                                    # a fur-lined parka hood around the face
        d.ellipse(S(cx - r - 14, cy - r - 16, cx + r + 14, cy + r + 10), fill=look['coat'], outline=INK, width=outline_w())
        d.ellipse(S(cx - r - 4, cy - r - 6, cx + r + 4, cy + r + 2), fill=(236, 228, 214), outline=INK, width=2 * K)
    else:
        hair_back(d, look)
        for sx in (-1, 1):                               # ears with an inner curl
            x = cx + sx * (r - 1)
            d.ellipse(S(x - 9, cy - 6, x + 9, cy + 17), fill=skin, outline=INK, width=2 * K)
            d.arc(S(x - 4 + sx * 2, cy - 1, x + 4 + sx * 2, cy + 11), 90 - sx * 90, 270 - sx * 90, fill=deeper(skin, 0.35), width=2 * K)
    d.ellipse(S(cx - r, cy - r, cx + r, cy + r), fill=skin, outline=INK, width=outline_w())
    shade_col = deeper(skin, 0.13)                       # a crescent of shade on the far cheek and under the hair
    outer = [(cx + math.cos(math.radians(t)) * (r - 3), cy + math.sin(math.radians(t)) * (r - 3)) for t in range(-58, 101, 8)]
    inner = [(cx - 4 + math.cos(math.radians(t)) * (r - 6), cy - 5 + math.sin(math.radians(t)) * (r - 5)) for t in range(96, -55, -8)]
    d.polygon(S(*[c for p in outer + inner for c in p]), fill=shade_col)
    if hat != 'hood':
        hair_front(d, look)
    beard_of(d, look)
    ey = cy + 3
    iris = look.get('iris') or ((74, 108, 150) if sum(skin) > 520 else (92, 62, 40))
    brow = look['hair_col'] if look['hair'] not in ('wig-long', 'queue') else deeper(look['hair_col'], 0.5)
    if look['hair_col'][0] > 200:
        brow = (110, 96, 84)
    for sx in (-1, 1):
        x = cx + sx * 17
        w, h = {'shocked': (11.5, 13.5), 'worried': (10, 11.5), 'angry': (10, 9.5)}.get(mood, (10, 11))
        if blink:
            d.arc(S(x - w, ey - 7, x + w, ey + 5), 20, 160, fill=INK, width=4 * K)
        elif mood == 'happy':                            # smiling eyes
            d.arc(S(x - 10, ey - 5, x + 10, ey + 12), 200, 340, fill=INK, width=5 * K)
        else:
            d.ellipse(S(x - w, ey - h, x + w, ey + h), fill=(255, 253, 248), outline=INK, width=2 * K)
            ir = 4.6 if mood == 'shocked' else 6.6
            px, py = x + 1.5, ey + (0 if mood == 'shocked' else 1.5)
            d.ellipse(S(px - ir, py - ir, px + ir, py + ir), fill=iris, outline=deeper(iris, 0.4), width=K)
            pr = ir * 0.56
            d.ellipse(S(px - pr, py - pr, px + pr, py + pr), fill=INK)
            d.ellipse(S(px - 4.2, py - 5, px - 0.6, py - 1.4), fill=(255, 255, 255))
            d.ellipse(S(px + 1.4, py + 1.6, px + 3.4, py + 3.6), fill=(255, 255, 255))
            d.arc(S(x - w - 0.5, ey - h - 0.5, x + w + 0.5, ey + h + 0.5), 195, 345, fill=INK, width=4 * K)   # upper lid
            if woman:
                for k, (ox, oy) in enumerate(((w - 1, -h * 0.55), (w + 1, -h * 0.25))):
                    d.line(S(x + sx * ox, ey + oy, x + sx * (ox + 6), ey + oy - 3), fill=INK, width=2 * K)
            if mood == 'angry':                          # a lid cut across the top
                d.polygon(S(x - w - 2, ey - h - 3, x + w + 2, ey - h - 3, x + w + 2, ey - h + 3 + (7 if sx < 0 else 0),
                            x - w - 2, ey - h + 3 + (7 if sx > 0 else 0)), fill=skin)
                d.line(S(x - w, ey - h + 3 + (7 if sx > 0 else 0), x + w, ey - h + 3 + (7 if sx < 0 else 0)), fill=INK, width=3 * K)
        bw = 3 * K if woman else 6 * K
        if mood == 'angry':
            d.line(S(x - 12 * sx, ey - 10, x + 11 * sx, ey - 22), fill=brow, width=bw + K)   # inner ends down
        elif mood == 'worried':
            d.line(S(x - 11 * sx, ey - 22, x + 11 * sx, ey - 15), fill=brow, width=bw, joint='curve')   # inner ends up
        elif mood == 'shocked':
            d.arc(S(x - 11, ey - 29, x + 11, ey - 14), 200, 340, fill=brow, width=bw)
        elif mood == 'happy':
            d.arc(S(x - 11, ey - 24, x + 11, ey - 10), 200, 340, fill=brow, width=bw)
        else:
            d.arc(S(x - 12, ey - 19, x + 12, ey - 7), 215, 325, fill=brow, width=bw)
    d.line(S(cx + 2, ey + 4, cx + 7, ey + 14, cx + 1, ey + 16), fill=deeper(skin, 0.42), width=3 * K, joint='curve')   # nose
    if look.get('old'):                                  # lines of age by the mouth and under the eyes
        for sx in (-1, 1):
            d.arc(S(cx + sx * 17 - 9, ey + 6, cx + sx * 17 + 9, ey + 17), 30, 150, fill=deeper(skin, 0.3), width=K)
            d.line(S(cx + sx * 14, ey + 14, cx + sx * 19, ey + 25), fill=deeper(skin, 0.3), width=2 * K)
    my = cy + 25
    beard_full = look['beard'] == 'full'
    mouth_ink = INK if not beard_full else (250, 240, 230)
    lip = (178, 86, 82) if woman else (140, 74, 66)
    red, teeth, tongue = (120, 40, 44), (252, 248, 240), (214, 112, 112)
    if talk:
        o = 10 if mood in ('shocked', 'angry') else 8
        d.ellipse(S(cx - 9, my - 3, cx + 9, my + o + 2), fill=red, outline=mouth_ink, width=3 * K)
        d.chord(S(cx - 6, my + 3, cx + 6, my + o + 2), 0, 180, fill=tongue)
    elif mood == 'happy':
        d.chord(S(cx - 17, my - 12, cx + 17, my + 14), 0, 180, fill=red, outline=mouth_ink, width=3 * K)
        d.rectangle(S(cx - 13, my + 2, cx + 13, my + 5), fill=teeth)
        d.chord(S(cx - 10, my + 6, cx + 10, my + 16), 180, 360, fill=tongue)
    elif mood == 'shocked':
        d.ellipse(S(cx - 10, my - 4, cx + 10, my + 17), fill=red, outline=mouth_ink, width=3 * K)
        d.chord(S(cx - 7, my - 2, cx + 7, my + 6), 180, 360, fill=teeth)
    elif mood == 'angry':
        d.chord(S(cx - 14, my - 1, cx + 14, my + 16), 180, 360, fill=teeth, outline=mouth_ink, width=3 * K)
        d.line(S(cx - 13, my + 7.5, cx + 13, my + 7.5), fill=mouth_ink, width=2 * K)
    elif mood == 'worried':
        d.line(S(cx - 11, my + 8, cx - 5, my + 3, cx + 1, my + 6, cx + 11, my + 3), fill=mouth_ink, width=3 * K, joint='curve')
    else:
        d.arc(S(cx - 12, my - 8, cx + 12, my + 7), 25, 155, fill=mouth_ink, width=4 * K)
        d.arc(S(cx - 6, my + 5, cx + 6, my + 12), 20, 160, fill=lip, width=2 * K)
    if not beard_full and look['beard'] != 'chin':      # cheeks: a soft blush that reads at phone size
        for sx in (-1, 1):
            x = cx + sx * 30
            d.ellipse(S(x - 8, my - 11, x + 8, my - 2), fill=lighter((214, 104, 92), 0.28))
            for k in range(3):
                d.line(S(x - 5 + k * 5, my - 4, x - 2 + k * 5, my - 9), fill=(206, 110, 100), width=K)
    crown_y = cy - r - 12 if hat == 'hood' else cy - r
    pins = {'neck': [cx * K, (cy + r - 2) * K], 'crown': [cx * K, (crown_y + 0.14 * 2 * r) * K]}
    return img, pins


def hat_part(look):
    """A hat as its own part. Its base pin sits on the head's crown pin, which is 12 units
    under the top of the head; the head is 88 wide."""
    hat = look['hat']
    if hat in ('none', 'hood', None):
        return None
    col = look['hat_col']
    trim = look['trim']
    img, d = canvas(200, 170)
    cx, hy = 100, 110                                    # hy: where the base pin goes
    if hat == 'coif':                                    # a close white cap tied under the ears
        d.chord(S(cx - 50, hy - 20, cx + 50, hy + 66), 180, 360, fill=col, outline=INK, width=outline_w())
        for sx in (-1, 1):
            poly(d, [(cx + sx * 50, hy + 20), (cx + sx * 36, hy + 22), (cx + sx * 40, hy + 66), (cx + sx * 50, hy + 56)], col, 2)
        d.arc(S(cx - 42, hy - 8, cx + 42, hy + 54), 200, 340, fill=deeper(col, 0.18), width=2 * K)
    elif hat == 'turban':                                # a wrapped turban with a small top
        d.ellipse(S(cx - 54, hy - 48, cx + 54, hy + 16), fill=col, outline=INK, width=outline_w())
        for k in range(3):
            d.arc(S(cx - 50, hy - 42 + k * 12, cx + 50, hy + 4 + k * 6), 200, 340, fill=deeper(col, 0.2), width=3 * K)
        d.ellipse(S(cx - 12, hy - 60, cx + 12, hy - 36), fill=look['coat'], outline=INK, width=2 * K)
    elif hat == 'helmet':                                # a plain round helmet with a brim
        d.chord(S(cx - 48, hy - 52, cx + 48, hy + 44), 180, 360, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 58, hy - 8, cx + 58, hy + 2), 4 * K, fill=deeper(col, 0.15), outline=INK, width=2 * K)
    elif hat == 'fez':
        poly(d, [(cx - 30, hy + 6), (cx + 30, hy + 6), (cx + 22, hy - 46), (cx - 22, hy - 46)], col)
        d.line(S(cx, hy - 46, cx + 20, hy - 28), fill=INK, width=3 * K)
    elif hat == 'cap':
        d.chord(S(cx - 46, hy - 40, cx + 46, hy + 44), 180, 360, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx + 10, hy - 6, cx + 70, hy + 4), 4 * K, fill=deeper(col, 0.2), outline=INK, width=2 * K)
    elif hat == 'tricorne':                              # three corners: two up at the sides, one at the front
        pts = [(cx - 68, hy - 10), (cx - 46, hy - 40), (cx, hy - 50), (cx + 46, hy - 40), (cx + 68, hy - 10),
               (cx + 32, hy + 4), (cx, hy + 14), (cx - 32, hy + 4)]
        poly(d, pts, col)
        d.line(S(cx - 62, hy - 12, cx - 32, hy + 0, cx, hy + 9, cx + 32, hy + 0, cx + 62, hy - 12),
               fill=trim, width=4 * K, joint='curve')
    elif hat == 'bicorne':                               # worn side to side, a half moon
        d.chord(S(cx - 82, hy - 62, cx + 82, hy + 22), 180, 360, fill=col, outline=INK, width=outline_w())
        d.arc(S(cx - 74, hy - 54, cx + 74, hy + 14), 190, 350, fill=deeper(col, 0.4), width=3 * K)
        d.ellipse(S(cx + 26, hy - 38, cx + 42, hy - 22), fill=trim, outline=INK, width=2 * K)
    elif hat == 'shako':                                 # a tall flat-topped cylinder with a peak and a pompom
        poly(d, [(cx - 34, hy + 4), (cx + 34, hy + 4), (cx + 40, hy - 62), (cx - 40, hy - 62)], col)
        d.ellipse(S(cx - 40, hy - 70, cx + 40, hy - 54), fill=deeper(col, 0.2), outline=INK, width=2 * K)
        d.rectangle(S(cx - 38, hy - 52, cx + 38, hy - 46), fill=trim)
        d.chord(S(cx - 38, hy - 6, cx + 38, hy + 16), 0, 180, fill=deeper(col, 0.3), outline=INK, width=2 * K)
        d.ellipse(S(cx - 9, hy - 92, cx + 9, hy - 64), fill=look['plume'], outline=INK, width=2 * K)
    elif hat == 'wide-brim':                             # a cavalier hat with a plume
        d.ellipse(S(cx - 74, hy - 14, cx + 74, hy + 12), fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 34, hy - 48, cx + 34, hy + 2), 14 * K, fill=col, outline=INK, width=outline_w())
        d.rectangle(S(cx - 33, hy - 12, cx + 33, hy - 4), fill=trim)
        d.arc(S(cx - 74, hy - 14, cx + 74, hy + 12), 10, 170, fill=deeper(col, 0.45), width=3 * K)
        if look['feather']:
            for i in range(6):                           # a curling plume over the crown
                t = i / 5
                x = cx - 30 + 90 * t
                y = hy - 44 - 26 * math.sin(math.pi * t * 0.9)
                d.ellipse(S(x - 15, y - 11, x + 15, y + 11), fill=look['plume'], outline=INK, width=2 * K)
    elif hat == 'crown':                                 # a gold band with points and balls, no crosses
        pts = [(cx - 38, hy + 6), (cx - 38, hy - 34)]
        for i in range(4):
            x = cx - 38 + i * 19
            pts += [(x + 9.5, hy - 14), (x + 19, hy - 34)]
        pts += [(cx + 38, hy + 6)]
        poly(d, pts, col)
        for i in range(5):
            x = cx - 38 + i * 19
            d.ellipse(S(x - 5, hy - 42, x + 5, hy - 32), fill=lighter(col, 0.4), outline=INK, width=2 * K)
        d.rectangle(S(cx - 38, hy - 6, cx + 38, hy + 6), fill=deeper(col, 0.15), outline=INK, width=2 * K)
        for x, c in ((cx - 20, (190, 40, 50)), (cx, (50, 90, 180)), (cx + 20, (190, 40, 50))):
            d.ellipse(S(x - 4, hy - 4, x + 4, hy + 4), fill=c)
    elif hat == 'crest-helmet':                          # a Roman helmet: a dome, cheek guards, a red crest
        crest = look['plume'] if look['plume'] != WHITE else (184, 46, 44)
        d.chord(S(cx - 46, hy - 72, cx + 46, hy - 32), 180, 360, fill=crest, outline=INK, width=outline_w())
        for i in range(-4, 5):
            d.line(S(cx + i * 9, hy - 52, cx + i * 10, hy - 66), fill=deeper(crest, 0.3), width=2 * K)
        d.chord(S(cx - 46, hy - 50, cx + 46, hy + 46), 180, 360, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 50, hy - 6, cx + 50, hy + 4), 4 * K, fill=deeper(col, 0.2), outline=INK, width=2 * K)
        for sx in (-1, 1):
            poly(d, [(cx + sx * 48, hy), (cx + sx * 36, hy), (cx + sx * 34, hy + 40), (cx + sx * 46, hy + 34)], col, 2)
    elif hat == 'kepi':
        poly(d, [(cx - 34, hy + 4), (cx + 34, hy + 4), (cx + 26, hy - 40), (cx - 30, hy - 46)], col)
        d.ellipse(S(cx - 30, hy - 52, cx + 26, hy - 36), fill=deeper(col, 0.2), outline=INK, width=2 * K)
        d.rectangle(S(cx - 34, hy - 8, cx + 34, hy - 1), fill=trim)
        d.chord(S(cx - 34, hy - 4, cx + 34, hy + 16), 0, 180, fill=BLACKHAT, outline=INK, width=2 * K)
    elif hat == 'top-hat':                               # a tall stovepipe
        d.ellipse(S(cx - 52, hy - 8, cx + 52, hy + 10), fill=col, outline=INK, width=outline_w())
        poly(d, [(cx - 34, hy + 2), (cx + 34, hy + 2), (cx + 36, hy - 84), (cx - 36, hy - 84)], col)
        d.ellipse(S(cx - 36, hy - 90, cx + 36, hy - 78), fill=deeper(col, 0.3), outline=INK, width=2 * K)
        d.rectangle(S(cx - 34, hy - 16, cx + 34, hy - 6), fill=lighter(col, 0.12))
    elif hat == 'bowler':
        d.ellipse(S(cx - 50, hy - 6, cx + 50, hy + 10), fill=col, outline=INK, width=outline_w())
        d.chord(S(cx - 36, hy - 50, cx + 36, hy + 20), 180, 360, fill=col, outline=INK, width=outline_w())
        d.rectangle(S(cx - 35, hy - 12, cx + 35, hy - 6), fill=lighter(col, 0.12))
    elif hat == 'nasal-helmet':                          # a cone with a bar down the nose (no horns)
        poly(d, [(cx - 44, hy + 4), (cx - 40, hy - 26), (cx, hy - 56), (cx + 40, hy - 26), (cx + 44, hy + 4)], col)
        d.rectangle(S(cx - 46, hy - 4, cx + 46, hy + 6), fill=deeper(col, 0.2), outline=INK, width=2 * K)
        d.line(S(cx, hy - 52, cx, hy - 6), fill=deeper(col, 0.25), width=3 * K)
        d.rounded_rectangle(S(cx - 5, hy + 2, cx + 5, hy + 46), 3 * K, fill=col, outline=INK, width=2 * K)
    elif hat == 'gaul-helmet':                           # a pointed bronze bowl with a knob and cheek pieces (no horns)
        poly(d, [(cx - 46, hy + 4), (cx - 44, hy - 20), (cx - 24, hy - 46), (cx, hy - 62), (cx + 24, hy - 46),
                 (cx + 44, hy - 20), (cx + 46, hy + 4)], col)
        d.ellipse(S(cx - 7, hy - 74, cx + 7, hy - 58), fill=lighter(col, 0.25), outline=INK, width=2 * K)
        d.rounded_rectangle(S(cx - 50, hy - 6, cx + 50, hy + 5), 4 * K, fill=deeper(col, 0.2), outline=INK, width=2 * K)
        for sx in (-1, 1):
            poly(d, [(cx + sx * 48, hy), (cx + sx * 34, hy), (cx + sx * 34, hy + 36), (cx + sx * 46, hy + 28)], col, 2)
    elif hat == 'laurel':                                # a wreath round the brow, leaves pointing to the front
        for sx in (-1, 1):
            for i in range(6):
                t = i / 5
                x = cx + sx * (46 - 38 * t)
                y = hy + 8 - 12 * t
                for up in (-1, 1):
                    lx, ly = x - sx * 4, y + up * 6
                    d.ellipse(S(lx - 8, ly - 4, lx + 8, ly + 4), fill=col, outline=INK, width=2 * K)
    elif hat == 'flatcap':                               # a Tudor bonnet, a little to one side
        d.ellipse(S(cx - 60, hy - 30, cx + 52, hy + 6), fill=col, outline=INK, width=outline_w())
        d.ellipse(S(cx - 40, hy - 26, cx + 34, hy - 4), fill=lighter(col, 0.08))
        if look['feather']:
            d.ellipse(S(cx + 20, hy - 44, cx + 66, hy - 24), fill=look['plume'], outline=INK, width=2 * K)
    elif hat == 'bork':                                  # a janissary's tall white felt cap folding down the back
        poly(d, [(cx - 30, hy + 6), (cx + 30, hy + 6), (cx + 26, hy - 70), (cx - 22, hy - 76)], col)
        poly(d, [(cx - 22, hy - 76), (cx - 56, hy - 40), (cx - 62, hy + 10), (cx - 40, hy + 8), (cx - 26, hy - 30)],
             deeper(col, 0.08))
        d.rectangle(S(cx - 32, hy - 8, cx + 32, hy + 6), fill=trim, outline=INK, width=2 * K)
        poly(d, [(cx - 6, hy - 6), (cx + 6, hy - 6), (cx + 4, hy - 40), (cx - 4, hy - 40)], trim, 2)   # spoon holder
    elif hat == 'mitre':                                 # a Hessian mitre cap: cloth body, brass front plate in a point (no emblem drawn)
        poly(d, [(cx - 36, hy + 6), (cx + 36, hy + 6), (cx + 26, hy - 50), (cx, hy - 96), (cx - 26, hy - 50)],
             look['coat'])                               # cloth back in the side's colour
        poly(d, [(cx - 32, hy + 4), (cx + 32, hy + 4), (cx + 22, hy - 48), (cx, hy - 90), (cx - 22, hy - 48)], col)
        d.rectangle(S(cx - 36, hy - 8, cx + 36, hy + 6), fill=deeper(col, 0.25), outline=INK, width=2 * K)
        d.ellipse(S(cx - 12, hy - 46, cx + 12, hy - 22), fill=lighter(col, 0.35), outline=INK, width=2 * K)
    elif hat == 'veil':                                  # a linen veil over a padded roll cap, tied at the nape
        d.chord(S(cx - 54, hy - 50, cx + 54, hy + 34), 180, 360, fill=col, outline=INK, width=outline_w())
        d.arc(S(cx - 46, hy - 42, cx + 46, hy + 26), 200, 340, fill=deeper(col, 0.12), width=3 * K)
        for sx in (-1, 1):                               # the veil falls past the ears to the nape
            poly(d, [(cx + sx * 54, hy - 10), (cx + sx * 40, hy - 10), (cx + sx * 42, hy + 60), (cx + sx * 60, hy + 54)],
                 col, 2)
    elif hat == 'mobcap':                                # a gathered linen day cap with a frilled edge and a ribbon
        d.chord(S(cx - 54, hy - 62, cx + 54, hy + 34), 180, 360, fill=col, outline=INK, width=outline_w())
        for i in range(-5, 6):
            x, yy = cx + i * 11, hy - 8 + abs(i) * 2.2
            d.ellipse(S(x - 8, yy - 7, x + 8, yy + 7), fill=col, outline=INK, width=2 * K)
        d.rounded_rectangle(S(cx - 46, hy - 24, cx + 46, hy - 15), 4 * K, fill=look['coat'], outline=INK, width=2 * K)
    elif hat == 'widow-crown':                           # a white widow's cap with a small diamond crown on top
        d.chord(S(cx - 50, hy - 46, cx + 50, hy + 30), 180, 360, fill=WHITE, outline=INK, width=outline_w())
        for sx in (-1, 1):                               # lappets falling behind the ears
            poly(d, [(cx + sx * 50, hy - 8), (cx + sx * 40, hy - 8), (cx + sx * 44, hy + 52), (cx + sx * 56, hy + 48)],
                 WHITE, 2)
        pts = [(cx - 18, hy - 30), (cx - 18, hy - 50), (cx - 9, hy - 40), (cx, hy - 58), (cx + 9, hy - 40),
               (cx + 18, hy - 50), (cx + 18, hy - 30)]
        poly(d, pts, col)
        for x in (cx - 18, cx, cx + 18):
            d.ellipse(S(x - 4, hy - 62 + (8 if x != cx else 0), x + 4, hy - 54 + (8 if x != cx else 0)),
                      fill=lighter(col, 0.6), outline=INK, width=K)
    else:
        return None
    return img, {'base': [cx * K, (hy - HAT_DROP.get(hat, 0)) * K]}


# ---------------------------------------------------------------- body
TCX = 90                        # torso canvas 180 x 300; hips at 150, feet at about 264


def collar_of(d, look):
    cx, kind = TCX, look['collar']
    if kind == 'cravat':                                 # a white falling cravat with lace
        poly(d, [(cx - 11, 20), (cx + 11, 20), (cx + 9, 54), (cx, 60), (cx - 9, 54)], WHITE, 2)
        for y in (36, 46):
            d.line(S(cx - 7, y, cx + 7, y), fill=(200, 196, 186), width=2 * K)
    elif kind == 'ruff':
        d.ellipse(S(cx - 34, 6, cx + 34, 36), fill=WHITE, outline=INK, width=2 * K)
        for a in range(0, 360, 30):
            x, y = cx + math.cos(math.radians(a)) * 26, 21 + math.sin(math.radians(a)) * 11
            d.line(S(cx, 21, x, y), fill=(206, 200, 190), width=2 * K)
    elif kind == 'golilla':                              # a flat stiff Spanish collar
        d.rounded_rectangle(S(cx - 36, 18, cx + 36, 36), 4 * K, fill=WHITE, outline=INK, width=2 * K)
    elif kind == 'high':                                 # a stand collar in the facing colour
        d.rounded_rectangle(S(cx - 24, 12, cx + 24, 30), 5 * K, fill=look['coat2'], outline=INK, width=2 * K)
    elif kind == 'lace':
        for i in range(-3, 4):
            d.ellipse(S(cx + i * 9 - 7, 18, cx + i * 9 + 7, 34), fill=WHITE, outline=INK, width=K)
    elif kind == 'bow':
        d.polygon(S(cx - 16, 22, cx - 16, 36, cx, 29), fill=INK)
        d.polygon(S(cx + 16, 22, cx + 16, 36, cx, 29), fill=INK)
    elif kind == 'kerchief':
        poly(d, [(cx - 22, 20), (cx + 22, 20), (cx, 50)], (36, 36, 48), 2)
    elif kind == 'plain':
        poly(d, [(cx - 18, 18), (cx + 18, 18), (cx, 40)], lighter(look['coat'], 0.35), 2)
    elif kind == 'band':                                 # a falling band: a flat white linen collar
        for sx in (-1, 1):
            poly(d, [(cx, 16), (cx + sx * 30, 20), (cx + sx * 26, 48), (cx + sx * 2, 40)], WHITE, 2)
    elif kind == 'white-kerchief':                       # a white neckcloth over the shoulders
        poly(d, [(cx - 34, 20), (cx + 34, 20), (cx + 8, 58), (cx, 64), (cx - 8, 58)], WHITE, 2)


def torso(look):
    """A coat cut for its period: lapels, a waistcoat, a cravat or ruff, belts and sashes,
    armour, a cape behind; a long coat, tunic, robe or dress hangs below the hips."""
    img, d = canvas(180, 300)
    cx = TCX
    coat, coat2, trim = look['coat'], look['coat2'], look['trim']
    length = look['coat_len']
    if look['cape']:
        cape = (236, 232, 224) if look['cape'] == 'ermine' else look['cape_col']
        bottom = 258 if length in ('robe', 'dress') or look['cape'] == 'ermine' else 196
        poly(d, [(cx - 50, 22), (cx + 50, 22), (cx + 64, bottom), (cx - 64, bottom)], cape)
        if look.get('check') and look['cape'] != 'ermine':       # a checked wool cloak
            for x in range(-52, 60, 18):
                d.line(S(cx + x * 0.8, 24, cx + x, bottom - 3), fill=lighter(cape, 0.28), width=4 * K)
            for y in range(48, bottom - 6, 26):
                d.line(S(cx - 50 - (y - 22) * 14 / (bottom - 22) + 3, y, cx + 50 + (y - 22) * 14 / (bottom - 22) - 3, y),
                       fill=deeper(cape, 0.3), width=4 * K)
        if look['cape'] == 'ermine':
            for y in range(46, bottom - 6, 24):
                for x in range(-54, 56, 22):
                    xx = cx + x + (11 if (y // 24) % 2 else 0)
                    if abs(xx - cx) < 50 + (y - 22) * 14 / (bottom - 22):
                        d.polygon(S(xx - 2, y - 4, xx + 2, y - 4, xx, y + 4), fill=INK)
    # below the waist
    if length == 'dress':
        left = [(cx - 36 - 46 * (i / 8) ** 1.3, 116 + 144 * i / 8) for i in range(9)]
        right = [(2 * cx - x, y) for x, y in reversed(left)]
        poly(d, left + right, coat)
        for x in (-40, -14, 14, 40):
            d.line(S(cx + x * 0.4, 130, cx + x, 252), fill=deeper(coat, 0.18), width=3 * K)
        d.rectangle(S(cx - 80, 246, cx + 80, 254), fill=trim)
    elif length in ('long', 'tunic', 'robe'):
        hem = {'long': 214, 'tunic': 196, 'robe': 258}[length]
        flare = {'long': 60, 'tunic': 54, 'robe': 64}[length]
        poly(d, [(cx - 46, 130), (cx + 46, 130), (cx + flare, hem), (cx - flare, hem)], coat)
        if length == 'long':                             # open at the front: the breeches show
            poly(d, [(cx, 150), (cx + 12, hem), (cx - 12, hem)], look['legs_col'], 2)
            d.line(S(cx - flare + 4, hem - 6, cx - 12, hem - 6), fill=trim, width=3 * K)
            d.line(S(cx + 12, hem - 6, cx + flare - 4, hem - 6), fill=trim, width=3 * K)
        else:
            d.rectangle(S(cx - flare + 4, hem - 10, cx + flare - 4, hem - 3), fill=trim if length == 'robe' else deeper(coat, 0.25))
            if look['armour'] == 'muscle':               # leather strips under a Roman cuirass
                for x in range(-44, 45, 11):
                    d.rounded_rectangle(S(cx + x - 5, 132, cx + x + 5, 170), 2 * K, fill=(150, 100, 60), outline=INK, width=K)
    # the coat body
    narrow = 6 if length == 'dress' else 0
    d.rounded_rectangle(S(cx - 46 + narrow, 18, cx + 46 - narrow, 158 if length != 'dress' else 132),
                        26 * K, fill=coat, outline=INK, width=outline_w())
    armour = look['armour']
    if armour == 'mail':                                 # rings of mail
        d.rounded_rectangle(S(cx - 44, 20, cx + 44, 156), 24 * K, fill=STEEL, outline=INK, width=outline_w())
        for y in range(30, 150, 9):
            off = 5 if (y // 9) % 2 else 0
            for x in range(-38, 34, 10):
                d.arc(S(cx + x - 5 + off, y - 4, cx + x + 5 + off, y + 4), 0, 180, fill=deeper(STEEL, 0.35), width=K)
    elif armour in ('cuirass', 'muscle'):
        metal = (196, 158, 92) if armour == 'muscle' else STEEL
        d.rounded_rectangle(S(cx - 42, 24, cx + 42, 124), 20 * K, fill=metal, outline=INK, width=outline_w())
        if armour == 'muscle':
            for sx in (-1, 1):
                d.arc(S(cx + sx * 20 - 18, 36, cx + sx * 20 + 18, 70), 20, 160, fill=deeper(metal, 0.35), width=3 * K)
            for y in (84, 100):
                d.line(S(cx - 12, y, cx + 12, y), fill=deeper(metal, 0.35), width=2 * K)
            d.line(S(cx, 74, cx, 116), fill=deeper(metal, 0.35), width=2 * K)
        else:
            d.line(S(cx, 30, cx, 118), fill=lighter(metal, 0.4), width=3 * K)
    vest = look['vest']
    if vest and not armour:
        low = 150 if length != 'dress' else 128
        d.rectangle(S(cx - 14, 24, cx + 14, low), fill=vest)
        d.line(S(cx - 14, 24, cx - 14, low), fill=INK, width=2 * K)
        d.line(S(cx + 14, 24, cx + 14, low), fill=INK, width=2 * K)
    lapels = look['lapels']
    if lapels and not armour:
        for sx in (-1, 1):
            if lapels == 'plastron':                     # a coloured front panel with two rows of buttons
                poly(d, [(cx + sx * 4, 26), (cx + sx * 24, 28), (cx + sx * 22, 104), (cx + sx * 4, 106)], coat2, 2)
                for y in (40, 58, 76, 94):
                    d.ellipse(S(cx + sx * 16 - 3, y - 3, cx + sx * 16 + 3, y + 3), fill=trim, outline=INK, width=K)
            else:
                poly(d, [(cx + sx * 14, 22), (cx + sx * 30, 28), (cx + sx * 22, 92), (cx + sx * 14, 104)],
                     look.get('lapel_col') or coat2, 2)
    if look.get('apron'):
        poly(d, [(cx - 30, 130), (cx + 30, 130), (cx + 42, 238), (cx - 42, 238)], (232, 226, 210), 2)
        d.rectangle(S(cx - 34, 126, cx + 34, 136), fill=(214, 206, 188), outline=INK, width=2 * K)
    if look.get('scapular'):                             # a plain strip of cloth over the tunic, front to hem
        poly(d, [(cx - 22, 22), (cx + 22, 22), (cx + 26, 252), (cx - 26, 252)], lighter(coat, 0.13), 2)
    if look.get('cowl'):                                 # the hood lying on the shoulders
        poly(d, [(cx - 46, 18), (cx + 46, 18), (cx + 34, 50), (cx, 66), (cx - 34, 50)], lighter(coat, 0.06), 3)
        d.arc(S(cx - 24, 4, cx + 24, 40), 10, 170, fill=deeper(coat, 0.4), width=4 * K)
    if look.get('drape'):                                # a toga: white wool thrown over one shoulder
        fold = (245, 241, 230)
        poly(d, [(cx + 46, 20), (cx + 16, 18), (cx - 46, 118), (cx - 58, 206), (cx - 6, 212), (cx + 6, 138), (cx + 48, 78)], fold, 3)
        for k in (0, 16, 32):
            d.line(S(cx + 34 - k // 4, 28 + k, cx - 34 + k // 3, 128 + k), fill=deeper(fold, 0.2), width=3 * K)
    collar_of(d, look)
    if look.get('torc'):                                 # a twisted gold neck ring, open at the front
        d.arc(S(cx - 20, 8, cx + 20, 40), 110, 430, fill=INK, width=9 * K)
        d.arc(S(cx - 20, 8, cx + 20, 40), 110, 430, fill=GOLD, width=5 * K)
    if look['buttons'] == 'row' and not armour and lapels != 'plastron':
        for y in range(68 if look['collar'] == 'cravat' else 44, 128 if length != 'dress' else 118, 16):
            d.ellipse(S(cx - 3.5, y - 3.5, cx + 3.5, y + 3.5), fill=trim, outline=INK, width=K)
    elif look['buttons'] == 'two' and not armour and not vest:
        for y in (52, 78):
            d.ellipse(S(cx - 5, y - 5, cx + 5, y + 5), fill=lighter(coat, 0.5), outline=INK, width=K)
    if look['sash']:
        bar(d, (cx + 40, 34), (cx - 36, 122), 18, look['sash'], 2)
        d.ellipse(S(cx - 48, 112, cx - 26, 134), fill=look['sash'], outline=INK, width=2 * K)
    cb = look['crossbelt']
    if cb:
        bar(d, (cx - 38, 30), (cx + 36, 146), 10, WHITE, 2)
        if cb == 'x':
            bar(d, (cx + 38, 30), (cx - 36, 146), 10, WHITE, 2)
    if look['belt'] and length != 'dress':
        belt_col = (110, 72, 44) if armour else deeper(coat, 0.45)
        d.rectangle(S(cx - 46, 108, cx + 46, 120), fill=belt_col, outline=INK, width=2 * K)
        d.rectangle(S(cx - 8, 106, cx + 8, 122), fill=GOLD, outline=INK, width=2 * K)
    pins = {'neck': [cx * K, 22 * K], 'shoulder_l': [(cx - 36) * K, 42 * K], 'shoulder_r': [(cx + 36) * K, 42 * K],
            'hip_l': [(cx - 20) * K, 150 * K], 'hip_r': [(cx + 20) * K, 150 * K]}
    return img, pins


def upper_arm(look):
    img, d = canvas(60, 96)
    cx = 30
    if look['arms'] == 'bare':
        d.rounded_rectangle(S(cx - 13, 30, cx + 13, 86), 12 * K, fill=look['skin'], outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 16, 4, cx + 16, 40), 12 * K, fill=look['coat'], outline=INK, width=outline_w())
    else:
        d.rounded_rectangle(S(cx - 16, 4, cx + 16, 86), 15 * K, fill=look['coat'], outline=INK, width=outline_w())
    if look['epaulettes']:
        for i in range(-3, 4):
            d.line(S(cx + i * 5, 14, cx + i * 5.5, 30), fill=deeper(GOLD, 0.15), width=2 * K)
        d.ellipse(S(cx - 24, 2, cx + 24, 20), fill=GOLD, outline=INK, width=2 * K)
    return img, {'top': [cx * K, 14 * K], 'end': [cx * K, 76 * K]}


def forearm(look):
    img, d = canvas(52, 104)
    cx = 26
    if look['arms'] == 'bare':
        d.rounded_rectangle(S(cx - 13, 4, cx + 13, 72), 12 * K, fill=look['skin'], outline=INK, width=outline_w())
        d.rectangle(S(cx - 13, 44, cx + 13, 62), fill=(130, 88, 54), outline=INK, width=2 * K)   # a leather bracer
    else:
        d.rounded_rectangle(S(cx - 15, 4, cx + 15, 72), 14 * K, fill=deeper(look['coat'], 0.06), outline=INK, width=outline_w())
        cuffs = look['cuffs']
        if cuffs == 'wide':
            d.rounded_rectangle(S(cx - 17, 50, cx + 17, 70), 5 * K, fill=look['coat2'], outline=INK, width=2 * K)
        elif cuffs == 'lace':
            d.rounded_rectangle(S(cx - 16, 54, cx + 16, 66), 4 * K, fill=look['trim'], outline=INK, width=2 * K)
            for i in range(-2, 3):
                d.ellipse(S(cx + i * 6 - 5, 62, cx + i * 6 + 5, 74), fill=WHITE, outline=INK, width=K)
        else:
            d.rectangle(S(cx - 14, 60, cx + 14, 70), fill=lighter(look['coat'], 0.4))
    d.ellipse(S(cx - 16, 66, cx + 16, 98), fill=look['skin'], outline=INK, width=outline_w())   # hand
    d.ellipse(S(cx + 6, 70, cx + 18, 84), fill=look['skin'], outline=INK, width=2 * K)          # thumb
    return img, {'top': [cx * K, 12 * K], 'end': [cx * K, 82 * K]}


def shoe(d, cx, top, col, buckle=None, heel=None):
    """A shoe whose toe points the way the figure faces (+x)."""
    d.rounded_rectangle(S(cx - 17, top, cx + 25, 126), 9 * K, fill=col, outline=INK, width=outline_w())
    if heel:
        d.rectangle(S(cx - 15, 117, cx - 5, 124), fill=heel)
    if buckle:
        d.rectangle(S(cx + 2, top + 3, cx + 14, top + 10), fill=buckle, outline=INK, width=K)


def leg(look):
    img, d = canvas(52, 132)
    cx = 26
    kind, col = look['legs'], look['legs_col']
    if kind == 'breeches':                               # knee breeches, stockings, buckled shoes
        d.rounded_rectangle(S(cx - 12, 54, cx + 12, 112), 10 * K, fill=look['stockings'], outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 15, 4, cx + 15, 64), 14 * K, fill=col, outline=INK, width=outline_w())
        d.rectangle(S(cx - 14, 56, cx + 14, 62), fill=look['trim'])
        shoe(d, cx, 106, BOOTS, buckle=lighter(GOLD, 0.3), heel=look['heel'])
    elif kind == 'boots':                                # tall riding boots with a turned-down top
        d.rounded_rectangle(S(cx - 15, 4, cx + 15, 70), 14 * K, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 16, 56, cx + 16, 110), 8 * K, fill=BOOTS, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 18, 52, cx + 18, 64), 5 * K, fill=(92, 66, 48), outline=INK, width=2 * K)
        shoe(d, cx, 100, BOOTS)
    elif kind == 'puttees':                              # trousers wrapped from knee to ankle
        d.rounded_rectangle(S(cx - 15, 4, cx + 15, 104), 14 * K, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 14, 62, cx + 14, 106), 6 * K, fill=deeper(col, 0.12), outline=INK, width=2 * K)
        for y in range(68, 104, 8):
            d.line(S(cx - 13, y + 4, cx + 13, y - 2), fill=deeper(col, 0.35), width=2 * K)
        shoe(d, cx, 102, (92, 62, 40))
    elif kind == 'bare':                                 # bare legs and strapped sandals
        d.rounded_rectangle(S(cx - 13, 4, cx + 13, 116), 12 * K, fill=look['skin'], outline=INK, width=outline_w())
        for y in (84, 96, 108):
            d.line(S(cx - 13, y, cx + 13, y - 4), fill=(110, 72, 44), width=3 * K)
        d.rounded_rectangle(S(cx - 15, 114, cx + 23, 126), 5 * K, fill=(110, 72, 44), outline=INK, width=2 * K)
    elif kind == 'hose':                                 # coloured hose and a pointed shoe
        d.rounded_rectangle(S(cx - 13, 4, cx + 13, 112), 12 * K, fill=col, outline=INK, width=outline_w())
        poly(d, [(cx - 15, 108), (cx + 16, 108), (cx + 32, 124), (cx - 15, 126)], (80, 56, 40))
    else:                                                # trousers and plain boots
        d.rounded_rectangle(S(cx - 15, 4, cx + 15, 104), 14 * K, fill=col, outline=INK, width=outline_w())
        shoe(d, cx, 96, BOOTS)
    return img, {'top': [cx * K, 12 * K], 'end': [cx * K, 126 * K]}


# ---------------------------------------------------------------- rigs
def load_figures():
    try:
        data = json.load(open(os.path.join(HERE, 'figures.json')))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if not k.startswith('_') and isinstance(v, dict)}


FIGURES = load_figures()
FIGURE_META = ('outfit', 'name', 'when', 'known', 'look', 'sources', 'unverified')


def merged_flat(flat):
    """Outfit preset, then the figure, then the brief's own keys."""
    out = {}
    fig = FIGURES.get(flat.get('figure')) if flat.get('figure') else None
    if flat.get('figure') and fig is None:
        print(f'flatcast: unknown figure {flat.get("figure")!r}', file=sys.stderr)
    outfit = flat.get('outfit') or (fig or {}).get('outfit')
    if outfit and outfit not in OUTFITS:
        print(f'flatcast: unknown outfit {outfit!r}', file=sys.stderr)
    out.update(OUTFITS.get(outfit, {}))
    out.update({k: v for k, v in (fig or {}).items() if k not in FIGURE_META})
    out.update({k: v for k, v in flat.items() if k not in ('figure', 'outfit', 'sources', 'notes')})
    return out


def load_outfit_sources():
    try:
        data = json.load(open(os.path.join(HERE, 'outfit-sources.json')))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if not k.startswith('_') and isinstance(v, dict)}


OUTFIT_SOURCES = load_outfit_sources()


def good_sources(srcs):
    """At least one web page that was read: {"url": "https://...", "says": "..."} or a bare https url."""
    ok = []
    for x in srcs or []:
        url = x.get('url') if isinstance(x, dict) else x
        if isinstance(url, str) and url.startswith('https://'):
            ok.append(url)
    return ok


def research_problems(brief, skip=()):
    """Owner, Dec 18: "mỗi lần vẽ về lịch sử thì phải tìm hiểu thông tin trên mạng trước khi vẽ".
    Every flat puppet must rest on sources read on the web: its figure's, its outfit's, or the
    brief's own puppet.flat.sources for anything the brief sets itself. Returns a list of problems."""
    out = []
    for key, spec in wanted(brief):
        if key in skip:                                  # drawn by the owner on a sheet: nothing to check
            continue
        flat = (spec.get('puppet') or {}).get('flat')
        if flat is None:
            out.append(f'{key}: puppet has no "flat" look; pick a figure or outfit for its time and place, '
                       'or give "flat": {..., "sources": [...]}')
            continue
        own = good_sources(flat.get('sources'))
        fig = FIGURES.get(flat.get('figure')) if flat.get('figure') else None
        outfit = flat.get('outfit') or (fig or {}).get('outfit')
        if flat.get('figure') and not fig:
            out.append(f'{key}: unknown figure {flat.get("figure")!r}')
        if fig and not good_sources(fig.get('sources')):
            out.append(f'{key}: figure {flat.get("figure")!r} has no sources in figures.json')
        if outfit and not good_sources(OUTFIT_SOURCES.get(outfit, {}).get('sources')):
            out.append(f'{key}: outfit {outfit!r} has no sources in outfit-sources.json')
        custom = [k for k in flat if k not in ('figure', 'outfit', 'sources', 'notes')]
        if custom and not own:
            out.append(f'{key}: sets {", ".join(sorted(custom))} itself but gives no puppet.flat.sources '
                       '(web pages read for this side, time and place)')
        if not fig and not outfit and not own:
            out.append(f'{key}: no figure, outfit or sources')
    return out


def look_of(key, spec, n):
    flat = merged_flat((spec.get('puppet') or {}).get('flat') or {})
    side = spec.get('side', key)
    base = SIDES.get(side, SIDES['D'])
    hat = flat.get('hat', 'cap')
    coat = hexcol(flat.get('coat'), deeper(base, 0.12))
    beard = flat.get('beard', 'none')
    if beard is True:
        beard = 'full'
    if beard not in BEARD_NAMES:
        beard = 'none'
    hair = flat.get('hair', 'short')
    if not isinstance(hair, str) or hair.startswith('#'):          # old briefs gave a colour here
        hair_col = hexcol(hair, (54, 40, 32))
        hair = 'short'
    else:
        hair_col = hexcol(flat.get('hairColour'), (54, 40, 32))
    cape = flat.get('cape', False)
    return {
        'coat': coat,
        'coat2': hexcol(flat.get('coat2'), lighter(coat, 0.3)),
        'trim': hexcol(flat.get('trim'), lighter(coat, 0.45)),
        'vest': hexcol(flat.get('vest'), None) if flat.get('vest') else None,
        # a named person keeps one face, whatever order the cast is listed in
        'skin': hexcol(flat.get('skin'), SKINS[0 if (spec.get('puppet') or {}).get('flat', {}).get('figure') else n % len(SKINS)]),
        'hair': hair,
        'hair_col': hair_col,
        'hat': hat,
        'hat_col': hexcol(flat.get('hatColour'), HAT_COLOURS.get(hat, deeper(base, 0.3))),
        'plume': hexcol(flat.get('plume'), WHITE),
        'feather': bool(flat.get('feather')),
        'beard': beard,
        'cape': 'ermine' if cape == 'ermine' else bool(cape),
        'cape_col': hexcol(flat.get('capeColour'), deeper(coat, 0.35)),
        'check': bool(flat.get('check')),
        'torc': bool(flat.get('torc')),
        'cowl': bool(flat.get('cowl')),
        'scapular': bool(flat.get('scapular')),
        'apron': bool(flat.get('apron')),
        'drape': bool(flat.get('drape')),
        'coat_len': flat.get('coatLength', 'short'),
        'collar': flat.get('collar', 'plain'),
        'lapels': flat.get('lapels', False),
        'lapel_col': hexcol(flat.get('lapelColour'), None) if flat.get('lapelColour') else None,
        'epaulettes': bool(flat.get('epaulettes')),
        'crossbelt': flat.get('crossbelt') if flat.get('crossbelt') in ('one', 'x') else None,
        'sash': hexcol(flat.get('sash'), (60, 96, 176)) if flat.get('sash') else None,
        'armour': flat.get('armour') if flat.get('armour') in ('cuirass', 'muscle', 'mail') else None,
        'belt': flat.get('belt', True),
        'buttons': flat.get('buttons', 'two'),
        'arms': flat.get('arms', 'sleeves'),
        'cuffs': flat.get('cuffs', 'plain'),
        'legs': flat.get('legs', 'trousers'),
        'legs_col': hexcol(flat.get('legsColour'), TROUSERS),
        'stockings': hexcol(flat.get('stockings'), WHITE),
        'heel': hexcol(flat.get('heel'), None) if flat.get('heel') else None,
        'old': flat.get('age') == 'old',
        'iris': hexcol(flat.get('eyeColour'), None) if flat.get('eyeColour') else None,
    }


def save(out_dir, role, part, index):
    img, pins = part
    img = shade(img)
    file = f'{role}.png'
    img.save(os.path.join(out_dir, file))
    index['parts'][role] = {'file': file, 'size': [img.width, img.height],
                            'pins': {k: [round(v[0], 1), round(v[1], 1)] for k, v in pins.items()}}


def limb_colours(look):
    """What puppet.py needs to draw a drawn character's arms and legs as soft, bending limbs."""
    bare = look['arms'] == 'bare'
    kind = look['legs']
    lower = {'boots': BOOTS, 'breeches': look['stockings'], 'bare': look['skin'], 'puttees': deeper(look['legs_col'], 0.15)}.get(kind)
    cuff = look['coat2'] if look['cuffs'] == 'wide' else look['trim'] if look['cuffs'] == 'lace' else lighter(look['coat'], 0.4)
    return {'sleeve': list(look['coat']), 'fore': list(look['skin'] if bare else deeper(look['coat'], 0.06)),
            'cuff': None if bare else list(cuff), 'skin': list(look['skin']),
            'leg': list(look['skin'] if kind == 'bare' else look['legs_col']), 'lower': list(lower) if lower else None,
            'shoe': list((110, 72, 44) if kind == 'bare' else BOOTS)}


def build(key, spec, out_dir, n=0):
    os.makedirs(out_dir, exist_ok=True)
    look = look_of(key, spec, n)
    index = {'sheet': 'flatcast', 'flat': True, 'parts': {}, 'missing': []}
    for mood in HEADS:
        save(out_dir, f'head_{mood}', head(look, mood), index)
        save(out_dir, f'head_{mood}_blink', head(look, mood, blink=True), index)
        save(out_dir, f'head_{mood}_talk', head(look, mood, talk=True), index)
    h = hat_part(look)
    if h:
        save(out_dir, 'hat', h, index)
    save(out_dir, 'torso', torso(look), index)
    save(out_dir, 'upper_arm', upper_arm(look), index)
    save(out_dir, 'forearm', forearm(look), index)
    save(out_dir, 'leg', leg(look), index)
    index['limbs'] = limb_colours(look)
    json.dump(index, open(os.path.join(out_dir, 'index.json'), 'w'), indent=1)
    return index


def wanted(brief):
    """Every side and cast member with a "puppet", in order."""
    comic = brief.get('comic', {})
    out = []
    for k, v in comic.get('sides', {}).items():
        if v.get('puppet'):
            out.append((k, dict(v, side=k)))
    for k, v in comic.get('cast', {}).items():
        if v.get('puppet'):
            out.append((k, dict(v, side=v.get('side', 'D'))))
    return out


STREET_LIQUID = ('surge', 'breach', 'spray', 'blaze')  # nobody strolls through a flood, a fire or a falling wall
PASSERBY_COATS = ('#8a7a62', '#6f7f8c', '#8c5f56', '#77805c')


def is_street(panel):
    """A drawn scene outdoors with at least two houses."""
    return (panel.get('kind') == 'scene' and not panel.get('indoor') and not panel.get('image') and not panel.get('split')
            and sum(p.get('kind') in ('house', 'hill-town') for p in panel.get('props', [])) >= 2)


def passersby(brief):
    """Extra walkers for the film's streets (owner 23/12: an empty street looks unfinished). They wear the outfits
    this film's sides already wear, so they need no research of their own; comic.extras false turns them off."""
    comic = brief.get('comic', {})
    if comic.get('extras') is False or not any(is_street(p) for p in comic.get('panels', [])):
        return []
    looks = []
    for key, spec in wanted(brief):
        flat = (spec.get('puppet') or {}).get('flat') or {}
        if flat.get('outfit') and not flat.get('figure') and flat['outfit'] not in [f['outfit'] for f, _ in looks]:
            looks.append(({'outfit': flat['outfit']}, spec.get('side', key)))
    out = []
    for i in range(4 if looks else 0):
        flat, side = looks[i % len(looks)]
        out.append((f'passer{i + 1}', {'side': side, 'puppet': {'flat': dict(flat, coat=PASSERBY_COATS[i])}}))
    return out


def font(size):
    try:
        return ImageFont.truetype(os.path.join(HERE, 'fonts', 'Inter-ExtraBold.otf'), size)
    except OSError:
        return ImageFont.load_default()


def contact(out_dir, keys, acts=('stand', 'cheer', 'angry', 'shock', 'point'), labels=None, name='flatcast-sheet.png'):
    """One look at every rig in its moods (for the self-check before a render)."""
    from puppet import Puppet, act_pose
    cols = len(acts) if len(acts) > 1 else min(6, len(keys))
    tiles = []
    for k in keys:
        for act in acts:
            p = Puppet(os.path.join(out_dir, k), 320, 'right')
            img, _ = p.draw(act_pose(act, 0.5, (90, -30), (160, -120)))
            tiles.append((k, img))
    w, h = 360, 470 if labels else 420
    rows = max(1, math.ceil(len(tiles) / cols))
    sheet = Image.new('RGB', (w * cols, h * rows), (232, 226, 210))
    d = ImageDraw.Draw(sheet)
    f = font(26)
    for i, (k, t) in enumerate(tiles):
        t.thumbnail((w - 20, 400))
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(t, (x + (w - t.width) // 2, y + 410 - t.height), t)
        if labels:
            text = labels.get(k, k)
            d.text((x + (w - d.textlength(text, font=f)) / 2, y + 424), text, fill=INK, font=f)
    sheet.save(os.path.join(out_dir, name))


def gallery(out_dir):
    """Every outfit and every figure, standing, on one sheet with its name."""
    keys, labels = [], {}
    for n, name in enumerate(OUTFITS):
        k = f'outfit-{name}'
        build(k, {'side': 'ABCD'[n % 4], 'puppet': {'flat': {'outfit': name}}}, os.path.join(out_dir, k), n)
        keys.append(k)
        labels[k] = name
    for name, fig in FIGURES.items():
        k = f'figure-{name}'
        build(k, {'side': 'D', 'puppet': {'flat': {'figure': name}}}, os.path.join(out_dir, k), 0)
        keys.append(k)
        labels[k] = fig.get('name', name)
    contact(out_dir, keys, acts=('stand',), labels=labels, name='flatcast-gallery.png')
    return keys


def main(argv):
    if argv[:1] == ['--gallery'] and len(argv) > 1:
        keys = gallery(argv[1])
        print(json.dumps({'gallery': len(keys)}))
        return 0
    if argv[:1] == ['--check'] and len(argv) > 1:
        probs = research_problems(json.load(open(argv[1])))
        for p in probs:
            print(f'flatcast: research missing: {p}', file=sys.stderr)
        print(json.dumps({'researched': not probs, 'problems': len(probs)}))
        return 1 if probs else 0
    if len(argv) < 2:
        print(__doc__)
        return 2
    brief = json.load(open(argv[0]))
    skip = set()
    if '--skip' in argv:
        skip = {s for s in argv[argv.index('--skip') + 1].split(',') if s}
    probs = research_problems(brief, skip)
    if probs:
        for p in probs:
            print(f'flatcast: research missing: {p}', file=sys.stderr)
        print('flatcast: read sources on the web before drawing (docs/comic-history.md, "Research before drawing")',
              file=sys.stderr)
        return 3
    out = argv[1]
    made = []
    for n, (k, spec) in enumerate(wanted(brief)):
        if k in skip:
            continue
        build(k, spec, os.path.join(out, k), n)
        made.append(k)
    for n, (k, spec) in enumerate(passersby(brief)):
        build(k, spec, os.path.join(out, k), n + 1)
        made.append(k)
    if '--sheet' in argv and made:
        contact(out, made)
    print(json.dumps({'flat': made}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
