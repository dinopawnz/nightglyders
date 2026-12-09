"""Pack the build for upload -> out2/.
 - Every model we did NOT change is copied byte for byte from the v7 upload (the repo's .glb.gz): no re-packing, no new loss,
   players keep their cached copies (same name, same file).
 - Our own / changed models are packed fresh: gltfpack -c (meshopt) with FLOAT texture coordinates (-vtf): our floors and walls
   tile their textures many times, and 12-bit coordinates would smear them into blocks (that is what made the Meshy trunk's
   colour map blocky in v7).  Colliders: -noq (raw floats for physics) + the see-through material, and the pink _colv copy.
usage: python3 own_pack.py"""
import json, os, subprocess, gzip, shutil, sys
ROOT = "/home/claude/ng/"; OUT = ROOT + "out2/"; TMP = ROOT + "tmp/p3/"; REPO = "/home/claude/repo/"
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); os.makedirs(TMP, exist_ok=True)
names = json.load(open(ROOT + "meshy/pack_list.json"))
# v11: the working models were unpacked from the repo's own .glb.gz at the start of the session (mtime before T0): a model is CHANGED
# only if it was rebuilt after that, or the repo doesn't have it.  Everything else is copied byte for byte (players keep their cache).
import time as _t
T0 = _t.mktime(_t.strptime("2026-12-08 20:40", "%Y-%m-%d %H:%M"))
def CHANGED(n):
    s_ = ROOT + "meshy/v3/" + n + ".glb"
    return (not os.path.exists(REPO + n + ".glb.gz")) or (os.path.exists(s_) and os.path.getmtime(s_) > T0)
tot = 0; fresh = []; kept = []
from pygltflib import GLTF2, Material, PbrMetallicRoughness
for n in names:
    if not CHANGED(n) and os.path.exists(REPO + n + ".glb.gz"):
        shutil.copy(REPO + n + ".glb.gz", OUT + n + ".glb.gz"); tot += os.path.getsize(OUT + n + ".glb.gz"); kept.append(n)
        if n.endswith("_col") and os.path.exists(REPO + n + "v.glb.gz"):
            shutil.copy(REPO + n + "v.glb.gz", OUT + n + "v.glb.gz"); tot += os.path.getsize(OUT + n + "v.glb.gz")
        continue
    s = ROOT + "meshy/v3/" + n + ".glb"
    if not os.path.exists(s): print("MISSING", n); sys.exit(1)
    t = TMP + n + ".glb"
    args = ["gltfpack", "-i", s, "-o", t, "-noq", "-kn", "-km"] if n.endswith("_col") else ["gltfpack", "-i", s, "-o", t, "-c", "-vtf", "-kn", "-km"]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode: print("FAIL", n, r.stderr[:400]); sys.exit(1)
    fresh.append(n)
    if n.endswith("_col"):
        for suf, rgba in (("", [0, 0, 0, 0]), ("v", [1, 0, 1, 0.35])):
            g = GLTF2().load(t)
            g.materials = [Material(name="collider", alphaMode="BLEND", doubleSided=True, pbrMetallicRoughness=PbrMetallicRoughness(baseColorFactor=rgba, metallicFactor=0, roughnessFactor=1))]
            for m in g.meshes:
                for pr in m.primitives: pr.material = 0
            tt = TMP + n + suf + "_m.glb"; g.save_binary(tt)
            with gzip.GzipFile(OUT + n + suf + ".glb.gz", "wb", compresslevel=9, mtime=0) as z: z.write(open(tt, "rb").read())
            tot += os.path.getsize(OUT + n + suf + ".glb.gz")
        continue
    with gzip.GzipFile(OUT + n + ".glb.gz", "wb", compresslevel=9, mtime=0) as z: z.write(open(t, "rb").read())
    tot += os.path.getsize(OUT + n + ".glb.gz")
for f in os.listdir(ROOT + "snd"): shutil.copy(ROOT + "snd/" + f, OUT + f); tot += os.path.getsize(OUT + f)
new_mb = sum(os.path.getsize(OUT + f) for f in os.listdir(OUT) if any(f.startswith(n + ".") or f.startswith(n + "v.") for n in fresh)) / 1e6
print("files", len(os.listdir(OUT)), "total MB", round(tot / 1e6, 1), "| copied unchanged:", len(kept), "| packed fresh:", len(fresh), "(%.1f MB new to download)" % new_mb)
