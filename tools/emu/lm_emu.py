#!/usr/bin/env python3
"""Emulator tests of 0026's built-in load meter (lm; mods/0026-remote-ui/design.md "lm: the built-in load meter"): the
host's 5A 01 60 2 (on, a 3 s lease) / 5A 01 60 0 (off), the 0.5 s windows reported as 2D 01 60 <ver 2>, what they
measure, and that the meter costs nothing while it is off.

    .venv/bin/python tools/emu/lm_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Runs as us_emu.py does (a Sidecar host that
speaks; the Rytm's USB MIDI out read back). RYTM_EMU, RYTM_EMU_TIMING as skips_emu.py.
  boot     the base (meter never asked for): the three vectors hold stock's handlers, the wrappers' words are 0; stock's
           context switch starts with lm_svec's first instruction (move.w #0x2700,%sr).
  report   on, renewed: a 2D 01 60 every 0.5 s, 13 words: every block measured, the sum, the longest block and the
           longest gap between two blocks in range, the idle time, the UI ticks; the vectors hold the wrappers.
  lease    on once: reports for 3 s, then none; the vectors are stock's again.
  off      5A 01 60 0 ends the reports at once and puts the vectors back; neither message is answered.
  refuse   5A 01 60 1 (the test builds' report) and other modes are refused (2D 01 10 60 1); nothing starts.
  idle     the meter's idle share against the emulator's own count (executed against idle-skipped instructions).
  state    the flags: playing, the transport changed in the window, the panel used, the first window.
  vecbusy  another handler on vector 191: at the start, the meter refuses (flag 16), writes no vector and no wrapper
           runs; put there while the meter is on, no block is measured (flag 32), the wrappers go out and the other
           handler stays, through the lease's end. Renewed, the meter tries again after 5 s (and refuses: flag 16).
  long     the UI task blocked 35 s while on: the window that ends when it ticks again says long (flag 64), its time,
           block sum and idle words saturated (2^32 - 1), not wrapped; the next window is normal.
  null     the meter never changes the sound: skips_emu.py null's three windows with the meter off and on, the codec's
           16 channels compared (quiet windows: all 16 bit for bit; playing: channels 0..11, and 12..15 only where
           a timing control moves them too).
  cost     (named only; the timing emulator with its function probe) the audio interrupt with the meter off, with it
           on (stock's part, and the whole with the wrapper: the meter's cost a block), and the meter's own readings
           (mean and longest block) against the probe's, on the idle base and the busy projects A and B, stopped and
           playing. The longest block is compared over the same blocks: a twin run in which the meter starts 20 M
           into the timing run (past the cold start), the probe on the wrapper, the open window read at the end.
"""
import os
import re
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U         # noqa: E402
import skips_emu as S      # noqa: E402
from us_emu import Emu, elek_sym, ck   # noqa: E402

FIELDS = "seq flags win_t win_blk r_n r_sum r_max g_max idle sw_n ui_n ui_gap ui_own".split()
F_PLAY, F_CHG, F_PANEL, F_FIRST, F_VEC, F_NOBLK, F_LONG = 1, 2, 4, 8, 16, 32, 64
F_ICL_CAPS = 512   # the firmware has the I-cache lock for its OS (a test build of 0026: rui.c lm_close)
VEC_AUDIO, VEC_TRAP, VEC_SWI = 0x400002fc, 0x40000080, 0x40000334   # vectors 191, 32, 205 (RAM, below the image)
SW_ISR = 0x40000410        # stock's context switch
SW_FIRST = 0x46fc2700      # its first instruction, move.w #0x2700,%sr: lm_svec's own first (re/os data lm_sw_first)
T_ON = 30                  # M after a run's start: the first 5A 01 60 2 (the emulator's host has enumerated again)
WIN = 100                  # M: a window, 0.5 s
BLOCK_US = 2000.0 / 3
LM_OFF = dict(req=0, off=4, on=16, **{"in": 20}, seq=28, bad=40, starts=92, sent=96, msg=104)   # rui.c's lm (the fields peeked)


def msg(mode):
    return bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x60, mode, 0xf7])


def lease(length, first=T_ON, every=200):
    """5A 01 60 2 at `first` and every second after, to the run's end"""
    return [(t, "usb", msg(2)) for t in range(first, length, every)]


def decode(m):
    """a whole 2D 01 60 message -> dict (FIELDS), None when it is not a version 2 report of 13 words"""
    b = m[7:-1]
    if len(b) != 2 + 5 * len(FIELDS) or b[0] != 2 or b[1] != len(FIELDS):
        return None
    w = [(b[2 + 5 * i] << 28 | b[3 + 5 * i] << 21 | b[4 + 5 * i] << 14 | b[5 + 5 * i] << 7 | b[6 + 5 * i]) & 0xffffffff
         for i in range(b[1])]
    return dict(zip(FIELDS, w))


def reports(e):
    return [decode(m) for m in e.sent if len(m) > 7 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x60]


