"""Render a scene of nested MML-style transforms.
scene json: {"items":[{"f":name, "t":[[x,y,z,rx,ry,rz,sx,sy,sz], ...outer->inner]}], ...}
MML / three.js Euler order XYZ  =>  M = T * Rx * Ry * Rz * S  per level.
usage: compose2.py -- scene.json out.png "cam x,y,z" "look x,y,z" lens samples WxH [lit=name1,name2]"""
import bpy, json, math, mathutils, os, sys
args = sys.argv[sys.argv.index("--") + 1:]
scene, out, cam, look = args[:4]
lens = float(args[4]); samples = int(args[5]); res = args[6]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
C = mathutils.Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
DIRS = tuple(os.environ.get("DIRS", "/home/claude/ng/meshy/tex/").split(":")) + ("/home/claude/ng/meshy/tex/", "/home/claude/ng/glb2/", "/home/claude/ng/glb/")
cache = {}
def find(f):
    for d in DIRS:
        if os.path.exists(d + f + ".glb"): return d + f + ".glb"
    raise FileNotFoundError(f)
def load(f):
    if f not in cache:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=find(f))
        objs = [o for o in bpy.data.objects if o not in before]
        for o in objs: o.hide_render = True; o.hide_viewport = True
        cache[f] = [o for o in objs if o.type == "MESH"]
    return cache[f]
def level(t):
    x, y, z, rx, ry, rz, sx, sy, sz = t
    R = lambda a, ax: mathutils.Matrix.Rotation(math.radians(a), 4, ax)
    return mathutils.Matrix.Translation((x, y, z)) @ R(rx, "X") @ R(ry, "Y") @ R(rz, "Z") @ mathutils.Matrix.Diagonal((sx, sy, sz, 1))
S = json.load(open(scene))
for it in S["items"]:
    M = mathutils.Matrix.Identity(4)
    for t in it["t"]: M = M @ level(t)
    for src in load(it["f"]):
        o = bpy.data.objects.new(src.name + "_i", src.data); sc.collection.objects.link(o)
        o.matrix_world = C @ M @ C.inverted() @ src.matrix_world
        if it["f"] in ("ng_sky", "ng_moon"): o.visible_shadow = False
cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 8000
co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co)
to_bl = lambda v: mathutils.Vector((v[0], -v[2], v[1]))
cp = to_bl([float(v) for v in cam.split(",")]); lk = to_bl([float(v) for v in look.split(",")])
co.location = cp; co.rotation_euler = (lk - cp).to_track_quat("-Z", "Y").to_euler(); sc.camera = co
sd = bpy.data.lights.new("moon", "SUN"); sd.energy = float(os.environ.get("SUN", "2.5")); sd.color = (0.72, 0.78, 1.0); sd.angle = 0.05
so = bpy.data.objects.new("moon", sd); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(35))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.03, 0.035, 0.09, 1); bg.inputs[1].default_value = float(os.environ.get("AMB", "1.2"))
if os.environ.get("LAMP"):
    for k, lp in enumerate(os.environ["LAMP"].split(";")):
        x, y, z, pw = map(float, lp.split(","))
        ld = bpy.data.lights.new("lamp%d" % k, "POINT"); ld.energy = pw; ld.shadow_soft_size = 3
        lo = bpy.data.objects.new("lamp%d" % k, ld); sc.collection.objects.link(lo); lo.location = to_bl([x, y, z])
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
rx, ry = [int(v) for v in res.split("x")]; sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.view_settings.view_transform = "AgX"
sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("rendered", out)
