"""Parts-table readers (stdlib only; input is untrusted text, never executed).

Every reader returns (rows, warnings); a row is {items: [callout...], name, qty: int|None, part_number: str|None}.
  columns(text, model=None)  layout text (pdftotext -layout, OCR): columns come from the header's positions, so
                             single-space gutters, missing qty columns, codes with spaces and multi-model tables work.
  flow(lines)                one-field-per-line lists (HTML pages flattened by html_lines): Sears-style
                             "#5 … / name / Part #N…", KitchenAid "illus no / 'partno description'", shop lists
                             "code / description / availability", and <table> cells.
A row never gets a guessed item: unnumbered variant rows keep items [] and are matched by part number only.
"""
import html
import re

DASH = str.maketrans({c: "-" for c in "\u2010\u2011\u2012\u2013\u2212"})

ITEM = re.compile(r"^\d{1,3}[A-Z]?(?:\s*[~/,]\s*\d{1,3}[A-Z]?)*$")
WORD = re.compile(r"^[A-Za-z][a-z]{2,}$|^[A-Z]{3,}$")


def is_code(s):
    """A part-number-looking cell: at least 2 digits, no plain words, short."""
    s = s.strip()
    if not s or len(s) > 24 or sum(c.isdigit() for c in s) < 2:
        return False
    toks = s.split()
    return len(toks) <= 2 and not any(WORD.match(t) or re.search(r"[a-z]{3,}", t) for t in toks) and all(re.fullmatch(r"[A-Za-z0-9][\w./#-]*", t) for t in toks)


def clean_pn(s):
    return re.sub(r"\s+", "", s)


def same_pn(a, b):
    k = lambda s: re.sub(r"[\s-]", "", s or "").upper()
    return bool(a) and bool(b) and k(a) == k(b)


def fits(text, phrase):
    k = lambda s: re.sub(r"[\s_.-]+", "", s).lower()
    return bool(phrase) and k(phrase) in k(text)


def expand(item):
    """Callout -> list: '1~3' -> 1,2,3; '9/10' -> 9,10; page prefixes kept: 'B1~3' -> B1,B2,B3; 'M28' -> M28."""
    m = re.fullmatch(r"([A-Z]+)(\d.*)", item.strip())
    if m:
        return [m[1] + x for x in expand(m[2])]
    m = re.fullmatch(r"(\d+)\s*[~-]\s*(\d+)", item)
    if m:
        return [str(n) for n in range(int(m[1]), int(m[2]) + 1)]
    return re.findall(r"\d+[A-Z]?", item)


# ---------- layout text ----------
KIND = (("desc", r"DESCRIPTION|\bDESC\b|\bNAME\b"), ("qty", r"\bQTY|QUANTITY|REQ"),
        ("pn", r"(PART|CODE|SKU|CAT|STOCK|ORDER)\s*(NO|#|NUMBER)|^PART #?$|CODE NO"),
        ("item", r"^(ITEM|REF|KEY|ILLUS|POS|FIG)|^NO\.?\b|^#$"))
SPLIT_BEFORE = re.compile(r"^(DESCRIPTION|DESC|QTY\.?|QUANTITY)$", re.I)


def _labels(line):
    """[(start, text)] header labels: split on 2+ spaces and before DESCRIPTION/QTY words."""
    out = []
    for m in re.finditer(r"\S+(?: \S+)*", line):
        cur = None
        for t in re.finditer(r"\S+", m.group()):
            s = m.start() + t.start()
            if cur is None or SPLIT_BEFORE.match(t.group()):
                cur = [s, t.group()]; out.append(cur)
            else:
                cur[1] += " " + t.group()
    return [tuple(x) for x in out]


def _kind(label):
    u = label.upper()
    for k, rx in KIND:
        if re.search(rx, u):
            return k
    return "model" if re.search(r"\d|#", u) else "other"


