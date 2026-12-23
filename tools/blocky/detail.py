"""detail.py — surface and small-part detail for every blocky scene (owner 23/12: "Nâng cả ba loại").

Shared by tools/blocky/kit.py (town, counter, Blink) and tools/roblox/obby_short.py:

  surface(m, kind)     a procedural finish on an existing Principled material: cloth weave and folds,
                       denim twill, hair strands, skin tone, wood grain, roof tiles, leaves, metal,
                       plaster, stone, bag nylon
  multibox(...)        many small boxes in ONE mesh with one light bevel, so detail costs one object
  dress(...)           what a plain R6 figure lacks: shoes with soles, cuffs, belt, collar, buttons,
                       seams, thumbs. Colours come from the figure's own look; nothing covers the face

Rules it keeps:
  - nothing flickers: every pattern is a function of object coordinates and fixed seeds, never of time;
  - nothing turns to moiré: fine patterns fade out with the distance to the camera (Camera Data node);
  - the subject stays the clearest thing: finishes move a colour by a few percent, they do not replace it.
LOOK_DETAIL=0 turns all of it off (the picture as it was before 23/12).
Works on Blender 4.0 (legacy EEVEE, the GitHub runners) and on EEVEE Next builds: only plain shader nodes.
"""
import math
import os
import random

import bpy


def on():
    return int(os.environ.get('LOOK_DETAIL', '1')) != 0


# ---------------------------------------------------------------- shader helpers
class Tree:
    """A few lines of sugar over a material's node tree."""

    def __init__(self, m):
        self.nt = m.node_tree
        self.b = self.nt.nodes['Principled BSDF']
        self._obj = None

    def new(self, kind, **inputs):
        n = self.nt.nodes.new(kind)
        for k, v in inputs.items():
            n.inputs[k.replace('_', ' ')].default_value = v
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    @property
    def obj(self):
        if self._obj is None:
            self._obj = self.new('ShaderNodeTexCoord').outputs['Object']
        return self._obj

    def scaled(self, scale, src=None):
        mp = self.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale
        self.link(src or self.obj, mp.inputs['Vector'])
        return mp.outputs['Vector']

    def noise(self, scale, vec=None, detail=2.0, rough=0.55, distortion=0.0):
        n = self.new('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough, Distortion=distortion)
        self.link(vec or self.obj, n.inputs['Vector'])
        return n.outputs['Fac']

    def math(self, op, a, b=None, clamp=False):
        n = self.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]

    def remap(self, v, a, b, c, d):
        n = self.new('ShaderNodeMapRange')
        for k, x in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)):
            n.inputs[k].default_value = x
        self.link(v, n.inputs['Value'])
        return n.outputs['Result']

    def wave(self, scale, axis='X', vec=None, distortion=0.0, detail=0.0, dscale=1.0):
        n = self.new('ShaderNodeTexWave', Scale=scale, Distortion=distortion, Detail=detail, Detail_Scale=dscale)
        n.wave_type = 'BANDS'
        n.bands_direction = axis
        self.link(vec or self.obj, n.inputs['Vector'])
        return n.outputs['Fac']

    def near(self, full, gone):
        """1 close to the camera, 0 past `gone`: fine patterns leave before they alias."""
        return self.remap(self.new('ShaderNodeCameraData').outputs['View Distance'], full, gone, 1.0, 0.0)

    def fade(self, v, k, mid=0.5):
        """v pulled to `mid` as k goes to 0."""
        d = self.math('SUBTRACT', v, mid)
        return self.math('ADD', self.math('MULTIPLY', d, k), mid)

    def tint(self, fac):
        """Multiply whatever colour the material has (value or linked pattern) by a grey factor."""
        s = self.b.inputs['Base Color']
        mx = self.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0
        if s.links:
            self.link(s.links[0].from_socket, mx.inputs[6])
        else:
            mx.inputs[6].default_value = s.default_value[:]
        self.link(fac, mx.inputs[7])
        self.link(mx.outputs[2], s)

    def bump(self, h, strength, dist):
        s = self.b.inputs['Normal']
        bp = self.new('ShaderNodeBump', Strength=strength, Distance=dist)
        if s.links:
            self.link(s.links[0].from_socket, bp.inputs['Normal'])
        self.link(h, bp.inputs['Height'])
        self.link(bp.outputs['Normal'], s)

    def rough(self, v):
        self.link(v, self.b.inputs['Roughness'])


