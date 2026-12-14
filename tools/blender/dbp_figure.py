"""A rigged soldier figure for the Blender scenes: the hand-built Dien Bien Phu
shots and, through tools/render-blender-scene.py, the generic scene of any
new title.

The body is one smooth, continuous mesh (a skin-modifier sculpt of the whole
skeleton, smoothed by subdivision) deformed by an armature with elbows, knees
and feet, so limbs bend instead of pivoting as rigid sticks. Clothing details
(pith helmet with a leaf net, collar, pockets, belt and pouches, pack,
canteen) and the tools are separate models that ride on their bones.

Everything here is built from code in this repository; no outside models.

Conventions, as for the old stick rig: the figure faces local +Y, and in
`pose` a positive shoulder or hip angle swings the limb forward and a positive
spine angle bends the body forward.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import dbp_world as W

# ------------------------------------------------------------- skeleton
# name: (head, tail, parent, axis) where axis says which way the bone's Z
# points: 'down' bones (limbs) get Z forward, 'up' bones Z backward and the
# feet Z up, so the bone X axis is world X and +X rotation swings forward.
HIP_Z = 0.95          # rest height of the Hips bone head
LEG_TOP = 0.93        # hip joint height
THIGH, SHIN, ANKLE = 0.43, 0.42, 0.08
BONES = {
    'Hips': ((0, 0, HIP_Z), (0, 0, 1.05), None, 'up'),
    'Spine': ((0, 0, 1.05), (0, 0, 1.25), 'Hips', 'up'),
    'Chest': ((0, 0, 1.25), (0, 0, 1.44), 'Spine', 'up'),
    'Neck': ((0, 0.01, 1.44), (0, 0.015, 1.53), 'Chest', 'up'),
    'Head': ((0, 0.015, 1.53), (0, 0.015, 1.74), 'Neck', 'up'),
}
for side, s in (('L', -1), ('R', 1)):
    BONES.update({
        f'UpperArm.{side}': ((s * 0.185, 0, 1.40), (s * 0.215, 0, 1.12), 'Chest', 'down'),
        f'Forearm.{side}': ((s * 0.215, 0, 1.12), (s * 0.235, 0.01, 0.88), f'UpperArm.{side}', 'down'),
        f'Hand.{side}': ((s * 0.235, 0.01, 0.88), (s * 0.24, 0.015, 0.77), f'Forearm.{side}', 'down'),
        f'Thigh.{side}': ((s * 0.09, 0, LEG_TOP), (s * 0.1, 0.005, LEG_TOP - THIGH), 'Hips', 'down'),
        f'Shin.{side}': ((s * 0.1, 0.005, LEG_TOP - THIGH), (s * 0.1, -0.005, ANKLE), f'Thigh.{side}', 'down'),
        f'Foot.{side}': ((s * 0.1, -0.005, ANKLE), (s * 0.1, 0.15, 0.03), f'Shin.{side}', 'flat'),
    })
ROLL = {'up': (0, -1, 0), 'down': (0, 1, 0), 'flat': (0, 0, 1)}

# ------------------------------------------------------------ body sculpt
# skin-modifier graph: (position, (radius across, radius front-to-back))
_BODY = {
    'pelvis': ((0, 0.0, 0.93), (0.150, 0.105)),
    'waist': ((0, 0.005, 1.07), (0.135, 0.095)),
    'belly': ((0, 0.01, 1.18), (0.145, 0.100)),
    'chest': ((0, 0.01, 1.31), (0.160, 0.105)),
    'upchest': ((0, 0.0, 1.40), (0.150, 0.090)),
    'neck0': ((0, 0.005, 1.45), (0.052, 0.050)),
    'neck1': ((0, 0.012, 1.52), (0.046, 0.048)),
}
for side, s in (('L', -1), ('R', 1)):
    _BODY.update({
        f'shoulder{side}': ((s * 0.175, 0, 1.385), (0.062, 0.060)),
        f'arm{side}': ((s * 0.20, 0, 1.26), (0.058, 0.060)),
        f'elbow{side}': ((s * 0.215, 0, 1.12), (0.047, 0.049)),
        f'fore{side}': ((s * 0.225, 0.005, 1.00), (0.040, 0.042)),
        f'wrist{side}': ((s * 0.235, 0.01, 0.885), (0.028, 0.032)),
        f'palm{side}': ((s * 0.238, 0.014, 0.83), (0.020, 0.040)),
        f'finger{side}': ((s * 0.24, 0.016, 0.775), (0.016, 0.032)),
        f'hip{side}': ((s * 0.09, 0, 0.90), (0.085, 0.090)),
        f'thigh{side}': ((s * 0.095, 0.004, 0.72), (0.075, 0.078)),
        f'knee{side}': ((s * 0.1, 0.008, LEG_TOP - THIGH), (0.058, 0.060)),
        f'calf{side}': ((s * 0.1, -0.005, 0.32), (0.056, 0.060)),
        f'ankle{side}': ((s * 0.1, -0.004, 0.11), (0.046, 0.052)),
        f'heel{side}': ((s * 0.1, -0.02, 0.045), (0.048, 0.050)),
        f'toe{side}': ((s * 0.1, 0.155, 0.035), (0.046, 0.030)),
    })
_EDGES = [('pelvis', 'waist'), ('waist', 'belly'), ('belly', 'chest'), ('chest', 'upchest'),
          ('upchest', 'neck0'), ('neck0', 'neck1')]
for side in 'LR':
    _EDGES += [('upchest', f'shoulder{side}'), (f'shoulder{side}', f'arm{side}'), (f'arm{side}', f'elbow{side}'),
               (f'elbow{side}', f'fore{side}'), (f'fore{side}', f'wrist{side}'), (f'wrist{side}', f'palm{side}'),
               (f'palm{side}', f'finger{side}'), ('pelvis', f'hip{side}'), (f'hip{side}', f'thigh{side}'),
               (f'thigh{side}', f'knee{side}'), (f'knee{side}', f'calf{side}'), (f'calf{side}', f'ankle{side}'),
               (f'ankle{side}', f'heel{side}'), (f'heel{side}', f'toe{side}')]

_CACHE = {}


# ------------------------------------------------------------ materials
def _cloth(name, color, scale=60.0):
    """Cotton drill: colour mottled by wear plus a fine weave bump."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = W.principled(name, color, 0.92)
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Sheen Weight', 'Sheen'], 0.15)
    coord = N.new('ShaderNodeTexCoord')
    wear = N.new('ShaderNodeTexNoise')
    wear.inputs['Scale'].default_value = 9.0
    wear.inputs['Detail'].default_value = 4.0
    L.new(coord.outputs['Object'], wear.inputs['Vector'])
    tint = N.new('ShaderNodeMix')
    tint.data_type = 'RGBA'
    tint.inputs[6].default_value = (color[0] * 0.78, color[1] * 0.78, color[2] * 0.72, 1)
    tint.inputs[7].default_value = (min(1, color[0] * 1.18), min(1, color[1] * 1.15), min(1, color[2] * 1.1), 1)
    L.new(wear.outputs['Fac'], tint.inputs['Factor'])
    L.new(tint.outputs[2], bsdf.inputs['Base Color'])
    weave = N.new('ShaderNodeTexWave')
    weave.inputs['Scale'].default_value = scale
    weave.inputs['Distortion'].default_value = 1.5
    L.new(coord.outputs['Object'], weave.inputs['Vector'])
    folds = N.new('ShaderNodeTexNoise')
    folds.inputs['Scale'].default_value = 14.0
    folds.inputs['Detail'].default_value = 2.0
    L.new(coord.outputs['Object'], folds.inputs['Vector'])
    mix = N.new('ShaderNodeMath')
    mix.operation = 'MULTIPLY_ADD'
    mix.inputs[1].default_value = 0.15
    L.new(weave.outputs['Fac'], mix.inputs[0])
    L.new(folds.outputs['Fac'], mix.inputs[2])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.01
    L.new(mix.outputs[0], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _skin():
    if 'FigureSkin' in bpy.data.materials:
        return bpy.data.materials['FigureSkin']
    mat = W.principled('FigureSkin', (0.50, 0.33, 0.22), 0.55)
    bsdf = mat.node_tree.nodes['Principled BSDF']
    W.set_input(bsdf, ['Subsurface Weight', 'Subsurface'], 0.12)
    W.set_input(bsdf, ['Subsurface Radius'], (0.6, 0.25, 0.12))
    if 'Subsurface Scale' in bsdf.inputs:
        bsdf.inputs['Subsurface Scale'].default_value = 0.02
    return mat


def _mat(name, color, roughness=0.85, metallic=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = W.principled(name, color, roughness)
    W.set_input(mat.node_tree.nodes['Principled BSDF'], ['Metallic'], metallic)
    return mat


UNIFORMS = [(0.15, 0.18, 0.09), (0.17, 0.20, 0.10), (0.14, 0.17, 0.08)]


# ------------------------------------------------------------ base mesh
def _body_mesh():
    """The sculpted body, built once and shared by every soldier."""
    if 'body' in _CACHE:
        return _CACHE['body']
    names = list(_BODY)
    verts = [_BODY[n][0] for n in names]
    edges = [(names.index(a), names.index(b)) for a, b in _EDGES]
    src = bpy.data.meshes.new('FigureSkinGraph')
    src.from_pydata(verts, edges, [])
    tmp = bpy.data.objects.new('FigureSkinGraph', src)
    bpy.context.scene.collection.objects.link(tmp)
    tmp.modifiers.new('Skin', 'SKIN')
    layer = src.skin_vertices[0].data
    for i, n in enumerate(names):
        layer[i].radius = _BODY[n][1]
        layer[i].use_root = n == 'pelvis'
    sub = tmp.modifiers.new('Smooth', 'SUBSURF')
    sub.levels = 2
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    mesh.name = 'FigureBody'
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(src)
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    # material slots: 0 shirt, 1 trousers, 2 skin, 3 canvas shoes, 4 puttees
    co = np.array([v.co[:] for v in mesh.vertices])
    slots = []
    for poly in mesh.polygons:
        x, y, z = co[list(poly.vertices)].mean(axis=0)
        ax = abs(x)
        if z > 1.455 or (ax > 0.19 and z < 0.905 and z > 0.6):
            slots.append(2)            # neck, hands
        elif z < 0.075 or (z < 0.13 and y > 0.03):
            slots.append(3)            # shoes
        elif z < 0.30 and ax < 0.15:
            slots.append(4)            # puttees wound over the trouser legs
        elif z < 1.04 and ax < 0.17:
            slots.append(1)            # trousers
        else:
            slots.append(0)            # shirt
    mesh.polygons.foreach_set('material_index', slots)
    _CACHE['body'] = mesh
    return mesh


def _seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(1e-9, ab @ ab), 0.0, 1.0)
    return np.linalg.norm(p - (a + np.outer(t, ab)), axis=1)


def _weights(obj):
    """Skin weights from distance to each bone, blended over the nearest two."""
    co = np.array([v.co[:] for v in obj.data.vertices])
    names = list(BONES)
    dist = np.stack([_seg_dist(co, np.array(BONES[n][0], float), np.array(BONES[n][1], float)) for n in names], 1)
    adjacent = {n: {m for m in names if BONES[m][2] == n} | ({BONES[n][2]} if BONES[n][2] else set()) for n in names}
    groups = {n: obj.vertex_groups.new(name=n) for n in names}
    nearest = np.argmin(dist, axis=1)
    for i in range(len(co)):
        a = names[nearest[i]]
        da = dist[i, nearest[i]]
        near = [(dist[i, names.index(m)], m) for m in adjacent[a]]
        db, b = min(near)
        wa, wb = 1.0 / (da + 0.015) ** 4, 1.0 / (db + 0.015) ** 4
        groups[a].add([i], wa / (wa + wb), 'REPLACE')
        groups[b].add([i], wb / (wa + wb), 'REPLACE')


def _armature(name, collection):
    data = bpy.data.armatures.new(f'{name}Rig')
    arm = W.link(bpy.data.objects.new(name, data), collection)
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects:
        o.select_set(o == arm)
    bpy.ops.object.mode_set(mode='EDIT')
    for bone, (head, tail, parent, axis) in BONES.items():
        eb = data.edit_bones.new(bone)
        eb.head, eb.tail = head, tail
        eb.align_roll(Vector(ROLL[axis]))
        if parent:
            eb.parent = data.edit_bones[parent]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK'
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
    return arm


# ------------------------------------------------------------ accessories
def _obj(name, mesh_or_kind, collection, arm, bone, mat, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1),
         smooth=True, **kw):
    """A rigid part placed in rest-pose world space and riding on `bone`."""
    if isinstance(mesh_or_kind, str):
        obj = W.primitive(mesh_or_kind, collection, **kw)
        obj.name = name
    else:
        obj = W.link(bpy.data.objects.new(name, mesh_or_kind), collection)
    obj.location, obj.rotation_euler, obj.scale = location, rotation, scale
    if mat is not None:
        W.with_material(obj, mat)
    if smooth and obj.type == 'MESH':
        obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))
    _ride(obj, arm, bone)
    return obj


