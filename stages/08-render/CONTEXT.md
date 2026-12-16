# Stage 08 — Blender render (optional, gpu-host)

## Input
`06-assemble/assembly.glb` + `assembly.json`, `04-extract/parts.json` (materials/colours).

## Process
1. `blender -b --python-exit-code 1 -P build_scene.py -- <run>`: import glb, give each part a material from
   `material`/`color`, add empties for assemblies, keyframe the explode animation from `assembly.json`.
2. Renders: assembled, exploded, turntable; Eevee by default (Cycles only if asked), one GPU job at
   a time through `vt-lock`.
3. Save `model.blend`. For interactive polishing, Claude can drive a live Blender via **blender-mcp**.

## Tests (write first, in blender -b)
- every glb node comes in as an object named by part id; hierarchy kept
- frame 0 = assembled pose, last frame = fully exploded (positions == assembly.json ±0.1 mm)
- materials assigned from parts.json colours
- render script makes N pngs of the right size (tiny resolution in tests)

## Completion
`model.blend` + `renders/` → `09`.
