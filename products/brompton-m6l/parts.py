"""Brompton folding bicycle (M-type bar, mudguards, 2x3 = 6 speed), unfolded, at subassembly level.
World frame: X forward, Y to the rider's left (drive side = -Y), Z up, ground z=0, bottom bracket at x=0.
Documented: 16" 349 rims, 35-349 tyre -> OD 419 (S21 tyre wall 'Marathon Racer'), 50T chainring / 13-16T BWR sprockets /
100-link chain / JIS 119 mm BB (S2), overall length ~1470 (Cycling UK / museum values agree with the photo scale), 100 mm
grips, 170 mm cranks (S20 Brompton chainset). Everything else is scaled from the photo (S21: 1.43 mm/px at 1280 px, tyre OD
as the reference) or estimated. Most parts are built in place; the parts used twice (hinge clamp lever and plate, headset
cup, grips, brake levers, brake calipers) are built at the origin and posed in placement.py.
Every pair of touching parts keeps >= 0.1 mm clearance so 06 reports no overlaps."""
from math import cos, sin, radians, pi
from build123d import *

BB = (0.0, 0.0, 250.0)
RA = (-380.0, 0.0, 210.0)          # rear axle
FA = (675.0, 0.0, 210.0)           # front axle
SEAT_DEG = 73.7                    # seat tube angle (scaled)
SD = (-cos(radians(SEAT_DEG)), 0.0, sin(radians(SEAT_DEG)))
HEAD_DEG = 13.0                    # steering axis lean from vertical (scaled)
HU = (-sin(radians(HEAD_DEG)), 0.0, cos(radians(HEAD_DEG)))
H0 = (555.0, 0.0, 490.0)
BC = (436.0, 0.0, 1012.0)          # handlebar clamp centre
BAR_X, BAR_Z, R_BAR = 418.0, 1100.0, 11.1
TYRE_R, TYRE_W = 209.5, 35.0       # 35-349: OD 419
RIM_IN, RIM_OUT = 158.0, 174.2
CR_PITCH = 12.7 / (2 * sin(pi / 50))   # 50T  -> 101.1
SP_PITCH = 12.7 / (2 * sin(pi / 16))   # 16T  -> 32.6
CRANK = 170.0
CY = -40.0                         # chain line (y of chain centre)


def seat(t):
    return (BB[0] + SD[0] * t, 0.0, BB[2] + SD[2] * t)


def head(t):
    return (H0[0] + HU[0] * t, 0.0, H0[2] + HU[2] * t)


def add(a, b, k=1.0):
    return tuple(x + k * y for x, y in zip(a, b))


def tube(p0, p1, r):
    p0, p1 = Vector(*p0), Vector(*p1)
    d = p1 - p0
    return Plane(origin=(p0 + p1) * 0.5, z_dir=d) * Cylinder(r, d.length)


def ycyl(c, r, y0, y1):
    """Cylinder along Y through point c (x, z), from y0 to y1."""
    return tube((c[0], y0, c[2]), (c[0], y1, c[2]), r)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def swept(pts, r, tangents=None):
    path = Spline(*pts, tangents=tangents) if tangents else Spline(*pts)
    prof = Plane(origin=path @ 0, z_dir=path % 0) * Circle(r)
    return sweep(prof, path=path)


def hull2d(pts):
    pts = sorted(set(pts))
    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    lo, hi = half(pts), half(reversed(pts))
    return lo[:-1] + hi[:-1]


def xz_prism(poly, y0, y1):
    """Closed polygon [(x, z)] in the XZ plane, extruded from y0 to y1."""
    face = make_face(Polyline(*[(x, y0, z) for x, z in poly], close=True))
    return extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def circle_pts(c, r, n=120):
    return [(round(c[0] + r * cos(2 * pi * k / n), 4), round(c[2] + r * sin(2 * pi * k / n), 4)) for k in range(n)]


