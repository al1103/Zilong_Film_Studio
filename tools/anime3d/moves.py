"""Kho động tác đã soạn sẵn. Mỗi động tác là khoá theo giây trong "hệ của động tác": gốc là chỗ đứng lúc bắt đầu, mặt nhìn +y.

Kênh của người: P hông; R, C, N xoay hông, ngực, đầu (độ: ngang, ngửa ra sau, nghiêng); rh tay phải (tính từ hông);
sd hướng vũ khí; gR tay phải cách tâm gậy; lg 1 = tay trái nắm vũ khí, cách tay phải `gap`; hL chỗ tay trái khi không nắm;
fR, fL bàn chân (x, y, z, trên không 0..1; trên không thì tính từ hông); ex nét mặt 0 cười, 1 nghiêm, 2 hét, 3 nhắm mắt.
Kênh của người đá: P, R, C, N, hL, hR cổ tay, cu nắm tay, fL, fR bàn chân.
"""

import math

import numpy as np

from rig import Keys, ease

GROUND = 0.07  # cổ chân khi bàn chân chạm đất


def _foot(x, y):
    return (x, y, GROUND, 0.0)


def _air(x, y, z):
    return (x, y, z, 1.0)


def guard(y=0.0, x=0.0):
    return {
        'P': (x, y, 0.77),
        'R': (-28, -8, 0),
        'C': (14, -6, 0),
        'N': (14, 12, 0),
        'rh': (0.31, -0.16, 0.10),
        'sd': (0.18, -0.82, 0.40),
        'gR': 0.05,
        'gap': 0.2,
        'lg': 0.0,
        'hL': (-0.20, 0.40, 0.42),
        'fR': _foot(x + 0.28, y - 0.35),
        'fL': _foot(x - 0.28, y + 0.39),
        'ex': 1,
        'brim': 0.0,
    }


# Kiếm khách thủ kiếm chĩa về trước, hai tay.
SWORD_GUARD = {'rh': (0.12, 0.30, 0.16), 'sd': (-0.38, 0.72, 0.60), 'lg': 1.0}


def keys(*rows):
    k = Keys()
    for t, e, ch in rows:
        k.k(t, e, **ch)
    return k


HUMAN = {}
END = {}  # chỗ đứng khi xong động tác, trong hệ của động tác

