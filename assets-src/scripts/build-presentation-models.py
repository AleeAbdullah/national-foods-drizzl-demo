"""Build and compare three presentation GLBs with Blender background Python.

blender -b --python-exit-code 1 -P assets-src/scripts/build-presentation-models.py
Pass model names after -- to build a subset, or --compare-only to reuse exports.
"""
import importlib.util
import json
import math
import random
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt


sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_drizzl as drizzl

pilot_spec = importlib.util.spec_from_file_location(
    "pilot", Path(__file__).with_name("build-pilot-assets.py")
)
pilot = importlib.util.module_from_spec(pilot_spec)
pilot_spec.loader.exec_module(pilot)

LAND_RADIUS = .510
PAKISTAN_RADIUS = .514
PAKISTAN_COORD = (69.35, 30.38)
ANCHORS = {
    "Pakistan": PAKISTAN_COORD,
    "MiddleEast": (46.6753, 24.7136),
    "UK": (-.1276, 51.5072),
    "Canada": (-79.3832, 43.6532),
    "Bangladesh": (90.4125, 23.8103),
}


def empty(name, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.empty_display_size = .014
    return obj


def direction(lon, lat):
    lon, lat = math.radians(lon - PAKISTAN_COORD[0]), math.radians(lat)
    return Vector((math.sin(lon) * math.cos(lat), -math.cos(lon) * math.cos(lat), math.sin(lat)))


def geography(dataset):
    base = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson"
    source = f"{base}/ne_110m_{dataset}.geojson"
    with urlopen(source, timeout=40) as response:
        return json.load(response)["features"]


def spherical_patch(polygon, radius, inner_radius):
    rings = [[direction(*p[:2]) for p in ring[:-1]] for ring in polygon]
    center = sum(rings[0], Vector()).normalized()
    east = Vector((0, 0, 1)).cross(center).normalized()
    if east.length < .5:
        east = Vector((1, 0, 0))
    north = center.cross(east).normalized()

    def project(unit):
        plane = Vector((unit.dot(east), unit.dot(north)))
        return plane.normalized() * center.angle(unit) if plane.length > 1e-8 else plane

    def unproject(point):
        angle = point.length
        unit = point.normalized()
        return center * math.cos(angle) + (east * unit.x + north * unit.y) * math.sin(angle)

    vertices, edges = [], []
    step = math.radians(3.4)
    for ring in rings:
        start = len(vertices)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            count = max(1, math.ceil(a.angle(b, 0) / step))
            vertices.extend(project(a.lerp(b, index / count).normalized()) for index in range(count))
        end = len(vertices)
        edges.extend((index, index + 1) for index in range(start, end - 1))
        edges.append((end - 1, start))

    min_x, max_x = min(p.x for p in vertices), max(p.x for p in vertices)
    min_y, max_y = min(p.y for p in vertices), max(p.y for p in vertices)
    for row in range(math.ceil(min_y / step), math.floor(max_y / step) + 1):
        shift = .5 if row % 2 else 0
        for col in range(math.ceil(min_x / step), math.floor(max_x / step) + 1):
            vertices.append(Vector(((col + shift) * step, row * step)))
    coords, _, faces, *_ = delaunay_2d_cdt(vertices, edges, [], 1, 1e-6, False)
    used = sorted({index for face in faces for index in face})
    indices = {index: i for i, index in enumerate(used)}
    units = [unproject(coords[index]) for index in used]
    faces = [tuple(indices[index] for index in face) for face in faces]
    for i, (a, b, c) in enumerate(faces):
        if (units[b] - units[a]).cross(units[c] - units[a]).dot(units[a]) < 0:
            faces[i] = (a, c, b)
    counts = Counter(tuple(sorted((a, b))) for face in faces for a, b in zip(face, face[1:] + face[:1]))
    boundary = [(a, b) for face in faces for a, b in zip(face, face[1:] + face[:1])
                if counts[tuple(sorted((a, b)))] == 1]
    points = [unit * radius for unit in units]
    normals = [[units[index] for index in face] for face in faces]
    top_count = len(faces)
    # The outer two lofts round the coastline before it meets the ocean.
    boundary_indices = sorted({index for edge in boundary for index in edge})
    shoulder, foot = {}, {}
    for index in boundary_indices:
        shoulder[index] = len(points)
        points.append(units[index] * (radius - .0020))
        foot[index] = len(points)
        points.append(units[index] * inner_radius)
    for a, b in boundary:
        side = (units[b] - units[a]).cross(units[a] + units[b]).normalized()
        faces += [(b, a, shoulder[a], shoulder[b]), (shoulder[b], shoulder[a], foot[a], foot[b])]
        normals += [[units[b], units[a], side, side], [side] * 4]
    return points, faces, normals, top_count


def land_mesh(name, features, radius, inner_radius, materials):
    vertices, faces, normals, slots = [], [], [], []
    for feature in features:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"]
        if geometry["type"] == "Polygon":
            polygons = [polygons]
        for polygon in polygons:
            points, patch_faces, patch_normals, top_count = spherical_patch(polygon, radius, inner_radius)
            faces.extend(tuple(len(vertices) + index for index in face) for face in patch_faces)
            vertices.extend(points)
            normals.extend(normal for face in patch_normals for normal in face)
            slots.extend([0] * top_count + [1] * (len(patch_faces) - top_count))
    obj = pilot.mesh(name, vertices, faces, materials, slots, smooth=True)
    obj.data.normals_split_custom_set(normals)
    return obj


def globe():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=.5)
    ocean = bpy.context.object
    ocean.name = ocean.data.name = "Ocean"
    ocean.data.materials.append(pilot.material("Muted teal ocean", "68999a", .53))
    for poly in ocean.data.polygons:
        poly.use_smooth = True
    land_mesh("Land", geography("land"), LAND_RADIUS, .496, [
        pilot.material("Cream land", "e7dbc2", .65), pilot.material("Sand coastline", "cbb696", .65),
    ])
    country = next(f for f in geography("admin_0_countries") if f["properties"]["ADM0_A3"] == "PAK")
    highlight = land_mesh("PakistanSurface", [country], PAKISTAN_RADIUS, .507, [
        pilot.material("Pakistan", "d5ae79", .60), pilot.material("Pakistan edge", "b48a5e", .62),
    ])
    highlight.data.name = "Pakistan"
    for name, point in ANCHORS.items():
        radius = PAKISTAN_RADIUS if name == "Pakistan" else LAND_RADIUS
        anchor = empty(name, radius * direction(*point))
        if name == "Pakistan":
            highlight.parent = anchor
            highlight.location = -anchor.location


