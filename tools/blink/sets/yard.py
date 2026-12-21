"""yard.py — the Blink family's back yard, opening through a garden gate onto a small park (docs/blink.md).

Season chapters 10, 14, 18, 20, 21, 26 (shotcraft/blink-season.json): bubbles, a windy day with a kite,
sports day, pigeons, "Grandpa at the park", first snow. Places and lighting: shotcraft/blink-sets/yard.json.

Layout (ground z = 0, the camera mostly at -y looking +y):
  back left   the house's back wall (x -24..-1.6, front face y 7.3) with the back door (x -7.5) and two windows
  back right  a white picket fence with an open gate (x 0.9..2.9) onto the park: trees, a lamp, houses, hills
  left half   swing set (seat x -2.8, y 4.4), picnic table (x -4.2, y -2.4), sandbox and slide by the left fence
  right half  park bench (x 3.7..7.9, y 3.85) under the big tree (trunk x 9.2, y 6.0) with a bird house and
              the gold letter on its roof, a kite caught in the canopy, pigeons on the grass, a football goal
              and training cones for sports day
Every moving thing hangs on a pivot empty so animate() only turns or moves empties.
"""
import math

import bpy
from mathutils import Euler, Vector

from kit import box, cone, cyl, empty, lerp, mat, prism, smooth, text  # noqa: F401  (kitchen.py puts kit on sys.path)

OFF = (0, 0, -50)
SWING_PIVOT = Vector((-2.8, 4.4, 7.55))
SEAT_TOP = 1.55
SWING_PERIOD = 2.4
SWING_DEG = 16.0
PIGEON_CENTER = Vector((3.8, 0.4, 0.0))   # yard-pigeons: the flock sits around this spot


def swing_angle(t):
    """The swing's angle in degrees at t seconds into a "swing" shot (+ swings the seat back, toward +y)."""
    return SWING_DEG * math.sin(2 * math.pi * t / SWING_PERIOD)


def swing_pose(t):
    """For the engine: (offset Vector, pitch degrees) to add to a person sitting on yard-swing at time t.
    The seat turns about the top bar (x axis through SWING_PIVOT); the sitter's base turns with it."""
    a = math.radians(swing_angle(t))
    base = Vector((SWING_PIVOT.x, SWING_PIVOT.y, 0.0))
    r = base - SWING_PIVOT
    rot = Vector((r.x, r.y * math.cos(a) - r.z * math.sin(a), r.y * math.sin(a) + r.z * math.cos(a)))
    return (SWING_PIVOT + rot) - base, swing_angle(t)


