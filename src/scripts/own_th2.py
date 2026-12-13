"""v11 THE TREEHOUSE (second pass, the owner's words: "needs to match the quality of the rest of the build... look AAA" and
"looks a little weird with all that empty space under it").  Built in Blender's python, all our own geometry:

 A STACKED PAGODA VILLAGE round the Heartwood (the lift tower) - no stilts, no empty space under anything:
   T0  ground ring of houses r 8.4-21, flared pagoda roof, a covered veranda all round, three passages in (the front one
       leads to the lift door; the climb's hatch is right outside it)
   T1  houses r 8.4-17.6 standing on T0's roof, wraparound balcony to r 20.3 under their own roof
   T2  houses r 8.4-14.4, balcony to r 17.1
   T3  a ring of small rooms r 8.4-11.4 with a balcony, carrying the LOOKOUT (+35.5 m): a two-tier pagoda pavilion, the sign
   The SUN STAIR (a spiral walkway) climbs the open, lantern-lit atrium between the tower and the houses; at every level a
   passage leads out through the houses to that level's balcony.  The SKY BRIDGE runs from the Lookout over the crown's rim
   to the GLYDE POINT (jump off and glyde).
 Detail: bevelled timber framing, deep window frames with mullions, shutters and flower boxes, arched doors with lamps, shingle
 courses on concave pagoda roofs with upturned eaves, carved hip ribs ending in hooks with lanterns, gable dormers, hanging
 vines, string lights, banners, potted plants.  Shading: ambient occlusion baked into the vertex colours (x a warm tint per house).
 Solid: closed prisms / boxes / swept blocks only.
usage: bvenv/bin/python own_th2.py      -> own_treehouse(.glb,_col.glb), own_th_door(.glb,_col.glb), own_sky_gold.glb, own_treehouse.json"""
import bpy  # noqa  (mathutils for the AO bake)
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
from own_poly import *
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.affinity import rotate as srot
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import own_kit as KIT          # v11c: windows, doors, balusters, posts, bulbs, seats, sign - modelled in Blender

F0 = CF
R_IN, R_CORE = 3.65, 4.6
RAMP_R0, RAMP_R1, RAMP_AZ0, RAMP_RISE = R_CORE, 8.0, 110.0, 13.5
WALL_IN = 8.4
DOOR_AZ, DOOR_HW, DOOR_H = 90.0, 1.6, 3.9
LOOK_H, LOOK_R = 35.5, 15.5
BRIDGE_AZ, GP_R, GP_RAD = 70.0, 75.0, 6.5
RAIL_H = 1.1
ALLEY_HW = 1.9
TIERS = [
    dict(k=0, H=0.0, R=21.0, Hw=7.0, top=9.0, r_top=17.6, r_e=24.6, h_e=6.3, bal=None, alleys=[90.0, 30.0, 215.0]),
    dict(k=1, H=9.0, R=17.6, Hw=6.6, top=18.0, r_top=14.4, r_e=21.6, h_e=15.1, bal=20.3, alleys=[]),
    dict(k=2, H=18.0, R=14.4, Hw=6.4, top=27.0, r_top=11.4, r_e=18.2, h_e=24.0, bal=17.1, alleys=[]),
    dict(k=3, H=27.0, R=11.4, Hw=LOOK_H - 0.6 - 27.0 + 0.05, top=LOOK_H, r_top=None, r_e=None, h_e=None, bal=14.1, alleys=[]),
]
def ramp_h(az): return (az - RAMP_AZ0) / 360.0 * RAMP_RISE
def ramp_az(h): return RAMP_AZ0 + h / RAMP_RISE * 360.0
for T in TIERS[1:]: T["alleys"] = [ramp_az(T["H"]) % 360]           # the passage out to each balcony is where the stair meets it
RAMP_END = ramp_az(LOOK_H)
rng = np.random.default_rng(2612)
def P(az, r, h): return polar(az, r, F0 + h)
def U(*v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)
UP = np.array([0, 1.0, 0])

vis = Geo(); cm = ColMesh(); SID = "siding"
# ------------------------------------------------------------------ every vertex remembers a tint (x the baked AO later)
CUR = np.array([1.0, 1.0, 1.0])
_orig_add = Geo.add
def _add(self, mat, V, N, UV, F, UV1=None):
    _orig_add(self, mat, V, N, UV, F, UV1)
    self.parts[mat].setdefault("T", []).append(np.tile(CUR, (len(np.asarray(V, float).reshape(-1, 3)), 1)))
Geo.add = _add
def tint(c): global CUR; CUR = np.asarray(c, float)
def kit_add(g, piece, c, n, xax=None):
    """bake a kit piece in: its x -> xax (default: along the wall), y -> up, z -> n (out of the wall)"""
    c = np.asarray(c, float); n = U(*n)
    xax = U(*np.cross(UP, n)) if xax is None else U(*xax)
    up = U(*np.cross(n, xax)); M = np.column_stack([xax, up, n])
    for m, (V, N, UVk, F) in piece.items(): g.add(m, V @ M.T + c, N @ M.T, UVk, F)

def fix(g, mat, want):
    p = g.parts[mat]; N = p["N"][-1]; V = p["V"][-1]
    w = want(V) if callable(want) else np.broadcast_to(np.asarray(want, float), V.shape)
    if np.mean(np.einsum("ij,ij->i", N, w)) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -N
outward = lambda V: V * [1, 0, 1]

# ================================================================== small parts (bevelled)
def bbox(g, mat, c, ax, half, bev=0.04, tile=1.5, col=False):
    """a bevelled box: centre c, axes ax = (x, y, z) unit vectors, half sizes"""
    c = np.asarray(c, float); a0, a1, a2 = [np.asarray(a, float) for a in ax]
    bev = min(bev, half[0] * 0.45, half[1] * 0.45)
    if min(half[0], half[1]) < 0.04:             # tiny pieces: a plain box (12 triangles) - the bevel would not be seen
        box_geo(g, mat, c, [a0, a1, a2], half, tile=tile)
        if col: box_solid(cm, c, [a0, a1, a2], half)
        return
    sweep(g, mat, np.array([c - a2 * half[2], c + a2 * half[2]]), rounded_rect(2 * half[0], 2 * half[1], bev, seg=1), tile=(tile, tile), cap=True,
          ups=np.array([a1, a1]))
    if col: box_solid(cm, c, [a0, a1, a2], half)
def beam(g, mat, p0, p1, w=0.25, h=0.3, up=UP, bev=0.05, tile=2.0, col=False):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); t = U(*(p1 - p0)); u = np.asarray(up, float)
    if abs(np.dot(u, t)) > 0.95: u = np.cross(t, [1, 0, 0]) if abs(t[0]) < 0.9 else np.cross(t, [0, 0, 1])
    u = U(*(u - t * np.dot(u, t))); s = np.cross(u, t)
    bbox(g, mat, (p0 + p1) / 2, [s, u, t], [w / 2, h / 2, np.linalg.norm(p1 - p0) / 2], bev, tile, col)
def post(g, p0, h, w=0.24, mat="sunwood", col=True, face=None):
    p0 = np.asarray(p0, float)
    nf = np.array([0, 0, 1.0]) if face is None else U(*(np.asarray(face, float) * [1, 0, 1]))
    kit_add(g, KIT.column(round(float(h), 2), round(float(w), 2)), p0, nf)
    if col: box_solid(cm, p0 + UP * h / 2, [U(*np.cross(UP, nf)), nf, UP], [w / 2, w / 2, h / 2])

def lantern(g, p, s=1.0, hang=0.0):
    """v11b: the treehouse's OWN light - a paper lantern (round or tall, amber / rose / pale) on bamboo ribs with carved caps
    (the build's seed lanterns are everywhere else; nothing here reuses them)"""
    p = np.asarray(p, float); kind = int(rng.integers(0, 3)); mat = ["paper_a", "paper_b", "paper_c"][int(rng.integers(0, 3))]
    if hang > 0: sweep(g, "rope", np.array([p + [0, 0.42 * s, 0], p + [0, 0.42 * s + hang, 0]]), circle(0.015, 3), tile=(0.5, 0.3))
    prof = [(0.06, 0.4), (0.22, 0.34), (0.31, 0.18), (0.33, 0.0), (0.31, -0.18), (0.22, -0.34), (0.06, -0.4)] if kind != 1 else \
           [(0.06, 0.5), (0.17, 0.44), (0.22, 0.25), (0.23, 0.0), (0.22, -0.25), (0.17, -0.44), (0.06, -0.5)]
    if kind == 2: prof = [(r * 1.15, y * 0.8) for r, y in prof]
    m = 10; A = np.linspace(0, 2 * math.pi, m + 1)
    Pq = np.array([[p + np.array([r * math.cos(a), y, r * math.sin(a)]) * s for a in A] for r, y in prof])
    UV = np.stack(np.broadcast_arrays(np.linspace(0, 1, m + 1)[None, :], np.linspace(1, 0, len(prof))[:, None]), -1)
    t0 = CUR.copy(); tint([1, 1, 1]); grid(g, mat, Pq, UV); fix(g, mat, lambda V: V - p); tint(t0)
    for y in (prof[0][1], prof[-1][1]):
        q = p + UP * y * s
        sweep(g, "sunwood_dk", np.array([q - UP * 0.03 * s, q + UP * 0.03 * s]), circle(0.09 * s, 6), tile=(1, 1), cap=True)
    sweep(g, "glow_gold", np.array([p + UP * (prof[-1][1] - 0.03) * s, p + UP * (prof[-1][1] - 0.16) * s]), circle(0.02 * s, 3), tile=(1, 1), cap=True)

def railing(g, pts, h=RAIL_H, every=1.9, col=True, balusters=True):
    """posts + top rail + bottom rail + balusters + a gold glow line; solid = one closed block per segment"""
    pts = np.asarray(pts, float)
    if len(pts) < 2: return
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    if L[-1] < 0.4: return
    sweep(g, "sunwood", pts + UP * h, HANDRAIL, tile=(2.0, 1.0), cap=True)
    sweep(g, "sunwood", pts + UP * 0.16, BOTRAIL, tile=(2.0, 1.0), cap=True)
    sweep(g, "glow_gold", pts + UP * (h + 0.068), circle(0.02, 4), tile=(3.0, 1.0))
    n = max(1, int(round(L[-1] / every)))
    closed = np.linalg.norm(pts[0] - pts[-1]) < 0.05
    def at(s_): return np.array([np.interp(s_, L, pts[:, i]) for i in range(3)])
    def tang(s_):
        a_, b_ = at(max(0.0, s_ - 0.05)), at(min(L[-1], s_ + 0.05)); d_ = (b_ - a_) * [1, 0, 1]
        return U(*np.cross(d_, UP)) if np.linalg.norm(d_) > 1e-6 else np.array([0, 0, 1.0])
    for k in range(n if closed else n + 1):
        sk = L[-1] * k / n
        kit_add(g, KIT.newel(round(h + 0.22, 2)), at(sk), tang(sk))
    if balusters:
        nb = int(L[-1] / 0.46)
        for k in range(1, nb):
            if abs(((L[-1] * k / nb) / (L[-1] / n) + 0.5) % 1.0 - 0.5) * (L[-1] / n) < 0.16: continue      # (no baluster inside a post)
            sk = L[-1] * k / nb
            kit_add(g, KIT.baluster(round(h - 0.26, 2)), at(sk) + UP * 0.2, tang(sk))
    if col:
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a; Ld = np.linalg.norm(d)
            if Ld < 1e-3: continue
            t = d / Ld; s_ = U(*np.cross(UP, t)); u = np.cross(t, s_)
            box_solid(cm, (a + b) / 2 + u * h / 2, [t, u, s_], [Ld / 2 + 0.05, h / 2, 0.09])

HANDRAIL = [(-0.07, -0.05), (0.07, -0.05), (0.07, -0.005), (0.058, 0.03), (0.034, 0.05), (-0.034, 0.05), (-0.058, 0.03), (-0.07, -0.005)]
BOTRAIL = [(-0.055, -0.05), (0.055, -0.05), (0.055, 0.02), (0.035, 0.05), (-0.035, 0.05), (-0.055, 0.02)]
def leaves(g, c, r=0.45, n=5, col=(0.55, 0.85, 0.45)):
    """a little clump of foliage (low-poly blobs) + a few glowing flowers"""
    c = np.asarray(c, float); t0 = CUR.copy(); tint(col)
    for k in range(n):
        q = c + np.array([rng.uniform(-r, r), rng.uniform(0, r * 0.7), rng.uniform(-r, r)]) * 0.8
        s_ = rng.uniform(0.18, 0.32) * r / 0.45
        pts = np.array([[q[0] + s_ * math.cos(a) * math.cos(b), q[1] + s_ * 0.8 * math.sin(b), q[2] + s_ * math.sin(a) * math.cos(b)]
                        for b in (-0.9, 0.0, 0.9) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)])
        pts = np.concatenate([pts, [q + [0, s_ * 0.8, 0], q - [0, s_ * 0.8, 0]]])
        F = []
        for i in range(2):
            for j in range(6):
                a_, b_ = i * 6 + j, i * 6 + (j + 1) % 6; F += [[a_, b_, b_ + 6], [a_, b_ + 6, a_ + 6]]
        for j in range(6): F += [[12 + j, 12 + (j + 1) % 6, 18], [(j + 1) % 6, j, 19]]
        F = np.array(F); g.add("leaf", pts, vertex_normals(pts, F), pts[:, [0, 2]] / 0.5, F); fix(g, "leaf", lambda V: V - q)
    tint(t0)
    for k in range(2):
        q = c + np.array([rng.uniform(-r, r), r * 0.6 + rng.uniform(0, 0.15), rng.uniform(-r, r)]) * 0.7
        sweep(g, rng.choice(["glow_pink", "glow_cyan", "glow_gold"]), np.array([q, q + [0, 0.08, 0]]), circle(0.07, 5), tile=(1, 1), cap=True)

