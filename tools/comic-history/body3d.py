"""body3d.py — the habit Short's 3D close-ups inside the body (docs/habit.md).
Seven sets, each with a day-1 state (0) and a day-100 state (1):
  heart   races at day 1, beats slower and stronger at day 100;
  vessel  narrow with a slow trickle at day 1, wider with a fast stream at day 100;
  muscle  a leg muscle's fibres, dull at day 1, firing pulses at day 100;
  lung    the airway tree and its air sacs: fast shallow breaths at day 1, slow deep ones at day 100;
  knee    femur, tibia and kneecap stepping up: the kneecap wobbles at day 1, glides at day 100
          while the thigh muscle above it fires;
  bone    a cut-away bone's inner lattice: each step sends a load signal up the struts, faint at
          day 1, bright at day 100 (the struts never thicken: bone changes slowly);
  brain   a sheet of neurons: scattered flicker at day 1, slow waves sweeping across at day 100.
Which sets a habit may use, and its accent colour, come from shotcraft/body-subjects.json (the
habit's own organs: jogging opens on the lungs, stairs on the knee, sleep on the brain), so 100-day
videos of different habits look different (repo owner 18/12: "100 day nó giống đang bị lặp lại về
hình ảnh cơ và máu"). Blender draws the plates (EEVEE); habit.py puts the HUD and the words on top.

    blender -b --factory-startup --python tools/comic-history/body3d.py -- \
        BRIEF.json OUT_DIR [--only 1,40,90] [--every N] [--scale 0.5] [--samples 16] [--skip-existing]

Shots of the brief with "scene": "body3d" get plates; the rest are skipped.
A body3d shot: "set" (one of the seven), "state" 0..1 (or "morph": [a, b] to go from a to b during
the shot), "path" the camera's route — orbit (default), crane (rises from below), top (comes down
from above), spiral (circles in hard), slide (tracks sideways past it), through (lung and vessel:
flies down the airway or the vessel) — "orbit" degrees the camera turns (default 10), "push" how far
it moves in (default 0.12, negative pulls out). The day-100 glow takes "habit.accent" (gold, teal,
coral, violet, lime, aqua, magenta, blue), by default the habit's own from body-subjects.json.
Writes OUT_DIR/plate-%05d.jpg with the same frame numbers as habit.py's frames.
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
W, H, FPS = 1080, 1920, 30
SETS = {'heart': Vector((0, 0, 0)), 'vessel': Vector((100, 0, 0)), 'muscle': Vector((200, 0, 0)),
        'lung': Vector((300, 0, 0)), 'knee': Vector((400, 0, 0)), 'bone': Vector((500, 0, 0)),
        'brain': Vector((600, 0, 0)), 'gut': Vector((700, 0, 0))}
# Day-100 accents (shotcraft/body-subjects.json names them); colours below are written for gold
# and acc() turns them into the brief's accent at the same brightness.
ACCENTS = {'gold': (1.0, 0.68, 0.12), 'teal': (0.08, 0.95, 0.78), 'coral': (1.0, 0.36, 0.26),
           'violet': (0.62, 0.36, 1.0), 'lime': (0.55, 1.0, 0.18), 'aqua': (0.18, 0.7, 1.0),
           'magenta': (1.0, 0.28, 0.72), 'blue': (0.32, 0.5, 1.0), 'peach': (1.0, 0.58, 0.42)}
ACCENT = 'gold'
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
SUBJECTS = os.path.join(HERE, '..', '..', 'shotcraft', 'body-subjects.json')


def detail_on():
    """habit.detail (opuscraft.config.json, owner 23/12 "Nâng cả ba loại"), HABIT_DETAIL=0/1 for one run:
    textured tissue, a tissue backdrop in place of black, and day-100 light that keeps its surface."""
    v = os.environ.get('HABIT_DETAIL', '')
    if v != '':
        return v not in ('0', 'false', 'off')
    try:
        with open(os.path.join(HERE, '..', '..', 'opuscraft.config.json'), encoding='utf-8') as fh:
            return bool(json.load(fh).get('habit', {}).get('detail', True))
    except (OSError, ValueError):
        return True


DETAIL = detail_on()
GLOW_MAX = 1.5                      # with detail on, no surface emits more than this: past it AgX goes white


def cap(v, most=GLOW_MAX):
    """A glow strength, squeezed softly under `most` when detail is on (0.4 stays 0.33, 7 becomes 1.4)."""
    return most * (1 - math.exp(-v / most)) if DETAIL and v > 0 else v


def flag(name, default=None):
    if name in ARGV:
        k = ARGV.index(name)
        if k + 1 < len(ARGV) and not ARGV[k + 1].startswith('--'):
            return ARGV[k + 1]
        return True
    return default


def acc(c, k=1.0):
    """A colour written for the gold day-100 look, in the brief's accent at the same brightness."""
    c = tuple(c)
    if ACCENT == 'gold':
        return c
    a = ACCENTS[ACCENT]
    lum = lambda x: 0.3 * x[0] + 0.59 * x[1] + 0.11 * x[2]
    f = k * lum(c[:3]) / max(1e-4, lum(a))
    return tuple(min(1.0, v * f) for v in a) + c[3:]


def habit_kind(brief, table=None):
    """The habit's kind (walk, jog, stairs, ...): habit.kind, else the first kind whose words are in
    habit.daily or the brief's name. Same rule as tools/variety-check.mjs habitKind()."""
    table = table if table is not None else load_subjects()
    h = brief.get('habit', {})
    if h.get('kind') in table.get('habits', {}):
        return h['kind']
    text = f"{h.get('daily', '')} {brief.get('name', '')}".lower()
    for kind, row in table.get('habits', {}).items():
        if any(w in text for w in row.get('match', [])):
            return kind
    return 'other'


def load_subjects():
    try:
        return json.load(open(SUBJECTS))
    except OSError:
        return {'habits': {}}


def accent_of(brief):
    a = brief.get('habit', {}).get('accent')
    if a in ACCENTS:
        return a
    table = load_subjects()
    a = table.get('habits', {}).get(habit_kind(brief, table), {}).get('accent', 'gold')
    return a if a in ACCENTS else 'gold'


def path_eye(target, s, u, ang0, dist0, h0):
    """Where the camera is at u (0..1) through a body3d shot, by the shot's "path"."""
    path = s.get('path', 'orbit')
    orbit = math.radians(float(s.get('orbit', 10)))
    push = float(s.get('push', 0.12))
    e = ease(u)
    ang, dist, h, side = ang0 + orbit * (u - 0.5), dist0 * (1 - push * e), h0, 0.0
    if path == 'crane':                                  # rises from under the subject to eye level
        h = lerp(-0.5 * dist0, 0.3 * dist0, e)
    elif path == 'top':                                  # comes down from above, looking down on it
        h = lerp(0.95 * dist0, 0.2 * dist0, e)
        dist = dist * lerp(0.5, 1.0, e)
    elif path == 'spiral':                               # half a turn while closing in
        ang = ang0 + max(abs(orbit), math.radians(120)) * (u - 0.5) * (1 if orbit >= 0 else -1)
        dist = dist0 * (1 - max(push, 0.32) * e)
        h = lerp(h0 + 0.35 * dist0, h0 - 0.1 * dist0, e)
    elif path == 'slide':                                # tracks sideways past it, no turn
        ang = ang0
        side = lerp(-0.42, 0.42, e) * dist0
    eye = target + Vector((dist * math.sin(ang), -dist * math.cos(ang), h))
    return eye + side * Vector((math.cos(ang), math.sin(ang), 0))


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------ plan (same timing as habit.py)
def plan_shots(brief):
    h = brief['habit']
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import habitstyle                       # the tempo of the brief's sound profile (habit.sound)
    beat = 60.0 / habitstyle.bpm(brief)
    t, out = 0.0, []
    for k, s in enumerate(h['shots']):
        s = dict(s)
        s['t'] = t
        s['dur'] = float(s.get('beats', 2)) * beat
        s['index'] = k
        t += s['dur']
        out.append(s)
    return out, t


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items}
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT') if e in engines)
    scale = float(flag('--scale', 1.0))
    sc.render.resolution_x = int(W * scale)
    sc.render.resolution_y = int(H * scale)
    sc.render.fps = FPS
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 93
    ee = sc.eevee
    ee.taa_render_samples = int(flag('--samples', 16))
    for attr, val in (('use_gtao', True), ('gtao_distance', 0.4), ('use_bloom', True), ('bloom_intensity', 0.09),
                      ('bloom_threshold', 0.9), ('bloom_radius', 6.0), ('use_soft_shadows', True),
                      ('use_ssr', False), ('use_ssr_refraction', False), ('bokeh_max_size', 60.0)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)
    vs = sc.view_settings
    for vt, look in (('AgX', 'AgX - Medium High Contrast'), ('Filmic', 'Medium High Contrast')):
        try:
            vs.view_transform = vt
            try:
                vs.look = look
            except TypeError:
                vs.look = 'None'
            break
        except TypeError:
            continue
    vs.exposure = 0.05 if DETAIL else 0.2
    if DETAIL and hasattr(ee, 'bloom_intensity'):
        ee.bloom_intensity = 0.05
    wd = bpy.data.worlds.new('inside')
    sc.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.012, 0.003, 0.006, 1)
    bg.inputs['Strength'].default_value = 1.0
    return sc


def nodes_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out


def value(nt, name, v):
    n = nt.nodes.new('ShaderNodeValue')
    n.name = name
    n.outputs[0].default_value = v
    return n


