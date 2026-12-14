"""Props for the Dien Bien Phu shots: an articulated soldier with simple
walk/dig/wave cycles, a twin-engine transport, supply parachutes, a waving
flag, and the command bunker inside and out. Everything is built from
primitives and procedural materials, without markings or insignia."""
import math

import bpy
import numpy as np
from mathutils import Vector

import dbp_world as W


def _part(kind, collection, parent, mat, **kw):
    obj = W.primitive(kind, collection, **kw)
    obj.parent = parent
    return W.with_material(obj, mat)


def _empty(name, collection, parent=None, location=(0, 0, 0)):
    obj = W.link(bpy.data.objects.new(name, None), collection)
    obj.parent = parent
    obj.location = location
    return obj


# ------------------------------------------------------------- soldier
_MATS = {}


def _mat(name, color, roughness=0.85, **kw):
    if name not in _MATS or _MATS[name].name not in bpy.data.materials:
        _MATS[name] = W.principled(name, color, roughness, **kw)
    return _MATS[name]


def soldier(collection, location, yaw, name, tool=None, seed=0):
    """An illustrated soldier with pivots at the spine, shoulders and hips.

    tool: None, 'shovel', 'rifle', 'crate' or 'flag'. Returns a rig dict."""
    rng = np.random.default_rng(seed)
    shade = rng.uniform(-0.03, 0.03)
    cloth = _mat(f'Uniform{seed % 3}', (0.29 + shade, 0.30 + shade, 0.17))
    skin = _mat('Skin', (0.43, 0.29, 0.19), 0.7)
    hat_mat = _mat('HatNet', (0.16, 0.20, 0.08), 0.9)
    leaf = _mat('HatLeaves', (0.08, 0.15, 0.04), 0.85)
    boot = _mat('Boots', (0.06, 0.05, 0.04), 0.8)
    kit = _mat('Kit', (0.21, 0.19, 0.11), 0.9)
    wood = _mat('ToolWood', (0.25, 0.16, 0.08), 0.8)
    steel = _mat('ToolSteel', (0.18, 0.18, 0.17), 0.45)

    root = _empty(name, collection, location=location)
    root.rotation_euler.z = yaw
    pelvis = _empty(f'{name}Pelvis', collection, root, (0, 0, 0.94))
    spine = _empty(f'{name}Spine', collection, pelvis, (0, 0, 0.02))

    torso = _part('cone', collection, spine, cloth, vertices=12, radius1=0.17, radius2=0.22, depth=0.6,
                  location=(0, 0, 0.32))
    torso.scale = (1.0, 0.68, 1.0)
    _part('cylinder', collection, spine, kit, vertices=12, radius=0.185, depth=0.07, location=(0, 0, 0.06)).scale = (1.0, 0.72, 1.0)
    pack = _part('cube', collection, spine, kit, size=1.0, location=(0, -0.2, 0.38))
    pack.scale = (0.3, 0.14, 0.34)
    _part('cylinder', collection, spine, skin, vertices=8, radius=0.055, depth=0.1, location=(0, 0, 0.66))
    head = _part('uv_sphere', collection, spine, skin, segments=12, ring_count=8, radius=0.115, location=(0, 0.01, 0.79))
    head.scale = (0.9, 1.0, 1.08)
    _part('cylinder', collection, spine, hat_mat, vertices=16, radius=0.27, depth=0.03, location=(0, 0, 0.88))
    _part('uv_sphere', collection, spine, hat_mat, segments=12, ring_count=6, radius=0.14, location=(0, 0, 0.9)).scale = (1, 1, 0.65)
    for i in range(5):
        a = i * math.tau / 5 + rng.uniform(0, 0.6)
        sprig = _part('ico_sphere', collection, spine, leaf, subdivisions=1, radius=0.07,
                      location=(0.15 * math.cos(a), 0.15 * math.sin(a), 0.93))
        sprig.scale = (1.6, 0.5, 0.35)
        sprig.rotation_euler.z = a

    rig = {'root': root, 'pelvis': pelvis, 'spine': spine, 'name': name}
    for side, label in ((-1, 'L'), (1, 'R')):
        shoulder = _empty(f'{name}Shoulder{label}', collection, spine, (side * 0.25, 0, 0.56))
        _part('cylinder', collection, shoulder, cloth, vertices=8, radius=0.06, depth=0.6, location=(0, 0, -0.29))
        _part('uv_sphere', collection, shoulder, skin, segments=8, ring_count=6, radius=0.055, location=(0, 0, -0.61))
        hip = _empty(f'{name}Hip{label}', collection, pelvis, (side * 0.1, 0, 0))
        _part('cone', collection, hip, cloth, vertices=8, radius1=0.065, radius2=0.09, depth=0.86, location=(0, 0, -0.43))
        b = _part('cube', collection, hip, boot, size=1.0, location=(0, 0.05, -0.9))
        b.scale = (0.11, 0.24, 0.09)
        rig[f'shoulder{label}'] = shoulder
        rig[f'hip{label}'] = hip

    hand = _empty(f'{name}Hand', collection, rig['shoulderR'], (0, 0, -0.6))
    rig['hand'] = hand
    if tool == 'shovel':
        # the shaft continues the arm, tilted a little back, so the blade
        # points forward and down when the arms swing out in the dig cycle
        shaft = _part('cylinder', collection, hand, wood, vertices=6, radius=0.022, depth=1.05, location=(0, -0.10, -0.38))
        shaft.rotation_euler.x = math.radians(-15)
        blade = _part('cube', collection, hand, steel, size=1.0, location=(0, -0.25, -0.98))
        blade.scale = (0.2, 0.02, 0.27)
        blade.rotation_euler.x = math.radians(-15)
    elif tool == 'rifle':
        gun = _part('cube', collection, rig['spine'], wood, size=1.0, location=(0.12, -0.15, 0.3))
        gun.scale = (0.04, 0.05, 1.05)
        gun.rotation_euler.y = math.radians(25)
    elif tool == 'crate':
        crate = _part('cube', collection, rig['spine'], _mat('Crate', (0.22, 0.17, 0.09)), size=1.0, location=(0, 0.22, 0.42))
        crate.scale = (0.45, 0.3, 0.28)
        for label, angle in (('L', 75), ('R', 75)):
            rig[f'shoulder{label}'].rotation_euler.x = math.radians(angle)
    return rig


