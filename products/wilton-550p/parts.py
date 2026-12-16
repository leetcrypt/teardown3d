"""Wilton 28824 / 550P vise. Slide axis along X at z=AZ, jaws face X, base z=0.
Documented (S1): jaw width 139.7, throat 69.9, base hole pattern A/B/C/D, hole 12.7, fastener sizes. Rest scaled from drawing/photo."""
from build123d import *
from bd_warehouse.fastener import SocketHeadCapScrew, CheeseHeadScrew

AZ, JT = 135.0, 135 + 30 + 69.9
def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
def xcyl(r, x0, x1, y=0, z=AZ): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def ycyl(r, y0, y1, x=0, z=AZ): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def prism_y(pts, hw): return extrude(Plane.XZ * make_face(Polyline(*pts, close=True).edges()), hw, both=True)
def soften(s, ax, r):
    try: return fillet(s.edges().filter_by(ax), r)
    except Exception: return s

HOLES = [(-53.98, 65.09), (-53.98, -65.09), (65.09, 53.98), (65.09, -53.98)]     # mounting table, S1 page 4

def jaw(x_face, d, ins):
    """Jaw upright: pocket face at x_face, body extends in direction d (+1 rear jaw, -1 front jaw)."""
    xs = lambda *p: [(x_face + d * a, z) for a, z in p]
    top = soften(box(*sorted((x_face, x_face + d * 30)), -69.85, 69.85, JT - 34, JT), Axis.X, 5)
    arm = loft([Pos(x_face + d * 14, 0, JT - 33) * Rectangle(28, 120), Pos(x_face + d * 16, 0, AZ) * Rectangle(30, 70)], ruled=True)
    s = top + arm
    s -= box(*sorted((x_face - d, x_face + d * 9)), -71, 71, JT - 22, JT + 1)
    for y in (-35, 35): s -= xcyl(3.05, *sorted((x_face + d * 8, x_face + d * 26)), y, JT - 11)
    return s

def moving_body():
    s = jaw(-157, -1, 0) + xcyl(40, -200, -166)
    s += soften(prism_y([(-190, AZ), (-166, AZ), (-166, AZ - 60), (-158, AZ - 88), (-172, AZ - 92), (-190, AZ - 70)], 24), Axis.Y, 4)
    s += xcyl(30, -190, 150)
    s -= xcyl(22, -165, 151) + xcyl(11.4, -201, -160)
    s -= box(15, 151, -11, 11, AZ - 31, AZ - 10)
    s -= box(0, 140, -4.6, 4.6, AZ + 27.9, AZ + 31)
    for x in (8, 132): s -= cyl(1.6, AZ + 24, AZ + 31, x)
    return s

def standing_body():
    s = jaw(-97, 1, 0) + xcyl(48, -88, -47) + xcyl(40, -50, 76)
    s += soften(prism_y([(-88, AZ), (-60, AZ), (-60, AZ - 70), (-68, AZ - 86), (-88, AZ - 86)], 24), Axis.Y, 3)
    s -= xcyl(30.3, -98, 77)
    for y, z in ((24.75, 24.75), (-24.75, 24.75)): s -= xcyl(2.55, 50, 77, y, AZ + z)
    for dz in (-16.5, 16.5): s -= xcyl(2.55, -89, -82, 0, AZ - 63 + dz)
    return s - box(-98, -88, -34, 34, AZ - 90, AZ - 30)

def stationary_body():
    s = xcyl(50.5, -45, 75) + cyl(78, 22.2, 36)
    s += loft([Pos(0, 0, 35.5) * Rectangle(96, 70), Pos(0, 0, AZ - 30) * Rectangle(80, 76)], ruled=True)
    s += soften(box(-12, 62, -34, 34, AZ + 30, AZ + 62), Axis.Z, 6)
    s += box(-8, 64, -53, 53, AZ - 17, AZ + 17)
    s -= xcyl(40.2, -46, 76)
    for y in (-50, 50): s -= cyl(6.4, 20, 40, 0, y)
    s -= ycyl(5.1, -60, -38, -32)
    for sy in (-1, 1):
        for x in (3, 53): s -= ycyl(1.6, *sorted((sy * 46, sy * 54)), x)
    return s

def end_cap():
    s = xcyl(50.5, 77, 97) - xcyl(30.4, 76, 98) + xcyl(18, 60, 97) + box(77, 97, -9, 9, AZ - 34, AZ - 12)
    s += box(60, 78, -9, 9, AZ - 21, AZ - 12)
    s -= xcyl(11.2, 59, 98)
    for y in (24.75, -24.75): s -= xcyl(2.7, 76, 98, y, AZ + 24.75) + xcyl(4.6, 91.9, 98, y, AZ + 24.75)
    return s

def base_plate():
    s = cyl(78, 0, 22)
    for x, y in HOLES: s += cyl(19, 0, 13, x, y)
    s -= cyl(68, -1, 12) + cyl(58, 11, 23)
    for x, y in HOLES: s -= cyl(6.35, -1, 14, x, y)
    return s

