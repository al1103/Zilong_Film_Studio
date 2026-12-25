from dien_vien import *

SHOTS = []
# ---------- 1. mở cảnh: máy lướt sát mặt nước, Bấc quét nước quanh ngọn lửa; một ngọn đèn xa tắt
sw = [
    (
        0,
        dict(
            B0,
            p=(-0.1, -2.6),
            h=195,
            z=0.80,
            lean=20,
            tw=28,
            g=(0.32, 0.10, 0.84),
            d=(48, -44),
            lo=-0.32,
            hd=(0, 14, 0),
            ex=dict(brow=0.1, mouth='line', smile=0.6),
        ),
        'lin',
    )
]
for i in range(1, 6):
    sw.append(
        (
            i * 18,
            dict(
                tw=(-24 if i % 2 else 28),
                g=((0.36, -0.16, 0.84) if i % 2 else (0.32, 0.12, 0.84)),
                d=((-38, -44) if i % 2 else (48, -44)),
                side=(4 if i % 2 else -4),
            ),
            'io',
        )
    )
SHOTS.append(
    Shot(
        78,
        [
            (0, (-8.0, -8.6, 0.40), (-0.6, -1.2, 1.5), 36, 2),
            (40, (-5.6, -5.9, 0.46), (-0.7, -0.8, 1.35), 38, 1),
            (77, (-4.1, -4.4, 0.62), (-0.8, 0.6, 1.30), 42, 0),
        ],
        dict(bac=Track('bac', sw)),
        name='mở cảnh',
        fxs=[flame()]
        + [splash(9 + 18 * i, lambda J, c: (J['bac']['grip'] + J['bac']['wd'] * 1.2) * V(1, 1, 0), 0.30, i) for i in range(5)],
        state=dict(lamps=lamps({2: 58}), rip=rips(*[(8 + 18 * i, -1.1, -2.6 - 0.5 * (i % 2), 0.8) for i in range(6)])),
    )
)
# ---------- 2. cận mặt: ngừng quét, liếc
n0 = dict(
    B0,
    p=(-1.6, -1.9),
    h=75,
    z=0.84,
    lean=8,
    g=(0.26, -0.12, 0.98),
    d=(60, -55),
    lo=-0.42,
    hd=(0, 10, 0),
    ex=dict(brow=0.1, smile=0.6),
)
SHOTS.append(
    Shot(
        48,
        [(0, (-1.05, -0.35, 1.52), (-1.62, -1.9, 1.42), 30, 0), (47, (-1.12, -0.62, 1.50), (-1.60, -1.9, 1.44), 29, -2)],
        dict(
            bac=Track(
                'bac',
                [
                    (0, n0, 'lin'),
                    (12, dict(ex=dict(brow=0.2, smile=0, gaze=(-1, 0.2))), 'io'),
                    (22, dict(hd=(-26, 2, 0), ex=dict(brow=0.7, smile=-0.3, gaze=(-1, 0))), 'snap'),
                    (34, dict(hd=(-24, -2, 0)), 'io'),
                    (
                        42,
                        dict(g=(0.30, -0.20, 1.16), d=(40, 24), z=0.78, lean=12, ex=dict(brow=1, mouth='grit', gaze=(-0.6, 0))),
                        'snap',
                    ),
                    (54, {}, 'lin'),
                ],
            )
        ),
        name='cận mặt',
        state=dict(lamps=lamps({}, [1, 1, 0, 1, 1, 1, 1, 1]), c=lambda t, f: 1.0, flash=0),
        fxs=[flame()],
    )
)
# ---------- 3. kẻ úp đèn bước vào, ngược trăng, dập tắt ngọn đèn kế bên
u = [(0, dict(U0, p=(0.3, 10.2), g=(0.30, -0.78, 1.25), d=(0, -80)), 'lin')] + walk(
    0, (0.3, 10.2), (0.9, 6.7), 3, 18, g=(0.30, -0.78, 1.25), d=(0, -80)
)
u += [
    (62, dict(p=(0.9, 6.6), h=-75, tw=-40, lean=0, g=(0.05, -0.80, 2.3), z=1.06, hd=(20, -10, 0)), 'io'),
    (70, dict(tw=38, lean=20, g=(0.85, 0.25, 2.55), z=0.98, hd=(10, -8, 0)), 'snap'),
    (84, dict(tw=34), 'io'),
    (100, dict(tw=0, h=-90, lean=16, g=(0.45, -0.72, 1.35), hd=(0, 8, 0)), 'io'),
]
lp = (2.28, 5.50)
SHOTS.append(
    Shot(
        96,
        [
            (0, (-0.9, 1.5, 0.35), (0.4, 8.5, 1.75), 46, -2),
            (50, (-0.7, 1.1, 0.38), (0.9, 6.8, 1.85), 44, -2),
            (66, (-0.6, 0.9, 0.45), (1.3, 6.2, 2.1), 44, 1),
            (95, (-0.4, 1.4, 0.45), (1.0, 6.3, 1.75), 38, 1),
        ],
        dict(up=Track('up', u)),
        [
            (0, ('H', (-0.1, 0.35, -0.45)), (-0.1, 0.5, -0.75)),
            (54, ('H', (-0.1, 0.3, -0.45)), (-0.1, 0.5, -0.75)),
            (63, ('H', (0.1, 0.9, 0.35)), (0.1, 0.8, 0.5), 'io'),
            (71, (2.28, 5.50, 3.72), (0, 0, -1), 'in', (0, 0, 0.35)),
            (80, (2.28, 5.50, 3.70), (0, 0, -1), 'lin'),
            (94, ('H', (0.0, -0.1, -0.55)), (0, 0, -1), 'io'),
        ],
        name='kẻ úp đèn vào',
        state=dict(
            lamps=lamps({1: 71}, [1, 1, 0, 1, 1, 1, 1, 1]),
            rip=rips((18, 0.7, 9.1, 1.2), (36, 0.6, 7.9, 1.3), (54, 0.9, 6.8, 1.5)),
        ),
        shake=[(18, 0.5, 8), (36, 0.6, 8), (54, 0.8, 9), (71, 0.9, 9)],
        fxs=[
            splash(18, (0.75, 9.1, 0), 0.7, 1),
            splash(36, (0.2, 7.9, 0), 0.7, 2),
            splash(54, (1.2, 6.8, 0), 0.8, 3),
            star(71, (2.28, 5.3, 2.8), 0.45, 4),
            puff(73, (2.28, 5.4, 2.5), 0.7, 5, (0, 0, -0.3), 24, col=(120, 130, 150), rise=0.9),
        ],
        chain=lambda t, f: dict(sag=0.10 if t < 58 else 0.2),
    )
)
# ---------- 4. đối mặt: toàn cảnh ngang, ngọn lửa ở giữa, chụp quay vòng
b = (
    [(0, dict(B0, p=(-0.9, -3.2), h=80, z=0.80, ex=dict(brow=0.8, mouth='grit')), 'lin')]
    + run(0, (-0.9, -3.2), (0.15, -2.0), 3, 6, ex=dict(brow=0.9, mouth='grit'), g=(0.05, -0.28, 1.05), d=(150, 24), lean=18)
    + [
        (
            26,
            dict(
                p=(0.35, -1.95),
                h=88,
                z=0.60,
                lean=14,
                tw=-35,
                g=(0.10, -0.30, 0.95),
                d=(160, 16),
                lo=-0.42,
                fl=(0.42, 0.18, 0, 12, 0),
                fr=(-0.40, -0.20, 0, -50, 0),
                ht=0,
            ),
            'snap',
        ),
        (60, dict(z=0.62), 'io'),
    ]
)
u4 = dict(U0, p=(0.9, 5.6), h=-92, g=(0.25, -0.70, 2.35), d=(0, 80), tw=-15, lean=8)


