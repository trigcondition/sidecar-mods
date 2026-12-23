#!/usr/bin/env python3
"""tools/test_lockfile.py - a moved mod-storage layout refuses a release build (build.check_lockfile) and release_check
(build.lock_moved against the lockfile the .syx carries); another tag only warns.

    ELEK_DIR=<pinned checkout> .venv/bin/python tools/test_lockfile.py
"""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


class Lockfile(unittest.TestCase):
    def setUp(self):
        self.committed = json.loads(build.LOCKFILE.read_text())
        self.tmp = Path(tempfile.mkdtemp())
        self.path = self.tmp / build.LOCKFILE.name

    def write(self, lock):
        self.path.write_text(json.dumps(lock, indent=1) + "\n")
        return self.path

    def moved(self):
        """the committed lockfile with sc_tag's bits changed (as a build from another declaration would link it)"""
        lock = copy.deepcopy(self.committed)
        f = next(x for x in lock["fields"] if x["sym"] == "sc_tag")
        f["bits"] = 13
        lock["id"] = "0x12345678"
        return lock

    def test_the_committed_layout_passes_a_release_tag(self):
        self.assertIsNone(build.lock_moved(self.committed))
        build.check_lockfile("rel0-6-0", self.write(self.committed))

    def test_the_committed_layout_keeps_the_fx_words_mark_bits_free(self):
        self.assertIsNone(build.lock_marks(self.committed))

    def test_a_kit_field_on_a_mark_bit_refuses_any_tag(self):
        """the next free kit bit (63) is FX word 41's bit 0, 0029's lo mark: a field placed there is refused"""
        self.assertEqual(self.committed["next"]["kit"], 63)
        for off, bits in ((63, 1), (15, 2), (62, 4), (0, 1)):
            lock = copy.deepcopy(self.committed)
            lock["fields"].append({"mod": "rytm-sidecar", "sym": "sc_new", "scope": "kit", "offset": off, "bits": bits})
            self.assertIn("mark bit", build.lock_marks(lock) or "", (off, bits))
            with self.assertRaises(SystemExit) as cm:
                build.check_lockfile("t1", self.write(lock))
            self.assertIn("REFUSED", str(cm.exception))
        lock = copy.deepcopy(self.committed)
        lock["fields"].append({"mod": "rytm-sidecar", "sym": "sc_new", "scope": "kit", "offset": 64, "bits": 9})
        lock["fields"].append({"mod": "rytm-sidecar", "sym": "sc_snd", "scope": "sound", "offset": 15, "bits": 2})
        self.assertIsNone(build.lock_marks(lock))

    def test_a_moved_layout_refuses_a_release_tag(self):
        with self.assertRaises(SystemExit) as cm:
            build.check_lockfile("rel0-6-0", self.write(self.moved()))
        self.assertIn("REFUSED", str(cm.exception))

    def test_the_release_tag_test_ignores_case(self):
        for tag in ("REL0-6-0", "Rel0-6-0"):
            with self.assertRaises(SystemExit) as cm:
                build.check_lockfile(tag, self.write(self.moved()))
            self.assertIn("REFUSED", str(cm.exception))

    def test_a_moved_layout_only_warns_on_another_tag(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            build.check_lockfile("tc9", self.write(self.moved()))
        self.assertIn("WARNING", out.getvalue())

    def test_release_check_step_3b_refuses_a_file_without_the_layout(self):
        # the step itself (release_check.layout_problem: lock_from_build on the .syx, then lock_moved): a file that
        # carries no storage lockfile fails it (runs everywhere, CI too)
        import release_check
        bad = self.tmp / "none.syx"
        bad.write_bytes(b"\xf0\x00\xf7")
        self.assertIn("no storage lockfile", release_check.layout_problem(bad))

    def test_release_check_step_3b_passes_a_build_with_the_layout(self):
        # local only (CI has no stock firmware, so no built .syx): the newest built .syx of a storage build (its
        # manifest has elek.store), by modification time; skipped, and said so, when this checkout has none
        import release_check
        built = []
        for syx in build.ROOT.glob("build/os/*/build/Analog-Rytm_MKII_OS*_*.syx"):
            man = syx.parent / f"manifest_{syx.stem.rsplit('_', 1)[1]}.json"
            if man.exists() and json.loads(man.read_text()).get("elek", {}).get("store"):
                built.append(syx)
        if not built:
            self.skipTest("no built storage .syx in build/os/*/build (local check only)")
        syx = max(built, key=lambda p: (p.stat().st_mtime, p.name))
        self.assertIsNone(release_check.layout_problem(syx), syx.name)

    def test_release_check_sees_a_moved_or_missing_layout(self):
        # release_check compares the .syx's lockfile (elekloader.patch.lock_from_build) with build.lock_moved
        self.assertIsNotNone(build.lock_moved(self.moved()))
        self.assertIsNotNone(build.lock_moved(None))
        self.assertIsNone(build.lock_moved(copy.deepcopy(self.committed)))


if __name__ == "__main__":
    unittest.main()
