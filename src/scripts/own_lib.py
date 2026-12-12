"""Shared toolkit for OUR OWN hand-made floors and walls (no Meshy): build meshes in numpy, world-scale UVs, smooth/flat
normals, materials with our tiling textures, written straight to GLB with pygltflib.  The solid shape (collider) of each
piece is built from the SAME geometry (or a simplified copy within a few cm), so what you see is what you stand on.

Units: metres, MML / glTF space (y up).  write_visual(name, geo) -> meshy/v3/<name>.glb ; write_col(name, V, F) -> <name>_col.glb"""
import json, math, io, os
import numpy as np
import pygltflib
from pygltflib import GLTF2, Scene, Node, Mesh as GMesh, Primitive, Attributes, Accessor, BufferView, Buffer, Material, \
    PbrMetallicRoughness, TextureInfo, NormalMaterialTexture, Texture, Image as GImage, Sampler
V3 = "/home/claude/ng/meshy/v3/"
TEX = "/home/claude/ng/tex/"

# ------------------------------------------------------------------ materials (all use our own tiling textures)
# base / normal / emissive texture names (tex/<name>.jpg), colour tint, glow colour, glow strength, roughness
MATS = {
    "plank":   dict(base="own_plank_c", normal="own_plank_n", emis="own_plank_e", tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), rough=0.78, ns=1.0),
    "wood":    dict(base="own_wood_c", normal="own_wood_n", tint=(0.95, 0.95, 1.0), rough=0.72, ns=1.0),
    "wood_dk": dict(base="own_wood_c", normal="own_wood_n", tint=(0.62, 0.6, 0.78), rough=0.8, ns=1.0),
    "bark":    dict(base="own_bark_c", normal="own_bark_n", emis="own_bark_e", tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), strength=1.4, rough=0.82, ns=1.0),
    "bark_hollow": dict(base="own_barkp_c", normal="own_bark_n", emis="own_vein_e", emis_uv=1, tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), strength=1.6, rough=0.82, ns=1.0),
    "bark_plain": dict(base="own_barkp_c", normal="own_bark_n", tint=(0.95, 0.95, 1.0), rough=0.84, ns=1.0),
    "bark_nv": dict(base="own_bark_c", normal="own_bark_n", tint=(0.9, 0.9, 1.0), rough=0.84, ns=1.0),
    "stone":   dict(base="own_stone_c", normal="own_stone_n", emis="own_stone_e", tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), rough=0.86, ns=1.0),
    "rock":    dict(base="own_rock_c", normal="own_rock_n", emis="own_rock_e", tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), strength=1.3, rough=0.9, ns=1.0),
    "rock_v":  dict(base="own_rock_c", normal="own_rock_n", emis="own_cvein_e", emis_uv=1, tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), strength=1.5, rough=0.9, ns=1.0),
    "rock_nv": dict(base="own_rock_c", normal="own_rock_n", tint=(1.0, 1.0, 1.0), rough=0.9, ns=1.0),
    "moss":    dict(base="own_moss_c", normal="own_moss_n", emis="own_moss_e", tint=(1.0, 1.0, 1.0), glow=(1, 1, 1), rough=0.95, ns=0.8),
    "rope":    dict(base="own_wood_c", normal="own_wood_n", tint=(0.55, 0.75, 0.85), rough=0.9, ns=0.6),
    "glow_cyan":   dict(base="own_glow_cyan", emis="own_glow_cyan", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.2, rough=0.4, unlit_like=True),
    "glow_violet": dict(base="own_glow_violet", emis="own_glow_violet", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.2, rough=0.4, unlit_like=True),
    "glow_red": dict(base="own_glow_red", emis="own_glow_red", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.4, rough=0.4, unlit_like=True),   # v9 crew pads
    "glow_teal": dict(base="own_glow_teal", emis="own_glow_teal", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.4, rough=0.4, unlit_like=True),   # v9 crew pads
    "glow_mustard": dict(base="own_glow_mustard", emis="own_glow_mustard", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.4, rough=0.4, unlit_like=True),   # v9 crew pads
    "glow_cream": dict(base="own_glow_cream", emis="own_glow_cream", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.4, rough=0.4, unlit_like=True),   # v9 crew pads
    "glow_gold":   dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.0, rough=0.4, unlit_like=True),
}
def lit_variant(mats):
    """the _lit copy (touch lighting): the same model, glow turned right up"""
    out = {}
    for k, m in mats.items():
        m = dict(m)
        if "emis" in m: m["strength"] = m.get("strength", 1.0) * 2.6
        out[k] = m
    return out

