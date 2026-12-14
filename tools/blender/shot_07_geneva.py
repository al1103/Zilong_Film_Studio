"""Shot 07, the turning point toward Geneva: dawn over a quiet valley.

Action: the morning after. Mist lies on the valley floor, the last smoke
thins out over the outpost and the camp, and the sun climbs over the
eastern ridge. The camera pulls back and rises from the outpost hill to a
wide view of the whole valley, leaving the upper part of the frame to the
sky for the closing title.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbp_props as P  # noqa: E402
import dbp_world as W  # noqa: E402
import shot_common as C  # noqa: E402

LAST = 90
SUN_AZ = 80.0
SUN_EL = (2.0, 15.0)


def sun_glow(sky):
    """Add a sun disc and halo to the sky shader that follows the sun."""
    nt = sky['world'].node_tree
    N, L = nt.nodes, nt.links
    bg = N['Background']
    coord = next(n for n in N if n.bl_idname == 'ShaderNodeTexCoord')
    old = bg.inputs['Color'].links[0].from_socket
    dot = N.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    L.new(coord.outputs['Generated'], dot.inputs[0])
    clamp = N.new('ShaderNodeMath')
    clamp.operation = 'MAXIMUM'
    clamp.inputs[1].default_value = 0.0
    L.new(dot.outputs['Value'], clamp.inputs[0])
    halo = N.new('ShaderNodeMath')
    halo.operation = 'POWER'
    halo.inputs[1].default_value = 60.0
    L.new(clamp.outputs[0], halo.inputs[0])
    disc = N.new('ShaderNodeMath')
    disc.operation = 'POWER'
    disc.inputs[1].default_value = 4000.0
    L.new(clamp.outputs[0], disc.inputs[0])
    total = N.new('ShaderNodeMath')
    total.operation = 'MULTIPLY_ADD'
    total.inputs[1].default_value = 30.0
    L.new(disc.outputs[0], total.inputs[0])
    L.new(halo.outputs[0], total.inputs[2])
    tint = N.new('ShaderNodeMix')
    tint.data_type = 'RGBA'
    tint.blend_type = 'ADD'
    L.new(total.outputs[0], tint.inputs['Factor'])
    L.new(old, tint.inputs[6])
    tint.inputs[7].default_value = (1.0, 0.62, 0.32, 1)
    L.new(tint.outputs[2], bg.inputs['Color'])
    return dot.inputs[1]


def mist(collection):
    """A low layer of morning mist over the valley floor."""
    obj = W.primitive('cube', collection, size=1.0, location=(0.0, 0.0, 7.0))
    obj.name = 'Mist'
    obj.scale = (W.VALLEY_AX * 2.4, W.VALLEY_AY * 2.4, 14.0)
    mat = bpy.data.materials.new('MistMat')
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    N.remove(N['Principled BSDF'])
    vol = N.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.88, 0.86, 0.84, 1)
    coord = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(coord.outputs['Object'], sep.inputs[0])
    # thicker near the ground, patchy
    fall = N.new('ShaderNodeMapRange')
    fall.inputs['From Min'].default_value = -0.5
    fall.inputs['From Max'].default_value = 0.5
    fall.inputs['To Min'].default_value = 1.0
    fall.inputs['To Max'].default_value = 0.0
    L.new(sep.outputs['Z'], fall.inputs['Value'])
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 6.0
    noise.inputs['Detail'].default_value = 3.0
    L.new(coord.outputs['Object'], noise.inputs['Vector'])
    patch = N.new('ShaderNodeMapRange')
    patch.inputs['From Min'].default_value = 0.4
    patch.inputs['From Max'].default_value = 0.65
    L.new(noise.outputs['Fac'], patch.inputs['Value'])
    mul = N.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    L.new(fall.outputs['Result'], mul.inputs[0])
    L.new(patch.outputs['Result'], mul.inputs[1])
    dens = N.new('ShaderNodeMath')
    dens.operation = 'MULTIPLY'
    dens.inputs[1].default_value = 0.07
    L.new(mul.outputs[0], dens.inputs[0])
    L.new(dens.outputs[0], vol.inputs['Density'])
    # the mist slowly thins as the sun comes up
    for f, v in ((1, 0.07), (LAST, 0.04)):
        dens.inputs[1].default_value = v
        dens.inputs[1].keyframe_insert('default_value', frame=f)
    L.new(vol.outputs['Volume'], N['Material Output'].inputs['Volume'])
    obj.data.materials.append(mat)
    return obj


def build():
    W.clear_scene()
    scene = bpy.context.scene
    world = W.new_collection('World')
    W.build_valley(world)
    sky = W.build_sky_and_light(sun_elevation=SUN_EL[0], sun_azimuth=SUN_AZ, fog=0.0005, palette='dawn')
    W.set_trench_progress(1.0)
    action = W.new_collection('Action')
    P.build_central(action)
    mist(action)

    # the sun climbs; its disc in the sky follows the light
    sun_dir = sun_glow(sky)
    sun = sky['sun']
    sun.rotation_mode = 'QUATERNION'
    prev = None
    for f in range(1, LAST + 1, 3):
        u = (f - 1) / (LAST - 1)
        el = SUN_EL[0] + (SUN_EL[1] - SUN_EL[0]) * u
        q = W.sun_rotation(el, SUN_AZ).to_quaternion()
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        sun.rotation_quaternion = prev = q
        sun.keyframe_insert('rotation_quaternion', frame=f)
        e, a = math.radians(el), math.radians(SUN_AZ)
        sun_dir.default_value = (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
        sun_dir.keyframe_insert('default_value', frame=f)
        sun.data.energy = 1.5 + 3.0 * u
        sun.data.keyframe_insert('energy', frame=f)
    sky['drift'].default_value = 0.0
    sky['drift'].keyframe_insert('default_value', frame=1)
    sky['drift'].default_value = 0.4
    sky['drift'].keyframe_insert('default_value', frame=LAST)

    # the last smoke thinning over the outpost and the camp
    kx, ky = W.KNOLL
    for i, (x, y, hgt, wid) in enumerate(((kx + 4, ky + 2, 45.0, 14.0), (W.COMMAND[0] - 10, W.COMMAND[1] + 6, 40.0, 12.0),
                                         (180.0, 80.0, 35.0, 10.0))):
        plume = W.smoke_plume(action, f'LastSmoke{i}', (x, y, W.h1(x, y)), -80, LAST + 40, hgt, wid,
                              color=(0.84, 0.80, 0.76), drift=(12.0, 8.0), density=0.4, seed=float(i * 5))
        dens = plume.active_material.node_tree.nodes['Density'].inputs[1]
        dens.keyframe_insert('default_value', frame=1)
        dens.default_value *= 0.3
        dens.keyframe_insert('default_value', frame=LAST)

    # camera: from beside the outpost hill, back and up over the valley
    path = [
        (1, (kx + 5.0, ky - 72.0, 48.0), (kx + 30.0, ky + 420.0, 46.0), 24.0),
        (45, (kx - 8.0, ky - 140.0, 80.0), (kx + 40.0, ky + 520.0, 40.0), 22.0),
        (LAST, (kx - 25.0, ky - 250.0, 150.0), (kx + 50.0, ky + 620.0, 40.0), 20.0),
    ]
    C.camera_rig(path)
    scene['volumetric_end'] = 2500.0
    return scene


if __name__ == '__main__':
    C.run(build, LAST, 'shot07')
