"""v11h ENTERABLE POD HOUSES (owner: "make these little houses slightly larger and open up the front door ... so nightglyders
could glide into them and actually stay in them and sleep in there").  The Meshy pod keeps its look outside; we
  1. cut a big round-topped DOORWAY out of its front (where its little door was) -> own_pod_shell (same material/textures)
  2. line the inside: a woven-bark wall, a plank floor at the door sill, a glowing vine spiral, a hanging seed lantern,
     a round NEST BED with a quilt and pillows at the back, a rug, and a carved rim with a cyan glow round the doorway -> own_pod_in
  3. a new solid (own_pod_col): floor, the walls (with the doorway left open), the roof, the bowl underneath, the stalk on top
     and the little porch in front of the door - every piece a closed solid.
Pod frame (the Meshy model's): hangs from y 0 (top of its stalk) down to y -1.9; the door faces +z.  The page places each pod
at scale POD_S (bigger than before: 10 instead of ~7) and turns its door toward the trunk, so you see it as you walk out.
usage: bvenv/bin/python own_podhouse.py"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
import pygltflib
V3D = "/home/claude/ng/meshy/v3/"
POD_S = 10.0
YF, YT = -1.47, -0.86                 # floor (the door sill) and where the room's roof closes
DX, DY0, DY1 = 0.16, YF - 0.03, -1.08 # doorway: half width, bottom, top (a round top)

def door_in(x, y):
    """inside the doorway outline (seen from the front): a rectangle with a round (elliptic) top"""
    yc = DY1 - DX * 1.1
    if y < DY0 or abs(x) > DX: return False
    if y <= yc: return True
    return (x / DX) ** 2 + ((y - yc) / (DY1 - yc)) ** 2 <= 1.0

# ------------------------------------------------------------------ 1. the shell: drop the triangles in the doorway
g = pygltflib.GLTF2().load(V3D + "pod_house.glb"); blob = bytearray(g.binary_blob())
pr = g.meshes[0].primitives[0]
a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 12
raw = np.frombuffer(bytes(blob), np.uint8, st * (a.count - 1) + 12, (bv.byteOffset or 0) + (a.byteOffset or 0))
P = np.lib.stride_tricks.as_strided(raw, (a.count, 12), (st, 1)).copy().view(np.float32).reshape(-1, 3).astype(np.float64)
ai = g.accessors[pr.indices]; bvi = g.bufferViews[ai.bufferView]
dt = {5125: np.uint32, 5123: np.uint16}[ai.componentType]
I = np.frombuffer(bytes(blob), dt, ai.count, (bvi.byteOffset or 0) + (ai.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
TRI = P[I]
cen = TRI.mean(1)
cut = np.array([c[2] > 0.1 and door_in(c[0], c[1]) for c in cen])
print("shell: cutting", int(cut.sum()), "of", len(I), "triangles for the doorway")

def ray_hits(o, d, T):
    """distance along d from o to the nearest triangle of T (Moller-Trumbore, both sides), or inf"""
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    tv = o - T[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
    return t[m].min() if m.any() else np.inf

# the inside's shape: from the pod's axis, how far out is the shell at each height / direction (before the cut)
NY, NA = 16, 36
ys = np.linspace(YF - 0.03, YT, NY); angs = np.linspace(0, 2 * math.pi, NA, endpoint=False)
R = np.zeros((NY, NA))
for i, y in enumerate(ys):
    near = TRI[(TRI[:, :, 1].max(1) > y - 0.08) & (TRI[:, :, 1].min(1) < y + 0.08)]
    for j, t in enumerate(angs):
        R[i, j] = ray_hits(np.array([0.0, y, 0.0]), np.array([math.sin(t), 0.0, math.cos(t)]), near)
R = np.minimum(R, np.percentile(R[np.isfinite(R)], 95))
for _ in range(2): R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4       # smooth round the wall (no spiky lining)
LIN = R * 0.84                                                                    # the lining sits 16 % inside the shell
print("inside radius at the floor %.2f, mid %.2f, top %.2f (pod units; x%.0f = metres)" % (LIN[0].mean(), LIN[NY // 2].mean(), LIN[-1].mean(), POD_S))
# where the doorway rim runs (on the shell, before the cut)
rim = []
for t in np.linspace(0, 1, 60):
    L = 2 * (DY1 - DY0) + 2 * DX; s = t * (2 * (DY1 - DX * 1.1 - DY0) + math.pi * DX + 2 * DX)
    yc = DY1 - DX * 1.1
    seg1 = yc - DY0; arc = math.pi * DX; seg2 = seg1; bot = 2 * DX
    if s < seg1: x, y = DX, DY0 + s
    elif s < seg1 + arc: th = (s - seg1) / DX; x, y = DX * math.cos(th), yc + (DY1 - yc) * math.sin(th)
    elif s < seg1 + arc + seg2: x, y = -DX, yc - (s - seg1 - arc)
    else: x, y = -DX + (s - seg1 - arc - seg2), DY0
    near = TRI[(np.abs(cen[:, 0] - x) < 0.1) & (np.abs(cen[:, 1] - y) < 0.1)]
    z = ray_hits(np.array([x, y, 0.0]), np.array([0.0, 0.0, 1.0]), near)
    rim.append((x, y, (z if np.isfinite(z) else 0.4) * 0.93))
rim = np.array(rim)

keep = I[~cut]
newidx = keep.astype(np.uint32).reshape(-1).tobytes()
while len(blob) % 4: blob.append(0)
off = len(blob); blob.extend(newidx)
g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=off, byteLength=len(newidx), target=34963))
g.accessors.append(pygltflib.Accessor(bufferView=len(g.bufferViews) - 1, componentType=5125, count=keep.size, type="SCALAR"))
pr.indices = len(g.accessors) - 1
g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3D + "own_pod_shell.glb")

# ------------------------------------------------------------------ 2. the inside (Blender parts -> own_lib GLB)
import bpy, bmesh
from own_props import obj, reset, V3, lathe, tube, MATS as PMATS
import own_kit as KIT
from own_lib import Geo, MATS, write_visual, write_col, ColMesh
from own_poly import prism
import own_bounce                                       # (shcap / shstem / shgill materials)
MATS.update(PMATS)
MATS.update({"podwall": dict(base="own_bark_c", normal="own_bark_n", emis="own_bark_e", tint=(0.78, 0.76, 0.95), glow=(1, 1, 1), strength=1.1, rough=0.85, ns=1.0)})
reset()
def lining():
    bm = bmesh.new(); vs = [[bm.verts.new(V3(LIN[i, j] * math.sin(angs[j]), ys[i], LIN[i, j] * math.cos(angs[j]))) for j in range(NA)] for i in range(NY)]
    apex = bm.verts.new(V3(0, YT + 0.05, 0))
    for i in range(NY - 1):
        for j in range(NA):
            j1 = (j + 1) % NA
            c = [(LIN[i, j] + LIN[i + 1, j1]) / 2 * math.sin((angs[j] + angs[j1] + (2 * math.pi if j1 == 0 else 0)) / 2), (ys[i] + ys[i + 1]) / 2]
            cz = (LIN[i, j] + LIN[i + 1, j1]) / 2 * math.cos((angs[j] + angs[j1] + (2 * math.pi if j1 == 0 else 0)) / 2)
            if cz > 0.05 and door_in(c[0], c[1]): continue
            bm.faces.new([vs[i][j], vs[i + 1][j], vs[i + 1][j1], vs[i][j1]])          # (faces the axis)
    for j in range(NA): bm.faces.new([vs[-1][j], apex, vs[-1][(j + 1) % NA]])
    return bm
obj("lining", lining(), "podwall", (0, 1, 0), 0.3, smooth=50)
# the floor: planks across the room, tucked under the wall
fl = [(0, YF + 0.004), (LIN[0].max() + 0.03, YF + 0.004), (LIN[0].max() + 0.03, YF - 0.03), (0, YF - 0.03)]
obj("floor", lathe(fl, 36), "plank", (1, 0, 0), 0.4, smooth=20)
# the doorway rim: a carved round rail with a cyan glow strip just inside it
obj("rim", tube([tuple(p) for p in rim], 0.034, 8, cap=True), "wood", (1, 0, 0), 0.3, smooth=60)
obj("rim_glow", tube([tuple(p + [0, 0, -0.03]) for p in rim], 0.012, 6, cap=True), "glow_cyan", (1, 0, 0), 0.3, smooth=60)
# a porch board in front of the doorway (so you can land, then walk in)
obj("porch", lathe([(0, YF + 0.004), (0.17, YF + 0.004), (0.18, YF - 0.02), (0.15, YF - 0.05), (0, YF - 0.05)], 20, c=(0, 0, rim[:, 2].max() + 0.06), sx=1.25, sz=0.75), "plank", (1, 0, 0), 0.4, smooth=30)
# glowing vines spiralling up the wall (they light the room)
for k, ph in enumerate((0.6, 2.7, 4.6)):
    path = []
    for t in np.linspace(0, 1, 40):
        y = YF + 0.06 + t * (YT - YF - 0.1); a_ = ph + t * 3.6
        i = min(NY - 1, int((y - ys[0]) / (ys[1] - ys[0]))); j = int((a_ % (2 * math.pi)) / (2 * math.pi) * NA) % NA
        rr = LIN[i, j] - 0.012
        if math.cos(a_) * rr > 0.05 and door_in(math.sin(a_) * rr, y): continue
        path.append((rr * math.sin(a_), y, rr * math.cos(a_)))
    for seg in np.split(np.array(path), np.where(np.linalg.norm(np.diff(np.array(path), axis=0), axis=1) > 0.06)[0] + 1):
        if len(seg) > 2: obj("vine", tube([tuple(p) for p in seg], 0.007, 5, cap=True), "glow_cyan" if k != 1 else "glow_violet", (0, 1, 0), 0.3, smooth=60)
# a seed lantern hanging from the roof
obj("chain", tube([(0, YT + 0.02, 0), (0, -1.08, 0)], 0.004, 4), "rope", (0, 1, 0), 0.3)
obj("lantern", lathe([(0, -1.17), (0.035, -1.15), (0.05, -1.12), (0.045, -1.09), (0.02, -1.075), (0, -1.07)], 12), "bulb_glow", (0, 1, 0), 0.3, smooth=80)
obj("lantern_cap", lathe([(0, -1.06), (0.03, -1.065), (0.055, -1.085), (0.05, -1.09), (0, -1.08)], 12), "shcapt", (0, 1, 0), 0.3, smooth=70)
# the NEST BED at the back: a woven ring, a soft quilt dome, two pillows
bz = -0.17
for k in range(3):
    ring = [(0.135 * math.sin(t) + 0.004 * math.sin(7 * t + k), YF + 0.022 + 0.012 * k, bz + 0.1 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 41)]
    obj("nest", tube(ring, 0.016, 6, cap=False), "wood_dk" if k % 2 else "wood", (1, 0, 0), 0.2, smooth=60)
obj("quilt", lathe([(0, YF + 0.05), (0.08, YF + 0.047), (0.12, YF + 0.035), (0.128, YF + 0.012), (0, YF + 0.012)], 24, c=(0, 0, bz), sx=1.0, sz=0.74), "quilt", (1, 0, 0), 0.2, smooth=70)
for dx in (-0.05, 0.05):
    obj("pillow", lathe([(0, YF + 0.075), (0.028, YF + 0.07), (0.04, YF + 0.055), (0.035, YF + 0.045), (0, YF + 0.045)], 12, c=(dx, 0, bz - 0.055), sx=1.2, sz=0.7), "linen", (1, 0, 0), 0.2, smooth=80)
# a round rug in the middle
obj("rug", lathe([(0, YF + 0.006), (0.1, YF + 0.006), (0.105, YF + 0.004), (0, YF + 0.004)], 28, c=(0, 0, 0.06)), "rugm", (1, 0, 0), 0.22, smooth=30)
# little glowing mushrooms by the bed
for a_, rr in ((2.3, 0.28), (3.9, 0.27), (1.4, 0.3)):
    x, z = rr * math.sin(a_), rr * math.cos(a_)
    obj("ms_stem", lathe([(0, YF), (0.008, YF), (0.006, YF + 0.03), (0, YF + 0.03)], 7, c=(x, 0, z)), "shstem", (0, 1, 0), 0.1, smooth=70)
    obj("ms_cap", lathe([(0, YF + 0.043), (0.014, YF + 0.04), (0.022, YF + 0.03), (0, YF + 0.03)], 10, c=(x, 0, z)), "shcap", (0, 1, 0), 0.1, smooth=70)
geo = Geo()
for m, (Vv, N, UV, Fc) in KIT.parts_geo().items(): geo.add(m, Vv, N, UV, Fc)
write_visual("own_pod_in", geo)
print("own_pod_in", geo.count(), "tris")

# ------------------------------------------------------------------ 3. the solid
from shapely.geometry import Point, Polygon, box as sbox
cm = ColMesh()
def hexa(p):   # 8 corners (bottom 4, top 4) -> closed outward box
    F = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
    P_ = np.array(p, float); c = P_.mean(0)
    fn = [np.cross(P_[f[1]] - P_[f[0]], P_[f[2]] - P_[f[0]]) @ (P_[f].mean(0) - c) for f in F]
    F = [f if s > 0 else f[::-1] for f, s in zip(F, fn)]
    cm.add(P_, F)
prism(cm, Point(0, 0).buffer(LIN[0].max() + 0.02, 6), YF, 0.07)                    # the floor
prism(cm, sbox(-DX - 0.03, 0.0, DX + 0.03, float(rim[:, 2].max()) + 0.1), YF, 0.07)  # ... out through the doorway to the porch
prism(cm, Point(0, 0.0).buffer(0.17, 6).intersection(sbox(-0.3, 0.0, 0.3, 0.3)).buffer(0), YF, 0.05) if False else None
# porch (in front of the door, the pod frame's +z): a flattened disc
porch = Point(0, rim[:, 2].max() + 0.06).buffer(0.17, 6)
from shapely import affinity
porch = affinity.scale(porch, 1.25, 0.75)
prism(cm, Polygon([(x, -z) for x, z in porch.exterior.coords]) if False else Polygon([(x, z) for x, z in porch.exterior.coords]), YF, 0.05)
# walls: a ring of short thick blocks along the lining, the doorway left open
TH_ = 0.045
for i in range(0, NY - 1, 3):
    i1 = min(i + 3, NY - 1)
    for j in range(NA):
        j1 = (j + 1) % NA; t0, t1 = angs[j], angs[j] + 2 * math.pi / NA
        mx, my = (LIN[i, j] + LIN[i1, j]) / 2 * math.sin((t0 + t1) / 2), (ys[i] + ys[i1]) / 2
        mz = (LIN[i, j] + LIN[i1, j]) / 2 * math.cos((t0 + t1) / 2)
        if mz > 0.05 and (door_in(mx, my) or door_in(mx, ys[i] + 0.01) or door_in(mx, ys[i1] - 0.01)): continue
        pts = []
        for y_, ii in ((ys[i], i), (ys[i1], i1)):
            for rr in (0.0, TH_):
                pass
        b = []
        for ii, y_ in ((i, ys[i]), (i1, ys[i1])):
            r0 = min(LIN[ii, j], LIN[ii, j1])
            q = [(r0 * math.sin(t0), y_, r0 * math.cos(t0)), (r0 * math.sin(t1), y_, r0 * math.cos(t1)),
                 ((r0 + TH_) * math.sin(t1), y_, (r0 + TH_) * math.cos(t1)), ((r0 + TH_) * math.sin(t0), y_, (r0 + TH_) * math.cos(t0))]
            b.append(q)
        hexa(b[0] + b[1])
prism(cm, Point(0, 0).buffer(LIN[-1].max() + TH_, 6), YT + 0.06, 0.06)            # the roof
# the outside below the floor (the pod's bowl) and above the roof (its shoulders + stalk): stacked discs from the shell's size
for y0, y1, rr in ((-1.9, -1.78, 0.12), (-1.78, -1.66, 0.28), (-1.66, YF - 0.07, 0.4), (YT + 0.06, -0.72, 0.3), (-0.72, -0.55, 0.2), (-0.55, -0.02, 0.17)):
    prism(cm, Point(0, 0).buffer(rr, 6), y1, y1 - y0)
V, Fc = cm.arrays(); write_col("own_pod", V, Fc)
print("own_pod_col", len(Fc), "tris")
json.dump({"scale": POD_S, "floor": YF, "door": [DX, DY0, DY1], "porch_z": float(rim[:, 2].max() + 0.06), "bed_z": bz}, open(V3D + "own_pod.json", "w"), indent=1)
