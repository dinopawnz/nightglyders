"""v11l DECK DRESSING (owner agreed: "the decks look empty" -> glowing moss patches, root ridges, prop groups, lit paths).

Works out, for the Hearth deck (1) and the Village deck (2), where things may go - never where people need to walk:
  * a 1 m grid; a cell is FLOOR if a ray from 7 m above first meets this deck's own floor (so no cell under a bed, a tower, the
    hall, a low branch, nor in a branch hole or off the edge)
  * WALKWAYS = within 4.5 m of where the bots actually walked on this deck (bridge door -> round the deck -> branch starts, trail
    and moth stops); within 4 m of a branch hole's rim
  Then builds:
  1. PROP GROUPS (from the tree's own Meshy models, placed as statics with their colliders): a hearth circle (glowing lotus hearth,
     benches, barrels), mushroom groves (giant glowing mushrooms + glow flora + shelf fungus), critter nooks (a bark critter under a
     root arch with flora), lily lounges (lily tables + flora).  Each group sits where its whole footprint is floor and off the
     walkways.                                                                       -> meshy/v3/deck_deco.json (make_mml adds them)
  2. one visual model per deck, own_deckdeco1 / own_deckdeco2 (no collider - all of it is flush or knee-low):
     glowing moss patches (irregular mats, 4 cm proud, spores glow), lit paths (flat path stones along the walkways with a little
     glowcap mushroom beside every other stone), root ridges (roots creeping out of the trunk onto the deck, 30 cm proud).
usage: move meshy/v3/deck_deco.json away + make_mml.py FIRST (the world it reads must not hold an older dressing), then
       BOTSONLY=1 bvenv/bin/python own_deckdeco.py, then make_mml.py again   (needs meshy/v3/deck_trace.npy = the bots walk trace)"""
import os, sys, math, json
os.environ.setdefault("BOTSONLY", "1")
sys.path.insert(0, "/home/claude/ng/scripts")
import numpy as np
import bpy
from mathutils import Vector
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, Point
import sim
from sim import COL, VIS, D, F
from own_lib import Geo, write_visual, MATS, sweep
import own_bounce                     # (registers the glowcap materials shcap / shstem)
V3D = "/home/claude/ng/meshy/v3/"; TEXD = "/home/claude/ng/tex/"
RNG = np.random.default_rng(1221)
extra_moss = []
DECKS = {1: 79.759, 2: 159.519}
TRACE = np.load(V3D + "deck_trace.npy")
HOLES = json.load(open(V3D + "deck_holes.json"))

