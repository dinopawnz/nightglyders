"""v11b TREEHOUSE PROPS - modelled in Blender (bmesh + bevel / subdivision modifiers, turned parts on a lathe, carved outlines,
draped cloth), converted to our GLB writer (own_lib) with world-scale UVs that follow the wood grain and smooth-by-angle normals.
Each prop is its own small file and is placed many times by the page (instances):
  own_th_bed, own_th_table, own_th_bench, own_th_shelf, own_th_fireplace, own_th_pot, own_th_flowerbox, own_th_rug,
  own_th_barrel, own_th_cushion
Local frame of every prop: x = along it, y = up (0 = the floor it stands on), +z = its front (toward the room).
usage: bvenv/bin/python own_props.py   (writes meshy/v3/own_th_*.glb + own_props.json with each prop's footprint for solids)"""
import bpy, bmesh, sys, math, json
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_poly import *
rng = np.random.default_rng(1207)
MATS.update({
    "linen": dict(base="own_siding_c", emis="own_siding_c", tint=(1.6, 1.5, 1.35), glow=(1.0, 0.95, 0.85), strength=0.45, rough=0.95),
    "quilt": dict(base="own_quilt_c", emis="own_quilt_c", tint=(1, 1, 1), glow=(0.9, 0.85, 0.8), strength=0.4, rough=0.95),
    "book": dict(base="own_book_c", emis="own_book_c", tint=(1, 1, 1), glow=(0.85, 0.8, 0.75), strength=0.35, rough=0.8),
    "pages": dict(base="own_plaster_c", emis="own_plaster_c", tint=(1.05, 1.0, 0.88), glow=(0.9, 0.85, 0.7), strength=0.35, rough=0.95),
    "leaf2": dict(base="own_leaf_c", emis="own_leaf_c", tint=(1, 1, 1), glow=(0.7, 0.95, 0.6), strength=0.45, rough=0.7, double=True),
    "terra": dict(base="own_terra_c", emis="own_terra_c", tint=(1, 1, 1), glow=(0.9, 0.6, 0.45), strength=0.3, rough=0.9),
    "soil": dict(base="own_rock_c", tint=(0.35, 0.25, 0.2), rough=1.0),
    "iron": dict(base="own_rock_c", tint=(0.22, 0.2, 0.22), rough=0.45),
    "mortar": dict(base="own_rock_c", tint=(0.32, 0.27, 0.25), rough=1.0),
    "soot": dict(base="own_sunwood_c", tint=(0.1, 0.07, 0.05), rough=1.0),
    "ember": dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1.0, 0.45, 0.12), strength=3.2, rough=0.6),
    "fire": dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1.0, 0.55, 0.2), strength=3.0, rough=0.5, double=True),
    "rugm": dict(base="own_rug_c", emis="own_rug_c", tint=(1, 1, 1), glow=(0.9, 0.8, 0.7), strength=0.45, rough=0.95),
    "fringe": dict(base="own_plaster_c", emis="own_plaster_c", tint=(1.1, 1.0, 0.85), glow=(0.9, 0.85, 0.7), strength=0.35, rough=1.0, double=True),
    "stoneb": dict(base="own_stonew_c", normal="own_stone_n", emis="own_stonew_c", tint=(1.0, 1.0, 1.0), glow=(0.8, 0.7, 0.6), strength=0.3, rough=0.9),
    "logb": dict(base="own_sunbark_c", normal="own_bark_n", emis="own_sunbark_c", tint=(0.8, 0.75, 0.7), glow=(0.6, 0.4, 0.25), strength=0.25, rough=0.9),
    "glow_pink": dict(base="own_glow_violet", emis="own_glow_violet", tint=(1, 0.7, 0.85), glow=(1.0, 0.6, 0.8), strength=2.0, rough=0.4),
    "jar": dict(base="own_glow_cyan", emis="own_glow_cyan", tint=(0.6, 0.9, 1.0), glow=(0.5, 0.9, 1.0), strength=0.9, rough=0.2),
})

# ================================================================== modelling helpers
PARTS = []
def reset():
    PARTS.clear(); bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(name, bm, mat, grain=(1, 0, 0), tile=1.0, bevel=0.0, segs=2, subsurf=0, loc=(0, 0, 0), rot=(0, 0, 0), smooth=35.0, uv="box"):
    cen = Vector((0, 0, 0))
    if any(abs(r) > 1e-9 for r in rot):                # rotate a part about its own middle
        cen = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / max(1, len(bm.verts))
        for v in bm.verts: v.co -= cen
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if bevel:
        m = ob.modifiers.new("bv", "BEVEL"); m.width = bevel; m.segments = segs; m.limit_method = "ANGLE"; m.angle_limit = math.radians(30)
    if subsurf:
        s = ob.modifiers.new("ss", "SUBSURF"); s.levels = subsurf; s.render_levels = subsurf
    # (x, y-up, z-front) in our frame -> Blender (x, -z, y)
    ob.location = cen + Vector((loc[0], -loc[2], loc[1]))
    ob.rotation_euler = (math.radians(rot[0]), -math.radians(rot[2]), math.radians(rot[1]))
    ob["mat"] = mat; ob["grain"] = list(grain); ob["tile"] = tile; ob["smooth"] = smooth; ob["uv"] = uv
    PARTS.append(ob); return ob
