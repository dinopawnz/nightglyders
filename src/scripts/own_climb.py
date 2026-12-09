"""v11 THE CLIMB (owner: "the center of the tree where we call the lift needs to have branches or rather ledges around the interior of
the trunk going all the way up so nightglyders can jump all the way up to the top of the tree ... not just an easy climb the stairs sort
of thing ... a little challenging and fun ... not too challenging ... make it so they can climb from floor to floor without the lift").

Glowing shelf-fungus LEDGES spiral up the inside of the trunk wall, with RIDING MOTHS that carry you across the hollow between rest
ledges (time your jump onto its back), in three stretches:
  1  Root Hall floor  -> a landing on the side of the Hearth bridge (79.8 m)     (stools from the floor, ledges, a moth, ledges)
  2  the other side of that bridge -> a landing on the Village bridge (159.5 m)  (ledges, a moth, ledges)
  3  the other side of the Village bridge -> a few ledges, a moth across to THE HEARTROOT: a glowing root hanging from the crown,
     shelves spiralling round it up through the gold-ringed hatch into the treehouse.
Jumps: rise 0.8-1.1 m, gaps 0.4-2.3 m (a NightGlyder jumps ~1.6 m up and can glide); rest ledges (violet rim) at every moth.
Every ledge is checked against the real solids (sim.py's one-sided collider scene): room to stand (2.4 m), nothing walkable within
2.6 m under it, no overlap with the bridges / tunnels / props; ledges that overlap each other in plan are >= 3 m apart in height.
usage: bvenv/bin/python own_climb.py [plan|build]"""
import bpy  # noqa
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
from own_poly import *
from shapely.geometry import Polygon, Point
from mathutils import Vector
MODE = sys.argv[-1] if sys.argv[-1] in ("plan", "build") else "plan"
import sim
from sim import COL
CRW = json.load(open(V3 + "own_crown.json"))
HX, HZ = CRW["hatch"][0], CRW["hatch"][2]; HATCH_RAD = CRW["hatch"][3]
ROOT_AZ = math.degrees(math.atan2(HZ, HX)) % 360; ROOT_R = math.hypot(HX, HZ)
BR = {1: (C["doors"][0][0], C["doors"][0][1], 3.37, wall(C["doors"][0][0], C["doors"][0][1] + 3) - 0.05),
      2: (C["doors"][1][0], C["doors"][1][1], 3.37, wall(C["doors"][1][0], C["doors"][1][1] + 3) - 0.05)}
HW_BR = 2.0
rng = np.random.default_rng(77)

# ================================================================== shapes
BEAMS = [22.0, 66.0, 96.0, 150.0, 196.0]           # own_hollow's carved ring beams (stand 0.8 m off the wall, 1.3 m tall)
def wall_min(az0, az1, y0, y1):
    beam = any(y0 - 0.75 < b < y1 + 0.75 for b in BEAMS)
    return min(wall(a, y) for a in np.linspace(az0, az1, 7) for y in np.linspace(y0, y1, 5)) - (0.9 if beam else 0.0)
def wall_max(az0, az1, y0, y1):
    return max(wall(a, y) for a in np.linspace(az0, az1, 5) for y in np.linspace(y0, y1, 3))

