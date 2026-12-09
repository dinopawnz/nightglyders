"""v11 THE CROWN FLOOR (was part of own_hollow): the stone bowl floor at the top of the tree (r 60.5, 1 m thick) - now with
 - the LIFT SHAFT through its middle (r 3.6, like the Root Hall: the seed pod now rides all the way up to the treehouse),
 - the CLIMB'S HATCH (r 3.4) where the Heartroot comes up from inside the trunk, ringed in gold, with a low railing round it
   (open toward the treehouse so climbers step straight out),
 - glowing rings.  Solid = one closed prism of the same outline (+ the hatch railing as closed blocks).
usage: python3 own_crown.py"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
from own_poly import *
from shapely.geometry import Polygon

R_MEET = C["crown_gate"][2]                          # 60.5: where the crown gate's branch walks in
SHAFT = 3.6
HATCH_AZ, HATCH_R, HATCH_RAD = 95.0, 29.0, 3.4
HX, HZ = HATCH_R * math.cos(math.radians(HATCH_AZ)), HATCH_R * math.sin(math.radians(HATCH_AZ))
RAIL_R, RAIL_GAP = 4.05, 64.0                         # railing round the hatch; the gap faces the treehouse (toward the middle)
GAP_AZ = (HATCH_AZ + 180.0) % 360.0

def build():
    vis = Geo(); cm = ColMesh(); y = CF
    floor = disc(0, 0, R_MEET, 256).difference(disc(0, 0, SHAFT, 64)).difference(disc(HX, HZ, HATCH_RAD, 64))
    rings = [disc(HX, HZ, HATCH_RAD + 0.55, 64).difference(disc(HX, HZ, HATCH_RAD, 64)),        # gold round the hatch
             disc(0, 0, SHAFT + 0.5, 64).difference(disc(0, 0, SHAFT, 64)),                       # gold round the lift shaft
             disc(0, 0, 56.6, 256).difference(disc(0, 0, 56.0, 256))]                             # cyan near the rim
    stone = floor
    for r_ in rings: stone = stone.difference(r_)
    flat_poly(vis, "stone", stone, y, 4.0)
    flat_poly(vis, "glow_gold", rings[0], y, 1.0); flat_poly(vis, "glow_gold", rings[1], y, 1.0); flat_poly(vis, "glow_cyan", rings[2], y, 1.0)
    flat_poly(vis, "wood_dk", floor, y - 1.0, 4.0, up=False)
    # walls: the outer rim (wood), the shaft and the hatch (stone collars)
    poly_walls(vis, "wood", disc(0, 0, R_MEET, 256), y - 1.0, y, 2.0)
    poly_walls(vis, "stone", disc(0, 0, SHAFT, 64), y - 1.0, y, 2.0, outward=False)
    poly_walls(vis, "stone", disc(HX, HZ, HATCH_RAD, 64), y - 1.0, y, 2.0, outward=False)
    prism(cm, floor, y, 1.0)
    # the hatch railing: posts, a curved hand rail, a gold glow line; solid = a closed curved block 1.1 m high
    a0 = GAP_AZ + RAIL_GAP / 2; a1 = GAP_AZ + 360 - RAIL_GAP / 2
    A = np.linspace(a0, a1, 40)
    arc = np.array([[HX + RAIL_R * math.cos(math.radians(a)), y, HZ + RAIL_R * math.sin(math.radians(a))] for a in A])
    sweep(vis, "sunwood", arc + [0, 1.05, 0], rounded_rect(0.16, 0.12, 0.05, seg=1), tile=(2.0, 1.0), cap=True)
    sweep(vis, "sunwood", arc + [0, 0.5, 0], rounded_rect(0.08, 0.08, 0.03, seg=1), tile=(2.0, 1.0), cap=True)
    sweep(vis, "glow_gold", arc + [0, 1.12, 0], circle(0.025, 4), tile=(3.0, 1.0), cap=True)
    for a in np.linspace(a0, a1, 9):
        p0 = np.array([HX + RAIL_R * math.cos(math.radians(a)), y, HZ + RAIL_R * math.sin(math.radians(a))])
        sweep(vis, "sunwood", np.array([p0, p0 + [0, 1.15, 0]]), rounded_rect(0.16, 0.16, 0.04, seg=1), tile=(1.0, 1.0), cap=True)
    rail_poly = Polygon([(HX + (RAIL_R + s * 0.1) * math.cos(math.radians(a)), HZ + (RAIL_R + s * 0.1) * math.sin(math.radians(a)))
                         for s, AA in ((1, A), (-1, A[::-1])) for a in AA])
    prism(cm, rail_poly, y + 1.1, 1.1)
    V, F = cm.arrays(); n = write_col("own_crown", V, F)
    write_visual("own_crown", vis)
    print("own_crown visual", vis.count(), "tris; solid", n, "open edges", closed_edges(V, F))
    save_meta("own_crown", {"hatch": [HX, CF, HZ, HATCH_RAD], "shaft": SHAFT, "gap_az": GAP_AZ})

if __name__ == "__main__":
    build()
