import json, sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S), str(S.parents[1] / "shared/lib")]
import extract as X, contracts as C
import order_links as L

ROWS = X.parse_table((S / "fixtures/wilton_table.txt").read_text())

class Table(unittest.TestCase):
    def test_row_count_ignores_prose(self): self.assertEqual(len(ROWS), 5)
    def test_fields(self):
        self.assertEqual(ROWS[2], {"items": ["5"], "name": "Nylon Lock Hex Nut M14", "qty": 1, "part_number": "TS-2342141"})
    def test_missing_part_number_is_null(self): self.assertIsNone(ROWS[1]["part_number"])
    def test_tilde_range(self): self.assertEqual(ROWS[0]["items"], ["1", "2", "3"])
    def test_slash_list(self): self.assertEqual(ROWS[4]["items"], ["21", "22", "24"])
    def test_find_phone(self): self.assertEqual(X.find_phone((S / "fixtures/wilton_table.txt").read_text()), "+18002746848")
    def test_find_phone_replacement_parts_wording(self):
        t = "If you need replacement parts, please call Weber-Stephen Products LLC\nCustomer Service at 1-800-446-1071."
        self.assertEqual(X.find_phone(t), "+18004461071")
    def test_find_phone_ignores_unrelated_numbers(self):
        self.assertIsNone(X.find_phone("For warranty questions call 1-800-555-0100."))

class Fastener(unittest.TestCase):
    def test_metric(self): self.assertEqual(X.parse_fastener("Socket Head Cap Screw M5x10"), ("M5", 10.0))
    def test_nut(self): self.assertEqual(X.parse_fastener("Nylon Lock Hex Nut M14"), ("M14", None))
    def test_not_fastener(self): self.assertIsNone(X.parse_fastener("Moving Body"))

class Build(unittest.TestCase):
    def cur(self):
        return {"product": {"brand": "W", "model": "550P", "name": "vise"}, "defaults": {"color": "#555555", "material": "steel"},
                "table_source": "S1#p1", "parts": [
                 {"id": "P001", "callout": "1", "name": "Rubber Ring", "dims": {"x": 1, "y": 1, "z": 1, "source": "estimate", "confidence": .3}, "sold_in": ["A01"]},
                 {"id": "A01", "callout": "1~3", "kind": "assembly", "name": "Spindle and Handle Assembly, Complete"},
                 {"id": "P005", "callout": "5", "kind": "fastener"}]}
    def test_rows_fill_number_qty_name(self):
        d = X.build_bom(ROWS, self.cur()); p = {q["id"]: q for q in d["parts"]}
        self.assertEqual((p["P005"]["part_number"], p["P005"]["name"], p["P005"]["qty"]), ("TS-2342141", "Nylon Lock Hex Nut M14", 1))
        self.assertEqual(p["P001"]["qty"], 2); self.assertEqual(p["A01"]["part_number"], "28824-001")
        self.assertEqual(p["P005"]["sources"], ["S1#p1"])
    def test_valid(self): self.assertEqual(C.validate_bom(X.build_bom(ROWS, self.cur()), {"S1"}), [])
    def test_unmatched_callouts_reported(self):
        self.assertEqual(X.unmatched(ROWS, self.cur()), ["9/10", "21/22/24"])
    def test_curation_may_not_contradict_table(self):
        c = self.cur(); c["parts"][2]["part_number"] = "WRONG"
        with self.assertRaises(ValueError): X.build_bom(ROWS, c)
    def test_phone_order_added_to_numbered_parts_only(self):
        c = self.cur(); c["phone_order"] = {"vendor": "Wilton", "tel": "+18002746848", "source": "S1#p1"}
        p = {q["id"]: q for q in X.build_bom(ROWS, c)["parts"]}
        self.assertEqual(p["P005"]["order"][0]["sku"], "TS-2342141"); self.assertEqual(p["P001"]["order"], [])

