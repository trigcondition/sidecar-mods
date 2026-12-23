#!/usr/bin/env python3
"""tools/rkeys_client.sh refuses the 1.73 source tree (review L4): 0031 is built for OS 1.74 only, so a client folder
written from 1.73's re/symbols.toml would name 1.73's KEY_TABLE for a 1.74-only firmware.

    python3 tools/test_rkeys_client.py
"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "rkeys_client.sh"


def run(target):
    """rkeys_client.sh in a scratch tree whose re/symbols.toml has this [meta] target, against a folder that is not
    an analoghealth checkout: -> (returncode, output, DEST made?)."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / "tree"
        (root / "tools").mkdir(parents=True)
        (root / "re").mkdir()
        shutil.copy(SCRIPT, root / "tools" / "rkeys_client.sh")
        (root / "re" / "symbols.toml").write_text(f'[meta]\ntarget = "{target}"\n')
        dest = Path(d) / "dest"
        p = subprocess.run(["bash", str(root / "tools" / "rkeys_client.sh"), str(Path(d) / "ah"), str(dest)],
                           capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr, dest.exists()


class Refuse173(unittest.TestCase):
    def test_173_tree_refused(self):
        rc, out, made = run("OS1.73")
        self.assertEqual(rc, 1, out)
        self.assertIn("OS 1.74 only", out)
        self.assertFalse(made)

    def test_174_tree_gets_past_the_guard(self):
        rc, out, _made = run("OS1.74")
        self.assertEqual(rc, 1, out)
        self.assertIn("is not an analoghealth checkout", out)


if __name__ == "__main__":
    unittest.main()
