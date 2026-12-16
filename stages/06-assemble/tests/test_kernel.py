import json, sys, tempfile, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(S))
try:
    import build123d as b, trimesh
    import assemble as A
except ImportError: b = None
@unittest.skipUnless(b, "no build123d here")
class K(unittest.TestCase):
    def setUp(self):
        self.s = {"P001_1": b.Box(10, 10, 10), "P002_1": b.Pos(9, 0, 0) * b.Box(10, 10, 10), "P003_1": b.Pos(50, 0, 0) * b.Box(1, 1, 1)}
    def test_overlap_found_with_volume(self):
        o = A.overlaps(self.s); self.assertEqual([(x["a"], x["b"]) for x in o], [("P001_1", "P002_1")]); self.assertAlmostEqual(o[0]["mm3"], 100, 0)
    def test_blocked_path_detected(self):
        s = {"P001_1": b.Box(5, 5, 5), "P002_1": b.Pos(20, 0, 0) * b.Box(5, 5, 5)}
        ex = {k: {"explode": {"vector": [1, 0, 0], "distance": 40, "order": n}} for n, k in enumerate(s)}
        self.assertIn(("P001_1", "P002_1"), A.blocked(s, ex))  # P002 then also sweeps back through P001: both reported
        ex["P002_1"]["explode"]["order"], ex["P001_1"]["explode"]["order"] = 0, 1
        self.assertEqual(A.blocked(s, ex), [])
    def test_follower_is_not_blocked_by_its_parent_leaving(self):
        s = {"P001_1": b.Box(20, 20, 5), "P002_1": b.Pos(0, 0, 5) * b.Box(4, 4, 5), "P003_1": b.Pos(0, 0, 12) * b.Box(9, 9, 3)}
        e = lambda v, d, o, w=None: {"explode": {"vector": v, "distance": d, "order": o, "follow": w}}
        ex = {"P001_1": e([1, 0, 0], 60, 0), "P002_1": e([0, 0, 1], 30, 1, "P001_1"), "P003_1": e([0, 0, 1], 0, 2)}
        self.assertEqual(A.blocked(s, ex), [])
        ex["P002_1"] = e([0, 0, 1], 30, 1)
        self.assertEqual(A.blocked(s, ex), [("P002_1", "P003_1")])
    def test_glb_names_scale_and_extras(self):
        p = Path(tempfile.mkdtemp()) / "a.glb"
        A.write_glb(p, {"P001": b.Box(10, 20, 30)}, {"P001_1": {"part": "P001", "position": [5, 0, 0], "rotation": [0, 0, 90]}}, {"P001": {"color": "#ff0000", "name": "n"}})
        sc = trimesh.load(p); self.assertIn("P001_1", sc.graph.nodes); e = sc.bounds[1] - sc.bounds[0]
        for got, want in zip(sorted(e), (.010, .020, .030)): self.assertAlmostEqual(got, want, 4)
    def test_glb_colour_is_linear(self):
        import json, struct
        p = Path(tempfile.mkdtemp()) / "a.glb"
        A.write_glb(p, {"P001": b.Box(1, 1, 1)}, {"P001_1": {"part": "P001", "position": [0, 0, 0], "rotation": [0, 0, 0]}}, {"P001": {"color": "#808080"}})
        d = p.read_bytes(); n = struct.unpack("<I", d[12:16])[0]; c = json.loads(d[20:20 + n])["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"][0]
        self.assertAlmostEqual(c, 0.2159, 2)
    def test_step_keeps_names(self):
        p = Path(tempfile.mkdtemp()) / "a.step"; A.write_step(p, self.s, {"P001": {"color": "#ff0000"}})
        t = p.read_text(); self.assertIn("P001_1", t); self.assertIn("P003_1", t)
    def test_identical_parts_keep_their_own_product_names(self):
        p = Path(tempfile.mkdtemp()) / "a.step"; s = b.Box(2, 2, 2)
        multi = b.Compound(children=[b.Box(1, 1, 1), b.Pos(5, 0, 0) * b.Box(1, 1, 1)])
        A.write_step(p, {"P001_1": s, "P001_2": b.Pos(9, 0, 0) * s, "P002_1": multi, "P002_2": b.Pos(0, 9, 0) * multi}, {}); t = p.read_text()
        for k in ("P001_1", "P001_2", "P002_1", "P002_2"): self.assertIn(f"PRODUCT('{k}'", t)
    def test_step_roundtrip_solid_count(self):
        p = Path(tempfile.mkdtemp()) / "a.step"; A.write_step(p, self.s, {}); self.assertEqual(len(b.import_step(str(p)).solids()), 3)


