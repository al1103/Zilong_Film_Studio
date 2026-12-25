#!/usr/bin/env python3
"""Dựng khối và nướng sáng một bối cảnh bằng Blender, ghi ra out/cache/ink3d/<nơi>@<cỡ>/ cho glview.py đọc. Mỗi nơi chỉ phải chạy một lần.

  python3 tools/ink3d/bake.py lamp-court [--res 1280] [--samples 28]
Cần `bpy` trong Python (pip install bpy), không có thì tự gọi Blender đã cài (BLENDER_BIN, mặc định `blender`).
"""

import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
CACHE = os.environ.get('INK3D_CACHE') or os.path.join(ROOT, 'out', 'cache', 'ink3d')
MATERIAL = {
    n: i for i, n in enumerate('floor column stone wood roof lantern iron altar peak gate bowl moss leaf stem cane'.split())
}


def stamp(place, res, samples):
    """Đổi code dựng khối hay mức nướng thì phải nướng lại."""
    h = hashlib.sha256(f'{place} {res} {samples}'.encode())
    for name in ('bake.py', 'places.py'):
        with open(os.path.join(HERE, name), encoding='utf-8') as f:
            text = f.read()
        h.update(text.split('# ------------------------------------------------------------------ màu trời')[0].encode())
    return h.hexdigest()[:16]


def folder(place, res):
    return os.path.join(CACHE, f'{place}@{res}')


def ready(place, res, samples):
    try:
        with open(os.path.join(folder(place, res), 'stamp.json'), encoding='utf-8') as f:
            return json.load(f)['stamp'] == stamp(place, res, samples)
    except (OSError, ValueError, KeyError):
        return False


def ensure(place, res, samples, log=print):
    """Nướng nếu chưa có. Trả về thư mục dữ liệu."""
    out = folder(place, res)
    if ready(place, res, samples):
        return out
    log(f'[ink3d] nướng sáng "{place}" lần đầu ({res} px, {samples} mẫu), vài phút')
    args = [place, '--res', str(res), '--samples', str(samples)]
    here = os.path.abspath(__file__)
    try:
        import importlib.util

        inside = importlib.util.find_spec('bpy') is not None
    except ImportError:
        inside = False
    blender = shutil.which(os.environ.get('BLENDER_BIN', 'blender'))
    if not inside and not blender:
        raise SystemExit('[ink3d] thiếu Blender: python3 -m pip install bpy, hoặc cài Blender rồi đặt BLENDER_BIN')
    cmd = [sys.executable, here, *args] if inside else [blender, '-b', '--python-exit-code', '1', '--python', here, '--', *args]
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    if run.returncode or not ready(place, res, samples):
        raise SystemExit(f'[ink3d] nướng sáng hỏng:\n{run.stdout[-1500:]}')
    return out


