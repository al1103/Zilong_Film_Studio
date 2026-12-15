#!/usr/bin/env python3
"""extract.py — key a puppet part sheet (flat chroma green) and cut it into parts.

Usage: python3 tools/comic-history/extract.py SHEET.png OUT_DIR

Writes OUT_DIR/<role>.png for each part, OUT_DIR/index.json (files, sizes and
pin positions) and OUT_DIR/debug.png (the sheet with every piece numbered).

Roles: head_calm, head_angry, head_happy, head_shocked, hat, torso, upper_arm,
forearm, leg. They are found from the layout sheets.py asks for: the four
topmost round pieces are the heads (left to right), the biggest other piece is
the torso (of two similar pieces side by side, the right one), a wide piece is the hat, and the long pieces are the upper arm,
forearm and leg (left to right on the bottom row, else by length). A missing
hat is fine; missing heads reuse the calm head.

When a generator lays the sheet out differently, put SHEET.roles.json beside
the sheet (or in OUT_DIR as roles.json), with the numbers from debug.png:
  {"roles": {"torso": 5, "leg": 8}, "flip": [8]}
"flip" turns a piece upside down (joint end at the top).

Each part gets a cream card edge, so it reads as cut paper (STYLE.md section 2).
Needs numpy, scipy and Pillow.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

CREAM = (245, 236, 214)
HEADS = ['head_calm', 'head_angry', 'head_happy', 'head_shocked']
LIMBS = ['upper_arm', 'forearm', 'leg']


def key(rgb):
    """Alpha from green dominance, plus despill on the edges."""
    a = rgb.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    dom = g - np.maximum(r, b)
    alpha = 1 - np.clip((dom - 28) / 50, 0, 1)
    spill = dom > 8
    g2 = np.where(spill, np.maximum(r, b) + 8, g)
    out = np.stack([r, g2, b], -1).clip(0, 255).astype(np.uint8)
    return out, alpha


def components(alpha, min_frac=0.0015):
    solid = ndimage.binary_opening(alpha > 0.5, iterations=2)
    solid = ndimage.binary_fill_holes(solid)
    labels, n = ndimage.label(solid, structure=np.ones((3, 3)))
    found = []
    if n == 0:
        return labels, found
    sizes = ndimage.sum(np.ones_like(labels), labels, range(1, n + 1))
    slices = ndimage.find_objects(labels)
    for i, (size, sl) in enumerate(zip(sizes, slices), start=1):
        if size < min_frac * alpha.size:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        found.append({'label': i, 'area': int(size), 'box': [x0, y0, x1, y1], 'w': x1 - x0, 'h': y1 - y0,
                      'cx': (x0 + x1) / 2, 'cy': (y0 + y1) / 2})
    found.sort(key=lambda c: (c['cy'], c['cx']))
    for n_, c in enumerate(found, start=1):
        c['n'] = n_
    return labels, found


def same_row(a, b):
    return abs(a['cy'] - b['cy']) < 0.5 * max(a['h'], b['h'])


def assign(found):
    """Roles from the layout. Returns {role: component number}."""
    roles = {}
    rest = list(found)
    round_ = [c for c in rest if 0.6 <= c['w'] / c['h'] <= 1.6]
    if round_:
        big = max(c['area'] for c in round_)
        round_ = [c for c in round_ if c['area'] >= 0.35 * big]
    heads = sorted(round_, key=lambda c: c['cy'])[:4]
    if heads:
        row = [c for c in heads if same_row(c, heads[0])]
        heads = sorted(row if len(row) >= 2 else heads, key=lambda c: c['cx'])
    for role, c in zip(HEADS, heads):
        roles[role] = c['n']
        rest.remove(c)
    if not rest:
        return roles
    torso = max(rest, key=lambda c: c['area'])
    # A tall hat (a shako) can be as big as the torso. When two pieces of a
    # similar size share the middle row, the sheet's layout puts the hat on
    # the left and the torso on the right.
    twin = [c for c in rest if c is not torso and same_row(c, torso) and c['area'] >= 0.6 * torso['area']]
    if twin:
        torso = max([torso] + twin, key=lambda c: c['cx'])
    roles['torso'] = torso['n']
    rest.remove(torso)
    lowest = max(rest, key=lambda c: c['cy']) if rest else None
    wide = [c for c in rest if (c['w'] >= 0.9 * c['h'] or same_row(c, torso)) and not same_row(c, lowest)]
    if wide:
        hat = min(wide, key=lambda c: c['cy'])
        roles['hat'] = hat['n']
        rest.remove(hat)
    long_ = [c for c in rest if max(c['w'], c['h']) >= 1.6 * min(c['w'], c['h'])]
    bottom = sorted(long_, key=lambda c: -c['cy'])
    row = [c for c in bottom if bottom and same_row(c, bottom[0])]
    # A bird's wing pieces are stubby, not long: take the whole bottom row
    # (every piece in line with the leg) when it holds three pieces.
    if len(row) < 3 and bottom:
        line = [c for c in rest if same_row(c, bottom[0])]
        if len(line) >= 3:
            row = line
    if len(row) >= 3:
        for role, c in zip(LIMBS, sorted(row, key=lambda c: c['cx'])[:3]):
            roles[role] = c['n']
    elif long_:
        by_len = sorted(long_, key=lambda c: -max(c['w'], c['h']))
        roles['leg'] = by_len[0]['n']
        arms = sorted(by_len[1:3], key=lambda c: max(c['w'], c['h']))
        for role, c in zip(['upper_arm', 'forearm'], arms):
            roles[role] = c['n']
    return roles


def cut(rgb, alpha, labels, c):
    x0, y0, x1, y1 = c['box']
    m = ndimage.binary_dilation(labels[y0:y1, x0:x1] == c['label'], iterations=2)
    a = (alpha[y0:y1, x0:x1] * m * 255).astype(np.uint8)
    return np.dstack([rgb[y0:y1, x0:x1], a])


def end_mass(a, axis):
    """Opaque mass in the first and last third along an axis."""
    prof = (a[..., 3] > 128).sum(axis=1 - axis).astype(float)
    k = max(1, len(prof) // 3)
    return prof[:k].sum(), prof[-k:].sum()


def upright(part, role, flip=False):
    """Long pieces stand upright with the joint end on top. A hand or a boot makes
    its end heavier, so the heavier end goes down; an upper arm lying flat keeps
    its left end as the shoulder."""
    if part.shape[1] > 1.3 * part.shape[0]:
        first, last = end_mass(part, 1)
        part = np.rot90(part, -1 if (role == 'upper_arm' or first <= last) else 1)
    elif role in ('forearm', 'leg'):
        top, bottom = end_mass(part, 0)
        if top > 1.6 * bottom:              # the sheet asks for joint-up pieces: flip only when plainly upside down
            part = part[::-1, ::-1]
    if flip:
        part = part[::-1, ::-1]
    return np.ascontiguousarray(part)


def card_edge(part, px):
    """A cream border of px around the opaque shape, as if cut from card."""
    a = part[..., 3] > 100
    pad = px + 2
    big = np.zeros((part.shape[0] + 2 * pad, part.shape[1] + 2 * pad, 4), np.uint8)
    big[pad:-pad, pad:-pad] = part
    grown = ndimage.binary_dilation(np.pad(a, pad), iterations=px)
    edge = grown & (big[..., 3] < 250)
    soft = ndimage.gaussian_filter(grown.astype(np.float32), 0.7)
    for ch in range(3):
        big[..., ch] = np.where(edge & (big[..., 3] < 128), CREAM[ch], big[..., ch])
    a_new = np.maximum(big[..., 3], (soft * 255).astype(np.uint8))
    big[..., 3] = np.where(grown | (big[..., 3] > 0), a_new, 0)
    return big


def rows_x(a, y0, y1):
    """Mean x of the opaque pixels between rows y0 and y1."""
    band = a[max(0, int(y0)):max(int(y0) + 1, int(y1))] > 128
    ys, xs = np.nonzero(band)
    return float(xs.mean()) if len(xs) else a.shape[1] / 2


def span_x(a, y):
    xs = np.nonzero(a[min(a.shape[0] - 1, max(0, int(y)))] > 128)[0]
    return (float(xs.min()), float(xs.max())) if len(xs) else (0.0, float(a.shape[1]))


def open_brow(part):
    """Row where the hollow of an open helmet starts, or None for a closed hat.

    An open helmet (Roman, Greek, a nasal helm) is drawn from the front with
    its shadowed inside showing between the cheek guards. Worn as drawn it
    would hide the face, so the puppet wears it in two layers: the inside and
    the guards behind the head, the dome in front. The test: the middle of the
    hat is empty at the bottom (the gap between the guards), and just above the
    gap is a short band much darker than the rest of the hat."""
    a = part[..., 3] > 128
    H, W = a.shape
    lum = part[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    mid = slice(int(W * 0.3), int(W * 0.7))
    cover = a[:, mid].mean(axis=1)
    rowl = np.array([lum[y, mid][a[y, mid]].mean() if a[y, mid].sum() > 3 else 255.0 for y in range(H)])
    win = max(2, int(H * 0.05))
    gap = next((y for y in range(int(H * 0.4), H - win) if cover[y:y + win].max() < 0.6), None)
    if gap is None:
        return None
    ys = np.nonzero(cover > 0.5)[0]
    top = int(ys.min()) if len(ys) else 0
    ref = np.percentile(rowl[top:gap], 75)
    dark = np.nonzero(rowl[:gap] < 0.65 * ref)[0]
    dark = dark[dark >= max(top, gap - 0.4 * H)]
    # the inside is shaded from dark to lighter and crossed by ink lines, so
    # rows a little apart belong to one band; a lone ink line is not a band
    bands, k = [], len(dark) - 1
    while k >= 0:
        j = k
        while j > 0 and dark[j] - dark[j - 1] <= 0.06 * H:
            j -= 1
        bands.append((int(dark[j]), int(dark[k]), k - j + 1))
        k = j - 1
    band = next((b for b in bands if b[2] >= 0.04 * H), None)
    if band is None:
        return None
    start, end, count = band
    if end < gap - 0.15 * H:
        # a far gap is fine when the inside only fades lighter down to it
        between = rowl[end + 1:max(end + 1, gap - int(0.04 * H))]
        if not np.all((between < 0.9 * ref) | (between >= 200)):
            return None
    if end - start + 1 > 0.35 * H or start < 0.3 * H:
        return None
    return start


def pins(role, part):
    """Pin positions in the part's own pixels."""
    a = part[..., 3]
    ys = np.nonzero(a.max(axis=1) > 128)[0]
    top, bot = (float(ys.min()), float(ys.max())) if len(ys) else (0.0, float(a.shape[0]))
    h = bot - top
    if role.startswith('head'):
        return {'neck': [rows_x(a, bot - 0.15 * h, bot), bot - 0.06 * h], 'crown': [rows_x(a, top, top + 0.2 * h), top + 0.14 * h]}
    if role == 'hat':
        # A chin strap hangs below the hat as a thin loop: the hat sits on the
        # head by its solid part, the lowest row at least half as wide as the hat.
        fill = (a > 128).sum(axis=1)
        solid = np.nonzero(fill >= 0.5 * fill.max())[0] if fill.max() else []
        sb = float(solid.max()) if len(solid) else bot
        hs = sb - top
        out = {'base': [rows_x(a, sb - 0.2 * hs, sb), sb - 0.18 * hs]}
        brow = open_brow(part)
        if brow is not None:
            out['brow'] = [rows_x(a, brow, brow + 0.05 * h), float(brow)]
        return out
    if role == 'torso':
        ys_ = top + 0.17 * h
        l, r = span_x(a, ys_)
        yh = bot - 0.07 * h
        hl, hr = span_x(a, yh)
        return {'neck': [rows_x(a, top, top + 0.1 * h), top + 0.05 * h],
                'shoulder_l': [l + 0.12 * (r - l), ys_], 'shoulder_r': [r - 0.12 * (r - l), ys_],
                'hip_l': [hl + 0.3 * (hr - hl), yh], 'hip_r': [hl + 0.7 * (hr - hl), yh]}
    if role == 'upper_arm':
        return {'top': [rows_x(a, top, top + 0.15 * h), top + 0.08 * h], 'end': [rows_x(a, bot - 0.15 * h, bot), bot - 0.08 * h]}
    if role == 'forearm':
        return {'top': [rows_x(a, top, top + 0.15 * h), top + 0.07 * h], 'end': [rows_x(a, bot - 0.25 * h, bot), bot - 0.14 * h]}
    if role == 'leg':
        return {'top': [rows_x(a, top, top + 0.12 * h), top + 0.06 * h], 'end': [rows_x(a, bot - 0.1 * h, bot), bot]}
    return {}


