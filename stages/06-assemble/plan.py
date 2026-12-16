"""Pure explode-plan maths (no CAD kernel)."""
import math


def expand(place, bom):
    known, out = {p["id"] for p in bom["parts"]}, {}
    for pid, poses in place.items():
        if pid not in known:
            raise ValueError(f"placement for unknown part {pid}")
        for n, i in enumerate(poses, 1):
            L = math.hypot(*i["vec"])
            if not L:
                raise ValueError(f"{pid}: zero explode vector")
            out[f"{pid}_{n}"] = {"part": pid, "position": list(i["pos"]), "rotation": list(i["rot"]), "explode": {
                "vector": [round(v / L, 6) for v in i["vec"]], "distance": i["dist"], "order": i["order"], "follow": i.get("follow")}}
    for k in out:
        seen, cur = set(), k
        while cur:
            if cur in seen or cur not in out:
                raise ValueError(f"{k}: bad follow chain at {cur}")
            seen.add(cur)
            cur = out[cur]["explode"]["follow"]
    return out


def disp(k, inst, T):
    """Displacement of instance k at timeline T (stage n runs T = n..n+1)."""
    e = inst[k]["explode"]
    f = min(1, max(0, T - e["order"])) * e["distance"]
    base = disp(e["follow"], inst, T) if e.get("follow") else [0, 0, 0]
    return [b + f * v for b, v in zip(base, e["vector"])]


def explode(i, t):
    e = i["explode"]
    return [p + v * e["distance"] * t for p, v in zip(i["position"], e["vector"])]


def collapse(pos, i, t):
    e = i["explode"]
    return [p - v * e["distance"] * t for p, v in zip(pos, e["vector"])]


def stage_t(t, order, stages):
    """Global 0..1 slider -> this stage's own 0..1 progress."""
    return min(1, max(0, t * stages - order))


def boxes_touch(a, c, eps=1e-6):
    return all(a[k] < c[k + 3] - eps and c[k] < a[k + 3] - eps for k in range(3))