# ---------------------------------------------------------------- textures: glowing moss
def make_moss_tex():
    if os.path.exists(TEXD + "own_gmoss_c.jpg"): return
    from PIL import Image, ImageFilter
    N = 1024
    def noise(sc, seed):
        r = np.random.default_rng(seed).random((N // sc + 2, N // sc + 2)).astype(np.float32)
        im = Image.fromarray((r * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)
        return np.asarray(im).astype(np.float32) / 255
    n = 0.5 * noise(64, 1) + 0.3 * noise(16, 2) + 0.2 * noise(4, 3)
    v = noise(96, 4)
    teal, deep, vio = np.array([0.12, 0.50, 0.52]), np.array([0.06, 0.24, 0.30]), np.array([0.36, 0.22, 0.58])
    c = deep + (teal - deep) * np.clip((n - 0.3) * 2.2, 0, 1)[..., None]
    c = c + (vio - c) * np.clip((v - 0.62) * 4, 0, 1)[..., None] * 0.8
    c *= (0.8 + 0.4 * noise(2, 5))[..., None]
    Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TEXD + "own_gmoss_c.jpg", quality=90)
    # spores: a few hundred soft dots, cyan and violet, denser in the teal tufts
    sp = np.zeros((N, N, 3), np.float32); r = np.random.default_rng(6)
    # (review: "fewer, clustered spore glow points rather than uniform speckles") - spores gather in ~40 colonies
    cols = r.integers(0, N, (40, 2))
    for _ in range(1100):
        cx_, cy_ = cols[r.integers(0, len(cols))]; rr_ = abs(r.normal(0, 26))
        th_ = r.uniform(0, 6.283); x, y = int(cx_ + rr_ * math.cos(th_)) % N, int(cy_ + rr_ * math.sin(th_)) % N
        col = np.array([0.45, 1.0, 1.0]) if r.random() < 0.72 else np.array([0.85, 0.55, 1.0])
        rad = r.integers(2, 6)
        ys, xs = np.ogrid[-rad:rad + 1, -rad:rad + 1]; m = np.exp(-(xs ** 2 + ys ** 2) / (0.5 * rad * rad))
        y0, x0 = max(0, y - rad), max(0, x - rad); y1, x1 = min(N, y + rad + 1), min(N, x + rad + 1)
        sp[y0:y1, x0:x1] += m[(y0 - y + rad):(y1 - y + rad), (x0 - x + rad):(x1 - x + rad), None] * col
    sp += c * 0.12
    Image.fromarray((np.clip(sp, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(TEXD + "own_gmoss_e.jpg", quality=90)
make_moss_tex()
MATS.update({
    "gmoss": dict(base="own_gmoss_c", emis="own_gmoss_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=2.6, rough=0.95),
    "postbark": dict(base="own_bark_c", normal="own_bark_n", emis="own_bark_e", tint=(0.78, 0.8, 1.0), glow=(1, 1, 1), strength=1.6, rough=0.8),
    "bead": dict(base="own_glow_cyan", emis="own_glow_cyan", tint=(1, 1, 1), glow=(0.7, 1, 1), strength=2.6, rough=0.3),
    "pstone": dict(base="own_rock_c", normal="own_rock_n", emis="own_rock_e", tint=(1.3, 1.3, 1.5), glow=(1, 1, 1), strength=4.0, rough=0.8, ns=0.8),
})

# ---------------------------------------------------------------- the grid: floor + walkways
def floor_grid(k, fy):
    me = "own_deck%d" % k
    xs = np.arange(-124, 125, 1.0); zs = np.arange(-124, 125, 1.0)
    FL = np.zeros((len(zs), len(xs)), bool); FY = np.full(FL.shape, np.nan)
    for i, z in enumerate(zs):
        for j, x in enumerate(xs):
            r = math.hypot(x, z)
            if r < 30 or r > 112: continue
            hc = COL.ray(np.array([x, fy + 7.0, z]), np.array([0.0, -1.0, 0.0]), 12)
            hv = VIS.ray(np.array([x, fy + 7.0, z]), np.array([0.0, -1.0, 0.0]), 12)
            if hc is None or hv is None: continue
            if COL.tag[hc[2]] != me or VIS.tag[hv[2]] != me: continue
            if abs(hc[0][1] - (fy + 0.16)) > 0.35: continue
            FL[i, j] = True; FY[i, j] = max(hc[0][1], hv[0][1])      # the VISIBLE plank top (the solid one can sit a little lower)
    # walkways
    t = TRACE[np.abs(TRACE[:, 1] - fy) < 3.0]
    kd = cKDTree(t[:, [0, 2]]) if len(t) else None
    WK = np.zeros(FL.shape, bool)
    G = np.stack(np.meshgrid(xs, zs), -1).reshape(-1, 2)
    if kd is not None: WK = (kd.query(G)[0] < 4.5).reshape(FL.shape)
    for h in HOLES.get(str(k), []):
        poly = Polygon(h["ring"]).buffer(4.0)
        WK |= np.array([poly.contains(Point(p)) for p in G]).reshape(FL.shape)
    return xs, zs, FL, FY, WK, t

def cell(xs, zs, x, z):
    j = int(round(x - xs[0])); i = int(round(z - zs[0]))
    return (i, j) if 0 <= i < len(zs) and 0 <= j < len(xs) else None

def floor_y(x, z, fy):
    h = COL.ray(np.array([x, fy + 7.0, z]), np.array([0.0, -1.0, 0.0]), 12)
    return h[0][1] if h is not None else fy + 0.16

# ---------------------------------------------------------------- 1. prop groups
GROUPS = {
    # name: radius, [(file, dx, dz, ry_mode, scale range, col)]
    # (review: "the brown tavern benches and pirate barrels clash" -> the hearth gets curved carved-bark benches (built into the
    #  deck model, see benches()); the lounge gets glowing lily stools round lily tables)
    "hearth": (6.5, [("hearth", 0, 0, "rand", (2.4, 2.6), True),
                     ("glow_flora", -5.6, 1.0, "rand", (1.0, 1.3), False), ("glow_flora", 1.0, -5.8, "rand", (0.9, 1.2), False),
                     ("glow_flora", 4.8, 3.6, "rand", (0.8, 1.0), False)]),
    "grove": (6.0, [("giant_shroom", 0, 0, "rand", (4.0, 4.8), True), ("giant_shroom", 3.6, 2.4, "rand", (2.4, 2.9), True),
                    ("giant_shroom", -3.0, 3.0, "rand", (1.7, 2.0), True), ("glow_flora", 2.4, -2.6, "rand", (1.1, 1.4), False),
                    ("glow_flora", -3.4, -1.6, "rand", (0.9, 1.2), False), ("shelf_fungus", 0.6, 4.4, "rand", (1.1, 1.3), False),
                    ("glow_flora", 4.6, -0.4, "rand", (0.8, 1.0), False)]),
    "nook": (5.5, [("root_arch", 0, 0, "rand", (2.7, 3.0), True), ("bark_critter", 0.0, 0.6, "rand", (1.1, 1.3), True),
                   ("glow_flora", 3.2, 1.5, "rand", (1.2, 1.4), False), ("glow_flora", -3.1, 1.2, "rand", (1.1, 1.3), False),
                   ("glow_flora", 1.6, 2.9, "rand", (0.9, 1.1), False),
                   ("giant_shroom", 2.6, -2.8, "rand", (1.2, 1.5), True), ("shelf_fungus", -2.5, -2.6, "rand", (0.9, 1.1), False)]),
    "lounge": (6.0, [("lily_floor", 0, 0, "rand", (1.25, 1.35), True), ("lily_floor", 3.9, 2.0, "rand", (1.05, 1.15), True),
                     ("lily_floor", 1.9, 0.4, "rand", (0.42, 0.46), False), ("lily_floor", -1.9, -0.3, "rand", (0.42, 0.46), False),
                     ("lily_floor", 0.3, 1.95, "rand", (0.42, 0.46), False), ("lily_floor", -0.2, -1.95, "rand", (0.42, 0.46), False),
                     ("lily_floor", 5.6, 2.6, "rand", (0.40, 0.44), False), ("lily_floor", 3.4, 3.9, "rand", (0.40, 0.44), False),
                     ("glow_flora", -3.4, 1.8, "rand", (1.0, 1.3), False), ("giant_shroom", -2.9, -3.4, "rand", (2.6, 3.0), True)]),
}
ORDER = ["hearth", "grove", "nook", "lounge", "grove", "lounge", "nook", "grove"]

def place_groups(k, fy, xs, zs, FL, WK):
    ok = FL & ~WK
    clear = ndimage.distance_transform_edt(ok)            # metres to the nearest walkway / edge / obstacle
    picks, items, used = [], [], []
    cand = [(clear[i, j], xs[j], zs[i]) for i in range(len(zs)) for j in range(len(xs)) if clear[i, j] >= 5.0]
    RNG.shuffle(cand); cand.sort(key=lambda c: -min(c[0], 9))
    for gname in ORDER:
        R = GROUPS[gname][0]
        for cl, x, z in cand:
            if cl < R or any(math.hypot(x - a, z - b) < R + r2 + 7 for a, b, r2 in used): continue
            used.append((x, z, R)); picks.append((gname, x, z)); break
    for gname, cx, cz in picks:
        rot = RNG.uniform(0, 360); c_, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for f, dx, dz, mode, (s0, s1), col in GROUPS[gname][1]:
            x, z = cx + dx * c_ - dz * s_, cz + dx * s_ + dz * c_
            ij = cell(xs, zs, x, z)
            if ij is None or clear[ij] < 1.6: continue
            ry = math.degrees(math.atan2(-(cz - z), (cx - x))) if mode == "face" else RNG.uniform(0, 360)
            s = round(RNG.uniform(s0, s1), 3)
            items.append({"f": f, "t": [round(x, 3), round(floor_y(x, z, fy), 3), round(z, 3), 0, round(ry, 1), 0, s, s, s], "col": col, "group": gname})
    return picks, items

# ---------------------------------------------------------------- 2. the flush dressing
def blob(n, r0, rough, seed):
    r = np.random.default_rng(seed); ph = r.uniform(0, 2 * math.pi, 3)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rr = r0 * (1 + rough * (0.5 * np.sin(2 * a + ph[0]) + 0.3 * np.sin(3 * a + ph[1]) + 0.2 * np.sin(5 * a + ph[2])) + rough * 0.15 * r.standard_normal(n))
    return a, np.maximum(rr, r0 * 0.35)

def moss(geo, k, fy, xs, zs, FL, FY, extra_centres):
    """(review: "flat low-poly carpets ... zero thickness, sharp straight borders") - each mat is now a soft MOUND (rings rising
    to ~12 cm in the middle), with a fractal, many-pointed outline, and a fringe of little 3D moss tufts round its rim"""
    centres = list(extra_centres)
    idx = np.argwhere(FL); RNG.shuffle(idx)
    for i, j in idx[:400]:
        if len(centres) >= 30 + len(extra_centres): break
        x, z = xs[j], zs[i]
        if all(math.hypot(x - a, z - b) > 9 for a, b, _ in centres): centres.append((x, z, RNG.uniform(2.5, 5.5)))
    for n_, (cx, cz, R) in enumerate(centres):
        ij = cell(xs, zs, cx, cz)
        if ij is None or not FL[ij]: continue
        NP = 64; a = np.linspace(0, 2 * math.pi, NP, endpoint=False); rr0 = np.random.default_rng(n_ + 1000 * k)
        ph = rr0.uniform(0, 6.28, 6)
        rr = R * (1 + 0.28 * np.sin(2 * a + ph[0]) + 0.16 * np.sin(3 * a + ph[1]) + 0.10 * np.sin(7 * a + ph[2])
                  + 0.06 * np.sin(13 * a + ph[3]) + 0.05 * rr0.standard_normal(NP))
        rr = np.maximum(rr, R * 0.35)
        edge = []
        for ai, ri in zip(a, rr):
            for f in (1.0, 0.85, 0.7, 0.55, 0.4):
                x, z = cx + ri * f * math.cos(ai), cz + ri * f * math.sin(ai); c2 = cell(xs, zs, x, z)
                if c2 is not None and FL[c2]: break
            else: x, z = cx, cz
            edge.append((x - cx, z - cz))
        edge = np.array(edge)
        y0 = (FY[ij] if not np.isnan(FY[ij]) else fy + 0.16) + 0.035 + 0.0035 * (n_ % 13)
        RINGS = [1.0, 0.82, 0.6, 0.35, 0.0]; HGT = [0.0, 0.05, 0.09, 0.115, 0.125]
        V, N, UV, Fc = [], [], [], []
        for f, h in zip(RINGS, HGT):
            for q in range(NP if f > 0 else 1):
                ex, ez = edge[q] * f if f > 0 else (0.0, 0.0)
                x, z = cx + ex, cz + ez; V.append((x, y0 + h + 0.012 * math.sin(x * 1.7 + z * 2.3), z))
                N.append((0, 1, 0)); UV.append((x / 4.0, z / 4.0))
        for rI in range(len(RINGS) - 2):
            for q in range(NP):
                a1, b1, a2, b2 = rI * NP + q, rI * NP + (q + 1) % NP, (rI + 1) * NP + q, (rI + 1) * NP + (q + 1) % NP
                Fc += [(a1, a2, b1), (b1, a2, b2)]
        cI = (len(RINGS) - 1) * NP; lr = (len(RINGS) - 2) * NP
        for q in range(NP): Fc.append((lr + q, cI, lr + (q + 1) % NP))
        base = len(V)                                            # a skirt down into the planks
        for q in range(NP): ex, ez = edge[q]; V.append((cx + ex * 1.02, y0 - 0.06, cz + ez * 1.02)); N.append((0, 1, 0)); UV.append(((cx + ex) / 4.0, (cz + ez) / 4.0 + 0.02))
        for q in range(NP):
            a1, b1, a2, b2 = q, (q + 1) % NP, base + q, base + (q + 1) % NP
            Fc += [(a1, b1, b2), (a1, b2, a2)]
        geo.add("gmoss", V, N, UV, Fc)
        # tufts round the rim: little 3-blade clumps of moss, 8-22 cm tall, every ~0.7 m of outline
        per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([edge, edge[:1]]), axis=0), axis=1))])
        for s_ in np.arange(0.2, per[-1], 0.7):
            q = min(NP - 1, int(np.searchsorted(per, s_) - 1)); u = (s_ - per[q]) / (per[q + 1] - per[q] + 1e-9)
            e = edge[q] + (edge[(q + 1) % NP] - edge[q]) * u; e = e * RNG.uniform(0.86, 0.98)
            tuft(geo, cx + e[0], y0 + 0.02, cz + e[1], RNG.uniform(0.08, 0.22))
    return len(centres)

def tuft(geo, x, y, z, h):
    V, N, UV, Fc = [], [], [], []
    for b in range(3):
        t = RNG.uniform(0, 6.28); lean = RNG.uniform(0.15, 0.4); w = h * 0.35
        d = np.array([math.cos(t), 0, math.sin(t)]); sd = np.array([-d[2], 0, d[0]])
        p0 = np.array([x, y, z]) + d * 0.03; tip = p0 + np.array([0, h, 0]) + d * h * lean
        i0 = len(V); V += [p0 - sd * w, p0 + sd * w, tip]; n_ = np.cross(sd, tip - p0); n_ /= np.linalg.norm(n_) + 1e-9
        N += [tuple(n_)] * 3; UV += [(x / 4, z / 4), (x / 4 + 0.03, z / 4), (x / 4 + 0.015, z / 4 + 0.05)]
        Fc += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 1)]
    geo.add("gmoss", V, N, UV, Fc)

