#!/usr/bin/env python3
"""A walker made from the owner's own drawn parts sheet, in place of the code-drawn one.

The sheet (docs/challenge.md, prompts in steps-100-days-walk/prompts-nhan-vat.md) is side
view, facing right, on flat #00FF00: top row four heads (calm, tired, happy, shocked),
middle row the torso and the foot with its shoe, bottom row upper arm, forearm with hand,
thigh, lower leg. An x-ray sheet has the same pieces with one head.

    python3 tools/comic-history/sheetwalker.py cut <sheet.png> <out_dir>   # pieces + rig.json + debug.png

Rig: every piece is cut out, its joints found (top and bottom centre of a limb, the grey
shoulder mark on the torso when there is one), and the pose comes from figure.gait's
angles, so the sheet walker walks exactly like the code-drawn one. figure.walker can be
swapped for SheetWalker.draw (same arguments).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure as FIG  # noqa: E402

MIN_PIECE = 1500           # smaller blobs (the drawing app's sparkle mark, specks) are dropped
HEAD_NAMES = ['calm', 'tired', 'happy', 'shocked']
MOOD_HEAD = {'steady': 'calm', 'tired': 'tired', 'strong': 'happy'}


# ------------------------------------------------------------------ cutting
def key(im):
    """Alpha from the green screen, with the green spill taken off the edges."""
    a = np.asarray(im.convert("RGB")).astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lead = g - np.maximum(r, b)
    alpha = np.clip((90 - lead) * 255 // 50, 0, 255).astype(np.uint8)   # lead >= 90: background
    alpha[(g < 100)] = 255
    spill = (lead > 0) & (alpha > 0)
    g2 = np.where(spill, np.maximum(r, b), g)
    out = np.dstack([r, g2, b, alpha]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def pieces(rgba):
    from scipy import ndimage
    alpha = np.asarray(rgba)[..., 3]
    lab, n = ndimage.label(alpha > 128)
    found = []
    for k, sl in enumerate(ndimage.find_objects(lab)):
        mask = lab[sl] == k + 1
        if mask.sum() < MIN_PIECE:
            continue
        found.append({'box': (sl[1].start, sl[0].start, sl[1].stop, sl[0].stop), 'mask': mask, 'label': k + 1})
    return found, lab


def rows(found):
    """Group pieces into rows by their vertical centre; each row left to right."""
    found = sorted(found, key=lambda p: (p['box'][1] + p['box'][3]) / 2)
    out = []
    for p in found:
        cy = (p['box'][1] + p['box'][3]) / 2
        if out and abs(cy - out[-1][-1]['cy']) < 0.5 * (p['box'][3] - p['box'][1]):
            out[-1].append(p)
        else:
            out.append([p])
        p['cy'] = cy
    # the x-ray sheet puts the head a little above the torso row: a lone piece in a row is still its own row
    return [sorted(r, key=lambda p: p['box'][0]) for r in out]


def end_centre(mask, top=True, frac=0.04):
    h = mask.shape[0]
    n = max(2, int(h * frac))
    band = mask[:n] if top else mask[-n:]
    ys, xs = np.nonzero(band)
    y = 0 if top else h - 1
    return (float(xs.mean()) if len(xs) else mask.shape[1] / 2, float(y))


def grey_mark(rgb, mask):
    """The round grey patch some sheets draw where the arm meets the torso: a flat area clearly
    darker and greyer than the shirt around it. Returns its centre and its pixels, or None."""
    from scipy import ndimage
    a = rgb.astype(np.int32)
    luma = (a[..., 0] * 3 + a[..., 1] * 6 + a[..., 2]) // 10
    chroma = a.max(axis=2) - a.min(axis=2)
    shirt = np.median(luma[mask])
    cand = mask & (luma < shirt - 25) & (luma > 120) & (chroma < 70)
    cand = ndimage.binary_opening(cand, iterations=3)
    lab, n = ndimage.label(cand)
    if not n:
        return None
    sizes = ndimage.sum(cand, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    blob = ndimage.binary_fill_holes(lab == k)
    if blob.sum() < 0.03 * mask.sum():
        return None
    ys, xs = np.nonzero(blob)
    # a filled circle: about as wide as tall and fills most of its box
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    if not (0.6 < w / h < 1.6) or blob.sum() < 0.55 * w * h:
        return None
    blob = ndimage.binary_dilation(blob, iterations=4) & mask
    return (float(xs.mean()), float(ys.mean())), blob


def cut(sheet, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    src = Image.open(sheet)
    rgba = key(src)
    found, lab = pieces(rgba)
    grid = rows(found)
    names = []
    if len(grid) >= 3 and len(grid[0]) >= 1 and len(grid[-1]) == 4 and len(grid[-2]) == 2:
        heads = grid[0]
        names = [(p, 'head_' + (HEAD_NAMES[k] if len(heads) > 1 else 'calm')) for k, p in enumerate(heads)]
        names += [(grid[-2][0], 'torso'), (grid[-2][1], 'foot')]
        names += list(zip(grid[-1], ['uarm', 'farm', 'thigh', 'shin']))
    else:
        raise SystemExit(f'sheet layout not recognised: rows of {[len(r) for r in grid]} pieces '
                         '(want heads / torso + foot / upper arm, forearm, thigh, lower leg)')
    rig = {'sheet': os.path.basename(sheet), 'pieces': {}}
    rgb = np.asarray(src.convert('RGB'))
    for p, name in names:
        x0, y0, x1, y1 = p['box']
        piece = rgba.crop((x0, y0, x1, y1))
        a = np.asarray(piece).copy()
        a[..., 3] = np.where(p['mask'], a[..., 3], 0)            # only this piece, not a neighbour's edge
        if name == 'torso':
            g = grey_mark(rgb[y0:y1, x0:x1], p['mask'])
            if g:                                                 # paint the grey patch over with the shirt colour
                (sx, sy), grey = g
                ring = np.zeros_like(grey)
                from scipy import ndimage
                ring = ndimage.binary_dilation(grey, iterations=10) & ~grey & p['mask']
                shirt = np.median(a[ring][..., :3], axis=0)
                a[grey, :3] = shirt.astype(np.uint8)
        Image.fromarray(a, 'RGBA').save(os.path.join(out_dir, name + '.png'))
        mask = p['mask']
        info = {'size': [x1 - x0, y1 - y0], 'top': end_centre(mask, True), 'bot': end_centre(mask, False)}
        if name == 'torso':
            g = grey_mark(rgb[y0:y1, x0:x1], mask)
            if g:
                info['shoulder'] = list(g[0])                     # the drawn mark is where the arm goes
            info['front'] = (x1 - x0) > 0.85 * (y1 - y0)          # a front view is about as wide as tall
        rig['pieces'][name] = info
    json.dump(rig, open(os.path.join(out_dir, 'rig.json'), 'w'), indent=1)
    dbg = src.convert('RGB').copy()
    d = ImageDraw.Draw(dbg)
    for p, name in names:
        x0, y0, x1, y1 = p['box']
        d.rectangle((x0, y0, x1, y1), outline=(255, 0, 255), width=4)
        d.text((x0 + 8, y0 + 8), name, fill=(0, 0, 0))
        info = rig['pieces'][name]
        for k in ('top', 'bot', 'shoulder'):
            if k in info:
                px, py = info[k][0] + x0, info[k][1] + y0
                d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=(255, 0, 255))
    dbg.save(os.path.join(out_dir, 'debug.png'))
    return rig


# ------------------------------------------------------------------ posing
def mid(alpha, f0, f1):
    """Centre of a piece across a band of rows (fractions of its height): the middle of each
    row's left and right edge, averaged. Returns (x, y) at the band's middle row."""
    h = alpha.shape[0]
    r0, r1 = int(f0 * h), max(int(f0 * h) + 1, int(f1 * h))
    xs = []
    for r in range(r0, min(r1, h)):
        on = np.nonzero(alpha[r] > 128)[0]
        if len(on):
            xs.append((on[0] + on[-1]) / 2)
    x = float(np.mean(xs)) if xs else alpha.shape[1] / 2
    return (x, (r0 + r1) / 2)


def edges(alpha, r):
    on = np.nonzero(alpha[r] > 128)[0]
    return (int(on[0]), int(on[-1])) if len(on) else None


def cut_end(alpha, top, frac=0.08, inset=3):
    """Joint at a straight cut: the sheet's cuts are slanted, so the piece tapers over a few rows.
    Walk in from the cut until the piece reaches its full width near the end, and put the joint
    there, at the middle of that row (a few rows further in, so the two pieces overlap)."""
    h = alpha.shape[0]
    n = max(6, int(h * frac))
    order = list(range(0, n)) if top else list(range(h - 1, h - 1 - n, -1))
    ws = {r: (e[1] - e[0]) for r in order for e in [edges(alpha, r)] if e}
    full = max(ws.values())
    for r in order:
        if ws.get(r, 0) >= 0.93 * full:
            r = r + inset if top else r - inset
            e = edges(alpha, r)
            return ((e[0] + e[1]) / 2, float(r))
    return mid(alpha, 0.0, 0.08) if top else mid(alpha, 0.92, 1.0)


def neck_of_head(alpha):
    """The back corner of the head's neck cut, which goes just inside the shirt's back collar.
    Characters face right, so the back of the neck is the left edge."""
    h = alpha.shape[0]
    # back corner of the cut: going up from the bottom, the back edge moves back along the slanted
    # cut and stops where the back-of-neck line starts
    corner, r = None, h - 1
    while r > int(0.7 * h):
        e = edges(alpha, r)
        if e:
            if corner is not None and e[0] > corner[0] + 1:
                break
            if corner is None or e[0] <= corner[0]:
                corner = (e[0], r)
        r -= 2
    return (float(corner[0]), float(corner[1]))


def collar(alpha):
    """Row where the torso's neck stub ends and the shirt starts: the back edge jumps back there
    (the back of the neck turns into the shoulder)."""
    h = alpha.shape[0]
    prev = None
    for r in range(0, int(0.25 * h)):
        e = edges(alpha, r)
        if not e:
            continue
        if prev is not None and prev - e[0] >= 2:
            return r
        prev = e[0]
    return int(0.07 * h)


def neck_of_torso(alpha):
    """Just inside the back of the collar, where the head's back-of-neck corner goes: the head's
    neck then runs down under the collar, which the shirt drawn on top covers."""
    r = collar(alpha)
    e = edges(alpha, r)
    return (float(e[0] + 8), float(r + 16))


def drop_neck(im):
    """Take the torso's own neck stub off (the skin above the collar and its outline), so the
    head's neck, drawn under the shirt, is the only neck and the collar lies over it."""
    from scipy import ndimage
    a = np.asarray(im).copy()
    rgb = a[..., :3].astype(np.int32)
    on = a[..., 3] > 128
    h = a.shape[0]
    top = int(0.3 * h)
    skin = on & (rgb[..., 0] - rgb[..., 2] > 55) & (rgb.sum(axis=2) > 330)
    skin[top:] = False
    lab, n = ndimage.label(skin)
    hit = set(np.unique(lab[:6][skin[:6]])) - {0}
    if not hit:
        return im
    stub = np.isin(lab, list(hit))
    stub = ndimage.binary_closing(stub, iterations=3) & on
    # each column's lowest stub row; dark outline pixels at or above it (nearby columns) go too
    low = np.full(a.shape[1], -1)
    ys, xs = np.nonzero(stub)
    np.maximum.at(low, xs, ys)
    low = ndimage.maximum_filter1d(low, 9)
    dark = on & (rgb.sum(axis=2) < 330)
    rows = np.arange(h)[:, None]
    gone = stub | (dark & (rows <= low[None, :] + 1) & (low[None, :] >= 0))
    gone[top:] = False
    # the soft rim round what was taken off would show as a faint line: take it too
    rim = ndimage.binary_dilation(gone, iterations=3) & (a[..., 3] < 230)
    rim[top:] = False
    a[gone | rim, 3] = 0
    return Image.fromarray(a, 'RGBA')


