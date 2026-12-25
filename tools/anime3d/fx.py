"""Hiệu ứng vẽ tay: khối bụi, mảnh vụn, lá bay, vệt vũ khí (vật 3D) và tia lửa, vòng chấn động, nét tốc độ, khung chớp (vẽ 2D).

Mọi thứ tính lại từ số khung và đồng hồ truyện `clock[khung]` (số khung truyện đã trôi), không nhớ khung trước.
"""

import math

import cv2
import numpy as np

from engine import Rx, Rz, ball, chunk, eul, join, nrm, xf
from shade import DUST, LEAF, STONE


def ease01(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _puff(seed):
    r = np.random.default_rng(seed)
    m = [xf(ball(seed, 14, 0.22), None, (0, 0, 0), 0.62)]
    for i in range(8):
        d = nrm(r.normal(size=3))
        m.append(xf(ball(seed * 9 + i, 10, 0.22), None, d * r.uniform(0.45, 0.72), r.uniform(0.28, 0.46)))
    v, n, f, o = join(m)
    return v, nrm(n * 0.55 + nrm(v) * 0.45), f, v.copy()


PUFFS = [_puff(i) for i in range(5)]
CHIPS = [chunk((0.2, 0.17, 0.15), 40 + i, cuts=6, res=12, bev=0.03) for i in range(5)]
LEAVES = np.random.default_rng(4).uniform(0, 1, (70, 7))


class Emitters:
    """Bụi và mảnh vụn, gieo một lần cho cả phim. Thời điểm tính bằng khung phim."""

    def __init__(self, seed=8):
        self.r = np.random.default_rng(seed)
        self.dust = []
        self.bits = []

    def ring(self, f0, c, n, v, sz, life, up=0.5, near=lambda a, c: 1):
        """Vòng bụi n cụm toả ra từ c với tốc độ v; life tính bằng khung. near(góc, tâm): thu nhỏ cụm sát ống kính."""
        r = self.r
        for i in range(n):
            a = 6.283 * (i + r.uniform(0, 1)) / n
            s = r.uniform(0.6, 1.25)
            t0 = f0 + r.uniform(0, 1.2)
            p = np.array(c) + [math.cos(a) * 0.35, math.sin(a) * 0.35, 0.08]
            vel = np.array([math.cos(a) * v * s, math.sin(a) * v * s, up * r.uniform(0.2, 1.6)])
            size = sz * r.uniform(0.6, 1.3) * near(a, c)
            self.dust.append((t0, p, vel, size, life * r.uniform(0.7, 1.2), i % 5, r.uniform(0, 360)))

    def chips(self, f0, c, n, v, up, sz):
        """n mảnh đá văng ra từ c: v tản ngang, up bay lên, sz cỡ mảnh."""
        r = self.r
        for i in range(n):
            p = np.array(c, float) + r.normal(0, 0.15, 3) * [1, 1, 0.3]
            vel = np.array([r.normal(0, v), r.normal(0, v), up * r.uniform(0.4, 1.3)])
            self.bits.append((f0, p, vel, sz * r.uniform(0.4, 1.7), i % 5, r.normal(0, 500, 3)))


def particles(S, em, f, clock, hide=lambda f0: False, rest=lambda p, v: True):
    """Bụi và mảnh vụn ở khung f. hide(khung sinh): giấu ở cảnh này; rest(chỗ, tốc độ): mảnh có nằm lại trên sân không."""
    now = lambda x: np.interp(x, range(len(clock)), clock)
    st = now(f)
    n = 600
    for f0, p, v, sz, life, k, ro in em.dust:
        t = st - now(f0)
        if t < 0 or t > life or hide(f0):
            continue
        u = t / life
        s = sz * min(1, (t + 0.6) / 2.2) ** 0.6 * (1 + 0.5 * u) * (1 - ease01(0.45, 1.0, u))
        if s < 0.012:
            continue
        pos = p + v * (1 - math.exp(-t / 24 * 5.5)) / 5.5 + [0, 0, 0.35 * u * sz * 2]
        pos[2] = max(pos[2], s * 0.25)
        n += 1
        S.add(xf(PUFFS[k], Rz(ro) @ Rx(ro * 1.3 + t * 4), pos, s), DUST, n, False)
    n = 1200
    for f0, p, v, sz, k, w in em.bits:
        t = (st - now(f0)) / 24
        n += 1
        if t < 0 or hide(f0):
            continue
        z = p[2] + v[2] * t - 5.6 * t * t
        fl = 0.065 * sz
        tt = t
        if z < fl:  # nảy nhẹ một lần rồi nằm yên
            if not rest(p, v):
                continue
            t1 = (v[2] + math.sqrt(max(0, v[2] ** 2 + 4 * 5.6 * (p[2] - fl)))) / 11.2
            dt = t - t1
            vb = 0.28 * abs(v[2] - 11.2 * t1)
            z = max(fl, fl + vb * dt - 5.6 * dt * dt)
            tt = t1 + min(dt, 0.35) * 0.4
        S.add(xf(CHIPS[k], eul(w * tt), (p[0] + v[0] * tt, p[1] + v[1] * tt, z), sz), STONE, n)


def leaves(S, seconds, wind, eye):
    """70 chiếc lá trôi trong hộp 9x9x7 m quanh máy quay."""
    n = 1500
    for q in LEAVES:
        t = seconds
        b = np.array([q[0] * 9 - 4.5, q[1] * 9 - 4.5, q[2] * 7])
        p = b + wind * 0.45 * t + np.array([0.4 * math.sin(t * 3 + q[3] * 6), 0.4 * math.cos(t * 2.6 + q[4] * 6), -0.55 * t])
        p = (p - (eye - [4.5, 4.5, 3])) % np.array([9, 9, 7]) + eye - [4.5, 4.5, 3]
        if p[2] < 0.05 or np.linalg.norm(p - eye) < 1.1:
            continue
        d = Rz(q[3] * 360 + t * 200) @ Rx(q[4] * 360 + t * 330)
        L = 0.05 + 0.05 * q[5]
        V = np.array([[0, -L, 0], [L * 0.28, 0, 0.0], [0, L, 0], [-L * 0.28, 0, 0]]) @ d.T + p
        n += 1
        S.add((V, np.repeat([d[:, 2]], 4, 0), np.array([[0, 1, 2], [0, 2, 3]], np.int32), V * 0 + q[5]), LEAF, n, False)


def trail(pts_a, pts_b):
    """Dải sáng giữa hai điểm đang chuyển động. Toạ độ gốc x: 0 mới..1 cũ, y: ngang dải."""
    n = len(pts_a)
    V = []
    O = []
    for i in range(n):
        V += [pts_a[i], pts_b[i]]
        O += [[1 - i / (n - 1), 0, 0], [1 - i / (n - 1), 1, 0]]
    F = []
    for i in range(n - 1):
        p = 2 * i
        F += [(p, p + 1, p + 2), (p + 1, p + 3, p + 2)]
    V = np.array(V)
    return V, np.zeros_like(V) + [0, 0, 1.0], np.array(F, np.int32), np.array(O, float)


class Picture:
    """Ảnh của một khung đang vẽ dở, cùng máy quay và bản đồ độ sâu, để vẽ hiệu ứng 2D lên trên."""

    def __init__(self, img, cam, lb, zb, f):
        self.img, self.cam, self.lb, self.zb, self.f = img, cam, lb, zb, f
        self.H, self.W = img.shape[:2]
        self.u = min(self.W, self.H) / 1080
        self.yy, self.xx = np.mgrid[0 : self.H, 0 : self.W].astype(np.float32)

    def at(self, p):
        """Điểm 3D -> (x, y, khoảng cách) trên ảnh; NaN khi ở sau máy."""
        return self.cam.proj(p, self.W, self.H)[0]

    def polar(self, c):
        return np.arctan2(self.yy - c[1], self.xx - c[0]), np.hypot(self.xx - c[0], self.yy - c[1]) / self.H

    def glow_lines(self, pairs, col, al, th):
        ov = np.zeros_like(self.img)
        for a, b in pairs:
            cv2.line(ov, tuple(int(v * 8) for v in a), tuple(int(v * 8) for v in b), col, max(1, int(th)), cv2.LINE_AA, 3)
        self.img = self.img + ov * al

    def sparks(self, t, p0, n, v, life, seed, col=(1.0, 0.75, 0.35), g=9.0):
        """Tia lửa văng từ p0; t là số giây truyện kể từ lúc chạm."""
        if t < 0 or t > life:
            return
        q = np.random.default_rng(seed)
        d = nrm(q.normal(size=(n, 3)) + [0, -0.35, 0.35]) * v * q.uniform(0.3, 1.2, (n, 1))
        L = q.uniform(0.4, 1, n) * life
        W, H = self.W, self.H
        pts = []
        for i in range(n):
            if t < L[i]:
                x = lambda s: p0 + d[i] * (1 - math.exp(-4 * s)) / 4 + np.array([0, 0, -g * s * s / 2])
                a, b = self.at(x(t)), self.at(x(max(0, t - 0.045)))
                if np.isfinite(a).all() and np.isfinite(b).all():
                    if max(abs(a[0]), abs(b[0])) < 4 * W and max(abs(a[1]), abs(b[1])) < 4 * H:
                        pts.append((a[:2], b[:2]))
        self.glow_lines(pts, col, 1.3 * (1 - t / life) ** 0.5, 3.2 * self.u)

    def embers(self, t, amount, origin=(0.0, 3.0)):
        """Tàn lửa bay lên quanh `origin` sau vụ nổ, t giây kể từ lúc nổ."""
        q = np.random.default_rng(6)
        pts = []
        for _ in range(70):
            a = q.uniform(0, 1, 5)
            x = origin[0] + (a[0] - 0.5) * 6 + math.sin(t * 2 + a[3] * 6) * 0.3 + t * 0.8
            c = self.at(np.array([x, origin[1] - 2.0 + a[1] * 4, 0.3 + a[2] * 3.4 + t * (0.3 + 0.5 * a[3])]))
            if np.isfinite(c).all():
                y_, x_ = min(self.H - 1, max(0, int(c[1]))), min(self.W - 1, max(0, int(c[0])))
                if self.zb[y_, x_] < 1 / c[2]:
                    pts.append((c[:2], c[:2] + [1.5 * self.u, -2 * self.u]))
        self.glow_lines(pts, (1.0, 0.55, 0.16), 1.1 * amount * (0.6 + 0.4 * math.sin(self.f)), 4 * self.u)

    def shock_ring(self, t, c, v, life, a):
        """Vòng chấn động lan trên mặt sân; t và life tính bằng khung."""
        if not 0 <= t < life:
            return
        R = v * (1 - math.exp(-t / 4.0))
        W, H = self.W, self.H
        pts = []
        for z in np.linspace(0, 6.283, 90):
            q = self.at(np.array([c[0] + R * math.cos(z), c[1] + R * math.sin(z), 0.06]))
            seen = np.isfinite(q).all() and 0 <= q[0] < W and 0 <= q[1] < H and self.zb[int(q[1]), int(q[0])] < 1.03 / q[2]
            pts.append(q[:2] if seen else None)
        seg = [(p, q) for p, q in zip(pts, pts[1:]) if p is not None and q is not None]
        self.glow_lines(
            [(p, q) for p, q in seg if max(abs(p).max(), abs(q).max()) < 4 * H], (0.9, 1.0, 1.0), a * (1 - t / life), 7 * self.u
        )

    def shafts(self, c, k, turn):
        """Chùm sáng cam toả từ điểm c trên ảnh, độ mạnh k."""
        th, rr = self.polar(c)
        q = np.random.default_rng(9)
        s = np.zeros((self.H, self.W), np.float32)
        for _ in range(11):
            a = q.uniform(-3.14, 3.14) + turn
            wd = q.uniform(0.02, 0.07)
            dd = np.abs((th - a + np.pi) % (2 * np.pi) - np.pi)
            s += np.clip(1 - dd / wd, 0, 1) * q.uniform(0.4, 1)
        self.img += np.array([1.0, 0.72, 0.34], np.float32) * (np.clip(s, 0, 1.4) * np.exp(-rr * 3.0) * k * 1.1)[..., None]
        self.img += np.array([1.0, 0.75, 0.4], np.float32) * (np.exp(-((rr * 9) ** 2)) * k * 1.5)[..., None]

    def bloom(self):
        W, H, u = self.W, self.H, self.u
        q = cv2.resize(self.img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        b = np.clip(q - 0.88, 0, 2.0)
        b = cv2.GaussianBlur(b, (0, 0), 7 * u) * 0.55 + cv2.GaussianBlur(b, (0, 0), 26 * u) * 0.55
        self.img += cv2.resize(b, (W, H))

    def speed_lines(self, c, a, n=130, inner=0.30, seed=0, col=(1, 1, 1)):
        """Nét tốc độ chụm về điểm c."""
        W, H = self.W, self.H
        q = np.random.default_rng(seed)
        ov = np.zeros((H, W), np.float32)
        for _ in range(n):
            an = q.uniform(0, 6.283)
            r0 = q.uniform(inner, inner + 0.35) * H
            wd = q.uniform(0.002, 0.009)
            p = [(c[0] + math.cos(an) * r0, c[1] + math.sin(an) * r0)]
            p += [(c[0] + math.cos(an + s * wd) * H * 1.6, c[1] + math.sin(an + s * wd) * H * 1.6) for s in (-1, 1)]
            cv2.fillConvexPoly(ov, (np.array(p) * 8).astype(np.int32), 1.0, cv2.LINE_AA, 3)
        self.img += (np.array(col, np.float32) - self.img) * (ov * a)[..., None]

    def impact(self, c, dark, seed, hero, foe):
        """Khung chớp hai màu lúc đòn chạm. hero, foe: khoảng số vật (đầu, cuối) của người đánh và kẻ trúng đòn."""
        H, W = self.H, self.W
        img, lb = self.img, self.lb
        hm = (lb >= hero[0]) & (lb < hero[1])
        gm = (lb >= foe[0]) & (lb < foe[1])
        q = np.random.default_rng(seed)
        th, rr = self.polar(c)
        n = np.interp(th.ravel(), np.linspace(-np.pi, np.pi, 181), q.uniform(0, 1, 181)).reshape(H, W)
        burst = rr < 0.10 + 0.30 * n**3
        g = img.mean(2)
        ed = g < 0.17
        if not dark:
            o = np.ones((H, W, 3), np.float32) * [1.0, 0.97, 0.90]
            o[(n > 0.70) & (rr > 0.12)] = [0.90, 0.16, 0.10]
            o[gm] = [0.05, 0.04, 0.09]
            o[gm & (g > 0.62)] = [1.0, 0.55, 0.15]
            o[hm] = [0.05, 0.04, 0.09]
            o[hm & (g > 0.62)] = [1.0, 0.97, 0.9]
            o[burst & ~hm & ~gm] = [1, 1, 1]
        else:
            o = np.ones((H, W, 3), np.float32) * [0.04, 0.03, 0.08]
            o[(n > 0.66) & (rr > 0.05)] = [0.95, 0.92, 0.85]
            o[gm] = [0.80, 0.12, 0.08]
            o[gm & ed] = [0.04, 0.03, 0.08]
            o[hm] = [1.0, 0.97, 0.9]
            o[hm & ed] = [0.04, 0.03, 0.08]
            o[rr < 0.035 + 0.06 * n] = [1, 1, 1]
        self.img = cv2.GaussianBlur(o.astype(np.float32), (0, 0), 0.8 * self.u)

    def flash(self, c, size=0.22):
        rr = self.polar(c)[1]
        self.img += np.array([1.0, 0.97, 0.9], np.float32) * (np.exp(-((rr / size) ** 2)) * 0.95 + 0.05)[..., None]

    def wash(self, keep, col, a):
        self.img = self.img * keep + np.array(col, np.float32) * a

    def zoom_blur(self, c, amt):
        """Nhoè toả từ điểm c, kèm lệch màu đỏ và lam."""
        W, H = self.W, self.H
        c = np.clip(c[:2], [0, 0], [W, H])
        warp = lambda im, s: cv2.warpAffine(
            im, np.float32([[s, 0, c[0] * (1 - s)], [0, s, c[1] * (1 - s)]]), (W, H), borderMode=cv2.BORDER_REFLECT
        )
        acc = 0
        for i in range(8):
            acc = acc + warp(self.img, 1 + amt * i / 7)
        self.img = acc / 8
        k = 1 + amt * 0.18
        for ch, s in ((0, k), (2, 1 / k)):
            self.img[..., ch] = warp(self.img[..., ch], s)

    def grade(self, seed):
        """Chỉnh màu cuối: nén vùng cháy, tăng màu, tối góc, hạt phim."""
        W, H = self.W, self.H
        img = np.clip(self.img, 0, None).astype(np.float32)
        img = np.where(img > 0.8, 0.8 + 0.2 * np.tanh((img - 0.8) / 0.35), img)
        lum = img @ np.array([0.3, 0.59, 0.11], np.float32)
        img = lum[..., None] + (img - lum[..., None]) * 1.14
        img = np.clip(img, 0, 1)
        img = img * (1 - 0.10) + 0.10 * img * img * (3 - 2 * img)
        v = (self.xx / W - 0.5) ** 2 * 1.1 + (self.yy / H - 0.5) ** 2 * 0.9
        img *= (1 - 0.55 * np.clip(v - 0.08, 0, 1))[..., None]
        self.img = img + np.random.default_rng(seed).normal(0, 0.011, (H, W, 1)).astype(np.float32)
