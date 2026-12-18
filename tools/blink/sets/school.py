"""school.py: the Blink season's classroom (shotcraft/blink-sets/school.json, chapters 4, 5, 15, 23).

A bright primary-school classroom corner in the same chunky block style as the kitchen:
  left wall   green chalkboard (chalk tray, doodles), alphabet strip with the gold letter at its end,
              a projector screen that rolls down over the board, and the picture-day corner in front
              (blue backdrop, stool, softbox light on a stand, the photographer's camera on a tripod)
  back wall   bulletin board behind the teacher's desk (apple, books), two big windows onto the
              playground, the wall clock between them, a cubby shelf with backpacks
  right wall  blue lockers, the open classroom door with a window (hallway behind), the school bell
  floor       three tiny kid desks in a row (top 2.2) with chairs (seat top 1.55, SEAT_Z)

The room faces the camera at -y like the kitchen; the class "front" is the left wall, so the kids sit
turned a little towards the board. Nothing here copies a real school, brand or flag; the only text is
the alphabet strip and the letter. setfx (animate): bell, projector, photo-light, photo-light-twice,
chalk-write, clock-spin, door-open, door-closed, picture-day, flash-off. The picture-day kit only shows on picture day:
in a shot whose setfx has "picture-day" or "photo-light*", or that stages someone (or aims the camera) at
school-photo-stool / school-photographer / school-tripod; otherwise it would stand in the board and desk shots.
"""
import math

import bpy
from mathutils import Vector

from kit import box, cone, cyl, empty, lerp, mat, ring, smooth, text  # noqa: F401

SEAT_Z = 1.55
PHOTO_PLACES = {'school-photo-stool', 'school-photographer', 'school-tripod'}
DESK_Z = 2.2
OFF = (0, 0, -50)


def _fx(shot):
    f = shot.get('setfx') or []
    return set([f] if isinstance(f, str) else f)


def _yawed(o, yaw, f, r, z=0.0):
    """World point at f forward / r to the right of o for a person facing yaw (degrees)."""
    a = math.radians(yaw)
    fx, fy = math.cos(a), math.sin(a)
    return (o[0] + f * fx + r * fy, o[1] + f * fy - r * fx, z)


