"""The trunk's walkable/solid layer in WORLD space: an outer bark shell and an inner hollow wall that follow the real model
(radius measured per direction and height), clean tunnels through the doorways, the crown bowl floor and the crown's fingers."""
import json, math, sys
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from proxies import load, write, Mesh, disk, superellipse

C = json.load(open("/home/claude/ng/meshy/city.json"))
STACK = [("trunk_base_raw", -6.0, 130, 70, 0.0), ("trunk_mid_raw", 72.0, 148, 74, 25.0), ("crown_fork", 200.0, 124, 82, 0.0)]   # uncut: the doors are made below
CF = C["crown_floor"]
# (azimuth, floor height, half width, height): the two deck doorways + the great front gate at the ground
DOORS = [(az, yf, 5.0, 12.0) for az, yf in C["doors"]] + [(77.5, 0.0, 9.0, 18.0)]

def world(name, y0, sxz, sy, ry):
    v = load(name) * [sxz, sy, sxz]
    c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    x, z = c * v[:, 0] + s * v[:, 2], -s * v[:, 0] + c * v[:, 2]
    return np.stack([x, v[:, 1] + y0, z], 1)
W = np.concatenate([world(*st) for st in STACK])
W = W[W[:, 1] < CF + 0.5]                       # the shell goes up to the crown floor; above that: bowl + fingers
r = np.hypot(W[:, 0], W[:, 2]); th = np.degrees(np.arctan2(W[:, 2], W[:, 0])) % 360

import os
NA, DY = int(os.environ.get('TP_NA', 96)), float(os.environ.get('TP_DY', 1.25))
PCT, BAND, MODE = float(os.environ.get('TP_PCT', 99)), float(os.environ.get('TP_BAND', 1.2)), os.environ.get('TP_MODE', 'fmax')
Y = np.arange(-6.0, CF + 0.01, DY); Y[-1] = CF
outer = np.full((len(Y), NA), np.nan); inner = np.full((len(Y), NA), np.nan)
ai = (th / (360 / NA)).astype(int) % NA
for i, y in enumerate(Y):
    band = np.abs(W[:, 1] - y) < DY * BAND
    for j in range(NA):
        rs = np.sort(r[band & (ai == j)])
        if len(rs) < 3: continue
        outer[i, j] = np.percentile(rs, PCT) + 0.35
        gaps = np.diff(rs); k = int(np.argmax(gaps)) if len(gaps) else 0
        if len(gaps) and gaps[k] > 4.0 and rs[k] > 6:
            inner[i, j] = np.percentile(rs[:k + 1], 5) - 0.3
def fill(G):
    G = G.copy()
    for _ in range(60):
        nan = np.isnan(G)
        if not nan.any(): break
        S = np.zeros_like(G); N = np.zeros_like(G)
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            R = np.roll(G, (di, dj), (0, 1))
            if di == 1: R[0] = np.nan
            if di == -1: R[-1] = np.nan
            ok = ~np.isnan(R); S[ok] += R[ok]; N[ok] += 1
        upd = nan & (N > 0); G[upd] = S[upd] / N[upd]
    return G
def med(G, k=1):
    out = G.copy()
    for i in range(G.shape[0]):
        for j in range(G.shape[1]):
            win = G[max(0, i - k):i + k + 1, [(j + d) % G.shape[1] for d in range(-k, k + 1)]]
            out[i, j] = np.median(win)
    return out
_o, _n = fill(outer), fill(inner)
outer = np.fmax(med(_o), _o) if MODE == 'fmax' else med(_o); inner = np.fmin(med(_n), _n)     # smooth, but never inside a knob of bark
inner = np.minimum(inner, outer - 3.0)           # always a wall at least 3 m thick
inner = np.maximum(inner, 8.0)                   # the shaft + the bridges always fit

# door cells: removed from both shells, replaced by a tunnel
A = np.arange(NA) * (360 / NA) + (180 / NA)
def door_cell(i, j, which):
    """is this shell cell part of a doorway? measured at that shell's own radius, so the hole is exactly as wide as the
    tunnel (+0.5 m) on both the outer bark and the inner wall: no slot beside the tunnel to walk into the bark"""
    for az, yf, hw, h in DOORS:
        d = abs((A[j] - az + 180) % 360 - 180)
        rr = outer[i, j] if which == "o" else inner[i, j]
        if d * math.pi / 180 * rr < hw + 0.5 and yf - 3.0 <= Y[i] <= yf + h + 1.5: return True
    return False
