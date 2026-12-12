"""v11 TREEHOUSE textures: the top of the tree is closer to the sun, so it gets a WARM golden palette (honey wood, red-brown
shingle roofs, amber glowing windows, violet banners) and a golden-hour sky dome.  Same tiling rules as own_tex.py (1024 px,
seamless).  usage: python3 own_suntex.py"""
import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
import own_tex as T
from own_tex import noise, fbm, normal_map, save, lerp, col, smoothstep, N, X, Y
rng = np.random.default_rng(1104)

# ------------------------------------------------------------------ SUN PLANKS: honey-gold deck boards (u = along the boards), 4 m tile
def sunplanks():
    rows = 8; bh = N // rows; gap = 3; bev = 9
    H = np.zeros((N, N)); C = np.zeros((N, N, 3)); GAP = np.zeros((N, N))
    grain = fbm(base=3, octaves=6, aniso=(14, 0.8), seed=111); fine = fbm(base=24, octaves=3, aniso=(10, 1), seed=112)
    blot = fbm(base=2, octaves=3, seed=113)
    dark, mid, light = col(92, 52, 26), col(168, 104, 52), col(232, 172, 98)
    for r in range(rows):
        y0 = r * bh; cuts = [int(rng.integers(0, N))]
        while True:
            L = int(rng.integers(360, 660))
            if cuts[-1] + L >= cuts[0] + N - 300: break
            cuts.append(cuts[-1] + L)
        cuts = [c % N for c in cuts]
        for k, c0 in enumerate(cuts):
            c1 = cuts[(k + 1) % len(cuts)]; length = (c1 - c0) % N or N
            xs = (np.arange(length) + c0) % N; ys = np.arange(y0, y0 + bh)
            yy, xx = np.meshgrid(ys, xs, indexing="ij")
            de = np.minimum(np.minimum(yy - y0, y0 + bh - 1 - yy), np.minimum(np.arange(length)[None, :], length - 1 - np.arange(length)[None, :]))
            h = smoothstep(gap - 0.5, gap + bev, de); g = (de < gap).astype(float)
            shade = rng.uniform(-0.12, 0.12); hue = rng.uniform(-0.06, 0.06)
            t = 0.5 + 0.30 * grain[yy, xx] + 0.10 * fine[yy, xx] + shade + 0.08 * blot[yy, xx]
            c = lerp(dark, mid, t * 1.6) * (t < 0.62)[..., None] + lerp(mid, light, (t - 0.62) * 2.4) * (t >= 0.62)[..., None]
            c = c * (1 + np.array([hue, 0, -hue]))
            if rng.random() < 0.35:
                kx, ky = rng.uniform(0.2, 0.8) * length, rng.uniform(0.3, 0.7) * bh
                d = np.hypot((np.arange(length)[None, :] - kx) / 1.6, yy - y0 - ky)
                c = lerp(c, dark * 0.9, np.exp(-(d / 9) ** 2) * 0.8 + 0.25 * (0.5 + 0.5 * np.cos(d * 0.9)) * np.exp(-(d / 26) ** 2))
            H[yy, xx] = h * (0.92 + 0.08 * grain[yy, xx]); C[yy, xx] = c; GAP[yy, xx] = g
    C = C * (0.6 + 0.4 * H[..., None]) + col(30, 14, 6) * GAP[..., None]
    save("own_sunplank_c", C); save("own_sunplank_n", normal_map(H * 6 + grain * 0.35 + fine * 0.15, 1.2), 92)

# ------------------------------------------------------------------ SUN WOOD: warm carved wood grain for beams, posts, rails (u = along the grain)
def sunwood():
    g1 = fbm(base=3, octaves=7, aniso=(9, 1), seed=121); g2 = fbm(base=14, octaves=4, aniso=(6, 1), seed=122)
    ridges = 1 - np.clip(np.abs(noise(scale=26, aniso=(10, 1), seed=123)), 0, 1.6) / 1.6
    H = 0.45 * g1 + 0.35 * ridges + 0.2 * g2; t = (H - H.min()) / (H.max() - H.min())
    dark, mid, light = col(70, 36, 18), col(150, 88, 44), col(214, 150, 86)
    C = lerp(lerp(dark, mid, t * 1.7), light, (t - 0.6) * 2.2) * (1 + 0.06 * fbm(base=3, octaves=3, seed=124))[..., None]
    save("own_sunwood_c", C); save("own_sunwood_n", normal_map(H * 5, 1.4), 92)

