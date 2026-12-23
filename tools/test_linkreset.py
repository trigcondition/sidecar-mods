#!/usr/bin/env python3
"""tools/emu/linkreset.py without an emulator: variant()'s option forms (which clocks move, which stay), drops() and
signs(), guard()'s decisions on fake runs (stands, relabelled, stood, the LIMIT gate), the option table against
dtboot's (the src/bin/dtboot.rs of RYTM_EMU as suites.py resolves it; skipped without it; options listed here that an
older checkout lacks are named in the skip reason, an option it has and no table lists fails) and PORT_TICKS against
rui_emu.py's SPL and rui.c's layout as m68k-elf-gcc lays it out (skipped without the compiler or elekloader's SDK).
suites.py runs it before its jobs with the suites' environment and prints each skip reason.

    python3 tools/test_linkreset.py
"""
import ast
import atexit
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "emu"))
import linkreset as L   # noqa: E402
import suites           # noqa: E402  (emu_path: RYTM_EMU as the suites resolve it)

atexit.unregister(L.summary)   # (no summary line at the tests' end)

DT = ["./target/release/dtboot", "fw/x.syx"]
DROP = f"{L.STALL_DROP:08x}"


class VariantTest(unittest.TestCase):
    def test_at_clocks_move(self):
        cmd = DT + ["--press", "YES@7500M", "--turn", "LEVEL:1@7500Mx3/4M", "--usb-midi", "f07df7@7.5G",
                    "--usb-midi-file", "a.syx@7500000000x2/20M", "--press", "FUNC@7440M:60M"]
        v = L.variant(cmd, shift_m=5)
        self.assertEqual(v, DT + ["--press", "YES@7505000000", "--turn", "LEVEL:1@7505000000x3/4M",
                                  "--usb-midi", "f07df7@7505000000", "--usb-midi-file", "a.syx@7505000000x2/20M",
                                  "--press", "FUNC@7445000000:60M"])

    def test_span_clocks_move(self):
        v = L.variant(DT + ["--usb-host-gone", "7500M:7600M", "--power-off", "8G"], shift_m=5)
        self.assertEqual(v, DT + ["--usb-host-gone", "7505000000:7605000000", "--power-off", "8005000000"])

    def test_upgrade_press_is_a_delay(self):
        cmd = DT + ["--usb-upgrade", "u.bin@7500M", "--usb-upgrade-press", "YES@1G"]
        self.assertEqual(L.variant(cmd, shift_m=5), DT + ["--usb-upgrade", "u.bin@7505000000",
                                                          "--usb-upgrade-press", "YES@1G"])
        self.assertEqual(L.variant(cmd, events=False), DT)   # (dropped with the upgrade it waits for)

    def test_values_without_clock_stay(self):
        cmd = DT + ["--load", "a.snap", "--card", "c.img", "--count", "400025dc", "--poke", "40000080=00000000",
                    "--watch", "80002b00:40", "--watch-read", "40000080", "78", "--ob-link", "127.0.0.1:1",
                    "--usb-host", "--usb-midi-real", "--reboot"]
        self.assertEqual(L.variant(cmd, shift_m=5), cmd)

    def test_length_load_save(self):
        cmd = DT + ["--load", "a.snap", "--instr", "1100M", "--every", "1100M", "--save", "end.snap", "--press", "NO@10M"]
        self.assertEqual(L.variant(cmd, load="cut.snap", length_m=150, save="p.snap", events=False),
                         DT + ["--load", "cut.snap", "--instr", "150M", "--every", "150M", "--save", "p.snap"])
        self.assertEqual(L.variant(DT + ["--instr", "5M"], save="p.snap"), DT + ["--instr", "5M", "--save", "p.snap"])

    def test_only_the_clocks_after_a_point_move(self):
        """the end of a --usb-host-gone window and what follows it: the window's start and earlier events stay, the run is as
        much longer as the move, --every is not touched"""
        cmd = DT + ["--instr", "1100M", "--every", "5M", "--press", "YES@7450M", "--usb-host-gone", "7700M:8300M",
                    "--turn", "LEVEL:1@8330Mx3/4M", "--usb-midi-file", "a.syx@8420000000", "--usb-host-gone", "8500M:8600M"]
        v = L.variant(cmd, shift_m=5, after=8_300_000_000, grow_m=5)
        self.assertEqual(v, DT + ["--instr", "1105000000", "--every", "5M", "--press", "YES@7450M",
                                  "--usb-host-gone", "7700M:8305000000", "--turn", "LEVEL:1@8335000000x3/4M",
                                  "--usb-midi-file", "a.syx@8425000000", "--usb-host-gone", "8505000000:8605000000"])

    def test_a_window_that_begins_in_the_probe_is_left_out(self):
        cmd = DT + ["--press", "YES@7450M", "--usb-host-gone", "7500M:7600M", "--usb-host-gone", "7700M:8300M"]
        self.assertEqual(L.variant(cmd, calm_to=7_550_000_000), DT + ["--press", "YES@7450M", "--usb-host-gone", "7700M:8300M"])
        self.assertEqual(L.variant(cmd), cmd)

    def test_an_unknown_option_fails_loudly(self):
        for cmd in (DT + ["--frobnicate", "7500M"], DT + ["--press", "YES@1M", "--new-clock@1M"]):
            with self.assertRaises(ValueError):
                L.variant(cmd, shift_m=5)
            with self.assertRaises(ValueError):
                L.check_opts(cmd)

    def test_the_table_is_dtboots(self):
        """against the dtboot the suites run (RYTM_EMU as suites.py resolves it): every option it has in exactly one
        table with its value count; options listed here that this checkout lacks (an older emulator) are reported in
        the skip reason, not failed"""
        src = emu_dir() / "src" / "bin" / "dtboot.rs"
        if not src.exists():
            self.skipTest(f"no {src} (RYTM_EMU)")
        arms, problems, lacking = table_check(src.read_text())
        self.assertEqual(problems, [])
        if lacking:
            self.skipTest(f"{src} lacks {len(lacking)} option(s) linkreset.py lists, not checked: {' '.join(lacking)}")