def joints(name, im, info):
    """Where each piece joins the next, in the piece's own pixels. Straight cuts are joined at the
    row where both pieces reach full width (knee, elbow, ankle), the head's neck continues the
    torso's back-of-neck line, the shorts' waistband sits under the shirt's hem."""
    al = np.asarray(im)[..., 3]
    if name.startswith('head_'):
        # 'neck' for a side-view torso (head under the collar), 'neck_mid' for a front-view one
        return {'neck': neck_of_head(al), 'neck_mid': mid(al, 0.90, 0.97), 'nose': nose(al)}
    if name == 'torso':
        if info.get('front'):                       # a front view has no back-of-neck line: use the middle
            neck = mid(al, 0.02, 0.08)
        else:
            neck = neck_of_torso(al)
        J = {'neck': neck, 'hip': mid(al, 0.84, 0.92), 'top': mid(al, 0.08, 0.14)}   # top: for the torso's own lean
        J['shoulder'] = tuple(info['shoulder']) if info.get('shoulder') else (mid(al, 0.14, 0.26)[0], 0.20 * al.shape[0])
        return J
    if name == 'uarm':
        return {'a': mid(al, 0.10, 0.22), 'b': cut_end(al, False)}
    if name == 'thigh':
        return {'a': mid(al, 0.03, 0.10), 'b': cut_end(al, False)}
    if name == 'shin':
        return {'a': cut_end(al, True), 'b': cut_end(al, False)}
    if name == 'farm':                              # b: the middle of the hand, for the forearm's angle
        return {'a': cut_end(al, True), 'b': mid(al, 0.80, 0.86)}
    return {'a': cut_end(al, True)}                 # foot