def math_node(nt, op, a=None, b=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for k, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[k].default_value = x
        else:
            nt.links.new(x, n.inputs[k])
    return n.outputs[0]


def mix_rgb(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    nt.links.new(fac, n.inputs['Factor'])
    for slot, c in (('A', a), ('B', b)):
        if isinstance(c, tuple):
            n.inputs[slot].default_value = c
        else:
            nt.links.new(c, n.inputs[slot])
    return n.outputs['Result']


def principled(nt, out):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(p.outputs[0], out.inputs[0])
    return p


def set_input(p, names, v):
    for n in names:
        if n in p.inputs:
            p.inputs[n].default_value = v
            return


def link_input(nt, src, p, names):
    for n in names:
        if n in p.inputs:
            nt.links.new(src, p.inputs[n])
            return


def surface(nt, p, col, coords, grain=26.0, vein=None, vein_scale=2.2, vein_fac=0.5, bump=0.35, deep=0.62):
    """Close-up skin for an organ (detail on): cloudy tone, fine grain in the bump, and thin branching
    vessels under the surface in the colour `vein`. `col` is the base colour socket."""
    if not DETAIL:
        return
    big = nt.nodes.new('ShaderNodeTexNoise')
    big.inputs['Scale'].default_value = grain * 0.12
    big.inputs['Detail'].default_value = 3.0
    fine = nt.nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = grain
    fine.inputs['Detail'].default_value = 5.0
    fine.inputs['Roughness'].default_value = 0.62
    for n in (big, fine):
        nt.links.new(coords, n.inputs['Vector'])
    tone = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', big.outputs['Fac'], 0.62),
                     math_node(nt, 'MULTIPLY', fine.outputs['Fac'], 0.38))
    ramp = nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = 0.36, 0.64
    ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = deep, 1.0
    nt.links.new(tone, ramp.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(col, mul.inputs['A'])
    nt.links.new(ramp.outputs['Result'], mul.inputs['B'])
    res = mul.outputs['Result']
    height = fine.outputs['Fac']
    if vein:
        warp = nt.nodes.new('ShaderNodeMix')                # wavy coordinates, so vessels wander
        warp.data_type = 'RGBA'
        warp.inputs['Factor'].default_value = 0.14
        nt.links.new(coords, warp.inputs['A'])
        nt.links.new(big.outputs['Color'], warp.inputs['B'])
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = vein_scale
        nt.links.new(warp.outputs['Result'], vor.inputs['Vector'])
        line = nt.nodes.new('ShaderNodeMapRange')
        line.interpolation_type = 'SMOOTHSTEP'
        line.inputs['From Min'].default_value, line.inputs['From Max'].default_value = 0.012, 0.05
        line.inputs['To Min'].default_value, line.inputs['To Max'].default_value = vein_fac, 0.0
        nt.links.new(vor.outputs['Distance'], line.inputs['Value'])
        res = mix_rgb(nt, line.outputs['Result'], res, vein)
        height = math_node(nt, 'ADD', height, math_node(nt, 'MULTIPLY', line.outputs['Result'], 0.5))
    link_input(nt, res, p, ['Base Color'])
    bm = nt.nodes.new('ShaderNodeBump')
    bm.inputs['Strength'].default_value = bump
    bm.inputs['Distance'].default_value = 0.05
    nt.links.new(height, bm.inputs['Height'])
    link_input(nt, bm.outputs[0], p, ['Normal'])


BACKS = {}                          # set name -> its tissue backdrop (detail on)


def tissue_back(name, coll, m, day1, day100):
    """A wall of out-of-focus tissue that stays behind the subject whatever way the camera turns
    (detail on): soft cells and strands in the set's own colours, lit in the middle, dark at the rim."""
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'SPHERICAL'
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.name = 'shift'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 3.4
    noise.inputs['Detail'].default_value = 4.0
    noise.inputs['Distortion'].default_value = 1.2
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'F1'
    vor.inputs['Scale'].default_value = 9.0
    for n in (noise, vor):
        nt.links.new(mp.outputs[0], n.inputs['Vector'])
    warm = value(nt, 'warm', 0.0)
    col = mix_rgb(nt, warm.outputs[0], day1, acc(day100))
    cells = math_node(nt, 'POWER', math_node(nt, 'SUBTRACT', 1.0, vor.outputs['Distance']), 2.0)
    pat = math_node(nt, 'MULTIPLY', math_node(nt, 'POWER', noise.outputs['Fac'], 1.6), math_node(nt, 'ADD', cells, 0.45))
    lit = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', math_node(nt, 'POWER', grad.outputs['Fac'], 1.5), 2.6), 0.14)
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(col, em.inputs['Color'])
    nt.links.new(math_node(nt, 'MULTIPLY', pat, lit), em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs[0])
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=1.0)
    o = obj_from_bm(name, bm, m, coll, smooth=False)
    return o


def follow(o, cam, dist=17.0):
    """Stand the backdrop squarely behind the view; the pattern slides a little as the camera turns."""
    m = cam.rotation_euler.to_matrix()
    o.location = cam.location + m @ Vector((0, 0, -dist))
    o.rotation_euler = cam.rotation_euler
    e = cam.rotation_euler
    k = 11.0 * max(1.0, 46.0 / cam.data.lens)           # a wide lens sees more of the wall
    o.scale = (k, k, k)
    o.active_material.node_tree.nodes['shift'].inputs['Location'].default_value = (-0.55 * e.z, 0.55 * e.x, 0.0)


def obj_from_bm(name, bm, mat, coll, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if mat:
        me.materials.append(mat)
    return o


def tube_along(name, pts, radius, mat, coll, seg=14, radii=None):
    """A smooth tube through pts (a list of Vectors)."""
    bm = bmesh.new()
    rings = []
    for k, p in enumerate(pts):
        a = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
        a.normalize()
        up = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = a.cross(up).normalized()
        v = a.cross(u).normalized()
        r = radii[k] if radii else radius
        ring = [bm.verts.new(p + r * (math.cos(2 * math.pi * j / seg) * u + math.sin(2 * math.pi * j / seg) * v))
                for j in range(seg)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(seg):
            bm.faces.new((a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]))
    for ring in (rings[0], rings[-1]):
        bm.faces.new(ring if ring is rings[-1] else list(reversed(ring)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mat, coll)


def bezier_pts(ctrl, n=40):
    """Catmull-Rom through the control points."""
    P = [Vector(c) for c in ctrl]
    P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        for s in range(n):
            t = s / n
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


def light(name, kind, loc, energy, color, coll, size=1.0, cutoff=12.0, target=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if hasattr(ld, 'shadow_soft_size'):
        ld.shadow_soft_size = size
    if kind == 'AREA':
        ld.size = size
    if hasattr(ld, 'use_custom_distance'):
        ld.use_custom_distance = True
        ld.cutoff_distance = cutoff
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    coll.objects.link(o)
    if target is not None:
        d = (target - Vector(loc))
        o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o


def camera(name, coll, lens=50):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 200
    o = bpy.data.objects.new(name, cd)
    coll.objects.link(o)
    return o


def look(o, eye, target, roll=0.0):
    o.location = eye
    q = (target - eye).to_track_quat('-Z', 'Y')
    o.rotation_euler = (q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()).to_euler() if roll else q.to_euler()


def motes(name, center, spread, n, coll, color, seed):
    """Glowing specks floating in front of and behind the subject, for depth."""
    m, nt, out = nodes_mat(name + '-mat')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = color
    em.inputs['Strength'].default_value = 3.0
    nt.links.new(em.outputs[0], out.inputs[0])
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    objs = []
    for k in range(n):
        o = bpy.data.objects.new(f'{name}{k}', me)
        o.location = center + Vector((rnd.uniform(-1, 1) * spread.x, rnd.uniform(-1, 1) * spread.y,
                                     rnd.uniform(-1, 1) * spread.z))
        o.scale = [rnd.uniform(0.008, 0.03)] * 3
        o['base'] = list(o.location)
        o['ph'] = rnd.uniform(0, 6.28)
        coll.objects.link(o)
        objs.append(o)
    return objs, m


def glow_disc(name, loc, size, coll, day1=(0.30, 0.03, 0.05, 1), day100=(0.42, 0.22, 0.04, 1)):
    if DETAIL:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        BACKS[name.split('-')[0]] = tissue_back(name, coll, m, day1, day100)
        return m
    m, nt, out = nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'SPHERICAL'
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    warm = value(nt, 'warm', 0.0)
    col = mix_rgb(nt, warm.outputs[0], day1, acc(day100))
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(col, em.inputs['Color'])
    nt.links.new(math_node(nt, 'MULTIPLY', math_node(nt, 'POWER', grad.outputs['Fac'], 2.2), 1.2), em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs[0])
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=1.0)
    o = obj_from_bm(name, bm, m, coll, smooth=False)
    o.location = loc
    o.rotation_euler = (math.radians(90), 0, math.radians(10))
    o.scale = (size, size, size)
    return m


# ------------------------------------------------------------------ the heart
class Heart:
    def __init__(self, coll):
        c = SETS['heart']
        self.c = c
        self.root = bpy.data.objects.new('heart-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.root.rotation_euler = (math.radians(4), math.radians(-14), math.radians(18))
        # muscle: a metaball body, then a mesh
        mb = bpy.data.metaballs.new('heart-mb')
        mb.resolution = 0.045
        mb.render_resolution = 0.045
        mo = bpy.data.objects.new('heart-mbo', mb)
        coll.objects.link(mo)
        for kind, co, size, r, stiff in (
                ('ELLIPSOID', (0.05, 0.0, 0.05), (0.95, 0.8, 0.95), 1.0, 2.0),     # ventricles
                ('ELLIPSOID', (0.22, 0.02, -0.5), (0.62, 0.55, 0.62), 0.95, 2.0),  # toward the apex
                ('ELLIPSOID', (0.38, 0.0, -0.9), (0.3, 0.28, 0.32), 0.8, 2.5),     # apex, merged
                ('BALL', (-0.4, 0.2, 0.72), None, 0.4, 2.0),                       # right atrium
                ('BALL', (0.38, 0.38, 0.78), None, 0.38, 2.0),                     # left atrium
                ('ELLIPSOID', (-0.35, -0.2, 0.15), (0.7, 0.55, 0.8), 0.95, 1.6)):  # right ventricle
            e = mb.elements.new()
            e.type = kind
            e.co = co
            e.radius = r
            e.stiffness = stiff
            if size:
                e.size_x, e.size_y, e.size_z = size
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
        bpy.data.objects.remove(mo)
        self.mat = self.heart_material()
        me.materials.append(self.mat)
        for poly in me.polygons:
            poly.use_smooth = True
        self.body = bpy.data.objects.new('heart', me)
        coll.objects.link(self.body)
        self.body.parent = self.root
        sub = self.body.modifiers.new('sub', 'SUBSURF')
        sub.levels = sub.render_levels = 1
        bm = bmesh.new()
        bm.from_mesh(me)
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        # great vessels
        art = self.vessel_material('artery', (0.62, 0.06, 0.07, 1))
        vein = self.vessel_material('vein', (0.22, 0.1, 0.42, 1))
        for name, ctrl, r, m in (
                ('aorta', [(0.0, 0.05, 0.45), (0.05, 0.05, 1.2), (-0.15, 0.05, 1.75), (-0.65, 0.1, 1.72),
                           (-0.85, 0.2, 1.2), (-0.88, 0.25, 0.7)], 0.15, art),
                ('pulmonary', [(0.3, -0.35, 0.6), (0.42, -0.4, 1.15), (0.75, -0.3, 1.4), (1.05, -0.1, 1.42)], 0.13, vein),
                ('pulmonary2', [(0.42, -0.4, 1.15), (0.2, -0.3, 1.45), (-0.05, -0.25, 1.52)], 0.09, vein),
                ('cava', [(-0.6, 0.25, 0.85), (-0.64, 0.28, 1.4), (-0.66, 0.3, 1.85)], 0.12, vein),
                ('branch1', [(-0.18, 0.05, 1.7), (-0.2, 0.05, 2.0)], 0.06, art),
                ('branch2', [(-0.38, 0.06, 1.74), (-0.42, 0.06, 2.04)], 0.055, art),
                ('branch3', [(-0.58, 0.1, 1.7), (-0.64, 0.1, 1.98)], 0.05, art)):
            if name == 'aorta':                          # see-through, so the blood pushed up it shows
                m = self.vessel_material('aorta-wall', (0.62, 0.06, 0.07, 1))
                set_input(m.node_tree.nodes['Principled BSDF'], ['Alpha'], 0.38)
                m.blend_method = 'BLEND'
                m.show_transparent_back = False
            o = tube_along(name, bezier_pts(ctrl, 18), r, m, coll, seg=18)
            o.parent = self.root
            if name == 'aorta':
                self.aorta = bezier_pts(ctrl, 60)
        # what a beat does: a slug of blood cells pushed up the aorta on each squeeze; on day 100
        # fewer beats push further each (more blood per beat, the slower resting rate it allows)
        cell = ball_mesh('ejected-cell', 2)
        self.cell_mat = self.vessel_material('ejected', (0.85, 0.08, 0.08, 1))
        cell.materials.append(self.cell_mat)
        self.cells = []
        for k in range(34):
            o = bpy.data.objects.new(f'ejected{k}', cell)
            coll.objects.link(o)
            o.parent = self.root
            o['u0'] = k / 34 + rnd_u(k)
            o['off'] = [rnd_u(k + 50) * 0.16 - 0.08, rnd_u(k + 90) * 0.16 - 0.08]
            o.scale = (0.055, 0.055, 0.035)
            self.cells.append(o)
        # coronary vessels: paths raycast onto the surface, glowing at day 100
        self.cor = self.coronary_material()
        rnd = random.Random(3)
        for k, (a0, z0, a1, z1) in enumerate(((-0.3, 0.55, 0.35, -0.95), (0.9, 0.5, 0.55, -0.9),
                                              (-1.4, 0.45, -0.6, -0.7), (2.3, 0.4, 1.6, -0.6),
                                              (0.2, 0.3, -0.25, -0.4), (1.5, 0.3, 1.0, -0.2))):
            pts = []
            for s in range(36):
                u = s / 35
                ang = lerp(a0, a1, u) + 0.15 * math.sin(u * 9 + k)
                z = lerp(z0, z1, u)
                d = Vector((math.sin(ang), -math.cos(ang), 0))
                origin = Vector((0.1, 0.0, z)) + d * 3
                hit = bvh.ray_cast(origin, -d)
                if hit[0] is None:
                    continue
                pts.append(hit[0] + hit[1] * 0.012)
            if len(pts) > 6:
                rr = [0.032 * (1 - 0.6 * j / len(pts)) for j in range(len(pts))]
                o = tube_along(f'coronary{k}', pts, 0.03, self.cor, coll, seg=8, radii=rr)
                o.parent = self.body
        self.cam = camera('heart-cam', coll, lens=58)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 4.0
        self.cam.data.shift_y = 0.16
        tgt = c + Vector((-0.2, 0, 0.35))
        self.target = tgt
        self.key = light('heart-key', 'AREA', c + Vector((-2.6, -3.2, 3.0)), 420, (1.0, 0.86, 0.75), coll, 2.5,
                         target=tgt)
        self.rim = light('heart-rim', 'AREA', c + Vector((2.8, 2.6, 1.6)), 650, (0.45, 0.8, 1.0), coll, 2.0,
                         target=tgt)
        self.fill = light('heart-fill', 'POINT', c + Vector((1.2, -2.5, -1.8)), 120, (1.0, 0.3, 0.25), coll, 1.0)
        self.motes, self.mote_mat = motes('heart-mote', c + Vector((0, 0, 0.3)), Vector((3.0, 2.5, 3.2)), 70, coll,
                                          (1.0, 0.55, 0.35, 1), 11)
        # a soft glow disc behind the heart
        self.backdrop(coll)

    def backdrop(self, coll):
        if DETAIL:
            self.back = glow_disc('heart-back', self.c, 12, coll)
            return
        m, nt, out = nodes_mat('heart-back')
        tc = nt.nodes.new('ShaderNodeTexCoord')
        grad = nt.nodes.new('ShaderNodeTexGradient')
        grad.gradient_type = 'SPHERICAL'
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.9, 0.9, 0.9)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nt.links.new(mp.outputs[0], grad.inputs['Vector'])
        warm = value(nt, 'warm', 0.0)
        col = mix_rgb(nt, warm.outputs[0], (0.30, 0.03, 0.05, 1), acc((0.42, 0.22, 0.04, 1)))
        em = nt.nodes.new('ShaderNodeEmission')
        nt.links.new(col, em.inputs['Color'])
        st = math_node(nt, 'POWER', grad.outputs['Fac'], 2.2)
        nt.links.new(math_node(nt, 'MULTIPLY', st, 1.4), em.inputs['Strength'])
        nt.links.new(em.outputs[0], out.inputs[0])
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=1.0)
        o = obj_from_bm('heart-back', bm, m, coll, smooth=False)
        o.location = self.c + Vector((1.6, 7.0, 0.6))
        o.rotation_euler = (math.radians(90), 0, math.radians(14))
        o.scale = (12, 12, 12)
        self.back = m

    def heart_material(self):
        m, nt, out = nodes_mat('heart-muscle')
        p = principled(nt, out)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 7.0
        noise.inputs['Detail'].default_value = 8.0
        nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
        warm = value(nt, 'warm', 0.0)
        base = mix_rgb(nt, warm.outputs[0], (0.42, 0.03, 0.045, 1), (0.62, 0.07, 0.05, 1))
        dark = mix_rgb(nt, noise.outputs['Fac'], (0.18, 0.01, 0.02, 1), (1, 1, 1, 1))
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 0.55
        nt.links.new(base, mul.inputs['A'])
        nt.links.new(dark, mul.inputs['B'])
        link_input(nt, mul.outputs['Result'], p, ['Base Color'])
        set_input(p, ['Roughness'], 0.32)
        set_input(p, ['Subsurface Weight', 'Subsurface'], 0.25)
        set_input(p, ['Subsurface Radius'], (0.6, 0.12, 0.08))
        set_input(p, ['Coat Weight', 'Clearcoat'], 0.6)
        set_input(p, ['Coat Roughness', 'Clearcoat Roughness'], 0.15)
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.25
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        link_input(nt, bump.outputs[0], p, ['Normal'])
        surface(nt, p, mul.outputs['Result'], tc.outputs['Object'], grain=20.0, vein=(0.20, 0.012, 0.03, 1),
                vein_scale=2.6, vein_fac=0.55, bump=0.45)
        # a rim of light that turns gold on day 100
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.35
        rim = math_node(nt, 'POWER', lw.outputs['Facing'], 3.0)
        glow = value(nt, 'glow', 0.0)
        rimc = mix_rgb(nt, warm.outputs[0], (1.0, 0.15, 0.1, 1), acc((1.0, 0.68, 0.12, 1)))
        link_input(nt, rimc, p, ['Emission Color', 'Emission'])
        link_input(nt, math_node(nt, 'MULTIPLY', rim, glow.outputs[0]), p, ['Emission Strength'])
        return m

    def vessel_material(self, name, color):
        m, nt, out = nodes_mat(name)
        p = principled(nt, out)
        set_input(p, ['Base Color'], color)
        set_input(p, ['Roughness'], 0.28)
        set_input(p, ['Subsurface Weight', 'Subsurface'], 0.2)
        set_input(p, ['Coat Weight', 'Clearcoat'], 0.5)
        return m

    def coronary_material(self):
        m, nt, out = nodes_mat('coronary')
        p = principled(nt, out)
        warm = value(nt, 'warm', 0.0)
        set_input(p, ['Roughness'], 0.3)
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.35, 0.02, 0.03, 1), acc((0.9, 0.45, 0.05, 1))), p, ['Base Color'])
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.9, 0.1, 0.05, 1), acc((1.0, 0.75, 0.2, 1))), p,
                   ['Emission Color', 'Emission'])
        glow = value(nt, 'glow', 0.0)
        link_input(nt, glow.outputs[0], p, ['Emission Strength'])
        return m

    def pose(self, t, lt, s, state):
        rate = lerp(2.25, 1.15, state)                   # beats a second: racing on day 1, slower on day 100
        amp = lerp(0.045, 0.085, state)                  # and a bigger, stronger squeeze
        ph = (t * rate) % 1.0
        squeeze = math.exp(-((ph - 0.08) / 0.07) ** 2) + 0.55 * math.exp(-((ph - 0.3) / 0.06) ** 2)
        k = 1 - amp * squeeze
        self.push_cells(t, rate, amp)
        self.root.scale = (k * (1 + 0.3 * amp * squeeze), k, k * (1 - 0.15 * amp * squeeze))
        jitter = (1 - state) * 0.012
        self.root.location = self.c + Vector((jitter * math.sin(t * 61), 0, jitter * math.cos(t * 47)))
        for mat, glow in ((self.mat, lerp(0.6, 2.2, state) * (0.6 + 0.6 * squeeze)),
                          (self.cor, lerp(0.15, 5.5, state) * (0.55 + 0.7 * squeeze))):
            mat.node_tree.nodes['warm'].outputs[0].default_value = state
            mat.node_tree.nodes['glow'].outputs[0].default_value = cap(glow, 0.42 if mat is self.cor else 0.9)
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = rim_color(state)
        self.rim.data.energy = lerp(650, 900, state) * (1 + 0.25 * squeeze)
        u = lt / max(0.3, s['dur'])
        eye = path_eye(self.target, s, u, math.radians(-24), 8.4, 0.9)
        look(self.cam, eye, self.target)
        self.cam.data.dof.focus_distance = (eye - self.c).length - 0.8
        drift(self.motes, t, 0.12)


    def push_cells(self, t, rate, amp):
        """Move the aorta's cells by the blood pushed so far: a jump on each squeeze, still between."""
        beats = t * rate
        n, ph = math.floor(beats), beats - math.floor(beats)
        step = amp * 5.0                                  # how far one beat moves the column (0..1 of the aorta)
        flow = (n + ease(min(1.0, ph / 0.32))) * step
        pts = self.aorta
        for o in self.cells:
            u = (o['u0'] + flow) % 1.0
            i = u * (len(pts) - 1)
            j = min(len(pts) - 2, int(i))
            p = pts[j].lerp(pts[j + 1], i - j)
            d = (pts[j + 1] - pts[j]).normalized()
            side = d.orthogonal().normalized()
            o.location = p + side * o['off'][0] + d.cross(side) * o['off'][1]
            o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


