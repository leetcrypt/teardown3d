# Search policy (02-dork, 03-harvest)

Dorking here means precise search operators (`filetype:`, `site:`, `inurl:`, `intitle:`,
quoted model numbers) used to find **publicly posted** documentation. Not access control bypass.

- Fetch only what is publicly reachable without login. **No** auth bypass, paywall
  circumvention, directory brute-forcing, or open-index crawling beyond the document hit.
- Respect `robots.txt` and rate limits: ≤ 1 request/s per host, honest User-Agent
  (generic client name, no personal details), back off on 429/403.
- Manuals are copyrighted: cache for personal reference/modelling; don't redistribute files.
  The viewer links to sources rather than embedding the documents.
- Good public sources: manufacturer support sites, FCC ID filings (external/internal photos,
  user manuals), patent drawings (exploded views with numbered parts), iFixit, parts retailers'
  diagrams, datasheet sites, CAD libraries (GrabCAD, TraceParts, 3D ContentCentral, Printables).
