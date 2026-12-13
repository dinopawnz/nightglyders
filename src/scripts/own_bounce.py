"""v11e BOUNCE MUSHROOMS - something fun on the Hearth and Village decks (the owner: "there isnt much to do on the 2nd and 3rd
floors").  On each deck a GIANT MUSHROOM TOWER (own_btower_v at the Hearth: violet caps; own_btower_t at the Village: teal):
  1. a springy BOUNCE MUSHROOM on the deck: hop on, it squashes, then springs 8.35 m up on a stretching stem -> step onto
  2. the big BRACKET-FUNGUS SHELF half way up the tower (9 m) -> a second bounce mushroom sits on the shelf -> it springs you to
  3. the SECRET LOOKOUT, the tower's flat top cap (18 m), rimmed with little glowing mushrooms; a GLOW SEED sits on a stump in
     the middle - touch it and it chimes and tells you "You found it!" (only you see that).  Then jump off and glide down.
The moving caps, the seed and the signs are placed by the page (world2.js, D.BNC); everything here is modelled in Blender.
Tower frame: tower axis at the origin, the deck at y 0, the first bounce mushroom on +z (the side facing the deck's doorway).
  bvenv/bin/python own_bounce.py        -> meshy/v3: own_btower_v/_t (+ own_btower_col), own_bsh_base, own_bsh_stem,
                                            own_bsh_cap_v/_t, own_bseed;  own_bounce.json (placement + numbers for the page)"""
import sys, math, json
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
import bpy, bmesh
from shapely.geometry import Point, Polygon
import own_props as OP
from own_props import obj, reset, V3, box, lathe, slab_xy, tube
import own_kit as KIT
from own_lib import Geo, MATS, write_visual, write_col, ColMesh
from own_poly import prism, orient_closed

V3D = "/home/claude/ng/meshy/v3/"
S_Y, L_Y, CAP_TOP = 9.0, 18.0, 0.9                       # shelf top, lookout top, a bounce cap's top above its base
H = round(L_Y - S_Y - CAP_TOP + 0.25, 3)                  # 8.35: each bounce lifts the cap top 0.25 above the next floor
A_POS = (0.0, 0.0, 9.0)                                   # the deck's bounce mushroom (base)
B_ANG, B_R = 55.0, 5.6
B_POS = (round(B_R * math.sin(math.radians(B_ANG)), 3), S_Y, round(B_R * math.cos(math.radians(B_ANG)), 3))
SEED = (0.0, L_Y + 1.15, 0.0)
SHELF = (-80.0, 80.0, 1.25, 7.25)                         # angle range (from +z), r inner/outer
LOOK_R = 3.75

