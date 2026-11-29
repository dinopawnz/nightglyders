import bpy  # noqa
"""Cut arched doorways through a prepped trunk piece (render model + collider).
usage: cut_doors.py -- <name> <out> <y0> <sxz> <sy> <ry> <doors json: [[az, y_floor, width, height, depth], ...]>
Doors are given in world metres; the piece is placed at T(0,y0,0) Ry(ry) S(sxz,sy,sxz)."""
import bpy, bmesh, sys, json, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]
name, out = a[0], a[1]
y0, sxz, sy, ry = map(float, a[2:6])
doors = json.loads(a[6])
import os
P = os.environ.get("CUTDIR", "/home/claude/ng/meshy/prep/")
RAW = os.environ.get("RAW", "")

def world_to_native(p):
    # world (MML, y up) -> native (MML)
    x, y, z = p[0], p[1] - y0, p[2]
    c, s = math.cos(math.radians(-ry)), math.sin(math.radians(-ry))
    x, z = c * x + s * z, -s * x + c * z
    return (x / sxz, y / sy, z / sxz)
def bl(v): return Vector((v[0], -v[2], v[1]))   # MML -> blender

def cutter(az, yf, w, h, d):
    """an arch-shaped cutter (box + half cylinder) in NATIVE blender coords, radial at azimuth az"""
    r_mid = 1000.0  # unused
    me = bpy.data.meshes.new("cut"); ob = bpy.data.objects.new("cut", me); bpy.context.scene.collection.objects.link(ob)
    mt = bpy.data.materials.get("CUTTER") or bpy.data.materials.new("CUTTER"); me.materials.append(mt)
    bm = bmesh.new()
    # profile in the door plane (u = sideways, v = up), arch on top; extruded along the radial direction
    prof = []
    rr = w / 2
    prof += [(-rr, 0), (rr, 0), (rr, h - rr)]
    for i in range(1, 12): t = math.pi * i / 12; prof.append((rr * math.cos(t), h - rr + rr * math.sin(t)))
    prof += [(-rr, h - rr)]
    A = math.radians(az)
    radial = (math.cos(A), 0, math.sin(A)); side = (-math.sin(A), 0, math.cos(A))
    rin, rout = d[0], d[1]
    vs = []
    for R in (rin, rout):
        ring = []
        for u, v in prof:
            p = (radial[0] * R + side[0] * u, yf + v, radial[2] * R + side[2] * u)
            ring.append(bm.verts.new(bl(world_to_native(p))))
        vs.append(ring)
    n = len(prof)
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vs[0][i], vs[0][j], vs[1][j], vs[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return ob

def fix_cut_faces(ob):
    """faces made by the cutter come out black with no texture: give them the bark's average colour and a projected tiling UV"""
    me = ob.data
    ca = me.color_attributes.active_color if me.color_attributes else None
    uvl = me.uv_layers[0] if me.uv_layers else None
    if ca is None: return
    import numpy as np
    n = len(me.loops)
    col = np.zeros(n * 4); ca.data.foreach_get("color", col); col = col.reshape(-1, 4)
    dark = col[:, :3].sum(1) < 0.03
    mean = col[~dark].mean(0) if (~dark).any() else np.array([0.5, 0.45, 0.4, 1])
    # uv scale (uv units per native metre) from good edges
    sc = 1.0
    if uvl is not None:
        uv = np.zeros(n * 2); uvl.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
        vi = np.zeros(n, int); me.loops.foreach_get("vertex_index", vi)
        co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        r = []
        for poly in me.polygons[:20000]:
            ls = list(poly.loop_indices)
            if dark[ls[0]]: continue
            a, b = ls[0], ls[1]
            dp = np.linalg.norm(co[vi[a]] - co[vi[b]]); du = np.linalg.norm(uv[a] - uv[b])
            if dp > 1e-5: r.append(du / dp)
        sc = float(np.median(r)) if r else 1.0
        for poly in me.polygons:
            ls = list(poly.loop_indices)
            if not dark[ls].all(): continue
            nrm = poly.normal; ax = int(np.argmax(np.abs(nrm)))
            k = [i for i in range(3) if i != ax]
            for l in ls:
                p_ = co[vi[l]]; uv[l] = (p_[k[0]] * sc, p_[k[1]] * sc)
        uvl.data.foreach_set("uv", uv.ravel())
    if len(me.uv_layers) > 1:
        al = me.uv_layers[1]; au = np.zeros(n * 2); al.data.foreach_get("uv", au); au = au.reshape(-1, 2)
        br = col[:, :3].sum(1); br[dark] = 9; au[dark] = au[int(np.argmin(br))]
        al.data.foreach_set("uv", au.ravel())
    col[dark] = mean
    ca.data.foreach_set("color", col.ravel())
    print("fixed cut faces:", int(dark.sum()), "corners, uv scale", round(sc, 3))

def native_to_world(v):
    # blender native -> MML native -> world
    x, y, z = v[0], v[2], -v[1]
    x, y, z = x * sxz, y * sy + y0, z * sxz
    c, s = math.cos(math.radians(-ry)), math.sin(math.radians(-ry))      # the inverse of world_to_native's turn
    return (c * x - s * z, y, s * x + c * z)
def drop_cutter_caps(ob):
    """an open (not watertight) model can keep the cutter's flat END faces as stray walls (e.g. an arch-shaped wall out in
    front of a doorway): remove any face lying flat on a cutter's inner or outer end plane"""
    bm = bmesh.new(); bm.from_mesh(ob.data); kill = []
    for f in bm.faces:
        W = [native_to_world(v.co) for v in f.verts]
        for az, yf, w, h, d in doors:
            A = math.radians(az); rad = (math.cos(A), math.sin(A)); side = (-math.sin(A), math.cos(A))
            al = [p[0] * rad[0] + p[2] * rad[1] for p in W]; sd = [p[0] * side[0] + p[2] * side[1] for p in W]
            if max(abs(s) for s in sd) > w / 2 + 0.2 or min(p[1] for p in W) < yf - 0.2 or max(p[1] for p in W) > yf + h + 0.2: continue
            if any(max(abs(a - R) for a in al) < 0.08 for R in (d[0], d[1])): kill.append(f); break
    bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(ob.data); bm.free()
    print("removed stray cutter-end faces:", len(kill))

for suffix in os.environ.get("SUFFIXES", ",_col").split(","):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=P + name + (suffix or RAW) + ".glb")
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    # the untouched model, to tell real cut faces (inside the wood) from stray cutter faces (out in the air)
    from mathutils.bvhtree import BVHTree
    _bm0 = bmesh.new(); _bm0.from_mesh(ob.data); BVH0 = BVHTree.FromBMesh(_bm0); _bm0.free()
    for d in doors:
        az, yf, w, h, dr = d
        c = cutter(az, yf, w, h, dr)
        m = ob.modifiers.new("b", "BOOLEAN"); m.object = c; m.operation = "DIFFERENCE"; m.solver = "EXACT"
        try: m.material_mode = "TRANSFER"
        except Exception: pass
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="b")
        bpy.data.objects.remove(c)
    drop_cutter_caps(ob)
    # faces that came from the cutter: keep only those that lie inside the original wood (real cut faces)
    ci = next((i for i, mt in enumerate(ob.data.materials) if mt and mt.name.startswith("CUTTER")), None)
    if ci is not None:
        bm = bmesh.new(); bm.from_mesh(ob.data); kill = []; kept = 0
        cl = bm.loops.layers.float_color.active or bm.loops.layers.color.active
        for f in bm.faces:
            if f.material_index != ci: continue
            p = f.calc_center_median(); loc, nrm, idx, dist = BVH0.find_nearest(p)
            inside = loc is not None and (p - loc).dot(nrm) < 0
            if not inside: kill.append(f)
            else:
                f.material_index = 0; kept += 1
                if cl is not None:
                    for l in f.loops: l[cl] = (0.0, 0.0, 0.0, 1.0)     # marked: fix_cut_faces gives it bark colour + texture
        bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(ob.data); bm.free()
        ob.data.materials.pop(index=ci)
        print("cutter faces: kept %d inside the wood, removed %d stray" % (kept, len(kill)))
    if not suffix: fix_cut_faces(ob)
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    kw = dict(export_materials="NONE", export_normals=False) if suffix else dict(export_image_format="AUTO", export_vertex_color="ACTIVE")
    bpy.ops.export_scene.gltf(filepath=P + out + (suffix or RAW) + ".glb", export_format="GLB", use_selection=True, export_yup=True, export_apply=True, **kw)
    print("CUT", out + suffix, len(ob.data.polygons))
