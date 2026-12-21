"""kitchen.py — render an "Every Time I BLINK" chapter (docs/blink.md) in Blender.

The Blink family's kitchen is built once in code (Toby's birthday morning: a table with a two-tier cake
and candles, balloons, bunting, four chairs, a giant cookie
jar with the hidden gold letter, stove, fridge, a kitchen whiteboard for house rules) and the cast from
shotcraft/blink-bible.json as blocky R6 people (tools/blocky/kit.py, shared with the Vietnamese
blocky channel). The counter is Toby's age: the timeline's `ages` events grow him in place, and his
four age signs follow tools/blink/episode.mjs ageLook (height, hair + beard colour, glasses from 25,
stoop + cane from 70). A blink closes his eyes, sparkles burst around him and he grows. The wrist
counter insert shows the age. The set's colour cools and darkens with age (the palette keys).
Nothing comes from Roblox or any other channel. Every pose and camera is a pure function of time.

  blender -b --factory-startup --python tools/blink/kitchen.py -- --timeline tl.json --faces DIR --out DIR \
      [--res 960 540] [--samples 8] [--frames 0-99] [--step 2] [--preview] [--shots 1,4,9] [--lineup]

--lineup renders the age sheet instead: Toby at 9, 12, 16, 25, 40, 70 and 100 side by side.
"""
import argparse
import importlib.util
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'blocky'))
from kit import *  # noqa: E402,F401,F403
HERE = os.path.dirname(os.path.abspath(__file__))   # kit exports its own HERE
sys.path.insert(0, HERE)
from probe import covered, readable  # noqa: E402
from props import Particles, Props  # noqa: E402

BIBLE = json.load(open(os.path.join(ROOT, 'shotcraft', 'blink-bible.json')))
PLACES = BIBLE['places']
COUNTER = BIBLE['series']['counter']
HERO = COUNTER['who']
UNIT_CM = 150.8 / 5.2 * 5.2   # an R6 person at scale 1.0 is ~150.8 cm
TABLE_Z = 2.6
SEAT_Z = 1.55
INSERT = Vector((300, 0, 0))
LINEUP = Vector((600, 0, 0))   # the age sheet's own stage   # the wrist-counter insert set, far from the kitchen
PLACE_Z = {'table': 2.6, 'board': 4.4, 'fridge': 3.6, 'stove': 3.2, 'counter-top': 3.6, 'door': 3.0, 'window': 4.6}
# the other rooms (season plan shotcraft/blink-season.json): shotcraft/blink-sets/<set>.json + tools/blink/sets/<set>.py
SETDIR = os.path.join(ROOT, 'shotcraft', 'blink-sets')
SETS = {'kitchen': {'set': 'kitchen', 'lowZ': TABLE_Z + 0.15}}
for _fn in sorted(os.listdir(SETDIR)) if os.path.isdir(SETDIR) else []:
    if _fn.endswith('.json'):
        _d = json.load(open(os.path.join(SETDIR, _fn)))
        SETS[_d['set']] = _d
        for _k, _v in _d.get('places', {}).items():
            PLACES[_k] = dict(_v, set=_d['set'])
        PLACE_Z.update(_d.get('placeZ', {}))
LOW_Z = [TABLE_Z + 0.15]   # the "low" camera's lens height in the current set


def place(name):
    p = PLACES[name]['at'] if isinstance(name, str) else name
    return Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))


