"""Parts are modelled in place, so every pose is the origin (the two frog screws excepted). Explode follows a real strip-down:
lever-cap screw out, lever cap and the iron/cap-iron pair lifted straight up (the Y-lever tip clears the iron slot), cap-iron screw out, then the frog,
tote and knob, and last the frog's own Y-lever, adjusting nut and lateral lever."""
Z = (0, 0, 1)
OUT = (0.7071, 0, 0.7071)      # off the bed (-w)
W = (-0.7071, 0, -0.7071)      # into the frog (+w)
U = (-0.7071, 0, 0.7071)       # up the bed (+u)


def i(vec=Z, dist=10, order=0, follow=None, pos=(0, 0, 0)): return dict(pos=pos, rot=(0, 0, 0), vec=vec, dist=dist, order=order, follow=follow)


PLACE = {
 "P006": [i(OUT, 100, 0)],
 "P005": [i(Z, 240, 1)],
 "P002": [i(Z, 180, 2)],
 "P004": [i(W, 20, 3, "P002_1")],
 "P003": [i(OUT, 30, 4, "P002_1")],
 "P011": [i(Z, 90, 5, pos=(-10, y, 0)) for y in (22.5, -22.5)],
 "P014": [i(Z, 175, 5)],
 "P015": [i(Z, 120, 5)],
 "P007": [i(Z, 70, 6)],
 "P012": [i(Z, 60, 6)],
 "P013": [i(Z, 50, 6)],
 "P008": [i(W, 40, 7, "P007_1")],
 "P009": [i(U, 40, 8, "P007_1")],
 "P010": [i(U, 30, 8, "P007_1")],
 "P017": [i(Z, 0.0, 9)],
}
