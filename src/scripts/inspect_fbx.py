import bpy, sys, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type == "MESH":
        me = o.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        mn = [min(v[i] for v in bb) for i in range(3)]; mx = [max(v[i] for v in bb) for i in range(3)]
        print("MESH", o.name, "tris", tris, "mats", [m.name for m in me.materials], "size", [round(mx[i] - mn[i], 2) for i in range(3)], "min", [round(v, 2) for v in mn], "uvs", len(me.uv_layers), "scale", tuple(round(s, 3) for s in o.scale))
