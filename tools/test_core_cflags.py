#!/usr/bin/env python3
"""tools/test_core_cflags.py - the flags build.py adds to the core's C, each only when the compiler takes it.

    .venv/bin/python tools/test_core_cflags.py

build.py (probed_core_cflags, add_core_cflags) asks the compiler for -fno-late-combine-instructions and writes what it
takes into the "cflags" of the core's mod.json in the scratch source (mods/0027-elekloader/design.md 20, "The fix
round"); the mods' build.sh take theirs from tools/m68k_probed_cflags.sh. Nothing here builds a core: the compilers are two small scripts, one that takes every option and one that
rejects the flag, and the mod.json is a few lines in the core's layout.
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

FLAG = "-fno-late-combine-instructions"
MOD = '{\n "id": "core", "version": "0.23",\n "license": "GPL-2.0-or-later",\n "sources": ["a.c"],\n "sites": [\n  {"license": 1}\n ]\n}\n'


def fake_gcc(d, rejects):
    p = Path(d) / ("gcc-old" if rejects else "gcc-new")
    p.write_text("#!/bin/sh\ncat > /dev/null\n" + (f'for a in "$@"; do [ "$a" = "{FLAG}" ] && exit 1; done\n' if rejects else "")
                 + "exit 0\n")
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return str(p)


class TestCoreCflags(unittest.TestCase):
    def test_the_flag_is_the_late_combine_one(self):
        self.assertEqual(build.CORE_PROBED_CFLAGS, (FLAG,))

    def test_a_compiler_that_takes_it_gets_it(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(build.probed_core_cflags(fake_gcc(d, False)), [FLAG])

    def test_a_compiler_that_rejects_it_does_not(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(build.probed_core_cflags(fake_gcc(d, True)), [])

    def test_no_compiler_gives_none(self):
        self.assertEqual(build.probed_core_cflags("/nonexistent/m68k-gcc"), [])

    def test_the_flags_go_into_mod_json_and_the_rest_stays(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mod.json"
            p.write_text(MOD)
            build.add_core_cflags(p, [FLAG])
            doc = json.loads(p.read_text())
            self.assertEqual(doc.pop("cflags"), [FLAG])
            self.assertEqual(doc, json.loads(MOD))
            self.assertEqual(p.read_text().replace(f' "cflags": ["{FLAG}"],\n', ""), MOD)

    def test_no_flag_leaves_the_file_alone(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mod.json"
            p.write_text(MOD)
            build.add_core_cflags(p, [])
            self.assertEqual(p.read_text(), MOD)

    def test_cflags_of_its_own_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mod.json"
            p.write_text(MOD.replace(' "license"', ' "cflags": ["-O1"],\n "license"', 1))
            with self.assertRaises(SystemExit):
                build.add_core_cflags(p, [FLAG])

    def test_the_source_says_the_build_added_them(self):
        with tempfile.TemporaryDirectory() as d:
            build.note_core_cflags(Path(d), "core-ar2", [])
            self.assertFalse((Path(d) / "SIDECAR-PATCHES").exists())
            build.note_core_cflags(Path(d), "core-ar2", [FLAG])
            note = (Path(d) / "SIDECAR-PATCHES" / "CFLAGS.txt").read_text()
            self.assertIn("mods/core-ar2/mod.json", note)
            self.assertIn(json.dumps([FLAG]), note)
            self.assertIn("added by the Sidecar build", note)

    def test_the_built_source_archive_carries_the_note(self):
        """core_source_archive packs the whole scratch source, the note with it (as a build makes it)"""
        import tarfile
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "src"
            (src / "mods" / "core-ar2").mkdir(parents=True)
            (src / "mods" / "core-ar2" / "mod.json").write_text(MOD)
            build.add_core_cflags(src / "mods" / "core-ar2" / "mod.json", [FLAG])
            build.note_core_cflags(src, "core-ar2", [FLAG])
            out = Path(d) / "elekloader-abc1234-core-ar2-src.tar.gz"
            build.core_source_archive(src, out)
            with tarfile.open(out) as tar:
                names = tar.getnames()
            self.assertIn("elekloader-abc1234-core-ar2/SIDECAR-PATCHES/CFLAGS.txt", names)
            self.assertIn("elekloader-abc1234-core-ar2/mods/core-ar2/mod.json", names)


ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tools" / "m68k_probed_cflags.sh"


class TestModCflags(unittest.TestCase):
    """The mods' C: tools/m68k_probed_cflags.sh asks the compiler the build.sh compiles with (M68K_GCC, one variable)."""

    def probe(self, gcc):
        r = subprocess.run(["bash", str(PROBE)], env=dict(os.environ, M68K_GCC=gcc), capture_output=True, text=True, check=True)
        return r.stdout.split()

    def test_the_probe_asks_the_compiler_in_m68k_gcc(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.probe(fake_gcc(d, False)), ["-fno-fold-mem-offsets", FLAG])
            self.assertEqual(self.probe(fake_gcc(d, True)), ["-fno-fold-mem-offsets"])

    def test_every_build_sh_compiles_with_the_compiler_it_probed(self):
        used = [p for p in sorted((ROOT / "mods").glob("*/build.sh")) if "m68k_probed_cflags.sh" in p.read_text()]
        self.assertGreaterEqual(len(used), 9)
        for p in used:
            lines = [x for x in p.read_text().splitlines() if not x.lstrip().startswith(("#", "echo"))]
            exp = [i for i, x in enumerate(lines) if x.startswith('export M68K_GCC="${M68K_GCC:-m68k-elf-gcc}"')]
            prb = [i for i, x in enumerate(lines) if x.startswith("PROBED=$(../../tools/m68k_probed_cflags.sh)")]
            self.assertEqual((len(exp), len(prb)), (1, 1), p)
            self.assertLess(exp[0], prb[0], p)
            cc = [x for x in lines if " -S " in x and "$PROBED" in x]
            self.assertTrue(cc, p)
            for x in cc:
                self.assertTrue(x.lstrip().startswith('"$M68K_GCC" '), f"{p}: {x[:60]}")
            for x in lines:   # no compile under the bare name, with or without the probed flags
                self.assertFalse(x.lstrip().startswith("m68k-elf-gcc "), f"{p}: {x[:60]}")


if __name__ == "__main__":
    unittest.main()
