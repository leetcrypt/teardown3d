"""SKS Rennkompressor floor pump. Z up, barrel axis on Z, floor z=0. Feet fold out along X, the gauge pod faces -Y (front).
Documented: barrel ~540 long (S22), bore 30 (S26 cup seal), handle 250 (S5), gauge Ø50 x 25 (S27), feet span 350 (S22).
Everything else is scaled from the photo (S23) or estimated. Parts are built in place except the multi-qty ones
(feet, treads, handle plates) and the gauge, which are built at the origin and posed in placement.py.
Clearances between touching parts are >= 0.05 mm so nothing overlaps."""
from build123d import *

R_OUT, R_IN = 16.0, 15.0                 # barrel, bore 30 mm (S26)
Z_B0, Z_B1 = 20.0, 560.0                 # barrel bottom (in the socket) / top: 540 long (S22)
R_ROD = 4.0                              # Ø8 rod (estimated)
Z_PIST = 60.0                            # piston washer bottom = rod bottom (handle down)
Z_CAP0, Z_CAP1, Z_CONE = 550.0, 580.0, 596.0
Z_NUT0, Z_NUT1 = 680.0, 686.5
Z_H = 700.0                              # handle axis
R_HMID = 11.0                            # handle waist under the plates
Z_ROD1 = 722.0
VALVE_Z = 150.0                          # brass outlet height
GAUGE_POS, GAUGE_ROT = (0, -50, 40), (60, 0, 0)   # keep in step with placement.py


