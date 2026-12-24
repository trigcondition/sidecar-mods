#!/usr/bin/env python3
"""tools/emu/suites.py without an emulator: the link-reset unit check against an older emulator checkout; judge(), a
suite's verdict from fake shard logs (the relabels summed against the suite's limit, a guarded shard without its summary, the
skips, a crashed shard and the tests it did not run); the reference builds the suites' tests boot and the files
missing for them, RYTM_EMU from another cwd; --tests.

    python3 tools/test_suites.py
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "emu"))
sys.path.insert(0, str(ROOT / "tools"))
import suites as S             # noqa: E402
import test_linkreset as TL    # noqa: E402  (fake_dtboot)
S.ssd_dir = lambda env=None: (None, "no SSD in the tests")   # never the real SSD (a test that wants one sets its own)
S.ssdpath.free_bytes = lambda path: 10**15                    # a roomy volume (a test that wants a full one sets one)
L = TL.L

OPTS = {o: 2 if o in L.PAIR_OPTS else 1 if o in L.VALUE_OPTS else 0 for o in L.VALUE_OPTS | L.PAIR_OPTS | L.FLAG_OPTS}


def fake_emu(d, opts):
    """an emulator checkout in d with only a src/bin/dtboot.rs over opts"""
    (Path(d) / "src" / "bin").mkdir(parents=True)
    (Path(d) / "src" / "bin" / "dtboot.rs").write_text(TL.fake_dtboot(opts))
    return d


class LinkresetCheckTest(unittest.TestCase):
    """suites.py's run of tools/test_linkreset.py, with RYTM_EMU an emulator checkout of another age"""

    def check(self, opts):
        with tempfile.TemporaryDirectory() as d:
            return S.linkreset_check(sys.executable, dict(os.environ, RYTM_EMU=fake_emu(d, opts)))

    def test_an_older_emulator_is_reported_not_failed(self):
        old = {"--flash", "--qperf", "--reboot"}
        failed, skipped = self.check({o: n for o, n in OPTS.items() if o not in old})
        self.assertIsNone(failed)
        self.assertEqual(len(skipped), 1)
        self.assertIn("lacks 3 option(s) linkreset.py lists, not checked: --flash --qperf --reboot", skipped[0])

    def test_an_option_linkreset_does_not_list_fails(self):
        failed, _ = self.check(dict(OPTS, **{"--new-clock": 1}))
        self.assertIn("dtboot's --new-clock is in no table of linkreset.py", failed)

    def test_the_same_tables_pass(self):
        self.assertEqual(self.check(OPTS)[0], None)


def summary_line(n, runs=20):
    return (f"HARNESS: summary: {n} relabelled (a link reset at the restore, rerun from the cut) of {runs} continued runs, "
            f"limit 4; 0 more with a reset at the restore that stood\n")


