"""The trunk's solid shape with OUR OWN inside (replaces trunk_proxy.py's output, which needed the uncut Meshy trunk):
 - the outer bark shell from trunk_profile.json (unchanged measurement of the Meshy exterior), with doorway holes,
 - wedges that refill the shell's cell-sized door holes between our hollow wall and the bark (no slot beside a tunnel),
 - a top ring at the crown floor from the bowl floor's edge out to the bark,
 - the crown above the floor (rim + fingers + the gate notch walls) copied from the v7 trunk_col (old_trunk_col.glb).
The hollow wall, Root Hall floor, crown bowl floor and the doorway tunnels are their own solid shapes (own_hollow_col,
own_tunnel*_col): exactly the surfaces you see.  writes meshy/v3/own_trunk_col.glb (world space)."""
import sys, math, json, os, shutil
import numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import write_col, V3
from own_common import *
import pygltflib
OLD = V3 + "old_trunk_col.glb"
if not os.path.exists(OLD): shutil.copy(V3 + "trunk_col.glb", OLD)
Y = PY; outer_ = PO; NA_ = NA
A = np.arange(NA_) * (360 / NA_) + (180 / NA_)
DOORS = [(az, yf, 5.0, 12.0) for az, yf in C["doors"]] + [(77.5, 0.0, 9.0, 18.0)]
GAZ, GHW, R_MEET = C["crown_gate"][0] + 2.5, 9.0, C["crown_gate"][2]
Vs, Fs = [], []; n = [0]
def add(V, F):
    V = np.asarray(V, float).reshape(-1, 3); Vs.append(V); Fs.append(np.asarray(F, np.int64).reshape(-1, 3) + n[0]); n[0] += len(V)
def door_cell(i, j):
    for az, yf, hw, h in DOORS:
        d = abs((A[j] - az + 180) % 360 - 180)
        if d * math.pi / 180 * outer_[i, j] < hw + 0.5 and yf - 3.0 <= Y[i] <= yf + h + 1.5: return True
    return False
def gate_sec(j, rad):
    d = abs((A[j] - GAZ + 180) % 360 - 180); return math.radians(d) * rad < GHW + 1.0
def P(i, j, rad): a = math.radians(A[j]); return [rad * math.cos(a), Y[i], rad * math.sin(a)]
# ---- the outer bark shell
for i in range(len(Y) - 1):
    for j in range(NA_):
        j2 = (j + 1) % NA_
        if door_cell(i, j) or door_cell(i + 1, j) or door_cell(i, j2) or door_cell(i + 1, j2): continue
        if (gate_sec(j, outer_[i, j]) or gate_sec(j2, outer_[i, j2])) and Y[i + 1] > CF - 24: continue
        add([P(i, j, outer_[i, j]), P(i, j2, outer_[i, j2]), P(i + 1, j, outer_[i + 1, j]), P(i + 1, j2, outer_[i + 1, j2])], [[0, 2, 1], [1, 2, 3]])
# ---- the top ring at the crown floor: bowl floor edge -> bark
i = len(Y) - 1
for j in range(NA_):
    j2 = (j + 1) % NA_
    ro, ro2 = outer_[i, j], outer_[i, j2]
    if gate_sec(j, ro) or gate_sec(j2, ro2): ro, ro2 = min(ro, R_MEET), min(ro2, R_MEET)
    if ro <= R_MEET + 0.05 and ro2 <= R_MEET + 0.05: continue
    add([P(i, j, R_MEET - 0.3), P(i, j2, R_MEET - 0.3), P(i, j, ro), P(i, j2, ro2)], [[0, 2, 1], [1, 2, 3]])
# ---- wedges: the shell's door holes are cut cell by cell (wider than the tunnel): refill them between our hollow wall and
#      the bark, everywhere outside the tunnel (+ its 1 m thick walls / ceiling)
def wedge(i, j, a0, a1):
    y0_, y1_ = Y[i], Y[i + 1]; am = (a0 + a1) / 2
    ri = min(wall(am, y0_), wall(am, y1_)) - 0.2; ro = float(outer_[i, j]) + 0.3
    if ro - ri < 0.5: return
    pts = []
    for rr in (ri, ro):
        for aa in (a0, a1):
            for yy in (y0_, y1_):
                pts.append([rr * math.cos(math.radians(aa)), yy, rr * math.sin(math.radians(aa))])
    add(pts, [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
for az, yf, hw, h in DOORS:
    for i in range(len(Y) - 1):
        if not (yf - 6.0 <= Y[i] <= yf + h + 4.0): continue
        for j in range(NA_):
            a0 = A[j] - 180 / NA_; a1 = A[j] + 180 / NA_
            d0 = ((a0 - az + 180) % 360) - 180; d1 = d0 + 360 / NA_
            if d1 < -30 or d0 > 30: continue
            if not (door_cell(i, j) or door_cell(i + 1, j)): continue
            rr = float(outer_[i, j]); half = math.degrees((hw + 1.0) / rr)
            # the arch: above the round top the tunnel is narrower
            hrel = (Y[i] + Y[i + 1]) / 2 - yf; ar = h - hw
            if hrel > ar: half = math.degrees((math.sqrt(max((hw + 1.0) ** 2 - (hrel - ar) ** 2, 0)) + 0.0) / rr)
            inside_v = yf - 1.0 < Y[i + 1] and Y[i] < yf + h + 1.0
            if not inside_v or half <= 0.01: wedge(i, j, az + d0, az + d1); continue
            if d1 <= -half or d0 >= half: wedge(i, j, az + d0, az + d1)
            elif d0 < -half: wedge(i, j, az + d0, az - half)
            elif d1 > half: wedge(i, j, az + half, az + d1)
# ---- the crown above the floor (+ the gate notch walls): from the v7 solid shape
g = pygltflib.GLTF2().load(OLD); blob = g.binary_blob(); pr = g.meshes[0].primitives[0]
a = g.accessors[pr.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
v = np.frombuffer(blob, dtype=np.float32, count=a.count * 3, offset=(bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3).astype(float)
ia = g.accessors[pr.indices]; ib = g.bufferViews[ia.bufferView]
f = np.frombuffer(blob, dtype={5125: np.uint32, 5123: np.uint16}[ia.componentType], count=ia.count, offset=(ib.byteOffset or 0) + (ia.byteOffset or 0)).reshape(-1, 3).astype(np.int64)
keep = v[f][:, :, 1].max(1) > CF + 0.05
add(v, f[keep])
# the box that closes the space under the floor behind the last branch's cut end (was in trunk_proxy.py)
ga = math.radians(GAZ); gu = np.array([math.cos(ga), 0, math.sin(ga)]); gs = np.array([-math.sin(ga), 0, math.cos(ga)])
pts = []
for rr in (R_MEET - 1.0, R_MEET):
    for ww in (-GHW, GHW):
        for yy in (CF - 24, CF):
            p = gu * rr + gs * ww; pts.append([p[0], yy, p[2]])
add(pts, [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
V = np.concatenate(Vs); F = np.concatenate(Fs)
print("own_trunk_col:", write_col("own_trunk", V, F), "tris (crown part from v7:", int(keep.sum()), ")")
