"""Shot 05, the command post falls (7 May 1954).

Action: inside the arched steel command bunker, under a swinging lamp, the
camera pushes in past a map table abandoned mid-battle; shells land above
and shake dust from the roof seams. The far door bursts open, daylight cuts
through the haze, and soldiers step in as silhouettes. No officer is shown.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbp_props as P  # noqa: E402
import dbp_world as W  # noqa: E402
import shot_common as C  # noqa: E402

LAST = 90
HALF_L = 6.0          # the room runs from y=-6 (door) to y=+6
R = 2.6               # arch radius
SPRING = 0.9          # the arch springs from low side walls this high
IMPACTS = (12, 41)
DOOR_OPEN = (54, 60)


# ------------------------------------------------------------ materials
def planks(name, color, rows=0.22, scale=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Roughness'], 0.85)
    coord = N.new('ShaderNodeTexCoord')
    brick = N.new('ShaderNodeTexBrick')
    brick.inputs['Scale'].default_value = scale
    brick.inputs['Brick Width'].default_value = 2.6
    brick.inputs['Row Height'].default_value = rows
    brick.inputs['Mortar Size'].default_value = 0.008
    brick.inputs['Color1'].default_value = (*color, 1)
    brick.inputs['Color2'].default_value = (color[0] * 0.75, color[1] * 0.72, color[2] * 0.7, 1)
    brick.inputs['Mortar'].default_value = (0.02, 0.015, 0.01, 1)
    brick.offset = 0.37
    L.new(coord.outputs['Object'], brick.inputs['Vector'])
    grain = N.new('ShaderNodeTexWave')
    grain.inputs['Scale'].default_value = 3.0
    grain.inputs['Distortion'].default_value = 6.0
    L.new(coord.outputs['Object'], grain.inputs['Vector'])
    mix = N.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 0.35
    L.new(brick.outputs['Color'], mix.inputs['Color1'])
    L.new(grain.outputs['Color'], mix.inputs['Color2'])
    L.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.3
    L.new(brick.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def map_image(w=512, h=320):
    """A field map: brown contour lines, a river, grease-pencil rings. No text."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    elev = W.fbm(xx * 2.2, yy * 2.2, 260, 5, seed=41) + 0.6 * np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    bands = np.abs(((elev * 14.0) % 1.0) - 0.5)
    img = np.zeros((h, w, 4), np.float32)
    img[...] = (0.80, 0.74, 0.58, 1.0)
    img[..., :3] *= (0.94 + 0.06 * W.fbm(xx, yy, 40, 3, seed=5))[..., None]
    line = bands > 0.46
    img[line] = (0.48, 0.32, 0.18, 1.0)
    river = np.abs(yy - (h * 0.5 + 40 * np.sin(xx / 70.0) + 15 * np.sin(xx / 23.0))) < 2.2
    img[river] = (0.18, 0.34, 0.52, 1.0)
    for cx, cy, r, col in ((w * 0.42, h * 0.55, 34, (0.70, 0.08, 0.06)), (w * 0.62, h * 0.38, 22, (0.70, 0.08, 0.06)),
                           (w * 0.30, h * 0.30, 18, (0.12, 0.16, 0.48)), (w * 0.72, h * 0.70, 28, (0.12, 0.16, 0.48))):
        ring = np.abs(np.hypot(xx - cx, yy - cy) - r) < 1.8
        img[ring] = (*col, 1.0)
    arrow = (np.abs(yy - (0.35 * xx + 30)) < 2.0) & (xx > 60) & (xx < 220)
    img[arrow] = (0.70, 0.08, 0.06, 1.0)
    image = bpy.data.images.new('FieldMap', w, h, alpha=False)
    image.pixels.foreach_set(img.ravel())
    image.pack()
    return image


def image_material(name, image, roughness=0.9):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Roughness'], roughness)
    tex = N.new('ShaderNodeTexImage')
    tex.image = image
    L.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def box(collection, name, size, location, mat, yaw=0.0, bevel=0.01):
    obj = W.primitive('cube', collection, size=1.0, location=location)
    obj.name = name
    obj.scale = size
    obj.rotation_euler.z = yaw
    if bevel:
        mod = obj.modifiers.new('Bevel', 'BEVEL')
        mod.width, mod.segments = bevel, 1
    return W.with_material(obj, mat)