# the crown gate (where the last glide branch arrives): no outer bark wall there just under the bowl floor, and the
# top ring stops at the bowl floor's edge (the branch's cut end) so the branch runs straight in at floor level
GAZ, GHW, R_MEET = C["crown_gate"][0] + 2.5, 9.0, C["crown_gate"][2]
def gate_sec(j, rad):
    d = abs((A[j] - GAZ + 180) % 360 - 180)
    return math.radians(d) * rad < GHW + 1.0
M = Mesh()
def P(i, j, rad): a = math.radians(A[j]); return [rad * math.cos(a), Y[i], rad * math.sin(a)]
for i in range(len(Y) - 1):
    for j in range(NA):
        j2 = (j + 1) % NA
        dc = lambda w: door_cell(i, j, w) or door_cell(i + 1, j, w) or door_cell(i, j2, w) or door_cell(i + 1, j2, w)
        o = [P(i, j, outer[i, j]), P(i, j2, outer[i, j2]), P(i + 1, j, outer[i + 1, j]), P(i + 1, j2, outer[i + 1, j2])]
        if not dc("o") and not ((gate_sec(j, outer[i, j]) or gate_sec(j2, outer[i, j2])) and Y[i + 1] > CF - 24):
            M.add(o, [[0, 2, 1], [1, 2, 3]])
        n = [P(i, j, inner[i, j]), P(i, j2, inner[i, j2]), P(i + 1, j, inner[i + 1, j]), P(i + 1, j2, inner[i + 1, j2])]
        if not dc("i"): M.add(n, [[0, 1, 2], [1, 3, 2]])
# rings at the bottom and the top (crown floor level) close the wall
for i in (0, len(Y) - 1):
    for j in range(NA):
        j2 = (j + 1) % NA
        ro, ro2 = outer[i, j], outer[i, j2]
        if i == len(Y) - 1 and (gate_sec(j, ro) or gate_sec(j2, ro2)): ro, ro2 = min(ro, R_MEET), min(ro2, R_MEET)
        q = [P(i, j, inner[i, j]), P(i, j2, inner[i, j2]), P(i, j, ro), P(i, j2, ro2)]
        M.add(q, [[0, 2, 1], [1, 2, 3]])
