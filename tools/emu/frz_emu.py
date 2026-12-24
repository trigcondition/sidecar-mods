#!/usr/bin/env python3
"""The UI never waits on USB: host brown-outs, a stalled host and a stuck MIDI mutex in rytm-emu (2026-10-16).

    .venv/bin/python tools/emu/frz_emu.py TAG [TEST ...]|all      exit 0 when every check passes

TAG: a build whose base tools/emu/us_base.sh TAG made (rytm-emu fw/AR173_us_TAG.syx, sections/us_TAG.snap). Every
run DTEMU_STRICT=1 with --usb-host --usb-midi-real (the firmware's own USB MIDI sender and request pool), PLAY pressed
at the start. Each test checks, per 0.5 s of emulated time: the UI renders (0x400a2aaa, 20 Hz: >= 9 a window), the
sequencer steps (0x40120c38, the step counter 0x8000e570's writer [measured: +1 a 16th while playing, never while
stopped]), and that keys pressed late still reach the UI (0x400a02ca, the key dispatch).

    restart  the USB host browns out and comes back four times (rytm-emu --usb-host-gone: VBUS off, no bus, then a
             fresh enumeration), in the middle of the 0x20 report stream (SysEx) and of 0029's ASK cycle
    stall    the host stops reading MIDI IN for 3 s (--usb-host-noread), then sleeps 2 s (--usb-host-sleep)
    partial  the host sends half a SysEx (21 without F7) and vanishes; back 0.5 s later
    gone     one brown-out each, from 2000..2350 ms to 3000 ms, PLAY on, AMP at 4000 ms: a request the USB code
             appends after stock's port reset (0x40005c3c clears the queue's head and tail) must not write through
             the null tail (stock 0x40005ab6 `move.l %a0,52(%a1)`: the strict fault "write page 00000000 first
             00000034", reported as the race; any other strict access separately). After the host is back:
             renders, steps, the key, USB transfers completing (0x400060dc), and the queue as stock leaves it (head
             and tail set; head the tail or the tail's +52). 0026's usbq_link_null (the append with tail 0) must run:
             in one of the six when the race is there on the build's layout, else in a forced one (the tail poked to
             0 on a running link, as usbq, with the port down from the load: the guarded append in the outage, then
             a brown-out 2.25..3 s), so a build without the guard fails it on any layout
    usbq     the race forced on any layout: the tail 0x402d7390 poked to 0 on a running link (the state stock's port
             reset leaves for the append of a transfer loop already walking), no brown-out: the next append must take
             0026's usbq_link_null with no strict fault and leave the tail set (the request); stopped at stock's
             rejoin, head and tail are the request and its +52 is 0; after the loop's head store, head 0 or the
             request; then the same with a brown-out 2.25..3 s: after the host is back the UI renders, play steps, a
             key reaches the UI, transfers complete at stock's rate (> 1000 in 0.5 s), the port-up hello comes again
    mutex    injected: the MIDI mutex 0x42f67a28 owned by a task that never gives it (--poke owner = 1; the state a
             task stuck in the sender's ring spin leaves): every UI-task MIDI_LOCK (0x40002914) waits forever
Firmware-derived output (logs) stays in build/emu/TAG (git-ignored).
"""
import json
import os
import re
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EMU = os.environ.get("RYTM_EMU", "../rytm-emu")
RENDER, STEP, KEYS, LOCK = 0x400a2aaa, 0x40120c38, 0x400a02ca, 0x40002914
BASE = 7400   # M instructions: us_base.sh's snapshot clock (main() reads the tag's: its base is at the UI tick, not at 7400)
FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail else ""), flush=True)
    if not ok:
        FAILS.append(name)


def at(ms):
    return f"{BASE + ms // 5}M"


