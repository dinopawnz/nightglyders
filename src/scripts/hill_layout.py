"""the hill: Biolume cliffs ringing a plaza of Biolume base-steps; the tree stands on top (tree space y 0 = plaza)."""
import json, math
import numpy as np
rng = np.random.default_rng(3)
scene = json.load(open("/home/claude/ng/scene_v3.json"))
CL = ["dk_biol_stl_basebigcliff_01a", "dk_biol_stl_basebigcliff_01b", "dk_biol_stl_basebigcliff_01c"]
# outer cliff ring: tops a little over the plaza, faces outward
for k in range(22):
    a = k * 360 / 22 + rng.uniform(-4, 4); r = 205 + rng.uniform(-10, 10); s = rng.uniform(3.0, 3.6)
    x, z = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
    scene.append([CL[k % 3], round(x, 1), round(-62 + rng.uniform(-4, 4), 1), round(z, 1), round(a + rng.uniform(-20, 20)), 0, 0, round(s, 2)])
# a lower skirt of cliffs, further out
for k in range(16):
    a = k * 360 / 16 + 11; r = 255 + rng.uniform(-10, 10); s = rng.uniform(2.2, 2.8)
    x, z = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
    scene.append([CL[(k + 1) % 3], round(x, 1), round(-70, 1), round(z, 1), round(a + 180 + rng.uniform(-30, 30)), 0, 0, round(s, 2)])
# the plaza: base-step slabs tiled so their tops make the ground (top ~ y 0)
ST = [("dk_biol_stl_basestep_01a", 8.0), ("dk_biol_stl_basestep_01b", 9.5), ("dk_biol_stl_basestep_01c", 4.7)]
for ring, (rr, n) in enumerate([(60, 8), (105, 13), (150, 18), (190, 22)]):
    for k in range(n):
        a = k * 360 / n + ring * 9 + rng.uniform(-3, 3); r = rr + rng.uniform(-6, 6)
        f, h = ST[(k + ring) % 3]; s = 2.6
        x, z = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
        scene.append([f, round(x, 1), round(-h * s + 0.5, 2), round(z, 1), round(rng.uniform(0, 360)), 0, 0, s])
# glow life on the plaza
PL = [("dk_kc_glow_plant_a", 3.0), ("dk_jngl_drs_glowingplant_01a", 2.5), ("dk_biol_drs_anemone_01a", 2.2), ("dk_biol_drs_featherworm_01a", 1.8),
      ("dk_myce_stl_longstemmushroom_01a", 1.2), ("dk_myce_stl_longstemmushroom_01c", 1.0), ("dk_biol_stl_coraltree_01a", 0.9), ("dk_jngl_sts_glowingredplant_01b", 2.4),
      ("dk_biol_drs_coral_01b", 2.0), ("dk_myce_sts_layeredmushroom_01a", 0.8)]
for k in range(90):
    a = rng.uniform(0, 360); r = rng.uniform(70, 195)
    f, s = PL[k % len(PL)]
    x, z = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
    scene.append([f, round(x, 1), 0.3, round(z, 1), round(rng.uniform(0, 360)), 0, 0, round(s * rng.uniform(0.8, 1.3), 2)])
scene.append(["ng_sky", 0, 0, 0, 0, 0, 0, 1400])
scene.append(["ng_moon", -500, 420, -900, 0, 0, 0, 60])
json.dump(scene, open("/home/claude/ng/scene_v3h.json", "w")); print(len(scene))