def plank_mat():
    m = bpy.data.materials.new('planks')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.5
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.35, 1.6, 1)
    ck = nt.nodes.new('ShaderNodeTexChecker')
    ck.inputs['Color1'].default_value = (0.78, 0.55, 0.33, 1)
    ck.inputs['Color2'].default_value = (0.7, 0.48, 0.28, 1)
    ck.inputs['Scale'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    return m


# ---------------------------------------------------------------- the kitchen
def build_kitchen():
    W = {}
    wall = mat('wall', (0.78, 0.9, 0.93), 0.85)
    trim = mat('trim', (0.97, 0.97, 0.95), 0.6)
    wood = mat('wood', (0.86, 0.6, 0.34), 0.55)
    wood_d = mat('wood_d', (0.55, 0.34, 0.18), 0.6)
    white = mat('white', (0.97, 0.97, 0.95), 0.4)
    red = mat('red', (0.88, 0.2, 0.18), 0.5)
    floor = box('floor', (40, 30, 0.2), (0, 0, -0.1), plank_mat(), bevel=0)
    floor.data.polygons.foreach_set('use_smooth', [False] * len(floor.data.polygons))
    box('rug', (7.5, 5.6, 0.04), (0, 0.6, 0.02), mat('rug', (0.92, 0.42, 0.32), 0.9), bevel=0.02)
    box('ceiling', (17.6, 14, 0.3), (0, 0, 9.1), mat('ceil', (0.98, 0.97, 0.94), 0.9), bevel=0)
    box('backwall', (17.6, 0.4, 9), (0, 6.4, 4.5), wall, bevel=0)
    box('leftwall', (0.4, 14, 9), (-8.6, 0, 4.5), wall, bevel=0)
    box('rightwall_b', (0.4, 5.8, 9), (8.6, 3.6, 4.5), wall, bevel=0)
    box('rightwall_f', (0.4, 3.4, 9), (8.6, -5.0, 4.5), wall, bevel=0)
    box('lintel', (0.4, 3.6, 2.6), (8.6, -1.2, 7.7), wall, bevel=0)
    box('skirting', (17.6, 0.5, 0.5), (0, 6.15, 0.25), trim, bevel=0)
    # tile band behind the counter
    box('tiles', (7.0, 0.1, 2.2), (-4.8, 6.17, 4.1), mat('tilesw', (0.98, 0.98, 1.0), 0.3), bevel=0)
    box('outside', (90, 0.2, 40), (0, 27, 10), mat('yard', (0.62, 0.86, 0.98), 0.9, emit=0.6), bevel=0)
    # window onto the yard, a tree and a fence
    wx = PLACES['window']['at'][0]
    box('win_hole', (4.2, 0.5, 3.0), (wx, 6.4, 4.8), mat('glass', (0.7, 0.92, 1.0), 0.1, emit=1.2), bevel=0)
    for dz in (-1.55, 1.55):
        box(f'win_h{dz}', (4.5, 0.6, 0.22), (wx, 6.2, 4.8 + dz), trim, bevel=0.04)
    for dx in (-2.15, 0, 2.15):
        box(f'win_v{dx}', (0.22, 0.6, 3.2), (wx + dx, 6.2, 4.8), trim, bevel=0.04)
    box('tree', (2.6, 1.0, 2.2), (wx + 0.8, 9.0, 5.6), mat('leaves', (0.35, 0.7, 0.3), 0.8), bevel=0.4)
    for k in range(6):
        box(f'fence{k}', (0.25, 0.1, 1.4), (wx - 1.9 + k * 0.75, 8.0, 3.9), white, bevel=0.03)
    # counter, stove, toaster, the giant cookie jar (scale prop, hidden letter)
    sx, sy = PLACES['stove']['at'][:2]
    box('counter', (7.0, 1.9, 2.9), (-4.8, sy + 1.2, 1.45), mat('cabinet', (0.98, 0.75, 0.42), 0.6), bevel=0.06)
    box('countertop', (7.2, 2.0, 0.18), (-4.8, sy + 1.2, 2.95), mat('stone', (0.95, 0.95, 0.93), 0.3), bevel=0.04)
    for k in range(3):
        box(f'drawer{k}', (2.0, 0.05, 0.12), (-7.0 + k * 2.2, sy + 0.24, 2.4), wood_d, bevel=0.02)
    cyl('stove_ring', 0.5, 0.08, (sx - 1.4, sy + 1.2, 3.08), mat('iron', (0.15, 0.15, 0.17), 0.4))
    cyl('pan', 0.6, 0.2, (sx - 1.4, sy + 1.2, 3.22), mat('pan', (0.2, 0.2, 0.22), 0.3))
    box('toaster', (0.9, 0.6, 0.7), (sx + 0.2, sy + 1.5, 3.4), red, bevel=0.15)
    # setfx dressing (shotcraft/blink-sets/kitchen.json), hidden unless a shot asks: toast that pops, a kettle that steams
    toast = mat('toast', (0.86, 0.6, 0.3), 0.8)
    W['toast'] = [box(f'toast{k}', (0.5, 0.12, 0.5), (sx + 0.2, sy + 1.5 + dy, 3.45), toast, bevel=0.06)
                  for k, dy in enumerate((-0.11, 0.11))]
    W['toast_home'] = [o.location.copy() for o in W['toast']]
    W['toast_lever'] = box('toast_lever', (0.08, 0.14, 0.08), (sx + 0.67, sy + 1.5, 3.55), mat('lever', (0.15, 0.15, 0.17), 0.4), bevel=0.02)
    W['toast_lever_home'] = W['toast_lever'].location.copy()
    kx, ky = sx - 1.4, sy + 1.2
    kettle_m = mat('kettle', (0.35, 0.62, 0.85), 0.35)
    W['kettle'] = [cyl('kettle_body', 0.48, 0.75, (kx, ky, 3.75), kettle_m, 20),
                   cone('kettle_top', 0.48, 0.2, 0.25, (kx, ky, 4.25), kettle_m, 20),
                   cyl('kettle_knob', 0.1, 0.12, (kx, ky, 4.42), mat('kettle_knob', (0.15, 0.15, 0.17), 0.4), 10),
                   cone('kettle_spout', 0.12, 0.06, 0.6, (kx + 0.55, ky - 0.1, 3.95), kettle_m, 10, rot=(0, math.radians(55), 0)),
                   box('kettle_handle', (0.12, 0.7, 0.12), (kx - 0.5, ky, 4.2), mat('kettle_knob', (0.15, 0.15, 0.17), 0.4), bevel=0.04)]
    W['spout'] = Vector((kx + 0.8, ky - 0.1, 4.15))
    steam = mat('kitchen_steam', (1.0, 1.0, 1.0), 0.9, emit=0.5)
    steam.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.45
    steam.blend_method = 'BLEND'
    steam.shadow_method = 'NONE'
    W['steam'] = [box(f'kitchen_steam{k}', (1, 1, 1), (0, 0, -50), steam, bevel=0.5) for k in range(24)]
    for o in [*W['toast'], W['toast_lever'], *W['kettle'], *W['steam']]:
        o.hide_render = True
    jx, jy, jz = PLACES['counter-top']['at']
    cyl('jar', 0.85, 1.9, (jx, jy, jz + 0.95), mat('jarglass2', (0.82, 0.92, 0.98), 0.1, emit=0.15), 24)
    cyl('jar_lid', 0.92, 0.3, (jx, jy, jz + 2.05), red, 24)
    cyl('jar_knob', 0.25, 0.25, (jx, jy, jz + 2.3), red, 12)
    cookie = mat('cookie', (0.78, 0.5, 0.24), 0.7)
    for k, (dx, dz) in enumerate([(-0.3, 0.4), (0.25, 0.75), (-0.05, 1.15)]):
        cyl(f'cookie{k}', 0.42, 0.14, (jx + dx, jy - 0.9, jz + dz), cookie, 16, rot=(math.radians(90), 0, 0))
    box('jar_label', (1.1, 0.06, 0.6), (jx, jy - 0.86, jz + 1.45), white, bevel=0.03)
    lc = tuple(BIBLE['series']['letterColor'])
    W['letter'] = text('letter', 'Y', (jx + 0.05, jy - 0.92, jz + 1.3), 0.75, lc, extrude=0.06, emit=0.8)
    # fridge with magnets
    fx, fy = PLACES['fridge']['at'][:2]
    box('fridge', (2.5, 2.0, 6.0), (fx, fy + 1.0, 3.0), white, bevel=0.2)
    box('fridge_line', (2.52, 2.02, 0.06), (fx, fy + 1.0, 4.3), mat('gray', (0.7, 0.72, 0.75), 0.4), bevel=0)
    box('fridge_handle', (0.12, 0.15, 1.4), (fx - 0.95, fy - 0.05, 3.4), mat('gray', (0.7, 0.72, 0.75), 0.4), bevel=0.04)
    for k, (dx, dz, c) in enumerate([(-0.6, 4.9, (0.3, 0.7, 1.0)), (0.6, 5.2, (0.4, 0.85, 0.4)), (0.0, 1.7, (1.0, 0.5, 0.6))]):
        box(f'magnet{k}', (0.3, 0.1, 0.3), (fx + dx, fy - 0.03, dz), mat(f'mag{k}', c, 0.4), bevel=0.05)
    # kitchen whiteboard: a drawn eye, crossed out, then the three rules
    bx, by, bz = PLACES['board']['at']
    box('board_frame', (3.4, 0.12, 2.5), (bx, by, bz), mat('boardframe', (0.7, 0.5, 0.3), 0.5), bevel=0.04)
    box('board', (3.2, 0.08, 2.3), (bx, by - 0.04, bz), mat('boardw', (1, 1, 1), 0.2, emit=0.1), bevel=0.02)
    ink = (0.12, 0.25, 0.75)
    eye = []
    eye.append(ring('eye_ring', 0.42, 0.04, 0, mat('eyeink', ink, 0.4), flat=0.55))
    eye[0].location = (bx - 0.9, by - 0.12, bz + 0.05)
    eye[0].rotation_euler = (math.radians(90), 0, 0)
    eye[0].scale = (1, 0.55, 1)
    eye.append(cyl('eye_pupil', 0.14, 0.04, (bx - 0.9, by - 0.12, bz + 0.05), mat('eyeink', ink, 0.4), 16, rot=(math.radians(90), 0, 0)))
    W['board_eye'] = eye
    W['board_cross'] = [box(f'cross{k}', (1.25, 0.03, 0.1), (bx - 0.9, by - 0.15, bz + 0.05), mat('crossred', (0.9, 0.1, 0.1), 0.4),
                            bevel=0.01, rot=(0, math.radians(r), 0)) for k, r in enumerate((32, -32))]
    W['board_rules'] = []
    for k, line in enumerate(['NO DUST', 'NO FLASHES', 'NO SURPRISES']):
        o = text(f'rule{k}', line, (bx + 0.55, by - 0.12, bz + 0.4 - k * 0.45), 0.26, ink, extrude=0.005)
        W['board_rules'].append(o)
    o = text('rule_title', 'NEW RULE', (bx, by - 0.12, bz + 0.85), 0.32, (0.85, 0.12, 0.12), extrude=0.005)
    W['board_rules'].insert(0, o)
    # table and four chairs
    box('table_top', (4.2, 2.8, 0.2), (0, 0, TABLE_Z - 0.1), wood, bevel=0.05)
    box('tablecloth', (4.3, 1.2, 0.04), (0, 0, TABLE_Z + 0.01), mat('cloth', (0.98, 0.96, 0.9), 0.8), bevel=0.01)
    for dx in (-1.85, 1.85):
        for dy in (-1.15, 1.15):
            box(f'tleg{dx}{dy}', (0.25, 0.25, TABLE_Z - 0.2), (dx, dy, (TABLE_Z - 0.2) / 2), wood_d, bevel=0.03)

    def chair(name, x, y, back_dx, back_dy, col):
        cm = mat(f'{name}_m', col, 0.55)
        box(f'{name}_seat', (1.5, 1.5, 0.15), (x, y, SEAT_Z - 0.07), cm, bevel=0.04)
        for dx in (-0.6, 0.6):
            for dy in (-0.6, 0.6):
                box(f'{name}_l{dx}{dy}', (0.18, 0.18, SEAT_Z - 0.15), (x + dx, y + dy, (SEAT_Z - 0.15) / 2), wood_d, bevel=0.02)
        box(f'{name}_back', (1.5 if back_dy else 0.15, 0.15 if back_dy else 1.5, 1.7),
            (x + back_dx * 0.68, y + back_dy * 0.68, SEAT_Z + 0.85), cm, bevel=0.04)
    cx, cy = PLACES['chair']['at'][:2]
    chair('chair_toby', cx, cy, 0, 1, (0.35, 0.7, 0.4))
    # only Toby sits in chapter 1; Dad's and Pip's chairs blocked the low and side angles (review 18/12)
    # birthday morning: a two-tier cake in front of Toby, plates, party cups
    tz = TABLE_Z
    cx2, cy2 = 0.0, 0.55
    cyl('cake_plate', 1.05, 0.06, (cx2, cy2, tz + 0.03), white, 32)
    cyl('cake_low', 0.9, 0.4, (cx2, cy2, tz + 0.26), mat('cake', (0.98, 0.86, 0.9), 0.6), 32)
    cyl('cake_top', 0.6, 0.32, (cx2, cy2, tz + 0.62), mat('cake2', (0.55, 0.85, 0.98), 0.6), 32)
    for k in range(10):
        ang = k / 10 * 2 * math.pi
        cyl(f'sprinkle{k}', 0.07, 0.04, (cx2 + 0.92 * math.cos(ang), cy2 + 0.92 * math.sin(ang), tz + 0.36),
            mat(f'spr{k % 3}', [(1, 0.8, 0.2), (0.9, 0.25, 0.3), (0.3, 0.7, 0.4)][k % 3], 0.5), 8,
            rot=(0, math.radians(90), ang))
    W['flames'] = []
    flame = mat('flame', (1.0, 0.75, 0.2), 0.3, emit=6.0, emit_color=(1.0, 0.7, 0.2))
    for k in range(5):
        ang = k / 5 * 2 * math.pi + 0.3
        x, y = cx2 + 0.38 * math.cos(ang), cy2 + 0.38 * math.sin(ang)
        cyl(f'candle{k}', 0.06, 0.3, (x, y, tz + 0.93), mat(f'cand{k % 2}', [(0.98, 0.98, 1.0), (0.95, 0.3, 0.35)][k % 2], 0.4), 8)
        W['flames'].append(cone(f'flame{k}', 0.08, 0.0, 0.22, (x, y, tz + 1.19), flame, 8))
    for k, (px2, py2) in enumerate([(-1.5, 0.3), (1.5, 0.3), (-1.4, -0.7), (1.4, -0.7)]):
        cyl(f'plate{k}', 0.4, 0.05, (px2, py2, tz + 0.03), white, 20)
        cyl(f'cup{k}', 0.18, 0.4, (px2 + 0.45, py2 + 0.3, tz + 0.2), mat(f'cupc{k}', [(0.95, 0.4, 0.5), (0.35, 0.6, 0.95), (1, 0.8, 0.25), (0.4, 0.8, 0.5)][k], 0.5), 12)
    # balloons and a bunting string on the back wall
    bcols = [(0.95, 0.3, 0.35), (0.35, 0.6, 0.95), (1.0, 0.8, 0.2), (0.45, 0.82, 0.5), (0.85, 0.45, 0.9)]
    for k, (bx3, by3, bz3) in enumerate([(-7.4, 5.2, 6.6), (-6.6, 5.6, 7.2), (7.2, 5.3, 6.4), (6.4, 5.6, 7.0), (7.6, -3.2, 6.8)]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.55, location=(bx3, by3, bz3), segments=20, ring_count=12)
        o = bpy.context.active_object
        o.name = f'balloon{k}'
        o.scale = (1, 1, 1.2)
        o.data.materials.append(mat(f'balloon{k}', bcols[k], 0.25))
        bpy.ops.object.shade_smooth()
        box(f'string{k}', (0.03, 0.03, 2.6), (bx3, by3, bz3 - 1.95), white, bevel=0)
    for k in range(9):
        x = -4.0 + k * 1.0
        box(f'flag{k}', (0.6, 0.05, 0.7), (x, 6.15, 7.6 - 0.25 * math.sin(k / 8 * math.pi)), mat(f'flagc{k % 5}', bcols[k % 5], 0.6),
            bevel=0.02, rot=(0, math.radians(45), 0))
    return W


def animate_kitchen(W, shot, u, t, actors):
    """Kitchen setfx (shotcraft/blink-sets/kitchen.json): steam, toaster-pop, lights-dim. Chapter 1 uses none."""
    fx = shot.get('setfx') or []
    fx = {fx} if isinstance(fx, str) else set(fx)
    # toaster-pop: the lever is down, the toast jumps up at 40 % of the shot and settles sticking out
    pop = 'toaster-pop' in fx
    for o, home in zip(W['toast'], W['toast_home']):
        o.hide_render = not pop
        w = min(1.0, max(0.0, (u - 0.4) / 0.25)) if pop else 0.0
        z = 0.42 * smooth(min(1.0, w * 3)) + 0.45 * math.sin(math.pi * w)
        o.location = home + Vector((0, 0, z))
    W['toast_lever'].hide_render = not pop
    W['toast_lever'].location = W['toast_lever_home'] + Vector((0, 0, -0.25 if pop and u < 0.4 else 0))
    # steam: the kettle on the stove (and any mug held in the shot) breathes white puffs
    steam = 'steam' in fx
    for o in W['kettle']:
        o.hide_render = not steam
    srcs = [W['spout']] if steam else []
    if steam:
        for name in ('prop_mug_0', 'prop_mug_1'):
            m = bpy.data.objects.get(name)
            if m is not None and m.matrix_world.translation.z > -40:
                srcs.append(m.matrix_world @ Vector((0.75, 0, -1.55)))
    n = len(W['steam'])
    for j, o in enumerate(W['steam']):
        if not srcs:
            o.hide_render = True
            o.location = (0, 0, -50)
            continue
        c = srcs[j % len(srcs)]
        ph = (u * 1.3 + j / n * 1.7) % 1.0
        o.hide_render = False
        o.location = c + Vector((0.25 * math.sin(t * 2.4 + j) + 0.5 * ph, 0.15 * math.cos(t * 1.9 + j), ph * 2.2))
        sz = 0.07 + 0.26 * ph * (1 - ph) * 2
        o.scale = (sz, sz, sz * 1.2)
    # lights-dim: the room light sinks to ~35 % over the first 40 % of the shot (power cut, bedtime, a spooky beat)
    base = W.get('_world_base')
    wl = W.get('_world')
    if base and wl:
        k = lerp(1.0, 0.35, smooth(min(1.0, u / 0.4))) if 'lights-dim' in fx else 1.0
        wl['bg'].inputs['Strength'].default_value = base['bg'] * k
        wl['sun'].data.energy = base['sun'] * k
        wl['fill'].data.energy = base['fill'] * k


def build_common(W):
    """Props and effects every set shares: Dad's camera, the popper and confetti, the paper, sparkles, dust."""
    bcols = [(0.95, 0.3, 0.35), (0.35, 0.6, 0.95), (1.0, 0.8, 0.2), (0.45, 0.82, 0.5), (0.85, 0.45, 0.9)]
    # the party camera (Dad) and the confetti popper (Pip)
    W['camera'] = box('camera', (0.5, 0.9, 0.6), (0, 0, -50), mat('cam', (0.15, 0.15, 0.18), 0.4), bevel=0.08)
    W['camflash'] = box('camflash', (0.1, 0.4, 0.2), (0, 0, -50), mat('camflash', (1, 1, 1), 0.2, emit=0.5, emit_color=(1, 1, 1)), bevel=0.02)
    W['popper'] = cone('popper', 0.25, 0.08, 0.7, (0, 0, -50), mat('popper', (0.95, 0.35, 0.6), 0.4), 12)
    W['confetti'] = [box(f'conf{k}', (1, 0.15, 0.6), (0, 0, -50), mat(f'confc{k % 5}', bcols[k % 5], 0.5, emit=0.6), bevel=0.0)
                     for k in range(24)]
    # newspaper for Dad
    W['paper'] = box('paper', (0.1, 1.5, 1.1), (0, 0, -50), mat('paper', (0.94, 0.93, 0.88), 0.8), bevel=0.02)
    # blink sparkles: small yellow stars around the hero
    spark = mat('spark', (1.0, 0.92, 0.35), 0.4, emit=3.0, emit_color=(1.0, 0.9, 0.3))
    W['sparks'] = [box(f'spark{k}', (1, 1, 1), (0, 0, -50), spark, bevel=0.05, rot=(0, math.radians(45), 0)) for k in range(10)]
    # sneeze dust: a cloud of cereal crumbs
    dust = mat('dust', (0.95, 0.85, 0.6), 0.9, emit=0.4)
    W['dust'] = [box(f'dust{k}', (1, 1, 1), (0, 0, -50), dust, bevel=0.2) for k in range(14)]
    return W


def build_insert():
    """The wrist counter in close-up: forearm, green sleeve, round yellow face with the age."""
    I = {}
    o = INSERT
    look = BIBLE['cast'][HERO]['colors']
    box('ins_bg', (40, 0.3, 30), o + Vector((0, 8, 0)), mat('ins_bg', (0.55, 0.8, 0.95), 0.9, emit=0.3), bevel=0)
    box('ins_floor', (40, 30, 0.3), o + Vector((0, 0, -1.6)), mat('ins_floor', (0.86, 0.62, 0.38), 0.9), bevel=0)
    I['arm'] = box('ins_arm', (7.0, 1.5, 1.5), o + Vector((0.5, 0, 0)), mat('skin', tuple(look['skin']), 0.6), bevel=0.2)
    box('ins_sleeve', (3.0, 1.9, 1.9), o + Vector((-3.6, 0, 0)), mat('shirt', tuple(look['shirt']), 0.7), bevel=0.25)
    box('ins_band', (1.0, 1.68, 1.68), o + Vector((0.6, 0, 0)), mat('band', (0.12, 0.12, 0.14), 0.4), bevel=0.12)
    cyl('ins_bezel', 1.05, 0.34, o + Vector((0.6, 0, 0.92)), mat('bezel', tuple(look['item']), 0.35), 32)
    I['screen'] = mat('ins_screen', (0.08, 0.1, 0.14), 0.3, emit=0.3, emit_color=(0.2, 0.25, 0.35))
    cyl('ins_screen', 0.86, 0.08, o + Vector((0.6, 0, 1.1)), I['screen'], 32)
    I['num'] = text('ins_num', '9', o + Vector((0.6, -0.08, 1.15)), 0.82, (1.0, 1.0, 1.0), rot=(0, 0, 0), extrude=0.01, emit=4.0)
    I['unit'] = text('ins_unit', 'AGE', o + Vector((0.6, 0.52, 1.15)), 0.3, (1.0, 0.86, 0.2), rot=(0, 0, 0), extrude=0.01, emit=3.0)
    return I


def build_world(sc):
    world = bpy.data.worlds.new('room')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (1.0, 0.96, 0.9, 1)
    bg.inputs['Strength'].default_value = 0.55
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.active_object
    sun.rotation_euler = Euler((math.radians(50), math.radians(10), math.radians(200)))
    sun.data.energy, sun.data.color = 2.6, (1.0, 0.94, 0.82)
    sun.data.angle = math.radians(8)
    bpy.ops.object.light_add(type='AREA', location=(0, -12, 10))
    fill = bpy.context.active_object
    fill.data.size = 14
    fill.data.energy = 1800
    fill.data.color = (1.0, 0.97, 0.93)
    fill.rotation_euler = Euler((math.radians(55), 0, 0))
    bpy.ops.object.light_add(type='AREA', location=(INSERT.x, -4, 8))
    ins = bpy.context.active_object
    ins.data.size = 6
    ins.data.energy = 900
    ins.rotation_euler = Euler((math.radians(30), 0, 0))
    return dict(sun=sun, fill=fill, bg=bg)


# ---------------------------------------------------------------- age
def look_at_age(age):
    """Mirror of episode.mjs ageLook: continuous height/stoop, stepped hair/beard/glasses/cane, palette."""
    keys = BIBLE['ages']['keys']
    a = keys[0]
    b = keys[-1]
    for i, k in enumerate(keys):
        if k['age'] > age:
            a, b = keys[max(0, i - 1)], k
            break
    else:
        a = b = keys[-1]
    f = 0 if b['age'] == a['age'] else (age - a['age']) / (b['age'] - a['age'])
    pk = BIBLE['ages']['palette']['keys']
    pa, pb = pk[0], pk[-1]
    for i, k in enumerate(pk):
        if k['age'] > age:
            pa, pb = pk[max(0, i - 1)], k
            break
    else:
        pa = pb = pk[-1]
    q = 0 if pb['age'] == pa['age'] else (age - pa['age']) / (pb['age'] - pa['age'])
    return dict(cm=lerp(a['cm'], b['cm'], f), stoop=lerp(a['stoop'], b['stoop'], f), hair=a['hair'], beard=a['beard'],
                glasses=a['glasses'], cane=a['cane'], tint=[lerp(x, y, q) for x, y in zip(pa['tint'], pb['tint'])],
                light=lerp(pa['light'], pb['light'], q))


def age_at(A, t):
    """(age now, blend 0..1 into it, the event) for the counter at time t."""
    a, ev = A['open'], None
    for e in A['events']:
        if t < e['t']:
            break
        ev = e
        a = e['to']
    if ev and not ev.get('instant') and t < ev['t'] + ev['dur']:
        return ev['from'], ev['to'], (t - ev['t']) / ev['dur'], ev
    return a, a, 1.0, ev


class AgeRig:
    """Extra pieces on the hero that switch with age: glasses, beard, cane; hair recolours; stoop."""

    def __init__(self, P):
        self.P = P
        n = P.name
        before = set(bpy.data.objects.keys())
        P.wear('glasses', {'colors': {}}, None)
        self.glasses = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before]
        self.beard_mat = mat('beard', (0.06, 0.05, 0.05), 0.8)
        hd = P.neck
        self.beard = {
            'stubble': [box(f'{n}_stubble', (0.06, 0.8, 0.16), (0.63, 0, 0.12), self.beard_mat, hd, 0.03)],
            'beard': [box(f'{n}_beard', (0.3, 1.2, 0.5), (0.55, 0, 0.06), self.beard_mat, hd, 0.15),
                      box(f'{n}_moust', (0.1, 0.7, 0.16), (0.66, 0, 0.42), self.beard_mat, hd, 0.04)],
            'long': [box(f'{n}_longbeard', (0.35, 1.1, 1.3), (0.55, 0, -0.3), self.beard_mat, hd, 0.25),
                     box(f'{n}_moust2', (0.1, 0.8, 0.18), (0.66, 0, 0.42), self.beard_mat, hd, 0.04)],
        }
        hand = empty(f'{n}_hand_cane', (0, 0, -1.9), P.arm['r'])
        cm = mat('cane', (0.45, 0.28, 0.15), 0.5)
        self.cane = [box(f'{n}_cane', (0.18, 0.18, 2.4), (0.25, 0, -1.0), cm, hand, 0.04),
                     box(f'{n}_canetop', (0.6, 0.2, 0.2), (0.45, 0, 0.18), cm, hand, 0.06)]
        self.hair_objs = [o for o in bpy.data.objects if o.name.startswith(f'{n}_hair') or o.name.startswith(f'{n}_fringe')]
        self.hair_mat = mat('hero_hair', tuple(BIBLE['cast'][HERO]['colors']['hair']), 0.7)
        for o in self.hair_objs:
            o.data.materials.clear()
            o.data.materials.append(self.hair_mat)

    def set(self, L):
        hc = BIBLE['ages']['hairColors'][L['hair']]
        bsdf = self.hair_mat.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*hc, 1)
        bb = self.beard_mat.node_tree.nodes['Principled BSDF']
        bb.inputs['Base Color'].default_value = (*hc, 1)
        kind = {'none': None, 'stubble': 'stubble', 'grey': 'beard', 'white': 'beard', 'long-white': 'long'}.get(L['beard'])
        for k, objs in self.beard.items():
            for o in objs:
                o.hide_render = k != kind
        for o in self.glasses:
            o.hide_render = not L['glasses']
        for o in self.cane:
            o.hide_render = not L['cane']