# ------------------------------------------------------------------ SIDING: vertical board-and-batten house walls (u across, v up), 3 m tile
def siding():
    nb = 12; bw = N // nb
    grain = fbm(base=3, octaves=6, aniso=(0.8, 14), seed=131); fine = fbm(base=24, octaves=3, aniso=(1, 10), seed=132)
    C = np.zeros((N, N, 3)); H = np.zeros((N, N))
    base_dk, base_lt = col(120, 66, 34), col(204, 140, 78)
    for b in range(nb):
        x0 = b * bw; xs = np.arange(x0, x0 + bw); shade = rng.uniform(-0.1, 0.1)
        t = 0.5 + 0.3 * grain[:, xs] + 0.1 * fine[:, xs] + shade
        C[:, xs] = lerp(base_dk, base_lt, t)
        d = np.minimum(xs - x0, x0 + bw - 1 - xs)[None, :]
        H[:, xs] = smoothstep(1, 10, d) * 0.6
    # battens over every seam (raised, darker)
    for b in range(nb):
        x = b * bw; xs = (np.arange(-9, 10) + x) % N
        C[:, xs] = C[:, xs] * 0.72; H[:, xs] = 1.0 - (np.abs(np.arange(-9, 10)) / 10.0)[None, :] ** 2 * 0.3
    save("own_siding_c", C); save("own_siding_n", normal_map(H * 8 + grain * 0.3, 1.2), 92)

