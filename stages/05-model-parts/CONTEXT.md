# Stage 05 — model parts (build123d, gpu-host)

Load `shared/hosts.md`. One solid per non-assembly BOM part, using the best tier available.
Every part is checked by **measuring** it, not by looking at it (the CADSmith lesson).

| Tier | When | How |
|---|---|---|
| A_cad | STEP/IGES found in sources | `build123d.import_step`, scale to mm, check bbox against dims |
| B_parametric | dims known | fasteners/bearings/gears/threads/O-rings → **bd_warehouse** generator; everything else → Claude writes a build123d script (through **build123d-mcp** when interactive) |
| C_image3d | a clean crop of the part, no dims | SAM 3 crop → TRELLIS.2 (or Hunyuan3D-2.1 low-VRAM) → mesh scaled to estimated dims; no-docs whole-object fallback: PartCrafter (≤ 16 parts) |
| D_placeholder | nothing usable | labelled box at the BOM's dims |

## Process
1. `select_tier(part, sources)` — pure function, tested on the phone.
2. Tier B fasteners: `parse_fastener("M4x12 socket head")` → bd_warehouse class + args (pure).
3. Per part, run `parts/<id>.py` in the gpu-host venv. It writes `<id>.step` + `<id>.glb`
   (object named `<id>`) and prints a measurement JSON line.
4. Measure-and-correct loop (≤ 3 rounds): if bbox is off from dims by more than 5 %, or the solid isn't valid,
   give Claude the numbers and let it fix the script. Then fall back one tier.
5. Write `geometry.json` with measured bbox, volume, validity, solid count, tier, generator.

## One part = one solid
A part that comes out as several disconnected solids (a 0.2 mm gap, pin holes wider than the plate, a boolean
that left a fused feature floating) fails the stage, with the per-solid volumes in the message. Fix the script.
Only if the part really is several pieces sold as one part number, allow it in `parts.py`, next to `PARTS`:
`MULTI_SOLID = {"P022": (3, "why it is 3 pieces")}`. The count must match the measurement exactly, the reason is
copied into `geometry.json` `multi_solid`. Identical pieces sold as "2 pcs" are not a multi-solid part: model one
piece and set `qty` (06 makes one instance per qty). An empty or near-zero-volume result (< 0.01 mm³) also fails.

## Tests (write first)
- phone (stdlib): tier-selection matrix; fastener parser (M3–M12, lengths, head types,
  imperial `#10-32 x 1/2`); script template renders with the part's dims
- gpu-host venv: each generator's measured bbox == dims ±1 %; `is_valid`; STEP round-trip
  keeps the volume; glb re-imports with name == id; placeholder bbox == dims
- contract: every non-assembly BOM part covered; bbox within ±15 % of dims (tier C/D: ±25 %)
- solids: two boxes 0.2 mm apart = 2 solids (error unless MULTI_SOLID with the same count); empty boolean = 0 solids, fails

## Completion
Valid `geometry.json` → `06`. Report the tier mix (real CAD / parametric / AI mesh / placeholder).