# ---------------------------------------------------------------- finishes
def _folds(t, amount=0.05):
    """Soft cloth folds, wider than tall: seen from the middle distance too."""
    f = t.noise(1.5, t.scaled((1.0, 1.0, 2.2)), 2.0, 0.5, 0.6)
    t.tint(t.remap(f, 0.3, 0.7, 1.0 - amount * 1.6, 1.0 + amount))
    t.bump(f, 0.35, 0.14)


def cotton(t):
    _folds(t, 0.07)
    k = t.near(9, 26)
    weave = t.math('MULTIPLY', t.math('ADD', t.wave(6.5, 'X'), t.wave(6.5, 'Y')), t.wave(6.5, 'Z'))
    w = t.fade(t.math('MULTIPLY', weave, 0.5), k, 0.25)
    t.tint(t.remap(w, 0.0, 0.7, 0.955, 1.045))
    t.bump(w, 0.16, 0.02)


def denim(t):
    _folds(t, 0.09)
    k = t.near(9, 26)
    tw = t.fade(t.wave(7.0, 'DIAGONAL'), k)
    t.tint(t.remap(tw, 0.0, 1.0, 0.90, 1.10))
    worn = t.noise(0.9, None, 3.0, 0.6)                    # washed patches
    t.tint(t.remap(worn, 0.45, 0.75, 0.97, 1.22))
    t.bump(tw, 0.3, 0.02)


def knit(t):
    _folds(t, 0.05)
    k = t.near(9, 26)
    v = t.fade(t.math('MULTIPLY', t.wave(4.2, 'Y'), t.wave(6.0, 'Z')), k, 0.25)
    t.tint(t.remap(v, 0.0, 1.0, 0.92, 1.12))
    t.bump(v, 0.5, 0.03)


def hair(t):
    st = t.noise(9.0, t.scaled((0.35, 1.0, 0.18)), 2.0, 0.6, 0.4)   # strands front to back and down
    v = t.fade(st, t.near(14, 40))
    t.tint(t.remap(v, 0.3, 0.7, 0.72, 1.55))
    t.bump(v, 0.55, 0.05)
    t.rough(t.remap(v, 0.3, 0.7, 0.72, 0.5))


def skin(t):
    t.tint(t.remap(t.noise(1.1, None, 1.0), 0.3, 0.7, 0.955, 1.035))
    p = t.fade(t.noise(22.0, None, 1.0), t.near(5, 14))
    t.bump(p, 0.06, 0.01)
    t.rough(t.remap(p, 0.3, 0.7, 0.5, 0.64))


def nylon(t):
    """Fine: a bag is also seen from a few centimetres, next to a hero 14 cm tall."""
    _folds(t, 0.05)
    v = t.fade(t.math('MULTIPLY', t.wave(24.0, 'Y'), t.wave(24.0, 'Z')), t.near(2.5, 8), 0.25)
    t.tint(t.remap(v, 0.0, 1.0, 0.95, 1.08))
    t.bump(v, 0.3, 0.015)


def straw(t):
    """Nón lá: rings of leaf and the bamboo ribs showing through."""
    r = t.wave(3.2, 'Z', None, 0.6, 1.0)
    t.tint(t.remap(r, 0.0, 1.0, 0.86, 1.08))
    g = t.noise(9.0, t.scaled((1.0, 1.0, 5.0)), 2.0)
    t.tint(t.remap(g, 0.3, 0.7, 0.92, 1.06))
    t.bump(r, 0.3, 0.03)


