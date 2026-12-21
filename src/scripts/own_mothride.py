"""v11h THE MOTH RIDE (owner: "maybe also include an area where we could easily jump onto one of those butterflies").  A big
glowing moth makes a loop: it lands by the MOTH LANDING on the island (a giant mushroom with a little spiral of caps up to its
flat top), waits, carries you up round the outside of the tree to the HEARTH deck (hovers at a gap in the rail), then on up to
the VILLAGE deck, then back down the same way.  You just step on its back at any stop.
This script: plans the flight (every point and every stretch between checked against the build: nothing within the moth's
wingspan or a rider's height), and models the landing mushroom (+ its solid).
  -> meshy/v3/own_mothride.json, own_moth_landing.glb, own_moth_landing_col.glb
usage: bvenv/bin/python own_mothride.py"""
import sys, json, math, os
sys.path.insert(0, "/home/claude/ng/scripts"); os.environ["BOTSONLY"] = "1"
import numpy as np
from sim import COL, VIS, D, F, chain, ROOT, CITY, ground, first_hit

def xyz(az, r, y): a = math.radians(az); return np.array([r * math.cos(a), y, r * math.sin(a)])
DK = CITY["decks"]; R1 = 109.6; BACK = 0.9                    # the moth's back (where you stand) is 0.9 m above its group
def env_clear(p, heading=None):
    """the moth (11 m wings, ~4 m under its back) + riders (2.5 m over its back) at group position p: nothing there"""
    c = p + [0, BACK, 0]
    for d in ([1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0.7, 0, 0.7], [-0.7, 0, 0.7], [0.7, 0, -0.7], [-0.7, 0, -0.7]):
        d = np.array(d, float); d /= np.linalg.norm(d)
        for h in (-3.0, 0.4, 2.4):
            if VIS.ray(c + [0, h, 0], d, 5.6) is not None: return False
    if VIS.ray(c, np.array([0, 1.0, 0]), 2.8) is not None: return False
    if VIS.ray(c, np.array([0, -1.0, 0]), 4.2) is not None: return False
    return True

def seg_clear(a, b, step=2.0):
    n = max(1, int(np.linalg.norm(b - a) / step))
    return all(env_clear(a + (b - a) * t) for t in np.linspace(0, 1, n + 1))

# ---- the stops
LAND_AZ, LAND_R = 58.0, 150.0
_o = xyz(LAND_AZ, LAND_R, 40.0)
while True:                                                      # the island's ground (not the landing itself, on a re-run)
    g0 = COL.ray(_o, np.array([0, -1.0, 0]), 120)
    if g0 is None or COL.tag[g0[2]] != "own_moth_landing": break
    _o = g0[0] + [0, -0.7, 0]
GY = float(g0[0][1]); TOP = GY + 5.4                            # the landing mushroom's flat top
land_c = xyz(LAND_AZ, LAND_R, GY)
stop0 = xyz(LAND_AZ, LAND_R + 3.6 + 3.3, TOP + 0.25 - BACK)      # hovering just off the mushroom's top, its back level with it
def deck_stop(k, loc):
    A = CITY["deck_c"][k - 1]; return xyz(A + loc, R1 + 3.15, DK[k] + 0.3 - BACK), A + loc
stop1, az1 = deck_stop(1, -35.0)
stop2, az2 = deck_stop(2, 30.0)
print("landing top %.1f; stops: %s %s %s" % (TOP, np.round(stop0, 1), np.round(stop1, 1), np.round(stop2, 1)))
for nm, p in (("landing", stop0), ("hearth", stop1), ("village", stop2)): print("  %s stop clear: %s" % (nm, env_clear(p)))

def leg(A_, B_, azA, azB):
    """out from A to a ring radius, round (either way) climbing, then in to B - the first that is clear"""
    for r_out in (140, 155, 170, 185, 200):
        for way in (1, -1):
            daz = ((azB - azA) % 360) if way > 0 else -((azA - azB) % 360)
            out = xyz(azA, r_out, A_[1]); inn = xyz(azB, r_out, B_[1])
            n = max(2, int(abs(math.radians(daz)) * r_out / 18))
            ring = [xyz(azA + daz * t, r_out, A_[1] + (B_[1] - A_[1]) * t) for t in np.linspace(0, 1, n + 1)]
            pts = [A_, out] + ring[1:-1] + [inn, B_]
            if all(seg_clear(p, q) for p, q in zip(pts[:-1], pts[1:])): return pts, r_out, way
    return None, None, None
