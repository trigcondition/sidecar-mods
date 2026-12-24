#!/usr/bin/env python3
"""The small-fix loop in one command: build, verify, the base, the named tests in parallel, one summary line.

    tools/fixloop.sh [-j N] [--no-build] TAG TEST [TEST ...]

TEST: SUITE:T1[,T2...] (those tests of the suite, one job: tools/emu/suites.py TAG SUITE --tests T1,T2) or SUITE (all of
it, as one process). Run it in the tree the build is made in (a port's tree for OS 1.74, where build_rui.sh and
us_base.sh are), with RYTM_EMU, RYTM_TEENSY and the rest of the suites' environment set as for suites.py.

  1. tools/build_rui.sh TAG       the build and tools/verify.py (stops when it fails); --no-build: TAG is already built
  2. tools/emu/us_base.sh TAG     the base the tests start from (stops when it fails)
  3. every TEST as its own suites.py run, at most N at once (-j, default 2) and never past the shared pool of emulator
     processes (EMU_POOL, default 6: the dtboot processes running on this Mac whoever started them are counted before each
     start; a start waits while the pool is full; the count and the start are not one atomic step, so two loops starting
     in the same moment can both see the last slot, and a test that boots two emulators takes two). Each run's logs are in build/fixloop/TAG/SUITE/ (its own job
     directory); the end snapshots of a passing run are deleted, a failing run keeps them.
  4. one line: `fixloop TAG: build PASS 560328d4 | base 7410M | frz ok 29/0 41s | ... | 63 s`, exit status 1 when a TEST
     FAILed (KNOWN, tools/emu/known_failures.json, is no failure) or a step before it stopped the loop.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT_PS = "target/release/dtboot"


def parse_test(arg):
    """'frz' -> ('frz', None); 'rled:stockupkeys,upamp' -> ('rled', ['stockupkeys', 'upamp'])"""
    suite, _, tests = arg.partition(":")
    if not re.fullmatch(r"\w+", suite) or (_ and not re.fullmatch(r"\w+(,\w+)*", tests)):
        raise ValueError(f"{arg!r}: give SUITE or SUITE:TEST[,TEST...]")
    return suite, tests.split(",") if tests else None


def emulators_running():
    """the dtboot processes running now, whoever started them: the larger of the two counts the pool rule names (`ps` over
    target/release/dtboot, `pgrep -x dtboot`; they see the same processes, so they are not added)"""
    ps = subprocess.run(["ps", "-eo", "command"], capture_output=True, text=True).stdout
    by_ps = sum(1 for x in ps.splitlines() if DT_PS in x and "grep" not in x)
    pg = subprocess.run(["pgrep", "-x", "dtboot"], capture_output=True, text=True).stdout.split()
    return max(by_ps, len(pg))


class Slots:
    """at most `own` jobs of this loop at once and, counting every emulator on the machine, at most `pool`: acquire() waits
    until both leave room for one more, and takes the slot at once (a lock, so two threads never both see the last one)"""

    def __init__(self, own, pool, count=emulators_running, sleep=time.sleep, poll=5.0):
        self.own, self.pool, self.count, self.sleep, self.poll = own, pool, count, sleep, poll
        self.running, self.lock, self.waited = 0, threading.Lock(), 0

    def acquire(self):
        while True:
            with self.lock:
                if self.running < self.own and self.count() + 1 <= self.pool:
                    self.running += 1
                    return
            self.waited += 1
            self.sleep(self.poll)

    def release(self):
        with self.lock:
            self.running -= 1


def summary_line(tag, build, base, jobs, secs):
    """the loop's one line from the steps' results (build / base: a string or None when not run) and the jobs'
    [(label, verdict, passed, failed, seconds)]"""
    parts = [f"build {build}" if build else "build (not run)", f"base {base}" if base else "base (not run)"]
    parts += [f"{label} {verdict} {p}/{f} {s}s" for label, verdict, p, f, s in jobs]
    return f"fixloop {tag}: " + " | ".join(parts) + f" | {secs} s"


def run_step(cmd, log):
    """run a step, its output to `log`; -> (rc, the output's lines)"""
    with open(log, "w") as f:
        r = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, text=True)
    return r.returncode, open(log, errors="replace").read().splitlines()


