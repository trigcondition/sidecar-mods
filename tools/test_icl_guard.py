#!/usr/bin/env python3
"""The build guards of 0026's I-cache half lock (mods/0026-remote-ui/design.md "icl"):
- the tables (tools/icl_table.py, re/os/1.74.toml [icache_lock] lines and lines1): 256 stock lines each, 16-aligned,
  inside the MAIN OS, at most 2 a set of 128, none over code written at run time (page_info's entry), and the includes
  build.py writes;
- test_cacr_sites (tools/cacr_sites.py): the MOVEC-to-CACR, INTOUCH and CPUSHL words of a built image against the
  allow-lists (stock's by address in re/os/OS.toml [cacr_sites], core's and ours by symbol in
  registry/cacr_sites.toml); a new one fails.
The cacr tests that need the stock image (stock/, never committed) skip without it.

    python3 tools/test_icl_guard.py
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cacr_sites   # noqa: E402
import icl_table    # noqa: E402
import ostarget     # noqa: E402

ROOT = ostarget.ROOT
BASE = ostarget.BASE


def tab(**kw):
    t = dict(icl_table.load("1.74"))
    t.update(kw)
    return t


class TableTest(unittest.TestCase):
    def test_the_174_table(self):
        t = icl_table.load("1.74")
        self.assertIsNotNone(t)
        self.assertEqual(t["table"], "0")
        self.assertEqual(len(t["lines"]), 256)
        sets = {}
        for a in t["lines"]:
            sets.setdefault(a >> 4 & 127, []).append(a)
        self.assertEqual(len(sets), 128)
        self.assertTrue(all(len(v) == 2 for v in sets.values()))
        self.assertEqual(icl_table.problems("1.74"), [])

    def test_the_174_second_table(self):
        t = icl_table.load("1.74")
        self.assertEqual(len(t["lines1"]), 256)
        sets = {}
        for a in t["lines1"]:
            sets.setdefault(a >> 4 & 127, []).append(a)
        self.assertEqual(len(sets), 128)
        self.assertTrue(all(len(v) == 2 for v in sets.values()))
        self.assertNotEqual(set(t["lines1"]), set(t["lines"]))

    def test_the_second_table_gets_the_same_checks(self):
        t = icl_table.load("1.74")
        lines, lines1 = list(t["lines"]), list(t["lines1"])
        third = lines1[:5] + [lines1[0] + 128 * 16 * 3] + lines1[6:]
        pi = ostarget.address_in("1.74", icl_table.symbol_addr("page_info"))
        over = [a for a in lines1 if a >> 4 & 127 != pi >> 4 & 127] + [pi & ~15]
        for bad, why in ((third, "a third is not locked"), (lines1[:-1] + [0x47b48000], "outside the stock MAIN OS"),
                         (lines1[:1] + [lines1[1] + 4] + lines1[2:], "not 16-aligned"), ([], "is empty"),
                         (over, "written at run time")):
            p = icl_table.problems("1.74", tab=tab(lines=lines, lines1=bad))
            self.assertTrue(p and all(x.startswith("lines1: ") for x in p), (why, p))
            self.assertTrue(any(why in x for x in p), (why, p))

    def test_no_173_table(self):
        self.assertIsNone(icl_table.load("1.73"))
        self.assertEqual(icl_table.problems("1.73"), [])

    def test_a_third_line_in_a_set_is_refused(self):
        lines = list(icl_table.load("1.74")["lines"])
        lines[5] = lines[0] + 128 * 16 * 3            # the same set as line 0 (and line 0's pair): three
        p = icl_table.problems("1.74", tab=tab(lines=lines))
        self.assertTrue(any("a third is not locked" in x for x in p), p)

    def test_unaligned_outside_twice_empty(self):
        lines = list(icl_table.load("1.74")["lines"])
        for bad, why in ((lines[:1] + [lines[1] + 4] + lines[2:], "not 16-aligned"),
                         (lines[:-1] + [0x40000000], "outside the stock MAIN OS"),
                         (lines[:-1] + [0x47b48000], "outside the stock MAIN OS"),
                         (lines[:-1] + [lines[0]], "twice"),
                         ([], "is empty")):
            p = icl_table.problems("1.74", tab=tab(lines=bad))
            self.assertTrue(any(why in x for x in p), (why, p))
        p = icl_table.problems("1.74", tab=tab(lines=lines + [lines[0] + 0x40000]))
        self.assertTrue(any("at most 256" in x for x in p), p)

    def test_a_line_over_code_written_at_run_time_is_refused(self):
        pi = ostarget.address_in("1.74", icl_table.symbol_addr("page_info"))
        self.assertEqual(pi, 0x400ff5e0)
        lines = list(icl_table.load("1.74")["lines"])
        keep = [a for a in lines if a >> 4 & 127 != pi >> 4 & 127]
        for a in (pi & ~15, (pi + 5) & ~15):           # the 6-byte jmp's line(s)
            p = icl_table.problems("1.74", tab=tab(lines=keep + [a]))
            self.assertTrue(any("written at run time" in x for x in p), p)
        p = icl_table.problems("1.74", tab=tab(lines=keep + [(pi & ~15) + 16]))
        self.assertFalse(any("written at run time" in x for x in p), p)

    def test_the_include(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "icl_table.inc"
            self.assertEqual(icl_table.emit("1.74", f), 256)
            body = f.read_text().splitlines()
            self.assertIn("        .equ    icl_os, 74", body)
            self.assertIn("        .equ    icl_n, 256", body)
            longs = [int(x.split()[1], 16) for x in body if ".long" in x]
            self.assertEqual(longs, icl_table.load("1.74")["lines"])
            body1 = (Path(d) / "icl_table1.inc").read_text().splitlines()
            self.assertIn("        .equ    icl_n1, 256", body1)
            self.assertEqual([int(x.split()[1], 16) for x in body1 if ".long" in x], icl_table.load("1.74")["lines1"])
            self.assertEqual(icl_table.emit("1.73", f), 0)
            body = f.read_text()
            self.assertIn("icl_os, 0", body)
            self.assertIn("icl_n, 0", body)
            self.assertNotIn(".long", body)
            body1 = (Path(d) / "icl_table1.inc").read_text()
            self.assertIn("icl_n1, 0", body1)
            self.assertNotIn(".long", body1)
            # it assembles (the include as a mod's source names it)
            s, o = Path(d) / "t.s", Path(d) / "t.o"
            icl_table.emit("1.74", f)
            s.write_text('        .text\nt:      .include "icl_table.inc"\nt1:     .include "icl_table1.inc"\n')
            subprocess.run(["m68k-elf-as", "-mcpu=5475", "-I", d, "-o", str(o), str(s)], check=True)

    def test_a_bad_table_stops_the_include(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for x in ("re", "registry"):
                shutil.copytree(ROOT / x, root / x)
            p = root / "re" / "os" / "1.74.toml"
            t = p.read_text()
            first = icl_table.load("1.74")["lines"][0]
            p.write_text(t.replace(f"0x{first:08x},", f"0x{first + 2:08x},", 1))
            with self.assertRaises(SystemExit):
                icl_table.emit("1.74", root / "x.inc", root)


def stock_mainos(os_ver):
    syx = ROOT / "stock" / ostarget.info(os_ver)["stock"]
    if not syx.exists():
        raise unittest.SkipTest(f"no {syx}")
    return ostarget.extract_mainos(syx)


def asm(d, name, body):
    s, o = Path(d) / f"{name}.s", Path(d) / f"{name}.o"
    s.write_text(body)
    subprocess.run(["m68k-elf-as", "-mcpu=5475", "-o", str(o), str(s)], check=True)
    return o


FIXTURE_REGISTRY = """[[allow]]
owner = "core"
symbol = "core_page_info_guard"
kind = "cpushl dc"
count = 5