def arc_band(c, r_in, r_out, phi0, phi1, y0, y1):
    """Annular sector around a Y axis through c, angles in degrees from +X towards +Z."""
    ring = ycyl(c, r_out, y0, y1) - ycyl(c, r_in, y0 - 1, y1 + 1)
    n = max(4, int((phi1 - phi0) / 5) + 1)
    wedge = [(c[0], c[2])] + [(c[0] + 2 * r_out * cos(radians(phi0 + (phi1 - phi0) * k / (n - 1))),
                               c[2] + 2 * r_out * sin(radians(phi0 + (phi1 - phi0) * k / (n - 1)))) for k in range(n)]
    return ring & xz_prism(wedge, y0 - 2, y1 + 2)


def polar(c, r, phi, y):
    return (c[0] + r * cos(radians(phi)), y, c[2] + r * sin(radians(phi)))


# ================================================================ main frame (rear section) and front frame
def main_frame():
    s = ycyl(BB, 21, -34, 34)                                                   # BB shell
    s += tube(seat(18), seat(280), 19)                                          # seat tube
    s += swept([seat(229), (150, 0, 492), (415, 0, 500)], 19, tangents=[(1, 0, 0.05), (1, 0, 0)])   # main tube
    s += tube((409, 0, 500), (415, 0, 500), 26)                                 # hinge flange
    for y0, y1 in ((21, 27), (-27, -21)):                                       # rear frame pivot lugs
        s += box(-75, -20, y0, y1, 285, 315)
    s += box(-40, -10, -27, 27, 285, 315)                                       # lug bridge through the seat tube
    s -= tube(seat(24), seat(300), 16.05)                                       # seat pillar bore
    s -= ycyl(BB, 17.1, -40, 40)                                                # BB bore
    return s


def front_frame():
    s = tube((416.5, 0, 500), head(16.4), 19)                                   # front main tube
    s += tube((415.5, 0, 500), (421.5, 0, 500), 26)                             # hinge flange
    s += tube(head(-50), head(65), 22)                                          # head tube
    s -= tube(head(-60), head(75), 15.3)                                        # steerer bore
    return s


def hinge_plate():
    return box(-11, 11, -5.4, 0, -15, 15)


def hinge_lever():
    s = ycyl((0, 0, 0), 5, -12, -5.5)
    s += box(-35, 35, -17, -11.9, -6, 6)
    return s


def headset():
    return tube((0, 0, 0), (0, 0, 6), 18) - tube((0, 0, -1), (0, 0, 7), 12.85)


def seat_clamp():
    s = tube(seat(262), seat(278), 24) - tube(seat(261), seat(279), 19.3)
    p = add(seat(270), (0, 0, 0))
    s += box(p[0] - 4, p[0] + 4, -38, -23.5, p[2] - 6, p[2] + 6)               # QR lever stub on the right
    return s


def carrier_block():
    s = box(576, 606, -25, 25, 510, 545)
    return fillet(s.edges().filter_by(Axis.Y), 4)


# ================================================================ rear frame, suspension block, tensioner
PIVOT = (-60.0, 0.0, 300.0)
APEX = (-125.0, 0.0, 440.0)


def rear_frame():
    s = ycyl(PIVOT, 13, -20.5, 20.5)
    for sy in (1, -1):
        s += tube((-72, 8 * sy, 297), (-380, 64 * sy, 210), 9)                  # chain stays
        s += tube((-125, 18 * sy, 440), (-380, 64 * sy, 210), 8)                 # seat stays
        s += box(-395, -365, *sorted((58 * sy, 66 * sy)), 195, 225)            # dropout
    s += ycyl(APEX, 10, -25, 25)                                                # apex bridge
    s -= ycyl(RA, 5.2, -90, 90)                                                 # axle hole
    s -= box(RA[0] - 5.2, RA[0] + 5.2, -90, 90, 150, 210)                       # open slot (wheel drops out)
    return s


def suspension_block():
    return tube((-114.5, 0, 440), (-81, 0, 440), 15)


PUL1, PUL2 = (-345.0, 0.0, 150.0), (-320.0, 0.0, 125.0)


def tensioner():
    poly = hull2d(circle_pts(RA, 12, 48) + circle_pts(PUL1, 8, 32) + circle_pts(PUL2, 8, 32))
    s = xz_prism(poly, -80, -74)
    s -= ycyl(RA, 5.4, -85, -60)
    for p in (PUL1, PUL2):
        s += ycyl(p, 3, -74.5, -44)                                             # pulley pins
        s += ycyl(p, 15, -44.5, -38.5)                                          # jockey wheels
    return s


