"""v11 THE TREEHOUSE at the top of the tree (the owner's reference: a warm wooden treehouse village round a great trunk - stacked
houses with glowing windows, pagoda roofs, wraparound walkways with railings, lanterns, violet banners, a big NightGlyders sign,
and a place to look out over the gliders and the moths).  Everything is OUR OWN geometry, warm "closer to the sun" palette.

Layout (bowl floor F0 = 239.278, our polar convention x = r cos az, z = r sin az; az 90 = the front, toward the island's edge):
  CORE      the Heartwood: a hollow bark tower r 3.65-5.2 round the lift shaft, door at az 90 (the seed pod now stops up here)
  RAMP      the Sun Stair: a helix r 5.2-9.4 round the core from the floor (az 110) to the Lookout, 15 m a turn (18 deg)
  DECKS     three big sector decks r 9.4-23.5, each joined to the ramp where the heights meet (a gap in both railings):
            D1 +10 m (az 300-40), D2 +21 m (az 204-304), D3 +32 m (az 108-208) - two cottages on each
  GROUND    three cottages on the bowl floor under the high decks
  LOOKOUT   +45 m: a round floor r 16 with a pagoda pavilion, the NightGlyders sign facing the front
  SKY BRIDGE from the Lookout out over the crown's rim (az 70) to the GLYDE POINT - a balcony outside the rim with a clear view of
            the glide routes and the riding moths, and an open gap in its rail: jump and glyde!
Solid: closed prisms / boxes / capped sweeps only (sim.py's closed-solid gate).  Writes own_treehouse(.glb, _col.glb),
own_th_houses(.glb) (the cottages are a separate file so the big pieces can stream first) and own_sky_gold(.glb).
usage: python3 own_treehouse.py"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
from own_poly import *
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

F0 = CF
R_IN, R_CORE = 3.65, 5.2
RAMP_R0, RAMP_R1, RAMP_AZ0, RAMP_RISE = R_CORE, 9.4, 110.0, 15.0
DOOR_AZ, DOOR_HW, DOOR_H = 90.0, 1.7, 4.0
CORE_TOP = 51.0
DECKS = [("d1", 10.0, 300.0, 40.0), ("d2", 21.0, 204.0, 304.0), ("d3", 32.0, 108.0, 208.0)]
DECK_R0, DECK_R1, DECK_T = RAMP_R1, 23.5, 0.6
LOOK_H, LOOK_R = 45.0, 16.0
BRIDGE_AZ, GP_R, GP_RAD = 70.0, 75.0, 6.5
RAIL_H = 1.1
rng = np.random.default_rng(2611)

def P(az, r, h): return polar(az, r, F0 + h)
def ramp_h(az):
    """height of the ramp top above F0 at an UNWRAPPED azimuth (az >= RAMP_AZ0)"""
    return (az - RAMP_AZ0) / 360.0 * RAMP_RISE
def ramp_az(h): return RAMP_AZ0 + h / RAMP_RISE * 360.0
RAMP_END = ramp_az(LOOK_H)

vis = Geo(); hv = Geo(); cm = ColMesh()

def fix(g, mat, want):
    """turn the last part added to g[mat] so its mean normal points along `want` (a vector, or a function of the vertex)"""
    p = g.parts[mat]; N = p["N"][-1]; V = p["V"][-1]
    w = want(V) if callable(want) else np.broadcast_to(np.asarray(want, float), V.shape)
    if np.mean(np.einsum("ij,ij->i", N, w)) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -N
outward = lambda V: V * [1, 0, 1]
inward = lambda V: -V * [1, 0, 1]

# ------------------------------------------------------------------ small parts
def post(g, p0, h, w=0.2, mat="sunwood", col=True):
    p0 = np.asarray(p0, float)
    sweep(g, mat, np.array([p0, p0 + [0, h, 0]]), rounded_rect(w, w, w * 0.25, seg=1), tile=(1.5, 1.0), cap=True)
    if col: box_solid(cm, p0 + [0, h / 2, 0], [np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])], [w / 2, h / 2, w / 2])

def railing(g, pts, h=RAIL_H, every=2.4, glow=True, col=True, end_posts=True):
    """a wooden railing along a polyline of FOOT points (each point is where the rail stands): posts, a top rail, a mid rail,
    a gold glow line under the top rail; solid = one closed block per segment"""
    pts = np.asarray(pts, float)
    if len(pts) < 2: return
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    if L[-1] < 0.3: return
    sweep(g, "sunwood", pts + [0, h, 0], rounded_rect(0.16, 0.12, 0.05, seg=1), tile=(2.0, 1.0), cap=True)
    sweep(g, "sunwood", pts + [0, h * 0.5, 0], rounded_rect(0.08, 0.08, 0.03, seg=1), tile=(2.0, 1.0), cap=True)
    if glow: sweep(g, "glow_gold", pts + [0, h - 0.1, 0] + np.array([0, 0, 0]), circle(0.03, 4), tile=(3.0, 1.0), cap=True)
    n = max(1, int(round(L[-1] / every)))
    for k in range(n + 1):
        if not end_posts and k in (0, n): continue
        s = L[-1] * k / n; q = np.array([np.interp(s, L, pts[:, i]) for i in range(3)])
        sweep(g, "sunwood", np.array([q - [0, 0.05, 0], q + [0, h + 0.08, 0]]), rounded_rect(0.16, 0.16, 0.04, seg=1), tile=(1.0, 1.0), cap=True)
    if col:
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a; Ld = np.linalg.norm(d)
            if Ld < 1e-3: continue
            t = d / Ld; s_ = np.cross([0, 1, 0], t); s_ /= np.linalg.norm(s_) + 1e-12; u = np.cross(t, s_)
            box_solid(cm, (a + b) / 2 + u * h / 2, [t, u, s_], [Ld / 2 + 0.05, h / 2, 0.09])

def lantern(g, p, s=1.0, hang=0.0):
    """a warm hanging lantern: wooden cap + amber glass + base (+ a cord up to its hook)"""
    p = np.asarray(p, float)
    if hang > 0: sweep(g, "rope", np.array([p + [0, 0.42 * s, 0], p + [0, 0.42 * s + hang, 0]]), circle(0.02, 3), tile=(0.5, 0.3))
    box_geo(g, "window", p, [np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])], [0.2 * s, 0.26 * s, 0.2 * s], tile=0.4 * s)
    for dy, hw in ((0.3, 0.27), (-0.29, 0.24)):
        box_geo(g, "sunwood_dk", p + [0, dy * s, 0], [np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])], [hw * s, 0.04 * s, hw * s], tile=0.5)
    cap = np.array([[p[0] + 0.3 * s * c, p[1] + 0.34 * s, p[2] + 0.3 * s * d] for c, d in ((1, 1), (-1, 1), (-1, -1), (1, -1))] + [p + [0, 0.52 * s, 0]])
    g.add("sunwood_dk", cap, vertex_normals(cap, np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])), cap[:, [0, 2]] / 0.5, np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]]))

def banner(g, top, t_dir, w=1.6, h=4.2):
    """a violet cloth banner hanging from `top` (centre of its top edge), facing along t_dir (horizontal unit vector)"""
    top = np.asarray(top, float); n = np.asarray(t_dir, float); s = np.cross([0, 1, 0], n); s /= np.linalg.norm(s)
    rows = 6; Pb = []
    for i in range(rows + 1):
        f = i / rows; y = -h * f; sway = 0.08 * math.sin(f * 2.2)
        Pb.append([top + s * (w / 2) * c + [0, y, 0] + n * sway for c in (-1, 0, 1)])
    Pb = np.array(Pb)
    Pb[-1, 1] += [0, -0.45, 0]                               # swallow-tail point
    UV = np.stack(np.broadcast_arrays(np.array([0, 0.5, 1.0])[None, :], (1 - np.linspace(0, 1, rows + 1))[:, None]), -1)
    grid(g, "banner", Pb, UV); fix(g, "banner", n)
    sweep(g, "sunwood_dk", np.array([top - s * (w / 2 + 0.15), top + s * (w / 2 + 0.15)]) + [0, 0.05, 0], circle(0.06, 6), tile=(1.0, 0.5), cap=True)

# ------------------------------------------------------------------ THE CORE (Heartwood tower round the lift)
def core():
    ann = disc(0, 0, R_CORE, 96).difference(disc(0, 0, R_IN, 96))
    a = math.radians(DOOR_AZ); d = np.array([math.cos(a), math.sin(a)]); s = np.array([-d[1], d[0]])
    slot = Polygon([tuple(d * 2.0 + s * DOOR_HW), tuple(d * 7.0 + s * DOOR_HW), tuple(d * 7.0 - s * DOOR_HW), tuple(d * 2.0 - s * DOOR_HW)])
    low = ann.difference(slot)
    poly_walls(vis, "bark_warm", low, F0, F0 + DOOR_H, 6.0)
    poly_walls(vis, "bark_warm", ann, F0 + DOOR_H, F0 + CORE_TOP, 6.0)
    flat_poly(vis, "sunwood", ann, F0 + CORE_TOP, 2.0)
    prism(cm, low, F0 + DOOR_H, DOOR_H); prism(cm, ann, F0 + CORE_TOP, CORE_TOP - DOOR_H)
    # the door: a carved arch frame on the outside, a lintel with a gold glow line, two lanterns
    door_c = P(DOOR_AZ, R_CORE + 0.12, 0); t3 = np.array([s[0], 0, s[1]]); n3 = np.array([d[0], 0, d[1]])
    arch = [door_c - t3 * (DOOR_HW + 0.15)] + [door_c + t3 * (DOOR_HW + 0.15) * math.cos(th) + np.array([0, DOOR_H - 0.6 + 0.9 * math.sin(th), 0]) for th in np.linspace(math.pi, 0, 13)] + [door_c + t3 * (DOOR_HW + 0.15)]
    arch[0] = arch[0] * [1, 0, 1] + [0, F0, 0]; arch[-1] = arch[-1] * [1, 0, 1] + [0, F0, 0]
    sweep(vis, "sunwood", np.array(arch), rounded_rect(0.42, 0.34, 0.1, seg=1), tile=(2.0, 1.0), cap=True)
    sweep(vis, "glow_gold", np.array(arch[1:-1]) + n3 * 0.2, circle(0.05, 5), tile=(3.0, 1.0), cap=True)
    for sg in (-1, 1): lantern(vis, door_c + t3 * sg * (DOOR_HW + 0.9) + n3 * 0.5 + [0, DOOR_H + 0.2, 0], 1.0, 0.5)
    # carved rings + gold bands round the tower (between the ramp turns, never in the walkway: they sit at r 5.2-5.45)
    for hh in (6.5, 17.0, 28.0, 39.5):
        ring = np.array([P(az, R_CORE + 0.08, hh) for az in np.linspace(0, 360, 97)])
        sweep(vis, "sunwood", ring, rounded_rect(0.3, 0.5, 0.1, seg=1), tile=(3.0, 1.0))
        sweep(vis, "glow_gold", ring + (ring * [1, 0, 1]) / np.linalg.norm(ring * [1, 0, 1], axis=1, keepdims=True) * 0.17, circle(0.04, 4), tile=(3.0, 1.0))
    # warm windows up the tower (the shaft is lit inside) - on the outside face, between the ramp turns
    for k in range(18):
        az = 40 + k * 67.0; hh = 5.5 + k * 2.5
        if hh > CORE_TOP - 3: break
        if abs(((az - DOOR_AZ + 180) % 360) - 180) < 30 and hh < 6: continue
        rh = ramp_h(RAMP_AZ0 + ((az - RAMP_AZ0) % 360)); turns = [rh + RAMP_RISE * m for m in range(4)]
        if min(abs(hh - t) for t in turns) < 1.6 or min(abs(hh + 1.6 - t) for t in turns) < 1.2: continue
        c3 = P(az, R_CORE + 0.04, hh); nn = c3 * [1, 0, 1]; nn /= np.linalg.norm(nn); tt = np.cross([0, 1, 0], nn)
        win(vis, c3, nn, tt, 0.9, 1.3)

def win(g, c, n, t, w, h, frame=True):
    """a glowing window on a wall: centre c, wall normal n, along-wall t (both unit), size w x h; 4 cm proud + a wooden frame"""
    c = np.asarray(c, float) + n * 0.04; up = np.array([0, 1.0, 0])
    Q = np.array([c - t * w / 2 - up * h / 2, c + t * w / 2 - up * h / 2, c + t * w / 2 + up * h / 2, c - t * w / 2 + up * h / 2])
    g.add("window", Q, np.tile(n, (4, 1)), np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), np.array([[0, 1, 2], [0, 2, 3]]))
    fix(g, "window", n)
    if frame:
        for sg in (-1, 1):
            box_geo(g, "sunwood_dk", c + t * sg * (w / 2 + 0.06), [t, up, n], [0.07, h / 2 + 0.12, 0.06], tile=1.0)
        box_geo(g, "sunwood_dk", c + up * (h / 2 + 0.06), [t, up, n], [w / 2 + 0.13, 0.07, 0.06], tile=1.0)
        box_geo(g, "sunwood", c - up * (h / 2 + 0.08) + n * 0.06, [t, up, n], [w / 2 + 0.22, 0.07, 0.14], tile=1.0)

# ------------------------------------------------------------------ THE SUN STAIR (helix ramp)
def ramp():
    A = np.arange(RAMP_AZ0, RAMP_END + 0.01, 2.5)
    T_TOP = 0.45
    tops_i = np.array([P(a, RAMP_R0 - 0.3, ramp_h(a)) for a in A])          # (tucked 0.3 into the core: no slot)
    tops_o = np.array([P(a, RAMP_R1, ramp_h(a)) for a in A])
    # under the low start the ramp is solid down to the floor (no gap to crawl into)
    bot_h = np.array([max(-0.05, ramp_h(a) - T_TOP) if ramp_h(a) > 3.6 else -0.05 for a in A])
    bots_i = np.array([P(a, RAMP_R0 - 0.3, b) for a, b in zip(A, bot_h)]); bots_o = np.array([P(a, RAMP_R1, b) for a, b in zip(A, bot_h)])
    # top: planks across the walk (u along the path), 4 rows across
    rows = np.array([tops_i * (1 - f) + tops_o * f for f in np.linspace(0, 1, 5)]).transpose(1, 0, 2)   # (along, across)
    along = arclen(rows, 0); across = arclen(rows, 1)
    UV = np.stack([across / 4.0, along / 4.0], -1)
    grid(vis, "sunplank", rows, UV); fix(vis, "sunplank", [0, 1, 0])
    # outer face (fascia) + underside
    face = np.array([bots_o, tops_o]).transpose(1, 0, 2)
    grid(vis, "sunwood", face, np.stack([arclen(face, 0) / 3.0, arclen(face, 1) / 3.0], -1)); fix(vis, "sunwood", outward)
    under = np.array([bots_i, bots_o]).transpose(1, 0, 2)
    grid(vis, "sunwood_dk", under, np.stack([arclen(under, 0) / 3.0, arclen(under, 1) / 3.0], -1)); fix(vis, "sunwood_dk", [0, -1, 0])
    sweep(vis, "glow_gold", tops_o + (tops_o * [1, 0, 1]) / np.linalg.norm(tops_o * [1, 0, 1], axis=1, keepdims=True) * 0.03 - [0, 0.18, 0], circle(0.045, 4), tile=(3.0, 1.0))
    # under-beams every 30 deg from the core out (carved brackets)
    for a in np.arange(RAMP_AZ0 + 30, RAMP_END - 5, 30.0):
        if ramp_h(a) < 4.5: continue
        b0 = P(a, R_CORE, ramp_h(a) - T_TOP - 1.4); b1 = P(a, RAMP_R1 - 0.3, ramp_h(a) - T_TOP)
        sweep(vis, "sunwood", np.array([b0, (b0 + b1) / 2 + [0, 0.5, 0], b1]), rounded_rect(0.28, 0.36, 0.08, seg=1), tile=(2.0, 1.0), cap=True)
    # solid: a closed swept block (quads between consecutive sections + end caps)
    V = []; Fq = []
    for k in range(len(A)):
        V += [tops_i[k], tops_o[k], bots_o[k], bots_i[k]]
    V = np.array(V)
    for k in range(len(A) - 1):
        o = 4 * k
        for j in range(4):
            a_, b_ = o + j, o + (j + 1) % 4; c_, d_ = a_ + 4, b_ + 4
            Fq += [[a_, b_, d_], [a_, d_, c_]]
    Fq += [[0, 2, 1], [0, 3, 2]]; e = 4 * (len(A) - 1); Fq += [[e, e + 1, e + 2], [e, e + 2, e + 3]]
    cm.add(V, orient_closed(V, np.array(Fq)))
    # the outer railing, with gaps where the decks join and none at the very end (the Lookout floor takes over)
    gaps = [ramp_az(h) for _, h, _, _ in DECKS]
    segs = []; cur = []
    for a in np.arange(RAMP_AZ0 + 3.0, RAMP_END - 2.0, 2.5):
        if any(abs(a - g) < 7.0 for g in gaps):
            if len(cur) > 1: segs.append(cur)
            cur = []; continue
        cur.append(P(a, RAMP_R1 - 0.12, ramp_h(a)))
    if len(cur) > 1: segs.append(cur)
    for sg in segs: railing(vis, sg, every=2.6)
    # lanterns hanging from the underside of each turn above (warm light down the stair) + a few on posts
    for a in np.arange(RAMP_AZ0 + 400, RAMP_END, 45.0):
        lantern(vis, P(a, RAMP_R1 - 0.9, ramp_h(a) - T_TOP - 1.4), 0.9, 0.9)

# ------------------------------------------------------------------ DECKS
def deck(name, h, a0, a1):
    a1u = a1 if a1 > a0 else a1 + 360
    poly = sector(DECK_R0, DECK_R1, a0, a1u, 64)
    prism_geo(vis, poly, F0 + h, DECK_T, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0, side_tile=2.0, uv_rot=math.radians((a0 + a1u) / 2))
    prism(cm, poly, F0 + h, DECK_T)
    # gold glow along the outer fascia
    arc = np.array([P(a, DECK_R1 + 0.03, h - 0.3) for a in np.linspace(a0, a1u, 60)])
    sweep(vis, "glow_gold", arc, circle(0.05, 4), tile=(3.0, 1.0))
    # railings: outer arc, both radial ends, the inner edge except the join to the ramp
    railing(vis, [P(a, DECK_R1 - 0.15, h) for a in np.linspace(a0, a1u, 50)])
    for a in (a0, a1u):
        nn = 0.15 if a == a0 else -0.15
        railing(vis, [P(a + math.degrees(nn / r), r, h) for r in np.linspace(DECK_R0 + 0.2, DECK_R1 - 0.15, 8)])
    join = ramp_az(h) % 360
    if join < a0: join += 360
    gap = math.degrees(1.25 / DECK_R0)
    railing(vis, [P(a, DECK_R0 + 0.15, h) for a in np.linspace(a0 + 0.5, join - gap, 14)])
    railing(vis, [P(a, DECK_R0 + 0.15, h) for a in np.linspace(join + gap, a1u - 0.5, 14)])
    # a little landing tongue where the deck meets the ramp (fills the step between the two)
    # stilts down to the floor (outer edge) + braces; banners on the fascia; lanterns on the rail posts
    for a in np.linspace(a0 + 4, a1u - 4, 4):
        for r_ in (DECK_R1 - 1.0, DECK_R0 + 2.2):
            if r_ < 12 and h > 15: continue            # (inner stilts only under the low deck)
            base = P(a, r_, 0.0)
            post(vis, base, h - DECK_T + 0.02, 0.55, "sunwood")
            sweep(vis, "glow_gold", np.array([base + [0, 0.6, 0], base + [0, h - 1.0, 0]]) + (base * [1, 0, 1]) / np.linalg.norm(base * [1, 0, 1]) * 0.3, circle(0.03, 4), tile=(3.0, 1.0))
    for a in np.linspace(a0 + 12, a1u - 12, 3):
        c = P(a, DECK_R1 + 0.25, h - DECK_T); nn = c * [1, 0, 1]; nn /= np.linalg.norm(nn)
        banner(vis, c, nn, 1.8, 4.6)
    for a in np.linspace(a0 + 3, a1u - 3, 6):
        lantern(vis, P(a, DECK_R1 - 0.15, h + RAIL_H + 0.45), 0.8)

# ------------------------------------------------------------------ COTTAGES
def hip(g, mat, c, ax_t, ax_n, w0, d0, w1, d1, y0, y1, flare=0.0):
    """a hip roof: eave rectangle (w0 x d0, half sizes) at y0 -> top rectangle (w1 x d1) at y1; corners of the eave lifted by flare"""
    c = np.asarray(c, float)
    def rect(w, d, y, fl):
        return [c + ax_t * sx * w + ax_n * sz * d + [0, y + fl, 0] for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    E = rect(w0, d0, y0, flare); Tp = rect(w1, d1, y1, 0.0)
    for k in range(4):
        a, b = E[k], E[(k + 1) % 4]; cc, dd = Tp[(k + 1) % 4], Tp[k]
        mid_e = (a + b) / 2; mid_t = (cc + dd) / 2
        # 3 x 3 grid so the flared corners bend smoothly
        rows = []
        for f in np.linspace(0, 1, 4):
            lo = [a, (a + b) / 2 - [0, flare * 0.8, 0], b]; hi = [dd, (dd + cc) / 2, cc]
            rows.append([lo[i] * (1 - f) + hi[i] * f for i in range(3)])
        Pq = np.array(rows)
        UV = np.stack([np.einsum("ijk,k->ij", Pq - a, (b - a) / np.linalg.norm(b - a)) / 3.0, arclen(Pq, 0) / 3.0], -1)
        grid(g, mat, Pq, UV)
        out = (mid_e - c) * [1, 0, 1]; out = out / (np.linalg.norm(out) + 1e-9) + [0, 1.2, 0]
        fix(g, mat, out)
    return E, Tp

def cottage(g, c, face, W=7.2, Dp=5.6, Hw=5.0, look=0):
    """a two-storey cottage standing at c (floor point), its door facing the horizontal unit vector `face`"""
    c = np.asarray(c, float); n = np.asarray(face, float); n = n / np.linalg.norm(n); t = np.cross([0, 1, 0], n); t /= np.linalg.norm(t)
    up = np.array([0, 1.0, 0]); hw, hd = W / 2, Dp / 2
    box_geo(g, "sunwood_dk", c + up * 0.18, [t, up, n], [hw + 0.2, 0.18, hd + 0.2], tile=2.0)              # plinth
    # walls (siding), u along the wall, v up
    corners = [c - t * hw - n * hd, c + t * hw - n * hd, c + t * hw + n * hd, c - t * hw + n * hd]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]; L_ = np.linalg.norm(b - a)
        Pw = np.array([[a + up * y, b + up * y] for y in (0.36, Hw)])
        UV = np.array([[[0, 0.36 / 3.0], [L_ / 3.0, 0.36 / 3.0]], [[0, Hw / 3.0], [L_ / 3.0, Hw / 3.0]]])
        grid(g, "siding", Pw, UV); fix(g, "siding", ((a + b) / 2 - c) * [1, 0, 1])
    for k in range(4): post(g, corners[k] + (corners[k] - c) * [1, 0, 1] / np.linalg.norm((corners[k] - c) * [1, 0, 1]) * 0.05, Hw + 0.15, 0.34, "sunwood", col=False)
    # belt beam between the storeys + windows + the door
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]; mid = (a + b) / 2; tt = (b - a) / np.linalg.norm(b - a); nn = np.cross(tt, up)
        if np.dot(nn, mid - c) < 0: nn = -nn
        L_ = np.linalg.norm(b - a)
        box_geo(g, "sunwood", mid + up * 2.55 + nn * 0.06, [tt, up, nn], [L_ / 2 + 0.05, 0.11, 0.08], tile=2.0)
        front = np.dot(nn, n) > 0.9
        nw = 2 if L_ > 6 else 1
        xs = [(-L_ / 4, L_ / 4) if nw == 2 else (0.0,)][0]
        for x in xs: win(g, mid + tt * x + up * 3.75, nn, tt, 1.1, 1.3)
        if front:
            # the door (planks + a little round glow window) and two lower windows
            box_geo(g, "sunwood_dk", mid + up * 1.4 + nn * 0.05, [tt, up, nn], [0.7, 1.05, 0.05], tile=1.2)
            win(g, mid + up * 2.0 + nn * 0.06, nn, tt, 0.42, 0.42, frame=False)
            box_geo(g, "sunwood", mid + up * 2.55 + nn * 0.1, [tt, up, nn], [0.95, 0.12, 0.1], tile=1.0)
            for x in (-L_ / 3, L_ / 3): win(g, mid + tt * x + up * 1.45, nn, tt, 1.0, 1.1)
            lantern(g, mid + tt * 1.25 + nn * 0.45 + up * 2.3, 0.7)
        else:
            for x in ((-L_ / 4, L_ / 4) if nw == 2 else (0.0,)): win(g, mid + tt * x + up * 1.45, nn, tt, 0.9, 1.0)
    # roof tier 1 (flared hip), soffit, gold eave line; clerestory; roof tier 2; finial
    ov = 1.15
    E, Tp = hip(g, "shingle", c, t, n, hw + ov, hd + ov, hw * 0.52, hd * 0.52, Hw + 0.05, Hw + 2.1, flare=0.45)
    sof = np.array(E) - [0, 0.02, 0]
    g.add("sunwood_dk", sof, np.tile([0, -1.0, 0], (4, 1)), sof[:, [0, 2]] / 3.0, np.array([[0, 2, 1], [0, 3, 2]])); fix(g, "sunwood_dk", [0, -1, 0])
    eave = np.array(E + [E[0]]) - [0, 0.12, 0]
    sweep(g, "sunwood", eave, rounded_rect(0.18, 0.22, 0.05, seg=1), tile=(2.0, 1.0))
    sweep(g, "glow_gold", eave - [0, 0.16, 0], circle(0.04, 4), tile=(3.0, 1.0))
    cw, cd = hw * 0.52, hd * 0.52
    box_geo(g, "siding", c + up * (Hw + 2.1 + 0.6), [t, up, n], [cw, 0.6, cd], tile=3.0)
    for sg in (-1, 1): win(g, c + up * (Hw + 2.7) + n * cd * sg, n * sg, t * sg, cw * 1.2, 0.55, frame=False)
    E2, T2 = hip(g, "shingle", c, t, n, cw + 0.75, cd + 0.75, 0.25, 0.08, Hw + 3.3, Hw + 4.9, flare=0.3)
    e2 = np.array(E2 + [E2[0]]) - [0, 0.1, 0]
    sweep(g, "sunwood", e2, rounded_rect(0.14, 0.18, 0.04, seg=1), tile=(2.0, 1.0)); sweep(g, "glow_gold", e2 - [0, 0.12, 0], circle(0.035, 4), tile=(3.0, 1.0))
    s2 = np.array(E2) - [0, 0.02, 0]; g.add("sunwood_dk", s2, np.tile([0, -1.0, 0], (4, 1)), s2[:, [0, 2]] / 3.0, np.array([[0, 2, 1], [0, 3, 2]])); fix(g, "sunwood_dk", [0, -1, 0])
    tip = c + up * (Hw + 4.9)
    sweep(g, "glow_gold", np.array([tip, tip + up * 0.5, tip + up * 1.1]), [(0.12 * math.cos(a), 0.12 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)], tile=(1.0, 1.0), cap=True)
    for k in range(4): lantern(g, E[k] - [0, 0.9, 0] + (c - E[k]) * [1, 0, 1] * 0.06, 0.75, 0.55)
    # solid: walls block + roof 1 frustum + clerestory + roof 2 frustum (all closed)
    box_solid(cm, c + up * (Hw / 2), [t, up, n], [hw + 0.17, Hw / 2, hd + 0.17])
    for (w0, d0, y0, w1, d1, y1) in ((hw + ov, hd + ov, Hw + 0.05, cw, cd, Hw + 2.1), (cw + 0.75, cd + 0.75, Hw + 3.3, 0.25, 0.08, Hw + 4.9)):
        Vf = np.array([c + t * sx * w + n * sz * d + up * y for (w, d, y) in ((w0, d0, y0), (w1, d1, y1)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        Ff = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6]] + [[(k + 1) % 4, k, 4 + k] for k in range(4)] + [[(k + 1) % 4, 4 + k, 4 + (k + 1) % 4] for k in range(4)])
        cm.add(Vf, orient_closed(Vf, Ff))
    box_solid(cm, c + up * (Hw + 2.7), [t, up, n], [cw, 0.62, cd])

def houses():
    spots = []
    for name, h, a0, a1 in DECKS:
        a1u = a1 if a1 > a0 else a1 + 360; mid = (a0 + a1u) / 2
        for da in (-27.0, 27.0): spots.append((mid + da, 16.8 if name != "d3" else 17.6, h))
    spots += [(165.0, 17.5, 0.0), (222.0, 17.5, 0.0), (268.0, 17.5, 0.0)]
    for az, r, h in spots:
        c = P(az, r, h); nn = c * [1, 0, 1]; nn /= np.linalg.norm(nn)
        cottage(hv, c, nn)
    return spots

# ------------------------------------------------------------------ THE LOOKOUT (+45 m) and its pavilion, the sign
def lookout():
    h = LOOK_H
    well = sector(RAMP_R0 - 0.4, RAMP_R1 + 0.25, 24.0, RAMP_AZ0 + 0.5, 30)          # the stairwell the ramp comes up through
    floor = disc(0, 0, LOOK_R, 128).difference(disc(0, 0, R_CORE - 0.3, 64)).difference(well)
    prism_geo(vis, floor, F0 + h, 0.6, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0)
    prism(cm, floor, F0 + h, 0.6)
    ring = np.array([P(a, LOOK_R + 0.03, h - 0.3) for a in np.linspace(0, 360, 97)]); sweep(vis, "glow_gold", ring, circle(0.05, 4), tile=(3, 1))
    # outer railing with an opening at the sky bridge
    ba = math.degrees(1.9 / LOOK_R)
    railing(vis, [P(a, LOOK_R - 0.15, h) for a in np.linspace(BRIDGE_AZ + ba, BRIDGE_AZ + 360 - ba, 120)])
    # stairwell railings: along its outer edge and its back end (the ramp arrives at az 110 onto the floor)
    railing(vis, [P(a, RAMP_R1 + 0.35, h) for a in np.linspace(26.0, RAMP_AZ0 - 2.0, 18)])
    railing(vis, [P(25.0, r, h) for r in np.linspace(RAMP_R0, RAMP_R1 + 0.35, 4)])
    # pavilion: 10 posts, a two-tier pagoda roof meeting the core's top, the sign on the front
    for a in np.arange(BRIDGE_AZ + 18, BRIDGE_AZ + 360 - 17, 36.0):
        post(vis, P(a, LOOK_R - 1.3, h), 6.6, 0.42, "sunwood")
        sweep(vis, "glow_gold", np.array([P(a, LOOK_R - 1.05, h + 0.4), P(a, LOOK_R - 1.05, h + 6.2)]), circle(0.04, 4), tile=(3, 1))
    c0 = P(0, 0, 0) * [1, 0, 1]; tx, nz = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    # a two-tier PAGODA roof (surfaces of revolution with upturned eaves), a lantern drum between the tiers, a gold finial
    def rev(mat, prof, n=97, outw=True):
        Pr = np.array([[P(a, r, hh) for a in np.linspace(0, 360, n)] for r, hh in prof])
        UV = np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * prof[0][0] / 3.0, n)[None, :], Pr.shape[:2]), np.broadcast_to(arclen(Pr, 0)[:, :1] / 3.0, Pr.shape[:2])], -1)
        grid(vis, mat, Pr, UV); fix(vis, mat, (lambda V: V * [1, 0, 1] + [0, 6.0, 0]) if outw else [0, -1, 0])
        return Pr
    T1 = [(LOOK_R + 2.8, h + 6.75), (LOOK_R + 2.2, h + 6.55), (LOOK_R + 1.0, h + 6.85), (LOOK_R - 2.5, h + 8.7), (11.6, h + 10.6), (9.6, h + 11.8)]
    T2 = [(12.4, h + 13.7), (11.9, h + 13.5), (10.9, h + 13.75), (7.5, h + 15.9), (4.0, h + 18.3), (1.2, h + 20.0), (0.25, h + 20.4)]
    rev("shingle", T1); rev("shingle", T2)
    rev("sunwood_dk", [(LOOK_R + 2.8, h + 6.72), (LOOK_R - 1.4, h + 6.4), (9.0, h + 6.4)], outw=False)
    rev("sunwood_dk", [(12.4, h + 13.66), (9.0, h + 13.1)], outw=False)
    drum = np.array([[P(a, 9.1, hh) for a in np.linspace(0, 360, 97)] for hh in (h + 11.6, h + 13.4)])
    grid(vis, "siding", drum, np.stack([np.broadcast_to(np.linspace(0, 2 * math.pi * 9.1 / 3.0, 97)[None, :], drum.shape[:2]), np.broadcast_to(np.array([[0.0], [0.6]]), drum.shape[:2])], -1))
    fix(vis, "siding", outward)
    for a in np.arange(0, 360, 22.5):
        c3 = P(a, 9.1, h + 12.5); nn = c3 * [1, 0, 1]; nn /= np.linalg.norm(nn); win(vis, c3, nn, np.cross([0, 1, 0], nn), 1.6, 0.9, frame=False)
    for prof, hh in ((T1, 0.0), (T2, 0.0)):
        eave = np.array([P(a, prof[0][0] + 0.05, prof[0][1] - 0.05) for a in np.linspace(0, 360, 97)])
        sweep(vis, "sunwood", eave, rounded_rect(0.22, 0.28, 0.06, seg=1), tile=(2, 1)); sweep(vis, "glow_gold", eave - [0, 0.22, 0], circle(0.05, 4), tile=(3, 1))
    # upturned corner hooks (8 round the eave) with little bells of light
    for a in np.arange(BRIDGE_AZ + 22.5, BRIDGE_AZ + 382.5, 45.0):
        b0 = P(a, LOOK_R + 2.4, h + 6.7); b1 = P(a, LOOK_R + 3.6, h + 7.6)
        sweep(vis, "sunwood", np.array([b0, (b0 + b1) / 2 + [0, -0.1, 0], b1]), rounded_rect(0.26, 0.26, 0.08, seg=1), tile=(1, 1), cap=True)
        lantern(vis, b1 - [0, 0.9, 0], 0.7, 0.45)
    beam = np.array([P(a, LOOK_R - 1.3, h + 6.3) for a in np.linspace(0, 360, 97)]); sweep(vis, "sunwood", beam, rounded_rect(0.36, 0.4, 0.08, seg=1), tile=(2, 1))
    sweep(vis, "glow_gold", np.array([P(0, 0, h + 20.2), P(0, 0, h + 21.4), P(0, 0, h + 23.2)]), [(0.24 * math.cos(a), 0.24 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], tile=(1, 1), cap=True)
    for a in np.arange(0, 360, 30.0): lantern(vis, P(a, LOOK_R + 1.7, h + 5.4), 0.9, 0.6)
    # brackets under the Lookout floor (curved beams from the core out to the rim)
    for a in np.arange(BRIDGE_AZ + 15, BRIDGE_AZ + 360, 30.0):
        b0 = P(a, R_CORE + 0.1, h - 7.0); b1 = P(a, LOOK_R - 0.8, h - 0.62)
        sweep(vis, "sunwood", np.array([b0, P(a, 8.5, h - 2.6), P(a, 12.5, h - 1.1), b1]), rounded_rect(0.34, 0.42, 0.1, seg=1), tile=(2, 1), cap=True)
    # roof solids: tier 1 ring block, the drum, tier 2 cone (closed)
    def cone_ring(r_lo, y_lo, r_hi, y_hi, r_in, m=48):
        lo = [P(a, r_lo, y_lo) for a in np.linspace(0, 360, m, endpoint=False)]; hi = [P(a, r_hi, y_hi) for a in np.linspace(0, 360, m, endpoint=False)]
        inn = [P(a, r_in, y_lo) for a in np.linspace(0, 360, m, endpoint=False)]
        Vr = np.array(lo + hi + inn); Fr = []
        for k in range(m):
            k1 = (k + 1) % m
            Fr += [[k, k1, m + k1], [k, m + k1, m + k], [m + k, m + k1, 2 * m + k1], [m + k, 2 * m + k1, 2 * m + k], [2 * m + k, 2 * m + k1, k1], [2 * m + k, k1, k]]
        cm.add(Vr, orient_closed(Vr, np.array(Fr)))
    cone_ring(LOOK_R + 2.8, h + 6.4, 9.6, h + 11.8, 9.0)
    cone_ring(12.4, h + 13.1, 0.3, h + 20.4, 0.2)
    prism(cm, disc(0, 0, 9.1, 48), F0 + h + 13.2, 1.7)
    # banners on the pavilion beam
    for a in (BRIDGE_AZ + 60, 150, 210, 270, 330):
        cc = P(a, LOOK_R + 0.2, h + 6.0); nn = cc * [1, 0, 1]; nn /= np.linalg.norm(nn); banner(vis, cc, nn, 1.6, 3.6)
    # the NightGlyders sign board on the front (az 90 = +z), standing on the lower roof in front of the lantern drum
    sc = P(90.0, 14.2, h + 13.0); tx = np.array([1.0, 0, 0]); nz = np.array([0, 0, 1.0]); up = np.array([0, 1.0, 0])
    box_geo(vis, "sunwood_dk", sc + up * -0.55 - nz * 0.18, [tx, up, nz], [7.6, 1.45, 0.12], tile=2.0)
    frame = [sc + tx * x + up * y - nz * 0.02 for x, y in ((-7.7, -2.05), (7.7, -2.05), (7.7, 0.95), (-7.7, 0.95), (-7.7, -2.05))]
    sweep(vis, "sunwood", np.array(frame), rounded_rect(0.26, 0.26, 0.06, seg=1), tile=(2, 1))
    sweep(vis, "glow_violet", np.array(frame) + nz * 0.16, circle(0.06, 4), tile=(3, 1))
    for x in (-5.5, 5.5):
        b = sc + tx * x - up * 2.0 - nz * 0.4; post(vis, b - up * 2.6, 2.7, 0.3, "sunwood", col=False)
    box_solid(cm, sc + up * -0.55 - nz * 0.18, [tx, up, nz], [7.8, 1.6, 0.25])
    return dict(sign=[float(sc[0]), float(sc[1] + 0.55), float(sc[2] + 0.02)], sign_s=2.15)

# ------------------------------------------------------------------ SKY BRIDGE + GLYDE POINT
def skybridge():
    h = LOOK_H; A_ = P(BRIDGE_AZ, LOOK_R - 0.3, h); B_ = P(BRIDGE_AZ, GP_R - GP_RAD + 0.3, h)
    d = B_ - A_; L = np.linalg.norm(d); t = d / L; side = np.cross([0, 1, 0], t); side /= np.linalg.norm(side)
    hw = 1.7; n = int(L / 0.42); pitch = L / n
    for i in range(n):
        cc = A_ + t * (pitch * (i + 0.5)) - [0, 0.07, 0]
        box_geo(vis, "sunplank", cc + side * rng.uniform(-0.04, 0.04), [t, np.array([0, 1.0, 0]), side], [pitch / 2 - 0.03, 0.07, hw + rng.uniform(-0.05, 0.06)], tile=2.0)
    for sg in (-1, 1):
        path = np.array([A_ + side * sg * (hw - 0.15) - [0, 0.3, 0], B_ + side * sg * (hw - 0.15) - [0, 0.3, 0]])
        sweep(vis, "sunwood_dk", path, rounded_rect(0.3, 0.36, 0.08, seg=1), tile=(4.0, 1.0), cap=True)
        sweep(vis, "glow_gold", path + side * sg * 0.2, circle(0.04, 4), tile=(3, 1))
        railing(vis, [A_ + t * 0.6 + side * sg * (hw - 0.05), B_ - t * 0.6 + side * sg * (hw - 0.05)], every=3.0)
    prism(cm, Polygon([(p[0], p[2]) for p in (A_ - side * hw, B_ - side * hw, B_ + side * hw, A_ + side * hw)]), A_[1], 0.4)
    # hanging ropes from the bridge up to the canopy above (decor) + lanterns along it
    for f in np.linspace(0.1, 0.9, 5):
        q = A_ + d * f
        for sg in (-1, 1): lantern(vis, q + side * sg * (hw - 0.05) + [0, RAIL_H + 0.45, 0], 0.7)
    # the Glyde Point: a round balcony beyond the rim, rail open on the outside (jump and glyde!)
    c = P(BRIDGE_AZ, GP_R, h); cpoly = disc(c[0], c[2], GP_RAD, 64)
    prism_geo(vis, cpoly, F0 + h, 0.7, top="sunplank", side="sunwood", bottom="sunwood_dk", tile=4.0)
    prism(cm, cpoly, F0 + h, 0.7)
    rim = np.array([c + [GP_RAD * math.cos(a) + 0.03 * math.cos(a), -0.35, GP_RAD * math.sin(a) + 0.03 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 65)])
    sweep(vis, "glow_gold", rim, circle(0.05, 4), tile=(3, 1))
    inwards = (BRIDGE_AZ + 180) % 360
    def rail_arc(a0, a1):
        railing(vis, [c + [(GP_RAD - 0.15) * math.cos(math.radians(a)), 0, (GP_RAD - 0.15) * math.sin(math.radians(a))] for a in np.linspace(a0, a1, 24)])
    gap_in = math.degrees(1.9 / GP_RAD); gap_out = 26.0
    rail_arc(inwards + gap_in, inwards + 180 - gap_out); rail_arc(inwards + 180 + gap_out, inwards + 360 - gap_in)
    # a tall carved post with the GLYDE POINT lantern cluster, a bracket down to the crown's rim
    post(vis, c + polar(inwards, 2.5) * [1, 0, 1], 5.0, 0.5, "sunwood")
    for a in (0, 120, 240): lantern(vis, c + polar(inwards, 2.5) * [1, 0, 1] + polar(a, 0.7) * [1, 0, 1] + [0, 4.3, 0], 1.0, 0.4)
    for a in (BRIDGE_AZ - 20, BRIDGE_AZ + 20):
        top = c + polar(a - BRIDGE_AZ + inwards, GP_RAD - 1.0) * [1, 0, 1] - [0, 0.7, 0]
        bot = P(BRIDGE_AZ + (a - BRIDGE_AZ) * 0.4, GP_R - 9.0, h - 16.0)
        sweep(vis, "sunwood_dk", np.array([top, (top + bot) / 2 + polar(BRIDGE_AZ, 2.5) * [1, 0, 1], bot]), rounded_rect(0.6, 0.7, 0.15, seg=1), tile=(3, 1), cap=True)
    for a in np.linspace(BRIDGE_AZ - 60, BRIDGE_AZ + 60, 3):
        cc = c + polar(a, GP_RAD + 0.15) * [1, 0, 1] - [0, 0.7, 0]; nn = polar(a, 1.0) * [1, 0, 1]; banner(vis, cc, nn, 1.4, 3.4)
    return dict(glyde_point=[float(v) for v in c])

# ------------------------------------------------------------------ the ground round the tower: a plank terrace ring + benches + lanterns on posts
def ground():
    ter = disc(0, 0, 24.5, 128).difference(disc(0, 0, R_CORE - 0.3, 64))
    flat_poly(vis, "sunplank", ter, F0 + 0.03, 4.0)
    ring = np.array([P(a, 24.55, 0.0) for a in np.linspace(0, 360, 129)])
    sweep(vis, "sunwood", ring, rounded_rect(0.4, 0.14, 0.04, seg=1), tile=(2, 1))
    sweep(vis, "glow_gold", ring + [0, 0.08, 0], circle(0.035, 4), tile=(3, 1))
    for a in np.arange(5.0, 360.0, 22.5):
        if abs(((a - DOOR_AZ + 180) % 360) - 180) < 14 or abs(((a - 29.5 + 180) % 360) - 180) < 8: continue
        b = P(a, 26.5, 0.0)
        post(vis, b, 3.2, 0.3, "sunwood"); lantern(vis, b + [0, 3.65, 0], 1.0)
        box_solid(cm, b + [0, 3.6, 0], [np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])], [0.3, 0.3, 0.3])

# ------------------------------------------------------------------ the golden-hour sky dome (inside-out sphere, equirectangular)
def sky():
    g = Geo(); nlat, nlon = 24, 64
    lat = np.linspace(-math.pi / 2, math.pi / 2, nlat + 1); lon = np.linspace(0, 2 * math.pi, nlon + 1)
    Pq = np.array([[[math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)] for lo in lon] for la in lat])
    UV = np.stack(np.broadcast_arrays(lon[None, :] / (2 * math.pi), (lat[:, None] + math.pi / 2) / math.pi), -1)
    grid(g, "sky_gold", Pq, UV); fix(g, "sky_gold", lambda V: -V)
    g.parts["sky_gold"]["N"][-1] = -g.parts["sky_gold"]["V"][-1]
    write_visual("own_sky_gold", g)

def lift_door():
    """the lift door in the core (its own model: it rises into the wall when the pod is here). Local frame: +z = out through
    the doorway, y = 0 at the floor; it sits in the middle of the wall (r 4.42)"""
    g = Geo(); c2 = ColMesh(); t = np.array([1.0, 0, 0]); up = np.array([0, 1.0, 0]); n = np.array([0, 0, 1.0]); r = (R_IN + R_CORE) / 2
    w = DOOR_HW + 0.12
    for k in range(7):
        x = -w + (k + 0.5) * (2 * w / 7)
        box_geo(g, "sunwood", np.array([x, DOOR_H / 2, r]), [t, up, n], [w / 7 - 0.025, DOOR_H / 2, 0.14], tile=1.2)
    for yy in (0.6, DOOR_H - 0.7): box_geo(g, "sunwood_dk", np.array([0, yy, r]), [t, up, n], [w, 0.12, 0.19], tile=1.0)
    for sg in (-1, 1):
        cc = np.array([sg * 0.75, 2.6, r + 0.2]); ring = np.array([cc + [0.38 * math.cos(a), 0.38 * math.sin(a), 0] for a in np.linspace(0, 2 * math.pi, 17)])
        sweep(g, "sunwood_dk", ring, circle(0.06, 4), tile=(1, 1))
        win(g, cc - [0, 0, 0.03], n, t, 0.55, 0.55, frame=False)
    sweep(g, "glow_gold", np.array([[-w + 0.1, 1.4, r + 0.21], [w - 0.1, 1.4, r + 0.21]]), circle(0.04, 4), tile=(3, 1), cap=True)
    box_solid(c2, np.array([0, DOOR_H / 2, r]), [t, up, n], [w, DOOR_H / 2, 0.2])
    write_visual("own_th_door", g); V, F = c2.arrays(); write_col("own_th_door", V, F)

if __name__ == "__main__":
    lift_door()
    core(); ramp()
    for d in DECKS: deck(*d)
    spots = houses()
    meta = lookout(); meta.update(skybridge()); ground()
    V, F = cm.arrays()
    print("open edges", closed_edges(V, F))
    nc = write_col("own_treehouse", V, F)
    write_visual("own_treehouse", vis); write_visual("own_th_houses", hv)
    sky()
    meta.update(dict(houses=spots, ramp=[RAMP_AZ0, RAMP_RISE, RAMP_R0, RAMP_R1], decks=DECKS, look=[LOOK_H, LOOK_R], door=[DOOR_AZ, DOOR_HW, DOOR_H], bridge_az=BRIDGE_AZ, gp=[GP_R, GP_RAD]))
    save_meta("own_treehouse", meta)
    print("own_treehouse visual %d tris, houses %d tris, solid %d" % (vis.count(), hv.count(), nc))
