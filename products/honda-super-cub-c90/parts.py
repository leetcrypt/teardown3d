"""Honda C90 Cub (C90E). Z up, ground z=0, X forward (rear axle x=0, front axle x=1181), +Y = rider's left.
Documented (S1, Honda UK brochure): wheelbase 1181, length 1821, width 640 (handlebar), height 980 (mirrors), seat height 780,
ground clearance 130, tyres 2.50-17 (-> Ø559 x 64). Everything else is estimated from those and the 500 px photo (S2).
Wheels, mirrors, cushions and other repeated parts are built at the origin and posed in placement.py; the rest in place.
Clearances between touching parts are >= 0.5 mm so nothing overlaps (06 checks it)."""
from math import acos, atan2, cos, degrees, hypot, radians, sin

from build123d import *

WB = 1181.0
RA, FA = (0.0, 280.0), (WB, 280.0)          # axles (x, z)
R_TYRE, R_TYRE_IN, TYRE_W = 279.4, 219.45, 64.0
R_RIM_OUT, R_RIM_IN, RIM_W = 219.0, 196.0, 40.0

# steering: head pipe centre, axis tilted 27 deg back; trail ~80 mm (estimated)
HEAD = (894.0, 720.0)
RAKE = radians(27)
AX_DN = (sin(RAKE), 0.0, -cos(RAKE))        # down-forward along the steering axis
AX_FW = (cos(RAKE), 0.0, sin(RAKE))         # perpendicular, forward-up

# engine
CRANK = (490.0, 255.0)
CYL_Z = 275.0
ENG_SPROCKET = (430.0, 225.0)
R_RSPROCKET, R_FSPROCKET = 70.0, 22.0
CHAIN_Y = (42.0, 47.0)

# swing arm
PIVOT = (370.0, 310.0)
LEG_Y = (60.0, 72.0)


def ax(t, off=0.0):
    """Point on the steering axis, t mm below the head pipe centre (negative = above), off mm forward of it."""
    return (HEAD[0] + t * AX_DN[0] + off * AX_FW[0], HEAD[1] + t * AX_DN[2] + off * AX_FW[2])


def p3(xz, y=0.0):
    return (xz[0], y, xz[1])


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def rbox(x0, x1, y0, y1, z0, z1, r):
    s = box(x0, x1, y0, y1, z0, z1)
    return fillet(s.edges(), r)


def between(p, q, r):
    """Cylinder of radius r from 3D point p to q."""
    d = [b - a for a, b in zip(p, q)]
    return Solid.make_cylinder(r, hypot(*d), Plane(origin=p, z_dir=d))


def ycyl(x, z, r, y0, y1):
    return between((x, y0, z), (x, y1, z), r)


def xcyl(y, z, r, x0, x1):
    return between((x0, y, z), (x1, y, z), r)


def bar(p, q, w, h, y0, y1):
    """Flat bar in the XZ plane from p to q (x, z), h tall (perpendicular), between y0 and y1."""
    L = hypot(q[0] - p[0], q[1] - p[1])
    a = degrees(atan2(q[1] - p[1], q[0] - p[0]))
    return Pos((p[0] + q[0]) / 2, (y0 + y1) / 2, (p[1] + q[1]) / 2) * Rot(0, -a, 0) * Box(L + w, y1 - y0, h)


def revolve_y(face):
    return revolve(face, Axis.Y)


def xz_face(pts):
    """Closed polygon given in (x, z) -> a face in the XZ plane (y = 0)."""
    return make_face(Polyline(*[(x, 0, z) for x, z in pts], close=True))


def snap(s, axis, lo):
    """Move s so its bounding box starts at lo along axis 0/1/2 (extrude direction follows the face winding)."""
    bb = s.bounding_box()
    d = lo - (bb.min.X, bb.min.Y, bb.min.Z)[axis]
    return Pos(*[d if k == axis else 0 for k in range(3)]) * s


def xz_prism(pts, y0, y1):
    return snap(extrude(xz_face(pts), y1 - y0), 1, y0)


