import json, os, subprocess, gzip, shutil, sys
ROOT = "/home/claude/ng/"; OUT = ROOT + "out2/"; TMP = ROOT + "tmp/p2/"
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
names = json.load(open(ROOT + "meshy/pack_list.json"))
def src(n):
    for d in ("meshy/v3/", "meshy/tex/", "meshy/prep/", "glb/"):
        p = ROOT + d + n + ".glb"
        if os.path.exists(p): return p
    raise FileNotFoundError(n)
tot = 0; rows = []
for n in names:
    s = src(n); t = TMP + n + ".glb"
    # colliders stay plain float GLBs (no quantization / meshopt): physics reads the raw vertex data
    args = ["gltfpack", "-i", s, "-o", t, "-noq", "-kn", "-km"] if n.endswith("_col") else ["gltfpack", "-i", s, "-o", t, "-c", "-kn", "-km"]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode: print("FAIL", n, r.stderr[:300]); sys.exit(1)
    if r.stderr.strip(): rows.append((n, r.stderr.strip()[:120]))
    if n.endswith("_col"):
        # a fully see-through material (invisible but loaded = solid), plus a pink see-through copy for "pads"
        from pygltflib import GLTF2, Material, PbrMetallicRoughness
        for suf, rgba in (("", [0, 0, 0, 0]), ("v", [1, 0, 1, 0.35])):
            g = GLTF2().load(t)
            g.materials = [Material(name="collider", alphaMode="BLEND", doubleSided=True, pbrMetallicRoughness=PbrMetallicRoughness(baseColorFactor=rgba, metallicFactor=0, roughnessFactor=1))]
            for m in g.meshes:
                for pr in m.primitives: pr.material = 0
            tt = TMP + n + suf + "_m.glb"; g.save_binary(tt)
            with gzip.open(OUT + n + suf + ".glb.gz", "wb", compresslevel=9) as z: z.write(open(tt, "rb").read())
            tot += os.path.getsize(OUT + n + suf + ".glb.gz")
        continue
    with gzip.open(OUT + n + ".glb.gz", "wb", compresslevel=9) as z: z.write(open(t, "rb").read())
    tot += os.path.getsize(OUT + n + ".glb.gz")
for f in os.listdir(ROOT + "snd"): shutil.copy(ROOT + "snd/" + f, OUT + f); tot += os.path.getsize(OUT + f)
for n, m in rows: print("warn", n, m)
print("files", len(os.listdir(OUT)), "total MB", round(tot / 1e6, 1))
