"""bedroom.py — Toby's bedroom for "Every Time I BLINK" (season plan shotcraft/blink-season.json, chapters 3, 12,
13, 22, 28, 29: the longest night, the staring contest, Dad's eyelid machine, Pip on guard, age 100, the baby photo).

Back wall, left to right: a tall blue bunk bed (the lower bunk is Toby's, mattress top = seat 1.55), a window
with curtains (sky by day, deep blue with a moon and stars at night), a desk with an arched lamp under a planets
poster and a swivel chair turned to the room. Right wall: a toy shelf (blocks with the hidden gold letter, robot,
ball, the framed baby photo on top) and the door with the height marks painted on the frame. Front left: a
tall mirror on the left wall: EEVEE planar probes don't render objects in background renders here, so the "glass" is
an opening onto a mirrored pocket room behind the wall where every actor of the shot gets a mirrored twin each
frame (shared meshes, so faces and age pieces follow). A round rug in the
middle, a star nightlight by the bed, a little rocking chair by the window for when he is old.

Data: shotcraft/blink-sets/bedroom.json (places, placeZ, lowZ, world + the "night" variant, setfx).
Someone at bedroom-bed-lie with do "sleep-lean" (or setfx "lie") is laid down on his back in the lower bunk,
head on the pillow turned to the camera, the quilt flat over him; the camera target is moved to his head.
"""
import math

import bpy
from mathutils import Matrix, Vector

from kit import box, cone, cyl, lerp, mat, smooth, text  # noqa: F401  (kit is on sys.path, see kitchen.py)

OFF = (0, 0, -50)
MATTRESS = 1.55        # lower bunk quilt top = the engine's SEAT_Z
HEAD_X = -7.75         # where a lying head ends (pillow end of the lower bunk)
LIE_Y = 4.45
PILLOW = 0.3           # pillow under a lying head (squashed)
COVER_Y = (2.6, 6.0)   # the lying quilt spans the lower bunk front to back and hangs over its front edge
MIRROR_Y, MIRROR_Z = (-4.8, -1.6), (0.5, 6.9)   # the mirror opening in the left wall
MIRROR_X = -8.4        # the reflecting plane = the left wall's inner face
REFLECT = Matrix(((-1, 0, 0, 2 * MIRROR_X), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
DOOR_STRIP = (8.32, -1.85)   # the height marks: back post of the door frame


def _pl(places, k):
    p = places[k]['at']
    return Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))


def _planks():
    m = bpy.data.materials.new('bedroom_planks')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.55
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.4, 0.3, 1)
    ck = nt.nodes.new('ShaderNodeTexChecker')
    ck.inputs['Color1'].default_value = (0.86, 0.62, 0.38, 1)
    ck.inputs['Color2'].default_value = (0.78, 0.54, 0.31, 1)
    ck.inputs['Scale'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], ck.inputs['Vector'])
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    return m