def _below(lines, i, labs):
    """Does lines[i+1] belong to the header? Model numbers under the labels (Weston), or the second line of the labels
    when OCR set a vertically centred label (DESCRIPTION) on the first line: "NO.  CODE NO." under "ITEM  SHIMANO"."""
    if i + 1 >= len(lines) or not lines[i + 1].strip():
        return False
    nxt = _labels(lines[i + 1])
    if all(is_code(t) for _, t in nxt):
        return True
    return all(not re.search(r"\d", t) and len(t) <= 12 and any(abs(s - c) <= 4 for c, _ in labs) for s, t in nxt) \
        and any(_kind(t) in ("pn", "item", "qty") or re.fullmatch(r"(?i)no\.?|#|number", t) for _, t in nxt)


def _header(lines, i):
    """If lines[i] is a header line, return merged column anchors [(start, label, kind)]."""
    if not re.search(r"\bDESCRIPTION\b|\bDESC\b", lines[i], re.I):
        return None
    labs = _labels(lines[i])
    if len(labs) < 2:
        return None
    cols = [[s, t] for s, t in labs]
    extra = [lines[i - 1]] if i > 0 else []
    if _below(lines, i, labs):
        extra.append(lines[i + 1])            # model-number line (Weston) or label continuation (OCR) under the labels
    if extra and i > 0 and extra[0] is lines[i - 1]:
        hits = sum(1 for s, _ in _labels(lines[i - 1]) if any(abs(c[0] - s) <= 4 for c in cols))
        if hits < 2:
            extra = extra[1:]
    for ln in extra:
        for s, t in _labels(ln):
            near = min(cols, key=lambda c: abs(c[0] - s))
            if abs(near[0] - s) <= 4:
                near[1] = (t + " " + near[1]) if ln is extra[0] and i > 0 and ln is lines[i - 1] else (near[1] + " " + t)
            elif ln is lines[i - 1] and _kind(t) == "item" and s < cols[0][0]:
                cols.insert(0, [s, t])
    cols.sort()
    return [(s, t, _kind(t)) for s, t in cols]


