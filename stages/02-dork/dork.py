"""Stage 02: identity.json -> queries.json. Pure; no network.

CLI: python3 dork.py runs/<slug>
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "shared" / "lib"))
import contracts as C  # noqa: E402

OPS = r"(?:site|filetype|ext|inurl|intitle|intext|allinurl|allintitle|cache|related|link|before|after):"


def sanitize(value):
    """Strip quotes and search-operator syntax from an identity value."""
    v = re.sub(r'["“”()|*<>\\]', " ", str(value or ""))
    v = re.sub(OPS, "", v, flags=re.I)
    words = (re.sub(r"^[-+~]+", "", w) for w in v.split())
    return " ".join(w for w in words if w and w not in ("OR", "AND", "NOT", "AROUND"))


def _quote(v):
    v = sanitize(v)
    return f'"{v}"' if v else ""


MAX_QUERIES = 40      # sane cap on the whole set (lowest priorities are dropped first)
GROUP = 4             # model names per OR group

# Gate for intents: schematic needs an electrical object, fcc a radio one (FCC IDs are only
# issued to intentional radiators). Word-boundary match on the category; identity may override
# with optional booleans `electrical` / `radio`.
RADIO = re.compile(r"\b(wireless|bluetooth|wi-?fi|radio|walkie[- ]talkie|modem|smart ?phone|cell ?phone|mobile phone|"
                   r"tablet|laptop|smartwatch|earbuds|drone|transmitter|remote control|gps|zigbee|smart speaker)\b", re.I)
ELECTRIC = re.compile(r"\b(electric|electrical|electronic|cordless|battery|powered|motor|stepper|drill|impact driver|"
                      r"angle grinder|bench grinder|die grinder|sander|router|jigsaw|circular saw|(?:miter|mitre) saw|table saw|"
                      r"chainsaw|reciprocating saw|planer|heat gun|mixer|blender|toaster|microwave|vacuum|fan|heater|lamp|"
                      r"flashlight|charger|power supply|amplifier|speaker|headphones|camera|printer|computer|monitor|television|"
                      r"tv|coffee maker|espresso machine|shaver|hair dryer)\b", re.I)

# Other-language terms: deliberately small, only words we are sure of. Unknown language or
# category -> no invented translation (the English category is kept, or the query is skipped).
LANG_DOCS = {
    "sv": {"service_manual": ["bruksanvisning"], "parts_diagram": ["reservdelar", "sprängskiss"]},
    "de": {"service_manual": ["Bedienungsanleitung", "Betriebsanleitung"], "parts_diagram": ["Ersatzteilliste", "Explosionszeichnung"]},
    "fr": {"service_manual": ["notice", "mode d'emploi"], "parts_diagram": ["pièces détachées", "vue éclatée"]},
}
LANG_CATEGORY = {
    "meat grinder": {"sv": "köttkvarn", "de": "Fleischwolf", "fr": "hachoir à viande"},
    "rear derailleur": {"sv": "bakväxel", "de": "Schaltwerk", "fr": "dérailleur arrière"},
    "kettle grill": {"sv": "klotgrill", "de": "Kugelgrill", "fr": "barbecue boule"},
    "hand plane": {"sv": "hyvel", "de": "Hobel", "fr": "rabot"},
    "bench plane": {"sv": "hyvel", "de": "Hobel", "fr": "rabot"},
}
UNIT = re.compile(r"\d+(?:[.,]\d+)?(?:mm|cm|m|in|inch|v|w|l|ml|oz|qt|kg|g|lb)", re.I)


def power_class(identity):
    """'radio' (has a transmitter -> FCC ID), 'electrical' (schematics), or 'none'."""
    cat = str(identity.get("category") or "")
    if identity.get("radio") is True or (identity.get("radio") is None and RADIO.search(cat)):
        return "radio"
    if identity.get("electrical") is True or (identity.get("electrical") is None and ELECTRIC.search(cat)):
        return "electrical"
    return "none"


def is_distinctive(value):
    """A model string that is a real code (RD-M360, 550P, 741001), not a size class (No. 10) or words."""
    for t in sanitize(value).split():
        t = re.sub(r"^(?:no|nr|n°|#)\.?(?=\d)", "", t.strip(".,;:"), flags=re.I)
        if UNIT.fullmatch(t):
            continue
        a = re.sub(r"[^A-Za-z0-9]", "", t)
        if re.fullmatch(r"\d{5,}", a) or (len(a) >= 3 and re.search(r"\d", a) and re.search(r"[A-Za-z]", a)):
            return True
    return False


def category_term(category, lang):
    """Translated category term from LANG_CATEGORY (longest contained phrase), else None."""
    cat = " ".join(str(category or "").lower().split())
    keys = [k for k in LANG_CATEGORY if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", cat)]
    return LANG_CATEGORY[max(keys, key=len)].get(lang) if keys else None


def _names(identity):
    """All model names (model first), sanitized, case-deduped; a name that contains another
    kept name as a whole phrase is dropped ("RD-M360" already matches "RD-M360-SGS")."""
    seen, names = set(), []
    for x in [identity.get("model"), *identity.get("model_candidates", [])]:
        v = sanitize(x)
        if v and v.lower() not in seen:
            seen.add(v.lower()); names.append(v)
    def covered(n):
        return any(o != n and re.search(rf"(?<![A-Za-z0-9]){re.escape(o.lower())}(?![A-Za-z0-9])", n.lower()) for o in names)
    return [n for n in names if not covered(n)]


def _or(items, quote=True):
    items = [f'"{i}"' if quote or " " in i else i for i in items]
    return items[0] if len(items) == 1 else "(" + " OR ".join(items) + ")"


def _groups(identity):
    """[(names, distinctive, extra_priority)]: distinctive codes and generic names in OR groups of GROUP."""
    names = _names(identity)
    out = []
    for distinctive in (True, False):
        part = [n for n in names if is_distinctive(n) == distinctive]
        out += [(part[i:i + GROUP], distinctive, i // GROUP) for i in range(0, len(part), GROUP)]
    return out


def _languages(identity, extra=()):
    langs = [str(x).lower() for x in [*(identity.get("languages") or []), *extra] if isinstance(x, str)]
    return [x for x in dict.fromkeys(langs) if x in LANG_DOCS]


def build_queries(identity, templates=None, languages=()):
    """Return a queries.json document (dict)."""
    errs = C.validate_identity(identity)
    if errs or C.identity_gate(identity) != "ok":
        raise ValueError("identity not usable: " + "; ".join(errs or ["needs confirmation"]))
    templates = templates or json.loads((HERE / "templates.json").read_text())
    power = power_class(identity)
    gated = {"schematic": power != "none", "fcc": power == "radio"}
    b, c = _quote(identity.get("brand")), sanitize(identity["category"])
    rows = {}

    def add(text, prio, intent, order):
        # sort: priority, then model group (primary first; other-language rides with the primary), then intent
        text = " ".join(text.split())
        if gated.get(intent, True) and text and len(text.split()) <= 32:
            rows.setdefault(text, (min(prio, 5), order[0], C.INTENTS.index(intent), order[1:], intent))

    groups = _groups(identity)
    for g, (names, distinctive, extra) in enumerate(groups):
        m = _or(names) if distinctive else " ".join(x for x in (b, _or(names), c) if x)
        bm = " ".join(x for x in (b, m) if x) if distinctive else m
        for n, (intent, prio, tpl) in enumerate(templates["model"]):
            add(tpl.format(m=m, bm=bm, b=b, c=c), prio + extra, intent, (g, n, ""))
    if not groups:
        for n, (intent, prio, tpl) in enumerate(templates["fallback"]):
            add(tpl.format(b=b, c=c), prio, intent, (0, n, ""))
    for lang in _languages(identity, languages):
        names, distinctive, _ = groups[0] if groups else ([], False, 0)
        cat = category_term(identity["category"], lang) or (None if distinctive else c)
        subject = " ".join(x for x in (b, _or(names) if names else "", _quote(cat) if cat and " " in cat else cat) if x)
        for intent, terms in LANG_DOCS[lang].items():
            add(f"{subject} {_or(terms, quote=False)}", 2 if names else 4, intent, (0, 99, lang))
    ordered = sorted(rows.items(), key=lambda kv: kv[1])[:MAX_QUERIES]
    return {"schema": "teardown3d.queries/1", "queries": [
        {"id": f"Q{i:03d}", "intent": r[4], "query": text, "priority": r[0], "backend_hint": "dork"}
        for i, (text, r) in enumerate(ordered, 1)]}


def to_plain(query):
    """Drop operators (site:, filetype:, OR, quotes, parens) for plain backends."""
    q = re.sub(r"\b(?:filetype|ext):\S+", " ", query)
    q = re.sub(OPS, "", q)
    q = re.sub(r'["()]', " ", q)
    return " ".join(w for w in q.split() if w not in ("OR", "AND"))


if __name__ == "__main__":
    # CLI: dork.py runs/<slug> [--lang sv,de]   (languages also come from identity.json `languages`)
    args = sys.argv[1:]
    langs = args[args.index("--lang") + 1].split(",") if "--lang" in args else []
    run = Path(args[0])
    out = build_queries(json.loads((run / "01-identify/identity.json").read_text()), languages=langs)
    assert not C.validate_queries(out), C.validate_queries(out)
    (run / "02-dork").mkdir(parents=True, exist_ok=True)
    (run / "02-dork/queries.json").write_text(json.dumps(out, indent=1))
    print(len(out["queries"]), "queries")
