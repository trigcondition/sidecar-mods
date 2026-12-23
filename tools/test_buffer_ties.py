#!/usr/bin/env python3
"""tools/test_buffer_ties.py - build.py's check_buffer_ties: a literal address in one mod that points into another
mod's registry buffer is that claim's base + the offset. The tree has no such tie any more (the buffers are plain
.bss since core-ar2 0.23 and 0026 reaches 0029's sfu_p by its symbol): the check is kept for the next claim, and
tested on a made-up registry and source.

    .venv/bin/python tools/test_buffer_ties.py
"""
import copy
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build   # noqa: E402

BOTH = {"0026-remote-ui", "0029-sendfx-ui"}
REG = {"buffer": [{"owner": "0029-sendfx-ui", "name": "sfu_p", "addr": 0x47c05f90, "size": 0x1280}]}
TIE = [("0026-remote-ui", "rui.c", "SFU_OVL", "0029-sendfx-ui", "sfu_p", 4704)]


class BufferTies(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "mods" / "0026-remote-ui").mkdir(parents=True)
        (self.root / "mods" / "0026-remote-ui" / "rui.c").write_text("#define SFU_OVL 0x47c071f0u\n")

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, reg=REG, enabled=BOTH, tie=TIE):
        return build.check_buffer_ties(reg, enabled, tie, self.root)

    def test_the_tree_has_no_tie(self):
        self.assertEqual(build.BUFFER_TIES, [])
        self.assertEqual(build.check_buffer_ties({"buffer": []}, BOTH), [])

    def test_0026_reaches_sfu_p_by_its_symbol(self):
        text = (build.ROOT / "mods" / "0026-remote-ui" / "rui.c").read_text()
        self.assertIn("#define SFU_OVL (sfu_p + 4704)", text)
        self.assertIn("ovl) == 4704", (build.ROOT / "mods" / "0029-sendfx-ui" / "sfu.c").read_text())

    def test_an_agreeing_tie_passes(self):
        self.assertEqual(self.check(), [])

    def test_a_moved_claim_fails(self):
        moved = copy.deepcopy(REG)
        moved["buffer"][0]["addr"] += 16
        errs = self.check(moved)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("SFU_OVL", errs[0])

    def test_a_changed_offset_fails(self):
        self.assertEqual(len(self.check(tie=[TIE[0][:5] + (4708,)])), 1)

    def test_a_build_without_one_of_the_mods_is_not_checked(self):
        moved = copy.deepcopy(REG)
        moved["buffer"][0]["addr"] += 16
        self.assertEqual(self.check(moved, {"0026-remote-ui"}), [])
        self.assertEqual(self.check(moved, {"0029-sendfx-ui"}), [])

    def test_a_missing_define_fails(self):
        self.assertEqual(len(self.check(tie=[TIE[0][:2] + ("NO_SUCH_MACRO",) + TIE[0][3:]])), 1)


if __name__ == "__main__":
    unittest.main()