def job_result(out, suite, rc=0):
    """(verdict, passed, failed, seconds) of one suites.py run (its exit status rc) from its summary.json; FAIL without the
    file (the run died before it) and FAIL when the run exited non-zero whatever the file says"""
    try:
        s = json.load(open(os.path.join(out, "summary.json")))["suites"][suite]
        v = s["verdict"] if rc == 0 else "FAIL"
        return v, s["passed"], s["failed"], s["secs"]
    except (OSError, KeyError, ValueError):
        return "FAIL", 0, 0, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tag")
    ap.add_argument("tests", nargs="+", metavar="TEST")
    ap.add_argument("-j", type=int, default=int(os.environ.get("FIXLOOP_J", "2")), help="tests at once (default 2)")
    ap.add_argument("--no-build", action="store_true", help="TAG is built: start at its base")
    a = ap.parse_args(argv)
    try:
        wanted = [parse_test(t) for t in a.tests]
    except ValueError as e:
        sys.exit(f"fixloop: {e}")
    pool = int(os.environ.get("EMU_POOL", "6")) 
    t0 = time.monotonic()
    work = os.path.join(ROOT, "build", "fixloop", a.tag)
    os.makedirs(work, exist_ok=True)
    elapsed = lambda: round(time.monotonic() - t0)   # noqa: E731

    build = None
    if not a.no_build:
        rc, out = run_step([os.path.join(ROOT, "tools", "build_rui.sh"), a.tag], os.path.join(work, "build.log"))
        verdict = next((x for x in out if x.startswith(f"{a.tag}:")), None)
        sha = next((x.split()[0][:8] for x in out if re.match(r"[0-9a-f]{64}\s", x)), "")
        if rc != 0 or not verdict or "PASS" not in verdict:
            print(summary_line(a.tag, f"FAIL ({os.path.relpath(os.path.join(work, 'build.log'), ROOT)})", None, [], elapsed()))
            return 1
        build = f"PASS {sha}"
    rc, out = run_step([os.path.join(ROOT, "tools", "emu", "us_base.sh"), a.tag], os.path.join(work, "us_base.log"))
    m = next((re.search(r" at (\d+)M", x) for x in reversed(out) if x.startswith("base:")), None)
    if rc != 0 or not m:
        print(summary_line(a.tag, build, f"FAIL ({os.path.relpath(os.path.join(work, 'us_base.log'), ROOT)})", [], elapsed()))
        return 1
    base = f"{m.group(1)}M"

    slots, results, lock = Slots(a.j, pool), {}, threading.Lock()

    def one(i, suite, tests):
        out = os.path.join(work, f"{suite}{'-' + '_'.join(tests) if tests else ''}")
        cmd = [sys.executable, os.path.join(ROOT, "tools", "emu", "suites.py"), a.tag, suite, "-j", "1", "--out", out,
               *(["--tests", ",".join(tests)] if tests else ["--no-shard"])]
        try:   # a summary.json of an earlier run in this directory is no result of this one
            os.remove(os.path.join(out, "summary.json"))
        except OSError:
            pass
        slots.acquire()
        try:
            t = time.monotonic()
            r = subprocess.run(cmd, cwd=ROOT, stdout=open(os.path.join(work, f"{os.path.basename(out)}.out"), "w"),
                               stderr=subprocess.STDOUT, text=True)
            v, p, f, s = job_result(out, suite, r.returncode)
            if not s:
                s = round(time.monotonic() - t)
        finally:
            slots.release()
        with lock:
            results[i] = (f"{suite}:{','.join(tests)}" if tests else suite, v, p, f, s)

    threads = [threading.Thread(target=one, args=(i, s, t)) for i, (s, t) in enumerate(wanted)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    jobs = [results[i] for i in range(len(wanted))]
    print(summary_line(a.tag, build, base, jobs, elapsed()))
    bad = [j[0] for j in jobs if j[1] not in ("ok", "SKIP", "KNOWN")]
    if bad:
        print(f"fixloop: not passing: {' '.join(bad)}; logs and the failing runs' snapshots in "
              f"{os.path.relpath(work, ROOT)}/", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
