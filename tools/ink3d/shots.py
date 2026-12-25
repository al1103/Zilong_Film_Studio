"""Phim viết tay: tư thế theo khoá, máy quay theo khoá, quay chậm, chụp sắt trên xích, và các mẫu có sẵn (chạy, đi, đèn, nước, bụi).

Một phim là thư mục có film.py khai `SHOTS = [Shot(...), ...]`. Mẫu: examples/ink3d/giu-lua/. Cách viết: docs/ink3d.md.
"""

import math

import numpy as np

import places
import spray as fx
from bones import EASE, Track, V, adir, nrm, rot, solve  # noqa: F401  (film.py lấy từ đây)
from compose import COLD, DARK, FPS, RED, Fig, Flow, frame, lighting, state, tinted  # noqa: F401
from glview import Cam
from pen import INK, chain, cone, spline  # noqa: F401
from people import cast  # noqa: F401


def keyed(K, t):
    """Giá trị ở thời điểm t của danh sách khoá [(t, giá trị, kiểu)]. Kiểu 'sp' là lượn mượt qua mọi khoá."""
    if t <= K[0][0]:
        return np.asarray(K[0][1], float)
    for i in range(1, len(K)):
        if t <= K[i][0]:
            a, b = K[i - 1], K[i]
            u, e = (t - a[0]) / (b[0] - a[0]), b[2] if len(b) > 2 else 'io'
            p1, p2 = np.asarray(a[1], float), np.asarray(b[1], float)
            if e != 'sp':
                w = EASE[e](u)
                return p1 * (1 - w) + p2 * w
            p0, p3 = np.asarray(K[max(i - 2, 0)][1], float), np.asarray(K[min(i + 1, len(K) - 1)][1], float)
            return 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u**3)
    return np.asarray(K[-1][1], float)


def tmap(M, f):
    """Khung phim -> thời gian hành động, theo bảng [(khung, thời gian)]. Không có bảng thì bằng nhau."""
    return float(np.interp(f, [m[0] for m in M], [m[1] for m in M])) if M else float(f)


def slack(a, b, sag, t, n=26, wave=0.0):
    """Các điểm của sợi xích từ a tới b, võng `sag` mét, gợn `wave` mét."""
    u = np.linspace(0, 1, n)[:, None]
    d = b - a
    p = a + d * u
    p[:, 2] -= (4 * u * (1 - u) * sag)[:, 0]
    if wave:
        s = nrm(np.cross(d, [0, 0, 1.0]))
        p = p + (s * np.sin(u * 13 - t * 1.1) + V(0, 0, 1) * np.cos(u * 11 - t * 0.9) * 0.6) * wave * np.sin(u * math.pi)
    p[:, 2] = np.maximum(p[:, 2], 0.03)
    return p


