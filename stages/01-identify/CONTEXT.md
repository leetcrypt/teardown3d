# Stage 01 — identify

## Input
A photo path (+ optional user hint, e.g. "it's a Bosch drill").

## Process
1. Copy photo into `runs/<slug>/01-identify/`. Slug = `<brand>-<model>` once known, else a timestamp.
2. Claude vision: primary object (largest/most central product), category, brand, model,
   all readable text, with special attention to the **nameplate/rating label**.
   Behind the `Recognizer` seam (`recognize(photo) -> dict`) so tests use a fake.
   Optional: **SAM 3** on gpu-host with the category as the text prompt → mask + clean crop
   (`crops/primary.png`), reused by 05 tier C.
3. Normalize: tidy brand case, model-number cleanup (`O`↔`0` ambiguity → add both to
   `model_candidates`), drop text that isn't an identifier.
   Optional 02-dork hints `languages`, `electrical`, `radio` are passed through unchanged when present.
4. If `confidence < 0.8`: ask the user to confirm/correct, or to photograph the label. Then set `confirmed`.

## Output
`identity.json` (contract `teardown3d.identity/1`), validated.

## Tests (write first) — `tests/test_identify.py`
- normalizer: brand casing; whitespace/dash variants; O/0 and I/1 alternates become candidates
- primary-object pick: the most central/largest box among several detections
- gate: confidence 0.79 unconfirmed → `needs_confirmation`; confirmed → passes
- output validates; a missing `category` fails validation
- fake recognizer fixtures: `fixtures/drill.json`, `fixtures/no_label.json`

## Completion
Valid, gated `identity.json` → `02-dork`.