class JudgeTest(unittest.TestCase):
    """judge(): a suite's verdict from its shards' logs and exit codes (fake logs)"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def judge(self, suite, shards, strict=False):
        """shards: [(log text, rc, tests)] -> judge()'s result (strict: a --full run's)"""
        jobs, fin = [], []
        for i, (text, rc, tests) in enumerate(shards):
            path = os.path.join(self.tmp.name, f"{suite}.{i + 1}.log")
            Path(path).write_text(text)
            jobs.append(dict(name=f"{suite}.{i + 1}", suite=suite, tests=tests, env={}))
            fin.append(dict(rc=rc, secs=1, log=path))
        return S.judge(suite, jobs, fin, strict)

    def test_guarded_suites(self):
        self.assertEqual({s for s in ("sq", "us", "rled", "sfx", "ram", "bk", "rui", "pc", "cu") if S.guarded(s)},
                         {"sq", "us", "rled", "sfx", "ram"})

    def test_the_limit_is_proportional_to_the_continued_runs(self):
        self.assertEqual([S.suite_limit(n) for n in (0, 28, 205, 400, 401, 720, 939)], [4, 4, 4, 4, 5, 8, 10])

    def test_relabels_summed_over_the_shards(self):
        """us's size: 720 continued runs over two shards, limit 8; the count and the limit on the suite's line"""
        ok = "== a\nPASS a\nALL PASS\n"
        r = self.judge("us", [(ok + summary_line(3, 400), 0, ["a"]), (ok + summary_line(5, 320), 0, ["a"])])
        self.assertEqual((r["harness"], r["runs"], r["limit"], r["verdict"], r["rc"]), (8, 720, 8, "ok", 0))
        self.assertEqual(S.harness_col(r).strip(), "8/8")
        r = self.judge("us", [(ok + summary_line(3, 400), 0, ["a"]), (ok + summary_line(6, 320), 0, ["a"])])
        self.assertEqual((r["harness"], r["limit"], r["verdict"], r["rc"]), (9, 8, "FAIL", 1))
        self.assertTrue(any("9 link resets at the restore relabelled in 720 continued runs" in x and "limit 8" in x
                            for x in r["reasons"]), r["reasons"])

    def test_a_small_suite_has_the_floor(self):
        ok = "== a\nPASS a\nALL PASS\n"
        self.assertEqual(self.judge("sq", [(ok + summary_line(4, 164), 0, ["a"])])["verdict"], "ok")
        self.assertEqual(self.judge("sq", [(ok + summary_line(5, 164), 0, ["a"])])["verdict"], "FAIL")

    def test_a_guarded_shard_without_its_summary_fails(self):
        ok = "== a\nPASS a\nALL PASS\n"
        r = self.judge("sq", [(ok + summary_line(0), 0, ["a"]), (ok, 0, ["a"])])
        self.assertEqual((r["no_summary"], r["verdict"], r["rc"]), (["sq.2"], "FAIL", 1))
        self.assertIn("no summary", S.harness_col(r))
        r = self.judge("bk", [(ok, 0, ["a"])])   # no guard: '-', not a failure
        self.assertEqual((r["harness"], r["no_summary"], r["verdict"], S.harness_col(r).strip()), (None, [], "ok", "-"))


    def test_a_skip_is_counted(self):
        log = ("-- answer: x\n  PASS  answer: y\n  SKIP  answer: the bound without the timing emulator\n"
               "-- xpages: SKIP: the host checkout has no protocol.sendfx_xknobs\nALL PASS\n" + summary_line(0))
        r = self.judge("icl", [(log, 0, ["answer", "xpages"])])
        self.assertEqual((r["skips"], r["verdict"], r["rc"], r["failed"]), (2, "SKIP", 0, 0))
        self.assertEqual(len(r["skip_lines"]), 2)

    def test_every_skip_wording_the_suites_print(self):
        """the forms in the suite scripts (sfu host drop, rui re-plug, skips / lm without the timing emulator); lines
        that only mention skips are no skip"""
        log = ("== drop\n    host drop: skipped (no --usb-host-gone in this dtboot)\n== replug\n"
               "    re-plug: skipped (no --usb-host-gone in this dtboot; RUI_DTBOOT)\n== hostgone\n"
               "    skipped (no --usb-host-gone in this dtboot; RUI_DTBOOT)\n-- busy: x\n"
               "    busy: not run: no usable timing emulator (none)\n-- tunlfo: y\n"
               "    tunlfo wav: 10 and 10 bytes, 4 frames; voice-blocks skipped: on 3, off 0\n"
               "    bite (C always skips, a slide poked): registers 1\n    BD: exits 2, delay skipped 0; delay bus 1\n"
               "ALL PASS\n")
        r = self.judge("bk", [(log, 0, ["drop", "replug", "hostgone", "busy", "tunlfo"])])
        self.assertEqual([x for x, _ in r["skip_list"]], ["drop", "replug", "hostgone", "busy"])

    def test_a_full_run_fails_a_skip_not_allowed(self):
        log = "== frame\n    re-plug: skipped (no --usb-host-gone in this dtboot; RUI_DTBOOT)\nALL PASS\n"
        self.assertEqual(self.judge("rui", [(log, 0, ["frame"])])["verdict"], "SKIP")   # (named / changed: shown)
        r = self.judge("rui", [(log, 0, ["frame"])], strict=True)
        self.assertEqual((r["verdict"], r["rc"]), ("FAIL", 1))
        self.assertTrue(any("frame" in x and "not on suites.py's SKIP_ALLOW" in x for x in r["reasons"]), r["reasons"])

    def test_a_full_run_lets_an_allowed_skip_through(self):
        log = ("-- xpages: SKIP: the host checkout has no protocol.sendfx_xknobs\n-- labels: z\nPASS z\nALL PASS\n"
               + summary_line(0))
        r = self.judge("sfu", [(log, 0, ["xpages", "labels"])], strict=True)
        self.assertEqual((r["verdict"], r["rc"], r["allowed"]), ("SKIP", 0, [("xpages", S.SKIP_ALLOW[("sfu", "xpages")])]))
        self.assertEqual(sorted(t for s, t in S.SKIP_ALLOW if s == "sfu"),
                         sorted(["xpages", "xmisc", "xlock", "xkeys", "xcopy", "xreset", "xfix", "xcc"]))
        self.assertTrue(all(len(why) > 20 for why in S.SKIP_ALLOW.values()))   # each with its reason


    def test_din_without_its_emulator_is_a_skip_not_a_failure(self):
        """din_emu.py on an emulator without DIN MIDI at the wire's rate: a SKIP line a test, exit 0, allowed in a --full run;
        a RYTM_EMU_DIN that names such an emulator fails"""
        env = {k: v for k, v in os.environ.items() if k != "RYTM_EMU_DIN"}
        with tempfile.TemporaryDirectory() as emu, tempfile.TemporaryDirectory() as out:
            os.makedirs(os.path.join(emu, "sections"))
            with open(os.path.join(emu, "sections", "us_t1.json"), "w") as f:
                f.write('{"clock": 7400}')
            env.update(RYTM_EMU=emu, RYTM_OUT_ROOT=out)
            cmd = [sys.executable, os.path.join(os.path.dirname(S.__file__), "din_emu.py"), "t1", "all"]
            r = subprocess.run(cmd, env=env, capture_output=True, text=True)
            self.assertEqual((r.returncode, r.stdout.count("  SKIP  ")), (0, 3), r.stdout + r.stderr)
            j = self.judge("din", [(r.stdout, 0, ["race", "wire", "clock"])], strict=True)
            self.assertEqual((j["verdict"], j["rc"], len(j["allowed"])), ("SKIP", 0, 3), j["reasons"])
            r = subprocess.run(cmd, env=dict(env, RYTM_EMU_DIN=emu), capture_output=True, text=True)
            self.assertEqual((r.returncode, "FAIL" in r.stdout), (1, True), r.stdout + r.stderr)

    def test_an_allowed_test_lets_through_only_its_own_skip_wording(self):
        """sfu's x-tests are allowed for the host-side skip line ("-- xreset: SKIP: ... no protocol"); another skip
        inside the same test (the host drop, when the dtboot cannot do it) is not hidden by it"""
        log = ("-- xreset: SKIP: the host checkout has no protocol.sendfx_xknobs\n"
               "    host drop: skipped (no --usb-host-gone in this dtboot)\nALL PASS\n" + summary_line(0))
        r = self.judge("sfu", [(log, 0, ["xreset"])], strict=True)
        self.assertEqual((r["verdict"], r["rc"]), ("FAIL", 1))
        self.assertTrue(any("xreset" in x and "host drop" in x for x in r["reasons"]), r["reasons"])
        self.assertEqual(len(r["reasons"]), 1, r["reasons"])   # (the host-side line itself is allowed)
        log = "== answer\n  SKIP  answer: the bound without the timing emulator\nALL PASS\n" + summary_line(0)
        self.assertEqual(self.judge("icl", [(log, 0, ["answer"])], strict=True)["verdict"], "SKIP")
        log = "== answer\n  SKIP  answer: x\n    re-plug: skipped (no --usb-host-gone)\nALL PASS\n" + summary_line(0)
        self.assertEqual(self.judge("icl", [(log, 0, ["answer"])], strict=True)["verdict"], "FAIL")

    def test_a_crashed_shard_fails_and_names_the_tests_that_did_not_run(self):
        log = ("== combo\nPASS combo\n== leds\nPASS leds\n== menustock\nTraceback (most recent call last):\n"
               "  File \"rled_emu.py\", line 785, in t_menustock\nFileNotFoundError: manifest.json\n" + summary_line(0))
        r = self.judge("rled", [(log, 1, ["combo", "leds", "menustock", "upmappage", "uplr"])])
        self.assertEqual((r["verdict"], r["rc"]), ("FAIL", 1))
        self.assertEqual(r["crashed"], {"rled.1": dict(why="a traceback", at="menustock",
                                                       not_run=["upmappage", "uplr"])})
        self.assertTrue(any("menustock" in x and "upmappage uplr" in x for x in r["reasons"]), r["reasons"])

    def test_a_crash_hidden_behind_a_known_fail(self):
        """a suite already failing (rc 1 for a known FAIL) still names the crashed shard"""
        fail = "== stockupkeys\nFAIL stockupkeys gridtrig: CLASH\n1 FAILED\n" + summary_line(0)
        crash = "== upmap\nPASS x\n== menustock\nTraceback (most recent call last):\nKeyError: 1\n" + summary_line(0)
        r = self.judge("rled", [(fail, 1, ["stockupkeys"]), (crash, 1, ["upmap", "menustock", "uplr"])])
        self.assertEqual(sorted(r["crashed"]), ["rled.2"])
        self.assertEqual(r["crashed"]["rled.2"]["not_run"], ["uplr"])

    def test_exits_that_are_crashes(self):
        for text, rc, why in (("== a\nPASS a\n", -9, "killed (signal 9)"), ("== a\nno manifest\n", 1,
                                                                          "exit 1 before the end line: no manifest"),
                              ("== a\nPASS a\n", 2, "exit 2")):
            r = self.judge("bk", [(text, rc, ["a", "b"])])
            self.assertEqual(r["crashed"]["bk.1"]["why"], why)
            self.assertEqual((r["crashed"]["bk.1"]["at"], r["crashed"]["bk.1"]["not_run"]), ("a", ["b"]))

    def test_an_exit_message_after_an_earlier_fail(self):
        """bk / rk end a shard with sys.exit("no link") after a FAIL: exit 1 without the suite's end line"""
        log = "== a\nFAIL a: x\n== b\nPASS y\nno link\n" + summary_line(0)
        r = self.judge("bk", [(log, 1, ["a", "b", "c"])])
        self.assertEqual(r["crashed"]["bk.1"], dict(why="exit 1 before the end line: no link", at="b", not_run=["c"]))

    def test_traceback_text_in_a_test_s_output_is_no_crash(self):
        """only the interpreter's unhandled form at the log's end (and a non-zero exit) is a crash"""
        tb = "  host thread: Traceback (most recent call last):\nTraceback (most recent call last):\n  File x\nKeyError: 1\n"
        r = self.judge("rui", [("== a\n" + tb + "PASS a\n== b\nPASS b\nALL PASS\n", 0, ["a", "b"])])
        self.assertEqual((r["crashed"], r["verdict"]), ({}, "ok"))
        r = self.judge("rui", [("== a\n" + tb + "FAIL a: x\n== b\nPASS b\nFAILED: ['a: x']\n", 1, ["a", "b"])])
        self.assertEqual((r["crashed"], r["failed"]), ({}, 1))

    def test_end_lines_of_every_suite_form(self):
        for end in ("ALL PASS", "ar: ALL PASS", "FAILED: ['x']", "FAILED: 2", "2 FAILED: ['x']", "PASS: 0 failed",
                    "FAIL: 1 failed: x", "1 FAIL: x", "FAILED: 1: x", "ar: FAILED: 1"):
            r = self.judge("bk", [(f"== a\nFAIL a: x\n\n{end}\n" + summary_line(0), 1, ["a"])])
            self.assertEqual(r["crashed"], {}, end)

    def test_an_unhandled_traceback_before_the_summary_line(self):
        log = ("mrep_a:\nPASS x\nmrep_b:\nTraceback (most recent call last):\n  File \"x.py\", line 1, in f\n"
               "    g()\nValueError: bad\n" + summary_line(0))
        r = self.judge("bk", [(log, 1, ["mrep_a", "mrep_b", "mrep_c"])])
        self.assertEqual(r["crashed"]["bk.1"], dict(why="a traceback", at="mrep_b", not_run=["mrep_c"]))

    def test_a_crash_before_any_test_header(self):
        r = self.judge("bk", [("Traceback (most recent call last):\nImportError: x\n", 1, ["a", "b"])])
        self.assertEqual(r["crashed"]["bk.1"], dict(why="a traceback", at=None, not_run=["a", "b"]))

    def test_a_plain_failure_is_no_crash(self):
        r = self.judge("bk", [("== a\nFAIL a: x\n== b\nPASS b\n1 FAILED\n", 1, ["a", "b"])])
        self.assertEqual((r["crashed"], r["verdict"], r["failed"]), ({}, "FAIL", 1))


