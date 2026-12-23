#!/usr/bin/env python3
"""0031's reply buffer inside its send buffer (mods/0031-remote-keys/diag.s): the bounds are checked when
diag.s assembles. A reply of RP_BYTES is built at rp = tx + RP_AT and packed forward into tx + 6; pack7 must never
write over a reply byte it has not read yet (the last group's k + 6 below RP_AT), and the packed reply with its
6-byte header and F7 must fit in tx (TX_BYTES). This assembles diag.s's own constants and bound block with the
values as built and with values that break each bound; skipped without m68k-elf-as.

    python3 tools/test_rk_buffers.py
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

DIAG = Path(__file__).resolve().parent.parent / "mods" / "0031-remote-keys" / "diag.s"
AS = shutil.which("m68k-elf-as")


def assemble(**override):
    """diag.s's PEEK_MAX, RP_BYTES, RP_AT, TX_BYTES (each replaced by override[name] when given) and its bound block
    (between `| rp-bound-begin` and `| rp-bound-end`), assembled alone -> (returncode, messages)."""
    text = DIAG.read_text()
    lines = []
    for name in ("PEEK_MAX", "RP_BYTES", "RP_AT", "TX_BYTES"):
        m = re.search(rf"^\s*\.equ\s+{name},\s*([^|\n]+)", text, re.M)
        lines.append(f"        .equ {name}, {override.get(name, m.group(1).strip())}")
    block = re.search(r"^\| rp-bound-begin\n(.*?)^\| rp-bound-end", text, re.M | re.S)
    src = "\n".join(lines) + "\n" + (block.group(1) if block else "") + "\n"
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "t.s").write_text(src)
        p = subprocess.run([AS, "-mcpu=5475", "t.s", "-o", "t.o"], cwd=d, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


@unittest.skipUnless(AS, "needs m68k-elf-as")
class ReplyInSendBuffer(unittest.TestCase):
    def test_as_built_assembles(self):
        rc, out = assemble()
        self.assertEqual(rc, 0, out)

    def test_rp_too_low_refused(self):
        rc, out = assemble(RP_AT="148", TX_BYTES="2000")
        self.assertNotEqual(rc, 0, "RP_AT 148 assembled: no bound on pack7 overwriting unread reply bytes")
        self.assertIn("rp overlaps tx", out)

    def test_bigger_reply_refused(self):
        rc, out = assemble(PEEK_MAX="1100", TX_BYTES="2000")
        self.assertNotEqual(rc, 0, "a 1116-byte reply at RP_AT 156 assembled: no bound")
        self.assertIn("rp overlaps tx", out)

    def test_tx_too_short_refused(self):
        rc, out = assemble(TX_BYTES="RP_AT + RP_BYTES - 1")
        self.assertNotEqual(rc, 0, "tx a byte short of the packed reply assembled: no bound")
        self.assertIn("does not fit in tx", out)


if __name__ == "__main__":
    unittest.main()
