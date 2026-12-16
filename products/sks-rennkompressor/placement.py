"""Strip-down order: hose and outlet off, gauge out of its pod, treads off the feet, feet out sideways; then the top cap is
unscrewed and the whole rod (piston, cup, cap, spring, nut, plates, handle, acorn nut) is pulled out of the barrel in one
piece (everything on the rod follows P007_1). After that the handle stack comes apart upwards and the piston parts slide off
the bottom of the rod. Barrel and foot casting stay put."""
from math import radians, sin, cos

GAUGE_POS, GAUGE_ROT = (0, -50, 40), (60, 0, 0)        # keep in step with parts.py
GAUGE_AX = (0, -sin(radians(60)), cos(radians(60)))
Z_PLATE_UP, Z_PLATE_LO = 711.0, 689.0

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)
ROD = "P007_1"


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


PLACE = {
    # 0: hose, outlet, gauge, treads
    "P017": [i((-0.3, -1, 0), 120, 0)],
    "P016": [i(NX, 70, 1)],
    "P004": [i(GAUGE_AX, 90, 0, pos=GAUGE_POS, rot=GAUGE_ROT)],
    "P003": [i(Z, 45, 0), i(Z, 45, 0, rot=(0, 0, 180))],
    # 2: feet out sideways
    "P002": [i(X, 70, 2), i(NX, 70, 2, rot=(0, 0, 180))],
    # 3: the rod and everything on it out of the barrel
    "P007": [i(Z, 600, 3)],
    "P006": [i(Z, 0, 3, follow=ROD)],
    "P011": [i(Z, 0, 3, follow=ROD)],
    "P012": [i(Z, 12, 9, follow=ROD)],
    "P014": [i(Z, 55, 5, pos=(0, 0, Z_PLATE_UP), follow=ROD), i(Z, 22, 8, pos=(0, 0, Z_PLATE_LO), rot=(180, 0, 0), follow=ROD)],
    "P015": [i(Z, 38, 6, follow=ROD)],
    "P013": [i(Z, 75, 4, follow=ROD)],
    "P009": [i(NZ, 40, 11, follow=ROD)],
    "P008": [i(NZ, 75, 10, follow=ROD)],
    # stay put
    "P005": [i(Z, 0, 12)],
    "P001": [i(Z, 0, 12)],
}
