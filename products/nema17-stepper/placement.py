from math import cos, sin, radians
Z, D = (0, 0, 1), (0, 0, -1)
def i(pos=(0, 0, 0), rot=(0, 0, 0), vec=Z, dist=10, order=0, follow=None): return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)
C = [(x, y) for x in (-15.5, 15.5) for y in (-15.5, 15.5)]
PLACE = {
 "P010": [i((x, y, 2.5), (180, 0, 0), D, 75, 0) for x, y in C],
 "P011": [i(vec=(0, -1, 0), dist=35, order=1)],
 "P001": [i(dist=150, order=2)],
 "P002": [i(vec=D, dist=60, order=2)],
 "P009": [i(vec=D, dist=42, order=3)],
 "P007": [i(dist=100, order=3)],
 "P008": [i((0, 0, 40), dist=133, order=3), i((0, 0, 2.8), vec=D, dist=25, order=4)],
 "P005": [i((0, 0, 25), dist=58, order=4), i((0, 0, 12), (0, 0, 3.6), dist=36, order=6)],
 "P006": [i((0, 0, 22), dist=48, order=5)],
 "P004": [i(rot=(0, 0, 45 * k), vec=(cos(radians(45 * k)), sin(radians(45 * k)), 0), dist=30, order=7) for k in range(8)],
 "P003": [i(dist=.0, order=8)],
}
CAPTIVE = {("P004", "P003"): "coils are wound on the stator poles; pulled out here only so you can see them", ("P003", "P004"): "same"}
