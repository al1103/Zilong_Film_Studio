"""living.py: the Blink family's living room (season chapters 6, 7, 11, 16, 19, 27) and Grandma June's call room.

Built by tools/blink/kitchen.py when a chapter has "set": "living" (data: shotcraft/blink-sets/living.json).
Floor z=0, back wall y=6.4, side walls x=+-8.6, ceiling 9.1, open toward -y (the cameras).
The sofa seat tops sit at 1.55 (kitchen SEAT_Z). The gold letter is the face of the big wall clock over the sofa.
Grandma's call stage lives far away at x=-300; when a shot's camera is on it, a dark screen border is parented
to the render camera so the view reads as a video call. For setfx tv-call, prepare() renders Grandma there once
per chapter (<work>/tv-call.png) and the TV shows that picture; call-blur softens the TV picture and the
full-screen call view (depth of field focused on the screen border).
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

from kit import box, cone, cyl, lerp, mat, smooth, text  # noqa: F401  (sys.path set by kitchen.py)

SEAT_TOP = 1.55
CALL = Vector((-300.0, 0.0, 0.0))
OFF = (0, 0, -50)
TV_ON_LIGHT = 650    # setfx tv-on: the TV's area light (W) and the screen's emission, before the flicker
TV_ON_SCREEN = 3.0
LENS = {'close': 45, 'xclose': 50, 'mid': 35, 'low': 24, 'wide': 28, 'prop': 40}


def _light(name, kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    bpy.ops.object.light_add(type=kind, location=loc)
    li = bpy.context.active_object
    li.name = name
    li.data.energy = energy
    li.data.color = color
    if kind == 'AREA':
        li.data.size = size
    elif kind in ('POINT', 'SPOT'):
        li.data.shadow_soft_size = size
    li.rotation_euler = Euler(rot)
    return li


def _ball(name, r, loc, m, sz=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=12)
    o = bpy.context.active_object
    o.name = name
    o.scale = sz
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def _emit(m, strength, color=None):
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Strength'].default_value = strength
    if color is not None:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Base Color'].default_value = (*[c * 0.4 for c in color], 1)


def _plank_mat():
    m = bpy.data.materials.new('living_planks')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.5
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.6, 0.35, 1)
    ck = nt.nodes.new('ShaderNodeTexChecker')
    ck.inputs['Color1'].default_value = (0.72, 0.46, 0.26, 1)
    ck.inputs['Color2'].default_value = (0.64, 0.4, 0.22, 1)
    ck.inputs['Scale'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    return m


def _unique_mat(name, color, rough=0.4, emit=0.0, emit_color=None):
    """A material this set changes per frame (kit.mat caches by value, so make our own)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (*(emit_color or color), 1)
    b.inputs['Emission Strength'].default_value = emit
    return m