def benches(geo, items, fy):
    """(review: swap the tavern benches for "dark indigo carved-bark benches") - three curved bark benches hugging each hearth:
    a rounded seat swept round the fire at 4.2 m, on root legs, with a glowing vein inlay along the top"""
    n = 0
    for it in items:
        if it["f"] != "hearth": continue
        cx, y0, cz = it["t"][0], it["t"][1], it["t"][2]; a0 = RNG.uniform(0, 6.28)
        for b in range(3):
            A = a0 + b * 2 * math.pi / 3; span = math.radians(68)
            P = [np.array([cx + 4.25 * math.cos(A + u), y0 + 0.47, cz + 4.25 * math.sin(A + u)]) for u in np.linspace(-span / 2, span / 2, 18)]
            seat = [(-0.36, -0.12), (0.36, -0.12), (0.4, 0.02), (0.3, 0.11), (0.0, 0.14), (-0.3, 0.11), (-0.4, 0.02)]
            sweep(geo, "postbark", np.array(P), seat, tile=(1.6, 0.8), cap=True)
            Pv = [p + np.array([0, 0.145, 0]) for p in P[2:-2]]
            sweep(geo, "bead", np.array(Pv), [(-0.03, 0), (0.03, 0), (0.0, 0.012)], tile=(2, 1), cap=True)
            for u in (-span * 0.38, 0.0, span * 0.38):           # root legs, splaying out
                top = np.array([cx + 4.25 * math.cos(A + u), y0 + 0.4, cz + 4.25 * math.sin(A + u)])
                out = np.array([math.cos(A + u), 0, math.sin(A + u)])
                for sg in (-1, 1):
                    foot = top + out * 0.32 * sg + np.array([0, -0.4, 0])
                    leg = [top + (foot - top) * t + np.array([0, 0.05 * math.sin(math.pi * t), 0]) for t in np.linspace(0, 1, 6)]
                    lathe_tube(geo, "postbark", leg, [0.12 - 0.03 * t for t in np.linspace(0, 1, 6)])
            n += 1
    return n

