"""v11i THE CORRUPTED ROOT GUARDIAN (the cave raid's boss), from the three Meshy models the owner approved (made on his Meshy
account 2026-12-20): body, fist, root-mound base.  Each is cut down to a game-sized mesh (Blender decimate), its pictures shrunk,
and set in the SAME frame as the ice-castle raid's parts so the raid code drives it unchanged:
  rg_body  (replaces icq_body):  height 1, its foot at y 0, centred, facing +z
  rg_fist  (replaces icq_hand):  height 1 (0 .. 1), the knuckles along +z, about 0.7 x 1 x 2
  rg_base  (replaces icq_base):  the root mound, its foot at y 0, centred; the little figure Meshy stood on its stump is cut away
usage: bvenv/bin/python own_rootguardian.py  -> meshy/v3/rg_body.glb, rg_fist.glb, rg_base.glb"""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
IN = "/home/claude/meshy_in/"; OUT = "/home/claude/ng/meshy/v3/"
JOBS = [("rg_body", "rg_body_raw", 60000, 2048), ("rg_fist", "rg_fist_raw", 16000, 1024), ("rg_base", "rg_base_raw", 40000, 2048)]

def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=IN + name + ".glb")
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    for o in [o for o in bpy.context.scene.objects if o.type != "MESH"]: bpy.data.objects.remove(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob

def gl(v): return (v.x, v.z, -v.y)                     # Blender -> glTF frame (y up)
for out, src, target, tex in JOBS:
    ob = load(src); me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    if out == "rg_base":                               # cut the figure standing on the stump (narrow, over the stump top)
        kill = [f for f in bm.faces if (lambda c: (c[1] > 0.295 and math.hypot(c[0], c[2]) < 0.175) or c[1] > 0.47)(gl(f.calc_center_median()))]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me); bm.free()
    n0 = len(me.polygons)
    m = ob.modifiers.new("dec", "DECIMATE"); m.ratio = min(1.0, target / max(1, n0)); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    # into the raid frame (all in glTF axes: y up)
    if out == "rg_fist": ob.rotation_euler = (0, 0, math.radians(90)); bpy.ops.object.transform_apply(rotation=True)   # long axis -> along z (knuckles +z)
    vs = [gl(v.co) for v in ob.data.vertices]
    mn = [min(v[i] for v in vs) for i in range(3)]; mx = [max(v[i] for v in vs) for i in range(3)]
    h = mx[1] - mn[1]; s = 1.0 / h
    cx, cz = (mn[0] + mx[0]) / 2, (mn[2] + mx[2]) / 2
    # glTF (x, y, z) -> Blender (x, -z, y): move foot to 0, centre, then scale
    ob.location = Vector((-cx * s, cz * s, -mn[1] * s)); ob.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=True, scale=True)
    for img in bpy.data.images:                        # smaller pictures (owner: jpg, sized to the object)
        if img.size[0] > tex: img.scale(tex, tex)
    ob.name = out
    bpy.ops.export_scene.gltf(filepath=OUT + out + ".glb", export_format="GLB", use_selection=False, export_image_format="JPEG",
                              export_jpeg_quality=88, export_apply=True, export_yup=True)
    vs = [gl(v.co) for v in ob.data.vertices]
    print(out, n0, "->", len(ob.data.polygons), "faces; size", [round(max(v[i] for v in vs) - min(v[i] for v in vs), 3) for i in range(3)])
