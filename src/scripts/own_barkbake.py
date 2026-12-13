"""v11d BARK REPAINT - the tree's three big Meshy pieces (trunk_base_e, trunk_mid_e, crown_fork_e) had a patchwork texture:
where a patch was mostly gold vein or cyan glow and got stretched over a big area it showed as flat brown blotches and flat
unshaded cyan shards (the owner: "unfinished ... a lot of brown spots").  This repaints their base-colour + emissive textures
IN THEIR OWN UV LAYOUT (meshes untouched) with bark generated in WORLD space - so it is seamless across patches and across the
three models, and the same density everywhere:
  navy / indigo fibrous bark (strands running up the tree), a slow purple variation, crevice shadow baked from the mesh
  (ray-traced ambient occlusion), thin gold veins, sparse thin glowing cyan cracks and small glowing lichen spots.
The old normal map is kept at half strength.  Run with bvenv (mathutils + scipy):
  bvenv/bin/python own_barkbake.py [trunk_base_e trunk_mid_e crown_fork_e] [--res 4096] [--preview]
Run own_uvfix.py FIRST (it restores the models' correct atlas from the *_d originals; the bake paints into that atlas)."""
import sys, os, io, json, math, shutil, time
import numpy as np, pygltflib
from PIL import Image
from scipy import ndimage
import bpy  # noqa  (mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

V3 = "/home/claude/ng/meshy/v3/"; BAK = "/home/claude/ng/bak/"
CITY = json.load(open("/home/claude/ng/meshy/city.json"))
SUFFIX = sys.argv[sys.argv.index("--suffix") + 1] if "--suffix" in sys.argv else ""
RES = int(sys.argv[sys.argv.index("--res") + 1]) if "--res" in sys.argv else 4096

def place(name):
    for it in CITY["items"]:
        if it["f"] == name: t = it["t"][0]; break
    else: raise SystemExit("no placement for " + name)
    x, y, z, rx, ry, rz, sx, sy, sz = t
    c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    assert abs(rx) < 1e-6 and abs(rz) < 1e-6
    return R @ np.diag([sx, sy, sz]), np.array([x, y, z])

def attr(g, blob, i, comps):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 4 * comps
    raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 4 * comps, (bv.byteOffset or 0) + (a.byteOffset or 0))
    return np.lib.stride_tricks.as_strided(raw, (a.count, 4 * comps), (st, 1)).copy().view(np.float32).reshape(-1, comps).astype(np.float64)

# ------------------------------------------------------------------ smooth tileable 3D noise, sampled fast
RNG = np.random.default_rng(7)
VOL = [ndimage.gaussian_filter(RNG.random((64, 64, 64)).astype(np.float32), 1.6, mode="wrap") for _ in range(4)]
for k in range(4): VOL[k] = (VOL[k] - VOL[k].mean()) / (VOL[k].std() * 3.2) + 0.5          # ~0..1
def noise(p, k=0):
    """p (n,3) in 'noise cells' (one cell = one smoothed voxel); trilinear, wraps every 64"""
    return ndimage.map_coordinates(VOL[k], [p[:, 0] % 64, p[:, 1] % 64, p[:, 2] % 64], order=1, mode="grid-wrap")
