import sys; sys.path.insert(0, "/home/claude/ng/scripts")
from nglib import *

reset()
OPEN = L["OPENINGS"]
NU, DY = 144, 0.9
Y0, Y1 = -8.0, 169.6
YI0 = -0.9
TW = 0.012                                         # twist (rad per m)
rng = np.random.default_rng(3)
PH = rng.uniform(0, 2 * np.pi, 20)


def flare(y):
    return 15.0 * np.exp(-(y + 8) / 7.5)


def lobeamp(y):
    return 0.16 + 0.40 * np.exp(-(y + 8) / 10.0)


def sway(y):
    k = np.clip(y / 20, 0, 1)
    return 1.2 * np.sin(y / 50) * k, 0.9 * np.sin(y / 37 + 1) * k


RBV = np.vectorize(rb); RIV = np.vectorize(ri)


CORDS = [(2 * math.pi * k / 7 + 0.3 * math.sin(k * 2.1), TW, 0.42, 1.0) for k in range(7)] + \
        [(2 * math.pi * k / 4 + 0.4, -TW * 1.6, 0.30, 0.55) for k in range(4)]


def outer_r(th, y):
    th = np.asarray(th, dtype=float); y = np.asarray(y, dtype=float)
    base = RBV(y) + flare(y)
    s = 9.0
    acc = np.zeros(np.broadcast(th, y).shape)
    for (p0, tw, w, amp) in CORDS:
        d = (th - (p0 + tw * y) + np.pi) % (2 * np.pi) - np.pi
        acc += np.exp(s * amp * np.exp(-(d / w) ** 2))
    bump = np.log(acc) / s                       # soft max of the cords: rounded cords, creased valleys between them
    bump = (bump - 0.55) / 0.45
    nz = (0.5 * np.sin(3 * th + 0.11 * y + PH[0]) + 0.4 * np.sin(5 * th - 0.07 * y + PH[1]) + 0.3 * np.sin(9 * th + 0.23 * y + PH[2])
          + 0.25 * np.sin(2 * th + 0.31 * y + PH[3]) + 0.2 * np.sin(14 * th + 0.4 * y + PH[4]))
    return base * (1 + lobeamp(y) * bump + 0.03 * np.cos(4 * th - 0.02 * y + PH[6])) + 0.45 * nz


def inner_r(th, y):
    return RIV(y) + 0.16 * np.cos(18 * th + 0.05 * y) + 0.12 * np.sin(7 * th - 0.09 * y + PH[5])


def wrapd(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def in_open(th, y):
    """the hole mask in (angle, height); arc measured on the mean outer radius so outer + inner agree"""
    r = RBV(y)
    hit = np.zeros_like(th, dtype=bool)
    for o in OPEN:
        a = math.radians(o[1])
        dx = wrapd(th - a) * r
        if o[0] == "door":
            _, _, y0, y1, hw, _ = o
            top = y1 - hw + np.sqrt(np.clip(hw * hw - dx * dx, 0, None))
            hit |= (np.abs(dx) < hw) & (y > y0) & (y < top)
        else:
            _, _, yc, rr, _ = o
            hit |= dx * dx + (y - yc) ** 2 < rr * rr
    return hit


NV = int(round((Y1 - Y0) / DY))
ys = Y0 + np.arange(NV + 1) * (Y1 - Y0) / NV
ths = np.linspace(0, 2 * np.pi, NU + 1)
TH, YY = np.meshgrid(ths, ys)                    # [j, i]
RO = outer_r(TH, YY)
SX, SZ = sway(YY)
OUT = np.stack([RO * np.sin(TH) + SX, YY, RO * np.cos(TH) + SZ], -1)
RI = inner_r(TH, YY)
INN = np.stack([RI * np.sin(TH), YY, RI * np.cos(TH)], -1)
JI0 = int(np.searchsorted(ys, YI0))              # first row of the inner wall
# quad mask at centres
THc = (TH[:-1, :-1] + TH[1:, 1:]) / 2; Yc = (YY[:-1, :-1] + YY[1:, 1:]) / 2
HOLE = in_open(THc, Yc)                          # [j, i]

# UVs: bark repeats 18x round, every 9 m up
UVo = np.stack([TH / (2 * np.pi) * 18, YY / 9.0], -1)

W = NU + 1
mb = MB()
# outer surface
Fo = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(NV) for i in range(NU) if not HOLE[j, i]]
mb.add(OUT.reshape(-1, 3), Fo, UVo.reshape(-1, 2), 0)
# inner surface (faces reversed: it faces the hollow)
base_i = mb.n
INs = INN[JI0:]; nvi = NV - JI0
Fi = [(base_i + j * W + i, base_i + (j + 1) * W + i, base_i + (j + 1) * W + i + 1, base_i + j * W + i + 1)
      for j in range(nvi) for i in range(NU) if not HOLE[j + JI0, i]]
