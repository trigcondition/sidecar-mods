#!/usr/bin/env python3
"""tools/test_portstale.py - the suites refuse a port's scripts that are stale.

    .venv/bin/python tools/test_portstale.py

tools/ostarget.py port writes port.json beside the port's tools/: each emulator script's source hash and the hash of
the copy it wrote. tools/emu/suites.py (port_stale) refuses to run when a script changed in the tree since the port,
when the ported copy is not the one the port wrote (a source copy put over it: it runs the sources' OS's addresses, so
a test can fail, or pass, on the wrong addresses), or when the tree has a script the port lacks. The tests port a
copy of this tree into a scratch folder and change files on either side; nothing is built or run in an emulator.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "emu"))
import ostarget  # noqa: E402
import suites  # noqa: E402

TARGET = "1.74"
SCRIPT = "tools/emu/sq_emu.py"   # a script whose port translates addresses


class PortStale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.src = cls.tmp / "tree"
        cls.src.mkdir()
        for name in ostarget.COPY:
            s = ostarget.ROOT / name
            if s.is_dir():
                shutil.copytree(s, cls.src / name, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(s, cls.src / name)
        (cls.src / "stock").mkdir()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def port(self):
        out = self.tmp / "out"
        ostarget.port(TARGET, out, root=self.src, quiet=True)
        return out

    def test_a_fresh_port_runs(self):
        self.assertEqual(suites.port_stale(str(self.port())), [])

    def test_the_source_tree_itself_runs(self):
        self.assertEqual(suites.port_stale(str(self.src)), [])

    def test_a_script_changed_in_the_tree_is_refused(self):
        out = self.port()
        f = self.src / "tools/emu/lm_emu.py"
        keep = f.read_text()
        try:
            f.write_text(keep + "\n# changed\n")
            bad = suites.port_stale(str(out))
            self.assertTrue(any("lm_emu.py: changed in the tree" in b for b in bad), bad)
        finally:
            f.write_text(keep)

    def test_a_source_copy_over_the_ported_one_is_refused(self):
        out = self.port()
        self.assertNotEqual((out / SCRIPT).read_bytes(), (self.src / SCRIPT).read_bytes(), "the port translates it")
        shutil.copy2(self.src / SCRIPT, out / SCRIPT)
        bad = suites.port_stale(str(out))
        self.assertTrue(any("sq_emu.py: not the ported copy" in b for b in bad), bad)

    def test_a_new_script_in_the_tree_is_refused(self):
        out = self.port()
        f = self.src / "tools/emu/zz_emu.py"
        try:
            f.write_text("# new\n")
            bad = suites.port_stale(str(out))
            self.assertTrue(any("zz_emu.py: new in the tree" in b for b in bad), bad)
        finally:
            f.unlink()

    def test_a_port_again_runs(self):
        out = self.port()
        shutil.copy2(self.src / SCRIPT, out / SCRIPT)
        self.assertNotEqual(suites.port_stale(str(out)), [])
        self.assertEqual(suites.port_stale(str(self.port())), [])


if __name__ == "__main__":
    unittest.main()