def _ride(obj, arm, bone):
    """Parent to a bone without moving it (rest pose, armature at the origin)."""
    basis = obj.matrix_basis.copy()
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone
    b = arm.data.bones[bone]
    obj.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    obj.matrix_basis = basis


def _shared(key, build):
    if key not in _CACHE:
        _CACHE[key] = build()
    return _CACHE[key]


def _helmet_mesh():
    """Pith helmet: a high dome over a sloping brim, all one surface."""
    def build():
        rings = []   # (radius, z) profile from the crown down to the brim edge
        for t in np.linspace(0, 1, 9):
            a = t * math.pi / 2
            rings.append((0.118 * math.sin(a) + 1e-3, 0.135 * math.cos(a)))
        rings += [(0.128, -0.005), (0.165, -0.022), (0.198, -0.042), (0.2, -0.05), (0.19, -0.052),
                  (0.15, -0.03), (0.12, -0.012)]
        seg = 32
        verts, faces = [], []
        for r, z in rings:
            for k in range(seg):
                a = k * math.tau / seg
                verts.append((r * math.cos(a), r * math.sin(a) * 1.12, z))
        for i in range(len(rings) - 1):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                faces.append((a, b, b + seg, a + seg))
        mesh = bpy.data.meshes.new('PithHelmet')
        mesh.from_pydata(verts, [], faces)
        return mesh
    return _shared('helmet', build)


