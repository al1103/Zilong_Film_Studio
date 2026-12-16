"""The "3d" look's picture: a real sheet of paper folding on a garden table, then
the stack climbing past a coffee mug, houses, the Burj Khalifa, Everest, the edge
of space and the Moon, with one camera that pulls out the whole way. Blender
draws it (EEVEE); kinetic.py --plate puts the cards, numbers and captions on top.

    blender -b --factory-startup --python tools/comic-history/fold3d.py -- \
        PLAN.json OUT_DIR [--range 1-760] [--only 1,40,90] [--every N] [--scale 0.75] [--samples 12]
        [--skip-existing]   (keep plates already on disk, so a stopped render picks up where it was)

PLAN.json comes from `kinetic.py BRIEF CHUNKS OUT --plan` and holds, for every
frame, the fold count and which 3D set the beat uses (kinetic.set3d in the brief):

    climb   the stack and the landmarks, the camera pulling out with the stack (default)
    desk    back on the table: a fat little wad that will not fold again
    ribbon  one long paper strip down a road, the way the folding record was set
    orbit   the whole Earth-Moon view, slowly turning

Writes OUT_DIR/plate-%05d.jpg (frame numbers from 1) and OUT_DIR/proj-RANGE.json: where
the top of the stack and each landmark land on screen, for the labels. Run two
--range halves side by side to use more of the machine (make-comic.sh does).

One trick carries the whole film: the world is rescaled every frame so that what
the camera frames is always about one unit tall, so Blender's 32-bit floats never
see 0.1 mm and 440,000 km side by side. The Earth is a log-polar cap mesh, dense
at the table and coarse at the far side, so it stays a true sphere at every scale.
"""
import json
import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

SHEET = 1e-4                 # one sheet: 0.1 mm
A4 = (0.297, 0.210)
TABLE_H = 0.75               # the stack sits on a garden table; the lawn is 0.75 m below
R_EARTH = 6371e3
R_MOON = 1737.4e3
MOON_D = 384400e3
BEAM_MAX = 500e3             # past this the stack draws as a glowing beam, not wider than a country
FOV_V = math.radians(38)     # vertical field of view (portrait)
VMIN = 0.55                  # the closest framing: the whole sheet on the table
VCAP = 9e7                   # the widest climb framing: past it the camera rides up the beam to the Moon

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def flag(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


PLAN_PATH, OUT_DIR = [a for a in ARGS if not a.startswith('--') and a not in
                      {flag('--only'), flag('--every'), flag('--scale'), flag('--samples'), flag('--range')}][:2]
PLAN = json.load(open(PLAN_PATH))
FPS = PLAN.get('fps', 30)
W, H = PLAN.get('size', [1080, 1920])


# ----------------------------------------------------------------- helpers
def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, u):
    return a + (b - a) * u