# tunnels through the doorways: a flat floor at the deck height, side walls, a ceiling
for az, yf, hw, h in DOORS:
    a = math.radians(az); u = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-math.sin(a), 0, math.cos(a)])
    i0 = int(np.argmin(np.abs(Y - yf))); j0 = int(round((az - 180 / NA) / (360 / NA))) % NA
    r_in = float(inner[i0, j0]) - 3.0; r_out = float(outer[i0, j0]) + 3.0
    def box(c0, c1, w0, w1, y0, y1):
        pts = []
        for rr in (c0, c1):
            for ww in (w0, w1):
                for yy in (y0, y1):
                    p = u * rr + s * ww; pts.append([p[0], yy, p[2]])
        # 8 corners: index = ri*4 + wi*2 + yi
        F = [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
        M.add(pts, F)
    # thick jambs: the shell's hole is a little wider/taller than the tunnel (it is cut cell by cell), so the tunnel's walls,
    # floor and ceiling are made thick enough to fill that margin solidly -- no slot beside or above the door to slip into
    box(r_in, r_out, -hw - 1.0, hw + 1.0, yf - 1.0, yf)          # floor
    box(r_in, r_out, -hw - 1.0, -hw, yf, yf + h)                  # side walls
    box(r_in, r_out, hw, hw + 1.0, yf, yf + h)
    box(r_in, r_out, -hw - 1.0, hw + 1.0, yf + h, yf + h + 1.0)  # ceiling
    # the shell's hole is cut cell by cell, so it is a little wider/taller than the tunnel: refill that margin with solid
    # wedges that follow the real bark (inner wall -> outer bark of each cell), so there is no slot to slip into
    def wedge(i, j, a0, a1):
        y0_, y1_ = Y[i], Y[i + 1]; ri, ro = float(inner[i, j]), float(outer[i, j]) + 0.3
        pts = []
        for rr in (ri, ro):
            for aa in (a0, a1):
                for yy in (y0_, y1_):
                    pts.append([rr * math.cos(math.radians(aa)), yy, rr * math.sin(math.radians(aa))])
        M.add(pts, [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    for i in range(len(Y) - 1):
        if not (yf - 6.0 <= Y[i] <= yf + h + 4.0): continue
        for j in range(NA):
            a0 = A[j]; a1 = A[j] + 360 / NA
            d0 = ((a0 - az + 180) % 360) - 180; d1 = d0 + 360 / NA
            if d1 < -30 or d0 > 30: continue
            rr = float(outer[i, j]); half = math.degrees((hw + 1.0) / rr)     # the tunnel (with its 1 m walls) in degrees here
            inside_v = yf - 1.0 < Y[i + 1] and Y[i] < yf + h + 1.0
            if not inside_v:
                wedge(i, j, az + d0, az + d1); continue
            if d1 <= -half or d0 >= half: wedge(i, j, az + d0, az + d1)
            elif d0 < -half: wedge(i, j, az + d0, az - half)
            elif d1 > half: wedge(i, j, az + half, az + d1)
# the crown: a bowl floor across the top of the trunk (the Glyder Lodge stands on it) + the five fingers
bowlR = min(float(np.median(outer[-1])) * 0.88, R_MEET)      # (never past the crown gate: the branch starts there)
D = disk(bowlR, CF, 1.0, n=72); M.add(D.V, D.F)
FINGERS = [(0.784, 1.314, -0.135), (0.429, 1.403, -0.619), (-0.041, 1.418, -0.765), (-0.811, 1.312, -0.05), (-0.512, 1.414, -0.507)]
for fx, fy, fz in FINGERS:
    tip = np.array([fx * 124, 200 + fy * 82, fz * 124]); base = np.array([fx * 124 * 0.8, CF - 4, fz * 124 * 0.8])
    ax = tip - base; L = np.linalg.norm(ax); ax /= L
    t1 = np.cross(ax, [0, 1, 0]); t1 = t1 / (np.linalg.norm(t1) + 1e-9) if np.linalg.norm(t1) > 1e-6 else np.array([1, 0, 0]); t2 = np.cross(ax, t1)
    rings = []
    for k, f in enumerate(np.linspace(0, 1, 8)):
        rad = 13.0 * (1 - 0.35 * f); c = base + ax * L * f
        rings.append([list(c + rad * (math.cos(q) * t1 + math.sin(q) * t2)) for q in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
    M.grid(rings); M.cap(rings[-1], list(tip))
# the crown above the bowl floor (its rim + the fingers): the crown's own detailed solid copy, only the part above the floor
from proxies import load_mesh
cv, cf = load_mesh("crown_fork_mcol"); cw = cv * [124, 82, 124] + [0, 200, 0]
keep = [f for f in cf if cw[f][:, 1].max() > CF + 0.3]
# the crown gate: where the last glide branch arrives, a notch through the crown's rim (open to the sky) lets you walk in
ga = math.radians(GAZ); gu = np.array([math.cos(ga), 0, math.sin(ga)]); gs = np.array([-math.sin(ga), 0, math.cos(ga)])
def in_gate(p):
    along = p @ gu; side = p @ gs
    return along > R_MEET - 12 and abs(side) < GHW and p[1] < CF + 40
cent = cw[np.array(keep)].mean(1)
keep = [f for f, cc in zip(keep, cent) if not in_gate(cc)]
M.add(cw, keep)
def gbox(c0, c1, w0, w1, y0, y1):
    pts = []
    for rr in (c0, c1):
        for ww in (w0, w1):
            for yy in (y0, y1):
                p = gu * rr + gs * ww; pts.append([p[0], yy, p[2]])
    M.add(pts, [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
gbox(42, 82, -GHW - 1.0, -GHW, CF - 24, CF + 30)      # the notch's two side walls (only through the rim itself)
gbox(42, 82, GHW, GHW + 1.0, CF - 24, CF + 30)
gbox(R_MEET - 1.0, R_MEET, -GHW, GHW, CF - 24, CF)     # closes the space under the floor behind the branch's cut end
write("trunk", M.V, M.F, closed=False)
print("bowl radius", round(bowlR, 1), "outer range", round(float(np.nanmin(outer)), 1), round(float(np.nanmax(outer)), 1), "inner range", round(float(np.nanmin(inner)), 1), round(float(np.nanmax(inner)), 1))
json.dump({"Y": Y.tolist(), "outer": outer.tolist(), "inner": inner.tolist()}, open("/home/claude/ng/meshy/v3/trunk_profile.json", "w"))
