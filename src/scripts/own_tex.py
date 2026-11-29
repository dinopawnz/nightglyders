"""Our own tiling textures for the hand-made floors and walls (NightGlyders look: stylised indigo / slate-violet wood and stone,
thin cyan and violet glow).  Everything is generated here, tiles seamlessly, 1024 px.
writes tex/own_<name>_c.jpg (colour), _n.jpg (normal map, OpenGL / glTF convention), _e.jpg (glow) where used.
usage: python3 own_tex.py"""
import numpy as np, math, os
from PIL import Image, ImageFilter
OUT = "/home/claude/ng/tex/"
N = 1024
rng = np.random.default_rng(42)

def noise(n=N, scale=8.0, aniso=(1.0, 1.0), seed=None, p=2.0):
    """periodic (tiling) noise: white noise filtered in frequency space. scale = feature count across the tile."""
    r = np.random.default_rng(seed) if seed is not None else rng
    w = r.normal(size=(n, n))
    fy = np.fft.fftfreq(n)[:, None] * n * aniso[1]; fx = np.fft.fftfreq(n)[None, :] * n * aniso[0]
    f = np.sqrt(fx ** 2 + fy ** 2)
    amp = np.exp(-(f / scale) ** p)
    out = np.real(np.fft.ifft2(np.fft.fft2(w) * amp))
    out -= out.mean(); out /= out.std() + 1e-9
    return out
def fbm(n=N, base=4.0, octaves=5, aniso=(1.0, 1.0), seed=0, gain=0.55):
    o = np.zeros((n, n)); a = 1.0; s = base; tot = 0
    for k in range(octaves):
        o += a * noise(n, s, aniso, seed + k); tot += a; a *= gain; s *= 2
    return o / tot
