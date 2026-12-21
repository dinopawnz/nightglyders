"""Render a view of the build (Cycles, night lighting) straight from city.json (+ the arena / pod extras) - for checking pieces.
usage: own_render.py out.png "cx,cy,cz" "lx,ly,lz" [lens=28] [radius=180] [samples=32] [res=1280x720] [names to skip, comma]
(positions in MML space; only items within `radius` of the look point are loaded)"""
import math, bpy, sys, json, math, os
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
out, cam, look = a[0], [float(v) for v in a[1].split(",")], [float(v) for v in a[2].split(",")]
lens = float(a[3]) if len(a) > 3 else 28; RAD = float(a[4]) if len(a) > 4 else 180; SAMP = int(a[5]) if len(a) > 5 else 32
res = a[6] if len(a) > 6 else "1280x720"; SKIP = set(a[7].split(",")) if len(a) > 7 and a[7] else set()
ROOT = "/home/claude/ng/"; V3 = ROOT + "meshy/v3/"
C = json.load(open(os.environ.get("CITY", ROOT + "meshy/city.json")))
items = [dict(f=it["f"], t=it["t"]) for it in C["items"]]
A = C["arena"]
SIDE = {"red": (-1, 1), "teal": (1, 1), "mustard": (-1, -1), "cream": (1, -1)}
for x, z, ang in A["petals"]:      # (v9: crew pads on the diagonals, each pad at its own height)
    dx, dz = x - A["c"][0], z - A["c"][1]; mid = math.hypot(dx, dz) < 3; axis = not mid and (abs(dx) < 3 or abs(dz) < 3)
    crew = None if mid or axis else [c for c, (sx, sz) in SIDE.items() if (dx > 0) == (sx > 0) and (dz > 0) == (sz > 0)][0]
    y0 = A["cf"] - A["pad_top"] * A["pad_s"] + (0.12 if mid else 0.06 if crew else 0)
    items.append(dict(f="own_pad_" + crew if crew else "own_pad", t=[[x, y0, z, 0, ang, 0, A["pad_s"], A["pad_s"], A["pad_s"]]]))
E = C["elev"]
items.append(dict(f="elevator_pod", t=[[0, C["decks"][2] - E["floor"], 0, 0, 90 - E["door_az"][3], 0, E["s"], E["s"], E["s"]]]))
items += [dict(f=n, t=[[0, 0, 0, 0, 0, 0, 1, 1, 1]]) for n in os.environ.get("EXTRA", "").split(",") if n]
import re as _re                                                                                                 # v10 lift call pads + signs
_D = json.loads(_re.search(r"const D = (\{.*?\});\n", open(ROOT + "nightglyders2.html").read()).group(1))
for _n, _y, _az, _g, _c, _z in _D["E"]["stops"]:
    _a = math.radians(_az); _x, _zz = 8.0 * math.cos(_a), 8.0 * math.sin(_a)
    items.append(dict(f="own_pad_lit", t=[[_x, _y - 0.094, _zz, 0, 90 - _az, 0, 1, 0.2, 1]]))
    items.append(dict(f="wd_call", t=[[_x, _y + 2.5, _zz, 0, 90 - _az, 0, 0.36, 0.36, 0.36]]))
items += [dict(f=n, t=[[0, 0, 0, 0, 0, 0, 1, 1, 1]]) for n in C.get("ramps", []) + ["own_trunk_back"]]      # v9 world-space pieces
if os.environ.get("NEWPODS", "1") == "1":                    # v11h: the pod houses as the page places them (bigger, enterable)
    items = [it for it in items if it["f"] != "pod_house" and it.get("tag") != "fungus"]
    for (_lv,) in _D["POD"]:
        items += [dict(f="own_pod_shell", t=[_lv]), dict(f="own_pod_in", t=[_lv])] + ([dict(f="own_pod_lights", t=[_lv])] if os.environ.get("PODLIGHTS") else [])
    for _fi, _z, _lv, _ci in _D["S"]:
        if _D["F"][_fi] in ("own_trail", "own_moth_landing", "own_gatefacade"): items.append(dict(f=_D["F"][_fi], t=[_lv]))
