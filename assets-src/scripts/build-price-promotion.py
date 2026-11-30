"""Build the Price and Promotion props, then verify and render their GLBs.

Run with blender -b -t 8 --python-exit-code 1 --python
assets-src/scripts/build-price-promotion.py -- [balance-scale|billboard] [--metal].
Run billboard_textures.py before building the billboard.
"""

import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import interpolate_bezier

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_family import render_studio
import build_drizzl as bottle

spec = importlib.util.spec_from_file_location("partner", HERE / "build-partner-props.py")
partner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(partner)

pilot = partner.pilot
paint, rounded, cylinder, rod = partner.paint, partner.rounded, partner.cylinder, partner.rod
PAN_SURFACE, PAN_RIM, PAN_PIN = .098, (.065, .111), (.0096, .365)
HANGER_RADIUS = .00155


def assembled(name, objects, origin=(0, 0, 0)):
    mesh = pilot.join(name, objects) if len(objects) > 1 else objects[0]
    mesh.name = mesh.data.name = name
    mesh.data.transform(Matrix.Translation(-Vector(origin)) @ mesh.matrix_world)
    mesh.matrix_world = Matrix.Translation(origin)
    return mesh


def turn(name, profile, mat, count=72, x=0):
    return pilot.lathe(name, profile, mat, n=count, x=x, smooth=True)


def balance_scale():
    brass = paint("Satin brass", "d4a258", .32, .87)
    bright = paint("Burnished brass edges", "eac079", .24, .9)
    dark = paint("Aged brass recesses", "825333", .38, .85)
    stone = paint("Black-green serpentine stone", "26312c", .33, .08, .28)
    pivot = .390
    hang_z = .370
    hang_x = .181

    plinth = rounded("Stone plinth", (0, 0, .017), (.245, .141, .030), stone, .0135, 6)
    tint = plinth.data.color_attributes.new(name="Stone mottling", type="FLOAT_COLOR", domain="POINT")
    shader = stone.node_tree.nodes.get("Principled BSDF")
    color_node = stone.node_tree.nodes.new("ShaderNodeVertexColor")
    color_node.layer_name = tint.name
    stone.node_tree.links.new(color_node.outputs["Color"], shader.inputs["Base Color"])
    for vertex, entry in zip(plinth.data.vertices, tint.data, strict=True):
        x, y, z = vertex.co
        vein = (.5 + .5 * math.sin(49*x + 30*y + 5*math.sin(25*y))) ** 8
        entry.color = (.014+.020*vein, .023+.021*vein, .020+.017*vein, 1)
    parts = [plinth,
             rounded("Plinth trim", (0, 0, .032), (.223, .122, .006), dark, .0025, 4),
             turn("Pedestal foot", [
                 (.034, .049), (.036, .052), (.041, .052), (.044, .049),
                 (.046, .042), (.052, .040), (.055, .033), (.062, .028),
                 (.070, .025), (.083, .019), (.093, .017), (.096, .016)], brass),
             turn("Turned column", [
                 (.087, .014), (.094, .019), (.103, .019), (.110, .014),
                 (.124, .012), (.153, .011), (.192, .010), (.240, .010),
                 (.287, .011), (.329, .012), (.355, .016), (.375, .016),
                 (.394, .014), (.410, .013), (.419, .012), (.423, .009)
             ], brass),
             turn("Finial", [
                 (.416, .008), (.421, .010), (.425, .015), (.429, .016),
                 (.434, .014), (.438, .010), (.444, .005), (.449, .002), (.450, .0004)
             ], bright, 56)]
    for z, radius, depth in [(.006, .017, .012), (.049, .044, .005),
                             (.094, .020, .005), (.110, .016, .005),
                             (.350, .016, .005), (.416, .014, .005)]:
        if z == .006:
            parts.extend(cylinder("Foot", (x, y, z), radius, depth, dark, n=32)
                         for x in (-.085, .085) for y in (-.045, .045))
        else:
            parts.append(cylinder("Turned collar", (0, 0, z), radius, depth, bright, n=48))
    assembled("Base", parts)

    # A tapered oval casting sweeps down to the two hang points.
    sections = []
    for i in range(57):
        x = hang_x * (i-28)/28
        t = abs(x / hang_x)
        z = pivot + .010*math.sin(math.pi*t) - .020*t*t
        ry = .004 + .010*(1-t)**2
        rz = .005 + .013*(1-t)**2
        sections.append([(x, -.026+ry*math.cos(a*math.tau/24), z+rz*math.sin(a*math.tau/24))
                         for a in range(24)])
    arm = pilot.loft("Swept casting", sections, [brass], smooth=True)
    beam_parts = [arm,
                  cylinder("Pivot hub", (0, -.025, pivot), .021, .030, bright, (0, 1, 0), n=64),
                  cylinder("Pivot inset", (0, -.041, pivot), .0155, .0034, dark, (0, 1, 0), n=56),
                  cylinder("Pivot button", (0, -.0435, pivot), .011, .004, bright, (0, 1, 0), n=56)]
    for direction in (-1, 1):
        x = direction*hang_x
        beam_parts.append(cylinder("Clevis pin", (x, -.013, hang_z), .0075, .041, bright, (0, 1, 0), n=36))
    assembled("Beam", beam_parts, (0, 0, pivot))

    for direction, side in [(-1, "Left"), (1, "Right")]:
        x = direction*hang_x
        pan = turn("Spun brass tray", [
            (.092, .003), (.092, .043), (.093, .051), (.095, .056), (.100, .063),
            (.108, .068), (.112, .0685), (.114, .067), (.1145, .0645),
            (.113, .0625), (.108, .0615), (.102, .054), (.099, .047),
            (PAN_SURFACE, .041), (PAN_SURFACE, .003)
        ], brass, x=x)
        lip = pilot.loft("Rolled tray edge",
                         [pilot.ring(x, 0, z, r, 72) for z, r in
                          [(.1108, .0673), (.1116, .069), (.1133, .069), (.1149, .0674),
                           (.1141, .0651), (.1126, .066), (.1108, .0673)]],
                         [bright], caps=None, smooth=True)
        hardware = [pan, lip, cylinder("Hanger eye", (x, 0, hang_z-.005), .0108, .013, dark, n=36)]
        for a in (math.pi/2, 7*math.pi/6, 11*math.pi/6):
            rim = Vector((x + PAN_RIM[0]*math.cos(a), PAN_RIM[0]*math.sin(a), PAN_RIM[1]))
            eye = Vector((x + PAN_PIN[0]*math.cos(a), PAN_PIN[0]*math.sin(a), PAN_PIN[1]))
            hardware.extend([rod("Suspension rod", rim, eye, HANGER_RADIUS, bright),
                             cylinder("Rim rivet", rim, .0038, .005, dark, n=24)])
        origin = (x, 0, hang_z)
        pan = assembled("Pan"+side, hardware, origin)
        slot = bpy.data.objects.new(side+"Slot", None)
        bpy.context.collection.objects.link(slot)
        slot.parent = pan
        slot.location = (0, 0, PAN_SURFACE-hang_z)


