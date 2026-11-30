"""Build, round-trip, and studio-render the 7Ps models in Blender.

blender -b --python-exit-code 1 -P assets-src/scripts/build-7p-models.py
Pass either model name after -- to build it alone.
"""
import json
import runpy
import sys
from collections import Counter
from math import ceil, cos, exp, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt
from mathutils.noise import noise

sys.dont_write_bytecode = True
presentation = runpy.run_path(str(Path(__file__).with_name("build-presentation-models.py")))
drizzl, pilot, empty, principled = (presentation[key] for key in ("drizzl", "pilot", "empty", "principled"))
ROOT = drizzl.ROOT
CITY_NAMES = (
    "Karachi", "PortQasim", "Nooriabad", "Lahore", "Islamabad_City", "Faisalabad",
    "Multan", "Peshawar", "Quetta", "Rawalpindi",
)
REGION_NAMES = (
    "Punjab", "Sindh", "KhyberPakhtunkhwa", "Balochistan", "GilgitBaltistan", "AzadKashmir", "Islamabad",
)
SECTOR_NAMES = tuple(f"P{i}" for i in range(1, 8))


def soften(obj, width, segments=4):
    bpy.context.view_layer.objects.active = obj
    bevel = obj.modifiers.new("Soft edges", "BEVEL")
    bevel.width = width
    bevel.segments = segments
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    for face in obj.data.polygons:
        face.use_smooth = True
    normals = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=normals.name)
    return obj


def prism(name, points, bottom, top, mat, bevel):
    loops = [[(x, y, z) for x, y in points] for z in (bottom, top)]
    return soften(pilot.loft(name, loops, [mat]), bevel)


