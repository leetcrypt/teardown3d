import copy, json, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "lib"))
import contracts as C  # noqa: E402

def load(name):
    return json.loads((HERE / "fixtures" / name).read_text())


class IdentityContract(unittest.TestCase):
    def setUp(self):
        self.doc = load("identity_ok.json")

    def test_valid_fixture_passes(self):
        self.assertEqual(C.validate_identity(self.doc), [])

    def test_missing_category_fails(self):
        del self.doc["category"]
        self.assertTrue(any("category" in e for e in C.validate_identity(self.doc)))

    def test_confidence_out_of_range_fails(self):
        self.doc["confidence"] = 1.4
        self.assertTrue(C.validate_identity(self.doc))

    def test_wrong_schema_version_fails(self):
        self.doc["schema"] = "teardown3d.identity/0"
        self.assertTrue(C.validate_identity(self.doc))

    def test_gate_high_confidence_ok(self):
        self.assertEqual(C.identity_gate(self.doc), "ok")

    def test_gate_low_confidence_unconfirmed_blocks(self):
        self.doc["confidence"] = 0.79
        self.assertEqual(C.identity_gate(self.doc), "needs_confirmation")

    def test_gate_low_confidence_confirmed_ok(self):
        self.doc.update(confidence=0.3, confirmed=True)
        self.assertEqual(C.identity_gate(self.doc), "ok")


class QueriesContract(unittest.TestCase):
    def doc(self, *qs):
        return {"schema": "teardown3d.queries/1", "queries": list(qs)}

    def q(self, i, text, intent="service_manual", prio=1):
        return {"id": f"Q{i:03d}", "intent": intent, "query": text, "priority": prio, "backend_hint": "dork"}

    def test_valid(self):
        self.assertEqual(C.validate_queries(self.doc(self.q(1, '"X1" manual'))), [])

    def test_unknown_intent_fails(self):
        self.assertTrue(C.validate_queries(self.doc(self.q(1, "x", intent="gossip"))))

    def test_duplicate_query_text_fails(self):
        self.assertTrue(C.validate_queries(self.doc(self.q(1, "a b"), self.q(2, "a b"))))

    def test_over_32_words_fails(self):
        self.assertTrue(C.validate_queries(self.doc(self.q(1, " ".join(["w"] * 33)))))


class BomContract(unittest.TestCase):
    def setUp(self):
        self.doc = load("bom_ok.json")
        self.parts = {p["id"]: p for p in self.doc["parts"]}

    def test_valid_fixture_passes(self):
        self.assertEqual(C.validate_bom(self.doc, source_ids={"S1"}), [])

    def test_duplicate_id_fails(self):
        self.doc["parts"].append(copy.deepcopy(self.parts["P001"]))
        self.assertTrue(any("duplicate" in e for e in C.validate_bom(self.doc)))

    def test_dangling_parent_fails(self):
        self.parts["P001"]["parent"] = "A99"
        self.assertTrue(C.validate_bom(self.doc))

    def test_parent_must_be_assembly(self):
        self.parts["P002"]["parent"] = "P001"
        self.assertTrue(C.validate_bom(self.doc))

    def test_cycle_fails(self):
        self.doc["parts"].append({**copy.deepcopy(self.parts["A01"]), "id": "A02", "parent": "A01"})
        self.parts["A01"]["parent"] = "A02"
        self.assertTrue(any("cycle" in e for e in C.validate_bom(self.doc)))

    def test_qty_below_one_fails(self):
        self.parts["P002"]["qty"] = 0
        self.assertTrue(C.validate_bom(self.doc))

    def test_nonpositive_dims_fail(self):
        self.parts["P001"]["dims"]["z"] = 0
        self.assertTrue(C.validate_bom(self.doc))

    def test_unknown_source_ref_fails_when_ids_given(self):
        self.parts["P001"]["sources"] = ["S9#p1"]
        self.assertTrue(C.validate_bom(self.doc, source_ids={"S1"}))

    def test_bad_color_fails(self):
        self.parts["P001"]["color"] = "grey"
        self.assertTrue(C.validate_bom(self.doc))