mb.add(INs.reshape(-1, 3), [tuple(np.array(f) - base_i) for f in Fi], UVo[JI0:].reshape(-1, 2), 1)
oi = lambda j, i: j * W + i
ii = lambda j, i: base_i + (j - JI0) * W + i
# jambs: every edge between a hole quad and a solid quad (inner rows only - holes never reach below YI0)
jamb_v, jamb_f, jamb_uv = [], [], []
def jamb(a_o, b_o, a_i, b_i, hole_c):
    """quad from the outer edge (a_o,b_o) to the inner edge (a_i,b_i), facing into the hole - its own vertices + UVs"""
    P = np.array([mb_verts[a_o], mb_verts[b_o], mb_verts[b_i], mb_verts[a_i]])
    n = np.cross(P[1] - P[0], P[3] - P[0])
    mid = P.mean(0)
    if np.dot(n, hole_c - mid) < 0:
        P = P[[3, 2, 1, 0]]
    th = np.linalg.norm(P[3] - P[0]) / 6.0; ln = np.linalg.norm(P[1] - P[0]) / 6.0
    s = (P[0][1] + P[0][0] + P[0][2]) / 7.0
    jamb_v.append(P); jamb_uv.append([(0, s), (0, s + ln), (th, s + ln), (th, s)])
mb_verts = np.concatenate(mb.v)
for j in range(JI0, NV):
    for i in range(NU):
        if not HOLE[j, i]:
            continue
        hc = (OUT[j, i] + OUT[j + 1, i + 1] + INN[j, i] + INN[j + 1, i + 1]) / 4
        i2 = (i + 1) % NU; i0 = (i - 1) % NU
        if not HOLE[j, i2]:
            jamb(oi(j, i + 1), oi(j + 1, i + 1), ii(j, i + 1), ii(j + 1, i + 1), hc)
        if not HOLE[j, i0]:
            jamb(oi(j, i), oi(j + 1, i), ii(j, i), ii(j + 1, i), hc)
        if j + 1 < NV and not HOLE[j + 1, i]:
            jamb(oi(j + 1, i), oi(j + 1, i + 1), ii(j + 1, i), ii(j + 1, i + 1), hc)
        if j - 1 >= 0 and not HOLE[j - 1, i]:
            jamb(oi(j, i), oi(j, i + 1), ii(j, i), ii(j, i + 1), hc)
JV = np.concatenate(jamb_v); JU = np.concatenate([np.array(u) for u in jamb_uv])
mb.add(JV, [(4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3) for k in range(len(jamb_v))], JU, 1)
# the top rim (outer top row -> inner top row): a bark lip round the Crown
top = [(oi(NV, i), oi(NV, i + 1), ii(NV, i + 1), ii(NV, i)) for i in range(NU)]
mb.f.extend(top); mb.mi.extend([0] * len(top))

M_OUT = mat("ng_bark", "ng_bark_c.jpg", "ng_bark_n.jpg", "ng_bark_e.jpg", rough=0.9, nstrength=1.4)
M_IN = mat("ng_bark_in", "ng_bark_c.jpg", "ng_bark_n.jpg", None, rough=0.95, nstrength=1.0, emis_color=(0.03, 0.02, 0.05), emis_strength=1.0)
trunk = mb.build("ng_trunk", [M_OUT, M_IN])
print("holes", HOLE.sum(), "jambs", len(jamb_v))