def pose(rig, frame, spine=0.0, shoulders=(0.0, 0.0), hips=(0.0, 0.0), height=None, spine_twist=0.0):
    """Key one pose: angles in degrees (forward bend / swing is positive)."""
    # a positive X rotation tips the head backward, so a forward bend is negative
    W.key(rig['spine'], 'rotation_euler', frame, (-math.radians(spine), 0.0, math.radians(spine_twist)))
    for label, angle in zip(('L', 'R'), shoulders):
        W.key(rig[f'shoulder{label}'], 'rotation_euler', frame, (math.radians(angle), 0.0, 0.0))
    for label, angle in zip(('L', 'R'), hips):
        W.key(rig[f'hip{label}'], 'rotation_euler', frame, (math.radians(angle), 0.0, 0.0))
    if height is not None:
        W.key(rig['pelvis'], 'location', frame, (0.0, 0.0, height))


def walk(rig, path, start, end, ground=None, step=2, stride=26.0, carry=False):
    """Walk along `path` (list of xy) from frame start to end, feet on `ground(x, y)`."""
    ground = ground or (lambda x, y: W.h1(x, y))
    pts = [Vector((x, y, 0)) for x, y in path]
    lengths = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    total = lengths[-1]
    for f in range(start, end + 1, step):
        s = total * (f - start) / max(1, end - start)
        k = max(i for i, l in enumerate(lengths) if l <= s + 1e-6)
        k = min(k, len(pts) - 2)
        t = (s - lengths[k]) / max(1e-6, lengths[k + 1] - lengths[k])
        p = pts[k].lerp(pts[k + 1], t)
        d = pts[k + 1] - pts[k]
        rig['root'].location = (p.x, p.y, ground(p.x, p.y))
        rig['root'].keyframe_insert('location', frame=f)
        rig['root'].rotation_euler.z = math.atan2(d.y, d.x) - math.pi / 2
        rig['root'].keyframe_insert('rotation_euler', frame=f, index=2)
        phase = s / 0.75 * math.pi
        swing = stride * math.sin(phase)
        arms = (75.0, 75.0) if carry else (-swing * 0.8, swing * 0.8)
        pose(rig, f, spine=6.0, shoulders=arms, hips=(swing, -swing), height=0.94 + 0.03 * abs(math.cos(phase)))


