from math import atan2, cos, radians, sin, sqrt
X, NX, NY, Z, D = (1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)
def i(pos=(0, 0, 0), rot=(0, 0, 0), vec=Z, dist=10, order=0, follow=None): return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)

A = atan2(330 - 175, 485 - 15)                       # leg tilt (parts.py ALPHA)
def leg(az): return (sin(A) * cos(radians(az)), sin(A) * sin(radians(az)), -cos(A))   # down the leg axis
def inward_up(az): return (-cos(radians(az)), -sin(radians(az)), 1)
NZ = 720 + 238 * sqrt(1 - (150 / 287) ** 2) - 720
DN = (0, 150 / 287 ** 2, NZ / 238 ** 2)               # lid normal at the damper
YW = 154.95                                          # wheel axle y (wheel legs at azimuth 30/150, z = 76)
AZ = {0: 270, 120: 30, 240: 150}                     # rot about Z -> leg azimuth

PLACE = {
 "P013": [i((0, 0, 982), vec=Z, dist=40, order=0, follow="P023_1"), i((0, -333, 690), vec=NY, dist=40, order=0, follow="P014_1")],
 "P023": [i(vec=Z, dist=40, order=1, follow="P005_1")],
 "P002": [i(vec=DN, dist=40, order=1, follow="P005_1")],
 "P005": [i(vec=Z, dist=420, order=2)],
 "P014": [i(vec=NY, dist=40, order=1)],
 "P006": [i(vec=Z, dist=300, order=3)],
 "P007": [i(vec=Z, dist=200, order=4)],
 "P008": [i(vec=Z, dist=110, order=5)],
 "P015": [i(vec=D, dist=60, order=1)],
 "P017": [i(rot=(0, 0, r), vec=inward_up(a), dist=50, order=1) for r, a in AZ.items()],
 "P016": [i(vec=D, dist=140, order=2)],
 "P024": [i((307, YW, 76), vec=X, dist=70, order=1), i((-307, YW, 76), (0, 0, 180), NX, 70, 1)],
 "P025": [i((327, YW, 76), vec=X, dist=40, order=0, follow="P024_1"), i((-327, YW, 76), (0, 0, 180), NX, 40, 0, "P024_2")],
 "P030": [i((304.25, YW, 76), vec=X, dist=100, order=2), i((-304.25, YW, 76), (0, 0, 180), NX, 100, 2)],
 "P020": [i(vec=leg(270), dist=40, order=3, follow="P019_1")],
 "P019": [i(vec=leg(270), dist=520, order=4)],
 "P018": [i(rot=(0, 0, 120), vec=leg(30), dist=520, order=4), i(rot=(0, 0, 240), vec=leg(150), dist=520, order=4)],
 "P026": [i(vec=D, dist=60, order=5)],
 "P012": [i(vec=D, dist=0.0, order=6)],
}
