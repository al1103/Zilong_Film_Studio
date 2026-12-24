"""Blender side: builds the film's set, puts the puppet in it as a card, renders still plates or whole frames.

    blender -b --factory-startup --python tools/scene3d/render.py -- --film DIR --work DIR --mode plates|frames
    python3 tools/scene3d/render.py --film DIR --work DIR --mode plates|frames      (with the bpy module)

plates: one lit and one sun-off picture per still shot (compose.py lays the puppet and its shadow on them).
frames: every frame inside story.FULL, with the puppet and its shadow rendered in the set.
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import base as B  # noqa: E402
import blocks as K  # noqa: E402

SUN_ENERGY = 4.1


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('--film', required=True)
    p.add_argument('--work', required=True)
    p.add_argument('--mode', required=True, choices=['plates', 'frames'])
    p.add_argument('--draft', action='store_true')
    return p.parse_args(argv)


def card(story, name):
    """An upright picture plane holding the current sprite; returns (object, texture node)."""
    mpp = B.metres_per_pixel(story)
    w, h = B.CANVAS_W * mpp, B.CANVAS_H * mpp
    z0 = -(B.CANVAS_H - B.GROUND) * mpp
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, z0), (w / 2, 0, z0), (w / 2, 0, z0 + h), (-w / 2, 0, z0 + h)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.extension = 'CLIP'
    em.inputs['Strength'].default_value = 1.02
    nt.links.new(tx.outputs['Color'], em.inputs['Color'])
    nt.links.new(tx.outputs['Alpha'], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    K.col().objects.link(o)
    return o, tx


def contact():
    """Soft shade under the feet (full frames only; compose.py paints it on plates)."""
    m = bpy.data.materials.new('contact')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = K.lin((60, 28, 24))
    g = nt.nodes.new('ShaderNodeTexGradient')
    g.gradient_type = 'SPHERICAL'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mu = nt.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    mu.inputs[1].default_value = 0.85
    nt.links.new(tc.outputs['Object'], g.inputs['Vector'])
    nt.links.new(g.outputs['Fac'], mu.inputs[0])
    nt.links.new(mu.outputs[0], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    ring = [(math.cos(a / 24 * 6.2832), math.sin(a / 24 * 6.2832), 0) for a in range(24)]
    o = K.obj('contact', ring, [tuple(range(24))], m)
    o.visible_shadow = False
    o.scale = (0.34, 0.16, 1)
    return o


def main():
    a = args()
    story = B.module(a.film, 'story')
    with open(os.path.join(a.work, 'frames.json')) as f:
        frames = json.load(f)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    animate = B.module(a.film, 'set').build(K, story)

    actor, atex = card(story, 'actor')
    ghost, gtex = card(story, 'ghost')
    actor.visible_shadow = False          # the actor is seen; its shadow comes from the hidden second card
    actor.visible_diffuse = False
    actor.visible_glossy = False
    ghost.visible_camera = False
    ghost.visible_diffuse = False
    ghost.visible_glossy = False
    foot = contact()
    images = {}

    def img(p):
        if p not in images:
            images[p] = bpy.data.images.load(p)
        return images[p]

    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = SUN_ENERGY
    sun.color = (1.0, 0.91, 0.76)
    sun.angle = math.radians(0.7)
    so = bpy.data.objects.new('sun', sun)
    K.col().objects.link(so)
    so.rotation_euler = Vector(B.SUN_DIR).normalized().to_track_quat('-Z', 'Y').to_euler()
    wd = bpy.data.worlds.new('w')
    sc.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = K.lin((150, 186, 232))
    bg.inputs['Strength'].default_value = 0.95
    cam = bpy.data.cameras.new('cam')
    co = bpy.data.objects.new('cam', cam)
    K.col().objects.link(co)
    sc.camera = co
    cam.dof.use_dof = True

    def aim(shot, pos, look):
        co.location = pos
        co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
        cam.lens = shot['lens']
        cam.dof.focus_distance = (Vector((look.x, B.ACTOR_Y, look.z)) - pos).length
        cam.dof.aperture_fstop = shot.get('fstop', 2.0)

    def set_frame(i):
        t = i / B.FPS
        f = frames[i]
        for who, o, tx in (('actor', actor, atex), ('shadow', ghost, gtex)):
            d = f[who]
            tx.image = img(d['png'])
            o.location = (d['x'], B.ACTOR_Y, d['y'])
        foot.location = (f['actor']['x'], B.ACTOR_Y, 0.004)
        k = 1 / (1 + 1.6 * f['actor']['y'])
        foot.scale = (0.34 * k, 0.16 * k, 1)
        animate(t)

    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 24
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.compression = 15

    def render(path, width):
        sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
        sc.render.filepath = path + '.tmp.png'
        bpy.ops.render.render(write_still=True)
        os.replace(path + '.tmp.png', path)

    out = os.path.join(os.path.abspath(a.work), 'plates' if a.mode == 'plates' else 'render')
    os.makedirs(out, exist_ok=True)

    if a.mode == 'plates':
        for n, shot in enumerate(story.SHOTS):
            if not B.needs_plate(story, shot):
                continue
            random.seed(5)
            set_frame(int(shot.get('plate_t', shot['t'][0] + 0.001) * B.FPS))
            aim(shot, Vector(shot['frm']), Vector(shot['look']))
            for o in (actor, ghost, foot):
                o.hide_render = True
            sc.cycles.samples = 8 if a.draft else 24
            width = shot.get('plate_w', 1920) // (2 if a.draft else 1)
            for tag, energy in (('lit', SUN_ENERGY), ('dark', 0.0)):
                p = os.path.join(out, f'{n:02d}_{tag}.png')
                if not os.path.exists(p):
                    sun.energy = energy
                    render(p, width)
        return

    sc.cycles.samples = 6 if a.draft else 20
    for i in range(B.frame_count(story)):
        t = i / B.FPS
        shot = story.SHOTS[B.shot_at(story.SHOTS, t)]
        p = os.path.join(out, f'{i:04d}.png')
        if not B.is_full(story, t) or os.path.exists(p):
            continue
        random.seed(1000 + i)
        set_frame(i)
        start, end = shot['t']
        u = B.ease((t - start) / (end - start)) * 0.75 + 0.25 * (t - start) / (end - start)
        pos = Vector(shot['frm']).lerp(Vector(shot['to']), u)
        look = Vector(shot['look'])
        if shot.get('look_to'):
            swing = shot['look_u'](t) if 'look_u' in shot else B.ease((t - start) / (end - start))
            look = look.lerp(Vector(shot['look_to']), swing)
        k = B.shaking(story, t) * 0.03
        if k:
            pos += Vector((random.uniform(-k, k), 0, random.uniform(-k, k)))
        aim(shot, pos, look)
        render(p, 640 if a.draft else 1280)


if __name__ == '__main__':
    main()
