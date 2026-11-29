"""Clean the Meshy trunk visuals for our own walls: remove
 (a) every face left behind by the old doorway cutters (flat side walls / floors / arches - one of them stood as a 7 m x 30 m
     wall on the Hearth deck), and
 (b) everything inside the hollow (the Meshy inner surface and odd caps across the shaft) - our own hollow wall replaces it.
Our doorway tunnels (own_tunnel) and hollow wall (own_hollow) cover the cut edges.
reads meshy/v3/<piece>.glb -> meshy/v3/<piece>_e.glb  (new names so only changed files are re-downloaded)"""
import sys, math, json
import numpy as np
import pygltflib
sys.path.insert(0, "/home/claude/ng/scripts")
from own_common import *
V3 = ROOT + "meshy/v3/"
STACK = {"trunk_base_d": (-6.0, 130, 70, 0.0), "trunk_mid_d": (72.0, 148, 74, 25.0), "crown_fork_d": (200.0, 124, 82, 0.0)}
GAZ = C["crown_gate"][0] + 2.5
# cutters: (azimuth, floor y, half width, height, along-range)
CUT = [(a, y, 5.0, 12.0, (15, 125)) for a, y in C["doors"]] + [(77.5, 0.0, 9.0, 18.0, (15, 125))]
CUT += [(GAZ, 239.5, 9.0, 40.0, (40, 70)), (GAZ, 214.0, 9.0, 70.0, (55, 115))]
TOL = 0.35

def node_mats(g):
    out = []
    def walk(ni, M):
        n = g.nodes[ni]; L = np.eye(4)
        if n.matrix: L = np.array(n.matrix).reshape(4, 4).T
        else:
            T = np.eye(4); R = np.eye(4); S = np.eye(4)
            if n.translation: T[:3, 3] = n.translation
            if n.rotation:
                x, y, z, w = n.rotation
                R[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
            if n.scale: S[0, 0], S[1, 1], S[2, 2] = n.scale
            L = T @ R @ S
        M2 = M @ L
        if n.mesh is not None: out.append((n.mesh, M2))
        for c in n.children or []: walk(c, M2)
    for ni in g.scenes[g.scene or 0].nodes: walk(ni, np.eye(4))
    return out

def on_cutter(p):
    """per vertex: does it lie on one of the cutter surfaces?"""
    hit = np.zeros(len(p), bool)
    for az, yf, hw, H, (r0, r1) in CUT:
        a = math.radians(az); u = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-math.sin(a), 0, math.cos(a)])
        al = p @ u; lat = p @ s; h = p[:, 1] - yf
        inr = (al > r0) & (al < r1)
        side = (np.abs(np.abs(lat) - hw) < TOL) & (h > -TOL) & (h < H - hw + TOL)
        floor = (np.abs(h) < TOL) & (np.abs(lat) < hw + TOL)
        arch = (np.abs(np.hypot(lat, h - (H - hw)) - hw) < TOL) & (h > H - hw - TOL)
        hit |= inr & (side | floor | arch)
    return hit

