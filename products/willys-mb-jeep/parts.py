"""Willys MB / Ford GPW at subassembly level. mm; x forward, y left, z up; rear axle centre at x=0, ground z=0.
Documented: wheelbase 80 in, track 49 in, overall width 62 in, height (top down) 52 in, tires 6.00-16 on 16 x 4.50 wheels,
ground clearance 8 3/4 in (TM 9-803 data, S1 p11); length 132 in (S6); springs 36 1/4 in / 42 in eye centres, 1 3/4 in wide,
8 / 9 leaves, leaf lengths (S3 p99, S4 p161-163). Everything else is scaled from the photo or estimated to fit around those.
Parts are built in place, except the multi-qty ones (rails, rear springs, wheels, tires, headlights, bumperettes), which are
built at the origin and posed in placement.py. Gaps between neighbouring parts are >= 0.5 mm so nothing overlaps."""
from build123d import *

IN = 25.4
WB = 80 * IN                       # 2032 wheelbase
TRACK_Y = 49 * IN / 2              # 622.3 wheel centre plane
R_TIRE = 28 * IN / 2               # 355.6 (16 in bead + 2 x 6 in section)
Z_AX = R_TIRE                      # axle centre height
R_RIM = 202.0                      # 16 in rim
W_TIRE, W_RIM = 152.0, 114.0
DIFF_Y = -230.0                    # both differentials offset to the right (estimated)
SPR_Y = 380.0                      # spring / rail centre line (estimated)
LEAF_T = 0.25 * IN                 # leaf thickness (estimated)
Z_SPR0 = Z_AX + 40 + 1             # spring seat on top of the Ø80 axle tube
RAIL_Z0, RAIL_Z1 = 480.0, 595.0    # rail bottom / top
RAIL_X0, RAIL_X1 = -505.0, 2599.0
FLOOR_Z = 600.0                    # body floor (3 mm sheet)
BELT_Z = 1000.0                    # body beltline / cowl top
DASH_X = 1330.0
TUB_X0 = -480.0                    # rear panel
TUB_HALF = 720.0
WS_TOP = 52 * IN                   # 1320.8 windshield top = overall height, top down (S1)
# steering: gear end of the column outside the left rail, wheel hub in front of the driver
STEER_P0 = Vector(2150, 470, 680)
STEER_C = Vector(1000, 380, 1100)
STEER_U = (STEER_C - STEER_P0).normalized()


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_between(p0, p1, r):
    p0, p1 = Vector(*p0), Vector(*p1)
    d = p1 - p0
    return Solid.make_cylinder(r, d.length, Plane(origin=p0, z_dir=d.normalized()))


def ycyl(r, y0, y1, x, z):
    return cyl_between((x, y0, z), (x, y1, z), r)


def xcyl(r, x0, x1, y, z):
    return cyl_between((x0, y, z), (x1, y, z), r)


# ---------------------------------------------------------------- frame
def rail():
    """One C-channel rail centred at the origin in x, web on the outside (+y), flanges pointing to -y (inward when posed)."""
    L = RAIL_X1 - RAIL_X0
    web = box(-L / 2, L / 2, 21, 25, RAIL_Z0, RAIL_Z1)
    top = box(-L / 2, L / 2, -25, 25, RAIL_Z1 - 5, RAIL_Z1)
    bot = box(-L / 2, L / 2, -25, 25, RAIL_Z0, RAIL_Z0 + 5)
    return web + top + bot


RAIL_IN = SPR_Y - 25 - 0.5          # 354.5: inner face of the rails


def front_tube():
    return ycyl(38, -RAIL_IN, RAIL_IN, 2520, 537)


def inter_xmember():
    return box(2290, 2340, -RAIL_IN, RAIL_IN, 480, 530)


def centre_xmember():
    s = box(1240, 1320, -300, 300, 340, 398)
    s += box(1240, 1320, 300, RAIL_IN, 340, 595) + box(1240, 1320, -RAIL_IN, -300, 340, 595)
    return s