# ---------------------------------------------------------------- staging
class Stage:
    def __init__(self, faces_dir):
        self.people = {}
        for cid, look in BIBLE['cast'].items():
            self.people[cid] = Person(cid, look, faces_dir)
            self.people[cid].show(False)
        self.rig = AgeRig(self.people[HERO])
        self.faces_dir = faces_dir
        wrist_counter(self.people[HERO])
        self.props = Props()
        self.fx = Particles()


def wrist_counter(P):
    """Toby's counter matches the insert: a round yellow bezel with a dark face, not the kit's green strip."""
    scr = bpy.data.objects.get(f'{P.name}_screen')
    if scr is not None:
        bpy.data.objects.remove(scr, do_unlink=True)
    look = BIBLE['cast'][HERO]['colors']
    cyl(f'{P.name}_bezel', 0.27, 0.14, (0.6, 0, -1.4), mat('bezel', tuple(look['item']), 0.35), 24,
        parent=P.arm['l'], rot=(0, math.pi / 2, 0))
    cyl(f'{P.name}_dial', 0.2, 0.05, (0.68, 0, -1.4), mat('dial', (0.08, 0.1, 0.14), 0.3, emit=0.6,
        emit_color=(1.0, 0.86, 0.2)), 24, parent=P.arm['l'], rot=(0, math.pi / 2, 0))


