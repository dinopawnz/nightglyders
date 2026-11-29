"""props, the Roost treehouse, balconies, blossom lifts, Roost Rush perches, FX"""
from veg import *

reset()
rng = np.random.default_rng(123)
FL = L["FLOORS"]
M_BARK = mat("ng_bark", "ng_bark_c.jpg", "ng_bark_n.jpg", "ng_bark_e.jpg", rough=0.9, nstrength=1.4)
M_WOOD = mat("ng_wood", "ng_wood_c.jpg", "ng_wood_n.jpg", None, rough=0.8)
M_RING = mat("ng_ringfloor", "ng_rings_c.jpg", "ng_rings_n.jpg", "ng_rings_e.jpg", rough=0.8)
M_LEAF = mat("ng_leaf", "ng_leaf_c.png", None, "ng_leaf_e.jpg", rough=0.6, alpha="clip", double=True)
M_GOLDLIGHT = mat("ng_warm", color=(0.9, 0.6, 0.3), emis_color=(1.0, 0.66, 0.32), emis_strength=0.85, rough=0.3)
M_CYAN = mat("ng_cyanglow", color=(0.1, 0.4, 0.5), emis_color=(0.25, 0.9, 1.0), emis_strength=0.8, rough=0.3)
M_VIOLET = mat("ng_violetglow", color=(0.3, 0.15, 0.5), emis_color=(0.6, 0.35, 1.0), emis_strength=0.8, rough=0.3)
M_PINK = mat("ng_pinkglow", color=(0.5, 0.2, 0.4), emis_color=(1.0, 0.45, 0.85), emis_strength=0.8, rough=0.3)
M_STEM = mat("ng_stem", color=(0.12, 0.16, 0.2), rough=0.6, emis_color=(0.04, 0.1, 0.12), emis_strength=1.0)
M_CAP = mat("ng_cap", color=(0.18, 0.08, 0.3), rough=0.5, emis_color=(0.1, 0.04, 0.2), emis_strength=1.0)
M_EGG = mat("ng_egg", color=(0.75, 0.75, 0.9), rough=0.35, emis_color=(0.32, 0.3, 0.55), emis_strength=0.8)
M_STONE = mat("ng_stone", "ng_rock_c.jpg", "ng_rock_n.jpg", None, rough=0.9)
M_WATER = mat("ng_water", color=(0.01, 0.04, 0.08), normal="ng_water_n.jpg", emis="ng_water_e.jpg", rough=0.05)
M_CANVAS = mat("ng_canvas", "ng_canvas.jpg", None, "ng_canvas.jpg", rough=0.9, emis_strength=0.6)
M_FIRE = mat("ng_fire", color=(1, 0.5, 0.2), emis_color=(1.0, 0.5, 0.18), emis_strength=1.0, double=True)
M_FIRE2 = mat("ng_fire2", color=(1, 0.8, 0.4), emis_color=(1.0, 0.82, 0.45), emis_strength=1.0, double=True)
M_GLOWSTRIP = mat("ng_vein", color=(0.02, 0.05, 0.08), emis="ng_glow_cyan.jpg", rough=0.4, double=True)
M_VIOSTRIP = mat("ng_vine", color=(0.01, 0.02, 0.03), emis="ng_glow_violet.jpg", emis_strength=0.9, rough=0.5, double=True)
M_ROPE = mat("ng_rope", color=(0.25, 0.2, 0.15), rough=0.9)
M_COL = mat("ng_col", color=(1, 0, 1))
M_PETAL = mat("ng_petal", color=(0.22, 0.12, 0.38), rough=0.45, emis_color=(0.35, 0.16, 0.6), emis_strength=0.7, double=True)
M_PETAL_EDGE = mat("ng_petal_edge", color=(0.3, 0.8, 0.9), emis_color=(0.35, 0.95, 1.0), emis_strength=0.9, double=True)
INFO = {}


def out(name, parts, colors=False):
    objs = [mb.build(name + "_%d" % k, [m]) for k, (mb, m) in enumerate(parts) if mb.v]
    export(objs, name, colors)
    clear_scene()


def lathe(mb, prof, n=24, mi=0, a0=0, a1=2 * math.pi, uvs=1.0, close=True):
    """surface of revolution; prof = [(r, y), ...] bottom to top"""
    ths = np.linspace(a0, a1, n + 1)
    V, U = [], []
    tot = np.concatenate([[0], np.cumsum([math.hypot(prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]) for i in range(len(prof) - 1)])])
    for j, (r, y) in enumerate(prof):
        for i, th in enumerate(ths):
            V.append((r * math.sin(th), y, r * math.cos(th))); U.append((i / n * uvs * 3, tot[j] * uvs / 3))
    W = n + 1
    F = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(len(prof) - 1) for i in range(n)]
    mb.add(V, F, U, mi)


def plank_ring(mb, y, r0, r1, a0, a1, thick=0.35, mi=0, n=48):
    """a plank deck: an annular sector, planks running radially (wood texture u along r)"""
    ths = np.linspace(math.radians(a0), math.radians(a1), n + 1)
    V, U = [], []
    for th in ths:
        for r in (r0, r1):
            V.append((r * math.sin(th), y, r * math.cos(th))); U.append((r / 6, th * r1 / 6))
    mb.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], U, mi)
    V = [(r * math.sin(th), y - thick, r * math.cos(th)) for th in ths for r in (r0, r1)]
    mb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], U, mi)
    V = []
    for th in ths:
        V += [(r1 * math.sin(th), y, r1 * math.cos(th)), (r1 * math.sin(th), y - thick, r1 * math.cos(th))]
    mb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], [(i * 0.2, (i % 2) * 0.1) for i in range(len(V))], mi)