def acks(e):
    return [bytes(m[7:-1]) for m in e.sent if len(m) > 8 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x10 and m[7] == 0x60]


def us(d, c):
    """DTCN0 counts as us: the window's counts over its blocks give the clock (1500 blocks a second)"""
    return c * d["win_blk"] * BLOCK_US / d["win_t"] if d["win_t"] else 0.0


def summary(d):
    n = max(1, d["r_n"])
    return (f"seq {d['seq']} flags {d['flags']:02x} win {d['win_blk']} blk, measured {d['r_n']}, the interrupt "
            f"{us(d, d['r_sum']) / n:.1f} us a block ({100.0 * d['r_sum'] / d['win_t']:.1f} %), longest "
            f"{us(d, d['r_max']):.1f} us, longest gap {us(d, d['g_max']):.1f} us, idle {100.0 * d['idle'] / d['win_t']:.1f} %, "
            f"{d['sw_n']} switches, UI {d['ui_n']} ticks (gap {us(d, d['ui_gap']) / 1000:.1f} ms)")


def u32(e, snap, a):
    return int.from_bytes(e.peek(snap, a, 4), "big")


def lmf(e, snap, name):
    return u32(e, snap, elek_sym(e, "rytm-0026-remote-ui:lm") + LM_OFF[name])


def vectors(e, snap):
    return [u32(e, snap, a) for a in (VEC_AUDIO, VEC_TRAP, VEC_SWI)]


def stock_vectors():
    return [S.ISR, SW_ISR, SW_ISR]


def wrap_vectors(e):
    a, s = (elek_sym(e, "rytm-0026-remote-ui:" + n) for n in ("lm_avec", "lm_svec"))
    return [a, s, s]


def t_boot(e):
    """The base (meter never asked for): stock's vectors, the wrappers' words all 0."""
    v = vectors(e, e.snap)
    ck("boot: vectors 191, 32 and 205 hold stock's audio interrupt and context switch", v == stock_vectors(),
       " ".join(f"{x:08x}" for x in v))
    w = e.peek(e.snap, elek_sym(e, "rytm-0026-remote-ui:lmw"), 64)
    ck("boot: the wrappers' words are all 0 (they never ran)", not any(w), w.hex())
    ck("boot: the meter never started", lmf(e, e.snap, "starts") == 0 and lmf(e, e.snap, "on") == 0)
    ck("boot: stock's context switch starts with move.w #0x2700,%sr (lm_svec's first instruction stands for it)",
       u32(e, e.snap, SW_ISR) == SW_FIRST, f"{u32(e, e.snap, SW_ISR):08x}")
    s = e.run("lm-boot", 200, save=True)
    ck("boot: 1 s later the same (nothing asked)", vectors(e, s) == stock_vectors() and lmf(e, s, "starts") == 0 and
       not any(e.peek(s, elek_sym(e, "rytm-0026-remote-ui:lmw"), 64)) and not reports(e))


def window_checks(name, ds, hz_blk=None):
    """the checks every full window of an idle, stopped run passes"""
    full = [d for d in ds if not d["flags"] & F_FIRST]
    ck(f"{name}: full windows there", len(full) >= 2, len(full))
    ck(f"{name}: no window says the vectors were wrong or unmeasured", not any(d["flags"] & (F_VEC | F_NOBLK) for d in ds),
       [d["flags"] for d in ds])
    ck(f"{name}: each full window 750..830 audio blocks (it ends at a UI tick)",
       all(750 <= d["win_blk"] <= 830 for d in full), [d["win_blk"] for d in full])
    ck(f"{name}: every block measured (r_n = the window's blocks +-1)",
       all(abs(d["r_n"] - d["win_blk"]) <= 1 for d in full), [(d["r_n"], d["win_blk"]) for d in full])
    ck(f"{name}: the interrupt 5..97 % of the window; its longest at least the mean and under two blocks",
       all(5 < 100.0 * d["r_sum"] / d["win_t"] < 97 and d["r_sum"] / d["r_n"] <= d["r_max"] and
           us(d, d["r_max"]) < 2 * BLOCK_US for d in full),
       [(round(100.0 * d["r_sum"] / d["win_t"], 1), round(us(d, d["r_max"]), 1)) for d in full])
    ck(f"{name}: the longest gap between two blocks at least a block (667 us) and under two",
       all(BLOCK_US * 0.99 <= us(d, d["g_max"]) < 2 * BLOCK_US for d in full),
       [round(us(d, d["g_max"]), 1) for d in full])
    ck(f"{name}: the idle task's time above 0 and no more than the window less the interrupt",
       all(0 < d["idle"] <= d["win_t"] - d["r_sum"] for d in full),
       [(d["idle"], d["win_t"] - d["r_sum"]) for d in full])
    ck(f"{name}: context switches counted", all(d["sw_n"] > 10 for d in full), [d["sw_n"] for d in full])
    ck(f"{name}: the UI ticked 9..11 times a window, its longest gap 45..100 ms",
       all(9 <= d["ui_n"] <= 11 and 45000 < us(d, d["ui_gap"]) < 100000 for d in full),
       [(d["ui_n"], round(us(d, d["ui_gap"]) / 1000, 1)) for d in full])
    return full


