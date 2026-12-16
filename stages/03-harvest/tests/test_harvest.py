import sys, tempfile, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S), str(S.parents[1] / "shared/lib")]
import harvest as H, contracts as C

PDF, HTML = b"%PDF-1.4 x", b"<!DOCTYPE html><title>denied</title>"
IDENT = {"brand": "Wilton", "model": "550P", "model_candidates": []}

class Clock:
    def __init__(s): s.t = 0.0
    def now(s): return s.t
    def sleep(s, d): s.t += d

class Fake:
    def __init__(s, pages): s.pages, s.calls = pages, []
    def get(s, url):
        s.calls.append(url); r = s.pages.get(url, (404, "", b""))
        return r.pop(0) if isinstance(r, list) else r

def hit(url, title="Wilton 550P parts", intent="parts_diagram"): return {"url": url, "title": title, "intent": intent, "query_id": "Q001"}

class T(unittest.TestCase):
    def go(self, hits, pages):
        self.f, self.c = Fake(pages), Clock(); self.d = Path(tempfile.mkdtemp())
        return H.harvest(hits, IDENT, self.f, self.d, self.c)
    def test_manual_outranks_forum(self):
        self.assertGreater(H.score(hit("https://www.manualslib.com/Wilton-550P.pdf"), IDENT), H.score(hit("https://forum.example/t/1", "nice vise"), IDENT))
    def test_valid_output_and_file_saved(self):
        doc, log = self.go([hit("https://a.example/m.pdf")], {"https://a.example/m.pdf": (200, "application/pdf", PDF)})
        self.assertEqual(C.validate_sources(doc), []); self.assertTrue((self.d / doc["sources"][0]["path"]).exists())
    def test_html_posing_as_pdf_rejected(self):
        doc, log = self.go([hit("https://a.example/m.pdf")], {"https://a.example/m.pdf": (200, "application/pdf", HTML)})
        self.assertEqual(doc["sources"], []); self.assertIn("html", log[0])
    def test_robots_disallow_skipped(self):
        doc, log = self.go([hit("https://a.example/x/m.pdf")], {"https://a.example/robots.txt": (200, "text/plain", b"User-agent: *\nDisallow: /x/"), "https://a.example/x/m.pdf": (200, "", PDF)})
        self.assertEqual(doc["sources"], []); self.assertNotIn("https://a.example/x/m.pdf", self.f.calls)
    def test_same_bytes_two_urls_one_file(self):
        doc, _ = self.go([hit("https://a.example/1.pdf"), hit("https://b.example/2.pdf")], {"https://a.example/1.pdf": (200, "", PDF), "https://b.example/2.pdf": (200, "", PDF)})
        self.assertEqual(len(doc["sources"]), 2); self.assertEqual(len(list((self.d / "files").iterdir())), 1)
    def test_429_backs_off_then_gives_up(self):
        doc, log = self.go([hit("https://a.example/m.pdf")], {"https://a.example/m.pdf": (429, "", b"")})
        self.assertEqual(doc["sources"], []); self.assertEqual(self.f.calls.count("https://a.example/m.pdf"), 3); self.assertGreater(self.c.t, 5)
    def test_rate_limit_per_host(self):
        u = [f"https://a.example/{i}.pdf" for i in range(3)]
        self.go([hit(x) for x in u], {x: (200, "", PDF + x.encode()) for x in u}); self.assertGreaterEqual(self.c.t, 2)
    def test_robots_crawl_delay_is_honoured(self):
        u = [f"https://a.example/{i}.pdf" for i in range(3)]
        pages = {x: (200, "", PDF + x.encode()) for x in u}
        pages["https://a.example/robots.txt"] = (200, "text/plain", b"User-agent: *\nAllow: /\nCrawl-delay: 5")
        self.go([hit(x) for x in u], pages); self.assertGreaterEqual(self.c.t, 10)
    def test_non_https_and_private_hosts_refused(self):
        for u in ("http://a.example/m.pdf", "https://127.0.0.1/m.pdf", "https://localhost/m", "https://100.64.0.1/m", "file:///etc/passwd"):
            doc, log = self.go([hit(u)], {u: (200, "", PDF)}); self.assertEqual(doc["sources"], [], u); self.assertNotIn(u, self.f.calls)
    def test_sniff(self):
        for b, e in ((PDF, "pdf"), (b"\xff\xd8\xff\xe0", "jpg"), (b"\x89PNG\r\n\x1a\n", "png"), (b"ISO-10303-21;", "step"), (b"RIFF1234WEBP", "webp"), (HTML, "html"), (b"\x00\x01", None)):
            self.assertEqual(H.sniff(b), e)
    def test_sniff_html_starting_with_comment_or_title(self):
        for b in (b"<title>Blood & Gore</title><body>", b"\n<!-- generated -->\n<!DOCTYPE html><html>", b"<!-- a --><!-- b -->\n<html>"):
            self.assertEqual(H.sniff(b), "html", b)
        self.assertIsNone(H.sniff(b"<!-- only a comment, then binary \x00\x01"))
    def test_html_accepted_only_when_recorded_as_page(self):
        pg = {"https://a.example/p": (200, "text/html", HTML)}
        doc, _ = self.go([{**hit("https://a.example/p"), "as": "page"}], pg); self.assertTrue(doc["sources"][0]["path"].endswith(".html"))
        doc, _ = self.go([hit("https://a.example/p")], pg); self.assertEqual(doc["sources"], [])


