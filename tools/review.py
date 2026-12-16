"""Review page for every finished run: prints a QA table, writes runs/index.html, serves runs/ on the tailnet.
  python tools/review.py [--serve HOST:PORT]"""
import html, json, sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "runs"
ORDER = ("direct", "phone", "in_assembly", "search_only", "none")


def _j(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def rows(root=ROOT):
    out = []
    for r in sorted(p for p in root.iterdir() if (p / "07-viewer/viewer.html").exists()):
        qa, bom = _j(r / "09-qa-deliver/qa.json"), _j(r / "04-extract/parts.json")
        row = {"slug": r.name, "name": bom.get("product", {}).get("name") or r.name,
               "parts": qa.get("parts"), "instances": qa.get("instances"), "basis": qa.get("basis", {}),
               "status": "no QA" if not qa else ("PASS" if not qa.get("errors") else "FAIL"), "errors": qa.get("errors", []),
               "renders": [f for f in ("assembled.png", "exploded.png", "freecad.png") if (r / "08-render" / f).exists()]}
        row.update({k: len(qa.get("ordering", {}).get(k, [])) for k in ORDER})
        row.update({"asm_direct": len(qa.get("assemblies", {}).get("direct", [])), "product_direct": qa.get("product_orders", {}).get("direct", 0),
                    "warnings": qa.get("warnings", [])})
        out.append(row)
    return out


def table(rs):
    head = f"{'product':<22}{'QA':<7}{'parts':>6}{'pcs':>5}" + "".join(f"{k[:8]:>9}" for k in ORDER) + f"{'asm-dir':>9}{'prod-dir':>9}"
    lines = [head, "-" * len(head)]
    for r in rs:
        lines.append(f"{r['slug']:<22}{r['status']:<7}{r['parts'] or '-':>6}{r['instances'] or '-':>5}" + "".join(f"{r[k]:>9}" for k in ORDER)
                     + f"{r['asm_direct']:>9}{r['product_direct']:>9}")
        lines += [f"    ! {e}" for e in r["errors"]] + [f"    ~ {w}" for w in r["warnings"]]
    return "\n".join(lines)


def index_html(rs):
    e = html.escape
    cards = []
    for r in rs:
        s = e(r["slug"])
        imgs = "".join(f'<img src="{s}/08-render/{f}" alt="{f}">' for f in r["renders"])
        basis = ", ".join(f"{k} {v}" for k, v in sorted(r["basis"].items()))
        order = " · ".join(f"{k.replace('_', ' ')} {r[k]}" for k in ORDER) + f" · assemblies direct {r['asm_direct']} · whole product direct {r['product_direct']}"
        if r["warnings"]:
            order += "<br>note: " + e("; ".join(r["warnings"]))
        cards.append(f'<section><h2><a href="{s}/07-viewer/viewer.html">{e(r["name"])}</a> <span class="{r["status"][:4].lower().strip()}">{e(r["status"])}</span></h2>'
                     f'<div class="row"><img src="{s}/01-identify/photo.jpg" alt="photo">{imgs}</div>'
                     f'<p>{r["parts"]} parts / {r["instances"]} pieces · size basis: {e(basis)}<br>order: {order}</p>'
                     f'<p><a href="{s}/07-viewer/viewer.html">open interactive viewer →</a> · <a href="{s}/06-assemble/assembly.step">STEP</a>'
                     f' · <a href="{s}/08-render/model.FCStd">FCStd</a> · <a href="{s}/08-render/model.blend">.blend</a></p></section>')
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>teardown3d review</title>"
            "<style>body{font:15px system-ui;background:#14161a;color:#ddd;margin:16px}a{color:#7cc4ff}section{border:1px solid #333;border-radius:8px;padding:12px;margin:12px 0}"
            ".row{display:flex;gap:8px;overflow-x:auto}.row img{height:220px;border-radius:4px;background:#fff}.pass{color:#6d6}.fail{color:#f66}.no{color:#fa3}</style>"
            "<h1>teardown3d review</h1>" + "".join(cards))


def main(argv):
    rs = rows()
    print(table(rs))
    (ROOT / "index.html").write_text(index_html(rs))
    if "--serve" in argv:
        host, port = argv[argv.index("--serve") + 1].rsplit(":", 1)
        print(f"\nreview: http://{host}:{port}/index.html  (Ctrl-C to stop)", flush=True)
        ThreadingHTTPServer((host, int(port)), partial(SimpleHTTPRequestHandler, directory=str(ROOT))).serve_forever()


if __name__ == "__main__":
    main(sys.argv[1:])
