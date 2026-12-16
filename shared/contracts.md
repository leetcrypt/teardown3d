# Handoff contracts (the only coupling between stages)

Every stage reads files, writes files, and validates both with `shared/lib/contracts.py`.
A stage **refuses to start** if its input fails validation, and **must not finish** with
invalid output. Each contract has a `schema` version string; bump it on breaking change and
update the fixtures of the stage that consumes it.

```
runs/<slug>/
  01-identify/   identity.json  photo.<ext>  crops/
  02-dork/       queries.json
  03-harvest/    sources.json   files/<sha256>.<ext>   (untrusted)
  04-extract/    parts.json     pages/  (exploded-view + parts-table page renders)
  05-model-parts/ geometry.json parts/<id>.step parts/<id>.glb parts/<id>.py (build123d source)
  06-assemble/   assembly.json  assembly.step  assembly.glb
  07-viewer/     viewer.html    (single self-contained file)
  08-render/     model.blend    renders/*.png  explode.mp4      (optional)
  09-qa-deliver/ qa.json
```

## identity.json — `teardown3d.identity/1`  (01 → 02)
`category` str · `brand` str|null · `model` str|null · `model_candidates` [str] ·
`visible_text` [str] (nameplate/OCR) · `confidence` 0..1 · `confirmed` bool · `photo` path.
**Gate:** downstream proceeds only if `confirmed` or `confidence >= 0.8`.

## queries.json — `teardown3d.queries/1`  (02 → 03)
`queries`: [{`id` "Q001"…, `intent` ∈ INTENTS, `query` str, `priority` 1..5 (1 = best),
`backend_hint` "dork"|"plain"}]. Unique ids, unique query text, ≤ 32 words each.
INTENTS = service_manual, parts_diagram, schematic, cad, teardown, fcc, patent, datasheet.

## sources.json — `teardown3d.sources/1`  (03 → 04)
`sources`: [{`id` "S1"…, `url`, `title`, `intent`, `query_id`, `sha256`, `path` (under
`files/`), `mime`, `pages` int|null, `relevance` 0..1, `fetched_at` ISO-8601, `query_text` str (optional)}].

## parts.json — `teardown3d.bom/1`  (04 → 05, 06, 07)  ← the central contract
`product` {brand, model, name} · `units` "mm" ·
`parts`: [{`id` "P001"/"A01" · `name` · `kind` part|assembly|fastener · `parent` id|null ·
`qty` int ≥ 1 · `part_number` str|null · `callout` str|null (number on the exploded view) ·
`dims` {x,y,z > 0, `source`, `confidence`}|null · `shape_hint` (box, cylinder, plate, shaft,
gear, spring, pcb, `fastener:M4x12`, custom) · `material` · `color` "#rrggbb" ·
`sources` ["S3#p14"] · `notes` · `order` [ORDER] · `sold_in` [ids]|null (part only sold inside another)}].
ORDER: {`type` direct|search|phone, `vendor`, `sku`, `url` https, `price`|null, `note`|null}. `direct` needs `verified`
{status 200, sku_found, fit_found, in_stock true|false|null, checked_at} from the link checker, plus `fit`: a phrase proving the page is for THIS product (outside nav menus); `phone` needs `tel` (+E.164) and `source`. Never guess a link.
Rules: unique ids · parent exists and is an `assembly` · no cycles · every `sources` ref names
a real `sources.json` id.

## geometry.json — `teardown3d.geometry/1`  (05 → 06)
`parts`: {part_id: {`glb` parts/<id>.glb, `step` parts/<id>.step|null (null for tier C meshes),
`tier` A_cad|B_parametric|C_image3d|D_placeholder, `bbox_mm` [x,y,z] (measured), `volume_mm3`|null,
`valid_solid` bool, `script` path|null, `generator` e.g. "bd_warehouse.fastener.SocketHeadCapScrew",
`solids` int ≥ 1 (measured count of disconnected solids; absent = not measured, read as 1), `multi_solid` str|null
(why this part really is several pieces)}}. Every non-assembly BOM part has an entry.
`solids` > 1 is an error unless `multi_solid` gives a reason. `volume_mm3` < 0.01 is an error (empty boolean result).
`bbox_mm` within ±15 % of `dims` when dims are known (tier D exempt).

## assembly.json — `teardown3d.assembly/1`  (06 → 07, 08)
`instances`: {"<part_id>_<n>": {`part`, `position` [x,y,z] mm, `rotation` [x,y,z] deg, `explode` {`vector`
unit [x,y,z], `distance` mm, `order` int}}} · `glb` · `step` · `overlaps` [{a,b,mm3}].
One instance per `qty`. Explode order: 0 moves first. Node names in `assembly.glb` == instance ids
(`[A-Za-z0-9_]` only, because three.js strips other characters). `assembly.step` is the CAD deliverable.

## products/<slug>/ (committed, authored by the agent — the recorded side of each seam)
`recognition.json` (01 vision) · `hits.json` (03 search: [{`url`, `title`, `intent`, `query_id`, `as` "page"?, `sid`?,
`query_text`? = the query actually sent when it was reworded from `query_id`'s text}]) · `curation.json` (04: dims, materials, ordering) ·
`parts.py` (05 build123d) · `placement.py` (06 poses + explode). Re-running a product replays these.