# ---------------------------------------------------------------- the room
def build(places, bible):
    W = {}
    P = {k: Vector(tuple(v['at']) + ((0.0,) if len(v['at']) == 2 else ())) for k, v in places.items()
         if k.startswith('living-') or k == 'call'}
    wall = mat('living_wall', (0.99, 0.86, 0.62), 0.85)          # warm butter yellow
    wall2 = mat('living_wall2', (0.62, 0.8, 0.74), 0.85)         # sage accent on the back wall
    trim = mat('living_trim', (0.98, 0.97, 0.94), 0.6)
    wood = mat('living_wood', (0.82, 0.56, 0.32), 0.55)
    wood_d = mat('living_wood_d', (0.5, 0.31, 0.17), 0.6)
    white = mat('living_white', (0.97, 0.97, 0.95), 0.4)
    dark = mat('living_dark', (0.1, 0.1, 0.12), 0.35)

    # shell: floor, ceiling, walls (left wall has the window and the hall door)
    fl = box('living_floor', (40, 30, 0.2), (0, 0, -0.1), _plank_mat(), bevel=0)
    fl.data.polygons.foreach_set('use_smooth', [False] * len(fl.data.polygons))
    box('living_ceiling', (17.6, 14, 0.3), (0, 0, 9.1), mat('living_ceil', (0.98, 0.97, 0.94), 0.9), bevel=0)
    box('living_backwall', (17.6, 0.4, 9), (0, 6.4, 4.5), wall, bevel=0)
    box('living_accent', (8.4, 0.08, 9), (-3.6, 6.17, 4.5), wall2, bevel=0)
    box('living_rightwall', (0.4, 14, 9), (8.6, 0, 4.5), wall, bevel=0)
    box('living_skirt_b', (17.6, 0.3, 0.45), (0, 6.12, 0.22), trim, bevel=0)
    box('living_skirt_r', (0.3, 14, 0.45), (8.32, 0, 0.22), trim, bevel=0)
    box('living_rail', (17.6, 0.16, 0.18), (0, 6.12, 3.4), trim, bevel=0)
    # left wall pieces around the window (y 0..2.6, z 3..6.4) and the door (y -5.3..-2.7, z 0..6.2)
    wy0, wy1, wz0, wz1 = -0.1, 2.5, 2.9, 6.5
    dy0, dy1, dz1 = -5.3, -2.7, 6.2
    lx = -8.6
    box('living_lw_back', (0.4, 7.0 - wy1, 9), (lx, (7.0 + wy1) / 2, 4.5), wall, bevel=0)
    box('living_lw_mid', (0.4, wy0 - dy1, 9), (lx, (wy0 + dy1) / 2, 4.5), wall, bevel=0)
    box('living_lw_front', (0.4, dy0 + 16.0, 9), (lx, (dy0 - 16.0) / 2, 4.5), wall, bevel=0)   # runs past the cameras: no garden beside the door
    box('living_lw_sill', (0.4, wy1 - wy0, wz0), (lx, (wy0 + wy1) / 2, wz0 / 2), wall, bevel=0)
    box('living_lw_head', (0.4, wy1 - wy0, 9 - wz1), (lx, (wy0 + wy1) / 2, (9 + wz1) / 2), wall, bevel=0)
    box('living_lw_lintel', (0.4, dy1 - dy0, 9 - dz1), (lx, (dy0 + dy1) / 2, (9 + dz1) / 2), wall, bevel=0)
    box('living_skirt_l', (0.3, wy0 - dy1, 0.45), (lx + 0.28, (wy0 + dy1) / 2, 0.22), trim, bevel=0)
    box('living_skirt_l2', (0.3, 7.0 - wy1, 0.45), (lx + 0.28, (7.0 + wy1) / 2, 0.22), trim, bevel=0)
    # window: frame, cross bars, sill, curtains; garden outside (sky, lawn, a round tree, a fence)
    wc = ((wy0 + wy1) / 2, (wz0 + wz1) / 2)
    for k, (dy, dz, sy, sz) in enumerate([(0, -1.85, 2.9, 0.24), (0, 1.85, 2.9, 0.24), (-1.35, 0, 0.24, 3.9), (1.35, 0, 0.24, 3.9),
                                          (0, 0, 2.6, 0.14), (0, 0, 0.14, 3.5)]):
        box(f'living_win{k}', (0.5, sy, sz), (lx + 0.15, wc[0] + dy, wc[1] + dz), trim, bevel=0.03)
    box('living_win_sill', (0.9, 3.3, 0.18), (lx + 0.45, wc[0], wz0 - 0.05), trim, bevel=0.04)
    cur = mat('living_curtain', (0.93, 0.45, 0.4), 0.85)
    for k, dy in enumerate((-2.0, 2.0)):
        box(f'living_curtain{k}', (0.3, 0.9, 4.6), (lx + 0.55, wc[0] + dy, wc[1] + 0.3), cur, bevel=0.12)
    box('living_curtain_rod', (0.12, 5.4, 0.12), (lx + 0.6, wc[0], wz1 + 0.55), wood_d, bevel=0.02)
    W['sky_mat'] = _unique_mat('living_sky', (0.62, 0.86, 0.98), 0.9, emit=0.7)
    box('living_sky', (0.2, 120, 50), (-45, 0, 10), W['sky_mat'], bevel=0)
    W['moon'] = _ball('living_moon', 1.2, OFF, mat('living_moon', (1.0, 0.97, 0.85), 0.5, emit=3.0))
    W['moon_at'] = Vector((-40, wc[0] + 2.5, 9.5))
    box('living_lawn', (36, 60, 0.2), (-27, 0, -0.16), mat('living_lawn', (0.45, 0.78, 0.36), 0.9), bevel=0)
    box('living_tree', (2.4, 3.0, 2.6), (-14.0, wc[0] + 0.8, 6.0), mat('living_leaves', (0.33, 0.68, 0.3), 0.8), bevel=0.5)
    box('living_trunk', (0.5, 0.5, 4.5), (-14.0, wc[0] + 0.8, 2.25), wood_d, bevel=0.05)
    for k in range(6):
        box(f'living_fence{k}', (0.1, 0.25, 1.4), (-11.0, wc[0] - 2.2 + k * 0.9, 1.6), white, bevel=0.03)
    # hall door: frame, an open door leaf, a short hall with its own light
    for k, (y, sy, sz, z) in enumerate([(dy0 - 0.12, 0.25, dz1, dz1 / 2), (dy1 + 0.12, 0.25, dz1, dz1 / 2),
                                        ((dy0 + dy1) / 2, dy1 - dy0 + 0.5, 0.25, dz1 + 0.1)]):
        box(f'living_doorframe{k}', (0.55, sy, sz), (lx + 0.1, y, z), trim, bevel=0.04)
    # the door leaf stands open into the hall, hinged at the front jamb
    sw = math.radians(75)
    hinge = Vector((lx - 0.2, dy0 + 0.1, 3.0))
    dirv = Vector((-math.sin(sw), math.cos(sw), 0))
    box('living_door_leaf', (0.18, 2.5, 6.0), hinge + dirv * 1.25, mat('living_doorleaf', (0.96, 0.92, 0.84), 0.5), bevel=0.05, rot=(0, 0, sw))
    cyl('living_door_knob', 0.13, 0.3, hinge + dirv * 2.15 + Vector((0.15, 0, 0)), mat('living_brass', (0.95, 0.75, 0.3), 0.3), 10,
        rot=(0, math.radians(90), sw))
    hall = mat('living_hall', (0.86, 0.8, 0.95), 0.85)
    box('living_hall_back', (0.3, 8, 9), (-13.5, -4.0, 4.5), hall, bevel=0)
    box('living_hall_side', (5, 0.3, 9), (-11.0, -0.4, 4.5), hall, bevel=0)
    box('living_hall_floor', (5, 8, 0.1), (-11, -4, 0.0), _plank_mat(), bevel=0)
    box('living_hall_runner', (3.6, 1.6, 0.04), (-11.4, -4.0, 0.06), mat('living_runner', (0.35, 0.55, 0.85), 0.9), bevel=0.02)
    box('living_hall_pic', (0.1, 1.4, 1.1), (-13.3, -3.5, 4.4), mat('living_hallpic', (0.98, 0.7, 0.35), 0.6), bevel=0.03)
    _light('living_hall_light', 'POINT', (-11.0, -4.0, 7.5), 220, (1.0, 0.9, 0.75), size=1.0)

    # rug (rounded block) under the coffee table
    rug = mat('living_rug', (0.36, 0.62, 0.9), 0.9)
    box('living_rug', (10.4, 6.6, 0.05), (-2.0, 0.9, 0.025), rug, bevel=0.6)
    box('living_rug_in', (8.6, 4.8, 0.05), (-2.0, 0.9, 0.04), mat('living_rug2', (0.98, 0.86, 0.45), 0.9), bevel=0.5)
    box('living_rug_core', (6.4, 2.8, 0.05), (-2.0, 0.9, 0.055), rug, bevel=0.4)

    # three-seat sofa, back on the back wall; seat tops at 1.55
    sofa = mat('living_sofa', (0.95, 0.52, 0.22), 0.8)
    sofa_d = mat('living_sofa_d', (0.82, 0.42, 0.16), 0.85)
    sx = [P['living-sofa-l'].x, P['living-sofa'].x, P['living-sofa-r'].x]
    sy = P['living-sofa'].y
    x0, x1 = sx[0] - 1.25, sx[2] + 1.25
    cx = (x0 + x1) / 2
    box('living_sofa_base', (x1 - x0, 2.5, 0.95), (cx, sy + 0.25, 0.65), sofa_d, bevel=0.15)
    for k, x in enumerate(sx):
        box(f'living_sofa_cush{k}', (2.25, 2.1, 0.45), (x, sy + 0.05, SEAT_TOP - 0.225), sofa, bevel=0.18)
        box(f'living_sofa_back{k}', (2.2, 0.75, 1.9), (x, sy + 1.25, SEAT_TOP + 0.85), sofa, bevel=0.3, rot=(math.radians(-8), 0, 0))
    box('living_sofa_backbase', (x1 - x0, 0.6, 2.6), (cx, sy + 1.55, 1.6), sofa_d, bevel=0.15)
    for k, x in enumerate((x0 - 0.35, x1 + 0.35)):
        box(f'living_sofa_arm{k}', (0.75, 2.6, 2.3), (x, sy + 0.25, 1.15), sofa_d, bevel=0.3)
    for k, x in enumerate((x0 - 0.3, x1 + 0.3)):
        for dy in (-0.9, 1.3):
            box(f'living_sofa_foot{k}{dy}', (0.3, 0.3, 0.2), (x, sy + dy, 0.1), wood_d, bevel=0.04)
    for k, (x, c) in enumerate([(x0 + 0.5, (0.35, 0.7, 0.95)), (x1 - 0.5, (0.98, 0.82, 0.25))]):
        box(f'living_pillow{k}', (1.0, 0.45, 1.0), (x, sy + 0.75, SEAT_TOP + 0.55), mat(f'living_pillow{k}', c, 0.8), bevel=0.25,
            rot=(math.radians(-15), math.radians(20 if k else -20), 0))

    # armchair, turned to face the front-left (seat top 1.55)
    ax, ay = P['living-armchair'].x, P['living-armchair'].y
    yaw = math.radians(places['living-armchair']['yaw'])
    arm_m = mat('living_armchair', (0.36, 0.7, 0.45), 0.8)
    arm_d = mat('living_armchair_d', (0.28, 0.58, 0.36), 0.85)
    fwd = Vector((math.cos(yaw), math.sin(yaw), 0))
    side = Vector((-fwd.y, fwd.x, 0))
    rz = yaw + math.pi / 2
    c0 = Vector((ax, ay, 0))
    box('living_ac_base', (2.4, 2.4, 1.1), c0 - fwd * 0.1 + Vector((0, 0, 0.6)), arm_d, bevel=0.15, rot=(0, 0, rz))
    box('living_ac_cush', (2.1, 2.0, 0.42), c0 + Vector((0, 0, SEAT_TOP - 0.21)), arm_m, bevel=0.16, rot=(0, 0, rz))
    box('living_ac_back', (2.4, 0.7, 2.4), c0 - fwd * 1.2 + Vector((0, 0, SEAT_TOP + 0.9)), arm_m, bevel=0.3, rot=(0, 0, rz))
    for k, sgn in enumerate((-1, 1)):
        box(f'living_ac_arm{k}', (0.6, 2.5, 2.25), c0 + side * sgn * 1.4 - fwd * 0.1 + Vector((0, 0, 1.12)), arm_d, bevel=0.25,
            rot=(0, 0, rz))

    # coffee table in front of the sofa (top 1.25), a book and a mug; the popcorn bowl (setfx popcorn)
    tx, ty, tz = P['living-sofa'].x + 0.3, 1.0, 1.25
    box('living_coffee_top', (4.4, 2.0, 0.22), (tx, ty, tz - 0.11), wood, bevel=0.07)
    box('living_coffee_shelf', (4.0, 1.7, 0.12), (tx, ty, 0.35), wood, bevel=0.04)
    for dx in (-1.95, 1.95):
        for dy in (-0.8, 0.8):
            box(f'living_coffee_leg{dx}{dy}', (0.24, 0.24, tz - 0.2), (tx + dx, ty + dy, (tz - 0.2) / 2), wood_d, bevel=0.03)
    box('living_book', (1.0, 0.7, 0.16), (tx - 1.4, ty + 0.2, tz + 0.08), mat('living_bookc', (0.88, 0.25, 0.3), 0.6), bevel=0.03,
        rot=(0, 0, math.radians(12)))
    cyl('living_mug', 0.2, 0.42, (tx + 1.5, ty - 0.2, tz + 0.21), mat('living_mug', (0.35, 0.65, 0.95), 0.4), 14)
    box('living_remote', (0.7, 0.24, 0.1), (tx + 0.7, ty - 0.5, tz + 0.05), dark, bevel=0.04, rot=(0, 0, math.radians(-20)))
    pop = []
    stripes = [mat('living_bowl_r', (0.92, 0.2, 0.2), 0.5), white]
    for k in range(8):
        a = k / 8 * 2 * math.pi
        pop.append(box(f'living_bowl{k}', (0.32, 0.12, 0.7), (tx + 0.1 + 0.62 * math.cos(a), ty + 0.1 + 0.62 * math.sin(a), tz + 0.35),
                       stripes[k % 2], bevel=0.03, rot=(0, math.radians(14), a)))
    pop.append(cyl('living_bowl_bottom', 0.55, 0.1, (tx + 0.1, ty + 0.1, tz + 0.05), stripes[0], 16))
    kern = mat('living_kernel', (1.0, 0.95, 0.78), 0.8)
    for k in range(14):
        a = k * 2.4
        r = 0.45 * math.sqrt((k + 1) / 14)
        pop.append(box(f'living_kernel{k}', (0.24, 0.24, 0.22), (tx + 0.1 + r * math.cos(a), ty + 0.1 + r * math.sin(a), tz + 0.72 + 0.08 * (k % 3)),
                       kern, bevel=0.08, rot=(k, k * 0.5, k * 1.3)))
    W['popcorn'] = [(o, o.location.copy()) for o in pop]

    # floor lamp at the sofa's right end
    lpx, lpy = x1 + 1.5, sy + 0.95
    cyl('living_lamp_foot', 0.55, 0.12, (lpx, lpy, 0.06), dark, 16)
    cyl('living_lamp_pole', 0.08, 5.0, (lpx, lpy, 2.6), mat('living_brass', (0.95, 0.75, 0.3), 0.3), 10)
    W['lamp_mat'] = _unique_mat('living_lampshade', (1.0, 0.88, 0.6), 0.6, emit=2.5, emit_color=(1.0, 0.82, 0.5))
    cone('living_lamp_shade', 0.95, 0.6, 1.1, (lpx, lpy, 5.5), W['lamp_mat'], 20)
    W['lamp_light'] = _light('living_lamp_light', 'POINT', (lpx + 0.4, lpy - 0.6, 4.9), 260, (1.0, 0.8, 0.55), size=0.6)
    W['lamp_energy'] = 260

    # the big round wall clock over the sofa: the gold letter is its face
    ckx, ckz = P['living-sofa'].x, 6.4
    cyl('living_clock_rim', 1.4, 0.32, (ckx, 6.08, ckz), mat('living_clock_rim', (0.92, 0.3, 0.28), 0.4), 40, rot=(math.radians(90), 0, 0))
    cyl('living_clock_face', 1.2, 0.1, (ckx, 5.95, ckz), mat('living_clock_face', (0.99, 0.98, 0.93), 0.5), 40, rot=(math.radians(90), 0, 0))
    for k in range(12):
        a = k / 12 * 2 * math.pi
        sz = 0.2 if k % 3 == 0 else 0.11
        box(f'living_tick{k}', (0.08, 0.05, sz), (ckx + 1.0 * math.sin(a), 5.88, ckz + 1.0 * math.cos(a)), dark, bevel=0.0,
            rot=(0, a, 0))
    W['hands'] = [box('living_hand_h', (0.07, 0.03, 0.38), (ckx, 5.885, ckz), dark, bevel=0.0),
                  box('living_hand_m', (0.05, 0.03, 0.55), (ckx, 5.88, ckz), dark, bevel=0.0)]
    W['clock'] = Vector((ckx, 5.85, ckz))
    lc = tuple(bible['series']['letterColor'])
    W['letter'] = text('living_letter', 'O', (ckx, 5.8, ckz), 1.15, lc, extrude=0.06, emit=0.8)

    # photo wall: five frames with simple pictures (sun, house, heart, tree, three blocky heads)
    pwx = P['living-photo-wall'].x
    frames = [(-1.75, 6.5, 1.6, 1.3, (0.98, 0.78, 0.3)), (0.0, 7.0, 1.5, 1.7, (0.55, 0.8, 0.98)), (1.7, 6.4, 1.3, 1.3, (0.98, 0.6, 0.7)),
              (-1.6, 4.85, 1.3, 1.3, (0.6, 0.86, 0.55)), (1.65, 4.85, 1.9, 1.4, (0.98, 0.9, 0.7))]
    fcols = [wood_d, white, mat('living_frame_b', (0.2, 0.3, 0.55), 0.5), wood, wood_d]
    for k, (dx, z, w, h, c) in enumerate(frames):
        box(f'living_frame{k}', (w, 0.12, h), (pwx + dx, 6.12, z), fcols[k], bevel=0.04)
        box(f'living_photo{k}', (w - 0.3, 0.06, h - 0.3), (pwx + dx, 6.05, z), mat(f'living_photo{k}', c, 0.6), bevel=0.0)
    pic = (0.25, 0.25, 0.3)
    cyl('living_pic_sun', 0.25, 0.04, (pwx - 1.75, 6.0, 6.55), mat('living_pic_sun', (0.98, 0.5, 0.2), 0.5), 12, rot=(math.radians(90), 0, 0))
    box('living_pic_house', (0.55, 0.04, 0.45), (pwx + 0.0, 6.0, 6.9), mat('living_pic_house', (0.9, 0.3, 0.25), 0.5), bevel=0.0)
    box('living_pic_heart', (0.35, 0.04, 0.35), (pwx + 1.7, 6.0, 6.4), mat('living_pic_heart', (0.9, 0.2, 0.3), 0.5), bevel=0.0,
        rot=(0, math.radians(45), 0))
    box('living_pic_tree', (0.5, 0.04, 0.5), (pwx - 1.6, 6.0, 4.9), mat('living_pic_tree', (0.25, 0.55, 0.25), 0.5), bevel=0.0)
    for k, (dx, hc) in enumerate([(-0.45, (0.85, 0.62, 0.45)), (0.0, (0.95, 0.75, 0.55)), (0.45, (0.75, 0.55, 0.4))]):
        box(f'living_pic_head{k}', (0.3, 0.04, 0.3), (pwx + 1.65 + dx, 6.0, 5.05 - 0.05 * (k == 1)), mat(f'living_pic_head{k}', hc, 0.5), bevel=0.0)
        box(f'living_pic_body{k}', (0.36, 0.04, 0.3), (pwx + 1.65 + dx, 6.0, 4.65), mat(f'living_pic_body{k}', [(0.3, 0.6, 0.9), (0.95, 0.4, 0.4), (0.4, 0.75, 0.4)][k], 0.5), bevel=0.0)

    # bookshelf in the back-right corner
    bsx = 7.1
    shelf = mat('living_shelf', (0.66, 0.42, 0.24), 0.6)
    box('living_shelf_box', (2.4, 1.2, 6.4), (bsx, 5.6, 3.2), shelf, bevel=0.06)
    box('living_shelf_in', (2.1, 0.1, 6.0), (bsx, 6.1, 3.2), wood_d, bevel=0.0)
    bcols = [(0.9, 0.3, 0.3), (0.3, 0.55, 0.9), (0.98, 0.8, 0.25), (0.4, 0.75, 0.4), (0.8, 0.45, 0.85), (0.95, 0.55, 0.25)]
    for r in range(4):
        z = 0.5 + r * 1.5
        box(f'living_shelf_b{r}', (2.2, 1.1, 0.12), (bsx, 5.6, z), shelf, bevel=0.02)
        x = bsx - 0.9
        for k in range(5 if r % 2 == 0 else 4):
            h = 0.8 + 0.25 * ((k * 7 + r * 3) % 4) / 3
            w = 0.26 + 0.06 * ((k + r) % 3)
            box(f'living_bk{r}_{k}', (w, 0.75, h), (x + w / 2, 5.55, z + 0.06 + h / 2), mat(f'living_bk{(k + r) % 6}', bcols[(k + r) % 6], 0.6),
                bevel=0.02, rot=(0, math.radians(8) if k == 3 else 0, 0))
            x += w + 0.06
    _ball('living_globe', 0.4, (bsx + 0.5, 5.5, 3.6 + 0.4), mat('living_globe', (0.3, 0.6, 0.95), 0.4))
    box('living_shelf_top', (2.6, 1.3, 0.16), (bsx, 5.6, 6.45), shelf, bevel=0.04)
    pot = mat('living_pot', (0.9, 0.5, 0.3), 0.6)
    leaf_m = mat('living_plant', (0.3, 0.7, 0.35), 0.7)
    cyl('living_pot', 0.4, 0.6, (bsx, 5.6, 6.83), pot, 14)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        box(f'living_leaf{k}', (0.2, 0.5, 1.1), (bsx + 0.25 * math.cos(a), 5.6 + 0.2 * math.sin(a), 7.5), leaf_m, bevel=0.08,
            rot=(math.radians(25) * math.sin(a), math.radians(25) * math.cos(a), a))

    # TV on a low cabinet against the right wall, screen turned a little toward the front
    tvx, tvy = 7.25, -0.4
    tr = math.radians(190)   # screen normal
    n = Vector((math.cos(tr), math.sin(tr), 0))
    rz = tr + math.pi / 2
    cab = Vector((tvx, tvy, 0))
    box('living_tvcab', (4.6, 1.5, 1.6), cab + Vector((0, 0, 0.8)), mat('living_tvcab', (0.95, 0.95, 0.92), 0.5), bevel=0.08, rot=(0, 0, rz))
    for k, s in enumerate((-1.15, 1.15)):
        side_v = Vector((-n.y, n.x, 0))
        box(f'living_tvdoor{k}', (2.1, 0.06, 1.2), cab + side_v * s + n * 0.76 + Vector((0, 0, 0.8)), mat('living_tvdoor', (0.35, 0.65, 0.8), 0.5),
            bevel=0.03, rot=(0, 0, rz))
    box('living_tvstand', (0.6, 0.5, 0.4), cab + Vector((0, 0, 1.8)), dark, bevel=0.05, rot=(0, 0, rz))
    box('living_tv', (4.8, 0.3, 2.9), cab + Vector((0, 0, 3.45)), dark, bevel=0.08, rot=(0, 0, rz))
    W['screen_mat'] = _unique_mat('living_screen', (0.04, 0.05, 0.07), 0.15, emit=0.0)
    W['screen'] = box('living_screen', (4.4, 0.06, 2.5), cab + n * 0.17 + Vector((0, 0, 3.45)), W['screen_mat'], bevel=0.0, rot=(0, 0, rz))
    W['screen_home'] = W['screen_mat']
    W['call_mats'] = {}   # tv-call / call-blur pictures of Grandma, made by prepare() once per chapter
    W['tv_light'] = _light('living_tv_light', 'AREA', cab + n * 0.6 + Vector((0, 0, 3.45)), 0, (0.6, 0.75, 1.0), size=4.0)
    # aim the TV light along the screen normal
    W['tv_light'].rotation_euler = (-Vector((n.x, n.y, -0.05))).to_track_quat('Z', 'Y').to_euler()
    # a speaker and a small plant on the cabinet
    side_v = Vector((-n.y, n.x, 0))
    box('living_speaker', (0.5, 0.5, 0.8), cab + side_v * 1.9 + Vector((0, 0, 2.0)), dark, bevel=0.06, rot=(0, 0, rz))
    cyl('living_cab_pot', 0.3, 0.45, (cab + side_v * -1.9 + Vector((0, 0, 1.83)))[:], pot, 12)
    _ball('living_cab_plant', 0.45, (cab + side_v * -1.9 + Vector((0, 0, 2.4)))[:], leaf_m)

    # photo tripod (chapter 11): aims at the sofa; red self-timer light on the front
    tpp = Vector((2.0, -2.7, 0))
    aim = Vector((P['living-sofa'].x, P['living-sofa'].y, 0)) - tpp
    ta = math.atan2(aim.y, aim.x)
    trip = []
    leg_m = mat('living_tripod', (0.2, 0.2, 0.22), 0.4)
    top = tpp + Vector((0, 0, 3.3))
    for k in range(3):
        a = ta + math.pi + (k - 1) * 2.1
        foot = tpp + Vector((0.85 * math.cos(a), 0.85 * math.sin(a), 0.0))
        v = top - foot
        o = box(f'living_tripod_leg{k}', (0.1, 0.1, v.length), (foot + top) / 2, leg_m, bevel=0.02)
        o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
        trip.append(o)
    trip.append(box('living_tripod_head', (0.3, 0.3, 0.4), tpp + Vector((0, 0, 3.45)), leg_m, bevel=0.04))
    camr = ta - math.pi / 2
    trip.append(box('living_tripod_cam', (1.0, 0.6, 0.7), tpp + Vector((0, 0, 3.95)), mat('living_tripod_cam', (0.95, 0.4, 0.35), 0.4), bevel=0.12,
                    rot=(0, 0, camr + math.pi / 2)))
    fwdt = Vector((math.cos(ta), math.sin(ta), 0))
    trip.append(cyl('living_tripod_lens', 0.24, 0.4, tpp + fwdt * 0.45 + Vector((0, 0, 3.95)), dark, 16,
                    rot=(math.radians(90), 0, ta + math.pi / 2)))
    W['timer_mat'] = _unique_mat('living_timer', (0.6, 0.05, 0.05), 0.3, emit=0.0, emit_color=(1.0, 0.08, 0.05))
    sidet = Vector((-fwdt.y, fwdt.x, 0))
    W['timer'] = _ball('living_timer', 0.1, (tpp + fwdt * 0.32 + sidet * 0.32 + Vector((0, 0, 4.2)))[:], W['timer_mat'])
    trip.append(W['timer'])
    W['timer_light'] = _light('living_timer_light', 'POINT', (tpp + fwdt * 0.5 + Vector((0, 0, 4.2)))[:], 0, (1.0, 0.1, 0.05), size=0.1)
    W['tripod'] = [(o, o.location.copy()) for o in trip]

    # party decor (chapter 27): balloons and bunting over the sofa
    party = []
    pc = [(0.95, 0.3, 0.35), (0.35, 0.6, 0.95), (1.0, 0.8, 0.2), (0.45, 0.82, 0.5), (0.85, 0.45, 0.9)]
    for k, (bx, by, bz) in enumerate([(x0 - 0.4, 5.3, 6.4), (x0 + 0.5, 5.6, 7.1), (x1 + 0.3, 5.4, 6.6), (x1 + 1.2, 5.6, 7.2), (6.2, 3.0, 6.8)]):
        party.append(_ball(f'living_balloon{k}', 0.55, (bx, by, bz), mat(f'living_balloon{k}', pc[k], 0.25), (1, 1, 1.2)))
        party.append(box(f'living_bstring{k}', (0.03, 0.03, 2.4), (bx, by, bz - 1.85), white, bevel=0))
    for k in range(11):
        x = x0 + 0.2 + k * (x1 - x0 - 0.4) / 10
        party.append(box(f'living_flag{k}', (0.55, 0.05, 0.65), (x, 6.0, 8.25 - 0.45 * math.sin(k / 10 * math.pi)), mat(f'living_flag{k % 5}', pc[k % 5], 0.6),
                         bevel=0.02, rot=(0, math.radians(45), 0)))
    W['party'] = [(o, o.location.copy()) for o in party]

    # ceiling light
    cyl('living_ceil_lamp', 0.9, 0.35, (0, 1.0, 8.8), mat('living_ceil_lamp', (1.0, 0.95, 0.85), 0.4, emit=1.5), 24)

    build_call(W, bible)
    for key in ('popcorn', 'tripod', 'party'):
        _place(W[key], False)
    return W


