"""Shared command line, camera rig and render loop for the shot scripts.

Every shot script defines LAST (its last frame) and build() -> scene, then
calls run(build, LAST). Run one headless:

  blender -b --factory-startup --python tools/blender/shot_0N_name.py -- \
      --out out/shots/0N [--res 360 640] [--frames 1-LAST] [--stills 1,45,90] [--samples 8]
"""
import argparse
import os
import sys

import bpy
from mathutils import Vector

import dbp_world as W

FPS = 30


def parse_args(last):
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--res', nargs=2, type=int, default=[360, 640])
    p.add_argument('--frames', default=f'1-{last}')
    p.add_argument('--stills', default='')
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--exposure', type=float, default=0.0)
    p.add_argument('--blend', default='')
    p.add_argument('--step', type=int, default=1, help='render every Nth frame (draft takes; the timeline blends the gaps)')
    return p.parse_args(argv)


def camera_rig(path, sensor=24.0, clip_end=6000.0, ground=None, clearance=0.0):
    """Keyframe a camera that tracks an aim point. path: (frame, location, aim, lens)."""
    cam_data = bpy.data.cameras.new('Camera')
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.sensor_height = sensor
    cam_data.clip_start, cam_data.clip_end = 0.05, clip_end
    cam = W.link(bpy.data.objects.new('Camera', cam_data))
    bpy.context.scene.camera = cam
    target = W.link(bpy.data.objects.new('CamTarget', None))
    track = cam.constraints.new('TRACK_TO')
    track.target = target
    track.track_axis, track.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    for frame, loc, aim, lens in path:
        loc = Vector(loc)
        if ground is not None:
            loc.z = max(loc.z, ground(loc.x, loc.y) + clearance)
        W.key(cam, 'location', frame, loc)
        W.key(target, 'location', frame, Vector(aim))
        cam_data.lens = lens
        cam_data.keyframe_insert('lens', frame=frame)
    for owner in (cam, target, cam_data):
        for fc in owner.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    return cam, target


def linear(*owners):
    for owner in owners:
        anim = getattr(owner, 'animation_data', None)
        if anim and anim.action:
            for fc in anim.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'


def run(build, last, tag):
    args = parse_args(last)
    scene = build()
    W.configure_render(args.res[0], args.res[1], FPS, args.samples, args.exposure)
    # per-shot overrides stored on the scene by build()
    for prop, attr in (('shutter', 'motion_blur_shutter'), ('volumetric_end', 'volumetric_end'),
                       ('volumetric_start', 'volumetric_start'), ('gtao_distance', 'gtao_distance')):
        if prop in scene:
            setattr(scene.eevee, attr, scene[prop])
    first, end = (int(v) for v in args.frames.split('-'))
    scene.frame_start, scene.frame_end = first, end
    scene.frame_step = max(1, args.step)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend))
    if args.stills:
        for f in (int(v) for v in args.stills.split(',')):
            scene.frame_set(f)
            scene.render.filepath = os.path.join(out, f'still-{f:04d}.png')
            bpy.ops.render.render(write_still=True)
        return
    scene.render.filepath = os.path.join(out, 'frame-')
    bpy.ops.render.render(animation=True)
    print(f'[{tag}] rendered frames {first}-{end} to {out}')