def _leaf_mesh():
    def build():
        # a pointed leaf with a slight fold along the midrib
        pts = [(0, 0, 0)]
        for t in np.linspace(0.1, 0.9, 5):
            w = 0.028 * math.sin(t * math.pi)
            pts += [(-w, t * 0.11, 0.004), (w, t * 0.11, 0.004)]
        pts.append((0, 0.11, 0))
        faces = [(0, 2, 1)]
        for i in range(4):
            a = 1 + 2 * i
            faces.append((a, a + 1, a + 3, a + 2))
        faces.append((9, 10, 11))
        mesh = bpy.data.meshes.new('NetLeaf')
        mesh.from_pydata(pts, [], faces)
        return mesh
    return _shared('leaf', build)


def _rifle_mesh():
    """A bolt-action rifle: shaped wooden stock and a steel barrel."""
    def build():
        # stock side profile in the YZ plane (y along the rifle), extruded in x
        prof = [(-0.56, -0.07), (-0.54, 0.02), (-0.30, 0.012), (-0.20, -0.018), (-0.10, -0.045), (0.04, -0.03),
                (0.48, -0.022), (0.48, 0.0), (-0.12, 0.004), (-0.22, 0.01)]
        verts = [(x, y, z) for x in (-0.022, 0.022) for y, z in prof]
        n = len(prof)
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        mesh = bpy.data.meshes.new('RifleStock')
        mesh.from_pydata(verts, [], faces)
        return mesh
    return _shared('rifle', build)