def t_report(e):
    """On, renewed: a report every 0.5 s with every block measured; the vectors hold the wrappers."""
    n = 500
    s = e.run("lm-report", n, lease(n), save=True)
    ds = reports(e)
    for d in ds[:4]:
        print(f"    {summary(d) if d else d}")
    ck("report: 2D 01 60s came, each version 2 with 13 words", ds and all(ds), len(ds))
    if not ds or not all(ds):
        return
    ck("report: 4 or 5 windows in 2.35 s", 4 <= len(ds) <= 5, len(ds))
    ck("report: seq counts up from 0", [d["seq"] for d in ds] == list(range(len(ds))), [d["seq"] for d in ds])
    ck("report: only window 0 says first", [bool(d["flags"] & F_FIRST) for d in ds] == [True] + [False] * (len(ds) - 1))
    ck("report: stopped, nothing changed, no panel use", all(not d["flags"] & (F_PLAY | F_CHG | F_PANEL) for d in ds),
       [d["flags"] for d in ds])
    window_checks("report", ds)
    v = vectors(e, s)
    ck("report: while on, the three vectors hold the wrappers", v == wrap_vectors(e), " ".join(f"{x:08x}" for x in v))
    ck("report: no answer to a 5A 01 60 2", not acks(e), acks(e))
    ck("report: started once", lmf(e, s, "starts") == 1, lmf(e, s, "starts"))


def t_lease(e):
    """On once: reports for 3 s, then none; stock's vectors back."""
    s = e.run("lm-lease", T_ON + 600 + 160, [(T_ON, "usb", msg(2))], save=True)
    ds = reports(e)
    ck("lease: 5 or 6 windows in the 3 s lease, then none", all(ds) and 5 <= len(ds) <= 6, len(ds))
    ck("lease: the meter is off and the vectors are stock's again", lmf(e, s, "on") == 0 and lmf(e, s, "in") == 0 and
       vectors(e, s) == stock_vectors(), " ".join(f"{x:08x}" for x in vectors(e, s)))
    s2 = e.run("lm-lease-again", 300, [(T_ON, "usb", msg(2))], save=True, snap=s, start=e.clock + T_ON + 760)
    d2 = reports(e)
    ck("lease: asked again later, it reports again from seq 0", d2 and all(d2) and d2[0]["seq"] == 0 and
       d2[0]["flags"] & F_FIRST, [d and d["seq"] for d in d2])
    ck("lease: a second start", lmf(e, s2, "starts") == 2, lmf(e, s2, "starts"))


def t_off(e):
    """5A 01 60 0: no report after it, stock's vectors back at the next UI tick; never answered."""
    s = e.run("lm-off", T_ON + 400, [(T_ON, "usb", msg(2)), (T_ON + 240, "usb", msg(0))], save=True)
    ds = reports(e)
    ck("off: two windows before the off, none after it", all(ds) and len(ds) == 2, len(ds))
    ck("off: the vectors are stock's again", vectors(e, s) == stock_vectors() and lmf(e, s, "in") == 0)
    ck("off: no 2D 01 10 answer for either message", not acks(e), acks(e))


def t_refuse(e):
    """5A 01 60 1 and other modes: refused (2D 01 10 60 1), nothing starts."""
    s = e.run("lm-refuse", T_ON + 260, [(T_ON, "usb", msg(1)), (T_ON + 60, "usb", msg(3)),
                                        (T_ON + 120, "usb", bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x60, 0xf7]))],
              save=True)
    a = acks(e)
    ck("refuse: each of the three is refused (2D 01 10 60 1)", a == [bytes([0x60, 1])] * 3, [x.hex() for x in a])
    ck("refuse: no report, never started, stock's vectors", not reports(e) and lmf(e, s, "starts") == 0 and
       vectors(e, s) == stock_vectors())


def other_handler(e):
    """--poke arguments for another handler on vector 191: `jmp <stock's audio interrupt>` in lmw's two spare words
    (lmw+24, never written by the meter), and the vector pointed at it. Returns (pokes, its address)."""
    a = elek_sym(e, "rytm-0026-remote-ui:lmw") + 24
    isr = S.ISR
    words = {a: 0x4ef90000 | isr >> 16, a + 4: (isr & 0xffff) << 16 | 0x4e71}
    return [x for k, v in words.items() for x in ("--poke", f"{k:x}={v:08x}")] + ["--poke", f"{VEC_AUDIO:x}={a:08x}"], a


def wrappers_ran(e, snap):
    """lmw's slots, idle and switch words: anything a wrapper writes (lm_start sets t_prev and sw_t itself)"""
    b = elek_sym(e, "rytm-0026-remote-ui:lmw")
    return [u32(e, snap, b + o) for o in (8, 16, 20, 32, 36, 40, 44, 48, 52, 56, 60)]


