#!/usr/bin/env python3
"""tools/test_release_check.py - release_check.py refuses a release that carries a dev-only mod (0031-remote-keys).

    .venv/bin/python tools/test_release_check.py

The rule (release_check.dev_only_problems) on made-up bundles and MAIN OS bytes, and the registry's 0031 claims it
reads. The end-to-end check (a release bundle built with 0031, refused by release_check.py) is a build, not a unit test.
"""
import hashlib
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import release_check as rc  # noqa: E402

BASE = 0x40000400
STOCK = bytes(range(256)) * 16                       # a made-up MAIN OS, 4 KB from BASE
CLAIM = ("0031-remote-keys", BASE + 0x100, 8, hashlib.sha256(STOCK[0x100:0x108]).hexdigest())
CLEAN = {"description": "The Sidecar's mods: 0021-ext, 0026-remote-ui.", "conflicts": ["rytm-0031-remote-keys"],
         "build": {"sources": {"0021-ext.s": "00", "0026-remote-ui.s": "00"}},
         "sites": [{"addr": f"0x{BASE + 0x200:08x}", "len": 6}]}


class DevOnly(unittest.TestCase):
    def test_clean_release(self):
        # a conflicts entry naming 0031 is fine: the bundle refuses to sit beside it
        self.assertEqual(rc.dev_only_problems(CLEAN, STOCK, [CLAIM], BASE), [])

    def test_source_in_bundle(self):
        b = dict(CLEAN, build={"sources": dict(CLEAN["build"]["sources"], **{"0031-remote-keys.s": "00"})})
        self.assertIn("bundle built from 0031-remote-keys.s", rc.dev_only_problems(b, STOCK, [CLAIM], BASE))

    def test_named_in_description(self):
        b = dict(CLEAN, description=CLEAN["description"] + " 0031-remote-keys.")
        self.assertIn("bundle description names 0031-remote-keys", rc.dev_only_problems(b, STOCK, [CLAIM], BASE))

    def test_site_on_claim(self):
        for at in (0x100, 0x104, 0xfc):                # inside, and overlapping its first byte from below
            b = dict(CLEAN, sites=CLEAN["sites"] + [{"addr": f"0x{BASE + at:08x}", "len": 6}])
            self.assertTrue(any("on 0031-remote-keys's claim" in p for p in rc.dev_only_problems(b, STOCK, [CLAIM], BASE)),
                            hex(at))
        b = dict(CLEAN, sites=[{"addr": f"0x{BASE + 0x108:08x}", "len": 6}])   # right after it: not on it
        self.assertEqual(rc.dev_only_problems(b, STOCK, [CLAIM], BASE), [])

    def test_main_os_not_stock(self):
        main = bytearray(STOCK)
        main[0x103] ^= 0xff
        self.assertIn(f"MAIN OS at 0031-remote-keys's claim 0x{BASE + 0x100:08x} (8 B) is not stock",
                      rc.dev_only_problems(CLEAN, bytes(main), [CLAIM], BASE))

    def test_rkdev_version_or_name(self):
        # the dev bundle's own marker is refused even when its sources and description are clean
        self.assertTrue(rc.dev_only_problems(dict(CLEAN, version="0.5.0-rkdev"), STOCK, [CLAIM], BASE))
        self.assertTrue(rc.dev_only_problems(dict(CLEAN, version="0.5.0"), STOCK, [CLAIM], BASE,
                                             names=["rytm-sidecar-0.5.0-rkdev-os1.74.elemod"]))
        self.assertEqual(rc.dev_only_problems(dict(CLEAN, version="0.5.0"), STOCK, [CLAIM], BASE,
                                              names=["rytm-sidecar-0.5.0-os1.74.elemod"]), [])

    def test_metadata_check_needs_no_main_os(self):
        # combine_release has no MAIN OS: main=None checks the bundle only
        self.assertEqual(rc.dev_only_problems(CLEAN, None, [CLAIM], BASE), [])
        b = dict(CLEAN, sites=CLEAN["sites"] + [{"addr": f"0x{BASE + 0x100:08x}", "len": 6}])
        self.assertTrue(rc.dev_only_problems(b, None, [CLAIM], BASE))

    def test_claim_without_hash_fails(self):
        # review L1: a dev-only claim with no stock hash cannot be checked, so it is a problem, not a skip
        nohash = ("0031-remote-keys", BASE + 0x100, 8, None)
        self.assertTrue(any("no stock hash" in p for p in rc.dev_only_problems(CLEAN, STOCK, [nohash], BASE)))

    def test_ported_registry_claims(self):
        # review L1: the 1.74 port's registry too (tools/ostarget.py port 1.74 into a scratch folder)
        import pathlib
        import tempfile
        import ostarget
        if ostarget.tree_os(rc.ROOT) == "1.74":
            self.skipTest("run in the 1.73 source tree")
        with tempfile.TemporaryDirectory() as t:
            out = pathlib.Path(t) / "p"
            ostarget.port("1.74", out, quiet=True)
            claims = rc.dev_only_claims(out)
        self.assertEqual(len(claims), 3)
        self.assertTrue(all(len(h or "") == 64 for _o, _a, _n, h in claims), claims)

    def test_registry_claims(self):
        # the three detours (registry/allocations.toml's 0031 block; four before Phase 2), each with its stock hash
        claims = rc.dev_only_claims()
        self.assertEqual(len(claims), 3)
        self.assertTrue(all(o == "0031-remote-keys" and n in (6, 8) and len(h) == 64 for o, _a, n, h in claims), claims)