def mat(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0, alpha=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = emit_strength
    return m


def link(m, a, out, b, inp):
    m.node_tree.links.new(a.outputs[out], b.inputs[inp])


def node(m, kind, **props):
    n = m.node_tree.nodes.new(kind)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def obj_from_bm(name, bm, material, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if material:
        o.data.materials.append(material)
    if parent:
        o.parent = parent
    return o


def box(name, size, loc, material, parent=None, bottom=True):
    """A box size=(x, y, z) metres; loc is its bottom centre (or centre)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], (v.co.z + (0.5 if bottom else 0)) * size[2]))
    o = obj_from_bm(name, bm, material, parent)
    o.location = loc
    return o


def cylinder(name, r, h, loc, material, parent=None, seg=32, r_top=None, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r if r_top is None else r_top, depth=h)
    for v in bm.verts:
        v.co.z += h / 2
    o = obj_from_bm(name, bm, material, parent)
    o.location = loc
    return o


def smooth_shade(o):
    for p in o.data.polygons:
        p.use_smooth = True


# ----------------------------------------------------------------- scene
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
    sc.render.image_settings.quality = 94
    ee = sc.eevee
    ee.taa_render_samples = int(flag('--samples', 16))
    for attr, val in (('use_gtao', True), ('gtao_distance', 0.25), ('use_bloom', True), ('bloom_intensity', 0.04),
                      ('bloom_threshold', 1.1), ('use_soft_shadows', True), ('shadow_cascade_size', '2048'),
                      ('use_ssr', False)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)
    vs = sc.view_settings
    vs.view_transform = 'Standard'          # a bright toy-model look, saturated like the 2D looks
    try:
        vs.look = 'Medium High Contrast'
    except TypeError:
        vs.look = 'None'
    vs.exposure = -0.1
    return sc


def world_shader():
    wd = bpy.data.worlds.new('sky')
    bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(coord.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.62, 0.8, 0.98, 1)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.08, 0.33, 0.85, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    sky = nt.nodes.new('ShaderNodeBackground')
    sky.inputs['Strength'].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], sky.inputs['Color'])
    # space: black with stars
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 160          # a cell is ~0.35 deg, ~18 px on a full frame
    nt.links.new(coord.outputs['Generated'], vor.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMapRange')         # a small sharp point in the cell
    st.inputs['From Min'].default_value = 0.05
    st.inputs['From Max'].default_value = 0.0
    st.inputs['To Max'].default_value = 4.0
    nt.links.new(vor.outputs['Distance'], st.inputs['Value'])
    sep_c = nt.nodes.new('ShaderNodeSeparateColor')  # only one cell in six holds a star
    nt.links.new(vor.outputs['Color'], sep_c.inputs[0])
    keep = nt.nodes.new('ShaderNodeMath')
    keep.operation = 'GREATER_THAN'
    keep.inputs[1].default_value = 0.83
    nt.links.new(sep_c.outputs[0], keep.inputs[0])
    lit = nt.nodes.new('ShaderNodeMath')
    lit.operation = 'MULTIPLY'
    nt.links.new(st.outputs['Result'], lit.inputs[0])
    nt.links.new(keep.outputs[0], lit.inputs[1])
    dim = nt.nodes.new('ShaderNodeMath')              # stars of different brightness
    dim.operation = 'MULTIPLY'
    nt.links.new(lit.outputs[0], dim.inputs[0])
    nt.links.new(sep_c.outputs[1], dim.inputs[1])
    space = nt.nodes.new('ShaderNodeBackground')
    space.inputs['Color'].default_value = (1, 1, 1, 1)
    nt.links.new(dim.outputs[0], space.inputs['Strength'])
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.name = 'space'
    nt.links.new(sky.outputs[0], mix.inputs[1])
    nt.links.new(space.outputs[0], mix.inputs[2])
    # the world lights the scene softly in both cases
    light_path = nt.nodes.new('ShaderNodeLightPath')
    amb = nt.nodes.new('ShaderNodeBackground')
    amb.name = 'ambient'
    amb.inputs['Color'].default_value = (0.55, 0.68, 0.95, 1)
    amb.inputs['Strength'].default_value = 0.55
    mix2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(light_path.outputs['Is Camera Ray'], mix2.inputs[0])
    nt.links.new(amb.outputs[0], mix2.inputs[1])
    nt.links.new(mix.outputs[0], mix2.inputs[2])
    nt.links.new(mix2.outputs[0], out.inputs[0])
    return mix, amb


def paper_material():
    m = mat('paper', (0.82, 0.81, 0.77), rough=0.75, emit=(1.0, 0.97, 0.88), emit_strength=0.0)
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    coord = node(m, 'ShaderNodeTexCoord')
    sep = node(m, 'ShaderNodeSeparateXYZ')
    link(m, coord, 'Generated', sep, 0)
    bands = node(m, 'ShaderNodeValue')
    bands.name = 'bands'
    bands.outputs[0].default_value = 1
    mul = node(m, 'ShaderNodeMath', operation='MULTIPLY')
    link(m, sep, 'Z', mul, 0)
    link(m, bands, 0, mul, 1)
    fr = node(m, 'ShaderNodeMath', operation='FRACT')
    link(m, mul, 0, fr, 0)
    lt = node(m, 'ShaderNodeMath', operation='LESS_THAN')
    lt.inputs[1].default_value = 0.12
    link(m, fr, 0, lt, 0)
    nsep = node(m, 'ShaderNodeSeparateXYZ')             # sheet lines on the sides only, not the top
    geo = node(m, 'ShaderNodeNewGeometry')
    link(m, geo, 'Normal', nsep, 0)
    nab = node(m, 'ShaderNodeMath', operation='ABSOLUTE')
    link(m, nsep, 'Z', nab, 0)
    side = node(m, 'ShaderNodeMath', operation='LESS_THAN')
    side.inputs[1].default_value = 0.5
    link(m, nab, 0, side, 0)
    both = node(m, 'ShaderNodeMath', operation='MULTIPLY')
    link(m, lt, 0, both, 0)
    link(m, side, 0, both, 1)
    lt = both
    mixc = node(m, 'ShaderNodeMix', data_type='RGBA')
    mixc.inputs[6].default_value = (0.82, 0.81, 0.77, 1)    # A (colour)
    mixc.inputs[7].default_value = (0.62, 0.6, 0.55, 1)     # B (colour)
    link(m, lt, 0, mixc, 0)
    link(m, mixc, 2, p, 'Base Color')
    return m


def earth_cap(name, radius, material, parent, rings=150, seg=160, theta_min=2e-8):
    """A sphere of the given radius, as rings round its top point, spaced
    logarithmically: exact near the table, coarse on the far side. Its top sits at
    the origin of its object; the centre is `radius` below."""
    bm = bmesh.new()
    top = bm.verts.new((0, 0, 0))
    prev = None
    ratio = (math.pi * 0.999 / theta_min) ** (1 / (rings - 1))
    for i in range(rings):
        th = theta_min * ratio ** i
        ring = []
        for k in range(seg):
            ph = 2 * math.pi * k / seg
            rr = radius * math.sin(th)
            ring.append(bm.verts.new((rr * math.cos(ph), rr * math.sin(ph), -2 * radius * math.sin(th / 2) ** 2)))
        if prev is None:
            for k in range(seg):
                bm.faces.new((top, ring[k], ring[(k + 1) % seg]))
        else:
            for k in range(seg):
                bm.faces.new((prev[k], ring[k], ring[(k + 1) % seg], prev[(k + 1) % seg]))
        prev = ring
    o = obj_from_bm(name, bm, material, parent)
    smooth_shade(o)
    return o


def earth_material():
    m = mat('earth', (0.3, 0.55, 0.22), rough=0.85)
    p = m.node_tree.nodes['Principled BSDF']
    coord = node(m, 'ShaderNodeTexCoord')
    # direction from the Earth's centre: (pos + (0, 0, R)) / R
    add = node(m, 'ShaderNodeVectorMath', operation='ADD')
    add.inputs[1].default_value = (0, 0, R_EARTH)
    link(m, coord, 'Object', add, 0)
    nrm = node(m, 'ShaderNodeVectorMath', operation='NORMALIZE')
    link(m, add, 0, nrm, 0)
    big = node(m, 'ShaderNodeTexNoise')
    big.inputs['Scale'].default_value = 1.6
    big.inputs['Detail'].default_value = 8
    link(m, nrm, 0, big, 'Vector')
    # the land round the table is always land: lift the noise within ~1,500 km of the top
    sepd = node(m, 'ShaderNodeSeparateXYZ')
    link(m, nrm, 0, sepd, 0)
    near = node(m, 'ShaderNodeMapRange')
    near.inputs['From Min'].default_value = 0.975
    near.inputs['From Max'].default_value = 0.995
    near.inputs['To Max'].default_value = 0.56
    link(m, sepd, 'Z', near, 'Value')
    mx = node(m, 'ShaderNodeMath', operation='MAXIMUM')
    link(m, big, 'Fac', mx, 0)
    link(m, near, 'Result', mx, 1)
    land = node(m, 'ShaderNodeValToRGB')
    el = land.color_ramp.elements
    el[0].position, el[0].color = 0.47, (0.01, 0.08, 0.32, 1)        # ocean
    el[1].position, el[1].color = 0.50, (0.2, 0.5, 0.12, 1)          # land
    e2 = land.color_ramp.elements.new(0.62)
    e2.color = (0.55, 0.5, 0.3, 1)
    link(m, mx, 0, land, 0)
    # grass detail near the table: metre-scale noise
    small = node(m, 'ShaderNodeTexNoise')
    small.inputs['Scale'].default_value = 0.35
    small.inputs['Detail'].default_value = 4
    link(m, coord, 'Object', small, 'Vector')
    mul = node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    mul.inputs[0].default_value = 0.35
    link(m, land, 'Color', mul, 6)
    link(m, small, 'Color', mul, 7)
    link(m, mul, 2, p, 'Base Color')
    return m


def sheet_dims(k):
    """Footprint after k whole folds (each fold halves the longer side) and where
    its centre has drifted to."""
    a, b = A4
    cx = cy = 0.0
    axes = []
    for _ in range(int(k)):
        if a >= b:
            axes.append('x')
            cx -= a / 4
            a /= 2
        else:
            axes.append('y')
            cy -= b / 4
            b /= 2
    return a, b, cx, cy, axes


class Set:
    pass


def build():
    sc = reset()
    S = Set()
    S.space_mix, S.ambient = world_shader()
    root = bpy.data.objects.new('world-root', None)
    sc.collection.objects.link(root)
    S.root = root

    # light: a warm sun
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.95, 0.86)
    sun_d.angle = math.radians(2.0)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), math.radians(-12), math.radians(-35))
    for attr, val in (('shadow_cascade_max_distance', 40.0), ('shadow_cascade_count', 4), ('shadow_soft_size', 0.0)):
        if hasattr(sun_d, attr):
            setattr(sun_d, attr, val)
    S.sun = sun

    # materials
    S.paper = paper_material()
    wood = mat('wood', (0.55, 0.34, 0.18), rough=0.55)
    white = mat('white', (0.95, 0.95, 0.93), rough=0.4)
    coral = mat('mug', (0.94, 0.33, 0.29), rough=0.3)
    coffee = mat('coffee', (0.12, 0.06, 0.03), rough=0.15)
    yellow = mat('pencil', (1.0, 0.75, 0.1), rough=0.4)
    roofs = [mat(f'roof{i}', c, rough=0.6) for i, c in enumerate(((0.75, 0.2, 0.15), (0.2, 0.3, 0.6), (0.35, 0.25, 0.2), (0.15, 0.45, 0.35)))]
    walls = [mat(f'wall{i}', c, rough=0.8) for i, c in enumerate(((0.95, 0.9, 0.78), (0.98, 0.96, 0.92), (0.9, 0.82, 0.68), (0.82, 0.88, 0.92)))]
    leaf = mat('leaf', (0.13, 0.42, 0.16), rough=0.8)
    trunk = mat('trunk', (0.35, 0.22, 0.12), rough=0.9)
    road = mat('road', (0.25, 0.25, 0.27), rough=0.9)
    glass = mat('glass', (0.55, 0.65, 0.78), rough=0.18, metal=0.75)
    tower = [mat(f'tower{i}', c, rough=0.25, metal=0.5) for i, c in enumerate(((0.4, 0.55, 0.7), (0.6, 0.62, 0.66), (0.3, 0.42, 0.5)))]
    rock = mat('rock', (0.36, 0.33, 0.31), rough=0.9)
    moon_m = mat('moon', (0.62, 0.61, 0.6), rough=0.95)

    # Earth, clouds, air
    S.earth = earth_cap('earth', R_EARTH, earth_material(), root)
    S.earth.location = (0, 0, -TABLE_H)
    cloud_m = mat('clouds', (1, 1, 1), rough=1.0)
    cn = cloud_m.node_tree
    cp = cn.nodes['Principled BSDF']
    cco = node(cloud_m, 'ShaderNodeTexCoord')
    cno = node(cloud_m, 'ShaderNodeTexNoise')
    cno.inputs['Scale'].default_value = 0.00000045
    cno.inputs['Detail'].default_value = 6
    link(cloud_m, cco, 'Object', cno, 'Vector')
    crp = node(cloud_m, 'ShaderNodeMapRange')
    crp.inputs['From Min'].default_value = 0.55
    crp.inputs['From Max'].default_value = 0.68
    link(cloud_m, cno, 'Fac', crp, 'Value')
    cfade = node(cloud_m, 'ShaderNodeMath', operation='MULTIPLY')
    cfade.name = 'fade'
    cfade.inputs[1].default_value = 0.0
    link(cloud_m, crp, 'Result', cfade, 0)
    link(cloud_m, cfade, 0, cp, 'Alpha')
    cloud_m.blend_method = 'BLEND'
    cloud_m.shadow_method = 'NONE'
    S.cloud_fade = cfade
    S.clouds = earth_cap('clouds', R_EARTH + 9e3, cloud_m, root, rings=90, seg=120, theta_min=1e-4)
    S.clouds.location = (0, 0, -TABLE_H + 9e3)
    air_m = bpy.data.materials.new('air')
    air_m.use_nodes = True
    an = air_m.node_tree
    an.nodes.clear()
    ao = an.nodes.new('ShaderNodeOutputMaterial')
    lw = an.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.3
    em = an.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.35, 0.6, 1.0, 1)
    em.inputs['Strength'].default_value = 1.4
    tr = an.nodes.new('ShaderNodeBsdfTransparent')
    mx = an.nodes.new('ShaderNodeMixShader')
    fade = an.nodes.new('ShaderNodeMath')
    fade.operation = 'MULTIPLY'
    fade.inputs[1].default_value = 0.0
    an.links.new(lw.outputs['Facing'], fade.inputs[0])
    an.links.new(fade.outputs[0], mx.inputs[0])
    an.links.new(tr.outputs[0], mx.inputs[1])
    an.links.new(em.outputs[0], mx.inputs[2])
    an.links.new(mx.outputs[0], ao.inputs[0])
    air_m.blend_method = 'BLEND'
    air_m.shadow_method = 'NONE'
    S.air_fade = fade
    S.air = earth_cap('air', R_EARTH + 100e3, air_m, root, rings=90, seg=120, theta_min=1e-4)
    S.air.location = (0, 0, -TABLE_H + 100e3)

    # the garden table, the mug, a pencil
    g = []
    g.append(box('table-top', (1.6, 0.9, 0.04), (0.15, 0.05, -0.04), wood, root))
    for x in (-0.6, 0.9):
        for y in (-0.36, 0.46):
            g.append(box('table-leg', (0.05, 0.05, TABLE_H - 0.04), (x, y, -TABLE_H), wood, root))
    MX, MY = -0.03, 0.2
    mug = cylinder('mug', 0.042, 0.1, (MX, MY, 0), coral, root, seg=48, cap=False)
    mod = mug.modifiers.new('wall', 'SOLIDIFY')
    mod.thickness = 0.005
    smooth_shade(mug)
    g.append(mug)
    g.append(cylinder('mug-floor', 0.04, 0.005, (MX, MY, 0), coral, root, seg=48))
    g.append(cylinder('coffee', 0.038, 0.002, (MX, MY, 0.082), coffee, root, seg=48))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.006, major_segments=32, minor_segments=12,
                                     location=(MX + 0.042, MY, 0.05), rotation=(math.radians(90), 0, 0))
    hdl = bpy.context.active_object
    hdl.name = 'mug-handle'
    hdl.scale = (0.8, 1, 1)
    hdl.data.materials.append(coral)
    hdl.parent = root
    smooth_shade(hdl)
    g.append(hdl)
    pen = cylinder('pencil', 0.0045, 0.17, (0.2, 0.17, 0.0045), yellow, root, seg=6)
    pen.rotation_euler = (0, math.radians(90), math.radians(25))
    g.append(pen)
    S.mug_top = Vector((MX, MY, 0.1))
    S.table = g

    # the town: a road running away from the camera, houses and trees beside it
    town = []
    town.append(box('road', (9, 3000, 0.02), (0, 1508, -TABLE_H - 0.015), road, root))
    import random
    rnd = random.Random(7)
    houses = []
    for gx in range(-6, 7):
        for gy in range(-3, 12):
            x, y = gx * 26 + rnd.uniform(-3, 3), gy * 24 + 30 + rnd.uniform(-3, 3)
            if abs(x) < 16 or (abs(x) < 30 and y < 20):
                continue
            if gx == -1 and gy == 1:             # the house the stack is measured against, near the road
                x, y = -10.5, 45.0
            w, d, h = rnd.uniform(7, 10), rnd.uniform(8, 11), rnd.uniform(5, 6.5)
            k = rnd.randrange(4)
            houses.append(box('house', (w, d, h), (x, y, -TABLE_H), walls[k], root))
            rb = bmesh.new()
            v = [rb.verts.new(p) for p in ((-w / 2 - 0.4, -d / 2 - 0.4, 0), (w / 2 + 0.4, -d / 2 - 0.4, 0), (0, -d / 2 - 0.4, 9 - h),
                                           (-w / 2 - 0.4, d / 2 + 0.4, 0), (w / 2 + 0.4, d / 2 + 0.4, 0), (0, d / 2 + 0.4, 9 - h))]
            for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)):
                rb.faces.new([v[i] for i in f])
            roof = obj_from_bm('roof', rb, roofs[rnd.randrange(4)], root)
            roof.location = (x, y, -TABLE_H + h)
            houses.append(roof)
    S.house_top = Vector((-10.5, 45.0, 9 - TABLE_H))
    for _ in range(110):
        x, y = rnd.uniform(-170, 170), rnd.uniform(-60, 300)
        if abs(x) < 9 or (y < 20 and abs(x) < 45):
            continue
        s = rnd.uniform(0.7, 1.4)
        town.append(cylinder('trunk', 0.25 * s, 2.2 * s, (x, y, -TABLE_H), trunk, root, seg=8))
        c = cylinder('tree', 2.0 * s, 6.5 * s, (x, y, -TABLE_H + 1.8 * s), leaf, root, seg=10, r_top=0.0)
        town.append(c)
    S.town = town + houses

    # Dubai-like skyline far down the road with the Burj Khalifa
    city = []
    bx, by = -300.0, 700.0
    z = -TABLE_H
    tiers = [(36, 90), (32, 80), (28, 75), (24, 70), (20, 65), (16, 60), (13, 55), (10, 45), (7, 40)]
    for r, h in tiers:
        for k in range(3):                       # three lobes, like the real tower's Y plan
            a = math.radians(90 + 120 * k)
            city.append(cylinder('burj', r * 0.62, h, (bx + math.cos(a) * r * 0.55, by + math.sin(a) * r * 0.55, z), glass, root, seg=16))
        city.append(cylinder('burj-core', r * 0.55, h, (bx, by, z), glass, root, seg=16))
        z += h
    city.append(cylinder('burj-spire', 5.5, (828 - TABLE_H) - z, (bx, by, z), glass, root, seg=12, r_top=0.4))
    S.burj_top = Vector((bx, by, 828 - TABLE_H))
    for _ in range(22):
        x, y = bx + rnd.uniform(-380, 260), by + rnd.uniform(-200, 420)
        if math.hypot(x - bx, y - by) < 110 or abs(x) < 40:
            continue
        h = rnd.uniform(90, 300)
        if rnd.random() < 0.5:
            city.append(box('tower', (rnd.uniform(30, 55), rnd.uniform(30, 55), h), (x, y, -TABLE_H), tower[rnd.randrange(3)], root))
        else:
            city.append(cylinder('tower', rnd.uniform(16, 26), h, (x, y, -TABLE_H), tower[rnd.randrange(3)], root, seg=20))
    S.city = city

    # the Himalaya, Everest in the middle
    snow_m = mat('mountain', (0.36, 0.33, 0.31), rough=0.85)
    sp = snow_m.node_tree.nodes['Principled BSDF']
    sco = node(snow_m, 'ShaderNodeTexCoord')
    ssep = node(snow_m, 'ShaderNodeSeparateXYZ')
    link(snow_m, sco, 'Object', ssep, 0)
    snoise = node(snow_m, 'ShaderNodeTexNoise')
    snoise.inputs['Scale'].default_value = 0.0006
    link(snow_m, sco, 'Object', snoise, 'Vector')
    sadd = node(snow_m, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    sadd.inputs[1].default_value = 1800
    link(snow_m, snoise, 'Fac', sadd, 0)
    link(snow_m, ssep, 'Z', sadd, 2)
    sramp = node(snow_m, 'ShaderNodeValToRGB')
    sramp.color_ramp.elements[0].position = 0.62
    sramp.color_ramp.elements[0].color = (0.33, 0.3, 0.28, 1)
    sramp.color_ramp.elements[1].position = 0.7
    sramp.color_ramp.elements[1].color = (0.95, 0.96, 1.0, 1)
    sdiv = node(snow_m, 'ShaderNodeMath', operation='DIVIDE')
    sdiv.inputs[1].default_value = 10000
    link(snow_m, sadd, 0, sdiv, 0)
    link(snow_m, sdiv, 0, sramp, 0)
    link(snow_m, sramp, 'Color', sp, 'Base Color')
    mx_, my_ = 9000.0, 34000.0
    peaks = [(0, 0, 8849, 5200), (-9000, -3000, 7600, 4200), (11000, 2500, 8000, 4800), (-16000, 6000, 6900, 5000),
             (18000, -4000, 6500, 4300), (4000, 9000, 7300, 4500), (-5000, 11000, 6200, 5200), (24000, 8000, 5800, 5000)]
    n = 130
    span = 62000.0
    bm = bmesh.new()
    rnd2 = random.Random(3)
    bumps = [(rnd2.uniform(-span / 2, span / 2), rnd2.uniform(-span / 2, span / 2), rnd2.uniform(400, 1500), rnd2.uniform(1200, 3000)) for _ in range(90)]
    grid = []
    for i in range(n):
        row = []
        for j in range(n):
            x = -span / 2 + span * i / (n - 1)
            y = -span / 2 + span * j / (n - 1)
            hgt = 0.0
            for px, py, ph, pw in peaks + bumps:
                hgt = max(hgt, ph * math.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * pw * pw)))
            hgt += 260 * math.sin(x / 1300 + math.cos(y / 900)) * math.cos(y / 1700)
            edge = min(1.0, (span / 2 - max(abs(x), abs(y))) / 6000)
            row.append(bm.verts.new((x, y, max(-300.0, hgt * edge - 300 * (1 - edge)))))
        grid.append(row)
    for i in range(n - 1):
        for j in range(n - 1):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    mtn = obj_from_bm('everest', bm, snow_m, root)
    smooth_shade(mtn)
    mtn.location = (mx_, my_, -TABLE_H)
    S.mountains = [mtn]
    S.everest_top = Vector((mx_, my_, 8849 - TABLE_H))

    # the Moon, a little to the side of the stack's path
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=R_MOON)
    S.moon = obj_from_bm('moon', bm, moon_m, root)
    smooth_shade(S.moon)
    mn = moon_m.node_tree
    mp = mn.nodes['Principled BSDF']
    vor = node(moon_m, 'ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 2.2e-6       # a few big craters, not a golf ball
    mco = node(moon_m, 'ShaderNodeTexCoord')
    link(moon_m, mco, 'Object', vor, 'Vector')
    nz = node(moon_m, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.2e-6
    link(moon_m, mco, 'Object', nz, 'Vector')
    mr = node(moon_m, 'ShaderNodeValToRGB')
    mr.color_ramp.elements[0].color = (0.30, 0.30, 0.31, 1)   # dark seas
    mr.color_ramp.elements[0].position = 0.42
    mr.color_ramp.elements[1].color = (0.80, 0.79, 0.77, 1)   # bright highlands
    mr.color_ramp.elements[1].position = 0.58
    link(moon_m, nz, 'Fac', mr, 0)
    link(moon_m, mr, 'Color', mp, 'Base Color')
    bump = node(moon_m, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    link(moon_m, vor, 'Distance', bump, 'Height')
    link(moon_m, bump, 'Normal', mp, 'Normal')
    moon_x = 1.0e7
    moon_z = math.sqrt(MOON_D ** 2 - moon_x ** 2) - R_EARTH
    S.moon.location = (moon_x, 4e6, moon_z)
    S.moon_top = Vector((moon_x, 4e6, moon_z + R_MOON))
    S.moon_c = Vector((moon_x, 4e6, moon_z))

    # the stack and the fold flap: unit boxes reshaped every frame
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.z += 0.5
    S.stack = obj_from_bm('stack', bm, S.paper)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x += 0.5
        v.co.z -= 0.5
    S.flap = obj_from_bm('flap', bm, S.paper)

    # the long strip for the record
    rb = bmesh.new()
    pts = []
    L = 1200.0
    for i in range(400):
        y = 0.6 + L * (i / 399) ** 1.6
        pts.append(y)
    prev = None
    for y in pts:
        zz = 0.02 + 0.03 * math.sin(y * 0.9) ** 2
        xs = 0.35 * math.sin(y / 23)
        a = rb.verts.new((xs - 0.55, y, zz))
        b = rb.verts.new((xs + 0.55, y, zz))
        if prev:
            rb.faces.new((prev[0], a, b, prev[1]))
        prev = (a, b)
    S.ribbon = obj_from_bm('ribbon', rb, white, root)
    S.ribbon.location = (0, 0, -TABLE_H)
    S.bundle = box('bundle', (0.55, 0.32, 0.41), (0.0, -0.2, -TABLE_H), S.paper, root)

    # camera and its focus point
    cam_d = bpy.data.cameras.new('cam')
    cam_d.sensor_fit = 'VERTICAL'
    cam_d.angle_y = FOV_V
    cam_d.clip_start = 0.02
    cam_d.clip_end = 30000
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = 3.2
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    S.cam = cam
    S.focus = bpy.data.objects.new('focus', None)
    sc.collection.objects.link(S.focus)
    cam_d.dof.focus_object = S.focus

    S.groups = {'table': S.table, 'town': S.town, 'city': S.city, 'mountains': S.mountains,
                'moon': [S.moon], 'ribbon': [S.ribbon, S.bundle]}
    # each group's size (metres) and distance from the stack, to hide what the camera cannot resolve
    S.group_size = {'table': 1.5, 'town': 400, 'city': 1500, 'mountains': 60000, 'moon': 3.5e6, 'ribbon': 1200}
    S.group_dist = {'table': 0.5, 'town': 60, 'city': 1000, 'mountains': 35000, 'moon': MOON_D, 'ribbon': 0.5}
    return S


# ----------------------------------------------------------------- per frame
def plan_frames():
    """Per frame: the set, the fold count, the framed height V (metres), the yaw."""
    fr = PLAN['frames']
    out = []
    logv = None
    prev_set, prev_f = None, None
    for n, p in enumerate(fr):
        f = float(p['f'])
        st = p.get('set', 'climb')
        h = SHEET * 2 ** f
        if st == 'climb':
            target = math.log(min(max(VMIN, h * 1.75), VCAP))
        elif st == 'desk':
            target = math.log(0.075)
        elif st == 'orbit':
            target = math.log(2e7)
        else:
            target = math.log(3.0)
        jump = st != prev_set or (prev_f is not None and f < prev_f - 0.5)
        if logv is None or jump:
            logv = target
        else:
            logv += (target - logv) * min(1.0, 11.0 / FPS)
        out.append({'n': n, 'set': st, 'f': f, 'V': math.exp(logv), 'tb': float(p.get('tb', 0)), 't': n / FPS,
                    'race': bool(p.get('race'))})
        prev_set, prev_f = st, f
    return out


def stack_shape(f, flap_ok, desk_try=0.0):
    """Matrices (metres, world before scaling) for the stack and the flap at fold f."""
    h0 = SHEET * 2 ** f
    if flap_ok and f < 10.0:
        k = int(math.floor(f + 1e-9))
        phi = f - k
        a, b, cx, cy, axes = sheet_dims(k)
        hk = SHEET * 2 ** k
        if desk_try > 0:
            phi = desk_try
        if phi < 1e-4:
            M = Matrix.Translation((cx, cy, 0)) @ Matrix.Diagonal((a, b, hk, 1))
            return M, None, hk, Vector((cx, cy, hk))
        axis = 'x' if a >= b else 'y'
        if axis == 'x':
            base = Matrix.Translation((cx - a / 4, cy, 0)) @ Matrix.Diagonal((a / 2, b, hk, 1))
            hinge = Matrix.Translation((cx, cy, hk))
            flap = hinge @ Matrix.Rotation(-math.pi * phi, 4, 'Y') @ Matrix.Diagonal((a / 2, b, hk, 1))
            top = Vector((cx - a / 4, cy, hk * (1 + smooth(phi))))
        else:
            base = Matrix.Translation((cx, cy - b / 4, 0)) @ Matrix.Diagonal((a, b / 2, hk, 1))
            hinge = Matrix.Translation((cx, cy, hk)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
            flap = hinge @ Matrix.Rotation(-math.pi * phi, 4, 'Y') @ Matrix.Diagonal((b / 2, a, hk, 1))
            top = Vector((cx, cy - b / 4, hk * (1 + smooth(phi))))
        return base, flap, hk, top
    k = min(int(f), 30)
    a, b, cx, cy, _ = sheet_dims(k)
    w = min(max(a, h0 * 0.09), BEAM_MAX)
    d = min(max(b, h0 * 0.065), BEAM_MAX)
    M = Matrix.Translation((cx, cy, 0)) @ Matrix.Diagonal((w, d, h0, 1))
    return M, None, h0, Vector((cx, cy, h0))


def show(objs, on):
    for o in objs:
        o.hide_render = not on


def frame_state(S, p):
    st, f, V = p['set'], p['f'], p['V']
    t, tb = p['t'], p['tb']
    flap_ok = st in ('climb', 'desk') and not p.get('race')
    desk_try = 0.0
    h = SHEET * 2 ** f
    if st == 'desk':
        f = 7.0
        u = (tb % 1.6) / 1.6                    # the top half lifts, strains and drops back
        desk_try = 0.22 * math.sin(math.pi * min(1.0, u / 0.7)) if u < 0.7 else 0.0
    base, flap, h, top = stack_shape(f, flap_ok or st == 'desk', desk_try)
    # yaw: a slow turn so the 3D reads, a little faster in orbit
    yaw = math.radians(4 * math.sin(t * 0.35)) if st != 'orbit' else math.radians(-20 + 12 * tb)
    s = 1.0 / V
    R = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1))
    S.root.matrix_world = R
    S.stack.matrix_world = R @ base
    S.stack.hide_render = st == 'ribbon'
    if flap is not None:
        S.flap.matrix_world = R @ flap
        S.flap.hide_render = False
    else:
        S.flap.hide_render = True
    bands = min(2 ** min(int(f), 6), 40) if f < 10 else 28
    S.paper.node_tree.nodes['bands'].outputs[0].default_value = bands
    glow = smooth((f - 31) / 6) * 2.5 if st in ('climb', 'orbit') else 0.0
    S.paper.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = glow
    # what the camera can see at this scale
    for g, objs in S.groups.items():
        size, dist = S.group_size[g], S.group_dist[g]
        on = size / V > 0.004 and dist / V < 2.5e4
        if g == 'ribbon':
            on = st == 'ribbon'
        elif st == 'ribbon' and g == 'table':
            on = False
        show(objs, on)
    # sky turns to space between 25 km and 300 km framed
    space = smooth((math.log10(V) - math.log10(4e4)) / (math.log10(4e5) - math.log10(4e4)))
    S.space_mix.inputs[0].default_value = space
    S.ambient.inputs['Strength'].default_value = lerp(0.9, 0.35, space)
    S.cloud_fade.inputs[1].default_value = 0.55 * smooth((math.log10(V) - 5.0) / 0.7)
    S.air_fade.inputs[1].default_value = smooth((math.log10(V) - 4.8) / 0.8)
    S.clouds.hide_render = V < 9e4
    S.air.hide_render = V < 5e4
    # camera: framing height V is one unit; look at the stack from a little above
    if st == 'ribbon':
        look = Vector((0.0, 40.0, -TABLE_H + 0.3))
        eye = Vector((1.6 + 0.12 * tb, -3.2 + 0.9 * tb, -TABLE_H + 0.75 + 0.05 * tb))
        S.root.matrix_world = Matrix.Identity(4)
        S.bundle.hide_render = False
        S.cam.location = eye
        S.cam.rotation_euler = (look - eye).to_track_quat('-Z', 'Y').to_euler()
        S.focus.location = Vector((0.0, -0.2, -TABLE_H + 0.2))
        S.cam.data.dof.aperture_fstop = 5.6
        S.cam.data.clip_end = 1e5
        return top, R
    S.cam.data.clip_end = 30000
    lv = smooth((math.log10(V) - math.log10(VMIN)) / 1.6)     # 0 on the table, 1 from ~20 m up
    el = math.radians({'desk': 28}.get(st, lerp(34, 10, lv) + 12 * space))
    dist = 0.5 / math.tan(FOV_V / 2) * 1.05
    tz = max(V * lerp(0.22, 0.44, lv), h - 0.3 * V)
    if h > S.moon_c.z:                         # past the Moon: hold it in the bottom of the frame
        tz = max(V * 0.44, min(tz, S.moon_c.z + 0.25 * V))
    tgt_local = Vector((top.x, top.y, tz))
    if st == 'desk':
        tgt_local = Vector((top.x, top.y, 0.012))
        dist *= 1.0 - 0.06 * smooth(tb / 6)
    if st == 'orbit':                          # beside the Moon, looking back down the beam to the Earth
        S.root.matrix_world = Matrix.Diagonal((1 / V, 1 / V, 1 / V, 1))
        R = S.root.matrix_world.copy()
        S.stack.matrix_world = R @ base
        mc = S.moon_c
        a = math.radians(-40 + 5 * tb)            # above and beside the Moon, turning slowly round it
        eye_m = mc + Vector((7.8e6 * math.sin(a), -7.8e6 * math.cos(a), 5e7))
        look_m = mc * 0.7                         # Moon near the top of frame, Earth further down the beam
        S.cam.location = R @ eye_m
        S.cam.rotation_euler = ((R @ look_m) - S.cam.location).to_track_quat('-Z', 'Y').to_euler()
        S.focus.location = R @ mc
        S.cam.data.dof.aperture_fstop = 22.0
        S.cam.data.clip_end = 30000
        return top, R
    tgt = R @ tgt_local
    eye = tgt + Vector((0, -math.cos(el), math.sin(el))) * dist
    S.cam.location = eye
    S.cam.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler()
    S.focus.location = R @ Vector((top.x, top.y, min(top.z * 0.6, tz)))
    S.cam.data.dof.aperture_fstop = 2.8 if st == 'desk' else 4.0
    return top, R


def project(S, R, top, p):
    sc = bpy.context.scene
    out = {}

    def at(v):
        q = world_to_camera_view(sc, S.cam, R @ v)
        return [round(q.x, 4), round(1 - q.y, 4), round(q.z, 4)]
    out['stack'] = at(top)
    out['marks'] = {
        'Coffee mug': at(S.mug_top) if not S.table[0].hide_render else None,
        'House': at(S.house_top) if not S.town[0].hide_render else None,
        'Burj Khalifa': at(S.burj_top) if not S.city[0].hide_render else None,
        'Everest': at(S.everest_top) if not S.mountains[0].hide_render else None,
        'Space': at(Vector((top.x, top.y, 100e3))) if p['V'] > 2e4 else None,
        'The Moon': at(S.moon_top) if not S.moon.hide_render else None,
    }
    return out


def main():
    S = build()
    frames = plan_frames()
    todo = list(range(len(frames)))
    if flag('--range'):
        a, b = (int(x) for x in flag('--range').split('-'))
        todo = list(range(a - 1, min(b, len(frames))))
    if flag('--only'):
        todo = [int(x) - 1 for x in flag('--only').split(',')]
    elif flag('--every'):
        todo = todo[::int(flag('--every'))]
    os.makedirs(OUT_DIR, exist_ok=True)
    proj_path = os.path.join(OUT_DIR, f"proj-{flag('--range', 'all')}.json")
    proj = json.load(open(proj_path)) if os.path.exists(proj_path) else {}
    sc = bpy.context.scene
    t0 = time.time()
    for i, n in enumerate(todo):
        p = frames[n]
        top, R = frame_state(S, p)
        bpy.context.view_layer.update()
        proj[str(n + 1)] = project(S, R if p['set'] != 'ribbon' else Matrix.Identity(4), top, p)
        sc.render.filepath = os.path.join(OUT_DIR, f'plate-{n + 1:05d}.jpg')
        if '--skip-existing' in ARGS and os.path.exists(sc.render.filepath):
            continue
        bpy.ops.render.render(write_still=True)
        if i % 20 == 0:
            el = time.time() - t0
            print(f'[fold3d] {i + 1}/{len(todo)} frame {n + 1} {el / (i + 1):.1f}s per frame', flush=True)
            json.dump(proj, open(proj_path, 'w'))
    json.dump(proj, open(proj_path, 'w'))
    print(json.dumps({'frames': len(todo), 'seconds': round(time.time() - t0, 1)}))


main()