def tangent_hull(c1, r1, c2, r2, y0, y1):
    """Prism (y0..y1) of the convex hull of two circles in XZ."""
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]
    d = hypot(dx, dz)
    a = atan2(dz, dx)
    b = acos((r1 - r2) / d)
    pts = [(c1[0] + r1 * cos(a + b), c1[1] + r1 * sin(a + b)), (c2[0] + r2 * cos(a + b), c2[1] + r2 * sin(a + b)),
           (c2[0] + r2 * cos(a - b), c2[1] + r2 * sin(a - b)), (c1[0] + r1 * cos(a - b), c1[1] + r1 * sin(a - b))]
    s = xz_prism(pts, y0, y1)
    s += ycyl(c1[0], c1[1], r1, y0, y1) + ycyl(c2[0], c2[1], r2, y0, y1)
    return s


# ------------------------------------------------------------------ wheels (built at the axle = origin, axis Y)
def tyre():
    f = Plane.XY * Pos((R_TYRE + R_TYRE_IN) / 2, 0) * RectangleRounded(R_TYRE - R_TYRE_IN, TYRE_W, 22)
    return revolve_y(make_face(f.wires()[0]) if not isinstance(f, Face) else f)


def rim():
    o = Plane.XY * Pos((R_RIM_OUT + R_RIM_IN) / 2, 0) * Rectangle(R_RIM_OUT - R_RIM_IN, RIM_W)
    i = Plane.XY * Pos((R_RIM_OUT + R_RIM_IN) / 2 + 4, 0) * Rectangle(R_RIM_OUT - R_RIM_IN, RIM_W - 8)
    return revolve_y(o) - revolve_y(i)


def spokes():
    s = None
    for k in range(36):
        a = radians(k * 10)
        side = 1 if k % 2 else -1
        p = (60 * cos(a), side * 28, 60 * sin(a))
        q = (192 * cos(a + radians(4 * side)), side * 9, 192 * sin(a + radians(4 * side)))
        c = between(p, q, 1.8)
        s = c if s is None else s + c
    return s


def hub(drum_r=55.0):
    s = ycyl(0, 0, 30, -40, 40)
    s += ycyl(0, 0, 48, 26, 30) + ycyl(0, 0, 48, -30, -26)
    s += ycyl(0, 0, drum_r, -40, -12)
    return s - ycyl(0, 0, 7, -41, 41)


def brake_panel():
    s = ycyl(0, 0, 58, -56, -41)
    s += box(-15, 15, -59.5, -55.5, -72, -30)                 # cam lever boss (below the axle)
    return s - ycyl(0, 0, 7, -61, -40)


def sprocket():
    s = ycyl(0, 0, R_RSPROCKET, *CHAIN_Y) - ycyl(0, 0, 32, CHAIN_Y[0] - 1, CHAIN_Y[1] + 1)
    for k in range(36):
        a = radians(k * 10)
        s -= ycyl(R_RSPROCKET * cos(a), R_RSPROCKET * sin(a), 3.2, CHAIN_Y[0] - 1, CHAIN_Y[1] + 1)
    return s


# ------------------------------------------------------------------ frame and body
def backbone_path():
    pts = [(HEAD[0] - 5, 0, HEAD[1] - 20), (850, 0, 620), (770, 0, 530), (690, 0, 492), (600, 0, 500)]
    return Spline(*pts)


def frame():
    path = backbone_path()
    sec = Plane(origin=path @ 0, x_dir=(0, 1, 0), z_dir=path % 0) * RectangleRounded(90, 70, 15)
    s = sweep(sec, path)
    s += between(p3(ax(-85)), p3(ax(85)), 22)                # head pipe
    # under-seat body (tank well open at the top) and the rear frame over the fender
    s += rbox(285, 640, -80, 80, 480, 712, 12)               # clear of the rear tyre (x < 279.4)
    s += rbox(-300, 300, -50, 50, 600, 690, 10)
    s += box(600, 640, -30, 30, 345, 500)                    # engine hanger
    s -= box(330, 620, -70, 70, 560, 720)                    # tank well
    s -= between(p3(ax(-120)), p3(ax(120)), 14)              # steering bore
    return s


