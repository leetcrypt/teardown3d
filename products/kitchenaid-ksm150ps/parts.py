"""KitchenAid Artisan KSM150PS tilt-head stand mixer (parts per Repair Parts List 8212010). Z up, counter at z=0, mm.
Bowl axis = Z through the origin. Front (attachment hub, bowl handle) faces -Y; the badge / speed-lever side is +X.
Documented: overall 353 H x 221 W x 358 D mm (spec sheet S9); 1/16 in beater-to-bowl clearance (service manual S10 p28).
Everything else is scaled from the photo against those overall sizes, or estimated (internals are hidden in the photo).
The head is a "loaf" along Y (circular cylinder + spherical front dome, exact quadrics so the booleans stay robust), split by z into the lower gear case,
the trim band and the motor housing. Parts that repeat (feet, brushes) are built at a local origin and placed."""
from math import cos, radians, sin, sqrt
from build123d import *

# ---------------------------------------------------------------- head envelope
ZC, RH = 269.0, 84.0                         # loaf axis height and radius (top at 353 = documented height)
YF, YR = -16.0, 215.0                        # front dome centre (y), rear face of housing / gear case
ZB, ZS = 232.0, 272.0                        # gear-case bottom, housing / gear-case split
T = 3.0                                      # die-cast wall
NZ, NR, NRI, NY0, NY1 = 305.0, 27.0, 23.0, -118.0, -70.0   # attachment-hub nose: axis z, radii, y span (bottom kept 6 mm above the housing split: a sliver there breaks meshing)
ARM_Z = 305.0                                # motor axis height (motor axis runs along Y)


