"""v11j: warm up the inside of the pod houses (owner: "maybe add some light inside these pod houses? the build looks a little dark").
Reads own_pod_in_base.glb (the v11h room, kept as the source) and writes own_pod_in.glb with a warm self-light baked into the
pictures - the woven wall keeps its cyan veins and gains a warm lantern-lit tone, the floor/rim/bed are no longer black in shade,
and the hanging seed lantern burns brighter.  Pure glTF edit, no Blender.  usage: python3 own_podglow.py"""
import io, numpy as np, pygltflib
from PIL import Image
V3 = "/home/claude/ng/meshy/v3/"
g = pygltflib.GLTF2().load(V3 + "own_pod_in_base.glb"); blob = bytearray(g.binary_blob())
WARM = np.array([1.0, 0.6, 0.3])
def img(ti):
    bv = g.bufferViews[g.images[g.textures[ti].source].bufferView]
    return np.asarray(Image.open(io.BytesIO(bytes(blob[bv.byteOffset:bv.byteOffset + bv.byteLength]))).convert("RGB")).astype(np.float32) / 255
def add_tex(a, name, like):
    out = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(out, "JPEG", quality=88); d = out.getvalue()
    while len(blob) % 4: blob.append(0)
    g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob.extend(d)
    g.images.append(pygltflib.Image(bufferView=len(g.bufferViews) - 1, mimeType="image/jpeg", name=name))
    g.textures.append(pygltflib.Texture(source=len(g.images) - 1, sampler=g.textures[like].sampler)); return len(g.textures) - 1
def strength(m, s): m.extensions = dict(m.extensions or {}, KHR_materials_emissive_strength={"emissiveStrength": s})
for m in g.materials:
    base = m.pbrMetallicRoughness.baseColorTexture.index if m.pbrMetallicRoughness.baseColorTexture else None
    if m.name == "podwall":                                   # veins (as before) + the wall itself warmly lit
        e = img(m.emissiveTexture.index); b = img(base)
        m.emissiveTexture = pygltflib.TextureInfo(index=add_tex(np.clip(e + b * WARM * 0.38, 0, 1), "own_podwall_e", base)); m.emissiveFactor = [1, 1, 1]; strength(m, 1.15)
    # (owner: "why are you changing how the outside looks?" - the planks (floor = the porch too) and the wood (doorway rim, nest)
    #  are seen from outside, so they stay exactly as they were; only the wall lining, the bedding and the lantern change)
    elif m.name == "plank":      # (owner, later: "i dont mind if the outside gets brightened due to lights from the inside") - the
        # floor, and with it the porch, is softly lit by the room (the doorway rim stays as it was)
        m.emissiveTexture = pygltflib.TextureInfo(index=base); m.emissiveFactor = list(WARM * 0.32); strength(m, 1.0)
    elif m.name in ("quilt", "linen", "rugm"): strength(m, 0.85)
    elif m.name == "bulb_glow": strength(m, 4.5)              # the seed lantern
g.extensionsUsed = sorted(set((g.extensionsUsed or []) + ["KHR_materials_emissive_strength"]))
g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + "own_pod_in.glb")
print("own_pod_in: warm self-light baked in")
