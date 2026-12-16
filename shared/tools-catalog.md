# Existing tools we integrate (researched 2026-11-29)

Licences/VRAM marked (unverified) came from search snippets or mirrors. Check each repo before installing.

## Adopted

| Tool | Stage | Role | Licence | Host |
|---|---|---|---|---|
| **build123d** (OCCT kernel, Python) | 05, 06 | real B-rep solids with exact dimensions; native STEP import; STEP/glTF export; measure bbox/volume | Apache-2.0 | gpu-host |
| **bd_warehouse** | 05 | parametric fasteners (ISO metric/imperial, threads optional), bearings, gears, threads, O-rings, sprockets | Apache-2.0 | gpu-host |
| **build123d-mcp** (pzfreo) | 05 | Claude builds a part through MCP tools: run code, render a preview, measure, export | (unverified) | gpu-host |
| **three.js** 0.180 | 07 | viewer (three-cad-viewer was dropped: it cannot load GLB) | MIT | vendored |
| **FreeCAD** 1.1 | 08 | the free CAD app: opens and checks `assembly.step`, saves `.FCStd` | LGPL | gpu-host flatpak |
| **Docling** (TableFormer + layout + RapidOCR) | 04 | parts tables → rows; pulls figures (exploded views) out to disk | MIT | gpu-host |
| **RapidOCR** 3.10 (`rapidocr` + `onnxruntime` CPU, PP-OCRv6 small det/rec ONNX models bundled in the wheel) | 04 | image-only parts lists → boxes → layout text for `tables.columns()` (`stages/04-extract/ocr.py`); callout numbers on exploded views. Chosen 2026-12-04: Apache-2.0, CPU-only ONNX (~2–3 s per 2550×3300 page, no GPU, no sudo), models ship in the wheel (no runtime download), Docling can use the same engine (its RapidOCR backend), so adopting Docling later keeps it. Gotcha: palette PNGs (Sears/PartsDirect) return **zero boxes** unless converted to RGB first (`ocr.py` does). | Apache-2.0 (onnxruntime MIT, opencv-headless Apache-2.0, pyclipper MIT, shapely BSD-3) | gpu-host venv |
| **SearXNG** (self-hosted, JSON API) + `mcp-searxng` | 03 | scriptable meta-search backend; Claude WebSearch stays as the default | AGPL (self-host OK) | gpu-host |
| **SAM 3 / 3.1** | 01, 05C | text-prompted segmentation ("drill") → clean crop of the main object and its parts | SAM licence | gpu-host GPU |
| **TRELLIS.2** (8 GB community fork) / **Hunyuan3D-2.1** `--low_vram_mode` | 05C | image → mesh for parts with no CAD and no dimensions | MIT / Tencent community (unverified) | gpu-host GPU |
| **PartCrafter** | 05C | image → up to 16 separate part meshes in one frame (no-docs fallback) | MIT, ≥ 8 GB (unverified) | gpu-host GPU |
| **blender-mcp** (`mcp-for-blender`) | 08 | Claude drives a live Blender for materials, renders, exploded animation | MIT (unverified) | gpu-host |
| **Blender 4.x LTS** headless | 08 | `.blend` deliverable, beauty renders, turntable/explode animation | GPL | gpu-host |

## Considered, not adopted (yet)

| Tool | Why not |
|---|---|
| CAD-Coder / GenCAD (image → CadQuery VLM) | trained on clean single-part renders, LLaVA-7B is tight on 8 GB, research quality. Revisit as an experiment for 05B. |
| CADSmith (paper) | not a tool. We **adopt its idea**: correct generated CAD using kernel measurements (bbox, volume, validity), not just renders. |
| SAM 3D Objects | needs ~32 GB VRAM (unverified), gated checkpoints. |
| step2glb (Rust) | build123d already does STEP → glTF with names; keep as a fallback for huge assemblies. |
| Automatic exploded views (exview3D, Yu 2017) | algorithms only, no open-source code. We implement a simplified blocking-direction search in 06. |
| Tesseract (pytesseract) | needs the system `tesseract` binary (sudo/dnf) and its layout mode is weak on sparse part tables; RapidOCR is pip-only. |
| PaddleOCR (paddlepaddle) | same models as RapidOCR but a ~500 MB framework; RapidOCR runs them through onnxruntime. |
| EasyOCR / docTR | PyTorch (~2 GB, CUDA-oriented); slower on CPU. Keep the GPU free for 05C/08. |
| Surya | GPL-3.0 code + model weights under a restricted commercial licence. |
| `rapidocr-onnxruntime` 1.4.x | the older all-in-one package, superseded by `rapidocr` 3.x + a separate `onnxruntime`. |
| Commercial (Zoo text-to-CAD, CAD Exchanger, Klippa) | paid/hosted, and would send the user's data out. |
