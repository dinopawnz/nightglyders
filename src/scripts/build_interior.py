"""inside the trunk: tree-ring floors, the shaft (guide roots, railings), the seed-pod elevator, call posts, 3D words"""
from veg import *

reset()
rng = np.random.default_rng(91)
FL = L["FLOORS"]
M_RING = mat("ng_ringfloor", "ng_rings_c.jpg", "ng_rings_n.jpg", "ng_rings_e.jpg", rough=0.8)
M_BARK = mat("ng_bark", "ng_bark_c.jpg", "ng_bark_n.jpg", "ng_bark_e.jpg", rough=0.9, nstrength=1.4)
M_VEIN = mat("ng_vein", color=(0.02, 0.05, 0.08), emis="ng_glow_cyan.jpg", rough=0.4)
M_SEED = mat("ng_seedglow", color=(0.2, 0.12, 0.35), emis_color=(0.42, 0.3, 0.8), emis_strength=0.8, rough=0.3)
M_SEED_LIT = mat("ng_seedlit", color=(0.6, 0.9, 1.0), emis_color=(0.5, 1.0, 1.0), emis_strength=1.0, rough=0.3)
M_POD_SKIN = mat("ng_podskin", color=(0.09, 0.06, 0.12), rough=0.6, emis_color=(0.06, 0.03, 0.12), emis_strength=1.0)
M_GOLD = mat("ng_word", color=(0.8, 0.6, 0.3), emis_color=(1.0, 0.78, 0.42), emis_strength=0.75, rough=0.35, metal=0.6)
M_WORD_SIDE = mat("ng_word_side", color=(0.08, 0.05, 0.12), rough=0.6, emis_color=(0.12, 0.05, 0.25), emis_strength=1.0)
M_COL = mat("ng_col", color=(1, 0, 1))
HOLE = 3.25
SHAFT_TOP, SHAFT_BOT = 168.0, FL["cave"]
INFO = {"floors": {}, "rails": {}, "callposts": {}}


def disc(mb, y, r_out, r_in, thick, mi_top, mi_side, tex_r=None, n=96):
    tex_r = tex_r or r_out
    ths = np.linspace(0, 2 * np.pi, n + 1)
    V, U, F = [], [], []
    for th in ths:
        for rr, yy in ((r_in, y), (r_out, y)):
            p = (rr * math.sin(th), yy, rr * math.cos(th)); V.append(p); U.append((p[0] / (2 * tex_r) + 0.5, p[2] / (2 * tex_r) + 0.5))
    mb.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], U, mi_top)
    # underside
    V = [(rr * math.sin(th), y - thick, rr * math.cos(th)) for th in ths for rr in (r_in, r_out)]
    mb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], [(v[0] / 8, v[2] / 8) for v in V], mi_side)
    # the lip round the hole
    V = []
    for th in ths:
        V += [(r_in * math.sin(th), y, r_in * math.cos(th)), (r_in * math.sin(th), y - thick, r_in * math.cos(th))]
    mb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], [(i * 0.1, (i % 2) * 0.3) for i in range(len(V))], mi_side)


def rail(mb, y, r, gate_a, gate_w, posts=12):
    """a twisted-root railing round the shaft, open at the gate"""
    a0 = math.radians(gate_a + gate_w / 2); a1 = math.radians(gate_a + 360 - gate_w / 2)
    for strand, (h, rad) in enumerate([(1.05, 0.16), (0.62, 0.11)]):
        P = [(r * math.sin(a), y + h + 0.05 * math.sin(a * 11 + strand), r * math.cos(a)) for a in np.linspace(a0, a1, 70)]
        tube(mb, P, rad, sides=6, uv_scale=(1, 1 / 3), noise=0.2, seed=strand, cap_start=True)
    for k in range(posts + 1):
        a = a0 + (a1 - a0) * k / posts
        P = [((r + 0.04 * math.sin(t * 9 + k)) * math.sin(a + 0.05 * t), y - 0.3 + t * 1.5, (r + 0.04 * math.sin(t * 9 + k)) * math.cos(a + 0.05 * t)) for t in np.linspace(0, 1, 6)]
        tube(mb, P, lambda t: 0.2 * (1 - 0.4 * t), sides=6, uv_scale=(1, 1 / 3), seed=k)