def rear_xmember():
    return box(-505, -455, -RAIL_IN, RAIL_IN, RAIL_Z0, RAIL_Z1) - box(-500, -455.1, -RAIL_IN - 1, RAIL_IN + 1, RAIL_Z0 + 5, RAIL_Z1 - 5)


# ---------------------------------------------------------------- axles, springs
def _axle(x, front):
    s = ycyl(40, -541.6, 541.6, x, Z_AX)                              # housing tubes
    for sg in (1, -1):
        s += ycyl(115, sg * 541.5, sg * 601.5, x, Z_AX)              # brake drum / hub
        if front:
            s += Pos(x, sg * 500, Z_AX) * Sphere(75)                  # closed steering knuckle ball
    diff = Pos(x, DIFF_Y, Z_AX) * scale(Sphere(1), (120, 110, 133))
    s += diff
    snout = xcyl(45, x - 140, x, DIFF_Y, Z_AX) if front else xcyl(45, x, x + 140, DIFF_Y, Z_AX)
    return s + snout


def front_axle():
    return _axle(WB, True)


def rear_axle():
    return _axle(0, False)


def _spring(eye_rear, eye_front, centre, leaves_in, y=0.0):
    """Flat leaf pack: longest (main, with eyes) leaf on top, shorter leaves below, centred on the centre bolt."""
    n = len(leaves_in)
    s = None
    for k, L in enumerate(leaves_in):                                 # k = 0 is the main leaf (top)
        z1 = Z_SPR0 + (n - k) * LEAF_T
        z0 = z1 - LEAF_T
        if k == 0:
            b = box(eye_rear, eye_front, y - 22.25, y + 22.25, z0, z1)
        else:
            h = L * IN / 2
            b = box(centre - h, centre + h, y - 22.25, y + 22.25, z0, z1 + 0.01 if k else z1)
        s = b if s is None else s + b
    ztop = Z_SPR0 + n * LEAF_T
    for xe in (eye_rear, eye_front):
        s += ycyl(16, y - 22.25, y + 22.25, xe, ztop - 3) - ycyl(9, y - 23, y + 23, xe, ztop - 3)
    return s


FRONT_LEAVES = [36.25, 36.25, 30, 26, 23, 18, 14, 10]          # S4 p161
REAR_LEAVES = [42, 42, 36, 32, 28, 23, 19, 15, 11]              # S4 p161/p163
F_EYE_R = WB - 18.125 * IN                                      # rear eye 18 1/8 in behind the centre bolt (S3)
F_EYE_F = F_EYE_R + 36.25 * IN


def front_spring_l():
    return _spring(F_EYE_R, F_EYE_F, WB, FRONT_LEAVES, SPR_Y)


def front_spring_r():
    return _spring(F_EYE_R, F_EYE_F, WB, FRONT_LEAVES, -SPR_Y)


def rear_spring():
    return _spring(-21 * IN, 21 * IN, 0, REAR_LEAVES, 0)


# ---------------------------------------------------------------- wheels
def wheel():
    """At the origin, axis on Y, disc on the -y (inboard) side."""
    rim = ycyl(R_RIM, -W_RIM / 2, W_RIM / 2, 0, 0) - ycyl(R_RIM - 6, -W_RIM, W_RIM, 0, 0)
    flange = ycyl(R_RIM + 0.5, -W_RIM / 2, -W_RIM / 2 + 6, 0, 0) + ycyl(R_RIM + 0.5, W_RIM / 2 - 6, W_RIM / 2, 0, 0)
    flange -= ycyl(R_RIM - 6, -W_RIM, W_RIM, 0, 0)
    disc = ycyl(R_RIM - 5.9, -20, -14, 0, 0) - ycyl(40, -21, -13, 0, 0)
    for k in range(5):                                                # stud bosses
        disc -= Rot(0, k * 72, 0) * ycyl(9, -21, -13, 75, 0)
    for k in range(4):                                                # lightening holes
        disc -= Rot(0, 45 + k * 90, 0) * ycyl(28, -21, -13, 140, 0)
    return rim + flange + disc


