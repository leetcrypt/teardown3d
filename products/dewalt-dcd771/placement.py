"""Poses + explode plan. Parts are modelled in the global frame (see parts.py), so most poses are the origin.
Explode sequence = a teardown: battery, screws, belt hook -> both clamshell halves -> controls, chuck screw ->
chuck -> collar -> clutch spring/detent -> spindle -> motor -> gear case -> planet stages."""
from math import cos, sin, radians, sqrt

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)


def i(pos=(0, 0, 0), rot=(0, 0, 0), vec=Z, dist=10, order=0, follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


# outer surface (photo side) of the housing at (x, z), same numbers as parts.py, used to seat the screw heads
def _surf(x, z):
    ys = []
    if 14 <= x <= 130:
        t = (x - 14) / 116
        a, b = 27 + (25.5 - 27) * t, 33 + (28 - 33) * t
        if abs(z) < b:
            ys.append(a * sqrt(1 - (z / b) ** 2))
    if x < 14:
        f = sqrt(max(0.0, 1 - ((14 - x) / 14) ** 2))
        a, b = 27 * f, 33 * f
        if abs(z) < b:
            ys.append(a * sqrt(1 - (z / b) ** 2))
    if 44 <= x <= 99 and -118 <= z <= -20:
        ys.append(20)
    if 41 <= x <= 107.5 and -157.5 <= z <= -117:
        ys.append(32)
    return max(ys or [0])


def seat(x, z, r=2.8):
    pad = 0.8 if x < 14 else 0.05                       # the dome is a ruled loft: facets sit proud of the formula
    return round(max(_surf(x, z + dz) for dz in (-r, -r / 2, 0, r / 2, r)) + pad, 2)


SCREWS = [(41.6, -25), (81, -25), (8, -20), (60, -100), (86, -108), (50, -140), (100, -140)]
CELLS = [54, 74, 94, 114, 134]
P1 = [(a, 0, 3.5) for a in (0, 120, 240)]          # stage-1 planets (x centre 82.5)
P2 = [(a, 0, 3.5) for a in (60, 180, 300)]         # stage-2 planets (x centre 93)


def planet(xc, a, order, vec, dist):
    return i((xc, 12 * cos(radians(a)), 12 * sin(radians(a))), vec=vec, dist=dist, order=order)


PLACE = {
    # order 0: battery out, screws and belt hook off
    "P033": [i(vec=NZ, dist=110, order=0)],
    "P032": [i(vec=Z, dist=35, order=1, follow="P033_1")],
    "P034": [i((x, 0, -170.5), vec=Z, dist=25, order=2, follow="P033_1") for x in CELLS],
    "P013": [i((x, seat(x, z), z), (-90, 0, 0), Y, 170, 0) for x, z in SCREWS],
    "P016": [i(vec=NY, dist=170, order=0)],
    # order 1: clamshell halves (overmould + logo panel ride along)
    "P001": [i(vec=Y, dist=110, order=1)],
    "P018": [i(vec=Y, dist=0, order=1, follow="P001_1")],
    "P014": [i(vec=Y, dist=12, order=1, follow="P001_1")],
    "P002": [i(vec=NY, dist=110, order=1)],
    "P019": [i(vec=NY, dist=0, order=1, follow="P002_1")],
    "P015": [i(vec=NY, dist=12, order=1, follow="P002_1")],
    # order 2: controls, chuck screw
    "P008": [i(vec=Z, dist=45, order=2)],
    "P004": [i(vec=Y, dist=55, order=2)],
    "P005": [i(vec=NZ, dist=60, order=2)],
    "P003": [i(vec=Y, dist=35, order=1)],
    "P012": [i(vec=X, dist=200, order=2)],
    # order 3-6: chuck, collar, clutch spring + detent, spindle
    "P011": [i(vec=X, dist=110, order=3)],
    "P010": [i(vec=X, dist=60, order=4)],
    "P031": [i(vec=X, dist=60, order=5)],
    "P009": [i(vec=Z, dist=20, order=5)],
    "P030": [i(vec=X, dist=80, order=6)],
    # order 7-9: motor out of the back, then opened up
    "P020": [i(vec=NX, dist=60, order=7)],
    "P021": [i(vec=NX, dist=0, order=7, follow="P020_1"), i(rot=(180, 0, 0), vec=NX, dist=0, order=7, follow="P020_1")],
    "P025": [i(vec=X, dist=8, order=8, follow="P020_1")],
    "P023": [i(vec=NX, dist=60, order=8, follow="P020_1")],
    "P022": [i(vec=NX, dist=30, order=9, follow="P020_1")],
    "P024": [i(vec=NX, dist=0, order=9, follow="P022_1")],
    # order 8-11: gear case forward, then the planet stages
    "P026": [i(vec=X, dist=45, order=8)],
    "P027": [planet(82.5, a, 9, NX, 30) for a, _, _ in P1] + [planet(93, a, 11, NX, 10) for a, _, _ in P2],
    "P028": [i(vec=NX, dist=20, order=10)],
    "P029": [i(vec=X, dist=0.0, order=11)],
}
