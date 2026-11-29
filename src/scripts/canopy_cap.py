"""Leaf clusters: a solid 'leaf top' that follows the leaves as seen from above (a smooth height field, 1.6 m thick), so
you land and walk on the leaves exactly where you see them, while the branches running underneath are never blocked."""
import sys, numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from proxies import load, write
N = 64; THICK_N = 1.6 / 40.0          # ~1.6 m at a typical 40 m cluster height (native y is scaled by ~0.66 * 60)
import bpy  # noqa (mathutils)
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from proxies import load_mesh
v, f = load_mesh("canopy_cluster")
bvh = BVHTree.FromPolygons([Vector(p) for p in v], [list(map(int, t)) for t in f], epsilon=0.0)
x0, z0 = v[:, 0].min(), v[:, 2].min(); x1, z1 = v[:, 0].max(), v[:, 2].max()
gx = np.linspace(x0, x1, N + 1); gz = np.linspace(z0, z1, N + 1)
# the exact top of the leaves at every grid node (a ray straight down), lifted a hair so feet rest ON the leaves
Vh = np.full((N + 1, N + 1), np.nan)
for i, x in enumerate(gx):
    for j, z in enumerate(gz):
        hx, hz = (x1 - x0) / N * 0.5, (z1 - z0) / N * 0.5
        hs = []
        for dx, dz in ((0, 0), (hx, 0), (-hx, 0), (0, hz), (0, -hz), (hx, hz), (-hx, -hz), (hx, -hz), (-hx, hz)):
            loc, nrm, idx, d = bvh.ray_cast(Vector((x + dx, 1.0, z + dz)), Vector((0, -1, 0)), 5.0)
            if loc is not None: hs.append(loc[1])
        if len(hs) >= 3: Vh[i, j] = 0.5 * (max(hs) + float(np.median(hs))) + 0.003
# a cell is solid when its corners are leaves; a missing corner borrows the cell's highest corner
fill = np.zeros((N, N), bool)
for i in range(N):
    for j in range(N):
        cs = [Vh[i, j], Vh[i + 1, j], Vh[i, j + 1], Vh[i + 1, j + 1]]
        fill[i, j] = sum(not np.isnan(q) for q in cs) >= 3
for i in range(N):
    for j in range(N):
        if fill[i, j]:
            cs = [(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)]; hm = np.nanmax([Vh[a, b] for a, b in cs])
            for a, b in cs:
                if np.isnan(Vh[a, b]): Vh[a, b] = hm
V = []; F = []; top = {}; bot = {}
def vid(i, j, t):
    d = top if t else bot
    if (i, j) not in d:
        d[(i, j)] = len(V); V.append([gx[i], Vh[i, j] if t else Vh[i, j] - THICK_N, gz[j]])
    return d[(i, j)]
for i in range(N):
    for j in range(N):
        if not fill[i, j]: continue
        a, b, c, d = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
        ta, tb, tc, td = [vid(*p, True) for p in (a, b, c, d)]
        ba, bb, bc, bd = [vid(*p, False) for p in (a, b, c, d)]
        F += [[ta, td, tc], [ta, tc, tb], [ba, bb, bc], [ba, bc, bd]]
        # skirt on edges with no neighbour
        for (p, q, ni, nj) in ((a, b, i, j - 1), (b, c, i + 1, j), (c, d, i, j + 1), (d, a, i - 1, j)):
            if 0 <= ni < N and 0 <= nj < N and fill[ni, nj]: continue
            tp, tq, bp, bq = vid(*p, True), vid(*q, True), vid(*p, False), vid(*q, False)
            F += [[tp, bp, bq], [tp, bq, tq]]
write("canopy_cluster", V, F)
print("leaf top cells", int(fill.sum()))
