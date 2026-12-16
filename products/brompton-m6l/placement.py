"""Strip-down order for the unfolded Brompton (one stage per order number):
0  saddle off up the seat axis, grips and pedals off sideways, lamp off forward
1  seat pillar out of the seat tube, cranks off the BB spindle, brake levers off the bar ends
2  chain off (it loops round the right chain stay and the tensioner: opened at a link), tensioner off, BB cartridge out,
   shifters off the bar ends
3  both wheels drop out of the open dropouts (hub, rim+spokes, tyre and sprockets go together); hinge clamp levers off
4  mudguards with their stays and the roller drop down, brake calipers off, hinge clamp plates off
5  tyres off the rims, sprockets off the driver; stem (with the bar on it) up off the steerer
6  fork down out of the head tube, top headset cup up, carrier block off
7  front frame off the main hinge, rear frame off its pivot, bottom headset cup down
8  suspension block and seat clamp off; the main frame stays put.
Most parts are modelled in place (pos 0); the twice-used ones are posed here."""
from math import cos, sin, radians

SEAT_DEG, HEAD_DEG = 73.7, 13.0                       # keep in step with parts.py
SD = (-cos(radians(SEAT_DEG)), 0, sin(radians(SEAT_DEG)))
HU = (-sin(radians(HEAD_DEG)), 0, cos(radians(HEAD_DEG)))
H0 = (555.0, 0.0, 490.0)
NHU = tuple(-v for v in HU)
BAR_X, BAR_Z = 418.0, 1100.0

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)


def head(t):
    return (H0[0] + HU[0] * t, 0.0, H0[2] + HU[2] * t)


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


STEM_HINGE = tuple(a + b for a, b in zip(head(128), (0, -26.6, 0)))
MAIN_HINGE = (418.0, -26.6, 500.0)
HINGE_ROT = (0, -103, 0)                               # local x (hinge axis) -> steering axis
CUP_ROT = (0, -HEAD_DEG, 0)
FR, RR = "P019_1", "P022_1"                            # front / rear rim: the wheel parts follow them

PLACE = {
    # 0
    "P032": [i(SD, 450, 0)],
    "P014": [i(Y, 260, 0, pos=(BAR_X, 240, BAR_Z)), i(NY, 260, 0, pos=(BAR_X, -240, BAR_Z))],
    "P029": [i(Y, 300, 0)],
    "P030": [i(NY, 300, 0)],
    "P039": [i(Z, 400, 0)],
    # 1
    "P031": [i(SD, 250, 1)],
    "P025": [i(NY, 220, 1)],
    "P026": [i(Y, 220, 1)],
    "P015": [i(Y, 200, 1, pos=(BAR_X, 178, BAR_Z)), i(NY, 200, 1, pos=(BAR_X, -178, BAR_Z))],
    # 2
    "P028": [i(NY, 110, 2)],
    "P010": [i(NY, 170, 2)],
    "P027": [i(Y, 150, 2)],
    "P016": [i(NY, 160, 2)],
    "P017": [i(Y, 160, 2)],
    "P005": [i(SD, 120, 8)],
    # 3: wheels drop out, hinge levers off
    "P019": [i(NZ, 420, 3)],
    "P018": [i(NZ, 0, 8, follow=FR)],
    "P020": [i(Y, 120, 4, follow=FR)],
    "P022": [i(NZ, 420, 3)],
    "P021": [i(NZ, 0, 8, follow=RR)],
    "P023": [i(Y, 120, 4, follow=RR)],
    "P024": [i(NY, 70, 5, follow=RR)],
    "P003": [i(NY, 60, 3, pos=MAIN_HINGE), i(NY, 60, 3, pos=STEM_HINGE, rot=HINGE_ROT)],
    # 4
    "P033": [i(X, 300, 5)],
    "P035": [i(X, 300, 5)],
    "P034": [i(NZ, 250, 5)],
    "P036": [i(NZ, 250, 5)],
    "P037": [i(NZ, 250, 5)],
    "P038": [i(Z, 150, 4, pos=(590, 0, 436)), i(Z, 150, 4, pos=(-170, 0, 392))],
    "P004": [i(NY, 40, 4, pos=MAIN_HINGE), i(NY, 40, 4, pos=STEM_HINGE, rot=HINGE_ROT)],
    # 5
    "P012": [i(HU, 250, 5)],
    "P013": [i(HU, 0, 8, follow="P012_1")],
    # 6
    "P011": [i(NHU, 250, 6)],
    "P007": [i(HU, 60, 6, pos=head(65.5), rot=CUP_ROT), i(NHU, 120, 7, pos=head(-56.5), rot=CUP_ROT)],
    "P006": [i(Z, 300, 4)],
    # 7
    "P002": [i(X, 220, 7)],
    "P008": [i(NX, 250, 7)],
    # 8
    "P009": [i(NX, 120, 8)],
    "P001": [i(Z, 0, 8)],
}

CAPTIVE = {
    ("P028", "P008"): "the chain loops round the right chain stay; in a real strip-down it is opened at a link",
    ("P028", "P010"): "the chain runs through the tensioner cage; it comes off with the chain opened",
}
