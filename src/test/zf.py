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
for _ in range(40000):
    o, c, s = region(); tgt = c + rng.uniform(-s, s, 3); d = tgt - o; d /= np.linalg.norm(d)
    h1 = V.ray(o, d, 200)
    if h1 is None: continue
    f = V.Fn[h1[2]]; tri = V.Vn[f]; fn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    if np.dot(fn, d) > 0: continue                 # the ray started inside something (a back face): not a view a player gets
    n += 1
    h2 = V.ray(h1[0] + d * 0.002, d, 0.05)
    if h2 is None: continue
    if abs(np.dot(h1[1], h2[1])) > 0.995:
        k = tuple(sorted([V.tag[h1[2]], V.tag[h2[2]]])); pairs.setdefault(k, []).append(np.round(h1[0], 2).tolist())
print("hits", n, "near-coplanar spots", sum(len(v) for v in pairs.values()))
for k, v in sorted(pairs.items(), key=lambda kv: -len(kv[1]))[:12]: print("  ", " + ".join(k), len(v), v[:3])
