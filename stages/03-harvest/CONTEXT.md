# Stage 03 — harvest

## Input
`02-dork/queries.json`. Load `shared/search-policy.md`.

## Process
1. Run queries through the `SearchBackend` seam: Claude WebSearch (default, zero setup) or
   self-hosted **SearXNG** JSON API on gpu-host (scriptable; operator support depends on each upstream
   engine, so `backend_hint: plain` queries go there via `to_plain`). Top N hits per query.
2. Score each hit's relevance (`score`), then dedupe by URL. Model names match as whole tokens
   (`#10` ≠ `#100`). A distinctive model code (`RD-M360`, `550P`, same rule as 02's `is_distinctive`)
   weighs .4, a generic size class (`No. 10`, `#10`) only .15; brand named .2 (`not <brand>` does not
   count); doc words .15, trusted domain .15, `.pdf` .1. **Brand mismatch:** brand known, not named, and
   no distinctive model → score ×0.6 (other makers' same-size manuals stay usable, ranked lower).
3. Download through the `Fetcher` seam: robots.txt, ≤ 1 req/s per host (longer if robots.txt sets `Crawl-delay`), size cap, PDFs/images/CAD
   only. Save as `files/<sha256>.<ext>`; dedupe by hash.
4. Sniff the real file type from magic bytes, not the extension. Count PDF pages (`pdfinfo`).
5. **JS-built pages** (`as: page` hits): if the fetched HTML `needs_render` (visible text < 1500 chars,
   or an SPA marker — empty `#root/#app/#__next` mount, `<app-root>`, `enable JavaScript` — with
   < 5000 chars), the `Renderer` seam renders it in headless Chromium (Playwright, software GL flags
   of `tools/shot.py`, `/usr/sbin/chromium-browser`, wait for network idle ≤ 30 s). Every browser
   sub-request passes the same `allowed_url` + robots.txt check as a normal fetch; images/fonts/CSS
   are not loaded; ≤ 1 req/s per host. The rendered DOM is saved instead (hash/dedupe as usual) and
   the source gets `rendered: true`. Render non-200, bot wall (captcha / access denied text) or
   crash → static HTML kept, reason logged, nothing evaded. CLI `--no-render` disables it.
6. A hit's optional `query_text` (the query actually sent, when the agent reworded `query_id`'s) is
   copied to the source.

## Output
`sources.json` (`teardown3d.sources/1`) + `files/`.

## Tests (write first)
- relevance scorer ranks a manualslib PDF above a forum page
- robots disallow → skipped and logged; 429 → backoff then give up
- same bytes from 2 URLs → one file, two sources
- an `.pdf` URL that serves HTML → rejected by the magic-byte check
- rate limiter: 3 hits to one host take ≥ 2 s (fake clock)
- relevance: brand-matching source outranks other makers' same-size manuals; generic still > junk
- thin/SPA page rendered via `FakeRenderer` (`rendered: true`, rendered bytes hashed, deduped);
  rich pages/PDFs not rendered; robots-disallowed page never rendered; sub-requests use robots;
  403/bot wall/crash keeps static HTML; render waits for the per-host rate limit
- all via `FakeSearch` / `FakeFetcher` / `FakeRenderer` fixtures; **no real network in tests**

## Completion
≥ 1 source with intent in {service_manual, parts_diagram, cad, patent} → `04`; otherwise report
the gap and ask the user (they may have a manual on hand).
