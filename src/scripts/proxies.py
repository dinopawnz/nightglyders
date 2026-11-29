"""SPIRE-STYLE WALKABLE LAYER: clean, purpose-built invisible floors / walls for every model (the Meshy models are only the look).
Writes meshy/v3/<name>_col.glb (native space, same transform as the model) and meshy/v3/trunk_col.glb (world space)."""
import json, math, sys
import numpy as np
import pygltflib
from scipy.spatial import ConvexHull
V3 = "/home/claude/ng/meshy/v3/"

def load(name):
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); blob = g.binary_blob(); out = []
    for m in g.meshes:
        for p in m.primitives:
            a = g.accessors[p.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            out.append(np.frombuffer(blob, dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).copy())
    return np.concatenate(out)

def orient(V, F):
    """faces point OUT of the solid (closed shapes): flip everything if the signed volume is negative"""
    V = np.asarray(V, float); F = np.asarray(F)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6
    return F[:, ::-1] if vol < 0 else F

def write(name, V, F, closed=True):
    if closed: F = orient(V, F)
    V = np.asarray(V, np.float32); F = np.asarray(F, np.uint32)
    vb, fb = V.tobytes(), F.tobytes()
    g = pygltflib.GLTF2(
        scene=0, scenes=[pygltflib.Scene(nodes=[0])], nodes=[pygltflib.Node(mesh=0, name=name)],
        meshes=[pygltflib.Mesh(primitives=[pygltflib.Primitive(attributes=pygltflib.Attributes(POSITION=0), indices=1)])],
        accessors=[pygltflib.Accessor(bufferView=0, componentType=5126, count=len(V), type="VEC3", min=V.min(0).tolist(), max=V.max(0).tolist()),
                   pygltflib.Accessor(bufferView=1, componentType=5125, count=F.size, type="SCALAR")],
        bufferViews=[pygltflib.BufferView(buffer=0, byteOffset=0, byteLength=len(vb), target=34962),
                     pygltflib.BufferView(buffer=0, byteOffset=len(vb), byteLength=len(fb), target=34963)],
        buffers=[pygltflib.Buffer(byteLength=len(vb) + len(fb))])
    g.set_binary_blob(vb + fb); g.save_binary(V3 + name + "_col.glb")
    print("proxy", name, len(V), "verts", len(F), "tris")

class Mesh:
    def __init__(s): s.V = []; s.F = []
    def add(s, V, F):
        o = len(s.V); s.V.extend(np.asarray(V).tolist()); s.F.extend((np.asarray(F) + o).tolist())
    def grid(s, P, closed_u=True):
        """P[i][j] points: i along, j around; quads between rows"""
        P = np.asarray(P); n, m = P.shape[:2]; o = len(s.V)
        s.V.extend(P.reshape(-1, 3).tolist())
        mm = m if closed_u else m - 1
        for i in range(n - 1):
            for j in range(mm):
                a, b = o + i * m + j, o + i * m + (j + 1) % m
                c, d = a + m, b + m
                s.F.extend([[a, c, b], [b, c, d]])
    def cap(s, ring, center):
        o = len(s.V); s.V.extend(np.asarray(ring).tolist()); s.V.append(list(center)); c = len(s.V) - 1; m = len(ring)
        for j in range(m): s.F.append([o + j, o + (j + 1) % m, c])
    def box(s, lo, hi):
        x0, y0, z0 = lo; x1, y1, z1 = hi
        V = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]
        F = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [3, 7, 6], [3, 6, 2], [0, 4, 7], [0, 7, 3], [1, 2, 6], [1, 6, 5]]
        s.add(V, F)

def smooth(a, k=2):
    a = np.asarray(a, float); out = a.copy()
    for i in range(len(a)): out[i] = a[max(0, i - k):i + k + 1].mean(0)
    return out

def superellipse(cy, cz, top, bot, hw, n=16, e=3.0):
    pts = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        z = cz + hw * np.sign(c) * abs(c) ** (2 / e)
        y = cy + (top if s > 0 else bot) * np.sign(s) * abs(s) ** (2 / e)
        pts.append((y, z))
    return pts