HUMAN['guard'] = keys((0, 's', guard()))
_stand = {
    **guard(),
    'P': (0, 0, 0.82),
    'R': (0, 0, 0),
    'C': (0, 2, 0),
    'N': (0, 0, 0),
    'rh': (0.30, 0.14, 0.12),
    'sd': (0.02, 0.05, 1.0),
    'gR': 0.0,
    'hL': (-0.25, 0.05, -0.06),
    'fR': _foot(0.12, -0.02),
    'fL': _foot(-0.12, 0.05),
    'ex': 0,
}
HUMAN['stand'] = keys((0, 's', _stand))
HUMAN['challenge'] = keys(
    (0, 's', guard()),
    (0.28, 'o', {'P': (0, 0.02, 0.79), 'R': (-34, 0, 0), 'C': (-22, 0, 0), 'N': (52, 2, 0), 'rh': (-0.02, 0.46, 0.40)}),
    (0.28, 'o', {'sd': (-0.56, 0.83, 0.02), 'gR': -0.40, 'hL': (-0.30, -0.02, 0.0)}),
    (0.9, 's', {'P': (0, 0.02, 0.785)}),
)
HUMAN['strike'] = keys(
    (0, 's', guard()),
    (0.20, 'o', {'P': (0, -0.08, 0.80), 'R': (-12, 12, 0), 'C': (-10, 14, 0), 'N': (4, -10, 0), 'rh': (0.10, -0.02, 0.78)}),
    (0.20, 'o', {'sd': (0.05, -0.86, 0.42), 'gR': -0.30, 'lg': 1.0, 'fR': _foot(0.18, -0.32), 'fL': (-0.16, 0.36, 0.22, 0.0)}),
    (0.36, 'i', {'P': (0, 0.30, 0.68), 'R': (4, -16, 0), 'C': (4, -18, 0), 'N': (0, 16, 0), 'rh': (0.02, 0.34, 0.42)}),
    (0.36, 'i', {'sd': (0, 0.86, 0.50), 'gR': -0.50, 'fR': _foot(0.18, -0.26), 'fL': _foot(-0.14, 0.62), 'ex': 2}),
    (0.50, 'o', {'P': (0, 0.34, 0.62), 'C': (6, -28, 0), 'rh': (0.02, 0.34, 0.12), 'sd': (0, 0.92, -0.12)}),
    (0.80, 's', guard(0.34)),
)
END['strike'] = (0, 0.34)
HUMAN['sweep'] = keys(
    (0, 's', guard()),
    (0.22, 'o', {'P': (0, -0.05, 0.72), 'R': (-52, -4, 0), 'C': (-34, -2, 0), 'N': (62, 6, 0), 'rh': (0.42, -0.04, 0.34)}),
    (0.22, 'o', {'sd': (0.80, -0.55, 0.10), 'gR': -0.35, 'lg': 1.0, 'fR': _foot(0.28, -0.36), 'fL': _foot(-0.24, 0.40)}),
    (0.40, 'i', {'P': (0, 0.22, 0.66), 'R': (8, -8, 0), 'C': (16, -8, 0), 'N': (-18, 8, 0), 'rh': (0.08, 0.40, 0.36)}),
    (0.40, 'i', {'sd': (0.14, 0.96, 0.24), 'gR': -0.45, 'fL': _foot(-0.22, 0.58), 'fR': _foot(0.26, -0.30), 'ex': 2}),
    (0.54, 'o', {'P': (0, 0.26, 0.64), 'R': (40, -8, 0), 'C': (32, -8, 0), 'N': (-54, 8, 0), 'rh': (-0.28, 0.30, 0.34)}),
    (0.54, 'o', {'sd': (-0.90, 0.38, 0.12)}),
    (0.85, 's', guard(0.25)),
)
END['sweep'] = (0, 0.25)
HUMAN['thrust'] = keys(
    (0, 's', guard()),
    (0.14, 'o', {'P': (0, -0.12, 0.68), 'R': (-40, -4, 0), 'C': (-20, -4, 0), 'N': (54, 4, 0), 'rh': (0.24, -0.14, 0.30)}),
    (0.14, 'o', {'sd': (-0.62, 0.77, 0.06), 'gR': -0.40, 'lg': 1.0, 'fL': _foot(-0.18, 0.40), 'fR': _foot(0.20, -0.42)}),
    (0.30, 'i', {'P': (0, 0.42, 0.58), 'R': (-30, -12, 0), 'C': (-14, -8, 0), 'N': (40, 12, 0), 'rh': (-0.08, 0.46, 0.38)}),
    (0.30, 'i', {'sd': (-0.48, 0.80, 0.34), 'gR': -0.50, 'fL': _foot(-0.08, 0.80), 'fR': _foot(0.18, -0.16), 'ex': 2}),
    (0.42, 'l', {'P': (0, 0.44, 0.58), 'rh': (-0.08, 0.46, 0.38)}),
    (0.70, 's', guard(0.40)),
)
END['thrust'] = (0, 0.40)
HUMAN['block'] = keys(
    (0, 's', guard()),
    (0.14, 'o', {'P': (0, -0.06, 0.70), 'R': (-6, 4, 0), 'C': (0, 6, 0), 'N': (4, 2, 0), 'rh': (0.33, 0.30, 0.50)}),
    (0.14, 'o', {'sd': (0.97, 0.0, 0.16), 'gR': 0.33, 'gap': -0.64, 'lg': 1.0, 'ex': 1}),
    (0.60, 's', {'P': (0, -0.06, 0.70)}),
)
SWORD_BLOCK = {'rh': (0.24, 0.34, 0.24), 'sd': (-0.62, 0.12, 0.74)}
HUMAN['hurt'] = keys(
    (0, 's', guard()),
    (0.10, 'o', {'P': (0, -0.20, 0.74), 'R': (-8, 14, 0), 'C': (20, 26, 6), 'N': (-14, 20, 0), 'rh': (0.40, -0.06, 0.14)}),
    (0.10, 'o', {'sd': (0.55, -0.55, 0.55), 'gR': 0.05, 'lg': 0.0, 'hL': (-0.42, 0.05, 0.34), 'ex': 2}),
    (0.10, 'o', {'fR': _foot(0.26, -0.50), 'fL': (-0.22, 0.16, 0.16, 0.0)}),
    (0.30, 'o', {'P': (0, -0.40, 0.66), 'C': (10, -14, 0), 'N': (4, 14, 0), 'fR': _foot(0.26, -0.78), 'fL': _foot(-0.26, 0.0)}),
    (0.55, 's', guard(-0.42)),
)
END['hurt'] = (0, -0.42)
HUMAN['down'] = keys(
    (0, 's', guard()),
    (0.10, 'o', {'P': (0, -0.30, 0.92), 'R': (0, 30, 0), 'C': (10, 20, 0), 'N': (0, 24, 0), 'rh': (0.44, 0.08, 0.30)}),
    (0.10, 'o', {'sd': (0.60, 0.20, 0.75), 'gR': 0.0, 'lg': 0.0, 'hL': (-0.46, 0.12, 0.30), 'ex': 2}),
    (0.10, 'o', {'fR': _air(0.16, 0.42, -0.50), 'fL': _air(-0.16, 0.30, -0.58)}),
    (
        0.42,
        'i',
        {'P': (0, -1.15, 0.20), 'R': (0, 74, 0), 'C': (0, 8, 0), 'fR': _air(0.18, 0.30, -0.62), 'fL': _air(-0.18, 0.36, -0.50)},
    ),
    (0.56, 'o', {'P': (0, -1.38, 0.27), 'R': (0, 80, 0), 'ex': 3}),
    (0.74, 'i', {'P': (0, -1.52, 0.16), 'R': (0, 86, 0), 'C': (0, 0, 0), 'N': (10, -4, 0), 'rh': (0.46, -0.08, 0.26)}),
    (
        0.74,
        'i',
        {'sd': (0.50, 0.0, 0.86), 'hL': (-0.46, -0.08, 0.12), 'fR': _air(0.18, -0.06, -0.80), 'fL': _air(-0.16, 0.02, -0.52)},
    ),
    (1.00, 's', {'P': (0, -1.52, 0.16)}),
)
END['down'] = (0, -1.5)
CROUCH = {
    'P': (0, 0, 0.38),
    'R': (0, -20, 0),
    'C': (6, -16, 0),
    'N': (-4, 18, 0),
    'rh': (0.40, -0.06, 0.24),
    'sd': (0.86, -0.30, 0.34),
    'gR': 0.0,
    'lg': 0.0,
    'hL': (-0.30, 0.40, -0.10),
    'fR': _foot(0.36, -0.10),
    'fL': _foot(-0.28, 0.24),
    'ex': 1,
}
HUMAN['kneel'] = keys((0, 's', guard()), (0.40, 'o', {**CROUCH, 'hL': (-0.24, 0.48, -0.20)}), (0.60, 's', {'P': (0, 0, 0.38)}))
HUMAN['tip-hat'] = keys(
    (0, 's', guard()),
    (0.45, 's', {'P': (0, 0, 0.79), 'R': (-6, -4, 0), 'C': (4, -4, 0), 'N': (-4, 12, 5), 'rh': (0.36, -0.10, 0.14)}),
    (0.45, 's', {'sd': (0.55, -0.62, 0.45), 'hL': (-0.21, 0.20, 0.55), 'brim': 1.0, 'ex': 0}),
    (0.90, 's', {'N': (-6, 4, 6)}),
)
_TUCK = {
    'R': (-10, 12, 0),
    'C': (-10, 14, 0),
    'N': (6, -8, 0),
    'rh': (0.06, -0.04, 0.80),
    'sd': (0.0, -0.86, 0.34),
    'gR': -0.25,
    'lg': 1.0,
    'fR': _air(0.18, -0.44, -0.42),
    'fL': _air(-0.15, 0.20, -0.42),
    'ex': 1,
}
_CHOP = {
    'R': (0, -24, 0),
    'C': (0, -26, 0),
    'N': (0, 20, 0),
    'rh': (0.0, 0.18, 0.32),
    'sd': (0, 0.93, -0.30),
    'gR': -0.50,
    'lg': 1.0,
    'fR': _air(0.12, -0.50, -0.50),
    'fL': _air(-0.12, -0.12, -0.70),
    'ex': 2,
}


