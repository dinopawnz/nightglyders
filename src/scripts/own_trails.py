"""v11h GLOWCAP TRAIL (planner): floating glowing mushroom caps you hop on, all the way ROUND the tree at the Village level,
branch to branch:  Village deck -> out along the route-3 branch -> caps east round the trunk -> the high east bough ->
glide-hop caps down to the south-east bough -> caps up to the south-west bough -> along it to the trunk -> caps back onto the
Village deck (through a gap in its end rail).  Every cap is checked against the build (headroom, not inside anything) and
every hop is checked with the bot's jump (sim.py).
Writes meshy/v3/own_trails.json (cap centres / sizes) - own_trails_build.py models them.
usage: bvenv/bin/python own_trails.py"""
import sys, json, math, os
sys.path.insert(0, "/home/claude/ng/scripts")
os.environ["BOTSONLY"] = "1"
import numpy as np
from sim import COL, VIS, D, F, chain, ROOT, CITY, Bot, ground, first_hit, Scene

LR = np.array(json.load(open(ROOT + "meshy/v3/proxies.json"))["limb"])
def crest(n_l):
    fi, li, lv, ci, k, mid = D["L"][n_l]; M = chain(lv)
    rows = LR[LR[:, 0] < -0.21] if F[fi] == "limb_long_c" else LR
    P = np.array([(M @ np.array([x, cy + h, cz, 1.0]))[:3] for x, cy, cz, h, w in rows])
    return P[np.argsort(np.hypot(P[:, 0], P[:, 2]))]
def at_r(P, r):
    rr = np.hypot(P[:, 0], P[:, 2]); i = int(np.argmin(abs(rr - r))); return P[i]
def polar(p): return math.degrees(math.atan2(p[2], p[0])), math.hypot(p[0], p[2]), p[1]
def xyz(az, r, y): a = math.radians(az); return np.array([r * math.cos(a), y, r * math.sin(a)])

rng = np.random.default_rng(31)
GAP = 1.15             # edge to edge between caps on a climbing / level run
RISE = 0.62            # most a cap is above the one before

