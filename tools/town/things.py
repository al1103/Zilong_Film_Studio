"""things.py — small blocky props an episode of "Ở thị trấn này..." brings into Gạch Hồng.

The town (tools/town/town.py) stays the same every episode; what changes is the rule, and the rule
usually needs one or two objects you can see: a kite, a clock that runs late, a red balloon, a rooster.
A brief lists them under town.things:

  {"id": "dieu", "kind": "kite", "at": "square", "off": [3, 2], "z": 9, "color": [0.95, 0.3, 0.3],
   "scale": 1.0, "yaw": 0, "text": "...", "hidden": false}

and each shot can stage them with props:

  "show": ["dieu"], "hide": ["dieu"]          # hidden things appear / visible things go
  "anim": {"dieu": "sway"}                    # spin | bob | sway | fall | rise | pop | shake | roll | pulse
  "move": {"dieu": [6, -2]}                    # slide by (dx, dy) over the shot
  "hold": {"bi": "dieu"}                       # in an actor's right hand
  "text": {"bien": "CẤM CHẠY"}                 # new words on a thing that has text

Every kind is built from boxes, cylinders and cones around a root empty, standing on z=0 with its
front toward -y, so a still camera (az -90) reads it. Handheld kinds keep their grip at the origin.
Nothing here copies another channel's assets.
"""
import math

from kit import box, cone, cyl, empty, mat, text, lin  # noqa: F401

KINDS = {}
HANDHELD = {'umbrella', 'balloon', 'icecream', 'flower', 'book', 'camera', 'bucket', 'basket', 'lantern', 'bottle',
            'paintcan', 'ball', 'kite-hand', 'letter', 'phone'}
HEIGHT = {}  # rough height of each kind, so a close camera aims at it


def kind(name, h):
    def wrap(fn):
        KINDS[name] = fn
        HEIGHT[name] = h
        return fn
    return wrap


def _m(th, key, default, rough=0.6, emit=0.0):
    c = th.get(key, default)
    return mat(f"{th['id']}_{key}", tuple(c), rough, emit=emit)


# ------------------------------------------------------------------ outdoor things
@kind('kite', 2.0)
def kite(th, r):
    c = _m(th, 'color', (0.95, 0.3, 0.3))
    stick = mat('kitestick', (0.55, 0.38, 0.22), 0.8)
    box(f"{th['id']}_sail", (1.7, 0.08, 1.7), (0, 0, 1.6), c, r, 0.02, rot=(0, math.radians(45), 0))
    box(f"{th['id']}_v", (0.08, 0.12, 2.3), (0, -0.05, 1.6), stick, r, 0.0)
    box(f"{th['id']}_h", (2.3, 0.12, 0.08), (0, -0.05, 1.6), stick, r, 0.0)
    tail = _m(th, 'color2', (0.98, 0.85, 0.25))
    for k in range(4):
        box(f"{th['id']}_bow{k}", (0.45, 0.06, 0.18), (0.12 * math.sin(k), 0, 0.2 - k * 0.55), tail, r, 0.02,
            rot=(0, math.radians(25 * (-1) ** k), 0))


@kind('umbrella', 2.4)
def umbrella(th, r):
    cyl(f"{th['id']}_pole", 0.06, 2.4, (0, 0, 1.1), mat('umbpole', (0.25, 0.22, 0.2), 0.5), 8, r)
    cone(f"{th['id']}_top", 1.5, 0.08, 0.7, (0, 0, 2.3), _m(th, 'color', (0.12, 0.12, 0.14), 0.5), 10, r)


@kind('balloon', 3.6)
def balloon(th, r):
    box(f"{th['id']}_ball", (1.0, 1.0, 1.25), (0, 0, 3.4), _m(th, 'color', (0.92, 0.12, 0.12), 0.25), r, 0.45)
    box(f"{th['id']}_knot", (0.18, 0.18, 0.2), (0, 0, 2.72), _m(th, 'color', (0.92, 0.12, 0.12), 0.25), r, 0.05)
    box(f"{th['id']}_string", (0.03, 0.03, 2.6), (0, 0, 1.35), mat('string', (0.95, 0.95, 0.95), 0.7), r, 0.0)


