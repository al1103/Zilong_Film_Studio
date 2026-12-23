"""town.py — render an "Ở thị trấn này..." episode (docs/town-stories.md) in Blender.

The town of Gạch Hồng and its cast are built once in code: blocky R6-style people (head, torso,
two arms, two legs, a face decal), tube houses with tiled roofs, a pink-brick square with a banyan
tree, the ward loudspeaker, a school, a café, a bus, a gate. Nothing comes from Roblox or any other
channel. Each episode only re-stages it: who stands where doing what, a few props, the light, the
camera. Every pose and camera is a pure function of time, so any frame renders alone.

Input is the timeline written by tools/town/episode.mjs (shots with start/end and their staging).

  blender -b --factory-startup --python tools/town/town.py -- --timeline tl.json --faces DIR --out DIR \
      [--res 720 1280] [--samples 16] [--engine EEVEE] [--frames 0-99] [--step 2] [--preview]

--preview renders one frame per shot (shot-01.png ...) for the look sheet; --step 2 renders every
other frame (animation on twos) and compose.py holds each one twice.
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'blocky'))
from kit import *  # noqa: E402,F401,F403  shared people, meshes, poses, grade
sys.path.insert(0, os.path.join(ROOT, 'tools', 'town'))
import things as TH  # noqa: E402  props an episode brings (town.things)
BIBLE = json.load(open(os.path.join(ROOT, 'shotcraft', 'town-bible.json')))
PLACES = {k: tuple(v['at']) for k, v in BIBLE['town']['places'].items()}

# stool rings around the banyan: (radius, count); slot 0 (inner ring, angle 0) is the gap
RINGS = [(5.5, 25), (7.5, 33), (9.5, 42)]
CHAIN_Z = SEAT + 0.28  # the chain lies across the seats
STEP_TOP = 1.0         # Bi's front step

# what an episode changes in the fixed town (brief.town; defaults are the first episode, "Ghế của bà")
SETUP = {}
THINGS = {}   # id -> brief entry, with 'home' (x, y, z) and 'obj' (root empty)


def setup(key, default):
    v = SETUP.get(key)
    return default if v is None else v


def board_setup():
    b = dict(head='ĐẾM NGÀY', reveal='CHỜ BÀ VỀ', count='14.610 NGÀY', spin=dict(to=14610, suffix=' NGÀY'),
             tick=['14.609 NGÀY', '14.610 NGÀY'])
    b.update(SETUP.get('board') or {})
    return b


def sign_size(body, width=4.2, size=0.95):
    return min(size, width / max(1, 0.62 * len(body)))


def stool_slots():
    out = []
    for r, n in RINGS:
        for k in range(n):
            a = 2 * math.pi * k / n
            out.append((r * math.cos(a), r * math.sin(a), math.degrees(a)))
    return out


SLOTS = stool_slots()
RING_START = [sum(n for _, n in RINGS[:i]) for i in range(len(RINGS))]


# ---------------------------------------------------------------- the town
HOUSE_COLS = [(0.98, 0.84, 0.45), (0.62, 0.88, 0.8), (0.98, 0.7, 0.66), (0.62, 0.78, 0.95), (0.96, 0.94, 0.86),
              (0.85, 0.75, 0.95), (0.7, 0.9, 0.6)]


def build_house(name, x, y_front, side, w, h, col, rng, shopfront=None):
    """side +1: north row (front faces -y), -1: south row (front faces +y)."""
    d = 10
    cy = y_front + side * d / 2
    wall = mat(f'wall{col}', col, 0.85)
    box(f'{name}_body', (w, d, h), (x, cy, h / 2), wall, bevel=0.15)
    roof = mat('roof', (0.82, 0.33, 0.2), 0.7)
    prism(f'{name}_roof', w + 0.6, d + 1.0, 2.6, (x, cy, h), roof, rot=(0, 0, 0))
    box(f'{name}_eave', (w + 0.8, 0.6, 0.35), (x, y_front - side * 0.3, h), roof, bevel=0.08)
    glass = mat('glass', (0.10, 0.16, 0.26), 0.06, spec=0.9, plain=True)   # real glazing: dark, glossy, reflects sky/lights
    frame = mat('frame', (0.97, 0.97, 0.95), 0.6)
    fy = y_front - side * 0.08
    floors, balconies = int(h // 4.2), []
    for fl in range(1, floors):
        z = fl * 4.2 + 1.8
        for k in range(2 if w > 7 else 1):
            wx = x + ((k - 0.5) * w * 0.45 if w > 7 else 0)
            box(f'{name}_win{fl}{k}', (1.9, 0.25, 2.2), (wx, fy, z), frame, bevel=0.06)
            box(f'{name}_glass{fl}{k}', (1.5, 0.3, 1.8), (wx, fy - side * 0.03, z), glass, bevel=0.0)
        if rng.random() < 0.6:
            box(f'{name}_balc{fl}', (w * 0.8, 1.3, 0.25), (x, y_front - side * 0.65, fl * 4.2), frame, bevel=0.05)
            box(f'{name}_rail{fl}', (w * 0.8, 0.12, 1.0), (x, y_front - side * 1.25, fl * 4.2 + 0.6), mat('rail', (0.2, 0.55, 0.4)), bevel=0.03)
            balconies.append(fl)
    door = mat('door', (0.45, 0.28, 0.18), 0.6)
    if shopfront:
        box(f'{name}_shop', (w * 0.8, 0.3, 3.0), (x, fy, 1.6), glass, bevel=0.05)
        box(f'{name}_awning', (w * 0.9, 2.4, 0.25), (x, y_front - side * 1.2, 3.6), shopfront, bevel=0.05,
            rot=(side * math.radians(-14), 0, 0))
    else:
        box(f'{name}_door', (1.8, 0.3, 3.0), (x, fy, 1.5), door, bevel=0.05)
    if DT.on():
        house_detail(name, x, y_front, side, w, h, col, shopfront, balconies)


def house_detail(name, x, y_front, side, w, h, col, shopfront, balconies=()):
    """What a plain block house lacks (owner 23/12 "Nâng cả ba loại"): plinth, floor bands, window bars, sills,
    curtains and shutters, door panels, a step, a lamp, pots of plants, an air conditioner, a drain pipe,
    balcony balusters, ridge tiles, an aerial. One mesh per house, its own seed (the town's rng is untouched)."""
    r = random.Random(name)
    white, green = mat('frame', (0.97, 0.97, 0.95), 0.6), mat('rail', (0.2, 0.55, 0.4))
    dark = mat('ironwork', (0.16, 0.2, 0.22), 0.45)
    mats = [white, green, mat('plinth', tuple(c * 0.72 for c in col), 0.85), dark, mat('acunit', (0.9, 0.9, 0.88), 0.5),
            mat('terracotta', (0.72, 0.38, 0.24), 0.8), mat('plant', (0.28, 0.58, 0.26), 0.8),
            mat('curtain', r.choice([(0.95, 0.88, 0.7), (0.85, 0.9, 0.95), (0.95, 0.78, 0.72)]), 0.8),
            mat('doorpanel', (0.36, 0.21, 0.13), 0.6), mat('brass', (0.86, 0.72, 0.36), 0.28, metal=0.8),
            mat('flower', r.choice([(0.95, 0.4, 0.5), (0.98, 0.75, 0.2), (0.9, 0.45, 0.85)]), 0.6), mat('roof', (0.82, 0.33, 0.2), 0.7),
            mat('sconce', (1.0, 0.9, 0.65), 0.3, emit=0.8),
            mat('railpanel', (0.13, 0.42, 0.30), 0.6)]
    P = []

    def add(size, dx, out, z, k, rot=(0, 0, 0)):      # out: distance in front of the wall
        P.append((size, (dx, -side * out, z), k, rot))
    add((w + 0.12, 0.18, 0.85), 0, 0.02, 0.42, 2)
    for dx in (-w / 2 + 0.28, w / 2 - 0.28):
        add((0.42, 0.14, h), dx, 0.02, h / 2, 0)                                       # corner pilasters
    for fl in balconies:                                                                # rail: cap, posts, pressed panels, brackets
        z, n, bw = fl * 4.2 + 0.6, max(4, round(w * 0.8 / 1.15)), w * 0.8
        add((bw + 0.12, 0.24, 0.12), 0, 1.25, z + 0.54, 0)
        for q in range(n + 1):
            add((0.10, 0.17, 1.0), -bw / 2 + 0.05 + q * (bw - 0.1) / n, 1.26, z, 1)
        for q in range(n):
            cx = -bw / 2 + 0.05 + (q + 0.5) * (bw - 0.1) / n
            add((bw / n - 0.32, 0.05, 0.62), cx, 1.305, z - 0.02, 13)
            add((0.20, 0.06, 0.20), cx, 1.315, z - 0.02, 1, (0, 45, 0))
        for dx in (-bw * 0.36, bw * 0.36):
            add((0.18, 1.0, 0.16), dx, 0.55, z - 0.82, 0)
    floors = int(h // 4.2)
    for fl in range(1, floors):
        add((w + 0.1, 0.24, 0.2), 0, 0.03, fl * 4.2 - 0.25, 0)
        z = fl * 4.2 + 1.8
        for k in range(2 if w > 7 else 1):
            wx = (k - 0.5) * w * 0.45 if w > 7 else 0
            add((2.2, 0.42, 0.14), wx, 0.2, z - 1.14, 0)                               # sill
            add((0.09, 0.08, 1.8), wx, 0.28, z, 0)                                     # bars
            add((1.5, 0.08, 0.09), wx, 0.28, z + 0.25, 0)
            for s2 in (-1, 1):
                add((0.34, 0.05, 1.72), wx + s2 * 0.56, 0.245, z, 7)                    # curtains
                if k == 0 and s2 < 0 or k == 1 and s2 > 0:
                    add((0.62, 0.12, 2.2), wx + s2 * 1.27, 0.16, z, 1)                  # shutters
                    for q in range(7):
                        add((0.5, 0.05, 0.05), wx + s2 * 1.27, 0.24, z - 0.9 + q * 0.3, 3)
            if r.random() < 0.45:
                add((1.7, 0.34, 0.3), wx, 0.42, z - 0.95, 5)                            # flower box
                for q in range(6):
                    add((0.34, 0.34, 0.34), wx - 0.7 + q * 0.28, 0.44, z - 0.72 + 0.08 * (q % 2), 6, (20 * q, 10, 35 * q))
                    if q % 2:
                        add((0.16, 0.16, 0.16), wx - 0.7 + q * 0.28, 0.6, z - 0.56, 10, (30, 20 * q, 10))
    if not shopfront:
        for dx in (-0.42, 0.42):
            for z, hh in ((0.8, 0.95), (2.05, 1.2)):
                add((0.62, 0.08, hh), dx, 0.24, z, 8)
        add((0.12, 0.14, 0.12), 0.68, 0.32, 1.45, 9)
        add((2.2, 0.16, 0.16), 0, 0.22, 3.08, 0)
        for dx in (-1.02, 1.02):
            add((0.16, 0.16, 3.0), dx, 0.22, 1.5, 0)
        add((2.4, 0.9, 0.2), 0, 0.5, 0.1, 2)
        add((0.26, 0.26, 0.4), 1.5, 0.28, 2.7, 12)
        add((0.7, 0.05, 0.36), -1.55, 0.14, 2.6, 4)
        for dx in (-2.2, 2.3):
            if r.random() < 0.75:
                add((0.62, 0.62, 0.55), dx, 0.65, 0.28, 5)
                for q in range(6):
                    a = q * 1.05
                    add((0.16, 0.6, 0.16), dx + 0.22 * math.cos(a), 0.65 + 0.22 * math.sin(a), 0.85 + 0.1 * (q % 3), 6,
                        (50, 0, math.degrees(a)))
                add((0.5, 0.5, 0.5), dx, 0.65, 0.78, 6, (20, 30, 15))
    else:
        for q in range(5):
            add((0.1, 0.08, 3.0), (q - 2) * w * 0.19, 0.26, 1.6, 0)
        add((w * 0.8, 0.08, 0.1), 0, 0.26, 2.3, 0)
        add((w * 0.82, 0.3, 0.5), 0, 0.2, 0.3, 2)
    ux = r.choice((-1, 1)) * (w / 2 - 0.62)
    add((0.15, 0.15, h), ux, 0.18, h / 2, 4)                                            # drain pipe
    for q in range(int(h // 2.1)):
        add((0.26, 0.2, 0.08), ux, 0.18, 1.0 + q * 2.1, 3)
    if floors > 1:
        fl = r.randrange(1, floors)
        add((1.05, 0.6, 0.72), 0, 0.42, fl * 4.2 + 3.35, 4)                              # air conditioner
        for q in range(4):
            add((0.6, 0.05, 0.05), -0.14, 0.74, fl * 4.2 + 3.15 + q * 0.13, 3)
    add((w + 0.7, 0.42, 0.3), 0, -5.0, h + 2.55, 11)                                     # ridge
    if r.random() < 0.5:
        add((0.07, 0.07, 2.2), w * 0.28, -4.0, h + 3.0, 3)
        for q in range(4):
            add((0.9 - q * 0.15, 0.05, 0.05), w * 0.28, -4.0, h + 3.4 + q * 0.2, 3)
    DT.multibox(f'{name}_detail', P, mats, loc=(x, y_front, 0), bevel=0.02)


def street_detail():
    """Kerbs, drain covers, fallen leaves under the banyan, sagging cables between the lamp posts."""
    r = random.Random(23)
    kerb, iron = mat('step', (0.78, 0.76, 0.74), 0.8), mat('drain', (0.2, 0.21, 0.24), 0.5)
    leafs = [mat('fall1', (0.80, 0.62, 0.26), 0.8), mat('fall2', (0.46, 0.58, 0.28), 0.8)]
    P = [((150, 0.5, 0.16), (0, y, 0.05), 0) for y in (-17.4, 17.4)]
    for x in range(-60, 61, 15):
        for y in (-16.7, 16.7):
            P.append(((1.5, 0.8, 0.05), (x, y, 0.02), 1))
            P += [((0.1, 0.7, 0.03), (x - 0.6 + q * 0.2, y, 0.05), 0) for q in range(7)]
    for _ in range(170):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(2.5, 16)
        s = r.uniform(0.16, 0.3)
        P.append(((s * 1.6, s, 0.03), (d * math.cos(a), d * math.sin(a), 0.085), r.choice((2, 3)), (r.uniform(-8, 8), r.uniform(-8, 8), r.uniform(0, 180))))
    DT.multibox('street_detail', P, [kerb, iron, *leafs], bevel=0)
    # cables: a shallow parabola of short straight pieces, thin and dark, above the actors
    C, xs = [], (-58, -34, PLACES['pho'][0] + 1.5, 34, 58)
    for y in (12.0, -12.0):
        for a, b in zip(sorted(xs), sorted(xs)[1:]):
            for dz, sag in ((7.75, 0.9), (7.5, 1.25)):
                n = 12
                pts = [(a + (b - a) * k / n, dz - sag * (1 - (2 * k / n - 1) ** 2)) for k in range(n + 1)]
                for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                    C.append(((math.hypot(x1 - x0, z1 - z0) + 0.02, 0.035, 0.035), ((x0 + x1) / 2, y, (z0 + z1) / 2), 0,
                              (0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), 0)))
    DT.no_shadow(DT.multibox('cables', C, [mat('cable', (0.14, 0.15, 0.18), 0.6)], bevel=0))


def cart_detail(x, y):
    """The noodle cart: tin top, panelled sides, a hatch, wheels, a glass case of herbs, bowls, a pot lid."""
    mats = [mat('trim', (0.80, 0.82, 0.84), 0.35, metal=0.7), mat('cartpanel', (0.86, 0.30, 0.24), 0.6), mat('ironwork', (0.16, 0.2, 0.22), 0.45),
            mat('plant', (0.28, 0.58, 0.26), 0.8), mat('bowl', (0.93, 0.95, 0.98), 0.3), mat('bowlrim', (0.22, 0.42, 0.72), 0.4),
            mat('wood_d', (0.42, 0.27, 0.16), 0.7)]
    P = [((3.6, 2.0, 0.12), (0, 0, 1.33), 0), ((3.5, 1.9, 0.22), (0, 0, -1.15), 2)]
    for s in (-1, 1):
        P += [((1.0, 0.06, 1.5), (dx, s * 0.92, 0.12), 1) for dx in (-1.1, 0.0, 1.1)] + [((1.02, 0.05, 0.08), (dx, s * 0.94, -0.42), 2) for dx in (-1.1, 0, 1.1)]
        P += [((0.06, 1.4, 1.5), (s * 1.72, 0, 0.12), 1), ((0.16, 0.08, 0.16), (0.36, s * 0.97, 0.3), 0)]
        P += [((0.62, 0.16, 0.62), (dx, s * 0.95, -1.0), 2, (0, a, 0)) for dx in (-1.05, 1.05) for a in (0, 45)]
        P += [((0.07, 0.07, 0.95), (0.55 + dx, s * 0.75, 1.86), 0) for dx in (0.0, 1.05)]
    P += [((1.2, 1.65, 0.08), (1.07, 0, 2.36), 0), ((1.1, 1.5, 0.1), (1.07, 0, 1.45), 6)]
    for q in range(5):
        P.append(((0.3, 0.26, 0.26), (0.7 + 0.19 * q, 0.4 * math.sin(q * 2.1), 1.62), 3, (20 * q, 15, 40 * q)))
    for q in range(4):
        P += [((0.5, 0.5, 0.11), (0.12, -0.55, 1.46 + 0.13 * q), 4), ((0.53, 0.53, 0.03), (0.12, -0.55, 1.52 + 0.13 * q), 5)]
    P += [((1.3, 1.3, 0.08), (-0.7, 0, 2.53), 0, (0, 0, 22)), ((0.3, 0.12, 0.14), (-0.7, 0, 2.62), 2)]
    DT.multibox('cart_detail', P, mats, loc=(x, y, 1.3), bevel=0.02)


def leaf_clumps(parent, size, m, seed):
    """Small leaf blocks standing out of a crown block, so its outline is not a clean cube."""
    r = random.Random(seed)
    P = []
    for _ in range(34):
        ax, sg = r.randrange(3), r.choice((-1, 1))
        c = [r.uniform(-0.46, 0.46) * size[i] for i in range(3)]
        c[ax] = sg * size[ax] * 0.47
        s = r.uniform(0.5, 1.15)
        P.append(((s, s * r.uniform(0.7, 1.1), s * 0.6), tuple(c), 0, tuple(r.uniform(-40, 40) for _ in range(3))))
    return DT.multibox(f'{parent.name}_leaves', P, [m], parent, bevel=0.08)


def build_town(rng):
    W = {}
    # ground, plaza, street
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, -0.02))
    g = bpy.context.active_object
    g.data.materials.append(mat('grass', (0.48, 0.72, 0.36), 0.9))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.0))
    st = bpy.context.active_object
    st.scale = (150, 36, 1)
    # bake the scale into the mesh: brick_mat reads object coordinates, and on an unscaled 1x1 plane
    # the whole street was a single giant brick (flat mauve ground on every street/bus shot)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    st.data.materials.append(DT.surface(brick_mat('street', (0.86, 0.62, 0.6), (0.8, 0.55, 0.55), (0.90, 0.82, 0.78), 0.35), 'paving'))
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=17.5, depth=0.12, location=(0, 0, 0.0))
    pl = bpy.context.active_object
    pl.data.materials.append(DT.surface(brick_mat('plaza', (0.96, 0.7, 0.68), (0.9, 0.62, 0.62), (0.90, 0.80, 0.77), 0.45), 'paving'))
    ring('paint_ring', 11.5, 0.22, 0.07, mat('paint', (0.98, 0.98, 0.96), 0.5), flat=0.15)

    # banyan
    bark = mat('bark', (0.45, 0.32, 0.22), 0.9)
    leaf = [mat('leaf1', (0.3, 0.62, 0.3), 0.8), mat('leaf2', (0.38, 0.7, 0.34), 0.8), mat('leaf3', (0.24, 0.52, 0.28), 0.8)]
    box('trunk', (3.2, 3.2, 9), (0, 0, 4.5), bark, bevel=0.4)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        box(f'root{k}', (0.5, 0.5, 6.5), (2.6 * math.cos(a), 2.6 * math.sin(a), 3.25), bark, bevel=0.15)
        W.setdefault('branches', []).append(
            box(f'branch{k}', (5.5, 1.0, 1.0), (3.0 * math.cos(a), 3.0 * math.sin(a), 9.0), bark, bevel=0.2, rot=(0, math.radians(-18), a)))
    W['canopy'] = []
    for k in range(16):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 6.5)
        s = rng.uniform(3.5, 6.0)
        W['canopy'].append(None)
        W['canopy'][-1] = box(f'canopy{k}', (s, s, s * 0.7), (r * math.cos(a), r * math.sin(a), rng.uniform(10.5, 14.5)), leaf[k % 3], bevel=0.5)
        if DT.on():
            leaf_clumps(W['canopy'][-1], (s, s, s * 0.7), leaf[(k + 1) % 3], k)
    if DT.on():
        street_detail()
    # string lights (shown in some shots)
    bulbs = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        z = 8.2 - 0.6 * abs(math.sin(a * 4))
        bulbs.append(box(f'bulb{k}', (0.32, 0.32, 0.38), (6.6 * math.cos(a), 6.6 * math.sin(a), z),
                         mat(f'bulb{k % 4}', [(1, 0.85, 0.3), (1, 0.4, 0.35), (0.5, 0.85, 1), (0.6, 1, 0.5)][k % 4], 0.3, emit=6), bevel=0.08))
    W['bulbs'] = bulbs

    # stools: 99 red + the blue one (slot 0); an episode without the stool rule leaves the square open
    red = mat('stoolred', (0.9, 0.12, 0.12), 0.35)
    W['stools'], W['chains'], W['chain_links'], W['blue'] = [], [], [], None
    if setup('stools', True):
        build_stools(W, red)
    build_rest(W, rng, red)
    return W