def spin(s, t):
    h = solve(s.pose('up', t), 'up')['har']
    a = -t * 0.42 - 0.002 * t * t
    r = 1.15
    q = h + V(math.cos(a) * r, math.sin(a) * r, 0.18)
    return q, nrm(V(math.cos(a), math.sin(a), -0.12))


SHOTS.append(
    Shot(
        54,
        [(0, (5.9, 0.9, 0.62), (-0.1, 1.5, 1.75), 54, 0), (59, (5.3, -0.9, 0.50), (0.2, 1.7, 1.7), 53, -3)],
        dict(
            bac=Track('bac', b),
            up=Track(
                'up',
                [
                    (0, u4, 'lin'),
                    (20, dict(tw=10, side=-3), 'io'),
                    (40, dict(tw=-15, side=3), 'io'),
                    (60, dict(tw=10, lean=12), 'io'),
                ],
            ),
        ),
        spin,
        name='đối mặt',
        state=dict(
            lamps=lamps({}, [1, 0, 0, 1, 1, 1, 1, 1]),
            rip=rips((6, -0.5, -2.8, 0.6), (12, -0.2, -2.4, 0.6), (24, 0.4, -1.9, 1.0)),
        ),
        fxs=[
            flame(),
            splash(6, lambda J, c: J['bac']['anl'] * V(1, 1, 0), 0.3, 3),
            splash(12, lambda J, c: J['bac']['anr'] * V(1, 1, 0), 0.3, 4),
            splash(24, (0.3, -2.3, 0), 0.55, 5),
        ],
        chain=lambda t, f: dict(sag=-0.05),
    )
)
# ---------- 5. cú ném đầu tiên
import cu_nem_dau as T5

s = T5.S0
s.name = 'cu nem dau'
s.state['lamps'] = lamps({}, [1, 0, 0, 1, 1, 1, 1, 1])
SHOTS.append(s)
