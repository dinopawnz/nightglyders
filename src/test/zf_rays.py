import sys, json, math; sys.argv=['x']; sys.path.insert(0,'/home/claude/ng/scripts')
import numpy as np
import sim
from sim import Scene, lvl_mat
TH = json.load(open('/home/claude/ng/meshy/v3/own_treehouse.json'))
V = Scene()
import pygltflib
def add_split(name):
    g = pygltflib.GLTF2().load('/home/claude/ng/meshy/v3/%s.glb' % name); blob = g.binary_blob()
    for pr in g.meshes[0].primitives:
        a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 12
        raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 12, (bv.byteOffset or 0) + (a.byteOffset or 0))
        Vv = np.lib.stride_tricks.as_strided(raw, (a.count, 12), (st, 1)).copy().view(np.float32).reshape(-1, 3).astype(float)
        ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
        Fv = np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
        V.V.append(Vv); V.F.append(Fv + V.n); V.tag += [name + "/" + g.materials[pr.material].name] * len(Fv); V.n += len(Vv)
add_split("own_treehouse"); add_split("own_sinkhole"); add_split("own_island")
for n in ("own_crown", "own_climb", "own_climb_top", "own_cave", "own_hollow"): V.add(n, np.eye(4), n)
for f, x, y, z, ry in TH["props"]: V.add(f, lvl_mat([x, y, z, 0, ry, 0, 1, 1, 1]), f)
V.build()
SOL = Scene()
for n_ in ("own_treehouse_col",): SOL.add(n_, np.eye(4), n_)
SOL.build()
def inside_solid(o):
    k = 0; p = np.array(o, float); d = np.array([0.0123, 1.0, 0.0071]); d /= np.linalg.norm(d)
    for _ in range(40):
        h = SOL.ray(p, d, 300)
        if h is None: break
        k += 1; p = h[0] + d * 1e-4
    return k % 2 == 1
rng = np.random.default_rng(3); pairs = {}; n = 0
F0 = 239.278
def region():
    k = rng.integers(0, 4)
    if k <= 1:   # in and round the treehouse
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(5, 40); return np.array([r * math.cos(a), F0 + rng.uniform(0.5, 45), r * math.sin(a)]), np.array([0, F0 + 15, 0]), 40
    if k == 2:   # the sinkhole
        return np.array([-28 + rng.uniform(-25, 25), rng.uniform(-80, 15), 165 + rng.uniform(-25, 25)]), np.array([-28, -20, 165]), 30
    a = rng.uniform(0, 2 * math.pi); r = rng.uniform(5, 30); y = rng.uniform(0, 238)   # the climb inside the trunk
    return np.array([r * math.cos(a), y, r * math.sin(a)]), np.array([0, y, 0]), 45
for _ in range(int(sys.argv_n) if hasattr(sys,'argv_n') else 60000):
    o, c, s = region(); tgt = c + rng.uniform(-s, s, 3); d = tgt - o; d /= np.linalg.norm(d)
    if inside_solid(o): continue
    h1 = V.ray(o, d, 200)
    if h1 is None: continue
    f = V.Fn[h1[2]]; tri = V.Vn[f]; fn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    if np.dot(fn, d) > 0: continue                 # the ray started inside something (a back face): not a view a player gets
    n += 1
    fn1 = fn / (np.linalg.norm(fn) + 1e-12)
    from mathutils import Vector as _V
    for loc_, nrm_, idx_, dist_ in V.bvh.find_nearest_range(_V(h1[0]), 0.0006):
        if idx_ == h1[2]: continue
        t3 = V.Vn[V.Fn[idx_]]; fo = np.cross(t3[1] - t3[0], t3[2] - t3[0]); fo /= np.linalg.norm(fo) + 1e-12
        if np.dot(fo, d) >= 0 or abs(np.dot(fo, fn1)) < 0.99: continue
        off = np.array(loc_) - h1[0]; lat = off - fo * np.dot(off, fo)
        if np.linalg.norm(lat) > 1e-5: continue           # only touches it at an edge (the next triangle of the same surface)
        k = ("Z0", V.tag[h1[2]], V.tag[idx_]); pairs.setdefault(tuple([k[0]] + sorted(k[1:])), []).append(np.round(h1[0], 2).tolist()); break
    # a second surface just behind the first, ALSO facing the viewer, parallel = it shows through (z-fighting).
    # (the back of a thin board faces away: culled, never seen - not counted)
    o2 = h1[0] + d * 0.0005
    for _k in range(4):
        h2 = V.ray(o2, d, 0.05 - np.linalg.norm(o2 - h1[0]))
        if h2 is None: break
        f2 = V.Fn[h2[2]]; t2 = V.Vn[f2]; fn2 = np.cross(t2[1] - t2[0], t2[2] - t2[0]); fn2 /= np.linalg.norm(fn2) + 1e-12
        if np.dot(fn2, d) < 0: break
        o2 = h2[0] + d * 0.0005
    if h2 is None: continue
    if np.dot(fn2, d) < 0 and abs(np.dot(h1[1], fn2)) > 0.99:
        gap = np.linalg.norm(h2[0] - h1[0]); b = "A<1cm" if gap < 0.01 else ("B<2cm" if gap < 0.02 else "C<5cm")
        k = (b,) + tuple(sorted([V.tag[h1[2]], V.tag[h2[2]]])); pairs.setdefault(k, []).append(np.round(h1[0], 2).tolist())
print("hits", n, "front-facing parallel overlaps", sum(len(v) for v in pairs.values()),
      "| exact", sum(len(v) for k, v in pairs.items() if k[0] == "Z0"), "<1cm", sum(len(v) for k, v in pairs.items() if k[0] == "A<1cm"), "<2cm", sum(len(v) for k, v in pairs.items() if k[0] == "B<2cm"))
for k, v in sorted(pairs.items(), key=lambda kv: (kv[0][0].replace("Z0", "0"), -len(kv[1])))[:44]: print("  ", k[0], " + ".join(k[1:]), len(v), v[:3])