# ---------------------------------------------------------------- the glowing veins in the 7 valleys (sap of light)
vb = MB()
M_VEIN = mat("ng_vein", color=(0.02, 0.05, 0.08), emis="ng_glow_cyan.jpg", rough=0.4)
VEINS = []
for k in range(7):
    a0 = (CORDS[k][0] + CORDS[(k + 1) % 7][0] + (2 * math.pi if k == 6 else 0)) / 2
    yy = np.arange(-2, 166, 1.5)
    th = a0 + TW * yy + 0.05 * np.sin(yy / 9 + k)
    rr = outer_r(th, yy) - 0.05
    sx, sz = sway(yy)
    P = np.stack([rr * np.sin(th) + sx, yy, rr * np.cos(th) + sz], -1)
    # skip vein parts that cross an opening
    ok = ~in_open(th, yy)
    segs = np.split(np.arange(len(yy)), np.where(~ok)[0])
    for s in segs:
        s = s[ok[s]] if len(s) else s
        if len(s) > 4:
            tube(vb, P[s], lambda t: 0.42 * (1 - 0.35 * t), sides=6, uv_scale=(1, 1 / 30), noise=0.15, seed=k)
    VEINS.append({"a0": math.degrees(a0), "r0": float(outer_r(np.array(a0), np.array(0.0))), })
# side capillaries branching off the veins
for k in range(40):
    y0 = rng.uniform(4, 160); a = rng.uniform(0, 2 * np.pi)
    kk = int(rng.integers(0, 7)); a = (CORDS[kk][0] + CORDS[(kk + 1) % 7][0] + (2 * math.pi if kk == 6 else 0)) / 2 + TW * y0
    pts = []
    d = rng.choice([-1, 1])
    for t in np.linspace(0, 1, 10):
        yy = y0 + t * rng.uniform(4, 9) * 0 + t * 6
        th = a + d * t * 0.35
        rr = outer_r(np.array(th), np.array(yy)) + 0.05
        sx, sz = sway(np.array(yy))
        pts.append([rr * np.sin(th) + sx, yy, rr * np.cos(th) + sz])
    if not in_open(np.array([p[1] for p in pts]) * 0 + a, np.array([p[1] for p in pts])).any():
        tube(vb, pts, lambda t: 0.22 * (1 - t) + 0.03, sides=5, uv_scale=(1, 1 / 10), seed=k)
veins = vb.build("ng_trunk_veins", [M_VEIN])

export([trunk, veins], "ng_trunk")

# ================================================================ TRUNK DRESSING: root arches round every opening, aerial roots,
# glowing shelf fungi (the big ones are secret mushroom steps)
clear_scene()
M_FUNG_TOP = mat("ng_fung_top", color=(0.16, 0.09, 0.2), rough=0.6, emis_color=(0.05, 0.02, 0.09), emis_strength=1.0)
M_FUNG_GILL = mat("ng_fung_gill", color=(0.05, 0.2, 0.25), emis_color=(0.12, 0.75, 0.85), emis_strength=1.0, rough=0.5)
db = MB()        # bark parts
fb = MB()        # fungi
ROOT_COL = []    # low-poly copies for the collider


def surf(th, y, lift):
    th = np.asarray(th, dtype=float); y = np.asarray(y, dtype=float)
    r = outer_r(th, y) + lift
    sx, sz = sway(y)
    return np.stack([r * np.sin(th) + sx, y, r * np.cos(th) + sz], -1)


def outline(o, n=60, grow=0.6):
    a = math.radians(o[1])
    if o[0] == "door":
        _, _, y0, y1, hw, _ = o
        hw2 = hw + grow
        yb = y0 - 0.5
        ys_ = y1 - hw
        # left up, arch, right down
        pts = []
        L1 = ys_ - yb; La = math.pi * hw2; tot = 2 * L1 + La
        for s in np.linspace(0, 1, n):
            d = s * tot
            if d < L1:
                dx, y = -hw2, yb + d
            elif d < L1 + La:
                ang = math.pi - (d - L1) / hw2
                dx, y = hw2 * math.cos(ang), ys_ + hw2 * math.sin(ang)
            else:
                dx, y = hw2, ys_ - (d - L1 - La)
            pts.append((a + dx / rb(y), y))
        return pts
    _, _, yc, rr, _ = o
    rr2 = rr + grow
    return [(a + rr2 * math.cos(u) / rb(yc), yc + rr2 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, n)]


