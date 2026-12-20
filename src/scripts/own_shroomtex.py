"""v11e BOUNCE MUSHROOM textures (1024 px, seamless tiles), in the tree's night palette:
  own_shcap_c / _e   cap skin: deep violet with soft mottling and round glowing spots (the emissive is the spots only)
  own_shcapt_c / _e  the same, teal (the Village's mushrooms)
  own_shstem_c / _e  pale lavender stem: fine vertical fibres, faint glowing rings (they stretch when the stem springs)
  own_shgill_c / _e  gills / pores under the caps and shelves: fine radial ridges, a soft inner glow
usage: python3 own_shroomtex.py"""
import numpy as np, math
import own_tex as T
from own_tex import noise, fbm, normal_map, save, lerp, col, smoothstep, N, X, Y
rng = np.random.default_rng(2212)

def spots(n_spots=34, rmin=0.025, rmax=0.06, seed=5):
    """round soft-edged spots on a seamless tile: returns 0..1 mask"""
    r_ = np.random.default_rng(seed); m = np.zeros((N, N))
    v, u = np.mgrid[0:N, 0:N] / N
    for _ in range(n_spots):
        cx, cy = r_.random(2); rad = r_.uniform(rmin, rmax)
        dx = np.minimum(np.abs(u - cx), 1 - np.abs(u - cx)); dy = np.minimum(np.abs(v - cy), 1 - np.abs(v - cy))
        d = np.sqrt(dx * dx + dy * dy) / rad
        m = np.maximum(m, smoothstep(1.0, 0.72, d))
    return m

def cap(name, dark, mid, spot_c, glow_c):
    mot = fbm(base=3.0, octaves=5, seed=11); fine = fbm(base=16.0, octaves=3, seed=12)
    s = spots()
    C = lerp(col(*dark), col(*mid), 0.25 + 0.6 * mot + 0.25 * fine)
    rim = smoothstep(0.55, 1.0, s) - smoothstep(0.9, 1.0, s)              # a slightly darker ring round each spot
    C = C * (1 - 0.25 * rim[..., None])
    C = lerp(C, col(*spot_c), s * 0.95)
    E = col(*glow_c)[None, None, :] * (s ** 1.5)[..., None] * 0.9
    save(name + "_c", C); save(name + "_e", E)

def stem():
    fib = noise(scale=48.0, aniso=(1.0, 0.06), seed=21); big = fbm(base=3.0, octaves=4, seed=22)
    # v11f (owner: "this color scheme also might not match the rest of the build"): the stem was pale lavender - now the tree's own
    # night bark (deep navy / indigo fibres) with the branches' glowing cyan veins winding up it, plus faint rings
    C = lerp(col(22, 24, 58), col(58, 56, 112), 0.3 + 0.45 * fib + 0.25 * big)
    v = Y / N; u = X / N
    rings = smoothstep(0.93, 1.0, 0.5 + 0.5 * np.cos(v * 2 * math.pi * 4)) * (0.5 + 0.5 * fbm(base=6.0, octaves=2, seed=23))
    warp = fbm(base=3.0, octaves=3, seed=24)
    veins = np.maximum(smoothstep(0.988, 1.0, 0.5 + 0.5 * np.cos(u * 2 * math.pi * 2 + warp * 3.0 + v * 2 * math.pi)),
                       smoothstep(0.993, 1.0, 0.5 + 0.5 * np.cos(u * 2 * math.pi * 3 - warp * 2.5 - v * 2 * math.pi)) * 0.6)
    glow = np.clip(rings * 0.45 + veins, 0, 1)
    C = lerp(C, col(110, 235, 245), glow * 0.85)
    E = col(60, 215, 240)[None, None, :] * (glow * 0.95)[..., None]
    save("own_shstem_c", C); save("own_shstem_e", E)
    save("own_shstem_n", normal_map(fib * 0.6 + big * 0.4, 2.0))

def gill():
    u = X / N
    ridges = 0.5 + 0.5 * np.cos(u * 2 * math.pi * 48 + fbm(base=4.0, octaves=3, seed=31) * 3.0)
    C = lerp(col(34, 26, 66), col(96, 78, 150), ridges * 0.8)      # v11f: darker, the tree palette
    E = col(150, 110, 240)[None, None, :] * (smoothstep(0.85, 1.0, ridges) * 0.35)[..., None]
    save("own_shgill_c", C); save("own_shgill_e", E)

if __name__ == "__main__":
    cap("own_shcap", (46, 16, 78), (110, 42, 150), (236, 205, 255), (215, 150, 255))
    cap("own_shcapt", (10, 48, 70), (24, 110, 130), (200, 255, 245), (110, 255, 235))
    stem(); gill(); print("mushroom textures done")
