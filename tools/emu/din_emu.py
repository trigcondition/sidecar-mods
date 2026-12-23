#!/usr/bin/env python3
"""Emulator tests of 0032-din-tx: stock's DIN MIDI transmitter when a real-time byte (clock, start, stop) meets the end of a
DMA transfer (mods/0032-din-tx/design.md). PLAY / STOP / STOP cycles with CLOCK SEND and TRANSPORT SEND on and DIN MIDI OUT at
the wire's rate: each STOP STOP sends 13 all-sound-off messages, a stop byte and a song position while the clock runs.

    .venv/bin/python tools/emu/din_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes
    .venv/bin/python tools/emu/din_emu.py TAG sweep [LO HI [STEP]]    where TAG races: a run at each speed (M instructions a second)
    .venv/bin/python tools/emu/din_emu.py TAG same REF                TAG against the build REF (its base made too), not in `all`

TAG: a build with its base from tools/emu/us_base.sh TAG. The emulator needs DIN MIDI OUT at the wire's rate (DTEMU_DIN_TX=1,
dtboot --midi-out-times): RYTM_EMU_DIN, else RYTM_EMU itself; fw/ and sections/ are RYTM_EMU's. Without RYTM_EMU_DIN
on an emulator that cannot, every test is a SKIP; a RYTM_EMU_DIN that cannot is a failure.
The race needs the stop byte to land at a transfer's end, which the emulator's CPU does only at some speeds (--ips): the runs
go over a band of speeds, and `race` fails when none of them met the race (then find the build's band with `sweep`).
DIN_RUNS=N: N runs of 30 cycles in `race` (default 6), `wire` (3) and `same` (6); DIN_BAND=LO:HI its speeds; DIN_SEED its first seed.
  race    the band: no hang (the UI task ticks to the end), every STOP STOP's messages on the wire, whole and in order, nothing
          else but real-time bytes; the UART interrupt's race branch was reached at all
  wire    the same at the emulator's own speed (200 M), 3 runs
  clock   the clock at 200 M: F8 on the wire at a steady rate through the STOP STOPs
Each run is about 25 s of real time (30 cycles, 11 to 25 s of the unit's).
"""
import json
import os
import random
import re
import subprocess
import sys

import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
from us_emu import sysex

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EMU = os.path.abspath(os.environ.get("RYTM_EMU", "../rytm-emu"))
DIN_EMU = os.path.abspath(os.environ.get("RYTM_EMU_DIN") or EMU)
FAILS = []
TICK = 0x400a2bee        # the UI task's tick
RACE = 0x400017fa        # the UART interrupt: saved state 1, DONE set (0032's din_race)
RACE_DONE = 0x40001800   # ... a finished transfer (stock: always)
STOPS = 0x4009c9a8       # STOP STOP's all-sound-off job posted
COUNTS = [TICK, RACE, RACE_DONE, STOPS]
SYNC_SLOT, SYNC = 0x413189af, 0x413192ff   # the active global slot; its record's start (228 B a slot), + 120 CLOCK SEND, + 128 TRANSPORT SEND
CYCLE = b"".join(bytes([0xB0 | c, 0x78, 0]) for c in range(13)) + bytes([0xF2, 0, 0])
KEEPALIVE = "f07d52543c01f7"


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail != "" else ""), flush=True)
    if not ok:
        FAILS.append(name)


