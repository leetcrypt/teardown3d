"""Shimano Acera RD-M360-SGS rear derailleur, modelled in place (every pose is the origin).

Frame: X = forward (right in the photo), Z = up, Y = INBOARD (away from the camera, which is on the drive side).
The helpers below are written with outboard = +Y (easier to read); PARTS mirrors every solid across the XZ plane at the end,
so the delivered model is a correct right-hand derailleur seen from the drive side like the photo (a first build without
the mirror came out as a left-hand mirror image). Origin = B-axle centre,
Y=0 = inboard face of the B-knuckle stack (the hanger, not modelled, sits at Y<0). Chain plane Y=-5.
Positions are scaled from the Commons photo using the 12.7 mm chain pitch (~8 px/mm); fastener sizes are from
EV-RD-M360-2808 (S1). Everything else is estimated. Bands along Y keep parts apart:
  inner plate -11..-9 | pulleys -9..-1 | outer plate -1..1.2 | B/P-knuckle core 2..22 | links 5..8 & 17..20 | cover 22..36
"""
from math import cos, sin, radians, atan2, degrees, hypot
from build123d import *
from bd_warehouse.fastener import PanHeadScrew

PIVOT = (54, -46)          # P-axle (cage pivot)
GUIDE = (34, -70)          # guide pulley centre
TENS = (49, -140)          # tension pulley centre
LZ = (-57.5, -46.5)        # link height band
SHELF_T, SHELF_B = (-46, -40), (-64, -58)
PIN_B, PIN_P = 6, 26       # link pin x on the B- and P-knuckle
Y_OUT, Y_IN = (17, 20), (5, 8)
BARREL = (12, -52)         # (y, z) of the cable adjusting barrel axis (runs along X)
LIMIT = [(7, -60), (17, -60)]
ANCHOR = (44, -54)         # cable fixing bolt (x, z), axis along Y


# ---------- helpers: everything is built in world coordinates ----------
def cy(r, y0, y1, x=0, z=0):
    """Cylinder along Y."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(-90, 0, 0) * Cylinder(r, y1 - y0)


def cx(r, x0, x1, y=0, z=0):
    """Cylinder along X."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def cz(r, z0, z1, x=0, y=0):
    """Cylinder along Z."""
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def xz(pts, y0, y1, r=0):
    """Polygon drawn in the side view (x, z), extruded across Y from y0 to y1, vertical edges filleted by r."""
    if sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]                                   # clockwise faces extrude along -Z
    s = extrude(Polygon(*pts, align=None), y1 - y0)
    if r:
        try:
            s = fillet(s.edges().filter_by(Axis.Z), r)
        except Exception:
            pass
    return Rot(90, 0, 0) * Pos(0, 0, -y1) * s


def ring_y(ro, ri, y0, y1, x=0, z=0):
    return cy(ro, y0, y1, x, z) - cy(ri, y0 - 1, y1 + 1, x, z)


def hull_pts(c1, r1, c2, r2, n=24):
    """Outline of two circles joined by tangents (a 'stadium' between different radii), as a point list."""
    (x1, z1), (x2, z2) = c1, c2
    a = atan2(z2 - z1, x2 - x1)
    pts = []
    for k in range(n + 1):
        t = a + radians(90) + radians(180) * k / n
        pts.append((x1 + r1 * cos(t), z1 + r1 * sin(t)))
    for k in range(n + 1):
        t = a - radians(90) + radians(180) * k / n
        pts.append((x2 + r2 * cos(t), z2 + r2 * sin(t)))
    return pts


def screw_m4(length):
    return PanHeadScrew("M4-0.7", length, "iso1580", simple=True)


# ---------- A01 B-axle assembly ----------
def b_axle():
    s = cy(5, -8, 20) + cy(6.5, 20, 26)
    s -= Pos(0, 26, 0) * Rot(-90, 0, 0) * extrude(RegularPolygon(2.9, 6), -3.5)   # 5 mm hex socket
    return chamfer(s.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Y)[0], 0.6)


def b_spring():
    try:
        h = Helix(1.5, 8.4, 7.8)
        s = sweep(h.location_at(0) * Circle(0.65), h, is_frenet=True)
        return Pos(0, 2.4, 0) * Rot(-90, 0, 0) * s
    except Exception:
        return sum((ring_y(8.45, 7.15, 2.4 + 1.5 * k, 3.6 + 1.5 * k) for k in range(6)), Part())


