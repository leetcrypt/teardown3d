from math import cos, sin, radians
Z, D = (0, 0, 1), (0, 0, -1)
def i(vec=Z, dist=10, order=0, follow=None): return dict(pos=(0, 0, 0), rot=(0, 0, 0), vec=vec, dist=dist, order=order, follow=follow)
V = (cos(radians(225)), sin(radians(225)), 0)
PLACE = {"P010": [i((0, -1, 0), 45, 0)], "P009": [i((1, 0, 0), 45, 1)], "P008": [i(Z, 175, 2)], "P011": [i(D, 0.0, 9)],
         "P007": [i(Z, 130, 3)], "P006": [i(Z, 80, 4)], "P005": [i(Z, 55, 5)], "P004": [i(Z, 40, 6)], "P003": [i(Z, 22, 7)], "P002": [i(V, 40, 8)], "P001": [i(D, 0.0, 10)]}
PLACE["P011"] = [i(D, 22, 4, "P007_1")]
PLACE["P008"] = [i(Z, 35, 2, "P007_1")]
