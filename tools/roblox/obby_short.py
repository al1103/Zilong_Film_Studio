"""obby_short.py — a 6 s Roblox-style (blocky R6) lava-obby Short rendered in Blender.

Everything is original and built in code: the runner is plain bevelled boxes in the R6 layout
(head, torso, two arms, two legs), the set is neon tiles over a lava sea. No Roblox logo,
asset or game is used. Every pose and camera is a pure function of time, so any frame can be
rendered alone and two lanes can split the frames.

The spec (examples/roblox/*.json) maps screen time to "action" time per shot: the hook shot
replays a moment of the jump nearly frozen, the jump shot runs slower than real time.

  blender -b --factory-startup --python tools/roblox/obby_short.py -- \
      --spec examples/roblox/last-jump.json --faces out/roblox/faces --out out/roblox/frames \
      [--res 540 960] [--samples 24] [--frames 0-179] [--engine CYCLES|EEVEE]
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

# ---------------------------------------------------------------- set layout (studs)
TILE_X = [-13.5, -9.5, -5.5, -1.5]          # run tiles, 3 x 4 studs, last edge at x = 0
TILE_COL = [(1.0, 0.18, 0.62), (0.1, 0.85, 1.0)]
JUMP = (1.6, 2.5, 0.0, 7.85, 4.2)           # start, end, from x, to x, peak height
EDGE_X = 7.6                                # checkpoint platform: x 7.6 .. 15.6
PAD_X = 12.0
STAGES = [(24, 1.0, 0.8), (33, 2.5, -0.5), (44, 1.5, 1.5), (57, 4.0, 0.0), (72, 3.0, -1.0),
          (89, 6.0, 1.0), (108, 4.0, 2.0), (130, 8.0, 0.0), (155, 6.0, -2.0), (183, 10.0, 1.0)]


def use_set(cfg):
    """The spec's `set` block (the same numbers the Roblox Studio kit reads) overrides the defaults."""
    global TILE_X, JUMP, EDGE_X, PAD_X, STAGES
    TILE_X = cfg.get('tiles', TILE_X)
    JUMP = tuple(cfg.get('jump', JUMP))
    EDGE_X = cfg.get('edge', EDGE_X)
    PAD_X = cfg.get('pad', PAD_X)
    STAGES = [tuple(s) for s in cfg.get('stages', STAGES)]


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.45, emit=0.0, emit_color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*(emit_color or color), 1)
        b.inputs['Emission Strength'].default_value = emit
    return m


