import copy, sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(S), str(S.parents[1] / "shared/lib")]
import qa as Q
part = lambda i, **k: {"id": i, "name": i, "kind": "part", "parent": None, "qty": 1, "part_number": None, "dims": None, "color": "#111111", "sources": ["S1"], "order": [], "sold_in": None, "basis": "scaled", **k}
BOM = {"schema": "teardown3d.bom/1", "units": "mm", "product": {"name": "x", "order": []}, "parts": [part("P001", order=[{"type": "direct", "vendor": "v", "sku": "1", "url": "https://a.example", "fit": "x", "verified": {"status": 200, "sku_found": True, "fit_found": True, "in_stock": None, "checked_at": "t"}}]),
  part("P002", sold_in=["A01"]), part("A01", kind="assembly", part_number="9", order=[{"type": "phone", "vendor": "v", "tel": "+18002746848", "source": "S1", "sku": "9"}]), part("P003", basis="estimated")]}
g = lambda: {"tier": "B_parametric", "bbox_mm": [1, 1, 1], "valid_solid": True, "volume_mm3": 1}
GEO = {"schema": "teardown3d.geometry/1", "parts": {"P001": g(), "P002": g(), "P003": {**g(), "tier": "D_placeholder"}}}
i = lambda p: {"part": p, "position": [0, 0, 0], "rotation": [0, 0, 0], "explode": {"vector": [0, 0, 1], "distance": 1, "order": 0}}
ASM = {"schema": "teardown3d.assembly/1", "instances": {f"{p}_1": i(p) for p in ("P001", "P002", "P003")}, "overlaps": [], "blocked": []}
run = lambda b=BOM, ge=GEO, a=ASM: Q.report(b, ge, a, {"S1"})
class T(unittest.TestCase):
    def test_clean_run_passes(self): self.assertEqual(run()["errors"], [])
    def test_part_missing_from_assembly_caught(self):
        a = copy.deepcopy(ASM); del a["instances"]["P002_1"]; self.assertTrue(any("P002" in e for e in run(a=a)["errors"]))
    def test_overlap_is_an_error(self): self.assertTrue(run(a={**ASM, "overlaps": [{"a": "P001_1", "b": "P002_1", "mm3": 3}]})["errors"])
    def test_blocked_is_an_error(self): self.assertTrue(run(a={**ASM, "blocked": [["P001_1", "P002_1"]]})["errors"])
    def test_tier_counts(self): self.assertEqual(run()["tiers"], {"B_parametric": 2, "D_placeholder": 1})
    def test_basis_counts(self): self.assertEqual(run()["basis"], {"scaled": 2, "estimated": 1})
    def test_ordering_is_counted_by_best_route(self): self.assertEqual(run()["ordering"], {"direct": ["P001"], "phone": [], "in_assembly": ["P002"], "search_only": [], "none": ["P003"]})
    def test_assemblies_and_product_orders_are_reported(self):
        b = copy.deepcopy(BOM); b["product"]["order"] = [BOM["parts"][0]["order"][0]]
        r = run(b=b)
        self.assertEqual(r["assemblies"], {"direct": [], "phone": ["A01"], "in_assembly": [], "search_only": [], "none": []})
        self.assertEqual(r["product_orders"], {"direct": 1, "phone": 0})
        self.assertEqual(r["via_assembly"], {"direct": [], "phone": ["P002"], "none": []})


import json, os, tempfile, time
class Render(unittest.TestCase):
    def mk(self, files, render=None):
        d = Path(tempfile.mkdtemp()); (d / "06-assemble").mkdir(); (d / "08-render").mkdir()
        (d / "06-assemble/assembly.step").write_text("x"); t0 = time.time()
        for f, age in files.items():
            p = d / "08-render" / f; p.write_text("{}"); os.utime(p, (t0 + age, t0 + age))
        if render is not None: (d / "08-render/render.json").write_text(json.dumps(render))
        return d
    def test_fresh_render_is_clean(self):
        self.assertEqual(Q.render_checks(self.mk({"freecad.json": 5, "blender.json": 5}, {"freecad": "ok", "blender": "gpu"})), ([], []))
    def test_stale_output_is_an_error(self):
        e, _ = Q.render_checks(self.mk({"freecad.json": -600, "blender.json": 5}, {"freecad": "ok", "blender": "gpu"}))
        self.assertTrue(any("freecad.json" in x and "older" in x for x in e))
    def test_skipped_blender_is_a_warning_not_an_error(self):
        e, w = Q.render_checks(self.mk({"freecad.json": 5}, {"freecad": "ok", "blender": "skipped: gpu lock timeout"}))
        self.assertEqual(e, []); self.assertTrue(any("gpu lock timeout" in x for x in w))
    def test_cpu_fallback_is_a_warning(self):
        e, w = Q.render_checks(self.mk({"freecad.json": 5, "blender.json": 5}, {"freecad": "ok", "blender": "cpu-fallback"}))
        self.assertEqual(e, []); self.assertTrue(w)
    def test_freecad_failure_is_an_error(self):
        self.assertTrue(Q.render_checks(self.mk({}, {"freecad": "failed", "blender": "gpu"}))[0])
    def test_no_08_at_all_is_a_warning(self):
        d = Path(tempfile.mkdtemp()); (d / "06-assemble").mkdir(); (d / "06-assemble/assembly.step").write_text("x")
        self.assertEqual(Q.render_checks(d)[0], []); self.assertTrue(Q.render_checks(d)[1])
