from dien_vien import *
from tran_danh import GONE, REST, run

SHOTS = []
D0 = [0] * 8
F70 = REST
DK = dict(lamps=D0, c=0.0, fallTag=6, fall=F70, amb=0.62, moon=0.75)
CONE0 = [(0, (0, 0, 1.93), (0, 0, -1))]
lie = dict(
    B0,
    p=(-1.15, -0.92),
    h=40,
    z=0.28,
    lean=70,
    bend=-10,
    two=0,
    g=(0.42, -0.10, 0.60),
    d=(-1, 14),
    lh=(0.45, 0.30, 0.05),
    fl=(-0.62, 0.14, 0, 0, 55),
    fr=(-0.70, -0.14, 0, 0, 60),
    gzz=0.17,
    ex=dict(brow=0.2, mouth='line', open=0.0, smile=-0.2),
)
# ---------- 15. tối om, im lặng, kẻ úp đèn quay lưng
u = [
    (0, dict(U0, p=(0.6, 2.5), h=-105, g=(1.0, -0.1, 2.0), lean=22, tw=15, z=0.98), 'lin'),
    (20, dict(lean=8, tw=0, z=1.04, g=(0.6, -0.6, 1.4)), 'io'),
    (34, dict(h=40, fl=(0.34, 0.40, 0, 14, 0), tw=20), 'io'),
    (44, dict(h=78, fr=(-0.30, -0.40, 0, -24, 0), tw=0), 'io'),
] + walk(44, (0.6, 2.5), (0.75, 4.4), 2, 14, g=(0.2, -0.75, 1.25), first=0)
SHOTS.append(
    Shot(
        54,
        [(0, (0.75, -4.6, 0.75), (-0.05, 1.2, 1.60), 42, 0), (53, (0.62, -4.1, 0.72), (0.05, 1.5, 1.55), 42, 0)],
        dict(bac=Track('bac', [(0, lie, 'lin')]), up=Track('up', u)),
        [(0, (0, 0, 1.93), (0, 0, -1))],
        name='tối om',
        state=dict(
            DK,
            rip=rips((52, 0.9, 3.4, 1.0)),
            amb=lambda t, f: 0.62 * min(f / 10, 1) + 0.02,
            moon=lambda t, f: 0.75 * min(f / 14, 1),
        ),
        post=lambda f, df, cam, W, H: dict(fade=(0, 0, 0), fk=max(1 - max(f - 4, 0) / 16, 0)),
        fxs=[
            puff(2, (0.1, -0.3, 0.95), 0.8, 3, (0, -0.3, 0), 26, z=0.5, col=(120, 134, 150), rise=0.2),
            splash(51, (1.0, 3.5, 0), 0.45, 4),
        ],
        chain=lambda t, f: dict(sag=0.25, on=1, zb=1.4),
    )
)


# ---------- 16. vệt sáng dưới miệng chụp, mắt Bấc mở ra
def rimglow(fn):
    def f_(s, f, a, J, c):
        k = fn(f)
        if k <= 0:
            return None
        ap, ax = c

        def dr(pn):
            th = np.linspace(0, 2 * math.pi, 40)
            R = ap + ax * 1.02 + np.stack([np.cos(th) * 0.52, np.sin(th) * 0.52, 0 * th], -1)
            q = pn.P(R)
            sc = pn.S(ap)
            front = [(pn.cam.eye - p) @ (p - (ap + ax * 1.02)) > 0 for p in R]
            idx = [i for i in range(40) if front[i]]
            j = [i for i in idx if (i - 1) % 40 not in idx]
            j = j[0] if j else 0
            o = [(j + i) % 40 for i in range(len(idx))]
            for w, col, al in ((0.075, (255, 120, 24), 130), (0.045, (255, 190, 70), 255), (0.018, (255, 248, 214), 255)):
                pn.stroke(q[o], w * sc * k, w * sc * k, col, 0.4, int(al))
            fx.embers(pn, ap + ax * 1.0 + nrm(pn.cam.eye - ap) * V(1, 1, 0) * 0.5, f, int(16 * k), 0.8, 5)

        return c[0] + c[1] * 1.0, dr

    return (0, f_, 1.6)


def glowin(pn, inn, k):
    m = inn.mean(0)
    for s_, col in ((1.0, (150, 40, 18)), (0.86, (236, 96, 26)), (0.66, (255, 170, 60)), (0.42, (255, 236, 170))):
        if k > 0.02:
            pn.cv.drawPath(
                spline(
                    m + (inn - m) * s_ * (0.55 + 0.45 * k) + np.array([0, (1 - s_) * (inn[:, 1].min() - m[1]) * 0.5]), True, 0.5
                ),
                pn.paint(col, int(255 * min(k * 1.4, 1))),
            )