def lava_mat():
    m = bpy.data.materials.new('lava')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 0.16
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.08
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    r = ramp.color_ramp
    r.elements[0].position, r.elements[0].color = 0.0, (1.0, 0.8, 0.2, 1)
    r.elements[1].position, r.elements[1].color = 0.05, (1.0, 0.3, 0.02, 1)
    e = r.elements.new(0.2)
    e.color = (0.35, 0.04, 0.01, 1)
    e = r.elements.new(0.5)
    e.color = (0.12, 0.01, 0.005, 1)
    mix = nt.nodes.new('ShaderNodeMath')
    mix.operation = 'MULTIPLY_ADD'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], vor.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], mix.inputs[0])
    mix.inputs[1].default_value = 0.18
    nt.links.new(vor.outputs['Distance'], mix.inputs[2])
    nt.links.new(mix.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    em.inputs['Strength'].default_value = 3.0
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    m['mapping'] = mp.name
    return m


# ---------------------------------------------------------------- objects
def box(name, size, loc=(0, 0, 0), material=None, parent=None, bevel=0.12):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new('bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = 'NONE'
    bpy.ops.object.shade_smooth()
    if material:
        o.data.materials.append(material)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    e.parent = parent
    return e


def face_mat(path, name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.blend_method = 'CLIP'
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path)
    tex.extension = 'CLIP'
    b.inputs['Base Color'].default_value = (0.03, 0.03, 0.035, 1)
    b.inputs['Roughness'].default_value = 0.4
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha'])
    return m


class Runner:
    """R6 layout: legs 1x1x2, torso 1x2x2, arms 1x1x2, head ~1.25 cube. Faces +X."""

    def __init__(self, faces_dir):
        skin = mat('skin', (0.95, 0.72, 0.5), 0.5)
        shirt = mat('shirt', (1.0, 0.42, 0.05), 0.55)
        stripe = mat('stripe', (0.98, 0.95, 0.9), 0.5)
        pants = mat('pants', (0.12, 0.13, 0.2), 0.6)
        cap = mat('cap', (0.1, 0.72, 0.35), 0.45)
        self.root = empty('runner')
        self.hips = empty('hips', (0, 0, 2.0), self.root)
        self.torso = box('torso', (1.0, 2.0, 2.0), (0, 0, 3.0), shirt, self.hips)
        box('stripe', (1.02, 2.02, 0.32), (0, 0, 3.15), stripe, self.torso, bevel=0.08)
        self.neck = empty('neck', (0, 0, 4.0), self.torso)
        self.head = box('head', (1.2, 1.25, 1.2), (0, 0, 4.62), skin, self.neck, bevel=0.3)
        box('cap', (1.3, 1.35, 0.42), (0.02, 0, 5.1), cap, self.head, bevel=0.15)
        box('brim', (0.7, 1.2, 0.14), (0.75, 0, 4.98), cap, self.head, bevel=0.06)
        self.faces = {}
        for k in ('determined', 'scared', 'happy'):
            bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.615, 0, 4.58), rotation=(math.pi / 2, 0, math.pi / 2))
            p = bpy.context.active_object
            p.name = f'face_{k}'
            p.scale = (1.15, 1.15, 1)
            p.data.materials.append(face_mat(os.path.join(faces_dir, f'{k}.png'), f'face_{k}'))
            p.parent = self.head
            self.faces[k] = p
        self.arm = {}
        self.leg = {}
        for side, y in (('l', 1.5), ('r', -1.5)):
            sh = empty(f'shoulder_{side}', (0, y, 3.75), self.torso)
            box(f'arm_{side}', (1.0, 1.0, 2.0), (0, y, 3.0), skin, sh).parent = sh
            sleeve = box(f'sleeve_{side}', (1.04, 1.04, 0.8), (0, y, 3.4), shirt, sh, bevel=0.1)
            sleeve.parent = sh
            self.arm[side] = sh
            hp = empty(f'hip_{side}', (0, y / 3, 2.0), self.hips)
            box(f'leg_{side}', (1.0, 1.0, 2.0), (0, y / 3, 1.0), pants, hp).parent = hp
            self.leg[side] = hp
        # every part was placed at its world rest position: keep it there under its pivot
        def depth(o):
            return 0 if o.parent is None else 1 + depth(o.parent)
        for o in sorted([o for o in bpy.data.objects if o.parent], key=depth):
            bpy.context.view_layer.update()
            o.matrix_parent_inverse = o.parent.matrix_world.inverted()
        bpy.context.view_layer.update()

    def face(self, name):
        for k, p in self.faces.items():
            p.hide_render = k != name

    def pose(self, loc, yaw=0.0, lean=0.0, arms=(0.0, 0.0), legs=(0.0, 0.0), arm_out=(0.0, 0.0), head_pitch=0.0, squash=1.0):
        """Angles in degrees. arms/legs swing forward (+) about the side axis."""
        self.root.location = loc
        self.root.rotation_euler = Euler((0, 0, math.radians(yaw)))
        self.root.scale = (1, 1, squash)
        self.hips.rotation_euler = Euler((0, math.radians(lean), 0))
        self.neck.rotation_euler = Euler((0, math.radians(head_pitch), 0))
        for i, side in enumerate(('l', 'r')):
            sgn = 1 if side == 'l' else -1
            self.arm[side].rotation_euler = Euler((math.radians(arm_out[i]) * -sgn, math.radians(-arms[i]), 0))
            self.leg[side].rotation_euler = Euler((0, math.radians(-legs[i]), 0))


