import bpy, math
V="/home/claude/ng/meshy/v3/"
def col(src, out, dissolve, maxtris):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=V+src)
    o=[x for x in bpy.context.scene.objects if x.type=="MESH"][0]; bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=0.01)
    if dissolve: bpy.ops.mesh.dissolve_limited(angle_limit=math.radians(1.0))
    bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode="OBJECT")
    if len(o.data.polygons) > maxtris:
        m=o.modifiers.new("d","DECIMATE"); m.ratio=maxtris/len(o.data.polygons); bpy.ops.object.modifier_apply(modifier="d")
    o.data.materials.clear()
    for x in bpy.context.scene.objects: x.select_set(x==o)
    bpy.ops.export_scene.gltf(filepath=V+out,export_format="GLB",use_selection=True,export_yup=True,export_apply=True,export_materials="NONE",export_normals=False)
    print("COL", out, len(o.data.polygons))
col("ng_island_out.glb","ng_island_col.glb",True,90000)
col("ng_island_in.glb","ng_island_in_col.glb",False,8000)