def fbm(p, k=0, oct=4, lac=2.03, gain=0.5):
    s, a, tot = 1.0, 1.0, 0.0; out = np.zeros(len(p), np.float32)
    for o in range(oct):
        out += a * noise(p * s + o * 17.3, (k + o) % 4); tot += a; s *= lac; a *= gain
    return out / tot
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def bark(P, N, ao):
    """world points P (n,3) metres, normals N, occlusion ao 0..1 -> base colour (n,3), emissive (n,3), both 0..1"""
    # strands running up the tree: noise squashed sideways, long vertically
    st = fbm(P * [1 / 1.1, 1 / 7.0, 1 / 1.1], 0, 4)
    fine = fbm(P * [1 / 0.45, 1 / 2.4, 1 / 0.45], 1, 3)
    ridge = 1 - np.abs(st - 0.5) * 3.2                   # 1 on a strand's crest, 0 in the furrow
    ridge = np.clip(ridge, 0, 1) ** 1.3
    big = fbm(P / 22.0, 2, 3)
    mid = fbm(P / 5.0, 3, 3)
    navy_d = np.array([0.026, 0.030, 0.100]); navy = np.array([0.105, 0.125, 0.330]); indigo = np.array([0.175, 0.100, 0.345])
    teal = np.array([0.05, 0.13, 0.22])
    t = np.clip(0.12 + 0.95 * ridge * (0.65 + 0.7 * fine), 0, 1)
    C = navy_d + (navy - navy_d) * t[:, None]
    C = C + (indigo - C) * (sstep(0.45, 0.75, big) * 0.55)[:, None]
    C = C + (teal - C) * (sstep(0.55, 0.8, mid) * sstep(0.2, 0.9, N[:, 1]) * 0.35)[:, None]   # a teal-ish bloom on the upper sides
    # thin gold veins (sparse)
    v = fbm(P / 7.0 + 31.0, 1, 3)
    vline = 1 - sstep(0.0, 0.011, np.abs(v - 0.5))
    vmask = sstep(0.56, 0.66, fbm(P / 26.0 + 7.0, 2, 2))
    gold = (vline * vmask)
    C = C + (np.array([0.62, 0.40, 0.13]) - C) * (gold * 0.85)[:, None]
    # glowing cyan cracks (sparse, thin) + small lichen spots
    cr = fbm(P / 9.0 + 53.0, 3, 3)
    cline = 1 - sstep(0.0, 0.014, np.abs(cr - 0.5))
    cmask = sstep(0.50, 0.62, fbm(P / 30.0 + 91.0, 0, 2))
    crack = cline * cmask
    sp = fbm(P / 0.5 + 13.0, 2, 2)                       # (2-octave fbm: 99th percentile ~1.02)
    spot = sstep(1.02, 1.07, sp) * sstep(0.55, 0.68, fbm(P / 14.0 + 3.0, 1, 2)) * sstep(-0.2, 0.5, N[:, 1])
    cyan = np.array([0.30, 0.86, 0.95])
    C = C + (cyan - C) * np.clip(crack * 0.9 + spot * 0.75, 0, 1)[:, None]
    occ = np.clip(ao, 0, 1) ** 1.25
    C = C * (0.42 + 0.58 * occ)[:, None] * (0.85 + 0.3 * fine)[:, None]
    E = cyan[None, :] * np.clip(crack * 1.0 + spot * 0.8, 0, 1)[:, None] + np.array([0.55, 0.33, 0.08])[None, :] * (gold * 0.35)[:, None]
    return np.clip(C, 0, 1), np.clip(E * (0.5 + 0.5 * occ)[:, None], 0, 1)

def vertex_ao(Pw, Nw, F, rays=14, dist=9.0):
    bvh = BVHTree.FromPolygons([Vector(p) for p in Pw], F.tolist(), epsilon=0.0)
    k = np.arange(rays) + 0.5; ph = k * 2.399963; cz = np.sqrt(1 - k / rays); sz = np.sqrt(k / rays)
    H = np.column_stack([np.cos(ph) * sz, np.sin(ph) * sz, cz])
    ao = np.ones(len(Pw), np.float32)
    for i in range(len(Pw)):
        n = Nw[i]; a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0]); t1 = np.cross(n, a); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
        o = Vector(Pw[i] + n * 0.05); hit = 0.0
        for hx, hy, hz in H:
            d = t1 * hx + t2 * hy + n * hz
            loc, _, _, dd = bvh.ray_cast(o, Vector(d), dist)
            if loc is not None: hit += 1.0 - dd / dist * 0.6
        ao[i] = 1.0 - hit / rays
    return ao