class Ledge:
    """kind: 'ledge' (wall shelf), 'rest' (bigger wall shelf), 'stool' (free mushroom from the floor), 'root' (shelf on the heartroot),
    'land' (a landing beside a bridge, given as a polygon), 'rootbase' (ring platform round the root)"""
    def __init__(s, kind, az, y, W=3.3, D=2.7, poly=None, r=None, tag=""):
        s.kind, s.az, s.y, s.W, s.D, s.tag = kind, az % 360, y, W, D, tag
        s.r = r
        s.poly = poly if poly is not None else s.make()
    def make(s):
        if s.kind in ("ledge", "rest"):
            half = math.degrees(s.W / 2 / max(20.0, wall(s.az, s.y)))
            wmin = wall_min(s.az - half, s.az + half, s.y - 0.7, s.y + 0.2); wmax = wall_max(s.az - half, s.az + half, s.y - 0.7, s.y + 0.2)
            s.r_head = wall_min(s.az - half, s.az + half, s.y + 0.3, s.y + 2.7)          # the wall may lean in over the ledge
            s.D = max(s.D, wmin - s.r_head + 1.6)
            s.r_front = wmin - s.D; s.r_back = wmax + 0.6
            pts = []
            for u in np.linspace(-1, 1, 15):                  # the rounded front edge
                v = s.D * (1 - abs(u) ** 2.4) ** 0.5
                pts.append(polar(s.az + math.degrees(u * s.W / 2 / wmin), wmin - v)[[0, 2]])
            for u in np.linspace(1, -1, 5): pts.append(polar(s.az + math.degrees(u * s.W / 2 * 1.02 / wmin), s.r_back)[[0, 2]])
            s.cx = polar(s.az, wmin - s.D * 0.55)[[0, 2]]
            return Polygon(pts).buffer(0)
        if s.kind == "stool":
            c = polar(s.az, s.r)[[0, 2]]; s.cx = c; return Point(c).buffer(s.W / 2, 16)
        if s.kind == "root":                                  # a wedge round the heartroot (az = angle round the ROOT)
            ro = s.D; ri = 1.0; half = s.W
            A = np.linspace(s.az - half, s.az + half, 9)
            pts = [(HX + ro * math.cos(math.radians(a)), HZ + ro * math.sin(math.radians(a))) for a in A]
            pts += [(HX + ri * math.cos(math.radians(a)), HZ + ri * math.sin(math.radians(a))) for a in A[::-1]]
            s.cx = (HX + (ro + ri) / 2 * math.cos(math.radians(s.az)), HZ + (ro + ri) / 2 * math.sin(math.radians(s.az)))
            return Polygon(pts)
        if s.kind == "rootbase":
            s.cx = (HX + 2.6 * math.cos(math.radians(s.az)), HZ + 2.6 * math.sin(math.radians(s.az)))
            A = np.linspace(s.az - 75, s.az + 75, 21)
            pts = [(HX + s.D * math.cos(math.radians(a)), HZ + s.D * math.sin(math.radians(a))) for a in A] + \
                  [(HX + 1.0 * math.cos(math.radians(a)), HZ + 1.0 * math.sin(math.radians(a))) for a in A[::-1]]
            return Polygon(pts)
        raise ValueError(s.kind)
    def centre3(s): return np.array([s.cx[0], CF * 0 + s.y, s.cx[1]])

def bridge_landing(k, side, d0, d1, wout=4.2):
    """a landing joined to bridge k's side (side +1 = toward lower azimuth), flush with the deck, d0..d1 metres from the pod end"""
    az, y, r0, r1 = BR[k]; t = polar(az, 1.0); t = np.array([t[0], t[2]]); sd = np.array([t[1], -t[0]]) * side
    A = np.array(polar(az, r0)[[0, 2]])
    pts = [A + t * d0 + sd * HW_BR, A + t * d1 + sd * HW_BR, A + t * (d1 - 0.8) + sd * (HW_BR + wout), A + t * (d0 + 0.8) + sd * (HW_BR + wout)]
    L = Ledge("land", az, y, poly=Polygon([tuple(p) for p in pts]))
    L.cx = tuple(A + t * (d0 + d1) / 2 + sd * (HW_BR + wout / 2)); L.side = side; L.bridge = k
    return L

# ================================================================== the route (waypoints -> ledges)
def az_ext(L):
    """the foothold's azimuth extent (degrees, unwrapped round its own az)"""
    pts = np.array(L.poly.exterior.coords)
    az = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
    az = L.az + ((az - L.az + 180) % 360 - 180)
    return az.min(), az.max()
def at_az(L, a):
    """L with its azimuth unwrapped to sit near a"""
    return L.az + 360 * round((a - L.az) / 360)

def chain(A, B, n=None, gap=None, D=2.6, rise=1.0, a_hint=None):
    """try a few spacings, keep the one whose ledges are all clear"""
    if gap is None:
        best = None
        for g_ in (1.25, 1.15, 1.35, 1.05, 1.45):
            out = chain(A, B, n, g_, D, rise, a_hint)
            nb = sum(1 for L in out if check(L, out + [A, B]))
            if best is None or nb < best[0]: best = (nb, out)
            if nb == 0: break
        return best[1]
    return chain1(A, B, n, gap, D, rise, a_hint)