# ================================================================ LANTERN (hanging; origin = hook, hangs down 1 m + body)
b, g = MB(), MB()
tube(b, [(0, 0, 0), (0.03, -0.5, 0), (0, -1.0, 0)], 0.04, sides=5, mi=0)
for k in range(6):
    a = k * math.pi / 3
    P = [(0.42 * math.sin(math.pi * t) ** 0.8 * math.sin(a + t * 0.5), -1.0 - 1.2 * t, 0.42 * math.sin(math.pi * t) ** 0.8 * math.cos(a + t * 0.5)) for t in np.linspace(0, 1, 10)]
    tube(b, P, 0.045, sides=5)
ico(g, (0, -1.6, 0), 0.3, 0, sub=2, squash=1.3)
out("ng_lantern", [(b, M_BARK), (g, M_GOLDLIGHT)])
# a cool-glow variant
b, g = MB(), MB()
tube(b, [(0, 0, 0), (0.03, -0.5, 0), (0, -1.0, 0)], 0.04, sides=5)
for k in range(6):
    a = k * math.pi / 3
    P = [(0.42 * math.sin(math.pi * t) ** 0.8 * math.sin(a + t * 0.5), -1.0 - 1.2 * t, 0.42 * math.sin(math.pi * t) ** 0.8 * math.cos(a + t * 0.5)) for t in np.linspace(0, 1, 10)]
    tube(b, P, 0.045, sides=5)
ico(g, (0, -1.6, 0), 0.3, 0, sub=2, squash=1.3)
out("ng_lantern_blue", [(b, M_BARK), (g, M_CYAN)])


# ================================================================ GLOW MUSHROOMS (3 clusters)
def shroom(st, cp, gl, base, h, cr, lean, mi_glow):
    top = np.asarray(base) + np.array([lean[0], h, lean[1]])
    P = bezier(base, np.asarray(base) + np.array([0, h * 0.5, 0]), top - np.array([lean[0] * 0.3, h * 0.2, lean[1] * 0.3]), top, 8)
    tube(st, P, lambda t: cr * 0.16 * (1.25 - 0.4 * t), sides=8, uv_scale=(1, 1))
    prof = [(cr * 0.15, -cr * 0.05), (cr * 0.9, -cr * 0.08), (cr, 0.0), (cr * 0.85, cr * 0.28), (cr * 0.5, cr * 0.48), (0.001, cr * 0.55)]
    m = MB(); lathe(m, prof, 20)
    V = np.concatenate(m.v) + top
    cp.add(V, m.f, np.concatenate(m.uv))
    gill = [(cr * 0.97, -0.01), (cr * 0.15, -cr * 0.05)]
    m2 = MB(); lathe(m2, gill, 20)
    gl.add(np.concatenate(m2.v) + top - np.array([0, 0.02, 0]), m2.f, np.concatenate(m2.uv), mi_glow)
    for k in range(int(cr * 6)):               # glowing spots on the cap
        a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.25, 0.8) * cr
        hh = cr * 0.55 * (1 - (rr / cr) ** 2) ** 0.8 + 0.02
        ico(gl, top + np.array([rr * math.sin(a), hh, rr * math.cos(a)]), cr * 0.07, mi_glow, sub=0)


for vi, (mg, spec) in enumerate([(M_CYAN, [(0, 0, 2.6, 1.3), (1.2, 0.5, 1.6, 0.8), (-0.9, 0.8, 1.1, 0.55), (0.3, -1.1, 0.8, 0.4)]),
                                 (M_VIOLET, [(0, 0, 4.5, 2.2), (2.1, 0.3, 2.4, 1.1), (-1.6, 1.4, 1.5, 0.7)]),
                                 (M_PINK, [(0, 0, 1.2, 0.6), (0.7, 0.4, 0.8, 0.45), (-0.5, 0.5, 0.6, 0.3), (0.2, -0.7, 0.9, 0.5), (-0.8, -0.4, 0.5, 0.25)])]):
    st, cp, gl = MB(), MB(), MB()
    for (x, z, h, cr) in spec:
        shroom(st, cp, gl, (x, -0.1, z), h, cr, (rng.uniform(-0.3, 0.3) * h * 0.2, rng.uniform(-0.3, 0.3) * h * 0.2), 0)
    out("ng_shroom%d" % (vi + 1), [(st, M_STEM), (cp, M_CAP), (gl, mg)])

# ================================================================ GLOW LILIES (tall swaying stems with bell flowers) + FERN
st, fl, gl = MB(), MB(), MB()
for k in range(5):
    a = k * 1.3; h = rng.uniform(2.2, 4.2)
    base = np.array([0.35 * math.sin(a), 0, 0.35 * math.cos(a)])
    top = base + np.array([0.5 * math.sin(a), h, 0.5 * math.cos(a)])
    P = bezier(base, base + np.array([0, h * 0.6, 0]), top + np.array([0, 0.3, 0]), top + np.array([0.3 * math.sin(a), -0.2, 0.3 * math.cos(a)]), 10)
    tube(st, P, lambda t: 0.05 * (1 - 0.5 * t), sides=5)
    for p in range(5):
        aa = p * 2 * math.pi / 5
        frond(fl, P[-1], (math.sin(aa) * 0.6, -1, math.cos(aa) * 0.6), 0.55, 0.32, -0.3, 0, p)
    ico(gl, P[-1] - np.array([0, 0.35, 0]), 0.1, 0, sub=1)
