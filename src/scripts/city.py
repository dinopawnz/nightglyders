import os
"""NightGlyder world-tree city layout -> meshy/city.json (render + MML share this)
All units metres, MML space (y up). Tree centre at x=0,z=0, ground y=0."""
import json, math, numpy as np, pygltflib, sys
from scipy.optimize import brentq as _brentq
def brentq(f, a, b):
    try: return _brentq(f, a, b)
    except ValueError:
        xs = np.linspace(a, b, 80); ys = [f(x) for x in xs]
        for i in range(len(xs) - 1):
            if ys[i] == 0 or ys[i] * ys[i + 1] < 0: return _brentq(f, xs[i], xs[i + 1])
        return xs[int(np.argmin(np.abs(ys)))]

PREP = "/home/claude/ng/meshy/prep/"
# (meshy/prep is not in the repo: when it is missing, the trunk's median bark radius comes from meshy/r_out_samples.json,
#  measured back out of the v7 layout at every height the layout asks about, and the branch length is the v7 one)
PROF = json.load(open(PREP + "profiles.json")) if os.path.exists(PREP + "profiles.json") else None
_ROS = json.load(open("/home/claude/ng/meshy/r_out_samples.json")) if PROF is None else None
def verts(n):
    g = pygltflib.GLTF2().load(PREP + n + ".glb"); blob = g.binary_blob(); out = []
    for m in g.meshes:
        for p in m.primitives:
            a = g.accessors[p.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            out.append(np.frombuffer(blob, dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3))
    return np.concatenate(out)

HG = json.load(open("/home/claude/ng/meshy/hgrid.json"))
def ground(x, z):
    S, R, H = HG["s"], HG["r"], HG["h"]
    fi, fj = (x + R) / S, (z + R) / S
    i0, j0 = int(math.floor(fi)), int(math.floor(fj)); vals = []
    for di in (0, 1):
        for dj in (0, 1):
            try: v = H[i0 + di][j0 + dj]
            except IndexError: v = None
            vals.append(v)
    if any(v is None for v in vals): return None
    tx, tz = fi - i0, fj - j0
    return (vals[0] * (1 - tx) * (1 - tz) + vals[1] * (1 - tx) * tz + vals[2] * tx * (1 - tz) + vals[3] * tx * tz)

items = []          # {"f", "t":[[x,y,z,rx,ry,rz,sx,sy,sz],...], "tag":...}
def put(f, *levels, **kw):
    it = {"f": f, "t": [list(map(lambda v: round(float(v), 3), l)) for l in levels]}
    it.update(kw); items.append(it); return it
def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1, sx=None, sy=None, sz=None):
    return [x, y, z, rx, ry, rz, sx if sx is not None else s, sy if sy is not None else s, sz if sz is not None else s]

# ---------------------------------------------------------------- trunk stack
CROWN_RY = 0.0
STACK = [  # name, y0, sxz, sy, ry
    ("trunk_base", -6.0, 130, 70, 0),
    ("trunk_mid", 72.0, 148, 74, 25),
    ("crown_fork", 200.0, 124, 82, CROWN_RY),
]
CUT = {"trunk_base": "trunk_base_e", "trunk_mid": "trunk_mid_e", "crown_fork": "crown_fork_e"}     # (_e: our cleaned copies, own_trunk_clean.py)
for n, y0, sxz, sy, ry in STACK:
    f = CUT.get(n, n)
    put(f, T(0, y0, 0, ry=ry, sx=sxz, sy=sy, sz=sxz), tag="trunk")
CROWN_FLOOR = 200.0 + 0.479 * 82

def r_out(y):
    """median outer bark radius at height y (the piece that covers y; top-most wins)"""
    if PROF is None:
        for yy, rr in _ROS:
            if abs(yy - y) < 0.002: return rr
        return float(np.interp(y, [a for a, b in _ROS], [b for a, b in _ROS]))
    best = None
    for n, y0, sxz, sy, ry in STACK:
        rows = PROF[n]; hi = rows[-1][0]
        u = (y - y0) / sy
        if 0 <= u <= hi:
            ys = [r[0] for r in rows]; rm = [r[2] for r in rows]
            best = float(np.interp(u, ys, rm)) * sxz
    return best if best is not None else 30.0

# ---------------------------------------------------------------- limb geometry (native limb_long: pivot at base, extends to -x)
LV = verts("limb_long") if os.path.exists(PREP + "limb_long.glb") else None
L_NAT = -LV[:, 0].min() if LV is not None else 1.904155
_LP = np.array(json.load(open("/home/claude/ng/meshy/v3/proxies.json"))["limb"])     # the walkable branch: [x, cy, cz, h, w]
def limb_section(u):
    """the WALKABLE top of the branch (its solid shape): top height above the axis / half width / lateral centre at fraction u"""
    x = -u * L_NAT
    row = np.array([np.interp(x, _LP[::-1, 0], _LP[::-1, k]) for k in range(5)])
    return float(row[1] + row[3]), float(row[4]), float(row[2])