def callpost():
    """a root post with a glowing seed on top (the call button), modelled at the origin"""
    mb = MB(); gl = MB()
    for k in range(3):
        a = k * 2.1
        P = [(0.22 * math.sin(a + t * 3), t * 1.25, 0.22 * math.cos(a + t * 3)) for t in np.linspace(0, 1, 10)]
        tube(mb, P, lambda t: 0.13 * (1 - 0.3 * t), sides=6, uv_scale=(1, 1 / 2), seed=k, cap_start=True)
    for k in range(5):        # a cup of small leaves round the seed
        a = k * 2 * math.pi / 5
        frond(mb, np.array([0, 1.22, 0]), (math.sin(a), 0.9, math.cos(a)), 0.35, 0.18, 0.4, 1, k)
    ico(gl, (0, 1.42, 0), 0.2, 0, sub=2, squash=1.25)
    return mb, gl


# ================================================================ floors + shaft
mb = MB()
rails = MB()
for name in ["roots", "nursery", "gallery", "roost", "crown"]:
    y = FL[name]
    r_out = ri(y - 1.2) + 0.35
    disc(mb, y, r_out, HOLE, 1.2, 0, 1, tex_r=r_out)
    rail(rails, y, HOLE + 0.25, 0, 52)
    INFO["floors"][name] = {"y": y, "r": round(r_out, 2)}
# the shaft's three glowing guide roots, from the cave floor to the crown
gr = MB()
for k, a in enumerate([70, 180, 290]):
    P = [((HOLE - 0.15) * math.sin(math.radians(a) + 0.02 * math.sin(y * 0.1)), y, (HOLE - 0.15) * math.cos(math.radians(a) + 0.02 * math.sin(y * 0.1))) for y in np.arange(SHAFT_BOT - 1, SHAFT_TOP + 1.5, 2.0)]
    tube(gr, P, 0.38, sides=7, uv_scale=(1, 1 / 6), noise=0.15, seed=k, cap_end=True, cap_start=True)
    P2 = [(p[0] * 0.93, p[1], p[2] * 0.93) for p in P]
    tube(gr, P2, 0.1, sides=4, uv_scale=(1, 1 / 30), mi=1, seed=k)
# root ribs climbing the inside walls of the hollow (they part round every door and window), glowing veins on every other one
OPEN = L["OPENINGS"]
def blocked(a_deg, y):
    for o in OPEN:
        d = abs(((a_deg - o[1] + 180) % 360) - 180) * math.pi / 180 * ri(y)
        if o[0] == "door" and o[2] - 1 < y < o[3] + 1.5 and d < o[4] + 1.2: return True
        if o[0] == "win" and abs(y - o[2]) < o[3] + 1 and d < o[3] + 1.2: return True
    return False
ribs = MB()
for k in range(16):
    a0 = k * 22.5 + 7
    seg = []
    for y in np.arange(-0.5, 169.5, 1.5):
        a = a0 + 9 * math.sin(y / 23 + k)
        if blocked(a, y) or any(abs(y - fy) < 1.3 for fy in (40, 76, 112, 168)):
            if len(seg) > 3:
                tube(ribs, seg, lambda t: 0.75 + 0.25 * math.sin(t * 7 + k), sides=8, uv_scale=(1, 1 / 6), noise=0.18, seed=k, cap_end=True, cap_start=True)
                if k % 2 == 0:
                    tube(ribs, [(p[0] * 0.94, p[1], p[2] * 0.94) for p in seg], 0.12, sides=4, uv_scale=(1, 1 / 30), mi=1, seed=k)
            seg = []; continue
        r = ri(y) - 0.35
        seg.append((r * math.sin(math.radians(a)), y, r * math.cos(math.radians(a))))
    if len(seg) > 3:
        tube(ribs, seg, lambda t: 0.75 + 0.25 * math.sin(t * 7 + k), sides=8, uv_scale=(1, 1 / 6), noise=0.18, seed=k, cap_end=True, cap_start=True)
        if k % 2 == 0:
            tube(ribs, [(p[0] * 0.94, p[1], p[2] * 0.94) for p in seg], 0.12, sides=4, uv_scale=(1, 1 / 30), mi=1, seed=k)