[[allow]]
owner = "core"
symbol = "core_page_info_guard"
kind = "movec cacr"
count = 1
"""


def fixture_root(d, extra=""):
    """re/ as the tree's, registry/cacr_sites.toml only core's two entries (+ extra): the objects in a test are not a
    whole build, so the tree's exact counts do not apply"""
    root = Path(d) / "root"
    if not root.exists():
        shutil.copytree(ROOT / "re", root / "re")
        (root / "registry").mkdir()
    (root / "registry" / "cacr_sites.toml").write_text(FIXTURE_REGISTRY + extra)
    return root


class CacrSitesTest(unittest.TestCase):
    def test_words(self):
        b = bytes.fromhex("4e7b0002" "4e7b1002" "4e7b0801" "f428" "f46f" "f4a9" "f4e8" "f408" "4e71")
        got = cacr_sites.scan_words(b, 0x1000)
        self.assertEqual(got, [(0x1000, "movec cacr"), (0x1004, "movec cacr"), (0x100c, "intouch"),
                               (0x100e, "cpushl dc"), (0x1010, "cpushl ic"), (0x1012, "cpushl bc")])

    def test_stock_lists_are_the_stock_images(self):
        for os_ver in ("1.73", "1.74"):
            img = stock_mainos(os_ver)
            listed = cacr_sites.stock_allowed(os_ver)
            self.assertEqual(dict(cacr_sites.scan_words(img, BASE)), listed, os_ver)
            self.assertEqual(sum(k == "movec cacr" for k in listed.values()), 1)
            self.assertEqual(sum(k == "cpushl dc" and 0x40004a2a <= a <= 0x40004b6a for a, k in listed.items()), 27)
            bad, _ = cacr_sites.check(img, img, os_ver, {})
            self.assertEqual(bad, [], os_ver)

    def test_a_new_word_in_the_main_os_is_refused(self):
        img = stock_mainos("1.74")
        o = 0x1000
        for word in ("4e7b0002", "f4a8", "f4e8", "f42a"):
            x = bytearray(img)
            x[o:o + len(word) // 2] = bytes.fromhex(word)
            bad, _ = cacr_sites.check(bytes(x), img, "1.74", {})
            self.assertTrue(any(f"0x{BASE + o:08x}" in b for b in bad), (word, bad))
        # the address of a jump the build wrote (a detour into the area) is an operand, not code
        x = bytearray(img)
        x[o:o + 6] = bytes.fromhex("4ef947b6f4a8")
        bad, notes = cacr_sites.check(bytes(x), img, "1.74", {})
        self.assertEqual(bad, [])
        self.assertTrue(any("operand" in n for n in notes), notes)
        x[o:o + 6] = bytes.fromhex("4eb9f4e81234")
        self.assertEqual(cacr_sites.check(bytes(x), img, "1.74", {})[0], [])
        # but not a word the build wrote that follows no jump
        x[o:o + 6] = bytes.fromhex("4e714e71f4a8")
        self.assertNotEqual(cacr_sites.check(bytes(x), img, "1.74", {})[0], [])
        # a cave stub of ours is taken from its object, not raw
        x[o:o + 6] = bytes.fromhex("4e7b00024e71")
        self.assertEqual(cacr_sites.check(bytes(x), img, "1.74", {}, stubs=[(BASE + o, BASE + o + 6)])[0], [])

    def test_objects_by_symbol(self):
        img = stock_mainos("1.74")
        with tempfile.TemporaryDirectory() as d:
            o = asm(d, "m", "        .text\n"
                            "core_page_info_guard:\n  cpushl %dc,(%a0)\n  cpushl %dc,(%a0)\n  cpushl %dc,(%a0)\n"
                            "  cpushl %dc,(%a0)\n  cpushl %dc,(%a0)\n  movec %d0,%cacr\n  rts\n"   # 4 by set and way, 1 by address
                            "other:\n  move.l #0x12345678,%d0\n  jsr ext_fn\n  .word 0x4e71\n  rts\n")
            root = fixture_root(d)
            bad, notes = cacr_sites.check(img, img, "1.74", {"core": [o]}, root=root)
            self.assertEqual(bad, [], "core_page_info_guard's are listed")
            self.assertEqual(notes, [])
            o2 = asm(d, "n", "        .text\nfoo:\n  nop\n  .word 0xf429\n  rts\nbar:\n  movec %d1,%cacr\n"
                             "  cpushl %ic,(%a0)\n  cpushl %bc,(%a2)\n  rts\n")
            bad, _ = cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o2]}, root=root)
            self.assertEqual(len(bad), 4, bad)
            for k in ("intouch in foo", "movec cacr in bar", "cpushl ic in bar", "cpushl bc in bar"):
                self.assertTrue(any(k in b for b in bad), (k, bad))
            # core's under another owner's name: not core's allowance
            bad, _ = cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o]}, root=root)
            self.assertEqual(len(bad), 2, bad)
            # one more than listed
            o3 = asm(d, "p", "        .text\ncore_page_info_guard:\n  movec %d0,%cacr\n  movec %d0,%cacr\n  rts\n")
            bad, _ = cacr_sites.check(img, img, "1.74", {"core": [o3]}, root=root)
            self.assertTrue(any("2 x movec cacr in core_page_info_guard" in b and "1 allowed" in b for b in bad), bad)

    def test_operand_words_must_be_listed(self):
        img = stock_mainos("1.74")
        with tempfile.TemporaryDirectory() as d:
            o = asm(d, "q", "        .text\nother:\n  move.l #0xf4a80000,%d0\n  move.l #0x4e7b0002,%d1\n  rts\n")
            bad, _ = cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o]}, root=fixture_root(d))
            self.assertEqual(len(bad), 2, bad)
            self.assertTrue(any("cpushl ic word in other" in b for b in bad) and
                            any("movec cacr word in other" in b for b in bad), bad)
            entry = ('\n[[operand]]\nowner = "0026-remote-ui"\nsymbol = "other"\nkind = "{k}"\ncount = 1\n{os}')
            root = fixture_root(d, entry.format(k="cpushl ic", os="") + entry.format(k="movec cacr", os='os = "1.74"\n'))
            self.assertEqual(cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o]}, root=root)[0], [])
            # another OS's entry does not count here; nor does a listing with no such word (exact counts)
            root = fixture_root(d, entry.format(k="cpushl ic", os="") + entry.format(k="movec cacr", os='os = "1.73"\n') +
                                entry.format(k="intouch", os=""))
            bad = cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o]}, root=root)[0]
            self.assertEqual(len(bad), 2, bad)
            self.assertTrue(any("movec cacr word in other" in b for b in bad) and any("0 x a intouch word" in b for b in bad), bad)
            # a relocated field is masked: an address that only the link makes a matching word is not seen
            o2 = asm(d, "r", "        .text\nfoo:\n  jsr ext_fn\n  move.l #ext_data,%d0\n  rts\n")
            self.assertEqual(cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o2]}, root=fixture_root(d))[0], [])

    def test_a_cache_op_after_data_is_seen(self):
        """objdump reads data in a text section as code: two data bytes 20 3C read as `move.l #imm,%d0`, so the real
        cpushl after them is taken as that immediate's high word and objdump finds no instruction there. The raw scan
        still finds the word, and it is not listed."""
        img = stock_mainos("1.74")
        with tempfile.TemporaryDirectory() as d:
            o = asm(d, "s", "        .text\nfoo:\n  rts\n  .byte 0x20, 0x3c\n  cpushl %ic,(%a0)\n  nop\n  rts\n")
            ins = [k for _a, k, _s, _o in cacr_sites.instructions(o)]
            self.assertEqual(ins, [], "objdump does not see the cpushl (else this fixture tests nothing)")
            bad, _ = cacr_sites.check(img, img, "1.74", {"0026-remote-ui": [o]}, root=fixture_root(d))
            self.assertTrue(any("cpushl ic" in b and "in foo" in b for b in bad), (ins, bad))

    def test_fewer_found_than_listed_is_refused(self):
        img = stock_mainos("1.74")
        with tempfile.TemporaryDirectory() as d:
            o = asm(d, "t", "        .text\ncore_page_info_guard:\n  cpushl %dc,(%a0)\n  movec %d0,%cacr\n  rts\n")
            bad, _ = cacr_sites.check(img, img, "1.74", {"core": [o]}, root=fixture_root(d))
            self.assertTrue(any("cpushl dc in core_page_info_guard: 1 found, 5 listed" in b for b in bad), bad)

    def test_an_os_without_a_list_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(ROOT / "re", root / "re")
            shutil.copytree(ROOT / "registry", root / "registry")
            p = root / "re" / "os" / "1.74.toml"
            t = p.read_text()
            p.write_text(t[:t.index("[cacr_sites]")] + t[t.index("[icache_lock]") - 1:] if t.index("[cacr_sites]") <
                         t.index("[icache_lock]") else t[:t.index("[cacr_sites]")])
            bad, _ = cacr_sites.check(b"\0" * 64, b"\0" * 64, "1.74", {}, root=root)
            self.assertTrue(bad and "no [cacr_sites]" in bad[0], bad)


