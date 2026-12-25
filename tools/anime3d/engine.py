"""Khối dựng của bộ vẽ anime 3D (docs/anime3d.md): lưới tam giác, máy quay, z-buffer, bản đồ bóng.

Một lưới là (đỉnh, pháp tuyến, tam giác, toạ độ gốc); toạ độ gốc đi theo vật nên vân đá, vân vải không trôi khi vật chuyển động.
"""

import math

import numpy as np
from numba import njit
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes


def nrm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def Rx(a):
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def eul(e):
    return Rz(e[0]) @ Rx(e[1]) @ Ry(e[2])  # yaw, pitch, roll


def basis(z, x):  # columns: x', y', z' with z'=z
    z = nrm(z)
    y = np.cross(z, x)
    if np.linalg.norm(y) < 1e-4:
        y = np.cross(z, [0.3, 1, 0.2])
    y = nrm(y)
    x = np.cross(y, z)
    return np.stack([x, y, z], 1)


# ---------------------------------------------------------------- meshes: (V,N,F,O)
@njit(fastmath=True, cache=True)
def _sdf(pr, k, o, h, n0, n1, n2, cp, cn, hw=0.0):
    out = np.empty((n0, n1, n2), np.float32)
    m = pr.shape[0]
    for i in range(n0):
        x = o[0] + i * h
        for j in range(n1):
            y = o[1] + j * h
            for l in range(n2):
                z = o[2] + l * h
                d = 1e9
                for q in range(m):
                    p = pr[q]
                    bx = p[3] - p[0]
                    by = p[4] - p[1]
                    bz = p[5] - p[2]
                    ax = x - p[0]
                    ay = y - p[1]
                    az = z - p[2]
                    bb = bx * bx + by * by + bz * bz + 1e-9
                    t = (ax * bx + ay * by + az * bz) / bb
                    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                    dx = ax - t * bx
                    dy = ay - t * by
                    dz = az - t * bz
                    e = math.sqrt(dx * dx + dy * dy + dz * dz) - (p[6] + t * (p[7] - p[6]))
                    if d > 1e8:
                        d = e
                    else:
                        g = k - abs(d - e)
                        g = g / k if g > 0 else 0.0
                        d = min(d, e) - g * g * k * 0.25
                q_ = (x - cp[0]) * cn[0] + (y - cp[1]) * cn[1] + (z - cp[2]) * cn[2]
                if hw > 0:
                    q_ = abs(q_) - hw
                out[i, j, l] = d if d > q_ else q_
    return out


def blob(prims, k=0.03, h=0.012, clip=None):
    pr = np.asarray(prims, np.float64)
    r = np.maximum(pr[:, 6], pr[:, 7])[:, None]
    lo = np.minimum(pr[:, :3] - r, pr[:, 3:6] - r).min(0) - 2.5 * h - k * 0.3
    hi = np.maximum(pr[:, :3] + r, pr[:, 3:6] + r).max(0) + 2.5 * h + k * 0.3
    n = np.ceil((hi - lo) / h).astype(int) + 1
    cp, cn = clip[:2] if clip is not None else (np.zeros(3), np.zeros(3))
    d = (
        _sdf(pr, k, lo, h, *n, np.asarray(cp, float), np.asarray(cn, float), float(clip[2]) if len(clip) > 2 else 0.0)
        if clip is not None
        else _sdf(pr, k, lo, h, *n, np.array([0.0, 0, 1e3]), np.array([0.0, 0, 1.0]))
    )
    v, f, nn, _ = marching_cubes(d, 0.0, spacing=(h, h, h))
    return v + lo, nrm(_gradn(d, v / h)), f.astype(np.int32), (v + lo).copy()


def _gradn(d, p):
    g = []
    for a in range(3):
        e = np.zeros(3)
        e[a] = 1.0
        g.append(map_coordinates(d, (p + e).T, order=1, mode='nearest') - map_coordinates(d, (p - e).T, order=1, mode='nearest'))
    return np.stack(g, 1)


def cone(a, b, ra, rb):
    return [*a, *b, ra, rb]