def vine(g, p0, length=2.2, wiggle=0.25):
    p0 = np.asarray(p0, float); pts = []
    ph = rng.uniform(0, 6)
    for f in np.linspace(0, 1, 7): pts.append(p0 + [wiggle * math.sin(ph + f * 5) * f, -length * f, wiggle * math.cos(ph + f * 4) * f])
    pts = np.array(pts); t0 = CUR.copy(); tint((0.5, 0.8, 0.45))
    sweep(g, "leaf", pts, circle(0.035, 3), tile=(1, 1))
    for q in pts[1::1]:
        a = rng.uniform(0, 2 * math.pi); d = np.array([math.cos(a), 0, math.sin(a)])
        Q = np.array([q, q + d * 0.22 + [0, 0.06, 0], q + d * 0.34 - [0, 0.1, 0], q + d * 0.12 - [0, 0.16, 0]])
        g.add("leaf_d", Q, np.tile(U(*np.cross(d, UP)), (4, 1)), np.array([[0, 0], [0.5, 0.2], [1, 0], [0.5, -0.2]]), np.array([[0, 1, 2], [0, 2, 3]]))
    tint(t0)

def string_lights(g, a, b, sag=0.6, n=9):
    a = np.asarray(a, float); b = np.asarray(b, float)
    pts = np.array([a * (1 - f) + b * f - UP * sag * math.sin(math.pi * f) for f in np.linspace(0, 1, 12)])
    sweep(g, "iron", pts, circle(0.009, 4), tile=(1, 1))
    for f in np.linspace(0, 1, n + 2)[1:-1]:
        q = a * (1 - f) + b * f - UP * sag * math.sin(math.pi * f)
        kit_add(g, KIT.bulb(0 if rng.random() < 0.75 else 1), q, U(*((b - a) * [1, 0, 1])) if np.linalg.norm((b - a) * [1, 0, 1]) > 1e-6 else [0, 0, 1.0])

def banner(g, top, n_dir, w=1.6, h=4.2):
    top = np.asarray(top, float); n = U(*n_dir); s = U(*np.cross(UP, n))
    rows = 8; Pb = []
    for i in range(rows + 1):
        f = i / rows; sway = 0.12 * math.sin(f * 2.4)
        Pb.append([top + s * (w / 2) * c - UP * h * f + n * sway * (1 - 0.3 * c * c) for c in (-1, -0.5, 0, 0.5, 1)])
    Pb = np.array(Pb); Pb[-1, 2] += -UP * 0.5; Pb[-1, 1] += -UP * 0.25; Pb[-1, 3] += -UP * 0.25
    UV = np.stack(np.broadcast_arrays(np.linspace(0, 1, 5)[None, :], (1 - np.linspace(0, 1, rows + 1))[:, None]), -1)
    t0 = CUR.copy(); tint([1, 1, 1]); grid(g, "banner", Pb, UV); fix(g, "banner", n); tint(t0)
    sweep(g, "sunwood_dk", np.array([top - s * (w / 2 + 0.18), top + s * (w / 2 + 0.18)]) + UP * 0.05, circle(0.06, 6), tile=(1.0, 0.5), cap=True)
    for sg in (-1, 1): sweep(g, "glow_gold", np.array([top + s * sg * (w / 2 + 0.18) + UP * 0.05, top + s * sg * (w / 2 + 0.3) + UP * 0.05]), circle(0.08, 6), tile=(1, 1), cap=True)

def win(g, c, n, t, w, h, shutters=False, box=False, frame=True, glass="window"):
    """v11c: a kit window (own_kit.window) set on the wall face c (n = out of the wall): moulded casing, reveal linings, the glass
    6.5 cm proud inside them, glazing bars, sill + cornice (+ corbels / swung-open shutters); a flower box under some"""
    c = np.asarray(c, float); n = U(*n)
    kind = "int" if not frame else ("stained" if glass == "stained" else "ext")
    corb = kind == "ext" and not box and not shutters and rng.random() < 0.5
    kit_add(g, KIT.window(round(float(w), 2), round(float(h), 2), kind, shutters=bool(shutters), corbels=bool(corb)), c, n)
    if box: prop("flowerbox", c - UP * (h / 2 + 0.36) + n * 0.24, n, solid=False)
    return
def win_old(g, c, n, t, w, h, shutters=False, box=False, frame=True, glass="window"):
    c = np.asarray(c, float); n = U(*n); t = U(*t)
    q = c + n * 0.03
    Q = np.array([q - t * w / 2 - UP * h / 2, q + t * w / 2 - UP * h / 2, q + t * w / 2 + UP * h / 2, q - t * w / 2 + UP * h / 2])
    t0 = CUR.copy(); tint([1, 1, 1])
    g.add(glass, Q, np.tile(n, (4, 1)), np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), np.array([[0, 1, 2], [0, 2, 3]])); fix(g, glass, n)
    tint(t0)
    if not frame: return
    fw = 0.11
    for sg in (-1, 1): bbox(g, "sunwood_dk", c + t * sg * (w / 2 + fw) + n * 0.09, [t, UP, n], [fw, h / 2 + fw * 2, 0.11], 0.03, 1.0)
    bbox(g, "sunwood_dk", c + UP * (h / 2 + fw) + n * 0.09, [t, UP, n], [w / 2 + fw * 2, fw, 0.11], 0.03, 1.0)
    bbox(g, "sunwood", c - UP * (h / 2 + 0.07) + n * 0.12, [t, UP, n], [w / 2 + 0.22, 0.06, 0.18], 0.02, 1.0)            # sill
    if shutters:
        for sg in (-1, 1):
            hinge = c + t * sg * (w / 2 + fw * 2) + n * 0.06; d = U(*(t * sg * 0.55 + n * 0.85))
            bbox(g, "shutter", hinge + d * (w / 4), [U(*np.cross(UP, d)), UP, d], [0.035, h / 2 + 0.05, w / 4], 0.015, 0.8)
    if box:
        prop("flowerbox", c - UP * (h / 2 + 0.36) + n * 0.24, n, solid=False)

def door(g, c, n, t, w=1.3, h=2.5, lamp=True):
    """v11c: the kit's arched plank door (own_kit.door) on the wall face c (y = the floor), a lamp beside it"""
    c = np.asarray(c, float); n = U(*n); t = U(*np.cross(UP, n))
    kit_add(g, KIT.door(round(float(w), 2), round(float(h), 2)), c, n)
    if lamp: lantern(g, c + t * (w / 2 + 0.6) + n * 0.42 + UP * (h + 0.2), 0.7, 0.35)
def door_old(g, c, n, t, w=1.3, h=2.5, lamp=True):
    c = np.asarray(c, float); n = U(*n); t = U(*t)
    for k in range(5):
        x = -w / 2 + (k + 0.5) * w / 5
        bbox(g, "sunwood_dk", c + t * x + UP * (h / 2) + n * 0.06, [t, UP, n], [w / 10 - 0.012, h / 2, 0.05], 0.012, 1.0)
    arch = [c + t * (w / 2 + 0.12) * math.cos(a) + UP * (h - 0.35 + 0.55 * math.sin(a)) + n * 0.12 for a in np.linspace(0, math.pi, 9)]
    arch = [c + t * (w / 2 + 0.12) + n * 0.12] + arch + [c - t * (w / 2 + 0.12) + n * 0.12]
    sweep(g, "sunwood", np.array(arch), rounded_rect(0.22, 0.2, 0.05, seg=0), tile=(1.5, 1), cap=True)
    win(g, c + UP * (h - 0.75) + n * 0.08, n, t, 0.42, 0.42, frame=False)
    sweep(g, "glow_gold", np.array([c + t * 0.42 + UP * 1.15 + n * 0.12, c + t * 0.42 + UP * 1.27 + n * 0.12]), circle(0.05, 5), tile=(1, 1), cap=True)
    bbox(g, "sunwood", c + n * 0.3 + UP * 0.05, [t, UP, n], [w / 2 + 0.25, 0.05, 0.3], 0.02, 1.0)          # step
    if lamp: lantern(g, c + t * (w / 2 + 0.55) + n * 0.4 + UP * (h + 0.2), 0.7, 0.35)

# ================================================================== THE HEARTWOOD (lift tower)
def core():
    tint([1, 1, 1])
    ann = disc(0, 0, R_CORE, 96).difference(disc(0, 0, R_IN, 96))
    a = math.radians(DOOR_AZ); d = np.array([math.cos(a), math.sin(a)]); s = np.array([-d[1], d[0]])
    slot = Polygon([tuple(d * 2.0 + s * DOOR_HW), tuple(d * 7.0 + s * DOOR_HW), tuple(d * 7.0 - s * DOOR_HW), tuple(d * 2.0 - s * DOOR_HW)])
    low = ann.difference(slot)
    top = LOOK_H + 12.0
    # the bark (subdivided in height so the AO has vertices to land on)
    for y0, y1, pl in ((0.0, DOOR_H, low),) + tuple((y, min(y + 3.0, top), ann) for y in np.arange(DOOR_H, top, 3.0)):
        poly_walls(vis, "core_wall", pl, F0 + y0, F0 + y1, 3.0)
    prism(cm, low, F0 + DOOR_H, DOOR_H); prism(cm, ann, F0 + top, top - DOOR_H)
    door_c = P(DOOR_AZ, R_CORE + 0.12, 0); t3 = np.array([s[0], 0, s[1]]); n3 = np.array([d[0], 0, d[1]])
    arch = [door_c + t3 * (DOOR_HW + 0.2) * math.cos(th) + UP * (DOOR_H - 0.5 + 0.9 * math.sin(th)) for th in np.linspace(0, math.pi, 13)]
    arch = [door_c + t3 * (DOOR_HW + 0.2)] + arch + [door_c - t3 * (DOOR_HW + 0.2)]
    sweep(vis, "sunwood", np.array(arch), rounded_rect(0.5, 0.4, 0.12, seg=2), tile=(2.0, 1.0), cap=True)
    sweep(vis, "glow_gold", np.array(arch[1:-1]) + n3 * 0.24, circle(0.05, 5), tile=(3.0, 1.0), cap=True)
    for sg in (-1, 1): lantern(vis, door_c + t3 * sg * (DOOR_HW + 0.85) + n3 * 0.45 + UP * (DOOR_H + 0.3), 0.9, 0.4)
    # gold sun medallions on the tower, half-way between the stair's turns
    for a in np.arange(RAMP_AZ0 + 22.5, RAMP_AZ0 + 22.5 + 360 * 3, 45.0):
        hh = ramp_h(a) + 6.75
        if hh > top - 1.5 or hh < DOOR_H + 1.5: continue
        nn = U(*polar(a, 1.0)); tt = U(*np.cross(UP, nn)); c0 = P(a, R_CORE + 0.06, hh)
        disc_ = np.array([c0] + [c0 + (tt * math.cos(q) + UP * math.sin(q)) * 0.42 for q in np.linspace(0, 2 * math.pi, 13)])
        vis.add("glow_gold", disc_, np.tile(nn, (len(disc_), 1)), np.zeros((len(disc_), 2)) + 0.5, np.array([[0, j, j + 1] for j in range(1, 13)])); fix(vis, "glow_gold", nn)
        for q in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            d_ = tt * math.cos(q) + UP * math.sin(q); e_ = tt * -math.sin(q) + UP * math.cos(q)
            tri = np.array([c0 + d_ * 0.5 + e_ * 0.09, c0 + d_ * 0.5 - e_ * 0.09, c0 + d_ * (0.95 if int(q * 6 / math.pi) % 2 else 0.75)])
            vis.add("glow_gold", tri, np.tile(nn, (3, 1)), np.zeros((3, 2)) + 0.5, np.array([[0, 1, 2]])); fix(vis, "glow_gold", nn)
        sweep(vis, "sunwood", np.array([c0 + (tt * math.cos(q) + UP * math.sin(q)) * 0.46 for q in np.linspace(0, 2 * math.pi, 17)]), circle(0.05, 4), tile=(1, 1))
    # carved rings + gold bands round the tower, between the stair's turns
    for hh in np.arange(5.5, top, 4.5):
        ring = np.array([P(az, R_CORE + 0.05, hh) for az in np.linspace(0, 360, 49)])
        sweep(vis, "sunwood", ring, rounded_rect(0.24, 0.34, 0.08, seg=0), tile=(3.0, 1.0))
        sweep(vis, "glow_gold", ring + (ring * [1, 0, 1]) / np.linalg.norm(ring * [1, 0, 1], axis=1, keepdims=True) * 0.13, circle(0.03, 4), tile=(3.0, 1.0))