def limestone():
    np = pilot.np
    size = 1024
    rng = np.random.default_rng(721)
    grain = rng.normal(0, .012, (size, size))
    for cells, strength in ((11, .024), (47, .015), (154, .010)):
        grid = rng.normal(0, strength, (cells, cells))
        coord = np.arange(size) * cells / size
        low = coord.astype(int)
        high = (low + 1) % cells
        blend = coord - low
        blend = blend * blend * (3 - 2 * blend)
        rows = grid[low, :] * (1 - blend[:, None]) + grid[high, :] * blend[:, None]
        grain += rows[:, low] * (1 - blend) + rows[:, high] * blend

    image = bpy.data.images.new("Honed limestone surface", width=size, height=size, alpha=False)
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(np.array((.872, .825, .738)) + grain[..., None], 0, 1)
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    mat = pilot.material("Fine-grained cream limestone", "ffffff", .54)
    texture = mat.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    mat.node_tree.links.new(texture.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def turntable():
    stage = empty("Stage")
    stone = pilot.material("Honed cream limestone", "e7dbc2", .55)
    light_stone = limestone()
    sand = pilot.material("Sandstone fascia", "cbb696", .51)
    shadow = pilot.material("Recessed olive-grey plinth", "66675a", .62)
    brass = principled("Satin champagne brass", "c4a275", .3, .76)

    # Centre a heptagon face on -Y, which exports to glTF +Z.
    half = pi / 7
    start = -pi / 2

    def outline(radius):
        return [(radius * cos(start - half + tau * i / 7),
                 radius * sin(start - half + tau * i / 7)) for i in range(7)]

    prism("ShadowPlinth", outline(.733), 0, .026, shadow, .007)
    prism("StoneFascia", outline(.811), .015, .074, sand, .009)
    prism("BrassRim", outline(.816), .066, .082, brass, .004)
    prism("StoneDeck", outline(.806), .074, .103, stone, .007)

    for i, name in enumerate(SECTOR_NAMES):
        angle = start + i * tau / 7
        axis = Vector((cos(angle), sin(angle)))
        tangent = Vector((-axis.y, axis.x))
        outer = .775 * cos(half)
        inner = .122
        def section_point(depth, side):
            return axis * depth + tangent * side * (depth * sin(half) / cos(half) - .0042)

        points = [section_point(inner, -1), section_point(outer, -1),
                  section_point(outer, 1), section_point(inner, 1)]
        sector = prism(f"Sector{i + 1}", points, .101, .121, light_stone, .0040)
        uvs = sector.data.uv_layers.new()
        for loop in sector.data.loops:
            x, y, _ = sector.data.vertices[loop.vertex_index].co
            uvs.data[loop.index].uv = (x / 1.65 + .5, y / 1.65 + .5)
        inner_width, outer_width = (points[3] - points[0]).length, (points[2] - points[1]).length
        center = inner + (outer - inner) * (inner_width + 2 * outer_width) / (3 * (inner_width + outer_width))
        empty(name, (*(axis * center), .121))

        divider_angle = angle + half
        ray = Vector((cos(divider_angle), sin(divider_angle)))
        across = Vector((-ray.y, ray.x)) * .0026
        points = [ray * .125 - across, ray * .78 - across,
                  ray * .78 + across, ray * .125 + across]
        prism(f"Divider{i + 1}", points, .1015, .115, brass, .0011)

    profile = [(.101, .146), (.104, .151), (.110, .151), (.114, .146),
               (.119, .129), (.125, .122), (.142, .122), (.151, .118),
               (.155, .112), (.158, .104)]
    hub = pilot.loft(
        "Hub", [pilot.ring(0, 0, z, radius, 96) for z, radius in profile],
        [stone, brass], sides=lambda level, _: int(level in (1, 2, 6)), smooth=True,
    )
    hub.data.polygons[-2].use_smooth = False
    hub.data.polygons[-1].use_smooth = False
    for obj in bpy.context.scene.objects:
        if obj != stage:
            obj.parent = stage


def verify(name, limit, mesh_names, anchors):
    path = drizzl.MODELS / f"{name}.glb"
    data = path.read_bytes()
    assert data[:8] == b"glTF\x02\x00\x00\x00"
    gltf = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])
    assert all("KHR_draco_mesh_compression" in p.get("extensions", {})
               for mesh in gltf["meshes"] for p in mesh["primitives"])
    assert all("uri" not in image for image in gltf.get("images", []))
    nodes = {node["name"]: node for node in gltf["nodes"]}
    assert set(nodes) == set(mesh_names) | set(anchors)
    assert all(("mesh" in node) == (key in mesh_names) for key, node in nodes.items())
    assert all("rotation" not in node and "scale" not in node for node in nodes.values())
    pilot.reset()
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    objects = list(bpy.context.scene.objects)
    assert {obj.name for obj in objects if obj.type == "MESH"} == set(mesh_names)
    assert {obj.name for obj in objects if obj.type == "EMPTY"} == set(anchors)
    assert all(max(image.size, default=0) <= 2048 for image in bpy.data.images)
    triangles = 0
    points = []
    for obj in objects:
        if obj.type == "MESH":
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)
            points.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
    assert triangles <= limit, (name, triangles)
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    assert abs(low[2]) < .0001
    if name == "turntable-7p":
        assert 1.55 < high[0] - low[0] < 1.65
        for i, key in enumerate(SECTOR_NAMES):
            x, y, z = nodes[key]["translation"]
            angle = i * tau / 7
            assert (Vector((x, z)).normalized() - Vector((sin(angle), cos(angle)))).length < .0001
            assert abs(y - .121) < .0001
        assert nodes["Stage"].get("translation", [0, 0, 0]) == [0, 0, 0]
        assert set(nodes["Stage"]["children"]) == set(range(len(nodes))) - {list(nodes).index("Stage")}
    else:
        assert 1.0 < high[0] - low[0] < 1.10
    for key in SECTOR_NAMES if name == "turntable-7p" else CITY_NAMES:
        pos = bpy.data.objects[key].matrix_world.translation
        hit, loc, _, _, obj, _ = bpy.context.scene.ray_cast(
            bpy.context.evaluated_depsgraph_get(), (pos.x, pos.y, 1), (0, 0, -1),
        )
        surfaces = {f"Sector{key[1:]}"} if name == "turntable-7p" else set(REGION_NAMES)
        assert hit and obj.name in surfaces and abs(pos.z - loc.z) < .00015, (key, pos, loc, obj)

    print(f"VERIFY {name}: {triangles:,} triangles | {len(data):,} bytes | "
          f"XYZ metres {tuple(round(b-a, 3) for a, b in zip(low, high))}", flush=True)
    print("Meshes:", ", ".join(mesh_names), flush=True)
    print("Empty nodes:", ", ".join(anchors), flush=True)
    return objects


def compare(name, objects):
    # Stage the subjects inside the existing bottle rig's lighting envelope.
    is_map = name == "pakistan-map"
    layout = Matrix.Translation((-.036, .012, 0)) @ Matrix.Scale(.225 if is_map else .152, 4)
    for obj in objects:
        if obj.parent is None:
            obj.matrix_world = layout @ obj.matrix_world
    bpy.ops.import_scene.gltf(filepath=str(drizzl.GLB))
    bottle = Matrix.Translation((.151, -.009, 0)) @ Matrix.Scale(.68, 4)
    reference = [obj for obj in bpy.context.selected_objects if obj.parent is None]
    assert {obj.name for obj in reference} == {"Glass", "Sauce", "Label", "NeckSleeve", "Cap"}
    for obj in reference:
        obj.matrix_world = bottle @ obj.matrix_world
    scene, camera = drizzl.studio()
    position = (.11, -.76, .81) if is_map else (.13, -.81, .67)
    drizzl.render(scene, camera, f"compare-{name}.png", position, (.012, -.008, .036), .375, 1500, 1100)


