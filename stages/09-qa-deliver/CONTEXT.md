# Stage 09 — QA + deliver

## Process
0. `qa.py <run>` fails on any contract error, overlap or blocked path; it collects the deliverables.
1. Re-validate every contract in the run (chain check: ids consistent 04→05→06→07(→08)).
2. Screenshot the viewer in each mode (headless chromium) or reuse 08 renders; Claude eyeballs them.
3. `qa.json`: tier mix, parts without sources, low-confidence dims, overlaps left.
4. Deliver: `viewer.html` + `assembly.step` + (`model.blend`, renders if 08 ran) + `qa.json` summary via **Telegram or local
   path**. Never the web or Artifacts.

## Tests (write first)
- chain validator catches an id that is in parts.json but missing from assembly.json
- qa summary counts tiers correctly from fixture geometry.json
- delivery seam: dry-run prints the target and never calls the network

## Completion
User has the files + QA summary.
