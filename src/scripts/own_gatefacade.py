"""v11h THE FRONT DOOR (owner: "the front of this tree looks really bad"): the bark has a big square hole round the front
gate's round-topped tunnel, so you saw flat dark lining panels in its upper corners and down its sides.  Here:
  - a bark FACADE fills that square hole round the arch (a patch of the trunk's own cylinder, r 57.2 m, with our bark +
    cyan veins), so only the round doorway is open;
  - big twisting ROOTS grow up both sides and meet over the arch (a gothic root arch), with smaller roots braided along them,
    glowing vein lines on them, seed lanterns hanging from the top and moss tufts - they also hide every seam;
  - the solid: the facade (a thick closed shell) + the root feet you could walk into.
World space (placed at the origin).  usage: bvenv/bin/python own_gatefacade.py  -> meshy/v3/own_gatefacade.glb + _col"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from shapely.geometry import Polygon, Point
AZ = 77.5; a = math.radians(AZ); U = np.array([math.cos(a), 0, math.sin(a)]); S = np.array([-math.sin(a), 0, math.cos(a)])
RF = 57.2                    # the facade's radius (the bark round the hole sits at ~55-58)
HW, H = 9.0, 18.0            # the tunnel's arch (own_tunnel.py)
FR = 10.6                    # outside of the arch frame (half width at the foot) - the facade stops there
def P(lat, h, r=RF):
    """(sideways, height, radius) -> world, on the trunk's cylinder (lat measured along the curve)"""
    th = a + lat / r; return np.array([r * math.cos(th), h, r * math.sin(th)])
def arch_out(lat):
    """the arch frame's outer outline: straight sides to H - HW, a round top (radius FR) above"""
    if abs(lat) >= FR: return -1e9
    return (H - HW) + math.sqrt(max(0.0, FR * FR - lat * lat)) * (HW + 1.4) / FR
vis = Geo(); col = ColMesh(); sol = Geo()
# ------------------------------------------------ the facade: a grid over the hole, cells inside the arch left out
LATS = np.linspace(-15.5, 15.5, 63); HS = np.linspace(-0.6, 29.0, 60)
keep = lambda lat, h: h > arch_out(lat) + 0.05 or abs(lat) > FR + 0.05
Vf, Ff, UVf = [], [], []
idx = {}
for i, h in enumerate(HS):
    for j, lat in enumerate(LATS):
        idx[i, j] = len(Vf); Vf.append(P(lat, h) + U * (0.35 * math.sin(lat * 0.9) * math.sin(h * 0.7)))   # (a little relief)
        UVf.append([lat / 6.0, h / 6.0])
for i in range(len(HS) - 1):
    for j in range(len(LATS) - 1):
        cl, ch = (LATS[j] + LATS[j + 1]) / 2, (HS[i] + HS[i + 1]) / 2
        if not keep(cl, ch): continue
        q = [idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]]
        Ff += [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]
Vf = np.array(Vf); Ff = np.array(Ff); UVf = np.array(UVf)
nrm = np.cross(Vf[Ff[:, 1]] - Vf[Ff[:, 0]], Vf[Ff[:, 2]] - Vf[Ff[:, 0]])
if (nrm @ U).mean() < 0: Ff = Ff[:, ::-1]                                  # faces out (towards someone arriving)
vis.add("bark", Vf, vertex_normals(Vf, Ff), UVf, Ff)
# its solid: the same patch + a copy 1.2 m further in + walls round the edge (closed)
Vb = Vf - (Vf * [1, 0, 1]) / np.linalg.norm(Vf * [1, 0, 1], axis=1, keepdims=True) * 1.2
Vc = np.concatenate([Vf, Vb]); n = len(Vf); Fc = list(Ff) + list(Ff[:, ::-1] + n)
from collections import Counter
E = Counter();
for f in Ff:
    for k in range(3): E[(f[k], f[(k + 1) % 3])] += 1
for (p0, p1), c in E.items():
    if (p1, p0) not in E: Fc += [[p1, p0, p0 + n], [p1, p0 + n, p1 + n]]
