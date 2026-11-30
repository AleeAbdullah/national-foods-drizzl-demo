"""Build and verify the family models, then render the seven-pack lineup.

Generate the source prints with family_textures.py first. Run with
blender -b -t 8 --python-exit-code 1 --python assets-src/scripts/build_family.py
Use '-- --models-only' to omit previews, or '-- --metal' for Apple GPU rendering.
"""
import json
import math
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_drizzl import MODELS, PREVIEWS, lathe, material, printed, render, srgb, studio
from build_packaging import init_scene, mesh_object, soften_card_edges
from family_textures import CARTON_ATLAS, CARTON_PANELS, POUCHES

PICKLE_LID_BASE = .0795


def print_material(name, roughness):
    return printed(name, f"textures/family/{name}.jpg", roughness)


def ease(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


def cap_mesh(name, profile, color, roughness, origin, axis=(0, 0, 1), flutes=0):
    surface, _ = material(name, srgb(color), roughness)
    obj = lathe(name, profile, surface, bottom=True, top=True)
    rotation = Vector((0, 0, 1)).rotation_difference(Vector(axis))
    for v in obj.data.vertices:
        # Fade the longitudinal grip ribs into the rounded shoulders.
        if flutes:
            x, y, z = v.co
            fade = ease(z / (profile[-1][0] * .23)) * ease((profile[-1][0] - z) / (profile[-1][0] * .24))
            rib = (.5 + .5 * math.cos(flutes * math.atan2(x, -y))) ** 1.7
            v.co.xy *= 1 + .073 * fade * rib
        v.co = rotation @ v.co
    obj.location = origin
    return obj


def pouch(slug, height, depth, color, cap_color, spout_size):
    reference = slug if slug in POUCHES else "national-ketchup-pouch"
    _, outline, foot = POUCHES[reference]
    rows, left, right = np.asarray(outline).T
    foot_positions, foot_heights = np.asarray(foot).T
    last_row = rows[-1] - rows[0]
    center_x = (left[-1] + right[-1]) / 2
    unit = height / (last_row + 15)
    columns = 76
    foot_peak = max(np.interp(np.linspace(0, 1, columns + 1), foot_positions, foot_heights))
    verticals = sorted({0, .006, .015, .027, .043, .067, .093, .122, .155, .191, .96, .98, .991, 1}
                       | {j / 43 for j in range(1, 43)}
                       | {(row - rows[0]) / last_row for row in rows[1:-1]})
    # Shorten sections within tolerance to avoid slivers after Draco quantization.
    verticals = [v for i, v in enumerate(verticals) if not i or v - verticals[i - 1] > .0025]
    surfaces = [print_material(f"{slug}-{side}", .30) for side in ("front", "back")]
    for surface in surfaces:
        shader = surface.node_tree.nodes["Principled BSDF"]
        shader.inputs["Coat Weight"].default_value = .08
        shader.inputs["Coat Roughness"].default_value = .28
        shader.inputs["Specular IOR Level"].default_value = .22

    vertices, faces, uvs, materials = [], [], [], []
    grids = []

    def x_at(u, v):
        row = rows[0] + v * last_row
        x_min, x_max = [np.interp(row, rows, edge) for edge in (left, right)]
        return ((1 - u) * x_min + u * x_max - center_x) * unit

    for side in (0, 1):
        grid = []
        for j, v in enumerate(verticals):
            indices = []
            for i in range(columns + 1):
                u = i / columns
                if side and (i in (0, columns) or j == 0):
                    indices.append(grids[0][j][i])
                    continue
                edge = min(u, 1 - u)
                interior = ease((edge - .037) / .26)
                top = ease(v / .46)
                rounding = (.22 + .78 * math.sin(math.pi * u)**.60)
                swell = 1.04 - .31 * ease((v - .69) / .31)
                tension = .035 * math.sin(19 * v + 13 * u + side * 1.7)
                wrinkles = .08 * math.sin(23 * u + 32 * v + side) * math.exp(-7 * interior)
                thickness = depth * (top * swell * rounding * interior * (1 + tension + wrinkles))
                lip = min(1, edge / .026) * ease(v / .012) * .00036
                y = (-1 if side == 0 else 1) * (thickness + lip)
                foot_curve = min(1, np.interp(u, foot_positions, foot_heights) / foot_peak * 1.025)
                z = height * (1 - v) + (1 - foot_curve) * height * .057 * v**6
                z -= height * .057 * v**6 * (1 - v)
                if j == 0:
                    z = height
                indices.append(len(vertices))
                vertices.append((x_at(u, v), y, z))
            grid.append(indices)
        grids.append(grid)
        for j in range(len(verticals) - 1):
            for i in range(columns):
                corners = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]
                if side:
                    corners.reverse()
                faces.append([grid[row][column] for column, row in corners])
                uvs.append([((1 - column / columns if side else column / columns),
                             1 - verticals[row]) for column, row in corners])
                materials.append(side)

    # Recess the folded bottom between the standing front and back rims.
    gusset = [grids[0][-1]]
    for j in range(1, 7):
        t = j / 7
        row = [grids[0][-1][0]]
        for a, b in zip(grids[0][-1][1:-1], grids[1][-1][1:-1], strict=True):
            x, y, z = vertices[a]
            y = (1 - t) * y + t * vertices[b][1]
            z += math.sin(math.pi * t)**.85 * (1 - (abs(x) / (unit * (right[-1] - left[-1]) / 2))**3) * depth * .46
            row.append(len(vertices))
            vertices.append((x, y, z))
        row.append(grids[0][-1][-1])
        gusset.append(row)
    gusset.append(grids[1][-1])
    for row in range(7):
        for i in range(columns):
            indices = [gusset[row][i + 1], gusset[row][i], gusset[row + 1][i], gusset[row + 1][i + 1]]
            face = list(dict.fromkeys(indices))
            faces.append(face)
            uvs.append([(0.5 + vertices[index][0] * 3, .007) for index in face])
            materials.append(0)
    base = min(v[2] for v in vertices)
    assert abs(base) < 1e-7
    body = mesh_object("Pouch", vertices, faces, surfaces, uvs, materials)
    for face in body.data.polygons:
        face.use_smooth = True

    axis = Vector((-.747, 0, .665))
    v = .115 if reference.endswith("ketchup-pouch") else .124
    corner = Vector((x_at(0, v), 0, height * (1 - v)))
    radius, cap_height = spout_size
    neck = [(z * cap_height, r * radius) for z, r in
            [(-.51, .94), (-.36, .94), (-.25, .77), (-.11, .77), (-.08, .89),
             (.02, .90), (.08, .74), (.46, .74)]]
    cap_mesh("Spout", neck, color, .29, corner, axis)
    cap_origin = corner + axis * cap_height * .08
    cap = [(z * cap_height, r * radius) for z, r in
           [(0, .89), (.05, .98), (.17, 1), (.77, 1), (.91, .97), (.98, .89), (1, .74)]]
    cap_mesh("Cap", cap, cap_color, .29, cap_origin, axis, flutes=36)