def build_stools(W, red):
    blue = mat('stoolblue', (0.18, 0.78, 0.32), 0.35)  # 'ghế xanh': green, so it never melts into Bi's blue shirt
    W['stools'] = []
    for k, (x, y, a) in enumerate(SLOTS):
        s = make_stool(f'stool{k}', blue if k == 0 else red)
        s.location = (x, y, 0)
        s.rotation_euler = (0, 0, math.radians(a))
        W['stools'].append(s)
    W['blue'] = W['stools'][0]
    chain = mat('chain', (0.78, 0.8, 0.86), 0.25)
    chain.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.8
    # chains are real links (one shared mesh), parented to one empty per ring so they can fall together
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.055, major_segments=12, minor_segments=5)
    link = bpy.context.active_object
    link.scale = (1.7, 1.0, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    link.data.materials.append(chain)
    link_mesh = link.data
    bpy.data.objects.remove(link)
    W['chains'] = []
    for r, _ in RINGS:
        root = empty(f'chain{r}', (0, 0, CHAIN_Z))
        n = int(2 * math.pi * r / 0.5)
        kids = []
        for i in range(n):
            a = i / n * 2 * math.pi
            o = bpy.data.objects.new(f'link{r}_{i}', link_mesh)
            bpy.context.collection.objects.link(o)
            o.parent = root
            o.location = (r * math.cos(a), r * math.sin(a), 0)
            o.rotation_euler = Euler((math.pi / 2 if i % 2 else 0, 0, a + math.pi / 2), 'XYZ')  # every other link turned
            kids.append(o)
        root['kids'] = len(kids)
        W['chain_links'].append(kids)
        W['chains'].append(root)


def build_rest(W, rng, red):
    # loudspeaker pole with its sign
    lx, ly = PLACES['loa']
    pole = mat('pole', (0.50, 0.52, 0.56), 0.32, metal=0.85)   # galvanised steel: catches sky reflections
    box('loa_pole', (0.5, 0.5, 12), (lx, ly, 6), pole, bevel=0.1)
    horn = mat('horn', (0.92, 0.92, 0.9), 0.4)
    W['horns'] = []
    for k, a in enumerate((-2.4, -0.9)):
        h = cone(f'horn{k}', 1.1, 0.3, 2.2, (lx + 0.9 * math.cos(a), ly + 0.9 * math.sin(a), 11.0), horn, 16,
                 rot=(math.radians(90), 0, a + math.pi / 2))
        h.rotation_euler = Euler((math.radians(100), 0, a - math.pi / 2))
        W['horns'].append(h)
    W['waves'] = []
    for k in range(4):  # rings leave each horn's mouth
        a = (-2.4, -0.9)[k % 2]
        w = ring(f'wave{k}', 1.0, 0.035, 10.9, mat('wave', (1, 1, 0.9), 0.3, emit=1.2))
        w.location = (lx + 3.0 * math.cos(a), ly + 3.0 * math.sin(a), 10.9)   # at the horn's mouth, above the sign
        w.rotation_euler = Euler((math.pi / 2, 0, a + math.pi / 2))
        W['waves'].append(w)
    box('loa_sign', (4.6, 0.25, 1.7), (lx, ly - 0.55, 8.3), mat('signwhite', (0.98, 0.97, 0.94), 0.6), bevel=0.06)
    sign = setup('sign', 'CẤM NGỒI')
    W['sign'] = text('sign_txt', sign, (lx, ly - 0.72, 8.3), sign_size(sign), tuple(setup('signColor', (0.85, 0.08, 0.08))))
    W['sign_default'] = sign

    # notice board with the day counter
    bx, by = PLACES['board']
    box('board', (6.5, 0.6, 4.6), (bx, by + 1.2, 3.2), mat('boardwall', (0.98, 0.82, 0.3), 0.8), bevel=0.15)
    box('board_paper', (5.4, 0.2, 2.6), (bx, by + 0.85, 3.4), mat('paper', (0.99, 0.98, 0.93), 0.6), bevel=0.04)
    bd = board_setup()
    W['board_head'] = text('board_head', bd['head'], (bx, by + 0.7, 4.35), sign_size(bd['head'], 5.0, 0.55), (0.2, 0.2, 0.25))
    W['counter'] = text('board_count', bd['count'], (bx, by + 0.7, 3.25), sign_size(bd['count'], 5.0, 0.9), (0.8, 0.1, 0.1))

    # houses: north row (front y=18) and south row (front y=-18)
    xs = list(range(-66, -18, 8)) + list(range(20, 70, 8))
    awn = [stripe_mat('awn1', (0.95, 0.3, 0.3), (0.98, 0.95, 0.9), 1.6), stripe_mat('awn2', (0.2, 0.6, 0.85), (0.98, 0.95, 0.9), 1.6)]  # wide bands: fine ones turned to moiré
    for k, x in enumerate(xs):
        for side, yf in ((1, 18.0), (-1, -18.0)):
            if side == 1 and -50 <= x <= -38:
                continue  # the school
            w = 7.6
            h = rng.choice([8.4, 8.4, 12.6, 12.6, 16.8])
            shop = None
            if side == 1 and abs(x - PLACES['shop'][0]) < 4:
                shop = awn[0]
            elif rng.random() < 0.25:
                shop = awn[k % 2]
            build_house(f'h{side}_{x}', x + 4, yf, side, w, h, HOUSE_COLS[(k * 3 + side) % len(HOUSE_COLS)], rng, shop)
    # plaza edge buildings behind the square (north and south)
    for x in (-12, -4, 4, 12):
        build_house(f'hp_n{x}', x, 23.0, 1, 7.6, 12.6, HOUSE_COLS[(x // 4) % len(HOUSE_COLS)], rng)
        build_house(f'hp_s{x}', x, -23.0, -1, 7.6, 8.4 + 4.2 * (x % 8 == 0), HOUSE_COLS[(x // 4 + 2) % len(HOUSE_COLS)], rng)

    # Bi's step
    sx, sy = PLACES['steps']
    stone = mat('stone', (0.82, 0.8, 0.78), 0.8)
    box('step1', (4.0, 1.4, STEP_TOP), (sx, sy - 0.2, STEP_TOP / 2), stone, bevel=0.08)
    box('step2', (4.0, 1.2, STEP_TOP * 0.5), (sx, sy + 1.0, STEP_TOP * 0.25), stone, bevel=0.06)

    # shop crates and goods
    shx, shy = PLACES['shop']
    crate = mat('crate', (0.78, 0.6, 0.38), 0.8)
    box('crate1', (1.6, 1.6, 1.0), (shx + 1.5, shy - 2.5, 0.5), crate, bevel=0.06)
    box('crate2', (1.5, 1.5, 1.4), (shx - 2.5, shy + 1.5, 0.7), crate, bevel=0.06)
    box('crate3', (1.5, 1.5, 1.4), (shx - 2.5, shy + 1.5, 2.1), crate, bevel=0.06)
    goods = [mat('cabbage', (0.55, 0.85, 0.35), 0.7), mat('orange', (1.0, 0.55, 0.1), 0.6), mat('noodle', (0.98, 0.85, 0.2), 0.5)]
    W['goods'] = [box(f'good{k}', (0.7, 0.7, 0.6), (0, 0, -5), goods[k % 3], bevel=0.25) for k in range(14)]
    W['goods_home'] = [(shx + 1.5 + (k % 3 - 1) * 0.5, shy - 2.5 + (k // 3 % 2 - 0.5) * 0.5, 1.3 + (k // 6) * 0.5) for k in range(14)]

    # café: umbrella, counter, the stool tower
    cx, cy = PLACES['cafe']
    cyl('umb_pole', 0.12, 5, (cx, cy, 2.5), pole, 8)
    cone('umbrella', 3.6, 0.2, 1.3, (cx, cy, 5.2), stripe_mat('umbm', (0.95, 0.45, 0.2), (0.98, 0.95, 0.88), 3), 16)
    box('cafe_counter', (2.4, 1.2, 2.6), (cx + 3.2, cy - 2.6, 1.3), mat('counter', (0.55, 0.35, 0.22), 0.7), bevel=0.1)
    for k in range(15):
        s = make_stool(f'tower{k}', red)
        s.location = (cx - 3.2 + 0.05 * math.sin(k), cy - 1.0, k * 0.42)
        s.rotation_euler = (0, 0, 0.08 * k)

    # pho stall and lamp posts
    px, py = PLACES['pho']
    box('pho_cart', (3.4, 1.8, 2.6), (px - 1.5, py + 1.0, 1.3), mat('cart', (0.95, 0.95, 0.9), 0.6), bevel=0.12)
    cyl('pho_pot', 0.8, 1.2, (px - 2.2, py + 1.0, 3.2), mat('pot', (0.7, 0.7, 0.72), 0.3), 16)
    if DT.on():
        cart_detail(px - 1.5, py + 1.0)
    W['lamps'] = []
    lampm = mat('lampbulb', (1.0, 0.9, 0.6), 0.3, emit=1.0)
    for lx2 in (-58, -34, 34, PLACES['pho'][0] + 1.5, 58):
        for ly2 in (12.0, -12.0):
            box(f'lamp{lx2}{ly2}', (0.35, 0.35, 8), (lx2, ly2, 4), pole, bevel=0.06)
            box(f'lamphead{lx2}{ly2}', (1.0, 1.0, 0.6), (lx2, ly2, 8.2), lampm, bevel=0.15)
    W['lampmat'] = lampm

    # school: open front, tall desks
    scx, scy = PLACES['school']
    yel = mat('school', (0.99, 0.84, 0.35), 0.85)
    box('school_back', (14, 0.6, 9), (scx, scy + 13, 4.5), yel, bevel=0.1)
    for sxx in (scx - 7, scx + 7):
        box(f'school_side{sxx}', (0.6, 10, 9), (sxx, scy + 8, 4.5), yel, bevel=0.1)
    box('school_roofslab', (15, 11, 0.6), (scx, scy + 8, 9.2), mat('roof', (0.82, 0.33, 0.2), 0.7), bevel=0.1)
    prism('school_roof', 15.4, 11.4, 3, (scx, scy + 8, 9.4), mat('roof', (0.82, 0.33, 0.2), 0.7))
    box('school_floor', (14, 10, 0.3), (scx, scy + 8, 0.15), mat('floorwood', (0.75, 0.6, 0.45), 0.8), bevel=0)
    box('blackboard', (6, 0.3, 3), (scx, scy + 12.6, 4.5), mat('bb', (0.15, 0.3, 0.22), 0.8), bevel=0.05)
    desk = mat('desk', (0.72, 0.5, 0.3), 0.7)
    W['desks'] = []
    for row in range(2):
        for col in range(3):
            dx = scx - 4 + col * 4
            dy = scy + 6 + row * 3.6
            box(f'desk{row}{col}', (3.0, 1.2, 0.3), (dx, dy, 3.55), desk, bevel=0.05)
            for lx3 in (-1.3, 1.3):
                box(f'deskleg{row}{col}{lx3}', (0.25, 0.25, 3.4), (dx + lx3, dy, 1.7), desk, bevel=0.03)
            W['desks'].append((dx, dy + 1.1))

    # bus
    bx2, by2 = PLACES['bus']
    green = mat('bus', (0.25, 0.7, 0.42), 0.5)
    box('bus_low', (14, 4.6, 2.6), (bx2, by2 - 1.2, 1.8), green, bevel=0.3)
    box('bus_roof', (14, 4.6, 1.0), (bx2, by2 - 1.2, 6.3), green, bevel=0.3)
    for k in range(6):
        box(f'bus_pillar{k}', (0.4, 4.6, 2.8), (bx2 - 6.8 + k * 2.72, by2 - 1.2, 4.4), green, bevel=0.05)
    for wx in (-4.5, 4.5):
        cyl(f'wheel{wx}', 1.0, 4.8, (bx2 + wx, by2 - 1.2, 1.0), mat('tyre', (0.12, 0.12, 0.13), 0.8), 14, rot=(math.pi / 2, 0, 0))
    box('bus_rail', (13, 0.15, 0.15), (bx2, by2 - 1.2, 5.6), pole, bevel=0.0)
    box('bus_stop', (5, 1.2, 0.2), (bx2 - 10, by2 + 2.5, 4.5), mat('stopsign', (0.2, 0.45, 0.85), 0.5), bevel=0.05)

    # bench and scarf
    bnx, bny = PLACES['bench']
    box('bench_seat', (4.0, 1.4, 0.4), (bnx, bny, 1.2), stone, bevel=0.1)
    for lx4 in (-1.5, 1.5):
        box(f'bench_leg{lx4}', (0.5, 1.2, 1.0), (bnx + lx4, bny, 0.5), stone, bevel=0.05)
    W['scarf'] = box('scarf', (6.5, 0.6, 0.12), (bnx - 1.0, bny + 0.8, 1.45), mat('scarf', (0.85, 0.15, 0.25), 0.8), bevel=0.05)

    # gate
    gx, gy = PLACES['gate']
    gate = mat('gate', (0.95, 0.9, 0.8), 0.8)
    for y in (-8, 8):
        box(f'gatepillar{y}', (2, 2, 11), (gx, gy + y, 5.5), gate, bevel=0.15)
    box('gatebeam', (1.6, 18, 1.8), (gx, gy, 10.2), mat('gatebeam', (0.82, 0.33, 0.2), 0.7), bevel=0.15)
    t1 = text('gate_txt', 'THỊ TRẤN GẠCH HỒNG', (gx - 0.85, gy, 10.2), 1.1, (0.99, 0.95, 0.75))
    t1.rotation_euler = Euler((math.pi / 2, 0, -math.pi / 2))
    t2 = text('gate_txt2', 'THỊ TRẤN GẠCH HỒNG', (gx + 0.85, gy, 10.2), 1.1, (0.99, 0.95, 0.75))
    t2.rotation_euler = Euler((math.pi / 2, 0, math.pi / 2))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(gx + 60, 0, 0.01))
    road = bpy.context.active_object
    road.scale = (120, 10, 1)
    road.data.materials.append(mat('dirt', (0.78, 0.62, 0.42), 0.95))

    # hills and box clouds
    hill = [mat('hill1', (0.42, 0.66, 0.38), 0.9), mat('hill2', (0.35, 0.58, 0.4), 0.9)]
    for k in range(18):
        a = k / 18 * 2 * math.pi
        r = rng.uniform(150, 220)
        s = rng.uniform(40, 80)
        box(f'hill{k}', (s, s, s * 0.5), (r * math.cos(a), r * math.sin(a), 0), hill[k % 2], bevel=4)
    cloud = mat('cloud', (1, 1, 1), 0.9, emit=0.25)
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(60, 160)
        box(f'cloud{k}', (rng.uniform(10, 22), rng.uniform(6, 10), rng.uniform(3, 5)), (r * math.cos(a), r * math.sin(a), rng.uniform(45, 70)), cloud, bevel=1.2)

    # the episode's own things
    for th in SETUP.get('things') or []:
        px, py = resolve_place(th.get('at', 'square'))
        ox, oy = th.get('off', (0, 0))
        home = (px + ox, py + oy, th.get('z', 0.0))
        o = TH.build(th)
        o.location = home
        o.rotation_euler = (0, 0, math.radians(th.get('yaw', 0)))
        THINGS[th['id']] = dict(th, home=home, obj=o)


_stool_parts = {}


def make_stool(name, m):
    root = empty(name)
    box(f'{name}_seat', (1.25, 1.25, 0.2), (0, 0, SEAT - 0.1), m, root, 0.08)
    for dx in (-0.45, 0.45):
        for dy in (-0.45, 0.45):
            box(f'{name}_leg{dx}{dy}', (0.24, 0.24, SEAT - 0.2), (dx, dy, (SEAT - 0.2) / 2), m, root, 0.04)
    box(f'{name}_skirt', (1.05, 1.05, 0.25), (0, 0, SEAT - 0.32), m, root, 0.04)
    return root


# ---------------------------------------------------------------- light and grade
SKIES = {
    'day': [(0.0, (0.72, 0.86, 1.0)), (0.6, (0.32, 0.6, 0.98))],
    'dusk': [(0.0, (1.0, 0.62, 0.38)), (0.35, (0.92, 0.45, 0.5)), (0.75, (0.3, 0.25, 0.55))],
    'night': [(0.0, (0.12, 0.16, 0.35)), (0.6, (0.03, 0.04, 0.12))],
}


def build_world(sc):
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.05
    mr.inputs['From Max'].default_value = 0.6
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.active_object
    sun.data.angle = math.radians(4)
    bpy.ops.object.light_add(type='SUN')
    fill = bpy.context.active_object
    fill.data.use_shadow = False
    lamps = []
    for k, (x, y) in enumerate([(-8, -12), (8, 12), (12, -12), (-12, 12), (34, 12), (34, -12), (46, 12), (-34, 12), (26, 10), (0, 0)]):
        bpy.ops.object.light_add(type='POINT', location=(x, y, 7.6 if k < 9 else 9))
        lp = bpy.context.active_object
        lp.data.color = (1.0, 0.78, 0.45)
        lp.data.shadow_soft_size = 1.5
        lamps.append(lp)
    return dict(world=world, bg=bg, ramp=ramp, sun=sun, fill=fill, lamps=lamps)


def set_light(L, mood, W):
    r = L['ramp'].color_ramp
    stops = SKIES['day' if mood == 'flash' else mood]
    while len(r.elements) > len(stops):
        r.elements.remove(r.elements[-1])
    while len(r.elements) < len(stops):
        r.elements.new(0.5)
    for e, (p, c) in zip(r.elements, stops):
        e.position = p
        e.color = (*c, 1)
    sun, fill = L['sun'], L['fill']
    if mood == 'dusk':
        sun.rotation_euler = Euler((math.radians(72), math.radians(10), math.radians(-120)))
        sun.data.energy, sun.data.color = 3.4, (1.0, 0.68, 0.42)
        fill.data.energy, fill.data.color = 0.9, (0.6, 0.55, 0.9)
        L['bg'].inputs['Strength'].default_value = 1.0
        lamp, bulbs = 120, 3
    elif mood == 'night':
        sun.rotation_euler = Euler((math.radians(40), math.radians(-20), math.radians(140)))
        sun.data.energy, sun.data.color = 0.55, (0.55, 0.65, 1.0)
        fill.data.energy, fill.data.color = 0.45, (0.4, 0.5, 0.9)
        L['bg'].inputs['Strength'].default_value = 0.7
        lamp, bulbs = 900, 8
    else:
        # sun from the side (was almost behind the camera): long shadows across the street and a lit
        # side / shaded side on every wall and character, which is what makes the frame read as 3D
        sun.rotation_euler = Euler((math.radians(48), math.radians(16), math.radians(-62)))
        sun.data.energy, sun.data.color = 4.4, (1.0, 0.96, 0.88)
        fill.rotation_euler = Euler((math.radians(-60), 0, math.radians(150)))
        fill.data.energy, fill.data.color = 0.45, (0.66, 0.78, 1.0)
        L['bg'].inputs['Strength'].default_value = 0.5
        lamp, bulbs = 0, 2
    if mood == 'flash':            # old-photo flashback: dim to the midtones so the sepia tint reads under AgX
        sun.data.energy *= 0.55
        fill.data.energy *= 0.55
        L['bg'].inputs['Strength'].default_value *= 0.55
    for lp in L['lamps']:
        lp.data.energy = lamp
        lp.hide_render = lamp == 0
    W['lampmat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 6 if mood == 'night' else (2 if mood == 'dusk' else 0.3)


# ---------------------------------------------------------------- staging
LOOKS = {
    'cook': dict(colors=dict(shirt=(0.2, 0.55, 0.85), pants=(0.25, 0.28, 0.35), skin=(0.88, 0.66, 0.5), hair=(0.1, 0.08, 0.06)), wear=['apron']),
    'granny': dict(colors=dict(shirt=(0.55, 0.42, 0.32), pants=(0.15, 0.15, 0.18), skin=(0.92, 0.74, 0.6), hair=(0.85, 0.85, 0.85)), wear=['bun']),
    'young-woman': dict(colors=dict(shirt=(0.6, 0.8, 0.95), pants=(0.12, 0.12, 0.14), skin=(0.95, 0.77, 0.62), hair=(0.08, 0.06, 0.05)), wear=['longhair']),
    'boy': dict(kid=True, colors=dict(shirt=(0.97, 0.97, 0.95), pants=(0.2, 0.3, 0.6), skin=(0.92, 0.72, 0.55), hair=(0.08, 0.06, 0.05)), wear=['hair']),
    'girl': dict(kid=True, colors=dict(shirt=(0.98, 0.6, 0.72), pants=(0.3, 0.3, 0.55), skin=(0.95, 0.78, 0.62), hair=(0.08, 0.06, 0.05)), wear=['longhair']),
    'old-man': dict(colors=dict(shirt=(0.9, 0.88, 0.8), pants=(0.35, 0.3, 0.25), skin=(0.88, 0.68, 0.52), hair=(0.85, 0.85, 0.85)), wear=['greyhair']),
    'postman': dict(colors=dict(shirt=(0.25, 0.5, 0.3), pants=(0.2, 0.25, 0.2), skin=(0.9, 0.7, 0.52), hair=(0.1, 0.08, 0.06)), wear=['hair']),
    'farmer': dict(colors=dict(shirt=(0.45, 0.6, 0.85), pants=(0.25, 0.22, 0.2), skin=(0.82, 0.6, 0.44), hair=(0.1, 0.08, 0.06)), wear=['nonla']),
    'guard': dict(colors=dict(shirt=(0.85, 0.7, 0.3), pants=(0.3, 0.3, 0.32), skin=(0.9, 0.7, 0.55), hair=(0.1, 0.08, 0.06)), wear=['hair', 'glasses']),
}


def extra_look(kind):
    """An extra is a LOOKS name, or its own dict: {"shirt": [r,g,b], "pants": ..., "skin": ..., "hair": ..., "wear": [...], "kid": true}."""
    if isinstance(kind, str):
        return LOOKS[kind]
    base = dict(LOOKS['young-woman']['colors'])
    base.update({k: tuple(v) for k, v in kind.items() if k in ('shirt', 'pants', 'skin', 'hair', 'item')})
    return dict(colors=base, wear=kind.get('wear', ['hair']), kid=kind.get('kid', False))
CAST_WEAR = {'bi': ['hair', 'backpack'], 'na': ['hair', 'raincoat'], 'bac-lam': ['greyhair', 'megaphone'], 'co-tu': ['hair', 'nonla']}
NPC_SHIRTS = [(0.95, 0.45, 0.35), (0.35, 0.6, 0.9), (0.95, 0.8, 0.3), (0.5, 0.8, 0.55), (0.85, 0.55, 0.85), (0.98, 0.98, 0.96),
              (0.4, 0.75, 0.8), (0.9, 0.6, 0.3), (0.6, 0.5, 0.9), (0.95, 0.65, 0.7)]
NPC_PANTS = [(0.2, 0.25, 0.4), (0.15, 0.15, 0.18), (0.45, 0.4, 0.35), (0.25, 0.4, 0.3), (0.55, 0.55, 0.6)]
NPC_SKIN = [(0.96, 0.78, 0.62), (0.9, 0.7, 0.52), (0.82, 0.6, 0.44), (0.98, 0.84, 0.7)]
NPC_HAIR = [['hair'], ['bun'], ['cap'], ['hair'], ['longhair'], ['hair']]  # nón lá is cô Tư's own sign
POOL = 112


def resolve_place(name):
    if isinstance(name, (list, tuple)):
        return tuple(name[:2])
    if name in THINGS:
        return tuple(THINGS[name]['home'][:2])
    return PLACES[name]


class Stage:
    def __init__(self, faces_dir, tl, rng):
        self.people = {}
        for cid, c in BIBLE['cast'].items():
            look = dict(c)
            look['wear'] = CAST_WEAR.get(cid, ['hair'])
            self.people[cid] = Person(cid, look, faces_dir)
        extras = {a['id']: a['extra'] for s in tl['shots'] for a in s.get('actors', []) if a.get('extra')}
        for aid, kind in extras.items():
            self.people[aid] = Person(aid, extra_look(kind), faces_dir)
        self.pool = []
        prng = random.Random(42)
        for k in range(POOL):
            look = dict(colors=dict(shirt=prng.choice(NPC_SHIRTS), pants=prng.choice(NPC_PANTS), skin=prng.choice(NPC_SKIN),
                                    hair=prng.choice([(0.08, 0.06, 0.05), (0.15, 0.1, 0.06), (0.75, 0.75, 0.75)]),
                                    item=prng.choice([(0.93, 0.85, 0.6), (0.9, 0.3, 0.3), (0.3, 0.5, 0.9)])),
                        wear=NPC_HAIR[k % len(NPC_HAIR)], kid=(k % 7 == 3))
            self.pool.append(Person(f'npc{k}', look, faces_dir))

    def all(self):
        return list(self.people.values()) + self.pool


def actor_pos(a, u):
    px, py = resolve_place(a['at'])
    if a.get('at') == 'gap' or a.get('slot') is not None:
        x, y, ang = SLOTS[a.get('slot', 0)]
        return (x, y, 0.0), ang
    ox, oy = a.get('off', (0, 0))
    p0 = (px + ox, py + oy)
    if 'to' in a:
        tx, ty = a['to']
        p1 = (px + tx, py + ty)
        k = smooth(u * 1.05)
        return (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k), 0.0), None
    return (p0[0], p0[1], 0.0), None


def seat_for(a, do):
    if do in ('sit-low', 'sit-low-thumb', 'sit-stools', 'sit-struggle'):
        return SEAT
    if do == 'sit':
        if a.get('at') == 'steps':
            return STEP_TOP
        return 1.0
    return SEAT


# ground covered by one full stride cycle (two steps) at full swing, in body units (leg length 2)
STRIDE = {'walk': 4.2, 'carry': 4.2, 'walk-hold': 4.2, 'run': 6.5, 'walk-back': 3.25, 'tiptoe': 1.95}


def place_person(P, a, t, u, phase=0.0, clock=None):
    do = a.get('do', 'stand')
    pos, slot_ang = actor_pos(a, u)
    yaw = a.get('yaw', 0)
    if yaw == 'out':
        yaw = slot_ang or 0
    kw = {}
    if 'to' in a:
        tx, ty = a['to']
        dist = math.hypot(tx, ty)
        # the walk cycle is driven by the distance actually travelled: legs swing with the ground
        # speed (smoothstep's slope), so feet do not slide, and they ease to a stand at both ends
        x = min(1.0, u * 1.05)
        kw['amp'] = max(0.0, 6.0 * x * (1.0 - x) / 1.5)
        kw['walk_phase'] = smooth(x) * dist / (STRIDE.get(do, 4.2) * P.scale)
        if 'yaw' not in a and dist > 1e-3:  # no yaw given: face the way the actor walks
            yaw = math.degrees(math.atan2(ty, tx)) + (180.0 if do == 'walk-back' else 0.0)
    p = act(do, t, phase, seat_for(a, do), clock=clock, **kw)
    bob = p.pop('bob', 0.0)
    P.pose((pos[0], pos[1], pos[2] + bob), yaw=yaw, gift=bool(a.get('gift')), **p)
    P.face(a.get('face', 'calm'))
    P.show(True)
    return pos


def crowd_spots(c, used_slots, rng):
    n = c.get('n', 10)
    do = c.get('do', 'stand')
    if setup('stools', True) and (do in ('sit-stools', 'sit-struggle') or c.get('place') == 'stools' and do.startswith('sit')):
        # keep an aisle free in front of the named actors (every ring, `clear` inner-ring steps either side),
        # so no neighbour's arm crosses a face and the outer rings don't hide the hero
        clear = c.get('clear', 0)
        step = 360.0 / RINGS[0][1]
        near = set()
        for u0 in used_slots:
            a0 = SLOTS[u0][2]
            for k, (_, _, ak) in enumerate(SLOTS):
                if abs((ak - a0 + 180) % 360 - 180) <= clear * step + 1e-6:
                    near.add(k)
        slots = [k for k in range(len(SLOTS)) if k not in used_slots and k not in near]
        rng.shuffle(slots)
        return [('slot', k) for k in sorted(slots[:n])]
    if c.get('grid') == 'desks':
        return [('xy', d) for d in DESKS[:n]]
    px, py = resolve_place(c.get('place', 'square'))
    spots = []
    tries = 0
    while len(spots) < n and tries < 4000:
        tries += 1
        if 'box' in c:
            x0, y0, x1, y1 = c['box']
            x, y = px + rng.uniform(x0, x1), py + rng.uniform(y0, y1)
        else:
            r0, r1 = c.get('r', (8, 14))
            a = rng.uniform(0, 2 * math.pi)
            r = math.sqrt(rng.uniform(r0 * r0, r1 * r1))
            x, y = px + r * math.cos(a), py + r * math.sin(a)
        if all((x - sx) ** 2 + (y - sy) ** 2 > 2.6 ** 2 for _, (sx, sy) in spots):
            spots.append(('xy', (x, y)))
    return spots


DESKS = []


def stage_crowd(S, c, t, actors_pos, used_slots, cam_pos=(0, -30, 10), clock=None):
    rng = random.Random(c.get('seed', 0))
    clk = t if clock is None else clock
    spots = crowd_spots(c, used_slots, rng)
    offset = (c.get('seed', 0) * 23) % POOL
    look = c.get('look')
    for k, (kind, v) in enumerate(spots):
        P = S.pool[(offset + k) % POOL]
        phase = rng.uniform(0, 6.28)
        if kind == 'slot':
            x, y, ang = SLOTS[v]
            a = dict(at=[x, y], do=c.get('do', 'sit-stools'), yaw=ang, face=c.get('face', 'happy'))
            seat_do = a['do'] if a['do'].startswith('sit') else 'sit-stools'
            p = act(seat_do, clk, phase, SEAT)
            bob = p.pop('bob', 0.0)
            P.pose((x, y, bob), yaw=ang, **p)
            P.face(c.get('face', 'happy'))
            P.show(True)
            continue
        x, y = v
        target = None
        if isinstance(look, (list, tuple)):  # a point [x, y]
            target = tuple(look[:2])
        elif look and look != 'cam':
            target = actors_pos.get(look)
            if target is None:
                try:
                    target = resolve_place(look)
                except KeyError:  # looks at someone not in this shot: face the camera instead
                    print(f'town: crowd look {look!r} is not in this shot, facing the camera')
        elif look is None and actors_pos:
            # no look given: watch the first actor in the shot, not the lens, so the crowd keeps the
            # same orientation when the next shot cuts to another camera angle (look: "cam" faces the lens)
            target = next(iter(actors_pos.values()))
        if target is not None:
            tx, ty = target[0], target[1]
            yaw = math.degrees(math.atan2(ty - y, tx - x)) + rng.uniform(-12, 12)
        else:  # default: turned toward the camera so faces read
            yaw = math.degrees(math.atan2(cam_pos[1] - y, cam_pos[0] - x)) + rng.uniform(-35, 35)
        do = c.get('do', 'stand')
        if c.get('grid') == 'desks':
            yaw = -90
        p = act(do, clk + rng.uniform(0, 0.3), phase)
        bob = p.pop('bob', 0.0)
        P.pose((x, y, bob), yaw=yaw, gift=c.get('gift', do == 'carry'), **p)
        if c.get('kids'):
            P.root.scale = (0.85, 0.85, 0.85)
        P.face(c.get('face', 'calm'))
        P.show(True)
    return len(spots)


# ---------------------------------------------------------------- camera
SIZES = {  # distance, camera height, aim height, lens
    'xclose': (4.6, 4.7, 4.5, 42), 'close': (7.5, 4.6, 3.4, 36), 'mid': (14, 6.5, 2.8, 30), 'wide': (30, 26, 2.0, 28),
    'top': (5, 34, 0, 28), 'ots': (7.0, 5.0, 3.0, 28), 'low': (9, 1.0, 4.5, 26), 'sign': (7, 0, 0, 42),
}
SIGN_Z = {'loa': 8.3, 'board': 3.6}
SIGN_DIST = {'loa': 7.5, 'board': 9.5}
PLACE_Z = {'loa': 10.6, 'board': 3.4, 'stools': 1.4, 'banyan': 5.0, 'steps': 1.6, 'cafe': 3.0, 'shop': 2.0,
           'bus': 4.0, 'gate': 6.0, 'bench': 1.8, 'school': 3.5, 'pho': 2.5}


def shot_subject(cam_spec):
    """What the camera looks at: an actor id, a place name or a prop id."""
    on = cam_spec.get('on', 'square')
    return None if isinstance(on, list) else on


def camera_for(cam_spec, u, t, actors_pos, actors_scale, carry=None):
    """Camera position for a shot.

    carry: the end state of the previous shot's camera (az offset in degrees, distance factor and
    the move that produced them). A cut between two shots is a hard cut, but the camera should not
    snap back to its neutral pose: the new shot starts from where the old one ended, so the
    movement reads as one continuous camera move across the cut.
    """
    on = cam_spec.get('on', 'square')
    if isinstance(on, list):  # a point on the ground [x, y]
        on = tuple(on)
    size = cam_spec.get('size', 'mid')
    move = cam_spec.get('move', 'still')
    dist, h, aimz, lens = SIZES[size]
    az = cam_spec.get('az', -90)
    s = 1.0
    if on in actors_pos:
        tx, ty = actors_pos[on]
        s = actors_scale.get(on, 1.0)
        if size in ('xclose', 'close', 'mid', 'ots'):
            h, aimz = h * s, aimz * s
    else:
        tx, ty = resolve_place(on)
    pz = PLACE_Z.get(on)
    if isinstance(on, str) and on in THINGS:
        th = THINGS[on]
        pz = th.get('camz', th['home'][2] + TH.HEIGHT.get(th['kind'], 1.5) * th.get('scale', 1.0) * 0.6)
    if on not in actors_pos and pz is not None and size in ('xclose', 'close', 'mid', 'low'):
        h, aimz = pz + (h - aimz) * (0.4 if size == 'low' else 1.0), pz
    if on == 'loa' and size in ('close', 'xclose'):
        dist *= 1.8
    if size == 'sign':
        z = SIGN_Z.get(on, 4)
        h, aimz = z - 0.6, z
        dist = SIGN_DIST.get(on, dist)
    if size == 'xclose' and on in actors_pos:
        h, aimz = 4.6 * s + 0.1, 4.55 * s
    if size == 'wide' and on == 'square':
        aimz = 3.0
    h, aimz = cam_spec.get('h', h), cam_spec.get('aimz', aimz)  # per-shot override, e.g. to see a stool under a sitter
    k = smooth(u)
    # the state the previous shot ended in: the new shot starts there and eases back to its own
    # move, so the camera glides across the cut instead of snapping to a new pose
    c_az, c_dist = (carry or (0.0, 1.0))
    # ease the carried offset out over the first third of the shot (fast enough to read as a cut,
    # slow enough that the frame does not jump)
    w = smooth(min(1.0, u / 0.34))
    if move == 'push':
        dist *= lerp(1.14, 0.9, k)
    elif move == 'pull':
        dist *= lerp(0.9, 1.14, k)
    elif move == 'drift':
        az += lerp(-5, 5, k)
    elif move == 'orbit-l':
        az += lerp(-14, 14, k)
    elif move == 'orbit-r':
        az -= lerp(-14, 14, k)
    elif move == 'crane-up':
        h += lerp(-0.25, 0.35, k) * max(3.0, dist * 0.5)
    elif move == 'crane-down':
        h += lerp(0.35, -0.2, k) * max(3.0, dist * 0.5)
    else:
        az += lerp(-1.5, 1.5, k)
    # carry the previous offset / distance into this shot, faded out over the first third
    if abs(c_az) > 1e-6:
        az += c_az * (1.0 - w)
    if abs(c_dist - 1.0) > 1e-6:
        dist *= lerp(c_dist, 1.0, w)
    a = math.radians(az)
    if size == 'top':
        pos = (tx + dist * math.cos(a), ty + dist * math.sin(a), h + (lerp(6, -4, k) if move == 'crane-down' else 0))
        aim = (tx, ty, 0)
    elif size == 'ots':
        pos = (tx + dist * math.cos(a) + 2.4 * math.sin(a), ty + dist * math.sin(a) - 2.4 * math.cos(a), h)
        aim = (tx - 14 * math.cos(a), ty - 14 * math.sin(a), aimz)
    else:
        pos = (tx + dist * math.cos(a), ty + dist * math.sin(a), h)
        aim = (tx, ty, aimz)
    if move == 'shake':
        amp = 0.12 * math.exp(-u * 2.5) + 0.03
        pos = (pos[0] + amp * math.sin(t * 61), pos[1] + amp * math.sin(t * 47 + 1), pos[2] + amp * math.sin(t * 53 + 2))
    end = end_state(cam_spec, carry)
    return pos, aim, lens, end


def end_state(cam_spec, carry=None):
    """Where this shot's camera move ends (az offset in degrees, distance factor). The next shot
    starts from there so the movement is continuous across the cut."""
    on = cam_spec.get('on', 'square')
    size = cam_spec.get('size', 'mid')
    move = cam_spec.get('move', 'still')
    dist, h, aimz, lens = SIZES[size]
    if on == 'loa' and size in ('close', 'xclose'):
        dist *= 1.8
    if size == 'sign':
        dist = SIGN_DIST.get(on, dist)
    c_az, c_dist = (carry or (0.0, 1.0))
    k = 1.0
    if move == 'push':
        dist *= 0.9
    elif move == 'pull':
        dist *= 1.14
    elif move == 'drift':
        return (c_az + 5.0, c_dist)
    elif move == 'orbit-l':
        return (c_az + 14.0, c_dist)
    elif move == 'orbit-r':
        return (c_az - 14.0, c_dist)
    elif move == 'crane-up':
        return (c_az, c_dist)
    elif move == 'crane-down':
        return (c_az, c_dist)
    else:
        return (c_az + 1.5, c_dist)
    base = dist / (SIZES[size][0] * (1.8 if (on == 'loa' and size in ('close', 'xclose')) else 1.0))
    return (c_az, base)


# ---------------------------------------------------------------- one frame
def apply(S, W, L, G, cam, shot, t_abs, tint):
    u = (t_abs - shot['start']) / max(1e-6, shot['end'] - shot['start'])
    t = t_abs - shot['start']
    props = shot.get('props', {})
    mood = shot.get('light', 'day')
    set_light(L, mood, W)
    set_grade(G, mood, tint)
    for P in S.all():
        P.show(False)
    for b in W.get('blobs', []):
        b.hide_render = True
    actors_pos, actors_scale = {}, {}
    used_slots = set()
    for i, a in enumerate(shot.get('actors', [])):
        P = S.people[a['id']]
        if a.get('at') == 'gap' or a.get('slot') is not None:
            used_slots.add(a.get('slot', 0))
        pos = place_person(P, a, t, u, phase=actor_phase(a['id']), clock=t_abs)
        actors_pos[a['id']] = (pos[0], pos[1])
        actors_scale[a['id']] = P.scale
    # match cut: when this shot looks at the same subject as the previous one, keep that camera
    # axis (only the distance/height change), so the cut joins instead of jumping across the square
    cam_spec = shot['cam']
    prev_subj, prev_az = shot.get('_prev_subject'), shot.get('_prev_az')
    subj = shot_subject(cam_spec)
    if prev_subj is not None and subj == prev_subj and prev_az is not None:
        # same subject: reuse the axis, but only if the new angle is not a deliberate large swing
        if abs(((cam_spec.get('az', -90) - prev_az + 180) % 360) - 180) > 55:
            cam_spec = dict(cam_spec, az=prev_az)
    pos, aim, lens, cam_end = camera_for(cam_spec, u, t, actors_pos, actors_scale, carry=shot.get('_carry'))
    look_at(cam, pos, aim, lens)
    shot['_carry'] = cam_end
    shot['_prev_subject'] = subj
    shot['_prev_az'] = cam_spec.get('az', -90)
    if 'crowd' in shot:
        stage_crowd(S, shot['crowd'], t, actors_pos, used_slots, pos, clock=t_abs)
    if props.get('bus_riders'):
        bx, by = PLACES['bus']
        for k in range(5):
            P = S.pool[(60 + k) % POOL]
            p = act('hang', t_abs, k * 1.1)
            p.pop('bob', 0)
            P.pose((bx - 5 + k * 2.4, by - 1.2, 0.2), yaw=-90 + (k % 2) * 180, **p)
            P.face(['sleepy', 'calm', 'sad', 'calm', 'sleepy'][k])
            P.show(True)
    # contact shadows under every person standing on the ground (kit.contact_shadow)
    blobs, nb = W.get('blobs', []), 0
    for P in S.all():
        if not P.on or nb >= len(blobs):
            continue
        lx, ly, lz = P.root.location
        if lz > 0.12:                      # riding the bus or placed high: no ground under the feet in frame
            continue
        b = blobs[nb]
        nb += 1
        b.hide_render = False
        r = (1.12 if lz < -0.05 else 0.82) * P.scale   # seated bodies cover a tight blob: widen it so the shade peeks out
        b.location = (lx, ly, 0.075 if lx * lx + ly * ly < 17.4 ** 2 else 0.03)   # above the plaza disc (top at 0.06)
        b.scale = (r, r, 1.0)
    # stools and chains
    blue = props.get('blue_stool', 'backpack')
    seats_taken = used_slots
    for k, st in enumerate(W['stools']):
        st.hide_render = False
        x, y, ang = SLOTS[k]
        st.location = (x, y, 0)
        st.rotation_euler = (0, 0, math.radians(ang))
    b = W['blue']
    if b is None:
        pass
    elif (set_hidden(b, False) or True) and blue == 'placed':
        b.scale = (1.9, 1.9, 1.0)  # wider than the sitter: the green rim and legs show around Bi
        b = None
    elif (setattr(b, 'scale', (1, 1, 1)) or True) and (blue == 'hand' or blue in S.people):
        holder = S.people['bi' if blue == 'hand' else blue]
        hx, hy, hz = holder.root.location
        yaw = holder.root.rotation_euler.z
        do = next((a.get('do') for a in shot.get('actors', []) if a['id'] == ('bi' if blue == 'hand' else blue)), 'carry')
        s = holder.scale
        if do == 'hold-up':  # the seat sits between both hands, legs hanging: reads as a stool, face stays clear
            bpy.context.view_layer.update()
            hands = [holder.arm[sd].matrix_world @ Vector((0, 0, -1.85)) for sd in ('l', 'r')]
            m = (hands[0] + hands[1]) / 2
            b.location = (m.x, m.y, m.z - (SEAT - 0.15) * 0.8)
            b.rotation_euler = Euler((0, math.radians(38), yaw), 'XYZ')  # seat tipped toward the lens: reads as a stool
            b = None
        else:
            fwd, up = 1.35, 2.2
            b.location = (hx + fwd * s * math.cos(yaw), hy + fwd * s * math.sin(yaw), hz + up * s - SEAT * 0.4)
        if b is not None:
            b.rotation_euler = (0, 0, yaw)
    else:
        set_hidden(b, True)
    stage_things(S, props, t, u)
    chains = props.get('chains', True)
    for k, ch in enumerate(W['chains']):
        for o in W['chain_links'][k]:
            o.hide_render = chains is False
        if chains is False:
            ch.hide_render = True
        elif chains == 'falling':
            ch.hide_render = False
            # the ring first loosens past the seat edges, then drops to the ground (never through a seat)
            f1 = smooth(min(1.0, max(0.0, (u - 0.08) / 0.32)))
            f2 = smooth(min(1.0, max(0.0, (u - 0.38) / 0.45)))
            grow = 1.0 + 0.85 / RINGS[k][0] * f1
            ch.scale = (grow, grow, 1.0)
            ch.location = (0, 0, lerp(CHAIN_Z, 0.12, f2))
            ch.rotation_euler = (math.radians(3 * f2 * (k - 1)), math.radians(2 * f2), 0)
        else:
            ch.hide_render = False
            ch.location = (0, 0, CHAIN_Z)   # was (0, 0, 0): the chain sat under the stools and never showed
            ch.rotation_euler = (0, 0, 0)
            ch.scale = (1, 1, 1)
    for bl in W['bulbs']:
        set_hidden(bl, not props.get('lights') or shot['cam'].get('size') == 'top')
    for c in W['canopy'] + W.get('branches', []):
        set_hidden(c, shot['cam'].get('size') == 'top')  # from above the tree would hide the ring
    # loudspeaker waves
    for k, w in enumerate(W['waves']):
        if props.get('loa_wave'):
            f = ((t * 1.6) + (k // 2) / 2) % 1.0
            w.hide_render = False
            w.scale = (0.3 + f * 1.1,) * 3
            w.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.2 * (1 - f)
        else:
            w.hide_render = True
    for h in W['horns']:
        h.scale = (1 + 0.06 * math.sin(t * 80) * bool(props.get('loa_wave')),) * 3
    # day counter
    bd = board_setup()
    bd.update(props.get('board') or {})  # a shot can rewrite the board
    head = bd['reveal'] if props.get('board_reveal') else bd['head']  # the why stays hidden till the twist
    if props.get('calendar_spin'):
        sp = dict(board_setup()['spin'], **(bd.get('spin') or {}))
        n = int(lerp(sp.get('from', 0), sp['to'], smooth(u * 1.15)))
        count = f'{n:,}'.replace(',', '.') + sp.get('suffix', '')
    elif props.get('calendar_tick'):
        count = bd['tick'][0] if u < 0.45 else bd['tick'][1]
    else:
        count = bd['count']
    set_body(W['board_head'], head, 5.0, 0.55)
    set_body(W['counter'], count, 5.0, 0.9)
    set_body(W['sign'], props.get('sign') or W['sign_default'], 4.2, 0.95)
    # spilled goods roll down the street
    for k, g in enumerate(W['goods']):
        hx, hy, hz = W['goods_home'][k]
        if props.get('spill'):
            rr = random.Random(k)
            dx, dy = rr.uniform(-9, 3), rr.uniform(-8, -2)
            f = smooth(u * 1.1)
            g.location = (hx + dx * f, hy + dy * f, max(0.3, hz * (1 - f * 1.4)))
            g.rotation_euler = (f * rr.uniform(4, 9), f * rr.uniform(3, 7), 0)
        else:
            g.location = (hx, hy, hz)
            g.rotation_euler = (0, 0, 0)
    W['scarf'].hide_render = not props.get('scarf')


def set_body(o, body, width, size):
    if o.data.body != body:
        o.data.body = body
        o.data.size = sign_size(body, width, size)


def stage_things(S, props, t, u):
    """Place each of the episode's things for this frame (see tools/town/things.py for the props)."""
    show, hide = set(props.get('show', [])), set(props.get('hide', []))
    anim, move, texts = props.get('anim', {}), props.get('move', {}), props.get('text', {})
    held = {tid: aid for aid, tid in (props.get('hold') or {}).items()}
    if held:
        bpy.context.view_layer.update()
    for tid, th in THINGS.items():
        o = th['obj']
        visible = (not th.get('hidden') or tid in show or tid in held) and tid not in hide
        set_hidden(o, not visible)
        if not visible:
            continue
        x, y, z = th['home']
        yaw = math.radians(th.get('yaw', 0))
        s = th.get('scale', 1.0)
        rot = [0.0, 0.0, yaw]
        if tid in held:
            P = S.people[held[tid]]
            hand = P.arm['r'].matrix_world @ Vector((0, 0, -1.85))
            x, y, z = hand.x, hand.y, hand.z
            rot[2] = P.root.rotation_euler.z + math.pi / 2  # the thing's front (-y) faces where the actor faces
            s *= P.scale
        if tid in move:
            dx, dy = move[tid][:2]
            k = smooth(min(1.0, u * 1.1))
            x, y = x + dx * k, y + dy * k
        a = anim.get(tid)
        sc = 1.0
        if a == 'spin':
            hands = [c for c in o.children if c.name.endswith(('_hand_h', '_hand_m'))]
            if hands:  # a clock spins its hands, not itself
                for c in hands:
                    c.rotation_euler = (0, t * (0.8 if c.name.endswith('_h') else 9.0), 0)
            else:
                rot[2] += t * 3.0
        elif a == 'bob':
            z += 0.3 * math.sin(t * 4.0)
        elif a == 'sway':
            rot[1] += 0.18 * math.sin(t * 3.0)
            swing = next((c for c in o.children if c.name.endswith('_swing')), None)
            if swing:
                swing.rotation_euler = (0, 0.5 * math.sin(t * 6.0), 0)
        elif a == 'fall':
            f = smooth(min(1.0, u * 1.4))
            z = lerp(z, 0.0, f)
            rot[0] += f * math.radians(80)
        elif a == 'rise':
            f = smooth(u)
            z += 9.0 * f
            x += 2.0 * f
        elif a == 'pop':
            sc = 1.0 + 0.25 * math.sin(min(1.0, u * 3.0) * math.pi) if u < 0.34 else 1.0
            sc *= smooth(min(1.0, u * 4.0))
        elif a == 'shake':
            x += 0.08 * math.sin(t * 61)
            y += 0.08 * math.sin(t * 47)
        elif a == 'roll':
            rot[0] += t * 6.0
        elif a == 'pulse':
            sc = 1.0 + 0.08 * math.sin(t * 8.0)
        o.location = (x, y, z)
        o.rotation_euler = Euler(rot, 'XYZ')
        o.scale = (s * sc,) * 3
        if tid in texts:
            TH.set_text(o, texts[tid])
        elif th.get('text'):
            TH.set_text(o, th['text'])


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--timeline', required=True)
    ap.add_argument('--faces', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--res', nargs=2, type=int, default=[720, 1280])
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--engine', default='EEVEE')
    ap.add_argument('--frames', default='')
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--shots', default='', help='comma list of shot numbers (1-based) for --preview')
    args = ap.parse_args(argv)
    tl = json.load(open(args.timeline))
    tint = tl.get('brief', {}).get('town', {}).get('tint', '')
    SETUP.update(tl.get('brief', {}).get('town', {}))
    fps = tl.get('fps', 30)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = args.res
    sc.render.fps = fps
    if args.engine == 'EEVEE':
        configure_render(sc, args.samples)   # the shared look: AgX, exposure, shadow rays, fast GI (kit.py)
    else:
        sc.render.image_settings.file_format = 'PNG'
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.exposure = 0.75
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = args.samples
        sc.cycles.device = 'CPU'
    rng = random.Random(7)
    W = build_town(rng)
    W['blobs'] = [contact_shadow(f'contact{k}') for k in range(110)]
    DESKS.extend(W['desks'])
    L = build_world(sc)
    G = build_grade(sc)
    S = Stage(os.path.abspath(args.faces), tl, rng)
    cam_data = bpy.data.cameras.new('cam')
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.sensor_height = 36
    cam_data.clip_end = 2000
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(args.out, exist_ok=True)
    shots = tl['shots']

    if args.preview:
        pick = [int(x) for x in args.shots.split(',')] if args.shots else range(1, len(shots) + 1)
        for i in pick:
            s = shots[i - 1]
            t = s['start'] + (s['end'] - s['start']) * (0.1 if s.get('id') == 'hook' else 0.55)
            apply(S, W, L, G, cam, s, t, tint)
            sc.render.filepath = os.path.join(os.path.abspath(args.out), f'shot-{i:02d}.png')
            bpy.ops.render.render(write_still=True)
            print(f'[town] preview shot {i} {s["id"]}', flush=True)
        return
    total = round(tl['duration'] * fps)
    lo, hi = (map(int, args.frames.split('-')) if args.frames else (0, total - 1))
    for f in range(lo, hi + 1):
        if f % args.step:
            continue
        path = os.path.join(os.path.abspath(args.out), f'{f:05d}.png')
        if os.path.exists(path):
            continue
        t = (f + 0.5) / fps
        s = next((x for x in shots if x['start'] <= t < x['end']), shots[-1])
        apply(S, W, L, G, cam, s, t, tint)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'[town] frame {f} shot {s["id"]}', flush=True)


if __name__ == '__main__':
    main()
