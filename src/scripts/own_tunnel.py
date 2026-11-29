"""OUR OWN DOORWAY TUNNELS through the trunk wall (replace the Meshy cut faces + the root_arch door frames):
an arched bark-lined passage (walls + round ceiling), carved wooden ribs, cyan glow lines along both walls, and a carved arch
frame at BOTH mouths that sits on the real bark edge (measured by casting rays at the cleaned Meshy trunk) so no cut edge shows.
Deck doors: the deck's own planks are the tunnel floor.  The front gate gets a stone floor at the Root Hall's height (0.4).
Each tunnel is built in WORLD space (placed at the origin).  Solid shape = the lining + the frames (exact same surfaces).
usage: bvenv/bin/python own_tunnel.py"""
import bpy  # noqa (BVH)
import sys, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import *
from own_common import *
import pygltflib

def load_world(name, y0, sxz, sy, ry):
    g = pygltflib.GLTF2().load(V3 + name + ".glb"); blob = g.binary_blob(); Vs, Fs, o = [], [], 0
    import own_trunk_clean as tc
    c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    W = np.array([[c * sxz, 0, s * sxz, 0], [0, sy, 0, y0], [-s * sxz, 0, c * sxz, 0], [0, 0, 0, 1]])
    for mi, M in tc.node_mats(g):
        for pr in g.meshes[mi].primitives:
            a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            v = np.frombuffer(blob, dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(np.float64)
            Mw = W @ M; v = (Mw[:3, :3] @ v.T).T + Mw[:3, 3]
            ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
            f = np.frombuffer(blob, dtype={5125: np.uint32, 5123: np.uint16}[ia.componentType], count=ia.count, offset=(ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3)
            Vs.append(v); Fs.append(f.astype(np.int64) + o); o += len(v)
    return np.concatenate(Vs), np.concatenate(Fs)
_parts = [load_world("trunk_base_e", -6.0, 130, 70, 0.0), load_world("trunk_mid_e", 72.0, 148, 74, 25.0), load_world("crown_fork_e", 200.0, 124, 82, 0.0)]
_V = np.concatenate([p[0] for p in _parts]); _o = np.cumsum([0] + [len(p[0]) for p in _parts])
_F = np.concatenate([p[1] + _o[i] for i, p in enumerate(_parts)])
BARK = BVHTree.FromPolygons([Vector(p) for p in _V], _F.tolist(), epsilon=0.0)

def bark_r(u, s, lat, y, start=170.0):
    """the bark surface along a radial line (offset sideways by lat at height y): first hit coming in from outside"""
    o = u * start + s * lat; o[1] = y
    loc, n, i, d = BARK.ray_cast(Vector(o), Vector(-u), start)
    return None if loc is None else float(np.dot(np.array(loc), u))

def outline(hw, H, step=0.5):
    """the door's outline in its own plane: (lat, h) from the right foot, up, over the round arch, down to the left foot"""
    pts = []
    straight = H - hw
    n1 = max(2, int(straight / step))
    for k in range(n1 + 1): pts.append((hw, straight * k / n1))
    na = max(8, int(math.pi * hw / step))
    for k in range(1, na):
        t = math.pi * k / na; pts.append((hw * math.cos(t), straight + hw * math.sin(t)))
    for k in range(n1 + 1): pts.append((-hw, straight * (1 - k / n1)))
    return np.array(pts)

def tunnel(name, az, yf, hw, H, stone_floor=False):
    a = math.radians(az); u = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-math.sin(a), 0, math.cos(a)])
    vis = Geo(); sol = Geo()
    OL = outline(hw - 0.05, H - 0.05)                         # the lining sits 5 cm inside the bark's hole
    # where each outline point meets the bark (outside) and our hollow wall (inside)
    rb, ra = [], []
    for lat, h in OL:
        y = yf + h
        # measure just outside the hole (the hole's own edge), a little further out too: take the furthest (bark knobs)
        ln = math.hypot(lat, max(h - (H - hw), 0)) if h > H - hw else abs(lat)
        cands = []
        for extra in (0.35, 0.9, 1.6):
            if h > H - hw:
                f = (hw + extra) / hw; q = (lat * f, (H - hw) + (h - (H - hw)) * f)
            else: q = (math.copysign(hw + extra, lat), h)
            r = bark_r(u, s, q[0], yf + q[1])
            if r is not None: cands.append(r)
        rb.append(max(cands) if cands else outer(az, y))
        azp = az + math.degrees(math.atan2(lat, 50.0))
        ra.append(wall(azp, y))
    rb = np.array(rb); ra = np.array(ra)
    # smooth the measured rim a little along the outline (frames follow it without kinks), never inside the hollow
    k = np.ones(5) / 5; rbs = np.convolve(np.pad(rb, 2, mode="edge"), k, mode="valid"); rb = np.maximum(rb, rbs)
    rb = np.maximum(rb, ra + 3.0)
    # ------------------------------------------------ lining: rows = along the outline, columns = from the hollow out to the bark
    NC = 14
    T = np.linspace(0, 1, NC)
    P = np.zeros((len(OL), NC, 3))
    for j, (lat, h) in enumerate(OL):
        r0, r1 = ra[j] - 0.4, rb[j] + 0.2
        for c_, t in enumerate(T):
            P[j, c_] = u * (r0 + (r1 - r0) * t) + s * lat + [0, yf + h, 0]
    if not stone_floor: P[0, :, 1] = P[-1, :, 1] = yf - 0.05          # tuck the wall feet under the planks
    ol_len = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(OL, axis=0), axis=1))])
    UV = np.stack([np.einsum("ijk,k->ij", P, u) / 4.0, np.broadcast_to(ol_len[:, None] / 4.0, P.shape[:2])], -1)
    grid(vis, "bark_plain", P, UV, flip=True); grid(sol, "x", P, UV)     # v8: plain bark (the old bark glow repeated as a grid)
    # check the lining faces inward (towards the tunnel's middle line): flip if needed
    p = vis.parts["bark_plain"]; Vb = p["V"][-1]; Nb = p["N"][-1]
    mid = u * (0.5 * (ra.mean() + rb.mean())) + [0, yf + (H - hw) * 0.5, 0]
    to_c = (mid - Vb); to_c -= np.outer(to_c @ u, u)
    if np.mean(np.einsum("ij,ij->i", Nb, to_c)) < 0:
        p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -Nb
    # ------------------------------------------------ carved arch frames at both mouths (follow the measured edge)
    FO = outline(hw + 0.55, H + 0.55, step=0.6)
    def edge_r(which, lat, h):
        j = int(np.argmin(np.hypot(OL[:, 0] - lat * hw / (hw + 0.55), OL[:, 1] - h * H / (H + 0.55))))
        return (rb if which == "out" else ra)[j]
    for which, depth in (("out", 1.5), ("in", 1.2)):
        path = np.array([u * edge_r(which, lat, h) + s * lat + [0, yf + h, 0] for lat, h in FO])
        path[0, 1] = path[-1, 1] = yf - (0.05 if not stone_floor else -0.4)
        prof = rounded_rect(1.5, depth, 0.3, seg=2)            # (sideways across the frame, radial thickness)
        ups = np.repeat(u[None], len(path), 0)
        sweep(vis, "wood", path, prof, tile=(3.0, 3.0), ups=ups, cap=True)
        sweep(sol, "x", path, rounded_rect(1.5, depth, 0.3, seg=1), ups=ups, cap=True)
        # a glowing seam carved into the frame's face
        gp = np.array([u * (edge_r(which, lat, h) + (depth / 2 + 0.06) * (1 if which == "out" else -1)) + s * lat + [0, yf + h, 0] for lat, h in outline(hw + 0.55, H + 0.55, step=0.4)])
        gp[0, 1] = gp[-1, 1] = yf + (0.0 if not stone_floor else 0.4)
        T_, S_, U_ = frames(gp, up=u)
        strip = np.array([gp + S_ * -0.09, gp + S_ * 0.09])
        L_ = arclen(strip, 1)[0]
        grid(vis, "glow_violet" if which == "in" else "glow_cyan", strip, np.stack(np.broadcast_arrays(L_[None, :] / 6.0, np.array([[0.0], [1.0]])), -1))
        g_p = vis.parts["glow_violet" if which == "in" else "glow_cyan"]; Ng = g_p["N"][-1]
        want = u if which == "out" else -u
        if np.mean(Ng @ want) < 0: g_p["F"][-1] = g_p["F"][-1][:, ::-1]; g_p["N"][-1] = -Ng
    # ------------------------------------------------ ribs inside the passage + glow lines along both walls
    r_lo, r_hi = ra.max() + 1.2, rb.min() - 1.2
    nrib = max(0, int((r_hi - r_lo) / 3.5))
    for q in range(nrib):
        rr = r_lo + (r_hi - r_lo) * (q + 0.5) / nrib
        RO = outline(hw - 0.12, H - 0.12, step=0.6)
        path = np.array([u * rr + s * lat + [0, yf + h, 0] for lat, h in RO]); path[0, 1] = path[-1, 1] = yf - 0.02 + (0.4 if stone_floor else 0)
        sweep(vis, "wood", path, rounded_rect(0.45, 0.7, 0.15, seg=1), tile=(3.0, 3.0), ups=np.repeat(u[None], len(path), 0), cap=True)
    for sg in (-1, 1):
        lat = sg * (hw - 0.13); hy = 1.1 + (0.4 if stone_floor else 0)
        j = int(np.argmin(np.abs(OL[:, 1] - hy) + 100 * (np.sign(OL[:, 0]) != sg)))
        r0, r1 = ra[j] + 0.6, rb[j] - 0.4
        line = np.array([u * r for r in np.linspace(r0, r1, 6)]) + s * lat + [0, yf + hy, 0]
        strip = np.array([line - [0, 0.07, 0], line + [0, 0.07, 0]])
        L_ = arclen(strip, 1)[0]
        grid(vis, "glow_cyan", strip, np.stack(np.broadcast_arrays(L_[None, :] / 6.0, np.array([[0.0], [1.0]])), -1))
        g_p = vis.parts["glow_cyan"]; Ng = g_p["N"][-1]
        if np.mean(Ng @ (-s * sg)) < 0: g_p["F"][-1] = g_p["F"][-1][:, ::-1]; g_p["N"][-1] = -Ng
    # ------------------------------------------------ the front gate's floor: stone at the Root Hall's height, a step down outside
    if stone_floor:
        fl = 0.45                 # v9: 5 cm over the Root Hall floor (0.4) where they overlap - no flicker even far away
        r0 = ra.min() - 1.0; r1 = rb.max() + 1.6
        rows = []
        for t in np.linspace(0, 1, 10):
            rows.append([u * (r0 + (r1 - r0) * t) + s * l + [0, fl, 0] for l in np.linspace(-(hw + 0.3), hw + 0.3, 6)])
        P = np.array(rows); UV = np.stack([P @ u / 4.0, P @ s / 4.0], -1)
        grid(vis, "stone", P, UV, flip=False); grid(sol, "x", P, UV)
        p = vis.parts["stone"]
        if p["N"][-1][:, 1].mean() < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
        # the threshold: the slab's front face down to the island ground
        e = np.array([P[-1], P[-1] - [0, fl + 0.3, 0]]); UV = np.stack([arclen(e, 1) / 4.0, arclen(e, 0) / 4.0], -1)
        grid(vis, "stone", e, UV); grid(sol, "x", e, UV)
        p = vis.parts["stone"]
        if p["N"][-1] @ u @ np.ones(len(p["N"][-1])) < 0 if False else np.mean(p["N"][-1] @ u) < 0: p["F"][-1] = p["F"][-1][:, ::-1]; p["N"][-1] = -p["N"][-1]
    cm = ColMesh(); cm.add_geo(sol); V, F = cm.arrays()
    write_visual(name, vis); n = write_col(name, V, F)
    meta = dict(az=az, yf=yf, hw=hw, H=H, r_in=[float(ra.min()), float(ra.max())], r_out=[float(rb.min()), float(rb.max())])
    save_meta(name, meta)
    print(name, "visual", vis.count(), "tris; solid", n, "; bark edge r %.1f-%.1f, hollow r %.1f-%.1f" % (rb.min(), rb.max(), ra.min(), ra.max()))
    return meta

if __name__ == "__main__":
    for k, (az, y) in enumerate(C["doors"], start=1):
        tunnel("own_tunnel%d" % k, az, y, 5.0, 12.0)
    tunnel("own_tunnel_gate", 77.5, 0.0, 9.0, 18.0, stone_floor=True)