def tube_along_x(name, x0, x1, K=48, top_pct=93, flat=3.2, zp=(4, 96)):
    """a smooth, flattish-topped tube along native x that follows the model's real top surface"""
    v = load(name)
    L = abs(x1 - x0); dx = L / K * 0.8
    st = []
    for x in np.linspace(x0, x1, K):
        s = v[np.abs(v[:, 0] - x) < dx]
        if len(s) < 12: st.append(None); continue
        z8, z92 = np.percentile(s[:, 2], list(zp)); core = s[(s[:, 2] > z8) & (s[:, 2] < z92)]
        if len(core) < 8: core = s
        cz0 = (z8 + z92) / 2; hw0 = (z92 - z8) / 2
        mid = core[np.abs(core[:, 2] - cz0) < 0.35 * hw0]      # the TOP is measured along the middle line (side twigs don't count)
        if len(mid) < 4: mid = core
        y5 = np.percentile(core[:, 1], 5); yt = np.percentile(mid[:, 1], top_pct)
        st.append([x, (y5 + yt) / 2, (z8 + z92) / 2, (yt - y5) / 2, (z92 - z8) / 2])
    # fill gaps, smooth
    good = [r for r in st if r is not None]
    arr = []
    for i, r in enumerate(st):
        if r is None:
            j = min(range(len(st)), key=lambda k: abs(k - i) if st[k] is not None else 1e9); r = list(st[j]); r[0] = np.linspace(x0, x1, K)[i]
        arr.append(r)
    arr = np.array(arr); arr[:, 1:] = smooth(arr[:, 1:], 2)
    M = Mesh(); P = []
    for x, cy, cz, h, w in arr:
        P.append([[x, y, z] for (y, z) in superellipse(cy, cz, h, h, w, 16, flat)])
    M.grid(P)
    M.cap(P[0][::-1], [arr[0][0], arr[0][1], arr[0][2]]); M.cap(P[-1], [arr[-1][0], arr[-1][1], arr[-1][2]])
    write(name, M.V, M.F)
    return arr

