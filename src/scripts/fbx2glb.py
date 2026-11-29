"""convert a deed FBX into a clean GLB: textures downsized to JPG, materials matched by name, optional parts dropped,
centred on its base, scaled to metres. usage: fbx2glb.py <fbx> <out_name> <texdir> [drop=Glass,...] [maxtex=1024] [height=m]"""
import bpy, sys, os, glob, re, mathutils
from PIL import Image
args = sys.argv[sys.argv.index("--") + 1:]
fbx, out, texdir = args[:3]
opts = dict(a.split("=", 1) for a in args[3:])
drop = [d.lower() for d in opts.get("drop", "").split(",") if d]
maxtex = int(opts.get("maxtex", 1024))
TMP = "/home/claude/ng/texcache/"; os.makedirs(TMP, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
texs = [f for f in glob.glob(os.path.join(texdir, "**", "*"), recursive=True) if f.lower().endswith((".tga", ".png", ".jpg"))]


def small(path, normal=False, keep_alpha=False):
    key = os.path.basename(path).rsplit(".", 1)[0] + f"_{maxtex}" + (".png" if keep_alpha else ".jpg")
    dst = TMP + key
    if not os.path.exists(dst):
        im = Image.open(path)
        if max(im.size) > maxtex:
            im = im.resize((maxtex, maxtex * im.size[1] // im.size[0]), Image.LANCZOS)
        if keep_alpha and im.mode == "RGBA":
            im.save(dst, optimize=True)
        else:
            im.convert("RGB").save(dst, quality=88)
    return dst


def find(matname, kind):
    """kind: D (colour), N (normal), E (emissive). Match by shared words in the material + texture names."""
    m = matname.lower().replace("mi_", "").replace("m_", "")
    leaf = "leaf" in m
    best, score = None, -1
    for t in texs:
        b = os.path.basename(t).lower()
        stem = b.rsplit(".", 1)[0]
        suf = stem.split("_")[-1]
        if kind == "D" and suf not in ("d", "bc", "basecolor", "albedo", "diffuse"): continue
        if kind == "N" and suf not in ("n", "normal", "nrm"): continue
        if kind == "E" and suf not in ("e", "emissive", "emission"): continue
        if ("leaf" in b) != leaf: continue
        toks = [x for x in re.split(r"[_\s]+", m) if len(x) > 1]
        sc = sum(1 for x in toks if x in b)
        if sc > score: best, score = t, sc
    return best


for o in list(bpy.data.objects):
    if o.type != "MESH":
        continue
    me = o.data
    # drop unwanted material parts (e.g. the glass dome)
    if drop:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        def _bad(nm):
            nm = nm.lower()
            return any((d[1:] == nm) if d.startswith("=") else (d in nm) for d in drop)
        kill = [f for f in bm.faces if f.material_index < len(me.materials) and me.materials[f.material_index] and _bad(me.materials[f.material_index].name)]
        bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(me); bm.free()
    for i, mt in enumerate(me.materials):
        if mt is None: continue
        mt.use_nodes = True; nt = mt.node_tree
        for n in list(nt.nodes):
            if n.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED"): nt.nodes.remove(n)
        p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Roughness"].default_value = 0.75; p.inputs["Metallic"].default_value = 0.0
        d, nrm, e = find(mt.name, "D"), find(mt.name, "N"), find(mt.name, "E")
        print("MAT", mt.name, "->", d and os.path.basename(d), nrm and os.path.basename(nrm), e and os.path.basename(e))
        if d:
            im_ = Image.open(d); alpha = im_.mode == "RGBA" and "glass" not in mt.name.lower() and opts.get("alpha", "0") == "1"
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(small(d, keep_alpha=alpha))
            nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
            if alpha:
                nt.links.new(t.outputs["Alpha"], p.inputs["Alpha"]); mt.surface_render_method = "DITHERED"
        if nrm:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(small(nrm)); t.image.colorspace_settings.name = "Non-Color"
            nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
        if e:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(small(e))
            nt.links.new(t.outputs["Color"], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = float(opts.get("emis", 1.0))
        mt.use_backface_culling = False
# apply transforms, put the base centre on the origin, optional uniform scale to a target height
bpy.ops.object.select_all(action="SELECT")
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mn = mathutils.Vector((1e9,) * 3); mx = mathutils.Vector((-1e9,) * 3)
for o in meshes:
    for v in o.data.vertices:
        mn = mathutils.Vector(map(min, mn, v.co)); mx = mathutils.Vector(map(max, mx, v.co))
off = mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
s = float(opts["height"]) / (mx.z - mn.z) if "height" in opts else 1.0
for o in meshes:
    for v in o.data.vertices: v.co = (v.co - off) * s
    o.data.update()
dims = (mx - mn) * s
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
for o in [o for o in bpy.data.objects if o.type != "MESH"]: bpy.data.objects.remove(o)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=f"/home/claude/ng/glb2/{out}.glb", export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_image_format="AUTO")
print(f"OUT {out}: {tris} tris, size x{dims.x:.1f} y(depth){dims.y:.1f} h{dims.z:.1f}, {os.path.getsize(f'/home/claude/ng/glb2/{out}.glb')/1e6:.2f} MB")
