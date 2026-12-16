AZ, JT = 135.0, 234.9
X, NX, Y, NY, Z, D = (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)
def i(pos=(0, 0, 0), rot=(0, 0, 0), vec=Z, dist=10, order=0, follow=None): return dict(pos=pos, rot=rot, vec=vec, dist=dist, order=order, follow=follow)
HX, TX = (0, -90, 0), (0, 90, 0)      # local +Z -> -X ; local +Z -> +X
MB, SB, SP, CAP, LP = "P008_1", "P013_1", "P003_1", "P015_1", "P014_1"
PLACE = {
 "P001": [i((-236, 85, AZ), (-90, 0, 0), Y, 60, 0, SP), i((-236, -85, AZ), (90, 0, 0), NY, 60, 0, "P002_1")],
 "P002": [i((-236, 0, AZ), vec=NY, dist=170, order=1, follow=SP)],
 "P005": [i((113, 0, AZ), TX, X, 270, 0)], "P004": [i((110, 0, AZ), TX, X, 235, 1)],
 "P003": [i(vec=NX, dist=690, order=2)],
 "P016": [i((92, s * 24.75, AZ + 24.75), TX, X, 60, 2, CAP) for s in (1, -1)],
 "P017": [i((x, s * 49, AZ), (-90 * s, 0, 0), (0, s, 0), 40, 2, f"P018_{1 if s > 0 else 2}") for s in (1, -1) for x in (3, 53)],
 "P018": [i((28, s * 53.7, AZ), (0, 0, 0 if s < 0 else 180), (0, s, 0), 50, 3) for s in (1, -1)],
 "P019": [i(vec=NY, dist=90, order=3)],
 "P015": [i(vec=X, dist=130, order=3)],
 "P008": [i(vec=NX, dist=410, order=4)],
 "P013": [i(vec=NX, dist=130, order=5)],
 "P010": [i((-90.7, y, JT - 11), HX, NX, 60, 6, SB) for y in (-35, 35)] + [i((-163.3, y, JT - 11), TX, X, 60, 6, MB) for y in (-35, 35)],
 "P007": [i((-95, 0, AZ - 63 + dz), HX, NX, 55, 6, SB) for dz in (-16.5, 16.5)],
 "P011": [i((x, 0, AZ + 25.15), vec=Z, dist=80, order=6, follow=MB) for x in (8, 132)],
 "P009": [i((-92.5, 0, JT - 11), vec=NX, dist=30, order=7, follow=SB), i((-161.5, 0, JT - 11), (0, 0, 180), X, 30, 7, MB)],
 "P006": [i(vec=NX, dist=25, order=7, follow=SB)],
 "P012": [i((0, 0, AZ + 28), vec=Z, dist=60, order=7, follow=MB)],
 "P021": [i((0, s * 50, 57), vec=X, dist=90, order=6, follow=f"P022_{1 if s > 0 else 2}") for s in (1, -1)],
 "P024": [i((0, s * 50, 0.0), vec=D, dist=130, order=7) for s in (1, -1)],
 "P023": [i(vec=D, dist=95, order=8)],
 "P022": [i((0, s * 50, 36), vec=(0, s, 0), dist=45, order=8) for s in (1, -1)],
 "P020": [i(vec=D, dist=50, order=9)],
 "P014": [i(vec=Z, dist=0.0, order=10)],
}
CAPTIVE = {("P021", "P022"): "handle ends are peened over; the handle stays in its nut"}
