"""Strip-down order (0 moves first). Small parts off first (mirrors, grips, winkers, seat, covers, pedals, stands, shocks,
chain-case halves, fenders' neighbours), then the handlebar slides out of the cowl, the cowl lifts, the front wheel rolls
forward and comes apart (tyre, panel, rim), the leg shield lifts, the fork drops out of the head pipe along the steering
axis, the rear fender slides back, the rear wheel drops back-and-down, the swing arm slides back, and finally the engine
comes apart (covers, head, cylinder, crankcase halves). The frame stays put.
CAPTIVE: the chain is drawn as a closed band; in side view it crosses the left swing-arm leg (on the bike the chain runs
inboard of it), so there is no straight path off for it. On the bike it is split at its joint link. Likewise the swing-arm
pivot passes through the chain case, so case and arm lock each other."""
from math import cos, radians, sin

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)
RA, FA = (0, 0, 280), (1181, 0, 280)
RAKE = radians(27)
AX_DN = (sin(RAKE), 0, -cos(RAKE))
F_HUB, R_HUB = "P048_1", "P042_1"


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


PLACE = {
    # ---- 0: small parts off
    "P016": [i(Z, 200, 0, pos=(860, 200, 881.5)), i(Z, 200, 0, pos=(860, -200, 881.5))],
    "P013": [i(NY, 850, 0)], "P014": [i(Y, 850, 0)], "P015": [i(NY, 250, 0)],
    "P017": [i(NY, 150, 0, pos=(935, -120.5, 880), rot=(0, 0, 180))], "P018": [i(Y, 150, 0, pos=(935, 120.5, 880))],
    "P019": [i(NY, 150, 0, pos=(-250, -50.5, 645), rot=(0, 0, 180))], "P020": [i(Y, 150, 0, pos=(-250, 50.5, 645))],
    "P021": [i(Z, 150, 0)], "P022": [i(Z, 500, 0)], "P025": [i(NY, 150, 0)], "P026": [i(Y, 150, 0)],
    "P012": [i(Z, 500, 0)], "P011": [i(X, 150, 0)], "P005": [i((0.6, 0, 0.8), 450, 0)],
    "P030": [i(NY, 450, 0)], "P032": [i(NY, 200, 0)], "P029": [i(Y, 150, 0)], "P033": [i(Y, 200, 0)],
    "P031": [i(NZ, 250, 0)], "P028": [i(NZ, 250, 0)],
    "P037": [i(Y, 350, 0, pos=(20, 78, 306), rot=(0, -10.3, 0)), i(NY, 350, 0, pos=(20, -78, 306), rot=(0, -10.3, 0))],
    "P035": [i(Y, 200, 0)], "P036": [i(NZ, 250, 0)],
    # ---- 1
    "P009": [i(Y, 700, 1)], "P027": [i(NY, 300, 1)], "P024": [i(Z, 350, 1)], "P038": [i(Y, 150, 1)], "P057": [i(Y, 200, 1)],
    "P002": [i(NX, 800, 1)],
    "P048": [i(X, 500, 1, pos=FA)],
    "P045": [i(Y, 150, 2, pos=FA, follow=F_HUB)], "P049": [i(NY, 100, 2, pos=FA, follow=F_HUB)],
    "P046": [i(Y, 80, 3, pos=FA, follow=F_HUB)], "P047": [i(Y, 0, 3, pos=FA, follow=F_HUB)],
    # ---- 2
    "P010": [i(Z, 350, 2)], "P023": [i(Z, 250, 2)],
    "P006": [i(NY, 150, 2)], "P007": [i(Y, 150, 2)],
    "P008": [i(Y, 150, 2, pos=(1132.6, 62, 340), rot=(0, -27, 0)), i(NY, 150, 2, pos=(1132.6, -62, 340), rot=(0, -27, 0))],
    "P042": [i((-0.7071, 0, -0.7071), 600, 2, pos=RA)],
    "P039": [i(Y, 150, 4, pos=RA, follow=R_HUB)], "P044": [i(NY, 100, 4, pos=RA, follow=R_HUB)],
    "P043": [i(Y, 60, 5, pos=RA, follow=R_HUB)],
    "P040": [i(Y, 80, 5, pos=RA, follow=R_HUB)], "P041": [i(Y, 0, 5, pos=RA, follow=R_HUB)],
    "P055": [i(Y, 120, 2)], "P056": [i(NY, 120, 2)],
    # ---- 3+
    "P003": [i(Z, 250, 3)],
    "P034": [i(NX, 700, 3)],
    "P004": [i(AX_DN, 500, 4)], "P054": [i(X, 120, 4)],
    "P053": [i(X, 80, 5)], "P052": [i(X, 60, 6)],
    "P050": [i(NY, 60, 7)], "P051": [i(Y, 60, 7)],
    # stays
    "P001": [i(Z, 0, 8)],
}

CAPTIVE = {("P035", "P034"): "the swing-arm pivot runs through the chain case (as on the bike, where the pivot bolt passes through it)",
           ("P038", "P034"): "the chain band crosses the left swing-arm leg in side view (drawn outboard of the chain); on the bike the chain is split at its joint link"}