def t_vecbusy(e):
    """Another handler on vector 191: refused at the start; put there while on: flag 32, the wrappers out, it stays."""
    pk, a = other_handler(e)
    # at the start: refused (flag 16), nothing written, no wrapper ran; the audio still runs (through the other one)
    n = T_ON + 400
    s = e.run("lm-vecbusy", n, lease(n), save=True, extra=pk)
    ds = reports(e)
    ck("vecbusy: reports come, each says the vectors are not stock's (flag 16), none measured a block",
       ds and all(ds) and all(d["flags"] & F_VEC and d["r_n"] == 0 for d in ds),
       [(d["flags"], d["r_n"]) for d in ds if d])
    ck("vecbusy: the audio ran on (each full window 750.. blocks)", ds and all(d["win_blk"] >= 750 for d in ds[1:] if d),
       [d["win_blk"] for d in ds if d])
    v = vectors(e, s)
    ck("vecbusy: vector 191 still holds the other handler, 32 and 205 stock's (the meter wrote none)",
       v == [a, SW_ISR, SW_ISR], " ".join(f"{x:08x}" for x in v))
    ck("vecbusy: no wrapper ran (lmw's slots, idle and switch words all 0)", not any(wrappers_ran(e, s)),
       wrappers_ran(e, s))
    # put there while on, the lease then lapses: one window with no block (flag 32), the wrappers out at once (switch
    # vectors stock's again), the other handler left in place, through the lease's end
    on = e.run("lm-vecbusy-on", T_ON + 300, lease(T_ON + 300), save=True)
    ck("vecbusy: on: the wrappers in", vectors(e, on) == wrap_vectors(e))
    c = e.clock + T_ON + 300
    s2 = e.run("lm-vecbusy-lapse", 800, save=True, snap=on, start=c, extra=pk)
    ds = [d for d in reports(e) if d]
    ck("vecbusy: a window with no block measured says so (flag 32), then the lease ends",
       any(d["flags"] & F_NOBLK for d in ds) and lmf(e, s2, "on") == 0, [d["flags"] for d in ds])
    v = vectors(e, s2)
    ck("vecbusy: the other handler stays on 191; 32 and 205 hold stock's again", v == [a, SW_ISR, SW_ISR],
       " ".join(f"{x:08x}" for x in v))
    # renewed through it: the meter tries again 5 s after a refusal (not sticky); the other handler
    # is still there, so the new start refuses (flag 16) and writes nothing
    s3 = e.run("lm-vecbusy-retry", 1800, lease(1800, first=10), save=True, snap=on, start=c, extra=pk)
    ds = [d for d in reports(e) if d]
    fl = [d["flags"] for d in ds]
    print(f"    renewed: flags by window {[f'{x:02x}' for x in fl]}")
    i = next((k for k, d in enumerate(ds) if d["flags"] & F_NOBLK), None)
    ck("vecbusy: renewed: windows with no block (flag 32) first", i is not None, fl)
    later = ds[i + 1:] if i is not None else []
    ck("vecbusy: renewed: the meter started again (seq 0, first) and refused (flag 16), 5..6 s after flag 32",
       any(d["seq"] == 0 and d["flags"] & F_FIRST and d["flags"] & F_VEC for d in later) and
       lmf(e, s3, "starts") >= 2, [(d["seq"], d["flags"]) for d in later])
    ck("vecbusy: renewed: no retry sooner than 5 s (the flag-32 windows before it: at least 8)",
       i is not None and sum(1 for d in ds[i:] if d["flags"] & F_NOBLK) >= 8, fl)
    ck("vecbusy: renewed: the other handler still on 191, 32 and 205 stock's", vectors(e, s3) == [a, SW_ISR, SW_ISR],
       " ".join(f"{x:08x}" for x in vectors(e, s3)))


