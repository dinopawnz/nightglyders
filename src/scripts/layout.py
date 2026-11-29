"""The NightGlyders tree: one source of truth for every position (tree-local space: origin = trunk centre on the plaza,
y up, angle 0 = +z (towards the placer), angles grow towards +x - the same polar() as the MML)."""
import json, math
import numpy as np

PLAZA_Y = 48.0                    # the plaza (top of the hill) above the world ground
FLOORS = {"cave": -46.0, "roots": 0.0, "nursery": 40.0, "gallery": 76.0, "roost": 112.0, "crown": 168.0}   # tree-local y
FLOOR_ORDER = ["cave", "roots", "nursery", "gallery", "roost", "crown"]


def polar(a_deg, r):
    a = math.radians(a_deg)
    return r * math.sin(a), r * math.cos(a)


# ---------------------------------------------------------------- trunk radius (shared with Blender for exact fits)
RB_PTS = [(-8, 19.5), (0, 19.0), (30, 17.6), (60, 16.4), (112, 14.4), (150, 12.6), (172, 11.6)]
RI_PTS = [(-1, 14.0), (39.0, 14.0), (40.3, 12.6), (75.0, 12.6), (76.3, 11.4), (111.0, 11.4), (112.3, 9.8), (160, 8.4), (172, 8.0)]


def rb(y):  # mean outer radius (before lobes / flare)
    return float(np.interp(y, [p[0] for p in RB_PTS], [p[1] for p in RB_PTS]))


def flare(y):
    return 15.0 * math.exp(-(y + 8) / 7.5)


def ri(y):
    return float(np.interp(y, [p[0] for p in RI_PTS], [p[1] for p in RI_PTS]))


SHAFT_R = 2.9          # the elevator shaft (open well in the middle of every floor)
POD_R = 2.3            # the seed-pod cab

# ---------------------------------------------------------------- doorways + windows through the trunk wall
# kind "door": (angle, y0, y1, half width m) arched top ; "win": (angle, y centre, radius m)
OPENINGS = [
    ("door", 0, -1.0, 14.0, 5.6, "gate_main"),
    ("door", 135, -1.0, 9.5, 3.4, "gate_e"),
    ("door", 225, -1.0, 9.5, 3.4, "gate_w"),
    ("win", 70, 24, 2.1, "w1"), ("win", 180, 27, 2.4, "w2"), ("win", 290, 22, 1.9, "w3"),
    ("door", 255, 39.6, 46.6, 2.6, "door_nursery"),
    ("win", 60, 55, 2.0, "w4"), ("win", 320, 58, 1.7, "w5"),
    ("door", 138, 75.6, 82.6, 2.6, "door_gallery"),
    ("win", 230, 90, 2.2, "w6"), ("win", 300, 93, 1.8, "w7"),
    ("door", 0, 111.6, 118.6, 2.6, "door_roost_n"), ("door", 90, 111.6, 118.6, 2.6, "door_roost_e"),
    ("door", 180, 111.6, 118.6, 2.6, "door_roost_s"), ("door", 270, 111.6, 118.6, 2.6, "door_roost_w"),
    ("win", 45, 132, 1.8, "w8"), ("win", 225, 138, 2.0, "w9"), ("win", 135, 150, 1.6, "w10"), ("win", 315, 152, 1.6, "w11"),
]

# ---------------------------------------------------------------- THE GLYDE ROUTE (outside, spiralling up)
# balconies outside the floor doors, blossom lifts, landing branches between them

ROOST_R = (14.6, 32.0)            # the Roost deck ring round the trunk (inner, outer radius)

route = {"branches": [], "lifts": [], "balconies": []}


def add_branch(a0, y0, sweep, r0, r1, rise, name):
    """a walkable branch: starts at angle a0 (path start), height y0, sweeps 'sweep' degrees round the trunk,
    radius r0 -> r1 (bulging out in the middle), rising 'rise' m. Returns the tip (angle, y, r)."""
    pts = []
    n = 24
    for k in range(n + 1):
        t = k / n
        a = a0 + sweep * t
        r = r0 + RPLUS + (r1 - r0) * t + 5.0 * math.sin(math.pi * t)
        y = y0 + rise * (t * t * 0.35 + t * 0.65)           # a little steeper towards the tip
        x, z = polar(a, r)
        pts.append([round(x, 3), round(y, 3), round(z, 3)])
    route["branches"].append({"name": name, "pts": pts, "a0": a0, "sweep": sweep, "y0": y0, "rise": rise, "r0": r0, "r1": r1})
    return a0 + sweep, y0 + rise, r1


