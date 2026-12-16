"""Xiaomi Mi Electric Scooter M365. Z up, ground z=0, X from the front axle (x=0) to the rear (rear axle x=837),
+Y = the rider's right. Wheels Ø216 (8-1/2 x 2.0 tyres, S1/S2), overall 1080 x 430 x 1140 (S4/S1), deck height 87.5 (S4),
motor 6.7 in (S4), rotor Ø110 x 1.8 (S9). Wheelbase 837 and the 11° steering-axis lean are scaled from the photo
(1.52 mm/px using the documented 1080 mm length); every other size is estimated.

Steering parts (fork, folding base, stem, dashboard, headlight) are built in the steering-axis frame AX: local Z along the
axis from the front axle, local X towards the rear. Single parts are built in place; multi-qty parts (tyre, tube, nuts,
reflectors, bearings, grips) are built at the origin and posed by placement.py. Touching parts keep >= 0.05 mm clearance."""
from build123d import *

WR = 108.0                                   # wheel radius (8.5 in tyre)
FX, RX, AZ = 0.0, 837.0, WR                  # front / rear axle x, axle height
LEAN = 11.0                                  # steering axis lean, degrees (scaled from the photo)
AX = Pos(FX, 0, AZ) * Rot(0, LEAN, 0)        # steering-axis frame
S_BAR = 1015.0                               # handlebar centre on the axis
Z_CB, Z_DB, Z_DT = 87.5, 91.5, 160.0         # cover bottom (S4 pedal board height), deck frame bottom, deck top
DX0, DX1 = 150.0, 722.0                      # deck tray length
R_SEAT = 77.5                                # rim / motor tyre seat (6.1 in bead seat, 50/75-6.1 in S6)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def zcyl(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def ycyl(r, y0, y1, x=0, z=0):
    return Pos(x, (y0 + y1) / 2, z) * Rot(-90, 0, 0) * Cylinder(r, y1 - y0)


def yring(ro, ri, y0, y1, x=0, z=0):
    return ycyl(ro, y0, y1, x, z) - ycyl(ri, y0 - 1, y1 + 1, x, z)


def xz_prism(pts, y0, y1):
    """Polygon in the XZ plane extruded over y0..y1."""
    f = make_face(Plane.XZ * Polyline(*pts, close=True))
    s = extrude(f, amount=y1 - y0, dir=(0, 1, 0))
    return Pos(0, y0 - s.bounding_box().min.Y, 0) * s


def revolve_y(pts):
    """(radius, axial) profile revolved about the Y axis through the origin."""
    f = make_face(Plane.XZ * Polyline(*pts, close=True))
    return Rot(-90, 0, 0) * revolve(f, Axis.Z)


# ---------------------------------------------------------------- frame and deck
def frame():
    s = box(DX0, DX1, -75, 75, Z_DB, Z_DT)
    s -= box(DX0 + 6, DX1 - 6, -69, 69, Z_DB - 1, Z_DT - 6)                       # open-bottom tray
    s += xz_prism([(47.1, 272), (62.4, 350.5), (245, 160), (205, Z_DB)], -30, 30)  # neck up to the head tube
    s += AX * (Pos(0, 0, 200) * Cylinder(22, 110))                                 # head tube s 145..255
    for y0 in (41, -49):                                                           # rear dropouts
        s += xz_prism([(690, 154), (860, 135), (860, 92), (690, 92)], y0, y0 + 8)
    s -= AX * (Pos(0, 0, 200) * Cylinder(15, 400))                                 # head tube bore
    s -= ycyl(6.05, -60, 60, RX, AZ)                                               # rear axle holes
    return s


def cover():
    return box(DX0 + 2, DX1 - 2, -74, 74, Z_CB, Z_DB - 0.1)


def mat():
    s = box(250, 700, -70, 70, Z_DT + 0.05, Z_DT + 3)                              # starts behind the neck
    for k in range(22):                                                            # moulded ribs
        x = 265 + k * 20
        s += box(x - 3, x + 3, -62, 62, Z_DT + 3, Z_DT + 4.2)
    return s


def battery():
    s = box(370, 707, -36, 36, 96, 139)
    return fillet(s.edges().filter_by(Axis.X), 4)


def controller():
    s = box(240, 365, -28, 28, 100, 122)
    for k in range(7):                                                             # heat-sink fins
        y = -24 + k * 8
        s += box(245, 360, y - 1.2, y + 1.2, 122, 128)
    return s


def kickstand():
    s = box(595, 620, -85, -75.05, 100, 125)                                       # pivot bracket on the left wall
    s += Pos(593.5, -80, 60) * Rot(0, 13.6, 0) * Box(14, 8, 116)
    s += box(570, 592, -86, -74, 0.5, 6)                                           # foot
    return s