for k, o in enumerate(OPEN):
    big = o[0] == "door" and o[4] > 4
    rad = 1.35 if big else (0.85 if o[0] == "door" else 0.6)
    pts = outline(o, 80 if big else 50, grow=rad * 0.6)
    TH_, Y_ = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    for strand in range(3 if big else 2):
        ph = strand * 2.1 + k
        wob = 0.35 * rad * np.sin(np.linspace(0, 1, len(pts)) * (14 if big else 9) + ph)
        P = surf(TH_ + wob / np.vectorize(rb)(Y_), Y_ + wob * 0.6, rad * (0.35 + 0.15 * strand))
        rr_ = rad * (0.75 - 0.18 * strand)
        tube(db, P, lambda t, rr_=rr_: rr_ * (1.0 + 0.25 * math.sin(t * 17 + strand)), sides=9, uv_scale=(1, 1 / 6), noise=0.12, seed=k * 3 + strand,
             cap_end=True, cap_start=True)

# aerial roots: strands that leave the trunk high up and twist down into the ground
rr = np.random.default_rng(11)
made = 0; tries = 0
while made < 16 and tries < 400:
    tries += 1
    ys_ = rr.uniform(30, 158); a0 = rr.uniform(0, 2 * math.pi); turn = rr.uniform(-0.9, 0.9)
    yy = np.linspace(ys_, -3.5, 90)
    t_ = (ys_ - yy) / (ys_ + 3.5)
    th_ = a0 + turn * t_ + 0.06 * np.sin(yy / 6 + made)
    rad = 0.55 + 1.15 * t_ ** 0.8
    if in_open(th_, yy).any() or in_open(th_ + 2.4 / 18, yy).any() or in_open(th_ - 2.4 / 18, yy).any():
        continue
    P = surf(th_, yy, rad * 0.5)
    P[-12:, 0] *= np.linspace(1, 1.12, 12); P[-12:, 2] *= np.linspace(1, 1.12, 12)   # flares out at the foot
    tube(db, P, rad, sides=10, uv_scale=(1, 1 / 9), noise=0.18, seed=100 + made, cap_end=True, cap_start=True)
    ROOT_COL.append((P[::6], rad[::6]))
    made += 1
print("aerial roots", made)

# shelf fungi: clusters of glowing brackets on the bark
FUNGI = []


def shelf(fb, c, th, Rr, depth_ratio=0.75, seed=0):
    """a bracket fungus, centre c on the bark, facing outward at angle th (rad), radius Rr"""
    rq = np.random.default_rng(seed)
    nr, na = 6, 18
    out = np.array([math.sin(th), 0, math.cos(th)]); side = np.array([math.cos(th), 0, -math.sin(th)])
    top, bot, uvt = [], [], []
    for i in range(nr + 1):
        rho = i / nr
        for j in range(na + 1):
            ang = math.pi * j / na
            wob = 1 + 0.12 * math.sin(ang * 5 + seed) * rho
            x = math.cos(ang) * Rr * rho * wob
            zz = math.sin(ang) * Rr * depth_ratio * rho * wob
            h = 0.35 * Rr * (1 - rho ** 2) * 0.6 + 0.04 * Rr
            p = c + side * x + out * zz
            top.append(p + np.array([0, h, 0])); bot.append(p + np.array([0, -0.06 * Rr * (1 - rho), 0]))
            uvt.append((0.5 + x / Rr / 2, zz / Rr))
    W_ = na + 1
    Ft = [(i * W_ + j, i * W_ + j + 1, (i + 1) * W_ + j + 1, (i + 1) * W_ + j) for i in range(nr) for j in range(na)]
    fb.add(top, [tuple(reversed(f)) for f in Ft], uvt, 0)
    fb.add(bot, Ft, uvt, 1)
    # the rim
    b0 = fb.n - 2 * len(top)
    rim = [(b0 + nr * W_ + j, b0 + nr * W_ + j + 1, b0 + len(top) + nr * W_ + j + 1, b0 + len(top) + nr * W_ + j) for j in range(na)]
    fb.f.extend(rim); fb.mi.extend([0] * na)


