#!/usr/bin/env python3
"""tools/test_core_env.py - ELEK_CORE_ELEMOD: a TEST-ONLY core for the emulator (the core-ar2 port, option A).

    .venv/bin/python tools/test_core_env.py

Until the Sidecar's sites are ported onto core-ar2's routes, the bundle cannot link against the full core 0.22.
For the storage work (the core storage step) the emulator builds link against a core elemod made elsewhere from upstream's source with
the overlapping core sites removed (the store kept). `ELEK_CORE_ELEMOD=<file>` makes build.py link against that file
instead of building core 0.1 from source. Such a build is never released: `make release`, `make release-check`,
`make release-assets` and tools/release_check.py refuse to run while the variable is set. Nothing here builds an image.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class TestCore(unittest.TestCase):
    def setUp(self):
        self.saved = os.environ.pop("ELEK_CORE_ELEMOD", None)

    def tearDown(self):
        os.environ.pop("ELEK_CORE_ELEMOD", None)
        if self.saved is not None:
            os.environ["ELEK_CORE_ELEMOD"] = self.saved

    def test_unset_means_the_pinned_core(self):
        self.assertIsNone(build.test_core())

    def test_a_core_file_gives_its_path_and_version(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "core-0.22.elemod"
            p.write_text(json.dumps({"elemod": 2, "id": "core", "version": "0.22"}))
            os.environ["ELEK_CORE_ELEMOD"] = str(p)
            self.assertEqual(build.test_core(), (p.resolve(), "0.22"))

    def test_empty_means_unset(self):
        for v in ("", "  "):
            os.environ["ELEK_CORE_ELEMOD"] = v
            self.assertIsNone(build.test_core("tc1"))

    def test_a_release_tag_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "core-0.22.elemod"
            p.write_text(json.dumps({"elemod": 2, "id": "core", "version": "0.22"}))
            os.environ["ELEK_CORE_ELEMOD"] = str(p)
            with self.assertRaises(SystemExit):
                build.test_core("rel0-5-2")
            for tag in ("REL0-5-2", "Rel0-5-2"):
                with self.assertRaises(SystemExit):
                    build.test_core(tag)
            self.assertEqual(build.test_core("tc1"), (p.resolve(), "0.22"))

    def test_a_missing_file_or_another_mod_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["ELEK_CORE_ELEMOD"] = str(Path(d) / "none.elemod")
            with self.assertRaises(SystemExit):
                build.test_core()
            p = Path(d) / "x.elemod"
            p.write_text(json.dumps({"elemod": 2, "id": "rytm-sidecar", "version": "0.5.2"}))
            os.environ["ELEK_CORE_ELEMOD"] = str(p)
            with self.assertRaises(SystemExit):
                build.test_core()


class NeverReleased(unittest.TestCase):
    def make_n(self, target):
        env = dict(os.environ, ELEK_CORE_ELEMOD="/nonexistent/core-0.22.elemod")
        return subprocess.run(["make", "-n", target], cwd=ROOT, env=env, capture_output=True, text=True)

    def test_the_release_targets_refuse_it(self):
        for t in ("release", "release-check", "release-assets", "release-all"):
            r = self.make_n(t)
            self.assertNotEqual(r.returncode, 0, t)
            self.assertIn("ELEK_CORE_ELEMOD", r.stderr, t)

    def test_on_the_command_line_and_for_os_174_too(self):
        for args in (["release", "ELEK_CORE_ELEMOD=/nonexistent/c.elemod"],
                     ["release", "OS=1.74", "ELEK_CORE_ELEMOD=/nonexistent/c.elemod"],
                     ["release-assets", "ELEK_CORE_ELEMOD=/nonexistent/c.elemod"]):
            env = {k: v for k, v in os.environ.items() if k != "ELEK_CORE_ELEMOD"}
            r = subprocess.run(["make", "-n", *args], cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn("ELEK_CORE_ELEMOD", r.stderr, args)

    def test_the_release_tools_refuse_a_test_core_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "os"
            f.mkdir()
            (f / "core-0.22.elemod").write_text(json.dumps({"elemod": 2, "id": "core", "version": "0.22",
                                                             "title": "core (TEST ONLY, trimmed)"}))
            env = {k: v for k, v in os.environ.items() if k != "ELEK_CORE_ELEMOD"}
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "combine_release.py"), str(f), str(Path(d) / "out"),
                                "--os-a", "1.74"], env=env, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("test-only core", r.stderr)
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "release_check.py"), "--dir", str(f),
                                "--expect", str(Path(d) / "mainos_tc1.bin"), "--expect-syx", str(Path(d) / "x.syx")],
                               env=env, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("test-only core", r.stdout + r.stderr)

    def test_release_check_refuses_it(self):
        env = dict(os.environ, ELEK_CORE_ELEMOD="/nonexistent/core-0.22.elemod")
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "release_check.py"), "--help"], env=env,
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ELEK_CORE_ELEMOD", r.stdout + r.stderr)


class Refusal(unittest.TestCase):
    """release_check step 4: why elekloader.patch refuses the bundle with another core."""

    def test_an_older_core_is_refused_by_its_version(self):
        env = {k: v for k, v in os.environ.items() if k != "ELEK_CORE_ELEMOD"}
        code = ("import sys; sys.path.insert(0, 'tools'); import release_check as r; "
                "out = 'REFUSED: the mods do not combine:\\n  rytm-sidecar 0.5.2 needs core 0.23 or newer, and this build has core 0.19\\n'; "
                "print(len(r.refusal_reason(out)), len(r.refusal_reason('OK: the mods combine')), "
                "len(r.refusal_reason('  site 0x40001000 overlaps core')))")
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.stdout.split(), ["1", "0", "1"], r.stderr[-300:])


if __name__ == "__main__":
    unittest.main()