def lift_door():
    g = Geo(); c2 = ColMesh(); t = np.array([1.0, 0, 0]); n = np.array([0, 0, 1.0]); r = (R_IN + R_CORE) / 2
    w = DOOR_HW + 0.12
    for k in range(7):
        x = -w + (k + 0.5) * (2 * w / 7)
        bbox(g, "sunwood", np.array([x, DOOR_H / 2, r]), [t, UP, n], [w / 7 - 0.02, DOOR_H / 2, 0.13], 0.02, 1.2)
    for yy in (0.6, DOOR_H - 0.7):
        bbox(g, "sunwood_dk", np.array([0, yy, r]), [t, UP, n], [w, 0.12, 0.18], 0.03, 1.0)
        for x in np.linspace(-w + 0.15, w - 0.15, 9):          # iron studs along the bands
            for zz in (1, -1): sweep(g, "iron", np.array([[x, yy, r + zz * 0.18], [x, yy, r + zz * 0.2]]), circle(0.025, 5), tile=(1, 1), cap=True)
    for sg in (-1, 1):
        cc = np.array([sg * 0.72, 2.5, r + 0.19]); ring = np.array([cc + [0.36 * math.cos(a), 0.36 * math.sin(a), 0] for a in np.linspace(0, 2 * math.pi, 17)])
        kit_add(g, KIT.porthole(0.27), cc - [0, 0, 0.12], n)
    sweep(g, "glow_gold", np.array([[-w + 0.1, 1.4, r + 0.2], [w - 0.1, 1.4, r + 0.2]]), circle(0.04, 4), tile=(3, 1), cap=True)
    box_solid(c2, np.array([0, DOOR_H / 2, r]), [t, UP, n], [w, DOOR_H / 2, 0.2])
    write_visual("own_th_door", g); V, F = c2.arrays(); write_col("own_th_door", V, F)

# ================================================================== THE SUN STAIR (spiral walkway in the atrium)
def ramp():
    tint([1, 1, 1])
    A = np.arange(RAMP_AZ0, RAMP_END + 0.01, 2.5)
    T_TOP = 0.45
    tops_i = np.array([P(a, RAMP_R0 - 0.25, ramp_h(a)) for a in A]); tops_o = np.array([P(a, RAMP_R1, ramp_h(a)) for a in A])
    bot_h = np.array([max(-0.05, ramp_h(a) - T_TOP) if ramp_h(a) > 3.6 else -0.05 for a in A])
    bots_i = np.array([P(a, RAMP_R0 - 0.25, b) for a, b in zip(A, bot_h)]); bots_o = np.array([P(a, RAMP_R1, b) for a, b in zip(A, bot_h)])
    rows = np.array([tops_i * (1 - f) + tops_o * f for f in np.linspace(0, 1, 5)]).transpose(1, 0, 2)
    grid(vis, "sunplank", rows, np.stack([arclen(rows, 1) / 4.0, arclen(rows, 0) / 4.0], -1)); fix(vis, "sunplank", [0, 1, 0])
    face = np.array([bots_o, tops_o]).transpose(1, 0, 2)
    grid(vis, "sunwood", face, np.stack([arclen(face, 0) / 3.0, arclen(face, 1) / 3.0], -1)); fix(vis, "sunwood", outward)
    under = np.array([bots_i, bots_o]).transpose(1, 0, 2)
    grid(vis, "sunwood_dk", under, np.stack([arclen(under, 0) / 3.0, arclen(under, 1) / 3.0], -1)); fix(vis, "sunwood_dk", [0, -1, 0])
    edge = tops_o * 1.0 - UP * 0.12
    sweep(vis, "sunwood", edge + (tops_o * [1, 0, 1]) / np.linalg.norm(tops_o * [1, 0, 1], axis=1, keepdims=True) * 0.05, rounded_rect(0.16, 0.3, 0.05, seg=0), tile=(2, 1))
    sweep(vis, "glow_gold", tops_o + (tops_o * [1, 0, 1]) / np.linalg.norm(tops_o * [1, 0, 1], axis=1, keepdims=True) * 0.15 - UP * 0.3, circle(0.04, 4), tile=(3.0, 1.0))
    for a in np.arange(RAMP_AZ0 + 20, RAMP_END - 5, 20.0):            # carved brackets under each stretch
        if ramp_h(a) < 4.5: continue
        b0 = P(a, R_CORE, ramp_h(a) - T_TOP - 1.3); b1 = P(a, RAMP_R1 - 0.3, ramp_h(a) - T_TOP)
        sweep(vis, "sunwood", np.array([b0, P(a, R_CORE + 1.4, ramp_h(a) - T_TOP - 0.5), b1]), rounded_rect(0.22, 0.3, 0.07, seg=0), tile=(2.0, 1.0), cap=True)
    V = []; Fq = []
    for k in range(len(A)): V += [tops_i[k], tops_o[k], bots_o[k], bots_i[k]]
    V = np.array(V)
    for k in range(len(A) - 1):
        o = 4 * k
        for j in range(4):
            a_, b_ = o + j, o + (j + 1) % 4; Fq += [[a_, b_, b_ + 4], [a_, b_ + 4, a_ + 4]]
    Fq += [[0, 2, 1], [0, 3, 2]]; e = 4 * (len(A) - 1); Fq += [[e, e + 1, e + 2], [e, e + 2, e + 3]]
    cm.add(V, orient_closed(V, np.array(Fq)))
    gaps = [ramp_az(T["H"]) for T in TIERS[1:]]
    segs, cur = [], []
    for a in np.arange(RAMP_AZ0 + 4.0, RAMP_END - 1.0, 2.5):
        if any(abs(a - gz) < 15.0 for gz in gaps):
            if len(cur) > 1: segs.append(cur)
            cur = []; continue
        cur.append(P(a, RAMP_R1 - 0.12, ramp_h(a)))
    if len(cur) > 1: segs.append(cur)
    for sg in segs: railing(vis, sg, every=2.2)
    for a in np.arange(RAMP_AZ0 + 380, RAMP_END, 36.0):                  # lanterns hanging from the turn above
        lantern(vis, P(a, RAMP_R1 - 1.0, ramp_h(a) - T_TOP - 1.2), 0.85, 0.7)
    for a in np.arange(RAMP_AZ0 + 30, RAMP_END - 40, 70.0):                # string lights across the atrium
        string_lights(vis, P(a, R_CORE + 0.2, ramp_h(a) + 3.2), P(a + 30, RAMP_R1 + 0.3, ramp_h(a + 30) + 3.4), 0.5, 7)

# ================================================================== a tier: houses, walls, windows, roof, balcony
def roof_prof(T):
    """the concave pagoda roof's profile [(r, h)] from where it meets the next tier down to the upturned eave, with shingle courses"""
    r0, h0, r1, h1 = T["r_top"], T["top"], T["r_e"], T["h_e"]
    out = []
    n = 12
    for i in range(n + 1):
        f = i / n; r = r0 + (r1 - r0) * f
        h = h0 + (h1 - h0) * f - 0.55 * math.sin(math.pi * f) + 0.55 * max(0.0, (f - 0.78) / 0.22) ** 2
        out.append((r, h))
    return out
def roof_at(T, r):
    pr = roof_prof(T); rs = [p[0] for p in pr]; hs = [p[1] for p in pr]
    return float(np.interp(r, rs, hs))

def tier_houses(T):
    """split the ring (minus the passages) into houses; each gets its own front radius, tint and roofline"""
    k = T["k"]; H = T["H"]
    alley_strips = []
    # v11b: every passage is a HALL - a real room you walk through (stair -> room -> balcony); the rest of the ring is houses
    HH = [20.0, 19.0, 22.0, 26.0][k]
    halls = sorted([(az % 360) for az in T["alleys"]])
    houses = []
    for i, ha in enumerate(halls):
        nxt = halls[(i + 1) % len(halls)] + (360 if i == len(halls) - 1 else 0)
        a0, a1 = ha + HH, nxt - HH
        span = a1 - a0; target = [34, 36, 40, 45][k]
        n = max(1, int(round(span / target)))
        cuts = [a0 + span * j / n + (rng.uniform(-3, 3) if 0 < j < n else 0) for j in range(n + 1)]
        for j in range(n): houses.append((cuts[j], cuts[j + 1], False))
        houses.append((ha - HH, ha + HH, True))
    out = []
    for a0, a1, is_hall in houses:
        Rf = (T["R"] + rng.uniform(-0.6, 0.35) if k < 3 else T["R"]) if not is_hall else T["R"]
        pts = [polar(a, WALL_IN, 0)[[0, 2]] for a in np.linspace(a0, a1, 10)]
        # flat front (a chord between the two front corners)
        pts += [polar(a1, Rf, 0)[[0, 2]], polar(a0, Rf, 0)[[0, 2]]]
        poly = Polygon(pts)
        for st in alley_strips: poly = poly.difference(st)
        if poly.geom_type != "Polygon" or poly.area < 4: continue
        out.append(dict(a0=a0, a1=a1, Rf=Rf, poly=poly, hall=is_hall))
    return out

