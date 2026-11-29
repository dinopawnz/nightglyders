"""own_ramps.py (v9): BOARDING RAMPS for the three glide-route up-branches.
With solids that finally match the branches you SEE, the walk up each route branch has a dip and then an 8-10 m hump (the
Meshy branch's real shape; v8's invisible tube smoothed it over, which is why you stood in the air / inside the branch).
Each ramp is a plank walkway (planks, side beams, a cyan glow strip each side) laid along the branch's walking line: from where the
branch's back is level with the deck, over the dip, up onto the back of the hump - never below the bark, never steeper than 33 deg.
-> meshy/v3/own_ramp1..3.glb (world space) ; solids by own_solid.py ; placements in city.json "ramps" """
import sys, json, math, numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, "/home/claude/ng/scripts"); sys.path.insert(0, "/home/claude/ng/tmp")
from own_lib import Geo, grid, write_visual, V3
from ic_lib import lvl; from winding import tris
C = json.load(open("/home/claude/ng/meshy/city.json"))
col = tris(V3 + "limb_long_col.glb").reshape(-1, 3)
HW, TH, MAXS = 1.6, 0.35, math.tan(math.radians(33))
names = []
for k, r in enumerate(C["route"]):
    it = [it for it in C["items"] if it["f"] == "limb_long" and it.get("role") == "route%d" % (2 * k)][0]
    M = np.eye(4)
    for t in it["t"]: M = M @ lvl(t)
    W = (np.c_[col, np.ones(len(col))] @ M.T)[:, :3]
    bvh = BVHTree.FromPolygons([Vector(p) for p in W], np.arange(len(W)).reshape(-1, 3).tolist())
    P = np.array(r["path_up"])[:26]
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1))]
    S = np.arange(0, seg[-1], 0.5); X = np.interp(S, seg, P[:, 0]); Z = np.interp(S, seg, P[:, 2])
    def top(x, z):
        loc, n, i, d = bvh.ray_cast(Vector((x, 600, z)), Vector((0, -1, 0)))
        return None if loc is None else loc.y
    T = [top(x, z) for x, z in zip(X, Z)]
    deck = C["decks"][k]
    a = next(i for i, t in enumerate(T) if t is not None and t >= deck - 0.3)                       # back level with the deck
    gap = next(i for i in range(a, len(T)) if T[i] is None)
    after = next(i for i in range(gap, len(T)) if T[i] is not None)
    b = min(len(T) - 1, after + 4)                                                                   # onto the hump's back
    # height: a straight climb from a to b, raised wherever the bark is higher, then eased so no step is steeper than MAXS
    h = np.interp(S[a:b + 1], [S[a], S[b]], [T[a] + 0.05, T[b] + 0.05])
    for i in range(a, b + 1):
        if T[i] is not None: h[i - a] = max(h[i - a], T[i] + 0.05)
    for _ in range(200):                                                                            # never steeper than 33 deg
        d = np.diff(h); bad = d > MAXS * 0.5
        if not bad.any(): break
        for j in np.where(bad)[0]: h[j] = max(h[j], h[j + 1] - MAXS * 0.5)
    # extend the start back until it meets the bark/deck height again
    while a > 0 and h[0] - MAXS * 0.5 > (T[a - 1] if T[a - 1] is not None else deck) + 0.05:
        a -= 1; h = np.r_[h[0] - MAXS * 0.5, h]
    xs, zs = X[a:b + 1], Z[a:b + 1]
    dirs = np.gradient(np.c_[xs, zs], axis=0); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; side = np.c_[-dirs[:, 1], dirs[:, 0]]
    def row(off, dy): return np.c_[xs + side[:, 0] * off, h + dy, zs + side[:, 1] * off]
    g = Geo()
    L = S[a:b + 1] - S[a]
    # top planks (flat across), side beams, underside, the glow strips
    P_top = np.array([row(-HW + 0.18, 0), row(HW - 0.18, 0)]); grid(g, "plank", P_top, np.stack([np.array([np.full(len(L), -HW), np.full(len(L), HW)]) / 1.2, np.array([L, L]) / 1.2], -1).transpose(0, 1, 2), flip=True)
    for sgn in (-1, 1):
        Pb = np.array([row(sgn * (HW - 0.18), 0), row(sgn * HW, 0.12), row(sgn * HW, -TH), row(sgn * (HW - 0.25), -TH - 0.1)])
        grid(g, "wood_dk", Pb if sgn > 0 else Pb, np.stack(np.broadcast_arrays(np.array([0, 0.1, 0.4, 0.5])[:, None], (L / 2.0)[None, :]), -1), flip=(sgn < 0))
        Pg = np.array([row(sgn * (HW - 0.02), 0.125), row(sgn * (HW - 0.02), 0.155)])
        grid(g, "glow_cyan", Pg, np.stack(np.broadcast_arrays(np.array([0, 1])[:, None], (L / 3.0)[None, :]), -1), flip=(sgn > 0))
    P_bot = np.array([row(HW - 0.25, -TH - 0.1), row(-HW + 0.25, -TH - 0.1)]); grid(g, "wood_dk", P_bot, np.stack([np.array([np.full(len(L), 0), np.full(len(L), 1)]), np.array([L, L]) / 2], -1), flip=True)
    # every face points AWAY from the ramp's middle line (up on top, down underneath, out at the sides)
    CL = np.c_[xs, h - TH / 2, zs]
    for m in list(g.parts):
        p = g.parts[m]
        if not p["V"]: continue
        Vv = np.concatenate(p["V"]); Fv = np.concatenate(p["F"]).copy()
        n = np.cross(Vv[Fv[:, 1]] - Vv[Fv[:, 0]], Vv[Fv[:, 2]] - Vv[Fv[:, 0]]); c = Vv[Fv].mean(1)
        near = CL[np.argmin(((c[:, None, :] - CL[None, :, :]) ** 2).sum(-1), axis=1)]
        flip = ((c - near) * n).sum(1) < 0; Fv[flip] = Fv[flip][:, ::-1]
        n = np.cross(Vv[Fv[:, 1]] - Vv[Fv[:, 0]], Vv[Fv[:, 2]] - Vv[Fv[:, 0]]); N = np.zeros_like(Vv)
        for kk in range(3): np.add.at(N, Fv[:, kk], n)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        p["V"] = [Vv]; p["F"] = [Fv]; p["N"] = [N]; p["UV"] = [np.concatenate(p["UV"])]; p["UV1"] = [np.concatenate(p["UV1"])]
    name = "own_ramp%d" % (k + 1); write_visual(name, g); names.append(name)
    print("%s: %.0f m long, climbs %.1f m (deck %.1f -> %.1f), steepest %.0f deg, rests on the bark at both ends" % (
        name, L[-1], h[-1] - h[0], h[0], h[-1], math.degrees(math.atan(np.max(np.diff(h)) / 0.5))))
C["ramps"] = names; json.dump(C, open("/home/claude/ng/meshy/city.json", "w"))