def elevation(x, y):
    north = exp(-(((x - .245) / .23)**2 + ((y - .345) / .18)**2))
    west = exp(-(((x + .20) / .22)**2 + ((y - .045) / .26)**2))
    fold = noise(Vector((17*x + 13*y, 47*y - 18*x, 3.2)))
    detail = noise(Vector((74*x, 83*y, 7.6)))
    return .086 + north * (.021 + .017*fold + .006*detail) + west * (.006 + .006*fold)


def relief_patch(rings, center):
    points, edges = [], []
    for ring in rings:
        corners = [Vector(point) - center for point in ring]
        first = len(points)
        for a, b in zip(corners, corners[1:] + corners[:1]):
            count = max(1, ceil((b-a).length / .007))
            points.extend(a.lerp(b, i/count) for i in range(count))
        edges.extend((i, i+1) for i in range(first, len(points)-1))
        edges.append((len(points)-1, first))

    # A staggered interior grid keeps triangles compact through the terrain.
    step = .0095
    low_x, high_x = min(p.x for p in points), max(p.x for p in points)
    low_y, high_y = min(p.y for p in points), max(p.y for p in points)
    for row in range(ceil(low_y / step), ceil(high_y / step)):
        shift = .5 * (row % 2)
        for col in range(ceil(low_x / step - shift), ceil(high_x / step - shift)):
            points.append(Vector(((col + shift)*step, row*step)))

    points, _, top, *_ = delaunay_2d_cdt(points, edges, [], 1, .000008, False)
    assert top
    used = sorted({index for face in top for index in face})
    remap = {index: i for i, index in enumerate(used)}
    points = [points[index] for index in used]
    top = [tuple(remap[index] for index in face) for face in top]
    assert all((points[b] - points[a]).cross(points[c] - points[a]) > 0 for a, b, c in top)
    counts = Counter(tuple(sorted((a, b))) for face in top for a, b in zip(face, face[1:] + face[:1]))
    boundary = [(a, b) for face in top for a, b in zip(face, face[1:] + face[:1])
                if counts[tuple(sorted((a, b)))] == 1]

    height = [elevation(*point) for point in points]
    delta = .00025
    top_normals = [
        Vector((elevation(x-delta, y) - elevation(x+delta, y),
                elevation(x, y-delta) - elevation(x, y+delta), 2*delta)).normalized()
        for x, y in points
    ]
    n = len(points)
    vertices = [(*point, z) for point, z in zip(points, height)] + [(*point, .065) for point in points]
    faces = top + [tuple(i+n for i in reversed(face)) for face in top]
    down = (0, 0, -1)
    normals = [tuple(top_normals[i] for i in face) for face in top] + [(down,)*3 for _ in top]
    edge_dir = {a: (points[b] - points[a]).normalized() for a, b in boundary}
    previous = {b: a for a, b in boundary}
    bevel_profile = ((.00044, .00012, .31), (.00077, .00045, .63), (.00089, .00089, 1))
    bands, band_normals = [], []
    for offset, drop, blend in bevel_profile:
        indices, incline = {}, {}
        for a, b in boundary:
            u, v = edge_dir[previous[a]], edge_dir[a]
            miter = Vector((u.y + v.y, -u.x - v.x)).normalized()
            length = min((points[a]-points[previous[a]]).length, (points[b]-points[a]).length)
            shift = min(offset / max(.45, miter.dot(Vector((v.y, -v.x)))), .38 * length)
            indices[a] = len(vertices)
            vertices.append((*(points[a] + miter*shift), height[a] - drop))
            horizontal = Vector((*miter, 0))
            incline[a] = top_normals[a].lerp(horizontal, blend).normalized()
        bands.append(indices)
        band_normals.append(incline)

    for a, b in boundary:
        chain_a = [a, *(band[a] for band in bands), a+n]
        chain_b = [b, *(band[b] for band in bands), b+n]
        an = [top_normals[a], *(band[a] for band in band_normals), band_normals[-1][a]]
        bn = [top_normals[b], *(band[b] for band in band_normals), band_normals[-1][b]]
        for i in range(len(chain_a)-1):
            faces.append((chain_b[i], chain_a[i], chain_a[i+1], chain_b[i+1]))
            normals.append((bn[i], an[i], an[i+1], bn[i+1]))
    return vertices, faces, normals


