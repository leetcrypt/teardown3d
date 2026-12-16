"""Screenshot a viewer: shot.py <viewer.html> <out_prefix> (software GL only)."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
A = ["--use-angle=swiftshader", "--use-gl=angle", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
f, out = Path(sys.argv[1]).resolve(), sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(args=A, executable_path="/usr/sbin/chromium-browser")
    pg = b.new_page(viewport={"width": 1280, "height": 800}); pg.on("console", lambda m: print("console", m.type, m.text[:300])); pg.on("pageerror", lambda e: print("ERR", e))
    pg.goto(f.as_uri()); pg.wait_for_function("window.__t3d&&window.__t3d.ready", timeout=60000)
    print("size", pg.evaluate("__t3d.size()"), "pixels", pg.evaluate("__t3d.pixels()"))
    pg.screenshot(path=out + "-solid.png")
    pg.evaluate("__t3d.setExplode(1)"); pg.screenshot(path=out + "-exploded.png")
    pg.evaluate("__t3d.setExplode(0)")
    for m in ("xray", "section", "drawing"): pg.evaluate(f"__t3d.setMode('{m}')"); pg.screenshot(path=f"{out}-{m}.png")
    pg.evaluate("__t3d.setMode('solid')"); pg.evaluate("__t3d.select('%s')" % (sys.argv[3] if len(sys.argv) > 3 else "P005")); pg.screenshot(path=out + "-card.png")
    pg = b.new_page(viewport={"width": 412, "height": 915}, device_scale_factor=2); pg.goto(f.as_uri()); pg.wait_for_function("window.__t3d&&window.__t3d.ready", timeout=60000)
    pg.evaluate("__t3d.setExplode(1)"); pg.screenshot(path=out + "-phone.png")
