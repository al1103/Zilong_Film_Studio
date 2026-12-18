"""props.py — held and worn props plus particle effects for every Blink set (docs/blink.md).

Props are data (shotcraft/blink-props.json), so a chapter can bring a new object without Blender code:
each prop is a list of parts in the local frame of a hand or a head:
  hand frame: the arm hangs along -z, the palm is near z = -2.0, +x points where the arm points
  head frame: +x is the face, +z up, the eyes at about (0.62, +-0.25, 0.7)
  hips frame ("frame": "hips"): +x the chest side, the torso's front face at x 0.5, collar at z 2.0, waist at z 0
An actor in a shot carries one with  "hold": "<prop>"  (right hand) and/or  "wear": "<prop>"  (head, or the
prop's own "frame"). A part may set "alpha" (0..1) to be see-through, e.g. the clear tape over the eyelids.
"upright": [x, y, z] (a hand prop): the prop hangs from that point of the hand frame but stays upright in the
world (turning only with the person), so a balloon on its string floats above the hand whatever the arm does.
"pop": [x, y, z] (in the prop's own frame): where the fx "burst" bursts when the holder (fx "from", else the
hero) carries this prop; from POP_U of the shot on the prop is gone (the balloon popped).
The face decal (tools/blocky/kit.py) is a 1.16 square at x 0.617, centred at z 0.6: the eyes of the stock
faces sit at y +-0.154, z ~0.55-0.75 (wide-eyed "strain" up to 0.78), the brows at z ~0.82-0.87.

Particles: one pool of small blocks re-skinned per shot. "fx" in a shot is a kind name or
{"kind": ..., "from": actor id}. Motions: stream (from an actor to the hero), fall (from above, around the
hero), burst (out from the hero's head or the "from" actor), rise (up from the hero's hand), pop (a quick
flat ring of small pieces from POP_U of the shot, then they drop and shrink away: fx "burst", a balloon popping;
centred on the held prop's "pop" point, else above the "from" actor's head, else above the hero's).
"papers" is a burst of flat off-white sheets (with a paper rustle in audio.py); "feathers" stays grey and
brings the pigeons' wing flaps.
"""
import json
import math
import os

import bpy
from mathutils import Euler, Matrix, Vector

from kit import box, cone, cyl, empty, mat, smooth, text  # noqa: F401  (kit is on sys.path, see kitchen.py)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
PROPS = json.load(open(os.path.join(ROOT, 'shotcraft', 'blink-props.json')))
OFF = (0, 0, -50)
POP_U = 0.2   # fx "burst": the moment (share of the shot) the held balloon pops

FX = {   # colour, roughness, emission, size, motion, bevel (0.5 on a unit block reads as a ball)
    'dust':     ((0.95, 0.85, 0.6), 0.9, 0.4, 0.22, 'stream', 0.2),
    'pepper':   ((0.22, 0.18, 0.15), 0.9, 0.0, 0.1, 'stream', 0.1),
    'bubbles':  ((0.75, 0.92, 1.0), 0.05, 0.6, 0.32, 'stream', 0.5),
    'chalk':    ((0.97, 0.97, 0.95), 0.9, 0.3, 0.16, 'burst', 0.2),
    'smoke':    ((0.85, 0.85, 0.9), 0.9, 0.2, 0.5, 'burst', 0.5),
    'popcorn':  ((1.0, 0.95, 0.78), 0.8, 0.2, 0.22, 'burst', 0.45),
    'feathers': ((0.62, 0.64, 0.7), 0.8, 0.0, 0.25, 'burst', 0.05),
    'steam':    ((1.0, 1.0, 1.0), 0.9, 0.5, 0.3, 'rise', 0.5),
    'leaves':   ((0.95, 0.55, 0.15), 0.7, 0.1, 0.3, 'fall', 0.05),
    'snow':     ((1.0, 1.0, 1.0), 0.6, 0.8, 0.12, 'fall', 0.5),
    'sparkle':  ((1.0, 0.9, 0.35), 0.4, 3.0, 0.14, 'burst', 0.05),
    'papers':   ((0.96, 0.95, 0.9), 0.85, 0.15, 0.42, 'burst', 0.05),
    'burst':    ((0.95, 0.15, 0.15), 0.35, 0.3, 0.22, 'pop', 0.05),
}
FLAT = {'leaves': (1, 0.25, 1), 'feathers': (1, 0.25, 1), 'papers': (1.3, 0.05, 1), 'burst': (1, 0.3, 0.7)}
LEAF2 = (0.45, 0.72, 0.25)