# ------------------------------------------------------------------ geometry container
class Geo:
    """parts[mat] = lists of V, N, UV, F (+ optional UV1 for a second, island-wide set)"""
    def __init__(s): s.parts = {}
    def _p(s, mat):
        return s.parts.setdefault(mat, dict(V=[], N=[], UV=[], UV1=[], F=[], n=0))
    def add(s, mat, V, N, UV, F, UV1=None):
        p = s._p(mat); V = np.asarray(V, float).reshape(-1, 3); o = p["n"]
        p["V"].append(V); p["N"].append(np.asarray(N, float).reshape(-1, 3)); p["UV"].append(np.asarray(UV, float).reshape(-1, 2))
        p["UV1"].append(np.asarray(UV1, float).reshape(-1, 2) if UV1 is not None else np.zeros((len(V), 2)))
        p["F"].append(np.asarray(F, np.int64).reshape(-1, 3) + o); p["n"] += len(V)
    def merge(s, other, M=None):
        for mat, p in other.parts.items():
            if not p["V"]: continue
            V = np.concatenate(p["V"]); N = np.concatenate(p["N"])
            if M is not None:
                V = (M[:3, :3] @ V.T).T + M[:3, 3]; N = (M[:3, :3] @ N.T).T; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
            s.add(mat, V, N, np.concatenate(p["UV"]), np.concatenate(p["F"]), np.concatenate(p["UV1"]))
    def arrays(s, mat):
        p = s.parts[mat]
        return np.concatenate(p["V"]), np.concatenate(p["N"]), np.concatenate(p["UV"]), np.concatenate(p["UV1"]), np.concatenate(p["F"])
    def tris(s, mats=None):
        Vs, Fs, o = [], [], 0
        for mat, p in s.parts.items():
            if mats is not None and mat not in mats: continue
            if not p["V"]: continue
            V, N, UV, UV1, F = s.arrays(mat); Vs.append(V); Fs.append(F + o); o += len(V)
        return (np.concatenate(Vs), np.concatenate(Fs)) if Vs else (np.zeros((0, 3)), np.zeros((0, 3), int))
    def count(s): return sum(sum(len(f) for f in p["F"]) for p in s.parts.values())

def face_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return n
def vertex_normals(V, F):
    fn = face_normals(V, F); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

def grid(geo, mat, P, UV, closed_u=False, flip=False, normals=None, UV1=None):
    """P[i][j] (rows i, columns j) -> quads.  Normals are smooth across the patch (area-weighted) unless given.
    Faces wind so the normal points along (dP/di x dP/dj) - pass flip=True to turn it round."""
    P = np.asarray(P, float); UV = np.asarray(UV, float); n, m = P.shape[:2]
    if closed_u:      # repeat the first column so the texture seam gets its own UVs
        P = np.concatenate([P, P[:, :1]], 1); m += 1
        if UV.shape[1] != m: raise ValueError("closed grid: pass UV with m+1 columns")
    F = []
    for i in range(n - 1):
        for j in range(m - 1):
            a, b, c, d = i * m + j, i * m + j + 1, (i + 1) * m + j, (i + 1) * m + j + 1
            F += [[a, c, b], [b, c, d]] if not flip else [[a, b, c], [b, d, c]]
    F = np.array(F); V = P.reshape(-1, 3)
    N = vertex_normals(V, F) if normals is None else np.asarray(normals, float).reshape(-1, 3)
    if closed_u:      # average the seam normals so there is no crease
        Ng = N.reshape(n, m, 3); avg = Ng[:, 0] + Ng[:, -1]; avg /= np.linalg.norm(avg, axis=1, keepdims=True) + 1e-12
        Ng[:, 0] = avg; Ng[:, -1] = avg; N = Ng.reshape(-1, 3)
    geo.add(mat, V, N, UV.reshape(-1, 2), F, None if UV1 is None else np.asarray(UV1).reshape(-1, 2))
    return V, F