for k in range(9):
    a = k * 0.7
    frond(fl, np.array([0, 0.05, 0]), (math.sin(a), 0.8, math.cos(a)), rng.uniform(1.2, 1.9), 0.4, 0.6, 0, k)
out("ng_lily", [(st, M_STEM), (fl, M_LEAF), (gl, M_CYAN)])
fe = MB()
for k in range(14):
    a = k * 2 * math.pi / 14 + rng.uniform(-0.2, 0.2)
    frond(fe, np.array([0, 0.05, 0]), (math.sin(a), rng.uniform(0.3, 1.0), math.cos(a)), rng.uniform(1.4, 2.6), 0.55, 0.9, 0, k)
out("ng_fern", [(fe, M_LEAF)])

# ================================================================ ROOT BENCH (a curved log seat, ~4 m)
b = MB()
P = [(x, 0.42 + 0.04 * math.sin(x * 2), -0.15 * x * x / 4) for x in np.linspace(-2.1, 2.1, 14)]
tube(b, P, 0.38, sides=10, uv_scale=(1, 1 / 3), flat_top=0.45, up_frame=True, cap_end=True, cap_start=True)
for x in (-1.6, 0, 1.6):
    tube(b, bezier((x, 0.4, -0.15 * x * x / 4), (x + 0.2, 0.2, 0.3), (x + 0.4, 0.05, 0.6), (x + 0.5, -0.05, 0.9), 6), 0.14, sides=6)
    tube(b, bezier((x, 0.4, -0.15 * x * x / 4), (x - 0.2, 0.2, -0.4), (x - 0.4, 0.05, -0.7), (x - 0.5, -0.05, -1.0), 6), 0.14, sides=6)
out("ng_bench", [(b, M_BARK)])

# ================================================================ NEST + MOON EGG (+ lit egg glow overlay)
n_ = MB()
for k in range(22):
    a0 = rng.uniform(0, 2 * math.pi); yy = rng.uniform(0.05, 0.6); r = 0.95 + 0.25 * math.sin(math.pi * yy / 0.6)
    P = [((r + 0.05 * math.sin(t * 7)) * math.sin(a0 + t * 2.4), yy + 0.1 * math.sin(t * 5 + k), (r + 0.05 * math.sin(t * 7)) * math.cos(a0 + t * 2.4)) for t in np.linspace(0, 1, 14)]
    tube(n_, P, 0.07, sides=5, uv_scale=(1, 1))
lathe(n_, [(0.05, 0.1), (0.9, 0.15), (1.1, 0.35)], 16)
out("ng_nest", [(n_, M_BARK)])
e_ = MB()
prof = [(0.001, 0), (0.32, 0.08), (0.5, 0.35), (0.52, 0.6), (0.42, 0.95), (0.22, 1.18), (0.001, 1.25)]
lathe(e_, prof, 24)
out("ng_egg", [(e_, M_EGG)])
e2 = MB()
for k in range(5):                      # glowing cracks wrapping the egg
    a = k * 1.25
    P = [(0.53 * math.sin(math.pi * (0.1 + 0.8 * t)) ** 0.9 * math.sin(a + 0.6 * math.sin(t * 9)), 0.1 + 1.0 * t, 0.53 * math.sin(math.pi * (0.1 + 0.8 * t)) ** 0.9 * math.cos(a + 0.6 * math.sin(t * 9))) for t in np.linspace(0, 1, 16)]
    tube(e2, P, 0.035, sides=4)
out("ng_egg_lit", [(e2, M_CYAN)])

# ================================================================ GALLERY FRAME (2.4 x 3.2 m portrait, root frame round a canvas; origin = bottom centre)
fr, cv = MB(), MB()
W_, H_ = 2.4, 3.2
cv.add([(-W_ / 2, 0.3, 0), (W_ / 2, 0.3, 0), (W_ / 2, 0.3 + H_, 0), (-W_ / 2, 0.3 + H_, 0)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])
outline = [(-W_ / 2 - 0.12, 0.18), (W_ / 2 + 0.12, 0.18), (W_ / 2 + 0.12, 0.42 + H_), (0, 0.65 + H_), (-W_ / 2 - 0.12, 0.42 + H_), (-W_ / 2 - 0.12, 0.18)]
for s in range(2):
    P = []
    for k in range(len(outline) - 1):
        for t in np.linspace(0, 1, 8, endpoint=False):
            x = outline[k][0] + (outline[k + 1][0] - outline[k][0]) * t; y = outline[k][1] + (outline[k + 1][1] - outline[k][1]) * t
            P.append((x + 0.04 * math.sin(len(P) * 0.9 + s * 2), y + 0.04 * math.cos(len(P) * 0.7 + s), 0.06 + 0.04 * s))
    P.append(P[0])
    tube(fr, P, 0.11 - 0.03 * s, sides=6, uv_scale=(1, 1 / 2), seed=s)
for k in range(4):
    frond(fr, np.array([W_ / 2 + 0.1, 0.42 + H_ - k * 0.2, 0.1]), (0.6, 0.3 - k * 0.3, 0.3), 0.6, 0.25, 0.4, 1, k)
out("ng_frame", [(fr, M_BARK), (cv, M_CANVAS)])
# (the frame's leaves use the bark material slot 1 -> give them the leaf look)

# ================================================================ FLOATING SEED LANTERN (gallery / sky): a glowing seed under a leafy parasol
f1, f2 = MB(), MB()
for k in range(7):
    a = k * 2 * math.pi / 7
    frond(f1, np.array([0, 0.25, 0]), (math.sin(a), 0.35, math.cos(a)), 0.7, 0.36, 0.35, 0, k)
