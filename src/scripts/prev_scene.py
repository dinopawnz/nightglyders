import json, math
d = json.load(open("/home/claude/ng/meshy/city.json"))
it = d["items"]
it.append({"f": "ng_sky", "t": [[0, 0, 0, 0, 0, 0, 900, 900, 900]]})
mx, mz = 640 * math.sin(math.radians(-30)), 640 * math.cos(math.radians(-30))
it.append({"f": "ng_moon", "t": [[mx, 430, mz, 0, 0, 0, 40, 40, 40]]})
a = d["arena"]
for x, z, ang in a["petals"]: it.append({"f": "glow_pad", "t": [[x, a["cf"] - a["pad_top"] * a["pad_s"], z, 0, ang, 0, a["pad_s"], a["pad_s"], a["pad_s"]]]})
for i, (x, z) in enumerate(a["perches"][:5]): it.append({"f": "roost_perch_lit", "t": [[x, a["cf"] + 1.2 - 1.62 * 2.6, z, 0, i * 47, 0, 2.6, 2.6, 2.6]]})
e = d["elev"]
it.append({"f": "elevator_pod", "t": [[0, d["decks"][2] - e["floor"], 0, 0, 90 - 278, 0, 5, 5, 5]]})
it.append({"f": "wd_title", "t": [[0, 34, 300, 0, 0, 0, 9, 9, 9]]})
json.dump(d, open("/home/claude/ng/prev3/full.json", "w"))