def _rifle(collection, arm, bone, location, rotation, wood, steel, name):
    stock = _obj(f'{name}Stock', _rifle_mesh(), collection, arm, bone, wood, location, rotation, smooth=False)
    m = stock.matrix_basis
    # barrel and bolt, placed in the stock's frame before riding the bone
    parts = []
    for kind, loc, rot, scl, kw in (
            ('cylinder', (0, 0.42, 0.012), (math.radians(90), 0, 0), (1, 1, 1), dict(vertices=8, radius=0.011, depth=0.52)),
            ('cylinder', (0, -0.08, 0.02), (math.radians(90), 0, 0), (1, 1, 1), dict(vertices=8, radius=0.016, depth=0.2)),
            ('cylinder', (0.04, -0.13, 0.025), (0, math.radians(90), 0), (1, 1, 1), dict(vertices=6, radius=0.006, depth=0.06)),
            ('cube', (0, 0.0, -0.035), (0, 0, 0), (0.03, 0.05, 0.035), dict(size=1.0))):
        p = W.primitive(kind, collection, **kw)
        p.name = f'{name}Steel'
        p.matrix_basis = m @ Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(scl))
        W.with_material(p, steel)
        _ride(p, arm, bone)
        parts.append(p)
    return [stock] + parts


# ------------------------------------------------------------ the figure
def soldier(collection, location, yaw, name, tool=None, seed=0):
    """A rigged soldier. tool: None, 'shovel', 'rifle', 'crate'. Returns a rig dict."""
    rng = np.random.default_rng(seed)
    shirt = _cloth(f'Shirt{seed % 3}', UNIFORMS[seed % 3])
    trousers = _cloth(f'Trousers{seed % 3}', tuple(c * 0.92 for c in UNIFORMS[(seed + 1) % 3]))
    skin = _skin()
    shoes = _cloth('CanvasShoes', (0.14, 0.15, 0.10), 30.0)
    puttee = _cloth('Puttees', (0.28, 0.27, 0.17), 90.0)
    helmet_mat = _cloth('HelmetCloth', (0.17, 0.21, 0.09), 40.0)
    rattan = _mat('Rattan', (0.20, 0.16, 0.08), 0.8)
    leaf = _mat('NetLeaf', (0.10, 0.20, 0.05), 0.65)
    canvas = _cloth('PackCanvas', (0.27, 0.28, 0.16), 45.0)
    strap = _cloth('Webbing', (0.24, 0.22, 0.13), 80.0)
    dark = _mat('EyeDark', (0.03, 0.02, 0.015), 0.35)
    wood = _mat('RifleWood', (0.26, 0.13, 0.05), 0.55)
    steel = _mat('GunSteel', (0.06, 0.06, 0.065), 0.35, metallic=0.9)
    alu = _mat('Canteen', (0.22, 0.24, 0.17), 0.5)

    arm = _armature(name, collection)
    body = W.link(bpy.data.objects.new(f'{name}Body', _body_mesh()), collection)
    while len(body.data.materials) < 5:
        body.data.materials.append(shirt)
    # per-soldier materials go on object slots so the shared mesh can be reused
    for i, m in enumerate((shirt, trousers, skin, shoes, puttee)):
        body.material_slots[i].link = 'OBJECT'
        body.material_slots[i].material = m
    if not body.vertex_groups:      # group names live on the shared mesh
        _weights(body)
    body.parent = arm
    mod = body.modifiers.new('Rig', 'ARMATURE')
    mod.object = arm

    # head: a modelled sphere with jaw, nose, ears and eyes
    head_center = Vector((0, 0.02, 1.625))
    head = _obj(f'{name}Head', 'uv_sphere', collection, arm, 'Head', skin, head_center, scale=(0.088, 0.1, 0.112),
                segments=24, ring_count=16, radius=1.0)
    _obj(f'{name}Jaw', 'uv_sphere', collection, arm, 'Head', skin, head_center + Vector((0, 0.03, -0.055)),
         scale=(0.066, 0.07, 0.06), segments=16, ring_count=10, radius=1.0)
    _obj(f'{name}Nose', 'uv_sphere', collection, arm, 'Head', skin, head_center + Vector((0, 0.098, -0.012)),
         scale=(0.017, 0.022, 0.03), segments=10, ring_count=8, radius=1.0)
    hair = _mat('Hair', (0.025, 0.02, 0.018), 0.6)
    _obj(f'{name}Hair', 'uv_sphere', collection, arm, 'Head', hair, head_center + Vector((0, -0.014, 0.022)),
         scale=(0.0925, 0.104, 0.112), segments=24, ring_count=16, radius=1.0)
    lips = _mat('Lips', (0.36, 0.20, 0.15), 0.5)
    _obj(f'{name}Mouth', 'cube', collection, arm, 'Head', lips, head_center + Vector((0, 0.094, -0.058)),
         scale=(0.022, 0.006, 0.004), size=1.0)
    for s in (-1, 1):
        _obj(f'{name}Ear', 'uv_sphere', collection, arm, 'Head', skin, head_center + Vector((s * 0.09, -0.005, -0.012)),
             scale=(0.012, 0.024, 0.034), segments=10, ring_count=8, radius=1.0)
        _obj(f'{name}Eye', 'uv_sphere', collection, arm, 'Head', dark, head_center + Vector((s * 0.033, 0.091, 0.006)),
             (0, 0, s * math.radians(-6)), (0.017, 0.008, 0.009), segments=10, ring_count=6, radius=1.0)
        _obj(f'{name}Brow', 'cube', collection, arm, 'Head', hair, head_center + Vector((s * 0.034, 0.094, 0.03)),
             (0, s * math.radians(-10), 0), (0.03, 0.007, 0.0065), size=1.0)
        _obj(f'{name}Cheek', 'uv_sphere', collection, arm, 'Head', skin, head_center + Vector((s * 0.045, 0.066, -0.032)),
             scale=(0.03, 0.022, 0.024), segments=12, ring_count=8, radius=1.0)

    # pith helmet with a rattan net and a few leaves tucked in
    hz = head_center + Vector((0, -0.005, 0.07))
    tilt = (math.radians(rng.uniform(-5, -1)), math.radians(rng.uniform(-3, 3)), 0)
    _obj(f'{name}Helmet', _helmet_mesh(), collection, arm, 'Head', helmet_mat, hz, tilt)
    def dome(z):
        return 0.118 * math.sqrt(max(0.0, 1 - (z / 0.135) ** 2)) + 0.004

    for k in range(3):
        z = 0.035 + k * 0.035
        _obj(f'{name}Net', 'torus', collection, arm, 'Head', rattan, hz + Vector((0, 0, z)), tilt,
             (1.0, 1.12, 1.0), major_radius=dome(z), minor_radius=0.003, major_segments=24, minor_segments=4)
    for k in range(int(rng.integers(4, 7))):
        a = rng.uniform(0, math.tau)
        z = 0.03 + rng.uniform(0, 0.06)
        lr = Vector((dome(z) * math.cos(a), dome(z) * 1.12 * math.sin(a), z))
        _obj(f'{name}Leaf', _leaf_mesh(), collection, arm, 'Head', leaf, hz + lr,
             (math.radians(rng.uniform(-30, 10)), math.radians(rng.uniform(-20, 20)), a - math.pi / 2 + rng.uniform(-0.6, 0.6)),
             (1.0, 1.0, 1.0) if k % 2 else (0.8, 0.9, 1.0), smooth=False)

    # shirt details: collar, breast pockets with flaps, buttons
    _obj(f'{name}Collar', 'torus', collection, arm, 'Chest', shirt, (0, 0.006, 1.455), (math.radians(-8), 0, 0),
         (1.05, 1.0, 1.6), major_radius=0.058, minor_radius=0.016, major_segments=20, minor_segments=8)
    for s in (-1, 1):
        _obj(f'{name}Pocket', 'cube', collection, arm, 'Chest', shirt, (s * 0.075, 0.105, 1.325),
             (math.radians(-6), 0, s * math.radians(-6)), (0.07, 0.014, 0.075), size=1.0)
        _obj(f'{name}Flap', 'cube', collection, arm, 'Chest', shirt, (s * 0.075, 0.115, 1.365),
             (math.radians(-6), 0, s * math.radians(-6)), (0.074, 0.012, 0.024), size=1.0)
    # belt, buckle, ammunition pouches and a canteen
    _obj(f'{name}Belt', 'torus', collection, arm, 'Hips', strap, (0, 0.004, 1.03), (0, 0, 0), (1.0, 0.72, 2.6),
         major_radius=0.14, minor_radius=0.012, major_segments=28, minor_segments=6)
    _obj(f'{name}Buckle', 'cube', collection, arm, 'Hips', alu, (0, 0.105, 1.03), (0, 0, 0), (0.036, 0.01, 0.03), size=1.0)
    for s in (-1, 1):
        _obj(f'{name}Pouch', 'cube', collection, arm, 'Hips', strap, (s * 0.085, 0.095, 1.0),
             (0, 0, s * math.radians(-20)), (0.06, 0.035, 0.06), size=1.0)
    _obj(f'{name}Canteen', 'cylinder', collection, arm, 'Hips', alu, (0.15, -0.04, 0.96), (0, math.radians(90), math.radians(15)),
         (1.0, 1.0, 0.55), vertices=16, radius=0.055, depth=0.1)
    # small pack high on the back, with shoulder straps
    _obj(f'{name}Pack', 'cube', collection, arm, 'Chest', canvas, (0, -0.175, 1.27), (math.radians(4), 0, 0),
         (0.25, 0.12, 0.27), size=1.0)
    bevel = bpy.data.objects[f'{name}Pack'].modifiers.new('Round', 'BEVEL')
    bevel.width, bevel.segments = 0.035, 3
    _obj(f'{name}PackFlap', 'cube', collection, arm, 'Chest', canvas, (0, -0.19, 1.38), (math.radians(14), 0, 0),
         (0.26, 0.13, 0.05), size=1.0)
    for s in (-1, 1):
        _obj(f'{name}Strap', 'torus', collection, arm, 'Chest', strap, (s * 0.1, -0.03, 1.33), (0, math.radians(90), 0),
             (1.0, 1.25, 1.0), major_radius=0.13, minor_radius=0.011, major_segments=20, minor_segments=4)

    rig = {'root': arm, 'name': name, 'body': body, 'tool': tool}
    hand = W.link(bpy.data.objects.new(f'{name}Hand', None), collection)
    hand.empty_display_size = 0.05
    hand.matrix_basis = Matrix.Translation(Vector((0.24, 0.015, 0.80)))
    _ride(hand, arm, 'Hand.R')
    rig['hand'] = hand
    if tool == 'shovel':
        # shaft along the forearm line, blade forward of the hand
        base = Vector((0.24, 0.015, 0.80))
        _obj(f'{name}Shaft', 'cylinder', collection, arm, 'Hand.R', wood, base + Vector((0, -0.10, -0.38)),
             (math.radians(-15), 0, 0), vertices=8, radius=0.018, depth=1.0)
        _obj(f'{name}Grip', 'torus', collection, arm, 'Hand.R', wood, base + Vector((0, 0.03, 0.11)),
             (math.radians(-15), math.radians(90), 0), major_radius=0.05, minor_radius=0.012, major_segments=12, minor_segments=6)
        blade = _obj(f'{name}Blade', 'cube', collection, arm, 'Hand.R', steel, base + Vector((0, -0.24, -0.97)),
                     (math.radians(-15), 0, 0), (0.19, 0.012, 0.26), size=1.0)
        blade.modifiers.new('Round', 'BEVEL').width = 0.004
    elif tool == 'rifle':
        _rifle(collection, arm, 'Chest', (0.02, -0.27, 1.22), (math.radians(90), math.radians(-35), 0), wood, steel, f'{name}Rifle')
    elif tool == 'crate':
        crate = _obj(f'{name}Crate', 'cube', collection, arm, 'Chest', _cloth('CrateWood', (0.26, 0.19, 0.10), 12.0),
                     (0, 0.30, 1.20), (0, 0, 0), (0.42, 0.28, 0.26), size=1.0)
        crate.modifiers.new('Round', 'BEVEL').width = 0.01
        for s in (-1, 1):
            _obj(f'{name}CrateBand', 'cube', collection, arm, 'Chest', strap, (s * 0.12, 0.30, 1.20), (0, 0, 0),
                 (0.03, 0.285, 0.265), size=1.0)
    arm.location = location
    arm.rotation_euler.z = yaw
    return rig


