"""v11d TREE UV FIX - the cleaned tree pieces trunk_base_e / trunk_mid_e / crown_fork_e (own_trunk_clean.py, v8) are made of
triangles of the Meshy originals *_d (same positions, same textures) - but their colour/emissive UVs came out scrambled, so
9-25 % of the triangles ran off the texture and wrapped onto unrelated parts of it: the jagged magenta / brown / flat cyan
blotches the owner saw.  Fix: match every triangle of the cleaned piece to the same triangle of the original, and write the
original model with ONLY those triangles - every corner gets the original's correct UVs, normals and materials.
  python3 own_uvfix.py [trunk_base_e trunk_mid_e crown_fork_e]      (cleaned input read from ng/bak/<name>.glb)"""
import sys, os, shutil
import numpy as np, pygltflib

V3 = "/home/claude/ng/meshy/v3/"; BAK = "/home/claude/ng/bak/"
ORIG = {"elevator_pod_e": "elevator_pod"}        # cleaned piece -> its untouched original

def attr(g, blob, i, comps):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 4 * comps
    raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 4 * comps, (bv.byteOffset or 0) + (a.byteOffset or 0))
    return np.lib.stride_tricks.as_strided(raw, (a.count, 4 * comps), (st, 1)).copy().view(np.float32).reshape(-1, comps).astype(np.float64)
def faces(g, blob, pr):
    ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
    return np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
def fkeys(P, F):
    q = np.round(P * 1e6).astype(np.int64)[F]                  # (nF, 3, 3)
    o = np.lexsort((q[..., 2], q[..., 1], q[..., 0]), axis=-1) if False else None
    k = [tuple(sorted(map(tuple, t))) for t in q]
    return k

def fix(name):
    os.makedirs(BAK, exist_ok=True)
    if not os.path.exists(BAK + name + ".glb"): shutil.copy(V3 + name + ".glb", BAK + name + ".glb")
    ge = pygltflib.GLTF2().load(BAK + name + ".glb"); be = ge.binary_blob()
    orig = ORIG.get(name, name.replace("_e", "_d"))
    gd = pygltflib.GLTF2().load(V3 + orig + ".glb"); bd = gd.binary_blob()
    pe = ge.meshes[0].primitives[0]; pd = gd.meshes[0].primitives[0]
    Pe = attr(ge, be, pe.attributes.POSITION, 3); Pd = attr(gd, bd, pd.attributes.POSITION, 3)
    Fe = faces(ge, be, pe); Fd = faces(gd, bd, pd)
    kd = {}
    for i, k in enumerate(fkeys(Pd, Fd)): kd.setdefault(k, i)
    keep = []; miss = 0
    for k in fkeys(Pe, Fe):
        j = kd.get(k)
        if j is None: miss += 1
        else: keep.append(j)
    keep = np.unique(np.array(keep))
    print("%s: cleaned %d tris, matched %d (%d not found) of the original's %d" % (name, len(Fe), len(keep), miss, len(Fd)))
    # new file = the original with only those triangles (index buffer replaced, everything else byte-identical)
    newF = Fd[keep].astype(np.uint32)
    ia = gd.accessors[pd.indices]; ia.componentType = 5125; ia.count = int(newF.size); ia.min = None; ia.max = None
    out = bytearray(); rep = {ia.bufferView: newF.tobytes()}
    for i, bvw in enumerate(gd.bufferViews):
        data = rep.get(i, bytes(bd[(bvw.byteOffset or 0):(bvw.byteOffset or 0) + bvw.byteLength]))
        while len(out) % 4: out.append(0)
        bvw.byteOffset = len(out); bvw.byteLength = len(data); out += data
    ia.byteOffset = 0
    gd.buffers[0].byteLength = len(out); gd.set_binary_blob(bytes(out)); gd.save(V3 + name + ".glb")
    print("   wrote", V3 + name + ".glb")
    return miss

if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if not a.startswith("--")] or ["trunk_base_e", "trunk_mid_e", "crown_fork_e"]: fix(n)
