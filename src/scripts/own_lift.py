"""v11k: lift the darkness (owner: "does the visuals look good?" -> the biggest problem is that big areas of trunk and deck floor are
near-black navy, so their detail vanishes).  For the chosen materials the emissive picture becomes
    old glow (veins) * VEIN  +  colour picture * LIFT
so the bark / planks show their own colour softly in the dark and the cyan veins burn a bit stronger.  Materials with no glow
picture get the colour picture as their glow at LIFT.  Sources are kept as <name>_prelift.glb, so re-running never stacks.
usage: python3 own_lift.py"""
import io, os, shutil, numpy as np, pygltflib
from PIL import Image
V3 = "/home/claude/ng/meshy/v3/"
COOL = np.array([0.62, 0.66, 1.0]); WARMW = np.array([1.0, 0.86, 0.7])
#   file : {material: (LIFT colour * amount, VEIN multiplier)}
PLAN = {
    "trunk_base_e":   {"bark": (COOL * 0.42, 1.5)},
    "trunk_mid_e":    {"bark": (COOL * 0.42, 1.5)},
    "crown_fork_e":   {"bark": (COOL * 0.42, 1.5)},
    "own_trunk_back": {"bark_plain": (COOL * 0.42, 1.0)},
    "limb_long":      {"Material_0": (COOL * 0.36, 1.4)},
    "limb_long_c":    {"Material_0": (COOL * 0.36, 1.4)},
    "own_deck1":      {"plank": (WARMW * 0.48, 1.3), "wood": (WARMW * 0.32, 1), "wood_dk": (WARMW * 0.32, 1)},
    "own_deck2":      {"plank": (WARMW * 0.48, 1.3), "wood": (WARMW * 0.32, 1), "wood_dk": (WARMW * 0.32, 1)},
}
def run(name, plan):
    src = V3 + name + "_prelift.glb"
    if not os.path.exists(src): shutil.copy(V3 + name + ".glb", src)
    g = pygltflib.GLTF2().load(src); blob = bytearray(g.binary_blob())
    def img(ti, size=None):
        bv = g.bufferViews[g.images[g.textures[ti].source].bufferView]
        a = Image.open(io.BytesIO(bytes(blob[bv.byteOffset:bv.byteOffset + bv.byteLength]))).convert("RGB")
        return a if size is None else a.resize(size, Image.LANCZOS)
    made = {}
    for m in g.materials:
        if m.name not in plan: continue
        lift, vein = plan[m.name]; bt = m.pbrMetallicRoughness.baseColorTexture
        key = (bt.index, m.emissiveTexture.index if m.emissiveTexture else None, tuple(lift), vein)
        if key not in made:
            b = img(bt.index); size = b.size
            if size[0] > 2048: size = (2048, 2048); b = b.resize(size, Image.LANCZOS)
            base = np.asarray(b).astype(np.float32) / 255
            tint = np.array(m.pbrMetallicRoughness.baseColorFactor[:3]) if m.pbrMetallicRoughness.baseColorFactor else 1
            ef = np.array(m.emissiveFactor or [1, 1, 1]) if m.emissiveTexture else 0
            e = (np.asarray(img(m.emissiveTexture.index, size)).astype(np.float32) / 255) * ef * vein if m.emissiveTexture else 0
            new = np.clip(e + base * tint * lift, 0, 1)
            out = io.BytesIO(); Image.fromarray((new * 255).astype(np.uint8)).save(out, "JPEG", quality=88); d = out.getvalue()
            while len(blob) % 4: blob.append(0)
            g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob.extend(d)
            g.images.append(pygltflib.Image(bufferView=len(g.bufferViews) - 1, mimeType="image/jpeg", name=name + "_" + m.name + "_lift"))
            g.textures.append(pygltflib.Texture(source=len(g.images) - 1, sampler=g.textures[bt.index].sampler)); made[key] = len(g.textures) - 1
        ext = m.emissiveTexture.extensions if m.emissiveTexture else bt.extensions
        m.emissiveTexture = pygltflib.TextureInfo(index=made[key], texCoord=bt.texCoord, extensions=ext); m.emissiveFactor = [1.0, 1.0, 1.0]
        ex = dict(m.extensions or {}); ex.pop("KHR_materials_emissive_strength", None); m.extensions = ex
    g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save_binary(V3 + name + ".glb")
    print("lifted", name, list(plan))
for n, p in PLAN.items(): run(n, p)