GRINDER = {"brand": "Husqvarna", "model": "No. 10", "model_candidates": ["nr 10", "#10"]}
THIN = b"<!DOCTYPE html><html><head><script>var big=1;</script></head><body><nav>Home</nav><div id=\"app\"></div></body></html>"
RICH = b"<!DOCTYPE html><html><body>" + b"".join(b"<p>Part 6%04d cooking grate stainless steel replacement</p>" % i for i in range(80)) + b"</body></html>"
RENDERED = b"<html><body>" + b"".join(b"<li>7%03d One-Touch part</li>" % i for i in range(40)) + b"</body></html>"


class Relevance(unittest.TestCase):
    """Blind trial: other makers' #10 grinder manuals scored 0.85 vs the Husqvarna sources' 0.70."""
    own = hit("https://commons.wikimedia.org/wiki/File:Husqvarna_No_10.jpg", "Commons file page: Husqvarna No. 10 grinder", "datasheet")
    other = hit("https://cdn.restaurantsupply.com/pdf/M/G/1/MG-10_MANUAL.pdf", "Winco MG-10 #10 cast-iron hand grinder manual + parts list")
    junk = hit("https://forum.example/t/9", "best chef knives 2024", "teardown")

    def test_brand_match_outranks_other_makers_same_size(self):
        self.assertGreater(H.score(self.own, GRINDER), H.score(self.other, GRINDER))

    def test_same_size_class_generic_still_usable(self):
        self.assertGreater(H.score(self.other, GRINDER), H.score(self.junk, GRINDER))
        self.assertGreater(H.score(self.other, GRINDER), 0.2)

    def test_negated_brand_is_a_mismatch(self):
        neg = {**self.other, "title": self.other["title"] + " (generic analogue, not Husqvarna)"}
        self.assertEqual(H.score(neg, GRINDER), H.score(self.other, GRINDER))

    def test_size_number_matches_only_as_a_whole_token(self):
        t = lambda title: H.score(hit("https://x.example/a", title), GRINDER)
        self.assertGreater(t("Husqvarna #10 grinder"), t("Husqvarna #100 grinder"))
        self.assertFalse(H.name_in("rd-m360", "shimano rd-m3600 manual"))
        self.assertTrue(H.name_in("rd-m360", "shimano rd-m360-sgs manual"))

    def test_distinctive_model_needs_no_brand(self):
        self.assertGreater(H.score(hit("https://x.example/550P.pdf", "550P parts list"), IDENT), 0.6)


class QueryText(unittest.TestCase):
    def test_reworded_query_text_is_carried_to_the_source(self):
        d = Path(tempfile.mkdtemp())
        f = Fake({"https://a.example/m.pdf": (200, "application/pdf", PDF), "https://a.example/n.pdf": (200, "", PDF + b"2")})
        hits = [{**hit("https://a.example/m.pdf"), "query_text": "Husqvarna köttkvarn reservdelar"}, hit("https://a.example/n.pdf")]
        doc, _ = H.harvest(hits, IDENT, f, d, Clock())
        by = {s["url"]: s for s in doc["sources"]}
        self.assertEqual(by["https://a.example/m.pdf"]["query_text"], "Husqvarna köttkvarn reservdelar")
        self.assertNotIn("query_text", by["https://a.example/n.pdf"])


class FakeRenderer:
    def __init__(s, out=(200, RENDERED)): s.out, s.calls, s.clock, s.times = out, [], None, []
    def render(s, url, allow):
        s.calls.append(url); s.allow = allow; s.times.append(s.clock.now())
        if isinstance(s.out, Exception): raise s.out
        return s.out


