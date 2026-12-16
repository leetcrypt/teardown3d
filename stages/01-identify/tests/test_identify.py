import sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S), str(S.parents[1] / "shared/lib")]
import identify as I, contracts as C

REC = {"category": " Bench Vise ", "brand": "WILTON", "model": "550P", "visible_text": ["WILTON", " ", "550P"], "confidence": .9}

class T(unittest.TestCase):
    def test_output_validates(self):
        self.assertEqual(C.validate_identity(I.normalize(REC, "photo.jpg")), [])
    def test_brand_case_and_blank_text(self):
        d = I.normalize(REC, "p.jpg"); self.assertEqual(d["brand"], "Wilton"); self.assertEqual(d["visible_text"], ["WILTON", "550P"])
    def test_o_zero_and_i_one_alternates(self):
        self.assertIn("55OP", I.normalize(REC, "p")["model_candidates"])
        self.assertIn("I7HS", I.normalize({**REC, "model": "17HS"}, "p")["model_candidates"])
    def test_plain_word_model_gets_no_alternates(self):
        self.assertEqual(I.normalize({**REC, "model": "Moka Express"}, "p")["model_candidates"], [])
    def test_dash_space_variants(self):
        self.assertIn("GSR12V15", I.normalize({**REC, "model": "GSR 12V-15"}, "p")["model_candidates"])
    def test_missing_category_fails_validation(self):
        self.assertTrue(C.validate_identity(I.normalize({**REC, "category": ""}, "p")))
    def test_dork_hints_pass_through(self):
        d = I.normalize({**REC, "languages": ["de", "fr"], "electrical": True, "radio": False}, "p")
        self.assertEqual((d["languages"], d["electrical"], d["radio"]), (["de", "fr"], True, False))
        self.assertNotIn("languages", I.normalize(REC, "p"))
    def test_null_model_stays_null(self):
        self.assertIsNone(I.normalize({**REC, "model": None}, "p")["model"])
    def test_primary_prefers_large_and_central(self):
        d = [{"label": "edge", "box": [0, 0, 300, 300]}, {"label": "mid", "box": [300, 300, 700, 700]}, {"label": "dot", "box": [490, 490, 510, 510]}]
        self.assertEqual(I.pick_primary(d, 1000, 1000)["label"], "mid")
