"""Stage 03: hits.json (search seam) -> sources.json + files/.  CLI: harvest.py <product_dir> <run_dir> [--no-render]"""
import datetime
import hashlib
import html
import ipaddress
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared/lib"))
import contracts as C  # noqa: E402

UA = "teardown3d/0.1 (generic research client)"
TRUSTED = ("manualslib.com", "fccid.io", "patents.google.com", "ifixit.com", "wiltontools.com", "lowes.com",
           "pololu.com", "bialetti.com", "wikimedia.org", "grabcad.com", "traceparts.com")
WORDS = ("manual", "parts", "datasheet", "spec", "diagram", "exploded", "drawing", "schematic")
MAX = 40 * 2 ** 20


def norm(s):
    """Lowercase alphanumeric (+ '#') tokens: 'No. 10' -> 'no 10', 'Husqvarna_No_10' -> 'husqvarna no 10'."""
    return " ".join(re.findall(r"[a-z0-9#]+", str(s).lower()))


def name_in(name, text):
    """`name` occurs in `text` as whole tokens ('#10' not in '#100', 'rd-m360' in 'rd-m360-sgs')."""
    n = norm(name)
    return bool(n) and re.search(rf"(?<![a-z0-9#]){re.escape(n)}(?![a-z0-9])", norm(text)) is not None


def is_distinctive(value):
    """A real code (RD-M360, 550P, 741001), not a size class (No. 10, #10), unit or words.
    Same rule as stage 02's dork.is_distinctive (stages share files, not code)."""
    for t in re.sub(r'["()|*<>\\]', " ", str(value or "")).split():
        t = re.sub(r"^(?:no|nr|n°|#)\.?(?=\d)", "", t.strip(".,;:"), flags=re.I)
        if re.fullmatch(r"\d+(?:[.,]\d+)?(?:mm|cm|m|in|inch|v|w|l|ml|oz|qt|kg|g|lb)", t, re.I):
            continue
        a = re.sub(r"[^A-Za-z0-9]", "", t)
        if re.fullmatch(r"\d{5,}", a) or (len(a) >= 3 and re.search(r"\d", a) and re.search(r"[A-Za-z]", a)):
            return True
    return False


def score(h, ident):
    """0..1. A distinctive model code counts fully; a generic size class ('No. 10') only a little,
    and a document that doesn't name the identity's brand (or says 'not <brand>') is scaled down
    unless it names a distinctive model: other makers' #10 grinders stay usable but rank lower."""
    raw = (h["title"] + " " + h["url"]).lower()
    names = [m for m in [ident.get("model"), *ident.get("model_candidates", [])] if m]
    distinct = any(is_distinctive(n) and name_in(n, raw) for n in names)
    generic = any(not is_distinctive(n) and name_in(n, raw) for n in names)
    brand = ident.get("brand") or ""
    brand_hit = bool(brand) and name_in(brand, raw) and not name_in("not " + brand, raw)
    host = urlparse(h["url"]).hostname or ""
    s = .4 * distinct + .15 * (generic and not distinct) + .2 * brand_hit
    s += .15 * any(w in raw for w in WORDS) + .15 * any(host == d or host.endswith("." + d) for d in TRUSTED) + .1 * (".pdf" in raw)
    if brand and not brand_hit and not distinct:
        s *= .6
    return round(min(s, 1), 3)


THIN_TEXT = 1500      # visible characters below which an HTML page is treated as JS-built
SPA = re.compile(r'<div\s+id="(?:root|app|__next|__nuxt)"[^>]*>\s*</div>|<app-root\b|\bng-version=|window\.__NUXT__|'
                 r"enable javascript|javascript is (?:required|disabled)", re.I)
BOTWALL = re.compile(r"captcha|verify (?:that )?you are (?:a )?human|are you a robot|access denied|unusual traffic|"
                     r"request blocked|pardon our interruption|attention required", re.I)


def visible_text(body):
    d = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    d = re.sub(r"(?is)<(script|style|svg|template|noscript)(?=[\s>/]).*?</\1\s*>|<!--.*?-->", " ", d)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", d)).split())