@kind('lantern', 1.2)
def lantern(th, r):
    c = _m(th, 'color', (0.98, 0.35, 0.18), 0.4, emit=2.5)
    box(f"{th['id']}_body", (0.8, 0.8, 1.0), (0, 0, -0.9), c, r, 0.25)
    cap = mat('lantcap', (0.95, 0.8, 0.25), 0.4)
    box(f"{th['id']}_cap", (0.6, 0.6, 0.15), (0, 0, -0.35), cap, r, 0.04)
    box(f"{th['id']}_cap2", (0.6, 0.6, 0.15), (0, 0, -1.45), cap, r, 0.04)
    box(f"{th['id']}_hook", (0.05, 0.05, 0.3), (0, 0, -0.15), cap, r, 0.0)


@kind('clock', 7.5)
def clock(th, r):
    pole = mat('clockpole', (0.3, 0.32, 0.36), 0.5)
    box(f"{th['id']}_pole", (0.45, 0.45, 6.0), (0, 0, 3.0), pole, r, 0.08)
    box(f"{th['id']}_case", (2.6, 0.6, 2.6), (0, 0, 7.0), _m(th, 'color', (0.2, 0.42, 0.75), 0.5), r, 0.25)
    box(f"{th['id']}_face", (2.1, 0.2, 2.1), (0, -0.25, 7.0), mat('clockface', (0.99, 0.98, 0.93), 0.5), r, 0.12)
    hand = mat('clockhand', (0.12, 0.12, 0.14), 0.5)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        box(f"{th['id']}_tick{k}", (0.1, 0.1, 0.22), (0.82 * math.sin(a), -0.38, 7.0 + 0.82 * math.cos(a)), hand, r, 0.0,
            rot=(0, a, 0))
    for nm, ln, w in (('hand_h', 0.5, 0.14), ('hand_m', 0.78, 0.09)):
        piv = empty(f"{th['id']}_{nm}", (0, -0.4, 7.0), r)
        box(f"{th['id']}_{nm}_bar", (w, 0.06, ln), (0, 0, ln / 2), hand, piv, 0.0)
    box(f"{th['id']}_pin", (0.16, 0.1, 0.16), (0, -0.42, 7.0), mat('clockpin', (0.85, 0.1, 0.1), 0.4), r, 0.02)


@kind('flowerpot', 1.5)
def flowerpot(th, r):
    cone(f"{th['id']}_pot", 0.55, 0.75, 0.9, (0, 0, 0.45), mat('pot_clay', (0.78, 0.4, 0.25), 0.8), 10, r)
    stem = mat('stem', (0.3, 0.62, 0.3), 0.8)
    head = _m(th, 'color', (0.98, 0.82, 0.15), 0.5)
    for k, (dx, h) in enumerate(((-0.25, 1.4), (0.0, 1.7), (0.28, 1.3))):
        box(f"{th['id']}_stem{k}", (0.08, 0.08, h - 0.9), (dx, 0, 0.9 + (h - 0.9) / 2), stem, r, 0.0)
        box(f"{th['id']}_head{k}", (0.42, 0.2, 0.42), (dx, 0, h), head, r, 0.12)


@kind('flower', 1.0)
def flower(th, r):
    box(f"{th['id']}_stem", (0.07, 0.07, 0.9), (0, 0, 0.45), mat('stem', (0.3, 0.62, 0.3), 0.8), r, 0.0)
    box(f"{th['id']}_head", (0.45, 0.2, 0.45), (0, 0, 0.95), _m(th, 'color', (0.98, 0.82, 0.15), 0.5), r, 0.12)


@kind('tree', 6.0)
def tree(th, r):
    box(f"{th['id']}_trunk", (0.7, 0.7, 3.2), (0, 0, 1.6), mat('bark', (0.45, 0.32, 0.22), 0.9), r, 0.1)
    box(f"{th['id']}_leaf", (3.2, 3.2, 2.8), (0, 0, 4.3), _m(th, 'color', (0.36, 0.68, 0.34), 0.8), r, 0.45)