WARM = [(1.0, 0.92, 0.82), (1.05, 0.98, 0.9), (0.92, 0.82, 0.74), (1.08, 0.95, 0.8), (0.96, 0.88, 0.86), (1.02, 1.0, 0.92)]
def house(T, hs, idx):
    k, H = T["k"], T["H"]
    if hs.get("hall"): return hall(T, hs, idx)
    tint(WARM[(idx * 7 + k * 3) % len(WARM)])
    global SID
    SID = ["siding", "siding_b", "siding_c", "siding", "siding_d"][(idx * 3 + k * 2) % 5]
    poly = hs["poly"]
    top_in = T["top"] - 0.5                                   # inner wall runs up to the next floor (the atrium wall)
    front_top = H + T["Hw"] if k == 3 else roof_at(T, hs["Rf"]) - 0.25
    ring = np.array(poly.exterior.coords)[:-1]
    if Polygon(ring).exterior.is_ccw: pass
    m = len(ring)
    for i in range(m):
        a, b = ring[i], ring[(i + 1) % m]
        A3 = np.array([a[0], 0, a[1]]); B3 = np.array([b[0], 0, b[1]]); L_ = np.linalg.norm(B3 - A3)
        if L_ < 0.05: continue
        mid = (A3 + B3) / 2; rmid = math.hypot(mid[0], mid[2]); t = (B3 - A3) / L_
        n = U(*np.cross(t, UP))
        probe = mid + n * 0.05
        if poly.contains(__import__("shapely.geometry", fromlist=["Point"]).Point(probe[0], probe[2])): n = -n
        inner = rmid < WALL_IN + 0.3
        is_front = (not inner) and np.dot(n, U(*mid)) > 0.8 and rmid > hs["Rf"] - 2.0
        y0 = H
        nu = max(1, int(L_ / 1.2))
        cols_ = [A3 + (B3 - A3) * (j / nu) for j in range(nu + 1)]
        def top_at(q):
            if inner: return top_in
            if k == 3: return H + T["Hw"]
            return min(top_in, roof_at(T, math.hypot(q[0], q[2])) - 0.25)
        tops = np.array([top_at(q) for q in cols_]); y1 = float(tops.min())
        # the wall, subdivided ~1.2 m (for the AO), its top following the roof's underside; siding: u along, v up
        nv = max(1, int((tops.max() - y0) / 1.2))
        Pw = np.array([[cols_[j] + UP * (F0 + y0 + (tops[j] - y0) * (i_ / nv)) for j in range(nu + 1)] for i_ in range(nv + 1)])
        UVw = np.stack([np.broadcast_to((np.arange(nu + 1) / nu * L_ / 3.0)[None, :], (nv + 1, nu + 1)), (Pw[..., 1] - F0) / 3.0], -1)
        grid(vis, "plaster" if inner else SID, Pw, UVw); fix(vis, "plaster" if inner else SID, n)
        if L_ < 1.0: continue
        if not inner and not is_front: continue        # v11c: a side wall is shared with the next house: its trim would double the
                                                       # neighbour's (posts / beams on top of each other = flicker); none there
        base = A3 + UP * F0
        # plinth + timber framing (corner posts, floor beam, top plate, braces)
        # (v11c: the beams end INSIDE the corner posts and the posts stop under the top plate - no two faces in one plane)
        bbox(vis, "sunwood_dk", mid + UP * (F0 + y0 + 0.22) + n * 0.06, [t, UP, n], [L_ / 2 - 0.03, 0.22, 0.1], 0.04, 2.0)
        bbox(vis, "sunwood", mid + UP * (F0 + y1 - 0.18) + n * 0.08, [t, UP, n], [L_ / 2 - 0.02, 0.18, 0.12], 0.04, 2.0)
        if y1 - y0 > 5.0: bbox(vis, "sunwood", mid + UP * (F0 + y0 + 3.3) + n * 0.09, [t, UP, n], [L_ / 2 - 0.02, 0.15, 0.13], 0.04, 2.0)
        for e in (A3, B3):
            bbox(vis, "sunwood", e + UP * (F0 + (y0 + y1) / 2 - 0.04) + n * 0.1 - t * np.sign(np.dot(e - mid, t)) * 0.12, [t, UP, n], [0.17, (y1 - y0) / 2 - 0.04, 0.15], 0.05, 1.5)
        # windows (two storeys), a door
        storeys = [y0 + 1.55, y0 + 4.85] if y1 - y0 > 5.6 else [y0 + 1.55]
        nw = max(1, int((L_ - 1.2) / 2.6))
        xs = [(-L_ / 2 + 0.6) + (L_ - 1.2) * (j + 0.5) / nw for j in range(nw)]
        door_x = None
        if (is_front or inner) and L_ > 2.6 and (k == 0 or is_front or rng.random() < 0.35):
            door_x = xs[len(xs) // 2] if len(xs) % 2 else 0.0
        side_wall = not inner and not is_front          # v11c: a wall shared with the next house - nobody sees it, no windows / doors
        if side_wall: storeys = []; door_x = None
        for si, yy in enumerate(storeys):
            if yy + 0.9 > y1 - 0.3: continue
            if inner and si > 0: continue
            for x in (xs[::2] if inner else xs):
                if si == 0 and door_x is not None and abs(x - door_x) < 1.62: continue     # (door surround 0.84 + casing 0.62 + a gap)
                win(vis, mid + t * x + UP * (F0 + yy + 0.1), n, t, 0.95, 1.25, shutters=(is_front and si == 0 and rng.random() < 0.55),
                    box=(is_front and si == 1 and rng.random() < 0.3), glass=("stained" if inner else "window"))
        if door_x is not None:
            door(vis, mid + t * door_x + UP * (F0 + y0), n, t, 1.3, 2.5)
        if is_front and rng.random() < 0.5 and k > 0: prop("pot" if rng.random() < 0.7 else "barrel", mid + t * (L_ / 2 - 0.75) + n * 0.6 + UP * (F0 + y0), n)
    # the solid: the house block (from the floor to the inner wall's top), closed
    prism(cm, poly, F0 + front_top, front_top - H)
    tint([1, 1, 1])

SIGNS = []          # v11c: wayfinding words [file, x, y, z, ry, scale] (placed by the page, only for players up here)
def sign_at(f, p, face, s=0.32):
    face = np.asarray(face, float); SIGNS.append([f] + [round(float(v), 3) for v in p] + [round(math.degrees(math.atan2(face[0], face[2])), 2), s])
FT0 = 0.08          # v11b: the ground tier's wooden floors are real decks, 8 cm proud of the stone (no flat-on-flat flicker)
HALLS0 = []
def tier_floor(T):
    """the floor this tier stands on (T1+) with its balcony ring, rail, veranda posts up to the roof above"""
    k, H = T["k"], T["H"]
    tint([1, 1, 1])
    if k == 0:
        # the veranda round the ground ring (planks on the stone, flush) and the atrium floor
        ver = disc(0, 0, T["r_e"] - 0.3, 128).difference(disc(0, 0, T["R"] - 1.0, 128))
        for hp in HALLS0: ver = ver.difference(hp)
        atr = disc(0, 0, WALL_IN, 96).difference(disc(0, 0, R_IN, 96))
        for pl in (ver, atr):
            prism_geo(vis, pl, F0 + FT0, 0.14, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0, side_tile=1.0)
            prism(cm, pl, F0 + FT0, 0.1)
        sweep(vis, "glow_gold", np.array([P(a, T["r_e"] - 0.27, FT0 - 0.06) for a in np.linspace(0, 360, 145)]), circle(0.025, 4), tile=(3, 1))
        for az in []:
            a = math.radians(az); d = np.array([math.cos(a), math.sin(a)]); s = np.array([-d[1], d[0]])
            flat_poly(vis, "sunplank", Polygon([tuple(d * (WALL_IN - 0.2) + s * ALLEY_HW), tuple(d * T["R"] + s * ALLEY_HW), tuple(d * T["R"] - s * ALLEY_HW), tuple(d * (WALL_IN - 0.2) - s * ALLEY_HW)]).difference(disc(0, 0, WALL_IN + 0.2, 96)), F0 + 0.03, 4.0)
        post_r = T["r_e"] - 1.0
    else:
        bal = T["bal"]
        fl = disc(0, 0, bal, 128).difference(disc(0, 0, RAMP_R1, 96))
        prism_geo(vis, fl, F0 + H, 0.5, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0, side_tile=2.0)
        prism(cm, fl, F0 + H, 0.5)
        sweep(vis, "glow_gold", np.array([P(a, bal + 0.03, H - 0.25) for a in np.linspace(0, 360, 129)]), circle(0.045, 4), tile=(3, 1))
        railing(vis, [P(a, bal - 0.15, H) for a in np.linspace(0, 360, 97)])
        # the atrium edge of this floor: railing except at the stair passage
        ja = T["alleys"][0]; gap = math.degrees(ALLEY_HW / RAMP_R1) + 2
        railing(vis, [P(a, RAMP_R1 + 0.15, H) for a in np.linspace(ja + gap, ja + 360 - gap, 90)])
        # brackets under the balcony + little potted plants + benches of lanterns
        for a in np.arange(0, 360, 360 / max(8, int(2 * math.pi * bal / 4.0))):
            b0 = P(a, T["R"] - 0.2 + 0.0, H - 1.6); b1 = P(a, bal - 0.2, H - 0.5)
            sweep(vis, "sunwood", np.array([b0, P(a, (T["R"] + bal) / 2, H - 0.75), b1]), rounded_rect(0.18, 0.24, 0.05, seg=0), tile=(1.5, 1), cap=True)
        for a in np.arange(rng.uniform(0, 40), 360, 47.0):
            if abs(((a - ja + 180) % 360) - 180) < 12: continue
            prop("pot", P(a, bal - 0.65, H), -polar(a, 1.0), solid=True)
        post_r = bal - 0.45
    # veranda posts holding the roof above (T0..T2) + brackets + lanterns between them
    if k == 3: post_r = T["bal"] - 0.45
    if True:
        n = max(10, int(2 * math.pi * post_r / 4.6))
        for j in range(n):
            a = j * 360.0 / n + 360.0 / n / 2
            if any(abs(((a - az + 180) % 360) - 180) < math.degrees(2.6 / post_r) for az in T["alleys"] + ([95.0] if k == 0 else [])): continue
            hh = (roof_at(T, post_r) - 0.3 - H) if T["r_e"] is not None else (LOOK_H - 0.6 - H)
            post(vis, P(a, post_r, H), hh, 0.3, "sunwood")
            nn = U(*polar(a, 1.0)); top_ = P(a, post_r, H + hh - 0.05)
            for sg in (-1, 1):
                tt = U(*np.cross(UP, nn)) * sg
                sweep(vis, "sunwood", np.array([top_ - UP * 0.9 + tt * 0.06, top_ - UP * 0.25 + tt * 0.5, top_ + tt * 0.85]), rounded_rect(0.14, 0.18, 0.04, seg=1), tile=(1, 1), cap=True)
            lantern(vis, P(a + 180.0 / n, post_r, H + hh - 1.2), 0.75, 0.55)

def tier_roof(T, house_list):
    if T["r_e"] is None: return
    tint([1, 1, 1])
    pr = roof_prof(T); n = 121
    A = np.linspace(0, 360, n)
    # shingle courses: the profile becomes a stepped (lapped) surface; one band per course
    rows = []
    for i in range(len(pr) - 1):
        (ra, ha), (rb, hb) = pr[i], pr[i + 1]
        rows.append((ra, ha)); rows.append((rb, hb + 0.07))                 # each course ends in a 7 cm lip
    rows.append(pr[-1])
    for i in range(0, len(rows) - 1, 2):
        (ra, ha), (rb, hb) = rows[i], rows[i + 1]
        Pr = np.array([[P(a, r, h) for a in A] for r, h in ((ra, ha), (rb, hb))])
        UV = np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * rb / 3.0, n)[None, :], (2, n)),
                       np.broadcast_to(np.array([[i * 0.4], [i * 0.4 + math.hypot(rb - ra, hb - ha) / 3.0]]), (2, n))], -1)
        grid(vis, "shingle", Pr, UV); fix(vis, "shingle", lambda V: V * [1, 0, 1] + [0, 9.0, 0])
        # the lip (vertical 7 cm drop to the next course)
        (rc, hc) = rows[i + 2] if i + 2 < len(rows) else (rb, hb - 0.07)
        Lp = np.array([[P(a, r, h) for a in A] for r, h in ((rb, hb), (rb, hb - 0.07))])
        grid(vis, "shingle", Lp, np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * rb / 3.0, n)[None, :], (2, n)), np.broadcast_to(np.array([[0.0], [0.03]]), (2, n))], -1))
        fix(vis, "shingle", outward)
    # soffit (underside) from the eave back to the walls, the eave fascia + its gold line + the tier's banners
    re, he = T["r_e"], T["h_e"]
    rr_ = np.linspace(re + 0.02, T["r_top"], 8)
    Sf = np.array([[P(a, r, roof_at(T, r) - 0.25) for a in A] for r in rr_])
    grid(vis, "sunwood_dk", Sf, np.stack([Sf[..., 0] / 3, Sf[..., 2] / 3], -1)); fix(vis, "sunwood_dk", [0, -1, 0])
    eave = np.array([P(a, re + 0.05, he + 0.55 - 0.05) for a in A])
    hy = roof_at(T, re)
    eave = np.array([P(a, re + 0.06, hy - 0.12) for a in A])
    sweep(vis, "sunwood", eave, rounded_rect(0.22, 0.34, 0.07, seg=0), tile=(2, 1))
    sweep(vis, "glow_gold", eave - UP * 0.24, circle(0.045, 4), tile=(3, 1))
    # hip ribs at the house boundaries, each ending in an upturned hook with a lantern; dormers over each house front
    for hs in house_list:
        a = hs["a0"]
        rib = np.array([P(a, r, roof_at(T, r) + 0.18) for r in np.linspace(T["r_top"] + 0.2, re, 9)] + [P(a, re + 0.9, roof_at(T, re) + 0.75)])
        sweep(vis, "sunwood", rib, rounded_rect(0.32, 0.3, 0.1, seg=0), tile=(2, 1), cap=True)
        sweep(vis, "glow_gold", rib[:-1] + UP * 0.17, circle(0.03, 4), tile=(3, 1))
        hook = rib[-1]
        sweep(vis, "glow_gold", np.array([hook, hook + UP * 0.25]), circle(0.09, 6), tile=(1, 1), cap=True)
        lantern(vis, hook - UP * 1.05 + U(*polar(a, 1.0)) * 0.05, 0.75, 0.5)
        for v in range(2): vine(vis, P(a + rng.uniform(4, 14), re - 0.2, roof_at(T, re) - 0.3), rng.uniform(1.2, 2.6))
        dormer(T, hs)
    # banners hang from the eave between houses
    for hs in house_list[::2]:
        a = (hs["a0"] + hs["a1"]) / 2 + 8
        banner(vis, P(a, re - 0.35, roof_at(T, re - 0.35) - 0.35), polar(a, 1.0), 1.4, 3.0 if T["k"] else 3.6)
    # solid: the roof as a closed ring block that FOLLOWS the curved (pagoda) profile out to the eave beam (v11c: it used to be a
    # straight slope, so at the upturned eave tips the shingles stood above it and a lander sank through)
    m = 64; Aa = np.linspace(0, 360, m, endpoint=False)
    rs = np.linspace(re + 0.17, T["r_top"], 14)
    sec = [(r, roof_at(T, min(r, re)) + 0.05) for r in rs] + [(T["r_top"], he - 0.35), (re + 0.17, he - 0.35)]
    k = len(sec); Vr = np.array([P(a, r, h) for a in Aa for r, h in sec]); Fr = []
    for j in range(m):
        j1 = (j + 1) % m
        for q in range(k):
            q1 = (q + 1) % k
            Fr += [[j * k + q, j1 * k + q, j1 * k + q1], [j * k + q, j1 * k + q1, j * k + q1]]
    cm.add(Vr, orient_closed(Vr, np.array(Fr)))

