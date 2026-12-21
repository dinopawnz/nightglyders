"""BOT TEST: real ray physics against the build's own solid shapes (the same _col files Otherside gets), plus the visible models.
 - floor check: everywhere you can SEE a surface from above, is there a solid floor right there? (fall-through / invisible ledge)
 - wall check: walking at body height into any visible thing - do you bump into it? (walk-through)
 - z-fighting check: two visible surfaces at the same depth
 - bots: walk the island to the gate, Root Hall, ride the elevator, cross the bridges + tunnels + decks, climb every branch pair with
   real jumps, the crown, the cave ramp + Roost Rush pads.
usage: sim.py [quick]"""
import bpy
import json, os, math, re, sys, os, random
import numpy as np
import pygltflib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = "/home/claude/ng/"
DIRS = [ROOT + "meshy/v3/", ROOT + "meshy/tex/", ROOT + "meshy/prep/", ROOT + "glb/"]
html = open(ROOT + "nightglyders2.html").read()
D = json.loads(re.search(r"const D = (\{.*?\});\n", html).group(1))
F = D["F"]
CITY = json.load(open(ROOT + "meshy/city.json"))

_cache = {}
def mesh(name):
    if name in _cache: return _cache[name]
    for d in DIRS:
        p = d + name + ".glb"
        if os.path.exists(p): break
    else: raise FileNotFoundError(name)
    g = pygltflib.GLTF2().load(p); blob = g.binary_blob(); Vs, Fs, o = [], [], 0
    def node_mats():
        out = []
        def walk(ni, M):
            n = g.nodes[ni]; L = np.eye(4)
            if n.matrix: L = np.array(n.matrix).reshape(4, 4).T
            else:
                T = np.eye(4); R = np.eye(4); S = np.eye(4)
                if n.translation: T[:3, 3] = n.translation
                if n.rotation:
                    x, y, z, w = n.rotation
                    R[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
                if n.scale: S[0, 0], S[1, 1], S[2, 2] = n.scale
                L = T @ R @ S
            M2 = M @ L
            if n.mesh is not None: out.append((n.mesh, M2))
            for c in n.children or []: walk(c, M2)
        for ni in g.scenes[g.scene or 0].nodes: walk(ni, np.eye(4))
        return out
    for mi, M in node_mats():
        for pr in g.meshes[mi].primitives:
            a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            st = bv.byteStride or 12                                  # (v11: the unpacked visuals are interleaved)
            raw = np.frombuffer(blob, np.uint8, st * (a.count - 1) + 12, (bv.byteOffset or 0) + (a.byteOffset or 0))
            v = np.lib.stride_tricks.as_strided(raw, (a.count, 12), (st, 1)).copy().view(np.float32).reshape(-1, 3).astype(np.float64)
            v = (M[:3, :3] @ v.T).T + M[:3, 3]
            a2 = g.accessors[pr.indices]; bv2 = g.bufferViews[a2.bufferView]
            f = np.frombuffer(blob, dtype={5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a2.componentType], count=a2.count, offset=(bv2.byteOffset or 0) + (a2.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
            Vs.append(v); Fs.append(f + o); o += len(v)
    _cache[name] = (np.concatenate(Vs), np.concatenate(Fs)); return _cache[name]

def lvl_mat(t):
    x, y, z, rx, ry, rz, sx, sy, sz = t
    def R(a, ax):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        M = np.eye(4)
        if ax == "x": M[1:3, 1:3] = [[c, -s], [s, c]]
        if ax == "y": M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
        if ax == "z": M[0:2, 0:2] = [[c, -s], [s, c]]
        return M
    T = np.eye(4); T[:3, 3] = [x, y, z]; S = np.diag([sx, sy, sz, 1])
    return T @ R(rx, "x") @ R(ry, "y") @ R(rz, "z") @ S
def chain(lv):
    M = np.eye(4)
    for k in range(len(lv) // 9): M = M @ lvl_mat(lv[k * 9:k * 9 + 9])
    return M
def S3M(x, y, z, s, ry=0): return lvl_mat([x, y, z, 0, ry, 0, s, s, s])

class Scene:
    """one=True (every collider scene, v9): like Otherside, a ray only stops on the FRONT of a triangle - a back face is passed
    straight through.  v8's tester counted both sides, so it passed open / wrong-way sheets that you fell through in the game."""
    def __init__(s, one=False): s.V = []; s.F = []; s.tag = []; s.n = 0; s.one = one
    def add_box(s, M, w, h, d, tag):
        x, y, z = w / 2, h / 2, d / 2
        v = np.array([[-x, -y, -z], [x, -y, -z], [x, -y, z], [-x, -y, z], [-x, y, -z], [x, y, -z], [x, y, z], [-x, y, z]])
        f = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6], [0, 4, 5], [0, 5, 1], [1, 5, 6], [1, 6, 2], [2, 6, 7], [2, 7, 3], [3, 7, 4], [3, 4, 0]])
        w_ = (M[:3, :3] @ v.T).T + M[:3, 3]
        s.V.append(w_); s.F.append(f + s.n); s.tag += [tag] * len(f); s.n += len(w_)
    def add(s, name, M, tag):
        v, f = mesh(name)
        w = (M[:3, :3] @ v.T).T + M[:3, 3]
        s.V.append(w); s.F.append(f + s.n); s.tag += [tag] * len(f); s.n += len(w)
    def build(s):
        V = np.concatenate(s.V); Fa = np.concatenate(s.F)
        s.Vn, s.Fn = V, Fa
        s.bvh = BVHTree.FromPolygons([Vector(p) for p in V], Fa.tolist(), epsilon=0.0)
        s.tag = np.array(s.tag)
        print("  scene", len(Fa), "triangles")
        return s
    def ray(s, o, d, dist=1e4):
        loc, nrm, idx, dd = s.bvh.ray_cast(Vector(o), Vector(d), dist)
        if loc is None: return None
        if s.one:
            gone = 0.0
            while loc is not None and np.dot(np.array(nrm), d) > 0:          # a back face: Otherside lets you through
                gone += dd + 1e-4
                if gone >= dist: return None
                loc, nrm, idx, dd = s.bvh.ray_cast(loc + Vector(d) * 1e-4, Vector(d), dist - gone)
            if loc is None: return None
            dd += gone
        n = np.array(nrm)
        if np.dot(n, d) > 0: n = -n            # the face as seen from the ray's side
        return (np.array(loc), n, int(idx), float(dd))

# ---------------------------------------------------------------- assemble the world exactly as the MML does
VIS, COL = Scene(), Scene(one=True)
E = D["E"]; A = D["A"]
def add_both(fi_or_name, ci, M, tag):
    VIS.add(fi_or_name, M, tag)
    if ci: COL.add(ci, M, tag)
for fi, z, lv, ci in D["S"]:
    add_both(F[fi], F[ci] if ci >= 0 else None, chain(lv), F[fi])
for ci in D.get("CO", []): COL.add(F[ci], np.eye(4), "trunk_col")
for n_l, (fi, li, lv, ci, k, mid) in enumerate(D["L"]):
    add_both(F[fi], F[ci], chain(lv), F[fi] + ("#%d" % n_l if F[fi].startswith("limb_long") else ""))
for (lv,) in D["POD"]:
    add_both("own_pod_shell", "own_pod_col", chain(lv), "pod_house"); VIS.add("own_pod_in", chain(lv), "pod_house")
for x, y, z, s, zn in D["H"]: add_both("hearth", "hearth_col", S3M(x, y, z, s), "hearth")
for x, y, z, ry, s, zn in D["C"]: add_both("bark_critter", "bark_critter_col", lvl_mat([x, y, z, 0, ry, 0, s, s, s]), "bark_critter")
# the arena (floor up), lit roosts down
PADY = A["cf"] - A["pad_top"] * A["pad_s"]
SIDE = {"red": (-1, 1), "teal": (1, 1), "mustard": (-1, -1), "cream": (1, -1)}
for x, z, a in A["petals"]:      # (v9: crew pads on the diagonals, each pad at its own height so overlaps don't flicker)
    dx, dz = x - A["c"][0], z - A["c"][1]; mid = math.hypot(dx, dz) < 3; axis = not mid and (abs(dx) < 3 or abs(dz) < 3)
    crew = None if mid or axis else [c for c, (sx, sz) in SIDE.items() if np.sign(dx) == sx and np.sign(dz) == sz][0]
    y0 = PADY + (0.12 if mid else 0.06 if crew else 0)
    add_both("own_pad_" + crew if crew else "own_pad", "own_pad_col", lvl_mat([x, y0, z, 0, a, 0, A["pad_s"], A["pad_s"], A["pad_s"]]), "arena_pad")
# landing shields are in place (pod away), the lid is CLOSED (pod away from the Root Hall) unless a test moves the pod there
SHIELD = {}
for k, (name, y, az, gate, call, zn) in enumerate(E["stops"]):
    if gate == "door":                                       # v11: the treehouse's lift door (closed while the pod is away)
        SHIELD[k] = Scene(one=True); SHIELD[k].add("own_th_door_col", lvl_mat([0, y, 0, 0, 90 - az, 0, 1, 1, 1]), "shield")
    elif gate:
        M = lvl_mat([0, y, 0, 0, 90 - az, 0, 1, 1, 1]) @ lvl_mat([0, gate[1], gate[0], -90, 0, 0, gate[2], gate[2], gate[2]])
        SHIELD[k] = Scene(one=True); SHIELD[k].add("own_pad_col", M, "shield")
    VIS.add("seed_lantern", S3M(call[0], call[1], call[2], 2.0), "seed_lantern")
# v9 GATE: every collider must be a CLOSED solid with every edge used once each way (else: you sink in / fall through in the game)
def closed_ok(name):
    v, f = mesh(name); P = np.round(v, 4); u, inv = np.unique(P, axis=0, return_inverse=True); G = inv.reshape(-1)[f]
    D_ = {}
    for a_, b_, c_ in G:
        for x_, y_ in ((a_, b_), (b_, c_), (c_, a_)): D_[(x_, y_)] = D_.get((x_, y_), 0) + 1
    return sum(1 for (x_, y_) in D_ if (y_, x_) not in D_)
COLFILES = sorted(set([F[ci] for fi, z, lv, ci in D["S"] if ci >= 0] + [F[ci] for ci in D.get("CO", [])] + [F[l[3]] for l in D["L"]] +
                      ["own_pod_col", "hearth_col", "bark_critter_col", "own_pad_col", "own_perch_col"]))
# the Meshy bark's own solids are a SECOND layer (their source is too messy to close fully); the closed dark-bark lining just behind
# them (own_trunk_back_col) is what stops you - so they are reported, not failed
BACKED = {"trunk_base_e_col", "trunk_mid_e_col", "crown_fork_e_col"}
OPEN_ = [(n, k) for n in COLFILES for k in [closed_ok(n)] if k]
BADCOL = [b for b in OPEN_ if b[0] not in BACKED]
print(("  PASS " if not BADCOL else "  FAIL ") + "every collider is a closed solid (%d files)%s" % (len(COLFILES), "" if not BADCOL else ": " + ", ".join("%s (%d open edges)" % b for b in BADCOL)))
if [b for b in OPEN_ if b[0] in BACKED]: print("        (bark second layer, backed by the closed lining: " + ", ".join("%s %d open edges" % b for b in OPEN_ if b[0] in BACKED) + ")")
res_gate = not BADCOL
VIS.build(); COL.build()
for k in SHIELD: SHIELD[k].build()
# moving things get their own little scenes (pod at a stop, the lid)
def pod_scene(k):
    """v9: the pod is the Spire-style boxes of world2.js: a 1.2 m floor of 8 boxes + 16 wall pieces; the 3 facing this stop's bridge are down"""
    sc = Scene(one=True); y = E["stops"][k][1] - E["floor"]; az = E["stops"][k][2]; PR = E["s"] * 0.67; fl = E["floor"]
    for j in range(8): sc.add_box(lvl_mat([0, y + fl - 0.6, 0, 0, j * 22.5, 0, 1, 1, 1]), 2 * PR, 1.2, 2 * PR * math.tan(math.pi / 16) + 0.04, "pod")
    ch = 2 * (PR + 0.08) * math.tan(math.pi / 16) + 0.06
    for j in range(16):
        a = (j + 0.5) * 22.5
        if abs(((a - az) % 360 + 540) % 360 - 180) < 34: continue
        ar = math.radians(a); r = PR + 0.08
        sc.add_box(lvl_mat([r * math.cos(ar), y + fl + 1.2, r * math.sin(ar), 0, 90 - a, 0, 1, 1, 1]), ch, 2.4, 0.16, "pod")
    return sc.build()
LID = Scene(one=True); LID.add("own_pad_col", S3M(0, E["lid"]["y"], 0, E["lid"]["s"]), "lid"); LID.build()

# ---------------------------------------------------------------- the character
R_BODY, STEP, MAX_SLOPE = 0.4, 0.55, math.cos(math.radians(52))
def first_hit(scenes, o, d, dist):
    best = None
    for sc in scenes:
        h = sc.ray(o, d, dist)
        if h and (best is None or h[3] < best[3]): best = h + (sc.tag[h[2]],)
    return best
def ground(scenes, p, up=STEP, down=60.0):
    """three slightly spread rays (a foot is not a point; also avoids rays sliding exactly down a triangle edge) - highest wins"""
    best = None
    for dx, dz in ((0.013, 0.007), (-0.17, 0.11), (0.12, -0.16)):
        h = first_hit(scenes, p + [dx, up, dz], [0, -1, 0], up + down)
        if h and (best is None or h[0][1] > best[0][1]): best = h
    return best
class Bot:
    def __init__(s, name, p, scenes): s.name = name; s.p = np.array(p, float); s.sc = scenes; s.log = []; s.falls = []; s.blocked = 0; s.ok = True
    def settle(s):
        h = ground(s.sc, s.p, 1.0, 200)
        if h is None: s.log.append("NO FLOOR under start %s" % np.round(s.p, 1)); s.ok = False; return False
        s.p = h[0] + [0, 0.02, 0]; s.on = h[4] if len(h) > 4 else "?"; return True
    def walk_to(s, target, max_steps=6000, tol=1.2, speed=0.35):
        target = np.array(target, float)
        for _ in range(max_steps):
            d = target - s.p; d[1] = 0; L = np.linalg.norm(d)
            if L < tol: return True
            d /= L; nxt = s.p + d * min(speed, L)
            # walls at knee / chest / head height
            hit = None
            for hy in (STEP + 0.05, 1.0, 1.6):
                h = first_hit(s.sc, s.p + [0, hy, 0], d, speed + R_BODY)
                if h and h[1][1] < MAX_SLOPE: hit = h; break
            if hit and hit[4] not in ("trunk_col", "ng_island_col", "ng_island_out", "own_island", "own_hollow", "own_tunnel1", "own_tunnel2", "own_tunnel_gate", "own_cave") and not getattr(s, "strict", False):
                # a prop in the way (bed, lantern, hearth...): step round it like a player would
                for turn in (35, -35, 70, -70, 100, -100):
                    c, si = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                    d2 = np.array([d[0] * c - d[2] * si, 0, d[0] * si + d[2] * c])
                    if not any(first_hit(s.sc, s.p + [0, hy, 0], d2, speed + R_BODY) for hy in (STEP + 0.05, 1.0, 1.6)):
                        g2 = ground(s.sc, s.p + d2 * speed)
                        if g2 is not None and abs(g2[0][1] - s.p[1]) < STEP:
                            s.p = g2[0] + [0, 0.02, 0]; hit = "stepped"; break
                if hit == "stepped": continue
            if hit:
                s.blocked += 1
                if s.blocked > 40: s.log.append("BLOCKED at %s heading to %s (by %s)" % (np.round(s.p, 1), np.round(target, 1), s.what(hit))); s.ok = False; return False
                # slide along the wall
                n = hit[1].copy(); n[1] = 0; n /= (np.linalg.norm(n) + 1e-9); slide = d - n * np.dot(d, n)
                if np.linalg.norm(slide) < 1e-3: continue
                nxt = s.p + slide / np.linalg.norm(slide) * speed
            g = ground(s.sc, nxt)
            if g is None or (s.p[1] - g[0][1]) > 2.0:
                drop = None if g is None else s.p[1] - g[0][1]
                s.log.append("(was standing on %s at y %.1f)" % (getattr(s, "on", "?"), s.p[1]))
                s.falls.append((np.round(nxt, 1).tolist(), None if drop is None else round(drop, 1)))
                s.log.append("FELL at %s (drop %s m)" % (np.round(nxt, 1), "no floor at all" if drop is None else round(drop, 1)))
                s.ok = False; return False
            # v9: like Otherside's character, a small bump (up to a step) is stepped over whatever its facet's angle; a climb is too steep
            # only if it rises more than a step, or more steeply than 52 deg over the stride itself
            rise = g[0][1] - s.p[1]
            steep = rise > STEP or (g[1][1] < MAX_SLOPE and rise > 0.05 and rise / max(1e-6, np.linalg.norm((nxt - s.p)[[0, 2]])) > math.tan(math.radians(52)))
            if steep and not getattr(s, "strict", False):
                moved = False
                for turn in (35, -35, 70, -70, 100, -100):
                    c, si = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                    d2 = np.array([d[0] * c - d[2] * si, 0, d[0] * si + d[2] * c])
                    g2 = ground(s.sc, s.p + d2 * speed)
                    if g2 is not None and g2[1][1] >= MAX_SLOPE and abs(g2[0][1] - s.p[1]) < STEP:
                        s.p = g2[0] + [0, 0.02, 0]; moved = True; break
                if moved: continue
            if steep:
                # v9: a knob in the way: a player just JUMPS over it onto walkable ground just beyond (jump ~1.6 m); counted in the report
                hop = None
                for ahead in (0.35, 0.7, 1.05, 1.4):
                    g2 = ground(s.sc, s.p + d * ahead, 1.6, 2.0)
                    if g2 is not None and g2[1][1] >= MAX_SLOPE and -0.5 < g2[0][1] - s.p[1] <= 1.4: hop = g2; break
                if hop is not None:
                    s.jumps = getattr(s, "jumps", 0) + 1; s.p = hop[0] + [0, 0.02, 0]; s.on = hop[4] if len(hop) > 4 else "?"; continue
            if steep:
                s.blocked += 1
                if s.blocked > 40: s.log.append("TOO STEEP at %s (%s; rise %.2f m, slope %.0f deg)" % (np.round(nxt, 1), g[4] if len(g) > 4 else "?", rise, math.degrees(math.acos(max(-1.0, min(1.0, g[1][1])))))); s.ok = False; return False
                continue
            s.p = g[0] + [0, 0.02, 0]; s.on = g[4] if len(g) > 4 else "?"
        s.log.append("GAVE UP walking to %s from %s" % (np.round(target, 1), np.round(s.p, 1))); s.ok = False; return False
    def jump_to(s, target, h_jump=1.6, v_run=6.0, land_r=0.0):
        """a running jump: lands if the gap is within reach (land_r: how far from the target point you may land)"""
        target = np.array(target, float); d = target - s.p; dist0 = math.hypot(d[0], d[2])
        if land_r > 0 and dist0 > 0.5:
            k = max(0.0, dist0 - land_r) / dist0; target = s.p + (target - s.p) * k; target[1] = np.array(target)[1]
            g0 = ground(s.sc, target, 3.0, 6)
            if g0 is not None: target = g0[0]
        d = target - s.p; dist = math.hypot(d[0], d[2]); dy = d[1]
        reach = v_run * (2 * math.sqrt(2 * h_jump / 9.81))      # flat-ground jump length
        if dy > h_jump - 0.2: s.log.append("JUMP TOO HIGH: %.1f m up (max ~%.1f)" % (dy, h_jump - 0.2)); s.ok = False; return False
        t_air = (v_run * 0 + math.sqrt(2 * h_jump / 9.81)) + math.sqrt(max(0.01, 2 * (h_jump - dy) / 9.81))
        if dist > v_run * t_air: s.log.append("JUMP TOO FAR: %.1f m across, %.1f up (max ~%.1f) from %s to %s" % (dist, dy, v_run * t_air, np.round(s.p, 1), np.round(target, 1))); s.ok = False; return False
        g = ground(s.sc, target, 1.5, 6)
        if g is None: s.log.append("JUMP LANDS ON NOTHING at %s" % np.round(target, 1)); s.ok = False; return False
        s.p = g[0] + [0, 0.02, 0]; return True
    def what(s, h):
        return h[4] if len(h) > 4 else "?"

def report_bot(b):
    print(("  PASS " if b.ok else "  FAIL ") + b.name + ("" if b.ok else ": " + " | ".join(b.log[-4:])) + (" (%d short hops up)" % b.jumps if getattr(b, "jumps", 0) else ""))
    return b.ok

# ---------------------------------------------------------------- 1) FLOOR CHECK from above (every 3 m over the whole build)
def floor_check(step=3.0, half=360):
    print("FLOOR CHECK (visible surface vs solid floor, from above, every %.0f m)" % step)
    bad_fall, bad_float, n = {}, {}, 0
    for x in np.arange(-half, half + 0.1, step):
        for z in np.arange(-half, half + 0.1, step):
            v = VIS.ray([x, 450, z], [0, -1, 0])
            if v is None: continue
            tag = VIS.tag[v[2]]
            if v[1][1] < 0.55: continue                     # steep: not a floor
            n += 1
            c = COL.ray([x, v[0][1] + 8.0, z], [0, -1, 0], 11.0)
            if c is None or c[0][1] < v[0][1] - 0.45: bad_fall.setdefault(tag, []).append((round(x), round(v[0][1], 1), round(z)))
            elif c[0][1] > v[0][1] + 0.9: bad_float.setdefault(tag, []).append((round(x), round(v[0][1], 1), round(z)))
    tot_fall = sum(len(v) for v in bad_fall.values()); tot_float = sum(len(v) for v in bad_float.values())
    print("  %d visible floor spots checked: %d would let you SINK/FALL, %d have an invisible bump > 0.9 m" % (n, tot_fall, tot_float))
    for k, v in sorted(bad_fall.items(), key=lambda kv: -len(kv[1]))[:12]: print("   sink/fall on %-16s %4d  e.g. %s" % (k, len(v), v[:3]))
    for k, v in sorted(bad_float.items(), key=lambda kv: -len(kv[1]))[:6]: print("   bump over %-16s %4d  e.g. %s" % (k, len(v), v[:2]))
    return tot_fall, n

# ---------------------------------------------------------------- 2) WALL CHECK (walk-through) at body height
_TPF = json.load(open(ROOT + "meshy/v3/trunk_profile.json")); _PY = np.array(_TPF["Y"]); _PO = np.array(_TPF["outer"])
sys.path.insert(0, ROOT + "scripts"); from own_common import wall_grid as _wall          # OUR hollow wall (own_hollow.py)
def wall_check(N=6000):
    print("WALL CHECK (walk into visible things at body height: %d rays)" % N)
    rng = np.random.default_rng(3); through = {}; hits = 0
    for _ in range(N):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, 260); yb = rng.choice([0.0, D["E"]["stops"][2][1], D["E"]["stops"][3][1], CITY["crown_floor"]])
        x, z = r * math.cos(a), r * math.sin(a)
        g = COL.ray([x, yb + 40, z], [0, -1, 0], 80)
        if g is None: continue
        # skip spots no player can reach: inside the trunk's solid wall (between its inner hollow and its outer bark)
        _i = int(np.argmin(np.abs(_PY - g[0][1]))); _j = int(round((math.degrees(a) % 360 - 1.875) / 3.75)) % 96
        if g[0][1] < CITY["crown_floor"] - 0.5 and float(_wall(math.degrees(a) % 360, g[0][1])) - 0.5 < r < _PO[_i, _j] + 0.5: continue
        o = g[0] + [0, 1.0, 0]; d = rng.normal(size=3); d[1] = 0; d /= np.linalg.norm(d)
        v = VIS.ray(o, d, 30)
        if v is None: continue
        if v[1][1] > 0.7: continue                           # we hit a floor-ish face sideways: skip
        hits += 1
        c = COL.ray(o, d, v[3] + 0.8)
        if c is None: through.setdefault(VIS.tag[v[2]], []).append(np.round(v[0], 1).tolist())
    tot = sum(len(v) for v in through.values())
    print("  %d sideways hits on visible things: %d had NO solid shape there (walk-through)" % (hits, tot))
    for k, v in sorted(through.items(), key=lambda kv: -len(kv[1]))[:12]: print("   walk-through %-16s %4d  e.g. %s" % (k, len(v), v[:2]))
    return tot, hits