def rear_fender():
    f = Plane.XY * Pos(302, 0) * Rectangle(4, 76)
    s = revolve(f, Axis.Y, 125)                                # sweeps from +X towards -Z ... rotate into place
    return Pos(RA[0], 0, RA[1]) * Rot(0, -20, 0) * Rot(0, 180, 0) * s     # covers 75..200 deg (from +X towards +Z)


def leg_shield():
    """Plan view: a shallow U (lateral y, fore x), 4 mm thick, extruded up, then cut to the outline seen from the front."""
    prof = [(-235, 770), (-200, 815), (-120, 850), (0, 862), (120, 850), (200, 815), (235, 770)]
    pts = [(x_, y_, 0) for y_, x_ in prof] + [(x_ - 4, y_, 0) for y_, x_ in reversed(prof)]
    s = snap(extrude(make_face(Polyline(*pts, close=True)), 530), 2, 230)   # z 230..760
    outline = [(-240, 225), (240, 225), (240, 600), (175, 765), (-175, 765), (-240, 600)]
    cut = Plane.YZ * Polyline(*outline, close=True)
    s &= Pos(600, 0, 0) * extrude(make_face(cut), 400)
    s -= box(700, 900, -60, 60, 300, 800)                       # tunnel for the backbone and head pipe
    return s


def front_fender():
    f = Plane.XY * Pos(302, 0) * Rectangle(4, 80)
    s = revolve(f, Axis.Y, 120)
    return Pos(FA[0], 0, FA[1]) * Rot(0, 30, 0) * Rot(0, 180, 0) * s      # covers 30..150 deg


# ------------------------------------------------------------------ front end
def fork():
    s = between(p3(ax(-110)), p3(ax(90)), 12)                 # steering stem through the head pipe
    c = ax(100)
    crown = Pos(c[0], 0, c[1]) * Rot(0, -27, 0) * Box(50, 148, 20)
    s += crown
    for y in (62, -62):
        a, b = ax(100), ax(440)
        s += _leg(a, b, y)
    return s


def _leg(a, b, y):
    L = hypot(b[0] - a[0], b[1] - a[1])
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return Pos(m[0], y, m[1]) * Rot(0, -27, 0) * Box(40, 24, L)


ARM_P = (1105.0, 301.0)


def arm():
    """Right arm (y < 0) at the origin pose; the left one is its own part, built the same at +Y."""
    return bar(ARM_P, FA, 24, 24, -70, -58) + ycyl(FA[0], FA[1], 13, -70, -58) + ycyl(ARM_P[0], ARM_P[1], 13, -70, -58)


def arm_l():
    return bar(ARM_P, FA, 24, 24, 58, 70) + ycyl(FA[0], FA[1], 13, 58, 70) + ycyl(ARM_P[0], ARM_P[1], 13, 58, 70)


def front_cushion():
    """At the origin along +Z (length 200); placement tilts it parallel to the fork."""
    s = Pos(0, 0, 70) * Cylinder(11, 140)
    s += Pos(0, 0, 165) * Cylinder(8, 50)
    return s


# ------------------------------------------------------------------ handlebar
BAR = (860.0, 870.0)


def handlebar():
    return ycyl(BAR[0], BAR[1], 11, -315, 315)


def cowl():
    s = rbox(800, 960, -120, 120, 825, 915, 20)
    return s - ycyl(BAR[0], BAR[1], 12.5, -130, 130)


def headlight():
    s = rbox(960.5, 985, -75, 75, 835, 905, 8)
    return s + rbox(984, 990, -62, 62, 845, 895, 2)            # lens


def speedo():
    return Pos(850, 0, 924.5) * Cylinder(45, 18)