# ------------------------------------------------------------------ set
def build_room(col):
    steel = P.corrugated_material('RoofSteel')
    wall = planks('WallPlanks', (0.22, 0.15, 0.09), rows=0.22)
    floor_mat = planks('FloorPlanks', (0.17, 0.12, 0.07), rows=0.28, scale=0.8)
    rib_mat = W.principled('Ribs', (0.08, 0.075, 0.07), 0.5)
    sand = W.principled('RoomBags', (0.27, 0.22, 0.14), 0.95)

    roof = P.arch(col, 'Vault', HALF_L * 2 + 0.2, R, steel, segments=40, inside=True)
    roof.location.z = SPRING
    floor = W.primitive('plane', col, size=1.0, location=(0, 0, 0))
    floor.scale = (R * 2, HALF_L * 2 + 8, 1)
    floor.location.y = -4.0
    W.with_material(floor, floor_mat)
    for side in (-1, 1):
        box(col, f'SideWall{side:+d}', (0.1, HALF_L * 2, SPRING), (side * R, 0, SPRING / 2), wall, bevel=0)
    # steel ribs every 1.5 m
    for k in range(-4, 5):
        curve = bpy.data.curves.new(f'Rib{k}', 'CURVE')
        curve.dimensions = '3D'
        curve.bevel_depth = 0.045
        curve.bevel_resolution = 0
        sp = curve.splines.new('POLY')
        sp.points.add(24)
        for j in range(25):
            a = math.pi * j / 24
            sp.points[j].co = (0.97 * R * math.cos(a), k * 1.45, SPRING + 0.97 * R * math.sin(a), 1)
        rib = W.link(bpy.data.objects.new(f'Rib{k}', curve), col)
        rib.data.materials.append(rib_mat)
    # gable walls: the far one has the doorway
    def gable(y, door):
        verts, faces = [], []
        n = 24
        for j in range(n + 1):
            a = math.pi * j / n
            x = R * math.cos(a)
            verts += [(x, y, 0.0), (x, y, SPRING + R * math.sin(a))]
        for j in range(n):
            faces.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1))
        obj = W.mesh_object('Gable', verts, faces, wall, col, smooth=False)
        if door:
            cut = W.primitive('cube', col, size=1.0, location=(0, y, 0.95))
            cut.scale = (1.05, 0.6, 1.9)
            mod = obj.modifiers.new('Door', 'BOOLEAN')
            mod.object, mod.operation = cut, 'DIFFERENCE'
            solid = obj.modifiers.new('Solid', 'SOLIDIFY')
            solid.thickness = 0.12
            obj.modifiers.move(1, 0)
            cut.hide_render = cut.hide_viewport = True
        return obj
    gable(HALF_L, False)
    gable(-HALF_L, True)
    # door frame logs and the door itself, hinged on its left post
    logs = W.principled('FrameLogs', (0.13, 0.09, 0.05), 0.85)
    for x in (-0.55, 0.55):
        post = W.primitive('cylinder', col, vertices=8, radius=0.08, depth=2.0, location=(x, -HALF_L + 0.08, 1.0))
        W.with_material(post, logs)
    lintel = W.primitive('cylinder', col, vertices=8, radius=0.09, depth=1.4, location=(0, -HALF_L + 0.08, 1.95))
    lintel.rotation_euler.y = math.pi / 2
    W.with_material(lintel, logs)
    hinge = W.link(bpy.data.objects.new('DoorHinge', None), col)
    hinge.location = (-0.5, -HALF_L + 0.02, 0.0)
    door = box(col, 'Door', (1.0, 0.06, 1.88), (0.5, 0.0, 0.95), planks('DoorPlanks', (0.20, 0.13, 0.07), rows=0.16), bevel=0)
    door.parent = hinge
    for z in (0.35, 1.5):
        brace = box(col, f'Brace{z}', (0.96, 0.04, 0.1), (0.5, 0.05, z), logs, bevel=0)
        brace.parent = hinge
    W.key(hinge, 'rotation_euler', DOOR_OPEN[0], (0, 0, 0))
    W.key(hinge, 'rotation_euler', DOOR_OPEN[0] + 3, (0, 0, math.radians(78)))
    W.key(hinge, 'rotation_euler', DOOR_OPEN[1], (0, 0, math.radians(96)))
    W.key(hinge, 'rotation_euler', LAST, (0, 0, math.radians(92)))
    # sandbags stacked along the foot of both walls
    rng = np.random.default_rng(4)
    for side in (-1, 1):
        for k in range(12):
            y = -HALF_L + 0.9 + k * 0.95
            if side < 0 and -1.5 < y < 1.0:
                continue
            bag = box(col, f'WallBag{side}{k}', (0.42, 0.75, 0.22), (side * (R - 0.3), y + rng.uniform(-0.1, 0.1), 0.12),
                      sand, yaw=rng.uniform(-0.1, 0.1), bevel=0.08)
    return {'door_hinge': hinge}