# ---------------------------------------------------------------- 3) Z-FIGHTING
def zfight_check(N=12000):
    print("Z-FIGHTING CHECK (%d view rays from all round the build)" % N)
    rng = np.random.default_rng(9); pairs = {}; n = 0
    for _ in range(N):
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(-0.2, 1.2); R = rng.uniform(20, 420)
        o = np.array([R * math.cos(a), rng.uniform(-100, 320), R * math.sin(a)])
        tgt = np.array([rng.uniform(-150, 150), rng.uniform(-120, 300), rng.uniform(-150, 150)]); d = tgt - o; d /= np.linalg.norm(d)
        h1 = VIS.ray(o, d)
        if h1 is None: continue
        n += 1
        h2 = VIS.ray(h1[0] + d * 0.002, d, 0.05)
        if h2 is None: continue
        if abs(np.dot(h1[1], h2[1])) > 0.995:
            k = tuple(sorted([VIS.tag[h1[2]], VIS.tag[h2[2]]])); pairs.setdefault(k, []).append(np.round(h1[0], 1).tolist())
    tot = sum(len(v) for v in pairs.values())
    print("  %d surface hits: %d two-surfaces-at-the-same-depth spots" % (n, tot))
    for k, v in sorted(pairs.items(), key=lambda kv: -len(kv[1]))[:10]: print("   %-40s %4d  e.g. %s" % (" + ".join(k), len(v), v[:2]))
    return tot