# ================================================================ steering
def fork():
    s = tube(head(-60), head(71), 12.7)                                         # steerer
    s += Plane(origin=head(-65), x_dir=(HU[2], 0, -HU[0]), z_dir=HU) * Box(30, 112, 14)   # crown
    for sy in (1, -1):
        s += tube(add(head(-68), (0, 50 * sy, 0)), (FA[0], 50 * sy, FA[2] + 6), 11)
        s += box(660, 690, *sorted((44 * sy, 56 * sy)), 195, 225)              # dropout
    s -= ycyl(FA, 4.7, -80, 80)
    s -= box(FA[0] - 4.7, FA[0] + 4.7, -80, 80, 150, 210)
    return s


def stem():
    s = tube(head(72), head(525), 17.5)
    s += tube(head(125), head(131), 26)                                         # hinge flanges (fused)
    s += ycyl(BC, 18, -30, 30)                                                  # bar clamp
    s -= ycyl(BC, 11.2, -40, 40)
    return s


def handlebar():
    s = ycyl(BC, R_BAR, -35, 35)
    for sy in (1, -1):
        s += swept([(BC[0], 35 * sy, BC[2]), (430, 90 * sy, 1050), (BAR_X, 145 * sy, BAR_Z)], R_BAR,
                   tangents=[(0, sy, 0), (0, sy, 0)])
        s += ycyl((BAR_X, 0, BAR_Z), R_BAR, *sorted((145 * sy, 290 * sy)))
    return s


def grip():
    return ycyl((0, 0, 0), 16, -50, 50) - ycyl((0, 0, 0), 11.25, -51, 51)


def brake_lever():
    s = ycyl((0, 0, 0), 15, -6.5, 6.5) - ycyl((0, 0, 0), 11.25, -7, 7)
    s += box(11.5, 18.5, -6, 6, -14, -4)                                          # pivot boss
    s += box(17, 25, -40, 40, -30, -10)                                         # blade
    return s


def shifter(big):
    s = ycyl((0, 0, 0), 15, -7, 7) - ycyl((0, 0, 0), 11.25, -8, 8)
    s += box(-32 if big else -26, -5, -9, 9, 11.5, 30 if big else 24)              # pod with gear window
    return s


def hub_shifter():
    return Pos(BAR_X, -160, BAR_Z) * shifter(True)


def derailleur_shifter():
    return Pos(BAR_X, 160, BAR_Z) * shifter(False)


# ================================================================ wheels
def hub(axle_r, axle_y, body_r, body_y, fl_r, fl_y, driver=None):
    s = ycyl((0, 0, 0), axle_r, -axle_y, axle_y)
    s += ycyl((0, 0, 0), body_r, -body_y, body_y)
    for sy in (1, -1):
        s += ycyl((0, 0, 0), fl_r, *sorted((sy * (fl_y - 1.5), sy * (fl_y + 1.5))))
    if driver:
        s += ycyl((0, 0, 0), 14, -driver, -body_y + 0.5)
    return s


def rim_spokes(fl_r, fl_y, n=28):
    prof = Polyline((RIM_IN, -10), (RIM_OUT, -10), (RIM_OUT, 10), (RIM_IN, 10), close=True)
    s = revolve(make_face(Plane.XY * prof), Axis.Y)
    for k in range(n):
        a = 2 * pi * (k + 0.5 * (k % 2)) / n
        sy = 1 if k % 2 == 0 else -1
        p0 = ((fl_r + 0.8) * cos(a), sy * fl_y, (fl_r + 0.8) * sin(a))
        p1 = ((RIM_IN + 1) * cos(a), sy * 4, (RIM_IN + 1) * sin(a))
        s += tube(p0, p1, 1.0)
    return s


def tyre():
    prof = Pos(TYRE_R - TYRE_W / 2, 0) * Circle(TYRE_W / 2)
    return revolve(Plane.XY * prof, Axis.Y)


