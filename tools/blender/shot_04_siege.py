"""Shot 04, tightening the ring: the camera runs along the approach trench.

Action: at eye level the camera follows the zigzag trench past a sentry and
a porter carrying ammunition, turns the last corner and slows behind the
diggers at the trench head, whose shovel loads fly up onto the berm. As it
reaches them it rises over the parapet to show the wire belts and the
smoking outpost on the hill a few dozen metres ahead.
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
# the camera's stretch of the approach trench: the end of one leg, the corner,
# and the leg that leads to the trench head below the outpost wire
LEG = [W.APPROACH_TRENCH[6], W.APPROACH_TRENCH[7]]
HEAD_S = 21.0          # arc length along LEG where the trench ends (the dig face)


def along(points, s):
    """Point and unit direction at arc length s along a polyline."""
    for a, b in zip(points[:-1], points[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        seg = (b - a).length
        if s <= seg:
            d = (b - a).normalized()
            return a + d * s, d
        s -= seg
    d = (b - a).normalized()
    return b + d * s, d


def lateral(d):
    return Vector((-d.y, d.x, 0.0))


def floor(p):
    return W.h1(p.x, p.y)


def trench_head(collection, s_head):
    """Fill the trench beyond the dig face so it ends where the diggers stand,
    with a spoil mound on top and a raw cut face."""
    spoil = W.raw_earth('HeadSpoil', (0.27, 0.16, 0.08))
    p, d = along(LEG, s_head)
    rest = [(p.x, p.y)] + [pt for pt in W.APPROACH_TRENCH[7:]]
    W.ribbon('TrenchFill', rest, [(-3.8, -0.05), (-2.0, 0.55), (0.0, 0.7), (2.0, 0.55), (3.8, -0.05)],
             0.8, collection, spoil)
    # the dig face: a sloped wall closing the trench
    n = lateral(d)
    verts = []
    for off in (-W.TRENCH_HALF_W - 0.3, W.TRENCH_HALF_W + 0.3):
        q = p + n * off
        g = W.h1(q.x, q.y, trenches=False)
        verts += [(q.x - d.x * 0.6, q.y - d.y * 0.6, g - W.TRENCH_DEPTH - 0.1), (q.x + d.x * 0.3, q.y + d.y * 0.3, g + 0.65)]
    face = W.mesh_object('DigFace', verts, [(0, 2, 3, 1)], spoil, collection, smooth=False)
    sub = face.modifiers.new('Rough', 'SUBSURF')
    sub.subdivision_type, sub.levels, sub.render_levels = 'SIMPLE', 5, 5
    tex = bpy.data.textures.new('DigFaceClods', 'CLOUDS')
    tex.noise_scale = 0.35
    disp = face.modifiers.new('Clods', 'DISPLACE')
    disp.texture, disp.strength, disp.texture_coords = tex, 0.35, 'GLOBAL'
    return face


def clutter(collection):
    """Ammunition boxes, sandbags and a spare shovel along the trench walls."""
    wood = W.principled('AmmoBox', (0.20, 0.15, 0.08), 0.85)
    sand = W.principled('TrenchBags', (0.25, 0.21, 0.13), 0.95)
    rng = np.random.default_rng(11)
    for i, (s, side, kind) in enumerate([(3.0, -1, 'box'), (3.6, -1, 'box'), (8.5, 1, 'bags'), (11.8, -1, 'box'),
                                         (13.0, 1, 'box'), (16.5, -1, 'bags'), (18.5, 1, 'box')]):
        p, d = along(LEG, s)
        q = p + lateral(d) * side * 1.15
        z = floor(q)
        if kind == 'box':
            for k in range(rng.integers(1, 3)):
                box = W.primitive('cube', collection, size=1.0, location=(q.x, q.y, z + 0.16 + 0.31 * k))
                box.scale = (0.55, 0.32, 0.3)
                box.rotation_euler.z = math.atan2(d.y, d.x) + rng.uniform(-0.25, 0.25)
                bev = box.modifiers.new('Bevel', 'BEVEL')
                bev.width, bev.segments = 0.03, 1
                W.with_material(box, wood)
        else:
            for k in range(5):
                bag = W.primitive('cube', collection, size=1.0,
                                  location=(q.x + d.x * (k % 3 - 1) * 0.62, q.y + d.y * (k % 3 - 1) * 0.62, z + 0.13 + 0.24 * (k // 3)))
                bag.scale = (0.6, 0.36, 0.24)
                bag.rotation_euler.z = math.atan2(d.y, d.x) + rng.uniform(-0.15, 0.15)
                bev = bag.modifiers.new('Round', 'BEVEL')
                bev.width, bev.segments = 0.1, 2
                W.with_material(bag, sand)


def spoil_throws(collection, origin, toward, starts, seed):
    """Clods of earth thrown from the shovel blade onto the berm."""
    rng = np.random.default_rng(seed)
    clod = W.principled('Clod', (0.22, 0.13, 0.07), 0.95)
    for k, f0 in enumerate(starts):
        for j in range(4):
            obj = W.primitive('ico_sphere', collection, subdivisions=1, radius=1.0)
            obj.name = f'Clod{seed}_{k}_{j}'
            W.with_material(obj, clod)
            size = rng.uniform(0.07, 0.15)
            dest = toward + Vector((rng.normal(0, 0.4), rng.normal(0, 0.4), 0.0))
            peak = rng.uniform(1.0, 1.6)
            frames = 9
            W.key(obj, 'scale', f0 - 1, (0.001,) * 3)
            for i in range(frames + 1):
                t = i / frames
                pos = origin.lerp(dest, t) + Vector((0, 0, peak * 4 * t * (1 - t)))
                W.key(obj, 'location', f0 + i, pos)
                W.key(obj, 'scale', f0 + i, (size, size, size * 0.8))
            W.key(obj, 'scale', f0 + frames + 8, (size, size, size * 0.5))
            W.key(obj, 'scale', f0 + frames + 9, (0.001,) * 3)


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world = W.new_collection('World')
    valley = W.build_valley(world)
    W.build_sky_and_light(sun_elevation=17.0, sun_azimuth=168.0, fog=0.0003, palette='golden')
    W.set_trench_progress(1.0)
    action = W.new_collection('Action')
    trench_head(action, HEAD_S)
    clutter(action)

    # the outpost has been hit: smoke drifts off the hilltop
    kx, ky = W.KNOLL
    W.smoke_plume(action, 'OutpostSmoke', (kx + 4, ky + 2, W.KNOLL_TOP + 0.5), -40, LAST + 40, 34.0, 12.0,
                  color=(0.30, 0.28, 0.27), drift=(14.0, 6.0), density=4.0, seed=2.0)
    W.smoke_plume(action, 'SlopeSmoke', (kx - 14, ky - 10, W.h1(kx - 14, ky - 10)), -20, LAST + 20, 16.0, 8.0,
                  color=(0.34, 0.31, 0.28), drift=(8.0, 4.0), density=3.5, seed=7.0)
    W.flash(action, 'Hit', (kx - 6, ky - 16, W.h1(kx - 6, ky - 16) + 1.5), [52], energy=1.2e6, radius=3.0, glow=25.0)
    W.smoke_plume(action, 'HitSmoke', (kx - 6, ky - 16, W.h1(kx - 6, ky - 16)), 52, LAST + 10, 14.0, 6.0,
                  color=(0.30, 0.27, 0.24), drift=(5.0, 3.0), density=5.0, fire_frames=6, seed=4.0)

    # a sentry crouched against the left wall just after the corner
    p, d = along(LEG, 6.5)
    q = p + lateral(d) * 1.05
    sentry = P.soldier(action, (q.x, q.y, floor(q)), math.atan2(d.y, d.x) - math.pi / 2 + 0.6, 'Sentry', 'rifle', seed=1)
    for f in (1, LAST):
        P.pose(sentry, f, spine=-12, shoulders=(30, 45), hips=(115, 125), knees=(-140, -135), height=0.28,
               spine_twist=6 * math.sin(f * 0.07))

    # a porter coming back down the trench along the right wall with a crate
    path = []
    for s in np.linspace(15.5, 10.5, 6):
        p, d = along(LEG, s)
        q = p - lateral(d) * 0.95
        path.append((q.x, q.y))
    porter = P.soldier(action, (0, 0, 0), 0.0, 'Porter', 'crate', seed=2)
    P.walk(porter, path, 1, LAST, carry=True, stride=22.0)

    # diggers at the trench head, and a rifleman watching over the parapet
    face, d = along(LEG, HEAD_S)
    n = lateral(d)
    yaw = math.atan2(d.y, d.x) - math.pi / 2
    for i, off in enumerate((0.75, -0.75)):
        q = face - d * 1.15 + n * off
        rig = P.soldier(action, (q.x, q.y, floor(q)), yaw + off * 1.05, f'Digger{i}', 'shovel', seed=3 + i)
        period, offset = 22, i * 11
        P.dig(rig, 1, LAST, period=period, offset=offset)
        # the load leaves the blade at the top of each stroke
        throws = [f for f in range(1, LAST) if ((f + offset) % period) == period // 4 + 1]
        side = 1 if off > 0 else -1
        blade = q + d * 0.7 + Vector((0, 0, floor(q) + 0.4))
        berm = q + n * side * (W.TRENCH_HALF_W + 1.0) - d * 0.4
        berm.z = W.h1(berm.x, berm.y, trenches=False) + 0.75
        spoil_throws(action, blade, berm, throws, seed=10 + i)
    q = face - d * 2.6 + n * 1.05
    watcher = P.soldier(action, (q.x, q.y, floor(q) + 0.35), yaw - 0.25, 'Watcher', 'rifle', seed=5)
    for f in (1, LAST):
        P.pose(watcher, f, spine=20, shoulders=(55, 62), hips=(-5, 10), spine_twist=-4 + 8 * f / LAST)

    # camera: eye level along the trench, easing out behind the diggers and
    # rising until its eye is just over the lip, diggers below, hill above
    eye = 1.62
    end_s = HEAD_S - 4.6
    hill = Vector((kx - 4.0, ky - 4.0, 0.0))
    keys = []
    for f in range(1, LAST + 1, 3):
        u = (f - 1) / (LAST - 1)
        ease = 1.0 - (1.0 - u) ** 1.8
        s = 1.2 + (end_s - 1.2) * ease
        p, dvec = along(LEG, s)
        rise = float(W.smoothstep(0.55, 1.0, u))
        p = p + lateral(dvec) * 0.35 * (1.0 - rise)
        cam = Vector((p.x, p.y, floor(p) + eye + 2.3 * rise))
        ahead, _ = along(LEG, s + 12.0)
        trench_aim = Vector((ahead.x, ahead.y, floor(ahead) + 1.4))
        flat = Vector((hill.x - cam.x, hill.y - cam.y, 0.0)).normalized()
        hill_aim = cam + flat * 50.0
        aim = trench_aim.lerp(hill_aim, float(W.smoothstep(0.4, 1.0, u)))
        keys.append((f, cam, aim, 20.0 - 4.0 * rise))
    C.camera_rig(keys)
    scene['shutter'] = 0.3
    return scene


if __name__ == '__main__':
    C.run(build, LAST, 'shot04')