@kind('chicken', 1.6)
def chicken(th, r):
    c = _m(th, 'color', (0.97, 0.95, 0.9), 0.8)
    box(f"{th['id']}_body", (0.9, 1.1, 0.8), (0, 0.1, 0.85), c, r, 0.2)
    box(f"{th['id']}_head", (0.5, 0.5, 0.55), (0, -0.45, 1.4), c, r, 0.12)
    box(f"{th['id']}_beak", (0.18, 0.25, 0.14), (0, -0.78, 1.38), mat('beak', (0.98, 0.7, 0.15), 0.5), r, 0.03)
    box(f"{th['id']}_comb", (0.12, 0.35, 0.28), (0, -0.45, 1.78), mat('comb', (0.9, 0.12, 0.12), 0.5), r, 0.04)
    box(f"{th['id']}_wattle", (0.12, 0.12, 0.2), (0, -0.68, 1.2), mat('comb', (0.9, 0.12, 0.12), 0.5), r, 0.03)
    tail = _m(th, 'color2', (0.15, 0.45, 0.3), 0.5)
    for k in range(3):
        box(f"{th['id']}_tail{k}", (0.12, 0.25, 0.75), ((k - 1) * 0.18, 0.7, 1.3 + 0.08 * (k % 2)), tail, r, 0.04,
            rot=(math.radians(-25), 0, 0))
    leg = mat('beak', (0.98, 0.7, 0.15), 0.5)
    for dx in (-0.2, 0.2):
        box(f"{th['id']}_leg{dx}", (0.08, 0.08, 0.5), (dx, 0.1, 0.25), leg, r, 0.0)
    for dx in (-0.12, 0.12):
        box(f"{th['id']}_eye{dx}", (0.07, 0.04, 0.09), (dx, -0.71, 1.48), mat('eye', (0.05, 0.05, 0.05), 0.4), r, 0.0)


def _four_legs(th, r, c, w, d, h, leg):
    for dx in (-w, w):
        for dy in (-d, d):
            box(f"{th['id']}_leg{dx}{dy}", (leg, leg, h), (dx, dy, h / 2), c, r, 0.03)


@kind('dog', 1.6)
def dog(th, r):
    c = _m(th, 'color', (0.72, 0.5, 0.3), 0.8)
    box(f"{th['id']}_body", (0.9, 1.7, 0.8), (0, 0.1, 0.95), c, r, 0.18)
    box(f"{th['id']}_head", (0.75, 0.75, 0.7), (0, -0.95, 1.45), c, r, 0.15)
    box(f"{th['id']}_snout", (0.4, 0.35, 0.3), (0, -1.4, 1.32), _m(th, 'color2', (0.95, 0.88, 0.75), 0.8), r, 0.08)
    box(f"{th['id']}_nose", (0.16, 0.08, 0.12), (0, -1.58, 1.42), mat('eye', (0.05, 0.05, 0.05), 0.4), r, 0.02)
    for dx in (-0.3, 0.3):
        box(f"{th['id']}_ear{dx}", (0.16, 0.3, 0.45), (dx, -0.9, 1.65), _m(th, 'color2', (0.45, 0.3, 0.18), 0.8), r, 0.05)
        box(f"{th['id']}_eye{dx}", (0.09, 0.04, 0.11), (dx * 0.55, -1.33, 1.6), mat('eye', (0.05, 0.05, 0.05), 0.4), r, 0.0)
    box(f"{th['id']}_tail", (0.12, 0.6, 0.12), (0, 1.15, 1.35), c, r, 0.04, rot=(math.radians(35), 0, 0))
    _four_legs(th, r, c, 0.3, 0.6, 0.6, 0.22)


@kind('cat', 1.2)
def cat(th, r):
    c = _m(th, 'color', (0.95, 0.6, 0.25), 0.8)
    box(f"{th['id']}_body", (0.6, 1.1, 0.55), (0, 0.1, 0.65), c, r, 0.15)
    box(f"{th['id']}_head", (0.6, 0.55, 0.5), (0, -0.6, 1.0), c, r, 0.12)
    for dx in (-0.2, 0.2):
        cone(f"{th['id']}_ear{dx}", 0.14, 0.0, 0.25, (dx, -0.6, 1.35), c, 4, r)
        box(f"{th['id']}_eye{dx}", (0.08, 0.04, 0.1), (dx * 0.6, -0.88, 1.05), mat('cateye', (0.2, 0.6, 0.2), 0.4), r, 0.0)
    box(f"{th['id']}_tail", (0.1, 0.1, 0.8), (0, 0.65, 0.95), c, r, 0.03, rot=(math.radians(-20), 0, 0))
    _four_legs(th, r, c, 0.2, 0.4, 0.4, 0.15)