class TestOnlyParams(unittest.TestCase):
    """release_check's guard on test-only build params (0021 diag, 0014 test)"""
    def test_params(self):
        R = rc
        ok = {"params": {"0014-hidden-machines": {"variants": 0, "test": 0}, "0021-ext": {"diag": 0, "slots": 1}}}
        assert R.test_only_params(ok) == []
        assert R.test_only_params({}) == [] and R.test_only_params({"params": {"0021-ext": {"slots": 1}}}) == []
        diag = {"params": {"0021-ext": {"diag": 1, "slots": 1}}}
        assert R.test_only_params(diag) == [("0021-ext", "diag", 1)], R.test_only_params(diag)
        both = {"params": {"0021-ext": {"diag": 1}, "0014-hidden-machines": {"test": 1}}}
        assert R.test_only_params(both) == [("0021-ext", "diag", 1), ("0014-hidden-machines", "test", 1)]


class FxGate(unittest.TestCase):
    """The FX gate's sign-off guard: gate on without a sign-off fails, a sign-off for another image fails, gate off passes."""
    IMG = hashlib.sha256(b"this image").hexdigest()
    OTHER = hashlib.sha256(b"another image").hexdigest()
    ON = {"params": {"0026-remote-ui": {"fxgate": 1}}}
    OFF = {"params": {"0026-remote-ui": {"fxgate": 0}}}

    def test_on_without_signoff_fails(self):
        for text in (None, "", "# nothing signed yet\n"):
            self.assertIn("no sign-off", rc.fxgate_problem(self.ON, self.IMG, text))

    def test_on_with_signoff_for_another_hash_fails(self):
        self.assertIn("another image", rc.fxgate_problem(self.ON, self.IMG, f"{self.OTHER} 2026-12-20\n"))
        self.assertIn("another image", rc.fxgate_problem(self.ON, self.IMG, f"{self.IMG[:63]}0 2026-12-20\n"))   # one digit off
        self.assertIn("no sign-off", rc.fxgate_problem(self.ON, self.IMG, f"{self.IMG}\n"))                      # no date: no line

    def test_signoff_date_must_be_a_real_date(self):
        for bad in ("abcd-ef-gh", "2026-99-99", "2026-02-30", "2026/12/20"):
            self.assertIn("no sign-off", rc.fxgate_problem(self.ON, self.IMG, f"{self.IMG} {bad}\n"), bad)

    def test_on_with_signoff_for_this_hash_passes(self):
        self.assertIsNone(rc.fxgate_problem(self.ON, self.IMG, f"# unit checks\n{self.OTHER} 2026-12-01\n{self.IMG} 2026-12-20 # note\n"))

    def test_gate_off_needs_nothing(self):
        self.assertIsNone(rc.fxgate_problem(self.OFF, self.IMG, None))
        self.assertIsNone(rc.fxgate_problem(self.OFF, self.IMG, f"{self.OTHER} 2026-12-20\n"))

    def test_gate_param_missing_counts_as_on(self):
        self.assertIsNotNone(rc.fxgate_problem({"params": {}}, self.IMG, None))

    def test_no_manifest_fails(self):
        self.assertIn("cannot be read", rc.fxgate_problem(None, self.IMG, None))

    def test_no_signoff_is_committed(self):
        # a sign-off is written only after the unit checks, for the build that passed them: none ships with the sources
        self.assertFalse(rc.FXGATE_SIGNOFF.exists())


if __name__ == "__main__":
    unittest.main()
