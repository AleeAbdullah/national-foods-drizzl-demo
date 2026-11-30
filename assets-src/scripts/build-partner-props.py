"""Build the Lahore pilot props after running partner_textures.py.

blender -b -t 8 --python-exit-code 1 --python assets-src/scripts/build-partner-props.py
Append '-- roll-cart' (or phone or voucher-card) to rebuild and render one prop.
Add --metal after -- to render on macOS with the same studio settings.
"""

import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_drizzl as bottle

spec = importlib.util.spec_from_file_location("pilot", Path(__file__).with_name("build-pilot-assets.py"))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)
ART = bottle.ROOT / "assets-src/artwork/partner-props"


def paint(name, color, roughness=.48, metallic=0, coat=0):
    mat, shader = bottle.material(name, bottle.srgb("#" + color), roughness)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Coat Weight"].default_value = coat
    return mat


def print_material(name, filename, roughness=.7):
    mat, shader = bottle.material(name, (1, 1, 1, 1), roughness)
    shader.inputs["Specular IOR Level"].default_value = .32
    texture = mat.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(ART / filename), check_existing=True)
    mat.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return mat, shader


def rounded(name, center, size, mat, radius, segments=4):
    x, y, z = center
    w, d, h = size
    obj = pilot.box(name, x, y, z-h/2, w, d, h, mat)
    bevel = obj.modifiers.new("Soft edges", "BEVEL")
    bevel.width, bevel.segments = radius, segments
    bevel.harden_normals = True
    for poly in obj.data.polygons:
        poly.use_smooth = True
    normals = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    bpy.context.view_layer.objects.active = obj
    for modifier in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return obj


def uv_project(obj, projection):
    uv = obj.data.uv_layers.new(name="UVMap")
    for loop in obj.data.loops:
        uv.data[loop.index].uv = projection(*obj.data.vertices[loop.vertex_index].co)


def front_print(name, corners, mat):
    obj = pilot.mesh(name, corners, [(0, 1, 2, 3)], [mat])
    uv = obj.data.uv_layers.new(name="UVMap")
    for loop, coordinate in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = coordinate
    return obj


def cylinder(name, center, radius, depth, mat, direction=(0, 0, 1), n=36):
    profile = [(-depth/2, radius*.94), (-depth*.40, radius),
               (depth*.40, radius), (depth/2, radius*.94)]
    obj = pilot.lathe(name, profile, mat, n=n, smooth=True)
    rotation = Vector((0, 0, 1)).rotation_difference(Vector(direction))
    for vert in obj.data.vertices:
        vert.co = rotation @ vert.co + Vector(center)
    return obj


def rod(name, start, end, radius, mat):
    a, b = Vector(start), Vector(end)
    return cylinder(name, (a+b)/2, radius, (b-a).length, mat, b-a, n=16)


def outline(w, h, radius, steps=12):
    points = []
    for quarter, (x, z) in enumerate([(w/2-radius, h/2-radius), (-w/2+radius, h/2-radius),
                                      (-w/2+radius, -h/2+radius), (w/2-radius, -h/2+radius)]):
        for step in range(steps+1):
            a = (quarter + step/steps)*math.pi/2
            points.append((x + radius*math.cos(a), z + radius*math.sin(a)))
    return points


def chassis(name, center, profile, mat):
    x0, z0 = center
    rings = [[(x + x0, y, z + z0) for x, z in outline(w, h, radius)]
             for y, w, h, radius in profile]
    obj = pilot.loft(name, rings, [mat], smooth=True)
    for poly in list(obj.data.polygons)[-2:]:
        poly.use_smooth = False
    return obj


