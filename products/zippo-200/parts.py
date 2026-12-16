"""Zippo regular windproof lighter. X = width (38.1), Y = thickness (12.7), Z up; case floor z=0, lid top z=57.15 (documented, S1).
Hinge on the +X narrow side (pin along Y). Wheel on the -X side of the chimney, cam on the +X side. Layout follows patent US 2,032,695 (S2),
proportions scaled from the photo (S6). Every part is built in place; clearances are >= 0.05 mm so nothing overlaps."""
from build123d import *

W, T, HC, HT = 38.1, 12.7, 36.4, 57.15            # case outline, case height, total height
R_OUT = 3.0                                        # vertical corner radius of the case
CI = (37.2, 11.8, 2.55)                            # case / lid inside
IO = (37.0, 11.6, 2.45)                            # insert outside
II = (36.2, 10.8, 2.05)                            # insert inside
PACK = (36.0, 10.6, 1.95)                          # felt / cotton outline
ZI0, ZTP = 0.6, 38.0                               # insert bottom, top of the top plate
WX, WZ, WR = -11.4, 43.9, 4.3                      # flint wheel axis (along Y) and radius
CX, CZ = 14.0, 41.0                                # cam pivot
KX, KZ = 2.4, 0.0                                  # wick x (y = 0)
HX, HZ = W / 2 + 1.15, HC                          # hinge axis (along Y)
SEG = [(-3.7 + 1.5 * k, -3.7 + 1.5 * k + 1.4) for k in range(5)]   # 5 hinge barrels along Y


def rr(w, d, r, z0, z1, x=0):
    return Pos(x, 0, z0) * extrude(RectangleRounded(w, d, r), z1 - z0)