# ------------------------------------------------------------ posing
def _key(pb, frame, rot):
    pb.rotation_euler = rot
    pb.keyframe_insert('rotation_euler', frame=frame)


def leg_reach(hip_deg, knee_deg):
    """Vertical drop from the hip joint to the sole for a leg pose."""
    h, k = math.radians(hip_deg), math.radians(knee_deg)
    return THIGH * math.cos(h) + SHIN * math.cos(h + k) + ANKLE


def pose(rig, frame, spine=0.0, shoulders=(0.0, 0.0), hips=(0.0, 0.0), height=None, spine_twist=0.0,
         elbows=None, knees=None, head=0.0, plant=True):
    """Key one pose. Angles in degrees: forward bend or swing is positive.

    Elbows and knees bend naturally with the arm and leg swing unless given;
    with height=None the pelvis drops so the lower foot stands on the ground."""
    pb = rig['root'].pose.bones
    _key(pb['Spine'], frame, (-math.radians(spine * 0.5), 0.0, math.radians(spine_twist * 0.4)))
    _key(pb['Chest'], frame, (-math.radians(spine * 0.5), 0.0, math.radians(spine_twist * 0.6)))
    # the head counters most of the bend so the soldier looks ahead
    _key(pb['Neck'], frame, (math.radians(spine * 0.35 - head), 0.0, 0.0))
    for i, (label, s) in enumerate(zip('LR', shoulders)):
        e = elbows[i] if elbows is not None else 10.0 + 50.0 * math.sin(math.radians(max(0.0, min(160.0, s))) * 180 / 160)
        _key(pb[f'UpperArm.{label}'], frame, (math.radians(s), 0.0, 0.0))
        _key(pb[f'Forearm.{label}'], frame, (math.radians(e), 0.0, 0.0))
    reach = []
    for i, (label, h) in enumerate(zip('LR', hips)):
        k = knees[i] if knees is not None else -(4.0 + 0.95 * max(0.0, h) + 0.45 * max(0.0, -h))
        _key(pb[f'Thigh.{label}'], frame, (math.radians(h), 0.0, 0.0))
        _key(pb[f'Shin.{label}'], frame, (math.radians(k), 0.0, 0.0))
        # keep the sole level with the ground
        _key(pb[f'Foot.{label}'], frame, (-math.radians(h + k) if plant else 0.0, 0.0, 0.0))
        reach.append(leg_reach(h, k))
    if height is None:
        height = max(reach) + (HIP_Z - LEG_TOP)
    pb['Hips'].location = (0.0, height - HIP_Z, 0.0)
    pb['Hips'].keyframe_insert('location', frame=frame)