def pickle_jar():
    body, _ = material("Opaque Jar", srgb("#f2e9d7"), .36)
    lathe("Jar", [(0, .023), (0, .025), (.0006, .0262), (.0017, .0269),
                  (.0039, .0271), (.012, .0277), (.052, .0287), (.078, .0291),
                  (.080, .0286), (.083, .0265), (.085, .024)],
          body, bottom=True, top=True)
    printed_wrap = print_material("national-mixed-pickle-jar-wrap", .40)
    lathe("Label", [(.0032, .02712), (.004, .02725), (.012, .02785),
                    (.052, .02885), (.078, .02925), (.079, .0291)],
          printed_wrap, uv=lambda z: (z - .0032) / (.079 - .0032))
    profile = [(0, .0298), (.00035, .0307), (.0009, .0309), (.0014, .0304),
               (.0095, .0304), (.0110, .0302), (.0117, .0295), (.0119, .0263),
               (.0192, .0263), (.0200, .0261), (.0204, .0257), (.0205, .0249)]
    cap_mesh("Lid", profile, "#ab1012", .28, (0, 0, PICKLE_LID_BASE))


def custard_carton():
    width, depth, height = .095, .035, .140
    vertices = [(x * width / 2, y * depth / 2, z)
                for z in (0, height) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    uvs = []
    for x, y, w, h in CARTON_PANELS.values():
        u0, u1 = x / CARTON_ATLAS[0], (x + w) / CARTON_ATLAS[0]
        v0, v1 = 1 - (y + h) / CARTON_ATLAS[1], 1 - y / CARTON_ATLAS[1]
        uvs.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    print_surface = print_material("national-mango-custard-box-atlas", .60)
    image = next(node.image for node in print_surface.node_tree.nodes if node.type == "TEX_IMAGE")
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgba = pixels.reshape(-1, 4)
    red, green, blue = rgba[:, :3].T.copy()
    # Bring the yellow and orange inks below the AgX highlight desaturation range.
    strength = np.clip((green - blue - .08) / .37, 0, 1)
    strength *= np.clip((green / np.maximum(red, .001) - .35) / .27, 0, 1)
    rgba[:, 0] = red * (1 - .23 * strength)
    rgba[:, 1] = green * (1 - .25 * strength)
    rgba[:, 2] = blue * (1 - .70 * strength)
    image.pixels.foreach_set(pixels)
    with TemporaryDirectory(dir=PREVIEWS) as directory:
        corrected = Path(directory) / Path(image.filepath).name
        image.save(filepath=str(corrected))
        encoded = corrected.read_bytes()
        image.pack(data=encoded, data_len=len(encoded))
    box = mesh_object("Carton", vertices, faces, [print_surface], uvs)
    soften_card_edges(box, .00030)
    for face in box.data.polygons:
        face.use_smooth = True
    normals = box.modifiers.new("Flat card panels", "WEIGHTED_NORMAL")
    normals.weight = 50
    bpy.ops.object.modifier_apply(modifier=normals.name)


MODELS_TO_BUILD = {
    "national-ketchup-pouch": (lambda slug: pouch(slug, .150, .016, "#cf1414", "#f1eee0", (.0089, .0135)),
                               ("Pouch", "Spout", "Cap"), .150, .116),
    "national-mayo-pouch": (lambda slug: pouch(slug, .220, .024, "#e9e9e4", "#dddeda", (.0126, .0170)),
                            ("Pouch", "Spout", "Cap"), .220, .159),
    "national-mixed-pickle-jar": (lambda _: pickle_jar(), ("Jar", "Label", "Lid"), .100, .062),
    "national-mango-custard-box": (lambda _: custard_carton(), ("Carton",), .140, .095),
    "drizzl-bbq-pouch": (lambda slug: pouch(slug, .150, .018, "#182e49", "#182e49", (.0089, .0135)),
                        ("Pouch", "Spout", "Cap"), .150, .116),
}


def imported(slug):
    before = {obj for obj in bpy.context.scene.objects}
    assert bpy.ops.import_scene.gltf(filepath=str(MODELS / f"{slug}.glb")) == {"FINISHED"}
    return [obj for obj in bpy.context.scene.objects if obj not in before]


def export_and_verify(slug, expected, height):
    path = MODELS / f"{slug}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True,
        export_image_format="AUTO", export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6, export_draco_position_quantization=17,
        export_draco_normal_quantization=12, export_draco_texcoord_quantization=15,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    with path.open("rb") as f:
        magic, version, size, json_size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert (magic, version, size, kind) == (b"glTF", 2, path.stat().st_size, b"JSON")
        doc = json.loads(f.read(json_size))
    assert "KHR_draco_mesh_compression" in doc["extensionsRequired"]
    assert all("KHR_draco_mesh_compression" in primitive["extensions"]
               for mesh in doc["meshes"] for primitive in mesh["primitives"])
    assert all("bufferView" in texture for texture in doc["images"])
    assert all("rotation" not in node and "scale" not in node for node in doc["nodes"])

    init_scene()
    objects = imported(slug)
    assert {obj.name for obj in objects} == set(expected)
    triangles = sum(len(obj.data.polygons) for obj in objects)
    assert all(p.loop_total == 3 for obj in objects for p in obj.data.polygons)
    assert 0 < triangles <= 25_000, (slug, triangles)
    world_points = [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]
    assert abs(min(v.z for v in world_points)) < .00001
    assert abs(max(v.z for v in world_points) - height) < .00001
    assert all(0 < max(image.size) <= 2048 for image in bpy.data.images)
    if "Lid" in expected:
        lid = bpy.data.objects["Lid"]
        assert abs(lid.location.z - PICKLE_LID_BASE) < .000001
        assert abs(min(v.co.z for v in lid.data.vertices)) < .000001
    print(f"VERIFIED {slug}: {', '.join(expected)}; {triangles:,} triangles; {size:,} bytes", flush=True)
    return objects


def place(objects, x, yaw=0):
    rotation = Matrix.Rotation(math.radians(yaw), 3, "Z")
    for obj in objects:
        obj.location = rotation @ obj.location + Vector((x, 0, 0))
        obj.rotation_euler.z += math.radians(yaw)


def render_studio():
    scene, camera = studio()
    if "--metal" in sys.argv:
        devices = bpy.context.preferences.addons["cycles"].preferences
        devices.compute_device_type = "METAL"
        devices.refresh_devices()
        for device in devices.devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"
    return scene, camera


def comparison(slug, objects, width, height):
    place(objects, -.045, yaw=14 if slug.endswith(("-pouch", "custard-box")) else 0)
    place(imported("drizzl-bottle"), width / 2 + .006)
    scene, camera = render_studio()
    scale = max(.265, height * 1.34)
    suffix = "-after" if slug == "national-mango-custard-box" else ""
    render(scene, camera, f"compare-{slug}{suffix}.png", (.16, -.92, .213),
           (width / 6 - .016, 0, max(height, .20) / 2), scale, 1140, 1120)


def lineup():
    init_scene()
    order = [
        ("national-mayo-pouch", .159), ("national-ketchup-pouch", .116),
        ("national-biryani-box", .095), ("national-mixed-pickle-jar", .062),
        ("national-mango-custard-box", .095), ("drizzl-bbq-pouch", .116), ("drizzl-bottle", .057),
    ]
    span = sum(width for _, width in order) + .011 * (len(order) - 1)
    x = -span / 2
    for slug, width in order:
        place(imported(slug), x + width / 2, yaw=10 if slug.endswith("-pouch") else 0)
        x += width + .011
    scene, camera = render_studio()
    # Widen the rig for the group so the packs at the ends receive the key light.
    target = Vector((0, 0, .105))
    spread = 1.5
    for panel in (obj for obj in scene.objects if obj.type == "LIGHT"):
        panel.location = target + (panel.location - target) * spread
        panel.data.size *= spread
        panel.data.size_y *= spread
        panel.data.energy *= spread**2
    render(scene, camera, "national-family-lineup.png", (0, -.96, .223),
           (0, 0, .104), span + .064, 2400, 920)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    selection = [arg for arg in args if arg not in {"--models-only", "--metal"}]
    assert set(selection) <= MODELS_TO_BUILD.keys(), selection
    for slug, (build, names, height, width) in MODELS_TO_BUILD.items():
        if selection and slug not in selection:
            continue
        init_scene()
        build(slug)
        objects = export_and_verify(slug, names, height)
        if "--models-only" not in args:
            comparison(slug, objects, width, height)
    if selection != ["national-mango-custard-box"] and "--models-only" not in args:
        lineup()


if __name__ == "__main__":
    main()
