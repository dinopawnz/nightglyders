"""Texture pass for prepped Meshy models: resize maps, add an emissive map pulled from the painted glow
(bright saturated cyan / pink / amber areas of the colour map), and write lit variants.
usage: tex_pass.py name[:size[:lit]] ...    -> meshy/tex/<name>.glb (+ <name>_lit.glb)"""
import sys, io, os, json
import numpy as np
from PIL import Image, ImageFilter
from pygltflib import GLTF2, TextureInfo, Texture, Image as GImage, BufferView

SRC, OUT = "/home/claude/ng/meshy/prep/", "/home/claude/ng/meshy/tex/"
os.makedirs(OUT, exist_ok=True)

def glow_mask(rgb, lo):
    a = rgb.astype(np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    s = (mx - mn) / np.maximum(mx, 1e-4)
    v = mx
    m = np.clip((s - 0.38) / 0.25, 0, 1) * np.clip((v - lo) / 0.22, 0, 1)
    return m

def run(name, size, lit):
    g = GLTF2().load(SRC + name + ".glb"); blob = g.binary_blob()
    imgs = {}
    for i, im in enumerate(g.images):
        bv = g.bufferViews[im.bufferView]
        imgs[i] = Image.open(io.BytesIO(blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength])).convert("RGB")
    mat = g.materials[0]
    tex_img = lambda ti: g.textures[ti.index].source
    base_i = tex_img(mat.pbrMetallicRoughness.baseColorTexture)
    role = {base_i: ("base", size)}
    if mat.normalTexture: role[tex_img(mat.normalTexture)] = ("normal", max(256, size // 2))
    if mat.pbrMetallicRoughness.metallicRoughnessTexture:
        role[tex_img(mat.pbrMetallicRoughness.metallicRoughnessTexture)] = ("mr", max(256, size // 4))
    # metal off: Meshy MR blue channel is ~0 anyway; keep factor at 0 so nothing looks chrome
    mat.pbrMetallicRoughness.metallicFactor = 0.0

    def enc(im, q=86):
        b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True); return b.getvalue()

    def build(emis_lo, emis_gain, strength):
        datas = []
        for i in range(len(g.images)):
            kind, sz = role.get(i, ("other", size))
            im = imgs[i]
            if max(im.size) > sz: im = im.resize((sz, sz), Image.LANCZOS)
            datas.append(enc(im, 90 if kind == "normal" else 84))
        base = imgs[base_i].resize((size, size), Image.LANCZOS) if max(imgs[base_i].size) > size else imgs[base_i]
        rgb = np.asarray(base)
        m = glow_mask(rgb, emis_lo)
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
        e = np.clip(rgb.astype(np.float32) * m[..., None] * emis_gain, 0, 255).astype(np.uint8)
        datas.append(enc(Image.fromarray(e), 84))
        return datas, float(m.mean())

    def write(path, emis_lo, emis_gain, strength):
        h = GLTF2().load(SRC + name + ".glb")  # fresh copy of the structure
        hb = h.binary_blob()
        datas, cover = build(emis_lo, emis_gain, strength)
        hm = h.materials[0]
        hm.pbrMetallicRoughness.metallicFactor = 0.0
        # new image for emissive
        h.images.append(GImage(mimeType="image/jpeg", bufferView=None))
        h.textures.append(Texture(source=len(h.images) - 1, sampler=h.textures[0].sampler if h.textures else None))
        hm.emissiveTexture = TextureInfo(index=len(h.textures) - 1)
        hm.emissiveFactor = [1.0, 1.0, 1.0]
        if strength != 1.0:
            hm.extensions = hm.extensions or {}
            hm.extensions["KHR_materials_emissive_strength"] = {"emissiveStrength": strength}
            if "KHR_materials_emissive_strength" not in (h.extensionsUsed or []):
                h.extensionsUsed = (h.extensionsUsed or []) + ["KHR_materials_emissive_strength"]
        # rebuild buffer: geometry views as-is, image views replaced
        img_view = {im.bufferView: k for k, im in enumerate(h.images) if im.bufferView is not None}
        new = bytearray()
        for i, bv in enumerate(h.bufferViews):
            data = datas[img_view[i]] if i in img_view else hb[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]
            while len(new) % 4: new.append(0)
            bv.byteOffset = len(new); bv.byteLength = len(data); new += data
        for k, im in enumerate(h.images):
            if im.bufferView is None:
                while len(new) % 4: new.append(0)
                h.bufferViews.append(BufferView(buffer=0, byteOffset=len(new), byteLength=len(datas[k])))
                new += datas[k]; im.bufferView = len(h.bufferViews) - 1
            im.mimeType = "image/jpeg"; im.uri = None
        h.buffers[0].byteLength = len(new); h.set_binary_blob(bytes(new))
        h.save_binary(path)
        return cover

    c = write(OUT + name + ".glb", 0.55, 0.85, 1.0)
    msg = f"{name}: {size}px glow cover {c:.3f}"
    if lit:
        c2 = write(OUT + name + "_lit.glb", 0.32, 1.6, 2.5)
        msg += f" | lit cover {c2:.3f}"
    print(msg, os.path.getsize(OUT + name + ".glb") // 1024, "KB")

for arg in sys.argv[1:]:
    p = arg.split(":")
    run(p[0], int(p[1]) if len(p) > 1 else 1024, len(p) > 2)
