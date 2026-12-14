"""Thermopylae, 480 BC: seven continuous shots for a Shorts-length film.

Pick the shot with THERMO_SHOT=1..7, then run like the other shot scripts:

  THERMO_SHOT=4 blender -b --factory-startup --python tools/blender/thermopylae.py -- \\
      --out out/thermo/04 --res 1080 1920 --samples 16

  1 hook       a Spartan at the wall, slow push in on the helmet
  2 the army   the Persian column marching down the coast, from the air
  3 the pass   cliffs, sea and the shield wall across the strip
  4 the clash  Persians charge into the front rank; spears thrust
  5 the path   night, torches, the Persians cross the mountain path
  6 the choice dawn on Kolonos: most of the army marches away, a few stay
  7 the stand  the last defenders on the hill, the Persians closing in
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ancient_figure as A  # noqa: E402
import dbp_figure as F  # noqa: E402
import dbp_world as W  # noqa: E402
import shot_common as C  # noqa: E402
import thermo_world as T  # noqa: E402

SHOT = int(os.environ.get('THERMO_SHOT', '1'))
LAST = {1: 186, 2: 192, 3: 195, 4: 168, 5: 165, 6: 198, 7: 210}[SHOT]
G = T.h1


def world(palette, sun_el, sun_az, fog=0.0006, vegetation=True):
    W.clear_scene()
    col = W.new_collection('World')
    T.build_terrain(col)
    T.build_sea(col, LAST)
    T.build_wall(col)
    if vegetation:
        T.build_vegetation(col)
    sky = W.build_sky_and_light(sun_elevation=sun_el, sun_azimuth=sun_az, fog=fog, palette=palette)
    sky['drift'].default_value = 0.0
    sky['drift'].keyframe_insert('default_value', frame=1)
    sky['drift'].default_value = 0.002 * LAST
    sky['drift'].keyframe_insert('default_value', frame=LAST)
    return col, sky


def up(x, y, dz):
    return (x, y, G(x, y) + dz)


def rank_points(y, count, x_lo=None, x_hi=None, jitter=0.12, seed=0):
    rng = np.random.default_rng(seed)
    x_lo = float(T.cliff_x(y)) + 1.8 if x_lo is None else x_lo
    x_hi = float(T.coast_x(y)) - 4.5 if x_hi is None else x_hi
    xs = np.linspace(x_lo, x_hi, count)
    return [(x + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter)) for x in xs]


def phalanx(col, front_y=6.5, ranks=3, per_rank=24, skip=None, seed=1, name='Phalanx'):
    """Instanced ranks in front of the wall; `skip(x, y)` leaves room for rigged men."""
    pts = []
    for r in range(ranks):
        for p in rank_points(front_y - 1.15 * r, per_rank, seed=seed + r):
            if skip is None or not skip(*p):
                pts.append(p)
    return T.formation(col, pts, 0.0, 'hoplite', seed=seed, name=name)


def hoplite_line(col, xs, y, kit='wall', seed=0, prefix='H'):
    rigs = []
    for i, x in enumerate(xs):
        r = A.warrior(col, (x, y, G(x, y)), 0.0, f'{prefix}{i}', 'hoplite', kit, seed=seed + i)
        rigs.append(r)
    return rigs


# ------------------------------------------------------------ the shots
def shot1():
    col, sky = world('golden', 14, -55)
    hero_x, hero_y = 10.0, 6.5
    rigs = hoplite_line(col, [hero_x - 1.9, hero_x - 0.95, hero_x, hero_x + 0.95, hero_x + 1.9], hero_y, seed=3)
    hero = rigs[2]
    for i, r in enumerate(rigs):
        if r is hero:
            continue
        A.brace(r, 1, lean=0.6)
        A.brace(r, LAST, lean=0.7 + 0.1 * (i % 2))
    # the hero lowers his shield a little and turns his head toward the enemy
    F.pose(hero, 1, spine=4, shoulders=(40, 70), elbows=(80, 30), hips=(12, -6), knees=(-18, -8), head=8)
    F.pose(hero, 60, spine=4, shoulders=(40, 70), elbows=(80, 30), hips=(12, -6), knees=(-18, -8), head=8)
    F.pose(hero, 120, spine=7, shoulders=(48, 74), elbows=(84, 30), hips=(18, -8), knees=(-26, -10), head=-4,
           spine_twist=-6)
    F.pose(hero, LAST, spine=8, shoulders=(50, 75), elbows=(85, 30), hips=(20, -9), knees=(-28, -10), head=-6)
    phalanx(col, skip=lambda x, y: abs(x - hero_x) < 2.6 and y > 6.0, seed=2)
    T.build_column(col, 40.0, 420.0, 1, LAST, 6.0, seed=12)
    T.dust(col, 'Dust', (12, 30, 2), (20, 18, 3), density=0.03, end=LAST)
    C.camera_rig([(1, up(10.9, 9.9, 1.75), up(10.0, 6.5, 1.62), 55),
                  (LAST, up(10.45, 8.2, 1.68), up(10.0, 6.5, 1.6), 60)])
    return bpy.context.scene


def shot2():
    col, sky = world('day', 34, -50, fog=0.0009)
    T.build_column(col, 200.0, 960.0, 1, LAST, 9.0, abreast=11, spacing=1.5, seed=7)
    T.dust(col, 'Dust', (10, 560, 4), (20, 360, 5), density=0.012, end=LAST)
    C.camera_rig([(1, (78, 650, 52), (8, 470, 0), 30), (LAST, (62, 540, 40), (6, 390, 0), 30)], ground=G,
                 clearance=8)
    return bpy.context.scene


def shot3():
    col, sky = world('golden', 18, -50, fog=0.0007)
    phalanx(col, per_rank=24, seed=3)
    T.build_column(col, 45.0, 700.0, 1, LAST, 8.0, abreast=10, seed=8)
    T.dust(col, 'Dust', (12, 70, 3), (20, 40, 4), density=0.02, end=LAST)
    C.camera_rig([(1, (78, -40, 68), (8, 25, 2), 26), (LAST, (44, 34, 20), (8, 6, 1), 28)])
    return bpy.context.scene


def shot4():
    col, sky = world('golden', 18, -50, fog=0.0007)
    xs = [8.6 + 0.95 * i for i in range(8)]
    greeks = hoplite_line(col, xs, 6.5, seed=10)
    for i, g in enumerate(greeks):
        A.brace(g, 1)
        A.brace(g, 50)
        A.thrust(g, 54 + 3 * (i % 3), period=26 + 2 * (i % 2), count=4, reach=0.5)
    phalanx(col, skip=lambda x, y: 7.8 < x < 16.4 and y > 6.0, seed=4)
    # the charge: rigged Persians run in, hit the shields and are thrown back
    rng = np.random.default_rng(3)
    for i in range(8):
        x = 9.0 + 0.95 * i + rng.uniform(-0.3, 0.3)
        y0 = 20.0 + rng.uniform(0, 4)
        hit = 52 + int(rng.integers(0, 10))
        p = A.warrior(col, (x, y0, G(x, y0)), math.pi, f'P{i}', 'persian', 'wall', seed=20 + i)
        A.charge(p, [(x, y0), (x, 8.1)], 1, hit, G)
        # recoil: stagger back, some fall
        root = p['root']
        W.key(root, 'location', hit + 6, (x, 8.9, G(x, 8.9)))
        F.pose(p, hit + 6, spine=-14, shoulders=(30, 10), elbows=(60, 40), hips=(-10, 20), knees=(-20, -30), head=10)
        if i % 3 == 0:
            W.key(root, 'rotation_euler', hit + 4, (0.0, 0.0, -math.pi))
            W.key(root, 'rotation_euler', hit + 22, (-1.35, 0.0, -math.pi))
            W.key(root, 'location', hit + 22, (x, 10.0, G(x, 10.0) + 0.25))
            W.key(root, 'location', LAST, (x, 10.0, G(x, 10.0) + 0.25))
        else:
            W.key(root, 'location', hit + 26, (x, 9.8, G(x, 9.8)))
            A.brace(p, hit + 26, lean=0.8)
            W.key(root, 'location', hit + 48, (x, 8.3, G(x, 8.3)))
            A.brace(p, hit + 48, lean=1.0)
            W.key(root, 'location', LAST, (x, 8.6, G(x, 8.6)))
    T.build_column(col, 24.0, 300.0, 1, LAST, 7.0, abreast=11, spacing=1.3, seed=14)
    T.dust(col, 'Dust', (12, 12, 1.6), (14, 8, 2.2), density=0.05, end=LAST)
    C.camera_rig([(1, up(18.6, 13.0, 1.4), up(11.5, 7.2, 1.3), 24), (LAST, up(17.2, 11.4, 1.15), up(10.8, 6.8, 1.45), 24)])
    return bpy.context.scene


def shot5():
    col, sky = world('night', 22, 200, fog=0.0012)
    sky['sun'].data.energy = 0.4
    sky['sun'].data.color = (0.55, 0.66, 1.0)
    a, b = np.array(T.PATH[3]), np.array(T.PATH[4])     # (-138, 80) -> (-152, -10)
    d = (b - a) / np.linalg.norm(b - a)

    def at(s):
        p = a + d * s
        return float(p[0]), float(p[1])

    walkers = []
    for i in range(8):
        s0 = 30.0 - 2.3 * i
        p0, p1 = at(s0), at(s0 + 7.5)
        w = A.warrior(col, (*p0, G(*p0)), 0.0, f'N{i}', 'persian', 'march', seed=30 + i)
        A.march(w, [p0, p1], 1, LAST, G, stride=24.0)
        walkers.append(w)
        if i in (0, 3, 6):
            T.torch(col, w, f'Torch{i}', seed=i)
    cam0 = at(36.0)
    cam1 = at(41.5)
    C.camera_rig([(1, (cam0[0] + 1.2, cam0[1], G(*cam0) + 1.9), (*at(27.0), G(*at(27.0)) + 1.5), 30),
                  (LAST, (cam1[0] + 1.5, cam1[1], G(*cam1) + 1.7), (*at(33.0), G(*at(33.0)) + 1.5), 30)])
    return bpy.context.scene


def shot6():
    col, sky = world('dawn', 8, -35, fog=0.0008)
    kx, ky = T.KOLONOS
    top = G(kx, ky)
    leo = A.warrior(col, up(kx, ky, 0.0), math.radians(-45), 'Leonidas', 'hoplite', 'march', seed=1, commander=True)
    A.stand(leo, 1, head=6)
    A.stand(leo, 90, head=0, twist=-12)
    A.stand(leo, LAST, head=4, twist=6)
    rng = np.random.default_rng(6)
    for i, (dx, dy) in enumerate(((-2.2, 1.4), (-1.4, 2.6), (1.5, -2.0), (2.6, -1.1), (-3.2, -0.6), (0.4, -3.3),
                                  (-2.6, -2.6), (3.4, 0.9))):
        x, y = kx + dx, ky + dy
        yaw = math.atan2(-(kx - x), ky - y)          # face Leonidas
        r = A.warrior(col, up(x, y, 0.0), yaw, f'S{i}', 'hoplite', 'march', seed=40 + i)
        A.stand(r, 1, head=rng.uniform(-4, 4))
        A.stand(r, LAST, head=rng.uniform(-6, 6), twist=rng.uniform(-8, 8))
    # the rest of the army leaves south along the coast
    T.build_column(col, -300.0, -70.0, 1, LAST, 9.0, abreast=8, spacing=1.6, seed=15, kind='hoplite',
                   name='Departing')
    C.camera_rig([(1, up(kx + 4.2, ky + 4.6, 1.75), up(kx - 1.0, ky - 4.0, 1.35), 32),
                  (LAST, up(kx + 2.4, ky + 5.6, 1.7), up(kx - 1.6, ky - 3.6, 1.4), 32)])
    return bpy.context.scene


def shot7():
    col, sky = world('golden', 10, -40, fog=0.0008)
    kx, ky = T.KOLONOS
    pts = []
    for ring, (radius, n) in enumerate(((2.5, 8), (5.0, 16), (7.5, 22))):
        for k in range(n):
            a = k / n * math.tau + ring * 0.2
            pts.append((kx + radius * math.cos(a), ky + radius * math.sin(a)))
    yaws = [math.atan2(y - ky, x - kx) - math.pi / 2 for x, y in pts]
    T.formation(col, pts, yaws, 'hoplite', seed=5, name='LastStand')
    leo = A.warrior(col, (kx, ky, G(kx, ky)), 0.0, 'Leonidas', 'hoplite', 'wall', seed=1, commander=True)
    A.brace(leo, 1)
    A.thrust(leo, 30, period=30, count=5)
    # Persians close in from the north, over the wall, and from the south (the path)
    T.build_column(col, 2.0, 400.0, 1, LAST, 10.0, abreast=11, spacing=1.4, seed=16)
    T.build_column(col, -260.0, -64.0, 1, LAST, -10.0, abreast=9, spacing=1.4, seed=17, facing=0.0,
                   name='FromSouth')
    T.dust(col, 'Dust', (kx, ky, 4), (30, 30, 5), density=0.02, end=LAST)
    top = G(kx, ky)
    C.camera_rig([(1, (kx + 9.0, ky + 4.0, top + 3.0), (kx, ky, top + 1.4), 26),
                  (150, (kx + 60, ky + 40, top + 45), (kx, ky - 5, top), 26),
                  (LAST, (kx + 66, ky + 46, top + 52), (kx, ky - 6, top), 26)])
    return bpy.context.scene


if __name__ == '__main__':
    C.run({1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5, 6: shot6, 7: shot7}[SHOT], LAST, f'thermo{SHOT}')