def phone():
    graphite = paint("Bead-blasted graphite aluminium", "484d50", .31, .68)
    edge = paint("Graphite antenna breaks", "25272a", .49)
    black = paint("Black display glass border", "101315", .19, coat=.4)
    back = paint("Satin graphite back glass", "333b3d", .27, .12, .32)
    lens = paint("Coated lens glass", "161e29", .13, .34, .5)
    flash = paint("Frosted flash", "e4dec4", .42)
    chassis("Frame", (0, .075), [
        (.0046, .0698, .1483, .0104), (.0039, .0714, .1496, .0108),
        (.0028, .0720, .1500, .0110), (-.0028, .0720, .1500, .0110),
        (-.0039, .0714, .1496, .0108), (-.0046, .0698, .1483, .0104),
    ], graphite)
    chassis("BackGlass", (0, .075), [
        (.0049, .0671, .1455, .0098), (.0047, .0685, .1468, .0102),
        (.0043, .0691, .1474, .0104),
    ], back)
    chassis("Bezel", (0, .075), [
        (-.00435, .0690, .1475, .0103), (-.00464, .0690, .1475, .0103),
        (-.00484, .0683, .1468, .0102),
    ], black)
    screen, shader = print_material("Screen · replaceable scan texture", "phone-scan.jpg", .36)
    shader.inputs["Emission Color"].default_value = (.32, .34, .33, 1)
    shader.inputs["Emission Strength"].default_value = .12
    w, h = .0666, .1443
    coords = [(x, -.00497, .075+z) for x, z in outline(w, h, .0095, 18)]
    display = pilot.mesh("Screen", coords, [tuple(range(len(coords)))], [screen])
    uv_project(display, lambda x, y, z: (.5+x/w, .5+(z-.075)/h))
    front_sensor = [
        cylinder("FrontCamera", (0, -.00504, .1407), .00143, .00014, black, (0, -1, 0)),
        cylinder("FrontCameraCoating", (0, -.00513, .1407), .00068, .00006, lens, (0, -1, 0)),
    ]
    pilot.join("FrontCamera", front_sensor)
    chassis("CameraIsland", (.018, .124), [
        (.0069, .0265, .032, .007), (.0066, .0283, .0338, .0077),
        (.0053, .0285, .0340, .0079), (.0047, .0277, .0332, .0075),
    ], back)
    stack = []
    for x, z in ((.0228, .1326), (.0228, .1160), (.0129, .1243)):
        for y, radius, depth, mat in ((.0071, .00545, .00150, graphite),
                                      (.00789, .00445, .00045, black),
                                      (.00814, .00348, .00024, lens),
                                      (.00827, .00163, .00011, lens)):
            stack.append(cylinder("Lens", (x, y, z), radius, depth, mat, (0, 1, 0)))
    stack.append(cylinder("Flash", (.0117, .00694, .1347), .00190, .00020, flash, (0, 1, 0)))
    stack.append(cylinder("Mic", (.0119, .00698, .1139), .00055, .00015, edge, (0, 1, 0), n=18))
    pilot.join("RearCameraLenses", stack)
    buttons = [rounded("Power", (.03612, 0, .105), (.00108, .00182, .0145), graphite, .00050),
               rounded("VolumeUp", (-.0361, 0, .113), (.00105, .00183, .0092), graphite, .00049),
               rounded("VolumeDown", (-.0361, 0, .100), (.00105, .00183, .0092), graphite, .00049)]
    pilot.join("SideButtons", buttons)


def voucher_card():
    front, _ = print_material("Voucher offset print", "voucher-print.webp", .76)
    back = paint("Ivory paper reverse", "f4e5c8", .81)
    w, h = .09, .055
    # Subdivided vertical strips keep the print on the paper as the right edge curls.
    radius = .0026
    xs = sorted({-w/2, w/2, *[w*(i/32-.5) for i in range(33)],
                 *[s*(w/2-radius*u) for s in (-1, 1) for u in (.135, .4, .7, 1)]})
    verts = []
    for side in (-1, 0):
        for x in xs:
            inset = abs(x) - (w/2-radius)
            trim = 0 if inset < 0 else radius-math.sqrt(max(0, radius**2-inset**2))
            bend = .0030*(x/(w/2))**2 + .0016*(x/(w/2))**5
            for z in (trim, h-trim):
                verts.append((x, bend + side*.00032, z))
    length = 2*len(xs)
    faces, materials = [], []
    for i in range(0, length-2, 2):
        faces.extend([(i, i+2, i+3, i+1), (length+i+1, length+i+3, length+i+2, length+i)])
        materials.extend([0, 1])
        faces.extend([(i, length+i, length+i+2, i+2), (i+3, length+i+3, length+i+1, i+1)])
        materials.extend([1, 1])
    faces.extend([(1, length+1, length, 0), (length-2, 2*length-2, 2*length-1, length-1)])
    card = pilot.mesh("VoucherCard", verts, faces, [front, back], materials+[1, 1], smooth=True)
    for poly in card.data.polygons:
        if poly.index % 4 in (2, 3) or poly.index >= len(faces)-2:
            poly.use_smooth = False
    uv_project(card, lambda x, y, z: (.5+x/w, z/h))


