"""v11c TREEHOUSE KIT - the building parts of the treehouse modelled in Blender (bmesh outlines, mitred moulded frames swept
along their paths, lathe-turned balusters and finials, bevel modifiers), handed to own_th2.py as geometry that is baked into
own_treehouse.glb (one draw call per material, like before).  Replaces the plain boxes the owner called "primitive":

  window(w, h, kind)   moulded casing (mitred), reveal linings, glass 6.5 cm proud of the wall inside the reveal, a real
                       glazing-bar cross, a sloped sill with a nosing and drip groove, a cornice head, optional carved
                       corbels and swung-open plank shutters (Z-braced on the side you see).  kind: ext | int | stained
  door(w, h)           arched plank door (5 planks, bevelled = V-grooves), iron strap hinges with rivets, ring handle,
                       round porthole, moulded arched surround with a keystone, threshold step with a nosing
  leaf(w, h)           a square-topped plank door leaf (the halls' open doors): planks, battens + brace, straps, ring
  casing(w, h)         a 3-sided moulded door casing (both faces of every hall doorway)
  lining(w, h, depth)  jamb + head linings through a wall
  baluster(h)          turned baluster;  newel(h): railing post with a moulded cap + ball finial
  column(h, w)         veranda post: chamfered shaft, moulded base and capital
  bulb()               a little glass string-light lantern with a brass cap
  seat(L, D, H)        panelled window seat (frame + raised panels + nosed top)
  signboard(W, H)      framed plank sign board with moulded frame and carved corner brackets

Local frame of every piece: x along the wall, y up (0 = the floor or the window's middle, see each), +z out of the wall
(z = 0 is the wall's face).  Results are cached by their parameters.
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, "/home/claude/ng/scripts")
import own_props as OP
from own_props import obj, reset, V3, box, lathe, slab_xy, slab_zy, tube, PARTS

GLASS_Z = 0.065
CASE = [(0.0, -0.02), (0.0, 0.105), (0.02, 0.126), (0.05, 0.12), (0.075, 0.118), (0.1, 0.142), (0.124, 0.136), (0.128, -0.02)]                       # window casing (d outward from the opening, z out)
DCASE = [(0.0, -0.02), (0.0, 0.13), (0.015, 0.148), (0.04, 0.158), (0.07, 0.15), (0.088, 0.135), (0.11, 0.15), (0.14, 0.172),
         (0.165, 0.172), (0.178, 0.158), (0.178, -0.02)]                     # door casing (wider)
ICASE = [(0.0, -0.02), (0.0, 0.06), (0.015, 0.075), (0.045, 0.08), (0.07, 0.07), (0.09, 0.055), (0.09, -0.02)]   # interior

# ================================================================== geometry helpers (our frame: x, y up, z out)
def our(v): return np.array([v.x, v.z, -v.y])
def xform(bm, R, t=(0, 0, 0)):
    R = np.asarray(R, float); t = np.asarray(t, float)
    for v in bm.verts: v.co = Vector(V3(*(R @ our(v.co) + t)))
    if np.linalg.det(R) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm
def rot_y(deg):
    a = math.radians(deg); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def rot_x(deg):
    a = math.radians(deg); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def sqlathe(prof, c=(0, 0, 0)):
    """a square 'turned' moulding: the profile [(half-side, y)] round a square (flat faces, sharp mitres)"""
    bm = bmesh.new(); rings = []
    for r, y in prof:
        if r <= 1e-6: rings.append([bm.verts.new(V3(c[0], c[1] + y, c[2]))]); continue
        rings.append([bm.verts.new(V3(c[0] + r * sx, c[1] + y, c[2] + r * sz)) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    for A, B in zip(rings[:-1], rings[1:]):
        if len(A) == 1 and len(B) == 1: continue
        if len(A) == 1:
            for k in range(4): bm.faces.new([A[0], B[(k + 1) % 4], B[k]])
        elif len(B) == 1:
            for k in range(4): bm.faces.new([A[k], A[(k + 1) % 4], B[0]])
        else:
            for k in range(4): bm.faces.new([A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def lathe_open(prof, segs, c=(0, 0, 0)):
    """lathe without closing the ends (the ends of balusters sit inside the rails)"""
    return lathe(prof, segs, c)
def ccw(poly):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return poly if a > 0 else poly[::-1]
def frame_bm(path, prof, centre, closed=False, d0=0.0, seg=None, caps=True):
    """a moulding swept along a path in the wall plane (z = 0) with mitred corners.  path [(x, y)], the profile [(d, z)]
    (d away from the opening = away from `centre`, z out of the wall).  seg=(i0, i1): only that run of the path (its own grain)"""
    P = [np.array(p, float) for p in path]; m = len(P); C = np.array(centre, float)
    prof = ccw([(d + d0, z) for d, z in prof])
    def enorm(i):                       # outward normal of edge i -> i+1
        t = P[(i + 1) % m] - P[i]; t /= np.linalg.norm(t); n = np.array([t[1], -t[0]])
        mid = (P[i] + P[(i + 1) % m]) / 2
        if np.dot(n, mid - C) < 0: n = -n
        return n, t
    E = [enorm(i) for i in range(m if closed else m - 1)]
    rings = []
    for i in range(m):
        if closed: (n0, _), (n1, _) = E[(i - 1) % m], E[i % m]
        else: n0, n1 = E[max(i - 1, 0)][0], E[min(i, m - 2)][0]
        nm = n0 + n1; nm /= np.linalg.norm(nm); sc = 1.0 / max(0.3, float(np.dot(nm, n0)))
        rings.append([np.array([P[i][0] + nm[0] * d * sc, P[i][1] + nm[1] * d * sc, z]) for d, z in prof])
    i0, i1 = seg if seg else (0, m if closed else m - 1)
    bm = bmesh.new(); vv = {}
    def V(i, k):
        key = (i % m, k)
        if key not in vv: vv[key] = bm.verts.new(V3(*rings[i % m][k]))
        return vv[key]
    q = len(prof)
    for i in range(i0, i1):
        _, t = E[i % len(E)]
        Tn = np.array([t[0], t[1], 0.0]); O = np.array([E[i % len(E)][0][0], E[i % len(E)][0][1], 0.0]); Z = np.array([0, 0, 1.0])
        hand = np.dot(np.cross(O, Z), Tn) > 0
        for k in range(q):
            k1 = (k + 1) % q
            f = [V(i, k), V(i, k1), V(i + 1, k1), V(i + 1, k)]
            bm.faces.new(f if hand else f[::-1])
    if caps and not closed:
        for i, sgn in ((i0, -1), (i1, 1)):
            if (i == 0 or i == m - 1):
                _, t = E[min(max(i - (1 if i == m - 1 else 0), 0), len(E) - 1)]
                O = np.array([*E[min(i, len(E) - 1)][0], 0.0]); hand = np.dot(np.cross(O, [0, 0, 1.0]), [t[0], t[1], 0]) > 0
                f = [V(i, k) for k in range(q)]
                if (sgn > 0) != hand: f = f[::-1]
                bm.faces.new(f)
    return bm
def plane(pts, z):
    bm = bmesh.new(); bm.faces.new([bm.verts.new(V3(x, y, z)) for x, y in ccw(list(pts))]); return bm

# ================================================================== Blender objects -> per-material arrays (shared vertices)
def parts_geo():
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for ob in PARTS:
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        nv = len(me.vertices); nt = len(me.loop_triangles)
        if nt == 0: ev.to_mesh_clear(); continue
        co = np.empty(nv * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        vn = np.empty(nv * 3); me.vertices.foreach_get("normal", vn); vn = vn.reshape(-1, 3)
        tv = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
        tn = np.empty(nt * 3); me.loop_triangles.foreach_get("normal", tn); tn = tn.reshape(-1, 3)
        M = np.array(ev.matrix_world); R = M[:3, :3]
        cs = math.cos(math.radians(float(ob["smooth"])))
        lco = co[tv]; lvn = vn[tv]; pn = np.broadcast_to(tn[:, None, :], lvn.shape)
        nrm = np.where(((lvn * pn).sum(-1) > cs)[..., None], lvn, pn)
        w = lco @ R.T + M[:3, 3]; wn = nrm @ R.T; wn /= np.linalg.norm(wn, axis=-1, keepdims=True) + 1e-12
        cv = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)
        P = cv(w).reshape(-1, 3); N = cv(wn).reshape(-1, 3); lp = cv(lco); ln = cv(tn)
        tile = float(ob["tile"]); grain = np.array(ob["grain"], float); grain /= np.linalg.norm(grain); uvm = ob["uv"]
        if uvm == "pane":
            x0, y0, x1, y1 = ob["pane"]
            UV = np.stack([(lp[..., 0] - x0) / (x1 - x0), (lp[..., 1] - y0) / (y1 - y0)], -1)
        elif uvm == "cyl":
            UV = np.stack([np.arctan2(lp[..., 2], lp[..., 0]) / (2 * math.pi) * 4, lp[..., 1] / tile], -1)
        else:
            end = np.abs(ln @ grain) > 0.7
            other = np.cross(ln, grain); other /= np.linalg.norm(other, axis=1, keepdims=True) + 1e-9
            ax = [a for a in np.eye(3) if abs(np.dot(a, grain)) < 0.5]
            u_s = np.einsum("tkj,j->tk", lp, grain); v_s = np.einsum("tkj,tj->tk", lp, other)
            u_e = lp @ ax[0]; v_e = lp @ ax[1]
            UV = np.stack([np.where(end[:, None], u_e, u_s), np.where(end[:, None], v_e, v_s)], -1) / tile
        UV = UV.reshape(-1, 2)
        F = np.arange(nt * 3).reshape(-1, 3)
        nf = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); avg = N[F].mean(1)
        flip = np.einsum("ij,ij->i", nf, avg) < 0; F[flip] = F[flip][:, ::-1]
        # shared vertices (identical position + normal + uv)
        key = np.round(np.column_stack([P * 2000, N * 200, UV * 2000])).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        mat = ob["mat"]; d = out.setdefault(mat, [[], [], [], [], 0])
        d[0].append(P[first]); d[1].append(N[first]); d[2].append(UV[first]); d[3].append(inv[F] + d[4]); d[4] += len(first)
        ev.to_mesh_clear()
    return {m: (np.concatenate(a[0]), np.concatenate(a[1]), np.concatenate(a[2]), np.concatenate(a[3])) for m, a in out.items()}

CACHE = {}
def cached(fn):
    def w(*a, **k):
        key = (fn.__name__,) + tuple(round(x, 3) if isinstance(x, float) else x for x in a) + tuple(sorted(k.items()))
        if key not in CACHE:
            reset(); fn(*a, **k); CACHE[key] = parts_geo()
        return CACHE[key]
    return w
def tris(piece): return sum(len(f) for _, _, _, f in piece.values())

# ================================================================== the pieces
@cached
def window(w, h, kind="ext", shutters=False, corbels=False):
    glass = {"ext": "glass", "int": "glass_n", "stained": "stained"}[kind]
    gx, gy0, gy1 = w / 2 + 0.03, -h / 2 - 0.05, h / 2 + 0.03
    g = obj("glass", plane([(-gx, gy0), (gx, gy0), (gx, gy1), (-gx, gy1)], GLASS_Z), glass, uv="pane")
    g["pane"] = [-w / 2, -h / 2, w / 2, h / 2]
    if kind != "stained":                   # glazing bars: one cross outline (no overlapping boxes)
        b = 0.02; yb = h * 0.12
        X = [(-b, -h / 2 - 0.03), (b, -h / 2 - 0.03), (b, yb - b), (w / 2 + 0.02, yb - b), (w / 2 + 0.02, yb + b), (b, yb + b), (b, h / 2 + 0.02),
             (-b, h / 2 + 0.02), (-b, yb + b), (-w / 2 - 0.02, yb + b), (-w / 2 - 0.02, yb - b), (-b, yb - b)]
        obj("bars", slab_xy(X, GLASS_Z + 0.001, GLASS_Z + 0.045), "sunwood_dk", (0, 1, 0), 0.6)
    zr = 0.105 if kind != "int" else 0.06
    # reveal linings (the sides and head of the opening, into the wall)
    for sx in (-1, 1): obj("jamb", box(0.05, h + 0.12, zr + 0.03, (sx * (w / 2 + 0.025), -0.02, (zr - 0.03) / 2)), "sunwood", (0, 1, 0), 1.0)
    obj("head", box(w, 0.05, zr + 0.03, (0, h / 2 + 0.025, (zr - 0.03) / 2)), "sunwood", (1, 0, 0), 1.0)
    prof = CASE if kind != "int" else ICASE
    yb = -h / 2 - 0.075
    path = [(-w / 2, yb), (-w / 2, h / 2), (w / 2, h / 2), (w / 2, yb)]
    d0 = 0.015
    obj("case_l", frame_bm(path, prof, (0, 0), d0=d0, seg=(0, 1)), "sunwood", (0, 1, 0), 1.0, smooth=28)
    obj("case_t", frame_bm(path, prof, (0, 0), d0=d0, seg=(1, 2), caps=False), "sunwood", (1, 0, 0), 1.0, smooth=28)
    obj("case_r", frame_bm(path, prof, (0, 0), d0=d0, seg=(2, 3)), "sunwood", (0, 1, 0), 1.0, smooth=28)
    ys = -h / 2
    if kind != "int":
        # the sill: sloped top, a rounded nosing, a drip groove underneath; horns past the casing
        S = [(-0.03, ys + 0.005), (0.06, ys - 0.012), (0.2, ys - 0.035), (0.222, ys - 0.043), (0.234, ys - 0.06), (0.232, ys - 0.078),
             (0.218, ys - 0.092), (0.2, ys - 0.098), (0.172, ys - 0.098), (0.165, ys - 0.088), (0.156, ys - 0.098), (-0.03, ys - 0.098)]
        obj("sill", slab_zy(S, -(w / 2 + 0.2), w / 2 + 0.2), "sunwood", (1, 0, 0), 1.0, smooth=40)
        # the cornice over the head
        yh = h / 2 + d0 + 0.128
        Hc = [(-0.035, yh - 0.012), (0.165, yh - 0.012), (0.165, yh + 0.018), (0.19, yh + 0.035), (0.208, yh + 0.07), (0.21, yh + 0.095),
              (0.19, yh + 0.112), (-0.035, yh + 0.135)]
        obj("cornice", slab_zy(Hc, -(w / 2 + 0.2), w / 2 + 0.2), "sunwood_dk", (1, 0, 0), 1.0, smooth=40)
        if corbels:
            Cb = [(-0.025, ys - 0.088), (0.17, ys - 0.088), (0.17, ys - 0.12)] + \
                 [(0.17 - 0.15 * (1 - math.cos(a)), ys - 0.12 - 0.2 * math.sin(a)) for a in np.linspace(0.35, math.pi / 2, 4)] + [(-0.025, ys - 0.33)]
            for sx in (-1, 1): obj("corbel", slab_zy(Cb, sx * (w / 2 + 0.07) - 0.028, sx * (w / 2 + 0.07) + 0.028), "sunwood_dk", (0, 1, 0), 0.8, smooth=40)
    else:
        # inside: a stool (an interior sill with a rounded nose) and an apron under it
        S = [(-0.03, ys + 0.005), (0.11, ys + 0.005), (0.125, ys - 0.008), (0.125, ys - 0.03), (0.11, ys - 0.04), (-0.03, ys - 0.04)]
        obj("stool", slab_zy(S, -(w / 2 + 0.14), w / 2 + 0.14), "sunwood", (1, 0, 0), 1.0, smooth=40)
        obj("apron", box(w + 0.2, 0.11, 0.05, (0, ys - 0.1, 0.0)), "sunwood", (1, 0, 0), 1.0, bevel=0.008, segs=1)
    if shutters:
        ws, hs = w / 2 + 0.07, h + 0.14; th = math.radians(28)
        for sg in (-1, 1):
            hinge = np.array([sg * (w / 2 + d0 + 0.14), -0.01, 0.155])
            dvec = np.array([sg * math.cos(th), 0, math.sin(th)]); up = np.array([0, 1.0, 0]); zl = sg * np.cross(up, dvec)
            R = np.column_stack([dvec, up, zl])
            pw = (ws - 0.012) / 3
            for i in range(3):     # three planks (local x 0..ws from the hinge, z 0 = the face you see when open is -z)
                bmp = box(pw - 0.006, hs - (0.0 if i == 1 else 0.02), 0.032, (0.006 + pw * (i + 0.5), 0, 0))
                obj("shplank", xform(bmp, R, hinge), "shutter", (0, 1, 0), 0.9, bevel=0.007, segs=1)
            for yy in (-hs * 0.33, hs * 0.33):
                obj("batten", xform(box(ws - 0.08, 0.1, 0.024, (ws / 2, yy, -0.027)), R, hinge), "shutter", (1, 0, 0), 0.9)
            ang = math.atan2(hs * 0.66 - 0.1, ws - 0.16); Lb = math.hypot(hs * 0.66 - 0.1, ws - 0.16)
            bmb = box(Lb, 0.085, 0.022, (0, 0, 0)); xform(bmb, np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]]), (ws / 2, 0, -0.026))
            obj("brace", xform(bmb, R, hinge), "shutter", (1, 0, 0), 0.9, bevel=0.005, segs=1)
            for yy in (-hs * 0.33, hs * 0.33):    # the iron pintle the shutter hangs on
                obj("pintle", xform(lathe([(0.014, -0.05), (0.014, 0.05)], 5), R, hinge + [0, yy, 0]), "iron", (0, 1, 0), 0.3, smooth=80)

@cached
def door(w, h):
    """arched plank door, opening w wide, h high at the crown; y 0 = the floor"""
    R_ = w / 2; ysp = h - R_
    def arch_y(x): return ysp + math.sqrt(max(0.0, R_ * R_ - x * x))
    n = 5; pw = w / n
    for i in range(n):
        x0 = -w / 2 + i * pw + 0.004; x1 = x0 + pw - 0.008
        top = [(x, arch_y(x) - 0.004) for x in np.linspace(x1, x0, 6)]
        obj("plank", slab_xy([(x0, 0.0), (x1, 0.0)] + top, -0.02, 0.06), "sunwood_dk" if i % 2 else "door_wood", (0, 1, 0), 1.0, bevel=0.009, segs=1)
    # iron strap hinges with arrow ends + rivets
    for yy in (0.5, ysp - 0.2):
        xa, xb = -w / 2 + 0.03, w / 2 - 0.2
        S = [(xa, yy - 0.035), (xb, yy - 0.035), (xb, yy - 0.06), (xb + 0.12, yy), (xb, yy + 0.06), (xb, yy + 0.035), (xa, yy + 0.035)]
        obj("strap", slab_xy(S, 0.055, 0.085), "iron", (1, 0, 0), 0.3)
        for x in np.linspace(xa + 0.08, xb - 0.04, 4):
            obj("rivet", xform(lathe([(0.016, 0), (0.01, 0.01), (0, 0.014)], 5), rot_x(90), (x, yy, 0.083)), "iron", (0, 1, 0), 0.2, smooth=70)
    # ring handle on a round plate
    hx, hy = w / 2 - 0.26, 1.02
    obj("plate", xform(lathe([(0, 0), (0.065, 0), (0.06, 0.012), (0.03, 0.02), (0, 0.022)], 10), rot_x(90), (hx, hy, 0.058)), "iron", (0, 1, 0), 0.2, smooth=50)
    ring = [(hx + 0.07 * math.sin(a), hy - 0.07 + 0.07 * math.cos(a), 0.1) for a in np.linspace(0, 2 * math.pi, 11)]
    obj("ring", tube(ring, 0.011, 5, cap=False), "iron", (0, 1, 0), 0.2, smooth=70)
    _porthole(0.17, 0.0, ysp - 0.02, 0.0)
    # the arched moulded surround with a keystone
    path = [(-w / 2, -0.03)] + [(-w / 2, ysp)] + [(-R_ * math.cos(a), ysp + R_ * math.sin(a)) for a in np.linspace(0, math.pi, 13)[1:-1]] + [(w / 2, ysp), (w / 2, -0.03)]
    m = len(path)
    obj("sur_l", frame_bm(path, DCASE, (0, ysp), d0=0.01, seg=(0, 1)), "sunwood", (0, 1, 0), 1.0, smooth=28)
    obj("sur_a", frame_bm(path, DCASE, (0, ysp), d0=0.01, seg=(1, m - 2), caps=False), "sunwood", (1, 0, 0), 1.0, smooth=34)
    obj("sur_r", frame_bm(path, DCASE, (0, ysp), d0=0.01, seg=(m - 2, m - 1)), "sunwood", (0, 1, 0), 1.0, smooth=28)
    K = [(-0.075, h + 0.0), (0.075, h + 0.0), (0.12, h + 0.25), (-0.12, h + 0.25)]
    obj("key", slab_xy(K, -0.035, 0.2), "sunwood_dk", (0, 1, 0), 0.8, bevel=0.01, segs=1)
    # threshold step with a nosing
    St = [(-0.03, -0.06), (0.3, -0.06), (0.3, 0.07), (0.315, 0.09), (0.3, 0.115), (0.27, 0.125), (-0.03, 0.125)]
    obj("step", slab_zy(St, -(w / 2 + 0.28), w / 2 + 0.28), "sunwood", (1, 0, 0), 1.0, smooth=40)

def _porthole(pr, px, py, z0):
    """a round window: a turned ring frame standing out of the face at z0, the glass set back in it, a cross of iron bars"""
    fr = lathe([(pr, 0.03), (pr + 0.06, 0.03), (pr + 0.07, 0.1), (pr + 0.04, 0.135), (pr, 0.1), (pr, 0.03)][::-1], 14)
    obj("port", xform(fr, rot_x(90), (px, py, z0)), "sunwood", (0, 1, 0), 0.6, smooth=40)
    gp = obj("pglass", plane([(px + pr * math.cos(a), py + pr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], z0 + 0.1), "glass", uv="pane")
    gp["pane"] = [px - pr, py - pr, px + pr, py + pr]
    b = 0.016; Xc = [(-b, -pr), (b, -pr), (b, -b), (pr, -b), (pr, b), (b, b), (b, pr), (-b, pr), (-b, b), (-pr, b), (-pr, -b), (-b, -b)]
    obj("pbars", slab_xy([(px + x, py + y) for x, y in Xc], z0 + 0.101, z0 + 0.125), "iron", (0, 1, 0), 0.3)
@cached
def porthole(pr): _porthole(pr, 0.0, 0.0, 0.0)

@cached
def leaf(w, h):
    """a square-topped plank leaf, hinge at x = 0, leaf along +x, z = its thickness (both faces finished)"""
    n = 5; pw = w / n
    for i in range(n):
        obj("plank", box(pw - 0.008, h - (0.0 if i % 2 else 0.015), 0.05, (pw * (i + 0.5), h / 2, 0)), "sunwood_dk" if i % 2 else "door_wood", (0, 1, 0), 1.0, bevel=0.009, segs=1)
    for yy in (0.45, h - 0.45):
        obj("batten", box(w - 0.1, 0.12, 0.03, (w / 2, yy, -0.04)), "door_wood", (1, 0, 0), 1.0, bevel=0.008, segs=1)
        S = [(0.0, yy - 0.03), (w * 0.72, yy - 0.03), (w * 0.72, yy - 0.055), (w * 0.72 + 0.11, yy), (w * 0.72, yy + 0.055), (w * 0.72, yy + 0.03), (0.0, yy + 0.03)]
        obj("strap", slab_xy(S, 0.02, 0.05), "iron", (1, 0, 0), 0.3)
        for x in np.linspace(0.08, w * 0.68, 4):
            obj("rivet", xform(lathe([(0.015, 0), (0.009, 0.009), (0, 0.013)], 5), rot_x(90), (x, yy, 0.048)), "iron", (0, 1, 0), 0.2, smooth=70)
    a = math.atan2(h - 0.9 - 0.12, w - 0.3); Lb = math.hypot(h - 0.9 - 0.12, w - 0.3)
    obj("brace", xform(box(Lb, 0.11, 0.028, (0, 0, 0)), np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]), (w / 2, h / 2, -0.039)), "door_wood", (1, 0, 0), 1.0, bevel=0.007, segs=1)
    hx, hy = w - 0.22, 1.05
    for zs in (1, -1):
        obj("plate", xform(lathe([(0, 0), (0.06, 0), (0.055, 0.011), (0.028, 0.018), (0, 0.02)], 10), rot_x(90 * zs), (hx, hy, 0.024 * zs)), "iron", (0, 1, 0), 0.2, smooth=50)
        ring = [(hx + 0.065 * math.sin(t), hy - 0.065 + 0.065 * math.cos(t), 0.06 * zs) for t in np.linspace(0, 2 * math.pi, 11)]
        obj("ring", tube(ring, 0.01, 5, cap=False), "iron", (0, 1, 0), 0.2, smooth=70)

@cached
def casing(w, h, d0=0.02):
    path = [(-w / 2, -0.03), (-w / 2, h), (w / 2, h), (w / 2, -0.03)]
    obj("c_l", frame_bm(path, DCASE, (0, 0), d0=d0, seg=(0, 1)), "sunwood", (0, 1, 0), 1.0, smooth=28)
    obj("c_t", frame_bm(path, DCASE, (0, 0), d0=d0, seg=(1, 2), caps=False), "sunwood", (1, 0, 0), 1.0, smooth=28)
    obj("c_r", frame_bm(path, DCASE, (0, 0), d0=d0, seg=(2, 3)), "sunwood", (0, 1, 0), 1.0, smooth=28)
    # a plinth block at the foot of each side
    for sx in (-1, 1): obj("plinth", box(0.21, 0.25, 0.2, (sx * (w / 2 + d0 + 0.09), 0.085, 0.08)), "sunwood_dk", (0, 1, 0), 0.8, bevel=0.012, segs=1)

@cached
def lining(w, h, depth):
    """jamb + head boards through a wall of `depth` (z from 0 to depth), 6 cm thick (their backs stay > 5 cm off the cut wall)"""
    for sx in (-1, 1): obj("lj", box(0.065, h + 0.03, depth, (sx * (w / 2 - 0.0325), (h - 0.03) / 2, depth / 2)), "sunwood", (0, 1, 0), 1.0, bevel=0.006, segs=1)
    obj("lh", box(w - 0.13, 0.065, depth, (0, h - 0.0325, depth / 2)), "sunwood", (1, 0, 0), 1.0, bevel=0.006, segs=1)

@cached
def baluster(h):
    r = 0.03
    p = [(r * 0.85, -0.02), (r * 0.6, 0.07), (r * 1.05, h * 0.3), (r * 0.6, h * 0.58), (r * 0.55, h - 0.08), (r * 0.85, h + 0.02)]
    obj("bal", lathe_open(p, 5), "sunwood", (0, 1, 0), 1.2, smooth=70)

@cached
def newel(h):
    w = 0.1               # (wider than the handrail, 0.14: no side face of the rail lies in the post's face)
    obj("shaft", box(2 * w, h - 0.1, 2 * w, (0, (h - 0.1) / 2, 0)), "sunwood", (0, 1, 0), 1.0, bevel=0.018, segs=1)
    cap = [(w - 0.005, h - 0.14), (w + 0.015, h - 0.11), (w + 0.03, h - 0.07), (w + 0.03, h - 0.04), (0, h - 0.02)]
    obj("cap", sqlathe(cap), "sunwood_dk", (0, 1, 0), 0.6, smooth=0)
    obj("ball", lathe([(0.03, h - 0.03), (0.05, h + 0.02), (0.042, h + 0.07), (0, h + 0.1)], 5), "sunwood", (0, 1, 0), 0.4, smooth=75)

@cached
def column(h, w):
    hw = w / 2
    obj("shaft", box(w, h - 0.5, w, (0, h / 2, 0)), "sunwood", (0, 1, 0), 1.5, bevel=0.035, segs=2)
    base = [(hw + 0.08, -0.02), (hw + 0.08, 0.1), (hw + 0.06, 0.12), (hw + 0.06, 0.15), (hw + 0.035, 0.18), (hw + 0.025, 0.21), (hw - 0.005, 0.26), (0, 0.26)]
    obj("base", sqlathe(base), "sunwood_dk", (0, 1, 0), 0.8, smooth=0)
    capi = [(hw - 0.005, h - 0.3), (hw + 0.025, h - 0.26), (hw + 0.025, h - 0.22), (hw + 0.05, h - 0.19), (hw + 0.09, h - 0.12), (hw + 0.09, h - 0.06), (hw + 0.07, h - 0.04), (hw + 0.07, h), (0, h)]
    obj("cap", sqlathe(capi), "sunwood_dk", (0, 1, 0), 0.8, smooth=0)
    # chamfer stops: a carved ring in the middle of the shaft
    ring = [(hw - 0.01, h * 0.62 - 0.05), (hw + 0.015, h * 0.62 - 0.03), (hw + 0.015, h * 0.62 + 0.03), (hw - 0.01, h * 0.62 + 0.05)]
    obj("ring", sqlathe(ring), "sunwood_dk", (0, 1, 0), 0.6, smooth=0)

@cached
def bulb(kind=0):
    """a little glass lantern for the string lights: brass cap + hook, a glowing glass body (y 0 = the wire)"""
    obj("cap", lathe([(0.006, 0.015), (0.006, -0.035), (0.02, -0.035), (0.033, -0.062), (0.0, -0.07)], 6), "brass", (0, 1, 0), 0.2, smooth=60)
    body = [(0.0, -0.06), (0.036, -0.075), (0.048, -0.115), (0.036, -0.16), (0.0, -0.182)] if kind == 0 else \
           [(0.0, -0.06), (0.036, -0.07), (0.036, -0.17), (0.0, -0.176)]
    obj("glassb", lathe(body, 6), "bulb_glow" if kind == 0 else "bulb_rose", (0, 1, 0), 0.3, smooth=80)

@cached
def seat(L, D, H):
    """a panelled window seat, front at z = +D/2, y 0 = floor"""
    obj("carcass", box(L, H - 0.06, D - 0.02, (0, (H - 0.06) / 2, -0.01)), "sunwood_dk", (1, 0, 0), 1.0)
    obj("top", slab_zy([(-D / 2, H - 0.06), (D / 2 + 0.03, H - 0.06), (D / 2 + 0.045, H - 0.045), (D / 2 + 0.045, H - 0.015), (D / 2 + 0.03, H), (-D / 2, H)], -L / 2 - 0.03, L / 2 + 0.03), "sunwood", (1, 0, 0), 1.0, smooth=40)
    zf = D / 2 - 0.01
    np_ = max(2, int(round(L / 0.55)))
    pw = (L - 0.08 * (np_ + 1)) / np_
    for i in range(np_ + 1):        # stiles
        x = -L / 2 + 0.04 + i * (pw + 0.08)
        obj("stile", box(0.08, H - 0.12, 0.03, (x, (H - 0.06) / 2 + 0.0, zf + 0.015)), "sunwood", (0, 1, 0), 1.0, bevel=0.006, segs=1)
    for yy in (0.07, H - 0.11):        # rails
        obj("rail", box(L - 0.16, 0.07, 0.03, (0, yy, zf + 0.012)), "sunwood", (1, 0, 0), 1.0, bevel=0.006, segs=1)
    for i in range(np_):            # raised panels (a field with bevelled edges)
        x = -L / 2 + 0.08 + pw / 2 + i * (pw + 0.08)
        obj("panel", box(pw - 0.02, H - 0.32, 0.04, (x, (H - 0.06) / 2 + 0.0, zf + 0.0)), "sunwood", (0, 1, 0), 1.0, bevel=0.018, segs=1)
    obj("plinth", box(L + 0.02, 0.07, D + 0.0, (0, 0.035, 0.0)), "sunwood_dk", (1, 0, 0), 1.0, bevel=0.008, segs=1)

@cached
def signboard(W, H):
    """a plank sign board, centred, its face at z = 0 (the lettering sits on it), y 0 = the middle"""
    n = max(3, int(round(H / 0.42)))
    ph = H / n
    for i in range(n):
        y = -H / 2 + ph * (i + 0.5)
        obj("board", box(W, ph - 0.012, 0.09, (rng_off(i), y, -0.045)), "sunwood_dk", (1, 0, 0), 2.0, bevel=0.012, segs=1)
    path = [(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)]
    fr = [(0.0, -0.1), (0.0, 0.05), (0.03, 0.09), (0.09, 0.11), (0.16, 0.1), (0.22, 0.07), (0.26, 0.09), (0.3, 0.06), (0.3, -0.1)]
    for i, gr in enumerate(((1, 0, 0), (0, 1, 0), (1, 0, 0), (0, 1, 0))):
        obj("frame", frame_bm(path, fr, (0, 0), closed=True, d0=-0.04, seg=(i, i + 1), caps=False), "sunwood", gr, 1.5, smooth=30)
    for sx in (-1, 1):
        for sy in (-1, 1):
            obj("boss", xform(lathe([(0, 0), (0.16, 0), (0.15, 0.05), (0.1, 0.09), (0, 0.1)], 10), rot_x(90), (sx * (W / 2 + 0.11), sy * (H / 2 + 0.11), 0.08)), "brass", (0, 1, 0), 0.3, smooth=55)
def rng_off(i): return 0.0

KIT_MATS = {
    "glass": dict(base="own_glass_c", emis="own_glass_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.2, rough=0.25, unlit_like=True),
    "glass_n": dict(base="own_glassn_c", emis="own_glassn_c", tint=(1, 1, 1), glow=(0.8, 0.9, 1.0), strength=1.2, rough=0.2, unlit_like=True),
    "door_wood": dict(base="own_sunwood_c", normal="own_sunwood_n", emis="own_sunwood_c", tint=(0.72, 0.5, 0.36), glow=(0.7, 0.45, 0.3), strength=0.16, rough=0.75, ns=1.0),
    "iron": dict(base="own_rock_c", tint=(0.2, 0.18, 0.2), rough=0.42),
    "brass": dict(base="own_glow_gold", tint=(0.75, 0.55, 0.28), rough=0.35),
    "bulb_glow": dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1.0, 0.85, 0.55), strength=2.4, rough=0.3, unlit_like=True),
    "bulb_rose": dict(base="own_glow_violet", emis="own_glow_violet", tint=(1, 0.75, 0.85), glow=(1.0, 0.6, 0.75), strength=2.0, rough=0.3, unlit_like=True),
}

if __name__ == "__main__":
    # a showcase file of every piece (for checking / rendering), and the triangle counts
    from own_lib import Geo, MATS, write_visual
    MATS.update(KIT_MATS)
    MATS.setdefault("shutter", dict(base="own_sunwood_c", normal="own_sunwood_n", emis="own_sunwood_c", tint=(0.6, 0.75, 0.7), glow=(0.6, 0.8, 0.7), strength=0.18, rough=0.75))
    MATS.setdefault("stained", dict(base="own_stained_c", emis="own_stained_c", tint=(1, 1, 1), glow=(1, 1, 1), strength=1.6, rough=0.3))
    g = Geo(); x = 0.0
    def put(piece, dx, dy=0.0):
        global x
        for m, (V, N, UV, F) in piece.items(): g.add(m, V + [x, dy, 0], N, UV, F)
        x += dx
    for p, dx in ((window(0.95, 1.25, "ext", shutters=True, corbels=True), 2.6), (window(0.95, 1.25, "ext"), 1.8), (window(1.0, 1.3, "int"), 1.8), (window(0.95, 1.25, "stained"), 1.8),
                  (door(1.3, 2.5), 2.2), (leaf(1.3, 2.9), 2.0), (casing(2.6, 3.1), 3.6), (baluster(0.9), 0.4), (newel(1.26), 0.5),
                  (column(3.5, 0.3), 0.8), (bulb(0), 0.3), (bulb(1), 0.5), (seat(1.56, 0.6, 0.46), 2.0), (signboard(3.0, 1.2), 3.0)):
        print("%5d tris" % tris(p)); put(p, dx)
    write_visual("own_kit_show", g)
