"""action3d.py — the owner's 3D toon character doing each habit action in Blender
(bike, swim, squat, eat, plank), rendered as looping RGBA sprite frames that
actions.py composites over the 2D backgrounds and lighting.

Run inside Blender:
    blender -b --factory-startup --python tools/comic-history/action3d.py -- OUT_DIR \
        [--sets bike-tired,bike-steady,...,plank-strong] [--frames 24] [--samples 4] [--skip-existing]
Each set lives in OUT_DIR/<action>/<mood>/ as 0000.png.. and meta.json.
The character follows the owner's sheet: brown hair, red headband, cream
T-shirt, navy shorts, white socks, orange trainers. The sprites use a fixed
orthographic camera whose world (0,0) maps to canvas (540, 1411) at 700 px per
unit (1080x1920), matching actions.py's background layout.
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'out/action3d'
opt = {argv[i][2:]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith('--')}
FRAMES = int(opt.get('frames', 24))
SAMPLES = int(opt.get('samples', 4))
ALL_SETS = [f'{a}-{m}' for a in ('bike', 'swim', 'squat', 'eat', 'plank') for m in ('tired', 'steady', 'strong')]
SETS = opt.get('sets', ','.join(ALL_SETS)).split(',')

P = dict(head=0.078, neck=0.035, torso=0.29, thigh=0.25, shin=0.24, foot=0.12, heel=0.03, uarm=0.17, farm=0.16)
OUTLINE = 0.0065
MOODS = {
    'bike': {'tired': 58, 'steady': 52, 'strong': 46},
    'squat_lean': {'tired': 16, 'steady': 10, 'strong': 7},
    'squat_base': {'tired': 0.75, 'steady': 0.9, 'strong': 1.0},
    'eat_lean': {'tired': 7, 'steady': 4, 'strong': 0},
    'swim_body': {'tired': -3, 'steady': -7, 'strong': -10},
    'swim_head': {'tired': -26, 'steady': -21, 'strong': -17},
    'plank_head': {'tired': -50, 'steady': -54, 'strong': -58},
}

# ---- scene ----
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = SAMPLES
for attr, val in (('use_soft_shadows', True), ('shadow_cube_size', '1024'), ('shadow_cascade_size', '2048')):
    if hasattr(sc.eevee, attr):
        setattr(sc.eevee, attr, val)
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
world = bpy.data.worlds.new('w')
sc.world = world
world.color = (0.16, 0.16, 0.2)


def lin(c):
    return tuple(((v / 255.0) ** 2.2) for v in c) + (1.0,)


_mats = {}


def toon(name, rgb, shade=0.64):
    key = (name, rgb, shade)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (shade, shade, shade, 1)
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mul = nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = 1.0
    mul.inputs['Color1'].default_value = lin(rgb)
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(dif.outputs['BSDF'], s2r.inputs['Shader'])
    nt.links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mul.inputs['Color2'])
    nt.links.new(mul.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    _mats[key] = m
    return m


def flat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = lin(rgb)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


INK = flat('ink', (24, 20, 26))
INK.use_backface_culling = True

SKIN, SKIN_D = (246, 200, 165), (238, 186, 150)
HAIR, BAND = (52, 38, 32), (222, 78, 62)
SHIRT, SHORTS = (244, 234, 214), (36, 46, 78)
SOCK, SHOE, SOLE = (250, 250, 248), (240, 108, 46), (250, 248, 244)
FRAME_C = (34, 162, 176)
DARK = (40, 42, 56)
METAL = (202, 206, 218)
WOOD = (166, 112, 70)
WOOD_D = (128, 84, 54)
GREEN = [(74, 172, 78), (44, 140, 66), (168, 210, 84)]
WARM = [(250, 158, 56), (238, 88, 76), (250, 200, 80)]


def finish(ob, rgb, outline=True, smooth=True, sub=1, shade=0.64):
    m = toon(ob.name + '-m', rgb, shade)
    if (rgb in (HAIR, BAND) or ob.parent is not None and ob.parent.name == 'head') and hasattr(m, 'shadow_method'):
        m.shadow_method = 'NONE'
    ob.data.materials.append(m)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if sub:
        md = ob.modifiers.new('sub', 'SUBSURF')
        md.levels = md.render_levels = sub
    if outline:
        ob.data.materials.append(INK)
        md = ob.modifiers.new('outline', 'SOLIDIFY')
        md.thickness = OUTLINE
        md.offset = 1.0
        md.use_flip_normals = True
        md.use_rim = False
        md.material_offset = 1
    return ob


def empty(name, parent=None, loc=(0, 0, 0), coll=None):
    e = bpy.data.objects.new(name, None)
    (coll or sc.collection).objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_mode = 'XYZ'
    return e


def mesh_obj(name, bm, parent, loc=(0, 0, 0), coll=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    (coll or sc.collection).objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def capsule(name, parent, r0, r1, length, loc=(0, 0, 0), sx=1.0, sy=1.0, seg=20, coll=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0:
            r = r1
            v.co = Vector((x * r * sx, y * r * sy, z * r - length))
        else:
            r = r0
            v.co = Vector((x * r * sx, y * r * sy, z * r))
    return mesh_obj(name, bm, parent, loc, coll)


def ball(name, parent, r, loc=(0, 0, 0), scale=(1, 1, 1), seg=20, coll=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return mesh_obj(name, bm, parent, loc, coll)


def box(name, parent, size, loc=(0, 0, 0), coll=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    return mesh_obj(name, bm, parent, loc, coll)


def torus(name, parent, R, r, loc, rot=(0, 0, 0), sz=1.0, coll=None):
    bm = bmesh.new()
    seg, sides = 40, 10
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c = Vector((R * math.cos(a), R * math.sin(a), 0))
        n = Vector((math.cos(a), math.sin(a), 0))
        rings.append([bm.verts.new(c + n * (r * math.cos(2 * math.pi * k / sides)) +
                                   Vector((0, 0, r * sz * math.sin(2 * math.pi * k / sides)))) for k in range(sides)])
    for i in range(seg):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[(i + 1) % seg][(k + 1) % sides], rings[(i + 1) % seg][k]))
    ob = mesh_obj(name, bm, parent, loc, coll)
    ob.rotation_euler = rot
    return ob


def rod(name, parent, a, b, r, rgb, outline=True, sub=1, coll=None):
    """A capsule tube from a to b (local to parent)."""
    d = Vector(b) - Vector(a)
    L = d.length
    ob = capsule(name, parent, r, r, L, (0, 0, 0), seg=12, coll=coll)
    ob.location = Vector(a)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(d.normalized())
    finish(ob, rgb, outline=outline, sub=sub)
    return ob


# ---- the character rig (same design as walker3d.py) ----
root = empty('root')
hip = empty('hip', root)
finish(box('shorts', hip, (0.17, 0.205, 0.11), (0.0, 0, 0.0)), SHORTS, sub=2)
torso_j = empty('torso', hip, (0, 0, 0.02))
finish(box('shirt', torso_j, (0.165, 0.215, 0.32), (0.004, 0, 0.13)), SHIRT, sub=2)
finish(capsule('neck', torso_j, 0.032, 0.032, 0.04, (0.012, 0, 0.315)), SKIN, sub=0)
head_j = empty('head', torso_j, (0.012, 0, 0.29))
R = 0.112
H0 = Vector((0.02, 0, 0.13))
finish(ball('skull', head_j, R, H0, (1.0, 0.93, 1.06)), SKIN, sub=1)
finish(ball('nose', head_j, 0.016, H0 + Vector((0.92 * R, -0.04 * R, -0.12 * R)), (1.0, 0.8, 0.9)), SKIN, sub=0)
finish(ball('ear', head_j, 0.022, H0 + Vector((-0.12 * R, -0.9 * R, -0.08 * R)), (0.7, 0.45, 1.0)), SKIN_D, sub=0)
finish(ball('hair', head_j, 0.99 * R, H0 + Vector((-0.17 * R, 0, 0.2 * R)), (1.05, 1.02, 0.97)), HAIR, sub=1, shade=0.7)
for i, (ax, az, sy) in enumerate(((-0.1, 1.0, 0.0), (0.35, 0.95, 0.35), (-0.5, 0.88, -0.4), (-0.85, 0.5, 0.3),
                                  (0.62, 0.8, -0.3), (-0.95, 0.1, -0.2), (0.2, 0.98, -0.55), (-0.3, 0.95, 0.6),
                                  (0.78, 0.55, 0.45))):
    dvec = Vector((ax, sy * 0.6, az)).normalized()
    tuft = ball(f'tuft{i}', head_j, 0.034, H0 + Vector((-0.14 * R, 0, 0.2 * R)) + dvec * 0.98 * R, (0.62, 0.62, 1.5))
    tuft.rotation_euler = Vector((0, 0, 1)).rotation_difference(dvec).to_euler()
    finish(tuft, HAIR, sub=1, shade=0.7)
for k, sy in enumerate((-0.5, -0.1, 0.3)):
    f = ball(f'fringe{k}', head_j, 0.022, H0 + Vector((0.66 * R, sy * R, 0.66 * R)), (0.6, 0.7, 1.2))
    f.rotation_euler = (0, math.radians(40), 0)
    finish(f, HAIR, sub=1, shade=0.7)
finish(torus('band', head_j, 0.975 * R, 0.012, H0 + Vector((-0.04 * R, 0, 0.5 * R)), (0, math.radians(-16), 0), sz=1.7),
       BAND, sub=1)
# headband knot and tails
finish(ball('band_knot', head_j, 0.028, H0 + Vector((-1.0 * R, 0.0, 0.52 * R)), (0.8, 0.7, 0.9)), BAND, sub=1)
finish(capsule('band_tail1', head_j, 0.016, 0.009, 0.10, H0 + Vector((-1.0 * R, 0.02, 0.50 * R)), coll=None), BAND, sub=1)
bpy.data.objects['band_tail1'].rotation_euler = (0, math.radians(70), 0)

EYE = H0 + Vector((0.62 * R, -0.70 * R, 0.06 * R))
MOUTH = H0 + Vector((0.82 * R, -0.42 * R, -0.46 * R))
BROW = EYE + Vector((0.0, -0.02 * R, 0.26 * R))
faces = {}


def part(group, ob, rgb, outline=False):
    finish(ob, rgb, outline=outline, sub=0, shade=0.85)
    faces.setdefault(group, []).append(ob)


def arc(name, parent, r, tube, a0, a1, loc, rot, seg=16):
    bm = bmesh.new()
    rings = []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        c = Vector((r * math.cos(a), 0, r * math.sin(a)))
        n = Vector((math.cos(a), 0, math.sin(a)))
        ring = []
        for k in range(8):
            b = 2 * math.pi * k / 8
            ring.append(bm.verts.new(c + n * (tube * math.cos(b)) + Vector((0, tube * math.sin(b), 0))))
        rings.append(ring)
    for i in range(seg):
        for k in range(8):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k]))
    ob = mesh_obj(name, bm, parent, loc)
    ob.rotation_euler = rot
    return ob


# steady: calm eye, small smile
part('steady', ball('eye_s', head_j, 0.018, EYE, (0.8, 0.6, 1.3)), (25, 22, 24))
part('steady', ball('hl_s', head_j, 0.004, EYE + Vector((0.004, -0.008, 0.006))), (255, 255, 255))
part('steady', arc('smile_s', head_j, 0.034, 0.0045, math.radians(200), math.radians(300), MOUTH + Vector((0, 0, 0.02)),
                   (0, 0, math.radians(-36))), (120, 50, 40))
part('steady', arc('brow_s', head_j, 0.06, 0.004, math.radians(70), math.radians(110), BROW + Vector((0, 0, -0.06)),
                   (0, 0, math.radians(-36))), (52, 38, 32))
# tired: half-shut eye, bag, open mouth, sweat
part('tired', ball('eye_t', head_j, 0.018, EYE + Vector((0, 0, -0.004)), (0.85, 0.6, 0.6)), (25, 22, 24))
part('tired', arc('lid_t', head_j, 0.016, 0.0032, math.radians(20), math.radians(160), EYE + Vector((0, 0, -0.008)),
                  (0, 0, math.radians(-36))), (40, 30, 30))
part('tired', arc('bag_t', head_j, 0.014, 0.0028, math.radians(200), math.radians(340), EYE + Vector((0, 0, -0.008)),
                  (0, 0, math.radians(-36))), (150, 100, 110))
part('tired', ball('mouth_t', head_j, 0.012, MOUTH + Vector((0, -0.004, 0)), (0.7, 0.5, 1.0)), (110, 36, 40))
part('tired', arc('brow_t', head_j, 0.06, 0.004, math.radians(62), math.radians(100), BROW + Vector((0, 0, -0.058)),
                  (0, math.radians(14), math.radians(-36))), (52, 38, 32))
for k, (dx, dz) in enumerate(((0.1, 0.38), (-0.15, 0.12), (0.5, -0.55))):
    dy = -math.sqrt(max(0.0, 1 - dx * dx - dz * dz)) * 0.95
    part('tired', ball(f'sweat{k}', head_j, 0.009, H0 + Vector((dx * R, dy * R, dz * R)), (0.8, 0.6, 1.4)),
         (150, 205, 245), True)
# strong: bright eye, open grin, blush
part('strong', ball('eye_g', head_j, 0.019, EYE + Vector((0, 0, 0.004)), (0.8, 0.6, 1.4)), (25, 22, 24))
part('strong', ball('hl_g', head_j, 0.0048, EYE + Vector((0.004, -0.009, 0.01))), (255, 255, 255))
part('strong', ball('grin', head_j, 0.022, MOUTH + Vector((0, -0.004, 0.004)), (0.85, 0.45, 0.62)), (120, 30, 36))
part('strong', ball('teeth', head_j, 0.013, MOUTH + Vector((0.004, -0.012, 0.013)), (0.9, 0.35, 0.3)), (255, 255, 255))
part('strong', ball('blush', head_j, 0.02, H0 + Vector((0.5 * R, -0.84 * R, -0.3 * R)), (0.9, 0.3, 0.6)), (245, 150, 140))
part('strong', arc('brow_g', head_j, 0.06, 0.004, math.radians(68), math.radians(112), BROW + Vector((0, 0, -0.052)),
                   (0, 0, math.radians(-36))), (52, 38, 32))


def limb_set(side):
    y = 0.058 * side
    th = empty(f'thigh{side}', hip, (0, y, -0.01))
    finish(capsule(f'thighskin{side}', th, 0.052, 0.045, P['thigh']), SKIN)
    finish(capsule(f'shortleg{side}', th, 0.064, 0.06, 0.10, (0, 0, 0.0)), SHORTS, sub=1)
    kn = empty(f'knee{side}', th, (0, 0, -P['thigh']))
    finish(capsule(f'shin{side}', kn, 0.044, 0.034, P['shin']), SKIN)
    finish(capsule(f'sock{side}', kn, 0.037, 0.036, 0.05, (0, 0, -P['shin'] + 0.05)), SOCK, sub=0)
    an = empty(f'ankle{side}', kn, (0, 0, -P['shin']))
    finish(ball(f'shoe{side}', an, 0.05, (0.048, 0, -0.014), (1.95, 0.95, 0.78)), SHOE, sub=1)
    finish(box(f'sole{side}', an, (0.20, 0.098, 0.026), (0.047, 0, -0.046)), SOLE, sub=2)
    ya = 0.122 * side
    sh = empty(f'shoulder{side}', torso_j, (0.0, ya, 0.255))
    finish(capsule(f'sleeve{side}', sh, 0.045, 0.043, 0.07), SHIRT)
    finish(capsule(f'uarm{side}', sh, 0.036, 0.033, P['uarm']), SKIN)
    el = empty(f'elbow{side}', sh, (0, 0, -P['uarm']))
    finish(capsule(f'farm{side}', el, 0.033, 0.029, P['farm']), SKIN)
    finish(ball(f'hand{side}', el, 0.037, (0.004, 0, -P['farm'] - 0.012), (0.8, 0.7, 1.15)), SKIN)
    # sporty red wristband
    finish(torus(f'wrist{side}', el, 0.031, 0.008, (0, 0, -P['farm'] + 0.028), (0, 0, 0)), BAND, sub=0)
    return dict(thigh=th, knee=kn, ankle=an, shoulder=sh, elbow=el)


near, far = limb_set(-1), limb_set(1)

# ---- light and orthographic camera ----
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sc.collection.objects.link(sun)
sun.data.energy = 3.0
sun.data.angle = math.radians(10)
sun.rotation_euler = (math.radians(52), 0, math.radians(-36))
cam_d = bpy.data.cameras.new('cam')
cam_d.type = 'ORTHO'
cam_d.ortho_scale = 2.743
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = 100
TARGET = Vector((0, 0, 0.644))
cam.location = TARGET + Vector((0, -6, 0))
cam.rotation_mode = 'QUATERNION'
cam.rotation_quaternion = (TARGET - cam.location).to_track_quat('-Z', 'Y')

# ---- action props ----
collections = {}


def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    collections[name] = c
    return c


bike_c = make_coll('bike')
swim_c = make_coll('swim')
squat_c = make_coll('squat')
eat_c = make_coll('eat')
plank_c = make_coll('plank')

# --- bicycle ---
RB = 0.25
REAR = (-0.42, RB)
FRONT = (0.40, RB)
CRANK = (-0.01, 0.29)
SEAT = (-0.20, 0.52)
HEADT = (0.25, 0.54)
BAR = (0.35, 0.60)
bike_parts = {}
for nm, (wx, wz) in (('rear', REAR), ('front', FRONT)):
    we = empty(f'wheel_{nm}', None, (wx, 0, wz), coll=bike_c)
    t = torus(f'tire_{nm}', we, RB, 0.032, (0, 0, 0), (math.radians(90), 0, 0), sz=1.0, coll=bike_c)
    finish(t, DARK, sub=1)
    r = torus(f'rim_{nm}', we, RB - 0.035, 0.010, (0, 0, 0), (math.radians(90), 0, 0), coll=bike_c)
    finish(r, METAL, sub=0)
    for k in range(10):
        a = math.pi * k / 10
        rod(f'spoke_{nm}{k}', we, (-(RB - 0.04) * math.cos(a), 0, -(RB - 0.04) * math.sin(a)),
            ((RB - 0.04) * math.cos(a), 0, (RB - 0.04) * math.sin(a)), 0.006, METAL, outline=False, sub=0, coll=bike_c)
    finish(ball(f'hub_{nm}', we, 0.035, (0, 0, 0), (1, 0.8, 1), coll=bike_c), METAL, sub=1)
    bike_parts[f'wheel_{nm}'] = we
for i, (a, b) in enumerate(((REAR, SEAT), (SEAT, CRANK), (CRANK, REAR), (SEAT, HEADT), (HEADT, CRANK),
                            (HEADT, FRONT), (HEADT, BAR), (BAR, (BAR[0] + 0.06, BAR[1] + 0.02)))):
    rod(f'frame{i}', None, (a[0], 0, a[1]), (b[0], 0, b[1]), 0.020, FRAME_C, coll=bike_c)
finish(box('saddle', None, (0.17, 0.10, 0.05), (SEAT[0] - 0.02, 0, SEAT[1] + 0.03), coll=bike_c), DARK, sub=2)
crank_e = empty('crank', None, (CRANK[0], 0, CRANK[1]), coll=bike_c)
finish(torus('chainring', crank_e, 0.075, 0.012, (0, 0, 0), (math.radians(90), 0, 0), coll=bike_c), METAL, sub=0)
rod('crank_arm_n', crank_e, (0, -0.09, 0), (0.10, -0.09, 0), 0.014, METAL, coll=bike_c)
rod('crank_arm_f', crank_e, (0, 0.09, 0), (-0.10, 0.09, 0), 0.014, METAL, coll=bike_c)
for nm, yy in (('near', -0.13), ('far', 0.13)):
    finish(box(f'pedal_{nm}', crank_e, (0.13, 0.10, 0.035), ((0.10 if nm == 'near' else -0.10), yy * 0.65, 0), coll=bike_c),
           DARK, sub=1)
finish(box('handlebar', None, (0.05, 0.36, 0.05), (BAR[0] + 0.03, 0, BAR[1] + 0.015), coll=bike_c), DARK, sub=1)
bike_parts['crank'] = crank_e

# --- swimming: only water rings (sprite is the swimmer) ---

# --- squat: only a small towel/bottle at the side? (background has mat/props) ---

# --- eating: chair + table + bowl + glass + spoon ---
EC_X, EC_Z = -0.12, 0.48    # hip
finish(box('chair_seat', None, (0.42, 0.36, 0.06), (EC_X - 0.02, 0, 0.43), coll=eat_c), WOOD, sub=0)
finish(box('chair_back', None, (0.06, 0.36, 0.50), (EC_X - 0.24, 0, 0.68), coll=eat_c), WOOD_D, sub=0)
for dx in (-0.20, 0.14):
    for dy in (-0.14, 0.14):
        finish(box(f'chair_leg{dx}{dy}', None, (0.055, 0.055, 0.40), (EC_X + dx, dy, 0.20), coll=eat_c), WOOD_D, sub=0)
TX0, TX1, TTOP = -0.02, 0.62, 0.62
finish(box('table_top', None, (TX1 - TX0, 0.58, 0.06), ((TX0 + TX1) / 2, 0, TTOP), coll=eat_c), WOOD, sub=0)
for dx in (TX0 + 0.06, TX1 - 0.06):
    finish(box(f'table_leg{dx}', None, (0.06, 0.46, TTOP - 0.03), (dx, 0, (TTOP - 0.03) / 2), coll=eat_c), WOOD_D, sub=0)
BOWL = (0.22, 0.69)
finish(ball('bowl', None, 0.17, (BOWL[0], 0, BOWL[1]), (1.0, 1.0, 0.42), seg=32, coll=eat_c), (246, 246, 238), sub=1)
finish(torus('bowl_rim', None, 0.165, 0.018, (BOWL[0], 0, BOWL[1] + 0.058), (0, 0, 0), coll=eat_c), (60, 150, 120), sub=0)
rnd = random.Random(21)
for k in range(18):
    ang = k * 0.9
    rad = (k / 18) ** 0.5 * 0.125
    fx = BOWL[0] + rad * math.cos(ang)
    fy = 0.13 * math.sin(ang) + rnd.uniform(-0.02, 0.02)
    fz = BOWL[1] + 0.065 + rnd.uniform(0.0, 0.04)
    col = (GREEN + WARM)[k % 6]
    finish(ball(f'veg{k}', None, rnd.uniform(0.028, 0.042), (fx, fy, fz), (1, 1, 0.82), seg=12, coll=eat_c), col, sub=1)
# glass of water on the table, right of the bowl
finish(capsule('glass', None, 0.045, 0.038, 0.13, (0.52, -0.16, TTOP + 0.13), seg=14, coll=eat_c), (206, 236, 248), sub=1)
# spoon holder (animated): a small spoon object moved to the hand each frame
spoon = empty('spoon', None, (0, 0, 0), coll=eat_c)
finish(capsule('spoon_handle', spoon, 0.012, 0.010, 0.16, (0, 0, 0.02), seg=10, coll=eat_c), METAL, sub=0)
finish(ball('spoon_bowl', spoon, 0.035, (0, 0, -0.155), (1.0, 0.55, 0.32), seg=12, coll=eat_c), METAL, sub=0)
finish(ball('spoon_bite', spoon, 0.024, (0, -0.005, -0.17), (1.0, 0.75, 0.6), seg=10, coll=eat_c), (74, 172, 78), sub=0)

# --- plank: nothing extra (mat is in the 2D background) ---


def show_coll(name):
    for nm, c in collections.items():
        c.hide_render = (nm != name)


def set_faces(mood):
    for g, obs in faces.items():
        for ob in obs:
            ob.hide_render = (g != mood)


def ik2(ax, az, l1, l2):
    """Angles (upper, lower) from straight-down, + forward, knee/elbow bent forward."""
    d = min(l1 + l2 - 1e-4, max(abs(l1 - l2) + 1e-3, math.hypot(ax, az)))
    a0 = math.atan2(ax, -az)
    al = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    t = a0 + al
    kx, kz = l1 * math.sin(t), -l1 * math.cos(t)
    k = math.atan2(ax - kx, -(az - kz))
    return t, k


def reset_pose():
    root.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0)
    root.scale = (1, 1, 1)
    hip.location = (0, 0, 0.55)
    hip.rotation_euler = (0, 0, 0)
    torso_j.rotation_euler = (0, 0, 0)
    head_j.rotation_euler = (0, 0, 0)
    for J in (near, far):
        J['thigh'].rotation_euler = (0, 0, 0)
        J['knee'].rotation_euler = (0, 0, 0)
        J['ankle'].rotation_euler = (0, 0, 0)
        J['shoulder'].rotation_euler = (0, 0, 0)
        J['elbow'].rotation_euler = (0, 0, 0)


def set_leg(J, hip_xz, ankle_xz, toe=0.0):
    hx, hz = hip_xz
    ax, az = ankle_xz
    t, k = ik2(ax - hx, az - (hz - 0.01), P['thigh'], P['shin'])
    J['thigh'].rotation_euler = (0, -t, 0)
    J['knee'].rotation_euler = (0, -(k - t), 0)
    J['ankle'].rotation_euler = (0, k + toe, 0)


def shoulder_local(hip_x, hip_z, lean):
    return (hip_x + 0.255 * math.sin(lean), hip_z + 0.02 + 0.255 * math.cos(lean))


def set_arm(J, sh_xz, hand_xz, lean):
    ax = hand_xz[0] - sh_xz[0]
    az = hand_xz[1] - sh_xz[1]
    a, b = ik2(ax, az, P['uarm'], P['farm'])
    J['shoulder'].rotation_euler = (0, -a - lean, 0)
    J['elbow'].rotation_euler = (0, -(b - a), 0)


def to_world(x, z, rx, rz, rot):
    c, s = math.cos(rot), math.sin(rot)
    return (rx + x * c + z * s, rz - x * s + z * c)


def to_local(wx, wz, rx, rz, rot):
    dx, dz = wx - rx, wz - rz
    c, s = math.cos(rot), math.sin(rot)
    return (dx * c - dz * s, dx * s + dz * c)


def head_center_local(hip_x, hip_z, lean, head_local):
    ox, oz = hip_x, hip_z + 0.02
    hx = ox + 0.29 * math.sin(lean) + 0.012 * math.cos(lean)
    hz = oz + 0.29 * math.cos(lean) - 0.012 * math.sin(lean)
    ang = lean + head_local
    return (hx + 0.02 * math.cos(ang) + 0.13 * math.sin(ang), hz - 0.02 * math.sin(ang) + 0.13 * math.cos(ang))


def pose_bike(phase, mood):
    reset_pose()
    show_coll('bike')
    a = 2 * math.pi * phase
    bike_parts['crank'].rotation_euler = (0, -a, 0)
    for nm in ('rear', 'front'):
        bike_parts[f'wheel_{nm}'].rotation_euler = (0, -a * 1.15, 0)
    hip_x, hip_z = -0.14, 0.60
    hip.location = (hip_x, 0, hip_z)
    lean = math.radians(MOODS['bike'][mood])
    torso_j.rotation_euler = (0, lean, 0)
    hl = -lean * 0.72 + math.radians({'tired': 14, 'steady': 2, 'strong': -4}[mood])
    head_j.rotation_euler = (0, hl, 0)
    rr = 0.10
    for J, ped in ((near, (CRANK[0] + rr * math.cos(a), CRANK[1] + rr * math.sin(a))),
                   (far, (CRANK[0] - rr * math.cos(a), CRANK[1] - rr * math.sin(a)))):
        set_leg(J, (hip_x, hip_z), (ped[0], ped[1] + 0.055), toe=math.radians(-4 if mood == 'strong' else 0))
    sh = shoulder_local(hip_x, hip_z, lean)
    for J in (near, far):
        set_arm(J, sh, (BAR[0] + 0.02, BAR[1] + 0.03), lean)


def pose_swim(phase, mood):
    reset_pose()
    show_coll('swim')
    R0 = math.radians(78)
    rx, rz = -0.20, 0.46
    root.location = (rx, 0, rz)
    root.rotation_euler = (0, R0, 0)
    hip.location = (0, 0, 0)
    lean_body = math.radians(MOODS['swim_body'][mood])
    torso_j.rotation_euler = (0, lean_body, 0)
    hl = math.radians(MOODS['swim_head'][mood])
    head_j.rotation_euler = (0, hl, 0)
    kick = 0.16 * math.sin(2 * math.pi * phase * 2)
    for J, off in ((near, kick), (far, -kick)):
        ax = 0.465 * math.sin(off)
        az = -0.465 * math.cos(off)
        t, k = ik2(ax, az, P['thigh'], P['shin'])
        J['thigh'].rotation_euler = (0, -t, 0)
        J['knee'].rotation_euler = (0, -(k - t) + math.radians(6), 0)
        J['ankle'].rotation_euler = (0, k + math.radians(26), 0)
    sh_local = shoulder_local(0, 0, lean_body)
    sh_w = to_world(sh_local[0], sh_local[1], rx, rz, R0)
    for k, (J, ph) in enumerate(((near, 0.0), (far, math.pi))):
        ang = 2 * math.pi * phase + ph
        hand_w = (sh_w[0] + 0.255 * math.cos(ang), sh_w[1] + 0.255 * math.sin(ang))
        hand_l = to_local(hand_w[0], hand_w[1], rx, rz, R0)
        set_arm(J, sh_local, hand_l, lean_body)


def pose_squat(phase, mood):
    reset_pose()
    show_coll('squat')
    depth = (0.5 + 0.5 * math.sin(2 * math.pi * phase)) * MOODS['squat_base'][mood]
    if mood == 'tired':
        depth += 0.025 * math.sin(2 * math.pi * phase * 6)
    root.location = (0, 0, -0.045)
    hip_x = -0.02 + 0.07 * depth
    hip_z = 0.55 - 0.20 * depth
    hip.location = (hip_x, 0, hip_z)
    lean = math.radians(MOODS['squat_lean'][mood] + 28 * depth)
    torso_j.rotation_euler = (0, lean, 0)
    head_j.rotation_euler = (0, -0.62 * lean + math.radians({'tired': 8, 'steady': 0, 'strong': -4}[mood]), 0)
    for J, (ax, az) in ((near, (0.10, 0.06)), (far, (0.04, 0.06))):
        set_leg(J, (hip_x, hip_z), (ax, az), toe=0.0)
    sh = shoulder_local(hip_x, hip_z, lean)
    a = math.radians({'tired': 66, 'steady': 76, 'strong': 82}[mood] + 30 * depth)
    b = a + math.radians(14 + 8 * depth)
    for J in (near, far):
        J['shoulder'].rotation_euler = (0, -a - lean, 0)
        J['elbow'].rotation_euler = (0, -(b - a), 0)


def pose_eat(phase, mood):
    reset_pose()
    show_coll('eat')
    hip_x, hip_z = EC_X, EC_Z
    hip.location = (hip_x, 0, hip_z)
    lean = math.radians(MOODS['eat_lean'][mood])
    torso_j.rotation_euler = (0, lean, 0)
    nod = math.radians({'tired': 9, 'steady': 1, 'strong': -5}[mood] + 2.5 * math.sin(2 * math.pi * phase * 2))
    head_j.rotation_euler = (0, nod, 0)
    for J, (ax, az) in ((near, (0.01, 0.06)), (far, (-0.04, 0.06))):
        set_leg(J, (hip_x, hip_z), (ax, az), toe=0.0)
    sh = shoulder_local(hip_x, hip_z, lean)
    hc = head_center_local(hip_x, hip_z, lean, nod)
    mouth = (hc[0] + 0.055, hc[1] - 0.035)
    bowl_pt = (BOWL[0] - 0.02, BOWL[1] + 0.14)
    cyc = phase % 1.0
    if cyc < 0.42:
        u = cyc / 0.42
        s = u * u * (3 - 2 * u)
    else:
        u = (cyc - 0.42) / 0.58
        s = 1 - u * u * (3 - 2 * u)
    hand = (bowl_pt[0] + (mouth[0] - bowl_pt[0]) * s,
            bowl_pt[1] + (mouth[1] - bowl_pt[1]) * s + 0.055 * math.sin(math.pi * s))
    set_arm(near, sh, hand, lean)
    set_arm(far, sh, (0.12, TTOP + 0.10), lean)
    spoon.location = (hand[0] + 0.015, -0.03, hand[1] - 0.01)
    spoon.rotation_euler = (0, math.radians(-25 + 55 * s), 0)


def pose_plank(phase, mood):
    reset_pose()
    show_coll('plank')
    R0 = math.radians(58)
    rx, rz = -0.10, 0.33
    root.location = (rx, 0, rz)
    root.rotation_euler = (0, R0, 0)
    hip.location = (0, 0, 0)
    amp = {'tired': 0.016, 'steady': 0.007, 'strong': 0.002}[mood]
    shake = amp * (math.sin(2 * math.pi * phase * 3) + 0.5 * math.sin(2 * math.pi * phase * 5 + 1.0))
    breath = 0.008 * math.sin(2 * math.pi * phase)
    lean = 0.02 + shake
    torso_j.rotation_euler = (0, lean, 0)
    head_j.rotation_euler = (0, math.radians(MOODS['plank_head'][mood]) + shake * 0.7, 0)
    # legs straight back along local -z; shoes flat on the mat (compensate root rotation)
    for J, off in ((near, 0.012), (far, -0.012)):
        t, k = ik2(off, -0.465, P['thigh'], P['shin'])
        J['thigh'].rotation_euler = (0, -t, 0)
        J['knee'].rotation_euler = (0, -(k - t), 0)
        J['ankle'].rotation_euler = (0, k - R0, 0)
    sh_local = shoulder_local(0, 0, lean)
    for J, wx in ((near, 0.245), (far, 0.195)):
        hand_l = to_local(wx, 0.068 + breath * 0.4, rx, rz, R0)
        set_arm(J, sh_local, hand_l, lean)


POSES = {'bike': pose_bike, 'swim': pose_swim, 'squat': pose_squat, 'eat': pose_eat, 'plank': pose_plank}
PERIODS = {'bike': {'tired': 1.2, 'steady': 1.0, 'strong': 0.8},
           'swim': {'tired': 1.25, 'steady': 1.05, 'strong': 0.85},
           'squat': {'tired': 1.9, 'steady': 1.65, 'strong': 1.45},
           'eat': {'tired': 2.0, 'steady': 2.2, 'strong': 2.0},
           'plank': {'tired': 1.0, 'steady': 1.1, 'strong': 1.3}}

os.makedirs(OUT, exist_ok=True)
for name in SETS:
    if '-' not in name:
        continue
    action, mood = name.split('-', 1)
    if action not in POSES or mood not in ('tired', 'steady', 'strong'):
        print('skip', name)
        continue
    d = os.path.join(OUT, action, mood)
    if '--skip-existing' in argv and os.path.exists(os.path.join(d, 'meta.json')):
        print('set', name, 'kept')
        continue
    os.makedirs(d, exist_ok=True)
    set_faces(mood)
    n = FRAMES
    for i in range(n):
        POSES[action](i / n, mood)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(d, f'{i:04d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'sprite {name} {i + 1}/{n}', flush=True)
    meta = dict(action=action, mood=mood, frames=n, period=PERIODS[action][mood], size=[1080, 1920])
    json.dump(meta, open(os.path.join(d, 'meta.json'), 'w'))
    print('set', name, 'done', meta)