def pakistan_map():
    data = json.loads((ROOT / "assets-src/pakistan-map-geometry.json").read_text())
    outlines = [p for region in data.values() for poly in region["polygons"] for p in poly[0]]
    center = Vector(tuple((min(p[i] for p in outlines) + max(p[i] for p in outlines)) / 2 for i in range(2)))

    h, k = .538, .491
    outline = [(-k, -h), (k, -h), (h, -k), (h, k),
               (k, h), (-k, h), (-h, k), (-h, -k)]
    pilot.join("Base", [
        prism("Recessed foot", [(x*.968, y*.939) for x, y in outline], 0, .019,
              pilot.material("Map shadow plinth", "756957"), .004),
        prism("Sandstone cut", [(x, y*.970) for x, y in outline], .012, .064,
              pilot.material("Map sandstone", "cbb696", .59), .007),
        prism("Fine cream lip", [(x*1.002, y*.972) for x, y in outline], .058, .068,
              pilot.material("Map cream edging", "fff2d7", .59), .0024),
        prism("Muted teal field", [(x*.986, y*.956) for x, y in outline], .066, .071,
              pilot.material("Map teal field", "68999a", .57), .0017),
    ])

    palette = ("b2b383", "e1ccab", "728860", "d5ae79", "b7c1a0", "82a991", "fff2d7")
    for name, color in zip(REGION_NAMES, palette):
        vertices, faces, normals = [], [], []
        for rings in data[name]["polygons"]:
            coords, patch, patch_normals = relief_patch(rings, center)
            faces.extend(tuple(len(vertices) + index for index in face) for face in patch)
            vertices.extend(coords)
            normals.extend(n for face in patch_normals for n in face)
        mat = pilot.material(f"{name} ceramic", color, .63)
        obj = pilot.mesh(name, vertices, faces, [mat], smooth=True)
        obj.data.normals_split_custom_set(normals)

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def land_point(point, lift=0):
        hit, position, _, _, obj, _ = bpy.context.scene.ray_cast(
            depsgraph, (*point, 1), (0, 0, -1),
        )
        assert hit and obj.name in REGION_NAMES, (tuple(point), obj.name if obj else None)
        return (position.x, position.y, position.z + lift)

    river = pilot.material("Indus blue-green inlay", "6b9692", .51)
    vertices, faces = [], []
    for name, region in data.items():
        for city, point in region["cities"].items():
            empty(city, land_point(Vector(point) - center))
        for line in region["river"]:
            points = [Vector(p) - center for p in line]
            first = len(vertices)
            for i, p in enumerate(points):
                direction = (points[min(i+1, len(points)-1)] - points[max(0, i-1)]).normalized()
                width = .0011 if name == "Sindh" else .00088
                across = Vector((-direction.y, direction.x)) * width
                vertices.extend(land_point(p + across*side, .00045) for side in (1, -1))
            faces.extend((j, j+1, j+3, j+2) for j in range(first, len(vertices)-2, 2))
    pilot.mesh("Indus", vertices, faces, [river], smooth=True)


def main():
    models = {
        "pakistan-map": (pakistan_map, 60_000, ("Base", *REGION_NAMES, "Indus"), CITY_NAMES),
        "turntable-7p": (turntable, 40_000, (
            "ShadowPlinth", "StoneFascia", "BrassRim", "StoneDeck", "Hub",
            *(f"Sector{i}" for i in range(1, 8)), *(f"Divider{i}" for i in range(1, 8)),
        ), ("Stage", *SECTOR_NAMES)),
    }
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [arg for arg in args if not arg.startswith("--cycles-device=")]
    for name in names or models:
        build, limit, mesh_names, anchors = models[name]
        pilot.reset()
        build()
        bpy.ops.export_scene.gltf(
            filepath=str(drizzl.MODELS / f"{name}.glb"), export_format="GLB", export_yup=True,
            export_image_format="JPEG", export_jpeg_quality=89, export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6, export_draco_position_quantization=17,
            export_draco_normal_quantization=12, export_draco_texcoord_quantization=15,
            export_cameras=False, export_lights=False, export_animations=False,
        )
        compare(name, verify(name, limit, mesh_names, anchors))


if __name__ == "__main__":
    main()