def emu_dir():
    """the emulator checkout as suites.py resolves RYTM_EMU (its emu_path: default ../rytm-emu, from the tree's root,
    ~ expanded; tools/test_suites.py checks it finds the files from another cwd)"""
    return Path(suites.emu_path(os.environ))


def table_check(text):
    """dtboot.rs's option arms against linkreset.py's tables -> (arms {option: values taken}, problems, lacking).
    problems: an option dtboot has that no table lists, or with another value count, or arms the pattern no longer reads
    (fewer than half the options listed); lacking: options listed that this dtboot does not have"""
    arms = {}
    for m in re.finditer(r'^\s*((?:"--[a-z0-9-]+"(?: \| )?)+) =>(.*?)(?=^\s*(?:"--|"-h"|_ =>))', text, re.M | re.S):
        for o in re.findall(r'"(--[a-z0-9-]+)"', m.group(1)):
            arms[o] = m.group(2).count("it.next()")
    arms.pop("--help", None)
    known = L.VALUE_OPTS | L.PAIR_OPTS | L.FLAG_OPTS
    problems = [] if len(arms) > len(known) // 2 else [f"only {len(arms)} option arms read of {len(known)} listed"]
    for o, n in sorted(arms.items()):
        want = 2 if o in L.PAIR_OPTS else 1 if o in L.VALUE_OPTS else 0 if o in L.FLAG_OPTS else None
        if want is None:
            problems.append(f"dtboot's {o} is in no table of linkreset.py")
        elif n != want:
            problems.append(f"{o}: dtboot takes {n} value(s), linkreset.py {want}")
    return arms, problems, sorted(known - set(arms))


def fake_dtboot(opts):
    """a dtboot.rs match over opts {option: values taken}, in its shape"""
    arms = "".join(f'        "{o}" => {{ ' + "let _ = it.next(); " * n + "}\n" for o, n in opts.items())
    return f"    match a.as_str() {{\n{arms}        \"-h\" | \"--help\" => usage(),\n        _ => bad(),\n    }}\n"