def dormer(T, hs):
    """a little gable dormer over the middle of a house front, poking out of the pagoda roof"""
    a = (hs["a0"] + hs["a1"]) / 2; width_deg = hs["a1"] - hs["a0"]
    if width_deg < 22: return
    n = U(*polar(a, 1.0)); t = U(*np.cross(UP, n))
    rf = T["r_e"] - 1.6; hb = roof_at(T, rf); hw = hb + 1.15; hp = hw + 1.05; w = 1.35
    rb = None
    for r in np.linspace(rf, T["r_top"], 40):
        if roof_at(T, r) > hp + 0.1: rb = r; break
    rb = rb or T["r_top"]
    def Q(r, x, h): return n * r + t * x + UP * (F0 + h)
    tint(WARM[int(a) % len(WARM)])
    # front: rectangle + gable triangle
    front = np.array([Q(rf, -w, hb - 0.3), Q(rf, w, hb - 0.3), Q(rf, w, hw), Q(rf, 0, hp), Q(rf, -w, hw)])
    Ff = np.array([[0, 1, 2], [0, 2, 4], [4, 2, 3]])
    vis.add("siding", front, np.tile(n, (5, 1)), np.column_stack([np.array([-w, w, w, 0, -w]) / 3.0, (front[:, 1] - F0) / 3.0]), Ff); fix(vis, "siding", n)
    for sg in (-1, 1):
        side = np.array([Q(rf, sg * w, hb - 0.3), Q(rb, sg * w, hb - 0.3), Q(rb, sg * w, hw), Q(rf, sg * w, hw)])
        vis.add("siding", side, np.tile(t * sg, (4, 1)), np.column_stack([np.array([0, rb - rf, rb - rf, 0]) / 3.0, (side[:, 1] - F0) / 3.0]), np.array([[0, 1, 2], [0, 2, 3]])); fix(vis, "siding", t * sg)
        rp = np.array([Q(rf - 0.45, 0, hp + 0.12), Q(rb + 0.3, 0, hp + 0.12), Q(rb + 0.3, sg * (w + 0.4), hw - 0.3), Q(rf - 0.45, sg * (w + 0.4), hw - 0.3)])
        nn = U(*np.cross(rp[1] - rp[0], rp[3] - rp[0]))
        vis.add("shingle", rp, np.tile(nn, (4, 1)), np.column_stack([np.array([0, rb - rf + 0.75, rb - rf + 0.75, 0]) / 3.0, np.array([1.6, 1.6, 0, 0]) / 3.0]), np.array([[0, 1, 2], [0, 2, 3]]))
        fix(vis, "shingle", UP + t * sg * 0.5)
        beam(vis, "sunwood", Q(rf - 0.5, 0, hp + 0.15), Q(rf - 0.5, sg * (w + 0.45), hw - 0.28), 0.18, 0.22)
    win(vis, Q(rf, 0, hw - 0.25), n, t, 0.85, 0.75)
    sweep(vis, "glow_gold", np.array([Q(rf - 0.55, 0, hp + 0.2), Q(rf - 0.55, 0, hp + 0.55)]), circle(0.07, 6), tile=(1, 1), cap=True)
    tint([1, 1, 1])


# ================================================================== HALLS: the rooms you walk through from the stair to each balcony
FURN = []          # (unused since v11b)
PROPS = []         # v11b: our Blender props, placed (instanced) by the page: [file, x, y, z, ry]
FIRES = []         # fire cards in each fireplace: [x, y, z, ry]
PM = json.load(open(V3 + "own_props.json"))
def prop(name, pos, inward, solid=True, lift=0.0):
    """place a prop: its front (+z) faces `inward`; a closed box solid of its size (beds, tables, shelves, fireplaces...)"""
    i_ = U(*np.asarray(inward, float) * [1, 0, 1]); ry = math.degrees(math.atan2(i_[0], i_[2]))
    pos = np.asarray(pos, float) + UP * lift
    PROPS.append(["own_th_" + name, round(float(pos[0]), 3), round(float(pos[1]), 3), round(float(pos[2]), 3), round(ry, 2)])
    if solid and name in PM:
        sx, sy, sz = PM[name]["size"]; ax = np.array([i_[2], 0, -i_[0]])          # local x after the turn
        box_solid(cm, pos + UP * sy / 2, [ax, UP, i_], [sx / 2, sy / 2, sz / 2])
    return ry
