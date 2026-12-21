"""v11j: light the tree's own seed lanterns (owner: "the tree already has lantern decorations. just give light to those").
Writes seed_lantern_lit.glb from seed_lantern.glb: the amber glass panes burn bright (emissive strength 7), the cyan trims keep
their old glow (scaled down in the picture by the same factor).  The page uses the lit one by default; "lights off" swaps the
lanterns back to the plain seed_lantern.  usage: python3 own_lanternlit.py"""
import io, numpy as np, pygltflib
from PIL import Image
V3 = "/home/claude/ng/meshy/v3/"; ST = 7.0
g = pygltflib.GLTF2().load(V3 + "seed_lantern.glb"); blob = bytearray(g.binary_blob()); m = g.materials[0]
def img(ti):
    bv = g.bufferViews[g.images[g.textures[ti].source].bufferView]
    return np.asarray(Image.open(io.BytesIO(bytes(blob[bv.byteOffset:bv.byteOffset + bv.byteLength]))).convert("RGB")).astype(np.float32) / 255
e = img(m.emissiveTexture.index); b = img(m.pbrMetallicRoughness.baseColorTexture.index)
warm = np.clip((b[..., 0] - b[..., 2] - 0.15) / 0.25, 0, 1)[..., None]           # the amber glass
new = warm * np.clip(np.maximum(e, b) * 1.15 * np.array([1.0, 0.85, 0.62]), 0, 1) + (1 - warm) * e / ST
out = io.BytesIO(); Image.fromarray((np.clip(new, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(out, "JPEG", quality=90); d = out.getvalue()
while len(blob) % 4: blob.append(0)
g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob.extend(d)
g.images.append(pygltflib.Image(bufferView=len(g.bufferViews) - 1, mimeType="image/jpeg", name="lantern_lit_e"))
g.textures.append(pygltflib.Texture(source=len(g.images) - 1, sampler=g.textures[m.emissiveTexture.index].sampler))
m.emissiveTexture = pygltflib.TextureInfo(index=len(g.textures) - 1, extensions=m.emissiveTexture.extensions)
m.extensions = dict(m.extensions or {}, KHR_materials_emissive_strength={"emissiveStrength": ST})
g.extensionsUsed = sorted(set((g.extensionsUsed or []) + ["KHR_materials_emissive_strength"]))
g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + "seed_lantern_lit.glb")
print("seed_lantern_lit written; amber share %.1f%%" % (100 * (warm > 0.5).mean()))
