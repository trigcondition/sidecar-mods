#!/usr/bin/env python3
"""tools/test_core_trim_guard.py - build.py refuses a mod that relies on what a core-trim patch takes out.

    .venv/bin/python tools/test_core_trim_guard.py

The core trim (mods/0027-elekloader/design.md 19) leaves core-ar2's LFO apply, silent-voice site and load meter out.
While those patches are in re/os/<os>.toml core_patches, tools/build.py (check_core_trim, core_trim_refusals) refuses
a storage field with "lfo": true, a mod that writes core_voice_skip_want / core_voice_skips, and one that reads
core_audio_load. Nothing here builds an image: the fake mods are dicts as mod.toml's [elek] storage gives them, and
their objects' undefined symbols as m68k-elf-nm -u lists them (one fake object is assembled when the tool is there).
"""
import os
import shutil
import tomllib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

LFO, VOICE, LOAD = ("core-ar2-0.23-no-lfo-apply.patch", "core-ar2-0.23-no-voice-site.patch",
                    "core-ar2-0.23-no-load-meter.patch")
# the second trim, three files (the split of no-idle-sites.patch): the delay's and the reverb's sites; the sample intake's; the
# render exit's. Each has its own guard, so dropping one file lifts only its own.
FXS, INTAKE, OUT = ("core-ar2-0.23-no-fx-sites.patch", "core-ar2-0.23-no-intake-site.patch",
                    "core-ar2-0.23-no-render-out.patch")
EV_PATCH = {"ev_sample_intake": INTAKE, "ev_render_out": OUT}
# the parameter gates (0027 design.md 23): a file of its own, so dropping it puts stock's parameter pass back
PGATE = "core-ar2-0.23-param-gates.patch"
TRIM = [LFO, VOICE, LOAD, FXS, INTAKE, OUT]
FX38 = {"sym": "sc_fx38h", "scope": "kit", "bits": 7, "offset": 1, "lock": True}


