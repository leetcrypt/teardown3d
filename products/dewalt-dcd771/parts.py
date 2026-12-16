"""DEWALT DCD771 20V MAX compact drill/driver (Type 1), modelled in ONE global frame.

Frame: X along the spindle (housing rear X=0, chuck nose X=219), Z up (spindle axis Z=0), Y across the tool,
+Y = the side seen in the photo (S7), split plane of the clamshell = Y 0.
Scale: photo S7 scaled so rear-to-chuck-nose = 219 mm (S5: 8 5/8 in). S5 also gives width 2 1/8 in (54 mm) and
height 7 9/16 in (192 mm); the model gives 219 x 54 x 192.5 without the battery.
Part breakdown = the DEWALT exploded view S1 + parts list S2/S3. Everything inside the housing is ESTIMATED:
the manual does not dimension internals; motor/gearbox/battery layouts are typical for this class of tool.
"""
from math import cos, sin, radians, sqrt
from build123d import *

# ---------------------------------------------------------------- helpers

def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def xcyl(r, x0, x1, y=0, z=0):
    """Cylinder whose axis runs along X."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def xring(ro, ri, x0, x1):
    return xcyl(ro, x0, x1) - xcyl(ri, x0 - 1, x1 + 1)


def ycyl(r, y0, y1, x=0, z=0):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)


def eloft(x0, x1, a0, b0, a1, b1):
    """Elliptic section lofted along X: semi-axes a (along Y) and b (along Z)."""
    return loft([Plane.YZ.offset(x0) * Ellipse(a0, b0), Plane.YZ.offset(x1) * Ellipse(a1, b1)])


def dome(cx, rx, ry, rz):
    """Rear half of an ellipsoid centred at X=cx (the part with X <= cx)."""
    e = Pos(cx, 0, 0) * scale(Sphere(1), by=(rx, ry, rz))
    return e & box(cx - rx - 1, cx, -ry - 1, ry + 1, -rz - 1, rz + 1)


def gear_x(r_tip, n, x0, x1, bore=0.0, depth=1.2):
    """Spur-gear approximation along X: root cylinder + n rectangular teeth."""
    rr = r_tip - depth
    g = xcyl(rr, x0, x1)
    w = 2 * 3.1416 * rr / n * 0.5
    for k in range(n):
        g += Rot(360 * k / n, 0, 0) * box(x0, x1, -w / 2, w / 2, rr - 0.2, r_tip)
    if bore:
        g -= xcyl(bore, x0 - 1, x1 + 1)
    return g


def try_fillet(s, edges, radii):
    for r in radii:
        try:
            out = fillet(edges, r)
            if out.is_valid:
                return out
        except Exception:
            pass
    return s


# ---------------------------------------------------------------- housing (callout 1, both halves + black overmould)
# Outer: rear ellipsoid dome (X 0-14) + elliptic loft (X 14-130) + handle (side profile, 40 wide) + foot (64 wide).
RY0, RZ0, RY1, RZ1, XF = 27.0, 33.0, 25.5, 28.0, 130.0
W = 2.5
HANDLE = [(44, -20), (130, -20), (130, -38), (100, -38), (100, -62), (95, -84), (94, -106), (99, -118),
          (47, -118), (51, -106), (52, -84), (52, -61), (48, -33)]


def handle(width, pts):
    f = Plane.XZ * Polygon(*pts, align=None)
    return extrude(f, amount=width / 2, both=True)


def head(w=0.0, x_end=XF):
    """Head body as ONE smooth loft: rounded rear (ellipsoid-like, X 0-14) then a straight taper to the front.
    (A scaled-sphere dome unioned to a loft gave an invalid solid, and a smooth multi-section loft oscillates
    wildly, so this is a RULED loft through 10 dome sections.)"""
    secs, rx = [], 14 - w
    for u in (0.02, 0.06, 0.12, 0.2, 0.3, 0.42, 0.55, 0.7, 0.85, 1.0):          # fraction of the dome depth
        x = 14 - rx * (1 - u)
        f = sqrt(max(0.04, 1 - (1 - u) ** 2))
        secs.append((x, (RY0 - w) * f, (RZ0 - w) * f))
    for x in (x_end,):
        t = (x - 14) / (XF - 14)
        secs.append((x, RY0 - w + (RY1 - RY0) * t, RZ0 - w + (RZ1 - RZ0) * t))
    return loft([Plane.YZ.offset(x) * Ellipse(a, b) for x, a, b in secs], ruled=True)


def _shell():
    outer = head()
    h = handle(40, HANDLE)
    h = try_fillet(h, h.faces().filter_by(Axis.Y).edges(), (6, 4, 3))
    foot = box(41, 107.5, -32, 32, -157.5, -117)
    foot = try_fillet(foot, foot.edges().filter_by(Axis.Z), (8, 6))
    outer = outer + h + foot
    inner = head(W, XF + 1)
    hf = offset(Plane.XZ * Polygon(*HANDLE, align=None), amount=-W)
    inner += extrude(hf, amount=20 - W, both=True)
    inner += box(41 + W, 107.5 - W, -32 + W, 32 - W, -157.5 + W, -117 - W) + box(56, 90, -17, 17, -122, -110)
    s = outer - inner
    s -= box(95, 124, -12, 12, -62, -38)                       # trigger opening
    s -= box(91.5, 104.5, -30, 30, -35.5, -28.5)               # forward/reverse button bore
    s -= box(62, 96, -4, 4, 18, 40)                            # speed-selector slot on top
    for z in (-9, -4, 1, 6):                                   # side vents behind the logo panel
        s -= box(28, 36, -40, 40, z, z + 2.5)
    for x, z in SCREWS:                                        # screw holes, photo side only
        s -= ycyl(1.7, 0, 40, x, z)
    s -= ycyl(1.7, -40, 0, 68, -140)                           # belt-hook screw hole, far side
    return s


# screw positions (X, Z): (41.6,-25) and (81,-25) are the two holes visible in the photo, the rest estimated
SCREWS = [(41.6, -25), (81, -25), (8, -20), (60, -100), (86, -108), (50, -140), (100, -140)]
BLACK = box(-5, 33, -60, 60, -200, 60) + box(-5, 85, -60, 60, -200, -28) + box(-5, 240, -60, 60, -200, -62)
_cache = {}


def shell():
    if "s" not in _cache:
        _cache["s"] = _shell()
    return _cache["s"]


def side(sign):
    return box(-10, 240, 0, 60, -220, 60) if sign > 0 else box(-10, 240, -60, 0, -220, 60)


def half_yellow(sign):
    return shell() & side(sign) - BLACK


def half_black(sign):
    return shell() & side(sign) & BLACK


def label(sign):
    """DEWALT logo panel: a 0.4 mm skin on the head side (photo: X 37-90, Z -18..+10)."""
    skin = head(-0.4) - head()
    return skin & side(sign) & box(37, 90, -60, 60, -18, 10.5)


# ---------------------------------------------------------------- small parts

def roll_pin():
    """Slotted spring pin; its position is not shown in S1, placed in the handle top (estimated)."""
    return ycyl(1.5, -10, 10, 56, -46) - ycyl(0.9, -11, 11, 56, -46) - box(55.8, 56.2, -11, 11, -48, -45.5)


def fr_button():
    b = box(92, 104, -24, 24, -35, -29)
    return try_fillet(b, b.edges().filter_by(Axis.Y), (1.5, 1))


def wire(p0, p1, r=1.2):
    d = Vector(*p1) - Vector(*p0)
    return Solid.make_cylinder(r, d.length, Plane(origin=p0, z_dir=d))


def switch():
    trig = box(101, 122, -9, 9, -61, -39)
    trig = try_fillet(trig, trig.edges().filter_by(Axis.Y).group_by(Axis.X)[-1], (4, 3))
    s = trig + box(88, 101, -3, 3, -52, -46) + box(62, 90, -13, 13, -78, -40)
    s += box(70, 78, -6, 6, -140, -78) + box(55, 100, -18, 18, -154, -140)
    for y in (-3.5, 3.5):                                      # motor leads, routed through the head cavity
        s += wire((64, y, -40), (52, y, -28)) + wire((52, y, -28), (17, y, -19.5)) + Pos(52, y, -28) * Sphere(1.2)
    return s


def shifter():
    knob = box(72, 86, -3, 3, 24.5, 35)
    knob = try_fillet(knob, knob.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], (2, 1))
    return box(58, 95, -7, 7, 23, 24.5) + knob


def detent():
    return Pos(136, 0, 20.5) * Cylinder(1.8, 6) + Pos(136, 0, 23.5) * Sphere(0.8)


def collar():
    c = xring(27, 24.5, 130.5, 158) + xring(27, 13, 158, 161.5)
    for k in range(16):                                        # grip notches
        c -= Rot(360 * k / 16, 0, 0) * box(134, 156, -2, 2, 26, 28)
    return c


def chuck():
    c = xcyl(21, 161.5, 205) + loft([Plane.YZ.offset(205) * Circle(16), Plane.YZ.offset(219) * Circle(10.5)])
    for k in range(8):                                         # sleeve grip grooves
        c -= Rot(360 * k / 8 + 22.5, 0, 0) * box(168, 200, -2, 2, 19.8, 22)
    c -= xcyl(5.3, 160, 186) + xcyl(6.6, 186, 220)
    return c


def chuck_screw():
    s = xcyl(2.4, 168, 181) + xcyl(4.5, 181, 184.5)
    for a in (0, 60, 120):
        s -= Rot(a, 0, 0) * box(183, 185, -0.6, 0.6, -2, 2)
    return s


def torx_screw():
    """Pan-head Torx screw, local Z = screw axis, head on top (Z 0..2.2), shank Z -10..0."""
    s = Pos(0, 0, 1.1) * Cylinder(2.8, 2.2) + Pos(0, 0, -5) * Cylinder(1.5, 10)
    for a in (0, 60, 120):
        s -= Rot(0, 0, a) * Pos(0, 0, 2) * Box(2.6, 0.7, 1)
    return s


def belt_hook():
    h = box(58, 78, -34.5, -32, -152, -130) + box(58, 78, -40, -32, -152, -147) + box(60, 76, -40, -37.5, -152, -75)
    h = try_fillet(h, h.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], (6, 3))
    h += ycyl(2.8, -36.5, -34.5, 68, -140) + ycyl(1.5, -34.5, -24, 68, -140)
    return h


# ---------------------------------------------------------------- motor assembly (callout 5, N279939)

def motor_can():
    c = xcyl(18, 19, 72) - xcyl(17, 18, 70) - xcyl(5, 69, 73)
    for z in (-1, 1):
        c -= box(36, 50, -4, 4, 15 * z - 4, 15 * z + 4) & (xcyl(19, 30, 60) - xcyl(16.5, 29, 61))
    return c


def magnet():
    """Arc-segment field magnet on the +Z side (the second one is rotated 180 deg about X)."""
    return (xcyl(16.95, 26, 62) - xcyl(13.6, 25, 63)) & box(25, 63, -14.7, 14.7, 0, 20)


def armature():
    a = xcyl(2.5, 6, 74) + xcyl(12.5, 26, 62)
    for k in range(5):
        a -= Rot(72 * k, 0, 0) * box(25, 63, -1.5, 1.5, 6.5, 13)
    a += xring(11.5, 4, 22.5, 26) + xring(11.5, 4, 62, 65.5)       # winding end turns
    c = xcyl(6, 13, 22)
    for k in range(12):
        c -= Rot(30 * k, 0, 0) * box(13.5, 21, -0.3, 0.3, 5.4, 6.5)
    return a + c


def end_cap():
    e = xring(17.5, 7, 12, 19)
    e += box(14, 18, 6.2, 9, -2, 2) + box(14, 18, -9, -6.2, -2, 2)          # carbon brushes
    for s in (-1, 1):
        e += box(9, 12, 8 * s - 1.5, 8 * s + 1.5, -1, 1)                    # motor terminals
    return e


def pinion():
    return gear_x(4.6, 10, 74, 84)


def mount_plate():
    p = xring(21.5, 5, 72.5, 75.5)
    for z in (-1, 1):
        p -= xcyl(1.6, 70, 78, 0, 16 * z)
    return p


# ---------------------------------------------------------------- transmission (callout 6, N279940)

def gear_case():
    g = xcyl(22, 76, 128) - xcyl(19.5, 75, 100.5)
    for k in range(30):                                        # internal ring-gear teeth
        g -= Rot(12 * k, 0, 0) * box(79, 97, -0.8, 0.8, 19, 20.5)
    for k in range(24):                                        # clutch face teeth
        g -= Rot(15 * k, 0, 0) * box(118, 129, -1.25, 1.25, 20.8, 23)
    g += xcyl(12, 128, 160)
    return g - xcyl(5.5, 99, 161)


def planet():
    """Local frame: axis along X, centred at the origin."""
    return gear_x(7.2, 12, -3, 3, bore=1.6)


PLANET_R = 12.0


def carrier(x_disc0, x_pin0, angles, sun=False, hub=False):
    c = xcyl(17, x_disc0, x_disc0 + 3)
    for a in angles:
        c += xcyl(1.5, x_pin0, x_disc0 + 0.01, PLANET_R * cos(radians(a)), PLANET_R * sin(radians(a)))
    if sun:
        c += gear_x(4.6, 10, x_disc0 + 3, x_disc0 + 10)
    if hub:
        c += xcyl(5, x_disc0 + 3, x_disc0 + 3.8)
    return c


def spindle():
    s = xcyl(5, 101, 176) - xcyl(2.6, 165, 177)
    return s


def clutch_spring():
    path = Helix(pitch=3.8, height=19, radius=15)
    prof = Plane(origin=path @ 0, z_dir=path % 0) * Circle(0.9)
    sp = sweep(prof, path=path, is_frenet=True)
    return Pos(131.5, 0, 0) * Rot(0, 90, 0) * sp


# ---------------------------------------------------------------- battery (callout 866)

def batt_base():
    b = box(42, 150, -37, 37, -185, -159.5)
    b = try_fillet(b, b.edges().filter_by(Axis.Z), (6, 4))
    return b - box(44.5, 147.5, -34.5, 34.5, -182.5, -159)


def batt_top():
    h = box(108, 150, -37, 37, -159.5, -121)
    h = try_fillet(h, h.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], (8, 5))
    h -= box(110.5, 147.5, -34.5, 34.5, -160, -123.5)
    return h + box(42, 108, -35, 35, -159.5, -158)


def cell():
    """18650 cell, local frame: axis along Y, centred at the origin."""
    return Rot(90, 0, 0) * Cylinder(9.15, 65) + Pos(0, 32.5, 0) * Rot(90, 0, 0) * Cylinder(3.5, 1.0)


PARTS = {
    "P001": (lambda: half_yellow(+1), None), "P002": (lambda: half_yellow(-1), None),
    "P018": (lambda: half_black(+1), None), "P019": (lambda: half_black(-1), None),
    "P003": (roll_pin, None), "P004": (fr_button, None), "P005": (switch, None),
    "P020": (motor_can, None), "P021": (magnet, None), "P022": (armature, None), "P023": (end_cap, None),
    "P024": (pinion, None), "P025": (mount_plate, None),
    "P026": (gear_case, None), "P027": (planet, None),
    "P028": (lambda: carrier(86, 79.5, (0, 120, 240), sun=True), None),
    "P029": (lambda: carrier(96.5, 90, (60, 180, 300), hub=True), None),
    "P030": (spindle, None), "P031": (clutch_spring, None),
    "P008": (shifter, None), "P009": (detent, None), "P010": (collar, None), "P011": (chuck, None),
    "P012": (chuck_screw, None), "P013": (torx_screw, None),
    "P014": (lambda: label(+1), None), "P015": (lambda: label(-1), None), "P016": (belt_hook, None),
    "P032": (batt_top, None), "P033": (batt_base, None), "P034": (cell, None),
}
