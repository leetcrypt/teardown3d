"""Stdlib validators for the teardown3d handoff contracts (see shared/contracts.md).

Each validate_* returns a list of human-readable error strings; [] means valid.
"""
import math
import re

INTENTS = ("service_manual", "parts_diagram", "schematic", "cad",
           "teardown", "fcc", "patent", "datasheet")
GATE_CONFIDENCE = 0.8
KINDS = ("part", "assembly", "fastener")
TIERS = ("A_cad", "B_parametric", "C_image3d", "D_placeholder")
ORDER_TYPES = ("direct", "search", "phone")
MIN_VOLUME_MM3 = 0.01   # below this a measured solid is an empty/degenerate boolean result


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _vec3(v):
    return isinstance(v, list) and len(v) == 3 and all(_num(x) for x in v)


def _schema(doc, name):
    want = f"teardown3d.{name}/1"
    return [] if doc.get("schema") == want else [f"schema must be {want}, got {doc.get('schema')!r}"]


def validate_identity(doc):
    e = _schema(doc, "identity")
    if not (isinstance(doc.get("category"), str) and doc["category"].strip()):
        e.append("category missing")
    for k in ("brand", "model"):
        if not (doc.get(k) is None or isinstance(doc[k], str)):
            e.append(f"{k} must be a string or null")
    for k in ("model_candidates", "visible_text"):
        if not (isinstance(doc.get(k), list) and all(isinstance(x, str) for x in doc[k])):
            e.append(f"{k} must be a list of strings")
    if not (_num(doc.get("confidence")) and 0 <= doc["confidence"] <= 1):
        e.append("confidence must be 0..1")
    if not isinstance(doc.get("confirmed"), bool):
        e.append("confirmed must be a bool")
    if not doc.get("photo"):
        e.append("photo missing")
    return e


def identity_gate(doc):
    """Return 'ok' or 'needs_confirmation'."""
    return "ok" if doc.get("confirmed") is True or doc.get("confidence", 0) >= GATE_CONFIDENCE else "needs_confirmation"


def validate_queries(doc):
    e, ids, texts = _schema(doc, "queries"), set(), set()
    for q in doc.get("queries") or []:
        i, t = q.get("id"), q.get("query") or ""
        if i in ids:
            e.append(f"duplicate id {i}")
        if t in texts:
            e.append(f"{i}: duplicate query text")
        ids.add(i), texts.add(t)
        if q.get("intent") not in INTENTS:
            e.append(f"{i}: unknown intent {q.get('intent')}")
        if not t.strip() or len(t.split()) > 32:
            e.append(f"{i}: query empty or over 32 words")
        if q.get("priority") not in (1, 2, 3, 4, 5):
            e.append(f"{i}: priority must be 1..5")
        if q.get("backend_hint") not in ("dork", "plain"):
            e.append(f"{i}: bad backend_hint")
    return e if doc.get("queries") else e + ["no queries"]


def validate_sources(doc):
    e, ids = _schema(doc, "sources"), set()
    for s in doc.get("sources") or []:
        i = s.get("id")
        if not re.fullmatch(r"S\d+", str(i)) or i in ids:
            e.append(f"bad or duplicate source id {i}")
        ids.add(i)
        if s.get("intent") not in INTENTS:
            e.append(f"{i}: unknown intent")
        if not re.fullmatch(r"[0-9a-f]{64}", str(s.get("sha256"))):
            e.append(f"{i}: bad sha256")
        if not re.fullmatch(r"files/[\w.-]+", str(s.get("path"))) or ".." in str(s.get("path")):
            e.append(f"{i}: path must be a plain file under files/")
        if not str(s.get("url")).startswith("https://"):
            e.append(f"{i}: url must be https")
        if not (_num(s.get("relevance")) and 0 <= s["relevance"] <= 1):
            e.append(f"{i}: relevance must be 0..1")
    return e


def validate_order(o):
    e, t = [], o.get("type")
    if t not in ORDER_TYPES:
        return [f"order type {t!r} unknown"]
    if not o.get("vendor"):
        e.append("order vendor missing")
    if t == "phone":
        if not re.fullmatch(r"\+\d{8,15}", str(o.get("tel"))):
            e.append("phone order needs tel in +E.164 form")
        if not o.get("source"):
            e.append("phone order needs a source")
    elif not re.match(r"https://[^\s/]+\.[^\s/]+", str(o.get("url"))):
        e.append("order url must be https")
    if t == "direct":
        v = o.get("verified") or {}
        if not o.get("fit") or v.get("status") != 200 or v.get("sku_found") is not True or v.get("fit_found") is not True:
            e.append("direct order link is not verified (status 200 + sku + fit phrase on page)")
    return e


