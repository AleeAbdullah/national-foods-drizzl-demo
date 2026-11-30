"""Build, export, re-import and render both packaging models in Blender."""

import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packaging_textures import ATLAS_SIZE, BOX_PANELS, ORANGE_SWATCH, ROOT, SACHET_TEXTURES, SOURCE

MODELS = ROOT / "public/models"
PREVIEWS = SOURCE / "previews"


def init_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


def material(name, roughness, color=(1, 1, 1), image=None, metallic=0):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if image:
        texture = result.node_tree.nodes.new("ShaderNodeTexImage")
        texture.image = image
        result.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return result


def mesh_object(name, vertices, faces, materials, surface_uvs=None, material_indices=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for surface in materials:
        data.materials.append(surface)
    if surface_uvs is not None:
        uv = data.uv_layers.new(name="Print")
        for face, coords in zip(data.polygons, surface_uvs, strict=True):
            for loop_index, coord in zip(face.loop_indices, coords, strict=True):
                uv.data[loop_index].uv = coord
    if material_indices is not None:
        for face, material_index in zip(data.polygons, material_indices, strict=True):
            face.material_index = material_index
    return obj


def soften_card_edges(obj, amount):
    bpy.context.view_layer.objects.active = obj
    bevel = obj.modifiers.new("Soft carton edges", "BEVEL")
    bevel.width = amount
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(15)
    bpy.ops.object.modifier_apply(modifier=bevel.name)


def carton():
    width, depth, height = 0.095, 0.0224, 0.130
    lid_thickness, wall = 0.001, 0.00105
    atlas = bpy.data.images.load(str(SOURCE / "national-biryani-atlas.jpg"))
    print_surface = material("Biryani Carton Print", 0.6, image=atlas)
    sx, sy = ORANGE_SWATCH
    origin = ((ATLAS_SIZE[1] - 1 - sy) * ATLAS_SIZE[0] + sx) * 4
    srgb = atlas.pixels[origin:origin + 3]
    orange = tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in srgb)
    fold_surface = material("Sampled Carton Orange", 0.6, orange)
    card = material("Unprinted Card", 0.63, (0.53, 0.40, 0.27))
    surfaces = [print_surface, fold_surface, card]

    top = height - lid_thickness
    rings = [(0, 0), (0, top), (wall, top), (wall, wall)]
    vertices = [
        (x * (width / 2 - inset), y * (depth / 2 - inset), z)
        for inset, z in rings for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    faces, uvs, ids = [], [], []
    panels = {name: (offset, size) for name, _, offset, size, _ in BOX_PANELS}
    for ring, surface_index in enumerate((0, 2, 2)):
        for i, face_name in enumerate(("Front", "Right", "Back", "Left")):
            j = (i + 1) % 4
            faces.append((4 * ring + i, 4 * ring + j, 4 * ring + 4 + j, 4 * ring + 4 + i))
            (x, y), (w, h) = panels[face_name]
            u0, u1 = x / ATLAS_SIZE[0], (x + w) / ATLAS_SIZE[0]
            v0, v1 = 1 - (y + h) / ATLAS_SIZE[1], 1 - y / ATLAS_SIZE[1]
            uvs.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
            ids.append(surface_index)
    faces += [(3, 2, 1, 0), (12, 13, 14, 15)]
    ids += [1, 2]
    uvs += [[(0, 0)] * 4] * 2
    body = mesh_object("Carton", vertices, faces, surfaces, uvs, ids)
    soften_card_edges(body, 0.00022)

    vertices = [
        (x * width / 2, y, z) for z in (-lid_thickness / 2, lid_thickness / 2)
        for x, y in [(-1, -depth), (1, -depth), (1, 0), (-1, 0)]
    ]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    lid = mesh_object("Lid", vertices, faces, [fold_surface, card], material_indices=[1, 0, 0, 0, 0, 0])
    lid.location = (0, depth / 2, height - lid_thickness / 2)
    soften_card_edges(lid, 0.00019)


def sachet():
    width, height = 0.080, 0.110
    columns = 96
    seal = 0.006
    rows = [0, 0.0014, 0.0031, 0.0048, seal]
    rows += [seal + (height - 2 * seal) * j / 17 for j in range(1, 17)]
    rows += [height - z for z in reversed(rows[:5])]
    last = len(rows) - 1

    front = bpy.data.images.load(str(SACHET_TEXTURES / "front.png"))
    back = bpy.data.images.load(str(SACHET_TEXTURES / "back.jpg"))
    surfaces = [material("Peri Peri Front Foil", 0.3, image=front, metallic=0.04),
                material("Peri Peri Back Foil", 0.3, image=back, metallic=0.04)]
    vertices, faces, uvs, ids = [], [], [], []
    grids = []
    for back_side in (False, True):
        grid = []
        for j, z in enumerate(rows):
            row = []
            grid.append(row)
            edge_distance = min(z, height - z)
            shoulder = math.sin(math.pi * min(1, max(0, (z - seal) / (height - 2 * seal))))
            for i in range(columns + 1):
                if back_side and i in (0, columns):
                    row.append(grids[0][j][i])
                    continue
                u = i / columns
                cross = max(0, math.sin(math.pi * u)) ** 0.77
                x = (u - 0.5) * width * (1 - 0.05 * shoulder ** 2)
                if edge_distance <= seal:
                    ridge = math.sin(math.pi * min(1, edge_distance / seal))
                    thickness = (0.00021 + ridge * (0.00043 if i % 2 else 0.00010)) * cross
                else:
                    ripple = math.cos(11 * u + 17 * z / height) * 0.00032
                    thickness = cross * (0.00021 + shoulder ** 0.73 * (0.0077 + ripple))
                y = thickness if back_side else -thickness
                tooth = (0.00062 if i % 2 else 0) * max(0, 1 - edge_distance / 0.0014)
                z_edge = z + tooth * (1 if z < height / 2 else -1)
                row.append(len(vertices))
                vertices.append((x, y, z_edge))
        grids.append(grid)
        for j in range(last):
            for i in range(columns):
                corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if back_side:
                    corners.reverse()
                faces.append([grid[row][column] for column, row in corners])
                uvs.append([((1 - column / columns if back_side else column / columns), rows[row] / height)
                            for column, row in corners])
                ids.append(int(back_side))
    for j in (0, last):
        for i in range(columns):
            a, b = grids[0][j][i:i + 2]
            c, d = grids[1][j][i:i + 2]
            indices = list(dict.fromkeys((b, a, c, d) if j == 0 else (a, b, d, c)))
            faces.append(indices)
            uvs.append([(0.02, rows[j] / height)] * len(indices))
            ids.append(0)
    body = mesh_object("Sachet", vertices, faces, surfaces, uvs, ids)
    for polygon in body.data.polygons:
        polygon.use_smooth = True

    vertices, faces, uvs = [], [], []
    # A folded fin leaves the larger left side of the back artwork readable.
    for z in rows[3:-3]:
        shoulder = math.sin(math.pi * min(1, max(0, (z - seal) / (height - 2 * seal))))
        fade = min(1, (z - rows[3]) / 0.009, (height - rows[3] - z) / 0.009)
        for x, lift in [(0.014, -0.00035), (0.0146, 0.0018), (0.0162, 0.0021), (0.0183, 0.00145),
                        (0.0185, 0.0012), (0.0161, 0.0018), (0.0147, 0.00155)]:
            x *= 1 - 0.05 * shoulder ** 2
            u = x / (width * (1 - 0.05 * shoulder ** 2)) + 0.5
            cross = math.sin(math.pi * u) ** 0.77
            ripple = math.cos(11 * u + 17 * z / height) * 0.00032
            y = cross * (0.00021 + shoulder ** 0.73 * (0.0077 + ripple))
            vertices.append((x, y + lift * fade, z))
    stride = 7
    for j in range(len(rows[3:-3]) - 1):
        for i in range(stride):
            a = stride * j + i
            b = stride * j + (i + 1) % stride
            faces.append((b, a, a + stride, b + stride))
            uvs.append(tuple((0.285 + (0.003 if index % stride in (3, 4) else 0), vertices[index][2] / height)
                             for index in faces[-1]))
    fin = mesh_object("Back Fin Seal", vertices, faces, [surfaces[1]], uvs)
    for polygon in fin.data.polygons:
        polygon.use_smooth = True


def export_and_reimport(slug, names, budget, dimensions):
    path = MODELS / f"{slug}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True, export_image_format="AUTO",
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=16, export_draco_texcoord_quantization=14,
    )
    with path.open("rb") as f:
        magic, version, size, json_size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert (magic, version, size, kind) == (b"glTF", 2, path.stat().st_size, b"JSON")
        doc = json.loads(f.read(json_size))
    assert "KHR_draco_mesh_compression" in doc["extensionsRequired"]
    assert all("KHR_draco_mesh_compression" in primitive.get("extensions", {})
               for mesh in doc["meshes"] for primitive in mesh["primitives"])
    assert all("bufferView" in texture for texture in doc["images"])

    init_scene()
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
    objects = list(bpy.context.scene.objects)
    assert {obj.name for obj in objects} == set(names)
    triangle_total = 0
    bounds = []
    for obj in objects:
        assert obj.type == "MESH" and all(abs(s - 1) < 1e-6 for s in obj.scale)
        assert obj.matrix_world.to_quaternion().angle < 1e-6
        obj.data.calc_loop_triangles()
        triangle_total += len(obj.data.loop_triangles)
        bounds.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
    assert 0 < triangle_total <= budget
    low = tuple(min(point[i] for point in bounds) for i in range(3))
    high = tuple(max(point[i] for point in bounds) for i in range(3))
    base = [point for point in bounds if point.z < 0.00001]
    assert abs(low[2]) < 0.00001
    for axis in (0, 1):
        assert abs(max(p[axis] for p in base) + min(p[axis] for p in base)) < 0.00002
    assert all(abs(high[axis] - low[axis] - expected) < 0.00001 for axis, expected in dimensions.items())
    for image in bpy.data.images:
        if image.source != "VIEWER":
            assert 0 < max(image.size) <= 2048
    if "Lid" in names:
        lid = bpy.data.objects["Lid"]
        assert abs(lid.location.y - 0.0112) < 0.000001 and abs(lid.location.z - 0.1295) < 0.000001
        assert abs(max(v.co.y for v in lid.data.vertices)) < 0.000001
    print(f"VERIFIED {slug}: {', '.join(names)}; {triangle_total} triangles; {size} bytes; "
          f"Blender bounds {[round(high[i] - low[i], 5) for i in range(3)]}", flush=True)


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 850
    scene.render.resolution_y = 850
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.world = bpy.data.worlds.new("Studio Ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.72, 0.78, 0.82, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.36
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.00012))
    bpy.context.object.data.materials.append(material("Studio Ground", 0.95, (0.64, 0.61, 0.55)))

    for name, location, power, size in [
        ("Key", (-0.31, -0.31, 0.42), 2.6, 0.32),
        ("Fill", (0.29, -0.18, 0.23), 1.2, 0.32),
        ("Rim", (0.17, 0.22, 0.31), 2.9, 0.22),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = location
        point_at(light, (0, 0, 0.065))


def render(name, position, target_height, scale):
    scene = bpy.context.scene
    if scene.camera is None:
        data = bpy.data.cameras.new("Studio Camera")
        camera = bpy.data.objects.new("Studio Camera", data)
        scene.collection.objects.link(camera)
        scene.camera = camera
    camera = scene.camera
    camera.location = position
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    point_at(camera, (0, 0, target_height))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEWS / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    assert not set(args) - {"box", "sachet"}, "Expected box and/or sachet"
    MODELS.mkdir(parents=True, exist_ok=True)
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    if not args or "box" in args:
        init_scene()
        carton()
        export_and_reimport("national-biryani-box", ("Carton", "Lid"), 3000,
                            {0: 0.095, 1: 0.0224, 2: 0.130})
        studio()
        render("national-biryani-box-closed", (-0.21, -0.42, 0.21), 0.065, 0.174)
        lid = bpy.data.objects["Lid"]
        lid.rotation_mode = "XYZ"
        lid.rotation_euler.x = math.radians(-112)
        bpy.context.view_layer.update()
        assert max((lid.matrix_world @ vertex.co).z for vertex in lid.data.vertices) > 0.148
        render("national-biryani-box-open", (-0.23, -0.37, 0.36), 0.078, 0.184)
    if not args or "sachet" in args:
        init_scene()
        sachet()
        export_and_reimport("drizzl-trial-sachet", ("Sachet", "Back Fin Seal"), 12000,
                            {0: 0.080, 2: 0.110})
        studio()
        render("drizzl-trial-sachet-front", (0, -0.46, 0.055), 0.055, 0.135)
        render("drizzl-trial-sachet-three-quarter", (0.29, -0.37, 0.17), 0.055, 0.146)


if __name__ == "__main__":
    main()
