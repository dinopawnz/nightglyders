"""Blender helpers for the NightGlyders build. All geometry is made in MML space (x, y up, z) and converted to
Blender (x, -z, y) on the way in, so the exported glTF (+Y up) lands exactly where the MML expects it."""
import bpy, bmesh, math, os, json
import numpy as np

TEX = "/home/claude/ng/tex/"
GLB = "/home/claude/ng/glb/"
L = json.load(open("/home/claude/ng/layout.json"))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_IMG = {}


def img(name, colour=True):
    key = (name, colour)
    if key not in _IMG:
        im = bpy.data.images.load(TEX + name, check_existing=True)
        if not colour:
            im.colorspace_settings.name = "Non-Color"
        _IMG[key] = im
    return _IMG[key]


_MAT = {}


def mat(name, base=None, normal=None, emis=None, color=(0.5, 0.5, 0.5), rough=0.85, metal=0.0, emis_color=None,
        emis_strength=1.0, alpha=None, double=False, nstrength=1.0, alpha_blend=False):
    """Principled material the glTF exporter understands. base/normal/emis = texture file names."""
    if name in _MAT:
        return _MAT[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if base:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(base)
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        if alpha:
            nt.links.new(t.outputs["Alpha"], p.inputs["Alpha"])
    else:
        p.inputs["Base Color"].default_value = (*color, 1)
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(normal, False)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstrength
        nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    if emis:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(emis)
        nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emis_strength
    elif emis_color:
        p.inputs["Emission Color"].default_value = (*emis_color, 1)
        p.inputs["Emission Strength"].default_value = emis_strength
    if alpha == "clip":
        m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
        try:
            m.surface_render_method = "DITHERED"
        except Exception:
            pass
        m.alpha_threshold = 0.5 if hasattr(m, "alpha_threshold") else None
    if alpha_blend:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    m.use_backface_culling = not double
    _MAT[name] = m
    return m


def to_bl(v):
    v = np.asarray(v, dtype=np.float64)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def mesh(name, verts, faces, uvs=None, material=None, smooth=True, mats=None, mat_idx=None, colors=None):
    """verts (N,3) MML space; faces list/array of index tuples (tris or quads, or mixed lists);
    uvs (N,2) per vertex OR list of per-loop uvs; colors (N,4) per vertex (exported as COLOR_0)."""
    verts = to_bl(verts)
    me = bpy.data.meshes.new(name)
    faces = [tuple(int(i) for i in f) for f in faces]
    me.from_pydata(verts.tolist(), [], faces)
    if uvs is not None:
        uvs = np.asarray(uvs, dtype=np.float64)
        uvl = me.uv_layers.new(name="UVMap")
        li = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get("vertex_index", li)
        uvl.data.foreach_set("uv", uvs[li].ravel())
    if colors is not None:
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        ca.data.foreach_set("color", np.asarray(colors, dtype=np.float64).ravel())
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    if mats:
        for m in mats:
            me.materials.append(m)
        if mat_idx is not None:
            me.polygons.foreach_set("material_index", list(mat_idx))
    elif material:
        me.materials.append(material)
    me.validate(clean_customdata=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


class MB:
    """accumulates geometry for one mesh object (one or more materials)"""

    def __init__(self):
        self.v, self.f, self.uv, self.mi, self.col = [], [], [], [], []
        self.n = 0

    def add(self, verts, faces, uvs=None, mi=0, col=None):
        verts = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
        self.v.append(verts)
        self.f.extend([tuple(int(i) + self.n for i in f) for f in faces])
        self.uv.append(np.zeros((len(verts), 2)) if uvs is None else np.asarray(uvs, dtype=np.float64).reshape(-1, 2))
        if col is None:
            col = (1, 1, 1, 1)
        col = np.asarray(col, dtype=np.float64)
        self.col.append(np.broadcast_to(col, (len(verts), 4)) if col.ndim == 1 else col.reshape(-1, 4))
        self.mi.extend([mi] * len(faces))
        self.n += len(verts)
        return self

    def build(self, name, mats, smooth=True, colors=False):
        if not self.v:
            return None
        V = np.concatenate(self.v); UV = np.concatenate(self.uv)
        C = np.concatenate(self.col) if colors else None
        return mesh(name, V, self.f, UV, mats=mats, mat_idx=self.mi, smooth=smooth, colors=C)


def grid_faces(nu, nv, wrap_u=False, skip=None):
    """quad faces for a (nv+1) x (nu+1) vertex grid indexed [j*(nu+1)+i]; skip(i,j)->True drops the quad"""
    F = []
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            if skip is not None and skip(i, j):
                continue
            F.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    return F


def frames(P):
    """parallel-transport frames along a polyline P (N,3): tangents T, normals N, binormals B"""
    P = np.asarray(P, dtype=np.float64)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.array([0, 1, 0.0])
    n0 = np.cross(T[0], up)
    if np.linalg.norm(n0) < 1e-3:
        n0 = np.cross(T[0], [1, 0, 0])
    n0 /= np.linalg.norm(n0)
    N = [n0]
    for k in range(1, len(P)):
        n = N[-1] - np.dot(N[-1], T[k]) * T[k]
        nn = np.linalg.norm(n)
        n = n / nn if nn > 1e-6 else N[-1]
        N.append(n)
    N = np.array(N); B = np.cross(T, N)
    return T, N, B


def tube(mb, P, radius, sides=12, mi=0, uv_scale=(1.0, 0.1), noise=0.0, flat_top=None, seed=0, cap_end=True, cap_start=False,
         twist=0.0, col=None, up_frame=False):
    """generalized cylinder along polyline P. radius: scalar, array (N,) or callable(t)->r ; optional radial noise.
    flat_top: (fraction) squash the cross-section top so a walkable surface faces +y. up_frame: orient frames so N is 'up'."""
    P = np.asarray(P, dtype=np.float64)
    n = len(P)
    T, Nn, Bn = frames(P)
    if up_frame:
        upv = np.array([0, 1.0, 0])
        Bn = np.cross(T, upv); Bn /= np.maximum(np.linalg.norm(Bn, axis=1, keepdims=True), 1e-6)
        Nn = np.cross(Bn, T)
    ts = np.linspace(0, 1, n)
    R = np.array([radius(t) for t in ts]) if callable(radius) else np.broadcast_to(np.asarray(radius, dtype=np.float64), (n,))
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * np.pi, 6)
    seglen = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    verts, uvs = [], []
    for k in range(n):
        for s in range(sides + 1):
            a = 2 * np.pi * s / sides + twist * ts[k]
            ca, sa = math.cos(a), math.sin(a)
            r = R[k]
            if noise:
                r *= 1 + noise * (0.5 * math.sin(3 * a + ph[0] + seglen[k] * 0.35) + 0.35 * math.sin(5 * a + ph[1] - seglen[k] * 0.6)
                                  + 0.25 * math.sin(2 * a + ph[2] + seglen[k] * 0.15))
            ox, oy = ca * r, sa * r
            if flat_top is not None and oy > r * flat_top:
                oy = r * flat_top + (oy - r * flat_top) * 0.25
            verts.append(P[k] + Nn[k] * oy + Bn[k] * ox)
            uvs.append((s / sides * uv_scale[0], seglen[k] * uv_scale[1]))
    W = sides + 1
    F = []
    for k in range(n - 1):
        for s in range(sides):
            F.append((k * W + s, (k + 1) * W + s, (k + 1) * W + s + 1, k * W + s + 1))
    verts = np.array(verts)
    base = mb.n
    mb.add(verts, F, uvs, mi, col)
    if cap_end:
        c = len(verts)
        mb.add([P[-1] + T[-1] * R[-1] * 0.3], [], [(0.5, 0.5)], mi, col)
        mb.f.extend([(base + (n - 1) * W + s, base + c, base + (n - 1) * W + s + 1) for s in range(sides)]); mb.mi.extend([mi] * sides)
    if cap_start:
        c = mb.n - base
        mb.add([P[0] - T[0] * R[0] * 0.3], [], [(0.5, 0.5)], mi, col)
        mb.f.extend([(base + s + 1, base + c, base + s) for s in range(sides)]); mb.mi.extend([mi] * sides)
    return verts


def bezier(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(lambda q: np.asarray(q, dtype=np.float64), (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def export(objs, name, colors=False):
    """select objs and export a .glb (Y up)"""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        if o:
            o.select_set(True)
    path = GLB + name + ".glb"
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
              export_image_format="AUTO", export_texcoords=True, export_normals=True, export_materials="EXPORT",
              export_extras=False, export_cameras=False, export_lights=False)
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE" if colors else "NONE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o)
    print(f"EXPORT {name}: {tris} tris, {os.path.getsize(path) / 1e6:.2f} MB")
    return path


def clear_scene():
    for o in list(bpy.context.scene.collection.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def polar(a_deg, r):
    a = math.radians(a_deg)
    return r * math.sin(a), r * math.cos(a)


def rb(y):
    return float(np.interp(y, [p[0] for p in L["RB_PTS"]], [p[1] for p in L["RB_PTS"]]))


def ri(y):
    return float(np.interp(y, [p[0] for p in L["RI_PTS"]], [p[1] for p in L["RI_PTS"]]))
