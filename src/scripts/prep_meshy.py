"""Prepare one Meshy GLB: decimate, re-pivot, export render model + invisible collider copy.
usage: prep_meshy.py -- <name> <tris> <pivot> [coltris]
pivot: base | top | center | +x | -x | +z | -z   (end pivots = centre of that end's cut face)
out: meshy/prep/<name>.glb  and  meshy/prep/<name>_col.glb (no materials)"""
import bpy, bmesh, sys, os, json
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
name, tris, pivot = a[0], int(a[1]), a[2]
coltris = int(a[3]) if len(a) > 3 else 0
SRC = f"/home/claude/ng/meshy/models/{name}.glb"
OUT = "/home/claude/ng/meshy/prep/"; os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects: o.select_set(o in meshes)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
# bake parent transforms
ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def verts_yup(o):
    # blender is z-up; work in gltf/MML space (x, z, -y)
    v = np.array([vv.co[:] for vv in o.data.vertices])
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)

V = verts_yup(ob)
mn, mx = V.min(0), V.max(0)
c = (mn + mx) / 2
if pivot == "base":   p = np.array([c[0], mn[1], c[2]])
elif pivot == "top":  p = np.array([c[0], mx[1], c[2]])
elif pivot == "center": p = c
else:
    ax = {"x": 0, "z": 2}[pivot[1]]
    end = mx[ax] if pivot[0] == "+" else mn[ax]
    span = mx[ax] - mn[ax]
    s = V[np.abs(V[:, ax] - end) < span * 0.04]
    p = s.mean(0); p[ax] = end
# move pivot to origin (convert back to blender coords)
off = Vector((-p[0], p[2], -p[1]))
for vv in ob.data.vertices: vv.co += off

n0 = len(ob.data.polygons)
if tris and n0 > tris:
    m = ob.modifiers.new("dec", "DECIMATE"); m.ratio = tris / n0; m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
n1 = len(ob.data.polygons)

V = verts_yup(ob)
info = {"name": name, "tris_in": n0, "tris": n1, "min": V.min(0).round(4).tolist(), "max": V.max(0).round(4).tolist()}
bpy.ops.export_scene.gltf(filepath=OUT + name + ".glb", export_format="GLB", use_selection=True, export_yup=True,
                          export_apply=True, export_image_format="AUTO")
if coltris:
    m = ob.modifiers.new("dec2", "DECIMATE"); m.ratio = min(1.0, coltris / n1); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec2")
    ob.data.materials.clear()
    for l in list(ob.data.uv_layers): ob.data.uv_layers.remove(l)
    info["col_tris"] = len(ob.data.polygons)
    bpy.ops.export_scene.gltf(filepath=OUT + name + "_col.glb", export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_materials="NONE", export_normals=False)
json.dump(info, open(OUT + name + ".json", "w"))
print("PREP", json.dumps(info))
