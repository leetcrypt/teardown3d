"""render.sh control flow with fake Xvfb / flatpak / vt-lock: a busy GPU must never block QA or leave stale renders."""
import json, os, stat, subprocess, tempfile, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent

XVFB = """#!/usr/bin/env bash
while [ $# -gt 0 ]; do [ "$1" = -displayfd ] && fd=$2; shift; done
echo "${FAKE_DISPLAY:-99}" >&"$fd"; exec sleep 30
"""
FLATPAK = """#!/usr/bin/env bash
echo "$*" >> "$FAKE_LOG"; out=""; dev=OPTIX
for a in "$@"; do case "$a" in --env=T3D_OUT=*) out=${a#--env=T3D_OUT=};; --env=T3D_DEVICE=*) dev=${a#--env=T3D_DEVICE=};; esac; done
if [[ "$*" == *org.freecad.FreeCAD* ]]; then
  [ "${FAKE_FREECAD:-ok}" = ok ] && echo '{"freecad":"1.1","solids":1,"invalid":[],"errors":[],"labels":[],"volume":1}' > "$out/freecad.json"; exit 0
fi
run="${@: -1}"
[ "${FAKE_BLENDER:-ok}" = ok ] || exit 3
echo "{\\"objects\\":[],\\"delta_mm\\":{},\\"device\\":\\"$dev\\",\\"blender\\":\\"5\\"}" > "$run/08-render/blender.json"
echo new > "$run/08-render/assembled.png"; echo new > "$run/08-render/exploded.png"
"""
VTLOCK = """#!/usr/bin/env bash
wait=; cls=
while [ "$1" != -- ]; do case "$1" in --wait) wait=$2; shift;; --quiet) ;; *) cls=$1;; esac; shift; done; shift
echo "lock $cls wait=$wait" >> "$FAKE_LOG"
v=FAKE_LOCK_${cls^^}; if [ "${!v:-ok}" = timeout ]; then [ -n "${VT_LOCK_RESULT:-}" ] && echo timeout > "$VT_LOCK_RESULT"; exit 75; fi
exec "$@"
"""


def exe(p, body):
    p.write_text(body); p.chmod(p.stat().st_mode | stat.S_IEXEC); return p


class RenderScript(unittest.TestCase):
    def run_sh(self, **env):
        d = Path(tempfile.mkdtemp()); r = d / "run"; (r / "06-assemble").mkdir(parents=True); (r / "08-render").mkdir()
        (r / "06-assemble/assembly.step").write_text("x")
        for f in ("assembled.png", "exploded.png", "model.blend", "blender.json"):
            (r / "08-render" / f).write_text("stale")
        x = d / "xvfb/usr/bin"; x.mkdir(parents=True); exe(x / "Xvfb", XVFB)
        e = {**os.environ, "T3D_XVFB": str(d / "xvfb"), "T3D_FLATPAK": str(exe(d / "flatpak", FLATPAK)),
             "T3D_VTLOCK": str(exe(d / "vt-lock", VTLOCK)), "FAKE_LOG": str(d / "log"), **env}
        p = subprocess.run(["bash", str(S / "render.sh"), str(r)], env=e, capture_output=True, text=True, timeout=60)
        o = r / "08-render"
        st = json.loads((o / "render.json").read_text()) if (o / "render.json").exists() else {}
        log = (d / "log").read_text() if (d / "log").exists() else ""
        return p, st, o, log

    def test_gpu_render(self):
        p, st, o, log = self.run_sh()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr); self.assertEqual(st, {"freecad": "ok", "blender": "gpu"})
        self.assertEqual((o / "assembled.png").read_text().strip(), "new"); self.assertIn("lock gpu", log)

    def test_gpu_lock_timeout_falls_back_to_cpu_in_the_cpu_queue(self):
        p, st, o, log = self.run_sh(FAKE_LOCK_GPU="timeout")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr); self.assertEqual(st["blender"], "cpu-fallback")
        self.assertIn("lock sheet", log); self.assertIn("--env=T3D_DEVICE=CPU", log); self.assertIn("CUDA_VISIBLE_DEVICES=", log)
        self.assertIn("GPU", p.stdout)                       # says why, loudly

    def test_both_queues_busy_skips_blender_but_exits_0_and_leaves_no_stale_files(self):
        p, st, o, log = self.run_sh(FAKE_LOCK_GPU="timeout", FAKE_LOCK_SHEET="timeout")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr); self.assertTrue(st["blender"].startswith("skipped"))
        for f in ("assembled.png", "exploded.png", "model.blend", "blender.json"):
            self.assertFalse((o / f).exists(), f)
        self.assertIn("skipped", p.stdout)

    def test_blender_error_fails_the_stage(self):
        p, st, o, _ = self.run_sh(FAKE_BLENDER="fail")
        self.assertNotEqual(p.returncode, 0); self.assertTrue(st["blender"].startswith("failed"))

    def test_freecad_failure_fails_the_stage(self):
        p, st, o, _ = self.run_sh(FAKE_FREECAD="fail")
        self.assertNotEqual(p.returncode, 0); self.assertEqual(st["freecad"], "failed")

    def test_finds_vt_lock_in_home_local_bin_when_not_on_path(self):
        h = Path(tempfile.mkdtemp()); (h / ".local/bin").mkdir(parents=True); exe(h / ".local/bin/vt-lock", VTLOCK)
        p, st, o, log = self.run_sh(T3D_VTLOCK="", HOME=str(h), PATH="/usr/bin:/bin")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr); self.assertEqual(st["blender"], "gpu")

    def test_missing_vt_lock_is_a_clear_failure_not_exit_127(self):
        p, st, o, log = self.run_sh(T3D_VTLOCK="", HOME=tempfile.mkdtemp(), PATH="/usr/bin:/bin")
        self.assertNotEqual(p.returncode, 0); self.assertIn("vt-lock not found", p.stdout + p.stderr)
        self.assertNotIn("FAKE", log)                       # never ran Blender without the queue

    def test_display_comes_from_xvfb_not_a_fixed_number(self):
        p, st, o, log = self.run_sh(FAKE_DISPLAY="123")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr); self.assertIn("display :123", p.stdout)


if __name__ == "__main__":
    unittest.main()
