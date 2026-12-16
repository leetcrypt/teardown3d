"""Weber Original Kettle 22" (pre-2015 One-Touch layout, parts per US 741001). Z up, ground z=0, bowl axis = Z.
Front (bowl handle, front leg) faces -Y; the two wheel legs are at the back (azimuth 30 and 150 deg).
Documented: 39.5 x 22.5 x 25 in overall (S5), cooking grate 21.5 x 2 in, charcoal grate 17 x 0.4 in, ash catcher 13.4 x 2.5 in,
wheel 6 x 1.5 in, triangle 22.5 x 17.8 x 1 in, leg tube 1 x 19.5 in, handle 5.8 x 1.2 x 1.5 in. The rest is scaled or estimated.
Parts that repeat around the bowl are built at azimuth 270 (front) and placed by rotating about Z."""
from math import atan2, cos, degrees, radians, sin, sqrt
from build123d import *

RIM = 720.0                                  # bowl rim height
BA, BC, T = 286.0, 275.0, 1.5                # bowl outer half-ellipse (radius, depth), wall
LA, LC = 287.0, 238.0                        # lid outer half-ellipse
LEG_TOP, LEG_R0, LEG_R1, LEG_Z1 = 485.0, 175.0, 330.0, 15.0
ALPHA = degrees(atan2(LEG_R1 - LEG_R0, LEG_TOP - LEG_Z1))      # leg tilt from vertical, ~18.25 deg
LEG_L = sqrt((LEG_R1 - LEG_R0) ** 2 + (LEG_TOP - LEG_Z1) ** 2)  # 494.9 = 19.5 in
WHEEL_LEG_L = 446.0
TRI_Z = 100.5


def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def ring(ro, ri, z0, z1): return cyl(ro, z0, z1) - cyl(ri, z0 - 1, z1 + 1)


def half_ellipse(a, c, z0, up, n=16):
    """(r, z) points of a quarter ellipse from the axis to the rim; up=True for a dome, False for a bowl."""
    s = 1 if up else -1
    return [(a * sin(radians(90 * k / n)), z0 + s * c * cos(radians(90 * k / n))) for k in range(n + 1)]


def shell(a, c, z0, up, t):
    """Thin revolved half-ellipsoid shell, open at z0."""
    out, inn = half_ellipse(a, c, z0, up), half_ellipse(a - t, c - t, z0, up)
    v = 1 if up else -1                                          # rim tangent direction away from the pole
    edges = [Spline(*[(x, 0, z) for x, z in out], tangents=((1, 0, 0), (0, 0, -v))), Line((a, 0, z0), (a - t, 0, z0)),
             Spline(*[(x, 0, z) for x, z in reversed(inn)], tangents=((0, 0, v), (-1, 0, 0))), Line((0, 0, inn[0][1]), (0, 0, out[0][1]))]
    return revolve(make_face(Wire(edges)), Axis.Z)


def solid_dome(a, c, z0, up):
    pts = half_ellipse(a, c, z0, up)
    v = 1 if up else -1
    edges = [Spline(*[(x, 0, z) for x, z in pts], tangents=((1, 0, 0), (0, 0, -v))), Line((a, 0, z0), (0, 0, z0)), Line((0, 0, z0), (0, 0, pts[0][1]))]
    return revolve(make_face(Wire(edges)), Axis.Z)


def on_leg(s, local):
    """Place a leg-local solid (axis -Z, leg top at origin) on the front leg, s mm down the axis."""
    return Pos(0, -LEG_R0, LEG_TOP) * Rot(-ALPHA, 0, 0) * Pos(0, 0, -s) * local


def tube(ro, ri, s0, s1):
    t = Pos(0, 0, -(s0 + s1) / 2) * Cylinder(ro, s1 - s0)
    return t - Pos(0, 0, -(s0 + s1) / 2) * Cylinder(ri, s1 - s0 + 2) if ri else t


# ---------------------------------------------------------------- lid side
DAMP_R = 150.0
DZ = RIM + LC * sqrt(1 - (DAMP_R / LA) ** 2)
NRM = (DAMP_R / LA ** 2, (DZ - RIM) / LC ** 2)
TH = degrees(atan2(*NRM))
NU = (NRM[0] / sqrt(NRM[0] ** 2 + NRM[1] ** 2), NRM[1] / sqrt(NRM[0] ** 2 + NRM[1] ** 2))