def raster(UV, F, res):
    """per texel: triangle id (-1 none) + barycentrics.  Pass 1: texels whose centre is inside a triangle.  Pass 2
    (conservative): every still-empty texel within 1.2 px of a triangle takes that triangle (barycentrics clamped) - so thin
    sliver triangles that cover no texel centre still get their OWN colour, and bilinear/mip sampling at island edges reads
    the right bark.  UVs past the edge wrap (as the game's repeat sampler does)."""
    tid = np.full((res, res), -1, np.int32); bu = np.zeros((res, res), np.float32); bv = np.zeros((res, res), np.float32)
    X = UV[:, 0] * res - 0.5; Y = UV[:, 1] * res - 0.5
    for pas in (1, 2):
        pad = 0 if pas == 1 else 2
        for f, (a, b, c) in enumerate(F):
            xa, ya, xb, yb, xc, yc = X[a], Y[a], X[b], Y[b], X[c], Y[c]
            x0 = int(math.floor(min(xa, xb, xc))) - pad; x1 = int(math.ceil(max(xa, xb, xc))) + pad
            y0 = int(math.floor(min(ya, yb, yc))) - pad; y1 = int(math.ceil(max(ya, yb, yc))) + pad
            if x1 - x0 > res or y1 - y0 > res: continue
            den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
            if abs(den) < 1e-12:
                if pas == 1: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))      # a degenerate (zero-area) one: its texels
                l1 = np.full(gx.shape, 1 / 3.0); l2 = np.full(gx.shape, 1 / 3.0); m = np.ones(gx.shape, bool)
            else:
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                l1 = ((yb - yc) * (gx - xc) + (xc - xb) * (gy - yc)) / den
                l2 = ((yc - ya) * (gx - xc) + (xa - xc) * (gy - yc)) / den
                l3 = 1 - l1 - l2
                if pas == 1:
                    m = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
                else:
                    A2 = abs(den)          # twice the area in px^2; altitude from vertex i = A2 / opposite edge length
                    ea = math.hypot(xb - xc, yb - yc); eb = math.hypot(xc - xa, yc - ya); ec = math.hypot(xa - xb, ya - yb)
                    d = np.minimum(np.minimum(l1 * A2 / max(ea, 1e-9), l2 * A2 / max(eb, 1e-9)), l3 * A2 / max(ec, 1e-9))
                    m = d >= -1.2
                    s_ = np.clip(l1, 0, 1) + np.clip(l2, 0, 1) + np.clip(l3, 0, 1) + 1e-9
                    l1 = np.clip(l1, 0, 1) / s_; l2 = np.clip(l2, 0, 1) / s_
            if not m.any(): continue
            yy = gy[m] % res; xx = gx[m] % res
            if pas == 2:
                free = tid[yy, xx] < 0
                yy, xx = yy[free], xx[free]; l1m, l2m = l1[m][free], l2[m][free]
            else: l1m, l2m = l1[m], l2[m]
            tid[yy, xx] = f; bu[yy, xx] = l1m; bv[yy, xx] = l2m
    return tid, bu, bv

def rebuild_glb(g, blob, replace):
    """new binary blob with some bufferViews' bytes replaced (image views), offsets re-laid, 4-byte aligned"""
    out = bytearray()
    for i, bvw in enumerate(g.bufferViews):
        data = replace.get(i, bytes(blob[(bvw.byteOffset or 0):(bvw.byteOffset or 0) + bvw.byteLength]))
        while len(out) % 4: out.append(0)
        bvw.byteOffset = len(out); bvw.byteLength = len(data); out += data
    g.buffers[0].byteLength = len(out); g.set_binary_blob(bytes(out))

def jpg(arr, q=90):
    b = io.BytesIO(); Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)).save(b, "JPEG", quality=q, optimize=False); return b.getvalue()

def unwrap(P, F):
    """Blender Smart UV Project of the WELDED mesh (the old patch seams split it into thousands of loose bits), islands packed
    tight (concave); returns per-corner UVs (nF,3,2) in glTF orientation (v down).  Texel density is even (+-20 %)."""
    _, w = np.unique(np.round(P * 1e5).astype(np.int64), axis=0, return_inverse=True); w = w.reshape(-1)
    Pw_ = np.zeros((w.max() + 1, 3)); Pw_[w] = P; Fw = w[F]
    ok = ~((Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 0] == Fw[:, 2]))      # collapsed faces hang the unwrap
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("t"); me.from_pydata(Pw_.tolist(), [], Fw[ok].tolist()); me.update()
    ob = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin=0.001, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv_ok = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv_ok); uv_ok = uv_ok.reshape(-1, 3, 2)
    uv = np.zeros((len(F), 3, 2)); uv[ok] = uv_ok; uv[~ok] = 0.0005          # (zero-area faces: any texel)
    uv[..., 1] = 1.0 - uv[..., 1]
    return uv