@kind('bicycle', 2.2)
def bicycle(th, r):
    import bpy
    frame = _m(th, 'color', (0.15, 0.55, 0.85), 0.4)
    tyre = mat('tyre', (0.12, 0.12, 0.13), 0.8)
    for dy in (-1.1, 1.1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.75, minor_radius=0.08, major_segments=24, minor_segments=6)
        w = bpy.context.active_object
        w.name = f"{th['id']}_wheel{dy}"
        w.data.materials.append(tyre)
        w.parent = r
        w.location = (0, dy, 0.8)
        w.rotation_euler = (0, math.radians(90), 0)
    box(f"{th['id']}_bar", (0.12, 2.0, 0.12), (0, 0, 1.25), frame, r, 0.02, rot=(math.radians(-8), 0, 0))
    box(f"{th['id']}_post", (0.12, 0.12, 0.9), (0, 0.35, 1.25), frame, r, 0.02)
    box(f"{th['id']}_fork", (0.12, 0.12, 1.1), (0, -1.0, 1.25), frame, r, 0.02, rot=(math.radians(15), 0, 0))
    box(f"{th['id']}_seat", (0.35, 0.6, 0.12), (0, 0.4, 1.75), mat('seat', (0.15, 0.12, 0.1), 0.6), r, 0.05)
    box(f"{th['id']}_handle", (1.0, 0.1, 0.1), (0, -0.85, 1.85), mat('seat', (0.15, 0.12, 0.1), 0.6), r, 0.03)
    box(f"{th['id']}_basket", (0.7, 0.5, 0.4), (0, -1.35, 1.65), mat('basket', (0.8, 0.62, 0.35), 0.9), r, 0.05)


@kind('bucket', 1.0)
def bucket(th, r):
    cone(f"{th['id']}_body", 0.4, 0.5, 0.75, (0, 0, -0.75), _m(th, 'color', (0.25, 0.55, 0.9), 0.4), 12, r)
    box(f"{th['id']}_handle", (0.9, 0.05, 0.05), (0, 0, -0.2), mat('wire', (0.6, 0.6, 0.62), 0.4), r, 0.0)


@kind('crate', 1.2)
def crate(th, r):
    box(f"{th['id']}_box", (1.4, 1.4, 1.1), (0, 0, 0.55), _m(th, 'color', (0.78, 0.6, 0.38), 0.8), r, 0.06)
    if th.get('text'):
        _label(th, r, (0, -0.72, 0.6), 0.32, 1.2)


@kind('bell', 4.2)
def bell(th, r):
    post = mat('bellpost', (0.45, 0.32, 0.22), 0.8)
    for dx in (-1.2, 1.2):
        box(f"{th['id']}_post{dx}", (0.3, 0.3, 4.0), (dx, 0, 2.0), post, r, 0.05)
    box(f"{th['id']}_beam", (2.8, 0.35, 0.35), (0, 0, 4.0), post, r, 0.05)
    piv = empty(f"{th['id']}_swing", (0, 0, 3.8), r)
    cone(f"{th['id']}_cup", 0.75, 0.35, 1.1, (0, 0, -0.6), _m(th, 'color', (0.88, 0.68, 0.2), 0.3), 14, piv)


@kind('drum', 1.6)
def drum(th, r):
    cyl(f"{th['id']}_body", 0.8, 1.0, (0, 0, 1.0), _m(th, 'color', (0.8, 0.15, 0.12), 0.5), 16, r)
    cyl(f"{th['id']}_skin", 0.78, 0.06, (0, 0, 1.52), mat('skin', (0.96, 0.9, 0.78), 0.7), 16, r)
    stand = mat('drumstand', (0.45, 0.32, 0.22), 0.8)
    for k in range(3):
        a = k / 3 * 2 * math.pi
        box(f"{th['id']}_leg{k}", (0.12, 0.12, 0.6), (0.6 * math.cos(a), 0.6 * math.sin(a), 0.3), stand, r, 0.02)