def charge_port():
    return ycyl(10, -40, -30.05, 150, 200) + ycyl(12, -42, -40, 150, 200)              # socket + rubber cap


def side_reflector():
    return box(-30, 30, -0.95, 0.95, -5, 5)


# ---------------------------------------------------------------- wheels
def motor():
    s = ycyl(R_SEAT, -21, 21)
    s += yring(85, 70, 21, 23.5) + yring(85, 70, -23.5, -21)
    s += ycyl(45, 23.5, 27) + ycyl(45, -27, -23.5)
    s += ycyl(6, -48, 48)                                                          # axle (M12)
    return Pos(FX, 0, AZ) * s


TYRE = [(77.6, -20.9), (86, -20.9), (90, -25.4), (100, -25.4), (108, -18), (108, 18), (100, 25.4), (90, 25.4), (86, 20.9), (77.6, 20.9)]
CAV = [(77.0, -16.9), (86, -16.9), (90, -21.4), (100, -21.4), (104, -16), (104, 16), (100, 21.4), (90, 21.4), (86, 16.9), (77.0, 16.9)]


def tyre():
    """Outer tyre at the origin, axis Y; a U section open towards the rim."""
    return revolve_y(TYRE) - revolve_y(CAV)


def tube():
    return revolve_y([(86.5, -17.2), (90, -21.2), (100, -21.2), (103.7, -16.2), (103.7, 16.2), (100, 21.2), (90, 21.2), (86.5, 17.2)])


def axle_nut():
    """M12x1.25 flange nut at the origin on +Y (outside the right fork leg); the left one is turned 180°."""
    s = Pos(0, 41.6, 0) * Rot(-90, 0, 0) * extrude(RegularPolygon(9 * 2 / 3 ** .5, 6), 8, both=False).moved(Location((0, 0, -4)))
    s += ycyl(11, 37.6, 39.0)
    return s - ycyl(6.05, 30, 50)


def rim():
    s = yring(R_SEAT, 70, -21, 21)
    s += yring(85, 70, 21, 23.5) + yring(85, 70, -23.5, -21)
    web = yring(70.5, 19, -4, 4)
    for k in range(5):
        web -= Rot(0, k * 72, 0) * ycyl(17, -6, 6, 45, 0)
    s += web + yring(20, 14.05, -28.95, 24)
    return Pos(RX, 0, AZ) * s


def bearing():
    """6001-size ball bearing ring at the origin on +Y inside the rear hub (estimated)."""
    return yring(13.95, 6.05, 16, 24)


def axle_bolt():
    s = ycyl(6, -57, 50.2)
    s += Pos(0, 50.05, 0) * Rot(-90, 0, 0) * extrude(RegularPolygon(8.5 * 2 / 3 ** .5, 6), 7.95)
    return Pos(RX, 0, AZ) * s


def rotor():
    s = yring(55, 17, -30.8, -29.0)
    for k in range(5):
        s -= Rot(0, k * 72 + 36, 0) * ycyl(7, -32, -28, 37, 0)
    for k in range(5):
        s -= Rot(0, k * 72, 0) * ycyl(2.6, -32, -28, 23, 0)
    return Pos(RX, 0, AZ) * s


def caliper():
    s = box(40, 68, -38, -26, -20, 20)
    s -= ycyl(56, -30.95, -28.85)                                                  # rotor slot
    s += box(60, 68, -41, -38, -14, 14)                                            # mounting tab towards the frame arm
    return Pos(RX, 0, AZ) * Rot(0, -60, 0) * s


def _arc(r0, r1, a0, a1, w, cx):
    pts = []
    import math
    for k in range(13):
        a = math.radians(a0 + (a1 - a0) * k / 12)
        pts.append((cx + r1 * math.cos(a), AZ + r1 * math.sin(a)))
    for k in range(12, -1, -1):
        a = math.radians(a0 + (a1 - a0) * k / 12)
        pts.append((cx + r0 * math.cos(a), AZ + r0 * math.sin(a)))
    return xz_prism(pts, -w, w)


def rear_fender():
    return _arc(113, 116, 10, 125, 30, RX)


def rear_light():
    return box(954, 966, -20, 20, 118, 134)


def fender_hook():
    s = box(827, 847, -10, 10, 224.1, 230)
    s += box(843, 847, -10, 10, 230, 240) + box(835, 847, -10, 10, 240, 243)
    return s


def front_fender():
    return _arc(113, 116, 50, 150, 27, FX)