def hero_scale(cm):
    return cm / 150.8


def actor_pos(a, u):
    at = place(a.get('at', 'table'))
    off = a.get('off', [0, 0])
    p = at + Vector((off[0], off[1], 0))
    if a.get('from'):
        f = place(a['from'])
        k = smooth(min(1.0, u / 0.7))
        p = f.lerp(p, k)
    yaw = a.get('yaw', PLACES.get(a.get('at'), {}).get('yaw', -90) if isinstance(a.get('at'), str) else -90)
    return p, yaw


OWN_FACES = ('blink', 'strain', 'droop', 'shout', 'yawn', 'squint', 'happy-open')


def stage_person(P, a, t, u, phase, stoop=0.0):
    do = a.get('do', 'stand')
    pos, yaw = actor_pos(a, u)
    if a.get('from') and u < 0.7:
        do = 'run' if do == 'run' else 'walk'
    elif do == 'run':
        do = 'stand'
    s = P.scale
    sitting = do.startswith('sit')
    seat = (SEAT_Z / s) if sitting else SEAT
    if do == 'talk':
        p = dict(arms=(10, 30 + 20 * abs(math.sin(t * 5))), arm_out=(0, 6), head=(-3 + 3 * math.sin(t * 7), 0))
    elif do == 'photo':   # both hands up holding the party camera at his face
        p = dict(arms=(92, 92), arm_out=(-14, -14), head=(0, 0))
    elif do == 'look-hands':   # staring down at his own short sleeves
        p = dict(arms=(55, 55), arm_out=(-12, -12), head=(26, 0))
    elif do == 'measure':  # "this small": flat hand held out at hip height, face clear
        p = dict(arms=(4, 55), arm_out=(0, 18), head=(8, 0))
    elif do == 'crouch':   # ducking down: hips low, thighs forward, body bent over the knees, face still up
        # the legs hang from the hips and turn with the lean: forward 75 deg in the world, feet stay on the floor
        p = dict(drop=1.35, lean=40, legs=(115, 115), arms=(85, 85), arm_out=(-12, -12),
                 head=(-28 + math.sin(t * 2.2) * 1.5, 0))
    elif do == 'point-self':   # "me?": right hand flat on his own chest, left arm down
        p = dict(arms=(2, 58), arm_out=(0, -40), head=(-4 + math.sin(t * 2.2) * 1.5, 0), lean=-2)
    else:
        p = act(do, t, phase, seat)
    bob = p.pop('bob', 0.0) * s
    if stoop:
        p['lean'] = p.get('lean', 0) + stoop * 60
        p['head'] = (p.get('head', (0, 0))[0] - stoop * 30, p.get('head', (0, 0))[1])
    P.pose((pos.x, pos.y, pos.z + bob), yaw=yaw, **p)
    face = a.get('face', 'calm')
    if face in OWN_FACES:          # Blink-only decals (tools/blink/faces.py); the kit knows the rest
        P.face('calm')
        P.face_plane.data.materials[0] = face_mat(P.faces_dir, face)
    else:
        P.face(face)
    P.show(True)
    return pos, (SEAT_Z if sitting else pos.z)