glow = lambda f: max(0, min((f - 6) / 26, 1)) * (0.75 + 0.25 * math.sin(f * 1.3))


def shakec(s, t):
    k = max(0, (t - 14) / 24) ** 1.5
    return V(0.03 * k * math.sin(t * 3.1), 0.03 * k * math.cos(t * 2.3), 1.93 + 0.05 * k * abs(math.sin(t * 1.9))), nrm(
        V(0.10 * k * math.sin(t * 2.7), 0.10 * k * math.cos(t * 3.3), -1)
    )


SHOTS.append(
    Shot(
        40,
        [(0, (-2.2, 0.9, 0.60), (-0.30, -0.18, 1.02), 32, 3), (39, (-1.8, 0.8, 0.66), (-0.26, -0.18, 1.02), 31, 3)],
        dict(bac=Track('bac', [(0, lie, 'lin')])),
        shakec,
        name='vệt sáng',
        state=dict(DK, dyn=lambda t, f: [((-0.35, -0.45, 0.75), tuple(np.array([10, 4.6, 1.5]) * glow(f) * 0.55))], amb=0.6),
        fxs=[rimglow(glow)],
        chain=lambda t, f: dict(on=0, zb=1.4, op=lambda pn, inn: glowin(pn, inn, glow(f))),
    )
)
fc = dict(lie, p=(-1.15, -0.92), h=40, lean=38, z=0.42, g=(0.66, -0.34, 0.30), d=(8, 26), lh=(0.55, 0.42, 0.05), hd=(0, -6, 0))
_J = solve({**DEF, **Track('bac', [(0, fc, 'lin')]).at(0)}, 'bac')
_h = _J['head']
_f = _J['HR'][:, 0]
_s = _J['HR'][:, 1]
_e = lambda a, b, z: tuple(_h + _f * a + _s * b + V(0, 0, z))
SHOTS.append(
    Shot(
        34,
        [(0, _e(1.25, 0.55, -0.02), _e(0, -0.02, 0.02), 24, -4), (33, _e(1.1, 0.45, -0.02), _e(0, -0.02, 0.0), 21, -4)],
        dict(
            bac=Track(
                'bac',
                [
                    (0, fc, 'lin'),
                    (8, dict(ex=dict(brow=0.4, mouth='line', open=0.35, smile=0, glow=0.6)), 'snap'),
                    (14, {}, 'lin'),
                    (18, dict(ex=dict(brow=0.9, mouth='line', open=0.95, smile=0, glow=1.0)), 'snap'),
                    (24, {}, 'lin'),
                    (27, dict(ex=dict(brow=1.0, mouth='smirk', open=0.9, glow=1.0), hd=(0, -10, 4)), 'snap'),
                    (34, {}, 'lin'),
                ],
            )
        ),
        name='mở mắt',
        state=dict(
            DK,
            fall=GONE,
            dyn=lambda t, f: [((0.1, -0.35, 0.8), tuple(np.array([10, 4.6, 1.5]) * (0.35 + 0.65 * min(f / 24, 1)) * 0.8))],
        ),
    )
)
# ---------- 17. bùng lửa: hất tung chụp, chổi cháy
FI = lambda k=1.0: dict(fire=k)


def firest(t, f):
    return dict(fire=1.0)


def fl(sh_, amp=16.0):
    def g(t, f):
        J = solve(sh_[0].pose('bac', t), 'bac')
        p = J['grip'] + J['wd'] * 1.15
        return [(tuple(p), tuple(np.array([1.0, 0.47, 0.15]) * amp))]

    return g


def fshot(n, cam, tr, cone_, st=None, amp=16.0, **k):
    ref = [None]
    s0 = dict(DK, c=0.0)
    s0['dyn'] = fl(ref, amp)
    s0.update(st or {})
    s = Shot(n, cam, tr, cone_, state=s0, **k)
    ref[0] = s
    s.st.setdefault('bac', firest)
    SHOTS.append(s)
    return s


