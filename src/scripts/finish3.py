"""Finish a prep2 output: final texture sizes + the glow (emissive) map pulled from Meshy's painted glow, lit variant.
usage: finish3.py out:atlas|tile:texsize[:lit] ...      reads meshy/v3/<out>_raw.glb -> meshy/v3/<out>.glb (+ _lit)"""
import sys, io, numpy as np
from PIL import Image, ImageFilter
from pygltflib import GLTF2, BufferView
V3 = "/home/claude/ng/meshy/v3/"

def glow_mask(rgb, lo):
    a = rgb.astype(np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    s = (mx - mn) / np.maximum(mx, 1e-4)
    return np.clip((s - 0.38) / 0.25, 0, 1) * np.clip((mx - lo) / 0.22, 0, 1)

def enc(im, q=86):
    b = io.BytesIO(); im.convert("RGB").save(b, "JPEG", quality=q, optimize=True); return b.getvalue()

def run(out, mode, size, lit):
    def build(path, lo, gain, strength):
        g = GLTF2().load(V3 + out + "_raw.glb"); blob = g.binary_blob()
        imgs = []
        for im in g.images:
            bv = g.bufferViews[im.bufferView]
            imgs.append(Image.open(io.BytesIO(blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength])))
        m = g.materials[0]; pbr = m.pbrMetallicRoughness
        src = lambda ti: g.textures[ti.index].source if ti is not None else None
        bi, ni, mi, ei = src(pbr.baseColorTexture), src(m.normalTexture), src(pbr.metallicRoughnessTexture), src(m.emissiveTexture)
        pbr.metallicFactor = 0.0
        new = {}
        glow_src = imgs[ei] if mode in ("tile", "hybrid") else imgs[bi]
        gs = glow_src.convert("RGB")
        if max(gs.size) > size: gs = gs.resize((size, size), Image.LANCZOS)
        rgb = np.asarray(gs); mk = glow_mask(rgb, lo)
        mk = np.asarray(Image.fromarray((mk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
        glow = Image.fromarray(np.clip(rgb.astype(np.float32) * mk[..., None] * gain, 0, 255).astype(np.uint8))
        if mode == "atlas":
            def rs(i, s):
                im = imgs[i]
                return im.resize((s, s), Image.LANCZOS) if max(im.size) > s else im
            new[bi] = enc(rs(bi, size), 88)
            if ni is not None: new[ni] = enc(rs(ni, max(1024, size // 2)), 92)
            if mi is not None: new[mi] = enc(rs(mi, max(512, size // 4)), 88)
            if ei is not None and ei != bi: new[ei] = enc(glow, 86)
            else:
                # add an emissive image
                from pygltflib import Image as GImage, Texture, TextureInfo
                g.images.append(GImage(mimeType="image/jpeg")); g.textures.append(Texture(source=len(g.images) - 1, sampler=g.textures[0].sampler if g.textures else None))
                m.emissiveTexture = TextureInfo(index=len(g.textures) - 1); new[len(g.images) - 1] = enc(glow, 86)
        elif mode == "hybrid":
            # Meshy's own painted colours (on the atlas UVs) + the sharp tiling bark relief (normal map on the tile UVs):
            # looks like the original picture, but stays crisp up close on these huge pieces
            from pygltflib import Image as GImage, Texture, TextureInfo
            tc = m.emissiveTexture.texCoord or 0
            base = imgs[ei].convert("RGB")
            if max(base.size) > size: base = base.resize((size, size), Image.LANCZOS)
            g.images.append(GImage(mimeType="image/jpeg")); g.textures.append(Texture(source=len(g.images) - 1, sampler=g.textures[0].sampler if g.textures else None))
            pbr.baseColorTexture = TextureInfo(index=len(g.textures) - 1, texCoord=tc); new[len(g.images) - 1] = enc(base, 90)
            pbr.baseColorFactor = [1.0, 1.0, 1.0, 1.0]
            for mesh in g.meshes:
                for prim in mesh.primitives: prim.attributes.COLOR_0 = None
            new[ei] = enc(glow, 86)
            if ni is not None and ni not in new: new[ni] = enc(imgs[ni], 90)
            if bi is not None and bi not in new: new[bi] = enc(imgs[bi].resize((64, 64)), 60)    # (unused now)
        else:
            new[ei] = enc(glow, 86)
            for i in (bi, ni):
                if i is not None and i not in new: new[i] = enc(imgs[i], 90)
        m.emissiveFactor = [1.0, 1.0, 1.0]
        m.extensions = m.extensions or {}
        m.extensions.pop("KHR_materials_emissive_strength", None)
        if strength != 1.0:
            m.extensions["KHR_materials_emissive_strength"] = {"emissiveStrength": strength}
            g.extensionsUsed = list(set((g.extensionsUsed or []) + ["KHR_materials_emissive_strength"]))
        # rebuild the binary: image views replaced, everything else copied
        iv = {im.bufferView: k for k, im in enumerate(g.images) if im.bufferView is not None}
        data = bytearray()
        for i, bv in enumerate(g.bufferViews):
            d = new[iv[i]] if i in iv and iv[i] in new else blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]
            while len(data) % 4: data.append(0)
            bv.byteOffset = len(data); bv.byteLength = len(d); data += d
        for k, im in enumerate(g.images):
            if im.bufferView is None:
                while len(data) % 4: data.append(0)
                g.bufferViews.append(BufferView(buffer=0, byteOffset=len(data), byteLength=len(new[k]))); data += new[k]; im.bufferView = len(g.bufferViews) - 1
            im.mimeType = "image/jpeg"; im.uri = None
        # unused images (e.g. the atlas base colour left behind in tile mode) are dropped by gltfpack later
        g.buffers[0].byteLength = len(data); g.set_binary_blob(bytes(data)); g.save_binary(path)
        return float(mk.mean())
    c = build(V3 + out + ".glb", 0.55, 0.85, 1.0)
    msg = f"{out}: {mode} {size} glow {c:.3f}"
    if lit: msg += f" | lit {build(V3 + out + '_lit.glb', 0.32, 1.6, 2.5):.3f}"
    print(msg)

for arg in sys.argv[1:]:
    p = arg.split(":")
    run(p[0], p[1], int(p[2]), len(p) > 3)
