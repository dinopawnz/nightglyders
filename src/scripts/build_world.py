"""the hill (mesa) the tree stands on, the Great Root ramp, the glowworm cave inside (Roost Rush arena), the night sky + moon"""
from veg import *

reset()
rng = np.random.default_rng(77)
PY = L["PLAZA_Y"]                  # 48: the plaza above world ground (tree-local y 0)
GROUND = -PY                       # world ground in tree-local y
C = L["CAVE"]
TOP_R, BASE_R = 80.0, 132.0
M_ROCK = mat("ng_rock", "ng_rock_c.jpg", "ng_rock_n.jpg", "ng_rock_e.jpg", rough=0.95, nstrength=1.3)
M_MOSS = mat("ng_moss", "ng_moss_c.jpg", "ng_moss_n.jpg", "ng_moss_e.jpg", rough=0.95)
M_BARK = mat("ng_bark", "ng_bark_c.jpg", "ng_bark_n.jpg", "ng_bark_e.jpg", rough=0.9, nstrength=1.4)
M_GLOWW = mat("ng_glowworm", color=(0.02, 0.05, 0.06), emis="ng_glow_cyan.jpg", emis_strength=1.0, double=True)
M_BULB = mat("ng_bulb", color=(0.2, 0.4, 0.5), emis_color=(0.3, 0.95, 1.0), emis_strength=0.9, rough=0.3)
M_WATER = mat("ng_water", color=(0.01, 0.04, 0.08), normal="ng_water_n.jpg", emis="ng_water_e.jpg", rough=0.05, metal=0.0, emis_strength=1.0)
M_CRYS = mat("ng_crystal", color=(0.25, 0.15, 0.5), emis_color=(0.45, 0.25, 1.0), emis_strength=0.8, rough=0.15)
M_CRYS2 = mat("ng_crystal_c", color=(0.1, 0.35, 0.45), emis_color=(0.2, 0.85, 1.0), emis_strength=0.8, rough=0.15)
M_COL = mat("ng_col", color=(1, 0, 1))
PH = rng.uniform(0, 2 * np.pi, 12)


def hill_h(r, th):
    """tree-local height of the hill's surface"""
    r = np.asarray(r, dtype=float); th = np.asarray(th, dtype=float)
    edge = TOP_R + 7 * np.sin(3 * th + PH[0]) + 4 * np.sin(7 * th + PH[1]) + 2 * np.sin(13 * th + PH[2])
    u = np.clip((r - edge) / (BASE_R + 4 * np.sin(5 * th + PH[11]) - edge), 0, 1)
    # a steep rocky crown, then long buttressed slopes (no stacked plates)
    cliff = np.where(u < 0.18, (u / 0.18) ** 1.3 * 0.42, 0.42 + 0.58 * ((u - 0.18) / 0.82) ** 0.85)
    h = -PY * cliff
    h += (0.35 * np.sin(r * 0.11 + 2 * th + PH[3]) + 0.25 * np.sin(r * 0.23 - 3 * th + PH[4])) * (u == 0)   # gentle plaza swell
    h += (3.6 * np.sin(5 * th + r * 0.1 + PH[5]) + 2.2 * np.sin(11 * th - r * 0.07 + PH[6]) + 1.2 * np.sin(23 * th + r * 0.2)) * np.sin(np.pi * u) * (u > 0)
    return np.where(r < 14.5, -0.6, h)


MOUTH_HW, MOUTH_H = 6.5, 9.0
TUN = None