def locking_pad():
    s = (box(-18, 18, -66, 66, 4.2, 12) & cyl(66.5, 0, 20)) - cyl(20, 3, 13, 40) - cyl(20, 3, 13, -40)
    for y in (-50, 50): s -= cyl(6.4, 3, 13, 0, y)
    return s

def spindle():
    s = xcyl(22, -262, -201) + xcyl(11, -202, 110) + xcyl(6.95, 109, 130)
    for k in range(14): x = 10 + 7 * k; s -= xcyl(12, x, x + 3) - xcyl(9.6, x - 1, x + 4)      # schematic acme thread
    return s - ycyl(7.1, -30, 30, -236)

def pipe_jaw():
    z = AZ - 63
    s = box(-110, -88.1, -18, 18, z - 24, z + 24)
    s -= prism_y([(-111, z - 11), (-111, z + 11), (-98, z)], 20)
    for k in (-1, 0, 1): s -= prism_y([(-111, z + 14 * k - 1), (-111, z + 14 * k + 1), (-108, z + 14 * k)], 20)
    for dz in (-16.5, 16.5): s -= xcyl(2.6, -112, -87, 0, z + dz) + xcyl(4.6, -112, -95, 0, z + dz)
    return s

def insert():
    s = Box(9, 139.7, 22)
    for y in (-35, 35): s -= xcyl(3.2, -6, 6, y, 0) + xcyl(5.4, -6, 1.8, y, 0)
    for k in range(-13, 14): s -= Pos(-4.5, 5.2 * k, 0) * Rot(45, 0, 0) * Box(.8, .7, 40) if abs(k) not in (6, 7) else Pos(0, 0, 99) * Box(1, 1, 1)
    return s

def lockdown(): return ycyl(5, -78, -42, -32) + ycyl(8, -80, -62, -32) + cyl(3, AZ - 26, AZ + 26, -32, -71) + cyl(4.5, AZ - 29, AZ - 23, -32, -71) + cyl(4.5, AZ + 23, AZ + 29, -32, -71)
def nut14():
    return extrude(RegularPolygon(12.12, 6), 10.5) + cyl(9.6, 10, 14) - cyl(7, -1, 15)
def plate():
    s = box(-28, 28, -.6, .6, -13, 13)
    for x in (-25, 25): s -= Pos(x, 0, 0) * Rot(90, 0, 0) * Cylinder(1.6, 5)
    return s
def scale():
    s = box(0, 140, -4.5, 4.5, 0, 1.4)
    for k in range(12): s -= box(14 + 10 * k, 14.6 + 10 * k, -4.6, -1 if k % 2 else 2, 1.1, 2)
    for x in (8, 132): s -= cyl(1.6, -1, 3, x)
    return s

PARTS = {"P001": (lambda: cyl(13, 0, 9) - cyl(7, -1, 10), None), "P002": (lambda: chamfer((Rot(90, 0, 0) * Cylinder(7, 220)).edges(), 1.5), None),
         "P003": (spindle, None), "P004": (lambda: cyl(16, 0, 3) - cyl(7.2, -1, 4), None), "P005": (nut14, None), "P006": (pipe_jaw, None),
         "P007": (lambda: SocketHeadCapScrew("M5-0.8", 10, "iso4762", simple=True), "bd_warehouse.fastener.SocketHeadCapScrew iso4762 M5x10"),
         "P008": (moving_body, None), "P009": (insert, None),
         "P010": (lambda: SocketHeadCapScrew("M6-1", 16, "iso4762", simple=True), "bd_warehouse.fastener.SocketHeadCapScrew iso4762 M6x16"),
         "P011": (lambda: cyl(1.5, 0, 4.3) + cyl(2.2, 4.3, 4.9), None), "P012": (scale, None), "P013": (standing_body, None), "P014": (stationary_body, None),
         "P015": (end_cap, None), "P016": (lambda: CheeseHeadScrew("M5-0.8", 35, "iso1207", simple=True), "bd_warehouse.fastener.CheeseHeadScrew iso1207 M5x35"),
         "P017": (lambda: cyl(1.5, 0, 6) + cyl(2.4, 6, 7), None), "P018": (plate, None), "P019": (lockdown, None), "P020": (base_plate, None),
         "P021": (lambda: Rot(0, 90, 0) * (cyl(3.4, -42, 42) + cyl(5, -42, -38) + cyl(5, 38, 42)), None),
         "P022": (lambda: cyl(9.5, 0, 28) - cyl(6.1, -1, 14) - Pos(0, 0, 21) * Rot(0, 90, 0) * Cylinder(3.5, 30), None),
         "P023": (locking_pad, None), "P024": (lambda: cyl(6, 4, 49.5) + cyl(10, 0, 4.1), None)}
