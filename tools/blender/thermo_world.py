"""The pass of Thermopylae, 480 BC, for the ancient-battle shots.

Layout (metres): the pass runs along Y and the Persians come from +Y. The sea
(the Malian Gulf) lies to +X, the cliffs of Mount Kallidromos rise steeply to
-X, and the coastal strip between them is about 25 m wide at the Phocian
wall (y = 0). The small hill of Kolonos, where the last defenders stood, is
just behind the wall; the mountain path the Persians took at night runs over
the upland, around x = -150.

Everything is built from code in this repository; no outside models.
"""
import math

import bpy
import numpy as np

import dbp_world as W
from dbp_world import fbm, smoothstep

WALL_Y = 0.0
KOLONOS = (9.0, -46.0)
PATH = [(-175.0, 360.0), (-150.0, 260.0), (-168.0, 170.0), (-138.0, 80.0), (-152.0, -10.0), (-120.0, -110.0),
        (-70.0, -150.0)]


def coast_x(y):
    return 24.0 + 6.0 * np.sin(np.asarray(y) / 90.0) + 3.0 * np.sin(np.asarray(y) / 37.0 + 1.0)


def cliff_x(y):
    return -2.0 + 4.0 * np.sin(np.asarray(y) / 70.0 + 0.5) + 2.0 * np.sin(np.asarray(y) / 23.0)


def _path_distance(x, y):
    best = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(PATH[:-1], PATH[1:]):
        abx, aby = bx - ax, by - ay
        t = np.clip(((x - ax) * abx + (y - ay) * aby) / (abx * abx + aby * aby), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * abx, y - ay - t * aby))
    return best


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    strip = 1.3 + 0.25 * (fbm(x, y, 18, 3, seed=3) - 0.5) + 0.8 * (fbm(x, y, 70, 3, seed=5) - 0.5)
    d_sea = x - coast_x(y)
    shore = strip - np.clip(d_sea + 7.0, 0, 7.0) * (strip / 7.0) - np.clip(d_sea, 0, None) * 0.22
    d_cliff = cliff_x(y) - x
    rock = fbm(x, y, 26, 5, seed=11, ridged=True)
    up = fbm(x, y, 160, 4, seed=13)
    cliff = 150.0 * smoothstep(0.0, 42.0, d_cliff) + 0.3 * np.clip(d_cliff - 42.0, 0, None) + 30.0 * (up - 0.5) * \
        smoothstep(30.0, 90.0, d_cliff)
    detail = 22.0 * (rock - 0.5) * smoothstep(1.0, 12.0, d_cliff) * (1.0 - 0.7 * smoothstep(60.0, 110.0, d_cliff))
    h = shore + cliff + detail
    # the mountain path: a worn ledge, flattened toward its own line
    pd = _path_distance(x, y)
    flat = 1.0 - smoothstep(2.5, 9.0, pd)
    h = h * (1 - 0.35 * flat) + (shore + cliff) * 0.35 * flat
    h += 7.0 * np.exp(-((x - KOLONOS[0]) ** 2 + (y - KOLONOS[1]) ** 2) / (2 * 11.0 ** 2))
    return h


def h1(x, y):
    return float(height(np.array([x]), np.array([y]))[0])


# ------------------------------------------------------------ terrain
def build_terrain(collection):
    xs = np.array(W.axis_coords(-420.0, 260.0, [(-30.0, 48.0, 1.2), (-225.0, -60.0, 2.4)], cap=20.0))
    ys = np.array(W.axis_coords(-460.0, 980.0, [(-95.0, 70.0, 1.2), (-160.0, 380.0, 2.4)], cap=20.0))
    gx, gy = np.meshgrid(xs, ys, indexing='ij')
    gz = height(gx, gy)
    verts = np.column_stack([gx.ravel(), gy.ravel(), gz.ravel()])
    nx, ny = len(xs), len(ys)
    idx = np.arange(nx * ny).reshape(nx, ny)
    faces = np.column_stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()])
    mesh = bpy.data.meshes.new('Thermopylae')
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', np.arange(0, faces.size, 4, dtype=np.int32))
    mesh.polygons.foreach_set('loop_total', np.full(len(faces), 4, dtype=np.int32))
    mesh.update()
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    obj = W.link(bpy.data.objects.new('Terrain', mesh), collection)
    obj.data.materials.append(terrain_material())
    return obj


