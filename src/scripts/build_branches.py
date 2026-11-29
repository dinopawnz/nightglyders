"""the 13 landing branches of the Glyde Route (+ a light-up overlay for each), their twigs, glow pods, leaf sprays and willow vines"""
from trunkshape import *

reset()
R = L["route"]["branches"]
M_BARK = mat("ng_bark", "ng_bark_c.jpg", "ng_bark_n.jpg", "ng_bark_e.jpg", rough=0.9, nstrength=1.4)
M_VEIN_DIM = mat("ng_vein_dim", color=(0.02, 0.04, 0.06), emis="ng_glow_cyan.jpg", emis_strength=0.4, rough=0.4)
M_VEIN_LIT = mat("ng_vein_lit", color=(0.1, 0.3, 0.4), emis="ng_glow_cyan.jpg", emis_strength=1.0, rough=0.3)
M_POD = mat("ng_pod", color=(0.1, 0.05, 0.2), emis_color=(0.35, 0.22, 0.9), emis_strength=0.7, rough=0.3)
M_POD_LIT = mat("ng_pod_lit", color=(0.4, 0.3, 0.9), emis_color=(0.55, 0.85, 1.0), emis_strength=1.0, rough=0.3)
M_LEAF = mat("ng_leaf", "ng_leaf_c.png", None, "ng_leaf_e.jpg", rough=0.6, alpha="clip", double=True, emis_strength=0.8)
M_VINE = mat("ng_vine", color=(0.01, 0.02, 0.03), emis="ng_glow_violet.jpg", emis_strength=0.9, rough=0.5, double=True)
M_BULB = mat("ng_bulb", color=(0.2, 0.4, 0.5), emis_color=(0.3, 0.95, 1.0), emis_strength=0.9, rough=0.3)
rng = np.random.default_rng(21)
WALK_R = 2.3           # the walkable branch: its top is the path


def ico(mb, c, r, mi, sub=1, squash=1.0):
    """a small rounded blob (icosphere built by hand)"""
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6),
         (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, dtype=float) / np.linalg.norm(v) for v in V]
    for _ in range(sub):
        cache = {}; F2 = []
        def midp(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]; V.append(m / np.linalg.norm(m)); cache[k] = len(V) - 1
            return cache[k]
        for a, b, c_ in F:
            ab, bc, ca = midp(a, b), midp(b, c_), midp(c_, a)
            F2 += [(a, ab, ca), (b, bc, ab), (c_, ca, bc), (ab, bc, ca)]
        F = F2
    P = np.array(V) * r; P[:, 1] *= squash
    mb.add(P + np.asarray(c), [(a, c_, b) for a, b, c_ in F], np.zeros((len(P), 2)), mi)


def frond(mb, base, direc, length, width, droop, mi, seed):
    """a drooping leaf card: base point, initial direction, curls downward"""
    d = np.asarray(direc, dtype=float); d /= np.linalg.norm(d)
    side = np.cross(d, [0, 1, 0]);
    if np.linalg.norm(side) < 1e-3: side = np.array([1.0, 0, 0])
    side /= np.linalg.norm(side)
    pts = []; n = 4
    for k in range(n + 1):
        t = k / n
        p = base + d * length * t + np.array([0, -droop * t * t * length, 0])
        pts.append(p)
    V, U = [], []
    for k, p in enumerate(pts):
        t = k / n
        V += [p - side * width / 2, p + side * width / 2]; U += [(0, t), (1, t)]
    F = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)]
    mb.add(V, F, U, mi)


def spray(mb, c, n, size, mi_leaf, up=0.3, seed=0):
    rq = np.random.default_rng(seed)
    for k in range(n):
        az = rq.uniform(0, 2 * np.pi); el = rq.uniform(-0.2, 0.9)
        d = np.array([np.cos(el) * np.sin(az), np.sin(el) * 0.6 + up * 0.3, np.cos(el) * np.cos(az)])
        L_ = size * rq.uniform(0.7, 1.3)
        frond(mb, np.asarray(c) + d * 0.3, d, L_, L_ * 0.32, rq.uniform(0.25, 0.6), mi_leaf, seed + k)


