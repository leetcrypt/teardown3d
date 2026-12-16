Z, D, Y = (0, 0, 1), (0, 0, -1), (0, 1, 0)
def i(vec=Z, dist=10, order=0, follow=None): return dict(pos=(0, 0, 0), rot=(0, 0, 0), vec=vec, dist=dist, order=order, follow=follow)
# Lid off, case down, then the insert is emptied from the top (wheel, cam, wick) and from the open bottom (spring, felt, cotton, flint).
PLACE = {
 "P003": [i(Y, 20, 0)],                            # hinge pin out sideways
 "P002": [i(Z, 60, 1)],                            # lid up
 "P001": [i(D, 140, 2)],                           # case down off the insert
 "P008": [i(Y, 15, 3)], "P010": [i(Y, 15, 3)],      # rivets out
 "P014": [i(Z, 35, 3)],                            # wick up out of the chimney
 "P007": [i(Z, 20, 4)], "P009": [i(Z, 20, 4)],      # wheel and cam lift out of their lugs
 "P013": [i(D, 95, 5)],                            # flint spring + screw out of the bottom
 "P016": [i(D, 56, 6)],                            # felt pad
 "P015": [i(D, 50, 7)],                            # cotton packing
 "P012": [i(D, 39, 8)], "P011": [i(D, 39, 8)],      # flint and cam spring drop into the gap
 "P004": [i(D, 0.0, 9)], "P005": [i(D, 0.0, 9)], "P006": [i(D, 0.0, 9)],   # shell, top plate, flint tube stay put
}