def t_long(e):
    """The UI task blocked 35 s while on: the next window says long (flag 64), its count words saturated."""
    fp = elek_sym(e, "rytm-0026-remote-ui:fp") + 20
    lm = elek_sym(e, "rytm-0026-remote-ui:lm")
    on = e.run("lm-long-on", T_ON + 300, lease(T_ON + 300), save=True)
    seq = lmf(e, on, "seq")
    c = e.clock + T_ON + 300
    blocked = e.run("lm-long-blocked", 7000, save=True, snap=on, start=c, extra=["--poke", f"{fp:x}=00000002"])
    ck("long: blocked: no report while the UI task did not tick", not reports(e) and lmf(e, blocked, "seq") == seq,
       lmf(e, blocked, "seq"))
    c += 7000
    # one UI tick after it: the window closes and its report is built (and sent, which the emulator's host, just
    # restarted from the snapshot, does not read back yet: the report is read from lm's message buffer)
    a = e.run("lm-long-after", 2, save=True, snap=blocked, start=c, extra=["--poke", f"{fp:x}=00000000"])
    d = decode(bytes(e.peek(a, lm + LM_OFF["msg"], 10 + 5 * len(FIELDS))))
    if d:
        print(f"    seq {d['seq']} flags {d['flags']:02x} win_t {d['win_t']:08x} blk {d['win_blk']} r_sum {d['r_sum']:08x} "
              f"idle {d['idle']:08x} ui_gap {d['ui_gap']:08x}")
    ck("long: the window that ends at the first tick after it is closed and sent (seq + 1)",
       lmf(e, a, "seq") == seq + 1 and lmf(e, a, "sent") > lmf(e, blocked, "sent") and d and d["seq"] == seq,
       (lmf(e, a, "seq"), d and d["seq"]))
    ck("long: it says long (flag 64), over 52000 blocks", d and d["flags"] & F_LONG and d["win_blk"] > 52000, d)
    ck("long: its time, block sum, idle and UI gap saturated (ffffffff), not wrapped",
       d and d["win_t"] == d["r_sum"] == d["idle"] == d["ui_gap"] == 0xffffffff, d)
    e.run("lm-long-next", 600, lease(600, first=T_ON), save=True, snap=a, start=c + 2)
    ds = [x for x in reports(e) if x]
    ck("long: the windows after it are normal (no flag 64, 750..830 blocks)",
       len(ds) >= 2 and all(not x["flags"] & F_LONG and 750 <= x["win_blk"] <= 830 for x in ds),
       [(x["seq"], x["flags"], x["win_blk"]) for x in ds])
    # (the 35 s with the UI task blocked let 0026's link go quiet for the stand-in host: that is the stall's, not
    # the meter's; the runs' own "a Sidecar host throughout" checks are left out here)
    U.fails[:] = [f for f in U.fails if not (f.startswith("lm-long-") and "a Sidecar host throughout" in f)]


def executed(log):
    m = re.search(r"(\d+) instructions \((\d+) executed", log)
    return (int(m.group(1)), int(m.group(2))) if m else None


def t_idle(e):
    """The meter's idle share against the emulator's own count over the same 2 s (within 2 points)."""
    ev = lease(700)
    e.run("lm-idle-a", T_ON + 2 * WIN, ev)
    xa = executed(e.log)
    e.run("lm-idle-b", T_ON + 6 * WIN + 30, ev)
    xb = executed(e.log)
    ds = [d for d in reports(e) if d]
    ck("idle: both runs counted", xa and xb and len(ds) >= 6, len(ds))
    if not (xa and xb and len(ds) >= 6):
        return
    emu_idle = 100.0 * (1 - (xb[1] - xa[1]) / (xb[0] - xa[0]))
    mid = [d for d in ds if 2 <= d["seq"] <= 5]
    lm_idle = sum(100.0 * d["idle"] / d["win_t"] for d in mid) / len(mid)
    print(f"    emulator idle {emu_idle:.2f} %, meter idle {lm_idle:.2f} % ({len(mid)} windows)")
    ck("idle: the meter's idle within 2 points of the emulator's", abs(lm_idle - emu_idle) < 2,
       (round(emu_idle, 2), round(lm_idle, 2)))


def t_state(e):
    """The flags: the transport's change and playing, the panel's use."""
    n = 760
    e.run("lm-state", n, lease(n) + [(T_ON + WIN + 40, "press", "PLAY"), (T_ON + 4 * WIN + 40, "press", "FLTR"),
                                     (T_ON + 6 * WIN + 40, "press", "STOP")])
    ds = reports(e)
    ck("state: 7 windows", all(ds) and len(ds) >= 7, len(ds))
    if not all(ds) or len(ds) < 7:
        return
    lock = elek_sym(e, "rytm-0026-remote-ui:icl_info") is not None   # a build with the I-cache lock (its table: 1.74)
    ck(f"state: bit 9 (512, the firmware has the I-cache lock) in {'every' if lock else 'no'} window of this build "
       f"({'with' if lock else 'without'} the lock)", all(bool(d["flags"] & F_ICL_CAPS) == lock for d in ds),
       [f"{d['flags']:03x}" for d in ds])
    fl = [d["flags"] & ~F_ICL_CAPS for d in ds[:7]]   # (bit 9 checked above; the rest as before the lock)
    print(f"    flags by window: {[f'{x:02x}' for x in fl]}")
    ck("state: window 0 first, stopped", fl[0] == F_FIRST, f"{fl[0]:02x}")
    ck("state: PLAY's window says changed, playing and panel", fl[1] == F_PLAY | F_CHG | F_PANEL, f"{fl[1]:02x}")
    ck("state: the next two say playing only", fl[2] == F_PLAY and fl[3] == F_PLAY, f"{fl[2]:02x} {fl[3]:02x}")
    ck("state: a page key's window says playing and panel", fl[4] == F_PLAY | F_PANEL, f"{fl[4]:02x}")
    ck("state: then playing only", fl[5] == F_PLAY, f"{fl[5]:02x}")
    ck("state: STOP's window says changed, stopped and panel", fl[6] == F_CHG | F_PANEL, f"{fl[6]:02x}")


