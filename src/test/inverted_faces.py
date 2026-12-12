"""Finds inside-out faces: triangles whose winding (the side Otherside draws) points against their own vertex normals (the
side the shading expects).  Such a face is culled when you look at it and shows its back from behind - holes / dark patches.
Double-sided materials are skipped.  usage: python3 test/inverted_faces.py meshy/v3/own_*.glb"""
import sys, glob
import numpy as np, pygltflib

def check(path):
    g = pygltflib.GLTF2().load(path); blob = g.binary_blob(); out = []
    def arr(acc_i, comps):
        a = g.accessors[acc_i]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 4 * comps
        raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 4 * comps, (bv.byteOffset or 0) + (a.byteOffset or 0))
        return np.lib.stride_tricks.as_strided(raw, (a.count, 4 * comps), (st, 1)).copy().view(np.float32).reshape(-1, comps).astype(float)
    for m in g.meshes:
        for pr in m.primitives:
            mat = g.materials[pr.material] if pr.material is not None else None
            if mat is not None and mat.doubleSided: continue
            if g.accessors[pr.attributes.POSITION].componentType != 5126 or pr.attributes.NORMAL is None: continue
            P = arr(pr.attributes.POSITION, 3); N = arr(pr.attributes.NORMAL, 3)
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            F = np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
            fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ar = np.linalg.norm(fn, axis=1)
            ok = ar > 1e-9; fn[ok] /= ar[ok, None]
            vn = N[F].mean(1); vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
            bad = ok & (np.einsum("ij,ij->i", fn, vn) < -0.3)
            if bad.any(): out.append((mat.name if mat else "?", int(bad.sum()), len(F), float(ar[bad].sum() / 2)))
    return out

if __name__ == "__main__":
    files = sorted(set(f for a in sys.argv[1:] for f in glob.glob(a)))
    tot = 0
    for f in files:
        try: r = check(f)
        except Exception as e: print("  ?", f, e); continue
        for mat, nb, nt, area in r:
            if area > 0.01: print("  %-40s %-14s %6d of %6d triangles inside-out (%.2f m2)" % (f.split("/")[-1], mat, nb, nt, area)); tot += nb
    print("inside-out triangles (area > 0.01 m2 per material):", tot)