class OrderContract(unittest.TestCase):
    """Every way to buy a part must be honest about what kind of link it is."""
    def bom(self, order):
        d = load("bom_ok.json"); d["parts"][1]["order"] = order; return d

    GOOD = {"type": "direct", "vendor": "Shop", "sku": "0800103", "url": "https://shop.example/p/1",
            "fit": "Moka Express", "verified": {"status": 200, "sku_found": True, "fit_found": True, "in_stock": True, "checked_at": "2026-11-30T00:00:00Z"}}

    def test_verified_direct_ok(self):
        self.assertEqual(C.validate_bom(self.bom([self.GOOD])), [])

    def test_direct_without_verification_fails(self):
        o = {k: v for k, v in self.GOOD.items() if k != "verified"}
        self.assertTrue(any("verified" in e for e in C.validate_bom(self.bom([o]))))

    def test_direct_whose_page_lacks_the_sku_fails(self):
        o = copy.deepcopy(self.GOOD); o["verified"]["sku_found"] = False
        self.assertTrue(C.validate_bom(self.bom([o])))

    def test_direct_without_confirmed_fit_fails(self):
        o = copy.deepcopy(self.GOOD); o["verified"]["fit_found"] = False
        self.assertTrue(C.validate_bom(self.bom([o])))
        o = copy.deepcopy(self.GOOD); del o["fit"]
        self.assertTrue(C.validate_bom(self.bom([o])))

    def test_search_link_needs_no_verification(self):
        self.assertEqual(C.validate_bom(self.bom([{"type": "search", "vendor": "X", "sku": "a", "url": "https://x.example/?q=a"}])), [])

    def test_phone_needs_tel_and_source(self):
        ok = {"type": "phone", "vendor": "Wilton", "sku": "550P-08", "tel": "+18002746848", "source": "S1#p1"}
        self.assertEqual(C.validate_bom(self.bom([ok])), [])
        self.assertTrue(C.validate_bom(self.bom([{**ok, "tel": "call us"}])))
        self.assertTrue(C.validate_bom(self.bom([{k: v for k, v in ok.items() if k != "source"}])))

    def test_non_https_and_javascript_urls_fail(self):
        for u in ("javascript:alert(1)", "http://x.example", "data:text/html,x"):
            self.assertTrue(C.validate_bom(self.bom([{"type": "search", "vendor": "X", "sku": "a", "url": u}])), u)

    def test_unknown_type_fails(self):
        self.assertTrue(C.validate_bom(self.bom([{"type": "magic", "vendor": "X", "url": "https://x.example"}])))


class SourcesContract(unittest.TestCase):
    OK = {"schema": "teardown3d.sources/1", "sources": [{"id": "S1", "url": "https://a.example/m.pdf", "title": "m",
          "intent": "service_manual", "query_id": "Q001", "sha256": "0" * 64, "path": "files/x.pdf", "mime": "application/pdf",
          "pages": 4, "relevance": 0.9, "fetched_at": "2026-11-30T00:00:00Z"}]}

    def test_valid(self):
        self.assertEqual(C.validate_sources(self.OK), [])

    def test_bad_hash_and_path_escape_fail(self):
        for k, v in (("sha256", "xyz"), ("path", "../../etc/passwd"), ("path", "/abs"), ("relevance", 2)):
            d = copy.deepcopy(self.OK); d["sources"][0][k] = v
            self.assertTrue(C.validate_sources(d), (k, v))