# ================================================================ THE HILL (exterior surface) with the cave mouth cut in
def hill():
    rs = np.concatenate([np.linspace(13.5, TOP_R - 10, 16), np.linspace(TOP_R - 9, BASE_R + 6, 46)])
    ths = np.linspace(0, 2 * np.pi, 193)
    TH, RR = np.meshgrid(ths, rs)
    Y = hill_h(RR, TH)
    Y[-1] = GROUND - 0.6
    P = np.stack([RR * np.sin(TH), Y, RR * np.cos(TH)], -1)
    # roughen the cliff faces outward/inward (rock bulges)
    u = np.clip((RR - TOP_R + 6) / (BASE_R - TOP_R), 0, 1)
    bul = (3.2 * np.sin(9 * TH + Y * 0.21 + PH[7]) + 1.8 * np.sin(17 * TH - Y * 0.33 + PH[8]) + 0.9 * np.sin(31 * TH + Y * 0.5)) * np.sin(np.pi * np.clip(u, 0, 1))
    P[..., 0] += bul * np.sin(TH); P[..., 2] += bul * np.cos(TH)
    nv, nu = P.shape[0] - 1, P.shape[1] - 1
    mb = MB()
    edge = TOP_R + 7 * np.sin(3 * TH + PH[0]) + 4 * np.sin(7 * TH + PH[1]) + 2 * np.sin(13 * TH + PH[2])
    UV = np.stack([TH * np.maximum(RR, 30) / 9, (-Y + RR * 0.35) / 9], -1)
    W_ = nu + 1
    F, MI = [], []
    for j in range(nv):
        for i in range(nu):
            cth = (ths[i] + ths[i + 1]) / 2; cr = (rs[j] + rs[j + 1]) / 2; cy = (Y[j, i] + Y[j + 1, i]) / 2
            dth = (cth + np.pi) % (2 * np.pi) - np.pi
            if abs(dth * cr) < MOUTH_HW + 0.6 and cy < GROUND + MOUTH_H + 1.0 and cr > 100:
                continue
            F.append((j * W_ + i, (j + 1) * W_ + i, (j + 1) * W_ + i + 1, j * W_ + i + 1))
            MI.append(1 if cr < edge[j, i] - 1.5 else 0)
    mb.add(P.reshape(-1, 3), F, UV.reshape(-1, 2), 0)
    mb.mi = MI
    return mb.build("ng_hill", [M_ROCK, M_MOSS])


# ================================================================ THE GREAT ROOT: a giant root climbing the hillside from the
# ground (beside the cave mouth) up to the plaza - the walk up
def great_root():
    n = 120
    t = np.linspace(0, 1, n)
    th = np.radians(22 + 300 * t)
    y = GROUND + 0.2 + (PY + 0.2) * (t * 0.92 + 0.08 * t ** 2)
    rr_ = []
    for k in range(n):
        lo, hi = 14.0, BASE_R + 8
        for _ in range(40):                       # the radius where the hill is just under the path
            mid = (lo + hi) / 2
            if hill_h(mid, th[k]) > y[k] - 1.2:
                lo = mid
            else:
                hi = mid
        rr_.append(max(lo + 2.5, 62.0) if t[k] > 0.97 else lo + 2.5)
    rr_ = np.array(rr_)
    rr_ = np.convolve(np.pad(rr_, 6, mode="edge"), np.ones(13) / 13, mode="valid")
    path = np.stack([rr_ * np.sin(th), y, rr_ * np.cos(th)], -1)
    mb = MB()
    WR = 3.4
    tube(mb, path - np.array([0, WR * 0.6, 0]), lambda u: WR * (1.25 - 0.3 * u), sides=16, uv_scale=(3, 1 / 8), noise=0.1, flat_top=0.6,
         seed=5, up_frame=True, cap_start=True)
    # side rootlets gripping the cliff
    for k in range(26):
        i = int(rng.uniform(3, n - 3)); p = path[i] - np.array([0, WR * 0.8, 0])
        out = np.array([math.sin(th[i]), 0, math.cos(th[i])])
        e = p + out * rng.uniform(-6, 3) + np.array([0, -rng.uniform(5, 14), 0]) + np.cross(out, [0, 1, 0]) * rng.uniform(-6, 6)
        tube(mb, bezier(p, p + out * 2, e + np.array([0, 4, 0]), e, 10), lambda u: 1.3 * (1 - 0.8 * u), sides=8, uv_scale=(1, 1 / 5), noise=0.15, seed=k)
    return mb.build("ng_greatroot", [M_BARK]), path


# ================================================================ THE CAVE
CF, CC, CR = C["floor"], C["ceil"], C["r"]
ARENA_R0, ARENA_R1, TERR_R0, TERR_R1 = 9.0, 34.0, 37.0, 57.0
PETAL_R1 = 31.5            # the drop floor stops short of the rim: a 2.5 m moat ring with root stairs out of the lake
BASIN_Y, WATER_Y, TERR_Y = CF - 4.2, CF - 3.4, CF + 2.0


