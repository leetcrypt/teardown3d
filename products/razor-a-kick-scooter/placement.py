"""Strip-down order (follows S1/S3/S6/S7 and the fold patent S12):
0  axle bolts out sideways, fender pivot bolt and nut out, grips off the bar ends, collar clamp bolt out,
   release lever off the bracket
1  T-bar pulled up out of the steering tube (grips ride along), fold pins pushed out
2  wheels drop / roll forward out of the dropouts and fork (bearings and spacer ride along), fender lifts off,
   quick-release clamp up off the steering tube, fold spring out
3  steering tube up (collar clamp rides along), bearings out of the wheels, fender spring out
4  headset lock nuts up the steerer
5  fork down out of the head tube
6  headset bearings out of the head tube
7  head tube / fold bracket lifts off the connector.  Deck and fold connector stay put.
Explode vectors are world vectors; the steering axis leans back RAKE (keep in step with parts.py)."""
from math import radians, sin, cos

RAKE = 10.0
FRONT_X, AX_Z = 509.0, 49.0
S_BAR = (823.0 - 15.5 - AX_Z) / cos(radians(RAKE))
U = (-sin(radians(RAKE)), 0, cos(radians(RAKE)))          # up the steering axis
D = tuple(-v for v in U)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)
REAR, FRONT = (0, 0, AX_Z), (FRONT_X, 0, AX_Z)
STEER_ROT = (0, -RAKE, 0)


def on_axis(s, y=0.0):
    return (FRONT_X - s * sin(radians(RAKE)), y, AX_Z + s * cos(radians(RAKE)))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


BRG_Y = 8.55

PLACE = {
    # rear brake
    "P004": [i(Y, 60, 0)],
    "P005": [i(NY, 60, 0)],
    "P002": [i((-0.4, 0, 1), 90, 2)],
    "P003": [i(Z, 70, 3)],
    # wheels: rear first (_1), front (_2)
    "P009": [i(NY, 45, 0, pos=REAR), i(NY, 45, 0, pos=FRONT)],
    "P010": [i(Y, 45, 0, pos=REAR), i(Y, 45, 0, pos=FRONT)],
    "P006": [i(NZ, 110, 2, pos=REAR), i(X, 140, 2, pos=FRONT)],
    "P008": [i(Z, 0, 2, pos=REAR, follow="P006_1"), i(Z, 0, 2, pos=FRONT, follow="P006_2")],
    "P007": [i(Y, 30, 3, pos=add(REAR, (0, BRG_Y, 0)), follow="P006_1"), i(NY, 30, 3, pos=add(REAR, (0, -BRG_Y, 0)), follow="P006_1"),
             i(Y, 30, 3, pos=add(FRONT, (0, BRG_Y, 0)), follow="P006_2"), i(NY, 30, 3, pos=add(FRONT, (0, -BRG_Y, 0)), follow="P006_2")],
    # handlebar and steering column
    "P025": [i(Y, 70, 0, pos=on_axis(S_BAR, 92), rot=STEER_ROT, follow="P024_1"),
             i(NY, 70, 0, pos=on_axis(S_BAR, -92), rot=STEER_ROT, follow="P024_1")],
    "P024": [i(U, 260, 1)],
    "P023": [i(U, 120, 2)],
    "P022": [i(Y, 40, 0)],
    "P021": [i(U, 0, 3, follow="P020_1")],
    "P020": [i(U, 220, 3)],
    "P019": [i(U, 140, 4, pos=on_axis(156.2), rot=STEER_ROT), i(U, 110, 4, pos=on_axis(150.1), rot=STEER_ROT)],
    "P017": [i(D, 230, 5)],
    "P018": [i(D, 120, 6, pos=on_axis(80.05), rot=STEER_ROT), i(U, 80, 6, pos=on_axis(142.95), rot=STEER_ROT)],
    # fold mechanism
    "P015": [i((-1, 0, 1), 60, 0)],
    "P013": [i(Y, 70, 1)],
    "P014": [i(Y, 70, 1)],
    "P016": [i((-1, 0, 0.5), 80, 2)],
    "P012": [i((0.3, 0, 1), 160, 7)],
    # stay put
    "P011": [i(Z, 0, 8)],
    "P001": [i(Z, 0, 8)],
}
