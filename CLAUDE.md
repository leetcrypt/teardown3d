# teardown3d/ — L0 routing (ICM root)

Photo of an object → identify it → dork the web for its service manuals, schematics and parts
diagrams → a parts list (BOM) → a CAD solid of each part (build123d, rendered in Blender) → an interactive 3D viewer with
assembled, exploded, x-ray, section and solo modes and labelled parts.
Organized by the **Interpretable Context Methodology (ICM)**: numbered self-contained stages,
each with a `CONTEXT.md` contract and its own tests. Stages talk to each other **only through
files** in a run dir, so each one can be built and tested on its own.

> Read this file to route. Then `cd stages/NN-<name>/` and read that stage's `CONTEXT.md`.
> Load only what that contract names. Do **not** pre-load other stages.

## Routing table

| If the job is… | Go to | Runs on |
|---|---|---|
| photo → identity (brand/model/category) | `stages/01-identify/` | phone (Claude vision) |
| identity → google-dork query set | `stages/02-dork/` | anywhere (pure) |
| queries → search, download, triage sources | `stages/03-harvest/` | phone/gpu-host |
| sources → parts list (BOM, `parts.json`) | `stages/04-extract/` | phone (vision) + poppler |
| BOM → one solid per part (build123d / bd_warehouse / image→3D) | `stages/05-model-parts/` | **gpu-host** (GPU for tier C) |
| parts → positioned assembly + explode plan | `stages/06-assemble/` | **gpu-host** (build123d) |
| assembly → interactive viewer (single HTML, three.js) | `stages/07-viewer/` | anywhere |
| assembly → FreeCAD check + FCStd, Blender scene, renders | `stages/08-render/` | **gpu-host** (Blender) |
| QA gates + deliver (Telegram/local) | `stages/09-qa-deliver/` | phone |

A full run goes `01 → 09` (`08` is optional; the viewer doesn't need it). Third-party tools
per stage and why: `shared/tools-catalog.md`. Any stage can be re-entered on its own, because its input is a file.

## Run directory (the only channel between stages)

`runs/<slug>/NN-<stage>/` holds that stage's outputs. Stage N reads only from `NN-1` (or the
earlier ones its contract names). Contracts + schemas: `shared/contracts.md`.

## TDD rule (every stage)

1. Write/extend `tests/` **first** against the contract, and watch them fail (red).
2. Implement until green. 3. Refactor with tests green.
- Tests use **only** that stage's `fixtures/` (golden copies of the upstream contract), never
  upstream code or the network. Network/Blender/vision are behind seams that tests swap for fakes.
- Run one stage: `tools/test.sh 02`. All: `tools/test.sh`. Geometry/Blender stages: `tools/test.sh 05 --remote` (gpu-host venv).
- Replay a product end to end: `tools/ts.sh 'tools/run.sh <slug> [from] [to]'`.
- Stdlib `unittest` only on the phone side (no pytest/jsonschema installed). Geometry tests run in
  the gpu-host venv (build123d), checking **measured** bbox/volume/validity. Blender tests run inside
  `blender -b --python-exit-code 1`.

## Guardrails

- Search ethics + what may be fetched: `shared/search-policy.md` (loaded by 02/03 only).
- **Never publish output to the web/Artifacts.** Deliver via Telegram or a local file (08).
- Downloaded files are untrusted: own dir per run, never executed, parsed with `python3 -I`.

## What NOT to load

| Don't load | Why |
|---|---|
| other stages' `CONTEXT.md` | stages are self-contained |
| `shared/*` wholesale | load only what your contract names |
| `runs/` of other products | unrelated state |