@kind('letterbox', 2.0)
def letterbox(th, r):
    box(f"{th['id']}_post", (0.25, 0.25, 1.2), (0, 0, 0.6), mat('lbpost', (0.3, 0.3, 0.32), 0.6), r, 0.04)
    box(f"{th['id']}_box", (0.9, 0.8, 0.9), (0, 0, 1.6), _m(th, 'color', (0.95, 0.8, 0.15), 0.5), r, 0.15)
    box(f"{th['id']}_slot", (0.55, 0.06, 0.08), (0, -0.41, 1.8), mat('eye', (0.05, 0.05, 0.05), 0.4), r, 0.0)


@kind('letter', 0.4)
def letter(th, r):
    box(f"{th['id']}_env", (0.7, 0.04, 0.45), (0, 0, 0.1), _m(th, 'color', (0.98, 0.96, 0.9), 0.7), r, 0.01)
    box(f"{th['id']}_stamp", (0.14, 0.05, 0.16), (0.22, -0.01, 0.2), mat('stamp', (0.85, 0.15, 0.15), 0.6), r, 0.0)


@kind('icecream', 0.9)
def icecream(th, r):
    cone(f"{th['id']}_cone", 0.0, 0.22, 0.6, (0, 0, 0.3), mat('wafer', (0.85, 0.62, 0.35), 0.8), 8, r)
    box(f"{th['id']}_scoop", (0.42, 0.42, 0.38), (0, 0, 0.75), _m(th, 'color', (0.98, 0.7, 0.8), 0.4), r, 0.16)


@kind('book', 0.8)
def book(th, r):
    box(f"{th['id']}_cover", (0.8, 0.22, 1.0), (0, 0, 0.3), _m(th, 'color', (0.2, 0.45, 0.8), 0.6), r, 0.04)
    box(f"{th['id']}_pages", (0.74, 0.18, 0.94), (0.04, -0.01, 0.3), mat('paper', (0.99, 0.98, 0.93), 0.6), r, 0.0)


@kind('camera', 0.6)
def camera(th, r):
    box(f"{th['id']}_body", (0.75, 0.4, 0.5), (0, 0, 0.25), _m(th, 'color', (0.15, 0.15, 0.17), 0.4), r, 0.06)
    cyl(f"{th['id']}_lens", 0.16, 0.3, (0, -0.3, 0.25), mat('lens', (0.35, 0.4, 0.5), 0.2), 12, r, rot=(math.pi / 2, 0, 0))
    box(f"{th['id']}_flash", (0.2, 0.1, 0.12), (0.22, -0.18, 0.55), mat('flash', (0.98, 0.98, 0.95), 0.3), r, 0.02)


@kind('phone', 0.5)
def phone(th, r):
    box(f"{th['id']}_body", (0.38, 0.06, 0.7), (0, 0, 0.3), _m(th, 'color', (0.12, 0.12, 0.14), 0.4), r, 0.04)
    box(f"{th['id']}_screen", (0.32, 0.03, 0.6), (0, -0.03, 0.3), mat('screen', (0.4, 0.75, 0.95), 0.3, emit=1.0), r, 0.0)


@kind('signpost', 3.6)
def signpost(th, r):
    box(f"{th['id']}_post", (0.3, 0.3, 3.6), (0, 0.15, 1.8), mat('postwood', (0.55, 0.4, 0.25), 0.8), r, 0.05)
    box(f"{th['id']}_board", (3.4, 0.2, 1.3), (0, 0, 3.0), _m(th, 'color', (0.98, 0.97, 0.94), 0.6), r, 0.06)
    _label(th, r, (0, -0.14, 3.0), 0.55, 3.1)


@kind('banner', 4.6)
def banner(th, r):
    pole = mat('bannerpole', (0.55, 0.57, 0.6), 0.5)
    for dx in (-3.0, 3.0):
        box(f"{th['id']}_pole{dx}", (0.25, 0.25, 4.6), (dx, 0, 2.3), pole, r, 0.04)
    box(f"{th['id']}_cloth", (5.8, 0.08, 1.3), (0, 0, 3.8), _m(th, 'color', (0.9, 0.2, 0.2), 0.8), r, 0.02)
    _label(th, r, (0, -0.07, 3.8), 0.62, 5.4, default=(0.99, 0.95, 0.75))


