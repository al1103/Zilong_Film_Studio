"""Sample film of the 3D scene builder: "Cái bóng đến muộn" (30 s). Pure Python (docs/scene3d.md).

Premise in the first caption, the delay shown, a rule learned (it now acts 3 s early), the warning paid off
(the pot), then a new surprise at the end (the shadow runs away).
"""
import math

from base import ease

DUR = 30.0
TRIM = 1.0                    # the film starts this far into the story (the walker is already on screen)
HEIGHT = 1.62                 # character height in metres
STRIDE = 0.92                 # metres per full stride (two steps)
LAG = 3.0
FALL = 18.45                  # the rope snaps
IMPACT = 19.09
SHAKE = [(IMPACT, 0.45)]      # (start, seconds) the camera shakes
FULL = [(18.15, 20.1)]        # the pot moves inside the set: these seconds are rendered whole, not from a plate


def walk_x(t):
    """The walker's x: walks in and stops at 0 at t=1.6, constant speed before."""
    v = 0.85
    stop = 1.6
    if t < stop - 0.4:
        return v * (t - (stop - 0.4)) - v * 0.2
    if t < stop:
        u = (t - (stop - 0.4)) / 0.4
        return -v * 0.2 * (1 - u) ** 2
    return 0.0

def jump(t, t0):
    """(height, crouch) of a jump that leaves the ground at t0."""
    a, air = 0.22, 0.62
    if t0 - a <= t < t0:
        return 0.0, ease((t - (t0 - a)) / a) * 0.55
    if t0 <= t < t0 + air:
        u = (t - t0) / air
        return 0.55 * 4 * u * (1 - u), 0.0
    if t0 + air <= t < t0 + air + 0.3:
        return 0.0, (1 - ease((t - t0 - air) / 0.3)) * 0.6
    return 0.0, 0.0

def base(t):
    """What the body does at time t, before any delay: a dict the sprite drawer understands."""
    s = dict(x=walk_x(t), y=0.0, walk=0.0, phase=0.0, crouch=0.0, arm=0.0, head='calm', flip=False, tilt=0.0, run=0.0)
    if t < 1.6:
        s['walk'] = 1.0 if t < 1.35 else 1.0 - ease((t - 1.35) / 0.25)
        s['phase'] = walk_x(t) / STRIDE
    return s

def actor(t):
    s = base(t)
    if 2.8 <= t < 5.2:
        s['head'] = 'shocked' if t >= 4.4 else 'calm'
        s['tilt'] = -6 * ease((t - 2.8) / 0.4)          # looks up and round at the wall
    if 5.2 <= t < 9.6:
        s['head'] = 'shocked' if t < 8.4 else 'calm'
        s['tilt'] = -6 * (1 - ease((t - 8.0) / 0.6))
    y, c = jump(t, 9.9)
    s['y'] += y; s['crouch'] = max(s['crouch'], c)
    if y > 0.05:
        s['arm'] = 1.0 * min(1.0, y / 0.3)
    if 13.3 <= t < 15.9:
        s['head'] = 'happy'
        s['arm'] = 0.35 * max(0.0, math.sin((t - 13.3) * 9)) if t < 14.3 else 0.0
    if 15.9 <= t < 18.2:
        s['head'] = 'shocked'; s['tilt'] = -4
    # ducks just in time
    if 18.15 <= t:
        u = ease((t - 18.15) / 0.22)
        if t >= 21.6:
            u = 1 - ease((t - 21.6) / 0.8)
        s['crouch'] = max(s['crouch'], u)
        s['head'] = 'shocked' if t < 21.4 else ('calm' if t < 22.6 else 'happy')
        s['tilt'] = 10 * u
        s['x'] -= 0.95 * ease((t - 18.15) / 0.24)
    if 24.6 <= t:
        s['head'] = 'happy' if t < 25.5 else 'shocked'
    return s