def nose(alpha):
    """The face's front point: the furthest-forward pixel between the eyes and the chin."""
    h = alpha.shape[0]
    band = alpha[int(0.40 * h):int(0.75 * h)] > 128
    ys, xs = np.nonzero(band)
    i = xs.argmax()
    return (float(xs[i]), float(ys[i] + int(0.40 * h)))


def width(alpha, f0, f1):
    """Mean filled width of the rows in a band."""
    h = alpha.shape[0]
    ws = [r[-1] - r[0] + 1 for r in (np.nonzero(alpha[y] > 128)[0] for y in range(int(f0 * h), int(f1 * h))) if len(r)]
    return float(np.mean(ws)) if ws else 1.0


def warp(src, sa, sb, da, db, size, kw=None):
    """Redraw src so its segment sa-sb lands on da-db in a canvas of the given size.
    Along the segment it is scaled by the length ratio, across it by kw (default: the same)."""
    ux, uy = sb[0] - sa[0], sb[1] - sa[1]
    Ls = math.hypot(ux, uy); ux, uy = ux / Ls, uy / Ls
    vx, vy = db[0] - da[0], db[1] - da[1]
    Ld = math.hypot(vx, vy); vx, vy = vx / Ld, vy / Ld
    kl = Ld / Ls
    kw = kw or kl
    nsx, nsy, ndx, ndy = -uy, ux, -vy, vx
    a = ux / kl * vx + nsx / kw * ndx
    b = ux / kl * vy + nsx / kw * ndy
    d = uy / kl * vx + nsy / kw * ndx
    e = uy / kl * vy + nsy / kw * ndy
    c = sa[0] - a * da[0] - b * da[1]
    f = sa[1] - d * da[0] - e * da[1]
    return src.transform(size, Image.AFFINE, (a, b, c, d, e, f), resample=Image.BICUBIC)