SIZES = {  # distance, camera height above the target base, aim height, lens (all x actor scale)
    'close': (6.5, 0, 0, 45),
    'xclose': (3.6, 0, 0, 50),
    'mid': (11.5, 0, 0, 35),
    'low': (5.2, 0, 0, 24),
    'wide': (17.0, 7.0, 2.8, 28),
    'prop': (8.0, 0, 0, 40),
}


def camera_for(cam_spec, u, t, actors):
    on = cam_spec.get('on', 'table')
    size = cam_spec.get('size', 'mid')
    move = cam_spec.get('move', 'still')
    if size == 'prop' and on == 'counter':
        # three inserts in a chapter, three angles: front push, low side slide, top-down snap zoom
        k = smooth(u)
        v = cam_spec.get('variant', 0) % 3
        if v == 1:   # high three-quarter from the hand side, sliding in
            pos = INSERT + Vector((lerp(3.4, 2.6, k), -3.2, 4.4))
            return pos, INSERT + Vector((0.6, 0, 1.1)), 44
        if v == 2:
            z = lerp(7.5, 5.6, min(1.0, u * 3))
            return INSERT + Vector((0.6, -0.9, z)), INSERT + Vector((0.6, 0.05, 1.1)), 46
        pos = INSERT + Vector((-0.4 + lerp(-0.3, 0.3, k), -5.2 * lerp(1.08, 0.94, k), 4.6 * lerp(1.08, 0.94, k)))
        return pos, INSERT + Vector((0.0, 0, 0.7)), 40
    dist, h, aimz, lens = SIZES.get(size, SIZES['mid'])
    az = cam_spec.get('az', -90)
    if on in actors:
        base, s, head, surface = actors[on][:4]
        sh = cam_spec.get('shift', [0, 0])   # frame two people: aim between the target and the other one
        tx, ty = base.x + sh[0], base.y + sh[1]
        bz = 0.0
        if size != 'wide':
            dist *= max(s, 0.8)
            if size in ('close', 'xclose'):
                h, aimz = head.z + 0.1 * s, head.z - 0.45 * s
            elif size == 'mid':
                h, aimz = head.z + 0.3 * s, head.z - 1.4 * s
            else:  # low: lens at the table top, the grown hero towers over the bowls
                h, aimz = LOW_Z[0], head.z - 0.6 * s
    else:
        p = place(on)
        sh = cam_spec.get('shift', [0, 0])   # aim between a place and who stands at it
        tx, ty, bz = p.x + sh[0], p.y + sh[1], 0.0
        if size != 'wide':
            aimz = PLACE_Z.get(on, aimz)
            h = aimz + 0.3
            dist *= 0.55
    k = smooth(u)
    if move == 'push':
        dist *= lerp(1.12, 0.9, k)
    elif move == 'pull':
        dist *= lerp(0.9, 1.15, k)
    elif move == 'drift':
        az += lerp(-6, 6, k)
    elif move == 'crane-up':
        h += lerp(-0.2, 0.5, k) * max(0.4, dist * 0.25)
    elif move == 'crane-down':
        h += lerp(0.4, -0.25, k) * max(0.4, dist * 0.3)
    else:
        az += lerp(-1.2, 1.2, k)
    a = math.radians(az)
    pos = Vector((tx + dist * math.cos(a), ty + dist * math.sin(a), bz + h))
    aim = Vector((tx, ty, bz + aimz))
    if 'aimz' in cam_spec:
        aim.z = cam_spec['aimz']
    if 'lift' in cam_spec:
        pos.z += cam_spec['lift']
    if move == 'shake':
        amp = (0.1 * math.exp(-u * 2.5) + 0.03) * max(0.15, dist / 8)
        pos += Vector((amp * math.sin(t * 61), amp * math.sin(t * 47 + 1), amp * math.sin(t * 53 + 2)))
    return pos, aim, lens


def grade(G, W, L, flash=0.0):
    """The set cools and darkens with age: tint + exposure from the palette keys."""
    G['hs'].inputs['Saturation'].default_value = lerp(1.15, 0.8, max(0.0, 1 - L['light']) / 0.55)
    G['mix'].inputs['Fac'].default_value = 0.35 if flash <= 0 else lerp(0.35, 0.9, flash)
    col = L['tint'] if flash <= 0 else [lerp(c, 1.0, flash) for c in L['tint']]
    G['mix'].inputs[2].default_value = (*col, 1)
    bpy.context.scene.view_settings.exposure = math.log2(max(0.2, L['light']))


