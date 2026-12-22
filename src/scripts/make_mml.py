"""city.json -> the MML document nightglyders2.html (+ the list of files to pack)"""
import json, math, re, os
ROOT = "/home/claude/ng/"
C = json.load(open(ROOT + "meshy/city.json"))
v1 = open(ROOT + "nightglyders_src.html").read()
world = open(ROOT + "scripts/world2.js").read()

F = []
def fi(n):
    if n not in F: F.append(n)
    return F.index(n)
def flat(t): return [round(v, 3) for lvl in t for v in lvl]
def Rm_y(a, v):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2]]
def Rm_z(a, v):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]]

L_NAT = 1.904
# v11i THE CAVE RAID (raid_ng.js): where its arena sits on the cave floor, and the Root Guardian's proportions (raid units; x1.9 = m)
RAID_C = [0.0, -109.98, -130.0]
RAID = {"c": RAID_C, "base_s": 11.0, "body_s": 15.5, "body_y": 7.0, "heart": [0, 17.5, 3.5], "hand": [11.5, 11.5, 4.0], "halo": [13.5, -3.5], "song": None}
S, L, POD, H, CR = [], [], [], [], []
INTERIOR_TAGS = {"cot", "hearth", "flora", "critter"}
def zone_of(it):
    if it.get("zone") == "c": return 2
    t0 = it["t"][0]
    if it.get("tag") in INTERIOR_TAGS and math.hypot(t0[0], t0[2]) < 40 and abs(t0[1]) < 4: return 1
    if it.get("tag") == "bridge" and t0[1] > 10: return 1
    return 0
for it in C["items"]:
    tag, f = it.get("tag"), it["f"]
    if tag == "fungus": continue
    if it.get("zone") == "c" and math.hypot(it["t"][0][0] - RAID_C[0], it["t"][0][2] - RAID_C[2]) < 112: continue    # v11i: the raid arena's floor is clear          # v11h: the shelf fungi stuck on the trunk led nowhere -> gone (the Glowcap Trail replaces them)
    if f == "great_hall" and it["t"][0][1] > 200: continue
    if f == "glow_flora" and abs(it["t"][0][0] + 23.63) < 0.3 and abs(it["t"][0][2] - 26.244) < 0.3: continue   # v11: makes room for the climb's first ledges          # v11: the crown's old Lodge -> the treehouse (the lift shaft runs there now)
    z = zone_of(it)
    if tag == "limb":
        if len(it["t"]) == 1:
            t0 = it["t"][0]; mid = [round(t0[0], 2), round(t0[1] + 0.77 * t0[7], 2), round(t0[2], 2)]
        else:
            t0, t1 = it["t"]
            mid = Rm_y(t0[4], Rm_z(t0[5], [-0.5 * L_NAT * t1[6], 0, 0]))
            mid = [round(t0[0] + mid[0], 2), round(t0[1] + mid[1], 2), round(t0[2] + mid[2], 2)]
        k = max(0, min(12, round(mid[1] / 24)))
        L.append([fi(f), fi(it["lit"]), flat(it["t"]), fi(it["col"]), k, mid]); continue
    if tag == "pod":                       # v11h: bigger (x10), still hanging from the same point, door turned sideways
        t0 = list(it["t"][0]); sg_ = 1 if len(POD) % 2 == 0 else -1          # the door looks sideways off the bough (alternate sides):
        t0[4] = round(math.degrees(math.atan2(-t0[2] * sg_, t0[0] * sg_)), 2)    # you run out along the bough, hop off its side, glide in
        if os.path.exists(ROOT + "meshy/v3/own_pod_ry.json"): t0[4] = json.load(open(ROOT + "meshy/v3/own_pod_ry.json"))[len(POD)]   # (own_pod_orient.py: the way with a clear glide in)
        t0[3] = t0[5] = 0.0; t0[6] = t0[7] = t0[8] = 10.0
        POD.append([flat([t0])]); continue
    if tag == "hearth":
        t = it["t"][0]; H.append([t[0], t[1], t[2], t[6], z]); continue
    if tag == "critter":
        t = it["t"][0]; CR.append([t[0], t[1], t[2], t[4], t[6], z]); continue
    col = it.get("col")
    if not col and tag != "doorframe" and os.path.exists(ROOT + "meshy/v3/" + f + "_col.glb"): col = f + "_col"     # (v9: the trunk pieces too - their bark, made solid)
    S.append([fi(f), z, flat(it["t"]), fi(col) if col else -1])

