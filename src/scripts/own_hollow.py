"""OUR OWN INSIDE OF THE TRUNK: a smooth hollow wall (bark + glow veins) from below the Root Hall floor up to the crown floor,
the Root Hall floor (stone, glowing ring round the elevator shaft) and the crown bowl floor (stone, glowing rings).
1) measures the real bark from outside (rays at the cleaned Meshy trunk) so the wall always stays >= 3 m inside the bark,
2) the wall = the measured hollow, smoothed (no knobs, no steps), written to meshy/v3/own_hollow_profile.json - the decks,
   tunnels, bridges and the trunk clean-up all fit to THIS wall,
3) bark texture without stretching: the wall is split into height bands, each band has its own whole number of texture
   repeats round the trunk; a carved wooden ring beam sits on every band seam.
usage: bvenv/bin/python own_hollow.py profile   (step 1+2)  |  own_hollow.py build  (the models)"""
import bpy  # noqa
import sys, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
PROF = V3 + "own_hollow_profile.json"
NAZ = 96
AZ = (np.arange(NAZ) + 0.5) * 360.0 / NAZ
Y0, Y1, DYW = -2.0, CF, 2.0
YW = np.arange(Y0, Y1 + 0.01, DYW); YW[-1] = Y1

def gsmooth(G, sy, sa):
    """gaussian smoothing: rows (y, clamped ends) and columns (azimuth, wrapping)"""
    def k1(s):
        r = int(3 * s) + 1; x = np.arange(-r, r + 1); k = np.exp(-0.5 * (x / max(s, 1e-6)) ** 2); return k / k.sum(), r
    ky, ry = k1(sy); ka, ra = k1(sa)
    P = np.pad(G, ((ry, ry), (0, 0)), mode="edge"); G2 = sum(ky[i] * P[i:i + G.shape[0]] for i in range(len(ky)))
    G3 = sum(ka[i] * np.roll(G2, ra - i, axis=1) for i in range(len(ka)))
    return G3

def profile():
    from own_tunnel import BARK          # (the cleaned trunk's BVH)
    B = np.full((len(YW), NAZ), np.nan)
    for i, y in enumerate(YW):
        for j, a in enumerate(AZ):
            best = None
            for da in (-1.5, 0.0, 1.5):
                for dy in (-0.8, 0.8):
                    ar = math.radians(a + da); u = np.array([math.cos(ar), 0, math.sin(ar)])
                    o = u * 200 + [0, y + dy, 0]
                    loc, n, k, d = BARK.ray_cast(Vector(o), Vector(-u), 200.0)
                    if loc is not None:
                        r = float(np.hypot(loc[0], loc[2])); best = r if best is None else min(best, r)
            if best is not None: B[i, j] = best
    # where no bark was hit (e.g. under the crown floor's middle) fall back to the measured outer shell
    for i, y in enumerate(YW):
        for j, a in enumerate(AZ):
            if np.isnan(B[i, j]): B[i, j] = outer(a, y)
    Bmin = -gsmooth(-B, 0.0001, 0.0001)
    # min over a window (3 rows x 3 columns), so the wall stays inside the deepest bark groove nearby
    W3 = np.min([np.roll(np.pad(B, ((1, 1), (0, 0)), mode="edge")[1 + di:1 + di + len(YW)], dj, axis=1) for di in (-1, 0, 1) for dj in (-1, 0, 1)], axis=0)
    I = np.array([[inner(a, y) for a in AZ] for y in YW])
    W = gsmooth(I, 2.2, 2.0)                       # smooth (sigma ~4.4 m up, ~7.5 deg round)
    W = np.minimum(W, gsmooth(W3, 1.0, 1.0) - 3.0)  # >= 3 m of wood outside it, always
    W = np.maximum(W, 12.0)
    top = YW > CF - 6.0                             # the top closes under the crown floor's edge (60.5): the floor covers it
    W[top] = np.minimum(W[top], 58.0)
    W = gsmooth(W, 1.0, 1.0); W = np.minimum(W, W3 - 2.5)
    json.dump(dict(Y=YW.tolist(), AZ=AZ.tolist(), W=W.tolist(), B=B.tolist()), open(V3 + "own_hollow_profile_base.json", "w"))   # (knots() -> PROF)
    print("hollow wall: r %.1f - %.1f; bark %.1f - %.1f; thinnest wood %.1f m" % (W.min(), W.max(), B.min(), B.max(), (B - W).min()))