def _old_limb_section(u):
    x = -u * L_NAT
    s = LV[np.abs(LV[:, 0] - x) < L_NAT * 0.02]
    z5, z95 = np.percentile(s[:, 2], [8, 92])
    core = s[(s[:, 2] > z5) & (s[:, 2] < z95)]
    return float(np.percentile(core[:, 1], 97)), float((z95 - z5) / 2), float((z95 + z5) / 2)

LEN, THK = 74.0, 86.0            # limb_long scale: along length, across
def Rm(a, ax):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    if ax == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if ax == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def limb_world(P, az, beta, nat, sl=LEN, st=THK):
    """native limb point -> world, same maths as the MML groups: T * Ry(180-az) * Rz(-beta) * S"""
    return np.array(P) + Rm(180 - az, "y") @ Rm(-beta, "z") @ (np.array(nat) * [sl, st, st])
def limb_point(P, az, beta, u):
    t, hw, zc = limb_section(u)
    return limb_world(P, az, beta, [-u * L_NAT, 0, zc]), t * THK, hw * THK
def limb_xf(P, az, beta, roll=0.0, sl=LEN, st=THK):
    return [T(P[0], P[1], P[2], ry=180 - az, rz=-beta), T(rx=roll, sx=sl, sy=st, sz=st)]

route = []   # ordered glide-route pieces (lighting / notes / checkpoints)
def limb(P, az, beta, role, roll=0.0, f="limb_long", sl=LEN, st=THK):
    it = put(f, *limb_xf(P, az, beta, roll, sl, st), tag="limb", role=role, col=f + "_col", lit=f + "_lit")
    if role.startswith("route"): route.append(it)
    return it

NPAIR = 3
D = [0.0]
gain = (CROWN_FLOOR - D[0]) / NPAIR
for k in range(1, NPAIR + 1): D.append(D[0] + gain * k)
U_HOP = 0.70
top0 = limb_section(0.05)[0]

_TP = json.load(open("/home/claude/ng/meshy/v3/trunk_profile.json"))
_PY = np.array(_TP["Y"]); _PO = np.array(_TP["outer"])
def bark(az, y):
    """the real bark radius (the solid trunk shell) in this direction at this height"""
    i = int(np.argmin(np.abs(_PY - y))); j = int(round((az % 360 - 1.875) / 3.75)) % 96
    return float(max(_PO[max(0, i - 1):i + 2, [(j + d) % 96 for d in (-1, 0, 1)]].max(), r_out(y)))
U_CUT = 0.108          # (native x = -U_CUT * L_NAT is where limb_long_c is cut)
CROWN_MEET = 60.5      # the crown bowl floor's edge: the last branch's top is level with the floor right there (no hump)
def pivot_for_deck(deck_y, az, beta, inset=14.0):
    """pivot inside the bark so the limb top where it leaves the (real, solid) bark is level with the deck floor"""
    if deck_y > CROWN_FLOOR - 1:
        # the crown: limb_long_c is cut by a VERTICAL plane through its top at U_CUT; that top edge sits exactly on the bowl
        # floor's edge (radius CROWN_MEET, height of the floor), so you walk straight off the floor onto the branch
        row = np.array([np.interp(-U_CUT * L_NAT, _LP[::-1, 0], _LP[::-1, k]) for k in range(5)])
        N = np.array([-U_CUT * L_NAT, row[1] + row[3], row[2]])
        O = Rm(180 - az, "y") @ Rm(-beta, "z") @ (N * [LEN, THK, THK])
        return np.array([CROWN_MEET * math.cos(math.radians(az)), deck_y, CROWN_MEET * math.sin(math.radians(az))]) - O
    else:
        r = bark(az, deck_y + 2) - inset
    P = np.array([r * math.cos(math.radians(az)), 0.0, r * math.sin(math.radians(az))])
    u_bark = inset / (L_NAT * LEN * math.cos(math.radians(beta)))
    c, t, _ = limb_point(P, az, beta, max(0.02, u_bark))
    P[1] = deck_y - (c[1] + t)
    return P