ico(f2, (0, 0, 0), 0.22, 0, sub=2, squash=1.3)
out("ng_floatlamp", [(f1, M_LEAF), (f2, M_GOLDLIGHT)])

# ================================================================ MOON BELL on a root arch (origin = arch foot centre)
ar, bl, bg = MB(), MB(), MB()
for s in (-1, 1):
    P = bezier((s * 1.6, 0, 0), (s * 1.7, 2.5, 0), (s * 1.0, 4.4, 0), (0, 4.6, 0), 14)
    tube(ar, P, lambda t: 0.28 * (1 - 0.4 * t), sides=8, uv_scale=(1, 1 / 3), noise=0.15, seed=s + 2)
tube(ar, [(0, 4.55, 0), (0, 4.1, 0)], 0.05, sides=5)
prof = [(0.001, 2.55), (0.18, 2.6), (0.5, 3.0), (0.62, 3.6), (0.78, 3.95), (0.72, 4.0), (0.001, 4.1)]
prof = [(r, 4.1 - (y - 2.55) * 0 - (4.1 - y)) for r, y in prof]
lathe(bl, [(0.82, 2.65), (0.7, 2.75), (0.58, 3.2), (0.42, 3.75), (0.18, 4.05), (0.001, 4.12)], 24)
ico(bg, (0, 2.55, 0), 0.16, 0, sub=1)
out("ng_bell", [(ar, M_BARK), (bl, mat("ng_bellmetal", color=(0.55, 0.5, 0.75), rough=0.25, metal=0.8, emis_color=(0.12, 0.1, 0.25), emis_strength=1.0)), (bg, M_CYAN)])
br = MB(); lathe(br, [(0.86, 2.64), (0.72, 2.76), (0.6, 3.2), (0.44, 3.76), (0.2, 4.06), (0.001, 4.14)], 24)
out("ng_bell_lit", [(br, mat("ng_belllit", color=(0.6, 0.9, 1.0), emis_color=(0.55, 0.9, 1.0), emis_strength=1.0))])

# ================================================================ GLIDE RING (r 6 m): a hoop of twisted glow-vine with leaves
rg, rl = MB(), MB()
for s in range(3):
    P = [((6 + 0.25 * math.sin(a * 9 + s * 2)) * math.cos(a), (6 + 0.25 * math.sin(a * 9 + s * 2)) * math.sin(a), 0.25 * math.cos(a * 9 + s * 2)) for a in np.linspace(0, 2 * math.pi, 97)]
    tube(rg if s else rl, P, 0.16 if s else 0.22, sides=6, uv_scale=(1, 1 / 10))
out("ng_ring", [(rg, M_BARK), (rl, M_GLOWSTRIP)])

# ================================================================ BLOSSOM LIFT: the flower platform (r 4.2) + the updraft column (1 m tall, scaled in the MML)
pf, pe, pg = MB(), MB(), MB()
lathe(pf, [(0.001, 0.0), (2.0, 0.02), (3.9, -0.05), (4.15, -0.25), (3.6, -0.55), (1.0, -0.9), (0.2, -1.4)], 32, mi=0)
for k in range(11):
    a = k * 2 * math.pi / 11
    d = np.array([math.sin(a), 0.55, math.cos(a)])
    base = np.array([3.6 * math.sin(a), -0.2, 3.6 * math.cos(a)])
    side = np.array([math.cos(a), 0, -math.sin(a)])
    V, U = [], []
    for j in range(6):
        t = j / 5; w = 1.5 * math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.7
        p = base + d * 2.4 * t + np.array([0, 0.35 * t * t, 0])
        V += [p - side * w, p + side * w]; U += [(0, t), (1, t)]
    pe.add(V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(5)], U)
    P = [base + d * 2.4 * (j / 5) + np.array([0, 0.36 * (j / 5) ** 2 + 0.03, 0]) for j in range(6)]
    tube(pg, P, 0.06, sides=4)
for k in range(14):                    # glowing stamens in the middle
    a = k * 2.4; r = 0.4 + 0.08 * k
    tube(pg, [(r * math.sin(a), 0, r * math.cos(a)), (r * 1.1 * math.sin(a), 0.9 + 0.3 * math.sin(k), r * 1.1 * math.cos(a))], 0.03, sides=4)
    ico(pg, (r * 1.1 * math.sin(a), 0.95 + 0.3 * math.sin(k), r * 1.1 * math.cos(a)), 0.09, 0, sub=0)
out("ng_blossom", [(pf, M_RING), (pe, M_PETAL), (pg, M_PETAL_EDGE)])
up = MB()
for s in range(4):                       # spiralling ribbons of light (1 m tall unit, tiles by scale)
    a0 = s * math.pi / 2
    V, U = [], []
    for j in range(25):
        t = j / 24; a = a0 + t * math.pi * 1.0
        for w in (-0.12, 0.12):
            V.append((4.4 * math.sin(a + w), t, 4.4 * math.cos(a + w))); U.append((0.5 + w * 4, t * 2))
    up.add(V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(24)], U)
out("ng_updraft", [(up, M_GLOWSTRIP)])

