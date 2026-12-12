"""Exhaustive z-fight check of one model (every triangle, not sampled rays): finds pairs of triangles that face the same way,
lie in (nearly) the same plane (within GAP) and overlap - the centre of one lies inside the other.  Degenerate (zero-area)
triangles and pairs that share vertices (the same surface) are ignored.  Reads interleaved / strided GLBs.
Only pairs a player can SEE count: from the spot, rays into the open half-space in front of it must reach >= 0.6 m free in
at least 2 of 9 directions (a board's back against a wall, a pot's base on the floor, soil inside a box are hidden).
usage: bvenv/bin/python test/zf_exhaustive.py meshy/v3/own_treehouse.glb [gap=0.01] [extra models placed by a json list of
       [file, x, y, z, ry] e.g. the treehouse props: --props meshy/v3/own_treehouse.json]"""
import sys, json, math, collections
import numpy as np, pygltflib
from scipy.spatial import cKDTree

def load(path, M=None):
    g = pygltflib.GLTF2().load(path); blob = g.binary_blob(); out = []
    for pr in g.meshes[0].primitives:
        a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 12
        raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 12, (bv.byteOffset or 0) + (a.byteOffset or 0))
        P = np.lib.stride_tricks.as_strided(raw, (a.count, 12), (st, 1)).copy().view(np.float32).reshape(-1, 3).astype(float)
        if a.componentType != 5126: raise SystemExit("quantized positions: unpack it first")
        ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
        F = np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
        if M is not None: P = P @ M[:3, :3].T + M[:3, 3]
        mat = g.materials[pr.material].name if pr.material is not None else "?"
        dbl = bool(g.materials[pr.material].doubleSided) if pr.material is not None else False
        out.append((mat, P, F, dbl))
    return out

def main():
    a = sys.argv[1:]; gap = 0.01; parts = []
    path = a[0]
    if len(a) > 1 and not a[1].startswith("--"): gap = float(a[1])
    name0 = path.split("/")[-1].replace(".glb", "")
    for mat, P, F, dbl in load(path): parts.append((name0 + "/" + mat, P, F, dbl, 0))
    if "--props" in a:
        meta = json.load(open(a[a.index("--props") + 1])); base = path.rsplit("/", 1)[0] + "/"
        for k, (f, x, y, z, ry) in enumerate(meta["props"]):
            c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry)); M = np.eye(4)
            M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c; M[:3, 3] = [x, y, z]
            for mat, P, F, dbl in load(base + f + ".glb", M): parts.append((f + "/" + mat, P, F, dbl, k + 1))
    V = []; T = []; tag = []; inst = []; dbl_ = []; off = 0
    for t_, P, F, dbl, k in parts:
        V.append(P); T.append(F + off); off += len(P); tag += [t_] * len(F); inst += [k] * len(F); dbl_ += [dbl] * len(F)
    V = np.concatenate(V); T = np.concatenate(T); tag = np.array(tag); inst = np.array(inst); dbl_ = np.array(dbl_)
    # weld positions so "shares a vertex" works across duplicated (unshared) vertices
    key = np.round(V * 2000).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); W = wid.reshape(-1)[T]
    A = V[T[:, 0]]; B = V[T[:, 1]]; C = V[T[:, 2]]
    N = np.cross(B - A, C - A); area = np.linalg.norm(N, axis=1) / 2; ok = area > 1e-7
    N[ok] /= (2 * area[ok])[:, None]
    cen = (A + B + C) / 3
    size = np.max(np.stack([np.linalg.norm(B - A, axis=1), np.linalg.norm(C - B, axis=1), np.linalg.norm(A - C, axis=1)], 1), axis=1)
    idx = np.nonzero(ok)[0]
    tree = cKDTree(cen[idx]); R = float(np.percentile(size[idx], 99.5)) + gap
    print("triangles", len(T), "checked", len(idx), "search radius %.2f" % R)
    import bpy  # noqa (mathutils comes with it)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    Vb, Tb = V, T[ok]
    if "--occluders" in a:                      # other models that block the view (e.g. the floor the build stands on)
        for f in a[a.index("--occluders") + 1].split(","):
            for _, P2, F2, _ in load(f): Tb = np.concatenate([Tb, F2 + len(Vb)]); Vb = np.concatenate([Vb, P2])
    bvh = BVHTree.FromPolygons([Vector(p) for p in Vb], Tb.tolist(), epsilon=0.0)
    K = 24; kk = np.arange(K) + 0.5; ph = kk * 2.399963; cz = np.sqrt(1 - kk / K); sz = np.sqrt(kk / K)
    HEMI = np.column_stack([np.cos(ph) * sz, np.sin(ph) * sz, cz])
    def visible(p, n):
        """a spot is in a place players can see if most rays from it into the open half-space hit the FRONT of something or
        escape: inside a closed void (a house block, a slab, a roof space) they hit the backs of the walls round it"""
        a_ = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0]); t1 = np.cross(n, a_); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
        good = 0; o = Vector(p + n * 0.003)
        for hx, hy, hz in HEMI:
            d_ = t1 * hx + t2 * hy + n * hz
            loc, nrm, _, dd = bvh.ray_cast(o, Vector(d_), 40.0)
            if loc is None or (np.dot(np.array(nrm), d_) < 0 and dd > 0.4): good += 1      # (a wall's thickness has faces inside it)
        return good >= K * 0.6
    found = collections.defaultdict(list); hidden = 0
    def inside(p, i):
        a_, b_, c_ = A[i], B[i], C[i]; v0, v1, v2 = b_ - a_, c_ - a_, p - a_
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
        if abs(den) < 1e-14: return False
        v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
        return v > 0.02 and w > 0.02 and v + w < 0.98
    for ii, i in enumerate(idx):
        for jj in tree.query_ball_point(cen[i], min(R, size[i] + gap + 0.02)):
            j = idx[jj]
            if j <= i: continue
            if np.dot(N[i], N[j]) < 0.995: continue                     # same facing, parallel
            if len(set(W[i]) & set(W[j])) >= 1 and inst[i] == inst[j] and abs(np.dot(cen[j] - cen[i], N[i])) < 1e-5: continue   # same surface
            dpl = abs(np.dot(cen[j] - A[i], N[i]))
            if dpl > gap: continue
            pj = cen[j] - N[i] * np.dot(cen[j] - A[i], N[i]); pi = cen[i] - N[j] * np.dot(cen[i] - A[j], N[j])
            if not (inside(pj, i) or inside(pi, j)): continue
            if not visible(cen[i] if inside(pj, i) else cen[j], N[i]): hidden += 1; continue
            k = tuple(sorted([tag[i], tag[j]]))
            found[k].append((round(float(dpl), 4), np.round(cen[i], 2).tolist(), i, j))
    tot = sum(len(v) for v in found.values())
    print("VISIBLE coplanar overlapping pairs (gap <= %.3f m): %d   (hidden ones skipped: %d)" % (gap, tot, hidden))
    for k, v in sorted(found.items(), key=lambda kv: -len(kv[1])):
        print("  %-60s %4d  e.g. %s" % (" + ".join(k), len(v), [x[:2] for x in v[:3]]))
        if "--dump" in a:
            for x in v[::max(1, len(v) // 4)][:4]:
                print("      n=%s  A=%s  B=%s" % (np.round(N[x[2]], 2).tolist(), np.round(V[T[x[2]]], 3).tolist(), np.round(V[T[x[3]]], 3).tolist()))
    return tot

if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
