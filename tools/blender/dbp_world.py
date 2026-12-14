"""Shared world for the Dien Bien Phu shots: one continuous valley that every
shot films, so the scenes cut together like one animated film.

Everything here is built from code (no downloaded assets): terrain with
height and materials, forest, the outpost with its bunkers, entrance,
trenches and wire, a dug-in howitzer with crew, volumetric smoke and
artillery flashes. The layout is an illustration, not a survey map.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

# ----------------------------------------------------------------- layout
VALLEY_AX, VALLEY_AY = 300.0, 460.0          # valley ellipse half-axes (m)
KNOLL = (45.0, 40.0)                         # the outpost hill, in the valley
KNOLL_TOP = 24.0
RING_TRENCH_R = 17.0
APPROACH_TRENCH = [(-70.0, -150.0), (-48.0, -118.0), (-62.0, -92.0), (-30.0, -70.0),
                   (-42.0, -44.0), (-8.0, -30.0), (-14.0, -6.0), (14.0, 6.0), (30.0, 24.0)]
RIVER = [(-150.0, -700.0), (-90.0, -380.0), (-120.0, -150.0), (-70.0, 60.0),
         (-110.0, 260.0), (-60.0, 520.0), (-90.0, 900.0)]
GUN = (-20.0, -505.0)                        # howitzer pit on the south ridge
AIRSTRIP = ((175.0, -300.0), (175.0, 210.0))   # steel-mat runway on the valley floor
AIRSTRIP_HALF_W = 16.0
COMMAND = (238.0, -40.0)                     # the central command bunker beside the runway
# siege trenches dug toward the outpost from the north and the north-east;
# the approach trench from the south (above) is the one the camera walks.
SIEGE_TRENCHES = [
    [(-30.0, 330.0), (-52.0, 292.0), (-20.0, 262.0), (-40.0, 228.0), (-6.0, 196.0), (-22.0, 160.0), (8.0, 128.0), (4.0, 96.0)],
    [(150.0, 300.0), (126.0, 262.0), (140.0, 228.0), (106.0, 196.0), (112.0, 158.0), (86.0, 126.0), (78.0, 92.0)],
]
TRENCH_HALF_W, TRENCH_DEPTH = 1.6, 2.3
EXTENT = 1500.0


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _hash(ix, iy, seed):
    n = (ix.astype(np.uint64) * np.uint64(374761393) + iy.astype(np.uint64) * np.uint64(668265263)
         + np.uint64(seed) * np.uint64(1442695041)) & np.uint64(0xFFFFFFFF)
    n = ((n ^ (n >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xFFFFFFFF)
    return (n & np.uint64(0xFFFF)).astype(np.float64) / 65535.0


def vnoise(x, y, seed=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    xi = (xi.astype(np.int64) + 100000)
    yi = (yi.astype(np.int64) + 100000)
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = _hash(xi, yi, seed), _hash(xi + 1, yi, seed)
    c, d = _hash(xi, yi + 1, seed), _hash(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, scale, octaves=5, seed=0, ridged=False):
    total, amp, norm = 0.0, 0.5, 0.0
    fx, fy = x / scale, y / scale
    for octave in range(octaves):
        n = vnoise(fx, fy, seed + octave * 17)
        if ridged:
            n = 1.0 - np.abs(2.0 * n - 1.0)
            n = n * n
        total = total + amp * n
        norm += amp
        amp *= 0.5
        fx, fy = fx * 2.03, fy * 2.03
    return total / norm


def _seg_distance(x, y, points):
    best = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(points[:-1], points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - (ax + t * dx), y - (ay + t * dy)))
    return best


def knoll_distance(x, y):
    return np.hypot(x - KNOLL[0], y - KNOLL[1])


def ring_radius(theta):
    """The ring trench wanders and zigzags instead of a perfect circle."""
    zig = np.abs(((theta * 6.0 / math.pi) % 2.0) - 1.0) - 0.5
    return RING_TRENCH_R + 2.4 * np.sin(3 * theta + 1.0) + 1.3 * np.sin(5 * theta) + 1.6 * zig


# short trenches from the ring to each dugout
INNER_TRENCHES = [[(KNOLL[0] + r * math.cos(a), KNOLL[1] + r * math.sin(a)) for r in (15.0, 9.5)]
                  for a in (-1.75, -0.65, 2.2)]


def trench_distance(x, y, siege=True):
    theta = np.arctan2(y - KNOLL[1], x - KNOLL[0])
    ring = np.abs(knoll_distance(x, y) - ring_radius(theta))
    best = np.minimum(ring, _seg_distance(x, y, APPROACH_TRENCH))
    for seg in INNER_TRENCHES:
        best = np.minimum(best, _seg_distance(x, y, seg))
    if siege:
        for seg in SIEGE_TRENCHES:
            best = np.minimum(best, _seg_distance(x, y, seg))
    return best


def _polyline_param(x, y, points):
    """Distance along a polyline (0..1) of the closest point, and the distance to it."""
    pts = np.asarray(points, dtype=np.float64)
    seg_len = np.hypot(*(pts[1:] - pts[:-1]).T)
    total = seg_len.sum()
    best_d = np.full(np.shape(x), np.inf)
    best_t = np.zeros(np.shape(x))
    run = 0.0
    for (ax, ay), (bx, by), length in zip(pts[:-1], pts[1:], seg_len):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (length * length), 0.0, 1.0)
        d = np.hypot(x - (ax + t * dx), y - (ay + t * dy))
        closer = d < best_d
        best_d = np.where(closer, d, best_d)
        best_t = np.where(closer, (run + t * length) / total, best_t)
        run += length
    return best_t, best_d


def trench_age(x, y):
    """0 where a siege trench starts, 1 where it reaches the outpost wire.
    The ring trench and the approach trench of the opening count as dug (-1)."""
    age = np.full(np.shape(x), -1.0)
    near = np.full(np.shape(x), np.inf)
    t, near = _polyline_param(x, y, APPROACH_TRENCH)
    for line in SIEGE_TRENCHES:
        t, d = _polyline_param(x, y, line)
        closer = d < near
        age = np.where(closer & (d < TRENCH_HALF_W + 6.0), t, age)
        near = np.minimum(near, d)
    return age


def height(x, y, trenches=True):
    """Terrain height in metres; the same function places every prop."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    r = np.sqrt((x / VALLEY_AX) ** 2 + (y / VALLEY_AY) ** 2)
    floor = 3.0 + 1.1 * fbm(x, y, 90, 3, seed=3)
    hills = smoothstep(0.82, 1.35, r) * (95.0 + 75.0 * fbm(x, y, 260, 5, seed=11))
    hills += smoothstep(0.95, 1.6, r) * 38.0 * fbm(x, y, 150, 4, seed=5, ridged=True)
    far = smoothstep(1.4, 3.1, r) * (170.0 + 150.0 * fbm(x, y, 650, 4, seed=29, ridged=True))
    h = floor + hills + far
    # the outpost hill: rounded sides, flattened crown
    d = knoll_distance(x, y)
    knoll = 34.0 * np.exp(-((d / 52.0) ** 2.2))
    knoll = np.minimum(knoll, KNOLL_TOP + 1.5 * np.tanh((knoll - KNOLL_TOP) / 1.5))
    crown = 1.0 - smoothstep(18.0, 34.0, d)
    knoll = knoll + crown * (1.6 * fbm(x, y, 9, 3, seed=61) - 0.8)
    h = h + knoll
    # the river across the valley floor
    river = _seg_distance(x, y, RIVER)
    h = h - (h + 1.4) * (1.0 - smoothstep(5.0, 11.0, river)) * (1.0 - smoothstep(0.9, 1.0, r))
    # the howitzer pit is a flat shelf on the ridge
    gd = np.hypot(x - GUN[0], y - GUN[1])
    gun_level = float(_gun_shelf_level())
    shelf = 1.0 - smoothstep(9.0, 18.0, gd)
    h = h * (1 - shelf) + gun_level * shelf
    # the runway and the command post sit on levelled ground
    strip = (1.0 - smoothstep(AIRSTRIP_HALF_W + 2.0, AIRSTRIP_HALF_W + 14.0, np.abs(x - AIRSTRIP[0][0])))
    strip *= (1.0 - smoothstep(0.0, 25.0, np.maximum(AIRSTRIP[0][1] - y, y - AIRSTRIP[1][1])))
    cmd = 1.0 - smoothstep(16.0, 34.0, np.hypot(x - COMMAND[0], y - COMMAND[1]))
    level = np.maximum(strip, cmd)
    h = h * (1 - level) + 3.4 * level
    if trenches:
        t = trench_distance(x, y)
        # cut a little wider than the revetment walls so no jagged terrain
        # shows inside them when the camera is down in a trench
        cut = 1.0 - smoothstep(TRENCH_HALF_W + 0.1, TRENCH_HALF_W + 0.8, t)
        h = h - TRENCH_DEPTH * cut
    return h