def V3(x, y, z): return (x, -z, y)                    # our frame -> Blender
def box(sx, sy, sz, c=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector(V3(v.co.x * sx + c[0], v.co.z * sy + c[1], -v.co.y * sz + c[2]))
    return bm
def lathe(prof, segs=16, c=(0, 0, 0), sx=1.0, sz=1.0):
    """surface of revolution round y from [(r, y)]; r = 0 at an end closes it"""
    bm = bmesh.new(); rings = []
    for r, y in prof:
        if r <= 1e-6: rings.append([bm.verts.new(V3(c[0], c[1] + y, c[2]))]); continue
        rings.append([bm.verts.new(V3(c[0] + r * sx * math.cos(2 * math.pi * k / segs), c[1] + y, c[2] + r * sz * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    for A, B in zip(rings[:-1], rings[1:]):
        if len(A) == 1 and len(B) == 1: continue
        if len(A) == 1:
            for k in range(segs): bm.faces.new([A[0], B[(k + 1) % segs], B[k]])
        elif len(B) == 1:
            for k in range(segs): bm.faces.new([A[k], A[(k + 1) % segs], B[0]])
        else:
            for k in range(segs): bm.faces.new([A[k], A[(k + 1) % segs], B[(k + 1) % segs], B[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
def slab_xy(pts, z0, z1):
    """a flat outline in the x-y plane (our frame) extruded from z0 to z1 (closed)"""
    bm = bmesh.new(); vs = [bm.verts.new(V3(x, y, z0)) for x, y in pts]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=Vector(V3(0, 0, z1 - z0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def slab_zy(pts, x0, x1):
    """outline in the z-y plane (side view) extruded along x"""
    bm = bmesh.new(); vs = [bm.verts.new(V3(x0, y, z)) for z, y in pts]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=Vector(V3(x1 - x0, 0, 0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def tube(path, r, segs=8, cap=True):
    bm = bmesh.new(); path = [np.array(p, float) for p in path]; rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]); t /= np.linalg.norm(t) + 1e-9
        a = np.array([0, 1.0, 0]) if abs(t[1]) < 0.9 else np.array([1.0, 0, 0])
        s1 = np.cross(t, a); s1 /= np.linalg.norm(s1); s2 = np.cross(t, s1)
        rr = r(i / (len(path) - 1)) if callable(r) else r
        rings.append([bm.verts.new(V3(*(p + (s1 * math.cos(2 * math.pi * k / segs) + s2 * math.sin(2 * math.pi * k / segs)) * rr))) for k in range(segs)])
    for A, B in zip(rings[:-1], rings[1:]):
        for k in range(segs): bm.faces.new([A[k], A[(k + 1) % segs], B[(k + 1) % segs], B[k]])
    if cap: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def turned(h, r0, prof=None, segs=12, c=(0, 0, 0)):
    """a turned post / leg (h tall, r0 base radius) with beads, a waist and a ball finial"""
    p = prof or [(0.0, 0.0), (r0, 0.0), (r0, 0.04), (r0 * 0.8, 0.07), (r0 * 0.8, h * 0.3), (r0 * 1.05, h * 0.33), (r0 * 0.75, h * 0.37),
                 (r0 * 0.6, h * 0.55), (r0 * 0.75, h * 0.74), (r0 * 1.0, h * 0.8), (r0 * 0.8, h * 0.84), (r0 * 0.8, h * 0.94), (r0 * 0.95, h * 0.95),
                 (r0 * 0.9, h * 0.985), (0.0, h)]
    return lathe(p, segs, c)

# ================================================================== to our GLB (per-loop normals with a smoothing angle, grain-aligned box UVs)
def export(name, extra_meta=None):
    dg = bpy.context.evaluated_depsgraph_get(); g = Geo()
    for ob in PARTS:
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        M = ev.matrix_world; R = M.to_3x3()
        grain = np.array(ob["grain"], float); grain /= np.linalg.norm(grain); tile = float(ob["tile"]); cs = math.cos(math.radians(float(ob["smooth"])))
        Vs, Ns, UVs, Fs = [], [], [], []
        for tri in me.loop_triangles:
            pn = tri.normal
            for li, vi in zip(tri.loops, tri.vertices):
                co = me.vertices[vi].co; vn = me.vertices[vi].normal
                n = vn if vn.dot(pn) > cs else pn
                w = M @ co; nw = (R @ n).normalized()
                P = np.array([w.x, w.z, -w.y]); N = np.array([nw.x, nw.z, -nw.y])
                lp = np.array([co.x, co.z, -co.y]); ln = np.array([pn.x, pn.z, -pn.y])
                if ob["uv"] == "cyl":
                    u_ = math.atan2(lp[2], lp[0]) / (2 * math.pi) * 4; v_ = lp[1] / tile
                else:
                    if abs(np.dot(ln, grain)) > 0.7:                 # end grain: the two other axes
                        ax = [a for a in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])) if abs(np.dot(a, grain)) < 0.5]
                        u_, v_ = np.dot(lp, ax[0]) / tile, np.dot(lp, ax[1]) / tile
                    else:
                        other = np.cross(ln, grain); other /= np.linalg.norm(other) + 1e-9
                        u_, v_ = np.dot(lp, grain) / tile, np.dot(lp, other) / tile
                Vs.append(P); Ns.append(N); UVs.append([u_, v_])
            Fs.append([len(Vs) - 3, len(Vs) - 2, len(Vs) - 1])
        if Fs:
            V = np.array(Vs); F = np.array(Fs)
            nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); avg = np.array(Ns)[F].mean(1)
            flip = np.einsum("ij,ij->i", nf, avg) < 0; F[flip] = F[flip][:, ::-1]
            g.add(ob["mat"], V, np.array(Ns), np.array(UVs), F)
        ev.to_mesh_clear()
    write_visual(name, g)
    print("%-20s %6d tris" % (name, g.count()))
    return g.count()

# ================================================================== the props
META = {}
def bed():
    reset(); L, W = 2.2, 1.2
    for sx in (-1, 1):
        for sz in (-1, 1):
            h = 1.3 if sx < 0 else 0.92
            obj("post", turned(h, 0.065), "sunwood", (0, 1, 0), 0.6, loc=(sx * L / 2, 0, sz * W / 2))
    for sz in (-1, 1): obj("rail", box(L - 0.08, 0.16, 0.06, (0, 0.34, sz * (W / 2 - 0.01))), "sunwood", (1, 0, 0), 1.0, bevel=0.015)
    for sx in (-1, 1): obj("erail", box(0.06, 0.16, W - 0.08, (sx * (L / 2 - 0.01), 0.34, 0)), "sunwood", (0, 0, 1), 1.0, bevel=0.015)
    # carved headboard: an arched panel with an inset, and a lower footboard
    arch = [(-W / 2 + 0.06, 0.45)] + [(-W / 2 + 0.06 + (W - 0.12) * f, 1.0 + 0.2 * math.sin(math.pi * f)) for f in np.linspace(0, 1, 15)] + [(W / 2 - 0.06, 0.45)]
    obj("head", slab_zy(arch, -L / 2 - 0.03, -L / 2 + 0.03), "sunwood", (0, 0, 1), 1.0, bevel=0.012, segs=2)
    ins = [(z * 0.8, 0.55 + (y - 0.45) * 0.78) for z, y in arch]
    obj("headin", slab_zy(ins, -L / 2 + 0.03, -L / 2 + 0.045), "sunwood_dk", (0, 0, 1), 1.0)
    obj("foot", slab_zy([(-W / 2 + 0.06, 0.42), (-W / 2 + 0.06, 0.76), (0, 0.82), (W / 2 - 0.06, 0.76), (W / 2 - 0.06, 0.42)], L / 2 - 0.03, L / 2 + 0.03), "sunwood", (0, 0, 1), 1.0, bevel=0.012)
    obj("mattress", box(L - 0.14, 0.2, W - 0.12, (0, 0.52, 0)), "linen", (1, 0, 0), 1.0, bevel=0.06, segs=3)
    # the quilt: draped over the mattress's sides and foot, a few soft wrinkles, turned back at the top
    nx, nz = 34, 20; x0, x1 = -0.45, L / 2 + 0.02; zz = 0.78
    bm = bmesh.new(); vs = []
    for i in range(nx + 1):
        row = []
        for j in range(nz + 1):
            x = x0 + (x1 - x0) * i / nx; z = -zz + 2 * zz * j / nz
            top = 0.635; e = max(0.0, abs(z) - (W - 0.12) / 2)
            y = top - (e * 0.15 if e < 0.02 else 0.003 + (e - 0.02) * 4.5)
            ef = max(0.0, x - (L / 2 - 0.08)); y -= ef * 5.0
            y = max(y, 0.38) + 0.006 * math.sin(x * 9 + z * 5) + 0.004 * math.sin(z * 17)
            xx = x + (0.03 if ef > 0 else 0.0)
            row.append(bm.verts.new(V3(min(xx, L / 2 + 0.05), y, z * (1 - 0.06 * max(0, e) / 0.2))))
        vs.append(row)
    for i in range(nx):
        for j in range(nz): bm.faces.new([vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    q = obj("quilt", bm, "quilt", (1, 0, 0), 1.2, smooth=60)
    s = q.modifiers.new("so", "SOLIDIFY"); s.thickness = 0.025; s.offset = -1
    obj("fold", tube([(x0 + 0.02, 0.64, -0.6), (x0 + 0.02, 0.65, 0), (x0 + 0.02, 0.64, 0.6)], 0.04, 10), "linen", (0, 0, 1), 1.0, smooth=70)
    for sz in (-0.27, 0.27):
        obj("pillow", box(0.36, 0.12, 0.48, (-L / 2 + 0.33, 0.68, sz)), "linen", (1, 0, 0), 1.0, subsurf=2, smooth=80)
    META["bed"] = dict(size=[L + 0.1, 0.7, W + 0.1])
    return export("own_th_bed")

def table():
    reset(); L, W, H = 1.8, 0.86, 0.78
    for k in range(4):
        z = -W / 2 + W / 4 * (k + 0.5)
        obj("board", box(L, 0.055, W / 4 - 0.006, (0, H - 0.0275, z)), "sunwood", (1, 0, 0), 1.2, bevel=0.008)
    for sx in (-1, 1):
        for sz in (-1, 1): obj("leg", turned(H - 0.1, 0.05, segs=10, c=(sx * (L / 2 - 0.12), 0, sz * (W / 2 - 0.1))), "sunwood", (0, 1, 0), 0.6)
    for sz in (-1, 1): obj("apron", box(L - 0.3, 0.1, 0.03, (0, H - 0.11, sz * (W / 2 - 0.1))), "sunwood_dk", (1, 0, 0), 1.0, bevel=0.008)
    for sx in (-1, 1): obj("apron", box(0.03, 0.1, W - 0.25, (sx * (L / 2 - 0.12), H - 0.11, 0)), "sunwood_dk", (0, 0, 1), 1.0, bevel=0.008)
    obj("stretch", box(L - 0.3, 0.05, 0.05, (0, 0.18, 0)), "sunwood", (1, 0, 0), 1.0, bevel=0.01)
    for sx in (-1, 1): obj("stretch", box(0.05, 0.05, W - 0.25, (sx * (L / 2 - 0.12), 0.18, 0)), "sunwood", (0, 0, 1), 1.0, bevel=0.01)
    # on the table: a bowl of fruit, two mugs, a candle in a holder
    obj("bowl", lathe([(0, H), (0.06, H), (0.14, H + 0.03), (0.17, H + 0.08), (0.16, H + 0.085), (0.13, H + 0.035), (0, H + 0.03)], 20, (0.15, 0, 0.05)), "sunwood_dk", (0, 1, 0), 0.4)
    for k in range(5):
        a = k * 1.3; obj("fruit", lathe([(0, -0.04), (0.035, -0.03), (0.045, 0), (0.035, 0.03), (0, 0.04)], 10, (0.15 + 0.07 * math.cos(a), H + 0.09 + 0.02 * (k == 4), 0.05 + 0.07 * math.sin(a))), ["glow_pink", "terra", "leaf2"][k % 3], (0, 1, 0), 0.2, smooth=80)
    for x in (-0.45, 0.55):
        obj("mug", lathe([(0, H), (0.045, H), (0.05, H + 0.1), (0.043, H + 0.1), (0.04, H + 0.012), (0, H + 0.012)], 14, (x, 0, 0.15)), "terra", (0, 1, 0), 0.3)
        obj("handle", tube([(x + 0.05, H + 0.075, 0.15), (x + 0.085, H + 0.07, 0.15), (x + 0.09, H + 0.04, 0.15), (x + 0.05, H + 0.025, 0.15)], 0.009, 6), "terra", (0, 1, 0), 0.3)
    obj("holder", lathe([(0, H), (0.07, H), (0.07, H + 0.012), (0.02, H + 0.02), (0.018, H + 0.07), (0.035, H + 0.08), (0.035, H + 0.09), (0, H + 0.09)], 14, (-0.2, 0, -0.18)), "iron", (0, 1, 0), 0.3)
    obj("candle", lathe([(0, H + 0.09), (0.022, H + 0.09), (0.022, H + 0.25), (0.016, H + 0.255), (0, H + 0.255)], 10, (-0.2, 0, -0.18)), "linen", (0, 1, 0), 0.3)
    obj("flame", lathe([(0, H + 0.26), (0.012, H + 0.275), (0.008, H + 0.3), (0, H + 0.32)], 8, (-0.2, 0, -0.18)), "fire", (0, 1, 0), 0.3)
    META["table"] = dict(size=[L, H, W])
    return export("own_th_table")

def bench():
    reset(); L = 1.6
    obj("seat", box(L, 0.06, 0.36, (0, 0.45, 0)), "sunwood", (1, 0, 0), 1.2, bevel=0.012)
    leg = [(-0.16, 0.0), (-0.06, 0.0)] + [(0.06 * math.cos(a), 0.1 * math.sin(a)) for a in np.linspace(math.pi, 0, 9)][1:-1] + [(0.06, 0.0), (0.16, 0.0), (0.13, 0.42), (-0.13, 0.42)]
    for sx in (-1, 1): obj("leg", slab_zy(leg, sx * (L / 2 - 0.2) - 0.025, sx * (L / 2 - 0.2) + 0.025), "sunwood_dk", (0, 1, 0), 0.8, bevel=0.008)
    obj("stretch", box(L - 0.4, 0.05, 0.04, (0, 0.2, 0)), "sunwood_dk", (1, 0, 0), 1.0, bevel=0.008)
    META["bench"] = dict(size=[L, 0.48, 0.36])
    return export("own_th_bench")

def shelf():
    reset(); Wd, H, Dp = 1.6, 2.1, 0.36
    for sx in (-1, 1): obj("side", box(0.045, H, Dp, (sx * (Wd / 2 - 0.0225), H / 2, 0)), "sunwood", (0, 1, 0), 1.0, bevel=0.01)
    obj("back", box(Wd - 0.06, H - 0.05, 0.02, (0, H / 2, -Dp / 2 + 0.01)), "sunwood_dk", (0, 1, 0), 0.8)
    obj("plinth", box(Wd + 0.04, 0.1, Dp + 0.04, (0, 0.05, 0.01)), "sunwood_dk", (1, 0, 0), 1.0, bevel=0.015)
    # crown moulding: an ogee profile swept round the front and sides
    prof = [(0, 0), (0.02, 0), (0.05, 0.03), (0.06, 0.07), (0.09, 0.1), (0.09, 0.13), (0, 0.13)]
    obj("crown", slab_zy([(Dp / 2 + p[0], H + p[1]) for p in prof] + [(-Dp / 2, H + 0.13), (-Dp / 2, H)], -Wd / 2 - 0.09, Wd / 2 + 0.09), "sunwood", (1, 0, 0), 1.0, bevel=0.005)
    ys = [0.1, 0.62, 1.12, 1.6, 2.05]
    for y in ys[1:-1]: obj("shelf", box(Wd - 0.09, 0.035, Dp - 0.03, (0, y, 0.0)), "sunwood", (1, 0, 0), 1.0, bevel=0.006)
    # books: varied heights / thicknesses, a few leaning, one lying flat; spines from the atlas
    for si, (y0, y1) in enumerate(zip(ys[:-1], ys[1:])):
        x = -Wd / 2 + 0.07; room = y1 - y0 - 0.06
        while x < Wd / 2 - 0.12:
            if rng.random() < 0.08 and x < Wd / 2 - 0.4:            # a little gap with a jar or a lying book
                if rng.random() < 0.5:
                    obj("jar", lathe([(0, y0 + 0.02), (0.05, y0 + 0.02), (0.06, y0 + 0.1), (0.05, y0 + 0.16), (0.035, y0 + 0.18), (0.035, y0 + 0.2), (0, y0 + 0.2)], 12, (x + 0.08, 0, 0.02)), "jar", (0, 1, 0), 0.3, smooth=70)
                else:
                    b = obj("book", box(0.22, 0.05, 0.16, (x + 0.12, y0 + 0.045, 0.02)), "book", (1, 0, 0), 1.0, bevel=0.004, segs=1)
                x += 0.26; continue
            t = rng.uniform(0.03, 0.065); h = min(room, rng.uniform(0.2, 0.34)); d = rng.uniform(0.18, 0.25); lean = rng.random() < 0.1
            slot = int(rng.integers(0, 16))
            b = obj("book", box(t, h, d, (x + t / 2, y0 + 0.02 + h / 2, Dp / 2 - d / 2 - 0.03)), "book", (0, 1, 0), 1.0, bevel=0.003, segs=1,
                    rot=(0, 0, -8 if lean else 0))
            BOOKUV.append((b.name, slot, y0, h, x, t))
            x += t + 0.004
    META["shelf"] = dict(size=[Wd, H + 0.13, Dp + 0.05])
    return export_books("own_th_shelf")
BOOKUV = []
def export_books(name):
    """books: the spine (front face) shows one slot of the atlas, every other face a page / cover colour"""
    info = {n: (s, y0, h, x, t) for n, s, y0, h, x, t in BOOKUV}
    orig = export.__globals__["export"]
    for ob in PARTS:
        if ob.name in info:
            s, y0, h, x, t = info[ob.name]
            ob["uv"] = "book"; ob["slot"] = s
    # patch: a tiny per-object UV rule inside export
    return export_uv(name, info)
def export_uv(name, info):
    dg = bpy.context.evaluated_depsgraph_get(); g = Geo()
    for ob in PARTS:
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); M = ev.matrix_world; R = M.to_3x3()
        grain = np.array(ob["grain"], float); grain /= np.linalg.norm(grain); tile = float(ob["tile"]); cs = math.cos(math.radians(float(ob["smooth"])))
        Vs, Ns, UVs, Fs = [], [], [], []
        for tri in me.loop_triangles:
            pn = tri.normal
            for li, vi in zip(tri.loops, tri.vertices):
                co = me.vertices[vi].co; vn = me.vertices[vi].normal; n = vn if vn.dot(pn) > cs else pn
                w = M @ co; nw = (R @ n).normalized(); wn_ = (R @ pn).normalized()
                P = np.array([w.x, w.z, -w.y]); N = np.array([nw.x, nw.z, -nw.y]); lp = np.array([co.x, co.z, -co.y]); ln = np.array([pn.x, pn.z, -pn.y])
                if ob.name in info:
                    s, y0, h, x, t = info[ob.name]
                    if wn_.y < -0.7:        # spine faces the front (+z our frame = -y blender)
                        uu = (s + 0.1 + 0.8 * (np.clip((P[0] - x) / t, 0, 1))) / 16.0; vv = np.clip((P[1] - y0 - 0.02) / h, 0, 1)
                    else: uu, vv = (s + 0.5) / 16.0, 0.32
                    UVs.append([uu, vv])
                elif ob["uv"] == "cyl":
                    UVs.append([math.atan2(lp[2], lp[0]) / (2 * math.pi) * 4, lp[1] / tile])
                else:
                    if abs(np.dot(ln, grain)) > 0.7:
                        ax = [a for a in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])) if abs(np.dot(a, grain)) < 0.5]
                        UVs.append([np.dot(lp, ax[0]) / tile, np.dot(lp, ax[1]) / tile])
                    else:
                        other = np.cross(ln, grain); other /= np.linalg.norm(other) + 1e-9
                        UVs.append([np.dot(lp, grain) / tile, np.dot(lp, other) / tile])
                Vs.append(P); Ns.append(N)
            Fs.append([len(Vs) - 3, len(Vs) - 2, len(Vs) - 1])
        if Fs:
            V = np.array(Vs); F = np.array(Fs); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); avg = np.array(Ns)[F].mean(1)
            flip = np.einsum("ij,ij->i", nf, avg) < 0; F[flip] = F[flip][:, ::-1]
            g.add(ob["mat"], V, np.array(Ns), np.array(UVs), F)
        ev.to_mesh_clear()
    write_visual(name, g); print("%-20s %6d tris" % (name, g.count())); return g.count()

def fireplace():
    """a stone chimney breast: hand-laid stones over a dark mortar core, an arched firebox of wedge stones, a slab hearth,
    a carved mantel on corbels, logs on iron firedogs and glowing embers (the flames are the fire cards, placed by the page)"""
    reset(); Wd, H, Dp = 2.6, 2.45, 0.7
    obj("core", box(Wd - 0.1, H, Dp - 0.12, (0, H / 2, -0.06)), "mortar", (1, 0, 0), 1.0)
    fx0, fx1, fy = 0.72, 0.72, 1.0          # the firebox opening: |x| < 0.72, up to an arch springing at y 1.0
    LT = 1.15; LT2 = 1.42                                  # top of the opening; top of the lintel stone
    def in_box(x, y, w, h):
        """does a stone overlap the opening or the big lintel stone over it?"""
        return abs(x) - w / 2 < fx0 + 0.25 and y - h / 2 < LT2 - 0.01
    y = 0.14
    while y < H - 0.05:
        h = min(rng.uniform(0.2, 0.3), H - y)
        if H - y - h < 0.12: h = H - y
        segs_ = [(-Wd / 2, -(fx0 + 0.24)), (fx0 + 0.24, Wd / 2)] if y < LT2 - 0.02 else [(-Wd / 2, Wd / 2)]
        if y < LT2 - 0.02 and y + h > LT2: h = LT2 - y               # rows meet the lintel's top exactly
        for xa, xb in segs_:
            x = xa
            while x < xb - 0.06:
                w = rng.uniform(0.28, 0.52)
                if xb - (x + w) < 0.18: w = xb - x
                cx, cy = x + w / 2, y + h / 2
                obj("stone", box(w - 0.035, h - 0.035, 0.14 + rng.uniform(-0.02, 0.03), (cx, cy, Dp / 2 - 0.12 + rng.uniform(-0.015, 0.015))), "stoneb", (1, 0, 0), 0.9,
                    bevel=0.04, segs=2, rot=(rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), rng.uniform(-2, 2)))
                x += w
        y += h
    for sx in (-1, 1):                                       # side faces: long stones wrapping the corners
        yy = 0.14
        while yy < H - 0.1:
            h = rng.uniform(0.22, 0.32)
            obj("stone", box(0.14, h - 0.035, Dp - 0.08, (sx * (Wd / 2 - 0.05), yy + h / 2, -0.05)), "stoneb", (0, 0, 1), 0.9, bevel=0.035, segs=2)
            yy += h
    # the lintel: one long dressed stone over the opening, two tall jamb stones either side
    obj("lintel", box(2 * fx0 + 0.5, LT2 - LT - 0.02, 0.2, (0, (LT + LT2) / 2, Dp / 2 - 0.07)), "stoneb", (1, 0, 0), 1.2, bevel=0.04, segs=2)
    for sx in (-1, 1):
        yy = 0.14
        for hh in (0.34, 0.36, 0.3):
            obj("jamb", box(0.22, hh - 0.03, 0.2, (sx * (fx0 + 0.12), yy + hh / 2, Dp / 2 - 0.07)), "stoneb", (0, 1, 0), 0.8, bevel=0.035, segs=2,
                rot=(0, 0, rng.uniform(-1.5, 1.5)))
            yy += hh
    # the firebox: soot-dark back and sides, a floor of ash
    obj("fb", box(2 * fx0, LT, 0.05, (0, LT / 2, -0.12)), "soot", (1, 0, 0), 1.0)
    for sx in (-1, 1): obj("fbs", box(0.05, LT, 0.5, (sx * (fx0 - 0.02), LT / 2, 0.1)), "soot", (0, 1, 0), 1.0)
    obj("fbt", box(2 * fx0, 0.05, 0.5, (0, LT - 0.03, 0.1)), "soot", (1, 0, 0), 1.0)
    obj("ash", box(2 * fx0 - 0.04, 0.03, 0.5, (0, 0.15, 0.1)), "soot", (1, 0, 0), 1.0)
    # hearth: three big flat stones in front
    for k, (x, w) in enumerate(((-0.95, 0.95), (0.0, 0.95), (0.95, 0.95))):
        obj("hearth", box(w - 0.03, 0.13, 0.72, (x, 0.065, Dp / 2 + 0.3)), "stoneb", (1, 0, 0), 1.0, bevel=0.03, segs=2)
    # firedogs, logs, embers
    for sx in (-1, 1):
        obj("dog", tube([(sx * 0.35, 0.16, 0.35), (sx * 0.35, 0.3, 0.33), (sx * 0.35, 0.24, 0.1), (sx * 0.35, 0.2, -0.05)], 0.02, 6), "iron", (0, 1, 0), 0.3)
    for k, (a, yy, zz) in enumerate(((0.0, 0.28, 0.15), (25.0, 0.36, 0.08), (-30.0, 0.37, 0.18))):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        obj("log", tube([(-0.5 * ca, yy, zz - 0.5 * sa), (0.5 * ca, yy, zz + 0.5 * sa)], 0.07, 9), "logb", (1, 0, 0), 0.6, uv="box")
    for k in range(9):
        obj("ember", box(0.1, 0.05, 0.08, (rng.uniform(-0.45, 0.45), 0.18, rng.uniform(-0.05, 0.3))), "ember", (1, 0, 0), 0.2, subsurf=1, smooth=80)
    # the mantel on two carved corbels; candles + a little vase on it
    obj("mantel", box(Wd + 0.3, 0.14, 0.36, (0, 1.62, Dp / 2 + 0.06)), "sunwood", (1, 0, 0), 1.2, bevel=0.02, segs=2)
    obj("mantel2", box(Wd + 0.15, 0.06, 0.3, (0, 1.52, Dp / 2 + 0.04)), "sunwood_dk", (1, 0, 0), 1.2, bevel=0.01)
    corbel = [(Dp / 2 - 0.1, 1.55), (Dp / 2 + 0.2, 1.55)] + [(Dp / 2 + 0.2 - 0.3 * (1 - math.cos(a)) / 2, 1.55 - 0.35 * math.sin(a / 2)) for a in np.linspace(0, math.pi, 8)][1:] + [(Dp / 2 - 0.1, 1.2)]
    for sx in (-1, 1): obj("corbel", slab_zy(corbel, sx * (Wd / 2 - 0.15) - 0.07, sx * (Wd / 2 - 0.15) + 0.07), "sunwood", (0, 1, 0), 0.6, bevel=0.01)
    for x, hh in ((-1.05, 0.22), (-0.88, 0.16), (1.0, 0.26)):
        obj("cholder", lathe([(0, 1.69), (0.05, 1.69), (0.05, 1.7), (0.02, 1.71), (0.02, 1.74), (0.035, 1.75), (0, 1.75)], 10, (x, 0, Dp / 2 + 0.08)), "iron", (0, 1, 0), 0.3)
        obj("candle", lathe([(0, 1.75), (0.02, 1.75), (0.02, 1.75 + hh), (0, 1.75 + hh)], 10, (x, 0, Dp / 2 + 0.08)), "linen", (0, 1, 0), 0.3)
        obj("flame", lathe([(0, 1.76 + hh), (0.011, 1.775 + hh), (0.007, 1.8 + hh), (0, 1.82 + hh)], 8, (x, 0, Dp / 2 + 0.08)), "fire", (0, 1, 0), 0.3)
    obj("vase", lathe([(0, 1.69), (0.06, 1.69), (0.09, 1.78), (0.07, 1.9), (0.045, 1.96), (0.055, 2.0), (0.05, 2.0), (0.038, 1.97), (0, 1.97)], 16, (0.45, 0, Dp / 2 + 0.06)), "terra", (0, 1, 0), 0.4, smooth=60)
    for k in range(5):
        a = k * 72 + 10; dx, dz = 0.12 * math.cos(math.radians(a)), 0.12 * math.sin(math.radians(a))
        obj("stem", tube([(0.45, 1.95, Dp / 2 + 0.06), (0.45 + dx * 0.5, 2.15, Dp / 2 + 0.06 + dz * 0.5), (0.45 + dx, 2.3, Dp / 2 + 0.06 + dz)], 0.006, 4), "leaf2", (0, 1, 0), 0.3)
        obj("bloom", lathe([(0, 0), (0.03, 0.01), (0.04, 0.03), (0, 0.035)], 6, (0.45 + dx, 2.29, Dp / 2 + 0.06 + dz)), "glow_pink", (0, 1, 0), 0.3)
    META["fireplace"] = dict(size=[Wd + 0.3, H, Dp + 0.6], firebox=[0.0, 0.2, 0.12])
    return export("own_th_fireplace")

def leaf(base, ang, tilt, L=0.45, Wl=0.11, droop=0.25):
    """a leaf blade: 7 segments along, folded on its midrib, arching out and drooping"""
    bm = bmesh.new(); rows = []
    ca, sa = math.cos(ang), math.sin(ang)
    for i in range(8):
        f = i / 7; w = Wl * math.sin(math.pi * min(1, f * 1.1)) * (1 - 0.3 * f)
        out = L * f; up = L * f * math.sin(tilt) - droop * f * f * L
        c = np.array(base) + np.array([ca * out * math.cos(tilt), up, sa * out * math.cos(tilt)])
        side = np.array([-sa, 0, ca])
        rows.append([bm.verts.new(V3(*(c + side * w - np.array([0, w * 0.25, 0])))), bm.verts.new(V3(*c)), bm.verts.new(V3(*(c - side * w - np.array([0, w * 0.25, 0]))))])
    for A, B in zip(rows[:-1], rows[1:]):
        bm.faces.new([A[0], A[1], B[1], B[0]]); bm.faces.new([A[1], A[2], B[2], B[1]])
    return bm
def plant(c, n=12, L=0.45, top=0.0):
    for k in range(n):
        a = k * 2.399 + rng.uniform(-0.2, 0.2); t = rng.uniform(0.35, 1.1)
        ob = obj("leaf", leaf((c[0], c[1] + top, c[2]), a, t, L * rng.uniform(0.75, 1.15)), "leaf2", (1, 0, 0), 1.0, smooth=50)
        ob["uv"] = "leaf"
    for k in range(3):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.05, 0.15)
        p = (c[0] + r * math.cos(a), c[1] + top + rng.uniform(0.25, 0.4), c[2] + r * math.sin(a))
        obj("stem", tube([(c[0], c[1] + top, c[2]), p], 0.006, 4), "leaf2", (0, 1, 0), 0.3)
        obj("bloom", lathe([(0, 0), (0.035, 0.012), (0.05, 0.04), (0.03, 0.045), (0, 0.03)], 7, p), "glow_pink", (0, 1, 0), 0.3)
def pot():
    reset()
    obj("pot", lathe([(0, 0), (0.17, 0), (0.2, 0.03), (0.24, 0.36), (0.27, 0.38), (0.27, 0.44), (0.235, 0.44), (0.235, 0.4), (0.0, 0.4)], 20), "terra", (0, 1, 0), 0.5, uv="cyl", smooth=40)
    obj("soil", lathe([(0, 0.405), (0.233, 0.405), (0, 0.42)], 20), "soil", (0, 1, 0), 0.5)
    plant((0, 0.41, 0), 13, 0.5)
    META["pot"] = dict(size=[0.56, 0.9, 0.56])
    return export("own_th_pot")
def flowerbox():
    reset(); L = 1.25
    obj("box", box(L, 0.22, 0.26, (0, 0.11, 0)), "sunwood_dk", (1, 0, 0), 1.0, bevel=0.02, segs=2)
    obj("rim", box(L + 0.06, 0.04, 0.3, (0, 0.23, 0)), "sunwood", (1, 0, 0), 1.0, bevel=0.01)
    for sx in (-1, 1): obj("brk", slab_zy([(-0.13, 0.0), (-0.13, -0.05), (0.0, -0.2), (0.02, -0.2), (0.02, 0.0)], sx * 0.45 - 0.025, sx * 0.45 + 0.025), "sunwood", (0, 1, 0), 0.5, bevel=0.006)
    obj("soil", box(L - 0.06, 0.02, 0.2, (0, 0.22, 0)), "soil", (1, 0, 0), 1.0)
    for x in (-0.4, 0.0, 0.4): plant((x, 0.23, 0), 7, 0.3)
    META["flowerbox"] = dict(size=[L, 0.6, 0.3])
    return export("own_th_flowerbox")
def rug():
    reset(); L, W = 3.0, 1.8; r = 0.08
    pts = []
    for cx, cy, a0 in ((L / 2 - r, W / 2 - r, 0), (-L / 2 + r, W / 2 - r, 90), (-L / 2 + r, -W / 2 + r, 180), (L / 2 - r, -W / 2 + r, 270)):
        for k in range(4): a = math.radians(a0 + 30 * k); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    bm = bmesh.new(); vs = [bm.verts.new(V3(x, 0.022, z)) for x, z in pts]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=Vector(V3(0, -0.02, 0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in list(bm.faces):
        if f.normal.z < -0.9: bm.faces.remove(f)           # no bottom (it lies on the floor)
    ob = obj("rug", bm, "rugm", (1, 0, 0), 1.0, bevel=0.006, segs=1)
    ob["uv"] = "rug"
    for sx in (-1, 1):
        for k in range(36):
            z = -W / 2 + 0.06 + (W - 0.12) * k / 35
            obj("fr", box(0.12, 0.004, 0.018, (sx * (L / 2 + 0.05), 0.004, z)), "fringe", (1, 0, 0), 0.2, rot=(0, rng.uniform(-12, 12), 0))
    META["rug"] = dict(size=[L, 0.02, W])
    return export_rug("own_th_rug", L, W)
def export_rug(name, L, W):
    for ob in PARTS:
        if ob.get("uv") == "rug": ob["grain"] = [1, 0, 0]; ob["tile"] = 1.0
    # the rug's texture is one whole rug: map the top across it
    dg = bpy.context.evaluated_depsgraph_get()
    n = export_uv.__code__
    return export_uvmap(name, lambda P, ln: ((P[0] + L / 2) / L, (P[2] + W / 2) / W))
def export_uvmap(name, fn):
    for ob in PARTS:
        if ob.get("uv") == "rug": ob["uvf"] = 1
    dg = bpy.context.evaluated_depsgraph_get(); g = Geo()
    for ob in PARTS:
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); M = ev.matrix_world; R = M.to_3x3(); cs = math.cos(math.radians(float(ob["smooth"])))
        Vs, Ns, UVs, Fs = [], [], [], []
        for tri in me.loop_triangles:
            pn = tri.normal
            for vi in tri.vertices:
                co = me.vertices[vi].co; vn = me.vertices[vi].normal; nn = vn if vn.dot(pn) > cs else pn
                w = M @ co; nw = (R @ nn).normalized(); P = np.array([w.x, w.z, -w.y])
                Vs.append(P); Ns.append([nw.x, nw.z, -nw.y]); UVs.append(list(fn(P, None)) if ob.get("uvf") else [P[0] / 0.3, P[2] / 0.3])
            Fs.append([len(Vs) - 3, len(Vs) - 2, len(Vs) - 1])
        V = np.array(Vs); F = np.array(Fs); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); avg = np.array(Ns)[F].mean(1)
        flip = np.einsum("ij,ij->i", nf, avg) < 0; F[flip] = F[flip][:, ::-1]
        g.add(ob["mat"], V, np.array(Ns), np.array(UVs), F); ev.to_mesh_clear()
    write_visual(name, g); print("%-20s %6d tris" % (name, g.count())); return g.count()
def barrel():
    reset()
    prof = [(0, 0.02), (0.26, 0.02)] + [(0.26 + 0.05 * math.sin(math.pi * f), 0.02 + 0.84 * f) for f in np.linspace(0, 1, 9)] + [(0.24, 0.86), (0, 0.86)]
    obj("staves", lathe(prof, 18), "sunwood", (0, 1, 0), 0.9, uv="cyl", smooth=30)
    for yy in (0.12, 0.44, 0.76):
        rr = 0.26 + 0.05 * math.sin(math.pi * (yy - 0.02) / 0.84) + 0.008
        obj("band", lathe([(rr - 0.01, yy - 0.03), (rr, yy - 0.03), (rr, yy + 0.03), (rr - 0.01, yy + 0.03)], 18), "iron", (0, 1, 0), 0.3, uv="cyl")
    obj("lid", lathe([(0, 0.86), (0.24, 0.86), (0.24, 0.875), (0, 0.875)], 18), "sunwood_dk", (1, 0, 0), 0.5)
    META["barrel"] = dict(size=[0.62, 0.88, 0.62])
    return export("own_th_barrel")
def cushion():
    reset()
    obj("cushion", box(1.4, 0.12, 0.5, (0, 0.06, 0)), "quilt", (1, 0, 0), 1.0, subsurf=2, smooth=80)
    for x in (-0.45, 0.45): obj("pillow", box(0.34, 0.26, 0.12, (x, 0.24, -0.16)), "linen", (1, 0, 0), 1.0, subsurf=2, smooth=80, rot=(-12, 0, 0))
    META["cushion"] = dict(size=[1.4, 0.3, 0.5])
    return export("own_th_cushion")

def chimney():
    """one 1 m course of the chimney breast above a fireplace (stacked up to the ceiling by the treehouse)"""
    reset(); Wd, Dp = 2.3, 0.55
    obj("core", box(Wd - 0.1, 1.0, Dp - 0.1, (0, 0.5, -0.05)), "mortar", (1, 0, 0), 1.0)
    y = 0.0
    for h in (0.27, 0.24, 0.25, 0.24):
        x = -Wd / 2 + rng.uniform(0, 0.12)
        while x < Wd / 2 - 0.06:
            w = rng.uniform(0.3, 0.5)
            if Wd / 2 - (x + w) < 0.18: w = Wd / 2 - x
            obj("stone", box(w - 0.035, h - 0.035, 0.13, (x + w / 2, y + h / 2, Dp / 2 - 0.1)), "stoneb", (1, 0, 0), 0.9, bevel=0.035, segs=2,
                rot=(0, 0, rng.uniform(-1.5, 1.5)))
            x += w
        for sx in (-1, 1): obj("stone", box(0.13, h - 0.035, Dp - 0.1, (sx * (Wd / 2 - 0.05), y + h / 2, -0.04)), "stoneb", (0, 0, 1), 0.9, bevel=0.03, segs=2)
        y += h
    META["chimney"] = dict(size=[Wd, 1.0, Dp])
    return export("own_th_chimney")

if __name__ == "__main__":
    tot = 0
    for f in (bed, table, bench, shelf, fireplace, chimney, pot, flowerbox, rug, barrel, cushion): tot += f()
    json.dump(META, open("/home/claude/ng/meshy/v3/own_props.json", "w"), indent=1)
    print("props total", tot)
