"""raycast heights on a GLB: heights.py -- file.glb x,z x,z ...  (downward rays from y=+500, all hits)"""
import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
dg = bpy.context.evaluated_depsgraph_get()
for xz in a[1:]:
    x, z = map(float, xz.split(","))
    hits = []; o = Vector((x, -z, 600)); d = Vector((0, 0, -1))
    for k in range(8):
        ok, loc, n, i, ob, m = bpy.context.scene.ray_cast(dg, o, d)
        if not ok: break
        hits.append(round(loc.z, 1)); o = loc + d * 0.05
    print("H", xz, hits)