def at_damper(off, s):
    return Pos(0, DAMP_R + NU[0] * off, DZ + NU[1] * off) * Rot(-TH, 0, 0) * s


def lid():
    s = shell(LA, LC, RIM + .5, True, T)
    for k in range(3):
        s -= at_damper(0, Rot(0, 0, 120 * k + 40) * Pos(22, 0, 0) * Cylinder(8, 30))
    return s


def damper():
    d = Cylinder(42, 1.5)
    for k in range(3):
        d -= Rot(0, 0, 120 * k) * Pos(22, 0, 0) * Cylinder(9, 4)
    d += Pos(40, 0, 1.5) * Box(14, 8, 3)                       # thumb tab
    return at_damper(2.3, d)


def handle():                                                    # local: 147 x 30 x 38, centred
    g = Box(147, 30, 38)
    g = fillet(g.edges().filter_by(Axis.X), 9)
    for k in range(-3, 4):
        g -= Pos(14 * k, 0, -19) * Rot(90, 0, 0) * Cylinder(4, 40)  # finger scallops underneath
    return g


def lid_bracket():
    s = box(-73.5, 73.5, -15, 15, 960, 962.5)
    for x in (-60, 50):
        s += box(x, x + 10, -10, 10, 956, 960.5)
    return s


# ---------------------------------------------------------------- bowl side
def bowl():
    s = shell(BA, BC, RIM, False, T)
    inner = solid_dome(BA - T, BC - T, RIM, False)
    for k in range(3):                                            # vents + centre hole
        s -= Rot(0, 0, 60 + 120 * k) * cyl(18, 430, 475, 75)
    s -= cyl(5, 430, 460)
    for k in range(3):                                            # grate supports
        s += Rot(0, 0, 45 + 120 * k) * box(262, 277, -8, 8, 652, 659)
        s += Rot(0, 0, 105 + 120 * k) * box(203, 216, -8, 8, 538, 545)
    sock = on_leg(0, tube(16, 0, -35, 60)) - on_leg(0, tube(13.2, 0, -2, 61))
    sock -= inner
    for k in range(3):
        s += Rot(0, 0, 120 * k) * sock
    return s


def bowl_bracket():
    s = box(-73.5, 73.5, -317.5, -315, 676, 704)
    for x in (-60, 50):
        s += box(x, x + 10, -315.5, -283.5, 682, 698)
    return s


def cooking_grate():
    z = 663
    g = Pos(0, 0, z) * Torus(270, 3)
    for y in (-90, 90):
        g += Pos(0, y, z) * Rot(0, 90, 0) * Cylinder(3, 2 * sqrt(270 ** 2 - y ** 2))
    for k in range(-20, 21):
        x = 13 * k
        g += Pos(x, 0, z + 4) * Rot(90, 0, 0) * Cylinder(2, 2 * sqrt(270 ** 2 - x ** 2))
    for sx in (-1, 1):                                            # lift handles
        for y in (-40, 40):
            g += cyl(2.5, z, 708, 268 * sx, y)
        g += Pos(268 * sx, 0, 708) * Rot(90, 0, 0) * Cylinder(2.5, 80)
        g += Pos(268 * sx, 40, 708) * Sphere(2.5) + Pos(268 * sx, -40, 708) * Sphere(2.5)
    return g


def charcoal_grate():
    z = 549
    g = Pos(0, 0, z) * Torus(213, 3)
    for y in (-80, 80):
        g += Pos(0, y, z) * Rot(0, 90, 0) * Cylinder(3, 2 * sqrt(213 ** 2 - y ** 2))
    for k in range(-9, 10):
        x = 22 * k
        g += Pos(x, 0, z + 4.5) * Rot(90, 0, 0) * Cylinder(2.5, 2 * sqrt(213 ** 2 - x ** 2))
    return g


def blades():
    s = cyl(12, 450, 478) + cyl(3, 442, 451)
    for k in range(3):
        s += Rot(0, 0, 120 * k) * box(11, 104, -1.25, 1.25, 468, 480)
    return s


