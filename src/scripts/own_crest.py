"""own_crest.py (v9): the branch's REAL walking line.
v8's route was solved along the middle of the branch's width - but this Meshy branch is lopsided: its crest wanders up to 13 m to
one side and grows a 7 m lobe, so the glide route ran along the branch's flank (you met walls, stood in the air, sank in).
Here the top surface of the branch's own solid (limb_long_col, which matches what you see) is probed on a grid of slices x sideways
spots; a spot is walkable if it is >= 2 m wide and fairly level across.  A smooth line is chosen through the walkable spots
(dynamic programming: little sideways shift, little climb between slices) and written as proxies.json "limb" rows
[x, cy, cz, h, w] (cy + h = the walking height, cz = the line, w = walkable half width) - everything in city.py follows it."""
import json, math, sys, numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, "/home/claude/ng/tmp"); from winding import tris
V3 = "/home/claude/ng/meshy/v3/"; SL, ST = 74.0, 86.0
T = tris(V3 + "limb_long_col.glb").reshape(-1, 3) * [SL, ST, ST]
bvh = BVHTree.FromPolygons([Vector(p) for p in T], np.arange(len(T)).reshape(-1, 3).tolist())
P = json.load(open(V3 + "proxies.json")); old = np.array(P["limb"]); K = len(old); X = old[:, 0]
zlo, zhi = T[:, 2].min(), T[:, 2].max(); Z = np.arange(zlo + 0.5, zhi - 0.5, 0.5)
def top(x, z):
    o = Vector((x, 200, z)); d = Vector((0, -1, 0))
    for _ in range(20):
        loc, n, i, dist = bvh.ray_cast(o, d)
        if loc is None: return np.nan
        if n.y > 0: return loc.y
        o = loc + d * 1e-3
    return np.nan
Y = np.array([[top(x * SL, z) for z in Z] for x in X])                      # walking height per slice x sideways spot (metres)
ok = np.zeros_like(Y, bool)
for i in range(K):
    for j in range(2, len(Z) - 2):
        w = Y[i, j - 2:j + 3]
        if np.isfinite(w).all() and np.abs(w - Y[i, j]).max() <= 0.7: ok[i, j] = True    # >= 2 m wide, gentle across
step = np.abs(np.diff(X)).mean() * SL
MAXZ, MAXY = int(2.0 / 0.5), math.tan(math.radians(38)) * step
INF = 1e18; cost = np.full(Y.shape, INF); back = np.full(Y.shape, -1); backi = np.full(Y.shape, -1)
i0 = next(i for i in range(K) if ok[i].any()); cost[i0][ok[i0]] = 0
for i in range(i0 + 1, K):
    for j in np.where(ok[i])[0]:
        best, bj, bi = INF, -1, -1
        for gap in (1, 2, 3):                       # may bridge up to two slices with no walkable spot
            ip = i - gap
            if ip < i0: break
            for jj in range(max(0, j - MAXZ * gap), min(len(Z), j + MAXZ * gap + 1)):
                if cost[ip, jj] >= INF: continue
                dy = abs(Y[i, j] - Y[ip, jj])
                if dy > MAXY * gap: continue
                c = cost[ip, jj] + abs(j - jj) * 0.5 + dy * 2.0 - 0.05 * Y[i, j] + (gap - 1) * 3.0
                if c < best: best, bj, bi = c, jj, ip
        cost[i, j], back[i, j], backi[i, j] = best, bj, bi
for i in []:
    reach_ = np.isfinite(cost[i]) & (cost[i] < INF)
    print("DIAG slice %2d x %.2f ok spots %3d reachable %3d  ok heights %s" % (i, X[i], ok[i].sum(), reach_.sum(), np.round(np.nanpercentile(np.where(ok[i], Y[i], np.nan), [0, 50, 100]), 1) if ok[i].any() else "-"))
last = max(i for i in range(K) if (cost[i] < INF).any())
end = int(np.argmin(cost[last])); pts = [(last, end)]
while backi[pts[-1]] >= 0: pts.append((int(backi[pts[-1]]), int(back[pts[-1]])))
pts = pts[::-1]; print("walking line runs from slice %d to %d (of %d)" % (pts[0][0], pts[-1][0], K))
I_ = np.array([p[0] for p in pts]); J_ = np.array([p[1] for p in pts])
line_z = np.interp(np.arange(K), I_, Z[J_]); line_y = np.interp(np.arange(K), I_, Y[I_, J_])
line = [int(np.argmin(np.abs(Z - z))) for z in line_z]
cz = line_z; yt = line_y
# walkable half-width round the line
w = np.array([0.5 * (1 + sum(1 for d in (1, -1) for s in range(1, 40) if 0 <= line[i] + d * s < len(Z) and ok[i, line[i] + d * s] and all(ok[i, line[i] + d * t] for t in range(1, s + 1)))) for i in range(K)])
def smooth(a, n=2):
    a = a.copy()
    for _ in range(n): a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
    return a
cz, yt = smooth(cz), smooth(yt, 1)
new = old.copy(); new[:, 2] = cz / ST; new[:, 1] = yt / ST - old[:, 3]; new[:, 4] = np.maximum(w, 1.0) / ST
P["limb_v8"] = P.get("limb_v8", old.tolist()); P["limb"] = new.tolist(); json.dump(P, open(V3 + "proxies.json", "w"))
for i in range(0, K, 6):
    print("slice x %.2f: line %+.1f m sideways (was %+.1f), walking height %.1f m (was %.1f), walkable half-width %.1f m" % (
        X[i], cz[i], old[i, 2] * ST, yt[i], (old[i, 1] + old[i, 3]) * ST, w[i]))
