#!/usr/bin/env bash
# render.sh <run_dir> : FreeCAD (offscreen, software GL) + Blender (GPU through vt-lock, CPU fallback)
# Writes 08-render/render.json {"freecad": "ok"|"failed", "blender": "gpu"|"cpu-fallback"|"skipped: why"|"failed: why"}.
# Exit 1 only when FreeCAD failed or Blender really errored. A busy GPU never blocks stage 09 and never leaves
# renders of an older model behind: every output is deleted before anything runs.
# Env: T3D_GPU_WAIT (600 s) / T3D_CPU_WAIT (900 s) queue waits; T3D_XVFB / T3D_FLATPAK / T3D_VTLOCK for tests.
set -uo pipefail
R=$(realpath "$1"); S=$(cd "$(dirname "$0")" && pwd); O="$R/08-render"; mkdir -p "$O"
rm -f "$O"/{freecad,blender,render}.json "$O"/*.FC* "$O"/{assembled,exploded,freecad}.png "$O"/model.blend "$O"/.display "$O"/.lock
X=${T3D_XVFB:-$HOME/opt/teardown3d/xvfb}; FP=${T3D_FLATPAK:-flatpak}
# vt-lock lives in ~/.local/bin, which is not on PATH in detached (setsid/su -c) shells.
VT=${T3D_VTLOCK:-$(command -v vt-lock || { [ -x "$HOME/.local/bin/vt-lock" ] && echo "$HOME/.local/bin/vt-lock"; })}
GPU_WAIT=${T3D_GPU_WAIT:-600}; CPU_WAIT=${T3D_CPU_WAIT:-900}

# Xvfb picks a free display itself (a fixed :97 collided when two runs rendered at once).
LD_LIBRARY_PATH=$X/usr/lib64 "$X/usr/bin/Xvfb" -displayfd 3 -screen 0 1400x950x24 -nolisten tcp -ac 3>"$O/.display" > "$O/xvfb.log" 2>&1 & XP=$!
trap 'kill $XP 2>/dev/null; rm -f "$O/.display" "$O/.lock"' EXIT
for _ in $(seq 100); do [ -s "$O/.display" ] && break; sleep .1; done
D=":$(tr -dc 0-9 < "$O/.display")"; echo "08: Xvfb on display $D"

DISPLAY=$D timeout 300 "$FP" run --filesystem=home --nosocket=wayland --socket=x11 --unset-env=WAYLAND_DISPLAY --env=QT_QPA_PLATFORM=xcb --env=LIBGL_ALWAYS_SOFTWARE=1 --env=T3D_OUT="$O" --env=T3D_STEP="$R/06-assemble/assembly.step" org.freecad.FreeCAD "$S/freecad_check.py" > "$O/freecad.log" 2>&1
python3 - "$O" <<'P'
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); f = d / "freecad.json"
if f.exists():
    j = json.loads(f.read_text()); j["drawn"] = 0
    if (d / "freecad.png").exists():
        import numpy as np; from PIL import Image
        a = np.asarray(Image.open(d / "freecad.png").convert("RGB")).astype(int); j["drawn"] = float((abs(a - a[0, 0]).sum(2) > 24).mean())
    f.write_text(json.dumps(j, indent=1)); print("freecad", j.get("freecad"), "solids", j.get("solids"), "invalid", j.get("invalid"), "drawn %.3f" % j["drawn"], j["errors"])
else: print("08: FreeCAD produced nothing; see freecad.log")
P
fc=failed; [ -f "$O/freecad.json" ] && fc=ok

blend() {  # extra flatpak args...; the scene script runs inside a 590 s limit, the queue wait is vt-lock's own
  timeout 590 "$FP" run --filesystem=home "$@" --command=blender org.blender.Blender -b --python-exit-code 1 -P "$S/blender_scene.py" -- "$R"
}
if [ -z "$VT" ]; then echo "08: vt-lock not found: Blender never runs outside the GPU queue"; rc=127; bl="failed: vt-lock not found"
else VT_LOCK_RESULT="$O/.lock" "$VT" --wait "$GPU_WAIT" --quiet gpu -- bash -c "$(declare -f blend); FP='$FP' S='$S' R='$R' blend" > "$O/blender.log" 2>&1; rc=$?
if [ $rc -eq 75 ]; then
  echo "08: GPU queue still busy after ${GPU_WAIT}s (another job holds it); rendering on CPU instead"
  VT_LOCK_RESULT="$O/.lock" "$VT" --wait "$CPU_WAIT" --quiet sheet -- bash -c "$(declare -f blend); FP='$FP' S='$S' R='$R' blend --env=T3D_DEVICE=CPU --env=CUDA_VISIBLE_DEVICES=" >> "$O/blender.log" 2>&1; rc=$?
  if [ $rc -eq 75 ]; then bl="skipped: gpu queue busy ${GPU_WAIT}s and cpu queue busy ${CPU_WAIT}s"
  elif [ $rc -eq 0 ] && [ -f "$O/blender.json" ]; then bl=cpu-fallback
  else bl="failed: cpu render exit $rc"; fi
elif [ $rc -eq 0 ] && [ -f "$O/blender.json" ]; then bl=gpu
elif [ $rc -eq 124 ]; then bl="failed: blender ran past 590 s"
else bl="failed: exit $rc"; fi
fi
case "$bl" in gpu|cpu-fallback) ;; *) rm -f "$O"/{assembled,exploded}.png "$O"/model.blend "$O"/blender.json; tail -5 "$O/blender.log" 2>/dev/null;; esac
[ -f "$O/blender.json" ] && python3 -c "import json,sys;j=json.load(open(sys.argv[1]));print('blender',j['blender'],j['device'],len(j['objects']),'objects')" "$O/blender.json"
echo "08: freecad $fc, blender $bl"
printf '{"freecad": "%s", "blender": "%s"}\n' "$fc" "$bl" > "$O/render.json"
[ "$fc" = ok ] && [[ "$bl" != failed* ]]
