"""OCR boxes -> layout text that tables.columns() reads (pure: boxes are synthetic, the engine is a fake)."""
import math, sys, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S), str(S.parents[1] / "shared/lib")]
import ocr as O
import tables as T
import extract as X

CW = 10   # synthetic glyph width in px


def box(text, x, y, h=20, score=1.0, w=None, dy=0):
    """An axis-aligned OCR box (quad clockwise from top-left) with its left edge at x and vertical centre at y."""
    w = w or len(text) * CW
    t, b = y - h / 2 + dy, y + h / 2 + dy
    return ([[x, t], [x + w, t], [x + w, b], [x, b]], text, score)


def rotate(boxes, deg, cx=0, cy=0):
    a = math.radians(deg)
    r = lambda p: [cx + (p[0] - cx) * math.cos(a) - (p[1] - cy) * math.sin(a), cy + (p[0] - cx) * math.sin(a) + (p[1] - cy) * math.cos(a)]
    return [([r(p) for p in q], t, s) for q, t, s in boxes]


TABLE = [box("Ref", 100, 100), box("Part No.", 200, 100), box("Description", 400, 100),
         box("1", 100, 130), box("9706619", 200, 130), box("Bowl, 5 Qt.", 400, 130),
         box("2", 100, 160), box("9709923", 200, 160), box("Shield, Pouring", 400, 160),
         box("3", 100, 190), box("9708472", 200, 190), box("Beater, Flat", 400, 190)]
WANT = [(["1"], "9706619", "Bowl, 5 Qt."), (["2"], "9709923", "Shield, Pouring"), (["3"], "9708472", "Beater, Flat")]


def read(text):
    return [(r["items"], r["part_number"], r["name"]) for r in T.columns(text)[0]]


class Layout(unittest.TestCase):
    def test_three_column_table_reads_back(self):
        text = O.layout(TABLE)
        self.assertEqual(read(text), WANT, text)

    def test_header_labels_sit_above_their_values(self):
        lines = O.layout(TABLE).splitlines()
        self.assertEqual(lines[0].index("Part"), lines[1].index("9706619"))
        self.assertEqual(lines[0].index("Description"), lines[1].index("Bowl"))

    def test_input_order_does_not_matter(self):
        self.assertEqual(O.layout(TABLE[::-1]), O.layout(TABLE))

    def test_two_line_header(self):
        bx = [box("Ref", 100, 70), box("Part", 200, 70),
              box("No.", 100, 100), box("No.", 200, 100), box("Description", 400, 100), box("Qty", 600, 100)] + TABLE[3:]
        bx += [box("1", 600, y) for y in (130, 160, 190)]
        rows = T.columns(O.layout(bx))[0]
        self.assertEqual([(r["items"], r["part_number"], r["name"], r["qty"]) for r in rows], [w + (1,) for w in WANT])

    def test_slight_skew_keeps_rows_together(self):
        wide = [(q if q[0][0] < 400 else [[x + 600, y] for x, y in q], t, sc) for q, t, sc in TABLE]   # a page-wide table
        for deg in (-1.2, 1.2):
            text = O.layout(rotate(wide, deg, 100, 100))
            self.assertEqual(read(text), WANT, f"{deg} deg\n{text}")

    def test_cells_of_different_heights_stay_in_one_row(self):
        bx = TABLE[:3]
        for i, (y, it, pn, d) in enumerate(((130, "1", "9706619", "Bowl, 5 Qt."), (165, "2", "9709923", "Shield, Pouring"), (200, "3", "9708472", "Beater, Flat"))):
            bx += [box(it, 100, y, h=30), box(pn, 200, y, h=16, dy=3), box(d, 400, y, h=22, dy=-2)]
        self.assertEqual(read(O.layout(bx)), WANT)

    def test_overlapping_cells_keep_a_gutter(self):
        text = O.layout([box("Ref", 100, 100), box("Description", 130, 100, w=80), box("Part No.", 200, 100)])
        self.assertRegex(text, r"Ref\s{2,}Description\s{2,}Part No\.")

    def test_empty(self):
        self.assertEqual(O.layout([]), "")