def arclen(P, axis):
    """cumulative length along an axis of a grid of points (axis 0 = down the rows, 1 = across the columns)"""
    P = np.asarray(P, float)
    d = np.linalg.norm(np.diff(P, axis=axis), axis=-1)
    z = np.zeros_like(np.take(d, [0], axis=axis))
    return np.concatenate([z, np.cumsum(d, axis=axis)], axis=axis)

def frames(path, up=(0, 1, 0)):
    """tangent / side / normal along a 3D polyline (side = up x tangent, kept continuous)"""
    path = np.asarray(path, float); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    up = np.asarray(up, float)
    S = np.cross(np.broadcast_to(up, T.shape), T); bad = np.linalg.norm(S, axis=1) < 1e-6
    S[bad] = np.cross([1, 0, 0], T[bad]); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12
    U = np.cross(T, S)
    return T, S, U

def sweep(geo, mat, path, profile, up=(0, 1, 0), tile=(2.0, 2.0), closed_profile=True, cap=False, uv_off=(0.0, 0.0), ups=None):
    """sweep a 2D profile [(side, up), ...] (counter-clockwise seen looking down the path) along a 3D path.
    UVs: u = distance along the path / tile[0]; v = distance round the profile / tile[1] (world scale, no stretching)"""
    path = np.asarray(path, float); prof = np.asarray(profile, float)
    T, S, U = frames(path, up)
    if ups is not None: U = np.asarray(ups, float); S = np.cross(U, T); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12; U = np.cross(T, S)
    P = path[:, None, :] + prof[None, :, 0:1] * S[:, None, :] + prof[None, :, 1:2] * U[:, None, :]
    if closed_profile:
        P2 = np.concatenate([P, P[:, :1]], 1); pr2 = np.concatenate([prof, prof[:1]])
    else: P2 = P; pr2 = prof
    lu = arclen(path[:, None, :].repeat(1, 1), 0)[:, 0]
    lv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr2, axis=0), axis=1))])
    UV = np.stack(np.broadcast_arrays(lu[:, None] / tile[0] + uv_off[0], lv[None, :] / tile[1] + uv_off[1]), -1)
    V, F = grid(geo, mat, P2, UV, closed_u=False, flip=True)      # (profile CCW -> normals point out)
    # seam: average normals of first/last profile columns
    if closed_profile:
        p = geo.parts[mat]; Nn = p["N"][-1].reshape(len(path), len(pr2), 3)
        avg = Nn[:, 0] + Nn[:, -1]; avg /= np.linalg.norm(avg, axis=1, keepdims=True) + 1e-12; Nn[:, 0] = avg; Nn[:, -1] = avg
        p["N"][-1] = Nn.reshape(-1, 3)
    if cap:
        for end, sgn in ((0, -1), (-1, 1)):
            ring = P[end]; c = ring.mean(0); n = T[end] * sgn
            Vc = np.concatenate([ring, [c]]); k = len(ring)
            Fc = np.array([[j, (j + 1) % k, k] for j in range(k)])
            if np.dot(np.cross(Vc[Fc[0, 1]] - Vc[Fc[0, 0]], Vc[Fc[0, 2]] - Vc[Fc[0, 0]]), n) < 0: Fc = Fc[:, ::-1]
            uvc = np.stack([prof[:, 0], prof[:, 1]], 1) / tile[1]; uvc = np.concatenate([uvc, [uvc.mean(0)]])
            geo.add(mat, Vc, np.repeat(n[None], len(Vc), 0), uvc, Fc)
    return P

def rounded_rect(w, h, r, seg=3, cy=0.0):
    """profile of a w x h box with rounded corners (radius r, seg segments per corner), centred on side=0, from up=cy-h/2"""
    if seg == 0: return [(w / 2, cy + h / 2), (-w / 2, cy + h / 2), (-w / 2, cy - h / 2), (w / 2, cy - h / 2)]     # v11: a plain rectangle
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); pts = []
    cs = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for cx, cz, a0 in cs:
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(a), cy + cz + r * math.sin(a)))
    return pts
