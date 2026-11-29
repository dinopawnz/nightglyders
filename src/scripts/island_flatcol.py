"""the island's floor: ONE flat slab at y = 0 with the island's own outline (and the shaft hole) - nothing to sink into"""
import sys, math, numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from proxies import load, write, Mesh
v = load("ng_island_out")
top = v[np.abs(v[:, 1]) < 0.05]
r = np.hypot(top[:, 0], top[:, 2]); a = np.degrees(np.arctan2(top[:, 2], top[:, 0])) % 360
N = 360; R = np.zeros(N)
for j in range(N):
    sel = r[(a >= j) & (a < j + 1)]
    R[j] = sel.max() + 0.3 if len(sel) else np.nan
idx = np.arange(N); ok = ~np.isnan(R); R = np.interp(idx, idx[ok], R[ok], period=N)
R = np.array([np.max(np.take(R, range(j - 1, j + 2), mode="wrap")) for j in range(N)])
HOLE = 3.6; M = Mesh()
A = np.radians(np.arange(N) + 0.5)
for yy, flip in ((0.0, False), (-1.5, True)):
    inner = [[HOLE * math.cos(t), yy, HOLE * math.sin(t)] for t in A]; outer = [[R[j] * math.cos(t), yy, R[j] * math.sin(t)] for j, t in enumerate(A)]
    P = np.array([outer, inner]) if not flip else np.array([inner, outer])
    M.grid(P.transpose(1, 0, 2))
# the rim's side + the shaft's side
for rad in ("outer", "inner"):
    ring = [[(R[j] if rad == "outer" else HOLE) * math.cos(t), y, (R[j] if rad == "outer" else HOLE) * math.sin(t)] for y in (0.0, -1.5) for j, t in enumerate(A)]
    P = np.array(ring).reshape(2, N, 3)
    M.grid(P if rad == "outer" else P[::-1])
write("ng_island", M.V, M.F)
print("outline radius", round(R.min(), 1), "-", round(R.max(), 1))