# ---------------------------------------------------------------- the action (pure functions of a)
def runner_state(a):
    """Returns pose kwargs and face for action time a (seconds)."""
    j0, j1, x0, x1, peak = JUMP
    if a < j0:  # sprint over the tiles
        x = lerp(-14.0, x0 - 0.3, a / j0)
        ph = a * 2 * math.pi * 3.2
        sw = 55 * math.sin(ph)
        bob = abs(math.sin(ph)) * 0.25
        return dict(loc=(x, 0, bob), lean=12, arms=(-sw, sw), legs=(sw, -sw)), 'determined'
    if a < j1:  # the jump
        u = (a - j0) / (j1 - j0)
        x = lerp(x0 - 0.3, x1, u)
        z = 4 * peak * u * (1 - u)
        tuck = math.sin(u * math.pi)
        up = 1 - smooth((u - 0.05) / 0.4)          # arms thrown up, then reaching for the edge
        return dict(loc=(x, 0, z), lean=10 + 8 * tuck, arms=(82 + 80 * up, 75 + 85 * up), arm_out=(12 + 30 * up, 12 + 30 * up),
                    legs=(40 * tuck, -30 * tuck), squash=1.0), 'determined'
    if a < 3.3:  # landing on the very edge, windmilling
        u = (a - j1) / 0.8
        land = max(0.0, 1 - (a - j1) / 0.12)
        wob = math.sin(u * math.pi * 3.0) * (1 - 0.4 * u)
        spin = (a - j1) * 900
        return dict(loc=(x1 + 0.1 * u, 0, 0), lean=-22 * wob - 6, arms=(spin, spin + 180),
                    arm_out=(35, 35), legs=(10 * wob, -8), squash=1 - 0.18 * land), 'scared'
    if a < 3.9:  # regain, step onto the pad
        u = smooth((a - 3.3) / 0.6)
        ph = (a - 3.3) * 2 * math.pi * 1.8
        sw = 35 * math.sin(ph) * (1 - u * 0.6)
        return dict(loc=(lerp(x1 + 0.1, PAD_X - 0.6, u), 0, 0), lean=lerp(-6, 4, u), arms=(-sw, sw), legs=(sw, -sw)), \
            'happy' if a > 3.6 else 'scared'
    u = smooth((a - 3.9) / 0.7)
    sink = sink_z(a)
    return dict(loc=(PAD_X - 0.6, 0, sink), lean=lerp(4, -4, u), arms=(lerp(0, 10, u), lerp(0, 10, u)),
                arm_out=(lerp(0, 12, u), lerp(0, 12, u)), head_pitch=lerp(0, -28, u)), 'scared' if a > 4.1 else 'happy'


def sink_z(a):
    if a < 3.95:
        return 0.0
    t = a - 3.95
    return -0.9 * t * t - 0.05 * math.sin(t * 40)


def tile_state(i, a):
    """Each tile flashes red then drops once the runner has left it."""
    leave = lerp(0.0, JUMP[0], (TILE_X[i] + 1.5 + 14.0) / 14.0) + 0.12
    warn = max(0.0, min(1.0, (a - (leave - 0.3)) / 0.3))
    t = a - leave
    if t <= 0:
        return 0.0, 0.0, warn
    return -22 * t * t, 70 * t * t * (1 if i % 2 else -1), 1.0


# ---------------------------------------------------------------- cameras per shot
def look(cam, pos, aim, lens):
    cam.location = pos
    d = Vector(aim) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


def camera_for(shot, u, a, rx, rz):
    kind = shot['camera']
    if kind == 'hook':  # front three-quarter, a little below: face, reach, lava under him
        look_args = ((rx + 6.5, lerp(-7.5, -6.8, u), rz + 0.4), (rx + 0.9, 0, rz + 2.3), 26)
    elif kind == 'track':
        look_args = ((rx + 8.5, -14.0, 6.0), (rx + 1.5, 0, 1.4), 26)
    elif kind == 'low':  # from behind and below, the far edge ahead of him
        look_args = ((lerp(rx - 6.5, rx - 5.0, u), lerp(-9.5, -8.0, u), rz - 3.0), (rx + 3.0, 0, rz + 1.0), 24)
    elif kind == 'edge':
        look_args = ((lerp(rx + 7.5, rx + 6.8, u), -7.0, 3.2), (rx - 0.6, 0, 2.3), 28)
    else:  # reveal: over the shoulder, then crane up and back
        c = smooth(u)
        pos = (lerp(rx - 6.0, rx - 9.0, c), lerp(-4.0, -3.0, c), lerp(6.0, 16.0, c))
        aim = (lerp(rx + 4.0, rx + 24.0, c), 0, lerp(2.5, -1.0, c))
        look_args = (pos, aim, lerp(26, 22, c))
    return look_args


