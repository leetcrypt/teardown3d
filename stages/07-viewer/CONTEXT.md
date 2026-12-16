# Stage 07 — interactive viewer (three.js, single file)

## Input
`06-assemble/assembly.json` + `assembly.glb`, `04-extract/parts.json`, `03-harvest/sources.json`.

## Process
Base: three.js (vendored bundle, no CDN). Build **one self-contained `viewer.html`** with the glb inlined
(base64), so it works offline and goes over Telegram. Never hosted.
Our layer on top:
- **exploded** driven by our `assembly.json` plan (staged by `order`, slider + play), with parts following their parent
- **x-ray** = transparency with the selected part solid · **solo/isolate** · **section** = clipping plane with caps
- **annotations**: leader-line labels (callout + name), part ↔ BOM side-panel row,
  part card (part number + copy, size-basis badge, **order links / phone numbers with stock status**, sources).
- **assembly sequence** playback (reverse of explode order)

## Tests (write first)
- builder (stdlib): template injection; no external URLs in src/href (source links in cards exempt);
  file < 25 MB; embedded data == parts.json ∩ assembly.json
- browser smoke (gpu-host headless chromium): no console errors; every part id is in the scene;
  explode at 1.0 moves each part by `distance` ±1 %; clipping hides the expected parts

## Spike result (2026-11-30)
three-cad-viewer 5.x takes only its own tessellated format, no GLB, so the viewer is plain three.js (`src/app.js`, bundled by
`bundle.sh` into `vendor/`). Its explode maths must stay identical to `06-assemble/plan.py disp()`; a browser test checks that.

## Completion
`viewer.html` → `08-render` (optional) or `09`.