def columns(text, model=None):
    lines = text.translate(DASH).replace("\t", " ").splitlines()
    rows, warn, cols, pick, skip = [], [], None, None, set()
    for i, line in enumerate(lines):
        h = _header(lines, i)
        if h:
            cols, kinds = h, [k for _, _, k in h]
            pns = [j for j, k in enumerate(kinds) if k == "pn"] or [j for j, k in enumerate(kinds) if k == "model"]
            pick = pns[0] if len(pns) == 1 else None
            if len(pns) > 1:
                hit = [j for j in pns if model and any(model.lower() == w.lower() for w in cols[j][1].split())]
                pick = hit[0] if hit else None
                if pick is None:
                    warn.append(f"multi-model table ({', '.join(cols[j][1] for j in pns)}): set table_model to pick a column")
            skip = {i, i + 1} if _below(lines, i, _labels(lines[i])) else {i}
            continue
        if cols is None or i in skip or not line.strip():
            continue
        cells = [[] for _ in cols]
        for t in re.finditer(r"\S+", line):
            s = t.start()
            if s < cols[0][0] - 4:
                continue                       # text left of the table (another page column)
            j = max(k for k in range(len(cols)) if k == 0 or s >= cols[k][0] - min(4, (cols[k][0] - cols[k - 1][0]) // 2))
            cells[j].append(t.group())
        cell = {k: " ".join(cells[j]) for j, (_, _, k) in enumerate(cols) if k in ("item", "desc", "qty")}
        item, desc = cell.get("item", ""), cell.get("desc", "")
        if "item" not in cell:
            m = re.match(r"^(\d{1,3}[A-Z]?)\s+(?=\S)(.*)$", desc)
            if m and re.search(r"[A-Za-z]", m[2]):
                item, desc = m[1], m[2]
        if item and not ITEM.match(item):
            continue                           # prose, footnote ("A: Same parts.")
        pn = " ".join(cells[pick]) if pick is not None else ""
        pn = clean_pn(pn) if is_code(pn) else None
        q = cell.get("qty", "")
        if not desc or not re.search(r"[A-Za-z]", desc) or not (item or pn):
            continue
        rows.append({"items": expand(item) if item else [], "name": desc, "qty": int(q) if q.isdigit() else None, "part_number": pn})
    return rows, warn


# ---------- one field per line (HTML) ----------
BLOCK = re.compile(r"(?i)<\s*(?:br|p|div|li|tr|td|th|h[1-6]|button|dt|dd|section|article|ul|ol|table)\b[^>]*>|<\s*/\s*(?:p|div|li|tr|td|th|h[1-6]|button|dt|dd)\s*>")
CHROME = re.compile(r"(?i)^(part\s*(number|no\.?|#)|description|availability|qty|quantity|price|in stock|out of stock|discontinued|"
                    r"add to (basket|cart)|ref|item|illus\.? part|no\.? no\.? description|.*no longer (makes|available).*)$")
FLOW_ITEM = re.compile(r"^#?\s*(\d{1,3}[A-Z]?|NI)(?:\s+.*\bdiagram)?$", re.I)
FLOW_PART = re.compile(r"(?i)^part\s*(?:#|no\.?|number)\s*:?\s*([A-Za-z0-9][\w./-]*)$")
FLOW_INLINE = re.compile(r"^([A-Z0-9][A-Z0-9./-]*)\s+(.*[A-Za-z].*)$")


def html_lines(doc):
    doc = re.sub(r"(?is)<(script|style|svg|noscript)(?=[\s>/]).*?</\1\s*>", " ", doc)
    doc = re.sub(r"(?is)<!--.*?-->", " ", doc)
    doc = BLOCK.sub("\n", doc)
    doc = html.unescape(re.sub(r"<[^>]+>", " ", doc)).translate(DASH)
    return [re.sub(r"[ \t\xa0]+", " ", l).strip() for l in doc.splitlines() if re.sub(r"[ \t\xa0]+", " ", l).strip()]


def _strong_code(s):
    return is_code(s) and len(s) >= 5 and sum(c.isdigit() for c in s) >= 3


def flow(lines):
    found, item, pending, want_desc = [], None, None, None
    for i, l in enumerate(lines):
        if CHROME.match(l):
            continue
        m = FLOW_ITEM.match(l)
        if m:
            item, pending, want_desc = ([] if m[1].upper() == "NI" else [m[1]]), None, None
            continue
        m = FLOW_PART.match(l)
        if m and pending and _strong_code(m[1]):
            found.append((i, {"items": item or [], "name": pending, "qty": None, "part_number": m[1]})); pending = None
            continue
        if _strong_code(l):
            nxt = next((x for x in lines[i + 1:] if not CHROME.match(x)), "")
            if nxt and re.search(r"[A-Za-z]", nxt) and not FLOW_ITEM.match(nxt) and not _strong_code(nxt) and not FLOW_INLINE.match(nxt):
                want_desc, pending = (i, clean_pn(l)), None   # shop list: the description follows the code
            elif pending:
                found.append((i, {"items": item or [], "name": pending, "qty": None, "part_number": clean_pn(l)})); pending = None
            else:
                want_desc = (i, clean_pn(l))
            continue
        m = FLOW_INLINE.match(l)
        if m and _strong_code(m[1]):
            name = f"{pending} — {m[2]}" if pending and item is not None and not _strong_code(pending) else m[2]
            found.append((i, {"items": item or [], "name": name, "qty": None, "part_number": m[1]}))
            continue
        if want_desc and re.search(r"[A-Za-z]", l):
            found.append((want_desc[0], {"items": item or [], "name": l, "qty": None, "part_number": want_desc[1]})); want_desc = None
            continue
        pending = l
    rows, run = [], []
    for k, (i, r) in enumerate(found):          # keep runs of >= 3 rows close together: lone codes in page chrome drop out
        if run and i - found[k - 1][0] > 8:
            rows += run if len(run) >= 3 else []; run = []
        run.append(r)
    rows += run if len(run) >= 3 else []
    return rows, []
