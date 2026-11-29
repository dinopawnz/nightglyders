"""shrink embedded textures (small props -> 512 px), then gltfpack (meshopt) + gzip -> out/*.glb.gz ; sounds copied"""
import os, io, json, subprocess, gzip, shutil, sys
from PIL import Image
from pygltflib import GLTF2

G, TMP, OUT = "/home/claude/ng/glb/", "/home/claude/ng/tmp/", "/home/claude/ng/out/"
os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
HERO = {"ng_trunk", "ng_trunk_dress", "ng_branches", "ng_canopy", "ng_hill", "ng_cave", "ng_floors", "ng_roost", "ng_sky", "ng_moon", "ng_innerribs"}
total_in = total_out = 0
for f in sorted(os.listdir(G)):
    name = f[:-4]
    g = GLTF2().load(G + f)
    blob = g.binary_blob()
    limit = 4096 if name == "ng_sky" else 1024 if name in HERO else 512
    if g.images:
        # re-encode images, rebuild the buffer
        views = g.bufferViews; new = bytearray(); remap = {}
        img_views = {im.bufferView for im in g.images if im.bufferView is not None}
        for i, bv in enumerate(views):
            data = blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]
            if i in img_views:
                im_meta = next(im for im in g.images if im.bufferView == i)
                im = Image.open(io.BytesIO(data)); im.load()
                if max(im.size) > limit:
                    im = im.resize((limit * im.size[0] // max(im.size), limit * im.size[1] // max(im.size)), Image.LANCZOS)
                b = io.BytesIO()
                if im_meta.mimeType == "image/png" or im.mode in ("RGBA", "LA"):
                    im.save(b, "PNG", optimize=True); im_meta.mimeType = "image/png"
                else:
                    im.convert("RGB").save(b, "JPEG", quality=84); im_meta.mimeType = "image/jpeg"
                data = b.getvalue()
            while len(new) % 4: new.append(0)
            bv.byteOffset = len(new); bv.byteLength = len(data); new += data
        g.buffers[0].byteLength = len(new); g.set_binary_blob(bytes(new))
    g.save_binary(TMP + f)
    r = subprocess.run(["gltfpack", "-i", TMP + f, "-o", TMP + "p_" + f, "-c", "-kn"], capture_output=True, text=True)
    if r.returncode:
        print("GLTFPACK FAILED", f, r.stderr[:300]); sys.exit(1)
    raw = open(TMP + "p_" + f, "rb").read()
    with gzip.open(OUT + name + ".glb.gz", "wb", compresslevel=9) as z:
        z.write(raw)
    a, b = os.path.getsize(G + f), os.path.getsize(OUT + name + ".glb.gz")
    total_in += a; total_out += b
for s in os.listdir("/home/claude/ng/snd"):
    shutil.copy("/home/claude/ng/snd/" + s, OUT + s); total_out += os.path.getsize(OUT + s)
print(f"models in {total_in/1e6:.1f} MB -> out {total_out/1e6:.1f} MB (incl. sounds), files: {len(os.listdir(OUT))}")
