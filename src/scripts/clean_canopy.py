"""The leaf cluster without its dangling tendrils (they break into floating shards in game): cut everything below the
leaf mass, then drop any piece left hanging free. -> meshy/models/canopy_cluster_clean.glb (source for prep2)"""
import bpy, bmesh, sys
ZCUT = float(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else -0.2
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/home/claude/ng/meshy/models/canopy_cluster.glb")
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(ob.data)
M = ob.matrix_world
kill = [f for f in bm.faces if max((M @ v.co).z for v in f.verts) < ZCUT]
bmesh.ops.delete(bm, geom=kill, context="FACES")
# pieces now disconnected from the main leaf mass (cut-off tendril stubs, specks): remove
bm.faces.ensure_lookup_table(); seen = set(); comps = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; seen.add(f.index); comp = []
    while st:
        g = st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    comps.append(comp)
comps.sort(key=len, reverse=True)
small = [f for c in comps[1:] if len(c) < 0.01 * len(comps[0]) for f in c]
bmesh.ops.delete(bm, geom=small, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(ob.data); bm.free()
print("CLEAN canopy: removed %d tendril faces, %d stray faces; %d faces left" % (len(kill), len(small), len(ob.data.polygons)))
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath="/home/claude/ng/meshy/models/canopy_cluster_clean.glb", export_format="GLB", use_selection=True, export_image_format="AUTO")