def chunk(size, seed, cuts=9, res=30, bev=0.05, rough=0.02):
    """chiselled stone: smooth max of box planes and random cutting planes"""
    r = np.random.default_rng(seed)
    s = np.asarray(size, float) / 2
    N = [np.array(v, float) for v in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]]
    D = [s[0], s[0], s[1], s[1], s[2], s[2]]
    N = [nrm(n + r.normal(0, 0.09, 3)) for n in N]
    for _ in range(cuts):
        c = nrm(np.sign(r.normal(size=3)) * r.uniform(0.25, 1, 3))
        N.append(c)
        D.append(np.abs(c * s).sum() * r.uniform(0.66, 0.84))
    h = 2 * s.max() / res
    ax = [np.arange(-q * 1.12 - 2 * h, q * 1.12 + 2 * h, h) for q in s]
    X = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    b = bev * s.min() * 2
    acc = 0
    for n, d in zip(N, D):
        acc = acc + np.exp(np.clip((X @ n - d) / b * 2.2, -40, 40))
    f = np.log(acc) * b / 2.2
    ph = r.uniform(0, 6, 3)
    q = X / s.max() * 5
    f = f + rough * s.min() * (
        np.sin(q[..., 0] * 1.7 + ph[0]) * np.sin(q[..., 1] * 2.1 + ph[1]) * np.sin(q[..., 2] * 1.9 + ph[2])
    )
    v, fc, _, _ = marching_cubes(f, 0.0, spacing=(h,) * 3)
    o = np.array([a[0] for a in ax])
    return v + o, nrm(_gradn(f, v / h)), fc.astype(np.int32), v + o


def tube(pts, rad, n=10, O=None):
    pts = np.asarray(pts, float)
    rad = np.broadcast_to(np.asarray(rad, float), (len(pts),))
    V = []
    N = []
    ref = np.array([0.13, 0.2, 0.97])
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for i in range(len(pts)):
        t = nrm(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        x = np.cross(t, ref)
        x = nrm(x if np.linalg.norm(x) > 0.05 else np.cross(t, [1, 0, 0]))
        y = np.cross(t, x)
        ref = np.cross(x, t)
        c = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        V.append(pts[i] + c * rad[i])
        N.append(c)
    F = []
    for i in range(len(pts) - 1):
        for j in range(n):
            p = i * n + j
            q = i * n + (j + 1) % n
            F += [(p, q, p + n), (q, q + n, p + n)]
    V = np.concatenate(V)
    N = np.concatenate(N)
    for e, s in ((0, -1), (len(pts) - 1, 1)):
        c = len(V)
        V = np.vstack([V, pts[e]])
        N = np.vstack([N, nrm(pts[e] - pts[e - s])])
        F += [(e * n + j, e * n + (j + 1) % n, c) for j in range(n)]
    s = np.concatenate([np.repeat(np.arange(len(pts)), n), [0, len(pts) - 1]]) / max(1, len(pts) - 1)
    return V, N, np.array(F, np.int32), (np.stack([s, s * 0, s * 0], 1) if O is None else V.copy())


def revolve(prof, n=36):
    prof = np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = []
    N = []
    F = []
    for i, (r, z) in enumerate(prof):
        p, q = prof[max(i - 1, 0)], prof[min(i + 1, len(prof) - 1)]
        d = q - p
        nn = nrm(np.array([d[1], -d[0]]) + 1e-9)
        V.append(np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + z], 1))
        N.append(np.stack([np.cos(a) * nn[0], np.sin(a) * nn[0], 0 * a + nn[1]], 1))
    for i in range(len(prof) - 1):
        for j in range(n):
            p = i * n + j
            q = i * n + (j + 1) % n
            F += [(p, q, p + n), (q, q + n, p + n)]
    V = np.concatenate(V)
    return V, np.concatenate(N), np.array(F, np.int32), V.copy()


def ball(seed=0, n=18, amp=0.18):
    r = np.random.default_rng(seed)
    V, N, F, O = revolve([(max(math.sin(t), 1e-4), -math.cos(t)) for t in np.linspace(0, np.pi, n)], 2 * n)
    ph = r.uniform(0, 6, (4, 3))
    fr = r.uniform(1.6, 3.4, (4, 3))
    d = sum(np.sin((V * fr[i] + ph[i]).sum(1) * 1.3) for i in range(4)) / 4
    P = V * (1 + amp * d)[:, None]
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    NN = np.zeros_like(P)
    for k in range(3):
        np.add.at(NN, F[:, k], fn)
    NN = nrm(NN)
    s = np.sign((NN * V).sum(1, keepdims=True) + 1e-9)
    return P, NN * s, F, P.copy()


def box(size):
    s = np.asarray(size, float) / 2
    V = []
    N = []
    F = []
    for a in range(3):
        for sg in (-1, 1):
            u, v = [(1, 2), (0, 2), (0, 1)][a]
            b = len(V)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3)
                p[a] = sg * s[a]
                p[u] = i * s[u]
                p[v] = j * s[v]
                V.append(p)
                n = np.zeros(3)
                n[a] = sg
                N.append(n)
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    V = np.array(V)
    return V, np.array(N), np.array(F, np.int32), V.copy()


def xf(m, R=None, t=(0, 0, 0), s=1.0):
    V, N, F, O = m
    s = np.asarray(s, float)
    V = V * s
    N = N / s if s.ndim else N
    if R is not None:
        V = V @ R.T
        N = N @ R.T
    return V + np.asarray(t, float), nrm(N), F, O


