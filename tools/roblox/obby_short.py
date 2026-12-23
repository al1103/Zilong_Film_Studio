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
import random
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blocky'))
import detail as DT  # noqa: E402  cloth, stone, small parts shared with the blocky stories (LOOK_DETAIL=0 turns it off)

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


def lava_mat(crust=''):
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
    if DT.on() and os.path.exists(crust):
        lava_crust(nt, mp, ramp, em, crust)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    m['mapping'] = mp.name
    return m


def lava_crust(nt, mp, ramp, em, picture):
    """Cooling crust on the plates: a second net of fine cracks and soot (crust.png, a seamless tile drawn by
    tools/roblox/faces.py) and pools that run hotter or duller, so the lava reads as rock on melt instead of one
    flat cell pattern. A picture and not more noise nodes: the sea fills half of every frame, a texture costs a
    fraction of a procedural net, and its mipmaps keep the far cracks from shimmering."""
    def ranged(out, a, b, c, d):
        n = nt.nodes.new('ShaderNodeMapRange')
        for k, v in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)):
            n.inputs[k].default_value = v
        nt.links.new(out, n.inputs['Value'])
        return n.outputs['Result']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(picture)
    tex.image.colorspace_settings.name = 'Non-Color'
    size = nt.nodes.new('ShaderNodeVectorMath')
    size.operation = 'SCALE'
    size.inputs['Scale'].default_value = 1 / CRUST_TILE
    nt.links.new(mp.outputs['Vector'], size.inputs[0])
    nt.links.new(size.outputs[0], tex.inputs['Vector'])
    pool = nt.nodes.new('ShaderNodeTexNoise')
    pool.noise_dimensions = '2D'
    pool.inputs['Scale'].default_value = 0.035
    pool.inputs['Detail'].default_value = 0.0
    nt.links.new(mp.outputs['Vector'], pool.inputs['Vector'])
    pools = ranged(pool.outputs['Fac'], 0.35, 0.65, 0.55, 1.25)
    plate = ranged(ramp.outputs['Color'], 0.12, 0.95, 1.0, 0.0)                        # 1 on the crust, 0 in the bright melt
    k = nt.nodes.new('ShaderNodeMix')
    k.inputs[2].default_value = 1.0
    nt.links.new(plate, k.inputs[0])
    nt.links.new(ranged(tex.outputs['Color'], 0.0, 1.0, 0.0, 3.0), k.inputs[3])        # the tile holds 0..3 as 0..1
    st = nt.nodes.new('ShaderNodeMath')
    st.operation = 'MULTIPLY'
    nt.links.new(ranged(k.outputs[0], 0.0, 3.0, 0.0, 7.6), st.inputs[0])
    nt.links.new(pools, st.inputs[1])
    nt.links.new(st.outputs[0], em.inputs['Strength'])


def basalt_mat():
    """Dark rock that glows where it stands in the lava (world height, so every block matches)."""
    m = DT.surface(mat('basalt', (0.045, 0.03, 0.04), 0.85), 'stone')
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    hot = nt.nodes.new('ShaderNodeMapRange')
    for k, v in (('From Min', LAVA_Z), ('From Max', LAVA_Z + 1.3), ('To Min', 2.2), ('To Max', 0.0)):
        hot.inputs[k].default_value = v
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], hot.inputs['Value'])
    b.inputs['Emission Color'].default_value = (1.0, 0.22, 0.02, 1)
    nt.links.new(hot.outputs['Result'], b.inputs['Emission Strength'])
    return m


# ---------------------------------------------------------------- set dressing (LOOK_DETAIL)
LAVA_Z = -9.0
CRUST_TILE = 32.0          # studs one crust.png covers
EMBERS = 70


