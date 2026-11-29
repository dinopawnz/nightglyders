"""place GLB instances with MML-style transforms (group ry=az > rx=tilt > ry=roll, uniform scale) and render.
usage: compose.py scene.json out.png "cam x,y,z" "look x,y,z" lens samples res"""
import sys; sys.path.insert(0, "/home/claude/ng/scripts")
import bpy, json, math, mathutils, os
args = sys.argv[sys.argv.index("--") + 1:]
scene, out, cam, look = args[:4]
lens = float(args[4]); samples = int(args[5]); res = args[6]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
C = mathutils.Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # MML -> Blender
cache = {}
def find(f):
    for d in ("/home/claude/ng/glb2/", "/home/claude/ng/glb/"):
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
S = json.load(open(scene))
for it in S:
    f, x, y, z, az, tilt, roll, s = it[:8]
    M = mathutils.Matrix.Translation((x, y, z)) @ mathutils.Matrix.Rotation(math.radians(az), 4, "Y") @ mathutils.Matrix.Rotation(math.radians(tilt), 4, "X") \
        @ mathutils.Matrix.Rotation(math.radians(roll), 4, "Y") @ (mathutils.Matrix.Diagonal((s[0], s[1], s[2], 1)) if isinstance(s, list) else mathutils.Matrix.Scale(s, 4))
    for src in load(f):
        o = bpy.data.objects.new(src.name + "_i", src.data); sc.collection.objects.link(o)
        o.matrix_world = C @ M @ C.inverted() @ src.matrix_world
        if f in ('ng_sky', 'ng_moon'):
            o.visible_shadow = False
cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 5000
co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co)
to_bl = lambda v: mathutils.Vector((v[0], -v[2], v[1]))
cp = to_bl([float(v) for v in cam.split(",")]); lk = to_bl([float(v) for v in look.split(",")])
co.location = cp; co.rotation_euler = (lk - cp).to_track_quat("-Z", "Y").to_euler(); sc.camera = co
sd = bpy.data.lights.new("moon", "SUN"); sd.energy = float(os.environ.get("SUN", "3")); sd.color = (0.75, 0.8, 1.0)
so = bpy.data.objects.new("moon", sd); sc.collection.objects.link(so); so.rotation_euler = (math.radians(55), 0, math.radians(30))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.03, 0.035, 0.09, 1); bg.inputs[1].default_value = float(os.environ.get("AMB", "1.5"))
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
rx, ry = [int(v) for v in res.split("x")]; sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.view_settings.view_transform = "AgX"
sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("rendered", out)