# ---------------------------------------------------------------- 4) BOTS
def bots():
    print("BOTS")
    res = []
    st = D["E"]["stops"]; Dk = CITY["decks"]; R = CITY["route"]
    pod = {k: pod_scene(k) for k in range(len(st))}
    def polar(az, r, y): a = math.radians(az); return np.array([r * math.cos(a), y, r * math.sin(a)])
    prof = json.load(open(ROOT + "meshy/v3/trunk_profile.json")); PY = np.array(prof["Y"]); PO = np.array(prof["outer"])
    def bark(az, y):
        i = int(np.argmin(np.abs(PY - y))); j = int(round((az % 360 - 1.875) / 3.75)) % 96
        return float(PO[max(0, i - 1):i + 2, [(j + d) % 96 for d in (-1, 0, 1)]].max())
    def real_top(res):
        # e2) v11h: ARRIVE BY THE BRANCH'S REAL TOP: the walking line above is an old guide that runs inside the branch; here the bot
        #     walks the branch's actual top (from the proxies) from out past the deck's rim all the way in, and must come out on the deck
        LRr = np.array(json.load(open(ROOT + "meshy/v3/proxies.json"))["limb"])
        for r in R:
            k = r["k"]; nxt = Dk[k + 1]; best = None
            for n_l, (fi, li, lv, ci, kk, mid) in enumerate(D["L"]):
                if not F[fi].startswith("limb_long"): continue
                M = chain(lv); rows = LRr[LRr[:, 0] < -0.21] if F[fi] == "limb_long_c" else LRr
                pts = np.array([(M @ np.array([x, cy + h, cz, 1.0]))[:3] for x, cy, cz, h, w in rows])
                az_m = math.degrees(math.atan2(mid[2], mid[0]))
                if abs((az_m - r["az_dn"] + 180) % 360 - 180) < 12 and abs(pts[:, 1].max() - nxt) < 10: best = (n_l, pts)
            if best is None: print("  FAIL route %d: no arriving branch found" % (k + 1)); res.append(False); continue
            n_l, pts = best; rr = np.hypot(pts[:, 0], pts[:, 2]); order = np.argsort(-rr); pts = pts[order]; rr = rr[order]
            pts = pts[(rr < 130) & (pts[:, 1] < nxt + 0.4)]
            b = Bot("route %d by the branch's real top: up limb #%d, out onto the %s" % (k + 1, n_l, "crown" if k + 1 == len(Dk) - 1 else "deck %d" % (k + 1)), pts[0] + [0, 2.0, 0], [COL])
            if b.settle():
                b.strict = True
                for q in pts[1::2]:
                    if not b.walk_to(q, tol=1.0): break
                b.strict = False
                if b.ok:
                    last = k + 1 == len(Dk) - 1
                    for rr2 in ((CITY["crown_gate"][2] - 3, 40) if last else (bark(r["az_dn"], nxt) + 3,)):
                        if not b.walk_to(polar(r["az_dn"] + (0 if last else 6), rr2, nxt), tol=2.0): break
                    if b.ok and abs(b.p[1] - nxt) > 1.0: b.ok = False; b.log.append("ended at y %.1f on %s, floor is %.1f" % (b.p[1], b.on, nxt))
            res.append(report_bot(b))

    def trail(res):
        # v11h THE GLOWCAP TRAIL: from the route-3 branch, hop cap to cap right round the tree and back onto the Village deck
        TJ = json.load(open(ROOT + "meshy/v3/own_trails.json"))
        for li_, L in enumerate(TJ["trails"]):
            P = np.array(L["P"]); Q = np.array(L["Q"])
            b = Bot("Glowcap Trail leg %d (%s, %d caps): %s -> %s" % (li_ + 1, L["kind"], len(L["caps"]), np.round(P, 0), np.round(Q, 0)), P + [0, 1.5, 0], [COL])
            if b.settle():
                for i, c in enumerate(L["caps"]):
                    if not b.jump_to(np.array([c[0], c[4], c[2]]), land_r=c[3] * 0.6): break
                    if abs(b.p[1] - c[4]) > 0.4: b.ok = False; b.log.append("cap %d: landed at y %.1f, cap top %.1f (on %s)" % (i, b.p[1], c[4], b.on if hasattr(b, "on") else "?")); break
                    g = ground([COL], b.p, 0.6, 2)
                    if g is None or g[4] != "own_trail": b.ok = False; b.log.append("cap %d: nothing solid under you (%s)" % (i, None if g is None else g[4])); break
                if b.ok and b.jump_to(Q, land_r=1.2):
                    g = ground([COL], b.p, 0.6, 2)
                    if g is None or abs(g[0][1] - Q[1]) > 1.0: b.ok = False; b.log.append("the end: not on the branch / deck (%s)" % (None if g is None else g[4]))
        
            res.append(report_bot(b))
    def pods(res):
        # v11h POD HOUSES: land on the porch, walk in through the doorway to the nest bed; and a clear glide line to the porch
        # from a branch above it (no gliding in the bot, so: the straight line down at 1 in 2.5 or steeper hits nothing)
        PJ = json.load(open(ROOT + "meshy/v3/own_pod.json")); s_ = PJ["scale"]; nin = 0; nglide = 0; bad = []
        LRp = np.array(json.load(open(ROOT + "meshy/v3/proxies.json"))["limb"]); crests = []
        for n_l, (fi, li, lv, ci, kk, mid) in enumerate(D["L"]):
            if not F[fi].startswith("limb_long"): continue
            M = chain(lv); rows = LRp[LRp[:, 0] < -0.21] if F[fi] == "limb_long_c" else LRp
            crests.append(np.array([(M @ np.array([x, cy + h, cz, 1.0]))[:3] for x, cy, cz, h, w in rows]))
        CR_ = np.concatenate(crests)
        for k, (lv,) in enumerate(D["POD"]):
            M = chain(lv)
            porch = (M @ np.array([0, PJ["floor"] + 0.002, PJ["porch_z"], 1.0]))[:3]
            bed = (M @ np.array([0, PJ["floor"] + 0.002, PJ["bed_z"] + 0.12, 1.0]))[:3]
            mid_ = (M @ np.array([0, PJ["floor"] + 0.002, 0.0, 1.0]))[:3]
            b = Bot("pod %d" % k, porch + [0, 1.2, 0], [COL])
            if b.settle() and abs(b.p[1] - porch[1]) < 0.6 and b.walk_to(mid_, tol=0.8) and b.walk_to(bed, tol=1.0) and abs(b.p[1] - porch[1]) < 1.0: nin += 1
            else: bad.append("pod %d at %s: %s" % (k, np.round(porch, 1), " | ".join(b.log[-2:]) or "porch at y %.1f, stood at %.1f" % (porch[1], b.p[1])))
            # a glide in: from some branch top point that is higher, in front of the door, nothing in the way
            door_dir = (M[:3, :3] @ np.array([0, 0, 1.0])); door_dir[1] = 0; door_dir /= np.linalg.norm(door_dir)
            ok = False
            for ci_ in np.where((CR_[:, 1] > porch[1] + 4) & (CR_[:, 1] < porch[1] + 40))[0]:
                q = CR_[ci_]; tg = CR_[min(ci_ + 1, len(CR_) - 1)] - CR_[max(ci_ - 1, 0)]; tg[1] = 0
                if np.linalg.norm(tg) < 1e-6 or np.linalg.norm(tg) > 20: continue
                side = np.cross([0, 1.0, 0], tg / np.linalg.norm(tg))
                for sg_ in (1, -1):                     # run off the branch's side, then glide to the porch
                    s0 = q + [0, 1.2, 0]; s1 = q + side * sg_ * 7.0 + [0, -0.8, 0]
                    if first_hit([COL], s0, (s1 - s0) / np.linalg.norm(s1 - s0), np.linalg.norm(s1 - s0)) is not None: continue
                    d = (porch + [0, 1.2, 0]) - s1; hd = math.hypot(d[0], d[2]); dy = -d[1]
                    if hd < 4 or dy / hd < 1 / 3.5: continue                         # (at least 1 down per 3.5 across)
                    if (-d[[0, 2]] / hd) @ door_dir[[0, 2]] < 0.4: continue          # comes in through the front
                    L_ = np.linalg.norm(d)
                    if first_hit([COL], s1, d / L_, L_ - 0.3) is None: ok = True; break
                if ok: break
            nglide += ok
            if not ok: bad.append("pod %d: no clear glide line in from a branch above" % k)
        print(("  PASS " if not bad else "  FAIL ") + "pod houses: %d / %d walk in from the porch to the bed, %d / %d have a glide line in" % (nin, len(D["POD"]), nglide, len(D["POD"])))
        for x in bad[:10]: print("        " + x)
        res.append(not bad)
    def mothride(res):
        # v11h THE MOTH RIDE: hop up the landing mushroom's caps to its top, step onto the moth (waiting there); at the Hearth and
        # Village stops step off its back through the rail gap onto the deck
        MJ = json.load(open(ROOT + "meshy/v3/own_mothride.json")); rt = [np.array(p) for p in MJ["route"]]
        MS = Scene(one=True)
        for si in MJ["stops"]:
            M = np.eye(4); M[:3, 3] = rt[si] + [0, 0.55, 0]; MS.add_box(M, 6.2, 0.7, 6.2, "moth")
        MS.build()
        lx, ly, lz, top = MJ["landing"]; c = np.array([lx, ly, lz]); out = c / np.linalg.norm(c * [1, 0, 1]); out[1] = 0
        ry_ = math.atan2(out[0], out[2])
        b = Bot("Moth Ride: up the landing mushroom's caps -> onto the moth -> off at the Hearth -> (on again) off at the Village", c + [7.6 * math.sin(ry_ + math.radians(62)), 2, 7.6 * math.cos(ry_ + math.radians(62))], [COL, MS])
        if b.settle():
            for k in range(6):                     # the step caps (own_mothride.py: 140 + 42 k deg from the model's +z, r 3.15, 0.75 + 0.78 k up)
                a = ry_ + math.radians(62 + k * 38); q = c + [4.95 * math.sin(a), 0.75 + k * 0.78, 4.95 * math.cos(a)]
                p0_ = b.p.copy()
                if not b.jump_to(q, land_r=0.6): b.log.append("step %d from %s to %s" % (k, np.round(p0_, 1), np.round(q, 1))); break
            if b.ok and b.jump_to(c + [0, top - ly, 0], land_r=2.6) and abs(b.p[1] - top) < 0.5:
                if b.walk_to(rt[MJ["stops"][0]] + [0, 0.9, 0], tol=1.0) and str(b.on) == "moth":
                    for si in MJ["stops"][1:]:
                        b.p = rt[si] + [0, 0.92, 0]; b.on = "moth"
                        dk = rt[si] * [1, 0, 1]; dk = dk / np.linalg.norm(dk) * 98 + [0, rt[si][1] + 0.9, 0]
                        if not b.walk_to(dk, tol=1.5): break
                        g = ground([COL], b.p, 0.6, 2)
                        if g is None or not str(g[4]).startswith("own_deck"): b.ok = False; b.log.append("not on a deck after the stop (%s)" % (None if g is None else g[4])); break
                elif b.ok: b.ok = False; b.log.append("could not step onto the moth (on %s)" % b.on)
            elif b.ok: b.ok = False; b.log.append("not on the landing top (y %.1f, top %.1f)" % (b.p[1], top))
        res.append(report_bot(b))
    if os.environ.get("E2ONLY"): real_top(res); trail(res); pods(res); mothride(res); return res
    # a) arrive at the island edge, walk the lantern path, through the front gate, into the Root Hall, to the elevator (lid closed)
    b = Bot("island edge -> lantern path -> front gate -> Root Hall -> elevator", [0, 2, 318], [COL, LID])
    if b.settle():
        for wp in ([0, 0, 200], [0, 0, 120], polar(77.5, 90, 0), polar(77.5, 60, 0), polar(77.5, 30, 0), polar(77.5, 8, 0), [0, 0, 1]):
            if not b.walk_to(wp): break
    res.append(report_bot(b))
    # b) walk round the Root Hall (inside the trunk) past the hearths and beds
    b = Bot("Root Hall walk-around (hearths, beds)", polar(77.5, 12, 0), [COL, LID])
    if b.settle():
        for az in range(77, 77 + 361, 30):
            if not b.walk_to(polar(az, 14, 0)): break
    res.append(report_bot(b))
    # c) the pod at each stop: stand in it
    for k, (name, y, az, gate, call, zn) in enumerate(st):
        b = Bot("elevator at %s: stand in the pod" % name, [0, y + 1.5, 0], [COL, pod[k]] + ([] if name == "roots" else [LID]) + [SHIELD[q] for q in SHIELD if q != k])
        b.settle(); ok = b.ok and abs(b.p[1] - y) < 0.6
        if not ok: b.ok = False; b.log.append("pod floor at %.1f, stood at %.1f" % (y, b.p[1]))
        res.append(report_bot(b))
    # d) step out of the pod (shield down) -> rope bridge -> doorway tunnel -> the deck -> walk the deck
    for k in (2, 3):
        name, y, az, gate, call, zn = st[k]
        # (the shield at this landing is down while the pod is here; the other landing's shield is up)
        b = Bot("pod -> rope bridge -> doorway -> %s deck -> round the deck" % name, polar(az, 1.0, y + 1.5), [COL, pod[k]] + [SHIELD[q] for q in SHIELD if q != k])
        if b.settle():
            for rr in (6, 15, 25, 35, 45, 55, 65, 75, 85, 95):        # the deck reaches ~108 m out from the trunk's middle
                if not b.walk_to(polar(az, rr, y)): break
            if b.ok:
                for da in (15, 30, 45, 30, 0, -15, -30, -45):   # the route branches leave the deck at about +-59 deg
                    if not b.walk_to(polar(az + da, 96, y)): break
        res.append(report_bot(b))
    # e) THE GLYDE ROUTE: each pair: start on the deck at the branch's foot, walk up the branch, hop, lily pad, down-branch, next deck
    for r in R:
        k = r["k"]; az1 = r["az_up"]
        b = Bot("glyde route %d: deck %d -> up the branch -> hop -> lily pad -> next branch -> deck %d" % (k + 1, k, k + 1), polar(az1, bark(az1, Dk[k]) + 3, Dk[k] + 2), [COL])
        P1 = np.array(r["P_up"]); hop = np.array(r["hop"])
        if not b.settle(): res.append(report_bot(b)); continue
        # v9: step onto the branch's BACK where it meets the deck (the walking line), the way a player does - then follow it strictly
        for i_, q in enumerate(r["path_up"][4:]):         # follow the branch's walking line out to the hop
            b.strict = i_ >= 6
            if not b.walk_to(np.array(q), tol=1.2): break
        b.strict = True
        if b.ok:
            pad = np.array([(r["hop"][0] + r["hop_dn"][0]) / 2, (r["hop_top"] + r["dn_top"]) / 2, (r["hop"][2] + r["hop_dn"][2]) / 2])
            tgt2 = np.array([r["hop_dn"][0], r["dn_top"], r["hop_dn"][2]])
            u2 = tgt2 - pad; u2[1] = 0; u2 /= max(1e-6, np.linalg.norm(u2))
            if b.jump_to(pad, land_r=3.0) and b.walk_to(pad + u2 * 3.0, tol=0.8) and b.jump_to(tgt2, land_r=min(4.0, r["w2"] / 2 - 1.5)):
                P2 = np.array(r["P_dn"]); hd = np.array(r["hop_dn"])
                for q in (r["path_dn"][1:] if k + 1 == len(Dk) - 1 else r["path_dn"][1:-4]):                # and along the next branch back to the trunk
                    if not b.walk_to(np.array(q), tol=1.2): break
                if b.ok:
                    last = k + 1 == len(Dk) - 1
                    end = polar(r["az_dn"], (CITY["crown_gate"][2] - 3) if last else bark(r["az_dn"], Dk[k + 1]) + 2, Dk[k + 1])
                    b.walk_to(end, tol=2.5)
                    if b.ok and abs(b.p[1] - Dk[k + 1]) > 3: b.ok = False; b.log.append("ended at y %.1f, deck is %.1f" % (b.p[1], Dk[k + 1]))
                    if b.ok and k + 1 == len(Dk) - 1:          # the last branch: walk in through the crown gate to the Lodge's bowl
                        for rr in (45, 35, 25):
                            if not b.walk_to(polar(r["az_dn"], rr, Dk[k + 1]), tol=2.0): break
        res.append(report_bot(b))
    real_top(res)
    trail(res)
    pods(res)
    mothride(res)
    # f) the crown: round the bowl, into the Glyder Lodge
    cf = CITY["crown_floor"]
    b = Bot("crown bowl -> round the Glyder Lodge -> inside", [0, cf + 5, -32], [COL])
    if b.settle():
        for wp in ([-30, cf, -20], [-34, cf, 10], [-20, cf, 32], [0, cf, 36], [0, cf, 20], [0, cf, 8]):
            if not b.walk_to(wp, tol=2.0): break
    res.append(report_bot(b))
    # g) the cave: out of the pod's door -> across the lily lake -> up the rope ramp -> onto the Roost Rush lily pads
    b = Bot("cave: pod -> lily lake -> rope ramp -> Roost Rush pads", [0, st[0][1] + 1.5, 0], [COL, pod[0]])
    if b.settle():
        for wp in ([0, st[0][1], 9], [30, st[0][1], -5], [70, st[0][1], -20], [44, -97.5, 8.6], [17.7, A["cf"], 37.3], [A["c"][0], A["cf"], A["c"][1]]):
            if not b.walk_to(np.array(wp, float), tol=2.0): break
    res.append(report_bot(b))
    # g) STAND ON EVERY BRANCH: drop a bot onto each branch all along its length, it must land on the branch top (not
    #    fall through or land inside it), then walk along the branch's middle line from the trunk end to near the tip
    LR = np.array(json.load(open(ROOT + "meshy/v3/proxies.json"))["limb"])
    nb = 0; bad = []; notes = []
    LEAF = ("canopy_cluster",)
    for n_l, (fi, li, lv, ci, k, mid) in enumerate(D["L"]):
        name = F[fi]; me = name + "#%d" % n_l
        if not name.startswith("limb_long"): continue
        M = chain(lv)
        rows = LR[LR[:, 0] < -0.21] if name == "limb_long_c" else LR
        rows = rows[(rows[:, 0] < -0.30) & (rows[:, 0] > -1.80)]          # out of the bark / deck, short of the very tip
        pts = [(M @ np.array([x, cy + h, cz, 1.0]))[:3] for x, cy, cz, h, w in rows[::3]]
        ok = True; why = ""; leafy = 0; first = None
        for qi, q in enumerate(pts):                    # 1) dropped from above, it lands ON the branch (or on leaves just above it)
            bb = Bot("drop", q + [0, 2.5, 0], [COL])
            if not bb.settle(): ok = False; why = "drop at %s: nothing under it" % np.round(q, 1); break
            az_q = math.degrees(math.atan2(q[2], q[0])); out_of_bark = math.hypot(q[0], q[2]) > bark(az_q, q[1]) + 1.0 if q[1] < CITY["crown_floor"] else True
            if str(bb.on) == me and abs(bb.p[1] - q[1]) <= 1.5:
                if first is None and out_of_bark: first = qi
                continue
            TRUNK_ = ("trunk_col", "trunk_base_e", "trunk_mid_e", "crown_fork_e", "own_trunk_back")      # (v9: the trunk's own pieces)
            if str(bb.on).startswith(TRUNK_) and not out_of_bark: continue
            if first is None and (str(bb.on).startswith(TRUNK_) or bb.on == "own_hollow" or str(bb.on).startswith(("own_deck", "own_tunnel"))): continue     # still inside the bark / under the deck
            if bb.on in LEAF and -0.5 < bb.p[1] - q[1] < 4.0: leafy += 1; continue
            ok = False; why = "drop at %s landed on %s at y %.1f (branch top ~%.1f)" % (np.round(q, 1), bb.on, bb.p[1], q[1]); break
        if ok and first is None: ok = False; why = "never lands on the branch"
        walked = 0
        if ok:                                           # 2) walk it from the trunk end out to the leaves / near the tip
            bb = Bot("walk", pts[first] + [0, 2.5, 0], [COL]); bb.strict = True
            if bb.settle():
                for q in pts[first + 1:]:
                    if bb.walk_to(q, tol=1.2): walked += 1; continue
                    if "canopy_cluster" in " ".join(bb.log[-1:]) or "canopy" in " ".join(bb.log[-1:]):
                        g = ground([COL], q + [0, 6, 0], 0, 10)
                        if g is not None and g[0][1] - bb.p[1] < 1.4:
                            bb.ok = True; bb.log = []; bb.blocked = 0
                            if bb.jump_to(g[0]): walked += 1; continue
                        if math.dist(bb.p, pts[first]) >= 25.0: leafy += 1; break       # walked well out (25 m+) until the leaf roof
                        why = "walk: runs into leaves too high to hop onto at %s, only %d%% along" % (np.round(q, 1), 100 * walked // max(1, len(pts) - first)); ok = False; break
                    ok = False; why = "walk: " + " | ".join(bb.log[-2:]); break
        nb += 1
        if leafy: notes.append(leafy)
        if not ok: bad.append("%s (%s): %s" % (me, ["?", "route", "bough", "village"][0] if False else str(k), why))
    print(("  PASS " if not bad else "  FAIL ") + "stand on every branch + walk each one trunk -> tip: %d / %d branches (%d branches run into leaves you can stand on)" % (nb - len(bad), nb, len(notes)))
    for x in bad[:14]: print("        " + x)
    res.append(not bad)
    # h) ROOST RUSH: perches risen to the top, jump from a pad onto each perch and stand there
    PERCH_HI = A["cf"] + 1.2 - A["perch_top"] * A["perch_s"]
    PS = Scene(one=True)
    for i, (x, z) in enumerate(A["perches"]): PS.add("own_perch_col", lvl_mat([x, PERCH_HI, z, 0, i * 47, 0, A["perch_s"], A["perch_s"], A["perch_s"]]), "perch")
    PS.build(); okp = 0
    for i, (x, z) in enumerate(A["perches"]):
        tgt = np.array([x, A["cf"] + 1.2, z]); dvec = tgt - np.array([A["c"][0], A["cf"], A["c"][1]]); dvec[1] = 0; dvec /= np.linalg.norm(dvec)
        b = Bot("perch %d" % i, tgt - dvec * 3.5 + [0, 1.5, 0], [COL, PS])
        if b.settle() and b.jump_to(tgt) and str(getattr(b, "on", "")) != "" :
            g = ground([COL, PS], b.p, 0.5, 3)
            if g is not None and len(g) > 4 and g[4] == "perch": okp += 1
            else: b.log.append("not standing on the perch")
        if b.log: print("        perch %d: %s" % (i, " | ".join(b.log[-2:])))
    print(("  PASS " if okp == len(A["perches"]) else "  FAIL ") + "Roost Rush: jump onto every risen perch and stand: %d / %d" % (okp, len(A["perches"])))
    res.append(okp == len(A["perches"]))
    print("  bots passed: %d / %d" % (sum(res), len(res)))
    return res

if __name__ == "__main__":
    quick = len(sys.argv) > 1 and sys.argv[1] == "quick"
    out = {}
    if not os.environ.get("BOTSONLY"):
        out["floor"] = floor_check(4.0 if quick else 3.0)
        out["wall"] = wall_check(2000 if quick else 6000)
        out["zfight"] = zfight_check(4000 if quick else 12000)
    out["bots"] = bots()
