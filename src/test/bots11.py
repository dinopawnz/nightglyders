import sys, json, math; sys.argv=['x']; sys.path.insert(0,'/home/claude/ng/scripts')
import numpy as np, sim
from sim import Bot, COL, ground, first_hit
CL = json.load(open('/home/claude/ng/meshy/v3/own_climb.json')); TH = json.load(open('/home/claude/ng/meshy/v3/own_treehouse.json'))
UPD = json.load(open('/home/claude/ng/meshy/v3/own_sinkhole.json'))
ch = CL['chain']; moth_tags = set()
# 1) THE CLIMB: jump foothold to foothold (moth rides are skipped: teleport to the next rest)
b = Bot("climb", [ch[0][1], 6.0, ch[0][3]], [COL]); b.settle()
start = np.array([0.0, 0.5, 20.0]); fails = []
bb = Bot("floor->first stool", [3, 2, 18], [COL]); bb.settle()
if not bb.jump_to([ch[0][1], ch[0][2], ch[0][3]], land_r=0.6): fails.append(("floor", bb.log[-1]))
from shapely.geometry import Polygon, Point
from shapely.ops import nearest_points
from own_common import wall
def front(i):
    k, x, y, z = ch[i]; P_ = Polygon(CL["polys"][i])
    if k in ("ledge", "rest"):
        az = math.degrees(math.atan2(z, x)) % 360
        P_ = P_.intersection(Point(0, 0).buffer(min(wall(az, y + 0.5), wall(az, y + 2.0)) - 0.9, 128))
    return P_
PL = [front(i) for i in range(len(ch))]
prev = 0; jumps = 0; b.p = np.array([ch[0][1], ch[0][2] + 0.05, ch[0][3]])
for i, (k, x, y, z) in enumerate(ch[1:], 1):
    pk = ch[prev][0]
    if (pk == 'rest' and k == 'rest') or (pk == 'rest' and k == 'rootbase'):
        b.p = np.array([x, y + 0.05, z]); prev = i; continue
    if pk == 'land' and k == 'land':
        b.p = np.array([x, y + 0.05, z]); prev = i; continue          # (walked across the bridge - checked below)
    A_ = PL[prev].buffer(-0.35); B_ = PL[i].buffer(-0.5)
    if A_.is_empty: A_ = PL[prev]
    if B_.is_empty: B_ = PL[i]
    pa, pb = nearest_points(A_, B_)
    b.p = np.array([pa.x, ch[prev][2] + 0.05, pa.y])
    ok = b.jump_to([pb.x, y, pb.y]); jumps += 1
    if not ok or abs(b.p[1] - y) > 0.3: fails.append((i, k, round(y, 1), b.log[-1] if not ok else "landed at %.1f" % b.p[1])); b.ok = True
    prev = i
print("CLIMB: %d jumps, %d failed" % (jumps, len(fails)))
for f in fails[:15]: print("   ", f)
# finish: from the last root shelf step up onto the crown floor
h = TH and None
b2 = Bot("hatch exit", b.p, [COL]); ok = b2.jump_to([b.p[0] + 3.5, 239.3, b.p[2]], land_r=1.0) or b2.jump_to([b.p[0] - 3.5, 239.3, b.p[2]], land_r=1.0)
print("  out of the hatch onto the crown floor:", ok, b2.log[-1:] )
# 2) TREEHOUSE: from the lift door out round the stair to the lookout and the glyde point
F0 = 239.278
def P(az, r, h): a = math.radians(az); return [r * math.cos(a), F0 + h, r * math.sin(a)]
podsc = sim.pod_scene(4)
t = Bot("treehouse stair", P(90, 2.0, 0.1), [COL, podsc]); t.settle()
ok = t.walk_to(P(90, 6.4, 0), tol=0.8)
r0, r1, A0, rise = TH['ramp'][0], TH['ramp'][1], TH['ramp'][2], TH['ramp'][3]
A0, rise = TH['ramp'][0], TH['ramp'][1]
end = A0 + TH['look'][0] / rise * 360
for a in np.arange(A0 + 5, end + 4, 6.0):
    if not ok: break
    ok = t.walk_to(P(a, 6.3, (a - A0) / 360 * rise), tol=0.9)
print("TREEHOUSE stair to the lookout:", ok, t.log[-2:], "at y %.1f" % t.p[1])
if ok:
    ok = t.walk_to(P(TH['bridge_az'], 13.0, TH['look'][0]), tol=1.0) and t.walk_to(P(TH['bridge_az'], TH['gp'][0], TH['look'][0]), tol=1.5)
    print("  lookout -> sky bridge -> glyde point:", ok, t.log[-2:])
# every level's passage: from the stair through the hall onto the balcony
for T in TH['tiers'][1:]:
    a = T['alleys'][0]; tb = Bot("hall %d" % T['k'], P(a, 6.3, T['H'] + 0.1), [COL]); tb.settle()
    ok = tb.walk_to(P(a, T['bal'] - 1.0, T['H']), tol=0.8)
    print("  level %d hall -> balcony:" % T['k'], ok, tb.log[-1:])
tb = Bot("ground hall", P(90, 6.5, 0.2), [COL, sim.SHIELD[4]]); tb.settle(); print("  ground hall -> veranda:", tb.walk_to(P(90, 23.5, 0), tol=0.8), tb.log[-1:])
# 3) THE UPDRAFT: a glider drops into the sinkhole and lands on the catch ring; walk from the arena landing onto the front pad
hx, hz, hr = UPD['hole']
g = Bot("updraft", [hx + 7.5, -79.0, hz], [COL]); print("UPDRAFT catch ring under the hole:", g.settle(), np.round(g.p, 1))
l = UPD['land']; lb = Bot("arena landing", [l[0], l[1] + 1, l[2]], [COL]); lb.settle()
print("  landing -> front lily pad:", lb.walk_to([0, -85, 70], tol=1.0), lb.log[-1:])
top = Bot("rim", [hx + 11, 1, hz], [COL]); top.settle(); print("  island rim by the hole stands on:", top.on)