def _part(name, p, parent):
    col = tuple(p.get('color', (0.8, 0.8, 0.8)))
    m = mat(f'prop_{name}', col, p.get('rough', 0.5), emit=p.get('emit', 0.0),
            emit_color=tuple(p['emitColor']) if p.get('emitColor') else None)
    if p.get('alpha') is not None:   # see-through part (clear tape over the eyelids): alpha blend, no shadow
        m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = p['alpha']
        m.blend_method = 'BLEND'
        m.shadow_method = 'NONE'
        m.show_transparent_back = False
    rot = tuple(math.radians(r) for r in p.get('rot', (0, 0, 0)))
    at = tuple(p.get('at', (0, 0, 0)))
    s = p.get('shape', 'box')
    if s == 'box':
        o = box(name, tuple(p['size']), at, m, parent, p.get('bevel', 0.04), rot)
    elif s == 'cyl':
        o = cyl(name, p['r'], p['depth'], at, m, p.get('verts', 16), parent, rot)
    elif s == 'cone':
        o = cone(name, p['r1'], p.get('r2', 0.0), p['depth'], at, m, p.get('verts', 12), parent, rot)
    elif s == 'ball':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=p['r'], location=at, segments=16, ring_count=8)
        o = bpy.context.active_object
        o.name = name
        o.data.materials.append(m)
        bpy.ops.object.shade_smooth()
        o.parent = parent
        o.rotation_euler = rot
    elif s == 'text':
        o = text(name, p['body'], at, p.get('size', 0.3), col, rot=rot or (math.pi / 2, 0, 0), extrude=0.01, emit=p.get('emit', 0.0))
        o.parent = parent
    else:
        raise ValueError(f'prop part shape "{s}"')
    if p.get('scale'):
        o.scale = tuple(p['scale'])
    return o


class Props:
    """Every prop in blink-props.json, built once off stage; two copies so two actors can hold the same kind."""

    def __init__(self):
        self.roots = {}
        for name, spec in PROPS['props'].items():
            for copy in (0, 1):
                root = empty(f'prop_{name}_{copy}')
                for i, p in enumerate(spec['parts']):
                    _part(f'prop_{name}_{copy}_{i}', p, root)
                root.location = OFF
                self.roots[(name, copy)] = root
        self.used = set()

    def reset(self):
        for r in self.roots.values():
            r.matrix_world = Matrix.Translation(OFF)
        self.used = set()

    def attach(self, name, P, where):
        if name not in PROPS['props']:
            raise KeyError(f'prop "{name}" is not in blink-props.json')
        copy = 0 if (name, 0) not in self.used else 1
        self.used.add((name, copy))
        root = self.roots[(name, copy)]
        bpy.context.view_layer.update()
        spec = PROPS['props'][name]
        frame = spec.get('frame', 'head' if where == 'wear' else 'hand')
        if frame == 'hips':
            root.matrix_world = P.hips.matrix_world.copy()
        elif frame == 'head':
            root.matrix_world = P.neck.matrix_world.copy()
        else:
            root.matrix_world = P.arm['r'].matrix_world.copy()
        if spec.get('upright') and frame == 'hand':   # hangs from the hand, stays upright (balloon on a string)
            M = root.matrix_world
            at = M @ Vector(spec['upright'])
            yaw = P.root.matrix_world.to_euler('XYZ').z
            sc = M.to_scale()[0]
            root.matrix_world = Matrix.Translation(at) @ Euler((0, 0, yaw)).to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
        return root

    def pop_point(self, spec, held, hero, u):
        """fx "burst": the world point where it bursts, from the "pop" point of the prop its holder carries
        (fx "from", else the hero); from POP_U on that prop is taken off stage. held: actor id -> (prop, root)."""
        kind = spec.get('kind') if isinstance(spec, dict) else spec
        if kind != 'burst':
            return None
        who = (spec.get('from') if isinstance(spec, dict) else None) or hero
        name, root = held.get(who, (None, None))
        pop = PROPS['props'].get(name, {}).get('pop')
        if root is None or pop is None:
            return None
        at = root.matrix_world @ Vector(pop)
        if u >= POP_U:
            root.matrix_world = Matrix.Translation(OFF)
        return at