# ================================================================ ROOST RUSH PERCH: a mushroom roost (cap top at y 1.35, r 1.9) + its lit cap
st, cp, gl = MB(), MB(), MB()
P = bezier((0, -4.6, 0), (0, -2.0, 0), (0.1, 0.5, 0), (0, 1.1, 0), 10)
tube(st, P, lambda t: 0.75 * (1.2 - 0.35 * t), sides=10, uv_scale=(1, 1 / 2), noise=0.1)
lathe(cp, [(0.5, 0.55), (1.6, 0.78), (2.0, 1.08), (1.92, 1.28), (1.2, 1.4), (0.001, 1.42)], 32)
lathe(gl, [(1.62, 0.76), (0.52, 0.53)], 32)
out("ng_perch", [(st, M_STEM), (cp, M_CAP), (gl, M_VIOLET)])
lc = MB(); lathe(lc, [(1.86, 1.01), (2.0, 1.16), (1.92, 1.31), (1.2, 1.375), (0.001, 1.395)], 32)
rim = MB(); tube(rim, [(2.05 * math.sin(a), 1.2, 2.05 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 49)], 0.09, sides=5)
out("ng_perch_lit", [(lc, mat("ng_perchlit", color=(0.3, 0.7, 0.8), emis_color=(0.3, 0.95, 1.0), emis_strength=0.65, rough=0.4)), (rim, M_CYAN)])

# ================================================================ FX
sp = MB()
for k in range(26):                    # spore burst: little glowing motes in a ball (scaled up + out in the game)
    d = rng.normal(0, 1, 3); d /= np.linalg.norm(d)
    ico(sp, d * rng.uniform(0.4, 1.0), rng.uniform(0.05, 0.11), 0, sub=0)
out("ng_spores", [(sp, M_CYAN)])
sp2 = MB()
for k in range(26):
    d = rng.normal(0, 1, 3); d /= np.linalg.norm(d)
    ico(sp2, d * rng.uniform(0.4, 1.0), rng.uniform(0.05, 0.11), 0, sub=0)
out("ng_spores_v", [(sp2, M_PINK)])
wv = MB()                              # a flat glowing ring wave (r 1, scaled)
V, U = [], []
for a in np.linspace(0, 2 * math.pi, 65):
    V += [(0.86 * math.sin(a), 0, 0.86 * math.cos(a)), (math.sin(a), 0, math.cos(a))]; U += [(0.15, a), (0.85, a)]
wv.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(64)], U)
out("ng_wave", [(wv, M_GLOWSTRIP)])
ff = MB()                              # a firefly swarm: motes spread through a 6 m cloud
for k in range(40):
    p = rng.normal(0, 1, 3) * np.array([3, 1.2, 3])
    ico(ff, p, 0.06, 0, sub=0)
out("ng_fireflies", [(ff, mat("ng_firefly", color=(0.8, 0.9, 0.4), emis_color=(0.85, 1.0, 0.45), emis_strength=0.9))])
ff2 = MB()
for k in range(40):
    p = rng.normal(0, 1, 3) * np.array([3, 1.2, 3])
    ico(ff2, p, 0.06, 0, sub=0)
out("ng_fireflies_b", [(ff2, M_CYAN)])
# a glowing moth: body + one wing (the game mirrors the wing and flaps both)
mbd, mw = MB(), MB()
tube(mbd, [(0, 0, -0.18), (0, 0.01, 0), (0, 0, 0.2)], lambda t: 0.05 * math.sin(math.pi * (0.1 + 0.8 * t)) + 0.01, sides=6, cap_end=True, cap_start=True)
out("ng_moth_body", [(mbd, M_CAP)])
V = [(0, 0, 0.08), (0.35, 0.02, 0.25), (0.55, 0, 0.05), (0.42, 0, -0.18), (0.05, 0, -0.08)]
mw.add(V, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], [(0, 0.5), (0.6, 1), (1, 0.5), (0.7, 0), (0.1, 0.4)])
out("ng_moth_wing", [(mw, M_VIOSTRIP)])
# a shooting star streak (1 unit long along +z)
ss = MB()
tube(ss, [(0, 0, 0), (0, 0, 0.5), (0, 0, 1)], lambda t: 0.012 + 0.03 * t, sides=5, cap_end=True, cap_start=True)
ico(ss, (0, 0, 1), 0.06, 0, sub=1)
out("ng_star", [(ss, mat("ng_starglow", color=(0.8, 0.85, 1), emis_color=(0.85, 0.9, 1.0), emis_strength=1.0))])

# ================================================================ GLOW POOL (plaza): stone rim + water disc (r 4)
pr, pw = MB(), MB()
for k in range(26):
    a = k * 2 * math.pi / 26 + rng.uniform(-0.05, 0.05); r = 4.1 + rng.uniform(-0.15, 0.15)
    s_ = rng.uniform(0.45, 0.75)
    m = MB(); ico(m, (0, 0, 0), 1, 0, sub=1)
    V = np.concatenate(m.v) * np.array([s_, s_ * 0.6, s_ * 0.8])
    pr.add(V + np.array([r * math.sin(a), 0.05, r * math.cos(a)]), m.f, np.concatenate(m.uv) + rng.random(2))
lathe(pw, [(0.001, 0.05), (4.0, 0.05)], 32)
out("ng_pool", [(pr, M_STONE), (pw, M_WATER)])

# ================================================================ FIRE PIT (Roost): stone ring + flame cards + embers
pr, f1, f2 = MB(), MB(), MB()
for k in range(14):
    a = k * 2 * math.pi / 14; m = MB(); ico(m, (0, 0, 0), 1, 0, sub=1)
    V = np.concatenate(m.v) * np.array([0.38, 0.3, 0.3])
    pr.add(V + np.array([1.3 * math.sin(a), 0.2, 1.3 * math.cos(a)]), m.f, np.concatenate(m.uv))