b = [
    (0, dict(lie, ex=dict(brow=1, mouth='grit'), z=0.42, two=1, g=(0.40, -0.12, 0.85), d=(-1, 6)), 'lin'),
    (5, dict(p=(-1.25, -1.05), z=0.60, lean=44, tw=20, fl=(0.25, 0.16, 0, 0, 0), fr=(-0.45, -0.16, 0, -30, 0)), 'io'),
    (
        11,
        dict(
            p=(-1.35, -1.15),
            z=0.84,
            lean=-14,
            tw=-20,
            g=(0.24, -0.10, 1.35),
            d=(-4, 72),
            arc=(0, 0, 0.5),
            ex=dict(brow=1, mouth='yell'),
        ),
        'whip',
    ),
    (16, dict(tw=-45, g=(0.05, -0.20, 1.55), d=(-60, 70)), 'out'),
    (
        30,
        dict(
            p=(-1.35, -1.35),
            h=62,
            z=0.70,
            lean=10,
            tw=-30,
            g=(0.18, -0.24, 1.15),
            d=(35, 42),
            fl=(0.36, 0.16, 0, 10, 0),
            fr=(-0.36, -0.18, 0, -45, 0),
            gzz=None,
            ex=dict(brow=1, mouth='smirk'),
        ),
        'io',
    ),
    (50, dict(z=0.68), 'io'),
]
u = [
    (0, dict(U0, p=(0.75, 4.4), h=80, g=(0.2, -0.75, 1.25)), 'lin'),
    (14, dict(hd=(0, 0, 0)), 'lin'),
    (22, dict(hd=(100, -4, 0), tw=40), 'snap'),
    (
        32,
        dict(
            h=-95,
            hd=(0, 4, 0),
            tw=-20,
            lean=4,
            fl=(0.40, 0.45, 0, 14, 0),
            fr=(-0.35, -0.45, 0, -24, 0),
            g=(0.1, -0.95, 1.5),
            lh=(0.75, 0.45, 1.9),
        ),
        'io',
    ),
    (50, dict(tw=-24, lean=2), 'io'),
]
fshot(
    50,
    [
        (0, (-3.3, -3.6, 0.55), (-0.5, -0.2, 1.3), 46, 3),
        (14, (-3.6, -3.9, 0.50), (-0.4, 0.2, 1.9), 50, -3),
        (49, (-4.4, -3.2, 0.60), (-0.2, 1.0, 1.7), 48, -3),
    ],
    dict(bac=Track('bac', b), up=Track('up', u)),
    [
        (0, (0, 0, 1.95), (0, 0, -1)),
        (8, (0, 0, 1.98), (0.05, 0, -1)),
        (11, (0.05, 0.1, 2.5), (0.3, 0.3, -1), 'in'),
        (22, (0.9, 2.1, 4.6), (1, 0.6, 0.6), 'out'),
        (34, (2.4, 3.6, 0.9), (0.6, 0.2, -1), 'in'),
        (50, (2.4, 3.6, 0.9), (0.6, 0.2, -1), 'lin'),
    ],
    name='bùng lửa',
    ones=[(6, 16)],
    shake=[(10, 1.6, 16)],
    mono={11: (*NB, V(-0.3, -0.2, 1.6))},
    st=dict(
        rip=rips((10, -1.4, -1.8, 2.0), (34, 2.4, 3.7, 1.6)),
        flash=lambda t, f: 1.6 * math.exp(-max(f - 11, 0) / 5) if f >= 11 else 0,
        amb=0.7,
        c=lambda t, f: 0.75 * (f > 10),
    ),
    fxs=[
        flame(0.62, lambda t, f: min(max(f - 10, 0) / 4, 1)),
        star(12, (-0.15, -0.1, 1.7), 0.8, 4),
        splash(34, (2.4, 3.7, 0), 1.0, 6),
        splash(11, (-1.6, -2.1, 0), 0.8, 7),
    ],
    chain=lambda t, f: dict(sag=0.3, wave=0.12),
)


# ---------- 18. phản công: ba đòn lửa
def H(J, c):
    return J['bac']['grip'] + J['bac']['wd'] * 1.2