fl = mb.build("ng_floors", [M_RING, M_BARK]); rl = rails.build("ng_rails", [M_BARK]); g = gr.build("ng_shaftroots", [M_BARK, M_VEIN])
rb_ = ribs.build("ng_innerribs", [M_BARK, M_VEIN])
export([rb_], "ng_innerribs"); bpy.data.objects.remove(rb_, do_unlink=True)
export([fl, rl, g], "ng_floors")
clear_scene()
cb = MB()
for name in ["roots", "nursery", "gallery", "roost", "crown"]:
    y = FL[name]; r_out = ri(y - 1.2) + 0.35
    ths = np.linspace(0, 2 * np.pi, 33)
    V = [(rr * math.sin(th), y - 0.05, rr * math.cos(th)) for th in ths for rr in (HOLE, r_out)]
    cb.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(32)])
    V = [(rr * math.sin(th), y - 1.2, rr * math.cos(th)) for th in ths for rr in (HOLE, r_out)]
    cb.add(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(32)])
export([cb.build("ng_floors_col", [M_COL], smooth=False)], "ng_floors_col")

# ================================================================ the seed-pod cab (origin = its floor centre)
clear_scene()
POD_R, POD_H = 2.75, 4.6
pod = MB(); podg = MB()
disc(pod, 0, POD_R, 0.0001, 0.45, 0, 1, tex_r=POD_R, n=48)
for k in range(10):
    a = math.radians(18 + 36 * k)
    if abs(((math.degrees(a) + 180) % 360) - 180) < 30:      # the doorway (front, +z)
        continue
    P = []
    for t in np.linspace(0, 1, 18):
        ph = math.pi * t
        r = POD_R * (0.98 * math.sin(ph) ** 0.8) + 0.1
        yy = -0.9 + (POD_H + 1.6) * (1 - math.cos(ph)) / 2
        P.append((r * math.sin(a + 0.25 * t), yy, r * math.cos(a + 0.25 * t)))
    tube(pod, P, lambda t: 0.16 + 0.1 * math.sin(math.pi * t), sides=7, uv_scale=(1, 1 / 3), noise=0.1, seed=k, mi=1)
# the woven rim rings
for yy, rr in ((1.15, POD_R * 0.98), (2.6, POD_R * 0.97)):
    P = [(rr * math.sin(a), yy, rr * math.cos(a)) for a in np.linspace(math.radians(32), math.radians(328), 40)]
    tube(pod, P, 0.11, sides=6, uv_scale=(1, 1 / 3), mi=1, cap_start=True)
# the glowing seed in the crown of the pod + a glow tail underneath
ico(podg, (0, POD_H + 0.3, 0), 0.55, 0, sub=2, squash=1.3)
for k in range(6):
    a = k * math.pi / 3
    ico(podg, (0.5 * math.sin(a), -0.75, 0.5 * math.cos(a)), 0.16, 0, sub=1)
ico(podg, (0, -1.15, 0), 0.32, 0, sub=2, squash=1.6)
# the button panel: a root lectern at the back with six glowing seeds
for k in range(3):
    P = [(-0.85 + 0.85 * k + 0.08 * math.sin(k * 2 + t * 4), t * 2.45, -POD_R + 0.5 + 0.08 * math.cos(k * 2 + t * 4)) for t in np.linspace(0, 1, 8)]
    tube(pod, P, 0.08, sides=5, uv_scale=(1, 1), mi=1, seed=k, cap_start=True)
