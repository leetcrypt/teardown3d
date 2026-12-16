# Stage 04 — extract (sources → BOM)

## Input
`03-harvest/sources.json` + `files/`. Untrusted: parse with `python3 -I`, never execute.

## Process
1. **Docling** (gpu-host venv) per PDF: layout + TableFormer tables + figure export + RapidOCR for
   scanned pages. Behind the `DocParser` seam; phone fallback = `pdftotext -layout` + `pdftoppm`.
   Candidate pages: tables whose header looks like `ref|item|part no|qty|description`, plus figures.
2. Parts tables → rows from Docling's table JSON. Claude vision on the page render only when the
   table came out broken.
3. Exploded-view pages → callout numbers ↔ table rows; infer the assembly hierarchy (sub-assemblies).
4. Dimensions: from tables/drawings/datasheets when stated; otherwise scale estimates from a
   known reference (e.g. a fastener size) with low `confidence`.
5. Merge across sources (same part_number → one part, union sources).

6. Ordering: `curation.json` proposes links; `order_links.py` fetches each one. A `direct` link survives only if the page shows
   the SKU **and** a fit phrase for this product; wrong-fit and dead links are dropped, blocked pages become `search`.
   Parts with a number also get the manual's parts phone line. (Docling is not wired up yet: `pdftotext` was enough so far.)

7. **Image-only parts lists → OCR** (`ocr.py`, RapidOCR CPU, gpu-host venv only). `make_reader` sends .png/.jpg/.jpeg/.webp
   through `ocr_layout()` → layout text (rows by deskewed y-clustering, x → proportional character columns) → `tables.columns()`
   like `pdftotext -layout`. No engine (phone) → the old "needs OCR" warning. Debug: `tools/ts.sh 'python3 -I stages/04-extract/ocr.py <img>'`.
   - Render PDFs at **300 dpi** for OCR (Wilton p1: 15/15 at 300 dpi, 14/15 + 2 dropped at 150 dpi).
   - **Confidence rule:** any OCR box containing a digit with score < `ocr.MIN_SCORE` (0.90) is dropped, so the cell reads empty
     (number missed, listed on stderr) instead of guessed. Clean digits score ≥ 0.98; misreads seen at 0.50–0.88.
   - Misreads that pass the threshold are still caught: a curated `part_number` that differs raises in `build_bom`
     (`override: true` keeps the hand-typed one), and OCR + HTML rows that disagree for a callout are treated as variants: not filled.
   - Exploded-view images (Sears `PLDM/…` PNGs) carry callout numbers only, no table: `ocr.callouts(text)` lists them.

## Output
`parts.json` (`teardown3d.bom/1`) + `pages/` renders used as evidence.

## Tests (write first)
- table parser: fixture text page → expected rows (ref, part no, desc, qty)
- callout linker: callouts {1..12} ↔ rows, unmatched reported
- merge: two sources same part_number → one part, two sources
- hierarchy: "Motor assembly (incl. 5–9)" → A-node with children
- fastener parse: "Screw M4x12" → kind fastener, shape_hint `fastener:M4x12`, dims derived
- output validates (dup id / dangling parent / cycle fixtures must fail)

## Completion
Valid `parts.json` with ≥ 1 part → `05`. Show the user the BOM before modelling (checkpoint).
