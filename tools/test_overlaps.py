#!/usr/bin/env python3
"""tools/test_overlaps.py - the overlap list between the Sidecar bundle's sites and core-ar2 0.22's (the core-ar2 port).

    .venv/bin/python tools/test_overlaps.py

tools/overlaps.py lists each place where one of our sites and one of core's sites touch the same bytes, by mod, so
each port step (a mod moved onto core's routes) can show its count go down. The tests here use made-up sites; the
last one reads a built bundle and the pinned core's mod.json (skipped without a build in build/elek/).
"""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlaps  # noqa: E402


def site(addr, n=2, **kw):
    return dict({"addr": f"0x{addr:08x}", "stock": "00" * n, "op": "bytes", "new": "11" * n}, **kw)


class Pairs(unittest.TestCase):
    def test_touching_sites_overlap_and_neighbours_do_not(self):
        core = [site(0x1000, 8), site(0x2000, 4)]
        ours = [site(0x1006, 2), site(0x1008, 2), site(0x1ffe, 2), site(0x2000, 2), site(0x2004, 2)]
        got = overlaps.find(core, ours)
        self.assertEqual([(o["lo"], o["hi"]) for o in got], [(0x1006, 0x1008), (0x2000, 0x2002)])

    def test_the_owner_comes_from_the_manifest(self):
        man = {"detours": [{"mod": "0026-remote-ui", "addr": 0x1000, "displaced": "00" * 6}],
               "patches": [{"mod": "0029-sendfx-ui", "addr": 0x2000, "expect": "0000", "replace": "ffff"}],
               "elek": {"patches": [{"mod": "0022-looper", "addr": 0x5000, "expect": "40000000"}]}}
        own = overlaps.owner_spans(man)
        self.assertEqual(overlaps.owner_of(own, 0x1004), {"0026-remote-ui"})
        self.assertEqual(overlaps.owner_of(own, 0x2001), {"0029-sendfx-ui"})
        self.assertEqual(overlaps.owner_of(own, 0x3000), set())
        self.assertEqual(overlaps.owner_of(own, 0x5003), {"0022-looper"})
        self.assertEqual(overlaps.owner_of(own, 0x4000), set())

    def test_the_summary_counts_by_mod_and_names_the_clean_ones(self):
        rows = [{"lo": 1, "hi": 3, "mods": ["0021-ext"], "core": "a"}, {"lo": 5, "hi": 7, "mods": ["0021-ext"], "core": "a"},
                {"lo": 9, "hi": 11, "mods": [], "core": "b"}]
        s = overlaps.summary(rows, ["0014-hidden-machines", "0021-ext"])
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["by_mod"], {"0021-ext": 2, "?": 1})
        self.assertEqual(s["core_sites"], 2)
        self.assertEqual(s["clean"], ["0014-hidden-machines"])


class Pinned(unittest.TestCase):
    def test_the_pinned_core_must_be_0_23(self):
        with self.assertRaises(SystemExit):
            overlaps.check_core({"id": "core", "version": "0.22", "sites": []})
        overlaps.check_core({"id": "core", "version": "0.23", "sites": []})

    def test_rc2s_39_overlaps(self):
        """The built 0.5.2 bundle (rc1 + the lock-limit refusal, 4699638) against core 0.22 (247d316; 0.21 at 4e21a5d gave the same) at the pinned elekloader: 39 (38 on rc1, B0 spike
        section 2; the refusal adds 0029's track_lock_set detour 0x400c058c, which core_lock_paste also patches)."""
        tag = "rel0-5-2"
        b = overlaps.ROOT / "build" / "elek" / tag / "mods" / "rytm-sidecar" / "mod.json"
        if not b.exists() or (overlaps.ROOT / "VERSION").read_text().strip() != "0.5.2":
            self.skipTest("needs `make release` of 0.5.2 for OS 1.74 (build/elek/rel0-5-2)")
        rows, s = overlaps.run(tag)
        self.assertEqual(s["total"], 39)
        self.assertEqual(s["core_sites"], 33)
        self.assertEqual(s["by_mod"], {"0023-teensy-drive": 12, "0029-sendfx-ui": 14, "0021-ext": 6, "0026-remote-ui": 3,
                                       "0022-looper": 2, "0025-sendfx-report": 2})
        self.assertEqual(sorted(s["clean"]), ["0014-hidden-machines", "0027-elekloader", "0030-fx-in"])


if __name__ == "__main__":
    unittest.main()