def _posture(ch):
    return {k: v for k, v in ch.items() if k != 'P'}


# Nhảy: khoá theo pha 0 nhún, 1 rời đất, 2 đỉnh, 3 chạm đòn, 4 tiếp đất, 5 đứng dậy; hông P tính ở jump().
_g = _posture(guard())
LEAP_STRIKE = keys(
    (0, 's', _g),
    (0.6, 's', _posture(CROUCH)),
    (1, 's', _posture(CROUCH)),
    (1.5, 's', _TUCK),
    (2.35, 's', _TUCK),
    (3, 'i', _CHOP),
    (3.25, 'l', _CHOP),
    (4, 's', _posture(CROUCH)),
    (4.3, 's', _posture(CROUCH)),
    (5, 's', _g),
)
_FLY = {
    **_TUCK,
    'rh': (0.34, -0.10, 0.22),
    'sd': (0.45, -0.75, 0.40),
    'gR': 0.05,
    'lg': 0.0,
    'hL': (-0.44, 0.22, 0.40),
    'C': (0, -10, 0),
}
LEAP = keys(
    (0, 's', _g),
    (0.6, 's', _posture(CROUCH)),
    (1, 's', _posture(CROUCH)),
    (1.6, 's', _FLY),
    (3.4, 's', _FLY),
    (4, 's', _posture(CROUCH)),
    (4.3, 's', _posture(CROUCH)),
    (5, 's', _g),
)