def grip(side):
    y0, y1 = (210, 320) if side > 0 else (-320, -210)
    s = ycyl(BAR[0], BAR[1], 16, y0, y1) - ycyl(BAR[0], BAR[1], 11.3, y0 - 1, y1 - 4 if side > 0 else y1 + 1)
    if side < 0:
        s = ycyl(BAR[0], BAR[1], 16, y0, y1) - ycyl(BAR[0], BAR[1], 11.3, y0 + 4, y1 + 1)
    return s


def grip_r():
    return grip(-1)


def grip_l():
    return grip(1)


def brake_lever():
    return box(886, 896, -300, -200, 860, 872) + box(872, 896, -205, -190, 858, 880)


def mirror():
    """At the origin: stem foot at z 0 on the bar top; head top at z 98 (-> 980 mm)."""
    s = Pos(0, 0, 38) * Cylinder(4, 76)
    s += Pos(-6, 0, 53) * Rot(0, 90, 0) * Cylinder(45, 10)
    return s


def winker():
    """At the origin: stalk along +Y from y 0, lens box at the end."""
    return ycyl(0, 0, 6, 0, 50) + rbox(-25, 25, 49.5, 95, -20, 20, 6)


def taillight():
    return rbox(-345, -300.5, -45, 45, 540, 600, 8)


def seat():
    return rbox(120, 640, -110, 110, 714, 780, 28)


def tank():
    s = rbox(335, 615, -65, 65, 565, 700, 10)
    s += Pos(560, 0, 704) * Cylinder(15, 9)
    return s


def filler_cap():
    return Pos(560, 0, 710.5) * Cylinder(20, 4)


def side_cover(side):
    y0, y1 = (80.5, 88) if side > 0 else (-88, -80.5)
    return rbox(440, 600, y0, y1, 490, 600, 3)


def side_cover_r():
    return side_cover(-1)


def side_cover_l():
    return side_cover(1)


# ------------------------------------------------------------------ exhaust, pedals, stands
def muffler():
    pts = [(712, -15, 224.5), (695, -40, 205), (640, -95, 200), (520, -105, 205), (360, -105, 215)]
    path = Spline(*pts, tangents=[(0, 0, -1), (-1, 0, 0.06)])
    prof = Plane(origin=path @ 0, z_dir=path % 0) * Circle(16)
    s = sweep(prof, path=path)
    s += between((361, -105, 215), (-180, -105, 215), 42)
    s += between((-179, -105, 215), (-215, -105, 215), 18)
    return s


def step_bar():
    return ycyl(430, 165, 11, -250, 250)


def gear_pedal():
    return box(360, 540, 66, 74, 185, 215) + ycyl(470, 200, 14, 66, 74)


def kick_arm():
    s = ycyl(500, 250, 10, -135, -71)
    s += bar((500, 250), (380, 205), 20, 20, -135, -127)
    s += ycyl(380, 205, 9, -165, -127)
    return s


def main_stand():
    s = ycyl(380, 160, 10, -95, 95)
    for y0, y1 in ((85, 95), (-95, -85)):
        s += bar((380, 160), (320, 8), 20, 16, y0, y1)
    s += ycyl(320, 8, 8, -95, 95)
    return s


def brake_pedal():
    return box(450, 530, -160, -150, 168, 186) + ycyl(500, 177, 9, -160, -131)


def side_stand():
    return bar((400, 185), (240, 165), 16, 16, 95, 105) + ycyl(400, 185, 10, 95, 110)


# ------------------------------------------------------------------ rear suspension and drive
def leg_band(y0, y1):
    return bar((PIVOT[0], PIVOT[1]), (RA[0] - 10, RA[1]), 0, 30, y0, y1)


def swing_arm():
    s = leg_band(*LEG_Y) + leg_band(-LEG_Y[1], -LEG_Y[0])
    s += ycyl(PIVOT[0], PIVOT[1], 16, -LEG_Y[1], LEG_Y[1])
    return s


def chain_case_full():
    outer = tangent_hull(RA, 92, ENG_SPROCKET, 44, 38.5, 52)
    inner = tangent_hull(RA, 89, ENG_SPROCKET, 41, 38.0, 49)
    return outer - inner


