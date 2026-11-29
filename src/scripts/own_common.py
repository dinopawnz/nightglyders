"""shared layout facts for our own pieces: the trunk's measured shell (trunk_profile.json) and city.json"""
import json, math
import numpy as np
ROOT = "/home/claude/ng/"
C = json.load(open(ROOT + "meshy/city.json"))
_TP = json.load(open(ROOT + "meshy/v3/trunk_profile.json"))
PY = np.array(_TP["Y"]); PO = np.array(_TP["outer"]); PI = np.array(_TP["inner"])
NA = PO.shape[1]; DA = 360.0 / NA
D = C["decks"]; CF = C["crown_floor"]

def _bilin(G, az, y):
    fy = np.interp(y, PY, np.arange(len(PY)))
    fa = ((az % 360) - DA / 2) / DA
    i0 = int(math.floor(fy)); i1 = min(i0 + 1, len(PY) - 1); ty = fy - i0
    j0 = int(math.floor(fa)) % NA; j1 = (j0 + 1) % NA; ta = fa - math.floor(fa)
    return (G[i0, j0] * (1 - ty) * (1 - ta) + G[i0, j1] * (1 - ty) * ta + G[i1, j0] * ty * (1 - ta) + G[i1, j1] * ty * ta)
def outer(az, y): return float(_bilin(PO, az, y))
def inner(az, y): return float(_bilin(PI, az, y))
def inner_max(az, y0, y1, da=4.0):
    """the furthest the hollow reaches in a window (so a floor edge tucked behind it never shows inside)"""
    return max(inner(az + d, y) for d in (-da, -da / 2, 0, da / 2, da) for y in np.linspace(y0, y1, 5))
def outer_max(az, y0, y1, da=4.0):
    return max(outer(az + d, y) for d in (-da, -da / 2, 0, da / 2, da) for y in np.linspace(y0, y1, 5))
def outer_min(az, y0, y1, da=4.0):
    return min(outer(az + d, y) for d in (-da, -da / 2, 0, da / 2, da) for y in np.linspace(y0, y1, 5))
def polar(az, r, y=0.0): a = math.radians(az); return np.array([r * math.cos(a), y, r * math.sin(a)])
def angdiff(a, b): return ((a - b + 180) % 360) - 180

# ------------------------------------------------------------------ OUR hollow wall (own_hollow.py profile): everything inside fits to it
import os as _os
_HP = ROOT + "meshy/v3/own_hollow_profile.json"
if _os.path.exists(_HP):
    _H = json.load(open(_HP)); HY = np.array(_H["Y"]); HW = np.array(_H["W"]); HNA = HW.shape[1]
    def wall(az, y):
        fy = np.interp(y, HY, np.arange(len(HY))); i0 = int(min(math.floor(fy), len(HY) - 2)); ty = fy - i0
        fa = ((az % 360) - 180.0 / HNA) / (360.0 / HNA); j0 = int(math.floor(fa)) % HNA; j1 = (j0 + 1) % HNA; ta = fa - math.floor(fa)
        return float(HW[i0, j0] * (1 - ty) * (1 - ta) + HW[i0, j1] * (1 - ty) * ta + HW[i0 + 1, j0] * ty * (1 - ta) + HW[i0 + 1, j1] * ty * ta)
    def wall_max(az, y0, y1, da=4.0):
        return max(wall(az + d, y) for d in (-da, -da / 2, 0, da / 2, da) for y in np.linspace(y0, y1, 5))
    def wall_grid(az, y):
        """vectorised wall radius"""
        az = np.asarray(az, float); y = np.asarray(y, float)
        fy = np.interp(y, HY, np.arange(len(HY))); i0 = np.minimum(np.floor(fy).astype(int), len(HY) - 2); ty = fy - i0
        fa = ((az % 360) - 180.0 / HNA) / (360.0 / HNA); j0 = np.floor(fa).astype(int) % HNA; j1 = (j0 + 1) % HNA; ta = fa - np.floor(fa)
        return HW[i0, j0] * (1 - ty) * (1 - ta) + HW[i0, j1] * (1 - ty) * ta + HW[i0 + 1, j0] * ty * (1 - ta) + HW[i0 + 1, j1] * ty * ta