col.add(Vc, np.array(Fc))
# ------------------------------------------------ the roots: a gothic arch of roots over the doorway, braided smaller roots
rng = np.random.default_rng(12)
def root(pts_lh, r0, r1, mat="bark", out=1.2, wob=0.5, glow=True, solid_below=0.0):
    """a root along (lat, h) points on the facade, standing `out` metres proud of it; thickness r0 -> r1"""
    L = []
    for t in np.linspace(0, 1, 46):
        lat = np.interp(t, np.linspace(0, 1, len(pts_lh)), [p[0] for p in pts_lh]); h = np.interp(t, np.linspace(0, 1, len(pts_lh)), [p[1] for p in pts_lh])
        L.append(P(lat + wob * math.sin(t * 9 + r0), h, RF + out + wob * 0.6 * math.sin(t * 7 + 1.3)))
    L = np.array(L)
    for _ in range(3): L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
    rad = lambda i: r0 + (r1 - r0) * (i / (len(L) - 1))
    prof = [(math.cos(2 * math.pi * k / 10), math.sin(2 * math.pi * k / 10)) for k in range(10)]
    T_, S_, U_ = frames(L)
    Pg = np.array([[L[i] + (S_[i] * c + U_[i] * s) * rad(i) * (1 + 0.12 * math.sin(3 * k + i * 0.4)) for k, (c, s) in enumerate(prof)] for i in range(len(L))])
    Pg = np.concatenate([Pg, Pg[:, :1]], 1)
    lu = arclen(L[:, None, :], 0)[:, 0]
    UV = np.stack(np.broadcast_arrays(lu[:, None] / 4.0, np.linspace(0, 1, 11)[None, :] * 2 * math.pi * (r0 + r1) / 2 / 4.0), -1)
    grid(vis, mat, Pg, UV, flip=True)
    if glow:      # a glowing vein running along the root's outer side
        vein = L + U * 0 + np.array([(S_[i] * 0.3 + U_[i] * 0.95) * rad(i) for i in range(len(L))])
        sweep(vis, "glow_cyan", vein[3:-3], circle(0.07, 4), tile=(2.0, 1.0))
    if solid_below > 0:                   # the part near the ground you could walk into: a closed tube
        sub = L[L[:, 1] < solid_below]
        if len(sub) > 2:
            g2 = Geo(); sweep(g2, "x", sub, circle(r0 * 0.9, 8), cap=True); col.add_geo(g2)
    return L
# the two great roots: from the ground at the sides, up round the arch, crossing over its top
RL = root([(-15.0, -0.5), (-14.2, 6), (-13.4, 13), (-11.2, 20.5), (-6.0, 25.5), (2.0, 27.6), (9.5, 27.0)], 2.2, 0.9, out=1.6, solid_below=6.0)
RR = root([(15.2, -0.5), (14.0, 6), (13.6, 13), (11.0, 20.0), (5.5, 25.0), (-2.5, 27.0), (-9.8, 26.6)], 2.1, 0.85, out=1.5, solid_below=6.0)
# braided smaller roots hugging the arch frame
root([(-12.2, -0.4), (-12.0, 8), (-11.6, 14), (-9.0, 19.5), (-4.0, 22.5), (0.5, 23.2)], 0.9, 0.35, out=0.9, wob=0.35, solid_below=4.0)
root([(12.3, -0.4), (12.1, 8), (11.7, 14), (9.2, 19.2), (4.2, 22.3), (-0.6, 23.0)], 0.9, 0.35, out=0.9, wob=0.35, solid_below=4.0)
root([(-16.5, 2.0), (-15.6, 10), (-14.8, 18), (-12.0, 26), (-7.0, 29.5)], 1.0, 0.4, out=0.7, wob=0.4, glow=False)
root([(16.6, 1.5), (15.9, 10), (15.0, 18), (12.5, 25.5), (8.0, 29.0)], 1.0, 0.4, out=0.7, wob=0.4, glow=False)
# little tendrils curling off the big roots
for k in range(10):
    side = -1 if k % 2 else 1; h0 = 4 + k * 2.3
    lat0 = side * (13.6 - 0.15 * k)
    root([(lat0, h0), (lat0 + side * 1.6, h0 + 1.4), (lat0 + side * 2.3, h0 + 0.6)], 0.32, 0.08, out=1.9, wob=0.15, glow=False)
# seed lanterns hanging from where the roots cross, and over the doorway
for lat, hh, L_ in ((-3.5, 26.2, 4.0), (2.8, 26.5, 5.5), (-7.5, 23.5, 3.0), (7.2, 23.2, 3.4), (0.0, 26.8, 7.0)):
    top = P(lat, hh, RF + 2.6); bot = top - [0, L_, 0]
    sweep(vis, "rope", np.array([top, bot]), circle(0.05, 4), tile=(1.0, 0.3))
    c = bot - [0, 0.55, 0]
    rings = np.array([[c + np.array([math.cos(t) * rr, dy, math.sin(t) * rr]) for t in np.linspace(0, 2 * math.pi, 11)] for dy, rr in ((0.5, 0.05), (0.42, 0.3), (0.1, 0.45), (-0.3, 0.38), (-0.55, 0.12), (-0.62, 0.02))])
    grid(vis, "glow_gold", rings, np.stack(np.broadcast_arrays(np.linspace(0, 1, 11)[None, :], np.linspace(0, 1, 6)[:, None]), -1), flip=False)
# moss tufts on the root tops
for k in range(22):
    lat = rng.uniform(-14, 14); h = rng.uniform(16, 28)
    if h < arch_out(lat) + 2: continue
    c = P(lat, h, RF + 2.2)
    rings = np.array([[c + np.array([math.cos(t) * rr, dy, math.sin(t) * rr]) for t in np.linspace(0, 2 * math.pi, 9)] for dy, rr in ((0.35, 0.02), (0.25, 0.4), (0.0, 0.6), (-0.15, 0.3))])
    grid(vis, "moss", rings, np.stack(np.broadcast_arrays(np.linspace(0, 1, 9)[None, :], np.linspace(0, 1, 4)[:, None]), -1), flip=False)
write_visual("own_gatefacade", vis)
V, F = col.arrays(); F = orient_closed(V, F); write_col("own_gatefacade", V, F)
print("own_gatefacade", vis.count(), "tris; solid", len(F))