def debug_sheet(rgb, found, roles, path):
    img = Image.fromarray(rgb).convert('RGB')
    d = ImageDraw.Draw(img)
    name = {v: k for k, v in roles.items()}
    size = max(18, img.width // 45)
    try:
        f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'OldStandard-Bold.ttf'), size)
    except OSError:
        f = ImageFont.load_default()
    for c in found:
        d.rectangle(c['box'], outline=(200, 30, 30), width=3)
        d.text((c['box'][0] + 6, c['box'][1] + 4), f"{c['n']} {name.get(c['n'], '')}", font=f, fill=(200, 30, 30))
    img.save(path)


def extract(sheet, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    img = Image.open(sheet).convert('RGBA')
    rgb_in = np.asarray(img)
    rgb, alpha = key(rgb_in[..., :3])
    alpha = alpha * (rgb_in[..., 3] / 255.0)
    labels, found = components(alpha)
    roles = assign(found)
    flips = []
    for over in (os.path.splitext(sheet)[0] + '.roles.json', os.path.join(out_dir, 'roles.json')):
        if os.path.exists(over):
            o = json.load(open(over))
            roles.update({k: int(v) for k, v in o.get('roles', {}).items()})
            flips += [int(v) for v in o.get('flip', [])]
    debug_sheet(rgb, found, roles, os.path.join(out_dir, 'debug.png'))
    by_n = {c['n']: c for c in found}
    if 'torso' not in roles or not any(r in roles for r in HEADS):
        raise SystemExit(f'[extract] {sheet}: found {len(found)} pieces but no torso or head; see {out_dir}/debug.png '
                         'and name them in a roles.json')
    ref = max(by_n[roles['torso']]['w'], by_n[roles['torso']]['h'])
    edge = max(3, round(ref * 0.022))
    index = {'sheet': os.path.basename(sheet), 'edge': edge, 'parts': {}, 'pieces': len(found)}
    for role, n in sorted(roles.items()):
        c = by_n.get(n)
        if c is None:
            continue
        part = cut(rgb, alpha, labels, c)
        if role in LIMBS:
            part = upright(part, role, n in flips)
        elif n in flips:
            part = np.ascontiguousarray(part[::-1, ::-1])
        part = card_edge(part, edge)
        file = f'{role}.png'
        Image.fromarray(part, 'RGBA').save(os.path.join(out_dir, file))
        index['parts'][role] = {'file': file, 'size': [part.shape[1], part.shape[0]], 'piece': n,
                                'pins': {k: [round(v[0], 1), round(v[1], 1)] for k, v in pins(role, part).items()}}
    for role in HEADS[1:]:
        if role not in index['parts'] and 'head_calm' in index['parts']:
            index['parts'][role] = dict(index['parts']['head_calm'])
    missing = [r for r in ['head_calm', 'torso'] + LIMBS if r not in index['parts']]
    index['missing'] = missing
    json.dump(index, open(os.path.join(out_dir, 'index.json'), 'w'), indent=1)
    return index


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    index = extract(argv[0], argv[1])
    print(json.dumps({'parts': sorted(index['parts']), 'missing': index['missing'], 'pieces': index['pieces']}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