class Shot:
    """Một cảnh dài n khung.

    cam     [(khung, máy, điểm nhìn, góc mở, nghiêng, kiểu)]; follow(shot, f): độ dời máy theo người
    tracks  {tên nhân vật: Track}
    time    [(khung, thời gian hành động)]: quay chậm, khựng hình
    cone    chụp sắt ở đầu xích của `holder`: khoá [(t, đỉnh hoặc ('H', lệch so với tay), hướng, kiểu, vòng cung)] hoặc hàm(shot, t)
    chain   hàm(t, f) -> {'sag', 'wave', 'via', 'on', 'op', 'size', 'zb'}
    fxs     [(khung bắt đầu, hàm(shot, f, tuổi, khớp, chụp) -> (chỗ, hàm vẽ) hoặc None, lấn ra trước bao nhiêu mét)]
    state   {tên biến ánh sáng: giá trị hoặc hàm(t, f)}
    st      {tên nhân vật: dict hoặc hàm(t, khung vẽ)}: lửa trên vũ khí, tay xoè, nứt mặt nạ...
    ones    [(từ, tới)]: đoạn vẽ mỗi khung một hình; ngoài ra hai khung một hình như hoạt hình vẽ tay
    shake   [(khung, độ mạnh, dài)]; mono {khung: (mực, nền, tâm)}; post(f, khung vẽ, máy, W, H) -> biến ghi đè, 'over' là hàm vẽ
    """

    def __init__(s, n, cam, tracks, cone=None, time=None, fxs=(), state=None, st=None, ones=(), shake=(), mono=(), post=None, follow=None, chain=None, hold=2, name='', hide=(), holder='up'):  # fmt: skip
        s.n, s.cam, s.tr, s.cone, s.time, s.fx = n, cam, tracks, cone, time, list(fxs)
        s.state, s.st, s.ones, s.shake, s.mono = state or {}, st or {}, ones, shake, dict(mono)
        s.post, s.follow, s.chain, s.hold, s.name, s.hide, s.holder = post, follow, chain, hold, name, hide, holder
        s.flow = None

    def drawn(s, f):
        """Khung mà hình ở khung f được vẽ."""
        return f if any(a <= f <= b for a, b in s.ones) else f // s.hold * s.hold

    def pose(s, w, t):
        return dict(s.tr[w].at(t))

    def joints(s, w, t):
        return solve(s.pose(w, t), w)

    def camera(s, f, W, H):
        at = lambda i: keyed([(k[0], k[i] if i < 3 else [k[i]], k[5] if len(k) > 5 else 'sp') for k in s.cam], f)
        eye, look, fov, roll = at(1), at(2), float(at(3)[0]), float(at(4)[0])
        if s.follow:
            d = s.follow(s, f)
            eye, look = eye + d * V(1, 1, 0.6), look + d
        eye = eye + V(math.sin(f * 0.13), math.sin(f * 0.11 + 1), math.sin(f * 0.17 + 2)) * 0.012
        sx = sy = tilt = 0.0
        for f0, amp, dur in s.shake:
            if f0 <= f < f0 + dur:
                a = amp * (1 - (f - f0) / dur) ** 1.6
                sx += a * math.sin(f * 2.9 + f0) * H * 0.022
                sy += a * math.cos(f * 3.7 + f0 * 2) * H * 0.030
                tilt += a * 0.010 * math.sin(f * 2.3)
        return Cam(eye, look, fov, math.radians(roll) + tilt, W, H, (sx, sy))

    def _flows(s):
        """Tóc và vải phải chạy lần lượt từ đầu cảnh; nhớ lại cho các khung sau."""
        if s.flow is None:
            s.flow = {}
            for w in s.tr:
                q, out = Flow(Fig(w, {}).look), []
                for i in range(-16, s.n):
                    dt = 1.0 if i <= 0 else max(tmap(s.time, i) - tmap(s.time, i - 1), 0.0)
                    r = q.step(s.joints(w, tmap(s.time, max(i, 0))), i, dt)
                    if i >= 0:
                        out.append(r)
                s.flow[w] = out
        return s.flow

    def cone_at(s, f):
        """(đỉnh chụp, hướng từ đỉnh tới miệng) ở khung f."""
        if s.cone is None:
            return None
        t, K = tmap(s.time, f), s.cone
        if callable(K):
            return K(s, t)
        if any(isinstance(k[1][0], str) for k in K):
            h = s.joints(s.holder, t)['har']
            K = [(k[0], tuple(h + V(*k[1][1])) if isinstance(k[1][0], str) else k[1], *k[2:]) for k in K]
        c = keyed([(k[0], k[1], k[3] if len(k) > 3 else 'lin') for k in K], t)
        for a, b in zip(K, K[1:]):
            if a[0] < t <= b[0] and len(b) > 4 and b[4]:
                u = (t - a[0]) / (b[0] - a[0])
                c = c + V(*b[4]) * 4 * u * (1 - u)
        i = max([j for j in range(len(K)) if K[j][0] <= t] or [0])
        j = min(i + 1, len(K) - 1)
        u = 0 if i == j else (t - K[i][0]) / (K[j][0] - K[i][0])
        return c, nrm(nrm(V(*K[i][2])) * (1 - u) + nrm(V(*K[j][2])) * u + 1e-4)

    def _cone_item(s, cone_, J, cam, g, t, f, df):
        c, ax = cone_
        L, hang = lighting(g, c + ax * 0.5), s.chain(t, f) if s.chain else {}
        held = s.holder in J
        zz = lambda p: (np.asarray(p) - cam.eye) @ cam.f

        def paint(pn):
            if hang.get('on', 1) and held:
                h, end, wave = J[s.holder]['har'], c - ax * 0.08, hang.get('wave', 0.0)
                if 'via' in hang:
                    v = [h, *(np.asarray(p, float) for p in hang['via']), end]
                    chain(
                        pn, np.concatenate([slack(a, b, hang.get('sag', 0.05) / len(v), t, 8, wave) for a, b in zip(v, v[1:])])
                    )
                else:
                    chain(pn, slack(h, end, hang.get('sag', 0.15), t, wave=wave))
            mid = lambda q: q[0] + q[1] * 0.6
            old = s.cone_at(max(df - 2, 0))
            if t - tmap(s.time, max(df - 2, 0)) > 0.5 and np.linalg.norm(mid(old) - mid(cone_)) > 0.75:
                seen = np.hypot(*(cam.proj(mid(old))[0] - cam.proj(mid(cone_))[0]))
                if seen > cam.scale(mid(cone_)):
                    side = nrm(np.cross(nrm(mid(cone_) - mid(old)), cam.f)) * 0.42
                    P = [q[0] + q[1] * 0.68 for q in (s.cone_at(x) for x in np.linspace(df - 2, df, 7))]
                    cols = tuple(tinted(L, q) for q in ((120, 112, 146), (196, 190, 216), (60, 54, 84)))
                    fx.ribbon2(pn, [p + side for p in P], [p - side for p in P], cols, df)
            cone(pn, c, ax, hang.get('size', 1.0), op=hang.get('op'))

        return zz(c + ax * 0.6) - hang.get('zb', 0), paint, L, 'cone', None

    def render(s, f, stage, base=0):
        """Khung thứ f của cảnh; base là khung phim mà cảnh bắt đầu."""
        W, H, flow = stage.OW, stage.OH, s._flows()
        df = s.drawn(f)
        t, now = tmap(s.time, df), tmap(s.time, f)
        cam = s.camera(f, W, H)
        g = state(
            stage,
            places.NOW['sky'],
            t=(base + f) * 1.0,
            seed=(base + f) % 97,
            **{k: v(now, f) if callable(v) else v for k, v in s.state.items()},
        )
        flicker = 1 + 0.07 * math.sin(f * 1.9) + 0.05 * math.sin(f * 3.1 + 1)
        g['c'] *= flicker
        g['dyn'] = [(q, tuple(np.array(c) * flicker)) for q, c in g['dyn']]
        back = 1 if any(a <= f <= b for a, b in s.ones) else s.hold
        t0 = tmap(s.time, max(df - back, 0))
        figs, J = [], {}
        for w in s.tr:
            if w in s.hide:
                continue
            P, r = s.pose(w, t), flow[w][min(df, s.n - 1)]
            J[w] = solve(P, w)
            st = {'two': P.get('two', 1) or 0, 'ex': P.get('ex')}
            more = s.st.get(w)
            st.update((more(t, df) if callable(more) else more) if more else {})
            st.update({k: v for k, v in r.items() if k != 'swing'})
            st['swing'] = {
                'lag': r.get('swing', np.zeros(3)),
                **st.get('broomst', {}),
                **({} if not isinstance(st.get('swing'), dict) else st['swing']),
            }
            figs.append(
                Fig(w, J[w], st, before=[s.joints(w, q) for q in np.linspace(t0, t, 9)] if Fig(w, {}).look['weapon'] else [])
            )
        cone_ = s.cone_at(df)
        zz = lambda p: (np.asarray(p, float) - cam.eye) @ cam.f
        items = [s._cone_item(cone_, J, cam, g, t, f, df)] if cone_ is not None else []
        for e in s.fx:
            r = e[1](s, f, df - e[0], J, cone_)
            if r:
                items.append((zz(r[0]) - ((e[2] if len(e) > 2 else 0) or 0.05), r[1], lighting(g, r[0]), 'fx', None))
        over = None
        if s.post:
            more = s.post(f, df, cam, W, H) or {}
            over = more.pop('over', None)
            g.update(more)
        return frame(stage, cam, g, figs, items, df, cone_, s.mono.get(f), over)


