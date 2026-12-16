"""OCR for image-only parts lists: engine boxes -> layout text that tables.columns() reads.

A box is (quad, text, score): quad = 4 [x, y] points clockwise from top-left (RapidOCR's order).
  layout(boxes)          pure stdlib: deskew, rows by y-clustering, x -> proportional character columns, so header
                         labels sit above their values the way `pdftotext -layout` would print them.
  ocr_layout(path, eng)  runs an engine (default: RapidOCR, gpu-host venv) and returns layout text, or None if there is
                         no engine. Tests pass a fake engine.
Wrong numbers are worse than none: a box with a digit in it under MIN_SCORE is dropped, so its cell reads as empty
(part number None, reported) instead of a guessed digit.
"""
import math
import re
import statistics as st

MIN_SCORE = 0.90   # digits below this are dropped (real misreads seen at 0.50-0.88; clean digits score >= 0.98)
GUTTER = 2         # tables.columns() splits header labels on 2+ spaces


def _geom(q):
    xs, ys = [p[0] for p in q], [p[1] for p in q]
    (x0, y0), (x1, y1) = q[0], q[1]
    ang = math.atan2(y1 - y0, x1 - x0) if x1 != x0 else 0.0
    return min(xs), max(xs), sum(ys) / 4, max(ys) - min(ys), ang


def layout(boxes, min_score=MIN_SCORE, report=False):
    """Layout text from OCR boxes. report=True -> (text, [dropped low-confidence texts])."""
    keep, dropped = [], []
    for q, t, s in boxes:
        t = (t or "").strip()
        if not t:
            continue
        if any(c.isdigit() for c in t) and s < min_score:
            dropped.append(t)
            continue
        x0, x1, yc, h, ang = _geom(q)
        keep.append({"t": t, "x0": x0, "x1": x1, "yc": yc, "ang": ang, "h0": h})
    if not keep:
        return ("", dropped) if report else ""
    # page skew from the top edges of wide boxes (single digits have no reliable angle)
    wide = [b["ang"] for b in keep if b["x1"] - b["x0"] > 2 * max(b["h0"], 1)]
    skew = st.median(wide) if wide else 0.0
    tn, cs = math.tan(skew), math.cos(skew)
    for b in keep:
        b["y"] = b["yc"] - (b["x0"] + b["x1"]) / 2 * tn          # centre on the deskewed grid
        b["h"] = max((b["h0"] - (b["x1"] - b["x0"]) * abs(tn)) / cs, 1.0)   # height without the tilt
    # rows: a box joins the row if its centre lies within half the row's typical height (smaller of the two)
    rows = []
    for b in sorted(keep, key=lambda b: b["y"]):
        r = rows[-1] if rows else None
        if r and abs(b["y"] - r["y"]) <= 0.5 * min(b["h"], r["h"]) + 1:
            r["b"].append(b)
            r["y"] = st.median(x["y"] for x in r["b"]); r["h"] = st.median(x["h"] for x in r["b"])
        else:
            rows.append({"y": b["y"], "h": b["h"], "b": [b]})
    # character width: median px per glyph over boxes with a few glyphs
    per = [(b["x1"] - b["x0"]) / len(b["t"]) for b in keep if len(b["t"]) >= 3] or [(b["x1"] - b["x0"]) / len(b["t"]) for b in keep]
    cw = max(st.median(per), 1e-6)
    xmin = min(b["x0"] for b in keep)
    out = []
    for r in rows:
        line = ""
        for b in sorted(r["b"], key=lambda b: b["x0"]):
            col = round((b["x0"] - xmin) / cw)
            if line:
                col = max(col, len(line) + GUTTER)
            line = line.ljust(col) + b["t"]
        out.append(line)
    text = "\n".join(out)
    return (text, dropped) if report else text


_ENGINE = None


def rapid_engine():
    """The RapidOCR engine as path -> boxes, or None when it is not installed (phone side)."""
    global _ENGINE
    if _ENGINE is None:
        try:
            import numpy as np
            from PIL import Image
            from rapidocr import RapidOCR
        except ImportError:
            _ENGINE = False
            return None
        eng = RapidOCR(params={"Global.log_level": "error"})

        def run(path):
            with Image.open(path) as im:                 # palette PNGs give zero boxes unless converted to RGB
                r = eng(np.array(im.convert("RGB")))
            if not r.txts:
                return []
            return [([[float(x), float(y)] for x, y in q], t, float(s)) for q, t, s in zip(r.boxes, r.txts, r.scores)]
        _ENGINE = run
    return _ENGINE or None


def ocr_layout(image_path, engine=None, report=False):
    """Layout text for an image, or None if no OCR engine is available. engine=False forces 'none'."""
    eng = rapid_engine() if engine is None else engine
    if not eng:
        return None
    return layout(eng(str(image_path)), report=report)


def callouts(text):
    """Bare callout numbers in OCR'd text (exploded-view pages): ordered, unique."""
    seen = []
    for t in re.findall(r"(?<![\w./-])\d{1,3}[A-Z]?(?![\w./-])", text):
        if t not in seen:
            seen.append(t)
    return seen


if __name__ == "__main__":    # python3 -I ocr.py <image>...  -> layout text (+ dropped low-confidence numbers on stderr)
    import sys
    for p in sys.argv[1:]:
        res = ocr_layout(p, report=True)
        if res is None:
            sys.exit("no OCR engine (RapidOCR is installed in the gpu-host venv only)")
        print(res[0])
        if res[1]:
            print(f"{p}: dropped {len(res[1])} low-confidence boxes: {res[1]}", file=sys.stderr)