def dig(rig, start, end, period=22, offset=0, step=2):
    """Shovel strokes: bend, drive the blade down, lift and throw."""
    for f in range(start, end + 1, step):
        t = ((f - start + offset) % period) / period
        lift = math.sin(t * math.tau)
        pose(rig, f, spine=45 - 20 * lift, shoulders=(40 + 30 * lift, 55 + 40 * lift),
             hips=(24 + 8 * lift, -10), height=0.88 - 0.05 * lift, spine_twist=12 * math.sin(t * math.tau + 1.0))


# ------------------------------------------------------------ transport
def transport(collection, name, gear=True):
    """A twin-engine 1940s transport: rounded fuselage with an upswept tail,
    tapered low wing with dihedral, two radial engines, fin and tailplane.
    Natural-metal finish, no markings. Returns (root, propellers, door)."""
    metal = W.principled(f'{name}Skin', (0.42, 0.43, 0.42), 0.45)
    bsdf = metal.node_tree.nodes['Principled BSDF']
    W.set_input(bsdf, ['Metallic'], 0.55)
    dark = _mat('Glass', (0.02, 0.025, 0.03), 0.15)
    tyre = _mat('PlaneTyre', (0.02, 0.02, 0.02), 0.9)
    root = _empty(name, collection)

    # fuselage: lofted rings along +Y (nose at +Y)
    length, rings, seg = 19.4, 48, 20
    verts, faces = [], []
    for i in range(rings + 1):
        u = i / rings
        y = length * (0.5 - u)
        if u < 0.12:
            r = 1.22 * math.sqrt(max(u / 0.12, 0.0)) ** 0.9
        elif u < 0.55:
            r = 1.22
        else:
            r = 1.22 - 0.95 * ((u - 0.55) / 0.45) ** 1.3
        r = max(r, 0.04)
        zc = 0.55 * max(0.0, (u - 0.55) / 0.45) ** 1.6
        for j in range(seg):
            a = math.tau * j / seg
            verts.append((r * math.cos(a), y, zc + r * 1.08 * math.sin(a)))
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    body = W.mesh_object(f'{name}Body', verts, faces, metal, collection)
    body.parent = root

    def slab(label, span_pts, chord_root, chord_tip, thick_root, thick_tip, y0, z0, dihedral, sweep=0.0, vertical=False):
        """A tapered lifting surface from the root at y0 outward along +X (or +Z)."""
        v = []
        for k, (s, chord, th) in enumerate(((0.0, chord_root, thick_root), (span_pts, chord_tip, thick_tip))):
            lead = y0 - sweep * s
            for (cy, cz) in ((0.0, 0.0), (-0.3, 0.5), (-1.0, 0.12), (-1.0, -0.12), (-0.3, -0.5)):
                yy = lead + cy * chord
                zz = cz * th
                if vertical:
                    v.append((zz, yy, z0 + s))
                else:
                    v.append((s, yy, z0 + zz + s * math.tan(math.radians(dihedral))))
        f = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)]
        obj = W.mesh_object(f'{name}{label}', v, f, metal, collection, smooth=False)
        obj.parent = root
        return obj

    for side in (-1, 1):
        wing = slab(f'Wing{side:+d}', 14.4, 4.3, 1.5, 0.55, 0.16, 2.6, -0.55, 6.5, sweep=0.12)
        wing.scale.x = side
        tail = slab(f'Tailplane{side:+d}', 4.4, 2.3, 1.0, 0.25, 0.1, -6.9, 0.65, 0.0, sweep=0.2)
        tail.scale.x = side
        nacelle = _part('cylinder', collection, root, metal, vertices=16, radius=0.7, depth=4.0,
                        location=(side * 5.4, 1.4, -0.12 + 5.4 * math.tan(math.radians(6.5))))
        nacelle.rotation_euler.x = math.pi / 2
        cowl = _part('cylinder', collection, root, metal, vertices=18, radius=0.78, depth=0.9,
                     location=(side * 5.4, 3.65, -0.12 + 5.4 * math.tan(math.radians(6.5))))
        cowl.rotation_euler.x = math.pi / 2
    fin = slab('Fin', 3.4, 3.4, 1.1, 0.3, 0.1, -6.2, 1.1, 0.0, sweep=0.55, vertical=True)

    props = []
    for side in (-1, 1):
        hub = _empty(f'{name}Prop{side:+d}', collection, root,
                     (side * 5.4, 4.2, -0.12 + 5.4 * math.tan(math.radians(6.5))))
        for k in range(3):
            blade = _part('cube', collection, hub, dark, size=1.0, location=(0, 0, 0))
            blade.scale = (0.18, 0.05, 1.5)
            blade.location = (1.45 * math.sin(k * math.tau / 3), 0, 1.45 * math.cos(k * math.tau / 3))
            blade.rotation_euler.y = k * math.tau / 3
        props.append(hub)

    # cockpit glazing and a row of cabin windows
    for side in (-1, 1):
        pane = _part('cube', collection, root, dark, size=1.0, location=(side * 0.55, 7.75, 0.75))
        pane.scale = (0.5, 0.75, 0.32)
        pane.rotation_euler.z = side * math.radians(18)
        for k in range(6):
            win = _part('cube', collection, root, dark, size=1.0, location=(side * 1.2, 4.6 - k * 1.25, 0.35))
            win.scale = (0.06, 0.42, 0.32)
    door = _empty(f'{name}Door', collection, root, (-1.3, -4.6, 0.0))
    frame = _part('cube', collection, root, dark, size=1.0, location=(-1.21, -4.6, 0.05))
    frame.scale = (0.04, 1.6, 1.45)
    if gear:
        for side in (-1, 1):
            leg = _part('cylinder', collection, root, metal, vertices=8, radius=0.1, depth=1.4,
                        location=(side * 5.4, 1.6, -1.15))
            wheel = _part('cylinder', collection, root, tyre, vertices=18, radius=0.62, depth=0.32,
                          location=(side * 5.4, 1.6, -1.78))
            wheel.rotation_euler.y = math.pi / 2
        tail_wheel = _part('cylinder', collection, root, tyre, vertices=12, radius=0.22, depth=0.12,
                           location=(0, -8.4, -0.1))
        tail_wheel.rotation_euler.y = math.pi / 2
    return root, props, door