UB = dict(U0, p=(0.75, 3.9), h=-100, fl=(0.40, 0.45, 0, 14, 0), fr=(-0.35, -0.45, 0, -24, 0))
AR = dict(g=(0.62, -0.42, 1.95), lh=(0.62, 0.42, 1.95))  # giơ xích đỡ
b = [(0, dict(B0, p=(0.05, -1.95), h=80, gzz=None), 'lin')] + run(
    0, (1.5, -1.6), (1.55, 1.6), 4, 4, g=(0.05, -0.30, 1.15), d=(175, 25), ex=dict(brow=1, mouth='yell')
)
b[0] = (0, dict(b[1][1], p=(1.5, -1.6), fl=(0.3, 0.1, 0, 0, 0), fr=(-0.3, -0.1, 0, 0, 0)), 'lin')
b += [
    (
        20,
        dict(
            p=(1.4, 2.2),
            h=108,
            z=0.72,
            hop=0,
            lean=-6,
            tw=-55,
            g=(-0.05, -0.30, 1.55),
            d=(170, 58),
            fl=(0.36, 0.14, 0, 0, 0),
            fr=(-0.34, -0.14, 0, -30, 0),
        ),
        'out',
    ),
    (25, dict(p=(1.32, 2.45), z=0.60, lean=30, tw=25, g=(0.42, 0.02, 1.2), d=(4, 34), arc=(0, 0, 1.0)), 'whip'),
    (29, dict(d=(4, 30), z=0.62), 'out'),
    (34, dict(p=(1.1, 2.3), h=150, z=0.52, lean=16, tw=-70, g=(-0.1, -0.35, 0.85), d=(-165, -4), spin=0), 'io'),
    (
        41,
        dict(
            p=(1.2, 2.55),
            h=125,
            z=0.44,
            lean=14,
            tw=60,
            g=(0.35, 0.20, 0.72),
            d=(70, -6),
            fl=(0.40, 0.20, 0, 10, 0),
            fr=(-0.45, -0.20, 0, -50, 0),
        ),
        'whip',
    ),
    (45, dict(d=(95, -2), tw=75), 'out'),
    (50, dict(p=(1.15, 2.6), h=112, z=0.46, tw=-30, g=(0.10, -0.32, 0.75), d=(-110, -35)), 'io'),
    (
        56,
        dict(
            p=(1.05, 2.95),
            z=0.95,
            air=0.55,
            gzz=0.0,
            lean=-16,
            tw=30,
            g=(0.42, -0.05, 1.45),
            d=(-6, 66),
            arc=(1.0, 0, -0.4),
            fl=(0.34, 0.14, 0.42, 0, 10),
            fr=(-0.38, -0.12, 0.12, 0, 65),
        ),
        'whip',
    ),
    (64, dict(air=0.62, lean=-22, g=(0.24, -0.06, 1.6), d=(-30, 80)), 'out'),
    (
        74,
        dict(
            p=(1.0, 2.6),
            air=0,
            z=0.62,
            lean=16,
            g=(0.15, -0.25, 1.05),
            d=(40, 40),
            fl=(0.34, 0.16, 0, 8, 0),
            fr=(-0.34, -0.16, 0, -40, 0),
            ex=dict(brow=1, mouth='grit'),
        ),
        'in',
    ),
]
u = [
    (0, dict(UB, lean=8, tw=-20, g=(0.2, -0.9, 1.4)), 'lin'),
    (18, dict(tw=0, lean=10, **AR), 'io'),
    (24, dict(z=1.0), 'lin'),
    (26, dict(z=0.86, lean=18, g=(0.60, -0.42, 1.75), lh=(0.60, 0.42, 1.75)), 'snap'),
    (36, dict(z=0.96, lean=8), 'io'),
    (41, dict(), 'lin'),
    (43, dict(z=0.80, lean=30, side=10, tw=20, lh=(0.55, 0.55, 1.0), g=(0.45, -0.65, 1.05), hd=(0, 16, 0)), 'snap'),
    (54, dict(z=0.86, lean=26, side=4), 'io'),
    (56, dict(), 'lin'),
    (58, dict(z=1.12, lean=-22, side=0, tw=0, lh=(0.1, 1.05, 2.3), g=(0.05, -1.05, 2.2), hd=(0, -34, 0)), 'snap'),
    (
        76,
        dict(
            p=(0.65, 5.0),
            z=1.0,
            lean=-6,
            lh=(0.3, 0.9, 1.6),
            g=(0.25, -0.95, 1.4),
            hd=(0, -6, 0),
            fl=(0.40, 0.45, 0, 14, 0),
            fr=(-0.35, -0.45, 0, -24, 0),
        ),
        'out',
    ),
]


def cguard(t, f):
    return dict(on=1, sag=0.12)


