"""Blender building blocks a set.py uses: materials, boxes, lathed pots, leaves."""
import math
import random

import bpy
from mathutils import Vector

MATS = {}


def col():
    return bpy.context.scene.collection


def lin(c):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(x / 255) for x in c) + (1.0,)


def mat(rgb, rough=0.75, noise=0.0, scale=6.0, bump=0.0):
    k = (rgb, rough, noise, scale, bump)
    if k in MATS:
        return MATS[k]
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(rgb)
    b.inputs['Roughness'].default_value = rough
    if noise or bump:
        tc = nt.nodes.new('ShaderNodeNewGeometry')
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 6
        nt.links.new(tc.outputs['Position'], n.inputs['Vector'])
        if noise:
            r = nt.nodes.new('ShaderNodeValToRGB')
            r.color_ramp.elements[0].position = 0.35
            r.color_ramp.elements[1].position = 0.68
            r.color_ramp.elements[0].color = lin(tuple(int(v * (1 - noise)) for v in rgb))
            r.color_ramp.elements[1].color = lin(tuple(min(255, int(v * (1 + noise * 0.5))) for v in rgb))
            nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
            nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump')
            bp.inputs['Strength'].default_value = bump
            bp.inputs['Distance'].default_value = 0.02
            nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
            nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    MATS[k] = m
    return m


def obj(name, verts, faces, m, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    col().objects.link(o)
    me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def box(c, size, m, bevel=0.012, rot=(0, 0, 0)):
    x, y, z = (v / 2 for v in size)
    V = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = obj('box', V, F, m)
    o.location = c
    o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new('b', 'BEVEL')
        md.width = min(bevel, min(size) * 0.3)
        md.segments = 2
    return o


def lathe(c, profile, m, seg=40):
    V, F = [], []
    for r, z in profile:
        V += [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
    for k in range(len(profile) - 1):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            F.append((a, b, b + seg, a + seg))
    o = obj('lathe', V, F, m, smooth=True)
    o.location = c
    return o


def leaf_mesh(m, L=0.09, w=0.045):
    me = bpy.data.meshes.new('leaf')
    me.from_pydata([(0, 0, 0), (w * 0.42, 0.01, L * 0.22), (w / 2, 0.014, L * 0.55), (w * 0.24, 0.006, L * 0.86), (0, 0, L),
                    (-w * 0.24, 0.006, L * 0.86), (-w / 2, 0.014, L * 0.55), (-w * 0.42, 0.01, L * 0.22)], [], [tuple(range(8))])
    me.materials.append(m)
    return me


def scatter(me, centre, radii, n, parent=None):
    out = []
    for _ in range(n):
        while True:
            p = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
            if p.length <= 1:
                break
        o = bpy.data.objects.new('lf', me)
        col().objects.link(o)
        o.location = Vector(centre) + Vector((p.x * radii[0], p.y * radii[1], p.z * radii[2]))
        o.rotation_euler = (random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), random.uniform(0, 6.3))
        s = random.uniform(0.7, 1.35)
        o.scale = (s, s, s)
        if parent:
            o.parent = parent
        out.append(o)
    return out
