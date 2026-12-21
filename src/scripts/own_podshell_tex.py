"""v11h: the pod shell keeps the Meshy pod's pictures but smaller (4096 -> 2048 colour, 4096 -> 1024 roughness): a 10 m pod
does not need 4K, and it halves the download.  usage: python3 own_podshell_tex.py (after own_podhouse.py)"""
import pygltflib, io
from PIL import Image
P = "/home/claude/ng/meshy/v3/own_pod_shell.glb"
g = pygltflib.GLTF2().load(P); blob = g.binary_blob(); new = bytearray(); views = []
SIZE = {"Image_0": 2048, None: 1024, "normal": 2048, "Image_1": 1024}
img_views = {im.bufferView: im for im in g.images}
for i, bv in enumerate(g.bufferViews):
    data = blob[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength]
    if i in img_views:
        im = img_views[i]; pic = Image.open(io.BytesIO(data)); s = SIZE.get(im.name, 1024)
        if pic.size[0] > s:
            pic = pic.convert("RGB").resize((s, s), Image.LANCZOS); out = io.BytesIO(); pic.save(out, "JPEG", quality=88); data = out.getvalue()
    while len(new) % 4: new.append(0)
    bv.byteOffset = len(new); bv.byteLength = len(data); new.extend(data)
g.buffers[0].byteLength = len(new); g.set_binary_blob(bytes(new)); g.save_binary(P)
print("own_pod_shell pictures shrunk:", len(blob) // 1024, "->", len(new) // 1024, "KB")
