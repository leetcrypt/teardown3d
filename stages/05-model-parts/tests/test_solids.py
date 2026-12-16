"""Solid count + empty-result checks (needs build123d; skipped elsewhere)."""
import json, sys, tempfile, textwrap, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(S))
import model as M
try: import build123d as b
except ImportError: b = None


def gap_boxes():  # an auger cut in two by a 0.2 mm gap
    return b.Box(10, 10, 10) + b.Pos(10.2, 0, 0) * b.Box(10, 10, 10)


@unittest.skipUnless(b, "no build123d here")
class Measure(unittest.TestCase):
    def test_gap_gives_two_solids(self):
        m = M.measure(gap_boxes()); self.assertEqual(m["solids"], 2)

    def test_single_solid(self):
        m = M.measure(b.Box(10, 10, 10) - b.Cylinder(2, 10)); self.assertEqual(m["solids"], 1); self.assertTrue(m["valid_solid"])

    def test_empty_boolean_result(self):
        m = M.measure(b.Box(1, 1, 1) - b.Box(2, 2, 2))
        self.assertEqual((m["solids"], m["volume_mm3"], m["valid_solid"]), (0, 0, False))


@unittest.skipUnless(b, "no build123d here")
class Allowance(unittest.TestCase):
    def test_one_solid_needs_nothing(self):
        self.assertEqual(M.solid_check("P001", {"solids": 1}, {}), (None, []))

    def test_unallowed_split_is_an_error_naming_qty(self):
        why, e = M.solid_check("P022", {"solids": 3}, {})
        self.assertIsNone(why); self.assertTrue(e and "P022" in e[0] and "MULTI_SOLID" in e[0] and "qty" in e[0], e)

    def test_allowed_with_matching_count(self):
        self.assertEqual(M.solid_check("P022", {"solids": 2}, {"P022": (2, "two shells clipped together")}), ("two shells clipped together", []))

    def test_count_mismatch_is_an_error(self):
        why, e = M.solid_check("P022", {"solids": 3}, {"P022": (2, "two shells")})
        self.assertIsNone(why); self.assertTrue(e and "2" in e[0] and "3" in e[0], e)

    def test_allowance_without_reason_is_an_error(self):
        self.assertTrue(M.solid_check("P022", {"solids": 2}, {"P022": (2, "")})[1])


BOM = {"schema": "teardown3d.bom/1", "parts": [
    {"id": "P001", "name": "auger", "kind": "part", "qty": 1, "color": "#888888", "dims": {"x": 20.2, "y": 10, "z": 10}},
    {"id": "P002", "name": "cut away", "kind": "part", "qty": 1, "color": "#888888", "dims": None}]}
PARTS = """
from build123d import *
PARTS = {"P001": (lambda: Box(10, 10, 10) + Pos(10.2, 0, 0) * Box(10, 10, 10), None),
         "P002": (lambda: Box(1, 1, 1) - Box(2, 2, 2), None)}
"""


@unittest.skipUnless(b, "no build123d here")
class Stage(unittest.TestCase):
    def run_stage(self, extra=""):
        t = Path(tempfile.mkdtemp()); prod, run = t / "prod", t / "run"
        prod.mkdir(); (run / "04-extract").mkdir(parents=True)
        (prod / "parts.py").write_text(textwrap.dedent(PARTS) + extra)
        (run / "04-extract/parts.json").write_text(json.dumps(BOM))
        with self.assertRaises(SystemExit) as cm:
            M.main(prod, run)
        return str(cm.exception.code), json.loads((run / "05-model-parts/geometry.json").read_text())["parts"]

    def test_split_and_empty_parts_fail_the_stage(self):
        msg, g = self.run_stage()
        self.assertEqual((g["P001"]["solids"], g["P002"]["solids"]), (2, 0))
        self.assertIn("P001: 2 solids", msg); self.assertIn("P002", msg); self.assertIn("near zero", msg)

    def test_allowance_lets_the_split_part_through(self):
        msg, g = self.run_stage('MULTI_SOLID = {"P001": (2, "test: two halves")}\n')
        self.assertEqual(g["P001"]["multi_solid"], "test: two halves")
        self.assertNotIn("P001", msg)   # only the empty P002 is left
