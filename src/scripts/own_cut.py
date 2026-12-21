"""v11h: cut a vertical opening (a polygon seen from above, extruded up and down) out of a Geo or a triangle soup.
Faces that lie flat-ish are clipped exactly (shapely difference + constrained triangulation, y / normal / UVs interpolated);
steep faces are split finely and the pieces inside the opening dropped."""
import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon
from shapely.prepared import prep

def _bary(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1; d20, d21 = v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-14: return np.array([1.0, 0, 0])
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return np.array([1 - v - w, v, w])

def _split(T, attrs, maxlen):
    """T: (3,3) verts; attrs: list of (3,k) arrays -> list of small triangles (verts, attrs)"""
    out = []; stack = [(T, attrs)]
    while stack:
        t, at = stack.pop()
        e = [np.linalg.norm(t[(i + 1) % 3] - t[i]) for i in range(3)]
        if max(e) <= maxlen: out.append((t, at)); continue
        i = int(np.argmax(e)); j = (i + 1) % 3; k = (i + 2) % 3
        m = (t[i] + t[j]) / 2; am = [(a[i] + a[j]) / 2 for a in at]
        t1 = np.array([t[i], m, t[k]]); t2 = np.array([m, t[j], t[k]])
        stack.append((t1, [np.array([a[i], x, a[k]]) for a, x in zip(at, am)]))
        stack.append((t2, [np.array([x, a[j], a[k]]) for a, x in zip(at, am)]))
    return out

def cut_arrays(V, F, attrs, hole, steep_len=0.3):
    """V (n,3), F (m,3), attrs: list of per-vertex arrays (N, UV, UV1...).  hole: shapely (Multi)Polygon in (x, z).
    Returns new V, F, attrs with the opening removed."""
    V = np.asarray(V, float); F = np.asarray(F); hp = prep(hole)
    keepV = [V]; keepA = [list(a) for a in attrs]; outF = []; nV = len(V)
    newV, newA = [], [[] for _ in attrs]
    minx, minz, maxx, maxz = hole.bounds
    for f in F:
        T = V[f]
        if T[:, 0].max() < minx or T[:, 0].min() > maxx or T[:, 2].max() < minz or T[:, 2].min() > maxz: outF.append(f); continue
        tp = Polygon(T[:, [0, 2]])
        n = np.cross(T[1] - T[0], T[2] - T[0]); nl = np.linalg.norm(n)
        if nl < 1e-12: continue
        flat = abs(n[1]) / nl > 0.35 and tp.area > 1e-9
        if flat:
            if not hp.intersects(tp): outF.append(f); continue
            if hp.contains(tp): continue
            rest = tp.difference(hole)
            if rest.is_empty: continue
            parts = rest.geoms if hasattr(rest, "geoms") else [rest]
            for pg in parts:
                if pg.geom_type != "Polygon" or pg.area < 1e-8: continue
                tris = shapely.constrained_delaunay_triangles(pg)
                for t in tris.geoms:
                    if t.area < 1e-10: continue
                    q = np.array(t.exterior.coords[:3])
                    ids = []
                    for x, z in q:
                        w = _bary(np.array([x, z]), T[0, [0, 2]], T[1, [0, 2]], T[2, [0, 2]])
                        newV.append(w @ T)
                        for ai, a in enumerate(attrs): newA[ai].append(w @ np.asarray(a)[f])
                        ids.append(nV + len(newV) - 1)
                    # keep the original winding (seen from above)
                    P = np.array(newV[-3:]); nn = np.cross(P[1] - P[0], P[2] - P[0])
                    if np.sign(nn[1]) != np.sign(n[1]): ids = [ids[0], ids[2], ids[1]]
                    outF.append(ids)
        else:
            bb = tp.buffer(0.01) if tp.area > 1e-9 else Polygon(T[:, [0, 2]]).buffer(0.05)
            if not hp.intersects(bb): outF.append(f); continue
            for t, at in _split(T, [np.asarray(a)[f] for a in attrs], steep_len):
                c = t.mean(0)
                if hole.contains(shapely.geometry.Point(c[0], c[2])): continue
                ids = []
                for i in range(3):
                    newV.append(t[i])
                    for ai in range(len(attrs)): newA[ai].append(at[ai][i])
                    ids.append(nV + len(newV) - 1)
                outF.append(ids)
    if newV:
        V2 = np.concatenate([V, np.array(newV)])
        A2 = [np.concatenate([np.asarray(a), np.array(na)]) for a, na in zip(attrs, newA)]
    else: V2, A2 = V, [np.asarray(a) for a in attrs]
    F2 = np.array(outF, np.int64).reshape(-1, 3)
    used = np.unique(F2); remap = -np.ones(len(V2), np.int64); remap[used] = np.arange(len(used))
    return V2[used], remap[F2], [a[used] for a in A2]

def cut_geo(geo, hole):
    """cut the opening out of every material part of an own_lib Geo, in place"""
    for mat, p in list(geo.parts.items()):
        if not p["V"]: continue
        V, N, UV, UV1, F = geo.arrays(mat)
        V2, F2, (N2, UV2, UV12) = cut_arrays(V, F, [N, UV, UV1], hole)
        N2 = N2 / (np.linalg.norm(N2, axis=1, keepdims=True) + 1e-12)
        geo.parts[mat] = dict(V=[V2], N=[N2], UV=[UV2], UV1=[UV12], F=[F2], n=len(V2))
