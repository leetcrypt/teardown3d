"""Stage 09: cross-stage check -> qa.json; collects deliverables.  CLI: qa.py <run_dir>"""
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared/lib"))
import contracts as C  # noqa: E402


def route(p):
    t = {o["type"] for o in p["order"]}
    return "direct" if "direct" in t else "phone" if "phone" in t else "in_assembly" if p.get("sold_in") else "search_only" if t else "none"


def report(bom, geo, asm, source_ids):
    errs = C.validate_bom(bom, source_ids) + C.validate_geometry(geo, bom) + C.validate_assembly(asm, bom)
    errs += [f"overlap {o['a']} / {o['b']}: {o['mm3']} mm3" for o in asm.get("overlaps", [])] + [f"blocked {a} by {b}" for a, b in asm.get("blocked", [])]
    real, order = [p for p in bom["parts"] if p["kind"] != "assembly"], {k: [] for k in ("direct", "phone", "in_assembly", "search_only", "none")}
    for p in real:
        order[route(p)].append(p["id"])
    asms = {k: [] for k in order}
    for p in bom["parts"]:
        if p["kind"] == "assembly":
            asms[route(p)].append(p["id"])
    by, via = {p["id"]: p for p in bom["parts"]}, {"direct": [], "phone": [], "none": []}
    for pid in order["in_assembly"]:
        best = {route(by[a]) for a in by[pid].get("sold_in") or [] if a in by}
        via["direct" if "direct" in best else "phone" if "phone" in best else "none"].append(pid)
    po = [o["type"] for o in bom["product"].get("order", [])]
    return {"errors": errs, "parts": len(real), "instances": len(asm["instances"]), "tiers": dict(Counter(g["tier"] for g in geo["parts"].values())),
            "basis": dict(Counter(p.get("basis", "unstated") for p in real)), "ordering": order, "assemblies": asms, "via_assembly": via,
            "product_orders": {"direct": po.count("direct"), "phone": po.count("phone")}}


def render_checks(run):
    """(errors, warnings) about stage 08: stale outputs are errors (they show an older model); a skipped or CPU
    Blender render is only a warning, so a busy GPU never blocks QA."""
    d, errs, warn = Path(run) / "08-render", [], []
    if not d.is_dir():
        return [], ["08 not run: no FreeCAD check or renders"]
    step = (Path(run) / "06-assemble/assembly.step").stat().st_mtime
    for f in ("freecad.json", "blender.json", "assembled.png", "exploded.png", "freecad.png"):
        if (d / f).exists() and (d / f).stat().st_mtime < step - 1:
            errs.append(f"08-render/{f} is older than 06-assemble/assembly.step: re-run 08")
    st = json.loads((d / "render.json").read_text()) if (d / "render.json").exists() else {}
    if st.get("freecad", "ok") != "ok" or not (d / "freecad.json").exists():
        errs.append(f"FreeCAD check {st.get('freecad', 'produced nothing')}: see 08-render/freecad.log")
    b = st.get("blender", "gpu" if (d / "blender.json").exists() else "not run")
    if b != "gpu":
        warn.append(f"Blender {b}" + ("" if b == "cpu-fallback" else ": no Blender renders in this delivery"))
    return errs, warn


if __name__ == "__main__":
    run = Path(sys.argv[1])
    rd = lambda p: json.loads((run / p).read_text())
    r = report(rd("04-extract/parts.json"), rd("05-model-parts/geometry.json"), rd("06-assemble/assembly.json"), {s["id"] for s in rd("03-harvest/sources.json")["sources"]})
    e, w = render_checks(run)
    r["errors"] += e; r["warnings"] = w
    for x in w:
        print("warning:", x)
    out = run / "09-qa-deliver"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    for f, n in {"07-viewer/viewer.html": f"{run.name}.html", "06-assemble/assembly.step": f"{run.name}.step", "08-render/model.FCStd": f"{run.name}.FCStd", "08-render/model.blend": f"{run.name}.blend",
                 "08-render/assembled.png": f"{run.name}-assembled.png", "08-render/exploded.png": f"{run.name}-exploded.png"}.items():
        if (run / f).exists():
            shutil.copy(run / f, out / n)
    (out / "qa.json").write_text(json.dumps(r, indent=1))
    print(json.dumps({k: ({a: len(b) for a, b in v.items()} if k in ("ordering", "assemblies", "via_assembly") else v) for k, v in r.items()}))
    sys.exit(bool(r["errors"]))