def pair(k, az):
    def solve(beta):
        P1 = pivot_for_deck(D[k], az, beta)
        hop, t1, hw1 = limb_point(P1, az, beta, U_HOP)
        rad = math.hypot(hop[0], hop[2])
        hop_az = math.degrees(math.atan2(hop[2], hop[0]))
        def place(dA):
            az2 = hop_az + dA
            P2 = pivot_for_deck(D[k + 1], az2, -beta)
            g = lambda u: math.hypot(*limb_point(P2, az2, -beta, u)[0][[0, 2]]) - rad
            u2 = brentq(g, 0.05, 1.0)
            c2, t2, hw2 = limb_point(P2, az2, -beta, u2)
            return az2, P2, u2, c2, t2, hw2
        def gap(dA):
            az2, P2, u2, c2, t2, hw2 = place(dA)
            return math.hypot(c2[0] - hop[0], c2[2] - hop[2]) - (hw1 + hw2 + 0.9)
        dA = brentq(gap, 0.3, 30)
        az2, P2, u2, c2, t2, hw2 = place(dA)
        dz = (c2[1] + t2) - (hop[1] + t1 + 1.3)
        return dz, dict(k=k, beta=beta, az_up=az, P_up=P1.tolist(), az_dn=az2, P_dn=P2.tolist(), u_dn=u2,
                        hop=hop.tolist(), hop_top=hop[1] + t1, dn_top=c2[1] + t2, hop_dn=c2.tolist(), w=2 * hw1, w2=2 * hw2)
    beta = brentq(lambda b: solve(b)[0], 5, 40)
    return solve(beta)[1]

route_specs = []
# first climb leaves the front-left of the tree (clear of the front gate at 65-90 deg).  v9: the start direction and the two spacings
# are tuned (own_fit_route.py) so that with the branches' REAL walking line the decks, doorways and crown notch stay exactly where
# the trunk is already cut (202.86 / 325.26 / 29.47 deg)
_RT = json.load(open("/home/claude/ng/meshy/route_tune.json")) if os.path.exists("/home/claude/ng/meshy/route_tune.json") else {"az0": 140.0, "s": [118.0, 118.0]}
az = float(os.environ.get("NG_AZ0", _RT["az0"])); SPACE = [float(os.environ.get("NG_S0", _RT["s"][0])), float(os.environ.get("NG_S1", _RT["s"][1]))]
for k in range(NPAIR):
    r = pair(k, az)
    # the middle line along each branch's walkable top (bots follow it the way a player follows the branch)
    r["path_up"] = [limb_point(np.array(r["P_up"]), r["az_up"], r["beta"], u)[0].tolist() for u in np.linspace(0.04, U_HOP, 40)]
    r["path_dn"] = [limb_point(np.array(r["P_dn"]), r["az_dn"], -r["beta"], u)[0].tolist() for u in np.linspace(r["u_dn"], U_CUT + 0.01 if k == NPAIR - 1 else 0.04, 40)]
    route_specs.append(r)
    limb(r["P_up"], r["az_up"], r["beta"], f"route{2*k}")
    limb(r["P_dn"], r["az_dn"], -r["beta"], f"route{2*k+1}", f="limb_long_c" if k == NPAIR - 1 else "limb_long")
    # a glowing lily pad grows between the two branches at the hop: step up onto it, then onto the next branch
    hx, hz = (r["hop"][0] + r["hop_dn"][0]) / 2, (r["hop"][2] + r["hop_dn"][2]) / 2
    ps = 4.5; top = (r["hop_top"] + r["dn_top"]) / 2      # small: it sits in the gap and must not overlap the branches
    put("own_pad", T(hx, top - 0.77 * ps, hz, ry=r["az_up"], s=ps), tag="limb", role=f"pad{k}", col="own_pad_col", lit="own_pad_lit")
    az = r["az_dn"] + (SPACE[k] if k < len(SPACE) else 118.0)

# ---------------------------------------------------------------- decoration: boughs, canopy, roots
rng = np.random.default_rng(7)
FINGERS = [(0.784, 1.314, -0.135), (0.429, 1.403, -0.619), (-0.041, 1.418, -0.765), (-0.811, 1.312, -0.05), (-0.512, 1.414, -0.507)]
cr = next(st for st in STACK if st[0] == "crown_fork")
def crown_pt(p):
    v = Rm(cr[4], "y") @ (np.array(p) * [cr[2], cr[3], cr[2]]); return v + [0, cr[1], 0]
