"""own_solid.py (v9) - turn what you SEE into a clean SOLID collider that works in Otherside.

Why: Otherside (Unreal physics) only stops you on the FRONT of a collider triangle, and a paper-thin open sheet lets you sink in
and drop through when you land.  v8's floors/walls were open sheets with mixed facing -> you fell through the island, got stuck in
the tunnel floors and ended up INSIDE branches.  Everything that worked (lily pads, perches, hull props) was a closed solid.

This script makes every collider a closed, consistently outward-facing solid, built from the visual model itself:
  1. load the visual (glTF frame), drop glow strips / flames (material names matching --skip)
  2. simplify (planar dissolve for flat areas, then collapse to --tris)
  3. each connected part gets one consistent facing, matching the way the visual faces (the side you see = the side you touch)
  4. a part that is already closed is kept as it is (a clean solid); an open sheet becomes a SHELL: the sheet + a copy pushed back
     away from the player side by up to --thick (never further than ~45 % of the way to the model's own opposite side, so thin
     rails and planks stay thin) + walls round its edges
  5. checked: no open edges, every edge used once each way

Run with the Blender python:  own_solid.py -- <visual.glb> <out_col.glb> [--tris N] [--thick T] [--tmin t] [--skip regex]
                                [--scale sx,sy,sz]   (thickness is in metres after this scale; the output is in the model's own units)
                                [--keep-closed 0|1] [--drop-small m]  (drop parts whose size is under m metres: leaves, sparks)
"""
import sys, re, math, json
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, OUT = argv[0], argv[1]
opt = {"--tris": "6000", "--thick": "1.0", "--tmin": "0.15", "--skip": "^$", "--scale": "1,1,1", "--keep-closed": "1", "--drop-small": "0", "--planar": "1.5", "--cut": "", "--voxel": "0", "--hf": "0", "--hf-depth": "0.15", "--seal": "0", "--hf-split": "1e9"}
i = 2
while i < len(argv): opt[argv[i]] = argv[i + 1]; i += 2
TRIS, THICK, TMIN = int(opt["--tris"]), float(opt["--thick"]), float(opt["--tmin"])
SKIP = re.compile(opt["--skip"], re.I); SC = np.array([float(v) for v in opt["--scale"].split(",")])
KEEP_CLOSED = opt["--keep-closed"] == "1"; DROP = float(opt["--drop-small"]); PLANAR = float(opt["--planar"])

import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

# ---- 1. gather the visual's triangles in the glTF frame (Blender imports Y-up as Z-up: gltf (x,y,z) = blender (x, z, -y)) x scale
V, F = [], []
for ob in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
    me = ob.data; M = ob.matrix_world
    names = [(s.material.name if s.material else "") for s in ob.material_slots] or [""]
    me.calc_loop_triangles()
    base = len(V)
    for v in me.vertices:
        w = M @ v.co; V.append((w.x * SC[0], w.z * SC[1], -w.y * SC[2]))
    for t in me.loop_triangles:
        if SKIP.search(names[min(t.material_index, len(names) - 1)]): continue
        F.append([base + t.vertices[0], base + t.vertices[1], base + t.vertices[2]])
V = np.array(V, float); F = np.array(F, int)
if opt["--cut"]:          # cx,cz,r,y0 (model units): drop the soft middle (a hearth's flames) so you can jump into the bowl
    cx, cz, cr, cy = [float(v) for v in opt["--cut"].split(",")]; Cn = V[F].mean(1) / SC
    keep = ~((np.hypot(Cn[:, 0] - cx, Cn[:, 2] - cz) < cr) & (Cn[:, 1] > cy)); print("cut out %d tris" % (~keep).sum()); F = F[keep]