class Confidence(unittest.TestCase):
    def test_unsure_number_is_dropped_not_guessed(self):
        bx = list(TABLE); bx[7] = box("9709928", 200, 160, score=O.MIN_SCORE - 0.05)   # a 3 read as 8, engine unsure
        rows = {r["items"][0]: r for r in T.columns(O.layout(bx))[0]}
        self.assertIsNone(rows["2"]["part_number"]); self.assertEqual(rows["1"]["part_number"], "9706619")

    def test_unsure_words_are_kept(self):
        bx = list(TABLE); bx[8] = box("Shield, Pouring", 400, 160, score=0.6)
        self.assertIn("Shield, Pouring", O.layout(bx))

    def test_dropped_boxes_are_counted(self):
        bx = list(TABLE); bx[7] = box("9709928", 200, 160, score=0.5)
        text, dropped = O.layout(bx, report=True)
        self.assertEqual(dropped, ["9709928"])


class Seam(unittest.TestCase):
    def test_ocr_layout_uses_the_given_engine(self):
        seen = []
        def fake(path):
            seen.append(path); return TABLE
        self.assertEqual(read(O.ocr_layout("p.png", engine=fake)), WANT); self.assertEqual(seen, ["p.png"])

    def test_no_engine_means_none(self):
        self.assertIsNone(O.ocr_layout("p.png", engine=False))


class Reader(unittest.TestCase):
    """extract.make_reader: images go through OCR when an engine exists, otherwise ("none", "")."""
    def setUp(self):
        import tempfile
        self.d = Path(tempfile.mkdtemp())
        for n in ("a.png", "b.jpg", "c.webp", "d.txt"):
            (self.d / n).write_text("x")
        self.by = {f"S{i}": {"id": f"S{i}", "path": n} for i, n in enumerate(("a.png", "b.jpg", "c.webp", "d.txt"))}

    def test_images_are_ocrd(self):
        texts = {}
        rd = X.make_reader(self.d, self.by, texts, engine=lambda p: TABLE)
        for sid in ("S0", "S1", "S2"):
            kind, text = rd(sid)
            self.assertEqual(kind, "text"); self.assertEqual(read(text), WANT)
        self.assertIn("S0", texts)
        self.assertEqual(rd("S3")[0], "text")

    def test_without_engine_images_still_need_ocr(self):
        rd = X.make_reader(self.d, self.by, {}, engine=False)
        self.assertEqual(rd("S0"), ("none", ""))
        cur = {"product": {"brand": "B", "model": "M"}, "table_source": "S0", "parts": []}
        rows, warn = X.load_rows(cur, rd)
        self.assertEqual(rows, []); self.assertTrue(any("OCR" in w for w in warn))


OCR_ROWS = [{"items": ["B3"], "name": "Beater, Flat", "qty": None, "part_number": "9708478", "source": "S6"}]   # 2 misread as 8


class Safety(unittest.TestCase):
    """An OCR misread must never silently replace a hand-typed number."""
    def cur(self, **p):
        return {"product": {"brand": "KitchenAid", "model": "KSM150PS", "name": "m"}, "table_source": "S6",
                "parts": [{"id": "P008", "callout": "B3", "name": "Flat beater", **p}]}

    def test_misread_digit_against_hand_typed_number_stops_the_build(self):
        with self.assertRaises(ValueError) as e:
            X.build_bom(OCR_ROWS, self.cur(part_number="9708472"))
        self.assertIn("9708472", str(e.exception))

    def test_override_keeps_the_hand_typed_number(self):
        p = X.build_bom(OCR_ROWS, self.cur(part_number="9708472", override=True))["parts"][0]
        self.assertEqual(p["part_number"], "9708472")

    def test_ocr_and_html_disagreeing_fill_nothing(self):
        html = {"items": ["B3"], "name": "Beater, Flat", "qty": None, "part_number": "9708472", "source": "S1"}
        got, warn = X.match_rows(OCR_ROWS + [html], self.cur())
        self.assertNotIn("P008", got); self.assertTrue(warn)
        self.assertIsNone(X.build_bom(OCR_ROWS + [html], self.cur())["parts"][0]["part_number"])

    def test_ocr_and_html_agreeing_fill_the_number(self):
        html = dict(OCR_ROWS[0], part_number="9708478", source="S1")
        self.assertEqual(X.match_rows(OCR_ROWS + [html], self.cur())[0]["P008"]["part_number"], "9708478")


if __name__ == "__main__":
    unittest.main()