def fit_xray(plain, xray, pad=0.5, edge=8, soft=14):
    """The x-ray pieces redrawn onto the person's pieces: each bone piece gets the person piece's
    joints, angle and size (limbs by joint-to-joint length and mean width, the torso hip-to-shoulders
    and width, the foot by its sole, the skull by the back of the neck and the face's front). The
    result is a rig with the person's joints, so the scan can never drift off the body."""
    from PIL import ImageFilter
    Ip, Jp, Ix, Jx = plain['img'], plain['j'], xray['img'], xray['j']
    imgs, J = {}, {}
    A = lambda im: np.asarray(im)[..., 3]
    hx = next(n for n in Ix if n.startswith('head_'))
    for name in Ip:
        pim = Ip[name]
        P = int(pad * max(pim.size))
        size = (pim.width + 2 * P, pim.height + 2 * P)
        sh = lambda pt: (pt[0] + P, pt[1] + P)
        if name.startswith('head_'):
            src, s0, s1, d0, d1, kw = Ix[hx], Jx[hx]['neck'], Jx[hx]['nose'], Jp[name]['neck'], Jp[name]['nose'], None
        elif name == 'torso':
            src, s0, s1, d0, d1 = Ix['torso'], Jx['torso']['top'], Jx['torso']['hip'], Jp['torso']['top'], Jp['torso']['hip']
            kw = width(A(pim), 0.3, 0.7) / width(A(src), 0.3, 0.7)
        elif name == 'foot':                        # the sole on the sole: heel corner to toe, same height
            src, kw = Ix['foot'], None
            s0, s1 = (0.0, float(src.height)), (float(src.width), float(src.height))
            d0, d1 = (0.0, float(pim.height)), (float(pim.width), float(pim.height))
        else:
            src, s0, s1, d0, d1 = Ix[name], Jx[name]['a'], Jx[name]['b'], Jp[name]['a'], Jp[name]['b']
            kw = width(A(pim), 0.3, 0.7) / width(A(src), 0.3, 0.7)
        im = warp(src, s0, s1, sh(d0), sh(d1), size, kw)
        # keep the bones inside the person's outline (plus room for the glow), so nothing pokes out
        body = Image.new('L', size, 0)
        body.paste(pim.split()[3], (P, P))
        body = body.filter(ImageFilter.MaxFilter(2 * edge + 1))
        al = np.minimum(np.asarray(im)[..., 3], np.asarray(body)).astype(np.float32)
        if name in ('torso', 'thigh', 'shin', 'uarm'):
            # soften the straight cut at the bottom, so the piece under it shows through
            rows = np.nonzero(al.max(axis=1) > 128)[0]
            if len(rows):
                last = rows[-1]
                ys = np.arange(al.shape[0], dtype=np.float32)[:, None]
                al *= np.clip((last - ys) / (soft if name != 'shin' else 5), 0, 1)   # the shin: short, the foot is under it
        if name == 'foot':
            # the foot's stub of shin ends at the ankle, under the shin's soft end: no cuff beside the leg
            ys = np.arange(al.shape[0], dtype=np.float32)[:, None]
            al *= np.clip((ys - (Jp['foot']['a'][1] + P - 14)) / 14, 0, 1)
            # and above the instep only as wide as the shin's end, which lies over it
            hw = 0.5 * width(A(Ip['shin']), 0.90, 0.97)
            xs = np.arange(al.shape[1], dtype=np.float32)[None, :]
            side = np.clip((hw - np.abs(xs - (Jp['foot']['a'][0] + P))) / 6, 0, 1)
            top = np.clip((ys - (Jp['foot']['a'][1] + P + 10)) / 34, 0, 1)
            al *= np.maximum(side, top)
        im.putalpha(Image.fromarray(al.astype(np.uint8)))
        imgs[name] = im
        J[name] = {k: (sh(v) if v is not None else None) for k, v in Jp[name].items()}
    return dict(plain, img=imgs, j=J, pieces=plain['pieces'], scan=True)