class ReferencesTest(unittest.TestCase):
    """the other builds and emulator files the suites' tests need, read from their scripts (and the helper functions
    they call in other suite modules), and the files suites.py checks before its jobs"""

    def test_found_in_the_suites(self):
        builds = lambda refs: {r for r in refs if r[2] is None}   # noqa: E731  (an Emu(...), not a file)
        self.assertEqual(builds(S.references("rled")["menustock"]), {("rui1048base", "MENU_PREV", None)})
        self.assertEqual(S.references("bk")["dspold"], {("rui1043", "OLD_TAG", None)})
        self.assertEqual(S.references("rui")["rehello_old"], {("rui1043", None, None)})
        md = S.references("md")
        self.assertEqual({t for t, r in md.items() if ("rel0-3-0", None, None) in r}, {"same030", "dspold", "dspmix"})
        self.assertIn(("f44b", None, None), set().union(*S.references("sa44").values()))
        self.assertEqual(S.references("pc"), {})

    def test_files_read_directly(self):
        """ar's 0.3.1 card (not through Emu), US_REF's reference outputs (only when it is set), the emulator's card;
        sfx's us_ffstock is made by sfx itself when missing"""
        self.assertEqual(S.references("ar")["old"], {("rel0-3-1", None, ("emu:sections/us_rel0-3-1.img",))})
        us = S.references("us")
        self.assertEqual(us["smpref"], {(None, "US_REF", ("root:build/emu/{tag}/smpref.bin",))})
        self.assertEqual(us["smpall"], {(None, "US_REF", ("root:build/emu/{tag}/smpall.bin",))})
        self.assertIn((None, None, ("emu:sections/led.img",)), set().union(*S.references("rk").values()))
        self.assertFalse(any("ffstock" in str(r) for r in S.references("sfx").values()))

    def test_calls_into_helper_modules(self):
        """an Emu() in a function of another suite module, reached from a test (two calls deep), counts for that test
        only; one in a helper no test reaches does not count"""
        with tempfile.TemporaryDirectory() as root:
            d = Path(root) / "tools" / "emu"
            d.mkdir(parents=True)
            (d / "hx_emu.py").write_text(
                "import os\nimport hy_emu as H\nfrom hy_emu import far\n\n\ndef t_a(e):\n    H.near(e)\n\n\n"
                "def t_b(e):\n    far(e)\n\n\ndef t_c(e):\n    pass\n\n\nTESTS = dict(a=t_a, b=t_b, c=t_c)\n")
            (d / "hy_emu.py").write_text(
                "import os\n\n\ndef near(e):\n    return deeper(e)\n\n\ndef deeper(e):\n    return Emu('ref1')\n\n\n"
                "def far(e):\n    return U.Emu(os.environ.get('FAR_TAG', 'ref2'))\n\n\ndef unused(e):\n"
                "    return Emu('ref3')\n")
            saved = S.ROOT
            self.addCleanup(setattr, S, "ROOT", saved)
            S.ROOT = root
            S.module_index.cache_clear()
            self.addCleanup(S.module_index.cache_clear)
            self.assertEqual(S.references("hx"), {"a": {("ref1", None, None)}, "b": {("ref2", "FAR_TAG", None)}})

    def test_only_the_tests_that_run(self):
        card = (None, "emu:sections/led.img")   # (rled's stock runs copy the emulator's card)
        self.assertEqual(set(S.needs("rled", ["combo", "leds"], {})), set())
        self.assertEqual(S.needs("rled", ["menustock"], {}), {("rui1048base", None): ["rled menustock (MENU_PREV)"],
                                                             card: ["rled menustock"]})
        self.assertEqual(S.needs("rled", ["menustock"], {"MENU_PREV": "rui1047"})[("rui1047", None)],
                         ["rled menustock (MENU_PREV)"])
        self.assertIn(("rui1048base", None), S.needs("rled", None, {}))   # (all its tests)
        self.assertEqual(S.needs("us", ["smpref"], {}), {})   # (US_REF unset: no reference)
        self.assertEqual(S.needs("us", ["smpref"], {"US_REF": "r9"}),
                         {("r9", "root:build/emu/r9/smpref.bin"): ["us smpref (US_REF)"]})

    def test_missing_files_named_with_how_to_get_them(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as emu:
            def have(*paths):
                for p in paths:
                    Path(p).parent.mkdir(parents=True, exist_ok=True)
                    Path(p).write_text("x")
            have(*(os.path.join(emu, "sections", f"us_t1.{x}") for x in ("snap", "json", "img")),
                 os.path.join(emu, "fw", "AR173_us_t1.syx"), os.path.join(root, "build", "emu", "t1", "manifest.json"),
                 os.path.join(root, "build", "emu", "rui1048base", "manifest.json"),
                 os.path.join(emu, "sections", "led.img"))
            jobs = [dict(name="rled.7", suite="rled", tests=["upmap", "menustock"], env={}),
                    dict(name="bk.1", suite="bk", tests=["dspold"], env={}),
                    dict(name="pc", suite="pc", tests=None, env={})]
            lines = S.missing(jobs, "t1", root, emu, {})
            text = "\n".join(lines)
            for f in ("fw/AR173_us_rui1048base.syx", "sections/us_rui1048base.snap", "sections/us_rui1048base.json",
                      "sections/us_rui1048base.img", "build/emu/rui1043/manifest.json", "fw/AR173_us_rui1043.syx"):
                self.assertIn(f, text)
            self.assertNotIn("build/emu/rui1048base/manifest.json", text)
            self.assertNotIn("us_t1", text)
            self.assertIn("rled menustock (MENU_PREV)", text)
            self.assertIn("copy build/emu/rui1043/ (manifest.json and its .elf files) from an older mods worktree", text)
            self.assertEqual(len(lines), 3)   # rui1048base: its 4 in the emulator; rui1043: its manifest, its 4
            self.assertEqual(S.missing(jobs[:1], "t1", root, emu, {"MENU_PREV": "t1"}), [])   # (the override)
            ar = S.missing([dict(name="ar", suite="ar", tests=["old"], env={})], "t1", root, emu, {})
            self.assertEqual(len(ar), 1)
            self.assertTrue(ar[0].startswith(os.path.join(emu, "sections", "us_rel0-3-1.img") + ": "), ar)
            self.assertIn("ar old", ar[0])
            us = S.missing([dict(name="us", suite="us", tests=["smpref"], env={})], "t1", root, emu, {"US_REF": "r9"})
            self.assertEqual(len(us), 1)
            self.assertTrue(us[0].startswith(os.path.join(root, "build", "emu", "r9", "smpref.bin") + ": "), us)
            os.remove(os.path.join(emu, "sections", "us_t1.snap"))
            self.assertEqual(S.missing(jobs[2:], "t1", root, emu, {}),
                             [os.path.join(emu, "sections", "us_t1.snap") + ": the base of t1: make it with "
                              "tools/emu/us_base.sh t1 (right after building it)"])


class EmuPathTest(unittest.TestCase):
    """RYTM_EMU resolved one way: a relative path from the tree's root, whatever the caller's cwd; the plan's checks
    and tools/test_linkreset.py find the emulator's files there (not a helper compared with itself)"""

    def test_a_relative_rytm_emu_from_another_cwd(self):
        with tempfile.TemporaryDirectory() as emu, tempfile.TemporaryDirectory() as cwd:
            for f in ("fw/AR173_us_t1.syx", "sections/us_t1.snap", "sections/us_t1.json", "sections/us_t1.img"):
                Path(emu, f).parent.mkdir(parents=True, exist_ok=True)
                Path(emu, f).write_text("x")
            fake_emu(os.path.join(emu, "e2"), OPTS)   # (a dtboot.rs with linkreset's own tables)
            Path(emu, "src").symlink_to(Path(emu, "e2", "src"))
            env = dict(os.environ, RYTM_EMU=os.path.relpath(emu, ROOT))
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "emu" / "suites.py"), "t1", "pc", "--plan"],
                               cwd=cwd, env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse([x for x in r.stdout.splitlines() if x.startswith("MISSING") and
                              ("/fw/" in x or "/sections/" in x)], r.stdout)   # (the base's files found)
            self.assertNotIn("skipped", r.stdout)   # (its dtboot.rs found: no skip note)
            t = subprocess.run([sys.executable, str(ROOT / "tools" / "test_linkreset.py"), "-v"], cwd=cwd, env=env,
                               capture_output=True, text=True)
            self.assertNotIn("(RYTM_EMU)", t.stdout + t.stderr)
            self.assertNotIn("test_the_table_is_dtboots (__main__.VariantTest.test_the_table_is_dtboots) ... skipped",
                             t.stdout + t.stderr)