def build_props(col):
    wood = W.principled('Furniture', (0.24, 0.16, 0.09), 0.75)
    dark_wood = W.principled('DarkWood', (0.10, 0.07, 0.045), 0.7)
    olive = W.principled('KitOlive', (0.17, 0.18, 0.10), 0.7)
    black = W.principled('Bakelite', (0.02, 0.02, 0.02), 0.35)
    metal = W.principled('Metal', (0.30, 0.30, 0.28), 0.4)
    paper = W.principled('Paper', (0.78, 0.74, 0.62), 0.95)
    blanket = W.principled('Blanket', (0.20, 0.21, 0.14), 1.0)
    mapmat = image_material('MapMat', map_image())

    # map table in the middle of the room
    tx, ty = 0.0, -1.0
    box(col, 'TableTop', (1.9, 1.05, 0.05), (tx, ty, 0.78), wood)
    for sx in (-0.85, 0.85):
        for sy in (-0.45, 0.45):
            box(col, 'TableLeg', (0.06, 0.06, 0.76), (tx + sx, ty + sy, 0.38), wood, bevel=0)
    sheet = W.primitive('plane', col, size=1.0, location=(tx - 0.1, ty, 0.807))
    sheet.scale = (1.5, 0.94, 1)
    sheet.rotation_euler.z = 0.05
    W.with_material(sheet, mapmat)
    for i, (x, y, r) in enumerate(((0.55, -0.25, 0.3), (-0.6, 0.3, -0.5), (0.2, 0.32, 1.2))):
        loose = W.primitive('plane', col, size=1.0, location=(tx + x, ty + y, 0.812 + i * 0.002))
        loose.scale = (0.21, 0.29, 1)
        loose.rotation_euler.z = r
        W.with_material(loose, paper)
    # field telephone on the table: box, crank, handset
    box(col, 'PhoneBox', (0.24, 0.16, 0.14), (tx + 0.62, ty + 0.25, 0.87), olive)
    crank = W.primitive('cylinder', col, vertices=8, radius=0.012, depth=0.12, location=(tx + 0.76, ty + 0.25, 0.9))
    crank.rotation_euler.y = math.pi / 2
    W.with_material(crank, metal)
    hand = box(col, 'Handset', (0.2, 0.045, 0.04), (tx + 0.4, ty + 0.05, 0.83), black, yaw=0.6)
    cord = bpy.data.curves.new('Cord', 'CURVE')
    cord.dimensions, cord.bevel_depth = '3D', 0.006
    sp = cord.splines.new('BEZIER')
    sp.bezier_points.add(1)
    sp.bezier_points[0].co = (tx + 0.55, ty + 0.2, 0.86)
    sp.bezier_points[1].co = (tx + 0.42, ty + 0.06, 0.84)
    for bp in sp.bezier_points:
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    W.link(bpy.data.objects.new('Cord', cord), col).data.materials.append(black)
    # a helmet and a mug on the table, a chair knocked over
    helmet = W.primitive('uv_sphere', col, segments=16, ring_count=8, radius=0.16, location=(tx - 0.55, ty - 0.3, 0.81))
    helmet.scale = (1.0, 1.1, 0.7)
    W.with_material(helmet, olive)
    rim = W.primitive('cylinder', col, vertices=16, radius=0.19, depth=0.015, location=(tx - 0.55, ty - 0.3, 0.81))
    rim.scale = (1.0, 1.1, 1.0)
    W.with_material(rim, olive)
    W.with_material(W.primitive('cylinder', col, vertices=12, radius=0.045, depth=0.1, location=(tx - 0.2, ty - 0.35, 0.86)), metal)
    chair = W.link(bpy.data.objects.new('Chair', None), col)
    chair.location = (tx + 0.9, ty + 0.9, 0.0)
    chair.rotation_euler = (math.radians(84), 0.0, 0.7)
    for part in (box(col, 'Seat', (0.42, 0.42, 0.04), (0, 0, 0.45), wood, bevel=0),
                 box(col, 'Back', (0.42, 0.04, 0.45), (0, -0.2, 0.7), wood, bevel=0)):
        part.parent = chair
    for sx in (-0.18, 0.18):
        for sy in (-0.18, 0.18):
            leg = box(col, 'ChairLeg', (0.035, 0.035, 0.45), (sx, sy, 0.22), wood, bevel=0)
            leg.parent = chair

    # left wall: map board, telephone switchboard, helmets on pegs
    board = W.primitive('plane', col, size=1.0, location=(-R + 0.28, -2.6, 1.45))
    board.scale = (1.6, 1.0, 1)
    board.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    W.with_material(board, mapmat)
    box(col, 'BoardFrame', (0.04, 1.7, 1.1), (-R + 0.25, -2.6, 1.45), dark_wood, bevel=0)
    box(col, 'Switchboard', (0.3, 0.6, 0.5), (-R + 0.45, 1.6, 0.95), olive)
    for i in range(6):
        jack = W.primitive('cylinder', col, vertices=8, radius=0.02, depth=0.03,
                           location=(-R + 0.61, 1.4 + 0.08 * i, 1.05))
        jack.rotation_euler.y = math.pi / 2
        W.with_material(jack, black)
    box(col, 'SwitchTable', (0.6, 0.8, 0.05), (-R + 0.5, 1.6, 0.68), wood)
    for i in range(3):
        peg_helmet = W.primitive('uv_sphere', col, segments=12, ring_count=6, radius=0.15,
                                 location=(-R + 0.4, 3.0 + 0.4 * i, 1.55))
        peg_helmet.scale = (1.0, 1.1, 0.7)
        W.with_material(peg_helmet, olive)

    # right wall: radio set on a shelf, a cot with a blanket, crates
    box(col, 'Shelf', (0.5, 1.4, 0.04), (R - 0.45, -2.8, 1.0), wood)
    box(col, 'Radio', (0.36, 0.55, 0.32), (R - 0.42, -2.9, 1.19), olive)
    for i in range(3):
        dial = W.primitive('cylinder', col, vertices=12, radius=0.035, depth=0.03, location=(R - 0.62, -3.05 + 0.13 * i, 1.22))
        dial.rotation_euler.y = math.pi / 2
        W.with_material(dial, black)
    lamp_glow = W.principled('RadioGlow', (0.1, 0.1, 0.05), 0.5, emission=(1.0, 0.55, 0.2), strength=6.0)
    W.with_material(W.primitive('uv_sphere', col, segments=8, ring_count=6, radius=0.015,
                                location=(R - 0.61, -2.7, 1.3)), lamp_glow)
    box(col, 'Headphones', (0.18, 0.06, 0.04), (R - 0.5, -2.4, 1.05), black)
    box(col, 'CotFrame', (0.8, 1.9, 0.08), (R - 0.6, 1.6, 0.42), dark_wood)
    for sy in (-0.85, 0.85):
        box(col, 'CotLeg', (0.7, 0.05, 0.4), (R - 0.6, 1.6 + sy, 0.2), dark_wood, bevel=0)
    cover = box(col, 'Blanket', (0.82, 1.4, 0.07), (R - 0.6, 1.85, 0.5), blanket, bevel=0.03)
    cover.rotation_euler.x = 0.05
    for i, (y, z) in enumerate(((3.6, 0.2), (3.6, 0.58), (4.3, 0.2))):
        box(col, f'Crate{i}', (0.7, 0.55, 0.38), (R - 0.55, y, z), wood, yaw=0.05 * i)
    # papers on the floor
    rng = np.random.default_rng(9)
    for i in range(9):
        loose = W.primitive('plane', col, size=1.0, location=(rng.uniform(-1.6, 1.6), rng.uniform(-3.5, 2.5), 0.004 + 0.001 * i))
        loose.scale = (0.21, 0.29, 1)
        loose.rotation_euler.z = rng.uniform(0, math.pi)
        W.with_material(loose, paper)