def front_hub():
    return Pos(*FA) * hub(4.5, 50, 16, 24, 22, 23.5)


def front_rim():
    return Pos(*FA) * rim_spokes(22, 23.5)


def front_tyre():
    return Pos(*FA) * tyre()


def rear_hub():
    return Pos(*RA) * hub(5, 67, 32, 26, 45, 25.5, driver=50)


def rear_rim():
    return Pos(*RA) * rim_spokes(45, 25.5)


def rear_tyre():
    return Pos(*RA) * tyre()


def sprockets():
    s = ycyl(RA, SP_PITCH - 0.2, -42.5, -39.5)                                 # 16T
    s += ycyl(RA, 12.7 / (2 * sin(pi / 13)) - 0.2, -47, -44)                    # 13T
    s += ycyl(RA, 18, -44.2, -42.3)                                             # spacer
    return s - ycyl(RA, 14.2, -60, -30)


# ================================================================ drivetrain
ANG_R = 15.0   # right crank forward and 15 deg up; left crank opposite


def crank_end(sign):
    a = radians(ANG_R) + (pi if sign > 0 else 0)
    return (BB[0] + CRANK * cos(a), 0.0, BB[2] + CRANK * sin(a))


def crank_arm(sign):
    """sign -1 = right (drive) side, +1 = left."""
    e = crank_end(sign)
    y0, y1 = sorted((61 * sign, 73 * sign))
    mid = ((BB[0] + e[0]) / 2, (BB[2] + e[2]) / 2)
    ang = -ANG_R if sign < 0 else 180 - ANG_R
    s = Pos(mid[0], (y0 + y1) / 2, mid[1]) * Rot(0, ang, 0) * Box(CRANK, y1 - y0, 22)
    s += ycyl(e, 12, y0, y1)
    s += ycyl(BB, 20, *sorted((47 * sign, 73 * sign)))
    return s - ycyl(BB, 8.2, -90, 90)


def right_crankset():
    s = crank_arm(-1)
    s += ycyl(BB, CR_PITCH - 0.1, -43.5, -40.5) - ycyl(BB, 85, -50, -35)      # 50T ring (teeth not drawn)
    for k in range(5):
        s += Pos(BB[0], -45.25, BB[2]) * Rot(0, k * 72 + 20, 0) * Pos(54, 0, 0) * Box(74, 4.5, 14)   # spider arms
    return s


def left_crank():
    return crank_arm(1)


def bb_cartridge():
    return ycyl(BB, 16.8, -34, 34) + ycyl(BB, 8, -59.5, 59.5)


def chain():
    outer = hull2d(circle_pts(BB, CR_PITCH + 6, 180) + circle_pts(RA, SP_PITCH + 6, 90))
    inner = hull2d(circle_pts(BB, CR_PITCH + 0.4, 180) + circle_pts(RA, SP_PITCH + 0.4, 90))
    return xz_prism(outer, CY - 3.0, CY + 3.0) - xz_prism(inner, CY - 5, CY + 5)


def pedal(sign, folding):
    e = crank_end(sign)
    y0 = 73.5 * sign
    s = ycyl(e, 6, *sorted((y0, 91 * sign)))
    s += box(e[0] - 35, e[0] + 35, *sorted((90 * sign, 190 * sign)), e[2] - 12, e[2] + 12)
    s -= box(e[0] - 27, e[0] + 27, *sorted((100 * sign, 180 * sign)), e[2] - 13, e[2] + 13)   # open cage
    s += ycyl(e, 7, *sorted((90 * sign, 190 * sign)))                         # pedal axle body
    if folding:
        s += box(e[0] + 20, e[0] + 35, *sorted((95 * sign, 120 * sign)), e[2] + 11, e[2] + 16)   # latch plate
    return s


def left_pedal():
    return pedal(1, True)


def right_pedal():
    return pedal(-1, False)


# ================================================================ seat
def seat_pillar():
    s = tube(seat(60), seat(790), 15.9)
    s += tube(seat(430), seat(445), 18)                                         # telescopic collar
    top = seat(790)
    s += box(top[0] - 25, top[0] + 25, -15, 15, top[2] - 2, top[2] + 15)        # saddle clamp head
    return s


