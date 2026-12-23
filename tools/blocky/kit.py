"""kit.py — the shared blocky asset library for code-built Roblox-style stories (Blender).

Used by tools/town/town.py ("Ở thị trấn này") and tools/counter/counter.py (truyện có bộ đếm):
materials, box meshes, the R6-style Person with its identifying items, face decals swapped per
expression (tools/blocky/faces.py), the action poses, the colour grade and the camera aim.
Everything is a pure function of time so any frame renders alone. Nothing here comes from Roblox
or another channel.
"""
import math
import os

import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import detail as DT  # noqa: E402  surfaces and small parts shared by every blocky scene
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
FONT = os.path.join(ROOT, 'tools', 'comic-history', 'fonts', 'Inter-Black.otf')
EXPRESSIONS = ['calm', 'happy', 'shock', 'scared', 'angry', 'sad', 'sleepy', 'cry', 'sly', 'blush', 'sweat']
SEAT = 1.15            # default seat height (a plastic stool)

def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- materials and meshes
_mats = {}
# Which finish (tools/blocky/detail.py) a material gets, by its name. A name that is not here stays the
# clean toy plastic it was: screens, paper, signs, lamps, faces and everything a viewer has to read.
FINISHES = {
    'cotton': ('shirt', 'hood', 'apron', 'dress', 'ins_shirt'), 'denim': ('pants',), 'hair': ('hair',), 'skin': ('skin',),
    'nylon': ('backpack', 'raincoat', 'bag', 'bagflap', 'cap'), 'straw': ('nonla',), 'knit': ('scarf',),
    'wood': ('wood', 'wood_d', 'door', 'desk', 'counter', 'crate', 'floorwood', 'yard_wood', 'yard_wood_d', 'umbpole', 'kitestick'),
    'bark': ('bark', 'yard_bark'), 'leaves': ('leaf1', 'leaf2', 'leaf3', 'yard_leaf1', 'yard_leaf2', 'yard_leaf3', 'plant'),
    'grass': ('grass', 'hill1', 'hill2', 'dirt', 'yard_grass', 'yard_grass2', 'yard_grass_far', 'yard_hill0', 'yard_hill1'),
    'plaster': ('wall', 'school', 'gate', 'boardwall', 'plinth'), 'roof': ('roof', 'yard_roof'),
    'metal': ('pole', 'pot', 'iron', 'chain', 'steel'), 'stone': ('stone', 'yard_stone', 'step', 'terracotta'),
    'enamel': ('stoolred', 'stoolblue', 'bus', 'cart', 'cabinet', 'horn', 'rail', 'frame', 'trim'),
}
FINISH_OF = {n: k for k, names in FINISHES.items() for n in names}


def finish_of(name):
    return FINISH_OF.get(name) or ('plaster' if name.startswith('wall(') else None)


def lin(c):
    """Palettes are written as screen (sRGB) colours; Blender wants linear ones. Without this the skin
    tones render pale and turn grey in the shade (reviewer 18/12: 'mặt xám')."""
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def flag(name, default=1):
    """Experiment/rollback switch: LOOK_RT=0, LOOK_MAT=0, LOOK_DOF=0, LOOK_GRAIN=0, LOOK_DETAIL=0 turn a pass off."""
    return int(os.environ.get(name, str(default))) != 0


def mat(name, color, rough=0.55, emit=0.0, emit_color=None, metal=0.0, spec=None, plain=False):
    key = (name, tuple(round(c, 3) for c in color), rough, emit, metal, spec, plain)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1)
    b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.25 if spec is None else spec
    if 'Metallic' in b.inputs and metal:
        b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit_color or color), 1)
        b.inputs['Emission Strength'].default_value = emit
    elif not plain and rough >= 0.8 and flag('LOOK_MAT'):
        # big matte surfaces (plaster walls, grass, ceilings) are never one flat constant: a soft
        # procedural noise wobbles roughness and nudges the normal, so sunlight rolls over a stucco
        # grain instead of a flat colour. Toys and clothes stay clean (and cheap to shade).
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 4.2
        nz.inputs['Detail'].default_value = 2.0
        nz.inputs['Roughness'].default_value = 0.6
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.32
        mr.inputs['From Max'].default_value = 0.68
        mr.inputs['To Min'].default_value = max(0.04, rough - 0.10)
        mr.inputs['To Max'].default_value = min(1.0, rough + 0.10)
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = 0.28
        bp.inputs['Distance'].default_value = 0.035
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    kind = None if emit or plain else finish_of(name)
    if kind == 'wood':
        m['grain'] = 1          # the grain runs along each board: box() picks the variant (DT.along_grain)
    else:
        DT.surface(m, kind)
    _mats[key] = m
    return m