spots = 0; tries = 0
while spots < 34 and tries < 500:
    tries += 1
    y = rr.uniform(6, 162); th = rr.uniform(0, 2 * math.pi)
    if in_open(np.array([th, th + 0.15, th - 0.15]), np.array([y, y, y])).any():
        continue
    big = spots < 9
    n = 1 if big else int(rr.integers(2, 5))
    for m in range(n):
        Rr = rr.uniform(2.8, 3.6) if big else rr.uniform(0.6, 1.6)
        yy = y + m * rr.uniform(0.6, 1.4); tt = th + rr.uniform(-0.08, 0.08)
        c = surf(np.array(tt), np.array(yy), -0.4)
        shelf(fb, c, tt, Rr, seed=spots * 10 + m)
        if big:
            FUNGI.append({"x": float(c[0]), "y": float(c[1] + 0.35 * Rr * 0.6 + 0.04 * Rr), "z": float(c[2]), "a": math.degrees(tt), "r": Rr})
    spots += 1

dress = db.build("ng_trunk_dress", [M_OUT])
fung = fb.build("ng_trunk_fungi", [M_FUNG_TOP, M_FUNG_GILL])
export([dress, fung], "ng_trunk_dress")

# ---------------------------------------------------------------- the collider: low-poly outer + inner shells, the same holes
clear_scene()
NUc, DYc = 40, 3.0
NVc = int(round((Y1 - Y0) / DYc))
ysc = Y0 + np.arange(NVc + 1) * (Y1 - Y0) / NVc
thc = np.linspace(0, 2 * np.pi, NUc + 1)
THq, YQ = np.meshgrid(thc, ysc)
# collider radius: a little inside the lobes on the outside (players brush the bark), the inner wall as is
ROc = outer_r(THq, YQ) - 0.3; SXc, SZc = sway(YQ)
Oc = np.stack([ROc * np.sin(THq) + SXc, YQ, ROc * np.cos(THq) + SZc], -1)
RIc = RIV(YQ) + 0.1
Ic = np.stack([RIc * np.sin(THq), YQ, RIc * np.cos(THq)], -1)
Hc = in_open((THq[:-1, :-1] + THq[1:, 1:]) / 2, (YQ[:-1, :-1] + YQ[1:, 1:]) / 2)
# doorways in the collider are widened by one cell so a door that looks open is always walkable
Hc2 = Hc | np.roll(Hc, 1, 1) | np.roll(Hc, -1, 1)
Wc = NUc + 1
cb = MB()
cb.add(Oc.reshape(-1, 3), [(j * Wc + i, j * Wc + i + 1, (j + 1) * Wc + i + 1, (j + 1) * Wc + i) for j in range(NVc) for i in range(NUc) if not Hc2[j, i]])
j0 = int(np.searchsorted(ysc, -1.0))
Ics = Ic[j0:]
cb.add(Ics.reshape(-1, 3), [(j * Wc + i, (j + 1) * Wc + i, (j + 1) * Wc + i + 1, j * Wc + i + 1) for j in range(NVc - j0) for i in range(NUc) if not Hc2[j + j0, i]])
for P_, R_ in ROOT_COL:
    tube(cb, P_, np.asarray(R_) * 0.9, sides=6, cap_end=True, cap_start=True)
col = cb.build("ng_trunk_col", [mat("ng_col", color=(1, 0, 1))], smooth=False)
export([col], "ng_trunk_col")
json.dump({"veins": VEINS, "TW": TW, "fungi": FUNGI}, open("/home/claude/ng/trunk_info.json", "w"))