def needs_render(body):
    """True for HTML whose content is built by JavaScript: little visible text, or clear SPA
    markers (empty #root/#app mount, 'enable JavaScript') with not much text."""
    n = len(visible_text(body))
    return n < THIN_TEXT or (n < 5000 and SPA.search(body.decode("utf-8", "replace")) is not None)


def sniff(b):
    for magic, ext in ((b"%PDF", "pdf"), (b"\xff\xd8\xff", "jpg"), (b"\x89PNG", "png"), (b"ISO-10303-21", "step")):
        if b.startswith(magic):
            return ext
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if re.match(rb"\s*(?:<!--.*?-->\s*)*<(!doctype|html|head|title)", b[:2000], re.I | re.S):
        return "html"
    return None


def allowed_url(u):
    p = urlparse(u)
    if p.scheme != "https" or not p.hostname or "." not in p.hostname:
        return False
    try:
        return ipaddress.ip_address(p.hostname).is_global
    except ValueError:
        return not p.hostname.endswith((".local", ".internal", ".ts.net"))


class Clock:
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)


class Web:
    def get(self, url):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return r.status, r.headers.get_content_type(), r.read(MAX + 1)
        except urllib.error.HTTPError as e:
            return e.code, "", b""
        except OSError as e:
            return 0, str(e), b""


class Renderer:
    """Render a JS-built page in headless Chromium (Playwright) and return (status, html bytes).

    Software GL only (same flags as tools/shot.py; GPU WebGL headless once wedged the GPU).
    Every sub-request goes through `allow(url)` (https + public host + the site's robots.txt, as
    for a normal fetch); images/media/fonts/stylesheets are not loaded; requests to one host are
    paced to >= `interval` s apart. A non-200 page or a bot wall is returned as-is for the caller
    to reject: no evasion, a 403 stays a 403."""
    ARGS = ["--use-angle=swiftshader", "--use-gl=angle", "--enable-unsafe-swiftshader"]
    EXE = "/usr/sbin/chromium-browser"
    SKIP = ("image", "media", "font", "stylesheet")

    def __init__(self, timeout=60, idle=30, interval=1.0):
        self.timeout, self.idle, self.interval, self.stats = timeout, idle, interval, {}

    def render(self, url, allow):
        from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
        last, st = {}, {"requests": 0, "blocked": [], "skipped": 0, "urls": []}
        self.stats = st

        def route(r):
            u, kind = r.request.url, r.request.resource_type
            if kind in self.SKIP:
                st["skipped"] += 1; return r.abort()
            if not allow(u):
                st["blocked"].append(u); return r.abort()
            host = urlparse(u).hostname
            wait = last.get(host, -1e9) + self.interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            last[host] = time.monotonic(); st["requests"] += 1; st["urls"].append(f"{kind} {u}"[:200])
            r.continue_()

        with sync_playwright() as p:
            b = p.chromium.launch(args=self.ARGS, executable_path=self.EXE)
            try:
                pg = b.new_context(user_agent=UA, service_workers="block").new_page()
                pg.route("**/*", route)
                resp = pg.goto(url, wait_until="domcontentloaded", timeout=self.timeout * 1000)
                try:
                    pg.wait_for_load_state("networkidle", timeout=self.idle * 1000)
                except PWTimeout:
                    st["idle_timeout"] = True
                return (resp.status if resp else 0), pg.content().encode("utf-8")
            finally:
                b.close()


