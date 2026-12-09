"""v11 helpers for flat shapes with holes (shapely polygons): triangulated tops (world-planar UVs) and CLOSED prisms for colliders,
plus closed boxes / sweeps.  Every solid made here is closed by position (top, bottom and walls share their corner points), so
sim.py's closed-solid gate passes."""
import math
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import Polygon, Point, MultiPolygon
from shapely.ops import unary_union
from own_lib import *

def circle_pts(cx, cz, r, n=64, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cz + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]
def disc(cx, cz, r, n=64): return Polygon(circle_pts(cx, cz, r, n))
def sector(r0, r1, a0, a1, n=48):
    """annular sector (azimuths in degrees, our polar convention x = r cos a, z = r sin a)"""
    A = np.linspace(a0, a1, n)
    outer = [(r1 * math.cos(math.radians(a)), r1 * math.sin(math.radians(a))) for a in A]
    inner = [(r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))) for a in A[::-1]] if r0 > 1e-6 else [(0.0, 0.0)]
    return Polygon(outer + inner)

def _parts(poly):
    if isinstance(poly, MultiPolygon): return list(poly.geoms)
    if poly.geom_type == "GeometryCollection": return [g for g in poly.geoms if g.geom_type == "Polygon"]
    return [poly]
def _rings(p):
    rings = [np.array(p.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in p.interiors]
    return rings
def tri_poly(p):
    """earcut a shapely Polygon (with holes) -> (pts Nx2, tris Mx3)"""
    rings = _rings(p); pts = np.concatenate(rings); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    T = earcut.triangulate_float64(pts, ends).reshape(-1, 3)
    return pts, T

def flat_poly(geo, mat, poly, y, tile=4.0, up=True, uv_rot=0.0, uv1_tile=None):
    """a flat surface (any shapely polygon / multipolygon) at height y; normal up (or down); world-planar UVs"""
    for p in _parts(poly):
        if p.is_empty or p.area < 1e-6: continue
        pts, T = tri_poly(p)
        V = np.column_stack([pts[:, 0], np.full(len(pts), y), pts[:, 1]])
        c, s = math.cos(uv_rot), math.sin(uv_rot)
        UV = np.column_stack([(c * pts[:, 0] - s * pts[:, 1]) / tile, (s * pts[:, 0] + c * pts[:, 1]) / tile])
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        flip = (n[:, 1] < 0) if up else (n[:, 1] > 0)
        T = np.where(flip[:, None], T[:, ::-1], T)
        N = np.tile([0.0, 1.0 if up else -1.0, 0.0], (len(V), 1))
        UV1 = None if uv1_tile is None else np.column_stack([pts[:, 0] / uv1_tile, pts[:, 1] / uv1_tile])
        geo.add(mat, V, N, UV, T, UV1)

def poly_walls(geo, mat, poly, y0, y1, tile=2.0, outward=True):
    """vertical walls round every ring of a polygon (exterior faces out, holes face into the hole), u along the edge"""
    for p in _parts(poly):
        for k, ring in enumerate(_rings(p)):
            ring = np.concatenate([ring, ring[:1]])
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
            P = np.array([[[x, yy, z] for x, z in ring] for yy in (y0, y1)])
            UV = np.stack(np.broadcast_arrays(L[None, :] / tile, np.array([[y0], [y1]]) / tile), -1)
            Vw = P.reshape(-1, 3); m = len(ring); F = []
            for j in range(m - 1): F += [[j, j + 1, m + j], [j + 1, m + j + 1, m + j]]
            F = np.array(F)
            # outward = away from the polygon's inside: test with the polygon itself
            fn = np.cross(Vw[F[:, 1]] - Vw[F[:, 0]], Vw[F[:, 2]] - Vw[F[:, 0]])
            mid = (Vw[F[:, 0]] + Vw[F[:, 1]] + Vw[F[:, 2]]) / 3
            probe = mid + fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12) * 0.05
            inside = np.array([p.contains(Point(q[0], q[2])) for q in probe[::max(1, len(probe) // 8)]])
            if (inside.mean() > 0.5) == outward: F = F[:, ::-1]
            Nw = np.zeros_like(Vw)
            for kk in range(3): np.add.at(Nw, F[:, kk], np.cross(Vw[F[:, 1]] - Vw[F[:, 0]], Vw[F[:, 2]] - Vw[F[:, 0]]))
            Nw /= np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-12
            # flat-ish shading per edge: duplicate nothing (round shapes look smooth, corners are rare and short)
            geo.add(mat, Vw, Nw, UV.reshape(-1, 2), F)

def prism(cm, poly, ytop, thick):
    """a CLOSED solid: the polygon (holes allowed) from ytop down to ytop - thick"""
    for p in _parts(poly):
        if p.is_empty or p.area < 1e-6: continue
        pts, T = tri_poly(p); n = len(pts)
        top = np.column_stack([pts[:, 0], np.full(n, ytop), pts[:, 1]]); bot = top - [0, thick, 0]
        V = np.concatenate([top, bot]); F = []
        nt = np.cross(top[T[:, 1]] - top[T[:, 0]], top[T[:, 2]] - top[T[:, 0]])
        Tt = np.where((nt[:, 1] < 0)[:, None], T[:, ::-1], T)
        F += Tt.tolist(); F += (Tt[:, ::-1] + n).tolist()
        o = 0
        for ring in _rings(p):
            m = len(ring)
            for j in range(m):
                a, b = o + j, o + (j + 1) % m
                F += [[a, b, n + b], [a, n + b, n + a]]
            o += m
        F = np.array(F)
        # side walls: make them face out (closed solid -> fix the side faces by the volume sign of the whole thing)
        vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
        nside = len(F) - 2 * len(Tt)
        sides = F[2 * len(Tt):]
        # orient each side quad by its own outward test
        P2 = p
        fixed = []
        for f in sides:
            fn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); mid = (V[f[0]] + V[f[1]] + V[f[2]]) / 3
            q = mid + fn / (np.linalg.norm(fn) + 1e-12) * 0.02
            fixed.append(f[::-1] if P2.contains(Point(q[0], q[2])) else f)
        F = np.concatenate([F[:2 * len(Tt)], np.array(fixed)])
        cm.add(V, F)

def prism_geo(geo, poly, ytop, thick, top="plank", side="wood", bottom="wood_dk", tile=4.0, side_tile=2.0, uv_rot=0.0):
    flat_poly(geo, top, poly, ytop, tile, True, uv_rot)
    flat_poly(geo, bottom, poly, ytop - thick, tile, False, uv_rot)
    poly_walls(geo, side, poly, ytop - thick, ytop, side_tile)

def box_solid(cm, c, ax, half):
    """a closed oriented box"""
    c = np.asarray(c, float); ax = [np.asarray(a, float) for a in ax]
    V = np.array([c + ax[0] * sx * half[0] + ax[1] * sy * half[1] + ax[2] * sz * half[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    cm.add(V, orient_closed(V, F))

def geo_solid(cm, geo):
    """add a Geo that is already closed (e.g. capped sweeps) to a collider"""
    V, F = geo.tris(); cm.add(V, orient_closed(V, F) if len(F) else F)

def closed_edges(V, F):
    P = np.round(np.asarray(V), 4); u, inv = np.unique(P, axis=0, return_inverse=True); G = inv.reshape(-1)[np.asarray(F)]
    D = {}
    for a, b, c in G:
        for x, y in ((a, b), (b, c), (c, a)): D[(x, y)] = D.get((x, y), 0) + 1
    return sum(1 for (x, y) in D if (y, x) not in D)

MATS.update({
    "sunplank": dict(base="own_sunplank_c", normal="own_sunplank_n", emis="own_sunplank_c", tint=(1.0, 0.96, 0.9), glow=(1.0, 0.85, 0.6), strength=0.32, rough=0.75, ns=1.0),
    "sunwood": dict(base="own_sunwood_c", normal="own_sunwood_n", emis="own_sunwood_c", tint=(1.0, 0.95, 0.9), glow=(1.0, 0.82, 0.55), strength=0.28, rough=0.7, ns=1.0),
    "sunwood_dk": dict(base="own_sunwood_c", normal="own_sunwood_n", tint=(0.55, 0.42, 0.38), rough=0.8, ns=1.0),
    "siding": dict(base="own_siding_c", normal="own_siding_n", emis="own_siding_c", tint=(1.0, 0.95, 0.88), glow=(1.0, 0.8, 0.55), strength=0.3, rough=0.78, ns=1.0),
    "shingle": dict(base="own_shingle_c", normal="own_shingle_n", emis="own_shingle_c", tint=(1.0, 0.92, 0.9), glow=(1.0, 0.7, 0.5), strength=0.22, rough=0.7, ns=1.2),
    "window": dict(base="own_window_c", emis="own_window_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.4, rough=0.3, unlit_like=True),
    "banner": dict(base="own_banner_c", emis="own_banner_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=1.6, rough=0.8, double=True),
    "sky_gold": dict(base="own_sky_gold", emis="own_sky_gold", tint=(1, 1, 1), glow=(1, 1, 1), strength=1.0, rough=1.0, double=True),
    "bark_warm": dict(base="own_sunbark_c", normal="own_bark_n", emis="own_sunbark_c", tint=(1.0, 0.95, 0.9), glow=(1.0, 0.8, 0.55), strength=0.3, rough=0.82, ns=1.0),
})