class _Flaky:
    """Seam: a solid whose tessellate() fails like OCP does when BRepMesh leaves a face without a triangulation
    (build123d then calls None.NbNodes()). fails = how many calls fail before it delegates to the real solid."""
    def __init__(self, real, fails):
        self.real, self.fails, self.calls, self.wrapped = real, fails, [], real.wrapped
    def solids(self): return [self]
    def tessellate(self, tol, ang):
        self.calls.append((tol, ang))
        if len(self.calls) <= self.fails:
            return None.NbNodes()  # the exact AttributeError seen on the mixer
        return self.real.tessellate(tol, ang)


class _Empty(_Flaky):
    def tessellate(self, tol, ang):
        self.calls.append((tol, ang)); return [], []


@unittest.skipUnless(b, "no build123d here")
class Mesh(unittest.TestCase):
    def test_retry_with_other_tolerance_succeeds(self):
        f = _Flaky(b.Box(1, 2, 3), fails=1); m = A.mesh(f, "P007")
        self.assertEqual(len(f.calls), 2); self.assertNotEqual(f.calls[0], f.calls[1]); self.assertGreater(len(m.faces), 0)

    def test_failure_names_the_part(self):
        with self.assertRaisesRegex(RuntimeError, r"P007.*NbNodes"):
            A.mesh(_Flaky(b.Box(1, 1, 1), fails=9), "P007")

    def test_empty_mesh_is_a_failure_too(self):
        with self.assertRaisesRegex(RuntimeError, "P007.*empty"):
            A.mesh(_Empty(b.Box(1, 1, 1), 0), "P007")

    def test_write_glb_names_the_failing_part(self):
        p = Path(tempfile.mkdtemp()) / "a.glb"
        parts = {"P001": b.Box(1, 1, 1), "P002": _Flaky(b.Box(1, 1, 1), fails=9)}
        inst = {f"{k}_1": {"part": k, "position": [0, 0, 0], "rotation": [0, 0, 0]} for k in parts}
        with self.assertRaisesRegex(RuntimeError, "P002"):
            A.write_glb(p, parts, inst, {})


def _sliver_tet(h=1e-12):
    """A real OCP reproduction: a closed tetra whose base face is a sliver 1e-12 mm wide. is_valid says True, but
    BRepMesh leaves that face without a triangulation, so tessellate() raises the mixer's None.NbNodes error."""
    P = [b.Vector(0, 0, 0), b.Vector(10, 0, 0), b.Vector(5, h, 0), b.Vector(5, 2, 10)]
    return b.Solid(b.Shell([b.Face(b.Wire.make_polygon([P[i] for i in ix], close=True)) for ix in ((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3))]))


@unittest.skipUnless(b, "no build123d here")
class RealDegenerate(unittest.TestCase):
    def test_reproduces_the_ocp_failure(self):
        with self.assertRaisesRegex(AttributeError, "NbNodes"):
            _sliver_tet().tessellate(0.12, 0.25)

    def test_glb_names_the_part_with_the_sliver(self):
        p = Path(tempfile.mkdtemp()) / "a.glb"
        parts = {"P001": b.Box(1, 1, 1), "P002": _sliver_tet()}
        inst = {f"{k}_1": {"part": k, "position": [0, 0, 0], "rotation": [0, 0, 0]} for k in parts}
        with self.assertRaisesRegex(RuntimeError, r"^P002: .*NbNodes"):
            A.write_glb(p, parts, inst, {})

    def test_healthy_tet_still_meshes(self):
        self.assertEqual(len(A.mesh(_sliver_tet(5), "P001").faces), 4)