def jump(table, t, times, land, hit=None, apex=1.2):
    """Kênh của cú nhảy ở giây t. times: giây của các pha 1..5; land: điểm tiếp đất (x, y);
    hit: vị trí hông lúc đòn chạm (x, y, z) hoặc None; apex: độ cao thêm ở đỉnh."""
    phases = [0, 1, 2, 3, 4, 5]
    ph = float(np.interp(t, [0, *times], phases))
    ch = {n: table.v(n, ph) for n in table.c}
    up, _, th, down, end = times
    low = CROUCH['P'][2]
    start = np.array([0, 0, low + 0.06])
    land = np.array([*land, low])
    if t <= up:
        P = np.array([0, 0, guard()['P'][2]]) * (1 - ease(t / up, 's')) + start * ease(t / up, 's')
    elif t >= down:
        P = land * (1 - ease((t - down - 0.1) / (end - down - 0.1), 's'))
        P += np.array([land[0], land[1], guard()['P'][2]]) * ease((t - down - 0.1) / (end - down - 0.1), 's')
    elif hit is None:
        u = (t - up) / (down - up)
        P = start * (1 - u) + land * u + np.array([0, 0, 4 * apex * u * (1 - u)])
    elif t <= th:
        u = (t - up) / (th - up)
        P = start * (1 - u) + np.array(hit) * u + np.array([0, 0, 4 * apex * u * (1 - u)])
    else:
        u = (t - th) / (down - th)
        P = np.array(hit) * (1 - u) + land * u
        P[2] = hit[2] * (1 - u**1.8) + low * u**1.8 + 0.25 * math.sin(math.pi * u) * min(1, hit[2] / 3)
    ch['P'] = P
    grounded = t <= up or t >= down
    base = land if t >= down else np.zeros(3)
    for n in ('fR', 'fL'):
        x, y, z, air = ch[n]
        if grounded:
            q = 0.0 if t <= up else ease((t - down - 0.1) / (end - down - 0.1), 's')
            a, b = (CROUCH[n], guard()[n]) if t >= down else (guard()[n], CROUCH[n])
            q = ease(t / up, 's') if t <= up else q
            ch[n] = np.array([base[0] + a[0] * (1 - q) + b[0] * q, base[1] + a[1] * (1 - q) + b[1] * q, GROUND, 0.0])
        else:
            ch[n] = np.array([x, y, min(z, -0.40) if air < 1 else z, 1.0])
    return ch