def cave_shell():
    """the dome: walls rising from the terrace to the ceiling, faces inward"""
    nphi, nth = 30, 160
    ths = np.linspace(0, 2 * np.pi, nth + 1)
    mb = MB()
    P = np.zeros((nphi + 1, nth + 1, 3))
    for j in range(nphi + 1):
        f = j / nphi
        for i, th in enumerate(ths):
            nz = 2.6 * math.sin(5 * th + f * 7 + PH[9]) + 1.8 * math.sin(11 * th - f * 9 + PH[10]) + 1.2 * math.sin(19 * th + f * 13)
            r = (CR + nz) * math.cos(f * math.pi / 2) ** 0.55 + 5.5 * (f > 0.97)
            y = (CF - 1) + (CC - CF + 1) * math.sin(f * math.pi / 2) ** 0.8 + 0.8 * nz * f
            P[j, i] = (r * math.sin(th), y, r * math.cos(th))
    for j in range(nphi):
        for i in range(nth):
            th = (ths[i] + ths[i + 1]) / 2
            dth = (th + np.pi) % (2 * np.pi) - np.pi
            cy = (P[j, i][1] + P[j + 1, i][1]) / 2
            if abs(dth) * CR < MOUTH_HW + 0.5 and cy < TERR_Y + MOUTH_H + 0.5:   # the tunnel comes in here
                continue
            q = [P[j, i], P[j, i + 1], P[j + 1, i + 1], P[j + 1, i]]
            mb.add(q, [(0, 1, 2, 3)], [(ths[i] * CR / 9, q[0][1] / 9), (ths[i + 1] * CR / 9, q[1][1] / 9), (ths[i + 1] * CR / 9, q[2][1] / 9), (ths[i] * CR / 9, q[3][1] / 9)], 0)
    return mb, P


def ring_surface(mb, r0, r1, y_of, mi, n_r=12, n_th=128, uvs=10.0, up=True):
    rs = np.linspace(r0, r1, n_r + 1); ths = np.linspace(0, 2 * np.pi, n_th + 1)
    TH, RR = np.meshgrid(ths, rs)
    Y = y_of(RR, TH)
    P = np.stack([RR * np.sin(TH), Y, RR * np.cos(TH)], -1).reshape(-1, 3)
    W = n_th + 1
    F = [(j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1) if up else (j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i)
         for j in range(n_r) for i in range(n_th)]
    mb.add(P, F, P[:, [0, 2]] / uvs, mi)