def lathe_tube(geo, mat, P, R, sides=6):
    prof = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    g2 = Geo(); sweep(g2, mat, np.asarray(P, float), prof, tile=(1.0, 1.0))
    part = g2.parts[mat]; V = np.concatenate(part["V"]); ring = sides + 1
    for q in range(len(P)): V[q * ring:(q + 1) * ring] = P[q] + (V[q * ring:(q + 1) * ring] - P[q]) * R[q]
    geo.add(mat, V, np.concatenate(part["N"]), np.concatenate(part["UV"]), np.concatenate(part["F"]))

def lathe_geo(geo, mat, prof, seg, c, uvs=1.0):
    V, N, UV, Fc = [], [], [], []
    for i, (r, h) in enumerate(prof):
        for j in range(seg + 1):
            t = 2 * math.pi * j / seg
            V.append((c[0] + r * math.cos(t), c[1] + h, c[2] + r * math.sin(t)))
            dr = prof[min(i + 1, len(prof) - 1)][0] - prof[max(i - 1, 0)][0]; dh = prof[min(i + 1, len(prof) - 1)][1] - prof[max(i - 1, 0)][1]
            n = np.array([dh * math.cos(t), -dr, dh * math.sin(t)]); n /= np.linalg.norm(n) + 1e-9
            N.append(tuple(n)); UV.append((j / seg * uvs, i / (len(prof) - 1)))
    for i in range(len(prof) - 1):
        for j in range(seg):
            a, b, c2, d = i * (seg + 1) + j, i * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j
            Fc += [(a, c2, b), (a, d, c2)]
    geo.add(mat, V, N, UV, Fc)