def principled(name, color, roughness, metallic):
    mat, shader = drizzl.material(name, (*pilot.rgb(color), 1), roughness)
    shader.inputs["Metallic"].default_value = metallic
    return mat


def bevel_box(name, x, y, z, width, depth, height, mat, rounding, segments=3):
    obj = pilot.box(name, x, y, z, width, depth, height, mat)
    bpy.context.view_layer.objects.active = obj
    bevel = obj.modifiers.new("Rounded edges", "BEVEL")
    bevel.width = rounding
    bevel.segments = segments
    bevel.harden_normals = True
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    for face in obj.data.polygons:
        face.use_smooth = True
    weighted = obj.modifiers.new("Weighted face normals", "WEIGHTED_NORMAL")
    weighted.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=weighted.name)
    return obj


def svg_texture(name, svg, width, height, roughness, scratch, metallic=0):
    source = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{svg}</svg>'
    path = Path(scratch) / f"{name}.png"
    font = "/System/Library/Fonts/Supplemental/Arial.ttf"
    subprocess.run(["magick", "-font", font, "-background", "none", "svg:-", f"PNG24:{path}"],
                   input=source.encode(), check=True)
    image = bpy.data.images.load(str(path))
    image.pack()
    mat, shader = drizzl.material(name, (1, 1, 1, 1), roughness)
    shader.inputs["Metallic"].default_value = metallic
    texture = mat.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    texture.extension = "EXTEND"
    mat.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return mat


