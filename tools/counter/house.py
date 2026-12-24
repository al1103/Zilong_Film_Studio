"""house.py — render a "truyện có bộ đếm" chapter (docs/counter-stories.md) in Blender.

Nhà Bin is built once in code: a Vietnamese kitchen (patterned tiles, cream walls, wooden table,
rice cooker, fridge with a whiteboard, window onto a banana tree) and the cast from
shotcraft/counter-bible.json as blocky R6 people (tools/blocky/kit.py). The counter is the hero's
height: the timeline's `heights` events scale Bin in place (with a blocky poof), the wrist meter
insert shows the number, and low shots put the camera at Bin's eye level so the props tower over him.
Nothing comes from Roblox or any other channel. Every pose and camera is a pure function of time.

  blender -b --factory-startup --python tools/counter/house.py -- --timeline tl.json --faces DIR --out DIR \
      [--res 960 540] [--samples 8] [--frames 0-99] [--step 2] [--preview] [--shots 1,4,9]
"""
import argparse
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

BIBLE = json.load(open(os.path.join(ROOT, 'shotcraft', 'counter-bible.json')))
PLACES = BIBLE['house']['places']
COUNTER = BIBLE['series']['counter']
HERO = COUNTER['who']
LETTER = (BIBLE['series'].get('letters') or 'T').replace(' ', '')[0]  # set per episode from the brief
TABLE_Z = 2.6
SEAT_Z = 1.55
INSERT = Vector((300, 0, 0))   # the wrist-meter insert set, far from the kitchen
PLACE_Z = {'table': 2.6, 'fridge': 3.6, 'stove': 3.2, 'door': 3.0, 'chair': 2.0, 'top': 2.8, 'window': 3.6}


def place(name):
    p = PLACES[name]['at'] if isinstance(name, str) else name
    return Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))


