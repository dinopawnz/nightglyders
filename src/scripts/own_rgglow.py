"""v11i: make the Root Guardian readable in the dark cave: an emissive picture made from each model's own colour picture - its cyan
veins and violet crystals glow fully, the rest of the bark only faintly (so it is a dark shape with glowing lines, never a black blob).
usage: python3 own_rgglow.py  (rg_body / rg_fist / rg_base in meshy/v3, after own_rootguardian.py)"""
import io, numpy as np, pygltflib
from PIL import Image
V3 = "/home/claude/ng/meshy/v3/"
for n in ("rg_body", "rg_fist", "rg_base"):
    g = pygltflib.GLTF2().load(V3 + n + ".glb"); blob = bytearray(g.binary_blob())
    m = g.materials[0]; ti = m.pbrMetallicRoughness.baseColorTexture.index; im_i = g.textures[ti].source
    bv = g.bufferViews[g.images[im_i].bufferView]
    base = np.asarray(Image.open(io.BytesIO(bytes(blob[bv.byteOffset:bv.byteOffset + bv.byteLength]))).convert("RGB")).astype(np.float32) / 255
    mx, mn = base.max(2), base.min(2); sat = (mx - mn) / (mx + 1e-5)
    glow = np.clip((mx - 0.35) / 0.35, 0, 1) * np.clip((sat - 0.35) / 0.3, 0, 1)            # bright + saturated = the veins, crystals, eyes, heart
    em = base * (0.22 + 1.1 * glow[..., None])
    out = io.BytesIO(); Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8)).save(out, "JPEG", quality=88); d = out.getvalue()
    while len(blob) % 4: blob.append(0)
    g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob.extend(d)
    g.images.append(pygltflib.Image(bufferView=len(g.bufferViews) - 1, mimeType="image/jpeg", name=n + "_glow"))
    g.textures.append(pygltflib.Texture(source=len(g.images) - 1, sampler=g.textures[ti].sampler))
    for mat in g.materials:
        mat.emissiveTexture = pygltflib.TextureInfo(index=len(g.textures) - 1); mat.emissiveFactor = [1.0, 1.0, 1.0]
        mat.extensions = dict(mat.extensions or {}, KHR_materials_emissive_strength={"emissiveStrength": 1.8})
    g.extensionsUsed = sorted(set((g.extensionsUsed or []) + ["KHR_materials_emissive_strength"]))
    g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + n + ".glb")
    print(n, "glow picture added; glowing share of the surface %.0f%%" % (100 * (glow > 0.5).mean()))
