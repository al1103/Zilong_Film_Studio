"""Vẽ bối cảnh 3D bằng OpenGL (chạy được bằng phần mềm, không cần card đồ hoạ), phản chiếu trên sân, rồi ghép các lớp nhân vật vẽ
tay theo chiều sâu, để cột che người, người che cột đúng chỗ."""

import json
import math
import os
import sys

import cv2
import moderngl
import numpy as np

import places
from shaders import DOWN, FINAL, FLOOR, FS, QV, SKY, SPR, TONE, VS

AZ, EL = map(math.radians, places.MOON)
MOON = np.array([math.cos(AZ) * math.cos(EL), math.sin(AZ) * math.cos(EL), math.sin(EL)])


def clean(a, k):
    m = cv2.medianBlur(a, 5)
    a = np.minimum(a, m * 1.35 + 0.004)
    a = np.where(a > m * 1.35 + 0.004, m, a).astype('f4')
    if k == 'floor':
        b = cv2.GaussianBlur(a, (0, 0), 2.2)
        e = np.abs(cv2.GaussianBlur(m, (0, 0), 1.0) - b)
        w = np.clip(1 - e / (0.10 * b + 0.004), 0, 1)
        a = a * (1 - w) + b * w
    else:
        a = cv2.bilateralFilter(a, 7, float(0.12 * a.mean() + 0.05), 2.5)
    return a