def rnd_u(k):
    """A fixed pseudo-random number in 0..1 for index k (no shared random state)."""
    return (math.sin(k * 12.9898 + 78.233) * 43758.5453) % 1.0


# ------------------------------------------------------------------ the blood vessel
class Vessel:
    L = 34.0

    def __init__(self, coll):
        c = SETS['vessel']
        self.c = c
        self.wall_mat = self.wall_material()
        bm = bmesh.new()
        rings, seg, n = [], 48, 220
        for i in range(n):
            y = self.L * i / (n - 1)
            ctr = self.center(y)
            ring = []
            for j in range(seg):
                a = 2 * math.pi * j / seg
                wob = 1 + 0.06 * math.sin(a * 3 + y * 0.9) + 0.04 * math.sin(a * 7 - y * 1.7)
                ring.append(bm.verts.new(ctr + Vector((math.cos(a) * wob, 0, math.sin(a) * wob))))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for j in range(seg):
                bm.faces.new((a[j], b[j], b[(j + 1) % seg], a[(j + 1) % seg]))
        self.wall = obj_from_bm('vessel-wall', bm, self.wall_mat, coll)
        self.wall.location = c
        # red cells: a disc with a dimple, many linked copies
        cell = bmesh.new()
        bmesh.ops.create_uvsphere(cell, u_segments=28, v_segments=16, radius=1.0)
        for v in cell.verts:
            r = math.hypot(v.co.x, v.co.y)
            v.co.z *= 0.42 * (0.28 + 0.72 * r ** 1.6)
        me = bpy.data.meshes.new('rbc')
        cell.to_mesh(me)
        cell.free()
        for poly in me.polygons:
            poly.use_smooth = True
        self.cell_mat = self.cell_material()
        me.materials.append(self.cell_mat)
        rnd = random.Random(5)
        self.cells = []
        for k in range(150):
            o = bpy.data.objects.new(f'rbc{k}', me)
            coll.objects.link(o)
            o['y0'] = rnd.uniform(0, self.L)
            o['rad'] = math.sqrt(rnd.uniform(0.0, 1.0)) * 0.72
            o['ang'] = rnd.uniform(0, 6.283)
            o['spin'] = (rnd.uniform(-2, 2), rnd.uniform(-2, 2), rnd.uniform(-2, 2))
            o['rot'] = (rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))
            o['size'] = rnd.uniform(0.15, 0.19)
            o['lag'] = rnd.uniform(0.75, 1.15)
            self.cells.append(o)
        self.cam = camera('vessel-cam', coll, lens=17)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 1.4
        self.cam.data.shift_y = 0.08
        self.lamp = light('vessel-lamp', 'POINT', c, 14, (1.0, 0.75, 0.7), coll, 0.4, cutoff=40)
        self.lamp2 = light('vessel-lamp2', 'POINT', c, 120, (1.0, 0.5, 0.35), coll, 0.6, cutoff=40)

    def center(self, y):
        return Vector((0.55 * math.sin(y * 0.16) + 0.25 * math.sin(y * 0.37 + 1), y, 0.35 * math.sin(y * 0.21 + 2)))

    def wall_material(self):
        m, nt, out = nodes_mat('vessel-wall')
        p = principled(nt, out)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        mp.name = 'flowmap'
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 2.6
        noise.inputs['Detail'].default_value = 10.0
        nt.links.new(mp.outputs[0], noise.inputs['Vector'])
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 3.2
        nt.links.new(mp.outputs[0], vor.inputs['Vector'])
        veins = nt.nodes.new('ShaderNodeMapRange')
        veins.inputs['From Min'].default_value = 0.0
        veins.inputs['From Max'].default_value = 0.018
        veins.inputs['To Min'].default_value = 1.0
        veins.inputs['To Max'].default_value = 0.0
        nt.links.new(vor.outputs['Distance'], veins.inputs['Value'])
        warm = value(nt, 'warm', 0.0)
        base = mix_rgb(nt, warm.outputs[0], (0.32, 0.03, 0.04, 1), (0.55, 0.08, 0.07, 1))
        mixed = mix_rgb(nt, noise.outputs['Fac'], (0.12, 0.01, 0.015, 1), (1, 1, 1, 1))
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 0.6
        nt.links.new(base, mul.inputs['A'])
        nt.links.new(mixed, mul.inputs['B'])
        link_input(nt, mul.outputs['Result'], p, ['Base Color'])
        set_input(p, ['Roughness'], 0.38)
        set_input(p, ['Subsurface Weight', 'Subsurface'], 0.3)
        set_input(p, ['Coat Weight', 'Clearcoat'], 0.25)
        set_input(p, ['Coat Roughness', 'Clearcoat Roughness'], 0.3)
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.35
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        link_input(nt, bump.outputs[0], p, ['Normal'])
        glow = value(nt, 'glow', 0.0)
        link_input(nt, mix_rgb(nt, warm.outputs[0], (1.0, 0.18, 0.12, 1), acc((1.0, 0.62, 0.15, 1))), p,
                   ['Emission Color', 'Emission'])
        mask = nt.nodes.new('ShaderNodeMapRange')
        mask.inputs['From Min'].default_value = 0.45
        mask.inputs['From Max'].default_value = 0.65
        nt.links.new(noise.outputs['Fac'], mask.inputs['Value'])
        link_input(nt, math_node(nt, 'MULTIPLY', math_node(nt, 'MULTIPLY', veins.outputs[0], mask.outputs[0]),
                                 glow.outputs[0]), p, ['Emission Strength'])
        return m

    def cell_material(self):
        m, nt, out = nodes_mat('rbc')
        p = principled(nt, out)
        warm = value(nt, 'warm', 0.0)
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.38, 0.02, 0.03, 1), (0.75, 0.04, 0.04, 1)), p, ['Base Color'])
        set_input(p, ['Roughness'], 0.25)
        set_input(p, ['Subsurface Weight', 'Subsurface'], 0.45)
        set_input(p, ['Subsurface Radius'], (0.5, 0.06, 0.05))
        set_input(p, ['Coat Weight', 'Clearcoat'], 0.7)
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.4
        glow = value(nt, 'glow', 0.0)
        set_input(p, ['Emission Color', 'Emission'], (1.0, 0.25, 0.15, 1))
        link_input(nt, math_node(nt, 'MULTIPLY', math_node(nt, 'POWER', lw.outputs['Facing'], 2.0), glow.outputs[0]),
                   p, ['Emission Strength'])
        return m

    def pose(self, t, lt, s, state):
        R = lerp(0.78, 1.18, state)                      # narrow on day 1, open on day 100
        speed = lerp(2.2, 8.5, state)
        self.wall.scale = (R, 1, R)
        # keep the wall's centre line where it was (the scale is about the set's origin)
        self.wall.location = self.c
        y_cam = 0.6 + speed * 0.0                         # the camera stays; the blood moves past it
        u = lt / max(0.3, s['dur'])
        eye_y = y_cam + 1.4 * ease(u) * float(s.get('push', 0.12)) / 0.12
        ctr = self.center(eye_y)
        eye = self.c + Vector((ctr.x * R, eye_y, ctr.z * R)) + Vector((0.18 * R, 0, -0.12 * R))
        aim = self.center(eye_y + 6.0)
        target = self.c + Vector((aim.x * R, eye_y + 6.0, aim.z * R))
        look(self.cam, eye, target, roll=0.08 * math.sin(t * 0.9))
        self.cam.data.dof.focus_distance = lerp(2.2, 3.2, state)
        self.lamp.location = eye + Vector((0, 1.6, 0.1))
        self.lamp2.location = eye + Vector((0, 4.5, 0))
        self.lamp2.data.energy = lerp(80, 200, state)
        for o in self.cells:
            y = (o['y0'] - speed * o['lag'] * t - eye_y) % (self.L - 5) + eye_y + 1.1
            ctr = self.center(y)
            r = o['rad'] * R
            o.location = self.c + Vector((ctr.x * R + r * math.cos(o['ang']), y, ctr.z * R + r * math.sin(o['ang'])))
            sp = o['spin']
            ro = o['rot']
            o.rotation_euler = (ro[0] + sp[0] * t, ro[1] + sp[1] * t, ro[2] + sp[2] * t)
            o.scale = [o['size']] * 3
        nt = self.wall_mat.node_tree
        nt.nodes['warm'].outputs[0].default_value = state
        nt.nodes['glow'].outputs[0].default_value = cap(lerp(0.0, 1.6, state) * (0.75 + 0.25 * math.sin(t * 9)), 1.1)
        nt.nodes['flowmap'].inputs['Location'].default_value = (0, -0.15 * t * (1 + state), 0)
        cn = self.cell_mat.node_tree
        cn.nodes['warm'].outputs[0].default_value = state
        cn.nodes['glow'].outputs[0].default_value = cap(lerp(0.2, 1.4, state))