BTN = []
for k in range(6):                     # one row per stop: cave at the bottom, crown at the top
    bx, by = -0.62, 0.9 + k * 0.25
    ico(podg, (bx, by, -POD_R + 0.62), 0.075, 0, sub=1)
    BTN.append([bx, round(by, 3), -POD_R + 0.62])
# the lectern board behind the buttons
tube(pod, [(-0.85, 0.75, -POD_R + 0.5), (0.85, 0.75, -POD_R + 0.5)], 0.06, sides=5, mi=1, cap_end=True, cap_start=True)
tube(pod, [(-0.85, 2.4, -POD_R + 0.5), (0.85, 2.4, -POD_R + 0.5)], 0.06, sides=5, mi=1, cap_end=True, cap_start=True)
INFO["pod"] = {"r": POD_R, "h": POD_H, "buttons": BTN}
export([pod.build("ng_pod", [M_RING, M_BARK]), podg.build("ng_pod_glow", [M_SEED])], "ng_pod")

# call post (+ its lit seed)
clear_scene()
cp, cg = callpost()
export([cp.build("ng_callpost", [M_BARK, mat("ng_leaf", "ng_leaf_c.png", None, "ng_leaf_e.jpg", rough=0.6, alpha="clip", double=True)]), cg.build("ng_callseed", [M_SEED])], "ng_callpost")
clear_scene()
lg = MB(); ico(lg, (0, 1.42, 0), 0.27, 0, sub=2, squash=1.25)
export([lg.build("ng_callseed_lit", [M_SEED_LIT])], "ng_callpost_lit")


# ================================================================ 3D WORDS (carved, gold-lit; centred, 1 m cap height)
def word(text, name, font="fonts/CinzelDecorative-Bold.ttf", size=1.0, depth=0.12, mat_front=M_GOLD):
    clear_scene()
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.font = bpy.data.fonts.load("/home/claude/ng/" + font, check_existing=True)
    cu.size = size; cu.extrude = depth; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.resolution_u = 2; cu.bevel_depth = 0.01; cu.bevel_resolution = 0
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    # stand it up: text lies in Blender XY -> rotate so it faces MML +z (Blender -Y)
    ob.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.clear(); ob.data.materials.append(mat_front); ob.data.materials.append(M_WORD_SIDE)
    # side faces get the dark material
    for p in ob.data.polygons:
        n = p.normal
        p.material_index = 0 if n.z > 0.7 else 1
    export([ob], name)


WORDS = {
    "wd_title": ("NightGlyders", "fonts/CinzelDecorative-Bold.ttf"),
    "wd_cave": ("The Hollow", None), "wd_roots": ("Root Hall", None), "wd_nursery": ("Moon Nursery", None),
    "wd_gallery": ("Lantern Gallery", None), "wd_roost": ("The Roost", None), "wd_crown": ("The Crown", None),
    "wd_roostrush": ("Roost Rush", "fonts/CinzelDecorative-Bold.ttf"),
    "wd_dance": ("Glyde!", None), "wd_find": ("Find a Roost!", None), "wd_drop": ("Drop!", None), "wd_round": ("Round", None),
    "wd_ready": ("Get Ready", None), "wd_wins": ("Wins!", None), "wd_last": ("Last Glyders", None), "wd_out": ("Out", None),
    "wd_red": ("Red", None), "wd_teal": ("Teal", None), "wd_mustard": ("Mustard", None), "wd_cream": ("Cream", None),
    "wd_crews": ("Pick your crew", None), "wd_draw": ("Nobody Roosted", None), "wd_safe": ("Safe!", None),
}
for k, (txt, font) in WORDS.items():
    word(txt, k, font=font or "fonts/CinzelDecorative-Bold.ttf")
for d in range(10):
    word(str(d), "wd_d%d" % d, font="fonts/CinzelDecorative-Bold.ttf")
json.dump(INFO, open("/home/claude/ng/interior.json", "w"))