hits = [(26, 'a'), (43, 'b'), (58, 'c')]
fshot(
    90,
    [
        (0, (4.8, -1.6, 0.60), (1.3, 0.6, 1.15), 44, 0),
        (18, (4.6, 0.6, 0.55), (1.1, 2.8, 1.45), 46, -2),
        (30, (4.3, 1.0, 0.60), (1.0, 3.0, 1.5), 44, -4, 'io'),
        (31, (4.5, 3.0, 0.36), (1.0, 3.1, 1.15), 44, 3, 'lin'),
        (51, (4.2, 3.2, 0.34), (1.05, 3.1, 1.15), 43, 1, 'io'),
        (52, (3.3, 0.5, 0.40), (0.95, 3.5, 2.0), 50, -4, 'lin'),
        (89, (3.0, 0.2, 0.45), (0.9, 4.1, 1.8), 48, 2, 'io'),
    ],
    dict(bac=Track('bac', b), up=Track('up', u)),
    lambda s, t: (
        (lambda J: (J['hal'] + V(0, 0, -0.10), nrm(V(0.10, 0.25, -1))))(solve(s.pose('up', t), 'up'))
        if t < 56
        else (
            V(
                *(np.array([1.3, 3.9, 2.0]) + (np.array([2.6, 5.6, 0.95]) - np.array([1.3, 3.9, 2.0])) * min((t - 56) / 16, 1))
                + V(0, 0, 4 * 1.0 * min((t - 56) / 16, 1) * (1 - min((t - 56) / 16, 1)))
            ),
            nrm(V(0.4 * math.cos(t * 0.5) * (t < 72), 0.4, -1)),
        )
    ),
    name='đòn lửa',
    time=[(0, 0), (25, 25), (29, 26), (46, 43), (50, 44), (64, 57), (69, 58.5), (90, 76)],
    ones=[(20, 29), (41, 50), (59, 70)],
    shake=[(26, 1.1, 9), (46, 1.2, 9), (65, 1.5, 12)],
    mono={65: (*NB, V(0.9, 3.7, 2.2)), 66: (*RD, V(0.9, 3.7, 2.2))},
    st=dict(
        c=0.75,
        amb=0.7,
        rip=rips((8, 1.5, -0.4, 0.8), (16, 1.5, 1.4, 0.8), (26, 1.3, 2.6, 1.2), (45, 1.2, 3.0, 1.8), (84, 0.7, 4.6, 1.4)),
    ),
    fxs=[flame()]
    + [
        splash(3 + 4 * i, (lambda n: lambda J, c: J['bac'][n] * V(1, 1, 0))('anl' if i % 2 else 'anr'), 0.36, i)
        for i in range(4)
    ]
    + [
        star(26, lambda J, c: (J['up']['hal'] + J['up']['har']) / 2, 0.55, 4),
        star(47, (1.0, 3.4, 0.75), 0.5, 5),
        puff(47, (1.1, 3.1, 0.15), 1.0, 6, (0, 0, 0.4), 26, z=0.1, col=(196, 210, 214), rise=1.1),
        puff(50, (0.3, 2.8, 0.15), 0.9, 7, (0, 0, 0.4), 24, z=0.1, col=(196, 210, 214), rise=1.1),
        star(67, (0.9, 3.65, 2.45), 0.6, 8),
    ],
    chain=cguard,
)
# hai lần cắt máy nằm trong cùng một cảnh: khung 31 và 51
# ---------- 19. cú quật cuối của kẻ úp đèn, bị gạt bay lên trời
b = [
    (0, dict(B0, p=(-0.1, 0.95), h=80, z=0.62, lean=14, gzz=None, g=(0.15, -0.25, 1.05), d=(40, 40), p_=0), 'lin'),
    (
        12,
        dict(p=(1.6, 1.9), h=112, z=0.50, lean=20, tw=-60, g=(-0.05, -0.35, 0.95), d=(165, 24), ex=dict(brow=1, mouth='grit')),
        'io',
    ),
    (20, {}, 'lin'),
    (
        24,
        dict(z=0.86, lean=-8, tw=30, g=(0.36, 0.0, 1.5), d=(0, 62), arc=(0.8, 0, -0.3), ex=dict(brow=1, mouth='yell')),
        'whip',
    ),
    (40, dict(tw=50, g=(0.18, 0.10, 1.65), d=(80, 70)), 'out'),
]
b[0] = (0, dict(b[0][1], p=(1.4, 1.7)), 'lin')
u = [
    (
        0,
        dict(
            U0,
            p=(0.65, 5.0),
            h=-75,
            lean=-4,
            tw=-60,
            g=(-0.5, -0.95, 2.0),
            d=(0, 60),
            fl=(0.45, 0.45, 0, 14, 0),
            fr=(-0.40, -0.45, 0, -24, 0),
        ),
        'lin',
    ),
    (14, dict(tw=-70, g=(-0.6, -0.90, 2.2)), 'io'),
    (23, dict(tw=45, lean=30, g=(1.0, 0.1, 1.6), z=0.92), 'whip'),
    (28, dict(tw=20, lean=10, g=(0.7, -0.3, 2.3)), 'out'),
    (40, dict(hd=(0, -36, 0), lean=0, g=(0.4, -0.7, 2.0)), 'io'),
]
fshot(
    34,
    [
        (0, (4.4, 0.3, 0.55), (1.1, 3.2, 1.7), 50, -3),
        (20, (4.1, 0.2, 0.50), (1.2, 2.9, 1.7), 50, -4),
        (33, (3.7, -0.1, 0.45), (1.2, 2.9, 2.7), 56, -6),
    ],
    dict(bac=Track('bac', b), up=Track('up', u)),
    [
        (0, (1.2, 6.4, 2.2), (0.3, 0.8, -0.3)),
        (14, (1.2, 6.9, 2.7), (0.2, 0.9, 0.3), 'io'),
        (23.5, (1.45, 3.0, 1.75), (0.2, -1, -0.15), 'in'),
        (24.5, (1.45, 2.95, 1.9), (0.1, -0.8, -0.5), 'lin'),
        (34, (1.2, 3.4, 8.8), (0.3, 0.4, -0.9), 'out'),
    ],
    name='gạt chụp lên trời',
    time=[(0, 0), (24, 24), (27, 24.6), (34, 33)],
    ones=[(18, 33)],
    shake=[(24, 1.4, 10)],
    mono={24: (*BW, V(1.45, 2.3, 1.8))},
    st=dict(c=0.75, amb=0.7, rip=rips((12, 1.6, 1.9, 1.2), (24, 1.6, 1.9, 1.6))),
    fxs=[flame(), star(25, (1.45, 2.4, 1.85), 0.6, 3), splash(24, (1.7, 1.7, 0), 0.8, 4)],
    chain=lambda t, f: dict(sag=0.05 if t < 25 else 0.5, wave=0.05, on=1),
)
# ---------- 20. đòn kết: nhảy xoay, chổi lửa quật ngang mặt nạ
b = [
    (
        0,
        dict(
            B0,
            p=(1.35, 2.2),
            h=112,
            z=0.80,
            gzz=0.0,
            air=1.2,
            lean=0,
            tw=-70,
            g=(-0.05, -0.32, 1.45),
            d=(178, 20),
            fl=(0.20, 0.14, 0.35, 0, 20),
            fr=(-0.40, -0.14, 0.20, 0, 60),
            ex=dict(brow=1, mouth='yell'),
        ),
        'lin',
    ),
    (10, dict(p=(1.22, 2.85), air=1.55, tw=-95, d=(160, 26)), 'out'),
    (15, dict(p=(1.12, 3.25), air=0.96, lean=14, tw=55, g=(0.44, 0.0, 1.15), d=(2, -11), arc=(0, 0, 0.4)), 'whip'),
    (17, dict(d=(12, -11)), 'lin'),
    (26, dict(p=(1.0, 3.3), air=0.80, tw=90, g=(0.15, 0.42, 1.2), d=(120, -6)), 'out'),
]
u = [
    (
        0,
        dict(
            U0,
            p=(0.65, 5.0),
            h=-70,
            lean=-2,
            hd=(0, -20, 0),
            g=(0.4, -0.7, 2.0),
            lh=(0.6, 0.6, 1.7),
            fl=(0.45, 0.45, 0, 14, 0),
            fr=(-0.40, -0.45, 0, -24, 0),
        ),
        'lin',
    ),
    (12, dict(hd=(0, -8, 0)), 'io'),
    (15, {}, 'lin'),
    (26, dict(lean=-22, hd=(-50, -22, 14), lh=(0.3, 1.1, 2.2), g=(0.1, -1.1, 2.1), tw=-26), 'out'),
]
hitf = lambda J, c: J['up']['head'] + nrm(J['bac']['head'] - J['up']['head']) * 0.30
fshot(
    42,
    [
        (0, (-1.6, 1.4, 1.15), (0.9, 3.9, 2.4), 44, 5),
        (16, (-1.3, 1.6, 1.2), (0.85, 4.2, 2.45), 42, 2),
        (47, (-0.2, 1.2, 1.3), (0.8, 4.4, 2.45), 40, -5),
    ],
    dict(bac=Track('bac', b), up=Track('up', u)),
    None,
    name='đòn kết',
    time=[(0, 0), (10, 8), (16, 15), (26, 16), (48, 26)],
    ones=[(0, 47)],
    shake=[(16, 2.2, 20)],
    mono={16: (*BW, V(0.8, 4.5, 2.6)), 17: (*BW, V(0.8, 4.5, 2.6)), 18: (*RD, V(0.8, 4.5, 2.6)), 19: (*RD, V(0.8, 4.5, 2.6))},
    st=dict(c=0.75, amb=0.7, rip=rips()),
    fxs=[
        flame(),
        star(20, hitf, 0.75, 3, z=0.9, life=8),
        shards(20, (0.75, 4.6, 2.6), 14, 0.8, 5, (-0.4, -0.8, 0.5), z=0.8, col=(238, 230, 208), s0=0.09),
    ],
    chain=lambda t, f: dict(on=0),
)
SHOTS[-1].st['up'] = lambda t, f: dict(
    crack=0.0 if t < 15 else min((t - 15) / 5, 1), angry=0.5 if t < 15 else -0.4, eyer=1.0 if t < 15 else 0.6, hand_l='open'
)
# ---------- 21. ngã ngồi, ngó lên: chụp rơi trùm kín
sit = dict(lean=-8, z=0.36, fl=(1.0, 0.46, 0, 16, -50), fr=(1.0, -0.46, 0, -16, -50), slide=1)
u = [
    (
        0,
        dict(
            U0,
            p=(0.6, 5.0),
            h=-80,
            lean=-30,
            z=0.90,
            hd=(0, -20, 0),
            lh=(0.4, 1.1, 2.1),
            g=(0.4, -1.1, 2.1),
            fl=(0.55, 0.45, 0, 14, -30),
            fr=(0.45, -0.45, 0, -14, -30),
        ),
        'lin',
    ),
    (
        9,
        dict(p=(0.6, 5.4), z=0.36, lh=(0.1, 0.95, 0.55), g=(0.1, -0.95, 0.55), **{k: v for k, v in sit.items() if k != 'z'}),
        'in',
    ),
    (12, dict(lean=-2, sq=0.92), 'out'),
    (20, dict(lean=6, sq=1.0), 'io'),
    (27, dict(hd=(20, 4, 6)), 'io'),
    (33, dict(hd=(0, -40, 0), lean=-4), 'snap'),
    (43, {}, 'lin'),
    (45, dict(sq=0.62, hd=(0, 0, 0), lean=4, lh=(0.5, 0.62, 0.35), g=(0.5, -0.62, 0.35)), 'snap'),
    (49, dict(sq=0.70), 'io'),
    (72, {}, 'lin'),
]
top = V(0.72, 5.1, 0)
s = fshot(
    70,
    [
        (0, (-1.5, 1.9, 0.70), (0.6, 5.0, 1.2), 42, 0),
        (34, (-1.1, 2.1, 0.72), (0.6, 5.1, 1.15), 40, 0),
        (69, (-0.7, 2.3, 0.75), (0.62, 5.1, 1.0), 38, 0),
    ],
    dict(up=Track('up', u)),
    [
        (0, (0.62, 5.3, 12), (0, 0, -1)),
        (35, (0.62, 5.3, 12), (0, 0, -1)),
        (45, (0.62, 5.30, 1.92), (0, 0, -1), 'in'),
        (48, (0.62, 5.30, 2.00), (0.06, 0, -1), 'out'),
        (51, (0.62, 5.30, 1.92), (-0.05, 0, -1), 'in'),
        (55, (0.62, 5.30, 1.94), (0.03, 0, -1), 'io'),
        (60, (0.62, 5.30, 1.92), (0, 0, -1), 'io'),
    ],
    name='chụp trùm lên chính hắn',
    shake=[(9, 1.3, 10), (45, 2.0, 14)],
    ones=[(35, 52)],
    mono={45: (*BW, V(0.62, 5.2, 1.6))},
    st=dict(c=0.75, amb=0.75, dyn=[((-1.6, 1.6, 1.7), (11, 5.2, 1.7))], rip=rips((9, 0.6, 5.0, 2.4), (45, 0.6, 4.9, 2.4))),
    fxs=[
        splash(9, (0.6, 5.0, 0), 1.6, 2, z=0.9),
        splash(11, (0.3, 4.6, 0), 0.8, 3, z=1.2),
        star(46, (0.62, 4.75, 1.5), 0.6, 5, z=1.6),
        splash(45, (0.62, 4.6, 0), 1.1, 7, z=1.8),
    ],
    chain=lambda t, f: dict(on=0, size=1.28, zb=0.9),
)
s.st['up'] = lambda t, f: dict(
    crack=1.0,
    angry=-0.6,
    eyer=(0.55 if t < 33 else 0.9),
    hand_l='open',
    hand_r='open',
    gaze=((0.8 * math.sin(t * 0.5) if t < 30 else 0), 0),
)
# ---------- 22. nhóm lại: lửa tràn vào bát, các đèn sáng lại lần lượt
b = [
    (
        0,
        dict(
            B0,
            p=(-0.62, -1.35),
            h=66,
            z=0.80,
            lean=8,
            g=(0.20, -0.18, 1.30),
            d=(20, 48),
            ex=dict(brow=0.6, mouth='line', smile=0.3),
        ),
        'lin',
    ),
    (14, dict(lean=22, g=(0.34, -0.10, 1.22), d=(4, 6), ex=dict(brow=0.2, mouth='smirk')), 'io'),
    (24, {}, 'lin'),
    (36, dict(lean=4, z=0.84, g=(0.22, -0.18, 1.12), d=(25, 44), ex=dict(brow=-0.1, mouth='smirk')), 'io'),
    (66, {}, 'lin'),
]
ON = {k: 28 + 4 * i for i, k in enumerate([3, 2, 1, 0, 7, 6, 4])}
s = fshot(
    58,
    [
        (0, (-3.0, -2.6, 0.95), (-0.2, -0.5, 1.45), 38, 0),
        (20, (-3.0, -2.9, 0.95), (-0.2, -0.4, 1.5), 40, 0),
        (61, (-3.9, -4.6, 1.35), (-0.1, 0.6, 1.75), 48, 0),
    ],
    dict(bac=Track('bac', b)),
    None,
    name='nhóm lại',
    st=dict(
        fall=REST,
        c=lambda t, f: min(max(f - 16, 0) / 6, 1) * (1 + 0.7 * math.exp(-max(f - 22, 0) / 7)),
        lamps=lamps({}, D0, ON),
        amb=lambda t, f: 0.7 + 0.3 * min(max(f - 28, 0) / 30, 1),
        moon=lambda t, f: 0.75 + 0.25 * min(max(f - 28, 0) / 30, 1),
        rip=rips(),
    ),
    fxs=[flame(0.70, lambda t, f: min(max(f - 16, 0) / 5, 1) * (1 + 0.6 * math.exp(-max(f - 21, 0) / 6)))],
)
s.st['bac'] = lambda t, f: dict(
    fire=1.0 - 0.75 * min(max(t - 24, 0) / 20, 1), broomst=dict(stub=min(max(t - 24, 0) / 20, 1) * 0.9)
)
s.state['dyn'] = (
    lambda g: lambda t, f: [(p, tuple(np.array(c) * (1 - 0.9 * min(max(t - 24, 0) / 20, 1)))) for p, c in g(t, f)]
)(s.state['dyn'])
# ---------- 23. kết: nhìn cây chổi cụt, nhún vai, quét tiếp; máy lùi ra
b = [
    (
        0,
        dict(
            B0,
            p=(-1.5, -2.0),
            h=235,
            z=0.86,
            lean=2,
            tw=0,
            two=0,
            g=(0.36, -0.34, 1.02),
            d=(-12, 52),
            lh=(0.10, 0.34, 0.86),
            hd=(-8, 4, 0),
            fl=(0.10, 0.13, 0, 10, 0),
            fr=(-0.08, -0.13, 0, -20, 0),
            ex=dict(brow=-0.2, mouth='line', smile=-0.2, browy=0.03, gaze=(-0.6, 0.4)),
        ),
        'lin',
    ),
    (14, {}, 'lin'),
    (
        20,
        dict(lh=(0.28, 0.50, 1.12), hd=(0, 2, 8), z=0.88, ex=dict(brow=-0.4, mouth='line', smile=-0.3, browy=0.06, open=0.7)),
        'snap',
    ),
    (28, dict(), 'lin'),
    (36, dict(lh=(0.10, 0.34, 0.86), hd=(0, 4, 0), z=0.84, ex=dict(brow=0.1, mouth='smirk', open=0.05)), 'io'),
    (
        48,
        dict(
            two=1,
            h=215,
            lean=20,
            tw=26,
            g=(0.30, 0.10, 0.95),
            d=(48, -46),
            lo=-0.46,
            hd=(0, 14, 0),
            ex=dict(brow=0.1, mouth='line', smile=0.8),
        ),
        'io',
    ),
]
for i in range(1, 6):
    b.append(
        (
            48 + i * 17,
            dict(
                tw=(-24 if i % 2 else 28),
                g=((0.34, -0.16, 0.95) if i % 2 else (0.30, 0.12, 0.95)),
                d=((-38, -46) if i % 2 else (48, -46)),
                side=(4 if i % 2 else -4),
            ),
            'io',
        )
    )