# ---------------------------------------------------------------- build the world
def build(faces_dir, res, samples, engine):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = 30
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'Medium High Contrast'
    if engine == 'EEVEE':
        sc.render.engine = 'BLENDER_EEVEE'
        sc.eevee.taa_render_samples = samples
        sc.eevee.use_bloom = True
        sc.eevee.bloom_intensity = 0.08
        sc.eevee.use_soft_shadows = True
        sc.eevee.use_gtao = True
    else:
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = bool(getattr(bpy.app.build_options, 'openimagedenoise', False))
        sc.cycles.max_bounces = 4
        sc.cycles.device = 'CPU'

    # sky: dusk gradient
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    grad = nt.nodes.new('ShaderNodeTexGradient')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    r = ramp.color_ramp
    r.elements[0].position, r.elements[0].color = 0.0, (1.0, 0.42, 0.15, 1)
    r.elements[1].position, r.elements[1].color = 0.7, (0.08, 0.04, 0.2, 1)
    e = r.elements.new(0.25)
    e.color = (0.55, 0.12, 0.3, 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    m = nt.nodes.new('ShaderNodeMapRange')
    m.inputs['From Min'].default_value = -0.05
    m.inputs['From Max'].default_value = 0.55
    nt.links.new(sep.outputs['Z'], m.inputs['Value'])
    nt.links.new(m.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.1

    # lava sea
    bpy.ops.mesh.primitive_plane_add(size=600, location=(60, 0, -9))
    lava = bpy.context.active_object
    lava.data.materials.append(lava_mat())

    # light: cool key from above, warm fill from the lava
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), math.radians(-25), math.radians(-30)))
    sun = bpy.context.active_object
    sun.data.energy = 3.2
    sun.data.color = (0.75, 0.8, 1.0)
    sun.data.angle = math.radians(4)
    bpy.ops.object.light_add(type='AREA', location=(4, 0, -4.5))
    fill = bpy.context.active_object
    fill.data.energy = 6000
    fill.data.size = 30
    fill.data.color = (1.0, 0.45, 0.15)
    fill.rotation_euler = (math.pi, 0, 0)

    tiles = []
    for i, x in enumerate(TILE_X):
        c = TILE_COL[i % 2]
        mt = mat(f'tile{i}', c, 0.3, emit=0.35)
        tiles.append(box(f'tile{i}', (3.0, 4.0, 1.0), (x, 0, -0.5), mt, bevel=0.1))
    grey = mat('stone', (0.55, 0.56, 0.6), 0.6)
    plat = box('checkpoint', (8.0, 8.0, 1.6), (EDGE_X + 4, 0, -0.8), grey, bevel=0.12)
    pad_m = mat('pad', (0.45, 0.45, 0.48), 0.35, emit=0.0, emit_color=(0.1, 1.0, 0.35))
    pad = box('pad', (3.0, 3.0, 0.3), (PAD_X, 0, 0.1), pad_m, plat, bevel=0.1)
    crumbs = [box(f'crumb{k}', (0.5, 0.6, 0.5), (EDGE_X + 0.25, -1.6 + k * 0.8, -0.3), grey, bevel=0.05) for k in range(5)]
    cubes = [box(f'spark{k}', (0.35, 0.35, 0.35), (PAD_X, 0, 0.3), mat(f'spark{k}', (0.2, 1.0, 0.45), 0.3, emit=6), bevel=0.04) for k in range(14)]
    for k, (x, w, z) in enumerate(STAGES):
        c = TILE_COL[k % 2]
        box(f'stage{k}', (w + 2, 4.5, 1.2), (x, (k % 3 - 1) * 2.5, z - 0.6), mat(f'stage{k}', c, 0.3, emit=0.5), bevel=0.1)

    cam_data = bpy.data.cameras.new('cam')
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.sensor_height = 36
    cam_data.sensor_width = 36
    cam_data.clip_end = 1000
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam

    # soft haze and glow in the compositor
    sc.view_layers[0].use_pass_mist = True
    world.mist_settings.start = 45
    world.mist_settings.depth = 220
    sc.use_nodes = True
    ct = sc.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new('CompositorNodeRLayers')
    glare = ct.nodes.new('CompositorNodeGlare')
    glare.glare_type = 'FOG_GLOW'
    glare.quality = 'MEDIUM'
    glare.threshold = 0.9
    glare.size = 7
    mix = ct.nodes.new('CompositorNodeMixRGB')
    mix.inputs[2].default_value = (0.75, 0.32, 0.35, 1)
    comp = ct.nodes.new('CompositorNodeComposite')
    ct.links.new(rl.outputs['Image'], glare.inputs['Image'])
    ct.links.new(glare.outputs['Image'], mix.inputs[1])
    fac = ct.nodes.new('CompositorNodeMath')
    fac.operation = 'MULTIPLY'
    fac.inputs[1].default_value = 0.55
    ct.links.new(rl.outputs['Mist'], fac.inputs[0])
    ct.links.new(fac.outputs[0], mix.inputs['Fac'])
    ct.links.new(mix.outputs['Image'], comp.inputs['Image'])
    return dict(scene=sc, cam=cam, tiles=tiles, plat=plat, pad_m=pad_m, crumbs=crumbs, cubes=cubes, lava=lava)


