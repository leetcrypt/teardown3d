"""Husqvarna No. 10 hand-crank meat grinder. X = auger axis (front/ring nut at -X, crank at +X), Y across, Z up,
auger axis at z=0, hopper axis at x=0.  Scale: S2 photo at the S1 overall size (34 cm high x 32 cm long) gives
~0.35 mm/px; everything visible is scaled from that, everything hidden (bore, plate, knife, auger) is estimated
to fit the scaled outside and laid out after the S5 teardown photo.  All parts are modelled in place."""
import math
from build123d import *

AX = Axis((0, 0, 0), (1, 0, 0))


def xcyl(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def zcyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
def rev_z(pts): return revolve(Plane.XZ * make_face(Polyline(*pts, close=True).edges()), Axis.Z)   # pts = (r, z)
def rev_x(pts): return revolve(Plane.XZ * make_face(Polyline(*pts, close=True).edges()), Axis.X)   # pts = (x, r)


# key stations along the axis (mm)
FRONT, CB_END, BORE_END, BARREL_END, BOSS_END = -110, -96, 27, 33, 50
CLAMP_X, ARM_Z = -19, -187


FRAME = [(-35, -22), (-35, -100), (-42, -100), (-42, -108), (-3, -108), (-3, -160), (-32, -160), (-32, -184), (16, -184),
         (24, -181), (29, -174), (31, -160), (31, -120), (29, -70), (28, -22)]          # C-clamp outline (x, z), from the photo


def frame():
    f = extrude(Plane.XZ * make_face(Polyline(*FRAME, close=True).edges()), 12, both=True)
    f -= box(-9, -4, -13, 13, -96, -46)                                         # window between jaw post and back
    try:
        f = fillet(f.edges().filter_by(Axis.Y), 2.5)
    except Exception:
        pass
    return f + zcyl(10, -188, -158.5, CLAMP_X)                                    # threaded boss for the clamp screw


def body():
    s = xcyl(33, FRONT, BARREL_END) + xcyl(36, FRONT, CB_END)                  # barrel + threaded front collar
    s += xcyl(14, BARREL_END - 1, BOSS_END)                                     # rear bearing boss
    s += rev_z([(18, 0), (27, 0), (27, 30), (23, 55), (44, 84), (44, 90), (39, 90), (18, 57)])   # hopper
    s += frame()
    s -= xcyl(24, CB_END - 0.5, BORE_END)                                       # auger bore
    s -= xcyl(30.5, FRONT - 1, CB_END)                                          # plate + knife counterbore
    s -= xcyl(10.3, BORE_END - 1, BOSS_END + 1)                                 # shaft hole through the boss
    s -= zcyl(18, 0, 60)                                                        # hopper throat into the bore
    s -= zcyl(6.3, -190, -155, CLAMP_X)                                         # clamp-screw hole (thread schematic)
    return s


def ring_nut():
    s = xcyl(38, -122, -94)
    for k in range(6):
        s += Rot(60 * k, 0, 0) * box(-118, -98, -5, 5, 36, 41)                 # grip lugs
    s -= xcyl(25, -123, -116) + xcyl(36.3, -116, -93)                           # front lip opening + thread cavity
    return s


def plate():
    s = xcyl(30, FRONT, FRONT + 6)
    holes = [(0, 0)] + [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
                        for r, n in ((10.5, 6), (20.5, 12)) for a in [360 / n * i + (15 if n == 12 else 0) for i in range(n)]]
    for y, z in holes:
        s -= xcyl(4.3 if (y, z) == (0, 0) else 4, FRONT - 1, FRONT + 7, y, z)
    return s


def knife():
    x0, x1 = -104, -97
    s = xcyl(11, x0, x1)
    for k in range(4):
        s += Rot(45 + 90 * k, 0, 0) * box(x0, x1, -6, 6, 0, 29)                # four blades
    return s - box(x0 - 1, x1 + 1, -5.7, 5.7, -5.7, 5.7)                        # square centre


def auger():
    s = xcyl(4, -128, -103.5)                                                     # front pilot through the plate
    s += box(-103.8, -96.8, -5.5, 5.5, -5.5, 5.5)                               # square knife seat
    s += xcyl(13, -97, 25)                                                      # core
    try:
        prof = Plane.XZ * Rectangle(13.5, 5)                                     # radial section r 10..23.5 (core is r 13)
        flight = sweep(Pos(16.75, 0, 0) * prof, path=Helix(pitch=46, height=112, radius=16.75), is_frenet=True)
        s += Pos(-92, 0, 0) * Rot(0, 90, 0) * flight
    except Exception:
        for k in range(5):                                                      # fallback: rings (schematic)
            s += xcyl(23.5, -90 + 23 * k, -85 + 23 * k)
    s = s.clean()
    s += xcyl(10, 24, BOSS_END)                                                 # rear journal
    s += box(BOSS_END - 0.5, 87, -6, 6, -6, 6)                                  # square drive end
    return s - xcyl(3.2, 72, 88)                                                # tapped hole for the wing screw


def crank():
    s = xcyl(16.5, 66, 87)                                                      # hub
    arm = extrude(Plane.YZ * make_face(Polyline((-8, -6), (8, -6), (7, ARM_Z), (-7, ARM_Z), close=True).edges()), 12)
    s += Pos(71, 0, 0) * arm
    s += xcyl(13, 70, 87, z=ARM_Z)                                              # grip boss
    s -= box(65, 88, -6.2, 6.2, -6.2, 6.2)                                      # square drive hole
    return s - xcyl(4.2, 69, 88, z=ARM_Z)                                       # pin hole


def handle():
    s = rev_x([(87.5, 0), (87.5, 13), (95, 15), (120, 18.5), (150, 18), (175, 15), (186, 12), (189.5, 9), (189.5, 0)])
    return Pos(0, 0, ARM_Z) * (s - xcyl(4.2, 86, 191))


def handle_pin(): return xcyl(7, 66, 70, z=ARM_Z) + xcyl(4, 70, 189.5, z=ARM_Z)


def wing_screw():
    s = xcyl(3, 72.5, 87.2) + xcyl(9, 87.2, 90) + xcyl(5, 90, 100)
    return s + box(91, 99, -13, 13, -2.5, 2.5)                                  # wings


def clamp_screw():
    s = zcyl(6, -200, -157) + zcyl(5, -212, -200)
    eye = Pos(CLAMP_X, 0, -226) * Rot(90, 0, 0) * Torus(11, 3.5)               # eye handle in the XZ plane
    return Pos(CLAMP_X, 0, 0) * s + eye


def clamp_pad(): return zcyl(15, -145, -139, CLAMP_X) + zcyl(8, -157, -145, CLAMP_X)


PARTS = {"P001": (body, None), "P002": (ring_nut, None), "P003": (plate, None), "P004": (knife, None), "P005": (auger, None),
         "P006": (crank, None), "P007": (handle, None), "P008": (handle_pin, None), "P009": (wing_screw, None),
         "P010": (clamp_screw, None), "P011": (clamp_pad, None)}
