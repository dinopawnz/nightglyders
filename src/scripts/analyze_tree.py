import bpy, sys, json, math
import numpy as np
f = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f)
trunkV, leafV = [], []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    me = o.data; M = o.matrix_world
    for p in me.polygons:
        mat = me.materials[p.material_index].name.lower() if me.materials else ""
        for vi in p.vertices:
            v = M @ me.vertices[vi].co
            (leafV if "leaf" in mat else trunkV).append((v.x, -v.y, v.z) if False else (v.x, v.z, -v.y))   # MML space: x, y up, z
T = np.array(trunkV); Lf = np.array(leafV)
print("trunk verts", len(T), "leaf verts", len(Lf))
print("trunk bbox", T.min(0).round(1), T.max(0).round(1))
print("leaf  bbox", Lf.min(0).round(1), Lf.max(0).round(1))
H = T[:, 1].max()
out = []
for y in np.linspace(0, H, 25):
    s = T[np.abs(T[:, 1] - y) < H / 50]
    if len(s) < 5: continue
    c = s[:, [0, 2]].mean(0); r = np.percentile(np.linalg.norm(s[:, [0, 2]] - c, axis=1), 80)
    out.append([round(float(y), 2), round(float(c[0]), 2), round(float(c[1]), 2), round(float(r), 2), len(s)])
    print(f"y {y:6.1f}  centre ({c[0]:6.1f},{c[1]:6.1f})  r80 {r:5.1f}  n {len(s)}")
json.dump({"slices": out, "leaf_min": Lf.min(0).tolist(), "leaf_max": Lf.max(0).tolist()}, open(f.replace(".glb", "_trunk.json"), "w"))
