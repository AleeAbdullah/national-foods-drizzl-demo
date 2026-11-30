"""Build and verify the Drizz'l GLB and render its studio previews.

Run with Blender in background mode: blender -b -t 8 --python-exit-code 1
--python assets-src/scripts/build_drizzl.py
Pass '-- --model-only' to skip rendering.
"""

import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from io_scene_gltf2.blender.com.material_helpers import create_settings_group, get_gltf_node_name
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "public/models"
PREVIEWS = ROOT / "assets-src/previews"
GLB = MODELS / "drizzl-bottle.glb"
FLAVOURS = json.loads((MODELS / "drizzl-flavours.json").read_text())
SEGMENTS = 144
HEIGHT = 0.200
CAP_BASE = 0.1858
SLEEVE_BASE = 0.1428

# Ordered (height, radius) in metres. The hollow glass returns down the inside.
OUTER = [
    (0.0000, .0200), (.0000, .0235), (.0003, .0251), (.0010, .0264),
    (.0023, .0270), (.0040, .0272), (.0065, .0272), (.0095, .0269),
    (.0125, .0263), (.0160, .0252), (.0190, .0247), (.0230, .0245),
    (.0450, .0246), (.0780, .0252), (.1030, .0258), (.1060, .0260),
    (.1080, .0268), (.1100, .0274), (.1125, .0276), (.1170, .0276),
    (.1210, .0273), (.1245, .0267), (.1275, .0258), (.1305, .0244),
    (.1335, .0225), (.1365, .0206), (.1395, .0192), (.1428, .0178),
    (.1470, .0170), (.1520, .0163), (.1580, .0159), (.1660, .0157),
    (.1740, .0159), (.1800, .0163), (.1858, .0170), (.1870, .0178),
    (.1880, .0184), (.1944, .0184), (.1954, .0179), (.1957, .0163),
    (.1956, .0155),
]
INNER = [
    (.0046, .0197), (.0049, .0224), (.0058, .0234), (.0076, .0238),
    (.0110, .0239), (.0165, .0226), (.0240, .0222), (.0450, .0223),
    (.0780, .0229), (.1030, .0234), (.1070, .0239), (.1110, .0250),
    (.1170, .0250), (.1210, .0248), (.1260, .0239), (.1305, .0219),
    (.1365, .0179), (.1428, .0150), (.1520, .0139), (.1660, .0133),
    (.1800, .0138), (.1880, .0145), (.1945, .0147), (.1954, .0150),
]


def radius_at(profile, height):
    for (start, first), (end, second) in zip(profile, profile[1:]):
        if start <= height <= end and start < end:
            return first + (second - first) * (height - start) / (end - start)
    raise ValueError(height)


def uv_height(height):
    # Dedicate texture space to the raised shoulder lettering.
    return float(np.interp(height, [0, .110, .122, HEIGHT], [0, .34, .65, 1]))


def lathe(name, profile, material, *, origin=0, uv=None, bottom=False, top=False):
    vertices = []
    for height, radius in profile:
        for segment in range(SEGMENTS):
            theta = 2 * math.pi * (segment / SEGMENTS - .5)
            vertices.append((radius * math.sin(theta), -radius * math.cos(theta), height - origin))

    faces = []
    for row in range(len(profile) - 1):
        for segment in range(SEGMENTS):
            left = row * SEGMENTS + segment
            right = row * SEGMENTS + (segment + 1) % SEGMENTS
            faces.append((left, right, right + SEGMENTS, left + SEGMENTS))
    for row, enabled, point_up in [(0, bottom, False), (len(profile) - 1, top, True)]:
        if enabled:
            ring = list(range(row * SEGMENTS, (row + 1) * SEGMENTS))
            faces.append(ring if point_up else ring[::-1])

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name="UVMap")
    for face in mesh.polygons:
        is_wall = len(face.vertices) == 4
        face.use_smooth = is_wall
        if is_wall:
            row, segment = divmod(face.index, SEGMENTS)
            left, right = segment / SEGMENTS, (segment + 1) / SEGMENTS
            heights = (profile[row][0], profile[row + 1][0])
            lower, upper = [uv(height) if uv else height / HEIGHT for height in heights]
            coords = [(left, lower), (right, lower), (right, upper), (left, upper)]
        else:
            diameter = 2 * max(radius for _, radius in profile)
            coords = [(.5 + vertices[i][0] / diameter, .5 + vertices[i][1] / diameter)
                      for i in face.vertices]
        for loop, coord in zip(face.loop_indices, coords):
            layer.data[loop].uv = coord

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.location.z = origin
    return obj