def add_lift(a, r, y0, y1, name):
    r = r + RPLUS
    x, z = polar(a, r)
    route["lifts"].append({"name": name, "x": round(x, 3), "z": round(z, 3), "y0": y0, "y1": y1, "a": a, "r": r})


RPLUS = 5.0
GAP_DEG, GAP_DROP = 13.0, 2.6     # between branches: a short glide / jump, landing a little lower

# tier 1: plaza -> nursery balcony
def tier(lift_a, lift_r, y0, specs):
    add_lift(lift_a, lift_r, y0, y0 + 16.0, "lift%d" % (len(route["lifts"]) + 1))
    a, y = lift_a + 9, y0 + 16.0
    for k, (sweep, r0, r1, rise) in enumerate(specs):
        if k: a, y = a + GAP_DEG, y - GAP_DROP
        a, y, r = add_branch(a, y, sweep, r0, r1, rise, "b%d" % (len(route["branches"]) + 1))
    return a, y, r


a, y, r = tier(28, 25, 0.0, [(66, 25, 21, 10.5), (64, 23, 22, 10.0), (52, 23, 19, 9.0)])
route["balconies"].append({"name": "nursery", "a": round(a + 6), "y": 40.0})
a, y, r = tier(a + 26, 23, 40.0, [(64, 22, 22, 10.0), (64, 22, 21, 10.0), (50, 21, 17, 9.5)])
route["balconies"].append({"name": "gallery", "a": round(a + 6), "y": 76.0})
a, y, r = tier(a + 26, 22, 76.0, [(62, 21, 21, 10.0), (62, 21, 21, 10.0), (56, 21, 24, 8.0)])
a, y, r = tier(a + 24, 31, 112.0, [(62, 22, 19, 10.5), (62, 19, 18, 11.0), (66, 18, 16, 11.5), (92, 16, 8.2, 15.0)])
CROWN_ENTRY = round(a)

# ---------------------------------------------------------------- the crown: great limbs rising out of the top, canopy above
LIMBS = [(a, 0.95 + 0.1 * (k % 2)) for k, a in enumerate([20, 92, 164, 236, 308])]
CANOPY_Y = 205.0

# ---------------------------------------------------------------- the cave (inside the hill, under the plaza)
CAVE = {"floor": -46.0, "ceil": -6.0, "r": 62.0, "mouth_a": 0, "lake_r": 16.0}
HILL = {"top_r": 78.0, "base_r": 128.0}


def check():
    br = route["branches"]
    for k in range(len(br) - 1):
        p = np.array(br[k]["pts"][-1]); q = np.array(br[k + 1]["pts"][2])
        d = q - p
        print(f"{br[k]['name']} tip y={p[1]:6.1f}  -> {br[k+1]['name']} y={q[1]:6.1f}  gap {math.hypot(d[0], d[2]):5.1f} m  drop {-d[1]:4.1f} m")
    for b in br:
        P = np.array(b["pts"]); L = np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1))
        print(b["name"], "len", round(L, 1), "slope deg", round(math.degrees(math.atan(b["rise"] / L)), 1), "y", b["y0"], "->", b["y0"] + b["rise"])


if __name__ == "__main__":
    check()
    json.dump({"CROWN_ENTRY": CROWN_ENTRY, "PLAZA_Y": PLAZA_Y, "FLOORS": FLOORS, "OPENINGS": OPENINGS, "route": route, "LIMBS": LIMBS, "CANOPY_Y": CANOPY_Y,
               "CAVE": CAVE, "HILL": HILL, "SHAFT_R": SHAFT_R, "POD_R": POD_R, "ROOST_R": ROOST_R,
               "RB_PTS": RB_PTS, "RI_PTS": RI_PTS}, open("/home/claude/ng/layout.json", "w"), indent=1)