class Links(unittest.TestCase):
    O = {"type": "direct", "vendor": "B", "sku": "0800103", "fit": "Moka Express", "url": "https://b.example/f"}
    def chk(self, page): return L.check({**self.O}, lambda u: page, "T")
    def test_found(self): self.assertTrue(self.chk((200, "SKU 0800103 for Moka  Express"))["verified"]["sku_found"])
    def test_sku_absent_demoted_to_search(self): self.assertEqual(self.chk((200, "other"))["type"], "search")
    def test_sku_inside_longer_number_not_a_match(self): self.assertEqual(self.chk((200, "908001039"))["type"], "search")
    def test_wrong_fit_is_dropped_even_with_the_sku(self): self.assertIsNone(self.chk((200, "SKU 0800103 compatible with Venus - Musa")))
    def test_fit_text_only_in_menu_links_does_not_count(self): self.assertIsNone(self.chk((200, "<nav><a>Moka Express</a></nav> SKU 0800103 for Venus")))
    def test_stock_status(self):
        for t, w in (("schema.org/InStock", True), ("schema.org/OutOfStock", False), ("This product is currently out of stock", False), ("", None)):
            self.assertIs(self.chk((200, "SKU 0800103 for Moka Express " + t))["verified"]["in_stock"], w, t)
    def test_dead_link_dropped(self): self.assertIsNone(self.chk((404, "0800103")))
    def test_blocked_page_is_demoted_not_dropped(self): self.assertEqual(self.chk((403, ""))["type"], "search")
    def test_fetch_error_demoted(self):
        def boom(u): raise OSError("reset")
        self.assertEqual(L.check({**self.O}, boom, "T")["type"], "search")
    def test_phone_untouched(self):
        o = {"type": "phone", "vendor": "W", "tel": "+18002746848", "source": "S1"}; self.assertEqual(L.check(o, None, "T"), o)

class Search(unittest.TestCase):
    def test_numbered_parts_get_a_labelled_search_link(self):
        c = Build().cur(); c["search_order"] = True
        p = {q["id"]: q for q in X.build_bom(ROWS, c)["parts"]}
        o = p["P005"]["order"][-1]; self.assertEqual(o["type"], "search"); self.assertIn("TS-2342141", o["url"]); self.assertNotIn(" ", o["url"])
        self.assertEqual(p["P001"]["order"], [])
    def test_product_orders_are_kept_and_validated(self):
        c = Build().cur(); c["product"]["order"] = [{"type": "direct", "vendor": "x", "sku": "1", "url": "https://x.example"}]
        self.assertTrue(C.validate_bom(X.build_bom(ROWS, c), {"S1"}))


