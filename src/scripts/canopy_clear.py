"""Keep every branch walkable under the leaves: any leaf cluster whose solid top comes within head height of a branch's
walking line is lifted just enough (written to meshy/canopy_lift.json, read by city.py; run city + make_mml after)."""
import bpy, sys, json, math, os
import numpy as np
sys.argv = ["x"]; sys.path.insert(0, "/home/claude/ng/scripts")
import sim
from mathutils.bvhtree import BVHTree
from mathutils import Vector
CITY = json.load(open("/home/claude/ng/meshy/city.json"))
LP = "/home/claude/ng/meshy/canopy_lift.json"
lift = json.load(open(LP)) if os.path.exists(LP) else {}
cv, cf = sim.mesh("canopy_cluster_col")
can = [it for it in CITY["items"] if it.get("tag") == "canopy"]
FIRST_FILLER = len(can) - 10                     # city.py: the last 10 clusters are the roof filler ring
trees = []
for k, it in enumerate(can):
    M = sim.chain(sum(it["t"], []))
    w = (M[:3, :3] @ cv.T).T + M[:3, 3]
    trees.append(BVHTree.FromPolygons([Vector(p) for p in w], cf.tolist(), epsilon=0.0))
LR = np.array(json.load(open("/home/claude/ng/meshy/v3/proxies.json"))["limb"])
need = {}
HEAD = 2.2
for fi, li, lv, ci, kk, mid in sim.D["L"]:
    name = sim.F[fi]
    if not name.startswith("limb_long"): continue
    M = sim.chain(lv)
    rows = LR[LR[:, 0] < -0.21] if name == "limb_long_c" else LR
    rows = rows[(rows[:, 0] < -0.30) & (rows[:, 0] > -1.80)]
    for x, cy, cz, h, w in rows:
        q = (M @ np.array([x, cy + h, cz, 1.0]))[:3]
        for k, t in enumerate(trees):
            loc, nrm, idx, d = t.ray_cast(Vector(q + [0, 0.05, 0]), Vector((0, 1, 0)), 60.0)
            if loc is None: continue
            # only the free-floating roof clusters (the filler ring) are lifted; the clusters that grow on a bough stay put
            if k < FIRST_FILLER: continue
            if d < HEAD + 1.7: need[k] = max(need.get(k, 0), HEAD + 1.7 - d + 0.2)
for k, v in need.items(): lift[str(k)] = round(lift.get(str(k), 0) + v, 2)
json.dump(lift, open(LP, "w"))
print("CANOPY lifts this pass:", {k: round(v, 1) for k, v in need.items()}, "| total lifted clusters:", len(lift))