SHIFT = {'left': (-1.1, 0.0), 'right': (1.1, 0.0), 'back': (0.0, -1.1)}


def dodge(t, side):
    """Lách thấp 1,1 m sang một bên; chân phía đó đi trước."""
    dx, dy = SHIFT[side]
    q = ease((t - 0.03) / 0.27, 's')
    g = guard()
    low = max(0.0, math.sin(math.pi * min(1, max(0, t) / 0.5))) ** 0.8
    ch = {n: np.asarray(v, float) for n, v in g.items()}
    ch['P'] = np.array([dx * q, dy * q, g['P'][2] - 0.26 * low])
    ch['R'] = np.array([-28 + 6 * low, -8 - 10 * low, 16 * low * (np.sign(dx) if dx else 0)])
    ch['C'] = np.array([14 - 10 * low, -6 - 10 * low, 0])
    ch['hL'] = np.array([-0.40, 0.24, 0.42 - 0.40 * low])
    lead = 'fR' if dx > 0 or dy < 0 else 'fL'
    for n in ('fR', 'fL'):
        late = 0.0 if n == lead else 0.12
        u = ease((t - 0.02 - late) / 0.24, 's')
        x, y, z, _ = g[n]
        ch[n] = np.array([x + dx * u, y + dy * u, z + 0.16 * math.sin(math.pi * u), 0.0])
    return ch


def gait(t, dur, dist, running):
    """Đi hoặc chạy thẳng `dist` mét về +y trong `dur` giây; bàn chân cắm xuống sân ở từng bước."""
    step = 1.05 if running else 0.62
    n = max(2, round(dist / step))
    step = dist / n
    ramp = 0.12 if running else 0.2
    u = min(1, max(0, t / dur))
    # vào và ra êm: vận tốc tăng ở đầu, giảm ở cuối
    k = ramp
    s = (u * u / (2 * k) if u < k else (u - k / 2) if u < 1 - k else 1 - k - (1 - u) ** 2 / (2 * k)) / (1 - k)
    pos = s * n  # số bước đã đi
    phase = pos % 1
    bob = math.sin(math.pi * phase)
    g = guard()
    lean = -20 if running else -5
    ch = {c: np.asarray(v, float) for c, v in g.items()}
    amp = min(1.0, t / 0.15, (dur - t) / 0.15) if dur > t else 0.0
    amp = max(0.0, amp)
    swing = math.cos(math.pi * pos)  # +1: chân phải vừa chạm trước
    ch['P'] = np.array([0, s * dist, (0.72 if running else 0.79) + (0.09 if running else 0.03) * bob])
    ch['R'] = np.array([6 * swing, lean * amp - 2, 0])
    ch['C'] = np.array([-16 * swing * amp, -4 - 4 * amp, 0])
    ch['N'] = np.array([10 * swing * amp, 6 + (16 if running else 0) * amp, 0])
    ch['rh'] = np.array([0.33, -0.16 - 0.10 * swing, 0.12])
    ch['sd'] = np.array([0.12, -0.88, 0.20 if running else 0.40])
    ch['hL'] = np.array([-0.30, 0.16 + 0.26 * swing * amp, 0.16 + (0.18 if running else 0.0) * max(0, swing)])
    ch['ex'] = np.float64(1)
    hold = 0.34 if running else 0.60  # phần của chu kỳ hai bước mà bàn chân nằm trên đất
    for name, side, off in (('fR', 1, 0), ('fL', -1, 1)):
        c = (pos + off) / 2  # chu kỳ của chân này
        m = math.floor(c + hold / 2)
        plant = lambda i: min(dist, max(0.0, (2 * i - off) * step))
        a = c - (m - hold / 2)  # 0..hold: đang trên đất
        y0, y1 = plant(m), plant(m + 1)
        x = side * (0.07 if running else 0.09)
        if a <= hold:
            ch[name] = np.array([x, y0, GROUND, 0.0])
        else:
            q = (a - hold) / (1 - hold)
            y = y0 + (y1 - y0) * ease(q, 's')
            ch[name] = np.array([x, y, GROUND + (0.38 if running else 0.13) * max(0.0, math.sin(math.pi * q)) ** 0.8, 0.0])
    return ch


