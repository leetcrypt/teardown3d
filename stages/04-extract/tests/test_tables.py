"""Parts-table readers against real layouts seen in the trials (fixtures are verbatim excerpts)."""
import sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S))
import tables as T

F = lambda n: (S / "fixtures" / n).read_text()


def by_item(rows):
    return {"/".join(r["items"]): r for r in rows}


class Columns(unittest.TestCase):
    def test_wilton_layout_still_reads(self):
        rows, warn = T.columns(F("wilton_table.txt"))
        self.assertEqual(len(rows), 5); self.assertEqual(warn, [])
        self.assertEqual(rows[2], {"items": ["5"], "name": "Nylon Lock Hex Nut M14", "qty": 1, "part_number": "TS-2342141"})
        self.assertIsNone(rows[1]["part_number"]); self.assertEqual(rows[1]["qty"], 2)
        self.assertEqual(rows[0]["items"], ["1", "2", "3"]); self.assertEqual(rows[4]["items"], ["21", "22", "24"])
        self.assertEqual(rows[4]["name"], "Locking Nut Assembly (set of 2)")

    def test_shimano_two_line_header_no_qty_codes_with_spaces(self):
        rows, warn = T.columns(F("shimano_ev.txt"))
        self.assertEqual([r["items"] for r in rows], [[str(i)] for i in range(1, 9)])
        r = by_item(rows)
        self.assertEqual(r["1"]["part_number"], "Y-5WP98010"); self.assertEqual(r["1"]["name"], "B-Axle Assembly")
        self.assertEqual(r["6"]["name"], "Pulley Bolt (M5 x 13.95) 2 pcs."); self.assertIsNone(r["6"]["qty"])
        self.assertEqual(r["2"]["name"], "B-Tension Adjusting Screw (M4 x 12)")   # interchangeability marks not glued on

    def test_ocr_header_label_centred_on_the_first_of_two_header_lines(self):
        # RapidOCR at 300 dpi: DESCRIPTION spans both header lines in print, so OCR puts it on the first one and
        # "NO. / CODE NO." land on the line below (stages/04-extract/ocr.py layout of Shimano EV-RD-M360 p1)
        rows, warn = T.columns(F("shimano_ocr.txt"))
        self.assertEqual([r["items"] for r in rows], [[str(i)] for i in range(1, 9)])
        r = by_item(rows)
        self.assertEqual(r["1"]["part_number"], "Y-5WP98010"); self.assertEqual(r["5"]["part_number"], "Y-5WG98010")
        self.assertEqual(r["8"]["name"], "Inner Plate"); self.assertEqual(r["2"]["name"], "B-Tension Adjusting Screw (M4 x 12)")

    def test_shimano_footer_prose_is_not_a_row(self):
        rows, _ = T.columns(F("shimano_ev.txt"))
        self.assertFalse(any("Same parts" in r["name"] or r["part_number"] == "0802-2808" for r in rows))

    def test_multi_model_table_needs_a_model(self):
        rows, warn = T.columns(F("weston_multi.txt"))
        self.assertTrue(rows); self.assertTrue(all(r["part_number"] is None for r in rows))
        self.assertTrue(any("model" in w for w in warn))

    def test_multi_model_table_picks_the_named_column(self):
        r = by_item(T.columns(F("weston_multi.txt"), model="#10")[0])
        self.assertEqual(r["2"]["part_number"], "29-1250"); self.assertEqual(r["2"]["name"], "Knife")
        self.assertEqual(r["5"]["part_number"], "36-1006"); self.assertEqual(r["16"]["part_number"], "36-1011")
        self.assertEqual(r["13"]["name"], "3 Stuffing Funnels"); self.assertIsNone(r["13"]["part_number"])
        self.assertEqual(by_item(T.columns(F("weston_multi.txt"), model="36-2201-W")[0])["6"]["part_number"], None)  # N/A

    def test_multi_model_ignores_the_recipe_column_bleeding_in_from_the_left(self):
        rows, _ = T.columns(F("weston_multi.txt"), model="#10")
        self.assertEqual(sorted(int(r["items"][0]) for r in rows), [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16])

    def test_winco_unnumbered_variant_rows_are_kept_without_guessing_the_item(self):
        rows, _ = T.columns(F("winco_noqty.txt"))
        pn = {r["part_number"]: r for r in rows}
        self.assertEqual(len(rows), 7)
        self.assertEqual(pn["MG-10316"]["items"], ["1"]); self.assertEqual(pn["MG-1018"]["items"], [])
        self.assertEqual(pn["MG-10K"]["name"], "Grinder Knife")
        self.assertFalse(any("wincous" in r["name"] for r in rows))



SEARS = """<html><nav><a>Parts</a><a>DCD771C2</a><a>Help</a></nav><ul>
<li><button>#6 Drill diagram</button><h3><a>DeWalt Transmission</a></h3><div><p>Part #N279940</p><p>The manufacturer no longer makes this part, and there&#x27;s no substitute part</p></div></li>
<li><button>#5 Drill diagram</button><h3><a>DeWalt Motor</a></h3><div><p>Part #N279939</p></div></li>
<li><button>#NI Drill diagram</button><h3><a>Bag</a></h3><div><p>Part #N294699</p></div></li>
<li><button>#8 Drill diagram</button><h3><a>Detent</a></h3><div><p>Part #326467-00</p></div></li>
</ul><footer><p>Call 1-800-252-4011</p></footer></html>"""

