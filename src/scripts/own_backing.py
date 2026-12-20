"""own_backing.py (v9): a solid dark-bark lining just INSIDE the Meshy bark, all round the trunk from the ground to the crown floor.
The Meshy trunk has holes; with its inside cleared away (v8) you could see - and glide - into the wood.  This lining sits 1 m inside
the shallowest bark nearby (never closer than 0.6 m to our hollow wall), faces outward, and is solid, so a hole now shows dark bark
and stops you.  Openings are left for the three doorways.   -> meshy/v3/own_trunk_back.glb (+ its solid via own_solid.py)"""
import sys, json, math, numpy as np
sys.path.insert(0, "/home/claude/ng/scripts")
from own_lib import Geo, grid, write_visual, V3
from own_common import C, CF
P = json.load(open(V3 + "own_hollow_profile.json")); Y = np.array(P["Y"]); AZ = np.array(P["AZ"]); W = np.array(P["W"]); B = np.array(P["B"])
NA = len(AZ)
# shallowest bark in a 3 x 3 window, minus 1 m; never inside our hollow wall + 0.6
Bm = np.min([np.roll(np.pad(B, ((1, 1), (0, 0)), mode="edge")[1 + di:1 + di + len(Y)], dj, axis=1) for di in (-1, 0, 1) for dj in (-1, 0, 1)], axis=0)
R = np.maximum(Bm - 1.0, W + 0.6)
DOORS = [(a, y, 5.0, 12.0) for a, y in C["doors"]] + [(77.5, 0.0, 9.0, 18.0)]
def in_door(a, y, r):
    for da, dy, hw, h in DOORS:
        d = abs((a - da + 180) % 360 - 180) * math.pi / 180 * r
        if d < hw + 2.5 and dy - 1.5 < y < dy + h + 2.5: return True
    return False
rows = [i for i in range(len(Y)) if -1.0 <= Y[i] <= CF - 0.3]
g = Geo()
# one quad per cell, skipping doorway cells; normals point OUT (away from the axis)
Vq, Fq, UVq = [], [], []
def pt(i, j):
    a = math.radians(AZ[j % NA]); r = R[i, j % NA]; return [r * math.cos(a), Y[i], r * math.sin(a)]
for ii in range(len(rows) - 1):
    i0, i1 = rows[ii], rows[ii + 1]
    for j in range(NA):
        ac = (AZ[j] + 180.0 / NA) % 360; yc = (Y[i0] + Y[i1]) / 2; rc = R[i0, j]
        if in_door(ac, yc, rc): continue
        Pq = np.array([[pt(i0, j), pt(i0, j + 1)], [pt(i1, j), pt(i1, j + 1)]])
        arc = [AZ[j] * math.pi / 180 * rc / 9.0, (AZ[j] + 360.0 / NA) * math.pi / 180 * rc / 9.0]
        UV = np.array([[[Y[i0] / 9.0, arc[0]], [Y[i0] / 9.0, arc[1]]], [[Y[i1] / 9.0, arc[0]], [Y[i1] / 9.0, arc[1]]]])
        grid(g, "bark_lining", Pq, UV)
# make sure it faces out
Vv, Fv = g.tris(["bark_lining"])
n = np.cross(Vv[Fv[:, 1]] - Vv[Fv[:, 0]], Vv[Fv[:, 2]] - Vv[Fv[:, 0]]); c = Vv[Fv].mean(1)
out = ((c[:, 0] * n[:, 0] + c[:, 2] * n[:, 2]) > 0).mean()
print("backing faces pointing out: %.1f%%" % (out * 100))
if out < 0.5:
    g = Geo()
    for ii in range(len(rows) - 1):
        i0, i1 = rows[ii], rows[ii + 1]
        for j in range(NA):
            ac = (AZ[j] + 180.0 / NA) % 360; yc = (Y[i0] + Y[i1]) / 2; rc = R[i0, j]
            if in_door(ac, yc, rc): continue
            Pq = np.array([[pt(i0, j), pt(i0, j + 1)], [pt(i1, j), pt(i1, j + 1)]])
            arc = [AZ[j] * math.pi / 180 * rc / 9.0, (AZ[j] + 360.0 / NA) * math.pi / 180 * rc / 9.0]
            UV = np.array([[[Y[i0] / 9.0, arc[0]], [Y[i0] / 9.0, arc[1]]], [[Y[i1] / 9.0, arc[0]], [Y[i1] / 9.0, arc[1]]]])
            grid(g, "bark_lining", Pq, UV, flip=True)
write_visual("own_trunk_back", g)
print("backing: r %.1f - %.1f, gap to the hollow wall >= %.1f m, rows %d" % (R[rows].min(), R[rows].max(), (R - W)[rows].min(), len(rows)))