def cave_floor():
    mb = MB()
    # terrace (spectators) ring, with a gentle rise to the walls
    ring_surface(mb, TERR_R0, CR + 3, lambda r, t: TERR_Y + np.clip((r - TERR_R1) / 6, 0, 1) ** 2 * 3 + 0.15 * np.sin(5 * t + r * 0.3), 1)
    # the step down from the terrace to the arena's rim (a curved rock lip)
    ring_surface(mb, ARENA_R1, TERR_R0, lambda r, t: CF + (TERR_Y - CF) * np.clip((r - ARENA_R1) / (TERR_R0 - ARENA_R1), 0, 1) ** 0.5, 0, n_r=4)
    # the basin under the arena (the glowing lake floor)
    ring_surface(mb, ARENA_R0 - 2, ARENA_R1, lambda r, t: BASIN_Y - 0.6 * np.sin(np.pi * (r - ARENA_R0 + 2) / (ARENA_R1 - ARENA_R0 + 2)), 0, n_r=8)
    # the basin's outer wall (from the basin floor up to the arena rim, facing in)
    ths = np.linspace(0, 2 * np.pi, 129)
    for rad, flip in ((ARENA_R1, False), (ARENA_R0 - 2, True)):
        V = []
        for th in ths:
            V += [(rad * math.sin(th), BASIN_Y, rad * math.cos(th)), (rad * math.sin(th), CF, rad * math.cos(th))]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if not flip else (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(128)]
        mb.add(V, F, [(i // 2 * 0.3, (i % 2) * 0.5) for i in range(len(V))], 0)
    return mb


def heart_root():
    """the great root column round the elevator shaft: from the cave floor up into the ceiling, rootlets spreading over the ceiling"""
    mb = MB()
    for k in range(9):
        a = math.radians(42 + k * 34.5)               # a doorway gap at the front (angle 0) for the elevator
        pts = []
        for y in np.linspace(CF - 4.5, CC + 2, 40):
            tw = a + max(0, y - (CF + 9)) * 0.045
            r = 4.6 + 1.0 * math.sin(y * 0.2 + k) + 3.2 * max(0, (y - (CC - 8)) / 8) ** 2 + 2.6 * max(0, (CF + 3 - y) / 7.5) ** 2
            pts.append((r * math.sin(tw), y, r * math.cos(tw)))
        tube(mb, pts, lambda t: 1.3 + 0.5 * math.sin(t * 9 + k), sides=10, uv_scale=(1, 1 / 6), noise=0.15, seed=k)
    # ceiling roots spreading out from the column and dropping down the walls
    for k in range(22):
        a = rng.uniform(0, 2 * math.pi); a2 = a + rng.uniform(-0.6, 0.6); r_end = rng.uniform(30, CR - 4)
        y_end = CC - 4 - (r_end / CR) ** 3 * 25
        p0 = (6 * math.sin(a), CC - 3, 6 * math.cos(a))
        p3 = (r_end * math.sin(a2), y_end, r_end * math.cos(a2))
        Q = bezier(p0, (14 * math.sin(a), CC - 1.5, 14 * math.cos(a)), (r_end * 0.7 * math.sin(a2), CC - 2.5, r_end * 0.7 * math.cos(a2)), p3, 22)
        tube(mb, Q, lambda t: 1.4 * (1 - 0.75 * t), sides=8, uv_scale=(1, 1 / 6), noise=0.2, seed=50 + k)
    return mb


def tunnel(P_dome):
    """the winding glowworm tunnel from the cave (front) out to the cave mouth at the foot of the hill"""
    n = 40
    pts = []
    for k in range(n + 1):
        t = k / n
        r = CR - 6 + (BASE_R - 18 - (CR - 6)) * t
        a = 0.09 * math.sin(t * math.pi * 1.6)
        y = TERR_Y + (GROUND + 0.1 - TERR_Y) * t
        pts.append((r * math.sin(a), y, r * math.cos(a)))
    pts = np.array(pts)
    T, N_, B_ = frames(pts)
    mb = MB()
    sides = 20
    V, U = [], []
    for k, p in enumerate(pts):
        for s in range(sides + 1):
            ang = math.pi * s / sides                     # an arch: floor is flat (separate), walls + roof
            x = math.cos(ang) * MOUTH_HW * (1 + 0.08 * math.sin(k * 0.9 + s))
            yy = math.sin(ang) * MOUTH_H * (1 + 0.07 * math.sin(k * 1.3 + s * 2))
            side = np.cross(T[k], [0, 1, 0]); side /= np.linalg.norm(side)
            V.append(p + side * x + np.array([0, yy, 0])); U.append((s / sides * 3, k * 0.6))
    W = sides + 1
    F = [(k * W + s, k * W + s + 1, (k + 1) * W + s + 1, (k + 1) * W + s) for k in range(n) for s in range(sides)]
    mb.add(V, F, U, 0)
    # floor
    Vf, Uf = [], []
    for k, p in enumerate(pts):
        side = np.cross(T[k], [0, 1, 0]); side /= np.linalg.norm(side)
        Vf += [p - side * (MOUTH_HW + 0.2) + np.array([0, 0.05, 0]), p + side * (MOUTH_HW + 0.2) + np.array([0, 0.05, 0])]
        Uf += [(0, k * 0.6), (1.3, k * 0.6)]
    mb.add(Vf, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)], Uf, 1)
    return mb, pts


def stalactites(mb, n, mi):
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(14, CR - 8)
        f = math.acos(min(1, (r / CR) ** (1 / 0.55))) / (math.pi / 2)
        ytop = (CF - 1) + (CC - CF + 1) * math.sin(f * math.pi / 2) ** 0.8 + 1.5
        L_ = rng.uniform(3, 11) * (1.3 if r > 40 else 1)
        c = np.array([r * math.sin(a), ytop, r * math.cos(a)])
        P = [c - np.array([0, L_ * t, 0]) + np.array([0.3 * math.sin(t * 5 + k), 0, 0.3 * math.cos(t * 4 + k)]) for t in np.linspace(0, 1, 7)]
        tube(mb, P, lambda t, w=rng.uniform(0.8, 1.8): w * (1 - t) ** 1.3 + 0.03, sides=7, uv_scale=(1, 1 / 4), noise=0.25, seed=k)


def crystals(mb, c, n, size, seed):
    """a cluster of glowing hexagonal crystals"""
    rq = np.random.default_rng(seed)
    for k in range(n):
        d = rq.normal(0, 1, 3); d[1] = abs(d[1]) * 2 + 0.6; d /= np.linalg.norm(d)
        L_ = size * rq.uniform(0.5, 1.2); w = L_ * rq.uniform(0.12, 0.2)
        base = np.asarray(c) + rq.normal(0, size * 0.15, 3) * np.array([1, 0, 1])
        side = np.cross(d, [0, 1, 0.01]); side /= np.linalg.norm(side); s2 = np.cross(d, side)
        V = []
        for ring, (off, sc) in enumerate([(0, 1.0), (0.78, 1.0), (1.0, 0.0)]):
            for h in range(6):
                a = h * math.pi / 3
                V.append(base + d * L_ * off + (side * math.cos(a) + s2 * math.sin(a)) * w * sc)
        F = [(r * 6 + h, r * 6 + (h + 1) % 6, (r + 1) * 6 + (h + 1) % 6, (r + 1) * 6 + h) for r in range(2) for h in range(6)]
        mb.add(V, F, np.zeros((18, 2)), k % 2)


# ----------------------------------------------------------------------------------------------------------------- build
H = hill(); GR, GPATH = great_root()
hd = MB(); hv = MB(); hb = MB()
roots = MB(); ROOTCOL = []
for k, a_deg in enumerate([50, 82, 112, 162, 196, 258, 292]):
    a0 = math.radians(a_deg)
    pts = []
    for s in np.linspace(0, 1, 70):
        r = 17 + s * (BASE_R + 8 - 17)
        a = a0 + 0.18 * math.sin(s * 5 + k) * s
        rad = 4.2 * (1 - 0.68 * s ** 0.9)
        y = float(hill_h(r, a)) + rad * (0.15 if r < TOP_R - 6 else 0.55)
        if r < 24: y += (24 - r) * 0.35
        pts.append((r * math.sin(a), y, r * math.cos(a)))
    pts = np.array(pts)
    pts[:, 1] = np.convolve(np.pad(pts[:, 1], 3, mode="edge"), np.ones(7) / 7, mode="valid")
    tube(roots, pts, lambda t: 4.2 * (1 - 0.68 * t ** 0.9), sides=14, uv_scale=(3, 1 / 8), noise=0.16, seed=k, cap_start=False)
    ROOTCOL.append(pts)
    for j in range(3):          # tendrils at the foot
        p = pts[-int(8 + j * 6)]; e = p + np.array([rng.uniform(-9, 9), -3, rng.uniform(-9, 9)])
        tube(roots, bezier(p, p + np.array([0, 2, 0]), e + np.array([0, 2, 0]), e, 10), lambda t: 1.4 * (1 - 0.8 * t), sides=8, uv_scale=(1, 1 / 5), noise=0.2)
for k in range(40):
    a = rng.uniform(0, 2 * math.pi)
    if abs(((a + math.pi) % (2 * math.pi)) - math.pi) < 0.12:
        continue
    r = rng.uniform(TOP_R + 8, BASE_R - 6)
    crystals(hd, (r * math.sin(a), float(hill_h(r, a)) - 0.4, r * math.cos(a)), int(rng.integers(4, 9)), rng.uniform(3, 7), 900 + k)
for k in range(150):
    a = rng.uniform(0, 2 * math.pi); r = TOP_R + 6 * math.sin(3 * a + PH[0]) - 1
    vine(hv, (r * math.sin(a), float(hill_h(r - 3, a)) + 0.2, r * math.cos(a)), rng.uniform(6, 22), k % 2, hb, seed=3000 + k, width=0.2)
export([H, GR, roots.build("ng_hill_roots", [M_BARK]), hd.build("ng_hill_crystals", [M_CRYS, M_CRYS2]), hv.build("ng_hill_vines", [M_GLOWW, mat("ng_vine", color=(0.01, 0.02, 0.03), emis="ng_glow_violet.jpg", emis_strength=0.9, rough=0.5, double=True)]),
        hb.build("ng_hill_bulbs", [M_BULB])], "ng_hill")
clear_scene()
dome, PD = cave_shell()
stalactites(dome, 70, 0)
d_ob = dome.build("ng_cave_dome", [M_ROCK])
fl = cave_floor(); f_ob = fl.build("ng_cave_floor", [M_ROCK, M_MOSS])
hr = heart_root(); h_ob = hr.build("ng_heartroot", [M_BARK])
tn, TPTS = tunnel(PD); t_ob = tn.build("ng_tunnel", [M_ROCK, M_MOSS])
M_RING = mat("ng_ringfloor", "ng_rings_c.jpg", "ng_rings_n.jpg", "ng_rings_e.jpg", rough=0.8)


def island_and_stairs(mb, mi_top, mi_side, steps_mb=None):
    ths_ = np.linspace(0, 2 * np.pi, 65)
    V = [(0, CF, 0)] + [(ARENA_R0 + 0.25) * np.array([math.sin(t), 0, math.cos(t)]) + np.array([0, CF, 0]) for t in ths_]
    mb.add(V, [(0, i + 1, i + 2) for i in range(64)], [(v[0] / 18 + 0.5, v[2] / 18 + 0.5) for v in V], mi_top)
    V = []
    for t in ths_:
        V += [((ARENA_R0 + 0.25) * math.sin(t), CF, (ARENA_R0 + 0.25) * math.cos(t)), ((ARENA_R0 - 0.5) * math.sin(t), BASIN_Y, (ARENA_R0 - 0.5) * math.cos(t))]
    mb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(64)], [(i * 0.2, (i % 2)) for i in range(len(V))], mi_side)
    if steps_mb is None:
        return
    for a0 in (90, 270):                      # root steps up the moat (tangential, 12 steps)
        for k in range(12):
            a = math.radians(a0 + k * 2.3); y = BASIN_Y + (CF - BASIN_Y) * (k + 1) / 12
            c = np.array([(ARENA_R1 - 1.25) * math.sin(a), y - 0.18, (ARENA_R1 - 1.25) * math.cos(a)])
            sd = np.array([math.sin(a), 0, math.cos(a)])
            tube(steps_mb, [c - sd * 1.15, c, c + sd * 1.15], 0.24, sides=7, uv_scale=(1, 1 / 2), flat_top=0.4, up_frame=True, cap_end=True, cap_start=True, seed=k)
            STAIRS.append([round(float(c[0]), 2), round(float(y), 2), round(float(c[2]), 2), round(a0 + k * 2.3, 1)])