for k in range(5):                     # flame tongues: crossed curved cards
    a = k * math.pi / 5
    s = np.array([math.cos(a), 0, math.sin(a)])
    for (mbx, sc) in ((f1, 1.0), (f2, 0.6)):
        V, U = [], []
        for j in range(7):
            t = j / 6; w = 0.55 * sc * math.sin(math.pi * (0.1 + 0.9 * t)) ** 0.6 * (1 - t)
            p = np.array([0.1 * math.sin(t * 6 + k), 0.15 + 1.6 * sc * t, 0.1 * math.cos(t * 5 + k)])
            V += [p - s * w, p + s * w]; U += [(0, t), (1, t)]
        mbx.add(V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(6)], U)
for k in range(6):
    tube(pr, [(-0.8 + 0.3 * k, 0.15, -0.5 + 0.2 * k), (0.8 - 0.2 * k, 0.25, 0.5 - 0.2 * k)], 0.1, sides=6)
out("ng_firepit", [(pr, M_STONE), (f1, M_FIRE), (f2, M_FIRE2)])

# ================================================================ HAMMOCK between two posts (4 m)
hm = MB()
for s in (-2.2, 2.2):
    tube(hm, [(s, -0.3, 0), (s, 2.2, 0)], 0.16, sides=7, cap_end=True)
V, U = [], []
for j in range(13):
    t = j / 12; x = -1.9 + 3.8 * t; y = 1.5 - 0.7 * math.sin(math.pi * t)
    for w in (-0.55, 0.55):
        V.append((x, y + 0.08 * (abs(w) > 0.5) * math.sin(math.pi * t), w * (0.6 + 0.4 * math.sin(math.pi * t)))); U.append((t * 3, w + 0.5))
hm.add(V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(12)], U, 1)
hm.add(V, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(12)], U, 1)
for s in (-1, 1):
    tube(hm, [(s * 2.2, 2.0, 0), (s * 1.9, 1.5, 0)], 0.03, sides=4, mi=2)
hm_o = hm.build("ng_hammock", [M_BARK, mat("ng_cloth", color=(0.25, 0.14, 0.4), rough=0.9, emis_color=(0.05, 0.02, 0.1), emis_strength=1.0, double=True), M_ROPE])
export([hm_o], "ng_hammock"); clear_scene()

# ================================================================ STRING LIGHTS (one 10 m catenary span, warm bulbs)
sl, sb = MB(), MB()
P = [(x, -1.2 * (1 - (x / 5) ** 2), 0) for x in np.linspace(-5, 5, 21)]
tube(sl, P, 0.02, sides=4)
for k in range(1, 20, 2):
    ico(sb, np.array(P[k]) - np.array([0, 0.12, 0]), 0.09, 0, sub=1, squash=1.3)
out("ng_stringlights", [(sl, M_ROPE), (sb, M_GOLDLIGHT)])

# ================================================================ THE ROOST (treehouse deck ring at y 112) + 4 cabins + struts + railing
RY = FL["roost"]; R0, R1 = L["ROOST_R"]
deck, struts, cabins, roofs, glow = MB(), MB(), MB(), MB(), MB()
plank_ring(deck, RY, R0, R1, 0, 360, thick=0.5, n=128)
# struts: diagonal beams from the trunk under the deck
for k in range(16):
    a = math.radians(k * 22.5 + 11)
    for (r_out, y_low) in ((R1 - 1.5, RY - 11), (R0 + 7, RY - 6)):
        p0 = (rb(y_low) * 0.92 * math.sin(a), y_low, rb(y_low) * 0.92 * math.cos(a)); p1 = (r_out * math.sin(a), RY - 0.45, r_out * math.cos(a))
        tube(struts, [p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 0.4, (p0[2] + p1[2]) / 2), p1], 0.38, sides=7, uv_scale=(1, 1 / 4), noise=0.1, seed=k)
# the railing (posts + two twisted rails) along the outer rim, open at the landing gaps
GAPS = [(17, 16), (41, 14), (130, 12), (220, 12), (310, 12)]          # (centre angle, width deg): b9 landing, lift 4, three glide-off points
def in_gap(a):
    return any(abs(((a - c + 180) % 360) - 180) < w / 2 for c, w in GAPS)
segs = []; cur = []
for a in np.arange(0, 360, 1.5):
    if in_gap(a):
        if cur: segs.append(cur); cur = []
    else:
        cur.append(a)
if cur: segs.append(cur)
if len(segs) > 1 and segs[0][0] == 0 and segs[-1][-1] >= 358:
    segs[0] = [a - 360 for a in segs[-1]] + segs[0]; segs.pop()
RAIL_SEGS = []
for sg in segs:
    for h, rad in ((1.15, 0.13), (0.65, 0.09)):
        P = [((R1 - 0.3) * math.sin(math.radians(a)), RY + h + 0.04 * math.sin(a * 0.4), (R1 - 0.3) * math.cos(math.radians(a))) for a in sg]
        tube(struts, P, rad, sides=6, uv_scale=(1, 1 / 3), noise=0.15, cap_start=True)
    for a in sg[::4]:
        tube(struts, [((R1 - 0.3) * math.sin(math.radians(a)), RY - 0.3, (R1 - 0.3) * math.cos(math.radians(a))), ((R1 - 0.3) * math.sin(math.radians(a)), RY + 1.3, (R1 - 0.3) * math.cos(math.radians(a)))], 0.14, sides=6, cap_end=True)
    RAIL_SEGS.append([round(sg[0], 1), round(sg[-1], 1)])