class TestsOptionTest(unittest.TestCase):
    def plan(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "tools" / "emu" / "suites.py"), "t1", *args, "--plan"],
                              capture_output=True, text=True)

    def test_named_tests_as_one_job(self):
        r = self.plan("sq", "--tests", "fillwrite,fillpersist")
        jobs = [x for x in r.stdout.splitlines() if x.startswith("  job")]
        self.assertEqual(len(jobs), 1, r.stdout + r.stderr)
        self.assertTrue(jobs[0].endswith("tools/emu/sq_emu.py t1 fillwrite fillpersist"), jobs[0])

    def test_unknown_test_or_two_suites_refused(self):
        self.assertIn("not in it: ['nosuch']", self.plan("sq", "--tests", "fillwrite,nosuch").stderr)
        self.assertIn("--tests takes one named suite", self.plan("sq", "us", "--tests", "fillwrite").stderr)


class MainTest(unittest.TestCase):
    """main() end to end with run_job replaced by fake logs: the suite's line, its reasons, the exit code"""

    def main(self, argv, log, rc=1, root=None):
        """main() with argv; every job's log is `log`, its exit rc; root: another tree root (its tools/ the real one)"""
        seen = []

        def fake_run(job, py, tag, env0, keep, suffix="", sdir=None):
            seen.append(sdir)
            path = os.path.join(sdir, job["name"] + ".log")
            Path(path).write_text(log)
            return rc, 0.5, path
        saved = (S.run_job, S.missing, S.linkreset_check, sys.argv, S.ROOT)
        self.addCleanup(lambda: (setattr(S, "run_job", saved[0]), setattr(S, "missing", saved[1]),
                                 setattr(S, "linkreset_check", saved[2]), setattr(sys, "argv", saved[3]),
                                 setattr(S, "ROOT", saved[4])))
        S.run_job, S.missing, S.linkreset_check = fake_run, lambda *a: [], lambda *a: (None, [])
        S.ROOT = root or S.ROOT
        sys.argv = ["suites.py"] + argv
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = S.main()
        return code, buf.getvalue(), seen

    def test_a_crashed_named_run(self):
        with tempfile.TemporaryDirectory() as out:
            rc, text, _ = self.main(["t1", "rled", "--tests", "combo,menustock,upmappage", "--out", out],
                                    "== combo\nPASS combo\n== menustock\nTraceback (most recent call last):\nKeyError: 1\n")
            self.assertEqual(rc, 1)
            self.assertRegex(text, r"rled  FAIL rc=1 +1 pass +0 fail +0 skip +0/4 +\(1 no summary\) harness")
            self.assertIn("crashed: rled (a traceback) in menustock; did not run: upmappage", text)
            self.assertIn(os.path.join(out, "summary.json"), text)
            self.assertTrue(os.path.exists(os.path.join(out, "summary.json")))

    def test_named_tests_without_out_leave_the_full_run_alone(self):
        """--tests without --out: the logs, summaries, est.json and job dir go to build/suites-named, never over a
        full run's build/suites"""
        with tempfile.TemporaryDirectory() as root:
            os.symlink(ROOT / "tools", os.path.join(root, "tools"))
            full = Path(root) / "build" / "suites"
            full.mkdir(parents=True)
            for f in ("sq.log", "sq.times", "summary.json", "summary.txt", "est.json"):
                (full / f).write_text("the full run's\n")
            rc, text, seen = self.main(["t1", "sq", "--tests", "fillwrite"], "== fillwrite\nPASS x\nALL PASS\n",
                                       rc=0, root=root)
            named = os.path.join(root, "build", "suites-named")
            self.assertEqual(seen, [named])
            self.assertEqual({f.name: f.read_text() for f in full.iterdir()},
                             {f: "the full run's\n" for f in ("sq.log", "sq.times", "summary.json", "summary.txt",
                                                              "est.json")})
            self.assertTrue(os.path.exists(os.path.join(named, "summary.json")))
            self.assertEqual(S.out_dir(None, None), os.path.join(root, "build", "suites"))
            self.assertEqual(S.out_dir(None, "fillwrite"), named)

    def test_without_out_the_output_goes_to_the_mounted_ssd(self):
        """the SSD mounted: $SIDECAR_SSD/out/<tree>/<tag>/suites (named: suites-named), said in one line that shows the
        folder only as $SIDECAR_SSD; est.json stays on the internal disk (the plan reads it there); --out still wins"""
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as ssd, \
                tempfile.TemporaryDirectory() as out:
            os.symlink(ROOT / "tools", os.path.join(root, "tools"))
            self.addCleanup(setattr, S, "ssd_dir", S.ssd_dir)
            S.ssd_dir = lambda env=None: (ssd, "mounted")
            os.environ["SIDECAR_SSD"], saved = ssd, os.environ.get("SIDECAR_SSD")
            self.addCleanup(lambda: os.environ.pop("SIDECAR_SSD") if saved is None else os.environ.update(SIDECAR_SSD=saved))
            tree = os.path.basename(root)
            old = os.path.join(root, "build", "suites")
            os.makedirs(old)
            for f in ("rled.log", "rled.times", "summary.json", "summary.txt", "fxo-cost-t0.log", "est.json"):
                with open(os.path.join(old, f), "w") as fh:
                    fh.write("an earlier run's\n")
            rc, text, seen = self.main(["t1", "sq"], "== fillwrite\nPASS x\nALL PASS\n", rc=0, root=root)
            want = os.path.join(ssd, "out", tree, "t1", "suites")
            # the internal dir's old logs and summaries must not read as this run's: moved to stale/, LATEST names the SSD
            self.assertEqual(sorted(os.listdir(old)), ["LATEST", "est.json", "stale"])
            self.assertEqual(sorted(os.listdir(os.path.join(old, "stale"))),
                             ["fxo-cost-t0.log", "rled.log", "rled.times", "summary.json", "summary.txt"])
            with open(os.path.join(old, "LATEST")) as fh:
                latest = fh.read()
            self.assertIn(f"$SIDECAR_SSD/out/{tree}/t1/suites", latest)
            self.assertNotIn(ssd, latest)
            self.assertEqual(set(seen), {want})
            self.assertIn(f"output on the SSD: $SIDECAR_SSD/out/{tree}/t1/suites", text)
            self.assertNotIn(ssd, text)
            self.assertTrue(os.path.exists(os.path.join(want, "summary.json")))
            self.assertTrue(os.path.exists(os.path.join(root, "build", "suites", "est.json")))
            self.assertFalse(os.path.exists(os.path.join(want, "est.json")))
            rc, text, seen = self.main(["t1", "sq", "--tests", "fillwrite"], "== fillwrite\nPASS x\nALL PASS\n", rc=0, root=root)
            self.assertEqual(set(seen), {os.path.join(ssd, "out", tree, "t1", "suites-named")})
            rc, text, seen = self.main(["t1", "sq", "--out", out], "== fillwrite\nPASS x\nALL PASS\n", rc=0, root=root)
            self.assertEqual(set(seen), {out})
            self.assertNotIn("SSD", text)

    def test_an_ssd_at_its_free_floor_leaves_the_output_on_the_internal_disk(self):
        """the SSD volume holds other data too: a run that would leave less than the floor free writes nothing there"""
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as ssd:
            os.symlink(ROOT / "tools", os.path.join(root, "tools"))
            self.addCleanup(setattr, S, "ssd_dir", S.ssd_dir)
            self.addCleanup(setattr, S.ssdpath, "free_bytes", S.ssdpath.free_bytes)
            S.ssd_dir = lambda env=None: (ssd, "mounted")
            S.ssdpath.free_bytes = lambda path: S.ssdpath.FLOOR + 10**6     # a fixed volume just over the floor
            os.environ["SIDECAR_SSD"], saved = ssd, os.environ.get("SIDECAR_SSD")
            self.addCleanup(lambda: os.environ.pop("SIDECAR_SSD") if saved is None else os.environ.update(SIDECAR_SSD=saved))
            rc, text, seen = self.main(["t1", "sq"], "== fillwrite\nPASS x\nALL PASS\n", rc=0, root=root)
            self.assertEqual(set(seen), {os.path.join(root, "build", "suites")})
            self.assertIn("output on the internal disk", text)
            self.assertIn("GB free", text)
            self.assertEqual(os.listdir(ssd), [])

    def test_ssd_writers_take_the_write_lock_and_count_each_others_reservations(self):
        """a suite run writes for hours: it reserves its estimate on the SSD (other writers count it) until it exits,
        and checks the room under the SSD's write lock (another writer's copy or pack is not between)"""
        import fcntl
        with tempfile.TemporaryDirectory() as ssd:
            self.addCleanup(setattr, S, "ssd_dir", S.ssd_dir)
            self.addCleanup(setattr, S.ssdpath, "free_bytes", S.ssdpath.free_bytes)
            self.addCleanup(setattr, S, "LOCK_WAIT", getattr(S, "LOCK_WAIT", None))
            S.ssd_dir = lambda env=None: (ssd, "mounted")
            S.ssdpath.free_bytes = lambda path: S.ssdpath.FLOOR + 2 * S.OUT_EST     # room for two runs
            d, line, _ = S.ssd_out("t1", None)
            self.assertTrue(d and "on the SSD" in line, line)
            self.assertEqual(os.listdir(os.path.join(ssd, S.ssdpath.RESERVE)), [str(os.getpid())])
            S.ssdpath.reserve(ssd, 2 * S.OUT_EST, pid=os.getppid())                 # another running writer
            d, line, _ = S.ssd_out("t2", None)
            self.assertIsNone(d)
            self.assertIn("reserved by running writers", line)
            S.ssdpath.release(ssd, pid=os.getppid())
            S.LOCK_WAIT = 0
            with open(os.path.join(ssd, S.ssdpath.LOCK), "a") as held:
                fcntl.flock(held, fcntl.LOCK_EX)
                d, line, _ = S.ssd_out("t3", None)
            self.assertIsNone(d)
            self.assertIn("write lock", line)
            S.ssdpath.release(ssd)

    def test_an_unmounted_ssd_leaves_the_output_on_the_internal_disk(self):
        with tempfile.TemporaryDirectory() as root:
            os.symlink(ROOT / "tools", os.path.join(root, "tools"))
            self.addCleanup(setattr, S, "ssd_dir", S.ssd_dir)
            S.ssd_dir = lambda env=None: (None, "the SSD volume is not mounted")
            gone = os.path.join(root, "no-ssd", "x")
            os.environ["SIDECAR_SSD"], saved = gone, os.environ.get("SIDECAR_SSD")
            self.addCleanup(lambda: os.environ.pop("SIDECAR_SSD") if saved is None else os.environ.update(SIDECAR_SSD=saved))
            os.makedirs(os.path.join(root, "build", "suites"))
            with open(os.path.join(root, "build", "suites", "LATEST"), "w") as fh:
                fh.write("an earlier run on the SSD\n")
            rc, text, seen = self.main(["t1", "sq"], "== fillwrite\nPASS x\nALL PASS\n", rc=0, root=root)
            self.assertEqual(set(seen), {os.path.join(root, "build", "suites")})
            self.assertIn("output on the internal disk: the SSD volume is not mounted", text)
            self.assertFalse(os.path.exists(os.path.join(root, "build", "suites", "LATEST")))   # this run is here
            self.assertFalse(os.path.exists(os.path.dirname(gone)))

    def test_a_run_says_it_drops_rk_for_a_build_without_0031(self):
        """rk needs 0031-remote-keys (RUI_DEV=1 builds): without it the suite is dropped, and the run's output and summary.json
        say so, at the start and at the end (the plan's note alone left a real run silent)"""
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            os.symlink(ROOT / "tools", os.path.join(root, "tools"))
            (Path(root) / "build").mkdir()
            (Path(root) / "build" / "rui_t1.mods").write_text("0021-ext 0026-remote-ui\n")
            rc, text, _ = self.main(["t1", "rk", "sq", "--out", out], "== fillwrite\nPASS x\nALL PASS\n", rc=0, root=root)
            line = "skipped: rk: t1 has no 0031-remote-keys (build/rui_t1.mods; RUI_DEV=1 builds have)"
            self.assertEqual(text.count(line), 2, text)
            self.assertNotRegex(text, r"(?m)^rk ")
            js = json.load(open(os.path.join(out, "summary.json")))
            self.assertEqual((js["skipped"], "rk" in js["suites"], "sq" in js["suites"]), ([line[9:]], False, True))

    def test_a_full_run_prints_the_allowed_skips(self):
        with tempfile.TemporaryDirectory() as out:
            rc, text, _ = self.main(["t1", "--full", "--out", out], "-- xpages: SKIP: no sendfx_xknobs\nALL PASS\n"
                                    + summary_line(0), rc=0)
            self.assertEqual(rc, 1)   # (the same skip in every other suite is not allowed)
            self.assertIn("skips allowed in a --full run (SKIP_ALLOW in suites.py):", text)
            self.assertIn("  sfu xpages (skipped in this run): " + S.XHOST_WHY, text)
            self.assertRegex(text, r"(?m)^sfu +SKIP rc=0 ")
            self.assertRegex(text, r"(?m)^pc +FAIL rc=1 ")
            self.assertIn("not on suites.py's SKIP_ALLOW: xpages", text)
            js = json.load(open(os.path.join(out, "summary.json")))
            self.assertEqual((js["suites"]["sfu"]["verdict"], len(js["skip_allow"])), ("SKIP", len(S.SKIP_ALLOW)))

