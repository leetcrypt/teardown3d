"""Strip-down order (workshop logic for an M365):
0  deck mat up, bottom (battery) cover down, kickstand / charging port / reflectors / axle nuts off sideways, rear mudguard
   up (brake light and buckle hook ride with it, then come off it), dashboard up the stem, headlight forward, grips off.
1  battery and controller drop out of the open deck; caliper up off the rotor; rear axle bolt out to the right;
   front wheel motor drops out of the open fork drop-outs (tyre + tube with it); throttle and brake lever slide off the bar;
   folding latch swings back.
2  rear wheel drops back-and-down out of the dropouts (tyre, tube, rotor, bearings with it); front tyre + tube off the motor;
   front mudguard forward; bell off; folding pivot pin out.
3  rear tyre + tube off the rim, rotor and bearings off the hub; handlebar out of the T-head to the right.
4  stem up off the folding base. 5  folding base up off the steerer. 6  fork down out of the head tube. Frame stays.
Tyres + tubes come off over a rim flange (a tyre bead stretches): declared in CAPTIVE."""
from math import radians, sin, cos

A = radians(11.0)                                   # keep in step with parts.LEAN
AXV, LX = (sin(A), 0, cos(A)), (cos(A), 0, -sin(A))  # up the steering axis / towards the rear, square to it
NAXV, NLX = tuple(-v for v in AXV), tuple(-v for v in LX)
H = (1015 * sin(A), 0, 108 + 1015 * cos(A))        # handlebar centre (parts.S_BAR)
FW, RW = (0, 0, 108), (837, 0, 108)                 # axles
REFL = (60 * sin(A), 38.525, 108 + 60 * cos(A))     # fork reflector centre (axis s=60)

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)
L180 = (0, 0, 180)                                  # turns an origin-built +Y part to the left side


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


def m(p):
    return (p[0], -p[1], p[2])


PLACE = {
    "P001": [i(Z, 0, 0)],                                                     # frame stays
    "P006": [i(NZ, 400, 1)],                                                  # front wheel motor
    "P013": [i((1, 0, -1), 450, 2)],                                           # rear rim: back and down, clear of the deck parts
    "P007": [i(Y, 150, 2, pos=FW, follow="P006_1"), i(Y, 150, 3, pos=RW, follow="P013_1")],
    "P008": [i(Y, 0, 2, pos=FW, follow="P007_1"), i(Y, 0, 3, pos=RW, follow="P007_2")],
    "P016": [i(NY, 40, 3, follow="P013_1")],
    "P014": [i(Y, 60, 3, pos=RW, follow="P013_1"), i(NY, 60, 3, pos=RW, rot=L180, follow="P013_1")],
    "P015": [i(Y, 200, 1)],
    "P017": [i(Z, 150, 1)],
    "P018": [i(Z, 200, 0)],
    "P019": [i(X, 40, 1, follow="P018_1")],
    "P020": [i(Z, 30, 1, follow="P018_1")],
    "P002": [i(NZ, 300, 0)],
    "P003": [i(Z, 60, 0)],
    "P004": [i(NZ, 150, 1)],
    "P005": [i(NZ, 150, 1)],
    "P021": [i(NY, 80, 0)],
    "P022": [i(NY, 60, 0)],
    "P023": [i(Y, 50, 0, pos=(690, 76.0, 125)), i(NY, 50, 0, pos=(690, -76.0, 125))],
    "P009": [i(Y, 50, 0, pos=FW), i(NY, 50, 0, pos=FW, rot=L180)],
    "P011": [i(Y, 50, 0, pos=REFL, rot=(0, 11, 0)), i(NY, 50, 0, pos=m(REFL), rot=(0, 11, 0))],
    "P012": [i(NX, 200, 2)],
    "P033": [i(AXV, 500, 0)],
    "P034": [i(NLX, 80, 0)],
    "P029": [i(Y, 400, 0, pos=H), i(NY, 400, 0, pos=H, rot=L180)],
    "P030": [i(Y, 150, 1)],
    "P031": [i(NY, 150, 1)],
    "P032": [i(NY, 80, 2)],
    "P028": [i(Y, 500, 3)],
    "P026": [i(LX, 60, 1)],
    "P025": [i(Y, 80, 2)],
    "P027": [i(AXV, 300, 4)],
    "P024": [i(AXV, 150, 5)],
    "P010": [i(NAXV, 250, 6)],
}

_why = "tyre and inner tube come off over the rim flange together: the bead stretches over it, a rigid sweep can't show that"
CAPTIVE = {("P007", "P006"): _why, ("P008", "P006"): _why, ("P007", "P013"): _why, ("P008", "P013"): _why}
