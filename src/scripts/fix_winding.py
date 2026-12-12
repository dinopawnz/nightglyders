"""v11c: make every triangle's winding agree with its vertex normals (the normals are the intended outward side - that is how
the models shade in every preview).  Old models built with own_lib.box_geo and left-handed axes had inside-out boxes (fixed
in box_geo now); this repairs already-built files in place without rebuilding them.  Only the index buffer changes.
Double-sided materials are left alone.  usage: python3 fix_winding.py meshy/v3/own_bridge1.glb [...]"""
import sys
import numpy as np, pygltflib

def fix(path):
    g = pygltflib.GLTF2().load(path); blob = bytearray(g.binary_blob()); flipped = 0
    def arr(i, c):
        a = g.accessors[i]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 4 * c
        raw = np.frombuffer(bytes(blob), np.uint8, st * (a.count - 1) + 4 * c, (bv.byteOffset or 0) + (a.byteOffset or 0))
        return np.lib.stride_tricks.as_strided(raw, (a.count, 4 * c), (st, 1)).copy().view(np.float32).reshape(-1, c).astype(float)
    for m in g.meshes:
        for pr in m.primitives:
            mat = g.materials[pr.material] if pr.material is not None else None
            if (mat is not None and mat.doubleSided) or pr.attributes.NORMAL is None: continue
            if g.accessors[pr.attributes.POSITION].componentType != 5126: raise SystemExit(path + ": quantized - unpack first")
            P = arr(pr.attributes.POSITION, 3); N = arr(pr.attributes.NORMAL, 3)
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            dt = {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType]; off = (ib.byteOffset or 0) + (ia.byteOffset or 0)
            F = np.frombuffer(bytes(blob), dt, ia.count, off).reshape(-1, 3).copy()
            Fi = F.astype(np.int64)
            fn = np.cross(P[Fi[:, 1]] - P[Fi[:, 0]], P[Fi[:, 2]] - P[Fi[:, 0]]); ok = np.linalg.norm(fn, axis=1) > 1e-12
            bad = ok & (np.einsum("ij,ij->i", fn, N[Fi].mean(1)) < 0)
            if bad.any():
                F[bad] = F[bad][:, ::-1]; flipped += int(bad.sum())
                blob[off:off + F.nbytes] = F.tobytes()
    if flipped: g.set_binary_blob(bytes(blob)); g.save(path)
    print("%-48s %6d triangles turned round" % (path.split("/")[-1], flipped))

if __name__ == "__main__":
    for p in sys.argv[1:]: fix(p)