print("visual: %d tris" % len(F))
HF = float(opt["--hf"])
if HF > 0:
    # HEIGHTFIELD mode (thin sagging things like a hammock): the top-most surface on a grid of cells, as small closed blocks
    bvhf = BVHTree.FromPolygons([Vector(p) for p in V], F.tolist(), epsilon=0.0)
    lo, hi = V.min(0), V.max(0); dep = float(opt["--hf-depth"]); OV, OF = [], []
    box = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
    for x in np.arange(lo[0], hi[0], HF):
        for z in np.arange(lo[2], hi[2], HF):
            hit = bvhf.ray_cast(Vector((x + HF / 2, hi[1] + 1, z + HF / 2)), Vector((0, -1, 0)))
            if hit[0] is None: continue
            y = hit[0].y; b = len(OV)
            split = float(opt["--hf-split"])                      # cells whose top is above this (model units x scale) = posts/frame: solid to the foot
            for yy in ((lo[1] if dep < 0 or y > split else y - dep), y):      # depth -1: a column right down to the model's foot
                OV += [(x, yy, z), (x + HF, yy, z), (x + HF, yy, z + HF), (x, yy, z + HF)]
            OF += [[b + i for i in t] for t in box]
    OV = np.array(OV, float); OF = np.array(OF, int)
    vol = sum(np.dot(OV[f[0]], np.cross(OV[f[1]], OV[f[2]])) for f in OF[:12]) / 6
    if vol < 0: OF = OF[:, ::-1]
    print("heightfield: %d blocks" % (len(OF) // 12)); HFV, HFF = OV, OF
# work in a Blender mesh (frame doesn't matter any more: we write positions straight back)
if HF > 0: V = np.zeros((3, 3)); F = np.array([[0, 1, 2]])     # (nothing else to build)
me = bpy.data.meshes.new("w"); me.from_pydata(V.tolist(), [], F.tolist()); me.validate(); me.update()
bm = bmesh.new(); bm.from_mesh(me)
diag = float(np.linalg.norm(V.max(0) - V.min(0)))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(1e-5, diag * 2e-5))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-12], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.normal_update()

# ---- drop tiny loose parts (sparks, little leaves) if asked
def components(bm):
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; comp = []; seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        out.append(comp)
    return out
bm.faces.index_update()
if DROP > 0:
    kill = []
    for comp in components(bm):
        P = np.array([v.co[:] for f in comp for v in f.verts])
        if float(np.linalg.norm(P.max(0) - P.min(0))) < DROP: kill += comp
    if kill: bmesh.ops.delete(bm, geom=kill, context="FACES"); print("dropped %d tiny-part faces" % len(kill))

# remember the way the visual faces (per face, by its centre) before simplifying
bm.faces.ensure_lookup_table()
C0 = np.array([f.calc_center_median()[:] for f in bm.faces]); N0 = np.array([f.normal[:] for f in bm.faces]); A0 = np.array([f.calc_area() for f in bm.faces])
ref_bvh = BVHTree.FromBMesh(bm)
ref_n = {i: Vector(N0[i]) for i in range(len(N0))}

# ---- 2. simplify (Meshy models first get a watertight voxel skin: their own meshes are full of seams and overlaps)
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new("w", me); bpy.context.scene.collection.objects.link(ob)
VOX = float(opt["--voxel"])
if VOX > 0:
    bmh = bmesh.new(); bmh.from_mesh(ob.data); bmesh.ops.holes_fill(bmh, edges=bmh.edges, sides=0); bmh.to_mesh(ob.data); bmh.free()   # close cut ends first
    m = ob.modifiers.new("v", "REMESH"); m.mode = "VOXEL"; m.voxel_size = VOX; m.adaptivity = 0.0; m.use_smooth_shade = False
    dg = bpy.context.evaluated_depsgraph_get(); mv = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = mv
    print("voxel skin: %d faces" % len(mv.polygons))
    if len(mv.polygons) == 0: raise SystemExit("voxel skin empty")