def terrain_material():
    mat = bpy.data.materials.new('ThermoGround')
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.2)
    geo = N.new('ShaderNodeNewGeometry')
    sep_n = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Normal'], sep_n.inputs[0])
    sep_p = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], sep_p.inputs[0])
    coord = N.new('ShaderNodeTexCoord')
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.05
    noise.inputs['Detail'].default_value = 8.0
    L.new(coord.outputs['Object'], noise.inputs['Vector'])
    fine = N.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 1.6
    fine.inputs['Detail'].default_value = 6.0
    L.new(coord.outputs['Object'], fine.inputs['Vector'])

    def ramp(stops):
        r = N.new('ShaderNodeValToRGB')
        e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
        e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for pos, col in stops[1:-1]:
            n = e.new(pos)
            n.color = (*col, 1)
        return r

    # ground cover by patch: dry grass, olive scrub, bare earth
    cover = ramp([(0.3, (0.30, 0.25, 0.13)), (0.5, (0.20, 0.20, 0.09)), (0.62, (0.10, 0.12, 0.05)),
                  (0.75, (0.26, 0.21, 0.13))])
    L.new(noise.outputs['Fac'], cover.inputs['Fac'])
    # limestone on steep faces: banded strata, dark cracks, scrub in the ledges
    stone = ramp([(0.3, (0.10, 0.09, 0.08)), (0.45, (0.22, 0.20, 0.17)), (0.6, (0.33, 0.30, 0.26)),
                  (0.75, (0.18, 0.16, 0.14))])
    strata = N.new('ShaderNodeTexWave')
    strata.wave_type = 'BANDS'
    strata.bands_direction = 'Z'
    strata.inputs['Scale'].default_value = 0.05
    strata.inputs['Distortion'].default_value = 14.0
    strata.inputs['Detail'].default_value = 4.0
    L.new(coord.outputs['Object'], strata.inputs['Vector'])
    macro = N.new('ShaderNodeTexNoise')
    macro.inputs['Scale'].default_value = 0.35
    macro.inputs['Detail'].default_value = 8.0
    macro.inputs['Roughness'].default_value = 0.65
    L.new(coord.outputs['Object'], macro.inputs['Vector'])
    rock_mix = N.new('ShaderNodeMix')
    rock_mix.data_type = 'FLOAT'
    rock_mix.inputs['Factor'].default_value = 0.22
    L.new(macro.outputs['Fac'], rock_mix.inputs[2])
    L.new(strata.outputs['Fac'], rock_mix.inputs[3])
    L.new(rock_mix.outputs[0], stone.inputs['Fac'])
    ledges = N.new('ShaderNodeMapRange')
    ledges.inputs['From Min'].default_value = 0.58
    ledges.inputs['From Max'].default_value = 0.68
    L.new(noise.outputs['Fac'], ledges.inputs['Value'])
    stone_scrub = N.new('ShaderNodeMix')
    stone_scrub.data_type = 'RGBA'
    L.new(ledges.outputs['Result'], stone_scrub.inputs['Factor'])
    L.new(stone.outputs['Color'], stone_scrub.inputs[6])
    stone_scrub.inputs[7].default_value = (0.07, 0.09, 0.04, 1)
    steep = N.new('ShaderNodeMapRange')
    steep.inputs['From Min'].default_value = 0.86
    steep.inputs['From Max'].default_value = 0.66
    L.new(sep_n.outputs['Z'], steep.inputs['Value'])
    mix1 = N.new('ShaderNodeMix')
    mix1.data_type = 'RGBA'
    L.new(steep.outputs['Result'], mix1.inputs['Factor'])
    L.new(cover.outputs['Color'], mix1.inputs[6])
    L.new(stone_scrub.outputs[2], mix1.inputs[7])
    # pale sand and wet shingle at the water's edge
    beach = N.new('ShaderNodeMapRange')
    beach.inputs['From Min'].default_value = 0.9
    beach.inputs['From Max'].default_value = 0.35
    L.new(sep_p.outputs['Z'], beach.inputs['Value'])
    mix2 = N.new('ShaderNodeMix')
    mix2.data_type = 'RGBA'
    L.new(beach.outputs['Result'], mix2.inputs['Factor'])
    L.new(mix1.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = (0.50, 0.44, 0.33, 1)
    L.new(mix2.outputs[2], bsdf.inputs['Base Color'])
    rough = N.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value = 0.98
    rough.inputs['To Max'].default_value = 0.7
    L.new(steep.outputs['Result'], rough.inputs['Value'])
    L.new(rough.outputs['Result'], bsdf.inputs['Roughness'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.6
    L.new(rock_mix.outputs[0], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def build_sea(collection, last_frame=400):
    sea = W.primitive('plane', collection, size=1.0, location=(500.0, 250.0, 0.0))
    sea.scale = (1000.0, 1600.0, 1.0)
    sea.name = 'Sea'
    mat = bpy.data.materials.new('Sea')
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Base Color'], (0.015, 0.075, 0.095, 1))
    W.set_input(bsdf, ['Roughness'], 0.07)
    W.set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.6)
    coord = N.new('ShaderNodeTexCoord')
    waves = N.new('ShaderNodeTexNoise')
    waves.noise_dimensions = '4D'
    waves.inputs['Scale'].default_value = 600.0
    waves.inputs['Detail'].default_value = 6.0
    L.new(coord.outputs['Object'], waves.inputs['Vector'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.02
    L.new(waves.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    w = waves.inputs['W']
    w.default_value = 0.0
    w.keyframe_insert('default_value', frame=1)
    w.default_value = 0.004 * last_frame
    w.keyframe_insert('default_value', frame=last_frame)
    for fc in mat.node_tree.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    W.with_material(sea, mat)
    return sea


# ------------------------------------------------------------ vegetation
def _bush_variants(collection):
    leaves = [W.principled(f'Scrub{i}', c, 0.85) for i, c in enumerate(
        [(0.06, 0.08, 0.035), (0.09, 0.10, 0.04), (0.12, 0.11, 0.05)])]
    out = []
    for i, (r, h) in enumerate([(0.9, 0.7), (1.4, 1.0), (0.6, 0.5)]):
        b = W.primitive('ico_sphere', collection, subdivisions=3, radius=r, location=(0, 0, h * 0.45))
        b.data.polygons.foreach_set('use_smooth', [True] * len(b.data.polygons))
        b.scale.z = h / r
        disp = b.modifiers.new('Lumpy', 'DISPLACE')
        tex = bpy.data.textures.new(f'BushTex{i}', 'CLOUDS')
        tex.noise_scale = 0.5
        disp.texture, disp.strength = tex, 0.35
        W.with_material(b, leaves[i])
        b.name = f'Bush{i}'
        out.append(b)
    return out


def _oak_variants(collection):
    trunk = W.principled('OakBark', (0.10, 0.08, 0.06), 0.9)
    crowns = [W.principled(f'Oak{i}', c, 0.85) for i, c in enumerate(
        [(0.05, 0.08, 0.03), (0.07, 0.09, 0.035)])]
    out = []
    for i, (h, c) in enumerate([(6.0, 3.0), (8.0, 3.8)]):
        stem = W.primitive('cylinder', collection, vertices=6, radius=0.28, depth=h * 0.6, location=(0, 0, h * 0.3))
        W.with_material(stem, trunk)
        parts = [stem]
        for j, (dx, dy, dz, s) in enumerate([(0, 0, 0.78, 1.0), (0.5, 0.2, 0.62, 0.7), (-0.45, -0.3, 0.64, 0.75)]):
            blob = W.primitive('ico_sphere', collection, subdivisions=2, radius=c * s, location=(dx * c, dy * c, h * dz))
            blob.scale.z = 0.75
            W.with_material(blob, crowns[(i + j) % 2])
            parts.append(blob)
        bpy.ops.object.select_all(action='DESELECT')
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = stem
        bpy.ops.object.join()
        stem.name = f'Oak{i}'
        out.append(stem)
    return out


def build_vegetation(collection, seed=5):
    rng = np.random.default_rng(seed)
    # scrub on the strip, the hill and in patches on the cliff faces
    n = 60000
    x = rng.uniform(-260, 60, n)
    y = rng.uniform(-420, 950, n)
    z = height(x, y)
    d_sea = x - coast_x(y)
    d_cliff = cliff_x(y) - x
    patch = fbm(x, y, 30, 3, seed=21)
    keep = (d_sea < -4) & (z > 0.8) & (patch > 0.5)
    keep &= ~((np.abs(y - WALL_Y) < 6) & (d_cliff < 0))            # clear in front of the wall
    keep &= ~((np.abs(y - 20) < 30) & (d_cliff < -3) & (d_sea < -4))  # clear the fighting ground
    keep &= (d_cliff < 3) | (d_cliff > 48)
    keep &= np.hypot(x - KOLONOS[0], y - KOLONOS[1]) > 24.0
    keep &= _path_distance(x, y) > 3.0
    pts = np.column_stack([x[keep], y[keep], z[keep] - 0.15])[:9000]
    bushes = W.scatter('Scrub', pts, _bush_variants(collection), collection,
                       scales=rng.uniform(0.45, 1.0, len(pts)), seed=seed)
    # oak wood on the upland around the path (Herodotus has the path run through oaks)
    n = 30000
    x = rng.uniform(-330, -70, n)
    y = rng.uniform(-200, 420, n)
    z = height(x, y)
    keep = (cliff_x(y) - x > 60) & (fbm(x, y, 50, 3, seed=31) > 0.45) & (_path_distance(x, y) > 5.0)
    pts = np.column_stack([x[keep], y[keep], z[keep] - 0.3])[:2600]
    oaks = W.scatter('Oaks', pts, _oak_variants(collection), collection,
                     scales=rng.uniform(0.7, 1.3, len(pts)), seed=seed + 1)
    return bushes, oaks


# ------------------------------------------------------------ the wall
def build_wall(collection, seed=2):
    """The old Phocian wall the Greeks rebuilt: dry stone, chest high, across the strip."""
    rng = np.random.default_rng(seed)
    stone = bpy.data.materials.new('WallStone')
    stone.use_nodes = True
    N, L = stone.node_tree.nodes, stone.node_tree.links
    bsdf = N['Principled BSDF']
    coord = N.new('ShaderNodeTexCoord')
    vor = N.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 3.0
    L.new(coord.outputs['Object'], vor.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.34, 0.31, 0.26, 1)
    ramp.color_ramp.elements[1].color = (0.55, 0.50, 0.42, 1)
    L.new(vor.outputs['Distance'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    W.set_input(bsdf, ['Roughness'], 0.92)
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    L.new(vor.outputs['Distance'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    blocks = []
    x0, x1 = float(cliff_x(WALL_Y)) - 1.0, float(coast_x(WALL_Y)) - 4.0
    for course in range(3):
        x = x0 + rng.uniform(0, 0.6)
        while x < x1:
            w = rng.uniform(0.7, 1.4)
            hgt = rng.uniform(0.45, 0.6)
            base = h1(x + w / 2, WALL_Y) - 0.15
            if course == 2 and rng.random() < 0.18:
                x += w
                continue
            b = W.primitive('cube', collection, size=1.0,
                            location=(x + w / 2, WALL_Y + rng.uniform(-0.08, 0.08), base + course * 0.55 + hgt / 2))
            b.scale = (w * 0.97, rng.uniform(1.9, 2.3), hgt)
            b.rotation_euler = (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05))
            blocks.append(b)
            x += w
    for _ in range(14):     # tumbled stones in front
        x = rng.uniform(x0, x1)
        y = WALL_Y + rng.uniform(1.6, 4.5)
        b = W.primitive('cube', collection, size=1.0, location=(x, y, h1(x, y) + 0.15))
        b.scale = (rng.uniform(0.4, 0.9), rng.uniform(0.4, 0.9), rng.uniform(0.3, 0.45))
        b.rotation_euler = tuple(rng.uniform(-0.5, 0.5, 3))
        blocks.append(b)
    bpy.ops.object.select_all(action='DESELECT')
    for b in blocks:
        b.select_set(True)
    bpy.context.view_layer.objects.active = blocks[0]
    bpy.ops.object.join()
    wall = blocks[0]
    wall.name = 'PhocianWall'
    bev = wall.modifiers.new('Worn', 'BEVEL')
    bev.width, bev.segments = 0.06, 2
    W.with_material(wall, stone)
    return wall


# ------------------------------------------------------------ the army
def _marcher_variants(collection):
    """Low-detail marching soldiers for the far column (instanced)."""
    out = []
    coats = [(0.30, 0.22, 0.12), (0.16, 0.18, 0.26), (0.34, 0.27, 0.16), (0.22, 0.12, 0.10)]
    skin = W.principled('MarcherSkin', (0.45, 0.30, 0.20), 0.6)
    wood = W.principled('MarcherSpear', (0.30, 0.22, 0.12), 0.7)
    wicker = W.principled('MarcherWicker', (0.42, 0.33, 0.18), 0.9)
    for i, coat in enumerate(coats):
        cm = W.principled(f'MarcherCoat{i}', coat, 0.9)
        body = W.primitive('cylinder', collection, vertices=6, radius=0.2, depth=1.35, location=(0, 0, 0.68))
        body.scale = (1.0, 0.75, 1.0)
        W.with_material(body, cm)
        head = W.primitive('ico_sphere', collection, subdivisions=1, radius=0.12, location=(0, 0.02, 1.48))
        W.with_material(head, skin)
        cap = W.primitive('cone', collection, vertices=6, radius1=0.12, radius2=0.03, depth=0.2, location=(0, 0, 1.62))
        W.with_material(cap, cm)
        spear = W.primitive('cylinder', collection, vertices=4, radius=0.02, depth=2.2,
                            location=(0.25, 0.05, 1.2))
        spear.rotation_euler = (math.radians(-6 + 4 * i), 0, 0)
        W.with_material(spear, wood)
        shield = W.primitive('cube', collection, size=1.0, location=(-0.22, 0.18, 0.95))
        shield.scale = (0.08, 0.4, 0.8)
        shield.rotation_euler.z = math.radians(70)
        W.with_material(shield, wicker)
        parts = [body, head, cap, spear, shield]
        bpy.ops.object.select_all(action='DESELECT')
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.join()
        body.name = f'Marcher{i}'
        out.append(body)
    return out


def _hoplite_proxies(collection):
    """Low-detail hoplites for the back ranks and far shots (instanced)."""
    out = []
    bronze = W.principled('ProxyBronze', (0.50, 0.32, 0.12), 0.35)
    W.set_input(bronze.node_tree.nodes['Principled BSDF'], ['Metallic'], 1.0)
    skin = W.principled('ProxySkin', (0.45, 0.30, 0.20), 0.6)
    wood = W.principled('ProxySpear', (0.30, 0.22, 0.12), 0.7)
    for i, red in enumerate([(0.42, 0.05, 0.035), (0.36, 0.045, 0.03), (0.30, 0.06, 0.04)]):
        cm = W.principled(f'ProxyChiton{i}', red, 0.9)
        legs = W.primitive('cylinder', collection, vertices=6, radius=0.16, depth=0.8, location=(0, 0, 0.4))
        legs.scale = (1.0, 0.7, 1.0)
        W.with_material(legs, skin)
        body = W.primitive('cylinder', collection, vertices=6, radius=0.21, depth=0.7, location=(0, 0, 1.12))
        body.scale = (1.0, 0.75, 1.0)
        W.with_material(body, cm)
        helm = W.primitive('ico_sphere', collection, subdivisions=1, radius=0.14, location=(0, 0.01, 1.6))
        W.with_material(helm, bronze)
        crest = W.primitive('ico_sphere', collection, subdivisions=1, radius=1.0, location=(0, -0.02, 1.8))
        crest.scale = (0.03, 0.17, 0.1)
        W.with_material(crest, cm)
        shield = W.primitive('cylinder', collection, vertices=16, radius=0.46, depth=0.06, location=(-0.1, 0.32, 1.1))
        shield.rotation_euler = (math.radians(90), 0, 0)
        W.with_material(shield, bronze)
        spear = W.primitive('cylinder', collection, vertices=4, radius=0.02, depth=2.5,
                            location=(0.25, 0.05 + 0.4 * (i == 0), 1.35 + 0.2 * (i == 0)))
        spear.rotation_euler = (math.radians(-80 if i == 0 else -6 + 5 * i), 0, 0)
        W.with_material(spear, wood)
        parts = [legs, body, helm, crest, shield, spear]
        bpy.ops.object.select_all(action='DESELECT')
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.join()
        body.name = f'HopliteProxy{i}'
        out.append(body)
    return out


def formation(collection, points, yaw, kind='hoplite', seed=4, name='Formation'):
    """Instanced soldiers standing at `points` (x, y), feet on the ground."""
    rng = np.random.default_rng(seed)
    pts = np.array([(x, y, h1(x, y) - 0.05) for x, y in points])
    protos = _hoplite_proxies(collection) if kind == 'hoplite' else _marcher_variants(collection)
    yaws = np.asarray(yaw, float) + rng.uniform(-0.08, 0.08, len(pts)) if np.ndim(yaw) else \
        np.full(len(pts), yaw) + rng.uniform(-0.08, 0.08, len(pts))
    return W.scatter(name, pts, protos, collection, scales=rng.uniform(0.94, 1.06, len(pts)), yaw=yaws, seed=seed)


def build_column(collection, y_start, y_end, start, end, travel, abreast=10, spacing=1.6, seed=9, name='Column',
                 facing=math.pi, kind='persian'):
    """A marching column filling the strip from y_start to y_end, moving `travel`
    metres along -Y between frames start and end. Returns the moving object."""
    rng = np.random.default_rng(seed)
    pts, yaw = [], []
    y = y_start
    while y < y_end:
        x_lo = float(cliff_x(y)) + 3.0
        x_hi = float(coast_x(y)) - 4.0
        for k in range(abreast):
            x = x_lo + (x_hi - x_lo) * (k + 0.5) / abreast + rng.uniform(-0.35, 0.35)
            yy = y + rng.uniform(-0.3, 0.3)
            # ground where the soldier will be midway through the march
            pts.append((x, yy, h1(x, yy - travel * 0.5) - 0.05))
            yaw.append(facing + rng.uniform(-0.12, 0.12))
        y += spacing
    pts = np.array(pts)
    protos = _marcher_variants(collection) if kind == 'persian' else _hoplite_proxies(collection)
    obj = W.scatter(name, pts, protos, collection,
                    scales=rng.uniform(0.92, 1.08, len(pts)), yaw=np.array(yaw), seed=seed)
    W.key(obj, 'location', start, (0.0, 0.0, 0.0))
    W.key(obj, 'location', end, (0.0, -travel, 0.0))
    W._set_interp(obj, 'LINEAR')
    return obj


def dust(collection, name, center, size, density=0.02, color=(0.55, 0.48, 0.38), start=1, end=400):
    """A low haze of trampled dust (volume box)."""
    mat = W.smoke_material(f'{name}Mat', color, density)
    box = W.primitive('cube', collection, size=2.0, location=center)
    box.name = name
    box.scale = size
    W.with_material(box, mat)
    w = mat.node_tree.nodes['Noise Texture'].inputs['W']
    w.default_value = 0.0
    w.keyframe_insert('default_value', frame=start)
    w.default_value = 0.004 * (end - start)
    w.keyframe_insert('default_value', frame=end)
    return box


def torch(collection, rig, name, seed=0, energy=60.0):
    """A burning torch carried on the right shoulder: flame, flicker light."""
    import dbp_figure as F
    flame_mat = W.principled(f'{name}FlameMat', (1.0, 0.5, 0.15), 1.0, emission=(1.0, 0.45, 0.12), strength=30.0)
    stick = F._obj(f'{name}Stick', 'cylinder', collection, rig['root'], 'Chest',
                   W.principled('TorchWood', (0.12, 0.08, 0.05), 0.9), (0.3, 0.25, 1.6),
                   (math.radians(-20), 0, 0), vertices=6, radius=0.02, depth=0.8)
    flame = F._obj(f'{name}Flame', 'ico_sphere', collection, rig['root'], 'Chest', flame_mat, (0.3, 0.39, 2.0),
                   scale=(0.07, 0.07, 0.14), subdivisions=2, radius=1.0)
    light_data = bpy.data.lights.new(f'{name}Light', 'POINT')
    light_data.color = (1.0, 0.55, 0.25)
    light_data.energy = energy
    light_data.shadow_soft_size = 0.15
    light = W.link(bpy.data.objects.new(f'{name}Light', light_data), collection)
    light.location = (0.3, 0.39, 2.1)
    F._ride(light, rig['root'], 'Chest')
    light_data.keyframe_insert('energy', frame=1)
    fc = light_data.animation_data.action.fcurves[0]
    mod = fc.modifiers.new('NOISE')
    mod.scale, mod.strength, mod.phase = 3.0, energy * 0.5, seed * 7.0
    for c in range(3):
        flame.keyframe_insert('scale', frame=1, index=c)
    for fc in flame.animation_data.action.fcurves:
        m = fc.modifiers.new('NOISE')
        m.scale, m.strength, m.phase = 2.0, 0.03, seed * 5.0 + fc.array_index
    return stick, flame, light