def billboard():
    frame = paint("Petrol-grey enamel over structural steel", "344741", .41, .42, .14)
    galvanized = paint("Galvanized steel", "899490", .42, .67)
    dark = paint("Weathered catwalk and rear steel", "37423e", .55, .46)
    concrete = paint("Cast concrete", "79766a", .84)
    glass = paint("Floodlight lenses", "fff2d2", .32, .12)
    hazard = paint("Amber safety rail ends", "d9a347", .47, .14)

    supports = []
    for x in (-1.88, 1.88):
        supports.extend([
            rounded("Concrete footing", (x, .31, .095), (.62, .65, .19), concrete, .039, 4),
            rounded("Column shoe", (x, .31, .204), (.43, .46, .028), galvanized, .007, 3),
            rounded("Steel column", (x, .31, 1.66), (.244, .273, 2.94), frame, .024, 4),
            rounded("Column crown", (x, .31, 2.38), (.32, .33, .071), galvanized, .012, 3),
        ])
        for dx in (-.164, .164):
            for dy in (-.17, .17):
                supports.append(cylinder("Anchor bolt", (x+dx, .31+dy, .229), .026, .029, dark, n=12))
    supports.append(rounded("Column tie beam", (0, .33, 2.41), (4.17, .24, .165), frame, .012, 3))
    assembled("Supports", supports)

    structural = [rounded("Backing panel", (0, .018, 3.45), (5.91, .199, 1.99), dark, .018, 3)]
    for z in (2.44, 4.46):
        structural.append(rounded("Perimeter channel", (0, .024, z), (6, .235, .10), frame, .018, 4))
        structural.append(rounded("Channel lip", (0, -.096, z), (5.99, .029, .027), galvanized, .007, 3))
    for x in (-2.95, 2.95):
        structural.append(rounded("End channel", (x, .020, 3.45), (.10, .22, 1.95), frame, .016, 4))
    for z in (2.57, 3.45, 4.33):
        structural.append(rounded("Rear rail", (0, .273, z), (5.84, .126, .102), galvanized, .012, 3))
    for x in (-2.8, -1.87, -.94, 0, .94, 1.87, 2.8):
        structural.append(rounded("Rear stud", (x, .212, 3.45), (.069, .225, 1.81), frame, .009, 3))
    for x in (-2.80, -.94, .94):
        structural.append(rod("Rear diagonal brace", (x, .33, 2.60), (x+1.86, .33, 4.30), .029, dark))
    assembled("HoardingFrame", structural)

    deck = [
        rounded("Catwalk outer edge", (0, -.70, 1.69), (5.98, .070, .115), frame, .012, 3),
        rounded("Catwalk inner edge", (0, .095, 1.69), (5.98, .070, .115), frame, .012, 3),
    ]
    for i in range(57):
        x = (i-28)*.104
        deck.append(rounded("Deck grating", (x, -.298, 1.713), (.055, .756, .03), galvanized, .004, 1))
    for x in (-2.90, -1.87, 0, 1.87, 2.90):
        deck.append(rod("Guardrail stanchion", (x, -.70, 1.69), (x, -.70, 2.46), .018, dark))
    for x in (-1.88, 1.88):
        deck.extend([
            rounded("Catwalk bearer", (x, -.26, 1.67), (.098, .99, .071), frame, .012, 3),
            rod("Catwalk knee brace", (x, -.70, 1.65), (x, .30, 1.12), .028, frame),
        ])
    for z in (2.09, 2.45):
        for x in (-1, 1):
            deck.append(rod("Guardrail return", (x*2.90, -.70, z), (x*2.90, .15, z), .019, hazard))
            deck.append(rod("End of rail", (x*2.65, -.70, z), (x*2.90, -.70, z), .019, hazard))
        deck.append(rod("Guardrail", (-2.65, -.70, z), (2.65, -.70, z), .019, dark))
    assembled("Catwalk", deck)

    ladder = [rod("Ladder stile", (x, .19, .35), (x, .19, 1.82), .022, galvanized)
              for x in (2.06, 2.42)]
    for z in (.44, .70, .96, 1.22, 1.48, 1.74):
        ladder.append(rod("Ladder rung", (2.06, .19, z), (2.42, .19, z), .016, galvanized))
    for z in (.57, 1.57):
        ladder.append(rod("Ladder bracket", (1.88, .19, z), (2.09, .19, z), .027, frame))
    ladder.append(rounded("Ladder landing", (2.24, .14, 1.71), (.40, .24, .038), galvanized, .008, 3))
    assembled("AccessLadder", ladder)

    luminaires = []
    for x in (-2.35, -.78, .78, 2.35):
        curve = interpolate_bezier((x, .05, 4.47), (x, .05, 4.86),
                                   (x, -.61, 4.91), (x, -.66, 4.70), 17)
        luminaires.append(pilot.sweep("Curved conduit", [(*p, .029, 0) for p in curve], galvanized, n=14))
        luminaires.append(rounded("Floodlight housing", (x, -.66, 4.67), (.25, .145, .096), dark, .023, 4))
        luminaires.append(rounded("Floodlight lens", (x, -.654, 4.620), (.213, .106, .019), glass, .009, 4))
    assembled("Floodlights", luminaires)

    poster = bottle.printed("Drizz'l campaign vinyl", "textures/billboard/drizzl.webp", .79)
    partner.front_print("Poster", [(-2.91, -.084, 2.48), (2.91, -.084, 2.48),
                                   (2.91, -.084, 4.42), (-2.91, -.084, 4.42)], poster)


