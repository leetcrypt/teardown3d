---
name: teardown3d
description: Photo of a product → identify it → google-dork the public web for its service manual, schematics, parts diagrams and CAD → parts list (BOM) → a Blender model of every part → an interactive offline 3D viewer (assembled / exploded / x-ray / section / solo, annotated parts). Use when the user sends a picture and wants to know what's inside it, find its technical docs or parts manual, reverse-engineer or 3D model it, or get an exploded view — e.g. "teardown this", "find the schematics for this", "model this in blender", "exploded view of this drill".
---

# teardown3d

The workspace is `~/coding/teardown3d` (ICM). **Read its `CLAUDE.md` to route**, then work one
stage at a time from that stage's `CONTEXT.md`. Stages talk only through files in
`runs/<slug>/`, so you can start at any stage when its input file exists.

Checkpoints with the user: after 01 (identity, if confidence < 0.8), after 03 if no useful
sources turned up, after 04 (BOM review before modelling), and at 08 (delivery).
Deliver via Telegram or a local file, never the web.

New product: create `products/<slug>/` with `recognition.json` (what you see in the photo), run 01-02, search with the
queries and record good hits in `hits.json`, run 03, then author `curation.json` (dims with `basis`, ordering with `fit`),
`parts.py` (build123d) and `placement.py`. Copy the closest existing product. Run `tools/ts.sh 'tools/run.sh <slug>'`
and look at the pictures: tests passing is not the same as looking right.
Never invent a part number or a link. Say which sizes are documented, scaled or estimated.