class Cam:
    def __init__(s, eye, look, fov=40, roll=0, W=1920, H=1080, shift=(0, 0)):
        s.eye = np.array(eye, float)
        s.look = np.array(look, float)
        s.fov = fov
        s.roll = roll
        s.W = W
        s.H = H
        s.shift = shift
        f = s.look - s.eye
        f /= np.linalg.norm(f)
        r = np.cross(f, [0, 0, 1.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        c, q = math.cos(roll), math.sin(roll)
        s.r = r * c + u * q
        s.u = u * c - r * q
        s.f = f
        s.F = 0.5 * H / math.tan(math.radians(fov) / 2)

    def proj(s, p):
        p = np.asarray(p, float) - s.eye
        z = np.maximum(p @ s.f, 0.02)
        return np.stack([s.W / 2 + s.shift[0] + s.F * (p @ s.r) / z, s.H / 2 + s.shift[1] - s.F * (p @ s.u) / z], -1), p @ s.f

    def scale(s, p):
        return s.F / max(float((np.asarray(p, float) - s.eye) @ s.f), 0.05)

    def ray(s, x, y):
        d = s.f + s.r * (x - s.W / 2 - s.shift[0]) / s.F - s.u * (y - s.H / 2 - s.shift[1]) / s.F
        return d / np.linalg.norm(d)

    def mirror(s):  # máy soi gương qua mặt nước z=0; ảnh ra phải lật dọc
        c = Cam.__new__(Cam)
        c.__dict__.update(s.__dict__)
        m = np.array([1, 1, -1.0])
        c.eye = s.eye * m
        c.look = s.look * m
        c.f = s.f * m
        c.r = s.r * m
        c.u = -(s.u * m)
        c.shift = (s.shift[0], -s.shift[1])
        return c

    def mat(s, near=0.05, far=400):
        V = np.eye(4)
        V[0, :3] = s.r
        V[1, :3] = s.u
        V[2, :3] = -s.f
        V[:3, 3] = -V[:3, :3] @ s.eye
        P = np.zeros((4, 4))
        P[0, 0] = 2 * s.F / s.W
        P[1, 1] = 2 * s.F / s.H
        P[0, 2] = -2 * s.shift[0] / s.W
        P[1, 2] = 2 * s.shift[1] / s.H
        P[2, 2] = -(far + near) / (far - near)
        P[2, 3] = -2 * far * near / (far - near)
        P[3, 2] = -1
        return P @ V


CLIP = 0x3000  # GL_CLIP_DISTANCE0: cắt phần chìm dưới sân khi vẽ ảnh phản chiếu
TINT = {
    'fogA': 'fog', 'fogB': 'fog2', 'skyLo': 'low', 'skyHi': 'high', 'halo': 'halo', 'disc3': 'disc', 'cloudA': 'cloud',
    'cloudB': 'cloud2', 'ambC': 'amb', 'sunC': 'sun',
}  # fmt: skip


class Stage:
    """Một cửa sổ vẽ ngầm cho một bối cảnh. k3: nền 3D vẽ nhỏ hơn khung bấy nhiêu lần rồi phóng lên (nhân vật luôn vẽ đủ cỡ)."""

    def __init__(s, W, H, folder, ms=4, k3=1.0):
        s.OW, s.OH = W, H
        info = places.PLACES[os.path.basename(folder).split('@')[0]]
        s.below = 0 if info['below'] == 'lake' else 1
        s.wet = info['wet']
        s.W, s.H = int(W * k3) // 2 * 2, int(H * k3) // 2 * 2
        c = s.c = moderngl.create_standalone_context(**({'backend': 'egl'} if sys.platform.startswith('linux') else {}))
        m = np.load(os.path.join(folder, 'mesh.npz'))
        s.columns = len(info['columns'])
        s.colp = np.array([[*p[:2]] for p in info['columns']] + [[1e3, 1e3]] * (8 - s.columns))
        s.lamps = np.array(info['lamps'], float)
        s.lamp = np.concatenate([s.lamps, np.zeros((8 - len(s.lamps), 3))])
        s.flame = info['flame']
        s.p = c.program(vertex_shader=VS, fragment_shader=FS)
        s.pf = c.program(vertex_shader=VS, fragment_shader=FLOOR)
        s.ps = c.program(vertex_shader=QV, fragment_shader=SKY)
        s.pt = c.program(vertex_shader=QV, fragment_shader=TONE)
        s.psp = c.program(vertex_shader=QV, fragment_shader=SPR)
        s.pd = c.program(vertex_shader=QV, fragment_shader=DOWN)
        s.pz = c.program(vertex_shader=QV, fragment_shader=FINAL)
        q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4'))
        Q = lambda p: c.vertex_array(p, [(q, '2f', 'p')])
        s.qs, s.qt, s.qsp, s.qd, s.qz = map(Q, (s.ps, s.pt, s.psp, s.pd, s.pz))

        def va(p, a):
            use = [(n, f) for n, f in (('pos', '3f'), ('nor', '3f'), ('uv', '2f'), ('mat', '1f'), ('tag', '1f'))]
            fm = ' '.join(f if n in p else f[0] + 'x4' if f != '1f' else '1x4' for n, f in use)
            return c.vertex_array(p, [(c.buffer(a.tobytes()), fm, *[n for n, _ in use if n in p])])

        s.vn = va(s.p, m['near'])
        s.vfar = va(s.p, m['far'])
        s.vf = va(s.pf, m['floor'])

        def tex(a, rep=True, mip=True, dt='f1'):
            t = c.texture((a.shape[1], a.shape[0]), a.shape[2], a.tobytes(), dtype=dt)
            if mip:
                t.build_mipmaps()
                t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
                t.anisotropy = 4
            else:
                t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = rep
            return t

        T = np.load(os.path.join(folder, 'floor.npz'))
        s.gen = tex(T['gen'])
        s.ftex = tex(T['floor'], False)
        with open(os.path.join(folder, 'stamp.json'), encoding='utf-8') as fh:
            have = json.load(fh)['layers']
        names = ['moon', 'sky', 'flame', *(f'lamp{i}' for i in range(8))]
        maps = {n: dict(np.load(os.path.join(folder, f'{n}.npz'))) for n in have}
        s.lm = {}
        for k in ('floor', 'near'):
            blank = np.zeros_like(maps['moon'][k], 'f4')
            L = [clean(maps[n][k].astype('f4'), k) if n in maps else blank for n in names] + [blank]
            s.lm[k] = [tex(np.stack(L[i : i + 4], -1).astype('f2'), False, False, 'f2') for i in (0, 4, 8)]
        F = lambda w, h, sm=0, d='f2': c.framebuffer(
            [c.renderbuffer((w, h), 4, samples=sm, dtype=d) if sm else c.texture((w, h), 4, dtype=d)],
            c.depth_renderbuffer((w, h), samples=sm) if sm else c.depth_texture((w, h)),
        )
        s.fm = F(s.W, s.H, ms)
        s.fr = F(s.W, s.H)
        s.fd = F(s.W, s.H)
        s.rw, s.rh = W // 2, H // 2
        s.frf = F(s.rw, s.rh)
        s.frfl = c.framebuffer([c.texture((s.rw, s.rh), 4, dtype='f2')])
        s.fl = c.framebuffer([c.texture((W, H), 4)])
        s.fo = c.framebuffer([c.texture((W, H), 4)])
        s.fb = [c.framebuffer([c.texture((W // k, H // k), 4, dtype='f2')]) for k in (4, 8, 16, 32, 64)]
        for f in [s.fr, s.frf, s.fd]:
            f.depth_attachment.compare_func = ''
            f.depth_attachment.filter = (moderngl.NEAREST, moderngl.NEAREST)
        for f in [s.frfl, s.fl, s.fr, s.frf] + s.fb:
            f.color_attachments[0].repeat_x = False
            f.color_attachments[0].repeat_y = False
        s.shm = c.texture((1024, 1024), 4)
        s.shm.write(bytes(1024 * 1024 * 4))
        s.shm.repeat_x = s.shm.repeat_y = False
        s.st = c.texture((W, H), 4)
        s.str = c.texture((s.rw, s.rh), 4)
        for t in (s.st, s.str):
            t.repeat_x = t.repeat_y = False

    def u(s, p, **k):
        for n, v in k.items():
            if n in p:
                if isinstance(v, np.ndarray):
                    p[n].write(v.astype('f4').tobytes())
                else:
                    p[n].value = v

    def common(s, cam, st):
        rip = np.zeros((24, 4))
        r = st.get('rip', [])[-24:]
        if len(r):
            rip[: len(r)] = r
        dl = np.zeros((3, 3))
        dlc = np.zeros((3, 3))
        for i, (p, c) in enumerate(st.get('dyn', [])[:3]):
            dl[i] = p
            dlc[i] = c
        con = np.array([1.0] * s.columns + [0.0] * (8 - s.columns))
        if st.get('fallTag', 0):
            con[st['fallTag'] - 1] = 0
        tint = places.SKIES[st.get('sky', 'night')]
        mz = st.get('md') or (places.MOON[0], *tint['at'])
        a_, e_ = math.radians(mz[0]), math.radians(mz[1])
        k = dict(
            md=np.array(
                [math.cos(a_) * math.cos(e_), math.sin(a_) * math.cos(e_), math.sin(e_), math.cos(math.radians(mz[2]))]
            ),
            eye=cam.eye,
            moon=MOON,
            time=float(st.get('t', 0)),
            amb=float(st.get('amb', 1)),
            moonI=float(st.get('moon', 1)),
            lampW=np.asarray(st.get('lamps', [1] * 8), float),
            lamp=s.lamp,
            below=s.below,
            starK=float(tint['stars']),
            **{a: np.array(tint[b]) for a, b in TINT.items()},
            cI=float(st.get('c', 1)),
            warm=np.array(st.get('warm', (1.0, 0.50, 0.17))) * st.get('warmI', 4.2),
            rip=rip,
            dl=dl,
            dlc=dlc,
            colp=s.colp,
            colOn=con,
            fallTag=int(st.get('fallTag', 0)),
            fall=np.asarray(st.get('fall', np.eye(4))).T,
            flash=float(st.get('flash', 0)),
        )
        s.gen.use(0)
        s.ftex.use(4)
        for p in (s.p, s.pf, s.ps):
            s.u(p, **k)
        for p in (s.p, s.pf):
            for n, i in (('gen', 0), ('lm0', 1), ('lm1', 2), ('lm2', 3), ('ftex', 4), ('refl', 5), ('shm', 6)):
                s.u(p, **{n: i})
        s.u(s.ps, gen=0)

    def lms(s, k):
        [t.use(1 + i) for i, t in enumerate(s.lm[k])]

    def world(s, cam, mir):
        c = s.c
        m = cam.mat()
        if mir:
            M = np.diag([1, 1, -1, 1.0])
            m = m @ M
        s.u(
            s.ps,
            cr=cam.r * ([1, 1, -1] if mir else 1),
            cu=cam.u * ([1, 1, -1] if mir else 1),
            cf=cam.f * ([1, 1, -1] if mir else 1),
            tanh_=(cam.W / 2 / cam.F, cam.H / 2 / cam.F),
            sh_=(2 * cam.shift[0] / cam.W, -2 * cam.shift[1] / cam.H),
            eye=cam.eye * ([1, 1, -1] if mir else 1),
        )
        c.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        s.qs.render(moderngl.TRIANGLE_STRIP)
        c.enable(moderngl.DEPTH_TEST)
        s.u(s.p, vp=m.T, flip=-1.0 if mir else 1.0, eye=cam.eye * ([1, 1, -1] if mir else 1))
        s.lms('near')
        c.enable_direct(CLIP)
        s.vn.render()
        s.vfar.render()
        c.disable_direct(CLIP)
        return m

    def sprites(s, fbo, dep, layers, tex):
        c = s.c
        fbo.use()
        c.disable(moderngl.DEPTH_TEST)
        c.enable(moderngl.BLEND)
        dep.use(1)
        tex.use(0)
        s.u(s.psp, t=0, dep=1, nf=(0.05, 400.0), fogS=np.array(s.haze))
        for L in layers:
            tex.write(L['img'].tobytes() if not L['img'].flags['C_CONTIGUOUS'] else L['img'])
            c.blend_func = (moderngl.ONE, moderngl.ONE) if L.get('add') else (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
            if L.get('mul'):
                c.blend_func = (moderngl.ZERO, moderngl.SRC_COLOR)
            s.u(
                s.psp,
                z=float(L.get('z', 0)),
                soft=float(L.get('soft', 0.12)),
                gain=float(L.get('gain', 1)),
                fogk=float(L.get('fog', 0)),
                zy=tuple(L.get('zy', (0, 0, 1, 0))),
            )
            s.qsp.render(moderngl.TRIANGLE_STRIP)
        c.disable(moderngl.BLEND)

    def render(s, cam, st, layers=(), rlayers=()):
        """layers: ảnh RGBA đã nhân alpha (H, W, 4) uint8, z là chiều sâu; rlayers: ảnh soi gương nửa cỡ."""
        c = s.c
        s.common(cam, st)
        tint = places.SKIES[st.get('sky', 'night')]
        s.haze = ((np.array(tint['fog']) + tint['fog2']) / 2) ** (1 / 2.2)
        s.frf.use()
        c.clear(depth=1.0)
        s.world(cam, True)
        # phản chiếu giữ ở tuyến tính; lớp nhân vật đổi ngược gamma gần đúng bằng gain
        if rlayers:
            s.sprites_lin(s.frf, rlayers)
        s.fm.use()
        c.clear(depth=1.0)
        s.common(cam, st)
        m = s.world(cam, False)
        c.copy_framebuffer(s.fd, s.fm)
        s.fm.use()
        s.frf.color_attachments[0].use(5)
        s.shm.write(st['shm'] if st.get('shm') is not None else bytes(1024 * 1024 * 4))
        s.shm.use(6)
        s.lms('floor')
        s.u(s.pf, vp=m.T, flip=1.0, res=(float(s.W), float(s.H)))
        s.vf.render()
        c.copy_framebuffer(s.fr, s.fm)
        s.fl.use()
        c.disable(moderngl.DEPTH_TEST)
        s.fr.color_attachments[0].use(0)
        s.u(s.pt, t=0, expo=float(st.get('expo', 1.15)), tint=tuple(st.get('tint', (1, 1, 1))))
        s.qt.render(moderngl.TRIANGLE_STRIP)
        s.sprites(s.fl, s.fd.depth_attachment, layers, s.st)
        src = s.fl.color_attachments[0]
        for i, f in enumerate(s.fb):
            f.use()
            src.use(0)
            s.u(s.pd, t=0, d=(1.0 / src.width, 1.0 / src.height), th=0.62 if i == 0 else 0.0)
            s.qd.render(moderngl.TRIANGLE_STRIP)
            src = f.color_attachments[0]
        s.fo.use()
        s.fl.color_attachments[0].use(0)
        [s.fb[k].color_attachments[0].use(i + 1) for i, k in enumerate((1, 2, 4))]
        s.u(
            s.pz,
            t=0,
            b1=1,
            b2=2,
            b3=3,
            seed=float(st.get('seed', 0)),
            bloom=float(st.get('bloom', 0.75)),
            zc=tuple(st.get('zc', (0.5, 0.5))),
            zb=float(st.get('zb', 0)),
            ca=float(st.get('ca', 0)),
            sat=float(st.get('sat', 1.12)),
            vig=float(st.get('vig', 0.45)),
            fade=tuple(st.get('fade', (0, 0, 0))),
            fk=float(st.get('fk', 0)),
        )
        s.qz.render(moderngl.TRIANGLE_STRIP)
        return np.frombuffer(s.fo.read(components=3), 'u1').reshape(s.OH, s.OW, 3)[::-1]

    def sprites_lin(s, fbo, layers):
        s.sprites(fbo, s.frf.depth_attachment, layers, s.str)
