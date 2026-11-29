"""own_cutcol.py (v9): the crown-gate branch's solid = the clean limb_long solid, cut by the same vertical plane as its visual
(limb_cut.py), with the cut capped -> a closed solid."""
import sys, numpy as np
import bpy, bmesh
src = open("/home/claude/ng/scripts/limb_cut.py").read(); exec(src[:src.index("def bl(v)")])     # co, n_nat (native glTF frame)
# the VISUAL was cut with the branch rows of its day (proxies "limb_v8"); cut the solid with exactly that plane
_PX = json.load(open(V3 + "proxies.json"))
LN = 1.9048; xt = -ucut * LN                 # (limb_cut's own loader skips the file's transform and reads a length of 0)
if "limb_v8" in _PX:
    rows = np.array(_PX["limb_v8"]); row = np.array([np.interp(xt, rows[::-1, 0], rows[::-1, k]) for k in range(5)]); co = (xt, row[1] + row[3], row[2])
import pygltflib
SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
g = pygltflib.GLTF2().load(SRC); blob = g.binary_blob(); pr = g.meshes[0].primitives[0]
a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
V = np.frombuffer(blob, np.float32, a.count * 3, (bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(float)
ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]; F = np.frombuffer(blob, np.uint32, ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3)
bm = bmesh.new(); vs = [bm.verts.new(p) for p in V]
for f in F:
    try: bm.faces.new([vs[i] for i in f])
    except ValueError: pass
r = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=tuple(n_nat), clear_outer=True)
bnd = [e for e in bm.edges if len(e.link_faces) == 1]
bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
vol = sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in bm.faces) / 6
if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.verts.index_update()
W = np.array([v.co[:] for v in bm.verts], np.float32); FF = np.array([[v.index for v in f.verts] for f in bm.faces], np.uint32)
open_e = sum(1 for e in bm.edges if len(e.link_faces) != 2)
from pygltflib import GLTF2, Scene, Node, Mesh as GMesh, Primitive, Attributes, Accessor, BufferView, Buffer
vb, fb = W.tobytes(), FF.tobytes()
h = GLTF2(scene=0, scenes=[Scene(nodes=[0])], nodes=[Node(mesh=0)], meshes=[GMesh(primitives=[Primitive(attributes=Attributes(POSITION=0), indices=1)])],
          accessors=[Accessor(bufferView=0, componentType=5126, count=len(W), type="VEC3", min=W.min(0).tolist(), max=W.max(0).tolist()), Accessor(bufferView=1, componentType=5125, count=FF.size, type="SCALAR")],
          bufferViews=[BufferView(buffer=0, byteOffset=0, byteLength=len(vb), target=34962), BufferView(buffer=0, byteOffset=len(vb), byteLength=len(fb), target=34963)], buffers=[Buffer(byteLength=len(vb) + len(fb))])
h.set_binary_blob(vb + fb); h.save_binary(OUT); print("cut solid", len(FF), "tris, edges not shared by exactly 2 faces:", open_e)
