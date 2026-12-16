"""CAD + Blender acceptance over every run (needs the outputs of render.sh)."""
import json, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
RUNS = sorted(p.parents[1] for p in (ROOT / "runs").glob("*/06-assemble/assembly.step")) if (ROOT / "runs").exists() else []
class Cad:
    R = None
    def j(self, p): return json.loads((self.R / p).read_text())
    def setUp(self):
        if not (self.R / "08-render").is_dir(): self.skipTest(f"{self.R.name}: 08 not run here")
        self.asm, self.geo = self.j("06-assemble/assembly.json"), self.j("05-model-parts/geometry.json")
    def test_freecad_sees_every_instance_by_name(self): self.assertEqual(set(self.asm["instances"]) - set(self.j("08-render/freecad.json")["labels"]), set())
    def test_freecad_all_solids_valid(self): f = self.j("08-render/freecad.json"); self.assertEqual(f["invalid"], []); self.assertGreaterEqual(f["solids"], len(self.asm["instances"]))
    def test_freecad_volume_matches_measured_parts(self):
        want = sum(self.geo["parts"][i["part"]]["volume_mm3"] for i in self.asm["instances"].values())
        self.assertAlmostEqual(self.j("08-render/freecad.json")["volume"] / want, 1, 3)
    def test_fcstd_saved(self): self.assertGreater((self.R / "08-render/model.FCStd").stat().st_size, 10000)
    def test_freecad_picture_is_not_blank(self): self.assertGreater(self.j("08-render/freecad.json")["drawn"], .03)
    def blender(self):
        st = json.loads((self.R / "08-render/render.json").read_text()) if (self.R / "08-render/render.json").exists() else {}
        if not st.get("blender", "gpu").startswith(("gpu", "cpu")): self.skipTest(f"{self.R.name}: Blender {st['blender']}")
    def test_blender_objects_named_by_instance(self):
        self.blender(); self.assertEqual(sorted(self.j("08-render/blender.json")["objects"]), sorted(self.asm["instances"]))
    def test_blender_explode_animation_end_positions(self):
        self.blender(); b = self.j("08-render/blender.json")["delta_mm"]
        def want(k):
            e = self.asm["instances"][k]["explode"]; p = want(e["follow"]) if e.get("follow") else [0, 0, 0]
            return [x + v * e["distance"] for x, v in zip(p, e["vector"])]
        for k in self.asm["instances"]:
            for x, y in zip(b[k], want(k)): self.assertAlmostEqual(x, y, delta=.2, msg=k)
    def test_blender_files(self):
        self.blender()
        for f in ("model.blend", "assembled.png", "exploded.png"): self.assertGreater((self.R / "08-render" / f).stat().st_size, 10000)
for _r in RUNS:
    _n = "Test_" + _r.name.replace("-", "_"); globals()[_n] = type(_n, (Cad, unittest.TestCase), {"R": _r})