class TableCheckTest(unittest.TestCase):
    """table_check() on dtboot.rs texts made from linkreset.py's own tables"""

    def setUp(self):
        self.opts = {o: 2 if o in L.PAIR_OPTS else 1 if o in L.VALUE_OPTS else 0
                     for o in sorted(L.VALUE_OPTS | L.PAIR_OPTS | L.FLAG_OPTS)}

    def test_the_same_tables(self):
        arms, problems, lacking = table_check(fake_dtboot(self.opts))
        self.assertEqual((len(arms), problems, lacking), (len(self.opts), [], []))

    def test_an_older_emulator_lacks_options(self):
        old = ["--flash", "--qperf", "--qperf-sweep", "--reboot", "--test-mode", "--usb-serial", "--usb-upgrade",
               "--usb-upgrade-press"]
        arms, problems, lacking = table_check(fake_dtboot({o: n for o, n in self.opts.items() if o not in old}))
        self.assertEqual((problems, lacking), ([], sorted(old)))

    def test_an_option_dtboot_has_and_no_table_lists_fails(self):
        _, problems, _ = table_check(fake_dtboot(dict(self.opts, **{"--new-clock": 1})))
        self.assertEqual(problems, ["dtboot's --new-clock is in no table of linkreset.py"])

    def test_another_value_count_fails(self):
        _, problems, _ = table_check(fake_dtboot(dict(self.opts, **{"--watch-read": 1})))
        self.assertEqual(problems, ["--watch-read: dtboot takes 1 value(s), linkreset.py 2"])

    def test_a_pattern_that_reads_too_few_arms_fails(self):
        _, problems, _ = table_check(fake_dtboot({"--press": 1, "--instr": 1}))
        self.assertEqual(len(problems), 1)
        self.assertIn("only 2 option arms", problems[0])



class RunEnvTest(unittest.TestCase):
    """the env of one dtboot run: a snapshot saved for the guard itself (probe, cut) is saved without the cache model"""
    ENV = {"PATH": "/bin", "DTEMU_CACHE": "1", "DTEMU_CACHE_KB": "32", "DTEMU_CACHE_LOCKDUMP": "d.txt", "DTEMU_STRICT": "1"}

    def test_a_save_for_the_cut_drops_the_cache_model(self):
        for snap in ("cut.snap", "p.snap"):
            env = L.run_env(DT + ["--load", "a.snap", "--instr", "5M", "--save", snap], self.ENV, "end.snap")
            self.assertEqual(env, {"PATH": "/bin", "DTEMU_STRICT": "1"})

    def test_the_runs_own_save_keeps_it(self):
        cmd = DT + ["--load", "a.snap", "--instr", "1100M", "--save", "end.snap"]
        self.assertEqual(L.run_env(cmd, self.ENV, "end.snap"), self.ENV)

    def test_a_run_that_saves_nothing_keeps_it(self):
        self.assertEqual(L.run_env(DT + ["--load", "a.snap", "--instr", "1100M"], self.ENV, None), self.ENV)
        self.assertEqual(L.run_env(DT + ["--load", "a.snap", "--instr", "1100M"], self.ENV, "end.snap"), self.ENV)

    def test_the_emulator_run_goes_through_it(self):
        src = (ROOT / "tools" / "emu" / "us_emu.py").read_text()
        self.assertIn("env=linkreset.run_env(c, e, out_snap)", src)

    def test_the_env_is_not_changed_in_place(self):
        env = dict(self.ENV)
        L.run_env(DT + ["--save", "cut.snap"], env, "end.snap")
        self.assertEqual(env, self.ENV)


class SignsTest(unittest.TestCase):
    def test_drops_in_a_run_with_status_lines_are_the_last_count(self):
        """--every prints the running count in each status line: the run's drops are the last, not the first"""
        out = f"  7405M pc=1 {DROP}:0\n  7410M pc=2 {DROP}:0\n  7425M pc=3 {DROP}:3\n"
        self.assertEqual(L.drops(out), 3)

    def test_drops(self):
        self.assertEqual(L.drops(f"  7420M pc=1 irq[] {DROP}:3 400025e0:9\n"), 3)
        self.assertEqual(L.drops("no counter line"), 0)
        self.assertEqual(L.drops(f"1{DROP}:5"), 0)

    def test_signs(self):
        two = L.HELLO + b"\x01\xf7" + L.HELLO + b"\x02\xf7"
        self.assertEqual(L.signs(f"{DROP}:1", two, True), (1, 2))
        self.assertEqual(L.signs("", two, False), (0, 1))   # (a snapshot without the link: its first hello is owed)
        self.assertEqual(L.signs("", L.HELLO, False), (0, 0))


