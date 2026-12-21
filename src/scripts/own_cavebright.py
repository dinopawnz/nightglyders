"""v11i (owner: "make the cave a little brighter so people can see"): the cave's rock walls glow faintly with their own colour, and the
veins, moss floor and stone glow a bit more - no lights (frame rate), just the pictures' own glow.  Edits meshy/v3/own_cave.glb in place."""
import pygltflib
from pygltflib import TextureInfo
P = "/home/claude/ng/meshy/v3/own_cave.glb"; g = pygltflib.GLTF2().load(P)
for m in g.materials:
    pbr = m.pbrMetallicRoughness
    if m.name == "rock_nv":                       # the plain rock walls: lit by their own picture, dimly (cool tint)
        m.emissiveTexture = TextureInfo(index=pbr.baseColorTexture.index); m.emissiveFactor = [0.42, 0.42, 0.55]
    elif m.name == "stone" and m.emissiveTexture is None:
        m.emissiveTexture = TextureInfo(index=pbr.baseColorTexture.index); m.emissiveFactor = [0.4, 0.4, 0.5]
    elif m.name in ("rock_v", "cavefloor", "stone"):
        m.extensions = {"KHR_materials_emissive_strength": {"emissiveStrength": 2.3}}
    print(m.name, m.emissiveFactor, m.extensions)
if "KHR_materials_emissive_strength" not in (g.extensionsUsed or []): g.extensionsUsed = (g.extensionsUsed or []) + ["KHR_materials_emissive_strength"]
g.save_binary(P)
