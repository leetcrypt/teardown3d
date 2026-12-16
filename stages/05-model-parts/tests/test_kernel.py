"""Needs build123d (gpu-host venv); skipped elsewhere."""
import sys, tempfile, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(S))
import model as M
try: import build123d as b
except ImportError: b = None

@unittest.skipUnless(b, "no build123d here")
class K(unittest.TestCase):
    def test_measure_box(self):
        m = M.measure(b.Box(10, 20, 30)); self.assertEqual(m["bbox_mm"], [10, 20, 30]); self.assertAlmostEqual(m["volume_mm3"], 6000, 1); self.assertTrue(m["valid_solid"])
    def test_empty_is_invalid(self): self.assertFalse(M.measure(b.Compound(children=[]))["valid_solid"])
    def test_step_roundtrip_keeps_volume(self):
        p = Path(tempfile.mkdtemp()) / "x.step"; s = b.Box(10, 10, 10) - b.Cylinder(2, 10); M.save(s, p, "P001", "#ff0000")
        self.assertAlmostEqual(b.import_step(str(p)).volume, s.volume, 2)
    def test_placeholder_matches_dims(self):
        self.assertEqual(M.measure(M.placeholder({"x": 3, "y": 4, "z": 5}))["bbox_mm"], [3, 4, 5])
    def test_m5x10_generator(self):
        from bd_warehouse.fastener import SocketHeadCapScrew
        self.assertEqual(sorted(round(v, 1) for v in M.measure(SocketHeadCapScrew("M5-0.8", 10, "iso4762", simple=True))["bbox_mm"]), [8.7, 8.7, 15.0])  # 8.72 = ISO 4762 knurled-head max