class Din:
    def __init__(self, tag, tests=()):
        self.tag = tag
        self.fw = os.path.join(EMU, "fw", f"AR173_us_{tag}.syx")
        self.card = os.path.join(EMU, "sections", f"us_{tag}.img")
        self.base = os.path.join(EMU, "sections", f"us_{tag}.snap")
        self.clock = json.load(open(os.path.join(EMU, "sections", f"us_{tag}.json")))["clock"]
        self.out = os.path.join(os.path.abspath(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu")), tag)
        os.makedirs(self.out, exist_ok=True)
        self.dtboot = os.path.join(DIN_EMU, "target", "release", "dtboot")
        self.snap = None
        h = subprocess.run([self.dtboot, "--help"], capture_output=True, text=True) if os.path.exists(self.dtboot) else None
        ok = h is not None and "--midi-out-times" in h.stdout + h.stderr
        if not ok and not os.environ.get("RYTM_EMU_DIN"):
            for n in tests or ["din"]:
                print(f"== {n}\n  SKIP  {n}: this emulator does not send DIN MIDI at the wire's rate; RYTM_EMU_DIN names one that does", flush=True)
            sys.exit(0)
        check("the emulator has DIN MIDI OUT at the wire's rate (RYTM_EMU_DIN; dtboot --midi-out-times)", ok, "" if ok else self.dtboot)
        if not ok:
            sys.exit(1)

    def go(self, name, snap, clock, length, events, extra=(), env=None):
        """length and the events' times in M instructions after the snapshot's clock"""
        cmd = [self.dtboot, self.fw, "--load", snap, "--card", self.card, "--instr", f"{length}M", "--usb-host", "--usb-midi-real"]
        for at, kind, v in events:
            t = round(clock + at, 3)
            if kind == "press":
                k, _, hold = v.partition(":")
                cmd += ["--press", f"{k}@{t}M" + (f":{hold}" if hold else "")]
            else:
                cmd += ["--usb-midi", f"{v}@{t}M"]
        usb = os.path.join(self.out, f"din-{name}.usb")
        r = subprocess.run(cmd + list(extra), cwd=EMU, capture_output=True, text=True,
                           env=dict(os.environ, DTEMU_STRICT="1", DTBOOT_USB_OUT=usb, **(env or {})))
        log = r.stdout + r.stderr
        if r.returncode or "FAULT" in log or re.search(r"^strict:", log, re.M):
            check(f"{name}: runs without a fault or a strict access", False, log[-400:])
        return log, usb

    def ready(self):
        """the base with CLOCK SEND on: (snapshot, clock)"""
        if self.snap is None:
            keys = "GLOBAL UP UP UP UP YES YES UP UP YES NO NO NO NO".split()
            self.snap, n = os.path.join(self.out, "din-clk.snap"), 50 * len(keys) + 60
            self.go("clk", self.base, self.clock, n, [(10 + 50 * i, "press", k) for i, k in enumerate(keys)],
                    ["--every", f"{n}M", "--save", self.snap])
            slot = self.long(SYNC_SLOT)
            a = [self.long(SYNC + 228 * slot + o) for o in (120, 128)]
            check("CLOCK SEND and TRANSPORT SEND are on in the runs' start", a == [1, 1], a if a != [1, 1] else "")
            self.start = self.clock + n
        return self.snap, self.start

    def long(self, addr):
        r = subprocess.run([os.path.join(DIN_EMU, "target", "release", "dtpeek"), self.snap, "mem", f"{addr:x}", "4"], cwd=EMU,
                           env=dict(os.environ, DTEMU_FW=self.fw), capture_output=True, text=True, check=True)
        return int("".join(r.stdout.split(":", 1)[1].split()[:4]), 16)

    def cycles(self, seed, n=30, ips=200):
        """n PLAY / STOP / STOP cycles at random times (the same for a seed, in seconds) at ips M instructions a second"""
        snap, clock = self.ready()
        rng, k = random.Random(seed), ips / 200
        t, ev = 10 + rng.uniform(0, 20), []
        for _ in range(n):
            for key, lo, hi in (("PLAY", 40, 140), ("STOP", 13, 45), ("STOP", 30, 70)):
                ev.append((t * k, "press", f"{key}:{12 * k:.1f}M"))
                t += rng.uniform(lo, hi)
        end = int((t + 460) * k)     # 2.3 s after the last STOP: a hang there still sends the freeze probe's report
        ev += [(a, "usb", KEEPALIVE) for a in range(int(200 * k), end, int(1200 * k))]
        name = f"s{seed}-{ips:g}"
        times = os.path.join(self.out, f"din-{name}.times")
        log, usb = self.go(name, snap, clock, end, ev, ["--ips", f"{ips}M", "--every", f"{int(200 * k)}M", "--midi-out-times", times] +
                           [x for c in COUNTS for x in ("--count", f"{c:x}")], {"DTEMU_DIN_TX": "1"})
        rows = [dict((int(a, 16), int(v)) for a, v in re.findall(r"\b(4[0-9a-f]{7}):(\d+)", line)) for line in log.splitlines()]
        rows = [x for x in rows if TICK in x]
        wire = [(int(a), int(b, 16)) for a, b in (x.split() for x in open(times))]
        r = Run(name, n, ips, rows, wire, usb)
        print("   ", r.line(), flush=True)
        for run, stalled, w in r.freeze()[-1:]:
            print(f"      freeze report 4E: running {run}, stalled {stalled} s, pc and callers {' '.join(f'{x:08x}' for x in w)}", flush=True)
        return r


class Run:
    def __init__(self, name, n, ips, rows, wire, usb):
        self.name, self.n, self.ips, self.wire, self.usb = name, n, ips, wire, usb
        self.end_ms = (wire[-1][0] - wire[0][0]) / ips / 1e3 if wire else 0
        self.count = rows[-1] if rows else dict.fromkeys(COUNTS, 0)
        self.hang = len(rows) < 3 or rows[-1][TICK] == rows[-3][TICK]      # no UI tick in the last second or more
        self.msgs = bytes(b for _, b in wire if b < 0xF8)
        self.good, i = 0, 0      # STOP STOPs whose 14 messages came whole and in order, nothing between
        while self.msgs[i:i + len(CYCLE)] == CYCLE:
            self.good, i = self.good + 1, i + len(CYCLE)
        self.whole = self.msgs == CYCLE * n
        self.lost = len(CYCLE) * n - len(self.msgs)

    def freeze(self):
        """the freeze probe's reports (0026, 4E): [(the UI task running, seconds stalled, [pc, 8 callers])]"""
        return [(m[6], m[7], [sum(m[8 + 5 * i + k] << 28 - 7 * k for k in range(5)) for i in range(9)])
                for m in sysex(open(self.usb, "rb").read()) if len(m) == 54 and m[4] == 0x4E]

    def line(self):
        c = self.count
        return (f"{self.name}: ticks {c[TICK]}, STOP STOPs {c[STOPS]} of {self.n}, race branch {c[RACE]} (finished {c[RACE_DONE]}), "
                f"wire {len(self.wire)} B, messages {'whole' if self.whole else f'NOT whole (first {self.good} right, {self.lost} B missing)'}"
                + (", HANG" if self.hang else ""))


def judge(name, runs):
    n = sum(r.n for r in runs)
    check(f"{name}: no hang", not any(r.hang for r in runs), f"{n} STOP STOPs" if not any(r.hang for r in runs) else [r.name for r in runs if r.hang])
    check(f"{name}: every STOP STOP ran", all(r.count[STOPS] == r.n for r in runs))
    bad = [r for r in runs if not r.whole]
    check(f"{name}: each STOP STOP's 14 messages on the wire, whole and in order, and nothing else but real-time bytes", not bad,
          f"{len(bad)} of {len(runs)} runs not, {sum(r.lost for r in bad)} B missing" if bad else f"{n * len(CYCLE)} B")


def t_race(d):
    lo, hi = (float(x) for x in os.environ.get("DIN_BAND", "92:97").split(":"))
    seed, n = int(os.environ.get("DIN_SEED", "30")), int(os.environ.get("DIN_RUNS", "6"))
    band = [lo + i for i in range(int(hi - lo) + 1)]
    runs = []
    for i in range(n):
        runs.append(d.cycles(seed + i, ips=band[(i + 3) % len(band)]))
    judge("race", runs)
    race, fin = (sum(r.count[a] for r in runs) for a in (RACE, RACE_DONE))
    check("race: the runs met the race (the UART interrupt's branch for DONE set)", race > 0, f"{race} times, {fin} to stock's code for a finished transfer (without 0032: all)")


def t_wire(d):
    judge("wire", [d.cycles(1 + i) for i in range(int(os.environ.get("DIN_RUNS", "3")))])


def f8(r):
    """the clock bytes' start times on the wire, ms (the emulator's clock at the byte's start bit, over its speed)"""
    return [t / r.ips / 1e3 for t, b in r.wire if b == 0xF8]


def t_clock(d):
    r = d.cycles(1)
    t = f8(r)
    gap = [b - a for a, b in zip(t, t[1:])]
    mid = sorted(gap)[len(gap) // 2]
    fa = [x / r.ips / 1e3 for x, b in r.wire if b == 0xFA]
    short = [(round(a), round(b - a, 3)) for a, b in zip(t, t[1:]) if b - a < mid - 1.5 and not any(a <= x <= b for x in fa)]
    print(f"    {len(t)} F8, the middle gap {mid:.3f} ms, longest {max(gap):.3f}")
    check("clock: F8 from the run's start to its end", t[-1] - t[0] > r.end_ms - 100, (round(t[-1] - t[0]), round(r.end_ms)))
    check("clock: no gap 1 ms longer than the middle one, and one 1.5 ms shorter only where PLAY restarts the clock", max(gap) < mid + 1 and not short, short[:4])


def same(d, ref):
    """the same keys on both builds at 200 M: the real-time bytes in the same order and F8 at the same times; where the reference's own
    messages are whole, every byte the same"""
    o, right = Din(ref), 0
    for seed in range(1, 1 + int(os.environ.get("DIN_RUNS", "6"))):
        a, b = o.cycles(seed), d.cycles(seed)
        x, y = ([v for _, v in r.wire if v >= 0xF8] for r in (a, b))
        off = max((abs((u - a.wire[0][0]) - (v - b.wire[0][0])) for (u, k), (v, _) in zip(*([w for w in r.wire if w[1] >= 0xF8] for r in (a, b))) if k == 0xF8),
                  default=0) / 200e3
        check(f"same: seed {seed}: the real-time bytes in the same order, F8 at the same times", x == y and off < 0.01,
              f"{x.count(0xF8)} / {y.count(0xF8)} F8, at most {off:.3f} ms apart")
        if a.whole and not a.hang:
            right += 1
            x, y = ([v for _, v in r.wire] for r in (a, b))
            check(f"same: seed {seed}: every byte the same", x == y, f"{len(x)} / {len(y)} B")
        else:
            print(f"    seed {seed}: the reference's messages are not whole, only the real-time bytes compared")
    check("same: a run whose reference is whole", right > 0, right)


TESTS = dict(race=t_race, wire=t_wire, clock=t_clock)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    d = Din(sys.argv[1], names if names[0] in TESTS else ())
    if sys.argv[2] == "sweep":
        lo, hi, st = (float(x) for x in (sys.argv[3:] + ["85", "105", "1"][len(sys.argv) - 3:]))
        while lo <= hi:
            d.cycles(int(lo * 10), ips=lo)
            lo += st
        return
    if sys.argv[2] == "same":
        same(d, sys.argv[3])
        print("ALL PASS" if not FAILS else f"FAILED: {FAILS}")
        sys.exit(1 if FAILS else 0)
    for n in names:
        print(f"== {n}", flush=True)
        TESTS[n](d)
    print("ALL PASS" if not FAILS else f"FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
