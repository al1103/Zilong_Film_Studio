"""The walker as a 3D toon character, rendered by Blender into looping sprite sets.

Run inside Blender:
    blender -b --factory-startup --python tools/comic-history/walker3d.py -- OUT_DIR [--sets a,b] [--frames 32] [--samples 8] [--skip-existing]

Sets (each a folder in OUT_DIR with 0000.png.. and meta.json):
    full-tired, full-steady, full-strong, full-tired-stand   whole figure, 3/4 side view
    feet-tired, feet-steady, feet-strong                      legs only, high resolution, for close-ups
    full-<mood>-run, feet-<mood>-run                          jogging (not in the default list)
    full-<mood>-climb, feet-<mood>-climb                      climbing stairs step over step (not in the default list)

Run and climb sets keep the hip still and move the ground: meta.json carries "gait", "stride" (ground
units per cycle) and, for climb, "stairs" (tread, rise and the riser in front of the near foot at
phase 0), so the 2D stairs in figure.py move under planted feet.

The look follows the owner's sheet (puppet-sheets/steps-walker/walker.png): dark brown hair, red
headband, cream T-shirt, navy shorts, white socks, orange trainers with white soles. Proportions and
the stride come from figure.py (P, MOODS, gait), so the 2D street scrolls under a planted foot.
Faces: tired (half-shut eyes, open mouth, sweat), steady (calm smile), strong (open grin, blush).
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/walker3d'
opt = {argv[i][2:]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith('--')}
FRAMES = int(opt.get('frames', 32))
SAMPLES = int(opt.get('samples', 8))
SETS = opt.get('sets', 'full-tired,full-steady,full-strong,full-tired-stand,feet-tired,feet-steady,feet-strong').split(',')

# ---- figure.py's numbers (figure heights) ----
P = dict(head=0.078, neck=0.035, torso=0.29, thigh=0.25, shin=0.24, foot=0.12, heel=0.03, uarm=0.17, farm=0.16)
MOODS = {
    'tired': dict(lean=15, head=16, swing=10, stride=17),
    'steady': dict(lean=6, head=2, swing=22, stride=24),
    'strong': dict(lean=3, head=-3, swing=30, stride=27),
}
# jogging: bigger thigh swing, a heel kick, arms bent near 90 degrees
RUN = {
    'tired': dict(lean=9, head=12, swing=26, thigh=26, kick=80),
    'steady': dict(lean=7, head=2, swing=36, thigh=34, kick=95),
    'strong': dict(lean=6, head=-3, swing=42, thigh=40, kick=105),
}
# stairs, step over step: tread and rise in figure heights (about 28 cm and 17 cm on a 1.75 m person)
TREAD, RISE = 0.15, 0.09
CLIMB = {
    'tired': dict(lean=24, head=18, swing=8, lift=0.12),
    'steady': dict(lean=15, head=4, swing=20, lift=0.13),
    'strong': dict(lean=9, head=-4, swing=28, lift=0.14),
}
ANK_F = (0.12, -0.39)          # near ankle at phase 0 (start of stance on the higher step), from the hip
SOLE_H = 0.059                  # ankle to the bottom of the sole
YAW = math.radians(28)        # camera turned toward the walker's front: a 3/4 view
PITCH = math.radians(7)
OUTLINE = 0.0065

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
world.color = (0.05, 0.05, 0.06)


def lin(c):
    return tuple(((v / 255.0) ** 2.2) for v in c) + (1.0,)


_mats = {}


def toon(name, rgb, shade=0.64, rim=0.0):
    """Cel shading: two flat tones from the sun's light, like the drawn sheet."""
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
    ramp.color_ramp.elements[1].position = 0.22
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


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_mode = 'XYZ'
    return e


