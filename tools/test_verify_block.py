#!/usr/bin/env python3
"""tools/test_verify_block.py - verify.py's check of the block elekloader appends, and where the DDR buffers must keep off.

    ELEK_DIR=<pinned checkout> .venv/bin/python tools/test_verify_block.py

Synthetic images (no build): core 0.1's block (a 16-aligned .boot end, the run image, under 16 B of padding) passes;
junk after the run image, nonzero bytes between .boot and the run image, a lockfile trailer on a link with no lockfile, or a
trailer that is not the link's own lockfile fail. A core with storage (0.2+) adds the lockfile trailer (elekloader's own
store.trailer here). The buffers keep off the whole area unless the manifest says test_core.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import verify  # noqa: E402

sys.path.insert(0, str(build.ELEK_DIR))
from elekloader import store  # noqa: E402

BASE = 0x40000400
STOCK = 0x1000                      # stock's length in these images
AREA = [0x47B48000, 0x47FFF000]
LOCK = {"elekloader_store": 1, "id": "0x828a73b9", "fields": []}


def image(boot_len, run_len=0x40, pad=b"", gap=None, tail=b""):
    """stock (zeros), .boot at stock's end (0x11 bytes), the gap up to the 16-aligned run image (zeros or `gap`), the
    run image (0x22 bytes), then `pad` or `tail`."""
    boot_lo = BASE + STOCK
    boot_hi = boot_lo + boot_len
    run_lo = (boot_hi + 15) // 16 * 16
    img = bytearray(STOCK) + b"\x11" * boot_len
    g = run_lo - boot_hi
    img += (gap if gap is not None else bytes(g))[:g].ljust(g, b"\0")
    img += b"\x22" * run_len + pad + tail
    elek = {"layout": {"boot": [boot_lo, boot_hi], "run_load": run_lo, "ddr": [AREA[0], AREA[0] + run_len],
                       "bss": [AREA[0] + run_len, AREA[0] + run_len + 0x100], "ddr_spare": 0},
            "area": AREA}
    return elek, bytes(img)


class Block(unittest.TestCase):
    def ok(self, elek, img, lock=None):
        return verify.check_block(elek, img, STOCK, BASE, lock)[0]

    def test_a_release_block_on_core_01_passes(self):
        self.assertTrue(self.ok(*image(0x50)))                       # .boot ends on 16, no padding
        self.assertTrue(self.ok(*image(0x50, pad=bytes(15))))        # under 16 B of padding

    def test_junk_after_the_run_image_fails(self):
        self.assertFalse(self.ok(*image(0x50, pad=bytes(16))))
        self.assertFalse(self.ok(*image(0x50, pad=b"\x33" * 40)))

    def test_nonzero_bytes_between_boot_and_the_run_image_fail(self):
        self.assertTrue(self.ok(*image(0x5e)))                       # tc0's 94 B .boot: 2 zero bytes
        self.assertFalse(self.ok(*image(0x5e, gap=b"\x00\x01")))

    def test_the_links_lockfile_trailer_passes(self):
        elek, img = image(0x5e, tail=store.trailer(LOCK))
        self.assertTrue(self.ok(elek, img, LOCK))

    def test_a_trailer_on_a_link_without_a_lockfile_fails(self):
        elek, img = image(0x50, tail=store.trailer(LOCK))
        self.assertFalse(self.ok(elek, img, None))

    def test_a_trailer_that_is_not_the_links_lockfile_fails(self):
        other = dict(LOCK, id="0x12345678")
        elek, img = image(0x5e, tail=store.trailer(other))
        self.assertFalse(self.ok(elek, img, LOCK))
        elek, img = image(0x5e, tail=store.trailer(LOCK)[:-1])        # cut short
        self.assertFalse(self.ok(elek, img, LOCK))
        elek, img = image(0x5e, tail=store.trailer(LOCK)[:12] + b"{not json" + bytes(400))
        self.assertFalse(self.ok(elek, img, LOCK))

    def test_the_run_image_outside_the_area_fails(self):
        elek, img = image(0x50)
        elek["area"] = [AREA[0] + 4, AREA[1]]
        self.assertFalse(self.ok(elek, img))


class BufferArea(unittest.TestCase):
    def test_a_storage_core_without_test_core_keeps_the_whole_area(self):
        elek, _ = image(0x5e)
        elek["core_version"] = "0.22"
        self.assertEqual(verify.buffer_area(elek), tuple(AREA))

    def test_a_test_core_checks_the_linked_span(self):
        elek, _ = image(0x5e)
        elek["test_core"] = True
        self.assertEqual(verify.buffer_area(elek), (AREA[0], AREA[0] + 0x40 + 0x100))

    def test_a_core_with_the_region_in_its_area_checks_the_linked_span(self):
        # core 0.21 and newer: the area holds the bundle's reserved DDR region, so only the linked span is off limits
        elek, _ = image(0x5e)
        elek["core_region"] = True
        self.assertEqual(verify.buffer_area(elek), (AREA[0], AREA[0] + 0x40 + 0x100))


class CoreFacts(unittest.TestCase):
    def test_which_cores_have_sites_and_the_region(self):
        self.assertFalse(build.core_newer("0.1", (0, 2)))
        self.assertTrue(build.core_newer("0.2", (0, 2)))
        self.assertFalse(build.core_newer("0.20", (0, 21)))
        self.assertTrue(build.core_newer("0.21", (0, 21)))
        self.assertTrue(build.core_newer("0.23", (0, 21)))

    def test_a_core_built_to_another_sha_is_refused(self):
        with self.assertRaises(SystemExit) as cm:
            build.check_core_sha("core-ar2", "0.23", "a" * 64, want="b" * 64)
        self.assertIn("toolchain differs", str(cm.exception))

    def test_the_pinned_sha_passes(self):
        build.check_core_sha("core-ar2", "0.23", "b" * 64, want="b" * 64)

    def test_no_pinned_sha_is_refused_too(self):
        with self.assertRaises(SystemExit) as cm:
            build.check_core_sha("core-ar2", "0.23", "a" * 64, want="")
        self.assertIn("names no core_sha256", str(cm.exception))

    def test_the_1_74_file_pins_core_023_and_its_sha(self):
        import ostarget
        doc = ostarget.info("1.74")
        self.assertEqual(doc["core_version"], "0.23")
        self.assertRegex(doc.get("core_sha256", ""), r"^[0-9a-f]{64}$")
        self.assertEqual(doc["core_rev"], build.ELEK_REV)      # one commit: the builder's and the core source's

    def test_a_version_with_a_letter_still_compares(self):
        self.assertTrue(build.core_newer("0.23a", (0, 21)))
        self.assertFalse(build.core_newer("0.1b", (0, 2)))


class Region(unittest.TestCase):
    LAY = {"ddr": [0x47B48000, 0x47B70000], "bss": [0x47B70000, 0x47B8A000]}

    def test_a_region_clear_of_the_linked_ram_passes(self):
        self.assertIsNone(build.region_clear([{"name": "r", "lo": 0x47C00000, "hi": 0x47F00000}], self.LAY))

    def test_a_region_the_linked_ram_grew_into_is_refused(self):
        lay = {"ddr": [0x47B48000, 0x47BF0000], "bss": [0x47BF0000, 0x47C00010]}
        self.assertIn("overlaps the linked RAM",
                      build.region_clear([{"name": "r", "lo": 0x47C00000, "hi": 0x47F00000}], lay))

    def test_a_region_bundle_refuses_the_drive_loader_from_core_021(self):
        self.assertEqual(build.region_conflicts("0.23"), ["drive-loader"])
        self.assertEqual(build.region_conflicts("0.1"), [])


if __name__ == "__main__":
    unittest.main()
