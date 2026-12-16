"""Bialetti Moka Express 3-cup. Axis +Z, base z=0, knob top z=160 (documented height).
Outside profile scaled from the photo (S3) using that height; gasket/filter/funnel diameters are documented."""
from math import cos, pi
from build123d import *

def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def ring(ro, ri, z0, z1): return cyl(ro, z0, z1) - cyl(ri, z0 - 1, z1 + 1)

def octo(*za):
    """Loft of octagons: (z, across-flats/2) pairs, a flat facing -Y."""
    return loft([Pos(0, 0, z) * Rot(0, 0, 22.5) * RegularPolygon(a / cos(pi / 8), 8) for z, a in za], ruled=True)

def revolve_z(pts): return revolve(Plane.XZ * make_face(Polyline(*pts, close=True).edges()), Axis.Z)

VA = 225                                             # safety-valve face
def at_valve(s): return Rot(0, 0, VA) * Pos(0, 0, 44) * Rot(0, 90, 0) * s   # local +Z -> outward

def boiler():
    s = octo((0, 42), (54, 35)) + cyl(32.2, 53, 68)
    for k in range(3): s -= ring(33, 31.6, 59.5 + 2.6 * k, 60.5 + 2.6 * k)     # thread relief (schematic)
    s -= octo((3, 38.4), (50, 32)) + cyl(27, 49, 69)
    s -= at_valve(cyl(4.6, 20, 50)); s -= at_valve(cyl(9, 36.6, 50))
    return s

def valve():
    hexa = extrude(Pos(0, 0, 36.7) * RegularPolygon(7.2, 6), 5)
    return at_valve(hexa + cyl(4.4, 28, 37) + cyl(5, 41, 44) + cyl(2.2, 43, 48) - cyl(1, 27, 45))

def funnel():
    s = ring(30, 26, 68, 69.2) + ring(26.6, 25.8, 46, 69) + ring(26.6, 5, 45.2, 46) + ring(5, 4.3, 6, 46)
    plate = cyl(26.2, 49.2, 50)
    for r, n in ((8, 8), (14, 14), (20, 20)):
        for k in range(n): plate -= Rot(0, 0, 360 / n * k) * cyl(.8, 49, 51, r)
    return s + plate

def gasket(): return ring(32.5, 25, 69.3, 73.0)

def plate():
    s = cyl(28.75, 73.1, 73.9)
    for r, n in ((5, 6), (10, 12), (15, 18), (20, 24), (25, 30)):
        for k in range(n): s -= Rot(0, 0, 360 / n * k) * cyl(.8, 72, 75, r)
    return s

def tri(z, tip, base, hw): return Pos(0, 0, z) * make_face(Polyline((tip, 0), (base, hw), (base, -hw), close=True).edges())

def collector():
    s = cyl(35, 59, 76) + octo((75, 35.8), (125, 44)) + loft([tri(92, -44, -34, 5), tri(125, -60, -34, 15)], ruled=True)
    cav = octo((79, 33.6), (126, 41.6)) + loft([tri(97, -42, -32, 3), tri(126, -56.5, -32, 12)], ruled=True)
    s -= cav
    s -= cyl(32.75, 58, 73.1) + cyl(28.95, 73, 76)
    s += cyl(7, 75.9, 88) + Pos(0, 0, 99) * Cone(7, 5, 22) + cyl(6.5, 110, 116)
    s -= cyl(3.4, 70, 113)
    s -= box(-10, 10, -1.2, 1.2, 110.5, 113)
    s += box(41.5, 52, -6, -3.3, 116, 134) + box(41.5, 52, 3.3, 6, 116, 134)
    s -= Pos(48, 0, 130) * Rot(90, 0, 0) * Cylinder(1.6, 30)
    return s

def lid():
    s = octo((125.1, 44), (127, 44)) + octo((126.9, 44), (137.9, 10))
    s -= octo((125, 41.5), (126.8, 41.5)) + octo((126.7, 41.5), (135.8, 9))
    s += extrude(tri(125.1, -60, -42.5, 11), 1.7)
    s += box(39.5, 50.5, -3, 3, 126.2, 132.5)
    s -= box(45.0, 52, -7, -3.0, 124, 140) + box(40.9, 52, 3.1, 8, 124, 140) + box(40.9, 52, -8, -3.1, 124, 140)
    s -= Pos(48, 0, 130) * Rot(90, 0, 0) * Cylinder(1.6, 30)
    return s - cyl(2.1, 130, 140)

def knob():
    s = revolve_z([(0, 138), (7, 138), (6.6, 145), (8, 153), (10, 157.5), (8.5, 159.3), (4, 160), (0, 160)])
    for k in range(8): s -= Rot(0, 0, 45 * k) * Pos(10.6, 0, 150) * Rot(0, 6, 0) * Cylinder(2.6, 14)
    return s - cyl(1.9, 137, 149)

def knob_screw(): return cyl(1.8, 130.2, 147) + cyl(3.6, 128.6, 130.2)

def handle():
    pts = [(53, 115.6), (53, 134.5), (63, 135), (73, 130), (79, 118), (78, 108), (71, 90), (63, 79), (58, 69.5), (54, 64.5), (50, 66.5),
           (47.5, 73), (53, 74.6), (59, 84), (64.5, 98), (64.5, 108), (60, 113.5), (53, 113.5), (45.2, 106), (45.2, 112), (46, 115.2)]
    out, tip, inn = pts[1:9], pts[8:11], pts[10:18]
    edges = [Spline(*out), Polyline(*tip), Spline(*inn), Polyline(*pts[17:], pts[0], pts[1])]
    s = extrude(Plane.XZ * make_face([e for w in edges for e in w.edges()]), 6.5, both=True)
    try: s = fillet([e for e in s.edges() if abs(abs(e.center().Y) - 6.5) < .01 and e.length > 15], 2.2)
    except Exception: pass
    return s

def pin(): return Pos(48, 0, 130) * Rot(90, 0, 0) * Cylinder(1.5, 14)

PARTS = {"P001": (boiler, None), "P002": (valve, None), "P003": (funnel, None), "P004": (gasket, None), "P005": (plate, None), "P006": (collector, None),
         "P007": (lid, None), "P008": (knob, None), "P009": (handle, None), "P010": (pin, None), "P011": (knob_screw, None)}
