"""Real OCR on a real image (gpu-host venv only; skipped where RapidOCR is not installed, e.g. the phone).
Fixture: Shimano EV-RD-M360 p1 parts table rendered at 200 dpi, saved as a 16-colour palette PNG (the format
Sears/PartsDirect serve, which RapidOCR reads as blank unless converted to RGB)."""
import sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S), str(S.parents[1] / "shared/lib")]
import ocr as O
import tables as T
import extract as X

IMG = S / "fixtures/shimano_table_ocr.png"


@unittest.skipUnless(O.rapid_engine(), "RapidOCR not installed here (gpu-host venv only)")
class RealImage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = O.ocr_layout(IMG)

    def test_ocr_rows_agree_with_the_pdf_text_layer(self):
        truth = {tuple(r["items"]): r for r in T.columns((S / "fixtures/shimano_ev.txt").read_text())[0]}
        got = {tuple(r["items"]): r for r in T.columns(self.text)[0]}
        self.assertEqual(set(got), set(truth), self.text)
        for k, r in truth.items():
            self.assertTrue(T.same_pn(got[k]["part_number"], r["part_number"]), (k, got[k]["part_number"], r["part_number"]))
            self.assertEqual(got[k]["name"], r["name"])

    def test_reader_ocrs_the_image_and_load_rows_reads_it(self):
        by = {"S9": {"id": "S9", "path": IMG.name}}
        cur = {"product": {"brand": "Shimano", "model": "RD-M360", "name": "rd"}, "table_source": [{"id": "S9", "fit": "SHIMANO"}], "parts": []}
        rows, warn = X.load_rows(cur, X.make_reader(IMG.parent, by, {}))
        self.assertEqual(len(rows), 8, warn)
        self.assertTrue(all(r["source"] == "S9" and r["part_number"] for r in rows))

    def test_palette_png_is_not_blank(self):
        self.assertIn("DESCRIPTION", self.text)


if __name__ == "__main__":
    unittest.main()
