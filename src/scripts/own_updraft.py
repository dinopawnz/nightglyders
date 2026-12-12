"""v11 THE UPDRAFT - into the cave without the lift (owner: "there needs to be a way to arrive to the cave in the basement without
requiring an elevator").  A mossy sinkhole in the island in front of the tree (left of the lantern path): jump in and glyde down,
or ride the great moth that rises and sinks through it.  Below the crust it hangs a CATCH RING (a glowing fungus ring round the
shaft at -80) where gliders land and the moth stops, then the moth flies on under the chandeliers to a landing that joins the
Roost Rush arena's front lily pad.  And back up the same way.
 - cuts a clean round hole in own_island (top) and own_cave (ceiling): the triangles that touch the hole are removed and the gap is
   re-filled with a triangulated ring that keeps the surface's own height, normals and UVs (interpolated);
 - own_sinkhole: the shaft lining, a rolled mossy lip with roots and a glow ring, hanging roots, the catch ring, the arena landing;
   solid = closed prisms.  usage: python3 own_updraft.py"""
import sys, math, json
import numpy as np, pygltflib
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
from own_poly import *
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
HX, HZ, HR = -28.0, 165.0, 6.6            # the sinkhole
CATCH_Y = -80.0
ARENA = C["arena"]; CFA = ARENA["cf"]
LAND_C = np.array([-4.6, CFA - 0.14, 83.6]); LAND_R = 5.2
rng = np.random.default_rng(31)
MATS["moss_top"] = dict(base="own_moss_c", normal="own_moss_n", emis="own_isl_glow", emis_uv=1, tint=(1, 1, 1), glow=(1, 1, 1), strength=1.6, rough=0.95, ns=0.8)
MATS["cavefloor"] = dict(base="own_moss_c", normal="own_moss_n", emis="own_moss_e", tint=(0.75, 0.75, 0.9), glow=(1, 1, 1), strength=1.5, rough=0.95, ns=0.8)
MATS["leaf"] = dict(base="own_moss_c", normal="own_moss_n", emis="own_moss_c", tint=(0.7, 1.15, 0.6), glow=(0.55, 1.0, 0.5), strength=0.55, rough=0.8, ns=0.6)

def load(name):
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); return g
def acc(g, i, comps):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]; blob = g.binary_blob()
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a.componentType]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a.type]
    isz = np.dtype(dt).itemsize; st = bv.byteStride or isz * n
    raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + isz * n, (bv.byteOffset or 0) + (a.byteOffset or 0))
    arr = np.lib.stride_tricks.as_strided(raw, (a.count, isz * n), (st, 1)).copy().view(dt).reshape(-1, n).astype(np.float64 if dt == np.float32 else np.int64)
    if a.normalized and dt == np.uint8: arr = arr / 255.0
    return arr

