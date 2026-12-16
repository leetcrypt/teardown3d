#!/usr/bin/env bash
# Replay a product through the pipeline (on gpu-host, via tools/ts.sh).  tools/run.sh <slug> [from-stage] [to-stage]
set -euo pipefail
cd "$(dirname "$0")/.."; P=products/$1; R=runs/$1; A=${2:-1}; Z=${3:-9}
st() { [ "$1" -ge "$A" ] && [ "$1" -le "$Z" ]; }
if st 1; then echo "-- 01"; python tools/fetch_photo.py $P $R; python -I stages/01-identify/identify.py $P $R; fi
if st 2; then echo "-- 02"; python -I stages/02-dork/dork.py $R; fi
if st 3; then echo "-- 03"; python -I stages/03-harvest/harvest.py $P $R; fi
if st 4; then echo "-- 04"; python -I stages/04-extract/extract.py $P $R; fi
if st 5; then echo "-- 05"; python stages/05-model-parts/model.py $P $R; fi
if st 6; then echo "-- 06"; python stages/06-assemble/assemble.py $P $R; fi
if st 7; then echo "-- 07"; python -I stages/07-viewer/build.py $R; fi
if st 8; then echo "-- 08"; bash stages/08-render/render.sh $R || echo "-- 08 FAILED: QA (09) reports why"; fi
if st 9; then echo "-- 09"; python stages/09-qa-deliver/qa.py $R; fi