def walk(rig, path, start, end, ground=None, step=2, stride=26.0, carry=False):
    """Walk along `path` (list of xy) from frame start to end, feet on `ground(x, y)`."""
    ground = ground or (lambda x, y: W.h1(x, y))
    pts = [Vector((x, y, 0)) for x, y in path]
    lengths = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    total = lengths[-1]
    for f in range(start, end + 1, step):
        s = total * (f - start) / max(1, end - start)
        k = max(i for i, l in enumerate(lengths) if l <= s + 1e-6)
        k = min(k, len(pts) - 2)
        t = (s - lengths[k]) / max(1e-6, lengths[k + 1] - lengths[k])
        p = pts[k].lerp(pts[k + 1], t)
        d = pts[k + 1] - pts[k]
        rig['root'].location = (p.x, p.y, ground(p.x, p.y))
        rig['root'].keyframe_insert('location', frame=f)
        rig['root'].rotation_euler.z = math.atan2(d.y, d.x) - math.pi / 2
        rig['root'].keyframe_insert('rotation_euler', frame=f, index=2)
        phase = s / 0.75 * math.pi
        swing = stride * math.sin(phase)
        # the leg swinging forward lifts its knee; the back leg pushes off
        knees = (-(6 + 30 * max(0.0, math.sin(phase + 0.9))), -(6 + 30 * max(0.0, -math.sin(phase + 0.9))))
        arms = (35.0, 35.0) if carry else (-swing * 0.8, swing * 0.8)
        elbows = (58.0, 58.0) if carry else (18 + max(0, -swing) * 0.6, 18 + max(0, swing) * 0.6)
        pose(rig, f, spine=6.0, shoulders=arms, hips=(swing, -swing), knees=knees, elbows=elbows)


def dig_pose(rig, frame, t):
    """One moment of a shovel stroke; t runs 0..1 over the stroke."""
    lift = math.sin(t * math.tau)
    pose(rig, frame, spine=40 - 18 * lift, shoulders=(45 + 30 * lift, 55 + 35 * lift), elbows=(35, 20),
         hips=(30 + 8 * lift, -6), knees=(-45 - 10 * lift, -18), spine_twist=12 * math.sin(t * math.tau + 1.0),
         head=10)


def dig(rig, start, end, period=22, offset=0, step=2):
    """Shovel strokes: bend, drive the blade down, lift and throw."""
    for f in range(start, end + 1, step):
        dig_pose(rig, f, ((f - start + offset) % period) / period)
