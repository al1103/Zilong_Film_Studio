"""Vẽ một khung: dựng lưới, z-buffer, bóng đổ, tô phẳng, nét mực, vệt sáng, rồi hiệu ứng 2D.

Một phim (film) là đối tượng có:
  frames, table            số khung, bảng chất liệu (shade.Table)
  camera(f), light(f)      máy quay; (hướng sáng, màu sáng, hướng trăng, cỡ trăng, sương, độ ướt sân)
  centre(f)                tâm vùng có bóng đổ
  build(f)                 (engine.Scene, đèn, bán kính nứt, điểm nứt, độ sáng than hồng)
  trails(f)                [(lưới fx.trail, màu, độ mạnh)]
  glow(f, pic), hits(f, pic), finish(f, pic)   vẽ hiệu ứng trước bloom, sau bloom, và sau chỉnh màu
"""

import math

import cv2
import numpy as np

from engine import nrm, raster, shadowmap
from fx import Picture
from shade import ink, shade, sky_table

FPS = 24
INK = np.array([0.035, 0.040, 0.085])


def _view(cam, V, W, H):
    k = cam.scale(H)
    d = V - cam.pos
    z = d @ cam.f
    zz = np.where(np.abs(z) < 1e-6, 1e-6, z)
    return np.stack([W / 2 + d @ cam.r / zz * k, H / 2 - d @ cam.u / zz * k, z], 1), k


def _buffers(H, W):
    return (
        np.zeros((H, W), np.float32),
        np.zeros((H, W), np.int16),
        np.zeros((H, W), np.int32),
        np.zeros((H, W, 3), np.float32),
        np.zeros((H, W, 3), np.float32),
    )


def _shadows(mesh, Ld, cen, ext, n):
    V, N, F, O, M, L, C = mesh
    r = nrm(np.cross(Ld, [0, 0, 1]))
    u = np.cross(r, Ld)
    sc = n / ext
    q = V - cen
    D = np.full((n, n), 1e9, np.float32)
    shadowmap(np.stack([(q @ r) * sc + n / 2, (q @ u) * sc + n / 2, -(q @ Ld)], 1), F, C, D)
    return D, r, u, sc


def _add_trail(img, zb, cam, mesh, col, strength):
    H, W = zb.shape
    Vt, Nt, Ft, Ot = mesh
    s, _ = _view(cam, Vt, W, H)
    z2, m2, l2, n2, o2 = _buffers(H, W)
    ones = np.ones(len(Ft), np.int16)
    raster(s, Ft, Nt.astype(np.float32), Ot.astype(np.float32), ones, ones.astype(np.int32), z2, m2, l2, n2, o2)
    a = (m2 > 0) & (z2 > zb * 0.985)
    q = np.clip(1 - o2[..., 0], 0, 1) ** 1.3
    ac = o2[..., 1]
    streak = 0.55 + 0.45 * np.sin(ac * 37 + 3 * np.sin(ac * 11))
    core = np.exp(-(((ac - 0.86) / 0.10) ** 2)) * 1.2 if col[2] < 0.9 else np.exp(-(((ac - 0.5) / 0.33) ** 2)) * 0.3
    al = a * np.clip(q * (streak * 0.55 + core), 0, 1) * strength
    img += (np.array(col, np.float32) * 1.15 - img * 0.35) * np.clip(al, 0, 1)[..., None]
    return img


def frame(film, f, W=1080, H=1920, ssaa=2):
    """Khung f, ảnh RGB 8 bit cỡ W x H. ssaa: vẽ to gấp mấy lần rồi thu lại cho nét mịn."""
    cv2.setNumThreads(1)
    cam = film.camera(f)
    Ld, kc, md, mr, fog, wet = film.light(f)
    scn, lamps, crack, gem, dim = film.build(f)
    mesh = scn.pack()
    V, N, F, O, M, L, C = mesh
    w, h = W * ssaa, H * ssaa
    s, k = _view(cam, V, w, h)
    zb, mb, lb, nb, ob = _buffers(h, w)
    raster(s, F, N, O, M, L, zb, mb, lb, nb, ob)
    cen = film.centre(f)
    D, sr, su, sc = _shadows(mesh, Ld, cen, 15.0, 2600 if ssaa > 1 else 1300)
    c = np.stack([cam.pos, cam.f, cam.r, cam.u])
    img = np.zeros((h, w, 3), np.float32)
    kind, rgb, expr = film.table.arrays()
    for row, ex in film.faces(f).items():
        expr[row] = ex
    sk = sky_table(film.sky)
    lamps = np.asarray(lamps, float).reshape(-1, 7)
    gem = np.asarray(gem, float)
    kc = np.array(kc, float)
    shade(
        zb, mb, nb, ob, c, k, Ld, kc, D, sr, su, sc, cen, md, mr, 1.0, lamps, fog,
        float(crack), gem, kind, rgb, expr, sk, f / 24.0, img, float(wet), float(dim),
    )  # fmt: skip
    kinds = kind[mb]
    img = ink(zb, kinds, lb, nb, img, k, 1.7 * min(W, H) / 1080 * ssaa, fog, INK)
    for m, col, st in film.trails(f):
        img = _add_trail(img, zb, cam, m, col, st)
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA) if ssaa > 1 else img
    small = lambda b, ip=cv2.INTER_NEAREST: cv2.resize(b.astype(np.float32), (W, H), interpolation=ip)
    pic = Picture(img, cam, small(lb), small(zb, cv2.INTER_AREA), f)
    film.glow(f, pic)
    pic.bloom()
    film.hits(f, pic)
    pic.grade(int(f * 10) + 3)
    film.finish(f, pic)
    return (np.clip(pic.img, 0, 1) * 255 + 0.5).astype(np.uint8)


def shake(f, f0, amp, dec=5.0, s=0):
    """Rung máy tắt dần từ khung f0."""
    if f < f0:
        return np.zeros(3)
    t = f - f0
    a = amp * math.exp(-t / dec)
    return a * np.array([math.sin(t * 2.9 + s), 0, math.cos(t * 3.7 + s * 2)])