def spin(props, start, end, turns_per_frame=0.37):
    for hub in props:
        for f in (start, end):
            hub.rotation_euler.y = (f - start) * turns_per_frame * math.tau
            hub.keyframe_insert('rotation_euler', frame=f, index=1)
        for fc in hub.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


# ------------------------------------------------------------ parachutes
def parachute(collection, name, color, seed=0):
    """A supply canopy on shroud lines over a bundled crate. Returns (root, canopy)."""
    canopy_mat = _mat(f'Canopy{color}', color, 0.9)
    canopy_mat.blend_method = 'OPAQUE'
    lines = _mat('Shrouds', (0.5, 0.48, 0.42), 0.9)
    crate = _mat('Bundle', (0.24, 0.21, 0.13), 0.95)
    root = _empty(name, collection)
    box = _part('cube', collection, root, crate, size=1.0, location=(0, 0, 0))
    box.scale = (0.9, 0.7, 0.7)
    canopy = _empty(f'{name}Canopy', collection, root, (0, 0, 0.4))
    dome = _part('uv_sphere', collection, canopy, canopy_mat, segments=18, ring_count=10, radius=3.4,
                 location=(0, 0, 5.2))
    dome.scale = (1.0, 1.0, 0.55)
    # remove the lower half of the sphere so it reads as an open canopy
    bpy.context.view_layer.objects.active = dome
    mesh = dome.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.15], context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    for k in range(8):
        a = k * math.tau / 8
        top = Vector((3.2 * math.cos(a), 3.2 * math.sin(a), 5.1))
        mid = (top + Vector((0, 0, 0))) / 2
        line = _part('cylinder', collection, canopy, lines, vertices=4, radius=0.02, depth=top.length, location=mid)
        line.rotation_euler = top.to_track_quat('Z', 'Y').to_euler()
    return root, canopy