def chain1(A, B, n=None, gap=1.25, D=2.6, rise=1.0, a_hint=None):
    """ledges from foothold A up to foothold B along the wall (increasing azimuth), evenly spaced: n from the rise, widths fill
    the arc so every gap is ~`gap` metres"""
    a0 = az_ext(A)[1]; a_b = at_az(B, (a_hint if a_hint is not None else a0 + 60)); b_lo = a_b - (B.az - az_ext(B)[0])
    while b_lo < a0 + 5: b_lo += 360; a_b += 360
    dy = B.y - A.y
    if n is None: n = max(1, int(math.ceil(dy / rise)) - 1)
    out = []
    ym = (A.y + B.y) / 2; rr = wall(((a0 + b_lo) / 2) % 360, ym) - D * 0.5
    arc = math.radians(b_lo - a0) * rr
    W = arc / n - gap
    while W > 3.9: n += 1; W = arc / n - gap
    if W < 2.4: print("  (tight: %.1f m wide ledges between %s and %s)" % (W, A.kind, B.kind))
    if W > 4.2: print("  (loose: %.1f m wide ledges between %s and %s)" % (W, A.kind, B.kind))
    W = float(np.clip(W, 2.3, 4.2))
    for i in range(n):
        a = a0 + (b_lo - a0) * (i + 0.5) / n
        y = A.y + dy * (i + 1) / (n + 1)
        d = D + (0.45 if i % 4 == 1 else -0.3 if i % 4 == 3 else 0.0)
        out.append(Ledge("ledge", a, round(y, 2), W, d))
    return out

def route():
    S = {1: [], 2: [], 3: []}; MOTHS = []
    # ---------------- stretch 1: the Root Hall floor -> the Hearth bridge (side A)
    st = [Ledge("stool", a, y, W=2.5, r=r) for a, y, r in ((92, 1.3, 22.5), (99, 2.3, 24.8), (106, 3.3, 26.8), (113, 4.3, 28.6), (120, 5.3, 30.2))]
    S[1] += st
    r1a = Ledge("rest", 240, 22.0, 5.4, 3.6, tag="moth1a")
    w0 = Ledge("ledge", 125, 6.3, 3.0, 2.9)
    S[1] += [w0] + chain(w0, r1a) + [r1a]
    r1b = Ledge("rest", 345, 42.0, 5.4, 3.6, tag="moth1b")
    MOTHS.append(("moth1", r1a, r1b)); S[1] += [r1b]
    L1A = bridge_landing(1, +1, 45.0, 53.0, 6.0)
    S[1] += chain(r1b, L1A, a_hint=560) + [L1A]
    # ---------------- stretch 2: the Hearth bridge (side B) -> the Village bridge (side A)
    L1B = bridge_landing(1, -1, 41.0, 48.5, 5.6)
    r2a = Ledge("rest", 336, 100.0, 5.4, 3.4, tag="moth2a")
    S[2] += [L1B] + chain(L1B, r2a, a_hint=336) + [r2a]
    r2b = Ledge("rest", 52, 120.0, 5.4, 3.4, tag="moth2b")
    MOTHS.append(("moth2", r2a, r2b)); S[2] += [r2b]
    L2A = bridge_landing(2, +1, 25.5, 32.5, 3.8)
    S[2] += chain(r2b, L2A, D=2.5, a_hint=52 + 270) + [L2A]
    # ---------------- stretch 3: the Village bridge (side B) -> a moth across -> the Heartroot -> the hatch
    L2B = bridge_landing(2, -1, 25.5, 32.5, 3.8)
    r3a = Ledge("rest", 34, 166.6, 5.4, 3.4, tag="moth3a")
    S[3] += [L2B] + chain(L2B, r3a, D=2.5, a_hint=34 + 360) + [r3a]
    base_az = math.degrees(math.atan2(r3a.cx[1] - HZ, r3a.cx[0] - HX)) % 360          # the base faces the moth's side
    base = Ledge("rootbase", base_az, 184.0, D=4.0, tag="moth3b")
    MOTHS.append(("moth3", r3a, base)); S[3] += [base]
    # shelves round the root: 90 deg apart, ~1.0 m up, from the base to the crown floor (the last ones fit inside the hatch)
    y = 184.0; a = base_az + 45.0
    while y < CF - 1.1:
        y += 1.02; a += 90.0
        D = 3.3 if y < CF - 4.5 else HATCH_RAD - 0.4
        S[3].append(Ledge("root", a, round(y, 2), W=34.0, D=D))
    return S, MOTHS

