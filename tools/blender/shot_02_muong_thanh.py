"""Shot 02, Muong Thanh valley: the fortified camp lives on air supply.

Action: a transport flies low up the valley along the runway and drops
supply parachutes; the camera rides off its tail, lets it pull ahead, and
tilts down as the canopies blossom over the runway, the parked transports
and the outpost hill.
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
SPEED = 48.0          # m/s, a slow drop run
ALT = 95.0            # metres above the valley floor


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world = W.new_collection('World')
    valley = W.build_valley(world)
    W.build_sky_and_light(sun_elevation=38.0, sun_azimuth=115.0, fog=0.00022, palette='day')
    W.set_trench_progress(0.0)
    for berm in valley['berms']:
        berm.hide_render = True
    action = W.new_collection('Action')
    P.build_central(action)

    # the drop aircraft flies north up the west edge of the runway
    x = W.AIRSTRIP[0][0] - 30.0
    y0 = -235.0
    z = 3.4 + ALT
    plane, props, door = P.transport(action, 'DropPlane', gear=False)
    for f in (1, LAST):
        y = y0 + SPEED * (f - 1) / C.FPS
        W.key(plane, 'location', f, (x, y, z + 0.4 * math.sin(f * 0.05)))
        W.key(plane, 'rotation_euler', f, (math.radians(2), math.radians(-3 + 2 * f / LAST), 0.0))
    C.linear(plane)
    P.spin(props, 1, LAST)

    colors = [(0.82, 0.80, 0.72), (0.55, 0.50, 0.36), (0.70, 0.68, 0.60), (0.34, 0.38, 0.24)]
    rng = np.random.default_rng(3)
    for i, release in enumerate(range(16, 70, 6)):
        root, canopy = P.parachute(action, f'Chute{i}', colors[i % len(colors)], seed=i)
        y = y0 + SPEED * (release - 1) / C.FPS - 4.6
        start = (x - 1.6, y, z - 0.2)
        vel = (-2.0 + rng.uniform(-0.6, 0.6), SPEED * 0.8, -1.0)
        P.drop(root, canopy, release, start, vel, 3.4, LAST, open_frames=9, sink=6.5, swing_seed=float(i))

    def plane_at(f):
        return Vector((x, y0 + SPEED * (f - 1) / C.FPS, z))

    path = [
        (1, plane_at(1) + Vector((-9.0, -26.0, 5.0)), plane_at(1) + Vector((0, 4, 0)), 30.0),
        (30, plane_at(30) + Vector((-12.0, -44.0, 9.0)), plane_at(30) + Vector((0, -6, -5)), 28.0),
        (60, plane_at(60) + Vector((-16.0, -78.0, 12.0)), plane_at(60) + Vector((0, -12, -30)), 24.0),
        (LAST, plane_at(LAST) + Vector((-22.0, -118.0, 18.0)), Vector((108.0, -20.0, 12.0)), 18.0),
    ]
    C.camera_rig(path)
    return scene


if __name__ == '__main__':
    C.run(build, LAST, 'shot02')
