"""top-surface height grid of the island (first hit from above), 8 m cells -> meshy/hgrid.json"""
import bpy, json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/home/claude/ng/meshy/v3/ng_island_out.glb")
dg = bpy.context.evaluated_depsgraph_get()
S = 8; R = 440; out = {"s": S, "r": R, "h": []}
for i in range(-R, R + 1, S):
    row = []
    for j in range(-R, R + 1, S):
        ok, loc, n, idx, ob, m = bpy.context.scene.ray_cast(dg, Vector((i, -j, 600)), Vector((0, 0, -1)))
        row.append(round(loc.z, 2) if ok else None)
    out["h"].append(row)
json.dump(out, open("/home/claude/ng/meshy/hgrid.json", "w"))
print("grid done")