# v11l: the deck dressing (own_deckdeco.py) - prop groups on the Hearth + Village decks (big props solid, flora walk-through) and
# one flush visual per deck (moss, path stones + glowcaps, root ridges)
if os.path.exists(ROOT + "meshy/v3/deck_deco.json"):
    for it in json.load(open(ROOT + "meshy/v3/deck_deco.json")):
        t_ = it["t"]
        if it["f"] == "hearth": H.append([t_[0], t_[1], t_[2], t_[6], 0]); continue                 # clickable: stirs the tree's song
        if it["f"] == "bark_critter": CR.append([t_[0], t_[1], t_[2], t_[4], t_[6], 0]); continue    # sways, hops + chirps when clicked
        S.append([fi(it["f"]), 0, flat([t_]), fi(it["f"] + "_col") if it["col"] else -1])
    for _k in (1, 2): S.append([fi("own_deckdeco%d" % _k), 0, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), -1])
    MOTES = [[round(it["t"][0], 2), round(it["t"][1] + 4.5, 2), round(it["t"][2], 2)] for it in json.load(open(ROOT + "meshy/v3/deck_deco.json"))
             if (it["f"], it["group"]) in (("hearth", "hearth"), ("root_arch", "nook")) or (it["f"] == "giant_shroom" and it["t"][6] > 3.9) or (it["f"] == "lily_floor" and it["t"][6] > 1.2)]
else:
    MOTES = []
if os.path.exists(ROOT + "meshy/v3/own_hangers.glb"): S.append([fi("own_hangers"), 0, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), -1])   # v11l vines + lamp-posts
D = C["decks"]; EL = C["elev"]
stops = []
for k, (name, y) in enumerate(EL["stops"]):
    az = EL["door_az"][k]
    gate = None
    if name in ("hearth", "village"):
        gate = [EL["s"] * 0.66 + 0.7 + 0.77 * 2.2, 2.1, 2.2]       # pad pivot (outer face), centre height, scale
    a = math.radians(az + 16); r = 7.5
    call = [round(r * math.cos(a), 2), round(y + 5.2, 2), round(r * math.sin(a), 2)]
    zn = 2 if name == "cave" else 1
    stops.append([name, round(y, 2), az, gate, call, zn])