class Sources(unittest.TestCase):
    """load_rows: several table sources, page prefixes, a fit guard, model columns (pure; reader is a fake)."""
    SH = "ACERA Rear Derailleur RD-M360-S (SGS) Silver Version\n" + (S / "fixtures/shimano_ev.txt").read_text()   # whole PDF has the title
    WE = (S / "fixtures/weston_multi.txt").read_text()
    def cur(self, ts, **kw):
        return {"product": {"brand": "Shimano", "model": "RD-M360", "name": "rd"}, "table_source": ts, "parts": [], **kw}
    def test_single_string_source_still_works(self):
        rows, warn = X.load_rows(self.cur("S1"), lambda sid: ("text", self.SH))
        self.assertEqual(len(rows), 8); self.assertEqual(rows[0]["source"], "S1"); self.assertEqual(warn, [])
    def test_page_prefix_keeps_restarting_callouts_apart(self):
        ka = "<p>For Models: KSM150PS</p><p>KitchenAid</p>" + "".join(f"<p>{i}</p><p>970{i}000 Part {i}</p>" for i in range(1, 5))
        c = self.cur([{"id": "S1", "prefix": "B"}, {"id": "S2", "prefix": "M"}], product={"brand": "KitchenAid", "model": "KSM150PS", "name": "m"})
        rows, _ = X.load_rows(c, lambda sid: ("html", ka))
        self.assertIn(["B1"], [r["items"] for r in rows]); self.assertIn(["M4"], [r["items"] for r in rows])
        self.assertEqual({r["source"] for r in rows}, {"S1", "S2"})
    def test_table_from_another_maker_is_refused(self):
        c = self.cur("S3", product={"brand": "Husqvarna", "model": "No. 10", "name": "grinder"})
        rows, warn = X.load_rows(c, lambda sid: ("text", self.WE))
        self.assertEqual(rows, []); self.assertTrue(any("S3" in w and "Husqvarna" in w for w in warn))
    def test_explicit_fit_phrase_and_model_column(self):
        c = self.cur([{"id": "S3", "model": "#10", "fit": "36-1001-W"}], product={"brand": "Weston", "model": "#10", "name": "grinder"})
        rows, _ = X.load_rows(c, lambda sid: ("text", self.WE))
        self.assertEqual({r["part_number"] for r in rows if r["items"] == ["2"]}, {"29-1250"})
    def test_build_bom_matches_prefixed_callouts_and_ignores_dash_space_differences(self):
        rows, _ = X.load_rows(self.cur("S1"), lambda sid: ("text", self.SH))
        c = self.cur("S1"); c["parts"] = [{"id": "P001", "callout": "1", "part_number": "Y5WP98010"}, {"id": "P007", "callout": "7"}]
        p = {q["id"]: q for q in X.build_bom(rows, c)["parts"]}
        self.assertEqual(p["P001"]["part_number"], "Y5WP98010"); self.assertEqual(p["P007"]["part_number"], "Y-5VP98050")
        self.assertEqual(p["P007"]["name"], "Tension & Guide Pulley Set"); self.assertEqual(p["P007"]["sources"], ["S1"])
    def test_expand_keeps_prefix(self):
        self.assertEqual(X.expand("M28"), ["M28"]); self.assertEqual(X.expand("B1~3"), ["B1", "B2", "B3"]); self.assertEqual(X.expand("9/10"), ["9", "10"])
    def test_default_fit_is_the_brand_so_model_wording_may_differ(self):
        c = self.cur("S1", product={"brand": "Shimano", "model": "RD-M360-SGS", "name": "rd"})
        self.assertEqual(len(X.load_rows(c, lambda sid: ("text", self.SH))[0]), 8)
    def test_unmatched_lists_unnumbered_rows_by_part_number(self):
        rows = [{"items": [], "name": "Plate", "qty": None, "part_number": "MG-1018"}, {"items": ["2"], "name": "Knife", "qty": None, "part_number": "X-1"}]
        self.assertEqual(X.unmatched(rows, {"parts": [{"id": "P1", "callout": "2"}]}), ["PN MG-1018"])


class Matching(unittest.TestCase):
    ROWS = [{"items": ["1"], "name": "Housing, White", "qty": None, "part_number": "240291-1", "source": "S4"},
            {"items": ["1"], "name": "Housing, Black", "qty": None, "part_number": "240291-22", "source": "S4"},
            {"items": ["5"], "name": "Motor", "qty": 1, "part_number": "N279939", "source": "S2"}]
    def cur(self, parts, **kw): return {"product": {"brand": "B", "model": "M", "name": "n"}, "table_source": "S4", "parts": parts, **kw}
    def test_several_rows_for_one_callout_are_not_guessed(self):
        got, warn = X.match_rows(self.ROWS, self.cur([{"id": "P1", "callout": "1"}]))
        self.assertNotIn("P1", got); self.assertTrue(any("P1" in w and "2 rows" in w for w in warn))
    def test_variant_phrase_picks_one_row(self):
        got, _ = X.match_rows(self.ROWS, self.cur([{"id": "P1", "callout": "1"}], table_variant="White"))
        self.assertEqual(got["P1"]["part_number"], "240291-1")
    def test_ambiguous_match_never_raises_a_contradiction(self):
        X.build_bom(self.ROWS, self.cur([{"id": "P1", "callout": "1", "part_number": "240291-1"}]))
    def test_parts_sharing_an_assembly_callout_do_not_inherit_its_number(self):
        parts = [{"id": "A05", "callout": "5", "kind": "assembly", "name": "Motor"}, {"id": "P06", "callout": "5", "parent": "A05", "name": "Magnet"},
                 {"id": "P07", "callout": "5", "parent": "A05", "name": "Armature"}]
        p = {q["id"]: q for q in X.build_bom(self.ROWS, self.cur(parts))["parts"]}
        self.assertEqual(p["A05"]["part_number"], "N279939"); self.assertIsNone(p["P06"]["part_number"]); self.assertIsNone(p["P07"]["part_number"])
        self.assertEqual(p["P06"]["name"], "Magnet")