def cyl(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def ring(ro, ri, z0, z1):
    return cyl(ro, z0, z1) - cyl(ri, z0 - 1, z1 + 1)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def gauge_frame(shape):
    return Pos(*GAUGE_POS) * Rot(*GAUGE_ROT) * shape


# ---------------------------------------------------------------- base
def base():
    s = box(-50, 50, -35, 35, 0, 35)
    s = fillet(s.edges().filter_by(Axis.Z), 8)
    s += cyl(21, 0, 62)                                              # barrel socket
    s += gauge_frame(cyl(31, -30, 0))                                # gauge pod, faces front and 30° up
    s -= gauge_frame(cyl(25.3, -20, 1))                              # gauge recess
    s -= cyl(R_OUT + 0.05, Z_B0, 63)                                 # barrel bore
    s -= box(-200, 200, -200, 200, -100, 0)                          # flat floor
    return s


def foot():
    """One fold-out loop on +X (the -X one is the same part turned 180° in placement.py). Flat frame for the wire."""
    o = Pos(112.6, 0, 2) * extrude(RectangleRounded(125, 60, 10), 6)
    i = Pos(112.6, 0, 1) * extrude(RectangleRounded(113, 48, 4), 8)
    return o - i


def tread():
    s = box(66, 160, -27, 27, 8.2, 12.2)
    for k in range(6):
        x = 72 + k * 16.4
        s += box(x - 2.5, x + 2.5, -27, 27, 12.2, 18.2)
    return s


def gauge():
    """Built on +Z at the origin, face up (z 0..5 sticks out of the pod); placement.py tilts it into the pod."""
    s = cyl(25, -20, 5)
    s -= cyl(22, 3.5, 6)                                             # glass recess
    s += Pos(4, 0, 3.9) * Box(14, 1.2, 0.8)                          # needle
    return s


# ---------------------------------------------------------------- barrel and top
def barrel():
    return ring(R_OUT, R_IN, Z_B0, Z_B1)


def cap():
    s = cyl(20, Z_CAP0, Z_CAP1)
    for k in range(24):                                              # knurl grooves
        s -= Rot(0, 0, k * 15) * Pos(20.6, 0, (Z_CAP0 + Z_CAP1) / 2) * Cylinder(1.2, Z_CAP1 - Z_CAP0 + 2)
    s += Pos(0, 0, Z_CAP1) * extrude(Circle(14), Z_CONE - Z_CAP1, taper=20)
    s -= cyl(R_OUT + 0.05, Z_CAP0 - 1, Z_B1 + 0.05)                  # sleeve over the barrel top
    s -= cyl(R_ROD + 0.3, Z_B1, Z_CONE + 1)                          # rod guide
    return s


def rod():
    return cyl(R_ROD, Z_PIST, Z_ROD1)


def piston():
    return ring(13, R_ROD + 0.05, Z_PIST, Z_PIST + 4)


def cup():
    z = Z_PIST + 4
    return ring(14.9, R_ROD + 0.05, z, z + 3) + ring(14.9, 12.5, z + 3, z + 18)


# ---------------------------------------------------------------- handle set
def spring():
    try:
        h = Helix(pitch=6.5, height=Z_NUT0 - Z_CONE - 2.6, radius=8.0)
        s = sweep(h.location_at(0) * Circle(0.9), h, is_frenet=True)
        return Pos(0, 0, Z_CONE + 1.0) * s
    except Exception:
        return ring(8.9, 7.1, Z_CONE + 0.1, Z_NUT0 - 0.1)


def hexnut(af, z0, z1, hole=R_ROD + 0.05):
    return Pos(0, 0, z0) * extrude(RegularPolygon(af / 3 ** .5, 6), z1 - z0) - cyl(hole, z0 - 1, z1 + 1)


def nut():
    return hexnut(13, Z_NUT0, Z_NUT1)


def acorn():
    z0 = Z_H + R_HMID + 2.2                                          # on the upper plate
    s = Pos(0, 0, z0) * extrude(RegularPolygon(13 / 3 ** .5, 6), 7)
    s += Pos(0, 0, z0 + 7) * Sphere(6.2) & cyl(10, z0 + 7, z0 + 20)
    s += cyl(6.2, z0 + 6.9, z0 + 7.1)
    return s - cyl(R_ROD + 0.05, z0 - 1, Z_ROD1 + 0.5)


def plate():
    """Upper handle plate at the origin: flat on top, flanges down the sides of the handle waist. Lower one = turned over."""
    s = box(-30, 30, -15, 15, 0, 2) + box(-30, 30, -15, -13, -8, 0) + box(-30, 30, 13, 15, -8, 0)
    return s - cyl(R_ROD + 0.1, -1, 3)


def handle():
    pts = [(-125, 0), (-125, 12), (-122, 15.5), (-112, 16), (-45, 14), (-33, R_HMID), (33, R_HMID), (45, 14), (112, 16),
           (122, 15.5), (125, 12), (125, 0)]
    prof = Plane.XZ * Polyline(*pts, close=True)
    s = revolve(make_face(prof), Axis.X)
    s = Pos(0, 0, Z_H) * s
    return s - cyl(R_ROD + 0.05, Z_H - 20, Z_H + 20)


# ---------------------------------------------------------------- outlet and hose
def valve():
    s = Pos(-16.2, 0, VALVE_Z) * Rot(0, -90, 0) * extrude(RegularPolygon(14 / 3 ** .5, 6), 13.8)
    s += Pos(-30, 0, VALVE_Z) * Rot(0, -90, 0) * extrude(Circle(3.5), 12)
    return s


def hose():
    pts = [(-42.3, 0, VALVE_Z), (-80, -10, 120), (-130, -60, 60), (-120, -150, 30), (-20, -190, 25), (90, -160, 25), (150, -80, 30)]
    path = Spline(*pts, tangents=[(-1, 0, 0), (1, 0.6, 0)])
    prof = Plane(origin=path @ 0, z_dir=path % 0) * Circle(4)
    return sweep(prof, path=path)


PARTS = {"P001": (base, None), "P002": (foot, None), "P003": (tread, None), "P004": (gauge, None), "P005": (barrel, None),
         "P006": (cap, None), "P007": (rod, None), "P008": (piston, None), "P009": (cup, None), "P011": (spring, None),
         "P012": (nut, None), "P013": (acorn, None), "P014": (plate, None), "P015": (handle, None), "P016": (valve, None),
         "P017": (hose, None)}
