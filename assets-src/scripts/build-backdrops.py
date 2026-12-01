"""Build seamless WebPs with ImageMagick, then the relief GLBs and comparison in Blender.

python3 assets-src/scripts/build-backdrops.py
blender -b --python-exit-code 1 -P assets-src/scripts/build-backdrops.py -- --tiles
"""
import random
import runpy
import subprocess
import sys
from math import cos, pi, sin, tau
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIZE = 1024


def polar(radius, angle):
    return radius * cos(angle), radius * sin(angle)


def ring(radius, count=48, offset=0):
    return [polar(radius, offset + i * tau / count) for i in range(count + 1)]


def transform(paths, x=0, y=0, scale=1, angle=0):
    c, s = cos(angle), sin(angle)
    return [[(x + scale * (a*c - b*s), y + scale * (a*s + b*c)) for a, b in path] for path in paths]


def curve(start, *segments):
    path = [start]
    for a, b, end in segments:
        p = path[-1]
        for i in range(1, 13):
            t = i / 12
            u = 1 - t
            path.append(tuple(u**3*p[j] + 3*u*u*t*a[j] + 3*u*t*t*b[j] + t**3*end[j] for j in (0, 1)))
    return path


# Trace the recipe box's pointed leaves and the sleeve's crossed chillies and sliced lime.
petal = curve((.14, 0), ((.27, .13), (.45, .19), (.61, 0)), ((.45, -.19), (.27, -.13), (.14, 0)))
ROSETTE = [ring(.095)] + [p for i in range(10)
                          for p in transform([petal, [(.23, 0), (.51, 0)]], angle=i*tau/10)]
STAR = [ring(.65, 4, pi/4), ring(.65, 4), ring(.29, 8, pi/8)]
CHILLI = [
    curve((-.18, .5), ((-.64, .22), (-.11, -.33), (.48, -.65)),
          ((.68, -.65), (.58, -.48), (.41, -.18)),
          ((.19, .22), (.09, .64), (-.18, .5))),
    curve((-.18, .5), ((-.24, .57), (-.38, .65), (-.34, .75))),
    curve((-.13, .39), ((-.28, .27), (-.16, .06), (-.08, -.05))),
]
LIME = [ring(.61), ring(.51), ring(.081, 20)]
for i in range(8):
    LIME.extend(transform([[(.14, 0), (.47, 0)]], angle=i*tau/8))
HEPTAGRAM = [[polar(r, pi/2 + i*2*tau/7) for i in range(8)] for r in (.62, .51)]
JAALI = [[polar(.47 + .15 * cos(8*a), a) for a in (i*tau/128 for i in range(129))], ring(.24, 8, pi/8)]
for i in range(8):
    JAALI.extend(transform([[(.32, 0), (.42, 0)]], angle=i*tau/8))
MODULES = [(-.4, -.4), (0, -.4), (.4, -.4), (-.4, 0), (.4, 0), (-.4, .4), (0, .4), (.4, .4)]
QR = [*transform([ring(.36, 4, pi/4), ring(.17, 4, pi/4)], -.3, .3),
      *transform([ring(.36, 4, pi/4), ring(.17, 4, pi/4)], .3, -.3)]
QR += [transform([ring(.067, 4, pi/4)], x, y)[0] for x, y in [(.3, .3), (.48, .3), (.48, .12), (-.35, -.3), (-.18, -.48)]]
MOTIFS = dict(rosette=ROSETTE, star=STAR, chilli=CHILLI, lime=LIME, heptagram=HEPTAGRAM, jaali=JAALI, qr=QR)


