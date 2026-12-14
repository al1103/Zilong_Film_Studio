"""Ancient warriors on the rigged figure from dbp_figure: a Greek hoplite and a
Persian infantryman, for battle titles set before gunpowder (Thermopylae and
the like).

They share dbp_figure's skeleton, skinning, head and posing (pose, walk), so
every helper there works on them. Only the clothing and kit change:

- hoplite: crimson chiton, bronze Corinthian helmet with a horsehair crest,
  linen cuirass, greaves, sandals, a round bronze shield and a long spear,
  and (optionally) a red cloak.
- persian: long-sleeved tunic over trousers, a soft felt cap, a wicker
  shield and a shorter spear.

kit: 'wall' carries the spear levelled forward at shoulder height (shield
wall, charge); 'march' carries it upright in the right hand.

Everything is built from code in this repository; no outside models.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import dbp_figure as F
import dbp_world as W

HEAD = Vector((0, 0.02, 1.625))


def _body_for(side):
    """A copy of the shared body sculpt with material slots for this side.

    slots: 0 tunic, 1 lower garment, 2 skin, 3 footwear, 4 legwear."""
    key = f'body-{side}'
    if key in F._CACHE:
        return F._CACHE[key]
    mesh = F._body_mesh().copy()
    mesh.name = f'{side.title()}Body'
    co = np.array([v.co[:] for v in mesh.vertices])
    slots = []
    for poly in mesh.polygons:
        x, y, z = co[list(poly.vertices)].mean(axis=0)
        ax = abs(x)
        if side == 'hoplite':
            if z > 1.455 or (ax > 0.19 and z < 1.27):
                slot = 2                      # neck, bare arms
            elif z < 0.075 or (z < 0.13 and y > 0.03):
                slot = 3                      # sandals
            elif 0.13 < z < 0.47 and ax < 0.15:
                slot = 4                      # bronze greaves
            elif z < 0.76 and ax < 0.17:
                slot = 2                      # bare thighs below the chiton
            else:
                slot = 0                      # chiton
        else:
            if z > 1.455 or (ax > 0.22 and z < 0.875):
                slot = 2                      # neck, hands
            elif z < 0.08 or (z < 0.13 and y > 0.03):
                slot = 3                      # shoes
            elif z < 0.84 and ax < 0.17:
                slot = 1                      # trousers below the tunic hem
            else:
                slot = 0                      # tunic to mid-thigh, long sleeves
        slots.append(slot)
    mesh.polygons.foreach_set('material_index', slots)
    F._CACHE[key] = mesh
    return mesh


def _metal(name, color, roughness=0.32):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = W.principled(name, color, roughness)
    bsdf = mat.node_tree.nodes['Principled BSDF']
    W.set_input(bsdf, ['Metallic'], 1.0)
    N, L = mat.node_tree.nodes, mat.node_tree.links
    # hammered, tarnished bronze: patchy roughness and a faint dent bump
    coord = N.new('ShaderNodeTexCoord')
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 22.0
    noise.inputs['Detail'].default_value = 6.0
    L.new(coord.outputs['Object'], noise.inputs['Vector'])
    rough = N.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value = roughness * 0.6
    rough.inputs['To Max'].default_value = min(1.0, roughness * 1.7)
    L.new(noise.outputs['Fac'], rough.inputs['Value'])
    L.new(rough.outputs['Result'], bsdf.inputs['Roughness'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.004
    L.new(noise.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _disc_mesh(radius, dish, segs=40, rings=6):
    """A shallow dish: the aspis face bulging forward (+Y)."""
    verts, faces = [(0, dish, 0)], []
    for r in range(1, rings + 1):
        rr = radius * r / rings
        y = dish * (1 - (r / rings) ** 2)
        for k in range(segs):
            a = k * math.tau / segs
            verts.append((rr * math.cos(a), y, rr * math.sin(a)))
    for k in range(segs):
        faces.append((0, 1 + k, 1 + (k + 1) % segs))
    for r in range(rings - 1):
        for k in range(segs):
            a = 1 + r * segs + k
            b = 1 + r * segs + (k + 1) % segs
            faces.append((a, a + segs, b + segs, b))
    mesh = bpy.data.meshes.new('AspisFace')
    mesh.from_pydata(verts, [], faces)
    return mesh


def _helmet(collection, arm, name, bronze, crest, rng, transverse=False):
    hz = HEAD + Vector((0, -0.004, 0.02))
    F._obj(f'{name}Helm', 'uv_sphere', collection, arm, 'Head', bronze, hz, scale=(0.112, 0.128, 0.135),
           segments=28, ring_count=16, radius=1.0)
    # cheek pieces and nose guard drop over the face
    for s in (-1, 1):
        F._obj(f'{name}Cheek', 'uv_sphere', collection, arm, 'Head', bronze,
               HEAD + Vector((s * 0.062, 0.062, -0.06)), (0, 0, s * math.radians(-28)),
               (0.034, 0.05, 0.075), segments=16, ring_count=10, radius=1.0)
    F._obj(f'{name}NoseGuard', 'cube', collection, arm, 'Head', bronze, HEAD + Vector((0, 0.112, -0.005)),
           (math.radians(-8), 0, 0), (0.022, 0.012, 0.085), size=1.0)
    F._obj(f'{name}Brow', 'cube', collection, arm, 'Head', bronze, HEAD + Vector((0, 0.108, 0.045)),
           (math.radians(-12), 0, 0), (0.17, 0.02, 0.03), size=1.0)
    # crest on a short stalk: front to back, or side to side for a commander
    F._obj(f'{name}Stalk', 'cylinder', collection, arm, 'Head', bronze, hz + Vector((0, 0, 0.14)),
           vertices=8, radius=0.012, depth=0.07)
    rot = (0, 0, math.radians(90)) if transverse else (0, 0, 0)
    F._obj(f'{name}Crest', 'uv_sphere', collection, arm, 'Head', crest, hz + Vector((0, -0.02, 0.24)), rot,
           (0.03, 0.17, 0.11), segments=20, ring_count=12, radius=1.0)
    F._obj(f'{name}CrestTail', 'uv_sphere', collection, arm, 'Head', crest, hz + Vector((0, -0.2, 0.11)),
           (math.radians(40), 0, 0), (0.024, 0.07, 0.12), segments=12, ring_count=8, radius=1.0)


def warrior(collection, location, yaw, name, side='hoplite', kit='wall', seed=0, cloak=True, commander=False):
    """A rigged ancient soldier; returns a dbp_figure rig dict (pose/walk work on it).

    The rig dict gains 'spear' (the spear object, keyframable along its own
    length via location) and 'shield'."""
    rng = np.random.default_rng(seed)
    skin = F._skin()
    leather = F._cloth('Leather', (0.20, 0.11, 0.05), 50.0)
    wood = F._mat('SpearAsh', (0.32, 0.22, 0.12), 0.6)
    iron = _metal('SpearIron', (0.35, 0.34, 0.33), 0.35)
    dark = F._mat('EyeDark', (0.03, 0.02, 0.015), 0.35)
    hair = F._mat('Hair', (0.025, 0.02, 0.018), 0.6)
    if side == 'hoplite':
        reds = [(0.42, 0.05, 0.035), (0.36, 0.045, 0.03), (0.47, 0.07, 0.04)]
        tunic = F._cloth(f'Chiton{seed % 3}', reds[seed % 3], 70.0)
        lower = tunic
        bronze = _metal('Bronze', (0.55, 0.34, 0.12), 0.3)
        mats = (tunic, lower, skin, leather, bronze)
    else:
        coats = [(0.30, 0.22, 0.12), (0.16, 0.18, 0.26), (0.34, 0.27, 0.16), (0.22, 0.12, 0.10)]
        tunic = F._cloth(f'PersianTunic{seed % 4}', coats[seed % 4], 60.0)
        lower = F._cloth(f'PersianTrousers{seed % 3}', [(0.20, 0.17, 0.12), (0.12, 0.12, 0.15), (0.26, 0.20, 0.13)][seed % 3])
        mats = (tunic, lower, skin, leather, lower)

    arm = F._armature(name, collection)
    body = W.link(bpy.data.objects.new(f'{name}Body', _body_for(side)), collection)
    while len(body.data.materials) < 5:
        body.data.materials.append(tunic)
    for i, m in enumerate(mats):
        body.material_slots[i].link = 'OBJECT'
        body.material_slots[i].material = m
    if not body.vertex_groups:
        F._weights(body)
    body.parent = arm
    body.modifiers.new('Rig', 'ARMATURE').object = arm

    # head and face, as on the modern figure, plus a beard
    F._obj(f'{name}Head', 'uv_sphere', collection, arm, 'Head', skin, HEAD, scale=(0.088, 0.1, 0.112),
           segments=24, ring_count=16, radius=1.0)
    F._obj(f'{name}Nose', 'uv_sphere', collection, arm, 'Head', skin, HEAD + Vector((0, 0.098, -0.012)),
           scale=(0.017, 0.022, 0.03), segments=10, ring_count=8, radius=1.0)
    F._obj(f'{name}Beard', 'uv_sphere', collection, arm, 'Head', hair, HEAD + Vector((0, 0.062, -0.088)),
           scale=(0.06, 0.04, 0.05), segments=16, ring_count=10, radius=1.0)
    for s in (-1, 1):
        F._obj(f'{name}Eye', 'uv_sphere', collection, arm, 'Head', dark, HEAD + Vector((s * 0.033, 0.091, 0.006)),
               (0, 0, s * math.radians(-6)), (0.017, 0.008, 0.009), segments=10, ring_count=6, radius=1.0)
        F._obj(f'{name}Ear', 'uv_sphere', collection, arm, 'Head', skin, HEAD + Vector((s * 0.09, -0.005, -0.012)),
               scale=(0.012, 0.024, 0.034), segments=10, ring_count=8, radius=1.0)

    if side == 'hoplite':
        crest = F._cloth('Horsehair', (0.36, 0.035, 0.025), 140.0)
        _helmet(collection, arm, name, bronze, crest, rng, transverse=commander)
        # linen cuirass (pale) with shoulder flaps and a skirt of strips
        linen = F._cloth('Linothorax', (0.62, 0.55, 0.42), 90.0)
        F._obj(f'{name}Cuirass', 'cylinder', collection, arm, 'Chest', linen, (0, 0.0, 1.27), (0, 0, 0),
               (0.185, 0.13, 1.0), vertices=20, radius=1.0, depth=0.34)
        for s in (-1, 1):
            F._obj(f'{name}Flap', 'cube', collection, arm, 'Chest', linen, (s * 0.1, 0.0, 1.45),
                   (0, s * math.radians(12), 0), (0.11, 0.22, 0.025), size=1.0)
        for k in range(10):
            a = k / 10 * math.tau
            F._obj(f'{name}Pteryx', 'cube', collection, arm, 'Hips', linen,
                   (0.17 * math.sin(a), 0.12 * math.cos(a), 0.99), (0, 0, -a), (0.07, 0.015, 0.14), size=1.0)
        if cloak:
            red = F._cloth('Cloak', (0.40, 0.04, 0.03), 40.0)
            mesh = _cloak_mesh()
            F._obj(f'{name}Cloak', mesh, collection, arm, 'Chest', red, (0, -0.02, 0), smooth=True)
        # aspis: bronze-faced dish with a rim, carried on the left, facing forward
        face = F._shared('aspis', lambda: _disc_mesh(0.46, 0.07))
        shield = F._obj(f'{name}Aspis', face, collection, arm, 'Chest', bronze, (-0.16, 0.30, 1.13),
                        (0, 0, math.radians(8)), smooth=True)
        F._obj(f'{name}AspisRim', 'torus', collection, arm, 'Chest', bronze, (-0.16, 0.30, 1.13),
               (math.radians(90), 0, math.radians(8)), major_radius=0.46, minor_radius=0.022,
               major_segments=40, minor_segments=8)
        F._obj(f'{name}AspisBack', 'cylinder', collection, arm, 'Chest', F._mat('ShieldWood', (0.22, 0.14, 0.07), 0.8),
               (-0.16, 0.28, 1.13), (math.radians(90), 0, math.radians(8)), vertices=40, radius=0.45, depth=0.03)
        spear_len, butt = 2.5, True
    else:
        felt = F._cloth(f'Cap{seed % 2}', [(0.45, 0.38, 0.26), (0.30, 0.24, 0.16)][seed % 2], 50.0)
        F._obj(f'{name}Cap', 'uv_sphere', collection, arm, 'Head', felt, HEAD + Vector((0, -0.01, 0.025)),
               scale=(0.1, 0.112, 0.12), segments=24, ring_count=14, radius=1.0)
        F._obj(f'{name}CapTop', 'cone', collection, arm, 'Head', felt, HEAD + Vector((0, 0.0, 0.16)),
               (math.radians(12), 0, 0), vertices=16, radius1=0.08, radius2=0.025, depth=0.13)
        for s in (-1, 1):
            F._obj(f'{name}Lappet', 'cube', collection, arm, 'Head', felt, HEAD + Vector((s * 0.085, 0.0, -0.08)),
                   (0, 0, 0), (0.02, 0.09, 0.12), size=1.0)
        F._obj(f'{name}Belt', 'torus', collection, arm, 'Hips', leather, (0, 0.004, 1.03), (0, 0, 0), (1.0, 0.72, 2.6),
               major_radius=0.15, minor_radius=0.012, major_segments=28, minor_segments=6)
        wicker = F._cloth('Wicker', (0.42, 0.33, 0.18), 160.0)
        shield = F._obj(f'{name}Spara', 'cube', collection, arm, 'Chest', wicker, (-0.2, 0.26, 1.05),
                        (0, 0, math.radians(12)), (0.42, 0.04, 0.82), size=1.0)
        shield.modifiers.new('Round', 'BEVEL').width = 0.02
        spear_len, butt = 2.0, False

    # spear: 'wall' levelled forward past the shield at shoulder height,
    # 'march' upright in the right hand
    if kit == 'wall':
        base, rot, bone = Vector((0.24, 0.35, 1.42)), (math.radians(-87), 0, 0), 'Chest'
    else:
        base, rot, bone = Vector((0.27, 0.16, 1.25)), (math.radians(-5), 0, 0), 'Chest'
    spear = W.link(bpy.data.objects.new(f'{name}Spear', None), collection)
    spear.empty_display_size = 0.1
    spear.matrix_basis = Matrix.LocRotScale(base, Euler(rot), Vector((1, 1, 1)))
    parts = [('cylinder', (0, 0, 0), dict(vertices=8, radius=0.016, depth=spear_len), wood),
             ('cone', (0, 0, spear_len / 2 + 0.12), dict(vertices=8, radius1=0.032, radius2=0.0, depth=0.26), iron)]
    if butt:
        parts.append(('cone', (0, 0, -spear_len / 2 - 0.08), dict(vertices=8, radius1=0.0, radius2=0.02, depth=0.16), iron))
    for kind, loc, kw, mat in parts:
        p = W.primitive(kind, collection, **kw)
        p.name = f'{name}SpearPart'
        W.with_material(p, mat)
        p.parent = spear
        p.location = loc
    F._ride(spear, arm, bone)
    rig = {'root': arm, 'name': name, 'body': body, 'tool': 'spear', 'spear': spear, 'shield': shield,
           'spear_rest': spear.location.copy(), 'kit': kit, 'side': side}
    arm.location = location
    arm.rotation_euler.z = yaw
    return rig


def _cloak_mesh():
    def build():
        # a half tube from the shoulders to the knees, flaring a little
        verts, faces = [], []
        rows, cols = 8, 14
        for r in range(rows + 1):
            t = r / rows
            z = 1.46 - 0.78 * t
            rad = 0.2 + 0.07 * t
            for c in range(cols + 1):
                a = math.pi * (0.08 + 0.84 * c / cols)
                verts.append((rad * math.cos(a) * 1.05, -0.04 - rad * math.sin(a) * 0.75, z))
        for r in range(rows):
            for c in range(cols):
                a = r * (cols + 1) + c
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
        mesh = bpy.data.meshes.new('Cloak')
        mesh.from_pydata(verts, [], faces)
        return mesh
    mesh = F._shared('cloak', build)
    return mesh


# ------------------------------------------------------------ actions
def brace(rig, frame, lean=1.0):
    """Shield-wall stance: knees bent, weight forward, shield and spear up."""
    F.pose(rig, frame, spine=10 * lean, shoulders=(55, 75), elbows=(85, 30), hips=(28, -14),
           knees=(-38, -16), head=-6)


def thrust(rig, start, period=24, count=3, reach=0.45, step=2):
    """Overhand spear thrusts from the brace: the spear slides along its length."""
    spear = rig['spear']
    rest = rig['spear_rest']
    for n in range(count):
        f0 = start + n * period
        for df, t in ((0, 0.0), (5, 1.0), (9, 0.85), (16, 0.0)):
            f = f0 + df
            lunge = t
            F.pose(rig, f, spine=10 + 12 * lunge, shoulders=(55, 75 + 20 * lunge), elbows=(85, 30 - 20 * lunge),
                   hips=(28 + 10 * lunge, -14 - 6 * lunge), knees=(-38 - 8 * lunge, -16), head=-6, spine_twist=-8 * lunge)
            W.key(spear, 'location', f, rest + Vector((0, reach * lunge, 0)))


def charge(rig, path, start, end, ground, stride=34.0):
    """A run: longer strides than a walk, spear levelled."""
    F.walk(rig, path, start, end, ground=ground, stride=stride)


def march(rig, path, start, end, ground, step=2, stride=26.0):
    """A walk with the spear held upright: the right arm stays raised on the
    shaft while the left swings behind the shield."""
    pts = [Vector((x, y, 0)) for x, y in path]
    lengths = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    total = lengths[-1]
    for f in range(start, end + 1, step):
        s = total * (f - start) / max(1, end - start)
        k = min(max(i for i, l in enumerate(lengths) if l <= s + 1e-6), len(pts) - 2)
        t = (s - lengths[k]) / max(1e-6, lengths[k + 1] - lengths[k])
        p = pts[k].lerp(pts[k + 1], t)
        d = pts[k + 1] - pts[k]
        rig['root'].location = (p.x, p.y, ground(p.x, p.y))
        rig['root'].keyframe_insert('location', frame=f)
        rig['root'].rotation_euler.z = math.atan2(d.y, d.x) - math.pi / 2
        rig['root'].keyframe_insert('rotation_euler', frame=f, index=2)
        phase = s / 0.75 * math.pi
        swing = stride * math.sin(phase)
        knees = (-(6 + 30 * max(0.0, math.sin(phase + 0.9))), -(6 + 30 * max(0.0, -math.sin(phase + 0.9))))
        F.pose(rig, f, spine=5.0, shoulders=(-swing * 0.4, 24.0), hips=(swing, -swing), knees=knees,
               elbows=(20.0, 75.0))


def stand(rig, frame, head=0.0, twist=0.0):
    """At ease with the spear upright."""
    F.pose(rig, frame, spine=2.0, shoulders=(4.0, 24.0), elbows=(14.0, 75.0), hips=(0.0, 0.0), head=head,
           spine_twist=twist)