STAIRS = []
isl = MB(); stp = MB(); island_and_stairs(isl, 0, 1, stp)
i_ob = isl.build("ng_heartisland", [M_RING, M_ROCK]); s_ob = stp.build("ng_moatstairs", [M_BARK])
# glowworm threads hanging from the ceiling + the tunnel roof
gw = MB(); gb = MB()
for k in range(700):
    a = rng.uniform(0, 2 * math.pi); r = math.sqrt(rng.uniform(0.02, 1)) * (CR - 6)
    f = math.acos(min(1, (r / CR) ** (1 / 0.55))) / (math.pi / 2)
    y = (CF - 1) + (CC - CF + 1) * math.sin(f * math.pi / 2) ** 0.8 - 0.3
    vine(gw, (r * math.sin(a), y, r * math.cos(a)), rng.uniform(0.8, 5.5) * (0.6 if r < 36 else 1.0), 0, gb, seed=k, width=0.035, bsub=0)
for k in range(160):
    i = int(rng.uniform(1, len(TPTS) - 2)); p = TPTS[i]
    vine(gw, p + np.array([rng.uniform(-4, 4), MOUTH_H * 0.92, rng.uniform(-1, 1)]), rng.uniform(0.6, 2.5), 0, gb, seed=2000 + k, width=0.03, bsub=0)