class BootCacrTest(unittest.TestCase):
    """the emulator's staleup-boot check (tools/emu/icl_emu.py): the CACR writes of a boot"""
    STOCK = {0x400008E4}
    LF2 = 0x47B64AFE   # the MOVEC, 12 bytes into lf2_inv (0x47B64AF2, 22 bytes)
    BOOT = {(0x47B64AF2, 0x47B64AF2 + 22): 1}
    OFF = 0xA40CE100

    def ok(self, writes, boot=None):
        return cacr_sites.boot_cacr_ok(writes, self.STOCK, self.BOOT if boot is None else boot, self.OFF)

    def test_registry_lists_lf2_inv(self):
        self.assertEqual(cacr_sites.boot_writers(), {"lf2_inv": (1, 22)})

    def test_stock_only_and_stock_plus_lf2_pass(self):
        self.assertTrue(self.ok([(0xA50CE100, 0x400008E4)], {}))
        self.assertTrue(self.ok([(0xA50CE100, 0x400008E4), (self.OFF, self.LF2)]))

    def test_lf2_inv_not_listed_fails(self):
        self.assertFalse(self.ok([(0xA50CE100, 0x400008E4), (self.OFF, self.LF2)], {}))

    def test_unlisted_extra_writer_fails(self):
        self.assertFalse(self.ok([(0xA50CE100, 0x400008E4), (self.OFF, self.LF2), (self.OFF, 0x47B63000)]))

    def test_the_lock_routines_writes_fail(self):   # icl_w1 / icl_w2 are not boot writers
        w1, w2 = 0x47B632C8, 0x47B632DE
        self.assertFalse(self.ok([(0xA50CE100, 0x400008E4), (self.OFF, w1)]))
        self.assertFalse(self.ok([(0xA50CE100, 0x400008E4), (0xA408E800, w2)]))

    def test_listed_writer_with_another_value_or_twice_fails(self):
        self.assertFalse(self.ok([(0xA50CE100, 0x400008E4), (0xA408E800, self.LF2)]))   # IHLCK
        self.assertFalse(self.ok([(0xA50CE100, 0x400008E4), (0xA50CE100, self.LF2)]))
        self.assertFalse(self.ok([(self.OFF, self.LF2), (self.OFF, self.LF2)]))   # more than the registry's count

    def test_a_write_outside_the_function_fails(self):
        self.assertFalse(self.ok([(self.OFF, 0x47B64AF2 + 22)]))
        self.assertFalse(self.ok([(self.OFF, 0x47B64AF2 - 2)]))

    def test_no_write_fails(self):
        self.assertFalse(self.ok([]))


if __name__ == "__main__":
    unittest.main()