def cabin(cx, cz, face_deg, rad=4.2, h=3.4):
    """a round hut: plank wall with a doorway facing the trunk-side path + two windows; a drooping leaf-shingle roof"""
    fa = math.radians(face_deg)
    n = 40
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = 2 * math.pi * (i + 1) / n; am = (a0 + a1) / 2
        rel = (am - fa + math.pi) % (2 * math.pi) - math.pi
        door = abs(rel) < 0.2
        win = abs(abs(rel) - 1.7) < 0.14
        for (y0, y1) in ([(2.35, h)] if door else ([(0, 1.0), (2.0, h)] if win else [(0, h)])):
            V = [(cx + rad * math.sin(a0), RY + y0, cz + rad * math.cos(a0)), (cx + rad * math.sin(a1), RY + y0, cz + rad * math.cos(a1)),
                 (cx + rad * math.sin(a1), RY + y1, cz + rad * math.cos(a1)), (cx + rad * math.sin(a0), RY + y1, cz + rad * math.cos(a0))]
            U = [(a0 * rad / 3, y0 / 3), (a1 * rad / 3, y0 / 3), (a1 * rad / 3, y1 / 3), (a0 * rad / 3, y1 / 3)]
            cabins.add(V, [(0, 1, 2, 3), (3, 2, 1, 0)], U)
        if win:
            ico(glow, (cx + (rad - 0.6) * math.sin(am), RY + 1.5, cz + (rad - 0.6) * math.cos(am)), 0.2, 0, sub=1)
    # roof: a giant mushroom cap with glowing gills and spots
    capr = rad + 1.8
    m = MB(); lathe(m, [(0.3, -0.1), (capr * 0.95, -0.35), (capr, -0.05), (capr * 0.9, 0.9), (capr * 0.6, 2.2), (capr * 0.25, 2.9), (0.001, 3.05)], 36)
    roofs.add(np.concatenate(m.v) + np.array([cx, RY + h + 0.2, cz]), m.f, np.concatenate(m.uv), 0)
    m = MB(); lathe(m, [(capr * 0.96, -0.33), (0.4, -0.12)], 36)
    glow.add(np.concatenate(m.v) + np.array([cx, RY + h + 0.17, cz]), m.f, np.concatenate(m.uv), 1)
    for k in range(22):
        a = rng.uniform(0, 2 * math.pi); u = rng.uniform(0.1, 0.85)
        prof_r = [capr, capr * 0.9, capr * 0.6, capr * 0.25]; prof_y = [-0.05, 0.9, 2.2, 2.9]
        rr = np.interp(u, [0, 0.33, 0.66, 1], prof_r); yy = np.interp(u, [0, 0.33, 0.66, 1], prof_y)
        ico(glow, (cx + (rr + 0.02) * math.sin(a), RY + h + 0.2 + yy + 0.05, cz + (rr + 0.02) * math.cos(a)), rng.uniform(0.12, 0.3), 2, sub=1, squash=0.5)
    for k in range(5):                    # roof posts
        a = 2 * math.pi * k / 5 + 0.3
        tube(struts, [(cx + (rad + 0.2) * math.sin(a), RY, cz + (rad + 0.2) * math.cos(a)), (cx + (rad + 0.2) * math.sin(a), RY + h + 0.4, cz + (rad + 0.2) * math.cos(a))], 0.16, sides=6, cap_end=True)


CABINS = []
for k, a in enumerate([45, 135, 225, 315]):
    rr = (R0 + R1) / 2 + 3.5
    cx, cz = polar(a, rr)
    cabin(cx, cz, (a + 180) % 360)
    CABINS.append({"x": round(cx, 2), "z": round(cz, 2), "a": a})
o = [deck.build("ng_roost_deck", [M_WOOD]), struts.build("ng_roost_struts", [M_BARK]), cabins.build("ng_roost_cabins", [M_WOOD]),
     roofs.build("ng_roost_roofs", [M_CAP]), glow.build("ng_roost_glow", [M_GOLDLIGHT, M_VIOLET, M_CYAN])]
export(o, "ng_roost"); clear_scene()
INFO["roost"] = {"cabins": CABINS, "rail_segs": RAIL_SEGS, "gaps": GAPS, "y": RY, "r": [R0, R1]}

# collider: the deck annulus + cabin walls (door gaps)
cb = MB()
ths = np.linspace(0, 2 * np.pi, 65)
V = [(r * math.sin(t), RY - 0.03, r * math.cos(t)) for t in ths for r in (R0 - 0.5, R1)]
cb.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(64)])
V = [(r * math.sin(t), RY - 0.5, r * math.cos(t)) for t in ths for r in (R0 - 0.5, R1)]
cb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(64)])
for c in CABINS:
    fa = math.radians((c["a"] + 180) % 360)
    for i in range(20):
        a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
        rel = ((a0 + a1) / 2 - fa + math.pi) % (2 * math.pi) - math.pi
        if abs(rel) < 0.24:
            continue
        V = [(c["x"] + 4.2 * math.sin(a0), RY, c["z"] + 4.2 * math.cos(a0)), (c["x"] + 4.2 * math.sin(a1), RY, c["z"] + 4.2 * math.cos(a1)),
             (c["x"] + 4.2 * math.sin(a1), RY + 3.4, c["z"] + 4.2 * math.cos(a1)), (c["x"] + 4.2 * math.sin(a0), RY + 3.4, c["z"] + 4.2 * math.cos(a0))]
        cb.add(V, [(0, 1, 2, 3), (3, 2, 1, 0)])