# ------------------------------------------------------------------ người đá
def g_idle(y=0.0):
    return {
        'P': (0, y, 1.76),
        'R': (0, 3, 0),
        'C': (6, 8, 0),
        'N': (-2, -14, 0),
        'hL': (-1.75, y + 0.9, 1.6),
        'hR': (1.7, y + 0.7, 1.5),
        'cu': (0.6, 0.6),
        'fR': (0.78, y + 0.55, 0.2),
        'fL': (-0.78, y - 0.10, 0.2),
    }


GIANT = {}
GIANT['guard'] = keys((0, 's', g_idle()))
GIANT['roar'] = keys(
    (0, 's', g_idle()),
    (
        0.35,
        's',
        {'C': (0, -10, 0), 'N': (0, -14, 0), 'P': (0, 0.05, 1.66), 'hL': (-1.5, 1.0, 1.3), 'hR': (1.5, 1.0, 1.3), 'cu': (1, 1)},
    ),
    (
        0.60,
        'o',
        {'C': (0, 14, 0), 'N': (0, 26, 0), 'P': (0, 0, 1.76), 'hL': (-2.5, 0.4, 2.7), 'hR': (2.5, 0.4, 2.7), 'cu': (0.1, 0.1)},
    ),
    (0.95, 'l', {'hL': (-2.55, 0.35, 2.8), 'hR': (2.55, 0.35, 2.8), 'C': (0, 15, 0), 'N': (0, 27, 0), 'P': (0, 0, 1.76)}),
    (1.30, 's', g_idle()),
)
# aim: chỗ nắm đấm phải tới, điền lúc dựng
GIANT['smash'] = keys(
    (0, 's', g_idle()),
    (0.42, 's', {'P': (0, -0.05, 1.76), 'C': (12, 12, 0), 'N': (-6, -24, 0), 'hL': (-1.35, 0.9, 5.1), 'cu': (1, 0.5)}),
    (0.64, 's', {'P': (0, -0.15, 1.74), 'C': (20, 20, 0), 'N': (-14, -32, 0), 'hL': (-1.55, 0.3, 5.6), 'hR': (1.75, 0.9, 1.7)}),
    (
        0.85,
        'i',
        {'P': (0, 0.60, 1.58), 'R': (-8, -12, 0), 'C': (-16, -36, 0), 'N': (6, 6, 0), 'hL': 'aim', 'hR': (1.9, 0.4, 2.0)},
    ),
    (1.08, 'l', {'P': (0, 0.58, 1.58), 'R': (-8, -12, 0), 'C': (-15, -34, 0), 'N': (6, 10, 0), 'hL': 'aim', 'cu': (1, 0.5)}),
    (1.50, 's', g_idle(0.1)),
)
GIANT['swipe'] = keys(
    (0, 's', g_idle()),
    (
        0.50,
        's',
        {'P': (0, -0.05, 1.70), 'R': (-10, 2, 0), 'C': (-34, 4, 0), 'N': (34, -14, 0), 'hR': (3.0, 0.1, 2.6), 'cu': (0.6, 0.45)},
    ),
    (
        0.80,
        'i',
        {'P': (0, 0.40, 1.54), 'R': (6, -8, 0), 'C': (18, -24, 0), 'N': (-14, 0, 0), 'hR': 'aim', 'hL': (-1.9, 0.6, 2.0)},
    ),
    (1.00, 'o', {'P': (0, 0.42, 1.54), 'C': (42, -20, 0), 'N': (-34, 0, 0), 'hR': (-1.7, 2.4, 1.6), 'hL': (-2.2, 0.0, 2.2)}),
    (1.45, 's', g_idle(0.1)),
)
END['smash'] = END['swipe'] = (0, 0.1)
GIANT['stagger'] = keys(
    (0, 's', g_idle()),
    (
        0.14,
        'o',
        {'P': (0, -0.35, 1.60), 'R': (0, 6, 0), 'C': (8, 16, 0), 'N': (0, 22, 0), 'hL': (-2.35, 0.2, 2.6), 'hR': (2.3, 0.3, 2.9)},
    ),
    (0.14, 'o', {'cu': (0.2, 0.2), 'fR': (0.78, 0.2, 0.2)}),
    (0.50, 's', {'P': (0, -0.45, 1.60), 'C': (4, -6, 0), 'N': (0, 4, 0), 'hL': (-1.9, 0.4, 1.7), 'hR': (1.9, 0.4, 1.8)}),
    (0.90, 's', g_idle(-0.40)),
)
END['stagger'] = (0, -0.40)
GIANT['cracking'] = keys(
    (0, 's', g_idle()),
    (
        0.14,
        'o',
        {
            'P': (0, -0.20, 1.62),
            'C': (4, 12, 0),
            'N': (0, 20, 0),
            'hL': (-2.3, 0.4, 2.0),
            'hR': (2.3, 0.4, 2.3),
            'cu': (0.2, 0.2),
        },
    ),
    (0.60, 's', {'P': (0, -0.24, 1.58), 'C': (0, 15, 0), 'N': (0, 28, 0), 'hL': (-2.4, 0.5, 2.1), 'hR': (2.4, 0.5, 2.4)}),
)