def tile_mat():
    m = bpy.data.materials.new('tiles')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.35
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ck = nt.nodes.new('ShaderNodeTexChecker')
    ck.inputs['Color1'].default_value = (*lin((0.86, 0.38, 0.3)), 1)
    ck.inputs['Color2'].default_value = (*lin((0.95, 0.88, 0.74)), 1)
    ck.inputs['Scale'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    if DT.on():            # grout lines on the same grid, and glaze that is not one flat shine
        t = DT.Tree(m)
        br = t.new('ShaderNodeTexBrick', Scale=0.6)
        br.offset = 0.0
        for k, v in (('Color1', 1.02), ('Color2', 0.93), ('Mortar', 0.62)):
            br.inputs[k].default_value = (v, v, v, 1)
        br.inputs['Mortar Size'].default_value = 0.022
        br.inputs['Mortar Smooth'].default_value = 0.4
        br.inputs['Brick Width'].default_value = br.inputs['Row Height'].default_value = 1.0
        t.link(t.obj, br.inputs['Vector'])
        t.tint(br.outputs['Color'])
        g = t.noise(1.3, None, 3.0, 0.6)
        t.tint(t.remap(g, 0.35, 0.7, 0.93, 1.03))
        t.rough(t.remap(g, 0.3, 0.7, 0.22, 0.45))
    return m


def kitchen_detail(sx, sy, fx, fy, wx):
    """Panelled walls, cabinet doors, glazed tiles over the counter, hanging tools, pictures, curtains
    (owner 23/12 "Nâng cả ba loại"). One mesh; nothing stands where an actor or a story prop goes."""
    cab = tuple(c * 0.90 for c in (0.55, 0.78, 0.74))
    mats = [mat('trim', (0.42, 0.74, 0.7), 0.6), mat('panel', (0.93, 0.86, 0.72), 0.7), mat('cabdoor', cab, 0.5),
            mat('steel', (0.7, 0.72, 0.75), 0.35, metal=0.7), mat('walltile', (0.93, 0.96, 0.95), 0.25), mat('walltile2', (0.62, 0.82, 0.8), 0.25),
            mat('curtain_k', (0.98, 0.78, 0.5), 0.8), mat('wood_d', (0.45, 0.28, 0.15), 0.6), mat('artpaper', (0.98, 0.95, 0.86), 0.7),
            mat('art1', (0.95, 0.6, 0.35), 0.7), mat('art2', (0.42, 0.66, 0.85), 0.7), mat('art3', (0.45, 0.7, 0.42), 0.7),
            mat('grout', (0.80, 0.78, 0.72), 0.8)]
    P = []
    # wainscot: boards and a cap on the back and left walls, a cornice under the ceiling
    y, x = 5.97, -7.97
    P += [((16.4, 0.12, 0.16), (0, y - 0.02, 2.95), 0), ((0.12, 12.4, 0.16), (x + 0.02, 0, 2.95), 0),
          ((16.4, 0.3, 0.3), (0, y, 8.85), 0), ((0.3, 12.6, 0.3), (x, 0, 8.85), 0), ((0.3, 12.6, 0.5), (x, 0, 0.25), 0)]
    P += [((0.62, 0.07, 2.4), (-7.9 + 0.68 * k, y, 1.72), 1) for k in range(24)]
    P += [((0.07, 0.62, 2.4), (x, -5.9 + 0.68 * k, 1.72), 1) for k in range(18)]
    # counter front: doors, drawers, handles
    cy = sy + 0.05
    for k in range(4):
        cx = sx - 0.4 - 2.2 + k * 1.47
        P += [((1.32, 0.08, 1.75), (cx, cy - 0.02, 1.15), 2), ((1.0, 0.05, 1.4), (cx, cy - 0.06, 1.15), 0),
              ((1.32, 0.08, 0.55), (cx, cy - 0.02, 2.42), 2), ((0.5, 0.1, 0.07), (cx, cy - 0.12, 2.42), 3),
              ((0.07, 0.1, 0.45), (cx + (0.42 if k % 2 == 0 else -0.42), cy - 0.12, 1.6), 3)]
    # glazed tiles between the counter and the shelf
    x0, x1 = sx - 3.4, min(sx + 2.5, wx - 2.35)
    P.append(((x1 - x0, 0.05, 2.9), ((x0 + x1) / 2, y - 0.04, 4.55), 12))
    n = int((x1 - x0) / 0.5)
    for i in range(n):
        for j in range(5):
            P.append(((0.46, 0.06, 0.52), (x0 + 0.25 + i * 0.5, y - 0.06, 3.38 + j * 0.57), 5 if (i + 2 * j) % 5 == 0 else 4))
    # rail with a ladle, a spatula and a sieve
    P.append(((2.6, 0.06, 0.06), (sx + 0.9, y - 0.2, 5.6), 3))
    for k, (hw, hh) in enumerate(((0.34, 0.3), (0.3, 0.45), (0.44, 0.4))):
        hx = sx + 0.1 + k * 0.8
        P += [((0.06, 0.06, 0.95), (hx, y - 0.22, 5.1), 3), ((hw, 0.14, hh), (hx, y - 0.22, 4.52), 3)]
    # fridge: door seams, feet, a vent
    P += [((2.1, 0.05, 0.05), (fx, fy - 0.02, 0.62), 3)] + [((1.7, 0.05, 0.05), (fx, fy - 0.02, 0.2 + 0.1 * q), 3) for q in range(4)]
    # curtains gathered at the sides of the window
    P += [((4.9, 0.12, 0.12), (wx, 5.62, 6.5), 7)]
    for s in (-1, 1):
        P += [((0.2, 0.2 + 0.08 * (q % 2), 3.3), (wx + s * (1.72 + q * 0.17), 5.62, 4.85), 6) for q in range(4)]
    # pictures on the left wall: a child's drawings (shapes only, no words)
    for k, (py, pz) in enumerate(((-2.4, 5.2), (0.2, 5.5), (2.6, 5.1))):
        P += [((0.12, 1.7, 1.35), (x + 0.02, py, pz), 7), ((0.06, 1.45, 1.1), (x + 0.08, py, pz), 8),
              ((0.05, 1.45, 0.35), (x + 0.10, py, pz - 0.37), 11), ((0.05, 0.4, 0.4), (x + 0.10, py + 0.35, pz + 0.2), 9),
              ((0.05, 0.5, 0.45), (x + 0.11, py - 0.3, pz - 0.08), 10)]
    DT.multibox('kitchen_detail', P, mats, bevel=0.02)


# ---------------------------------------------------------------- the house
def build_house():
    W = {}
    cream = mat('wall', (0.97, 0.9, 0.76), 0.85)
    trim = mat('trim', (0.42, 0.74, 0.7), 0.6)
    wood = mat('wood', (0.62, 0.4, 0.22), 0.6)
    wood_d = mat('wood_d', (0.45, 0.28, 0.15), 0.6)
    white = mat('white', (0.97, 0.97, 0.95), 0.4)
    floor = box('floor', (40, 30, 0.2), (0, 0, -0.1), tile_mat(), bevel=0)
    floor.data.polygons.foreach_set('use_smooth', [False] * len(floor.data.polygons))
    box('ceiling', (16.8, 13, 0.3), (0, 0, 9.1), mat('ceil', (0.98, 0.95, 0.88), 0.9), bevel=0)
    box('backwall', (16.8, 0.4, 9), (0, 6.2, 4.5), cream, bevel=0)
    box('leftwall', (0.4, 13, 9), (-8.2, 0, 4.5), cream, bevel=0)
    # right wall with a door gap at y = -1.2
    box('rightwall_b', (0.4, 5.8, 9), (8.2, 3.5, 4.5), cream, bevel=0)
    box('rightwall_f', (0.4, 3.2, 9), (8.2, -4.9, 4.5), cream, bevel=0)
    box('lintel', (0.4, 3.6, 2.6), (8.2, -1.2, 7.7), cream, bevel=0)
    box('skirting', (16.8, 0.5, 0.5), (0, 5.95, 0.25), trim, bevel=0)
    # beyond the walls, so wide shots never see the void
    box('outside', (90, 0.2, 40), (0, 26, 10), mat('yard', (0.62, 0.85, 0.95), 0.9, emit=0.3), bevel=0)
    # window onto the yard with a banana tree
    wx = PLACES['window']['at'][0]
    box('win_hole', (4.2, 0.5, 3.0), (wx, 6.2, 4.6), mat('glass', (0.7, 0.92, 1.0), 0.1, emit=0.5), bevel=0)
    for dz in (-1.55, 1.55):
        box(f'win_h{dz}', (4.5, 0.6, 0.22), (wx, 6.0, 4.6 + dz), trim, bevel=0.04)
    for dx in (-2.15, 0, 2.15):
        box(f'win_v{dx}', (0.22, 0.6, 3.2), (wx + dx, 6.0, 4.6), trim, bevel=0.04)
    leaf = mat('banana', (0.3, 0.68, 0.25), 0.7)
    for k, (dx, dz, r) in enumerate([(-1.0, 4.9, 30), (0.6, 5.4, -25), (1.5, 4.4, -60), (-1.7, 4.2, 60)]):
        box(f'leaf{k}', (2.6, 0.1, 0.9), (wx + dx, 7.0, dz), leaf, bevel=0.05, rot=(0, math.radians(r), 0))
    # back counter, stove, rice cooker
    sx, sy = PLACES['stove']['at'][:2]
    box('counter', (6.0, 1.9, 2.9), (sx - 0.4, sy + 1.0, 1.45), mat('cabinet', (0.55, 0.78, 0.74), 0.6), bevel=0.06)
    box('countertop', (6.2, 2.0, 0.18), (sx - 0.4, sy + 1.0, 2.95), mat('stone', (0.9, 0.9, 0.88), 0.3), bevel=0.04)
    cyl('stove_ring', 0.5, 0.08, (sx + 0.9, sy + 1.0, 3.08), mat('iron', (0.15, 0.15, 0.17), 0.4))
    cyl('pot', 0.55, 0.7, (sx + 0.9, sy + 1.0, 3.45), mat('pot', (0.8, 0.82, 0.85), 0.25))
    cyl('cooker', 0.6, 0.9, (sx - 1.8, sy + 1.0, 3.5), white)
    cyl('cooker_lid', 0.62, 0.18, (sx - 1.8, sy + 1.0, 4.0), mat('cookerlid', (0.95, 0.55, 0.6), 0.4))
    box('shelf', (5.0, 1.0, 0.18), (sx - 0.4, 5.7, 6.2), wood, bevel=0.03)
    for k, c in enumerate([(0.95, 0.75, 0.3), (0.4, 0.7, 0.9), (0.95, 0.5, 0.4), (0.97, 0.97, 0.95)]):
        cyl(f'jar{k}', 0.35, 0.8, (sx - 2.2 + k * 1.2, 5.7, 6.7), mat(f'jar{k}', c, 0.4))
    # fridge with whiteboard, magnets, the hidden letter
    fx, fy = PLACES['fridge']['at'][:2]
    box('fridge', (2.5, 2.0, 6.0), (fx, fy + 1.0, 3.0), white, bevel=0.2)
    box('fridge_line', (2.52, 2.02, 0.06), (fx, fy + 1.0, 4.3), mat('gray', (0.7, 0.72, 0.75), 0.4), bevel=0)
    box('fridge_handle', (0.12, 0.15, 1.4), (fx - 0.95, fy - 0.05, 3.4), mat('gray', (0.7, 0.72, 0.75), 0.4), bevel=0.04)
    box('board', (2.3, 0.05, 1.5), (fx + 0.2, fy - 0.02, 3.2), mat('boardw', (1, 1, 1), 0.2), bevel=0.02)
    word = BIBLE['series'].get('trigger', '').upper() + '!'
    W['board_text'] = text('board_text', word, (fx + 0.2, fy - 0.07, 3.25), 0.3, (0.12, 0.25, 0.75), extrude=0.005)
    W['board_text'].data.size = min(0.42, 2.0 / max(1, len(word)) * 1.6)
    W['board_cross'] = []
    for k, r in enumerate((24, -24)):
        o = box(f'cross{k}', (2.2, 0.03, 0.16), (fx + 0.2, fy - 0.09, 3.25), mat('crossred', (0.9, 0.1, 0.1), 0.4), bevel=0.01,
                rot=(0, math.radians(r), 0))
        W['board_cross'].append(o)
    for k, (dx, dz, c) in enumerate([(-0.6, 4.9, (0.3, 0.7, 1.0)), (0.6, 5.2, (0.4, 0.85, 0.4)), (0.0, 1.7, (1.0, 0.5, 0.6))]):
        box(f'magnet{k}', (0.3, 0.1, 0.3), (fx + dx, fy - 0.03, dz), mat(f'mag{k}', c, 0.4), bevel=0.05)
    lc = tuple(BIBLE['series']['letterColor'])
    W['letter'] = text('letter', LETTER, (fx + 0.75, fy - 0.12, 2.15), 0.62, lc, extrude=0.08, emit=0.6)
    if DT.on():
        kitchen_detail(sx, sy, fx, fy, wx)
    # table, chairs
    if DT.on():
        for dx, dy, sz in ((0, 1.2, (3.6, 0.1, 0.32)), (0, -1.2, (3.6, 0.1, 0.32)), (1.9, 0, (0.1, 2.2, 0.32)), (-1.9, 0, (0.1, 2.2, 0.32))):
            box(f'apron{dx}{dy}', sz, (dx, dy, TABLE_Z - 0.36), wood_d, bevel=0.02)
    box('table_top', (4.2, 2.8, 0.2), (0, 0, TABLE_Z - 0.1), wood, bevel=0.05)
    for dx in (-1.85, 1.85):
        for dy in (-1.15, 1.15):
            box(f'tleg{dx}{dy}', (0.25, 0.25, TABLE_Z - 0.2), (dx, dy, (TABLE_Z - 0.2) / 2), wood_d, bevel=0.03)

    def chair(name, x, y, back_dx, back_dy):
        box(f'{name}_seat', (1.5, 1.5, 0.15), (x, y, SEAT_Z - 0.07), wood, bevel=0.04)
        for dx in (-0.6, 0.6):
            for dy in (-0.6, 0.6):
                box(f'{name}_l{dx}{dy}', (0.18, 0.18, SEAT_Z - 0.15), (x + dx, y + dy, (SEAT_Z - 0.15) / 2), wood_d, bevel=0.02)
        box(f'{name}_back', (1.5 if back_dy else 0.15, 0.15 if back_dy else 1.5, 1.7),
            (x + back_dx * 0.68, y + back_dy * 0.68, SEAT_Z + 0.85), wood, bevel=0.04)
    cx, cy = PLACES['chair']['at'][:2]
    chair('chair_bin', cx, cy, 0, 1)
    mx, my = PLACES['chair-mit']['at'][:2]
    chair('chair_mit', mx, my, -1, 0)
    # breakfast on the table: the props that tower over a small Bin
    tz = TABLE_Z
    cyl('plate', 0.62, 0.05, (-0.6, 0.0, tz + 0.03), white, 24)
    cone('baobun', 0.46, 0.3, 0.4, (-0.6, 0.0, tz + 0.25), mat('bao', (0.98, 0.95, 0.88), 0.7), 16)
    cone('baotop', 0.3, 0.06, 0.16, (-0.6, 0.0, tz + 0.53), mat('bao', (0.98, 0.95, 0.88), 0.7), 8)
    cyl('cup', 0.22, 0.58, (1.35, 0.55, tz + 0.29), mat('cupglass', (0.85, 0.95, 1.0), 0.1), 16)
    cyl('milk', 0.2, 0.46, (1.35, 0.55, tz + 0.24), white, 16)
    for k, dy in enumerate((-0.62, -0.52)):
        box(f'chop{k}', (0.9, 0.05, 0.05), (0.15, dy, tz + 0.03), mat('chop', (0.8, 0.55, 0.25), 0.5), bevel=0.01, rot=(0, 0, math.radians(8)))
    cyl('bowl', 0.42, 0.3, (-1.3, 0.55, tz + 0.15), mat('bowl', (0.95, 0.95, 0.98), 0.3), 18)
    cyl('rice', 0.38, 0.1, (-1.3, 0.55, tz + 0.3), white, 18)
    # Bin's red school bag on the table: the size ruler of every tiny-Bin shot (not food)
    bx, by, k = 1.15, -0.15, 1.8   # a real bag is ~40 cm: about a third of Bin at full height
    bag = mat('bag', (0.88, 0.16, 0.14), 0.55)
    flap = mat('bagflap', (0.95, 0.42, 0.18), 0.55)
    box('bag', (0.62 * k, 0.95 * k, 0.85 * k), (bx, by, tz + 0.43 * k), bag, bevel=0.12 * k)
    box('bag_flap', (0.66 * k, 0.99 * k, 0.42 * k), (bx - 0.03 * k, by, tz + 0.72 * k), flap, bevel=0.1 * k)
    box('bag_pocket', (0.12 * k, 0.6 * k, 0.32 * k), (bx - 0.35 * k, by, tz + 0.3 * k), flap, bevel=0.05 * k)
    box('bag_clip', (0.05 * k, 0.18 * k, 0.12 * k), (bx - 0.36 * k, by, tz + 0.55 * k), mat('bagclip', (0.98, 0.85, 0.2), 0.3), bevel=0.02)
    for j, dy in enumerate((-0.25, 0.25)):
        box(f'bag_strap{j}', (0.1 * k, 0.12 * k, 0.9 * k), (bx + 0.33 * k, by + dy * k, tz + 0.5 * k), mat('bagstrap', (0.2, 0.2, 0.25), 0.6), bevel=0.03)
    # poof: blocky white puffs around the hero at each shrink
    puffm = mat('puff', (1, 1, 1), 0.9, emit=1.5)
    W['puffs'] = [box(f'puff{k}', (1, 1, 1), (0, 0, -50), puffm, bevel=0.3) for k in range(9)]
    # phone (Mẹ holds it in the last beat), glowing screen
    W['phone'] = box('phone', (0.12, 0.7, 1.2), (0, 0, -50), mat('phone', (0.1, 0.1, 0.12), 0.3), bevel=0.06)
    box('phone_screen', (0.03, 0.6, 1.05), (0.07, 0, 0), mat('phonescr', (0.5, 0.9, 1.0), 0.2, emit=3.0), W['phone'], 0.02)
    return W


def build_insert():
    """The wrist meter in close-up: forearm, green sleeve, black band, screen with the number."""
    I = {}
    o = INSERT
    look = BIBLE['cast'][HERO]['colors']
    box('ins_bg', (40, 0.3, 30), o + Vector((0, 8, 0)), mat('ins_bg', (0.98, 0.86, 0.62), 0.9, emit=0.25), bevel=0)
    box('ins_floor', (40, 30, 0.3), o + Vector((0, 0, -1.6)), mat('ins_floor', (0.95, 0.82, 0.6), 0.9), bevel=0)
    box('ins_arm', (7.0, 1.5, 1.5), o + Vector((0.5, 0, 0)), mat('skin', tuple(look['skin']), 0.6), bevel=0.2)
    box('ins_sleeve', (3.0, 1.9, 1.9), o + Vector((-3.6, 0, 0)), mat('shirt', tuple(look['shirt']), 0.7), bevel=0.25)
    box('ins_band', (1.0, 1.68, 1.68), o + Vector((0.6, 0, 0)), mat('band', (0.12, 0.12, 0.14), 0.4), bevel=0.12)
    I['screen'] = mat('ins_screen', (0.05, 0.25, 0.1), 0.3, emit=0.8, emit_color=(0.1, 0.9, 0.35))
    box('ins_face', (1.6, 1.4, 0.3), o + Vector((0.6, 0, 0.9)), mat('band', (0.12, 0.12, 0.14), 0.4), bevel=0.12)
    box('ins_screen', (1.35, 1.15, 0.06), o + Vector((0.6, 0, 1.07)), I['screen'], bevel=0.04)
    I['num'] = text('ins_num', str(COUNTER['start']), o + Vector((0.6, 0.05, 1.12)), 0.6, (0.6, 1.0, 0.7), rot=(0, 0, 0), extrude=0.01, emit=4.0)
    I['unit'] = text('ins_unit', 'CM', o + Vector((0.6, -0.4, 1.12)), 0.26, (0.6, 1.0, 0.7), rot=(0, 0, 0), extrude=0.01, emit=3.0)
    return I


def build_world(sc):
    world = bpy.data.worlds.new('room')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (1.0, 0.95, 0.88, 1)
    bg.inputs['Strength'].default_value = 0.55
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.active_object
    sun.rotation_euler = Euler((math.radians(50), math.radians(10), math.radians(200)))
    sun.data.energy, sun.data.color = 2.6, (1.0, 0.93, 0.8)
    sun.data.angle = math.radians(8)
    bpy.ops.object.light_add(type='AREA', location=(0, -12, 10))
    fill = bpy.context.active_object
    fill.data.size = 14
    fill.data.energy = 2600
    fill.data.color = (1.0, 0.97, 0.92)
    fill.rotation_euler = Euler((math.radians(55), 0, 0))
    bpy.ops.object.light_add(type='AREA', location=(INSERT.x, -4, 8))
    ins = bpy.context.active_object
    ins.data.size = 6
    ins.data.energy = 900
    ins.rotation_euler = Euler((math.radians(30), 0, 0))
    return dict(sun=sun, fill=fill)


# ---------------------------------------------------------------- counter
def height_at(H, t):
    h = H['open']
    for e in H['events']:
        if t < e['t']:
            break
        if e.get('instant') or t >= e['t'] + e['dur']:
            h = e['to']
        else:
            k = (t - e['t']) / e['dur']
            h = e['from'] * (e['to'] / e['from']) ** k
    return h


def last_event(H, t):
    ev = [e for e in H['events'] if e['t'] <= t and not e.get('instant')]
    return ev[-1] if ev else None


# ---------------------------------------------------------------- staging
class Stage:
    def __init__(self, faces_dir):
        self.people = {}
        for cid, look in BIBLE['cast'].items():
            self.people[cid] = Person(cid, look, faces_dir)
            self.people[cid].show(False)


def actor_pos(a, u):
    at = place(a.get('at', 'floor'))
    off = a.get('off', [0, 0])
    p = at + Vector((off[0], off[1], 0))
    if a.get('from'):
        f = place(a['from'])
        k = smooth(min(1.0, u / 0.7))
        p = f.lerp(p, k)
    yaw = a.get('yaw', PLACES.get(a.get('at'), {}).get('yaw', -90) if isinstance(a.get('at'), str) else -90)
    return p, yaw


def stage_person(P, a, t, u, phase, clock=None):
    do = a.get('do', 'stand')
    pos, yaw = actor_pos(a, u)
    moving = a.get('from') and u < 0.7
    if moving:
        do = 'run' if do == 'run' else 'walk'
    elif do == 'run':
        do = 'stand'
    s = P.scale
    seat = (SEAT_Z / s) if do.startswith('sit') else SEAT
    kw = {}
    if moving:
        # stride follows the ground travelled (smoothstep over u/0.7) and eases to rest at the end,
        # so the feet do not slide and the legs settle into the standing pose without a snap
        f = place(a['from'])
        x = min(1.0, u / 0.7)
        kw['amp'] = max(0.0, 6.0 * x * (1.0 - x) / 1.5)
        dist = math.hypot(pos.x - f.x, pos.y - f.y)
        kw['walk_phase'] = smooth(x) * dist / ((6.5 if do == 'run' else 4.2) * s)
        if 'yaw' not in a and dist > 1e-3:
            yaw = math.degrees(math.atan2(pos.y - f.y, pos.x - f.x))
    p = act(do, t, phase, seat, clock=clock, **kw)
    bob = p.pop('bob', 0.0) * s
    P.pose((pos.x, pos.y, pos.z + bob), yaw=yaw, **p)
    P.face(a.get('face', 'calm'))
    P.show(True)
    return pos, (SEAT_Z if do.startswith('sit') else pos.z)


SIZES = {  # distance, camera height above the target base, aim height, lens (all x actor scale)
    'close': (6.5, 0, 0, 45),
    'xclose': (4.0, 0, 0, 50),
    'mid': (10.5, 0, 0, 35),
    'low': (9.0, 0, 0, 18),
    'wide': (15.5, 7.5, 2.6, 28),
}


def camera_for(cam_spec, u, t, actors, H, carry=None):
    """Camera position for a shot. carry: the end state of the previous shot (az offset, distance
    factor) so a cut does not snap the camera back to a neutral pose."""
    on = cam_spec.get('on', 'table')
    size = cam_spec.get('size', 'mid')
    move = cam_spec.get('move', 'still')
    if size == 'prop' and on == 'meter':
        # each insert in an episode gets its own angle, so four beeps never look like one shot reused
        k = smooth(u)
        n = cam_spec.get('_n', 0) % 4
        aim = INSERT + Vector((0.6, 0, 1.05))
        if n == 0:    # front, high, gentle push
            pos = INSERT + Vector((0.6 + lerp(-0.25, 0.25, k), -3.2 * lerp(1.1, 0.92, k), 3.4 * lerp(1.1, 0.92, k)))
            return pos, aim, 40, (0.0, 0.92)
        if n == 1:    # low from the left, sliding right
            pos = INSERT + Vector((lerp(-2.2, -1.5, k), -2.2, 3.2))
            return pos, aim, 45, (0.0, 1.0)
        if n == 2:    # straight down, slow turn: the screen fills the frame
            a = math.radians(lerp(-12, 12, k))
            pos = aim + Vector((0.4 * math.sin(a), -0.4 * math.cos(a), lerp(3.6, 3.0, k)))
            return pos, aim, 38, (0.0, 1.0)
        pos = INSERT + Vector((lerp(2.4, 1.7, k), -2.4, 3.2))   # from the right, closer, a slight tilt
        return pos, aim, 50, (0.0, 1.0)
    dist, h, aimz, lens = SIZES.get(size, SIZES['mid'])
    az = cam_spec.get('az', -90)
    if on in actors:
        base, s, head, surface = actors[on]
        s0 = cam_spec.get('_s0', s)   # frame on the size at the start of the shot, so a shrink reads
        if s0 != s:
            head = Vector((head.x, head.y, surface + (head.z - surface) * s0 / s))
            s = s0
        tx, ty = base.x, base.y
        if size == 'wide':
            bz = 0.0
        else:
            dist *= s
            bz = 0.0
            if size in ('close', 'xclose'):
                h, aimz = head.z + 0.1 * s, head.z - 0.45 * s
            elif size == 'mid':
                h, aimz = head.z + 0.4 * s, head.z - 1.2 * s
            else:  # low: the lens sits on the surface the hero is on, props tower over him
                h, aimz = surface + 0.5 * s, head.z - 0.5 * s
    else:
        p = place(on)
        tx, ty, bz = p.x, p.y, 0.0
        if size != 'wide':
            aimz = PLACE_Z.get(on, aimz)
            h = aimz + 0.6
            dist *= 0.6
    k = smooth(u)
    # the state the previous shot ended in: the new shot starts there and eases back to its own
    # move, so the camera glides across the cut instead of snapping to a new pose
    c_az, c_dist = (carry or (0.0, 1.0))
    w = smooth(min(1.0, u / 0.34))
    if move == 'push':
        dist *= lerp(1.12, 0.9, k)
    elif move == 'pull':
        dist *= lerp(0.9, 1.15, k)
    elif move == 'drift':
        az += lerp(-5, 5, k)
    elif move == 'crane-up':
        h += lerp(-0.3, 0.4, k) * max(0.4, dist * 0.3)
    elif move == 'crane-down':
        h += lerp(0.4, -0.25, k) * max(0.4, dist * 0.3)
    else:
        az += lerp(-1.2, 1.2, k)
    if abs(c_az) > 1e-6:
        az += c_az * (1.0 - w)
    if abs(c_dist - 1.0) > 1e-6:
        dist *= lerp(c_dist, 1.0, w)
    a = math.radians(az)
    pos = Vector((tx + dist * math.cos(a), ty + dist * math.sin(a), bz + h))
    aim = Vector((tx, ty, bz + aimz))
    if 'aimz' in cam_spec:
        aim.z = cam_spec['aimz']
    if 'lift' in cam_spec:
        pos.z += cam_spec['lift']
    if move == 'shake':
        amp = (0.12 * math.exp(-u * 2.5) + 0.03) * max(0.15, dist / 8)
        pos += Vector((amp * math.sin(t * 61), amp * math.sin(t * 47 + 1), amp * math.sin(t * 53 + 2)))
    return pos, aim, lens, end_state(cam_spec, carry)


def end_state(cam_spec, carry=None):
    """Az offset and distance factor at the end of this shot's move, so the next shot can continue from here."""
    move = cam_spec.get('move', 'still')
    if cam_spec.get('size') == 'prop' and cam_spec.get('on') == 'meter':
        return (0.0, 0.92 if cam_spec.get('_n', 0) % 4 == 0 else 1.0)
    c_az, c_dist = (carry or (0.0, 1.0))
    if move == 'push':
        return (c_az, 0.9)
    if move == 'pull':
        return (c_az, 1.15)
    return (c_az + {'drift': 5.0, 'still': 1.2}.get(move, 0.0), c_dist)


def link_shots(shots):
    """Each shot's camera starts where the previous shot's move ended. Set once, from the timeline alone, so
    every process (and a resumed render) draws the same picture for the same frame number."""
    for prev, shot in zip(shots, shots[1:]):
        shot['_carry'] = end_state(prev['cam'])


def apply(S, W, I, G, cam, shot, t_abs, H):
    u = (t_abs - shot['start']) / max(1e-6, shot['end'] - shot['start'])
    t = t_abs - shot['start']
    props = shot.get('props', {})
    mood = 'flash' if props.get('rewind') and u < 0.3 else 'day'
    set_grade(G, mood, 'warm')
    for P in S.people.values():
        P.show(False)
    hero = S.people[HERO]
    hero.scale = hero.base * height_at(H, t_abs) / COUNTER['start']
    actors = {}
    for i, a in enumerate(shot.get('actors', [])):
        P = S.people[a['id']]
        if a['id'] != HERO:
            P.scale = P.base
        pos, surface = stage_person(P, a, t, u, actor_phase(a['id']), clock=t_abs)
        actors[a['id']] = [pos, P.scale, None, surface]
    # contact shadows under every person standing on the floor (kit.contact_shadow)
    blobs, nb = W.get('blobs', []), 0
    for b in blobs:
        b.hide_render = True
    for cid, v in actors.items():
        P = S.people[cid]
        if nb >= len(blobs):
            break
        if abs(v[3]) > 0.2 or abs(P.root.location.z) > 0.12:   # on a chair/counter or in the air
            continue
        b = blobs[nb]; nb += 1
        b.hide_render = False
        r = 0.82 * P.scale
        b.location = (P.root.location.x, P.root.location.y, 0.03)
        b.scale = (r, r, 1.0)
    bpy.context.view_layer.update()
    for cid, v in actors.items():
        n = S.people[cid].neck.matrix_world.translation
        v[2] = Vector((n.x, n.y, n.z + 0.6 * S.people[cid].scale))
    # puffs at the shrink moment, around the hero's body
    e = last_event(H, t_abs)
    show_puff = e is not None and 0 <= t_abs - e['t'] < 0.6 and HERO in actors
    for k, pf in enumerate(W['puffs']):
        if show_puff:
            f = (t_abs - e['t']) / 0.6
            s0 = hero.base * e['from'] / COUNTER['start']
            ang = k / len(W['puffs']) * 2 * math.pi
            r = s0 * (1.0 + 1.6 * f)
            c = actors[HERO][0]
            pf.location = (c.x + r * math.cos(ang), c.y + r * math.sin(ang), c.z + s0 * (1.6 + 2.2 * (k % 3) / 2) + f * s0)
            sz = s0 * 0.75 * math.sin(min(1.0, f) * math.pi) + 1e-4
            pf.scale = (sz, sz, sz)
            pf.rotation_euler = (f * 2 + k, f * 3, k)
        else:
            pf.location = (0, 0, -50)
    # whiteboard: write then cross out
    board = props.get('board', 'blank')
    W['board_text'].scale = (1, 1, 1)
    if board == 'blank':
        W['board_text'].hide_render = True
        for c in W['board_cross']:
            c.hide_render = True
    else:
        W['board_text'].hide_render = False
        body = props.get('boardText') or BIBLE['series'].get('trigger', '').upper() + '!'
        if W['board_text'].data.body != body:
            W['board_text'].data.body = body
            W['board_text'].data.size = min(0.42, 2.0 / max(1, len(body)) * 1.6)
        bc = lin(tuple(props.get('boardColor', (0.12, 0.25, 0.75))))
        tb = W['board_text'].data.materials[0].node_tree.nodes['Principled BSDF']
        tb.inputs['Base Color'].default_value = (*bc, 1)
        w = 1.0 if board == 'done' else smooth(min(1.0, u / 0.45))
        W['board_text'].scale = (max(1e-3, w), 1, 1)
        cross = board in ('cross', 'done')
        f = 1.0 if board == 'done' else smooth((u - 0.55) / 0.2) if u > 0.55 else 0.0
        for c in W['board_cross']:
            c.hide_render = not (cross and f > 0)
            c.scale = (max(1e-3, f), 1, 1)
    W['letter'].hide_render = not shot.get('letter')
    # phone in a hand
    holder = props.get('phone')
    if holder and holder in actors:
        hand = S.people[holder].arm['r'].matrix_world @ Vector((0.55, 0, -2.15))
        W['phone'].location = hand
        W['phone'].rotation_euler = (0, 0, S.people[holder].root.rotation_euler.z)
        W['phone'].scale = (1.4 * S.people[holder].scale,) * 3
    else:
        W['phone'].location = (0, 0, -50)
    # the insert set sits far away but can show through a doorway: only render it in meter shots
    on_meter = shot['cam'].get('on') == 'meter'
    for o in bpy.data.objects:
        if o.name.startswith('ins_'):
            o.hide_render = not on_meter
    # meter insert: count down from the last value to the new one
    if on_meter:
        h_now = height_at(H, t_abs)
        if e and shot['start'] - e['t'] < 3.0:
            k = smooth(min(1.0, t / 0.55))
            h_now = e['from'] * (e['to'] / e['from']) ** k
        I['num'].data.body = str(int(round(h_now)))
        low = h_now <= COUNTER.get('danger', 16) + 0.5
        flash = 0.5 + 0.5 * math.sin(t * 14) if (low and t > 0.55) else 1.0
        red = low and (t > 0.55 or not (e and shot['start'] - e['t'] < 3.0))
        col = (1.0, 0.97, 0.9) if red else (0.6, 1.0, 0.7)  # white digits on a red screen when low
        bsdf = I['num'].data.materials[0].node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*col, 1)
        bsdf.inputs['Emission Color'].default_value = (*col, 1)
        bsdf.inputs['Emission Strength'].default_value = (2.0 if red else 4.0) * flash  # strong emission washes red to white
        sc_bsdf = I['screen'].node_tree.nodes['Principled BSDF']
        sc_bsdf.inputs['Emission Color'].default_value = (*((0.9, 0.08, 0.05) if red else (0.1, 0.9, 0.35)), 1)
        sc_bsdf.inputs['Base Color'].default_value = (*((0.25, 0.02, 0.02) if red else (0.05, 0.25, 0.1)), 1)
    spec = dict(shot['cam'])
    if spec.get('on') == HERO:
        spec['_s0'] = hero.base * height_at(H, shot['start'] + 1e-3) / COUNTER['start']
    # _carry comes from link_shots: a frame must not depend on which frames this process drew before it
    pos, aim, lens, _ = camera_for(spec, u, t, actors, H, carry=shot.get('_carry'))
    look_at(cam, pos, aim, lens)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--timeline', required=True)
    ap.add_argument('--faces', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--res', nargs=2, type=int, default=[960, 540])
    ap.add_argument('--samples', type=int, default=8)
    ap.add_argument('--frames', default='')
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--shots', default='')
    args = ap.parse_args(argv)
    tl = json.load(open(args.timeline))
    global LETTER
    LETTER = ((tl.get('brief') or {}).get('counter') or {}).get('letter', {}).get('char') or LETTER
    n_meter = 0
    for s in tl['shots']:
        if s['cam'].get('on') == 'meter':
            s['cam']['_n'] = n_meter
            n_meter += 1
    link_shots(tl['shots'])
    H = tl['heights']
    fps = tl.get('fps', 30)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = args.res
    sc.render.fps = fps
    configure_render(sc, args.samples)   # the shared look: AgX, exposure, shadow rays, fast GI (kit.py)
    W = build_house()
    W['blobs'] = [contact_shadow(f'contact{k}') for k in range(24)]
    I = build_insert()
    build_world(sc)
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
    shots = tl['shots']
    if args.preview:
        pick = [int(x) for x in args.shots.split(',')] if args.shots else range(1, len(shots) + 1)
        for i in pick:
            s = shots[i - 1]
            frac = 0.8 if s.get('shrink') else (0.1 if s.get('id') == 'hook' else 0.6)
            apply(S, W, I, G, cam, s, s['start'] + (s['end'] - s['start']) * frac, H)
            sc.render.filepath = os.path.join(os.path.abspath(args.out), f'shot-{i:02d}.png')
            bpy.ops.render.render(write_still=True)
            print(f'[counter] preview shot {i} {s["id"]}', flush=True)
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
        apply(S, W, I, G, cam, s, t, H)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'[counter] frame {f} shot {s["id"]}', flush=True)


if __name__ == '__main__':
    main()