def wheel(side, rubber, metal, enamel):
    x, y, z = side*.738, .167, .169
    profile = [(-.042, .135), (-.041, .151), (-.036, .161), (-.026, .167),
               (-.018, .169), (.018, .169), (.026, .167), (.036, .161),
               (.041, .151), (.042, .135), (.036, .126), (-.036, .126), (-.042, .135)]
    tire = pilot.lathe("Tyre", profile, rubber, n=72, smooth=True)
    for vert in tire.data.vertices:
        a, b, c = vert.co
        vert.co = (x+c, y+b, z-a)
    parts = [
        tire, cylinder("Pressed rim", (x, y, z), .134, .056, enamel, (1, 0, 0), n=64),
        cylinder("Rim dish", (x+side*.033, y, z), .111, .013, metal, (1, 0, 0), n=64),
        cylinder("Hub", (x+side*.052, y, z), .044, .028, enamel, (1, 0, 0)),
        cylinder("Hub cap", (x+side*.067, y, z), .024, .008, metal, (1, 0, 0)),
    ]
    for i in range(8):
        a = math.tau*i/8
        parts.append(cylinder("Wheel bolt", (x+side*.045, y+.086*math.cos(a), z+.086*math.sin(a)),
                              .008, .011, enamel, (1, 0, 0), n=16))
    return pilot.join("WheelLeft" if side < 0 else "WheelRight", parts)


