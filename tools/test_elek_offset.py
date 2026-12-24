#!/usr/bin/env python3
"""tools/test_elek_offset.py - the pinned elekloader takes a storage field's "offset" (the pin the next mod storage needs).

    .venv/bin/python tools/test_elek_offset.py

the core-ar2 port moves the sound's arp code and tag (and the kit's four FX words) into core-ar2 storage fields that sit on the
bits the Sidecar's own bytes already use: a field says "offset": N and the allocator places it there in every
lockfile (elekloader e196182). A builder before that commit refuses such a mod.json ("a storage field is {sym, scope,
bits}"). The tests parse a mod document with the builder's own `elekloader.store`; nothing here builds an image.
They also pin that the profile knows core-ar2 0.21's area (core_ddr), where the Sidecar's code goes with that core,
and that the pinned builder is upstream 247d316 or later: core-ar2 0.22 and the device's own -std=gnu17 (#431), so no
build step of ours has to add that flag to an older core's sources.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

sys.path.insert(0, str(build.ELEK_DIR))
from elekloader import store  # noqa: E402
from elekloader.devices import analog_rytm_mk2 as prof  # noqa: E402


def doc(*fields):
    return {"storage": list(fields)}


class OffsetPins(unittest.TestCase):
    def test_a_field_with_an_offset_is_accepted(self):
        decls = store.parse_decls(doc({"sym": "sc_arp", "scope": "sound", "bits": 10, "offset": 30},
                                      {"sym": "sc_tag", "scope": "sound", "bits": 14, "offset": 42}))
        self.assertEqual(decls, [("sc_arp", "sound", 10), ("sc_tag", "sound", 14)])

    def test_the_offsets_are_read(self):
        m = doc({"sym": "fx_a", "scope": "kit", "bits": 15, "offset": 0},
                {"sym": "fx_b", "scope": "kit", "bits": 15, "offset": 16},
                {"sym": "plain", "scope": "kit", "bits": 4})
        self.assertEqual(store.parse_offsets(m), {"fx_a": 0, "fx_b": 16})

    def test_a_bad_offset_is_refused(self):
        for off in (-1, 1.5, "30", True):
            with self.assertRaises(Exception, msg=repr(off)):
                store.parse_decls(doc({"sym": "x", "scope": "sound", "bits": 4, "offset": off}))


class Core021Area(unittest.TestCase):
    def test_the_profile_knows_core_021s_area(self):
        areas = dict(prof.DEVICE.core_ddr)
        self.assertEqual(areas.get("0.21"), (0x47B48000, 0x47FFF000))


class CorePin(unittest.TestCase):
    def test_the_pinned_core_is_023(self):
        doc = json.loads((build.ELEK_DIR / "mods" / "core-ar2" / "mod.json").read_text())
        self.assertEqual((doc.get("id"), doc.get("version")), ("core", "0.23"))

    def test_the_device_flags_pin_gnu17(self):
        self.assertIn("-std=gnu17", prof.DEVICE.toolchain["cflags"])


if __name__ == "__main__":
    unittest.main()
