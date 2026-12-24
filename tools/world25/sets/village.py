"""Bối cảnh "village": làng ven biển mái rơm, kiểu Trung cổ chung chung. Chưa gắn với năm hay nơi nào: phim lịch sử thì tra
nguồn rồi chỉnh (docs/world25.md). Mét; đường làng chạy theo x quanh y = path(x), nhà ở phía y dương, biển ở phía y âm."""
import math
import random

import bpy
from mathutils import Vector, noise


POT, BARN = (-4.4, 2.5), (-9.5, 4.9)          # chỗ nồi thuốc và song chuồng


def smooth(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def path(x):
    return .9 * math.sin(x * .16)


def stream(y):
    return -15 + .7 * math.sin(y * .35)


def height(x, y):
    f = smooth((abs(y - path(x)) - 1.6) / 5)
    n = noise.noise(Vector((x * .12, y * .12, 3))) * 1.5 + noise.noise(Vector((x * .4, y * .4, 7))) * .3
    z = .25 + f * (n * .8 + .5) + smooth((y - 13) / 14) * 6.5 * (1 + .5 * noise.noise(Vector((x * .09, y * .09, 1))))
    e = math.hypot(x / 31, (y - 9) / 25) + .09 * noise.noise(Vector((x * .15, y * .15, 9)))
    z = z * (1 - smooth((e - .78) / .2)) - 3.2 * smooth((e - .84) / .16)
    dig = smooth((2.1 - abs(x - stream(y))) / 1.2) * smooth((14 - y) / 3)       # lòng suối, chảy ra biển
    return z + (min(z, -.32) - z) * dig


def build(k):
    """k: bộ khối của scene.py (mat, obj, box, lin, link)."""
    nx, ny, V, C = 260, 230, [], []
    for j in range(ny):
        for i in range(nx):
            x, y = -38 + 76 * i / (nx - 1), -20 + 60 * j / (ny - 1)
            z = height(x, y)
            V.append((x, y, z))
            d = abs(y - path(x)) + .35 * noise.noise(Vector((x * 1.3, y * 1.3, 0)))
            g = noise.noise(Vector((x * .25, y * .25, 5))) * .5 + .5
            grass = [(1 - g) * a + g * b for a, b in zip((86, 136, 60), (138, 170, 76))]
            up = smooth((z - 3.2) / 3)
            grass = [(1 - up) * a + up * b for a, b in zip(grass, (112, 134, 96))]
            t = smooth((d - 1.05) / .6)
            c = [(1 - t) * a + t * b for a, b in zip((190, 152, 104), grass)]
            if d > 1.8:
                s = smooth((.35 - z) / .5)
                c = [(1 - s) * a + s * b for a, b in zip(c, (226, 204, 150))]
            if 9 < x < 20 and 3.6 < y < 11:
                c = (214, 176, 84) if math.sin(y * 5) > 0 else (176, 134, 66)
            C.append(k.lin(c))
    F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    k.obj(V, F, k.mat((255, 255, 255), .95, .12, 2.2, .5, own=True), smooth=True, colours=C)
    k.obj([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [(0, 1, 2, 3)], k.mat((40, 120, 140), .12, .25, .35, .35))

    wall, wood = k.mat((224, 200, 158), .95, .16, 2, .6), k.mat((104, 70, 46), .85, .25, 5)
    thatch, ridge = k.mat((196, 152, 76), 1, .38, 4, .8, (4.5, .35, .35)), k.mat((162, 122, 62), 1, .35, 7, .9)
    dark, stone = k.mat((52, 38, 36), .9, .1, 3), k.mat((150, 146, 138), .9, .25, 2.5, .6)

    def house(x, y, rz, w=5, d=4, hh=2.2, rh=2.9):
        e = bpy.data.objects.new('house', None)
        k.link(e)
        e.location = (x, y, min(height(x + a, y + b) for a in (-2, 2) for b in (-2, 2)) - .1)
        e.rotation_euler[2] = rz
        k.box((0, 0, hh / 2), (w, d, hh + .6), wall, .08, e)
        for a in (-1, 1):
            for b in (-1, 1):
                k.box((a * w / 2, b * d / 2, hh / 2), (.26, .26, hh + .6), wood, .05, e)
        X, Y, zz, T = w / 2 + .65, d / 2 + .65, hh - .4, .42
        pts = []
        for sx in (-X, X):
            pts += [(sx, -Y, zz), (sx, 0, hh + rh), (sx, Y, zz), (sx, Y, zz - T * .2), (sx, Y - .45, zz - .1),
                    (sx, 0, hh + rh - T * 1.5), (sx, -Y + .45, zz - .1), (sx, -Y, zz - T * .2)]
        faces = [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]
        faces += [(7, 6, 1, 0), (6, 5, 1), (5, 4, 1), (4, 3, 2, 1), (8, 9, 14, 15), (9, 13, 14), (9, 12, 13), (9, 10, 11, 12)]
        k.obj(pts, faces, thatch, bevel=.12, parent=e)
        k.box((0, 0, hh + rh + .05), (2 * X + .1, .5, .32), ridge, .12, e)
        for s in (-1, 1):
            tri = (0, 1, 2) if s > 0 else (0, 2, 1)
            k.obj([(s * w / 2, -d / 2, hh), (s * w / 2, d / 2, hh), (s * w / 2, 0, hh + rh * .86)], [tri], wall, parent=e)
        k.box((-.5, -d / 2 - .04, .95), (1.1, .16, 1.9), wood, .05, e)
        k.box((1.35, -d / 2 - .02, 1.35), (.6, .14, .45), dark, .04, e)

    for a in ((-1.6, 6.2, .08), (5.6, 6.8, -.2, 5.4, 4.2, 2.3, 3.1), (-9.5, 7.2, 0, 4.6, 3.8), (2.4, 14.2, .05), (-6.5, 15, -.15), (12.5, 14.5, -.3), (-20.5, 9, .4)):
        house(*a)

    leaves = [k.mat(c, 1, .3, 2.2, .9) for c in ((82, 124, 52), (108, 146, 58), (64, 106, 56), (196, 140, 52))]
    blobs = []
    for q in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
        o = bpy.context.object
        for v in o.data.vertices:
            v.co *= 1 + .22 * noise.noise(v.co * 2.1 + Vector((q * 5, 0, 0))) + .09 * noise.noise(v.co * 6)
        for p in o.data.polygons:
            p.use_smooth = True
        blobs.append(o.data)
        bpy.data.objects.remove(o)

    def blob(x, y, z, s, m):
        o = bpy.data.objects.new('blob', random.choice(blobs).copy())
        k.link(o)
        o.data.materials.append(m)
        o.location, o.scale, o.rotation_euler = (x, y, z), s, (random.random() * 6, random.random() * 6, 0)

    def tree(x, y, s):
        z = height(x, y)
        if z < .3:
            return
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.26 * s, radius2=.15 * s, depth=2.2 * s, location=(x, y, z + s))
        bpy.context.object.data.materials.append(wood)
        m = leaves[3] if random.random() < .1 else random.choice(leaves[:3])
        for a, b, c, r in ((0, 0, 2.7, 1.25), (.75, .1, 2.2, .85), (-.7, .2, 2.3, .9), (.1, -.5, 2.1, .8), (.1, .1, 3.6, .8)):
            blob(x + a * s, y + b * s, z + c * s, (r * s,) * 3, m)

    for a in ((9.3, 4.6, 1.05), (-12.3, 6.5, 1.1), (-18.2, 5, 1.2), (-17.8, 11, 1), (17, -3.6, 1.1), (18.6, 2.2, 1.25), (20.5, -1.8, 1.2), (22, 1.2, 1.1)):
        tree(*a)
    for _ in range(70):
        tree(random.uniform(-27, 27), random.uniform(17, 31), random.uniform(.8, 1.3))
    for i in range(12):
        x = 10 + i * .5
        k.box((x, 3.1, height(x, 3.1) + .45), (.14, .14, 1.1), wood, .03, rot=(random.uniform(-.06, .06), random.uniform(-.06, .06), 0))
    for zz in (.4, .8):
        k.box((12.8, 3.1, height(12.8, 3.1) + zz), (6, .09, .12), wood, .02)
    hay = k.mat((222, 182, 90), 1, .35, 6, 1, (3, 3, .5))
    for x, y in ((3.2, 4.3), (11.5, 5.6)):                      # đống rơm hình nón
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.95, radius2=.12, depth=1.9, location=(x, y, height(x, y) + .85))
        bpy.context.object.data.materials.append(hay)
    x, y = 6.2, 2.8                                                            # giếng thành gỗ
    for a, b, w, d in ((0, -.75, 1.7, .16), (0, .75, 1.7, .16), (-.75, 0, .16, 1.7), (.75, 0, .16, 1.7)):
        k.box((x + a, y + b, height(x, y) + .45), (w, d, 1), wood, .04)
    for s in (-.8, .8):
        k.box((x + s, y, height(x, y) + 1.3), (.15, .15, 2), wood)
    k.box((x, y, height(x, y) + 2.3), (1.9, .16, .16), wood)
    k.box((x, y, height(x, y) + .72), (1.4, 1.4, .06), k.mat((36, 74, 88), .1, .1, 2))
    rope, gz = k.mat((190, 160, 110), .95), height(x, y)
    k.box((x, y, gz + 1.85), (.05, .05, .9), rope, .01)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.2, radius2=.27, depth=.42, location=(x, y, gz + 1.25))
    bpy.context.object.data.materials.append(wood)

    # nồi thuốc trên lửa, trước nhà bà lang
    x, y = POT
    gz, iron = height(x, y), k.mat((58, 60, 66), .45, .15, 6)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=.62, location=(x, y, gz + .95))
    o = bpy.context.object
    o.scale[2] = .82
    o.data.materials.append(iron)
    bpy.ops.mesh.primitive_torus_add(major_radius=.55, minor_radius=.07, location=(x, y, gz + 1.27))
    bpy.context.object.data.materials.append(iron)
    brew = k.mat((112, 124, 62), .25, .3, 5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.53, depth=.1, location=(x, y, gz + 1.3))
    bpy.context.object.data.materials.append(brew)
    for i in range(16):
        a, r = random.random() * 6.28, random.random() * .42
        s = random.uniform(.05, .13)
        blob(x + r * math.cos(a), y + r * math.sin(a), gz + 1.36, (s, s, s), brew)
    fire = [k.glow(c, e) for c, e in (((226, 62, 8), .9), ((250, 128, 12), 1.1))]
    for i in range(14):
        a, r, hh = i * .45, .16 + .3 * (i % 2), random.uniform(.35, .62)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=.15, location=(x + r * math.cos(a), y + r * math.sin(a), gz + .2))
        o = bpy.context.object
        for v in o.data.vertices:                         # giọt lửa: đáy tròn, ngọn vuốt nhọn và lệch
            up = max(0, v.co.z / .15)
            v.co.x, v.co.y, v.co.z = v.co.x * max(0, 1 - up) ** .6 + .06 * up * math.sin(i), v.co.y * max(0, 1 - up) ** .6, v.co.z * (1 + 2.2 * up * hh / .5)
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(fire[i % 2])
    for i in range(6):
        k.box((x, y, gz + .1), (1.5, .16, .16), wood, .05, rot=(0, .1, i * 1.05))
    for a in (.5, 2.6, 4.7):
        k.box((x + .62 * math.cos(a), y + .62 * math.sin(a), gz + .4), (.09, .09, .9), iron, .02)

    # chuồng có song gỗ ở mặt trước nhà bên trái
    x, y = BARN
    gz = height(x, y)
    k.box((x, y + .42, gz + 1.3), (2.7, .1, 2.7), dark, .03)
    for i in range(7):
        k.box((x - 1.2 + i * .4, y - .5, gz + 1.3), (.13, .13, 2.7), wood, .03)
    for zz in (.35, 1.05, 2.6):
        k.box((x, y - .56, gz + zz), (2.9, .12, .2), wood, .03)
    # tiền cảnh: đá, bụi cỏ, hoa, để nửa dưới khung dọc không trống
    petals = [k.mat(c, .8, .05) for c in ((250, 246, 236), (250, 206, 84), (226, 104, 96))]
    for i in range(420):
        x, y = random.uniform(-26, 24), random.uniform(-10, 14) if i % 3 else random.uniform(-9, -1.8)
        z = height(x, y)
        if abs(y - path(x)) < 1.6 or z < .4 or math.hypot(x - POT[0], y - POT[1]) < 1.6:
            continue
        r = random.uniform(.1, .3)
        if i % 5 == 0:
            blob(x, y, z + r * .3, (r * 1.3, r * 1.2, r * .8), stone)
        elif i % 5 < 3:
            blob(x, y, z + r * .3, (r * 1.4, r * 1.2, r * .9), leaves[i % 3])
        else:
            m = petals[i % 3]
            for _ in range(5):
                a, b = x + random.uniform(-.3, .3), y + random.uniform(-.3, .3)
                blob(a, b, height(a, b) + .05, (.05, .05, .045), m)
    return height
