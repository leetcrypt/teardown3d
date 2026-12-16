"""Real-browser smoke over every built run (gpu-host venv). Software GL only: GPU WebGL headless wedged the card on 2026-10-14."""
import json, math, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
RUNS = sorted(p for p in (ROOT / "runs").glob("*/07-viewer/viewer.html")) if (ROOT / "runs").exists() else []
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
try: import trimesh
except ImportError: trimesh = None
ARGS = ["--use-angle=swiftshader", "--use-gl=angle", "--enable-unsafe-swiftshader", "--disable-gpu-compositing", "--ignore-gpu-blocklist"]

class Browser:
    F = None
    @classmethod
    def setUpClass(c):
        c.pw = sync_playwright().start(); c.br = c.pw.chromium.launch(args=ARGS, executable_path="/usr/sbin/chromium-browser")
    @classmethod
    def tearDownClass(c): c.br.close(); c.pw.stop()
    def open(self, f, w=1280, h=800):
        pg = self.br.new_page(viewport={"width": w, "height": h}); self.errs, self.net = [], []
        pg.on("console", lambda m: self.errs.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.on("request", lambda r: self.net.append(r.url) if r.url.startswith("http") else None)
        pg.goto(f.as_uri()); pg.wait_for_function("window.__t3d && window.__t3d.ready", timeout=60000); return pg
    def each(self):
        run = self.F.parents[1]
        return [(self.F, json.loads((run / "06-assemble/assembly.json").read_text()), json.loads((run / "04-extract/parts.json").read_text()))]
    def test_loads_clean_offline_with_every_instance(self):
        for f, a, _ in self.each():
            pg = self.open(f); self.assertEqual(sorted(pg.evaluate("__t3d.ids()")), sorted(a["instances"])); self.assertEqual(self.errs, []); self.assertEqual(self.net, []); pg.close()
    def test_something_is_actually_drawn(self):
        for f, _, _ in self.each():
            pg = self.open(f); n = pg.evaluate("__t3d.pixels()"); self.assertGreater(n, 0.03); self.assertLess(n, .95); pg.close()
    def test_full_explode_matches_plan(self):
        for f, a, _ in self.each():
            pg = self.open(f); p0 = pg.evaluate("__t3d.positions()"); pg.evaluate("__t3d.setExplode(1)"); p1 = pg.evaluate("__t3d.positions()")
            def want(k):
                e = a["instances"][k]["explode"]; b = want(e["follow"]) if e.get("follow") else [0, 0, 0]
                return [x + v * e["distance"] for x, v in zip(b, e["vector"])]
            for k in a["instances"]:
                for g0, g1, w in zip(p0[k], p1[k], want(k)): self.assertAlmostEqual(g1 - g0, w, delta=max(.5, abs(w) * .01), msg=k)
            pg.evaluate("__t3d.setExplode(0)"); p2 = pg.evaluate("__t3d.positions()")
            for k in p0: self.assertLess(math.dist(p0[k], p2[k]), .01)
            pg.close()
    def test_assembled_extent_matches_cad(self):
        # The viewer must show the CAD at true size (glb is metres, viewer mm). The 40 mm floor and 3 m ceiling only
        # catch unit mistakes; real size limits come from the CAD, not a per-product guess (Weber kettle is 1001 mm).
        for f, _, _ in self.each():
            pg = self.open(f); s = sorted(pg.evaluate("__t3d.size()")); pg.close()
            self.assertGreater(s[-1], 40); self.assertLess(s[-1], 3000)
            if trimesh is None: continue
            cad = sorted(float(x) * 1000 for x in trimesh.load(f.parents[1] / "06-assemble/assembly.glb").extents)
            for v, w in zip(s, cad): self.assertAlmostEqual(v, w, delta=max(1.0, w * .01), msg=(s, cad))
    def test_badges_never_show_internal_ids(self):
        # A part with no number on the diagram gets a letter, never its internal id (P008, A01), same in labels and list.
        for f, _, b in self.each():
            pg = self.open(f)
            lab = pg.evaluate("[...document.querySelectorAll('.lb b')].map(x => x.textContent)")
            lst = pg.evaluate("[...document.querySelectorAll('.it i')].map(x => x.textContent)")
            ids = {p["id"] for p in b["parts"]}
            for t in lab + lst: self.assertNotIn(t, ids)
            want = {p["id"]: p["callout"] for p in b["parts"] if p.get("callout")}
            tags = pg.evaluate("Object.fromEntries(Object.keys(__t3d.tags()).map(k => [k, __t3d.tags()[k]]))")
            for k, c in want.items(): self.assertEqual(tags[k], c)
            free = [tags[p["id"]] for p in b["parts"] if not p.get("callout")]
            self.assertEqual(len(free), len(set(free))); self.assertTrue(all(t.isalpha() and t.islower() for t in free), free)
            pg.close()
    def test_modes_change_the_picture(self):
        for f, _, _ in self.each():
            pg = self.open(f); seen = set()
            for m in ("solid", "xray", "section", "drawing"):
                pg.evaluate(f"__t3d.setMode('{m}')"); seen.add(pg.evaluate("__t3d.hash()"))
            self.assertEqual(len(seen), 4); self.assertEqual(self.errs, []); pg.close()
    def test_click_row_shows_number_and_order_links(self):
        for f, _, b in self.each():
            pg = self.open(f)
            for p in b["parts"]:
                pg.evaluate(f"__t3d.select('{p['id']}')"); card = pg.locator("#card"); txt = card.inner_text()
                self.assertIn(p["name"], txt)
                if p["part_number"]: self.assertIn(p["part_number"], txt)
                hrefs = card.locator("a").evaluate_all("x => x.map(a => a.getAttribute('href'))")
                for o in p["order"]: self.assertIn(("tel:" + o["tel"]) if o["type"] == "phone" else o["url"], hrefs)
            pg.close()
    def test_labels_do_not_overlap_and_stay_on_screen(self):
        for f, _, _ in self.each():
            for w, h in ((1280, 800), (412, 915)):
                pg = self.open(f, w, h)
                for t in (0, 1):
                    pg.evaluate(f"__t3d.setExplode({t})"); r = pg.evaluate("__t3d.labelRects()"); self.assertTrue(r)
                    for i, a in enumerate(r):
                        self.assertTrue(a[0] >= -1 and a[1] >= -1 and a[2] <= w + 1 and a[3] <= h + 1, (w, t, a))
                        for c in r[i + 1:]: self.assertFalse(a[0] < c[2] - 1 and c[0] < a[2] - 1 and a[1] < c[3] - 1 and c[1] < a[3] - 1, (w, t, a, c))
                pg.close()
    # A badge is a pill that grows with its callout ("M28", "866", "13, 22", "21/22/24"): its text is never clipped,
    # in the on-model labels or in the parts list, and it never sticks out of its label chip.
    CLIPPED = """() => [...document.querySelectorAll('.lb b, .it i')].filter(e => e.offsetParent).flatMap(e => {
        const r = e.getBoundingClientRect(), p = e.parentElement.getBoundingClientRect(), bad = [];
        if (e.scrollWidth > e.clientWidth) bad.push('clipped'); if (r.width < e.textContent.length * 5) bad.push('narrow');
        if (e.tagName === 'B' && (r.left < p.left - .5 || r.right > p.right + .5)) bad.push('sticks out');
        return bad.length ? [[e.textContent, bad.join(','), Math.round(r.width)]] : []; })"""
    def test_badges_are_never_clipped(self):
        for f, _, _ in self.each():
            for w, h in ((1280, 800), (412, 915)):
                pg = self.open(f, w, h)
                for t in (0, 1):
                    pg.evaluate(f"__t3d.setExplode({t})"); pg.evaluate("__t3d.labelRects()")
                    self.assertEqual(pg.evaluate(self.CLIPPED), [], (w, t))
                pg.close()
    def test_model_is_not_hidden_behind_the_toolbar_or_title(self):
        for f, _, _ in self.each():
            for w, h in ((1280, 800), (412, 915)):
                pg = self.open(f, w, h)
                for t in (0, 1):
                    pg.evaluate(f"__t3d.setExplode({t})"); r = pg.evaluate("__t3d.modelRect()"); bar = pg.evaluate("(b=>b.top)(document.querySelector('#bar').getBoundingClientRect())")
                    sw = pg.evaluate("document.querySelector('#stage').clientWidth")
                    self.assertLess(r[3], bar + 2, (w, t)); self.assertGreater(r[1], 20, (w, t)); self.assertGreater(r[0], -2); self.assertLess(r[2], sw + 2)
                    # nor behind the label columns: the model sits in the window between them (Husqvarna ring nut, 2026-12-03)
                    lr = pg.evaluate("__t3d.labelRects()")
                    left = max([a[2] for a in lr if a[0] + a[2] < sw], default=0); right = min([a[0] for a in lr if a[0] + a[2] >= sw], default=sw)
                    self.assertGreater(r[0], left - 2, (w, t, r, left)); self.assertLess(r[2], right + 2, (w, t, r, right))
                pg.close()
    def test_play_button_keeps_the_model_in_view(self):
        # The Explode / Assemble button (not only setExplode) must end with the whole model framed.
        for f, _, _ in self.each():
            for w, h in ((1280, 800), (412, 915)):
                pg = self.open(f, w, h); pg.emulate_media(reduced_motion="reduce")
                for _ in (1, 0):
                    pg.click("#play"); r = pg.evaluate("__t3d.modelRect()"); bar = pg.evaluate("document.querySelector('#bar').getBoundingClientRect().top")
                    sw = pg.evaluate("document.querySelector('#stage').clientWidth")
                    self.assertTrue(r[0] > -2 and r[2] < sw + 2 and r[1] > 20 and r[3] < bar + 2, (w, r))
                pg.close()
    def test_default_section_cuts_through_the_axis(self):
        for f, _, _ in self.each():
            pg = self.open(f); pg.evaluate("__t3d.setMode('section')"); self.assertAlmostEqual(pg.evaluate("__t3d.planeAt()"), 0, delta=.5); pg.close()
    def test_phone_layout_has_no_sideways_scroll(self):
        for f, _, _ in self.each():
            pg = self.open(f, 412, 915); self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 412); pg.close()


for _f in RUNS if sync_playwright else []:
    _n = "Test_" + _f.parents[1].name.replace("-", "_")
    globals()[_n] = type(_n, (Browser, unittest.TestCase), {"F": _f})