_GUN_LEVEL = None


def _gun_shelf_level():
    global _GUN_LEVEL
    if _GUN_LEVEL is None:
        x, y = np.array([GUN[0]]), np.array([GUN[1]])
        r = np.sqrt((x / VALLEY_AX) ** 2 + (y / VALLEY_AY) ** 2)
        base = 3.0 + 1.1 * fbm(x, y, 90, 3, seed=3)
        base = base + smoothstep(0.82, 1.35, r) * (95.0 + 75.0 * fbm(x, y, 260, 5, seed=11))
        base = base + smoothstep(0.95, 1.6, r) * 38.0 * fbm(x, y, 150, 4, seed=5, ridged=True)
        _GUN_LEVEL = float(base[0]) - 0.6
    return _GUN_LEVEL


def h1(x, y, trenches=True):
    return float(height(np.array([x]), np.array([y]), trenches)[0])


# ----------------------------------------------------------- utilities
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def new_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def set_input(node, names, value):
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return
    raise KeyError(f'{node.bl_idname} has none of {names}')


def principled(name, color, roughness=0.8, emission=None, strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    set_input(bsdf, ['Base Color'], (*color, 1))
    set_input(bsdf, ['Roughness'], roughness)
    set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.25)
    if emission:
        set_input(bsdf, ['Emission Color', 'Emission'], (*emission, 1))
        set_input(bsdf, ['Emission Strength'], strength)
    return mat


def mesh_object(name, verts, faces, material=None, collection=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.update()
    if smooth:
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    obj = link(bpy.data.objects.new(name, mesh), collection)
    if material:
        obj.data.materials.append(material)
    return obj


def primitive(kind, collection=None, **kwargs):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(**kwargs)
    obj = bpy.context.active_object
    if collection:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def with_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def key(obj, path, frame, value, index=-1, interpolation=None):
    target = obj
    attr = path
    if '.' in path:
        head, attr = path.rsplit('.', 1)
        for part in head.split('.'):
            target = getattr(target, part)
    setattr(target, attr, value)
    target.keyframe_insert(attr, frame=frame, index=index)
    if interpolation:
        _set_interp(obj, interpolation)


def _set_interp(owner, interpolation):
    anim = getattr(owner, 'animation_data', None)
    if anim and anim.action:
        for fc in anim.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = interpolation


# ------------------------------------------------------------ terrain
# Grid spacing per axis: about 1 m where shots get close (the gun pit, the
# outpost), a few metres along the camera route, coarser toward the mountains.
X_ZONES = [(-80.0, 115.0, 0.9)]
Y_ZONES = [(-575.0, -430.0, 0.9), (-170.0, 135.0, 0.9), (-430.0, -170.0, 2.2)]


def axis_coords(lo, hi, zones, growth=0.035, cap=26.0):
    coords, v = [lo], lo
    while v < hi:
        step = cap
        for a, b, s0 in zones:
            d = max(a - v, 0.0, v - b)
            step = min(step, s0 + growth * d)
        v += step
        coords.append(min(v, hi))
    return np.array(coords)


def build_terrain(collection):
    xs = axis_coords(KNOLL[0] - EXTENT, KNOLL[0] + EXTENT, X_ZONES)
    ys = axis_coords(KNOLL[1] - EXTENT, KNOLL[1] + EXTENT, Y_ZONES)
    X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y)
    nx, ny = len(xs), len(ys)
    print(f'[world] terrain grid {nx} x {ny}')
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
    ii, jj = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))
    a = (jj * nx + ii).ravel()
    faces = np.stack([a, a + 1, a + nx + 1, a + nx], axis=1)

    mesh = bpy.data.meshes.new('Terrain')
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', (np.arange(len(faces)) * 4).astype(np.int32))
    mesh.polygons.foreach_set('loop_total', np.full(len(faces), 4, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))

    x, y = X.ravel(), Y.ravel()
    disturbed = np.maximum(1.0 - smoothstep(22.0, 40.0, knoll_distance(x, y)),
                           1.0 - smoothstep(TRENCH_HALF_W + 0.3, TRENCH_HALF_W + 5.0, trench_distance(x, y, siege=False)))
    disturbed = np.maximum(disturbed, 1.0 - smoothstep(10.0, 20.0, np.hypot(x - GUN[0], y - GUN[1])))
    r = np.sqrt((x / VALLEY_AX) ** 2 + (y / VALLEY_AY) ** 2)
    cleared = 1.0 - smoothstep(48.0, 82.0, knoll_distance(x, y))   # the hill was stripped bare
    valley = (1.0 - smoothstep(0.82, 0.98, r)) * (1.0 - cleared)
    trench = 1.0 - smoothstep(TRENCH_HALF_W - 0.6, TRENCH_HALF_W + 0.2, trench_distance(x, y))
    age = trench_age(x, y)
    for name, values in (('disturb', disturbed), ('valley', valley), ('trench', trench),
                         ('cleared', cleared), ('age', age)):
        attr = mesh.attributes.new(name, 'FLOAT', 'POINT')
        attr.data.foreach_set('value', values.astype(np.float32))
    obj = link(bpy.data.objects.new('Terrain', mesh), collection)
    obj.data.materials.append(terrain_material())
    return obj


