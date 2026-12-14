"""Look at the rigged soldier in a few poses (development preview)."""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbp_figure as F  # noqa: E402
import dbp_world as W  # noqa: E402
import shot_common as C  # noqa: E402


def build():
    W.clear_scene()
    scene = bpy.context.scene
    col = W.new_collection('Figures')
    W.build_sky_and_light(sun_elevation=30, sun_azimuth=230, fog=0, palette='golden')
    ground = W.primitive('plane', col, size=40)
    W.with_material(ground, W.principled('Dirt', (0.25, 0.18, 0.11), 0.95))
    a = F.soldier(col, (-0.9, 0, 0), 0.35, 'A', 'rifle', seed=1)
    F.pose(a, 1, spine=4, shoulders=(-8, 10), hips=(0, 0))
    b = F.soldier(col, (0.0, 0.4, 0), -0.1, 'B', 'shovel', seed=2)
    F.dig(b, 1, 60)
    c = F.soldier(col, (0.9, 0, 0), -0.5, 'C', 'crate', seed=3)
    F.walk(c, [(0.9, -0.5), (0.9, 1.2)], 1, 60, ground=lambda x, y: 0.0, carry=True)
    C.camera_rig([(1, (1.6, 3.0, 1.5), (-0.4, 0.1, 1.1), 32), (60, (3.0, 3.0, 1.5), (0.0, 0.2, 0.85), 28)])
    return scene


if __name__ == '__main__':
    C.run(build, 60, 'figure')
