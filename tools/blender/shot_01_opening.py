"""Shot 01, the opening: dusk on 13 March 1954 over the valley.

Action: a dug-in howitzer on the south ridge fires, the first sign the
campaign has begun. Guns on the other ridges answer, the camera cranes up
over the gun pit and follows the line of fire down into the valley, and
shells land on the outpost on its hill while smoke rises.

Run headless:
  blender -b --factory-startup --python tools/blender/shot_01_opening.py -- \
      --out out/shots/01 --res 360 640 [--frames 1-165] [--stills 1,18,60,120,165]
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbp_world as W  # noqa: E402

FPS = 30
LAST = 165           # 5.5 s; the narration runs about 4 s
FIRE = 18            # the howitzer fires
FOG = float(os.environ.get('SHOT_FOG', '0.00035'))


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--res', nargs=2, type=int, default=[360, 640])
    p.add_argument('--frames', default=f'1-{LAST}')
    p.add_argument('--stills', default='')
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--exposure', type=float, default=0.0)
    p.add_argument('--blend', default='')
    return p.parse_args(argv)


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world_col = W.new_collection('World')
    valley = W.build_valley(world_col)
    W.build_sky_and_light(fog=FOG)
    # the siege trenches are dug later in the campaign (shot 03)
    W.set_trench_progress(0.0)
    for berm in valley['berms']:
        berm.hide_render = True

    action = W.new_collection('Action')
    kx, ky = W.KNOLL
    gz = W._gun_shelf_level()
    gun_xy = Vector(W.GUN)
    to_knoll = (Vector((kx, ky)) - gun_xy).normalized()
    heading = math.atan2(to_knoll.y, to_knoll.x) - math.pi / 2
    root, recoil, muzzle = W.build_howitzer(action, (W.GUN[0], W.GUN[1], gz), heading)
    W.build_gun_pit(action, (W.GUN[0], W.GUN[1], gz), heading)
    fwd = Vector((to_knoll.x, to_knoll.y, 0))
    right = Vector((to_knoll.y, -to_knoll.x, 0))
    base = Vector((W.GUN[0], W.GUN[1], gz))

    # crew: the gunner covers his ears, the loader kneels, a third waits with a shell crate
    W.build_soldier(action, base + right * 1.7 - fwd * 1.0, heading, 'cover', 'Gunner')
    W.build_soldier(action, base - right * 1.6 - fwd * 1.9, heading, 'kneel', 'Loader')
    W.build_soldier(action, base + right * 0.4 - fwd * 3.6, heading + 0.4, 'stand', 'Crew')
    crate_mat = W.principled('Crate', (0.20, 0.17, 0.09), 0.85)
    for i in range(3):
        crate = W.primitive('cube', action, size=1.0, location=base - right * (2.4 + 0.1 * i) - fwd * (3.0 + 0.7 * i)
                            + Vector((0, 0, 0.2)))
        crate.scale = (0.9, 0.5, 0.4)
        crate.rotation_euler.z = heading + 0.2 * i
        W.with_material(crate, crate_mat)

    # the shot: recoil, muzzle flash, muzzle smoke
    for f, y in ((FIRE - 1, 0.0), (FIRE, -0.05), (FIRE + 1, -0.75), (FIRE + 4, -0.7), (FIRE + 16, 0.0)):
        W.key(recoil, 'location', f, (0.0, y, 0.0), index=1)
    bpy.context.view_layer.update()
    scene.frame_set(1)
    muzzle_pos = muzzle.matrix_world.translation.copy()
    W.flash(action, 'MuzzleFlash', muzzle_pos + fwd * 0.9, [FIRE], energy=5.0e4, radius=0.55,
            color=(1.0, 0.7, 0.35), stretch=2.2, yaw=heading, glow=18.0)
    W.smoke_plume(action, 'MuzzleSmoke', muzzle_pos + fwd * 2.5, FIRE, LAST, 9.0, 4.5,
                  color=(0.62, 0.60, 0.57), drift=(5.0, 3.0), density=2.2, seed=1.3)
    W.smoke_plume(action, 'GunDust', base + fwd * 2.0, FIRE, LAST, 3.5, 7.0,
                  color=(0.45, 0.33, 0.22), drift=(3.0, 1.0), density=2.0, seed=4.1)

    # guns on the other ridges answer
    rng = np.random.default_rng(13)
    batteries = []
    for ang in (165, 140, 120, 95, 70, 40):
        a = math.radians(ang)
        r = 1.13
        x, y = W.VALLEY_AX * r * math.cos(a), W.VALLEY_AY * r * math.sin(a)
        batteries.append((x, y, W.h1(x, y) + 3.0))
    shots = [FIRE + 4, FIRE + 9, FIRE + 13, FIRE + 19, 46, 55, 64, 77, 89, 103, 118, 134, 151]
    for i, f in enumerate(shots):
        x, y, z = batteries[i % len(batteries)]
        W.flash(action, f'Battery{i}', (x, y, z), [f], energy=1.5e6, radius=4.0, color=(1.0, 0.66, 0.3))

    # shells land on the outpost (flight time about 1.2 s)
    impacts = [FIRE + 35, 60, 69, 80, 92, 106, 121, 139, 153]
    for i, f in enumerate(impacts):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(4.0, 24.0)
        x, y = kx + d * math.cos(a), ky + d * math.sin(a)
        z = W.h1(x, y)
        W.flash(action, f'Impact{i}', (x, y, z + 2.0), [f], energy=2.0e6, radius=4.0, glow=30.0)
        W.smoke_plume(action, f'ImpactSmoke{i}', (x, y, z), f, LAST + 5, rng.uniform(26, 40), rng.uniform(7, 10),
                      color=(0.66, 0.60, 0.54), drift=(9.0, 4.0), density=2.4, fire_frames=10, seed=float(i) * 2.7)

    camera(fwd, right, base)
    return scene


def camera(fwd, right, gun):
    kx, ky = W.KNOLL
    top = Vector((kx, ky, W.KNOLL_TOP))
    cam_data = bpy.data.cameras.new('Camera')
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.sensor_height = 24.0
    cam_data.clip_start, cam_data.clip_end = 0.1, 6000.0
    cam = W.link(bpy.data.objects.new('Camera', cam_data))
    bpy.context.scene.camera = cam
    target = W.link(bpy.data.objects.new('CamTarget', None))
    track = cam.constraints.new('TRACK_TO')
    track.target = target
    track.track_axis, track.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'

    up = Vector((0, 0, 1))
    path = [
        (1, gun - fwd * 7.5 + right * 1.2 + up * 4.2, top - up * 21, 18.0),
        (FIRE + 6, gun - fwd * 6.6 + right * 1.1 + up * 4.5, top - up * 20, 18.5),
        (62, gun + fwd * 40 + right * 6 + up * 34, top - up * 8, 22.0),
        (112, gun + fwd * 250 + right * 10 + up * 62, top - up * 2, 26.0),
        (LAST, top - fwd * 60 + right * 16 + up * 30, top + up * 1.0, 28.0),
    ]
    for frame, loc, aim, lens in path:
        clearance = 3.0 if frame <= FIRE + 6 else 22.0
        loc.z = max(loc.z, W.h1(loc.x, loc.y) + clearance)
        W.key(cam, 'location', frame, loc)
        W.key(target, 'location', frame, aim)
        cam_data.lens = lens
        cam_data.keyframe_insert('lens', frame=frame)
    for owner in (cam, target, cam_data):
        for fc in owner.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    # report the lowest clearance along the move
    scene = bpy.context.scene
    worst = 1e9
    for f in range(1, LAST + 1):
        scene.frame_set(f)
        p = cam.matrix_world.translation
        worst = min(worst, p.z - W.h1(p.x, p.y))
    print(f'[shot01] lowest camera clearance {worst:.1f} m')


def main():
    args = parse_args()
    scene = build()
    W.configure_render(args.res[0], args.res[1], FPS, args.samples, args.exposure)
    first, last = (int(v) for v in args.frames.split('-'))
    scene.frame_start, scene.frame_end = first, last
    os.makedirs(args.out, exist_ok=True)
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend))
    if args.stills:
        for f in (int(v) for v in args.stills.split(',')):
            scene.frame_set(f)
            scene.render.filepath = os.path.join(os.path.abspath(args.out), f'still-{f:04d}.png')
            bpy.ops.render.render(write_still=True)
        return
    scene.render.filepath = os.path.join(os.path.abspath(args.out), 'frame-')
    bpy.ops.render.render(animation=True)


main()
