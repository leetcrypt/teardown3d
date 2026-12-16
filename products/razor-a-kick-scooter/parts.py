"""Razor A kick scooter. X forward (rear axle at x=0), Y left, Z up, floor z=0.
Documented: deck 440 x 92 (S4), overall 607 x 288 x 823 (S4), wheel Ø98 (S10). Everything else is scaled from the photo
(S13) or estimated. The steering parts are built along a local axis (local Z = steering axis through the front axle)
and turned back by RAKE (scaled from the photo) with steer(); parts used more than once (wheels, bearings, spacers,
axle bolts, headset bearings/nuts, grips) are built at the origin and posed in placement.py.
Clearances between parts that touch are >= 0.05 mm so nothing overlaps."""
from math import radians, sin, cos, atan2, degrees
from build123d import *

RAKE = 10.0                              # steering axis leans back 10 deg (photo)
R_W, W_W = 49.0, 24.0                    # wheel Ø98 (S10), width estimated
FRONT_X = 607.0 - 2 * R_W                # 509: wheel ends at the 607 overall length (S4)
AX_Z = R_W
DROP_Y0, DROP_Y1 = 14.0, 18.0            # dropout / fork blade plates
PIV = (62.0, 64.0)                       # fender pivot (x, z)
S_BAR = (823.0 - 15.5 - AX_Z) / cos(radians(RAKE))   # handlebar axis on the steering axis: grip top at 823 (S4)
FOLD_PIV, FOLD_LOCK = (450.0, 88.0), (466.0, 112.0)