def export_verify(slug, limit, width, height):
    path = bottle.MODELS / f"{slug}.glb"
    assert bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True, export_apply=True,
        export_image_format="AUTO", export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6, export_draco_position_quantization=17,
        export_draco_normal_quantization=12, export_draco_texcoord_quantization=15,
        export_cameras=False, export_lights=False, export_animations=False,
    ) == {"FINISHED"}
    data = path.read_bytes()
    magic, version, size, json_size, kind = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON")
    doc = json.loads(data[20:20+json_size])
    assert "KHR_draco_mesh_compression" in doc["extensionsRequired"]
    assert all("KHR_draco_mesh_compression" in item["extensions"]
               for mesh in doc["meshes"] for item in mesh["primitives"])
    assert all("rotation" not in node and "scale" not in node for node in doc["nodes"])
    assert all("bufferView" in image for image in doc.get("images", []))
    pilot.reset()
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
    objects = {obj.name: obj for obj in bpy.context.scene.objects}
    assert objects.keys() == {node["name"] for node in doc["nodes"]}
    meshes = [obj for obj in objects.values() if obj.type == "MESH"]
    points = [obj.matrix_world @ vertex.co for obj in meshes for vertex in obj.data.vertices]
    tris = sum(len(obj.data.polygons) for obj in meshes)
    assert all(face.loop_total == 3 for obj in meshes for face in obj.data.polygons)
    assert 0 < tris <= limit
    assert abs(min(p.z for p in points)) < .00005
    assert abs(max(p.z for p in points)-height) < .02
    assert abs(max(p.x for p in points)-min(p.x for p in points)-width) < .002
    assert all(0 < max(img.size) <= 2048 for img in bpy.data.images if img.type == "IMAGE")
    if slug == "balance-scale":
        assert set(objects) == {"Base", "Beam", "PanLeft", "PanRight", "LeftSlot", "RightSlot"}
        assert (objects["Beam"].location - Vector((0, 0, .390))).length < .00001
        for side, x in [("Left", -.181), ("Right", .181)]:
            slot, pan = objects[side+"Slot"], objects["Pan"+side]
            assert slot.type == "EMPTY" and slot.parent == pan
            assert (pan.location - Vector((x, 0, .370))).length < .00001
            assert (slot.matrix_world.translation - Vector((x, 0, PAN_SURFACE))).length < .00001
    else:
        coords = [loop.uv for loop in objects["Poster"].data.uv_layers.active.data]
        assert {(round(uv[0], 4), round(uv[1], 4)) for uv in coords} == {(0, 0), (1, 0), (1, 1), (0, 1)}
        image, = doc["images"]
        assert image["mimeType"] == "image/webp"
        view = doc["bufferViews"][image["bufferView"]]
        start = 28 + json_size + view.get("byteOffset", 0)
        assert data[start:start+view["byteLength"]] == (
            bottle.ROOT / "public/textures/billboard/drizzl.webp").read_bytes()
    print(f"VERIFIED {slug}: {tris:,} triangles; {size:,} bytes; {', '.join(sorted(objects))}", flush=True)
    return list(objects.values())