# ------------------------------------------------------------------ the models
BANDS = [(-2.0, 22.0), (22.0, 66.0), (66.0, 96.0), (96.0, 150.0), (150.0, 196.0), (196.0, CF)]
def build():
    P = json.load(open(PROF)); W = np.array(P["W"]); Y = np.array(P["Y"])
    def wall_at(a, y):
        fy = np.interp(y, Y, np.arange(len(Y))); i0 = int(min(math.floor(fy), len(Y) - 2)); ty = fy - i0
        fa = ((a % 360) - 180.0 / NAZ) / (360.0 / NAZ); j0 = int(math.floor(fa)) % NAZ; j1 = (j0 + 1) % NAZ; ta = fa - math.floor(fa)
        return float(W[i0, j0] * (1 - ty) * (1 - ta) + W[i0, j1] * (1 - ty) * ta + W[i0 + 1, j0] * ty * (1 - ta) + W[i0 + 1, j1] * ty * ta)
    vis = Geo(); sol = Geo()
    doors = [(az, yf, 6.0, 12.6) for az, yf in C["doors"]] + [(77.5, 0.0, 10.0, 18.6)]
    def in_door(a, y, r):
        for az, yf, hw, H in doors:
            lat = math.radians(angdiff(a, az)) * r
            if abs(lat) < hw - 0.6 and yf - 0.5 < y < yf + H - 0.6:
                h = y - yf; ar = H - hw
                if h < ar or math.hypot(lat, h - ar) < hw - 0.6: return True
        return False
    NA2 = 128                                      # columns round the wall (2.8 deg)
    for b0, b1 in BANDS:
        ys = np.concatenate([np.arange(b0, b1 - 0.5, 2.2), [b1]])
        A2 = np.linspace(0, 360, NA2 + 1)
        Pg = np.array([[polar(a, wall_at(a, y), y) for a in A2] for y in ys])
        circ = np.mean([2 * math.pi * wall_at(a, (b0 + b1) / 2) for a in A2[:-1:8]])
        rep = max(4, round(circ / 9.0))            # a whole number of 9 m tiles round the trunk: no seam, no stretch
        U = np.broadcast_to(arclen(Pg, 0)[:, :1] / 9.0 + b0 * 0.137, Pg.shape[:2])
        V = np.broadcast_to(np.linspace(0, rep, NA2 + 1)[None, :], Pg.shape[:2])
        UV = np.stack([np.array(U), np.array(V)], -1)
        # leave the doorways open (the tunnels line them): drop the quads that fall inside a doorway
        keep = np.array([[not in_door(A2[j] + 1.4, (ys[i] + ys[min(i + 1, len(ys) - 1)]) / 2, wall_at(A2[j], ys[i])) for j in range(NA2)] for i in range(len(ys) - 1)])
        Vv = Pg.reshape(-1, 3); m = NA2 + 1; F = []
        for i in range(len(ys) - 1):
            for j in range(NA2):
                if not keep[i, j]: continue
                a_, b_, c_, d_ = i * m + j, i * m + j + 1, (i + 1) * m + j, (i + 1) * m + j + 1
                F += [[a_, b_, c_], [b_, d_, c_]]
        F = np.array(F)
        N = vertex_normals(Vv, F)
        # normals must face the middle (inwards)
        if np.mean(np.einsum("ij,ij->i", N, -Vv * [1, 0, 1])) < 0: F = F[:, ::-1]; N = -N
        # v8: the glow veins use their own big 30 m tile on a second UV set (u up the wall, v round it, whole tiles round)
        rep2 = max(3, round(circ / 30.0))
        U1 = np.broadcast_to(Pg[:, :1, 1] / 30.0, Pg.shape[:2]); V1 = np.broadcast_to(np.linspace(0, rep2, NA2 + 1)[None, :], Pg.shape[:2])
        UV1 = np.stack([np.array(U1), np.array(V1)], -1)
        vis.add("bark_hollow", Vv, N, UV.reshape(-1, 2), F, UV1.reshape(-1, 2)); sol.add("x", Vv, N, UV.reshape(-1, 2), F)
        # the carved ring beam on the band's top seam (not at the very top: the crown floor covers that)
        if b1 < CF - 1:
            ring = np.array([polar(a, wall_at(a, b1) - 0.35, b1) for a in np.linspace(0, 360, 97)])
            sweep(vis, "wood", ring[::-1], rounded_rect(0.9, 1.3, 0.3, seg=1), tile=(4.0, 4.0))
            g_ring = np.array([polar(a, wall_at(a, b1) - 0.88, b1) for a in np.linspace(0, 360, 97)])
            strip = np.array([g_ring - [0, 0.12, 0], g_ring + [0, 0.12, 0]])
            L_ = arclen(strip, 1)[0]
            grid(vis, "glow_cyan", strip, np.stack(np.broadcast_arrays(L_[None, :] / 6.0, np.array([[0.0], [1.0]])), -1))
            p = vis.parts["glow_cyan"]
            if np.mean(np.einsum("ij,ij->i", p["N"][-1], -p["V"][-1] * [1, 0, 1])) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    # ------------------------------------------------ the Root Hall floor (y 0.4): stone, a glowing ring round the shaft
    fy = 0.4; HOLE = 3.6
    A3 = np.linspace(0, 360, 145)
    rings = [HOLE, HOLE + 0.7]
    rr = list(np.linspace(HOLE + 0.7, 1.0, 7)[:0])
    edge = np.array([wall_at(a, fy) + 0.6 for a in A3])          # tucked under the wall
    def annulus(mat, r_in, r_out, y, tile=4.0, rings_n=6, normal_up=True, g=None):
        g = g or vis
        R = np.array([[r_in[j] + (r_out[j] - r_in[j]) * t for j in range(len(A3))] for t in np.linspace(0, 1, rings_n)])
        P_ = np.array([[polar(A3[j], R[i, j], y) for j in range(len(A3))] for i in range(rings_n)])
        # planar UVs in short angular wedges would seam; world-planar UVs on a flat floor are exact (no stretching)
        UV_ = np.stack([P_[..., 0] / tile, P_[..., 2] / tile], -1)
        grid(g, mat, P_, UV_)
        p = g.parts[mat]
        if (np.mean(p["N"][-1][:, 1]) < 0) == normal_up: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    hole_in = np.full(len(A3), HOLE); ring_out = np.full(len(A3), HOLE + 0.6)
    annulus("glow_cyan", hole_in, ring_out, fy, tile=1.0, rings_n=2)
    annulus("stone", ring_out, np.full(len(A3), 14.0), fy, rings_n=4)
    annulus("glow_violet", np.full(len(A3), 14.0), np.full(len(A3), 14.35), fy, tile=1.0, rings_n=2)
    annulus("stone", np.full(len(A3), 14.35), edge, fy, rings_n=8)
    annulus("x", hole_in, edge, fy, rings_n=10, g=sol)
    annulus("stone", hole_in, edge, fy - 1.2, normal_up=False, rings_n=6)       # underside (seen from the shaft)
    # the shaft's rim: a short stone collar going down
    collar = np.array([[polar(a, HOLE, y) for a in A3] for y in (fy, 0.02)])      # v11c: stops at the ground (it lay on the island's shaft wall below)
    UVc = np.stack(np.broadcast_arrays(np.linspace(0, 6, len(A3))[None, :], np.array([[0.0], [0.3]])), -1)
    grid(vis, "stone", collar, UVc); p = vis.parts["stone"]
    if np.mean(np.einsum("ij,ij->i", p["N"][-1], -p["V"][-1] * [1, 0, 1])) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    grid(sol, "x", collar, UVc)
    # v11: the crown bowl floor moved to own_crown.py (it now has the lift shaft + the climb's hatch cut through it)
    if __import__('os').environ.get('CROWN_IN_HOLLOW') == '1':
        # ------------------------------------------------ the crown bowl floor (the Glyder Lodge stands on it): r 60.5, 1 m thick
        R_MEET = C["crown_gate"][2]
        cy_ = CF
        annulus("stone", np.full(len(A3), 0.0), np.full(len(A3), 20.0), cy_, rings_n=6)
        annulus("glow_violet", np.full(len(A3), 20.0), np.full(len(A3), 20.4), cy_, tile=1.0, rings_n=2)
        annulus("stone", np.full(len(A3), 20.4), np.full(len(A3), 56.0), cy_, rings_n=10)
        annulus("glow_cyan", np.full(len(A3), 56.0), np.full(len(A3), 56.6), cy_, tile=1.0, rings_n=2)
        annulus("stone", np.full(len(A3), 56.6), np.full(len(A3), R_MEET), cy_, rings_n=3)
        annulus("x", np.full(len(A3), 0.0), np.full(len(A3), R_MEET), cy_, rings_n=12, g=sol)
        annulus("wood_dk", np.full(len(A3), 0.0), np.full(len(A3), R_MEET), cy_ - 1.0, normal_up=False, rings_n=8)
        annulus("x", np.full(len(A3), 0.0), np.full(len(A3), R_MEET), cy_ - 1.0, normal_up=False, rings_n=8, g=sol)
        rim = np.array([[polar(a, R_MEET, y) for a in A3] for y in (cy_, cy_ - 1.0)])
        UVr = np.stack(np.broadcast_arrays(np.linspace(0, 2 * math.pi * R_MEET / 4, len(A3))[None, :], np.array([[0.0], [0.25]])), -1)
        grid(vis, "wood", rim, UVr); grid(sol, "x", rim, UVr)
        p = vis.parts["wood"]
        if np.mean(np.einsum("ij,ij->i", p["N"][-1], p["V"][-1] * [1, 0, 1])) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    # the stone floor's own UVs: one tile is 4 m; fix the "stone" annuli to concentric courses? (planar is exact - keep it)
    cm = ColMesh(); cm.add_geo(sol); V, F = cm.arrays()
    write_visual("own_hollow", vis); n = write_col("own_hollow", V, F)
    print("own_hollow visual", vis.count(), "tris; solid", n)

