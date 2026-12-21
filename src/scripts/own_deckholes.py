"""v11h DECK OPENINGS: the glide branch that arrives at a deck runs UNDER that deck for its last ~10 m, so a player walking up it
hits his head on the planks.  Here we find where each arriving branch comes within head height of the deck's underside and
write the opening's outline (deck-local x,z: trunk at the origin, the doorway along +x) to meshy/v3/deck_holes.json.
own_deck.py then cuts the floor there and trims the opening with a carved collar - you run up the branch, out through the
opening, onto the deck.
usage: bvenv/python own_deckholes.py"""
import json, math, re, sys
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

ROOT = "/home/claude/ng/"
src = open(ROOT + "scripts/sim.py").read()
pre = src.split("class Scene")[0].replace("import bpy\n", "").replace("from mathutils import Vector, Matrix\n", "").replace("from mathutils.bvhtree import BVHTree\n", "")
G = {}; exec(pre, G)
D, F, mesh, chain = G["D"], G["F"], G["mesh"], G["chain"]
C = json.load(open(ROOT + "meshy/city.json"))
HEAD = 3.4           # the branch's top within this far under the floor -> it needs an opening (a player + a hop)
MARGIN = 0.15        # gap between the branch and the opening's edge where it pokes through
CORR = 1.5           # half width of the walking corridor over the branch's top
LR = np.array(json.load(open(ROOT + 'meshy/v3/proxies.json'))['limb'])

out = {}
for k in (1, 2):
    A = C["deck_c"][k - 1]; Y0 = C["decks"][k]
    meta = json.load(open(ROOT + "meshy/v3/own_deck%d.json" % k))
    polys = []
    for n_l, (fi, li, lv, ci, kk, mid) in enumerate(D["L"]):
        if not F[fi].startswith("limb_long"): continue
        V, Fc = mesh(F[fi]); M = chain(lv)
        W = (M[:3, :3] @ V.T).T + M[:3, 3]
        r = np.hypot(W[:, 0], W[:, 2])
        a = math.radians(A); ca, sa = math.cos(a), math.sin(a)
        X = W[:, 0] * ca + W[:, 2] * sa; Z = -W[:, 0] * sa + W[:, 2] * ca
        fn = np.cross(W[Fc[:, 1]] - W[Fc[:, 0]], W[Fc[:, 2]] - W[Fc[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
        if np.mean(fn[:, 1]) < -0.05: fn = -fn
        near = (r[Fc].max(1) < meta["R1"] + 2) & (r[Fc].min(1) > 30)
        ymax, ymin = W[Fc, 1].max(1), W[Fc, 1].min(1)
        slab = near & (ymax > Y0 - 0.4) & (ymin < Y0 + 0.3)                      # (a) where the branch pokes through the planks
        tri = Fc[slab]
        # (b) a corridor over the branch's walkable top line (its crest) wherever that line is within head height of the floor
        rows = LR[LR[:, 0] < -0.21] if F[fi] == "limb_long_c" else LR
        cr = np.array([(M @ np.array([x, cy + h, cz, 1.0]))[:3] for x, cy, cz, h, w in rows])
        cr = cr[(cr[:, 1] > Y0 - HEAD) & (cr[:, 1] < Y0 + 0.3)]
        corridor = None
        if len(cr) > 1:
            from shapely.geometry import LineString
            corridor = LineString([(px * ca + pz * sa, -px * sa + pz * ca) for px, py, pz in cr]).buffer(CORR, cap_style=1)
        if not len(tri): continue
        ps = [Polygon([(X[i], Z[i]) for i in t]) for t in tri]
        ps = [p.buffer(0.02) for p in ps if p.area > 1e-6]
        u = unary_union(ps).buffer(MARGIN, join_style=1)
        if corridor is not None: u = u.union(corridor)
        loc_az = math.degrees(math.atan2(u.centroid.y, u.centroid.x))
        if not (meta["span"][0] - 2 < loc_az < meta["span"][1] + 2): continue
        print("deck %d: branch #%d (%s) comes within %.1f m of the floor over %.1f m2 at local az %.1f" % (k, n_l, F[fi], HEAD, u.area, loc_az))
        polys.append((n_l, u))
    holes = []
    for n_l, u in polys:
        # only the ARRIVING route branch needs a walk-through opening (the leaving ones rise out of the deck by themselves)
        if not any(abs(((R["az_dn"] - A) - math.degrees(math.atan2(u.centroid.y, u.centroid.x)) + 180) % 360 - 180) < 8 for R in C["route"] if R["k"] == k - 1): continue
        h = u.buffer(0.9, join_style=1).buffer(-0.9, join_style=1)
        if h.geom_type != "Polygon": h = max(h.geoms, key=lambda g: g.area)
        ring = np.array(Polygon(h.exterior).simplify(0.12).exterior.coords[:-1])
        for _ in range(3):                                    # Chaikin: a smooth, flowing outline (no union-of-triangles wobble)
            nx = np.roll(ring, -1, 0); ring = np.stack([0.75 * ring + 0.25 * nx, 0.25 * ring + 0.75 * nx], 1).reshape(-1, 2)
        h = Polygon(ring).simplify(0.03)
        holes.append({"branch": n_l, "ring": [[round(x, 3), round(z, 3)] for x, z in h.exterior.coords[:-1]]})
        rs = [math.hypot(x, z) for x, z in h.exterior.coords]
        print("   -> opening for #%d: %.1f m2, r %.1f..%.1f, %d points" % (n_l, h.area, min(rs), max(rs), len(h.exterior.coords) - 1))
    out[str(k)] = holes
json.dump(out, open(ROOT + "meshy/v3/deck_holes.json", "w"), indent=1)
print("wrote deck_holes.json")