nf = len(me.polygons)
if PLANAR > 0 and nf > TRIS:
    m = ob.modifiers.new("p", "DECIMATE"); m.decimate_type = "DISSOLVE"; m.angle_limit = math.radians(PLANAR); m.delimit = set()
    m2 = ob.modifiers.new("t", "TRIANGULATE")
dg = bpy.context.evaluated_depsgraph_get()
me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me2
if len(me2.polygons) > TRIS:
    m = ob.modifiers.new("c", "DECIMATE"); m.decimate_type = "COLLAPSE"; m.ratio = TRIS / len(me2.polygons); m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); me3 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me3
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.triangulate(bm, faces=bm.faces)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(1e-5, diag * 2e-5))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context="FACES")
bm.normal_update(); bm.faces.index_update()
print("simplified: %d tris" % len(bm.faces))

# ---- 3. consistent facing per part, matching the visual
def vote(comp):
    s = 0.0
    for f in comp:
        loc, nrm, idx, d = ref_bvh.find_nearest(f.calc_center_median())
        if idx is not None: s += f.calc_area() * f.normal.dot(ref_n[idx])
    return s
comps = components(bm)
closed_n = open_n = 0
parts = []
for comp in comps:
    bmesh.ops.recalc_face_normals(bm, faces=comp)
    is_closed = all(len(e.link_faces) == 2 for f in comp for e in f.edges)
    if not is_closed or True:
        if vote(comp) < 0: bmesh.ops.reverse_faces(bm, faces=comp)
    if is_closed:
        # a closed part must face OUT (its enclosed volume positive); the vote agrees for a well-made visual, the volume decides
        vol = sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in comp) / 6.0
        if vol < 0: bmesh.ops.reverse_faces(bm, faces=comp)
    parts.append((comp, is_closed)); closed_n += is_closed; open_n += not is_closed
bm.normal_update()
print("parts: %d closed, %d open sheets" % (closed_n, open_n))

# ---- 4. build the solid
bvh = BVHTree.FromBMesh(bm)
OV, OF = [], []
def addv(p): OV.append(tuple(p)); return len(OV) - 1
for comp, is_closed in parts:
    vids = {}
    for f in comp:
        for v in f.verts:
            if v.index not in vids: vids[v.index] = v
    if is_closed and KEEP_CLOSED:
        m = {vi: addv(v.co) for vi, v in vids.items()}
        for f in comp: OF.append([m[v.index] for v in f.verts])
        continue
    # open sheet -> shell. per-vertex push-back direction = -(average normal of its faces in this part)
    top, bot = {}, {}
    tf = {}                                   # also cast from the middle of every face (big flat faces have corners only at their rim)
    for f in comp:
        c = f.calc_center_median(); hit = bvh.ray_cast(c - f.normal * (diag * 1e-5), -f.normal, THICK * 3)
        if hit[0] is not None:
            d = 0.45 * (hit[3] + diag * 1e-5)
            for v in f.verts: tf[v.index] = min(tf.get(v.index, 1e9), d)
    for vi, v in vids.items():
        n = Vector((0, 0, 0))
        for f in v.link_faces: n += f.normal * f.calc_area()
        if n.length < 1e-12: n = Vector((0, 1, 0))
        n.normalize()
        o = v.co - n * (diag * 1e-5)
        hit = bvh.ray_cast(o, -n, THICK * 3)
        # never more than 45 % of the way to the other side (a thin plate's underside must not poke up through its top)
        t = THICK if hit[0] is None else max(min(THICK, 0.45 * (hit[3] + diag * 1e-5)), min(TMIN, 0.45 * (hit[3] + diag * 1e-5)), 1e-3)
        if vi in tf: t = max(min(t, tf[vi]), 1e-3)
        top[vi] = addv(v.co); bot[vi] = addv(v.co - n * t)
    cset = set(comp)
    for f in comp:
        a, b, c = [v.index for v in f.verts]
        OF.append([top[a], top[b], top[c]]); OF.append([bot[a], bot[c], bot[b]])
        for l in f.loops:                                   # an edge with no neighbour in this part -> a wall down to the copy
            if len([g for g in l.edge.link_faces if g in cset]) == 1:
                x, y = l.vert.index, l.link_loop_next.vert.index
                OF.append([top[y], top[x], bot[x]]); OF.append([top[y], bot[x], bot[y]])
