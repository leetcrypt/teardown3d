import sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(S))
import model as M
class T(unittest.TestCase):
    def test_cad_wins(self): self.assertEqual(M.select_tier({"dims": None}, has_cad=True, has_script=True, has_crop=True), "A_cad")
    def test_script(self): self.assertEqual(M.select_tier({"dims": {}}, has_script=True), "B_parametric")
    def test_crop(self): self.assertEqual(M.select_tier({"dims": None}, has_crop=True), "C_image3d")
    def test_nothing(self): self.assertEqual(M.select_tier({"dims": None}), "D_placeholder")