def validate_bom(doc, source_ids=None):
    e = _schema(doc, "bom")
    parts = doc.get("parts") or []
    if not parts:
        e.append("no parts")
    if doc.get("units") != "mm":
        e.append("units must be mm")
    for o in (doc.get("product") or {}).get("order") or []:
        e += [f"product: {m}" for m in validate_order(o)]
    by = {}
    for p in parts:
        if p.get("id") in by:
            e.append(f"duplicate id {p.get('id')}")
        by[p.get("id")] = p
    for p in parts:
        i = p.get("id")
        if not re.fullmatch(r"[A-Z]\d+[a-z]?", str(i)):
            e.append(f"{i}: bad id")
        if not p.get("name"):
            e.append(f"{i}: name missing")
        if p.get("kind") not in KINDS:
            e.append(f"{i}: bad kind")
        if not (isinstance(p.get("qty"), int) and p["qty"] >= 1):
            e.append(f"{i}: qty must be an int >= 1")
        par = p.get("parent")
        if par is not None and (par not in by or by[par].get("kind") != "assembly"):
            e.append(f"{i}: parent {par} missing or not an assembly")
        d = p.get("dims")
        if d is not None and not all(_num(d.get(k)) and d[k] > 0 for k in "xyz"):
            e.append(f"{i}: dims must be positive")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("color"))):
            e.append(f"{i}: color must be #rrggbb")
        if source_ids is not None:
            e += [f"{i}: unknown source {s}" for s in p.get("sources", []) if s.split("#")[0] not in source_ids]
        for o in p.get("order") or []:
            e += [f"{i}: {m}" for m in validate_order(o)]
        e += [f"{i}: sold_in {s} unknown" for s in p.get("sold_in") or [] if s not in by]
        seen, cur = set(), i
        while cur is not None and cur in by:
            if cur in seen:
                e.append(f"{i}: parent cycle")
                break
            seen.add(cur)
            cur = by[cur].get("parent")
    return e


def validate_geometry(doc, bom):
    e, g = _schema(doc, "geometry"), doc.get("parts") or {}
    for p in bom["parts"]:
        if p["kind"] == "assembly":
            continue
        r, i = g.get(p["id"]), p["id"]
        if r is None:
            e.append(f"{i}: no geometry")
            continue
        if r.get("tier") not in TIERS:
            e.append(f"{i}: bad tier")
        if r.get("valid_solid") is not True:
            e.append(f"{i}: not a valid solid")
        v, n = r.get("volume_mm3"), r.get("solids", 1)          # solids: optional (older docs lack it)
        if v is not None and not (_num(v) and v >= MIN_VOLUME_MM3):
            e.append(f"{i}: volume {v!r} mm3 is empty/near zero (a boolean that removed everything?)")
        if not (isinstance(n, int) and not isinstance(n, bool) and n >= 1):
            e.append(f"{i}: solids must be an int >= 1, got {n!r}")
        elif n > 1 and not (isinstance(r.get("multi_solid"), str) and r["multi_solid"].strip()):
            e.append(f"{i}: {n} solids, expected 1 (a gap or a hole cut it apart?). If it really is several pieces, "
                     f"allow it with a reason; a part sold as 'N pcs' is better one solid with qty/instances")
        bb = r.get("bbox_mm")
        if not _vec3(bb):
            e.append(f"{i}: bad bbox")
        elif p.get("dims"):
            tol = 0.15 if r.get("tier") in TIERS[:2] else 0.25
            for m, w in zip(sorted(bb), sorted(p["dims"][k] for k in "xyz")):
                if abs(m - w) > tol * w:
                    e.append(f"{i}: bbox {m:.2f} vs dims {w:.2f} is off by more than {tol:.0%}")
    return e


def validate_assembly(doc, bom):
    e, count = _schema(doc, "assembly"), {}
    by = {p["id"]: p for p in bom["parts"]}
    for k, v in (doc.get("instances") or {}).items():
        if not re.fullmatch(r"\w+", k, re.A) or k.rpartition("_")[0] != v.get("part"):
            e.append(f"{k}: instance id must be <part>_<n>")
        if v.get("part") not in by:
            e.append(f"{k}: unknown part")
        count[v.get("part")] = count.get(v.get("part"), 0) + 1
        x = v.get("explode") or {}
        if not (_vec3(v.get("position")) and _vec3(v.get("rotation")) and _vec3(x.get("vector"))):
            e.append(f"{k}: bad vectors")
        elif abs(math.hypot(*x["vector"]) - 1) > 1e-3:
            e.append(f"{k}: explode vector must be unit length")
        if not (_num(x.get("distance")) and x["distance"] >= 0 and isinstance(x.get("order"), int)):
            e.append(f"{k}: bad explode distance/order")
    for i, p in by.items():
        if p["kind"] != "assembly" and count.get(i, 0) != p["qty"]:
            e.append(f"{i}: {count.get(i, 0)} instances for qty {p['qty']}")
    return e
