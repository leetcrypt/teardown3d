#!/usr/bin/env bash
# Run tests one stage at a time, each in its own process (isolation).
#   tools/test.sh            -> shared + every stage
#   tools/test.sh 02         -> only stage 02
#   tools/test.sh shared     -> only shared contract validators
#   tools/test.sh tools      -> tools/tests (review page)
#   tools/test.sh 05 --remote -> same tests in the gpu-host venv (CAD kernel included)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
sel="${1:-all}"; rc=0
run() { # $1 = dir containing tests/
  local d="$1"; [ -d "$d/tests" ] || return 0
  ls "$d"/tests/test_*.py >/dev/null 2>&1 || { echo "== ${d#$ROOT/}: no tests yet"; return 0; }
  echo "== ${d#$ROOT/}"
  ( cd "$d" && python3 -m unittest discover -s tests ) || rc=1
}
if [ "${2:-}" = "--remote" ]; then exec "$ROOT/tools/ts.sh" "tools/test.sh $sel"; fi
case "$sel" in
  all)    run "$ROOT/shared"; for s in "$ROOT"/stages/*/; do run "${s%/}"; done; run "$ROOT/tools" ;;
  tools)  run "$ROOT/tools" ;;
  shared) run "$ROOT/shared" ;;
  *)      run "$(ls -d "$ROOT"/stages/"$sel"-* 2>/dev/null | head -1)" ;;
esac
exit $rc
