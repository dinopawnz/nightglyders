"""v11l HANGERS + LAMP-POSTS (Antigravity's review: "perimeter gold lanterns and several pod houses have top hanging hooks yet
hover in empty sky with nothing holding them up" / "mount the floating gold lanterns on twisted bioluminescent bark lamp-posts
integrated into the railing").

For every seed lantern and every pod house (their hook = the top of the model) a ray goes straight up through the visual world:
  * something within 34 m above (a branch, a bough, a deck's underside) -> a hanging VINE from the hook up into it (two twisted
    dark strands, a few glowing beads), so it hangs from something real
  * nothing above (the lanterns round the deck rails, and the pairs along the island avenue) -> a LAMP-POST: a twisted bark post
    (the tree's own bark: indigo with cyan veins) rising from the deck rail / the ground beside the lantern, arching over at the top
    to a hook right above it; a small glowing curl at the tip
All of it in one visual model own_hangers.glb (world coordinates, no collider: posts stand on the rail line / beside the avenue,
not in a walkway).  usage: BOTSONLY=1 bvenv/bin/python own_lamps.py"""
import os, sys, math, json
os.environ.setdefault("BOTSONLY", "1")
sys.path.insert(0, "/home/claude/ng/scripts")
import numpy as np
import bpy
from mathutils import Vector
import sim
from sim import VIS, D, F
from own_lib import Geo, write_visual, MATS, sweep
RNG = np.random.default_rng(77)
MATS.update({
    "vine": dict(base="own_bark_c", emis="own_bark_e", tint=(0.42, 0.44, 0.62), glow=(1, 1, 1), strength=1.4, rough=0.85),
    "postbark": dict(base="own_bark_c", normal="own_bark_n", emis="own_bark_e", tint=(0.78, 0.8, 1.0), glow=(1, 1, 1), strength=1.6, rough=0.8),
    "bead": dict(base="own_glow_cyan", emis="own_glow_cyan", tint=(1, 1, 1), glow=(0.7, 1, 1), strength=2.6, rough=0.3),
})
UP = np.array([0.0, 1.0, 0.0])
def ray(o, d, dist):
    h = VIS.ray(np.asarray(o, float), np.asarray(d, float), dist)
    return None if h is None else (np.asarray(h[0]), VIS.tag[h[2]])

def tube(geo, mat, P, R, sides=7, tile=(1.5, 1.0)):
    prof = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    g2 = Geo(); sweep(g2, mat, np.asarray(P, float), prof, tile=tile)
    part = g2.parts[mat]; V = np.concatenate(part["V"]); ring = sides + 1
    for q in range(len(P)): V[q * ring:(q + 1) * ring] = P[q] + (V[q * ring:(q + 1) * ring] - P[q]) * R[q]
    geo.add(mat, V, np.concatenate(part["N"]), np.concatenate(part["UV"]), np.concatenate(part["F"]))

def sphere(geo, mat, c, r):
    V, N, UV, Fc = [], [], [], []
    for i in range(5):
        ph = math.pi * i / 4
        for j in range(7):
            t = 2 * math.pi * j / 6; n = np.array([math.sin(ph) * math.cos(t), math.cos(ph), math.sin(ph) * math.sin(t)])
            V.append(c + r * n); N.append(n); UV.append((0.5, 0.5))
    for i in range(4):
        for j in range(6):
            a, b, c2, d = i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j
            Fc += [(a, b, c2), (a, c2, d)]
    geo.add(mat, V, N, UV, Fc)

def vine(geo, hook, top, k):
    """two strands twisting round each other from the hook up to the anchor, a slight sag, glowing beads every ~2.5 m"""
    L = np.linalg.norm(top - hook); n = max(8, int(L / 0.35))
    side = np.cross(top - hook, [1.0, 0, 0.3]); side /= np.linalg.norm(side) + 1e-9; side2 = np.cross((top - hook) / L, side)
    for s in (0, math.pi):
        P = []
        for i in range(n + 1):
            u = i / n; c = hook + (top - hook) * u
            tw = 2 * math.pi * u * L / 1.6 + s
            P.append(c + 0.07 * (math.cos(tw) * side + math.sin(tw) * side2))
        tube(geo, "vine", P, [0.045] * len(P), sides=5)
    for u in np.arange(1.2 / L, 1, 2.5 / L):
        sphere(geo, "bead", hook + (top - hook) * u, 0.09)

