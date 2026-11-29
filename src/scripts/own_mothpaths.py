"""own_mothpaths.py (v9): circles for the RIDEABLE moths.  For a few height bands, search radius R and height y so that the moth's back
(a 6 x 6 m flat top, rider space 2.6 m above it) stays >= 1.2 m clear of EVERY solid all the way round, while passing within jumping
reach (2.5 - 6 m sideways, back no more than 1 m below / 3 m above the branch top) of as many branch tips as possible.
-> meshy/moth_rides.json  [[R, y, period_s, start_deg], ...]"""
import json, math, sys, numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, "/home/claude/ng/tmp"); from ic_lib import lvl
V3 = "/home/claude/ng/meshy/v3/"; C = json.load(open("/home/claude/ng/meshy/city.json"))
sys.path.insert(0, "/home/claude/ng/tmp"); from winding import tris
cache = {}; V, F = [], []
for it in C["items"]:
    col = it.get("col") or (it["f"] + "_col")
    try:
        if col not in cache: cache[col] = tris(V3 + col + ".glb")
    except Exception: continue
    M = np.eye(4)
    for t in it["t"]: M = M @ lvl(t)
    T = cache[col].reshape(-1, 3); W = (np.c_[T, np.ones(len(T))] @ M.T)[:, :3]
    r = np.hypot(W[:, 0], W[:, 2])
    if r.max() < 100: continue
    b = len(V); V.extend(W.tolist()); F.extend(np.arange(b, b + len(W)).reshape(-1, 3).tolist())
bvh = BVHTree.FromPolygons([Vector(p) for p in V], F)
print("solids out past 100 m:", len(F), "tris")
tips = []
for it in C["items"]:
    if it["f"] not in ("limb_long", "limb_long_c") or it.get("role") == "bough": continue
    M = np.eye(4)
    for t in it["t"]: M = M @ lvl(t)
    for u in (1.55, 1.7, 1.85):
        p = M @ np.array([-u, 0.05, 0, 1.0]); tips.append((len(tips) // 3, p[:3]))
def clear(R, y):
    for a in np.linspace(0, 2 * math.pi, 180, endpoint=False):
        c = Vector((R * math.cos(a), y, R * math.sin(a)))
        for dy in (-0.4, 0.6, 1.6, 2.6):
            for dx, dz in ((0, 0), (2.6, 0), (-2.6, 0), (0, 2.6), (0, -2.6)):
                q = c + Vector((dx, dy, dz)); loc, n, i, d = bvh.find_nearest(q, 1.2)
                if loc is not None: return False
    return True
def reach(R, y):
    got = set()
    for k, p in tips:
        rr = math.hypot(p[0], p[2]); side = rr - R; top = p[1] + 1.5     # (branch top ~1.5 m over its middle line out near the tip)
        if (2.5 <= abs(side) <= 6.0) and (-3.0 <= y - top <= 1.0): got.add(k)
    return got
cands = {}
ntips = len(tips) // 3
for k in range(ntips):
    pts = [p for kk, p in tips if kk == k]; rr = max(math.hypot(p[0], p[2]) for p in pts); top = max(p[1] for p in pts) + 1.5
    for R in np.arange(rr + 2.5, rr + 6.01, 0.75):
        for y in np.arange(top - 3.0, top + 1.01, 0.5):
            key = (round(float(R), 2), round(float(y), 2))
            if key in cands: continue
            g = reach(R, y)
            if g and clear(R, y): cands[key] = g
print("clear circles found:", len(cands))
chosen, covered = [], set()
for _ in range(5):
    best = max(cands.items(), key=lambda kv: (len(kv[1] - covered), -abs(kv[0][1] - 120)), default=None)
    if not best or not (best[1] - covered): break
    chosen.append(best[0]); covered |= best[1]; print("circle R %.1f y %.1f reaches branches %s" % (best[0][0], best[0][1], sorted(best[1])))
print("branches reachable from a moth: %d of %d" % (len(covered), ntips))
rides = []
for k, (R, y) in enumerate(chosen):
    for j in range(2):                     # two moths per circle, half a lap apart
        rides.append([R, y, round(2 * math.pi * R / 3.2), 180 * j + 37 * k])
json.dump(rides, open("/home/claude/ng/meshy/moth_rides.json", "w")); print("rides", rides)
