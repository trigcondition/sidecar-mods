#!/usr/bin/env python3
"""tools/test_store_offsets.py - the bundle's mod storage sits on the bits the Sidecar's own bytes used.

    .venv/bin/python tools/test_store_offsets.py

Core-ar2 0.20+ keeps mod storage in a sound's and a kit's spare bytes. 0.5.x wrote its arp code and tag there (0021)
and its four kit FX words (0025); since the core storage step they are the bundle's storage fields, pinned with "offset" so that every
lockfile, the first build's too, puts them there and a 0.5.x project reads the same bits under the new build (elekloader
#423, e196182; notes in the B0 spike, section 5):

    sound scope: arp code 10 bits at offset 30, tag 14 bits at offset 42 (0021-ext)
    kit scope:   four FX words at offsets 0, 16, 32 and 48, each two halves of 7 bits, at 1 and 8 in the word (0029-sendfx-ui)

0.6.0 added two fields on bits no field had (sound generation 2 in the lockfile; older sounds go through ev_store_adopt):

    sound scope: SFX1 7 bits at offset 0, SFX2 7 bits at offset 7 (0029-sendfx-ui)

Read from the mods' declarations as build.py collects them (mod.toml [elek] storage) and from the committed lockfile
(registry/analog-rytm-mk2.lock.json, build.LOCKFILE) that every build links with; no build needed.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

SOUND = {("sc_arp", "sound", 30, 10), ("sc_tag", "sound", 42, 14)}
# each FX word 38..41 as two 7-bit halves (bits 14..8 and 7..1); bit 15 and bit 0 of the word stay free (0029's marks)
KIT = {(f"sc_fx{38 + i}{h}", "kit", 16 * i + o, 7) for i in range(4) for h, o in (("h", 1), ("l", 8))}
SFX = {("sc_sfx1", "sound", 0, 7), ("sc_sfx2", "sound", 7, 7)}


def pins(fields):
    return {(f["sym"], f["scope"], f.get("offset"), f["bits"]) for f in fields}


def overlaps(fields):
    """the pairs of fields that share a bit of their scope"""
    fs = sorted(pins(fields), key=lambda f: (f[1], f[2]))
    return [(a[0], b[0]) for i, a in enumerate(fs) for b in fs[i + 1:] if a[1] == b[1] and b[2] < a[2] + a[3]]


class StoredOffsets(unittest.TestCase):
    def setUp(self):
        self.storage = {mid: m["_elek"].get("storage", []) for mid, m in build.load_mods(None).items()}

    def test_the_sound_fields_are_pinned_at_30_and_42(self):
        self.assertEqual(pins(self.storage["0021-ext"]), SOUND)

    def test_the_kit_fx_halves_and_the_sound_sfx_fields_are_pinned(self):
        self.assertEqual(pins(self.storage["0029-sendfx-ui"]), KIT | SFX)

    def test_no_two_fields_of_a_scope_overlap(self):
        self.assertEqual(overlaps([f for fs in self.storage.values() for f in fs]), [])
        self.assertEqual(overlaps(json.loads(build.LOCKFILE.read_text())["fields"]), [])
        a, b = (dict(sym=s, scope="sound", offset=o, bits=7) for s, o in (("a", 0), ("b", 6)))
        self.assertEqual((overlaps([a, b]), overlaps([a, dict(b, offset=7)]), overlaps([a, dict(b, scope="kit")])), ([("a", "b")], [], []))

    def test_no_other_mod_declares_storage(self):
        self.assertEqual({mid for mid, f in self.storage.items() if f}, {"0021-ext", "0029-sendfx-ui"})

    def test_no_field_has_an_init(self):
        # core keeps value ^ init: an older build's bits read as they are only without one
        self.assertEqual([f for fs in self.storage.values() for f in fs if "init" in f], [])

    def test_the_committed_lockfile_places_them_there(self):
        self.assertTrue(build.LOCKFILE.exists(), build.LOCKFILE)
        lock = json.loads(build.LOCKFILE.read_text())
        self.assertEqual(lock["device"], "analog-rytm-mk2")
        self.assertEqual(pins(lock["fields"]), SOUND | KIT | SFX)
        self.assertEqual(lock["generation"]["sound"], 2)      # a new sound layout needs a new number, or old sounds are not adopted
        self.assertEqual(lock["freed"], [])


def live_home(f):
    """A 2-byte sound field's live bytes and the first byte's mask, as core-ar2 lays a sound scope out: field bits
    count MSB first, sound byte k lives at +0x6d + (k < 3 ? k : 3k - 5) (store.c sound_at)."""
    first, last = f["offset"] >> 3, (f["offset"] + f["bits"] - 1) >> 3
    at = [0x6d + (k if k < 3 else 3 * k - 5) for k in (first, last)]
    return at[0], at[1], (1 << (8 - (f["offset"] & 7))) - 1


class LiveHomes(unittest.TestCase):
    """The constants that read the fields' live bytes directly - the two audio-interrupt reads and
    sp_sounds in ext.c, the emulator helpers - are the ones the committed lockfile gives."""

    def setUp(self):
        fields = {f["sym"]: f for f in json.loads(build.LOCKFILE.read_text())["fields"]}
        self.arp, self.tag = live_home(fields["sc_arp"]), live_home(fields["sc_tag"])
        self.ext = (build.ROOT / "mods" / "0021-ext" / "ext.c").read_text()
        self.us = (build.ROOT / "tools" / "emu" / "us_emu.py").read_text()

    def test_the_homes(self):
        self.assertEqual((self.arp, self.tag), ((0x71, 0x74, 3), (0x77, 0x7a, 0x3f)))

    def test_ext_c(self):
        hi, lo, m = self.tag
        self.assertIn(f"(snd[{hi:#x}] & {m:#x}) << 8 | snd[{lo:#x}]", self.ext)            # us_track_tag
        self.assertIn(f"mvz.b\t{lo:#x}(%a1),%d2", self.ext)                                # sp_sounds lo
        self.assertIn(f"mvz.b\t{hi:#x}(%a1),%d1", self.ext)                                # sp_sounds hi
        hi, lo, m = self.arp                                                                # ext_render: w = sound + 0x6d
        self.assertIn(f"(w[{hi - 0x6d}] & {m}u) << 8 | w[{lo - 0x6d}]", self.ext)

    def test_emulator_helpers(self):
        for (hi, lo, m), name in ((self.tag, "tag"), (self.arp, "arp")):
            self.assertIn(f"b = e.peek(s, snd + {hi:#x}, 4)", self.us, name)                # b[3] is lo
            self.assertEqual(lo - hi, 3, name)
            self.assertIn(f"(b[0] & {m:#x}) << 8 | b[3]" if m > 3 else f"(b[0] & {m}) << 8 | b[3]", self.us, name)


if __name__ == "__main__":
    unittest.main()