def drop(root, canopy, release, start, velocity, ground_z, end, open_frames=10, sink=2.6, swing_seed=0.0):
    """Key a drop: falls from `start` with the aircraft's velocity, the canopy
    blossoms, then it sinks with the wind until it lands (or the shot ends)."""
    root.hide_render = True
    root.keyframe_insert('hide_render', frame=release - 1)
    root.hide_render = False
    root.keyframe_insert('hide_render', frame=release)
    for obj in root.children_recursive:
        obj.hide_render = True
        obj.keyframe_insert('hide_render', frame=release - 1)
        obj.hide_render = False
        obj.keyframe_insert('hide_render', frame=release)
    pos = Vector(start)
    vel = Vector(velocity)
    fps = 30.0
    for f in range(release, end + 1, 2):
        age = f - release
        W.key(canopy, 'scale', f, (max(0.05, min(1.0, age / open_frames)),) * 3)
        if pos.z <= ground_z:
            pos.z = ground_z
        W.key(root, 'location', f, tuple(pos))
        sway = 0.18 * math.sin(age * 0.11 + swing_seed)
        W.key(root, 'rotation_euler', f, (sway, 0.6 * sway, age * 0.01 + swing_seed))
        # drag: forward speed bleeds off, descent settles to `sink` m/s
        dt = 2.0 / fps
        drag = 0.25 if age < open_frames else 1.6
        vel.x -= vel.x * drag * dt
        vel.y -= vel.y * drag * dt
        vel.z = vel.z - 9.8 * dt if age < open_frames else max(vel.z - 9.8 * dt, -sink)
        if age >= open_frames:
            vel.z = -sink
        pos += vel * dt
    for obj in [root] + list(root.children_recursive):
        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                if fc.data_path == 'hide_render':
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'CONSTANT'


# ------------------------------------------------------------------ flag
def flag_image(name='StarFlag', w=192, h=128):
    """Red field with a yellow five-pointed star, drawn into an image."""
    yy, xx = np.mgrid[0:h, 0:w]                # row 0 is the bottom in Blender
    cx, cy, r_out = w / 2, h / 2, h * 0.36
    star = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = r_out if k % 2 == 0 else r_out * 0.382
        star.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    px, py = xx + 0.5, yy + 0.5
    inside = np.zeros((h, w), bool)
    for (x1, y1), (x2, y2) in zip(star, star[1:] + star[:1]):   # even-odd ray casting
        crosses = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-9) + x1)
        inside ^= crosses
    img = np.zeros((h, w, 4), np.float32)
    img[...] = (0.62, 0.02, 0.02, 1.0)
    img[inside] = (0.98, 0.78, 0.05, 1.0)
    image = bpy.data.images.new(name, w, h, alpha=False)
    image.pixels.foreach_set(img.ravel())
    image.pack()
    return image