def compare(slug, objects):
    if slug == "balance-scale":
        offset, ref, eye, target, scale, res = (
            (-.065, .045, 0), (.263, -.015, 0), (.19, -.99, .46), (-.025, 0, .219), .684, (1560, 1220))
    else:
        offset, ref, eye, target, scale, res = (
            (-2.22, .97, 0), (.065, -.04, 0), (1.90, -12, 5.15), (-2.18, .40, 2.35), 7.15, (1920, 1550))
    for obj in objects:
        if obj.parent is None:
            obj.location += Vector(offset)
    assert bpy.ops.import_scene.gltf(filepath=str(bottle.GLB)) == {"FINISHED"}
    if slug == "balance-scale":
        for obj in bpy.context.selected_objects:
            for vertex in obj.data.vertices:
                x, y, z = obj.matrix_world @ vertex.co
                t = max(0, (z + PAN_SURFACE - PAN_RIM[1]) / (PAN_PIN[1] - PAN_RIM[1]))
                clearance = PAN_RIM[0]*(1-t) + PAN_PIN[0]*t - HANGER_RADIUS
                assert clearance - math.hypot(x, y) >= .002
    for obj in bpy.context.selected_objects:
        obj.location += Vector(ref)
    scene, camera = render_studio()
    bottle.render(scene, camera, f"compare-{slug}.png", eye, target, scale, *res)


if __name__ == "__main__":
    models = {"balance-scale": (balance_scale, 40000, .50, .45),
              "billboard": (billboard, 30000, 6, 4.85)}
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    names = [arg for arg in args if arg != "--metal"]
    for name in names or models:
        make, *limits = models[name]
        pilot.reset()
        make()
        compare(name, export_verify(name, *limits))
