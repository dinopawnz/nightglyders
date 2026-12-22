"""v11l: drifting spore motes / fireflies above head height (review: "add subtle drifting spore motes/fireflies").
own_motes.glb: 16 small glowing motes (gold and cyan, 6-12 cm) scattered through an 8 x 3 x 8 m cloud.  world2.js places one cloud
over every deck group and slowly turns + bobs it (one looping m-attr-anim each - no script timers).
usage: bvenv/bin/python own_motes.py"""
import sys, math
sys.path.insert(0, "/home/claude/ng/scripts")
import numpy as np, bpy
from own_lib import Geo, write_visual, MATS
MATS.update({"mote_gold": dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1.0, 0.85, 0.5), strength=4.0, rough=0.3),
             "mote_cyan": dict(base="own_glow_cyan", emis="own_glow_cyan", tint=(1, 1, 1), glow=(0.6, 1.0, 1.0), strength=4.0, rough=0.3)})
R = np.random.default_rng(5); g = Geo()
for i in range(16):
    c = np.array([R.uniform(-4, 4), R.uniform(-1.5, 1.5), R.uniform(-4, 4)]); r = R.uniform(0.06, 0.12)
    V, N, UV, F = [], [], [], []
    for a in range(4):
        ph = math.pi * a / 3
        for b in range(6):
            t = 2 * math.pi * b / 5; n = np.array([math.sin(ph) * math.cos(t), math.cos(ph), math.sin(ph) * math.sin(t)])
            V.append(c + r * n); N.append(n); UV.append((0.5, 0.5))
    for a in range(3):
        for b in range(5):
            p, q, s, t2 = a * 6 + b, a * 6 + b + 1, (a + 1) * 6 + b + 1, (a + 1) * 6 + b
            F += [(p, q, s), (p, s, t2)]
    g.add("mote_gold" if i % 3 else "mote_cyan", V, N, UV, F)
write_visual("own_motes", g); print("own_motes written")
