"""The crown's arrival branch: limb_long cut by a VERTICAL plane (in the world) through its top at U_CUT, so nothing pokes
up out of the crown bowl floor and the cut's top edge lines up with the floor's edge.
Makes meshy/v3/limb_long_c_raw.glb (-> finish3) and the walkable tube limb_long_c_col.  Reads city.json crown_gate."""
import bpy, bmesh, sys, json, math
import numpy as np
V3 = "/home/claude/ng/meshy/v3/"
sys.path.insert(0, "/home/claude/ng/scripts")
from proxies import Mesh, superellipse, write, load
G = json.load(open("/home/claude/ng/meshy/city.json"))["crown_gate"]
beta, ucut = G[3], G[4]
b = math.radians(beta)                                  # the item's rz (= -(-beta)): the branch tilts down outward by beta
LN = -load("limb_long")[:, 0].min()
rows = np.array(json.load(open(V3 + "proxies.json"))["limb"])
xt = -ucut * LN
row = np.array([np.interp(xt, rows[::-1, 0], rows[::-1, k]) for k in range(5)])
# native-space plane: the world-vertical plane facing the trunk, scaled into native units (the model is scaled 74 x 86 x 86)
SL, ST = 74.0, 86.0
nw = np.array([math.cos(b), -math.sin(b), 0.0])         # world-frame (pre-turn) normal of a vertical plane, in tilted coords
n_nat = nw * [SL, ST, ST]; n_nat /= np.linalg.norm(n_nat)   # normals transform by the inverse-transpose of the scale
co = (xt, row[1] + row[3], row[2])
def bl(v): return (v[0], -v[2], v[1])                    # MML -> blender
def cut(bm):
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=bl(co), plane_no=bl(n_nat), clear_outer=True)
    return [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
# visual
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=V3 + "limb_long_raw.glb")
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(ob.data); cut(bm); bm.to_mesh(ob.data); bm.free()
for o in bpy.context.scene.objects: o.select_set(o == ob)
bpy.ops.export_scene.gltf(filepath=V3 + "limb_long_c_raw.glb", export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
                          export_image_format="AUTO", export_vertex_color="ACTIVE")
print("LIMBCUT visual", len(ob.data.polygons), "beta", round(beta, 2))
# walkable tube: the full measured tube, then the same vertical cut, capped
M = Mesh(); P = []
for x, cy, cz, h, w in rows:
    P.append([[x, y, z] for (y, z) in superellipse(cy, cz, h, h, w, 16, 2.8)])
M.grid(P); M.cap(P[0][::-1], list(rows[0][:3])); M.cap(P[-1], list(rows[-1][:3]))
bm = bmesh.new()
vs = [bm.verts.new(bl(v)) for v in M.V]
for f in M.F:
    try: bm.faces.new([vs[i] for i in f])
    except ValueError: pass
edges = cut(bm)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=bm.faces)
V = [(v.co.x, v.co.z, -v.co.y) for v in bm.verts]; idx = {v: i for i, v in enumerate(bm.verts)}
F = [[idx[v] for v in f.verts] for f in bm.faces]
write("limb_long_c", V, F)
