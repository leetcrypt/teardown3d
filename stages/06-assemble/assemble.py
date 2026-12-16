"""Stage 06: part solids + placement.py -> assembly.json/.step/.glb.  CLI: assemble.py <product_dir> <run_dir>"""
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import build123d as b
import numpy as np
import trimesh
from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
from OCP.BRepTools import BRepTools

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "shared/lib"), str(HERE)]
import contracts as C  # noqa: E402
import plan as P  # noqa: E402

TOL_MM3 = 0.5


def box(s, move=(0, 0, 0)):
    bb = s.bounding_box()
    return (bb.min.X + move[0], bb.min.Y + move[1], bb.min.Z + move[2], bb.max.X + move[0], bb.max.Y + move[1], bb.max.Z + move[2])


def common(a, c):
    v = 0.0
    for x, y in itertools.product(a.solids(), c.solids()):
        r = x.intersect(y)
        if r is None:
            continue
        items = r if isinstance(r, (list, tuple)) else [r]
        v += sum(s.volume for i in items for s in i.solids())
    return v


def overlaps(solids):
    out, bx = [], {k: box(s) for k, s in solids.items()}
    for a, c in itertools.combinations(solids, 2):
        if P.boxes_touch(bx[a], bx[c]):
            v = common(solids[a], solids[c])
            if v > TOL_MM3:
                out.append({"a": a, "b": c, "mm3": round(v, 2)})
    return out


def blocked(solids, inst, steps=16):
    """Replay the explode timeline; report (mover, obstacle) pairs that newly collide on the way."""
    bad, bx = [], {k: box(s) for k, s in solids.items()}
    zero = [0, 0, 0]
    hit0 = {(o["a"], o["b"]) for o in overlaps(solids)}
    prev = {k: zero for k in solids}
    for stage in range(max(i["explode"]["order"] for i in inst.values()) + 1):
        for n in range(1, steps + 1):
            now = {k: P.disp(k, inst, stage + n / steps) for k in solids}
            moved = {k for k in solids if any(abs(x - y) > 1e-9 for x, y in zip(now[k], prev[k]))}
            b_now = {k: tuple(v + now[k][j % 3] for j, v in enumerate(bx[k])) for k in solids}
            for a, c in itertools.combinations(solids, 2):
                rel = [(x - y) - (p - q) for x, y, p, q in zip(now[a], now[c], prev[a], prev[c])]
                if (a not in moved and c not in moved) or max(map(abs, rel)) < 1e-9 or (a, c) in hit0 or not P.boxes_touch(b_now[a], b_now[c]):
                    continue
                pair = (a, c) if inst[a]["explode"]["order"] <= inst[c]["explode"]["order"] and a in moved else (c, a)
                if pair not in bad and common(b.Pos(*now[a]) * solids[a], b.Pos(*now[c]) * solids[c]) > 5 * TOL_MM3:
                    bad.append(pair)
            prev = now
    return bad


def matrix(i):
    t = b.Location(tuple(i["position"]), tuple(i["rotation"])).wrapped.Transformation()
    m = np.eye(4)
    for r in range(3):
        for c in range(4):
            m[r, c] = t.Value(r + 1, c + 1)
    return m


MESH_TRIES = ((0.12, 0.25), (0.04, 0.5))   # (linear mm, angular rad); the 2nd is the one retry


def mesh(s, name, tries=MESH_TRIES):
    """Tessellate every solid of one part. BRepMesh can leave a face (e.g. a 1 mm sliver) without a triangulation,
    which build123d reports as "'NoneType' object has no attribute 'NbNodes'": drop the old triangulation and retry
    once with other tolerances, then fail naming the part."""
    why = []
    for tol, ang in tries:
        try:
            ms = []
            for x in s.solids():
                BRepTools.Clean_s(x.wrapped)
                v, f = x.tessellate(tol, ang)
                ms.append(trimesh.Trimesh([(p.X, p.Y, p.Z) for p in v], f, process=True))
            m = trimesh.util.concatenate(ms) if ms else None
            if m is not None and len(m.faces):
                return m
            why.append(f"tol={tol}/ang={ang}: empty mesh")
        except Exception as e:  # noqa: BLE001 - OCP raises anything here; we re-raise with the part name
            why.append(f"tol={tol}/ang={ang}: {type(e).__name__}: {e}")
    raise RuntimeError(f"{name}: could not mesh this part for the glb ({'; '.join(why)}). "
                       f"Look for a sliver or degenerate face in its parts.py shape")