# ------------------------------------------------------------------ SHINGLES: rounded wooden roof shingles in courses (u along the eave, v up the slope), 3 m tile
def shingles():
    rows = 12; rh = N // rows; C = np.zeros((N, N, 3)); H = np.zeros((N, N))
    moss = smoothstep(0.6, 1.4, fbm(base=3, octaves=4, seed=141))
    for r in range(rows):
        y0 = r * rh; off = (rh // 1) * (r % 2) // 2
        nw = 8; w = N // nw
        for k in range(nw):
            x0 = (k * w + off * 2) % N; shade = rng.uniform(-0.14, 0.14); hue = rng.uniform(-0.05, 0.05)
            xs = (np.arange(w) + x0) % N; ys = np.arange(y0, y0 + rh)
            yy, xx = np.meshgrid(ys, xs, indexing="ij")
            lx = np.arange(w)[None, :] / w - 0.5; ly = (yy - y0) / rh       # ly 0 = lower (eave) end of this course in the picture
            edge = np.sqrt(np.maximum(0, 1 - (2 * lx) ** 2)) * 0.35        # rounded butt end
            inside = (ly > 0.04 + 0.35 - edge) | (ly > 0.4)
            h = np.where(inside, 0.4 + 0.6 * (ly), 0.0) * (np.abs(lx) < 0.47)
            t = 0.5 + shade + 0.25 * fbm(base=8, octaves=3, aniso=(1, 6), seed=150 + r)[yy, xx]
            c = lerp(col(70, 26, 18), col(168, 74, 40), t) * (1 + np.array([hue, 0, -hue]))
            C[yy, xx] = np.where(h[..., None] > 0, c, col(28, 12, 8)); H[yy, xx] = np.maximum(H[yy, xx], h)
    C = lerp(C, col(96, 120, 52) * (0.6 + 0.4 * H[..., None]), moss * 0.35 * H)
    C = np.flipud(C); H = np.flipud(H)            # rounded butt ends at the bottom of the picture = down the slope
    save("own_shingle_c", C); save("own_shingle_n", normal_map(H * 10, 1.3), 92)

# ------------------------------------------------------------------ WINDOW: one tile = one window (amber glass, dark frame, mullions) - used as colour AND glow
def window():
    n = 256; u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    frame = (u < 0.07) | (u > 0.93) | (v < 0.07) | (v > 0.93) | (np.abs(u - 0.5) < 0.025) | (np.abs(v - 0.45) < 0.025)
    glow = 0.75 + 0.25 * np.exp(-((u - 0.5) ** 2 + (v - 0.55) ** 2) / 0.12)
    curtain = smoothstep(0.32, 0.18, np.abs(u - 0.5)) * 0.0
    C = col(255, 196, 96) * glow[..., None] - curtain[..., None] * 0.2
    C = np.where(frame[..., None], col(44, 20, 10), C)
    save("own_window_c", C)
    E = np.where(frame[..., None], 0.0, col(255, 170, 70) * glow[..., None])
    save("own_window_e", E)

# ------------------------------------------------------------------ BANNER: violet cloth, gold border and a winged glider emblem (u 0..1 across, v 0..1 up)
def banner():
    W_, H_ = 256, 512
    im = Image.new("RGB", (W_, H_), (58, 22, 96)); d = ImageDraw.Draw(im)
    for k in range(0, H_, 4): d.line([(0, k), (W_, k)], fill=(62 + (k // 4) % 3 * 3, 24, 102))
    d.rectangle([10, 10, W_ - 11, H_ - 60], outline=(236, 182, 86), width=7)
    cx, cy = W_ // 2, 200
    # the emblem: a glider seen from below - two swept wings, a round body, a little crest (our own shape)
    wing = [(cx, cy - 8), (cx - 110, cy - 58), (cx - 96, cy - 8), (cx - 104, cy + 34), (cx - 40, cy + 22), (cx, cy + 40)]
    d.polygon(wing, fill=(236, 182, 86)); d.polygon([(2 * cx - x, y) for x, y in wing], fill=(236, 182, 86))
    d.ellipse([cx - 22, cy - 40, cx + 22, cy + 52], fill=(255, 214, 120))
    d.polygon([(cx - 14, cy - 34), (cx, cy - 74), (cx + 14, cy - 34)], fill=(255, 214, 120))
    d.ellipse([cx - 70, cy - 120, cx + 70, cy + 120], outline=(236, 182, 86), width=4)
    # swallow-tail bottom (the mesh is cut the same way; this just darkens the edge)
    d.polygon([(0, H_ - 60), (cx, H_ - 10), (W_, H_ - 60), (W_, H_), (0, H_)], fill=(30, 10, 50))
    a = np.asarray(im).astype(float) / 255
    save("own_banner_c", a)
    gold = (a[..., 0] > 0.8) & (a[..., 1] > 0.6)
    save("own_banner_e", np.where(gold[..., None], col(255, 190, 90), a * 0.35))

# ------------------------------------------------------------------ SKY: golden hour (equirectangular, 2048 x 1024): sun low in the west, peach horizon,
# rose band, violet-blue zenith, soft streaky clouds lit gold from below.  Only players up in the treehouse see it.
def sky():
    w, h = 2048, 1024
    lon = (np.arange(w) + 0.5) / w * 2 * math.pi; lat = (0.5 - (np.arange(h) + 0.5) / h) * math.pi
    LON, LAT = np.meshgrid(lon, lat)
    el = LAT                                                   # elevation
    SUN_LON, SUN_EL = math.radians(250), math.radians(6)
    cosang = np.sin(el) * math.sin(SUN_EL) + np.cos(el) * math.cos(SUN_EL) * np.cos(LON - SUN_LON)
    ang = np.arccos(np.clip(cosang, -1, 1))
    t = np.clip(el / (math.pi / 2), -1, 1)
    zen, mid, rose, hor, below = col(40, 44, 120), col(110, 80, 170), col(236, 120, 140), col(255, 176, 92), col(120, 60, 70)
    C = np.where((t >= 0)[..., None], lerp(lerp(hor, rose, t * 7), lerp(mid, zen, (t - 0.35) * 1.6), (t - 0.12) * 4), lerp(hor, below, -t * 5))
    # warm glow round the sun + the sun disk
    C = C + col(255, 150, 60) * (np.exp(-ang / 0.55) * 0.55)[..., None] + col(255, 220, 150) * (np.exp(-ang / 0.12) * 0.6)[..., None]
    C = np.where((ang < 0.045)[..., None], col(255, 246, 214), C)
    # clouds: streaky fbm in a band above the horizon, gold underneath toward the sun
    small = fbm(n=1024, base=3, octaves=6, aniso=(1, 5), seed=161)
    cl = np.asarray(Image.fromarray(((small - small.min()) / (small.max() - small.min()) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.0
    band = smoothstep(0.0, 0.05, el) * smoothstep(0.55, 0.15, el)
    m = smoothstep(0.55, 0.75, cl) * band
    lit = lerp(col(150, 90, 150), col(255, 190, 120), np.clip(np.exp(-ang / 1.2) * 1.4, 0, 1))
    C = lerp(C, lit, m * 0.85)
    Image.fromarray((np.clip(C, 0, 1) * 255).astype(np.uint8)).save(T.OUT + "own_sky_gold.jpg", "JPEG", quality=88)

if __name__ == "__main__":
    sunplanks(); sunwood(); siding(); shingles(); window(); banner(); sky(); print("sun textures done")

# ------------------------------------------------------------------ SUN BARK: the treehouse's great trunk - our bark relief, recoloured warm brown
def sunbark():
    a = np.asarray(Image.open(T.OUT + "own_bark_c.jpg").convert("RGB")).astype(float) / 255
    lum = a.mean(-1); lum = (lum - lum.min()) / (lum.max() - lum.min() + 1e-9)
    C = lerp(lerp(col(46, 24, 14), col(120, 70, 38), lum * 1.6), col(196, 138, 84), (lum - 0.62) * 2.4)
    save("own_sunbark_c", C)
if __name__ == "__main__" and "sunbark" in __import__("sys").argv: sunbark()

# ------------------------------------------------------------------ RUG: a woven rug (one tile = one rug): burgundy field, gold borders, violet medallions
def rug():
    w, h = 256, 512
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    C = np.zeros((h, w, 3)) + col(128, 30, 38)
    weave = 0.92 + 0.08 * (np.sin(u * w * 1.6) * np.sin(v * h * 1.6))
    bx = np.minimum(u, 1 - u); by = np.minimum(v, 1 - v); b = np.minimum(bx * 2, by)
    C = np.where(((b > 0.05) & (b < 0.085))[..., None], col(230, 170, 70), C)
    C = np.where(((b > 0.11) & (b < 0.125))[..., None], col(90, 40, 120), C)
    C = np.where((b < 0.045)[..., None], col(70, 20, 30), C)
    for cy in (0.3, 0.5, 0.7):
        d = np.abs(u - 0.5) * 2 + np.abs(v - cy) * 4.2
        C = np.where(((d > 0.32) & (d < 0.42))[..., None], col(232, 176, 80), C)
        C = np.where((d < 0.2)[..., None], col(110, 50, 150), C)
        C = np.where(((d > 0.2) & (d < 0.26))[..., None], col(240, 200, 120), C)
    fr = (v < 0.02) | (v > 0.98)
    C = np.where(fr[..., None], col(220, 200, 160) * (0.7 + 0.3 * (np.sin(u * 400) > 0))[..., None], C)
    save("own_rug_c", C * weave[..., None])
if __name__ == "__main__" and "rug" in __import__("sys").argv: rug()

# ------------------------------------------------------------------ PAPER (paper lanterns: warm paper with bamboo ribs; u round, v up) and STAINED GLASS
def paper():
    w, h = 256, 256
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    fib = fbm(n=256, base=6, octaves=4, seed=171) * 0.06
    ribs = np.exp(-((v * 6) % 1 - 0.5) ** 2 / 0.004) * 0.35
    C = (0.92 + fib - ribs)[..., None] * np.array([1.0, 0.86, 0.66])
    save("own_paper_c", C)
def stained():
    w = h = 256; im = Image.new("RGB", (w, h), (20, 12, 8)); d = ImageDraw.Draw(im)
    pal = [(250, 190, 70), (230, 110, 60), (140, 70, 190), (70, 160, 200), (240, 220, 140), (190, 60, 90)]
    r_ = np.random.default_rng(5)
    cx, cy = w / 2, h * 0.42
    for k in range(12):                                         # a sun of glass petals round a gold heart
        a0, a1 = k * 30, k * 30 + 30
        d.pieslice([cx - 120, cy - 120, cx + 120, cy + 120], a0, a1, fill=pal[k % 2 + 2 * (k % 3 == 0)], outline=(20, 12, 8), width=5)
    d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(255, 210, 90), outline=(20, 12, 8), width=6)
    for y0 in range(int(cy + 110), h, 34):
        for x0 in range(0, w, 42):
            d.rectangle([x0 + 3, y0 + 3, x0 + 39, y0 + 31], fill=pal[int(r_.integers(0, len(pal)))], outline=(20, 12, 8), width=4)
    a = np.asarray(im).astype(float) / 255
    save("own_stained_c", a)
if __name__ == "__main__" and "glass" in __import__("sys").argv: paper(); stained()

def plaster():
    m = fbm(base=4, octaves=6, seed=181); m2 = fbm(base=30, octaves=3, seed=182)
    C = lerp(col(214, 186, 150), col(246, 228, 196), 0.5 + 0.22 * m + 0.08 * m2)
    save("own_plaster_c", C); save("own_plaster_n", normal_map(m * 0.6 + m2 * 0.25, 1.0), 92)

# ------------------------------------------------------------------ v11b prop textures: quilt, book spines, leaves, terracotta, iron
def props_tex():
    r_ = np.random.default_rng(9)
    # QUILT: patchwork squares (warm reds, golds, plums, creams) with stitched seams; one tile = 1 m
    n = 512; C = np.zeros((n, n, 3)); k = 8; s = n // k
    pal = [col(170, 50, 50), col(220, 160, 70), col(120, 60, 130), col(236, 214, 170), col(70, 110, 150), col(190, 100, 60)]
    for i in range(k):
        for j in range(k):
            c = pal[int(r_.integers(0, len(pal)))]; blk = np.ones((s, s, 3)) * c
            pat = int(r_.integers(0, 3)); yy, xx = np.mgrid[0:s, 0:s] / s
            if pat == 1: blk = np.where(((xx + yy) % 0.25 < 0.08)[..., None], blk * 0.8, blk)
            if pat == 2: blk = np.where((np.hypot(xx - 0.5, yy - 0.5) < 0.22)[..., None], pal[int(r_.integers(0, len(pal)))], blk)
            C[i * s:(i + 1) * s, j * s:(j + 1) * s] = blk
    seam = (np.mgrid[0:n, 0:n][0] % s < 3) | (np.mgrid[0:n, 0:n][1] % s < 3)
    stitch = ((np.mgrid[0:n, 0:n][0] % s == 6) | (np.mgrid[0:n, 0:n][1] % s == 6)) & ((np.mgrid[0:n, 0:n][0] + np.mgrid[0:n, 0:n][1]) % 8 < 4)
    C = np.where(seam[..., None], C * 0.55, C); C = np.where(stitch[..., None], col(245, 230, 200), C)
    C = C * (0.92 + 0.08 * fbm(n=n, base=20, octaves=3, seed=191))[..., None]
    save("own_quilt_c", C)
    # BOOKS: 16 spines across the tile (u), v = up the spine; gold bands + a title block
    w, h = 512, 256; C = np.zeros((h, w, 3)); bw = w // 16
    bpal = [col(130, 30, 30), col(40, 70, 120), col(40, 100, 60), col(110, 70, 30), col(90, 40, 110), col(160, 120, 50), col(30, 30, 40), col(150, 70, 60)]
    for b in range(16):
        c = bpal[int(r_.integers(0, len(bpal)))] * r_.uniform(0.8, 1.15); blk = np.ones((h, bw, 3)) * c
        yy = np.arange(h)[:, None]
        for y0 in (int(h * 0.12), int(h * 0.82)): blk[y0:y0 + 6] = col(230, 180, 80)
        blk[int(h * 0.4):int(h * 0.58), 4:bw - 4] = blk[int(h * 0.4):int(h * 0.58), 4:bw - 4] * 0.6 + col(230, 190, 110) * 0.4
        shade = 0.75 + 0.25 * np.sin(np.linspace(0, math.pi, bw))[None, :, None]
        C[:, b * bw:(b + 1) * bw] = blk * shade
    save("own_book_c", np.clip(C, 0, 1))
    # LEAF: green with a midrib and veins (u across the leaf, v along it)
    w = h = 256; u, v = np.meshgrid(np.linspace(-1, 1, w), np.linspace(0, 1, h))
    base = lerp(col(40, 110, 40), col(120, 190, 80), 0.5 + 0.5 * v)[...] if False else None
    C = np.zeros((h, w, 3)) + col(56, 130, 50)
    C = lerp(C, col(130, 200, 90), (1 - np.abs(u)) * 0.5)
    rib = np.exp(-(u / 0.03) ** 2); veins = np.exp(-(((np.abs(u) * 1.2 - (v * 4) % 1 * 0.9) / 0.05) ** 2)) * (np.abs(u) < 0.9)
    C = lerp(C, col(190, 230, 140), np.clip(rib * 0.8 + veins * 0.35, 0, 1))
    save("own_leaf_c", C)
    # TERRACOTTA
    m = fbm(base=6, octaves=5, seed=192)
    save("own_terra_c", lerp(col(150, 70, 40), col(205, 115, 70), 0.5 + 0.25 * m))
if __name__ == "__main__" and "props" in __import__("sys").argv: props_tex()

# ------------------------------------------------------------------ v11c GLASS (no frame in the texture: the kit's bars + casing are geometry)
def glass():
    """own_glass: a warm lit room seen through old glass - curtains drawn back to both sides with soft folds, a lamp glow,
    a darker sill line, a faint sheen streak.  own_glassn: the night sky seen from inside (deep blue, a few stars, frost)."""
    n = 256; v, u = np.mgrid[0:n, 0:n] / (n - 1.0); v = 1 - v          # u across, v up (v = 0 at the bottom)
    glow = np.exp(-((u - 0.5) ** 2 * 3.0 + (v - 0.62) ** 2 * 4.0))
    room = lerp(col(150, 70, 30), col(255, 200, 110), 0.25 + 0.75 * glow)
    # curtains: two drapes, gathered by a tie at 40 % height, folds = a sine in u that tightens toward the tie
    for side in (0, 1):
        x = u if side == 0 else 1 - u
        edge = 0.2 + 0.1 * np.abs(v - 0.42) ** 1.2 * 2.2                  # the drape's inner edge bows in above and below the tie
        m = smoothstep(edge + 0.02, edge - 0.01, x)
        folds = 0.5 + 0.5 * np.sin(x / np.maximum(edge, 0.05) * 9.0 * math.pi)
        cur = lerp(col(120, 36, 40), col(200, 80, 70), 0.35 + 0.45 * folds + 0.2 * glow)
        room = lerp(room, cur, m)
        tie = (np.abs(v - 0.42) < 0.018) & (x < edge)
        room = np.where(tie[..., None], col(230, 180, 80), room)
    room = room * (0.82 + 0.18 * smoothstep(0.0, 0.25, v))[..., None]      # a little darker at the bottom (the sill inside)
    sheen = np.exp(-((u + v * 0.6 - 0.95) ** 2) / 0.004) * 0.18
    C = np.clip(room + sheen[..., None], 0, 1)
    save("own_glass_c", C); save("own_glass_e", C * 0.95)
    sky = lerp(col(10, 14, 48), col(46, 58, 120), v)
    r_ = np.random.default_rng(31); st = np.zeros((n, n))
    for _ in range(26):
        i, j = r_.integers(0, n, 2); st[max(0, i - 1):i + 2, max(0, j - 1):j + 2] += r_.uniform(0.4, 1.0) * np.array([[0.3, 0.6, 0.3], [0.6, 1, 0.6], [0.3, 0.6, 0.3]])[:min(3, n - i + 1), :min(3, n - j + 1)][:st[max(0, i - 1):i + 2, max(0, j - 1):j + 2].shape[0], :st[max(0, i - 1):i + 2, max(0, j - 1):j + 2].shape[1]]
    frost = smoothstep(0.75, 1.0, np.maximum(np.abs(u - 0.5), np.abs(v - 0.5)) * 2) * 0.35
    G = sky + st[..., None] * col(255, 240, 210) + frost[..., None] * col(180, 200, 255)
    save("own_glassn_c", np.clip(G, 0, 1))
if __name__ == "__main__" and "glass2" in __import__("sys").argv: glass()