def saddle():
    """Pear-shaped shell: 280 long, 160 wide at the back, 50 at the nose, 45 thick with rounded top edges."""
    half = [(-335, 0), (-330, 22), (-290, 27), (-230, 32), (-160, 62), (-95, 80), (-62, 70), (-55, 35), (-55, 0)]
    pts = [(x, y) for x, y in half] + [(x, -y) for x, y in reversed(half[1:-1])]
    outline = make_face(Spline(*[(x, y, 1025) for x, y in pts] + [(pts[0][0], pts[0][1], 1025)]))
    s = extrude(outline, 45)
    try:
        s = fillet(s.edges().group_by(Axis.Z)[-1], 12)
    except Exception:
        pass
    return s


# ================================================================ mudguards, stays, roller
def front_mudguard():
    s = arc_band(FA, 224, 226, 30, 195, -25, 25)
    p = polar(FA, 225, 195, 0)
    s += box(p[0] - 1.5, p[0] + 1.5, -25, 25, p[2] - 90, p[2] + 1)               # mudflap
    return s


def rear_mudguard():
    return arc_band(RA, 224, 226, 60, 150, -25, 25)


def front_stays():
    s = None
    for sy in (1, -1):
        a = polar(FA, 40, 15, 64 * sy)
        b = polar(FA, 230, 40, 27 * sy)
        leg = tube(a, b, 2) + Pos(*b) * Sphere(2)
        s = leg if s is None else s + leg
    s += tube(polar(FA, 230, 40, 30), polar(FA, 230, 40, -30), 2)
    return s


ROLLER_C = polar(RA, 250, 133, 0)


def rear_stays():
    s = None
    for sy in (1, -1):
        pts = [polar(RA, 45, 160, 87 * sy), polar(RA, 220, 137, 30 * sy), polar(RA, 238, 135, 30 * sy), polar(RA, 250, 133, 16 * sy)]
        for p, q in zip(pts, pts[1:]):
            seg = tube(p, q, 2) + Pos(*q) * Sphere(2)
            s = seg if s is None else s + seg
    s += ycyl(ROLLER_C, 3, -16, 16)                                             # roller axle
    return s


def roller():
    return ycyl(ROLLER_C, 20, -7.5, 7.5) - ycyl(ROLLER_C, 3.2, -9, 9)


# ================================================================ brakes, lamp
def caliper():
    """Body at the origin (x 0..30, y +-10, z 0..33); arms to the rim not drawn."""
    s = box(0, 30, -10, 10, 0, 33)
    return fillet(s.edges().filter_by(Axis.Y), 5)


def lamp():
    s = box(622, 660, -18, 18, 438, 468)
    s = fillet(s.edges().filter_by(Axis.X), 6)
    return s


PARTS = {
    "P001": (main_frame, None), "P002": (front_frame, None), "P003": (hinge_lever, None), "P004": (hinge_plate, None),
    "P005": (seat_clamp, None), "P006": (carrier_block, None), "P007": (headset, None),
    "P008": (rear_frame, None), "P009": (suspension_block, None), "P010": (tensioner, None),
    "P011": (fork, None), "P012": (stem, None), "P013": (handlebar, None), "P014": (grip, None), "P015": (brake_lever, None),
    "P016": (hub_shifter, None), "P017": (derailleur_shifter, None),
    "P018": (front_hub, None), "P019": (front_rim, None), "P020": (front_tyre, None),
    "P021": (rear_hub, None), "P022": (rear_rim, None), "P023": (rear_tyre, None), "P024": (sprockets, None),
    "P025": (right_crankset, None), "P026": (left_crank, None), "P027": (bb_cartridge, None), "P028": (chain, None),
    "P029": (left_pedal, None), "P030": (right_pedal, None),
    "P031": (seat_pillar, None), "P032": (saddle, None),
    "P033": (front_mudguard, None), "P034": (rear_mudguard, None), "P035": (front_stays, None), "P036": (rear_stays, None),
    "P037": (roller, None), "P038": (caliper, None), "P039": (lamp, None),
}
