"""THE GLYDERHEART v2: a colossal tree kitbashed from the deed packs. Everything is in tree space (origin = trunk base centre)."""
import json, math
import numpy as np
TS = 3.6                                   # the core Giant Tree A scale (74 m -> 266 m)
tr = json.load(open("/home/claude/ng/glb2/dk_kc_giant_tree_a_trunk.json"))["slices"]
def trunk_at(y_model):
    ys = [s[0] for s in tr]
    return np.interp(y_model, ys, [s[1] for s in tr]), np.interp(y_model, ys, [s[2] for s in tr]), np.interp(y_model, ys, [s[3] for s in tr])
rng = np.random.default_rng(11)
TSX, TSY = 3.0, 4.8                        # the core: wide, and stretched tall (74 m -> 355 m)
scene = [["dk_kc_giant_tree_a", 0, 0, 0, 0, 0, 0, [TSX, TSY, TSX]]]
BR = []
TIERS = [(14, 5, 0, 1.55, 84), (22, 5, 36, 1.45, 82), (30, 4, 12, 1.35, 80), (38, 4, 55, 1.25, 78), (45, 3, 30, 1.1, 74)]   # (model y, count, az offset, scale, tilt)
for ti, (ym, n, off, s, tilt) in enumerate(TIERS):
    cx, cz, r = trunk_at(ym)
    for k in range(n):
        az = (off + k * 360 / n + rng.uniform(-12, 12)) % 360
        d = np.array([math.sin(math.radians(az)), 0, math.cos(math.radians(az))])
        base = np.array([cx * TSX, ym * TSY, cz * TSX]) + d * r * TSX * 0.35
        tt = tilt + rng.uniform(-4, 4)
        scene.append(["dk_kc_giant_tree_b", *base.round(2).tolist(), round(az, 1), round(tt, 1), round(rng.uniform(0, 360)), round(s + rng.uniform(-0.1, 0.1), 2)])
        BR.append({"kind": "great", "tier": ti, "base": base.tolist(), "az": az, "tilt": tt, "s": s})
# lesser branches in between the tiers
for k in range(10):
    ym = 10 + k * 3.6
    cx, cz, r = trunk_at(ym)
    az = (k * 137.5 + 75) % 360
    d = np.array([math.sin(math.radians(az)), 0, math.cos(math.radians(az))])
    base = np.array([cx * TSX, ym * TSY, cz * TSX]) + d * r * TSX * 0.45
    scene.append(["dk_kc_big_tree_01_b", *base.round(2).tolist(), round(az, 1), 70, round(rng.uniform(0, 360)), round(4.5 + rng.random(), 2)])
# mushroom platforms climbing the trunk (bracket steps)
plats = ["dk_myce_stl_shroomplatform_01a", "dk_myce_stl_shroomplatform_01b", "dk_myce_stl_shroomplatform_03a", "dk_myce_stl_shroomplatform_04a"]
for k in range(16):
    ym = 2 + k * 2.6
    cx, cz, r = trunk_at(ym)
    az = (k * 47 + 10) % 360
    d = np.array([math.sin(math.radians(az)), 0, math.cos(math.radians(az))])
    base = np.array([cx * TSX, ym * TSY - 24, cz * TSX]) + d * (r * TSX * 0.95)
    scene.append([plats[k % 4], *base.round(2).tolist(), round(az, 1), 0, round(rng.uniform(0, 360)), 2.0])
json.dump(scene, open("/home/claude/ng/scene_v2.json", "w"))
json.dump(BR, open("/home/claude/ng/branches_v2.json", "w"))
print(len(scene), "instances")
