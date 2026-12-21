"""v11i: the raid arena's last ice pictures, redrawn for the Root Guardian:
  icr_mandala (the 72 m disc round its feet): a giant snowflake -> a ROOT SIGIL: rings, eight great roots forking out from the middle,
     leaf runes between them, a glowing seed at the centre (cyan glow on navy, violet accents)
  icr_arena's "sapphire" tiles: scattered snowflakes -> scattered glowing seed-and-leaf runes
usage: python3 own_raidtex.py  (rewrites the pictures inside meshy/v3/icr_mandala.glb and icr_arena.glb)"""
import math, io, random
import cairocffi as cairo
import numpy as np
from PIL import Image, ImageFilter
import pygltflib
random.seed(7)
CY, VI, NAVY = (0.42, 0.95, 1.0), (0.72, 0.45, 1.0), (0.035, 0.03, 0.10)

def surf(n):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n); c = cairo.Context(s); c.set_source_rgb(*NAVY); c.paint(); return s, c
def glowify(s, n, blur):
    a = np.frombuffer(s.get_data(), np.uint8).reshape(n, n, 4)[:, :, [2, 1, 0]].copy()
    im = Image.fromarray(a); g = im.resize((n // 4, n // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur)).resize((n, n), Image.BILINEAR)
    out = np.clip(a.astype(np.int32) + (np.asarray(g).astype(np.int32) * 0.9).astype(np.int32), 0, 255).astype(np.uint8)
    return Image.fromarray(out)

def branch(c, x, y, ang, L, w, depth, col):
    """a wandering root that forks"""
    pts = [(x, y)]; a = ang
    for k in range(10):
        a += random.uniform(-0.16, 0.16); x += math.cos(a) * L / 10; y += math.sin(a) * L / 10; pts.append((x, y))
    c.set_source_rgb(*col); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(*pts[0])
    for i in range(1, len(pts) - 1, 2): c.curve_to(pts[i][0], pts[i][1], pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
    c.stroke()
    if depth > 0:
        for f in (0.45, 0.75):
            i = int(f * (len(pts) - 1)); sgn = random.choice((-1, 1))
            branch(c, pts[i][0], pts[i][1], ang + sgn * random.uniform(0.35, 0.7), L * 0.45, w * 0.55, depth - 1, col)

def leaf_rune(c, x, y, r, rot, col):
    c.save(); c.translate(x, y); c.rotate(rot); c.set_source_rgb(*col); c.set_line_width(r * 0.12)
    c.arc(0, 0, r * 0.28, 0, 2 * math.pi); c.fill()
    for k in range(3):
        c.save(); c.rotate(k * 2 * math.pi / 3)
        c.move_to(0, -r * 0.35); c.curve_to(r * 0.45, -r * 0.6, r * 0.25, -r * 1.05, 0, -r * 1.2); c.curve_to(-r * 0.25, -r * 1.05, -r * 0.45, -r * 0.6, 0, -r * 0.35); c.stroke()
        c.restore()
    c.restore()

def mandala(n=2048):
    s, c = surf(n); C = n / 2
    for r, w, col in ((0.985, 10, CY), (0.93, 4, VI), (0.52, 7, CY), (0.47, 3, VI), (0.16, 5, CY)):
        c.set_source_rgb(*col); c.set_line_width(w); c.arc(C, C, r * C, 0, 2 * math.pi); c.stroke()
    for k in range(8):
        a = k * math.pi / 4 - math.pi / 2
        branch(c, C + math.cos(a) * 0.16 * C, C + math.sin(a) * 0.16 * C, a, 0.78 * C, 16, 2, CY)
    for k in range(8):                       # leaf runes between the roots, on the middle ring
        a = k * math.pi / 4 - math.pi / 2 + math.pi / 8
        leaf_rune(c, C + math.cos(a) * 0.72 * C, C + math.sin(a) * 0.72 * C, 0.07 * C, a + math.pi / 2, VI)
        for j in (-1, 1):
            b = a + j * 0.13
            c.set_source_rgb(*CY); c.arc(C + math.cos(b) * 0.955 * C, C + math.sin(b) * 0.955 * C, 7, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(*VI); c.arc(C, C, 0.09 * C, 0, 2 * math.pi); c.fill()            # the seed at the heart
    c.set_source_rgb(*CY); c.arc(C, C, 0.05 * C, 0, 2 * math.pi); c.fill()
    return glowify(s, n, 10)

def tiles(n=1024):
    s, c = surf(n)
    for k in range(9):
        x, y, r = random.uniform(0, n), random.uniform(0, n), random.uniform(28, 70)
        for dx in (-n, 0, n):
            for dy in (-n, 0, n): leaf_rune(c, x + dx, y + dy, r, random.uniform(0, 6.28), CY if k % 3 else VI)
    return glowify(s, n, 6)

def swap(path, wanted):
    g = pygltflib.GLTF2().load(path); blob = g.binary_blob(); new = bytearray()
    by_view = {im.bufferView: im for im in g.images}
    for i, bv in enumerate(g.bufferViews):
        d = blob[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength]
        im = by_view.get(i)
        if im is not None and im.name in wanted:
            o = io.BytesIO(); wanted[im.name].convert("RGB").save(o, "JPEG", quality=90); d = o.getvalue(); print("  replaced", im.name)
        while len(new) % 4: new.append(0)
        bv.byteOffset = len(new); bv.byteLength = len(d); new.extend(d)
    g.buffers[0].byteLength = len(new); g.set_binary_blob(bytes(new)); g.save_binary(path)
V3 = "/home/claude/ng/meshy/v3/"
m = mandala(); m.save("/home/claude/ng/tmp/r11/tex_mandala.png")
t = tiles(); t.save("/home/claude/ng/tmp/r11/tex_tiles.png")
swap(V3 + "icr_mandala.glb", {"snowfloor": m})
swap(V3 + "icr_arena.glb", {"sapphire": t, "sapphire_n": Image.new("RGB", (64, 64), (128, 128, 255))})