def awning(mint, pale):
    width = 1.62
    sections = [(.304, 1.946, 0), (.243, 1.983, 0), (.140, 2.004, 0),
                (.006, 2.006, 0), (-.134, 1.989, 0), (-.267, 1.957, 0),
                (-.376, 1.907, 0), (-.410, 1.878, 0), (-.413, 1.835, .025),
                (-.411, 1.817, .034)]
    stripes, divisions = 9, 10
    cols = stripes*divisions+1
    verts = []
    for y, z, sag in sections:
        for i in range(cols):
            phase = math.pi*(i % divisions)/divisions
            verts.append((width*(i/(cols-1)-.5), y+.006*math.sin(phase),
                          z-(.006+sag)*math.sin(phase)**2))
    faces = [(k*cols+i, k*cols+i+1, (k+1)*cols+i+1, (k+1)*cols+i)
             for k in range(len(sections)-1) for i in range(cols-1)]
    cloth = pilot.mesh("Awning", verts, faces, [mint, pale],
                       [(i % (cols-1))//divisions % 2 for i in range(len(faces))], smooth=True)
    solid = cloth.modifiers.new("Cotton thickness", "SOLIDIFY")
    solid.thickness = .0020
    bpy.context.view_layer.objects.active = cloth
    bpy.ops.object.modifier_apply(modifier=solid.name)


def roll(index, x, y, z, angle, mat, end_mat):
    profile = [(-.107, .015), (-.103, .023), (-.096, .026), (-.086, .028), (-.062, .0288),
               (-.035, .0295), (0, .0290), (.040, .028), (.069, .0270),
               (.084, .026), (.092, .0242), (.099, .022), (.102, .015)]
    rings = []
    count = 40
    for j, (height, radius) in enumerate(profile):
        ring = []
        for i in range(count):
            a = math.tau*i/count
            wrinkled = radius*(1 + .028*math.sin(a*5-j*.55) + .012*math.cos(a*9+j*.9))
            dx, dy = height, wrinkled*math.cos(a)
            ring.append((x + dx*math.cos(angle)-dy*math.sin(angle),
                         y + dx*math.sin(angle)+dy*math.cos(angle), z+wrinkled*math.sin(a)))
        rings.append(ring)
    obj = pilot.loft(f"Roll{index}", rings, [mat, end_mat], caps=(1, 1), smooth=True)
    uv = obj.data.uv_layers.new(name="UVMap")
    for poly in list(obj.data.polygons)[:-2]:
        row, column = divmod(poly.index, count)
        coords = [(column/count, row/12), ((column+1)/count, row/12),
                  ((column+1)/count, (row+1)/12), (column/count, (row+1)/12)]
        for loop, coordinate in zip(poly.loop_indices, coords):
            uv.data[loop].uv = coordinate
    return obj


def roll_cart():
    frame = paint("Deep green powder coat", "355f4c", .48, .08)
    enamel = paint("Cream powder coat", "f1e7cb", .49, .06)
    mint = paint("Drizz’l mint cotton", "82d5b6", .84)
    pale = paint("Pale mint cotton", "c9e9cd", .84)
    rubber = paint("Charcoal rubber", "333733", .87)
    steel = paint("Brushed food-safe steel", "afbab4", .40, .55)
    warm_metal = paint("Satin brass hardware", "c99056", .37, .56)
    griddle = paint("Seasoned steel cooking surface", "484844", .52, .25)
    wood, _ = print_material("Varnished timber grain", "cart-timber.webp", .44)
    tray_mat = paint("Green enamel roll tray", "5d8e69", .40, .07, .24)

    rounded("Cabinet", (0, .012, .605), (1.45, .625, .660), frame, .045, 8)
    rounded("Countertop", (0, -.005, .962), (1.54, .696, .064), steel, .017, 6)
    rounded("CounterApron", (0, -.026, .918), (1.497, .649, .046), enamel, .012, 5)
    rounded("FrontPanel", (0, -.305, .600), (1.324, .040, .492), enamel, .026, 8)
    rounded("DoorInset", (0, -.326, .605), (1.209, .018, .396), frame, .018, 7)
    pieces = []
    for row, z in enumerate((.474, .538, .602, .666, .730)):
        plank = rounded("Plank", (0, -.338, z), (1.146, .024, .058), wood, .006)
        uv_project(plank, lambda x, y, vz: (.5+x/1.15, .5+(vz-z)/.060+(row-2)*.095))
        pieces.append(plank)
        for x in (-.534, .534):
            pieces.append(cylinder("Rivet", (x, -.351, z), .007, .004, warm_metal, (0, -1, 0), n=18))
    pilot.join("TimberFront", pieces)
    for side in (-1, 1):
        x = side*.688
        rounded("SidePanel", (side*.710, -.022, .611), (.035, .469, .429), enamel, .015, 6)
        rounded("Leg", (x*.88, -.224, .159), (.071, .079, .313), frame, .012, 5)
        rounded("Foot", (x*.88, -.224, .016), (.108, .101, .032), rubber, .012, 6)
        wheel(side, rubber, steel, frame)
    pilot.join("SidePanels", [o for o in bpy.context.scene.objects if o.name.startswith("SidePanel")])
    pilot.join("SupportLegs", [o for o in bpy.context.scene.objects if o.name.startswith(("Leg", "Foot"))])
    rod("Axle", (-.728, .167, .169), (.728, .167, .169), .026, steel)

    canopy_parts = []
    for x in (-.691, .691):
        for y, top in ((.256, 1.960), (-.246, 1.947)):
            canopy_parts.append(rounded("Upright", (x, y, (.992+top)/2), (.031, .036, top-.992), frame, .006))
            canopy_parts.append(rounded("Upright shoe", (x, y, 1.002), (.058, .061, .020), steel, .006))
        canopy_parts.append(rod("Canopy brace", (x, -.246, 1.68), (x, .091, 1.975), .010, frame))
    for y, z in ((.251, 1.960), (-.296, 1.920)):
        canopy_parts.append(rod("Canopy rail", (-.780, y, z), (.780, y, z), .013, frame))
    pilot.join("CanopyFrame", canopy_parts)
    awning(mint, pale)
    sign, _ = print_material("Rolls and Shawarma sign print", "cart-sign.webp", .64)
    board = rounded("SignBoard", (0, -.426, 1.811), (.929, .025, .150), frame, .010, 6)
    printed = front_print("SignPrint", [(-.449, -.439, 1.741), (.449, -.439, 1.741),
                                        (.449, -.439, 1.881), (-.449, -.439, 1.881)], sign)
    pilot.join("StallSign", [printed, board])

    glass, shader = bottle.material("Clear sneeze guard glass", (.94, 1, .975, 1), .074, 1.46)
    shader.inputs["Transmission Weight"].default_value = 1
    pilot.join("SneezeGuard", [
        rounded("Front pane", (-.335, -.258, 1.128), (.622, .006, .263), glass, .0021),
        rounded("Side pane", (-.649, -.079, 1.128), (.006, .361, .263), glass, .0021),
    ])
    rails = [rod("Glass rail", (-.649, -.258, 1.261), (-.018, -.258, 1.261), .008, steel),
             rod("Side rail", (-.649, -.258, 1.261), (-.649, .098, 1.261), .008, steel)]
    for x, y in ((-.649, -.258), (-.018, -.258), (-.649, .098)):
        rails.append(rounded("Glass clip", (x, y, 1.018), (.025, .025, .051), steel, .006))
    pilot.join("GuardRails", rails)

    griddle_parts = [
        rounded("Griddle base", (.199, .121, 1.024), (.472, .319, .064), steel, .013, 5),
        rounded("Griddle plate", (.199, .124, 1.058), (.443, .290, .020), griddle, .009, 6),
        rounded("Grease lip", (.199, .259, 1.083), (.440, .014, .052), steel, .005),
    ]
    for x in (.085, .301):
        griddle_parts.append(cylinder("Heat knob", (x, -.048, 1.027), .016, .026, rubber, (0, -1, 0)))
        griddle_parts.append(rounded("Heat indicator", (x, -.061, 1.032), (.0025, .0009, .011), enamel, .0004))
    pilot.join("Griddle", griddle_parts)
    tray = [rounded("Tray floor", (-.329, -.093, 1.016), (.512, .247, .039), tray_mat, .014, 6)]
    for y in (-.214, .028):
        tray.append(rounded("Tray rim", (-.329, y, 1.038), (.495, .016, .032), tray_mat, .006))
    for x in (-.575, -.083):
        tray.append(rounded("Tray rim", (x, -.093, 1.038), (.016, .239, .032), tray_mat, .006))
    pilot.join("RollTray", tray)
    wrapper, _ = print_material("Printed roll wrapping paper", "cart-wrapper.webp", .8)
    end = paint("Pressed paper ends", "d9c3a0", .85)
    pilot.join("WrappedRolls", [
        roll(i, x, y, z, a, wrapper, end) for i, (x, y, z, a) in enumerate([
            (-.455, -.158, 1.069, -.034), (-.228, -.158, 1.068, .052),
            (-.455, -.094, 1.069, .025), (-.225, -.095, 1.068, -.078),
            (-.438, -.123, 1.117, -.100), (-.214, -.120, 1.116, .075),
            (-.333, -.127, 1.163, -.092),
        ])
    ])

    for name, x, y in (("BottleSlotA", .407, .198), ("BottleSlotB", .514, .188)):
        slot = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(slot)
        slot.location = (x, y, .994)
    card, _ = print_material("Mint pairing card print", "cart-pairing.webp")
    w, h, x, y = .192, .128, .222, -.227
    card_face = front_print("Card face", [(x-w/2, y, .996), (x+w/2, y, .996),
                                         (x+w/2, y+.045, .996+h), (x-w/2, y+.045, .996+h)], card)
    back_face = pilot.mesh("Folded paper support", [(x-w/2, y+.045, .996+h), (x+w/2, y+.045, .996+h),
                                                    (x+w/2, y+.105, .996), (x-w/2, y+.105, .996)],
                           [(0, 3, 2, 1)], [enamel])
    for obj in (card_face, back_face):
        paper = obj.modifiers.new("Card stock", "SOLIDIFY")
        paper.thickness = .0013
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=paper.name)
    pilot.join("PairingCard", [card_face, back_face])

    qr, _ = print_material("Recipe and voucher QR print", "cart-qr.webp", .62)
    qr_panel = rounded("QR panel", (0, 0, .102), (.124, .008, .168), frame, .005)
    qr_print = front_print("QR print", [(-.058, -.0042, .023), (.058, -.0042, .023),
                                      (.058, -.0042, .181), (-.058, -.0042, .181)], qr)
    stand = pilot.join("QRStand", [qr_print, qr_panel])
    stand.location = (.574, -.204, 1.007)
    stand.rotation_euler.x = -.19
    base = rounded("QRStandBase", (.574, -.188, 1.002), (.139, .109, .016), frame, .007)
    bpy.context.view_layer.update()
    pilot.join("QRStand", [stand, base])
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


ASSETS = {
    "roll-cart": (roll_cart, 80000, (1.62, 2.006), (.185, -.135, 0),
                  (-3.60, -5.2, 3.00), (-.29, .60, .95), 2.61, 1700, 1570,
                  {"Awning", "BottleSlotA", "BottleSlotB", "PairingCard"}),
    "phone": (phone, 30000, (.0733, .150), (.073, 0, 0),
              (.27, -.92, .223), (.018, 0, .096), .244, 1190, 1260, {"Screen"}),
    "voucher-card": (voucher_card, 3000, (.090, .055), (.084, 0, 0),
                     (.26, -.92, .232), (.023, 0, .093), .250, 1270, 1330, {"VoucherCard"}),
}


def build(name, settings):
    factory, limit, dimensions, bottle_position, eye, target, ortho, width, height, required = settings
    pilot.reset()
    factory()
    path = bottle.MODELS / f"{name}.glb"
    result = bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True, export_apply=True,
        export_image_format="AUTO", export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6, export_draco_position_quantization=17,
        export_draco_normal_quantization=12, export_draco_texcoord_quantization=15,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    assert result == {"FINISHED"}
    raw = path.read_bytes()
    magic, version, length, json_size, kind = struct.unpack_from("<4sIII4s", raw)
    assert (magic, version, length, kind) == (b"glTF", 2, len(raw), b"JSON")
    gltf = json.loads(raw[20:20+json_size])
    nodes = {node["name"] for node in gltf["nodes"]}
    assert required <= nodes
    assert all("scale" not in node and "rotation" not in node for node in gltf["nodes"])
    assert all("KHR_draco_mesh_compression" in primitive.get("extensions", {})
               for mesh in gltf["meshes"] for primitive in mesh["primitives"])
    assert all("bufferView" in img for img in gltf.get("images", []))
    for mesh in gltf["meshes"]:
        for primitive in mesh["primitives"]:
            material = gltf["materials"][primitive["material"]]["pbrMetallicRoughness"]
            if texture := material.get("baseColorTexture"):
                assert f"TEXCOORD_{texture.get('texCoord', 0)}" in primitive["attributes"], material

    pilot.reset()
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
    objects = list(bpy.context.scene.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    assert {obj.name for obj in objects} == nodes
    assert all(max(img.size) <= 2048 for img in bpy.data.images if img.type == "IMAGE")
    triangles = sum(len(obj.data.polygons) for obj in meshes)
    assert triangles <= limit and all(poly.loop_total == 3 for obj in meshes for poly in obj.data.polygons)
    points = [obj.matrix_world @ vertex.co for obj in meshes for vertex in obj.data.vertices]
    extent_x = max(p.x for p in points)-min(p.x for p in points)
    height_z = max(p.z for p in points)
    assert abs(min(p.z for p in points)) < .00005
    assert abs(extent_x - dimensions[0]) < .002 and abs(height_z - dimensions[1]) < .007
    if name == "roll-cart":
        assert all(bpy.data.objects[slot].type == "EMPTY" for slot in ("BottleSlotA", "BottleSlotB"))
    if name == "phone":
        screen = bpy.data.objects["Screen"]
        coords = [loop.uv for loop in screen.data.uv_layers.active.data]
        for axis in (0, 1):
            assert abs(min(uv[axis] for uv in coords)) < .0002 and abs(max(uv[axis] for uv in coords)-1) < .0002
    print(f"VERIFIED {path.name}: {triangles:,} triangles, {length:,} bytes, "
          f"{extent_x:.4f} m wide x {height_z:.4f} m tall; {', '.join(sorted(nodes))}", flush=True)

    if name == "roll-cart":
        # Keep the studio softboxes outside the cart footprint.
        for obj in objects:
            obj.location += Vector((-.57, .81, 0))
    assert bpy.ops.import_scene.gltf(filepath=str(bottle.GLB)) == {"FINISHED"}
    reference = list(bpy.context.selected_objects)
    assert {obj.name for obj in reference} == {"Cap", "Glass", "Label", "NeckSleeve", "Sauce"}
    for obj in reference:
        obj.location += Vector(bottle_position)
    scene, camera = bottle.studio()
    if "--metal" in sys.argv:
        preferences = bpy.context.preferences.addons["cycles"].preferences
        preferences.compute_device_type = "METAL"
        preferences.refresh_devices()
        assert any(device.type == "METAL" for device in preferences.devices)
        for device in preferences.devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"
    bottle.render(scene, camera, f"compare-{name}.png", eye, target, ortho, width, height)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    names = [arg for arg in args if arg != "--metal"]
    for name in names or ASSETS:
        build(name, ASSETS[name])