def ball(name, r, loc, m, seg=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(6, seg // 2))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def fx_list(shot):
    f = shot.get('setfx') or []
    return [f] if isinstance(f, str) else list(f)


# ---------------------------------------------------------------- build
def build(places, bible):
    W = {'swing_pose': swing_pose, 'swing_angle': swing_angle, 'swing_pivot': SWING_PIVOT.copy()}
    M = {
        'grass': mat('yard_grass', (0.3, 0.66, 0.2), 0.9),
        'grass2': mat('yard_grass2', (0.36, 0.73, 0.24), 0.9),
        'grass_far': mat('yard_grass_far', (0.33, 0.68, 0.22), 0.95),
        'stone': mat('yard_stone', (0.86, 0.82, 0.74), 0.8),
        'siding': mat('yard_siding', (0.99, 0.86, 0.56), 0.8),
        'siding_line': mat('yard_siding_line', (0.9, 0.74, 0.45), 0.8),
        'trim': mat('yard_trim', (0.98, 0.98, 0.95), 0.6),
        'roof': mat('yard_roof', (0.78, 0.3, 0.22), 0.75),
        'door': mat('yard_door', (0.2, 0.56, 0.78), 0.5),
        'glass': mat('yard_glass', (0.72, 0.9, 1.0), 0.1, emit=0.5),
        'knob': mat('yard_knob', (1.0, 0.8, 0.25), 0.3),
        'picket': mat('yard_picket', (0.98, 0.97, 0.93), 0.65),
        'wood': mat('yard_wood', (0.84, 0.55, 0.3), 0.6),
        'wood_d': mat('yard_wood_d', (0.52, 0.33, 0.18), 0.65),
        'bark': mat('yard_bark', (0.5, 0.32, 0.18), 0.85),
        'leaf1': mat('yard_leaf1', (0.3, 0.66, 0.24), 0.8),
        'leaf2': mat('yard_leaf2', (0.38, 0.75, 0.28), 0.8),
        'leaf3': mat('yard_leaf3', (0.26, 0.58, 0.22), 0.8),
        'red': mat('yard_red', (0.9, 0.22, 0.2), 0.45),
        'blue': mat('yard_blue', (0.22, 0.5, 0.92), 0.45),
        'yellow': mat('yard_yellow', (1.0, 0.8, 0.18), 0.45),
        'orange': mat('yard_orange', (1.0, 0.5, 0.12), 0.45),
        'chain': mat('yard_chain', (0.55, 0.57, 0.6), 0.35),
        'sand': mat('yard_sand', (0.98, 0.86, 0.58), 0.95),
        'snow': mat('yard_snow', (0.96, 0.98, 1.0), 0.7, emit=0.08, emit_color=(0.9, 0.95, 1.0)),
        'white': mat('yard_white', (0.97, 0.97, 0.97), 0.5),
        'dark': mat('yard_dark', (0.12, 0.12, 0.14), 0.5),
    }
    W['snow'] = []

    def snowcap(name, size, loc, parent=None, rot=(0, 0, 0)):
        o = box(name, size, loc, M['snow'], parent, bevel=min(0.12, min(size) * 0.45), rot=rot)
        o.hide_render = True
        W['snow'].append(o)
        return o

    # -------------------------------------------------------- ground, lawn stripes, the snow blanket
    box('yard_ground', (400, 400, 0.2), (0, 60, -0.1), M['grass_far'], bevel=0)
    for k in range(-7, 7):   # mown stripes over the yard
        box(f'yard_stripe{k}', (2.4, 20.5, 0.02), (k * 2.4 + 1.2, -2.85, 0.01), M['grass2' if k % 2 else 'grass'], bevel=0)
    snowcap('yard_snow_ground', (400, 400, 0.08), (0, 60, 0.035))
    # -------------------------------------------------------- stepping-stone path: door -> lawn -> gate -> park
    pts = [(-7.5, 6.0), (-7.5, 2.0), (1.9, 2.0), (1.9, 7.3), (1.9, 22.0)]
    k = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 1.3))
        for j in range(n):
            f = j / n
            jx = 0.12 * math.sin(k * 2.7)
            box(f'yard_stone{k}', (1.3 + 0.15 * math.sin(k), 1.05, 0.06), (lerp(x0, x1, f) + jx, lerp(y0, y1, f), 0.0),
                M['stone'], bevel=0.025, rot=(0, 0, math.radians(8 * math.sin(k * 1.9))))
            k += 1

    # -------------------------------------------------------- the house's back wall
    hx0, hx1, hy, hh = -24.0, -1.6, 7.3, 7.6
    box('yard_house', (hx1 - hx0, 10.0, hh), ((hx0 + hx1) / 2, hy + 5.0, hh / 2), M['siding'], bevel=0.05)
    for j in range(1, 12):   # siding boards
        box(f'yard_sideline{j}', (hx1 - hx0 + 0.02, 0.06, 0.07), ((hx0 + hx1) / 2, hy - 0.02, j * 0.62), M['siding_line'], bevel=0)
    box('yard_house_corner', (0.3, 0.3, hh), (hx1 - 0.1, hy - 0.05, hh / 2), M['trim'], bevel=0.04)
    box('yard_house_base', (hx1 - hx0, 0.3, 0.5), ((hx0 + hx1) / 2, hy - 0.08, 0.25), M['trim'], bevel=0.03)
    roof = prism('yard_roof', hx1 - hx0 + 1.2, 11.6, 4.2, ((hx0 + hx1) / 2, hy + 5.0, hh), M['roof'])
    box('yard_gutter', (hx1 - hx0 + 1.2, 0.3, 0.25), ((hx0 + hx1) / 2, hy - 0.75, hh + 0.05), M['trim'], bevel=0.05)
    # snow on the roof: a thin slab on the front slope
    sl = math.atan2(4.2, 5.8)
    snowcap('yard_snow_roof', (hx1 - hx0 + 1.3, 6.6, 0.22), ((hx0 + hx1) / 2, hy + 5.0 - 2.9, hh + 2.15), rot=(sl, 0, 0))
    box('yard_chimney', (1.4, 1.4, 3.6), (-15.0, hy + 3.4, hh + 3.2), mat('yard_brick', (0.75, 0.35, 0.25), 0.85), bevel=0.06)
    snowcap('yard_snow_chimney', (1.5, 1.5, 0.2), (-15.0, hy + 3.4, hh + 5.05))
    # back door with a little awning and a step
    dx = -7.5
    box('yard_doorframe', (2.7, 0.3, 4.75), (dx, hy - 0.08, 2.38), M['trim'], bevel=0.05)
    box('yard_door', (2.2, 0.2, 4.4), (dx, hy - 0.2, 2.2), M['door'], bevel=0.05)
    box('yard_door_win', (1.3, 0.06, 1.2), (dx, hy - 0.32, 3.35), M['glass'], bevel=0.04)
    for j, zz in enumerate((1.25, 2.05)):
        box(f'yard_door_panel{j}', (1.4, 0.06, 0.6), (dx, hy - 0.32, zz), mat('yard_door_p', (0.16, 0.46, 0.66), 0.5), bevel=0.03)
    box('yard_door_knob', (0.22, 0.2, 0.22), (dx + 0.75, hy - 0.4, 2.3), M['knob'], bevel=0.08)
    box('yard_step', (2.8, 1.3, 0.3), (dx, hy - 0.65, 0.15), M['stone'], bevel=0.05)
    box('yard_awning', (3.4, 1.4, 0.22), (dx, hy - 0.6, 5.15), M['red'], bevel=0.06, rot=(math.radians(-14), 0, 0))
    snowcap('yard_snow_awning', (3.4, 1.3, 0.14), (dx, hy - 0.6, 5.32), rot=(math.radians(-14), 0, 0))
    box('yard_lamp_door', (0.4, 0.3, 0.6), (dx - 1.75, hy - 0.25, 4.3), mat('yard_lamp_w', (1.0, 0.92, 0.6), 0.3, emit=1.5), bevel=0.08)
    # two windows with shutters and flower boxes
    for j, wx in enumerate((-13.0, -3.9)):
        box(f'yard_win{j}_frame', (2.7, 0.3, 2.5), (wx, hy - 0.08, 4.4), M['trim'], bevel=0.05)
        box(f'yard_win{j}', (2.3, 0.2, 2.1), (wx, hy - 0.15, 4.4), M['glass'], bevel=0.02)
        box(f'yard_win{j}_v', (0.12, 0.1, 2.1), (wx, hy - 0.27, 4.4), M['trim'], bevel=0)
        box(f'yard_win{j}_h', (2.3, 0.1, 0.12), (wx, hy - 0.27, 4.4), M['trim'], bevel=0)
        box(f'yard_win{j}_curt', (0.7, 0.05, 1.9), (wx - 0.75, hy - 0.08, 4.45), mat('yard_curt', (1.0, 0.75, 0.75), 0.9), bevel=0)
        for s in (-1, 1):
            box(f'yard_win{j}_sh{s}', (0.6, 0.15, 2.4), (wx + s * 1.7, hy - 0.12, 4.4), M['door'], bevel=0.04)
        box(f'yard_win{j}_box', (2.6, 0.6, 0.5), (wx, hy - 0.4, 2.95), M['wood'], bevel=0.05)
        snowcap(f'yard_snow_winbox{j}', (2.6, 0.62, 0.12), (wx, hy - 0.4, 3.24))

    # -------------------------------------------------------- picket fences (back right with the gate, two sides)
    W['flowers'] = []
    W['sway'] = []          # (pivot, amplitude deg, speed, phase)

    def picket_run(name, x0, y0, x1, y1, h=2.6, gap=None):
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        n = int(L / 0.62)
        for j in range(n + 1):
            d = j * L / n
            x, y = x0 + ux * d, y0 + uy * d
            if gap and gap[0] - 0.2 < x < gap[1] + 0.2 and abs(uy) < 0.1:
                continue
            box(f'{name}_p{j}', (0.34, 0.14, h), (x, y, h / 2), M['picket'], bevel=0.05, rot=(0, 0, ang))
            box(f'{name}_t{j}', (0.24, 0.13, 0.24), (x, y, h + 0.02), M['picket'], bevel=0.0, rot=(math.radians(45), 0, ang))
        segs = [(0.0, L)]
        if gap and abs(uy) < 0.1:
            segs = [(0.0, gap[0] - x0), (gap[1] - x0, L)]
        for si, (a, b) in enumerate(segs):
            mid = (a + b) / 2
            for zz in (0.75, 1.85):
                box(f'{name}_rail{si}_{zz}', (b - a, 0.1, 0.22), (x0 + ux * mid, y0 + uy * mid + 0.1, zz), M['picket'], bevel=0.03,
                    rot=(0, 0, ang))
            snowcap(f'yard_snow_{name}{si}', (b - a, 0.24, 0.12), (x0 + ux * mid, y0 + uy * mid, h + 0.12), rot=(0, 0, ang))

    picket_run('yard_fence_back', -1.6, 7.35, 24.0, 7.35, gap=(0.9, 2.9))
    picket_run('yard_fence_l', -15.5, 7.2, -15.5, -10.0)
    picket_run('yard_fence_r', 15.5, 7.2, 15.5, -10.0)
    for s, gx in ((-1, 0.75), (1, 3.05)):   # gate posts with ball caps
        box(f'yard_gatepost{s}', (0.42, 0.42, 3.2), (gx, 7.35, 1.6), M['picket'], bevel=0.06)
        ball(f'yard_gatecap{s}', 0.28, (gx, 7.35, 3.4), M['picket'], 12)
    gate = empty('yard_gate_hinge', (3.0, 7.35, 0))
    gate.rotation_euler = (0, 0, math.radians(-110))
    for j in range(4):
        box(f'yard_gate_p{j}', (0.3, 0.12, 2.3), (-0.3 - j * 0.5, 0, 1.25), M['picket'], gate, bevel=0.04)
    for zz in (0.7, 1.8):
        box(f'yard_gate_r{zz}', (1.9, 0.1, 0.2), (-1.05, 0.08, zz), M['picket'], gate, bevel=0.03)
    W['gate'] = gate

    # -------------------------------------------------------- the big tree (canopy sways), bird house + letter, kite
    tx, ty = 9.2, 6.0
    box('yard_trunk', (1.5, 1.5, 8.6), (tx, ty, 4.3), M['bark'], bevel=0.3)
    for j, (rx, ry, rz) in enumerate([(0.9, 0.2, 25), (-0.8, 0.5, -40), (0.1, -0.85, 120)]):
        box(f'yard_root{j}', (1.3, 0.7, 0.6), (tx + rx, ty + ry, 0.25), M['bark'], bevel=0.2, rot=(0, 0, math.radians(rz)))
    box('yard_branch0', (0.7, 0.7, 4.0), (tx - 1.4, ty - 0.5, 7.6), M['bark'], bevel=0.2, rot=(math.radians(-15), math.radians(-38), 0))
    box('yard_branch1', (0.7, 0.7, 3.6), (tx + 1.2, ty + 0.3, 7.9), M['bark'], bevel=0.2, rot=(0, math.radians(35), 0))
    canopy = empty('yard_canopy', (tx, ty, 7.6))
    W['canopy'] = canopy
    W['sway'].append((canopy, 5.0, 1.7, 0.0))
    blobs = [((0, 0.2, 3.1), (5.4, 5.0, 3.8), 'leaf2'), ((-2.8, -1.2, 1.9), (3.9, 3.6, 3.0), 'leaf1'),
             ((2.6, 0.2, 2.0), (3.8, 3.8, 3.1), 'leaf1'), ((-1.0, -2.1, 4.0), (3.4, 3.1, 2.8), 'leaf3'),
             ((0.9, 1.8, 4.7), (3.4, 3.2, 2.6), 'leaf1'), ((-3.7, 0.9, 3.1), (2.8, 2.8, 2.6), 'leaf3'),
             ((1.6, -1.8, 1.4), (2.8, 2.6, 2.2), 'leaf3'), ((0.0, 0.0, 6.0), (3.0, 3.0, 2.0), 'leaf2')]
    for j, (o, s, m) in enumerate(blobs):
        box(f'yard_leaves{j}', s, o, M[m], canopy, bevel=0.7)
        snowcap(f'yard_snow_leaves{j}', (s[0] * 0.8, s[1] * 0.8, 0.35), (o[0], o[1], o[2] + s[2] / 2 + 0.05), canopy)
    # bird house nailed to the trunk's front; the gold letter sits on its roof
    by = ty - 0.75 - 0.5
    bh = box('yard_birdhouse', (1.1, 0.95, 1.2), (tx, by, 4.5), mat('yard_bh', (0.4, 0.72, 0.95), 0.6), bevel=0.06)
    prism('yard_bh_roof', 1.5, 1.35, 0.6, (tx, by, 5.1), M['red'], rot=(0, 0, 0))
    cyl('yard_bh_hole', 0.24, 0.06, (tx, by - 0.48, 4.65), M['dark'], 16, rot=(math.radians(90), 0, 0))
    box('yard_bh_perch', (0.08, 0.4, 0.08), (tx, by - 0.65, 4.3), M['wood_d'], bevel=0)
    snowcap('yard_snow_bh', (1.5, 0.9, 0.14), (tx, by, 5.6))
    lc = tuple(bible['series']['letterColor'])
    W['letter'] = text('yard_letter', 'G', (tx, by - 0.05, 6.05), 0.75, lc, extrude=0.06, emit=0.8)
    W['birdhouse'] = bh
    # kite caught in the front-left of the canopy, tail hanging
    kite = empty('yard_kite', (12.4, 4.2, 9.3))
    kite.rotation_euler = (0, math.radians(-18), 0)
    W['kite'] = kite
    W['kite_home'] = kite.location.copy()
    box('yard_kite_sail', (1.5, 0.06, 1.5), (0, 0, 0), M['red'], kite, bevel=0.03, rot=(0, math.radians(45), 0))
    box('yard_kite_sail2', (0.75, 0.08, 0.75), (0, -0.02, 0), M['yellow'], kite, bevel=0.02, rot=(0, math.radians(45), 0))
    box('yard_kite_stick_v', (0.06, 0.1, 2.1), (0, -0.05, 0), M['wood_d'], kite, bevel=0)
    box('yard_kite_stick_h', (2.1, 0.1, 0.06), (0, -0.05, 0), M['wood_d'], kite, bevel=0)
    W['kite_tail'] = []
    bows = [M['blue'], M['yellow'], M['red'], M['blue'], M['yellow']]
    for j in range(5):
        o = box(f'yard_kite_bow{j}', (0.36, 0.06, 0.2), (0, 0, -1.25 - j * 0.55), bows[j], kite, bevel=0.02,
                rot=(0, math.radians(20 * (-1) ** j), 0))
        W['kite_tail'].append(o)
    box('yard_kite_tail', (0.03, 0.03, 2.9), (0, 0, -2.4), M['dark'], kite, bevel=0)

    # -------------------------------------------------------- park bench under the tree
    bx0, bx1, bcy = 3.7, 7.9, 3.85
    bcx = (bx0 + bx1) / 2
    for j in range(3):   # seat slats, top at 1.55
        box(f'yard_bench_slat{j}', (bx1 - bx0, 0.4, 0.14), (bcx, bcy - 0.45 + j * 0.45, SEAT_TOP - 0.07), M['wood'], bevel=0.03)
    for j in range(3):   # back slats
        box(f'yard_bench_back{j}', (bx1 - bx0, 0.14, 0.38), (bcx, bcy + 0.62, 2.0 + j * 0.5), M['wood'], bevel=0.03,
            rot=(math.radians(-8), 0, 0))
    for s in (-1, 1):   # cast-iron ends (seat level only, no armrests)
        ex = bcx + s * ((bx1 - bx0) / 2 - 0.35)
        box(f'yard_bench_leg{s}a', (0.22, 0.22, SEAT_TOP - 0.14), (ex, bcy - 0.45, (SEAT_TOP - 0.14) / 2), M['dark'], bevel=0.04)
        box(f'yard_bench_leg{s}b', (0.22, 0.22, 3.3), (ex, bcy + 0.5, 1.65), M['dark'], bevel=0.04, rot=(math.radians(-8), 0, 0))
        box(f'yard_bench_leg{s}c', (0.2, 1.2, 0.2), (ex, bcy, SEAT_TOP - 0.25), M['dark'], bevel=0.04)
    snowcap('yard_snow_bench_back', (bx1 - bx0, 0.3, 0.12), (bcx, bcy + 0.82, 3.28))
    snowcap('yard_snow_bench_seat', (0.9, 1.2, 0.1), (bx1 - 0.55, bcy, SEAT_TOP + 0.05))   # the empty end only
    # a bin and a lamp post beside the bench
    cyl('yard_bin', 0.5, 1.6, (bx0 - 1.0, 4.9, 0.8), mat('yard_bin_g', (0.2, 0.55, 0.35), 0.5), 16)
    cyl('yard_bin_rim', 0.56, 0.14, (bx0 - 1.0, 4.9, 1.62), M['dark'], 16)

    # -------------------------------------------------------- swing set: one swing rocks on the top bar
    sx = SWING_PIVOT.x
    sy = SWING_PIVOT.y
    top = SWING_PIVOT.z
    half = 3.0
    box('yard_swing_bar', (2 * half + 0.6, 0.4, 0.4), (sx, sy, top + 0.1), M['red'], bevel=0.08)
    snowcap('yard_snow_swingbar', (2 * half + 0.6, 0.42, 0.14), (sx, sy, top + 0.37))
    spread = 1.9
    lean = math.atan2(spread, top)
    legL = math.hypot(spread, top)
    for s in (-1, 1):
        lx = sx + s * half
        for d in (-1, 1):
            box(f'yard_swing_leg{s}{d}', (0.3, 0.3, legL), (lx, sy + d * spread / 2, top / 2), M['blue'], bevel=0.06,
                rot=(-d * lean, 0, 0))
        box(f'yard_swing_brace{s}', (0.2, 2.0, 0.2), (lx, sy, 2.4), M['blue'], bevel=0.04)
    piv = empty('yard_swing_pivot', tuple(SWING_PIVOT))
    W['swing'] = piv
    chain_len = top - SEAT_TOP
    for s in (-1, 1):
        cx = s * 1.75   # outside the sitter's arms so the chains read
        for j in range(int(chain_len / 0.32)):   # chain links
            box(f'yard_swing_link{s}_{j}', (0.1, 0.16, 0.3) if j % 2 else (0.16, 0.1, 0.3), (cx, 0, -0.2 - j * 0.32), M['chain'], piv, bevel=0.03)
        cyl(f'yard_swing_hook{s}', 0.14, 0.34, (cx, 0, -0.02), M['chain'], 8, piv, rot=(math.radians(90), 0, 0))
        box(f'yard_swing_clip{s}', (0.3, 0.5, 0.3), (cx, 0, -chain_len + 0.05), M['chain'], piv, bevel=0.06)
    box('yard_swing_seat', (3.8, 1.1, 0.2), (0, 0, -chain_len - 0.1), M['yellow'], piv, bevel=0.06)

    # -------------------------------------------------------- picnic table (top 2.75) with two bench seats (top 1.55)
    px, py = -4.2, -2.4
    PT = 2.75
    for j in range(4):
        box(f'yard_pt_top{j}', (4.2, 0.56, 0.2), (px, py - 0.87 + j * 0.58, PT - 0.1), M['wood'], bevel=0.03)
    for s in (-1, 1):
        box(f'yard_pt_seat{s}', (4.2, 1.0, 0.16), (px, py + s * 1.85, SEAT_TOP - 0.08), M['wood'], bevel=0.04)
        for ex in (-1.55, 1.55):
            box(f'yard_pt_leg{s}{ex}', (0.24, 0.24, 3.1), (px + ex, py + s * 0.95, 1.35), M['wood_d'], bevel=0.04,
                rot=(s * math.radians(-32), 0, 0))
    for ex in (-1.55, 1.55):
        box(f'yard_pt_cross{ex}', (0.22, 4.6, 0.22), (px + ex, py, 1.05), M['wood_d'], bevel=0.04)
    snowcap('yard_snow_pt', (4.2, 2.3, 0.14), (px, py, PT + 0.07))
    # a jug and cups on the table
    cyl('yard_pt_jug', 0.32, 0.8, (px - 1.2, py - 0.2, PT + 0.4), mat('yard_lemon', (1.0, 0.9, 0.35), 0.2), 16)
    for j, cc in enumerate((M['red'], M['blue'])):
        cyl(f'yard_pt_cup{j}', 0.17, 0.4, (px + 0.6 + j * 0.8, py - 0.4, PT + 0.2), cc, 12)

    # -------------------------------------------------------- sandbox and slide by the left fence
    sbx, sby = -11.4, -2.6
    for s in (-1, 1):
        box(f'yard_sb_x{s}', (3.4, 0.3, 0.55), (sbx, sby + s * 1.55, 0.27), M['red'], bevel=0.05)
        box(f'yard_sb_y{s}', (0.3, 3.4, 0.55), (sbx + s * 1.55, sby, 0.27), M['red'], bevel=0.05)
    box('yard_sb_sand', (2.9, 2.9, 0.35), (sbx, sby, 0.17), M['sand'], bevel=0.1)
    cone('yard_sb_pail', 0.3, 0.38, 0.55, (sbx + 0.6, sby - 0.3, 0.6), M['blue'], 12)
    box('yard_sb_spade', (0.12, 0.6, 0.06), (sbx - 0.5, sby + 0.4, 0.4), M['yellow'], bevel=0.02, rot=(0, 0, 0.6))
    box('yard_sb_castle', (0.6, 0.6, 0.5), (sbx - 0.4, sby - 0.5, 0.55), M['sand'], bevel=0.1)
    slx, sly = -12.6, 3.2
    box('yard_slide_deck', (1.8, 1.8, 0.2), (slx, sly + 1.0, 3.2), M['yellow'], bevel=0.05)
    for ox in (-0.8, 0.8):
        for oy in (0.2, 1.8):
            box(f'yard_slide_post{ox}{oy}', (0.2, 0.2, 4.4), (slx + ox, sly + oy, 2.2), M['blue'], bevel=0.04)
    sl_len = math.hypot(3.0, 4.6)
    sl_a = math.atan2(3.0, 4.6)
    box('yard_slide_chute', (1.4, sl_len, 0.12), (slx, sly - 1.2 - 0.9, 1.65), M['orange'], bevel=0.04, rot=(-sl_a, 0, 0))
    for s in (-1, 1):
        box(f'yard_slide_lip{s}', (0.12, sl_len, 0.35), (slx + s * 0.72, sly - 1.2 - 0.9, 1.85), M['orange'], bevel=0.03,
            rot=(-sl_a, 0, 0))
    for j in range(4):
        box(f'yard_slide_rung{j}', (1.5, 0.12, 0.12), (slx, sly + 1.9, 0.7 + j * 0.75), M['blue'], bevel=0.02)
    snowcap('yard_snow_slide', (1.8, 1.8, 0.14), (slx, sly + 1.0, 3.37))

    # -------------------------------------------------------- football goal and training cones (sports day)
    goal = empty('yard_goal', (9.8, -2.2, 0))
    goal.rotation_euler = (0, 0, math.radians(-60))
    gw, gh, gd = 2.1, 2.8, 1.6
    for s in (-1, 1):
        box(f'yard_goal_post{s}', (0.22, 0.22, gh), (s * gw, 0, gh / 2), M['white'], goal, bevel=0.06)
        box(f'yard_goal_back{s}', (0.1, 0.1, gh * 0.75), (s * gw, gd, gh * 0.375), M['white'], goal, bevel=0.02)
        box(f'yard_goal_side{s}', (0.1, gd, 0.1), (s * gw, gd / 2, gh * 0.75), M['white'], goal, bevel=0.02,
            rot=(math.atan2(gh * 0.25, gd), 0, 0))
    box('yard_goal_bar', (2 * gw + 0.22, 0.22, 0.22), (0, 0, gh), M['white'], goal, bevel=0.06)
    snowcap('yard_snow_goal', (2 * gw + 0.3, 0.3, 0.12), (0, 0, gh + 0.16), goal)
    netm = mat('yard_net', (0.95, 0.95, 0.95), 0.8)
    for j in range(9):   # net strings: verticals across the back, horizontals
        box(f'yard_net_v{j}', (0.04, 0.04, gh * 0.75), (-gw + j * gw / 4, gd, gh * 0.375), netm, goal, bevel=0)
    for j in range(5):
        box(f'yard_net_h{j}', (2 * gw, 0.04, 0.04), (0, gd, 0.25 + j * 0.45), netm, goal, bevel=0)
    W['ball_home'] = Vector((8.1, -1.0, 0.42))
    W['ball'] = ball('yard_ball', 0.42, tuple(W['ball_home']), M['white'], 16)
    for j, (a, b) in enumerate([(0, 0), (1.2, 0.7), (-1.1, 1.4), (2.4, -0.4), (0.4, -1.3)]):
        d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
        o = box(f'yard_ball_patch{j}', (0.22, 0.22, 0.06), tuple(d * 0.4), M['dark'], W['ball'], bevel=0.02)
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    for j, (cx, cy) in enumerate(((-0.4, -4.5), (1.6, -4.8), (3.6, -4.5), (5.6, -4.8))):
        cone(f'yard_cone{j}', 0.38, 0.06, 0.8, (cx, cy, 0.4), M['orange'], 12)
        box(f'yard_cone_base{j}', (0.85, 0.85, 0.08), (cx, cy, 0.04), M['orange'], bevel=0.02)

    # -------------------------------------------------------- pigeons on the grass by the bench
    W['pigeons'] = []
    grey = mat('yard_pg_grey', (0.58, 0.6, 0.7), 0.7)
    grey_l = mat('yard_pg_light', (0.72, 0.74, 0.82), 0.7)
    neck_m = mat('yard_pg_neck', (0.35, 0.62, 0.55), 0.35)
    wing_m = mat('yard_pg_wing', (0.5, 0.52, 0.62), 0.7)
    foot_m = mat('yard_pg_foot', (0.95, 0.45, 0.45), 0.6)
    eye_m = mat('yard_pg_eye', (1.0, 0.55, 0.15), 0.4)
    spots = [(2.2, -0.7, 20), (1.9, 0.7, -10), (2.7, 1.8, 60), (4.6, 2.0, 150), (5.8, 1.2, 200),
             (5.7, -0.3, 170), (4.6, -1.3, 240), (3.3, -1.6, -60)]
    for i, (x, y, yaw) in enumerate(spots):
        r = empty(f'yard_pg{i}', (x, y, 0))
        r.rotation_euler = (0, 0, math.radians(yaw))
        r.scale = (1.15, 1.15, 1.15)
        n = f'yard_pg{i}'
        box(f'{n}_body', (0.8, 0.5, 0.48), (0, 0, 0.58), grey, r, bevel=0.16)
        box(f'{n}_chest', (0.4, 0.46, 0.46), (0.28, 0, 0.64), grey_l, r, bevel=0.14)
        box(f'{n}_tail', (0.42, 0.36, 0.1), (-0.52, 0, 0.66), wing_m, r, bevel=0.03, rot=(0, math.radians(-15), 0))
        box(f'{n}_tailtip', (0.1, 0.37, 0.11), (-0.7, 0, 0.71), M['dark'], r, bevel=0.02, rot=(0, math.radians(-15), 0))
        neck = empty(f'{n}_neck', (0.36, 0, 0.78), r)
        box(f'{n}_neckband', (0.28, 0.36, 0.3), (0.04, 0, 0.08), neck_m, neck, bevel=0.08)
        box(f'{n}_head', (0.34, 0.3, 0.3), (0.12, 0, 0.3), grey, neck, bevel=0.1)
        box(f'{n}_beak', (0.16, 0.08, 0.08), (0.34, 0, 0.27), M['dark'], neck, bevel=0.02)
        for s in (-1, 1):
            box(f'{n}_eye{s}', (0.07, 0.04, 0.07), (0.19, s * 0.15, 0.36), eye_m, neck, bevel=0.0)
        legs = []
        for s in (-1, 1):
            legs.append(box(f'{n}_leg{s}', (0.07, 0.07, 0.36), (0.05, s * 0.1, 0.18), foot_m, r, bevel=0))
            legs.append(box(f'{n}_foot{s}', (0.22, 0.12, 0.04), (0.1, s * 0.1, 0.02), foot_m, r, bevel=0))
        wings = []
        for s in (-1, 1):
            h = empty(f'{n}_hinge{s}', (-0.02, s * 0.24, 0.76), r)
            box(f'{n}_wing{s}', (0.62, 0.55, 0.06), (-0.05, s * 0.27, 0), wing_m, h, bevel=0.02)
            for b in (0, 1):
                box(f'{n}_bar{s}{b}', (0.06, 0.4, 0.07), (-0.12 - b * 0.16, s * 0.27, 0.005), M['dark'], h, bevel=0)
            wings.append((h, s))
        W['pigeons'].append(dict(root=r, neck=neck, wings=wings, legs=legs, home=Vector((x, y, 0)), yaw=math.radians(yaw)))

    # -------------------------------------------------------- flowers and bushes (sway in the wind)
    fcols = [(1.0, 0.35, 0.45), (1.0, 0.8, 0.2), (0.75, 0.45, 1.0), (1.0, 0.55, 0.2), (1.0, 1.0, 1.0), (0.35, 0.6, 1.0)]
    fm = [mat(f'yard_flower{j}', c, 0.5) for j, c in enumerate(fcols)]
    stem = mat('yard_stem', (0.25, 0.6, 0.2), 0.7)
    fk = 0
    beds = [(-22.5, -9.3, 6.55), (-5.4, -2.2, 6.55), (3.6, 8.0, 6.75), (10.6, 15.0, 6.75), (-15.0, -11.0, -6.0)]
    for x0, x1, yy in beds:
        if yy > 0:
            box(f'yard_bed{fk}', (x1 - x0 + 0.6, 1.1, 0.22), ((x0 + x1) / 2, yy, 0.1), mat('yard_soil', (0.45, 0.3, 0.2), 0.95), bevel=0.05)
        n = int((x1 - x0) / 0.75)
        for j in range(n + 1):
            x = x0 + j * (x1 - x0) / max(1, n)
            y = yy + 0.25 * math.sin(fk * 1.7)
            hgt = 0.9 + 0.35 * ((fk * 7) % 5) / 5
            p = empty(f'yard_fl{fk}', (x, y, 0.15))
            box(f'yard_fl{fk}_stem', (0.08, 0.08, hgt), (0, 0, hgt / 2), stem, p, bevel=0)
            box(f'yard_fl{fk}_leaf', (0.3, 0.06, 0.14), (0.12, 0, hgt * 0.45), stem, p, bevel=0.02, rot=(0, math.radians(-30), 0))
            head = box(f'yard_fl{fk}_head', (0.42, 0.42, 0.22), (0, 0, hgt + 0.06), fm[fk % len(fm)], p, bevel=0.1,
                       rot=(math.radians(-20), 0, math.radians(30 * fk)))
            box(f'yard_fl{fk}_mid', (0.16, 0.16, 0.12), (0, -0.05, hgt + 0.18), M['yellow'] if fk % len(fm) != 1 else M['orange'], p, bevel=0.04)
            W['flowers'].append(p)
            W['sway'].append((p, 16, 3.1, fk * 0.9))
            fk += 1
    bushes = [(-14.2, 5.2, 2.6), (-14.0, 0.8, 2.2), (-14.3, -4.5, 2.4), (14.2, 4.6, 2.5), (14.0, 0.2, 2.2), (14.3, -4.8, 2.6),
              (-0.4, 6.3, 1.8), (-20.0, 6.0, 2.4), (-10.0, 6.2, 1.6)]
    for j, (x, y, s) in enumerate(bushes):
        p = empty(f'yard_bush{j}', (x, y, 0))
        box(f'yard_bush{j}_a', (s * 1.2, s, s * 0.9), (0, 0, s * 0.45), M['leaf1' if j % 2 else 'leaf3'], p, bevel=0.5)
        box(f'yard_bush{j}_b', (s * 0.8, s * 0.8, s * 0.6), (0.2 * s, -0.1 * s, s * 0.95), M['leaf2'], p, bevel=0.35)
        snowcap(f'yard_snow_bush{j}', (s * 0.9, s * 0.7, 0.2), (0.1 * s, -0.05 * s, s * 1.27), p)
        W['sway'].append((p, 8, 2.3, j * 1.3))

    # -------------------------------------------------------- the park beyond the gate, far houses, hills, clouds
    def tree(name, x, y, s, leaf='leaf1'):
        box(f'{name}_trunk', (0.9 * s, 0.9 * s, 4.5 * s), (x, y, 2.25 * s), M['bark'], bevel=0.15)
        p = empty(f'{name}_top', (x, y, 4.3 * s))
        box(f'{name}_c0', (4.2 * s, 4.0 * s, 3.2 * s), (0, 0, 0.8 * s), M[leaf], p, bevel=0.6 * s)
        box(f'{name}_c1', (3.0 * s, 2.8 * s, 2.4 * s), (0.3 * s, -0.2 * s, 2.6 * s), M['leaf2'], p, bevel=0.5 * s)
        snowcap(f'yard_snow_{name}', (3.0 * s, 2.6 * s, 0.3 * s), (0.3 * s, -0.2 * s, 3.85 * s), p)
        W['sway'].append((p, 4, 1.5, x * 0.3))

    for j, (x, y, s, lf) in enumerate([(5.5, 13.0, 1.1, 'leaf1'), (13.5, 11.0, 1.3, 'leaf3'), (-0.5, 17.0, 1.2, 'leaf3'),
                                       (9.0, 20.0, 1.4, 'leaf1'), (20.0, 15.0, 1.5, 'leaf1'), (-8.0, 24.0, 1.6, 'leaf1'),
                                       (-30.0, 10.0, 1.5, 'leaf3'), (-28.0, -2.0, 1.4, 'leaf1'), (24.0, 2.0, 1.4, 'leaf3'),
                                       (26.0, -6.0, 1.2, 'leaf1'), (-22.0, -8.0, 1.3, 'leaf3'), (30.0, 24.0, 1.8, 'leaf3')]):
        tree(f'yard_ptree{j}', x, y, s, lf)
    box('yard_lamp_post', (0.3, 0.3, 6.0), (6.8, 9.8, 3.0), M['dark'], bevel=0.05)
    box('yard_lamp_head', (0.7, 0.7, 0.8), (6.8, 9.8, 6.3), mat('yard_lamp_glow', (1.0, 0.95, 0.7), 0.3, emit=1.2), bevel=0.1)
    box('yard_lamp_cap', (0.9, 0.9, 0.2), (6.8, 9.8, 6.8), M['dark'], bevel=0.05)
    for j in range(2):   # a park bench and a duck pond beyond the fence
        box(f'yard_pbench{j}', (3.0, 0.9, 0.15), (11.0 + j * 0.0, 12.5 + j * 0.65, 1.5 + j * 0.6), M['wood'], bevel=0.03)
    cyl('yard_pond', 3.6, 0.06, (16.5, 19.0, 0.04), mat('yard_water', (0.35, 0.7, 0.95), 0.1, emit=0.15), 24)
    W['pond_ice'] = snowcap('yard_snow_pond', (7.0, 6.0, 0.08), (16.5, 19.0, 0.1))
    house_cols = [(0.95, 0.65, 0.55), (0.6, 0.8, 0.95), (0.98, 0.9, 0.6), (0.7, 0.9, 0.7), (0.95, 0.78, 0.9), (0.9, 0.9, 0.95)]
    roof_cols = [(0.5, 0.3, 0.6), (0.85, 0.35, 0.25), (0.3, 0.45, 0.75), (0.75, 0.3, 0.25)]
    for j in range(11):
        x = -45 + j * 10 + 2.5 * math.sin(j * 1.9)
        y = 34 + 4 * math.sin(j * 1.3)
        w, d, h = 7 + 1.5 * math.sin(j), 6, 5 + 1.5 * ((j * 3) % 4) / 3
        box(f'yard_far{j}', (w, d, h), (x, y, h / 2), mat(f'yard_farc{j % 6}', house_cols[j % 6], 0.85), bevel=0.15)
        prism(f'yard_farroof{j}', w + 0.8, d + 0.8, 2.6, (x, y, h), mat(f'yard_farr{j % 4}', roof_cols[j % 4], 0.8))
        box(f'yard_farwin{j}', (1.4, 0.1, 1.2), (x - w * 0.2, y - d / 2 - 0.05, h * 0.55), M['glass'], bevel=0.02)
        box(f'yard_farwin{j}b', (1.4, 0.1, 1.2), (x + w * 0.2, y - d / 2 - 0.05, h * 0.55), M['glass'], bevel=0.02)
        snowcap(f'yard_snow_far{j}', (w + 0.6, d * 0.65, 0.25), (x, y - d * 0.28, h + 1.3), rot=(math.radians(35), 0, 0))
    hill_m = [mat('yard_hill0', (0.45, 0.76, 0.36), 0.95), mat('yard_hill1', (0.36, 0.66, 0.32), 0.95)]
    for j, (x, y, r, sz) in enumerate([(-60, 75, 34, 0.42), (-15, 85, 40, 0.38), (35, 78, 36, 0.45), (80, 70, 32, 0.5),
                                       (-95, 60, 30, 0.5), (110, 85, 40, 0.4)]):
        h = ball(f'yard_hill{j}', r, (x, y, 0), hill_m[j % 2], 32)
        h.scale = (1.4, 0.8, sz)
        c = ball(f'yard_snow_hillcap{j}', r * 0.62, (x, y, r * sz * 0.78), M['snow'], 24)
        c.scale = (1.4, 0.8, sz * 0.6)
        c.hide_render = True
        W['snow'].append(c)
    cloud_m = mat('yard_cloud', (1.0, 1.0, 1.0), 0.9, emit=0.6)
    W['clouds'] = []
    for j, (x, y, z, s) in enumerate([(-30, 70, 30, 1.6), (10, 80, 36, 2.0), (45, 72, 28, 1.5), (-5, 60, 22, 1.1),
                                      (75, 85, 34, 1.8), (-65, 85, 38, 2.0)]):
        p = empty(f'yard_cloud{j}', (x, y, z))
        for k2, (ox, oz, w) in enumerate([(0, 0, 5), (3.5, 0.6, 4), (-3.2, -0.2, 3.6), (1.0, 1.8, 3.4)]):
            box(f'yard_cloud{j}_{k2}', (w * s, 2.5 * s, w * 0.55 * s), (ox * s, 0, oz * s), cloud_m, p, bevel=0.8 * s)
        W['clouds'].append((p, Vector((x, y, z))))
    # the neighbour's side: a tall hedge beyond the left fence and the right fence
    for s, x in ((-1, -18.5), (1, 18.5)):
        box(f'yard_hedge{s}', (2.2, 28, 3.6), (x, -4.0, 1.8), M['leaf3'], bevel=0.6)
        snowcap(f'yard_snow_hedge{s}', (2.0, 27.5, 0.25), (x, -4.0, 3.68))
    return W