def wood(t, axis='X'):
    s = {'X': (0.22, 1.6, 1.6), 'Y': (1.6, 0.22, 1.6), 'Z': (1.6, 1.6, 0.22)}[axis]
    v = t.scaled(s)
    ring = t.noise(1.9, v, 2.5, 0.5, 0.35)
    line = t.math('FRACT', t.math('MULTIPLY', ring, 6.0))
    line = t.math('ABSOLUTE', t.math('SUBTRACT', line, 0.5))
    line = t.fade(line, t.near(14, 45), 0.25)
    t.tint(t.remap(line, 0.0, 0.5, 0.74, 1.16))
    fine = t.noise(14.0, v, 2.0)
    t.tint(t.remap(fine, 0.3, 0.7, 0.92, 1.07))
    t.bump(line, 0.18, 0.03)
    t.rough(t.remap(ring, 0.3, 0.7, 0.42, 0.62))


def bark(t):
    v = t.noise(2.6, t.scaled((1.0, 1.0, 0.2)), 4.0, 0.65, 0.8)
    t.tint(t.remap(v, 0.32, 0.68, 0.62, 1.35))
    t.bump(v, 0.8, 0.25)


def leaves(t):
    """A crown made of leaves, not one green block: cells of light and dark with raised rims."""
    vo = t.new('ShaderNodeTexVoronoi', Scale=2.1)
    t.link(t.obj, vo.inputs['Vector'])
    sep = t.new('ShaderNodeSeparateColor')
    t.link(vo.outputs['Color'], sep.inputs[0])
    k = t.near(30, 110)
    t.tint(t.fade(t.remap(sep.outputs[0], 0.0, 1.0, 0.66, 1.32), k, 1.0))
    t.tint(t.fade(t.remap(vo.outputs['Distance'], 0.0, 0.7, 1.16, 0.7), k, 0.98))
    t.bump(t.math('MULTIPLY', vo.outputs['Distance'], -1.0), 0.7, 0.2)


def grass(t):
    t.tint(t.remap(t.noise(0.09, None, 3.0), 0.35, 0.65, 0.82, 1.16))
    t.tint(t.fade(t.remap(t.noise(3.5, None, 3.0, 0.7), 0.3, 0.7, 0.76, 1.24), t.near(30, 90), 1.0))


def plaster(t):
    """Painted wall: faint patches, rain streaks, and dust that darkens it toward the ground."""
    t.tint(t.remap(t.noise(0.5, None, 3.0, 0.6), 0.32, 0.68, 0.93, 1.03))
    st = t.noise(1.3, t.scaled((1.0, 1.0, 0.10)), 3.0, 0.6)
    t.tint(t.remap(st, 0.42, 0.72, 1.0, 0.92))
    pos = t.new('ShaderNodeNewGeometry').outputs['Position']
    sep = t.new('ShaderNodeSeparateXYZ')
    t.link(pos, sep.inputs[0])
    edge = t.math('ADD', sep.outputs['Z'], t.math('MULTIPLY', t.noise(1.4, None, 2.0), 1.4))
    t.tint(t.remap(edge, 0.7, 2.4, 0.82, 1.0))


def roof(t):
    """Clay tiles: rows down the slope, staggered, each a little different in tone."""
    sep = t.new('ShaderNodeSeparateXYZ')
    t.link(t.obj, sep.inputs[0])
    com = t.new('ShaderNodeCombineXYZ')
    t.link(t.math('ADD', sep.outputs['X'], 0.0), com.inputs[0])
    t.link(t.math('MULTIPLY', sep.outputs['Z'], 1.9), com.inputs[1])
    br = t.new('ShaderNodeTexBrick', Scale=1.0)
    for k, v in (('Color1', (0.80,) * 3), ('Color2', (1.16,) * 3), ('Mortar', (0.42,) * 3)):
        br.inputs[k].default_value = (*v, 1)
    br.inputs['Mortar Size'].default_value = 0.045
    br.inputs['Mortar Smooth'].default_value = 0.6
    br.inputs['Brick Width'].default_value = 0.62
    br.inputs['Row Height'].default_value = 0.62
    t.link(com.outputs[0], br.inputs['Vector'])
    k = t.near(60, 150)
    mx = t.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (0.95, 0.95, 0.95, 1)
    t.link(k, mx.inputs[0])
    t.link(br.outputs['Color'], mx.inputs[7])
    t.tint(mx.outputs[2])
    t.bump(t.math('MULTIPLY', br.outputs['Fac'], -1.0), 0.8, 0.12)