if HF > 0: OV, OF = HFV, HFF
OV = np.array(OV, float); OF = np.array(OF, int)

# ---- 4b. (optional) seal SMALL holes left by messy source meshes (loops of up to --seal edges; doorways are far bigger)
SEAL = int(opt["--seal"])
if SEAL > 0:
    bs = bmesh.new(); vv = [bs.verts.new(p) for p in OV]
    for f in OF:
        try: bs.faces.new([vv[i] for i in f])
        except ValueError: pass
    bmesh.ops.remove_doubles(bs, verts=bs.verts, dist=max(1e-5, diag * 2e-5))
    for _ in range(3):
        bnd = [e for e in bs.edges if len(e.link_faces) == 1]
        if not bnd: break
        bmesh.ops.holes_fill(bs, edges=bnd, sides=SEAL)
    bmesh.ops.triangulate(bs, faces=bs.faces)
    # faces whose edges now run the same way as a neighbour's were filled the wrong way round: flip them
    bs.edges.ensure_lookup_table()
    for f in bs.faces:
        bad = 0
        for l in f.loops:
            for g in l.edge.link_faces:
                if g is f: continue
                for m in g.loops:
                    if m.edge is l.edge and m.vert is l.vert: bad += 1
        if bad >= 2: f.normal_flip()
    bs.verts.index_update()
    OV = [v.co[:] for v in bs.verts]; OF = [[v.index for v in f.verts] for f in bs.faces]
    print("sealed small holes: %d open edges left" % sum(1 for e in bs.edges if len(e.link_faces) == 1))
    OV = np.array(OV, float); OF = np.array(OF, int)

# ---- 5. check: closed, each edge used once each way
from collections import Counter
P = np.round(OV, 5); u, inv = np.unique(P, axis=0, return_inverse=True); G = inv.reshape(-1)[OF]
D = Counter()
for a, b, c in G:
    for x, y in ((a, b), (b, c), (c, a)): D[(x, y)] += 1
bad_open = sum(1 for (x, y) in D if (y, x) not in D)
bad_dup = sum(1 for k, v in D.items() if v > 1)
print("solid: %d tris | edges with no partner %d | edges used twice the same way %d" % (len(OF), bad_open, bad_dup))

# ---- write (positions only, float, glTF frame / model units: undo --scale)
sys.path.insert(0, "/home/claude/ng/scripts")
from pygltflib import GLTF2, Scene, Node, Mesh as GMesh, Primitive, Attributes, Accessor, BufferView, Buffer
W = (OV / SC).astype(np.float32); FF = OF.astype(np.uint32)
vb, fb = W.tobytes(), FF.tobytes()
g = GLTF2(scene=0, scenes=[Scene(nodes=[0])], nodes=[Node(mesh=0, name="col")],
          meshes=[GMesh(primitives=[Primitive(attributes=Attributes(POSITION=0), indices=1)])],
          accessors=[Accessor(bufferView=0, componentType=5126, count=len(W), type="VEC3", min=W.min(0).tolist(), max=W.max(0).tolist()),
                     Accessor(bufferView=1, componentType=5125, count=FF.size, type="SCALAR")],
          bufferViews=[BufferView(buffer=0, byteOffset=0, byteLength=len(vb), target=34962), BufferView(buffer=0, byteOffset=len(vb), byteLength=len(fb), target=34963)],
          buffers=[Buffer(byteLength=len(vb) + len(fb))])
g.set_binary_blob(vb + fb); g.save_binary(OUT)
print("wrote", OUT, json.dumps({"tris": int(len(OF)), "open": bad_open, "dup": bad_dup}))