# ---------------------------------------------------------------- Grandma June's room (video call)
def build_call(W, bible):
    o = CALL
    wallc = mat('living_call_wall', (0.98, 0.78, 0.7), 0.85)        # peach
    box('living_call_wall', (30, 0.3, 14), o + Vector((0, 3.6, 7)), wallc, bevel=0)
    box('living_call_paper', (30, 0.06, 5.4), o + Vector((0, 3.42, 2.7)), mat('living_call_wains', (0.86, 0.58, 0.5), 0.8), bevel=0)
    box('living_call_rail', (30, 0.2, 0.2), o + Vector((0, 3.38, 5.4)), mat('living_call_rail', (0.98, 0.96, 0.9), 0.6), bevel=0)
    box('living_call_floor', (30, 20, 0.2), o + Vector((0, 0, -0.1)), mat('living_call_floor', (0.62, 0.42, 0.28), 0.7), bevel=0)
    box('living_call_ceil', (30, 20, 0.2), o + Vector((0, 0, 12)), wallc, bevel=0)
    # a framed picture (a little cottage), a plant, a sideboard with a warm lamp
    box('living_call_frame', (2.6, 0.14, 2.0), o + Vector((-3.4, 3.4, 5.9)), mat('living_call_gilt', (0.85, 0.65, 0.3), 0.35), bevel=0.06)
    box('living_call_pic', (2.2, 0.06, 1.6), o + Vector((-3.4, 3.32, 5.9)), mat('living_call_picsky', (0.6, 0.82, 0.96), 0.6), bevel=0)
    box('living_call_pic_hill', (2.2, 0.04, 0.6), o + Vector((-3.4, 3.28, 5.4)), mat('living_call_pichill', (0.45, 0.75, 0.4), 0.6), bevel=0)
    box('living_call_pic_house', (0.7, 0.04, 0.55), o + Vector((-3.2, 3.26, 5.85)), mat('living_call_pichouse', (0.95, 0.95, 0.9), 0.6), bevel=0)
    box('living_call_pic_roof', (0.6, 0.04, 0.6), o + Vector((-3.2, 3.25, 6.2)), mat('living_call_picroof', (0.85, 0.3, 0.25), 0.6), bevel=0,
        rot=(0, math.radians(45), 0))
    sb = mat('living_call_sideboard', (0.55, 0.32, 0.2), 0.55)
    box('living_call_sideboard', (3.6, 1.4, 2.4), o + Vector((3.2, 2.6, 1.2)), sb, bevel=0.08)
    box('living_call_doily', (1.6, 1.0, 0.04), o + Vector((3.2, 2.5, 2.42)), mat('living_call_doily', (0.98, 0.97, 0.93), 0.8), bevel=0.02)
    cyl('living_call_lampbase', 0.3, 1.1, o + Vector((3.6, 2.6, 2.95)), mat('living_call_lampbase', (0.4, 0.62, 0.85), 0.4), 14)
    W['call_lamp'] = cone('living_call_shade', 0.8, 0.5, 0.9, o + Vector((3.6, 2.6, 3.9)),
                          mat('living_call_shade', (1.0, 0.86, 0.55), 0.6, emit=3.0, emit_color=(1.0, 0.75, 0.4)), 18)
    _light('living_call_lamplight', 'POINT', o + Vector((3.3, 2.0, 3.8)), 350, (1.0, 0.75, 0.45), size=0.5)
    pot = mat('living_call_pot', (0.85, 0.45, 0.3), 0.6)
    cyl('living_call_pot', 0.55, 1.1, o + Vector((-5.2, 2.4, 0.55)), pot, 16)
    leaf_m = mat('living_call_leaf', (0.3, 0.66, 0.32), 0.7)
    for k in range(7):
        a = k / 7 * 2 * math.pi
        box(f'living_call_leaf{k}', (0.32, 0.7, 2.0), o + Vector((-5.2 + 0.45 * math.cos(a), 2.4 + 0.3 * math.sin(a), 2.0)), leaf_m, bevel=0.12,
            rot=(math.radians(28) * math.sin(a), math.radians(28) * math.cos(a), a))
    box('living_call_clockcase', (0.9, 0.4, 0.9), o + Vector((2.4, 2.6, 2.9)), mat('living_call_clockcase', (0.95, 0.9, 0.75), 0.5), bevel=0.15)
    # lights for this stage (the room's sun and fill don't reach it well)
    _light('living_call_key', 'AREA', o + Vector((-3.0, -9.0, 9.0)), 1300, (1.0, 0.92, 0.82), size=8,
           rot=(math.radians(50), 0, math.radians(-18)))
    _light('living_call_rim', 'AREA', o + Vector((4.0, 1.5, 9.0)), 500, (1.0, 0.8, 0.6), size=3, rot=(math.radians(-20), 0, 0))
    # the screen border: four dark bars + a small "live" dot, parented to the render camera at shot time
    bm = mat('living_call_border', (0.05, 0.05, 0.07), 0.5, emit=0.0)
    W['border'] = [box(f'living_border{k}', (1, 1, 1), OFF, bm, bevel=0) for k in range(4)]
    W['live'] = _ball('living_live', 1.0, OFF, mat('living_live', (1.0, 0.15, 0.15), 0.4, emit=4.0))
    spin_on = mat('living_spin_on', (1, 1, 1), 0.4, emit=3.0)
    W['spin_mats'] = [mat('living_spin_off', (0.55, 0.55, 0.6), 0.4, emit=0.6), spin_on]
    W['spinner'] = [box(f'living_spin{k}', (1, 1, 1), OFF, W['spin_mats'][0], bevel=0) for k in range(8)]
    W['spin_dim'] = box('living_spin_dim', (1, 1, 1), OFF, mat('living_spin_dim', (0.0, 0.0, 0.0), 1.0), bevel=0)
    W['spin_dim'].active_material.blend_method = 'BLEND'
    bsdf = W['spin_dim'].active_material.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Alpha'].default_value = 0.45
    W['spin_dim'].active_material.shadow_method = 'NONE'
    W['call_parts'] = W['border'] + [W['live'], W['spin_dim']] + W['spinner']