def disk(R, y_top, thick, n=40, cx=0.0, cz=0.0):
    M = Mesh()
    top = [[cx + R * math.cos(t), y_top, cz + R * math.sin(t)] for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    bot = [[p[0], y_top - thick, p[2]] for p in top]
    M.grid([bot, top]); M.cap(top[::-1], [cx, y_top, cz]); M.cap(bot, [cx, y_top - thick, cz])
    return M

def load_mesh(name):
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); blob = g.binary_blob(); p = g.meshes[0].primitives[0]
    a = g.accessors[p.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
    v = np.frombuffer(blob, dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(float)
    a = g.accessors[p.indices]; bv = g.bufferViews[a.bufferView]
    f = np.frombuffer(blob, dtype={5125: np.uint32, 5123: np.uint16}[a.componentType], count=a.count, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(int)
    return v, f

def hull(name, shrink=1.0):
    v = load(name)
    if len(v) > 20000: v = v[np.random.default_rng(1).choice(len(v), 20000, replace=False)]
    c = v.mean(0); v = c + (v - c) * shrink
    h = ConvexHull(v); F = []
    for simp, eq in zip(h.simplices, h.equations):
        a, b, cc = v[simp]
        if np.dot(np.cross(b - a, cc - a), eq[:3]) < 0: simp = simp[[0, 2, 1]]
        F.append(simp)
    used = np.unique(np.array(F)); remap = {o: i for i, o in enumerate(used)}
    write(name, v[used], [[remap[i] for i in f] for f in F])

def ring_wall(M, cx, cz, R, y0, y1, a0, a1, thick, n=40):
    """vertical wall along an arc (angles deg, atan2(z,x) convention), with thickness"""
    A = np.radians(np.linspace(a0, a1, n))
    outer = [[cx + (R + thick / 2) * math.cos(a), y, cz + (R + thick / 2) * math.sin(a)] for y in (y0, y1) for a in A]
    inner = [[cx + (R - thick / 2) * math.cos(a), y, cz + (R - thick / 2) * math.sin(a)] for y in (y0, y1) for a in A]
    for pts in (outer, inner):
        P = np.array(pts).reshape(2, n, 3); M.grid(P, closed_u=False)
    # top + ends
    P = np.array([[outer[n + i], inner[n + i]] for i in range(n)]); M.grid(P.reshape(n, 2, 3), closed_u=False)
    for i in (0, n - 1):
        M.add([outer[i], inner[i], inner[n + i], outer[n + i]], [[0, 1, 2], [0, 2, 3]])

if __name__ == "__main__":
    info = {}
    # ---- BRANCHES (the important part): smooth flattish-topped walkways that sit right at the bark
    info["limb"] = tube_along_x("limb_long", 0.0, -1.9, K=64, top_pct=92, flat=2.8, zp=(3, 97)).tolist()
    # ---- great surface roots / door frames
    # (root arches use their detailed pushed-out copy: see make_colliders, run after this)
    # ---- lily pads (route steps, the arena, the lid, the gates, the cave's lily lake)
    v = load("glow_pad"); r = np.hypot(v[:, 0], v[:, 2])
    R = float(np.percentile(r, 99)) * 0.97
    M = disk(R, 0.77, 0.16); write("glow_pad", M.V, M.F); write("lily_floor", M.V, M.F)
    # ---- mushroom roosts / giant mushrooms: cap disk + stalk
    v = load("roost_perch"); r = np.hypot(v[:, 0], v[:, 2])
    capR = float(np.percentile(r[v[:, 1] > 1.2], 98)) * 0.96
    stalk = v[(v[:, 1] > 0.4) & (v[:, 1] < 1.0)]; sc = stalk[:, [0, 2]].mean(0); sR = float(np.percentile(np.hypot(stalk[:, 0] - sc[0], stalk[:, 2] - sc[1]), 70))
    capv = v[(v[:, 1] > 1.2) & (r < capR * 0.75)]
    capTop = float(np.percentile(capv[:, 1], 90)); info["perch_top"] = capTop
    # the cap: a clean shell over the real dome (so you stand on the cap exactly), + the stalk
    cap = v[v[:, 1] > float(np.percentile(v[v[:, 1] > 1.0][:, 1], 5))]
    h = ConvexHull(cap); M = Mesh(); Fh = []
    for simp, eq in zip(h.simplices, h.equations):
        a_, b_, c_ = cap[simp]
        if np.dot(np.cross(b_ - a_, c_ - a_), eq[:3]) < 0: simp = simp[[0, 2, 1]]
        Fh.append(simp)
    M.add(cap, Fh)
    sR = float(np.percentile(np.hypot(stalk[:, 0] - sc[0], stalk[:, 2] - sc[1]), 88))
    S = disk(sR, capTop - 0.2, capTop - 0.2, n=16, cx=sc[0], cz=sc[1]); M.add(S.V, S.F)
    info["perch_top"] = float(np.percentile(cap[:, 1], 97))
    write("roost_perch", M.V, M.F); write("giant_shroom", M.V, M.F)
    # ---- the decks round the trunk: flat floor (annulus sector) + railing on the outer edge and both ends
    v = load("deck_crescent"); C = np.array([-0.021, 0.407])
    fl = v[(v[:, 1] > 0.70) & (v[:, 1] < 0.80)]
    rr = np.hypot(fl[:, 0] - C[0], fl[:, 2] - C[1]); aa = np.degrees(np.arctan2(fl[:, 2] - C[1], fl[:, 0] - C[0]))
    aa = (aa - (-85) + 180) % 360 - 180 + (-85)
    a0, a1 = np.percentile(aa, [1, 99]); r0, r1 = 0.30, float(np.percentile(rr, 99))
    M = Mesh(); A = np.radians(np.linspace(a0, a1, 64))
    top_o = [[C[0] + r1 * math.cos(a), 0.762, C[1] + r1 * math.sin(a)] for a in A]; top_i = [[C[0] + r0 * math.cos(a), 0.762, C[1] + r0 * math.sin(a)] for a in A]
    bot_o = [[p[0], 0.70, p[2]] for p in top_o]; bot_i = [[p[0], 0.70, p[2]] for p in top_i]
    M.grid(np.array([top_i, top_o]).transpose(1, 0, 2), closed_u=False); M.grid(np.array([bot_o, bot_i]).transpose(1, 0, 2), closed_u=False)
    M.grid(np.array([bot_o, top_o]), closed_u=False); M.grid(np.array([top_i, bot_i]), closed_u=False)
    ring_wall(M, C[0], C[1], r1 - 0.01, 0.70, 1.03, a0, a1, 0.025)
    for a in (a0, a1):   # end rails
        ar = math.radians(a); p0 = np.array([C[0] + r0 * math.cos(ar), C[1] + r0 * math.sin(ar)]); p1 = np.array([C[0] + r1 * math.cos(ar), C[1] + r1 * math.sin(ar)])
        n = 12; pts = [p0 + (p1 - p0) * t for t in np.linspace(0, 1, n)]
        nrm = np.array([-math.sin(ar), math.cos(ar)]) * 0.0125
        outer = [[q[0] + nrm[0], y, q[1] + nrm[1]] for y in (0.70, 1.03) for q in pts]; inner = [[q[0] - nrm[0], y, q[1] - nrm[1]] for y in (0.70, 1.03) for q in pts]
        M.grid(np.array(outer).reshape(2, n, 3), closed_u=False); M.grid(np.array(inner).reshape(2, n, 3)[:, ::-1], closed_u=False)
    write("deck_crescent", M.V, M.F)
    info["deck"] = dict(a0=float(a0), a1=float(a1), r0=r0, r1=r1)
    # ---- rope bridges: plank deck + two waist-high rails
    v = load("vine_bridge")
    dk = v[(np.abs(v[:, 0]) < 0.6)]
    up = dk[(dk[:, 1] > -0.26) & (dk[:, 1] < -0.15)]
    yd = float(np.percentile(up[:, 1], 90)); hw = float(np.percentile(np.abs(up[:, 2]), 95))
    M = Mesh(); M.box([-0.95, yd - 0.04, -hw], [0.95, yd, hw])
    for sgn in (-1, 1): M.box([-0.95, yd, sgn * hw - 0.012], [0.95, yd + 0.32, sgn * hw + 0.012])
    write("vine_bridge", M.V, M.F); info["bridge_deck"] = yd
    # ---- the meeting hall / lodge: floor + the roof pillars
    v = load("great_hall"); r = np.hypot(v[:, 0], v[:, 2])
    fr = float(np.percentile(r[(v[:, 1] > 0.45) & (v[:, 1] < 0.56)], 97))
    M = disk(fr, 0.509, 0.10, n=48)
    mid = v[(v[:, 1] > 0.75) & (v[:, 1] < 1.05) & (np.hypot(v[:, 0], v[:, 2]) > 0.35)]
    if len(mid):
        ang = np.degrees(np.arctan2(mid[:, 2], mid[:, 0])); hist, edges = np.histogram(ang, bins=72, range=(-180, 180))
        thr = max(8, hist.mean() * 1.2); posts = []
        i = 0
        while i < 72:
            if hist[i] > thr:
                j = i
                while j + 1 < 72 and hist[j + 1] > thr: j += 1
                sel = mid[(ang >= edges[i]) & (ang <= edges[j + 1])]
                cxz = sel[:, [0, 2]].mean(0); pr = max(0.03, float(np.percentile(np.hypot(sel[:, 0] - cxz[0], sel[:, 2] - cxz[1]), 60)))
                posts.append((cxz, pr)); i = j + 1
            else: i += 1
        for cxz, pr in posts:
            P = disk(pr, 1.2, 0.7, n=10, cx=cxz[0], cz=cxz[1]); M.add(P.V, P.F)
        info["hall_posts"] = len(posts)
    # + the hall's real walls / pillars / roof above the floor (its detailed solid copy, pushed out a few cm)
    hv, hf = load_mesh("great_hall_mcol"); keep = [f for f in hf if hv[f][:, 1].max() > 0.53]
    M.add(hv, keep)
    write("great_hall", M.V, M.F)
    # ---- the elevator pod: floor + waist-high wall with the doorway (door faces +z); the door gate is its own piece
    v = load("elevator_pod"); fl = v[(v[:, 1] > 0.15) & (v[:, 1] < 0.32)]
    pr = float(np.percentile(np.hypot(fl[:, 0], fl[:, 2]), 92))
    M = disk(0.67, 0.226, 0.08, n=36)            # the floor reaches the pod's outer edge, so stepping out onto the bridge has no gap
    ring_wall(M, 0, 0, pr + 0.02, 0.146, 0.50, 90 + 28, 90 + 360 - 28, 0.03)
    write("elevator_pod", M.V, M.F)
    G = Mesh(); ring_wall(G, 0, 0, pr + 0.02, 0.146, 0.50, 90 - 30, 90 + 30, 0.03, n=10); write("elevator_gate", G.V, G.F)
    info["pod_r"] = pr
    # ---- everything else: a clean convex shell round the model (you bump into it / stand on it, never fall in)
    for n in ["canopy_cluster", "pod_house", "seed_lantern", "hammock_cot", "hearth", "glow_flora", "bark_critter", "cave_wall", "shelf_fungus"]:
        hull(n, 1.0)
    json.dump(info, open(V3 + "proxies.json", "w"), default=float)