def shadow(t):
    """The shadow: three seconds late, then from 15 s three seconds early, then on its own."""
    if t < 14.0:
        s = actor(t - LAG)
        s['head'] = 'calm' if t < 13.0 else 'happy'
        return s
    s = base(5.0)
    s['head'] = 'calm'
    s['x'] = -0.55 * ease((t - 15.2) / 0.3)
    if 15.2 <= t:
        u = ease((t - 15.2) / 0.22)
        if 18.4 <= t:
            u = 1 - ease((t - 18.4) / 0.6)
        s['crouch'] = u
    if 22.2 <= t < 24.4:                                 # it waves
        s['arm'] = ease((t - 22.2) / 0.3) * (1 - ease((t - 24.0) / 0.4)) * (0.82 + 0.18 * math.sin((t - 22.2) * 12))
    if t >= 25.0:                                        # turns, and runs away to the left
        s['flip'] = True
        d = t - 25.35
        if d < 0:
            s['crouch'] = 0.45 * ease((t - 25.0) / 0.3)
        else:
            x = 2.9 * (d * d / 1.0 if d < 0.5 else d - 0.25)
            s['x'] = -0.55 - x
            s['run'] = 1.0; s['walk'] = 1.0; s['phase'] = x / (STRIDE * 1.7)
    return s

CAPTIONS = [
    (0.3, 3.4, "Sáng nay, cái bóng của bạn đến muộn."),
    (4.7, 6.9, "Đúng ba giây."),
    (7.4, 9.6, "Bạn thử nhảy một cái."),
    (10.6, 12.6, "Một... hai... ba."),
    (13.2, 14.9, "Vui đấy chứ."),
    (15.5, 18.0, "Cho đến khi nó ngồi thụp xuống trước bạn."),
    (19.2, 21.6, "Chậu hoa sượt đúng chỗ đầu bạn."),
    (22.3, 24.8, "Từ giờ, nó làm gì, bạn làm nấy."),
    (25.7, 27.4, "Rồi nó bỏ chạy."),
    (28.0, 29.8, "Bạn còn ba giây."),
]


def shot(start, end, frm, to, look, lens, look_to=None, **more):
    return dict(t=(start, end), frm=frm, to=to, look=look, look_to=look_to, lens=lens, **more)


# plate_t: the moment whose set state the plate shows (after the crash: the shards on the floor).
# look_u: how far the look has swung at t (default: eased over the shot).
SHOTS = [
    shot(0.0, 3.0, (0.35, -6.9, 1.55), (0.25, -6.3, 1.55), (0.0, -0.4, 1.4), 38),
    shot(3.0, 4.6, (1.2, -4.9, 1.35), (0.95, -4.6, 1.35), (0.45, -0.4, 1.15), 45),
    shot(4.6, 7.2, (0.55, -3.9, 1.5), (0.5, -3.4, 1.5), (0.35, -0.5, 1.3), 52),
    shot(7.2, 13.0, (0.35, -5.4, 1.3), (0.55, -4.8, 1.35), (0.35, -0.5, 1.2), 45),
    shot(13.0, 15.0, (0.2, -3.6, 1.55), (0.3, -3.3, 1.55), (0.3, -0.6, 1.35), 55, fstop=1.1),
    shot(15.0, 18.15, (0.45, -4.7, 1.3), (0.15, -4.2, 1.2), (0.05, -0.4, 0.95), 44),
    shot(18.15, 18.95, (-0.35, -5.7, 1.45), (-0.3, -5.5, 1.35), (-0.2, -0.85, 1.4), 42, look_to=(-0.2, -0.85, 0.95),
         look_u=lambda t: min(1.0, (max(0.0, t - FALL) / 0.62) ** 2)),
    shot(18.95, 21.6, (-0.25, -4.2, 1.25), (-0.25, -4.2, 1.25), (-0.15, -0.7, 0.66), 45, plate_t=20.5),
    shot(21.6, 25.0, (0.0, -4.8, 1.35), (-0.15, -4.4, 1.35), (-0.25, -0.4, 1.15), 45, plate_t=20.5),
    shot(25.0, 27.6, (-0.4, -6.7, 1.5), (-0.7, -6.6, 1.5), (-0.35, -0.3, 1.2), 38, look_to=(-0.9, -0.3, 1.2), plate_t=20.5),
    shot(27.6, 30.0, (-0.45, -4.0, 1.55), (-0.45, -2.55, 1.55), (-0.45, -0.8, 1.38), 55, fstop=1.1, plate_t=20.5,
         plate_w=2560),       # the longest push-in, so a bigger plate
]