def build_lamp(col):
    """A bulb under a tin shade on a cable from the roof, swinging after each hit."""
    pivot = W.link(bpy.data.objects.new('LampPivot', None), col)
    pivot.location = (0.0, -0.9, SPRING + R - 0.05)
    cable_mat = W.principled('Cable', (0.02, 0.02, 0.02), 0.6)
    cable = W.primitive('cylinder', col, vertices=6, radius=0.008, depth=0.85, location=(0, 0, -0.42))
    cable.parent = pivot
    W.with_material(cable, cable_mat)
    shade = W.primitive('cone', col, vertices=20, radius1=0.26, radius2=0.05, depth=0.16, location=(0, 0, -0.9))
    shade.parent = pivot
    tin = W.principled('Tin', (0.20, 0.22, 0.18), 0.45)
    W.set_input(tin.node_tree.nodes['Principled BSDF'], ['Metallic'], 0.7)
    solid = shade.modifiers.new('Solid', 'SOLIDIFY')
    solid.thickness = 0.01
    W.with_material(shade, tin)
    glow = W.principled('Bulb', (1, 0.8, 0.5), 0.3, emission=(1.0, 0.72, 0.42), strength=14.0)
    bulb = W.primitive('uv_sphere', col, segments=12, ring_count=8, radius=0.05, location=(0, 0, -0.98))
    bulb.parent = pivot
    W.with_material(bulb, glow)
    data = bpy.data.lights.new('LampLight', 'POINT')
    data.color = (1.0, 0.70, 0.42)
    data.shadow_soft_size = 0.05
    light = W.link(bpy.data.objects.new('LampLight', data), col)
    light.parent = pivot
    light.location = (0, 0, -1.0)
    # swing: a decaying pendulum re-excited by each impact
    for f in range(1, LAST + 1):
        swing = 0.0
        for i, hit in enumerate((-30,) + IMPACTS):
            if f >= hit:
                t = (f - hit) / C.FPS
                swing += (9.0 if i else 4.0) * math.exp(-0.9 * t) * math.sin(2 * math.pi * 0.62 * t + i)
        W.key(pivot, 'rotation_euler', f, (math.radians(swing), math.radians(swing * 0.35), 0.0))
        flicker = 1.0
        for hit in IMPACTS:
            if 0 <= f - hit < 6:
                flicker = (0.15, 0.7, 0.1, 0.9, 0.4, 1.0)[f - hit]
        data.energy = 70.0 * flicker
        data.keyframe_insert('energy', frame=f)
        glow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 14.0 * flicker
        glow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    return pivot


