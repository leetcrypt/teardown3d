# Stage 06 — assemble + explode plan (build123d, gpu-host)

## Input
`04-extract/parts.json`, `05-model-parts/geometry.json` + parts, exploded-view pages in `04/pages/`.

## Process
1. Initial placement: Claude reads the exploded-view page(s) → for each part a position, explode axis and
   stacking order (the manual's exploded drawing already shows these).
2. Assembled pose: collapse along the explode vectors; resolve interpenetration with build123d
   boolean-intersection volume (> 0 → push along the vector).
3. Explode plan check (our simplified exview3D): a part can leave along its vector only if a sweep along
   it doesn't collide with parts that are still assembled. Otherwise reorder it, or try the opposite axis.
4. Render-and-compare (≤ 3 rounds): match the manual's view angle, Claude compares, adjusts.
5. Build a `Compound` tree (assemblies = sub-compounds, `label` = part id), then export
   `assembly.step` + `assembly.glb`. Metadata goes in glTF `extras`: name, part_number, callout, tier, notes.
   Meshing a part for the glb retries once with other tolerances (`MESH_TRIES`) after clearing the old
   triangulation; if it still fails (a sliver/degenerate face BRepMesh cannot triangulate) the error starts with
   the part id, so nobody has to bisect.

## Tests (write first)
- pure (phone): explode vectors normalized; collapse(explode(p)) == p; order respects the
  blocking graph on a fixture (lid before screws-under-lid is a failure)
- venv: two overlapping boxes get separated; sweep-collision detects a blocked path;
  glb/step node names == part ids; hierarchy and extras round-trip; a solid with a 1e-12 mm sliver face (real OCP
  None-triangulation) fails naming its part; a flaky tessellate (seam) succeeds on the retry
- contract: every geometry part has a pose

## Completion
Valid `assembly.json` + `assembly.step` + `assembly.glb` → `07`.