def flag(collection, name, pole_height=3.2, size=(1.5, 1.0)):
    """A pole with a waving flag (a wave modifier on a fine grid)."""
    wood = _mat('Pole', (0.22, 0.15, 0.08), 0.8)
    root = _empty(name, collection)
    _part('cylinder', collection, root, wood, vertices=8, radius=0.03, depth=pole_height,
          location=(0, 0, pole_height / 2))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=16, size=1.0)
    cloth = bpy.context.active_object
    for c in list(cloth.users_collection):
        c.objects.unlink(cloth)
    collection.objects.link(cloth)
    cloth.name = f'{name}Cloth'
    cloth.parent = root
    cloth.scale = (size[0], size[1], 1)
    cloth.rotation_euler.x = math.pi / 2
    cloth.location = (size[0] / 2 + 0.03, 0, pole_height - size[1] / 2 - 0.05)
    mat = bpy.data.materials.new(f'{name}Mat')
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    tex = N.new('ShaderNodeTexImage')
    tex.image = flag_image()
    L.new(tex.outputs['Color'], N['Principled BSDF'].inputs['Base Color'])
    W.set_input(N['Principled BSDF'], ['Roughness'], 0.85)
    W.set_input(N['Principled BSDF'], ['Sheen Weight', 'Sheen'], 0.4)
    cloth.data.materials.append(mat)
    wave = cloth.modifiers.new('Wave', 'WAVE')
    wave.use_normal = True
    wave.use_y = False
    wave.height = 0.09
    wave.width = 0.55
    wave.narrowness = 1.2
    wave.speed = 0.06
    wave.start_position_x = -0.5
    wave.falloff_radius = 0.0
    # pin the edge at the pole: weight the wave by distance from it
    vg = cloth.vertex_groups.new(name='free')
    for v in cloth.data.vertices:
        vg.add([v.index], min(1.0, (v.co.x + 0.5) * 1.4), 'REPLACE')
    wave.vertex_group = 'free'
    return root, cloth