def slab_detail(o, w, d, h, trim, dark, bolt):
    """Edge trim, panel seams, bolts, side vents and an underside brace on a floating tile (its own mesh child)."""
    t, z = 0.16, h / 2
    P = [((w - 0.1, t, 0.07), (0, s * (d / 2 - 0.17), z + 0.01), 0) for s in (-1, 1)]
    P += [((t, d - 0.1, 0.07), (s * (w / 2 - 0.17), 0, z + 0.01), 0) for s in (-1, 1)]
    P += [((w - 0.6, 0.05, 0.02), (0, y, z + 0.004), 1) for y in (-d / 6, d / 6)] + [((0.05, d - 0.6, 0.02), (0, 0, z + 0.004), 1)]
    P += [((0.2, 0.2, 0.1), (sx * (w / 2 - 0.42), sy * (d / 2 - 0.42), z + 0.02), 2, (0, 0, 45)) for sx in (-1, 1) for sy in (-1, 1)]
    for s in (-1, 1):
        P += [((w * 0.5, 0.05, 0.09), (0, s * (d / 2 + 0.005), -0.16 * h + q * 0.2 * h), 1) for q in range(3)]
        P += [((0.05, d * 0.5, 0.09), (s * (w / 2 + 0.005), 0, -0.16 * h + q * 0.2 * h), 1) for q in range(3)]
    P += [((w * 0.62, d * 0.62, 0.3), (0, 0, -z - 0.14), 1), ((w * 0.3, d * 0.3, 0.5), (0, 0, -z - 0.45), 0)]
    return DT.no_shadow(DT.multibox(o.name + '_detail', P, [trim, dark, bolt], o, bevel=0.025))


def checkpoint_detail(plat, w, d, h):
    """Flagstones, a hazard edge where he lands, side panels with rivets, a banded pillar into the lava, post lamps."""
    stone_d, black = mat('seam', (0.2, 0.2, 0.24), 0.8), mat('hazard_k', (0.05, 0.05, 0.06), 0.6)
    yellow, steel = mat('hazard_y', (0.95, 0.62, 0.05), 0.5), mat('rivet', (0.62, 0.63, 0.68), 0.35)
    teal, rock = mat('postlamp', (0.2, 0.9, 0.8), 0.3, emit=3.0), DT.surface(mat('pillar', (0.30, 0.30, 0.35), 0.7), 'stone')
    z = h / 2
    P = [((w - 0.7, 0.05, 0.02), (0.3, y, z + 0.004), 0) for y in (-2.4, -0.8, 0.8, 2.4)]
    for k, y in enumerate((-3.2, -1.6, 0.0, 1.6, 3.2)):                                 # staggered joints
        P += [((0.05, 1.6, 0.02), (x + (0.75 if k % 2 else 0.0), y, z + 0.004), 0) for x in (-2.6, -1.1, 0.4, 1.9)]
    P += [((0.46, d / 16 - 0.02, 0.05), (-w / 2 + 0.36, -d / 2 + (k + 0.5) * d / 16, z), 2 if k % 2 else 1) for k in range(16)]
    for s in (-1, 1):
        for k in range(4):
            x = -w / 2 + (k + 0.5) * w / 4
            P += [((w / 4 - 0.35, 0.07, h - 0.6), (x, s * (d / 2 + 0.01), 0), 5), ((0.07, d / 4 - 0.35, h - 0.6), (s * (w / 2 + 0.01), x, 0), 5)]
            for q in (-1, 1):
                P += [((0.13, 0.1, 0.13), (x + q * 0.55, s * (d / 2 + 0.05), 0.3), 3), ((0.1, 0.13, 0.13), (s * (w / 2 + 0.05), x + q * 0.55, 0.3), 3)]
        P += [((0.36, 0.36, 1.3), (w / 2 - 0.4, s * (d / 2 - 0.4), z + 0.65), 0), ((0.5, 0.5, 0.34), (w / 2 - 0.4, s * (d / 2 - 0.4), z + 1.42), 4)]
    P += [((3.4, 3.4, 9.0), (0, 0, -z - 4.5), 5), ((5.2, 5.2, 0.5), (0, 0, -z - 0.25), 0)]
    P += [((3.7, 3.7, 0.3), (0, 0, -z - 1.6 - q * 1.7), 0) for q in range(4)]
    return DT.multibox('checkpoint_detail', P, [stone_d, yellow, black, steel, teal, rock], plat, bevel=0.03)


def soft_mat(name, color, alpha):
    """Smoke and cloud: one flat colour that thins out toward the edge of each puff. Every puff has the same
    colour, so the order they are drawn in never shows."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if hasattr(m, 'blend_method'):
        m.blend_method = 'BLEND'
        m.show_transparent_back = False
    nt = m.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeMixShader')
    clear, em, face = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeLayerWeight')
    em.inputs['Color'].default_value = (*color, 1)
    face.inputs['Blend'].default_value = 0.5
    k = nt.nodes.new('ShaderNodeMapRange')                # Facing: 0 in the middle of a puff, 1 at its rim
    k.interpolation_type = 'SMOOTHSTEP'
    for n, v in (('From Min', 0.95), ('From Max', 0.15), ('To Min', 0.0), ('To Max', alpha)):
        k.inputs[n].default_value = v
    nt.links.new(face.outputs['Facing'], k.inputs['Value'])
    nt.links.new(k.outputs['Result'], mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def puffs(name, balls, m):
    """balls: [(centre, (rx, ry, rz))] as one smooth mesh."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1)
    proto = bpy.context.active_object
    v0, f0 = [v.co.copy() for v in proto.data.vertices], [tuple(p.vertices) for p in proto.data.polygons]
    bpy.data.objects.remove(proto, do_unlink=True)
    V, F = [], []
    for c, r in balls:
        n = len(V)
        V += [(c[0] + q.x * r[0], c[1] + q.y * r[1], c[2] + q.z * r[2]) for q in v0]
        F += [tuple(n + i for i in f) for f in f0]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return DT.no_shadow(o)


