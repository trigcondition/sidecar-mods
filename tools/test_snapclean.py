#!/usr/bin/env python3
"""tools/emu/snapclean.py: a suite script's own end snapshots are deleted at exit when it passed, kept when it failed
(exit code or a failing line), never another process's or a file outside the output directory.

    python3 tools/test_snapclean.py
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMU = ROOT / "tools" / "emu"

SCRIPT = '''
import os, subprocess, sys
sys.path.insert(0, {emu!r})
import snapclean
out, other = {out!r}, {other!r}
for name in ("a", "b"):   # what dtboot would write: the process hands the path to a command's --save
    p = os.path.join(out, name + ".snap")
    open(p, "wb").write(b"x" * 1000)
    subprocess.run([sys.executable, "-c", "pass", "--save", p], check=True)
open(os.path.join(out, "theirs.snap"), "wb").write(b"y")   # a file this process never named
open(os.path.join(out, "shot.png"), "wb").write(b"z")
mode = sys.argv[1]
if mode == "line":
    print("FAIL: a check")
elif mode == "failed":
    print("FAILED: x")
elif mode == "exit":
    sys.exit(1)
elif mode == "crash":
    raise RuntimeError("boom")
elif mode == "rel":   # a relative --save, resolved by the child against the cwd= the script gave it
    open(os.path.join(out, "rel.snap"), "wb").write(b"r")
    subprocess.run([sys.executable, "-c", "pass", "--save", "rel.snap"], check=True, cwd=out)
elif mode == "out":
    p = os.path.join(other, "base.snap")
    open(p, "wb").write(b"b")
    subprocess.run([sys.executable, "-c", "pass", "--save", p], check=True)
print("done")
'''


class SnapcleanTest(unittest.TestCase):
    def run_script(self, mode, env=None, name="x_emu.py"):
        d = tempfile.mkdtemp()
        self.addCleanup(subprocess.run, ["rm", "-rf", d])
        out, other = Path(d, "out"), Path(d, "sections")
        out.mkdir()
        other.mkdir()
        script = Path(d, name)
        script.write_text(SCRIPT.format(emu=str(EMU), out=str(out), other=str(other)))
        r = subprocess.run([sys.executable, str(script), mode], capture_output=True, text=True,
                           env=dict(os.environ, RYTM_OUT_ROOT=str(out), **(env or {})))
        return r, sorted(p.name for p in out.iterdir()), sorted(p.name for p in other.iterdir())

    def test_a_passing_run_deletes_its_snapshots_only(self):
        r, out, _ = self.run_script("pass")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(out, ["shot.png", "theirs.snap"])

    def test_a_failing_exit_code_keeps_everything(self):
        r, out, _ = self.run_script("exit")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(out, ["a.snap", "b.snap", "shot.png", "theirs.snap"])

    def test_a_failing_line_keeps_everything_even_with_exit_0(self):
        for mode in ("line", "failed"):
            r, out, _ = self.run_script(mode)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(out, ["a.snap", "b.snap", "shot.png", "theirs.snap"], mode)

    def test_a_crash_keeps_everything(self):
        r, out, _ = self.run_script("crash")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(out, ["a.snap", "b.snap", "shot.png", "theirs.snap"])

    def test_keep_snaps(self):
        _, out, _ = self.run_script("pass", {"KEEP_SNAPS": "1"})
        self.assertEqual(out, ["a.snap", "b.snap", "shot.png", "theirs.snap"])

    def test_a_snapshot_outside_the_output_directory_stays(self):
        _, _, other = self.run_script("out")
        self.assertEqual(other, ["base.snap"])

    def test_a_relative_save_is_resolved_against_the_cwd_the_script_gave(self):
        _, out, _ = self.run_script("rel")
        self.assertEqual(out, ["shot.png", "theirs.snap"])

    def test_not_installed_in_a_tool_that_imports_a_suite(self):
        _, out, _ = self.run_script("pass", name="tool.py")
        self.assertEqual(out, ["a.snap", "b.snap", "shot.png", "theirs.snap"])

    def test_quiet_by_default_a_note_on_request(self):
        r, _, _ = self.run_script("pass")
        self.assertEqual(r.stdout.strip().splitlines()[-1], "done")
        self.assertEqual(r.stderr, "")
        r, _, _ = self.run_script("pass", {"SNAPCLEAN_NOTE": "1"})
        self.assertIn("deleted 2 end snapshots", r.stderr)


if __name__ == "__main__":
    unittest.main()
