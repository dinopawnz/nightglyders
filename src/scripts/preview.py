"""render previews: python preview.py out.png "glb1,glb2:tx,ty,tz:ry:s,..." "cam x,y,z" "look x,y,z" [lens] [samples]
(positions in MML space)"""
import sys; sys.path.insert(0, "/home/claude/ng/scripts")
from nglib import *
import mathutils

out, items, cam, look = sys.argv[1:5]
lens = float(sys.argv[5]) if len(sys.argv) > 5 else 30
samples = int(sys.argv[6]) if len(sys.argv) > 6 else 24
res = sys.argv[7] if len(sys.argv) > 7 else "960x540"
reset()
sc = bpy.context.scene
for it in items.split(";"):
    if not it.strip():
        continue
    parts = it.split(":")
    f = parts[0]
    t = [float(v) for v in parts[1].split(",")] if len(parts) > 1 and parts[1] else [0, 0, 0]
    ry = float(parts[2]) if len(parts) > 2 and parts[2] else 0
    s = float(parts[3]) if len(parts) > 3 and parts[3] else 1
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=(GLB if os.path.exists(GLB + f + ".glb") else "/home/claude/ng/glb2/") + f + ".glb")
    new = [o for o in bpy.data.objects if o not in before and o.parent is None]
    for o in new:
        o.location = mathutils.Vector(to_bl(t))
        o.rotation_mode = "XYZ"; o.rotation_euler[2] += math.radians(ry)
        o.scale = (o.scale[0] * s, o.scale[1] * s, o.scale[2] * s)
cpos = to_bl([float(v) for v in cam.split(",")]); lk = to_bl([float(v) for v in look.split(",")])
cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 3000
co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); co.location = cpos
d = mathutils.Vector(lk - cpos); co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sc.camera = co
# night lighting: a cool moon key, a dim violet sky
sd = bpy.data.lights.new("moon", "SUN"); sd.energy = float(__import__('os').environ.get('SUN','2.2')); sd.color = (0.62, 0.68, 1.0); sd.angle = 0.03
so = bpy.data.objects.new("moon", sd); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(35))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.012, 0.012, 0.035, 1); bg.inputs[1].default_value = 1.0
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
sc.cycles.max_bounces = 3
rx, ry_ = [int(v) for v in res.split("x")]
sc.render.resolution_x, sc.render.resolution_y = rx, ry_
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
sc.view_settings.look = "None"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("rendered", out)
