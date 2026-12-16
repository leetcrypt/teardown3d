"""Poses + explode plan. Most parts are modelled in place (pos 0); feet, brushes and the parked accessories are placed.
Explode follows the service order: trim, end cover and levers first; band, housing; motor out (+Y / +Z); gears up;
gear case up; planetary up (carrying the agitator shaft and beater out of the bowl); bowl forward; clamp plate up.
Parts that rise stop below the parts that rose before them, so nothing passes through an already-exploded part."""
X, NX, Y, NY, Z, D = (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)
def i(pos=(0, 0, 0), rot=(0, 0, 0), vec=Z, dist=10, order=0, follow=None): return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)

PLACE = {
 "P017": [i(vec=NY, dist=50, order=0)],                       # hub cap
 "P018": [i(vec=X, dist=50, order=0)],                        # thumb screw
 "P016": [i(vec=X, dist=60, order=0)],                        # speed lever
 "P014": [i(vec=NX, dist=60, order=0)],                       # lock lever
 "P003": [i(vec=Y, dist=250, order=0)],                       # end cover
 "P009": [i((-175, -20, 0), vec=NX, dist=40, order=0)],       # whip, parked
 "P010": [i((-180, 110, 0), (0, 0, 180), NX, 40, 0)],         # dough hook, parked
 "P013": [i((x, y, 0), vec=D, dist=30, order=0) for x, y in ((65, -30), (-65, -30), (55, 175), (-55, 175))],
 "P002": [i(vec=Z, dist=560, order=1)],                       # trim band (split band: opened, see CAPTIVE)
 "P015": [i(vec=X, dist=160, order=1)],                       # hinge pin
 "P001": [i(vec=Z, dist=450, order=2)],                       # motor housing
 "P028": [i(vec=Y, dist=140, order=3)],                       # control plate
 "P027": [i(vec=Y, dist=140, order=3)],                       # phase control board
 "P030": [i((14.6, 175, 305), vec=X, dist=70, order=3), i((-14.6, 175, 305), (0, 0, 180), NX, 70, 3)],
 "P026": [i(vec=Y, dist=150, order=4)],                       # field
 "P025": [i(vec=Z, dist=330, order=5)],                       # armature
 "P021": [i(vec=Z, dist=300, order=6)],                       # worm gear
 "P022": [i(vec=Z, dist=290, order=7)],                       # hub / centre gear
 "P005": [i(vec=Z, dist=240, order=8)],                       # lower gear case
 "P020": [i(vec=Z, dist=200, order=9)],                       # centre shaft
 "P024": [i(vec=Z, dist=180, order=10)],                      # drip ring
 "P023": [i(vec=NY, dist=150, order=10)],                     # internal ring gear
 "P004": [i(vec=Z, dist=180, order=11)],                      # planetary
 "P019": [i(vec=Z, dist=0.0, order=11, follow="P004_1")],     # agitator shaft rides with the planetary
 "P008": [i(vec=D, dist=20, order=13, follow="P004_1")],      # beater rides up, then drops off the shaft
 "P007": [i(vec=NY, dist=250, order=12)],                     # bowl
 "P012": [i(vec=Z, dist=40, order=13)],                       # bowl clamping plate
 "P006": [i(vec=D, dist=0.0, order=0)],                       # pedestal stays
}

CAPTIVE = {("P002", "P001"): "the trim band is a split band held by a screw (8212010 case callout 25): it is opened to come off, not slid over the housing"}
