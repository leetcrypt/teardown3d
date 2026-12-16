import sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(S))
import plan as P
BOM = {"parts": [{"id": "A01", "kind": "assembly", "qty": 1}, {"id": "P001", "kind": "part", "qty": 2}, {"id": "P002", "kind": "part", "qty": 1}]}
def inst(**k): return {"pos": (0, 0, 0), "rot": (0, 0, 0), "vec": (0, 0, 2), "dist": 10, "order": 0, **k}
class T(unittest.TestCase):
    def test_one_instance_per_pose_and_unit_vector(self):
        a = P.expand({"P001": [inst(), inst(pos=(1, 0, 0))], "P002": [inst(vec=(3, 4, 0))]}, BOM)
        self.assertEqual(sorted(a), ["P001_1", "P001_2", "P002_1"]); self.assertEqual(a["P002_1"]["explode"]["vector"], [.6, .8, 0])
    def test_zero_vector_refused(self):
        with self.assertRaises(ValueError): P.expand({"P001": [inst(vec=(0, 0, 0))]}, BOM)
    def test_collapse_undoes_explode(self):
        i = P.expand({"P002": [inst(pos=(1, 2, 3), vec=(1, 1, 0))]}, BOM)["P002_1"]
        for x, y in zip(P.collapse(P.explode(i, 1), i, 1), (1, 2, 3)): self.assertAlmostEqual(x, y)
    def test_staged_offsets(self):
        # order 0 of 2 stages is finished at t=.5, order 1 has not started
        self.assertEqual(P.stage_t(.5, 0, 2), 1); self.assertEqual(P.stage_t(.5, 1, 2), 0); self.assertEqual(P.stage_t(1, 1, 2), 1)
    def test_bbox_overlap(self):
        self.assertTrue(P.boxes_touch((0, 0, 0, 2, 2, 2), (1, 1, 1, 3, 3, 3))); self.assertFalse(P.boxes_touch((0, 0, 0, 1, 1, 1), (1, 0, 0, 2, 1, 1)))

class Follow(unittest.TestCase):
    def setUp(self):
        self.i = P.expand({"P001": [inst(vec=(1, 0, 0), dist=100), inst(vec=(0, 0, 1), dist=5, order=2, follow="P001_1")], "P002": [inst()]}, BOM)
    def test_follower_travels_with_parent_then_adds_its_own(self):
        self.assertEqual(P.disp("P001_2", self.i, 1), [100, 0, 0]); self.assertEqual(P.disp("P001_2", self.i, 3), [100, 0, 5])
    def test_not_started(self): self.assertEqual(P.disp("P001_2", self.i, 0), [0, 0, 0])
    def test_unknown_or_cyclic_follow_refused(self):
        for bad in ({"P001": [inst(follow="P009_1"), inst()], "P002": [inst()]}, {"P001": [inst(follow="P001_2"), inst(follow="P001_1")], "P002": [inst()]}):
            with self.assertRaises(ValueError): P.expand(bad, BOM)