class Kit:
    """Đồ nghề dựng khối cho places.py. Toạ độ mét, z lên trên."""

    def __init__(self):
        import bpy  # phải nạp trước: bmesh và mathutils nằm trong bpy

        import bmesh
        from mathutils import Vector, noise

        self.bpy, self.bmesh, self.Vector, self.noise = bpy, bmesh, Vector, noise
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.rng = np.random.default_rng(4)
        self.near, self.away, self.floor, self.where = [], [], None, None
        self.where = self.near
        self.soup = {}

    def far(self):
        """Từ đây trở đi là vật xa: không nướng sáng."""
        self.where = self.away

    def mesh(self, v, f, mat, smooth=False, tag=0, keep=True):
        me = self.bpy.data.meshes.new(mat)
        me.from_pydata([tuple(map(float, p)) for p in v], [], f)
        me.validate()
        me.update()
        o = self.bpy.data.objects.new(mat, me)
        self.scene.collection.objects.link(o)
        bm = self.bmesh.new()
        bm.from_mesh(me)
        self.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = smooth
        o['mat'], o['tag'] = MATERIAL[mat], tag
        if keep:
            self.where.append(o)
        return o

    def bevel(self, o, w=0.03, seg=2):
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments, m.limit_method = w, seg, 'ANGLE'
        graph = self.bpy.context.evaluated_depsgraph_get()
        me = self.bpy.data.meshes.new_from_object(o.evaluated_get(graph))
        o.modifiers.clear()
        o.data = me
        return o

    def disc(self, radius):
        """Mặt sân: UV trải thẳng từ (x, y), ô vuông 22,4 m (xa hơn thì lặp mép)."""
        n = 96
        v, f = [(0, 0, 0)], []
        rings = np.linspace(0, radius, 12)[1:]
        for r in rings:
            v += [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
        f += [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for j in range(len(rings) - 1):
            for i in range(n):
                f.append((1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n))
        self.floor = self.mesh(v, f, 'floor', keep=False)

    def lathe(self, prof, n, mat, at=(0, 0, 0), smooth=True, tag=0, phase=0):
        """Khối tròn xoay từ các cặp (bán kính, độ cao)."""
        v, f = [], []
        for r, z in prof:
            for i in range(n):
                a = 2 * math.pi * (i + phase) / n
                v.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + z))
        m = len(prof)
        for j in range(m - 1):
            for i in range(n):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        f += [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
        return self.mesh(v, f, mat, smooth, tag)

    def box(self, c, size, mat, turn=0, tag=0, bevel=0.03):
        x, y, z = (k / 2 for k in size)
        ca, sa = math.cos(turn), math.sin(turn)
        corners = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
        v = [(c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca, c[2] + dz) for dx, dy, dz in corners]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        o = self.mesh(v, faces, mat, False, tag)
        return self.bevel(o, bevel) if bevel else o

    def eaves(self, prof, mat, sides=8, sub=10):
        """Mái vành khuyên nhiều cạnh, góc hất lên."""
        v, f, n = [], [], sides * sub
        for r, z, lift in prof:
            for i in range(n):
                a, u = math.radians(22.5) + 2 * math.pi * i / n, (i % sub) / sub
                rr = r / math.cos((u - 0.5) * math.pi / 4)
                v.append((rr * math.cos(a), rr * math.sin(a), z + lift * (abs(u - 0.5) * 2) ** 4))
        for j in range(len(prof) - 1):
            for i in range(n):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        return self.mesh(v, f, mat, True)

    def peak(self, x, y, h, r, seed):
        """Núi đá vôi dựng đứng."""
        v, f, n, m = [], [], 72, 40
        for j in range(m + 1):
            t = j / m
            for i in range(n):
                a = 2 * math.pi * i / n
                p = self.Vector((math.cos(a) * 1.6 + seed, math.sin(a) * 1.6, t * 3.0 + seed * 0.3))
                k = (
                    (1 - t**3.2) ** 0.6
                    * (0.80 + 0.25 * math.sin(t * 5 + seed))
                    * (1 + 0.55 * self.noise.fractal(p, 1.15, 2.1, 3))
                )
                v.append(
                    (x + r * k * math.cos(a), y + r * k * math.sin(a), -1.5 + h * t * (1 + 0.08 * self.noise.noise(p * 2)))
                )
        for j in range(m):
            for i in range(n):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        f.append(tuple(m * n + i for i in range(n)))
        return self.mesh(v, f, 'peak', True)

    def rock(self, x, y, s, seed):
        """Tảng đá rêu, nửa chìm trong đất."""
        v, f, n, m = [], [], 28, 14
        for j in range(m + 1):
            b = -0.35 + (math.pi / 2 + 0.35) * j / m
            for i in range(n):
                a = 2 * math.pi * i / n
                d = self.Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
                k = s * (1 + 0.42 * self.noise.fractal(d * 1.3 + self.Vector((seed, 0, 0)), 1.0, 2.0, 3))
                v.append((x + d.x * k * 1.25, y + d.y * k, d.z * k * 0.85))
        for j in range(m):
            for i in range(n):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        return self.mesh(v, f, 'moss', True)

    def bamboo(self, x, y, h, leaves=40):
        """Một thân tre có đốt và lá; gom hết vào một lưới, vì có hàng trăm thân."""
        r = self.rng
        lean = r.normal(0, 0.9, 2)
        axis = lambda t: np.array([x + lean[0] * t * t, y + lean[1] * t * t, h * t - 0.6 * t**3])
        w = r.uniform(0.050, 0.085)
        v, f = self.soup.setdefault('stem', ([], []))
        steps, n = 11, 7
        for j in range(steps):
            t = j / (steps - 1)
            for ring in (-0.012, 0.012):
                c, k = axis(t) + [0, 0, ring], w * (1 - 0.75 * t) * (1.0 if ring < 0 else 0.90)
                v += [tuple(c + [k * math.cos(2 * math.pi * i / n), k * math.sin(2 * math.pi * i / n), 0]) for i in range(n)]
        base = len(v) - steps * 2 * n
        for j in range(steps * 2 - 1):
            for i in range(n):
                a, b = base + j * n + i, base + j * n + (i + 1) % n
                f.append((a, b, b + n, a + n))
        v, f = self.soup.setdefault('leaf', ([], []))
        for _ in range(leaves):
            t = r.uniform(0.30, 1.0) ** 0.8
            d = np.array([r.normal(), r.normal(), -0.55 + 0.4 * r.normal()])
            d /= np.linalg.norm(d)
            c = axis(t) + d * r.uniform(0.05, 0.9) * (1.25 - t)
            side = np.cross(d, r.normal(size=3))
            L = r.uniform(0.45, 0.95)
            side *= L * 0.085 / np.linalg.norm(side)
            k = len(v)
            v += [tuple(c), tuple(c + d * L * 0.4 + side), tuple(c + d * L), tuple(c + d * L * 0.4 - side)]
            f.append((k, k + 1, k + 2, k + 3))

    # ---------------------------------------------------------------- ghi lưới
    def dump(self, o, mat=None):
        """Tam giác rời: vị trí 3, pháp tuyến 3, uv 2, chất liệu, nhãn."""
        me = o.data
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)

        def read(src, name, n, kind):
            a = np.empty(n, kind)
            src.foreach_get(name, a)
            return a

        loops, faces = read(me.loop_triangles, 'loops', nt * 3, 'i4'), read(me.loop_triangles, 'polygon_index', nt, 'i4')
        vi = read(me.loops, 'vertex_index', len(me.loops), 'i4')
        co = read(me.vertices, 'co', len(me.vertices) * 3, 'f4').reshape(-1, 3)
        no = read(me.corner_normals, 'vector', len(me.loops) * 3, 'f4').reshape(-1, 3)
        uv = (
            read(me.uv_layers.active.data, 'uv', len(me.loops) * 2, 'f4').reshape(-1, 2)
            if me.uv_layers
            else np.zeros((len(me.loops), 2), 'f4')
        )
        if mat is None:
            m, g = (read(me.attributes[k].data, 'value', len(me.polygons), 'i4') for k in ('mat', 'tag'))
        else:
            m, g = np.full(len(me.polygons), mat), np.zeros(len(me.polygons))
        cols = [co[vi[loops]], no[loops], uv[loops], np.repeat(m[faces], 3)[:, None], np.repeat(g[faces], 3)[:, None]]
        return np.concatenate(cols, 1).astype('f4')