def tire():
    prof = Plane.XY * Pos(R_RIM + 1.5 + (R_TIRE - R_RIM - 1.5) / 2, 0) * RectangleRounded(R_TIRE - R_RIM - 1.5, W_TIRE, 45)
    s = revolve(prof, Axis.Y)
    for k in range(36):                                               # chevron-ish tread lugs as grooves
        s -= Rot(0, k * 10, 0) * Pos(R_TIRE, 0, 0) * Rot(0, 0, 25 if k % 2 else -25) * Box(18, 80, 26)
    return s


# ---------------------------------------------------------------- power train
def engine():
    s = box(1650, 2230, -115, 115, 420, 800)                         # block
    s += box(1660, 2220, -105, 105, 800, 870)                         # head
    s += box(1700, 1950, -115, 115, 300, 420.01)                      # oil pan sump (behind the axle)
    s += box(1950, 2200, -115, 115, 405, 420.01)                      # shallow pan
    s += xcyl(190, 1560, 1650.01, 0, 540)                             # flywheel / bell housing
    s += box(1700, 2180, 114.99, 200, 600, 720)                       # manifold (left)
    s += box(1900, 2150, -150, -114.99, 690, 750)                     # generator bracket
    s += xcyl(50, 1900, 2150, -170, 720)                              # generator
    s += xcyl(40, 2229.99, 2240.01, 0, 720)                           # water pump hub
    s += xcyl(180, 2240, 2252, 0, 720)                                # fan (disc)
    s += box(1750, 1850, -40, 40, 869.99, 930)                        # oil filler / air horn
    return s


def transmission():
    s = box(1385, 1555, -110, 110, 481, 700)
    s += xcyl(50, 1554.99, 1559.5, 0, 540)                            # front bearing retainer
    s += box(1420, 1520, -70, 70, 699.99, 730)                        # top cover
    return s


def transfer():
    s = box(1180, 1380, -280, 60, 400, 560)
    s += xcyl(35, 1175, 1180.01, DIFF_Y, 440)                         # rear output
    s += xcyl(35, 1379.99, 1384, DIFF_Y, 440)                         # front output
    return s


def prop_front():
    return cyl_between((1390, DIFF_Y, 440), (WB - 147, DIFF_Y, Z_AX), 25)


def prop_rear():
    return cyl_between((1171, DIFF_Y, 440), (144, DIFF_Y, Z_AX), 25)


# ---------------------------------------------------------------- front sheet metal
def radiator():
    s = box(2370, 2440, -250, 250, 600, 960)                          # core
    s += box(2360, 2450, -260, 260, 940, 980) + box(2360, 2450, -260, 260, 600, 620)   # tanks
    s += Pos(2405, 0, 980) * Cylinder(25, 15, align=(Align.CENTER, Align.CENTER, Align.MIN))   # filler neck
    return s


LAMP_Y, LAMP_Z, LAMP_R = 300.0, 820.0, 90.0


def grille():
    s = box(2460, 2478, -420, 420, 597, 1000)
    s = fillet(s.edges().filter_by(Axis.X), 40)
    for k in range(9):                                                # nine slots
        y = -176 + k * 44
        s -= box(2455, 2485, y - 14, y + 14, 640, 960)
    for sg in (1, -1):
        s -= xcyl(LAMP_R + 2, 2450, 2490, sg * LAMP_Y, LAMP_Z)
    return s


def headlight():
    """At the origin, axis on +X."""
    s = xcyl(LAMP_R, 0, 38, 0, 0)
    s += xcyl(LAMP_R - 12, 37.99, 43, 0, 0)                           # lens
    return s


def hood():
    s = box(1452, 2455, -380, 380, 1000, 1012)
    s += box(1452, 2455, 377, 380, 900, 1000.01) + box(1452, 2455, -380, -377, 900, 1000.01)
    for x in (1700, 2200):                                            # hood clamps
        s += box(x - 20, x + 20, 379.99, 390, 930, 960) + box(x - 20, x + 20, -390, -379.99, 930, 960)
    return s