def apply(S, W, I, G, cam, shot, t_abs, A):
    u = (t_abs - shot['start']) / max(1e-6, shot['end'] - shot['start'])
    t = t_abs - shot['start']
    props = shot.get('props', [])
    props = props if isinstance(props, list) else list(props)
    a_from, a_to, k, ev = age_at(A, t_abs)
    L0, L1 = look_at_age(a_from), look_at_age(a_to)
    kk = smooth(min(1.0, max(0.0, k)))
    L = dict(L1 if kk > 0.5 else L0)
    L['cm'] = lerp(L0['cm'], L1['cm'], kk)
    L['stoop'] = lerp(L0['stoop'], L1['stoop'], kk)
    for P in S.people.values():
        P.show(False)
    hero = S.people[HERO]
    hero.scale = hero_scale(L['cm'])
    blinking = ev is not None and not ev.get('instant') and -0.25 <= t_abs - ev['t'] < 0.3
    actors = {}
    for i, a in enumerate(shot.get('actors', [])):
        P = S.people[a['id']]
        if a['id'] != HERO:
            P.scale = P.base
        pos, surface = stage_person(P, a, t, u, i * 1.3, L['stoop'] if a['id'] == HERO else 0.0)
        if a['id'] == HERO and (blinking or a.get('face') == 'blink'):
            P.face_plane.data.materials[0] = face_mat(S.faces_dir, 'blink')
        actors[a['id']] = [pos, P.scale, None, surface, a.get('do', 'stand')]
    if HERO in actors:
        S.rig.set(L)   # after show(True): showing a person un-hides every piece, the age pieces included
    bpy.context.view_layer.update()
    for cid, v in actors.items():
        n = S.people[cid].neck.matrix_world.translation
        v[2] = Vector((n.x, n.y, n.z + 0.6 * S.people[cid].scale))
    # held and worn props (shotcraft/blink-props.json), and the particle effects of the shot
    S.props.reset()
    held = {}
    for a in shot.get('actors', []):
        for where in ('hold', 'wear'):
            if a.get(where):
                root = S.props.attach(a[where], S.people[a['id']], where)
                if where == 'hold':
                    held[a['id']] = (a[where], root)
    # fx "burst" pops the balloon its holder carries (props.py pop_point), then the pieces ring out from it
    S.fx.run(shot.get('fx'), u, t, actors, HERO, S.props.pop_point(shot.get('fx'), held, HERO, u))
    dress = W.get('_dress') or []   # chapter-level setfx (brief blink.setfx + the time variant's setfx)
    if dress:
        own = shot.get('setfx') or []
        shot = {**shot, 'setfx': list(dict.fromkeys([*([own] if isinstance(own, str) else own), *dress]))}
    if W.get('_animate'):
        W['_animate'](W, shot, u, t, actors)
    # a person on the yard swing rocks with the seat (yard.py swing_pose: offset + pitch about the top bar)
    sfx = shot.get('setfx') or []
    if W.get('swing_pose') and 'swing' in ([sfx] if isinstance(sfx, str) else sfx):
        off, pitch = W['swing_pose'](t)
        for a in shot.get('actors', []):
            if a.get('at') == 'yard-swing':
                R = S.people[a['id']].root
                R.location = R.location + off
                R.rotation_euler.x += math.radians(pitch)
                actors[a['id']][0] = actors[a['id']][0] + off
                if actors[a['id']][2] is not None:
                    actors[a['id']][2] = actors[a['id']][2] + off
        bpy.context.view_layer.update()
    # sparkles at the blink, around the hero's head
    show = ev is not None and not ev.get('instant') and 0 <= t_abs - ev['t'] < 0.7 and HERO in actors
    for j, sp in enumerate(W['sparks']):
        if show:
            f = (t_abs - ev['t']) / 0.7
            ang = j / len(W['sparks']) * 2 * math.pi + f * 1.5
            r = hero.scale * (1.0 + 2.2 * f)
            c = actors[HERO][2]
            sp.location = (c.x + r * math.cos(ang) * 0.4, c.y + r * math.sin(ang) - 0.3, c.z + r * 0.55 * math.sin(ang * 2 + j))
            sz = 0.35 * math.sin(min(1.0, f) * math.pi) + 1e-4
            sp.scale = (sz, sz, sz)
        else:
            sp.location = (0, 0, -50)
    # sneeze dust
    for j, dd in enumerate(W['dust']):
        if shot.get('fx') == 'dust' and HERO in actors and 'pip' in actors:
            f = min(1.0, max(0.0, (u - 0.35) / 0.6))
            src = actors['pip'][2]
            dst = actors[HERO][2]
            p = src.lerp(dst, f)
            p += Vector((0.4 * math.sin(j * 2.1), 0.3 * math.cos(j * 1.7), 0.35 * math.sin(j * 3.3))) * (0.5 + f * 2)
            dd.location = p
            sz = (0.12 + 0.18 * f) * (0.6 + 0.4 * ((j * 7) % 5) / 5) if f > 0 else 1e-4
            dd.scale = (sz, sz, sz)
        else:
            dd.location = (0, 0, -50)
    # whiteboard: eye drawn, crossed out, then the rules written line by line
    board = 'board-rules' in props
    for o in W.get('board_eye', []):
        o.hide_render = not board
    cross = smooth(min(1.0, max(0.0, (u - 0.05) / 0.2))) if board else 0
    for c in W.get('board_cross', []):
        c.hide_render = cross <= 0
        c.scale = (max(1e-3, cross), 1, 1)
    for j, o in enumerate(W.get('board_rules', [])):
        w = smooth(min(1.0, max(0.0, (u - 0.25 - j * 0.15) / 0.15))) if board else 0
        o.hide_render = w <= 0
        o.scale = (max(1e-3, w), 1, 1)
    W['letter'].hide_render = not shot.get('letter')
    # candles lit only when the shot asks for them
    for fl in W.get('flames', []):
        fl.hide_render = 'candles' not in props
        fl.scale = (1, 1, 1 + 0.15 * math.sin(t * 17 + fl.location.x * 9))
    # Dad's camera in front of his face; the flash pops at the shot's blink
    if 'camera' in props and 'dad' in actors:
        D = S.people['dad']
        yawr = D.root.rotation_euler.z
        fwd = Vector((math.cos(yawr), math.sin(yawr), 0))
        # aiming: at his face; shouting: dropped to his belly so the open mouth reads
        drop = -1.2 if actors['dad'][4] == 'shout' else -0.55
        c = actors['dad'][2] + fwd * (0.9 * D.scale) + Vector((0, 0, drop * D.scale))
        W['camera'].location = c
        W['camera'].rotation_euler = (0, 0, yawr)
        W['camera'].scale = (D.scale,) * 3
        W['camflash'].location = c + fwd * 0.3 * D.scale + Vector((0, 0, 0.42 * D.scale))
        W['camflash'].rotation_euler = (0, 0, yawr)
        pop = ev is not None and not ev.get('instant') and -0.05 <= t_abs - ev['t'] < 0.2
        W['camflash'].active_material = mat('camflash_on' if pop else 'camflash', (1, 1, 1), 0.2,
                                           emit=40.0 if pop else 0.5, emit_color=(1, 1, 1))
    else:
        W['camera'].location = (0, 0, -50)
        W['camflash'].location = (0, 0, -50)
    # Pip's confetti popper and the burst that flies at Toby
    if 'popper' in props and 'pip' in actors:
        Pp = S.people['pip']
        W['popper'].location = Pp.arm['r'].matrix_world @ Vector((0.6, 0, -2.2))
        W['popper'].rotation_euler = (math.radians(70), 0, Pp.root.rotation_euler.z + math.radians(90))
        W['popper'].scale = (Pp.scale * 1.3,) * 3
    else:
        W['popper'].location = (0, 0, -50)
    for j, cf in enumerate(W['confetti']):
        if shot.get('fx') == 'confetti' and HERO in actors and 'pip' in actors:
            at = (shot.get('blink') or {}).get('at', 0.5)
            f = min(1.0, max(0.0, (u - (at - 0.25)) / 0.25))   # reaches his face as he blinks
            src, dst = actors['pip'][2], actors[HERO][2]
            pp = src.lerp(dst + Vector((0, 0, 1.0)), f)
            pp += Vector((0.9 * math.sin(j * 2.3), 0.6 * math.cos(j * 1.3), 0.8 * math.sin(j * 3.1))) * (0.3 + f * 2.2)
            pp.z -= f * f * 1.2 * (j % 3) * 0.4
            cf.location = pp
            cf.rotation_euler = (j + t * 6, j * 0.7 + t * 4, j * 1.3)
            sz = 0.22 if f > 0 else 1e-4
            cf.scale = (sz, sz, sz)
        else:
            cf.location = (0, 0, -50)
    # Dad's newspaper
    if 'paper' in props and 'dad' in actors:
        hand = S.people['dad'].arm['r'].matrix_world @ Vector((0.6, 0, -2.0))
        W['paper'].location = hand
        W['paper'].rotation_euler = (0, 0, S.people['dad'].root.rotation_euler.z)
        W['paper'].scale = (S.people['dad'].scale,) * 3
    else:
        W['paper'].location = (0, 0, -50)
    # wrist counter insert: ticks from the old age to the new one
    if shot['cam'].get('on') == 'counter':
        last = [e for e in A['events'] if e['t'] <= shot['end'] and not e.get('instant')]
        e = last[-1] if last else None
        n = a_to
        if e and shot['start'] - e['t'] < 4.0:
            n = e['from'] if t < 0.5 else e['to']
        I['num'].data.body = str(n)
        pop = 1.0 + 0.35 * max(0.0, 1 - abs(t - 0.5) / 0.25)
        I['num'].scale = (pop, pop, pop)
    flash = 0.0
    if ev is not None and not ev.get('instant') and 0 <= t_abs - ev['t'] < 0.25 and HERO in actors:
        flash = 1 - (t_abs - ev['t']) / 0.25
    if shot.get('fx') == 'flash' and ev is not None and 0 <= t_abs - ev['t'] < 0.35:
        flash = max(flash, 1 - (t_abs - ev['t']) / 0.35) * 1.0   # Dad's camera flash: a full white pop
    else:
        flash *= 0.5
    grade(G, W, L1 if kk > 0.5 else L0, flash)
    pos, aim, lens = camera_for(dict(shot['cam']), u, t, actors)
    look_at(cam, pos, aim, lens)
    return actors


# ---------------------------------------------------------------- probes: is the letter on screen, do actors overlap
LETTER_PX = 40          # a letter shorter than this (at 1920x1080) does not read
INSIDE = 1.2            # actor roots closer than this (x their mean scale) are always "inside"
# footprints in person units (x scale), half-depth along the facing, half-width across it:
TORSO = (0.5, 1.0)      # torsos overlap -> "inside" (one person stands in the other)
REACH = (0.6, 2.0)      # shoulders + arms overlap -> "tight" (reviewers: off +-1.7 too close, +-2.4 safe side by side)
SINK = 0.05             # torsos overlapping deeper than this (x scale) -> "inside" (0.08 already shows an arm in a body); an edge touch is "tight"


def _project(sc, cam, pts):
    """Camera-view box of world points: (x0, y0, x1, y1) in 0..1, clipped, the unclipped box, and all in front."""
    from bpy_extras.object_utils import world_to_camera_view
    v = [world_to_camera_view(sc, cam, p) for p in pts]
    front = all(p.z > 0 for p in v)
    xs, ys = [p.x for p in v], [p.y for p in v]
    full = (min(xs), min(ys), max(xs), max(ys))
    clip = (max(0.0, full[0]), max(0.0, full[1]), min(1.0, full[2]), min(1.0, full[3]))
    return clip, full, front


def _area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _occluded(sc, cam, obj, targets):
    """Share of target points whose ray from the camera hits something rendered before the object."""
    dg = bpy.context.evaluated_depsgraph_get()
    o = cam.matrix_world.translation
    hit_n = 0
    for p in targets:
        d = p - o
        dist = d.length
        d.normalize()
        start, left = o.copy(), dist
        for _ in range(8):
            ok, loc, _n, _i, hit, _m = sc.ray_cast(dg, start, d, distance=left)
            if not ok:
                break
            h = hit.original if hasattr(hit, 'original') else hit
            if h == obj or (h.parent is not None and h.parent == obj):
                break
            if h.hide_render or (loc - o).length > dist - 0.05:
                step = (loc - start).length + 1e-3
                start, left = loc + d * 1e-3, left - step
                if left <= 0:
                    break
                continue
            hit_n += 1
            break
    return hit_n / max(1, len(targets))


def probe_letter(sc, cam, W):
    """The gold letter seen from the camera: in frame, height in px at 1920x1080, share occluded."""
    o = W.get('letter')
    if o is None or o.hide_render:
        return None
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    clip, full, front = _project(sc, cam, corners)
    frac = _area(clip) / max(1e-9, _area(full))
    in_frame = front and frac >= 0.5
    h = (clip[3] - clip[1]) * 1080 if front else 0.0
    occ = 0.0
    if in_frame:
        c = sum(corners, Vector()) / 8
        occ = _occluded(sc, cam, o, [c] + [c.lerp(k, 0.5) for k in corners[::2]])
    return {'inFrame': bool(in_frame), 'heightPx': round(max(0.0, h), 1), 'occluded': round(occ, 2)}


def _footprint(P, half):
    """Floor rectangle of a person: centre, facing axis, side axis, half-extents (scaled)."""
    m = P.root.matrix_world
    c = m.translation
    fx = (m.to_3x3() @ Vector((1, 0, 0)))
    fx.z = 0
    fx = fx.normalized() if fx.length > 1e-6 else Vector((1, 0, 0))
    return Vector((c.x, c.y)), Vector((fx.x, fx.y)), Vector((-fx.y, fx.x)), (half[0] * P.scale, half[1] * P.scale)


