"""Prepare a Meshy model for the build (v3 look): smooth, more detail kept, no stretched textures.
usage: prep2.py -- <src> <out> <tris> <pivot> <coltris> <mode> [args...]
  mode atlas <texsize>                    keep Meshy's own textures (small pieces), full resolution
  mode tile <tex> <proj> <sx> <sy> <sz> <tile_m> <atlas_emis_size> [lit]
       big pieces: the colour comes from Meshy (vertex colours, low detail) x a sharp tiling texture at real size;
       Meshy's painted glow stays on a second UV set. proj: cylY | cylX | tri
pivot: base | top | center | +x | -x | +z | -z | keep
out: meshy/v3/<out>.glb (+ <out>_lit.glb, <out>_col.glb)"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, TRIS, PIVOT, COLTRIS, MODE = a[0], a[1], int(a[2]), a[3], int(a[4]), a[5]
V3 = "/home/claude/ng/meshy/v3/"; os.makedirs(V3, exist_ok=True)
TILES = "/home/claude/ng/meshy/tiles/"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects: o.select_set(o in meshes)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data

def yup(v): return np.array([v[0], v[2], -v[1]])
V = np.array([yup(v.co) for v in me.vertices])
mn, mx = V.min(0), V.max(0); c = (mn + mx) / 2
if PIVOT == "keep": p = np.zeros(3)
elif PIVOT == "base": p = np.array([c[0], mn[1], c[2]])
elif PIVOT == "top": p = np.array([c[0], mx[1], c[2]])
elif PIVOT == "center": p = c
else:
    ax = {"x": 0, "z": 2}[PIVOT[1]]; end = mx[ax] if PIVOT[0] == "+" else mn[ax]
    s = V[np.abs(V[:, ax] - end) < (mx[ax] - mn[ax]) * 0.04]; p = s.mean(0); p[ax] = end
off = Vector((-p[0], p[2], -p[1]))
for v in me.vertices: v.co += off

# ---- decimate, then SMOOTH shading (the old build was flat shaded = shards)
n0 = len(me.polygons)
if TRIS and n0 > TRIS:
    m = ob.modifiers.new("dec", "DECIMATE"); m.ratio = TRIS / n0; m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
if me.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
for f in me.polygons: f.use_smooth = True
try:
    bpy.ops.object.shade_auto_smooth(angle=math.radians(62))
except Exception:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(62))
bpy.ops.object.modifier_apply(modifier=ob.modifiers[-1].name) if ob.modifiers else None

mat = me.materials[0]
nt = mat.node_tree
def find_img(sock_name):
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    s = bsdf.inputs[sock_name]
    if not s.links: return None
    n = s.links[0].from_node
    while n.type != "TEX_IMAGE":
        ins = [i for i in n.inputs if i.links]
        if not ins: return None
        n = ins[0].links[0].from_node
    return n.image
base_img = find_img("Base Color")

info = {"name": OUT, "tris_in": n0, "tris": len(me.polygons)}

def export(path, materials=True):
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    kw = dict(export_image_format="AUTO", export_vertex_color="ACTIVE") if materials else dict(export_materials="NONE", export_normals=False)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True, **kw)

if MODE == "atlas":
    export(V3 + OUT + "_raw.glb")
else:
    TEX, PROJ = a[6], a[7]
    SX, SY, SZ, TILE = float(a[8]), float(a[9]), float(a[10]), float(a[11])
    # ---- per-corner world-scale positions / normals (MML space, metres for a typical instance)
    S = np.array([SX, SY, SZ])
    me.uv_layers.active.name = "atlas"
    me.uv_layers.new(name="tile")
    uv_atlas = me.uv_layers["atlas"]; tile_uv = me.uv_layers["tile"]
    # vertex colour = Meshy's colour, softened (low detail), divided by the tile's mean so tile x colour ~= Meshy
    bw, bh = base_img.size
    px = np.array(base_img.pixels[:], dtype=np.float32).reshape(bh, bw, 4)[..., :3]
    # blur the atlas a little (box blur in numpy) so the vertex colours are calm
    k = max(2, bw // 256)
    cs = np.cumsum(np.cumsum(np.pad(px, ((1, 0), (1, 0), (0, 0))), 0), 1)
    def blur_at(x, y):
        x0, x1 = max(0, x - k), min(bw, x + k + 1); y0, y1 = max(0, y - k), min(bh, y + k + 1)
        s = cs[y1, x1] - cs[y0, x1] - cs[y1, x0] + cs[y0, x0]
        return s / ((x1 - x0) * (y1 - y0))
    tmean = np.array(json.load(open(TILES + TEX + ".json"))["mean"])
    me.color_attributes.new(name="col", type="FLOAT_COLOR", domain="CORNER")
    col = me.color_attributes["col"]; me.color_attributes.active_color = col
    uv_atlas = me.uv_layers["atlas"]; tile_uv = me.uv_layers["tile"]
    P = np.array([yup(v.co) for v in me.vertices]) * S
    if PROJ == "cylY":
        th = np.arctan2(P[:, 2], P[:, 0]); r = np.hypot(P[:, 0], P[:, 2])
    elif PROJ == "cylX":
        th = np.arctan2(P[:, 2], P[:, 1]); r = np.hypot(P[:, 1], P[:, 2])
    for poly in me.polygons:
        nrm = yup(poly.normal) / S; nrm /= (np.linalg.norm(nrm) + 1e-9)
        dom = int(np.argmax(np.abs(nrm)))
        idx = [me.loops[li].vertex_index for li in poly.loop_indices]
        if PROJ in ("cylY", "cylX"):
            t = th[idx].copy()
            if t.max() - t.min() > math.pi: t[t < 0] += 2 * math.pi
            if PROJ == "cylY":
                if abs(nrm[1]) > 0.8: uvs = [(P[i, 0] / TILE, P[i, 2] / TILE) for i in idx]
                else: uvs = [(t[j] * r[i] / TILE, P[i, 1] / TILE) for j, i in enumerate(idx)]
            else:
                if abs(nrm[0]) > 0.85: uvs = [(P[i, 2] / TILE, P[i, 1] / TILE) for i in idx]
                else: uvs = [(t[j] * r[i] / TILE, P[i, 0] / TILE) for j, i in enumerate(idx)]
        else:
            if dom == 1: uvs = [(P[i, 0] / TILE, P[i, 2] / TILE) for i in idx]
            elif dom == 0: uvs = [(P[i, 2] / TILE, P[i, 1] / TILE) for i in idx]
            else: uvs = [(P[i, 0] / TILE, P[i, 1] / TILE) for i in idx]
        for j, li in enumerate(poly.loop_indices):
            tile_uv.data[li].uv = uvs[j]
            u, v = uv_atlas.data[li].uv
            x = min(bw - 1, max(0, int((u % 1.0) * bw))); y = min(bh - 1, max(0, int((v % 1.0) * bh)))
            c3 = np.clip(blur_at(x, y) / tmean, 0, 1)
            col.data[li].color = (float(c3[0]), float(c3[1]), float(c3[2]), 1.0)
    # ---- material: tile colour (UV tile) x vertex colour, tile normal (UV tile), Meshy glow (UV atlas, added later)
    for n in list(nt.nodes):
        if n.type not in ("OUTPUT_MATERIAL",): nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs[0], out.inputs[0])
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "tile"
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(TILES + TEX + "_c.jpg"); nt.links.new(uvn.outputs[0], ti.inputs[0])
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    nt.links.new(ti.outputs[0], mix.inputs[6]); nt.links.new(vc.outputs[0], mix.inputs[7]); nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    ni = nt.nodes.new("ShaderNodeTexImage"); ni.image = bpy.data.images.load(TILES + TEX + "_n.jpg"); ni.image.colorspace_settings.name = "Non-Color"
    nt.links.new(uvn.outputs[0], ni.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "tile"; nt.links.new(ni.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.82; bsdf.inputs["Metallic"].default_value = 0.0
    # placeholder emission on the atlas UV (the real glow map is written in by finish3.py)
    uva = nt.nodes.new("ShaderNodeUVMap"); uva.uv_map = "atlas"
    ei = nt.nodes.new("ShaderNodeTexImage"); ei.image = base_img; nt.links.new(uva.outputs[0], ei.inputs[0])
    nt.links.new(ei.outputs[0], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = 1.0
    # put the tile UVs FIRST (TEXCOORD_0) so the colour + bark detail work even on viewers that ignore texCoord;
    # Meshy's atlas (only the glow uses it) goes second
    n_l = len(me.loops)
    at = np.zeros(n_l * 2, dtype=np.float32); me.uv_layers["atlas"].data.foreach_get("uv", at)
    me.uv_layers.remove(me.uv_layers["atlas"])
    me.uv_layers.new(name="atlas"); me.uv_layers["atlas"].data.foreach_set("uv", at)
    me.uv_layers.active = me.uv_layers["tile"]
    for n in nt.nodes:
        if n.type == "UVMAP" and n.uv_map == "atlas": n.uv_map = "atlas"
    export(V3 + OUT + "_raw.glb")
    info["tex"] = TEX
V = np.array([yup(v.co) for v in me.vertices])
info["min"] = V.min(0).round(4).tolist(); info["max"] = V.max(0).round(4).tolist()
if COLTRIS:
    m = ob.modifiers.new("dec2", "DECIMATE"); m.ratio = min(1.0, COLTRIS / len(me.polygons)); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec2")
    me.materials.clear()
    export(V3 + OUT + "_col.glb", materials=False)
json.dump(info, open(V3 + OUT + ".json", "w"))
print("PREP2", json.dumps(info))