# ================================================================== checks against the real solids
def clear_pts(L):
    """points that must be free: the standing space above the ledge's front part (2.4 m)"""
    poly = L.poly
    if L.kind in ("ledge", "rest"):
        core_ = poly.intersection(Point(0, 0).buffer(min(L.r_front + L.D - 0.6, L.r_head - 0.45), 96))
    else: core_ = poly.buffer(-0.25)
    if core_.is_empty: core_ = poly
    minx, miny, maxx, maxy = core_.bounds; pts = []
    for x in np.linspace(minx, maxx, 6):
        for z in np.linspace(miny, maxy, 6):
            if core_.contains(Point(x, z)): pts.append((x, z))
    return pts
OK_TAGS = {"own_hollow", "trunk_col"}
def check(L, mine):
    """-> list of problems"""
    bad = []
    pts = clear_pts(L)
    for x, z in pts:
        for dy in (0.35, 1.2, 2.2):
            loc, nrm, idx, dist = COL.bvh.find_nearest(Vector((x, L.y + dy, z)), 0.3)
            if loc is not None:
                tag = COL.tag[idx]
                if L.kind in ("land",) and tag.startswith("own_bridge"): continue
                bad.append("blocked by %s at %+.1f" % (tag, dy)); break
        else:
            # nothing walkable within 2.6 m under it (another walkway's headroom)
            h = sim.first_hit([COL], np.array([x, L.y - 0.65, z]), np.array([0, -1.0, 0]), 2.0)
            if h is not None and h[1][1] > 0.6 and L.kind not in ("root",) and h[4] not in OK_TAGS: bad.append("walkway %s %.1f m under it" % (h[4], h[3] + 0.65))
            continue
        break
    # our own ledges: overlapping in plan -> at least 3 m apart
    for M in mine:
        if M is L: continue
        if abs(M.y - L.y) < 3.0 and M.poly.buffer(0.05).intersects(L.poly) and not (M.kind == "land" and L.kind == "land"):
            bad.append("too close under/over another ledge (%.1f m)" % (M.y - L.y))
    return bad

def jump_ok(A, B):
    """rise and gap between consecutive footholds"""
    gap = A.poly.distance(B.poly); dy = B.y - A.y
    ok = (-1.0 <= dy <= 1.15 and 0.3 <= gap <= 2.9) or (dy < -1.0 and gap <= 4.5) or (abs(dy) < 0.05 and gap <= 0.15)
    return ok, gap, dy