# ---------------------------------------------------------------- per-frame motion
def _pigeon_ground(P, i, t):
    """Idle on the grass: wings folded, the head bobs and pecks, the body turns a little."""
    r = P['root']
    r.location = P['home']
    r.rotation_euler = (0, 0, P['yaw'] + 0.25 * math.sin(t * 0.7 + i * 1.7))
    peck = max(0.0, math.sin(t * 2.6 + i * 2.1)) ** 3
    P['neck'].rotation_euler = (0, math.radians(55 * peck), 0)
    P['neck'].location = (0.36 + 0.06 * math.sin(t * 5.2 + i), 0, 0.78)   # the pigeon head-bob
    for h, s in P['wings']:
        h.rotation_euler = (math.radians(-s * 78), 0, 0)
    for o in P['legs']:
        o.hide_render = False


def _pigeon_air(P, i, t, f, away=True):
    """f 0..1 through the take-off: hop, flap, climb steeply and burst outward left and right, out of the top of frame."""
    r = P['root']
    d = P['home'] - PIGEON_CENTER   # burst outward from the middle of the flock (and away from whoever stands there)
    d = Vector((d.x + 0.2 * math.sin(i * 2.3), d.y, 0.0)).normalized()
    k = f ** 1.25
    hop = 0.6 * math.sin(min(1.0, f * 6) * math.pi) if f < 0.17 else 0.0
    p = P['home'] + d * (16 * k) + Vector((0, 0, 15 * k + hop + 0.3 * math.sin(t * 9 + i) * min(1.0, f * 4)))
    r.location = p
    yaw = math.atan2(d.y, d.x)
    r.rotation_euler = (0, math.radians(-22) * min(1.0, f * 5), yaw)
    flap = math.radians(70 * math.sin(t * 32 + i * 1.3) + 10)
    for h, s in P['wings']:
        h.rotation_euler = (s * flap, 0, 0)
    P['neck'].rotation_euler = (0, math.radians(-10), 0)
    for o in P['legs']:
        o.hide_render = f > 0.25