def volcano(name, x, y, size, facing, mats, r):
    """A mountain of columns, like a block world's: a concave cone, terraces broken by noise, gullies, a rim higher
    on one side round a lit crater, and lava that runs down from its low side. facing: degrees toward the course."""
    n, cell = 25, size * 1.9 / 25
    top, step = size * 0.86, cell * 0.62
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    low = math.radians(facing + r.uniform(-25, 25))
    runs = [(low, 0.95), (low + r.uniform(0.6, 0.9), 0.62), (low - r.uniform(0.7, 1.0), 0.45)]    # angle at the rim, how far down
    P = []
    for i in range(n):
        for j in range(n):
            px, py = (i - n // 2) * cell, (j - n // 2) * cell
            d, a = math.hypot(px, py) / (size * 0.95), math.atan2(py, px)
            d *= 1 + 0.10 * math.sin(3 * a + ph[0]) + 0.05 * math.sin(7 * a + ph[1])
            if d > 1:
                continue
            h = top * (1 - d) ** 1.45 * (1 + 0.07 * math.sin(9 * a + ph[2] + 5 * d))
            h += cell * r.uniform(-0.45, 0.45)
            rim = 0.19
            floor = top * (1 - rim) ** 1.45
            glow = 0
            if d < rim * 0.72:
                h, glow = floor * 0.90, 1
            elif d < rim * 1.25:
                h = floor * (1.05 + 0.13 * math.cos(a - low + math.pi)) + cell * r.uniform(0, 0.3)
            for ra, reach in runs:
                bend = ra + 0.35 * math.sin(d * 9 + ph[3]) * d
                off = abs((a - bend + math.pi) % (2 * math.pi) - math.pi) * d * size * 0.95
                if rim * 0.6 < d < reach and off < cell * 0.52:
                    glow, h = 1, h - cell * 0.35
            h = max(step, round(h / step) * step)
            k = 1 if glow else (2 if (h / step) % 5 < 1 or r.random() < 0.18 else 0)
            P.append(((cell, cell, h), (px, py, h / 2), k))
    return DT.no_shadow(DT.multibox(name, P, mats, loc=(x, y, LAVA_Z - 0.5), bevel=0, rot=(0, 0, math.radians(r.uniform(-12, 12)))))


def horizon():
    """What stands behind the course: basalt in the lava, volcanoes with a lit crater and lava runs, soft smoke
    and evening cloud, broken islands. The haze in the compositor takes their contrast down, so the runner stays
    the clearest shape."""
    rock = basalt_mat()
    lane = lambda x, y, s: abs(y - (0 if x < 20 else 1)) < 9 + s * 2 and x > -40
    DT.rocks('rocks_near', 34, (-60, 130, -46, 60), LAVA_Z, rock, 5, (1.6, 4.6), lane)
    DT.rocks('rocks_far', 40, (-190, 260, -190, 190), LAVA_Z, rock, 9, (6, 15), lambda x, y, s: abs(y) < 45 and -70 < x < 140 or abs(y) < 18)
    r = random.Random(12)
    hill, ledge = mat('volcano', (0.085, 0.035, 0.065), 0.95), mat('ledge', (0.17, 0.075, 0.11), 0.95)
    glow = mat('crater', (1.0, 0.26, 0.03), 0.6, emit=1.05)
    smoke, cloud = [], []
    for k, (ang, dist, size) in enumerate([(12, 250, 66), (-16, 285, 84), (62, 200, 52), (98, 230, 68), (128, 205, 50), (160, 240, 74), (-150, 250, 64), (-60, 230, 58)]):
        x, y = 40 + dist * math.cos(math.radians(ang)), dist * math.sin(math.radians(ang))
        volcano(f'volcano{k}', x, y, size, ang + 180, [hill, glow, ledge], r)
        for q in (i * 0.55 for i in range(14)):            # a plume that leans with the wind and opens as it rises
            w = size * (0.10 + 0.035 * q)
            smoke.append(((x + size * (0.012 * q * q + r.uniform(-0.03, 0.03)), y + size * (0.05 * q + r.uniform(-0.03, 0.03)), LAVA_Z + size * (0.70 + 0.115 * q)),
                          (w, w, w * r.uniform(0.85, 1.1))))
    puffs('plumes', smoke, soft_mat('smoke', (0.20, 0.08, 0.16), 0.42))
    for k in range(13):
        a, d, z = r.uniform(0, 2 * math.pi), r.uniform(170, 260), r.uniform(48, 105)
        s, tx, ty = r.uniform(16, 27), -math.sin(a), math.cos(a)
        for q in range(5):
            u = (q - 2) * 0.62
            f = 1 - 0.13 * abs(q - 2)
            cloud.append(((40 + d * math.cos(a) + tx * s * u, d * math.sin(a) + ty * s * u, z + s * r.uniform(-0.05, 0.08)), (s * 0.62 * f, s * 0.62 * f, s * r.uniform(0.15, 0.22) * f)))
    puffs('clouds', cloud, soft_mat('cloud', (0.72, 0.30, 0.36), 0.5))
    # broken islands, off the line of the course
    isl, top = DT.surface(mat('island', (0.16, 0.10, 0.14), 0.9), 'stone'), mat('island_top', (0.30, 0.20, 0.26), 0.9)
    P = []
    for x, y, z, s in [(-46, 26, 6, 7), (-20, 44, 15, 9), (14, 40, 4, 6), (52, 34, 14, 9), (-60, -4, 13, 8), (86, -30, 16, 10), (40, -44, 10, 8), (-44, -30, 5, 7), (120, 26, 22, 12)]:
        P += [((s * 1.5, s * 1.2, s * 0.22), (x, y, z), 1), ((s * 1.2, s * 0.95, s * 0.35), (x, y, z - s * 0.25), 0), ((s * 0.7, s * 0.6, s * 0.5), (x + s * 0.1, y, z - s * 0.6), 0, (0, 0, 25)),
              ((s * 0.3, s * 0.3, s * 0.5), (x, y + s * 0.1, z - s * 0.95), 0, (0, 0, 50)), ((s * 0.3, s * 0.26, s * 0.4), (x + s * 0.35, y - s * 0.2, z + s * 0.25), 0, (0, 8, 20)),
              ((s * 0.22, s * 0.2, s * 0.22), (x - s * 0.4, y + s * 0.25, z + s * 0.16), 0, (12, 0, 40))]
    DT.no_shadow(DT.multibox('islands', P, [isl, top], bevel=0.25))


def embers():
    """Sparks that rise from the lava; where each one is depends only on the action time."""
    hot = mat('ember', (1.0, 0.45, 0.08), 0.5, emit=7.0)
    out = []
    r = random.Random(31)
    for k in range(EMBERS):
        s = r.uniform(0.07, 0.17)
        o = DT.no_shadow(box(f'ember{k}', (s, s, s), (0, 0, -50), hot, bevel=0))
        # behind the course or far to the side, never between a camera and the runner
        y = r.uniform(5, 38) if k % 4 else r.uniform(-34, -19)
        out.append((o, r.uniform(-34, 44), y, r.uniform(0, 26), r.uniform(1.2, 3.2), r.uniform(0, 6.28)))
    return out


def set_embers(W, a):
    for o, x, y, z0, v, ph in W['embers']:
        h = (z0 + v * a) % 26.0
        o.location = (x + 0.9 * math.sin(a * 1.3 + ph), y + 0.6 * math.cos(a * 1.1 + ph), LAVA_Z + h)
        o.rotation_euler = (a * 2 + ph, a * 3 + ph, ph)
        o.scale = (max(0.02, min(1.0, h / 2.0) * min(1.0, (26 - h) / 9.0)),) * 3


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
        for o in sorted([o for o in bpy.data.objects if o.parent and not o.get('detail')], key=depth):
            bpy.context.view_layer.update()
            o.matrix_parent_inverse = o.parent.matrix_world.inverted()
        bpy.context.view_layer.update()
        if DT.on():
            self.detail(skin, shirt, pants, cap)

    def detail(self, skin, shirt, pants, cap):
        """Same runner, same colours, same face: cloth on his clothes, shoes, collar, buttons, hands, cap seams, hair."""
        for m, kind in ((skin, 'skin'), (shirt, 'cotton'), (pants, 'denim'), (cap, 'cotton')):
            DT.surface(m, kind)
        limb = {o.name: o for o in bpy.data.objects}
        DT.dress('runner', self.torso, {s: limb[f'arm_{s}'] for s in 'lr'}, {s: limb[f'leg_{s}'] for s in 'lr'},
                 dict(shirt=(1.0, 0.42, 0.05), pants=(0.12, 0.13, 0.2), skin=(0.95, 0.72, 0.5)),
                 lambda n, c, rough, _: mat('runner_' + n, c, rough), pocket=False, sleeve=1.0, arm_len=2.0)
        seam, dark = mat('capseam', (0.05, 0.42, 0.2), 0.6), DT.surface(mat('hair', (0.10, 0.05, 0.03), 0.7), 'hair')
        # head centre is z 4.62; the cap spans 4.89 to 5.31 above it
        P = [((1.34, 0.04, 0.03), (0.02, 0, 0.70), 0), ((0.04, 1.39, 0.03), (0.02, 0, 0.70), 0), ((0.2, 0.2, 0.08), (0.02, 0, 0.71), 0, (0, 0, 45)),
             ((1.34, 1.39, 0.07), (0.02, 0, 0.32), 0), ((0.62, 0.03, 0.02), (0.76, 0.36, 0.435), 0), ((0.62, 0.03, 0.02), (0.76, -0.36, 0.435), 0),
             ((0.03, 0.34, 0.24), (0.68, 0, 0.52), 2),
             ((0.24, 1.29, 0.62), (-0.52, 0, 0.12), 1), ((0.62, 0.07, 0.40), (-0.24, 0.635, 0.18), 1), ((0.62, 0.07, 0.40), (-0.24, -0.635, 0.18), 1)]
        DT.multibox('cap_detail', P, [seam, dark, mat('capbadge', (0.98, 0.95, 0.9), 0.5)], self.head, bevel=0.02)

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
    if DT.on():            # long bands of evening cloud: the gradient bends a little instead of being a flat ramp
        st = nt.nodes.new('ShaderNodeMapping')
        st.inputs['Scale'].default_value = (1.6, 1.6, 11.0)
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 1.7
        nz.inputs['Detail'].default_value = 1.5
        add = nt.nodes.new('ShaderNodeMath')
        add.operation = 'MULTIPLY_ADD'
        add.inputs[1].default_value = -0.42
        up = nt.nodes.new('ShaderNodeMath')
        up.operation = 'ADD'
        up.inputs[1].default_value = 0.21
        nt.links.new(tc.outputs['Generated'], st.inputs['Vector'])
        nt.links.new(st.outputs['Vector'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], add.inputs[0])
        nt.links.new(m.outputs['Result'], add.inputs[2])
        nt.links.new(add.outputs[0], up.inputs[0])
        nt.links.new(up.outputs[0], ramp.inputs['Fac'])

    # lava sea
    bpy.ops.mesh.primitive_plane_add(size=600, location=(60, 0, -9))
    lava = bpy.context.active_object
    lava.data.materials.append(lava_mat(os.path.join(faces_dir, 'crust.png')))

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
    if DT.on():            # skin and sleeves went past white, so hands and cloth had no shape: a little less light on them
        sun.data.energy, fill.data.energy = 2.5, 3300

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
    W = {}
    if DT.on():
        trim, dark, bolt = mat('tiletrim', (0.16, 0.15, 0.22), 0.4), mat('tiledark', (0.06, 0.05, 0.09), 0.6), mat('tilebolt', (0.75, 0.75, 0.8), 0.3)
        for t in tiles:
            slab_detail(t, 3.0, 4.0, 1.0, trim, dark, bolt)
        DT.surface(grey, 'stone')
        checkpoint_detail(plat, 8.0, 8.0, 1.6)
        horizon()
        W['embers'] = embers()
    for k, (x, w, z) in enumerate(STAGES):
        c = TILE_COL[k % 2]
        st = box(f'stage{k}', (w + 2, 4.5, 1.2), (x, (k % 3 - 1) * 2.5, z - 0.6), mat(f'stage{k}', c, 0.3, emit=0.5), bevel=0.1)
        if DT.on():
            slab_detail(st, w + 2, 4.5, 1.2, trim, dark, bolt)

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
    return dict(W, scene=sc, cam=cam, tiles=tiles, plat=plat, pad_m=pad_m, crumbs=crumbs, cubes=cubes, lava=lava)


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
    if W.get('embers'):
        set_embers(W, a)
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
