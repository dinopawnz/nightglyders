"""the crown: five great limbs out of the top of the trunk, the canopy of drooping glow-fronds, curtains of glow vines"""
from veg import *

reset()
M_BARK = mat("ng_bark", "ng_bark_c.jpg", "ng_bark_n.jpg", "ng_bark_e.jpg", rough=0.9, nstrength=1.4)
M_LEAF = mat("ng_leaf", "ng_leaf_c.png", None, "ng_leaf_e.jpg", rough=0.6, alpha="clip", double=True, emis_strength=1.0)
M_VINE = mat("ng_vine", color=(0.01, 0.02, 0.03), emis="ng_glow_violet.jpg", emis_strength=0.9, rough=0.5, double=True)
M_VINE2 = mat("ng_vine_c", color=(0.01, 0.02, 0.03), emis="ng_glow_cyan.jpg", emis_strength=0.9, rough=0.5, double=True)
M_BULB = mat("ng_bulb", color=(0.2, 0.4, 0.5), emis_color=(0.3, 0.95, 1.0), emis_strength=0.9, rough=0.3)
M_SEED = mat("ng_seedlamp", color=(0.5, 0.3, 0.6), emis_color=(1.0, 0.62, 0.95), emis_strength=0.8, rough=0.3)
rng = np.random.default_rng(55)
bark, leaves, vines, bulbs, col = MB(), MB(), MB(), MB(), MB()
CLUSTERS = []


def cluster(c, size, n):
    """a drooping dome of fronds round a branch end"""
    c = np.asarray(c, dtype=float)
    for k in range(n):
        az = rng.uniform(0, 2 * np.pi); el = rng.uniform(-0.35, 1.0)
        d = np.array([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)])
        base = c + d * size * rng.uniform(0.15, 0.55)
        L_ = size * rng.uniform(0.55, 1.0)
        frond(leaves, base, d + np.array([0, 0.25, 0]), L_, L_ * 0.3, rng.uniform(0.4, 0.9), 0, k)
    CLUSTERS.append([*map(float, c), size])
    # a few glow vines from the underside of every cluster
    for k in range(int(n / 9)):
        az = rng.uniform(0, 2 * np.pi); rr = size * rng.uniform(0.2, 0.7)
        top = c + np.array([rr * np.sin(az), -size * 0.25, rr * np.cos(az)])
        vine(vines, top, rng.uniform(8, 26), int(k % 2), bulbs, seed=int(rng.integers(1e6)), width=0.2)


def limb_path(a_deg, s):
    a = math.radians(a_deg)
    p0 = np.array([rb(150) * 0.7 * math.sin(a), 148.0, rb(150) * 0.7 * math.cos(a)])
    p1 = np.array([(rb(165) + 4) * math.sin(a), 172.0, (rb(165) + 4) * math.cos(a)])
    a2 = a + 0.25; a3 = a + 0.45
    p2 = np.array([48 * s * math.sin(a2), 206.0, 48 * s * math.cos(a2)])
    p3 = np.array([92 * s * math.sin(a3), 226.0 + 6 * (s - 1), 92 * s * math.cos(a3)])
    return bezier(p0, p1, p2, p3, 40)


for li, (a_deg, s) in enumerate(L["LIMBS"]):
    P = limb_path(a_deg, s)
    rf = lambda t: 5.4 * (1 - 0.74 * t ** 0.8)
    tube(bark, P, rf, sides=16, uv_scale=(3, 1 / 8), noise=0.14, seed=li)
    tube(col, P[::4], [rf(t) * 0.85 for t in np.linspace(0, 1, len(P[::4]))], sides=6)
    cluster(P[-1] + np.array([0, 2, 0]), 17, 150)
    # sub-limbs
    for k, t in enumerate([0.42, 0.55, 0.68, 0.8]):
        i = int(t * (len(P) - 1)); base = P[i]
        T = P[i + 1] - P[i]; T /= np.linalg.norm(T)
        out = np.array([base[0], 0, base[2]]); out /= np.linalg.norm(out)
        sd = np.cross(T, [0, 1, 0]); sd /= np.linalg.norm(sd); sd *= (1 if k % 2 else -1)
        L_ = rng.uniform(26, 40)
        end = base + (out * 0.55 + sd * 0.7) * L_ + np.array([0, rng.uniform(4, 12), 0])
        Q = bezier(base, base + (end - base) * 0.3 + np.array([0, 4, 0]), end - (end - base) * 0.3 + np.array([0, 3, 0]), end, 16)
        r0 = rf(t) * 0.55
        tube(bark, Q, lambda u, r0=r0: r0 * (1 - 0.8 * u), sides=10, uv_scale=(2, 1 / 6), noise=0.12, seed=li * 10 + k)
        cluster(end + np.array([0, 1.5, 0]), rng.uniform(11, 15), 100)
        # twig mid-way with a small cluster
        m = Q[9]; e2 = m + sd * 7 + np.array([0, 6, 0])
        tube(bark, bezier(m, m + np.array([0, 3, 0]), e2 - sd * 2, e2, 8), lambda u: r0 * 0.4 * (1 - 0.7 * u), sides=7, uv_scale=(1, 1 / 4))
        cluster(e2, 9, 50)
    # extra clusters along the limb's upper half
    for t in (0.62, 0.9):
        cluster(P[int(t * (len(P) - 1))] + np.array([0, 5, 0]), 13, 80)

# big curtains of glow vines hanging off the canopy's outer rim (seen from everywhere)
for k in range(170):
    a = rng.uniform(0, 2 * math.pi); r = rng.uniform(55, 105)
    top = np.array([r * math.sin(a), rng.uniform(206, 220), r * math.cos(a)])
    vine(vines, top, rng.uniform(18, 55), k % 2, bulbs, seed=900 + k, width=0.24)
# seed lanterns: glowing pink pods tucked in the canopy
lamps = MB()
for k in range(36):
    c = CLUSTERS[int(rng.integers(len(CLUSTERS)))]
    ico(lamps, np.array(c[:3]) + rng.normal(0, c[3] * 0.35, 3) - np.array([0, c[3] * 0.3, 0]), rng.uniform(0.5, 1.0), 0, sub=2, squash=1.3)

o = [bark.build("ng_limbs", [M_BARK]), leaves.build("ng_canopy_leaves", [M_LEAF]), vines.build("ng_canopy_vines", [M_VINE, M_VINE2]),
     bulbs.build("ng_canopy_bulbs", [M_BULB]), lamps.build("ng_canopy_lamps", [M_SEED])]
export(o, "ng_canopy")
clear_scene()
export([col.build("ng_canopy_col", [mat("ng_col", color=(1, 0, 1))], smooth=False)], "ng_canopy_col")
json.dump(CLUSTERS, open("/home/claude/ng/clusters.json", "w"))