if os.path.exists("/home/claude/ng/meshy/moth_rides.json"):                                                      # v9 riding moths (at their start)
    for R_, y_, per_, st_ in json.load(open("/home/claude/ng/meshy/moth_rides.json")):
        ph = math.radians(st_); items.append(dict(f="glow_moth", t=[[-R_ * math.cos(ph), y_ + 0.2, R_ * math.sin(ph), 0, st_, 0, 5.5, 5.5, 5.5]]))

def lvl(t):
    x, y, z, rx, ry, rz, sx, sy, sz = t
    def R(ang, ax):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); M = np.eye(4)
        if ax == "x": M[1:3, 1:3] = [[c, -s], [s, c]]
        if ax == "y": M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
        if ax == "z": M[0:2, 0:2] = [[c, -s], [s, c]]
        return M
    T = np.eye(4); T[:3, 3] = [x, y, z]; return T @ R(rx, "x") @ R(ry, "y") @ R(rz, "z") @ np.diag([sx, sy, sz, 1])
Q = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
lp = np.array(look)
src = {}
def load(f):
    if f in src: return src[f]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=V3 + f + ".glb")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new: o.hide_render = True; o.hide_viewport = True
    src[f] = new; return new
n = 0
for it in items:
    if it["f"] in SKIP: continue
    M = np.eye(4)
    for t in it["t"]: M = M @ lvl(t)
    if np.linalg.norm(M[:3, 3] - lp) > RAD + 0.5 * max(abs(M[0, 0]), abs(M[1, 1]), abs(M[2, 2]), 1) * (1 if it["f"].startswith("own_") else 1.2) and not it["f"].startswith(("own_", "trunk", "crown")):
        continue
    if not os.path.exists(V3 + it["f"] + ".glb"): print("missing", it["f"]); continue
    objs = load(it["f"])
    emp = bpy.data.objects.new("e", None); sc.collection.objects.link(emp)
    emp.matrix_world = Matrix((Q @ M @ np.linalg.inv(Q)).tolist())
    roots = [o for o in objs if o.parent is None or o.parent not in objs]
    def dup(o, parent):
        c = o.copy(); sc.collection.objects.link(c); c.hide_render = False; c.hide_viewport = False; c["src"] = it["f"]
        c.parent = parent; c.matrix_parent_inverse = Matrix.Identity(4)
        for ch in o.children: dup(ch, c)
    for r in roots: dup(r, emp)
    n += 1
print("placed", n)
cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 4000; cd.clip_start = 0.3
co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co)
cp = Vector((cam[0], -cam[2], cam[1])); lk = Vector((look[0], -look[2], look[1]))
co.location = cp; co.rotation_euler = (lk - cp).to_track_quat("-Z", "Y").to_euler(); sc.camera = co
sd = bpy.data.lights.new("moon", "SUN"); sd.energy = float(os.environ.get("SUN", "2.4")); sd.color = (0.62, 0.68, 1.0); sd.angle = 0.04
so = bpy.data.objects.new("moon", sd); sc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(30))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.03, 0.03, 0.08, 1); bg.inputs[1].default_value = float(os.environ.get("AMB", "1.0"))
sc.render.engine = "CYCLES"; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = [int(v) for v in res.split("x")]
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
sc.render.filepath = out
if os.environ.get("DIAG"):        # "x,y;x,y" pixels: name the item each camera ray hits (no render)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    W_, H_ = sc.render.resolution_x, sc.render.resolution_y
    from bpy_extras.object_utils import world_to_camera_view
    fr = [co.matrix_world @ v for v in cd.view_frame(scene=sc)]       # tr, br, bl, tl
    for pix in os.environ["DIAG"].split(";"):
        px, py = [float(v) for v in pix.split(",")]; u, v = px / W_, py / H_
        top = fr[3].lerp(fr[0], u); bot = fr[2].lerp(fr[1], u); pt = top.lerp(bot, v)
        d = (pt - co.location).normalized()
        hit, loc, nrm, idx, ob, M = sc.ray_cast(dg, co.location, d)
        print("DIAG", pix, ob.get("src") if hit else None, ob.name if hit else None, tuple(round(c, 1) for c in (loc.x, loc.z, -loc.y)) if hit else None)
    raise SystemExit
bpy.ops.render.render(write_still=True)
print("rendered", out)