def texture(name):
    elements = []

    def draw(paths, x, y, scale, tone=255, width=5, angle=0):
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):
                for path in transform(paths, x+ox, y+oy, scale, angle):
                    if (max(a for a, _ in path) < -width or min(a for a, _ in path) > SIZE+width
                            or max(b for _, b in path) < -width or min(b for _, b in path) > SIZE+width):
                        continue
                    points = ' '.join(f'{a:.2f},{b:.2f}' for a, b in path)
                    elements.append(f'<polyline points="{points}" fill="none" stroke="rgb({tone},{tone},{tone})" stroke-width="{width}"/>')

    if name == 'heritage':
        for x, y in [(256, 256), (768, 768)]:
            draw(ROSETTE, x, y, 300, 225, 8)
            draw([ring(.74), ring(.84, 4)], x, y, 300, 160, 5, pi/4)
    elif name == 'faded':
        faded = [path for i, path in enumerate(ROSETTE) if i not in (4, 7, 14, 17)]
        draw(faded, 512, 512, 355, 165, 6)
    elif name in ('reach', 'sevenps', 'lahore'):
        paths, scale = {'reach': (STAR, 390), 'sevenps': (HEPTAGRAM, 338), 'lahore': (JAALI, 414)}[name]
        for y in range(0, SIZE, 512):
            for x in range(0, SIZE, 512):
                draw(paths, x, y, scale, 255, 6, pi/8 if name == 'lahore' else 0)
                draw([ring(1, 4)], x+256, y+256, 253, 140, 4)
                if name == 'sevenps':
                    draw([ring(.77)], x, y, scale, 130, 4)
    elif name == 'drizzl':
        for row in range(4):
            for col in range(4):
                x, y = 128 + 256*col, 128 + 256*row
                if (row + col) % 2:
                    draw(CHILLI, x, y, 148, 240, 6)
                    draw([[(-a, b) for a, b in path] for path in CHILLI], x, y, 148, 240, 6)
                else:
                    oval = [[(.73*a, b) for a, b in path] for path in LIME]
                    draw(oval, x, y, 149, 245, 6)
    elif name == 'research':
        finder = [(192, 192), (672, 384), (384, 832)]
        for y in range(0, SIZE, 64):
            for x in range(0, SIZE, 64):
                if all((x-a)**2 + (y-b)**2 > 118**2 for a, b in finder):
                    draw([ring(.1, 12)], x, y, 48, 132, 5)
        for x, y in finder:
            draw(QR, x, y, 197, 242, 9)
            for dx, dy in MODULES[1::2]:
                draw([ring(.1, 4, pi/4)], x+dx*95, y+dy*95, 58, 182, 6)
    else:
        rng = random.Random(1920)
        for _ in range(4850):
            x, y = rng.randrange(SIZE), rng.randrange(SIZE)
            draw([[(0, 0), (rng.uniform(1, 4), .6)]], x, y, 1, rng.randint(14, 43), 1)
        for axis in range(32, SIZE, 64):
            tone = 119 if axis % 256 == 32 else 52
            draw([[(axis, 0), (axis, SIZE)], [(0, axis), (SIZE, axis)]], 0, 0, 1, tone, 2)
        for x in range(32, SIZE, 256):
            for y in range(32, SIZE, 256):
                draw(ROSETTE, x, y, 55, 210, 3)

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}">'
           '<rect width="100%" height="100%" fill="black"/>'
           '<g stroke-linecap="round" stroke-linejoin="round">' + ''.join(elements) + '</g></svg>')
    output = ROOT / 'public/textures/backdrops' / f'{name}.webp'
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['magick', '-density', '192', 'svg:-', '-resize', f'{SIZE}x{SIZE}!',
                    '-strip', '-define', 'webp:lossless=true', str(output)], input=svg.encode(), check=True)
    assert 0 < output.stat().st_size < 250_000, output