def brick_mat(name, c1, c2, mortar, scale=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = (*lin(c1), 1)
    br.inputs['Color2'].default_value = (*lin(c2), 1)
    br.inputs['Mortar'].default_value = (*lin(mortar), 1)
    br.inputs['Scale'].default_value = scale
    br.inputs['Mortar Size'].default_value = 0.025
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    if flag('LOOK_MAT'):
        # the mortar joints are a real groove: bump from the brick mask + dusty roughness variation
        inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        nt.links.new(br.outputs['Fac'], inv.inputs[1])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = 1.0
        bp.inputs['Distance'].default_value = 0.10
        nt.links.new(inv.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        # aged bricks: large-scale damp/dust mottling multiplied over the brick colours
        nz2 = nt.nodes.new('ShaderNodeTexNoise')
        nz2.inputs['Scale'].default_value = 0.55
        nz2.inputs['Detail'].default_value = 2.0
        nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
        mr2 = nt.nodes.new('ShaderNodeMapRange')
        mr2.inputs['From Min'].default_value = 0.35
        mr2.inputs['From Max'].default_value = 0.65
        mr2.inputs['To Min'].default_value = 0.80
        mr2.inputs['To Max'].default_value = 1.04
        nt.links.new(nz2.outputs['Fac'], mr2.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0
        nt.links.new(br.outputs['Color'], mx.inputs[6])
        nt.links.new(mr2.outputs['Result'], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 2.2
        nz.inputs['Detail'].default_value = 4.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.3
        mr.inputs['From Max'].default_value = 0.7
        mr.inputs['To Min'].default_value = 0.66
        mr.inputs['To Max'].default_value = 0.94
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m


def stripe_mat(name, c1, c2, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    # soft band edges: hard CONSTANT bands shimmer into moiré on far or tilted faces (awnings, umbrellas)
    ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*lin(c1), 1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (*lin(c2), 1)
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    nt.links.new(w.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return DT.surface(m, 'cotton')


def box(name, size, loc=(0, 0, 0), material=None, parent=None, bevel=0.1, rot=(0, 0, 0)):
    sx, sy, sz = (s / 2 for s in size)
    me = bpy.data.meshes.new(name)
    v = [(x * sx, y * sy, z * sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if bevel:
        mod = o.modifiers.new('bevel', 'BEVEL')
        mod.width = min(bevel, min(size) * 0.45)
        mod.segments = 2
        mod.limit_method = 'NONE'
    for p in me.polygons:
        p.use_smooth = False
    if material:
        me.materials.append(DT.along_grain(material, size))
    if parent:
        o.parent = parent
    return o


def prism(name, w, d, h, loc, material, parent=None, rot=(0, 0, 0)):
    """A gabled roof: ridge along x."""
    me = bpy.data.meshes.new(name)
    x, y = w / 2, d / 2
    v = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, 0, h), (x, 0, h)]
    f = [(0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)]
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    me.materials.append(material)
    if parent:
        o.parent = parent
    return o


def cone(name, r1, r2, depth, loc, material, verts=12, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(material)
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    return o


def cyl(name, r, depth, loc, material, verts=16, parent=None, rot=(0, 0, 0)):
    return cone(name, r, r, depth, loc, material, verts, parent, rot)


def ring(name, radius, minor, z, material, flat=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=minor, major_segments=96, minor_segments=6, location=(0, 0, z))
    o = bpy.context.active_object
    o.name = name
    o.scale = (1, 1, flat)
    o.data.materials.append(material)
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


def text(name, body, loc, size, color, rot=(math.pi / 2, 0, 0), extrude=0.04, emit=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    cu.materials.append(mat(name + '_m', color, 0.5, emit=emit))
    return o


def set_hidden(o, hidden):
    o.hide_render = hidden
    for c in o.children:
        set_hidden(c, hidden)


# ---------------------------------------------------------------- people
_face_mats = {}


def face_mat(faces_dir, expr):
    if expr not in _face_mats:
        m = bpy.data.materials.new('face_' + expr)
        m.use_nodes = True
        if hasattr(m, 'blend_method'):
            m.blend_method = 'CLIP'
        if hasattr(m, 'shadow_method'):   # EEVEE Next (Blender 4.2+) dropped shadow_method; see face_plane below
            m.shadow_method = 'NONE'
        nt = m.node_tree
        b = nt.nodes['Principled BSDF']
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(os.path.join(faces_dir, f'{expr}.png'))
        tex.extension = 'CLIP'
        b.inputs['Roughness'].default_value = 0.5
        nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
        nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha'])
        _face_mats[expr] = m
    return _face_mats[expr]


class Person:
    """R6 layout facing +X: legs 1x1x2, torso 1x2x2, arms 1x1x2, head ~1.2 cube. Root at the feet."""

    def __init__(self, name, look, faces_dir):
        c = look['colors']
        self.name = name
        self.base = look.get('scale', 0.85 if look.get('kid') else 1.0)
        self.scale = self.base
        skin = mat('skin', tuple(c['skin']), 0.6)
        if 'shirt2' in c:  # striped shirt (two fixed colours)
            shirt = stripe_mat(f'{name}_stripes', tuple(c['shirt']), tuple(c['shirt2']), 7.0)
        else:
            shirt = mat('shirt', tuple(c['shirt']), 0.7)
        pants = mat('pants', tuple(c['pants']), 0.75)
        hair = mat('hair', tuple(c.get('hair', (0.1, 0.08, 0.06))), 0.7)
        self.root = empty(f'{name}_root')
        self.hips = empty(f'{name}_hips', (0, 0, 2.0), self.root)
        self.torso = box(f'{name}_torso', (1.0, 2.0, 2.0), (0, 0, 1.0), shirt, self.hips, 0.12)
        self.neck = empty(f'{name}_neck', (0, 0, 2.0), self.hips)
        self.head = box(f'{name}_head', (1.2, 1.25, 1.2), (0, 0, 0.62), skin, self.neck, 0.28)
        me = bpy.data.meshes.new(f'{name}_face')
        me.from_pydata([(0, -0.58, -0.58), (0, 0.58, -0.58), (0, 0.58, 0.58), (0, -0.58, 0.58)], [], [(0, 1, 2, 3)])
        me.uv_layers.new()
        for i, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
            me.uv_layers[0].data[i].uv = uv
        me.materials.append(face_mat(faces_dir, 'calm'))
        self.face_plane = bpy.data.objects.new(f'{name}_face', me)
        bpy.context.collection.objects.link(self.face_plane)
        self.face_plane.parent = self.neck
        self.face_plane.location = (0.617, 0, 0.6)
        if hasattr(self.face_plane, 'visible_shadow'):
            self.face_plane.visible_shadow = False  # the face card never casts a shadow (EEVEE Next replaced shadow_method)
        self.faces_dir = faces_dir
        self.arm, self.leg = {}, {}
        # a wrapped gift held in front of the chest, shown with pose(gift=True) (arms in the 'carry' pose)
        self.gift = box(f'{name}_gift', (1.1, 1.9, 1.0), (1.5, 0, 0.95), mat('gift', (0.85, 0.18, 0.2), 0.5), self.hips, 0.06)
        ribbon = mat('ribbon', (1.0, 0.85, 0.2), 0.4)
        box(f'{name}_giftrib1', (1.14, 0.22, 1.04), (0, 0, 0), ribbon, self.gift, 0.02)
        box(f'{name}_giftrib2', (0.22, 1.94, 1.04), (0, 0, 0), ribbon, self.gift, 0.02)
        self.gift_on = False
        self.on = False
        for side, y in (('l', 1.5), ('r', -1.5)):
            sh = empty(f'{name}_sh_{side}', (0, y, 1.75), self.hips)
            box(f'{name}_arm_{side}', (1.0, 1.0, 1.96), (0, 0, -0.77), skin, sh, 0.12)  # top sits under the sleeve top: coplanar tops z-fought into a skin grid
            box(f'{name}_sleeve_{side}', (1.04, 1.04, 0.9), (0, 0, -0.2), shirt, sh, 0.1)
            self.arm[side] = sh
            hp = empty(f'{name}_hip_{side}', (0, y / 3, 0), self.hips)
            box(f'{name}_leg_{side}', (1.0, 1.0, 2.0), (0, 0, -1.0), pants, hp, 0.1)
            self.leg[side] = hp
        for item in look.get('wear', []):
            self.wear(item, look, hair)
        # shoes, cuffs, collar, seams, thumbs (tools/blocky/detail.py); what someone wears over the
        # shirt hides the parts under it
        over = set(look.get('wear', []))
        parts = {o.name.split('.')[0]: o for g in (self.torso, *self.arm.values(), *self.leg.values()) for o in (g, *g.children)}
        DT.dress(name, self.torso, {s: parts[f'{name}_arm_{s}'] for s in 'lr'}, {s: parts[f'{name}_leg_{s}'] for s in 'lr'}, c,
                 lambda n, col, rough, _: mat(n, col, rough, metal=0.8 if n == 'buckle' else 0.0),
                 front=not over & {'apron', 'hoodie', 'raincoat', 'dress'}, belt=not over & {'apron', 'hoodie', 'raincoat', 'dress'},
                 pocket=not over & {'backpack'})

    # --- what makes each one readable in one frame
    def wear(self, item, look, hair):
        n, hd, t = self.name, self.neck, self.torso
        col = tuple(look['colors'].get('item', (1, 1, 1)))
        if item == 'hair':
            box(f'{n}_hair', (1.28, 1.33, 0.42), (-0.04, 0, 1.18), hair, hd, 0.16)
            box(f'{n}_hairback', (0.3, 1.33, 0.9), (-0.52, 0, 0.85), hair, hd, 0.1)
        elif item == 'longhair':
            box(f'{n}_hair', (1.28, 1.33, 0.4), (-0.04, 0, 1.18), hair, hd, 0.16)
            box(f'{n}_hairback', (0.35, 1.35, 1.9), (-0.55, 0, 0.45), hair, hd, 0.12)
        elif item == 'bun':
            box(f'{n}_hair', (1.28, 1.33, 0.36), (-0.04, 0, 1.18), hair, hd, 0.16)
            box(f'{n}_bun', (0.6, 0.6, 0.55), (-0.45, 0, 1.4), hair, hd, 0.25)
        elif item in ('greyhair', 'greyhair-f'):  # -f: same short grey hair, no moustache (old women)
            box(f'{n}_hair', (1.26, 1.33, 0.3), (-0.06, 0, 1.15), hair, hd, 0.12)
            box(f'{n}_hairside', (0.9, 1.34, 0.45), (-0.2, 0, 0.88), hair, hd, 0.1)
            if item == 'greyhair':
                box(f'{n}_mustache', (0.08, 0.62, 0.16), (0.64, 0, 0.36), hair, hd, 0.04)
        elif item == 'backpack':
            bag = mat('backpack', col, 0.65)
            box(f'{n}_bag', (0.95, 1.75, 2.15), (-0.98, 0, 0.25), bag, t, 0.22)
            box(f'{n}_bagtop', (0.5, 0.7, 0.25), (-0.98, 0, 1.38), mat('bagdark', (0.6, 0.25, 0.05)), t, 0.08)
            box(f'{n}_star', (0.06, 0.6, 0.6), (-1.47, 0, 0.35), mat('star', (1.0, 0.92, 0.2), 0.4), t, 0.05, rot=(math.radians(45), 0, 0))
            for y in (0.55, -0.55):
                box(f'{n}_strap{y}', (0.08, 0.28, 1.9), (0.52, y, 0.1), mat('bagdark', (0.6, 0.25, 0.05)), t, 0.03)
        elif item == 'raincoat':
            coat = mat('raincoat', col, 0.35)
            box(f'{n}_hood', (1.3, 1.42, 1.34), (-0.16, 0, 0.7), coat, hd, 0.3)
            box(f'{n}_hem', (1.12, 2.1, 0.7), (0, 0, -0.2), coat, t, 0.12)
            for side in ('l', 'r'):
                box(f'{n}_coatsleeve_{side}', (1.08, 1.08, 1.7), (0, 0, -0.55), coat, self.arm[side], 0.12)
        elif item == 'megaphone':
            white = mat('megaphone', (0.95, 0.95, 0.93), 0.4)
            red = mat('megared', col, 0.4)
            hand = empty(f'{n}_hand_r', (0, 0, -1.85), self.arm['r'])
            cone(f'{n}_mega', 0.62, 0.22, 1.3, (0, 0, -0.65), white, 14, hand, (math.pi, 0, 0))
            cyl(f'{n}_megaring', 0.66, 0.12, (0, 0, -1.25), red, 14, hand, (math.pi, 0, 0))
            box(f'{n}_megagrip', (0.3, 0.3, 0.5), (0, 0, 0.15), red, hand, 0.06)
        elif item == 'nonla':
            straw = mat('nonla', col, 0.7)
            cone(f'{n}_nonla', 1.75, 0.04, 0.95, (0, 0, 1.55), straw, 16, hd)
            cyl(f'{n}_nonlaband', 1.0, 0.08, (0, 0, 1.2), mat('band', (0.8, 0.2, 0.3)), 16, hd)
        elif item == 'apron':
            box(f'{n}_apron', (0.08, 1.6, 2.6), (0.54, 0, -0.3), mat('apron', (0.97, 0.97, 0.95), 0.6), t, 0.04)
            box(f'{n}_cookcap', (1.0, 1.1, 0.6), (0, 0, 1.45), mat('apron', (0.97, 0.97, 0.95), 0.6), hd, 0.2)
        elif item == 'bangs':
            box(f'{n}_hair', (1.28, 1.33, 0.42), (-0.04, 0, 1.18), hair, hd, 0.16)
            box(f'{n}_hairback', (0.3, 1.33, 0.9), (-0.52, 0, 0.85), hair, hd, 0.1)
            box(f'{n}_fringe', (0.16, 1.3, 0.34), (0.58, 0, 1.02), hair, hd, 0.05)
        elif item == 'hoodie':
            hood = mat('hood', tuple(look['colors']['shirt']), 0.75)
            box(f'{n}_hood', (0.5, 1.5, 0.75), (-0.6, 0, 0.75), hood, t, 0.2)
            box(f'{n}_chest_star', (0.06, 0.62, 0.62), (0.52, 0, 0.2), mat('star', col, 0.4), t, 0.05,
                rot=(math.radians(45), 0, 0))
            box(f'{n}_pocket', (0.06, 1.3, 0.45), (0.52, 0, -0.6), hood, t, 0.05)
        elif item == 'meter':
            # wrist height meter on the LEFT arm: band + glowing screen (the in-story counter)
            box(f'{n}_band', (1.1, 1.1, 0.34), (0, 0, -1.4), mat('band', (0.12, 0.12, 0.14), 0.4), self.arm['l'], 0.08)
            box(f'{n}_screen', (0.08, 0.7, 0.3), (0.57, 0, -1.4),
                mat('screen', (0.2, 1.0, 0.45), 0.3, emit=2.5, emit_color=(0.2, 1.0, 0.45)), self.arm['l'], 0.02)
        elif item == 'glasses':  # square black frames, open lenses (blocky, eyes stay readable)
            frame = mat('frames', (0.08, 0.08, 0.1), 0.3)
            for y in (0.28, -0.28):
                for dz, w, h in ((0.2, 0.46, 0.06), (-0.2, 0.46, 0.06)):
                    box(f'{n}_gl{y}{dz}', (0.05, w, h), (0.64, y, 0.6 + dz), frame, hd, 0.01)
                for dy in (0.2, -0.2):
                    box(f'{n}_gl{y}{dy}v', (0.05, 0.06, 0.46), (0.64, y + dy, 0.6), frame, hd, 0.01)
            box(f'{n}_bridge', (0.05, 0.16, 0.05), (0.64, 0, 0.66), frame, hd, 0.01)
        elif item == 'tuft':
            box(f'{n}_hair', (1.28, 1.33, 0.36), (-0.04, 0, 1.18), hair, hd, 0.16)
            box(f'{n}_tuft', (0.5, 0.5, 0.55), (0, 0, 1.55), hair, hd, 0.22, rot=(0, math.radians(-15), 0))
            bow = mat('bow', col, 0.45)
            for y in (0.28, -0.28):
                box(f'{n}_bow{y}', (0.2, 0.38, 0.3), (0, y, 1.42), bow, hd, 0.08, rot=(math.radians(25 if y > 0 else -25), 0, 0))
        elif item == 'dress':
            box(f'{n}_skirt', (1.45, 2.4, 0.9), (0, 0, -0.9), mat('dress', tuple(look['colors']['shirt']), 0.7), t, 0.15)
        elif item == 'cap':
            capm = mat('cap', col, 0.5)
            box(f'{n}_cap', (1.3, 1.35, 0.4), (0, 0, 1.18), capm, hd, 0.14)
            box(f'{n}_brim', (0.7, 1.2, 0.12), (0.72, 0, 1.02), capm, hd, 0.05)

    def face(self, expr):
        expr = expr if expr in EXPRESSIONS else 'calm'
        self.face_plane.data.materials[0] = face_mat(self.faces_dir, expr)

    def show(self, on):
        self.on = on
        set_hidden(self.root, not on)
        if on:
            set_hidden(self.gift, not self.gift_on)

    def pose(self, loc, yaw=0.0, lean=0.0, roll=0.0, drop=0.0, arms=(0.0, 0.0), arm_out=(0.0, 0.0),
             legs=(0.0, 0.0), head=(0.0, 0.0), squash=1.0, gift=False):
        """Angles in degrees; arms/legs swing forward (+); drop lowers the hips (sitting)."""
        s = self.scale
        self.gift_on = gift
        set_hidden(self.gift, not gift)
        self.root.location = (loc[0], loc[1], loc[2] - drop * s)
        self.root.rotation_euler = Euler((0, 0, math.radians(yaw)))
        self.root.scale = (s, s, s * squash)
        self.hips.rotation_euler = Euler((math.radians(roll), math.radians(lean), 0))
        self.neck.rotation_euler = Euler((0, math.radians(head[0]), math.radians(head[1])))
        for i, side in enumerate(('l', 'r')):
            out = arm_out[i] if side == 'l' else -arm_out[i]
            self.arm[side].rotation_euler = Euler((math.radians(out), math.radians(-arms[i]), 0))
            self.leg[side].rotation_euler = Euler((0, math.radians(-legs[i]), 0))


def actor_phase(aid):
    """Stable de-sync phase per actor id (not per shot index), so an idle / wave cycle carries over a
    cut instead of snapping to a new angle when the actor moves to another slot in the next shot."""
    return (sum((k + 1) * ord(ch) for k, ch in enumerate(aid)) % 19) * 0.33


def act(do, t, phase=0.0, seat=SEAT, clock=None, amp=1.0, walk_phase=None):
    """Pose kwargs for an action at time t (s) into the shot; phase de-syncs a crowd.
    clock: absolute video time for the looping cycles, so a pose continues across a cut without
    snapping ('shock' keeps using t: it is a reaction that starts with its shot).
    amp / walk_phase: for a walking actor, swing amplitude (0 = at rest, 1 = full stride) and the
    stride position in cycles travelled, so the feet follow the ground instead of sliding and the
    legs ease down to a stand when the walk ends."""
    ph = (t if clock is None else clock) * 2 * math.pi + phase
    breathe = math.sin(ph * 0.35) * 1.5
    sit_drop = 2.0 - (seat + 0.5)
    sitting = dict(drop=sit_drop, legs=(88, 88), lean=-4)

    def swing(freq):
        if walk_phase is not None:
            return amp * math.sin(2 * math.pi * walk_phase + phase)
        return amp * math.sin(ph * freq)

    if do in ('walk', 'carry'):
        c = swing(1.7)
        sw = 32 * c
        p = dict(arms=(-sw, sw), legs=(sw, -sw), lean=4, bob=abs(c) * 0.12)
        if do == 'carry':
            p['arms'] = (62, 62)
            p['arm_out'] = (-8, -8)
        return p
    if do == 'run':
        c = swing(2.6)
        return dict(arms=(-55 * c, 55 * c), legs=(55 * c, -55 * c), lean=14, bob=abs(c) * 0.3, arm_out=(0, 0))
    if do == 'stand':
        return dict(lean=breathe * 0.5, arms=(2 + breathe, 2 - breathe), head=(breathe, 0))
    if do == 'sit':
        return dict(**sitting, arms=(25, 25), arm_out=(4, 4), head=(breathe, 0))
    if do == 'sit-low':
        return dict(**sitting, arms=(35, 35), head=(breathe - 3, 0))
    if do == 'sit-low-thumb':
        return dict(**sitting, arms=(35, 150 + 5 * math.sin(ph * 2)), arm_out=(0, 10), head=(-6, 0))
    if do == 'sit-stools':
        return dict(**sitting, arms=(30, 30), head=(breathe * 2, 6 * math.sin(ph * 0.5)))
    if do == 'sit-struggle':
        lift = max(0.0, math.sin(ph * 1.3)) * 0.35
        return dict(drop=sit_drop - lift, legs=(88, 88), arms=(-30, -30), arm_out=(18, 18), lean=18 * lift / 0.35)
    if do == 'wave':
        return dict(arms=(10, 165), arm_out=(0, 18 + 25 * math.sin(ph * 2.2)), head=(breathe, 0))
    if do == 'point':
        return dict(arms=(4, 92), arm_out=(0, 6), head=(-4, 0))
    if do == 'shout':
        return dict(arms=(10, 98), lean=-6 + 3 * math.sin(ph * 3), head=(-8, 0))
    if do == 'sleep-lean':
        return dict(roll=-12 + breathe, arms=(4, 4), head=(14, 10), legs=(0, -6))
    if do == 'knit':
        k = 10 * math.sin(ph * 3)
        return dict(arms=(62 + k, 62 - k), arm_out=(-14, -14), head=(18, 0))
    if do == 'drink':
        up = smooth(math.sin(ph * 0.7) * 0.5 + 0.5)
        return dict(arms=(4, lerp(60, 140, up)), arm_out=(0, lerp(0, -14, up)), head=(lerp(0, -10, up), 0))
    if do == 'chin':
        return dict(lean=18, arms=(80, 80), arm_out=(-6, -6), head=(-12 + breathe, 0))
    if do == 'hang':
        return dict(arms=(4, 172), arm_out=(0, -4), roll=4 * math.sin(ph * 0.8), head=(breathe, 0))
    if do == 'dance':
        a = math.sin(ph * 2.4)
        return dict(arms=(150 * (a > 0) + 20, 150 * (a <= 0) + 20), arm_out=(25, 25), legs=(30 * max(a, 0), 30 * max(-a, 0)),
                    bob=abs(a) * 0.35, roll=8 * a, head=(0, 10 * a))
    if do == 'freeze':
        return dict(arms=(160, 30), arm_out=(25, 10), legs=(40, 0), roll=6, head=(-6, 0))
    if do == 'shock':
        j = max(0.0, math.sin(min(t, 0.5) / 0.5 * math.pi))
        return dict(arms=(160, 160), arm_out=(22, 22), bob=j * 0.5, head=(-10, 0), lean=-6)
    if do == 'pull':
        return dict(arms=(75, 75), arm_out=(-10, -10), lean=-16 - 4 * math.sin(ph * 2), legs=(18, -10))
    if do == 'wipe':
        return dict(arms=(4, 150), arm_out=(0, -30), head=(-6, 0), lean=-3)
    if do == 'rub-back':
        return dict(arms=(-35, -35), arm_out=(10, 10), lean=-12, head=(-10, 0))
    if do == 'hold-up':
        return dict(arms=(80, 80), arm_out=(-12, -12), head=(-6, 0), lean=-4)  # a stool held out in front, proud
    if do == 'cry':
        return dict(arms=(4, 130), arm_out=(0, -22), head=(16, 0), lean=6)
    if do == 'hand-shoulder':
        return dict(arms=(4, 70), arm_out=(0, 14), head=(6, 0))
    if do == 'laugh':
        b = abs(math.sin(ph * 3))
        return dict(arms=(25, 25), arm_out=(-14, -14), lean=-12 * b, bob=0.15 * b, head=(-14 * b, 0))
    if do == 'cover':  # both hands over the mouth
        return dict(arms=(108, 108), arm_out=(-24, -24), head=(-4 + breathe, 0), lean=4)
    if do == 'nod':
        return dict(arms=(4, 4), head=(10 * max(0.0, math.sin(ph * 1.6)), 0), lean=2)
    if do == 'phone':  # right hand holds a phone up at face height, screen to the camera
        return dict(arms=(4, 118), arm_out=(0, -8), head=(-4, 0))
    if do == 'chair':
        return dict(**sitting)
    if do == 'hold':  # right hand out in front, holding a thing (town things: props.hold)
        return dict(arms=(4 + breathe, 72), arm_out=(0, -4), head=(breathe - 2, 0))
    if do == 'hold-high':  # right hand up: a balloon string, a kite line, a sign
        return dict(arms=(4 + breathe, 160), arm_out=(0, 6), head=(-8, 0))
    if do == 'walk-hold':
        c = swing(1.7)
        sw = 32 * c
        return dict(arms=(-sw, 72), arm_out=(0, -4), legs=(sw, -sw), lean=4, bob=abs(c) * 0.12)
    if do == 'tiptoe':
        c = swing(1.2)
        sw = 14 * c
        return dict(arms=(40, 40), arm_out=(12, 12), legs=(sw, -sw), lean=10, bob=0.25 + abs(c) * 0.06, head=(6, 0))
    if do == 'walk-back':  # walking backwards, looking over a shoulder
        c = swing(1.5)
        sw = 24 * c
        return dict(arms=(sw, -sw), legs=(-sw, sw), lean=-6, bob=abs(c) * 0.1, head=(0, 35))
    if do == 'bow':
        return dict(lean=28, arms=(8, 8), head=(14, 0))
    if do == 'clap':
        k = abs(math.sin(ph * 3.2))
        return dict(arms=(78, 78), arm_out=(-18 * k - 4, -18 * k - 4), head=(-4, 0))
    if do == 'look-up':
        return dict(arms=(4, 4), head=(-26, 0), lean=-6)
    if do == 'think':
        return dict(arms=(4, 125), arm_out=(0, -26), head=(6, 12))
    return dict(arms=(2, 2))


def build_grade(sc):
    # Blender <= 4.x keeps the compositor on scene.node_tree; Blender 5.x moved it to a node group
    # (scene.compositing_node_group) with a Group Output and ShaderNodeMix instead of MixRGB.
    # In 4.x scene.node_tree is None until use_nodes is on, so ask for the 5.x property instead: checking
    # node_tree sent Blender 4.0 (Ubuntu, GitHub runners) down the 5.x path and it stopped with an AttributeError.
    if not hasattr(sc, 'compositing_node_group'):
        sc.use_nodes = True
        ct = sc.node_tree
        ct.nodes.clear()
        rl = ct.nodes.new('CompositorNodeRLayers')
        hs = ct.nodes.new('CompositorNodeHueSat')
        mix = ct.nodes.new('CompositorNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        comp = ct.nodes.new('CompositorNodeComposite')
        ct.links.new(rl.outputs['Image'], hs.inputs['Image'])
        ct.links.new(hs.outputs['Image'], mix.inputs[1])
        ct.links.new(mix.outputs['Image'], comp.inputs['Image'])
        return dict(hs=hs, mix=mix, fac=mix.inputs[0], color=mix.inputs[2])
    ct = bpy.data.node_groups.new('BlockyGrade', 'CompositorNodeTree')
    sc.compositing_node_group = ct
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ct.nodes.new('CompositorNodeRLayers')
    hs = ct.nodes.new('CompositorNodeHueSat')
    mix = ct.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    comp = ct.nodes.new('NodeGroupOutput')
    ct.links.new(rl.outputs['Image'], hs.inputs['Image'])
    ct.links.new(hs.outputs['Image'], mix.inputs[6])   # A (colour)
    ct.links.new(mix.outputs[2], comp.inputs[0])      # Result (colour)
    return dict(hs=hs, mix=mix, fac=mix.inputs[0], color=mix.inputs[7])  # B (colour)


# ---------------------------------------------------------------- the look (23/12)
# Owner 23/12: "render sao cho video sau mạch truyện nào cũng đẹp hơn". One place for how every
# blocky episode is lit, antialiased and graded (town and counter share this file):
#   * AgX + High Contrast instead of Standard: bright colours roll off into filmic highlights
#     instead of clipping to neon, shade keeps its colour, and the picture gets a gentle contrast curve;
#   * exposure/saturation are retuned for AgX (the old Standard values wash out under AgX);
#   * EEVEE quality: 2 shadow rays + 8 steps and a finer fast-GI pass (EEVEE Next), legacy AO/bloom on
#     Blender <= 4.1, dithering on so gradients do not band.
LOOK = dict(view='AgX', look='AgX - High Contrast', exposure=1.2, saturation=1.3,
            shadow_rays=2, shadow_steps=8, fast_gi_quality=0.5)
SAT = LOOK['saturation']     # the grade's saturation; configure_render lowers it if the build lacks AgX


def configure_render(sc, samples):
    """Render settings shared by every blocky scene (call right after read_factory_settings)."""
    global SAT
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.dither_intensity = 1.0
    vs = sc.view_settings
    # each setting is applied on its own: a build without AgX (or with a different look name) must
    # not throw away the parts that did work
    try:
        vs.view_transform = LOOK['view']
    except TypeError:                       # no AgX in this build: keep the old Standard look
        vs.view_transform = 'Standard'
        SAT = 1.18
        vs.exposure = 0.75
    else:
        SAT = LOOK['saturation']
        vs.exposure = LOOK['exposure']
        # the look name differs between Blender versions (AgX - High Contrast / AgX - Punchy / ...)
        for candidate in (LOOK['look'], 'AgX - Medium High Contrast', 'AgX - Base Contrast', 'None'):
            try:
                vs.look = candidate
                break
            except TypeError:
                continue
    ee = sc.eevee
    ee.taa_render_samples = max(1, int(samples))
    for attr, val in (
            ('use_shadows', True),
            ('shadow_ray_count', LOOK['shadow_rays']),      # EEVEE Next: 1 ray leaves grainy penumbrae
            ('shadow_step_count', LOOK['shadow_steps']),
            ('shadow_resolution_scale', 1.0),
            ('use_fast_gi', True),                          # EEVEE Next ambient occlusion / bounce
            ('fast_gi_quality', LOOK['fast_gi_quality']),
            ('use_gtao', True), ('gtao_distance', 1.5), ('gtao_factor', 1.0),   # legacy EEVEE (Blender <= 4.1)
            ('use_soft_shadows', False),
            ('shadow_cascade_size', '2048'), ('shadow_cube_size', '512'),
            ('use_bloom', True), ('bloom_intensity', 0.05), ('bloom_threshold', 1.0), ('bloom_radius', 6.5),
    ):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except (TypeError, ValueError):
                pass
    if hasattr(ee, 'use_raytracing') and flag('LOOK_RT'):
        # realism pass: screen-space ray tracing gives true reflections (glass, metal) and one real light
        # bounce; half-res passes + denoise keep the cost small (GitHub runners render on CPU/llvmpipe)
        for attr, val in (('use_raytracing', True), ('ray_tracing_method', 'SCREEN'),
                          ('use_overscan', True), ('overscan_size', 3.0),
                          ('fast_gi_method', 'GLOBAL_ILLUMINATION'), ('fast_gi_resolution', '2'),
                          ('fast_gi_quality', 0.5), ('fast_gi_ray_count', 2), ('fast_gi_step_count', 8)):
            if hasattr(ee, attr):
                try:
                    setattr(ee, attr, val)
                except (TypeError, ValueError):
                    pass
        ro = getattr(ee, 'ray_tracing_options', None)
        if ro is not None:
            for attr, val in (('resolution_scale', 2), ('screen_trace_quality', 0.5),
                              ('screen_trace_thickness', 0.15), ('trace_max_roughness', 0.6), ('use_denoise', True)):
                if hasattr(ro, attr):
                    try:
                        setattr(ro, attr, val)
                    except (TypeError, ValueError):
                        pass


def set_grade(G, mood, tint):
    sat = SAT
    fac, col = 0.0, (1, 1, 1)
    if tint == 'warm':
        fac, col = 0.12, (1.0, 0.93, 0.85)
    if mood == 'flash':  # old-photo warmth, but the blue stool must still read blue
        # under AgX the old (1.0, 0.8, 0.55) tint washed out to cream: a deeper multiply, and the
        # scene's lights are dimmed in town.py set_light so the tint lands on the midtones
        sat, fac, col = 0.38, 0.85, (0.62, 0.38, 0.18)
    G['hs'].inputs['Saturation'].default_value = sat
    G['fac'].default_value = fac
    G['color'].default_value = (*col, 1)


_blob_img = None


def contact_shadow(name='contact'):
    """A soft dark disc on the ground under a character's feet (owner 23/12: "đẹp hơn"). Grounds the
    blocky people when the sun shadow falls away from the camera or they stand in a house's shade,
    where the renderer's own shadow does not reach. Flat 2x2 quad, scaled per person by the scene."""
    global _blob_img
    if _blob_img is None:
        n = 32
        img = bpy.data.images.new('contact_blob', n, n, alpha=True)
        px = [0.0] * (n * n * 4)
        for y in range(n):
            for x in range(n):
                dx, dy = (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1
                a = max(0.0, 1.0 - min(1.0, (dx * dx + dy * dy) ** 0.5)) ** 1.35
                i = (y * n + x) * 4
                px[i:i + 4] = (0.03, 0.02, 0.04, a * 0.72)
        img.pixels = px
        _blob_img = img
    m = bpy.data.materials.new(name + '_mat')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.01, 0.01, 0.02, 1)
    b.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.0
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = _blob_img
    tex.extension = 'CLIP'
    nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha'])
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND'),
                      ('shadow_method', 'NONE'), ('use_transparent_shadow', False)):
        if hasattr(m, attr):
            try:
                setattr(m, attr, val)
            except (TypeError, ValueError):
                pass
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = (u, v)
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if hasattr(ob, 'visible_shadow'):
        ob.visible_shadow = False
    return ob


def look_at(cam, pos, aim, lens):
    cam.location = pos
    d = Vector(aim) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    if flag('LOOK_DOF'):
        # focus on the subject; at f/1.2 only close shots (long lens, subject a few metres away) get a
        # soft background, which reads like a macro photo of a miniature set; wide shots stay sharp
        dof = cam.data.dof
        dof.use_dof = True
        dof.focus_distance = max(0.5, d.length)
        dof.aperture_fstop = 1.2