@kind('ladder', 4.0)
def ladder(th, r):
    wood = _m(th, 'color', (0.72, 0.55, 0.32), 0.8)
    for dx in (-0.45, 0.45):
        box(f"{th['id']}_rail{dx}", (0.15, 0.15, 4.2), (dx, 0, 2.05), wood, r, 0.02, rot=(math.radians(-10), 0, 0))
    for k in range(7):
        z = 0.4 + k * 0.55
        box(f"{th['id']}_rung{k}", (0.9, 0.1, 0.1), (0, -z * math.tan(math.radians(10)) + 0.36, z), wood, r, 0.0)


@kind('cake', 1.8)
def cake(th, r):
    box(f"{th['id']}_table", (2.0, 1.4, 0.15), (0, 0, 1.0), mat('desk', (0.72, 0.5, 0.3), 0.7), r, 0.04)
    for dx in (-0.8, 0.8):
        box(f"{th['id']}_tleg{dx}", (0.15, 0.15, 1.0), (dx, 0, 0.5), mat('desk', (0.72, 0.5, 0.3), 0.7), r, 0.0)
    cyl(f"{th['id']}_tier1", 0.55, 0.4, (0, 0, 1.28), _m(th, 'color', (0.98, 0.85, 0.9), 0.5), 16, r)
    cyl(f"{th['id']}_tier2", 0.38, 0.3, (0, 0, 1.63), mat('cream', (0.99, 0.97, 0.92), 0.5), 16, r)
    box(f"{th['id']}_candle", (0.06, 0.06, 0.3), (0, 0, 1.93), mat('candle', (0.3, 0.6, 0.95), 0.5), r, 0.0)
    box(f"{th['id']}_flame", (0.08, 0.08, 0.12), (0, 0, 2.14), mat('flame', (1.0, 0.7, 0.2), 0.3, emit=5), r, 0.03)


@kind('basket', 0.9)
def basket(th, r):
    box(f"{th['id']}_body", (0.8, 0.55, 0.45), (0, 0, -0.65), _m(th, 'color', (0.8, 0.62, 0.35), 0.9), r, 0.06)
    box(f"{th['id']}_handle", (0.75, 0.05, 0.05), (0, 0, -0.1), mat('basket', (0.8, 0.62, 0.35), 0.9), r, 0.0)
    for k in range(3):
        box(f"{th['id']}_fruit{k}", (0.22, 0.22, 0.22), ((k - 1) * 0.22, 0, -0.38), mat('orange', (1.0, 0.55, 0.1), 0.6), r, 0.08)


@kind('ball', 0.7)
def ball(th, r):
    box(f"{th['id']}_ball", (0.7, 0.7, 0.7), (0, 0, 0.35), _m(th, 'color', (0.98, 0.98, 0.96), 0.4), r, 0.3)
    box(f"{th['id']}_patch", (0.3, 0.72, 0.3), (0, 0, 0.35), _m(th, 'color2', (0.12, 0.12, 0.14), 0.4), r, 0.1)


@kind('paintcan', 0.8)
def paintcan(th, r):
    cyl(f"{th['id']}_can", 0.35, 0.7, (0, 0, -0.45), mat('tin', (0.75, 0.76, 0.8), 0.3), 14, r)
    cyl(f"{th['id']}_paint", 0.33, 0.04, (0, 0, -0.08), _m(th, 'color', (0.2, 0.6, 0.9), 0.3), 14, r)
    box(f"{th['id']}_label", (0.72, 0.2, 0.3), (0, -0.2, -0.45), _m(th, 'color', (0.2, 0.6, 0.9), 0.3), r, 0.02)


@kind('bottle', 0.9)
def bottle(th, r):
    cyl(f"{th['id']}_body", 0.18, 0.6, (0, 0, 0.3), _m(th, 'color', (0.55, 0.85, 0.95), 0.15), 10, r)
    cone(f"{th['id']}_neck", 0.18, 0.08, 0.2, (0, 0, 0.7), _m(th, 'color', (0.55, 0.85, 0.95), 0.15), 10, r)
    cyl(f"{th['id']}_cap", 0.09, 0.08, (0, 0, 0.84), mat('bcap', (0.2, 0.45, 0.9), 0.4), 10, r)