def write_glb(path, g0, blob0, P, N, T0, UA, F, base_jpg, emis_jpg):
    """a fresh GLB: POSITION, NORMAL, TEXCOORD_0 = the old tiling coords (bark normal map, its transform kept),
    TEXCOORD_1 = the new atlas (base colour + emissive, no transform)"""
    m0 = g0.materials[0]
    def img_bytes(i):
        bvw = g0.bufferViews[g0.images[i].bufferView]; return bytes(blob0[(bvw.byteOffset or 0):(bvw.byteOffset or 0) + bvw.byteLength])
    nimg = g0.textures[m0.normalTexture.index].source
    data = bytearray(); views = []; accs = []
    def add(arr, target=None, comp=5126, typ="VEC3", minmax=False):
        while len(data) % 4: data.append(0)
        b = arr.tobytes(); views.append(pygltflib.BufferView(buffer=0, byteOffset=len(data), byteLength=len(b), target=target)); data.extend(b)
        a = pygltflib.Accessor(bufferView=len(views) - 1, componentType=comp, count=len(arr), type=typ)
        if minmax: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    iP = add(P.astype(np.float32), 34962, minmax=True); iN = add(N.astype(np.float32), 34962)
    iT0 = add(T0.astype(np.float32), 34962, typ="VEC2"); iUA = add(UA.astype(np.float32), 34962, typ="VEC2")
    iF = add(F.astype(np.uint32).reshape(-1), 34963, comp=5125, typ="SCALAR")
    imgs = []
    for b in (base_jpg, emis_jpg, img_bytes(nimg)):
        while len(data) % 4: data.append(0)
        views.append(pygltflib.BufferView(buffer=0, byteOffset=len(data), byteLength=len(b))); data.extend(b)
        imgs.append(pygltflib.Image(bufferView=len(views) - 1, mimeType="image/jpeg" if b[:2] == b"\xff\xd8" else "image/png"))
    ntr = (m0.normalTexture.extensions or {}).get("KHR_texture_transform")
    mat = pygltflib.Material(name="bark", pbrMetallicRoughness=pygltflib.PbrMetallicRoughness(
        baseColorTexture=pygltflib.TextureInfo(index=0, texCoord=1), metallicFactor=0.0, roughnessFactor=0.86),
        emissiveTexture=pygltflib.TextureInfo(index=1, texCoord=1), emissiveFactor=[1.0, 1.0, 1.0],
        normalTexture=pygltflib.NormalMaterialTexture(index=2, texCoord=0, scale=1.0, extensions={"KHR_texture_transform": ntr} if ntr else {}))
    g = pygltflib.GLTF2(asset=pygltflib.Asset(version="2.0", generator="own_barkbake"), scene=0, scenes=[pygltflib.Scene(nodes=[0])],
        nodes=[pygltflib.Node(mesh=0)], meshes=[pygltflib.Mesh(primitives=[pygltflib.Primitive(
            attributes=pygltflib.Attributes(POSITION=iP, NORMAL=iN, TEXCOORD_0=iT0, TEXCOORD_1=iUA), indices=iF, material=0)])],
        materials=[mat], textures=[pygltflib.Texture(sampler=0, source=k) for k in range(3)],
        samplers=[pygltflib.Sampler(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)],
        images=imgs, accessors=accs, bufferViews=views, buffers=[pygltflib.Buffer(byteLength=len(data))],
        extensionsUsed=["KHR_texture_transform"] if ntr else [])
    g.set_binary_blob(bytes(data)); g.save(path)