def vine(mb, top, length, mi, bulbs_mb=None, seed=0, width=0.16):
    """a hanging glow vine: two crossed ribbons, gently curving, a bulb at the end"""
    rq = np.random.default_rng(seed)
    n = max(6, int(length / 1.5))
    sway = rq.uniform(-0.6, 0.6, 2)
    P = [np.asarray(top) + np.array([sway[0] * (k / n) ** 2 * length * 0.08, -length * k / n, sway[1] * (k / n) ** 2 * length * 0.08]) for k in range(n + 1)]
    for ang in (0, math.pi / 2):
        s = np.array([math.cos(ang), 0, math.sin(ang)])
        V, U = [], []
        for k, p in enumerate(P):
            w = width * (1 - 0.5 * k / n)
            V += [p - s * w, p + s * w]; U += [(0, k / n), (1, k / n)]
        mb.add(V, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], U, mi)
    if bulbs_mb is not None:
        ico(bulbs_mb, P[-1], 0.22 + rq.uniform(0, 0.12), 0, sub=1, squash=1.3)
        if length > 8:
            for b in range(2):
                ico(bulbs_mb, P[int(n * rq.uniform(0.4, 0.9))], 0.12, 0, sub=0)


WALKS = []
main = MB()       # bark (all branches together)
dimv = MB()       # dim veins + pods (always there)
leaves = MB()
vines = MB(); bulbs = MB()
for bi, b in enumerate(R):
    P = np.array(b["pts"], dtype=float)
    # densify the walk path (Catmull-like via linear interpolation of the 25 points is fine: they are close together)
    a0 = math.radians(b["a0"])
    # the root: from inside the trunk, sweeping out and up to the path start
    ys = P[0][1]
    inside = np.array([rb(ys - 6) * 0.72 * math.sin(a0 - 0.32), ys - 6.5, rb(ys - 6) * 0.72 * math.cos(a0 - 0.32)])
    t0 = P[1] - P[0]; t0 /= np.linalg.norm(t0)
    rootP = bezier(inside, inside + np.array([0, 3, 0]) + (P[0] - inside) * 0.3, P[0] - t0 * 6 - np.array([0, WALK_R * 0.6, 0]), P[0] - np.array([0, WALK_R * 0.55, 0]), 14)
    # the walk part: tube centre sits under the path so the flattened top IS the path
    walkC = P - np.array([0, WALK_R * 0.55, 0])
    # the tip: carries on, narrowing and curling up
    tE = P[-1] - P[-2]; tE /= np.linalg.norm(tE)
    side = np.cross(tE, [0, 1, 0]); side /= np.linalg.norm(side)
    tipP = bezier(walkC[-1], walkC[-1] + tE * 6, walkC[-1] + tE * 11 + np.array([0, 2.5, 0]) + side * 2, walkC[-1] + tE * 13 + np.array([0, 6.5, 0]) + side * 3.5, 14)
    path = np.concatenate([rootP[:-1], walkC, tipP[1:]])
    n = len(path)
    nr, nw, nt = len(rootP) - 1, len(walkC), len(tipP) - 1

    def radf(t, nr=nr, nw=nw, nt=nt, n=n):
        k = t * (n - 1)
        if k < nr:
            return WALK_R * (2.2 - 1.2 * (k / nr) ** 0.7)
        if k < nr + nw:
            return WALK_R
        u = (k - nr - nw) / nt
        return WALK_R * (1 - 0.88 * u ** 0.8)
    tube(main, path, radf, sides=14, uv_scale=(2, 1 / 7), noise=0.12, flat_top=0.62, seed=bi, up_frame=True)
    # twigs off the tip and the sides, each ending in a leaf spray + glow pods
    tips = [tipP[-1]]
    for k in range(3):
        base = walkC[int(len(walkC) * rng.uniform(0.35, 0.95))]
        sd = side * (1 if k % 2 else -1)
        q = [base + sd * WALK_R * 0.8, base + sd * 5 + np.array([0, 1.5, 0]), base + sd * 8 + np.array([0, 3.5, 0]) + tE * 2]
        tw = bezier(q[0], q[1], q[1] + (q[2] - q[1]) * 0.5, q[2], 8)
        tube(main, tw, lambda t: 0.55 * (1 - 0.8 * t), sides=7, uv_scale=(1, 1 / 4), seed=bi * 10 + k)
        tips.append(tw[-1])
    for c in tips:
        spray(leaves, c, 46, 4.2, 0, seed=bi * 100 + len(tips))
    # glow pods hanging under the walk, veins running along both flanks
    for k in range(7):
        c = walkC[int(len(walkC) * (k + 0.5) / 7)] + side * (WALK_R * 0.7 * (1 if k % 2 else -1)) - np.array([0, WALK_R * 0.75, 0])
        ico(dimv, c, 0.38, 1, sub=1, squash=1.35)
    # willow vines hanging from the underside
    for k in range(10):
        c = path[int(rng.uniform(nr * 0.6, nr + nw + nt * 0.6))] - np.array([0, WALK_R * 0.8, 0])
        vine(vines, c, rng.uniform(5, 16), 0, bulbs, seed=bi * 50 + k)
    # veins: two flanks + one underside, along the root + walk part
    vp = path[: nr + nw + 6]
    T, N_, B_ = frames(vp)
    upv = np.array([0, 1.0, 0])
    Bs = np.cross(T, upv); Bs /= np.linalg.norm(Bs, axis=1, keepdims=True)
    for j, (sa, sb) in enumerate([(0.98, 0.1), (-0.98, 0.1), (0.0, -0.96)]):
        rr_ = np.array([radf(i / (n - 1)) for i in range(len(vp))])
        wob = 0.12 * np.sin(np.arange(len(vp)) * 0.7 + j * 2)
        Q = vp + Bs * (sa + wob)[:, None] * rr_[:, None] * 0.98 + upv * (sb * rr_)[:, None] * (0.62 if sb > 0 else 0.95)
        tube(dimv, Q, 0.16, sides=5, uv_scale=(1, 1 / 25), seed=j)
    WALKS.append({"name": b["name"], "pts": [list(map(lambda v: round(float(v), 2), p)) for p in P]})

    # ---- the LIT overlay for this branch: brighter, thicker veins + bright pods (added in the game when someone lands)
    clear_scene_objs = []
    lit = MB()
    for j, (sa, sb) in enumerate([(0.98, 0.1), (-0.98, 0.1), (0.0, -0.96)]):
        rr_ = np.array([radf(i / (n - 1)) for i in range(len(vp))])
        wob = 0.12 * np.sin(np.arange(len(vp)) * 0.7 + j * 2)
        Q = vp + Bs * (sa + wob)[:, None] * rr_[:, None] * 1.0 + upv * (sb * rr_)[:, None] * (0.62 if sb > 0 else 0.95)
        tube(lit, Q, 0.26, sides=6, uv_scale=(1, 1 / 25), seed=j)
    # glowing moss along the walk edges (the path itself lights up at its rims)
    for s_ in (-1, 1):
        Q = walkC + Bs[nr:nr + nw] * s_ * WALK_R * 0.82 + upv * WALK_R * 0.5
        tube(lit, Q, 0.12, sides=4, uv_scale=(1, 1 / 10), seed=7)
    pods = MB()
    for k in range(7):
        c = walkC[int(len(walkC) * (k + 0.5) / 7)] + side * (WALK_R * 0.7 * (1 if k % 2 else -1)) - np.array([0, WALK_R * 0.75, 0])
        ico(pods, c, 0.5, 0, sub=1, squash=1.35)
    o1 = lit.build("lit_" + b["name"], [M_VEIN_LIT]); o2 = pods.build("litpods_" + b["name"], [M_POD_LIT])
    export([o1, o2], "ng_lit_" + b["name"])
    bpy.data.objects.remove(o1, do_unlink=True); bpy.data.objects.remove(o2, do_unlink=True)

ob = main.build("ng_branches", [M_BARK])
ov = dimv.build("ng_branch_veins", [M_VEIN_DIM, M_POD])
ol = leaves.build("ng_branch_leaves", [M_LEAF])
ovi = vines.build("ng_branch_vines", [M_VINE]); obu = bulbs.build("ng_branch_bulbs", [M_BULB])
export([ob, ov, ol, ovi, obu], "ng_branches")
json.dump(WALKS, open("/home/claude/ng/walks.json", "w"))
