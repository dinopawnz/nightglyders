from trunkshape import *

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


def vine(mb, top, length, mi, bulbs_mb=None, seed=0, width=0.16, bsub=1):
    """a hanging glow vine: two crossed ribbons, gently curving, a bulb at the end"""
    rq = np.random.default_rng(seed)
    n = max(2 if length < 3 else 4, int(length / 1.5))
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
        ico(bulbs_mb, P[-1], (0.22 + rq.uniform(0, 0.12)) * (1 if bsub else 0.4), 0, sub=bsub, squash=1.3)
        if length > 8 and bsub:
            for b in range(2):
                ico(bulbs_mb, P[int(n * rq.uniform(0.4, 0.9))], 0.12, 0, sub=0)


