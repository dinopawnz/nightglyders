"""The floating island the tree stands on (recoloured deed grass island), baked in world metres.
Outputs meshy/prep/ng_island.glb (outside), ng_island_in.glb (cave walls: inward copy, flipped), ng_island_col.glb.
A shaft hole for the elevator is cut through at the tree centre."""
import bpy, bmesh, sys, json, math
from mathutils import Vector, Matrix
SRC = sys.argv[-4]; SX, SY = float(sys.argv[-3]), float(sys.argv[-2]); HOLE = float(sys.argv[-1])
import os
P = "/home/claude/ng/meshy/"
OUTD = os.environ.get("ISLOUT", P + "prep/")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
ob.parent = None
ob.scale = (SX, SX, SY)          # blender: z is up
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# put the top surface at the tree centre on y=0 (blender z)
cz = sorted(v.co.z for v in ob.data.vertices if math.hypot(v.co.x, v.co.y) < 60)
top = cz[int(len(cz) * 0.97)]
for v in ob.data.vertices: v.co.z -= top
print("TOP", top)
# ---- ONE FLAT WALKABLE TOP: everything on the top (the lumpy crust, the slope to the rim, the crystals) goes to y = 0;
# downward-facing points near the rim keep a few metres of thickness so the edge never turns into a paper-thin sheet
FLAT = float(os.environ.get("FLAT", "-22"))
# only the TOP layer becomes the floor; anything buried under it (the island had a second crust a few metres down)
# is pushed below the surface, so no two surfaces ever share the same height (that is what flickered)
from mathutils.bvhtree import BVHTree
me0 = ob.data
bvh = BVHTree.FromPolygons([v.co.copy() for v in me0.vertices], [list(p.vertices) for p in me0.polygons])
for v in me0.vertices:
    if v.co.z <= FLAT: continue
    hit = bvh.ray_cast(Vector((v.co.x, v.co.y, 300.0)), Vector((0, 0, -1)))
    top = hit[0] is not None and (hit[0].z - v.co.z) < 0.6
    v.co.z = 0.0 if top else min(v.co.z, -2.5)
ob.data.update()
# re-lay the moss on the flattened top straight from above (8 m tiles), so nothing is smeared
TILE = float(os.environ.get("TILE", "8"))
uvl = ob.data.uv_layers[0]
for poly in ob.data.polygons:
    if poly.normal.z > 0.9:
        for li in poly.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uvl.data[li].uv = (co.x / TILE, -co.y / TILE)

def cut_shaft(o, r, z0, z1):
    """remove the faces round the shaft (the hole's edge is hidden inside the trunk base)"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for it in range(4):
        near = [e for e in bm.edges if min(math.hypot(*v.co.xy) for v in e.verts) < r * 4 + 10 and max(v.co.z for v in e.verts) > -70]
        bmesh.ops.subdivide_edges(bm, edges=near, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    kill = [f for f in bm.faces if math.hypot(*f.calc_center_median().xy) < r and f.calc_center_median().z > -60]
    bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(o.data); bm.free()

def export(o, name, col=False):
    for x in bpy.context.scene.objects: x.select_set(x == o)
    kw = dict(export_materials="NONE", export_normals=False) if col else dict(export_image_format="AUTO", export_vertex_color="ACTIVE")
    bpy.ops.export_scene.gltf(filepath=OUTD + name + ".glb", export_format="GLB", use_selection=True, export_yup=True, export_apply=True, **kw)

# inside copy: shrink toward the shell's middle, flip normals
inn = ob.copy(); inn.data = ob.data.copy(); bpy.context.scene.collection.objects.link(inn)
zs = [v.co.z for v in inn.data.vertices]; zmid = (max(zs) + min(zs)) / 2
for v in inn.data.vertices:
    v.co.x *= 0.975; v.co.y *= 0.975; v.co.z = zmid + (v.co.z - zmid) * 0.93
bm = bmesh.new(); bm.from_mesh(inn.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(inn.data); bm.free()
cut_shaft(ob, HOLE, -400, 50); cut_shaft(inn, HOLE, -400, 50)
export(ob, "ng_island"); export(inn, "ng_island_in")
# collider: decimated outside (+ the inside floor comes with it: the collider is the whole shell)
col = ob.copy(); col.data = ob.data.copy(); bpy.context.scene.collection.objects.link(col)
m = col.modifiers.new("d", "DECIMATE"); m.ratio = 5000 / len(col.data.polygons); bpy.context.view_layer.objects.active = col; bpy.ops.object.modifier_apply(modifier="d")
col.data.materials.clear()
export(col, "ng_island_col", col=True)
V = [v.co for v in ob.data.vertices]
print("ISLAND", json.dumps({"top": top, "xmin": min(v.x for v in V), "xmax": max(v.x for v in V), "zmin": min(v.z for v in V), "zmax": max(v.z for v in V)}))