def animate(W, shot, u, t, actors):
    fx = fx_list(shot)
    wind = 'wind' in fx
    # pigeons: idle pecking, take off, land, or gone
    for i, P in enumerate(W['pigeons']):
        r = P['root']
        start = 0.05 + 0.035 * ((i * 5) % 8)
        if 'pigeons-gone' in fx:
            r.location = OFF
            continue
        if 'pigeons-fly' in fx and u >= start:
            _pigeon_air(P, i, t, min(1.0, (u - start) / 0.75))
        elif 'pigeons-land' in fx and u < 1.0 - start * 0.5:
            f = 1.0 - min(1.0, u / max(0.05, 0.85 - start * 0.5))
            if f > 0:
                _pigeon_air(P, i, t, f)
            else:
                _pigeon_ground(P, i, t)
        else:
            _pigeon_ground(P, i, t)
            if 'pigeons-fly' in fx:   # alert just before take-off: heads up
                P['neck'].rotation_euler = (0, math.radians(-15), 0)
    # the swing rocks about its top bar
    W['swing'].rotation_euler = (math.radians(swing_angle(t)) if 'swing' in fx else 0.0, 0, 0)
    # trees, bushes and flowers: a light breeze, hard sway in "wind"
    amp = 1.0 if wind else 0.12
    for p, a, sp, ph in W['sway']:
        g = math.sin(t * sp * (1.6 if wind else 1.0) + ph) + 0.4 * math.sin(t * sp * 2.7 + ph * 1.3)
        lean = (0.6 if wind else 0.0)
        p.rotation_euler = (math.radians(a * amp * 0.35 * math.sin(t * sp * 1.3 + ph)), math.radians(a * amp * (g * 0.7 + lean)), 0)
    W['gate'].rotation_euler = (0, 0, math.radians(-110 + (8 * math.sin(t * 4.0) + 6 if wind else 0)))
    # the kite: flutters in the tree, pulls free and flies off, or is gone
    kite = W['kite']
    flutter = 'kite' in fx or 'kite-free' in fx or wind
    if 'kite-gone' in fx:
        kite.location = OFF
    elif 'kite-free' in fx:
        f = smooth(min(1.0, max(0.0, (u - 0.15) / 0.8)))
        kite.location = W['kite_home'] + Vector((-4 * f + 1.2 * math.sin(t * 2.0) * f, 10 * f, 9 * f + 0.4 * math.sin(t * 3.1)))
    else:
        kite.location = W['kite_home']
    q = 1.0 if flutter else 0.08
    kite.rotation_euler = (math.radians(10 * q * math.sin(t * 7.3)), math.radians(-18 + 14 * q * math.sin(t * 5.1)),
                           math.radians(8 * q * math.sin(t * 3.7)))
    for j, o in enumerate(W['kite_tail']):
        o.location = (0.35 * q * math.sin(t * 8 - j * 0.9) * (j + 1) * 0.5, 0, -1.25 - j * 0.55)
        o.rotation_euler = (0, math.radians(20 * (-1) ** j + 25 * q * math.sin(t * 9 - j)), 0)
    # snow on the ground, roofs, bench, fences, trees; the flower heads go for winter
    snow = 'snow-ground' in fx
    for o in W['snow']:
        o.hide_render = not snow
    for p in W['flowers']:
        for c in p.children:
            c.hide_render = snow
    # sports day: the ball flies at Toby (or the lawn) and bounces off
    b = W['ball']
    if 'ball-kick' in fx:
        tgt = actors['toby'][2] + Vector((0, -0.6, -0.2)) if 'toby' in actors else Vector((-1.0, -0.6, 3.6))
        f = min(1.0, u / 0.75)
        p = W['ball_home'].lerp(tgt, f)
        p.z += 2.2 * math.sin(f * math.pi)
        if u > 0.75:   # bonk: bounces back up and away
            g = (u - 0.75) / 0.25
            p = tgt + Vector((1.5 * g, -1.2 * g, 1.6 * math.sin(g * math.pi)))
        b.location = p
        b.rotation_euler = (t * 14, t * 9, 0)
    else:
        b.location = W['ball_home']
        b.rotation_euler = (0, 0, 0)
    # clouds drift
    for p, home in W['clouds']:
        p.location = home + Vector((0.8 * t, 0, 0))