DOOR_W, WALL_T = 2.6, 0.32
def fireplace(c, along, inward, ceil):
    """a stone chimney breast against a wall with an arched firebox, logs and a warm fire, a wooden mantel with candles"""
    c = np.asarray(c, float); a = U(*along); i_ = U(*inward)
    bbox(vis, "stone", c + UP * (ceil / 2) - i_ * 0.05, [a, UP, i_], [1.25, ceil / 2, 0.42], 0.06, 2.0, col=True)
    bbox(vis, "stone", c + UP * 0.12 + i_ * 0.55, [a, UP, i_], [1.4, 0.12, 0.55], 0.04, 2.0, col=True)      # hearth stone
    fb = c + i_ * 0.39 + UP * 0.25                                                                         # firebox mouth
    Q = np.array([fb - a * 0.75, fb + a * 0.75, fb + a * 0.75 + UP * 1.05, fb - a * 0.75 + UP * 1.05])
    vis.add("soot", Q, np.tile(i_, (4, 1)), np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), np.array([[0, 1, 2], [0, 2, 3]])); fix(vis, "soot", i_)
    arch = [fb - a * 0.9 + i_ * 0.04] + [fb + a * 0.9 * math.cos(th) + UP * (0.95 + 0.35 * math.sin(th)) + i_ * 0.04 for th in np.linspace(math.pi, 0, 9)] + [fb + a * 0.9 + i_ * 0.04]
    sweep(vis, "stone", np.array(arch), rounded_rect(0.26, 0.22, 0.05, seg=1), tile=(1, 1), cap=True)
    for x in (-0.3, 0.05, 0.32):
        beam(vis, "bark", fb + a * x - i_ * 0.15 + UP * 0.08 - a * 0.25, fb + a * x - i_ * 0.15 + UP * 0.14 + a * 0.25, 0.16, 0.16)
    for x, h_ in ((-0.3, 0.6), (-0.1, 0.85), (0.12, 0.95), (0.32, 0.65), (0.0, 0.5)):
        b0 = fb + a * x - i_ * 0.12 + UP * 0.15
        prof = [(0.2, 0.0), (0.2, 0.25 * h_), (0.13, 0.6 * h_), (0.05, 0.88 * h_), (0.005, h_)]
        Pq = np.array([[b0 + np.array([r * math.cos(q), y, r * math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 7)] for r, y in prof])
        grid(vis, "fire", Pq, np.stack(np.broadcast_arrays(np.linspace(0, 1, 7)[None, :], np.linspace(0, 1, 5)[:, None]), -1)); fix(vis, "fire", lambda V: V - b0)
    bbox(vis, "sunwood", c + UP * 1.75 + i_ * 0.5, [a, UP, i_], [1.5, 0.08, 0.2], 0.03, 1.0)                  # mantel
    for x in (-1.1, -0.85, 1.0):
        q = c + UP * 1.83 + i_ * 0.5 + a * x
        sweep(vis, "panel", np.array([q, q + UP * 0.22]), circle(0.04, 5), tile=(1, 1), cap=True)
        sweep(vis, "glow_gold", np.array([q + UP * 0.22, q + UP * 0.3]), circle(0.025, 4), tile=(1, 1), cap=True)
    leaves(vis, c + UP * 1.85 + i_ * 0.5 + a * 0.4, 0.28, 3)

def bed(c, along, inward):
    """a wooden bed against a side wall: posts, frame, mattress, a patterned quilt, pillows"""
    c = np.asarray(c, float); a = U(*along); i_ = U(*inward)
    L, W = 2.2, 1.15
    for sx in (-1, 1):
        for sz in (-1, 1):
            h_ = 1.1 if sx < 0 else 0.75
            bbox(vis, "sunwood", c + a * sx * L / 2 + i_ * sz * W / 2 + UP * h_ / 2, [a, UP, i_], [0.07, h_ / 2, 0.07], 0.02, 1.0)
    for sz in (-1, 1): bbox(vis, "sunwood", c + i_ * sz * W / 2 + UP * 0.32, [a, UP, i_], [L / 2, 0.08, 0.05], 0.02, 1.0)
    bbox(vis, "sunwood", c - a * L / 2 + UP * 0.8, [a, UP, i_], [0.05, 0.28, W / 2], 0.02, 1.0)
    bbox(vis, "linen", c + UP * 0.5, [a, UP, i_], [L / 2 - 0.05, 0.12, W / 2 - 0.03], 0.06, 1.0, col=True)
    q0 = c + UP * 0.63 + a * 0.25
    Q = np.array([q0 - a * 0.8 - i_ * (W / 2 + 0.06), q0 + a * 0.8 - i_ * (W / 2 + 0.06), q0 + a * 0.8 + i_ * (W / 2 + 0.06), q0 - a * 0.8 + i_ * (W / 2 + 0.06)])
    vis.add("rug", Q, np.tile(UP, (4, 1)), np.array([[0, 0], [0, 1], [1, 1], [1, 0]], float), np.array([[0, 1, 2], [0, 2, 3]])); fix(vis, "rug", UP)
    for sz in (-0.27, 0.27): bbox(vis, "linen", c - a * (L / 2 - 0.35) + i_ * sz + UP * 0.68, [a, UP, i_], [0.18, 0.07, 0.24], 0.06, 1.0)

def wainscot(room, doors, fl, posts=()):
    """v11c: wood wainscot round a room's walls - a dark skirting, a vertical-board panel band, a moulded dado rail on top and
    raised stiles; 6 cm+ proud of the plaster (nothing flat closer than that); stops short of corners (the posts cover them)
    and at the doorways"""
    ring = np.array(room.exterior.coords)
    for a_, b_ in zip(ring[:-1], ring[1:]):
        A3 = np.array([a_[0], 0, a_[1]]); B3 = np.array([b_[0], 0, b_[1]]); L_ = np.linalg.norm(B3 - A3)
        if L_ < 0.6: continue
        tt = (B3 - A3) / L_; nn = U(*np.cross(UP, tt))
        if not room.contains(Point(*(((A3 + B3) / 2 + nn * 0.1)[[0, 2]]))): nn = -nn
        ss = np.arange(0.12, L_ - 0.12, 0.05); free = [not doors.buffer(0.12).contains(Point(*((A3 + tt * s_)[[0, 2]]))) for s_ in ss]
        runs = []; st = None
        for s_, f_ in zip(ss, free):
            if f_ and st is None: st = s_
            if not f_ and st is not None: runs.append((st, s_ - 0.05)); st = None
        if st is not None: runs.append((st, ss[-1]))
        for s0, s1 in runs:
            if s1 - s0 < 0.3: continue
            c = A3 + tt * ((s0 + s1) / 2); hl = (s1 - s0) / 2
            bbox(vis, "sunwood_dk", c + nn * 0.05 + UP * (fl + 0.09), [tt, UP, nn], [hl, 0.09, 0.05], 0.015, 1.0)            # skirting (to 10 cm out)
            box_geo(vis, "panel", c + nn * 0.035 + UP * (fl + 0.49), [tt, UP, nn], [hl, 0.31, 0.035], tile=1.2)              # boards (7 cm)
            prof = DADO if np.dot(np.cross(UP, tt), nn) > 0 else [(-x, y) for x, y in DADO][::-1]
            sweep(vis, "sunwood", np.array([c - tt * hl, c + tt * hl]) + UP * (fl + 0.8), prof, tile=(2.0, 1.0), cap=True)
            for x in np.arange(-hl + 0.3, hl - 0.15, 0.62):
                qs = c + tt * x
                if any(np.linalg.norm((qs - pq) * [1, 0, 1]) < 0.11 + 0.045 + 0.06 for pq in posts): continue    # (not against a post)
                bbox(vis, "sunwood", c + tt * x + nn * 0.065 + UP * (fl + 0.49), [tt, UP, nn], [0.045, 0.3, 0.065], 0.012, 1.0)   # stiles (13 cm)
DADO = [(0.0, -0.03), (0.0, 0.06), (0.06, 0.06), (0.085, 0.045), (0.095, 0.02), (0.09, -0.005), (0.075, -0.03)][::-1]   # CCW (normals out)
def hall(T, hs, idx):
    k, H = T["k"], T["H"]; az = (hs["a0"] + hs["a1"]) / 2; hh = (hs["a1"] - hs["a0"]) / 2
    n = U(*polar(az, 1.0)); t = U(*np.cross(UP, n)); n2 = np.array([n[0], n[2]]); t2 = np.array([t[0], t[2]])
    poly = hs["poly"]
    r_in = WALL_IN; r_fc = hs["Rf"] * math.cos(math.radians(hh))                   # front wall (chord) at the middle
    yc = (H + T["Hw"]) if k == 3 else min(roof_at(T, hs["Rf"]) - 0.3, T["top"] - 0.6)
    ceil = yc - H
    dh = 3.1 if k < 3 else 2.9
    def rect(r0, r1, w):
        return Polygon([tuple(n2 * r0 + t2 * w), tuple(n2 * r1 + t2 * w), tuple(n2 * r1 - t2 * w), tuple(n2 * r0 - t2 * w)])
    doors = rect(r_in - 1.5, r_in + 1.2, DOOR_W / 2).union(rect(r_fc - 1.2, r_fc + 2.0, DOOR_W / 2))
    inner = poly.buffer(-WALL_T, join_style=2)
    mid = poly.buffer(-WALL_T * 0.5, join_style=2)
    outer_shell = poly.difference(mid); inner_shell = mid.difference(inner)
    SIDx = ["siding", "siding_b", "siding_c", "siding_d"][(idx + k) % 4]
    tint(WARM[(idx * 5 + k) % len(WARM)])
    for shell, mat in ((outer_shell, SIDx), (inner_shell, "plaster")):
        poly_walls(vis, mat, shell.difference(doors), F0 + H, F0 + yc, 3.0)
        poly_walls(vis, mat, shell.intersection(doors), F0 + H + dh, F0 + yc, 3.0)
    flat_poly(vis, "sunwood_dk", poly.difference(inner).intersection(doors), F0 + H + dh, 2.0, up=False)   # door heads
    prism(cm, poly.difference(inner).difference(doors), F0 + yc, ceil)
    prism(cm, poly.difference(inner).intersection(doors), F0 + yc, ceil - dh)
    tint([1, 1, 1])
    # floor (ground hall: planks on the stone; upper halls: the tier floor is there - add a border inlay) + the rug
    if k == 0:
        hf = poly                                  # (the whole footprint: the walls stand on it)
        prism_geo(vis, hf, F0 + FT0, 0.14, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0, side_tile=1.0); prism(cm, hf, F0 + FT0, 0.1)
    if k < 3:
        prop("rug", n * ((r_in + r_fc) / 2) + UP * (F0 + H + (FT0 + 0.003 if k == 0 else 0.004)), t, solid=False)       # (its long side along the room)
    # ceiling: planks + beams across + hanging lanterns
    flat_poly(vis, "sunwood_dk", inner, F0 + yc - 0.01, 3.0, up=False)
    nb = max(2, int((r_fc - r_in) / 1.8))
    for j in range(nb + 1):
        r = r_in + 0.3 + (r_fc - r_in - 0.6) * j / nb
        half = max(0.5, r * math.tan(math.radians(hh)) - WALL_T - 0.05)
        beam(vis, "sunwood", n * r - t * half + UP * (F0 + yc - 0.2), n * r + t * half + UP * (F0 + yc - 0.2), 0.26, 0.34)
        if 0 < j < nb: lantern(vis, n * r + UP * (F0 + yc - 1.6), 0.9, 1.0)
    # half-timbering inside: posts every ~2.2 m round the room and a rail at 2.6 m (v11c: never across a window)
    Lf_ = 2 * hs["Rf"] * math.sin(math.radians(hh))
    WINX = [n * (r_fc - WALL_T) + t * x for x in (-Lf_ / 3.2, Lf_ / 3.2)]
    ring_in = np.array(inner.exterior.coords); POSTS = []
    for a_, b_ in zip(ring_in[:-1], ring_in[1:]):
        A3 = np.array([a_[0], 0, a_[1]]); B3 = np.array([b_[0], 0, b_[1]]); L_ = np.linalg.norm(B3 - A3)
        if L_ < 0.8: continue
        tt = (B3 - A3) / L_; nn = U(*np.cross(UP, tt))
        if inner.contains(Point(*(((A3 + B3) / 2 + nn * 0.1)[[0, 2]]))): pass
        else: nn = -nn
        for j in range(int(L_ / 2.2) + 1):
            q = A3 + tt * min(L_, j * 2.2) + nn * 0.08
            if inner.buffer(-0.01).union(doors).contains(Point(q[0], q[2])) and doors.contains(Point(q[0], q[2])): continue
            if any(np.linalg.norm((q - wq) * [1, 0, 1]) < 0.9 for wq in WINX): continue
            if k < 3:                                     # not behind the chimney breast
                sg0 = 1 if idx % 2 == 0 else -1; side_r0 = (r_in + r_fc) / 2
                cc0 = n * side_r0 + t * sg0 * (side_r0 * math.tan(math.radians(hh)) - WALL_T - 0.25)
                if np.linalg.norm((q - cc0) * [1, 0, 1]) < 1.6: continue
            bbox(vis, "sunwood", q + UP * (F0 + H + ceil / 2) + nn * 0.02, [tt, UP, nn], [0.11, ceil / 2 - 0.01, 0.1], 0.025, 1.0); POSTS.append(q.copy())
        if ceil > 3.4: bbox(vis, "sunwood", (A3 + B3) / 2 + nn * 0.07 + UP * (F0 + H + 2.6), [tt, UP, nn], [L_ / 2 - 0.02, 0.09, 0.07], 0.02, 1.0)
    wainscot(inner, doors, F0 + H + (FT0 if k == 0 else 0.0), POSTS)
    # door frames (both sides of both doors), an open door leaf at the front
    fl0 = F0 + H + (FT0 if k == 0 else 0.0)
    if k > 0: sign_at("wd_balcony", n * (r_in - 0.45) + UP * (F0 + H + dh + 0.62), -n, 0.3)
    for r, side in ((r_in, 1), (r_fc, -1)):
        # the wall here runs r_in .. r_in + WALL_T (stair side) and r_fc - WALL_T .. r_fc (front)
        r_a = r if side > 0 else r - WALL_T                 # the face nearer the tree's middle
        kit_add(vis, KIT.lining(DOOR_W, round(float(dh), 2), WALL_T), n * r_a + UP * (F0 + H), n)
        kit_add(vis, KIT.casing(DOOR_W, round(float(dh), 2), -0.03), n * r_a + UP * (F0 + H), -n)
        kit_add(vis, KIT.casing(DOOR_W, round(float(dh), 2), -0.03), n * (r_a + WALL_T) + UP * (F0 + H), n)
        if side < 0:      # the front door stands open, swung out onto the balcony
            d_ = U(*(n * 0.75 + t * 0.45))
            hinge = n * (r_fc - 0.12) + t * (DOOR_W / 2 - 0.1) + UP * (fl0 + 0.012)
            kit_add(vis, KIT.leaf(1.3, round(float(dh) - 0.1, 2)), hinge, U(*np.cross(d_, UP)), xax=d_)
            box_solid(cm, hinge + d_ * 0.65 + UP * ((dh - 0.1) / 2), [d_, UP, U(*np.cross(d_, UP))], [0.65, (dh - 0.1) / 2, 0.05])   # (you bump into it)
        lantern(vis, n * (r + (0.7 if side < 0 else -0.7)) + t * (DOOR_W / 2 + 0.55) + UP * (F0 + H + dh + 0.25), 0.65, 0.0)
    # inside: warm windows on the inner side of the walls (the same spots as outside), a hearth + hammock beds + a table and
    # benches + a bookshelf + plants (the side walls are where things stand)
    side_r = (r_in + r_fc) / 2
    wside = lambda sg, r: r * math.tan(math.radians(hh)) - WALL_T - 0.05
    if k < 3:
        # outside windows on the front, either side of the door
        Lf = 2 * hs["Rf"] * math.sin(math.radians(hh))
        for x in (-Lf / 3.2, Lf / 3.2):
            win(vis, n * r_fc + t * x + UP * (F0 + H + 1.6), n, t, 1.0, 1.3, shutters=True)
            win(vis, n * (r_fc - WALL_T) + t * x + UP * (F0 + H + 1.6), -n, -t, 1.0, 1.3, frame=False)
            if ceil > 5.5:
                win(vis, n * r_fc + t * x + UP * (F0 + H + 4.6), n, t, 1.0, 1.2, box=True)
                win(vis, n * (r_fc - WALL_T) + t * x + UP * (F0 + H + 4.6), -n, -t, 1.0, 1.2, frame=False)
        # the hearth on one side (a Meshy hearth from the rest of the tree) with a stone chimney breast; two hammock beds on the other
        sg = 1 if idx % 2 == 0 else -1
        fl = F0 + H + (FT0 if k == 0 else 0.0)
        # the fireplace against the hearth-side wall, its chimney breast in stone courses up to the ceiling; the fire is the page's
        wf = wside(sg, side_r); ch = n * side_r + t * sg * (wf - PM["fireplace"]["size"][2] / 2 + 0.25)
        prop("fireplace", ch + UP * fl, -t * sg)
        FIRES.append([float(v) for v in (ch - t * sg * 0.2 + UP * (fl + 0.17))] + [0.0])
        cc = n * side_r + t * sg * (wf - 0.2)
        for j in range(int(math.ceil(ceil - 2.45))):
            prop("chimney", cc + UP * (fl + 2.42 + j * 1.0), -t * sg, solid=j == 0)
        if ceil > 3.5: box_solid(cm, cc + UP * (fl + 2.42 + (ceil - 2.42) / 2), [n, UP, t], [1.15, (ceil - 2.42) / 2, 0.3])
        # two beds along the other wall, a rug, a table with benches by the fire, a bookshelf by the stair door, plants + a barrel
        for j, rr in enumerate(np.linspace(r_in + 2.4, r_fc - 1.9, 2 if (r_fc - r_in) > 8 else 1)):
            prop("bed", n * rr - t * sg * (wside(-sg, rr) - 0.76) + UP * fl, t * sg if j % 2 == 0 else t * sg)
        tc = n * (side_r + (r_fc - r_in) * 0.24) + t * sg * (wside(sg, side_r) - 2.1) + UP * fl
        prop("table", tc, t * sg)
        for z in (-0.82, 0.82): prop("bench", tc + t * z, t * sg if z < 0 else -t * sg)
        prop("shelf", n * (r_in + 1.25) - t * sg * (wside(-sg, r_in + 1.25) - 0.3) + UP * fl, t * sg)
        for rr in (r_in + 0.7, r_fc - 0.75):
            prop("pot", n * rr + t * sg * (wside(sg, rr) - 0.4) + UP * fl, -t * sg)
        prop("barrel", n * (r_fc - 0.8) - t * sg * (wside(-sg, r_fc - 0.8) - 0.45) + UP * fl, -n)
        # a banner on the hammock-side wall + string lights across the room
        bt = n * side_r - t * sg * (wside(-sg, side_r) - 0.05) + UP * (F0 + yc - 0.5)
        banner(vis, bt, -t * -sg, 1.4, min(3.4, ceil - 1.8))
        string_lights(vis, n * (r_in + 0.6) + t * (wside(1, r_in + 0.6) - 0.1) + UP * (F0 + yc - 0.7), n * (r_fc - 0.6) - t * (wside(-1, r_fc - 0.6) - 0.1) + UP * (F0 + yc - 0.7), 0.5, 11)
    else:
        # the top ring's little rooms: window seats looking out, a lantern, plants
        Lf = 2 * hs["Rf"] * math.sin(math.radians(hh))
        for x in (-Lf / 3.2, Lf / 3.2):
            win(vis, n * r_fc + t * x + UP * (F0 + H + 1.7), n, t, 1.1, 1.4, shutters=True)
            win(vis, n * (r_fc - WALL_T) + t * x + UP * (F0 + H + 1.7), -n, -t, 1.1, 1.4, frame=False)
            kit_add(vis, KIT.seat(1.56, 0.6, 0.42), n * (r_fc - WALL_T - 0.29) + t * x + UP * (F0 + H), -n)          # panelled window seat
            box_solid(cm, n * (r_fc - WALL_T - 0.3) + t * x + UP * (F0 + H + 0.21), [n, UP, t], [0.3, 0.21, 0.78])
            prop("cushion", n * (r_fc - WALL_T - 0.3) + t * x + UP * (F0 + H + 0.42), -n, solid=False)
        for sg in (-1, 1): prop("pot", n * side_r + t * sg * (wside(sg, side_r) - 0.45) + UP * (F0 + H), -t * sg)
    # outside the hall's front: framing posts at the corners + a sign lantern
    for sg in (-1, 1):
        cc = polar(az + sg * hh, hs["Rf"], F0 + H)
        bbox(vis, "sunwood", cc + UP * (ceil / 2) + n * 0.12, [t, UP, n], [0.18, ceil / 2, 0.16], 0.05, 1.5)
    tint([1, 1, 1])

def tier(T):
    hl = tier_houses(T)
    for i, hs in enumerate(hl): house(T, hs, i)
    if T["k"] == 0: HALLS0[:] = [hs["poly"] for hs in hl if hs.get("hall")]
    tier_floor(T); tier_roof(T, hl)
    # (v11b: the passages are halls now - their doors are built with the room)
    for az in []:
        n = U(*polar(az, 1.0)); t = U(*np.cross(UP, n))
        for r in (WALL_IN + 0.05, T["R"] + (0.0 if T["k"] else -0.1)):
            c = n * r + UP * (F0 + T["H"])
            hgt = 3.4
            arch = [c + t * ALLEY_HW] + [c + t * ALLEY_HW * math.cos(th) + UP * (hgt - 0.6 + 0.6 * math.sin(th)) for th in np.linspace(0, math.pi, 11)] + [c - t * ALLEY_HW]
            sweep(vis, "sunwood", np.array(arch), rounded_rect(0.34, 0.4, 0.1, seg=0), tile=(1.5, 1), cap=True)
            sweep(vis, "glow_gold", np.array(arch[1:-1]) + n * (0.22 if r > 10 else -0.22), circle(0.04, 4), tile=(3, 1), cap=True)
            # the lintel / wall above the arch up to the next floor
            yt = T["top"] - 0.5 if r < 10 else min(T["H"] + T["Hw"], roof_at(T, r) - 0.45) if T["r_e"] else T["H"] + T["Hw"]
            if yt - T["H"] > hgt + 0.1:
                L = np.array([[c + t * ALLEY_HW * sx + UP * y for sx in (-1, 1)] for y in (hgt, yt - T["H"])])
                for nn_ in (n, -n):
                    grid(vis, "siding", L + nn_ * 0.0, np.stack([np.broadcast_to(np.array([[0.0, 2 * ALLEY_HW / 3]]), (2, 2)), np.broadcast_to(np.array([[hgt / 3], [(yt - T["H"]) / 3]]), (2, 2))], -1))
                    fix(vis, "siding", nn_)
                box_solid(cm, c + UP * ((hgt + yt - T["H"]) / 2), [t, UP, n], [ALLEY_HW, (yt - T["H"] - hgt) / 2, 0.15])
        lantern(vis, n * (WALL_IN + 2.2) + UP * (F0 + T["H"] + 3.1), 0.8, 0.0)

# ================================================================== THE LOOKOUT pavilion (+35.5)
def lookout():
    h = LOOK_H; tint([1, 1, 1])
    well = sector(RAMP_R0 - 0.4, RAMP_R1 + 0.25, ramp_az(h - 3.3) % 360 - 4.0, RAMP_END % 360 + 0.5, 30)
    floor = disc(0, 0, LOOK_R, 128).difference(disc(0, 0, R_CORE - 0.2, 64)).difference(well)
    prism_geo(vis, floor, F0 + h, 0.6, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0)
    prism(cm, floor, F0 + h, 0.6)
    sweep(vis, "glow_gold", np.array([P(a, LOOK_R + 0.03, h - 0.3) for a in np.linspace(0, 360, 129)]), circle(0.05, 4), tile=(3, 1))
    ba = math.degrees(1.9 / LOOK_R)
    railing(vis, [P(a, LOOK_R - 0.15, h) for a in np.linspace(BRIDGE_AZ + ba, BRIDGE_AZ + 360 - ba, 90)])
    w0, w1 = ramp_az(h - 3.3) % 360 - 3.0, RAMP_END % 360 - 2.0
    railing(vis, [P(a, RAMP_R1 + 0.4, h) for a in np.linspace(w0, w1, 22)])
    railing(vis, [P(w0 - 1.0, r, h) for r in np.linspace(RAMP_R0, RAMP_R1 + 0.05, 4)])          # (ends clear of the arc rail's first post)
    for a in np.arange(0, 360, 30.0):                         # brackets under the floor
        sweep(vis, "sunwood", np.array([P(a, WALL_IN + 3.0, h - 3.5), P(a, 12.8, h - 1.4), P(a, LOOK_R - 0.6, h - 0.62)]), rounded_rect(0.3, 0.36, 0.08, seg=0), tile=(2, 1), cap=True)
    # pavilion: posts with brackets, a two-tier pagoda roof (lapped courses, upturned eaves), lantern drum, finial
    posts = [a for a in np.arange(BRIDGE_AZ + 15, BRIDGE_AZ + 360, 30.0)]
    for a in posts:
        post(vis, P(a, LOOK_R - 1.25, h), 6.0, 0.42, "sunwood")
        nn = U(*polar(a, 1.0)); tp = P(a, LOOK_R - 1.25, h + 5.9)
        for sg in (-1, 1):
            tt = U(*np.cross(UP, nn)) * sg
            sweep(vis, "sunwood", np.array([tp - UP * 1.2, tp - UP * 0.3 + tt * 0.7, tp + tt * 1.2]), rounded_rect(0.18, 0.22, 0.05, seg=0), tile=(1, 1), cap=True)
    T1 = dict(r_top=9.4, top=h + 9.3, r_e=LOOK_R + 2.7, h_e=h + 6.1, R=LOOK_R - 1.0)
    T2 = dict(r_top=0.4, top=h + 17.8, r_e=12.3, h_e=h + 11.6, R=9.0)
    for TT in (T1, TT2 := T2):
        TT["k"] = 9
        pr = roof_prof(TT); n = 121; A = np.linspace(0, 360, n)
        for i in range(len(pr) - 1):
            (ra, ha), (rb, hb) = pr[i], pr[i + 1]
            Pr = np.array([[P(a, r, hh) for a in A] for r, hh in ((ra, ha), (rb, hb + 0.07))])
            grid(vis, "shingle", Pr, np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * rb / 3.0, n)[None, :], (2, n)), np.broadcast_to(np.array([[i * 0.45], [i * 0.45 + math.hypot(rb - ra, hb - ha) / 3.0]]), (2, n))], -1))
            fix(vis, "shingle", lambda V: V * [1, 0, 1] + [0, 9.0, 0])
            Lp = np.array([[P(a, rb, hh) for a in A] for hh in (hb + 0.07, hb)])
            grid(vis, "shingle", Lp, np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * rb / 3.0, n)[None, :], (2, n)), np.broadcast_to(np.array([[0.0], [0.03]]), (2, n))], -1)); fix(vis, "shingle", outward)
        Sf = np.array([[P(a, r, hh) for a in A] for r, hh in ((TT["r_e"], TT["h_e"] + 0.5), (TT["R"], TT["h_e"] + 0.5))])
        grid(vis, "sunwood_dk", Sf, np.stack([Sf[..., 0] / 3, Sf[..., 2] / 3], -1)); fix(vis, "sunwood_dk", [0, -1, 0])
        hy = roof_at(TT, TT["r_e"])
        eave = np.array([P(a, TT["r_e"] + 0.06, hy - 0.12) for a in A])
        sweep(vis, "sunwood", eave, rounded_rect(0.24, 0.36, 0.07, seg=0), tile=(2, 1)); sweep(vis, "glow_gold", eave - UP * 0.26, circle(0.05, 4), tile=(3, 1))
        nr = 12 if TT is T1 else 8
        for a in np.arange(BRIDGE_AZ, BRIDGE_AZ + 360, 360 / nr):
            rib = np.array([P(a, r, roof_at(TT, r) + 0.18) for r in np.linspace(TT["r_top"] + 0.3, TT["r_e"], 9)] + [P(a, TT["r_e"] + 1.0, roof_at(TT, TT["r_e"]) + 0.85)])
            sweep(vis, "sunwood", rib, rounded_rect(0.34, 0.32, 0.1, seg=0), tile=(2, 1), cap=True)
            sweep(vis, "glow_gold", np.array([rib[-1], rib[-1] + UP * 0.3]), circle(0.1, 6), tile=(1, 1), cap=True)
            lantern(vis, rib[-1] - UP * 1.05, 0.8, 0.5)
    drum = np.array([[P(a, 9.1, hh) for a in np.linspace(0, 360, 97)] for hh in np.linspace(h + 9.0, h + 12.2, 4)])
    grid(vis, "siding", drum, np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * 9.1 / 3.0, 97)[None, :], drum.shape[:2]), np.broadcast_to(np.linspace(0, 1.1, 4)[:, None], drum.shape[:2])], -1))
    fix(vis, "siding", outward)
    for a in np.arange(11.25, 360, 22.5):
        c3 = P(a, 9.1, h + 10.6); nn = U(*polar(a, 1.0)); win(vis, c3 - nn * 0.025, nn, np.cross(UP, nn), 1.3, 1.0)
    sweep(vis, "glow_gold", np.array([P(0, 0, h + 17.6), P(0, 0, h + 18.8), P(0, 0, h + 20.6)]), [(0.26 * math.cos(a), 0.26 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], tile=(1, 1), cap=True)
    for hh in (h + 18.0, h + 18.6, h + 19.2):
        sweep(vis, "sunwood", np.array([P(a, 0.5 - (hh - h - 18) * 0.1, hh) for a in np.linspace(0, 360, 17)]), circle(0.07, 5), tile=(1, 1))
    def cone_ring(r_lo, y_lo, r_hi, y_hi, r_in, m=48):
        lo = [P(a, r_lo, y_lo) for a in np.linspace(0, 360, m, endpoint=False)]; hi = [P(a, r_hi, y_hi) for a in np.linspace(0, 360, m, endpoint=False)]
        inn = [P(a, r_in, y_lo) for a in np.linspace(0, 360, m, endpoint=False)]
        Vr = np.array(lo + hi + inn); Fr = []
        for k in range(m):
            k1 = (k + 1) % m
            Fr += [[k, k1, m + k1], [k, m + k1, m + k], [m + k, m + k1, 2 * m + k1], [m + k, 2 * m + k1, 2 * m + k], [2 * m + k, 2 * m + k1, k1], [2 * m + k, k1, k]]
        cm.add(Vr, orient_closed(Vr, np.array(Fr)))
    cone_ring(T1["r_e"], h + 6.4, T1["r_top"], T1["top"], 9.0)
    cone_ring(T2["r_e"], h + 12.1, 0.4, T2["top"], 0.3)
    prism(cm, disc(0, 0, 9.1, 48), F0 + h + 12.2, 3.0)
    for a in (BRIDGE_AZ + 45, 160, 205, 250, 295, 340):
        cc = P(a, LOOK_R + 0.25, h + 5.9); banner(vis, cc, polar(a, 1.0), 1.6, 3.4)
    # the NightGlyders sign on the front (az 90 = +z): a carved board standing on the lower roof, violet glow frame
    sc = P(90.0, 13.6, h + 10.4); tx = np.array([1.0, 0, 0]); nz = np.array([0, 0, 1.0])
    kit_add(vis, KIT.signboard(15.0, 2.8), sc - UP * 0.55 - nz * 0.07, nz)
    frame = [sc + tx * x + UP * y - nz * 0.04 for x, y in ((-7.76, -2.21), (7.76, -2.21), (7.76, 1.11), (-7.76, 1.11))]
    sweep(vis, "glow_violet", np.array(frame + [frame[0]]) + nz * 0.2, circle(0.06, 5), tile=(3, 1))
    for x in (-7.76, 7.76):
        sweep(vis, "glow_violet", np.array([sc + tx * x + UP * 1.12 + nz * 0.05, sc + tx * x + UP * 1.55 + nz * 0.05]), circle(0.14, 6), tile=(1, 1), cap=True)
    for x in (-5.4, 5.4):
        b = sc + tx * x - UP * 2.0 - nz * 0.5; post(vis, b - UP * 2.4, 2.5, 0.3, "sunwood", col=False)
    box_solid(cm, sc - UP * 0.55 - nz * 0.2, [tx, UP, nz], [7.8, 1.6, 0.25])
    return dict(sign=[float(sc[0]), float(sc[1] + 0.55), float(sc[2] + 0.02)], sign_s=2.15)

# ================================================================== SKY BRIDGE + GLYDE POINT
def skybridge():
    h = LOOK_H; tint([1, 1, 1])
    A_ = P(BRIDGE_AZ, LOOK_R - 0.3, h); B_ = P(BRIDGE_AZ, GP_R - GP_RAD + 0.3, h)
    d = B_ - A_; L = np.linalg.norm(d); t = d / L; side = U(*np.cross(UP, t))
    hw = 1.7
    A2 = P(BRIDGE_AZ, LOOK_R + 0.02, h); B2 = P(BRIDGE_AZ, GP_R - GP_RAD - 0.02, h); L2 = np.linalg.norm(B2 - A2)
    n = int(L2 / 0.42); pitch = L2 / n
    for i in range(n):
        cc = A2 + t * (pitch * (i + 0.5)) - UP * 0.07
        bbox(vis, "sunplank", cc + side * rng.uniform(-0.04, 0.04), [t, UP, side], [pitch / 2 - 0.03, 0.07, hw + rng.uniform(-0.05, 0.06)], 0.02, 2.0)
    for sg in (-1, 1):
        beam(vis, "sunwood_dk", A_ + side * sg * (hw - 0.15) - UP * 0.32, B_ + side * sg * (hw - 0.15) - UP * 0.32, 0.3, 0.36)
        sweep(vis, "glow_gold", np.array([A_ + side * sg * (hw + 0.05) - UP * 0.32, B_ + side * sg * (hw + 0.05) - UP * 0.32]), circle(0.04, 4), tile=(3, 1))
        railing(vis, [A_ + t * 0.6 + side * sg * (hw - 0.05), B_ - t * 0.6 + side * sg * (hw - 0.05)], every=2.4)
    for f in np.linspace(0.12, 0.88, 4):
        q = A_ + d * f
        for sg in (-1, 1): lantern(vis, q + side * sg * (hw - 0.05) + UP * (RAIL_H + 0.55), 0.7)
        string_lights(vis, q + side * (hw - 0.05) + UP * (RAIL_H + 2.6), q - side * (hw - 0.05) + UP * (RAIL_H + 2.6), 0.4, 5)
    for f in np.linspace(0.12, 0.88, 4):
        for sg in (-1, 1): post(vis, A_ + d * f + side * sg * (hw - 0.05), RAIL_H + 2.6, 0.2, "sunwood", col=False)
    prism(cm, Polygon([(p[0], p[2]) for p in (A_ - side * hw, B_ - side * hw, B_ + side * hw, A_ + side * hw)]), A_[1], 0.4)
    c = P(BRIDGE_AZ, GP_R, h); cpoly = disc(c[0], c[2], GP_RAD, 64)
    prism_geo(vis, cpoly, F0 + h, 0.7, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0)
    prism(cm, cpoly, F0 + h, 0.7)
    rim = np.array([c + [GP_RAD * math.cos(a) * 1.005, -0.35, GP_RAD * math.sin(a) * 1.005] for a in np.linspace(0, 2 * math.pi, 65)])
    sweep(vis, "glow_gold", rim, circle(0.05, 4), tile=(3, 1))
    inwards = (BRIDGE_AZ + 180) % 360
    def rail_arc(a0, a1): railing(vis, [c + [(GP_RAD - 0.15) * math.cos(math.radians(a)), 0, (GP_RAD - 0.15) * math.sin(math.radians(a))] for a in np.linspace(a0, a1, 26)])
    gap_in = math.degrees(1.9 / GP_RAD); gap_out = 26.0
    rail_arc(inwards + gap_in, inwards + 180 - gap_out); rail_arc(inwards + 180 + gap_out, inwards + 360 - gap_in)
    pc = c + polar(inwards, 2.6) * [1, 0, 1]
    post(vis, pc, 5.2, 0.5, "sunwood")
    for a in (0, 120, 240):
        arm = pc + polar(a, 0.9) * [1, 0, 1] + UP * 4.7
        beam(vis, "sunwood", pc + UP * 4.9, arm, 0.14, 0.16); lantern(vis, arm - UP * 0.7, 1.0, 0.25)
    for a in (BRIDGE_AZ - 22, BRIDGE_AZ + 22):
        top = c + polar(a - BRIDGE_AZ + inwards, GP_RAD - 1.0) * [1, 0, 1] - UP * 0.7
        bot = P(BRIDGE_AZ + (a - BRIDGE_AZ) * 0.4, GP_R - 9.0, h - 14.0)
        sweep(vis, "sunwood_dk", np.array([top, (top + bot) / 2 + polar(BRIDGE_AZ, 2.5) * [1, 0, 1], bot]), rounded_rect(0.6, 0.7, 0.15, seg=0), tile=(3, 1), cap=True)
    for a in np.linspace(BRIDGE_AZ - 60, BRIDGE_AZ + 60, 3):
        banner(vis, c + polar(a, GP_RAD + 0.15) * [1, 0, 1] - UP * 0.7, polar(a, 1.0), 1.4, 3.4)
    return dict(glyde_point=[float(v) for v in c])

def ground_lamps():
    tint([1, 1, 1])
    for a in np.arange(8.0, 360.0, 24.0):
        if any(abs(((a - z + 180) % 360) - 180) < 9 for z in (DOOR_AZ, 30.0, 215.0, 95.0)): continue
        b = P(a, TIERS[0]["r_e"] + 1.6, 0.0)
        post(vis, b, 3.0, 0.26, "sunwood"); beam(vis, "sunwood", b + UP * 2.9, b + UP * 2.9 + U(*polar(a, 1.0)) * 0.7, 0.12, 0.14)
        lantern(vis, b + UP * 2.4 + U(*polar(a, 1.0)) * 0.7, 0.8, 0.3)

# ================================================================== the golden sky dome
def sky():
    g = Geo(); nlat, nlon = 24, 64
    lat = np.linspace(-math.pi / 2, math.pi / 2, nlat + 1); lon = np.linspace(0, 2 * math.pi, nlon + 1)
    Pq = np.array([[[math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)] for lo in lon] for la in lat])
    UV = np.stack(np.broadcast_arrays(lon[None, :] / (2 * math.pi), (lat[:, None] + math.pi / 2) / math.pi), -1)
    grid(g, "sky_gold", Pq, UV); fix(g, "sky_gold", lambda V: -V); g.parts["sky_gold"]["N"][-1] = -g.parts["sky_gold"]["V"][-1]
    write_visual("own_sky_gold", g)

