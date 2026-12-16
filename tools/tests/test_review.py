import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review as R

def mk(root, slug, qa=True, viewer=True, err=()):
    r = root / slug
    (r / "01-identify").mkdir(parents=True); (r / "01-identify/photo.jpg").write_bytes(b"x")
    (r / "04-extract").mkdir(); (r / "04-extract/parts.json").write_text(json.dumps({"product": {"name": slug.upper() + " <b>"}}))
    if viewer: (r / "07-viewer").mkdir(); (r / "07-viewer/viewer.html").write_text("<html>")
    if qa:
        (r / "09-qa-deliver").mkdir()
        (r / "09-qa-deliver/qa.json").write_text(json.dumps({"errors": list(err), "parts": 3, "instances": 5,
            "basis": {"documented": 1, "scaled": 2}, "ordering": {"direct": ["P1"], "phone": [], "in_assembly": [], "search_only": ["P2"], "none": ["P3"]},
            "assemblies": {"direct": ["A1", "A2"], "phone": []}, "product_orders": {"direct": 1, "phone": 0}, "warnings": ["Blender skipped: gpu lock timeout"]}))

class Review(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.root = Path(self.d.name)
    def tearDown(self): self.d.cleanup()
    def test_rows_only_for_runs_with_a_viewer(self):
        mk(self.root, "a"); mk(self.root, "b", viewer=False); (self.root / "shots").mkdir()
        self.assertEqual([r["slug"] for r in R.rows(self.root)], ["a"])
    def test_row_counts(self):
        mk(self.root, "a"); r = R.rows(self.root)[0]
        self.assertEqual((r["parts"], r["instances"], r["direct"], r["search_only"], r["none"], r["status"]), (3, 5, 1, 1, 1, "PASS"))
    def test_status_fail_and_missing_qa(self):
        mk(self.root, "a", err=["bad"]); mk(self.root, "b", qa=False)
        self.assertEqual([r["status"] for r in R.rows(self.root)], ["FAIL", "no QA"])
    def test_index_links_viewer_and_escapes_names(self):
        mk(self.root, "a"); h = R.index_html(R.rows(self.root))
        self.assertIn('href="a/07-viewer/viewer.html"', h); self.assertIn("A &lt;b&gt;", h); self.assertNotIn("A <b>", h)
    def test_assembly_and_product_links_and_warnings_counted(self):
        mk(self.root, "a"); r = R.rows(self.root)[0]
        self.assertEqual((r["asm_direct"], r["product_direct"], r["warnings"]), (2, 1, ["Blender skipped: gpu lock timeout"]))
        self.assertIn("asm", R.table([r])); self.assertIn("gpu lock timeout", R.table([r])); self.assertIn("gpu lock timeout", R.index_html([r]))
    def test_table_text(self):
        mk(self.root, "a"); t = R.table(R.rows(self.root))
        self.assertIn("a", t); self.assertIn("PASS", t)

if __name__ == "__main__": unittest.main()
