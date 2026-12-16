# What runs where

| Work | Host | Why |
|---|---|---|
| vision, dorking, PDF triage, viewer build | phone | no heavy deps |
| build123d + bd_warehouse + Docling (`~/opt/teardown3d/.venv`, uv) | gpu-host | x86_64 wheels for OCP; phone has Python 3.13 on aarch64 and no OCP wheel confirmed |
| SearXNG (JSON format enabled, tailnet-only) | gpu-host | scriptable search for 03 |
| SAM 3, TRELLIS.2 / Hunyuan3D-2.1 / PartCrafter | gpu-host | CUDA; one model loaded at a time on 8 GB |
| Blender headless (`blender -b -P`) + blender-mcp | gpu-host | 08 only |

Installed on gpu-host 2026-11-30 (all user-space, under `~/opt/teardown3d`): `.venv` (Python 3.12: build123d 0.13,
bd_warehouse 0.4, trimesh, Pillow, playwright) · `js/` (three 0.180, esbuild) · `xvfb/` (unpacked RPMs) · flatpak --user
FreeCAD 1.1.4 and Blender 5.3. Not installed (not needed yet): Docling, SearXNG, SAM 3, TRELLIS.2, PartCrafter, MCP servers.
- OCR (2026-12-04, stage 04): `~/.local/bin/uv pip install --python ~/opt/teardown3d/.venv/bin/python rapidocr onnxruntime`
  as the normal user → rapidocr 3.10.0, onnxruntime 1.32.0 (CPU provider), opencv-python-headless 5.1, pyclipper,
  shapely, omegaconf. Models are in `.venv/lib/python3.12/site-packages/rapidocr/models/` (no download at run time).
  Check: `tools/ts.sh 'python3 -I stages/04-extract/ocr.py <image>'`. Not on the phone: there images stay "needs OCR".
- Headless Chromium = **software GL only** (GPU WebGL wedged the card 2026-10-14). Blender GPU goes through `vt-lock gpu --`.
- FreeCAD pictures need Xvfb :97 (Qt offscreen has no GL).
- `tools/ts.sh '<cmd>'` syncs the workspace (never runs/) and runs in the venv as the normal user.

Transport: phone ssh by tailnet IP `$T3D_HOST` (no Host aliases from proot);
rsync the run dir there and back.
