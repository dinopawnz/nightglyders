"""v9: tune the glide route's start direction + the two spacings so the decks / doorways / crown notch land where the trunk is cut."""
import json, os, subprocess
T = {"d0": 202.85583093554544, "d1": 325.260079369976, "g": 29.47459616366116}
az0, s0, s1 = 141.66, 117.4, 122.0
def run(a, b, c):
    env = dict(os.environ, NG_AZ0=str(a), NG_S0=str(b), NG_S1=str(c))
    subprocess.run(["/home/claude/bvenv/bin/python", "/home/claude/ng/scripts/city.py"], env=env, capture_output=True)
    C = json.load(open("/home/claude/ng/meshy/city.json")); return C["deck_c"][0], C["deck_c"][1], C["crown_gate"][0] % 360
ad = lambda x, y: ((x - y + 180) % 360) - 180
for it in range(6):
    d0, d1, g = run(az0, s0, s1); e = (ad(d0, T["d0"]), ad(d1, T["d1"]), ad(g, T["g"]))
    print("try az0 %.3f s %.3f %.3f -> decks %.3f %.3f gate %.3f  errors %s" % (az0, s0, s1, d0, d1, g, [round(v, 3) for v in e]))
    if max(abs(v) for v in e) < 0.02: break
    # linear model: gate - d1 = s1/2 + d2 ; d1 - d0 = s0/2 + d1_ + s1/2 ; d0 = az0 + d0_ + s0/2
    s1 -= 2 * (e[2] - e[1]); s0 -= 2 * (e[1] - e[0]) - (e[2] - e[1]); az0 -= e[0] - (2 * (e[1] - e[0]) - (e[2] - e[1])) / 2 * 0
    az0 -= e[0] * 0 + 0
    az0 = az0 - (e[0] - 0.5 * (2 * (e[1] - e[0]) - (e[2] - e[1])))
json.dump({"az0": az0, "s": [s0, s1]}, open("/home/claude/ng/meshy/route_tune.json", "w")); print("saved", az0, s0, s1)