class Particles:
    def __init__(self, n=30):
        self.mats = {}
        for k, (col, rough, emit, *_rest) in FX.items():
            self.mats[k] = mat(f'fx_{k}', col, rough, emit=emit, emit_color=col if emit else None)
        self.mats['leaves2'] = mat('fx_leaves2', LEAF2, 0.7, emit=0.1, emit_color=LEAF2)
        self.objs = {}
        for bev in sorted({v[5] for v in FX.values()}):
            self.objs[bev] = [box(f'fx_{bev}_{j}', (1, 1, 1), OFF, self.mats['dust'], bevel=bev) for j in range(n)]

    def off(self):
        for objs in self.objs.values():
            for o in objs:
                o.location = OFF

    def run(self, spec, u, t, actors, hero, at=None):
        """Place the pool for one frame. spec: kind string or {kind, from}. actors: id -> [base, scale, head, ...].
        at: where a "pop" motion bursts (Props.pop_point), else above the source's head."""
        self.off()
        if not spec or spec in ('flash', 'confetti', 'dust'):  # string 'dust' = chapter 1's own dust code in kitchen.py
            return
        if isinstance(spec, str):
            spec = {'kind': spec, 'from': 'pip' if spec in ('dust',) else None}
        kind = spec['kind']
        src_id = spec.get('from')
        if kind not in FX or (hero not in actors and src_id not in actors):
            return
        col, rough, emit, size, motion, bev = FX[kind]
        objs = self.objs[bev]
        src = actors[src_id][2] if src_id in actors else None
        who = hero if hero in actors else src_id   # no hero in the shot: the "from" actor stands in for him
        H = actors[who][2]
        S = actors[who][1]
        n = len(objs)
        for j, o in enumerate(objs):
            o.active_material = self.mats['leaves2'] if kind == 'leaves' and j % 3 == 0 else self.mats[kind]
            h1, h2, h3 = math.sin(j * 2.1), math.cos(j * 1.7), math.sin(j * 3.3)
            jit = 0.6 + 0.4 * ((j * 7) % 5) / 5
            if motion == 'stream':
                if src is None:
                    continue
                f = min(1.0, max(0.0, (u - 0.25 - 0.012 * j) / 0.6))
                if f <= 0:
                    continue
                p = src.lerp(H, f) + Vector((0.4 * h1, 0.3 * h2, 0.35 * h3)) * (0.5 + f * 2) * max(0.6, S)
                sz = size * (0.6 + 0.6 * f) * jit
            elif motion == 'fall':
                ph = (u * 0.9 + j / n) % 1.0
                rr = (1.2 + 2.8 * ((j * 13) % 7) / 7) * max(0.7, S)
                ang = j * 2.39996
                p = H + Vector((rr * math.cos(ang) + 0.5 * math.sin(t * 2 + j), rr * math.sin(ang) * 0.6 - 0.8, 3.2 * S - ph * 6.5 * S))
                sz = size * jit
                o.rotation_euler = (t * 2 + j, t * 1.3 + j * 0.5, j)
            elif motion == 'burst':
                c = src if src is not None else H
                f = smooth(min(1.0, max(0.0, (u - 0.2) / 0.55)))
                if f <= 0:
                    continue
                ang = j * 2.39996
                up = 0.3 + 0.7 * ((j * 5) % 7) / 7
                r = (0.4 + 3.0 * f) * max(0.7, S) * jit
                p = c + Vector((r * math.cos(ang), r * math.sin(ang) * 0.7 - 0.4, r * up * 0.8 - f * f * 1.2 * (j % 2)))
                sz = size * (1.0 + (1.5 if kind == 'smoke' else 0.3) * f) * jit * (1.0 - 0.6 * max(0.0, f - 0.7) / 0.3)
                o.rotation_euler = (j + t * 4, j * 0.7, j * 1.3 + t * 3)
            elif motion == 'pop':   # a quick flat ring of pieces, then they drop and shrink away
                c = at if at is not None else (src if src is not None else H) + Vector((0, 0, 1.2 * S))
                f = (u - POP_U) / 0.12
                if f <= 0:
                    continue
                g = smooth(min(1.0, f))
                ang = j * 2 * math.pi / n + 0.3 * h3
                r = (0.2 + 1.4 * g) * max(0.7, S) * jit
                fall = max(0.0, f - 1.0) * 0.12
                p = c + Vector((r * math.cos(ang), -0.25 * abs(h2) - 0.2, r * math.sin(ang) * 0.85 - 6.0 * fall * fall * S))
                sz = size * jit * max(0.0, 1.0 - max(0.0, f - 2.0) / 3.0)
                o.rotation_euler = (j + t * 6, j * 0.9, ang)
            else:   # rise
                ph = (u * 1.4 + j / n) % 1.0
                c = H + Vector((0.9 * S, -0.6, -1.2 * S))
                p = c + Vector((0.25 * math.sin(t * 3 + j), 0.15 * h2, ph * 2.4 * S))
                sz = size * (0.4 + ph) * (1 - ph) * 2 * jit
            o.location = p
            sz = max(1e-4, sz)
            fl = FLAT.get(kind, (1, 1, 1))
            o.scale = (sz * fl[0], sz * fl[1], sz * fl[2])