# ================================================================== the visuals
GLOW = {"ledge": "glow_cyan", "rest": "glow_violet", "stool": "glow_cyan", "root": "glow_cyan", "land": "glow_gold", "rootbase": "glow_violet"}
def shelf_geo(g, cm_, L, thick=0.6):
    """flat mossy top, a rounded rim with a glowing band, a gilled underside curving back to the wall/stalk, a smaller lip below"""
    poly = L.poly.simplify(0.02)
    y = L.y
    flat_poly(g, "moss", poly, y, 1.6)
    ring = np.array(poly.exterior.coords)[:-1]
    if not Polygon(ring).exterior.is_ccw: ring = ring[::-1]
    m = len(ring); ring3 = np.array([[p[0], y, p[1]] for p in ring])
    # outward 2D normals of the ring (for the rim's roll)
    nrm = []
    for i in range(m):
        a, b = ring[i - 1], ring[(i + 1) % m]; t = (b - a) / (np.linalg.norm(b - a) + 1e-9); n2 = np.array([t[1], -t[0]])
        p = ring[i] + n2 * 0.05
        if poly.contains(Point(*p)): n2 = -n2
        nrm.append([n2[0], 0, n2[1]])
    nrm = np.array(nrm)
    prof = [(0.0, 0.0), (0.06, -0.06), (0.08, -0.18), (0.06, -0.3), (0.0, -0.4), (-0.12, -0.5), (-0.3, -0.56)]
    rows = np.array([ring3 + nrm * dx + [0, dy, 0] for dx, dy in prof])
    rows = np.concatenate([rows, rows[:, :1]], 1)
    L_ = arclen(rows, 1); V_ = arclen(rows, 0)
    UV = np.stack([L_ / 2.0, V_ / 0.6], -1)
    g_bark = "wood"
    for i in range(len(prof) - 1):
        mat = GLOW[L.kind] if i == 2 else g_bark
        grid(g, mat, rows[i:i + 2], UV[i:i + 2])
        p_ = g.parts[mat]
        nn = p_["N"][-1]; vv = p_["V"][-1]
        cen = np.array([np.mean(ring3[:, 0]), y - 0.3, np.mean(ring3[:, 2])])
        if np.mean(np.einsum("ij,ij->i", nn, (vv - cen) * [1, 0.3, 1])) < 0: p_["F"][-1] = p_["F"][-1][:, ::-1]; p_["N"][-1] = -nn
    # underside: the rim's bottom ring drawn in to a point under the shelf's middle (gills = violet glow streak texture)
    bot = rows[-1]; c3 = np.array([L.cx[0], y - 1.25, L.cx[1]]) if L.kind != "stool" else np.array([L.cx[0], y - 0.9, L.cx[1]])
    U3 = np.array([bot, bot * 0.55 + c3 * 0.45 + [0, -0.15, 0], c3[None, :].repeat(len(bot), 0)])
    grid(g, "glow_violet" if L.kind in ("rest", "rootbase") else "wood_dk", U3, np.stack(np.broadcast_arrays(np.linspace(0, m / 2, m + 1)[None, :], np.array([[0.0], [0.5], [1.0]])), -1))
    p_ = g.parts["glow_violet" if L.kind in ("rest", "rootbase") else "wood_dk"]
    if np.mean(p_["N"][-1][:, 1]) > 0: p_["F"][-1] = p_["F"][-1][:, ::-1]; p_["N"][-1] = -p_["N"][-1]
    # the solid
    prism(cm_, L.poly, y, thick)

def stool_geo(g, cm_, L):
    shelf_geo(g, cm_, L, 0.5)
    c = np.array([L.cx[0], 0.0, L.cx[1]])
    st = np.array([[c + [0.38 * math.cos(a) * (1 + 0.25 * (1 - f)), y_, 0.38 * math.sin(a) * (1 + 0.25 * (1 - f))] for a in np.linspace(0, 2 * math.pi, 13)]
                   for f, y_ in ((0.0, 0.3), (0.5, L.y * 0.5), (1.0, L.y - 0.8))])
    st = st + [0, 0.1, 0]
    grid(g, "bark", st, np.stack(np.broadcast_arrays(np.linspace(0, 2, 13)[None, :], np.array([[0.0], [0.6], [1.2]])), -1))
    p_ = g.parts["bark"]
    if np.mean(np.einsum("ij,ij->i", p_["N"][-1], (p_["V"][-1] - c) * [1, 0, 1])) < 0: p_["F"][-1] = p_["F"][-1][:, ::-1]; p_["N"][-1] = -p_["N"][-1]
    prism(cm_, Point(L.cx).buffer(0.45, 10), L.y - 0.5, L.y - 0.5)

