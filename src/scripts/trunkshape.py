import sys; sys.path.insert(0, '/home/claude/ng/scripts')
from nglib import *
OPEN = L["OPENINGS"]
NU, DY = 144, 0.9
Y0, Y1 = -8.0, 169.6
YI0 = -0.9
TW = 0.012                                         # twist (rad per m)
rng = np.random.default_rng(3)
PH = rng.uniform(0, 2 * np.pi, 20)


def flare(y):
    return 15.0 * np.exp(-(y + 8) / 7.5)


def lobeamp(y):
    return 0.16 + 0.40 * np.exp(-(y + 8) / 10.0)


def sway(y):
    k = np.clip(y / 20, 0, 1)
    return 1.2 * np.sin(y / 50) * k, 0.9 * np.sin(y / 37 + 1) * k


RBV = np.vectorize(rb); RIV = np.vectorize(ri)


CORDS = [(2 * math.pi * k / 7 + 0.3 * math.sin(k * 2.1), TW, 0.42, 1.0) for k in range(7)] + \
        [(2 * math.pi * k / 4 + 0.4, -TW * 1.6, 0.30, 0.55) for k in range(4)]


def outer_r(th, y):
    th = np.asarray(th, dtype=float); y = np.asarray(y, dtype=float)
    base = RBV(y) + flare(y)
    s = 9.0
    acc = np.zeros(np.broadcast(th, y).shape)
    for (p0, tw, w, amp) in CORDS:
        d = (th - (p0 + tw * y) + np.pi) % (2 * np.pi) - np.pi
        acc += np.exp(s * amp * np.exp(-(d / w) ** 2))
    bump = np.log(acc) / s                       # soft max of the cords: rounded cords, creased valleys between them
    bump = (bump - 0.55) / 0.45
    nz = (0.5 * np.sin(3 * th + 0.11 * y + PH[0]) + 0.4 * np.sin(5 * th - 0.07 * y + PH[1]) + 0.3 * np.sin(9 * th + 0.23 * y + PH[2])
          + 0.25 * np.sin(2 * th + 0.31 * y + PH[3]) + 0.2 * np.sin(14 * th + 0.4 * y + PH[4]))
    return base * (1 + lobeamp(y) * bump + 0.03 * np.cos(4 * th - 0.02 * y + PH[6])) + 0.45 * nz


def inner_r(th, y):
    return RIV(y) + 0.16 * np.cos(18 * th + 0.05 * y) + 0.12 * np.sin(7 * th - 0.09 * y + PH[5])


def wrapd(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def in_open(th, y):
    """the hole mask in (angle, height); arc measured on the mean outer radius so outer + inner agree"""
    r = RBV(y)
    hit = np.zeros_like(th, dtype=bool)
    for o in OPEN:
        a = math.radians(o[1])
        dx = wrapd(th - a) * r
        if o[0] == "door":
            _, _, y0, y1, hw, _ = o
            top = y1 - hw + np.sqrt(np.clip(hw * hw - dx * dx, 0, None))
            hit |= (np.abs(dx) < hw) & (y > y0) & (y < top)
        else:
            _, _, yc, rr, _ = o
            hit |= dx * dx + (y - yc) ** 2 < rr * rr
    return hit


