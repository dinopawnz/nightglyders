"""v11e bounce mushroom route, both towers (Hearth + Village decks), on the real collider scene + the cap pads at rest / at the top:
deck -> jump on cap A (rest) -> ride up -> step onto the shelf -> walk to B -> jump on cap B (rest) -> ride up -> step onto the lookout
-> walk to the glow seed.  Also: clear air over each cap's lift path, and the cap top rides 0.25 m above the next floor."""
import sys, json, math; sys.argv = ['x']; sys.path.insert(0, '/home/claude/ng/scripts')
import numpy as np, sim
from sim import Bot, COL, Scene, lvl_mat, first_hit

B = json.load(open('/home/claude/ng/meshy/v3/own_bounce.json'))
fails = 0
def report(ok, msg):
    global fails
    fails += 0 if ok else 1
    print(("PASS " if ok else "FAIL ") + msg)

for lv in B["levels"]:
    c, ry = lv["c"], lv["ry"]
    M0 = lvl_mat([c[0], c[1], c[2], 0, ry, 0, 1, 1, 1])
    W = lambda q: (M0 @ np.array([q[0], q[1], q[2], 1.0]))[:3]
    def caps(top):
        sc = Scene(one=True)
        for at in (B["A"], B["B"]):
            y = at[1] + B["cap_top"] + (B["H"] if top else 0) - 0.25
            for r in (0, 45): sc.add_box(M0 @ lvl_mat([at[0], y, at[2], 0, r, 0, 1, 1, 1]), 2.9, 0.5, 2.9, "bcap")
        return sc.build()
    REST, TOP = caps(False), caps(True)
    A, Bp, S, L = B["A"], B["B"], B["S"], B["L"]
    name = lv["level"]
    # clear air over each cap's lift (centre + 4 points 1.1 m out, from the cap at rest to 2 m over the top)
    for tag, at in (("A", A), ("B", Bp)):
        blocked = []
        for dx, dz in ((0, 0), (1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1)):
            o = W([at[0] + dx, at[1] + B["cap_top"] + 0.05, at[2] + dz])
            h = first_hit([COL], o, [0, 1, 0], B["H"] + 2.0)
            if h: blocked.append("%s at +%.1f m" % (h[4], h[0][1] - o[1]))
        report(not blocked, "%s: clear air over bounce cap %s's lift %s" % (name, tag, "; ".join(blocked)))
    report(abs(A[1] + B["cap_top"] + B["H"] - (S + 0.25)) < 0.01 and abs(Bp[1] + B["cap_top"] + B["H"] - (L + 0.25)) < 0.01,
           "%s: each cap tops out 0.25 m above the next floor" % name)
    # from the deck doorway to the deck mushroom: straight, or round one side of whatever lies on the deck (a player finds it)
    door = np.array(lv["door"], float); Aw = W([A[0], 0, A[2]]); mid = (door + Aw) / 2; u = (Aw - door) * [1, 0, 1]; u /= np.linalg.norm(u)
    side = np.array([u[2], 0, -u[0]]); got = None
    for wp in ([], [mid + side * 7], [mid - side * 7]):
        bt = Bot("door", door + u * 1.5 + [0, 0.5, 0], [COL, REST]); bt.settle(); ok = bt.ok
        for q in wp + [Aw - u * 2.2]:
            ok = ok and bt.walk_to(q, tol=0.8)
        if ok: got = "straight" if not wp else "round one side"; break
    report(got is not None, "%s: deck doorway -> the deck mushroom (%s)" % (lv["level"], got or bt.log[-2:]))
    # can you SEE it?  the "Bounce Mushroom" sign (and the tower) from the doorway; the cap itself before you are 8 m from it
    from sim import VIS, ground
    eye = door + u * 1.5 + [0, 1.6, 0]
    a_ = math.radians(ry + lv.get("sign_ry", 0)); sg = W(B["sign_bounce"]); d = sg - eye; L_ = np.linalg.norm(d)
    sign_seen = first_hit([VIS], eye, d / L_, L_ - 0.5) is None
    face = math.degrees(math.acos(max(-1, min(1, -(d[0] * math.sin(a_) + d[2] * math.cos(a_)) / math.hypot(d[0], d[2])))))
    report(sign_seen and face < 35, "%s: the Bounce Mushroom sign is in view from the doorway and faces it (%.0f deg off)" % (lv["level"], face))
    first = None
    for k in np.arange(1.5, np.linalg.norm((Aw - door)[[0, 2]]) - 2.0, 0.5):
        g = ground([COL], door + u * k + [0, 1.0, 0], 2.0, 4.0)
        if g is None: continue
        e = g[0] + [0, 1.6, 0]; t = W([A[0], A[1] + B["cap_top"], A[2]]); d = t - e; L_ = np.linalg.norm(d)
        if first_hit([VIS], e, d / L_, L_ - 0.5) is None: first = L_; break
    report(first is not None and first > 8, "%s: the deck mushroom's cap comes into view on the way (from %s m away)" % (lv["level"], "%.1f" % first if first else "-"))
    # the route
    bt = Bot(name + " bounce route", W([A[0], 0.5, A[2] + 3.4]), [COL, REST]); bt.settle()
    ok = bt.ok and bt.jump_to(W([A[0], A[1] + B["cap_top"], A[2]]))
    ok = ok and getattr(bt, "p")[1] > c[1] + B["cap_top"] - 0.1
    steps = ["deck -> cap A"]
    if ok:
        bt.p = bt.p + [0, B["H"], 0]; bt.sc = [COL, TOP]; bt.settle(); steps.append("ride up")
        ok = bt.walk_to(W([0.0, S, 5.2]), tol=0.6) and bt.p[1] > c[1] + S - 0.5
        if ok: steps.append("onto the shelf")
    if ok:
        bt.sc = [COL, REST]
        a = math.radians(55 - 40); ok = bt.walk_to(W([4.2 * math.sin(a), S, 4.2 * math.cos(a)]), tol=0.5)
        if ok: steps.append("along the shelf")
    if ok:
        ok = bt.jump_to(W([Bp[0], Bp[1] + B["cap_top"], Bp[2]])) and bt.p[1] > c[1] + Bp[1] + B["cap_top"] - 0.1
        if ok: steps.append("cap B")
    if ok:
        bt.p = bt.p + [0, B["H"], 0]; bt.sc = [COL, TOP]; bt.settle(); steps.append("ride up")
        sd = B["seed"]; ok = bt.walk_to(W([sd[0], L, sd[2]]), tol=0.88) and bt.p[1] > c[1] + L - 0.3
        if ok: steps.append("lookout -> glow seed")
    if ok:   # the seed's 1 m touch box vs a 1.8 m player standing there
        d = W(B["seed"]) - bt.p; ok = math.hypot(d[0], d[2]) < 0.5 + 0.4 and bt.p[1] < W(B["seed"])[1] + 0.5 and bt.p[1] + 1.8 > W(B["seed"])[1] - 0.5
        if ok: steps.append("touches the seed")
    report(ok and bt.ok, "%s: %s %s" % (name, " -> ".join(steps), "" if ok and bt.ok else bt.log[-3:]))
print("fails:", fails)
