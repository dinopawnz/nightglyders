import sys, json, math; sys.argv=['x']; sys.path.insert(0,'/home/claude/ng/scripts')
import numpy as np, sim
from sim import COL, VIS
out = {}
for k, name in ((1, "own_deck1"), (2, "own_deck2")):
    d = json.load(open('/home/claude/ng/meshy/v3/%s.json' % name)); A, yd = d["A"], d["y"]
    # where the doorway comes out: walk out along A until the deck floor starts
    for r in np.arange(50, 100, 0.5):
        p = np.array([r * math.cos(math.radians(A)), yd + 2.0, r * math.sin(math.radians(A))])
        h = COL.ray(p, np.array([0, -1.0, 0]), 3.0)
        if h is not None and abs(h[0][1] - yd) < 0.3:
            up = COL.ray(p - [0, 1.7, 0], np.array([0, 1.0, 0]), 20)
            if up is None or up[0][1] > yd + 12: r_out = r; break
    print(name, "A %.1f y %.2f doorway opens onto the deck at r %.1f" % (A, yd, r_out))
    best = []
    disc = [(0, 0)] + [(rr * math.cos(t), rr * math.sin(t)) for rr in (4, 8, 11) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    for da in np.arange(-60, 61, 3):
        for r in np.arange(r_out + 8, 100, 2):
            a = math.radians(A + da); c = np.array([r * math.cos(a), yd, r * math.sin(a)])
            ok = True
            for dx, dz in disc:
                q = c + [dx, 0, dz]
                h = COL.ray(q + [0, 2.0, 0], np.array([0, -1.0, 0]), 3.0)
                if h is None or abs(h[0][1] - yd) > 0.35: ok = False; break
                for S in (COL, VIS):
                    u = S.ray(q + [0, 0.4, 0], np.array([0, 1.0, 0]), 24.0)
                    if u is not None: ok = False; break
                if not ok: break
            if not ok: continue
            dist = math.hypot(c[0] - r_out * math.cos(math.radians(A)), c[2] - r_out * math.sin(math.radians(A)))
            best.append((float(abs(dist - 24) + (0 if abs(da) > 7 else 50)), float(round(da, 1)), float(round(r, 1)), [round(float(v), 2) for v in c], float(round(dist, 1))))
    best.sort(); print("  candidates (score, d_az, r, centre, dist from door):", best[:8], "of", len(best))
    out[k] = dict(A=A, y=yd, r_out=float(r_out), best=best[:20])
json.dump(out, open('/home/claude/ng/tmp/bounce_place.json', 'w'))