class KnownFailuresTest(unittest.TestCase):
    """tools/emu/known_failures.json: a suite that fails only on listed checks is KNOWN, not FAIL"""

    RLED = ("== stockupkeys\n  PASS  stockupkeys gridtrig: UP held + TRIG: FREE\n"
            "  FAIL  stockupkeys gridtrig: UP held + RECORD: CLASH   [['oled']]\n"
            "  FAIL  stockupkeys gridtrig: UP held + PLAY: CLASH   [['oled']]\n"
            "2 FAILED: ['stockupkeys gridtrig: UP held + RECORD: CLASH', 'stockupkeys gridtrig: UP held + PLAY: CLASH']\n"
            + summary_line(0))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.known = S.known_failures()

    def judge(self, suite, text, rc, known=None):
        path = os.path.join(self.tmp.name, f"{suite}.log")
        Path(path).write_text(text)
        return S.judge(suite, [dict(name=suite, suite=suite, tests=None, env={})], [dict(rc=rc, secs=1, log=path)],
                       known=self.known if known is None else known)

    def test_the_file_is_read_and_lists_the_four_known_checks(self):
        self.assertEqual([(e["suite"], bool(e.get("flaky"))) for e in self.known],
                         [("rled", False), ("rled", False), ("lm", False), ("sv", True)])
        for e in self.known:
            self.assertTrue(e["check"] and e["reason"] and e["since"], e)

    def test_only_known_checks_failed_is_KNOWN_and_visible(self):
        r = self.judge("rled", self.RLED, 1)
        self.assertEqual((r["verdict"], r["rc"], r["failed"]), ("KNOWN", 0, 2))   # (the FAIL count stays: it is visible)
        self.assertEqual(len(r["known"]), 2)
        self.assertIn("KNOWN since 2026-11-13", r["known"][0])
        self.assertIn("UP held + RECORD: CLASH", r["known"][0])

    def test_one_unknown_failure_keeps_it_FAIL(self):
        r = self.judge("rled", self.RLED + "  FAIL  stockupkeys gridtrig: UP held + SRC: CLASH\n", 1)
        self.assertEqual((r["verdict"], r["rc"]), ("FAIL", 1))
        self.assertEqual(len(r["known"]), 2)

    LM = ("FAIL: lm-long-next: a Sidecar host throughout (0026 quiet never began: rui_qn 0, 0) - quiets 1, wakes 1\n"
          "FAILED: lm-long-next: a Sidecar host throughout (0026 quiet never began: rui_qn 0, 0)\n" + summary_line(0))

    def test_a_failure_the_end_line_alone_names_keeps_it_FAIL(self):
        self.assertEqual(self.judge("lm", self.LM, 1)["verdict"], "KNOWN")
        r = self.judge("lm", self.LM + "FAILED: other: bad\n", 1)
        self.assertEqual((r["verdict"], r["rc"]), ("FAIL", 1))
        r = self.judge("lm", self.LM.replace("FAILED: lm", "FAILED: other: bad, lm"), 1)
        self.assertEqual(r["verdict"], "FAIL")

    def test_a_known_check_failing_with_another_detail_is_not_known(self):
        r = self.judge("lm", self.LM.replace("quiets 1, wakes 1", "quiets 5, wakes 3"), 1)
        self.assertEqual(r["verdict"], "FAIL")
        r = self.judge("rled", self.RLED.replace("[['oled']]", "[['oled'], ['x']]"), 1, known=[
            dict(e, detail="[['oled']]") for e in self.known if e["suite"] == "rled"])
        self.assertEqual(r["verdict"], "FAIL")

    def test_a_longer_check_name_is_another_check(self):
        r = self.judge("rled", self.RLED.replace("PLAY: CLASH   [", "PLAY: CLASH and the host died   ["), 1)
        self.assertEqual((r["verdict"], len(r["known"])), ("FAIL", 1))

    def test_a_known_check_in_another_suite_is_not_known(self):
        self.assertEqual(self.judge("sq", self.RLED, 1)["verdict"], "FAIL")

    def test_a_crash_or_a_failure_without_a_line_is_not_hidden(self):
        r = self.judge("rled", self.RLED + "Traceback (most recent call last):\n  File x\nKeyError: 1\n", 1)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(self.judge("rled", "== a\nPASS a\n", 1)["verdict"], "FAIL")   # exit 1, no FAIL line at all

    def test_a_listed_check_that_passes_is_reported(self):
        log = ("  FAIL  stockupkeys gridtrig: UP held + RECORD: CLASH   [['oled']]\n"
               "  PASS  stockupkeys gridtrig: UP held + PLAY: FREE\n"
               "1 FAILED: ['stockupkeys gridtrig: UP held + RECORD: CLASH']\n" + summary_line(0))
        r = self.judge("rled", log, 1)
        self.assertEqual(r["verdict"], "KNOWN")
        self.assertEqual(len(r["stale"]), 1)
        self.assertIn("UNEXPECTED PASS: 'stockupkeys gridtrig: UP held + PLAY:'", r["stale"][0])
        ok = self.judge("rled", "  PASS  stockupkeys gridtrig: UP held + PLAY: FREE\nALL PASS\n" + summary_line(0), 0)
        self.assertEqual((ok["verdict"], len(ok["stale"])), ("ok", 1))   # (a passing suite says so too)

    def test_a_flaky_check_passing_is_not_reported(self):
        r = self.judge("sv", "PASS: leave: SRC again: 29 0 1 and the host's frame\nALL PASS\n", 0)
        self.assertEqual((r["verdict"], r["stale"]), ("ok", []))
        r = self.judge("sv", "FAIL: leave: SRC again: 29 0 1 and the host's frame - x\n"
                       "FAILED: [\"leave: SRC again: 29 0 1 and the host's frame\"]\n", 1)
        self.assertEqual(r["verdict"], "KNOWN")

    def test_end_lines_are_no_check_failures(self):
        self.assertEqual(S.CHECK_FAIL.match("FAILED: x"), None)
        self.assertEqual(S.CHECK_FAIL.match("3 FAIL: a, b"), None)
        self.assertTrue(S.CHECK_FAIL.match("FAIL: x") and S.CHECK_FAIL.match("  FAIL  x"))

    def test_the_summary_line_and_json_through_main(self):
        with tempfile.TemporaryDirectory() as out:
            m = MainTest()
            m.addCleanup = self.addCleanup
            rc, text, _ = m.main(["t1", "rled", "--tests", "stockupkeys", "--out", out], self.RLED, rc=1)
            self.assertEqual(rc, 0)
            self.assertRegex(text, r"(?m)^rled  KNOWN rc=0 ")
            self.assertEqual(len(re.findall(r"\[KNOWN since 2026-11-13: ", text)), 2)
            js = json.load(open(os.path.join(out, "summary.json")))
            self.assertEqual((js["suites"]["rled"]["verdict"], len(js["suites"]["rled"]["known"])), ("KNOWN", 2))