def flat_texture(name, x, y, z, width, height, mat):
    verts = [(x - width/2, y, z), (x + width/2, y, z),
             (x + width/2, y, z + height), (x - width/2, y, z + height)]
    obj = pilot.mesh(name, verts, [(0, 1, 2, 3)], [mat])
    layer = obj.data.uv_layers.new()
    for loop, coords in zip(layer.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = coords
    return obj


def svg_text(x, y, text, size, color, font="Arial", bold=False, align="middle"):
    filename = f"{font}{' Bold' if bold else ''}.ttf"
    family = f"/System/Library/Fonts/Supplemental/{filename}"
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'text-anchor="{align}" fill="#{color}">{text}</text>')


# Body profile, printed panel and cap share one turning so their geometry stays watertight.
# Profile entries are normalized height and radius.
SQUEEZE = [(0,.85),(.022,.96),(.065,1),(.54,1),(.64,.99),(.69,.94),(.75,.78),(.84,.44),
           (.875,.385),(.88,.49),(.905,.53),(.96,.53),(.988,.43),(1,.32)]
GLASS = [(0,.82),(.018,.96),(.045,1),(.58,1),(.66,.96),(.73,.81),(.82,.51),(.875,.42),
         (.898,.42),(.901,.51),(.916,.55),(.977,.55),(1,.50)]
JAR = [(0,.85),(.03,.97),(.075,1),(.65,1),(.76,.96),(.84,.85),(.86,.86),(.865,.99),
       (.90,1),(.976,1),(1,.92)]
SQUARE = [(0,.80),(.02,.95),(.06,1),(.59,1),(.65,.96),(.74,.69),(.81,.48),(.86,.45),
          (.87,.55),(.885,.59),(.976,.59),(1,.54)]
SKU = [
    ("Tomato Ketchup", "TOMATO", "KETCHUP", "bb322c", "f0d6a0", "9d2428", "eee2bd", SQUEEZE, .221, .035),
    ("Dijon Mustard", "DIJON", "MUSTARD", "d39d29", "3e5938", "c48718", "f2e0af", SQUEEZE, .188, .034),
    ("Smoky BBQ", "SMOKY", "BBQ", "522b22", "b67c43", "412823", "23201d", GLASS, .216, .033),
    ("Sweet Chilli", "SWEET", "CHILLI", "c65023", "efc454", "9d3926", "651d18", GLASS, .237, .029),
    ("Chilli Crunch", "CHILLI", "CRUNCH", "9b3e21", "f0ae55", "924019", "8f2a1d", JAR, .121, .039),
    ("Tomato Relish", "TOMATO", "RELISH", "9d3021", "e2d7b0", "81421f", "3d5140", JAR, .137, .036),
    ("Hot Pepper", "HOT", "PEPPER", "dd5731", "f5cc79", "a23120", "272520", SQUARE, .178, .025),
    ("Honey Mustard", "HONEY", "MUSTARD", "d6a33d", "e7cb86", "74442a", "e8e0ce", SQUARE, .190, .033),
]