def _penetration(r1, r2):
    """How deep two oriented floor rectangles overlap (separating-axis test): <= 0 apart, > 0 the overlap."""
    c1, a1, b1, h1 = r1
    c2, a2, b2, h2 = r2
    d = c2 - c1
    pen = 1e9
    for ax in (a1, b1, a2, b2):
        p1 = h1[0] * abs(a1.dot(ax)) + h1[1] * abs(b1.dot(ax))
        p2 = h2[0] * abs(a2.dot(ax)) + h2[1] * abs(b2.dot(ax))
        pen = min(pen, p1 + p2 - abs(d.dot(ax)))
    return pen


def probe_overlap(sc, cam, S, actors):
    """Pairs of staged actors on screen that stand in each other: kind "inside" (torsos overlap, or roots nearer
    than INSIDE x scale) or "tight" (shoulders/arms overlap), root distance, share of the smaller screen box overlapped."""
    boxes = {}
    for aid, v in actors.items():
        P = S.people[aid]
        base, s = P.root.matrix_world.translation.copy(), P.scale
        top = (v[2].z if v[2] is not None else base.z + 5.2 * s) + 0.7 * s
        pts = [Vector((base.x + dx * s, base.y + dy * s, z)) for dx in (-0.8, 0.8) for dy in (-0.8, 0.8) for z in (base.z, top)]
        clip, _full, front = _project(sc, cam, pts)
        boxes[aid] = (P, base, s, clip if front and _area(clip) > 0 else None)
    out = []
    ids = sorted(boxes)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            Pa, pa, sa, ba = boxes[a]
            Pb, pb, sb, bb = boxes[b]
            if ba is None or bb is None or abs(pa.z - pb.z) > 3.0:
                continue
            d = math.hypot(pa.x - pb.x, pa.y - pb.y)
            m = (sa + sb) / 2
            torso = _penetration(_footprint(Pa, TORSO), _footprint(Pb, TORSO))
            reach = _penetration(_footprint(Pa, REACH), _footprint(Pb, REACH))
            if d < INSIDE * m or torso > SINK * m:
                kind = 'inside'
            elif reach > 0:
                kind = 'tight'
            else:
                continue
            inter = (max(ba[0], bb[0]), max(ba[1], bb[1]), min(ba[2], bb[2]), min(ba[3], bb[3]))
            share = _area(inter) / max(1e-9, min(_area(ba), _area(bb)))
            out.append({'a': a, 'b': b, 'dist': round(d, 2), 'kind': kind, 'torso': round(max(0.0, torso), 2),
                        'reach': round(max(0.0, reach), 2), 'screenOverlap': round(share, 2)})
    return out


def probe_preview(S, W, I, G, cam, sc, shots, A, work, pick):
    """Sample every letter shot each 0.1 s and every shot at 10/50/90 % (no render) -> letters.json, overlap.json."""
    letters, overlap = [], []
    for i in pick:
        s = shots[i - 1]
        a, b = s['start'], s['end']
        if s.get('letter'):
            n = max(1, int((b - a) / 0.1))
            rows = []
            for k in range(n):
                apply(S, W, I, G, cam, s, a + (k + 0.5) * (b - a) / n, A)
                rows.append(probe_letter(sc, cam, W) or {'inFrame': False, 'heightPx': 0.0, 'occluded': 0.0})
            apply(S, W, I, G, cam, s, preview_time(s, A), A)
            prev = probe_letter(sc, cam, W) or {'inFrame': False, 'heightPx': 0.0, 'occluded': 0.0}
            dt = (b - a) / n
            # readable = in frame, >= 40 px AND at most half covered (probe.readable; covered letters used to count)
            letters.append({'n': i, 'id': s['id'], 'start': a, 'end': b, 'preview': prev, 'samples': n,
                            'visibleSec': round(sum(readable(r, LETTER_PX) for r in rows) * dt, 2),
                            'offscreenSec': round(sum(not r['inFrame'] for r in rows) * dt, 2),
                            'smallSec': round(sum(r['inFrame'] and r['heightPx'] < LETTER_PX for r in rows) * dt, 2),
                            'occludedSec': round(sum(covered(r, LETTER_PX) for r in rows) * dt, 2),
                            'maxHeightPx': max(r['heightPx'] for r in rows), 'rows': rows})
        seen = {}
        for uu in (0.1, 0.5, 0.9):
            actors = apply(S, W, I, G, cam, s, a + uu * (b - a), A)
            bpy.context.view_layer.update()
            for w in probe_overlap(sc, cam, S, actors):
                k = (w['a'], w['b'])
                if k not in seen or w['dist'] < seen[k]['dist']:
                    seen[k] = dict(w, at=uu)
        for w in seen.values():
            overlap.append({'n': i, 'id': s['id'], **w})
    total = round(sum(x['visibleSec'] for x in letters), 2)
    json.dump({'res': [1920, 1080], 'minPx': LETTER_PX, 'shots': letters, 'visibleTotal': total},
              open(os.path.join(work, 'letters.json'), 'w'), indent=1)
    json.dump({'inside': INSIDE, 'torso': TORSO, 'reach': REACH, 'sink': SINK, 'pairs': overlap}, open(os.path.join(work, 'overlap.json'), 'w'), indent=1)
    print(f'[blink] probe: letter visible {total:.2f} s in {len(letters)} letter shots, {len(overlap)} close actor pairs', flush=True)


