"""Stanley No. 4 bench plane (Bailey pattern). X along the sole (toe +X, heel -X), Y across, Z up, sole at z=0.
Documented: length 9-3/4 in = 248 mm (S1), iron 50 mm wide (S2). Everything else is scaled from the photo (S4) at that
length, or estimated where hidden (Y-lever, nut, screws).
The iron stack lives in a bed frame: u runs up the 45 deg bed from the cutting edge, w is the bed normal
(w > 0 into the frog, w < 0 out through iron -> chipbreaker -> lever cap)."""
from build123d import *

XM, Z0 = 18.0, 0.3           # cutting edge sits at x=18, 0.3 mm above the sole


def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def bed(s): return Pos(XM, 0, Z0) * Rot(0, -135, 0) * s          # local X=u, Y=y, Z=w -> world
def wcyl(r, w0, w1, u, y=0): return Pos(u, y, (w0 + w1) / 2) * Cylinder(r, w1 - w0)   # along w, in bed frame
def ucyl(r, u0, u1, w, y=0): return Pos((u0 + u1) / 2, y, w) * Rot(0, 90, 0) * Cylinder(r, u1 - u0)  # along u
def side(pts, t): return extrude(Plane.XZ * make_face(Polyline(*pts, close=True).edges()), t, both=True)


def bottom():
    outer = fillet(box(-124, 124, -30, 30, 0, 45).edges().filter_by(Axis.Z), 13)
    inner = fillet(box(-120, 120, -26, 26, 5, 50).edges().filter_by(Axis.Z), 9)
    s = outer - inner
    keep = side([(-130, -1), (-130, 22), (-90, 22), (-60, 40), (40, 40), (70, 22), (130, 22), (130, -1)], 40)
    s = s & keep
    s -= box(9, 24, -25.5, 25.5, -1, 6)                                   # mouth
    for x, y in ((-104, 0), (90, 0), (-10, 22.5), (-10, -22.5)):          # tote rod, knob rod, frog screws
        s -= cyl(2.85 if abs(y) < 1 else 2.5, 0.5, 6, x, y)
    return s


def iron():
    s = box(0, 180, -25, 25, -2.3, 0)
    s -= box(60, 150, -5, 5, -3, 1)                                       # slot
    s -= Pos(150, 0, -1.15) * Cylinder(8, 3)                              # keyhole end
    return bed(s)


def cap_iron():
    s = box(1.5, 115, -25, 25, -4.1, -2.3)
    s -= wcyl(3.0, -5, -1, 100)                                           # tapped hole for the cap-iron screw
    s -= box(60, 80, -7, 7, -5, -1)                                       # clearance for the lever-cap screw
    return bed(s)


def cap_iron_screw():
    return bed(wcyl(7, 0.2, 4.2, 100) + wcyl(2.9, -4.1, 0.2, 100))


def lever_cap():
    s = bed(extrude(Plane.XY.offset(-7.2) * Polygon((10, -25), (95, -18), (95, 18), (10, 25), align=None), 3))
    s += bed(box(84, 100, -10, 10, -10.5, -7.2))                         # cam lever
    s -= bed(wcyl(3.5, -8, -3, 70) + wcyl(7.2, -8, -3, 60) + box(60, 70, -3.5, 3.5, -8, -3))   # keyhole
    return s


def lever_cap_screw():
    return bed(wcyl(6.5, -10.3, -7.3, 70) + wcyl(2.9, -7.3, 7, 70))


def frog():
    plate = bed(box(0, 85, -18, 18, 0, 8)) & box(-200, 200, -50, 50, 5.05, 300)
    foot = box(-24, 4, -24, 24, 5.05, 11)
    web = bed(box(38, 42, -3, 3, 8, 20.5) + ucyl(2.9, 38, 54.6, 20.5))     # adjusting-nut stud and its boss
    s = plate + foot + web
    s -= bed(box(59.5, 67, -2.5, 2.5, -1, 9) + wcyl(3.0, -1, 9, 70))      # Y-lever slot, lever-cap-screw hole
    for y in (22.5, -22.5):
        s -= cyl(2.5, 4, 12, -10, y)
    return s


def y_lever():
    pr = lambda pts: extrude(Plane.XZ * make_face(Polyline(*[(u, w) for u, w in pts], close=True).edges()), 1.5, both=True)
    s = pr([(55, 14), (57.5, 14), (57.5, 16.5), (55, 16.5)]) + pr([(55, 24.5), (57.5, 24.5), (57.5, 27), (55, 27)])
    s += pr([(57.4, 14), (60.5, 14), (60.5, 27), (57.4, 27)]) + pr([(58.5, 14.1), (61, 14.1), (66.5, -2.2), (63.5, -2.2)])
    return bed(s)                    # sketched in (u, w): Plane.XZ maps (a, b) -> (x=a, z=b)


def adjusting_nut():
    s = ucyl(12, 45.5, 54.5, 20.5) - ucyl(3.0, 44, 56, 20.5)
    for k in range(24):
        s -= Pos(50, 0, 20.5) * Rot(15 * k, 0, 0) * Pos(0, 0, 12.4) * Box(10, 1.2, 1.2)   # knurl
    return bed(s)


def lateral_lever():
    s = box(70, 88, -16, -12, 8.2, 10.2) + box(86, 88, -16, -12, 0.3, 10.2) + box(86, 185, -16, -12, 0.3, 2.3)
    s += box(175, 192, -22, -6, 0.3, 2.3)
    return bed(s)


def frog_screw():
    return cyl(3.2, 11, 14) + cyl(2.4, 0.5, 11)


TOTE = [(-119, 5.05), (-72, 5.05), (-80, 20), (-84, 35), (-90, 60), (-94, 85), (-99, 105), (-101, 110), (-118, 112), (-121, 100),
        (-112, 70), (-110, 45), (-116, 25)]


def tote():
    s = side(TOTE, 12.5)
    return s - cyl(2.85, 4, 104, -104) - cyl(5.6, 103.5, 120, -104)


def knob():
    pts = [(0, 5.05), (16, 5.05), (15, 12), (11, 22), (13, 32), (20, 45), (21.5, 52), (18, 60), (10, 64), (0, 65)]
    s = revolve(Plane.XZ * make_face(Polyline(*pts, close=True).edges()), Axis.Z)
    return Pos(90, 0, 0) * (s - cyl(2.85, 4, 58.5) - cyl(5.1, 58, 70))


def tote_rod(): return cyl(2.8, 0.5, 104, -104) + cyl(5.5, 104, 110.2, -104)
def knob_rod(): return cyl(2.8, 0.5, 58.6, 90) + cyl(5, 58.6, 64.5, 90)


PARTS = {"P002": (iron, None), "P003": (cap_iron, None), "P004": (cap_iron_screw, None), "P005": (lever_cap, None),
         "P006": (lever_cap_screw, None), "P007": (frog, None), "P008": (y_lever, None), "P009": (adjusting_nut, None),
         "P010": (lateral_lever, None), "P011": (frog_screw, None), "P012": (tote, None), "P013": (knob, None),
         "P014": (tote_rod, None), "P015": (knob_rod, None), "P017": (bottom, None)}