def control_rod():
    s = cyl(20, 440, 444) - cyl(3.3, 439, 445)
    arm = Pos((210 - 8) / 2, 0, 438) * Rot(0, 90, 0) * Cylinder(3, 218)
    loop = Pos(224, 0, 438) * Rot(90, 0, 0) * Torus(14, 3)
    s += Rot(0, 0, 240) * (arm + loop - cyl(3.3, 439, 445))
    return s


def ash_catcher():
    pts = [(0, 266), (110, 266), (158, 328), (170, 328), (170, 330), (156.5, 330), (109, 267.5), (0, 267.5)]
    return revolve(make_face(Polyline(*[(x, 0, z) for x, z in pts], close=True).edges()), Axis.Z)


def ash_clip():                                                   # at azimuth 270
    return box(-5, 5, -208, -158, 330.3, 332.3) + box(-5, 5, -208, -204, 332.3, 340)


# ---------------------------------------------------------------- legs and wheels
def front_leg(): return on_leg(0, tube(12.7, 0, 0, LEG_L))
def wheel_leg(): return on_leg(0, tube(12.7, 0, 0, WHEEL_LEG_L))
def leg_cap(): return on_leg(0, tube(15, 12.9, 482, 495.5) + tube(15, 0, 495.5, 500))


def triangle():
    r = LEG_R0 + (LEG_TOP - TRI_Z) / cos(radians(ALPHA)) * sin(radians(ALPHA))
    v = [(r * cos(radians(a)), r * sin(radians(a))) for a in (270, 30, 150)]
    s = None
    for (x, y) in v:
        lp = Pos(x, y, TRI_Z) * (Cylinder(22, 25) - Cylinder(19, 27))
        s = lp if s is None else s + lp
    for i in range(3):
        (x0, y0), (x1, y1) = v[i], v[(i + 1) % 3]
        L = sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2) - 41
        a = degrees(atan2(y1 - y0, x1 - x0))
        s += Pos((x0 + x1) / 2, (y0 + y1) / 2, TRI_Z) * Rot(0, 0, a) * Rot(0, 90, 0) * Cylinder(3.5, L)
    s += Pos(0, 0, TRI_Z) * Torus(40, 3)
    for i in range(3):                                            # struts from the side midpoints to the centre ring
        (x0, y0), (x1, y1) = v[i], v[(i + 1) % 3]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        d = sqrt(mx * mx + my * my)
        a = degrees(atan2(my, mx))
        s += Rot(0, 0, a) * Pos((d + 40) / 2, 0, TRI_Z) * Rot(0, 90, 0) * Cylinder(3, d - 40)
    return s


def wheel():                                                      # local: axis X, centred
    w = Rot(0, 90, 0) * Cylinder(76, 38)
    w -= Rot(0, 90, 0) * (Pos(0, 0, 19) * Cylinder(55, 10) + Pos(0, 0, -19) * Cylinder(55, 10))   # recessed hub faces
    w += Rot(0, 90, 0) * Cylinder(14, 30)
    for k in range(6):
        w += Rot(30 + 60 * k, 0, 0) * Pos(0, 0, 34) * Box(26, 5, 42)                             # spokes
    w -= Rot(0, 90, 0) * Cylinder(5, 50)
    for k in range(36):                                                                         # tread
        w -= Rot(10 * k, 0, 0) * Pos(0, 0, 76) * Box(30, 3, 4)
    return w


def hub_cap():                                                    # local: disc on +X side of origin
    return Pos(3, 0, 0) * Rot(0, 90, 0) * (Cylinder(16, 6) - Pos(0, 0, 3) * Cylinder(10, 2))


def axle(): return Rot(0, 90, 0) * Cylinder(4.5, 40.5)


PARTS = {"P002": (damper, None), "P005": (lid, None), "P006": (cooking_grate, None), "P007": (charcoal_grate, None),
         "P008": (blades, None), "P012": (bowl, None), "P013": (handle, None), "P014": (bowl_bracket, None),
         "P015": (control_rod, None), "P016": (ash_catcher, None), "P017": (ash_clip, None), "P018": (wheel_leg, None),
         "P019": (front_leg, None), "P020": (leg_cap, None), "P023": (lid_bracket, None), "P024": (wheel, None),
         "P025": (hub_cap, None), "P026": (triangle, None), "P030": (axle, None)}