def g_gait(t, dur, dist):
    n = max(2, round(dist / 0.95))
    step = dist / n
    u = min(1, max(0, t / dur))
    pos = (u + math.sin(2 * math.pi * u * n) / (2 * math.pi * n) * 0.6) * n  # khựng lại mỗi bước cho nặng
    s = pos / n
    swing = math.cos(math.pi * pos)
    y = s * dist
    ch = {c: np.asarray(v, float) for c, v in g_idle(y).items()}
    amp = max(0.0, min(1.0, t / 0.3, (dur - t) / 0.3))
    ch['P'] = ch['P'] + [0.10 * swing * amp, 0, 0.05 * math.sin(math.pi * (pos % 1))]
    ch['C'] = np.array([-12 * swing * amp + 6 * (1 - amp), 2, 4 * swing * amp])
    ch['hL'] = ch['hL'] + np.array([0, 0.7 * swing, 0.1]) * amp
    ch['hR'] = ch['hR'] + np.array([0, -0.7 * swing, 0.1]) * amp
    hold = 0.62
    g = g_idle()
    for name, off in (('fR', 0), ('fL', 1)):
        c = (pos + off) / 2
        m = math.floor(c + hold / 2)
        plant = lambda i: min(dist, max(0.0, (2 * i - off) * step))
        a = c - (m - hold / 2)
        x, y0, z = g[name]
        if a <= hold:
            ch[name] = np.array([x, y0 + plant(m), z])
        else:
            q = (a - hold) / (1 - hold)
            ch[name] = np.array([x, y0 + plant(m) + (plant(m + 1) - plant(m)) * ease(q, 's'), z + 0.42 * math.sin(math.pi * q)])
    return ch
