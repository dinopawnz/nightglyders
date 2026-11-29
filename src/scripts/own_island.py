"""OUR OWN ISLAND + CAVE (replace ng_island_out / ng_island_in / ng_island_col, Meshy lily_floor and cave_wall):
 own_island: one flat mossy top at y = 0 (the old outline, the shaft hole r 3.6), glow-moss patches, a flagstone path from the
             front edge to the gate, a rounded rim rolling into a layered rock cliff that runs down to the cone's tip.
 own_cave:   the hollow inside the island: a flat cave floor at -110 (flagstone plaza round the shaft pit, moss out to the walls),
             strata rock walls with glowing crystal veins, a domed ceiling under the crust, the shaft's collar through the crust.
Both are measured from the old island (rays) so the size and outline stay, then rebuilt clean.  Solid = the same surfaces.
UVs: walls use planar projection per 22.5-degree sector (u = sideways, v = distance along the slope), floors world-planar.
usage: bvenv/bin/python own_island.py"""
import bpy  # noqa
import sys, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageFilter
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
import pygltflib
import own_trunk_clean as tc

def bvh(name):
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); blob = g.binary_blob(); Vs, Fs, o = [], [], 0
    for mi, M in tc.node_mats(g):
        for pr in g.meshes[mi].primitives:
            a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            v = np.frombuffer(blob, dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(np.float64)
            v = (M[:3, :3] @ v.T).T + M[:3, 3]
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            f = np.frombuffer(blob, dtype={5125: np.uint32, 5123: np.uint16}[ia.componentType], count=ia.count, offset=(ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3)
            Vs.append(v); Fs.append(f.astype(np.int64) + o); o += len(v)
    V = np.concatenate(Vs); F = np.concatenate(Fs)
    return BVHTree.FromPolygons([Vector(p) for p in V], F.tolist(), epsilon=0.0), V
OUT, VOUT = bvh("ng_island_out")
INN, VIN = bvh("ng_island_in")
NAZ = 256; AZ = (np.arange(NAZ) + 0.5) * 360 / NAZ
HOLE = 3.6; CAVE_FLOOR = -110.0; CEIL_TOP = -12.0
rng = np.random.default_rng(17)

def gsm(G, sy, sa, wrap_rows=False):
    def k1(s):
        r = int(3 * s) + 1; x = np.arange(-r, r + 1); k = np.exp(-0.5 * (x / max(s, 1e-6)) ** 2); return k / k.sum(), r
    ky, ry = k1(sy); ka, ra = k1(sa)
    P = np.pad(G, ((ry, ry), (0, 0)), mode="edge"); G2 = sum(ky[i] * P[i:i + G.shape[0]] for i in range(len(ky)))
    return sum(ka[i] * np.roll(G2, ra - i, axis=1) for i in range(len(ka)))
def ray_r(tree, y, az, inward=True, start=440.0):
    a = math.radians(az); u = np.array([math.cos(a), 0, math.sin(a)])
    if inward: o = u * start + [0, y, 0]; d = -u
    else: o = u * 4.0 + [0, y, 0]; d = u
    loc, n, i, dd = tree.ray_cast(Vector(o), Vector(d), start)
    return None if loc is None else float(np.hypot(loc[0], loc[2]))

# ------------------------------------------------------------------ measure the old island
top = VOUT[np.abs(VOUT[:, 1]) < 0.05]; rt = np.hypot(top[:, 0], top[:, 2]); at = np.degrees(np.arctan2(top[:, 2], top[:, 0])) % 360
R_TOP = np.zeros(NAZ)
for j in range(NAZ):
    sel = rt[(at >= j * 360 / NAZ) & (at < (j + 1) * 360 / NAZ)]
    R_TOP[j] = sel.max() + 0.3 if len(sel) else np.nan
ok = ~np.isnan(R_TOP); idx = np.arange(NAZ); R_TOP = np.interp(idx, idx[ok], R_TOP[ok], period=NAZ)
R_TOP = gsm(R_TOP[None, :], 0.001, 2.0)[0]
YE = np.concatenate([np.arange(-4.0, -270.0, -4.0), [-274.0]])
E = np.full((len(YE), NAZ), np.nan)
for i, y in enumerate(YE):
    for j, a in enumerate(AZ):
        r = ray_r(OUT, y, a)
        if r is not None: E[i, j] = r
for i in range(len(YE)):                       # fill misses from the row's median
    row = E[i]; m = np.isnan(row)
    if m.all(): E[i] = E[i - 1] * 0.7 if i else R_TOP
    elif m.any(): row[m] = np.nanmedian(row)
E = gsm(E, 1.0, 2.0)
E = np.minimum(E, R_TOP[None, :] + 2.0)        # the cliff never sticks out past the rim
YC = np.arange(CAVE_FLOOR, -15.9, 4.0)
CI = np.full((len(YC), NAZ), np.nan)
for i, y in enumerate(YC):
    for j, a in enumerate(AZ):
        r = ray_r(INN, y, a, inward=False)
        if r is not None: CI[i, j] = r
for i in range(len(YC)):
    row = CI[i]; m = np.isnan(row)
    if m.all(): CI[i] = 200.0
    elif m.any(): row[m] = np.nanmedian(row)
CI = gsm(CI, 1.5, 4.0)
def E_at(y, a_idx):
    return np.interp(-y, -YE, E[:, a_idx])
for i, y in enumerate(YC):                     # keep >= 9 m of rock between the cave and the outside
    CI[i] = np.minimum(CI[i], [E_at(y, j) - 9.0 for j in range(NAZ)])
print("island rim r %.0f-%.0f; cliff to y %.0f; cave walls r %.0f-%.0f" % (R_TOP.min(), R_TOP.max(), YE[-1], CI.min(), CI.max()))

# ------------------------------------------------------------------ rock relief: strata ledges + lumps (radial displacement)
LAYERS = np.cumsum(rng.uniform(5, 13, size=60)); LAYERS = np.concatenate([[0], LAYERS])
def strata(y, a):
    """outward bulge at each layer's top lip -> horizontal ledges; plus lumps that vary round the island"""
    d = -y; k = np.searchsorted(LAYERS, d) - 1; k = np.clip(k, 0, len(LAYERS) - 2)
    f = (d - LAYERS[k]) / (LAYERS[k + 1] - LAYERS[k])
    lip = np.exp(-(f / 0.18) ** 2) * 1.6 - 0.5 * f
    lump = 1.4 * np.sin(np.radians(a) * 7 + d * 0.05 + k) * np.sin(np.radians(a) * 3.0 - d * 0.021) + 0.8 * np.sin(np.radians(a) * 23 + k * 1.7)
    return lip + lump * 0.6

def sector_uv(P, tile, vtile):
    """walls: planar per 22.5-degree sector (no stretching on a curved wall) + v along the slope"""
    az = (np.degrees(np.arctan2(P[..., 2], P[..., 0])) % 360)
    sec = np.floor(az / 22.5) * 22.5 + 11.25
    tx, tz = -np.sin(np.radians(sec)), np.cos(np.radians(sec))
    u = (P[..., 0] * tx + P[..., 2] * tz) / tile
    v = arclen(P, 0) / vtile
    return np.stack([u, v], -1), sec

def wall_grid(geo, mat, P, tile=12.0, vtile=12.0, inward=False, sol=None, uv1_tile=None):
    """a surface of revolution P[rows][cols] (closed round), split into 16 sectors so each has its own planar UVs.
    uv1_tile (v8): a 2nd, seamless cylindrical UV set for the big glow-vein map: a whole number of tiles round, slope distance down"""
    n, m = P.shape[:2]                     # m columns over 360 deg (no repeated column)
    per = m // 16
    if uv1_tile:
        rep1 = max(3, round(2 * math.pi * float(np.mean(np.hypot(P[n // 4:3 * n // 4, :, 0], P[n // 4:3 * n // 4, :, 2]))) / uv1_tile))
    for s in range(16):
        cols = [(s * per + c) % m for c in range(per + 1)]
        Q = P[:, cols]
        UV, _ = sector_uv(Q, tile, vtile)
        sec = s * 22.5 + 11.25; tx, tz = -math.sin(math.radians(sec)), math.cos(math.radians(sec))
        UV[..., 0] = (Q[..., 0] * tx + Q[..., 2] * tz) / tile
        UV1 = None
        if uv1_tile:
            a1 = np.unwrap(np.arctan2(Q[..., 2], Q[..., 0]), axis=1)
            a1 += 2 * math.pi * np.round((math.radians(s * 22.5) - a1[:, :1]) / (2 * math.pi))   # each sector starts at its own angle: 0 .. 2 pi round
            UV1 = np.stack([a1 / (2 * math.pi) * rep1, UV[..., 1] * vtile / uv1_tile], -1)
        grid(geo, mat, Q, UV, UV1=UV1)
        p = geo.parts[mat]; d = p["V"][-1] * [1, 0, 1]
        out = np.mean(np.einsum("ij,ij->i", p["N"][-1], d)) > 0
        if out == inward: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
        if sol is not None: grid(sol, "x", Q, UV)
    # smooth the normals across the sector seams (same positions): average per position
    p = geo.parts[mat]; k = 16
    Vs = np.concatenate(p["V"][-k:]); Ns = np.concatenate(p["N"][-k:])
    key = np.round(Vs, 3); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1)
    acc = np.zeros((inv.max() + 1, 3)); np.add.at(acc, inv, Ns); acc /= np.linalg.norm(acc, axis=1, keepdims=True) + 1e-12
    Ns = acc[inv]; o = 0
    for q in range(len(p["N"]) - k, len(p["N"])):
        L = len(p["N"][q]); p["N"][q] = Ns[o:o + L]; o += L

# ------------------------------------------------------------------ the island-wide glow-moss mask (2nd UV set: 800 m square)
def glow_mask():
    n = 1024; S = 800.0
    yy, xx = np.mgrid[0:n, 0:n]; X = (xx + 0.5) / n * S - S / 2; Z = (yy + 0.5) / n * S - S / 2
    r = np.hypot(X, Z); M = np.zeros((n, n)); C = np.zeros((n, n, 3))
    for k in range(70):
        a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(150, 345); cx, cz = rr * math.cos(a), rr * math.sin(a)
        if abs(cx) < 24 and cz > 60: continue                          # keep the lantern path clear
        s = rng.uniform(6, 22)
        blob = np.exp(-(((X - cx) / s) ** 2 + ((Z - cz) / (s * rng.uniform(0.5, 1.2))) ** 2))
        colr = np.array([0.25, 0.85, 1.0]) if rng.random() < 0.65 else np.array([0.65, 0.4, 1.0])
        M = np.maximum(M, blob); C += blob[..., None] * colr
    C = C / np.maximum(C.max(-1, keepdims=True), 1e-6) * M[..., None]
    # a soft glowing ring round the tree's foot
    ring = np.exp(-((r - 128) / 3.0) ** 2) * 0.55
    C = np.maximum(C, ring[..., None] * np.array([0.3, 0.9, 1.0]))
    spk = (np.random.default_rng(5).random((n, n)) > 0.9993).astype(float)
    spk = np.array(Image.fromarray((spk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))) / 255.0 * 3
    C = np.clip(C * 0.55 + spk[..., None] * np.array([0.5, 0.95, 1.0]) * (r > 140)[..., None], 0, 1)
    Image.fromarray((C * 255).astype(np.uint8)).save(TEX + "own_isl_glow.jpg", "JPEG", quality=90)
MATS["moss_top"] = dict(base="own_moss_c", normal="own_moss_n", emis="own_isl_glow", emis_uv=1, tint=(1, 1, 1), glow=(1, 1, 1), strength=1.6, rough=0.95, ns=0.8)
MATS["cavefloor"] = dict(base="own_moss_c", normal="own_moss_n", emis="own_moss_e", tint=(0.75, 0.75, 0.9), glow=(1, 1, 1), strength=1.5, rough=0.95, ns=0.8)

def island():
    vis = Geo(); sol = Geo()
    A3 = np.linspace(0, 360, NAZ + 1)
    Rt = np.concatenate([R_TOP, R_TOP[:1]])
    # ---- the flat top: rings from the shaft hole out to the rim, a stone path cut in (path strip is its own piece, 5 cm proud)
    fr = [0.0, 0.004, 0.015, 0.04, 0.1, 0.2, 0.33, 0.5, 0.66, 0.8, 0.9, 0.96, 1.0]
    rin = HOLE; P = np.array([[polar(a, rin + (Rt[j] - 4.0 - rin) * f, 0.0) for j, a in enumerate(A3)] for f in fr])
    UV = np.stack([P[..., 0] / 6.0, P[..., 2] / 6.0], -1); UV1 = np.stack([P[..., 0] / 800 + 0.5, P[..., 2] / 800 + 0.5], -1)
    grid(vis, "moss_top", P, UV, UV1=UV1); p = vis.parts["moss_top"]
    if p["N"][-1][:, 1].mean() < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    grid(sol, "x", P, UV)
    # ---- the rim rolls down into the cliff, then the layered cliff + underside to the tip
    rows = []
    rim = [(-4.0, 0.0), (-2.2, -0.25), (-1.0, -0.8), (-0.3, -1.7), (0.0, -2.8)]
    for dr, y in rim: rows.append([polar(a, Rt[j] + dr, y) for j, a in enumerate(A3[:-1])])
    for i, y in enumerate(YE):
        if y > -5: continue
        rr = E[i] + np.array([strata(y, a) for a in AZ[:]]) * min(1.0, (-y - 4) / 10)
        rr = np.minimum(rr, R_TOP + 0.5)
        rows.append([polar(a, max(rr[j], 2.0), y) for j, a in enumerate(AZ)])
    tip = np.array([0.0, YE[-1] - 10.0, 0.0])
    P = np.array(rows)
    wall_grid(vis, "rock_v", P, tile=14.0, vtile=14.0, inward=False, sol=sol, uv1_tile=120.0)
    # the very tip: a cone cap
    ring = P[-1]; Vc = np.concatenate([ring, [tip]]); k = len(ring)
    Fc = np.array([[j, (j + 1) % k, k] for j in range(k)])
    if np.dot(np.cross(Vc[Fc[0, 1]] - Vc[Fc[0, 0]], Vc[Fc[0, 2]] - Vc[Fc[0, 0]]), [0, -1, 0]) < 0: Fc = Fc[:, ::-1]
    vis.add("rock", Vc, vertex_normals(Vc, Fc), np.stack([Vc[:, 0] / 14, Vc[:, 2] / 14], 1), Fc); sol.add("x", Vc, vertex_normals(Vc, Fc), np.zeros((len(Vc), 2)), Fc)
    # ---- the flagstone path from the island's front edge to the front gate (5 cm proud of the moss, bevelled)
    gate = polar(77.5, 76.0, 0.0)
    z_edge = float(np.interp(90.0, A3, Rt)) - 3.0
    ctrl = [np.array([0.0, 0.0, z_edge]), np.array([0.0, 0.0, 200.0]), np.array([0.0, 0.0, 120.0]), np.array([gate[0] * 0.6, 0, 95.0]), np.array([gate[0], 0, gate[2]])]
    pts = []
    for k in range(len(ctrl) - 1):
        for f in np.linspace(0, 1, 12, endpoint=False): pts.append(ctrl[k] * (1 - f) + ctrl[k + 1] * f)
    pts.append(ctrl[-1]); pts = np.array(pts)
    for _ in range(6): pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
    hw = 4.5; T_, S_, U_ = frames(pts)
    prof = [(-hw - 0.25, -0.12), (-hw, 0.08), (hw, 0.08), (hw + 0.25, -0.12)]
    Pp = np.array([[q + S_[i] * s_ + [0, y_, 0] for s_, y_ in prof] for i, q in enumerate(pts)])
    UVp = np.stack([np.einsum("ijk,ik->ij", Pp, T_) * 0 + arclen(Pp, 0) / 4.0, np.einsum("ijk,ik->ij", Pp, S_) / 4.0], -1)
    grid(vis, "stone", Pp, UVp); p = vis.parts["stone"]
    if p["N"][-1][:, 1].mean() < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    grid(sol, "x", Pp[:, 1:3], UVp[:, 1:3])
    # ---- the shaft through the crust (lined, a glowing ring at the top)
    collar = np.array([[polar(a, HOLE, y) for a in np.linspace(0, 360, 49)] for y in np.linspace(0.0, CEIL_TOP, 5)])
    UVc = np.stack(np.broadcast_arrays(np.linspace(0, 4, 49)[None, :], arclen(collar, 0)[:, :1] / 4.0), -1)
    grid(vis, "rock_nv", collar, UVc); p = vis.parts["rock_nv"]
    if np.mean(np.einsum("ij,ij->i", p["N"][-1], -p["V"][-1] * [1, 0, 1])) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    grid(sol, "x", collar, UVc)
    cm = ColMesh(); cm.add_geo(sol); V, F = cm.arrays()
    write_visual("own_island", vis); n = write_col("own_island", V, F)
    print("own_island visual", vis.count(), "tris; solid", n)

def cave():
    vis = Geo(); sol = Geo()
    A3 = np.linspace(0, 360, NAZ + 1)
    # ---- walls: from just under the floor up to the ceiling's edge, strata + crystal veins
    rows = []
    for i, y in enumerate(YC):
        rr = CI[i] - np.array([strata(y, a) for a in AZ]) * 0.8
        rows.append([polar(a, rr[j], y) for j, a in enumerate(AZ)])
    # the floor is at -110: the wall starts 1.5 m below it (tucked under the floor's edge)
    rows.insert(0, [polar(a, CI[0][j] + 1.0, CAVE_FLOOR - 1.5) for j, a in enumerate(AZ)])
    # the dome: from the wall's top curving in to the ceiling under the crust
    ytop = YC[-1]; r_top = CI[-1]
    for f in (0.15, 0.32, 0.5, 0.66, 0.8, 0.9, 0.96):
        y = ytop + (CEIL_TOP - ytop) * math.sin(f * math.pi / 2) ** 0.7
        rows.append([polar(a, max(r_top[j] * (1 - f ** 1.6), 6.0), y) for j, a in enumerate(AZ)])
    R = rows
    P = np.array(R)
    wall_grid(vis, "rock_v", P, tile=12.0, vtile=12.0, inward=True, sol=sol, uv1_tile=120.0)
    # the ceiling's middle: flat rings in to the shaft collar
    inner_r = np.linalg.norm(P[-1][:, [0, 2]], axis=1); cy = P[-1][:, 1]
    C2 = np.array([[polar(a, HOLE + (inner_r[j] - HOLE) * f, CEIL_TOP + (cy[j] - CEIL_TOP) * f) for j, a in enumerate(AZ)] + [polar(AZ[0], HOLE + (inner_r[0] - HOLE) * f, CEIL_TOP + (cy[0] - CEIL_TOP) * f)] for f in np.linspace(0, 1, 6)])
    grid(vis, "rock_nv", C2, np.stack([C2[..., 0] / 12, C2[..., 2] / 12], -1)); p = vis.parts["rock_nv"]
    if p["N"][-1][:, 1].mean() > 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    grid(sol, "x", C2, np.zeros(C2.shape[:2] + (2,)))
    # ---- the floor at -110: a flagstone plaza round the shaft pit (glow ring), moss out to the walls
    Rw = np.concatenate([CI[0] + 1.2, CI[0][:1] + 1.2])
    def ann(mat, r0, r1, y, n=3, tile=5.0, up=True, g=None, glow=False):
        g = g or vis
        P_ = np.array([[polar(a, (r0[j] if hasattr(r0, "__len__") else r0) + ((r1[j] if hasattr(r1, "__len__") else r1) - (r0[j] if hasattr(r0, "__len__") else r0)) * f, y) for j, a in enumerate(A3)] for f in np.linspace(0, 1, n)])
        UV_ = np.stack([P_[..., 0] / tile, P_[..., 2] / tile], -1) if not glow else np.stack(np.broadcast_arrays(np.linspace(0, 40, len(A3))[None, :], np.linspace(0, 1, n)[:, None]), -1)
        grid(g, mat, P_, UV_); p = g.parts[mat]
        if (p["N"][-1][:, 1].mean() < 0) == up: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    y = CAVE_FLOOR
    ann("glow_cyan", HOLE, HOLE + 0.6, y, n=2, glow=True)
    ann("stone", HOLE + 0.6, 30.0, y, n=5, tile=4.0)
    ann("glow_violet", 30.0, 30.5, y, n=2, glow=True)
    ann("stone", 30.5, 46.0, y, n=3, tile=4.0)
    ann("cavefloor", 46.0, Rw, y, n=9, tile=7.0)
    ann("x", HOLE, Rw, y, n=10, g=sol)
    # the shaft pit under the pod (the pod's woven bottom hangs into it): lined, with a floor 3 m down
    pit = np.array([[polar(a, HOLE, yy) for a in np.linspace(0, 360, 49)] for yy in (y, y - 3.0)])
    grid(vis, "stone", pit, np.stack(np.broadcast_arrays(np.linspace(0, 6, 49)[None, :], np.array([[0.0], [0.75]])), -1)); p = vis.parts["stone"]
    if np.mean(np.einsum("ij,ij->i", p["N"][-1], -p["V"][-1] * [1, 0, 1])) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    grid(sol, "x", pit, np.zeros(pit.shape[:2] + (2,)))
    ann("stone", 0.0, HOLE, y - 3.0, n=2, tile=4.0); ann("x", 0.0, HOLE, y - 3.0, n=2, g=sol)
    cm = ColMesh(); cm.add_geo(sol); V, F = cm.arrays()
    write_visual("own_cave", vis); n = write_col("own_cave", V, F)
    print("own_cave visual", vis.count(), "tris; solid", n)

def hgrid():
    """the island's top-height grid (flora / lantern / critter placement): flat 0 inside the outline"""
    S = 8; Rg = 440; out = {"s": S, "r": Rg, "h": []}
    for i in range(-Rg, Rg + 1, S):
        row = []
        for j in range(-Rg, Rg + 1, S):
            r = math.hypot(i, j); a = math.degrees(math.atan2(j, i)) % 360
            row.append(0.0 if r < np.interp(a, AZ, R_TOP, period=360) - 4.0 else None)
        out["h"].append(row)
    json.dump(out, open(ROOT + "meshy/hgrid.json", "w"))

if __name__ == "__main__":
    glow_mask(); island(); cave(); hgrid()