def clean(name):
    y0, sxz, sy, ry = STACK[name]
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); blob = bytearray(g.binary_blob())
    c, s_ = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    W = np.array([[c * sxz, 0, s_ * sxz, 0], [0, sy, 0, y0], [-s_ * sxz, 0, c * sxz, 0], [0, 0, 0, 1]])
    tot = rem_cut = rem_in = 0
    for mi, M in node_mats(g):
        for pr in g.meshes[mi].primitives:
            a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            v = np.frombuffer(bytes(blob), dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(np.float64)
            Mw = W @ M; w = (Mw[:3, :3] @ v.T).T + Mw[:3, 3]
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            dt = {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType]
            f = np.frombuffer(bytes(blob), dtype=dt, count=ia.count, offset=(ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
            oc = on_cutter(w)
            kill_cut = oc[f].all(1)
            # inside the hollow: below the crown floor, every corner inside our hollow wall (+0.6 m)
            r = np.hypot(w[:, 0], w[:, 2]); az = np.degrees(np.arctan2(w[:, 2], w[:, 0])) % 360
            yy = w[:, 1]
            rin = np.array([inner(az[i], yy[i]) for i in range(len(w))]) if len(w) < 0 else None
            # (vectorised profile lookup)
            fy = np.interp(np.clip(yy, PY[0], PY[-1]), PY, np.arange(len(PY))); fa = (az - DA / 2) / DA
            i0 = np.floor(fy).astype(int); i1 = np.minimum(i0 + 1, len(PY) - 1); ty = fy - i0
            j0 = np.floor(fa).astype(int) % NA; j1 = (j0 + 1) % NA; ta = fa - np.floor(fa)
            rin = PI[i0, j0] * (1 - ty) * (1 - ta) + PI[i0, j1] * (1 - ty) * ta + PI[i1, j0] * ty * (1 - ta) + PI[i1, j1] * ty * ta
            rw = wall_grid(az, np.clip(yy, HY[0], HY[-1]))           # OUR hollow wall (own_hollow.py): it hides everything behind it
            inside = (r < np.maximum(rin + 0.6, rw + 0.5)) & (yy < CF - 0.3)
            # under our crown bowl floor (r < 60.5, just below it): the Meshy bowl would flicker against ours
            inside |= (r < C["crown_gate"][2] - 0.4) & (yy > CF - 3.0) & (yy < CF + 0.8)      # v8: 0.25 -> 0.8 (flat Meshy bits lay on our floor)
            kill_in = inside[f].all(1)
            # big Meshy triangles that CROSS or HUG our wall: one corner in the hollow or on the wall's face shows through it as
            # a floating shard / magenta patch (v8 fix).  The real outer bark is >= 2.5 m outside our wall everywhere (the
            # profile guarantees it), so this never touches the visible exterior.
            deep = (r < rw + 0.3) & (yy < CF - 0.3) & (yy > HY[0])
            kill_in |= deep[f].any(1)
            keep = ~(kill_cut | kill_in)
            tot += len(f); rem_cut += int(kill_cut.sum()); rem_in += int((kill_in & ~kill_cut).sum())
            nf = f[keep].astype(np.uint32).reshape(-1).tobytes()
            while len(blob) % 4: blob.append(0)
            g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(nf), target=34963)); blob.extend(nf)
            g.accessors.append(pygltflib.Accessor(bufferView=len(g.bufferViews) - 1, componentType=5125, count=int(keep.sum()) * 3, type="SCALAR"))
            pr.indices = len(g.accessors) - 1
    g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + name[:-2] + "_e.glb")
    print("%s: %d tris, removed %d cutter faces + %d inside the hollow" % (name, tot, rem_cut, rem_in))

def clean_native(src, dst, kill):
    """drop the faces whose 3 corners all satisfy kill(v) (native coordinates, node transforms applied)"""
    g = pygltflib.GLTF2().load(V3 + src + ".glb"); blob = bytearray(g.binary_blob()); tot = rem = 0
    for mi, M in node_mats(g):
        for pr in g.meshes[mi].primitives:
            a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            v = np.frombuffer(bytes(blob), dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(np.float64)
            w = (M[:3, :3] @ v.T).T + M[:3, 3]
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            dt = {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType]
            f = np.frombuffer(bytes(blob), dtype=dt, count=ia.count, offset=(ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
            k = kill(w)[f].all(1); keep = ~k; tot += len(f); rem += int(k.sum())
            nf = f[keep].astype(np.uint32).reshape(-1).tobytes()
            while len(blob) % 4: blob.append(0)
            g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(nf), target=34963)); blob.extend(nf)
            g.accessors.append(pygltflib.Accessor(bufferView=len(g.bufferViews) - 1, componentType=5125, count=int(keep.sum()) * 3, type="SCALAR"))
            pr.indices = len(g.accessors) - 1
    g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + dst + ".glb")
    print("%s -> %s: %d tris, removed %d" % (src, dst, tot, rem))

if __name__ == "__main__":
    for n in STACK: clean(n)
    # the elevator pod: its own woven floor goes (our own_pod_floor is the floor now)
    clean_native("elevator_pod", "elevator_pod_e", lambda w: (w[:, 1] > 0.165) & (w[:, 1] < 0.25) & (np.hypot(w[:, 0], w[:, 2]) < 0.62))
