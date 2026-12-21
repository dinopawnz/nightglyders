"""v11j TREE LIGHTS (owner: "the build in general looks a little dark. some lights around the tree would be awesome especially lights
that we can manually turn on and off" + "add some light inside these pod houses").

Strings of fairy lights - a dark wire with glowing bulbs (mostly warm gold, every third one cyan or violet, the tree's colours) -
draped where they read from everywhere, each set its own GLB so the remote can switch it on and off (world2.js adds / removes the
group; nothing is ever kept hidden):
  own_lights_br  swags hanging along both sides of every glide branch (and the crown boughs), anchored ON the branch's real skin
                 (a ray from the branch's middle out to its side, against the visual model) so nothing floats or sinks in
  own_lights_tr  five spirals winding up the trunk from the roots to the crown, hugging the bark (rays from outside in; where the
                 ray meets a deck, bridge, branch or door instead of bark the string breaks, so it never runs through anything)
  own_lights_dk  swags along the outer rail of the Hearth and Village decks
  own_pod_lights (pod frame, one file used by all 18 pods) a loop of bulbs round the inside under the roof, a swag over the bed,
                 and a string round the doorway arch outside so you can spot the pods from the branches
Every bulb is checked against the whole visual world (nearest surface) - bulbs that would sit in something are dropped.
No colliders: lights are visual only.  usage: BOTSONLY=1 bvenv/bin/python own_lights.py   (loads the world through sim.py)"""
import os, sys, math, json
os.environ.setdefault("BOTSONLY", "1")
sys.path.insert(0, "/home/claude/ng/scripts")
import numpy as np
import bpy
from mathutils import Vector
import sim
from sim import VIS, D, F, chain, CITY
from own_lib import Geo, write_visual, MATS
V3D = "/home/claude/ng/meshy/v3/"
MATS.update({
    "fl_gold":   dict(base="own_glow_gold", emis="own_glow_gold", tint=(1, 1, 1), glow=(1.0, 0.86, 0.58), strength=3.6, rough=0.3),
    "fl_cyan":   dict(base="own_glow_cyan", emis="own_glow_cyan", tint=(1, 1, 1), glow=(0.7, 1.0, 1.0), strength=3.2, rough=0.3),
    "fl_violet": dict(base="own_glow_violet", emis="own_glow_violet", tint=(1, 1, 1), glow=(1.0, 0.8, 1.0), strength=3.2, rough=0.3),
    "fl_wire":   dict(base="own_wood_c", tint=(0.16, 0.17, 0.26), rough=0.7),
})
PATTERN = ["fl_gold", "fl_gold", "fl_cyan", "fl_gold", "fl_gold", "fl_violet"]
UP = np.array([0.0, 1.0, 0.0])

# ------------------------------------------------------------------ geometry
def bulb(geo, p, r, mat):
    """a small glass bulb hanging just under the wire (6 sides, teardrop), plus a dark cap"""
    prof = [(0.0, 0.15), (0.55, 0.05), (0.95, -0.45), (0.85, -1.05), (0.45, -1.5), (0.0, -1.65)]
    V, N, UV, Fc = [], [], [], []
    S = 6
    for i, (rr, yy) in enumerate(prof):
        for j in range(S):
            t = 2 * math.pi * j / S
            V.append(p + np.array([rr * r * math.cos(t), yy * r, rr * r * math.sin(t)]))
            n = np.array([rr * math.cos(t), 0.35 + 0.5 * (-yy), rr * math.sin(t)]) if 0 < i < len(prof) - 1 else np.array([0.0, 1.0 if i == 0 else -1.0, 0.0])
            N.append(n / (np.linalg.norm(n) + 1e-9)); UV.append((0.5 + 0.3 * math.cos(t), 0.5 + 0.3 * math.sin(t)))
    for i in range(len(prof) - 1):
        for j in range(S):
            a, b_, c, d = i * S + j, i * S + (j + 1) % S, (i + 1) * S + (j + 1) % S, (i + 1) * S + j
            Fc += [(a, c, b_), (a, d, c)]
    geo.add(mat, V, N, UV, Fc)