def cut(name, y_min, y_max, r_cut):
    """remove the triangles touching the disc (HX, HZ, r_cut) between y_min and y_max and fill the gap round the disc"""
    g = load(name); hole = Point(HX, HZ).buffer(r_cut, 64)
    geo = Geo(); mats = {}
    for pr in g.meshes[0].primitives:
        mname = g.materials[pr.material].name
        V = acc(g, pr.attributes.POSITION, 3); N = acc(g, pr.attributes.NORMAL, 3); UV = acc(g, pr.attributes.TEXCOORD_0, 2)
        UV[:, 1] = 1.0 - UV[:, 1]
        UV1 = acc(g, pr.attributes.TEXCOORD_1, 2) if pr.attributes.TEXCOORD_1 is not None else np.zeros((len(V), 2))
        if pr.attributes.TEXCOORD_1 is not None: UV1[:, 1] = 1.0 - UV1[:, 1]
        F = acc(g, pr.indices, 1).reshape(-1, 3)
        T2 = V[F][:, :, [0, 2]]
        near = (np.abs(T2[:, :, 0] - HX).min(1) < 200) & (np.abs(T2[:, :, 1] - HZ).min(1) < 200) & (V[F][:, :, 1].max(1) > y_min) & (V[F][:, :, 1].min(1) < y_max)
        kill = np.zeros(len(F), bool)
        for i in np.where(near)[0]:
            if Polygon(T2[i]).buffer(0).intersects(hole): kill[i] = True
        keep = F[~kill]
        geo.add(mname, V, N, UV, keep, UV1)
        if kill.any():
            region = unary_union([Polygon(T2[i]).buffer(0) for i in np.where(kill)[0]]).difference(hole)
            region = region.segmentize(2.0) if hasattr(region, "segmentize") else region
            for poly in (region.geoms if hasattr(region, "geoms") else [region]):
                if poly.area < 1e-3: continue
                pts, T = tri_poly(poly)
                # interpolate every attribute from the killed triangle that holds the point (or the nearest one)
                Vn = np.zeros((len(pts), 3)); Nn = np.zeros((len(pts), 3)); Un = np.zeros((len(pts), 2)); U1 = np.zeros((len(pts), 2))
                kt = np.where(kill)[0]
                for j, (x, z) in enumerate(pts):
                    best = None
                    for i in kt:
                        a, b, c = T2[i]
                        M = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
                        try: l1, l2 = np.linalg.solve(M, [x - a[0], z - a[1]])
                        except np.linalg.LinAlgError: continue
                        w = np.array([1 - l1 - l2, l1, l2]); err = -min(0.0, w.min())
                        if best is None or err < best[0]: best = (err, i, w)
                    _, i, w = best; w = np.clip(w, -0.05, 1.05); w /= w.sum()
                    f = F[i]
                    Vn[j] = w @ V[f]; Vn[j, 0], Vn[j, 2] = x, z
                    Nn[j] = w @ N[f]; Un[j] = w @ UV[f]; U1[j] = w @ UV1[f]
                fn = np.cross(Vn[T[:, 1]] - Vn[T[:, 0]], Vn[T[:, 2]] - Vn[T[:, 0]])
                flip = np.einsum("ij,ij->i", fn, Nn[T].mean(1)) < 0
                T = np.where(flip[:, None], T[:, ::-1], T)
                geo.add(mname, Vn, Nn / (np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12), Un, T, U1)
        mats[mname] = None
        print("  %s/%s: removed %d triangles round the hole" % (name, mname, kill.sum()))
    return geo

def surface_y(name, x, z):
    """the height of a model's surface right above/below a point (ray in y)"""
    g = load(name); best = []
    for pr in g.meshes[0].primitives:
        V = acc(g, pr.attributes.POSITION, 3); F = acc(g, pr.indices, 1).reshape(-1, 3)
        for f in F:
            P_ = V[f]
            nrm = np.cross(P_[1] - P_[0], P_[2] - P_[0]); nl = np.linalg.norm(nrm)
            if nl < 1e-9 or abs(nrm[1]) / nl < 0.2: continue
            if not (P_[:, 0].min() <= x <= P_[:, 0].max() and P_[:, 2].min() <= z <= P_[:, 2].max()): continue
            a, b, c = P_[:, [0, 2]]
            M = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
            try: l1, l2 = np.linalg.solve(M, [x - a[0], z - a[1]])
            except np.linalg.LinAlgError: continue
            if l1 >= -1e-6 and l2 >= -1e-6 and l1 + l2 <= 1 + 1e-6: best.append(float((1 - l1 - l2) * P_[0, 1] + l1 * P_[1, 1] + l2 * P_[2, 1]))
    return best

