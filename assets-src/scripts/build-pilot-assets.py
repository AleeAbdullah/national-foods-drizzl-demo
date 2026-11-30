"""Build the Lahore pilot and Drizz'l props with Blender's background Python."""
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "public/models"
PREVIEWS = ROOT / "assets-src/previews"
TAU = math.tau


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


def rgb(hex_color):
    srgb = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in srgb)


def material(name, color, roughness=.72, coat=0, transmission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    mat.diffuse_color = (*rgb(color), 1)
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = .19
    shader.inputs["Transmission Weight"].default_value = transmission
    return mat


def mesh(name, verts, faces, materials, face_materials=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for mat in materials:
        data.materials.append(mat)
    for i, poly in enumerate(data.polygons):
        poly.use_smooth = smooth
        if face_materials is not None:
            poly.material_index = face_materials[i]
    return obj


def loft(name, loops, materials, sides=None, caps=(0, 0), smooth=False):
    """Join matching CCW rings from bottom to top."""
    n = len(loops[0])
    faces, slots = [], []
    for k in range(len(loops) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
            slots.append(sides(k, i) if sides else 0)
    if caps is not None:
        end = (len(loops) - 1)*n
        faces.extend([tuple(reversed(range(n))), tuple(range(end, end + n))])
        slots.extend(caps)
    return mesh(name, [v for ring in loops for v in ring], faces, materials, slots, smooth)


def ring(x, y, z, radius, count, shape=lambda a: 1, rise=lambda a: 0):
    return [(x + radius*shape(a)*math.cos(a), y + radius*shape(a)*math.sin(a), z + rise(a))
            for a in (TAU*i/count for i in range(count))]


def lathe(name, profile, mat, n=24, x=0, y=0, smooth=False):
    return loft(name, [ring(x, y, z, r, n) for z, r in profile], [mat], smooth=smooth)


def join(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    obj = objects[0]
    obj.name = name
    obj.data.name = name
    return obj


def center_mass(obj):
    data = obj.data
    data.calc_loop_triangles()
    moment = Vector()
    volume = 0
    for tri in data.loop_triangles:
        a, b, c = [data.vertices[i].co for i in tri.vertices]
        weight = a.dot(b.cross(c))
        moment += weight * (a + b + c)
        volume += weight
    assert volume > 0
    center = moment / (4 * volume)
    for v in data.vertices:
        v.co -= center
    data.update()


def sweep(name, sections, material, n=24, lobes=0):
    centers = [Vector(row[:3]) for row in sections]
    loops = []
    for i, (x, y, z, radius, rib) in enumerate(sections):
        axis = (centers[min(i+1, len(centers)-1)] - centers[max(0, i-1)]).normalized()
        across = Vector((0, 0, 1)).cross(axis).normalized()
        up = axis.cross(across)
        loops.append([
            centers[i] + radius*(1 + rib*math.cos(lobes*a + .22*i)) *
            (math.cos(a)*across + .94*math.sin(a)*up)
            for a in (TAU*j/n for j in range(n))
        ])
    return loft(name, loops, [material], smooth=True)


def chilli(green=False):
    name = "GreenChilli" if green else "RedChilli"
    skin = material("Green chilli skin" if green else "Red chilli skin", "7a9a2c" if green else "de271a", .24, .34)
    shader = skin.node_tree.nodes.get("Principled BSDF")
    tint = skin.node_tree.nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "SkinTint"
    skin.node_tree.links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    calyx_mat = material("Calyx", "577029", .42, .16)
    stalk_mat = material("Stem", "779544", .47, .1)
    cut_mat = material("Stem Cut", "b5b477", .66)
    rows = [
        (-.023, .003, .000, .0028, .07), (-.022, .003, .000, .0047, .10),
        (-.019, .004, .000, .0062, .10), (-.014, .004, .001, .0067, .085),
        (-.008, .003, .001, .0065, .065), (-.002, .001, .001, .0059, .05),
        (.004, -.002, .000, .0051, .045), (.010, -.006, -.001, .0043, .055),
        (.015, -.010, -.001, .0035, .055), (.020, -.013, .000, .0026, .06),
        (.025, -.015, .001, .0019, .07), (.030, -.015, .003, .0012, .08),
        (.034, -.014, .004, .00065, .09), (.037, -.0125, .0048, .00012, 0),
    ]
    if green:
        rows = [(1.1*x, .76*y, z + x*.05, .87*r, rib) for x, y, z, r, rib in rows]
    interpolated = []
    for i, (start, end) in enumerate(zip(rows, rows[1:])):
        previous = rows[max(0, i-1)]
        following = rows[min(len(rows)-1, i+2)]
        midpoint = tuple((-a+9*b+9*c-d)/16 for a, b, c, d in zip(previous, start, end, following))
        interpolated.extend((start, midpoint))
    rows = [*interpolated, rows[-1]]
    body = sweep(name + "Skin", rows, skin, lobes=5)
    base = rgb("79a82e" if green else "ed3021")
    shadow = rgb("336129" if green else "b71518")
    colors = body.data.color_attributes.new(name="SkinTint", type="FLOAT_COLOR", domain="POINT")
    for i, val in enumerate(colors.data):
        length, angle = i // 24 / (len(rows)-1), TAU*(i % 24)/24
        mix = .50 + .31*math.sin(angle) + .08*math.cos(5*angle + length*4)
        mix *= .82 + .18*math.sin(math.pi*length)
        val.color = (*(a*mix + b*(1-mix) for a, b in zip(base, shadow)), 1)
    x, y, z = rows[0][:3]
    calyx = sweep("Calyx", [
        (x-.003, y, z+.0007, .00125, .07), (x-.0014, y, z, .0027, .19),
        (x+.001, y, z, .0043, .18), (x+.0019, y, z, .0046, .17),
    ], calyx_mat, n=20, lobes=5)
    # The five thin calyx tips fall forward against the shoulder.
    for i, vertex in enumerate(list(calyx.data.vertices)[-20:]):
        vertex.co.x += .0014 * (1 + math.cos(TAU*5*i/20))
        vertex.co += Vector((0, vertex.co.y-y, vertex.co.z-z)).normalized() * .00028
    stalk = sweep("Stalk", [
        (x-.013, y+.006, z+.008, .00066, .05), (x-.011, y+.0058, z+.007, .00087, .08),
        (x-.008, y+.0042, z+.005, .00092, .10), (x-.005, y+.0017, z+.0021, .00100, .11),
        (x-.002, y, z+.0006, .00122, .09),
    ], stalk_mat, n=12, lobes=4)
    stalk.data.materials.append(cut_mat)
    stalk.data.polygons[-2].material_index = 1
    obj = join(name, [body, calyx, stalk])
    # A shared glTF vertex-color attribute also multiplies the calyx/stem materials.
    for val in obj.data.color_attributes.get("SkinTint").data[len(rows)*24:]:
        val.color = (1, 1, 1, 1)
    center_mass(obj)
    return obj


def flesh_texture():
    size = 256
    axis = (np.arange(size, dtype=np.float32) + .5 - size/2) / (size/2)
    x, y = np.meshgrid(axis, -axis)
    r = np.hypot(x, y)
    angle = np.arctan2(y, x) % TAU
    # A staggered polar lattice gives elongated juice vesicles that radiate from the core.
    rows = r * 12
    columns = angle / TAU * 78
    ri, ci = np.floor(rows), np.floor(columns)
    nearest = np.full_like(r, np.inf)
    next_nearest = nearest.copy()
    grain = np.zeros_like(r)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            i, j = ri + dr, (ci + dc) % 78
            hash_a = np.sin(i*14.17 + j*37.39) * 1375.91
            hash_b = np.sin(i*27.16 + j*83.71) * 743.21
            dy = rows - (i + .5 + .70*(hash_a % 1 - .5))
            dx = columns - (ci + dc + .5 + .75*(hash_b % 1 - .5))
            dist = dy*dy + dx*dx*(.55 + .6*r)
            grain = np.where(dist < nearest, hash_b % 1, grain)
            next_nearest = np.minimum(next_nearest, np.maximum(nearest, dist))
            nearest = np.minimum(nearest, dist)
    ridge = np.clip(1 - (next_nearest-nearest)*5.3, 0, 1)
    glow = np.clip(1-nearest*2.7, 0, 1)
    segment = .5 + .5*np.sin(np.floor(angle/TAU*10)*2.39)
    channels = [80 + 40*glow + 60*ridge + 34*grain + 11*segment,
                117 + 36*glow + 55*ridge + 26*grain + 14*segment,
                21 + 17*glow + 29*ridge + 17*grain + 7*segment]
    pixels = np.ones((size, size, 4), dtype=np.float32)
    pixels[:, :, :3] = np.stack(channels, axis=2)[::-1].clip(0, 255) / 255
    image = bpy.data.images.new("Lime flesh", width=size, height=size, alpha=False)
    image.filepath_raw = "lime-flesh.png"
    image.file_format = "PNG"
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    return image


def lime():
    rind = material("Lime Rind", "497623", .36, .24)
    pith = material("Lime Pith", "ecebac", .52, .10)
    flesh = material("Lime Flesh", "a5c955", .29, .32, .16)
    shader = flesh.node_tree.nodes.get("Principled BSDF")
    shader.inputs["IOR"].default_value = 1.34
    texture = flesh.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = flesh_texture()
    uv_map = flesh.node_tree.nodes.new("ShaderNodeUVMap")
    uv_map.uv_map = "FleshUV"
    flesh.node_tree.links.new(uv_map.outputs["UV"], texture.inputs["Vector"])
    flesh.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    profile = [
        (-.00230, .0215), (-.00276, .0243), (-.00264, .0254), (-.0019, .0263),
        (.0019, .0263), (.00264, .0254), (.00276, .0243), (.00230, .0215), (-.00230, .0215),
    ]
    shape = lambda a: 1+.017*math.sin(3*a+.8)+.012*math.cos(5*a)
    inset = loft("LimeRind", [ring(0, 0, z, r, 56, shape) for z, r in profile], [rind, pith],
                 sides=lambda k, i: int(k in (0, 6, 7)), caps=None, smooth=True)
    membrane = loft("LimeMembrane", [ring(0, 0, z, .0217, 48, shape) for z in (-.00234, .00234)],
                    [pith])
    wedges = []
    for i in range(10):
        a = TAU*i/10
        outline = [(0.0017*math.cos(a+TAU/20), .0017*math.sin(a+TAU/20))]
        for j in range(7):
            angle = a + .025 + (TAU/10 - .05)*j/6
            radius = (.0220 if j in (0, 6) else .02265) * shape(angle)
            outline.append((radius*math.cos(angle), radius*math.sin(angle)))
        wedge = loft("Flesh Wedge", [[(x*factor, y*factor, z) for x, y in outline]
                     for z, factor in [(-.003, .989), (-.00225, 1), (.00225, 1), (.003, .989)]], [flesh])
        uv = wedge.data.uv_layers.new(name="FleshUV")
        for loop in wedge.data.loops:
            x, y, _ = wedge.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = (.5+x/.0526, .5+y/.0526)
        wedges.append(wedge)
    obj = join("LimeSlice", [inset, membrane, *wedges])
    center_mass(obj)
    return obj


def box(name, x, y, z, w, d, h, mat):
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    return loft(name, [[(x + i*w/2, y + j*d/2, level) for i, j in corners]
                       for level in (z, z+h)], [mat])


def panel(name, xy, z, mat):
    return mesh(name, [(x, y, z) for x, y in xy], [tuple(range(len(xy)))], [mat])


def ribbon(name, points, width, level, mat):
    verts = []
    for i, p in enumerate(points):
        ax, ay = points[max(i-1, 0)]
        bx, by = points[min(i+1, len(points)-1)]
        length = math.hypot(bx-ax, by-ay)
        nx, ny = (ay-by)/length, (bx-ax)/length
        w = (width if isinstance(width, (int, float)) else width[i]) / 2
        verts.extend([(p[0]+nx*w, p[1]+ny*w, level), (p[0]-nx*w, p[1]-ny*w, level)])
    return mesh(name, verts, [(i, i+1, i+3, i+2) for i in range(0, len(verts)-2, 2)], [mat])


def slab(name, profile, mat, corner=.047):
    rings = []
    for z, half in profile:
        k = half-corner
        rings.append([(x, y, z) for x, y in
                      [(-k, -half), (k, -half), (half, -k), (half, k),
                       (k, half), (-k, half), (-half, k), (-half, -k)]])
    return loft(name, rings, [mat])


def landmark(p):
    stone, trim, shade, warm = [p[k] for k in ("stone", "trim", "stone shade", "sandstone")]
    parts = []
    petal = lambda a: .85 + .15*math.cos(4*a)
    for i, (bottom, radius) in enumerate([(.0015, .127), (.008, .116), (.0145, .105), (.021, .094)]):
        profile = [(bottom, radius), (bottom+.0049, radius), (bottom+.0065, radius-.0025)]
        parts.append(loft("Flower platform", [ring(0, 0, z, r, 64, petal) for z, r in profile],
                          [warm if i < 2 else stone, trim], sides=lambda k, j: k, caps=(0, 0)))
    # A dark inner wall sits behind openings in the flared stone pedestal.
    parts.append(lathe("Pedestal interior", [(.026, .049), (.047, .033), (.076, .030)], shade))
    pedestal_profile = [(.026, .075), (.031, .066), (.046, .053), (.060, .047),
                        (.070, .047), (.081, .053), (.088, .064), (.091, .067)]
    n = 64
    loops = [ring(0, 0, z, r, n, lambda a: .93+.07*math.cos(8*a),
                  lambda a: .0025*math.cos(8*a) if z > .080 else 0) for z, r in pedestal_profile]
    # Raise the central vertices of each opening to form the arch.
    for i, (x, y, z) in enumerate(loops[3]):
        if i % 8 in (2, 3, 4, 5, 6):
            loops[3][i] = (x, y, z + .006*(1 - abs(i % 8 - 4)/2))
    faces = [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i)
             for k in range(len(loops)-1) for i in range(n) if k >= 3 or i % 8 not in (2, 3, 4, 5)]
    parts.append(mesh("Arched pedestal", [v for loop in loops for v in loop], faces, [stone]))
    parts.append(lathe("Pedestal terrace", [(.088, .049), (.094, .060), (.097, .057)], trim, n=48))

    def fluted(profile):
        loops = [ring(0, 0, z, r, 48, lambda a: (1, 1, .79, .74, .79, 1)[round(a*48/TAU) % 6])
                 for z, r in profile]
        return loft("Fluted shaft", loops, [stone, shade],
                    sides=lambda k, j: int(j % 6 in (2, 3)))

    parts += [
        fluted([(.095, .037), (.116, .033), (.150, .028), (.206, .023), (.265, .020),
                (.302, .019), (.315, .022)]),
        fluted([(.318, .020), (.355, .018), (.372, .018)]),
        fluted([(.377, .013), (.403, .012), (.417, .0119)]),
    ]
    for z, r in [(.108, .035), (.137, .030), (.172, .026), (.213, .023), (.255, .021),
                 (.291, .0196), (.332, .020), (.347, .0192), (.361, .019), (.394, .013)]:
        parts.append(lathe("Stone stringcourse", [(z, r), (z+.002, r)], stone))
    for z, r in [(.308, .0295), (.367, .0242)]:
        parts.append(lathe("Balcony", [(z, r*.69), (z+.004, r*.91), (z+.007, r),
                                      (z+.013, r), (z+.015, r*.94)], stone, n=32))
        parts.append(lathe("Balcony coping", [(z+.011, r), (z+.013, r*1.035), (z+.0151, r*.96)], trim, n=32))
    parts += [
        lathe("Dome cornice", [(.4145, .0120), (.417, .0134), (.420, .0134)], trim),
        lathe("Dome", [(.420, .0123), (.425, .0118), (.429, .0099), (.432, .0065),
                       (.434, .0025)], warm, smooth=True),
        lathe("Finial", [(.432, .0023), (.437, .0019), (.442, .0002)], trim, n=12),
    ]
    return join("Minar", parts)


def diorama():
    palette = {
        "stone": "e7dbc2", "trim": "fff2d7", "stone shade": "9c8b70", "sandstone": "cbb696",
        "ground": "bfbfa0", "foundation": "aa9474", "edge": "e4cda7", "base": "756957",
        "park": "8b9b66", "lawn": "a8b37d", "path": "dfceab", "plaza": "e9d8b5",
        "planting": "748660", "park trim": "c4c79a", "water": "68999a", "water light": "87b3ae",
        "water shade": "558a8b", "bank": "8a9471", "road border": "d8c6a6", "road": "a99e88",
        "marking": "d3c4a7", "limestone": "e1ccab", "clay": "c8ac8a", "plaster": "e8d8b8",
        "terracotta": "af7d61", "roof": "d0bc93", "window": "92846e", "trunk": "827456",
        "olive": "637751", "sage": "809365", "leaf": "a0a974", "cypress": "637e64",
    }
    p = {name: material(name.title(), color) for name, color in palette.items()}
    rng = random.Random(47)
    minar = landmark(p)
    tile = join("Tile", [
        slab("Ground", [(-.0075, .5), (0, .5)], p["ground"]),
        slab("Tile rim", [(-.015, .492), (-.012, .502), (-.0065, .502)], p["edge"]),
        slab("Tile cut", [(-.054, .491), (-.049, .500), (-.013, .500)], p["foundation"]),
        slab("Tile foot", [(-.065, .485), (-.062, .494), (-.053, .494)], p["base"]),
    ])

    river = []
    reach = [(-.410, -.478), (-.411, -.428), (-.410, -.370), (-.384, -.307),
             (-.386, -.248), (-.423, -.182), (-.439, -.113), (-.429, -.060),
             (-.407, -.008), (-.395, .049), (-.405, .116), (-.426, .178),
             (-.429, .238), (-.414, .295), (-.401, .348), (-.410, .421), (-.409, .478)]
    widths = [.132, .151, .155, .157, .150, .111, .094, .116, .123, .136,
              .122, .114, .113, .130, .145, .144, .138]
    river.append(ribbon("Grassy bank", reach, [w+.011 for w in widths], .0007, p["bank"]))
    river.append(ribbon("Shoreline", reach, [w+.003 for w in widths], .0011, p["road border"]))
    river.append(ribbon("Ravi channel", reach, widths, .0013, p["water"]))
    river.append(ribbon("River shallows", [(x + .017, y) for x, y in reach],
                        [w*.64 for w in widths], .00135, p["water shade"]))
    for i, start in enumerate([1, 4, 7, 9, 12, 14]):
        offset = (.022, -.028, .041)[i%3]
        line = [(x+offset, y) for x, y in reach[start:start+3]]
        river.append(ribbon("River ripple", line, [.0006, .0030, .0007], .00155, p["water light"]))

    streets = [
        ([(-.309, -.480), (-.294, -.298), (-.300, -.112), (-.280, .076),
          (-.293, .259), (-.316, .475)], .040),
        ([(.006, -.490), (.006, -.294), (.000, -.200), (.000, -.142)], .052),
        ([(.147, .004), (.268, .004), (.481, -.017)], .049),
        ([(.002, .144), (.009, .256), (.033, .488)], .044),
        ([(.235, -.478), (.230, -.289), (.226, -.172), (.247, .008),
          (.250, .185), (.292, .285), (.299, .481)], .045),
        ([(-.303, -.291), (-.154, -.299), (.006, -.294), (.230, -.289),
          (.371, -.303), (.485, -.287)], .043),
        ([(-.293, .259), (-.168, .241), (.009, .256), (.137, .272), (.292, .285),
          (.482, .313)], .044),
        ([(.249, .171), (.355, .151), (.483, .162)], .035),
        ([(.231, -.177), (.324, -.177), (.482, -.194)], .033),
        ([(-.290, -.174), (-.218, -.164), (-.162, -.113)], .035),
        ([(-.477, .277), (-.406, .281), (-.292, .275)], .033),
        ([(-.290, .111), (-.218, .105), (-.139, .060)], .035),
        ([(.379, .163), (.398, .304), (.403, .481)], .029),
    ]
    roads = []
    for i, (pts, width) in enumerate(streets):
        offset = i * .000025
        roads.append(ribbon("Curb", pts, width, .0019+offset, p["road border"]))
        roads.append(ribbon("Street", pts, width-.0065, .00227+offset, p["road"]))
    roads.append(box("Bridge deck", -.401, .281, .0028, .158, .030, .004, p["road"]))
    for y in (.266, .296):
        roads.append(box("Bridge parapet", -.401, y, .0068, .158, .0034, .005, p["road border"]))
    for pts, _ in streets[:5]:
        for a, b in zip(pts, pts[1:]):
            length = math.dist(a, b)
            for i in range(1, int(length/.032)):
                t = i*.032/length
                marks = [tuple(u+(v-u)*(t+d/length) for u, v in zip(a, b)) for d in (-.004, .004)]
                roads.append(ribbon("Lane mark", marks, .0011, .00272, p["marking"]))

    park = []
    boundary = [(-.252, -.257), (.186, -.257), (.205, -.197), (.198, -.052),
                (.218, .056), (.222, .167), (.176, .226), (-.214, .209),
                (-.249, .163), (-.258, -.070), (-.272, -.156)]
    park.append(panel("Park edge", boundary, .0009, p["park trim"]))
    park.append(panel("Park lawn", [(x*.973, y*.970) for x, y in boundary], .00115, p["park"]))
    park.append(lathe("Monument plaza", [(0.00126, .143), (.00145, .143)], p["plaza"], n=48))
    for name, points, width in [
        ("South promenade", [(0, -.254), (0, -.205), (0, -.104)], .046),
        ("East promenade", [(.100, .004), (.211, .004)], .031),
        ("North promenade", [(0, .101), (0, .211), (.009, .235)], .028),
        ("West path", [(-.264, -.157), (-.213, -.143), (-.155, -.099), (-.103, -.048)], .018),
        ("Garden path", [(-.245, .108), (-.176, .107), (-.130, .083)], .015),
        ("East path", [(.093, .096), (.159, .148), (.214, .158)], .015),
    ]:
        park.append(ribbon(name, points, width, .00140, p["path"]))
    park.append(box("Pool surround", 0, -.202, .0014, .036, .075, .0013, p["plaza"]))
    park.append(box("Rectangular reflecting pool", 0, -.202, .0028, .026, .065, .0007, p["water shade"]))
    park.append(box("Pool reflection", -.006, -.206, .0036, .0023, .050, .00008, p["water light"]))
    for x, y, r in [(-.176, -.202, .038), (.106, -.176, .034), (-.182, .159, .038),
                    (.114, .189, .025), (.159, .081, .024), (-.215, -.041, .026)]:
        park.append(panel("Garden planting", [(a, b) for a, b, _ in ring(x, y, 0, r, 13)],
                          .00131, p["lawn"]))

    buildings = []
    # Explicit blocks leave the street network and landmark sightline open.
    districts = [
        (-.208, -.381, .124, .102, 3, 2), (-.099, -.392, .095, .128, 2, 2),
        (.110, -.386, .135, .114, 3, 2), (.359, -.382, .163, .106, 3, 2),
        (.352, -.234, .151, .065, 3, 1), (.358, -.098, .162, .094, 3, 2),
        (.361, .074, .153, .078, 3, 2), (.326, .215, .064, .067, 2, 1),
        (.442, .239, .051, .090, 1, 2), (.339, .389, .060, .139, 2, 2),
        (.449, .405, .046, .100, 1, 2), (.137, .377, .154, .144, 3, 2),
        (-.086, .363, .125, .147, 3, 2), (-.225, .361, .091, .116, 2, 2),
    ]
    for district, (cx, cy, span_x, span_y, cols, rows) in enumerate(districts):
        lot_x, lot_y = span_x/cols, span_y/rows
        buildings.append(box("City block foundation", cx, cy, 0, span_x+.006, span_y+.006, .0016, p["sandstone"]))
        for i in range(cols):
            for j in range(rows):
                if (i*7 + j*2 + district*3) % 11 == 4:
                    continue
                x = cx + (i-(cols-1)/2)*lot_x + rng.uniform(-.0025, .0025)
                y = cy + (j-(rows-1)/2)*lot_y + rng.uniform(-.0025, .0025)
                w, d = lot_x*rng.uniform(.64, .88), lot_y*rng.uniform(.57, .81)
                height = rng.uniform(.016, .045) * (1.30 if district in (7, 9, 11) else 1)
                z = .0016
                wall = p[rng.choice(("limestone", "clay", "plaster", "plaster"))]
                roof = p[rng.choice(("roof", "terracotta", "roof", "stone"))]
                buildings.append(box("Building wall", x, y, z, w, d, height, wall))
                buildings.append(box("Roof edge", x, y, z+height, w+.0022, d+.0022, .0025, roof))
                if (i + j + district) % 4 == 0:
                    buildings.append(box("Terrace room", x+.1*w, y-.12*d, z+height+.0025, w*.37, d*.38,
                                         height*.25, wall))
                floors = 1 if height < .035 else 2
                for floor in range(floors):
                    wz = z + height*(.27+.39*floor)
                    for wx in (-.26, 0, .26):
                        buildings.append(box("Facade window", x+wx*w, y-d/2, wz, w*.105, .001,
                                             height*.17, p["window"]))
                    for wy in (-.24, .24):
                        buildings.append(box("Side window", x+w/2, y+wy*d, wz, .001, d*.115,
                                             height*.17, p["window"]))

    trees = []
    positions = [
        (-.236, -.238), (-.197, -.214), (-.135, -.223), (-.085, -.204), (.078, -.217), (.127, -.209),
        (.158, -.159), (.146, -.110), (.174, -.057), (.168, .068), (.195, .093), (.164, .192),
        (.104, .162), (.061, .203), (-.062, .181), (-.119, .167), (-.174, .181), (-.214, .155),
        (-.193, .063), (-.231, .042), (-.227, -.029), (-.215, -.063), (-.185, -.081), (-.243, -.195),
        (-.325, -.448), (-.328, -.382), (-.341, -.101), (-.330, .025), (-.337, .120), (-.327, .187),
        (-.450, .340), (.165, -.448), (.182, .338), (.180, .443), (-.177, .454), (.450, -.436),
    ]
    for i, (x, y) in enumerate(positions):
        h = rng.uniform(.024, .044)
        r = h*rng.uniform(.31, .45)
        trees.append(lathe("Tree trunk", [(.001, r*.24), (h*.42, r*.19)], p["trunk"], n=6, x=x, y=y))
        if i % 5 == 1:
            trees.append(lathe("Cypress", [(h*.18, r*.45), (h*.34, r*.73), (h*.66, r*.58),
                                          (h*.94, r*.30), (1.11*h, r*.045)],
                               p["cypress"], n=7, x=x, y=y))
            continue
        for j, (dx, dy, f) in enumerate([(0, 0, 1), (-.48, .22, .70), (.42, -.23, .78)]):
            q = r*f
            trees.append(lathe("Broadleaf crown", [(h*(.32+.06*j), q*.64), (h*(.53+.055*j), q),
                                                   (h*(.78+.035*j), q*.87), (h*(1.03-.015*j), q*.28)],
                               p[("olive", "sage", "leaf")[(j+i) % 3]], n=7, x=x+dx*r, y=y+dy*r))
    return [minar, join("Park", park), join("Buildings", buildings), join("Roads", roads),
            join("River", river), join("Trees", trees), tile]


def pin():
    mat = material("Pin White", "ffffff", .32, .11)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    shader.inputs["Emission Strength"].default_value = .5
    n = 40
    rings = []
    for radius, depth, outline in [(.0042, -.00145, False), (.0051, -.0021, False),
                                   (.0084, -.0021, True), (.0092, -.00125, True),
                                   (.0092, .00125, True), (.0084, .0021, True),
                                   (.0051, .0021, False), (.0042, .00145, False),
                                   (.0042, -.00145, False)]:
        points = []
        for i in range(n):
            a = TAU*i/n
            s = math.sin(a)
            x, z = radius*math.cos(a), .0174 + radius*s
            if outline:
                z -= (radius/.0092)*.0082*max(0, -s)**3
                x *= 1-.25*max(0, -s)**3
            points.append((x, depth, z))
        rings.append(points)
    obj = loft("OutletPin", rings, [mat], caps=None, smooth=True)
    # Rings are traced on the XZ plane, so the winding reverses relative to XY.
    for poly in obj.data.polygons:
        poly.flip()
    obj.data.update()
    return obj


def export(file, objects, max_tris):
    count = sum(sum(len(p.vertices) - 2 for p in obj.data.polygons) for obj in objects)
    assert count <= max_tris, (file, count, max_tris)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        assert obj.location.length < 1e-7 and tuple(obj.scale) == (1, 1, 1)
        obj.select_set(True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(MODELS / file), export_format="GLB", use_selection=True,
        export_yup=True, export_apply=True, export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6, export_draco_position_quantization=15,
        export_draco_texcoord_quantization=13, export_image_format="AUTO",
    )
    assert result == {"FINISHED"}, (file, result)
    print(f"ASSET {file}: {count} triangles before export", flush=True)


def camera(name, position, target, ortho):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    data.type = "ORTHO"
    data.ortho_scale = ortho
    data.clip_start = .001
    return obj


def area(name, position, target, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size, data.color = power, "DISK", size, color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio(scene, multiplier, floor_z, floor_color):
    box("Studio floor", 0, 0, floor_z-.012*multiplier, 200*multiplier, 200*multiplier,
        .012*multiplier, material("Studio floor", floor_color))
    for name, position, power, size, color in [
        ("Key", (-1.2, -1.5, 2.1), 103, 1.20, (1, .95, .88)),
        ("Fill", (1.1, -.25, 1.3), 38, 1.6, (.88, .95, 1)),
        ("Rim", (.1, 1.25, 1.7), 73, .9, (1, .96, .89)),
    ]:
        area(name, Vector(position)*multiplier, (0, 0, 0), power*multiplier**2, size*multiplier, color)
    scene.world = bpy.data.worlds.new("Studio ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.52, .58, .63, 1)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .22
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100


def render(scene, file, position, target, ortho, width, height):
    scene.camera = camera(file, position, target, ortho)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(PREVIEWS / file)
    bpy.ops.render.render(write_still=True)


def build_props():
    scene = reset()
    red, green, wheel = chilli(), chilli(green=True), lime()
    for obj, file in [(red, "props-red-chilli.glb"), (green, "props-green-chilli.glb"),
                      (wheel, "props-lime-slice.glb")]:
        export(file, [obj], 2000)
    for obj, position, angles in [
        (red, (-.080, .007, .011), (0, .02, -.55)),
        (green, (.000, .004, .011), (.10, -.03, -.48)),
        (wheel, (.082, .003, .009), (.22, -.15, .44)),
    ]:
        obj.location = position
        obj.rotation_euler = angles
    studio(scene, .165, -.0008, "e8dec9")
    render(scene, "props-lineup.png", (.044, -.212, .283), (0, .004, .009), .261, 1280, 640)


def build_diorama():
    scene = reset()
    export("outlet-pin.glb", [pin()], 1000)
    scene = reset()
    export("lahore-diorama.glb", diorama(), 40000)
    studio(scene, 1, -.0655, "e4dccb")
    render(scene, "lahore-diorama-three-quarter.png", (1.10, -1.52, 1.27), (0, .0, .030), 1.56, 1280, 1050)
    render(scene, "lahore-minar-close-up.png", (.51, -.82, .514), (0, 0, .219), .565, 940, 1140)


if __name__ == "__main__":
    for directory in (MODELS, PREVIEWS):
        directory.mkdir(parents=True, exist_ok=True)
    build_props()
    build_diorama()
