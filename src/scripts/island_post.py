import shutil
from pygltflib import GLTF2
V="/home/claude/ng/meshy/v3/"
shutil.copy(V+"ng_island.glb", V+"ng_island_out.glb")
g=GLTF2().load(V+"ng_island_in.glb"); blob=bytearray(g.binary_blob()); m=g.materials[0]
src=lambda ti: g.textures[ti.index].source
rep={src(m.pbrMetallicRoughness.baseColorTexture):"rock_c.jpg", src(m.normalTexture):"rock_n.jpg"}
new=bytearray(); iv={im.bufferView:k for k,im in enumerate(g.images)}
for i,bv in enumerate(g.bufferViews):
    d=open("/home/claude/ng/meshy/tiles/"+rep[iv[i]],"rb").read() if i in iv and iv[i] in rep else bytes(blob[bv.byteOffset or 0:(bv.byteOffset or 0)+bv.byteLength])
    while len(new)%4: new.append(0)
    bv.byteOffset=len(new); bv.byteLength=len(d); new+=d
for k in rep: g.images[k].mimeType="image/jpeg"
m.pbrMetallicRoughness.baseColorFactor=[0.6,0.6,0.75,1]
m.extensions=m.extensions or {}; m.extensions["KHR_materials_emissive_strength"]={"emissiveStrength":2.0}
g.extensionsUsed=list(set((g.extensionsUsed or [])+["KHR_materials_emissive_strength"]))
g.buffers[0].byteLength=len(new); g.set_binary_blob(bytes(new)); g.save_binary(V+"ng_island_in.glb"); print("in ok")