export([cb.build("ng_roost_col", [M_COL], smooth=False)], "ng_roost_col"); clear_scene()

# ================================================================ BALCONIES (nursery + gallery): plank platforms outside the doors, reaching the next lift
BALC = []
for bal in L["route"]["balconies"]:
    a = bal["a"] % 360; y = bal["y"]
    nxt = [l for l in L["route"]["lifts"] if abs(l["y0"] - y) < 0.1][0]
    la = nxt["a"] % 360
    a0, a1 = a - 14, la + 6
    if a1 < a0: a1 += 360
    r_in = rb(y) * 0.8
    r_out = math.hypot(nxt["x"], nxt["z"]) - 3.6
    mb = MB(); sb = MB()
    plank_ring(mb, y, r_in, r_out, a0, a1, thick=0.45, n=40)
    segs_ = [a for a in np.arange(a0, a1 + 0.1, 1.5) if abs(a - la) > 6]
    P = [((r_out - 0.25) * math.sin(math.radians(q)), y + 1.1, (r_out - 0.25) * math.cos(math.radians(q))) for q in segs_ if q < la - 6]
    if len(P) > 2: tube(sb, P, 0.12, sides=6, cap_start=True)
    for q in segs_[::5]:
        if q < la - 6:
            tube(sb, [((r_out - 0.25) * math.sin(math.radians(q)), y - 0.3, (r_out - 0.25) * math.cos(math.radians(q))), ((r_out - 0.25) * math.sin(math.radians(q)), y + 1.25, (r_out - 0.25) * math.cos(math.radians(q)))], 0.13, sides=6, cap_end=True)
    for q in np.linspace(a0 + 4, a1 - 4, 4):
        aa = math.radians(q)
        tube(sb, [(rb(y - 9) * 0.92 * math.sin(aa), y - 9, rb(y - 9) * 0.92 * math.cos(aa)), (r_out * 0.95 * math.sin(aa), y - 0.4, r_out * 0.95 * math.cos(aa))], 0.32, sides=7, noise=0.1)
    export([mb.build("bal_" + bal["name"], [M_WOOD]), sb.build("bals_" + bal["name"], [M_BARK])], "ng_balcony_" + bal["name"]); clear_scene()
    cc = MB(); ths = np.linspace(math.radians(a0), math.radians(a1), 17)
    V = [(r * math.sin(t), y - 0.03, r * math.cos(t)) for t in ths for r in (r_in, r_out)]
    cc.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(16)])
    export([cc.build("balc_" + bal["name"], [M_COL], smooth=False)], "ng_balcony_" + bal["name"] + "_col"); clear_scene()
    BALC.append({"name": bal["name"], "a0": a0, "a1": a1, "r_in": round(r_in, 2), "r_out": round(r_out, 2), "y": y, "lift_a": la})
INFO["balconies"] = BALC
json.dump(INFO, open("/home/claude/ng/props.json", "w"), indent=1)

# ================================================================ CREW MARKS (a glowing ring under each player) + CREW BEACONS (crystal towers on the terrace)
CREWC = {"red": (1.0, 0.24, 0.3), "teal": (0.2, 0.92, 0.86), "mustard": (1.0, 0.76, 0.22), "cream": (1.0, 0.93, 0.78)}
for c, col in CREWC.items():
    m = mat("ng_crew_" + c, color=tuple(v * 0.6 for v in col), emis_color=col, emis_strength=0.85, rough=0.4, double=True)
    mk = MB(); V, U = [], []
    for a in np.linspace(0, 2 * math.pi, 41):
        V += [(0.62 * math.sin(a), 0, 0.62 * math.cos(a)), (0.82 * math.sin(a), 0, 0.82 * math.cos(a))]; U += [(0, 0), (1, 1)]
    mk.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(40)], U)
    for k in range(4):            # four little leaf-points round the ring
        a = k * math.pi / 2 + math.pi / 4
        mk.add([(0.78 * math.sin(a - 0.12), 0, 0.78 * math.cos(a - 0.12)), (1.05 * math.sin(a), 0, 1.05 * math.cos(a)), (0.78 * math.sin(a + 0.12), 0, 0.78 * math.cos(a + 0.12))], [(0, 1, 2)], [(0, 0), (1, 1), (0, 1)])
    out("ng_mark_" + c, [(mk, m)])
    bc = MB(); rq = np.random.default_rng(len(c))
    for k in range(7):
        d = rq.normal(0, 1, 3); d[1] = abs(d[1]) * 3 + 1.5; d /= np.linalg.norm(d)
        L_ = (5.5 if k == 0 else rq.uniform(2, 3.6)); w = L_ * 0.16
        base = rq.normal(0, 0.5, 3) * np.array([1, 0, 1]) if k else np.zeros(3)
        if k == 0: d = np.array([0, 1.0, 0])
        side = np.cross(d, [0, 1, 0.01]); side /= np.linalg.norm(side); s2 = np.cross(d, side)
        V = []
        for (off, sc) in [(0, 1.0), (0.8, 1.0), (1.0, 0.0)]:
            for h in range(6):
                a = h * math.pi / 3; V.append(base + d * L_ * off + (side * math.cos(a) + s2 * math.sin(a)) * w * sc)
        bc.add(V, [(r * 6 + h, r * 6 + (h + 1) % 6, (r + 1) * 6 + (h + 1) % 6, (r + 1) * 6 + h) for r in range(2) for h in range(6)])
    out("ng_beacon_" + c, [(bc, m)])
