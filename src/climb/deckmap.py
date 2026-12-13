import sys, json, math; sys.argv = ['x']; sys.path.insert(0, '/home/claude/ng/scripts')
import numpy as np, sim
from sim import Bot, COL, first_hit, lvl_mat
B = json.load(open('/home/claude/ng/meshy/v3/own_bounce.json'))
for lv in B["levels"]:
    c, ry = lv["c"], lv["ry"]; M0 = lvl_mat([c[0], c[1], c[2], 0, ry, 0, 1, 1, 1])
    W = lambda q: (M0 @ np.array([q[0], q[1], q[2], 1.0]))[:3]
    print(lv["level"], "height above deck (local x across, z rows; doorway at +z ~26):  . = deck  # = >0.6 m  o = 0.2-0.6  ' ' = no floor  T = tower")
    for z in range(30, -16, -2):
        row = ""
        for x in range(-18, 19, 2):
            if math.hypot(x, z) < 2.0: row += "T"; continue
            o = W([x, 6.0, z]); h = first_hit([COL], o, [0, -1, 0], 12)
            if h is None: row += " "; continue
            d = h[0][1] - c[1]
            row += "#" if d > 0.6 else "o" if d > 0.2 else "."
        print("%4d %s" % (z, row))
    for name, st in (("doorway -> A", [0, 0.5, 25.0]), ("doorway (left) -> A", [-6, 0.5, 23.0]), ("doorway (right) -> A", [6, 0.5, 23.0])):
        bt = Bot(name, W(st), [COL]); bt.settle(); ok = bt.ok and bt.walk_to(W([0, 0, 10.6]), tol=0.8)
        print(("PASS " if ok else "FAIL ") + lv["level"] + " " + name, getattr(bt, "jumps", 0), "hops", bt.log[-2:])
