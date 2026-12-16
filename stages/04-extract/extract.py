"""Stage 04: manual text + curation.json -> parts.json.  CLI: extract.py <product_dir> <run_dir> [--offline]"""
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote_plus

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "shared/lib"), str(HERE)]
import contracts as C  # noqa: E402

import ocr as O  # noqa: E402
import tables as T  # noqa: E402

expand = T.expand


def parse_table(text):
    return T.columns(text)[0]


def _specs(cur):
    ts = cur.get("table_source")
    ts = ts if isinstance(ts, list) else [ts] if ts else []
    return [x if isinstance(x, dict) else {"id": x} for x in ts]


def load_rows(cur, read):
    """Rows from every table source. read(source_id) -> ("text"|"html"|"none", text). A table whose text does not
    show the product's fit phrases (default: brand and model) is refused, so another maker's numbers never land here."""
    rows, warn, pr = [], [], cur["product"]
    for sp in _specs(cur):
        sid = sp["id"].split("#")[0]
        kind, text = read(sid)
        if kind == "none":
            warn.append(f"{sid}: no text reader for this file type (image parts lists need OCR; no OCR engine here); skipped")
            continue
        fit = sp.get("fit") or cur.get("table_fit") or [pr.get("brand")]   # brand: model wording varies (RD-M360-S vs RD-M360-SGS)
        fit = [fit] if isinstance(fit, str) else [f for f in fit if f]
        miss = [f for f in fit if not T.fits(text, f)]
        if miss:
            warn.append(f"{sid}: table is not for {pr.get('brand')} {pr.get('model')} ({', '.join(map(repr, miss))} not in it); rows ignored. "
                        "Set table_fit to a phrase the manual prints if this is wrong.")
            continue
        got, w = T.columns(text, model=sp.get("model") or cur.get("table_model")) if kind == "text" else T.flow(T.html_lines(text))
        warn += [f"{sid}: {m}" for m in w]
        for r in got:
            r["items"] = [sp.get("prefix", "") + i for i in r["items"]]
            r["source"] = sp["id"]
        rows += got
    return rows, warn


IMAGES = (".png", ".jpg", ".jpeg", ".webp")


def make_reader(harvest_dir, by, texts, engine=None):
    """read(source_id) -> (kind, text) for load_rows; fills texts[sid]. Images go through OCR (ocr.py) when an engine
    exists (engine=None: RapidOCR if installed; False: none), else ("none", "")."""
    def read(sid):
        f = Path(harvest_dir) / by[sid]["path"]
        suf = f.suffix.lower()
        if suf == ".pdf":
            texts[sid] = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True, check=True).stdout
            return "text", texts[sid]
        if suf in (".html", ".htm", ".txt"):
            texts[sid] = f.read_text(errors="replace")
            return ("html" if suf != ".txt" else "text"), texts[sid]
        if suf in IMAGES:
            text = O.ocr_layout(f, engine=engine)
            if text is not None:
                texts[sid] = text
                return "text", text
        return "none", ""
    return read


def parse_fastener(name):
    m = re.search(r"\b(M\d+(?:\.\d+)?)(?:\s*x\s*(\d+(?:\.\d+)?))?\b", name)
    return (m[1], float(m[2]) if m[2] else None) if m else None


def find_phone(text):
    m = re.search(r"(?:order|replacement) parts.{0,80}?(?:call|at)\s+(?:[A-Za-z][\w-]*\s+){0,6}?1?[-. ]?(\d{3})[-. ](\d{3})[-. ](\d{4})", text, re.I | re.S)
    return "+1" + "".join(m.groups()) if m else None


def _match(rows, callout):
    want = expand(callout) if callout else None
    return next((r for r in rows if r["items"] == want), None)


def match_rows(rows, cur):
    """{part id: row} for curation parts whose callout picks exactly one part number, plus warnings.
    Several rows with different numbers (colour/variant matrices) are never guessed: table_variant may pick one.
    Parts sharing a callout (an assembly and its insides) leave the number to the assembly."""
    got, warn, var = {}, [], (cur.get("table_variant") or "").lower()
    by_callout = {}
    for c in cur["parts"]:
        if c.get("callout"):
            by_callout.setdefault(tuple(expand(c["callout"])), []).append(c)
    for key, cs in by_callout.items():
        cand = [r for r in rows if tuple(r["items"]) == key]
        if not cand:
            continue
        uniq = []
        for r in cand:
            if not any(T.same_pn(r.get("part_number"), u.get("part_number")) and (r.get("part_number") or u["name"] == r["name"]) for u in uniq):
                uniq.append(r)
        if len(uniq) > 1 and var:
            uniq = [r for r in uniq if re.search(rf"\b{re.escape(var)}\b", r["name"].lower())] or uniq
        if len(uniq) > 1:
            warn.append(f"{'/'.join(c['id'] for c in cs)}: callout {cs[0]['callout']} matches {len(uniq)} rows with different numbers "
                        "(variants?); not filled. Set table_variant or a part_number.")
            continue
        if len(cs) > 1:
            asm = [c for c in cs if c.get("kind") == "assembly"]
            if len(asm) != 1:
                warn.append(f"{'/'.join(c['id'] for c in cs)}: share callout {cs[0]['callout']}; not filled")
                continue
            cs = asm
        got[cs[0]["id"]] = uniq[0]
    return got, warn


