"""v11: the Meshy bark solids (trunk_base_e / trunk_mid_e / crown_fork_e _col) poke thin lips into the hollow in a few places (e.g. a
1.5 m invisible ledge at az 144-153, y 72.5 where trunk_mid starts).  Drop every collider triangle whose middle lies inside our hollow
wall (more than 0.25 m in from it).  These are the second layer (the closed dark-bark lining is the real stop), so this only
removes invisible bumps.  usage: python3 own_clipbark.py"""
import sys, math, json
import numpy as np, pygltflib
sys.path.insert(0, "/home/claude/ng/scripts")
from own_common import wall, CF
V3 = "/home/claude/ng/meshy/v3/"
C = json.load(open("/home/claude/ng/meshy/city.json"))
def M_of(t):
    x, y, z, rx, ry, rz, sx, sy, sz = t
    c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return R @ np.diag([sx, sy, sz]), np.array([x, y, z])
for name in ("trunk_base_e", "trunk_mid_e", "crown_fork_e"):
    it = [i for i in C["items"] if i["f"] in (name, name.replace("_e", "_d"), name.replace("_e", ""))]
    t = it[0]["t"][0]; L, T = M_of(t)
    p = V3 + name + "_col.glb"; g = pygltflib.GLTF2().load(p); blob = bytearray(g.binary_blob())
    pr = g.meshes[0].primitives[0]; a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
    V = np.frombuffer(bytes(blob), np.float32, a.count * 3, (bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(float)
    ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
    F = np.frombuffer(bytes(blob), {5125: np.uint32, 5123: np.uint16}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3)
    W = (L @ V.T).T + T
    rv = np.hypot(W[:, 0], W[:, 2]); av = np.degrees(np.arctan2(W[:, 2], W[:, 0])) % 360
    vin = np.array([(0.5 < y < CF - 0.6) and rr < wall(aa, y) - 0.35 for rr, aa, y in zip(rv, av, W[:, 1])])
    inside = vin[F].any(1)
    # big thin triangles can cut in across the curve with all three corners behind the wall: test points across each face too
    WS = [(i / 9, j / 9, 1 - i / 9 - j / 9) for i in range(10) for j in range(10 - i)]
    for w in WS:
        q = W[F[:, 0]] * w[0] + W[F[:, 1]] * w[1] + W[F[:, 2]] * w[2]
        rq = np.hypot(q[:, 0], q[:, 2]); aq = np.degrees(np.arctan2(q[:, 2], q[:, 0])) % 360
        inside |= np.array([(0.5 < y < CF - 0.6) and rr < wall(aa, y) - 0.35 for rr, aa, y in zip(rq, aq, q[:, 1])])
    F2 = F[~inside].astype(np.uint32)
    ib_bytes = F2.tobytes()
    # rewrite: positions unchanged, new index buffer appended
    off = len(blob); blob += ib_bytes
    while len(blob) % 4: blob.append(0)
    g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=off, byteLength=len(ib_bytes), target=34963))
    g.accessors.append(pygltflib.Accessor(bufferView=len(g.bufferViews) - 1, componentType=5125, count=F2.size, type="SCALAR"))
    pr.indices = len(g.accessors) - 1; pr.mode = 4
    g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(p)
    print(name, "dropped %d of %d triangles inside the hollow" % (inside.sum(), len(F)))