def circle(r, n=8, cy=0.0): return [(r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

def box_geo(geo, mat, c, ax, half, tile=2.0, bevel=0.0):
    """an oriented box (centre c, axes ax[3] unit vectors, half sizes) with world-scale UVs per face (flat normals)"""
    c = np.asarray(c, float); ax = [np.asarray(a, float) for a in ax]
    rh = np.dot(np.cross(ax[0], ax[1]), ax[2]) > 0          # v11c: left-handed axes used to give an inside-out box
    for k in range(3):
        for sgn in (-1, 1):
            n = ax[k] * sgn; u, v = ax[(k + 1) % 3], ax[(k + 2) % 3]; hu, hv = half[(k + 1) % 3], half[(k + 2) % 3]
            o = c + n * half[k]
            P = [o - u * hu - v * hv, o + u * hu - v * hv, o + u * hu + v * hv, o - u * hu + v * hv]
            UV = [[(-hu) / tile, -hv / tile], [hu / tile, -hv / tile], [hu / tile, hv / tile], [-hu / tile, hv / tile]]
            F = [[0, 1, 2], [0, 2, 3]] if (sgn > 0) == rh else [[0, 2, 1], [0, 3, 2]]
            geo.add(mat, P, [n] * 4, UV, F)

# ------------------------------------------------------------------ writers
def _img_bytes(name):
    return open(TEX + name + ".jpg", "rb").read()

def write_visual(name, geo, mats=None, path=None, colors=None):
    """one GLB: a primitive per material, textures embedded (jpg), samplers repeat"""
    mats = mats or MATS
    g = GLTF2(scene=0, scenes=[Scene(nodes=[0])], nodes=[Node(mesh=0, name=name)], meshes=[GMesh(primitives=[])],
              samplers=[Sampler(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
    blob = bytearray(); imgs = {}
    def view(data, target=None):
        while len(blob) % 4: blob.append(0)
        g.bufferViews.append(BufferView(buffer=0, byteOffset=len(blob), byteLength=len(data), target=target)); blob.extend(data)
        return len(g.bufferViews) - 1
    def acc(arr, ctype, typ, target, mm=False):
        bv = view(arr.tobytes(), target)
        a = Accessor(bufferView=bv, componentType=ctype, count=len(arr), type=typ)
        if mm: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
        g.accessors.append(a); return len(g.accessors) - 1
    def tex(tname):
        if tname not in imgs:
            bv = view(_img_bytes(tname)); g.images.append(GImage(bufferView=bv, mimeType="image/jpeg", name=tname))
            g.textures.append(Texture(source=len(g.images) - 1, sampler=0)); imgs[tname] = len(g.textures) - 1
        return imgs[tname]
    used_ext = set()
    for mat, p in geo.parts.items():
        if not p["V"]: continue
        V, N, UV, UV1, F = geo.arrays(mat)
        md = mats[mat]
        pbr = PbrMetallicRoughness(baseColorFactor=list(md.get("tint", (1, 1, 1))) + [1.0], metallicFactor=0.0, roughnessFactor=md.get("rough", 0.8))
        if md.get("base"): pbr.baseColorTexture = TextureInfo(index=tex(md["base"]))
        m = Material(name=mat, pbrMetallicRoughness=pbr, doubleSided=bool(md.get("double", False)))
        if md.get("normal"): m.normalTexture = NormalMaterialTexture(index=tex(md["normal"]), scale=md.get("ns", 1.0))
        if md.get("emis"):
            m.emissiveTexture = TextureInfo(index=tex(md["emis"]), texCoord=md.get("emis_uv", 0))
            m.emissiveFactor = list(md.get("glow", (1, 1, 1)))
            st = md.get("strength", 1.0)
            if st != 1.0: m.extensions = {"KHR_materials_emissive_strength": {"emissiveStrength": st}}; used_ext.add("KHR_materials_emissive_strength")
        g.materials.append(m)
        attrs = Attributes(POSITION=acc(V.astype(np.float32), 5126, "VEC3", 34962, True),
                           NORMAL=acc(N.astype(np.float32), 5126, "VEC3", 34962),
                           TEXCOORD_0=acc(np.column_stack([UV[:, 0], 1.0 - UV[:, 1]]).astype(np.float32), 5126, "VEC2", 34962))
        if colors is not None and mat in colors:      # v11: baked shading (ambient occlusion x tint) as COLOR_0, normalised bytes
            cb = (np.clip(np.asarray(colors[mat], float), 0, 1) * 255 + 0.5).astype(np.uint8)
            if cb.shape[1] == 3: cb = np.column_stack([cb, np.full(len(cb), 255, np.uint8)])
            bv = view(cb.tobytes(), 34962); g.accessors.append(Accessor(bufferView=bv, componentType=5121, normalized=True, count=len(cb), type="VEC4")); attrs.COLOR_0 = len(g.accessors) - 1
        if md.get("emis_uv", 0) == 1: attrs.TEXCOORD_1 = acc(np.column_stack([UV1[:, 0], 1.0 - UV1[:, 1]]).astype(np.float32), 5126, "VEC2", 34962)
        idx = F.astype(np.uint32).reshape(-1)
        g.meshes[0].primitives.append(Primitive(attributes=attrs, indices=acc(idx, 5125, "SCALAR", 34963), material=len(g.materials) - 1))
    if used_ext: g.extensionsUsed = sorted(used_ext)
    g.buffers = [Buffer(byteLength=len(blob))]; g.set_binary_blob(bytes(blob))
    out = path or (V3 + name + ".glb"); g.save_binary(out)
    return out

def orient_closed(V, F):
    V = np.asarray(V, float); F = np.asarray(F)
    vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6
    return F[:, ::-1] if vol < 0 else F

def write_col(name, V, F):
    """the solid shape (same format the build always used: positions only, float, one primitive)"""
    V = np.asarray(V, np.float32); F = np.asarray(F, np.uint32)
    vb, fb = V.tobytes(), F.tobytes()
    g = GLTF2(scene=0, scenes=[Scene(nodes=[0])], nodes=[Node(mesh=0, name=name)],
              meshes=[GMesh(primitives=[Primitive(attributes=Attributes(POSITION=0), indices=1)])],
              accessors=[Accessor(bufferView=0, componentType=5126, count=len(V), type="VEC3", min=V.min(0).tolist(), max=V.max(0).tolist()),
                         Accessor(bufferView=1, componentType=5125, count=F.size, type="SCALAR")],
              bufferViews=[BufferView(buffer=0, byteOffset=0, byteLength=len(vb), target=34962),
                           BufferView(buffer=0, byteOffset=len(vb), byteLength=len(fb), target=34963)],
              buffers=[Buffer(byteLength=len(vb) + len(fb))])
    g.set_binary_blob(vb + fb); g.save_binary(V3 + name + "_col.glb")
    return len(F)

class ColMesh:
    """the collider being built (positions + triangles)"""
    def __init__(s): s.V = []; s.F = []; s.n = 0
    def add(s, V, F):
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V); s.F.append(np.asarray(F, np.int64).reshape(-1, 3) + s.n); s.n += len(V)
    def add_geo(s, geo, mats=None):
        V, F = geo.tris(mats); s.add(V, F)
    def arrays(s): return np.concatenate(s.V), np.concatenate(s.F)

def slab(cm, top_ring, thick, close=True):
    """a closed solid under a flat-topped outline (top ring, CCW from above): top, bottom and side walls"""
    top = np.asarray(top_ring, float); bot = top - [0, thick, 0]; n = len(top)
    c_t, c_b = top.mean(0), bot.mean(0)
    V = np.concatenate([top, bot, [c_t, c_b]]); F = []
    for j in range(n):
        k = (j + 1) % n
        F += [[2 * n, k, j], [2 * n + 1, n + j, n + k], [j, k, n + k], [j, n + k, n + j]]
    cm.add(V, F)

def save_meta(name, d):
    json.dump(d, open(V3 + name + ".json", "w"), indent=1, default=float)