def clear(c, rc, top):
    """True if a cap here (top surface `top`, radius rc) is inside nothing and has 3 m of headroom"""
    for dx, dz in [(0, 0)] + [(rc * 0.8 * math.cos(a), rc * 0.8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]:
        o = np.array([c[0] + dx, top + 3.2, c[2] + dz])
        for sc in (COL, VIS):
            h = sc.ray(o, np.array([0, -1.0, 0]), 3.05)     # headroom: anything from 3.2 m above the top down to just over it
            if h is not None: return False
    return True

def run(P, Q, kind="hop", rc_rng=(1.35, 1.6), wig=0.0, wig_n=1.0):
    """caps between standing points P and Q (polar path round the trunk)"""
    azP, rP, yP = polar(P); azQ, rQ, yQ = polar(Q)
    daz = ((azQ - azP + 180) % 360) - 180
    ts = np.linspace(0, 1, 400)
    pts = np.array([xyz(azP + daz * t, rP + (rQ - rP) * t + wig * math.sin(math.pi * t * wig_n) , yP + (yQ - yP) * t) for t in ts])
    seg = np.r_[0, np.cumsum(np.hypot(*(np.diff(pts, axis=0)[:, [0, 2]].T)))]; Lh = seg[-1]
    if kind == "hop": step = 2 * 1.48 + GAP
    else: step = 8.6
    n = max(1, int(math.ceil(Lh / step)) - 1)
    caps = []
    for i in range(1, n + 1):
        s = Lh * i / (n + 1); t = float(np.interp(s, seg, ts))
        c = pts[int(round(t * (len(ts) - 1)))].copy()
        rc = float(rng.uniform(*rc_rng)) if kind == "hop" else float(rng.uniform(1.6, 1.9))
        top = yP + (yQ - yP) * t
        caps.append([c, rc, top])
    return caps, Lh

TRAILS = []
B6, B24, B22, B23 = crest(6), crest(24), crest(22), crest(23)
DK = CITY["decks"][2]; A2 = CITY["deck_c"][1]
legs = []
# leg 1: route-3 branch (#6) at r 118 -> round the east side -> the high east bough (#24) at r 112
legs.append(("hop", at_r(B6, 118), at_r(B24, 114), dict(wig=6.0)))
# leg 2: off the east bough's far end, glide-hop caps down to the south-east bough (#22)
legs.append(("glide", at_r(B24, 136), at_r(B22, 128), {}))
# leg 3: caps up from the south-east bough to the south-west bough (#23)
legs.append(("hop", at_r(B22, 120), at_r(B23, 104), dict(wig=5.0)))
# leg 4: from the south-west bough by the trunk, caps back onto the Village deck's end (local -100 deg, r 82)
deck_pt = xyz(A2 - 102.4, 81.0, DK)
legs.append(("hop", at_r(B23, 78), deck_pt, {}))
for kind, P, Q, kw in legs:
    caps, Lh = run(P, Q, kind, **kw)
    ok = []
    for ci, (c, rc, top) in enumerate(caps):
        best = None
        for d in sorted([(dr, dy) for dr in np.arange(-3.6, 3.61, 0.6) for dy in (0.0, 0.3, 0.6)], key=lambda q: abs(q[0]) + 2 * q[1]):
            az, r, y = polar(c); c2 = xyz(az, r + d[0], y)
            if clear(c2, rc, top + d[1]): best = (c2, top + d[1], abs(d[0]) + d[1]); break
        if best is None:
            if ci < 2 or ci >= len(caps) - 2: continue                         # by the branch / deck: that is the floor there
            best = (c, top, 99)
        ok.append([round(float(v), 3) for v in best[0]] + [round(rc, 3), round(float(best[1]), 3), kind, round(best[2], 1)])
    def over_deck(c):                                   # a cap lying on the Village deck itself (where the trail comes home)
        az = math.degrees(math.atan2(c[2], c[0])); loc = ((az - A2 + 180) % 360) - 180; r = math.hypot(c[0], c[2])
        return -103.9 < loc < 95.6 and r < 111.5 and abs(c[4] - DK) < 3
    ok = [o for o in ok if not over_deck(o)]
    print("%-5s %s -> %s  %.0f m, %d caps, moved %s" % (kind, np.round(P, 1), np.round(Q, 1), Lh, len(ok), [o[-1] for o in ok if o[-1]]))
    TRAILS.append({"kind": kind, "P": [round(float(v), 3) for v in P], "Q": [round(float(v), 3) for v in Q], "caps": ok})

# ---- check every hop with the bot's own running jump
def check():
    CS = Scene(one=True)
    for L in TRAILS:
        for c in L["caps"]:
            M = np.eye(4); M[:3, 3] = [c[0], c[4] - 0.25, c[2]]; CS.add_box(M, c[3] * 1.7, 0.5, c[3] * 1.7, "cap")
    CS.build(); bad = 0
    for L in TRAILS:
        P = np.array(L["P"]); Q = np.array(L["Q"])
        b = Bot("trail", P + [0, 1.5, 0], [COL, CS]); b.settle()
        tgts = [np.array([c[0], c[4], c[2]]) for c in L["caps"]] + [Q]
        for i, tgt in enumerate(tgts):
            land = L["caps"][i][3] * 0.6 if i < len(L["caps"]) else 1.2
            if not b.jump_to(tgt, land_r=land):
                print("   hop %d of the %s leg (%s): %s" % (i, L["kind"], np.round(tgt, 1), b.log[-1])); bad += 1; b.ok = True; b.p = tgt + [0, 0.02, 0]
    return bad
nbad = check()
print("hops too far / too high:", nbad)
json.dump({"trails": TRAILS, "deck_gap": {"deck": 2, "local_az": -103.65, "r": [77.0, 85.5]}}, open(ROOT + "meshy/v3/own_trails.json", "w"), indent=1)
print("wrote own_trails.json:", sum(len(t["caps"]) for t in TRAILS), "caps")