tips = []
_WALLG = None
def unpoke(P, az, beta, roll, sl, st, margin=0.6, shorten=True):
    """v8: a decoration bough's root end must stay inside the bark, never poke into OUR hollow (own_hollow_profile.json) where
    it shows as a floating shard.  Slide the bough outward along its own axis until every vertex is behind the wall, and
    shorten it by the same amount so the tip (and its leaves) stays where it was.  Returns (P, sl, slide in m)."""
    global _WALLG
    if _WALLG is None:
        sys.path.insert(0, "/home/claude/ng/scripts"); from own_common import wall_grid, HY
        g = pygltflib.GLTF2().load("/home/claude/ng/meshy/v3/limb_long.glb"); blob = g.binary_blob(); vs = []
        for n in g.nodes:           # (the prepared limb_long: native frame, pivot at the base, extends to -x; dequantising node)
            if n.mesh is None: continue
            for pr in g.meshes[n.mesh].primitives:
                a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
                v = np.frombuffer(blob, np.float32, a.count * 3, (bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(float)
                assert not n.rotation and not n.matrix
                vs.append(v * (n.scale or [1, 1, 1]) + (n.translation or [0, 0, 0]))
        _WALLG = (wall_grid, HY, np.vstack(vs))
    wall_grid, HY, LVU = _WALLG
    P = np.array(P, float); out = limb_world(P, az, beta, [-1.0, 0, 0], 1, 1) - P; out /= np.linalg.norm(out)
    R = Rm(180 - az, "y") @ Rm(-beta, "z") @ Rm(roll, "x")
    slid = 0.0
    for _ in range(8):
        W = P + (R @ (LVU * [sl, st, st]).T).T
        ok = (W[:, 1] > HY[0]) & (W[:, 1] < CROWN_FLOOR - 0.3)
        if not ok.any(): break
        r = np.hypot(W[ok, 0], W[ok, 2]); a = np.degrees(np.arctan2(W[ok, 2], W[ok, 0])) % 360
        d = float((wall_grid(a, W[ok, 1]) - r).max())
        if d < -0.3: break
        s = d + margin; P = P + out * s; slid += s
        if shorten: sl = sl - s / L_NAT
    return P, sl, slid
UNPOKED = []
def bough(P, az, beta, sl, st, roll=0.0, f="limb_long", canopy=None, role="bough"):
    P0 = np.array(P, float); P, sl, slid = unpoke(P, az, beta, roll, sl, st, shorten=canopy is not None)   # leafy: keep the tip
    if slid > 0: UNPOKED.append((role, np.round(P0, 1).tolist(), round(slid, 1)))
    it = put(f, *limb_xf(P, az, beta, roll, sl, st), tag="limb", role=role, col=f + "_col", lit=f + "_lit")
    tip = limb_world(P, az, beta, [-L_NAT * 0.97, 0, 0], sl, st)
    mid = limb_world(P, az, beta, [-L_NAT * 0.78, 0, 0], sl, st)     # far enough out that the bough is walkable up to its leaves
    if canopy: tips.append((tip, mid, canopy, az))
    return it, tip
crown_boughs = []
for i, fp in enumerate(FINGERS):
    P = crown_pt(fp) - [0, 8, 0]
    az = math.degrees(math.atan2(P[2], P[0]))
    crown_boughs.append(bough(P, az + rng.uniform(-6, 6), rng.uniform(16, 26), 84 + rng.uniform(-6, 8), 76, roll=(rng.uniform(0, 360) - 180) / 22.5, canopy=rng.uniform(60, 72)))
    bough(P - [0, 18, 0], az + rng.choice([-1, 1]) * rng.uniform(26, 36), rng.uniform(4, 11), 76, 66, roll=(rng.uniform(0, 360) - 180) / 22.5, canopy=rng.uniform(52, 62))
# the crown opens to the front (+z): two long low boughs frame the view instead of fingers
for az in (52, 128):
    P = np.array([math.cos(math.radians(az)) * 42, CROWN_FLOOR - 20, math.sin(math.radians(az)) * 42])
    bough(P, az, rng.uniform(8, 14), 82, 70, roll=(rng.uniform(0, 360) - 180) / 22.5, canopy=rng.uniform(54, 62))
# mid-trunk boughs: bare, they carry the village (kept clear of the glide route)
route_dirs = [(r["az_up"], (r["P_up"][1] + r["hop"][1]) / 2) for r in route_specs] + [(r["az_dn"], (r["P_dn"][1] + r["hop_dn"][1]) / 2) for r in route_specs]
# each deck sits centred between the branch you arrive on and the branch you leave by; its doorway is in the middle of it
def _mid(a, b):
    d = ((b - a + 180) % 360) - 180; return (a + d / 2) % 360
DECK_AZ = [_mid(route_specs[0]["az_dn"], route_specs[1]["az_up"]), _mid(route_specs[1]["az_dn"], route_specs[2]["az_up"])]
if min(abs(((DECK_AZ[0] - route_specs[0]["az_dn"]) + 180) % 360 - 180), abs(((DECK_AZ[0] - route_specs[1]["az_up"]) + 180) % 360 - 180)) > 95: DECK_AZ[0] = (DECK_AZ[0] + 180) % 360
if min(abs(((DECK_AZ[1] - route_specs[1]["az_dn"]) + 180) % 360 - 180), abs(((DECK_AZ[1] - route_specs[2]["az_up"]) + 180) % 360 - 180)) > 95: DECK_AZ[1] = (DECK_AZ[1] + 180) % 360
DOOR_AZ = [(DECK_AZ[0], D[1]), (DECK_AZ[1], D[2])]
def clear(az, y):
    for a, h in DOOR_AZ:
        if abs((az - a + 180) % 360 - 180) < 30 and abs(y - h) < 45: return False
    for a, h in route_dirs:
        d = abs((az - a + 180) % 360 - 180)
        if d < 30 and abs(y - h) < 55: return False
    return True
def clearance(az, y):
    c = 180.0
    for a, h in DOOR_AZ:
        if abs(y - h) < 45: c = min(c, abs((az - a + 180) % 360 - 180))
    for a, h in route_dirs:
        if abs(y - h) < 55: c = min(c, abs((az - a + 180) % 360 - 180))
    return c
NOTCLEAR = []
mid_boughs = []
for y, az0 in ((104, 20), (126, 150), (148, 200), (170, 95), (186, 330), (118, 300)):     # v8: 260 -> 200 deg (260-15 all ran under the village deck or route branch)
    for tr in range(6):
        az = az0 + tr * 23
        if clear(az, y + 15): break
    r = r_out(y) - 14
    P = np.array([r * math.cos(math.radians(az)), y, r * math.sin(math.radians(az))])
    it, tip = bough(P, az, rng.uniform(6, 14), rng.uniform(54, 64), rng.uniform(58, 66), roll=(rng.uniform(0, 360) - 180) / 22.5, role="village")
    mid_boughs.append((it, P, az, tip))
# canopy: broad, flattened clusters on the bough tips and part-way along, so the crown reads as one spreading roof
# (canopy_lift.json: small lifts from canopy_clear.py so every branch stays walkable underneath the leaves)
_LIFT = json.load(open("/home/claude/ng/meshy/canopy_lift.json")) if os.path.exists("/home/claude/ng/meshy/canopy_lift.json") else {}
_ci = [0]
def canopy(x, y, z, **kw):
    k = _ci[0]; _ci[0] += 1
    return put("canopy_cluster", T(x, y + float(_LIFT.get(str(k), 0)), z, **kw), tag="canopy")
for tip, mid, cs, az in tips:
    canopy(tip[0], tip[1] + cs * 0.34, tip[2], ry=rng.uniform(0, 360), sx=cs, sy=cs * 0.66, sz=cs)
    canopy(mid[0], mid[1] + cs * 0.36, mid[2], ry=rng.uniform(0, 360), sx=cs * 0.7, sy=cs * 0.5, sz=cs * 0.7)
# filler ring between the boughs, higher up, closes the roof
for i in range(10):
    az = i * 36 + 18 + rng.uniform(-6, 6)
    r = rng.uniform(70, 120)
    cs = rng.uniform(58, 70)
    canopy(r * math.cos(math.radians(az)), CROWN_FLOOR + 92 + rng.uniform(-6, 10), r * math.sin(math.radians(az)), ry=rng.uniform(0, 360), sx=cs, sy=cs * 0.5, sz=cs)
# great surface roots arching out from the base
for i in range(9):
    az = i * 40 + rng.uniform(-8, 8) + 20
    if abs((az - 77.5 + 180) % 360 - 180) < 30: continue    # keep the gate approach clear
    if any(abs((az - r["az_up"] + 180) % 360 - 180) < 32 for r in route_specs[:1]) or any(abs((az - r["az_dn"] + 180) % 360 - 180) < 22 for r in route_specs[:1]):
        continue                                             # and the foot of the first climbing branch
    r = rng.uniform(104, 116)
    sc = rng.uniform(62, 74)
    x, z = r * math.cos(math.radians(az)), r * math.sin(math.radians(az)); gy = ground(x, z) or 0
    put("root_arch", T(x, gy - 4, z, ry=-az, sx=sc, sy=sc * 0.9, sz=sc * 0.8), tag="root", col="root_arch_col")

# ---------------------------------------------------------------- districts
DOORS = [(DECK_AZ[0], D[1]), (DECK_AZ[1], D[2])]
assert all(abs(a - b[1]) < 0.5 for a, b in zip((D[1], D[2]), DOOR_AZ))          # (azimuth, floor) of the trunk doorways (cut by cut_doors.py)
DECK_C = (-0.021, 0.407); DECK_PHI = -85.0; DECK_FLOOR = 0.762
def deck(k, A, floor_y):
    """OUR OWN deck (own_deck.py builds it in the deck's frame: trunk centre at the origin, its doorway along +x, floor at 0)"""
    return put("own_deck%d" % k, T(0, floor_y, 0, ry=-A), tag="deck", col="own_deck%d_col" % k)
def polar(az, r, y): a = math.radians(az); return [r * math.cos(a), y, r * math.sin(a)]
deck(1, DECK_AZ[0], D[1]); deck(2, DECK_AZ[1], D[2])
# OUR OWN walls inside the trunk: the smooth hollow wall + Root Hall floor + crown bowl floor, and the doorway tunnels
# (own_hollow.py / own_tunnel.py build them in world space; they replace the Meshy cut faces and the root_arch door frames)
put("own_hollow", T(), tag="trunk", col="own_hollow_col")
for k in (1, 2): put("own_tunnel%d" % k, T(), tag="tunnel", col="own_tunnel%d_col" % k)
put("own_tunnel_gate", T(), tag="tunnel", col="own_tunnel_gate_col")

# the elevator: a woven seed pod up the hollow heart of the trunk
POD_S = 5.0
STOPS = [("cave", -110.0), ("roots", 0.4), ("hearth", D[1]), ("village", D[2])]
ELEV = dict(s=POD_S, floor=0.226 * POD_S, stops=STOPS, door_az=[90.0, 77.5, DECK_AZ[0], DECK_AZ[1]])
# rope bridges across the hollow from the shaft to each doorway
INNER = {1: 34.0, 2: 36.0}
bridges_in = []
for k, (A, y) in enumerate(DOORS, start=1):
    _PI = np.array(_TP["inner"]); _i = int(np.argmin(np.abs(_PY - y))); _j = int(round((A % 360 - 1.875) / 3.75)) % 96
    r_in = float(_PI[max(0, _i - 1):_i + 2, [(_j + d) % 96 for d in (-2, -1, 0, 1, 2)]].max())
    r0, r1 = POD_S * 0.67 + 0.02, max(r_out(y) - 4, r_in + 2.0)   # pod floor edge -> well into the doorway tunnel: no gaps
    L = r1 - r0; mid = (r0 + r1) / 2
    p = polar(A, mid, y + 0.212 * 4.0 + 0.04)       # vine_bridge deck sits 0.212*sy below its pivot
    bridges_in.append(put("own_bridge%d" % k, T(), tag="bridge", col="own_bridge%d_col" % k))     # OUR OWN (own_small.py, world space)

rngd = np.random.default_rng(11)
def on_deck(A, y, r, f, s, ry=None, **kw):
    p = polar(A, r, y)
    return put(f, T(*p, ry=(-A + 90) if ry is None else ry, s=s), **kw)
# Root Hollow (inside the base): hearth, sleeping cots round the wall, glow plants, critters
for i in range(10):
    A = 110 + i * 32
    on_deck(A, 0.0, 30.0, "hammock_cot", 2.4, ry=-A + 90, tag="cot")
on_deck(200, 0.4, 18.0, "hearth", 4.0, tag="hearth")
on_deck(330, 0.4, 18.0, "hearth", 4.0, tag="hearth")
for i in range(12):
    A = i * 30 + 12
    on_deck(A, 0.0, rngd.uniform(32, 37), "glow_flora", rngd.uniform(2.2, 3.4), ry=rngd.uniform(0, 360), tag="flora")
for i in range(5):                            # critters keep clear of the gate path and the shaft
    on_deck(120 + i * 50 + rngd.uniform(-10, 10), 0.0, rngd.uniform(22, 30), "bark_critter", 1.1, ry=rngd.uniform(0, 360), tag="critter")
# Hearth Ring (deck 1): rows of hammock cots, two hearths, lanterns on the rail
for i in range(12):                             # beds lie radially, well out from the bark: a clear walkway ring stays by the trunk
    A = DECK_AZ[0] - 75 + i * 13.6
    if abs(((A - DECK_AZ[0]) + 180) % 360 - 180) < 12: continue      # keep the doorway's path clear
    on_deck(A, D[1], r_out(D[1]) + 30 + (i % 2) * 10, "hammock_cot", 2.4, ry=-A, tag="cot")
on_deck(DECK_AZ[0] - 30, D[1], r_out(D[1]) + 50, "hearth", 4.5, tag="hearth")
on_deck(DECK_AZ[0] + 30, D[1], r_out(D[1]) + 50, "hearth", 4.5, tag="hearth")
# Glyder Village (deck 2): a meeting hall, hearth, cots
on_deck(DECK_AZ[1] + 40, D[2], r_out(D[2]) + 36, "great_hall", 15, tag="hall", col="great_hall_col")
on_deck(DECK_AZ[1] - 30, D[2], r_out(D[2]) + 34, "hearth", 4.5, tag="hearth")
for i in range(8):
    A = DECK_AZ[1] - 70 + i * 6.0
    on_deck(A, D[2], r_out(D[2]) + 42, "hammock_cot", 2.4, ry=-A, tag="cot")
# The Glyder Lodge in the crown bowl
put("great_hall", T(0, CROWN_FLOOR - 0.509 * 22, 6, ry=180, s=22), tag="hall", col="great_hall_col")
# pods hang under the village boughs; lanterns hang everywhere
for it, P, az, tip in mid_boughs:
    for u in (0.35, 0.55, 0.75):
        c = limb_world(P, az, 0, [-L_NAT * u, 0, 0], 60, 60)
        c = limb_world(P, az, 10, [-L_NAT * u, -0.09, 0], 60, 60)
        put("pod_house", T(c[0], c[1] - 3, c[2], ry=rngd.uniform(0, 360), s=rngd.uniform(6.5, 8.0)), tag="pod", col="pod_house_col")
lant = 0
for r in route_specs:
    for which in ("P_up", "P_dn"):
        P = r[which]; az = r["az_up"] if which == "P_up" else r["az_dn"]; b = r["beta"] if which == "P_up" else -r["beta"]
        for u in (0.3, 0.5, 0.65):
            c, t, hw = limb_point(P, az, b, u)
            side = np.array([-math.sin(math.radians(az)), 0, math.cos(math.radians(az))]) * (hw + 0.5)
            q = c + side + [0, -t * 0.6, 0]
            put("seed_lantern", T(*q, ry=rngd.uniform(0, 360), s=1.6), tag="lantern"); lant += 1
for A in range(-90, 91, 14):
    put("seed_lantern", T(*polar(DECK_AZ[0] + A, r_out(D[1]) + 60, D[1] + 7.5), s=1.7), tag="lantern")
for A in range(-90, 91, 14):
    put("seed_lantern", T(*polar(DECK_AZ[1] + A, r_out(D[2]) + 60, D[2] + 7.5), s=1.7), tag="lantern")
# moths drift round the tree (animated in MML), critters on the decks
MOTHS = [(rngd.uniform(0, 360), rngd.uniform(60, 160), rngd.uniform(10, 260), rngd.uniform(3, 5)) for _ in range(14)]
for A, y in ((DECK_AZ[0] + 50, D[1]), (DECK_AZ[1] + 70, D[2]), (DECK_AZ[1] - 55, D[2])):
    on_deck(A, y, r_out(y) + 12, "bark_critter", 1.2, ry=rngd.uniform(0, 360), tag="critter")

# ---------------------------------------------------------------- the floating island + THE HOLLOW (the cave inside it)
put("own_island", T(), tag="island", col="own_island_col")          # OUR OWN island + cave (own_island.py, world space)
put("own_cave", T(), tag="cave", zone="c", col="own_cave_col")
FLOOR = -110.0                               # the giant lily pad that floors THE HOLLOW (inside the island's cone)
LILY_S = 95.0
CF = -85.0                                   # Roost Rush arena floor (lily pads floating over the lily lake)
ARENA_C = (0.0, 55.0)
PAD_S = 9.0; PETAL_R = 17.0
arena = dict(cf=CF, c=ARENA_C, pad_s=PAD_S, pad_top=0.77, petal_r=PETAL_R, perch_s=2.6, perch_top=round(json.load(open("/home/claude/ng/meshy/v3/proxies.json"))["perch_top"], 3))
petals = [[ARENA_C[0] + PETAL_R * math.cos(math.radians(a)), ARENA_C[1] + PETAL_R * math.sin(math.radians(a)), a] for a in range(0, 360, 45)]
petals.append([ARENA_C[0], ARENA_C[1], 0])
perches = []
for i in range(12):
    a = i * 30 + 15; r = 9.0 if i % 2 else 25.0
    perches.append([ARENA_C[0] + r * math.cos(math.radians(a)), ARENA_C[1] + r * math.sin(math.radians(a))])
arena["petals"] = petals; arena["perches"] = perches
# a rope-bridge ramp from the lily lake up to the arena (also the way back after you fall)
A0, A1 = np.array([70.0, FLOOR, -20.0]), np.array([17.7, CF, 37.3])
d = A1 - A0; hl = math.hypot(d[0], d[2]); Lr = math.hypot(hl, d[1]); mid = (A0 + A1) / 2
put("own_bridge_ramp", T(), tag="bridge", zone="c", col="own_bridge_ramp_col")     # OUR OWN (own_small.py, world space)
rngc = np.random.default_rng(5)
for i in range(22):                          # glowing plants over the lily lake
    a = rngc.uniform(0, 360); r = rngc.uniform(12, 80)
    x, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    if math.hypot(x - ARENA_C[0], z - ARENA_C[1]) < 30 or r < 10: continue
    put("glow_flora", T(x, FLOOR - 0.5, z, ry=rngc.uniform(0, 360), s=rngc.uniform(4, 8)), tag="flora", zone="c")
for i in range(6):
    a = i * 60 + 200
    put("giant_shroom", T(math.cos(math.radians(a)) * 62, FLOOR - 0.5, math.sin(math.radians(a)) * 62, ry=rngc.uniform(0, 360), s=rngc.uniform(6, 10)), tag="cavedecor", zone="c")
for i in range(8):                           # shelf fungi glowing on the cave mounds and the lily rim
    a = i * 45 + 20
    put("shelf_fungus", T(math.cos(math.radians(a)) * 70, FLOOR + rngc.uniform(2, 14), math.sin(math.radians(a)) * 70, ry=-a + 90 + 180, s=rngc.uniform(6, 10)), tag="cavedecor", zone="c")
for i in range(10):                          # canopy-leaf clusters hang from the cave roof like glowing chandeliers
    a = i * 36; r = rngc.uniform(40, 150)
    put("canopy_cluster", T(math.cos(math.radians(a)) * r, -14, math.sin(math.radians(a)) * r, ry=rngc.uniform(0, 360), sx=24, sy=30, sz=24), tag="cavedecor", zone="c")
# shelf fungi on the trunk: glowing brackets to climb and sit on
for i in range(22):
    y = 14 + i * 9.5 + rngc.uniform(-2, 2)
    az = i * 67 + rngc.uniform(-10, 10)
    if y > 225: break
    r = r_out(y) - 3
    put("shelf_fungus", T(r * math.cos(math.radians(az)), y, r * math.sin(math.radians(az)), ry=90 - az, s=rngc.uniform(9, 14)), tag="fungus", col="shelf_fungus_col")

# ---------------------------------------------------------------- dressing the island top
rngi = np.random.default_rng(21)
def ground_ok(x, z, r_tree=150):
    return math.hypot(x, z) > r_tree and abs(x) < 300 and -260 < z < 320
groves = [(-190, 60), (200, 40), (-150, -170), (170, -160), (-40, -230), (240, 170), (-230, 180)]
for gx, gz in groves:
    for j in range(rngi.integers(3, 6)):
        x, z = gx + rngi.uniform(-40, 40), gz + rngi.uniform(-40, 40)
        gy = ground(x, z)
        if not ground_ok(x, z) or gy is None: continue
        put("giant_shroom", T(x, gy - 1.5, z, ry=rngi.uniform(0, 360), s=rngi.uniform(10, 24)), tag="giantshroom", col="giant_shroom_col")
    for j in range(5):
        x, z = gx + rngi.uniform(-60, 60), gz + rngi.uniform(-60, 60)
        gy = ground(x, z)
        if ground_ok(x, z, 130) and gy is not None: put("glow_flora", T(x, gy - 0.8, z, ry=rngi.uniform(0, 360), s=rngi.uniform(5, 9)), tag="flora")
# the lantern path from the island's front edge to the gate
for k in range(12):
    z = 330 - k * 17
    for sx in (-1, 1):
        x = sx * (13 + 2 * math.sin(k * 0.9))
        gy = ground(x, z)
        if gy is None: continue
        put("seed_lantern", T(x, gy + 6.5, z, ry=rngi.uniform(0, 360), s=2.2), tag="lantern")
for k in range(8):
    z = 320 - k * 24
    x = rngi.choice([-1, 1]) * rngi.uniform(20, 34); gy = ground(x, z)
    if gy is None: continue
    put("glow_flora", T(x, gy - 0.8, z, ry=rngi.uniform(0, 360), s=rngi.uniform(3.5, 6)), tag="flora")
# critters about the plaza
for k in range(6):
    a = rngi.uniform(40, 140); r = rngi.uniform(135, 180)
    x, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a)); gy = ground(x, z)
    if gy is None: continue
    put("bark_critter", T(x, gy - 0.1, z, ry=rngi.uniform(0, 360), s=1.3), tag="critter")

if __name__ == "__main__":
    for r in route_specs:
        print({k: (np.round(v, 2).tolist() if isinstance(v, (list, np.ndarray)) else round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    print("decks", [round(d, 1) for d in D], "gain", round(gain, 1), "limb len", round(L_NAT * LEN, 1))
    json.dump({"items": items, "decks": D, "deck_c": DECK_AZ, "route": route_specs, "elev": ELEV, "moths": MOTHS, "doors": DOORS, "crown_gate": [route_specs[-1]["az_dn"], CROWN_FLOOR, CROWN_MEET, route_specs[-1]["beta"], U_CUT], "crown_floor": CROWN_FLOOR, "arena": arena}, open("/home/claude/ng/meshy/city.json", "w"), default=float)
print("UNPOKED", UNPOKED); print("NOTCLEAR", NOTCLEAR)