def own_mat(name, color, rough=0.5, emit=0.0, emit_color=None):
    """A material of its own (kit.mat shares by key): animate() changes its emission per frame."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (*(emit_color or color), 1)
    b.inputs['Emission Strength'].default_value = emit
    return m


def _emit(m, v):
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v


def tile_mat():
    m = bpy.data.materials.new('school_tiles')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.45
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.55, 0.55, 1)
    ck = nt.nodes.new('ShaderNodeTexChecker')
    ck.inputs['Color1'].default_value = (0.95, 0.9, 0.78, 1)
    ck.inputs['Color2'].default_value = (0.55, 0.8, 0.74, 1)
    ck.inputs['Scale'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    return m


RX = (math.pi / 2, 0, math.pi / 2)      # text standing on the left wall, read from +x
RXN = (math.pi / 2, 0, -math.pi / 2)    # text on the right wall, read from -x


def build(places, bible):
    W = {}
    P = {k: v for k, v in places.items() if k.startswith('school-')}
    wall = mat('school_wall', (0.99, 0.9, 0.62), 0.85)
    band = mat('school_band', (0.36, 0.74, 0.76), 0.7)
    trim = mat('school_trim', (0.98, 0.97, 0.94), 0.6)
    wood = mat('school_wood', (0.86, 0.6, 0.34), 0.55)
    wood_d = mat('school_wood_d', (0.55, 0.34, 0.18), 0.6)
    metal = mat('school_metal', (0.62, 0.65, 0.7), 0.35)
    dark = mat('school_dark', (0.14, 0.14, 0.17), 0.4)
    white = mat('school_white', (0.97, 0.97, 0.95), 0.4)
    red = mat('school_red', (0.9, 0.2, 0.18), 0.45)
    cols = [(0.95, 0.32, 0.35), (0.3, 0.58, 0.95), (1.0, 0.78, 0.18), (0.42, 0.8, 0.45), (0.8, 0.45, 0.9), (1.0, 0.55, 0.2)]
    cm = [mat(f'school_c{k}', c, 0.55) for k, c in enumerate(cols)]

    # ---- shell: tiled floor, walls with a teal band, ceiling, the sunny outside
    fl = box('school_floor', (40, 30, 0.2), (0, 0, -0.1), tile_mat(), bevel=0)
    fl.data.polygons.foreach_set('use_smooth', [False] * len(fl.data.polygons))
    box('school_rug', (6.6, 3.4, 0.04), (1.0, 2.2, 0.02), mat('school_rugm', (0.35, 0.55, 0.92), 0.9), bevel=0.02)
    box('school_ceiling', (17.6, 14, 0.3), (0, 0, 9.1), mat('school_ceil', (0.98, 0.97, 0.94), 0.9), bevel=0)
    for k, x in enumerate((-4.5, 4.5)):   # ceiling lights
        box(f'school_lamp{k}', (3.2, 1.0, 0.12), (x, 1.5, 8.92), mat('school_lampm', (1, 1, 0.95), 0.3, emit=2.0), bevel=0.03)
    # back wall with two window holes: x [-2.2, 1.0] and [3.4, 6.6], z [3.2, 6.8]
    WY, WZ0, WZ1 = 6.4, 3.2, 6.8
    wins = [(-2.2, 1.0), (3.4, 6.6)]
    xs = [-8.8, wins[0][0], wins[0][1], wins[1][0], wins[1][1], 8.8]
    for k in range(0, len(xs), 2):
        x0, x1 = xs[k], xs[k + 1]
        box(f'school_bw{k}', (x1 - x0, 0.4, 9.2), ((x0 + x1) / 2, WY, 4.6), wall, bevel=0)
    for k, (x0, x1) in enumerate(wins):
        box(f'school_bwlo{k}', (x1 - x0, 0.4, WZ0), ((x0 + x1) / 2, WY, WZ0 / 2), wall, bevel=0)
        box(f'school_bwhi{k}', (x1 - x0, 0.4, 9.2 - WZ1), ((x0 + x1) / 2, WY, (WZ1 + 9.2) / 2), wall, bevel=0)
        cx, cz, w, h = (x0 + x1) / 2, (WZ0 + WZ1) / 2, x1 - x0, WZ1 - WZ0
        for dz in (-h / 2, 0, h / 2):
            box(f'school_win{k}_h{dz:.1f}', (w + 0.3, 0.55, 0.22), (cx, WY - 0.12, cz + dz), trim, bevel=0.04)
        for dx in (-w / 2, 0, w / 2):
            box(f'school_win{k}_v{dx:.1f}', (0.22, 0.55, h + 0.2), (cx + dx, WY - 0.12, cz), trim, bevel=0.04)
        box(f'school_sill{k}', (w + 0.6, 0.8, 0.18), (cx, WY - 0.35, WZ0 - 0.1), trim, bevel=0.04)
    box('school_lw', (0.4, 14, 9.2), (-8.6, 0, 4.6), wall, bevel=0)
    # right wall with the door hole y [-4.6, -2.0], z [0, 6.2]
    box('school_rw_b', (0.4, 9.0, 9.2), (8.6, 2.5, 4.6), wall, bevel=0)
    box('school_rw_f', (0.4, 2.4, 9.2), (8.6, -5.8, 4.6), wall, bevel=0)
    box('school_rw_lintel', (0.4, 2.6, 3.0), (8.6, -3.3, 7.7), wall, bevel=0)
    # teal band and skirting all round (cut at the door)
    box('school_band_b', (17.2, 0.06, 2.6), (0, 6.17, 1.3), band, bevel=0)
    box('school_band_l', (0.06, 13.6, 2.6), (-8.37, -0.2, 1.3), band, bevel=0)
    box('school_band_r1', (0.06, 8.2, 2.6), (8.37, 2.1, 1.3), band, bevel=0)
    box('school_band_r2', (0.06, 2.4, 2.6), (8.37, -5.8, 1.3), band, bevel=0)
    box('school_chair_rail', (17.2, 0.16, 0.16), (0, 6.12, 2.64), trim, bevel=0.03)
    box('school_chair_rail_l', (0.16, 13.6, 0.16), (-8.32, -0.2, 2.64), trim, bevel=0.03)
    # outside: sky, grass, trees, a playground slide
    box('school_sky', (90, 0.2, 40), (0, 30, 10), mat('school_skym', (0.6, 0.85, 0.99), 0.9, emit=0.7), bevel=0)
    box('school_grass', (60, 20, 0.2), (0, 18, 0.5), mat('school_grassm', (0.45, 0.78, 0.35), 0.9), bevel=0)
    leaves = mat('school_leaves', (0.32, 0.68, 0.3), 0.8)
    trunk = mat('school_trunk', (0.5, 0.32, 0.18), 0.8)
    for k, (x, y) in enumerate([(-1.6, 11.0), (6.2, 13.0), (-6.0, 14.0)]):
        box(f'school_trunk{k}', (0.5, 0.5, 3.5), (x, y, 2.3), trunk, bevel=0.05)
        box(f'school_tree{k}', (3.0, 2.4, 2.6), (x, y, 5.2), leaves, bevel=0.5)
    box('school_slide', (0.5, 4.0, 0.2), (4.0, 10.5, 3.0), mat('school_slidem', (1.0, 0.55, 0.15), 0.4), bevel=0.05,
        rot=(math.radians(-30), 0, 0))
    box('school_slide_ladder', (0.6, 0.2, 3.4), (4.0, 12.3, 2.2), mat('school_slidel', (0.3, 0.55, 0.95), 0.4), bevel=0.05)
    # hallway seen through the door
    box('school_hall_wall', (0.3, 10, 9), (13.0, -3.3, 4.5), mat('school_hallm', (0.62, 0.85, 0.92), 0.85), bevel=0)
    for k in range(3):
        box(f'school_hall_locker{k}', (0.6, 1.1, 5.2), (12.6, -4.6 + k * 1.2, 2.6), mat('school_hall_lockm', (0.95, 0.55, 0.25), 0.5), bevel=0.06)

    # ---- left wall: chalkboard, tray, doodles, alphabet strip, the gold letter, projector screen
    BX = -8.36
    by0, by1, bz0, bz1 = 0.4, 5.6, 3.0, 6.0
    bcy, bcz = (by0 + by1) / 2, (bz0 + bz1) / 2
    box('school_board_frame', (0.16, by1 - by0 + 0.36, bz1 - bz0 + 0.36), (BX + 0.06, bcy, bcz), wood, bevel=0.05)
    box('school_board', (0.12, by1 - by0, bz1 - bz0), (BX + 0.12, bcy, bcz), mat('school_boardm', (0.16, 0.42, 0.28), 0.85), bevel=0.02)
    box('school_tray', (0.45, by1 - by0, 0.14), (BX + 0.3, bcy, bz0 - 0.12), wood, bevel=0.03)
    chalk = mat('school_chalk', (0.97, 0.97, 0.93), 0.8, emit=0.15)
    for k, (dy, c) in enumerate([(0.6, chalk), (1.0, cm[2]), (1.3, cm[0]), (4.2, cm[1])]):
        box(f'school_chalkstick{k}', (0.12, 0.45, 0.12), (BX + 0.36, by0 + dy, bz0 - 0.0), c, bevel=0.03)
    box('school_eraser', (0.3, 0.7, 0.25), (BX + 0.38, by0 + 2.4, bz0 + 0.02), mat('school_eraserm', (0.3, 0.3, 0.8), 0.7), bevel=0.05)
    dx = BX + 0.2   # chalk surface
    # doodles at the back end of the board (the person at the board stands at its front end):
    # a smiling sun, a house, and a pink star in the top corner
    SY, SZ = 4.95, 5.25
    sun = ring('school_sun', 0.33, 0.035, 0, chalk)
    sun.location, sun.rotation_euler = (dx, SY, SZ), (0, math.pi / 2, 0)
    for k in range(8):
        a = k / 8 * 2 * math.pi
        box(f'school_ray{k}', (0.02, 0.05, 0.22), (dx, SY + 0.52 * math.cos(a), SZ + 0.52 * math.sin(a)), chalk,
            bevel=0, rot=(a - math.pi / 2, 0, 0))
    for k, yy in enumerate((SY - 0.11, SY + 0.11)):
        box(f'school_suneye{k}', (0.02, 0.06, 0.06), (dx, yy, SZ + 0.08), chalk, bevel=0)
    box('school_sunsmile', (0.02, 0.26, 0.045), (dx, SY, SZ - 0.12), chalk, bevel=0)
    hy, hz = 4.95, 3.75
    for k, (yy, zz, ln, r) in enumerate([(hy, hz - 0.4, 0.9, 0), (hy - 0.45, hz, 0.8, 90), (hy + 0.45, hz, 0.8, 90),
                                         (hy - 0.25, hz + 0.62, 0.7, 40), (hy + 0.25, hz + 0.62, 0.7, -40)]):
        box(f'school_house{k}', (0.02, ln, 0.05), (dx, yy, zz), chalk, bevel=0, rot=(math.radians(r), 0, 0))
    box('school_housedoor', (0.02, 0.22, 0.4), (dx, hy, hz - 0.2), mat('school_chalky', (1.0, 0.85, 0.3), 0.8, emit=0.15), bevel=0)
    for k in range(5):
        a = math.radians(90 + k * 144)
        b = math.radians(90 + (k + 2) * 144)
        p0 = Vector((0.95 + 0.32 * math.cos(a), 5.5 + 0.32 * math.sin(a)))
        p1 = Vector((0.95 + 0.32 * math.cos(b), 5.5 + 0.32 * math.sin(b)))
        mid, d = (p0 + p1) / 2, p1 - p0
        box(f'school_star{k}', (0.02, d.length, 0.05), (dx, mid.x, mid.y), mat('school_chalkp', (1.0, 0.6, 0.75), 0.8, emit=0.15),
            bevel=0, rot=(math.atan2(d.y, d.x), 0, 0))
    # chalk-write: four rows of scribble on the right half, revealed stroke by stroke
    W['chalk_rows'] = []
    for row in range(4):
        segs = []
        for k in range(9):
            y = 2.2 + k * 0.3 + (0.15 if row % 2 else 0)
            if y > 4.1:
                break
            z = 4.75 - row * 0.45 + 0.08 * math.sin(k * 2.3 + row)
            segs.append(box(f'school_scrib{row}_{k}', (0.02, 0.32, 0.05), (dx, y, z), chalk, bevel=0,
                            rot=(math.radians(25 * math.sin(k * 1.9 + row * 0.7)), 0, 0)))
        W['chalk_rows'].append(segs)
    # alphabet strip: 26 pastel cards along the top of the left wall, A at the front
    az = 6.95
    ay0, step = -4.7, 0.4
    for k in range(26):
        y = ay0 + k * step
        box(f'school_abc{k}', (0.06, 0.36, 0.5), (-8.36, y, az), cm[k % 6], bevel=0.03)
        text(f'school_abct{k}', chr(65 + k), (-8.31, y, az - 0.01), 0.34, (1, 1, 1), rot=RX, extrude=0.01, emit=0.2)
    # the gold letter: on a star-shaped gold-rimmed card that ends the strip, in the back corner
    ly = ay0 + 26 * step + 0.15
    box('school_letter_card', (0.06, 0.62, 0.68), (-8.36, ly, az), mat('school_lcard', (0.2, 0.25, 0.55), 0.5), bevel=0.05)
    lc = tuple(bible['series']['letterColor'])
    W['letter'] = text('school_letter', 'N', (-8.27, ly, az - 0.02), 0.6, lc, rot=RX, extrude=0.06, emit=0.8)
    # projector screen: roller housing above the strip, the screen drops in front of board and strip
    box('school_roller', (0.35, by1 - by0 + 0.6, 0.35), (-7.72, bcy, 7.75), trim, bevel=0.1)
    roll = empty('school_screen_roll', (-7.68, bcy, 7.6))
    W['screen_mat'] = own_mat('school_screenm', (0.96, 0.96, 0.98), 0.6, emit=0.0, emit_color=(0.85, 0.95, 1.0))
    W['screen'] = box('school_screen', (0.04, by1 - by0 + 0.2, 4.6), (0, 0, -2.3), W['screen_mat'], parent=roll, bevel=0)
    box('school_screen_bar', (0.1, by1 - by0 + 0.4, 0.12), (0, 0, -4.6), dark, parent=roll, bevel=0.03)
    W['screen_roll'] = roll
    # ceiling projector pointing at the screen
    box('school_proj_pole', (0.12, 0.12, 0.8), (-2.5, bcy, 8.55), metal, bevel=0.02)
    box('school_proj', (1.2, 0.9, 0.45), (-2.5, bcy, 8.0), white, bevel=0.12)
    W['proj_mat'] = own_mat('school_projlens', (0.3, 0.35, 0.45), 0.2, emit=0.0, emit_color=(0.9, 0.97, 1.0))
    cyl('school_proj_lens', 0.18, 0.2, (-3.15, bcy, 8.0), W['proj_mat'], 16, rot=(0, math.pi / 2, 0))

    # ---- picture-day corner (front left): backdrop, stool, softbox light, camera on a tripod
    before = set(bpy.data.objects.keys())
    sx, sy = P['school-photo-stool']['at'][:2]
    blue = mat('school_backdrop', (0.28, 0.55, 0.92), 0.9)
    box('school_backdrop', (0.1, 4.2, 6.0), (-8.25, sy, 3.2), blue, bevel=0)
    box('school_backdrop_sweep', (2.4, 4.2, 0.04), (-7.1, sy, 0.03), blue, bevel=0)
    for k, dy in enumerate((-2.25, 2.25)):
        box(f'school_bd_pole{k}', (0.14, 0.14, 6.6), (-8.05, sy + dy, 3.3), metal, bevel=0.03)
    box('school_bd_bar', (0.2, 4.7, 0.2), (-8.05, sy, 6.55), metal, bevel=0.05)
    stool = mat('school_stool', (0.95, 0.4, 0.3), 0.5)
    cyl('school_stool_seat', 0.7, 0.16, (sx, sy, SEAT_Z - 0.08), stool, 20)
    for k in range(3):
        a = k / 3 * 2 * math.pi + 0.5
        box(f'school_stool_leg{k}', (0.14, 0.14, SEAT_Z), (sx + 0.48 * math.cos(a), sy + 0.48 * math.sin(a), SEAT_Z / 2 - 0.08),
            metal, bevel=0.03, rot=(0.12 * math.sin(a), -0.12 * math.cos(a), 0))
    cyl('school_stool_ring', 0.55, 0.06, (sx, sy, 0.55), metal, 16)
    # softbox on a stand, aimed at the stool
    lx, ly2 = -6.2, -3.0     # stand behind-right of the stool; the head rides high and tilts down at the sitter
    aim = math.atan2(sy - ly2, sx - lx)
    HZ = 6.2
    box('school_light_pole', (0.12, 0.12, HZ), (lx, ly2, HZ / 2), dark, bevel=0.02)
    for k in range(3):
        a = k / 3 * 2 * math.pi
        box(f'school_light_foot{k}', (1.1, 0.1, 0.1), (lx + 0.45 * math.cos(a), ly2 + 0.45 * math.sin(a), 0.1), dark, bevel=0.02,
            rot=(0, 0, a))
    hx, hy2 = lx + 0.3 * math.cos(aim), ly2 + 0.3 * math.sin(aim)
    tilt = math.radians(32)
    box('school_softbox', (0.6, 1.4, 1.1), (hx, hy2, HZ), dark, bevel=0.08, rot=(0, tilt, aim))
    W['soft_mat'] = own_mat('school_softface', (1.0, 0.98, 0.92), 0.4, emit=1.2, emit_color=(1.0, 0.98, 0.92))
    fwd = Vector((math.cos(aim) * math.cos(tilt), math.sin(aim) * math.cos(tilt), -math.sin(tilt)))
    box('school_softface', (0.05, 1.25, 0.95), Vector((hx, hy2, HZ)) + fwd * 0.32, W['soft_mat'],
        bevel=0.02, rot=(0, tilt, aim))
    ld = bpy.data.lights.new('school_flash', 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = 0.0, (1.0, 0.98, 0.92), 1.0
    lo = bpy.data.objects.new('school_flash', ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector((hx, hy2, HZ)) + fwd * 1.0
    W['flash'] = lo
    # the photographer's camera on a tripod, pointing at the stool
    px, py = P['school-photographer']['at'][:2]
    tx, ty = px - 1.2, py + 0.2
    taim = math.atan2(sy - ty, sx - tx)
    for k in range(3):
        a = k / 3 * 2 * math.pi + 0.3
        box(f'school_tripod{k}', (0.09, 0.09, 4.2), (tx + 0.35 * math.cos(a), ty + 0.35 * math.sin(a), 1.95), dark, bevel=0.02,
            rot=(0.16 * math.sin(a), -0.16 * math.cos(a), 0))
    box('school_tripod_head', (0.3, 0.3, 0.2), (tx, ty, 4.05), dark, bevel=0.04)
    box('school_cam_body', (0.7, 0.95, 0.65), (tx, ty, 4.45), mat('school_cambody', (0.2, 0.2, 0.24), 0.4), bevel=0.1, rot=(0, 0, taim))
    cyl('school_cam_lens', 0.24, 0.5, (tx + 0.5 * math.cos(taim), ty + 0.5 * math.sin(taim), 4.45), dark, 16,
        rot=(0, math.pi / 2, taim))
    # the flash head on top: a white face that glows softly when ready, pops with photo-light, dark with flash-off
    box('school_cam_top', (0.3, 0.4, 0.18), (tx, ty, 4.85), dark, bevel=0.04, rot=(0, 0, taim))
    W['camflash_mat'] = own_mat('school_camflash', (0.9, 0.9, 0.92), 0.3, emit=0.5, emit_color=(1.0, 1.0, 0.98))
    box('school_cam_flash', (0.04, 0.34, 0.13), (tx + 0.16 * math.cos(taim), ty + 0.16 * math.sin(taim), 4.85),
        W['camflash_mat'], bevel=0.01, rot=(0, 0, taim))

    W['photo_kit'] = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before]

    # ---- back wall: bulletin board, teacher's desk, clock, cubbies with backpacks
    box('school_cork', (4.6, 0.12, 2.4), (-5.4, 6.16, 5.3), mat('school_corkm', (0.8, 0.6, 0.38), 0.9), bevel=0.04)
    box('school_cork_frame', (4.8, 0.08, 2.6), (-5.4, 6.2, 5.3), wood_d, bevel=0.03)
    for k, (x, z, w, h, r) in enumerate([(-7.0, 5.7, 1.0, 0.8, 4), (-5.8, 5.9, 0.9, 1.0, -3), (-4.5, 5.6, 1.1, 0.8, 2),
                                         (-3.6, 4.7, 0.8, 0.9, -5), (-6.4, 4.6, 1.0, 0.7, 3), (-5.0, 4.6, 0.9, 0.7, -2)]):
        box(f'school_drawing{k}', (w, 0.05, h), (x, 6.08, z), mat(f'school_paper{k}', (0.98, 0.97, 0.92), 0.8), bevel=0.01,
            rot=(0, math.radians(r), 0))
        box(f'school_drawing{k}_blob', (w * 0.5, 0.05, h * 0.45), (x, 6.05, z - 0.02), cm[(k + 2) % 6], bevel=0.08,
            rot=(0, math.radians(r), 0))
        box(f'school_pin{k}', (0.1, 0.08, 0.1), (x, 6.0, z + h / 2 - 0.08), cm[k % 6], bevel=0.04)
    # teacher's desk (grown-up height) with apple, books, a pencil cup
    TX, TY, TZ = -4.4, 4.2, 2.9
    box('school_tdesk_top', (3.8, 1.7, 0.18), (TX, TY, TZ - 0.09), wood, bevel=0.05)
    box('school_tdesk_front', (3.6, 0.12, TZ - 0.5), (TX, TY - 0.75, (TZ - 0.18) / 2 + 0.2), mat('school_tdeskf', (0.7, 0.45, 0.25), 0.6),
        bevel=0.04)
    for k, ddx in enumerate((-1.7, 1.7)):
        box(f'school_tdesk_side{k}', (0.2, 1.5, TZ - 0.18), (TX + ddx, TY, (TZ - 0.18) / 2), wood_d, bevel=0.03)
    ax, ay, az2 = places['school-apple']['at']
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(ax, ay, TZ + 0.27), segments=16, ring_count=10)
    apple = bpy.context.active_object
    apple.name = 'school_apple'
    apple.scale = (1, 1, 0.9)
    apple.data.materials.append(mat('school_applem', (0.9, 0.12, 0.12), 0.3))
    bpy.ops.object.shade_smooth()
    box('school_apple_stem', (0.05, 0.05, 0.18), (ax, ay, TZ + 0.6), wood_d, bevel=0.01)
    box('school_apple_leaf', (0.2, 0.06, 0.1), (ax + 0.1, ay, TZ + 0.62), mat('school_leaf', (0.3, 0.7, 0.25), 0.5), bevel=0.02,
        rot=(0, math.radians(-25), 0))
    for k, (c, t) in enumerate([(cm[1], 0.22), (cm[3], 0.18), (cm[0], 0.25)]):
        z = TZ + sum(x for _, x in [(cm[1], 0.22), (cm[3], 0.18), (cm[0], 0.25)][:k]) + t / 2
        box(f'school_tbook{k}', (1.1 - k * 0.08, 0.8, t), (TX - 1.0, TY + 0.1, z), c, bevel=0.03, rot=(0, 0, math.radians(8 * k - 6)))
    cyl('school_pcup', 0.2, 0.5, (TX + 0.2, TY + 0.4, TZ + 0.25), cm[5], 12)
    for k in range(3):
        box(f'school_pencil{k}', (0.06, 0.06, 0.6), (TX + 0.2 + 0.06 * (k - 1), TY + 0.4, TZ + 0.65), cm[2], bevel=0.01,
            rot=(0, math.radians(10 * (k - 1)), 0))
    box('school_tpaper', (0.9, 0.7, 0.03), (TX + 1.1, TY - 0.1, TZ + 0.02), white, bevel=0.01, rot=(0, 0, math.radians(-8)))
    # teacher's chair tucked behind
    box('school_tchair_seat', (1.4, 1.4, 0.15), (TX + 2.45, TY + 1.3, SEAT_Z - 0.07), cm[1], bevel=0.04)
    box('school_tchair_back', (1.4, 0.15, 1.6), (TX + 2.45, TY + 1.95, SEAT_Z + 0.8), cm[1], bevel=0.04)
    for ddx in (-0.55, 0.55):
        for ddy in (-0.55, 0.55):
            box(f'school_tchair_l{ddx}{ddy}', (0.14, 0.14, SEAT_Z - 0.15), (TX + 2.45 + ddx, TY + 1.3 + ddy, (SEAT_Z - 0.15) / 2), metal,
                bevel=0.02)
    # wall clock between the windows
    ckx, cky, ckz = places['school-clock']['at']
    cyl('school_clock_rim', 0.78, 0.2, (ckx, cky, ckz), red, 32, rot=(math.pi / 2, 0, 0))
    cyl('school_clock_face', 0.66, 0.06, (ckx, cky - 0.11, ckz), mat('school_clockface', (1, 1, 0.97), 0.4, emit=0.2), 32,
        rot=(math.pi / 2, 0, 0))
    for k in range(12):
        a = k / 12 * 2 * math.pi
        box(f'school_tick{k}', (0.06, 0.03, 0.14 if k % 3 else 0.2), (ckx + 0.55 * math.sin(a), cky - 0.15, ckz + 0.55 * math.cos(a)), dark,
            bevel=0, rot=(0, a, 0))
    hub = empty('school_clock_hub', (ckx, cky - 0.17, ckz))
    W['hand_h'] = empty('school_hand_h_piv', (0, 0, 0), hub)
    box('school_hand_h', (0.08, 0.03, 0.36), (0, 0, 0.16), dark, parent=W['hand_h'], bevel=0.02)
    W['hand_m'] = empty('school_hand_m_piv', (0, -0.02, 0), hub)
    box('school_hand_m', (0.06, 0.03, 0.52), (0, 0, 0.24), dark, parent=W['hand_m'], bevel=0.02)
    cyl('school_clock_pin', 0.06, 0.08, (ckx, cky - 0.2, ckz), red, 12, rot=(math.pi / 2, 0, 0))
    W['hand_h'].rotation_euler = (0, math.radians(240), 0)   # about eight o'clock
    W['hand_m'].rotation_euler = (0, math.radians(90), 0)
    # cubby shelf with backpacks under the right window
    cx0, cx1 = 2.4, 6.8
    cbz = 2.6
    cby = 5.6
    box('school_cubby_back', (cx1 - cx0, 0.1, cbz), ((cx0 + cx1) / 2, cby + 0.5, cbz / 2), wood, bevel=0.02)
    box('school_cubby_top', (cx1 - cx0 + 0.2, 1.2, 0.14), ((cx0 + cx1) / 2, cby, cbz), wood, bevel=0.03)
    box('school_cubby_mid', (cx1 - cx0, 1.1, 0.12), ((cx0 + cx1) / 2, cby, cbz / 2), wood, bevel=0.02)
    box('school_cubby_bot', (cx1 - cx0, 1.1, 0.14), ((cx0 + cx1) / 2, cby, 0.07), wood, bevel=0.02)
    for k in range(5):
        box(f'school_cubby_div{k}', (0.12, 1.1, cbz), (cx0 + k * (cx1 - cx0) / 4, cby, cbz / 2), wood, bevel=0.02)
    for k, (cell, lvl) in enumerate([(0, 1), (1, 1), (3, 1), (0, 0), (2, 0), (3, 0)]):
        x = cx0 + (cell + 0.5) * (cx1 - cx0) / 4
        z = 0.14 + lvl * cbz / 2
        c = cm[(k * 2 + 1) % 6]
        box(f'school_pack{k}', (0.8, 0.6, 0.95), (x, cby - 0.05, z + 0.48), c, bevel=0.2)
        box(f'school_packflap{k}', (0.82, 0.25, 0.4), (x, cby - 0.3, z + 0.78), mat(f'school_flap{k}', tuple(v * 0.75 for v in cols[(k * 2 + 1) % 6]), 0.6),
            bevel=0.1)
        box(f'school_pocket{k}', (0.5, 0.15, 0.3), (x, cby - 0.38, z + 0.3), cm[(k * 2 + 4) % 6], bevel=0.07)
    # a little plant and a globe on top of the cubbies
    cyl('school_pot', 0.3, 0.45, (3.0, cby, cbz + 0.3), mat('school_potm', (0.85, 0.45, 0.25), 0.7), 12)
    box('school_plant', (0.7, 0.7, 0.7), (3.0, cby, cbz + 0.85), leaves, bevel=0.25)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.45, location=(6.0, cby, cbz + 1.0), segments=20, ring_count=12)
    g = bpy.context.active_object
    g.name = 'school_globe'
    g.data.materials.append(mat('school_globem', (0.3, 0.6, 0.95), 0.35))
    bpy.ops.object.shade_smooth()
    box('school_globe_stand', (0.5, 0.5, 0.12), (6.0, cby, cbz + 0.15), wood_d, bevel=0.03)
    box('school_globe_arm', (0.06, 0.06, 0.6), (6.0, cby, cbz + 0.45), metal, bevel=0.01)

    # ---- right wall: lockers, door, bell
    lock = mat('school_locker', (0.25, 0.5, 0.92), 0.4)
    lock_d = mat('school_locker_d', (0.18, 0.38, 0.75), 0.5)
    for k in range(4):
        y = 0.9 + k * 1.3
        box(f'school_locker{k}', (1.3, 1.24, 5.6), (7.75, y, 2.8), lock, bevel=0.05)
        for v in range(4):
            box(f'school_vent{k}_{v}', (0.04, 0.7, 0.08), (7.08, y, 5.0 - v * 0.22), lock_d, bevel=0)
        box(f'school_handle{k}', (0.1, 0.12, 0.5), (7.06, y - 0.4, 3.2), metal, bevel=0.03)
        box(f'school_lockname{k}', (0.04, 0.5, 0.22), (7.08, y, 4.15), white, bevel=0.02)
    box('school_locker_top', (1.4, 5.4, 0.2), (7.75, 2.85, 5.7), lock_d, bevel=0.05)
    for k, (yy, zz, c) in enumerate([(2.0, 3.7, cm[2]), (2.35, 3.95, cm[0]), (3.5, 3.5, cm[3])]):   # stickers on Toby's locker
        box(f'school_sticker{k}', (0.04, 0.28, 0.28), (7.07, yy, zz), c, bevel=0.06, rot=(math.radians(15 * k), 0, 0))
    # door frame + door leaf on a hinge at the front side of the hole (y = -4.6), swinging into the room
    box('school_doorframe_t', (0.6, 3.0, 0.3), (8.4, -3.3, 6.35), trim, bevel=0.04)
    for k, yy in enumerate((-4.72, -1.88)):
        box(f'school_doorframe{k}', (0.6, 0.25, 6.4), (8.4, yy, 3.2), trim, bevel=0.04)
    hinge = empty('school_door_hinge', (8.35, -4.55, 0))
    dmat = mat('school_doorm', (0.95, 0.55, 0.22), 0.5)
    box('school_door', (0.18, 2.5, 6.1), (0, 1.25, 3.05), dmat, parent=hinge, bevel=0.05)
    box('school_door_win', (0.2, 1.2, 1.6), (0, 1.25, 4.6), mat('school_glass', (0.75, 0.93, 1.0), 0.1, emit=0.6), parent=hinge, bevel=0.02)
    box('school_door_knob', (0.3, 0.18, 0.18), (-0.15, 2.2, 3.0), metal, parent=hinge, bevel=0.06)
    box('school_door_knob2', (0.3, 0.18, 0.18), (0.15, 2.2, 3.0), metal, parent=hinge, bevel=0.06)
    W['door'] = hinge
    hinge.rotation_euler = (0, 0, math.radians(-105))   # open by default, flat-ish to the front wall
    # school bell: a red dome on a wall plate with a hammer under it
    bx, bby, bz = places['school-bell']['at']
    box('school_bell_plate', (0.12, 1.0, 1.2), (8.36, bby, bz), dark, bevel=0.04)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.62, location=(8.3, bby, bz + 0.15), segments=32, ring_count=16)
    dome = bpy.context.active_object
    dome.name = 'school_bell_dome'
    dome.scale = (0.7, 1, 1)
    dome.data.materials.append(red)
    bpy.ops.object.shade_smooth()
    W['bell_dome'] = dome
    cyl('school_bell_rim', 0.64, 0.06, (8.28, bby, bz + 0.15), mat('school_bellrim', (0.75, 0.12, 0.1), 0.4), 32, rot=(0, math.pi / 2, 0))
    cyl('school_bell_knob', 0.1, 0.16, (7.86, bby, bz + 0.15), metal, 12, rot=(0, math.pi / 2, 0))
    piv = empty('school_bell_piv', (7.95, bby, bz - 0.85))
    box('school_bell_arm', (0.06, 0.06, 0.4), (0, 0, 0.2), metal, parent=piv, bevel=0.01)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0, 0, 0), segments=12, ring_count=8)
    ball = bpy.context.active_object
    ball.name = 'school_bell_ball'
    ball.data.materials.append(metal)
    ball.parent = piv
    ball.location = (0, 0, 0.42)
    box('school_bell_box', (0.35, 0.45, 0.3), (8.2, bby, bz - 0.9), dark, bevel=0.05)
    W['bell_piv'] = piv

    # ---- the three kid desks with chairs (seat top SEAT_Z, desk top DESK_Z)
    deskc = mat('school_kdesk', (0.98, 0.78, 0.35), 0.45)
    chairc = [cm[0], cm[3], cm[1]]
    for i in (1, 2, 3):
        p = P[f'school-desk-{i}']
        o, yaw = p['at'], p['yaw']
        rz = math.radians(yaw)
        c = chairc[i - 1]
        box(f'school_kchair{i}_seat', (1.3, 1.3, 0.14), _yawed(o, yaw, 0, 0, SEAT_Z - 0.07), c, bevel=0.04, rot=(0, 0, rz))
        box(f'school_kchair{i}_back', (0.14, 1.3, 1.2), _yawed(o, yaw, -0.6, 0, SEAT_Z + 0.75), c, bevel=0.04, rot=(0, 0, rz))
        for f in (-0.52, 0.52):
            for r in (-0.52, 0.52):
                box(f'school_kchair{i}_l{f}{r}', (0.12, 0.12, SEAT_Z - 0.14), _yawed(o, yaw, f, r, (SEAT_Z - 0.14) / 2), metal,
                    bevel=0.02, rot=(0, 0, rz))
        # the desk stands a knee's length in front: a seated kid's legs (2 x 0.85) end before it
        DF = 2.5
        box(f'school_kdesk{i}_top', (1.2, 2.0, 0.14), _yawed(o, yaw, DF, 0, DESK_Z - 0.07), deskc, bevel=0.04, rot=(0, 0, rz))
        box(f'school_kdesk{i}_box', (1.0, 1.8, 0.45), _yawed(o, yaw, DF, 0, DESK_Z - 0.36), mat('school_kdeskb', (0.85, 0.62, 0.3), 0.55),
            bevel=0.04, rot=(0, 0, rz))
        for f in (-0.45, 0.45):
            for r in (-0.85, 0.85):
                box(f'school_kdesk{i}_l{f}{r}', (0.12, 0.12, DESK_Z - 0.5), _yawed(o, yaw, DF + f, r, (DESK_Z - 0.5) / 2), metal,
                    bevel=0.02, rot=(0, 0, rz))
        # on the desk: a notebook and a pencil (Toby's desk gets a pencil case too)
        box(f'school_knote{i}', (0.7, 0.55, 0.05), _yawed(o, yaw, DF - 0.1, -0.3, DESK_Z + 0.03), cm[(i + 3) % 6], bevel=0.01,
            rot=(0, 0, rz + 0.15))
        box(f'school_kpencil{i}', (0.06, 0.6, 0.06), _yawed(o, yaw, DF - 0.15, 0.45, DESK_Z + 0.05), cm[2], bevel=0.01,
            rot=(0, 0, rz + 0.3))
        if i == 2:
            box('school_kcase', (0.35, 0.8, 0.22), _yawed(o, yaw, DF + 0.3, 0.3, DESK_Z + 0.11), cm[4], bevel=0.08, rot=(0, 0, rz - 0.1))
    return W


BELL_RING = 1.5   # seconds the school bell rings before the hammer stops (review: a 4 s bell was the loudest thing)


def _pop(u, at, w=0.06):
    return max(0.0, 1.0 - abs(u - at) / w) if u >= at - w * 0.25 else 0.0


def animate(W, shot, u, t, actors):
    fx = _fx(shot)
    # picture-day kit: only on picture day (setfx "picture-day" / "photo-light*") or when a shot uses its places
    photo = bool(fx & {'picture-day', 'photo-light', 'photo-light-twice'}) or shot.get('cam', {}).get('on') in PHOTO_PLACES or any(
        (isinstance(a.get('at'), str) and a['at'] in PHOTO_PLACES) or (isinstance(a.get('from'), str) and a['from'] in PHOTO_PLACES)
        for a in shot.get('actors', []))
    for o in W['photo_kit']:
        o.hide_render = not photo
    # bell: the hammer rattles against the dome, the dome buzzes
    # for BELL_RING s, then the hammer rests and the dome rings out (audio.py Foley.bell: the same 1.5 s)
    if 'bell' in fx:
        k = t - shot.get('start', t - u * 2.0)
        on = k < BELL_RING
        env = (0.5 + 0.5 * min(1.0, k / 0.4)) if on else 0.0
        W['bell_piv'].rotation_euler = (math.radians(28 * env * math.sin(t * 55)), 0, 0)
        W['bell_dome'].rotation_euler = (math.radians(3 * (1.0 if on else math.exp(-(k - BELL_RING) / 0.35)) * math.sin(t * 90)), 0, 0)
    else:
        W['bell_piv'].rotation_euler = (0, 0, 0)
        W['bell_dome'].rotation_euler = (0, 0, 0)
    # projector: the screen rolls down, then glows; rolled up and hidden otherwise
    if 'projector' in fx:
        k = smooth(min(1.0, u / 0.4))
        W['screen_roll'].scale = (1, 1, max(0.02, k))
        W['screen'].hide_render = False
        glow = smooth(min(1.0, max(0.0, (u - 0.35) / 0.2)))
        _emit(W['screen_mat'], 2.2 * glow)
        _emit(W['proj_mat'], 8.0 * glow)
    else:
        W['screen_roll'].scale = (1, 1, 0.02)
        _emit(W['screen_mat'], 0.0)
        _emit(W['proj_mat'], 0.0)
    for o in W['screen_roll'].children:
        o.hide_render = 'projector' not in fx
    # the photographer's light pops at the blink (or twice: a beat before it and on it)
    at = (shot.get('blink') or {}).get('at', 0.45)
    pops = []
    if 'photo-light' in fx:
        pops = [at]
    if 'photo-light-twice' in fx:
        pops = [max(0.08, at - 0.3), at]
    p = max([_pop(u, a) for a in pops] or [0.0])
    _emit(W['soft_mat'], 1.2 + 15 * p)
    W['flash'].data.energy = 2200 * p
    # the camera's own flash head (and the photographer's hand-held camera): ready glow, pop, or switched off
    off = 'flash-off' in fx
    _emit(W['camflash_mat'], 0.0 if off else 0.5 + 30 * p)
    W['camflash_mat'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = \
        (0.18, 0.18, 0.2, 1) if off else (0.9, 0.9, 0.92, 1)
    for k in (0, 1):
        o = bpy.data.objects.get(f'prop_big-camera_{k}_2')
        if o is not None and o.active_material is not None:
            b = o.active_material.node_tree.nodes['Principled BSDF']
            b.inputs['Emission Strength'].default_value = 0.0 if off else 2.0
            b.inputs['Base Color'].default_value = (0.18, 0.18, 0.2, 1) if off else (0.98, 0.98, 1.0, 1)
    # chalk lines write themselves row by row
    rows = W['chalk_rows']
    total = sum(len(r) for r in rows)
    n = round(total * smooth(min(1.0, max(0.0, (u - 0.08) / 0.8)))) if 'chalk-write' in fx else 0
    j = 0
    for r in rows:
        for o in r:
            o.hide_render = j >= n
            j += 1
    # clock: hands race round when time flies
    if 'clock-spin' in fx:
        W['hand_m'].rotation_euler = (0, math.radians(90 + 1440 * u), 0)
        W['hand_h'].rotation_euler = (0, math.radians(240 + 120 * u), 0)
    else:
        W['hand_m'].rotation_euler = (0, math.radians(90), 0)
        W['hand_h'].rotation_euler = (0, math.radians(240), 0)
    # door: open by default; swings open in the first half, or stays shut
    if 'door-closed' in fx:
        d = 0.0
    elif 'door-open' in fx:
        d = smooth(min(1.0, u / 0.5))
    else:
        d = 1.0
    W['door'].rotation_euler = (0, 0, math.radians(-105 * d))