class TestCoreTrimGuard(unittest.TestCase):
    def test_the_tree_has_the_trim_patches_guarded(self):
        """re/os/1.74.toml's core_patches (the tree itself is 1.73's, with none) name each guarded patch."""
        doc = tomllib.loads((build.ROOT / "re" / "os" / "1.74.toml").read_text())
        names = [Path(q).name for q in doc["meta"].get("core_patches", [])]
        for n in TRIM:
            self.assertIn(n, names)
            self.assertIn(n, build.CORE_TRIM_GUARDS)

    def test_our_fields_and_symbols_pass(self):
        self.assertEqual(build.core_trim_refusals(TRIM, {"0029-sendfx-ui": [FX38]},
                                                  {"0027-elekloader": {"core_sample_skip_want", "core_fx_skip_want"}}),
                         [])

    def test_an_lfo_field_is_refused(self):
        why = build.core_trim_refusals(TRIM, {"9999-fake": [dict(FX38, lfo=True)]}, {"9999-fake": set()})
        self.assertEqual(len(why), 1)
        self.assertIn("sc_fx38h", why[0])
        self.assertIn(LFO, why[0])

    def test_a_voice_skip_write_is_refused(self):
        for sym in ("core_voice_skip_want", "core_voice_skips"):
            why = build.core_trim_refusals(TRIM, {}, {"9999-fake": {sym}})
            self.assertEqual(len(why), 1, sym)
            self.assertIn(sym, why[0])
            self.assertIn(VOICE, why[0])

    def test_a_load_meter_read_is_refused(self):
        why = build.core_trim_refusals(TRIM, {}, {"9999-fake": {"core_audio_load"}})
        self.assertEqual(len(why), 1)
        self.assertIn(LOAD, why[0])

    def test_a_reverb_clear_is_refused(self):
        why = build.core_trim_refusals(TRIM, {}, {"9999-fake": {"core_reverb_clear_want"}})
        self.assertEqual(len(why), 1)
        self.assertIn("core_reverb_clear_want", why[0])
        self.assertIn(FXS, why[0])

    def test_a_mod_that_needs_the_delay_site_is_refused(self):
        """the delay's site is not installed: the delay clear would do nothing, the FX skip count would stay 0"""
        for sym in ("core_delay_clear_want", "core_fx_skips"):
            why = build.core_trim_refusals(TRIM, {}, {"9999-fake": {sym}})
            self.assertEqual(len(why), 1, sym)
            self.assertIn(sym, why[0])
            self.assertIn(FXS, why[0])
            self.assertEqual(build.core_trim_refusals([LFO, VOICE, LOAD, INTAKE, OUT], {}, {"9999-fake": {sym}}), [],
                             sym)

    def test_a_subscriber_to_a_site_left_out_is_refused(self):
        for ev in ("ev_sample_intake", "ev_render_out"):
            sub = {"9999-fake": [{"event": ev, "fn": "fake_fn", "order": 50}]}
            why = build.core_trim_refusals(TRIM, {}, {}, sub)
            self.assertEqual(len(why), 1, ev)
            self.assertIn(ev, why[0])
            self.assertIn("fake_fn", why[0])
            self.assertIn(EV_PATCH[ev], why[0])
            # the split: dropping that event's own file lifts its guard, the other two files in or not
            rest = [n for n in TRIM if n != EV_PATCH[ev]]
            self.assertEqual(build.core_trim_refusals(rest, {}, {}, sub), [], ev)
            # and only its own: the other event's file alone does not refuse this subscriber
            self.assertEqual(len(build.core_trim_refusals([EV_PATCH[ev]], {}, {}, sub)), 1, ev)

    def test_no_guard_is_left_for_the_unsplit_file(self):
        self.assertNotIn("core-ar2-0.23-no-idle-sites.patch", build.CORE_TRIM_GUARDS)
        self.assertEqual(set(build.CORE_TRIM_GUARDS[INTAKE]["events"]), {"ev_sample_intake"})
        self.assertEqual(set(build.CORE_TRIM_GUARDS[OUT]["events"]), {"ev_render_out"})
        self.assertNotIn("events", build.CORE_TRIM_GUARDS[FXS])

    def test_our_subscribers_pass(self):
        """ev_render_in keeps its site: 0026's and 0031's render handlers stay; so do the tick and key subscribers."""
        sub = {"0026-remote-ui": [{"event": "ev_render_in", "fn": "rui_render_in", "order": 90},
                                  {"event": "ev_tick", "fn": "rui_tick", "order": 50}]}
        self.assertEqual(build.core_trim_refusals(TRIM, {}, {}, sub), [])

    def test_the_tree_mods_subscribe_to_no_site_left_out(self):
        """every mod.toml of the tree: no [elek] subscriber to an event the trim leaves without a site"""
        gone = set(build.CORE_TRIM_GUARDS[INTAKE]["events"]) | set(build.CORE_TRIM_GUARDS[OUT]["events"])
        for f in sorted((build.ROOT / "mods").glob("*/mod.toml")):
            doc = tomllib.loads(f.read_text())
            for x in (doc.get("elek") or {}).get("subscribe", []):
                self.assertNotIn(x.get("event"), gone, f.parent.name)

    def test_without_the_patch_nothing_is_refused(self):
        self.assertEqual(build.core_trim_refusals([VOICE, LOAD], {"9999-fake": [dict(FX38, lfo=True)]}, {}), [])
        self.assertEqual(build.core_trim_refusals([LFO], {}, {"9999-fake": {"core_audio_load",
                                                                             "core_voice_skip_want"}}), [])

    def test_each_split_file_can_be_dropped_alone(self):
        """The 1.74 core_patches, applied as build.py applies them (-N -F0, a dry run first), to the
        core's source at core_rev with one of the split files (or the parameter gates' file) left out, each in turn: the
        rest applies, so dropping one file restores stock for that part only. (Needs ELEK_DIR at a commit that has
        core_rev.)"""
        doc = tomllib.loads((build.ROOT / "re" / "os" / "1.74.toml").read_text())
        rev = doc["meta"]["core_rev"]
        have = subprocess.run(["git", "-C", str(build.ELEK_DIR), "cat-file", "-e", rev + "^{commit}"],
                              capture_output=True).returncode == 0
        if not have:
            # (a skip that reads like a pass hides that the split was not checked)
            msg = (f"NOT RUN: test_each_split_file_can_be_dropped_alone: {build.ELEK_DIR} lacks the core's commit "
                   f"{rev[:7]}; set ELEK_DIR to an elekloader checkout that has it (e.g. ../elek-{rev[:7]})")
            print(f"\n{'!' * 8} {msg} {'!' * 8}", file=sys.stderr, flush=True)
            SKIPPED_LOUD.append(msg)
            self.skipTest(msg)
        allp = [build.ROOT / q for q in doc["meta"]["core_patches"]]
        for drop in (FXS, INTAKE, OUT, PGATE, None):
            with self.subTest(drop=drop), tempfile.TemporaryDirectory() as d:
                arc = subprocess.run(["git", "-C", str(build.ELEK_DIR), "archive", rev, "mods/core",
                                      "mods/core-ar2"], check=True, capture_output=True).stdout
                subprocess.run(["tar", "-x", "-C", d], input=arc, check=True)
                for q in allp:
                    if q.name == drop:
                        continue
                    for dry in (["--dry-run"], []):
                        r = subprocess.run(["patch", "-p1", "-N", "-F0", "-s", "-r", "-", *dry, "-d", d, "-i", str(q)],
                                           capture_output=True, text=True)
                        self.assertEqual(r.returncode, 0, f"without {drop}: {q.name}: {r.stdout}{r.stderr}")
                # the parameter gates' file is the only one that names them: dropped, no site and no source is left
                js = (Path(d) / "mods" / "core-ar2" / "mod.json").read_text()
                gates = "core_param_c" in js or (Path(d) / "mods" / "core-ar2" / "param.s").exists()
                self.assertEqual(gates, drop != PGATE, f"without {drop}: the gates' sites / param.s present: {gates}")

    def test_check_core_trim_exits(self):
        """check_core_trim on a fake mod: refuses the "lfo" field and the meter's read (an assembled object's
        undefined symbol, when m68k-elf-as is installed)."""
        if not shutil.which("m68k-elf-as"):
            self.skipTest("no m68k-elf-as")
        with tempfile.TemporaryDirectory() as d:
            saved, saved_p = build.BUILD, build.ELEK_CORE_PATCHES
            build.BUILD = Path(d)
            build.ELEK_CORE_PATCHES = [Path(d) / n for n in TRIM]
            try:
                (Path(d) / "obj").mkdir()
                src = Path(d) / "fake.s"
                src.write_text("        .text\n        .globl fake_tick\nfake_tick:\n"
                               "        move.l  core_audio_load, %d0\n        rts\n")
                subprocess.run(["m68k-elf-as", "-mcpu=5475", "-o", str(Path(d) / "obj" / "9999-fake.elf"), str(src)],
                               check=True)
                self.assertEqual(build.undefined_symbols("9999-fake"), {"core_audio_load"})
                mods = {"9999-fake": {"_elek": {"storage": [dict(FX38, lfo=True)],
                                                "subscribe": [{"event": "ev_render_out", "fn": "fake_tick", "order": 1}]}}}
                with self.assertRaises(SystemExit) as cm:
                    build.check_core_trim(mods, ["9999-fake"])
                self.assertIn("lfo", str(cm.exception))
                self.assertIn("core_audio_load", str(cm.exception))
                self.assertIn("ev_render_out", str(cm.exception))
            finally:
                build.BUILD, build.ELEK_CORE_PATCHES = saved, saved_p


SKIPPED_LOUD = []   # the checks that could not run here, repeated after unittest's summary


if __name__ == "__main__":
    prog = unittest.main(exit=False)
    for m in SKIPPED_LOUD:
        print(f"{'!' * 8} {m}", file=sys.stderr)
    sys.exit(0 if prog.result.wasSuccessful() else 1)