# ------------------------------------------------------------------ v8: KNOTS where a glide-route branch roots through the wall
def knots():
    """The route branches are solved for the jumps (city.py) and must not move; one of them roots 7 m into the hollow and
    showed as a floating shard.  The wall bulges smoothly round any route-branch root that reaches inside it, like a bark
    knot: wall = base wall - smooth bulge that covers every branch vertex by >= 0.6 m.  Reads own_hollow_profile_base.json
    (the measured wall from `profile`), writes own_hollow_profile.json.  Everything that fits to the wall follows it."""
    import pygltflib
    base = V3 + "own_hollow_profile_base.json"
    P = json.load(open(base)); W = np.array(P["W"]); Yg = np.array(P["Y"])
    g = pygltflib.GLTF2().load(V3 + "limb_long.glb"); blob = g.binary_blob(); vs = []
    for n in g.nodes:
        if n.mesh is None: continue
        for pr in g.meshes[n.mesh].primitives:
            a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            v = np.frombuffer(blob, np.float32, a.count * 3, (bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(float)
            vs.append(v * (n.scale or [1, 1, 1]) + (n.translation or [0, 0, 0]))
    LV = np.vstack(vs)
    def lvl(t):
        x, y, z, rx, ry, rz, sx, sy, sz = t
        def R(ang, ax):
            c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang)); M = np.eye(4)
            if ax == "x": M[1:3, 1:3] = [[c, -s_], [s_, c]]
            if ax == "y": M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s_, -s_, c
            if ax == "z": M[0:2, 0:2] = [[c, -s_], [s_, c]]
            return M
        T_ = np.eye(4); T_[:3, 3] = [x, y, z]; return T_ @ R(rx, "x") @ R(ry, "y") @ R(rz, "z") @ np.diag([sx, sy, sz, 1])
    need = np.zeros_like(W)
    for it in C["items"]:
        if it["f"] != "limb_long" or not str(it.get("role", "")).startswith("route"): continue
        M = np.eye(4)
        for t in it["t"]: M = M @ lvl(t)
        Wv = (np.c_[LV, np.ones(len(LV))] @ M.T)[:, :3]
        ok = (Wv[:, 1] > Yg[0]) & (Wv[:, 1] < CF - 0.3)
        Wv = Wv[ok]; r = np.hypot(Wv[:, 0], Wv[:, 2]); az = np.degrees(np.arctan2(Wv[:, 2], Wv[:, 0])) % 360
        i = np.clip(np.searchsorted(Yg, Wv[:, 1]) - 1, 0, len(Yg) - 2); j = np.floor((az - 180.0 / NAZ) / (360.0 / NAZ)).astype(int) % NAZ
        for di in (0, 1):
            for dj in (0, 1):
                ii, jj = i + di, (j + dj) % NAZ
                d = W[ii, jj] - r + 0.6
                np.maximum.at(need, (ii, jj), np.maximum(d, 0))
    if need.max() <= 0:
        json.dump(P, open(PROF, "w")); print("knots: none needed"); return
    # round it off: grow by one cell, blur, then scale so the smooth knot still covers every cell that needs it
    Gd = np.max([np.roll(np.pad(need, ((1, 1), (0, 0)), mode="edge")[1 + di:1 + di + len(Yg)], dj, axis=1) for di in (-1, 0, 1) for dj in (-1, 0, 1)], axis=0)
    K = gsmooth(Gd, 1.6, 1.6)
    m = need > 0
    K *= max(1.0, float((need[m] / np.maximum(K[m], 1e-6)).max()))
    K[K < 0.05] = 0
    W2 = np.maximum(W - K, 12.0)
    P["W"] = W2.tolist(); json.dump(P, open(PROF, "w"))
    nz = np.argwhere(K > 0.05)
    print("knots: %d cells, deepest %.1f m (needed %.1f), y %.0f-%.0f, az %.0f-%.0f" % (len(nz), K.max(), need.max(), Yg[nz[:, 0].min()], Yg[nz[:, 0].max()], AZ[nz[:, 1]].min(), AZ[nz[:, 1]].max()))

if __name__ == "__main__":
    if sys.argv[-1] == "profile": profile(); knots()
    elif sys.argv[-1] == "knots": knots()
    else: build()