def dust(col):
    """Haze in the room, a steady sift of dust from the roof seams, and a
    heavier fall after each hit."""
    haze = W.primitive('cube', col, size=1.0, location=(0, -4.0, 2.0))
    haze.scale = (R * 2 + 0.2, HALF_L * 2 + 8, 4.2)
    vol = bpy.data.materials.new('RoomHaze')
    vol.use_nodes = True
    N, L = vol.node_tree.nodes, vol.node_tree.links
    N.remove(N['Principled BSDF'])
    pv = N.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.75, 0.68, 0.58, 1)
    pv.inputs['Density'].default_value = 0.06
    L.new(pv.outputs['Volume'], N['Material Output'].inputs['Volume'])
    for f, d in ((1, 0.012), (IMPACTS[0], 0.012), (IMPACTS[0] + 8, 0.03), (IMPACTS[1], 0.024), (IMPACTS[1] + 8, 0.04), (LAST, 0.034)):
        pv.inputs['Density'].default_value = d
        pv.inputs['Density'].keyframe_insert('default_value', frame=f)
    haze.data.materials.append(vol)

    grain = W.primitive('ico_sphere', col, subdivisions=1, radius=1.0, location=(0, 0, -20))
    grain.name = 'DustGrain'
    W.with_material(grain, W.principled('DustGrain', (0.85, 0.78, 0.66), 1.0))
    emitter = W.primitive('plane', col, size=1.0, location=(0, -1.0, SPRING + R - 0.15))
    emitter.scale = (1.6, HALF_L * 1.7, 1)
    emitter.rotation_euler.x = math.pi
    emitter.hide_render = True
    for name, count, start, end, size in (('Sift', 600, -60, LAST, 0.012),
                                          ('Fall1', 1400, IMPACTS[0], IMPACTS[0] + 5, 0.016),
                                          ('Fall2', 1800, IMPACTS[1], IMPACTS[1] + 5, 0.018)):
        mod = emitter.modifiers.new(name, 'PARTICLE_SYSTEM')
        ps = mod.particle_system.settings
        ps.count = count
        ps.frame_start, ps.frame_end = start, end
        ps.lifetime = 70
        ps.emit_from = 'FACE'
        ps.normal_factor = 0.2
        ps.factor_random = 0.3
        ps.render_type = 'OBJECT'
        ps.instance_object = grain
        ps.particle_size = size
        ps.size_random = 0.6
        ps.effector_weights.gravity = 0.35
        ps.drag_factor = 0.3
        ps.use_rotations = False
        mod.particle_system.seed = len(name) * 7
    emitter.show_instancer_for_render = False