def heartroot(g, cm_, y_bot=176.0):
    """the root column: from a tendrilled tip under the base platform up through the hatch, flaring into a stump above the floor"""
    y_top = CF + 1.9
    path = []
    for f in np.linspace(0, 1, 30):
        y = y_bot + (y_top - y_bot) * f
        wob = 0.35 * math.sin(f * 9.0) * (1 - f)
        path.append([HX + wob, y, HZ + 0.3 * math.cos(f * 7.0) * (1 - f)])
    path = np.array(path)
    def rad(f):
        return 0.55 + 0.75 * min(1, f * 4) + (0.5 * max(0, (f - 0.93) / 0.07) ** 2)
    rings = []
    for i, p in enumerate(path):
        f = i / (len(path) - 1); r = rad(f); tw = f * 160
        rings.append([p + [r * (1 + 0.1 * math.sin(math.radians(a * 5 + tw))) * math.cos(math.radians(a)), 0, r * (1 + 0.1 * math.sin(math.radians(a * 5 + tw))) * math.sin(math.radians(a))] for a in np.linspace(0, 360, 17)])
    R = np.array(rings)
    grid(g, "bark", R, np.stack(np.broadcast_arrays(np.linspace(0, 2, 17)[None, :], (path[:, 1:2] - y_bot) / 3.0), -1))
    p_ = g.parts["bark"]; c_ = np.repeat(path, 17, 0)
    if np.mean(np.einsum("ij,ij->i", p_["N"][-1], (p_["V"][-1] - c_) * [1, 0, 1])) < 0: p_["F"][-1] = p_["F"][-1][:, ::-1]; p_["N"][-1] = -p_["N"][-1]
    # a glowing vein spiralling up it, and a cap on the stump
    vein = np.array([path[i] + [ (rad(i / 29) + 0.04) * math.cos(math.radians(i * 47)), 0, (rad(i / 29) + 0.04) * math.sin(math.radians(i * 47))] for i in range(30)])
    sweep(g, "glow_gold", vein, circle(0.05, 4), tile=(3, 1))
    top = R[-1]; cap = np.concatenate([top, [path[-1] + [0, 0.25, 0]]])
    k = len(top); Fc = np.array([[j, (j + 1) % k, k] for j in range(k)])
    g.add("wood", cap, np.tile([0, 1.0, 0], (len(cap), 1)), cap[:, [0, 2]] / 1.0, Fc)
    p_ = g.parts["wood"]
    if np.mean(p_["N"][-1][:, 1]) < 0 or True:
        nn = np.cross(cap[Fc[0, 1]] - cap[Fc[0, 0]], cap[Fc[0, 2]] - cap[Fc[0, 0]])
        if nn[1] < 0: p_["F"][-1] = p_["F"][-1][:, ::-1]
    # tendrils hanging from the tip
    for a in range(0, 360, 60):
        q0 = path[0] + [0.4 * math.cos(math.radians(a)), 0.8, 0.4 * math.sin(math.radians(a))]
        q = np.array([q0 + [0.5 * f * math.cos(math.radians(a)), -5.0 * f, 0.5 * f * math.sin(math.radians(a))] for f in np.linspace(0, 1, 5)])
        sweep(g, "glow_cyan", q, circle(0.05, 3), tile=(1, 1))
    prism(cm_, Point(HX, HZ).buffer(1.2, 16), y_top, y_top - 183.0)

def moth_park(L, other):
    """where a moth waits beside a rest ledge: its 6.2 m back next to the ledge's front, toward the other end"""
    c = np.array([L.cx[0], L.cx[1]])
    if L.kind == "rootbase":
        d = np.array(other.cx) - np.array([HX, HZ]); d /= np.linalg.norm(d); p = np.array([HX, HZ]) + d * (L.D + 3.5)
    else:
        d = -np.array(polar(L.az, 1.0)[[0, 2]]); p = np.array(polar(L.az, L.r_front)[[0, 2]]) + d * 3.45
    return [float(p[0]), float(L.y - 0.9 + 0.02), float(p[1])]