def _own(name, color, rough=0.5, emit=0.0, emit_color=None):
    """A material the animation edits in place (not shared through kit's cache)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (*(emit_color or color), 1)
    b.inputs['Emission Strength'].default_value = emit
    return m


def _set(m, color=None, emit=None, emit_color=None):
    b = m.node_tree.nodes['Principled BSDF']
    if color is not None:
        b.inputs['Base Color'].default_value = (*color, 1)
    if emit is not None:
        b.inputs['Emission Strength'].default_value = emit
    if emit_color is not None:
        b.inputs['Emission Color'].default_value = (*emit_color, 1)


def _light(name, kind, loc, energy, color, size=0.3):
    bpy.ops.object.light_add(type=kind, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.energy = energy
    o.data.color = color
    o.data.shadow_soft_size = size
    return o


def _pivot(name, loc):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    return e


def _star(name, loc, r, material, rot_y=0.0):
    """A chunky 8-point star from two crossed squares, facing -y."""
    a = box(name + '_a', (r, 0.08, r), loc, material, bevel=0.06, rot=(0, math.radians(45 + rot_y), 0))
    b = box(name + '_b', (r, 0.08, r), loc, material, bevel=0.06, rot=(0, math.radians(rot_y), 0))
    return [a, b]


def build(places, bible):
    W = {'hero': bible['series']['counter']['who']}
    lc = tuple(bible['series']['letterColor'])
    trim = mat('bedroom_trim', (0.98, 0.97, 0.94), 0.6)
    wall_hi = mat('bedroom_wall', (1.0, 0.87, 0.68), 0.85)
    wall_lo = mat('bedroom_wainscot', (0.42, 0.68, 0.95), 0.75)
    wood = mat('bedroom_wood', (0.86, 0.6, 0.34), 0.55)
    wood_d = mat('bedroom_wood_d', (0.55, 0.34, 0.18), 0.6)
    white = mat('bedroom_white', (0.97, 0.97, 0.95), 0.5)
    blue = mat('bedroom_bunk', (0.24, 0.47, 0.92), 0.45)
    red = mat('bedroom_red', (0.92, 0.26, 0.22), 0.5)
    yellow = mat('bedroom_yellow', (1.0, 0.82, 0.2), 0.45)
    green = mat('bedroom_green', (0.35, 0.78, 0.4), 0.5)
    purple = mat('bedroom_purple', (0.62, 0.42, 0.9), 0.6)
    orange = mat('bedroom_orange', (1.0, 0.58, 0.18), 0.7)

    # ------------------------------------------------ room shell
    floor = box('bedroom_floor', (40, 30, 0.2), (0, 0, -0.1), _planks(), bevel=0)
    floor.data.polygons.foreach_set('use_smooth', [False] * len(floor.data.polygons))
    box('bedroom_ceiling', (17.6, 14, 0.3), (0, 0, 9.1), mat('bedroom_ceil', (0.99, 0.97, 0.93), 0.9), bevel=0)
    wx0, wx1, wz0, wz1 = 0.2, 3.2, 3.5, 7.1          # window hole in the back wall
    for nm, x0, x1, z0, z1 in (('l', -8.8, wx0, 0, 9), ('r', wx1, 8.8, 0, 9), ('b', wx0, wx1, 0, wz0), ('t', wx0, wx1, wz1, 9)):
        lo0 = z0
        if z0 < 2.4:   # two-tone: blue wainscot under a white rail, warm peach above
            box(f'bedroom_bwlo_{nm}', (x1 - x0, 0.4, min(z1, 2.4) - z0), ((x0 + x1) / 2, 6.4, (z0 + min(z1, 2.4)) / 2), wall_lo, bevel=0)
            lo0 = 2.4
        if z1 > lo0:
            box(f'bedroom_bwhi_{nm}', (x1 - x0, 0.4, z1 - lo0), ((x0 + x1) / 2, 6.4, (lo0 + z1) / 2), wall_hi, bevel=0)
    # left wall with the mirror opening
    my0, my1 = MIRROR_Y
    mz0, mz1 = MIRROR_Z

    def wall_x(nm, x, y0, y1, z0, z1, lo, hi):
        if z0 < 2.4:
            box(f'{nm}_lo', (0.4, y1 - y0, min(z1, 2.4) - z0), (x, (y0 + y1) / 2, (z0 + min(z1, 2.4)) / 2), lo, bevel=0)
        if z1 > max(z0, 2.4):
            z = max(z0, 2.4)
            box(f'{nm}_hi', (0.4, y1 - y0, z1 - z), (x, (y0 + y1) / 2, (z + z1) / 2), hi, bevel=0)
    wall_x('bedroom_lw_f', -8.6, -13.0, my0, 0, 9, wall_lo, wall_hi)
    wall_x('bedroom_lw_b', -8.6, my1, 7.0, 0, 9, wall_lo, wall_hi)
    wall_x('bedroom_lw_u', -8.6, my0, my1, 0, mz0, wall_lo, wall_hi)
    wall_x('bedroom_lw_t', -8.6, my0, my1, mz1, 9, wall_lo, wall_hi)
    d0, d1, dh = -6.0, -3.4, 7.0                      # door hole in the right wall
    for nm, y0, y1 in (('b', d1, 7.0), ('f', -13.0, d0)):   # side walls run past the set's front so oblique shots see wall, not void
        box(f'bedroom_rw_lo_{nm}', (0.4, y1 - y0, 2.4), (8.6, (y0 + y1) / 2, 1.2), wall_lo, bevel=0)
        box(f'bedroom_rw_hi_{nm}', (0.4, y1 - y0, 6.6), (8.6, (y0 + y1) / 2, 5.7), wall_hi, bevel=0)
    box('bedroom_rw_lintel', (0.4, d1 - d0, 9 - dh), (8.6, (d0 + d1) / 2, (dh + 9) / 2), wall_hi, bevel=0)
    # chair rail and skirting all round
    box('bedroom_rail_b', (17.2, 0.12, 0.18), (0, 6.17, 2.45), trim, bevel=0.03)
    box('bedroom_rail_l', (0.12, 13.0, 0.18), (-8.37, -0.3, 2.45), trim, bevel=0.03)
    box('bedroom_rail_r1', (0.12, 9.0, 0.18), (8.37, 2.5, 2.45), trim, bevel=0.03)
    box('bedroom_skirt_b', (17.2, 0.25, 0.4), (0, 6.12, 0.2), trim, bevel=0)
    box('bedroom_skirt_l', (0.25, 13.0, 0.4), (-8.32, -0.3, 0.2), trim, bevel=0)
    # little painted clouds high on the peach wall (kid's room, no text)
    cloud = mat('bedroom_cloud', (1.0, 1.0, 1.0), 0.9, emit=0.15)
    for k, (x, z, s) in enumerate([(-5.2, 8.55, 1.0), (5.5, 8.4, 0.8)]):
        for dx, dz, w in ((-0.5, 0, 0.9), (0.15, 0.2, 1.1), (0.75, 0, 0.8)):
            box(f'bedroom_cloud{k}{dx}', (w * s, 0.05, 0.6 * s), (x + dx * s, 6.18, z + dz * s), cloud, bevel=0.25)
    for k, (y, z) in enumerate([(-3.5, 8.4), (2.0, 8.6)]):
        box(f'bedroom_cloudl{k}', (0.05, 1.6, 0.55), (-8.37, y, z), cloud, bevel=0.25)

    # ------------------------------------------------ window, sky, moon, curtains
    W['sky'] = _own('bedroom_sky', (0.62, 0.86, 0.98), 0.9, emit=0.9)
    box('bedroom_skybox', (8.0, 0.2, 6.5), (1.7, 8.2, 5.3), W['sky'], bevel=0)
    W['hill'] = _own('bedroom_hill', (0.42, 0.75, 0.38), 0.9, emit=0.25)
    box('bedroom_hill', (8.0, 0.2, 2.4), (1.7, 8.0, 3.6), W['hill'], bevel=0.6)
    W['treem'] = _own('bedroom_treeout', (0.25, 0.6, 0.28), 0.8, emit=0.2)
    box('bedroom_tree', (1.6, 0.3, 1.6), (2.6, 7.7, 5.0), W['treem'], bevel=0.45)
    box('bedroom_trunk', (0.3, 0.3, 1.2), (2.6, 7.75, 4.0), W['treem'], bevel=0.05)
    moonm = mat('bedroom_moon', (1.0, 0.95, 0.72), 0.5, emit=2.2, emit_color=(1.0, 0.94, 0.7))
    W['moon'] = [cyl('bedroom_moon', 0.62, 0.1, (0.95, 7.6, 6.15), moonm, 32, rot=(math.radians(90), 0, 0))]
    shade = W['sky']   # the crescent bite takes the sky colour
    W['moon'].append(cyl('bedroom_moonbite', 0.56, 0.1, (1.25, 7.5, 6.3), shade, 32, rot=(math.radians(90), 0, 0)))
    starm = mat('bedroom_skystar', (1.0, 0.95, 0.6), 0.5, emit=3.0)
    W['skystars'] = []
    for k, (x, z) in enumerate([(2.3, 6.6), (2.8, 5.7), (0.6, 5.2), (1.8, 4.7), (0.45, 6.75), (2.95, 6.85)]):
        W['skystars'] += _star(f'bedroom_skystar{k}', (x, 7.6, z), 0.16 + 0.06 * (k % 2), starm)
    for k in ('l', 'r'):
        box(f'bedroom_reveal_{k}', (0.12, 0.6, wz1 - wz0), (wx0 if k == 'l' else wx1, 6.5, (wz0 + wz1) / 2), trim, bevel=0)
    box('bedroom_sill', (3.6, 0.7, 0.22), (1.7, 6.0, wz0 - 0.05), trim, bevel=0.05)
    box('bedroom_winhead', (3.4, 0.4, 0.2), (1.7, 6.25, wz1 + 0.05), trim, bevel=0.04)
    box('bedroom_winbar_v', (0.16, 0.25, wz1 - wz0), (1.7, 6.45, (wz0 + wz1) / 2), trim, bevel=0.03)
    box('bedroom_winbar_h', (3.0, 0.25, 0.16), (1.7, 6.45, (wz0 + wz1) / 2), trim, bevel=0.03)
    # a cactus on the sill
    cyl('bedroom_pot', 0.28, 0.4, (0.75, 5.95, wz0 + 0.26), orange, 12)
    box('bedroom_cactus', (0.3, 0.3, 0.7), (0.75, 5.95, wz0 + 0.8), green, bevel=0.12)
    # curtain rod + two curtains, each three pleats on their own pivots (curtain-wind ripples them)
    cyl('bedroom_rod', 0.07, 5.4, (1.7, 5.95, 7.6), wood_d, 10, rot=(0, math.radians(90), 0))
    for x in (-0.95, 4.35):
        cyl(f'bedroom_rodend{x}', 0.16, 0.16, (x, 5.95, 7.6), yellow, 12, rot=(0, math.radians(90), 0))
    cur = mat('bedroom_curtain', (0.98, 0.42, 0.45), 0.8)
    cur2 = mat('bedroom_curtain2', (0.9, 0.34, 0.38), 0.8)
    W['pleats'] = []
    for side, xs in (('l', (-0.75, -0.35, 0.05)), ('r', (3.35, 3.75, 4.15))):
        for j, x in enumerate(xs):
            pv = _pivot(f'bedroom_pleat_{side}{j}', (x, 5.85, 7.55))
            box(f'bedroom_pleatbox_{side}{j}', (0.44, 0.22 if j % 2 else 0.3, 4.6), (0, 0, -2.3), cur if j % 2 == 0 else cur2,
                parent=pv, bevel=0.08)
            W['pleats'].append(pv)
        box(f'bedroom_tie_{side}', (1.3, 0.38, 0.16), (xs[1], 5.7, 4.3), yellow, bevel=0.05)

    # ------------------------------------------------ the bunk bed (lower bunk = Toby's)
    bx0, bx1, by0, by1 = -8.3, -1.0, 3.0, 6.15
    bxm, bym = (bx0 + bx1) / 2, (by0 + by1) / 2
    for x in (bx0 + 0.2, bx1 - 0.2):
        for y in (by0 + 0.2, by1 - 0.2):
            box(f'bedroom_post{x}{y}', (0.42, 0.42, 8.3), (x, y, 4.15), blue, bevel=0.08)
            cyl(f'bedroom_postcap{x}{y}', 0.27, 0.22, (x, y, 8.4), yellow, 12)
    box('bedroom_lowbase', (bx1 - bx0 - 0.4, by1 - by0 - 0.3, 0.55), (bxm, bym, 0.72), blue, bevel=0.06)
    box('bedroom_mattress', (bx1 - bx0 - 0.5, by1 - by0 - 0.4, 0.5), (bxm, bym, 1.25), white, bevel=0.12)
    W['quilt_m'] = mat('bedroom_quilt', (1.0, 0.6, 0.2), 0.8)
    box('bedroom_quilt', (5.0, by1 - by0 - 0.3, 0.05), (bx1 - 2.75, bym - 0.05, MATTRESS - 0.025), W['quilt_m'], bevel=0.02)
    box('bedroom_quiltfold', (5.0, 0.15, 0.45), (bx1 - 2.75, by0 + 0.12, MATTRESS - 0.25), W['quilt_m'], bevel=0.05)
    starq = mat('bedroom_quiltstar', (1.0, 0.92, 0.35), 0.6)
    for k, x in enumerate((-5.6, -4.0, -2.4)):
        _star(f'bedroom_qstar{k}', (x, by0 + 0.02, MATTRESS - 0.25), 0.28, starq)
    W['pillow'] = box('bedroom_pillow', (1.3, 2.2, 0.5), (bx0 + 0.95, LIE_Y, MATTRESS + 0.25), white, bevel=0.22)
    # head- and foot-boards: tall at the wall end, low at the open end
    box('bedroom_headb', (0.2, by1 - by0 - 0.4, 2.0), (bx0 + 0.2, bym, 1.4), blue, bevel=0.05)
    box('bedroom_footb', (0.2, by1 - by0 - 0.4, 1.3), (bx1 - 0.2, bym, 1.05), blue, bevel=0.05)
    # upper bunk: base, mattress, purple quilt, a bear, and a front rail
    box('bedroom_upbase', (bx1 - bx0 - 0.4, by1 - by0 - 0.3, 0.4), (bxm, bym, 6.95), blue, bevel=0.06)
    box('bedroom_upmat', (bx1 - bx0 - 0.5, by1 - by0 - 0.4, 0.45), (bxm, bym, 7.37), white, bevel=0.12)
    box('bedroom_upquilt', (4.6, by1 - by0 - 0.3, 0.12), (bx1 - 2.6, bym - 0.05, 7.62), purple, bevel=0.04)
    box('bedroom_uppillow', (1.2, 2.0, 0.45), (bx0 + 1.0, bym, 7.82), white, bevel=0.2)
    box('bedroom_uprail', (bx1 - bx0 - 2.4, 0.22, 0.22), (bxm - 1.0, by0 + 0.2, 8.15), blue, bevel=0.05)
    for x in (-6.8, -5.4, -4.0):
        box(f'bedroom_uprailv{x}', (0.16, 0.16, 0.6), (x, by0 + 0.2, 7.85), blue, bevel=0.03)
    bear = mat('bedroom_bear', (0.72, 0.46, 0.25), 0.8)
    box('bedroom_bearbody', (0.8, 0.7, 0.9), (-6.4, 4.6, 8.05), bear, bevel=0.25)
    box('bedroom_bearhead', (0.7, 0.65, 0.65), (-6.4, 4.55, 8.75), bear, bevel=0.22)
    for dx in (-0.28, 0.28):
        cyl(f'bedroom_bearear{dx}', 0.15, 0.12, (-6.4 + dx, 4.55, 9.05), bear, 10, rot=(math.radians(90), 0, 0))
    # a soft warm strip light under the upper bunk keeps faces in the lower bunk readable (night too)
    bpy.ops.object.light_add(type='AREA', location=(bxm, by0 + 0.5, 6.55))
    bl = bpy.context.active_object
    bl.name = 'bedroom_bunk_light'
    bl.data.shape, bl.data.size, bl.data.size_y = 'RECTANGLE', 6.0, 1.2
    bl.data.energy, bl.data.color = 80, (1.0, 0.88, 0.7)
    # ladder on the open end of the bunk
    for y in (3.5, 5.6):
        box(f'bedroom_ladrail{y}', (0.18, 0.18, 8.0), (bx1 + 0.12, y, 4.0), blue, bevel=0.04)
    for k in range(6):
        box(f'bedroom_rung{k}', (0.14, 2.1, 0.14), (bx1 + 0.12, 4.55, 1.9 + k * 1.05), yellow, bevel=0.03)

    # nightlight: a glowing star plugged in by the bed (nightlight / night)
    W['night_m'] = _own('bedroom_nightlight', (1.0, 0.9, 0.45), 0.4, emit=0.0, emit_color=(1.0, 0.85, 0.35))
    box('bedroom_nlplug', (0.4, 0.1, 0.5), (-0.35, 6.17, 1.05), white, bevel=0.06)
    W['night_star'] = _star('bedroom_nlstar', (-0.35, 6.1, 1.05), 0.42, W['night_m'])
    W['night_light'] = _light('bedroom_nl_light', 'POINT', (-0.35, 5.6, 1.2), 0.0, (1.0, 0.82, 0.45), 0.5)

    # ------------------------------------------------ desk, lamp, chair, planets poster
    dx0, dx1, dy0, dy1, dz = 4.4, 8.35, 4.85, 6.15, 2.6
    dxm, dym = (dx0 + dx1) / 2, (dy0 + dy1) / 2
    box('bedroom_desktop', (dx1 - dx0, dy1 - dy0, 0.18), (dxm, dym, dz - 0.09), wood, bevel=0.05)
    box('bedroom_drawers', (1.3, dy1 - dy0 - 0.1, dz - 0.2), (dx1 - 0.7, dym, (dz - 0.2) / 2), mat('bedroom_drawerc', (0.35, 0.75, 0.7), 0.6), bevel=0.06)
    for k in range(3):
        box(f'bedroom_knob{k}', (0.3, 0.08, 0.1), (dx1 - 0.7, dy0 - 0.02, 0.5 + k * 0.75), yellow, bevel=0.02)
    for x in (dx0 + 0.2,):
        for y in (dy0 + 0.2, dy1 - 0.2):
            box(f'bedroom_dleg{y}', (0.2, 0.2, dz - 0.2), (x, y, (dz - 0.2) / 2), wood_d, bevel=0.03)
    # books, pencil cup
    for k, (c, h) in enumerate([((0.9, 0.3, 0.3), 0.9), ((0.3, 0.6, 0.95), 1.05), ((0.4, 0.8, 0.45), 0.8)]):
        box(f'bedroom_dbook{k}', (0.25, 0.8, h), (7.35 + k * 0.27, 5.75, dz + h / 2), mat(f'bedroom_dbookc{k}', c, 0.6), bevel=0.03)
    cyl('bedroom_pencup', 0.22, 0.5, (6.6, 5.6, dz + 0.25), red, 12)
    for k, c in enumerate([(1, 0.8, 0.2), (0.3, 0.6, 0.95), (0.35, 0.8, 0.4)]):
        box(f'bedroom_pencil{k}', (0.06, 0.06, 0.75), (6.55 + k * 0.06, 5.6 + 0.05 * k, dz + 0.65), mat(f'bedroom_pencilc{k}', c, 0.5), bevel=0.01,
            rot=(math.radians(-8 + 8 * k), math.radians(6 - 6 * k), 0))
    # the arched desk lamp: its shade sits beside the head of whoever sits at the desk
    lx, ly = 4.75, 5.55
    lampm = mat('bedroom_lamp', (0.95, 0.32, 0.3), 0.35)
    cyl('bedroom_lampbase', 0.45, 0.16, (lx, ly, dz + 0.08), lampm, 20)
    box('bedroom_lamparm1', (0.14, 0.14, 2.3), (lx, ly, dz + 1.25), lampm, bevel=0.04)
    box('bedroom_lamparm2', (0.14, 0.14, 1.4), (lx - 0.25, ly - 0.35, dz + 2.75), lampm, bevel=0.04, rot=(math.radians(-35), math.radians(-20), 0))
    cone('bedroom_lampshade', 0.6, 0.22, 0.7, (lx - 0.5, ly - 0.7, dz + 3.35), lampm, 20, rot=(math.radians(-20), math.radians(-15), 0))
    W['bulb_m'] = _own('bedroom_bulb', (1.0, 0.95, 0.8), 0.3, emit=0.0, emit_color=(1.0, 0.85, 0.5))
    cyl('bedroom_bulb', 0.3, 0.1, (lx - 0.58, ly - 0.82, dz + 3.02), W['bulb_m'], 16, rot=(math.radians(-20), math.radians(-15), 0))
    W['lamp_light'] = _light('bedroom_lamp_light', 'POINT', (lx - 0.7, ly - 1.0, dz + 2.7), 0.0, (1.0, 0.78, 0.45), 0.35)
    # swivel chair turned toward the room (seat top 1.55, back against the desk side)
    cx, cy = _pl(places, 'bedroom-desk').xy
    chm = mat('bedroom_chair', (0.98, 0.72, 0.18), 0.5)
    box('bedroom_chseat', (1.55, 1.55, 0.2), (cx, cy, 1.45), chm, bevel=0.08)
    box('bedroom_chback', (1.55, 0.22, 1.8), (cx, cy + 0.72, 1.55 + 0.95), chm, bevel=0.08)
    cyl('bedroom_chpost', 0.13, 1.1, (cx, cy, 0.8), wood_d, 10)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        box(f'bedroom_chfoot{k}', (0.9, 0.18, 0.12), (cx + 0.42 * math.cos(a), cy + 0.42 * math.sin(a), 0.18), wood_d, bevel=0.03, rot=(0, 0, a))
    # planets poster above the desk (no text)
    px, pz = 6.4, 5.8
    box('bedroom_poster', (3.3, 0.06, 2.3), (px, 6.17, pz), mat('bedroom_space', (0.1, 0.12, 0.3), 0.7, emit=0.1), bevel=0.02)
    box('bedroom_posterframe', (3.5, 0.04, 2.5), (px, 6.19, pz), white, bevel=0.02)
    cyl('bedroom_psun', 0.75, 0.05, (px - 1.55, 6.12, pz), mat('bedroom_psunc', (1.0, 0.7, 0.15), 0.5, emit=0.8), 24, rot=(math.radians(90), 0, 0))
    for k, (dx, dz, r, c) in enumerate([(-0.45, 0.3, 0.12, (0.75, 0.6, 0.5)), (-0.05, -0.35, 0.18, (0.95, 0.75, 0.4)),
                                        (0.35, 0.35, 0.2, (0.3, 0.6, 0.95)), (0.75, -0.25, 0.16, (0.9, 0.35, 0.2)),
                                        (1.2, 0.45, 0.3, (0.9, 0.72, 0.5))]):
        cyl(f'bedroom_planet{k}', r, 0.05, (px + dx, 6.12, pz + dz), mat(f'bedroom_pl{k}', c, 0.5, emit=0.3), 20, rot=(math.radians(90), 0, 0))
    box('bedroom_pring', (0.95, 0.04, 0.1), (px + 1.2, 6.11, pz + 0.45), mat('bedroom_plring', (0.95, 0.85, 0.6), 0.5, emit=0.3), bevel=0.03,
        rot=(0, math.radians(-15), 0))
    for k in range(8):
        box(f'bedroom_pdot{k}', (0.05, 0.03, 0.05), (px - 0.9 + (k * 0.37) % 2.3, 6.13, pz - 0.85 + ((k * 0.61) % 1.7)),
            mat('bedroom_pdotc', (1, 1, 1), 0.5, emit=1.0), bevel=0)

    # ------------------------------------------------ the toy shelf (letter among the blocks, baby photo on top)
    sx0, sx1, sy0, sy1 = 7.25, 8.4, -0.6, 2.8
    sxm, sym = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    shm = mat('bedroom_shelf', (0.97, 0.97, 0.95), 0.6)
    box('bedroom_shback', (0.12, sy1 - sy0, 5.3), (sx1 - 0.06, sym, 2.65), mat('bedroom_shback', (0.55, 0.85, 0.75), 0.7), bevel=0)
    for y in (sy0 + 0.08, sy1 - 0.08):
        box(f'bedroom_shside{y}', (sx1 - sx0, 0.16, 5.3), (sxm, y, 2.65), shm, bevel=0.04)
    for z in (0.1, 1.75, 3.35, 5.25):
        box(f'bedroom_shboard{z}', (sx1 - sx0, sy1 - sy0, 0.16), (sxm, sym, z), shm, bevel=0.03)
    # bottom: a red-and-yellow ball and a toy box
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.62, location=(7.6, 1.95, 0.8), segments=20, ring_count=12)
    ball = bpy.context.active_object
    ball.name = 'bedroom_ball'
    ball.data.materials.append(red)
    bpy.ops.object.shade_smooth()
    box('bedroom_ballstripe', (1.3, 1.3, 0.2), (7.6, 1.95, 0.8), yellow, bevel=0.1, rot=(math.radians(30), 0, math.radians(20)))
    box('bedroom_toybox', (1.0, 1.5, 1.0), (7.8, 0.35, 0.7), green, bevel=0.08)
    # middle: building blocks in a little tower, the gold letter standing among them, and the robot
    bcol = [(0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (1.0, 0.82, 0.2), (0.4, 0.8, 0.45), (0.85, 0.45, 0.9)]
    blocks = [(1.4, 0, 0), (1.4, 1, 1), (1.45, 2, 2), (2.45, 0, 3), (1.9, 0, 4)]
    for k, (y, lev, c) in enumerate(blocks):
        box(f'bedroom_block{k}', (0.45, 0.45, 0.45), (7.62 if k != 4 else 7.85, y, 1.83 + 0.23 + lev * 0.46),
            mat(f'bedroom_blockc{c}', bcol[c], 0.5), bevel=0.05, rot=(0, 0, math.radians(10 * (k % 3) - 10)))
    W['letter'] = text('bedroom_letter', 'U', (7.42, 2.0, 2.27), 0.75, lc, rot=(math.radians(90), 0, math.radians(-55)), extrude=0.06, emit=0.8)
    robo = mat('bedroom_robot', (0.75, 0.78, 0.85), 0.35)
    ry = 0.1
    box('bedroom_robbody', (0.6, 0.8, 0.8), (7.6, ry, 2.35), robo, bevel=0.08)
    box('bedroom_robhead', (0.55, 0.65, 0.55), (7.6, ry, 3.05), robo, bevel=0.08)
    for dy in (-0.15, 0.15):
        box(f'bedroom_robeye{dy}', (0.05, 0.12, 0.12), (7.32, ry + dy, 3.1), mat('bedroom_robeyec', (0.3, 0.9, 1.0), 0.3, emit=2.0), bevel=0.02)
    box('bedroom_robant', (0.06, 0.06, 0.35), (7.6, ry, 3.45), robo, bevel=0.01)
    cyl('bedroom_robantb', 0.09, 0.1, (7.6, ry, 3.65), red, 10)
    # upper: books and a green dinosaur toy
    for k, c in enumerate([(0.9, 0.3, 0.3), (0.3, 0.6, 0.95), (1, 0.8, 0.25), (0.6, 0.4, 0.85), (0.35, 0.75, 0.45)]):
        box(f'bedroom_book{k}', (0.85, 0.22, 0.95 - 0.08 * (k % 3)), (7.8, -0.25 + k * 0.25, 3.43 + (0.95 - 0.08 * (k % 3)) / 2),
            mat(f'bedroom_bookc{k}', c, 0.6), bevel=0.03)
    dino = mat('bedroom_dino', (0.35, 0.78, 0.35), 0.6)
    box('bedroom_dinobody', (0.6, 1.0, 0.6), (7.7, 1.9, 3.75), dino, bevel=0.15)
    box('bedroom_dinoneck', (0.3, 0.3, 0.7), (7.7, 1.45, 4.2), dino, bevel=0.1)
    box('bedroom_dinohead', (0.4, 0.55, 0.35), (7.7, 1.3, 4.55), dino, bevel=0.1)
    box('bedroom_dinotail', (0.25, 0.7, 0.25), (7.7, 2.5, 3.6), dino, bevel=0.08, rot=(math.radians(-20), 0, 0))
    # top: the framed baby photo (chapter 29) and a little plant
    ph = Vector((7.65, 1.35, 5.33))
    rz = math.radians(-50)
    fwd = Vector((math.sin(rz), -math.cos(rz), 0))     # the photo faces the front-left of the room
    side = Vector((math.cos(rz), math.sin(rz), 0))
    W['photo_m'] = _own('bedroom_photoframe', (1.0, 0.78, 0.25), 0.35, emit=0.0, emit_color=(1.0, 0.85, 0.3))
    W['photo'] = [box('bedroom_photoframe', (1.5, 0.16, 1.8), ph + Vector((0, 0, 0.9)), W['photo_m'], bevel=0.06, rot=(math.radians(-6), 0, rz))]
    pin = mat('bedroom_photobg', (0.68, 0.86, 1.0), 0.7, emit=0.25)
    W['photo'].append(box('bedroom_photobg', (1.2, 0.04, 1.5), ph + Vector((0, 0, 0.9)) + fwd * 0.08, pin, bevel=0.01, rot=(math.radians(-6), 0, rz)))
    skin = mat('bedroom_babyskin', (1.0, 0.82, 0.66), 0.6)
    c = ph + Vector((0, 0, 1.05)) + fwd * 0.12
    W['photo'].append(box('bedroom_babyhead', (0.7, 0.08, 0.62), c, skin, bevel=0.18, rot=(0, 0, rz)))
    W['photo'].append(box('bedroom_babytuft', (0.16, 0.06, 0.16), c + Vector((0, 0, 0.36)), mat('bedroom_babyhair', (0.08, 0.06, 0.05), 0.7), bevel=0.05, rot=(0, math.radians(30), rz)))
    ink = mat('bedroom_babyink', (0.1, 0.08, 0.1), 0.5)
    for d in (-0.15, 0.15):
        W['photo'].append(box(f'bedroom_babyeye{d}', (0.08, 0.04, 0.08), c + side * d + fwd * 0.04 + Vector((0, 0, 0.05)), ink, bevel=0.02, rot=(0, 0, rz)))
    W['photo'].append(box('bedroom_babysmile', (0.22, 0.04, 0.05), c + fwd * 0.04 + Vector((0, 0, -0.14)), ink, bevel=0.02, rot=(0, 0, rz)))
    W['photo'].append(box('bedroom_babywrap', (0.95, 0.06, 0.4), c + fwd * 0.02 + Vector((0, 0, -0.5)), mat('bedroom_babyblanket', (0.98, 0.62, 0.75), 0.7), bevel=0.15, rot=(0, 0, rz)))
    cyl('bedroom_plantpot', 0.3, 0.45, (7.75, -0.05, 5.55), orange, 12)
    for k in range(3):
        box(f'bedroom_leaf{k}', (0.18, 0.5, 0.7), (7.75, -0.05, 6.0), green, bevel=0.08, rot=(math.radians(-25 + 25 * k), 0, 0))

    # ------------------------------------------------ door with the height marks
    door = mat('bedroom_door', (0.95, 0.55, 0.3), 0.55)
    box('bedroom_doorpanel', (0.15, d1 - d0 - 0.1, dh - 0.05), (8.55, (d0 + d1) / 2, dh / 2), door, bevel=0.05)
    for z in (1.8, 4.9):
        box(f'bedroom_doorinset{z}', (0.06, d1 - d0 - 0.8, 2.2), (8.45, (d0 + d1) / 2, z), mat('bedroom_door2', (0.88, 0.47, 0.25), 0.55), bevel=0.04)
    cyl('bedroom_doorknob', 0.17, 0.25, (8.35, d0 + 0.45, 3.3), yellow, 12, rot=(0, math.radians(90), 0))
    for y in (d0 - 0.25, d1 + 0.25):
        box(f'bedroom_doorpost{y}', (0.3, 0.5, dh + 0.25), (8.3, y, (dh + 0.25) / 2), trim, bevel=0.04)
    box('bedroom_doorhead', (0.3, d1 - d0 + 1.0, 0.4), (8.3, (d0 + d1) / 2, dh + 0.2), trim, bevel=0.04)
    # growth marks on the wall right beside the back post: a line and a coloured tag per birthday (3, 5, 7, 9)
    W['strip'] = box('bedroom_strip', (0.04, 1.0, 5.2), (DOOR_STRIP[0] + 0.05, DOOR_STRIP[1] - 0.25, 2.75),
                     mat('bedroom_stripc', (1.0, 0.97, 0.88), 0.8), bevel=0.02)
    cm_unit = 5.2 / 150.8
    marks = [(3, 95, (0.95, 0.3, 0.3)), (5, 110, (0.3, 0.6, 0.95)), (7, 122, (0.4, 0.8, 0.45)), (9, 132, (1.0, 0.7, 0.15))]
    for age, cm, col in marks:
        z = cm * cm_unit
        box(f'bedroom_mark{age}', (0.05, 0.9, 0.07), (DOOR_STRIP[0], DOOR_STRIP[1] - 0.25, z), mat('bedroom_markink', (0.2, 0.2, 0.3), 0.6), bevel=0)
        box(f'bedroom_tag{age}', (0.05, 0.42, 0.32), (DOOR_STRIP[0] - 0.01, DOOR_STRIP[1] - 0.6, z + 0.2), mat(f'bedroom_tag{age}', col, 0.5), bevel=0.03)
        text(f'bedroom_tagn{age}', str(age), (DOOR_STRIP[0] - 0.05, DOOR_STRIP[1] - 0.6, z + 0.2), 0.24, (1, 1, 1),
             rot=(math.radians(90), 0, math.radians(-90)), extrude=0.005)
    W['newmark'] = box('bedroom_newmark', (0.06, 1.0, 0.09), OFF, mat('bedroom_newmarkc', (0.9, 0.12, 0.15), 0.5, emit=0.6), bevel=0)

    # ------------------------------------------------ the mirror on the left wall and the mirrored pocket room behind it
    frame = mat('bedroom_mirrorframe', (0.62, 0.4, 0.9), 0.45)
    fy, fz = (my0 + my1) / 2, (mz0 + mz1) / 2
    for k, (y, z, sy, sz) in enumerate([(my0 - 0.17, fz, 0.34, mz1 - mz0 + 0.68), (my1 + 0.17, fz, 0.34, mz1 - mz0 + 0.68),
                                        (fy, mz0 - 0.17, my1 - my0 + 0.68, 0.34), (fy, mz1 + 0.17, my1 - my0 + 0.68, 0.34)]):
        box(f'bedroom_mirrorframe{k}', (0.35, sy, sz), (MIRROR_X + 0.12, y, z), frame, bevel=0.08)
    cyl('bedroom_mirrortop', 0.34, 0.3, (MIRROR_X + 0.15, fy, mz1 + 0.6), yellow, 16, rot=(0, math.radians(90), 0))
    shine = mat('bedroom_mirrorshine', (0.9, 0.97, 1.0), 0.2, emit=1.2)
    for k, (dy, dz, ln) in enumerate([(1.05, 2.3, 1.1), (0.75, 2.6, 0.6), (0.9, -1.9, 1.1), (-1.0, -2.4, 0.7)]):
        box(f'bedroom_mirrorshine{k}', (0.02, 0.09, ln), (MIRROR_X + 0.02, fy + dy, fz + dz), shine, bevel=0, rot=(math.radians(-40), 0, 0))
    # the pocket: the room mirrored in x about the wall plane (floor continues, walls, ceiling, rug, door and shelf)
    def mx(x):
        return 2 * MIRROR_X - x
    vx0, vx1 = mx(8.4), MIRROR_X - 0.2
    box('bedroom_v_floor', (8, 30, 0.2), (-24, 0, -0.1), floor.data.materials[0], bevel=0)
    for nm, y0, y1 in (('b', 6.2, 6.6),):
        box(f'bedroom_v_wall{nm}_lo', (vx1 - vx0, y1 - y0, 2.4), ((vx0 + vx1) / 2, (y0 + y1) / 2, 1.2), wall_lo, bevel=0)
        box(f'bedroom_v_wall{nm}_hi', (vx1 - vx0, y1 - y0, 6.6), ((vx0 + vx1) / 2, (y0 + y1) / 2, 5.7), wall_hi, bevel=0)
    box('bedroom_v_far_lo', (0.4, 14, 2.4), (vx0 - 0.2, 0, 1.2), wall_lo, bevel=0)
    box('bedroom_v_far_hi', (0.4, 14, 6.6), (vx0 - 0.2, 0, 5.7), wall_hi, bevel=0)
    box('bedroom_v_ceiling', (vx1 - vx0, 14, 0.3), ((vx0 + vx1) / 2, 0, 9.1), mat('bedroom_ceil', (0.99, 0.97, 0.93), 0.9), bevel=0)
    box('bedroom_v_door', (0.15, 2.5, 6.9), (vx0 + 0.05, -4.7, 3.45), mat('bedroom_door', (0.95, 0.55, 0.3), 0.55), bevel=0.05)
    box('bedroom_v_shelf', (1.15, 3.4, 5.3), (mx(7.82), 1.1, 2.65), mat('bedroom_shelf', (0.97, 0.97, 0.95), 0.6), bevel=0.04)
    box('bedroom_v_desk', (3.95, 1.3, 0.18), (mx(6.37), 5.5, 2.5), wood, bevel=0.05)
    box('bedroom_v_bunk', (7.3, 3.15, 0.5), (mx(-4.65), 4.6, 1.25), mat('bedroom_quilt', (1.0, 0.6, 0.2), 0.8), bevel=0.1)
    for k, x in enumerate((-8.1, -1.2)):
        box(f'bedroom_v_post{k}', (0.42, 0.42, 8.3), (mx(x), 3.2, 4.15), blue, bevel=0.08)
    for r, c, z in ((4.0, (0.35, 0.62, 0.95), 0.02), (3.2, (0.98, 0.95, 0.85), 0.025), (2.4, (1.0, 0.68, 0.3), 0.03)):
        cyl(f'bedroom_v_rug{r}', r, 0.04 + z, (mx(0.3), 0.2, z), mat(f'bedroom_v_rugc{r}', c, 0.9), 48)
    bpy.ops.object.light_add(type='AREA', location=(-17, -3, 8.6))
    pl = bpy.context.active_object
    pl.name = 'bedroom_v_light'
    pl.data.size, pl.data.energy, pl.data.color = 12, 1400, (1.0, 0.97, 0.93)
    W['twins'] = {}
    # close the pocket off from the open front of the set: an unlit panel the colour of the world background
    W['void'] = _own('bedroom_void', (0, 0, 0), 1.0, emit=1.0, emit_color=(0.55, 0.52, 0.48))
    W['void'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
    box('bedroom_v_front', (19, 0.2, 14), (-18.4, -13.15, 5.0), W['void'], bevel=0)

    # ------------------------------------------------ the rug, the rocking chair
    cyl('bedroom_rug', 4.0, 0.04, (0.3, 0.2, 0.02), mat('bedroom_rug', (0.35, 0.62, 0.95), 0.9), 48)
    cyl('bedroom_rug2', 3.2, 0.05, (0.3, 0.2, 0.025), mat('bedroom_rug2', (0.98, 0.95, 0.85), 0.9), 48)
    cyl('bedroom_rug3', 2.4, 0.06, (0.3, 0.2, 0.03), mat('bedroom_rug3', (1.0, 0.68, 0.3), 0.9), 48)
    rp = _pl(places, 'bedroom-rocker')
    ryaw = math.radians(places['bedroom-rocker']['yaw'])
    R = Matrix.Rotation(ryaw, 3, 'Z')            # local +x = where the sitter faces

    def rk(v):
        return rp + R @ Vector(v)
    before = set(bpy.data.objects.keys())
    rkm = mat('bedroom_rocker', (0.62, 0.38, 0.2), 0.55)
    box('bedroom_rkseat', (1.6, 1.6, 0.2), rk((0, 0, 1.45)), rkm, bevel=0.06, rot=(0, 0, ryaw))
    box('bedroom_rkcush', (1.4, 1.4, 0.06), rk((0, 0, 1.53)), mat('bedroom_rkcushc', (0.35, 0.7, 0.45), 0.8), bevel=0.03, rot=(0, 0, ryaw))
    box('bedroom_rkback', (0.2, 1.6, 2.3), rk((-0.82, 0, 2.75)), rkm, bevel=0.06, rot=(0, math.radians(-10), ryaw))
    for k in range(3):
        box(f'bedroom_rkslat{k}', (0.06, 0.2, 1.6), rk((-0.7, -0.5 + k * 0.5, 2.7)), mat('bedroom_rkslatc', (0.75, 0.5, 0.28), 0.55), bevel=0.02, rot=(0, math.radians(-10), ryaw))
    for sgn in (-1, 1):
        for dx in (-0.62, 0.62):
            box(f'bedroom_rkleg{sgn}{dx}', (0.18, 0.18, 1.15), rk((dx, sgn * 0.68, 0.82)), rkm, bevel=0.03, rot=(0, 0, ryaw))
        box(f'bedroom_rkrocker{sgn}', (2.3, 0.18, 0.22), rk((0, sgn * 0.68, 0.18)), rkm, bevel=0.1, rot=(0, 0, ryaw))
        box(f'bedroom_rkarm{sgn}', (1.5, 0.2, 0.15), rk((0, sgn * 0.75, 2.35)), rkm, bevel=0.05, rot=(0, 0, ryaw))
    W['knit'] = box('bedroom_rkblanket', (0.7, 1.5, 1.0), rk((-0.6, 0, 2.3)), mat('bedroom_knitc', (0.92, 0.45, 0.55), 0.9), bevel=0.15, rot=(0, math.radians(-10), ryaw))
    W['rocker'] = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before]

    # ------------------------------------------------ lying in bed: the quilt that covers him, and the moth
    W['cover'] = box('bedroom_cover', (1, 1, 1), OFF, W['quilt_m'], bevel=0.3)   # soft rounded edges (scaled per sleeper)
    W['cover'].modifiers['bevel'].segments = 5
    for f in W['cover'].data.polygons:
        f.use_smooth = True
    W['cover_stars'] = _star('bedroom_coverstar', OFF, 0.35, starq)
    mothm = mat('bedroom_moth', (0.78, 0.72, 0.62), 0.8, emit=0.15)
    W['moth'] = box('bedroom_moth', (0.12, 0.12, 0.3), OFF, mothm, bevel=0.04)
    W['wings'] = [box(f'bedroom_wing{k}', (0.05, 0.36, 0.28), (0, 0.2 * k, 0), mothm, parent=W['moth'], bevel=0.04) for k in (-1, 1)]
    W['places'] = {k: _pl(places, k) for k in places if k.startswith('bedroom-')}
    return W


def _fx(shot):
    f = shot.get('setfx') or []
    return {f} if isinstance(f, str) else set(f)


def _is_night():
    w = bpy.context.scene.world
    try:
        return w.node_tree.nodes['Background'].inputs['Strength'].default_value < 0.4
    except Exception:   # noqa: BLE001
        return False


def _lay_down(W, aid, a):
    """Lay the actor on his back in the lower bunk, head on the pillow turned to the camera, the quilt flat over
    him up to the collar. (On his side a block body is 4 units tall and the quilt over it stood like a plank,
    review ch3 18/12.) The arms are tucked under the quilt (hidden: shoulder to shoulder he is wider than the bunk)."""
    root = bpy.data.objects.get(f'{aid}_root')
    if root is None:
        return
    s = a[1]
    length = 5.35 * s
    fx = HEAD_X + length
    # back on the mattress, head end raised by the pillow: local x (face) -> up, local z (head) -> -x, tilted
    rise = PILLOW + 0.625 * s - 0.5 * s            # head centre over the body line at the pillow
    tilt = math.atan2(rise, 4.0 * s)
    M = Matrix.Rotation(tilt, 3, 'Y') @ Matrix(((0, 0, -1), (0, 1, 0), (1, 0, 0)))
    root.rotation_euler = M.to_euler()
    root.location = (fx, LIE_Y, MATTRESS + 0.5 * s)
    o = bpy.data.objects.get(f'{aid}_hips')
    if o is not None:
        o.rotation_euler = (0, 0, 0)
    for side in ('l', 'r'):
        leg = bpy.data.objects.get(f'{aid}_hip_{side}')
        if leg is not None:
            leg.rotation_euler = (0, 0, 0)
        arm = bpy.data.objects.get(f'{aid}_sh_{side}')
        if arm is not None:
            for c in _descendants(arm):
                c.hide_render = True
    neck = bpy.data.objects.get(f'{aid}_neck')
    if neck is not None:
        neck.rotation_euler = (0, math.radians(-4), math.radians(-90))   # face turned to the open side (-y)
    bpy.context.view_layer.update()
    head = bpy.data.objects[f'{aid}_head'].matrix_world.translation.copy()
    # a thin pillow under the back of the head
    top = max(MATTRESS + 0.15, head.z - 0.625 * s)
    W['pillow'].scale = (1, 1, (top - MATTRESS) / 0.5)
    W['pillow'].location.z = (MATTRESS + top) / 2
    # the quilt lies flat over him from the feet to the collar, bunk wide, rounded edges
    x0, x1 = fx + 0.3, fx - 3.85 * s
    thick = 1.0 * s + 0.35
    W['cover'].rotation_euler = (0, tilt, 0)
    xc, rise_at = (x0 + x1) / 2, lambda x: (fx - x) * math.tan(tilt)   # the body line climbs toward the pillow
    W['cover'].location = (xc, (COVER_Y[0] + COVER_Y[1]) / 2, MATTRESS + thick / 2 + rise_at(xc))
    W['cover'].scale = (abs(x0 - x1), COVER_Y[1] - COVER_Y[0], thick)
    for j, st in enumerate(W['cover_stars']):   # the quilt's star on its front, under his hip
        st.location = (fx - 2.0 * s, COVER_Y[0] - 0.05, MATTRESS + thick * 0.55 + rise_at(fx - 2.0 * s))
    # the camera follows his face: base just behind the head, "head" a little above it
    a[0] = Vector((head.x + 1.1 * s, head.y, 0.0))
    a[2] = Vector((head.x, head.y, head.z + 0.8 * s))
    a[3] = MATTRESS


def _descendants(o):
    out = [o]
    for c in o.children:
        out += _descendants(c)
    return out


def _reflect(W, actors):
    """Mirrored twins behind the mirror opening: one copy per object of every actor in the shot, posed as the
    mirror image of the original (they share mesh data, so face decals and materials follow)."""
    used = set()
    bpy.context.view_layer.update()
    for aid in actors:
        root = bpy.data.objects.get(f'{aid}_root')
        if root is None:
            continue
        for o in _descendants(root):
            tw = W['twins'].get(o.name)
            if tw is None:
                tw = o.copy()
                tw.name = 'bedroom_twin_' + o.name
                tw.parent = None
                for c in o.users_collection[:1]:
                    c.objects.link(tw)
                W['twins'][o.name] = tw
            tw.matrix_world = REFLECT @ o.matrix_world
            tw.hide_render = o.hide_render
            used.add(o.name)
    for k, tw in W['twins'].items():
        if k not in used:
            tw.hide_render = True


def animate(W, shot, u, t, actors):
    fx = _fx(shot)
    night = _is_night()
    P = W['places']
    # lying in the lower bunk
    W['cover'].location = OFF
    for st in W['cover_stars']:
        st.location = OFF
    W['pillow'].scale = (1, 1, 1)
    W['pillow'].location.z = MATTRESS + 0.25
    lie = P.get('bedroom-bed-lie')
    for aid, a in actors.items():
        near = lie is not None and (a[0].xy - lie.xy).length < 0.6
        if near and (a[4] in ('sleep-lean', 'lie', 'sleep', 'stand') or 'lie' in fx):
            _lay_down(W, aid, a)
            break
    # the rocking chair only comes out when someone sits in it (or setfx rocker): it would block other angles
    rk = P.get('bedroom-rocker')
    show_rk = 'rocker' in fx or any((a[0].xy - rk.xy).length < 0.8 for a in actors.values())
    for o in W['rocker']:
        o.hide_render = not show_rk
    # window: day sky, or a deep blue night with the moon and stars
    dark = night or 'moon' in fx
    _set(W['sky'], (0.05, 0.08, 0.26) if dark else (0.62, 0.86, 0.98), emit=0.7 if dark else 0.9)
    _set(W['hill'], (0.06, 0.12, 0.2) if dark else (0.42, 0.75, 0.38), emit=0.2 if dark else 0.25)
    _set(W['treem'], (0.04, 0.1, 0.12) if dark else (0.25, 0.6, 0.28), emit=0.2)
    for o in W['moon'] + W['skystars']:
        o.hide_render = not dark
    tw = 1.0 + 0.25 * math.sin(t * 5)
    for j, o in enumerate(W['skystars']):
        o.scale = (tw if j % 4 < 2 else 2 - tw,) * 3
    # desk lamp
    on = 'lamp-on' in fx or 'lamp-flicker' in fx
    k = 1.0
    if 'lamp-flicker' in fx:
        k = 0.55 + 0.45 * (math.sin(t * 23) * math.sin(t * 7.3) > -0.2)
    W['lamp_light'].data.energy = (420 if night else 160) * k if on else 0.0
    _set(W['bulb_m'], emit=6.0 * k if on else 0.0)
    # nightlight: on with setfx, and always in the night variant
    nl = 'nightlight' in fx or night
    W['night_light'].data.energy = (130 + 15 * math.sin(t * 2)) if nl else 0.0
    _set(W['night_m'], emit=3.5 if nl else 0.0)
    # curtains
    for j, pv in enumerate(W['pleats']):
        if 'curtain-wind' in fx:
            a = 0.16 + 0.1 * math.sin(t * 3.1 + j * 0.9) + 0.05 * math.sin(t * 7.7 + j * 2.1)
            pv.rotation_euler = (-a, 0.05 * math.sin(t * 2.3 + j), 0)
        else:
            pv.rotation_euler = (0, 0, 0)
    # the baby photo glows and pulses (chapter 29)
    if 'photo-glow' in fx:
        g = 1.5 + 1.2 * (0.5 + 0.5 * math.sin(t * 6))
        _set(W['photo_m'], emit=g)
    else:
        _set(W['photo_m'], emit=0.0)
    # a fresh pencil mark at the hero's head on the door strip, drawn across through the shot
    hero = W['hero']
    if 'door-mark' in fx and hero in actors:
        s = actors[hero][1]
        top = actors[hero][2].z + 0.62 * s
        w = smooth(min(1.0, u / 0.6))
        W['newmark'].location = (DOOR_STRIP[0] - 0.02, DOOR_STRIP[1] - 0.25 + 0.5 * (1 - w), top)
        W['newmark'].scale = (1, max(0.02, w * 1.3), 1)
    else:
        W['newmark'].location = OFF
    _reflect(W, actors)
    try:
        bg = bpy.context.scene.world.node_tree.nodes['Background']
        c, k = bg.inputs['Color'].default_value, bg.inputs['Strength'].default_value
        _set(W['void'], emit_color=(c[0] * k, c[1] * k, c[2] * k))
    except Exception:   # noqa: BLE001
        pass
    # the moth: circles the lamp, then dives at the hero's eyes in the second half
    if 'moth' in fx:
        lamp = Vector((4.1, 4.7, 5.6))
        circ = lamp + Vector((0.9 * math.cos(t * 4.0), 0.7 * math.sin(t * 4.0) - 0.4, 0.35 * math.sin(t * 6.0)))
        if hero in actors:
            h = actors[hero][2]
            s = actors[hero][1]
            eye = Vector((h.x, h.y - 0.9 * s, h.z + 0.1 * s)) + Vector((0.25 * math.sin(t * 9), 0, 0.2 * math.sin(t * 7)))
            p = circ.lerp(eye, smooth((u - 0.45) / 0.45))
        else:
            p = circ
        W['moth'].location = p
        W['moth'].scale = (1.3,) * 3
        W['moth'].rotation_euler = (0, 0, t * 2)
        flap = math.radians(60 * math.sin(t * 40))
        for k2, wg in zip((-1, 1), W['wings']):
            wg.rotation_euler = (k2 * flap, 0, 0)
    else:
        W['moth'].location = OFF