g_ob = gw.build("ng_glowworms", [M_GLOWW]); gb_ob = gb.build("ng_glowworm_beads", [M_BULB])
# crystal clusters round the terrace walls + the tunnel
cr = MB()
for k in range(30):
    a = rng.uniform(0, 2 * math.pi)
    if abs(((a + math.pi) % (2 * math.pi)) - math.pi) < 0.2:
        continue
    r = rng.uniform(TERR_R1 + 1, CR - 1)
    crystals(cr, (r * math.sin(a), TERR_Y + np.clip((r - TERR_R1) / 6, 0, 1) ** 2 * 3 - 0.3, r * math.cos(a)), int(rng.integers(5, 11)), rng.uniform(2.5, 5.5), k)
for k in range(14):
    i = int(rng.uniform(2, len(TPTS) - 3)); p = TPTS[i]; s = 1 if k % 2 else -1
    crystals(cr, p + np.array([s * (MOUTH_HW - 0.8), 0, 0]), 5, 2.0, 500 + k)
c_ob = cr.build("ng_cave_crystals", [M_CRYS, M_CRYS2])
export([d_ob, f_ob, h_ob, t_ob, g_ob, gb_ob, c_ob, i_ob, s_ob], "ng_cave")
clear_scene()
# the lake (its own model: it glows and gently moves in the game)
wm = MB(); ring_surface(wm, ARENA_R0 - 2.5, ARENA_R1 + 0.5, lambda r, t: WATER_Y + 0 * r, 0, n_r=6, n_th=96, uvs=12)
export([wm.build("ng_lake", [M_WATER])], "ng_lake")

