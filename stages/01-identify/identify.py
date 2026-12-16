"""Stage 01: recognition.json (vision seam) -> identity.json.  CLI: identify.py <product_dir> <run_dir>"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared/lib"))
import contracts as C  # noqa: E402


def pick_primary(dets, w, h):
    """Area share, discounted by how far the box centre is from the image centre."""
    def s(d):
        x0, y0, x1, y1 = d["box"]
        off = (((x0 + x1) / 2 / w - .5) ** 2 + ((y0 + y1) / 2 / h - .5) ** 2) ** .5
        return (x1 - x0) * (y1 - y0) / (w * h) * max(0.0, 1 - 1.4 * off)
    return max(dets, key=s)


def alternates(model):
    if not model or not re.search(r"\d", model):
        return []
    sw = lambda a, b: model.replace(a, b)
    alts = [re.sub(r"[\s-]+", "", model), sw("0", "O"), sw("O", "0"), sw("1", "I"), sw("I", "1")]
    return [a for a in dict.fromkeys(alts) if a != model]


def normalize(rec, photo):
    clean = lambda v: " ".join(str(v).split()) if v else None
    brand, model = clean(rec.get("brand")), clean(rec.get("model"))
    if brand and brand.isupper() and len(brand) > 3:
        brand = brand.title()
    hints = {k: rec[k] for k in ("languages", "electrical", "radio") if k in rec}   # optional 02-dork hints
    return {**hints, "schema": "teardown3d.identity/1", "category": (clean(rec.get("category")) or "").lower(), "brand": brand, "model": model,
            "model_candidates": list(dict.fromkeys([*rec.get("model_candidates", []), *alternates(model)])),
            "visible_text": [t.strip() for t in rec.get("visible_text", []) if t.strip()],
            "confidence": rec["confidence"], "confirmed": bool(rec.get("confirmed", False)), "photo": photo,
            "notes": rec.get("notes", "")}


if __name__ == "__main__":
    prod, run = Path(sys.argv[1]), Path(sys.argv[2]) / "01-identify"
    run.mkdir(parents=True, exist_ok=True)
    rec = json.loads((prod / "recognition.json").read_text())
    photo = next((p.name for p in run.glob("photo.*")), None)
    doc = normalize(rec, photo)
    assert not C.validate_identity(doc), C.validate_identity(doc)
    (run / "identity.json").write_text(json.dumps(doc, indent=1))
    print(doc["brand"], doc["model"], "->", C.identity_gate(doc))
