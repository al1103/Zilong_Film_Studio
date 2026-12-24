"""Set of "Cái bóng đến muộn": a yellow tube-house courtyard with a hanging pot that falls.

The wall is the plane y=0, the floor z=0, the actor walks at y=-0.85. build() makes the set and returns
animate(t), which moves what moves inside the 3D set (here the pot); story.FULL names those seconds.
"""
import math
import random

import bpy

from mathutils import Vector


def build(k, story):
    mat, obj, box, lathe, leaf_mesh, scatter, col = k.mat, k.obj, k.box, k.lathe, k.leaf_mesh, k.scatter, k.col()
    random.seed(7)
    greens = [leaf_mesh(mat(c, 0.6)) for c in ((62, 122, 62), (88, 148, 66), (48, 100, 66), (118, 165, 70))]
    pinks = [leaf_mesh(mat(c, 0.55), 0.075, 0.07) for c in ((214, 56, 128), (236, 92, 152), (178, 38, 108))]


    # ---------------------------------------------------------------- floor: terracotta tiles
    box((0, -3.5, -0.08), (16, 8.4, 0.1), mat((112, 76, 60), 0.9), 0)
    tiles = [mat(c, 0.7, 0.16, 9, 0.25) for c in ((184, 96, 66), (170, 84, 58), (196, 108, 72), (160, 82, 62))]
    for i in range(-18, 19):
        for j in range(-17, 1):
            box((i * 0.42 + 0.01, j * 0.42 - 0.14, -0.02 + random.uniform(-0.003, 0.003)), (0.405, 0.405, 0.04), random.choice(tiles), 0.008)


    # ---------------------------------------------------------------- wall, plinth, roof edge
    box((0, 0.12, 2.4), (16, 0.2, 5.0), mat((236, 180, 70), 0.85, 0.065, 1.7, 0.35), 0)
    box((0, -0.005, 0.11), (16, 0.07, 0.22), mat((150, 96, 52), 0.9, 0.18, 5, 0.3), 0.01)
    wood = mat((112, 70, 42), 0.6, 0.22, 14, 0.2)
    box((0, -0.3, 2.98), (16, 0.55, 0.09), wood)
    for i in range(-26, 27):
        box((i * 0.3, -0.36, 2.90), (0.07, 0.62, 0.08), wood)
    roof = [mat(c, 0.6, 0.12, 12) for c in ((150, 66, 48), (132, 58, 46), (166, 80, 52))]
    for i in range(-40, 41):
        c = box((i * 0.19, -0.36, 3.09), (0.13, 0.75, 0.11), random.choice(roof), 0.05, (0.2, 0, 0))


    # ---------------------------------------------------------------- window with shutters, door, lantern
    teal, teal_d, dark = mat((34, 138, 132), 0.55, 0.08, 8), mat((24, 108, 106), 0.55), mat((42, 40, 46), 0.9)
    trim = mat((244, 232, 206), 0.7)
    def shutter(cx, cz, w, h):
        for dx in (-w / 2 + 0.025, w / 2 - 0.025):
            box((cx + dx, -0.05, cz), (0.05, 0.05, h), teal)
        for dz in (-h / 2 + 0.025, 0, h / 2 - 0.025):
            box((cx, -0.05, cz + dz), (w, 0.05, 0.05), teal)
        n = int(h / 0.075)
        for k in range(1, n):
            box((cx, -0.035, cz - h / 2 + k * h / n), (w - 0.08, 0.018, 0.055), teal_d, 0.003, (0.6, 0, 0))
    def window(cx, cz, w=1.0, h=1.25):
        box((cx, 0.0, cz), (w, 0.05, h), dark, 0)
        for dx in (-0.16, 0.16):
            box((cx + dx, -0.015, cz), (0.025, 0.02, h), wood)
        box((cx, -0.02, cz), (w, 0.02, 0.025), wood)
        for dz in (-h / 2 - 0.04, h / 2 + 0.04):
            box((cx, -0.04, cz + dz), (w + 0.16, 0.11, 0.08), trim)
        shutter(cx - w / 2 - w / 4 - 0.01, cz, w / 2, h)
        shutter(cx + w / 2 + w / 4 + 0.01, cz, w / 2, h)
    window(-3.05, 1.55)
    # planter box under the window
    box((-3.05, -0.17, 0.80), (1.15, 0.2, 0.17), mat((168, 84, 56), 0.8, 0.14, 10))
    for x in (-3.45, -3.15, -2.85, -2.6):
        scatter(random.choice(greens), (x, -0.18, 0.96), (0.18, 0.1, 0.1), 55)
        scatter(random.choice(pinks), (x, -0.2, 1.01), (0.16, 0.09, 0.07), 12)
    # door
    box((2.75, 0.0, 1.13), (1.15, 0.05, 2.26), dark, 0)
    shutter(2.47, 1.13, 0.56, 2.22); shutter(3.03, 1.13, 0.56, 2.22)
    for dx in (-0.63, 0.63):
        box((2.75 + dx, -0.05, 1.16), (0.11, 0.12, 2.34), wood)
    box((2.75, -0.05, 2.37), (1.38, 0.12, 0.12), wood)
    box((2.75, -0.2, 0.05), (1.55, 0.4, 0.1), mat((170, 160, 148), 0.85, 0.15, 12, 0.3))
    for x, z in ((1.82, 2.28), (3.7, 2.3)):
        lathe((x, -0.22, z), [(0.02, -0.2), (0.1, -0.17), (0.17, -0.07), (0.18, 0.02), (0.14, 0.13), (0.05, 0.19)], mat((206, 44, 40), 0.45))
        for dz in (-0.21, 0.2):
            lathe((x, -0.22, z + dz), [(0.0, -0.02), (0.06, -0.02), (0.06, 0.02), (0.0, 0.02)], mat((222, 170, 60), 0.4))
        box((x, -0.22, z + 0.42), (0.008, 0.008, 0.42), dark, 0)
        box((x, -0.22, z - 0.32), (0.025, 0.025, 0.18), mat((222, 170, 60), 0.5), 0)


    # ---------------------------------------------------------------- jar, pots, stool, broom, bougainvillea
    def pot(x, y, r, h, plant=60, spread=1.5):
        clay = mat((176, 90, 56), 0.8, 0.14, 11, 0.2)
        lathe((x, y, 0), [(0, 0.01), (r * 0.68, 0.01), (r, h * 0.85), (r * 1.12, h * 0.86), (r * 1.12, h), (r * 0.9, h), (r * 0.85, h * 0.9), (0, h * 0.9)], clay)
        if plant:
            scatter(random.choice(greens), (x, y, h + r * 0.9), (r * spread, r * spread, r * 1.3), plant)
    lathe((-4.15, -0.62, 0), [(0, 0.01), (0.22, 0.01), (0.37, 0.25), (0.42, 0.5), (0.33, 0.76), (0.22, 0.83), (0.27, 0.9), (0.2, 0.9), (0.18, 0.82), (0, 0.8)],
          mat((92, 58, 44), 0.32, 0.2, 7))
    pot(-2.35, -0.33, 0.17, 0.3, 90); pot(-1.98, -0.28, 0.11, 0.2, 40)
    pot(1.78, -0.45, 0.19, 0.34, 120, 1.7); pot(3.85, -0.4, 0.22, 0.4, 130); pot(-4.9, -0.5, 0.2, 0.36, 100)
    box((-3.1, -0.55, 0.42), (0.5, 0.34, 0.05), wood)
    for dx in (-0.2, 0.2):
        for dy in (-0.12, 0.12):
            box((-3.1 + dx, -0.55 + dy, 0.2), (0.05, 0.05, 0.42), wood)
    box((1.45, -0.1, 0.72), (0.035, 0.035, 1.3), mat((196, 154, 94), 0.6), 0.004, (-0.1, 0.06, 0))
    for k in range(34):
        box((1.41 + random.uniform(-0.09, 0.09), -0.16 + random.uniform(-0.03, 0.03), 0.14), (0.012, 0.012, 0.3), mat((188, 148, 76), 0.8), 0,
            (random.uniform(-0.2, 0.2), random.uniform(-0.3, 0.3), 0))
    for k in range(30):
        a = k / 29
        x = 3.55 + 0.25 * math.sin(a * 5) - 1.9 * max(0, a - 0.62)
        z = 0.35 + 2.45 * min(1, a * 1.45)
        box((x, -0.06, z), (0.035, 0.035, 0.17), wood, 0)
        scatter(random.choice(greens), (x, -0.12, z), (0.2, 0.08, 0.14), 14)
        if a > 0.3:
            scatter(random.choice(pinks), (x + random.uniform(-0.12, 0.12), -0.18, z + random.uniform(-0.05, 0.12)), (0.16, 0.08, 0.12), int(10 + 26 * a))


    # ---------------------------------------------------------------- the hanging pot that falls
    PX, PY, PZ = 0.0, -0.85, 2.12
    hang = bpy.data.objects.new('hang', None); col.objects.link(hang); hang.location = (PX, PY, PZ)
    def kid(o):
        o.parent = hang; o.location = Vector(o.location) - Vector((PX, PY, PZ)); return o
    clay = mat((186, 96, 58), 0.75, 0.13, 12)
    kid(lathe((PX, PY, PZ), [(0, -0.14), (0.1, -0.14), (0.16, 0.05), (0.18, 0.06), (0.18, 0.1), (0.14, 0.1), (0.13, 0.07), (0, 0.07)], clay))
    scatter(greens[1], (0, 0, 0.19), (0.19, 0.19, 0.11), 80, parent=hang)
    scatter(pinks[0], (0, 0, 0.22), (0.17, 0.17, 0.08), 18, parent=hang)
    rope = mat((70, 52, 38), 0.9)
    ropes = []
    for dx in (-0.15, 0.15):
        ropes.append(box((PX + dx / 2, PY, PZ + 0.31), (0.012, 0.012, 0.45), rope, 0, (0, -math.atan2(dx, 0.44), 0)))
    box((PX, PY, (PZ + 0.52 + 2.9) / 2), (0.014, 0.014, 2.9 - PZ - 0.52), rope, 0)
    box((PX, -0.5, 2.9), (0.09, 0.95, 0.09), wood)
    shards = []
    for k in range(16):
        V = [(random.uniform(-0.07, 0.07), random.uniform(-0.05, 0.05), random.uniform(-0.01, 0.035)) for _ in range(5)]
        o = obj('shard', V, [(0, 1, 2), (0, 2, 3), (2, 4, 3), (0, 4, 1), (1, 4, 2), (0, 3, 4)], clay)
        a = random.uniform(0, 6.28); v = random.uniform(0.35, 1.5)
        shards.append((o, math.cos(a) * v, math.sin(a) * v * 0.6, random.uniform(1.0, 2.4), Vector((random.uniform(-9, 9), random.uniform(-9, 9), random.uniform(-9, 9)))))
    soil = []
    for k in range(130):
        o = box((0, 0, 0), (0.035, 0.035, 0.022), mat((74, 48, 34), 0.95), 0)
        a = random.uniform(0, 6.28); r = abs(random.gauss(0, 0.17))
        soil.append((o, PX + math.cos(a) * r, PY + math.sin(a) * r * 0.7, random.random()))
    spill = []
    for k in range(26):
        o = bpy.data.objects.new('sp', random.choice(greens + pinks[:1])); col.objects.link(o)
        spill.append((o, PX + random.uniform(-0.3, 0.3), PY + random.uniform(-0.2, 0.2), random.uniform(0, 6.28)))

    def animate(t):
        # pot
        falling = max(0.0, t - story.FALL)
        hang.location = (PX, PY, max(0.12, PZ - 4.9 * falling ** 2))
        hang.rotation_euler = (0.9 * falling, 0.6 * falling, 0) if t >= story.FALL else (0, 0.035 * math.sin(t * 2.1) * (1 + 2.2 * max(0, 1 - abs(t - 18.0) / 0.45)), 0)
        gone = t >= story.IMPACT
        for o in [hang] + list(hang.children): o.hide_render = gone
        for r in ropes:
            r.hide_render = t >= story.FALL
        u = max(0.0, t - story.IMPACT)
        for o, vx, vy, vz, spin in shards:
            o.hide_render = not gone
            T = (vz + math.sqrt(vz * vz + 2 * 9.8 * 0.1)) / 9.8
            a = min(u, T)
            o.location = (PX + vx * a * 0.8, PY + vy * a * 0.8, max(0.02, 0.1 + vz * a - 4.9 * a * a))
            o.rotation_euler = tuple(spin * a)
        for o, x, y, r in soil:
            o.hide_render = not gone
            g = min(1.0, u / (0.15 + 0.2 * r))
            o.location = (PX + (x - PX) * g, PY + (y - PY) * g, 0.012 + 0.45 * r * g * (1 - g))
        for o, x, y, a in spill:
            o.hide_render = not gone
            g = min(1.0, u / 0.3)
            o.location = (PX + (x - PX) * g, PY + (y - PY) * g, 0.04); o.rotation_euler = (1.45, 0.3, a)

    return animate
