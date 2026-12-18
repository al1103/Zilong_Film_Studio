#!/usr/bin/env python3
"""flatcast.py — flat 2D characters drawn in code for the history lane.

The owner's choice (Dec 18, "2D phẳng"): when a side or cast member has a
"puppet" but no part sheet (PUPPET_SHEETS, Gemini), draw one here instead of
leaving it out. Simple shapes and flat fills that match the flat map: a round
head with dot eyes, a coat in the side's colour, dark trousers, plain boots, and
an optional hat. No faces of real people, no flags, no badges, no symbols.

It writes the same rig a cut sheet gives (OUT_DIR/<key>/index.json and one PNG
per part with its pins), so puppet.py poses and moves it like any other puppet.

Brief: comic.sides.<k>.puppet (or comic.cast.<k>.puppet) = {
    "flat": {"hat": "turban" | "helmet" | "cap" | "hood" | "fez" | "none",
             "coat": "#RRGGBB" (default: the side's map colour, a little deeper),
             "skin": "#RRGGBB", "beard": true, "cape": true}}
A puppet with no "flat" block still gets a plain figure in its side's colour.
comic.characters = "flat" (the default from opuscraft.config.json for genre
history) turns this on; "none" keeps the old rule (no sheet, no puppet).

Usage: python3 tools/comic-history/flatcast.py BRIEF.json OUT_DIR [--skip KEY,...] [--sheet]
       --skip leaves out keys that already have a rig; --sheet also writes OUT_DIR/flatcast-sheet.png
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SIDES = {'A': (110, 147, 214), 'B': (93, 102, 114), 'C': (126, 143, 106), 'D': (168, 112, 88)}
INK = (30, 28, 36)
SKINS = [(232, 186, 150), (198, 146, 110), (160, 108, 78)]
TROUSERS = (58, 56, 70)
BOOTS = (36, 32, 40)
K = 4                       # parts are drawn at K x and kept large: puppet.py scales them down
HEADS = ('calm', 'angry', 'happy', 'shocked')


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


# ---------------------------------------------------------------- parts (base units ~ px at 100)
def head(look, mood):
    """A round head, dot eyes, brows and a mouth that say the mood; hat drawn on the head part
    only when it hides the hair (hood); other hats are their own part."""
    img, d = canvas(120, 150)
    skin = look['skin']
    cx, cy, r = 60, 80, 44
    hat = look['hat']
    if hat == 'hood':                                    # a fur-lined parka hood around the face
        d.ellipse(S(cx - r - 14, cy - r - 16, cx + r + 14, cy + r + 10), fill=look['coat'], outline=INK, width=outline_w())
        d.ellipse(S(cx - r - 4, cy - r - 6, cx + r + 4, cy + r + 2), fill=(236, 228, 214), outline=INK, width=2 * K)
    d.ellipse(S(cx - r, cy - r, cx + r, cy + r), fill=skin, outline=INK, width=outline_w())
    if hat not in ('hood', 'helmet', 'turban', 'fez'):   # hair under a cap or bare head
        d.chord(S(cx - r, cy - r, cx + r, cy + r * 0.6), 180, 360, fill=look['hair'], outline=INK, width=outline_w())
    if look.get('beard'):
        d.chord(S(cx - r * 0.86, cy - r * 0.2, cx + r * 0.86, cy + r * 1.02), 0, 180, fill=look['hair'])
    ex = 15
    ey = cy - 4
    big = mood == 'shocked'
    er = 7 if big else 5.5
    for sx in (-1, 1):
        x = cx + sx * ex
        d.ellipse(S(x - er, ey - er, x + er, ey + er), fill=INK)
        if big:
            d.ellipse(S(x - 2, ey - 3, x + 1, ey), fill=(255, 255, 255))
        # brows
        if mood == 'angry':
            d.line(S(x - 9 * sx, ey - 9, x + 9 * sx, ey - 19), fill=INK, width=5 * K)   # inner ends down
        elif mood == 'shocked':
            d.line(S(x - 9, ey - 22, x + 9, ey - 24), fill=INK, width=4 * K)
        elif mood == 'happy':
            d.arc(S(x - 9, ey - 22, x + 9, ey - 10), 200, 340, fill=INK, width=4 * K)
        else:
            d.line(S(x - 8, ey - 15, x + 8, ey - 15), fill=INK, width=4 * K)
    my = cy + 20
    mouth_ink = INK if not look.get('beard') else (250, 240, 230)
    if mood == 'happy':
        d.chord(S(cx - 16, my - 12, cx + 16, my + 12), 0, 180, fill=(120, 40, 40), outline=mouth_ink, width=3 * K)
    elif mood == 'shocked':
        d.ellipse(S(cx - 8, my - 6, cx + 8, my + 12), fill=(120, 40, 40), outline=mouth_ink, width=3 * K)
    elif mood == 'angry':
        d.line(S(cx - 14, my + 6, cx, my + 2, cx + 14, my + 6), fill=mouth_ink, width=4 * K, joint='curve')
    else:
        d.arc(S(cx - 12, my - 6, cx + 12, my + 8), 20, 160, fill=mouth_ink, width=4 * K)
    # cheeks: a soft blush that reads at phone size
    for sx in (-1, 1):
        x = cx + sx * 28
        d.ellipse(S(x - 7, my - 9, x + 7, my - 1), fill=lighter((214, 110, 100), 0.2))
    if hat == 'hood':
        crown_y = cy - r - 12
    else:
        crown_y = cy - r
    pins = {'neck': [cx * K, (cy + r - 2) * K], 'crown': [cx * K, (crown_y + 0.14 * 2 * r) * K]}
    return img, pins


def hat_part(look):
    hat = look['hat']
    if hat in ('none', 'hood', None):
        return None
    col = look['hat_col']
    img, d = canvas(140, 90)
    cx = 70
    if hat == 'turban':                                  # a wrapped white turban with a small top
        d.ellipse(S(cx - 54, 18, cx + 54, 82), fill=col, outline=INK, width=outline_w())
        for k in range(3):
            d.arc(S(cx - 50, 24 + k * 12, cx + 50, 70 + k * 6), 200, 340, fill=deeper(col, 0.2), width=3 * K)
        d.ellipse(S(cx - 12, 6, cx + 12, 30), fill=look['coat'], outline=INK, width=2 * K)
        base_y = 76
    elif hat == 'helmet':                                # a plain round helmet with a brim
        d.chord(S(cx - 48, 14, cx + 48, 110), 180, 360, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx - 56, 58, cx + 56, 68), 4 * K, fill=deeper(col, 0.15), outline=INK, width=2 * K)
        base_y = 66
    elif hat == 'fez':
        d.polygon(S(cx - 30, 74, cx + 30, 74, cx + 22, 22, cx - 22, 22), fill=col, outline=INK)
        d.line(S(cx, 22, cx + 20, 40), fill=INK, width=3 * K)
        base_y = 72
    else:                                                # cap
        d.chord(S(cx - 46, 26, cx + 46, 110), 180, 360, fill=col, outline=INK, width=outline_w())
        d.rounded_rectangle(S(cx + 10, 60, cx + 70, 70), 4 * K, fill=deeper(col, 0.2), outline=INK, width=2 * K)
        base_y = 66
    return img, {'base': [cx * K, base_y * K]}


def torso(look):
    """A coat: shoulders, a belt, buttons; a cape behind when asked."""
    img, d = canvas(130, 170)
    cx = 65
    coat = look['coat']
    if look.get('cape'):
        d.polygon(S(cx - 52, 22, cx + 52, 22, cx + 60, 160, cx - 60, 160), fill=deeper(coat, 0.35), outline=INK)
    body = [(cx - 44, 30), (cx + 44, 30), (cx + 50, 150), (cx - 50, 150)]
    d.rounded_rectangle(S(cx - 46, 18, cx + 46, 158), 26 * K, fill=coat, outline=INK, width=outline_w())
    d.rectangle(S(cx - 46, 108, cx + 46, 120), fill=deeper(coat, 0.45))
    d.rectangle(S(cx - 8, 106, cx + 8, 122), fill=(214, 176, 90), outline=INK, width=2 * K)
    for y in (52, 78):
        d.ellipse(S(cx - 5, y - 5, cx + 5, y + 5), fill=lighter(coat, 0.5), outline=INK, width=K)
    d.polygon(S(cx - 18, 18, cx + 18, 18, cx, 40), fill=lighter(coat, 0.35), outline=INK)   # collar
    del body
    pins = {'neck': [cx * K, 22 * K], 'shoulder_l': [(cx - 36) * K, 42 * K], 'shoulder_r': [(cx + 36) * K, 42 * K],
            'hip_l': [(cx - 20) * K, 150 * K], 'hip_r': [(cx + 20) * K, 150 * K]}
    return img, pins


def upper_arm(look):
    img, d = canvas(40, 90)
    d.rounded_rectangle(S(4, 4, 36, 86), 15 * K, fill=look['coat'], outline=INK, width=outline_w())
    return img, {'top': [20 * K, 14 * K], 'end': [20 * K, 76 * K]}


def forearm(look):
    img, d = canvas(40, 100)
    d.rounded_rectangle(S(5, 4, 35, 72), 14 * K, fill=deeper(look['coat'], 0.08), outline=INK, width=outline_w())
    d.rectangle(S(6, 60, 34, 70), fill=lighter(look['coat'], 0.4))                 # cuff
    d.ellipse(S(4, 66, 36, 98), fill=look['skin'], outline=INK, width=outline_w())  # hand
    return img, {'top': [20 * K, 12 * K], 'end': [20 * K, 82 * K]}


def leg(look):
    img, d = canvas(44, 130)
    d.rounded_rectangle(S(6, 4, 36, 104), 14 * K, fill=TROUSERS, outline=INK, width=outline_w())
    d.rounded_rectangle(S(2, 96, 42, 126), 10 * K, fill=BOOTS, outline=INK, width=outline_w())
    return img, {'top': [21 * K, 12 * K], 'end': [21 * K, 126 * K]}


# ---------------------------------------------------------------- rigs
def look_of(key, spec, n):
    flat = (spec.get('puppet') or {}).get('flat') or {}
    side = spec.get('side', key)
    base = SIDES.get(side, SIDES['D'])
    hat = flat.get('hat', 'cap')
    return {
        'coat': hexcol(flat.get('coat'), deeper(base, 0.12)),
        'skin': hexcol(flat.get('skin'), SKINS[n % len(SKINS)]),
        'hair': hexcol(flat.get('hair'), (54, 40, 32)),
        'hat': hat,
        'hat_col': hexcol(flat.get('hatColour'), {'turban': (244, 240, 230), 'helmet': (150, 154, 162),
                                                  'fez': (178, 52, 48)}.get(hat, deeper(base, 0.3))),
        'beard': bool(flat.get('beard')),
        'cape': bool(flat.get('cape')),
    }


def save(out_dir, role, part, index):
    img, pins = part
    file = f'{role}.png'
    img.save(os.path.join(out_dir, file))
    index['parts'][role] = {'file': file, 'size': [img.width, img.height],
                            'pins': {k: [round(v[0], 1), round(v[1], 1)] for k, v in pins.items()}}


def build(key, spec, out_dir, n=0):
    os.makedirs(out_dir, exist_ok=True)
    look = look_of(key, spec, n)
    index = {'sheet': 'flatcast', 'flat': True, 'parts': {}, 'missing': []}
    for mood in HEADS:
        save(out_dir, f'head_{mood}', head(look, mood), index)
    h = hat_part(look)
    if h:
        save(out_dir, 'hat', h, index)
    save(out_dir, 'torso', torso(look), index)
    save(out_dir, 'upper_arm', upper_arm(look), index)
    save(out_dir, 'forearm', forearm(look), index)
    save(out_dir, 'leg', leg(look), index)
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


def contact(out_dir, keys):
    """One look at every rig in its four moods (for the self-check before a render)."""
    sys.path.insert(0, HERE)
    from puppet import Puppet, act_pose
    tiles = []
    for k in keys:
        for act in ('stand', 'cheer', 'angry', 'shock', 'point'):
            p = Puppet(os.path.join(out_dir, k), 320, 'right')
            img, _ = p.draw(act_pose(act, 0.5, (90, -30), (160, -120)))
            tiles.append(img)
    w = 360
    rows = max(1, len(keys))
    sheet = Image.new('RGB', (w * 5, 420 * rows), (232, 226, 210))
    for i, t in enumerate(tiles):
        t.thumbnail((w - 20, 400))
        sheet.paste(t, ((i % 5) * w + 10, (i // 5) * 420 + 410 - t.height), t)
    sheet.save(os.path.join(out_dir, 'flatcast-sheet.png'))


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    brief = json.load(open(argv[0]))
    out = argv[1]
    skip = set()
    if '--skip' in argv:
        skip = {s for s in argv[argv.index('--skip') + 1].split(',') if s}
    made = []
    for n, (k, spec) in enumerate(wanted(brief)):
        if k in skip:
            continue
        build(k, spec, os.path.join(out, k), n)
        made.append(k)
    if '--sheet' in argv and made:
        contact(out, made)
    print(json.dumps({'flat': made}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
