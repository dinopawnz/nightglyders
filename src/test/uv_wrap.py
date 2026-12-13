"""Finds models whose colour-texture coordinates run outside the texture (0..1 after KHR_texture_transform): those
triangles wrap round and show unrelated parts of the texture (stray blotches).  usage: python3 test/uv_wrap.py <glb...>"""
import sys, glob
import numpy as np, pygltflib
def attr(g, blob, i, comps):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]; st = bv.byteStride or 4 * comps
    raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 4 * comps, (bv.byteOffset or 0) + (a.byteOffset or 0))
    return np.lib.stride_tricks.as_strided(raw, (a.count, 4 * comps), (st, 1)).copy().view(np.float32).reshape(-1, comps).astype(np.float64)
for f in sorted(set(x for a in sys.argv[1:] for x in glob.glob(a))):
    g = pygltflib.GLTF2().load(f); blob = g.binary_blob(); rows = []
    for m in g.meshes:
        for pr in m.primitives:
            if pr.material is None: continue
            mat = g.materials[pr.material]; ti = mat.pbrMetallicRoughness.baseColorTexture if mat.pbrMetallicRoughness else None
            if ti is None: continue
            uvi = getattr(pr.attributes, "TEXCOORD_%d" % (ti.texCoord or 0))
            if uvi is None or g.accessors[uvi].componentType != 5126: continue
            UV = attr(g, blob, uvi, 2); tt = (ti.extensions or {}).get("KHR_texture_transform")
            if tt: UV = UV * tt.get("scale", [1, 1]) + tt.get("offset", [0, 0])
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            F = np.frombuffer(blob, {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType], ia.count, (ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3)
            T = UV[F]; out = ((T < -0.002) | (T > 1.002)).any(axis=(1, 2))
            rng = UV.max(0) - UV.min(0)
            if rng.max() > 1.5: continue           # a deliberately tiling texture, not an atlas
            if out.mean() > 0.005: rows.append("%s %.1f%% of %d tris (uv %s..%s)" % (mat.name, 100 * out.mean(), len(F), UV.min(0).round(2), UV.max(0).round(2)))
    if rows: print(f.split("/")[-1], "|", "; ".join(rows))