# ------------------------------------------------------------------ the leg muscle
class Muscle:
    L = 7.0

    def __init__(self, coll):
        c = SETS['muscle']
        self.c = c
        self.root = bpy.data.objects.new('muscle-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.root.rotation_euler = (math.radians(-8), math.radians(-48), math.radians(-30))
        self.mat = self.fibre_material()
        rnd = random.Random(9)
        centres = [(0.0, 0.0)]
        for ring in (1, 2, 3):
            for k in range(6 * ring):
                a = 2 * math.pi * k / (6 * ring) + ring * 0.3
                centres.append((ring * 0.27 * math.cos(a), ring * 0.27 * math.sin(a)))
        self.fibres = []
        for k, (fx, fz) in enumerate(centres):
            pts, radii = [], []
            bow = rnd.uniform(-0.06, 0.06)
            ph = rnd.uniform(0, 6.28)
            for i in range(60):
                u = i / 59
                x = (u - 0.5) * self.L
                spindle = 0.25 + 0.75 * math.sin(math.pi * u) ** 0.8
                pts.append(Vector((x, fx * spindle + bow * math.sin(math.pi * u), fz * spindle
                                   + 0.03 * math.sin(u * 7 + ph))))
                radii.append(0.135 * (0.35 + 0.65 * math.sin(math.pi * u) ** 0.6) * rnd.uniform(0.92, 1.05))
            o = tube_along(f'fibre{k}', pts, 0.13, self.mat, coll, seg=14, radii=radii)
            o.parent = self.root
            o['ph'] = rnd.uniform(0, 1)
            self.fibres.append(o)
        # tendons at both ends
        tm, tnt, tout = nodes_mat('tendon')
        tp = principled(tnt, tout)
        set_input(tp, ['Base Color'], (0.85, 0.8, 0.72, 1))
        set_input(tp, ['Roughness'], 0.25)
        set_input(tp, ['Coat Weight', 'Clearcoat'], 0.8)
        for sgn in (-1, 1):
            pts = [Vector((sgn * (self.L / 2 - 0.4 + 1.6 * u), 0, 0)) for u in [i / 10 for i in range(11)]]
            o = tube_along(f'tendon{sgn}', pts, 0.12, tm, coll, seg=16,
                           radii=[0.2 * (1 - 0.5 * i / 10) for i in range(11)])
            o.parent = self.root
        self.cam = camera('muscle-cam', coll, lens=40)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 2.8
        self.cam.data.shift_y = 0.14
        self.key = light('muscle-key', 'AREA', c + Vector((-2.5, -3.0, 3.2)), 500, (1.0, 0.88, 0.8), coll, 3.0,
                         target=c)
        self.rim = light('muscle-rim', 'AREA', c + Vector((2.5, 3.0, 1.5)), 700, (0.45, 0.8, 1.0), coll, 3.0,
                         target=c)
        self.back = glow_disc('muscle-back', c + Vector((1.5, 8.0, 0.3)), 16, coll)
        self.motes, _ = motes('muscle-mote', c, Vector((4.5, 3.0, 3.5)), 80, coll, (1.0, 0.6, 0.3, 1), 21)

    def fibre_material(self):
        m, nt, out = nodes_mat('fibre')
        p = principled(nt, out)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        stripes = nt.nodes.new('ShaderNodeTexWave')            # the striations across a fibre
        stripes.wave_type = 'BANDS'
        stripes.bands_direction = 'X'
        stripes.inputs['Scale'].default_value = 5.0
        stripes.inputs['Distortion'].default_value = 6.0
        stripes.inputs['Detail'].default_value = 3.0
        nt.links.new(tc.outputs['Object'], stripes.inputs['Vector'])
        warm = value(nt, 'warm', 0.0)
        base = mix_rgb(nt, warm.outputs[0], (0.36, 0.06, 0.07, 1), (0.62, 0.1, 0.09, 1))
        dark = mix_rgb(nt, stripes.outputs['Fac'], (0.75, 0.75, 0.75, 1), (1, 1, 1, 1))
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        nt.links.new(base, mul.inputs['A'])
        nt.links.new(dark, mul.inputs['B'])
        link_input(nt, mul.outputs['Result'], p, ['Base Color'])
        set_input(p, ['Roughness'], 0.3)
        set_input(p, ['Subsurface Weight', 'Subsurface'], 0.3)
        set_input(p, ['Coat Weight', 'Clearcoat'], 0.6)
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.08
        nt.links.new(stripes.outputs['Fac'], bump.inputs['Height'])
        link_input(nt, bump.outputs[0], p, ['Normal'])
        # pulses of gold that run along the fibres: a moving band in object X
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        phase = value(nt, 'phase', 0.0)
        idn = nt.nodes.new('ShaderNodeObjectInfo')
        x = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', sep.outputs['X'], 0.22), phase.outputs[0])
        x = math_node(nt, 'ADD', x, math_node(nt, 'MULTIPLY', idn.outputs['Random'], 1.0))
        fr = math_node(nt, 'FRACT', x)
        band = math_node(nt, 'POWER', math_node(nt, 'SUBTRACT', 1.0,
                                                math_node(nt, 'ABSOLUTE', math_node(nt, 'SUBTRACT', fr, 0.5))), 18.0)
        glow = value(nt, 'glow', 0.0)
        base_glow = value(nt, 'base_glow', 0.0)
        link_input(nt, mix_rgb(nt, warm.outputs[0], (1.0, 0.2, 0.12, 1), acc((1.0, 0.7, 0.15, 1))), p,
                   ['Emission Color', 'Emission'])
        link_input(nt, math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', band, glow.outputs[0]), base_glow.outputs[0]),
                   p, ['Emission Strength'])
        return m

    def pose(self, t, lt, s, state):
        rate = lerp(0.6, 1.6, state)
        beat = 0.5 + 0.5 * math.sin(t * 2 * math.pi * rate)
        con = lerp(0.01, 0.045, state) * beat
        self.root.scale = (1 - con, 1 + con * 0.8, 1 + con * 0.8)
        nt = self.mat.node_tree
        nt.nodes['warm'].outputs[0].default_value = state
        nt.nodes['glow'].outputs[0].default_value = cap(lerp(0.6, 5.0, state), 0.62)
        nt.nodes['base_glow'].outputs[0].default_value = lerp(0.0, 0.25, state)
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        nt.nodes['phase'].outputs[0].default_value = -t * lerp(0.25, 1.1, state)
        self.rim.data.color = rim_color(state)
        u = lt / max(0.3, s['dur'])
        tgt = self.c + Vector((0, 0, 0.1))
        eye = path_eye(tgt, s, u, math.radians(-12), 7.6, 1.0)
        look(self.cam, eye, tgt)
        self.cam.data.dof.focus_distance = (eye - tgt).length
        drift(self.motes, t, 0.15)


# ------------------------------------------------------------------ shared bits for the newer sets
def unit_rod(name):
    """A cylinder of radius 1 from z=0 to z=1, to be placed between two points with place_rod."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=1.0, radius2=1.0, depth=1.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0, 0, 0.5)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    return me


def place_rod(o, a, b, r):
    d = b - a
    o.location = a
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.scale = (r, r, max(1e-3, d.length))


def ball_mesh(name, subdivisions=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    return me


def lathe(name, profile, sx=1.0, sy=1.0, seg=40):
    """A surface of revolution round z from (z, r) pairs, top to bottom; r 0 closes an end.
    sx, sy squash it into an oval (bones are wider side to side)."""
    bm = bmesh.new()
    rings = []
    for z, r in profile:
        if r <= 0:
            rings.append([bm.verts.new((0, 0, z))])
            continue
        rings.append([bm.verts.new((sx * r * math.cos(2 * math.pi * j / seg), sy * r * math.sin(2 * math.pi * j / seg), z))
                      for j in range(seg)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1:
            for j in range(seg):
                bm.faces.new((a[0], b[(j + 1) % seg], b[j]))
        elif len(b) == 1:
            for j in range(seg):
                bm.faces.new((a[j], a[(j + 1) % seg], b[0]))
        else:
            for j in range(seg):
                bm.faces.new((a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    return me


def meta_mesh(name, elements, coll, res=0.05):
    """A smooth organic mesh from metaball elements (kind, co, size, radius, stiffness)."""
    mb = bpy.data.metaballs.new(name + '-mb')
    mb.resolution = mb.render_resolution = res
    mo = bpy.data.objects.new(name + '-mbo', mb)
    coll.objects.link(mo)
    for kind, co, size, r, stiff in elements:
        e = mb.elements.new()
        e.type = kind
        e.co = co
        e.radius = r
        e.stiffness = stiff
        if size:
            e.size_x, e.size_y, e.size_z = size
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
    bpy.data.objects.remove(mo)
    for poly in me.polygons:
        poly.use_smooth = True
    return me


def tissue_material(name, day1, day100, rough=0.35, sss=0.3, noise_scale=6.0, emit_day100=None, skin=None):
    """Organ surface: day-1 colour to day-100 colour ("warm"), a facing rim that glows ("glow")
    in the day-100 emission colour, and the object's colour (red channel) as a per-object pulse."""
    if DETAIL:                                             # room above the base colour for highlights and grain
        day100 = tuple(v * k for v, k in zip(day100[:3], (0.86, 0.76, 0.70))) + (1,)
    m, nt, out = nodes_mat(name)
    p = principled(nt, out)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = noise_scale
    noise.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    warm = value(nt, 'warm', 0.0)
    base = mix_rgb(nt, warm.outputs[0], day1, day100)
    dark = mix_rgb(nt, noise.outputs['Fac'], (0.55, 0.55, 0.55, 1), (1, 1, 1, 1))
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(base, mul.inputs['A'])
    nt.links.new(dark, mul.inputs['B'])
    link_input(nt, mul.outputs['Result'], p, ['Base Color'])
    set_input(p, ['Roughness'], rough)
    set_input(p, ['Subsurface Weight', 'Subsurface'], sss)
    set_input(p, ['Coat Weight', 'Clearcoat'], 0.45)
    set_input(p, ['Coat Roughness', 'Clearcoat Roughness'], 0.2)
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.2
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    link_input(nt, bump.outputs[0], p, ['Normal'])
    surface(nt, p, mul.outputs['Result'], tc.outputs['Object'], **(skin or {}))
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.4
    rim = math_node(nt, 'POWER', lw.outputs['Facing'], 2.5)
    info = nt.nodes.new('ShaderNodeObjectInfo')
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(info.outputs['Color'], sep.inputs[0])
    glow = value(nt, 'glow', 0.0)
    link_input(nt, mix_rgb(nt, warm.outputs[0], (1.0, 0.22, 0.14, 1), emit_day100 or acc((1.0, 0.68, 0.12, 1))), p,
               ['Emission Color', 'Emission'])
    strength = math_node(nt, 'MULTIPLY', math_node(nt, 'ADD', rim, math_node(nt, 'MULTIPLY', sep.outputs[0], 0.8)),
                         glow.outputs[0])
    link_input(nt, strength, p, ['Emission Strength'])
    return m


def set_mat(m, **vals):
    for k, v in vals.items():
        m.node_tree.nodes[k].outputs[0].default_value = cap(v) if k == 'glow' else v


def lights_for(obj, name, c, coll, target, key=480, rim=700):
    obj.key = light(f'{name}-key', 'AREA', c + Vector((-2.6, -3.2, 3.0)), key, (1.0, 0.88, 0.8), coll, 3.0, target=target)
    obj.rim = light(f'{name}-rim', 'AREA', c + Vector((2.6, 3.0, 1.6)), rim, (0.45, 0.8, 1.0), coll, 3.0, target=target)


# ------------------------------------------------------------------ the lungs (jogging, swimming, breathing)
class Lung:
    def __init__(self, coll):
        c = SETS['lung']
        self.c = c
        self.root = bpy.data.objects.new('lung-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.mat = tissue_material('airway', (0.55, 0.32, 0.34, 1), (0.85, 0.48, 0.5, 1), rough=0.3, sss=0.35,
                                   noise_scale=9.0,
                                    skin=dict(vein=(0.42, 0.05, 0.09, 1), vein_scale=2.0, vein_fac=0.55))
        self.sac_mat = tissue_material('air-sac', (0.5, 0.22, 0.26, 1), (0.95, 0.45, 0.48, 1), rough=0.28, sss=0.5,
                                       noise_scale=4.0,
                                    skin=dict(grain=9.0, vein=(0.50, 0.03, 0.07, 1), vein_scale=2.4, vein_fac=0.65, bump=0.3))
        rnd = random.Random(31)
        self.tips = []
        count = [0]

        def grow(p, d, length, r, depth, first=False):
            end = p + d * length
            bend = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.06 * length
            pts = bezier_pts([p, p + d * length * 0.5 + bend, end], 8)
            o = tube_along(f'airway{count[0]}', pts, r, self.mat, coll, seg=14,
                           radii=[r * (1 - 0.22 * i / (len(pts) - 1)) for i in range(len(pts))])
            o.parent = self.root
            count[0] += 1
            if depth == 0:
                self.tips.append((end, d))
                return
            axis = Vector((0, 1, 0)) if first else Matrix.Rotation(rnd.uniform(0, 6.283), 3, d) @ d.orthogonal().normalized()
            for sgn in (-1, 1):
                nd = (Matrix.Rotation(math.radians(rnd.uniform(30, 44) if not first else 52) * sgn, 3, axis) @ d)
                grow(end, nd.normalized(), length * (0.74 if not first else 0.62), r * 0.72, depth - 1)

        grow(Vector((0, 0, 2.6)), Vector((0, 0, -1)), 1.5, 0.26, 5, first=True)
        sac = ball_mesh('air-sac', 3)
        sac.materials.append(self.sac_mat)
        self.clusters = []
        for k, (end, d) in enumerate(self.tips):
            e = bpy.data.objects.new(f'sacs{k}', None)
            coll.objects.link(e)
            e.parent = self.root
            e.location = end + d * 0.1
            e['ph'] = rnd.uniform(0, 0.25)
            for j in range(11):
                o = bpy.data.objects.new(f'sac{k}-{j}', sac)
                coll.objects.link(o)
                o.parent = e
                v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
                o.location = v * rnd.uniform(0.08, 0.2) + d * 0.08
                o.scale = [rnd.uniform(0.085, 0.13)] * 3
                o.color = (0, 0, 0, 1)
            self.clusters.append(e)
        self.cam = camera('lung-cam', coll, lens=44)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 3.2
        self.cam.data.shift_y = 0.1
        self.target = c + Vector((0, 0, 0.55))
        lights_for(self, 'lung', c, coll, self.target)
        self.back = glow_disc('lung-back', c + Vector((1.2, 8.0, 0.4)), 15, coll, day1=(0.12, 0.05, 0.08, 1),
                              day100=(0.42, 0.22, 0.04, 1))
        self.motes, self.mote_mat = motes('lung-mote', c + Vector((0, 0, 0.5)), Vector((3.2, 2.5, 3.0)), 90, coll,
                                          acc((1.0, 0.75, 0.4, 1)), 41)

    def pose(self, t, lt, s, state):
        rate = lerp(0.95, 0.42, state)                    # breaths a second: fast and shallow -> slow and deep
        depth = lerp(0.1, 0.3, state)
        jitter = (1 - state) * 0.03
        for e in self.clusters:
            b = 0.5 - 0.5 * math.cos(2 * math.pi * (t * rate + e['ph'] * (1 - state)))
            k = 1 + depth * b + jitter * math.sin(t * 37 + e['ph'] * 40)
            e.scale = (k, k, k)
            for o in e.children:
                o.color = (b * state, 0, 0, 1)
        whole = 0.5 - 0.5 * math.cos(2 * math.pi * t * rate)
        self.root.scale = (1 + 0.05 * depth * whole, 1 + 0.03 * depth * whole, 1 + 0.02 * depth * whole)
        set_mat(self.mat, warm=state, glow=lerp(0.15, 0.45, state))
        set_mat(self.sac_mat, warm=state, glow=lerp(0.35, 1.4, state))
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = rim_color(state)
        self.rim.data.energy = lerp(600, 950, state)
        self.mote_mat.node_tree.nodes['Emission'].inputs['Strength'].default_value = lerp(0.6, 4.0, state)
        u = lt / max(0.3, s['dur'])
        if s.get('path') == 'through':                   # down the windpipe to the first fork
            e = ease(u)                                   # from above the windpipe down into the branching tree
            eye = self.c + Vector((0.25, lerp(-1.4, -0.9, e), lerp(5.6, 2.3, e)))
            tgt = self.c + Vector((0.0, 0.0, lerp(1.0, -0.2, e)))
            self.cam.data.lens = 26
        else:
            eye = path_eye(self.target, s, u, math.radians(-14), 8.2, 0.7)
            tgt = self.target
            self.cam.data.lens = 44
        look(self.cam, eye, tgt)
        self.cam.data.dof.focus_distance = (eye - tgt).length
        drift(self.motes, t, 0.12 + 0.1 * state)


# ------------------------------------------------------------------ the knee (stairs, cycling, squats)
class Knee:
    def __init__(self, coll):
        c = SETS['knee']
        self.c = c
        self.root = bpy.data.objects.new('knee-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.bone = tissue_material('knee-bone', (0.62, 0.58, 0.52, 1), (0.9, 0.84, 0.72, 1), rough=0.42, sss=0.15,
                                    noise_scale=5.0,
                                    skin=dict(grain=34.0, vein=(0.36, 0.20, 0.13, 1), vein_scale=1.5, vein_fac=0.32, bump=0.55, deep=0.5))
        self.cart = tissue_material('cartilage', (0.55, 0.62, 0.72, 1), (0.78, 0.88, 0.95, 1), rough=0.12, sss=0.4,
                                    noise_scale=12.0,
                                    skin=dict(grain=18.0, bump=0.2, deep=0.78))
        self.tendon = tissue_material('knee-tendon', (0.75, 0.7, 0.62, 1), (0.95, 0.9, 0.8, 1), rough=0.25, sss=0.2,
                                      noise_scale=14.0, emit_day100=acc((1.0, 0.75, 0.3, 1)))
        bone_me = lambda me: (me.materials.append(self.bone), me)[1]
        # femur: a lathed shaft that flares into the knee, with two rounded condyles below
        femur = bone_me(lathe('femur', [(4.2, 0.0), (4.15, 0.26), (3.0, 0.3), (1.6, 0.31), (1.0, 0.4),
                                         (0.6, 0.56), (0.32, 0.6), (0.18, 0.5), (0.12, 0.0)], 1.3, 1.0))
        self.femur = bpy.data.objects.new('femur', femur)
        coll.objects.link(self.femur)
        self.femur.parent = self.root
        cond = bone_me(ball_mesh('condyle', 3))
        for sgn in (-1, 1):
            o = bpy.data.objects.new(f'condyle{sgn}', cond)
            coll.objects.link(o)
            o.parent = self.root
            o.location = (sgn * 0.33, 0.04, 0.3)
            o.scale = (0.34, 0.5, 0.3)
        self.pivot = bpy.data.objects.new('knee-pivot', None)
        coll.objects.link(self.pivot)
        self.pivot.parent = self.root
        self.pivot.location = (0, 0, 0.0)
        # tibia: a wide flat plateau that narrows into the shin, with the bump the tendon holds
        tibia = bone_me(lathe('tibia', [(-0.1, 0.0), (-0.12, 0.62), (-0.3, 0.66), (-0.6, 0.5), (-1.1, 0.34),
                                         (-2.6, 0.29), (-4.2, 0.27), (-4.25, 0.0)], 1.25, 0.95))
        self.tibia = bpy.data.objects.new('tibia', tibia)
        coll.objects.link(self.tibia)
        self.tibia.parent = self.pivot
        bump = bpy.data.objects.new('tuberosity', cond)
        coll.objects.link(bump)
        bump.parent = self.pivot
        bump.location = (0, -0.34, -0.86)
        bump.scale = (0.17, 0.12, 0.2)
        for sgn in (-1, 1):                               # menisci: two C-shaped cushions on the plateau
            pts = [Vector((sgn * (0.34 - 0.25 * math.cos(a)), 0.02 + 0.25 * math.sin(a), -0.07))
                   for a in [math.radians(x) for x in range(35, 326, 15)]]
            o = tube_along(f'meniscus{sgn}', pts, 0.065, self.cart, coll, seg=12)
            o.parent = self.pivot
        pm = meta_mesh('patella', [('ELLIPSOID', (0, 0, 0), (0.3, 0.13, 0.36), 1.0, 2.0)], coll)
        pm.materials.append(self.cart)
        self.patella = bpy.data.objects.new('patella', pm)
        coll.objects.link(self.patella)
        self.patella.parent = self.root
        rod = unit_rod('knee-rod')
        rod.materials.append(self.tendon)
        self.quad_t = bpy.data.objects.new('quad-tendon', rod)
        self.pat_t = bpy.data.objects.new('patellar-tendon', rod)
        for o in (self.quad_t, self.pat_t):
            coll.objects.link(o)
            o.parent = self.root
        self.caps = []
        if DETAIL:                                        # where a tendon is anchored: a rounded end, not a cut rod
            ball = ball_mesh('tendon-end', 2)
            ball.materials.append(self.tendon)
            for k in range(4):
                o = bpy.data.objects.new(f'tendon-end{k}', ball)
                coll.objects.link(o)
                o.parent = self.root
                self.caps.append(o)
        # the thigh muscle above the kneecap: fibres that fire on the step
        self.fmat = Muscle.fibre_material(self)
        rnd = random.Random(17)
        self.fibres = []
        for k in range(14):
            x0 = rnd.uniform(-0.46, 0.46)
            y0 = rnd.uniform(-0.46, -0.36)
            pts, radii = [], []
            for i in range(24):
                u = i / 23
                z = lerp(3.7, 1.15, u)
                sp = math.sin(math.pi * lerp(0.05, 0.95, u)) ** 0.7
                pts.append(Vector((x0 * (0.45 + 0.55 * sp), y0 - 0.22 * sp, z)))
                radii.append(0.14 * (0.35 + 0.65 * sp) * rnd.uniform(0.9, 1.1))
            o = tube_along(f'quad{k}', pts, 0.1, self.fmat, coll, seg=12, radii=radii)
            o.parent = self.root
            self.fibres.append(o)
        # what a step does: cartilage has no blood supply; joint fluid is squeezed out when the knee
        # is loaded and soaks back in when it lets go. Beads of fluid breathe in and out of the gap.
        drop = ball_mesh('joint-fluid', 2)
        self.fluid_mat = tissue_material('joint-fluid', (0.45, 0.55, 0.7, 1), (0.75, 0.9, 1.0, 1), rough=0.05,
                                         sss=0.6, noise_scale=20.0, emit_day100=acc((1.0, 0.78, 0.35, 1)))
        drop.materials.append(self.fluid_mat)
        self.fluid = []
        for k in range(46):
            o = bpy.data.objects.new(f'fluid{k}', drop)
            coll.objects.link(o)
            o.parent = self.root
            o['a'] = rnd.uniform(0, 2 * math.pi)
            o['z'] = rnd.uniform(-0.12, 0.2)
            o['r'] = rnd.uniform(0.0, 1.0)
            o['day1'] = 1.0 if k % 3 == 0 else 0.0           # day 1: a third of the fluid moving
            self.fluid.append(o)
        self.cam = camera('knee-cam', coll, lens=46)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 3.5
        self.cam.data.shift_y = 0.12
        self.target = c + Vector((0, 0, 0.45))
        lights_for(self, 'knee', c, coll, self.target)
        self.back = glow_disc('knee-back', c + Vector((1.5, 8.5, 0.4)), 16, coll, day1=(0.1, 0.06, 0.1, 1))
        self.motes, _ = motes('knee-mote', c + Vector((0, 0, 0.5)), Vector((3.5, 2.5, 3.5)), 70, coll,
                              acc((1.0, 0.7, 0.35, 1)), 23)

    def pose(self, t, lt, s, state):
        rate = lerp(0.7, 1.05, state)                     # steps a second
        ph = (t * rate) % 1.0
        bend = math.radians(lerp(14, 62, 0.5 - 0.5 * math.cos(2 * math.pi * ph)))
        self.pivot.rotation_euler = (bend, 0, 0)
        wob = (1 - state) * 0.09 * math.sin(t * 13.0) + (1 - state) * 0.05 * math.sin(t * 29.0)
        rot = Matrix.Rotation(bend * 0.5, 3, 'X')
        pat = rot @ Vector((0, -0.6, 0.36)) + Vector((wob, 0, 0))
        self.patella.location = pat
        self.patella.rotation_euler = (bend * 0.5, 0, wob * 2.5)
        quad = Vector((0, -0.5, 1.25))
        place_rod(self.quad_t, quad, pat + Vector((0, 0.02, 0.3)), 0.11)
        tub = Matrix.Rotation(bend, 3, 'X') @ Vector((0, -0.42, -0.86))
        place_rod(self.pat_t, pat + rot @ Vector((0, 0.02, -0.3)), tub, 0.095)
        ends = (quad, pat + Vector((0, 0.02, 0.3)), pat + rot @ Vector((0, 0.02, -0.3)), tub)
        for o, at, r in zip(self.caps, ends, (0.112, 0.112, 0.097, 0.097)):
            o.location = at
            o.scale = (r, r, r * 1.25)
        load = 0.5 - 0.5 * math.cos(2 * math.pi * ph)        # 1 = knee bent and loaded, 0 = let go
        for o in self.fluid:
            seen = 1.0 if o['day1'] else state
            r = lerp(0.18, 0.95, o['r'] * 0.3 + 0.7 * load) * (1 + 0.15 * o['r'])   # out when loaded, in on release
            o.location = (r * 1.25 * math.cos(o['a']), 0.05 + r * math.sin(o['a']), o['z'] - 0.04 * load)
            o.scale = [lerp(0.0, 0.05, seen) * (0.7 + 0.6 * (1 - load))] * 3
            o.color = (0.3 + 0.7 * (1 - load), 0, 0, 1)
        set_mat(self.fluid_mat, warm=state, glow=lerp(0.6, 2.4, state))
        strain = (1 - state) * (0.5 + 0.5 * math.sin(2 * math.pi * ph))
        self.quad_t.color = self.pat_t.color = (strain, 0, 0, 1)
        set_mat(self.bone, warm=state, glow=lerp(0.05, 0.15, state))
        set_mat(self.cart, warm=state, glow=lerp(0.15, 0.7, state))
        set_mat(self.tendon, warm=state, glow=lerp(1.6, 1.2, state))
        nt = self.fmat.node_tree
        nt.nodes['warm'].outputs[0].default_value = state
        nt.nodes['glow'].outputs[0].default_value = cap(lerp(0.4, 5.0, state), 0.62)
        nt.nodes['base_glow'].outputs[0].default_value = lerp(0.0, 0.2, state)
        nt.nodes['phase'].outputs[0].default_value = -t * lerp(0.25, 1.2, state)
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = rim_color(state)
        u = lt / max(0.3, s['dur'])
        eye = path_eye(self.target, s, u, math.radians(-62), 8.0, 0.8)
        look(self.cam, eye, self.target)
        self.cam.data.dof.focus_distance = (eye - self.target).length
        drift(self.motes, t, 0.12)


# ------------------------------------------------------------------ inside a bone (jogging, stairs, strength)
class Bone:
    R, L = 1.15, 5.2

    def __init__(self, coll):
        c = SETS['bone']
        self.c = c
        self.root = bpy.data.objects.new('bone-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.root.rotation_euler = (0, math.radians(-8), math.radians(14))
        self.shell = tissue_material('cortex', (0.55, 0.52, 0.48, 1), (0.88, 0.82, 0.7, 1), rough=0.55, sss=0.1,
                                     noise_scale=3.0,
                                    skin=dict(grain=30.0, vein=(0.36, 0.20, 0.13, 1), vein_scale=1.4, vein_fac=0.35, bump=0.6, deep=0.48))
        self.strut = self.strut_material()
        bm = bmesh.new()                                  # the hard outer wall, cut open at the front
        rings, seg = [], 40
        for i in range(30):
            z = -self.L / 2 + self.L * i / 29
            ring = []
            for j in range(seg + 1):
                a = math.radians(-20) + math.radians(220) * j / seg
                ring.append(bm.verts.new((self.R * 1.08 * math.cos(a), self.R * 1.08 * math.sin(a), z)))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for j in range(seg):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        sh = obj_from_bm('cortex', bm, self.shell, coll)
        sh.parent = self.root
        sol = sh.modifiers.new('thick', 'SOLIDIFY')
        sol.thickness = 0.22
        rnd = random.Random(7)
        pts = []
        while len(pts) < 150:
            p = Vector((rnd.uniform(-1, 1) * self.R, rnd.uniform(-1, 1) * self.R, rnd.uniform(-0.5, 0.5) * self.L))
            if math.hypot(p.x, p.y) < self.R * 0.95 and all((p - q).length > 0.32 for q in pts):
                pts.append(p)
        rod = unit_rod('strut')
        rod.materials.append(self.strut)
        node = ball_mesh('strut-node', 2)
        node.materials.append(self.strut)
        seen = set()
        self.struts = []
        for i, p in enumerate(pts):
            near = sorted(range(len(pts)), key=lambda j: (pts[j] - p).length)[1:4]
            for j in near:
                key = (min(i, j), max(i, j))
                if key in seen:
                    continue
                seen.add(key)
                o = bpy.data.objects.new(f'strut{len(self.struts)}', rod)
                coll.objects.link(o)
                o.parent = self.root
                place_rod(o, p, pts[j], rnd.uniform(0.045, 0.07))
                o['z'] = (p.z + pts[j].z) / 2
                o['base'] = list(o.scale)
                self.struts.append(o)
            o = bpy.data.objects.new(f'node{i}', node)
            coll.objects.link(o)
            o.parent = self.root
            o.location = p
            o.scale = [0.085] * 3
            o['z'] = p.z
            o['base'] = list(o.scale)
            self.struts.append(o)
        self.cam = camera('bone-cam', coll, lens=36)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 2.8
        self.cam.data.shift_y = 0.08
        self.target = c
        lights_for(self, 'bone', c, coll, self.target, key=420, rim=650)
        self.inner = light('bone-inner', 'POINT', c + Vector((0, 0.3, 0)), 60, (1.0, 0.85, 0.7), coll, 0.8)
        self.back = glow_disc('bone-back', c + Vector((1.0, 9.0, 0.3)), 16, coll, day1=(0.08, 0.07, 0.1, 1))
        self.motes, _ = motes('bone-mote', c, Vector((3.0, 2.5, 3.5)), 60, coll, acc((1.0, 0.8, 0.45, 1)), 29)

    def strut_material(self):
        m, nt, out = nodes_mat('strut')
        p = principled(nt, out)
        warm = value(nt, 'warm', 0.0)
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.5, 0.48, 0.45, 1), (0.9, 0.85, 0.74, 1)), p, ['Base Color'])
        if DETAIL:
            tc = nt.nodes.new('ShaderNodeTexCoord')
            surface(nt, p, mix_rgb(nt, warm.outputs[0], (0.5, 0.48, 0.45, 1), (0.74, 0.62, 0.48, 1)), tc.outputs['Object'],
                    grain=5.0, bump=0.5, deep=0.45)
        set_input(p, ['Roughness'], 0.4)
        set_input(p, ['Subsurface Weight', 'Subsurface'], 0.2)
        info = nt.nodes.new('ShaderNodeObjectInfo')
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(info.outputs['Color'], sep.inputs[0])
        glow = value(nt, 'glow', 0.0)
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.6, 0.75, 1.0, 1), acc((1.0, 0.72, 0.2, 1))), p,
                   ['Emission Color', 'Emission'])
        link_input(nt, math_node(nt, 'MULTIPLY', sep.outputs[0], glow.outputs[0]), p, ['Emission Strength'])
        return m

    def pose(self, t, lt, s, state):
        rate = lerp(0.8, 1.15, state)                     # one load signal per step, running up the bone
        ph = (t * rate) % 1.0
        front = lerp(-0.6, 0.6, ph) * self.L
        width = lerp(0.35, 0.8, state)
        thick = lerp(0.9, 1.1, state)                      # what loading does: new bone laid down (kept slight)
        for o in self.struts:
            d = (o['z'] - front) / width
            hit = math.exp(-d * d)
            o.color = (hit, 0, 0, 1)
            b = o['base']
            k = thick * (1 + 0.12 * hit)
            o.scale = (b[0] * k, b[1] * k, b[2] if b[2] != b[0] else b[2] * k)
        set_mat(self.strut, warm=state, glow=lerp(0.5, 7.0, state))
        if DETAIL:                                        # the signal colours the struts, their bone still shows
            self.strut.node_tree.nodes['glow'].outputs[0].default_value = lerp(0.35, 0.62, state)
        set_mat(self.shell, warm=state, glow=lerp(0.05, 0.6, state))
        self.inner.data.energy = lerp(40, 160, state)
        self.inner.data.color = rim_color(state)
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = rim_color(state)
        u = lt / max(0.3, s['dur'])
        eye = path_eye(self.target, s, u, math.radians(-18), 7.4, 0.6)
        look(self.cam, eye, self.target)
        self.cam.data.dof.focus_distance = (eye - self.target).length - 0.4
        drift(self.motes, t, 0.1)


