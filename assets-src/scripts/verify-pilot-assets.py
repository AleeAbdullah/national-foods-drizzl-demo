"""Re-import the five pilot exports and check their glTF and mesh contracts."""
import json
import struct
from pathlib import Path

import bpy
from mathutils import Vector

MODELS = Path(__file__).resolve().parents[2] / "public/models"
DRACO = "KHR_draco_mesh_compression"
ASSETS = {
    "props-red-chilli.glb": ({"RedChilli"}, 2000),
    "props-green-chilli.glb": ({"GreenChilli"}, 2000),
    "props-lime-slice.glb": ({"LimeSlice"}, 2000),
    "lahore-diorama.glb": ({"Minar", "Park", "Buildings", "Roads", "River", "Trees", "Tile"}, 40000),
    "outlet-pin.glb": ({"OutletPin"}, 1000),
}


def check_asset(file, expected, budget):
    raw = file.read_bytes()
    magic, version, total, json_size, chunk = struct.unpack_from("<4sIII4s", raw)
    assert (magic, version, total, chunk) == (b"glTF", 2, len(raw), b"JSON"), file
    gltf = json.loads(raw[20:20+json_size])
    assert DRACO in gltf["extensionsRequired"], file
    assert {node["name"] for node in gltf["nodes"]} == expected, file
    assert all(not (node.keys() & {"translation", "rotation", "scale", "matrix"})
               for node in gltf["nodes"]), file

    export_count = {}
    for node in gltf["nodes"]:
        primitives = gltf["meshes"][node["mesh"]]["primitives"]
        for primitive in primitives:
            assert DRACO in primitive["extensions"], (file, node["name"])
            assert primitive.get("mode", 4) == 4
            pbr = gltf["materials"][primitive["material"]].get("pbrMetallicRoughness", {})
            assert pbr.get("metallicFactor", 1) == 0, (file, node["name"])
        export_count[node["name"]] = sum(gltf["accessors"][p["indices"]]["count"]//3 for p in primitives)
        if node["name"] in ("Minar", "OutletPin"):
            positions = [gltf["accessors"][p["attributes"]["POSITION"]] for p in primitives]
            height = max(a["max"][1] for a in positions) - min(a["min"][1] for a in positions)
            expected_height = .44 if node["name"] == "Minar" else .027
            assert abs(height-expected_height) < .002, (file, height)
        if node["name"] == "OutletPin":
            pin_mat = gltf["materials"][primitives[0]["material"]]
            assert pin_mat.get("emissiveFactor") == [.5, .5, .5], file

    for im in gltf.get("images", []):
        assert im["mimeType"] == "image/png" and "uri" not in im, file
        view = gltf["bufferViews"][im["bufferView"]]
        offset = 28 + json_size + view.get("byteOffset", 0)
        assert raw[offset:offset+8] == b"\x89PNG\r\n\x1a\n", file
        assert max(struct.unpack_from(">II", raw, offset+16)) <= 1024, file

    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(file)) == {"FINISHED"}, file
    counts = {}
    for obj in bpy.context.scene.objects:
        assert obj.type == "MESH", obj.name
        assert obj.location.length < 1e-6 and tuple(obj.scale) == (1, 1, 1), obj.name
        data = obj.data
        data.calc_loop_triangles()
        counts[obj.name] = len(data.loop_triangles)
        if file.name.startswith("props-"):
            vertices = [v.co for v in data.vertices]
            volume, moment = 0, Vector()
            for tri in data.loop_triangles:
                a, b, c = [vertices[i] for i in tri.vertices]
                weight = a.dot(b.cross(c))
                volume += weight
                moment += weight * (a+b+c)
            assert volume > 0 and (moment/(4*volume)).length < .00015, (file, volume, moment)
            if obj.name == "LimeSlice":
                thickness = max(v.z for v in vertices)-min(v.z for v in vertices)
                assert abs(thickness-.006) < .0001, thickness
                assert {"Lime Rind", "Lime Flesh", "Lime Pith"} == {mat.name for mat in data.materials}
                texture = bpy.data.images.get("lime-flesh")
                assert texture and tuple(texture.size) == (256, 256)
                red = texture.pixels[::4]
                assert max(red) - min(red) > .15
                flesh_uvs = [data.uv_layers.active.uv[i].vector.x
                             for face in data.polygons if data.materials[face.material_index].name == "Lime Flesh"
                             for i in face.loop_indices]
                assert max(flesh_uvs) - min(flesh_uvs) > .8
    assert counts == export_count and sum(counts.values()) <= budget, (file, counts, export_count)
    print(f"VERIFIED {file.name} | {len(raw):,} bytes | {sum(counts.values()):,} triangles | "
          + ", ".join(f"{name} {n:,}" for name, n in sorted(counts.items())), flush=True)


for filename, (names, triangle_budget) in ASSETS.items():
    check_asset(MODELS / filename, names, triangle_budget)
