"""Lays the puppet and its shadow onto the Blender plates; frames inside story.FULL are taken from their renders.

The shadow is computed, not rendered: the card's corners are thrown along the sun direction onto the wall
(y=0) and the floor (z=0), the sprite's outline is warped there, and the sun-off plate shows through it.
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B  # noqa: E402

SUN = np.array(B.SUN_DIR, float) / np.linalg.norm(B.SUN_DIR)
SRC = [(0, 0), (B.CANVAS_W, 0), (B.CANVAS_W, B.CANVAS_H), (0, B.CANVAS_H)]


def camera(pos, look, lens, w, h):
    """World point -> pixel, matching Blender's camera (36 mm sensor across the width)."""
    pos = np.array(pos, float)
    f = np.array(look, float) - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    fpx = lens / 36 * w

    def project(p):
        v = np.array(p, float) - pos
        z = v @ f
        return (w / 2 + fpx * (v @ r) / z, h / 2 - fpx * (v @ u) / z)
    return project


def move(shot, t):
    start, end = shot['t']
    u = (t - start) / (end - start)
    k = B.ease(u) * 0.75 + 0.25 * u
    pos = [shot['frm'][i] + (shot['to'][i] - shot['frm'][i]) * k for i in range(3)]
    look = shot['look']
    if shot.get('look_to'):
        look = [look[i] + (shot['look_to'][i] - look[i]) * B.ease(u) for i in range(3)]
    return pos, look


def coeffs(dst, src):
    """PIL perspective coefficients mapping output (dst) pixels back to source pixels."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float))


class Composer:
    def __init__(self, story, work, out_size=(1920, 1080)):
        self.story, self.work, self.size = story, work, out_size
        self.mpp = B.metres_per_pixel(story)
        with open(os.path.join(work, 'frames.json')) as f:
            self.frames = json.load(f)
        self._sprites, self._plate = {}, (None, None)

    def sprite(self, p):
        if p not in self._sprites:
            self._sprites[p] = Image.open(p).convert('RGBA')
        return self._sprites[p]

    def plate(self, n):
        if self._plate[0] != n:
            pair = tuple(np.asarray(Image.open(os.path.join(self.work, 'plates', f'{n:02d}_{tag}.png')).convert('RGB'),
                                    np.float32) for tag in ('lit', 'dark'))
            self._plate = (n, pair)
        return self._plate[1]

    def card_points(self, x, lift):
        w, h = B.CANVAS_W * self.mpp, B.CANVAS_H * self.mpp
        z0 = -(B.CANVAS_H - B.GROUND) * self.mpp + lift
        y = B.ACTOR_Y
        return [(x - w / 2, y, z0 + h), (x + w / 2, y, z0 + h), (x + w / 2, y, z0), (x - w / 2, y, z0)]

    def shadow_mask(self, sp, x, lift, proj, size):
        al = sp.split()[3]
        pts = [np.array(p) for p in self.card_points(x, lift)]
        wall = [p + SUN * ((0.0 - p[1]) / SUN[1]) for p in pts]          # card thrown onto the wall plane
        floor = [p + SUN * (p[2] / -SUN[2]) for p in pts]                # and onto the floor plane
        out = np.zeros((size[1], size[0]), np.float32)
        line = proj((x, 0.0, 0.0))[1]                                    # where wall meets floor on screen
        for quad, keep in ((wall, 'above'), (floor, 'below')):
            dst = [proj(q) for q in quad]
            m = np.asarray(al.transform(size, Image.PERSPECTIVE, coeffs(dst, SRC), Image.BILINEAR), np.float32) / 255
            y = int(min(max(line, 0), size[1]))
            m = m.copy()
            if keep == 'above':
                m[y:] = 0
            else:
                m[:y] = 0
            out = np.maximum(out, m)
        soft = Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6 * size[0] / 1920))
        return np.asarray(soft, np.float32) / 255

    def frame(self, i):
        story = self.story
        t = i / B.FPS
        n = B.shot_at(story.SHOTS, t)
        shot = story.SHOTS[n]
        if B.is_full(story, t):
            path = os.path.join(self.work, 'render', f'{i:04d}.png')
            return Image.open(path).convert('RGB').resize(self.size, Image.LANCZOS)
        lit, dark = self.plate(n)
        H, W = lit.shape[:2]
        proj = camera(shot['frm'], shot['look'], shot['lens'], W, H)
        g, ac = self.frames[i]['shadow'], self.frames[i]['actor']
        M = self.shadow_mask(self.sprite(g['png']), g['x'], g['y'], proj, (W, H))[..., None]
        img = lit * (1 - M) + dark * M
        img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
        # contact shade
        y = B.ACTOR_Y
        k = 1 / (1 + 1.6 * ac['y'])
        cx, cy = proj((ac['x'], y, 0.0))
        rx = proj((ac['x'] + 0.34 * k, y, 0.0))[0] - cx
        ry = abs(proj((ac['x'], y + 0.16 * k, 0.0))[1] - cy) + 2
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((cx - rx * 0.8, cy - ry * 0.8, cx + rx * 0.8, cy + ry * 0.8),
                                   fill=(60, 24, 20, int(150 * k)))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(float(max(2, rx * 0.12)))))
        dst = [proj(p) for p in self.card_points(ac['x'], ac['y'])]
        img.alpha_composite(self.sprite(ac['png']).transform((W, H), Image.PERSPECTIVE, coeffs(dst, SRC), Image.BICUBIC))
        # the camera move, as a zoom and pan of the finished picture
        pos, look = move(shot, t)
        now = camera(pos, look, shot['lens'], W, H)
        ref = [(look[0] - 0.8, -0.6, look[2]), (look[0] + 0.8, -0.6, look[2])]
        q0 = [proj(p) for p in ref]
        q1 = [now(p) for p in ref]
        z = max(1.0, (q1[1][0] - q1[0][0]) / (q0[1][0] - q0[0][0]))
        tx = q1[0][0] - z * q0[0][0]
        ty = q1[0][1] - z * q0[0][1]
        hit = B.shaking(story, t)
        if hit:
            random.seed(i)
            s = hit * 0.012 * W
            z = max(z, 1.03)
            tx += random.uniform(-s, s) - 0.015 * W
            ty += random.uniform(-s, s) - 0.015 * H
        cw, ch = W / z, H / z
        x0 = min(max(-tx / z, 0), W - cw)
        y0 = min(max(-ty / z, 0), H - ch)
        return img.convert('RGB').resize(self.size, Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