def metal(t):
    v = t.noise(7.0, t.scaled((1.0, 1.0, 0.12)), 3.0, 0.6)
    t.tint(t.remap(v, 0.3, 0.7, 0.84, 1.12))
    t.rough(t.remap(t.noise(2.0, None, 3.0), 0.3, 0.7, 0.24, 0.5))


def stone(t):
    t.tint(t.remap(t.noise(0.8, None, 4.0, 0.65), 0.3, 0.7, 0.78, 1.14))
    g = t.fade(t.noise(11.0, None, 3.0, 0.7), t.near(18, 50))
    t.tint(t.remap(g, 0.3, 0.7, 0.86, 1.12))
    t.bump(g, 0.35, 0.05)


def enamel(t):
    """Painted plastic or metal (stools, buses, tiles): almost flat, with fine wear and uneven gloss."""
    s = t.noise(2.4, None, 4.0, 0.7)
    t.tint(t.remap(s, 0.35, 0.7, 0.95, 1.05))
    t.rough(t.remap(s, 0.3, 0.7, 0.26, 0.5))


def paving(t):
    """Street brick on top of its own pattern: each brick a little worn, stains, dust along the joints, pits."""
    k = t.near(26, 80)
    chip = t.noise(5.0, None, 3.0, 0.7)
    t.tint(t.fade(t.remap(chip, 0.36, 0.60, 0.80, 1.05), k, 0.97))
    t.tint(t.remap(t.noise(0.23, None, 2.0, 0.6), 0.36, 0.62, 0.84, 1.05))              # damp and dusty areas
    t.bump(t.fade(chip, k), 0.35, 0.06)


FINISH = dict(paving=paving, cotton=cotton, denim=denim, knit=knit, hair=hair, skin=skin, nylon=nylon, straw=straw, wood=wood,
              bark=bark, leaves=leaves, grass=grass, plaster=plaster, roof=roof, metal=metal, stone=stone, enamel=enamel)


def surface(m, kind, **kw):
    """Put a finish on material m (made with a Principled BSDF). Returns m."""
    if on() and kind and m.get('finish') is None:
        FINISH[kind](Tree(m), **kw)
        m['finish'] = kind
    return m


_grain = {}


def along_grain(m, size):
    """Wood follows the longest side of its board: a variant of the material per axis."""
    if not on() or m is None or m.get('grain') is None:
        return m
    axis = 'XYZ'[max(range(3), key=lambda i: size[i])]
    if (m.name, axis) not in _grain:
        c = m.copy()
        c.name = f'{m.name}_{axis}'
        surface(c, 'wood', axis=axis)
        _grain[(m.name, axis)] = c
    return _grain[(m.name, axis)]