def stopper_plate():
    s = cy(10, -2, 0) + xz([(-2, 2), (-18, 2), (-18, 11), (-6, 11)], -2, 0, 1)     # tab towards the rear
    s += box(-18, -16, -8, -2, 1, 12)                                                 # bent flange carrying the B-screw
    return s - cy(5.1, -3, 1) - cx(2.05, -19, -15, y=-6, z=6)


def e_ring():
    return ring_y(8, 5.05, -3, -2.4) - box(-2.5, 2.5, -4, -1, 5, 9)


def seal_ring():
    return ring_y(9.5, 5.3, 0, 1.5)


def b_tension_screw():
    return Pos(-18, -6, 6) * Rot(0, -90, 0) * screw_m4(12)          # head behind the flange, tip pointing forward


# ---------- A03 limit screws, A04 barrel, A05 cable anchor ----------
def limit_screw():
    return screw_m4(14.5)


def limit_plate():
    s = box(-14.8, -14, 3, 21, -64, -57.5)
    for y, z in LIMIT:
        s -= cx(2.1, -16, -13, y, z)
    return s


def barrel():
    s = cx(2.5, -22, -15.5, *BARREL) + cx(4.6, -34, -22, *BARREL)
    for k in range(12):                                                  # knurl
        a = 30 * k
        s -= Pos(-28, BARREL[0] + 4.6 * cos(radians(a)), BARREL[1] + 4.6 * sin(radians(a))) * Rot(a, 0, 0) * Box(12.5, 1.0, 1.0)
    return s - cx(1.6, -35, -14, *BARREL)                               # housing / cable bore


def barrel_spring():
    return cx(3.6, -21.8, -20.2, *BARREL) - cx(2.7, -23, -19, *BARREL)


def anchor_bolt():
    x, z = ANCHOR
    s = cy(2.5, 10, 23.2, x, z) + cy(4.2, 23.2, 26.5, x, z)
    return s - Pos(x, 26.5, z) * Rot(-90, 0, 0) * extrude(RegularPolygon(2.3, 6), -2.5)


def anchor_plate():
    x, z = ANCHOR
    s = cy(5.5, 22, 23.2, x, z) + box(x - 9, x, 22, 23.2, z - 2, z + 2)  # washer with a cable-groove tab
    return s - cy(2.6, 21, 24, x, z) - box(x - 9, x - 4, 22.8, 23.3, z - 0.8, z + 0.8)


# ---------- pulleys, bushings, caps, bolts ----------
def pulley():
    teeth = Circle(21.4)
    for k in range(11):
        teeth += Rot(0, 0, 360 / 11 * k) * Polygon((20.5, -2.6), (23.6, -1.1), (23.6, 1.1), (20.5, 2.6), align=None)
    rim = extrude(teeth, 2.2)                           # chain-engaging ring, centred on the chain plane
    rim = Pos(0, 0, -1.1) * rim
    web = Pos(0, 0, -1.8) * extrude(Circle(18.5), 3.6)
    hub = Pos(0, 0, -3) * extrude(Circle(7), 6)
    s = rim + web + hub
    for k in range(5):                                  # lightening holes in the web
        s -= Rot(0, 0, 72 * k) * Pos(12.8, 0, 0) * Cylinder(3.3, 10)
    s -= Cylinder(4.05, 10)
    return Rot(-90, 0, 0) * s                           # axis along Y, centred at the origin


def guide_pulley():
    return Pos(GUIDE[0], -5, GUIDE[1]) * pulley()


def tension_pulley():
    return Pos(TENS[0], -5, TENS[1]) * pulley()


def bushing():                       # instances placed at each pulley centre
    return ring_y(4, 2.6, -8, -2)


def cap():                           # inboard cap; the outboard instance is placed 7 mm further out
    return ring_y(6.5, 2.6, -9, -8)


def pulley_bolt():
    s = cy(2.5, -12.75, 1.2) + cy(4.5, 1.2, 4)
    return s - Pos(0, 4, 0) * Rot(-90, 0, 0) * extrude(RegularPolygon(1.7, 6), -2.2)


# ---------- cage plates ----------
def outer_plate():
    pts = [(62, -38), (66, -48), (64, -70), (61, -100), (70, -122), (71, -148), (60, -160), (30, -170), (5, -169), (1, -164),
           (16, -150), (33, -118), (40, -96), (41, -78), (27, -70), (30, -60), (46, -40), (54, -35)]
    s = xz(pts, -1, 1.2, 2)
    s += cy(7, -1, 1.2, *GUIDE)
    s -= xz([(51, -78), (55, -80), (53, -108), (47, -110)], -2, 2, 1.5)                    # long window
    s -= xz([(18, -158), (36, -160), (34, -150)], -2, 2, 1)                                # small window in the tail
    for c in (GUIDE, TENS):
        s -= cy(2.6, -2, 2, *c)
    return s - cy(4.05, -2, 2, *PIVOT)