def harvest(hits, ident, web, out, clock=Clock, stamp=None, renderer=None):
    stamp = stamp or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    last, robots, log, sources = {}, {}, [], []
    (out / "files").mkdir(parents=True, exist_ok=True)

    def pace(url):
        host = urlparse(url).hostname
        gap = max(1, (robots[host].crawl_delay(UA) or 0) if host in robots else 1)   # robots.txt Crawl-delay, if longer
        wait = last.get(host, -1e9) + gap - clock.now()
        if wait > 0:
            clock.sleep(wait)
        last[host] = clock.now()

    def get(url):
        pace(url)
        return web.get(url)

    def robots_ok(url):
        host = urlparse(url).hostname
        if host not in robots:
            rp = urllib.robotparser.RobotFileParser()
            code, _, body = get(f"https://{host}/robots.txt")
            rp.parse(body.decode("utf-8", "replace").splitlines() if code == 200 else [])
            robots[host] = rp
        return robots[host].can_fetch(UA, url)

    def render(url):
        """Rendered DOM of a JS-built page, or None (static HTML is kept) with the reason logged."""
        pace(url)
        try:
            got = renderer.render(url, lambda x: allowed_url(x) and robots_ok(x))
        except Exception as e:  # noqa: BLE001 - a broken browser must not stop the harvest
            log.append(f"render failed {url}: {type(e).__name__}: {e}"[:300]); return None
        if not got:
            log.append(f"render failed {url}: no output"); return None
        code, body = got
        if code != 200 or len(body) > MAX or sniff(body) != "html":
            log.append(f"render http {code} {url} (kept static html)"); return None
        text = visible_text(body)
        if len(text) < THIN_TEXT * 2 and BOTWALL.search(text):
            log.append(f"render blocked by a bot wall at {url} (kept static html; not evaded)"); return None
        return body

    uniq = {h["url"]: h for h in reversed(hits)}
    for h in sorted(uniq.values(), key=lambda h: -score(h, ident)):
        u = h["url"]
        if not allowed_url(u):
            log.append(f"refused {u}"); continue
        if not robots_ok(u):
            log.append(f"robots disallow {u}"); continue
        for attempt in range(3):
            code, ctype, body = get(u)
            if code not in (429, 503):
                break
            clock.sleep(2 * 2 ** attempt)
        if code != 200 or len(body) > MAX:
            log.append(f"http {code} {u}"); continue
        ext = sniff(body)
        if ext is None or (ext == "html") != (h.get("as") == "page"):
            log.append(f"rejected {ext or 'unknown type'} content at {u}"); continue
        rendered = None
        if ext == "html" and renderer is not None and needs_render(body):
            rendered = render(u)
            body = rendered or body
        sha = hashlib.sha256(body).hexdigest()
        path = out / "files" / f"{sha}.{ext}"
        path.write_bytes(body)
        pages = None
        if ext == "pdf" and shutil.which("pdfinfo"):
            m = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True).stdout)
            pages = int(m[1]) if m else None
        src = {"id": f"S{len(sources) + 1}", "url": u, "title": h["title"], "intent": h["intent"], "query_id": h["query_id"],
               "sha256": sha, "path": f"files/{path.name}", "mime": ctype, "pages": pages, "relevance": score(h, ident), "fetched_at": stamp}
        if h.get("query_text"):
            src["query_text"] = h["query_text"]
        if rendered:
            src["rendered"] = True
        sources.append(src)
    return {"schema": "teardown3d.sources/1", "sources": sources}, log


if __name__ == "__main__":
    # --no-render: keep JS-built pages as fetched (no headless Chromium)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    prod, run = Path(args[0]), Path(args[1])
    ident = json.loads((run / "01-identify/identity.json").read_text())
    doc, log = harvest(json.loads((prod / "hits.json").read_text()), ident, Web(), run / "03-harvest",
                       renderer=None if "--no-render" in sys.argv else Renderer())
    # ids are keyed to the product's recorded hits so curation refs stay stable
    order = {h["url"]: h["sid"] for h in json.loads((prod / "hits.json").read_text()) if "sid" in h}
    for s in doc["sources"]:
        s["id"] = order.get(s["url"], s["id"])
    assert not C.validate_sources(doc), C.validate_sources(doc)
    (run / "03-harvest/sources.json").write_text(json.dumps(doc, indent=1))
    for s in doc["sources"]: print(s["id"], s["relevance"], s["mime"], s["pages"], "rendered" if s.get("rendered") else "", s["url"])
    print(*log, sep="\n")
