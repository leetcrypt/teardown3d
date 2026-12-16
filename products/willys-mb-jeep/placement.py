"""Strip-down order (roughly the TM 9-1803B body-off sequence, simplified to subassemblies):
0  loose items: steering wheel up, windshield glass frame up, jerrycan sideways, spare wheel (+tire) up-and-back,
   pintle hook back, headlights forward
1  hood up, fenders out sideways, lower windshield frame up
2  steering column + gear out along its own axis through the dash hole; grille up-and-forward, bumper down-and-forward,
   bumperettes back
3  seats up (they sit under the column and the wheel rim); radiator forward
4  fuel tank up out of the tub; road wheels out sideways, 5 tires off the wheels
6  body tub (+ can bracket) slid back off the frame: everything lifted out of it sits higher than its 1 m beltline, so it
   goes backwards instead of up (through the wheel openings once the wheels are off)
7  engine up; propeller shafts down
8  transmission and transfer case up
10 axles down, 11 springs down, 12 frame rails apart (crossmembers stay)
Parts built in place have pos (0,0,0); multi-qty parts are posed here (see parts.py)."""
from math import sqrt

WB, TRACK_Y, Z_AX, SPR_Y = 2032.0, 622.3, 355.6, 380.0
RAIL_XC = (-505.0 + 2599.0) / 2
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)
_d = (1000 - 2150, 380 - 470, 1100 - 680)
_n = sqrt(sum(v * v for v in _d))
STEER_U = tuple(v / _n for v in _d)          # column axis, gear -> wheel (up and back)
SPARE = (-558.0, 0.0, 960.0)


def i(vec=Z, dist=10, order=0, pos=(0, 0, 0), rot=(0, 0, 0), follow=None):
    return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)


def wheel_poses():
    out = []
    for x in (WB, 0.0):
        out.append(i(Y, 600, 4, pos=(x, TRACK_Y, Z_AX)))
        out.append(i(NY, 600, 4, pos=(x, -TRACK_Y, Z_AX), rot=(0, 0, 180)))
    out.append(i((-1, 0, 0.5), 1600, 0, pos=SPARE, rot=(0, 0, 90)))                   # spare on the rear panel
    return out


def tire_poses():
    out = []
    for n, (x, sg) in enumerate([(WB, 1), (WB, -1), (0.0, 1), (0.0, -1)], 1):
        out.append(i((0, sg, 0), 300, 5, pos=(x, sg * TRACK_Y, Z_AX), rot=(0, 0, 0 if sg > 0 else 180), follow=f"P011_{n}"))
    out.append(i(NX, 0, 0, pos=SPARE, rot=(0, 0, 90), follow="P011_5"))
    return out


PLACE = {
    # 0: loose items
    "P029": [i(Z, 1300, 0)],
    "P028": [i(Z, 700, 0)],
    "P036": [i(NY, 800, 0)],
    "P037": [i(NX, 250, 0)],
    "P020": [i(X, 1500, 0, pos=(2457, 300, 820)), i(X, 1500, 0, pos=(2457, -300, 820))],
    "P011": wheel_poses(),
    "P012": tire_poses(),
    # 1: hood, fenders, lower windshield frame
    "P021": [i(Z, 700, 1)],
    "P022": [i(Y, 600, 1)],
    "P023": [i(NY, 600, 1)],
    "P027": [i(Z, 500, 1)],
    # 2: steering column out along its axis, grille up-and-forward, bumper down-and-forward, bumperettes back
    "P030": [i(STEER_U, 3200, 2)],
    "P019": [i((1, 0, 0.6), 1200, 2)],
    "P024": [i((1, 0, -0.3), 450, 2)],
    "P025": [i(NX, 350, 2, pos=(-533, SPR_Y, 534)), i(NX, 350, 2, pos=(-533, -SPR_Y, 534))],
    # 3: seats, radiator
    "P031": [i(Z, 900, 3)],
    "P032": [i(Z, 400, 3)],
    "P033": [i(Z, 400, 3)],
    "P018": [i(X, 800, 3)],
    # 4: fuel tank
    "P034": [i(Z, 500, 4)],
    # 5: body tub (+ the can bracket on its rear panel)
    "P026": [i(NX, 2300, 6)],
    "P035": [i(NX, 0, 6, follow="P026_1")],
    # 6: engine up, propeller shafts down
    "P013": [i(Z, 600, 7)],
    "P016": [i(NZ, 350, 7)],
    "P017": [i(NZ, 350, 7)],
    # 7: transmission, transfer case
    "P014": [i(Z, 700, 8)],
    "P015": [i(Z, 500, 8)],
    # 10: axles down, 11: springs down
    "P006": [i(NZ, 450, 10)],
    "P007": [i(NZ, 450, 10)],
    "P008": [i(NZ, 250, 11)],
    "P009": [i(NZ, 250, 11)],
    "P010": [i(NZ, 250, 11, pos=(0, SPR_Y, 0)), i(NZ, 250, 11, pos=(0, -SPR_Y, 0))],
    # 12: frame apart (crossmembers stay)
    "P001": [i(Y, 300, 12, pos=(RAIL_XC, SPR_Y, 0)), i(NY, 300, 12, pos=(RAIL_XC, -SPR_Y, 0), rot=(0, 0, 180))],
    "P002": [i(Z, 0, 13)],
    "P003": [i(Z, 0, 13)],
    "P004": [i(Z, 0, 13)],
    "P005": [i(Z, 0, 13)],
}


# The model is built with the front at +x. The viewer and the Blender camera look from (-x, -y), so turn the whole truck
# 180 degrees about z (front to -x, left side to +y stays on the camera's far side): a front three-quarter view like the photo.
def _turn(d):
    px, py, pz = d["pos"]
    vx, vy, vz = d["vec"]
    rx, ry, rz = d["rot"]
    assert rx == 0 and ry == 0, "only z rotations compose this simply"
    return dict(d, pos=(-px, -py, pz), vec=(-vx, -vy, vz), rot=(0, 0, rz + 180))


PLACE = {k: [_turn(d) for d in v] for k, v in PLACE.items()}