# ------------------------------------------------------------------ the brain (sleep, calm, learning)
class Brain:
    def __init__(self, coll):
        c = SETS['brain']
        self.c = c
        self.root = bpy.data.objects.new('brain-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.cell = tissue_material('neuron', (0.32, 0.3, 0.5, 1), (0.6, 0.52, 0.85, 1), rough=0.3, sss=0.4,
                                    noise_scale=8.0)
        self.wire = tissue_material('dendrite', (0.25, 0.24, 0.38, 1), (0.45, 0.4, 0.65, 1), rough=0.35, sss=0.3,
                                    noise_scale=20.0)
        rnd = random.Random(13)
        self.cells = []
        while len(self.cells) < 34:
            x, z = rnd.uniform(-2.3, 2.3), rnd.uniform(-3.2, 3.2)
            p = Vector((x, 0.35 * math.sin(x * 1.3) + 0.25 * math.cos(z * 0.9) + rnd.uniform(-0.3, 0.3), z))
            if all((p - q).length > 0.75 for q in self.cells):
                self.cells.append(p)
        body = ball_mesh('soma', 3)
        body.materials.append(self.cell)
        self.somas = []
        for p in self.cells:
            o = bpy.data.objects.new('soma', body)
            coll.objects.link(o)
            o.parent = self.root
            o.location = p
            o.scale = (rnd.uniform(0.13, 0.19), rnd.uniform(0.11, 0.15), rnd.uniform(0.15, 0.22))
            self.somas.append(o)
        self.links = []
        seen = set()
        for i, p in enumerate(self.cells):
            for j in sorted(range(len(self.cells)), key=lambda j: (self.cells[j] - p).length)[1:4]:
                key = (min(i, j), max(i, j))
                if key in seen:
                    continue
                seen.add(key)
                q = self.cells[j]
                mid = (p + q) / 2 + Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.35, 0.35), rnd.uniform(-0.2, 0.2)))
                pts = bezier_pts([p, mid, q], 10)
                o = tube_along(f'dendrite{len(self.links)}', pts, 0.03, self.wire, coll, seg=8,
                               radii=[0.045 - 0.025 * math.sin(math.pi * k / (len(pts) - 1)) for k in range(len(pts))])
                o.parent = self.root
                self.links.append((i, j, pts, o))
        bead = ball_mesh('signal', 2)
        bm_, bnt, bout = nodes_mat('signal')
        em = bnt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = acc((1.0, 0.8, 0.4, 1))
        em.inputs['Strength'].default_value = 6.0
        bnt.links.new(em.outputs[0], bout.inputs[0])
        bead.materials.append(bm_)
        self.bead_mat = bm_
        self.beads = []
        for k in range(70):
            o = bpy.data.objects.new(f'signal{k}', bead)
            coll.objects.link(o)
            o.parent = self.root
            o['link'] = rnd.randrange(len(self.links))
            o['off'] = rnd.uniform(0, 1)
            o['spd'] = rnd.uniform(0.6, 1.6)
            self.beads.append(o)
        self.cam = camera('brain-cam', coll, lens=40)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 2.4
        self.cam.data.shift_y = 0.06
        self.target = c + Vector((0, 0, 0.2))
        lights_for(self, 'brain', c, coll, self.target, key=360, rim=620)
        self.back = glow_disc('brain-back', c + Vector((0.8, 8.0, 0.2)), 16, coll, day1=(0.06, 0.05, 0.12, 1),
                              day100=(0.3, 0.2, 0.42, 1))
        self.motes, _ = motes('brain-mote', c, Vector((3.5, 2.5, 4.0)), 70, coll, acc((0.9, 0.8, 1.0, 1)), 37)

    def pose(self, t, lt, s, state):
        # day 1: each cell flickers on its own; day 100: one slow wave sweeps the sheet
        wave_x = ((t * 0.35) % 1.0) * 6.4 - 3.2
        for k, (o, p) in enumerate(zip(self.somas, self.cells)):
            flick = max(0.0, math.sin(t * (7 + k % 5) + k * 2.1)) ** 6
            wave = math.exp(-((p.x - wave_x) / 0.8) ** 2)
            o.color = (lerp(flick, wave, state), 0, 0, 1)
        for o in self.beads:
            i, j, pts, _ = self.links[o['link']]
            if state > 0.5:                               # beads travel with the wave
                u = min(0.999, max(0.0, (wave_x - self.cells[i].x + 1.0) / 2.0 + o['off'] * 0.2))
            else:
                u = (t * o['spd'] * 0.9 + o['off']) % 1.0
            p = pts[int(u * (len(pts) - 1))]
            o.location = p
            o.scale = [lerp(0.03, 0.055, state)] * 3
        self.bead_mat.node_tree.nodes['Emission'].inputs['Strength'].default_value = lerp(2.5, 8.0, state)
        set_mat(self.cell, warm=state, glow=lerp(1.2, 4.0, state))
        set_mat(self.wire, warm=state, glow=lerp(0.1, 0.8, state))
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = rim_color(state)
        u = lt / max(0.3, s['dur'])
        eye = path_eye(self.target, s, u, math.radians(-10), 8.6, 0.5)
        look(self.cam, eye, self.target)
        self.cam.data.dof.focus_distance = (eye - self.target).length
        drift(self.motes, t, 0.15)


