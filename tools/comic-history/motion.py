#!/usr/bin/env python3
"""motion.py — moving liquid for the history scenes, drawn every frame on top of the set and the puppets.

Owner 23/12: the film must look better than the last one; a painted still of a flood does not move. Events on a
panel (render.py), positions as fractions of the panel:
  {"do": "surge", "level": 0.7, "from": "right", "dur": 1.4}   a wave sweeps in, then keeps rolling; "level" = surface height
  {"do": "spray", "where": [x, y], "dur": 1.0, "power": 1.0}    drops and foam thrown out of a break
  {"do": "drip",  "where": [x, y]}                              drops falling from a seam
Colours are porter and foam by default ("colour": "#RRGGBB" to change the liquid). No people, flags or blood.
"""
import math

import numpy as np

AMBER = (188, 112, 38)
FOAM = (246, 236, 208)
INK = (43, 34, 25)
BRICK = (164, 90, 68)
WOOD = (134, 96, 64)


def _colour(e):
    v = e.get('colour')
    if isinstance(v, str) and v.startswith('#') and len(v) == 7:
        return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
    return AMBER


def _dark(c, k):
    return tuple(int(x * (1 - k)) for x in c)


def _blob(d, x, y, r, fill, width):
    d.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), fill=fill, outline=INK, width=max(1, width))