class GuardTest(unittest.TestCase):
    """guard() on fake runs: each run is recorded; its output comes from the scenario (the run itself, the probe from
    the snapshot, the probe from the cut, the cut's making); every --save gets an empty file (a cut must exist)"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.saved = (L.link_up, L.peek32, L.LIMIT, dict(L.STATS), dict(L.PRODUCER), os.environ.get("LINK_GUARD"))
        L.STATS.update(runs=0, relabelled=[], stood=[])
        L.PRODUCER.clear()
        L.link_up = lambda emu, fw, snap: True
        L.peek32 = lambda emu, fw, snap, a: 5
        os.environ.pop("LINK_GUARD", None)
        self.runs, self.checks = [], []
        self.snap = os.path.join(self.tmp, "a.snap")
        self.producer()

    def tearDown(self):
        L.link_up, L.peek32, L.LIMIT, stats, prod, lg = self.saved
        L.STATS.clear()
        L.STATS.update(stats)
        L.PRODUCER.clear()
        L.PRODUCER.update(prod)
        if lg is not None:
            os.environ["LINK_GUARD"] = lg

    def producer(self):
        """a run of this process saved a.snap (a cut replays it)"""
        L.PRODUCER[L._key(self.tmp, self.snap)] = (DT + ["--instr", "1400M", "--save", self.snap], self.fake)

    def scenario(self, run=1, probe=0, cut_probe=0):
        self.out = dict(run=run, probe=probe, cut_probe=cut_probe)

    def fake(self, cmd):
        self.runs.append(cmd)
        if "--save" in cmd:
            open(cmd[cmd.index("--save") + 1], "w").close()
        load = cmd[cmd.index("--load") + 1] if "--load" in cmd else ""
        probe = cmd[cmd.index("--instr") + 1] == f"{L.PROBE_M}M" if "--instr" in cmd else False
        n = (self.out["cut_probe"] if load.endswith("cut.snap") else self.out["probe"]) if probe else \
            self.out["run"] if load == self.snap else 0
        return f"{DROP}:{n}" if n else "", b""

    def guard(self, name="t"):
        cmd = DT + ["--load", self.snap, "--instr", "1100M", "--press", "YES@7500M"] + L.count_args()
        return L.guard(name, cmd, self.fake, self.tmp, st=0x1000, check=lambda *a: self.checks.append(a))

    def test_no_load_runs_once(self):
        self.scenario()
        self.assertEqual(L.guard("t", DT + ["--instr", "5M"], self.fake, self.tmp), ("", 0))
        self.assertEqual((len(self.runs), L.STATS["runs"]), (1, 0))

    def test_no_sign_runs_once(self):
        self.scenario(run=0)
        self.assertEqual(self.guard(), ("", 0))
        self.assertEqual((len(self.runs), L.STATS["runs"]), (1, 1))

    def test_a_sign_without_a_reset_at_the_restore_stands(self):
        self.scenario(run=2, probe=0)
        out, moved = self.guard()
        self.assertEqual(moved, 0)
        self.assertEqual(len(self.runs), 3)   # the run, its probe, the run again
        self.assertEqual((L.STATS["relabelled"], L.STATS["stood"]), ([], []))

    def test_a_reset_at_the_restore_is_rerun_from_the_cut(self):
        self.scenario(run=1, probe=1, cut_probe=0)
        out, moved = self.guard("fw_write")
        self.assertEqual(moved, L.CUT_M)
        last = self.runs[-1]
        self.assertTrue(last[last.index("--load") + 1].endswith("cut.snap"))
        self.assertIn("YES@7505000000", last)
        self.assertEqual(self.runs[2][self.runs[2].index("--instr") + 1], f"{1400 + L.CUT_M}M")   # the cut: replayed
        self.assertEqual((L.STATS["relabelled"], L.STATS["stood"], self.checks), (["fw_write"], [], []))

    def test_the_port_seen_down_is_a_reset_too(self):
        self.scenario(run=1, probe=0, cut_probe=0)
        probes = []   # port_ticks 9 in the snapshots; at the first probe's end 2 (a tick saw the port down), then 10

        def peek(emu, fw, snap, a):
            if not snap.endswith("probe.snap"):
                return 9
            probes.append(snap)
            return 2 if len(probes) == 1 else 10
        L.peek32 = peek
        self.assertEqual(self.guard()[1], L.CUT_M)
        self.assertEqual(len(probes), 2)

    def test_a_reset_at_the_cut_too_stands(self):
        self.scenario(run=1, probe=1, cut_probe=2)
        self.assertEqual(self.guard("quiet")[1], 0)
        self.assertEqual((L.STATS["relabelled"], L.STATS["stood"]), ([], ["quiet"]))

    def test_link_guard_0_labels_only(self):
        self.scenario(run=1, probe=1)
        os.environ["LINK_GUARD"] = "0"
        self.assertEqual(self.guard()[1], 0)
        self.assertFalse(any("cut.snap" in " ".join(c) for c in self.runs))
        self.assertEqual(L.STATS["stood"], ["t"])

    def test_no_cut_without_the_producer(self):
        self.scenario(run=1, probe=1)
        L.PRODUCER.clear()
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual(L.STATS["stood"], ["t"])

    def test_the_limit(self):
        L.LIMIT = 2
        self.scenario(run=1, probe=1, cut_probe=0)
        moved = []
        for n in ("a", "b", "c"):
            self.producer()
            moved.append(self.guard(n)[1])
        self.assertEqual(moved, [L.CUT_M, L.CUT_M, 0])
        self.assertEqual((L.STATS["relabelled"], L.STATS["stood"]), (["a", "b"], ["c"]))
        self.assertEqual(len(self.checks), 1)
        self.assertFalse(self.checks[0][1])
        self.assertEqual(self.checks[0][2], "a, b, c")


class GoneEndTest(unittest.TestCase):
    """guard() with the snapshot's clock: the end of a --usb-host-gone window is guarded like a restore. A fake run
    drops the port (3 stall drops) STALL M after the window's end when the run reaches it and the window ends at its
    original place (or, with cut_stall, at the moved place too)"""
    CLOCK, END, STALL = 7400, 8300, 120

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.saved = (L.link_up, L.peek32, L.LIMIT, dict(L.STATS), dict(L.PRODUCER), os.environ.get("LINK_GUARD"))
        L.STATS.update(runs=0, relabelled=[], stood=[])
        L.PRODUCER.clear()
        L.link_up = lambda emu, fw, snap: True
        L.peek32 = lambda emu, fw, snap, a: 5
        os.environ.pop("LINK_GUARD", None)
        self.runs, self.checks = [], []
        self.stall_at, self.cut_stall = self.END + self.STALL, False
        self.snap = os.path.join(self.tmp, "a.snap")

    def tearDown(self):
        L.link_up, L.peek32, L.LIMIT, stats, prod, lg = self.saved
        L.STATS.clear()
        L.STATS.update(stats)
        L.PRODUCER.clear()
        L.PRODUCER.update(prod)
        if lg is not None:
            os.environ["LINK_GUARD"] = lg

    def fake(self, cmd):
        self.runs.append(cmd)
        reach = self.CLOCK + L._num(cmd[cmd.index("--instr") + 1]) / 1e6
        if "--usb-host-gone" not in cmd:   # (a restore's probe without the window: nothing drops the port there)
            return f"  {int(reach)}M {DROP}:0\n", b""
        end = L._num(cmd[cmd.index("--usb-host-gone") + 1].split(":")[1]) / 1e6
        at = self.stall_at + (end - self.END)   # (the stall follows the window's end)
        hit = (end == self.END or self.cut_stall) and reach >= at
        return (f"  {int(reach)}M pc=1 {DROP}:0\n  {int(reach)}M pc=2 {DROP}:3\n" if hit else f"  {int(reach)}M {DROP}:0\n"), b""

    def cmd(self):
        return DT + ["--load", self.snap, "--instr", "1100M", "--every", "5M", "--press", "YES@7450M",
                     "--usb-host-gone", f"7700M:{self.END}M", "--turn", "LEVEL:1@8330Mx3/4M"] + L.count_args()

    def guard(self, clock=CLOCK, name="gone"):
        return L.guard(name, self.cmd(), self.fake, self.tmp, st=0x1000, check=lambda *a: self.checks.append(a), clock=clock)

    def test_a_stall_after_the_windows_end_is_rerun_with_the_end_and_what_follows_later(self):
        out, moved = self.guard()
        self.assertEqual(moved, L.CUT_M)
        last = self.runs[-1]
        self.assertEqual(last[last.index("--usb-host-gone") + 1], f"7700M:{self.END * 1_000_000 + 5_000_000}")
        self.assertIn(f"LEVEL:1@{8330 * 1_000_000 + 5_000_000}x3/4M", last)
        self.assertIn("YES@7450M", last)
        self.assertEqual(last[last.index("--instr") + 1], str(1100 * 1_000_000 + 5_000_000))
        self.assertEqual(last[last.index("--every") + 1], "5M")   # (the status lines as the test asked)
        self.assertEqual(last[last.index("--load") + 1], self.snap)
        self.assertEqual((L.STATS["relabelled"][0].startswith("gone (end of the window"), L.STATS["stood"], self.checks),
                         (True, [], []))
        self.assertNotIn(DROP + ":3", out.splitlines()[-1])   # (the run that stands is the moved one: no stall)

    def test_the_runs_two_moves_are_told_apart(self):
        # a window-end relabel moves what follows the end, not every event: LAST keeps cut and gone apart (aligned())
        self.assertEqual(self.guard()[1], L.CUT_M)
        self.assertEqual(L.LAST, dict(cut=0, gone=L.CUT_M))
        self.stall_at = 1e9
        self.guard()
        self.assertEqual(L.LAST, dict(cut=0, gone=0))

    def test_a_forced_window_end_moves_with_no_stall(self):
        # the run a relabelled one is compared with goes the same way (us_emu.aligned), whether or not it stalls
        self.stall_at = 1e9
        out, moved = L.guard("gone", self.cmd(), self.fake, self.tmp, st=0x1000, check=None, clock=self.CLOCK, at_gone=True)
        self.assertEqual((moved, L.LAST), (L.CUT_M, dict(cut=0, gone=L.CUT_M)))
        last = self.runs[-1]
        self.assertEqual(last[last.index("--usb-host-gone") + 1], f"7700M:{self.END * 1_000_000 + 5_000_000}")
        self.assertIn(f"LEVEL:1@{8330 * 1_000_000 + 5_000_000}x3/4M", last)
        self.assertEqual(L.STATS["relabelled"], [])   # (not a relabel: the limit is for what the build does itself)

    def test_no_stall_runs_once(self):
        self.stall_at = 1e9
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual(len(self.runs), 1)

    def test_a_stall_far_after_the_end_is_not_the_returns(self):
        self.stall_at = self.END + L.PROBE_M + 100
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual((L.STATS["relabelled"], L.STATS["stood"]), ([], []))
        self.assertEqual(self.runs[-1], self.cmd())   # (the run goes once more: the probes overwrote its files)

    def test_a_stall_before_the_end_is_not_the_returns(self):
        self.stall_at = self.END - 50
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual(L.STATS["relabelled"], [])

    def test_a_stall_after_the_moved_end_too_stands(self):
        self.cut_stall = True
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual(L.STATS["relabelled"], [])
        self.assertEqual(len(L.STATS["stood"]), 1)
        self.assertEqual(self.runs[-1], self.cmd())

    def test_without_the_clock_the_ends_are_not_guarded(self):
        self.assertEqual(self.guard(clock=None)[1], 0)
        self.assertEqual(len(self.runs), 3)   # the run, the restore's probe (no reset there), the run again: nothing else
        self.assertEqual((L.STATS["relabelled"], L.STATS["stood"]), ([], []))

    def test_link_guard_0_labels_only(self):
        os.environ["LINK_GUARD"] = "0"
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual(len(L.STATS["stood"]), 1)

    def test_the_limit_is_shared_with_the_restores(self):
        L.LIMIT = 1
        L.STATS["relabelled"].append("earlier")
        self.assertEqual(self.guard()[1], 0)
        self.assertEqual(len(self.checks), 1)
        self.assertFalse(self.checks[0][1])

    def test_a_restore_probe_leaves_out_a_window_that_begins_in_it(self):
        """a window from 100 M after the load is the test's own port drop, not the restore's: the probe must not see it
        (0026's port_ticks go back there)"""
        seen = []
        orig = self.fake

        def fake(cmd):
            if cmd[cmd.index("--instr") + 1] == f"{L.PROBE_M}M":
                seen.append(cmd)
            return orig(cmd)
        cmd = self.cmd()
        cmd[cmd.index("--usb-host-gone") + 1] = f"7500M:{self.END}M"
        L.guard("g", cmd, fake, self.tmp, st=0x1000, check=lambda *a: None, clock=self.CLOCK)
        self.assertTrue(seen)
        self.assertTrue(all("--usb-host-gone" not in c for c in seen))


class MsVerdictTest(unittest.TestCase):
    """ms_emu.py: a harness check that failed (linkreset's LIMIT gate, 'harness: ...') fails the run, also one a probe's
    own wrapper dropped from the lists it keeps out of the verdict (the 33 failures that ended 'ok rc=0')"""
    HARNESS = "harness: at most 4 link resets at the restore relabelled in one process"

    def setUp(self):
        try:
            import ms_emu
        except (OSError, ImportError) as x:   # (rled_emu reads the stock OS files at its import)
            self.skipTest(f"ms_emu does not import here: {x}")
        self.M = ms_emu
        self.saved = (list(ms_emu.FAILS), list(ms_emu.HARNESS), list(ms_emu.S.FAILS), list(ms_emu.L.FAILS))
        for lst in (ms_emu.FAILS, ms_emu.HARNESS, ms_emu.S.FAILS, ms_emu.L.FAILS):
            lst.clear()
        self.addCleanup(self.restore)

    def restore(self):
        M = self.M
        for lst, v in zip((M.FAILS, M.HARNESS, M.S.FAILS, M.L.FAILS), self.saved):
            lst[:] = v

    def test_a_clean_run_has_no_failure(self):
        self.assertEqual(self.M.verdict(), [])

    def test_the_wrapper_drops_its_own_checks_and_keeps_the_harness_ones(self):
        M = self.M

        class E:
            def run(self, *a, **k):
                M.S.FAILS.extend(["x: dtboot ran clean (strict, no fault)", MsVerdictTest.HARNESS])
                return {}
        M.run(E(), "t", 10)
        self.assertEqual(M.S.FAILS, [])
        self.assertEqual(M.verdict(), [self.HARNESS])

    def test_rleds_list_cleared_by_a_probe_keeps_the_harness_ones(self):
        M = self.M
        M.L.FAILS.extend(["pk: something", self.HARNESS])
        M.drop_fails(M.L.FAILS)
        self.assertEqual(M.L.FAILS, [])
        self.assertEqual(M.verdict(), [self.HARNESS])

    def test_a_harness_check_in_a_list_nobody_dropped_counts(self):
        self.M.S.FAILS.append(self.HARNESS)
        self.M.L.FAILS.append(self.HARNESS)
        self.assertEqual(self.M.verdict(), [self.HARNESS] * 2)

    def test_a_probes_own_failure_counts_and_a_dropped_one_does_not(self):
        M = self.M
        M.FAILS.append("a probe's check")
        M.S.FAILS.append("a break run ended early")
        M.drop_fails(M.S.FAILS)
        self.assertEqual(M.verdict(), ["a probe's check"])

    def test_main_exits_1_on_a_harness_failure_and_0_without(self):
        M = self.M
        tests = dict(M.TESTS)
        emu, argv = M.S.Emu, sys.argv
        self.addCleanup(lambda: (M.TESTS.update(tests), setattr(M.S, "Emu", emu), setattr(sys, "argv", argv)))
        M.S.Emu = lambda tag: None
        sys.argv = ["ms_emu.py", "tag", "t"]
        for fail, rc in ((True, 1), (False, 0)):
            M.TESTS.clear()
            M.TESTS["t"] = lambda e, fail=fail: M.run(type("E", (), {"run": lambda *a, **k: M.S.FAILS.append(self.HARNESS)
                                                                if fail else None})(), "t", 1)
            with self.assertRaises(SystemExit) as c, contextlib.redirect_stdout(io.StringIO()) as out:
                M.main()
            self.assertEqual(c.exception.code, rc)
            self.assertIn("1 FAIL: harness:" if fail else "ALL PASS", out.getvalue())
            for lst in (M.FAILS, M.HARNESS, M.S.FAILS, M.L.FAILS):
                lst.clear()


class SummaryTest(unittest.TestCase):
    def test_every_process_that_imports_it_prints_its_summary(self):
        """also one that guarded no continued run (a shard of cold boots only): suites.py takes a guarded shard without
        the line for one that died"""
        r = subprocess.run([sys.executable, "-c", "import linkreset"], cwd=ROOT / "tools" / "emu", capture_output=True,
                           text=True)
        self.assertRegex(r.stdout, r"^HARNESS: summary: 0 relabelled .* of 0 continued runs, limit \d+")


class AlignedTest(unittest.TestCase):
    """us_emu.aligned() with fake runs: runs compared with each other must agree on the restore's cut AND on the window
    ends; a run relabelled only at a window end (cut 0, gone 5) is no run at the cut (the review's M1)"""
    def aligned(self, moves):
        import us_emu

        class E:
            cut = gone = 0
            align_gone = False
        e, calls, checks = E(), [], []

        def go(k, at_cut):
            calls.append((k, at_cut, e.align_gone))
            e.cut, e.gone = moves[k][1] if (at_cut or e.align_gone) and len(moves[k]) > 1 and len(calls) > len(moves) else moves[k][0]
            return k
        with mock.patch.object(us_emu, "check", lambda *a: checks.append(a)), contextlib.redirect_stdout(io.StringIO()):
            us_emu.aligned(e, tuple(moves), go)
        return calls, checks

    def test_a_window_end_relabel_alone_is_not_the_cut(self):
        # off: relabelled at a window end only; on: not. Both must then agree on the end, and neither is at the cut
        calls, checks = self.aligned({"off": [(0, 5), (0, 5)], "on": [(0, 0), (0, 5)]})
        self.assertEqual(calls[2:], [("on", False, True)])   # on again: no restore cut (cut is 0 for both), window ends moved
        self.assertTrue(checks[-1][1], checks)

    def test_a_restore_cut_and_a_window_end_both_follow(self):
        calls, checks = self.aligned({"off": [(5, 5), (5, 5)], "on": [(0, 0), (5, 5)]})
        self.assertEqual(calls[2:], [("on", True, True)])
        self.assertTrue(checks[-1][1], checks)

    def test_runs_that_moved_alike_run_once(self):
        calls, checks = self.aligned({"off": [(0, 0)], "on": [(0, 0)]})
        self.assertEqual(len(calls), 2)
        self.assertEqual(checks, [])


class PortTicksTest(unittest.TestCase):
    def test_rui_emu_spl(self):
        tree = ast.parse((ROOT / "tools" / "emu" / "rui_emu.py").read_text())
        spl = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SPL")
        kw = {k.arg: ast.literal_eval(k.value) for k in spl.keywords}
        self.assertEqual(L.PORT_TICKS, kw["port_ticks"])

    def test_rui_c_layout(self):
        gcc = os.environ.get("M68K_GCC", "m68k-elf-gcc")
        sdk = Path(os.environ.get("ELEK_DIR") or ROOT / "vendor" / "elekloader") / "elekloader" / "sdk" / "include"
        if not shutil.which(gcc) or not (sdk / "analog-rytm-mk2" / "pages.h").exists():
            self.skipTest(f"no {gcc} or no elekloader SDK at {sdk}")
        with tempfile.TemporaryDirectory() as d:
            c = Path(d) / "pt.c"
            c.write_text(f'#include "{ROOT / "mods" / "0026-remote-ui" / "rui.c"}"\n'
                         f"_Static_assert(__builtin_offsetof(__typeof__(st), port_ticks) == {L.PORT_TICKS}, "
                         f'"linkreset.PORT_TICKS is not st.port_ticks");\n')
            r = subprocess.run([gcc, "-I", str(sdk), "-mcpu=5475", "-msoft-float", "-Os", "-ffreestanding",
                                "-fno-builtin", "-fsyntax-only", str(c)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])


if __name__ == "__main__":
    unittest.main()