u = [(0, dict(U0, p=(0.62, 5.4), h=-80, sq=0.70, lh=(0.5, 0.62, 0.35), g=(0.5, -0.62, 0.35), **sit), 'lin')]
SHOTS.append(
    Shot(
        112,
        [
            (0, (-3.4, -3.6, 1.15), (-1.55, -2.0, 1.22), 40, 0),
            (38, (-3.5, -3.8, 1.1), (-1.5, -1.9, 1.20), 40, 0),
            (70, (-4.4, -5.4, 0.9), (-0.8, 0.4, 1.4), 42, 0),
            (111, (-5.9, -8.6, 0.85), (-0.5, 1.6, 1.8), 44, 0),
        ],
        dict(bac=Track('bac', b), up=Track('up', u)),
        lambda s, t: (V(0.62, 5.3, 1.92), nrm(V((0.10 if 84 < t < 104 else 0) * math.sin(t * 1.3), 0, -1))),
        name='kết',
        state=dict(
            lamps=[1, 1, 1, 1, 1, 0, 1, 1],
            fallTag=6,
            fall=REST,
            rip=rips((56, -1.8, -2.6, 0.6), (73, -2.2, -2.3, 0.6), (90, -1.8, -2.6, 0.6), (107, -2.2, -2.3, 0.6)),
        ),
        fxs=[
            flame(),
            puff(
                2,
                lambda J, c: J['bac']['grip'] + J['bac']['wd'] * 1.0,
                0.22,
                3,
                (0, 0, 0.5),
                30,
                z=0.2,
                col=(120, 120, 128),
                rise=2.0,
            ),
        ],
        st=dict(bac=dict(broomst=dict(stub=0.9), smear=0), up=dict(crack=1.0)),
        chain=lambda t, f: dict(on=0, size=1.28, zb=0.9),
        post=lambda f, df, cam, W, H: dict(fade=(0, 0, 0), fk=max((f - 100) / 11, 0) ** 1.5),
    )
)
