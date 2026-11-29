"""own_rays.py (v9) - does the collider match what you see, the way OTHERSIDE feels it (front faces only)?
Blender python:  own_rays.py -- <visual.glb> <col.glb> [--step m] [--skip regex] [--scale sx,sy,sz]
Down rays on a grid: where the visual has a surface, the collider must stop you within 0.15 m of it (no sinking, no floating);
where there is NO visual surface, the collider must not stop you (no invisible floors).  Side rays at many heights likewise for walls.
Back faces of the collider are ignored (a ray that meets a back face carries on), exactly like the game."""
import sys, re, json, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
VIS, COL = argv[0], argv[1]; opt = {"--step": "0", "--skip": "^glow", "--scale": "1,1,1"}
i = 2
while i < len(argv): opt[argv[i]] = argv[i + 1]; i += 2
SC = np.array([float(v) for v in opt["--scale"].split(",")]); SKIP = re.compile(opt["--skip"], re.I)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def load(path, skip=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    V, F = [], []
    for ob in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        me = ob.data; M = ob.matrix_world; names = [(s.material.name if s.material else "") for s in ob.material_slots] or [""]
        me.calc_loop_triangles(); b = len(V)
        for v in me.vertices: w = M @ v.co; V.append((w.x * SC[0], w.z * SC[1], -w.y * SC[2]))
        for t in me.loop_triangles:
            if skip and skip.search(names[min(t.material_index, len(names) - 1)]): continue
            F.append([b + t.vertices[0], b + t.vertices[1], b + t.vertices[2]])
    return np.array(V), np.array(F)
Vv, Fv = load(VIS, SKIP); Vc, Fc = load(COL)
bv = BVHTree.FromPolygons([Vector(p) for p in Vv], Fv.tolist(), epsilon=0.0)
bc = BVHTree.FromPolygons([Vector(p) for p in Vc], Fc.tolist(), epsilon=0.0)
def first(bvh, o, d, two_sided):
    o = Vector(o); d = Vector(d); travelled = 0.0
    for _ in range(64):
        loc, n, idx, dist = bvh.ray_cast(o, d)
        if loc is None: return None
        travelled += dist
        if two_sided or n.dot(d) < 0: return travelled
        o = loc + d * 1e-4; travelled += 1e-4
    return None
# THE TEST: from the side you stand on (the side the visual faces), push in at points all over what you see.
rng = np.random.default_rng(7)
T = Vv[Fv]; nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(nrm, axis=1); ok = A > 1e-12
T, nrm, A = T[ok], nrm[ok] / A[ok][:, None], A[ok]
N = int(opt.get("--n", "4000")); pick = rng.choice(len(T), N, p=A / A.sum())
u = rng.random((N, 2)); flip = u.sum(1) > 1; u[flip] = 1 - u[flip]
P = T[pick, 0] + u[:, :1] * (T[pick, 1] - T[pick, 0]) + u[:, 1:] * (T[pick, 2] - T[pick, 0]); Nn = nrm[pick]
res = {"floors": [0, 0, 0, 0], "walls": [0, 0, 0, 0], "ceilings": [0, 0, 0, 0]}; worst = []
for p, n in zip(P, Nn):
    o = p + n * 0.6
    if first(bv, o, -n, True) is not None and first(bv, o, -n, True) < 0.55: continue      # something else of the visual covers this spot
    hc = first(bc, o, -n, False)
    k = "floors" if n[1] > 0.6 else "ceilings" if n[1] < -0.6 else "walls"; r = res[k]; r[0] += 1
    if hc is None or hc > 0.6 + 0.15: r[2] += 1; worst.append((k, "sink/through", np.round(p, 2).tolist(), None if hc is None else round(hc - 0.6, 2)))
    elif hc < 0.6 - 0.2: r[3] += 1; worst.append((k, "early", np.round(p, 2).tolist(), round(0.6 - hc, 2)))
    else: r[1] += 1
print("RAYS", json.dumps({k: "%d/%d ok, %d sink-or-through, %d stop-early" % (v[1], v[0], v[2], v[3]) for k, v in res.items() if v[0]}))
import collections
for k in ("sink/through", "early"):
    W = [w for w in worst if w[1] == k]
    if W:
        A_ = np.array([w[2] for w in W]); print("   %s: %d  y %s  r(from axis) %s" % (k, len(W), np.percentile(A_[:, 1], [5, 50, 95]).round(2).tolist(), np.percentile(np.hypot(A_[:, 0], A_[:, 2]), [5, 50, 95]).round(2).tolist()))