def mesh_obj(name, bm, parent, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def capsule(name, parent, r0, r1, length, loc=(0, 0, 0), sx=1.0, sy=1.0, seg=24):
    """A capsule hanging down from its joint: top hemisphere r0 at the joint, bottom r1 at -length."""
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
    return mesh_obj(name, bm, parent, loc)


def ball(name, parent, r, loc=(0, 0, 0), scale=(1, 1, 1), seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return mesh_obj(name, bm, parent, loc)


def box(name, parent, size, loc=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    return mesh_obj(name, bm, parent, loc)


def arc(name, parent, r, tube, a0, a1, loc, rot, seg=20):
    """A bent tube (smile, brow, eyelid line) in the object's xz plane."""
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


def torus(name, parent, R, r, loc, rot=(0, 0, 0), sz=1.0):
    bm = bmesh.new()
    seg, sides = 48, 12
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
    ob = mesh_obj(name, bm, parent, loc)
    ob.rotation_euler = rot
    return ob


def cone(name, parent, r, h, loc, rot):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=0.0, depth=h)
    ob = mesh_obj(name, bm, parent, loc)
    ob.rotation_euler = rot
    return ob


# ---- the figure: y is the walker's side (camera on -y), x forward, z up ----
root = empty('root')
hip = empty('hip', root)
pelvis = finish(box('shorts', hip, (0.17, 0.205, 0.11), (0.0, 0, 0.0)), SHORTS, sub=2)

torso_j = empty('torso', hip, (0, 0, 0.02))
finish(box('shirt', torso_j, (0.165, 0.215, 0.32), (0.004, 0, 0.13)), SHIRT, sub=2)
finish(capsule('neck', torso_j, 0.032, 0.032, 0.04, (0.012, 0, 0.315)), SKIN, sub=0)
head_j = empty('head', torso_j, (0.012, 0, 0.29))
R = 0.112                     # a big cartoon head, like the sheet
H0 = Vector((0.02, 0, 0.13))
finish(ball('skull', head_j, R, H0, (1.0, 0.93, 1.06)), SKIN, sub=1)
finish(ball('nose', head_j, 0.016, H0 + Vector((0.92 * R, -0.04 * R, -0.12 * R)), (1.0, 0.8, 0.9)), SKIN, sub=0)
finish(ball('ear', head_j, 0.022, H0 + Vector((-0.12 * R, -0.9 * R, -0.08 * R)), (0.7, 0.45, 1.0)), SKIN_D, sub=0)
hair = finish(ball('hair', head_j, 0.99 * R, H0 + Vector((-0.17 * R, 0, 0.2 * R)), (1.05, 1.02, 0.97)), HAIR, sub=1, shade=0.7)
# messy tufts: short rounded clumps pointing out of the crown and the back, a fringe at the front
for i, (ax, az, sy) in enumerate(((-0.1, 1.0, 0.0), (0.35, 0.95, 0.35), (-0.5, 0.88, -0.4), (-0.85, 0.5, 0.3), (0.62, 0.8, -0.3),
                                  (-0.95, 0.1, -0.2), (0.2, 0.98, -0.55), (-0.3, 0.95, 0.6), (0.78, 0.55, 0.45))):
    d = Vector((ax, sy * 0.6, az)).normalized()
    tuft = ball(f'tuft{i}', head_j, 0.034, H0 + Vector((-0.14 * R, 0, 0.2 * R)) + d * 0.98 * R, (0.62, 0.62, 1.5))
    tuft.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    finish(tuft, HAIR, sub=1, shade=0.7)
for k, sy in enumerate((-0.5, -0.1, 0.3)):
    f = ball(f'fringe{k}', head_j, 0.022, H0 + Vector((0.66 * R, sy * R, 0.66 * R)), (0.6, 0.7, 1.2))
    f.rotation_euler = (0, math.radians(40), 0)
    finish(f, HAIR, sub=1, shade=0.7)
band = finish(torus('band', head_j, 0.975 * R, 0.012, H0 + Vector((-0.04 * R, 0, 0.5 * R)), (0, math.radians(-16), 0), sz=1.7),
              BAND, sub=1)

# faces: one group per mood, shown on the near (-y) side, the head looking along +x
EYE = H0 + Vector((0.62 * R, -0.70 * R, 0.06 * R))
MOUTH = H0 + Vector((0.82 * R, -0.42 * R, -0.46 * R))
BROW = EYE + Vector((0.0, -0.02 * R, 0.26 * R))
faces = {}


def part(group, ob, rgb, outline=False):
    finish(ob, rgb, outline=outline, sub=0, shade=0.85)
    faces.setdefault(group, []).append(ob)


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
    part('tired', ball(f'sweat{k}', head_j, 0.009, H0 + Vector((dx * R, dy * R, dz * R)), (0.8, 0.6, 1.4)), (150, 205, 245), True)
# strong: bright eye, open grin, blush
part('strong', ball('eye_g', head_j, 0.019, EYE + Vector((0, 0, 0.004)), (0.8, 0.6, 1.4)), (25, 22, 24))
part('strong', ball('hl_g', head_j, 0.0048, EYE + Vector((0.004, -0.009, 0.01))), (255, 255, 255))
grin = ball('grin', head_j, 0.022, MOUTH + Vector((0, -0.004, 0.004)), (0.85, 0.45, 0.62))
part('strong', grin, (120, 30, 36))
part('strong', ball('teeth', head_j, 0.013, MOUTH + Vector((0.004, -0.012, 0.013)), (0.9, 0.35, 0.3)), (255, 255, 255))
part('strong', ball('blush', head_j, 0.02, H0 + Vector((0.5 * R, -0.84 * R, -0.3 * R)), (0.9, 0.3, 0.6)), (245, 150, 140))
part('strong', arc('brow_g', head_j, 0.06, 0.004, math.radians(68), math.radians(112), BROW + Vector((0, 0, -0.052)),
                   (0, 0, math.radians(-36))), (52, 38, 32))


def limb_set(side):
    """side -1: near (toward the camera), +1: far."""
    y = 0.058 * side
    th = empty(f'thigh{side}', hip, (0, y, -0.01))
    finish(capsule(f'thighskin{side}', th, 0.052, 0.045, P['thigh']), SKIN)
    finish(capsule(f'shortleg{side}', th, 0.064, 0.06, 0.1, (0, 0, 0.0)), SHORTS, sub=1)
    kn = empty(f'knee{side}', th, (0, 0, -P['thigh']))
    finish(capsule(f'shin{side}', kn, 0.044, 0.034, P['shin']), SKIN)
    finish(capsule(f'sock{side}', kn, 0.037, 0.036, 0.05, (0, 0, -P['shin'] + 0.05)), SOCK, sub=0)
    an = empty(f'ankle{side}', kn, (0, 0, -P['shin']))
    finish(ball(f'shoe{side}', an, 0.05, (0.048, 0, -0.014), (1.95, 0.95, 0.78)), SHOE, sub=1)
    finish(box(f'sole{side}', an, (0.2, 0.098, 0.026), (0.047, 0, -0.046)), SOLE, sub=2)
    ya = 0.122 * side
    sh = empty(f'shoulder{side}', torso_j, (0.0, ya, 0.255))
    finish(capsule(f'sleeve{side}', sh, 0.045, 0.043, 0.07), SHIRT)
    finish(capsule(f'uarm{side}', sh, 0.036, 0.033, P['uarm']), SKIN)
    el = empty(f'elbow{side}', sh, (0, 0, -P['uarm']))
    finish(capsule(f'farm{side}', el, 0.033, 0.029, P['farm']), SKIN)
    finish(ball(f'hand{side}', el, 0.037, (0.004, 0, -P['farm'] - 0.012), (0.8, 0.7, 1.15)), SKIN)
    return dict(thigh=th, knee=kn, ankle=an, shoulder=sh, elbow=el)


near, far = limb_set(-1), limb_set(1)

# ---- light and camera ----
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sc.collection.objects.link(sun)
sun.data.energy = 3.0
sun.data.angle = math.radians(8)
sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
cam_d = bpy.data.cameras.new('cam')
cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam


def aim(target, scale, res):
    """Ortho camera from the near side, turned YAW toward the front, tilted down PITCH."""
    d = Vector((math.sin(YAW) * math.cos(PITCH), -math.cos(YAW) * math.cos(PITCH), math.sin(PITCH)))
    cam.location = Vector(target) + d * 6
    look = (Vector(target) - cam.location).to_track_quat('-Z', 'Y')
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = look
    cam_d.ortho_scale = scale
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    bpy.context.view_layer.update()


# ---- the stride: figure.gait's formulas as joint angles ----
def pose(phase, mood, walk):
    m = MOODS[mood]
    legs = []
    for off in (0.0, 0.5):
        f = 2 * math.pi * (phase + off)
        if walk:
            th = m['stride'] * math.sin(f)
            knb = 4 + 55 * max(0.0, math.cos(f + 0.5)) ** 1.6
        else:
            th, knb = (5 if off == 0 else -5), 3
        t = math.radians(th)
        k = math.radians(th - knb)
        foot = -0.6 * k if walk else 0.0
        legs.append((t, k, foot))
    low = 0.0
    for t, k, foot in legs:
        knee = (P['thigh'] * math.sin(t), -P['thigh'] * math.cos(t))
        ank = (knee[0] + P['shin'] * math.sin(k), knee[1] - P['shin'] * math.cos(k))
        for fx in (-0.05, 0.145):             # sole corners under the ankle (heel, toe)
            sz = ank[1] - 0.058 - fx * math.sin(foot)
            low = min(low, sz)
    arms = []
    for off in (0.5, 0.0):
        f = 2 * math.pi * (phase + off)
        a = math.radians((m['swing'] * math.sin(f) if walk else -2) + m['lean'] * 0.4)
        arms.append((a, a + math.radians(32 if walk else 10)))
    bob = 0.0
    return dict(legs=legs, arms=arms, hip=-low + bob, lean=math.radians(m['lean']), head=math.radians(m['head']))


def leg_ik(ax, az):
    """Thigh and shin angles (from straight down, + forward) putting the ankle at (ax, az) from the hip,
    knee bent forward."""
    T, S = P['thigh'], P['shin']
    d = min(T + S - 1e-4, math.hypot(ax, az))
    a = math.atan2(ax, -az)
    al = math.acos(max(-1.0, min(1.0, (T * T + d * d - S * S) / (2 * T * d))))
    t = a + al
    kx, kz = T * math.sin(t), -T * math.cos(t)
    k = math.atan2(ax - kx, -(az - kz))
    return t, k


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def pose_climb(phase, mood):
    """Step over step up stairs that move back and down under a still hip: stance on one step while the
    stairs drop one step, then the foot lifts two steps up to land at the start again."""
    m = CLIMB[mood]
    fx, fz = ANK_F
    legs = []
    for off in (0.0, 0.5):
        u = (phase + off) % 1.0
        if u < 0.5:                              # stance: carried back and down with the stairs
            v = u / 0.5
            ax, az = fx - TREAD * v, fz - RISE * v
        else:                                    # swing: up first, then forward, over the next nose
            v = (u - 0.5) / 0.5
            ax = fx - TREAD + TREAD * smooth((v - 0.12) / 0.78)
            az = fz - RISE + RISE * smooth(v / 0.8) + m['lift'] * math.sin(math.pi * v)
        t, k = leg_ik(ax, az)
        legs.append((t, k, 0.0))
    arms = []
    for off in (0.5, 0.0):
        f = 2 * math.pi * (phase + off)
        a = math.radians(m['swing'] * math.sin(f) + m['lean'] * 0.4)
        arms.append((a, a + math.radians(30)))
    hip = -fz + SOLE_H                           # the near sole sits on z 0 at phase 0
    return dict(legs=legs, arms=arms, hip=hip, lean=math.radians(m['lean']), head=math.radians(m['head']))


def pose_run(phase, mood):
    m = RUN[mood]
    legs = []
    for off in (0.0, 0.5):
        f = 2 * math.pi * (phase + off)
        th = 6 + m['thigh'] * math.sin(f)
        knb = 18 + m['kick'] * max(0.0, math.cos(f + 0.9)) ** 1.3
        t = math.radians(th)
        k = math.radians(th - knb)
        legs.append((t, k, -0.45 * k))
    low = 0.0
    for t, k, foot in legs:
        knee = (P['thigh'] * math.sin(t), -P['thigh'] * math.cos(t))
        ank = (knee[0] + P['shin'] * math.sin(k), knee[1] - P['shin'] * math.cos(k))
        for fx in (-0.05, 0.145):
            low = min(low, ank[1] - 0.058 - fx * math.sin(foot))
    arms = []
    for off in (0.5, 0.0):
        f = 2 * math.pi * (phase + off)
        a = math.radians(m['swing'] * math.sin(f) + m['lean'] * 0.4)
        arms.append((a, a + math.radians(88)))
    bob = 0.025 * abs(math.sin(2 * math.pi * phase))   # a little float between the strides
    return dict(legs=legs, arms=arms, hip=-low + bob, lean=math.radians(m['lean']), head=math.radians(m['head']))


def run_stride(mood):
    """Ground per cycle that keeps a stance foot nearly planted (as figure.stride_length)."""
    m = RUN[mood]
    xs = []
    for th in (6 + m['thigh'], 6 - m['thigh']):
        t, k = math.radians(th), math.radians(th - 18)
        xs.append(P['thigh'] * math.sin(t) + P['shin'] * math.sin(k))
    return 2 * (xs[0] - xs[1]) * 0.92


def apply(q, mood, breathe=0.0):
    hip.location = (0, 0, q['hip'])
    torso_j.rotation_euler = (0, q['lean'], 0)
    head_j.rotation_euler = (0, 0.55 * q['head'] + breathe, 0)   # a 3D head reads its tilt more strongly than the drawing
    for J, (t, k, foot) in zip((near, far), q['legs']):
        J['thigh'].rotation_euler = (0, -t, 0)
        J['knee'].rotation_euler = (0, -(k - t), 0)
        J['ankle'].rotation_euler = (0, foot + k, 0)
    for J, (a, b) in zip((near, far), q['arms']):
        J['shoulder'].rotation_euler = (0, -a - q['lean'], 0)
        J['elbow'].rotation_euler = (0, -(b - a), 0)
    for g, obs in faces.items():
        for ob in obs:
            ob.hide_render = (g != mood)


def project(p):
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(sc, cam, Vector(p))
    return (v.x * sc.render.resolution_x, (1 - v.y) * sc.render.resolution_y)


VIEWS = {
    # name: (aim point, ortho scale, resolution)
    'full': ((0.06, 0, 0.54), 1.3, (1000, 1000)),
    'feet': ((0.05, 0, 0.4), 1.0, (1400, 2000)),   # up to the hips, so its top edge sits above the frame
}
# climbing reaches a step below z 0 and a knee above the hip line: a taller frame
VIEWS_CLIMB = {
    'full': ((0.06, 0, 0.48), 1.5, (1000, 1150)),
    'feet': ((0.05, 0, 0.32), 1.15, (1400, 2000)),
}

os.makedirs(OUT, exist_ok=True)
for name in SETS:
    parts = name.split('-')
    view, mood = parts[0], parts[1]
    gait = parts[2] if len(parts) > 2 and parts[2] in ('run', 'climb') else 'walk'
    walk = not name.endswith('-stand')
    target, scale, res = (VIEWS_CLIMB if gait == 'climb' else VIEWS)[view]
    aim(target, scale, res)
    d = os.path.join(OUT, name)
    if '--skip-existing' in argv and os.path.exists(os.path.join(d, 'meta.json')):
        print('set', name, 'kept'); continue
    os.makedirs(d, exist_ok=True)
    o, top, fwd = project((0, 0, 0)), project((0, 0, 1)), project((1, 0, 0))
    ppu = math.dist(o, top)
    meta = dict(frames=FRAMES if walk else 1, origin=o, ppu=ppu, stride_x=(fwd[0] - o[0]) / ppu,
                stride_y=(fwd[1] - o[1]) / ppu, size=list(res), mood=mood, walk=walk, view=view, gait=gait)
    if gait == 'run':
        meta['stride'] = run_stride(mood)
    if gait == 'climb':
        # the riser in front of the near foot's toe at phase 0; step k's top is at z = RISE * k,
        # its tread from riser - TREAD + TREAD * k to riser + TREAD * k (all move by -2 steps per cycle)
        meta['stairs'] = dict(tread=TREAD, rise=RISE, riser=ANK_F[0] + 0.152 - 0.0, stride=2 * TREAD)
        meta['stride'] = 2 * TREAD
    n = FRAMES if walk else 1
    for i in range(n):
        q = (pose_run(i / n, mood) if gait == 'run' else pose_climb(i / n, mood) if gait == 'climb'
             else pose(i / n, mood, walk))
        apply(q, mood)
        sc.render.filepath = os.path.join(d, f'{i:04d}.png')
        bpy.ops.render.render(write_still=True)
    json.dump(meta, open(os.path.join(d, 'meta.json'), 'w'))
    print('set', name, 'done', meta)
