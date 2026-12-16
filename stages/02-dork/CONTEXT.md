# Stage 02 — dork

Pure function: `identity.json` → `queries.json`. No network. Load `shared/search-policy.md`.

## Input
`01-identify/identity.json` (must pass the gate).

## Optional identity hints (read if present; stage 01 may pass them through)
- `languages` ["sv", ...]: extra other-language queries (also `dork.py <run> --lang sv,de`).
- `electrical` / `radio` bool: override the category-word gate below.

## Process
1. Model names = `model` + **all** `model_candidates`, sanitized, case-deduped; a name containing
   another kept name as a whole phrase is dropped (`"RD-M360"` already matches `RD-M360-SGS`).
   `is_distinctive(name)`: a real code (letters+digits ≥ 3 chars like `RD-M360`, `550P`, or ≥ 5 digits
   like `741001`), not a size class (`No. 10`, `#10`), a unit (`57cm`) or words (`Original Kettle`).
   Names go into OR groups of 4 (`GROUP`): distinctive codes form `{m}` alone; generic names always
   form `"Brand" ("No. 10" OR "#10") meat grinder`, so **every query carries brand + category, or a
   distinctive model**. The first group of each kind keeps the template priority, overflow groups +1.
2. Expand `templates.json` per group (`{m}`, `{bm}` = brand + `{m}`, `{b}`, `{c}`).
   Examples: `"{model}" filetype:pdf ("service manual" OR "repair manual")`,
   `"{model}" ("exploded view" OR "parts diagram" OR "parts list")`,
   `site:fccid.io "{brand}" "{model}"`, `"{model}" (filetype:step OR filetype:stp OR filetype:igs)`,
   `site:patents.google.com "{brand}" {category}`.
   **Intent gate** (`power_class`): `schematic` only for electrical/radio objects, `fcc` only for radio
   ones (FCC IDs are issued to transmitters). Category words decide (`ELECTRIC`, `RADIO` regexes,
   word-bounded: `drill`, `angle grinder`, `cordless`, `electric …` → electrical; `bluetooth`,
   `wireless`, `wi-fi`, `phone`, `drone` … → radio; `meat grinder`, `screwdriver`, `plane` → none);
   identity `electrical`/`radio` booleans override. Patents/manuals/parts/CAD/teardown: always.
3. Other languages: for each known language (`LANG_DOCS`: sv, de, fr) one `service_manual` and one
   `parts_diagram` query, priority 2: brand + primary names + translated category (`LANG_CATEGORY`,
   a small table of terms we are sure of; unknown category → English category for generic names,
   nothing for distinctive codes) + translated document words. Unknown language → ignored.
   Examples: `"{model}" filetype:pdf ("service manual" OR "repair manual")`,
   `"{model}" ("exploded view" OR "parts diagram" OR "parts list")`,
   `site:fccid.io "{brand}" "{model}"`, `"{model}" (filetype:step OR filetype:stp OR filetype:igs)`,
   `site:patents.google.com "{brand}" {category}`.
2. Sanitize: strip `"` and operator characters out of the identity values (injection-safe).
4. Dedupe, cap at 32 words, sort by (priority, group, intent), keep the first `MAX_QUERIES` (40), number Q001….
5. No model → fall back to brand + category queries at lower priority (≥ 4).
6. `to_plain(query)` strips operators for backends that don't support them.

## Output
`queries.json` (`teardown3d.queries/1`), validated.

## Tests (write first) — `tests/test_dork.py`
see the file; each rule above is one test. Fixtures: `fixtures/identity_{drill,grinder,derailleur,kettle,speaker,nomodel,evil}.json`.

## Completion
Valid `queries.json` → `03-harvest`.