def inner_plate():
    s = xz(hull_pts(GUIDE, 7.5, TENS, 8.5), -11, -9)
    s += xz([(40, -146), (56, -146), (54, -160), (44, -162)], -11, -9, 1.5)                # chain-guide tab
    s -= xz([(36, -90), (40, -90), (45, -120), (41, -120)], -12, -8, 1)
    for c in (GUIDE, TENS):
        s -= cy(2.55, -12, -8, *c)
    return s


# ---------- knuckles, links, pins ----------
def b_knuckle():
    s = cy(11, 1.5, 22)                                                                   # B-axle boss
    s += xz([(-9, -5), (9, -5), (4, -38), (-14, -38)], 4, 20, 2)                          # arm
    s += box(-14, 0, 2, 22, -66, -38)                                                     # core block
    s += box(0, 10, 2, 22, *SHELF_T) + box(0, 10, 2, 22, *SHELF_B)                       # clevis shelves
    s += cx(5, -20, -14, *BARREL)                                                         # barrel boss
    s -= cy(5.1, 0, 23) + cy(7, 20, 23)                                                   # axle bore + head counterbore
    s -= ring_y(9.6, 6, 1, 12)                                                            # spring cavity (open inboard)
    s -= cx(2.55, -21, -14, *BARREL)
    for y, z in LIMIT:
        s -= cx(2.05, -15, 0, y, z)
    for y in (sum(Y_OUT) / 2, sum(Y_IN) / 2):
        s -= cz(1.55, -67, -37, PIN_B, y)
    return s


def link(y0, y1):
    s = box(2, 30, y0, y1, *LZ)
    s = fillet(s.edges().filter_by(Axis.Y), 2.5)
    for x in (PIN_B, PIN_P):                             # pivot bosses: the pins run across the thin plate
        s += cz(3, *LZ, x, (y0 + y1) / 2)
    for x in (PIN_B, PIN_P):
        s -= cz(1.55, -60, -44, x, (y0 + y1) / 2)
    return s - box(11, 21, y0 - 1, y1 + 1, -54, -50)


def pin():                           # placed at the four pin positions
    return cz(1.5, -64, -40)


def p_knuckle():
    s = box(32, 70, 2, 22, -60, -38) + cy(8, 2, 22, *PIVOT)
    s += box(22, 32, 2, 22, *SHELF_T) + box(22, 32, 2, 22, *SHELF_B)
    cover = [(-6, -12), (20, -10), (46, -10), (62, -14), (72, -22), (76, -34), (72, -44), (64, -48), (33, -48), (31, -45.6), (22, -45.6), (-6, -38)]
    s += xz(cover, 22, 34, 3)
    s += xz([(4, -14), (60, -13), (66, -24), (8, -26)], 34, 36, 2)                        # raised "ACERA" band
    s -= cy(4.05, 1, 23, *PIVOT)
    s -= cy(2.55, 9, 23, *ANCHOR)
    for y in (sum(Y_OUT) / 2, sum(Y_IN) / 2):
        s -= cz(1.55, -67, -37, PIN_P, y)
    return s


def p_axle():
    return cy(4, -1, 20, *PIVOT)


_PARTS = {
    "P011": (b_axle, None), "P012": (b_spring, None), "P013": (stopper_plate, None), "P014": (e_ring, None), "P015": (seal_ring, None),
    "P002": (b_tension_screw, "bd_warehouse.fastener.PanHeadScrew iso1580 M4x12"),
    "P031": (limit_screw, "bd_warehouse.fastener.PanHeadScrew iso1580 M4x14.5"), "P032": (limit_plate, None),
    "P041": (barrel, None), "P042": (barrel_spring, None), "P051": (anchor_bolt, None), "P052": (anchor_plate, None),
    "P006": (pulley_bolt, None), "P071": (guide_pulley, None), "P072": (tension_pulley, None), "P073": (bushing, None), "P074": (cap, None),
    "P008": (inner_plate, None), "P021": (b_knuckle, None), "P022": (lambda: link(*Y_OUT), None), "P023": (lambda: link(*Y_IN), None),
    "P024": (pin, None), "P025": (p_knuckle, None), "P026": (outer_plate, None), "P027": (p_axle, None),
}


def _mirrored(f):
    return lambda: mirror(f(), about=Plane.XZ)


PARTS = {k: (_mirrored(f), g) for k, (f, g) in _PARTS.items()}
