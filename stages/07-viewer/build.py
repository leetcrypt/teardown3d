"""Stage 07: run dir -> one self-contained viewer.html.  CLI: build.py <run_dir>"""
import base64
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = 25 * 2 ** 20


def js(o):
    return json.dumps(o, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def render(d, glb, photo, bundle):
    src = {s["id"]: {"id": s["id"], "url": s["url"], "title": s["title"]} for s in d["src"]["sources"]}
    parts = []
    for p in d["bom"]["parts"]:
        g = d["geo"]["parts"].get(p["id"], {})
        parts.append({**p, "bbox_mm": g.get("bbox_mm"), "tier": g.get("tier"), "generator": g.get("generator"),
                      "source_links": [{**src[s.split("#")[0]], "ref": s} for s in p.get("sources", []) if s.split("#")[0] in src]})
    inst = d["asm"]["instances"]
    moving = [i["explode"]["order"] for i in inst.values() if i["explode"]["distance"] > 0]
    data = {"product": d["bom"]["product"], "parts": parts, "instances": inst, "stages": max(moving, default=0) + 1, "captive": d["asm"].get("captive", []),
            "identity": {k: d["identity"].get(k) for k in ("category", "confidence", "notes")}, "photo_credit": d["recognition"].get("photo_credit")}
    html = (HERE / "src/template.html").read_text()
    for k, v in {"%%DATA%%": js(data), "%%GLB%%": base64.b64encode(glb).decode(), "%%PHOTO%%": "data:image/jpeg;base64," + base64.b64encode(photo).decode(),
                 "%%CSS%%": (HERE / "src/style.css").read_text(), "%%JS%%": bundle.replace("</script", "<\\/script")}.items():
        html = html.replace(k, v, 1)
    if len(html) > LIMIT:
        raise ValueError(f"viewer is {len(html) >> 20} MB, over the 25 MB limit")
    return html


if __name__ == "__main__":
    run = Path(sys.argv[1])
    rd = lambda p: json.loads((run / p).read_text())
    rec = json.loads((HERE.parents[1] / "products" / run.name / "recognition.json").read_text())
    html = render({"bom": rd("04-extract/parts.json"), "asm": rd("06-assemble/assembly.json"), "src": rd("03-harvest/sources.json"), "geo": rd("05-model-parts/geometry.json"),
                   "identity": rd("01-identify/identity.json"), "recognition": rec},
                  (run / "06-assemble/assembly.glb").read_bytes(), (run / "01-identify/photo.jpg").read_bytes(), (HERE / "vendor/viewer.bundle.js").read_text())
    (run / "07-viewer").mkdir(exist_ok=True)
    (run / "07-viewer/viewer.html").write_text(html)
    print(f"viewer.html {len(html) / 2**20:.1f} MB")