class Render(unittest.TestCase):
    def go(self, pages, renderer, hits=None):
        self.f, self.c, self.d = Fake(pages), Clock(), Path(tempfile.mkdtemp())
        if renderer is not None: renderer.clock = self.c
        return H.harvest(hits or [{**hit("https://a.example/p"), "as": "page"}], IDENT, self.f, self.d, self.c, renderer=renderer)

    def test_needs_render(self):
        self.assertTrue(H.needs_render(THIN))
        self.assertFalse(H.needs_render(RICH))
        spa = b"<html><body><div id=\"root\"></div>" + b"<p>loading the catalogue of things</p>" * 50 + b"</body></html>"
        self.assertTrue(H.needs_render(spa))
        self.assertTrue(H.needs_render(RICH.replace(b"<body>", b"<body><noscript>Please enable JavaScript to view this site.</noscript>")))

    def test_custom_elements_named_like_svg_do_not_hide_text(self):
        # Weber: <svg-icon> custom elements; a `<svg\b` regex swallowed 470 KB up to the next real </svg>
        page = b"<html><body><svg-icon src='x'></svg-icon>" + RICH[27:-14] + b"<svg><path/></svg></body></html>"
        self.assertGreater(len(H.visible_text(page)), 4000)
        self.assertFalse(H.needs_render(page))

    def test_thin_page_is_rendered_and_saved(self):
        r = FakeRenderer()
        doc, log = self.go({"https://a.example/p": (200, "text/html", THIN)}, r)
        s = doc["sources"][0]
        self.assertEqual(r.calls, ["https://a.example/p"])
        self.assertIs(s["rendered"], True)
        self.assertEqual((self.d / s["path"]).read_bytes(), RENDERED)
        self.assertEqual(s["sha256"], H.hashlib.sha256(RENDERED).hexdigest())
        self.assertEqual(C.validate_sources(doc), [])

    def test_rich_page_and_pdfs_are_not_rendered(self):
        r = FakeRenderer()
        doc, _ = self.go({"https://a.example/p": (200, "text/html", RICH), "https://a.example/m.pdf": (200, "", PDF)}, r,
                         [{**hit("https://a.example/p"), "as": "page"}, hit("https://a.example/m.pdf")])
        self.assertEqual(r.calls, []); self.assertEqual(len(doc["sources"]), 2)
        self.assertFalse(any(s.get("rendered") for s in doc["sources"]))

    def test_no_renderer_keeps_old_behaviour(self):
        doc, _ = self.go({"https://a.example/p": (200, "text/html", THIN)}, None)
        self.assertEqual((self.d / doc["sources"][0]["path"]).read_bytes(), THIN)

    def test_robots_disallowed_page_is_never_rendered(self):
        r = FakeRenderer()
        doc, log = self.go({"https://a.example/robots.txt": (200, "text/plain", b"User-agent: *\nDisallow: /p"),
                            "https://a.example/p": (200, "text/html", THIN)}, r)
        self.assertEqual(r.calls, []); self.assertEqual(doc["sources"], [])

    def test_subrequests_go_through_the_same_robots_rules(self):
        r = FakeRenderer()
        self.go({"https://a.example/robots.txt": (200, "text/plain", b"User-agent: *\nDisallow: /api/"),
                 "https://a.example/p": (200, "text/html", THIN)}, r)
        self.assertTrue(r.allow("https://a.example/js/app.js"))
        self.assertFalse(r.allow("https://a.example/api/parts"))
        self.assertFalse(r.allow("http://a.example/js/app.js"))
        self.assertFalse(r.allow("https://127.0.0.1/x"))

    def test_render_waits_for_the_per_host_rate_limit(self):
        r = FakeRenderer()
        self.go({"https://a.example/p": (200, "text/html", THIN)}, r)
        self.assertGreaterEqual(r.times[0], 2.0)   # robots.txt at t=0, page at t=1, render at t>=2

    def test_blocked_or_failed_render_keeps_static_html(self):
        wall = b"<html><body><h1>Access Denied</h1>Please verify you are human (captcha)</body></html>"
        for out in ((403, b"<html>Forbidden</html>"), (200, wall), RuntimeError("chromium crashed"), None):
            doc, log = self.go({"https://a.example/p": (200, "text/html", THIN)}, FakeRenderer(out))
            s = doc["sources"][0]
            self.assertNotIn("rendered", s, out)
            self.assertEqual((self.d / s["path"]).read_bytes(), THIN)
            self.assertTrue(any("render" in l for l in log), (out, log))

    def test_rendered_duplicates_dedupe_by_hash(self):
        r = FakeRenderer()
        hits = [{**hit(f"https://a.example/p{i}"), "as": "page"} for i in (1, 2)]
        doc, _ = self.go({f"https://a.example/p{i}": (200, "text/html", THIN + bytes([48 + i])) for i in (1, 2)}, r, hits)
        self.assertEqual(len(doc["sources"]), 2); self.assertEqual(len(list((self.d / "files").iterdir())), 1)
        self.assertEqual({s["sha256"] for s in doc["sources"]}, {H.hashlib.sha256(RENDERED).hexdigest()})


if __name__ == "__main__":
    unittest.main()