def glowcap(geo, x, y, z, h, r, tilt=0.0, yaw=0.0):
    g2 = Geo()
    lathe_geo(g2, "shstem", [(0.0, 0), (r * 0.32, 0), (r * 0.24, h * 0.55), (r * 0.27, h * 0.92), (0.0, h * 0.92)], 7, (0, 0, 0))
    lathe_geo(g2, "shcap", [(0.0, h * 0.86), (r, h * 0.86), (r * 0.92, h * 0.98), (r * 0.6, h * 1.12), (0.0, h * 1.18)], 9, (0, 0, 0))
    ct, st, cy_, sy_ = math.cos(tilt), math.sin(tilt), math.cos(yaw), math.sin(yaw)
    Rm = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]]) @ np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
    for m, part in g2.parts.items():
        for V, N, UV, Fc in zip(part["V"], part["N"], part["UV"], part["F"]):
            geo.add(m, (np.asarray(V) @ Rm.T) + [x, y, z], np.asarray(N) @ Rm.T, UV, Fc)

def capcluster(geo, x, y, z):
    """(review: "cluster and randomize path mushrooms" - 2-5 caps of mixed size, yaw and lean instead of a marching row)"""
    n = int(RNG.integers(2, 6)); big = RNG.uniform(0.6, 1.1)
    for i in range(n):
        a = RNG.uniform(0, 6.28); d = 0 if i == 0 else RNG.uniform(0.18, 0.5)
        h = big * (1.0 if i == 0 else RNG.uniform(0.35, 0.75))
        glowcap(geo, x + d * math.cos(a), y, z + d * math.sin(a), h, h * RNG.uniform(0.42, 0.6), tilt=RNG.uniform(0.0, 0.35) * (i > 0), yaw=a)