def _fender(sg):
    """Flat-top fender rolling down over the front of the wheel to a lip; one band profile extruded across its width."""
    outer = [(1452, 880), (2230, 880), (2330, 870), (2400, 840), (2440, 790), (2455, 700)]
    inner = [(1452, 870), (2222, 870), (2322, 860), (2390, 832), (2429, 785), (2445, 700)]
    face = make_face(Plane.XZ * Polyline(*outer, *reversed(inner), close=True))
    y0, y1 = sorted((sg * 465, sg * 787))
    return Pos(0, y0, 0) * extrude(face, amount=y1 - y0)            # Plane.XZ extrudes towards +y


def fender_l():
    return _fender(1)


def fender_r():
    return _fender(-1)


def bumper():
    s = box(2601, 2700, -760, 760, 470, 620) - box(2610, 2701, -761, 761, 480, 610)
    return s


def bumperette():
    """At the origin; placement.py puts one at each rear rail end."""
    return box(-27, 27, -60, 60, -65, 65) - box(-28, 20, -50, 50, -55, 55)


# ---------------------------------------------------------------- body
WH_X = 400.0                      # rear wheel house half length


def body():
    t = 3.0
    s = box(TUB_X0, DASH_X + t, -TUB_HALF, TUB_HALF, FLOOR_Z, FLOOR_Z + t)          # floor
    for sg in (1, -1):
        y0, y1 = sorted((sg * (TUB_HALF - t), sg * TUB_HALF))
        s += box(TUB_X0, 1450, y0, y1, FLOOR_Z, BELT_Z)                             # sides
    s += box(TUB_X0, TUB_X0 + t, -TUB_HALF, TUB_HALF, FLOOR_Z, BELT_Z)              # rear panel
    s += box(DASH_X, DASH_X + t, -TUB_HALF, TUB_HALF, FLOOR_Z, BELT_Z)              # dash
    s += box(DASH_X, 1450, -TUB_HALF, TUB_HALF, BELT_Z - t, BELT_Z)                # cowl top
    for sg in (1, -1):                                                              # rear wheel houses
        yi, yo = sorted((sg * 527, sg * (TUB_HALF - t + 0.01)))
        s -= box(-WH_X, WH_X, *sorted((sg * 527, sg * (TUB_HALF + 1))), FLOOR_Z - 1, 760)   # wheel opening in floor and side
        s += box(-WH_X - t, WH_X + t, yi, yo, 760, 763)
        wi = sorted((sg * 527, sg * 530))
        s += box(-WH_X - t, WH_X + t, wi[0], wi[1], FLOOR_Z, 763)
        s += box(-WH_X - t, -WH_X, yi, yo, FLOOR_Z, 763) + box(WH_X, WH_X + t, yi, yo, FLOOR_Z, 763)
    for sg in (1, -1):                                                              # entry cut-outs in the sides
        s -= box(350, 1250, *sorted((sg * (TUB_HALF - t - 1), sg * (TUB_HALF + 1))), 850, BELT_Z + 1)
    # hole for the steering column (it goes in along its own axis)
    s -= cyl_between(STEER_P0 - STEER_U * 300, STEER_C, 80)
    # grab handles on the rear panel sides
    for sg in (1, -1):
        s += box(TUB_X0 + 100, TUB_X0 + 260, sg * TUB_HALF - (0 if sg > 0 else 15), sg * TUB_HALF + (15 if sg > 0 else 0), 880, 900)
    return s


def ws_lower():
    return box(1395, 1425, -700, 700, BELT_Z + 1, BELT_Z + 31)


def ws_upper():
    z0, z1 = BELT_Z + 32, WS_TOP
    s = box(1400, 1420, -690, 690, z0, z1)
    s -= box(1399, 1421, -660, -15, z0 + 30, z1 - 30)
    s -= box(1399, 1421, 15, 660, z0 + 30, z1 - 30)
    s += box(1408, 1412, -661, -14, z0 + 29, z1 - 29) + box(1408, 1412, 14, 661, z0 + 29, z1 - 29)   # glass
    return s


