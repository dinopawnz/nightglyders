"""v11h: pick each pod house's door direction (sideways either way, toward the trunk, away) so that you can glide in from a
branch above it: the first that has a clear glide line wins -> meshy/v3/own_pod_ry.json (make_mml.py uses it)."""
import sys, json, math, os
sys.path.insert(0, "/home/claude/ng/scripts"); os.environ["BOTSONLY"] = "1"
import numpy as np
from sim import COL, D, F, chain, ROOT, first_hit, lvl_mat
PJ = json.load(open(ROOT + "meshy/v3/own_pod.json"))
LRp = np.array(json.load(open(ROOT + "meshy/v3/proxies.json"))["limb"]); crests = []
for n_l, (fi, li, lv, ci, kk, mid) in enumerate(D["L"]):
    if not F[fi].startswith("limb_long"): continue
    M = chain(lv); crests.append(np.array([(M @ np.array([x, cy + h, cz, 1.0]))[:3] for x, cy, cz, h, w in LRp]))
CR_ = np.concatenate(crests)
def glide_ok(M):
    porch = (M @ np.array([0, PJ["floor"] + 0.002, PJ["porch_z"], 1.0]))[:3]
    door_dir = M[:3, :3] @ np.array([0, 0, 1.0]); door_dir[1] = 0; door_dir /= np.linalg.norm(door_dir)
    for ci_ in np.where((CR_[:, 1] > porch[1] + 4) & (CR_[:, 1] < porch[1] + 40))[0]:
        q = CR_[ci_]; tg = CR_[min(ci_ + 1, len(CR_) - 1)] - CR_[max(ci_ - 1, 0)]; tg[1] = 0
        if np.linalg.norm(tg) < 1e-6 or np.linalg.norm(tg) > 20: continue
        side = np.cross([0, 1.0, 0], tg / np.linalg.norm(tg))
        for sg_ in (1, -1):
            s0 = q + [0, 1.2, 0]; s1 = q + side * sg_ * 7.0 + [0, -0.8, 0]
            if first_hit([COL], s0, (s1 - s0) / np.linalg.norm(s1 - s0), np.linalg.norm(s1 - s0)) is not None: continue
            d = (porch + [0, 1.2, 0]) - s1; hd = math.hypot(d[0], d[2]); dy = -d[1]
            if hd < 4 or dy / hd < 1 / 3.5: continue
            if (-d[[0, 2]] / hd) @ door_dir[[0, 2]] < 0.4: continue
            L_ = np.linalg.norm(d)
            if first_hit([COL], s1, d / L_, L_ - 0.3) is None: return True
    return False
out = []
for k, (lv,) in enumerate(D["POD"]):
    x, y, z = lv[0], lv[1], lv[2]; sg_ = 1 if k % 2 == 0 else -1
    cands = [math.degrees(math.atan2(-z * sg_, x * sg_)), math.degrees(math.atan2(z * sg_, -x * sg_)), math.degrees(math.atan2(-x, -z)), math.degrees(math.atan2(x, z))]
    cands += [c + d for c in cands[:2] for d in (-35, 35)]
    pick = None
    for c in cands:
        M = lvl_mat([x, y, z, 0, c, 0, 10, 10, 10])
        if glide_ok(M): pick = c; break
    print("pod %d: %s" % (k, "door at %.0f deg" % pick if pick is not None else "no glide line any way round (kept sideways)"))
    out.append(round(pick if pick is not None else cands[0], 2))
json.dump(out, open(ROOT + "meshy/v3/own_pod_ry.json", "w"))
