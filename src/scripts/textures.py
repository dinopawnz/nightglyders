"""Procedural, seamlessly tiling textures for the NightGlyders tree (FFT noise = periodic by construction)."""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

OUT = "/home/claude/ng/tex/"
rng = np.random.default_rng(7)


def fnoise(n, m, beta=2.0, sx=1.0, sy=1.0, lo=0, seed=None):
    r = np.random.default_rng(seed) if seed is not None else rng
    w = r.standard_normal((n, m))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(n)[:, None] * sy
    fx = np.fft.fftfreq(m)[None, :] * sx
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1
    amp = 1 / f ** (beta / 2)
    if lo:
        amp *= (f > lo / n)
    amp[0, 0] = 0
    out = np.real(np.fft.ifft2(F * amp))
    out -= out.min(); out /= out.max()
    return out


def normal_from_h(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    n = np.stack([-gx, gy, nz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


def save(a, name, q=None):
    a = np.clip(a, 0, 1) if a.dtype != np.uint8 else a
    if a.dtype != np.uint8:
        a = (a * 255).astype(np.uint8)
    im = Image.fromarray(a)
    if name.endswith(".jpg"):
        im.convert("RGB").save(OUT + name, quality=q or 88)
    else:
        im.save(OUT + name, optimize=True)


def lerpc(t, stops):
    """t: HxW in 0..1 ; stops: list of (pos, (r,g,b))"""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    ps = [p for p, _ in stops]
    for c in range(3):
        out[..., c] = np.interp(t, ps, [col[c] / 255 for _, col in stops])
    return out


# ------------------------------------------------------------------ BARK (vertical fissures, ancient, mossy crevices)
def bark(N=1024):
    # long vertical plates: strong anisotropy (stretched in v = rows)
    plates = fnoise(N, N, 2.2, sx=1.0, sy=7.0, seed=1)
    ridges = 1 - np.abs(plates * 2 - 1)              # ridge noise -> fissure lines at the zero crossings
    fiss = np.clip((ridges - 0.78) / 0.22, 0, 1) ** 1.6   # deep cracks
    plates2 = fnoise(N, N, 2.0, sx=1.0, sy=4.0, seed=2)
    r2 = 1 - np.abs(plates2 * 2 - 1)
    fiss2 = np.clip((r2 - 0.86) / 0.14, 0, 1)
    detail = fnoise(N, N, 1.3, seed=3)
    grain = fnoise(N, N, 1.0, sx=0.4, sy=6, seed=4)
    big = fnoise(N, N, 2.8, seed=5)
    h = 1.0 - 1.1 * fiss - 0.45 * fiss2 + 0.18 * detail + 0.12 * grain + 0.25 * big
    h = (h - h.min()) / (h.max() - h.min())
    # colour: deep slate-brown bark, blue-grey highlights on plates, mossy teal-violet in the crevices
    moss = fnoise(N, N, 2.4, seed=6)
    col = lerpc(h, [(0.0, (8, 10, 18)), (0.35, (34, 30, 40)), (0.6, (62, 54, 60)), (0.85, (92, 84, 90)), (1.0, (120, 112, 118))])
    mossmask = np.clip((1 - h) * 1.4 - 0.25, 0, 1) * np.clip(moss * 1.8 - 0.5, 0, 1)
    mosscol = np.array([28, 70, 78]) / 255
    col = col * (1 - mossmask[..., None] * 0.7) + mosscol * mossmask[..., None] * 0.7
    tint = fnoise(N, N, 2.6, seed=8)[..., None]
    col *= 0.82 + 0.3 * tint
    save(col, "ng_bark_c.jpg")
    save(normal_from_h(h, 9.0), "ng_bark_n.jpg", 92)
    # emissive: glowing lichen specks sitting in the crevices (tiny, sparse) - cyan / violet
    sp = rng.random((N, N))
    specks = (sp > 0.9965).astype(float)
    specks = ndimage.gaussian_filter(specks, 1.1) * 9
    specks *= np.clip((1 - h) * 2.2 - 0.6, 0, 1)
    hue = fnoise(N, N, 2.5, seed=9)
    e = np.zeros((N, N, 3))
    c1, c2 = np.array([40, 230, 255]) / 255, np.array([170, 90, 255]) / 255
    e = specks[..., None] * (c1 * hue[..., None] + c2 * (1 - hue[..., None]))
    # faint glowing threads following the deepest fissures
    thread = np.clip((ridges - 0.965) / 0.035, 0, 1) * np.clip(moss * 2 - 0.9, 0, 1)
    e += thread[..., None] * c1 * 0.55
    save(np.clip(e, 0, 1), "ng_bark_e.jpg")
    return h


# ------------------------------------------------------------------ WOOD PLANKS (treehouse decks: weathered dark wood, warm)
def planks(N=1024):
    rows = 8
    v = np.linspace(0, 1, N, endpoint=False)[:, None]
    u = np.linspace(0, 1, N, endpoint=False)[None, :]
    row = np.floor(v * rows)
    off = (row * 0.37) % 1
    seam_v = np.abs(((v * rows) % 1) - 0.5) * 2         # 1 at plank edge
    lenpos = (u + off) % 1
    plank_id = row + np.floor((u + off) * 2) * 17
    grain = fnoise(N, N, 1.6, sx=0.15, sy=1.0, seed=11).T  # grain along u
    grain = np.roll(grain, 0, 0)
    knots = fnoise(N, N, 2.5, seed=12)
    edge = np.clip((seam_v - 0.93) / 0.07, 0, 1)
    endseam = np.clip(1 - np.abs(((u + off) * 2 % 1) - 0.0) * 200, 0, 1) + np.clip(1 - np.abs(((u + off) * 2 % 1) - 1.0) * 200, 0, 1)
    grain2 = fnoise(N, N, 0.9, sx=0.05, sy=1.0, seed=14).T
    h = 0.55 + 0.45 * grain + 0.3 * grain2 + 0.12 * knots - 0.6 * edge - 0.4 * np.clip(endseam, 0, 1)
    h = (h - h.min()) / (h.max() - h.min())
    rnd = np.random.default_rng(13).random(4096)
    pv = rnd[(plank_id.astype(int) * 7) % 4096]
    base = lerpc(h, [(0, (20, 13, 10)), (0.45, (66, 44, 32)), (0.75, (98, 68, 46)), (1, (122, 88, 60))])
    base *= (0.78 + 0.35 * pv)[..., None]
    # a cool moonlit cast so it sits in the night
    base = base * np.array([0.92, 0.92, 1.0])
    save(base, "ng_wood_c.jpg")
    save(normal_from_h(h, 6.0), "ng_wood_n.jpg", 92)


# ------------------------------------------------------------------ ROCK (mesa + cave): layered dark basalt, violet veins
def rock(N=1024):
    big = fnoise(N, N, 2.6, seed=21)
    strata = fnoise(N, N, 2.0, sx=6.0, sy=0.6, seed=22)
    det = fnoise(N, N, 1.4, seed=23)
    cr = fnoise(N, N, 2.1, seed=24)
    crack = np.clip((1 - np.abs(cr * 2 - 1) - 0.9) / 0.1, 0, 1)
    h = 0.5 * big + 0.3 * strata + 0.18 * det - 0.35 * crack
    h = (h - h.min()) / (h.max() - h.min())
    col = lerpc(h, [(0, (18, 17, 28)), (0.4, (58, 54, 72)), (0.7, (92, 86, 104)), (1, (128, 120, 136))])
    tint = fnoise(N, N, 2.8, seed=25)[..., None]
    col = col * (0.8 + 0.35 * tint)
    lich = np.clip(fnoise(N, N, 2.3, seed=26) * 2 - 1.1, 0, 1) * np.clip(h * 1.5 - 0.3, 0, 1)
    col = col * (1 - lich[..., None] * 0.5) + np.array([40, 60, 70]) / 255 * lich[..., None] * 0.5
    save(col, "ng_rock_c.jpg")
    save(normal_from_h(h, 7.0), "ng_rock_n.jpg", 92)
    e = crack[..., None] * np.clip(fnoise(N, N, 2.4, seed=27) * 2.4 - 1.3, 0, 1)[..., None] * (np.array([120, 70, 255]) / 255)
    save(np.clip(e * 0.9, 0, 1), "ng_rock_e.jpg")


# ------------------------------------------------------------------ MOSS/GROUND (plaza + cave floor): dark moss with glow flecks
def moss(N=1024):
    a = fnoise(N, N, 2.4, seed=31); b = fnoise(N, N, 1.2, seed=32); c = fnoise(N, N, 2.8, seed=33)
    h = 0.55 * a + 0.35 * b + 0.1 * c
    col = lerpc(h, [(0, (6, 12, 16)), (0.45, (16, 38, 44)), (0.7, (26, 60, 62)), (1, (48, 86, 80))])
    col *= (0.8 + 0.3 * c[..., None])
    save(col, "ng_moss_c.jpg")
    save(normal_from_h(h, 5.0), "ng_moss_n.jpg", 92)
    sp = (rng.random((N, N)) > 0.9975).astype(float)
    sp = ndimage.gaussian_filter(sp, 1.3) * 10 * np.clip(a * 2 - 0.8, 0, 1)
    hue = fnoise(N, N, 2.4, seed=34)[..., None]
    e = sp[..., None] * (np.array([60, 255, 220]) / 255 * hue + np.array([140, 110, 255]) / 255 * (1 - hue))
    save(np.clip(e, 0, 1), "ng_moss_e.jpg")


# ------------------------------------------------------------------ LEAF FROND (alpha): long drooping blade, dark teal, glowing edge/midrib
def leaf(W=512, H=1024):
    y = np.linspace(0, 1, H)[:, None]       # 0 = stem (top of image), 1 = tip
    x = np.linspace(-1, 1, W)[None, :]
    width = np.sin(np.pi * np.clip(y, 0, 1) ** 0.62) ** 0.8 * (1 - 0.35 * y) * 0.62
    width = np.clip(width, 0.001, 1) * 0.95
    edge_noise = fnoise(H, 64, 1.8, seed=41)[:, :1] * 0.08
    inside = np.abs(x) < (width - edge_noise)
    d = np.clip(1 - np.abs(x) / np.maximum(width, 1e-3), 0, 1)
    vein_angle = (np.abs(x) * 0.6 + y * 14) % 1
    veins = np.clip(1 - np.abs(vein_angle - 0.5) * 18, 0, 1) * (np.abs(x) < width * 0.9)
    mid = np.clip(1 - np.abs(x) * 60, 0, 1)
    base = lerpc(d, [(0, (40, 120, 130)), (0.4, (26, 84, 104)), (1, (20, 62, 90))])
    base = base * (1 - 0.25 * veins[..., None]) + np.array([30, 110, 120]) / 255 * (0.35 * veins[..., None])
    base = base * (1 - mid[..., None]) + np.array([60, 160, 170]) / 255 * mid[..., None]
    a = inside.astype(float)
    rgba = np.concatenate([base, a[..., None]], -1)
    save(rgba, "ng_leaf_c.png")
    # emissive: glowing rim + midrib + tip (bioluminescent)
    rim = np.clip(1 - d * 9, 0, 1) * inside
    e = np.array([6, 26, 40]) / 255 * inside[..., None] + rim[..., None] * np.array([40, 220, 255]) / 255 * 0.9 + mid[..., None] * np.array([120, 120, 255]) / 255 * 0.6 * inside[..., None]
    tip = np.clip((y - 0.8) / 0.2, 0, 1) * inside
    e += tip[..., None] * np.array([160, 90, 255]) / 255 * 0.5
    save(np.clip(e, 0, 1), "ng_leaf_e.jpg")


# ------------------------------------------------------------------ GLOW GRADIENT strip (vines, veins, rings, beams): u across, v along
def glowstrips():
    W, H = 64, 512
    v = np.linspace(0, 1, H)[:, None]; u = np.linspace(0, 1, W)[None, :]
    core = np.clip(1 - np.abs(u - 0.5) * 2.2, 0, 1) ** 1.5
    pulse = 0.65 + 0.35 * np.sin(v * np.pi * 18) ** 2
    for name, c1, c2 in [("ng_glow_cyan", (40, 230, 255), (120, 100, 255)), ("ng_glow_violet", (170, 90, 255), (255, 110, 220)),
                         ("ng_glow_gold", (255, 190, 90), (255, 120, 60))]:
        t = v
        col = (np.array(c1) / 255 * (1 - t[..., None]) + np.array(c2) / 255 * t[..., None])
        e = col * (core * pulse)[..., None]
        save(np.clip(e + 0.0, 0, 1), name + ".jpg")


# ------------------------------------------------------------------ NIGHT SKY (equirect 4096x2048): stars, Milky Way, nebula glow
def sky(W=4096, H=2048):
    lat = np.linspace(np.pi / 2, -np.pi / 2, H)[:, None]
    lon = np.linspace(-np.pi, np.pi, W, endpoint=False)[None, :]
    # gradient: deep navy at zenith, indigo/violet at the horizon (NightGlyders navy)
    alt = np.clip(lat / (np.pi / 2), -1, 1)
    base = lerpc((alt + 1) / 2, [(0, (6, 6, 16)), (0.48, (24, 18, 52)), (0.52, (30, 22, 66)), (0.62, (16, 14, 44)), (0.85, (7, 8, 26)), (1, (4, 5, 16))])
    # milky way band: a tilted great circle
    x = np.cos(lat) * np.cos(lon); y = np.cos(lat) * np.sin(lon); z = np.sin(lat) * np.ones_like(lon)
    nrm = np.array([0.35, -0.45, 0.82]); nrm /= np.linalg.norm(nrm)
    dist = np.abs(x * nrm[0] + y * nrm[1] + z * nrm[2])
    band = np.exp(-(dist / 0.17) ** 2)
    neb = fnoise(H, W, 2.2, seed=51); neb2 = fnoise(H, W, 1.6, seed=52); dust = fnoise(H, W, 2.0, seed=53)
    glow = band * (0.45 + 0.75 * neb) * (1 - 0.65 * np.clip(dust * 2.2 - 1.0, 0, 1) * band)
    mw = lerpc(neb2, [(0, (60, 40, 120)), (0.5, (70, 90, 160)), (1, (150, 110, 190))])
    col = base + mw * glow[..., None] * 0.62
    # nebula clouds (soft magenta/teal) off the band
    cl = np.clip(fnoise(H, W, 2.6, seed=54) * 2 - 1.15, 0, 1)
    col += cl[..., None] * np.array([90, 30, 110]) / 255 * 0.35 * np.clip(alt + 0.2, 0, 1)[..., None]
    cl2 = np.clip(fnoise(H, W, 2.6, seed=55) * 2 - 1.2, 0, 1)
    col += cl2[..., None] * np.array([20, 90, 110]) / 255 * 0.3 * np.clip(alt + 0.2, 0, 1)[..., None]
    # stars: many tiny + some bright with halo, more on the band; density corrected for latitude stretch
    r = np.random.default_rng(56)
    nstar = 9000
    sl = np.arcsin(r.uniform(-0.1, 1, nstar))
    so = r.uniform(-np.pi, np.pi, nstar)
    px = ((so + np.pi) / (2 * np.pi) * W).astype(int) % W
    py = ((np.pi / 2 - sl) / np.pi * H).astype(int).clip(0, H - 1)
    mag = r.pareto(2.2, nstar)            # most faint, a few brilliant
    star = np.zeros((H, W))
    np.add.at(star, (py, px), np.clip(0.06 + 0.12 * mag, 0, 3.5))
    k = 9000; cand_y = r.integers(0, H, k * 3); cand_x = r.integers(0, W, k * 3)
    keep = r.random(k * 3) < band[cand_y, cand_x] * 0.55
    np.add.at(star, (cand_y[keep], cand_x[keep]), 0.05 + 0.12 * r.random(keep.sum()))
    halo = ndimage.gaussian_filter(np.where(star > 0.8, star, 0), 2.5) * 5
    s1 = ndimage.gaussian_filter(star, 0.55) * 2.4
    tint = ndimage.gaussian_filter(r.random((H, W)), 0.7)
    starcol = np.stack([s1 * (0.85 + 0.3 * tint) + halo * 0.6, s1 * 0.95 + halo * 0.7, s1 * (1.15 - 0.3 * tint) + halo * 1.0], -1)
    col += np.clip(starcol, 0, 1.4)
    col *= np.clip((alt + 0.08) * 6, 0.25, 1)[..., None] ** 0.4    # slightly darker under the horizon
    save(np.clip(col, 0, 1), "ng_sky.jpg", 90)


# ------------------------------------------------------------------ MOON (albedo for a sphere): pale lavender, craters
def moon(N=1024):
    a = fnoise(N, N * 2, 2.6, seed=61)[:, :N] if False else fnoise(N, 2 * N, 2.6, seed=61)
    b = fnoise(N, 2 * N, 1.6, seed=62)
    m = 0.6 + 0.3 * a + 0.1 * b
    r = np.random.default_rng(63)
    yy, xx = np.mgrid[0:N, 0:2 * N]
    for _ in range(90):
        cx, cy, rr = r.integers(0, 2 * N), r.integers(N * 0.1, N * 0.9), r.integers(6, 60)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rr
        m -= 0.12 * np.exp(-d ** 6) - 0.07 * np.exp(-((d - 1) / 0.12) ** 2)
    col = lerpc(m, [(0.2, (90, 92, 120)), (0.6, (180, 180, 205)), (1, (232, 230, 245))])
    save(col, "ng_moon.jpg")


# ------------------------------------------------------------------ CAVE CRYSTAL + WATER helpers
def water(N=512):
    a = fnoise(N, N, 2.3, seed=71); b = fnoise(N, N, 1.5, seed=72)
    h = 0.7 * a + 0.3 * b
    save(normal_from_h(h, 3.0), "ng_water_n.jpg")
    caust = 1 - np.abs(fnoise(N, N, 2.0, seed=73) * 2 - 1)
    caust = np.clip((caust - 0.8) / 0.2, 0, 1) ** 2
    e = caust[..., None] * np.array([40, 200, 255]) / 255 * 0.7 + np.array([6, 30, 60]) / 255
    save(np.clip(e, 0, 1), "ng_water_e.jpg")


    print("done")


def rings(N=1024):
    """a giant tree cross-section: growth rings, radial cracks, a glowing heart - the floors inside the trunk"""
    y, x = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]
    r = np.sqrt(x * x + y * y); a = np.arctan2(y, x)
    wob = 0.006 * np.sin(a * 3 + r * 4) + 0.003 * np.sin(a * 7 - r * 9) + 0.025 * (fnoise(N, N, 3.0, seed=85) - 0.5)
    rr = r + wob
    ringv = (0.5 + 0.5 * np.sin(rr * 95 + 2 * np.sin(rr * 7))) ** 3
    ringv2 = 0.5 + 0.5 * np.sin(rr * 410)
    grain = fnoise(N, N, 1.4, seed=81)
    crack = np.zeros_like(r)
    rq = np.random.default_rng(82)
    for k in range(7):
        ca = rq.uniform(-np.pi, np.pi); w = rq.uniform(0.004, 0.012); r0 = rq.uniform(0.3, 0.7)
        d = np.abs(((a - ca - 0.015 * np.sin(r * 12 + k)) + np.pi) % (2 * np.pi) - np.pi) * r
        crack = np.maximum(crack, np.clip(1 - d / w, 0, 1) * (r > r0) * (r < 1))
    h = 0.45 + 0.3 * (1 - ringv) + 0.06 * ringv2 + 0.3 * grain - 0.7 * crack
    col = lerpc(h, [(0, (22, 14, 14)), (0.4, (62, 42, 36)), (0.7, (92, 66, 52)), (1, (118, 88, 70))])
    col *= (0.85 + 0.25 * fnoise(N, N, 2.6, seed=83))[..., None]
    col = col * np.array([0.92, 0.9, 1.0])
    save(col, "ng_rings_c.jpg")
    save(normal_from_h(np.clip(h, 0, 1), 4.0), "ng_rings_n.jpg", 92)
    e = crack[..., None] * np.clip(fnoise(N, N, 2.2, seed=84) * 2.5 - 0.8, 0, 1)[..., None] * (np.array([60, 220, 255]) / 255)
    ringglow = np.clip(1 - np.abs(rr - 0.18) / 0.01, 0, 1) + np.clip(1 - np.abs(rr - 0.45) / 0.006, 0, 1) * 0.6
    e += ringglow[..., None] * np.array([150, 100, 255]) / 255 * 0.5
    save(np.clip(e, 0, 1), "ng_rings_e.jpg")


def canvas(N=512):
    """a placeholder painting for the gallery frames: a starry night over a tree (until the real NightGlyder art goes in)"""
    y, x = np.mgrid[0:1:N * 1j, 0:1:N * 1j]
    col = lerpc(y, [(0, (10, 10, 34)), (0.6, (34, 24, 80)), (1, (60, 40, 110))])
    st = (rng.random((N, N)) > 0.995) * rng.random((N, N))
    col += ndimage.gaussian_filter(st, 0.8)[..., None] * 3
    save(col, "ng_canvas.jpg")


if __name__ == "__main__":
    import sys
    for f in (sys.argv[1:] or ['bark','planks','rock','moss','leaf','glowstrips','moon','water','sky','rings','canvas']): globals()[f]()
