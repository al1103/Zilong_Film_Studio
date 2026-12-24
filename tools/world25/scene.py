"""scene.py — chạy trong Blender: dựng khung cho phim "2D trên map 3D" từ file cảnh (docs/world25.md).

blender -b --factory-startup --python scene.py -- CANH.json CAST_DIR OUT_DIR W H SAMPLES KHUNG...   (KHUNG: 0-168 hoặc 0,24,48)
Mỗi khung chỉ phụ thuộc file cảnh và số khung, nên chia nhiều tiến trình được.
"""
import importlib.util
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def smooth(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return [p + (q - p) * u for p, q in zip(a, b)]


class Kit:
    def __init__(self):
        self.mats = {}

    @staticmethod
    def lin(c):
        return tuple((v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c[:3]) + (1,)

    @staticmethod
    def link(o):
        bpy.context.scene.collection.objects.link(o)

    def mat(self, c, rough=.85, var=.18, scale=3, bump=.25, stretch=(1, 1, 1), own=False):
        key = (c, rough, var, scale, bump, stretch)
        if key in self.mats and not own:
            return self.mats[key]
        m = bpy.data.materials.new('m')
        m.use_nodes = True
        t = m.node_tree
        new, link = t.nodes.new, t.links.new
        b = t.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = rough
        geo, vec, tex, ramp, bp = new('ShaderNodeNewGeometry'), new('ShaderNodeVectorMath'), new('ShaderNodeTexNoise'), new('ShaderNodeValToRGB'), new('ShaderNodeBump')
        vec.operation = 'MULTIPLY'
        vec.inputs[1].default_value = stretch
        tex.inputs['Scale'].default_value, tex.inputs['Detail'].default_value = scale, 5
        lo, hi = ramp.color_ramp.elements
        lo.position, hi.position = .35, .65
        lo.color, hi.color = self.lin([v * (1 - var) for v in c]), self.lin([min(255, v * (1 + var * .5)) for v in c])
        bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = bump, .05
        link(geo.outputs['Position'], vec.inputs[0])
        link(vec.outputs[0], tex.inputs['Vector'])
        link(tex.outputs['Fac'], ramp.inputs['Fac'])
        link(ramp.outputs['Color'], b.inputs['Base Color'])
        link(tex.outputs['Fac'], bp.inputs['Height'])
        link(bp.outputs['Normal'], b.inputs['Normal'])
        self.mats[key] = m
        return m

    def glow(self, c, strength):
        m = bpy.data.materials.new('glow')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = self.lin(c)
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = self.lin(c), strength
        return m

    def obj(self, verts, faces, m, smooth=False, bevel=0, parent=None, colours=None):
        me = bpy.data.meshes.new('o')
        me.from_pydata(verts, [], faces)
        me.update()
        o = bpy.data.objects.new('o', me)
        self.link(o)
        me.materials.append(m)
        o.parent = parent
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        if bevel:
            z = o.modifiers.new('b', 'BEVEL')
            z.width, z.segments = bevel, 2
        if colours:                                  # màu theo đỉnh nhân với vân của vật liệu
            at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
            for i, c in enumerate(colours):
                at.data[i].color = c
            t = m.node_tree
            base = t.nodes['Principled BSDF'].inputs['Base Color']
            src = base.links[0].from_socket
            v, mx = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeMix')
            v.layer_name = 'c'
            mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
            mx.inputs[0].default_value = 1
            t.links.new(v.outputs['Color'], mx.inputs[6])
            t.links.new(src, mx.inputs[7])
            t.links.new(mx.outputs[2], base)
        return o

    def box(self, c, size, m, bevel=.03, parent=None, rot=(0, 0, 0)):
        x, y, z = (v / 2 for v in size)
        V = [(a * x, b * y, d * z) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
        o = self.obj(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, bevel=bevel, parent=parent)
        o.location, o.rotation_euler = c, rot
        return o


class Actor:
    """Tấm hình 2D luôn quay về máy quay, có bóng thật."""

    def __init__(self, spec, cast_dir):
        self.s, self.h, self.dir, self.images = spec, spec.get('height', 2.6), cast_dir, {}
        m = bpy.data.materials.new('sprite')
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        new, link = t.nodes.new, t.links.new
        self.tex = new('ShaderNodeTexImage')
        self.tex.extension = 'CLIP'
        dif, em, add, clear, mx, out = (new(n) for n in ('ShaderNodeBsdfDiffuse', 'ShaderNodeEmission', 'ShaderNodeAddShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeMixShader', 'ShaderNodeOutputMaterial'))
        em.inputs[1].default_value = .13
        link(self.tex.outputs['Color'], dif.inputs['Color'])
        link(self.tex.outputs['Color'], em.inputs['Color'])
        link(dif.outputs[0], add.inputs[0])
        link(em.outputs[0], add.inputs[1])
        link(self.tex.outputs['Alpha'], mx.inputs[0])
        link(clear.outputs[0], mx.inputs[1])
        link(add.outputs[0], mx.inputs[2])
        link(mx.outputs[0], out.inputs[0])
        m.surface_render_method = 'DITHERED'
        wide = 1000 / 760 if spec.get('cast', spec['id']) == 'cow' else 640 / 900
        w, foot = self.h * wide, .045 * self.h
        self.half, self.side = self.h * (.6 if wide > 1 else .21), -1 if spec.get('face') == 'left' else 1
        me = bpy.data.meshes.new('sprite')
        me.from_pydata([(-w / 2, 0, -foot), (w / 2, 0, -foot), (w / 2, 0, self.h - foot), (-w / 2, 0, self.h - foot)], [], [(0, 1, 2, 3)])
        for l, c in zip(me.uv_layers.new().data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l.uv = c
        me.materials.append(m)
        self.o = bpy.data.objects.new('sprite', me)
        Kit.link(self.o)

    def where(self, t):
        """x, y và quãng đã đi ở giây t."""
        a = self.s['at']
        if 'to' not in self.s:
            return a[0], a[1], 0
        t0, t1 = self.s.get('walk', [0, 1])
        u = max(0, min(1, (t - t0) / (t1 - t0)))
        u = u if u < .9 else .9 + .1 * (1 - (1 - (u - .9) / .1) ** 2) * .5 + .05 * smooth((u - .9) / .1)   # chậm lại khi tới nơi
        b = self.s['to']
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, u * math.hypot(b[0] - a[0], b[1] - a[1])

    def pose(self, t):
        x, y, gone = self.where(t)
        t0, t1 = self.s.get('walk', [0, 0])
        if 'to' in self.s and t0 <= t < t1 and self.s.get('cast', self.s['id']) == 'hero':
            return f'walk{int(gone / 2.3 * 16) % 16:02d}', 9
        name, since = 'calm', 9
        for at, mood in self.s.get('mood', []):
            if t >= at:
                name, since = mood, t - at
        if 'talk' in name and int(t * 7) % 3 == 0:                            # mấp máy môi
            name = {'talk': 'calm', 'talk-free': 'calm-free', 'rat-talk': 'rat'}[name]
        if name == 'calm' and self.s.get('cast', self.s['id']) != 'cow' and (t * 1.0 + len(self.s['id']) * .7) % 3.1 < .12:
            name = 'blink'
        return name, since

    def place(self, t, eye, ground):
        x, y, _ = self.where(t)
        name, q = self.pose(t)
        hop, sq = 0, 1
        if name == 'shock' and q < .54:                                       # giật mình: nhảy lên rồi nhún
            hop = .5 * math.sin(math.pi * min(1, q / .34)) if q < .34 else 0
            sq = 1 if q < .34 else 1 - .18 * math.sin(math.pi * (q - .34) / .2)
        t0, t1 = self.s.get('walk', [0, 0])
        if 'to' in self.s and t0 <= t < t1 and not name.startswith('walk'):   # người chưa có dáng đi: bước nhún kiểu rối giấy
            hop = .09 * abs(math.sin(t * 7.5))
        file = f"{self.s.get('cast', self.s['id'])}-{name}.png"
        if file not in self.images:
            self.images[file] = bpy.data.images.load(os.path.join(self.dir, file))
        self.tex.image = self.images[file]
        self.o.location = (x, y, ground(x, y) + hop)
        d = eye - self.o.location
        self.o.rotation_euler = (-.35 * math.atan2(d.z - 1.4, math.hypot(d.x, d.y)), 0, math.atan2(d.y, d.x) + math.pi / 2)
        sq += .008 * math.sin(t * 3 + len(self.s['id']))
        self.o.scale = (self.side * (1 + (1 - sq) * .6), 1, sq)


def camera_at(cam, t, dur, actors):
    """Máy quay đi từ "from" tới "to"; "follow" bám x của một nhân vật rồi đứng lại ở "settle"."""
    t0, t1 = cam.get('move', [0, dur])
    u = smooth((t - t0) / max(.01, t1 - t0)) ** cam.get('ease', 1)
    a, b = cam['from'], cam.get('to', cam['from'])
    eye, look = mix(a['eye'], b['eye'], u), mix(a['look'], b['look'], u)
    if cam.get('follow'):
        x = next(k for k in actors if k.s['id'] == cam['follow']).where(t)[0] + cam.get('lead', 1.6)
        if 'settle' in cam:
            s = cam['settle']
            x = x + (s['x'] - x) * smooth((t - s['time'][0]) / (s['time'][1] - s['time'][0]))
        eye[0] += x
        look[0] += x
    return Vector(eye), Vector(look), a.get('lens', 35) + (b.get('lens', 35) - a.get('lens', 35)) * u


def light(k, mood):
    sun = {'day': (4.6, (1, .84, .62), (50, -8, -52), .75, .12), 'dusk': (3.2, (1, .6, .36), (74, -6, -60), .5, .1), 'night': (.7, (.6, .72, 1), (48, 10, 40), .16, .5)}[mood]
    sky = {'day': ((255, 214, 160), (206, 214, 206), (92, 158, 206)), 'dusk': ((255, 170, 110), (226, 150, 140), (92, 96, 150)), 'night': ((60, 76, 116), (40, 54, 94), (18, 26, 58))}[mood]
    d = bpy.data.lights.new('sun', 'SUN')
    d.energy, d.color, d.angle = sun[0], sun[1], .025
    o = bpy.data.objects.new('sun', d)
    k.link(o)
    o.rotation_euler = [math.radians(v) for v in sun[2]]
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    tc, sep, ramp, bg = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB'), t.nodes['Background']
    t.links.new(tc.outputs['Generated'], sep.inputs[0])
    t.links.new(sep.outputs['Z'], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = sun[3]
    e = ramp.color_ramp.elements
    e[0].color, e[1].position, e[1].color = k.lin(sky[0]), .55, k.lin(sky[2])
    e.new(.12).color = k.lin(sky[1])
    return sun[4]


def main(argv):
    spec_path, cast_dir, out, w, h, samples, *want = argv
    spec = json.load(open(spec_path, encoding='utf-8'))
    fps = spec.get('fps', 24)
    random.seed(spec.get('seed', 4))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, k = bpy.context.scene, Kit()
    path = os.path.join(HERE, 'sets', spec['set'] + '.py')
    mod = importlib.util.module_from_spec(importlib.util.spec_from_file_location('world_set', path))
    mod.__spec__.loader.exec_module(mod)
    ground = mod.build(k)
    exposure = light(k, spec.get('light', 'day'))
    cam = bpy.data.cameras.new('cam')
    co = bpy.data.objects.new('cam', cam)
    k.link(co)
    sc.camera = co
    cam.sensor_fit, cam.sensor_height, cam.dof.use_dof, cam.dof.aperture_fstop = 'VERTICAL', 36, True, 1.6
    sc.render.engine = 'BLENDER_EEVEE'
    for key, v in dict(taa_render_samples=int(samples), use_raytracing=True, use_shadows=True, shadow_ray_count=2, shadow_step_count=8).items():
        if hasattr(sc.eevee, key):
            setattr(sc.eevee, key, v)
    sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - High Contrast'
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'

    shots, start = [], 0
    for s in spec['shots']:
        shots.append((start, start + s['dur'], s, [Actor(a, cast_dir) for a in s['actors']]))
        start += s['dur']
    frames = [int(v) for v in want[0].split(',')] if '-' not in want[0] else range(*(int(v) for v in want[0].split('-')))
    for f in frames:
        t = f / fps
        n = next((i for i, s in enumerate(shots) if s[0] <= t < s[1]), None)
        if n is None:
            continue
        t0, t1, s, actors = shots[n]
        for i, group in enumerate(shots):
            for a in group[3]:
                a.o.hide_render = i != n
        eye, look, cam.lens = camera_at(s['camera'], t - t0, t1 - t0, actors)
        co.location, co.rotation_euler = eye, (look - eye).to_track_quat('-Z', 'Y').to_euler()
        for a in actors:
            a.place(t - t0, eye, ground)
        cam.dof.focus_distance = (Vector(actors[0].o.location) + Vector((0, 0, 1.4)) - eye).length
        bpy.context.view_layer.update()
        for a in actors:                              # run.py đọc dòng này để báo nhân vật bị cắt mép
            # máy còn chạy thì người bên đường được vào, ra khung; chỉ người được bám phải luôn đủ trong hình
            free = t - t0 < s['camera'].get('move', [0, 0])[1] and a.s['id'] != s['camera'].get('follow')
            side = [world_to_camera_view(sc, co, a.o.matrix_world @ Vector((x * a.half, 0, a.h * .5))).x for x in (-1, 1)]
            print(f"BOX {f} {n + 1} {a.s['id']} {min(side):.3f} {max(side):.3f} {int(free or bool(a.s.get('mayLeave')))}")
        sc.render.filepath = os.path.join(out, f'{f:05d}.png')
        bpy.ops.render.render(write_still=True)


main(sys.argv[sys.argv.index('--') + 1:])
