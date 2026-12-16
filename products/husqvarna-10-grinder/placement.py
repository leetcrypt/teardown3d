"""Parts are modelled in place, so every pose is the origin. Explode follows the real strip-down (S5): wing screw off the
shaft end, crank off the square drive (its grip and pin follow, then come apart), then out of the front: ring nut, plate,
knife and auger along -X; last the clamp pad lifts off the screw tip and the clamp screw winds down. Body stays."""
X, NX, Z, NZ = (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)


def i(vec=Z, dist=10, order=0, follow=None): return dict(pos=(0, 0, 0), rot=(0, 0, 0), vec=vec, dist=dist, order=order, follow=follow)


PLACE = {
 "P009": [i(X, 140, 0)],
 "P006": [i(X, 90, 1)],
 "P007": [i(X, 50, 2, "P006_1")],
 "P008": [i(NX, 40, 3, "P006_1")],
 "P002": [i(NX, 400, 4)],
 "P003": [i(NX, 340, 5)],
 "P004": [i(NX, 295, 6)],
 "P005": [i(NX, 235, 7)],
 "P011": [i(Z, 25, 8)],
 "P010": [i(NZ, 80, 9)],
 "P001": [i(Z, 0.0, 10)],
}
