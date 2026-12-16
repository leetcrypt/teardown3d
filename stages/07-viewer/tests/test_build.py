import json, re, sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(S))
import build as B
BOM = {"product": {"name": "x </script><script>alert(1)</script>", "brand": "b", "model": "m", "order": []}, "parts": [
 {"id": "A01", "name": "asm", "kind": "assembly", "qty": 1, "sources": [], "order": []},
 {"id": "P001", "name": "p", "kind": "part", "qty": 1, "sources": ["S1#p2"], "order": [{"type": "search", "vendor": "v", "sku": "s", "url": "https://x.example/?q=1"}]}]}
ASM = {"instances": {"P001_1": {"part": "P001", "position": [0, 0, 0], "rotation": [0, 0, 0], "explode": {"vector": [0, 0, 1], "distance": 5, "order": 0, "follow": None}}}, "captive": []}
SRC = {"sources": [{"id": "S1", "url": "https://s.example/a.pdf", "title": "t", "sha256": "0", "path": "files/0.pdf"}, {"id": "S2", "url": "https://unused.example", "title": "u"}]}
GEO = {"parts": {"P001": {"tier": "B_parametric", "bbox_mm": [1, 2, 3], "generator": None}}}
H = B.render({"bom": BOM, "asm": ASM, "src": SRC, "geo": GEO, "identity": {"notes": "n"}, "recognition": {"photo_credit": "c"}}, b"glTFxx", b"\xff\xd8\xff", "console.log('</scr'+'ipt>')")
class T(unittest.TestCase):
    def data(self): return json.loads(re.search(r'<script type="application/json" id="t3d-data">(.*?)</script>', H, re.S)[1])
    def test_no_script_breakout(self): self.assertNotIn("<script>alert", H)
    def test_data_roundtrips(self): self.assertEqual(self.data()["product"]["name"], BOM["product"]["name"])
    def test_parts_carry_geometry_and_sources(self):
        p = {q["id"]: q for q in self.data()["parts"]}; self.assertEqual(p["P001"]["bbox_mm"], [1, 2, 3]); self.assertEqual(p["P001"]["source_links"][0]["url"], "https://s.example/a.pdf")
    def test_instances_match_assembly(self): self.assertEqual(self.data()["instances"], ASM["instances"])
    def test_stage_count(self): self.assertEqual(self.data()["stages"], 1)
    def test_no_external_loads(self):
        for m in re.findall(r'(?:src|href)\s*=\s*"([^"]+)"', H): self.assertTrue(m.startswith(("data:", "#")), m[:60])
        self.assertNotRegex(H, r'@import|url\(\s*["\']?https?:')
    def test_csp_blocks_network(self): self.assertIn("default-src 'none'", H)
    def test_no_private_paths_leak(self): self.assertNotIn("/root/", H); self.assertNotIn("sha256", H)
    def test_size_limit(self):
        with self.assertRaises(ValueError): B.render({"bom": BOM, "asm": ASM, "src": SRC, "geo": GEO, "identity": {}, "recognition": {}}, b"x" * 26 * 2**20, b"", "")