# ================================================================== run
if __name__ == "__main__":
    S, MOTHS = route()
    allL = [L for k in S for L in S[k]]
    # repair: a wall ledge that is blocked is nudged round the wall / made deeper, keeping its jumps
    for k in S:
        for i, L in enumerate(S[k]):
            if L.kind != "ledge" or not check(L, allL): continue
            best = None
            for da in (1.5, -1.5, 3.0, -3.0, 4.5, -4.5, 6.0, -6.0, 7.5, -7.5, 9.0):
                for dd in (0.0, 0.6, 1.2, 2.0, 3.0):
                  for dyy in (0.0, 0.2, -0.2, 0.35, -0.35):
                   for ww in (L.W, 2.4, 2.0):
                    M = Ledge("ledge", L.az + da, L.y + dyy, ww, L.D + dd)
                    if check(M, [x for x in allL if x is not L]): continue
                    ok1 = i == 0 or jump_ok(S[k][i - 1], M)[0]; ok2 = i == len(S[k]) - 1 or jump_ok(M, S[k][i + 1])[0]
                    if ok1 and ok2: best = M; break
                   if best: break
                  if best: break
                if best: break
            if best: S[k][i] = best; allL = [L_ for kk in S for L_ in S[kk]]
    nbad = 0
    for k in S:
        print("stretch %d: %d footholds, y %.1f -> %.1f" % (k, len(S[k]), S[k][0].y, S[k][-1].y))
        prev = None
        for i, L in enumerate(S[k]):
            pr = check(L, allL)
            msg = ""
            if prev is not None and not any(prev.tag + "/" + L.tag == m[1].tag + "/" + m[2].tag for m in MOTHS):
                ok, gap, dy = jump_ok(prev, L)
                if not ok: pr.append("JUMP gap %.1f rise %.2f" % (gap, dy))
            if pr: nbad += 1; print("   #%d %s az %.0f y %.1f: %s" % (i, L.kind, L.az, L.y, "; ".join(pr[:3])))
            prev = L
    print("problems:", nbad)
    # the moths' flight corridors: a 6.2 m back + 2.6 m of rider must pass clear of every solid and every ledge
    from shapely.geometry import LineString
    for name, A_, B_ in MOTHS:
        pa, pb = np.array(moth_park(A_, B_)), np.array(moth_park(B_, A_)); worst = (9, None)
        d = pb - pa; side = np.cross([0, 1.0, 0], d); side = side / (np.linalg.norm(side) + 1e-9)
        for f in np.linspace(0.04, 0.96, 60):
            q = pa + d * f
            for sx in (-3.1, 0, 3.1):
                for dy in (-0.4, 1.0, 2.6):
                    loc, nrm, idx, dist = COL.bvh.find_nearest(Vector(q + side * sx + [0, dy, 0]), 2.0)
                    if loc is not None and dist < worst[0]: worst = (dist, COL.tag[idx], np.round(q, 1))
        line = LineString([(pa[0], pa[2]), (pb[0], pb[2])]).buffer(3.6)
        hit = [L for L in allL if L not in (A_, B_) and L.poly.intersects(line) and min(pa[1], pb[1]) - 1.0 < L.y < max(pa[1], pb[1]) + 3.5]
        hit = [L for L in hit if abs(L.y - (pa[1] + (pb[1] - pa[1]) * (np.clip(LineString([(pa[0], pa[2]), (pb[0], pb[2])]).project(Point(L.cx)) / np.linalg.norm(d[[0, 2]]), 0, 1)))) < 3.2]
        print("  %s: %.0f m flight, %.1f m up; nearest solid %.2f m (%s); ledges in the way: %d" % (name, np.linalg.norm(d), d[1], worst[0], worst[1], len(hit)))
    gaps = []
    for k in S:
        for A_, B_ in zip(S[k][:-1], S[k][1:]): gaps.append(jump_ok(A_, B_)[1])
    gaps = np.array(gaps); print("  gaps: median %.2f, >2.4 m: %d, < 0.5 m: %d" % (np.median(gaps), (gaps > 2.4).sum(), (gaps < 0.5).sum()))
    if MODE == "build":
        vis = Geo(); top = Geo(); cmb = ColMesh()
        for L in allL:
            g = top if L.y > CF - 3.0 else vis
            if L.kind == "stool": stool_geo(g, cmb, L)
            else: shelf_geo(g, cmb, L, 0.6 if L.kind != "land" else 0.5)
        heartroot(vis, cmb)
        V, F = cmb.arrays(); print("climb solid open edges", closed_edges(V, F))
        write_visual("own_climb", vis); write_visual("own_climb_top", top); write_col("own_climb", V, F)
        moths = []
        for name, A_, B_ in MOTHS:
            pa, pb = moth_park(A_, B_), moth_park(B_, A_)
            moths.append(pa + pb)
        lands = {"b%d%s" % (L.bridge, "A" if L.side > 0 else "B"): [float(L.cx[0]), L.y, float(L.cx[1])] for L in allL if L.kind == "land"}
        start = S[1][0]
        save_meta("own_climb", {"moths": moths, "lands": lands, "start": [float(start.cx[0]), 0.4, float(start.cx[1])],
                                "chain": [[L.kind, float(L.cx[0]), L.y, float(L.cx[1])] for k in S for L in S[k]],
                                "polys": [[[round(x, 2), round(z, 2)] for x, z in np.array(L.poly.simplify(0.1).exterior.coords)] for k in S for L in S[k]],
                                "pairs": [[A_.tag, B_.tag] for _, A_, B_ in MOTHS],
                                "stretch": {str(k): len(S[k]) for k in S}})
        print("own_climb visual %d tris (+%d at the hatch), %d footholds, %d moths" % (vis.count(), top.count(), len(allL), len(moths)))