# ================================================================== AO bake into the vertex colours
NO_AO = ("window", "glow_", "banner", "sky_gold", "paper_", "stained", "fire")
def bake_ao(geo, extra_V=None, extra_F=None, rays=18, dist=4.5):
    Vt, Ft = geo.tris()
    if extra_V is not None: Ft = np.concatenate([Ft, extra_F + len(Vt)]); Vt = np.concatenate([Vt, extra_V])
    bvh = BVHTree.FromPolygons([Vector(p) for p in Vt], Ft.tolist(), epsilon=0.0)
    # cosine-weighted hemisphere directions (fixed set, rotated into each normal's frame)
    k = np.arange(rays) + 0.5; phi = k * 2.399963; cz = np.sqrt(1 - k / rays); sz = np.sqrt(k / rays)
    D = np.column_stack([np.cos(phi) * sz, np.sin(phi) * sz, cz])
    colors = {}
    for mat, p in geo.parts.items():
        if not p["V"]: continue
        V = np.concatenate(p["V"]); N = np.concatenate(p["N"]); Tn = np.concatenate(p["T"]) if "T" in p else np.ones_like(V)
        if mat.startswith(NO_AO): colors[mat] = np.ones((len(V), 3)); continue
        ao = np.ones(len(V))
        for i in range(len(V)):
            n = N[i]; a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
            t1 = np.cross(n, a); t1 /= np.linalg.norm(t1) + 1e-12; t2 = np.cross(n, t1)
            o = Vector(V[i] + n * 0.03); hits = 0.0
            for d_ in D:
                dv = t1 * d_[0] + t2 * d_[1] + n * d_[2]
                loc, nrm, idx, dd = bvh.ray_cast(o, Vector(dv), dist)
                if loc is not None: hits += 1.0 - 0.6 * (dd / dist)
            ao[i] = 1.0 - 0.78 * hits / rays
        colors[mat] = np.clip(ao[:, None] ** 1.15 * Tn, 0, 1)
    return colors

