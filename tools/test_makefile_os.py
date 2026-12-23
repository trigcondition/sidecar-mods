#!/usr/bin/env python3
"""tools/test_makefile_os.py - the Makefile builds, releases and checks OS 1.74 only (the core-ar2 port).

    .venv/bin/python tools/test_makefile_os.py

From 0.5.0 on the Sidecar ships for OS 1.74 only; core-ar2 0.21 has no OS 1.73 port. The sources still hold 1.73's
addresses (the 1.74 port translates them), but nothing builds, releases or checks a 1.73 image any more. `make -n`
prints what a target would run; nothing is built here.
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def make_n(*args):
    p = subprocess.run(["make", "-n", *args], cwd=ROOT, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


class Os174Only(unittest.TestCase):
    def test_release_defaults_to_the_1_74_port(self):
        rc, out = make_n("release")
        self.assertIn("ostarget.py port 1.74", out)
        self.assertNotIn("--tag rel", out.split("ostarget.py port 1.74")[0])

    def test_release_check_defaults_to_the_1_74_port(self):
        rc, out = make_n("release-check")
        self.assertIn("build/os/1.74", out)

    def test_os_1_73_is_refused(self):
        for target in ("release", "release-check", "build", "verify", "release-all"):
            rc, out = make_n(target, "OS=1.73")
            self.assertNotEqual(rc, 0, target)
            self.assertIn("1.73 is no longer built", out, target)

    def test_the_overlap_list_runs_in_the_1_74_port(self):
        rc, out = make_n("overlaps")
        self.assertIn("ostarget.py port 1.74", out)
        self.assertIn("-C build/os/1.74 overlaps", out)

    def test_release_all_is_1_74_only(self):
        rc, out = make_n("release-all")
        self.assertIn("OS=1.74", out)
        self.assertNotIn("OS=1.73", out)
        self.assertNotIn("tools/build.py --tag rel", out.split("OS=1.74")[0])


if __name__ == "__main__":
    unittest.main()
