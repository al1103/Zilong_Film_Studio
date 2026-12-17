"""body3d.py — the habit Short's 3D close-ups inside the body (docs/habit.md):
a beating heart, the inside of a blood vessel with red cells flowing past, and a
leg muscle's fibres firing. Each set has a day-1 state (0) and a day-100 state
(1): the heart races at day 1 and beats slower and stronger at day 100, the
vessel is narrow with a slow trickle at day 1 and wider with a fast stream at day
100, the muscle is dull at day 1 and fires gold pulses at day 100. Blender draws
the plates (EEVEE); habit.py puts the HUD and the words on top.

    blender -b --factory-startup --python tools/comic-history/body3d.py -- \
        BRIEF.json OUT_DIR [--only 1,40,90] [--every N] [--scale 0.5] [--samples 16] [--skip-existing]

Shots of the brief with "scene": "body3d" get plates; the rest are skipped.
A body3d shot: "set" heart|vessel|muscle, "state" 0..1 (or "morph": [a, b] to go
from a to b during the shot), "orbit" degrees the camera turns (default 10),
"push" how far it moves in (default 0.12, negative pulls out).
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
SETS = {'heart': Vector((0, 0, 0)), 'vessel': Vector((100, 0, 0)), 'muscle': Vector((200, 0, 0))}


def flag(name, default=None):
    if name in ARGV:
        k = ARGV.index(name)
        if k + 1 < len(ARGV) and not ARGV[k + 1].startswith('--'):
            return ARGV[k + 1]
        return True
    return default


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------ plan (same timing as habit.py)
def plan_shots(brief):
    h = brief['habit']
    beat = 60.0 / float(h.get('bpm', 140))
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
    vs.exposure = 0.2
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


def glow_disc(name, loc, size, coll):
    m, nt, out = nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'SPHERICAL'
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    warm = value(nt, 'warm', 0.0)
    col = mix_rgb(nt, warm.outputs[0], (0.30, 0.03, 0.05, 1), (0.42, 0.22, 0.04, 1))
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
            o = tube_along(name, bezier_pts(ctrl, 18), r, m, coll, seg=18)
            o.parent = self.root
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
        m, nt, out = nodes_mat('heart-back')
        tc = nt.nodes.new('ShaderNodeTexCoord')
        grad = nt.nodes.new('ShaderNodeTexGradient')
        grad.gradient_type = 'SPHERICAL'
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.9, 0.9, 0.9)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nt.links.new(mp.outputs[0], grad.inputs['Vector'])
        warm = value(nt, 'warm', 0.0)
        col = mix_rgb(nt, warm.outputs[0], (0.30, 0.03, 0.05, 1), (0.42, 0.22, 0.04, 1))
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
        # a rim of light that turns gold on day 100
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.35
        rim = math_node(nt, 'POWER', lw.outputs['Facing'], 3.0)
        glow = value(nt, 'glow', 0.0)
        rimc = mix_rgb(nt, warm.outputs[0], (1.0, 0.15, 0.1, 1), (1.0, 0.68, 0.12, 1))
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
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.35, 0.02, 0.03, 1), (0.9, 0.45, 0.05, 1)), p, ['Base Color'])
        link_input(nt, mix_rgb(nt, warm.outputs[0], (0.9, 0.1, 0.05, 1), (1.0, 0.75, 0.2, 1)), p,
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
        self.root.scale = (k * (1 + 0.3 * amp * squeeze), k, k * (1 - 0.15 * amp * squeeze))
        jitter = (1 - state) * 0.012
        self.root.location = self.c + Vector((jitter * math.sin(t * 61), 0, jitter * math.cos(t * 47)))
        for mat, glow in ((self.mat, lerp(0.6, 2.2, state) * (0.6 + 0.6 * squeeze)),
                          (self.cor, lerp(0.15, 5.5, state) * (0.55 + 0.7 * squeeze))):
            mat.node_tree.nodes['warm'].outputs[0].default_value = state
            mat.node_tree.nodes['glow'].outputs[0].default_value = glow
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        self.rim.data.color = (lerp(0.45, 1.0, state), lerp(0.8, 0.72, state), lerp(1.0, 0.3, state))
        self.rim.data.energy = lerp(650, 900, state) * (1 + 0.25 * squeeze)
        orbit = math.radians(float(s.get('orbit', 10)))
        u = lt / max(0.3, s['dur'])
        ang = math.radians(-24) + orbit * (u - 0.5)
        dist = 8.4 * (1 - float(s.get('push', 0.12)) * ease(u))
        eye = self.target + Vector((dist * math.sin(ang), -dist * math.cos(ang), 0.9))
        look(self.cam, eye, self.target)
        self.cam.data.dof.focus_distance = (eye - self.c).length - 0.8
        drift(self.motes, t, 0.12)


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
        link_input(nt, mix_rgb(nt, warm.outputs[0], (1.0, 0.18, 0.12, 1), (1.0, 0.62, 0.15, 1)), p,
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
        nt.nodes['glow'].outputs[0].default_value = lerp(0.0, 1.6, state) * (0.75 + 0.25 * math.sin(t * 9))
        nt.nodes['flowmap'].inputs['Location'].default_value = (0, -0.15 * t * (1 + state), 0)
        cn = self.cell_mat.node_tree
        cn.nodes['warm'].outputs[0].default_value = state
        cn.nodes['glow'].outputs[0].default_value = lerp(0.2, 1.4, state)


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
        link_input(nt, mix_rgb(nt, warm.outputs[0], (1.0, 0.2, 0.12, 1), (1.0, 0.7, 0.15, 1)), p,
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
        nt.nodes['glow'].outputs[0].default_value = lerp(0.6, 5.0, state)
        nt.nodes['base_glow'].outputs[0].default_value = lerp(0.0, 0.25, state)
        self.back.node_tree.nodes['warm'].outputs[0].default_value = state
        nt.nodes['phase'].outputs[0].default_value = -t * lerp(0.25, 1.1, state)
        self.rim.data.color = (lerp(0.45, 1.0, state), lerp(0.8, 0.72, state), lerp(1.0, 0.3, state))
        u = lt / max(0.3, s['dur'])
        orbit = math.radians(float(s.get('orbit', 10)))
        ang = math.radians(-12) + orbit * (u - 0.5)
        dist = 7.6 * (1 - float(s.get('push', 0.12)) * ease(u))
        tgt = self.c + Vector((0, 0, 0.1))
        eye = tgt + Vector((dist * math.sin(ang), -dist * math.cos(ang), 1.0))
        look(self.cam, eye, tgt)
        self.cam.data.dof.focus_distance = (eye - tgt).length
        drift(self.motes, t, 0.15)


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
    colls = {}
    for name in SETS:
        cl = bpy.data.collections.new(name)
        sc.collection.children.link(cl)
        colls[name] = cl
    sets = {'heart': Heart(colls['heart']), 'vessel': Vessel(colls['vessel']), 'muscle': Muscle(colls['muscle'])}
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
        sc.camera = sets[name].cam
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'plate {n + 1}/{count} {name} state {state:.2f}', flush=True)


main()