def join(ms):
    o = 0
    V = []
    N = []
    F = []
    O = []
    for v, n, f, ob in ms:
        V.append(v)
        N.append(n)
        F.append(f + o)
        O.append(ob)
        o += len(v)
    return np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(O)


class Scene:
    def __init__(s):
        s.p = []
        s.o = 0
        s.m = []

    def add(s, mesh, mat, lid, cast=True):
        V, N, F, O = mesh
        s.p.append((V, N, F + s.o, O))
        s.o += len(V)
        s.m.append((len(F), mat, lid, cast))

    def pack(s):
        V = np.concatenate([p[0] for p in s.p]).astype(np.float64)
        N = np.concatenate([p[1] for p in s.p]).astype(np.float32)
        F = np.concatenate([p[2] for p in s.p]).astype(np.int32)
        O = np.concatenate([p[3] for p in s.p]).astype(np.float32)
        c = [m[0] for m in s.m]
        M = np.repeat([m[1] for m in s.m], c).astype(np.int16)
        L = np.repeat([m[2] for m in s.m], c).astype(np.int32)
        C = np.repeat([m[3] for m in s.m], c)
        return V, N, F, O, M, L, C


class Cam:
    def __init__(s, pos, look, fov, roll=0):
        s.pos = np.array(pos, float)
        s.f = nrm(np.array(look, float) - s.pos)
        r = nrm(np.cross(s.f, [0, 0, 1]))
        u = np.cross(r, s.f)
        a = math.radians(roll)
        s.r = r * math.cos(a) + u * math.sin(a)
        s.u = u * math.cos(a) - r * math.sin(a)
        s.fov = fov

    def scale(s, H):
        return H / 2 / math.tan(math.radians(s.fov) / 2)

    def proj(s, P, W, H):
        d = np.atleast_2d(P) - s.pos
        z = d @ s.f
        k = s.scale(H)
        zz = np.where(z > 0.05, z, np.nan)
        return np.stack([W / 2 + d @ s.r / zz * k, H / 2 - d @ s.u / zz * k, z], 1)


@njit(fastmath=True, cache=True)
def raster(S, F, N, O, M, L, zb, mb, lb, nb, ob):
    H, W = zb.shape
    for t in range(F.shape[0]):
        a, b, c = F[t, 0], F[t, 1], F[t, 2]
        za, zc, zd = S[a, 2], S[b, 2], S[c, 2]
        if za < 0.06 or zc < 0.06 or zd < 0.06:
            continue
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9:
            continue
        mx = min(x0, x1, x2)
        Mx = max(x0, x1, x2)
        my = min(y0, y1, y2)
        My = max(y0, y1, y2)
        if Mx < 0 or My < 0 or mx >= W or my >= H:
            continue
        X0 = max(0, int(math.ceil(mx - 0.5)))
        X1 = min(W - 1, int(math.floor(Mx - 0.5)))
        Y0 = max(0, int(math.ceil(my - 0.5)))
        Y1 = min(H - 1, int(math.floor(My - 0.5)))
        ia, ib, ic = 1 / za, 1 / zc, 1 / zd
        q = 1 / ar
        for y in range(Y0, Y1 + 1):
            py = y + 0.5
            for x in range(X0, X1 + 1):
                px = x + 0.5
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) * q
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) * q
                w2 = 1 - w0 - w1
                if w0 < -1e-7 or w1 < -1e-7 or w2 < -1e-7:
                    continue
                iz = w0 * ia + w1 * ib + w2 * ic
                if iz <= zb[y, x]:
                    continue
                zb[y, x] = iz
                mb[y, x] = M[t]
                lb[y, x] = L[t]
                k0 = w0 * ia / iz
                k1 = w1 * ib / iz
                k2 = w2 * ic / iz
                for k in range(3):
                    nb[y, x, k] = k0 * N[a, k] + k1 * N[b, k] + k2 * N[c, k]
                    ob[y, x, k] = k0 * O[a, k] + k1 * O[b, k] + k2 * O[c, k]


@njit(fastmath=True, cache=True)
def shadowmap(S, F, C, D):
    H, W = D.shape
    for t in range(F.shape[0]):
        if not C[t]:
            continue
        a, b, c = F[t, 0], F[t, 1], F[t, 2]
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9:
            continue
        X0 = max(0, int(min(x0, x1, x2)))
        X1 = min(W - 1, int(max(x0, x1, x2)) + 1)
        Y0 = max(0, int(min(y0, y1, y2)))
        Y1 = min(H - 1, int(max(y0, y1, y2)) + 1)
        q = 1 / ar
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                w0 = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) * q
                w1 = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) * q
                w2 = 1 - w0 - w1
                if w0 < -0.01 or w1 < -0.01 or w2 < -0.01:
                    continue
                d = w0 * S[a, 2] + w1 * S[b, 2] + w2 * S[c, 2]
                if d < D[y, x]:
                    D[y, x] = d