def stone(geo, x, y, z, r, seed):
    a, rr = blob(9, r, 0.18, seed); top, bot = y + 0.045, y - 0.04
    V = [(x, top + 0.015, z)] + [(x + q * math.cos(t), top, z + q * math.sin(t)) for t, q in zip(a, rr)] + \
        [(x + q * 1.06 * math.cos(t), bot, z + q * 1.06 * math.sin(t)) for t, q in zip(a, rr)]
    n = len(a); N = [(0, 1, 0)] * (n + 1) + [(math.cos(t), 0.3, math.sin(t)) for t in a]
    UV = [(v[0] / 1.5, v[2] / 1.5) for v in V]
    Fc = [(0, 1 + (q + 1) % n, 1 + q) for q in range(n)]
    for q in range(n):
        a1, b1, a2, b2 = 1 + q, 1 + (q + 1) % n, 1 + n + q, 1 + n + (q + 1) % n
        Fc += [(a1, b1, b2), (a1, b2, a2)]
    geo.add("pstone", V, N, UV, Fc)

def paths(geo, k, fy, xs, zs, FL, FY, t, avoid):
    if not len(t): return 0, 0
    segs, cur = [], [t[0]]
    for p in t[1:]:
        if np.linalg.norm((p - cur[-1])[[0, 2]]) > 1.5:
            if len(cur) > 8: segs.append(np.array(cur))
            cur = []
        cur.append(p)
    if len(cur) > 8: segs.append(np.array(cur))
    placed = []; ns = nc = 0
    for sgm in segs:
        P = sgm[:, [0, 2]]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for q, s in enumerate(np.arange(1.0, L[-1], 2.2)):
            i = min(len(P) - 2, np.searchsorted(L, s) - 1); u = (s - L[i]) / (L[i + 1] - L[i] + 1e-9)
            p = P[i] + (P[i + 1] - P[i]) * u; d = P[i + 1] - P[i]; d /= np.linalg.norm(d) + 1e-9; side = np.array([-d[1], d[0]])
            for sg in (-1, 1):
                c = p + side * sg * 1.8
                if any(np.hypot(*(c - o)) < 1.5 for o in placed) or any(np.hypot(c[0] - a, c[1] - b) < r for a, b, r in avoid): continue
                ij = cell(xs, zs, c[0], c[1])
                if ij is None or not FL[ij]: continue
                y = FY[ij] if not np.isnan(FY[ij]) else fy + 0.16
                placed.append(c); stone(geo, c[0], y, c[1], RNG.uniform(0.6, 0.82), len(placed)); ns += 1
                if RNG.random() < 0.16:
                    off = c + side * sg * RNG.uniform(1.0, 1.6) + d * RNG.uniform(-0.6, 0.6); ij2 = cell(xs, zs, off[0], off[1])
                    if ij2 is not None and FL[ij2]:
                        capcluster(geo, off[0], y, off[1]); nc += 1
    return ns, nc