def run(tag, name, ms, extra):
    out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"), tag)
    os.makedirs(out, exist_ok=True)
    cmd = [os.path.join(EMU, "target/release/dtboot"), f"fw/AR173_us_{tag}.syx", "--load", f"sections/us_{tag}.snap",
           "--card", f"sections/us_{tag}.img", "--instr", f"{ms // 5}M", "--every", "100M", "--usb-host",
           "--usb-midi-real", "--press", f"PLAY@{at(200)}", *extra]
    for a in (RENDER, STEP, KEYS, LOCK):
        cmd += ["--count", f"{a:x}"]
    r = subprocess.run(cmd, cwd=EMU, env=dict(os.environ, DTEMU_STRICT="1"), capture_output=True, text=True)
    txt = r.stdout + r.stderr
    open(os.path.join(out, f"frz-{name}.txt"), "w").write(txt)
    rows = []
    for m in re.finditer(r"^\s*(\d+)M pc=\S+ .*$", txt, re.M):
        cs = dict((int(a, 16), int(n)) for a, n in re.findall(r"([0-9a-f]{8}):(\d+)", m.group(0)))
        rows.append((int(m.group(1)), cs))
    fault = "FAULT" in txt or "strict:" in txt or r.returncode != 0
    check(f"{name}: dtboot ran clean (strict, no fault)", not fault, "" if not fault else f"rc {r.returncode}")
    return rows


