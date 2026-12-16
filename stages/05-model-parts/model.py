"""Stage 05: products/<slug>/parts.py -> one measured solid per part.  CLI: model.py <product_dir> <run_dir>

parts.py exposes PARTS = {part_id: (callable -> solid, generator_name | None)} and, optionally,
MULTI_SOLID = {part_id: (n_solids, "why this part really is n separate pieces")}.
"""
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared/lib"))
import contracts as C  # noqa: E402

try:
    import build123d as b
except ImportError:
    b = None


def select_tier(part, has_cad=False, has_script=False, has_crop=False):
    return "A_cad" if has_cad else "B_parametric" if has_script else "C_image3d" if has_crop else "D_placeholder"


def measure(s):
    sol = s.solids() if s is not None else []
    if not sol:
        return {"bbox_mm": [0, 0, 0], "volume_mm3": 0, "valid_solid": False, "solids": 0}
    bb = s.bounding_box(optimal=True).size
    return {"bbox_mm": [round(v, 3) for v in (bb.X, bb.Y, bb.Z)], "volume_mm3": round(sum(x.volume for x in sol), 2),
            "valid_solid": all(x.is_valid and x.volume > 0 for x in sol), "solids": len(sol)}


def solid_check(pid, m, allow):
    """-> (multi_solid reason | None, errors). >1 solid is an error unless parts.py MULTI_SOLID allows that exact count."""
    n, a = m["solids"], allow.get(pid)
    if a is None:
        if n <= 1:
            return None, []
        return None, [f"{pid}: {n} solids, expected 1 (a gap, or holes wider than the part, cut it apart?). If it really "
                      f"is {n} pieces, add MULTI_SOLID = {{'{pid}': ({n}, 'why')}} to parts.py; a part sold as '{n} pcs' "
                      f"is better modelled as one solid with qty/instances"]
    want, why = a
    if not (isinstance(why, str) and why.strip()):
        return None, [f"{pid}: MULTI_SOLID entry needs a reason"]
    if want != n:
        return None, [f"{pid}: MULTI_SOLID allows {want} solids but {n} were measured"]
    return why, []


def placeholder(d):
    return b.Box(d["x"], d["y"], d["z"])


def save(s, path, label, color):
    c = b.Compound(children=[b.Solid(x.wrapped) for x in s.solids()]) if len(s.solids()) > 1 else s.solids()[0]
    c.label, c.color = label, b.Color(color)
    b.export_step(c, str(path))


def load_product(prod):
    spec = importlib.util.spec_from_file_location("t3d_parts", Path(prod) / "parts.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_parts(prod):
    return load_product(prod).PARTS


def main(prod, run):
    mod = load_product(prod)
    bom, parts, allow = json.loads((run / "04-extract/parts.json").read_text()), mod.PARTS, getattr(mod, "MULTI_SOLID", {})
    out, geo, errs = run / "05-model-parts", {}, []
    (out / "parts").mkdir(parents=True, exist_ok=True)
    for p in bom["parts"]:
        if p["kind"] == "assembly":
            continue
        fn, gen = parts.get(p["id"], (None, None))
        tier = select_tier(p, has_script=fn is not None)
        s = fn() if fn else placeholder(p["dims"])
        m = measure(s)
        why, e = solid_check(p["id"], m, allow)
        if m["solids"] > 1:
            e = [x + f" [solid volumes mm3: {', '.join(f'{v.volume:.3g}' for v in s.solids())}]" for x in e]
        errs += e
        if m["valid_solid"]:
            save(s, out / "parts" / f"{p['id']}.step", p["id"], p["color"])
        geo[p["id"]] = {"glb": None, "step": f"parts/{p['id']}.step", "tier": tier, **m, "multi_solid": why, "script": "parts.py", "generator": gen}
        print(f"  {p['id']} {p['name'][:30]:30} {tier} bbox={m['bbox_mm']} solids={m['solids']} ok={m['valid_solid']}", flush=True)
    doc = {"schema": "teardown3d.geometry/1", "parts": geo}
    (out / "geometry.json").write_text(json.dumps(doc, indent=1))
    errs += [x for x in C.validate_geometry(doc, bom) if " solids, expected 1" not in x]   # solid_check said it, with more detail
    if errs:
        sys.exit("GEOMETRY INVALID:\n  " + "\n  ".join(errs))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