def bake(place, res, samples):
    import places

    info = places.PLACES[place]
    K = Kit()
    info['build'](K)
    for mat, (v, f) in K.soup.items():
        K.away.append(K.mesh(v, f, mat, mat == 'stem', keep=False))
    bpy = K.bpy

    def select(objects):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]

    for o in K.near:
        for k in ('mat', 'tag'):
            o.data.attributes.new(k, 'INT', 'FACE').data.foreach_set('value', [o[k]] * len(o.data.polygons))
    select(K.near)
    bpy.ops.object.join()
    near = bpy.context.view_layer.objects.active
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0015)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = K.floor.data.uv_layers.new(name='UVMap')
    for loop in K.floor.data.loops:
        c = K.floor.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (c.x / 22.4 + 0.5, c.y / 22.4 + 0.5)
    out = folder(place, res)
    os.makedirs(out, exist_ok=True)
    far = np.concatenate([K.dump(o, o['mat']) for o in K.away])
    np.savez(os.path.join(out, 'mesh.npz'), floor=K.dump(K.floor, 0), near=K.dump(near), far=far)

    sc = K.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'CPU', samples, False
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 3
    b = sc.render.bake
    b.margin, b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = 6, True, True, False
    sc.world = world = bpy.data.worlds.new('w')
    world.use_nodes = True
    sky = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    images = {}
    for o, name in ((K.floor, 'floor'), (near, 'near')):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nodes = m.node_tree.nodes
        p = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value = (0.42, 0.42, 0.42, 1)
        p.inputs['Roughness'].default_value = 1
        t = nodes.new('ShaderNodeTexImage')
        t.image = images[name] = bpy.data.images.new(name, res, res, float_buffer=True)
        nodes.active = t
        o.data.materials.clear()
        o.data.materials.append(m)
    for o in K.away:  # tán tre đổ bóng xuống sân; núi ngoài hồ thì không cần
        o.hide_render = not info.get('canopy')
    light = lambda kind: bpy.data.objects.new(kind, bpy.data.lights.new(kind, kind))
    sun = light('SUN')
    sc.collection.objects.link(sun)
    sun.data.angle = 0.03
    az, el = map(math.radians, places.MOON)
    d = K.Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    lamps = [light('POINT') for _ in range(8)]
    for q in lamps:
        sc.collection.objects.link(q)
        q.data.shadow_soft_size = 0.12

    def place_lamp(q, at):
        x, y, z = at
        q.data.energy = 100
        if place == 'bamboo-grove' or not info['columns']:
            q.location = (x, y, z + 0.9)  # đèn đá: nguồn đặt trên nóc để thân đèn không che hết sân
            q.data.energy = 24
        else:
            k = 0.42 / 5.95
            q.location = (x - x * k, y - y * k, z - 0.05)  # ngay trước đèn giấy, để đèn không tự che mình

    layers = ['moon', 'sky'] + (['flame'] if info['flame'] else [])
    layers += ['lamp0'] if info['together'] else [f'lamp{i}' for i in range(len(info['lamps']))]
    for layer in layers:
        sun.data.energy = sky.inputs[1].default_value = 0
        for q in lamps:
            q.data.energy = 0
        if layer == 'moon':
            sun.data.energy = 3.14
        elif layer == 'sky':
            sky.inputs[0].default_value = (1, 1, 1, 1)
            sky.inputs[1].default_value = 1
        elif layer == 'flame':
            lamps[0].data.energy, lamps[0].location = 100, info['flame']
        elif info['together']:
            for q, at in zip(lamps, info['lamps']):
                place_lamp(q, at)
        else:
            place_lamp(lamps[0], info['lamps'][int(layer[4:])])
        got = {}
        for o, name in ((K.floor, 'floor'), (near, 'near')):
            t = time.time()
            select([o])
            bpy.ops.object.bake(type='DIFFUSE')
            a = np.empty(res * res * 4, 'f4')
            images[name].pixels.foreach_get(a)
            got[name] = a.reshape(res, res, 4)[..., :3].mean(-1).astype('f2')
            print(f'{layer} {name}: {time.time() - t:.0f} giây', flush=True)
        np.savez_compressed(os.path.join(out, f'{layer}.npz'), **got)
    with open(os.path.join(out, 'stamp.json'), 'w', encoding='utf-8') as fh:
        json.dump({'stamp': stamp(place, res, samples), 'layers': layers}, fh)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else sys.argv[1:]
    opt = lambda name, d: int(argv[argv.index(name) + 1]) if name in argv else d
    if not argv or argv[0].startswith('--'):
        raise SystemExit(__doc__)
    bake(argv[0], opt('--res', 1280), opt('--samples', 28))