def terrain_material():
    mat = bpy.data.materials.new('TerrainMat')
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N['Principled BSDF']
    set_input(bsdf, ['Roughness'], 0.92)
    set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.15)

    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Normal'], sep.inputs[0])
    slope = N.new('ShaderNodeMapRange')       # steep faces show bare laterite
    slope.inputs['From Min'].default_value = 0.62
    slope.inputs['From Max'].default_value = 0.42
    L.new(sep.outputs['Z'], slope.inputs['Value'])

    coord = N.new('ShaderNodeTexCoord')
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.035
    noise.inputs['Detail'].default_value = 6
    L.new(coord.outputs['Object'], noise.inputs['Vector'])

    def rgb(color):
        node = N.new('ShaderNodeRGB')
        node.outputs[0].default_value = (*color, 1)
        return node.outputs[0]

    def mix(fac, a, b):
        node = N.new('ShaderNodeMix')
        node.data_type = 'RGBA'
        L.new(fac, node.inputs['Factor'])
        L.new(a, node.inputs[6])
        L.new(b, node.inputs[7])
        return node.outputs[2]

    # forest canopy on the hills: clumped crowns in a few greens
    crowns = N.new('ShaderNodeTexVoronoi')
    crowns.inputs['Scale'].default_value = 0.12
    L.new(coord.outputs['Object'], crowns.inputs['Vector'])
    canopy = mix(crowns.outputs['Distance'], rgb((0.06, 0.10, 0.035)), rgb((0.022, 0.04, 0.016)))
    canopy = mix(noise.outputs['Fac'], canopy, rgb((0.10, 0.13, 0.045)))
    grass = canopy
    # paddy fields on the valley floor: irregular rectangles with low dikes
    warp = N.new('ShaderNodeTexNoise')
    warp.inputs['Scale'].default_value = 0.01
    L.new(coord.outputs['Object'], warp.inputs['Vector'])
    offset = N.new('ShaderNodeVectorMath')
    offset.operation = 'MULTIPLY_ADD'
    offset.inputs[1].default_value = (9.0, 9.0, 0.0)
    offset.inputs[2].default_value = (-4.5, -4.5, 0.0)
    L.new(warp.outputs['Color'], offset.inputs[0])
    shifted = N.new('ShaderNodeVectorMath')
    shifted.operation = 'ADD'
    L.new(coord.outputs['Object'], shifted.inputs[0])
    L.new(offset.outputs[0], shifted.inputs[1])
    bricks = N.new('ShaderNodeTexBrick')
    bricks.offset = 0.37
    bricks.squash = 1.3
    bricks.inputs['Scale'].default_value = 1.0
    bricks.inputs['Brick Width'].default_value = 14.0
    bricks.inputs['Row Height'].default_value = 9.0
    bricks.inputs['Mortar Size'].default_value = 0.3
    bricks.inputs['Mortar Smooth'].default_value = 0.8
    bricks.inputs['Bias'].default_value = 0.0
    bricks.inputs['Color1'].default_value = (0.11, 0.17, 0.06, 1)
    bricks.inputs['Color2'].default_value = (0.30, 0.27, 0.12, 1)
    bricks.inputs['Mortar'].default_value = (0.17, 0.16, 0.09, 1)
    L.new(shifted.outputs[0], bricks.inputs['Vector'])
    # break the plots up: stubble, standing water and grass at random
    plots = N.new('ShaderNodeTexVoronoi')
    plots.inputs['Scale'].default_value = 0.045
    L.new(shifted.outputs[0], plots.inputs['Vector'])
    flooded = mix(plots.outputs['Color'], rgb((0.20, 0.21, 0.10)), rgb((0.08, 0.10, 0.07)))
    paddies = mix(noise.outputs['Fac'], bricks.outputs['Color'], flooded)
    valley = N.new('ShaderNodeAttribute')
    valley.attribute_name = 'valley'
    ground = mix(valley.outputs['Fac'], grass, paddies)
    # the outpost hill: cut scrub grass with bare patches, no paddies, no forest
    patches = N.new('ShaderNodeTexNoise')
    patches.inputs['Scale'].default_value = 0.09
    patches.inputs['Detail'].default_value = 4
    L.new(coord.outputs['Object'], patches.inputs['Vector'])
    patch_mask = N.new('ShaderNodeMapRange')
    patch_mask.inputs['From Min'].default_value = 0.52
    patch_mask.inputs['From Max'].default_value = 0.62
    L.new(patches.outputs['Fac'], patch_mask.inputs['Value'])
    scrub = mix(noise.outputs['Fac'], rgb((0.13, 0.15, 0.055)), rgb((0.22, 0.21, 0.09)))
    scrub = mix(patch_mask.outputs['Result'], scrub, rgb((0.27, 0.17, 0.085)))
    cleared = N.new('ShaderNodeAttribute')
    cleared.attribute_name = 'cleared'
    ground = mix(cleared.outputs['Fac'], ground, scrub)
    soil = mix(noise.outputs['Fac'], rgb((0.30, 0.15, 0.07)), rgb((0.42, 0.24, 0.12)))
    ground = mix(slope.outputs['Result'], ground, soil)
    disturb = N.new('ShaderNodeAttribute')
    disturb.attribute_name = 'disturb'
    churned = mix(noise.outputs['Fac'], rgb((0.17, 0.11, 0.06)), rgb((0.25, 0.17, 0.09)))
    churned = mix(crowns.outputs['Distance'], churned, rgb((0.13, 0.15, 0.06)))
    ground = mix(disturb.outputs['Fac'], ground, churned)
    # siege trenches can be revealed over time: a trench shows where its age is
    # below the material's TrenchProgress value (1 = every trench dug)
    trench = N.new('ShaderNodeAttribute')
    trench.attribute_name = 'trench'
    age = N.new('ShaderNodeAttribute')
    age.attribute_name = 'age'
    progress = N.new('ShaderNodeValue')
    progress.name = 'TrenchProgress'
    progress.outputs[0].default_value = 1.0
    dug = N.new('ShaderNodeMath')
    dug.operation = 'LESS_THAN'
    L.new(age.outputs['Fac'], dug.inputs[0])
    L.new(progress.outputs[0], dug.inputs[1])
    shown = N.new('ShaderNodeMath')
    shown.operation = 'MULTIPLY'
    L.new(trench.outputs['Fac'], shown.inputs[0])
    L.new(dug.outputs[0], shown.inputs[1])
    ground = mix(shown.outputs[0], ground, rgb((0.07, 0.045, 0.025)))
    L.new(ground, bsdf.inputs['Base Color'])

    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    detail = N.new('ShaderNodeTexNoise')
    detail.inputs['Scale'].default_value = 0.6
    L.new(coord.outputs['Object'], detail.inputs['Vector'])
    L.new(detail.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def build_water(collection):
    obj = primitive('plane', collection, size=1.0, location=(KNOLL[0], KNOLL[1], 0.05))
    obj.scale = (900, 1500, 1)
    mat = principled('Water', (0.03, 0.045, 0.045), roughness=0.3)
    return with_material(obj, mat)


# -------------------------------------------------------------- forest
def _tree_variants(collection):
    trunk = principled('Bark', (0.09, 0.06, 0.04), 0.9)
    leaves = [principled(f'Leaves{i}', c, 0.85) for i, c in enumerate(
        [(0.05, 0.10, 0.035), (0.08, 0.13, 0.04), (0.11, 0.14, 0.05)])]
    variants = []
    for i, (height_m, crown) in enumerate([(7, 3.4), (11, 4.2), (5, 2.6)]):
        stem = primitive('cylinder', collection, vertices=6, radius=0.25, depth=height_m * 0.6,
                         location=(0, 0, height_m * 0.3))
        with_material(stem, trunk)
        parts = [stem]
        for j, (dx, dy, dz, s) in enumerate([(0, 0, 0.75, 1.0), (0.45, 0.2, 0.6, 0.7), (-0.4, -0.25, 0.62, 0.72)]):
            blob = primitive('ico_sphere', collection, subdivisions=1, radius=crown * s,
                             location=(dx * crown, dy * crown, height_m * dz))
            blob.scale.z = 0.8
            with_material(blob, leaves[(i + j) % 3])
            parts.append(blob)
        bpy.ops.object.select_all(action='DESELECT')
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = stem
        bpy.ops.object.join()
        stem.name = f'Tree{i}'
        variants.append(stem)
    return variants


def scatter(name, points, prototypes, collection, scales=None, yaw=None, seed=0):
    """Instances prototypes at points with geometry nodes (fast to render)."""
    rng = np.random.default_rng(seed)
    count = len(points)
    proto_col = bpy.data.collections.new(f'{name}Proto')
    for p in prototypes:
        for c in list(p.users_collection):
            c.objects.unlink(p)
        proto_col.objects.link(p)
        p.location = (0, 0, 0)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(count)
    mesh.vertices.foreach_set('co', np.asarray(points, dtype=np.float32).ravel())
    for attr_name, kind, values in (
        ('variant', 'INT', rng.integers(0, len(prototypes), count)),
        ('scale', 'FLOAT', scales if scales is not None else rng.uniform(0.75, 1.3, count)),
        ('yaw', 'FLOAT', yaw if yaw is not None else rng.uniform(0, math.tau, count)),
    ):
        attr = mesh.attributes.new(attr_name, kind, 'POINT')
        attr.data.foreach_set('value', np.asarray(values).astype(np.int32 if kind == 'INT' else np.float32))
    obj = link(bpy.data.objects.new(name, mesh), collection)

    tree = bpy.data.node_groups.new(f'{name}Scatter', 'GeometryNodeTree')
    tree.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = tree.nodes, tree.links
    gin, gout = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    inst = N.new('GeometryNodeInstanceOnPoints')
    info = N.new('GeometryNodeCollectionInfo')
    info.inputs['Collection'].default_value = proto_col
    info.inputs['Separate Children'].default_value = True
    info.inputs['Reset Children'].default_value = True
    variant = N.new('GeometryNodeInputNamedAttribute')
    variant.data_type = 'INT'
    variant.inputs['Name'].default_value = 'variant'
    scale = N.new('GeometryNodeInputNamedAttribute')
    scale.data_type = 'FLOAT'
    scale.inputs['Name'].default_value = 'scale'
    yaw_attr = N.new('GeometryNodeInputNamedAttribute')
    yaw_attr.data_type = 'FLOAT'
    yaw_attr.inputs['Name'].default_value = 'yaw'
    combine = N.new('ShaderNodeCombineXYZ')
    L.new(yaw_attr.outputs['Attribute'], combine.inputs['Z'])
    L.new(gin.outputs[0], inst.inputs['Points'])
    L.new(info.outputs[0], inst.inputs['Instance'])
    inst.inputs['Pick Instance'].default_value = True
    L.new(variant.outputs['Attribute'], inst.inputs['Instance Index'])
    L.new(combine.outputs[0], inst.inputs['Rotation'])
    L.new(scale.outputs['Attribute'], inst.inputs['Scale'])
    L.new(inst.outputs[0], gout.inputs[0])
    mod = obj.modifiers.new('Scatter', 'NODES')
    mod.node_group = tree
    return obj


def build_forest(collection, count=14000, seed=7):
    """Trees where the camera passes close (the south ridge, the valley rim and
    a few tree lines on the floor); farther hills read as forest from the
    canopy shading on the terrain."""
    rng = np.random.default_rng(seed)
    pts = []
    while len(pts) < count:
        x = rng.uniform(-900, 900, count) + KNOLL[0]
        y = rng.uniform(-900, 1100, count) + KNOLL[1]
        r = np.sqrt((x / VALLEY_AX) ** 2 + (y / VALLEY_AY) ** 2)
        clump = fbm(x, y, 120, 3, seed=41)
        near_gun = np.hypot(x - GUN[0], y - GUN[1])
        keep = (r > 0.86) & (r < 1.7) & (clump > 0.42) & (near_gun > 15)
        keep &= rng.random(count) < np.where(near_gun < 350, 0.9, 0.35)
        clear_ground = (np.abs(x - AIRSTRIP[0][0]) > AIRSTRIP_HALF_W + 40) & \
            (np.hypot(x - COMMAND[0], y - COMMAND[1]) > 70) & (trench_distance(x, y) > 8)
        keep |= (r < 0.8) & (clump > 0.66) & (knoll_distance(x, y) > 70) & clear_ground & (rng.random(count) < 0.12)
        for px, py in zip(x[keep], y[keep]):
            pts.append((px, py))
    pts = np.array(pts[:count])
    z = height(pts[:, 0], pts[:, 1]) - 0.4
    points = np.column_stack([pts, z])
    variants = _tree_variants(collection)
    scales = rng.uniform(0.85, 1.45, count)
    return scatter('Forest', points, variants, collection, scales=scales, seed=seed)


# ------------------------------------------------------------- outpost
def build_outpost(collection):
    earth = principled('Earthworks', (0.21, 0.14, 0.075), 0.95)
    logs = principled('Logs', (0.12, 0.08, 0.045), 0.85)
    sand = principled('Sandbags', (0.24, 0.20, 0.13), 0.95)
    dark = principled('Doorway', (0.01, 0.008, 0.006), 1.0)
    steel = principled('Wire', (0.16, 0.15, 0.13), 0.6)

    # earth parapet around the crown, open toward the approach trench
    ring = []
    segs, profile = 120, [(-2.2, 0.0), (-1.2, 0.9), (0.0, 1.35), (1.3, 0.8), (2.4, 0.0)]
    gap = math.atan2(APPROACH_TRENCH[-1][1] - KNOLL[1], APPROACH_TRENCH[-1][0] - KNOLL[0])
    for i in range(segs + 1):
        a = gap + 0.22 + (math.tau - 0.44) * i / segs
        for dr, dz in profile:
            rr = float(ring_radius(a)) + 2.6 + dr
            px, py = KNOLL[0] + rr * math.cos(a), KNOLL[1] + rr * math.sin(a)
            ring.append((px, py, h1(px, py, trenches=False) + dz - 0.15))
    faces = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j)
             for i in range(segs) for j in range(4)]
    mesh_object('Parapet', ring, faces, earth, collection)

    bunkers = []
    for idx, (ang, size) in enumerate([(-1.75, (6.0, 4.4)), (-0.65, (5.0, 3.8)), (2.2, (5.6, 4.0))]):
        cx = KNOLL[0] + 7.5 * math.cos(ang)
        cy = KNOLL[1] + 7.5 * math.sin(ang)
        bunkers.append(_bunker(collection, (cx, cy), size, ang, earth, logs, sand, dark, idx))

    # revetment stakes along both trench walls, sandbags on the parapet side
    stakes = []
    for side in (-1, 1):
        pts = _polyline_samples(APPROACH_TRENCH, 0.9) + _circle_samples(KNOLL, RING_TRENCH_R, 1.6)
        for (px, py, nx, ny) in pts:
            # posts just inside the revetment, from the trench floor to above the lip
            sx, sy = px + nx * side * (TRENCH_HALF_W - 0.17), py + ny * side * (TRENCH_HALF_W - 0.17)
            stakes.append((sx, sy, h1(sx, sy, trenches=False) - TRENCH_DEPTH))
    stake = primitive('cylinder', collection, vertices=6, radius=0.06, depth=2.75, location=(0, 0, 1.0))
    with_material(stake, logs)
    bag = primitive('cube', collection, size=1.0)
    bag.scale = (0.75, 0.4, 0.28)
    bevel = bag.modifiers.new('Round', 'BEVEL')
    bevel.width, bevel.segments = 0.12, 2
    with_material(bag, sand)
    bag_samples = _polyline_samples(APPROACH_TRENCH[-3:], 0.8) + _circle_samples(KNOLL, RING_TRENCH_R, 0.8, every=7)
    bags = []
    for (px, py, nx, ny) in bag_samples:
        sx, sy = px - nx * (TRENCH_HALF_W + 0.5), py - ny * (TRENCH_HALF_W + 0.5)
        bags.append((sx, sy, h1(sx, sy, trenches=False) + 0.05))
    scatter('Stakes', stakes, [stake], collection, scales=np.ones(len(stakes)), yaw=np.zeros(len(stakes)), seed=3)
    yaw = [math.atan2(ny, nx) + math.pi / 2 for (_, _, nx, ny) in bag_samples]
    scatter('Sandbags', bags, [bag], collection, scales=np.ones(len(bags)), yaw=np.array(yaw), seed=4)

    # two belts of barbed-wire pickets with strands between them
    for belt, radius in enumerate((33.0, 38.5)):
        pickets = []
        n = int(math.tau * radius / 3.0)
        for i in range(n):
            a = math.tau * i / n
            px, py = KNOLL[0] + radius * math.cos(a), KNOLL[1] + radius * math.sin(a)
            pickets.append((px, py, h1(px, py)))
        post = primitive('cube', collection, size=1.0, location=(0, 0, 0.7))
        post.scale = (0.08, 0.08, 1.5)
        bpy.ops.object.transform_apply(location=True, scale=True)
        with_material(post, logs)
        scatter(f'Pickets{belt}', pickets, [post], collection, scales=np.ones(n), yaw=np.zeros(n), seed=belt)
        for level in (0.45, 1.05, 1.35):
            curve = bpy.data.curves.new(f'Wire{belt}_{level}', 'CURVE')
            curve.dimensions = '3D'
            curve.bevel_depth = 0.022
            spline = curve.splines.new('POLY')
            spline.points.add(len(pickets))
            for i, (px, py, pz) in enumerate(pickets + [pickets[0]]):
                sag = 0.12 if i % 2 else 0.0
                spline.points[i].co = (px, py, pz + level - sag, 1)
            wire = link(bpy.data.objects.new(f'Wire{belt}_{level}', curve), collection)
            wire.data.materials.append(steel)
        # strands crossing diagonally between neighbouring pickets
        for phase in (0, 1):
            pts = []
            for i, (px, py, pz) in enumerate(pickets + [pickets[0]]):
                pts.append((px, py, pz + (1.3 if (i + phase) % 2 else 0.25)))
            _wire_curve(f'WireX{belt}{phase}', pts, steel, collection, 0.02)
    # a coil of concertina wire on the ground between the two belts
    coil, radius, pitch, loop = [], 35.75, 0.55, 0.5
    n = int(math.tau * radius / pitch * 10)
    for i in range(n + 1):
        a = math.tau * i / n
        w = math.tau * i / 10
        rr = radius + loop * math.cos(w)
        px, py = KNOLL[0] + rr * math.cos(a), KNOLL[1] + rr * math.sin(a)
        coil.append((px, py, h1(px, py) + loop + 0.05 + loop * math.sin(w)))
    _wire_curve('Concertina', coil, steel, collection, 0.015)
    return bunkers