def sinkhole(ceil_y):
    vis = Geo(); cm = ColMesh(); y_bot = ceil_y - 2.5
    A = np.linspace(0, 360, 65)
    def ring(r, y, cx=HX, cz=HZ): return np.array([[cx + r * math.cos(math.radians(a)), y, cz + r * math.sin(math.radians(a))] for a in A])
    # the shaft lining (rock, seen from inside) with strata lumps
    rows = []
    for y in np.linspace(0.0, y_bot, 9):
        rows.append([[HX + (HR - 0.1 + 0.35 * math.sin(math.radians(a) * 5 + y * 0.4)) * math.cos(math.radians(a)), y, HZ + (HR - 0.1 + 0.35 * math.sin(math.radians(a) * 5 + y * 0.4)) * math.sin(math.radians(a))] for a in A])
    R_ = np.array(rows)
    grid(vis, "rock_v", R_, np.stack(np.broadcast_arrays(np.linspace(0, 2 * math.pi * HR / 6.0, 65)[None, :], (R_[..., 1] - 0) / 6.0), -1),
         UV1=np.stack(np.broadcast_arrays(np.linspace(0, 4, 65)[None, :], R_[..., 1] / 30.0), -1))
    p_ = vis.parts["rock_v"]
    if np.mean(np.einsum("ij,ij->i", p_["N"][-1], (np.array([HX, 0, HZ]) - p_["V"][-1]) * [1, 0, 1])) < 0: p_["F"][-1] = p_["F"][-1][:, ::-1]; p_["N"][-1] = -p_["N"][-1]
    prism(cm, Point(HX, HZ).buffer(HR + 2.4, 48).difference(Point(HX, HZ).buffer(HR + 0.25, 48)), 0.0, -y_bot)
    # the lip: moss rolling over into the hole, a glowing ring, roots
    prof = [(HR + 3.4, -0.12), (HR + 3.0, 0.13), (HR + 1.6, 0.18), (HR + 0.5, 0.12), (HR + 0.05, -0.25), (HR - 0.15, -0.8)]   # v11c: >= 11 cm over the grass (no flat-on-flat)
    L_ = np.array([ring(r, y) for r, y in prof])
    grid(vis, "moss", L_, np.stack([L_[..., 0] / 3.0, L_[..., 2] / 3.0], -1))
    p_ = vis.parts["moss"]
    if np.mean(p_["N"][-1][:, 1]) < 0: p_["F"][-1] = p_["F"][-1][:, ::-1]; p_["N"][-1] = -p_["N"][-1]
    sweep(vis, "glow_cyan", ring(HR + 1.1, 0.2), circle(0.06, 4), tile=(3, 1))
    prism(cm, Point(HX, HZ).buffer(HR + 3.0, 48).difference(Point(HX, HZ).buffer(HR + 0.2, 48)), 0.14, 0.5)
    for k in range(9):                                   # big roots arching over the rim and plunging down the shaft
        a = math.radians(k * 40 + rng.uniform(-8, 8))
        d = np.array([math.cos(a), 0, math.sin(a)]); c = np.array([HX, 0, HZ])
        pts = np.array([c + d * (HR + 6.0) + [0, -0.5, 0], c + d * (HR + 2.6) + [0, 1.6, 0], c + d * (HR + 0.4) + [0, 1.1, 0], c + d * (HR - 0.2) + [0, -2.5, 0], c + d * (HR - 0.4) + [0, -9.0 - rng.uniform(0, 6), 0]])
        for _ in range(2): pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
        sweep(vis, "bark", pts, circle(0.62 - 0.12 * (k % 3), 7), tile=(2, 1), cap=True)
        sweep(vis, "glow_cyan", pts + [0, 0.55, 0], circle(0.05, 3), tile=(2, 1))
    for k in range(14):                                  # glowing vines hanging into the cave
        a = rng.uniform(0, 2 * math.pi); r = HR - 0.3
        top = np.array([HX + r * math.cos(a), y_bot + 1.0, HZ + r * math.sin(a)]); L = rng.uniform(6, 16)
        pts = np.array([top + [0.3 * math.sin(f * 4 + k), -L * f, 0.3 * math.cos(f * 3 + k)] for f in np.linspace(0, 1, 6)])
        sweep(vis, "glow_cyan" if k % 3 == 0 else "leaf", pts, circle(0.04, 3), tile=(1, 1))
    # the catch ring at -80 (gliders land here; the moth stops in its middle) and the landing at the arena's front pad
    def fungus_ring(poly, y, glow):
        flat_poly(vis, "moss", poly, y, 2.0)
        for rr in ([poly.exterior] + list(poly.interiors)):
            pts = np.array([[x, y, z] for x, z in np.array(rr.coords)])
            sweep(vis, "wood", pts - [0, 0.3, 0], rounded_rect(0.4, 0.6, 0.15, seg=1), tile=(2, 1))
            sweep(vis, glow, pts - [0, 0.16, 0], circle(0.07, 4), tile=(3, 1))
        flat_poly(vis, "glow_violet", poly, y - 0.62, 2.0, up=False)
        prism(cm, poly, y, 0.6)
    catch = Point(HX, HZ).buffer(10.0, 64).difference(Point(HX, HZ).buffer(4.9, 48))
    fungus_ring(catch, CATCH_Y, "glow_cyan")
    for k in range(6):                                   # roots holding the catch ring up to the cave ceiling
        a = math.radians(k * 60 + 15); d = np.array([math.cos(a), 0, math.sin(a)]); c = np.array([HX, 0, HZ])
        pts = np.array([c + d * 9.0 + [0, CATCH_Y - 0.4, 0], c + d * 11.0 + [0, CATCH_Y + 12, 0], c + d * 10.0 + [0, ceil_y - 4, 0], c + d * 9.0 + [0, ceil_y + 0.5, 0]])
        sweep(vis, "bark", pts, circle(0.5, 7), tile=(3, 1), cap=True)
    land = Point(LAND_C[0], LAND_C[2]).buffer(LAND_R, 48)
    fungus_ring(land, LAND_C[1], "glow_gold")
    for k in range(3):
        a = math.radians(k * 120 + 40); top = LAND_C + [LAND_R * 0.6 * math.cos(a), -0.5, LAND_R * 0.6 * math.sin(a)]
        sweep(vis, "bark", np.array([top, top + [math.cos(a) * 2, -12, math.sin(a) * 2], top + [math.cos(a) * 3, -25.5, math.sin(a) * 3]]), circle(0.55, 7), tile=(3, 1), cap=True)
    V, F = cm.arrays(); print("sinkhole solid open edges", closed_edges(V, F))
    write_visual("own_sinkhole", vis); write_col("own_sinkhole", V, F)
    print("own_sinkhole", vis.count(), "tris")