# ---------------------------------------------------------------- the ROOST RUSH drop floor: one 45-degree petal (8 of them make the ring)
# origin = the hinge at the outer rim (r = ARENA_R1); the petal reaches inward towards the cave's centre (local -z)
pm = MB(); pr = MB(); pv = MB()
ths = np.linspace(-math.pi / 8, math.pi / 8, 13); rs = np.linspace(ARENA_R0 + 0.15, PETAL_R1, 10)
V, U = [], []
for r in rs:
    for th in ths:
        V.append((r * math.sin(th), -0.02 * math.sin(r), r * math.cos(th) - PETAL_R1)); U.append((r * math.sin(th) / 6, r * math.cos(th) / 6))
W = len(ths)
pm.add(V, [(j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1) for j in range(len(rs) - 1) for i in range(W - 1)], U, 0)
V2 = [(v[0], v[1] - 0.5, v[2]) for v in V]
pm.add(V2, [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(len(rs) - 1) for i in range(W - 1)], U, 0)
# a woven root lattice over the moss: radial ribs + rings
for th in np.linspace(-math.pi / 8 + 0.02, math.pi / 8 - 0.02, 5):
    tube(pr, [((r) * math.sin(th), 0.05, r * math.cos(th) - PETAL_R1) for r in np.linspace(ARENA_R0 + 0.3, PETAL_R1 - 0.1, 12)], 0.2, sides=6, uv_scale=(1, 1 / 4), noise=0.2, seed=abs(int(th * 100)))
for r in np.linspace(ARENA_R0 + 1.5, PETAL_R1 - 1, 6):
    tube(pr, [(r * math.sin(th), 0.04, r * math.cos(th) - PETAL_R1) for th in np.linspace(-math.pi / 8, math.pi / 8, 14)], 0.13, sides=5, uv_scale=(1, 1 / 4), noise=0.2, seed=int(r))
# glowing veins along the petal's two edges (the cracks where it opens)
for th in (-math.pi / 8 + 0.008, math.pi / 8 - 0.008):
    tube(pv, [(r * math.sin(th), 0.06, r * math.cos(th) - PETAL_R1) for r in np.linspace(ARENA_R0 + 0.2, PETAL_R1, 10)], 0.09, sides=4, uv_scale=(1, 1 / 20))
export([pm.build("rr_petal", [M_MOSS]), pr.build("rr_petal_roots", [M_BARK]), pv.build("rr_petal_glow", [M_GLOWW])], "ng_rr_petal")
clear_scene()

# ---------------------------------------------------------------- colliders (invisible): hill, ramp, cave
clear_scene()
cb = MB()
rs = np.concatenate([np.linspace(13.5, TOP_R - 8, 5), np.linspace(TOP_R - 6, BASE_R + 6, 18)]); ths = np.linspace(0, 2 * np.pi, 73)
TH, RR = np.meshgrid(ths, rs); Y = hill_h(RR, TH) - 0.15
P = np.stack([RR * np.sin(TH), Y, RR * np.cos(TH)], -1)
for j in range(len(rs) - 1):
    for i in range(len(ths) - 1):
        cth = (ths[i] + ths[i + 1]) / 2; cr_ = (rs[j] + rs[j + 1]) / 2
        dth = (cth + np.pi) % (2 * np.pi) - np.pi
        cy = (P[j, i][1] + P[j + 1, i][1]) / 2
        if abs(dth * cr_) < MOUTH_HW + 3 and cy < GROUND + MOUTH_H + 4 and cr_ > 96:
            continue
        cb.add([P[j, i], P[j, i + 1], P[j + 1, i + 1], P[j + 1, i]], [(0, 3, 2, 1)])
for pts in ROOTCOL:
    tube(cb, pts[::3], lambda t: 4.2 * (1 - 0.68 * t ** 0.9) * 0.9, sides=8)
tube(cb, GPATH[::3] - np.array([0, 3.4 * 0.6, 0]), lambda u: 3.4 * (1.25 - 0.3 * u) * 0.92, sides=8, flat_top=0.6, up_frame=True, cap_start=True)
export([cb.build("ng_hill_col", [M_COL], smooth=False)], "ng_hill_col")
clear_scene()
cc = MB()
fl2 = cave_floor(); cc = fl2
ring_surface(cc, CR - 1, CR + 3, lambda r, t: TERR_Y + 3 + 0 * r, 0, n_r=1, n_th=48)
# walls: a low-poly cylinder round the terrace (so nobody walks into the rock)
ths = np.linspace(0, 2 * np.pi, 49); V = []
for th in ths:
    V += [((CR - 3) * math.sin(th), TERR_Y - 1, (CR - 3) * math.cos(th)), ((CR - 3) * math.sin(th), TERR_Y + 30, (CR - 3) * math.cos(th))]