def daylight(col):
    """Outside the door: bright sky and low sun that pours in when it opens."""
    sky = W.primitive('plane', col, size=1.0, location=(0, -10.0, 1.0))
    sky.scale = (14, 8, 1)
    sky.rotation_euler.x = math.pi / 2
    sky_mat = W.principled('OutsideSky', (1, 1, 1), 1.0, emission=(0.95, 0.96, 1.0), strength=30.0)
    sky_mat.shadow_method = 'NONE'
    W.with_material(sky, sky_mat)
    # the dug-out entrance beyond the door: earth walls either side
    for side in (-1, 1):
        W.mesh_object(f'ExitWall{side}', [(side * 1.4, -HALF_L - 0.2, 0.0), (side * 2.2, -9.5, 0.0),
                                          (side * 2.2, -9.5, 4.5), (side * 1.4, -HALF_L - 0.2, 4.5)],
                      [(0, 1, 2, 3)], W.raw_earth('ExitEarth', (0.30, 0.20, 0.11)), col)
    data = bpy.data.lights.new('DoorSun', 'SPOT')
    data.energy = 9000.0
    data.color = (1.0, 0.94, 0.86)
    data.spot_size = math.radians(30)
    data.spot_blend = 0.3
    data.shadow_soft_size = 0.4
    sun = W.link(bpy.data.objects.new('DoorSun', data), col)
    sun.location = (0.3, -9.6, 2.5)
    target = W.link(bpy.data.objects.new('DoorSunAim', None), col)
    target.location = (0.0, -1.0, 0.0)
    con = sun.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis, con.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    data.use_shadow = True
    for f, e in ((1, 9000.0),):
        data.energy = e


def soldiers(col):
    """Three soldiers come through the door and spread out."""
    rigs = []
    for i, (lane, delay, depth, tool) in enumerate(((0.0, 0, -4.3, 'rifle'), (-0.55, 7, -4.9, 'rifle'),
                                                    (0.6, 13, -5.4, None))):
        rig = P.soldier(col, (0, -9.0, 2.0), 0.0, f'Entrant{i}', tool, seed=6 + i)
        start = DOOR_OPEN[0] + 2 + delay
        path = [(0.0, -8.4), (0.0, -HALF_L - 0.2), (lane * 0.6, -HALF_L + 0.6), (lane, depth)]

        def ground(x, y):
            return 0.0
        # hold outside until their moment, then walk in
        rig['root'].location = (0.0, -8.4, 0.0)
        rig['root'].keyframe_insert('location', frame=1)
        rig['root'].keyframe_insert('location', frame=start - 1)
        P.walk(rig, path, start, min(LAST, start + 30), ground=ground, stride=30.0)
        rigs.append(rig)
    return rigs


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world = bpy.data.worlds.new('Interior')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.01, 0.01, 0.012, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.2
    col = W.new_collection('Bunker')
    build_room(col)
    build_props(col)
    build_lamp(col)
    dust(col)
    daylight(col)
    soldiers(col)

    # camera: a slow push from behind the cot end toward the door, with a
    # jolt at each impact
    path = []
    rng = np.random.default_rng(2)
    for f in range(1, LAST + 1, 3):
        u = (f - 1) / (LAST - 1)
        ease = u * u * (3 - 2 * u)
        loc = Vector((0.35, 4.6, 1.55)).lerp(Vector((0.15, 1.1, 1.42)), ease)
        aim = Vector((-0.15, -1.2, 0.85)).lerp(Vector((0.0, -6.0, 1.2)), float(W.smoothstep(0.35, 0.85, u)))
        for hit in IMPACTS:
            if 0 <= f - hit < 9:
                k = math.exp(-(f - hit) / 3.0) * 0.05
                loc += Vector(rng.normal(0, k, 3))
        path.append((f, loc, aim, 20.0 + 6.0 * ease))
    C.camera_rig(path, clip_end=200.0)
    scene['volumetric_end'] = 30.0
    scene['volumetric_start'] = 0.1
    scene['gtao_distance'] = 1.0
    scene['shutter'] = 0.35
    return scene


if __name__ == '__main__':
    C.run(build, LAST, 'shot05')