def write_glb(path, parts, inst, meta):
    sc = trimesh.Scene(base_frame="world")
    root = np.diag([.001, .001, .001, 1]) @ np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])  # mm Z-up -> m Y-up
    sc.graph.update(frame_to="root", frame_from="world", matrix=root)
    for pid, s in parts.items():
        m, info = mesh(s, pid), meta.get(pid, {})
        rgb = [int(info.get("color", "#888888")[k:k + 2], 16) / 255 for k in (1, 3, 5)]
        rgb = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]   # glTF wants linear
        metal = any(w in (info.get("material") or "") for w in ("steel", "iron", "alumin", "copper", "brass"))
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=pid, baseColorFactor=[*rgb, 1.0], metallicFactor=.55 if metal else 0.0, roughnessFactor=.45 if metal else .7))
        m.metadata = {k: info.get(k) for k in ("name", "part_number", "callout", "material") if info.get(k)}
        sc.geometry[pid] = m
    for k, i in inst.items():
        sc.graph.update(frame_to=k, frame_from="root", matrix=matrix(i), geometry=i["part"])
    path.write_bytes(sc.export(file_type="glb"))


def write_step(path, solids, meta):
    """One uniquely named product per instance. Geometry is copied: shared shapes would share one name."""
    def own(x, label, color):
        c = b.Solid(BRepBuilderAPI_Copy(x.wrapped, True, False).Shape())
        c.label, c.color = label, color
        return c
    kids = []
    for k, s in solids.items():
        col, xs = b.Color(meta.get(k.rpartition("_")[0], {}).get("color", "#888888")), s.solids()
        kids.append(own(xs[0], k, col) if len(xs) == 1 else b.Compound(label=k, children=[own(x, f"{k}_s{n}", col) for n, x in enumerate(xs, 1)]))
    b.export_step(b.Compound(label=path.stem, children=kids), str(path))


def main(prod, run):
    bom = json.loads((run / "04-extract/parts.json").read_text())
    meta, out = {p["id"]: p for p in bom["parts"]}, run / "06-assemble"
    out.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("t3d_place", prod / "placement.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    inst = P.expand(mod.PLACE, bom)
    parts = {p: b.import_step(str(run / "05-model-parts/parts" / f"{p}.step")) for p in mod.PLACE}
    solids = {k: b.Location(tuple(i["position"]), tuple(i["rotation"])) * parts[i["part"]] for k, i in inst.items()}
    ov = overlaps(solids)
    allow = getattr(mod, "CAPTIVE", {})
    bl = [x for x in blocked(solids, inst) if tuple(k.rpartition("_")[0] for k in x) not in allow]
    doc = {"schema": "teardown3d.assembly/1", "instances": inst, "glb": "assembly.glb", "step": "assembly.step", "overlaps": ov, "blocked": [list(x) for x in bl],
           "captive": [{"mover": a, "obstacle": c, "why": w} for (a, c), w in allow.items()]}
    errs = C.validate_assembly(doc, bom)
    if errs:
        sys.exit("ASSEMBLY INVALID:\n  " + "\n  ".join(errs))
    write_glb(out / "assembly.glb", parts, inst, meta)
    write_step(out / "assembly.step", solids, meta)
    (out / "assembly.json").write_text(json.dumps(doc, indent=1))
    print(len(inst), "instances; overlaps:", [(o["a"], o["b"], o["mm3"]) for o in ov], "blocked:", bl)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