KITCHENAID = """<div><p><b>Illus. Part</b></p> <p><b>No. No. DESCRIPTION</b></p> <p>1</p> <p>Literature Parts</p>
<p>9709785 Use &amp; Care Guide<br/>8212010 Repair Parts List</p> <p>2</p> <p>9709923 Shield, Pouring</p> <p>3</p>
<p>Beater, Flat</p> <p>9708472 White, Coated</p> <p>4</p> <p>9706619 Bowl, 5 Qt.</p></div>"""

SJS = """<div><div>Associated Components</div><div><div>Part Number</div><div>Description</div><div>Availability</div><div>&nbsp;</div></div>
<div><div><div>Y5WP98010</div><div>B-Axle Assembly</div><div>Discontinued</div><div></div></div>
<div><div>Y5T822000</div><div>B-Tension Adjusting Screw (M4 x 12)</div><div>Discontinued</div><div></div></div>
<div><div>Y5VP98050</div><div>Tension &amp; Guide Pulley Set</div><div>In stock</div><div></div></div></div></div>"""

CELLS = """<table><tr><th>Ref</th><th>Description</th><th>Part No.</th></tr>
<tr><td>1</td><td>Front Ring Nut</td><td>36-1002</td></tr><tr><td>2</td><td>Knife</td><td>29-1250</td></tr>
<tr><td>3</td><td>Auger Pin</td><td>36-1004</td></tr></table>"""


class Flow(unittest.TestCase):
    def test_html_lines(self):
        self.assertEqual(T.html_lines("<p>a &amp; b</p><script>x()</script><div>c<br>d</div>"), ["a & b", "c", "d"])

    def test_sears_item_name_then_part_number(self):
        r = {x["part_number"]: x for x in T.flow(T.html_lines(SEARS))[0]}
        self.assertEqual(r["N279939"], {"items": ["5"], "name": "DeWalt Motor", "qty": None, "part_number": "N279939"})
        self.assertEqual(r["N294699"]["items"], []); self.assertEqual(r["326467-00"]["name"], "Detent")
        self.assertNotIn("DCD771C2", r)

    def test_kitchenaid_illus_number_then_number_description_lines(self):
        r = {x["part_number"]: x for x in T.flow(T.html_lines(KITCHENAID))[0]}
        self.assertEqual(r["9709923"]["items"], ["2"]); self.assertEqual(r["9709923"]["name"], "Shield, Pouring")
        self.assertEqual(r["9708472"]["name"], "Beater, Flat — White, Coated"); self.assertEqual(r["8212010"]["items"], ["1"])

    def test_shop_list_code_then_description_without_items(self):
        rows = T.flow(T.html_lines(SJS))[0]
        self.assertEqual([(x["part_number"], x["name"], x["items"]) for x in rows],
                         [("Y5WP98010", "B-Axle Assembly", []), ("Y5T822000", "B-Tension Adjusting Screw (M4 x 12)", []),
                          ("Y5VP98050", "Tension & Guide Pulley Set", [])])

    def test_html_table_cells_one_per_line(self):
        rows = T.flow(T.html_lines(CELLS))[0]
        self.assertEqual([(x["items"], x["name"], x["part_number"]) for x in rows],
                         [(["1"], "Front Ring Nut", "36-1002"), (["2"], "Knife", "29-1250"), (["3"], "Auger Pin", "36-1004")])

    def test_lone_codes_in_page_chrome_are_not_rows(self):
        self.assertEqual(T.flow(T.html_lines("<p>Model KSM150PS</p><p>Shop now</p><p>Item 12345</p><p>Contact us</p>"))[0], [])


class Numbers(unittest.TestCase):
    def test_same_number_ignores_case_spaces_and_dashes(self):
        self.assertTrue(T.same_pn("Y5WP98010", "Y-5WP 98010")); self.assertFalse(T.same_pn("Y5WP98010", "Y5WP98020"))

    def test_fit_guard(self):
        self.assertTrue(T.fits("EV-RD-M360-2808 ... RD-M360-S (SGS)", "RD-M360"))
        self.assertTrue(T.fits("For Models: KSM150PS_ _0", "KSM150PS"))
        self.assertFalse(T.fits("Weston #10 Model No. 36-1001-W", "Husqvarna No. 10"))


if __name__ == "__main__":
    unittest.main()


class Strict(unittest.TestCase):
    def test_codes_with_words_glued_on_are_not_codes(self):
        self.assertFalse(T.is_code("9706630Black/Silver")); self.assertTrue(T.is_code("W10121193")); self.assertTrue(T.is_code("Y-5WP 98010"))
    def test_unicode_minus_is_a_hyphen(self):
        rows = T.flow(T.html_lines("<p>1</p><p>240291−1 Housing</p><p>2</p><p>240253−1 Cover</p><p>3</p><p>9706630 Band</p>"))[0]
        self.assertEqual([r["part_number"] for r in rows], ["240291-1", "240253-1", "9706630"])


class CustomElements(unittest.TestCase):
    def test_svg_icon_custom_element_does_not_swallow_the_table(self):
        doc = ('<div><svg-icon name="cart"></svg-icon></div><table><tr><th>Ref</th><th>Description</th><th>Part No.</th></tr>'
               '<tr><td>1</td><td>Lid</td><td>63052</td></tr><tr><td>2</td><td>Bowl</td><td>63053</td></tr>'
               '<tr><td>3</td><td>Leg</td><td>63054</td></tr></table><svg><path d="M0"/></svg>')
        self.assertIn("Lid", T.html_lines(doc))
        self.assertEqual([r["part_number"] for r in T.flow(T.html_lines(doc))[0]], ["63052", "63053", "63054"])
        self.assertNotIn("M0", " ".join(T.html_lines(doc)))   # real <svg> still stripped
