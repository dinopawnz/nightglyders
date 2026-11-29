"""Polish: remove the loose bits that float off a model (stray shards, specks, broken-off leaf tips).
Works on meshy/v3/<name>_raw.glb in place (a backup is kept as <name>_raw_orig.glb).
usage: polish_raw.py -- [--dry] name ...
A piece is removed when it is not attached to the model's body and is small (< KEEP_FRAC of the biggest piece's area)."""
import bpy, bmesh, sys, os, shutil, numpy as np
from mathutils.kdtree import KDTree
V3 = "/home/claude/ng/meshy/v3/"
args = sys.argv[sys.argv.index("--") + 1:]
dry = "--dry" in args; names = [a for a in args if not a.startswith("--")]
KEEP_FRAC = float(os.environ.get("KEEP_FRAC", "0.02"))
for name in names:
    src = V3 + name + "_raw.glb"; bak = V3 + name + "_raw_orig.glb"
    if not os.path.exists(bak) and not dry: shutil.copy(src, bak)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=bak if os.path.exists(bak) else src)
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # pieces by POSITION (UV seams split vertices in the file; that is not a real break)
    key = {}; rep = []
    for v in bm.verts:
        k = tuple(np.round(np.array(v.co[:]), 5)); rep.append(key.setdefault(k, len(key)))
    parent = list(range(len(key)))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for f in bm.faces:
        ids = [rep[v.index] for v in f.verts]
        for i in ids[1:]:
            a, b = find(ids[0]), find(i)
            if a != b: parent[a] = b
    comp = {}
    for f in bm.faces: comp.setdefault(find(rep[f.verts[0].index]), []).append(f)
    area = {c: sum(f.calc_area() for f in fs) for c, fs in comp.items()}
    pts = {c: np.array([v.co[:] for f in fs for v in f.verts]) for c, fs in comp.items()}
    allp = np.concatenate(list(pts.values())); diag = np.linalg.norm(allp.max(0) - allp.min(0))
    GAP = float(os.environ.get("GAP", "0.012")) * diag
    # grow from the biggest piece: anything touching (within GAP of) what is kept is kept too; whatever is never
    # reached floats free in the air -> removed
    order = sorted(comp, key=lambda c: -area[c]); kept = {order[0]}; frontier = [order[0]]; rest = set(order[1:])
    while frontier:
        kd = KDTree(sum(len(pts[c]) for c in frontier))
        n = 0
        for c in frontier:
            for p_ in pts[c]: kd.insert(p_, n); n += 1
        kd.balance(); nxt = []
        for c in list(rest):
            if any(kd.find(p_)[2] < GAP for p_ in pts[c][::max(1, len(pts[c]) // 24)]) or any(kd.find(p_)[2] < GAP for p_ in pts[c]):
                kept.add(c); rest.discard(c); nxt.append(c)
        frontier = nxt
    # a free-floating piece that is big (a real part of the model, e.g. a separate lid) stays
    big = area[order[0]]
    drop = [c for c in rest if area[c] < KEEP_FRAC * big * 10]
    kill = [f for c in drop for f in comp[c]]
    print("POLISH %-16s pieces %5d  floating %4d  removed %4d (%d faces, %.2f%% of area)" % (
        name, len(comp), len(rest), len(drop), len(kill), 100 * sum(area[c] for c in drop) / sum(area.values())))
    if dry: continue
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data); bm.free()
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=src, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
                              export_image_format="AUTO", export_vertex_color="ACTIVE")