def _split_plane():
    """Half-space above the line through both sprocket centres."""
    dx, dz = ENG_SPROCKET[0] - RA[0], ENG_SPROCKET[1] - RA[1]
    a = degrees(atan2(dz, dx))
    return Pos(RA[0], 0, RA[1]) * Rot(0, -a, 0) * Pos(0, 0, 500) * Box(4000, 400, 1000)


def chain_case_upper():
    return chain_case_full() & _split_plane()


def chain_case_lower():
    return chain_case_full() - _split_plane()


def chain():
    return tangent_hull(RA, R_RSPROCKET + 9, ENG_SPROCKET, R_FSPROCKET + 9, *CHAIN_Y) - \
        tangent_hull(RA, R_RSPROCKET + 3, ENG_SPROCKET, R_FSPROCKET + 3, CHAIN_Y[0] - 1, CHAIN_Y[1] + 1)


def rear_cushion():
    """At the origin along +Z, 330 long: lower eye at z 0."""
    s = Pos(0, 0, 100) * Cylinder(20, 180)
    s += Pos(0, 0, 255) * Cylinder(11, 130)
    s += Pos(0, 0, 315) * Cylinder(20, 30)
    return s


# ------------------------------------------------------------------ engine
def crank_half(y0, y1):
    return rbox(400, 600, y0, y1, 180, 340, 10)


def crankcase_r():
    return crank_half(-38, -0.25)


def crankcase_l():
    return crank_half(0.25, 38)


def cylinder():
    s = xcyl(0, CYL_Z, 30, 600.5, 680)
    for k in range(6):
        x = 608 + k * 13
        s += xcyl(0, CYL_Z, 46, x, x + 5)
    return s


def head():
    return rbox(680.5, 735, -50, 50, 225, 325, 10)


def head_cover():
    return rbox(735.5, 760, -40, 40, 240, 310, 8)


def l_cover():
    return ycyl(545, 255, 62, 38.25, 60)


def r_cover():
    return ycyl(500, 255, 85, -70, -38.25)


def carb():
    return rbox(645, 690, -25, 25, 335, 385, 6)


PARTS = {
    "P001": (frame, None), "P002": (rear_fender, None), "P003": (leg_shield, None), "P004": (fork, None), "P005": (front_fender, None),
    "P006": (arm, None), "P007": (arm_l, None), "P008": (front_cushion, None), "P009": (handlebar, None), "P010": (cowl, None),
    "P011": (headlight, None), "P012": (speedo, None), "P013": (grip_r, None), "P014": (grip_l, None), "P015": (brake_lever, None),
    "P016": (mirror, None), "P017": (winker, None), "P018": (winker, None), "P019": (winker, None), "P020": (winker, None),
    "P021": (taillight, None), "P022": (seat, None), "P023": (tank, None), "P024": (filler_cap, None), "P025": (side_cover_r, None),
    "P026": (side_cover_l, None), "P027": (muffler, None), "P028": (step_bar, None), "P029": (gear_pedal, None), "P030": (kick_arm, None),
    "P031": (main_stand, None), "P032": (brake_pedal, None), "P033": (side_stand, None), "P034": (swing_arm, None),
    "P035": (chain_case_upper, None), "P036": (chain_case_lower, None), "P037": (rear_cushion, None), "P038": (chain, None),
    "P039": (tyre, None), "P040": (rim, None), "P041": (spokes, None), "P042": (hub, None), "P043": (sprocket, None),
    "P044": (brake_panel, None), "P045": (tyre, None), "P046": (rim, None), "P047": (spokes, None), "P048": (hub, None),
    "P049": (brake_panel, None), "P050": (crankcase_r, None), "P051": (crankcase_l, None), "P052": (cylinder, None),
    "P053": (head, None), "P054": (head_cover, None), "P055": (l_cover, None), "P056": (r_cover, None), "P057": (carb, None),
}
MULTI_SOLID = {"P041": (36, "36 separate spokes, sold as two half sets (S14 callouts 8/9)"),
               "P047": (36, "36 separate spokes (front wheel)")}
