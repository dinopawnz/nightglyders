"""v10.2 (owner: "the tree in certain places looks very scratched up" + the circled flat purple patches on the trunk):
the Meshy trunk pictures are full of bright magenta/purple smears (19% of trunk_base_e's colour picture, 5% of its glow picture).
Paint them out: purple in the colour picture -> the trunk's own dark navy bark (soft-edged mask, texture detail kept);
purple in the glow picture -> no glow (the cyan veins stay). Rewrites the GLB in place (backup in climb/bak/)."""
import sys, io, numpy as np, pygltflib, shutil, os
from PIL import Image, ImageFilter
def recolor(path):
    bak = "/home/claude/ng/climb/bak/" + os.path.basename(path)
    if not os.path.exists(bak): shutil.copy(path, bak)
    g = pygltflib.GLTF2().load(bak); blob = g.binary_blob(); m = g.materials[0]; pbr = m.pbrMetallicRoughness
    base = g.textures[pbr.baseColorTexture.index].source; emis = g.textures[m.emissiveTexture.index].source if m.emissiveTexture else None
    views = [blob[bv.byteOffset:bv.byteOffset + bv.byteLength] for bv in g.bufferViews]
    def img(i): return np.asarray(Image.open(io.BytesIO(views[g.images[i].bufferView])).convert("RGB")).astype(np.float32)
    def put(i, a):
        b = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(b, "JPEG", quality=90); views[g.images[i].bufferView] = b.getvalue()
    def purple_mask(a):
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        s = np.clip(np.minimum(R - G - 10, B - G - 25) / 35.0, 0, 1) * np.clip((R - 35) / 40.0, 0, 1)   # magenta-ness, soft
        mk = Image.fromarray((s * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
        return np.asarray(mk).astype(np.float32)[..., None] / 255.0
    a = img(base); mk = purple_mask(a)
    lum = (a @ np.array([0.3, 0.5, 0.2], np.float32))[..., None]                     # keep the smear's light/dark detail
    navy = np.array([24, 28, 52], np.float32) * (0.55 + 0.9 * lum / max(lum.mean(), 1))     # the trunk's own dark blue bark
    navy = np.minimum(navy, np.array([46, 52, 92], np.float32))
    out = a * (1 - mk) + navy * mk; put(base, out)
    print(os.path.basename(path), "colour: purple area %.1f%% repainted" % (100 * (mk[..., 0] > 0.5).mean()))
    if emis is not None:
        e = img(emis); me = purple_mask(e * 3.0 + 0)                                   # glow picture is dark: boost before testing
        e = e * (1 - me); put(emis, e); print("   glow: purple glow removed from %.1f%%" % (100 * (me[..., 0] > 0.5).mean()))
    # rebuild the binary blob
    data = b""; 
    for bv, v in zip(g.bufferViews, views):
        pad = (-len(data)) % 4; data += b"\0" * pad; bv.byteOffset = len(data); bv.byteLength = len(v); data += v
    g.buffers[0].byteLength = len(data); g.set_binary_blob(data); g.save_binary(path)
for f in sys.argv[1:]: recolor(f)
