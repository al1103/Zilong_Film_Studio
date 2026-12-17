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
    """The round grey patch some sheets draw where the arm meets the torso."""
    a = rgb.astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    grey = mask & (np.abs(r - g) < 14) & (np.abs(g - b) < 22) & (r > 120) & (r < 205)
    if grey.sum() < 0.01 * mask.sum():
        return None
    ys, xs = np.nonzero(grey)
    return (float(xs.mean()), float(ys.mean())), grey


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
                shirt = np.median(a[p['mask'] & ~grey][..., :3], axis=0)
                a[grey, :3] = shirt.astype(np.uint8)
        Image.fromarray(a, 'RGBA').save(os.path.join(out_dir, name + '.png'))
        mask = p['mask']
        info = {'size': [x1 - x0, y1 - y0], 'top': end_centre(mask, True), 'bot': end_centre(mask, False)}
        if name == 'torso':
            g = grey_mark(rgb[y0:y1, x0:x1], mask)
            info['shoulder'] = list(g[0]) if g else [info['top'][0], 0.16 * (y1 - y0)]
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
class SheetWalker:
    """Draws the sheet's pieces at figure.gait's angles. Same call as figure.walker."""

    def __init__(self, parts_dir, xray_dir=None, squeeze_front=0.62):
        self.rig = self._load(parts_dir, squeeze_front)
        self.xray = self._load(xray_dir, squeeze_front) if xray_dir and os.path.isdir(xray_dir) else None
        self._cache = {}

    @staticmethod
    def _load(d, squeeze_front):
        rig = json.load(open(os.path.join(d, 'rig.json')))
        imgs = {}
        for name, info in rig['pieces'].items():
            im = Image.open(os.path.join(d, name + '.png')).convert('RGBA')
            if name == 'torso' and info.get('front'):
                # a front-view torso on a side-view figure: narrow it so it reads as side on
                w = max(1, int(im.width * squeeze_front))
                k = w / im.width
                im = im.resize((w, im.height), Image.LANCZOS)
                for j in ('top', 'bot', 'shoulder'):
                    info[j] = [info[j][0] * k, info[j][1]]
                info['shoulder'][0] = info['top'][0]
            imgs[name] = im
        rig['img'] = imgs
        P = rig['pieces']
        L = lambda n: math.dist(P[n]['top'], P[n]['bot'])
        rig['len'] = {'torso': math.dist(P['torso']['bot'], P['torso']['top']), 'thigh': L('thigh'),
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
    def _axis(info):
        (tx, ty), (bx, by) = info['top'], info['bot']
        return math.atan2(bx - tx, by - ty)

    def pose(self, rig, phase, mood, walk):
        """World joints in sheet pixels, hip at (0, 0), y down; angles from figure.gait's formulas."""
        m = FIG.MOODS.get(mood, FIG.MOODS['steady'])
        P, Ln = rig['pieces'], rig['len']
        legs = []
        for off in (0.0, 0.5):
            f = 2 * math.pi * (phase + off)
            if walk:
                th, kn = m['stride'] * math.sin(f), 4 + 55 * max(0.0, math.cos(f + 0.5)) ** 1.6
            else:
                th, kn = (5 if off == 0 else -5), 3
            t, k = math.radians(th), math.radians(th - kn)
            knee = (Ln['thigh'] * math.sin(t), Ln['thigh'] * math.cos(t))
            ankle = (knee[0] + Ln['shin'] * math.sin(k), knee[1] + Ln['shin'] * math.cos(k))
            foot = -0.6 * k if walk else 0.0                       # radians, + tips the toe down
            legs.append({'th': t, 'k': k, 'knee': knee, 'ankle': ankle, 'foot': foot})
        # ground: the lowest sole point of either shoe
        fi = P['foot']
        fw, fh = fi['size']
        low = -1e9
        for leg in legs:
            for cx in (0.05 * fw, 0.95 * fw):
                vx, vy = cx - fi['top'][0], fh - fi['top'][1]
                a = -leg['foot']
                c, s = math.cos(a), math.sin(a)
                y = leg['ankle'][1] + (-vx * s + vy * c)
                low = max(low, y)
        lean = math.radians(m['lean'])
        T = P['torso']
        ax = math.atan2(T['top'][0] - T['bot'][0], T['bot'][1] - T['top'][1])   # piece's own hip-to-neck tilt
        d_torso = -(lean - ax)
        def on_torso(pt):
            vx, vy = pt[0] - T['bot'][0], pt[1] - T['bot'][1]
            c, s = math.cos(d_torso), math.sin(d_torso)
            return (vx * c + vy * s, -vx * s + vy * c)
        arms = []
        for off in (0.5, 0.0):
            f = 2 * math.pi * (phase + off)
            a = math.radians((m['swing'] * math.sin(f) if walk else 0) + m['lean'] * 0.4)
            arms.append({'a': a, 'b': a + math.radians(32 if walk else 12)})
        return {'legs': legs, 'arms': arms, 'ground': low, 'd_torso': d_torso,
                'neck': on_torso(T['top']), 'shoulder': on_torso(T['shoulder']),
                'd_head': -math.radians(m['lean'] + m['head'])}

    def _figure(self, rig, layer, origin, scale, q, mood, far_dark=0.18, head=None):
        P, I = rig['pieces'], rig['img']
        hip = origin
        W = lambda p: (hip[0] + p[0] * scale, hip[1] + p[1] * scale)

        def inset(name, k):
            # the child piece reaches a little inside its parent, so no gap opens at the joint
            (x, y), h = P[name]['top'], P[name]['size'][1]
            return (x, y + k * h)

        def leg(L, dark):
            # lower leg and foot first, the thigh last: its straight cut sits over the knee
            self._put(layer, I['shin'], inset('shin', 0.05), L['k'] - self._axis(P['shin']), W(L['knee']), scale, dark)
            self._put(layer, I['foot'], inset('foot', 0.12), -L['foot'], W(L['ankle']), scale, dark)
            self._put(layer, I['thigh'], P['thigh']['top'], L['th'] - self._axis(P['thigh']), hip, scale, dark)

        def arm(A, dark):
            sh = W(q['shoulder'])
            ua = math.dist(P['uarm']['top'], P['uarm']['bot']) * scale
            el = (sh[0] + ua * math.sin(A['a']), sh[1] + ua * math.cos(A['a']))
            self._put(layer, I['farm'], inset('farm', 0.04), A['b'] - self._axis(P['farm']), el, scale, dark)
            self._put(layer, I['uarm'], P['uarm']['top'], A['a'] - self._axis(P['uarm']), sh, scale, dark)   # elbow cut over the forearm

        see_through = rig is self.xray
        arm(q['arms'][0], far_dark)
        leg(q['legs'][1], far_dark)
        if see_through:                      # on the scan the near arm passes behind the ribs, so the heart shows
            arm(q['arms'][1], 0.0)
        self._put(layer, I['torso'], P['torso']['bot'], q['d_torso'], hip, scale)
        leg(q['legs'][0], 0.0)
        hname = head if head in I else ('head_' + MOOD_HEAD.get(mood, 'calm'))
        if hname not in I:
            hname = next(n for n in I if n.startswith('head_'))
        neck = W(q['neck'])
        H = P[hname]
        self._put(layer, I[hname], (H['bot'][0], H['bot'][1] - 0.04 * H['size'][1]), q['d_head'], (neck[0], neck[1] + 0.04 * H['size'][1] * scale), scale)
        if not see_through:
            arm(q['arms'][1], 0.0)
        return hname

    def height(self, rig):
        P = rig['pieces']
        head = next(n for n in P if n.startswith('head_'))
        return rig['len']['torso'] + rig['len']['thigh'] + rig['len']['shin'] + P['foot']['size'][1] * 0.6 + P[head]['size'][1] * 0.92

    def draw(self, out, x, y, hf, phase, mood='steady', walk=True, xray=False, hair=None, flip=False, alpha=1.0, sweat_t=0.0, head=None, scan=None):
        """Like figure.walker: ground point under the hip at (x, y), figure height hf.
        scan=(top, bottom) in frame pixels shows the x-ray sheet inside that band."""
        rig = self.xray if (xray and self.xray) else self.rig
        q = self.pose(rig, phase, mood, walk)
        scale = hf / self.height(rig)
        layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
        origin = (x, y - q['ground'] * scale)
        self._figure(rig, layer, origin, scale, q, mood, head=head)
        if scan and self.xray and not xray:
            xr = self.xray
            qx = self.pose(xr, phase, mood, walk)
            sx = hf / self.height(xr)
            xl = Image.new('RGBA', out.size, (0, 0, 0, 0))
            self._figure(xr, xl, (x, y - qx['ground'] * sx), sx, qx, mood)
            band = Image.new('L', out.size, 0)
            ImageDraw.Draw(band).rectangle((0, int(scan[0]), out.width, int(scan[1])), fill=255)
            keep = Image.new('L', out.size, 255)
            ImageDraw.Draw(keep).rectangle((0, int(scan[0]), out.width, int(scan[1])), fill=0)
            la = layer.split()[3]
            layer.putalpha(Image.fromarray(np.minimum(np.asarray(la), np.asarray(keep))))
            xa = xl.split()[3]
            xl.putalpha(Image.fromarray(np.minimum(np.asarray(xa), np.asarray(band))))
            layer.alpha_composite(xl)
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


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'cut':
        r = cut(sys.argv[2], sys.argv[3])
        print(json.dumps({k: v['size'] for k, v in r['pieces'].items()}))
    else:
        print(__doc__)