def judge(name, rows, key_at_ms):
    """per 0.5 s window (a row = 100M): renders >= 9; steps advance in every 1 s from 0.5 s after PLAY on; the late
    keys reach the dispatch"""
    g = lambda row, a: row[1].get(a, 0)   # noqa: E731
    rend = [g(b, RENDER) - g(a, RENDER) for a, b in zip(rows, rows[1:])]
    steps = [g(b, STEP) - g(a, STEP) for a, b in zip(rows[1:], rows[3:])]
    before = [r for r in rows if r[0] <= BASE + key_at_ms // 5]
    k0 = g(before[-1], KEYS) if before else 0
    k1 = g(rows[-1], KEYS) if rows else 0
    check(f"{name}: the UI renders at 20 Hz throughout", rend and min(rend) >= 9,
          f"renders per 0.5 s: min {min(rend) if rend else '-'} max {max(rend) if rend else '-'}")
    check(f"{name}: play runs throughout (steps every second)", steps and min(steps) >= 6,
          f"steps per 1 s: min {min(steps) if steps else '-'}, total {g(rows[-1], STEP) if rows else 0}")
    check(f"{name}: keys pressed late reach the UI", k1 > k0, f"key dispatch {k0} -> {k1}")
    print(f"    UI-task MIDI_LOCK calls: {g(rows[-1], LOCK) if rows else 0}")


def t_restart(tag):
    ev = []
    for t in (600, 1500, 2300, 3100):
        ev += ["--usb-host-gone", f"{at(t)}:{at(t + 300)}"]
    ev += ["--press", f"AMP@{at(4000)}", "--press", f"FLTR@{at(4300)}"]
    judge("restart", run(tag, "restart", 5000, ev), 3900)


def t_stall(tag):
    ev = ["--usb-host-noread", f"{at(600)}:{at(3600)}", "--usb-host-sleep", f"{at(3600)}:{at(5600)}",
          "--press", f"AMP@{at(5000)}", "--press", f"FLTR@{at(5300)}"]
    judge("stall", run(tag, "stall", 6500, ev), 4900)


def t_partial(tag):
    ev = ["--usb-midi", f"f07d52542101010e434f4d4220@{at(800)}", "--usb-host-gone", f"{at(805)}:{at(1300)}",
          "--press", f"AMP@{at(2500)}", "--press", f"FLTR@{at(2800)}"]
    judge("partial", run(tag, "partial", 3500, ev), 2400)


def t_gone(tag):
    out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"), tag)
    syms = (json.load(open(os.path.join(out, "manifest.json"))).get("elek") or {}).get("symbols", {})
    null = syms.get("rytm-0026-remote-ui:usbq_link_null")
    done = 0x400060dc            # stock's transfer loop, right after its append: one per completed transfer
    hits = 0
    for t in (2000, 2100, 2200, 2250, 2300, 2350):
        name = f"gone{t}"
        snap = os.path.join(out, f"frz-{name}.snap")
        cmd = [os.path.join(EMU, "target/release/dtboot"), f"fw/AR173_us_{tag}.syx", "--load", f"sections/us_{tag}.snap",
               "--card", f"sections/us_{tag}.img", "--instr", "900M", "--every", "100M", "--usb-host", "--usb-midi-real",
               "--press", f"PLAY@{at(200)}", "--usb-host-gone", f"{at(t)}:{at(3000)}", "--press", f"AMP@{at(4000)}",
               "--save", snap]
        for a in [RENDER, STEP, KEYS, done] + ([null] if null else []):
            cmd += ["--count", f"{a:x}"]
        r = subprocess.run(cmd, cwd=EMU, env=dict(os.environ, DTEMU_STRICT="1"), capture_output=True, text=True)
        txt = r.stdout + r.stderr
        open(os.path.join(out, f"frz-{name}.txt"), "w").write(txt)
        strict = [x for x in txt.splitlines() if x.startswith("strict:")]
        race = [x for x in strict if "pc 40005ab6 " in x]
        check(f"{name}: no write through the null tail (the race, pc 40005ab6)", not race, "; ".join(race))
        check(f"{name}: no other strict access, no fault", r.returncode == 0 and "FAULT" not in txt and
              len(strict) == len(race), "; ".join(x for x in strict if x not in race) or f"rc {r.returncode}")
        rows = {}
        for m in re.finditer(r"^\s*(\d+)M pc=\S+ .*$", txt, re.M):
            rows[(int(m.group(1)) - BASE) * 5] = dict((int(a, 16), int(n)) for a, n in
                                                       re.findall(r"([0-9a-f]{8}):(\d+)", m.group(0)))
        g = lambda ms, a: rows.get(ms, {}).get(a, 0)   # noqa: E731
        n = g(4500, null) if null else 0
        hits += n
        rend = [g(ms + 500, RENDER) - g(ms, RENDER) for ms in (3500, 4000)]
        check(f"{name}: after the host is back: UI renders, play steps, the key reaches the UI, transfers complete",
              min(rend) >= 9 and g(4500, STEP) - g(3500, STEP) >= 6 and g(4500, KEYS) > g(3500, KEYS) and
              g(4500, done) - g(3500, done) > 1000,
              f"renders/0.5 s {rend}, steps {g(4500, STEP) - g(3500, STEP)}, keys {g(3500, KEYS)}->{g(4500, KEYS)}, "
              f"transfers {g(4500, done) - g(3500, done)}, null branch {n}")
        if os.path.exists(snap):
            pk = lambda a: int.from_bytes(peek(tag, snap, a), "big")   # noqa: E731
            head, tail = pk(0x402d7394), pk(0x402d7390)
            nxt = pk(tail + 52) if tail else 0
            check(f"{name}: the queue as stock leaves it (head the tail or the tail's +52)",
                  head and tail and head in (tail, nxt), f"head {head:08x} tail {tail:08x} tail+52 {nxt:08x}")
            os.remove(snap)
        else:
            check(f"{name}: snapshot saved", False)
    if hits:
        # during the outage, right after the guarded append: as stock's reset leaves it (head 0: the transfer loop idle
        # until the host's next list start), the request's +52 cleared so the loop's walk ends at it
        txt, n, race, snap = dt(tag, out, null, "gone-outage", "500M",
                                ["--press", f"PLAY@{at(200)}", "--usb-host-gone", f"{at(2250)}:{at(3000)}"])
        how = "the race on this layout"
    else:
        # no race on this layout: forced, layout-independent (usbq's poke). A base with the link running, then the
        # tail 0 at the load and the port down from the load: the append takes the null branch in the outage; the
        # run stops after the transfer loop's head store (0x40006110)
        base = os.path.join(out, "frz-gone-base.snap")
        dt(tag, out, null, "gone-base", "200M", ["--press", f"PLAY@{at(200)}"], save=base)
        txt, n, race, snap = dt(tag, out, null, "gone-outage", "20M", ["--usb-host-gone", f"{at(1005)}:{at(3000)}",
                                                                      "--break", "40006116"], load=base, poke=True)
        how = "forced: no race on this layout"
    check(f"gone-outage ({how}): no write through the null tail (pc 40005ab6), no other strict access",
          not race and "FAULT" not in txt, "; ".join(race))
    if os.path.exists(snap):
        pk = lambda a: int.from_bytes(peek(tag, snap, a), "big")   # noqa: E731
        head, tail = pk(0x402d7394), pk(0x402d7390)
        nxt = pk(tail + 52) if tail else 0
        os.remove(snap)
        check(f"gone-outage ({how}): after the guarded append: head 0 (the loop idle, as after stock's reset) or "
              "the request (still in flight), the tail the request, its +52 0", n > 0 and tail != 0 and
              head in (0, tail) and nxt == 0,
              f"null branch {n}, head {head:08x} tail {tail:08x} tail+52 {nxt:08x}")
    else:
        check("gone-outage: snapshot saved", False, txt[-300:])
    if not hits:
        # the brown-out with the forced race: the guard taken, then a full recovery
        txt, n, race, snap = dt(tag, out, null, "gone-forced", "700M",
                                ["--usb-host-gone", f"{at(2250)}:{at(3000)}", "--press", f"AMP@{at(4000)}"],
                                load=base, poke=True)
        if os.path.exists(snap):
            os.remove(snap)
        os.remove(base)
        check("gone-forced: no write through the null tail (pc 40005ab6), no other strict access",
              not race and "FAULT" not in txt, "; ".join(race))
        hits = n
    check(f"gone: 0026's usbq_link_null ran ({how}, taken by the guard)", hits > 0,
          f"{hits} null branches" if null else "no usbq_link_null in this build")


def dt(tag, out, null, name, instr, extra, load=None, poke=False, save=None):
    """one dtboot run from the us_ base (or load), strict, with USB host and the real MIDI sender; poke: the queue's
    tail 0 at the load. -> (output, usbq_link_null calls, the race's strict lines, the saved snapshot)"""
    snap = save or os.path.join(out, f"frz-{name}.snap")
    cmd = [os.path.join(EMU, "target/release/dtboot"), f"fw/AR173_us_{tag}.syx", "--load", load or f"sections/us_{tag}.snap",
           "--card", f"sections/us_{tag}.img", "--instr", instr, "--every", "100M", "--usb-host", "--usb-midi-real",
           *(["--poke", "402d7390=00000000"] if poke else []), *extra, "--save", snap]
    cmd += ["--count", f"{null:x}"] if null else []
    r = subprocess.run(cmd, cwd=EMU, env=dict(os.environ, DTEMU_STRICT="1"), capture_output=True, text=True)
    txt = r.stdout + r.stderr
    open(os.path.join(out, f"frz-{name}.txt"), "w").write(txt)
    n = int((re.findall(rf"{null:08x}:(\d+)", txt) or ["0"])[-1]) if null else 0
    race = [x for x in txt.splitlines() if x.startswith("strict:")]
    return txt, n, race, snap

def t_usbq(tag):
    out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"), tag)
    syms = (json.load(open(os.path.join(out, "manifest.json"))).get("elek") or {}).get("symbols", {})
    null = syms.get("rytm-0026-remote-ui:usbq_link_null")
    done = 0x400060dc
    check("usbq: the build has 0026's usbq_link_null", null is not None, "" if null else "no such symbol")

    def go(name, instr, extra, env=None, load=None, poke=("402d7390",)):
        snap = os.path.join(out, f"frz-{name}.snap")
        cmd = [os.path.join(EMU, "target/release/dtboot"), f"fw/AR173_us_{tag}.syx", "--load",
               load or f"sections/us_{tag}.snap", "--card", f"sections/us_{tag}.img", "--instr", instr, "--every", "100M",
               "--usb-host", "--usb-midi-real", *[x for a in poke for x in ("--poke", f"{a}=00000000")], *extra,
               "--save", snap]
        for a in [RENDER, STEP, KEYS, done] + ([null] if null else []):
            cmd += ["--count", f"{a:x}"]
        r = subprocess.run(cmd, cwd=EMU, env=dict(os.environ, DTEMU_STRICT="1", **(env or {})), capture_output=True,
                           text=True)
        txt = r.stdout + r.stderr
        open(os.path.join(out, f"frz-{name}.txt"), "w").write(txt)
        strict = [x for x in txt.splitlines() if x.startswith("strict:")]
        race = [x for x in strict if "pc 40005ab6 " in x]
        check(f"{name}: no write through the null tail (the race, pc 40005ab6)", not race, "; ".join(race))
        check(f"{name}: no other strict access, no fault", r.returncode == 0 and "FAULT" not in txt and
              len(strict) == len(race), "; ".join(x for x in strict if x not in race) or f"rc {r.returncode}")
        rows = {}
        for m in re.finditer(r"^\s*(\d+)M pc=\S+ .*$", txt, re.M):
            rows[(int(m.group(1)) - BASE) * 5] = dict((int(a, 16), int(n)) for a, n in
                                                       re.findall(r"([0-9a-f]{8}):(\d+)", m.group(0)))
        n = int((re.findall(rf"{null:08x}:(\d+)", txt) or ["0"])[-1]) if null else 0
        return txt, rows, n, snap

    # a first run lets the host enumerate and the stream run (a fresh attach resets the port and the queue, which
    # would undo a poke at the start); the next runs load its snapshot (the link goes on) and poke the tail to 0
    base = os.path.join(out, "frz-usbq-base.snap")
    go("usbq-base", "200M", ["--press", f"PLAY@{at(200)}"], poke=())
    # 1. no brown-out: the very next append finds the tail 0 and takes the null branch
    txt, rows, n, snap = go("usbq-poke", "20M", [], load=base)
    check("usbq-poke: the append took 0026's usbq_link_null", n > 0, f"null branch {n}")
    if os.path.exists(snap):
        pk = lambda a: int.from_bytes(peek(tag, snap, a), "big")   # noqa: E731
        tail = pk(0x402d7390)
        check("usbq-poke: the tail is a request again (not 0)", tail != 0, f"tail {tail:08x}")
        os.remove(snap)
    else:
        check("usbq-poke: snapshot saved", False)
    # 1b. stopped at stock's rejoin (0x40005aba) on the first append: the null branch's own stores
    txt, rows, n, snap = go("usbq-stop", "20M", ["--break", "40005aba"], load=base)
    if os.path.exists(snap):
        pk = lambda a: int.from_bytes(peek(tag, snap, a), "big")   # noqa: E731
        head, tail = pk(0x402d7394), pk(0x402d7390)
        nxt = pk(tail + 52) if tail else -1
        check("usbq-stop: at the rejoin, head and tail are the request and its +52 is 0",
              n == 1 and head == tail != 0 and nxt == 0, f"null branch {n}, head {head:08x} tail {tail:08x} +52 {nxt:08x}")
        os.remove(snap)
    else:
        check("usbq-stop: snapshot saved", False)
    # 1c. the loop that appended stores its head (0x40006110; stopped right after it): head 0 (the request already
    # completed) or the request (in flight), the tail the request, its +52 0
    txt, rows, n, snap = go("usbq-walk", "20M", ["--break", "40006116"], load=base)
    if os.path.exists(snap):
        pk = lambda a: int.from_bytes(peek(tag, snap, a), "big")   # noqa: E731
        head, tail = pk(0x402d7394), pk(0x402d7390)
        nxt = pk(tail + 52) if tail else -1
        check("usbq-walk: after the loop's head store: head 0 or the request, tail the request, its +52 0",
              n == 1 and head in (0, tail) and tail != 0 and nxt == 0,
              f"null branch {n}, head {head:08x} tail {tail:08x} +52 {nxt:08x}")
        os.remove(snap)
    else:
        check("usbq-walk: snapshot saved", False)
    # 2. then a brown-out: full recovery, the hello again
    uo = os.path.join(out, "frz-usbq.usb")
    if os.path.exists(uo):
        os.remove(uo)
    ex = ["--usb-host-gone", f"{at(2250)}:{at(3000)}", "--press", f"AMP@{at(4000)}"]
    txt, rows, n, snap = go("usbq", "700M", ex, env=dict(DTBOOT_USB_OUT=uo), load=base)
    g = lambda ms, a: rows.get(ms, {}).get(a, 0)   # noqa: E731
    rend = [g(ms + 500, RENDER) - g(ms, RENDER) for ms in (3500, 4000)]
    check("usbq: the append took 0026's usbq_link_null", n > 0, f"null branch {n}")
    check("usbq: after the host is back: UI renders, play steps, the key reaches the UI, transfers at stock's rate",
          min(rend) >= 9 and g(4500, STEP) - g(3500, STEP) >= 6 and g(4500, KEYS) > g(3500, KEYS) and
          g(4500, done) - g(3500, done) > 1000,
          f"renders/0.5 s {rend}, steps {g(4500, STEP) - g(3500, STEP)}, keys {g(3500, KEYS)}->{g(4500, KEYS)}, "
          f"transfers {g(4500, done) - g(3500, done)}")
    b = open(uo, "rb").read() if os.path.exists(uo) else b""
    hellos = len(re.findall(rb"\xf0\x7d\x52\x54\x35", b))
    check("usbq: the host link says hello again after the brown-out (the port-up hello)", hellos >= 1, f"{hellos} hellos")
    if os.path.exists(snap):
        pk = lambda a: int.from_bytes(peek(tag, snap, a), "big")   # noqa: E731
        head, tail = pk(0x402d7394), pk(0x402d7390)
        nxt = pk(tail + 52) if tail else 0
        check("usbq: the queue as stock leaves it (head and tail set, head the tail or the tail's +52)",
              head and tail and head in (tail, nxt), f"head {head:08x} tail {tail:08x} tail+52 {nxt:08x}")
        os.remove(snap)
    else:
        check("usbq: snapshot saved", False)
    os.remove(base)


def peek(tag, snap, addr):
    r = subprocess.run([os.path.join(EMU, "target/release/dtpeek"), snap, "mem", f"{addr:x}", "4"], cwd=EMU,
                       env=dict(os.environ, DTEMU_FW=f"fw/AR173_us_{tag}.syx"), capture_output=True, text=True, check=True)
    return bytes(int(x, 16) for line in r.stdout.splitlines() for x in line.split(":", 1)[1].split())


def t_mutex(tag):
    ev = ["--poke", "42f67a28=00000001", "--press", f"AMP@{at(4000)}", "--press", f"FLTR@{at(4300)}"]
    judge("mutex", run(tag, "mutex", 5000, ev), 3900)


TESTS = dict(restart=t_restart, stall=t_stall, partial=t_partial, gone=t_gone, usbq=t_usbq, mutex=t_mutex)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    global BASE
    tag, names = sys.argv[1], sys.argv[2:]
    BASE = json.load(open(os.path.join(EMU, "sections", f"us_{tag}.json")))["clock"]
    if names == ["all"]:
        names = list(TESTS)
    for n in names:
        print(f"== {n}", flush=True)
        TESTS[n](tag)
    print("ALL PASS" if not FAILS else f"FAILED: {len(FAILS)}: {', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