def roots(geo, k, fy, xs, zs, FL, FY, WK, avoid, extra):
    # start cells: floor cells next to the trunk (inner edge), off the walkways
    inner = []
    for i, j in np.argwhere(FL & ~WK):
        x, z = xs[j], zs[i]; r = math.hypot(x, z); a = math.atan2(z, x)
        ij = cell(xs, zs, (r - 2.0) * math.cos(a), (r - 2.0) * math.sin(a))
        if ij is not None and not FL[ij] and r < 75: inner.append((x, z, a, r))
    RNG.shuffle(inner); made = []; global extra_moss
    for x, z, a, r in inner:
        if len(made) >= 7: break
        if any(abs(((a - b + math.pi) % (2 * math.pi)) - math.pi) < 0.22 for b in made): continue
        # (Antigravity's review: some roots looked detached) - only where the trunk's bark is right there at the deck's inner edge
        ij0 = cell(xs, zs, x, z); y0 = (FY[ij0] if ij0 is not None and not np.isnan(FY[ij0]) else fy + 0.16) + 0.4
        hb = VIS.ray(np.array([x, y0, z]), np.array([-math.cos(a), 0.0, -math.sin(a)]), 3.0)
        if hb is None or not VIS.tag[hb[2]].startswith(("trunk", "own_trunk", "crown_fork")): continue
        r = math.hypot(hb[0][0], hb[0][2])                   # start the root INSIDE the bark it grows from
        Lr = RNG.uniform(6, 11); n = 28; pts = []; good = True
        wob = RNG.uniform(-0.6, 0.6); ph = RNG.uniform(0, 6)
        for q in range(n):
            u = q / (n - 1); rr = r - 1.5 + (Lr + 1.5) * u; aa = a + wob * u + 0.07 * math.sin(ph + u * 5) * u
            px, pz = rr * math.cos(aa), rr * math.sin(aa); ij = cell(xs, zs, px, pz)
            if u > 0.12 and (ij is None or not FL[ij] or WK[ij] or any(math.hypot(px - a2, pz - b2) < r2 for a2, b2, r2 in avoid)): good = False; break
            rad = 0.95 * (1 - u) ** 0.9 + 0.08
            pts.append((px, (FY[ij] if ij is not None and not np.isnan(FY[ij]) else fy + 0.16) + 0.34 - rad * 0.9 + 0.25 * max(0, 0.25 - u) - 0.9 * max(0, u - 0.62) ** 1.5, pz, max(rad, 0.22)))   # the tail dives into the planks instead of thinning to a stick
        if not good: continue
        P = np.array([p[:3] for p in pts]); R = [p[3] for p in pts]
        # (review: "widen and taper the root ridges where they emerge from the trunk with faint cyan veins, tucked moss, and small
        #  ferns/shelf fungi along the trunk wall") - a flattened, wide cross-section (1.7 x as wide as tall), bigger at the trunk,
        #  the bright-veined bark; then moss at its foot and fungi + flora on the trunk wall beside it
        prof = [(1.7 * math.cos(t), 0.6 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
        R = [r_ * (1.0 + 0.6 * max(0.0, 0.3 - q / len(R)) / 0.3) for q, r_ in enumerate(R)]
        g2 = Geo(); sweep(g2, "postbark", P, prof, tile=(3.0, 2.0))
        part = g2.parts["postbark"]; Vv = np.concatenate(part["V"]); ring = len(prof) + 1
        for q in range(len(P)): Vv[q * ring:(q + 1) * ring] = P[q] + (Vv[q * ring:(q + 1) * ring] - P[q]) * R[q]
        geo.add("postbark", Vv, np.concatenate(part["N"]), np.concatenate(part["UV"]), np.concatenate(part["F"]))
        made.append(a)
        wall = hb[0]; outw = np.array([math.cos(a), 0.0, math.sin(a)]); tang = np.array([-math.sin(a), 0.0, math.cos(a)])
        for sg, hgt in ((-1, 1.1), (1, 2.3), (-1, 3.2)):
            p = wall + outw * 0.15 + tang * sg * RNG.uniform(1.6, 2.8)
            hh = VIS.ray(p + outw * 3 + [0, hgt, 0], -outw, 6.0)
            if hh is None: continue
            q_ = np.asarray(hh[0]) + outw * 0.1; s_ = round(RNG.uniform(0.9, 1.3), 3)
            extra.append({"f": "shelf_fungus", "t": [round(q_[0], 3), round(q_[1], 3), round(q_[2], 3), 0, round(-math.degrees(a) + 90, 1), 0, s_, s_, s_], "col": False, "group": "root"})
        for sg in (-1, 1):
            p = np.array(P[3]) + tang * sg * RNG.uniform(1.4, 2.2)
            ij2 = cell(xs, zs, p[0], p[2])
            if ij2 is not None and FL[ij2] and not WK[ij2]:
                s_ = round(RNG.uniform(0.7, 1.0), 3)
                extra.append({"f": "glow_flora", "t": [round(p[0], 3), round(floor_y(p[0], p[2], fy), 3), round(p[2], 3), 0, round(RNG.uniform(0, 360), 1), 0, s_, s_, s_], "col": False, "group": "root"})
        extra_moss.append((P[2][0], P[2][2], 2.2))
    return len(made)

if __name__ == "__main__":
    out = []
    for k, fy in DECKS.items():
        xs, zs, FL, FY, WK, t = floor_grid(k, fy)
        picks, items = place_groups(k, fy, xs, zs, FL, WK)
        out += items
        avoid = [(it["t"][0], it["t"][2], 1.2 * it["t"][6]) for it in items]
        geo = Geo(); extra = []; extra_moss.clear()
        nr = roots(geo, k, fy, xs, zs, FL, FY, WK, avoid, extra)
        nb = benches(geo, items, fy)
        nm = moss(geo, k, fy, xs, zs, FL, FY, [(x, z, 7.5) for _, x, z in picks] + list(extra_moss))
        ns, nc = paths(geo, k, fy, xs, zs, FL, FY, t, avoid)
        out += extra
        write_visual("own_deckdeco%d" % k, geo)
        print("deck %d: floor %d cells, walkway %d | groups %s | moss %d, path stones %d, cap clusters %d, roots %d, benches %d, root fungi/flora %d" %
              (k, FL.sum(), (FL & WK).sum(), [g for g, _, _ in picks], nm, ns, nc, nr, nb, len(extra)))
        np.savez("/tmp/deckgrid%d.npz" % k, xs=xs, zs=zs, FL=FL, WK=WK)
    json.dump(out, open(V3D + "deck_deco.json", "w"), indent=0, default=float)
    print("props", len(out))
