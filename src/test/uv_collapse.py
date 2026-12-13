"""Finds models whose colour-texture coordinates have collapsed (triangles with ~zero texture area: one texel stretched over
the whole face) - the sign of UVs quantized to a coarse grid by an old packing pass.  usage: python3 test/uv_collapse.py <glb...>"""
import sys, glob
import numpy as np, pygltflib
def attr(g, blob, i, comps):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 4 * comps
    raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 4 * comps, (bv.byteOffset or 0) + (a.byteOffset or 0))
    return np.lib.stride_tricks.as_strided(raw, (a.count, 4 * comps), (st, 1)).copy().view(np.float32).reshape(-1, comps).astype(np.float64)
for f in sorted(set(x for a in sys.argv[1:] for x in glob.glob(a))):
    try: g = pygltflib.GLTF2().load(f); blob = g.binary_blob()
    except Exception: continue
    rows = []
    for m in g.meshes:
        for pr in m.primitives:
            if pr.material is None: continue
            mat = g.materials[pr.material]; ti = mat.pbrMetallicRoughness.baseColorTexture if mat.pbrMetallicRoughness else None
            if ti is None: continue
            uvi = getattr(pr.attributes, "TEXCOORD_%d" % (ti.texCoord or 0))
            if uvi is None or g.accessors[uvi].componentType != 5126: continue
            UV = attr(g, blob, uvi, 2); tt = (ti.extensions or {}).get("KHR_texture_transform")
            if tt: UV = UV * tt.get("scale", [1, 1]) + tt.get("offset", [0, 0])
            P = attr(g, blob, pr.attributes.POSITION, 3)
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            F = np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
            ii = g.images[g.textures[ti.index].source]; res = 1024
            d1 = UV[F[:, 1]] - UV[F[:, 0]]; d2 = UV[F[:, 2]] - UV[F[:, 0]]; au = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2 * res * res
            a3 = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2
            big = a3 > np.percentile(a3, 20)
            z = (au < 0.01) & big
            if z.mean() > 0.05: rows.append("%s %.0f%% of %d tris collapsed" % (mat.name, 100 * z.sum() / max(big.sum(), 1), len(F)))
    if rows: print(f.split("/")[-1], "|", "; ".join(rows))
