"""gathers every position the MML needs into one compact JSON (tree-local space)"""
import json, math, sys
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from layout import rb, ri, polar, FLOORS, route, OPENINGS, CROWN_ENTRY, ROOST_R

J = lambda f: json.load(open("/home/claude/ng/" + f))
walks, props, world, inter, trunk = J("walks.json"), J("props.json"), J("world.json"), J("interior.json"), J("trunk_info.json")
rng = np.random.default_rng(2024)
R = lambda v, n=2: round(float(v), n)
D = {}

# ---- branch footholds: one flat pad per stretch of path (yaw, pitch); the pad's TOP is 0.35 m over the path
br = []
for w in walks:
    P = np.array(w["pts"]); segs = []
    idx = list(range(0, len(P), 3))
    if idx[-1] != len(P) - 1: idx.append(len(P) - 1)
    for a, b in zip(idx[:-1], idx[1:]):
        p, q = P[a], P[b]; m = (p + q) / 2; d = q - p
        L = float(np.linalg.norm(d)); yaw = math.degrees(math.atan2(d[0], d[2])); pitch = math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
        segs.append([R(m[0]), R(m[1] + 0.35 - 0.2), R(m[2]), R(yaw, 1), R(pitch, 1), R(L + 0.5)])
    br.append({"n": w["name"], "s": segs, "mid": [R(v) for v in P[len(P) // 2]]})
D["branches"] = br
D["lifts"] = [[R(l["x"]), R(l["z"]), l["y0"], l["y1"]] for l in route["lifts"]]
D["floors"] = {k: [v["y"], v["r"]] for k, v in inter["floors"].items()}
D["stops"] = [["cave", FLOORS["cave"]], ["roots", 0.0], ["nursery", 40.0], ["gallery", 76.0], ["roost", 112.0], ["crown", 168.0]]
D["pod"] = inter["pod"]
D["fungi"] = [[R(f["x"]), R(f["y"]), R(f["z"]), R(f["r"] * 0.72)] for f in trunk["fungi"]]
D["roost"] = {"y": props["roost"]["y"], "r": props["roost"]["r"], "rail": props["roost"]["rail_segs"], "cabins": [[c["x"], c["z"], c["a"]] for c in props["roost"]["cabins"]]}
D["balc"] = [[b["name"], b["a0"], b["a1"], b["r_in"], b["r_out"], b["y"], b["lift_a"]] for b in props["balconies"]]
A = world["arena"]
D["arena"] = {"r0": A[0], "r1": A[1], "cf": A[2], "basin": A[3], "water": A[4], "terr": A[5], "petal": A[8]}
D["stairs"] = world["stairs"]
# perch spots: a golden-angle spread over the arena (off the heart island, inside the petals)
sp = []
for k in range(34):
    r = math.sqrt(12.0 ** 2 + (28.6 ** 2 - 12.0 ** 2) * (k + 0.5) / 34)
    a = k * 137.508
    x, z = polar(a, r)
    sp.append([R(x), R(z)])
D["perches"] = sp
# veins (light pulses climb them)
TW = trunk["TW"]
D["veins"] = [[R(v["a0"] * 180 / math.pi if abs(v["a0"]) < 7 else v["a0"], 1)] for v in trunk["veins"]]
D["TW"] = TW

# ---------------------------------------------------------------- dressing: [file, x, y, z, ry, scale, zone]   zone: o=outside r=rooms c=cave
dress = []
def put(f, x, y, z, ry=0, s=1, zone="o"):
    dress.append([f, R(x), R(y), R(z), R(ry, 0), R(s), zone])

ROOTS_A = [50, 82, 112, 162, 196, 258, 292]
def clear_of(a, r, pad=7):
    if any(abs(((a - ra + 180) % 360) - 180) * math.pi / 180 * r < 5.5 for ra in ROOTS_A): return False
    if any(abs(((a - da + 180) % 360) - 180) < 16 for da in (0, 135, 225)) and r < 40: return False
    if abs(((a - 28 + 180) % 360) - 180) < 12 and r < 40: return False
    return True

# PLAZA
for a, r in [(100, 46), (240, 50), (178, 54)]:
    x, z = polar(a, r); put("ng_pool", x, 0.0, z)
    for j in range(2):
        bx, bz = polar(a + (j * 2 - 1) * 12, r); put("ng_bench", bx, 0.0, bz, ry=a + 90)
n = 0
while n < 64:
    a = rng.uniform(0, 360); r = rng.uniform(24, 72)
    if not clear_of(a, r): continue
    if any(math.hypot(*np.subtract(polar(a, r), polar(pa, pr))) < 7 for pa, pr in [(100, 46), (240, 50), (178, 54)]): continue
    x, z = polar(a, r)
    f = ["ng_shroom1", "ng_shroom2", "ng_shroom3", "ng_lily", "ng_fern", "ng_fern", "ng_lily", "ng_shroom3"][n % 8]
    put(f, x, -0.05, z, ry=rng.uniform(0, 360), s=rng.uniform(0.8, 1.5) if "fern" not in f else rng.uniform(1.0, 1.8)); n += 1
# by the trunk's foot (between the roots)
for a in [30, 66, 98, 148, 180, 212, 242, 275, 310, 340]:
    x, z = polar(a + 4, 25); put("ng_shroom2" if a % 3 else "ng_shroom1", x, -0.1, z, ry=a * 7, s=1.3)
put("wd_title", 0, 21, 26, 0, 3.4)                         # over the main gate
# ROOT HALL (y 0): benches round the shaft, mushrooms by the wall, floating seed lamps
for k in range(6):
    a = 30 + k * 60; x, z = polar(a, 8.6); put("ng_bench", x, 0, z, ry=a + 90, zone="r")
for a in [70, 105, 165, 200, 260, 295]:
    x, z = polar(a, 11.6); put(["ng_shroom1", "ng_shroom3", "ng_lily"][a % 3], x, 0, z, ry=a, s=1.1, zone="r")
for k in range(12):
    a = k * 30 + 15; x, z = polar(a, rng.uniform(5.5, 11)); put("ng_floatlamp", x, rng.uniform(7, 26), z, ry=a, s=1.6, zone="r")
# MOON NURSERY (y 40): nests + moon eggs
EGGS = []
for k, a in enumerate([40, 75, 110, 145, 180, 215, 290, 325]):
    x, z = polar(a, 9.2); put("ng_nest", x, 40.0, z, ry=a * 3, s=1.25, zone="r"); EGGS.append([R(x), 40.0 + 0.3, R(z), a])
for k in range(8):
    a = k * 45 + 20; x, z = polar(a, rng.uniform(5, 10)); put("ng_lantern_blue", x, rng.uniform(47, 58), z, ry=a, s=1.4, zone="r")
for a in [55, 160, 305]:
    x, z = polar(a, 11.5); put("ng_lily", x, 40, z, ry=a, zone="r")
D["eggs"] = EGGS
# LANTERN GALLERY (y 76): frames on the wall, a slow orbit of floating lamps
FR = []
wall = ri(76.5) - 0.45
for a in [20, 55, 90, 175, 205, 250, 280, 315, 345]:
    x, z = polar(a, wall); put("ng_frame", x, 76.2, z, ry=a + 180, s=1.0, zone="r"); FR.append([R(x), R(z), a])
for k in range(4):
    a = k * 90 + 45; x, z = polar(a, 6.5); put("ng_bench", x, 76, z, ry=a + 90, zone="r")
D["frames"] = FR
# ROOST HALL (y 112 inside) + THE ROOST deck
for a in [60, 150, 240, 330]:
    x, z = polar(a, 7.2); put("ng_bench", x, 112, z, ry=a + 90, s=0.9, zone="r")
for a in [90, 270]:
    x, z = polar(a, 23.5); put("ng_firepit", x, 112, z, ry=a)
    for d in (-1, 1):
        bx, bz = polar(a + d * 11, 23.5); put("ng_bench", bx, 112, bz, ry=a + d * 11 + 90 + (90 if d > 0 else -90) * 0)
for a in [0, 180]:
    x, z = polar(a, 21.5); put("ng_hammock", x, 112, z, ry=a)
for a in [0, 90, 180, 270]:
    x, z = polar(a, 27.5); put("ng_stringlights", x, 117.8, z, ry=a + 90, s=1.9)
for k in range(14):
    a = k * 360 / 14 + 8
    if any(abs(((a - c + 180) % 360) - 180) < 14 for c in (45, 135, 225, 315)): continue
    x, z = polar(a, 30.6); put(["ng_shroom1", "ng_lily", "ng_shroom3"][k % 3], x, 112, z, ry=a, s=0.8)
# THE CROWN (y 168): moon bells
BELLS = []
for a in [45, 135, 225, 315]:
    x, z = polar(a, 5.4); put("ng_bell", x, 168, z, ry=a + 90, s=1.0, zone="r"); BELLS.append([R(x), 168, R(z), a])
D["bells"] = BELLS
# GLIDE RINGS spiralling down round the canopy from the crown
RINGS = []
for k in range(11):
    a = 30 + k * 34; r = 46 + k * 3.2; y = 160 - k * 13.5
    x, z = polar(a, r); RINGS.append([R(x), R(y), R(z), R(a + 90, 0)])
D["rings"] = RINGS
# THE CAVE: crew beacons on the terrace, lamps, mushrooms
CREW_A = {"red": 315, "teal": 45, "cream": 135, "mustard": 225}
for c, a in CREW_A.items():
    x, z = polar(a, 47); put("ng_beacon_" + c, x, A[5] - 0.2, z, ry=a, s=1.6, zone="c")
for k in range(14):
    a = k * 360 / 14 + 10
    if abs(((a + 180) % 360) - 180) < 14: continue
    x, z = polar(a, rng.uniform(42, 53)); put(["ng_shroom2", "ng_shroom1", "ng_lily", "ng_shroom3"][k % 4], x, A[5] - 0.1, z, ry=a, s=1.2, zone="c")
for k in range(10):
    a = k * 36 + 18; x, z = polar(a, rng.uniform(38, 50)); put("ng_lantern_blue", x, A[5] + rng.uniform(7, 12), z, ry=a, s=1.6, zone="c")
for k in range(6):
    a = k * 60 + 30; x, z = polar(a, 40); put("ng_bench", x, A[5], z, ry=a + 90, zone="c")
D["dress"] = dress
D["crown_entry"] = CROWN_ENTRY
json.dump(D, open("/home/claude/ng/data.json", "w"), separators=(",", ":"))
print("dress", len(dress), "branch pads", sum(len(b["s"]) for b in br), "bytes", len(json.dumps(D, separators=(",", ":"))))
