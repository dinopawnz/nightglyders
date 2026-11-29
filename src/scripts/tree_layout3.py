"""THE GLYDERHEART v3 - kitbashed from the deed packs: bare twisted trunk tower, great bare limbs in tiers, leaf crowns,
hanging glow vines, mushroom-platform steps. Tree space: origin = trunk base centre, y up, az 0 = +z."""
import json, math
import numpy as np
rng = np.random.default_rng(7)
tr = json.load(open("/home/claude/ng/glb2/dk_kc_giant_tree_a_trunk.json"))["slices"]
def trunk_at(ym):
    ys = [s[0] for s in tr]
    return np.interp(ym, ys, [s[1] for s in tr]), np.interp(ym, ys, [s[2] for s in tr]), np.interp(ym, ys, [s[3] for s in tr])
TSX, TSY = 3.0, 4.0
GTB_H = 58.7                                # bare limb model length (its height)
scene = [["dk_gta_trunk", 0, 0, 0, 0, 0, 0, [TSX, TSY, TSX]],
         ["dk_gta_leaves", 0, 196, 0, 0, 0, 0, 3.1]]
LIMBS, VINES = [], []
def vec(az, tilt):
    a, t = math.radians(az), math.radians(tilt)
    return np.array([math.sin(t) * math.sin(a), math.cos(t), math.sin(t) * math.cos(a)])
TIERS = [(14, 4, 0, 1.05, 93), (26, 4, 45, 1.0, 90), (37, 4, 15, 0.95, 86), (47, 4, 60, 0.85, 78)]
STRETCH = 2.9
for ti, (ym, n, off, s, tilt) in enumerate(TIERS):
    cx, cz, r = trunk_at(ym)
    for k in range(n):
        az = (off + k * 360 / n + rng.uniform(-10, 10)) % 360
        tt = tilt + rng.uniform(-3, 3); ss = s + rng.uniform(-0.08, 0.08)
        d = np.array([math.sin(math.radians(az)), 0, math.cos(math.radians(az))])
        base = np.array([cx * TSX, ym * TSY, cz * TSX]) + d * r * TSX * 0.18
        ax = vec(az, tt)
        tip = base + ax * GTB_H * ss * STRETCH * 0.9
        scene.append(["dk_gtb_limb", *base.round(2).tolist(), round(az, 1), round(tt, 1), round(rng.uniform(0, 360)), [round(ss * 1.35, 2), round(ss * STRETCH, 2), round(ss * 1.35, 2)]])
        # a leaf crown over the limb's end
        if ti >= 2: scene.append(["dk_gtb_leaves", *(tip + np.array([0, -6, 0])).round(2).tolist(), round(az + 180, 1), 0, round(rng.uniform(0, 360)), round(0.55 + 0.1 * rng.random(), 2)])
        # glow vines hanging under the limb, all along it
        for j in range(4):
            p = base + ax * GTB_H * ss * STRETCH * (0.35 + 0.17 * j) + np.array([rng.uniform(-4, 4), -3, rng.uniform(-4, 4)])
            v = ["dk_biol_sts_glowvines_01a", "dk_biol_sts_glowvines_01b", "dk_biol_sts_glowvines_01c"][j % 3]
            scene.append([v, *p.round(2).tolist(), round(rng.uniform(0, 360)), 180, 0, round(rng.uniform(2.2, 3.6), 2)])
        LIMBS.append({"tier": ti, "base": base.round(2).tolist(), "tip": tip.round(2).tolist(), "az": az, "tilt": tt, "s": ss})
# glow vines hanging from the crown's rim
for k in range(18):
    a = k * 360 / 18 + rng.uniform(-5, 5); r = rng.uniform(70, 125)
    x, z = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
    scene.append([["dk_biol_sts_glowvines_01b", "dk_biol_sts_glowvines_01c"][k % 2], round(x, 2), round(205 + rng.uniform(-8, 8), 2), round(z, 2), round(rng.uniform(0, 360)), 180, 0, round(rng.uniform(3, 4.5), 2)])
# mushroom platforms: a spiral of bracket steps up the trunk
plats = ["dk_myce_stl_shroomplatform_01a", "dk_myce_stl_shroomplatform_01b", "dk_myce_stl_shroomplatform_03a", "dk_myce_stl_shroomplatform_04a"]
for k in range(14):
    ym = 3 + k * 3.2
    cx, cz, r = trunk_at(ym)
    az = (k * 41 + 10) % 360
    d = np.array([math.sin(math.radians(az)), 0, math.cos(math.radians(az))])
    base = np.array([cx * TSX, ym * TSY + 4, cz * TSX]) + d * (r * TSX * 0.92)
    scene.append([plats[k % 4], *base.round(2).tolist(), round(az, 1), 0, round(rng.uniform(0, 360)), 1.6])
json.dump(scene, open("/home/claude/ng/scene_v3.json", "w")); json.dump(LIMBS, open("/home/claude/ng/limbs_v3.json", "w"))
print(len(scene), "instances")