if __name__ == "__main__":
    ys = sorted(surface_y("own_cave", HX + HR + 1.0, HZ))
    ceil_y = max(y for y in ys if y > -60)
    print("cave ceiling at the hole: %.1f (cave surfaces there: %s)" % (ceil_y, [round(v, 1) for v in ys]))
    for name, y0, y1 in (("own_island", -1.0, 1.0), ("own_cave", ceil_y - 8.0, ceil_y + 8.0)):
        if "sinkonly" in sys.argv: break           # v11c: rebuild only the sinkhole pieces (the island + cave are already cut)
        g = cut(name, y0, y1, HR + 0.15)
        write_visual(name, g)
    sinkhole(ceil_y)
    # the moth: top (its back flush with the ground, in the hole) -> the catch ring -> the arena landing (its back flush with each)
    d = LAND_C[[0, 2]] - np.array([HX, HZ]); d /= np.linalg.norm(d)
    park = LAND_C + np.array([-d[0], 0, -d[1]]) * (LAND_R + 3.4)
    meta = {"hole": [HX, HZ, HR], "ceil": ceil_y, "catch": CATCH_Y, "land": LAND_C.tolist(),
            "moth": [[HX, -0.88, HZ], [HX, CATCH_Y - 0.88, HZ], [float(park[0]), float(LAND_C[1] - 0.88), float(park[2])]]}
    save_meta("own_sinkhole", meta); print(meta)