def t_null(e):
    """The codec's 16 channels with the meter on against off: quiet windows bit for bit, playing 0..11 (12..15 as timing moves them)."""
    import lag_emu as L
    card = os.path.join(e.tmp, "lm-null.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    burn = ["--poke", f"{S.fxin_word():x}=46584931"]   # skips null's timing control: 0030's FX-in switch on
    rs = e.run("lm-rs", 230, [(10, "press", "RS")], save=True, card=card)
    ev, t = S.project(100, {3, 4}, {0, 1, 2})
    play = e.run("lm-A", t, ev, save=True, card=card, extra=L.sample_pokes())
    tp = e.clock + t
    stop = e.run("lm-A-stop", 400, [(10, "press", "STOP")], save=True, snap=play, start=tp, card=card)
    for name, snap, st, evs, quiet in (("base-rs", rs, e.clock + 230, S.UI_EVENTS, True),
                                      ("A-stop", stop, tp + 400, S.UI_EVENTS, True),
                                      ("A-play", play, tp, S.PLAY_EVENTS, False)):
        def go(mode, at_cut):
            wav = os.path.join(e.tmp, f"lm-{name}-{mode}.wav")
            more = lease(S.NULL_W, first=5) if mode == "on" else []
            end = e.run(f"lm-{name}-{mode}", S.NULL_W, list(evs) + more, save=True, snap=snap, start=st, card=card,
                        extra=(burn if mode == "timing" else []) + ["--wav", wav], at_cut=at_cut)
            return S.wav_data(wav), [d for d in reports(e) if d], end
        res = U.aligned(e, ("off", "on", "timing"), go)
        for mode, (_, ds, end) in res.items():
            if mode == "on":
                ck(f"null {name}: the meter ran through the window (3 or 4 reports, every block measured, wrappers in)",
                   3 <= len(ds) <= 4 and all(abs(d["r_n"] - d["win_blk"]) <= 1 for d in ds[1:]) and
                   vectors(e, end) == wrap_vectors(e), [(d["r_n"], d["win_blk"]) for d in ds])
            else:
                ck(f"null {name}: no meter in the {mode} run", not ds and lmf(e, end, "starts") == 0)
        a, b, c = (res[m][0] for m in ("on", "off", "timing"))
        ck(f"null {name}: three outputs of the same length", len(a) == len(b) == len(c) > 0, f"{len(a)} {len(b)} {len(c)}")
        nz = [sum(1 for i in range(ch, len(b) // 2, 16) if b[2 * i:2 * i + 2] != b"\0\0") for ch in range(16)]
        ck(f"null {name}: the window sounds (the FX return, channels 14/15, not all 0)", nz[14] and nz[15], str(nz))
        dch, dn = S.wav_diff(a, b)
        tch, tn = S.wav_diff(c, b)
        print(f"    {name}: meter on vs off: {dn} words differ in channels {dch}; timing control vs off: {tn} in {tch}")
        if quiet:
            ck(f"null {name}: quiet window: the timing control is bit-identical to the reference", not tch, str(tch))
            ck(f"null {name}: the output with the meter on is the output with it off, all 16 channels, bit for bit",
               not dch, f"{dn} words in channels {dch}")
        else:
            ck(f"null {name}: channels 0..11 with the meter on are those with it off, bit for bit",
               set(dch) <= S.TIMING_CHANNELS, f"{dn} words in channels {dch}")
            ck(f"null {name}: where channels 12..15 differ, the timing control moves them too (and nothing else)",
               not dch or (tch and set(tch) <= S.TIMING_CHANNELS), f"on vs off {dch}, timing control {tn} words in {tch}")


# ---- cost: the timing emulator (cycle model). COST_ON: the most the meter may add to a block while it is on.
COST_ON = 4.0     # us a block
READ_TOL = 2.5    # us: the meter's block against the probe's whole (the wrapper's 18 instructions after its second read)
PRE = 60          # M: the stretch before a measured window in which the meter is switched on (or, the twin, is not)


def probe(e, shim, name, snap, clock, fn, end, on, **kw):
    """One 2 s run in the timing emulator -> the probe's {us (a call), ins, calls, max_us, busy} and the meter's
    windows (on: the lease kept up through the run)."""
    r = S.trun(e, shim, name, S.COST_W, lease(S.COST_W, first=20, every=60) if on else [], fn=fn, end=end, snap=snap,
               start=clock, **kw)
    m = re.search(r"timing: fn \w+: .*max (\d+) cycles", e.log)
    r["max_us"] = int(m.group(1)) / 264.0 if m else None
    # (window 0 began in the instruction emulator, before the snapshot: its clock is not this run's)
    r["all"] = [d for d in reports(e) if d]
    r["win"] = [d for d in r["all"] if d["seq"] > 0]
    return r


def slot_now(e, snap):
    """the meter's open window at a run's end (lmw.cur, the slot the audio wrapper writes): (r_max, r_n) in DTCN0
    counts, not reported yet"""
    lmw = elek_sym(e, "rytm-0026-remote-ui:lmw")
    b = e.peek(snap, e.u32(snap, lmw), 16)
    return int.from_bytes(b[4:8], "big"), int.from_bytes(b[12:16], "big")


def t_cost(e):
    """The audio interrupt with the meter off and on (the cycle model), and the meter's readings against the probe's."""
    shim = S.cost_shim(e)
    avec = elek_sym(e, "rytm-0026-remote-ui:lm_avec")
    rte = elek_sym(e, "rytm-0026-remote-ui:lm_svec") - 2          # lm_aexit's rte, the wrapped interrupt's last instruction
    states = [("idle", st, snap, c) for st, snap, c, _ in S.idle_states(e)]
    for proj in ("A", "B"):
        states += [(proj, st, snap, c) for st, snap, c in S.level_states(e, proj)]
    print("    state: off = the interrupt, meter off | on = stock's part, meter on | whole = with the wrapper | "
          "meter = its own reading (mean, longest; the probe's longest)")
    for proj, st, snap, c in states:
        n = f"lm-cost-{proj}-{st}"
        # twins: the same PRE M from the state, the meter switched on in one (it is on, its first window open, when
        # the measured 2 s begin, so every probed block has the wrapper), never asked for in the other
        s_off = e.run(n + "-pre-off", PRE, save=True, snap=snap, start=c)
        s_on = e.run(n + "-pre-on", PRE, [(20, "usb", msg(2))], save=True, snap=snap, start=c)
        ck(f"cost {proj} {st}: the twin snapshots: the meter on in one (wrappers in), never started in the other",
           vectors(e, s_on) == wrap_vectors(e) and vectors(e, s_off) == stock_vectors() and lmf(e, s_off, "starts") == 0)
        off = probe(e, shim, n + "-off", s_off, c + PRE, S.ISR, S.ISR_END, False)
        on = probe(e, shim, n + "-on", s_on, c + PRE, S.ISR, S.ISR_END, True)
        whole = probe(e, shim, n + "-whole", s_on, c + PRE, avec, rte, True)
        w = whole["win"]
        ok = None not in (off.get("us"), on.get("us"), whole.get("us")) and len(w) >= 2
        ck(f"cost {proj} {st}: all three runs measured, the meter reported", ok,
           f"{off.get('us')} {on.get('us')} {whole.get('us')} {len(w)}")
        ck(f"cost {proj} {st}: the meter-off run has no report", not off["win"], len(off["win"]))
        if not ok:
            continue
        # The timing emulator's probe counts the instructions of a call still open when the run ends, but not the call
        # (the timing emulator's Probe::step): a run that ends after stock's part's end but before the wrapper's rte has one
        # call fewer in "whole" than in "on" and "off", and that call's instructions in its count (seen on a plain build,
        # idle playing: 2999 of 3000 calls, 50.5 instructions a block for the wrapper by the per-call means). So the
        # calls may be one fewer, and the wrapper's instructions are taken from the runs' totals, which carry the same
        # open call either way.
        ck(f"cost {proj} {st}: every block of the run went through the wrapper (the probe's calls = the meter's blocks +-80;"
           " one fewer when the run ended inside the wrapper's tail)",
           off["calls"] - 1 <= whole["calls"] <= off["calls"] and all(abs(d["r_n"] - d["win_blk"]) <= 1 for d in w),
           f"{whole['calls']} / {off['calls']} calls")
        wrap_ins = (whole["ins"] * whole["calls"] - on["ins"] * on["calls"]) / on["calls"]
        mean = sum(us(d, d["r_sum"]) for d in w) / sum(d["r_n"] for d in w)
        worst = max(us(d, d["r_max"]) for d in w)
        gap = max(us(d, d["g_max"]) for d in w)
        idle = sum(100.0 * d["idle"] / d["win_t"] for d in w) / len(w)
        print(f"    {proj} {st}: off {off['us']:.2f} us ({off['ins']:.1f} instr, busy {off['busy']:.2f} %) | on "
              f"{on['us']:.2f} us ({on['ins']:.1f} instr) | whole {whole['us']:.2f} us ({whole['ins']:.1f} instr, busy "
              f"{whole['busy']:.2f} %): +{whole['us'] - off['us']:.2f} us a block | meter {mean:.2f} us, longest "
              f"{worst:.1f} (probe {whole['max_us']:.1f}), longest gap {gap:.1f} us, idle {idle:.1f} % (model: "
              f"{100.0 - whole['busy']:.1f} %)")
        # (+-5: the interrupts that nest in it fall differently from run to run; the wrapper's own are counted below)
        ck(f"cost {proj} {st}: stock's part runs the same instructions with the meter on (+-5 of about 60000 a block)",
           abs(on["ins"] - off["ins"]) <= 5, f"{off['ins']} / {on['ins']}")
        ck(f"cost {proj} {st}: the wrapper adds at most 34 instructions a block (the runs' totals)", wrap_ins <= 34,
           f"{wrap_ins:.1f} (by the per-call means {whole['ins'] - on['ins']:.1f})")
        ck(f"cost {proj} {st}: the meter on costs at most {COST_ON} us a block", whole["us"] - off["us"] <= COST_ON,
           f"{whole['us'] - off['us']:.2f}")
        ck(f"cost {proj} {st}: the meter's mean block within {READ_TOL} us of the probe's (the whole interrupt)",
           abs(mean - whole["us"]) <= READ_TOL, f"meter {mean:.2f}, probe {whole['us']:.2f}")
        # (the probe's longest is over the whole 2 s, the meter's over the windows reported in it: the cold start's
        # first blocks and the unreported tail are the probe's alone, so the meter's may be lower, never higher)
        ck(f"cost {proj} {st}: the meter's longest block (reported windows) at most the probe's longest (whole run) + 0.5 us",
           whole["max_us"] is not None and worst <= whole["max_us"] + 0.5, f"meter {worst:.2f}, probe {whole['max_us']:.2f}")
        # the longest block over the same blocks (a case the first version missed): a third twin from the never-started
        # snapshot, the meter switched on 20 M into the timing run (after the cold start's refills), the probe on the
        # wrapper (lm_avec to lm_aexit's rte), so it times exactly the blocks the meter measures: every reported window
        # (window 0 too: its whole span is this run's) and the open one at the end (read from lmw.cur)
        late = probe(e, shim, n + "-late", s_off, c + PRE, avec, rte, True, save=True)
        lw = late["all"]
        ck(f"cost {proj} {st}: the late twin measured, window 0 and later reported",
           late.get("snap") and late.get("calls") and late.get("max_us") is not None and len(lw) >= 2 and
           lw[0]["seq"] == 0 and lw[0]["flags"] & F_FIRST, f"{late.get('calls')} {late.get('max_us')} {len(lw)}")
        if not (late.get("snap") and late.get("calls") and late.get("max_us") is not None and lw):
            continue
        t_max, t_n = slot_now(e, late["snap"])
        k = sum(d["win_blk"] * BLOCK_US for d in lw) / sum(d["win_t"] for d in lw)   # us a DTCN0 count
        same = max([us(d, d["r_max"]) for d in lw] + [t_max * k])
        n_m = sum(d["r_n"] for d in lw) + t_n
        print(f"    {proj} {st}, the same blocks: meter {n_m} blocks, longest {same:.2f} us | probe {late['calls']} "
              f"calls, longest {late['max_us']:.2f} us")
        ck(f"cost {proj} {st}: the late twin's probe timed exactly the meter's blocks (+-1, a block in flight at the end)",
           abs(late["calls"] - n_m) <= 1, f"probe {late['calls']}, meter {n_m}")
        ck(f"cost {proj} {st}: over the same blocks the meter's longest at most the probe's + 0.5 us, and at least the "
           f"probe's - {READ_TOL} us", late["max_us"] - READ_TOL <= same <= late["max_us"] + 0.5,
           f"meter {same:.2f}, probe {late['max_us']:.2f}")
        ck(f"cost {proj} {st}: the longest gap between blocks within 20 us of a block (667 us): no block was late",
           abs(gap - BLOCK_US) <= 20, f"{gap:.1f}")
        ck(f"cost {proj} {st}: the meter's idle within 1.5 points of the model's (100 - busy)",
           abs(idle - (100.0 - whole["busy"])) <= 1.5, f"meter {idle:.2f}, model {100.0 - whole['busy']:.2f}")


TESTS = {"boot": t_boot, "report": t_report, "lease": t_lease, "off": t_off, "refuse": t_refuse, "idle": t_idle,
         "state": t_state, "vecbusy": t_vecbusy, "long": t_long, "null": t_null}
NAMED = {"cost": t_cost}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS and t not in NAMED for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS) + "\nnamed only: " + " ".join(NAMED))
    e = Emu(sys.argv[1])
    have = all(elek_sym(e, "rytm-0026-remote-ui:" + n) for n in ("lm", "lmw", "lm_avec", "lm_aexit", "lm_svec"))
    ck("the build has the load meter (0026's lm, lmw, lm_avec, lm_aexit, lm_svec)", have)
    if not have:
        names = []
    for t in names:
        f = TESTS.get(t) or NAMED[t]
        print(f"-- {t}: {f.__doc__.splitlines()[0]}")
        try:
            f(e)
        except S.NoTiming as x:
            print(f"    {t}: not run: no usable timing emulator ({x})")
    print(f"\n{'ALL PASS' if not U.fails else 'FAILED: ' + ', '.join(U.fails)}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