if __name__ == "__main__":
    MATS.update({
        "siding_b": dict(base="own_siding_c", normal="own_siding_n", emis="own_siding_c", tint=(0.78, 0.6, 0.5), glow=(0.8, 0.55, 0.42), strength=0.3, rough=0.8),
        "siding_c": dict(base="own_siding_c", normal="own_siding_n", emis="own_siding_c", tint=(1.12, 1.06, 0.92), glow=(1.0, 0.92, 0.72), strength=0.34, rough=0.78),
        "siding_d": dict(base="own_siding_c", normal="own_siding_n", emis="own_siding_c", tint=(0.66, 0.74, 0.7), glow=(0.6, 0.72, 0.66), strength=0.3, rough=0.8),
        "panel": dict(base="own_sunwood_c", normal="own_sunwood_n", emis="own_sunwood_c", tint=(1.1, 0.98, 0.86), glow=(1.0, 0.85, 0.62), strength=0.42, rough=0.7),
        "book": dict(base="own_sunwood_c", emis="own_sunwood_c", tint=(0.9, 0.8, 0.75), glow=(0.7, 0.6, 0.5), strength=0.35, rough=0.8),
        "linen": dict(base="own_siding_c", emis="own_siding_c", tint=(1.6, 1.5, 1.35), glow=(1.0, 0.95, 0.85), strength=0.5, rough=0.95),
        "soot": dict(base="own_sunwood_c", tint=(0.12, 0.08, 0.06), rough=1.0),
        "fire": dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1.0, 0.55, 0.2), strength=3.0, rough=0.5, double=True),
        "core_wall": dict(base="own_siding_c", normal="own_siding_n", emis="own_siding_c", tint=(1.05, 0.9, 0.75), glow=(0.9, 0.72, 0.5), strength=0.3, rough=0.8),
        "paper_a": dict(base="own_paper_c", emis="own_paper_c", tint=(1, 0.9, 0.7), glow=(1.0, 0.72, 0.35), strength=1.9, rough=0.9, double=True),
        "paper_b": dict(base="own_paper_c", emis="own_paper_c", tint=(1, 0.75, 0.75), glow=(1.0, 0.5, 0.45), strength=1.8, rough=0.9, double=True),
        "paper_c": dict(base="own_paper_c", emis="own_paper_c", tint=(1, 0.97, 0.9), glow=(1.0, 0.9, 0.7), strength=1.7, rough=0.9, double=True),
        "stained": dict(base="own_stained_c", emis="own_stained_c", tint=(1, 1, 1), glow=(1, 1, 1), strength=1.6, rough=0.3),
        "plaster": dict(base="own_plaster_c", normal="own_plaster_n", emis="own_plaster_c", tint=(1, 1, 1), glow=(0.95, 0.85, 0.7), strength=0.35, rough=0.9),
        "rug": dict(base="own_rug_c", emis="own_rug_c", tint=(1, 1, 1), glow=(0.9, 0.8, 0.7), strength=0.45, rough=0.95),
        "shutter": dict(base="own_sunwood_c", normal="own_sunwood_n", emis="own_sunwood_c", tint=(0.6, 0.75, 0.7), glow=(0.6, 0.8, 0.7), strength=0.18, rough=0.75),
        "leaf": dict(base="own_moss_c", normal="own_moss_n", emis="own_moss_c", tint=(0.7, 1.15, 0.6), glow=(0.55, 1.0, 0.5), strength=0.55, rough=0.8, ns=0.6),
        "leaf_d": dict(base="own_moss_c", emis="own_moss_c", tint=(0.7, 1.15, 0.6), glow=(0.55, 1.0, 0.5), strength=0.6, rough=0.8, double=True),
        "glow_pink": dict(base="own_glow_violet", emis="own_glow_violet", tint=(1, 0.7, 0.85), glow=(1.0, 0.6, 0.8), strength=2.0, rough=0.4),
    })
    MATS.update(KIT.KIT_MATS)
    lift_door(); core(); ramp()
    sign_at("wd_lift", P(DOOR_AZ, R_CORE + 0.45, DOOR_H + 0.75), polar(DOOR_AZ, 1.0), 0.36)
    foot = P(RAMP_AZ0 + 7.0, (RAMP_R0 + RAMP_R1) / 2, 3.1)
    sign_at("wd_lookout", foot, (P(DOOR_AZ, (RAMP_R0 + RAMP_R1) / 2, 3.1) - foot) * [1, 0, 1], 0.26)
    sign_at("wd_down", P(RAMP_END - 14.0, (RAMP_R0 + RAMP_R1) / 2, LOOK_H + 2.7), polar(RAMP_END - 14.0, 1.0), 0.24)
    for T in TIERS: tier(T)
    meta = lookout(); meta.update(skybridge()); ground_lamps()
    V, F = cm.arrays(); oe = closed_edges(V, F)
    print("solid open edges", oe, "| visual", vis.count(), "tris")
    nc = write_col("own_treehouse", V, F)
    # the crown floor under it takes part in the AO (contact shadows at the foot of every wall)
    fl = disc(0, 0, 60.0, 64); pts, Tf = tri_poly(fl)
    Vf = np.column_stack([pts[:, 0], np.full(len(pts), F0), pts[:, 1]])
    import time; t0 = time.time()
    cols = bake_ao(vis, Vf, Tf)
    print("AO baked in %.0f s" % (time.time() - t0))
    write_visual("own_treehouse", vis, colors=cols)
    # (the cottages now live in the one file)
    Geo_empty = Geo(); Geo_empty.add("sunwood", np.zeros((3, 3)) + [0, F0 - 5, 0], np.tile([0, 1.0, 0], (3, 1)), np.zeros((3, 2)), np.array([[0, 1, 2]]))
    write_visual("own_th_houses", Geo_empty)
    sky()
    meta["furniture"] = FURN; meta["props"] = PROPS; meta["fires"] = FIRES; meta["signs"] = SIGNS
    meta.update(dict(ramp=[RAMP_AZ0, RAMP_RISE, RAMP_R0, RAMP_R1], tiers=[{k: v for k, v in T.items()} for T in TIERS], look=[LOOK_H, LOOK_R],
                     door=[DOOR_AZ, DOOR_HW, DOOR_H], bridge_az=BRIDGE_AZ, gp=[GP_R, GP_RAD], core=[R_IN, R_CORE]))
    save_meta("own_treehouse", meta)
    print("own_treehouse visual %d tris, solid %d" % (vis.count(), nc))