def _place(items, on):
    for o, home in items:
        o.location = home if on else OFF
        o.hide_render = not on


def _fx(shot):
    fx = shot.get('setfx') or []
    return {fx} if isinstance(fx, str) else set(fx)


def _night():
    w = bpy.context.scene.world
    try:
        bg = w.node_tree.nodes['Background']
        c = bg.inputs['Color'].default_value
        return (c[0] + c[1] + c[2]) / 3 * bg.inputs['Strength'].default_value < 0.2
    except Exception:  # noqa: BLE001
        return False


def _on_call(shot, actors):
    """True when the shot's camera looks at the call stage (on 'call' or on an actor standing there)."""
    on = shot.get('cam', {}).get('on')
    if on == 'call':
        return True
    return on in actors and actors[on][0].x < -150


# ---------------------------------------------------------------- Grandma on the TV
def _picture_mat(name, img, strength):
    """An emissive screen showing img (u = the screen's local x, v = its height), a slow push for life."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.02, 0.02, 0.03, 1)
    b.inputs['Roughness'].default_value = 0.2
    b.inputs['Emission Strength'].default_value = strength
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    mp = nt.nodes.new('ShaderNodeMapping')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Cubic'
    tex.extension = 'EXTEND'
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['X'], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    nt.links.new(comb.outputs['Vector'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
    m['mapping'] = mp.name
    return m


def _uses_call(tl):
    fx = set(tl.get('setfx') or [])
    for s in tl.get('shots', []):
        f = s.get('setfx') or []
        fx |= {f} if isinstance(f, str) else set(f)
    return bool(fx & {'tv-call', 'call-blur'})


def prepare(W, tl, still, work):
    """Render Grandma June in her call room once (head and shoulders, waving) and put it on the TV for tv-call.

    The picture is cached as <work>/tv-call.png; call-blur shows a soft copy (the same picture shrunk to 1/12
    and drawn back up with cubic filtering)."""
    if not _uses_call(tl):
        return
    path = os.path.join(work, 'tv-call.png')
    if not os.path.exists(path):
        shot = {'id': '_tvgrab', 'start': 0.0, 'end': 1.0, '_grab': True, 'setfx': [],
                'cam': {'on': 'grandma', 'size': 'close', 'move': 'still'},
                'actors': [{'id': 'grandma', 'at': 'call', 'do': 'wave', 'face': 'happy'}]}
        still(shot, path, (480, 270))
    img = bpy.data.images.load(path, check_existing=True)
    soft = img.copy()
    soft.name = 'tv-call-soft'
    soft.scale(40, 22)
    W['call_mats'] = {'tv-call': _picture_mat('living_screen_call', img, 1.3),
                      'call-blur': _picture_mat('living_screen_blur', soft, 1.3)}


# ---------------------------------------------------------------- per frame
def animate(W, shot, u, t, actors):
    fx = _fx(shot)
    # clock hands tick round (the minute hand sweeps a little in every shot)
    c = W['clock']
    W['hands'][0].rotation_euler = (0, math.radians(-60 + 2 * t), 0)
    W['hands'][1].rotation_euler = (0, math.radians(150 + 30 * t), 0)
    for h, ln in zip(W['hands'], (0.38, 0.55)):
        a = h.rotation_euler.y
        h.location = (c.x + 0.5 * ln * math.sin(a), h.location.y, c.z + 0.5 * ln * math.cos(a))
    # TV: off / movie glow with flicker / Grandma's video call (sharp or blurry)
    W['screen'].active_material = W['screen_home']
    if 'tv-on' in fx:
        fl = 1.0 + 0.18 * math.sin(t * 23) + 0.12 * math.sin(t * 7.3 + 1) + (0.35 if (int(t * 6) % 7) == 3 else 0)
        # review ch7 (18/12): 1800 + screen 6 blew out faces (8-21 % clipped); 650 + 3 keeps the blue glow
        _emit(W['screen_mat'], TV_ON_SCREEN * fl, (0.7, 0.85, 1.0))
        W['tv_light'].data.energy = TV_ON_LIGHT * fl
        W['tv_light'].data.color = (0.6, 0.75, 1.0)
    elif fx & {'tv-call', 'call-blur'}:
        pic = W['call_mats'].get('call-blur' if 'call-blur' in fx else 'tv-call')
        if pic is not None:   # Grandma on the screen (prepare); a slow push keeps the picture alive
            W['screen'].active_material = pic
            z = 1.0 - 0.04 * smooth(u)
            mp = pic.node_tree.nodes[pic['mapping']]
            mp.inputs['Scale'].default_value = (z, z, 1)
            mp.inputs['Location'].default_value = ((1 - z) / 2, (1 - z) / 2 * 1.2, 0)
        else:
            _emit(W['screen_mat'], 1.3, (1.0, 0.8, 0.62))
        W['tv_light'].data.energy = 600
        W['tv_light'].data.color = (1.0, 0.82, 0.65)
    else:
        _emit(W['screen_mat'], 0.0, (0.05, 0.06, 0.08))
        W['tv_light'].data.energy = 0
    # night: dark sky and a moon in the window; the floor lamp goes off with the night variant too
    night = _night()
    _emit(W['sky_mat'], 0.3 if night else 0.7, (0.05, 0.07, 0.2) if night else (0.62, 0.86, 0.98))
    W['moon'].location = W['moon_at'] if night else OFF
    W['moon'].hide_render = not night
    lamp_on = 'lamp-off' not in fx and not night
    _emit(W['lamp_mat'], 2.5 if lamp_on else 0.0, (1.0, 0.82, 0.5))
    W['lamp_light'].data.energy = W['lamp_energy'] if lamp_on else 0
    # tripod: shown for the photo chapter, or whenever someone stands at it
    timer = fx & {'timer', 'timer-noflash'}
    show_t = bool(fx & {'tripod'} or timer) or any(a.get('at') == 'living-tripod' for a in shot.get('actors', []))
    _place(W['tripod'], show_t)
    blink = 0.0
    if timer:
        # blinks faster and faster: phase = 2pi (1.2 u + 5 u^3) cycles over the shot, solid + white pop at the end
        # (timer-noflash: the light stays red to the end, no white pop; audio.py plays only the shutter)
        ph = 1.6 * u + 7.0 * u ** 3
        on = (ph % 1.0) < 0.5 or u > 0.93
        blink = 1.0 if on else 0.0
        if u > 0.97 and 'timer' in fx:
            _emit(W['timer_mat'], 60.0, (1.0, 1.0, 1.0))
        else:
            _emit(W['timer_mat'], 25.0 * blink, (1.0, 0.08, 0.05))
    else:
        _emit(W['timer_mat'], 0.0, (1.0, 0.08, 0.05))
    W['timer_light'].data.energy = 40 * blink if show_t else 0
    _place(W['popcorn'], 'popcorn' in fx)
    _place(W['party'], 'party' in fx)
    if 'party' in fx:
        for k, (o, home) in enumerate(W['party']):
            if o.name.startswith('living_balloon') or o.name.startswith('living_bstring'):
                o.location = home + Vector((0, 0, 0.12 * math.sin(t * 1.6 + k)))
    _call_screen(W, shot, u, t, actors, fx)


def _call_screen(W, shot, u, t, actors, fx):
    sc = bpy.context.scene
    cam = sc.camera
    # call-blur: the full-screen call goes soft (focus on the screen border, Grandma far behind it)
    if cam is not None:
        blur = 'call-blur' in fx and _on_call(shot, actors) and not shot.get('_grab')
        cam.data.dof.use_dof = blur
        if blur:
            cam.data.dof.focus_distance = 0.5
            cam.data.dof.aperture_fstop = 6.0   # ~2 % of the frame width of blur: soft, Grandma still readable
    if cam is None or not _on_call(shot, actors) or shot.get('_grab'):
        for o in W['call_parts']:
            o.location = OFF
            o.hide_render = True
        return
    for o in W['call_parts']:
        if o.parent is not cam:
            o.parent = cam
            o.matrix_parent_inverse.identity()
    try:
        lens = sys.modules['__main__'].SIZES.get(shot['cam'].get('size', 'mid'), (0, 0, 0, 35))[3]
    except Exception:  # noqa: BLE001
        lens = LENS.get(shot['cam'].get('size', 'mid'), 35)
    d = 0.5
    w = d * 36.0 / lens
    h = w * sc.render.resolution_y / sc.render.resolution_x
    th = w * 0.03   # border thickness
    bars = [((w + 0.02, th, 0.001), (0, h / 2 - th / 2)), ((w + 0.02, th, 0.001), (0, -h / 2 + th / 2)),
            ((th, h + 0.02, 0.001), (-w / 2 + th / 2, 0)), ((th, h + 0.02, 0.001), (w / 2 - th / 2, 0))]
    for o, (s, (x, y)) in zip(W['border'], bars):
        o.hide_render = False
        o.scale = s
        o.location = (x, y, -d)
        o.rotation_euler = (0, 0, 0)
    r = th * 0.32
    W['live'].hide_render = False
    W['live'].scale = (r, r, r * 0.2)
    W['live'].location = (-w / 2 + th * 2.0, h / 2 - th * 2.0, -d + 0.001)
    frozen = 'call-frozen' in fx
    W['spin_dim'].hide_render = not frozen
    W['spin_dim'].scale = (w, h, 0.001)
    W['spin_dim'].location = (0, 0, -d - 0.002)
    lead = int(t * 10) % 8
    for k, o in enumerate(W['spinner']):
        o.hide_render = not frozen
        a = k / 8 * 2 * math.pi
        rr = h * 0.13
        o.location = (rr * math.sin(a), rr * math.cos(a), -d + 0.002)
        o.scale = (h * 0.045, h * 0.045, 0.001)
        o.rotation_euler = (0, 0, -a)
        o.active_material = W['spin_mats'][1 if k == lead else 0]