def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def ycyl(r, y0, y1, x=0, z=0): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)
def xcyl(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def ring(ro, ri, z0, z1, x=0, y=0): return cyl(ro, z0, z1, x, y) - cyl(ri, z0 - 1, z1 + 1, x, y)


def loaf(dx=0.0):
    """Head envelope grown by dx in every direction (an exact offset). One revolve: fusing a sphere onto a
    cylinder of the same radius (tangent seam) silently drops the sphere in OCC."""
    r, y1, s = RH + dx, YR + 40, sqrt(0.5)
    e = [ThreePointArc((0, YF - r, ZC), (r * s, YF - r * s, ZC), (r, YF, ZC)), Line((r, YF, ZC), (r, y1, ZC)),
         Line((r, y1, ZC), (0, y1, ZC)), Line((0, y1, ZC), (0, YF - r, ZC))]
    return revolve(make_face(Wire(e)), Axis((0, 0, ZC), (0, 1, 0)))


def clip(s, z0, z1, y1):
    return s & box(-200, 200, -300, y1, z0, z1)


def wire(pts, r):
    """Round wire through 3-D points (cylinders + spheres at the joints)."""
    s = None
    for p, q in zip(pts, pts[1:]):
        d = Vector(*q) - Vector(*p)
        c = Solid.make_cylinder(r, d.length, Plane(origin=p, z_dir=d))
        s = c if s is None else s + c
    for p in pts[1:-1]:
        s += Pos(*p) * Sphere(r)
    return s


def revolve_rz(pts):
    return revolve(make_face(Polyline(*[(r, 0, z) for r, z in pts], close=True).edges()), Axis.Z)


def try_fillet(s, edges, rs):
    for r in rs:
        try:
            out = fillet(edges, r)
            if out.is_valid:
                return out
        except Exception:
            pass
    return s


# ---------------------------------------------------------------- head shells
def nose_cut(): return ycyl(NR + 0.5, -140, -60, z=NZ)


def motor_housing():
    s = clip(loaf(), ZS, 400, YR) - clip(loaf(-T), ZS - 1, 400, YR + 1)
    nose = ycyl(NR, NY0, NY1, z=NZ) - ycyl(NRI, NY0 - 1, NY1 + 10, z=NZ) - loaf(-T)
    s += nose
    s -= xcyl(3.2, 18, 32, y=-108, z=NZ)                                  # thumb-screw hole
    s -= Pos(0, 40, ZC + RH) * Box(70, 4, 6)                              # top vent slot (as in the photo)
    return s


def lower_gear_case():
    s = clip(loaf(), ZB, ZS, YR) - clip(loaf(-T), ZB + 4, ZS + 1, YR + 1)
    return s - cyl(6.5, ZB - 1, ZB + 5)


def trim_band():
    s = clip(loaf(2.5), 262, 284, YR) - clip(loaf(0.2), 261, 285, YR + 1)
    return s - nose_cut()


def end_cover():
    h = 15.0
    rc = (RH ** 2 + h ** 2) / (2 * h)                                     # spherical cap, 15 mm deep over the head section
    c = Pos(0, YR + h - rc, ZC)
    out = c * Sphere(rc) & ycyl(RH, YR + 0.3, YR + h + 1, z=ZC) & box(-200, 200, YR, 300, ZB, 400)
    inn = c * Sphere(rc - 2.5) & box(-200, 200, YR - 1, 300, ZB - 1, 400)
    return out - inn


def hub_cap():
    s = ycyl(26, NY0 - 10, NY0, z=NZ)
    s = try_fillet(s, s.edges().sort_by(Axis.Y)[0:1], [4, 2])
    s += Pos(0, NY0 - 11, NZ) * Box(34, 3, 7)                             # grip bar across the cap
    return s


def thumb_screw():
    return xcyl(3, 20, 27.6, y=-108, z=NZ) + xcyl(9, 27.6, 40.5, y=-108, z=NZ) + xcyl(5, 40.5, 44, y=-108, z=NZ)


def speed_lever():
    return xcyl(3, 87, 112, y=150, z=273) + Pos(119, 150, 273) * Sphere(8)


# ---------------------------------------------------------------- planetary group
def planetary():
    s = revolve_rz([(0, 205), (38, 205), (43, 208), (46, 214), (46, 226), (0, 226)])
    s -= cyl(6.1, 209, 227) + cyl(6.1, 204, 227, 35)
    s -= Pos(0, 0, 205) * Torus(30, 1.5)                                  # decorative groove under the cap
    return s


def drip_ring(): return ring(52, 46.5, 227, 231.8)


def ring_gear():
    s = ring(44, 32, 226.5, 231.5)
    for k in range(36):
        s -= Rot(0, 0, 10 * k) * Pos(32, 0, 229) * Box(3, 2.2, 6)          # internal teeth
    return s


def centre_shaft(): return cyl(6, 210, 250)
def agitator_shaft(): return cyl(6, 180, 225, 35)


def hub_gear():
    s = cyl(46, 240, 252) - cyl(6.1, 239, 253)
    for k in range(60):
        s -= Rot(0, 0, 6 * k) * Pos(46, 0, 246) * Box(3, 2.4, 14)
    for k in range(4):
        s -= Rot(0, 0, 90 * k + 45) * cyl(9, 239, 253, 27)               # lightening holes
    return s


def worm_gear():
    s = xcyl(22.5, -6, 6, y=25, z=275) - xcyl(4, -7, 7, y=25, z=275)
    for k in range(36):
        s -= Pos(0, 25, 275) * Rot(10 * k, 0, 0) * Pos(0, 0, 22.5) * Box(14, 2, 3)
    return s


# ---------------------------------------------------------------- motor + controls (inside the head)
def armature():
    s = ycyl(4, 10, 197, z=ARM_Z) + ycyl(7, 10, 40, z=ARM_Z)
    for k in range(6):
        s -= Pos(0, 13 + 5 * k, ARM_Z) * Rot(90, 0, 0) * Torus(7, 1.2)     # worm thread (as rings)
    core = ycyl(23, 102, 158, z=ARM_Z)
    for k in range(12):
        core -= Pos(0, 130, ARM_Z) * Rot(0, 30 * k, 0) * Pos(0, 0, 23) * Box(3, 58, 6)
    s += core + ycyl(33, 85, 90, z=ARM_Z) + ycyl(14, 165, 185, z=ARM_Z)   # fan, commutator
    return s


def field():
    s = ycyl(38, 100, 160, z=ARM_Z) - ycyl(24.5, 99, 161, z=ARM_Z)
    return s & box(-34, 34, 90, 170, 200, 400)


def brush(): return Pos(7.75, 0, 0) * Box(15.5, 6, 6)                     # local: radial along +X from the mount point


def control_plate():
    s = box(-35, 35, 205, 208, 280, 330)
    return s - Pos(0, 206.5, ARM_Z) * Rot(90, 0, 0) * Cylinder(6, 5)


def phase_board():
    s = box(-30, 30, 198, 199.6, 245, 290)
    for x, z in ((-15, 260), (5, 270), (18, 255)):
        s += Pos(x, 196.2, z) * Box(10, 3.6, 8)                           # components on the front face
    return s


# ---------------------------------------------------------------- base, column, levers
def pedestal():
    plan = Circle(100) + Pos(0, 160) * Circle(72) + Polygon((-100, 0), (100, 0), (72, 160), (-72, 160), align=None)
    base = Pos(0, 0, 4) * extrude(plan, 26)
    base = try_fillet(base, base.edges().filter_by_position(Axis.Z, 29.9, 30.1), [8, 5, 3])
    base -= cyl(60.5, 24, 31)
    prof = Plane.YZ * make_face(Wire([Spline((96, 22), (128, 80), (148, 150), (158, 228)), Line((158, 228), (222, 228)),
                                      Line((222, 228), (230, 22)), Line((230, 22), (96, 22))]))
    col = extrude(prof, 80, both=True)
    col &= extrude(Plane.XZ * Polygon((-76, 22), (76, 22), (52, 228), (-52, 228), align=None), 260, both=True)   # neck tapers upward
    col = try_fillet(col, col.edges().filter_by(Axis.Z, reverse=True).filter_by(lambda e: abs(e.center().X) > 40), [14, 8, 4])
    s = base + col
    return s - xcyl(4.1, -70, 70, y=195, z=218)


def hinge_pin(): return xcyl(4, -52, 52, y=195, z=218)                  # flush with the tapered neck


def lock_lever():
    return box(-63, -57.2, 168, 222, 191, 199) + Pos(-65.5, 162, 195) * Sphere(8)


def foot(): return Pos(0, 0, 2) * Cylinder(9, 4)


def clamp_plate():
    s = cyl(60, 24, 34)                                                  # bayonet lugs not modelled (a raised ring blocked the bowl exit)
    for k in range(3):
        s -= Rot(0, 0, 120 * k + 30) * cyl(5, 30, 35, 35)
    return s


# ---------------------------------------------------------------- bowl + beater
def r_bowl(z):
    return 111.0 if z >= 150 else 111.0 * sqrt(max(0.0, 1 - ((150 - z) / 110) ** 2))


def bowl():
    zs = [50, 52, 55, 60, 70, 80, 95, 110, 130, 150, 175, 204]
    out = [(r_bowl(z), z) for z in zs]
    inn = [(r_bowl(z) - 1.2, z) for z in reversed(zs[1:])] + [(r_bowl(51.2) - 1.2, 51.2)]
    s = revolve_rz([(0, 50), *out, *inn, (0, 51.2)])
    s += Pos(0, 0, 203.5) * Torus(111.2, 2.2)                             # rolled rim
    s += ring(52, 49, 34, 50) + cyl(52, 48.5, 50.2)                        # twist-lock foot
    loop = (Pos(0, -112, 140) * Rot(0, 90, 0) * Torus(45, 5.5)) & box(-20, 20, -170, -112, 80, 200)
    s += loop + ycyl(5.5, -112.5, -109.5, z=185) + ycyl(5.5, -112.5, -95, z=95)
    return s


def beater():
    o = [(-57, 175), (57, 175), (46, 112), (14, 52.8), (-14, 52.8), (-46, 112)]
    wl = [(-49, 168), (-6, 168), (-6, 61), (-10, 61), (-39, 113)]
    wr = [(-x, z) for x, z in reversed(wl)]
    face = Plane.XZ * (Polygon(*o, align=None) - Polygon(*wl, align=None) - Polygon(*wr, align=None))
    frame = Pos(35, 0, 0) * extrude(face, 3.5, both=True)
    hub = cyl(11, 178, 200, 35) - cyl(6.1, 177, 201, 35)
    return frame + box(29, 41, -3.5, 3.5, 174, 179) + hub


# ---------------------------------------------------------------- accessories (parked beside the mixer)
def whip():                                                               # local: standing on the counter, axis Z
    s = cyl(10, 125, 150)
    for k in range(4):
        pts = [(34 * sin(radians(t)), 0, 66 - 62 * cos(radians(t))) for t in range(-170, 171, 20)]
        s += Rot(0, 0, 45 * k) * wire(pts, 1.6)
    return s


def dough_hook():                                                         # local: standing on the counter, axis Z
    pts = [(0, 0, 146), (0, 0, 120), (5, 0, 90), (18, 0, 62), (34, 0, 40), (40, 0, 22), (32, 0, 8), (16, 0, 5), (2, 0, 11), (-5, 0, 22)]
    return cyl(10, 148, 172) + cyl(30, 145, 148) + wire(pts, 5)


PARTS = {"P001": (motor_housing, None), "P002": (trim_band, None), "P003": (end_cover, None), "P004": (planetary, None),
         "P005": (lower_gear_case, None), "P006": (pedestal, None), "P007": (bowl, None), "P008": (beater, None),
         "P009": (whip, None), "P010": (dough_hook, None), "P012": (clamp_plate, None), "P013": (foot, None),
         "P014": (lock_lever, None), "P015": (hinge_pin, None), "P016": (speed_lever, None), "P017": (hub_cap, None),
         "P018": (thumb_screw, None), "P019": (agitator_shaft, None), "P020": (centre_shaft, None), "P021": (worm_gear, None),
         "P022": (hub_gear, None), "P023": (ring_gear, None), "P024": (drip_ring, None), "P025": (armature, None),
         "P026": (field, None), "P027": (phase_board, None), "P028": (control_plate, None), "P030": (brush, None)}
