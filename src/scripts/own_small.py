"""OUR OWN small floors: rope bridges (pod -> doorway, and the cave ramp), the elevator floor, the lily pads (+_lit) and the
Roost Rush perches (+_lit).  Pads / perches / pod floor are built in the SAME native frames as the models they replace
(glow_pad: top 0.77, r 0.93 | roost_perch: cap top = perch_top | elevator_pod: floor 0.226, r 0.67) so the page only swaps names.
usage: python3 own_small.py"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
PX = json.load(open(V3 + "proxies.json"))

def fix_up(g, mat, want_up=True):
    p = g.parts[mat]
    if (np.mean(p["N"][-1][:, 1]) < 0) == want_up: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
def fix_out(g, mat, centre_xz=(0, 0), outward=True):
    p = g.parts[mat]; d = p["V"][-1] * [1, 0, 1] - [centre_xz[0], 0, centre_xz[1]]
    if (np.mean(np.einsum("ij,ij->i", p["N"][-1], d)) < 0) == outward: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]

# ------------------------------------------------------------------ ROPE BRIDGE between two points (plank tops on the line A->B)
def bridge(name, A, B, hw=2.0, rail=1.15, posts_every=6.0, glow=True, open_ends=0.0, gaps=None):
    A = np.array(A, float); B = np.array(B, float); d = B - A; L = np.linalg.norm(d); t = d / L
    side = np.cross([0, 1, 0], t); side /= np.linalg.norm(side); up = np.cross(t, side)
    vis = Geo(); sol = Geo()
    # planks: 0.34 m boards with 5 cm gaps, slightly varied, laid across
    n = int(L / 0.39); pitch = L / n
    rng = np.random.default_rng(int(abs(A[0] * 7 + B[2] * 3)) % 1000)
    for i in range(n):
        c = A + t * (pitch * (i + 0.5)) - up * 0.06
        w = pitch - 0.05; jitter = rng.uniform(-0.04, 0.04)
        box_geo(vis, "wood", c + side * jitter, [t, up, side], [w / 2, 0.06, hw + rng.uniform(-0.05, 0.08)], tile=2.0)
    # the solid floor: one slab with the planks' top (gaps are only 5 cm)
    Pf = np.array([[A - side * hw, A + side * hw], [B - side * hw, B + side * hw]]); UV = np.zeros(Pf.shape[:2] + (2,))
    grid(sol, "x", Pf, UV); grid(sol, "x", Pf - up * 0.12, UV)
    # two stringer beams under the plank ends, with a glow line on their outer faces
    for sg in (-1, 1):
        path = np.array([A + side * sg * (hw - 0.15) - up * 0.25, B + side * sg * (hw - 0.15) - up * 0.25])
        path = np.array([path[0] * (1 - f) + path[1] * f for f in np.linspace(0, 1, 6)])
        sweep(vis, "wood_dk", path, rounded_rect(0.32, 0.36, 0.08, seg=1), tile=(4.0, 1.0), cap=True, ups=np.repeat(up[None], len(path), 0))
        if glow:
            gl = path + side * sg * 0.22
            strip = np.array([gl - up * 0.06, gl + up * 0.06]); L_ = arclen(strip, 1)[0]
            grid(vis, "glow_cyan", strip, np.stack(np.broadcast_arrays(L_[None, :] / 6.0, np.array([[0.0], [1.0]])), -1))
            p = vis.parts["glow_cyan"]
            if np.mean(p["N"][-1] @ (side * sg)) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    # posts + sagging hand ropes + little hanger ropes; the solid side walls
    R0_, R1_ = open_ends, L - open_ends                     # (the cave ramp: the rails stop short so you can step on from the side)
    for sg in (-1, 1):
      # v11: gaps in a side's railing (where the climb's landings join the bridge): {side: [(from, to) metres along the bridge]}
      spans = [(R0_, R1_)]
      for g0, g1 in (gaps or {}).get(sg, []):
          spans = [q for (a_, b_) in spans for q in ((a_, min(b_, g0)), (max(a_, g1), b_)) if q[1] - q[0] > 0.3]
      for r0_, r1_ in spans:
        npost = max(1, int(round((r1_ - r0_) / posts_every)))
        base = [A + t * (r0_ + (r1_ - r0_) * k / npost) + side * sg * (hw - 0.1) for k in range(npost + 1)]
        for k, p0 in enumerate(base):
            sweep(vis, "wood", np.array([p0 - up * 0.2, p0 + up * (rail + 0.12)]), rounded_rect(0.2, 0.2, 0.06, seg=1), tile=(1.0, 1.0), cap=True,
                  ups=np.repeat(t[None], 2, 0))
            if k in (0, npost):       # carved knob + a small lamp on the end posts
                cp = p0 + up * (rail + 0.12)
                P = np.array([[cp + up * h + (side * math.cos(a) + t * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 7)] for h, r in ((0, 0.07), (0.12, 0.15), (0.26, 0.1), (0.31, 0.01))])
                grid(vis, "glow_gold", P, np.stack(np.broadcast_arrays(np.linspace(0, 1, 7)[None, :], np.linspace(0, 1, 4)[:, None]), -1))
        for k in range(npost):
            p0, p1 = base[k], base[k + 1]
            pts = np.array([p0 * (1 - f) + p1 * f + up * (rail - 0.22 * math.sin(math.pi * f)) for f in np.linspace(0, 1, 7)])
            sweep(vis, "rope", pts, circle(0.05, 4), tile=(0.6, 0.3))
            for f in np.linspace(0, 1, 6)[1:-1]:
                q = p0 * (1 - f) + p1 * f
                top = q + up * (rail - 0.22 * math.sin(math.pi * f)); bot = q - up * 0.05
                sweep(vis, "rope", np.array([bot, top]), circle(0.025, 3), tile=(0.6, 0.3))
        a_, b_ = A + t * r0_, A + t * r1_
        wall = np.array([[a_ + side * sg * hw, b_ + side * sg * hw], [a_ + side * sg * hw + up * rail, b_ + side * sg * hw + up * rail]])
        grid(sol, "x", wall, np.zeros(wall.shape[:2] + (2,)))
    cm = ColMesh(); cm.add_geo(sol); V, F = cm.arrays()
    write_visual(name, vis); nc = write_col(name, V, F)
    print(name, "length %.1f m, visual %d tris, solid %d" % (L, vis.count(), nc))

# ------------------------------------------------------------------ ELEVATOR FLOOR (pod native frame: top 0.226, radius 0.67)
def pod_floor():
    vis = Geo(); y = 0.226; R = 0.67; A3 = np.linspace(0, 360, 65)
    def ann(mat, r0, r1, yy, up=True, n=3, tile=0.8):
        P = np.array([[polar(a, r0 + (r1 - r0) * f, yy) for a in A3] for f in np.linspace(0, 1, n)])
        grid(vis, mat, P, np.stack([P[..., 0] / tile, P[..., 2] / tile], -1)); fix_up(vis, mat, up)
    ann("plank", 0.0, 0.56, y, n=4, tile=0.8)                   # (x5 in the build: 4 m tiles)
    ann("glow_cyan", 0.56, 0.6, y, n=2, tile=0.2)
    ann("wood", 0.6, R, y, n=2, tile=0.8)
    ann("wood_dk", 0.0, R, y - 0.05, up=False, n=3)
    rim = np.array([[polar(a, R, yy) for a in A3] for yy in (y, y - 0.05)])
    grid(vis, "wood", rim, np.stack(np.broadcast_arrays(np.linspace(0, 6, len(A3))[None, :], np.array([[0.0], [0.06]])), -1)); fix_out(vis, "wood")
    write_visual("own_pod_floor", vis); print("own_pod_floor", vis.count(), "tris")

# ------------------------------------------------------------------ LILY PAD (glow_pad frame): flat top at 0.77, scalloped rim, a short stem
def pad(lit=False, crew=None):
    vis = Geo(); sol = Geo(); TOP = 0.77; NS = 9                  # 9 scallops round the rim
    A3 = np.linspace(0, 360, 145)
    def rim_r(a): return 0.925 + 0.03 * math.cos(math.radians(a) * NS)
    # the top: concentric rings, flat; a glowing vein ring + radial veins are separate strips (no overlap: cut into rings)
    rings = [0.0, 0.16, 0.2, 0.62, 0.66, 1.0]
    gl = "glow_" + crew if crew else "glow_cyan"            # v9: crew pads glow in the crew's colour
    mats = ["moss", gl, "moss", gl, "moss"]
    for k in range(len(rings) - 1):
        f0, f1 = rings[k], rings[k + 1]
        n = 2 if mats[k].startswith("glow") else 4
        P = np.array([[polar(a, rim_r(a) * 0.97 * (f0 + (f1 - f0) * q), TOP) for a in A3] for q in np.linspace(0, 1, n)])
        UV = np.stack([P[..., 0] / 0.6, P[..., 2] / 0.6], -1) if not mats[k].startswith("glow") else \
            np.stack(np.broadcast_arrays(np.linspace(0, 6, len(A3))[None, :], np.linspace(0, 1, n)[:, None]), -1)
        grid(vis, mats[k], P, UV); fix_up(vis, mats[k])
    # the rim rolls down from the flat top (smooth, scalloped)
    prof = [(0.97, 0.0), (0.995, -0.012), (1.0, -0.035), (0.985, -0.06), (0.95, -0.075), (0.85, -0.09), (0.6, -0.11)]
    P = np.array([[polar(a, rim_r(a) * pr, TOP + dy) for a in A3] for pr, dy in prof])
    L_ = arclen(P, 0)
    UV = np.stack(np.broadcast_arrays(np.linspace(0, 12, len(A3))[None, :], L_[:, :1] / 0.3), -1)
    grid(vis, "wood", P, UV); fix_out(vis, "wood")
    # underside + the stem (flares out under the pad)
    U = np.array([[polar(a, r, TOP + dy) for a in A3] for r, dy in ((rim_r(0) * 0.6, -0.11), (0.35, -0.16), (0.22, -0.26))])
    grid(vis, "wood_dk", U, np.stack([U[..., 0] / 0.5, U[..., 2] / 0.5], -1)); fix_up(vis, "wood_dk", False)
    stem = np.array([[polar(a, r, y) for a in np.linspace(0, 360, 25)] for r, y in ((0.22, TOP - 0.26), (0.18, 0.45), (0.2, 0.15), (0.3, 0.0))])
    grid(vis, "bark_nv", stem, np.stack(np.broadcast_arrays(np.linspace(0, 2, 25)[None, :], arclen(stem, 0)[:, :1] / 0.5), -1)); fix_out(vis, "bark_nv")
    # the solid: the flat top disk (the walking surface, exactly) + the rim, as a closed slab down to 0.61
    ring = np.array([polar(a, rim_r(a), TOP) for a in A3[:-1]])
    cm = ColMesh(); slab(cm, ring, TOP - 0.61)
    name = "own_pad_" + crew if crew else "own_pad_lit" if lit else "own_pad"
    mats_ = lit_variant(MATS) if lit else MATS
    write_visual(name, vis, mats_)
    if not lit and not crew:
        V, F = cm.arrays(); write_col("own_pad", V, F)
    print(name, vis.count(), "tris")

# ------------------------------------------------------------------ ROOST PERCH (roost_perch frame): flat cap top at perch_top, stalk to 0
def perch(lit=False):
    vis = Geo(); TOP = PX["perch_top"]; R = 0.84
    A3 = np.linspace(0, 360, 49)
    # flat cap top (the roost): a stone-like mossy top with a glowing ring
    for mat, f0, f1, n in (("moss", 0.0, 0.7, 4), ("glow_violet", 0.7, 0.76, 2), ("moss", 0.76, 0.95, 2)):
        P = np.array([[polar(a, R * (f0 + (f1 - f0) * q), TOP) for a in A3] for q in np.linspace(0, 1, n)])
        UV = np.stack([P[..., 0] / 0.5, P[..., 2] / 0.5], -1) if not mat.startswith("glow") else \
            np.stack(np.broadcast_arrays(np.linspace(0, 4, len(A3))[None, :], np.linspace(0, 1, n)[:, None]), -1)
        grid(vis, mat, P, UV); fix_up(vis, mat)
    # the cap's rolled edge and its underside (gills: violet glow)
    prof = [(0.95, 0.0), (0.99, -0.03), (1.0, -0.08), (0.97, -0.14), (0.9, -0.18)]
    P = np.array([[polar(a, R * pr, TOP + dy) for a in A3] for pr, dy in prof])
    grid(vis, "wood", P, np.stack(np.broadcast_arrays(np.linspace(0, 8, len(A3))[None, :], arclen(P, 0)[:, :1] / 0.3), -1)); fix_out(vis, "wood")
    G = np.array([[polar(a, r, TOP + dy) for a in A3] for r, dy in ((R * 0.9, -0.18), (0.45, -0.34), (0.22, -0.42))])
    grid(vis, "glow_violet", G, np.stack(np.broadcast_arrays(np.linspace(0, 16, len(A3))[None, :], np.linspace(0, 1, 3)[:, None]), -1)); fix_up(vis, "glow_violet", False)
    stalk = []
    for k, y in enumerate(np.linspace(TOP - 0.42, 0.0, 9)):
        f = 1 - y / (TOP - 0.42); r = 0.2 + 0.06 * math.sin(f * 2.5) + 0.25 * f ** 3
        tw = f * 40
        stalk.append([polar(a + tw, r * (1 + 0.06 * math.cos(math.radians(a) * 5)), y) for a in np.linspace(0, 360, 25)])
    stalk = np.array(stalk)
    grid(vis, "bark", stalk, np.stack(np.broadcast_arrays(np.linspace(0, 2, 25)[None, :], arclen(stalk, 0)[:, :1] / 0.6), -1)); fix_out(vis, "bark")
    name = "own_perch_lit" if lit else "own_perch"
    write_visual(name, vis, lit_variant(MATS) if lit else MATS)
    if not lit:
        cm = ColMesh()
        ring = np.array([polar(a, R, TOP) for a in A3[:-1]]); slab(cm, ring, 0.2)
        st = np.array([polar(a, 0.26, TOP - 0.2) for a in A3[:-1]]); slab(cm, st, TOP - 0.2)
        V, F = cm.arrays(); write_col("own_perch", V, F)
    print(name, vis.count(), "tris")

if __name__ == "__main__":
    POD_S = C["elev"]["s"]
    for k, (A, y) in enumerate(C["doors"], start=1):
        r1 = wall(A, y + 3) - 0.05                     # = the deck planks' start in the doorway (own_deck.py)
        bridge("own_bridge%d" % k, polar(A, POD_S * 0.67 + 0.02, y), polar(A, r1, y))
    bridge("own_bridge_ramp", [70.0, -110.0 + 0.04, -20.0], [17.7, -85.0, 37.3], hw=2.2, posts_every=7.0, open_ends=4.0)
    pod_floor(); pad(); pad(True); perch(); perch(True)
    for crew in ("red", "teal", "mustard", "cream"): pad(crew=crew)