# v11: the pod rides on up through the crown floor to the TREEHOUSE (a door in the Heartwood tower rises when it is there)
TH = json.load(open(ROOT + "meshy/v3/own_treehouse.json"))
_a = math.radians(TH["door"][0] - 24)
stops.append(["crown", round(C["crown_floor"], 2), TH["door"][0], "door", [round(6.3 * math.cos(_a), 2), round(C["crown_floor"] + 4.9, 2), round(6.3 * math.sin(_a), 2)], 0])
POD_S = EL["s"]
E = {"s": POD_S, "floor": round(EL["floor"], 3), "stops": stops, "lid": {"y": round(0.4 - 0.77 * 4.2, 2), "s": 4.2, "slide": -9.0}}
A = C["arena"]; A = dict(A); A["r"] = 27.0; A["perch_r"] = 2.2
AMB = [[0, 2, 160], [120, 2, 40], [-120, 2, 40], [0, D[1] + 2, 0], [0, D[2] + 2, 0], [0, C["crown_floor"] + 2, 0], [0, -105, 30]]
M = [[round(a, 1), round(r * 0 + 70 + (k % 5) * 18, 1), round(y, 1), round(40 + k * 3.7, 1), round(s, 2)] for k, (a, r, y, s) in enumerate(C["moths"])]
for k, m in enumerate(M): m[2] = round(12 + (k * 23) % 230, 1)
import sys; sys.argv = ["x"]
_c = {}; exec(open(ROOT + "scripts/city.py").read().split('if __name__')[0], _c)
HOST_Y = round(_c["ground"](22, 318), 2)
EDGE_Y = 0.0
# v9: the trunk's solid = each Meshy bark piece's own solid (via S) + the dark-bark lining just inside the bark (stops you at any hole)
S.append([fi("own_trunk_back"), 0, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), -1])
for rn in C.get("ramps", []): S.append([fi(rn), 0, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), fi(rn + "_col")])     # v9 boarding ramps (world space)
CO = [fi("own_trunk_back_col")]
for nm, col, zn in (("own_crown", "own_crown_col", 0), ("own_treehouse", "own_treehouse_col", 0), ("own_climb", "own_climb_col", 1), ("own_climb_top", None, 0),
                   ("own_sinkhole", "own_sinkhole_col", 0)):     # v11 the crown, the treehouse, the climb, the updraft
    S.append([fi(nm), zn, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), fi(col) if col else -1])
# v11e BOUNCE MUSHROOMS: a giant mushroom tower on the Hearth and the Village deck (own_bounce.py); the moving caps are in world2.js
BNC = json.load(open(ROOT + "meshy/v3/own_bounce.json"))
for lv_ in BNC["levels"]:
    S.append([fi("own_btower_" + lv_["v"]), 0, flat([[lv_["c"][0], lv_["c"][1], lv_["c"][2], 0, lv_["ry"], 0, 1, 1, 1]]), fi("own_btower_col")])
# v11h THE FRONT DOOR: a bark facade + a gothic arch of roots round the front gate (own_gatefacade.py)
S.append([fi("own_gatefacade"), 0, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), fi("own_gatefacade_col")])
# v11h THE GLOWCAP TRAIL: floating mushroom caps right round the tree at the Village level (own_trails.py / own_trails_build.py)
TRL = json.load(open(ROOT + "meshy/v3/own_trails.json"))
S.append([fi("own_trail"), 0, flat([[0, 0, 0, 0, 0, 0, 1, 1, 1]]), fi("own_trail_col")])
def _face(p, v): return round(math.degrees(math.atan2(v[0] - p[0], v[2] - p[2])), 1)
_c0 = TRL["trails"][0]["caps"][0]; _P = TRL["trails"][0]["P"]
_sg1 = [_c0[0], _c0[4] + 3.4, _c0[2]]; _v1 = [_P[0] * 0.9, 0, _P[2] * 0.9]
_A2 = C["deck_c"][1]; _a = math.radians(_A2 - 100.5); _sg2 = [80.5 * math.cos(_a), D[2] + 3.3, 80.5 * math.sin(_a)]
_a = math.radians(_A2 - 80.0); _v2 = [80.0 * math.cos(_a), 0, 80.0 * math.sin(_a)]
TRAIL = {"signs": [[round(v, 2) for v in _sg1] + [_face(_sg1, _v1)], [round(v, 2) for v in _sg2] + [_face(_sg2, _v2)]]}
# v11h THE MOTH RIDE (own_mothride.py): the landing mushroom on the island + the moth's route (stops: landing, Hearth, Village)
MR = json.load(open(ROOT + "meshy/v3/own_mothride.json"))
_lx, _ly, _lz, _top = MR["landing"]; _ry = round(math.degrees(math.atan2(_lx, _lz)), 1)      # (its +z, the moth's side, faces out)
S.append([fi("own_moth_landing"), 0, flat([[_lx, _ly, _lz, 0, _ry, 0, 1, 1, 1]]), fi("own_moth_landing_col")])
_ms = []
for _k, _loc in MR["gaps"].items():                                                          # a sign over each deck stop
    _a = math.radians(C["deck_c"][int(_k) - 1] + _loc); _p = [104.0 * math.cos(_a), D[int(_k)] + 3.4, 104.0 * math.sin(_a)]
    _ms.append([round(_p[0], 2), round(_p[1], 2), round(_p[2], 2), _face(_p, [60.0 * math.cos(_a), 0, 60.0 * math.sin(_a)])])