def sleeve_atlas(scratch):
    pixels = []
    for index, (_, first, second, body, paper, ink, _, _, _, _) in enumerate(SKU):
        x, y = index % 2 * 1024, index // 2 * 256
        pixels.append(f'<g transform="translate({x},{y})"><rect width="1024" height="256" fill="#{paper}"/>'
                      f'<path d="M0 24H1024 M0 228H1024" stroke="#{ink}" stroke-width="5"/>')
        pixels.append(f'<ellipse cx="512" cy="64" rx="27" ry="15" fill="#{body}"/>'
                      f'<path d="M504 56q18 -20 32 -20q-6 15 -22 22" fill="#{ink}"/>')
        pixels.append(svg_text(512, 134, first, 56, ink, "Georgia", True))
        pixels.append(svg_text(512, 183, second, 44, ink, bold=True))
        pixels.append(f'<path d="M430 202h164" stroke="#{body}" stroke-width="3"/>')
        pixels.append("</g>")
    return svg_texture("Generic sauce sleeves", "".join(pixels), 2048, 1024, .46, scratch)


def sauce(index, sleeve):
    name, _, _, color, _, _, cap_color, profile, height, radius = SKU[index]
    body = pilot.material(f"{name} sauce", color, .37, .23)
    cap = pilot.material(f"{name} cap", cap_color, .41)
    is_jar = profile is JAR
    low, high = (2, 3)
    cap_start = len(profile) - (4 if is_jar else 5)
    segments = 18
    # Orient the atlas panel to the front and leave the seam at the back.
    rings = []
    for level, width in profile:
        vertices = []
        for segment in range(segments):
            angle = math.tau * segment / segments + math.pi / 2
            shape = (abs(math.cos(angle))**4 + abs(math.sin(angle))**4)**(-.25) if profile is SQUARE else 1
            vertices.append((radius * width * shape * math.cos(angle),
                             radius * width * shape * math.sin(angle), height * level))
        rings.append(vertices)
    obj = pilot.loft(f"{name} package", rings, [body, sleeve, cap],
                     lambda k, _: 1 if low <= k < high else (2 if k >= cap_start else 0),
                     caps=(0, 2), smooth=True)
    for poly in obj.data.polygons[-2:]:
        poly.use_smooth = False
    layer = obj.data.uv_layers.new()
    x, y = index % 2 * .5, 1 - (index // 2 + 1) * .25
    for poly in obj.data.polygons:
        if poly.material_index == 1:
            segment = poly.index % segments
            a = x + .001 + .498 * (segment / segments)
            b = x + .001 + .498 * ((segment + 1) / segments)
            for loop, coords in zip(poly.loop_indices, [(a,y+.002),(b,y+.002),(b,y+.248),(a,y+.248)]):
                layer.data[loop].uv = coords
    return obj


def retail_shelf(scratch):
    metal = principled("Ivory powder-coated steel", "eeeae0", .36, .14)
    back = principled("Warm grey back panels", "c8ccc2", .49, .06)
    rail = principled("Pale aluminium rails", "a2aca7", .30, .37)
    recess = pilot.material("Recessed fittings", "6a7772", .52)
    fascia = pilot.material("Slate green kickplate", "505f57", .50)
    levels = (.142, .490, .838, 1.186)
    series = [
        [0,0,0,1,1,2,2,2,3,3,3],
        [5,5,4,4,4,6,6,6,7,7,7],
        [0,0,0,1,1,1,3,3,2,2,2],
        [3,3,3,6,6,None,7,7,0,0,0],
    ]
    uprights = [bevel_box("Upright", x, .179, .015, .048, .071, 1.585, metal, .004)
                for x in (-.575, .575)]
    back_panels = [bevel_box("Backing", 0, .201, z, 1.119, .020, .348, back, .002)
                   for z in (.130, .480, .830, 1.180)]
    for x in (-.575, .575):
        uprights.append(bevel_box("Gondola foot", x, .004, 0, .053, .437, .055, metal, .004))
        back_panels.extend(pilot.box("Upright perforation", x, .1428, .19 + .039 * i,
                                    .013, .001, .017, recess) for i in range(35))
    pilot.join("Perforated uprights and panels", uprights + back_panels)
    pilot.join("Gondola trim", [
        bevel_box("Toe kick", 0, -.162, 0, 1.124, .068, .103, fascia, .004),
        bevel_box("Header rail", 0, .182, 1.529, 1.151, .077, .071, metal, .004),
        bevel_box("Header inset", 0, .140, 1.548, 1.045, .008, .020, rail, .002),
    ])
    tags = '<rect width="384" height="160" fill="#eeede0"/>'
    tags += '<path d="M0 0h384v29H0z" fill="#a1ac92"/>'
    tags += svg_text(20, 70, "SAUCE", 23, "34403b", bold=True, align="start")
    tags += svg_text(20, 131, "Rs 349", 49, "262b26", bold=True, align="start")
    tags += ''.join(f'<rect x="{214+8*i}" y="62" width="{2+i%3}" height="63" fill="#37413b"/>'
                    for i in range(19))
    ticket_mat = svg_texture("Price ticket", tags, 384, 160, .72, scratch)
    sleeve = sleeve_atlas(scratch)
    models = [sauce(index, sleeve) for index in range(len(SKU))]
    groups = [empty(item[0] + " stock") for item in SKU]
    first_instances = set()
    rng = random.Random(431)
    for row, (z, lineup) in enumerate(zip(levels, series), start=1):
        shelf_parts = [
            bevel_box("Deck", 0, -.002, z - .031, 1.15, .384, .031, metal, .004),
            bevel_box("Price channel", 0, -.201, z - .029, 1.148, .020, .036, rail, .002),
            bevel_box("Channel insert", 0, -.2118, z - .024, 1.130, .002, .025, back, .0008),
        ]
        tickets = []
        for col, index in enumerate(lineup):
            x = (col - 5) * .1025
            if index is None:
                empty("DrizzlSlot", (x, -.128, z))
                continue
            tickets.append(flat_texture("Price ticket", x, -.213, z - .022, .053, .020, ticket_mat))
            for y in (-.127, -.024):
                prototype = models[index]
                if index in first_instances:
                    obj = prototype.copy()
                    bpy.context.collection.objects.link(obj)
                else:
                    obj = prototype
                    first_instances.add(index)
                obj.parent = groups[index]
                obj.location = (x + rng.uniform(-.003, .003), y + rng.uniform(-.003, .003), z)
                obj.rotation_euler.z = rng.uniform(-.12, .12)
        pilot.join(f"Shelf {row:02}", shelf_parts)
        pilot.join(f"Price tickets {row:02}", tickets)
    assert len(first_instances) == len(SKU)


def catmull(p0, p1, p2, p3, t):
    return .5 * (2*p1 + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t*t*t)


def wing(name, keys, silver):
    # Rounded lenticular sections roll and narrow as each ribbon rises.
    sections = []
    for i in range(len(keys) - 1):
        p0, p1, p2, p3 = [keys[min(len(keys) - 1, max(0, j))] for j in range(i - 1, i + 3)]
        sections.extend([tuple(catmull(*values, tick / 8) for values in zip(p0, p1, p2, p3))
                         for tick in range(8)])
    sections.append(keys[-1])
    loops = []
    for x, y, z, w, d, angle in sections:
        loop = []
        for index in range(40):
            theta = math.tau * index / 40
            u, v = max(.00035, w) * math.cos(theta), max(.0003, d) * math.sin(theta)
            loop.append((x + math.cos(angle)*u - math.sin(angle)*v,
                         y + math.sin(angle)*u + math.cos(angle)*v, z))
        loops.append(loop)
    return pilot.loft(name, loops, [silver], smooth=True)


def silver_award(scratch):
    silver = principled("Polished silver", "d6dfeb", .15, 1)
    charcoal = principled("Honed charcoal stone", "292a2c", .42, 0)
    trim = principled("Satin nickel", "989da3", .29, 1)
    bevel_box("Charcoal pedestal", 0, 0, 0, .123, .081, .047, charcoal, .0032, 5)
    bevel_box("Silver pedestal inlay", 0, 0, .039, .1235, .0815, .0031, trim, .0012)
    bevel_box("Plaque backing", 0, -.041, .008, .087, .0023, .026, trim, .0010)
    plate = '<rect width="1024" height="304" fill="#797d80"/>'
    plate += '<rect x="13" y="13" width="998" height="278" rx="14" fill="#aeb3b5" stroke="#dbdee1" stroke-width="3"/>'
    rng = random.Random(951)
    for i in range(25, 286):
        color = rng.choice(("d4d9dc", "5f6366", "989da0", "b2b9bc"))
        plate += f'<path d="M21 {i}h982" stroke="#{color}" opacity=".12"/>'
    plate += '<path d="M356 166h312" stroke="#62686a" stroke-width="3"/>'
    for cx in (56, 968):
        plate += f'<circle cx="{cx}" cy="152" r="12" fill="#767b80" stroke="#e1e4e7" stroke-width="2"/>'
        plate += f'<path d="M{cx-5} 156l10 -8" stroke="#4b5154" stroke-width="2"/>'
    plate += svg_text(512, 131, "Silver Effie", 99, "dce0e2", "Georgia", True)
    plate += svg_text(512, 128, "Silver Effie", 99, "303438", "Georgia", True)
    plate += svg_text(512, 243, "Karachi Khaas", 66, "dce0e2")
    plate += svg_text(512, 240, "Karachi Khaas", 66, "323639")
    engraving = svg_texture("Silver Effie Karachi Khaas", plate, 1024, 304, .46, scratch, .35)
    flat_texture("Engraved plaque", 0, -.04221, .009, .085, .024, engraving)
    wing("Tall silver ribbon", [
        (-.019,.005,.046,.014,.006,-.17), (-.023,.003,.075,.022,.008,-.34),
        (-.022,.003,.109,.024,.008,-.62), (-.006,-.002,.147,.027,.007,-.77),
        (.016,-.001,.180,.027,.006,-.33), (.032,.008,.212,.020,.005,.15),
        (.035,.018,.237,.012,.003,.66), (.031,.021,.250,.0012,.001,.92),
    ], silver)
    wing("Short silver ribbon", [
        (.015,.005,.046,.011,.006,.18), (.019,.001,.075,.014,.006,.38),
        (.023,-.008,.106,.018,.006,.65), (.019,-.017,.134,.019,.006,.57),
        (.006,-.026,.155,.011,.004,.31), (-.013,-.026,.169,.001,.001,.15),
    ], silver)


def export_model(name, build):
    pilot.reset()
    with tempfile.TemporaryDirectory(prefix=f"{name}-", dir=drizzl.ROOT / "assets-src") as scratch:
        if name == "globe":
            build()
        else:
            build(scratch)
        bpy.ops.export_scene.gltf(
            filepath=str(drizzl.MODELS / f"{name}.glb"), export_format="GLB", export_yup=True,
            export_image_format="AUTO", export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6, export_draco_position_quantization=17,
            export_draco_normal_quantization=12, export_draco_texcoord_quantization=15,
            export_gpu_instances=name == "retail-shelf", export_cameras=False, export_lights=False,
            export_animations=False,
        )


def verify_model(name, max_tris, expected_height):
    path = drizzl.MODELS / f"{name}.glb"
    data = path.read_bytes()
    magic, version, total, size, chunk = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, total, chunk) == (b"glTF", 2, len(data), b"JSON")
    gltf = json.loads(data[20:20+size])
    assert all("KHR_draco_mesh_compression" in primitive.get("extensions", {})
               for mesh in gltf["meshes"] for primitive in mesh["primitives"])
    assert all("uri" not in image for image in gltf.get("images", []))
    assert all("scale" not in node and "rotation" not in node for node in gltf["nodes"])
    node_map = {node["name"]: node for node in gltf["nodes"]}
    if name == "globe":
        assert set(node_map) == {*ANCHORS, "Ocean", "Land", "PakistanSurface"}
        assert all("mesh" not in node_map[key] for key in ANCHORS)
        assert gltf["meshes"][node_map["PakistanSurface"]["mesh"]]["name"] == "Pakistan"
        assert node_map["Pakistan"]["translation"][2] > .42
    elif name == "retail-shelf":
        assert "EXT_mesh_gpu_instancing" in gltf.get("extensionsUsed", [])
        assert "mesh" not in node_map["DrizzlSlot"]
    pilot.reset()
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    objects = list(bpy.context.scene.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    for obj in meshes:
        obj.data.calc_loop_triangles()
    triangles = sum(len(obj.data.loop_triangles) for obj in meshes)
    assert triangles <= max_tris, (name, triangles)
    assert all(max(image.size) <= 2048 for image in bpy.data.images)
    zs = [(obj.matrix_world @ vertex.co).z for obj in meshes for vertex in obj.data.vertices]
    assert abs(max(zs) - min(zs) - expected_height) < .025, (name, min(zs), max(zs))
    assert abs(min(zs) - (-.5 if name == "globe" else 0)) < .01
    counts = Counter(obj.name.partition(".")[0] for obj in objects)
    print(f"VERIFY {name}: {triangles:,} triangles | {len(data):,} bytes")
    print("GLTF nodes:", ", ".join(node_map))
    print("GLTF meshes:", ", ".join(mesh["name"] for mesh in gltf["meshes"]))
    print("Imported objects:", ", ".join(f"{obj} ({count})" if count > 1 else obj
                                        for obj, count in counts.items()))
    return objects


def compare(name, objects):
    # Fit the exported model inside the original bottle lighting envelope.
    # Light positions, powers, ground, exposure and world remain exactly the same.
    stages = {
        "globe": (.205, (-.04, .014, .105), .66, (.095, -.002, 0),
                  (.025, -.91, .174), (.019, 0, .105), .340, 1450, 1100),
        "retail-shelf": (.126, (-.034, .012, 0), .126, (.070, -.023, 0),
                         (.26, -.91, .252), (-.015, 0, .102), .295, 1500, 1200),
        "silver-award": (.80, (-.072, .010, 0), .80, (.060, -.003, 0),
                         (.160, -.91, .158), (-.010, 0, .100), .272, 1460, 1200),
    }
    model_scale, model_pos, bottle_scale, bottle_pos, position, target, width, rx, ry = stages[name]
    stage_matrix = Matrix.Translation(model_pos) @ Matrix.Scale(model_scale, 4)
    for obj in objects:
        if obj.parent is None:
            obj.matrix_world = stage_matrix @ obj.matrix_world
    bpy.ops.import_scene.gltf(filepath=str(drizzl.GLB))
    reference = [obj for obj in bpy.context.selected_objects if obj.parent is None]
    assert {obj.name for obj in reference} == {"Glass", "Sauce", "Label", "NeckSleeve", "Cap"}
    stage_matrix = Matrix.Translation(bottle_pos) @ Matrix.Scale(bottle_scale, 4)
    for obj in reference:
        obj.matrix_world = stage_matrix @ obj.matrix_world
    scene, camera = drizzl.studio()
    drizzl.render(scene, camera, f"compare-{name}.png", position, target, width, rx, ry)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = [arg for arg in args if not arg.startswith("--cycles-device=")]
    models = {
        "globe": (globe, 60_000, 1.02),
        "retail-shelf": (retail_shelf, 80_000, 1.60),
        "silver-award": (silver_award, 20_000, .25),
    }
    if unknown := set(args) - {*models, "--model-only", "--compare-only"}:
        raise ValueError(f"Unknown arguments: {sorted(unknown)}")
    for name in [name for name in models if name in args] or models:
        build, limit, height = models[name]
        if "--compare-only" not in args:
            export_model(name, build)
        imported = verify_model(name, limit, height)
        if "--model-only" not in args:
            compare(name, imported)