MATS.update(KIT.KIT_MATS)
MATS.update({
    "shcap": dict(base="own_shcap_c", emis="own_shcap_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=1.5, rough=0.45),
    "shcapt": dict(base="own_shcapt_c", emis="own_shcapt_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=1.5, rough=0.45),
    "shstem": dict(base="own_shstem_c", emis="own_shstem_e", normal="own_shstem_n", tint=(1, 1, 1), glow=(1, 1, 1), strength=0.9, rough=0.7, ns=1.0),
    "shtrunk": dict(base="own_shstem_c", emis="own_shstem_e", normal="own_shstem_n", tint=(0.86, 0.84, 0.95), glow=(1, 1, 1), strength=0.35, rough=0.75, ns=1.2),
    "shgill": dict(base="own_shgill_c", emis="own_shgill_e", tint=(1, 1, 1), glow=(1, 1, 1), strength=0.8, rough=0.8),
})

def sway(y):
    """the tower stem's gentle S-bend (x, z offsets at height y) - the vine, buds and bracket roots follow it"""
    t = y / L_Y
    return 0.38 * math.sin(t * math.pi * 1.25), 0.22 * math.sin(t * math.pi * 0.8 + 0.6) - 0.22 * math.sin(0.6)
def bend(bm):
    for v in bm.verts:
        x, y, z = v.co.x, v.co.z, -v.co.y; dx, dz = sway(y); v.co = V3(x + dx, y, z + dz)
    return bm
def revolve(prof, a0, a1, segs, caps=False):
    """surface of revolution round y over angles a0..a1 (degrees from +z towards +x); prof [(r, y)]; caps: close the two
    ends with the profile polygon (the profile must then be a closed outline)"""
    bm = bmesh.new(); A = np.linspace(math.radians(a0), math.radians(a1), segs + 1)
    rings = [[bm.verts.new(V3(r * math.sin(a), y, r * math.cos(a))) for r, y in prof] for a in A]
    q = len(prof); closed = caps
    for i in range(segs):
        for k in range(q - (0 if closed else 1)):
            k1 = (k + 1) % q
            bm.faces.new([rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k]])
    if caps:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def mushroom(x, y, z, h, r, capmat, lean=0.0):
    """a small mushroom (stem + cap + gills) standing at (x, y, z)"""
    obj("ms_stem", lathe([(0, 0), (r * 0.38, 0), (r * 0.3, h * 0.5), (r * 0.33, h), (0, h)], 7, c=(x, y, z)), "shstem", (0, 1, 0), 0.6, smooth=70, uv="cyl")
    obj("ms_cap", lathe([(0, h + r * 0.55), (r * 0.6, h + r * 0.48), (r, h + r * 0.12), (r * 0.95, h - 0.02), (0.0, h + 0.05)], 10, c=(x, y, z)), capmat, (0, 1, 0), 0.6, smooth=70)

# ------------------------------------------------------------------ the bounce mushroom (3 parts the page animates)
def bounce_parts():
    for v, capmat in (("v", "shcap"), ("t", "shcapt")):
        reset()
        top = [(0, 0.09), (0.6, 0.075), (1.2, 0.0), (1.52, -0.12), (1.67, -0.28), (1.62, -0.42), (1.5, -0.47)]
        obj("cap", lathe(top, 24), capmat, (0, 1, 0), 1.2, smooth=70)
        obj("gills", lathe([(1.5, -0.47), (1.0, -0.42), (0.5, -0.46), (0.44, -0.62), (0, -0.62)], 24), "shgill", (1, 0, 0), 0.8, smooth=60)
        g = Geo()
        for m, (V, N, UV, F) in KIT.parts_geo().items(): g.add(m, V, N, UV, F)
        write_visual("own_bsh_cap_" + v, g); print("own_bsh_cap_" + v, g.count())
    reset()                                                    # the stem: 1 m tall, the page stretches it (sy)
    obj("stem", lathe([(0, 0), (0.42, 0), (0.46, 0.25), (0.42, 0.55), (0.4, 1.0), (0, 1.0)], 14), "shstem", (0, 1, 0), 0.5, smooth=70, uv="cyl")
    g = Geo()
    for m, (V, N, UV, F) in KIT.parts_geo().items(): g.add(m, V, N, UV, F)
    write_visual("own_bsh_stem", g); print("own_bsh_stem", g.count())
    reset()                                                    # the root flare it grows from, a few roots and babies
    obj("flare", lathe([(0, 0.01), (1.0, 0.01), (0.82, 0.09), (0.6, 0.2), (0.48, 0.34), (0, 0.36)], 16), "shstem", (0, 1, 0), 0.8, smooth=60, uv="cyl")
    for k in range(5):
        a = k * 72 + 20; d = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
        obj("root", tube([d * 0.6 + [0, 0.12, 0], d * 1.2 + [0, 0.06, 0], d * 1.7 + [0, -0.04, 0]], 0.09, 6), "moss", (1, 0, 0), 0.8, smooth=60)
    for k, (a, rr, h, r) in enumerate(((50, 1.25, 0.28, 0.16), (160, 1.35, 0.22, 0.12), (290, 1.2, 0.32, 0.18))):
        mushroom(rr * math.sin(math.radians(a)), 0.0, rr * math.cos(math.radians(a)), h, r, "shcap")
    g = Geo()
    for m, (V, N, UV, F) in KIT.parts_geo().items(): g.add(m, V, N, UV, F)
    write_visual("own_bsh_base", g); print("own_bsh_base", g.count())

# ------------------------------------------------------------------ the glow seed on the lookout
def seed():
    reset()
    obj("orb", lathe([(0, -0.34)] + [(0.34 * math.sin(t), -0.34 * math.cos(t)) for t in np.linspace(0.3, math.pi - 0.3, 7)] + [(0, 0.34)], 14), "bulb_glow", (0, 1, 0), 0.5, smooth=80)
    obj("ring", tube([(0.55 * math.sin(t), 0.0, 0.55 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 25)], 0.025, 5, cap=False), "glow_cyan", (1, 0, 0), 1.0, smooth=70)
    for k in range(3):
        a = math.radians(k * 120); d = np.array([math.sin(a), 0, math.cos(a)])
        L = [d * 0.15 + [0, -0.3, 0], d * 0.45 + [0, -0.42, 0], d * 0.62 + [0, -0.35, 0]]
        obj("leaf", tube(L, 0.05, 5), "moss", (1, 0, 0), 0.6, smooth=60)
    g = Geo()
    for m, (V, N, UV, F) in KIT.parts_geo().items(): g.add(m, V, N, UV, F)
    write_visual("own_bseed", g); print("own_bseed", g.count())

# ------------------------------------------------------------------ the tower
def tower(v, capmat, glowmat):
    reset()
    stem = [(0, 0), (2.6, 0), (2.3, 0.25), (1.8, 0.8), (1.5, 1.6), (1.38, 3.0), (1.32, 6.0), (1.36, 9.0), (1.3, 12.0), (1.28, 15.0),
            (1.4, 16.6), (1.9, 17.2), (2.4, 17.48), (0, 17.48)]
    stem = [(0, 0), (2.7, 0), (2.4, 0.25), (1.9, 0.8), (1.55, 1.6), (1.42, 3.0), (1.5, 4.4), (1.36, 6.0), (1.33, 7.6), (1.45, 9.0),
            (1.33, 10.6), (1.28, 12.5), (1.36, 14.0), (1.28, 15.4), (1.42, 16.6), (1.9, 17.2), (2.4, 17.48), (0, 17.48)]
    obj("stem", bend(lathe(stem, 22)), "shtrunk", (0, 1, 0), 12.0, smooth=50, uv="cyl")
    hel = [(1.52 * math.sin(t) + sway(y)[0], y, 1.52 * math.cos(t) + sway(y)[1]) for t in np.linspace(0, 7 * math.pi, 140) for y in [1.0 + (t / (7 * math.pi)) * 15.6]]
    obj("vine", tube(hel, 0.075, 6, cap=True), glowmat, (0, 1, 0), 1.0, smooth=70)
    for k, t in enumerate(np.linspace(0.4, 7 * math.pi - 0.4, 14)):
        y_ = 1.0 + (t / (7 * math.pi)) * 15.6; p = (1.64 * math.sin(t) + sway(y_)[0], y_, 1.64 * math.cos(t) + sway(y_)[1])
        obj("bud", lathe([(0, -0.13), (0.1, -0.06), (0.12, 0.03), (0.06, 0.11), (0, 0.13)], 7, c=p), "bulb_rose" if k % 2 else "bulb_glow", (0, 1, 0), 0.4, smooth=80)
    # the bracket-fungus shelf (walk on it; the second bounce mushroom sits on it)
    a0, a1, ri, ro = SHELF
    topp = [(ri, S_Y + 0.06), (4.0, S_Y + 0.04), (6.6, S_Y), (7.05, S_Y - 0.04), (ro, S_Y - 0.15), (ro + 0.03, S_Y - 0.3)]
    botp = [(ro + 0.03, S_Y - 0.3), (7.12, S_Y - 0.45), (6.6, S_Y - 0.55), (4.5, S_Y - 0.7), (2.6, S_Y - 0.95), (ri, S_Y - 1.3)]
    obj("shelf_top", revolve(topp, a0, a1, 40), capmat, (0, 1, 0), 2.0, smooth=50)
    obj("shelf_bot", revolve(botp, a0, a1, 40), "shgill", (1, 0, 0), 1.0, smooth=50)
    for a in (a0, a1):
        ring = topp + botp[1:]; A = math.radians(a)
        bm = bmesh.new(); bm.faces.new([bm.verts.new(V3(r * math.sin(A), y, r * math.cos(A))) for r, y in ring]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj("shelf_end", bm, "shgill", (1, 0, 0), 1.0)
    arc = [((ro - 0.02) * math.sin(math.radians(a)), S_Y - 0.2, (ro - 0.02) * math.cos(math.radians(a))) for a in np.linspace(a0, a1, 50)]
    obj("shelf_glow", tube(arc, 0.06, 6), glowmat, (1, 0, 0), 2.0, smooth=70)
    # two little brackets round the back (decoration you can stand on)
    for (b0, b1, ro2, yy) in ((150, 215, 3.2, 5.2), (195, 255, 3.0, 13.2)):
        tp = [(1.2, yy + 0.04), (2.4, yy + 0.02), (ro2, yy - 0.12), (ro2 + 0.02, yy - 0.25)]; bt = [(ro2 + 0.02, yy - 0.25), (2.2, yy - 0.5), (1.2, yy - 0.8)]
        obj("bk_top", revolve(tp, b0, b1, 16), capmat, (0, 1, 0), 1.5, smooth=50); obj("bk_bot", revolve(bt, b0, b1, 16), "shgill", (1, 0, 0), 1.0, smooth=50)
        for a in (b0, b1):
            A = math.radians(a); bm = bmesh.new(); bm.faces.new([bm.verts.new(V3(r * math.sin(A), y, r * math.cos(A))) for r, y in tp + bt[1:]]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            obj("bk_end", bm, "shgill", (1, 0, 0), 1.0)
    # the lookout: a flat-topped cap, gills underneath, little glowing mushrooms round the rim (an open gap where you arrive)
    look = [(0, L_Y + 0.07), (1.5, L_Y + 0.05), (3.0, L_Y), (3.5, L_Y - 0.05), (LOOK_R + 0.05, L_Y - 0.2), (LOOK_R + 0.08, L_Y - 0.4), (LOOK_R - 0.1, L_Y - 0.56)]
    obj("look_top", lathe(look, 32), capmat, (0, 1, 0), 2.0, smooth=55)
    obj("look_gill", lathe([(LOOK_R - 0.1, L_Y - 0.56), (3.0, L_Y - 0.62), (2.45, L_Y - 0.55), (0, L_Y - 0.55)], 32), "shgill", (1, 0, 0), 1.0, smooth=55)
    for k in range(30):
        a = math.radians(k * 12); d = np.array([math.sin(a), 0, math.cos(a)])
        obj("fin", tube([d * 2.45 + [0, L_Y - 0.6, 0], d * (LOOK_R - 0.15) + [0, L_Y - 0.62, 0]], 0.03, 4), "shgill", (1, 0, 0), 1.0)
    rim = [a for a in np.arange(0, 360, 360 / 16) if abs(((a - B_ANG) + 180) % 360 - 180) > 28]
    for a in rim:
        A = math.radians(a); mushroom(3.3 * math.sin(A), L_Y - 0.02, 3.3 * math.cos(A), 0.42, 0.27, capmat)
    obj("stump", lathe([(0, L_Y - 0.02), (0.46, L_Y - 0.02), (0.36, L_Y + 0.25), (0.32, L_Y + 0.7), (0.4, L_Y + 0.8), (0, L_Y + 0.76)], 12), "shstem", (0, 1, 0), 0.8, smooth=60, uv="cyl")
    # babies round the foot on the deck (not where the bounce mushroom stands)
    for a, rr, h, r in ((110, 3.0, 0.5, 0.3), (140, 3.3, 0.35, 0.22), (200, 2.9, 0.6, 0.34), (240, 3.4, 0.4, 0.25), (300, 3.0, 0.55, 0.3), (-40, 3.2, 0.3, 0.2)):
        A = math.radians(a); mushroom(rr * math.sin(A), 0.0, rr * math.cos(A), h, r, capmat)
    g = Geo()
    for m, (V, N, UV, F) in KIT.parts_geo().items(): g.add(m, V, N, UV, F)
    write_visual("own_btower_" + v, g); print("own_btower_" + v, g.count())

def tower_col():
    cm = ColMesh()
    def cyl(r, y0, y1, c=(0, 0)): prism(cm, Point(c).buffer(r, 4), y1, y1 - y0)
    cyl(2.3, 0.0, 0.55)
    for y0 in np.arange(0.0, 17.4, 2.9):                     # the swaying stem in short straight drums
        dx, dz = sway(y0 + 1.45); cyl(1.62, y0, min(17.4, y0 + 2.9), (dx, dz))
    a0, a1, ri, ro = SHELF
    sec = Polygon([(0, 0)] + [(ro * math.sin(math.radians(a)), ro * math.cos(math.radians(a))) for a in np.linspace(a0, a1, 33)])
    prism(cm, sec.difference(Point(0, 0).buffer(1.2, 8)), S_Y, 0.6)
    for (b0, b1, ro2, yy) in ((150, 215, 3.2, 5.2), (195, 255, 3.0, 13.2)):
        sec = Polygon([(0, 0)] + [(ro2 * math.sin(math.radians(a)), ro2 * math.cos(math.radians(a))) for a in np.linspace(b0, b1, 13)])
        prism(cm, sec.difference(Point(0, 0).buffer(1.2, 8)), yy, 0.5)
    prism(cm, Point(0, 0).buffer(LOOK_R, 8), L_Y, 0.6)
    for a in [a for a in np.arange(0, 360, 360 / 16) if abs(((a - B_ANG) + 180) % 360 - 180) > 28]:
        A = math.radians(a); cyl(0.3, L_Y - 0.05, L_Y + 0.7, (3.3 * math.sin(A), 3.3 * math.cos(A)))
    cyl(0.45, L_Y - 0.05, L_Y + 0.78)
    V, F = cm.arrays(); write_col("own_btower", V, F); print("own_btower_col tris", len(F))

# v11e: the Hearth deck's entry tunnel lies between its doorway and the deck mushroom -> turn that tower 60 deg so the deck
# mushroom stands in the open corridor left of the tunnel (seen + reached straight from the doorway)
TURN = {"1": -60.0, "2": 0.0}
SIGN_B = [2.6, 3.4, 11.2]
def placement():
    P = json.load(open("/home/claude/ng/tmp/bounce_place.json")); lv = []
    for k, v in (("1", "v"), ("2", "t")):
        L = P[k]; c = np.array(L["best"][0][3], float)
        door = np.array([L["r_out"] * math.cos(math.radians(L["A"])), L["y"], L["r_out"] * math.sin(math.radians(L["A"]))])
        f = (door - c) * [1, 0, 1]; f /= np.linalg.norm(f)
        ry = math.degrees(math.atan2(f[0], f[2])) + TURN[k]
        # the "Bounce Mushroom" sign turns (inside the tower's frame) to face the deck doorway
        a = math.radians(ry); sb = SIGN_B
        sw = c + [math.cos(a) * sb[0] + math.sin(a) * sb[2], 0, -math.sin(a) * sb[0] + math.cos(a) * sb[2]]
        g = door - sw; s_ry = ((math.degrees(math.atan2(g[0], g[2])) - ry) + 180) % 360 - 180
        lv.append(dict(level=["hearth", "village"][int(k) - 1], c=[round(float(x), 3) for x in c], ry=round(ry, 2), v=v,
                       sign_ry=round(s_ry, 1), door=[round(float(x), 2) for x in door]))
    meta = dict(levels=lv, S=S_Y, L=L_Y, cap_top=CAP_TOP, H=H, A=list(A_POS), B=list(B_POS), seed=list(SEED),
                sign_bounce=SIGN_B, sign_secret=[0.0, L_Y + 3.4, 0.0])
    json.dump(meta, open(V3D + "own_bounce.json", "w"), indent=1); print(json.dumps(meta))

if __name__ == "__main__":
    bounce_parts(); seed()
    tower("v", "shcap", "glow_cyan"); tower("t", "shcapt", "glow_violet"); tower_col(); placement()