# --------------------------------------------------------- command post
def corrugated_material(name='Corrugated'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Metallic'], 0.6)
    W.set_input(bsdf, ['Roughness'], 0.55)
    coord = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(coord.outputs['Object'], sep.inputs[0])
    waves = N.new('ShaderNodeMath')
    waves.operation = 'SINE'
    scale = N.new('ShaderNodeMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = 48.0
    L.new(sep.outputs['Y'], scale.inputs[0])
    L.new(scale.outputs[0], waves.inputs[0])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.5
    L.new(waves.outputs[0], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    rust = N.new('ShaderNodeTexNoise')
    rust.inputs['Scale'].default_value = 1.5
    rust.inputs['Detail'].default_value = 8
    L.new(coord.outputs['Object'], rust.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.20, 0.20, 0.18, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (0.30, 0.15, 0.07, 1)
    L.new(rust.outputs['Fac'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def arch(collection, name, length, radius, mat, segments=28, parent=None, inside=False):
    """Half-cylinder along local Y, springing from z = 0."""
    verts, faces = [], []
    for i in range(2):
        y = length * (i - 0.5)
        for j in range(segments + 1):
            a = math.pi * j / segments
            verts.append((radius * math.cos(a), y, radius * math.sin(a)))
    n = segments + 1
    for j in range(segments):
        f = (j, j + 1, n + j + 1, n + j)
        faces.append(f[::-1] if inside else f)
    obj = W.mesh_object(name, verts, faces, mat, collection)
    obj.parent = parent
    return obj


def command_bunker(collection, center, yaw, ground_z):
    """The command bunker as the shots see it from outside: an arched steel
    roof half buried under earth and sandbags, a stepped entrance trench,
    a radio mast. Returns key positions (roof top, entrance)."""
    earth = W.raw_earth('BunkerEarth', (0.24, 0.15, 0.08))
    sand = _mat('Sandbags', (0.24, 0.20, 0.13), 0.95)
    steel = corrugated_material()
    wood = _mat('Logs', (0.12, 0.08, 0.045), 0.85)
    root = _empty('CommandBunker', collection, location=(center[0], center[1], ground_z))
    root.rotation_euler.z = yaw
    length, radius = 18.0, 4.0
    roof = arch(collection, 'BunkerRoof', length, radius, steel, parent=root)
    roof.location.z = -1.6
    # earth heaped along both flanks up to two thirds of the arch
    for side in (-1, 1):
        # earth banked up the arch to where the sandbag courses begin
        prof = [(radius * 0.72, 1.3), (radius + 1.2, 0.9), (radius + 4.2, 0.0), (radius + 6.0, -0.4)]
        v = []
        for y in (-length / 2 - 0.5, length / 2 + 0.5):
            for (r, z) in prof:
                v.append((side * r, y, z))
        f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]
        mound = W.mesh_object(f'BunkerFlank{side:+d}', v, [ff if side > 0 else ff[::-1] for ff in f], earth, collection)
        mound.parent = root
    # sandbag courses over the shoulders of the arch
    for side in (-1, 1):
        for k in range(-8, 9):
            for j in range(4):
                a = math.radians(48 + j * 11)
                bag = _part('cube', collection, root, sand, size=1.0,
                            location=(side * (radius + 0.2) * math.cos(a), k * 1.0 + 0.5 * (j % 2),
                                      -1.6 + (radius + 0.2) * math.sin(a)))
                bag.scale = (0.75, 0.9, 0.26)
                bag.rotation_euler.y = side * (a - math.pi / 2)
    end_wall = _part('cube', collection, root, sand, size=1.0, location=(0, -length / 2 - 0.4, 0.2))
    end_wall.scale = (radius * 2.2, 0.9, 3.4)
    # entrance at the near gable: a sloped cut with log steps and a dark door
    door_y = length / 2 + 0.2
    dark = _mat('Doorway', (0.01, 0.008, 0.006), 1.0)
    frame_l = _part('cylinder', collection, root, wood, vertices=8, radius=0.14, depth=2.4, location=(-0.85, door_y, -0.4))
    frame_r = _part('cylinder', collection, root, wood, vertices=8, radius=0.14, depth=2.4, location=(0.85, door_y, -0.4))
    lintel = _part('cylinder', collection, root, wood, vertices=8, radius=0.15, depth=2.1, location=(0, door_y, 0.85))
    lintel.rotation_euler.y = math.pi / 2
    opening = _part('plane', collection, root, dark, size=1.0, location=(0, door_y - 0.1, -0.4))
    opening.scale = (1.6, 1.0, 2.4)
    opening.rotation_euler.x = math.pi / 2
    gable = _part('cube', collection, root, sand, size=1.0, location=(0, door_y + 0.1, 1.6))
    gable.scale = (radius * 2.0, 0.8, 1.6)
    for s in (-1, 1):
        cheek = _part('cube', collection, root, sand, size=1.0, location=(s * 2.2, door_y + 0.5, -0.1))
        cheek.scale = (2.4, 0.9, 2.2)
    for k in range(5):
        step = _part('cylinder', collection, root, wood, vertices=8, radius=0.12, depth=1.8,
                     location=(0, door_y + 0.8 + k * 0.7, -1.55 + k * 0.38))
        step.rotation_euler.y = math.pi / 2
    ramp_v = [(-1.0, door_y + 0.4, -1.65), (1.0, door_y + 0.4, -1.65), (1.0, door_y + 4.4, 0.1), (-1.0, door_y + 4.4, 0.1)]
    W.mesh_object('EntranceRamp', ramp_v, [(0, 1, 2, 3)], earth, collection).parent = root
    _part('cylinder', collection, root, wood, vertices=6, radius=0.05, depth=6.0, location=(2.0, -5.0, 5.4))
    bpy.context.view_layer.update()
    top = root.matrix_world @ Vector((0, 2.0, radius - 1.6 + 0.35))
    door = root.matrix_world @ Vector((0, door_y + 2.5, 0.0))
    return {'root': root, 'top': top, 'door': door, 'length': length, 'radius': radius}


# ---------------------------------------------------------- central sector
def runway_material():
    """Perforated steel planking laid over packed earth, scuffed and dusty."""
    mat = bpy.data.materials.new('Runway')
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N['Principled BSDF']
    W.set_input(bsdf, ['Roughness'], 0.7)
    W.set_input(bsdf, ['Metallic'], 0.25)
    coord = N.new('ShaderNodeTexCoord')
    bricks = N.new('ShaderNodeTexBrick')
    bricks.inputs['Scale'].default_value = 1.0
    bricks.inputs['Brick Width'].default_value = 3.0
    bricks.inputs['Row Height'].default_value = 0.38
    bricks.inputs['Mortar Size'].default_value = 0.03
    bricks.inputs['Color1'].default_value = (0.16, 0.15, 0.12, 1)
    bricks.inputs['Color2'].default_value = (0.13, 0.125, 0.10, 1)
    bricks.inputs['Mortar'].default_value = (0.08, 0.07, 0.05, 1)
    L.new(coord.outputs['Object'], bricks.inputs['Vector'])
    dust = N.new('ShaderNodeTexNoise')
    dust.inputs['Scale'].default_value = 0.08
    dust.inputs['Detail'].default_value = 6
    L.new(coord.outputs['Object'], dust.inputs['Vector'])
    mix = N.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    L.new(dust.outputs['Fac'], mix.inputs['Factor'])
    L.new(bricks.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (0.27, 0.19, 0.11, 1)
    L.new(mix.outputs[2], bsdf.inputs['Base Color'])
    return mat


def build_central(collection, parked=3):
    """The runway, parked transports, the command bunker and a few dugouts."""
    (x0, y0), (x1, y1) = W.AIRSTRIP
    strip = W.primitive('plane', collection, size=1.0, location=(x0, (y0 + y1) / 2, 3.47))
    strip.scale = (W.AIRSTRIP_HALF_W * 1.7, (y1 - y0), 1)
    bpy.ops.object.select_all(action='DESELECT')
    strip.select_set(True)
    bpy.context.view_layer.objects.active = strip
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    W.with_material(strip, runway_material())
    planes = []
    for i in range(parked):
        x, y = x0 + W.AIRSTRIP_HALF_W + 16.0, -20.0 + i * 34.0
        root, props, _ = transport(collection, f'Parked{i}', gear=True)
        root.location = (x, y, 3.4 + 2.38)
        root.rotation_euler = (math.radians(11.5), 0, math.radians(-115 + 12 * i))
        planes.append(root)
    cx, cy = W.COMMAND
    bunker = command_bunker(collection, (cx, cy), math.radians(-90), 3.4)
    rng = np.random.default_rng(21)
    earth = W.raw_earth('BunkerEarth', (0.24, 0.15, 0.08))
    for k in range(9):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(26, 60)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        if abs(x - x0) < W.AIRSTRIP_HALF_W + 25:
            continue
        mound = W.primitive('uv_sphere', collection, segments=16, ring_count=8, radius=1.0, location=(x, y, 3.0))
        mound.scale = (rng.uniform(3, 5), rng.uniform(2.5, 4), 1.6)
        mound.rotation_euler.z = rng.uniform(0, math.pi)
        W.with_material(mound, earth)
    return {'strip': strip, 'planes': planes, 'bunker': bunker}