# ---------------------------------------------------------------- interior
def steering_wheel():
    pl = Plane(origin=STEER_C, z_dir=STEER_U)
    s = pl * Torus(205, 11)
    s += cyl_between(STEER_C - STEER_U * 35, STEER_C + STEER_U * 10, 30)
    for k in range(3):
        a = k * 120 - 90
        s += pl * Rot(0, 0, a) * Pos(105, 0, 0) * Box(190, 14, 8)
    return s


def steering_column():
    s = cyl_between(STEER_P0, STEER_C - STEER_U * 36, 25)
    s += cyl_between(STEER_P0 - STEER_U * 160, STEER_P0 + STEER_U * 0.01, 60)          # gear housing
    return s


def _seat(y0, y1, legs):
    s = box(560, 1060, y0, y1, 805, 870)                                            # cushion
    s += box(500, 560.01, y0, y1, 805, 1150)                                        # back
    if legs:
        s += box(600, 1000, y0 + 30, y1 - 30, 604, 805.01)
    return s


def seat_driver():
    return _seat(170, 590, False)


def seat_passenger():
    return _seat(-590, -170, True)


def seat_rear():
    s = box(-300, 150, -600, 600, 764, 830)
    s += box(-360, -299.99, -600, 600, 764, 1050)
    return s


def fuel_tank():
    s = box(560, 1160, 145, 605, 604, 804)
    s = fillet(s.edges().filter_by(Axis.X), 20)
    s += Pos(1100, 200, 803.99) * Cylinder(30, 10, align=(Align.CENTER, Align.CENTER, Align.MIN))     # filler neck under the seat
    return s


CAN_Y0, CAN_Y1 = -720.0, -370.0


def can_bracket():
    s = box(-486, -481, CAN_Y0 - 15, CAN_Y1 - 2, 600, 900)          # back plate on the rear panel
    s += box(-650, -485, CAN_Y0 - 15, CAN_Y1 - 2, 600, 610)      # shelf
    return s


def jerrycan():
    s = box(-646, -488, CAN_Y0, CAN_Y1, 611, 1081)
    s = fillet(s.edges().filter_by(Axis.Y), 12)
    for z in (750, 900):                                              # pressed X ribs (as grooves)
        s -= box(-647, -640, CAN_Y0 + 40, CAN_Y1 - 40, z - 3, z + 3)
    s += box(-580, -540, CAN_Y0 + 60, CAN_Y1 - 60, 1080.99, 1110)    # handles
    return s


def pintle():
    s = box(-560, -506, -40, 40, 480, 560)
    s += xcyl(18, -600, -559.99, 0, 500)
    return s


PARTS = {
    "P001": (rail, None), "P002": (front_tube, None), "P003": (inter_xmember, None), "P004": (centre_xmember, None),
    "P005": (rear_xmember, None), "P006": (front_axle, None), "P007": (rear_axle, None), "P008": (front_spring_l, None),
    "P009": (front_spring_r, None), "P010": (rear_spring, None), "P011": (wheel, None), "P012": (tire, None),
    "P013": (engine, None), "P014": (transmission, None), "P015": (transfer, None), "P016": (prop_front, None),
    "P017": (prop_rear, None), "P018": (radiator, None), "P019": (grille, None), "P020": (headlight, None),
    "P021": (hood, None), "P022": (fender_l, None), "P023": (fender_r, None), "P024": (bumper, None),
    "P025": (bumperette, None), "P026": (body, None), "P027": (ws_lower, None), "P028": (ws_upper, None),
    "P029": (steering_wheel, None), "P030": (steering_column, None), "P031": (seat_driver, None),
    "P032": (seat_passenger, None), "P033": (seat_rear, None), "P034": (fuel_tank, None), "P035": (can_bracket, None),
    "P036": (jerrycan, None), "P037": (pintle, None),
}
