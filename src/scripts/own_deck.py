"""OUR OWN DECKS (replaces Meshy deck_crescent): a crescent plank floor hugging the trunk, in wedge sections split by flush
radial joists, a bark-wood rim beam with a cyan glow inlay, waist-high railings (posts every ~4 m, top rail, sagging rope,
gold lamps) with gaps where the glide branches leave, end rails, and curved struts back into the trunk.
Built in the deck's own frame: trunk centre at the origin, the deck's middle (its doorway) along +x, floor top at y = 0.
city.py places own_deck<k> at T(0, D[k], 0, ry = -DECK_AZ).  Solid shape = the same floor, rims, joists + a rail fence.
usage: python3 own_deck.py"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
import os
from shapely.geometry import Polygon, Point, LineString
from own_cut import cut_geo, cut_arrays

A_LO, A_HI = -103.65, 93.66          # the old deck's span round the trunk (relative to the doorway), kept as is
R1 = 109.6                           # outer edge (outside of the rim beam), as before
RIM_W, RIM_TOP, RIM_BOT = 0.9, 0.10, -1.0
RF = R1 - RIM_W                      # where the planks end
JW = 0.5                             # flush joist (divider) width
TH = 0.32                            # plank floor thickness
DOOR_HW = 6.0                        # the doorway tunnel incl. its walls (half width)
RAIL_Y = 1.15                        # top of the railing above the floor
POST_STEP = 4.0
TILE = 4.0                           # one texture tile = 4 m (planks are 0.5 m wide)

def deck(k):
    A = C["deck_c"][k - 1]; Y0 = D[k]
    R = C["route"]
    # the glide branches meet this deck here (local angles): arriving branch and leaving branch
    gaps = [angdiff(R[k - 1]["az_dn"], A), angdiff(R[k]["az_up"], A)]
    if os.path.exists(V3 + "own_mothride.json"):                     # v11h: an opening in the rail where the Moth Ride stops
        g_ = json.load(open(V3 + "own_mothride.json"))["gaps"].get(str(k))
        if g_ is not None: gaps.append(g_)
    door_in = wall(A, Y0 + 3)                                             # our hollow wall at the doorway
    TH_D = math.degrees(math.asin(DOOR_HW / door_in))
    def r_edge(th):
        """inner edge of the planks: tucked 1.5 m behind the hollow's wall (never shows inside), except through the doorway
        where the planks ARE the tunnel's floor and run right up to the hollow (the rope bridge meets them there)"""
        if abs(th) < TH_D: return door_in - 0.05
        return wall_max(A + th, Y0 - 1.0, Y0 + 3.0) + 1.5
    vis = Geo(); col = ColMesh(); sol = Geo()          # sol: the parts the solid shape copies exactly
    nsec = 16; edges = np.linspace(A_LO, A_HI, nsec + 1)
    NT = 10                                                               # rows from the inner edge to the rim
    def side(phi): a = math.radians(phi); return np.array([-math.sin(a), 0, math.cos(a)])
    def unit(phi): a = math.radians(phi); return np.array([math.cos(a), 0, math.sin(a)])
    def on_line(phi, off, rho):
        """the point at distance rho from the trunk centre on the line parallel to the radial phi, offset sideways by off"""
        along = math.sqrt(max(rho * rho - off * off, 0.0)); return unit(phi) * along + side(phi) * off
    def rho_t(t, r0): return r0 + (RF - r0) * t
    T = np.linspace(0, 1, NT)
    # ------------------------------------------------ planks: each wedge section, boards running out from the trunk
    for s in range(nsec):
        a0, a1 = edges[s], edges[s + 1]
        off0 = JW / 2 if s > 0 else RIM_W        # the end sections stop at the end rim beams
        off1 = -JW / 2 if s < nsec - 1 else -RIM_W
        cols = max(4, int(math.ceil((a1 - a0) / 2.0)))
        angs = list(a0 + (a1 - a0) * np.arange(1, cols) / cols)
        for dd in (-TH_D, TH_D):                         # the doorway's edges get their own columns: a clean step there
            for e in (-0.02, 0.02):
                if a0 + 0.1 < dd + e < a1 - 0.1: angs.append(dd + e)
        angs = sorted(angs)
        rows = []
        for t in T:
            row = [on_line(a0, off0, rho_t(t, r_edge(a0)))]
            row += [on_line(phi, 0.0, rho_t(t, r_edge(phi))) for phi in angs]
            row.append(on_line(a1, off1, rho_t(t, r_edge(a1))))
            rows.append(row)
        P = np.array(rows); P[..., 1] = 0.0
        c = (a0 + a1) / 2; uc, sc = unit(c), side(c)
        UV = np.stack([P @ uc / TILE, P @ sc / TILE], -1)
        grid(vis, "plank", P, UV, flip=True); grid(sol, "x", P, UV, flip=True)
        Pb = P.copy(); Pb[..., 1] = -TH
        grid(vis, "wood_dk", Pb, UV * 0.5, flip=False); grid(sol, "x", Pb, UV, flip=False)
        # the inner edge face (only seen through the doorway)
        if abs(c) < 12:
            e = np.array([P[0], Pb[0]]); grid(vis, "wood", e, np.stack([arclen(e, 1) / TILE, arclen(e, 0) / TILE], -1), flip=False)
    # ------------------------------------------------ joists: flush radial beams between the sections (top = floor level)
    joist_paths = []
    for s in range(1, nsec):
        phi = edges[s]; r0 = r_edge(phi)
        prof = [(-JW / 2, 0.0), (JW / 2, 0.0)]
        rows = []
        for t in T:
            rho = rho_t(t, r0); rows.append([on_line(phi, -JW / 2, rho), on_line(phi, JW / 2, rho)])
        P = np.array(rows); P[..., 1] = 0.0
        u = P @ unit(phi); UV = np.stack([u / TILE, (P @ side(phi)) / TILE + 0.37], -1)
        grid(vis, "wood", P, UV, flip=True); grid(sol, "x", P, UV, flip=True)      # flush top
        # the beam below the floor: sides + bottom (0.75 m deep), seen from under the deck
        depth = 0.75
        L = np.array([on_line(phi, -JW / 2, rho_t(t, r0)) for t in T]); Rr = np.array([on_line(phi, JW / 2, rho_t(t, r0)) for t in T])
        for edge_pts, fl in ((L, True), (Rr, False)):
            S2 = np.array([edge_pts * [1, 0, 1] + [0, -0.0, 0], edge_pts * [1, 0, 1] + [0, -depth, 0]])
            S2[0, :, 1] = -TH
            grid(vis, "wood", S2, np.stack([arclen(S2, 1) / TILE, arclen(S2, 0) / TILE], -1), flip=fl)
        B = np.array([L * [1, 0, 1] - [0, depth, 0], Rr * [1, 0, 1] - [0, depth, 0]])
        grid(vis, "wood", B, np.stack([arclen(B, 1) / TILE, arclen(B, 0) / TILE], -1), flip=True)
        joist_paths.append((phi, r0))
    # ------------------------------------------------ the rim beam round the outside, and the two end beams
    n_arc = int((A_HI - A_LO) / 2.0) + 1
    arc = np.array([unit(a) * (R1 - RIM_W / 2) for a in np.linspace(A_LO + 0.0, A_HI, n_arc)])
    rim_prof = rounded_rect(RIM_W, RIM_TOP - RIM_BOT, 0.14, seg=1, cy=(RIM_TOP + RIM_BOT) / 2)
    sweep(vis, "wood", arc, rim_prof, tile=(TILE, TILE)); sweep(sol, "x", arc, rim_prof)
    for a, sgn in ((A_LO, 1), (A_HI, -1)):
        r0 = r_edge(a) - 0.6
        path = np.array([on_line(a, sgn * RIM_W / 2, r) for r in np.linspace(r0, R1 - RIM_W, 24)])
        sweep(vis, "wood", path, rim_prof, tile=(TILE, TILE)); sweep(sol, "x", path, rim_prof)
    # the end caps of the rim (where the outer rim meets the end beams) - a carved round knuckle post
    # cyan glow inlay on the rim's outer face
    ang = np.linspace(A_LO + 0.4, A_HI - 0.4, n_arc)
    strip = np.array([[unit(a) * (R1 + 0.06) + [0, y, 0] for a in ang] for y in (-0.47, -0.31)])
    L = arclen(strip, 1)[0]
    grid(vis, "glow_cyan", strip, np.stack(np.broadcast_arrays(L[None, :] / 8.0, np.array([[0.0], [1.0]])), -1), flip=False)
    # ------------------------------------------------ railings
    def in_gap(phi): return any(abs(angdiff(phi, g)) * math.pi / 180 * R1 < 5.0 for g in gaps)
    rail_r = R1 - RIM_W / 2
    arc_len = math.radians(A_HI - A_LO) * rail_r
    nposts = int(round(arc_len / POST_STEP))
    post_ang = np.linspace(A_LO + 0.25, A_HI - 0.25, nposts + 1)
    post_prof = rounded_rect(0.24, 0.24, 0.07, seg=1)
    fence = []                                               # runs of posts (no gap between them)
    run = []
    for i, a in enumerate(post_ang):
        if in_gap(a):
            if run: fence.append(run); run = []
            continue
        run.append(unit(a) * rail_r)
    if run: fence.append(run)
    # end rails: posts along the two radial end beams from the bark out to the corner
    # v11h: the Glowcap Trail comes home over the Village deck's end rail -> an opening in that rail (own_trails.json deck_gap)
    TG = json.load(open(V3 + "own_trails.json")).get("deck_gap") if os.path.exists(V3 + "own_trails.json") else None
    for a, sgn in ((A_LO, 1), (A_HI, -1)):
        r0 = r_edge(a) + 1.0; L_ = (R1 - RIM_W / 2) - r0; n = max(2, int(round(L_ / POST_STEP)))
        rs = [r0 + L_ * q / n for q in range(n + 1)]
        if TG and TG["deck"] == k and sgn > 0:
            g0, g1 = TG["r"]; runs_ = [[r_ for r_ in rs if r_ < g0] + [g0], [g1] + [r_ for r_ in rs if r_ > g1]]
        else: runs_ = [rs]
        for rr_ in runs_:
            pts = [on_line(a, sgn * RIM_W / 2, r_) for r_ in rr_]
            fence.append(pts[::-1] if sgn > 0 else pts)
    lamp_i = 0
    for run in fence:
        run = np.array(run)
        for p in run:                                         # posts with a carved cap
            path = np.array([p + [0, RIM_TOP - 0.05, 0], p + [0, RAIL_Y + 0.08, 0]])
            sweep(vis, "wood", path, post_prof, tile=(1.0, 1.0), cap=True)
            lamp_i += 1
            if lamp_i % 3 == 0:                                # a little gold seed lamp on every third post
                cpath = np.array([p + [0, RAIL_Y + 0.08 + h, 0] for h in (0.0, 0.12, 0.26, 0.32)])
                rad = [0.07, 0.15, 0.10, 0.01]
                P = np.array([[c + np.array([math.cos(t) * r, 0, math.sin(t) * r]) for t in np.linspace(0, 2 * math.pi, 7)] for c, r in zip(cpath, rad)])
                grid(vis, "glow_gold", P, np.stack(np.broadcast_arrays(np.linspace(0, 1, 7)[None, :], np.linspace(0, 1, 4)[:, None]), -1), flip=False)
        if len(run) < 2: continue
        # top rail: a smooth rounded rail through the post tops (follows the arc between them)
        dense = []
        for i in range(len(run) - 1):
            for f in (0.0, 0.5):
                q = run[i] * (1 - f) + run[i + 1] * f
                if np.linalg.norm(run[i] * [1, 0, 1]) > R1 - 2:           # on the outer arc: bend back onto the circle
                    q = q / max(np.linalg.norm(q * [1, 0, 1]), 1e-6) * rail_r
                dense.append(q)
        dense.append(run[-1]); dense = np.array(dense)
        sweep(vis, "wood", dense + [0, RAIL_Y, 0], rounded_rect(0.2, 0.12, 0.05, seg=1), tile=(TILE, 1.0), cap=True)
        # a rope that sags between the posts, half way up
        for i in range(len(run) - 1):
            a_, b_ = run[i], run[i + 1]
            pts = []
            for f in np.linspace(0, 1, 5):
                q = a_ * (1 - f) + b_ * f
                if np.linalg.norm(a_ * [1, 0, 1]) > R1 - 2: q = q / max(np.linalg.norm(q * [1, 0, 1]), 1e-6) * rail_r
                pts.append(q + [0, 0.62 - 0.14 * math.sin(math.pi * f), 0])
            sweep(vis, "rope", np.array(pts), circle(0.045, 3), tile=(0.6, 0.3))
        # the solid fence: one thin wall along the run, from the rim top to the rail top
        top = np.array(dense) + [0, RAIL_Y + 0.06, 0]; bot = np.array(dense) + [0, RIM_TOP, 0]
        T_, S_, U_ = frames(dense)
        for sgn in (-1, 1):
            pass
        Vw = []; Fw = []
        n = len(dense)
        for i in range(n):
            for sgn in (-1, 1):
                Vw.append(bot[i] + S_[i] * 0.08 * sgn); Vw.append(top[i] + S_[i] * 0.08 * sgn)
        Vw = np.array(Vw)
        for i in range(n - 1):
            a0, a1 = 4 * i, 4 * (i + 1)
            for s0 in (0, 2):
                b0, t0, b1, t1 = a0 + s0, a0 + s0 + 1, a1 + s0, a1 + s0 + 1
                Fw += [[b0, b1, t1], [b0, t1, t0]]
            Fw += [[a0 + 1, a1 + 1, a1 + 3], [a0 + 1, a1 + 3, a0 + 3]]             # top
        Fw += [[0, 1, 3], [0, 3, 2], [4 * (n - 1), 4 * (n - 1) + 2, 4 * (n - 1) + 3], [4 * (n - 1), 4 * (n - 1) + 3, 4 * (n - 1) + 1]]
        col.add(Vw, Fw)
    # ------------------------------------------------ curved struts under the deck, back into the trunk
    for phi, r0 in joist_paths[::2]:
        yb = -22.0
        rb = outer_min(A + phi, Y0 + yb - 3, Y0 + yb + 3) - 2.0
        p0 = unit(phi) * (0.70 * R1) + [0, -0.75, 0]
        p2 = unit(phi) * rb + [0, yb, 0]
        p1 = unit(phi) * (rb + 6) + [0, -2.0, 0]
        path = np.array([(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in np.linspace(0, 1, 14)])
        thick = [0.75 - 0.15 * math.sin(math.pi * t) for t in np.linspace(0, 1, 14)]
        P = sweep(vis, "wood", path, rounded_rect(0.7, 0.7, 0.2, seg=1), tile=(TILE, 2.0))
        # (a strut is decoration under the floor; its solid copy is a coarse tube so gliders bump into it)
        cg = Geo(); sweep(cg, "x", path[::2], circle(0.35, 5)); col.add_geo(cg)
    # ------------------------------------------------ v11h: the opening where the arriving glide branch comes up through the deck
    holes = json.load(open(V3 + "deck_holes.json")).get(str(k), []) if os.path.exists(V3 + "deck_holes.json") else []
    for H in holes:
        ring = np.array(H["ring"], float); hp = Polygon(ring)
        cut_geo(vis, hp); cut_geo(sol, hp)
        Vc, Fc = col.arrays(); Vc, Fc, _ = cut_arrays(Vc, Fc, [], hp); col.V, col.F, col.n = [Vc], [Fc], len(Vc)
        # the collar: a carved lip round the opening (overhangs it a little, covers the cut planks + joists), cyan inlay inside
        L = LineString(np.vstack([ring, ring[:1]])); n = max(8, int(L.length / 0.35))
        pts = np.array([L.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n, endpoint=False)])
        on_deck = np.array([r_edge(math.degrees(math.atan2(z, x))) + 0.6 < math.hypot(x, z) < RF - 0.3 for x, z in pts])
        if on_deck.all(): runs = [np.arange(n + 1) % n]
        else:
            st = int(np.argmin(on_deck)); idx = (np.arange(n) + st) % n; runs = []; cur = []
            for i in idx:
                if on_deck[i]: cur.append(i)
                elif cur: runs.append(np.array(cur)); cur = []
            if cur: runs.append(np.array(cur))
        P3 = np.c_[pts[:, 0], np.zeros(n), pts[:, 1]]
        T_, S_, U_ = frames(np.vstack([P3[-1:], P3, P3[:1]]))
        out_sign = -1.0 if hp.contains(Point(P3[0][0] + S_[1][0] * 0.3, P3[0][2] + S_[1][2] * 0.3)) else 1.0
        lip = [(out_sign * s_, u_) for s_, u_ in rounded_rect(0.7, 1.12, 0.16, seg=2, cy=-0.52)]
        lip = [(s_ + out_sign * 0.22, u_) for s_, u_ in lip]
        if out_sign < 0: lip = lip[::-1]
        for run in runs:
            if len(run) < 3: continue
            path = P3[run]
            sweep(vis, "wood", path, lip, tile=(TILE, 1.0), cap=True); sweep(sol, "x", path, lip, cap=True)
            # the cyan inlay on the inside face, and a row of little gold seed lamps on top
            Ti, Si, Ui = frames(path)
            strip = np.array([path - Si * out_sign * 0.14 + [0, y, 0] for y in (-0.42, -0.26)])
            Ls = arclen(strip, 1)[0]
            grid(vis, "glow_cyan", strip, np.stack(np.broadcast_arrays(Ls[None, :] / 8.0, np.array([[0.0], [1.0]])), -1), flip=out_sign > 0)
            for c in path[::9][1:-1]:
                cpath = [c + [0, 0.07 + h, 0] for h in (0.0, 0.08, 0.17, 0.21)]; rad = [0.06, 0.12, 0.08, 0.01]
                Pq = np.array([[cc + np.array([math.cos(t) * r, 0, math.sin(t) * r]) for t in np.linspace(0, 2 * math.pi, 7)] for cc, r in zip(cpath, rad)])
                grid(vis, "glow_gold", Pq, np.stack(np.broadcast_arrays(np.linspace(0, 1, 7)[None, :], np.linspace(0, 1, 4)[:, None]), -1), flip=False)
    # ------------------------------------------------ the solid shape: the very same floor, joists, rims (exact surfaces)
    col.add_geo(sol)
    V, F = col.arrays()
    return vis, V, F, dict(A=A, y=Y0, gaps=gaps, span=[A_LO, A_HI], R1=R1, door_in=door_in, holes=len(holes))

if __name__ == "__main__":
    for k in (1, 2):
        vis, V, F, meta = deck(k)
        name = "own_deck%d" % k
        write_visual(name, vis); n = write_col(name, V, F); save_meta(name, meta)
        print(name, "visual", vis.count(), "tris; solid", n, "tris; gaps at", [round(g, 1) for g in meta["gaps"]])