class ShardTablesTest(unittest.TestCase):
    """SPLITS / RLED_SHARDS against the suite scripts: the shards of a suite run exactly the tests its `all` runs"""

    def test_the_picker_names_only_registered_suites(self):
        """every suite script in tools/emu/, as the one changed file: whatever the picker names is in SUITES (imp and upg
        are run by hand: the M4 refused a plan that named them)"""
        scripts = sorted(f"tools/emu/{p.name}" for p in (ROOT / "tools" / "emu").glob("*_emu.py"))
        self.assertIn("tools/emu/imp_emu.py", scripts)
        why, notes = S.pick(scripts + ["tools/emu/new_emu.py"])
        self.assertLessEqual(set(why), set(S.SUITES))
        self.assertTrue({"imp", "upg", "new"}.isdisjoint(why))
        self.assertTrue(any("tools/emu/new_emu.py: not in SUITES" in n for n in notes), notes)

    def test_the_dev_tools_pick_no_suite(self):
        why, notes = S.pick(["tools/fixloop.py", "tools/fixloop.sh", "tools/test_fixloop.py", "tools/test_snapclean.py"])
        self.assertEqual((why, notes), ({}, []))

    def test_snapclean_and_the_known_file_pick_the_suites_they_touch(self):
        self.assertEqual(set(S.pick(["tools/emu/snapclean.py"])[0]), set(S.SUITES))
        # obclient.py: every suite that imports it, directly or through sv_emu's host
        self.assertTrue({"fxin", "sv", "bk", "lpg"} <= set(S.pick(["tools/emu/obclient.py"])[0]))
        self.assertEqual(set(S.pick(["tools/emu/known_failures.json"])[0]), {"rled", "lm", "sv"})
        self.assertLessEqual({e["suite"] for e in S.known_failures()}, set(S.PATH_SUITES["tools/emu/known_failures.json"]))

    def test_the_tables_match_the_scripts(self):
        self.assertEqual(S.table_problems(), [])

    def test_the_shards_run_what_the_unsharded_suite_runs(self):
        for suite in S.SPLITS:
            shards = S.shards(suite, "/nonexistent", True, [])
            self.assertGreater(len(shards), 1, suite)
            ran = [t for _, tests, env, _ in shards if not env for t in tests]
            env_ran = {t for _, tests, env, _ in shards if env for t in tests}
            self.assertEqual(sorted(ran + sorted(env_ran)), sorted(S.script_names(suite, "TESTS")), suite)
            self.assertEqual(len(ran), len(set(ran)), suite)

    def test_the_local_share_suites_are_sharded(self):
        self.assertGreaterEqual(len(S.SPLITS["skips"]), 4)
        self.assertGreaterEqual(len(S.SPLITS["icl"]), 3)
        self.assertIn("srcside", [t for e in S.SPLITS["bk"] for t in e[0]])
        self.assertIn("edclr", [t for e in S.SPLITS["ms"] for t in e[0]])

    def with_splits(self, suite, ents):
        old = S.SPLITS[suite]
        S.SPLITS[suite] = ents
        self.addCleanup(S.SPLITS.__setitem__, suite, old)
        return S.table_problems()

    def test_a_test_in_no_shard_is_a_problem(self):
        bad = self.with_splits("bk", [(ts, est) for ts, est in S.SPLITS["bk"][:2]])
        self.assertEqual(len(bad), 1)
        self.assertIn("a test in no shard: srcside", bad[0])

    def test_an_unknown_test_in_a_shard_is_a_problem(self):
        bad = self.with_splits("pj", [(S.SPLITS["pj"][0][0] + ["nosuch"], 1), S.SPLITS["pj"][1]])
        self.assertEqual(len(bad), 1)
        self.assertIn("not in TESTS: nosuch", bad[0])

    def test_a_test_in_two_shards_is_a_problem(self):
        bad = self.with_splits("pj", [S.SPLITS["pj"][0], (S.SPLITS["pj"][1][0] + ["hello"], 1)])
        self.assertEqual(len(bad), 1)
        self.assertIn("a test in two shards: hello", bad[0])

    def test_a_missing_page_context_is_a_problem(self):
        ents = [e for e in S.SPLITS["ms"] if not (len(e) > 2 and e[2].get("PAGECTX", "").startswith("chro"))]
        bad = self.with_splits("ms", ents)
        self.assertTrue(any("PAGECTX" in x for x in bad), bad)

    def test_main_stops_at_startup_on_a_wrong_table(self):
        old = S.SPLITS["bk"]
        S.SPLITS["bk"] = old[:2]
        saved = sys.argv
        sys.argv = ["suites.py", "t1", "sq", "--plan"]   # (a suite the broken table is not about: still stops)
        try:
            with self.assertRaises(SystemExit) as c:
                S.main()
        finally:
            S.SPLITS["bk"] = old
            sys.argv = saved
        self.assertIn("a test in no shard: srcside", str(c.exception))



if __name__ == "__main__":
    unittest.main()
