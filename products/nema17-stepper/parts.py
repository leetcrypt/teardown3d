"""NEMA 17 hybrid stepper. Shaft along +Z, rear face z=0, front face z=47 (datasheet S1).
Documented: 42.3 sq, 47 long, pilot 22x2, shaft 5, 24 out, M3 on 31 mm, 4.5 deep. Internals are estimates."""
from math import cos, sin, radians
from build123d import *
from bd_warehouse.fastener import PanHeadScrew
from bd_warehouse.bearing import SingleRowDeepGrooveBallBearing

W, H = 42.3, 31 / 2
CORNERS = [(x, y) for x in (-H, H) for y in (-H, H)]


def cyl(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def ring(ro, ri, z0, z1):
    return cyl(ro, z0, z1) - cyl(ri, z0 - 1, z1 + 1)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def octa(c, z0, z1):
    b = box(-W / 2, W / 2, -W / 2, W / 2, z0, z1)
    return chamfer(b.edges().filter_by(Axis.Z), c)


def front_cap():
    s = octa(3.2, 37, 47) + cyl(11, 46, 49)
    s -= ring(17.2, 10, 36, 41.5) + cyl(8.05, 36, 45) + cyl(4.5, 44, 50)
    for x, y in CORNERS:
        s -= cyl(1.55, 36, 48, x, y)
    return s


def rear_cap():
    s = octa(3.2, 0, 10)
    s -= ring(17.2, 10, 5.5, 11) + cyl(8.05, 2, 11) + cyl(3.5, -1, 3)
    for x, y in CORNERS:
        s -= cyl(1.6, -1, 11, x, y) + cyl(3.1, -1, 2.5, x, y)
    return s - box(-6.2, 6.2, -22, -17.9, 3, 11)


def stator():
    s = octa(6, 10, 37) - cyl(17.0, 9, 38)
    for k in range(8):
        pole = box(11.8, 17.6, -2.25, 2.25, 10, 37)
        shoe = ring(12.7, 11.2, 10, 37) & box(0, 20, -3.9, 3.9, 10, 37)
        s += Rot(0, 0, 45 * k) * (pole + shoe)
    for k in range(8):                                  # stator teeth: 5 slots per shoe
        for j in range(-2, 3):
            s -= Rot(0, 0, 45 * k + 7.2 * j) * box(11, 11.65, -.35, .35, 9, 38)
    for x, y in CORNERS:
        s -= cyl(1.65, 9, 38, x, y)
    return s


def coil():
    o = fillet(box(12.95, 16.25, -4.5, 4.5, 7, 40).edges().filter_by(Axis.X), 1.5)
    return o - box(12, 17.5, -2.4, 2.4, 9.8, 37.2)


def rotor_cup():
    s = cyl(11.0, 0, 10) - cyl(2.5, -1, 11)
    for k in range(50):
        s -= Rot(0, 0, 7.2 * k) * box(10.5, 12, -.35, .35, -1, 11)
    return s


def shaft():
    return chamfer(cyl(2.5, 2.2, 71).edges().sort_by(Axis.Z)[-1], .5)


def wave_washer():
    return ring(7.6, 5.6, 2.0, 2.7)


def bearing():
    return SingleRowDeepGrooveBallBearing("M5-16-5", "SKT")


def screw():
    return PanHeadScrew("M3-0.5", 40, "iso1580", simple=True)


def leads():
    s = box(-6, 6, -22.4, -18.0, 3.2, 8.2)
    for k in range(4):
        s += Pos(-4.2 + 2.8 * k, -45, 5.7) * Rot(90, 0, 0) * Cylinder(.8, 46)
    return s


PARTS = {"P001": (front_cap, None), "P002": (rear_cap, None), "P003": (stator, None), "P004": (coil, None), "P005": (rotor_cup, None),
         "P006": (lambda: ring(9, 2.5, 0, 3), None), "P007": (shaft, None),
         "P008": (bearing, "bd_warehouse.bearing.SingleRowDeepGrooveBallBearing M5-16-5 (625)"), "P009": (wave_washer, None),
         "P010": (screw, "bd_warehouse.fastener.PanHeadScrew iso1580 M3x40"), "P011": (leads, None)}

# 05 multi-solid allowance: the bd_warehouse bearing is genuinely several pieces sold as one part.
MULTI_SOLID = {"P008": (14, "625ZZ ball bearing from bd_warehouse: outer race, inner race and 12 balls, sold as one bearing")}