def trim_edge(im, px=2):
    """Pull the alpha in by a couple of pixels: the green screen leaves a thin yellow-green
    rim along straight cuts, which shows as a line at the neck, elbow and knee."""
    from PIL import ImageFilter
    a = im.split()[3].filter(ImageFilter.MinFilter(2 * px + 1)).filter(ImageFilter.GaussianBlur(0.6))
    out = im.copy()
    out.putalpha(a)
    return out


class SheetWalker:
    """Draws the sheet's pieces at figure.gait's angles. Same call as figure.walker."""

    def __init__(self, parts_dir, xray_dir=None, squeeze_front=0.62):
        self.rig = self._load(parts_dir, squeeze_front)
        self.xray = self._load(xray_dir, squeeze_front) if xray_dir and os.path.isdir(xray_dir) else None
        self.scan = fit_xray(self.rig, self.xray) if self.xray else None    # bones on the person's joints
        self._cache = {}

    @staticmethod
    def _load(d, squeeze_front):
        rig = json.load(open(os.path.join(d, 'rig.json')))
        imgs, J = {}, {}
        for name, info in rig['pieces'].items():
            im = Image.open(os.path.join(d, name + '.png')).convert('RGBA')
            if name == 'torso' and info.get('front'):
                # a front-view torso on a side-view figure: narrow it so it reads as side on
                w = max(1, int(im.width * squeeze_front))
                im = im.resize((w, im.height), Image.LANCZOS)
                info = dict(info, shoulder=None, front=True)
            im = trim_edge(im)
            J[name] = joints(name, im, info)
            if name == 'torso' and not info.get('front'):
                im = drop_neck(im)
            imgs[name] = im
        rig['img'], rig['j'] = imgs, J
        L = lambda n: math.dist(J[n]['a'], J[n]['b'])
        rig['len'] = {'torso': math.dist(J['torso']['hip'], J['torso']['neck']), 'thigh': L('thigh'),
                      'shin': L('shin'), 'uarm': L('uarm')}
        return rig

    # one piece, rotated by delta (radians, + turns a downward vector toward +x), pivot onto a world point
    def _put(self, layer, im, pivot, delta, at, scale, dark=0.0):
        key = (id(im), round(math.degrees(delta), 1), round(scale, 3), dark)
        hit = self._cache.get(key)
        if hit is None:
            w, h = max(1, int(im.width * scale)), max(1, int(im.height * scale))
            sm = im.resize((w, h), Image.LANCZOS)
            if dark:
                sm = Image.merge('RGBA', (*ImageEnhance.Brightness(sm.convert('RGB')).enhance(1 - dark).split(), sm.split()[3]))
            rot = sm.rotate(math.degrees(delta), resample=Image.BICUBIC, expand=True)
            hit = (rot, sm.size)
            if len(self._cache) > 4000:
                self._cache.clear()
            self._cache[key] = hit
        rot, (w, h) = hit
        px, py = pivot[0] * scale - w / 2, pivot[1] * scale - h / 2
        c, s = math.cos(delta), math.sin(delta)
        rx, ry = px * c + py * s, -px * s + py * c                # same turn as Image.rotate (counter-clockwise on screen)
        layer.alpha_composite(rot, (int(round(at[0] - rx - rot.width / 2)), int(round(at[1] - ry - rot.height / 2))))

    @staticmethod
    def _axis(a, b):
        return math.atan2(b[0] - a[0], b[1] - a[1])

    def pose(self, rig, phase, mood, walk):
        """World joints in sheet pixels, hip at (0, 0), y down; angles from figure.gait's formulas."""
        m = FIG.MOODS.get(mood, FIG.MOODS['steady'])
        P, J, Ln = rig['pieces'], rig['j'], rig['len']
        legs = []
        for off in (0.0, 0.5):
            f = 2 * math.pi * (phase + off)
            if walk:
                th, kn = m['stride'] * math.sin(f), 4 + 55 * max(0.0, math.cos(f + 0.5)) ** 1.6
            else:
                th, kn = (4 if off == 0 else -3), 2
            t, k = math.radians(th), math.radians(th - kn)
            knee = (Ln['thigh'] * math.sin(t), Ln['thigh'] * math.cos(t))
            ankle = (knee[0] + Ln['shin'] * math.sin(k), knee[1] + Ln['shin'] * math.cos(k))
            foot = -0.6 * k if walk else 0.0                       # radians, + tips the toe down
            legs.append({'th': t, 'k': k, 'knee': knee, 'ankle': ankle, 'foot': foot})
        # ground: the lowest sole point of either shoe
        fw, fh = P['foot']['size']
        ja = J['foot']['a']
        low = -1e9
        for leg in legs:
            for cx in (0.05 * fw, 0.95 * fw):
                vx, vy = cx - ja[0], fh - ja[1]
                a = -leg['foot']
                c, s = math.cos(a), math.sin(a)
                low = max(low, leg['ankle'][1] + (-vx * s + vy * c))
        lean = math.radians(m['lean'])
        T = J['torso']
        ax = math.atan2(T['top'][0] - T['hip'][0], T['hip'][1] - T['top'][1])     # piece's own hip-to-shoulders tilt
        d_torso = -(lean - ax)

        def on_torso(pt):
            vx, vy = pt[0] - T['hip'][0], pt[1] - T['hip'][1]
            c, s = math.cos(d_torso), math.sin(d_torso)
            return (vx * c + vy * s, -vx * s + vy * c)
        arms = []
        for off in (0.5, 0.0):
            f = 2 * math.pi * (phase + off)
            a = math.radians((m['swing'] * math.sin(f) if walk else -2) + m['lean'] * 0.4)
            arms.append({'a': a, 'b': a + math.radians(32 if walk else 10)})
        return {'legs': legs, 'arms': arms, 'ground': low, 'd_torso': d_torso,
                'neck': on_torso(T['neck']), 'shoulder': on_torso(T['shoulder']),
                'd_head': -math.radians(m['lean'] + m['head'])}

    def _figure(self, rig, layer, origin, scale, q, mood, far_dark=0.18, head=None):
        J, I = rig['j'], rig['img']
        hip = origin
        W = lambda p: (hip[0] + p[0] * scale, hip[1] + p[1] * scale)

        see_through = bool(rig.get('scan')) or rig is self.xray

        def leg(L, dark):
            # lower leg and foot first, the thigh last: its rounded knee sits over the shin's straight cut.
            # On the scan the foot goes under the shin, so the shin bone runs on into the ankle bones.
            if see_through:
                self._put(layer, I['foot'], J['foot']['a'], -L['foot'], W(L['ankle']), scale, dark)
            self._put(layer, I['shin'], J['shin']['a'], L['k'] - self._axis(J['shin']['a'], J['shin']['b']), W(L['knee']), scale, dark)
            if not see_through:
                self._put(layer, I['foot'], J['foot']['a'], -L['foot'], W(L['ankle']), scale, dark)
            self._put(layer, I['thigh'], J['thigh']['a'], L['th'] - self._axis(J['thigh']['a'], J['thigh']['b']), hip, scale, dark)

        def arm(A, dark):
            sh = W(q['shoulder'])
            ua = rig['len']['uarm'] * scale
            el = (sh[0] + ua * math.sin(A['a']), sh[1] + ua * math.cos(A['a']))
            self._put(layer, I['farm'], J['farm']['a'], A['b'] - self._axis(J['farm']['a'], J['farm']['b']), el, scale, dark)
            self._put(layer, I['uarm'], J['uarm']['a'], A['a'] - self._axis(J['uarm']['a'], J['uarm']['b']), sh, scale, dark)   # elbow cut over the forearm

        if not see_through:
            arm(q['arms'][0], far_dark)
        leg(q['legs'][1], far_dark)
        leg(q['legs'][0], 0.0)               # both legs under the shirt: its hem covers the waistband
        if see_through:                      # the far arm over the legs, so the whole arm shows on the scan
            arm(q['arms'][0], far_dark)
        hname = head if head in I else ('head_' + MOOD_HEAD.get(mood, 'calm'))
        if hname not in I:
            hname = next(n for n in I if n.startswith('head_'))
        under = not rig['pieces']['torso'].get('front')
        if under:                            # the head goes under the torso, so the shirt's collar lies over the neck
            self._put(layer, I[hname], J[hname]['neck'], q['d_head'], W(q['neck']), scale)
        if see_through:                      # on the scan the near arm passes behind the ribs, so the heart shows
            arm(q['arms'][1], 0.0)
        self._put(layer, I['torso'], J['torso']['hip'], q['d_torso'], hip, scale)
        if not under:                        # a front-view torso keeps its own neck top: the head's neck sits over it
            self._put(layer, I[hname], J[hname]['neck_mid'], q['d_head'], W(q['neck']), scale)
        if not see_through:
            arm(q['arms'][1], 0.0)
        return hname

    def height(self, rig):
        P, J = rig['pieces'], rig['j']
        head = next(n for n in P if n.startswith('head_'))
        fh = P['foot']['size'][1]
        nk = J[head]['neck' if not P['torso'].get('front') else 'neck_mid'][1]
        return rig['len']['torso'] + rig['len']['thigh'] + rig['len']['shin'] + (fh - J['foot']['a'][1]) + nk

    def draw(self, out, x, y, hf, phase, mood='steady', walk=True, xray=False, hair=None, flip=False, alpha=1.0, sweat_t=0.0, head=None, scan=None):
        """Like figure.walker: ground point under the hip at (x, y), figure height hf.
        scan=(top, bottom) in frame pixels shows the x-ray sheet inside that band."""
        # the scan always moves on the person's own pose and scale: the bones are fitted to the body
        rig = self.rig
        q = self.pose(rig, phase, mood, walk)
        scale = hf / self.height(rig)
        layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
        origin = (x, y - q['ground'] * scale)
        self._figure(self.scan if (xray and self.scan) else rig, layer, origin, scale, q, mood, head=head)
        if scan and self.scan and not xray:
            xl = Image.new('RGBA', out.size, (0, 0, 0, 0))
            self._figure(self.scan, xl, origin, scale, q, mood)
            box = layer.getbbox()
            # a soft band: person and bones cross-fade over a few pixels instead of a hard cut
            feather = max(6.0, 0.012 * out.height)
            ys = np.arange(out.height, dtype=np.float32)
            inside = np.clip((np.minimum(ys - scan[0], scan[1] - ys) + feather / 2) / feather, 0, 1)[:, None]
            la = np.asarray(layer.split()[3]).astype(np.float32)
            xa = np.asarray(xl.split()[3]).astype(np.float32)
            layer.putalpha(Image.fromarray((la * (1 - inside)).astype(np.uint8)))
            xl.putalpha(Image.fromarray((xa * inside).astype(np.uint8)))
            layer.alpha_composite(xl)
            # a thin scan glow along each edge, only where the edge crosses the body
            if box:
                glow = Image.new('RGBA', out.size, (0, 0, 0, 0))
                gd = ImageDraw.Draw(glow)
                for e in (e for e in scan if box[1] <= e <= box[3]):
                    for w, al in ((9, 45), (4, 90), (1, 200)):
                        gd.line((box[0] - 30, e, box[2] + 30, e), fill=(140, 220, 255, al), width=w)
                layer.alpha_composite(glow)
        if flip:
            layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
        if alpha < 1:
            layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
        out.alpha_composite(layer)
        P = rig['pieces']
        return {'head': (origin[0] + q['neck'][0] * scale, origin[1] + q['neck'][1] * scale - 0.5 * hf * 0.2),
                'heart': (origin[0] + q['shoulder'][0] * scale, origin[1] + (q['shoulder'][1] + 0.25 * rig['len']['torso']) * scale),
                'thigh': (origin[0] + q['legs'][0]['knee'][0] * 0.5 * scale, origin[1] + q['legs'][0]['knee'][1] * 0.5 * scale),
                'calf': (origin[0] + (q['legs'][0]['knee'][0] + q['legs'][0]['ankle'][0]) * 0.5 * scale,
                         origin[1] + (q['legs'][0]['knee'][1] + q['legs'][0]['ankle'][1]) * 0.5 * scale)}

    def use(self):
        """Swap figure.walker for this one, so every scene draws the sheet character."""
        FIG.walker = self.draw
        return self



def from_dir(d):
    """A SheetWalker from a folder holding walker.png (and walker_xray.png). The pieces are cut
    into walker-parts/ and walker_xray-parts/ beside them the first time."""
    parts = {}
    for stem in ('walker', 'walker_xray'):
        out = os.path.join(d, stem + '-parts')
        if not os.path.isfile(os.path.join(out, 'rig.json')) and os.path.isfile(os.path.join(d, stem + '.png')):
            cut(os.path.join(d, stem + '.png'), out)
        parts[stem] = out
    return SheetWalker(parts['walker'], parts['walker_xray'])


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'cut':
        r = cut(sys.argv[2], sys.argv[3])
        print(json.dumps({k: v['size'] for k, v in r['pieces'].items()}))
    else:
        print(__doc__)