def unmatched(rows, cur):
    used = [expand(p["callout"]) for p in cur["parts"] if p.get("callout")]
    out = []
    for r in rows:
        if not r["items"]:
            if r.get("part_number") and not any(T.same_pn(p.get("part_number"), r["part_number"]) for p in cur["parts"]):
                out.append("PN " + r["part_number"])
            continue
        if r["items"] not in used:
            it = r["items"]
            run = len(it) > 1 and [int(x) for x in it] == list(range(int(it[0]), int(it[0]) + len(it))) and len(it) > 2
            out.append(f"{it[0]}~{it[-1]}" if run else "/".join(it))
    return out


def build_bom(rows, cur):
    parts, dflt, phone = [], cur.get("defaults", {}), cur.get("phone_order")
    matched, _ = match_rows(rows, cur)
    for c in cur["parts"]:
        r = matched.get(c["id"]) or {}
        for k in ("part_number", "qty"):
            same = T.same_pn(c.get(k), r.get(k)) if k == "part_number" else c.get(k) == r.get(k)
            if r.get(k) and c.get(k) is not None and not same and not c.get("override"):
                raise ValueError(f"{c['id']}: curation {k} {c[k]!r} contradicts the manual's {r[k]!r}")
        p = {"kind": "part", "parent": None, "qty": 1, "part_number": None, "callout": None, "dims": None, "shape_hint": "custom",
             "material": None, "color": "#888888", "notes": "", "sold_in": None, **dflt}
        p.update({k: r[k] for k in ("name", "qty", "part_number") if r.get(k) is not None})
        p.update({k: v for k, v in c.items() if k != "override"})
        p.setdefault("sources", [r.get("source") or _specs(cur)[0]["id"]] if r else [])
        p["order"] = list(c.get("order", []))
        if phone and p["part_number"] and not c.get("no_phone"):
            p["order"].append({"type": "phone", **phone, "sku": p["part_number"]})
        if cur.get("search_order") and p["part_number"]:
            q = quote_plus(f'"{cur["product"]["brand"]}" "{p["part_number"]}"')
            p["order"].append({"type": "search", "vendor": "Web search", "sku": p["part_number"], "url": f"https://www.google.com/search?q={q}"})
        p.pop("no_phone", None)
        parts.append(p)
    return {"schema": "teardown3d.bom/1", "product": cur["product"], "units": "mm", "parts": parts}


if __name__ == "__main__":
    import order_links
    prod, run = Path(sys.argv[1]), Path(sys.argv[2])
    cur, src = json.loads((prod / "curation.json").read_text()), json.loads((run / "03-harvest/sources.json").read_text())
    by, texts = {s["id"]: s for s in src["sources"]}, {}
    out = run / "04-extract"
    (out / "pages").mkdir(parents=True, exist_ok=True)
    for s in src["sources"]:
        if s["path"].endswith(".pdf"):
            subprocess.run(["pdftoppm", "-r", "110", "-png", str(run / "03-harvest" / s["path"]), str(out / "pages" / s["id"])], check=True)

    read = make_reader(run / "03-harvest", by, texts)
    rows, warn = load_rows(cur, read)
    warn += match_rows(rows, cur)[1]
    for w in warn:
        print("warning:", w)
    if cur.get("phone_order"):
        assert any(find_phone(t) == cur["phone_order"]["tel"] for t in texts.values()), "phone number is not in the manual"
    print(len(rows), "table rows; not modelled:", unmatched(rows, cur) if rows else "n/a")
    bom = build_bom(rows, cur)
    if "--offline" not in sys.argv:
        order_links.verify_bom(bom)
    errs = C.validate_bom(bom, set(by))
    assert not errs, errs
    (out / "parts.json").write_text(json.dumps(bom, indent=1))
    print(len(bom["parts"]), "parts;", sum(bool(p["order"]) for p in bom["parts"]), "orderable")
