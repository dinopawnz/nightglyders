"""v11j: lit pod windows (owner: "it would be cool to see the windows look a little bright. would make it feel like people live
inside these dwellings").  The Meshy shell's picture already paints the round windows (and the little lamps) gold; here they get
a warm glow: a new emissive picture = the old one (cyan veins) + the gold/amber pixels of the colour picture, warmed and boosted.
Reads own_pod_shell_base.glb (kept as the source), writes own_pod_shell.glb.  usage: python3 own_podwindows.py"""
import io, numpy as np, pygltflib
from PIL import Image
V3 = "/home/claude/ng/meshy/v3/"
g = pygltflib.GLTF2().load(V3 + "own_pod_shell_base.glb"); blob = bytearray(g.binary_blob()); m = g.materials[0]
def img(ti, size):
    bv = g.bufferViews[g.images[g.textures[ti].source].bufferView]
    return np.asarray(Image.open(io.BytesIO(bytes(blob[bv.byteOffset:bv.byteOffset + bv.byteLength]))).convert("RGB").resize((size, size), Image.LANCZOS)).astype(np.float32) / 255
N = 1024
base = img(m.pbrMetallicRoughness.baseColorTexture.index, N); emis = img(m.emissiveTexture.index, N)
r, gg, b = base[..., 0], base[..., 1], base[..., 2]
gold = np.clip((r - 0.40) / 0.25, 0, 1) * np.clip((r - 1.5 * b) / 0.2, 0, 1) * np.clip((gg - 0.25) / 0.2, 0, 1)
from PIL import ImageFilter
gold = np.asarray(Image.fromarray((gold * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
new = np.clip(emis + gold[..., None] * np.array([1.0, 0.72, 0.36]) * 1.0, 0, 1)
out = io.BytesIO(); Image.fromarray((new * 255).astype(np.uint8)).save(out, "JPEG", quality=90); d = out.getvalue()
while len(blob) % 4: blob.append(0)
g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob.extend(d)
g.images.append(pygltflib.Image(bufferView=len(g.bufferViews) - 1, mimeType="image/jpeg", name="pod_windows_e"))
g.textures.append(pygltflib.Texture(source=len(g.images) - 1, sampler=g.textures[m.emissiveTexture.index].sampler))
m.emissiveTexture = pygltflib.TextureInfo(index=len(g.textures) - 1, extensions=m.emissiveTexture.extensions)
m.extensions = dict(m.extensions or {}, KHR_materials_emissive_strength={"emissiveStrength": 2.2})
g.extensionsUsed = sorted(set((g.extensionsUsed or []) + ["KHR_materials_emissive_strength"]))
g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + "own_pod_shell.glb")
print("windows lit: %.2f%% of the picture glows warm" % (100 * (gold > 0.5).mean()))