def cyl(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def ycyl(r, y0, y1, x=0, z=0):
    """Cylinder along Y from y0 to y1 through (x, z)."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def ring(ro, ri, z0, z1):
    return cyl(ro, z0, z1) - cyl(ri, z0 - 1, z1 + 1)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def xz_plate(pts, y0, y1):
    """Polygon in the XZ plane (x, z points) extruded from y0 to y1."""
    face = make_face(Polyline(*[(x, z) for x, z in pts], close=True))
    return Pos(0, y1, 0) * Rot(90, 0, 0) * extrude(face, y1 - y0)   # Plane XY rotated: local y -> world z


def steer(shape):
    return Pos(FRONT_X, 0, AX_Z) * Rot(0, -RAKE, 0) * shape


def hexprism(af, z0, z1):
    return Pos(0, 0, z0) * extrude(RegularPolygon(af / 3 ** .5, 6), z1 - z0)


# ---------------------------------------------------------------- deck and rear brake
def deck():
    s = box(70, 425, -46, 46, 66, 70)                                    # top plate
    for sy in (-1, 1):
        s += box(70, 425, min(sy * 42, sy * 46), max(sy * 42, sy * 46), 52, 66.5)   # side skirts
        y0, y1 = sorted((sy * DROP_Y0, sy * DROP_Y1))
        s += box(-15, 75, y0, y1, 34, 69)                                 # rear dropout plate
    s -= ycyl(4.05, -30, 30, 0, AX_Z)                                    # axle hole
    s -= ycyl(2.6, -30, 30, PIV[0], PIV[1])                              # fender pivot hole
    return s


def fender():
    """Pivoting hood brake (S11): arc over the rear wheel + two ears on the pivot bolt, between the dropouts."""
    a0, a1, r0, r1 = 12, 160, 55.5, 57.5
    outer = [(r1 * cos(radians(a)), AX_Z + r1 * sin(radians(a))) for a in range(a0, a1 + 1, 4)]
    inner = [(r0 * cos(radians(a)), AX_Z + r0 * sin(radians(a))) for a in range(a1, a0 - 1, -4)]
    s = xz_plate(outer + inner, -13.9, 13.9)
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 12.0, sy * 13.9))
        s += ycyl(7, y0, y1, PIV[0], PIV[1])
    s -= ycyl(2.6, -20, 20, PIV[0], PIV[1])
    return s


def fender_spring():
    try:
        h = Helix(pitch=2.6, height=18, radius=4.5)
        w = sweep(h.location_at(0) * Circle(0.5), h, is_frenet=True)
        return Pos(PIV[0], 9, PIV[1]) * Rot(90, 0, 0) * w
    except Exception:
        return ycyl(5, -9, 9, PIV[0], PIV[1]) - ycyl(4, -10, 10, PIV[0], PIV[1])


def fender_bolt():
    return ycyl(4.25, DROP_Y1 + 0.05, DROP_Y1 + 5, PIV[0], PIV[1]) + ycyl(2.5, -DROP_Y1 - 6, DROP_Y1 + 0.1, PIV[0], PIV[1])


def fender_nut():
    n = Pos(PIV[0], -DROP_Y1 - 0.05, PIV[1]) * Rot(90, 0, 0) * hexprism(8, 0, 5)
    return n - ycyl(2.55, -30, 0, PIV[0], PIV[1])


# ---------------------------------------------------------------- wheels (built at the origin, axis Y)
def wheel():
    pts = [(6.1, -5), (11, -5), (11, -12), (40, -12), (46, -10.5), (48.6, -6), (R_W, 0), (48.6, 6), (46, 10.5), (40, 12),
           (11, 12), (11, 5), (6.1, 5)]
    face = make_face(Polyline(*[(r, y) for r, y in pts], close=True))
    s = revolve(Plane.XY * face, Axis.Y)                                 # profile (r on X, axial on Y) around Y
    for k in range(5):                                                   # hub windows
        s -= Rot(0, k * 72, 0) * ycyl(4.5, -13, 13, 0, 21)
    return s


def bearing():
    return Rot(90, 0, 0) * ring(10.95, 4.0, -3.5, 3.5)


def spacer():
    return Rot(90, 0, 0) * ring(6.0, 4.0, -4.95, 4.95)


def axle_female():
    return ycyl(6.5, -DROP_Y1 - 4.05, -DROP_Y1 - 0.05) + ycyl(3.95, -DROP_Y1 - 0.1, 10) - ycyl(2.55, -10, 11)


def axle_male():
    return ycyl(6.5, DROP_Y1 + 0.05, DROP_Y1 + 4.05) + ycyl(2.5, -9.9, DROP_Y1 + 0.1)


# ---------------------------------------------------------------- fold mechanism (US 6,431,567)
def connector():
    s = box(400, 455, -24, 24, 70.05, 76)
    lug = [(420, 70.05), (472, 70.05), (478, 122), (455, 128), (420, 90)]
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 20.1, sy * 24))
        s += xz_plate(lug, y0, y1)
    for x, z in (FOLD_PIV, FOLD_LOCK):
        s -= ycyl(3.1, -30, 30, x, z)
    return s


def head_bracket():
    s = steer(ring(18, 15, 80, 150))
    leg = [(440, 80), (462, 80), (490, 128), (488, 188), (470, 188), (440, 100)]
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 16, sy * 20))
        s += xz_plate(leg, y0, y1)
    s -= steer(cyl(15, 79, 151))                                         # keep the bore clear of the legs
    for x, z in (FOLD_PIV, FOLD_LOCK):
        s -= ycyl(3.1, -30, 30, x, z)
    return s


def pin(x, z):
    return ycyl(3.0, -26, 24.15, x, z) + ycyl(5, 24.15, 26.5, x, z)


def pivot_pin():
    return pin(*FOLD_PIV)


def lock_pin():
    return pin(*FOLD_LOCK)


def release_lever():
    s = box(430, 468, -15, 15, 140, 145)
    s += box(455, 461.9, -6, 6, 116, 140.5)                              # hook down to the lock pin
    return s


def fold_spring():
    (x0, z0), (x1, z1) = FOLD_PIV, FOLD_LOCK
    L = ((x1 - x0) ** 2 + (z1 - z0) ** 2) ** .5
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    ang = degrees(atan2(ux, uz))                                         # tilt of the spring axis from +Z toward +X
    try:
        h = Helix(pitch=2.2, height=L - 14, radius=3.0)
        w = sweep(h.location_at(0) * Circle(0.6), h, is_frenet=True)
    except Exception:
        w = cyl(3.6, 0, L - 14) - cyl(2.4, -1, L - 13)
    return Pos(x0 + 7 * ux, 0, z0 + 7 * uz) * Rot(0, ang, 0) * w


# ---------------------------------------------------------------- steering (local: axis Z through the front axle)
def fork():
    s = None
    for sy in (-1, 1):
        y0, y1 = sorted((sy * DROP_Y0, sy * DROP_Y1))
        b = box(-10, 10, y0, y1, -15, 67) - ycyl(4.05, -30, 30, 0, 0)
        s = b if s is None else s + b
    s += box(-12, 12, -15.9, 15.9, 66, 79.9)                             # crown (inside the bracket legs)
    s += ring(11, 8, 79.5, 240)                                          # threaded steerer
    return steer(s)


def headset_bearing():
    return ring(14.95, 11.05, 0, 7)


def headset_nut():
    return hexprism(32, 0, 6) - cyl(11.05, -1, 7)


def steering_tube():
    return steer(ring(14, 12.5, 162.3, 470))


def collar_clamp():
    s = ring(17.5, 14.05, 165, 188)
    s += box(15, 25, -8, 8, 167, 186)
    s -= box(10, 26, -1, 1, 160, 195)                                    # split
    s -= Pos(21.5, 0, 176.5) * Rot(90, 0, 0) * Cylinder(3.1, 30)         # bolt hole
    return steer(s)


def collar_bolt():
    s = Pos(21.5, 8.05 + 3, 176.5) * Rot(90, 0, 0) * Cylinder(5, 6)
    s += Pos(21.5, 8.1 - 8.5, 176.5) * Rot(90, 0, 0) * Cylinder(3, 17)
    return steer(s)


def qr_clamp():
    s = ring(17.5, 14.05, 448, 470)
    s += box(-25, -15, -7, 7, 450, 468)                                  # lever lug
    s += box(-28, -24.5, -6, 6, 395, 468)                                # lever folded down the tube
    return steer(s)


def tbar():
    s = cyl(12.4, 300, S_BAR) - cyl(10.5, 299, S_BAR - 20)
    s += Pos(0, 0, S_BAR) * Rot(90, 0, 0) * Cylinder(11, 280)            # crossbar, y -140..140
    s += cyl(14, S_BAR - 30, S_BAR - 6)                                  # T-joint sleeve
    return steer(s)


def grip():
    return Rot(90, 0, 0) * ring(15.5, 11.05, -52, 52)


PARTS = {"P001": (deck, None), "P002": (fender, None), "P003": (fender_spring, None), "P004": (fender_bolt, None),
         "P005": (fender_nut, None), "P006": (wheel, None), "P007": (bearing, None), "P008": (spacer, None),
         "P009": (axle_female, None), "P010": (axle_male, None), "P011": (connector, None), "P012": (head_bracket, None),
         "P013": (pivot_pin, None), "P014": (lock_pin, None), "P015": (release_lever, None), "P016": (fold_spring, None),
         "P017": (fork, None), "P018": (headset_bearing, None), "P019": (headset_nut, None), "P020": (steering_tube, None),
         "P021": (collar_clamp, None), "P022": (collar_bolt, None), "P023": (qr_clamp, None), "P024": (tbar, None),
         "P025": (grip, None)}
