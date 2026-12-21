"""v11h GLOWCAP TRAIL (models): every cap from own_trails.json, modelled in Blender and merged into ONE file (one draw per
material - the owner's frame-rate rule: merge static props) + ONE solid collider (a closed 8-sided slab under each cap top).
A cap: a wide glowing mushroom top you can stand on (teal or violet like the bounce mushrooms), gills underneath, a short
stem hanging below it with root curls, and a few glowing tendrils with seed bulbs dangling down; now and then baby mushrooms on
its rim.  The glide-hop caps are bigger, with a glowing ring round the rim (a landing pad you can see from far off).
usage: bvenv/bin/python own_trails_build.py  -> meshy/v3/own_trail.glb, own_trail_col.glb"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
import bpy, bmesh
from shapely.geometry import Point
from own_props import obj, reset, V3, lathe, tube
import own_kit as KIT
from own_lib import Geo, MATS, write_visual, write_col, ColMesh
from own_poly import prism
import own_bounce                                   # (its materials: shcap / shcapt / shstem / shgill)

T = json.load(open("/home/claude/ng/meshy/v3/own_trails.json"))
rng = np.random.default_rng(77)

def mushroom(x, y, z, h, r, capmat):
    obj("ms_stem", lathe([(0, 0), (r * 0.38, 0), (r * 0.3, h * 0.5), (r * 0.33, h), (0, h)], 7, c=(x, y, z)), "shstem", (0, 1, 0), 0.6, smooth=70, uv="cyl")
    obj("ms_cap", lathe([(0, h + r * 0.55), (r * 0.6, h + r * 0.48), (r, h + r * 0.12), (r * 0.95, h - 0.02), (0.0, h + 0.05)], 10, c=(x, y, z)), capmat, (0, 1, 0), 0.6, smooth=70)

def cap(c, rc, top, capmat, glide):
    x, z = c[0], c[2]; y = top
    segs = 18 if glide else 16
    prof = [(0, 0.0), (0.45 * rc, -0.01), (0.8 * rc, -0.05), (0.97 * rc, -0.14), (1.04 * rc, -0.27), (1.0 * rc, -0.39), (0.9 * rc, -0.44)]
    obj("cap", lathe(prof, segs, c=(x, y, z)), capmat, (0, 1, 0), 1.2, smooth=70)
    obj("gill", lathe([(0.9 * rc, -0.44), (0.62 * rc, -0.4), (0.32 * rc, -0.43), (0.2 * rc, -0.56), (0, -0.56)], segs, c=(x, y, z)), "shgill", (1, 0, 0), 0.8, smooth=60)
    L = rng.uniform(0.9, 1.6)
    obj("stem", lathe([(0, -0.5), (0.2 * rc, -0.5), (0.16 * rc, -0.5 - L * 0.45), (0.18 * rc, -0.5 - L * 0.75), (0.1 * rc, -0.5 - L), (0, -0.55 - L)], 9, c=(x, y, z)), "shstem", (0, 1, 0), 0.6, smooth=70, uv="cyl")
    for k in range(3):                                       # root curls off the stem's foot
        a = rng.uniform(0, 2 * math.pi); d = np.array([math.cos(a), 0, math.sin(a)])
        p0 = np.array([x, y - 0.5 - L * 0.8, z])
        path = [p0, p0 + d * 0.25 * rc + [0, -0.15, 0], p0 + d * 0.42 * rc + [0, -0.05, 0], p0 + d * 0.5 * rc + [0, 0.1, 0]]
        obj("curl", tube(path, 0.035 * rc, 5), "shstem", (1, 0, 0), 0.5, smooth=60)
    nt = 3 if glide else int(rng.integers(2, 4))
    for k in range(nt):                                      # glowing tendrils with a seed bulb at the end
        a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.45, 0.8) * rc; Lt = rng.uniform(0.8, 2.2)
        p0 = np.array([x + rr * math.cos(a), y - 0.42, z + rr * math.sin(a)])
        path = [p0 + [0.05 * math.sin(3 * t), -Lt * t, 0.05 * math.cos(2 * t)] for t in np.linspace(0, 1, 6)]
        obj("tendril", tube(path, 0.022, 4, cap=False), "glow_violet" if capmat == "shcapt" else "glow_cyan", (0, 1, 0), 1.0, smooth=60)
        e = path[-1]
        obj("bulb", lathe([(0, -0.09), (0.07, -0.05), (0.08, 0.02), (0.04, 0.08), (0, 0.09)], 6, c=tuple(e)), "bulb_rose" if k % 2 else "bulb_glow", (0, 1, 0), 0.3, smooth=80)
    if glide:                                                # a glowing rim ring: the landing pad you aim for
        ring = [(x + 1.0 * rc * math.cos(t), y - 0.2, z + 1.0 * rc * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)]
        obj("ring", tube(ring, 0.05, 5, cap=False), "glow_violet" if capmat == "shcapt" else "glow_cyan", (1, 0, 0), 1.0, smooth=70)
    if rng.uniform() < 0.35:                                 # baby mushrooms right on the rim (never in the middle where you land)
        for k in range(int(rng.integers(1, 3))):
            a = rng.uniform(0, 2 * math.pi); rr = 0.9 * rc
            mushroom(x + rr * math.cos(a), y - 0.12, z + rr * math.sin(a), rng.uniform(0.18, 0.32), rng.uniform(0.12, 0.2), capmat)

reset()
cm = ColMesh(); n = 0
for L in T["trails"]:
    glide = L["kind"] == "glide"
    for i, c in enumerate(L["caps"]):
        rc, top = c[3], c[4]
        capmat = "shcapt" if (glide or (i // 3) % 2) else "shcap"
        cap(c, rc, top, capmat, glide)
        prism(cm, Point(c[0], c[2]).buffer(rc * 0.94, 2), top - 0.03, 0.5)        # (8 sides) the slab you stand on
        n += 1
g = Geo()
for m, (Vv, N, UV, Fc) in KIT.parts_geo().items(): g.add(m, Vv, N, UV, Fc)
write_visual("own_trail", g)
V, Fc = cm.arrays(); write_col("own_trail", V, Fc)
print("own_trail", n, "caps,", g.count(), "tris; collider", len(Fc), "tris")
