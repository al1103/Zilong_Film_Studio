"""Shot 06, 17:30 on 7 May 1954: the flag over the command bunker.

Action: in low golden light a soldier climbs the earth flank of the command
bunker and, on the crown of its steel roof, raises and waves the red flag
with the yellow star. Soldiers below lift their arms. The camera starts low
among them and cranes up until the flag stands against the evening sky over
the smoking valley.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbp_props as P  # noqa: E402
import dbp_world as W  # noqa: E402
import shot_common as C  # noqa: E402

LAST = 90
TOP_AT = 34          # the bearer reaches the crown of the roof


def bunker_ground(bunker):
    """Height of the bunker's earth-and-sandbag cover at a world point."""
    inv = bunker['root'].matrix_world.inverted()
    radius = bunker['radius']
    base = bunker['root'].matrix_world.translation.z

    def ground(x, y):
        local = inv @ Vector((x, y, base))
        r = abs(local.x)
        flank = np.interp(r, [radius * 0.72, radius + 1.2, radius + 4.2, radius + 6.0], [1.3, 0.9, 0.0, -0.4])
        arch = -1.6 + math.sqrt(max(0.0, (radius + 0.3) ** 2 - r * r))
        h = max(flank, arch) if r < radius + 6.0 else W.h1(x, y) - base
        return base + h
    return ground


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world = W.new_collection('World')
    valley = W.build_valley(world)
    W.build_sky_and_light(sun_elevation=19.0, sun_azimuth=205.0, fog=0.00026, palette='golden')
    W.set_trench_progress(1.0)
    action = W.new_collection('Action')
    central = P.build_central(action)
    bunker = central['bunker']
    ground = bunker_ground(bunker)
    cx, cy = W.COMMAND

    # smoke over the camp: the airstrip, dugouts and the hills behind
    rng = np.random.default_rng(17)
    for i, (x, y, hgt, wid) in enumerate(((150.0, 40.0, 50.0, 26.0), (120.0, 150.0, 70.0, 34.0), (60.0, 60.0, 60.0, 30.0))):
        W.smoke_plume(action, f'CampSmoke{i}', (x, y, W.h1(x, y)), -60 - 10 * i, LAST + 60, hgt, wid,
                      color=(0.62, 0.58, 0.54), drift=(18.0, 8.0), density=0.6 + rng.uniform(0, 0.3), seed=float(i * 3))

    # the flag bearer climbs the south flank to the crown
    rig = P.soldier(action, (0, 0, 0), 0.0, 'Bearer', None, seed=8)
    start = Vector((cx + 2.0, cy - 10.0))
    path = [(start.x, start.y), (cx + 2.0, cy - 6.0), (cx + 2.0, cy - 2.8), (cx + 2.0, cy - 0.6)]
    P.walk(rig, path, 1, TOP_AT, ground=ground, stride=30.0)
    top = Vector((cx + 2.0, cy - 0.6, ground(cx + 2.0, cy - 0.6)))
    cam_xy = (cx + 10.5, cy - 14.0)
    # turn three-quarters toward the camera so the flag opens across the frame
    turn = math.atan2(cam_xy[1] - top.y, cam_xy[0] - top.x) - math.pi / 2 + math.radians(35)
    for f in range(TOP_AT, LAST + 1, 2):
        t = (f - TOP_AT) / (LAST - TOP_AT)
        rig['root'].location = top
        rig['root'].keyframe_insert('location', frame=f)
        rig['root'].rotation_euler.z = turn * min(1.0, t * 4)
        rig['root'].keyframe_insert('rotation_euler', frame=f, index=2)
        raise_ = min(1.0, (f - TOP_AT) / 10.0)
        sway = math.sin((f - TOP_AT) / C.FPS * math.tau * 0.9)
        P.pose(rig, f, spine=-6 * raise_, shoulders=(60 + 100 * raise_ + 8 * sway, 70 + 95 * raise_ - 8 * sway),
               hips=(6, -6), spine_twist=10 * sway * raise_)

    # the flag rides with the bearer: carried slanting forward on the climb,
    # then lifted high and swung from side to side
    pole_h = 3.6
    flag_root, cloth = P.flag(action, 'Flag', pole_height=pole_h, size=(1.9, 1.27))
    flag_root.parent = rig['root']
    for f in range(1, LAST + 1, 2):
        if f <= TOP_AT:
            W.key(flag_root, 'location', f, (0.28, 0.35, 0.95))
            W.key(flag_root, 'rotation_euler', f, (math.radians(-38), 0.0, 0.0))
        else:
            raise_ = min(1.0, (f - TOP_AT) / 10.0)
            sway = math.sin((f - TOP_AT) / C.FPS * math.tau * 0.9)
            W.key(flag_root, 'location', f, (0.1, 0.35 - 0.15 * raise_, 0.95 + 0.75 * raise_))
            W.key(flag_root, 'rotation_euler', f, (math.radians(-38 * (1 - raise_)), math.radians(26 * sway * raise_), 0.0))
    wave = cloth.modifiers['Wave']
    wave.height, wave.width, wave.speed = 0.16, 0.7, 0.09

    # soldiers below lift their arms and rifles
    spots = [(cx + 9.5, cy - 8.0), (cx + 12.0, cy - 5.5), (cx + 6.5, cy - 11.0), (cx + 14.5, cy - 9.0),
             (cx + 4.0, cy - 13.5), (cx + 7.5, cy - 15.5), (cx + 1.5, cy - 11.5)]
    for i, (x, y) in enumerate(spots):
        face = math.atan2(top.y - y, top.x - x) - math.pi / 2
        s = P.soldier(action, (x, y, ground(x, y)), face + rng.uniform(-0.3, 0.3), f'Cheer{i}',
                      'rifle' if i % 2 else None, seed=20 + i)
        lift_at = TOP_AT + 6 + int(rng.integers(0, 14))
        phase = rng.uniform(0, math.tau)
        for f in range(1, LAST + 1, 3):
            up = 0.0 if f < lift_at else min(1.0, (f - lift_at) / 8.0)
            bob = math.sin(f / C.FPS * math.tau * 1.6 + phase)
            P.pose(s, f, spine=-6 * up, shoulders=(20 + 140 * up + 10 * bob * up, 15 + (150 if i % 3 else 60) * up - 10 * bob * up),
                   hips=(4, -4), height=0.94 + 0.04 * up * abs(bob))

    # camera: low among the soldiers, craning up toward the crown and the flag
    path = [
        (1, (cx + 12.0, cy - 13.5, 4.1), (cx + 2.0, cy - 8.0, ground(cx + 2.0, cy - 8.0) + 1.4), 25.0),
        (30, (cx + 11.2, cy - 13.8, 5.4), (top.x, top.y, top.z + 1.6), 25.0),
        (60, (cx + 8.6, cy - 12.4, 7.4), (top.x, top.y, top.z + 2.5), 26.0),
        (LAST, (cx + 6.8, cy - 10.8, 8.8), (top.x - 0.5, top.y + 0.5, top.z + 2.7), 27.0),
    ]
    # clear any dugout mound that would sit on the camera's path
    for obj in list(action.objects):
        if obj.name.startswith('Sphere') and (obj.location.xy - Vector((cx + 10.5, cy - 13.8))).length < 9.0:
            bpy.data.objects.remove(obj)
    C.camera_rig(path)
    return scene


if __name__ == '__main__':
    C.run(build, LAST, 'shot06')