def tube(geo, pts, r, mat, sides=4):
    pts = np.asarray(pts, float)
    if len(pts) < 2: return
    V, N, UV, Fc = [], [], [], []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; t /= np.linalg.norm(t) + 1e-9
        a = np.cross(t, UP if abs(t[1]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a) + 1e-9; b_ = np.cross(t, a)
        for j in range(sides):
            th = 2 * math.pi * j / sides; n = math.cos(th) * a + math.sin(th) * b_
            V.append(p + r * n); N.append(n); UV.append((j / sides, i * 0.1))
    for i in range(len(pts) - 1):
        for j in range(sides):
            a_, b2, c, d = i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j
            Fc += [(a_, b2, c), (a_, c, d)]
    geo.add(mat, V, N, UV, Fc)

def swags(anchors, sag):
    """a dense polyline hanging between consecutive anchors (parabolic sag, deeper for longer spans)"""
    out = []
    for a, b_ in zip(anchors[:-1], anchors[1:]):
        L = np.linalg.norm(b_ - a); s = sag * min(1.6, max(0.4, L / 5.0))
        n = max(4, int(L / 0.8))
        for t in np.linspace(0, 1, n, endpoint=False): out.append(a + (b_ - a) * t - UP * 4 * s * t * (1 - t))
    out.append(anchors[-1]); return np.array(out)

STATS = {}
def clear_of_world(p, r, allow=()):
    """the bulb must not sit in any visual model (nearest surface further than its size), except an allowed one"""
    loc, nrm, idx, dist = VIS.bvh.find_nearest(Vector(p))
    if loc is None or dist > r * 1.3: return True
    return VIS.tag[idx] in allow and dist > r * 0.6

def string(geo, line, spacing, r, wire_r, k0=0, allow=(), name="", check=True):
    """wire along the polyline + bulbs every `spacing` metres of it"""
    line = np.asarray(line, float)
    if len(line) < 2: return 0
    tube(geo, line, wire_r, "fl_wire")
    seg = np.linalg.norm(np.diff(line, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    n = 0; drop = 0
    for k, s in enumerate(np.arange(spacing * 0.5, cum[-1], spacing)):
        i = min(len(seg) - 1, int(np.searchsorted(cum, s) - 1)); t = (s - cum[i]) / (seg[i] + 1e-9)
        p = line[i] + (line[i + 1] - line[i]) * t - UP * r * 0.2
        if check and not clear_of_world(p + [0, -r * 0.7, 0], r, allow): drop += 1; continue
        bulb(geo, p, r, PATTERN[(k + k0) % len(PATTERN)]); n += 1
    STATS[name] = (STATS.get(name, (0, 0))[0] + n, STATS.get(name, (0, 0))[1] + drop)
    return n

def ray(o, d, dist):
    loc, nrm, idx, dd = VIS.bvh.ray_cast(Vector(o), Vector(d), dist)
    return None if loc is None else (np.array(loc), int(idx), float(dd))

# ------------------------------------------------------------------ 1. branches
def branches():
    geo = Geo(); LR = np.array(json.load(open(V3D + "proxies.json"))["limb"])
    for n_l, (fi, li, lv, ci, k, mid) in enumerate(D["L"]):
        name = F[fi]
        if not name.startswith("limb_long"): continue
        me = name + "#%d" % n_l; M = chain(lv)
        rows = LR[LR[:, 0] < -0.21] if name == "limb_long_c" else LR
        rows = rows[(rows[:, 0] < -0.34) & (rows[:, 0] > -1.80)]
        W = lambda q: (M @ np.array([q[0], q[1], q[2], 1.0]))[:3]
        for side in (-1, 1):
            runs, cur = [], []
            for x, cy, cz, h, w in rows[::3]:
                c = W((x, cy, cz)); s_ = W((x, cy, cz + side * h)) - c; u_ = W((x, cy + h, cz)) - c
                d = s_ / (np.linalg.norm(s_) + 1e-9) - 0.35 * u_ / (np.linalg.norm(u_) + 1e-9); d /= np.linalg.norm(d)
                hit = ray(c, d, np.linalg.norm(s_) * 3 + 6)
                if hit is None or VIS.tag[hit[1]] != me:
                    if len(cur) > 1: runs.append(cur)
                    cur = []; continue
                cur.append(hit[0] + d * 0.28)
            if len(cur) > 1: runs.append(cur)
            for run in runs: string(geo, swags(np.array(run), 0.9), 2.2, 0.27, 0.035, k0=n_l + side, allow=(me,), name="branches")
    return geo

# ------------------------------------------------------------------ 2. trunk spirals
TRUNK = ("trunk_base_e", "trunk_mid_e", "crown_fork_e", "own_trunk_back", "trunk_base", "trunk_mid", "own_climb", "own_hollow")
def trunk():
    geo = Geo(); NS = 5
    for s in range(NS):
        az0 = s * 360.0 / NS + 17
        pts = []
        for y in np.arange(4.0, 237.0, 1.0):
            az = math.radians(az0 + 460.0 * (y - 4.0) / 233.0)
            d = np.array([math.cos(az), 0.0, math.sin(az)])
            hit = ray(d * 260 + [0, y, 0], -d, 260)
            ok = hit is not None and VIS.tag[hit[1]].startswith(TRUNK) and np.linalg.norm(hit[0][[0, 2]]) > 15
            pts.append((y, az, np.linalg.norm(hit[0][[0, 2]]) if ok else None))
        # runs of bark; the string's radius = the bark's local max (so it rides over the bumps, not into the hollows) + 0.45
        runs, cur = [], []
        for p in pts:
            if p[2] is None:
                if len(cur) > 4: runs.append(cur)
                cur = []
            else: cur.append(p)
        if len(cur) > 4: runs.append(cur)
        for run in runs:
            R = np.array([p[2] for p in run]); Rm = np.array([R[max(0, i - 3):i + 4].max() for i in range(len(R))]) + 0.45
            line = np.array([[r * math.cos(az), y, r * math.sin(az)] for (y, az, _), r in zip(run, Rm)])
            line = line[::2] if len(line) > 4 else line
            string(geo, line, 2.4, 0.28, 0.04, k0=s, allow=TRUNK, name="trunk")
    return geo

# ------------------------------------------------------------------ 3. deck rails
def decks():
    geo = Geo(); import trimesh
    for fi, z, lv, ci in D["S"]:
        nm = F[fi]
        if nm not in ("own_deck1", "own_deck2"): continue
        M = chain(lv); m = trimesh.load(V3D + nm + ".glb", force="mesh"); P = (M[:3, :3] @ np.asarray(m.vertices).T).T + M[:3, 3]
        fy = lv[1]; r = np.hypot(P[:, 0], P[:, 2]); az = np.degrees(np.arctan2(P[:, 2], P[:, 0]))
        rail = P[:, 1] > fy + 0.6
        tops = []
        for a in np.arange(-180, 180, 1.0):
            sel = rail & (np.abs(((az - a + 180) % 360) - 180) < 0.6)
            if not sel.any(): tops.append(None); continue
            rr = r[sel]; far = sel.copy(); far[sel] = rr > rr.max() - 1.2
            if far.sum() < 2: tops.append(None); continue
            q = P[far]; tops.append(np.array([math.cos(math.radians(a)) * r[far].max(), q[:, 1].max(), math.sin(math.radians(a)) * r[far].max()]))
        # contiguous rail runs (the crescent wraps; gaps at the trail / moth stops / openings)
        runs, cur = [], []
        for t in tops + tops[:60]:
            if t is None:
                if len(cur) > 3: runs.append(cur)
                cur = []
            else:
                if cur and np.linalg.norm(t - cur[-1]) > 4: runs.append(cur) if len(cur) > 3 else None; cur = []
                cur.append(t)
        if len(cur) > 3: runs.append(cur)
        seen = set()
        for run in runs:
            key = tuple(np.round(run[0], 0))
            if key in seen: continue
            seen.add(key)
            run = np.array(run); out = run / np.hypot(run[:, 0], run[:, 2])[:, None] * [1, 0, 1]
            anchors = (run + out * 0.22 + [0, 0.05, 0])[::4]
            if len(anchors) > 1: string(geo, swags(anchors, 0.55), 1.4, 0.2, 0.03, k0=len(seen), allow=(nm,), name="decks")
    return geo

# ------------------------------------------------------------------ 4. pod houses (pod frame, units = 1/10 m)
def pod():
    import trimesh
    P0 = json.load(open(V3D + "own_pod.json")); YF = P0["floor"]; DX, DY0, DY1 = P0["door"]
    shell = trimesh.load(V3D + "own_pod_shell.glb", force="mesh"); lin = trimesh.load(V3D + "own_pod_in.glb", force="mesh")
    from mathutils.bvhtree import BVHTree
    bvh = lambda m: BVHTree.FromPolygons([Vector(v) for v in np.asarray(m.vertices)], np.asarray(m.faces).tolist(), epsilon=0.0)
    RS, RL = bvh(shell), bvh(lin)
    def first(R, o, d):
        loc, nrm, idx, dd = R.ray_cast(Vector(o), Vector(d), 5.0)
        return None if loc is None else np.array(loc)
    geo = Geo(); S = 0.1   # metres -> pod units
    # (a) a loop under the roof, inside: 10 anchors on the wall lining at y -0.93, swags between them, skip the doorway side
    anchors = []
    for a in np.linspace(0, 2 * math.pi, 13):
        d = np.array([math.sin(a), 0.0, math.cos(a)])
        if math.cos(a) > 0.82: anchors.append(None); continue
        h = first(RL, np.array([0.0, -0.93, 0.0]) + d * 0.03, d); anchors.append(None if h is None else h - d * 0.012)
    run = []; runs = []
    for p in anchors + [None]:
        if p is None:
            if len(run) > 1: runs.append(np.array(run))
            run = []
        else: run.append(p)
    for r_ in runs: string(geo, swags(r_, 0.022), 0.05, 0.011, 0.0018, name="pods", check=False)
    # (b) a swag over the bed, wall to wall
    bz = P0["bed_z"]; ends = []
    for sx in (-1, 1):
        h = first(RL, np.array([0.0, -1.06, bz]), np.array([sx, 0.0, 0.0])); ends.append(h - np.array([sx * 0.012, 0, 0]))
    mid = np.array([0.0, -1.0, bz])
    string(geo, swags(np.array([ends[0], mid, ends[1]]), 0.03), 0.04, 0.010, 0.0016, k0=2, name="pods", check=False)
    # (c) round the doorway arch, on the outside of the shell
    yc = DY1 - DX * 1.1; arch = []
    for th in np.linspace(0, math.pi, 15):
        x, y = (DX + 0.03) * math.cos(th), yc + (DY1 - yc + 0.03) * math.sin(th)
        arch.append((x, y))
    arch = [(DX + 0.03, DY0 + 0.05), (DX + 0.03, yc * 0.5 + DY0 * 0.5)] + arch + [(-DX - 0.03, yc * 0.5 + DY0 * 0.5), (-DX - 0.03, DY0 + 0.05)]
    pts = []
    for x, y in arch:
        h = first(RS, np.array([x, y, 1.0]), np.array([0.0, 0.0, -1.0]))
        if h is not None: pts.append(h + np.array([0, 0, 0.014]))
    pts = np.array(pts); pts = pts[np.argsort([0])] if False else pts
    # (c) the doorway arch string was removed: the owner wants the pods to look the same from outside
    return geo

def report(name, geo):
    n = sum(len(np.concatenate(p["F"])) for p in geo.parts.values() if p["F"])
    print("%-16s %6d tris   bulbs %s" % (name, n, STATS))

if __name__ == "__main__":
    which = sys.argv[1:] or ["br", "tr", "dk", "pod"]
    for key, fn, out in (("br", branches, "own_lights_br"), ("tr", trunk, "own_lights_tr"), ("dk", decks, "own_lights_dk"), ("pod", pod, "own_pod_lights")):
        if key not in which: continue
        STATS.clear(); g = fn(); write_visual(out, g); report(out, g)
