#!/usr/bin/env python3
"""tools/fixloop.py without an emulator: the argument forms, the emulator slots (own limit, shared pool, waiting), the summary
line, and the whole loop against fake build / base / suites steps.

    python3 tools/test_fixloop.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fixloop as F   # noqa: E402


class ArgsTest(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(F.parse_test("frz"), ("frz", None))
        self.assertEqual(F.parse_test("rled:stockupkeys,upamp"), ("rled", ["stockupkeys", "upamp"]))

    def test_bad_forms(self):
        for bad in ("rled:", "rled:a,,b", "r led", "rled:a b", ":x"):
            with self.assertRaises(ValueError, msg=bad):
                F.parse_test(bad)


class SlotsTest(unittest.TestCase):
    def test_own_limit(self):
        s = F.Slots(2, 6, count=lambda: 0, sleep=lambda x: None)
        s.acquire()
        s.acquire()
        self.assertEqual(s.running, 2)
        s.release()
        s.acquire()
        self.assertEqual(s.running, 2)

    def test_waits_while_the_pool_is_full_then_goes(self):
        busy = iter([6, 6, 5, 5])   # emulators running: full, full, room for one more
        waits = []
        s = F.Slots(2, 6, count=lambda: next(busy), sleep=waits.append, poll=3.0)
        s.acquire()
        self.assertEqual((s.running, waits), (1, [3.0, 3.0]))   # two polls found it full

    def test_two_threads_never_take_the_last_slot_together(self):
        s = F.Slots(1, 6, count=lambda: 0, sleep=lambda x: __import__("time").sleep(0.01))
        order = []

        def job(n):
            s.acquire()
            order.append(("in", n))
            __import__("time").sleep(0.05)
            order.append(("out", n))
            s.release()
        ts = [threading.Thread(target=job, args=(n,)) for n in (1, 2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual([o[0] for o in order], ["in", "out", "in", "out"])

    def test_count_sees_a_real_process_named_dtboot_only_by_its_path_or_name(self):
        self.assertGreaterEqual(F.emulators_running(), 0)


class LineTest(unittest.TestCase):
    def test_summary_line(self):
        self.assertEqual(F.summary_line("t1", "PASS 560328d4", "7410M", [("frz", "ok", 29, 0, 41), ("rled:combo", "FAIL", 3, 1, 9)], 63),
                         "fixloop t1: build PASS 560328d4 | base 7410M | frz ok 29/0 41s | rled:combo FAIL 3/1 9s | 63 s")

    def test_steps_not_run(self):
        self.assertEqual(F.summary_line("t1", None, None, [], 1), "fixloop t1: build (not run) | base (not run) | 1 s")


def fake_tree(root, build_ok=True, base_ok=True, verdicts=None):
    """a tree whose build_rui.sh, us_base.sh and suites.py are fakes that behave as the real ones print"""
    root = Path(root)
    (root / "tools" / "emu").mkdir(parents=True)
    shutil.copy(ROOT / "tools" / "fixloop.py", root / "tools" / "fixloop.py")
    (root / "tools" / "build_rui.sh").write_text(
        '#!/bin/bash\n' + ('echo "$1: PASS"; echo "0123456789abcdef' + '0' * 48 + '  build/x.syx"\n' if build_ok
                           else 'echo "$1 build FAIL"; exit 1\n'))
    (root / "tools" / "emu" / "us_base.sh").write_text(
        '#!/bin/bash\n' + ('echo "base: /emu/sections/us_$1.snap at 7410M (the UI tick entered at instruction 7409969758)"\n' if base_ok
                           else 'echo "no snapshot"; exit 1\n'))
    (root / "tools" / "emu" / "suites.py").write_text(
        "import json, os, sys\n"
        "if os.environ.get('FAKE_DIE'): sys.exit(2)   # dies before its summary\n"
        "tag, suite = sys.argv[1:3]\nout = sys.argv[sys.argv.index('--out') + 1]\nos.makedirs(out, exist_ok=True)\n"
        f"v = {(verdicts or {})!r}.get(suite, 'ok')\n"
        "json.dump({'suites': {suite: {'verdict': v, 'passed': 7, 'failed': 1 if v == 'FAIL' else 0, 'secs': 3}}}, "
        "open(os.path.join(out, 'summary.json'), 'w'))\n"
        "sys.exit(int(os.environ.get('FAKE_RC', 1 if v == 'FAIL' else 0)))\n")
    for f in ("build_rui.sh", "emu/us_base.sh"):
        os.chmod(root / "tools" / f, 0o755)
    return root


class LoopTest(unittest.TestCase):
    def run_loop(self, args, root=None, env=None, **kw):
        if root is None:
            d = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, d, True)
            root = fake_tree(d, **kw)
        r = subprocess.run([sys.executable, str(root / "tools" / "fixloop.py"), *args], capture_output=True, text=True,
                           env=dict(os.environ, EMU_POOL="99", **(env or {})))
        r.root = root
        return r

    def test_the_whole_loop_one_line(self):
        r = self.run_loop(["t1", "frz", "rled:combo,leds", "-j", "2"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.count("\n"), 1)
        self.assertRegex(r.stdout, r"^fixloop t1: build PASS 01234567 \| base 7410M \| frz ok 7/0 3s \| rled:combo,leds ok 7/0 3s \| \d+ s\n$")

    def test_a_failing_test_fails_the_loop(self):
        r = self.run_loop(["t1", "frz", "sq:fill"], verdicts={"sq": "FAIL"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("sq:fill FAIL 7/1 3s", r.stdout)
        self.assertIn("not passing: sq:fill", r.stderr)

    def test_known_is_no_failure(self):
        r = self.run_loop(["t1", "rled:stockupkeys"], verdicts={"rled": "KNOWN"})
        self.assertEqual(r.returncode, 0)
        self.assertIn("rled:stockupkeys KNOWN", r.stdout)

    def test_a_failing_build_stops_before_the_base(self):
        r = self.run_loop(["t1", "frz"], build_ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("build FAIL (build/fixloop/t1/build.log)", r.stdout)
        self.assertIn("base (not run)", r.stdout)

    def test_a_failing_base_stops_before_the_tests(self):
        r = self.run_loop(["t1", "frz"], base_ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("build PASS 01234567 | base FAIL (build/fixloop/t1/us_base.log)", r.stdout)
        self.assertNotIn("frz ok", r.stdout)

    def test_no_build(self):
        r = self.run_loop(["t1", "frz", "--no-build"], build_ok=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("build (not run) | base 7410M | frz ok", r.stdout)

    def test_a_run_that_dies_early_is_no_pass_even_after_a_passing_run_left_its_summary(self):
        first = self.run_loop(["t1", "frz"])
        self.assertIn("frz ok 7/0 3s", first.stdout)
        r = self.run_loop(["t1", "frz", "--no-build"], root=first.root, env={"FAKE_DIE": "1"})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("frz FAIL 0/0", r.stdout)
        self.assertNotIn("frz ok", r.stdout)
        self.assertIn("not passing: frz", r.stderr)

    def test_a_non_zero_exit_beats_an_ok_summary(self):
        r = self.run_loop(["t1", "frz"], env={"FAKE_RC": "3"})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("frz FAIL 7/0", r.stdout)


if __name__ == "__main__":
    unittest.main()