# ------------------------------------------------------------------ mẫu có sẵn cho film.py
B0 = dict(p=(0, -2.2), h=90, z=0.76, lean=10, bend=8, tw=-20, g=(0.20, -0.16, 1.0), d=(30, 28), lo=-0.42, fl=(0.30, 0.15, 0, 10, 0), fr=(-0.28, -0.16, 0, -45, 0), ex=dict(brow=0.7, mouth='line', smile=0))  # fmt: skip
U0 = dict(p=(0, 6), h=-90, z=1.02, lean=12, bend=14, g=(0.45, -0.72, 1.35), d=(0, 60), two=0, lh=(0.50, 0.66, 1.30), fl=(0.34, 0.40, 0, 14, 0), fr=(-0.30, -0.40, 0, -24, 0), hd=(0, 6, 0), tw=0)  # fmt: skip


def deg(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def run(t0, a, b, n, dt, first=0, stride=0.95, **kw):
    """n bước chạy từ a tới b, mỗi bước dt: mỗi khoá một chân chạm đất, chân kia giữ nguyên chỗ."""
    K, h, a, b = [], deg(a, b), np.array(a), np.array(b)
    for i in range(1, n + 1):
        L, p = (i + first) % 2, tuple(a + (b - a) * i / n)
        d = dict(p=p, h=h, z=0.74, lean=26, bend=10, hop=0.07, tw=(22 if L else -22), ht=(-14 if L else 14))
        d.update(fl=(stride * 0.46, 0.09, 0, 0, 0) if L else None, fr=None if L else (stride * 0.46, -0.09, 0, 0, 0))
        K.append((t0 + i * dt, {**d, **kw}, 'lin'))
    return K


def walk(t0, a, b, n, dt, first=0, stride=1.15, **kw):
    """n bước đi nặng nề từ a tới b (dáng người khổng lồ)."""
    K, h, a, b = [], deg(a, b), np.array(a), np.array(b)
    for i in range(1, n + 1):
        L, p, q = (i + first) % 2, a + (b - a) * i / n, a + (b - a) * (i - 0.45) / n
        K.append((t0 + (i - 0.45) * dt, dict(p=tuple(q), h=h, z=1.10, side=(-5 if L else 5), lean=8, **kw), 'io'))
        d = dict(p=tuple(p), h=h, z=0.99, side=(4 if L else -4), lean=15, tw=(-8 if L else 8))
        d.update(fl=(stride * 0.42, 0.36, 0, 10, 0) if L else None, fr=None if L else (stride * 0.42, -0.36, 0, -10, 0))
        K.append((t0 + i * dt, {**d, **kw}, 'in'))
    return K


def lamps(off=(), base=None, on=()):
    """Độ sáng tám đèn theo thời gian. off, on: {số đèn: lúc tắt, lúc sáng}."""
    off, on = dict(off), dict(on)

    def f(t, fr):
        L = list(base or [1] * 8)
        for k, q in off.items():
            if t >= q:
                L[k] = max(0, 1 - (t - q) / 3) * (0.6 if int(t) % 2 else 1)
        for k, q in on.items():
            L[k] = 0 if t < q else min((t - q) / 5, 1) * (1 + 0.5 * math.exp(-(t - q) / 6))
        return L

    return f


def at(fr, life, p, draw, z=0.2):
    """Hiệu ứng sống `life` khung từ khung fr, ở điểm p (hoặc hàm(khớp, chụp) -> điểm). draw(bút, điểm, tuổi)."""

    def f(s, fr_, age, J, c):
        if not 0 <= age < life:
            return None
        q = np.asarray(p(J, c) if callable(p) else p, float)
        return q, lambda pn: draw(pn, q, age)

    return fr, f, z


def splash(fr, p, size=1.0, seed=0, d=None, z=0.2):
    return at(fr, 15, p, lambda pn, q, age: fx.splash(pn, q, age, size, d, seed), z)


def star(fr, p, size=0.6, seed=0, z=0.6, life=6):
    return at(fr, life, p, lambda pn, q, age: fx.star(pn, q, age, size, seed, life=life), z)


def puff(fr, p, size=1.0, seed=0, d=(0, 0, 0), life=18, z=0.3, col=(168, 190, 192), n=6, rise=0.4):
    return at(fr, life, p, lambda pn, q, age: fx.puff(pn, q, age, size, seed, life, col, V(*d), n, rise), z)


def shards(fr, p, n=10, size=1.0, seed=0, d=(0, 0, 0), z=0.3, col=(110, 120, 126), s0=0.10):
    return at(fr, 26, p, lambda pn, q, age: fx.shards(pn, q, age, n, size, seed, col, V(*d), 26, s0), z)


def flame(size=0.62, fn=None, p=(0, 0, 1.16)):
    """Ngọn lửa cháy cả cảnh trong bát lửa ở p; fn(t, f) là độ lớn 0..1."""

    def f_(s, f, a, J, c):
        k = fn(tmap(s.time, f), f) if fn else 1.0
        if k <= 0.02:
            return None
        q = V(*p)
        wind = V(0.10 * math.sin(f * 0.2), 0.05, 0)
        return q + V(0, 0, 0.04), lambda pn: (
            fx.flame(pn, q, size * k, f, wind=wind),
            fx.embers(pn, q + V(0, 0, 0.14), f, 8, 0.7),
        )

    return 0, f_, 0.0


def rips(*L):
    """Vòng nước loang: (khung, x, y, độ mạnh)."""
    return lambda t, f: [(x, y, max(f - q, 0) / 14.0, A) for q, x, y, A in L if q <= f < q + 70]


BW, RD, NB = DARK, RED, COLD
