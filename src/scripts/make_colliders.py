"""Solid shapes for every model: a detailed copy of the visible mesh, pushed out a few cm so feet rest ON the surface.
usage: make_colliders.py -- name:tris:scale[:bowl] ...    reads meshy/v3/<name>.glb -> meshy/v3/<name>_col.glb
scale = the typical size the model is used at (to turn ~0.12 m of push-out into model units)"""
import bpy, bmesh, sys, math
V3 = "/home/claude/ng/meshy/v3/"
PUSH_M = 0.12
for arg in sys.argv[sys.argv.index("--") + 1:]:
    p = arg.split(":"); name, tris, scale = p[0], int(p[1]), float(p[2]); bowl = len(p) > 3
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=V3 + name + ".glb")
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in bpy.context.scene.objects: o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.parent = None
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    # weld the seams first so the solid shape is one closed skin (no slits to slip through)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    if bowl:
        # the elevator: keep only the floor + a waist-high rim (no roof to hit); y(up) = blender z
        zmin = min(v.co.z for v in bm.verts)
        cut = zmin + float(p[3]) if p[3] not in ("", "bowl") else zmin + 0.5
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, cut), plane_no=(0, 0, 1), clear_outer=True)
    bm.to_mesh(me); bm.free()
    n0 = len(me.polygons)
    if n0 > tris:
        m = ob.modifiers.new("d", "DECIMATE"); m.ratio = tris / n0; m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")
    # push out along the smooth normals
    d = PUSH_M / scale
    me.update()
    for v in me.vertices: v.co += v.normal * d
    me.materials.clear()
    while len(me.uv_layers): me.uv_layers.remove(me.uv_layers[0])
    for c in list(me.color_attributes): me.color_attributes.remove(c)
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=V3 + name + __import__("os").environ.get("OUTSUF", "_col") + ".glb", export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_materials="NONE", export_normals=False)
    print("COL", name, n0, "->", len(me.polygons))