# ---------------------------------------------------------------- small parts, one mesh
def multibox(name, parts, mats, parent=None, loc=(0, 0, 0), bevel=0.02, rot=(0, 0, 0)):
    """parts: [(size, centre, material index[, (rx, ry, rz) degrees])] joined in one object."""
    from mathutils import Euler, Vector
    v, f, idx = [], [], []
    for p in parts:
        (sx, sy, sz), c, k = p[0], Vector(p[1]), p[2]
        e = Euler([math.radians(a) for a in p[3]]) if len(p) > 3 else None
        n = len(v)
        for x in (-0.5, 0.5):
            for y in (-0.5, 0.5):
                for z in (-0.5, 0.5):
                    q = Vector((x * sx, y * sy, z * sz))
                    if e:
                        q.rotate(e)
                    v.append(tuple(q + c))
        f += [tuple(n + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        idx += [k] * 6
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', idx)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o['detail'] = 1
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new('bevel', 'BEVEL')
        md.width = bevel
        md.segments = 2
        md.limit_method = 'NONE'
    return o


def no_shadow(o, keep=()):
    """Thin set dressing (cables, smoke) must not draw stripes over a face, and parts that hug a limb add
    nothing to its shadow but cost a shadow pass each. keep: materials that other objects use too."""
    if hasattr(o, 'visible_shadow'):
        o.visible_shadow = False
    for m in o.data.materials:
        if m not in keep and hasattr(m, 'shadow_method') and m.shadow_method != 'NONE':
            m.shadow_method = 'NONE'
    return o


def shade(c, k):
    return tuple(max(0.0, min(1.0, x * k)) for x in c[:3])


def luma(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def dress(name, torso, arms, legs, colors, mk, front=True, belt=True, pocket=True, sleeve=0.9, arm_len=1.96,
          shoes=None):
    """Shoes, cuffs, belt, collar, buttons, seams and thumbs on an R6 figure (torso 1x2x2, limbs 1x1x2,
    facing +X). torso / arms / legs are the limb meshes, each with its origin at its own centre.
    colors: shirt, pants, skin as written in the figure's look; mk(name, colour, rough, finish) makes a
    material the way the calling scene does. front=False leaves the chest alone (apron, hoodie, straps)."""
    if not on():
        return []
    shirt, pants, skn = colors['shirt'], colors['pants'], colors['skin']
    dark_s = mk('trim_s', shade(shirt, 0.72), 0.75, None)
    dark_p = mk('trim_p', shade(pants, 0.62 if luma(pants) > 0.16 else 1.9), 0.75, None)
    sh = shoes or ((0.93, 0.92, 0.88) if luma(pants) < 0.42 else (0.30, 0.24, 0.22))
    # soles are dark rubber: with the legs out (sitting, falling) they face the camera and a light sole would
    # be the brightest thing in the frame, in front of the lap and below the face
    shoe, sole, tread = mk('shoe', sh, 0.5, None), mk('sole', (0.17, 0.16, 0.17), 0.85, None), mk('tread', (0.10, 0.095, 0.10), 0.9, None)
    lace = mk('lace', shade(sh, 0.55) if luma(sh) > 0.5 else (0.92, 0.9, 0.86), 0.7, None)
    nail = mk('crease', shade(skn, 0.80), 0.6, None)
    leather, brass = mk('belt', (0.22, 0.13, 0.08), 0.45, None), mk('buckle', (0.86, 0.72, 0.36), 0.28, None)
    out = []
    for s, leg in legs.items():
        y = 1 if s == 'l' else -1
        o = 0.03 * y              # out past the trouser on the outside, short of it on the inside: two shoes, not one block
        P = [((1.14, 1.0, 0.36), (0.04, o, -0.80), 0), ((0.32, 0.88, 0.22), (0.55, o, -0.85), 0),          # upper, toe cap past the leg
             ((0.78, 1.02, 0.10), (0.38, o, -0.955), 1), ((0.44, 1.0, 0.10), (-0.34, o, -0.955), 1),       # sole: forefoot and heel
             ((0.03, 0.34, 0.05), (0.62, 0, -0.665), 2), ((0.03, 0.34, 0.05), (0.62, 0, -0.735), 2),       # laces
             ((1.06, 1.06, 0.09), (0, 0, -0.565), 3),                                                      # trouser hem
             ((0.03, 0.035, 1.5), (0, 0.505, 0.22), 3), ((0.03, 0.035, 1.5), (0, -0.505, 0.22), 3)]        # side seams
        P += [((0.05, 0.66, 0.012), (x, o, -1.006), 4) for x in (-0.40, -0.26, 0.16, 0.30, 0.44, 0.58)]    # tread, tone on tone
        pockets = [((0.36, 0.03, 0.05), (0.18, 0.507 * y, 0.62), 3, (0, 28, 0)), ((0.03, 0.42, 0.04), (-0.505, 0, 0.62), 3),
                  ((0.03, 0.04, 0.42), (-0.505, 0.21, 0.42), 3), ((0.03, 0.04, 0.42), (-0.505, -0.21, 0.42), 3)]
        out.append(multibox(f'{name}_shoe_{s}', P + pockets, [shoe, sole, lace, dark_p, tread], leg, bevel=0.03))
    bot = -arm_len / 2
    for s, arm in arms.items():
        inn = -1 if s == 'l' else 1
        H = [((0.17, 0.20, 0.36), (0.51, 0.30 * inn, bot + 0.42), 0, (0, -8, 10 * inn))]          # thumb
        for k in (-0.24, 0.0, 0.24):
            H += [((0.03, 0.028, 0.36), (0.503, k, bot + 0.20), 1), ((0.03, 0.028, 0.36), (-0.503, k, bot + 0.20), 1)]  # fingers
        H += [((1.075, 1.075, 0.10), (0, 0, arm_len / 2 - sleeve + 0.03), 2)]                # sleeve cuff
        out.append(multibox(f'{name}_hand_{s}', H, [arm.data.materials[0], nail, dark_s], arm, bevel=0.02))
    T = []
    if belt:
        T += [((1.05, 2.05, 0.17), (0, 0, -0.90), 1), ((0.05, 0.34, 0.24), (0.53, 0, -0.90), 2)]
        T += [((1.07, 0.09, 0.22), (0, y, -0.90), 3) for y in (-0.62, 0.62)]                 # loops
    else:
        T += [((1.04, 2.04, 0.08), (0, 0, -0.95), 0)]
    if front:
        T += [((0.05, 0.50, 0.20), (0.525, 0.27, 0.86), 0, (32, 0, 0)), ((0.05, 0.50, 0.20), (0.525, -0.27, 0.86), 0, (-32, 0, 0)),
              ((0.03, 0.20, 1.55), (0.506, 0, -0.04), 0)]                                     # collar, placket
        T += [((0.05, 0.085, 0.085), (0.522, 0, z), 4) for z in (0.52, 0.16, -0.20, -0.56)]   # buttons
        if pocket:
            T += [((0.035, 0.46, 0.42), (0.505, 0.52, 0.22), 0), ((0.05, 0.50, 0.10), (0.512, 0.52, 0.42), 0)]  # chest pocket
    T += [((0.90, 0.03, 0.035), (0, y, 0.10), 0) for y in (1.004, -1.004)]
    T += [((0.03, 1.7, 0.035), (-0.505, 0, 0.52), 0)]                                        # back yoke
    out.append(multibox(f'{name}_trim', T, [dark_s, leather, brass, dark_p, mk('button', (0.96, 0.95, 0.9), 0.4, None)], torso, bevel=0.018))
    for o in out:
        no_shadow(o, keep=[a.data.materials[0] for a in arms.values()])
    return out


# ---------------------------------------------------------------- scattered set pieces
def rocks(name, n, area, z, m, seed, size=(1.0, 4.0), keep_out=None):
    """Broken basalt blocks standing in a plane (one mesh). keep_out(x, y) -> True leaves a spot free."""
    rng = random.Random(seed)
    P = []
    while len(P) < n:
        x, y = rng.uniform(area[0], area[1]), rng.uniform(area[2], area[3])
        s = rng.uniform(*size)
        if keep_out and keep_out(x, y, s):
            continue
        rot = (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 90))
        P.append(((s, s * rng.uniform(0.7, 1.2), s * rng.uniform(0.6, 1.5)), (x, y, z), 0, rot))
        P.append(((s * 0.6, s * 0.55, s * rng.uniform(0.5, 0.9)), (x + s * 0.5, y + s * rng.uniform(-0.4, 0.4), z), 0, (rot[1], rot[0], rot[2] + 30)))
    return multibox(name, P, [m], bevel=0.12)