MRIDE = {"route": MR["route"], "stops": MR["stops"], "landing": MR["landing"], "ry": _face([_lx, 0, _lz], [0.0, 0, 175.0]), "signs": _ms}     # (faces the lantern path)
CL = json.load(open(ROOT + "meshy/v3/own_climb.json")); UPD = json.load(open(ROOT + "meshy/v3/own_sinkhole.json"))
RIDE = json.load(open(ROOT + "meshy/moth_rides.json")) if os.path.exists(ROOT + "meshy/moth_rides.json") else []     # v9 rideable moths
DATA = {"MOTES": MOTES, "RAID": RAID, "TRAIL": TRAIL, "MRIDE": MRIDE, "RIDE": RIDE, "F": F, "S": S, "CO": CO, "L": L, "POD": POD, "H": H, "C": CR, "M": M, "SW": [], "E": E, "A": A, "AMB": AMB,
        "TH": {"sign": TH["sign"], "s": TH["sign_s"], "gp": TH["glyde_point"]}, "THP": TH.get("props", []), "THF": TH.get("fires", []), "THS": TH.get("signs", []),
        "CLIMB": {"moths": [[round(v, 2) for v in m] for m in CL["moths"]], "start": [round(v, 2) for v in CL["start"]]},
        "UPD": {"path": [[round(v, 2) for v in q] for q in UPD["moth"]], "hole": UPD["hole"]}, "BNC": {k_: BNC[k_] for k_ in ("levels", "cap_top", "H", "A", "B", "seed", "sign_bounce", "sign_secret")}, "title": {"x": 0, "y": 22, "z": 290, "s": 9.0}, "hostAt": {"x": 22, "y": HOST_Y, "z": 318}}

# ------------------------------------------------------------------ assemble the document from v1's core + the new world
core = v1[v1.index('<m-group id="root"></m-group>'):v1.index("  function buildWorld() {")]
tail = "})();\n</script>\n"
core = core.replace('const VER = "?v=1";', 'const VER = "?v=9";')
core = core.replace("""  const PLAZA = 48;                    // the plaza (top of the hill) above the ground
  const SPOTS = { here: { x: 0, y: PLAZA, z: -146 }, show: { x: 0, y: PLAZA + 1, z: -340 } };""",
"""  const SPOTS = { here: { x: 0, y: EDGE_Y, z: -322 }, show: { x: 0, y: EDGE_Y, z: -1100 } };   // the island's front edge sits at the placement spot""")
core = core.replace('model("ng_floatlamp", S3(1.2), placer);', 'model("seed_lantern", Object.assign({ y: 3.6 }, S3(1.6)), placer);')
# no primitives anywhere: drop the cube/cylinder helpers (colliders are invisible copies of real models)
core = re.sub(r"  const solid = .*?\n", "", core)
core = re.sub(r"  const HIT = .*?\n", "", core)
core = re.sub(r"  const hitBox = .*?\n", "", core)
core = core.replace('if (n.tagName.toLowerCase() !== "m-model") { n.setAttribute("color", "#ff00ff"); n.setAttribute("opacity", "0.35"); } ', "")
core = core.replace("EDGE_Y", str(EDGE_Y))
core = core.replace('const D = /*DATA*/null;', 'const D = ' + json.dumps(DATA, separators=(",", ":")) + ';')
core = core.replace('"BUILT - THE GLYDERHEART IS UP. ROOST RUSH: play (crews) then start"', '"BUILT - THE NIGHTGLYDER TREE IS UP. ROOST RUSH: play (crews) then start"')
# colliders: NO visible="false" (Otherside then never loads them = nothing solid); the _col files carry a fully see-through
# material instead. "pads" swaps them to pink see-through copies (_colv) so you can check where they are.
core = core.replace('''  const colModel = (file, attrs, parent) => { const n = el("m-model", Object.assign({ src: url(file), collide: "true", "cast-shadows": "false" }, SHOW_PADS ? {} : { visible: "false" }, attrs || {}), parent); COLS.push(n); return n; };''',
'''  const colModel = (file, attrs, parent) => { const n = el("m-model", Object.assign({ src: url(SHOW_PADS ? file + "v" : file), collide: "true", "cast-shadows": "false" }, attrs || {}), parent); n._f = file; COLS.push(n); return n; };''')
core = re.sub(r'    if \(cmd === "pads"\) \{.*?\n', '    if (cmd === "pads") { SHOW_PADS = !SHOW_PADS; COLS.forEach((n) => n.setAttribute("src", url(SHOW_PADS ? n._f + "v" : n._f))); hostMsg("COLLIDERS " + (SHOW_PADS ? "SHOWN (PINK)" : "HIDDEN")); return; }\n', core)
assert 'visible: "false" }, attrs' not in core and 'n._f + "v"' in core
# v9: primitives only as INVISIBLE solid boxes / click boxes (the Spire way) - two helpers in world2.js, nothing visible
assert "m-cube" not in core and "m-cylinder" not in core and world.count('"m-cube"') == 2 and "m-cylinder" not in world and "m-sphere" not in world
assert 'visible: "false" }, attrs' in world and 'opacity: 0, collide: "false"' in world