def tiles():
    import bpy
    import json
    import struct
    from mathutils import Matrix

    sys.dont_write_bytecode = True
    library = runpy.run_path(str(Path(__file__).with_name('build_drizzl.py')))
    material, studio, render = [library[key] for key in ('material', 'studio', 'render')]
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # Face +Z after glTF export. Keep both surfaces neutral so the runtime can tint them.
    base, _ = material('Satin tile', (.41, .41, .41, 1), .49)
    raised, _ = material('Raised motif', (.52, .52, .52, 1), .37)
    brass, shader = material('Satin brass', (.51, .34, .16, 1), .38)
    shader.inputs['Metallic'].default_value = .51
    groups = []
    for name, paths in MOTIFS.items():
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.87, depth=.115)
        plaque = bpy.context.object
        for vertex in plaque.data.vertices:
            vertex.co.z -= .043
        plaque.name = f'{name} tile'
        plaque.data.materials.append(base)
        bevel = plaque.modifiers.new('Soft bevel', 'BEVEL')
        bevel.width, bevel.segments = .038, 4
        for polygon in plaque.data.polygons:
            polygon.use_smooth = True
        plaque.modifiers.new('Face normals', 'WEIGHTED_NORMAL').keep_sharp = True
        relief = bpy.data.curves.new(f'{name} relief', 'CURVE')
        relief.dimensions = '3D'
        relief.resolution_u = 1
        relief.bevel_depth, relief.bevel_resolution = .024, 2
        relief.use_fill_caps = True
        for path in paths:
            spline = relief.splines.new('POLY')
            closed = abs(path[0][0]-path[-1][0]) + abs(path[0][1]-path[-1][1]) < 1e-7
            points = path[:-1] if closed else path
            spline.points.add(len(points)-1)
            for point, (x, y) in zip(spline.points, points):
                point.co = (x, y, .025, 1)
            spline.use_cyclic_u = closed
        carving = bpy.data.objects.new(f'{name} relief', relief)
        bpy.context.collection.objects.link(carving)
        relief.materials.append(brass if name == 'heptagram' else raised)
        carving.select_set(True)
        bpy.context.view_layer.objects.active = carving
        plaque.select_set(False)
        bpy.ops.object.convert(target='MESH')
        carving = bpy.context.object
        for polygon in carving.data.polygons:
            polygon.use_smooth = True
        plaque.select_set(True)
        for obj in (plaque, carving):
            obj.rotation_euler.x = pi/2

        output = ROOT / 'public/models' / f'tile-{name}.glb'
        bpy.ops.export_scene.gltf(
            filepath=str(output), use_selection=True, export_apply=True,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_position_quantization=17, export_draco_normal_quantization=12,
            export_draco_texcoord_quantization=15,
        )
        data = output.read_bytes()
        manifest = json.loads(data[20:20 + struct.unpack_from('<I', data, 12)[0]])
        assert len(manifest['meshes']) == 2 and len(data) < 90_000, output
        assert all('KHR_draco_mesh_compression' in p['extensions'] for m in manifest['meshes'] for p in m['primitives'])
        groups.append((plaque, carving))

    for i, group in enumerate(groups):
        loc = ((i % 4 - (1.5 if i < 4 else 1))*.096, (.5 - i//4)*.118, .007)
        for obj in group:
            obj.rotation_euler.x = 0
            bpy.context.view_layer.update()
            obj.matrix_world = Matrix.Translation(loc) @ Matrix.Scale(.049, 4) @ obj.matrix_world
    bpy.ops.import_scene.gltf(filepath=str(library['GLB']))
    for obj in bpy.context.selected_objects:
        if obj.parent is None:
            obj.matrix_world = Matrix.Translation((.218, .003, 0)) @ Matrix.Scale(.67, 4) @ obj.matrix_world
    scene, camera = studio()
    scene.cycles.samples = 32
    render(scene, camera, 'compare-tiles.png', (.16, -.66, .91), (.033, 0, .027), .53, 1440, 920)


if __name__ == '__main__':
    if '--tiles' in sys.argv:
        tiles()
    else:
        for key in ('heritage', 'reach', 'faded', 'research', 'drizzl', 'strategy', 'sevenps', 'lahore'):
            texture(key)
