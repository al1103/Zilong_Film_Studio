"""Shot 03, 56 days and nights: the siege as a time-lapse.

Action: from a high vantage over the outpost hill, days and nights race
past (sun arcs, the sky turns, artillery flickers at night) while the siege
trenches creep across the valley floor toward the wire.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbp_props as P  # noqa: E402
import dbp_world as W  # noqa: E402
import shot_common as C  # noqa: E402

LAST = 90
# (frame, palette, sun elevation, sun azimuth): two days and nights in three seconds
CYCLE = [(1, 'day', 40, 120), (14, 'golden', 12, 250), (24, 'night', 25, 300), (38, 'night', 30, 60),
         (48, 'dawn', 8, 95), (60, 'day', 45, 160), (74, 'golden', 12, 255), (LAST, 'night', 22, 300)]


def sun_at(frame):
    for (f0, _, e0, a0), (f1, _, e1, a1) in zip(CYCLE[:-1], CYCLE[1:]):
        if f0 <= frame <= f1:
            t = (frame - f0) / (f1 - f0)
            t = t * t * (3 - 2 * t)
            return e0 + (e1 - e0) * t, a0 + (a1 - a0) * t
    return CYCLE[-1][2], CYCLE[-1][3]


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world = W.new_collection('World')
    valley = W.build_valley(world)
    sky = W.build_sky_and_light(sun_elevation=40.0, sun_azimuth=120.0, fog=0.0003, palette='day')
    action = W.new_collection('Action')
    P.build_central(action)

    # trenches advance across the whole shot; their spoil berms grow with them
    W.set_trench_progress(0.0, frame=1)
    W.set_trench_progress(1.0, frame=LAST - 4)
    for berm in valley['berms']:
        build_mod = berm.modifiers.new('Dig', 'BUILD')
        build_mod.frame_start = 1
        build_mod.frame_duration = LAST - 5
    mat = bpy.data.materials['TerrainMat']
    C.linear(mat.node_tree)

    # day and night
    for f, name, _, _ in CYCLE:
        W.set_palette(sky, name, frame=f)
    sun = sky['sun']
    sun.rotation_mode = 'QUATERNION'
    prev = None
    for f in range(1, LAST + 1, 3):
        q = W.sun_rotation(*sun_at(f)).to_quaternion()
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        sun.rotation_quaternion = prev = q
        sun.keyframe_insert('rotation_quaternion', frame=f)
    sky['drift'].default_value = 0.0
    sky['drift'].keyframe_insert('default_value', frame=1)
    sky['drift'].default_value = 3.0
    sky['drift'].keyframe_insert('default_value', frame=LAST)
    C.linear(sky['world'].node_tree)
    fill = sky['fill'].data
    for f, e in ((1, 0.25), (20, 0.08), (26, 0.3), (44, 0.3), (50, 0.12), (72, 0.2), (80, 0.3), (LAST, 0.3)):
        fill.energy = e
        fill.keyframe_insert('energy', frame=f)

    # artillery flickers on the ridges and on the hill through the nights
    rng = np.random.default_rng(5)
    kx, ky = W.KNOLL
    night = list(range(24, 46, 2)) + list(range(78, LAST, 2))
    for i, f in enumerate(night):
        if rng.random() < 0.5:
            a = rng.uniform(math.radians(150), math.radians(390))
            x, y = W.VALLEY_AX * 1.12 * math.cos(a), W.VALLEY_AY * 1.12 * math.sin(a)
            W.flash(action, f'Gun{i}', (x, y, W.h1(x, y) + 3), [f], energy=1.2e6, radius=4.0, fireball=False)
        else:
            a, d = rng.uniform(0, math.tau), rng.uniform(5, 30)
            x, y = kx + d * math.cos(a), ky + d * math.sin(a)
            W.flash(action, f'Hit{i}', (x, y, W.h1(x, y) + 2), [f], energy=1.5e6, radius=3.0, glow=25.0)

    # from the north-west: a siege trench runs from under the camera to the hill
    path = [
        (1, Vector((-170.0, 470.0, 260.0)), Vector((kx - 5, ky + 40, 0.0)), 25.0),
        (LAST, Vector((-140.0, 400.0, 220.0)), Vector((kx - 5, ky + 30, 4.0)), 26.0),
    ]
    C.camera_rig(path)
    return scene


if __name__ == '__main__':
    C.run(build, LAST, 'shot03')