def lamppost(geo, base, hook, k):
    """twisted bark post from base straight up to above the hook, arching over; the lantern hangs from its tip"""
    top_y = hook[1] + 1.6
    h = top_y - base[1]
    P, R = [], []
    n1 = max(10, int(h / 0.6))
    ph = RNG.uniform(0, 6.28)
    for i in range(n1 + 1):                                  # the shaft, a gentle twist, flared foot
        u = i / n1; c = base + np.array([0, h * u, 0]) + 0.12 * np.array([math.cos(ph + u * 9), 0, math.sin(ph + u * 9)]) * (1 - u)
        P.append(c); R.append(0.34 * (1 - u) ** 1.6 + 0.16 + 0.22 * max(0, 0.15 - u) / 0.15)
    a = P[-1]; d = hook + np.array([0, 0.05, 0]) - a; d[1] = 0; Ld = np.linalg.norm(d)
    if Ld > 0.05:
        for i in range(1, 13):                               # the arch over to the hook
            u = i / 12; c = a + d * u + np.array([0, 0.55 * math.sin(math.pi * u) - (1.6 - 0.1) * u ** 3, 0])
            P.append(c); R.append(0.16 - 0.07 * u)
    tube(geo, "postbark", P, R, sides=8, tile=(2.0, 1.2))
    sphere(geo, "bead", P[-1] + np.array([0, 0.12, 0]), 0.16)   # a glowing knot at the tip
    # three little glowing nodes up the shaft
    for u in (0.3, 0.55, 0.8): sphere(geo, "bead", P[int(u * n1)] + np.array([R[int(u * n1)] * 0.9, 0, 0]), 0.07)

def main():
    geo = Geo(); nv = npost = 0; skipped = []
    hooks = []
    for fi, z, lv, ci in D["S"]:
        if F[fi] == "seed_lantern": hooks.append(("lantern", np.array(lv[:3], float) + [0, 0.02, 0]))
    for p in D["POD"]: hooks.append(("pod", np.array(p[0][:3], float) + [0, 0.05, 0]))
    seen = []
    for kind, hk in hooks:
        if any(np.linalg.norm(hk - s) < 0.3 for s in seen): continue       # the lantern list holds some doubles
        seen.append(hk)
        h = ray(hk + [0, 0.2, 0], UP, 34 if kind == "lantern" else 70)
        if h is not None and h[0][1] - hk[1] > 0.6:
            vine(geo, hk, h[0] + [0, 0.25, 0], nv); nv += 1; continue
        if kind == "pod": skipped.append(("pod", hk.round(1))); continue
        # lamp-post: deck rail lanterns -> base on the rail line; island avenue -> base on the ground beside it
        r = math.hypot(hk[0], hk[2]); az = math.atan2(hk[2], hk[0]); radial = np.array([math.cos(az), 0, math.sin(az)])
        base = None
        for back in np.arange(1.5, 12.0, 0.5):               # walk back toward the trunk until something solid is below
            q = hk - radial * back
            g = ray(q + [0, -2.2, 0], -UP, 40)
            if g is not None and hk[1] - g[0][1] < 14: base = g[0]; break
        if base is None:
            g = ray(hk + [0, -2.2, 0], -UP, 40)
            if g is not None: base = g[0] + np.cross(UP, radial) * 2.0
        if base is None: skipped.append(("lantern", hk.round(1))); continue
        lamppost(geo, base, hk, npost); npost += 1
    write_visual("own_hangers", geo)
    print("vines %d, lamp-posts %d, skipped %s" % (nv, npost, skipped))

if __name__ == "__main__": main()