def lineup(S, W, G, cam, sc, out):
    """Age sheet: Toby at the ruler ages side by side on a plain floor, each with his age sign."""
    ages = [9, 12, 16, 25, 40, 70, 100]
    sc.render.resolution_x, sc.render.resolution_y = 1920, 720
    base = S.people[HERO]
    # one stand-in per age: build extra heroes
    look = BIBLE['cast'][HERO]
    for i, age in enumerate(ages):
        P = base if i == 0 else Person(f'toby{age}', look, S.faces_dir)
        rig = S.rig if i == 0 else AgeRig(P)
        L = look_at_age(age)
        P.scale = hero_scale(L['cm'])
        x = LINEUP.x + (i - 3) * 4.3
        p = act('stand', 0.3, i)
        p['lean'] = p.get('lean', 0) + L['stoop'] * 60
        if L['cane']:
            p['arms'] = (4, 30)
        P.pose((x, LINEUP.y, 0), yaw=-90, **p)
        P.face('happy' if age < 70 else 'calm')
        P.show(True)
        rig.set(L)
        txt = text(f'age{age}', str(age), (x, LINEUP.y - 1.6, 0.3), 0.9, (1.0, 0.86, 0.2), rot=(math.radians(90), 0, 0), extrude=0.05, emit=1.0)
        # each stand-in gets its own hair material colour (the rig recolours a shared one)
        hc = BIBLE['ages']['hairColors'][L['hair']]
        hm = mat(f'hair{age}', tuple(hc), 0.7)
        for o in rig.hair_objs:
            o.data.materials.clear()
            o.data.materials.append(hm)
        for objs in rig.beard.values():
            for o in objs:
                o.data.materials.clear()
                o.data.materials.append(hm)
    grade(G, W, look_at_age(9))
    box('lineup_floor', (80, 40, 0.2), LINEUP + Vector((0, 0, -0.1)), mat('lu_floor', (0.86, 0.62, 0.38), 0.8), bevel=0)
    box('lineup_bg', (80, 0.3, 30), LINEUP + Vector((0, 6, 10)), mat('lu_bg', (0.6, 0.84, 0.96), 0.9, emit=0.3), bevel=0)
    bpy.ops.object.light_add(type='AREA', location=(LINEUP.x, LINEUP.y - 14, 12))
    li = bpy.context.active_object
    li.data.size, li.data.energy = 30, 6000
    li.rotation_euler = Euler((math.radians(45), 0, 0))
    look_at(cam, LINEUP + Vector((0, -40, 4.0)), LINEUP + Vector((0, 0, 3.0)), 38)
    sc.render.filepath = os.path.join(os.path.abspath(out), 'lineup.png')
    bpy.ops.render.render(write_still=True)
    print('[blink] lineup', flush=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--timeline', default='')
    ap.add_argument('--setcheck', default='', help='render a set on its own: a wide and one mid shot per place')
    ap.add_argument('--faces', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--res', nargs=2, type=int, default=[960, 540])
    ap.add_argument('--samples', type=int, default=8)
    ap.add_argument('--frames', default='')
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--shots', default='')
    ap.add_argument('--lineup', action='store_true')
    ap.add_argument('--probe', default='', help='where letters.json / overlap.json go (default: the parent of --out)')
    ap.add_argument('--probe-only', action='store_true', help='with --preview: only the probes, no frames')
    args = ap.parse_args(argv)
    work = os.path.abspath(args.probe or os.path.dirname(os.path.abspath(args.out)))
    tl = json.load(open(args.timeline)) if args.timeline else {'ages': {'open': 14, 'events': []}, 'fps': 30, 'shots': []}
    if args.setcheck:
        tl['set'] = args.setcheck
    A = tl['ages']
    fps = tl.get('fps', 30)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = args.res
    sc.render.fps = fps
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = args.samples
    sc.eevee.use_soft_shadows = True
    sc.eevee.use_gtao = True
    sc.eevee.gtao_distance = 1.0
    sc.eevee.shadow_cascade_size = '2048'
    sc.eevee.shadow_cube_size = '512'
    sc.eevee.use_bloom = True
    sc.eevee.bloom_intensity = 0.03
    set_name = tl.get('set', 'kitchen')
    mod = None
    if set_name == 'kitchen':
        W = build_kitchen()
        W['_animate'] = animate_kitchen
    else:
        spec = importlib.util.spec_from_file_location(f'blinkset_{set_name}', os.path.join(HERE, 'sets', f'{set_name}.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        W = mod.build(PLACES, BIBLE)
        if hasattr(mod, 'animate'):   # set-only motion: pigeons, swing, TV screen ... (shot "setfx")
            W['_animate'] = mod.animate
    LOW_Z[0] = SETS.get(set_name, {}).get('lowZ', TABLE_Z + 0.15)
    build_common(W)
    if tl.get('letter') and W.get('letter') is not None:
        W['letter'].data.body = tl['letter']
    place_letter(W, set_name, tl.get('letterPlace'))
    I = build_insert()
    world = build_world(sc)
    W['_world'] = world
    wl = SETS.get(set_name, {}).get('world')
    vt = SETS.get(set_name, {}).get('variants', {}).get(tl.get('time', ''), {})
    W['_time'] = tl.get('time', '')   # sets may read it (night lamp, moon ...)
    W['_dress'] = list(dict.fromkeys([*(tl.get('setfx') or []), *(vt.get('setfx') or [])]))
    if vt.get('world'):   # e.g. the bedroom at night
        wl = {**(wl or {}), **vt['world']}
    if wl:   # outdoor sky, night bedroom ...
        world['bg'].inputs['Color'].default_value = (*wl.get('bg', (1.0, 0.96, 0.9)), 1)
        world['bg'].inputs['Strength'].default_value = wl.get('strength', 0.55)
        world['sun'].data.energy = wl.get('sun', 2.6)
        world['sun'].data.color = tuple(wl.get('sunColor', (1.0, 0.94, 0.82)))
        world['fill'].data.energy = wl.get('fill', 1800)
    W['_world_base'] = dict(bg=world['bg'].inputs['Strength'].default_value, sun=world['sun'].data.energy,
                            fill=world['fill'].data.energy)
    G = build_grade(sc)
    S = Stage(os.path.abspath(args.faces))
    cam_data = bpy.data.cameras.new('cam')
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.sensor_width = 36
    cam_data.clip_start = 0.01
    cam_data.clip_end = 500
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(args.out, exist_ok=True)
    if args.lineup:
        lineup(S, W, G, cam, sc, args.out)
        return
    if mod is not None and hasattr(mod, 'prepare'):   # e.g. the living room renders Grandma for the TV once
        def still(shot, path, res=(480, 270)):
            keep = (sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath)
            sc.render.resolution_x, sc.render.resolution_y = res
            apply(S, W, I, G, cam, shot, shot['start'] + 0.6 * (shot['end'] - shot['start']), A)
            tmp = f'{path}.{os.getpid()}.png'
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            os.replace(tmp, path)
            sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = keep
        os.makedirs(work, exist_ok=True)
        mod.prepare(W, tl, still, work)
    if args.setcheck:
        setcheck(S, W, I, G, cam, sc, args.out, args.setcheck)
        return
    shots = tl['shots']
    if args.preview:
        pick = [int(x) for x in args.shots.split(',')] if args.shots else range(1, len(shots) + 1)
        os.makedirs(work, exist_ok=True)
        probe_preview(S, W, I, G, cam, sc, shots, A, work, range(1, len(shots) + 1))   # always the whole chapter
        if args.probe_only:
            return
        for i in pick:
            s = shots[i - 1]
            t = preview_time(s, A)
            apply(S, W, I, G, cam, s, t, A)
            sc.render.filepath = os.path.join(os.path.abspath(args.out), f'shot-{i:02d}.png')
            bpy.ops.render.render(write_still=True)
            json.dump({'t': t, 'id': s['id']}, open(os.path.join(os.path.abspath(args.out), f'shot-{i:02d}.json'), 'w'))
            print(f'[blink] preview shot {i} {s["id"]} t={t:.2f}', flush=True)
        return
    total = round((tl['card']['start'] if tl.get('card') else tl['duration']) * fps)   # the end card is 2D
    lo, hi = (map(int, args.frames.split('-')) if args.frames else (0, total - 1))
    rows = []   # what the probes saw on every frame of this job (tools/blink/probe.py --full merges the jobs)
    for f in range(lo, hi + 1):
        if f % args.step:
            continue
        path = os.path.join(os.path.abspath(args.out), f'{f:05d}.png')
        t = (f + 0.5) / fps
        s = next((x for x in shots if x['start'] <= t < x['end']), shots[-1])
        actors = apply(S, W, I, G, cam, s, t, A)
        bpy.context.view_layer.update()
        row = {'f': f, 'n': shots.index(s) + 1, 'id': s['id']}
        if s.get('letter'):
            row['letter'] = probe_letter(sc, cam, W)
        close = probe_overlap(sc, cam, S, actors)
        if close:
            row['overlap'] = close
        rows.append(row)
        if os.path.exists(path):
            continue
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'[blink] frame {f} shot {s["id"]}', flush=True)
    os.makedirs(os.path.join(work, 'probe'), exist_ok=True)
    json.dump({'fps': fps, 'step': args.step, 'minPx': LETTER_PX, 'frames': rows},
              open(os.path.join(work, 'probe', f'render-{lo:05d}-{hi:05d}.json'), 'w'))


def place_letter(W, set_name, name):
    """Move the gold letter to one of the set's letter places (blink.letter.place; shotcraft/blink-sets/<set>.json
    letterPlaces). The default place is the one the set builds, so a chapter without a place is unchanged.
    A place gives at (x, y, z), rot (degrees, the text's own Euler: (90, 0, 0) faces -y), size, and optionally a
    card (size [w, h], color) standing just behind the letter, so the gold reads on a pale wall or a white fridge."""
    if not name or W.get('letter') is None:
        return
    spots = SETS.get(set_name, {}).get('letterPlaces', {})
    spec = spots.get(name) or next((v for v in spots.values() if v.get('place') == name or name in v.get('aliases', [])), None)
    if spec is None:
        raise KeyError(f'letter place "{name}" is not in shotcraft/blink-sets/{set_name}.json letterPlaces')
    if spec.get('default'):
        return
    o = W['letter']
    o.location = tuple(spec['at'])
    o.rotation_euler = tuple(math.radians(a) for a in spec.get('rot', (90, 0, 0)))
    o.data.size = spec.get('size', 0.75)
    card = spec.get('card')
    if card:   # in the letter's own frame: the text lies in local xy, its front toward local +z
        w, h = card['size']
        c = box('letter_card', (w, h, 0.04), (0, 0, -(o.data.extrude + 0.03)), mat('letter_card', tuple(card['color']), 0.5),
                bevel=0.03)
        c.parent = o
        c.matrix_parent_inverse.identity()
        c.rotation_euler = (0, 0, 0)


def setcheck(S, W, I, G, cam, sc, out, name):
    """The set alone: a wide from the front, then Toby (14) at each place in a mid shot from the place's camera side."""
    A = {'open': 14, 'events': []}
    room = [k for k, v in PLACES.items() if v.get('set', 'kitchen') == name and 'yaw' in v]
    shots = [{'id': 'wide', 'start': 0, 'end': 1, 'cam': {'on': room[0] if room else 'table', 'size': 'wide'},
              'actors': [{'id': 'toby', 'at': room[0], 'face': 'happy'}] if room else []}]
    for k in room:
        shots.append({'id': k, 'start': 0, 'end': 1, 'cam': {'on': 'toby', 'size': 'mid', 'az': PLACES[k].get('camAz', -90)},
                      'actors': [{'id': 'toby', 'at': k, 'do': PLACES[k].get('do', 'stand'), 'face': 'happy'}], 'letter': True})
    for s in shots:
        apply(S, W, I, G, cam, s, 0.6, A)
        if s['id'] == 'wide':   # the whole room from the front, high
            look_at(cam, Vector((0, -19, 9)), Vector((0, 1.5, 2.5)), 24)
        sc.render.filepath = os.path.join(os.path.abspath(out), f'set-{name}-{s["id"]}.png')
        bpy.ops.render.render(write_still=True)
        print(f'[blink] setcheck {name} {s["id"]}', flush=True)


def preview_time(s, A):
    """The moment a preview frame shows: the blink itself, else 60% in (hook: 10%)."""
    if s.get('blink'):
        ev = next((e for e in A['events'] if e.get('shot') == s['id']), None)
        if ev:
            return ev['t'] + 0.05
    if s.get('id') == 'hook':
        return s['start'] + (s['end'] - s['start']) * 0.15
    if s.get('cam', {}).get('on') == 'counter':
        return s['start'] + 0.75
    if 'board-rules' in (s.get('props') or []):
        return s['start'] + (s['end'] - s['start']) * 0.92
    return s['start'] + (s['end'] - s['start']) * 0.6


if __name__ == '__main__':
    main()