world = world.replace("/*RAID*/", open(ROOT + "scripts/raid_ng.js").read())
HEAD = open(ROOT + "scripts/header2.txt").read()
doc = HEAD + core + world + tail
open(ROOT + "nightglyders2.html", "w").write(doc)
extra = ["ng_sky", "ng_moon", "wd_title", "seed_lantern", "glow_moth", "glow_moth_red", "glow_moth_teal", "glow_moth_mustard", "glow_moth_cream",
         "hearth", "bark_critter", "own_pod_shell", "own_pod_in", "own_pod_col", "own_pod_lights", "seed_lantern_lit", "own_motes", "elevator_pod_e", "own_pod_floor", "own_pad", "own_pad_col", "own_pad_lit", "own_pad_red", "own_pad_teal", "own_pad_mustard", "own_pad_cream", "giant_shroom", "giant_shroom_col", "own_perch", "own_perch_lit", "own_perch_col", "shelf_fungus", "shelf_fungus_col", "hearth_col", "bark_critter_col",
         "own_sky_gold", "own_th_door", "own_th_door_col", "citadel_fx_fire", "own_bsh_base", "own_bsh_stem", "own_bsh_cap_v", "own_bsh_cap_t", "own_bseed", "own_trail", "own_trail_col", "own_moth_landing", "own_moth_landing_col", "glow_moth_teal", "rg_body", "rg_fist", "rg_base", "icq_ring", "icq_blade"] + sorted(l.strip() for l in open("/home/claude/raid/names.txt") if l.strip().startswith("icr_")) + sorted(set(p_[0] for p_ in TH.get("props", [])))
words = ["wd_" + w for w in "cave roots hearth village lodge roostrush crews ready dance find drop safe out wins draw red teal mustard cream call crown climb glydept updraft rest lookout down balcony lift bounce secret found glowcap mothride guardian rr1 rr2 rr3 rr4 rr5".split()] + ["wd_d%d" % d for d in range(10)]
json.dump(sorted(set(F + extra + words)), open(ROOT + "meshy/pack_list.json", "w"))
print("doc", len(doc) // 1024, "KB; files", len(set(F + extra + words)), "; statics", len(S), "limbs", len(L), "pods", len(POD))