def apply_frame(W, R, shot, u, a):
    st, face = runner_state(a)
    R.pose(**st)
    R.face(face)
    rx, _, rz = st['loc']
    for i, t in enumerate(W['tiles']):
        dz, rot, warn = tile_state(i, a)
        t.location = (TILE_X[i], 0, -0.5 + dz)
        t.rotation_euler = (math.radians(rot * 0.4), math.radians(rot), 0)
        b = t.data.materials[0].node_tree.nodes['Principled BSDF']
        base = TILE_COL[i % 2]
        flick = warn * (0.6 + 0.4 * math.sin(a * 60)) if warn < 1 else 1.0
        col = tuple(lerp(base[c], (1.0, 0.05, 0.02)[c], flick) for c in range(3))
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Emission Color'].default_value = (*col, 1)
    sink = sink_z(a)
    W['plat'].location = (EDGE_X + 4, 0, -0.8 + sink)
    for k, c in enumerate(W['crumbs']):
        t = a - (2.52 + k * 0.05)
        if t > 0:
            c.location = (EDGE_X + 0.25 + 0.4 * t, -1.6 + k * 0.8, -0.3 - 18 * t * t)
            c.rotation_euler = (t * 6, t * 9 * (k % 2 * 2 - 1), 0)
        else:
            c.location = (EDGE_X + 0.25, -1.6 + k * 0.8, -0.3)
            c.rotation_euler = (0, 0, 0)
    green = smooth((a - 3.6) / 0.1)
    b = W['pad_m'].node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (lerp(0.45, 0.15, green), lerp(0.45, 0.95, green), lerp(0.48, 0.3, green), 1)
    b.inputs['Emission Strength'].default_value = 3.0 * green
    for k, c in enumerate(W['cubes']):
        t = a - 3.6
        ang = k * 2.399
        if t > 0:
            sp = 6 + (k % 4)
            c.location = (PAD_X + math.cos(ang) * sp * t, math.sin(ang) * sp * t, 0.3 + sink + 9 * t - 12 * t * t)
            c.rotation_euler = (t * 7, t * 5, t * 3)
            c.scale = (max(0.01, 1 - t * 0.9),) * 3
            c.hide_render = False
        else:
            c.hide_render = True
    mp = W['lava'].data.materials[0]
    mp.node_tree.nodes[mp['mapping']].inputs['Location'].default_value = (a * 0.6, a * 0.25, a * 0.3)
    pos, aim, lens = camera_for(shot, u, a, rx, rz)
    look(W['cam'], pos, aim, lens)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--spec', required=True)
    p.add_argument('--faces', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--res', nargs=2, type=int, default=[540, 960])
    p.add_argument('--samples', type=int, default=24)
    p.add_argument('--frames', default='')
    p.add_argument('--engine', default='CYCLES')
    args = p.parse_args(argv)
    spec = json.load(open(args.spec))
    use_set(spec.get('set', {}))
    fps = spec.get('fps', 30)
    total = round(spec['shots'][-1]['end'] * fps)
    lo, hi = (map(int, args.frames.split('-')) if args.frames else (0, total - 1))
    W = build(os.path.abspath(args.faces), args.res, args.samples, args.engine)
    R = Runner(os.path.abspath(args.faces))
    os.makedirs(args.out, exist_ok=True)
    for f in range(lo, hi + 1):
        t = (f + 0.5) / fps
        shot = next(s for s in spec['shots'] if s['start'] <= t < s['end'] or s is spec['shots'][-1])
        u = (t - shot['start']) / (shot['end'] - shot['start'])
        a = lerp(shot['action'][0], shot['action'][1], u)
        apply_frame(W, R, shot, u, a)
        W['scene'].render.filepath = os.path.join(os.path.abspath(args.out), f'{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'[obby] frame {f} shot {shot["id"]} a={a:.2f}', flush=True)


if __name__ == '__main__':
    main()