p01, r01, w01 = leg(stop0, stop1, LAND_AZ, az1)
print("landing -> hearth:", "r %s way %s, %d points" % (r01, w01, len(p01)) if p01 else "NO CLEAR WAY")
p12, r12, w12 = leg(stop1, stop2, az1, az2)
print("hearth -> village:", "r %s way %s, %d points" % (r12, w12, len(p12)) if p12 else "NO CLEAR WAY")
route = [p01[0]] + p01[1:-1] + [p01[-1]] + p12[1:-1] + [p12[-1]]
stops = [0, len(p01) - 1, len(route) - 1]
json.dump({"route": [[round(float(v), 2) for v in p] for p in route], "stops": stops, "landing": [round(float(v), 2) for v in land_c] + [round(TOP, 2)],
           "gaps": {"1": -35.0, "2": 30.0}, "face": [round(LAND_AZ, 1)]}, open(ROOT + "meshy/v3/own_mothride.json", "w"), indent=1)

# ------------------------------------------------------------------ the landing mushroom (Blender) + its solid
import bpy, bmesh
from own_props import obj, reset, V3, lathe, tube
import own_kit as KIT
from own_lib import Geo, MATS, write_visual, write_col, ColMesh
from own_poly import prism
from shapely.geometry import Point
import own_bounce
reset()
H = TOP - GY; RC = 3.7
# (model frame: its foot at the origin, the side facing the moth's stop = +z)
obj("stem", lathe([(0, -0.6), (2.2, -0.6), (1.9, 0.0), (1.4, 0.6), (1.15, 1.6), (1.05, 3.0), (1.1, H - 1.4), (1.5, H - 0.7), (0, H - 0.5)], 22), "shtrunk", (0, 1, 0), 3.0, smooth=50, uv="cyl")
obj("cap", lathe([(0, H + 0.0), (1.8, H - 0.02), (3.1, H - 0.1), (RC, H - 0.28), (RC + 0.12, H - 0.5), (RC - 0.05, H - 0.72)], 32), "shcapt", (0, 1, 0), 2.0, smooth=60)
obj("gill", lathe([(RC - 0.05, H - 0.72), (2.6, H - 0.68), (1.6, H - 0.62), (1.2, H - 0.9), (0, H - 0.9)], 32), "shgill", (1, 0, 0), 1.0, smooth=55)
ring = [(RC * 0.97 * math.sin(t), H - 0.36, RC * 0.97 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 49)]
obj("ring", tube(ring, 0.07, 6, cap=False), "glow_violet", (1, 0, 0), 1.0, smooth=70)
vine = [(1.2 * math.sin(t), 0.4 + (t / (5 * math.pi)) * (H - 1.4), 1.2 * math.cos(t)) for t in np.linspace(0, 5 * math.pi, 90)]
obj("vine", tube(vine, 0.06, 6), "glow_cyan", (0, 1, 0), 1.0, smooth=70)
# the spiral of little caps you hop up (back side, away from where the moth hovers)
STEPS = []
for k in range(6):
    a = math.radians(62 + k * 38); rr = 4.95; y = 0.75 + k * 0.78
    c = (rr * math.sin(a), y, rr * math.cos(a)); STEPS.append(c)
    obj("st_stem", lathe([(0, -0.02), (0.26, -0.02), (0.22, -y * 0.5), (0.3, -y), (0, -y - 0.05)], 9, c=c), "shstem", (0, 1, 0), 0.6, smooth=70, uv="cyl")
    obj("st_cap", lathe([(0, 0.0), (0.6, -0.02), (1.0, -0.12), (1.06, -0.26), (0.95, -0.36)], 16, c=c), "shcap" if k % 2 else "shcapt", (0, 1, 0), 1.2, smooth=70)
    obj("st_gill", lathe([(0.95, -0.36), (0.5, -0.33), (0, -0.4)], 16, c=c), "shgill", (1, 0, 0), 0.6, smooth=60)
# a few babies round the foot
for a, rr, h, r in ((20, 2.6, 0.6, 0.35), (80, 2.9, 0.45, 0.28), (200, 2.5, 0.7, 0.4), (300, 2.8, 0.5, 0.3)):
    A_ = math.radians(a); own_bounce.mushroom(rr * math.sin(A_), 0.0, rr * math.cos(A_), h, r, "shcap")
geo = Geo()
for m, (Vv, N, UV, Fc) in KIT.parts_geo().items(): geo.add(m, Vv, N, UV, Fc)
write_visual("own_moth_landing", geo)
cm = ColMesh()
prism(cm, Point(0, 0).buffer(1.25, 4), H - 0.5, H + 0.1)                  # the stem (so you cannot walk through it)
prism(cm, Point(0, 0).buffer(RC, 6), H, 0.6)                               # the flat top
for c in STEPS: prism(cm, Point(c[0], c[2]).buffer(1.0, 3), c[1], 0.4)
V, Fc = cm.arrays(); write_col("own_moth_landing", V, Fc)
print("own_moth_landing", geo.count(), "tris; solid", len(Fc))