def _chunk(d, x, y, a, bw, bh, fill, width):
    ca, sa = math.cos(a), math.sin(a)
    d.polygon([(x + ca * i * bw - sa * j * bh, y + sa * i * bw + ca * j * bh) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              fill=fill, outline=INK, width=max(1, width))


def surge(d, e, age, size, s):
    PW, PH = size
    col = _colour(e)
    rng = np.random.default_rng(e['seed'])
    dur = float(e.get('dur', 1.4))
    u = min(1.0, age / dur)
    u = 1 - (1 - u) ** 2.2                                       # fast at first
    side = -1 if e.get('from', 'right') == 'right' else 1        # direction of travel
    level = float(e.get('level', 0.7)) * PH
    tall = float(e.get('crest', 0.16)) * PH * (1 - 0.35 * min(1.0, max(0.0, age - dur) / 3.0))   # the front sinks as it spreads
    front = (PW * (1.1 - 1.45 * u)) if side < 0 else (PW * (-0.1 + 1.45 * u))

    swell = 1.0 + 0.5 * min(1.0, max(0.0, age - dur))          # after the front passes, the swell grows: never a flat sheet

    def top(x, shift=0.0, k=1.0):
        behind = (x - front) * -side                              # >= 0 behind the front
        if behind < 0:
            return PH + 40
        nose = min(1.0, behind / (PW * 0.06))
        hump = math.exp(-((behind - PW * 0.13) / (PW * 0.13)) ** 2)
        wave = (math.sin(x * 0.0105 - side * age * 6.2 + shift) * 34 * s + math.sin(x * 0.027 + side * age * 9.5 + shift * 2) * 13 * s
                + math.sin(x * 0.0041 - side * age * 2.6 + shift) * 20 * s) * swell * k
        return level + (1 - nose) * PH * 0.12 - tall * hump + wave

    xs = np.linspace(-30, PW + 30, 110)
    bands = ((0.0, 0.0, 0.0, 1.0), (0.05, 0.10, 1.9, 0.9), (0.105, 0.21, 3.7, 0.8), (0.17, 0.32, 5.1, 0.7), (0.25, 0.42, 0.9, 0.6))
    for off, shade, phase, k in bands:
        pts = [(float(x), top(float(x), phase + age * off * 9, k) + off * PH) for x in xs]
        wet = [(x, y) for x, y in pts if y < PH + 30]
        if len(wet) < 2:
            return
        d.polygon(wet + [(wet[-1][0], PH + 60), (wet[0][0], PH + 60)], fill=_dark(col, shade))
        d.line(wet, fill=INK if off == 0 else _dark(col, shade + 0.2), width=int((5 if off == 0 else 4) * s), joint='curve')
        lip = tuple(min(255, int(v + (255 - v) * 0.34)) for v in _dark(col, shade))
        d.line([(x, y + 13 * s) for x, y in wet], fill=lip, width=int(7 * s), joint='curve')        # light under each crest
    for i in range(4):                                            # breaking curls that travel with the flow
        x = (i * (PW + 300) / 4 + side * age * 330 * s) % (PW + 300) - 150
        band = bands[i % 3]
        y = top(x, band[2] + age * band[0] * 9, band[3]) + band[0] * PH
        if y >= PH or top(x) >= PH:
            continue
        R = (58 + 18 * (i % 2)) * s * (0.85 + 0.15 * math.sin(age * 5 + i))
        spin = -side
        outer = [(x + spin * math.cos(a) * R * (1 - a / 9.0), y - math.sin(a) * R * (1 - a / 9.0)) for a in np.linspace(0.0, 4.4, 26)]
        d.line(outer, fill=INK, width=int(26 * s), joint='curve')
        d.line(outer, fill=FOAM, width=int(17 * s), joint='curve')
        d.line(outer[:12], fill=col, width=int(6 * s), joint='curve')
        for j in range(5):
            _blob(d, x + spin * R * (0.9 + 0.16 * j), y - R * 0.25 + math.sin(age * 11 + j) * 12 * s, (11 - j) * s * 1.4, FOAM, int(2 * s))
    for k in range(26):                                           # streaks of foam running in the body: it never sits still
        x = (float(rng.uniform(0, PW)) + side * age * float(rng.uniform(220, 560)) * s) % (PW + 300) - 150
        depth = float(rng.uniform(0.04, 0.30)) * PH
        y = top(x) + depth
        if top(x) >= PH or y >= PH:
            continue
        ln = float(rng.uniform(50, 170)) * s
        pts = [(x + ln * j / 8, y + math.sin(j * 0.9 + age * 8 + k) * 9 * s) for j in range(9)]
        d.line(pts, fill=(214, 156, 74) if k % 3 else FOAM, width=int(float(rng.uniform(5, 12)) * s), joint='curve')
    for k in range(90):                                           # foam riding the crest
        x = float(rng.uniform(-30, PW + 30))
        x += math.sin(age * 9 + k) * 12 * s
        y = top(x) + float(rng.uniform(-8, 30)) * s + math.sin(age * 13 + k * 1.7) * 7 * s
        if y < PH:
            _blob(d, x, y, float(rng.uniform(9, 28)) * s, FOAM, int(2 * s))
    for k in range(int(e.get('debris', 16))):                     # bricks, staves and casks carried along
        x = (float(rng.uniform(0, PW)) + side * age * float(rng.uniform(150, 420)) * s) % (PW + 120) - 60
        y = top(x) + float(rng.uniform(0.02, 0.24)) * PH + math.sin(age * 6 + k) * 9 * s
        a = float(rng.uniform(-3, 3)) + age * float(rng.uniform(-3.5, 3.5))
        if y >= PH or top(x) >= PH:
            continue
        if k % 5 == 0:                                            # a cask
            r = 34 * s
            _chunk(d, x, y, a, r * 0.75, r, WOOD, int(3 * s))
            for j in (-0.5, 0.5):
                ca, sa = math.cos(a), math.sin(a)
                d.line((x - ca * r * 0.75 - sa * r * j, y - sa * r * 0.75 + ca * r * j, x + ca * r * 0.75 - sa * r * j, y + sa * r * 0.75 + ca * r * j),
                       fill=(72, 70, 78), width=int(6 * s))
        elif k % 3 == 0:
            _chunk(d, x, y, a, 62 * s, 9 * s, WOOD, int(2 * s))
        else:
            _chunk(d, x, y, a, 24 * s, 12 * s, BRICK, int(2 * s))


def spray(d, e, age, size, s):
    PW, PH = size
    col = _colour(e)
    rng = np.random.default_rng(e['seed'])
    ox, oy = float(e['where'][0]) * PW, float(e['where'][1]) * PH
    dur, power = float(e.get('dur', 1.0)), float(e.get('power', 1.0))
    g = 2100 * s
    for k in range(int(150 * min(1.5, power))):
        born = float(rng.uniform(0, dur))
        ang = float(rng.uniform(-math.pi * 0.95, -math.pi * 0.05))
        v = float(rng.uniform(320, 1150)) * s * power
        r = float(rng.uniform(5, 20)) * s
        foam = rng.random() < 0.34
        t = age - born
        if t < 0 or t > 1.0:
            continue
        x = ox + math.cos(ang) * v * t
        y = oy + math.sin(ang) * v * t + 0.5 * g * t * t
        _blob(d, x, y, r * (1 - 0.35 * t), FOAM if foam else col, int(2 * s))


def drip(d, e, age, size, s):
    PW, PH = size
    col = _colour(e)
    ox, oy = float(e['where'][0]) * PW, float(e['where'][1]) * PH
    for k in range(3):
        t = (age + k * 0.21) % 0.63
        if age + k * 0.21 < 0.63 and age < k * 0.21:
            continue
        y = min(oy + 0.5 * 2600 * s * t * t, float(e.get('floor', e['where'][1] + 0.16)) * PH)   # it lands, it does not fall through
        r = 13 * s
        d.polygon([(ox + k * 9 * s - r * 0.7, y), (ox + k * 9 * s, y - r * 2.1), (ox + k * 9 * s + r * 0.7, y)], fill=col)
        d.ellipse((ox + k * 9 * s - r, y - r * 0.7, ox + k * 9 * s + r, y + r), fill=col, outline=INK, width=max(1, int(2 * s)))


def breach(d, e, age, size, s):
    """A wall giving way: a jagged hole with daylight behind it opens, and its bricks fly out and fall."""
    PW, PH = size
    rng = np.random.default_rng(e['seed'])
    ox, oy = float(e['where'][0]) * PW, float(e['where'][1]) * PH
    grow = min(1.0, age / 0.35)
    rx, ry = float(e.get('w', 0.11)) * PW * grow, float(e.get('h', 0.1)) * PH * grow
    edge = [(ox + math.cos(k / 16 * math.tau) * rx * (1 + 0.28 * (k % 2) + float(rng.uniform(-0.1, 0.1))),
             oy + math.sin(k / 16 * math.tau) * ry * (1 + 0.28 * (k % 2) + float(rng.uniform(-0.1, 0.1)))) for k in range(16)]
    if grow > 0.05:
        d.polygon(edge, fill=(170, 178, 194))
        d.line(edge + edge[:2], fill=INK, width=int(7 * s), joint='curve')
    g = 1900 * s
    for k in range(46):
        born = float(rng.uniform(0, 0.45))
        ang, v = float(rng.uniform(-math.pi, 0.2)), float(rng.uniform(220, 900)) * s
        a0, spin = float(rng.uniform(-3, 3)), float(rng.uniform(-9, 9))
        t = age - born
        if t < 0 or t > 1.1:
            continue
        _chunk(d, ox + math.cos(ang) * v * t, oy + math.sin(ang) * v * t + 0.5 * g * t * t, a0 + spin * t, 27 * s, 14 * s, BRICK, int(2.5 * s))


KINDS = {'surge': surge, 'spray': spray, 'drip': drip, 'breach': breach}


def draw(d, e, age, size, s):
    KINDS[e['do']](d, e, age, size, s)