class GeometryContract(unittest.TestCase):
    def geo(self, **kw):
        p = {"glb": None, "step": "parts/P001.step", "tier": "B_parametric", "bbox_mm": [36, 36, 55], "volume_mm3": 5e4,
             "valid_solid": True, "script": "parts.py", "generator": None}
        q = {**p, "bbox_mm": [7, 7, 12], "step": "parts/P002.step"}
        return {"schema": "teardown3d.geometry/1", "parts": {"P001": {**p, **kw}, "P002": q}}

    def test_valid(self):
        self.assertEqual(C.validate_geometry(self.geo(), load("bom_ok.json")), [])

    def test_missing_part_fails(self):
        g = self.geo(); del g["parts"]["P002"]
        self.assertTrue(any("P002" in e for e in C.validate_geometry(g, load("bom_ok.json"))))

    def test_invalid_solid_fails(self):
        self.assertTrue(C.validate_geometry(self.geo(valid_solid=False), load("bom_ok.json")))

    def test_bbox_off_by_20pct_fails(self):
        self.assertTrue(C.validate_geometry(self.geo(bbox_mm=[44, 36, 55]), load("bom_ok.json")))

    def test_bbox_compare_ignores_axis_order(self):
        self.assertEqual(C.validate_geometry(self.geo(bbox_mm=[55, 36, 36]), load("bom_ok.json")), [])

    def test_placeholder_allowed_wider_tolerance(self):
        self.assertEqual(C.validate_geometry(self.geo(tier="D_placeholder", bbox_mm=[44, 36, 55]), load("bom_ok.json")), [])

    # solid count (optional field: older geometry.json without it stays valid)
    def test_one_solid_ok(self):
        self.assertEqual(C.validate_geometry(self.geo(solids=1), load("bom_ok.json")), [])

    def test_several_solids_without_allowance_fails_and_names_qty(self):
        e = C.validate_geometry(self.geo(solids=3), load("bom_ok.json"))
        self.assertTrue(any("P001" in x and "3 solids" in x and "qty" in x for x in e), e)

    def test_several_solids_with_reason_ok(self):
        self.assertEqual(C.validate_geometry(self.geo(solids=2, multi_solid="two-piece clamp, sold as one part"), load("bom_ok.json")), [])

    def test_blank_reason_does_not_allow(self):
        self.assertTrue(C.validate_geometry(self.geo(solids=2, multi_solid="  "), load("bom_ok.json")))

    def test_bad_solid_count_fails(self):
        for n in (0, -1, 1.5, "1", True):
            self.assertTrue(C.validate_geometry(self.geo(solids=n), load("bom_ok.json")), n)

    def test_near_zero_volume_fails(self):
        for v in (0, 1e-4, -5):
            e = C.validate_geometry(self.geo(volume_mm3=v), load("bom_ok.json"))
            self.assertTrue(any("volume" in x for x in e), (v, e))

    def test_null_volume_still_ok(self):  # tier C meshes have no volume
        self.assertEqual(C.validate_geometry(self.geo(volume_mm3=None), load("bom_ok.json")), [])


class AssemblyContract(unittest.TestCase):
    def asm(self):
        def i(part): return {"part": part, "position": [0, 0, 0], "rotation": [0, 0, 0],
                             "explode": {"vector": [0, 0, 1], "distance": 10, "order": 0}}
        return {"schema": "teardown3d.assembly/1", "glb": "assembly.glb", "step": "assembly.step",
                "instances": {"P001_1": i("P001"), **{f"P002_{n}": i("P002") for n in range(1, 5)}}}

    def test_valid(self):
        self.assertEqual(C.validate_assembly(self.asm(), load("bom_ok.json")), [])

    def test_instance_count_must_equal_qty(self):
        a = self.asm(); del a["instances"]["P002_4"]
        self.assertTrue(any("P002" in e for e in C.validate_assembly(a, load("bom_ok.json"))))

    def test_vector_must_be_unit(self):
        a = self.asm(); a["instances"]["P001_1"]["explode"]["vector"] = [0, 0, 2]
        self.assertTrue(C.validate_assembly(a, load("bom_ok.json")))

    def test_node_name_survives_gltf_loader(self):
        a = self.asm(); a["instances"]["P001.1"] = a["instances"].pop("P001_1")
        self.assertTrue(C.validate_assembly(a, load("bom_ok.json")))


if __name__ == "__main__":
    unittest.main()