@kind('door', 4.0)
def door(th, r):
    frame = mat('doorframe', (0.97, 0.97, 0.95), 0.6)
    box(f"{th['id']}_frame", (2.4, 0.3, 3.6), (0, 0.05, 1.8), frame, r, 0.05)
    box(f"{th['id']}_slab", (1.9, 0.35, 3.2), (0, 0, 1.6), _m(th, 'color', (0.25, 0.55, 0.45), 0.6), r, 0.04)
    box(f"{th['id']}_knob", (0.16, 0.12, 0.16), (0.65, -0.22, 1.6), mat('knob', (0.92, 0.75, 0.2), 0.3), r, 0.04)


@kind('watertower', 13.0)
def watertower(th, r):
    leg = mat('towerleg', (0.5, 0.52, 0.56), 0.5)
    for dx in (-1.6, 1.6):
        for dy in (-1.6, 1.6):
            box(f"{th['id']}_leg{dx}{dy}", (0.35, 0.35, 8.0), (dx, dy, 4.0), leg, r, 0.04)
    for z in (2.6, 5.4):
        box(f"{th['id']}_brace{z}", (3.6, 0.15, 0.15), (0, -1.6, z), leg, r, 0.0)
    cyl(f"{th['id']}_tank", 2.6, 3.4, (0, 0, 9.7), _m(th, 'color', (0.55, 0.78, 0.92), 0.5), 20, r)
    cone(f"{th['id']}_roof", 2.9, 0.2, 1.4, (0, 0, 12.1), mat('roof', (0.82, 0.33, 0.2), 0.7), 20, r)
    if th.get('text'):
        _label(th, r, (0, -2.65, 9.7), 0.7, 4.4, default=(0.12, 0.3, 0.55))


@kind('table', 1.4)
def table(th, r):
    c = _m(th, 'color', (0.72, 0.5, 0.3), 0.7)
    box(f"{th['id']}_top", (2.4, 1.4, 0.15), (0, 0, 1.25), c, r, 0.04)
    for dx in (-1.0, 1.0):
        for dy in (-0.55, 0.55):
            box(f"{th['id']}_leg{dx}{dy}", (0.14, 0.14, 1.2), (dx, dy, 0.6), c, r, 0.0)


@kind('pile', 1.4)
def pile(th, r):
    import random
    rr = random.Random(len(th['id']))
    c = _m(th, 'color', (0.6, 0.85, 0.95), 0.3)
    for k in range(14):
        box(f"{th['id']}_p{k}", (0.35, 0.35, 0.65), (rr.uniform(-1, 1), rr.uniform(-0.8, 0.8), 0.2 + (k // 5) * 0.35), c, r, 0.08,
            rot=(rr.uniform(0, 3), rr.uniform(0, 3), 0))


@kind('tv', 1.6)
def tv(th, r):
    box(f"{th['id']}_body", (1.6, 0.8, 1.2), (0, 0, 0.6), _m(th, 'color', (0.3, 0.3, 0.33), 0.5), r, 0.12)
    box(f"{th['id']}_screen", (1.2, 0.1, 0.85), (0, -0.4, 0.62), mat('tvscreen', (0.45, 0.8, 0.95), 0.3, emit=1.5), r, 0.04)


def _label(th, r, loc, size, width, default=(0.85, 0.08, 0.08)):
    body = th.get('text', '')
    if not body:
        return None
    size0 = size
    size = min(size, width / max(1, 0.62 * len(body)))
    o = text(f"{th['id']}_txt", body, loc, size, tuple(th.get('textColor', default)))
    o.parent = r
    o['max_size'] = size0
    o['width'] = width
    return o


def build(th, root_name=None):
    """Make one thing from its brief entry; returns its root empty (front faces -y)."""
    k = th.get('kind')
    if k not in KINDS:
        raise SystemExit(f"[town] thing {th.get('id')}: kind '{k}' không có (có: {', '.join(sorted(KINDS))})")
    r = empty(root_name or f"thing_{th['id']}")
    KINDS[k](th, r)
    s = th.get('scale', 1.0)
    r.scale = (s, s, s)
    return r


def set_text(root, body):
    for c in root.children:
        if c.type == 'FONT':
            c.data.body = body
            c.data.size = min(c.get('max_size', c.data.size), c.get('width', 4) / max(1, 0.62 * len(body)))
            return True
    return False