Fw = []
for i in range(48):
    dth = ((ths[i] + ths[i + 1]) / 2 + np.pi) % (2 * np.pi) - np.pi
    if abs(dth) * CR < MOUTH_HW:
        continue
    Fw.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
cc.add(V, Fw)
isl2 = MB(); island_and_stairs(isl2, 0, 0)
cc.v += isl2.v; cc.f += [tuple(np.array(f) + cc.n) for f in isl2.f]; cc.uv += isl2.uv; cc.mi += [0] * len(isl2.f); cc.col += isl2.col; cc.n += isl2.n
tnc, _ = tunnel(PD)
cc.v += tnc.v; cc.f += [tuple(np.array(f) + cc.n) for f in tnc.f]; cc.uv += tnc.uv; cc.mi += tnc.mi; cc.col += tnc.col; cc.n += tnc.n
export([cc.build("ng_cave_col", [M_COL, M_COL], smooth=False)], "ng_cave_col")
# the arena's drop floor collider (an annulus - removed when the floor drops)
clear_scene()
af = MB(); ring_surface(af, ARENA_R0 + 0.1, PETAL_R1, lambda r, t: CF - 0.05 + 0 * r, 0, n_r=2, n_th=64)
export([af.build("ng_rr_floor_col", [M_COL], smooth=False)], "ng_rr_floor_col")

# ---------------------------------------------------------------- the night sky + moon
clear_scene()
sk = MB()
nla, nlo = 48, 96
V, U = [], []
for j in range(nla + 1):
    la = math.pi / 2 - math.pi * j / nla
    for i in range(nlo + 1):
        lo = -math.pi + 2 * math.pi * i / nlo
        V.append((math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)))
        U.append((i / nlo, 1 - j / nla))
W = nlo + 1
sk.add(np.array(V), [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(nla) for i in range(nlo)], U)
M_SKY = mat("ng_sky", color=(0, 0, 0), emis="ng_sky.jpg", emis_strength=1.0, rough=1.0, double=True)
export([sk.build("ng_sky", [M_SKY])], "ng_sky")
clear_scene()
mo = MB()
V, U = [], []
for j in range(33):
    la = math.pi / 2 - math.pi * j / 32
    for i in range(65):
        lo = 2 * math.pi * i / 64
        V.append((math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo))); U.append((i / 64, 1 - j / 32))
mo.add(np.array(V), [(j * 65 + i, (j + 1) * 65 + i, (j + 1) * 65 + i + 1, j * 65 + i + 1) for j in range(32) for i in range(64)], U)
M_MOON = mat("ng_moon", color=(0, 0, 0), emis="ng_moon.jpg", emis_strength=1.0, rough=1.0)
# the halo: a soft ring of glow behind the moon (a flat disc with a gradient made from vertex rings)
ha = MB(); Vh = [(0, 0, 0)]; Fh = []
for ring, rr_ in enumerate([1.0, 1.6, 2.6]):
    for i in range(48):
        a = 2 * math.pi * i / 48; Vh.append((rr_ * math.cos(a), rr_ * math.sin(a), -0.2))
for i in range(48):
    Fh.append((1 + i, 1 + 48 + i, 1 + 48 + (i + 1) % 48, 1 + (i + 1) % 48)); Fh.append((1 + 48 + i, 1 + 96 + i, 1 + 96 + (i + 1) % 48, 1 + 48 + (i + 1) % 48))
cols = [(0, 0, 0, 1)] + [(0.18, 0.17, 0.32, 1)] * 48 + [(0.07, 0.06, 0.16, 1)] * 48 + [(0, 0, 0, 1)] * 48
M_HALO = mat("ng_halo", color=(0, 0, 0), emis_color=(1, 1, 1), emis_strength=1.0, double=True)
export([mo.build("ng_moon", [M_MOON])], "ng_moon")
json.dump({"greatroot": GPATH[::4].round(2).tolist(), "tunnel": np.array(TPTS).round(2).tolist(),
           "arena": [ARENA_R0, ARENA_R1, CF, BASIN_Y, WATER_Y, TERR_Y, TERR_R0, TERR_R1, PETAL_R1], "stairs": STAIRS}, open("/home/claude/ng/world.json", "w"))
