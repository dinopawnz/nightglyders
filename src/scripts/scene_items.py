import json, math, sys
D = json.load(open("/home/claude/ng/data.json"))
def items(zones, extra=""):
    it = []
    for f, x, y, z, ry, s, zone in D["dress"]:
        if zone in zones: it.append(f"{f}:{x},{y},{z}:{ry}:{s}")
    return ";".join(it) + (";" + extra if extra else "")
mode = sys.argv[1]
if mode == "hero":
    lit = ";".join(f"ng_lit_b{k}" for k in (5, 6, 7, 8, 9, 10))
    rings = ";".join(f"ng_ring:{x},{y},{z}:{ry}:1.4" for x, y, z, ry in D["rings"][:6])
    lifts = ";".join(f"ng_blossom:{x},{y0+9},{z}" for x, z, y0, y1 in D["lifts"])
    print(items("o", f"ng_sky:0,0,0:0:900;ng_moon:-355,300,-508:0:42;ng_hill;ng_trunk;ng_trunk_dress;ng_branches;ng_canopy;ng_roost;ng_balcony_nursery;ng_balcony_gallery;{lit};{rings};{lifts}"))
elif mode == "hall":
    print(items("r", "ng_trunk;ng_trunk_dress;ng_floors;ng_pod:0,0,0;wd_roots:0,4.4,4:0:0.62"))
elif mode == "cave":
    pet = ";".join(f"ng_rr_petal:{31.5*math.sin(math.radians(a)):.2f},-46,{31.5*math.cos(math.radians(a)):.2f}:{a}" for a in range(0, 360, 45))
    per = []
    for i, (x, z) in enumerate(D["perches"]):
        if i % 4 == 0: per.append(f"ng_perch:{x},-46,{z};ng_perch_lit:{x},-46,{z}")
    print(items("c", f"ng_cave;ng_lake;{pet};{';'.join(per)};ng_pod:0,-46,0;wd_roostrush:0,-33.5,7.6:0:2"))