def _wire_curve(name, points, material, collection, depth):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = depth
    curve.bevel_resolution = 0
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for i, (px, py, pz) in enumerate(points):
        spline.points[i].co = (px, py, pz, 1)
    obj = link(bpy.data.objects.new(name, curve), collection)
    obj.data.materials.append(material)
    return obj


def ribbon(name, points, profile, step, collection, material, closed=False):
    """A mesh swept along a polyline. `profile` is a list of (side offset, height
    above the undug ground). Faces run in order along the line, so a Build
    modifier reveals the ribbon from its first point to its last."""
    samples = _polyline_samples(points, step)
    last = points[-1]
    ax, ay = points[-2]
    length = math.hypot(last[0] - ax, last[1] - ay)
    samples.append((last[0], last[1], -(last[1] - ay) / length, (last[0] - ax) / length))
    verts = []
    for (px, py, nx, ny) in samples:
        for off, dz in profile:
            vx, vy = px + nx * off, py + ny * off
            verts.append((vx, vy, h1(vx, vy, trenches=False) + dz))
    k = len(profile)
    faces = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j)
             for i in range(len(samples) - 1) for j in range(k - 1)]
    return mesh_object(name, verts, faces, material, collection)


def raw_earth(name='RawEarth', color=(0.25, 0.15, 0.08)):
    """Freshly dug earth: mottled colour, clods in the bump."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    set_input(bsdf, ['Roughness'], 0.96)
    set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.1)
    coord = N.new('ShaderNodeTexCoord')
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1.4
    noise.inputs['Detail'].default_value = 8.0
    L.new(coord.outputs['Object'], noise.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (color[0] * 0.55, color[1] * 0.55, color[2] * 0.55, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (color[0] * 1.15, color[1] * 1.1, color[2] * 1.05, 1)
    L.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    clods = N.new('ShaderNodeTexVoronoi')
    clods.inputs['Scale'].default_value = 9.0
    L.new(coord.outputs['Object'], clods.inputs['Vector'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.8
    bump.inputs['Distance'].default_value = 0.08
    L.new(clods.outputs['Distance'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def wattle_material():
    """Woven bamboo and branch revetment holding up a trench wall."""
    mat = bpy.data.materials.new('Wattle')
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    set_input(bsdf, ['Roughness'], 0.9)
    coord = N.new('ShaderNodeTexCoord')
    weave = N.new('ShaderNodeTexWave')
    weave.wave_type = 'BANDS'
    weave.bands_direction = 'Z'
    weave.inputs['Scale'].default_value = 7.5
    weave.inputs['Distortion'].default_value = 4.0
    weave.inputs['Detail'].default_value = 3.0
    weave.inputs['Detail Scale'].default_value = 2.0
    L.new(coord.outputs['Object'], weave.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.09, 0.065, 0.035, 1)
    ramp.color_ramp.elements[1].color = (0.24, 0.18, 0.10, 1)
    L.new(weave.outputs['Fac'], ramp.inputs['Fac'])
    grime = N.new('ShaderNodeTexNoise')
    grime.inputs['Scale'].default_value = 0.6
    L.new(coord.outputs['Object'], grime.inputs['Vector'])
    mix = N.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 0.7
    L.new(ramp.outputs['Color'], mix.inputs['Color1'])
    L.new(grime.outputs['Color'], mix.inputs['Color2'])
    L.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    L.new(weave.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def build_siege_works(collection):
    """Separate meshes for the dug works: wattle walls inside the approach
    trench, spoil berms along it, and spoil berms along each siege trench
    (returned so a shot can grow them with a Build modifier)."""
    spoil = raw_earth('Spoil', (0.26, 0.15, 0.075))
    wattle = wattle_material()
    wall_w = TRENCH_HALF_W - 0.1
    floor = -TRENCH_DEPTH + 0.15
    for side in (-1, 1):
        ribbon(f'Revetment{side:+d}', APPROACH_TRENCH,
               [(side * wall_w, floor), (side * wall_w, 0.25), (side * (wall_w + 0.5), 0.12)],
               0.8, collection, wattle)
        ribbon(f'ApproachBerm{side:+d}', APPROACH_TRENCH,
               [(side * (TRENCH_HALF_W + 0.2), 0.05), (side * (TRENCH_HALF_W + 1.0), 0.75),
                (side * (TRENCH_HALF_W + 2.2), 0.45), (side * (TRENCH_HALF_W + 3.6), -0.05)],
               1.6, collection, spoil)
    berms = []
    for i, line in enumerate(SIEGE_TRENCHES):
        for side in (-1, 1):
            berms.append(ribbon(f'SiegeBerm{i}{side:+d}', line,
                                [(side * (TRENCH_HALF_W + 0.2), 0.05), (side * (TRENCH_HALF_W + 1.3), 0.85),
                                 (side * (TRENCH_HALF_W + 3.2), -0.1)],
                                1.5, collection, spoil))
    return berms


def _polyline_samples(points, step):
    out = []
    for (ax, ay), (bx, by) in zip(points[:-1], points[1:]):
        length = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / length, (bx - ax) / length
        for k in range(int(length / step)):
            t = k * step / length
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t, nx, ny))
    return out


def _circle_samples(center, radius, step, every=None):
    """Points along the (irregular) ring trench with outward normals."""
    n = int(math.tau * radius / step)
    out = []
    for i in range(n):
        if every and (i // every) % 2:
            continue
        a = math.tau * i / n
        r = float(ring_radius(a))
        out.append((center[0] + r * math.cos(a), center[1] + r * math.sin(a), math.cos(a), math.sin(a)))
    return out


def _bunker(collection, center, size, facing, earth, logs, sand, dark, idx):
    """Log-roofed dugout under an earth mound, with a framed entrance."""
    cx, cy = center
    ground = h1(cx, cy, trenches=False)
    yaw = facing + math.pi  # entrance faces the crown centre
    w, d = size
    mound = primitive('uv_sphere', collection, segments=24, ring_count=12, radius=1.0,
                      location=(cx, cy, ground - 0.4))
    mound.scale = (w * 0.75, d * 0.75, 2.1)
    mound.rotation_euler.z = yaw
    with_material(mound, earth)
    disp = mound.modifiers.new('Lumps', 'DISPLACE')
    tex = bpy.data.textures.new(f'Lumps{idx}', 'CLOUDS')
    tex.noise_scale = 0.6
    disp.texture, disp.strength = tex, 0.25

    fwd = Vector((math.cos(yaw), math.sin(yaw), 0))
    side = Vector((-fwd.y, fwd.x, 0))
    door = Vector((cx, cy, ground)) + fwd * (d * 0.62)
    for k in range(-3, 4):  # log roof edge over the entrance
        log = primitive('cylinder', collection, vertices=8, radius=0.17, depth=2.4,
                        location=door + side * (k * 0.36) + Vector((0, 0, 1.75)) - fwd * 0.5)
        log.rotation_euler = (0, math.pi / 2, yaw)
        with_material(log, logs)
    for s in (-1, 1):
        post = primitive('cylinder', collection, vertices=8, radius=0.16, depth=1.9,
                         location=door + side * (s * 0.75) + Vector((0, 0, 0.75)))
        with_material(post, logs)
    lintel = primitive('cylinder', collection, vertices=8, radius=0.17, depth=2.0,
                       location=door + Vector((0, 0, 1.62)))
    lintel.rotation_euler = (math.pi / 2, 0, yaw)
    with_material(lintel, logs)
    opening = primitive('plane', collection, size=1.0, location=door - fwd * 0.12 + Vector((0, 0, 0.7)))
    opening.scale = (1.35, 1.0, 1.55)
    opening.rotation_euler = (math.pi / 2, 0, yaw + math.pi / 2)
    with_material(opening, dark)
    for s in (-1, 1):  # sandbag cheeks either side of the door
        for row in range(3):
            for col in range(2):
                bag = primitive('cube', collection, size=1.0,
                                location=door + side * (s * (1.25 + col * 0.62)) + fwd * 0.15
                                + Vector((0, 0, 0.16 + row * 0.3)))
                bag.scale = (0.6, 0.38, 0.27)
                bag.rotation_euler.z = yaw + math.pi / 2
                with_material(bag, sand)
    return {'center': (cx, cy, ground), 'door': tuple(door), 'yaw': yaw}


# ------------------------------------------------------------- howitzer
def build_howitzer(collection, location, heading):
    """A 1950s field howitzer: wheels, shield, barrel on a cradle, split trail.
    No markings. Returns the root, the recoiling barrel and the muzzle."""
    olive = principled('GunOlive', (0.11, 0.12, 0.07), 0.6)
    rubber = principled('Tyre', (0.02, 0.02, 0.02), 0.9)
    gx, gy, gz = location
    root = link(bpy.data.objects.new('Howitzer', None), collection)
    root.location = (gx, gy, gz)
    root.rotation_euler.z = heading

    def part(obj):
        obj.parent = root
        return obj

    for s in (-1, 1):
        wheel = part(primitive('cylinder', collection, vertices=20, radius=0.58, depth=0.28,
                               location=(s * 1.05, 0.0, 0.58)))
        wheel.rotation_euler.y = math.pi / 2
        with_material(wheel, rubber)
        hub = part(primitive('cylinder', collection, vertices=12, radius=0.3, depth=0.32,
                             location=(s * 1.05, 0.0, 0.58)))
        hub.rotation_euler.y = math.pi / 2
        with_material(hub, olive)
        trail = part(primitive('cube', collection, size=1.0, location=(s * 0.55, -1.9, 0.38)))
        trail.scale = (0.16, 3.4, 0.22)
        trail.rotation_euler = (math.radians(6), 0, s * math.radians(-12))
        with_material(trail, olive)
        spade = part(primitive('cube', collection, size=1.0, location=(s * 0.9, -3.55, 0.12)))
        spade.scale = (0.5, 0.08, 0.45)
        with_material(spade, olive)
    axle = part(primitive('cylinder', collection, vertices=10, radius=0.09, depth=2.1, location=(0, 0, 0.58)))
    axle.rotation_euler.y = math.pi / 2
    with_material(axle, olive)
    shield = part(primitive('cube', collection, size=1.0, location=(0, 0.35, 1.0)))
    shield.scale = (2.3, 0.05, 1.05)
    shield.rotation_euler.x = math.radians(-8)
    with_material(shield, olive)
    cradle = part(primitive('cube', collection, size=1.0, location=(0, -0.2, 0.95)))
    cradle.scale = (0.42, 1.9, 0.36)
    cradle.rotation_euler.x = math.radians(14)
    with_material(cradle, olive)

    barrel_pivot = link(bpy.data.objects.new('BarrelPivot', None), collection)
    barrel_pivot.parent = root
    barrel_pivot.location = (0, 0.0, 1.05)
    barrel_pivot.rotation_euler.x = math.radians(14)
    recoil = link(bpy.data.objects.new('Recoil', None), collection)
    recoil.parent = barrel_pivot
    barrel = primitive('cylinder', collection, vertices=16, radius=0.085, depth=2.6, location=(0, 1.3, 0))
    barrel.rotation_euler.x = math.pi / 2
    barrel.parent = recoil
    with_material(barrel, olive)
    brake = primitive('cylinder', collection, vertices=12, radius=0.12, depth=0.25, location=(0, 2.55, 0))
    brake.rotation_euler.x = math.pi / 2
    brake.parent = recoil
    with_material(brake, olive)
    muzzle = link(bpy.data.objects.new('Muzzle', None), collection)
    muzzle.parent = recoil
    muzzle.location = (0, 2.7, 0)
    return root, recoil, muzzle


def build_gun_pit(collection, location, heading):
    """Crescent earth wall, log revetment and camouflage branches round the gun."""
    earth = principled('PitEarth', (0.28, 0.17, 0.09), 0.95)
    logs = principled('PitLogs', (0.19, 0.12, 0.06), 0.85)
    gx, gy, gz = location
    verts, segs = [], 40
    profile = [(-1.6, 0.0), (-0.9, 1.0), (0.0, 1.35), (1.2, 0.7), (2.4, 0.0)]
    for i in range(segs + 1):
        a = heading + math.pi / 2 - math.radians(115) + math.radians(230) * i / segs
        for dr, dz in profile:
            rr = 5.6 + dr
            verts.append((gx + rr * math.cos(a), gy + rr * math.sin(a), gz + dz - 0.1))
    faces = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(segs) for j in range(4)]
    mesh_object('GunPit', verts, faces, earth, collection)
    for i in range(18):
        a = heading + math.pi / 2 - math.radians(105) + math.radians(210) * i / 17
        post = primitive('cylinder', collection, vertices=6, radius=0.12, depth=1.5,
                         location=(gx + 4.2 * math.cos(a), gy + 4.2 * math.sin(a), gz + 0.6))
        with_material(post, logs)
    leaves = principled('Camo', (0.07, 0.12, 0.04), 0.85)
    rng = np.random.default_rng(5)
    for i in range(30):
        a = heading + math.pi / 2 - math.radians(110) + math.radians(220) * rng.random()
        rr = 5.4 + rng.random() * 2.2
        bush = primitive('ico_sphere', collection, subdivisions=1, radius=0.35 + rng.random() * 0.45,
                         location=(gx + rr * math.cos(a), gy + rr * math.sin(a), gz + 1.1 + rng.random() * 0.5))
        bush.scale.z = 0.6
        with_material(bush, leaves)


def build_soldier(collection, location, yaw, pose='stand', name='Soldier'):
    """Simple illustrated figure: uniform, leaf-covered hat, no insignia."""
    cloth = principled(f'{name}Cloth', (0.20, 0.22, 0.13), 0.9)
    skin = principled(f'{name}Skin', (0.45, 0.30, 0.20), 0.7)
    hat = principled(f'{name}Hat', (0.12, 0.17, 0.06), 0.9)
    root = link(bpy.data.objects.new(name, None), collection)
    root.location = location
    root.rotation_euler.z = yaw
    crouch = 0.55 if pose == 'kneel' else 0.0

    def part(obj, mat):
        obj.parent = root
        with_material(obj, mat)
        return obj

    torso = part(primitive('cylinder', collection, vertices=10, radius=0.2, depth=0.62,
                           location=(0, 0, 1.22 - crouch)), cloth)
    torso.scale = (1.0, 0.7, 1.0)
    part(primitive('uv_sphere', collection, segments=12, ring_count=8, radius=0.13,
                   location=(0, 0, 1.66 - crouch)), skin)
    part(primitive('cylinder', collection, vertices=14, radius=0.3, depth=0.04,
                   location=(0, 0, 1.76 - crouch)), hat)
    part(primitive('uv_sphere', collection, segments=12, ring_count=6, radius=0.17,
                   location=(0, 0, 1.8 - crouch)), hat)
    for s in (-1, 1):
        leg = part(primitive('cylinder', collection, vertices=8, radius=0.085, depth=0.9,
                             location=(s * 0.11, 0.0 if pose != 'kneel' else 0.25,
                                       0.45 if pose != 'kneel' else 0.3)), cloth)
        if pose == 'kneel':
            leg.rotation_euler.x = math.radians(80 if s < 0 else 10)
        arm = part(primitive('cylinder', collection, vertices=8, radius=0.065, depth=0.66,
                             location=(s * 0.27, 0.15, 1.2 - crouch)), cloth)
        arm.rotation_euler.x = math.radians(-35 if pose != 'cover' else -150)
    return root


# ------------------------------------------------------- effects
def smoke_material(name, color=(0.32, 0.30, 0.28), density=6.0, fire=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    N.remove(N['Principled BSDF'])
    out = N['Material Output']
    vol = N.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*color, 1)
    vol.inputs['Anisotropy'].default_value = 0.45
    coord = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(coord.outputs['Object'], sep.inputs[0])
    zt = N.new('ShaderNodeMapRange')        # 0 at the base, 1 at the top
    zt.inputs['From Min'].default_value = -1.0
    zt.inputs['From Max'].default_value = 1.0
    L.new(sep.outputs['Z'], zt.inputs['Value'])
    width = N.new('ShaderNodeMath')          # the plume widens as it rises
    width.operation = 'MULTIPLY_ADD'
    width.inputs[1].default_value = 0.45
    width.inputs[2].default_value = 0.25
    L.new(zt.outputs['Result'], width.inputs[0])
    xy = N.new('ShaderNodeCombineXYZ')
    L.new(sep.outputs['X'], xy.inputs['X'])
    L.new(sep.outputs['Y'], xy.inputs['Y'])
    rad = N.new('ShaderNodeVectorMath')
    rad.operation = 'LENGTH'
    L.new(xy.outputs[0], rad.inputs[0])
    ratio = N.new('ShaderNodeMath')
    ratio.operation = 'DIVIDE'
    L.new(rad.outputs['Value'], ratio.inputs[0])
    L.new(width.outputs[0], ratio.inputs[1])
    falloff = N.new('ShaderNodeMapRange')
    falloff.inputs['From Min'].default_value = 1.0
    falloff.inputs['From Max'].default_value = 0.35
    L.new(ratio.outputs[0], falloff.inputs['Value'])
    top = N.new('ShaderNodeMapRange')
    top.inputs['From Min'].default_value = 1.0
    top.inputs['From Max'].default_value = 0.55
    L.new(zt.outputs['Result'], top.inputs['Value'])
    noise = N.new('ShaderNodeTexNoise')
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = 2.2
    noise.inputs['Detail'].default_value = 6
    noise.inputs['Roughness'].default_value = 0.6
    L.new(coord.outputs['Object'], noise.inputs['Vector'])
    nramp = N.new('ShaderNodeMapRange')
    nramp.inputs['From Min'].default_value = 0.38
    nramp.inputs['From Max'].default_value = 0.68
    L.new(noise.outputs['Fac'], nramp.inputs['Value'])
    m1 = N.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    L.new(falloff.outputs['Result'], m1.inputs[0])
    L.new(nramp.outputs['Result'], m1.inputs[1])
    m2 = N.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    L.new(m1.outputs[0], m2.inputs[0])
    L.new(top.outputs['Result'], m2.inputs[1])
    dens = N.new('ShaderNodeMath')
    dens.operation = 'MULTIPLY'
    dens.name = 'Density'
    dens.inputs[1].default_value = density
    L.new(m2.outputs[0], dens.inputs[0])
    L.new(dens.outputs[0], vol.inputs['Density'])
    if fire:
        base = N.new('ShaderNodeMapRange')
        base.inputs['From Min'].default_value = 0.35
        base.inputs['From Max'].default_value = 0.0
        L.new(zt.outputs['Result'], base.inputs['Value'])
        glow = N.new('ShaderNodeMath')
        glow.operation = 'MULTIPLY'
        glow.name = 'Glow'
        glow.inputs[1].default_value = 0.0
        shaped = N.new('ShaderNodeMath')     # glow only inside the plume's shape
        shaped.operation = 'MULTIPLY'
        L.new(base.outputs['Result'], shaped.inputs[0])
        L.new(m1.outputs[0], shaped.inputs[1])
        L.new(shaped.outputs[0], glow.inputs[0])
        L.new(glow.outputs[0], vol.inputs['Emission Strength'])
        vol.inputs['Emission Color'].default_value = (1.0, 0.45, 0.12, 1)
    L.new(vol.outputs[0], out.inputs['Volume'])
    return mat


def smoke_plume(collection, name, base, start, end, height_m, width_m, color=(0.30, 0.28, 0.26),
                drift=(6.0, 2.0), density=5.0, fire_frames=0, seed=0.0):
    """Volumetric plume that appears at `start`, grows and drifts with the wind."""
    mat = smoke_material(f'{name}Mat', color, density, fire=fire_frames > 0)
    obj = primitive('cube', collection, size=2.0, location=base)
    obj.name = name
    with_material(obj, mat)
    bx, by, bz = base

    def place(frame, grow):
        hgt = max(0.05, height_m * grow)
        wid = max(0.05, width_m * (0.35 + 0.65 * grow))
        t = (frame - start) / max(1, end - start)
        key(obj, 'location', frame, (bx + drift[0] * t, by + drift[1] * t, bz + hgt * 0.5 - 0.5))
        key(obj, 'scale', frame, (wid, wid, hgt * 0.5))

    obj.hide_render = True
    obj.keyframe_insert('hide_render', frame=start - 1)
    obj.hide_render = False
    obj.keyframe_insert('hide_render', frame=start)
    place(start, 0.08)
    place(start + 8, 0.45)
    place(start + 30, 0.8)
    place(end, 1.0)
    w = mat.node_tree.nodes['Noise Texture'].inputs['W']
    w.default_value = seed
    w.keyframe_insert('default_value', frame=start)
    w.default_value = seed + 0.06 * (end - start)
    w.keyframe_insert('default_value', frame=end)
    if fire_frames:
        glow = mat.node_tree.nodes['Glow'].inputs[1]
        for f, v in ((start - 1, 0.0), (start, 14.0), (start + fire_frames, 0.0)):
            glow.default_value = v
            glow.keyframe_insert('default_value', frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'LINEAR'
    return obj


def flash(collection, name, location, frames, energy=4.0e5, radius=2.0, color=(1.0, 0.62, 0.28), fireball=True,
          stretch=1.0, yaw=0.0, glow=60.0):
    """Light spikes plus an emissive fireball at each frame in `frames`."""
    light_data = bpy.data.lights.new(name, 'POINT')
    light_data.color = color
    light_data.shadow_soft_size = radius
    light = link(bpy.data.objects.new(name, light_data), collection)
    light.location = location
    for f in frames:
        for df, e in ((-1, 0.0), (0, energy), (1, energy * 0.55), (3, energy * 0.15), (6, 0.0)):
            light_data.energy = e
            light_data.keyframe_insert('energy', frame=f + df)
    ball = None
    if fireball:
        mat = principled(f'{name}Fire', (1.0, 0.5, 0.15), 1.0, emission=color, strength=glow)
        ball = primitive('ico_sphere', collection, subdivisions=2, radius=1.0, location=location)
        ball.name = f'{name}Ball'
        ball.rotation_euler.z = yaw
        with_material(ball, mat)
        for f in frames:
            for df, s in ((-1, 0.001), (0, radius * 0.6), (2, radius * 1.4), (4, radius * 1.6), (6, 0.001)):
                key(ball, 'scale', f + df, (s, s * stretch, s * 0.8))
    return light, ball


# ------------------------------------------------------- sky, light, render
SKY_PALETTES = {
    # horizon, low sky, zenith, lit cloud, background strength, sun colour, sun energy
    'dusk': ((0.78, 0.46, 0.25), (0.62, 0.44, 0.38), (0.16, 0.22, 0.40), (0.95, 0.62, 0.42), 0.75, (1.0, 0.64, 0.40), 5.0),
    'day': ((0.72, 0.70, 0.62), (0.48, 0.58, 0.70), (0.16, 0.30, 0.58), (0.95, 0.93, 0.88), 0.9, (1.0, 0.90, 0.78), 5.5),
    'golden': ((0.92, 0.55, 0.26), (0.72, 0.52, 0.40), (0.22, 0.28, 0.46), (1.0, 0.70, 0.44), 0.8, (1.0, 0.58, 0.30), 5.5),
    'dawn': ((0.86, 0.62, 0.50), (0.56, 0.52, 0.60), (0.14, 0.20, 0.38), (0.98, 0.76, 0.64), 0.7, (1.0, 0.70, 0.52), 4.5),
    'night': ((0.04, 0.06, 0.12), (0.025, 0.04, 0.09), (0.008, 0.012, 0.035), (0.08, 0.09, 0.14), 0.35, (0.50, 0.62, 1.0), 0.15),
}


def sun_rotation(elevation, azimuth):
    el, az = math.radians(elevation), math.radians(azimuth)
    direction = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    return (-direction).to_track_quat('-Z', 'Y').to_euler()


def set_palette(sky, name, frame=None):
    """Apply (and optionally keyframe) a sky palette on the rig from build_sky_and_light."""
    horizon, low, zenith, cloud, strength, sun_color, sun_energy = SKY_PALETTES[name]
    elements = sky['ramp'].color_ramp.elements
    for element, color in zip(sorted(elements, key=lambda e: e.position), (horizon, low, zenith)):
        element.color = (*color, 1)
    sky['cloud'].default_value = (*cloud, 1)
    sky['strength'].default_value = strength
    sky['sun'].data.color = sun_color
    sky['sun'].data.energy = sun_energy
    if frame is not None:
        for element in elements:
            element.keyframe_insert('color', frame=frame)
        sky['cloud'].keyframe_insert('default_value', frame=frame)
        sky['strength'].keyframe_insert('default_value', frame=frame)
        sky['sun'].data.keyframe_insert('color', frame=frame)
        sky['sun'].data.keyframe_insert('energy', frame=frame)


def build_sky_and_light(sun_elevation=24.0, sun_azimuth=160.0, fog=0.00018, palette='dusk'):
    world = bpy.data.worlds.new('Dusk')
    bpy.context.scene.world = world
    world.use_nodes = True
    N, L = world.node_tree.nodes, world.node_tree.links
    bg = N['Background']
    coord = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(coord.outputs['Generated'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.78, 0.46, 0.25, 1)
    e[1].position, e[1].color = 0.4, (0.16, 0.22, 0.40, 1)
    mid = e.new(0.1)
    mid.color = (0.62, 0.44, 0.38, 1)
    L.new(sep.outputs['Z'], ramp.inputs['Fac'])
    # a band of lit evening cloud above the ridges
    stretch = N.new('ShaderNodeMapping')
    stretch.inputs['Scale'].default_value = (1.0, 1.0, 6.0)
    L.new(coord.outputs['Generated'], stretch.inputs['Vector'])
    clouds = N.new('ShaderNodeTexNoise')
    clouds.noise_dimensions = '4D'
    clouds.inputs['Scale'].default_value = 3.0
    clouds.inputs['Detail'].default_value = 5
    L.new(stretch.outputs[0], clouds.inputs['Vector'])
    cover = N.new('ShaderNodeMapRange')
    cover.inputs['From Min'].default_value = 0.5
    cover.inputs['From Max'].default_value = 0.72
    L.new(clouds.outputs['Fac'], cover.inputs['Value'])
    band = N.new('ShaderNodeMapRange')
    band.inputs['From Min'].default_value = 0.62
    band.inputs['From Max'].default_value = 0.53
    L.new(sep.outputs['Z'], band.inputs['Value'])
    amount = N.new('ShaderNodeMath')
    amount.operation = 'MULTIPLY'
    L.new(cover.outputs['Result'], amount.inputs[0])
    L.new(band.outputs['Result'], amount.inputs[1])
    sky = N.new('ShaderNodeMix')
    sky.data_type = 'RGBA'
    L.new(amount.outputs[0], sky.inputs['Factor'])
    L.new(ramp.outputs['Color'], sky.inputs[6])
    sky.inputs[7].default_value = (0.95, 0.62, 0.42, 1)
    L.new(sky.outputs[2], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.75
    if fog:
        vol = N.new('ShaderNodeVolumePrincipled')
        vol.inputs['Color'].default_value = (0.62, 0.66, 0.76, 1)
        vol.inputs['Density'].default_value = fog
        vol.inputs['Anisotropy'].default_value = 0.2
        L.new(vol.outputs[0], N['World Output'].inputs['Volume'])

    sun_data = bpy.data.lights.new('Sun', 'SUN')
    sun_data.energy = 5.0
    sun_data.color = (1.0, 0.64, 0.40)
    sun_data.angle = math.radians(2.5)
    sun = link(bpy.data.objects.new('Sun', sun_data))
    el, az = math.radians(sun_elevation), math.radians(sun_azimuth)
    direction = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    sky = {'world': world, 'ramp': ramp, 'cloud': sky.inputs[7], 'strength': bg.inputs['Strength'], 'sun': sun,
           'drift': clouds.inputs['W']}
    set_palette(sky, palette)
    fill_data = bpy.data.lights.new('SkyFill', 'SUN')
    fill_data.energy = 0.25
    fill_data.color = (0.55, 0.65, 0.9)
    fill_data.use_shadow = False
    fill = link(bpy.data.objects.new('SkyFill', fill_data))
    fill.rotation_euler = (math.radians(25), 0, math.radians(30))
    sky['fill'] = fill
    return sky


def configure_render(width, height, fps=30, samples=24, exposure=0.0):
    scene = bpy.context.scene
    engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items}
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in engines else 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    transforms = [t.identifier for t in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in transforms else 'Filmic'
    for look in ('AgX - Punchy', 'AgX - Medium High Contrast'):
        try:
            scene.view_settings.look = look
            break
        except TypeError:
            continue
    scene.view_settings.exposure = exposure
    ee = scene.eevee
    ee.taa_render_samples = samples
    for attr, value in (('use_gtao', True), ('gtao_distance', 6.0), ('use_bloom', True), ('bloom_intensity', 0.06),
                        ('bloom_threshold', 1.2), ('use_soft_shadows', True), ('shadow_cascade_size', '2048'),
                        ('shadow_cube_size', '1024'), ('volumetric_tile_size', '4'), ('volumetric_samples', 64),
                        ('volumetric_end', 900.0), ('volumetric_start', 1.0), ('use_volumetric_shadows', True),
                        ('use_motion_blur', True), ('motion_blur_shutter', 0.5)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, value)
            except (TypeError, ValueError):
                pass
    return scene


def set_trench_progress(value, frame=None):
    node = bpy.data.materials['TerrainMat'].node_tree.nodes['TrenchProgress'].outputs[0]
    node.default_value = value
    if frame is not None:
        node.keyframe_insert('default_value', frame=frame)


def build_valley(collection=None):
    collection = collection or new_collection('World')
    terrain = build_terrain(collection)
    build_water(collection)
    build_forest(collection)
    bunkers = build_outpost(collection)
    berms = build_siege_works(collection)
    return {'terrain': terrain, 'bunkers': bunkers, 'berms': berms}
