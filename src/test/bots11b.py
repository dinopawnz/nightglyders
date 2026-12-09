import sys, json, math; sys.argv=['x']; sys.path.insert(0,'/home/claude/ng/scripts')
import numpy as np, sim
from sim import Bot, COL
F0 = 239.278
def P(az, r, h): a = math.radians(az); return [r * math.cos(a), F0 + h, r * math.sin(a)]
for name, a, b in (("crown gate -> hall 30 -> atrium", P(29.5, 45, 0.2), P(30, 6.3, 0.1)), ("hatch -> front hall -> lift door", P(100, 25.5, 0.2), P(90, 5.0, 0.1)),
                   ("back hall 215 -> atrium", P(215, 30, 0.2), P(215, 6.3, 0.1)), ("atrium round to the stair foot", P(90, 6.3, 0.1), P(112, 6.3, 0.1))):
    bt = Bot(name, a, [COL, sim.pod_scene(4)]); bt.settle(); ok = bt.walk_to(b, tol=0.9)
    print(("PASS " if ok else "FAIL ") + name, bt.log[-1:])
z = sim.zfight_check(6000) if hasattr(sim, "zfight_check") else None
print("zfight:", z)