# ---------------------------------------------------------------- steering
def fork():
    s = Box(28, 8, 145).moved(Location((0, 33.5, 52.5))) + Box(28, 8, 145).moved(Location((0, -33.5, 52.5)))  # legs s -20..125
    s += Pos(0, 0, 130) * Box(36, 75, 20)                                          # crown s 120..140
    s += Pos(0, 0, 219.95) * Cylinder(14, 159.9)                                   # steerer s 140..299.9
    s = AX * s
    s -= box(-6.05, 6.05, -40, 40, -60, AZ + 6.1)                                  # open drop-out slots for the axle
    return s


def fork_reflector():
    return Box(12, 1.95, 80)


def fold_base():
    s = Pos(0, 0, 296.5) * Box(44, 44, 77)                                         # s 258..335
    for y in (17.025, -17.025):
        s += Pos(-15, y, 345) * Box(14, 9.95, 20)                                  # hinge ears s 335..355
    s -= Pos(0, 0, 279) * Cylinder(14.05, 42)                                      # steerer socket s 258..300
    s -= Pos(-15, 0, 345) * Rot(90, 0, 0) * Cylinder(4.05, 60)                     # pivot hole
    return AX * s


def fold_pin():
    return AX * (Pos(-15, 0, 345) * Rot(90, 0, 0) * Cylinder(4, 45))


def fold_latch():
    s = Pos(26, 0, 326.5) * Box(8, 16, 53)                                         # lever lx 22..30, s 300..353
    s += Pos(23.6, 0, 360) * Box(12.8, 16, 16)                                     # hook lx 17.2..30, s 352..368
    s += Pos(31, 0, 302) * Box(4, 10, 10)                                          # thumb tab
    return AX * s


def stem():
    s = Pos(0, 0, 673.5) * Cylinder(17, 633)                                       # tube s 357..990
    s += Pos(-15, 0, 346.05) * Box(14, 23.9, 22)                                   # hinge lug s 335.05..357.05
    s -= Pos(-15, 0, 345) * Rot(90, 0, 0) * Cylinder(4.05, 40)
    s += Pos(0, 0, 1015) * Box(40, 56, 50)                                         # T-head s 990..1040
    s -= Pos(0, 0, S_BAR) * Rot(90, 0, 0) * Cylinder(11.05, 80)                    # handlebar bore
    return AX * s


def dashboard():
    s = Pos(0, 0, 1048) * Box(44, 60, 16)                                          # s 1040.05..1056
    s = fillet(s.edges().filter_by(Axis.Y), 3)
    return AX * Pos(0, 0, 0.05) * s


def headlight():
    s = Pos(-25.05, 0, 1002.5) * Box(10, 24, 15)
    return AX * s


# ---------------------------------------------------------------- handlebar parts (axis Y through the bar centre H)
def handlebar():
    return ycyl(11, -213, 213)


def grip():
    s = yring(16, 11.05, 100, 213)
    for k in range(8):
        s -= yring(17, 15, 108 + k * 13, 111 + k * 13)                              # grip rings
    return s


def throttle():
    s = yring(17, 11.05, 80, 98)
    s += box(-42, -15, 83, 95, -3, 3)                                              # thumb paddle (forward)
    return s


def brake_lever():
    s = yring(17, 11.05, -98, -80)
    s += box(-32, -15, -94, -84, -4, 4)
    s += box(-32, -26, -185, -94, -5, 5)                                           # lever blade under the grip
    return s


def bell():
    s = yring(15, 11.05, -62, -50)
    s += Pos(0, -56, 22) * Cylinder(16, 14)                                        # dome above the bar
    s += box(-4, 4, -59, -53, 14, 15.1)
    return s


H = AX * Pos(0, 0, S_BAR)        # handlebar centre location


def at_bar(shape):
    return Pos(*tuple(H.position)) * shape


PARTS = {
    "P001": (frame, None), "P002": (cover, None), "P003": (mat, None), "P004": (battery, None), "P005": (controller, None),
    "P006": (motor, None), "P007": (tyre, None), "P008": (tube, None), "P009": (axle_nut, None), "P010": (fork, None),
    "P011": (fork_reflector, None), "P012": (front_fender, None), "P013": (rim, None), "P014": (bearing, None),
    "P015": (axle_bolt, None), "P016": (rotor, None), "P017": (caliper, None), "P018": (rear_fender, None),
    "P019": (rear_light, None), "P020": (fender_hook, None), "P021": (kickstand, None), "P022": (charge_port, None),
    "P023": (side_reflector, None), "P024": (fold_base, None), "P025": (fold_pin, None), "P026": (fold_latch, None),
    "P027": (stem, None), "P028": (lambda: at_bar(handlebar()), None), "P029": (grip, None),
    "P030": (lambda: at_bar(throttle()), None), "P031": (lambda: at_bar(brake_lever()), None),
    "P032": (lambda: at_bar(bell()), None), "P033": (dashboard, None), "P034": (headlight, None),
}