def atlas_uv(g, blob, pr):
    ti = g.materials[pr.material].pbrMetallicRoughness.baseColorTexture
    UV = attr(g, blob, getattr(pr.attributes, "TEXCOORD_%d" % (ti.texCoord or 0)), 2)
    tt = (ti.extensions or {}).get("KHR_texture_transform")
    return (UV * tt.get("scale", [1, 1]) + tt.get("offset", [0, 0])) if tt else UV

def bake(name):
    """unwrap a fresh atlas (Blender Smart UV, welded, tight pack) and paint the bark into it; the tiling bark normal map keeps
    its own UVs.  (The Meshy atlas in every copy we have is quantized to a ~120-texel grid - 96 % of its triangles have
    zero texture area - so it cannot be painted into.)"""
    t0 = time.time()
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); blob = g.binary_blob(); pr = g.meshes[0].primitives[0]
    if g.materials[pr.material].name == "bark": raise SystemExit(name + " is already baked - run own_uvfix.py first")
    P = attr(g, blob, pr.attributes.POSITION, 3); N = attr(g, blob, pr.attributes.NORMAL, 3); T0 = attr(g, blob, pr.attributes.TEXCOORD_0, 2)
    ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
    F = np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
    M, T = place(name)
    Pw = P @ M.T + T; Nw = N @ np.linalg.inv(M); Nw /= np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-12
    print(name, "verts", len(P), "tris", len(F)); sys.stdout.flush()
    cuv = unwrap(P, F)
    key = np.column_stack([F.reshape(-1), np.round(cuv.reshape(-1, 2) * 2 ** 20).astype(np.int64)])
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    src = F.reshape(-1)[first]; UA = cuv.reshape(-1, 2)[first]; F2 = inv.reshape(-1, 3)
    print("  unwrap %.0fs  verts %d -> %d" % (time.time() - t0, len(P), len(src))); sys.stdout.flush()
    ao = vertex_ao(Pw, Nw, F); print("  ao %.0fs" % (time.time() - t0)); sys.stdout.flush()
    tid, bu, bv = raster(UA, F2, RES); print("  raster %.0fs  covered %.1f%%" % (time.time() - t0, 100 * (tid >= 0).mean())); sys.stdout.flush()
    _, (iy, ix) = ndimage.distance_transform_edt(tid < 0, return_indices=True)
    tid = tid[iy, ix]; bu = bu[iy, ix]; bv = bv[iy, ix]; del iy, ix
    Fo = src[F2]
    base = np.zeros((RES, RES, 3), np.float32); emis = np.zeros((RES, RES, 3), np.float32)
    rows = 256
    for r0 in range(0, RES, rows):
        t_ = tid[r0:r0 + rows].reshape(-1); a_ = bu[r0:r0 + rows].reshape(-1, 1); b_ = bv[r0:r0 + rows].reshape(-1, 1); c_ = 1 - a_ - b_
        fa, fb, fc = Fo[t_, 0], Fo[t_, 1], Fo[t_, 2]
        Pp = Pw[fa] * a_ + Pw[fb] * b_ + Pw[fc] * c_
        Np = Nw[fa] * a_ + Nw[fb] * b_ + Nw[fc] * c_; Np /= np.linalg.norm(Np, axis=1, keepdims=True) + 1e-12
        Ap = ao[fa] * a_[:, 0] + ao[fb] * b_[:, 0] + ao[fc] * c_[:, 0]
        Cb, Ce = bark(Pp, Np, Ap)
        base[r0:r0 + rows] = Cb.reshape(-1, RES, 3); emis[r0:r0 + rows] = Ce.reshape(-1, RES, 3)
    print("  paint %.0fs" % (time.time() - t0)); sys.stdout.flush()
    write_glb(V3 + name + SUFFIX + ".glb", g, blob, P[src], N[src], T0[src], UA, F2, jpg(base, 90), jpg(emis, 88))
    print("  wrote %s  %.0fs" % (name + SUFFIX, time.time() - t0))

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit() and a != SUFFIX] or ["trunk_base_e", "trunk_mid_e", "crown_fork_e"]
    for n in names: bake(n)