def normal_map(h, strength):
    """height (any units) -> tangent-space normal map; x = +u (right), y = +v (up in the picture) - OpenGL convention"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    nx, ny, nz = -dx, dy, np.ones_like(h)          # image rows go DOWN, v goes UP: flip y
    L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    return np.stack([nx / L, ny / L, nz / L], -1) * 0.5 + 0.5
def save(name, a, q=90):
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(OUT + name + ".jpg", "JPEG", quality=q, optimize=True)
def lerp(a, b, t): t = np.clip(t, 0, 1)[..., None]; return a * (1 - t) + b * t
def col(*rgb): return np.array(rgb, float) / 255
def smoothstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
Y, X = np.mgrid[0:N, 0:N]

# ------------------------------------------------------------------ PLANKS: boards run along u (left-right); tile = 4 m x 4 m
def planks():
    rows = 8; bh = N // rows                              # 0.5 m boards
    gap = 3; bev = 9
    H = np.zeros((N, N)); C = np.zeros((N, N, 3)); GAP = np.zeros((N, N))
    grain = fbm(base=3, octaves=6, aniso=(14, 0.8), seed=11)         # long streaks along u
    fine = fbm(base=24, octaves=3, aniso=(10, 1), seed=12)
    blot = fbm(base=2, octaves=3, seed=13)
    dark, mid, light = col(34, 33, 66), col(66, 68, 122), col(108, 114, 186)
    for r in range(rows):
        y0 = r * bh
        cuts = [int(rng.integers(0, N))]
        while True:                                        # boards 1.4 - 2.6 m long (360 - 660 px), wrapping round the tile
            L = int(rng.integers(360, 660))
            if cuts[-1] + L >= cuts[0] + N - 300: break
            cuts.append(cuts[-1] + L)
        cuts = [c % N for c in cuts]
        for k, c0 in enumerate(cuts):
            c1 = cuts[(k + 1) % len(cuts)]; length = (c1 - c0) % N or N
            xs = (np.arange(length) + c0) % N
            ys = np.arange(y0, y0 + bh)
            yy, xx = np.meshgrid(ys, xs, indexing="ij")
            # distance to the board's edges -> bevel + gap
            de = np.minimum(np.minimum(yy - y0, y0 + bh - 1 - yy), np.minimum(np.arange(length)[None, :], length - 1 - np.arange(length)[None, :]))
            h = smoothstep(gap - 0.5, gap + bev, de)
            g = (de < gap).astype(float)
            shade = rng.uniform(-0.12, 0.12); hue = rng.uniform(-0.05, 0.05)
            t = 0.45 + 0.32 * grain[yy, xx] + 0.10 * fine[yy, xx] + shade + 0.08 * blot[yy, xx]
            c = lerp(dark, mid, t * 1.6) * (t < 0.62)[..., None] + lerp(mid, light, (t - 0.62) * 2.4) * (t >= 0.62)[..., None]
            c = c * (1 + np.array([hue, 0, -hue]))
            # a rare knot
            if rng.random() < 0.35:
                kx, ky = rng.uniform(0.2, 0.8) * length, rng.uniform(0.3, 0.7) * bh
                d = np.hypot((np.arange(length)[None, :] - kx) / 1.6, yy - y0 - ky)
                knot = np.exp(-(d / 9) ** 2); ring = 0.5 + 0.5 * np.cos(d * 0.9)
                c = lerp(c, dark * 0.9, knot * 0.8 + 0.25 * ring * np.exp(-(d / 26) ** 2))
            H[yy, xx] = h * (0.92 + 0.08 * grain[yy, xx]); C[yy, xx] = c; GAP[yy, xx] = g
    # the bevel catches light, the gaps are deep
    C = C * (0.55 + 0.45 * H[..., None]) + col(10, 12, 26) * GAP[..., None]
    save("own_plank_c", C); save("own_plank_n", normal_map(H * 6 + grain * 0.35 + fine * 0.15, 1.2), 92)
    E = np.zeros((N, N, 3)) + col(40, 220, 255) * (GAP * 0.10)[..., None]       # the faintest cyan in the board gaps
    save("own_plank_e", E)

# ------------------------------------------------------------------ WOOD: carved stylised wood, grain along u; beams, rails, posts, arches
def wood():
    g1 = fbm(base=3, octaves=7, aniso=(9, 1), seed=21)
    g2 = fbm(base=14, octaves=4, aniso=(6, 1), seed=22)
    ridges = np.abs(noise(scale=26, aniso=(10, 1), seed=23)) ; ridges = 1 - np.clip(ridges, 0, 1.6) / 1.6
    H = 0.45 * g1 + 0.35 * ridges + 0.2 * g2
    t = (H - H.min()) / (H.max() - H.min())
    dark, mid, light = col(30, 28, 62), col(70, 72, 132), col(124, 126, 196)
    C = lerp(lerp(dark, mid, t * 1.7), light, (t - 0.6) * 2.2)
    C *= (1 + 0.06 * fbm(base=3, octaves=3, seed=24))[..., None]
    save("own_wood_c", C); save("own_wood_n", normal_map(H * 5, 1.4), 92)

# ------------------------------------------------------------------ BARK: deep flowing vertical-ish ridges + thin glowing veins (u along the ridges)
def bark():
    warp = fbm(base=2, octaves=3, seed=31) * 40
    xs = (X + warp).astype(int) % N
    rid = noise(scale=7, aniso=(9, 1), seed=32)[Y, xs]
    rid = 1 - np.abs(np.tanh(rid * 1.3))
    det = fbm(base=8, octaves=4, aniso=(5, 1), seed=33)
    H = 0.7 * rid + 0.3 * (det * 0.5 + 0.5)
    t = np.clip(H, 0, 1)
    dark, mid, light = col(22, 20, 48), col(62, 62, 120), col(118, 116, 190)
    C = lerp(lerp(dark, mid, t * 1.6), light, (t - 0.65) * 2.6)
    C *= (1 + 0.08 * fbm(base=2, octaves=3, seed=34))[..., None]
    save("own_bark_c", C); save("own_bark_n", normal_map(H * 7, 1.5), 92)
    # glow veins: a few thin branching lines that run in the grooves
    v = noise(scale=5, aniso=(4, 1), seed=35)[Y, xs] + 0.35 * fbm(base=6, octaves=3, seed=36)
    line = np.exp(-(v / 0.032) ** 2) * smoothstep(0.52, 0.78, fbm(base=2, octaves=3, seed=37) * 0.5 + 0.5)
    line = np.array(Image.fromarray((np.clip(line, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))) / 255.0
    E = col(60, 230, 255) * line[..., None] * 0.9 + col(170, 90, 255) * (line ** 3)[..., None] * 0.3
    C2 = lerp(C, col(70, 200, 240), line * 0.6)
    save("own_bark_c", C2); save("own_bark_e", E)

# ------------------------------------------------------------------ STONE: courses of slate slabs (u along the course); tile = 4 m x 4 m
def stone():
    rows = 6; bh = N // rows + 1
    H = np.zeros((N, N)); C = np.zeros((N, N, 3)); MOR = np.zeros((N, N))
    surf = fbm(base=6, octaves=5, seed=41); cl = fbm(base=3, octaves=4, seed=42)
    a, b, c3 = col(48, 46, 82), col(84, 82, 128), col(118, 114, 168)
    for r in range(rows):
        y0 = (r * N) // rows; y1 = ((r + 1) * N) // rows; h_ = y1 - y0
        x = int(rng.integers(0, N)); start = x
        cuts = [x]
        while True:
            L = int(rng.integers(170, 360))
            if x + L > start + N - 150: break
            x += L; cuts.append(x)
        for k in range(len(cuts)):
            c0 = cuts[k]; c1 = cuts[k + 1] if k + 1 < len(cuts) else start + N
            length = c1 - c0
            xs = (np.arange(length) + c0) % N; ys = np.arange(y0, y1)
            yy, xx = np.meshgrid(ys, xs, indexing="ij")
            lx = np.arange(length)[None, :]; ly = (yy - y0)
            de = np.minimum(np.minimum(ly, h_ - 1 - ly), np.minimum(lx, length - 1 - lx)).astype(float)
            de = de + 3.0 * surf[yy, xx]                               # chipped, uneven edges
            h = smoothstep(2.5, 14, de); m = (de < 3.0).astype(float)
            tone = rng.uniform(-0.18, 0.18); tint = rng.uniform(-0.06, 0.06)
            t = 0.5 + 0.22 * surf[yy, xx] + 0.15 * cl[yy, xx] + tone
            cc = lerp(lerp(a, b, t * 1.8), c3, (t - 0.62) * 2.5) * (1 + np.array([tint, -tint * 0.3, tint * 0.5]))
            H[yy, xx] = h * (0.9 + 0.1 * surf[yy, xx]); C[yy, xx] = cc; MOR[yy, xx] = m
    C = C * (0.6 + 0.4 * H[..., None])
    spores = (noise(scale=200, seed=43) > 2.7).astype(float) * MOR
    C = lerp(C, col(14, 14, 30), MOR) + col(60, 220, 255) * spores[..., None] * 0.6
    save("own_stone_c", C); save("own_stone_n", normal_map(H * 5 + surf * 0.4, 1.2), 92)
    save("own_stone_e", col(60, 220, 255) * spores[..., None] * 0.8)

# ------------------------------------------------------------------ ROCK STRATA: horizontal layers (u along the layers); tile = 8 m x 8 m
def strata():
    warp = fbm(base=2, octaves=4, seed=51) * 18
    yy = (Y + warp) % N
    # layer boundaries: a periodic sequence of thicknesses
    th = rng.integers(40, 150, size=12); th = (th * N / th.sum()).astype(int); th[-1] += N - th.sum()
    edges = np.concatenate([[0], np.cumsum(th)])
    layer = np.searchsorted(edges, yy, side="right") - 1
    pos = (yy - edges[layer]) / th[layer]                    # 0 at the top of a layer -> 1 at its bottom
    det = fbm(base=10, octaves=5, seed=52); big = fbm(base=3, octaves=4, seed=53)
    crack = np.abs(noise(scale=12, aniso=(1, 4), seed=54)); crack = smoothstep(0.08, 0.0, crack)
    H = smoothstep(0.0, 0.18, pos) * smoothstep(1.0, 0.75, pos) * 0.7 + 0.3 * (det * 0.5 + 0.5) - 0.5 * crack * 0.6
    tones = rng.uniform(-0.2, 0.2, size=len(th)); hues = rng.uniform(-0.08, 0.08, size=len(th))
    t = 0.48 + tones[layer] + 0.16 * det + 0.12 * big
    a, b, c3 = col(30, 30, 56), col(68, 66, 108), col(112, 108, 158)
    C = lerp(lerp(a, b, t * 1.7), c3, (t - 0.6) * 2.4)
    C = C * (1 + np.stack([hues[layer], -hues[layer] * 0.5, hues[layer] * 0.8], -1))
    ledge = smoothstep(0.08, 0.0, pos)                         # the top lip of each layer catches the light
    C = lerp(C, c3 * 1.1, ledge * 0.5); C = lerp(C, col(12, 12, 26), crack * 0.8)
    C *= (0.75 + 0.25 * H)[..., None]
    save("own_rock_c", C); save("own_rock_n", normal_map(H * 7, 1.4), 92)
    # crystal veins in some of the cracks + along a couple of layer seams
    vein = crack * smoothstep(0.55, 0.9, fbm(base=2, octaves=2, seed=55) * 0.5 + 0.5)
    seam = np.exp(-((pos - 0.0) / 0.012) ** 2) * (np.isin(layer, [2, 7])) * smoothstep(0.3, 0.8, fbm(base=3, octaves=2, seed=56) * 0.5 + 0.5)
    E = col(70, 230, 255) * vein[..., None] * 0.9 + col(170, 100, 255) * seam[..., None] * 0.9
    save("own_rock_e", E)

# ------------------------------------------------------------------ MOSS: deep teal-indigo moss with clumps and tiny glowing spores; tile = 6 m
def moss():
    b = fbm(base=4, octaves=6, seed=61); clump = fbm(base=12, octaves=3, seed=62); hue = fbm(base=2, octaves=3, seed=63)
    cl = np.clip(np.abs(noise(scale=40, seed=64)), 0, 2.5) / 2.5
    H = 0.5 * b + 0.35 * (1 - cl) + 0.15 * clump
    t = (H - H.min()) / (H.max() - H.min())
    a, m, l = col(16, 32, 48), col(30, 70, 88), col(64, 120, 138)
    C = lerp(lerp(a, m, t * 1.7), l, (t - 0.65) * 2.5)
    C = lerp(C, col(56, 46, 104), smoothstep(0.3, 1.0, hue) * 0.55)         # violet patches
    sp = noise(scale=300, seed=65); spores = smoothstep(2.6, 3.4, sp)
    C = lerp(C, col(110, 240, 255), spores * 0.8)
    save("own_moss_c", C); save("own_moss_n", normal_map(H * 4, 1.2), 92)
    save("own_moss_e", col(70, 230, 255) * spores[..., None] * 0.9 + col(160, 110, 255) * (smoothstep(2.4, 3.2, noise(scale=260, seed=66)))[..., None] * 0.6)

# ------------------------------------------------------------------ GLOW strips: u along the strip, v across it (bright in the middle)
def glows():
    n_u, n_v = 256, 64
    v = (np.arange(n_v) + 0.5) / n_v; prof = np.exp(-((v - 0.5) / 0.22) ** 2) * 0.85 + 0.15
    puls = 0.85 + 0.15 * np.cos(np.arange(n_u) / n_u * 2 * math.pi * 3)
    m = prof[:, None] * puls[None, :]
    for name, c in (("cyan", col(60, 225, 255)), ("violet", col(170, 95, 255)), ("gold", col(255, 190, 90)),
                    ("red", col(255, 60, 45)), ("teal", col(30, 255, 150)), ("mustard", col(255, 180, 20)), ("cream", col(255, 246, 220))):   # (v9 crew pads)
        a = np.clip(m[..., None] * c * 1.15 + (m[..., None] ** 4) * 0.35, 0, 1)
        Image.fromarray((a * 255).astype(np.uint8)).save(OUT + "own_glow_%s.jpg" % name, "JPEG", quality=92)

# ------------------------------------------------------------------ HOLLOW (v8): the inside of the trunk had the bark's own glow veins,
# which repeat every 9 m and read as a grid of copies.  The hollow gets the plain bark colour + its OWN big sparse vein map
# (2048 px for a 30 m x 30 m tile, on a second UV set): long wandering veins in loose clusters, dark bark between them.
def hollow():
    warp = fbm(base=2, octaves=3, seed=31) * 40
    xs = (X + warp).astype(int) % N
    rid = noise(scale=7, aniso=(9, 1), seed=32)[Y, xs]; rid = 1 - np.abs(np.tanh(rid * 1.3))
    det = fbm(base=8, octaves=4, aniso=(5, 1), seed=33)
    t = np.clip(0.7 * rid + 0.3 * (det * 0.5 + 0.5), 0, 1)
    dark, mid, light = col(22, 20, 48), col(62, 62, 120), col(118, 116, 190)
    Cp = lerp(lerp(dark, mid, t * 1.6), light, (t - 0.65) * 2.6) * (1 + 0.08 * fbm(base=2, octaves=3, seed=34))[..., None]
    save("own_barkp_c", Cp)
    n = 2048; Y2, X2 = np.mgrid[0:n, 0:n]
    wx = (X2 + fbm(n, base=3, octaves=3, seed=81) * 70).astype(int) % n
    wy = (Y2 + fbm(n, base=3, octaves=3, seed=82) * 40).astype(int) % n
    def contour(v, w):
        gy, gx = np.gradient(v); g = np.hypot(gx, gy) + 1e-6
        return np.exp(-((v / g) / w) ** 2)
    main = contour(noise(n, scale=5, aniso=(3.0, 1), seed=83)[wy, wx], 3.2)
    twig = contour(noise(n, scale=11, aniso=(2.0, 1), seed=84)[wy, wx], 1.6)
    clus = smoothstep(0.50, 0.75, fbm(n, base=2, octaves=3, seed=85) * 0.5 + 0.5)
    clus2 = smoothstep(0.55, 0.80, fbm(n, base=3, octaves=3, seed=86) * 0.5 + 0.5)
    fade = 0.55 + 0.45 * (fbm(n, base=6, octaves=2, seed=87) * 0.5 + 0.5)
    vein = np.clip(main * clus * fade + 0.6 * twig * clus * clus2, 0, 1)
    spore = (noise(n, scale=200, seed=88) > 3.3) * clus
    spore = np.array(Image.fromarray((np.clip(spore, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))) / 255.0 * 3
    E = col(60, 230, 255) * vein[..., None] * 0.95 + col(175, 95, 255) * (twig * clus * clus2)[..., None] * 0.35 + col(150, 120, 255) * np.clip(spore, 0, 1)[..., None] * 0.8
    save("own_vein_e", E, 88)

# ------------------------------------------------------------------ CAVE / CLIFF crystal veins (v8): the rock's own glow repeated every
# 12-14 m in a visible lattice; cave walls + island cliff get this big sparse map instead (2048 px = a 40 m x 40 m tile, 2nd UV set)
def cave_veins():
    # 4096 px = a 120 m x 120 m tile: the cave / cliff walls are 1.3-2.2 km round, a 40 m tile read as a grid of copies
    n = 4096; Y2, X2 = np.mgrid[0:n, 0:n]
    wx = (X2 + fbm(n, base=6, octaves=3, seed=91) * 70).astype(int) % n
    wy = (Y2 + fbm(n, base=6, octaves=3, seed=92) * 70).astype(int) % n
    def contour(v, w):
        gy, gx = np.gradient(v); g = np.hypot(gx, gy) + 1e-6
        return np.exp(-((v / g) / w) ** 2)
    crack = contour(noise(n, scale=24, aniso=(2.6, 1.0), seed=93)[wy, wx], 3.0)        # mostly level cracks along the strata
    fine = contour(noise(n, scale=48, aniso=(1.0, 1.4), seed=94)[wy, wx], 1.7)
    clus = smoothstep(0.42, 0.72, fbm(n, base=3, octaves=4, seed=95) * 0.5 + 0.5)
    clus2 = smoothstep(0.50, 0.80, fbm(n, base=6, octaves=3, seed=96) * 0.5 + 0.5)
    fade = 0.45 + 0.55 * (fbm(n, base=14, octaves=2, seed=97) * 0.5 + 0.5)
    v1 = np.clip(crack * clus * fade, 0, 1); del crack
    v2 = np.clip(fine * clus * clus2 * 0.7, 0, 1); del fine
    gem = (noise(n, scale=600, seed=98) > 3.1) * clus
    gem = np.array(Image.fromarray((np.clip(gem, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3.5))) / 255.0 * 3.5
    E = col(70, 230, 255) * v1[..., None] * 0.95 + col(170, 100, 255) * v2[..., None] * 0.8 + col(190, 130, 255) * np.clip(gem, 0, 1)[..., None] * 0.9
    save("own_cvein_e", E, 85)

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["hollow"]: hollow(); print("hollow textures written"); raise SystemExit
    if sys.argv[1:] == ["cave"]: cave_veins(); print("cave veins written"); raise SystemExit
    planks(); wood(); bark(); stone(); strata(); moss(); glows(); hollow(); cave_veins()
    print("textures written")