class Gut:
    """Stomach and coiled intestines, with food moving through and gut bacteria that
    light up on day 100 (a high-fibre meal feeds them); day 1 is slow and dim."""
    def __init__(self, coll):
        c = SETS['gut']
        self.c = c
        self.root = bpy.data.objects.new('gut-root', None)
        coll.objects.link(self.root)
        self.root.location = c
        self.stomach_mat = tissue_material('stomach-wall', (0.42, 0.14, 0.14, 1), (0.82, 0.4, 0.26, 1),
                                           rough=0.32, sss=0.45, noise_scale=5.0,
                                    skin=dict(vein=(0.36, 0.05, 0.07, 1), vein_scale=2.0, vein_fac=0.5))
        self.gut_mat = tissue_material('gut-wall', (0.38, 0.12, 0.14, 1), (0.85, 0.44, 0.28, 1),
                                       rough=0.34, sss=0.4, noise_scale=7.0,
                                    skin=dict(vein=(0.36, 0.05, 0.07, 1), vein_scale=2.6, vein_fac=0.5))
        # stomach pouch
        s_ctrl = [Vector((x, y, z)) for x, y, z in (
            (-0.35, 0.20, 2.10), (0.02, 0.26, 1.98), (0.30, 0.30, 1.60), (0.55, 0.30, 1.05),
            (0.46, 0.28, 0.55), (0.06, 0.24, 0.28), (-0.38, 0.22, 0.42), (-0.56, 0.22, 0.80))]
        self.stomach_pts = bezier_pts(s_ctrl, 34)
        radii = [0.10 + 0.30 * math.sin(math.pi * k / (len(self.stomach_pts) - 1)) ** 0.8
                 for k in range(len(self.stomach_pts))]
        o = tube_along('stomach', self.stomach_pts, 0.3, self.stomach_mat, coll, seg=20, radii=radii)
        o.parent = self.root
        # esophagus feeding in
        eso = [Vector((-0.32, 0.20, 2.75)), Vector((-0.35, 0.20, 2.35)), self.stomach_pts[0]]
        o = tube_along('esophagus', bezier_pts(eso, 12), 0.11, self.stomach_mat, coll, seg=14)
        o.parent = self.root
        # coiled intestines
        pts = []
        z0, pitch, half, rows = -0.22, 0.42, 1.42, 4
        for r in range(rows):
            z = z0 - r * pitch
            xs = [(-half + 2 * half * k / 26) for k in range(27)]
            if r % 2:
                xs = xs[::-1]
            for x in xs:
                pts.append(Vector((x, 0.14 * math.sin(1.3 * x + r * 1.2), z)))
            if r < rows - 1:
                edge = half if r % 2 == 0 else -half
                sgn = 1 if r % 2 == 0 else -1
                for k in range(1, 7):
                    a = math.pi * k / 6
                    pts.append(Vector((edge + sgn * 0.34 * math.sin(a), 0.1, z - pitch * (k / 6))))
        self.gut_pts = pts
        o = tube_along('intestines', pts, 0.19, self.gut_mat, coll, seg=14)
        o.parent = self.root
        # inner coil for depth
        inner = []
        for r in range(2):
            z = -0.55 - r * 0.36
            xs = [(-0.82 + 1.64 * k / 16) for k in range(17)]
            if r:
                xs = xs[::-1]
            for x in xs:
                inner.append(Vector((x, 0.42, z)))
            if r == 0:
                for k in range(1, 5):
                    inner.append(Vector((0.82 + 0.2 * math.sin(math.pi * k / 4), 0.42, z - 0.36 * k / 4)))
        self.inner_pts = inner
        o = tube_along('inner-gut', inner, 0.12, self.gut_mat, coll, seg=12)
        o.parent = self.root
        # food particles along stomach + intestines
        self.path = self.stomach_pts[::2] + self.gut_pts[::3]
        bead = ball_mesh('food-bit', 2)
        bm_, bnt, bout = nodes_mat('food-bit-mat')
        em = bnt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = acc((1.0, 0.72, 0.3, 1))
        em.inputs['Strength'].default_value = 2.0
        bnt.links.new(em.outputs[0], bout.inputs[0])
        bead.materials.append(bm_)
        self.food_mat = bm_
        rnd = random.Random(41)
        self.beads = []
        for k in range(30):
            o = bpy.data.objects.new(f'food{k}', bead)
            coll.objects.link(o)
            o.parent = self.root
            o['off'] = rnd.random()
            o['spd'] = rnd.uniform(0.7, 1.4)
            self.beads.append(o)
        # gut bacteria in the lower coils: small, dim on day 1, abundant and bright on day 100
        bac = ball_mesh('bacterium', 1)
        bam, bant, baout = nodes_mat('bacteria-mat')
        em2 = bant.nodes.new('ShaderNodeEmission')
        em2.inputs['Color'].default_value = acc((0.55, 1.0, 0.55, 1))
        em2.inputs['Strength'].default_value = 4.0
        bant.links.new(em2.outputs[0], baout.inputs[0])
        bac.materials.append(bam)
        self.bac_mat = bam
        self.bacs = []
        for k in range(46):
            o = bpy.data.objects.new(f'bac{k}', bac)
            coll.objects.link(o)
            o.parent = self.root
            p = self.gut_pts[rnd.randrange(len(self.gut_pts) // 3, len(self.gut_pts))]
            o.location = p + Vector((rnd.uniform(-0.15, 0.15), -0.2 + rnd.uniform(-0.08, 0.08), rnd.uniform(-0.12, 0.12)))
            o['ph'] = rnd.uniform(0, 6.28)
            self.bacs.append(o)
        self.cam = camera('gut-cam', coll, lens=38)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 2.6
        self.cam.data.shift_y = 0.05
        self.target = c + Vector((0, 0, 0.15))
        lights_for(self, 'gut', c, coll, self.target, key=380, rim=640)
        self.back = glow_disc('gut-back', c + Vector((0.7, 8.0, 0.1)), 16, coll, day1=(0.07, 0.03, 0.04, 1),
                              day100=(0.35, 0.16, 0.08, 1))
        self.motes, _ = motes('gut-mote', c, Vector((3.5, 2.5, 4.0)), 60, coll, acc((1.0, 0.8, 0.5, 1)), 43)

    def pose(self, t, lt, s, state):
        n = len(self.path)
        shown = int(round(lerp(10, 30, state)))
        for k, o in enumerate(self.beads):
            if k >= shown:
                o.hide_render = True
                continue
            o.hide_render = False
            u = (t * o['spd'] * lerp(0.06, 0.18, state) + o['off']) % 1.0
            p = self.path[int(u * (n - 1))]
            o.location = p + Vector((0, -0.08, 0))
            o.scale = [lerp(0.045, 0.065, state)] * 3
        self.food_mat.node_tree.nodes['Emission'].inputs['Strength'].default_value = lerp(1.5, 6.0, state)
        self.bac_mat.node_tree.nodes['Emission'].inputs['Strength'].default_value = lerp(0.4, 5.5, state)
        for o in self.bacs:
            pulse = 0.75 + 0.25 * math.sin(t * 3.0 + o['ph'])
            sc = lerp(0.012, 0.055, state) * pulse
            o.scale = (sc, sc * 0.6, sc)
        set_mat(self.stomach_mat, warm=state, glow=lerp(0.8, 3.0, state))
        set_mat(self.gut_mat, warm=state, glow=lerp(0.7, 2.8, state))
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = rim_color(state)
        u = lt / max(0.3, s['dur'])
        eye = path_eye(self.target, s, u, math.radians(-12), 9.4, 0.55)
        look(self.cam, eye, self.target)
        self.cam.data.dof.focus_distance = (eye - self.target).length
        drift(self.motes, t, 0.15)


def rim_color(state):
    """The rim light: cool blue on day 1, the accent (gold by default) on day 100."""
    hot = acc((1.0, 0.72, 0.3))
    return tuple(lerp(a, b, state) for a, b in zip((0.45, 0.8, 1.0), hot))


def drift(objs, t, amp):
    for o in objs:
        b = Vector(o['base'])
        o.location = b + Vector((amp * math.sin(t * 0.7 + o['ph']), amp * math.cos(t * 0.5 + o['ph']),
                                 amp * 1.5 * math.sin(t * 0.4 + 2 * o['ph'])))


# ------------------------------------------------------------------ main
def main():
    brief_path, out_dir = ARGV[0], ARGV[1]
    os.makedirs(out_dir, exist_ok=True)
    brief = json.load(open(brief_path))
    shots, end = plan_shots(brief)
    sc = reset()
    global ACCENT
    ACCENT = accent_of(brief)
    kinds = {'heart': Heart, 'vessel': Vessel, 'muscle': Muscle, 'lung': Lung, 'knee': Knee, 'bone': Bone,
             'brain': Brain, 'gut': Gut}
    used = {x.get('set', 'heart') for x in shots if x.get('scene') == 'body3d'}
    bad = used - set(kinds)
    if bad:
        raise SystemExit(f'unknown body3d set(s) {sorted(bad)}: use {", ".join(kinds)}')
    colls, sets = {}, {}
    for name in sorted(used):                     # only the sets this brief shows are built
        cl = bpy.data.collections.new(name)
        sc.collection.children.link(cl)
        colls[name] = cl
        sets[name] = kinds[name](cl)
    count = int(round(end * FPS))
    want = None
    if flag('--only'):
        want = {int(x) for x in str(flag('--only')).split(',')}
    every = int(flag('--every', 1))
    for n in range(count):
        if want is not None and n + 1 not in want:
            continue
        if want is None and n % every:
            continue
        t = n / FPS
        s = next((x for x in shots if t < x['t'] + x['dur']), shots[-1])
        if s.get('scene') != 'body3d':
            continue
        path = os.path.join(out_dir, f'plate-{n + 1:05d}.jpg')
        if flag('--skip-existing') and os.path.exists(path):
            continue
        lt = t - s['t']
        if 'morph' in s:
            a, b = s['morph']
            state = lerp(a, b, ease(lt / max(0.3, s['dur'] * 0.85)))
        else:
            state = float(s.get('state', 0))
        name = s.get('set', 'heart')
        for k, cl in colls.items():
            cl.hide_render = k != name
        sets[name].pose(t, lt, s, state)
        if name in BACKS:
            follow(BACKS[name], sets[name].cam)
        if DETAIL and hasattr(sets[name], 'rim'):       # the bright day-100 rim must not eat the edge
            sets[name].rim.data.energy *= lerp(1.0, 0.62, state) if name in ('heart', 'lung') else 1.0
        sc.camera = sets[name].cam
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'plate {n + 1}/{count} {name} state {state:.2f}', flush=True)


main()
