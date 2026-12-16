"""Most parts are modelled in place (pose = origin); multi-qty parts are modelled at the origin and placed here.
Explode follows a real strip-down: small fasteners and the barrel first, then the cage (inner plate, P-axle, pulleys,
outer plate), then the parallelogram (pins, links), the P-knuckle, and last the B-axle stack. The B-knuckle stays put."""
GUIDE, TENS = (34, -70), (49, -140)            # keep in step with parts.py
PIN_B, PIN_P, Y_OUT, Y_IN = 6, 26, (17, 20), (5, 8)
LIMIT = [(7, -60), (17, -60)]

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    """Written in the outboard=+Y frame of parts.py; Y is flipped here to match its final XZ mirror."""
    f = lambda v: (v[0], -v[1], v[2])
    return dict(pos=f(pos), rot=rot, vec=f(vec), dist=dist, order=order, follow=follow)


C = [(GUIDE[0], 0, GUIDE[1]), (TENS[0], 0, TENS[1])]
yo, yi = sum(Y_OUT) / 2, sum(Y_IN) / 2
PLACE = {
    # 0: fasteners and the cable barrel
    "P006": [i(Y, 45, 0, pos=c) for c in C],
    "P051": [i(Y, 40, 0)],
    "P052": [i(Y, 25, 0)],
    "P002": [i(NX, 30, 0)],
    "P031": [i(NX, 35, 0, pos=(-14.8, y, z), rot=(0, -90, 0)) for y, z in LIMIT],
    "P032": [i(NX, 20, 0)],
    "P041": [i(NX, 45, 0)],
    "P042": [i(NX, 25, 0)],
    # 1: inner cage plate and P-axle out inboard
    "P008": [i(NY, 85, 1)],
    "P027": [i(NY, 70, 1)],
    # 2: outer cage plate drops down and forward from under the P-knuckle, uncovering the pulleys
    "P026": [i((0.6, 0, -0.8), 110, 2)],
    # 3: pulleys with their bushings and caps, out inboard
    "P074": [i(NY, 60, 3, pos=c) for c in C] + [i(NY, 12, 3, pos=(c[0], 7, c[2])) for c in C],
    "P073": [i(NY, 45, 3, pos=c) for c in C],
    "P071": [i(NY, 30, 3)],
    "P072": [i(NY, 30, 3)],
    # 4-5: parallelogram pins and links
    "P024": [i(NZ, 40, 4, pos=(PIN_B, yo, 0)), i(NZ, 40, 4, pos=(PIN_B, yi, 0)),
             i(Z, 45, 4, pos=(PIN_P, yo, 0)), i(Z, 45, 4, pos=(PIN_P, yi, 0))],
    "P022": [i(Y, 90, 5)],
    "P023": [i(Y, 55, 6)],
    # 7: P-knuckle forward
    "P025": [i(X, 60, 7)],
    # 8-10: B-axle stack
    "P014": [i(NY, 50, 8)],
    "P011": [i(Y, 60, 9)],
    "P013": [i(NY, 32, 10)],
    "P015": [i(NY, 18, 10)],
    "P012": [i(NY, 12, 11)],
    "P021": [i(Z, 0.0, 12)],
}
