#!/usr/bin/env python3
"""tools/test_oldfmt.py - tools/oldfmt.py against the old-format fixtures (tools/emu/fixtures/old051), no emulator.

    python3 tools/test_oldfmt.py

The fixtures are the 0.5.1.1 firmware's own slot images (tools/emu/mk_fixtures.py). These tests pin what each holds, as
the firmware loaded and saved it; tools/emu/imp_emu.py old checks the same decode against what the emulator reports.
The shifted-offset tests show the checks are not trivial: a reader one byte off must disagree.
"""
import gzip
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oldfmt as F  # noqa: E402

FIX = Path(__file__).resolve().parent / "emu" / "fixtures" / "old051"


def load(name):
    return F.Project(gzip.decompress((FIX / f"{name}.slot.gz").read_bytes()))


class Fixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = {n: load(n) for n in ("stock", "tags", "arps", "sendfx", "fullpat")}

    def test_stock_holds_nothing(self):
        s = self.p["stock"].summary()
        self.assertEqual((s["sounds"], s["kit_fx"], s["rows"]), ([], [], []))
        self.assertEqual(self.p["stock"].name, "NEW PROJECT")
        self.assertEqual((len(self.p["stock"].kits), len(self.p["stock"].pool), len(self.p["stock"].patterns)), (129, 128, 129))

    def test_tags(self):
        p = self.p["tags"]
        k0 = [(s.machine, s.tag) for s in p.kits[0].sounds]
        self.assertEqual(k0[:7], [(35, 1), (36, 0x3fff), (37, 0x1234), (38, 0x2000), (39, 0x155), (42, 0x224d), (43, 0)])
        self.assertTrue(all(t == 0 for _, t in k0[7:]))              # the other Sidecar machines: no tag
        self.assertEqual(p.kits[0].sounds[6].reported_tag, F.SAMPLER_TAG)    # SAMPLER's tag is fixed, not stored
        for k, t, m, tag in [(1, 0, 35, 0x0a0a), (1, 3, 42, 0x224d), (2, 4, 36, 0), (64, 5, 37, 2), (127, 11, 39, 0x3fff),
                             (127, 0, 38, 0x1111)]:
            s = p.kits[k + 1].sounds[t]
            self.assertEqual((s.machine, s.tag), (m, tag), (k, t))
        self.assertEqual([(p.pool[j].machine, p.pool[j].tag) for j in (0, 1, 5, 127)],
                         [(35, 1), (42, 0x224d), (39, 0x3fff), (36, 0x1111)])
        self.assertEqual(p.kits[0].fx, [0, 0, 0, 0])

    def test_arps(self):
        p = self.p["arps"]
        self.assertEqual([s.arp for s in p.kits[0].sounds],
                         [0x3ff, 0x3ff, 0x2a5, 0x31a, 0x200, 0x100, 0x0ff, 0x155, 0x2aa, 0x007, 0x3c0, 0x040])
        s = p.kits[0].sounds[0]
        self.assertEqual((s.machine, s.tag, s.arp), (35, 0x1234, 0x3ff))          # tag and code side by side
        s = p.kits[4].sounds[0]
        self.assertEqual((s.machine, s.tag, s.arp), (36, 0x777, 0x2a5))
        self.assertEqual(p.kits[128].sounds[0].arp, 0x155)
        self.assertEqual(p.kits[61].sounds[7].arp, 0x3ff)
        self.assertEqual((p.pool[0].arp, p.pool[9].machine, p.pool[9].tag, p.pool[9].arp), (0x2a5, 37, 0x3fff, 1))

    def test_sendfx(self):
        p = self.p["sendfx"]
        self.assertEqual([k.fx for k in (p.kits[0], p.kits[1], p.kits[2], p.kits[128])],
                         [[0x1100, 0x2200, 0x3300, 0x4400], [0x1100, 0x2200, 0x3300, 0x4400], [0x7f7e, 0x0002, 0x7e00, 0x017e],
                          [0x2a54, 0x0000, 0x0100, 0x7e7e]])
        self.assertEqual((p.kits[0].fx_hi(0), p.kits[0].fx_lo(1), p.kits[2].fx_lo(0), p.kits[2].fx_hi(0)), (0x11, 0, 0x3f, 0x7f))
        self.assertEqual([p.kits[0].sounds[0].sfx, p.kits[0].sounds[3].sfx, p.kits[6].sounds[2].sfx, p.kits[128].sounds[11].sfx],
                         [0x1100, 0x7f7e, 0x0002, 0x0100])
        a = p.patterns[1]
        self.assertEqual([a.fx_lock(0, 0), a.fx_lock(0, 4), a.fx_lock(1, 1), a.fx_lock(2, 8), a.fx_lock(3, 8), a.fx_lock(3, 12)],
                         [(0x21, 0), (0x55, 0x03), (0, 0x11), (0x30, 0x05), (0x7e, 0x7f), (0x01, 0)])      # the rebuild writes 0 for a half with no lock
        self.assertEqual([hex(a.fx_word(0, 4)), hex(a.fx_word(1, 1)), a.fx_word(0, 2)], ["0x5506", "0x22", None])
        self.assertEqual([a.sfx_word(0, 0), a.sfx_word(0, 4), a.sfx_word(0, 8), a.sfx_word(1, 2), a.sfx_word(1, 0)],
                         [0x3342, 0x440a, 0x1000, 0x4400, None])
        self.assertTrue(a.trig(0, 0) and a.trig(12, 12) and not a.trig(0, 3))

    def test_fullpat(self):
        """72 rows requested in each: the firmware's own full rebuild kept 70 and 71 (the rows of FX 41 go first)."""
        p = self.p["fullpat"]
        a, b = p.patterns[1].used(), p.patterns[2].used()
        self.assertEqual((len(a), len(b)), (70, 71))
        self.assertEqual(sorted(r.type for r in a if r.track == 12), [42, 43, 44, 46, 47, 48])
        self.assertFalse([r for r in b if r.type >= 42])
        self.assertEqual({(r.type, r.track) for r in b}, {(1 + i // 12, i % 12) for i in range(71)})

    def test_old_way_tag_migrates(self):
        """A synthetic sound record (not a fixture: 0.5.1.1 cannot save one): slot 47 zero, slot 41 set, a U machine."""
        raw = bytearray(self.p["tags"].kits[0].sounds[2].raw)
        raw[F.OFF_TAG:F.OFF_TAG + 2] = b"\0\0"
        raw[F.OFF_SFX:F.OFF_SFX + 2] = (0x1234).to_bytes(2, "big")
        s = F.Sound(raw)
        self.assertEqual((s.tag, s.old_way), (0x1234, True))
        raw[F.OFF_MACHINE] = 8                                          # a stock machine: the old tag is not read
        self.assertEqual(F.Sound(raw).tag, 0)

    def test_a_wrong_offset_is_seen(self):
        want = [s.tag for s in self.p["tags"].kits[0].sounds[:5]]
        old = F.OFF_TAG
        try:
            F.OFF_TAG = old + 1
            self.assertNotEqual([s.tag for s in load("tags").kits[0].sounds[:5]], want)
        finally:
            F.OFF_TAG = old
        old = F.FX_OFFSET
        try:
            F.FX_OFFSET = old + 2
            self.assertNotEqual(load("sendfx").kits[0].fx, self.p["sendfx"].kits[0].fx)
        finally:
            F.FX_OFFSET = old


if __name__ == "__main__":
    unittest.main()