def material(name, color, roughness, ior=1.5):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["IOR"].default_value = ior
    return result, shader


def printed(name, path, roughness):
    result, shader = material(name, (1, 1, 1, 1), roughness)
    shader.inputs["Specular IOR Level"].default_value = .34
    texture = result.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(ROOT / "public" / path.lstrip("/")), check_existing=True)
    result.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return result


def emboss_image():
    width, height = 2048, 1024
    relief = np.zeros((height, width), dtype=np.float32)
    # The short radial bevel in the normal map catches the studio panels.
    font = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    word_width, word_height = 605, 146
    glyph = subprocess.check_output([
        "magick", "-background", "black", "-fill", "white", "-font", font,
        "-pointsize", "180", "label:National", "-trim", "+repage", "-resize",
        f"{word_width}x{word_height}!", "-bordercolor", "black", "-border", "12",
        "-blur", "0x4", "-depth", "8", "gray:-",
    ])
    letter = np.frombuffer(glyph, np.uint8).reshape(word_height + 24, word_width + 24)
    letter = letter[::-1] * (.000115 / 255)
    middle = int(uv_height(.1168) * height)
    offset = middle - letter.shape[0] // 2
    for x in (width // 2, 0):
        columns = (np.arange(letter.shape[1]) + x - letter.shape[1] // 2) % width
        relief[offset:offset + letter.shape[0], columns] = letter

    dx = (np.roll(relief, 1, axis=1) - np.roll(relief, -1, axis=1)) / (2 * math.tau * .0275 / width)
    dy = (np.roll(relief, 1, axis=0) - np.roll(relief, -1, axis=0)) / (2 * .012 / (.31 * height))
    vectors = np.stack([dx, dy, np.ones_like(dx)], axis=-1)
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[:, :, :3] = vectors * .5 + .5
    image = bpy.data.images.new("National shoulder emboss", width=width, height=height, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def glass_material():
    glass, shader = material("Glass", (.998, 1, .997, 1), .065, 1.505)
    nodes, links = glass.node_tree.nodes, glass.node_tree.links
    shader.inputs["Transmission Weight"].default_value = 1
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = emboss_image()
    normal = nodes.new("ShaderNodeNormalMap")
    links.new(texture.outputs["Color"], normal.inputs["Color"])
    links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    settings = nodes.new("ShaderNodeGroup")
    settings.node_tree = create_settings_group(get_gltf_node_name())
    settings.inputs["Thickness"].default_value = .0024
    return glass


def srgb(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb) + (1,)


def sauce_profile():
    volume_z = np.linspace(INNER[0][0], INNER[-1][0], 1500)
    radius = np.interp(volume_z, [p[0] for p in INNER], [p[1] for p in INNER])
    volume = np.cumsum(np.pi * radius**2)
    fill = np.interp(volume[-1] * .85, volume, volume_z)
    # Leave a thin gap from the glass, and roll the liquid edge into a meniscus.
    profile = [(z + .0003, r - .00025) for z, r in INNER if z + .0003 < fill - .001]
    rim = radius_at(INNER, fill) - .00025
    return profile + [(fill - .0004, rim), (fill, rim - .0002),
                      (fill - .0003, rim - .0008), (fill - .0005, rim - .0016)]


def bottle(flavour, glass):
    palette = FLAVOURS[flavour]
    sauce, _ = material("Sauce", srgb(palette["sauce"]), .33, 1.37)
    label = printed("Label", palette["label"], .63)
    sleeve = printed("NeckSleeve", palette["sleeve"], .50)
    cap = printed("Cap", palette["sleeve"], .46)
    neck_heights = [SLEEVE_BASE, .1437, .1452, .147, .150, .154, .158,
                    .162, .166, .170, .174, .178, .182, .1846, CAP_BASE]
    label_low, label_high = .0197, .1061
    label_heights = [label_low, .0230, .0450, .0780, .1030, .1060, label_high]
    cap_profile = [
        (CAP_BASE, .01725), (.1860, .0179), (.1865, .0184), (.1874, .0192),
        (.1883, .0199), (.1897, .02025), (.1921, .0204), (.1950, .02025),
        (.1973, .0198), (.1985, .01905), (.1994, .0178), (.19985, .0164),
        (.2000, .0144),
    ]
    sleeve_height = CAP_BASE - SLEEVE_BASE
    # Adjust the cap and neck to meet the same printed repeat at the seam.
    def cap_v(z):
        return (z - SLEEVE_BASE) / sleeve_height

    return [
        lathe("Glass", OUTER + INNER[::-1], glass, uv=uv_height,
              bottom=True, top=True),
        lathe("Sauce", sauce_profile(), sauce, bottom=True, top=True),
        lathe("Label", [(z, radius_at(OUTER, z) + .00015) for z in label_heights], label,
              uv=lambda z: (z - label_low) / (label_high - label_low)),
        lathe("NeckSleeve", [(z, radius_at(OUTER, z) + .0002) for z in neck_heights], sleeve,
              uv=cap_v),
        lathe("Cap", cap_profile, cap, origin=CAP_BASE, uv=cap_v, bottom=True, top=True),
    ]


def verify_glb():
    data = GLB.read_bytes()
    magic, version, total, json_length, chunk_type = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, total, chunk_type) == (b"glTF", 2, len(data), b"JSON")
    gltf = json.loads(data[20:20 + json_length])
    expected = {"Glass", "Sauce", "Label", "NeckSleeve", "Cap"}
    assert {node["name"] for node in gltf["nodes"]} == expected
    assert {mat["name"] for mat in gltf["materials"]} == expected
    glass = next(mat for mat in gltf["materials"] if mat["name"] == "Glass")
    assert set(glass["extensions"]) >= {
        "KHR_materials_transmission", "KHR_materials_ior", "KHR_materials_volume",
    }
    assert "normalTexture" in glass
    assert all("KHR_draco_mesh_compression" in primitive.get("extensions", {})
               for mesh in gltf["meshes"] for primitive in mesh["primitives"])
    cap = next(node for node in gltf["nodes"] if node["name"] == "Cap")
    assert abs(cap["translation"][1] - CAP_BASE) < 1e-6
    assert all("rotation" not in node and "scale" not in node for node in gltf["nodes"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    objects = list(bpy.context.scene.objects)
    assert {obj.name for obj in objects} == expected
    triangles = sum(len(obj.data.polygons) for obj in objects)
    assert all(poly.loop_total == 3 for obj in objects for poly in obj.data.polygons)
    assert triangles <= 60_000
    points = [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]
    assert abs(min(v.z for v in points)) < 1e-6
    assert abs(max(v.z for v in points) - HEIGHT) < 1e-6
    print(f"Verified GLB: {', '.join(sorted(expected))}; {triangles:,} triangles; {len(data):,} bytes")


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio_area(name, position, power, width, height, color):
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", width, height
    data.energy, data.color = power, color
    panel = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(panel)
    panel.location = position
    aim(panel, (0, 0, .105))


def studio():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .024
    scene.cycles.use_denoising = True
    scene.cycles.transmission_bounces = 9
    scene.cycles.max_bounces = 12
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -1.55
    world = bpy.data.worlds.new("Studio environment")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.65, .71, .78, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .32
    scene.world = world
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.00016))
    ground, _ = material("Backdrop", (.255, .215, .174, 1), .43)
    bpy.context.object.data.materials.append(ground)
    studio_area("Key softbox", (-.24, -.29, .32), 13, .18, .30, (1, .92, .82))
    studio_area("Right strip", (.26, -.10, .175), 7, .055, .33, (.86, .92, 1))
    studio_area("Back light", (.085, .23, .28), 14, .24, .19, (1, .88, .68))
    studio_area("Front fill", (.04, -.39, .21), .55, .36, .24, (1, 1, 1))
    camera_data = bpy.data.cameras.new("Studio camera")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("Studio camera", camera_data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    return scene, camera


def render(scene, camera, name, position, target, scale, width, height):
    camera.location = position
    aim(camera, target)
    camera.data.ortho_scale = scale
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(PREVIEWS / name)
    bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system, scene.unit_settings.scale_length = "METRIC", 1
    glass = glass_material()
    hero = bottle("peri-peri", glass)
    bpy.ops.export_scene.gltf(
        filepath=str(GLB), export_format="GLB", export_yup=True,
        export_image_format="AUTO", export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6, export_draco_position_quantization=17,
        export_draco_normal_quantization=12, export_draco_texcoord_quantization=15,
        export_cameras=False, export_lights=False, export_animations=False,
    )

    if "--model-only" in sys.argv:
        verify_glb()
        return

    scene, camera = studio()
    render(scene, camera, "drizzl-peri-peri-hero.png", (.37, -.92, .245),
           (0, 0, .102), .253, 1050, 1300)
    for index, flavour in enumerate(FLAVOURS):
        objects = hero if flavour == "peri-peri" else bottle(flavour, glass)
        for obj in objects:
            obj.location.x = (index - 1.5) * .074
    render(scene, camera, "drizzl-flavour-lineup.png", (0, -.92, .195),
           (0, 0, .102), .352, 1800, 1240)

    verify_glb()


if __name__ == "__main__":
    main()