def cyl(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def ycyl(r, y0, y1, x, z):
    """Cylinder along Y."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def ring(ro, ri, z0, z1, x=0):
    return cyl(ro, z0, z1, x) - cyl(ri, z0 - 1, z1 + 1, x)


def knuckles(idx, tab_z0, tab_z1):
    s = None
    for k in idx:
        y0, y1 = SEG[k]
        b = ycyl(1.1, y0, y1, HX, HZ) + box(W / 2 - 0.2, HX, y0, y1, tab_z0, tab_z1)
        b -= ycyl(0.5, y0 - 1, y1 + 1, HX, HZ)
        s = b if s is None else s + b
    return s


def case():
    s = rr(W, T, R_OUT, 0, HC) - rr(*CI, 0.5, HC + 1)
    return s + knuckles((0, 2, 4), HC - 1.4, HC)


def lid():
    s = rr(W, T, R_OUT, HC, HT) - rr(*CI, HC - 1, HT - 0.45)
    return s + knuckles((1, 3), HC, HC + 1.4)


def pin():
    return ycyl(0.45, SEG[0][0], SEG[-1][1], HX, HZ)


CH = (-6.6, 11.4, 2.9)                             # chimney x span and corner radius


def shell():
    s = rr(*IO, ZI0, ZTP) - rr(*II, ZI0 - 1, ZTP + 1)
    cw, cx = CH[1] - CH[0], (CH[0] + CH[1]) / 2
    chim = rr(cw, IO[1], CH[2], ZTP, 53.5, cx) - rr(cw - 0.8, II[1], CH[2] - 0.4, ZTP - 1, 54.5, cx)
    holes = [(-2.5, 49), (2.4, 49), (7.3, 49), (-0.05, 45), (4.85, 45), (-2.5, 41), (2.4, 41), (7.3, 41)]
    for x, z in holes:
        chim -= ycyl(1.1, -7, 7, x, z)
    s += chim
    for sgn in (-1, 1):                             # wheel lugs (S2: 7) and cam lugs (S2: 8)
        y0, y1 = sorted((sgn * 2.35, sgn * 2.75))
        ear = box(WX, CH[0] + 0.3, y0, y1, ZTP, WZ + 2.4) + ycyl(3.0, y0, y1, WX, WZ) + box(WX - 3.0, WX, y0, y1, ZTP, WZ)
        s += ear - ycyl(0.8, -4, 4, WX, WZ)
        y0, y1 = sorted((sgn * 1.35, sgn * 1.75))
        lug = box(CH[1] - 0.3, CX, y0, y1, ZTP, CZ + 2.5) + ycyl(2.5, y0, y1, CX, CZ) + box(CX, CX + 2.5, y0, y1, ZTP, CZ)
        s += lug - ycyl(0.8, -4, 4, CX, CZ)
    return s


def top_plate():
    s = rr(II[0] - 0.05, II[1] - 0.05, II[2], ZTP - 0.4, ZTP)
    s -= cyl(1.8, 30, 40, WX) + cyl(1.8, 30, 40, KX) + box(12.9, 14.1, -1.8, 1.8, 30, 40)
    return s


def flint_tube():
    return ring(1.8, 1.4, 7.0, 39.5, WX)


def wheel():
    s = ycyl(WR, -2.25, 2.25, WX, WZ) - ycyl(0.8, -3, 3, WX, WZ)
    for k in range(36):                             # knurl (schematic)
        s -= Pos(WX, 0, WZ) * Rot(0, 10 * k, 0) * Pos(WR, 0, 0) * Rot(0, 45, 0) * Box(0.45, 3.2, 0.45)
    return s


def rivet(x, z, y_from, head_r):
    return ycyl(0.75, y_from, -y_from, x, z) + ycyl(head_r, -y_from, -y_from + 0.5, x, z)


def wheel_rivet():
    return rivet(WX, WZ, -2.75, 1.3)


def cam_rivet():
    return rivet(CX, CZ, -1.75, 1.15)


def cam():
    prof = Polyline((12.6, 39.0), (15.6, 38.6), (16.4, 40.0), (16.4, 49.5), (13.4, 49.5), (13.0, 44.0), (12.6, 42.0), close=True)
    s = extrude(Plane.XZ * make_face(prof.edges()), 1.25, both=True)
    return s - ycyl(0.8, -3, 3, CX, CZ)


def cam_spring():
    return box(13.3, 13.7, -1.5, 1.5, 28.0, 37.5) + box(13.3, 14.0, -1.5, 1.5, 37.0, 37.5)


def flint():
    return cyl(1.2, 34.1, 39.5, WX)


def flint_spring():
    s = cyl(2.4, ZI0, 1.1, WX) + cyl(1.2, 1.1, 9.0, WX) - box(WX - 2.5, WX + 2.5, -0.25, 0.25, ZI0 - 1, 0.9)   # slotted screw head + shank
    sp = ring(1.25, 0.85, 9.0, 34.0, WX)
    z = 9.4
    while z < 33.5:                                 # coil grooves (schematic, keeps one solid)
        sp -= ring(1.3, 1.05, z, z + 0.35, WX)
        z += 0.9
    return s + sp


def wick():
    return cyl(1.5, 6.0, 45.0, KX)


def cotton():
    s = rr(*PACK, 2.8, 37.4)
    return s - cyl(1.7, 0, 40, KX) - cyl(1.95, 0, 40, WX) - box(12.9, 14.1, -1.8, 1.8, 0, 40)


def felt():
    return rr(*PACK, 1.15, 2.75) - cyl(1.4, 0, 4, WX)


PARTS = {"P001": (case, None), "P002": (lid, None), "P003": (pin, None), "P004": (shell, None), "P005": (top_plate, None),
         "P006": (flint_tube, None), "P007": (wheel, None), "P008": (wheel_rivet, None), "P009": (cam, None), "P010": (cam_rivet, None),
         "P011": (cam_spring, None), "P012": (flint, None), "P013": (flint_spring, None), "P014": (wick, None), "P015": (cotton, None),
         "P016": (felt, None)}
