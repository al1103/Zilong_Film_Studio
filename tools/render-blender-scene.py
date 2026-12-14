import bpy
import json
import math
import os
import sys
from mathutils import Vector

# The rigged soldier shared with the hand-built shots (tools/blender/dbp_figure.py).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
FIGURES = "rigged"
_FIGURE_MODULE = None


def figure_module():
    global _FIGURE_MODULE
    if _FIGURE_MODULE is None:
        import dbp_figure
        _FIGURE_MODULE = dbp_figure
    return _FIGURE_MODULE


def clamp01(value):
    return max(0.0, min(1.0, value))


def parse_arguments():
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 2:
        raise RuntimeError("Expected scene JSON and output directory after --")
    with open(args[0], encoding="utf-8") as source:
        return json.load(source), args[1]


def material(name, color, metallic=0.0, roughness=0.78, emission=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, alpha)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        if hasattr(mat, "surface_render_method"):  # Blender 4.2+
            mat.surface_render_method = "BLENDED"
        else:
            mat.blend_method = "BLEND"
    if "Emission Color" in shader.inputs:
        shader.inputs["Emission Color"].default_value = (*color, 1.0)
        shader.inputs["Emission Strength"].default_value = emission
    return mat


def add_cube(name, location, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("soft edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("weighted normals", "WEIGHTED_NORMAL")
    return obj


def add_sphere(name, location, scale, mat, subdivisions=1, smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    shader = mat.node_tree.nodes.get("Principled BSDF") if mat.use_nodes else None
    if shader and shader.inputs.get("Alpha") and shader.inputs["Alpha"].default_value < 1.0 and hasattr(obj, "visible_shadow"):
        obj.visible_shadow = False
    if smooth:
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
    return obj


def add_cylinder(name, location, radius, depth, mat, vertices=8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_line(name, points, mat, radius=0.035):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (*co, 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def add_circle(name, center, radius, mat, z=0.02, segments=48, thickness=0.025):
    points = [
        (center[0] + math.cos(index * math.tau / segments) * radius,
         center[1] + math.sin(index * math.tau / segments) * radius,
         z)
        for index in range(segments + 1)
    ]
    return add_line(name, points, mat, thickness)


def terrain_height(x, y):
    left_ridge = -6.6 + 0.14 * y + 0.65 * math.sin(y * 0.32)
    right_ridge = 6.5 - 0.1 * y + 0.55 * math.sin(y * 0.27 + 1.0)
    rear_ridge = 8.8 + 1.1 * math.sin(x * 0.29)
    left_peak = 2.6 + 0.75 * math.sin(y * 0.72) + 0.3 * math.sin(y * 1.85)
    right_peak = 2.35 + 0.7 * math.sin(y * 0.63 + 1.1) + 0.25 * math.cos(y * 1.7)
    left_mass = left_peak * math.exp(-((abs(x - left_ridge)) / 2.0) ** 1.45)
    right_mass = right_peak * math.exp(-((abs(x - right_ridge)) / 1.9) ** 1.4)
    rear_mass = 2.3 * math.exp(-((abs(y - rear_ridge)) / 1.85) ** 1.35)
    side_rise = max(0.0, abs(x) - 4.2) ** 1.1 * 0.12
    folds = math.sin(x * 0.54 + math.sin(y * 0.22)) * 0.28 + math.sin(y * 0.72 - x * 0.18) * 0.12
    rock_folds = math.sin(x * 1.7 + y * 2.2) * math.sin(x * 0.6 - y * 1.8) * 0.085
    rock_folds += math.cos(y * 2.1 + x * 0.4) * 0.045
    valley = math.sin(x * 0.7) * 0.055 + math.cos(y * 0.75) * 0.045
    return -0.18 + left_mass + right_mass + rear_mass + side_rise + folds + rock_folds + valley


def add_mesh_object(name, vertices, faces, mat, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if smooth:
        for polygon in mesh.polygons:
            polygon.use_smooth = True
    return obj


def add_sculpted_terrain(mats):
    add_cube("diorama terrain foundation", (0, 0, -2.0), (20.2, 27.2, 1.5), mats["earth"], 0.16)
    divisions_x, divisions_y = 56, 84
    span_x, span_y = 20.0, 27.0
    vertices = []
    faces = []
    heights = []
    for row in range(divisions_y + 1):
        y = -span_y / 2 + span_y * row / divisions_y
        for column in range(divisions_x + 1):
            x = -span_x / 2 + span_x * column / divisions_x
            z = terrain_height(x, y)
            vertices.append((x, y, z))
            heights.append(z)
    row_size = divisions_x + 1
    for row in range(divisions_y):
        for column in range(divisions_x):
            a = row * row_size + column
            if (row + column) % 2:
                faces.extend([(a, a + 1, a + row_size),
                              (a + 1, a + row_size + 1, a + row_size)])
            else:
                faces.extend([(a, a + 1, a + row_size + 1),
                              (a, a + row_size + 1, a + row_size)])
    terrain_material = bpy.data.materials.new("blended valley terrain")
    terrain_material.diffuse_color = tuple(mats["ground"].diffuse_color)
    terrain_material.use_nodes = True
    terrain_shader = terrain_material.node_tree.nodes.get("Principled BSDF")
    terrain_shader.inputs["Roughness"].default_value = 0.92
    vertex_colors = terrain_material.node_tree.nodes.new("ShaderNodeVertexColor")
    vertex_colors.layer_name = "TerrainTint"
    terrain_material.node_tree.links.new(vertex_colors.outputs["Color"], terrain_shader.inputs["Base Color"])
    terrain_coordinates = terrain_material.node_tree.nodes.new("ShaderNodeTexCoord")
    terrain_noise = terrain_material.node_tree.nodes.new("ShaderNodeTexNoise")
    terrain_noise.inputs["Scale"].default_value = 4.5
    terrain_noise.inputs["Detail"].default_value = 5.0
    terrain_noise.inputs["Roughness"].default_value = 0.72
    terrain_material.node_tree.links.new(terrain_coordinates.outputs["Object"], terrain_noise.inputs["Vector"])
    terrain_bump = terrain_material.node_tree.nodes.new("ShaderNodeBump")
    terrain_bump.inputs["Strength"].default_value = 0.22
    terrain_bump.inputs["Distance"].default_value = 0.12
    terrain_material.node_tree.links.new(terrain_noise.outputs["Fac"], terrain_bump.inputs["Height"])
    terrain_material.node_tree.links.new(terrain_bump.outputs["Normal"], terrain_shader.inputs["Normal"])

    mesh = bpy.data.meshes.new("sculpted valley terrain")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(terrain_material)
    mesh.update()
    tint = mesh.color_attributes.new(name="TerrainTint", type="FLOAT_COLOR", domain="POINT")
    ground = mats["ground"].diffuse_color
    ridge = mats["hill"].diffuse_color
    for index, height in enumerate(heights):
        mix = clamp01((height + 0.25) / 2.0)
        mix = mix * mix * (3 - 2 * mix)
        tint.data[index].color = tuple(ground[channel] * (1 - mix) + ridge[channel] * mix for channel in range(3)) + (1.0,)
    terrain = bpy.data.objects.new("sculpted valley terrain", mesh)
    bpy.context.collection.objects.link(terrain)
    for polygon in mesh.polygons:
        polygon.use_smooth = False


def add_low_poly_tree(mats, x, y, z, scale, index):
    segments = 6
    trunk_vertices = []
    for height, radius in [(0.0, 0.1 * scale), (0.65 * scale, 0.07 * scale)]:
        for segment in range(segments):
            angle = math.tau * segment / segments + index * 0.37
            trunk_vertices.append((x + math.cos(angle) * radius,
                                   y + math.sin(angle) * radius, z + height))
    trunk_faces = []
    for segment in range(segments):
        nxt = (segment + 1) % segments
        trunk_faces.append((segment, nxt, segments + nxt, segments + segment))
    add_mesh_object("angular pine trunk", trunk_vertices, trunk_faces, mats["wood"])

    foliage_vertices = []
    levels = [(0.34, 0.46), (0.64, 0.31), (0.84, 0.19), (1.12, 0.0)]
    for level, (height, radius) in enumerate(levels):
        for segment in range(segments):
            angle = math.tau * segment / segments + index * 0.37
            jitter = 1.0 + 0.12 * math.sin(segment * 2.1 + index + level)
            foliage_vertices.append((x + math.cos(angle) * radius * scale * jitter,
                                     y + math.sin(angle) * radius * scale * jitter,
                                     z + height * scale))
    foliage_faces = []
    for level in range(len(levels) - 1):
        for segment in range(segments):
            a = level * segments + segment
            b = level * segments + (segment + 1) % segments
            foliage_faces.append((a, b, b + segments, a + segments))
    foliage_faces.append(tuple(range((len(levels) - 1) * segments, len(levels) * segments)))
    add_mesh_object("faceted pine crown", foliage_vertices, foliage_faces, mats["canopy"])


def add_valley_forest(mats):
    index = 0
    for row, y in enumerate((-8.0, -6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0, 8.0, 10.5)):
        for side in (-1, 1):
            x = side * (6.5 + 0.8 * math.sin(row * 1.7 + side))
            scale = 0.52 + 0.12 * ((row + side) % 4)
            add_low_poly_tree(mats, x, y, terrain_height(x, y), scale, index)
            index += 1
    for row, x in enumerate((-4.8, -3.0, -1.2, 0.8, 2.7, 4.6)):
        y = 9.6 + 0.4 * math.sin(row * 1.4)
        scale = 0.72 + 0.17 * (row % 3)
        add_low_poly_tree(mats, x, y, terrain_height(x, y), scale, index + row)


def add_blueprint_base(mats):
    add_cube("cyanotype map board", (0, 0, -0.42), (18, 23, 0.35), mats["ground"], 0.04)
    for x in range(-8, 9):
        add_line("map grid vertical", [(x, -10.5, -0.23), (x, 10.5, -0.23)], mats["grid"], 0.009 if x % 5 else 0.018)
    for y in range(-10, 11):
        add_line("map grid horizontal", [(-8.5, y, -0.23), (8.5, y, -0.23)], mats["grid"], 0.009 if y % 5 else 0.018)
    for center, base_radius in [((-5.2, 5.8), 2.5), ((5.4, 5.2), 2.9), ((-6.0, -1.2), 2.0), ((6.1, -2.0), 2.35)]:
        for layer in range(4):
            radius = base_radius + layer * 0.68
            points = []
            for index in range(65):
                angle = index * math.tau / 64
                wobble = 1.0 + 0.08 * math.sin(angle * 3 + layer) + 0.035 * math.cos(angle * 5 - layer)
                points.append((center[0] + math.cos(angle) * radius * wobble,
                               center[1] + math.sin(angle) * radius * 0.72 * wobble,
                               -0.17 + layer * 0.006))
            add_line("terrain contour", points, mats["line"], 0.018 if layer % 2 else 0.026)
    add_line("map boundary", [(-8.4, -10.4, -0.14), (-8.4, 10.4, -0.14), (8.4, 10.4, -0.14), (8.4, -10.4, -0.14), (-8.4, -10.4, -0.14)], mats["edge"], 0.034)


def add_blueprint_fort(mats, center=(0.0, 1.0), scale=1.0):
    x, y = center
    add_line("fort perimeter", [(x - 2.0 * scale, y - 1.3 * scale, 0.02),
                                (x - 1.25 * scale, y - 1.75 * scale, 0.02),
                                (x + 1.5 * scale, y - 1.45 * scale, 0.02),
                                (x + 2.0 * scale, y + 0.4 * scale, 0.02),
                                (x + 1.0 * scale, y + 1.6 * scale, 0.02),
                                (x - 1.75 * scale, y + 1.25 * scale, 0.02),
                                (x - 2.0 * scale, y - 1.3 * scale, 0.02)], mats["edge"], 0.045)
    for index, (dx, dy) in enumerate([(-1.0, -0.35), (0.25, 0.55), (1.0, -0.55)]):
        px, py = x + dx * scale, y + dy * scale
        add_line(f"bunker plan {index}", [(px - 0.42 * scale, py - 0.32 * scale, 0.08),
                                          (px + 0.42 * scale, py - 0.32 * scale, 0.08),
                                          (px + 0.42 * scale, py + 0.32 * scale, 0.08),
                                          (px - 0.42 * scale, py + 0.32 * scale, 0.08),
                                          (px - 0.42 * scale, py - 0.32 * scale, 0.08)], mats["accent"], 0.038)
        add_line(f"bunker axis {index}", [(px - 0.22 * scale, py, 0.09), (px + 0.22 * scale, py, 0.09)], mats["edge"], 0.02)
    add_circle("fort reference ring", (x, y), 2.55 * scale, mats["line"], 0.01, 56, 0.018)


def add_blueprint_scene(plan, profile, progress, engine, samples):
    scene, camera, mats = setup_scene(profile, engine, samples)
    action = plan.get("action", "campaign")
    add_blueprint_base(mats)
    fort_center = (0.0, 1.6)
    add_blueprint_fort(mats, fort_center, 0.84)

    if action == "opening":
        center = (-0.8, 1.1)
        for index in range(4):
            radius = 0.45 + index * 0.42 + progress * 0.48
            add_circle(f"opening pulse {index}", center, radius, mats["accent"], 0.16 + index * 0.005, 56, 0.035)
        add_line("opening approach", [(-7.2, -5.0, 0.1), (-4.8, -3.5, 0.1), (-2.6, -1.0, 0.1), (center[0], center[1], 0.1)], mats["accent"], 0.05)
    elif action == "air-supply":
        path = [(-7.5, 7.5, 0.12), (-4.3, 5.6, 0.12), (-1.0, 4.1, 0.12), (2.0, 2.8, 0.12), (6.0, 1.0, 0.12)]
        add_line("air route", path, mats["accent"], 0.045)
        x = -6.2 + 12.2 * progress
        add_line("aircraft glyph", [(x - 0.7, 6.4 - progress * 4.2, 0.2), (x, 6.4 - progress * 4.2, 0.2), (x + 0.75, 6.4 - progress * 4.2, 0.2)], mats["edge"], 0.11)
        add_line("aircraft wings", [(x - 0.12, 5.9 - progress * 4.2, 0.2), (x - 0.12, 6.9 - progress * 4.2, 0.2)], mats["edge"], 0.085)
        drop_center = (x, 4.4 - progress * 4.2)
        add_circle("supply drop marker", drop_center, 0.56, mats["accent"], 0.22, 40, 0.05)
        add_line("drop cords", [(x, drop_center[1] - 0.5, 0.18), (x, drop_center[1] - 1.2, 0.18)], mats["edge"], 0.035)
    elif action == "duration":
        add_line("campaign timeline", [(-7.2, -7.0, 0.14), (7.2, -7.0, 0.14)], mats["edge"], 0.045)
        for tick in range(56):
            x = -7.0 + tick * 14.0 / 55
            height = 0.55 if tick % 7 == 0 else 0.26
            color = mats["accent"] if tick < round(56 * progress) else mats["edge"]
            add_line(f"day tick {tick + 1}", [(x, -7.0, 0.17), (x, -7.0 + height, 0.17)], color, 0.04)
        add_line("timeline date range", [(-7.2, -8.1, 0.13), (7.2, -8.1, 0.13)], mats["grid"], 0.025)
    elif action == "trench-advance":
        routes = [
            [(-7.2, -4.0, 0.13), (-5.4, -3.4, 0.13), (-4.8, -2.4, 0.13), (-3.0, -2.1, 0.13), (-2.0, -0.7, 0.13), (-0.9, -0.2, 0.13)],
            [(7.2, 5.7, 0.13), (5.2, 5.1, 0.13), (4.3, 3.9, 0.13), (2.7, 3.4, 0.13), (1.7, 2.1, 0.13), (0.9, 1.8, 0.13)],
            [(-7.2, 2.6, 0.13), (-5.8, 1.8, 0.13), (-4.6, 2.2, 0.13), (-3.4, 1.1, 0.13), (-2.6, 1.2, 0.13)],
        ]
        for route_index, route in enumerate(routes):
            count = max(2, math.ceil(len(route) * progress))
            add_line(f"approach trench {route_index}", route[:count], mats["accent"], 0.07)
        add_blueprint_fort(mats, fort_center, 0.72)
    elif action == "command-post":
        add_line("command room plan", [(-4.0, -4.3, 0.15), (4.0, -4.3, 0.15), (4.0, 3.0, 0.15), (-4.0, 3.0, 0.15), (-4.0, -4.3, 0.15)], mats["edge"], 0.055)
        add_line("command table plan", [(-1.9, -1.4, 0.2), (1.9, -1.4, 0.2), (1.9, 1.3, 0.2), (-1.9, 1.3, 0.2), (-1.9, -1.4, 0.2)], mats["accent"], 0.045)
        for index, x in enumerate((-2.7, 2.7)):
            add_cube(f"radio plan symbol {index}", (x, 0.0, 0.13), (0.64, 0.75, 0.18), mats["structure"], 0.02)
            add_circle(f"radio dial symbol {index}", (x, 0.0), 0.24, mats["edge"], 0.24, 24, 0.025)
    elif action == "capture":
        center = (0.0, 1.2)
        add_circle("capture perimeter", center, 2.8, mats["accent"], 0.18, 64, 0.045)
        add_circle("capture center", center, 0.72 + 0.2 * math.sin(progress * math.pi), mats["accent"], 0.22, 48, 0.06)
        add_line("capture crosshair horizontal", [(-1.25, 1.2, 0.23), (1.25, 1.2, 0.23)], mats["edge"], 0.035)
        add_line("capture crosshair vertical", [(0, -0.05, 0.23), (0, 2.45, 0.23)], mats["edge"], 0.035)
    elif action == "negotiation":
        add_circle("conference schematic", (0, -2.1), 2.25, mats["edge"], 0.18, 64, 0.045)
        for index in range(6):
            angle = index * math.tau / 6
            x, y = math.cos(angle) * 3.0, -2.1 + math.sin(angle) * 3.0
            add_cube(f"delegate seat {index}", (x, y, 0.02), (0.42, 0.42, 0.18), mats["accent"], 0.02)
        add_line("peace route", [(-4.5, -0.2, 0.18), (-2.8, -0.8, 0.18), (-1.3, -1.6, 0.18)], mats["accent"], 0.055)

    camera.location.x = -profile["camera"]["travel"] * 0.5 + profile["camera"]["travel"] * progress
    camera.location.y = -0.5 * math.sin(progress * math.pi)
    camera.rotation_euler = (0, 0, 0)
    scene.frame_set(1)
    return scene


def resolve_engine(engine):
    """EEVEE is BLENDER_EEVEE_NEXT on Blender 4.2 to 4.x and BLENDER_EEVEE again from 5.0."""
    available = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if engine in available:
        return engine
    for alias in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if engine.startswith("BLENDER_EEVEE") and alias in available:
            return alias
    return "CYCLES"


def setup_scene(profile, engine, samples):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    if _FIGURE_MODULE is not None:
        _FIGURE_MODULE._CACHE.clear()  # its cached meshes are about to be removed
    for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
                       bpy.data.armatures, bpy.data.actions):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)
    scene = bpy.context.scene
    scene.render.engine = resolve_engine(engine)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 20
    scene.render.use_file_extension = True
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    is_blueprint = profile["visualLanguage"] == "campaign-map"
    scene.view_settings.view_transform = "Standard" if is_blueprint else "AgX"
    scene.view_settings.look = "Medium High Contrast" if is_blueprint else "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    world_color = tuple(profile["lighting"]["world"]) if is_blueprint else (0.075, 0.09, 0.11)
    scene.world.color = world_color
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (*world_color, 1.0)
    background.inputs["Strength"].default_value = 0.45 if is_blueprint else 0.72
    scene.render.fps = 30
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = samples

    if is_blueprint:
        colors = {
            "ground": (0.018, 0.12, 0.22), "hill": (0.025, 0.27, 0.42),
            "edge": (0.62, 0.9, 0.96), "accent": (0.98, 0.42, 0.19),
            "structure": (0.04, 0.3, 0.43), "dark": (0.01, 0.06, 0.11),
            "grid": (0.06, 0.3, 0.4),
        }
    else:
        colors = {
            "ground": (0.075, 0.12, 0.085), "hill": (0.18, 0.22, 0.14),
            "edge": (0.62, 0.55, 0.4), "accent": (0.92, 0.36, 0.12),
            "structure": (0.28, 0.23, 0.17), "dark": (0.035, 0.042, 0.038),
            "grid": (0.1, 0.16, 0.16),
        }
    material_profile = profile["materials"]
    emissive = 0.2 if is_blueprint else 0.0
    mats = {key: material(key, color, roughness=material_profile["roughness"], emission=emissive) for key, color in colors.items()}
    mats["metal"] = material("metal", (0.28, 0.34, 0.35), material_profile["metallic"], 0.42)
    mats["light"] = material("light", (0.78, 0.72, 0.58), 0.1, 0.5)
    mats["earth"] = material("earth", (0.16, 0.12, 0.078))
    mats["wood"] = material("wood", (0.3, 0.21, 0.13))
    mats["paper"] = material("paper", (0.72, 0.68, 0.54))
    mats["line"] = material("line", (0.68, 0.88, 0.88) if is_blueprint else (0.32, 0.28, 0.22), roughness=0.9, emission=0.22 if is_blueprint else 0.0)
    mats["canopy"] = material("pine canopy", (0.055, 0.1, 0.055), roughness=0.94)
    mats["smoke"] = material("smoke", (0.29, 0.32, 0.31), roughness=1.0, alpha=0.22)
    mats["flare"] = material("flare", (1.0, 0.45, 0.13), roughness=0.5, emission=2.0)

    bpy.ops.object.light_add(type="AREA", location=(0, -8, 12))
    key = bpy.context.object
    key.data.energy = profile["lighting"]["keyEnergy"]
    key.data.shape = "DISK"
    key.data.size = 9
    key.rotation_euler = (math.radians(28), 0, math.radians(-12))
    bpy.ops.object.light_add(type="AREA", location=(5, 4, 8))
    fill = bpy.context.object
    fill.data.energy = profile["lighting"]["fillEnergy"]
    fill.data.size = 8
    if not is_blueprint:
        bpy.ops.object.light_add(type="AREA", location=(-8, 6, 10))
        rim = bpy.context.object
        rim.data.energy = 1100
        rim.data.color = (1.0, 0.63, 0.35)
        rim.data.size = 6

    blueprint_camera = profile["camera"]["projection"] == "ORTHO"
    camera_location = (0, 0, 28) if blueprint_camera else (10, -18, 14)
    bpy.ops.object.camera_add(location=camera_location)
    camera = bpy.context.object
    camera.data.type = profile["camera"]["projection"]
    if blueprint_camera:
        camera.data.ortho_scale = profile["camera"]["orthoScale"]
        direction = Vector((0, 0, 0)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    else:
        camera.data.lens = profile["camera"]["focalLength"]
        direction = Vector((0, 0, 0.7)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    scene.render.image_settings.file_format = "PNG"
    return scene, camera, mats


def add_valley(mats, detailed=True):
    add_sculpted_terrain(mats)
    if detailed:
        for x in range(-8, 9, 2):
            add_line("terrain contour", [(x, -4.5, 0.02), (x + 0.25, -2.7, 0.04), (x, -1.2, 0.02)], mats["earth"], 0.014)


def add_bunker(mats, x, y, z, size, name):
    sx, sy, height = size
    add_cube(f"{name} foundation", (x, y, z + 0.09), (sx + 0.22, sy + 0.2, 0.18), mats["dark"], 0.035)
    vertices = [
        (-sx / 2, -sy / 2, z + 0.12), (sx / 2, -sy / 2, z + 0.12),
        (sx / 2, sy / 2, z + 0.12), (-sx / 2, sy / 2, z + 0.12),
        (-sx * 0.38, -sy * 0.36, z + height * 0.76), (sx * 0.38, -sy * 0.36, z + height * 0.76),
        (sx * 0.38, sy * 0.36, z + height * 0.76), (-sx * 0.38, sy * 0.36, z + height * 0.76),
    ]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    body = add_mesh_object(name, vertices, faces, mats["structure"])
    body.location.x = x
    body.location.y = y
    add_cube(f"{name} roof slab", (x, y, z + height * 0.79), (sx * 0.88, sy * 0.83, 0.16), mats["earth"], 0.035)
    add_cube(f"{name} firing slit", (x, y - sy * 0.43, z + height * 0.46), (sx * 0.38, 0.035, 0.075), mats["dark"], 0.012)
    add_cube(f"{name} entrance", (x + sx * 0.28, y + sy * 0.505, z + 0.3), (sx * 0.19, 0.035, 0.32), mats["dark"], 0.025)
    return body


def add_trench_ribbon(mats, points, progress=1.0, width=0.52):
    visible_count = max(2, min(len(points), math.ceil(len(points) * progress)))
    path = points[:visible_count]
    left_edge = []
    right_edge = []
    for index, (x, y) in enumerate(path):
        before = path[max(0, index - 1)]
        after = path[min(len(path) - 1, index + 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = max(0.001, math.hypot(dx, dy))
        nx, ny = -dy / length, dx / length
        z = terrain_height(x, y) + 0.035
        left_edge.append((x + nx * width * 0.5, y + ny * width * 0.5, z))
        right_edge.append((x - nx * width * 0.5, y - ny * width * 0.5, z))
    vertices = left_edge + right_edge
    count = len(path)
    faces = [(index, index + 1, count + index + 1, count + index) for index in range(count - 1)]
    add_mesh_object("cut trench floor", vertices, faces, mats["dark"])
    for edge in (left_edge, right_edge):
        berm = [(x, y, z + 0.04) for x, y, z in edge]
        add_line("raised trench parapet", berm, mats["earth"], width * 0.22)


def add_earthworks(mats, points, width=0.52, height=0.38):
    vertices = []
    faces = []
    for first, second in zip(points, points[1:]):
        x, y = first
        next_x, next_y = second
        dx, dy = next_x - x, next_y - y
        length = max(0.001, math.hypot(dx, dy))
        nx, ny = -dy / length, dx / length
        z, next_z = terrain_height(x, y) + 0.1, terrain_height(next_x, next_y) + 0.1
        start = len(vertices)
        vertices.extend([
            (x + nx * width * 0.5, y + ny * width * 0.5, z),
            (x + nx * width * 0.32, y + ny * width * 0.32, z + height),
            (x - nx * width * 0.32, y - ny * width * 0.32, z + height),
            (x - nx * width * 0.5, y - ny * width * 0.5, z),
            (next_x + nx * width * 0.5, next_y + ny * width * 0.5, next_z),
            (next_x + nx * width * 0.32, next_y + ny * width * 0.32, next_z + height),
            (next_x - nx * width * 0.32, next_y - ny * width * 0.32, next_z + height),
            (next_x - nx * width * 0.5, next_y - ny * width * 0.5, next_z),
        ])
        faces.extend([(start, start + 4, start + 5, start + 1),
                      (start + 1, start + 5, start + 6, start + 2),
                      (start + 2, start + 6, start + 7, start + 3),
                      (start + 3, start + 7, start + 4, start),
                      (start, start + 1, start + 2, start + 3),
                      (start + 4, start + 7, start + 6, start + 5)])
    add_mesh_object("raised earth rampart", vertices, faces, mats["earth"])


def add_smoke_plume(mats, center, progress, seed):
    x, y = center
    base_z = terrain_height(x, y) + 0.08
    levels = [0.0, 0.15, 0.32, 0.5, 0.68, 0.84, 1.0]
    radii = [0.18, 0.3, 0.48, 0.42, 0.54, 0.33, 0.08]
    segments = 16
    vertices = []
    faces = []
    for ring, t in enumerate(levels):
        drift_x = 0.38 * t * progress + math.sin(seed + t * 4.5) * 0.13
        drift_y = math.cos(seed * 0.7 + t * 3.2) * 0.12 * t
        radius = radii[ring] * (0.86 + progress * 0.2)
        for segment in range(segments):
            angle = segment * math.tau / segments
            irregularity = 1 + 0.16 * math.sin(angle * 3 + seed + ring) + 0.08 * math.cos(angle * 5 - seed)
            vertices.append((x + drift_x + math.cos(angle) * radius * irregularity,
                             y + drift_y + math.sin(angle) * radius * 0.72 * irregularity,
                             base_z + 0.15 + t * (1.4 + 0.65 * progress)))
    for ring in range(len(levels) - 1):
        for segment in range(segments):
            a = ring * segments + segment
            b = ring * segments + (segment + 1) % segments
            faces.append((a, b, b + segments, a + segments))
    plume = add_mesh_object("irregular windblown smoke", vertices, faces, mats["smoke"], smooth=True)
    if hasattr(plume, "visible_shadow"):
        plume.visible_shadow = False


def add_impact_flash(mats, x, y, progress):
    z = terrain_height(x, y) + 0.18
    reach = 0.35 + 0.22 * progress
    vertices = [
        (x, y, z + 0.32), (x, y, z - 0.32),
        (x - reach, y, z), (x + reach, y, z),
        (x, y - reach, z), (x, y + reach, z),
    ]
    faces = [(0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
             (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5)]
    add_mesh_object("angular impact flash", vertices, faces, mats["flare"])
    bpy.ops.object.light_add(type="POINT", location=(x, y, z + 0.25))
    light = bpy.context.object
    light.data.energy = 85 + 40 * progress
    light.data.color = (1.0, 0.38, 0.12)
    light.data.shadow_soft_size = 1.1


def add_fort(mats, scale=1.0):
    layout = [
        (-0.95 * scale, -0.4 * scale, (1.45 * scale, 1.1 * scale, 0.92 * scale), "west pillbox"),
        (0.72 * scale, 0.58 * scale, (1.72 * scale, 1.3 * scale, 1.04 * scale), "command bunker"),
        (1.58 * scale, -0.95 * scale, (1.02 * scale, 0.88 * scale, 0.76 * scale), "east firing post"),
    ]
    for dx, dy, size, name in layout:
        z = terrain_height(dx, dy) + 0.12
        add_bunker(mats, dx, dy, z, size, name)
    add_earthworks(mats, [(-2.4 * scale, -1.2 * scale), (-1.7 * scale, -1.85 * scale), (-0.8 * scale, -2.05 * scale)], width=0.44 * scale, height=0.19 * scale)
    add_earthworks(mats, [(1.5 * scale, -1.35 * scale), (2.15 * scale, -0.3 * scale), (1.8 * scale, 0.9 * scale)], width=0.44 * scale, height=0.19 * scale)
    add_trench_ribbon(mats, [(-4.8 * scale, -4.5 * scale), (-3.7 * scale, -3.9 * scale), (-3.3 * scale, -3.15 * scale), (-2.55 * scale, -2.8 * scale), (-2.0 * scale, -2.2 * scale)], width=0.42 * scale)


def add_trenches(mats, count=5, progress=1.0):
    paths = [
        [(-7, -4, -0.02), (-5, -3.2, 0.04), (-3, -3.6, 0.06), (-1, -2.2, 0.08), (0, -2.6, 0.08)],
        [(7, 3.8, -0.02), (5.4, 2.7, 0.04), (3.7, 3.2, 0.05), (2.1, 1.7, 0.08), (0.2, 2.3, 0.08)],
        [(-7, 1.2, -0.02), (-5.2, 0.5, 0.04), (-4.3, 1.4, 0.05), (-2.4, 0.8, 0.06)],
        [(7, -1.2, -0.02), (5.5, -0.2, 0.04), (4.1, -1.0, 0.05), (2.8, -0.25, 0.06)],
        [(-2, -6, -0.02), (-1, -4.5, 0.02), (-1.6, -3.3, 0.05)],
    ]
    for path in paths[:count]:
        add_trench_ribbon(mats, [(x, y) for x, y, _ in path], progress, width=0.62)


def add_flag(mats, pole_base, progress):
    x, y, z = pole_base
    add_cylinder("flag pole", (x, y, z + 1.55), 0.045, 3.1, mats["metal"], 8)
    width, height = 1.45, 0.88
    vertices = []
    columns, rows = 16, 8
    for row in range(rows + 1):
        v = row / rows
        for column in range(columns + 1):
            u = column / columns
            flutter = math.sin(u * math.pi * 3 - progress * math.pi * 2) * 0.07 * u
            vertices.append((x + 0.04 + width * u, y + flutter, z + 2.85 - height * v))
    faces = []
    for row in range(rows):
        for column in range(columns):
            index = row * (columns + 1) + column
            faces.append((index, index + 1, index + columns + 2, index + columns + 1))
    flag_material = material("flag red", (0.72, 0.035, 0.025), roughness=0.82)
    add_mesh_object("red victory flag", vertices, faces, flag_material, smooth=True)
    star_vertices = []
    center_x, center_z = x + 0.04 + width * 0.5, z + 2.85 - height * 0.5
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        radius = 0.24 if index % 2 == 0 else 0.105
        star_vertices.append((center_x + math.cos(angle) * radius, y - 0.012, center_z + math.sin(angle) * radius))
    star_vertices.append((center_x, y - 0.015, center_z))
    star_faces = [(10, index, (index + 1) % 10) for index in range(10)]
    star_material = material("flag star", (0.98, 0.76, 0.12), roughness=0.68, emission=0.18)
    add_mesh_object("yellow five-point flag star", star_vertices, star_faces, star_material)


def add_soldier(mats, location, scale=1.0, facing=0.0, pose="crouch", progress=0.0, index=0):
    """A soldier at work: the rigged figure, posed for this moment of the beat
    (a digger mid-stroke, a rifleman shifting his weight), or the old block
    silhouette when scenes.figures is "simple"."""
    if FIGURES != "rigged":
        return add_soldier_silhouette(mats, location, scale, facing, pose)
    F = figure_module()
    tool = "shovel" if pose == "crouch" else "rifle"
    rig = F.soldier(bpy.context.scene.collection, location, facing - math.pi / 2, f"Soldier{index}", tool, seed=index + 1)
    rig["root"].scale = (scale * 0.8,) * 3
    if pose == "crouch":
        F.dig_pose(rig, 1, (progress * 6.0 + index * 0.37) % 1.0)
    else:
        sway = math.sin(progress * math.tau * 2.0 + index)
        F.pose(rig, 1, spine=3 + 2 * sway, shoulders=(12 + 6 * sway, 10 - 6 * sway), hips=(2 * sway, -2 * sway),
               head=4 * sway)
    return rig["root"]


def add_soldier_silhouette(mats, location, scale=1.0, facing=0.0, pose="crouch"):
    x, y, z = location
    torso_height = 0.92 * scale
    torso = add_cube("generic soldier tunic", (x, y, z + torso_height * 0.82), (0.42 * scale, 0.3 * scale, torso_height), mats["dark"], 0.09 * scale)
    torso.rotation_euler[1] = math.radians(-12 if pose == "crouch" else 4)
    add_sphere("generic soldier head", (x, y, z + torso_height + 0.13 * scale), (0.17 * scale, 0.16 * scale, 0.19 * scale), mats["light"], 1)
    add_cube("generic soldier helmet", (x, y, z + torso_height + 0.29 * scale), (0.38 * scale, 0.3 * scale, 0.12 * scale), mats["earth"], 0.04 * scale)
    hip_z = z + torso_height * 0.45
    if pose == "crouch":
        leg_points = [((-0.12, 0.0), (-0.4, -0.22)), ((0.12, 0.0), (0.38, -0.28))]
    else:
        leg_points = [((-0.12, 0.0), (-0.2, -0.55)), ((0.12, 0.0), (0.22, -0.55))]
    for start, end in leg_points:
        a = Vector((x + start[0] * scale, y, hip_z))
        b = Vector((x + end[0] * scale, y + end[1] * scale, z + 0.08 * scale))
        delta = b - a
        leg = add_cylinder("generic soldier leg", (a + b) / 2, 0.075 * scale, delta.length, mats["dark"], 8)
        leg.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    shoulder = Vector((x, y, z + torso_height * 1.12))
    hand = Vector((x + math.cos(facing) * 0.48 * scale, y + math.sin(facing) * 0.48 * scale, z + torso_height * 0.83))
    delta = hand - shoulder
    arm = add_cylinder("generic soldier arm", (shoulder + hand) / 2, 0.07 * scale, delta.length, mats["dark"], 8)
    arm.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    rifle = add_cube("generic rifle silhouette", (hand.x + math.cos(facing) * 0.38 * scale,
                                                    hand.y + math.sin(facing) * 0.38 * scale,
                                                    hand.z + 0.08 * scale), (0.72 * scale, 0.07 * scale, 0.08 * scale), mats["metal"], 0.015)
    rifle.rotation_euler[2] = facing


def add_smoke_and_dust(mats, progress, centers):
    for plume_index, (x, y) in enumerate(centers):
        add_smoke_plume(mats, (x, y), progress, plume_index + 1.3)


def add_parachute_crate(mats, x, y, z, size, index):
    add_cube(f"supply crate {index}", (x, y, z), (size, size * 0.85, size), mats["light"], 0.06)
    canopy_z = z + size * 2.15
    rings, segments = 5, 16
    vertices = [(x, y, canopy_z + size * 0.85)]
    for ring in range(1, rings + 1):
        theta = (math.pi / 2) * ring / rings
        radius = size * 1.55 * math.sin(theta)
        height = size * 0.85 * math.cos(theta)
        for segment in range(segments):
            angle = math.tau * segment / segments
            vertices.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius, canopy_z + height))
    faces = []
    for segment in range(segments):
        faces.append((0, 1 + segment, 1 + (segment + 1) % segments))
    for ring in range(rings - 1):
        first = 1 + ring * segments
        second = first + segments
        for segment in range(segments):
            a, b = first + segment, first + (segment + 1) % segments
            faces.append((a, b, second + (segment + 1) % segments, second + segment))
    canopy = material(f"parachute silk {index}", (0.72, 0.55 + 0.05 * (index % 2), 0.31), roughness=0.9)
    add_mesh_object(f"parachute canopy {index}", vertices, faces, canopy, smooth=True)
    for segment in (0, 4, 8, 12):
        ring_index = 2
        rim = vertices[1 + ring_index * segments + segment]
        add_line(f"parachute suspension {index}", [(rim[0], rim[1], rim[2]), (x, y, z + size * 0.55)], mats["light"], 0.018)


def add_transport_aircraft(mats, x, y, z):
    fuselage = [(-1.9, 0.0, 0.0), (-1.25, -0.16, -0.12), (1.25, -0.16, -0.12),
                (1.95, 0.0, -0.02), (1.25, 0.16, -0.12), (-1.25, 0.16, -0.12),
                (-1.9, 0.0, 0.18), (-1.25, -0.12, 0.22), (1.25, -0.12, 0.18),
                (1.95, 0.0, 0.12), (1.25, 0.12, 0.18), (-1.25, 0.12, 0.22)]
    faces = [(0, 1, 7, 6), (1, 2, 8, 7), (2, 3, 9, 8), (3, 4, 10, 9),
             (4, 5, 11, 10), (5, 0, 6, 11), (6, 7, 8, 9, 10, 11)]
    aircraft = add_mesh_object("period transport aircraft fuselage", fuselage, faces, mats["metal"])
    aircraft.location = (x, y, z)
    wing = add_cube("transport aircraft wing", (x, y, z - 0.02), (0.55, 7.0, 0.13), mats["metal"], 0.08)
    tailplane = add_cube("transport aircraft tailplane", (x - 1.45, y, z + 0.06), (0.35, 2.7, 0.12), mats["metal"], 0.06)
    fin = add_cube("transport aircraft fin", (x - 1.5, y, z + 0.32), (0.75, 0.14, 0.62), mats["structure"], 0.05)
    for engine_y in (-2.25, 2.25):
        add_cylinder("transport engine nacelle", (x + 0.15, y + engine_y, z - 0.22), 0.3, 1.1, mats["dark"], 12).rotation_euler[1] = math.pi / 2
        hub = add_cylinder("propeller hub", (x + 0.72, y + engine_y, z - 0.22), 0.09, 0.16, mats["accent"], 8)
        hub.rotation_euler[1] = math.pi / 2
        for blade in range(3):
            angle = blade * math.tau / 3
            prop = add_cube("propeller blade", (x + 0.82, y + engine_y + math.sin(angle) * 0.34,
                                                 z - 0.22 + math.cos(angle) * 0.34), (0.07, 0.11, 0.68), mats["dark"], 0.025)
            prop.rotation_euler[0] = angle


def add_air_supply(mats, progress):
    add_fort(mats, 0.75)
    add_cube("Mường Thanh airstrip", (0, -5.2, terrain_height(0, -5.2) + 0.13), (13.5, 2.2, 0.12), mats["dark"], 0.04)
    add_cube("airstrip centerline", (0, -5.2, terrain_height(0, -5.2) + 0.2), (11.8, 0.035, 0.015), mats["light"], 0.005)
    x = -7 + 14 * progress
    add_transport_aircraft(mats, x, 1.2, 5.7)
    for index in range(3):
        drop_progress = clamp01((progress - index * 0.18) / 0.72)
        y = 1.2 + (index - 1) * 0.8
        z = 4.6 - drop_progress * 3.4
        add_parachute_crate(mats, x - 1.0 + index * 0.65, y, z, 0.34, index)


def add_command_room(mats, progress):
    add_cube("buried command bunker floor", (0, 0, -0.2), (10.4, 7.2, 0.35), mats["dark"], 0.08)
    add_cube("rear concrete wall", (0, 3.4, 1.35), (10.2, 0.35, 3.0), mats["structure"], 0.08)
    for x in (-5.0, 5.0):
        add_cube("side concrete wall", (x, 0, 1.35), (0.35, 6.8, 3.0), mats["structure"], 0.08)
    add_cube("cutaway earth cap", (0, 2.75, 3.0), (10.1, 1.5, 0.36), mats["earth"], 0.12)
    for x in (-2.5, 0.0, 2.5):
        add_cube("bunker room partition", (x, 1.15, 1.25), (0.18, 4.4, 2.75), mats["structure"], 0.055)
        add_cube("partition lintel", (x, -1.5, 2.52), (0.92, 0.18, 0.16), mats["earth"], 0.025)
    for index, x in enumerate((-3.75, -1.25, 1.25, 3.75)):
        lamp_x = x
        bpy.ops.object.light_add(type="POINT", location=(lamp_x, 0.8, 2.38))
        lamp = bpy.context.object
        lamp.data.energy = 42
        lamp.data.color = (1.0, 0.67, 0.35)
        lamp.data.shadow_soft_size = 0.7
        if index == 0:
            add_cube("map board", (x, 3.17, 1.82), (1.7, 0.05, 1.05), mats["paper"], 0.015)
            for route_index in range(4):
                add_line("wall map route", [(x - 0.68 + route_index * 0.22, 3.13, 1.5),
                                             (x - 0.35 + route_index * 0.25, 3.12, 2.1)], mats["accent"], 0.022)
            add_cube("field desk", (x, 0.15, 0.88), (1.65, 0.92, 0.16), mats["wood"], 0.05)
            for leg_x in (x - 0.65, x + 0.65):
                add_cube("desk leg", (leg_x, 0.15, 0.43), (0.1, 0.12, 0.75), mats["wood"], 0.02)
            add_cube("field telephone base", (x + 0.38, 0.1, 1.02), (0.4, 0.28, 0.1), mats["dark"], 0.025)
            add_cylinder("telephone dial", (x + 0.4, -0.06, 1.09), 0.09, 0.035, mats["metal"], 16).rotation_euler[0] = math.pi / 2
            add_line("telephone handset", [(x + 0.15, 0.08, 1.22), (x + 0.4, 0.08, 1.3), (x + 0.65, 0.08, 1.22)], mats["metal"], 0.035)
            add_cube("field chair", (x, -0.82, 0.44), (0.5, 0.48, 0.72), mats["wood"], 0.06)
        elif index == 1:
            add_cube("signal cabinet", (x, 0.95, 1.0), (0.85, 0.62, 1.55), mats["metal"], 0.055)
            for dial_index in range(3):
                add_cylinder("radio control", (x - 0.18 + dial_index * 0.18, 0.61, 1.25), 0.06, 0.03, mats["accent"], 12).rotation_euler[0] = math.pi / 2
            add_line("radio aerial", [(x + 0.27, 1.1, 1.8), (x + 0.48, 1.15, 2.25)], mats["edge"], 0.024)
        elif index == 2:
            add_cube("operations cot", (x, 0.9, 0.56), (1.6, 2.4, 0.24), mats["wood"], 0.045)
            add_cube("cot mattress", (x, 0.9, 0.72), (1.48, 2.25, 0.12), mats["light"], 0.04)
            add_cube("cot pillow", (x, 1.75, 0.82), (0.58, 0.38, 0.14), mats["paper"], 0.04)
        else:
            add_cube("document storage cabinet", (x, 1.5, 1.18), (1.1, 0.68, 2.0), mats["wood"], 0.055)
            for shelf in (0.68, 1.15, 1.62):
                add_cube("open paper shelf", (x, 1.13, shelf), (0.9, 0.05, 0.07), mats["paper"], 0.01)
    for segment in range(9):
        z = 0.3 + 0.25 * segment + progress * 0.08
        add_sphere("falling bunker dust", (-3.8 + segment * 0.4, -0.5 + math.sin(segment) * 0.4, z),
                   (0.035, 0.035, 0.035), mats["light"], 1)


def add_negotiation(mats, progress):
    add_cube("conference hall floor", (0, 0, -0.2), (14, 11, 0.3), mats["dark"], 0.08)
    for x in (-6.5, 6.5):
        add_cube("conference hall wall", (x, 0.5, 3.0), (0.28, 9.5, 6.0), mats["structure"], 0.06)
    add_cube("conference hall rear wall", (0, 5.2, 3.0), (13, 0.25, 6.0), mats["structure"], 0.06)
    for x in (-4.2, -1.4, 1.4, 4.2):
        add_cube("conference window", (x, 5.03, 3.35), (1.65, 0.05, 2.7), mats["edge"], 0.025)
        add_cube("window mullion vertical", (x, 4.98, 3.35), (0.07, 0.08, 2.7), mats["dark"], 0.01)
    add_cube("conference table", (0, 0.3, 0.95), (9.6, 2.45, 0.28), mats["wood"], 0.1)
    for x in (-3.7, -1.2, 1.2, 3.7):
        for y in (-0.35, 0.85):
            add_cube("conference table leg", (x, y, 0.46), (0.13, 0.14, 0.83), mats["structure"], 0.025)
    add_cube("Indochina map sheet", (0, 0.25, 1.12), (4.0, 1.45, 0.04), mats["paper"], 0.012)
    for route_index in range(5):
        add_line("map boundary drawing", [(-1.5 + route_index * 0.4, -0.35, 1.15), (-1.0 + route_index * 0.34, 0.82, 1.15)], mats["accent"], 0.018)
    for index in range(6):
        side = -1 if index < 3 else 1
        seat = index % 3
        x, y = -3.2 + seat * 3.2, -1.75 if side < 0 else 2.35
        add_cube("meeting chair", (x, y, 0.52), (0.8, 0.82, 0.95), mats["metal"], 0.08)
        add_cube("anonymous delegate torso", (x, y + side * -0.15, 1.48), (0.52, 0.36, 0.92), mats["structure"], 0.13)
        add_sphere("anonymous delegate head", (x, y + side * -0.15, 2.08), (0.21, 0.2, 0.24), mats["light"], 1)
        add_cube("conference document", (x, 0.25 + side * 0.54, 1.12), (0.72, 0.48, 0.025), mats["paper"], 0.008)
        add_cube("delegate name card", (x, 0.25 + side * 0.86, 1.17), (0.5, 0.18, 0.08), mats["light"], 0.008)
    add_cube("conference document folder", (0, 0.2, 1.18), (1.25, 0.85, 0.08), mats["accent"], 0.025)
    camera_angle = progress * 0.45
    bpy.context.scene.camera.location = (8 * math.cos(camera_angle) - 15 * math.sin(camera_angle), 8 * math.sin(camera_angle) + 15 * math.cos(camera_angle), 9.5)
    direction = Vector((0, 0.6, 1.4)) - bpy.context.scene.camera.location
    bpy.context.scene.camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_scene(plan, profile, progress, engine, samples):
    if profile["visualLanguage"] == "campaign-map":
        return add_blueprint_scene(plan, profile, progress, engine, samples)

    scene, camera, mats = setup_scene(profile, engine, samples)
    action = plan.get("action", "campaign")
    context = plan.get("visualContext") or {}
    context_props = " ".join(context.get("props", [])).lower()
    if context and not context.get("verifiedDetails"):
        raise RuntimeError(f"Historical beat {plan.get('beatId')} has scene direction but no verified context details")
    if action == "opening":
        camera.data.lens = 72
        camera.location = (8, -25, 13)
        direction = Vector((0, 0, 1.1)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if action == "negotiation":
        add_negotiation(mats, progress)
        camera.data.lens = 43
        camera.location = (10, -18, 10.5)
        direction = Vector((0, 0.3, 1.2)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    elif action == "duration":
        add_sculpted_terrain(mats)
        add_bunker(mats, -4.0, 0.2, terrain_height(-4.0, 0.2), (1.2, 0.9, 0.75), "north strongpoint")
        add_bunker(mats, 4.1, 1.2, terrain_height(4.1, 1.2), (1.15, 0.85, 0.72), "south strongpoint")
        add_trenches(mats, 4, progress)
        timeline_y = -8.6
        add_line("13 March to 7 May campaign timeline", [(-7.0, timeline_y, terrain_height(-7.0, timeline_y) + 0.35),
                                                         (7.0, timeline_y, terrain_height(7.0, timeline_y) + 0.35)], mats["edge"], 0.055)
        for week in range(8):
            x = -7.0 + week * 2.0
            color = mats["accent"] if week / 7 <= progress else mats["edge"]
            z = terrain_height(x, timeline_y) + 0.38
            add_cube("weekly campaign marker", (x, timeline_y, z), (0.13, 0.32, 0.3 if week in (0, 7) else 0.2), color, 0.025)
        camera.data.lens = 35
        camera.location = (0, -23, 19)
        direction = Vector((0, 0, 0)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    elif action == "command-post":
        add_command_room(mats, progress)
        camera.data.lens = 42
        camera.location = (0, -20, 8.5)
        direction = Vector((0, 0.2, 1.05)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    else:
        add_valley(mats, detailed=True)
        if action == "opening":
            add_valley_forest(mats)
            add_fort(mats, 1.25)
            for index, (x, y) in enumerate([(-2.6, 1.8), (2.7, -1.1)]):
                add_impact_flash(mats, x, y, progress)
            add_smoke_and_dust(mats, progress, [(-2.6, 1.8), (2.7, -1.1)])
        elif action == "air-supply":
            add_air_supply(mats, progress)
        elif action == "trench-advance":
            add_trenches(mats, 5, progress)
            add_fort(mats, 0.56)
            add_smoke_and_dust(mats, progress, [(-3.8, -2.4), (3.5, 2.9)])
            if "công binh" in context_props or "công cụ" in context_props:
                for index, (x, y) in enumerate([(-4.8, -3.0), (-2.7, -2.0), (3.2, 2.4), (5.1, 3.0)]):
                    add_soldier(mats, (x, y, terrain_height(x, y)), 0.74, facing=0.3 if index < 2 else math.pi - 0.3,
                                pose="crouch", progress=progress, index=index)
        elif action == "capture":
            add_fort(mats, 0.7)
            add_trenches(mats, 4, 1.0)
            flag_x, flag_y = 0.72 * 0.7, 0.58 * 0.7
            add_flag(mats, (flag_x, flag_y, terrain_height(flag_x, flag_y) + 1.1), progress)
            for index, (x, y) in enumerate([(-1.9, -2.4), (2.4, -1.7), (-3.0, 0.5)]):
                add_soldier(mats, (x, y, terrain_height(x, y)), 0.82, facing=math.pi / 2, pose="stand",
                            progress=progress, index=index)
            add_smoke_and_dust(mats, 1 - progress, [(-2.6, 1.8)])
        else:
            add_fort(mats, 0.85)
    travel = profile["camera"]["travel"] * (2.2 if action == "opening" else 1.0)
    camera_forward = camera.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    camera.location += camera_forward * (travel * progress * 0.42)
    camera.location.x += math.sin(progress * math.pi) * travel * 0.18
    scene.frame_set(1)
    return scene


def render_frame(payload, progress, path):
    scene = build_scene(
        payload["plan"], payload["profile"], progress,
        payload.get("engine", "BLENDER_EEVEE"), payload.get("samples", 16),
    )
    scene.render.resolution_x, scene.render.resolution_y = payload.get("resolution", [540, 960])
    scene.render.resolution_percentage = 100
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    global FIGURES
    payload, output_dir = parse_arguments()
    os.makedirs(output_dir, exist_ok=True)
    FIGURES = payload.get("figures", "rigged")
    frames = int(payload.get("frames") or 0)
    if frames > 0:
        # A continuous take: the beat's action runs from progress 0 to 1.
        for index in range(frames):
            progress = index / max(1, frames - 1)
            render_frame(payload, progress, os.path.join(output_dir, f"frame-{index + 1:04d}.png"))
        return
    for sample_index, progress in enumerate(payload.get("progressSamples", [0.5])):
        render_frame(payload, progress, os.path.join(output_dir, f"sample-{sample_index:02d}.png"))


if __name__ == "__main__":
    main()
