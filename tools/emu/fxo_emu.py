#!/usr/bin/env python3
"""Emulator tests of 0026's FX report (fxo; mods/0026-remote-ui/design.md "fxo: the FX report"): while FX OFFLOAD is on
the Rytm reports, from the UI task at about 20 Hz, the FX track's delay and reverb words, the FX level, the per-track
sends and the tempo (2D 01 6E); the switch is 5A 01 6D <0 off | 1 on | 4 state>, answered 2D 01 6D; hello caps3 bit 3.

    .venv/bin/python tools/emu/fxo_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Runs as sw_emu.py does (a Sidecar host that
speaks; the Rytm's USB MIDI out read back, each message stamped with the status line it appeared in: --every 5M).
The words are the modulated per-track array the stock FX stage reads (0x8000f7a8 + 84 t + 2 w, track 12 the FX track;
the stage reads words 9..26 and the level word 0x8000f7a4 from it): a test makes values by poking the array's source
(the trig array, 0x8000e5b0 + 84 t + 2 w; the level at 0x8000e5ac), as a test cannot poke the array itself (it is
rebuilt every audio block).
  caps      the hello is 13 bytes: caps 127, caps2 63, layout 2, caps3 25 (the slot read's bit 0, this report's bit 3,
            the FX gate's bit 4); a re-hello the same; an old reader reads 127 and 63.
  off       no 5A 6D: no report in 3 s stopped and 3 s playing, the state byte 0; the state command answered (mode 0,
            gate 0, six counters 0; 47 bytes with the gate's six after them), also while playing.
  on        ON while stopped: the state answer comes before the first report, which follows within 3 UI ticks; every
            report is 124 bytes, all data bytes under 0x80, version 1, the sequence counting up by one; nothing
            changing: about one a second.
  rate      playing, a delay word changing every UI tick: about 20 reports a second.
  fields    playing: every FX word 9..26, the level word and DEL / REV / PAN of the 12 tracks poked to distinct values in the
            array's source: the report holds exactly the array's words (bits 1..14), the tempo is SQ_TEMPO.
  fieldsk   stopped: the same values poked into the live kit: the report holds exactly those (the array is not its source).
  knob      stopped, the FX page's knob A (TIM) and a reverb CC (RDEC): the report shows each value at once (the live kit takes
            it before the array's glide ends) and ends on the array's value.
  kit       a pattern on another kit, stopped: the report holds the live kit's words at once, while the array keeps the old
            kit's until the FX track's first trig; from PLAY on every report holds the new kit's words.
  kitload   KIT menu > LOAD KIT, stopped: the same, before PLAY.
  tempo     TEMPO + UP: the report's tempo moves with SQ_TEMPO within 3 ticks.
  lock      a p-lock on TIM (FX track step 1) with FX OFFLOAD on before PLAY: its value reported within 3 ticks of the
            array and the base value after the step.
  playing   ON / OFF refused while playing or paused (2D 10 6D 02, state unchanged, counted), the state command always
            answered; with the mode on the reports keep coming while playing, flags bit 0 set. With the FX gate (the
            hello's caps3 bit 4) the report alone is mode 2, refused from mode 0 while playing, and the OFF is taken.
  bad       5A 6D with no mode, mode 3, 5, 0x7f, with three bytes and (a build without the gate) mode 2: refused
            (2D 10 6D 01), state unchanged, mode off or on.
  drop      the port drops (--usb-host-gone) with the mode on: nothing sent while it is down, the mode kept (also
            after a drop longer than the quiet's 10 s), reports back at once after the new hello (a full one), no quiet clear.
  quiet     the mode on, the port dropped and the link back with a host that says nothing for 10 s (quiet): the mode
            cleared (counted) and no report after it; a host message wakes the link and the state says so.
  oldhost   the Sidecar engine core (RYTM_TEENSY: sim/rui_link.py, core/build/libcore.dylib) as the host, the mode
            poked on: it takes the report as an unknown message (stats bad 0).
  ceil      the real ceiling: the ring's fill poked in a continued run: the report goes at the ceiling (fill + 124 = 2264, the
            first tick's other message allowed for) and is deferred (counted, then sent) one byte above it and at 3000, while
            another sender's message still goes.
  ring      a ring with no room (fxo.tbusy), stock pattern dumps back to back and a slot pull among reports: a report
            is deferred, never queued (no burst after it), whole, the sequence contiguous, the pull answered on time.
  null      the codec's 16 channels with the report on equal those with it off (quiet windows all channels, playing 0..11):
            each history taken once with the mode off, each window run twice from its snapshot (off; on at its start). The
            report alone: mode 2 on a build whose hello has the FX gate's caps3 bit 4 (mode 1 there stops the Rytm's FX),
            else 1.
  stopscene stopped, a scene lock on DEL and RVOL, the kit's words not the array's: the report carries the scene's values
            (stage D replaces the word), a word with no source the kit's (kit + (effective - smoother state), a
            scene-locked word the effective word).
  stopperf  stopped, PERF routes on TIM (kit = array) and DVOL (kit != array), macro up: kit + the offset; down: the kit's.
  stoplfo   an LFO on RDEC, stopped: the reports follow the effective word, about 20 a second, none deferred. The band
            is the effective word's range over the report's two ticks (sampled every 2 M), widened by half the largest
            step between neighbouring samples (the triangle turns between two samples) + 0x10, at least 0x40.
  stopband  (no run) stoplfo's band on dumped rows (tools/emu/fixtures/stoplfo-rows.json) whose report caught the turn
            between two samples: it passes; 0x200 under it fails; the band's edge is exact.
  stopkit   a pattern on another kit with a scene lock (RDEC) and a PERF route (TIM): before PLAY the report is the value
            the stage hears after PLAY (TIM 5b00, RDEC 6a00); after PLAY the same, no step.
  stopknob  knob A up and a CC down while stopped: the report never moves against the turn.
  stopstop  PLAY with a scene lock and a PERF macro on, then STOP: no step in the report at STOP.
  stopclamp kit + offset over 0x7fff -> 7ffe, under 0 -> 0; the known limit (an offset saturated on the old kit's word).
  stoppm    the host's pm OFFSET added to the kit word; an OVERRIDE (the array fresh) the stage's word.
  stoptorn  an audio block between the effective word's and the state's loads (a break there, both poked a glide step on):
            the report built in that tick has no step against the glide.
  cost      (named only; the timing emulator with its function probe, else "SKIP" and exit 2) the audio interrupt's
            instructions a call equal with the mode off, on (the report alone, as null) and (FXO_BASE=TAG2) on the build
            before the report; the UI task's fxo_tick time with the mode on, stopped and playing project A.
  nopatch   (named only, no run; FXO_BASE=TAG2 is required) the build's patches and detours, and the patched main OS, equal
            those of TAG2, the build before the change: the report adds no patch site and no claim.
"""
import json
import os
import re
import socket
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U         # noqa: E402
import sfx_emu as X        # noqa: E402
import skips_emu as S      # noqa: E402
import sw_emu as W         # noqa: E402
from us_emu import Emu, elek_sym, ck   # noqa: E402

TICK = 10                  # M between UI ticks (50 ms)
UI_MEAN_US = 100           # fxo_tick's mean time with the mode on (a UI tick is 50 ms)
UI_MAX_US = 500            # its longest call no audio block ran inside
HB = 20 * TICK             # M between heartbeats (1 s)
ARR = 0x8000f7a8           # the modulated words: + 84 t + 2 w
FXA = ARR + 84 * 12
FXO_LK_TIM = 1866 + 2 * 9    # the live kit's FX track word 9 (TIM): where the report reads it while stopped
TRIGA = 0x8000e5b0         # the trig array they are rebuilt from, the same layout
LEV = 0x8000f7a4           # the FX level word (the stage reads it), rebuilt from LEV_SRC
LEV_SRC = 0x8000e5ac
TX_LEVEL = 0x413db258        # the USB MIDI ring's fill (bytes) and the stock dump flag (1.73's addresses, as the sources)
TX_SYSEX = 0x413db244
FXO_CEIL = 2264
TEMPO = 0x40287c9c         # SQ_TEMPO, 1/120 BPM (1.73's address as everywhere in the sources; the port makes it 1.74's)
FXO = dict(req=0, cmd=4, mode=12, owe=16, valid=60, ons=24, offs=28, refused=32, qclears=36, sent=40, deferred=44, tbusy=56,
           t_sum=308, t_max=312, t_calls=316, t_all=320, t_maxall=324)
ON = bytes.fromhex("f07d52545a016d01f7")
OFF = bytes.fromhex("f07d52545a016d00f7")
STATE = bytes.fromhex("f07d52545a016d04f7")
REHELLO = bytes.fromhex("f07d52543c0101f7")
FXCC = dict(TIM=16, X=17, WID=18, FDB=19, DHPF=20, DLPF=21, DREV=22, DVOL=23, DOV=72, DROUTE=76,
            PRE=24, RDEC=25, RFRQ=26, GAI=27, RHPF=28, RLPF=29, RVOL=31, RROUTE=77)


def op(*b):
    return bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x6d] + list(b) + [0xf7])


FEED = 2 * HB              # M between a live host's state asks while the Rytm's mode may be 1 (2 s)


def feed(t0, t1, every=FEED):
    """a live host's state asks (5A 01 6D 04) every 2 s from t0 up to t1 M: what keeps FX OFFLOAD fed on a build with the FX
    gate, whose mode 1 clears itself 10 s after the last FX request. For a test that holds mode 1 that long; each ask is
    answered (2D 01 6D), so a test that counts answers counts these too."""
    return [(t, "usb", STATE) for t in range(int(t0), int(t1), every)]


HOST_AT = 130              # M after a run's start: a test's first 6D, after the base link's first hello (about 110 M: the UI
                           # tick at port_ticks 10). fxo_run drops a request with no hello out, so a 6D at 100 M was taken or
                           # dropped, depending on the UI tick's phase in the base snapshot


def hello_before(stamped, at=HOST_AT):
    """the run's port-up hello came before the test's first 6D (else that 6D is dropped by design: no hello out)"""
    h = [c for c, m in stamped if len(m) > 4 and m[4] == 0x35]
    return bool(h) and h[0] is not None and h[0] < at, h[:1]


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "big")


def w16(e, snap, a):
    return int.from_bytes(e.peek(snap, a, 2), "big")


def midi(e, at, hexmsg, start=None):
    """a DIN MIDI message at `at` M after the run's start (--midi takes instructions)"""
    return ["--midi", f"{hexmsg}@{int(round(((e.clock if start is None else start) + at) * 1e6))}"]


def fxcc(name, v):
    return "bc%02x%02x" % (FXCC[name], v)


def run(e, name, length, ev=(), peek=(), every=5, extra=(), snap=None, start=None, card=None, host=True, at_cut=False):
    """e.run with a status line every `every` M: -> (snapshot, rows, stamped). rows: [(M since the run's start,
    [the u32 at each address in peek])]; stamped: [(M since the start, message)] of the Rytm's USB MIDI out, each at the
    status line that first counted it (so to within `every`)."""
    st = e.clock if start is None else start
    s = e.run(name, length, ev, save=True, snap=snap, start=start, card=card, host=host, at_cut=at_cut,
              extra=["--every", f"{every}M"] + list(extra),
              env={"DTBOOT_PEEK": ",".join("%x" % a for a in (list(peek) or [TRIGA]))})
    rows, marks, clk = [], [], None
    for line in e.log.splitlines():
        m = re.match(r"^\s*(\d+)M pc=", line)
        if m:
            clk = int(m.group(1))
        m = re.match(r"^\s*peek (.*) usb_midi_out=(\d+)", line)
        if m and clk is not None:
            rows.append((clk - st, [int(x.split("=")[1], 16) for x in m.group(1).split()]))
            marks.append((clk - st, int(m.group(2))))
    dump = open(os.path.join(e.tmp, f"{name}.usb"), "rb").read() if os.path.exists(os.path.join(e.tmp, f"{name}.usb")) else b""
    stamped, pos = [], 0
    for msg in U.sysex(dump):
        pos = dump.index(msg, pos) + len(msg)
        stamped.append((next((c for c, n in marks if n >= pos), None), msg))
    return s, rows, stamped


def fxo_at(e):
    a = elek_sym(e, "rytm-0026-remote-ui:fxo")
    ck("the FX report's state is the one struct `fxo` in the build", a is not None)
    return a


CAPS3 = {}                 # caps3 of each tag's base hello (caps3())


def caps3(e):
    """the hello's caps3 as a host reads it: from the base's port-up hello (a short run from the base, once a tag); None
    without a hello"""
    if e.tag not in CAPS3:
        e.run("fxo-caps3", 250)
        hs = [m for m in e.sent if len(m) == 13 and m[4] == 0x35]
        CAPS3[e.tag] = hs[0][11] if hs else None
    return CAPS3[e.tag]


def has_gate(e):
    """the hello advertises the FX gate (caps3 bit 4): what a host keys on"""
    return bool((caps3(e) or 0) & 16)


def report_mode(e):
    """the mode that turns the report on and nothing else: 2 on a build whose hello has the FX gate's caps3 bit 4 (there 1
    also stops the Rytm's FX), else 1"""
    return 2 if has_gate(e) else 1


def fx_peek(e, snap, name):
    a = elek_sym(e, "rytm-0026-remote-ui:fxo")
    return u32(e.peek(snap, a + FXO[name], 4)) if a else -1


def kinds(stamped, k):
    return [(c, m) for c, m in stamped if len(m) > 7 and m[4] == 0x2d and m[5] == 1 and m[6] == k]


def r21(b):
    return b[0] << 14 | b[1] << 7 | b[2]


def dec_state(m):
    """2D 01 6D <st> <mode> <gate> {counter 3 x 7 bits} x n"""
    b = m[7:-1]
    return dict(st=b[0], mode=b[1], gate=b[2], c=[r21(b[3 + 3 * i:6 + 3 * i]) for i in range((len(b) - 3) // 3)], n=len(m))


def wv(hi, lo):
    return hi << 8 | lo << 1


def dec_rep(m):
    """2D 01 6E: version seq flags tempo(3) 18 FX words, the level, 12 x (DEL, REV, PAN) - each a word as hi, lo"""
    b = m[7:-1]
    d = dict(n=len(m), ok7=all(x < 0x80 for x in m[1:-1]), ver=b[0], seq=b[1], flags=b[2], tempo=r21(b[3:6]))
    d["fx"] = [wv(b[6 + 2 * i], b[7 + 2 * i]) for i in range(18)]
    d["lev"] = wv(b[42], b[43])
    d["tr"] = [tuple(wv(b[44 + 6 * t + 2 * k], b[45 + 6 * t + 2 * k]) for k in range(3)) for t in range(12)]
    return d


def reports(stamped):
    return [(c, dec_rep(m)) for c, m in kinds(stamped, 0x6e)]


def mask(w):
    return 0 if w < 0 else w & 0x7ffe


def arr_words(e, snap):
    """what a report must hold, from the array in `snap`: (fx 9..26, lev, [(DEL, REV, PAN)] x 12), masked"""
    fx = [mask(w16(e, snap, FXA + 2 * w)) for w in range(9, 27)]
    tr = [tuple(mask(w16(e, snap, ARR + 84 * t + 2 * w)) for w in (40, 41, 38)) for t in range(12)]
    return fx, mask(w16(e, snap, LEV)), tr


def same_as(r, want):
    return r["fx"] == want[0] and r["lev"] == want[1] and r["tr"] == want[2]


def answers6d(stamped):
    return [(c, dec_state(m)) for c, m in kinds(stamped, 0x6d)]


def refusals6d(stamped):
    return [m[8] for c, m in kinds(stamped, 0x10) if m[7] == 0x6d and len(m) == 10]


# ---------------------------------------------------------------------------------------------------- the hello


def t_caps(e):
    """the 13-byte hello: caps 127, caps2 63, layout 2, caps3 25; a re-hello the same; an old reader"""
    s = e.run("fxo-caps", 500, [(300, "usb", REHELLO)], save=True)
    hs = [m for m in e.sent if len(m) > 4 and m[4] == 0x35]
    print(f"    hellos: {[m.hex() for m in hs]}")
    ck("caps: hellos came (the run's port-up and the re-hello's answer)", len(hs) >= 2, len(hs))
    ck("caps: each is 13 bytes", all(len(m) == 13 for m in hs), [len(m) for m in hs])
    ck("caps: caps 127 and caps2 63 as before, layout 2", all(m[8] == 127 and m[9] == 63 and m[10] == 2 for m in hs),
       [m[8:11].hex() for m in hs])
    ck("caps: caps3 is 25: the slot read's bit 0, the FX report's bit 3, the FX gate's bit 4 (bit 5, LFO 2's: lfo2_emu)",
       all(m[11] & ~32 == 25 for m in hs),
       [m[11] for m in hs])
    old = [(b[2], b[3] if len(b) >= 4 else 0) for b in (m[6:-1] for m in hs)]
    ck("caps: an old reader (caps from 3 data bytes, caps2 from 4) reads 127 and 63", all(x == (127, 63) for x in old), old)
    ck("caps: the re-hello's answer is the port-up's bytes but the uptime", len(hs) >= 2 and hs[-1][8:] == hs[0][8:],
       [m[8:].hex() for m in hs])
    ck("caps: the state is the one struct `fxo`", elek_sym(e, "rytm-0026-remote-ui:fxo") is not None)


# ---------------------------------------------------------------------------------------------------- the switch


def t_off(e):
    """FX OFFLOAD never switched on: no report, the state command answered"""
    fxo_at(e)
    ev = [(HOST_AT, "usb", STATE), (300, "press", "PLAY"), (1000, "usb", STATE)]
    s, rows, st = run(e, "fxo-off", 1300, ev)
    ck("off: the port-up hello came before the first state ask", *hello_before(st))
    ck("off: no 2D 6E in 3 s stopped and 3 s playing", not kinds(st, 0x6e), len(kinds(st, 0x6e)))
    a = answers6d(st)
    n = 47 if report_mode(e) == 2 else 29
    ck(f"off: the state command answered twice (stopped, playing): mode 0, gate 0, status 0, the counters 0 ({n} bytes: 47 "
       "with the hello's caps3 bit 4, else 29)", len(a) == 2 and all(
           x["mode"] == 0 and x["gate"] == 0 and x["st"] == 0 and x["n"] == n and x["c"] == [0] * ((x["n"] - 11) // 3)
           for c, x in a), [x for c, x in a])
    ck("off: no refusal", not refusals6d(st), refusals6d(st))
    ck("off: the state byte is 0", fx_peek(e, s, "mode") == 0, fx_peek(e, s, "mode"))


def t_on(e):
    """ON while stopped: the state answer first, then the reports"""
    fxo_at(e)
    s, rows, st = run(e, "fxo-on", 1600, [(300, "usb", ON)])
    a, rp = answers6d(st), reports(st)
    print(f"    answers {[(c, x['mode'], x['c']) for c, x in a]}; {len(rp)} reports, first at {rp[0][0] if rp else None}")
    gate = (0, 1) if report_mode(e) == 2 else (0,)   # with the gate, the answer may go before or after the interrupt closed it
    ck("on: one state answer, mode 1, gate 0 (or 1 with the FX gate), ons 1, the other counters 0", len(a) == 1 and
       a[0][1]["mode"] == 1 and a[0][1]["gate"] in gate and a[0][1]["c"][:4] == [1, 0, 0, 0], a)
    ix = [i for i, (c, m) in enumerate(st) if m[6] in (0x6d, 0x6e)]
    ck("on: the state answer comes before the first report", ix and st[ix[0]][1][6] == 0x6d, [st[i][1][6] for i in ix[:3]])
    ck("on: the first report within 3 UI ticks of ON", rp and 300 <= rp[0][0] <= 300 + 3 * TICK + 5, rp[0][0] if rp else None)
    ck("on: every report is 124 bytes, all data bytes under 0x80, version 1, flags 0 (stopped)",
       rp and all(r["n"] == 124 and r["ok7"] and r["ver"] == 1 and r["flags"] == 0 for c, r in rp),
       [(r["n"], r["ok7"], r["ver"], r["flags"]) for c, r in rp[:2]])
    ck("on: the sequence counts up by one", all((rp[i + 1][1]["seq"] - rp[i][1]["seq"]) % 128 == 1 for i in range(len(rp) - 1)),
       [r["seq"] for c, r in rp])
    win = [c for c, r in rp if 400 <= c < 1400]
    ck("on: with nothing changing 4..6 reports in 5 s (a heartbeat a second)", 4 <= len(win) <= 6, win)
    ck("on: the state byte 1; the counters in the state: reports sent counted", fx_peek(e, s, "mode") == 1 and
       fx_peek(e, s, "sent") == len(rp), (fx_peek(e, s, "mode"), fx_peek(e, s, "sent"), len(rp)))
    ck("on: the tempo field is SQ_TEMPO, flags 0", all(r["tempo"] == u32(e.peek(s, TEMPO, 4)) for c, r in rp),
       [r["tempo"] for c, r in rp[:1]])


def t_rate(e):
    """a delay word that changes every UI tick: about 20 reports a second"""
    fxo_at(e)
    ev = []
    ccs = []
    for i in range(110):
        ccs += midi(e, 400 + TICK * i, fxcc("TIM", 20 if i % 2 else 90))
    s, rows, st = run(e, "fxo-rate", 400 + TICK * 110 + 50, [(150, "usb", ON), (250, "press", "PLAY")], extra=ccs)
    rp = reports(st)
    win = [c for c, r in rp if 450 <= c < 1450]
    print(f"    {len(win)} reports in 5 s")
    ck("rate: 90..105 reports in 5 s with a word changing every tick", 90 <= len(win) <= 105, len(win))
    ck("rate: at most one report a UI tick", len(set(c // 5 for c in win)) == len(win) and
       all(b - a >= TICK - 5 for a, b in zip(win, win[1:])), win[:6])
    ck("rate: the sequence unbroken", all((rp[i + 1][1]["seq"] - rp[i][1]["seq"]) % 128 == 1 for i in range(len(rp) - 1)))


def invent(i):
    return (i * 0x0123 + 0x0100) & 0x7ffe


def poke_words(base_of, lev_byte=False):
    """distinct values for every field of the report: -> (ed with each word's address from base_of(kind, t, w), want);
    lev_byte: poke the level as the kit's two bytes at +40 (the high byte) and +41 (non-zero: 0x35). The array's level is the 16-bit
    read of both, so the expected report level is (high << 8 | 0x35) & 0x7ffe in every case"""
    ed, want = {}, {}
    i = 0
    for w in range(9, 27):
        v = invent(i)
        i += 1
        ed[base_of("fx", 12, w)] = v.to_bytes(2, "big")
        want[("fx", w)] = v
    lv = invent(i) & 0xff00
    if lev_byte:
        ed[base_of("lev", 0, 0)] = bytes([lv >> 8])
        ed[base_of("lev", 0, 0) + 1] = b"\x35"
    else:
        ed[base_of("lev", 0, 0)] = (lv | 0x35).to_bytes(2, "big")
    want["lev"] = (lv | 0x35) & 0x7ffe
    i += 1
    for t in range(12):
        for w in (40, 41, 38):
            v = invent(i)
            i += 1
            ed[base_of("tr", t, w)] = v.to_bytes(2, "big")
            want[(t, w)] = v
    return ed, want


def want_of(want):
    return ([want[("fx", w)] for w in range(9, 27)], want["lev"], [tuple(want[(t, w)] for w in (40, 41, 38)) for t in range(12)])


def t_fields(e):
    """playing: every field of the report is the array's word (distinct values poked into the array's source)"""
    fxo_at(e)
    ed, want = poke_words(lambda k, t, w: LEV_SRC if k == "lev" else TRIGA + 84 * t + 2 * w)
    lk = X.LIVE_KIT0 + 2531 * (u32(e.peek(e.snap, 0x800067b8, 4)) & 127)   # (and the live kit: a trig copies it over the trig array)
    ed2, _ = poke_words(lambda kd, t, w: lk + 40 if kd == "lev" else lk + (1866 if kd == "fx" else 62 + 152 * t) + 2 * w, True)
    ed.update(ed2)
    pk = X.pokes(e, e.snap, ed)
    s, rows, st = run(e, "fxo-fields", 900, [(300, "usb", ON), (500, "press", "PLAY")], extra=pk)
    rp = [(c, r) for c, r in reports(st) if c >= 600]
    ck("fields: reports came while playing", bool(rp))
    if not rp:
        return
    r = rp[-1][1]
    arr = arr_words(e, s)
    ck("fields: the array holds the poked words (the trig array's source and the live kit's)", arr == want_of(want), arr[0][:3])
    ck("fields: the report's flags say playing", all(x["flags"] & 1 for c, x in rp), [x["flags"] for c, x in rp][:2])
    ck("fields: the 18 FX words of the report are the array's (bits 1..14)", r["fx"] == arr[0], (r["fx"][:4], arr[0][:4]))
    ck("fields: the FX level is the array's level word", r["lev"] == arr[1], (hex(r["lev"]), hex(arr[1])))
    ck("fields: DEL, REV and PAN of the 12 tracks are the array's words 40, 41, 38", r["tr"] == arr[2],
       [(t, x, y) for t, (x, y) in enumerate(zip(r["tr"], arr[2])) if x != y][:3])
    ck("fields: the tempo is SQ_TEMPO", r["tempo"] == u32(e.peek(s, TEMPO, 4)), (r["tempo"], u32(e.peek(s, TEMPO, 4))))
    ck("fields: no report while playing differs from the last (the array does not move)", all(same_as(x, arr) for c, x in rp), len(rp))


def t_fieldsk(e):
    """stopped: every field of the report is the live kit's word (the FX track's at +1866, a voice track's at +62 + 152 t, the
    level at +40), distinct values poked there; the array (the base's) is not what the report holds"""
    import pm_emu as PM
    fxo_at(e)
    k = PM.kit_of(e, e.snap)
    lk = X.LIVE_KIT0 + 2531 * k
    ed, want = poke_words(lambda kd, t, w: lk + 40 if kd == "lev" else lk + (1866 if kd == "fx" else 62 + 152 * t) + 2 * w, True)
    pk = X.pokes(e, e.snap, ed)
    s, rows, st = run(e, "fxo-fieldsk", 900, [(300, "usb", ON)], extra=pk)
    rp = [(c, r) for c, r in reports(st) if c >= 450]
    ck("fieldsk: reports came while stopped", bool(rp))
    if not rp:
        return
    r = rp[-1][1]
    w = want_of(want)
    ck("fieldsk: the 18 FX words of the report are the live kit's (bits 1..14)", r["fx"] == [x & 0x7ffe for x in w[0]], (r["fx"][:4], w[0][:4]))
    ck("fieldsk: the FX level is the live kit's 16-bit word at +40 (the byte at +41 is in it)", r["lev"] == w[1] & 0x7ffe, (hex(r["lev"]), hex(w[1])))
    ck("fieldsk: DEL, REV and PAN of the 12 tracks are the live kit's words 40, 41, 38",
       r["tr"] == [tuple(x & 0x7ffe for x in t) for t in w[2]], [(t, x, y) for t, (x, y) in enumerate(zip(r["tr"], w[2])) if x != y][:3])
    ck("fieldsk: flags 0 (stopped), the tempo is SQ_TEMPO", r["flags"] == 0 and r["tempo"] == u32(e.peek(s, TEMPO, 4)), r["flags"])
    ck("fieldsk: the array is not the report's source while stopped (it holds the base's words)", arr_words(e, s)[0] != r["fx"])
    ck("fieldsk: no report differs from the last", all(x["fx"] == r["fx"] and x["lev"] == r["lev"] and x["tr"] == r["tr"] for c, x in rp), len(rp))


def first_at(rows, idx, pred, frm=0):
    """the first row time at or after frm whose peeked value idx satisfies pred"""
    return next((c for c, v in rows if c >= frm and pred(v[idx])), None)


def t_knob(e):
    """stopped, the FX page's knob A (TIM) and a reverb CC: the report shows them at once and ends on the array's values"""
    fxo_at(e)
    ev = [(150, "usb", ON), (200, "press", "FX"), (400, "turn", ("0:+20", 3, 20))]
    # (the live kit's TIM word too: stopped, the report's source. Stock commits the knob's value to the live kit in steps of
    # its own, 0 to 90 M behind the array's glide, by the UI tick's phase: the clock for the TIM report is the live kit's)
    s, rows, st = run(e, "fxo-knob", 1000, ev, peek=[FXA + 16, FXA + 40, live_kit(e) + FXO_LK_TIM], extra=midi(e, 700, fxcc("RDEC", 33)))
    rp = reports(st)
    ck("knob: reports came", bool(rp))
    if not rp:
        return
    tim = w16(e, s, FXA + 18)
    rdec = w16(e, s, FXA + 40)
    print(f"    TIM {tim:04x} RDEC {rdec:04x}; first report TIM {rp[0][1]['fx'][0]:04x} RDEC {rp[0][1]['fx'][11]:04x}")
    ck("knob: the knob moved TIM and the CC moved RDEC", tim != 0x1700 and rdec != 0x6e00 and mask(rdec) != 0, (tim, rdec))
    last = rp[-1][1]
    ck("knob: the last report's TIM and RDEC are the memory's", last["fx"][0] == mask(tim) and last["fx"][11] == mask(rdec),
       (hex(last["fx"][0]), hex(mask(tim)), hex(last["fx"][11]), hex(mask(rdec))))
    ck("knob: they differ from the first report's", rp[0][1]["fx"][0] != last["fx"][0] and rp[0][1]["fx"][11] != last["fx"][11])
    tl = first_at(rows, 2, lambda x: x >> 16 == tim)
    tr = next((c for c, r in rp if r["fx"][0] == mask(tim)), None)
    ck("knob: TIM's report (stopped: the live kit's value) no later than 3 ticks after the live kit reaches its final value",
       tl is not None and tr is not None and 0 <= tr - tl <= 3 * TICK + 5, (tl, tr))
    ta2 = first_at(rows, 1, lambda x: x >> 16 == rdec, 650)
    tr2 = next((c for c, r in rp if r["fx"][11] == mask(rdec) and c >= 700), None)
    ck("knob: RDEC's report no later than 3 ticks after the array reaches the CC's value", ta2 is not None and tr2 is not None and
       tr2 - ta2 <= 3 * TICK + 5, (ta2, tr2))
    ck("knob: the report shows the CC within 3 ticks of it arriving (at 700), before the glide is over", tr2 is not None and
       tr2 <= 700 + 3 * TICK + 5, tr2)


def kit_boot(e, name, ed_extra=None, lock=False):
    """A02 (on kit 1) with FX trigs on steps 1 and 9; kit 1's FX words 9..26 distinct (poked at the run); -> (snap, card)"""
    a2 = X.ST_PAT + 13101 * 2
    ed = dict(ed_extra or {})
    n = int.from_bytes(e.peek(e.snap, a2 + 4 + 641 * 12, 112), "big")
    for i in (0, 8):
        sh = 14 * (63 - i)
        n = (n & ~(0x3fff << sh)) | (0x381 << sh)
    ed[a2 + 4 + 641 * 12] = n.to_bytes(112, "big")
    return X.poke_boot(e, name, ed)


def t_kit(e):
    """a pattern on another kit, stopped: the report holds the live kit's words at once, before the FX track trigs; at PLAY
    the array (what the stage reads) takes over and arrives at the same words"""
    fxo_at(e)
    s0, card = kit_boot(e, "fxo-kit")
    a2 = X.ST_PAT + 13101 * 2
    kit1 = e.peek(e.snap, a2 + 0x3325, 1)[0]
    k1 = X.LIVE_KIT0 + 2531 * kit1
    new = {w: ((w * 7 + 3) & 0x7f) << 8 for w in range(9, 27)}
    new[18] = 0x0100
    new[26] = 0
    newlev = 0x2b
    pk = X.pokes(e, s0, {**{k1 + 1866 + 2 * w: v.to_bytes(2, "big") for w, v in new.items()}, k1 + 40: bytes([newlev]), k1 + 41: b"\x35"})
    ck("kit: A02 is on a kit other than 0", kit1 != 0, kit1)
    sw, play = 300, 1600
    ev = [(150, "usb", ON), (sw, "press", "BANK_A:200M"), (sw + 50, "press", "T2"), (play, "press", "PLAY")]
    ev += feed(550, play + 700)   # (mode 1 longer than 10 s: fed, or a build with the FX gate clears it)
    s, rows, st = run(e, "fxo-kit-run", play + 700, ev, peek=[FXA + 16], extra=pk, snap=s0, start=4400, card=card)
    rp = reports(st)
    ck("kit: reports came", bool(rp))
    if not rp:
        return
    old = [mask(w16(e, e.snap, FXA + 2 * w)) for w in range(9, 27)]
    kit1w = [mask(new[w]) for w in range(9, 27)]
    ck("kit: the base's FX words are not kit 1's", old != kit1w)
    mid = [r for c, r in rp if sw + 100 <= c < play]
    ta = first_at(rows, 0, lambda x: (x & 0xffff) == new[9], sw)
    print(f"    {len(rp)} reports; before PLAY {len(mid)}; the array reached kit 1's TIM at {ta} (PLAY at {play})")
    ck("kit: the array still has the old kit's TIM until PLAY (the stage hears it; the report does not wait for it)",
       ta is None or ta >= play, ta)
    ck("kit: after the switch and before PLAY the report holds kit 1's words (the live kit's)",
       mid and all(r["fx"] == kit1w for r in mid), [(c, r["fx"][:2]) for c, r in rp if sw + 100 <= c < play][:3])
    tr = next((c for c, r in rp if c >= sw and r["fx"] == kit1w), None)
    ck("kit: before PLAY the report's level is kit 1's (the 16-bit word at +40, as the array holds it)",
       mid and all(r["lev"] == ((newlev << 8) | 0x35) & 0x7ffe for r in mid), [(c, hex(r["lev"])) for c, r in rp if sw + 100 <= c < play][:3])
    ck("kit: the first report with kit 1's words within 3 UI ticks of the switch settling", tr is not None and tr <= sw + 100 + 3 * TICK, tr)
    after = [(c, r["fx"] == kit1w) for c, r in rp if c >= play]
    print(f"    reports from PLAY on: {[(c, ok) for c, ok in after]}")
    ck("kit: from PLAY on every report holds kit 1's words (no step back to the old kit's)", after and all(ok for c, ok in after), after)
    ck("kit: from PLAY on the level is the array's level, the same as before PLAY", all(r["lev"] == ((newlev << 8) | 0x35) & 0x7ffe for c, r in rp if c >= play)
       and arr_words(e, s)[1] == ((newlev << 8) | 0x35) & 0x7ffe, (hex(rp[-1][1]["lev"]), hex(arr_words(e, s)[1])))
    ck("kit: the last report is the array's", same_as(rp[-1][1], arr_words(e, s)), "")


def t_kitload(e):
    """KIT menu > LOAD KIT, stopped: the report holds the new kit's words before PLAY"""
    import pm_emu as PM
    fxo_at(e)
    s0, card = X.poke_boot(e, "fxo-kitload", {})
    new = {w: ((w * 7 + 3) & 0x7f) << 8 for w in range(9, 27)}
    new[18] = 0x0100
    new[26] = 0
    k = PM.kit_of(e, e.snap)
    newlev = 0x2b
    kb = X.LIVE_KIT0 + 2531 * (k + 1)
    pk = X.pokes(e, s0, {**{kb + 1866 + 2 * w: v.to_bytes(2, "big") for w, v in new.items()}, kb + 40: bytes([newlev]), kb + 41: b"\x35"})
    mev, t = PM.kit_menu_load(300)
    ev = [(150, "usb", ON)] + [(x[0], x[1], x[2] + (":%dM" % x[3] if len(x) > 3 else "")) for x in mev]
    play = t + 700
    ev += feed(550, play + 600)   # (mode 1 longer than 10 s: fed, or a build with the FX gate clears it)
    s, rows, st = run(e, "fxo-kitload-run", play + 600, ev + [(play, "press", "PLAY")], peek=[FXA + 16], extra=pk, snap=s0,
                      start=4400, card=card)
    rp = reports(st)
    ck("kitload: reports came", bool(rp))
    if not rp:
        return
    old = [mask(w16(e, e.snap, FXA + 2 * w)) for w in range(9, 27)]
    kitw = [mask(new[w]) for w in range(9, 27)]
    ck("kitload: the active kit is the next one", PM.kit_of(e, s) == k + 1, (k, PM.kit_of(e, s)))
    ck("kitload: the base's FX words are not the new kit's", old != kitw)
    ta = first_at(rows, 0, lambda x: (x & 0xffff) == new[9], 300)
    mid = [(c, r) for c, r in rp if t + 100 <= c < play]
    print(f"    {len(rp)} reports; menu done at {t}; before PLAY {len(mid)}; array reached the new TIM at {ta} (PLAY at {play})")
    ck("kitload: the array still has the old kit's TIM until PLAY", ta is None or ta >= play, ta)
    ck("kitload: before PLAY the report holds the new kit's words", mid and all(r["fx"] == kitw for c, r in mid),
       [(c, r["fx"][:2]) for c, r in mid][:3])
    ck("kitload: before PLAY the report's level is the new kit's (16-bit word at +40)", mid and all(r["lev"] == ((newlev << 8) | 0x35) & 0x7ffe for c, r in mid),
       [(c, hex(r["lev"])) for c, r in mid][:3])
    ck("kitload: from PLAY on the level is the array's, the same as before PLAY",
       all(r["lev"] == ((newlev << 8) | 0x35) & 0x7ffe for c, r in rp if c >= play) and arr_words(e, s)[1] == ((newlev << 8) | 0x35) & 0x7ffe,
       (hex(rp[-1][1]["lev"]), hex(arr_words(e, s)[1])))
    after = [(c, r["fx"] == kitw) for c, r in rp if c >= play]
    print(f"    reports from PLAY on: {after}")
    ck("kitload: from PLAY on every report holds the new kit's words", after and all(ok for c, ok in after), after)


def t_tempo(e):
    """the tempo follows SQ_TEMPO"""
    fxo_at(e)
    ev = [(150, "usb", ON), (300, "press", "TEMPO"), (500, "press", "UP"), (700, "press", "UP"), (900, "press", "NO")]
    s, rows, st = run(e, "fxo-tempo", 1100, ev, peek=[TEMPO])
    rp = reports(st)
    ck("tempo: reports came", bool(rp))
    if not rp:
        return
    seq = []
    for c, r in rp:
        if not seq or seq[-1] != r["tempo"]:
            seq.append(r["tempo"])
    print(f"    tempo values reported {seq}")
    ck("tempo: 15240 (127.0), then 15252, then 15264 (+12 a press, 0.1 BPM)", seq == [15240, 15252, 15264], seq)
    for want in (15252, 15264):
        ta = first_at(rows, 0, lambda x: x == want)
        tr = next((c for c, r in rp if r["tempo"] == want), None)
        ck(f"tempo: {want} reported within 3 ticks of SQ_TEMPO", ta is not None and tr is not None and 0 <= tr - ta <= 3 * TICK + 5,
           (ta, tr))
    ck("tempo: the last report's tempo is SQ_TEMPO's", rp[-1][1]["tempo"] == u32(e.peek(s, TEMPO, 4)))


def t_lock(e):
    """a p-lock on TIM on the FX track's step 1: reported with the array, and the base value after the step"""
    fxo_at(e)
    B0 = X.B0
    ed = {B0 + 0x2091 + 66 * X.FREE_SLOT: X.lockslot(0, 12, {0: 0x55})}   # FX lock type 0 = TIM (type t = word 9 + t)
    ed.update(X.trig_bits(e, e.snap, 12, [0, 8]))
    s0, card = X.poke_boot(e, "fxo-lock", ed)
    ev = [(150, "usb", ON), (300, "press", "PLAY")]
    s, rows, st = run(e, "fxo-lock-run", 800, ev, peek=[FXA + 16], snap=s0, start=4400, card=card)
    rp = reports(st)
    ck("lock: reports came", bool(rp))
    if not rp:
        return
    tim = [(c, v[0] & 0xffff) for c, v in rows]
    col = [t for i, t in enumerate(tim) if i == 0 or t[1] != tim[i - 1][1]]
    rcol = [(c, r["fx"][0]) for i, (c, r) in enumerate(rp) if i == 0 or r["fx"][0] != rp[i - 1][1]["fx"][0]]
    print(f"    array TIM {[(c, '%04x' % v) for c, v in col][:6]}; reported {[(c, '%04x' % v) for c, v in rcol][:6]}")
    ck("lock: the array's TIM goes 1700 -> 5500 (the lock) -> 1700", [v for c, v in col][:3] == [0x1700, 0x5500, 0x1700], col[:4])
    ck("lock: the reported TIM follows: 1700, 5500, 1700", [v for c, v in rcol][:3] == [0x1700, 0x5500, 0x1700], rcol[:4])
    for k in (1, 2):
        ta = col[k][0] if len(col) > k else None
        tr = rcol[k][0] if len(rcol) > k else None
        ck(f"lock: change {k} reported within 3 ticks of the array", ta is not None and tr is not None and 0 <= tr - ta <= 3 * TICK + 5,
           (ta, tr))
    ck("lock: reports carry the transport flag once playing", all(r["flags"] & 1 for c, r in rp if c >= 340) and
       any(r["flags"] & 1 for c, r in rp), [r["flags"] for c, r in rp[-3:]])


def t_playing(e):
    """refused while playing or paused; state always answered; reports while playing. With the FX gate (caps3 bit 4) the
    report alone is mode 2, and an OFF is taken in any transport state (only a close needs the transport stopped)"""
    fxo_at(e)
    gate = has_gate(e)
    on = op(report_mode(e))
    ev = [(100, "press", "PLAY"), (200, "usb", on), (300, "press", "STOP"), (400, "usb", on), (500, "press", "PLAY"),
          (600, "usb", OFF), (700, "press", "PLAY"), (800, "usb", on), (900, "usb", STATE), (1000, "press", "STOP"),
          (1100, "usb", OFF), (1200, "usb", STATE)]
    s, rows, st = run(e, "fxo-playing", 1400, ev)
    ref = [(c, m[8]) for c, m in kinds(st, 0x10) if m[7] == 0x6d]
    print(f"    refusals {ref}")
    a = answers6d(st)
    rp = reports(st)
    stop = [r for c, r in rp if c < 495]
    if not gate:
        ck("playing: ON while playing (200), OFF while playing (600) and ON while paused (800) refused 2D 10 6D 02",
           [c for c, v in ref] and all(v == 2 for c, v in ref) and len(ref) == 3, ref)
        ck("playing: the accepted ON (400) and OFF (1100) answered by the state, and the two state commands", len(a) == 4, len(a))
        if len(a) == 4:
            ck("playing: ON at 400 -> mode 1 ons 1 (one refused so far); STATE paused (900) mode 1, 3 refused; OFF -> mode 0, offs 1; STATE mode 0",
               [x["mode"] for c, x in a] == [1, 1, 0, 0] and a[0][1]["c"][:3] == [1, 0, 1] and a[1][1]["c"][:3] == [1, 0, 3] and
               a[2][1]["c"][:3] == [1, 1, 3] and a[3][1]["c"][:3] == [1, 1, 3], [(x["mode"], x["c"][:3]) for c, x in a])
        play, last_off, refused = [r for c, r in rp if 520 <= c < 990], 1100, 3
    else:
        ck("playing (the gate): 2 from mode 0 while playing (200) and while paused (800) refused 2D 10 6D 02, the OFF while "
           "playing (600) taken", [c for c, v in ref] and all(v == 2 for c, v in ref) and len(ref) == 2, ref)
        ck("playing (the gate): the accepted 2 (400), both OFFs (600, 1100) and the two state commands answered", len(a) == 5, len(a))
        if len(a) == 5:
            ck("playing (the gate): 2 at 400 -> mode 2 ons 1 (one refused so far); OFF playing -> mode 0, offs 1; STATE paused (900) "
               "mode 0, 2 refused; OFF stopped -> offs 2; STATE mode 0", [x["mode"] for c, x in a] == [2, 0, 0, 0, 0] and
               a[0][1]["c"][:3] == [1, 0, 1] and a[1][1]["c"][:3] == [1, 1, 1] and a[2][1]["c"][:3] == [1, 1, 2] and
               a[3][1]["c"][:3] == [1, 2, 2] and a[4][1]["c"][:3] == [1, 2, 2], [(x["mode"], x["c"][:3]) for c, x in a])
        play, last_off, refused = [r for c, r in rp if 500 <= c < 600], 600, 2
    ck("playing: reports keep coming while playing (the mode on): flags bit 0 set, the change of the flag (and the heartbeat)",
       len(play) >= (1 if gate else 2) and all(r["flags"] & 1 for r in play), len(play))
    ck("playing: and with the transport stopped flags bit 0 is clear", stop and all(not r["flags"] & 1 for r in stop), len(stop))
    ck(f"playing: after the OFF that was taken ({last_off}) no report", not [c for c, r in rp if c > last_off + 10],
       [c for c, r in rp if c > last_off + 10])
    ck(f"playing: the state byte 0 at the end, refused counter {refused}", fx_peek(e, s, "mode") == 0 and fx_peek(e, s, "refused") == refused,
       (fx_peek(e, s, "mode"), fx_peek(e, s, "refused")))


def t_bad(e):
    """malformed requests refused, state unchanged"""
    fxo_at(e)
    bads = [op(), op(3), op(5), op(0x7f), op(1, 0), op(0, 1, 1)] + ([op(2)] if report_mode(e) == 1 else [])
    ev = [(100 + 20 * i, "usb", b) for i, b in enumerate(bads)] + [(300, "usb", STATE), (350, "usb", ON), (400, "usb", STATE)]
    ev += [(450 + 20 * i, "usb", b) for i, b in enumerate(bads)] + [(700, "usb", STATE)]
    s, rows, st = run(e, "fxo-bad", 900, ev)
    ref = refusals6d(st)
    ck(f"bad: each of the {2 * len(bads)} malformed requests refused 2D 10 6D 01", ref == [1] * 2 * len(bads), ref)
    a = answers6d(st)
    ck("bad: the state answers (off, the accepted ON, then on twice) hold the good ones' counters only (ons 1, offs 0)",
       len(a) == 4 and [x["mode"] for c, x in a] == [0, 1, 1, 1] and a[0][1]["c"][:2] == [0, 0] and a[1][1]["c"][:2] == [1, 0] and
       a[3][1]["c"][:2] == [1, 0], [(x["mode"], x["c"]) for c, x in a])
    ck("bad: the state byte 1 at the end (ON accepted once)", fx_peek(e, s, "mode") == 1, fx_peek(e, s, "mode"))


def t_drop(e):
    """a port drop keeps the mode; nothing while down; reports after the new hello; no quiet clear. With the FX gate the report
    alone is mode 2 (mode 1 there clears itself 10 s after the last FX request, which a long drop outlasts)"""
    fxo_at(e)
    on = op(report_mode(e))
    for case, n in (("brown-out", 194), ("long", 2300)):
        cut = 400
        back = cut + n
        ev = [(150, "usb", on), (back + 30, "usb", REHELLO), (back + 120, "usb", STATE)]
        s, rows, st = run(e, f"fxo-drop-{case}", back + 700, ev, extra=["--usb-host-gone", f"{e.clock + cut}M:{e.clock + back}M"])
        rp = reports(st)
        hs = [(c, m) for c, m in st if len(m) > 4 and m[4] == 0x35]
        down = [c for c, r in rp if cut + 2 * TICK <= c < back]
        print(f"    {case}: {len(rp)} reports, {len(hs)} hellos, reports while down {down}")
        ck(f"drop {case}: no report while the port is down", not down, down)
        a = [x for c, x in answers6d(st)]
        ck(f"drop {case}: after the new hello the state says the mode on, ons 1, quiet clears 0 (the mode kept through the drop)",
           a and a[-1]["mode"] == report_mode(e) and a[-1]["c"][0] == 1 and a[-1]["c"][3] == 0, a[-1:] if a else a)
        h2 = [c for c, m in hs if c >= back]
        after = [c for c, r in rp if c >= back]
        ck(f"drop {case}: reports resume with no new ON, the first within 3 ticks of the hello",
           h2 and after and after[0] - h2[0] <= 3 * TICK + 5, (h2[:1], after[:2]))
        ck(f"drop {case}: the mode still on, quiet clears 0", fx_peek(e, s, "mode") == report_mode(e) and fx_peek(e, s, "qclears") == 0,
           (fx_peek(e, s, "mode"), fx_peek(e, s, "qclears")))
        ck(f"drop {case}: ON counted once (the host never switched it again)", fx_peek(e, s, "ons") == 1, fx_peek(e, s, "ons"))


def t_quiet(e):
    """a link nobody speaks on for 10 s clears the mode; a port drop alone does not. With the FX gate the report alone is
    mode 2 (in mode 1 the gate's self-clear comes first: fxg_emu.py quiet)"""
    fxo_at(e)
    cut, n = 300, 194
    back = cut + n
    ev = [(150, "usb", op(report_mode(e)))]
    qlen = 2250                   # 11 s after the link is back: past QUIET_TICKS (200 ticks of 10 M)
    s, rows, st = run(e, "fxo-quiet", back + qlen, ev, extra=["--usb-host-gone", f"{e.clock + cut}M:{e.clock + back}M"], host=False)
    rp = reports(st)
    hs = [c for c, m in st if len(m) > 4 and m[4] == 0x35]
    up = next((c for c in hs if c >= back), None)
    print(f"    link back at {back}, hello at {up}; {len(rp)} reports, last at {rp[-1][0] if rp else None}")
    ck("quiet: the mode was on and reporting before the drop", any(c < cut for c, r in rp), [c for c, r in rp][:3])
    ck("quiet: after the link is back with a silent host the mode is cleared, counted once", fx_peek(e, s, "mode") == 0 and
       fx_peek(e, s, "qclears") == 1, (fx_peek(e, s, "mode"), fx_peek(e, s, "qclears")))
    last = rp[-1][0] if rp else 0
    ck("quiet: reports stop with the quiet (none after 10 s + 2 ticks on the new link)", rp and up is not None and
       last <= up + 200 * TICK + 2 * TICK, (up, last))
    ck("quiet: the clear is the real quiet (about 10 s after the link: not at the drop, when the flag already reads 2)",
       up is not None and last >= up + 150 * TICK, (up, last))
    # a host that speaks again: the wake, the state says off and the quiet clear
    ev2 = ev + [(back + qlen - 50, "usb", STATE)]
    s2, rows2, st2 = run(e, "fxo-quiet-wake", back + qlen + 100, ev2, extra=["--usb-host-gone", f"{e.clock + cut}M:{e.clock + back}M"], host=False)
    a = answers6d(st2)
    ck("quiet: a host message after the quiet is answered: mode 0, quiet clears 1", a and a[-1][1]["mode"] == 0 and
       a[-1][1]["c"][3] == 1, [(x["mode"], x["c"]) for c, x in a])


def t_oldhost(e):
    """the Sidecar engine core (as released) as the host takes the report as an unknown message"""
    fxo = fxo_at(e)
    teensy = os.path.abspath(U.TEENSY)
    link, lib = os.path.join(teensy, "sim", "rui_link.py"), os.path.join(teensy, "core", "build", "libcore.dylib")
    ok = os.path.exists(link) and os.path.exists(lib)
    ck("oldhost: the engine core is built (RYTM_TEENSY: sim/rui_link.py, core/build/libcore.dylib)", ok, teensy)
    if not ok or not fxo:
        return
    so = socket.socket()
    so.bind(("127.0.0.1", 0))
    port = so.getsockname()[1]
    so.close()
    od = os.path.join(e.tmp, "oldhost")
    os.makedirs(os.path.join(od, "corecard"), exist_ok=True)
    log, txt = os.path.join(od, "link.jsonl"), os.path.join(od, "link.txt")
    with open(txt, "w") as lt:
        lp = subprocess.Popen([sys.executable, link, "--link", f"127.0.0.1:{port}", "--card", os.path.join(od, "corecard"),
                               "--log", log], stdout=lt, stderr=subprocess.STDOUT, cwd=teensy,
                               env=dict(os.environ, RUI_DBG_SX="1"))   # (the link logs every SysEx it hands the core)
        try:
            t0 = time.time()
            while "ready" not in open(txt).read():
                if time.time() - t0 > 60 or lp.poll() is not None:
                    ck("oldhost: the engine core's link started", False, open(txt).read()[-300:])
                    return
                time.sleep(0.05)
            e.run("fxo-oldhost", 900, host=False, extra=["--ob-link", f"127.0.0.1:{port}", "--poke", f"{fxo + FXO['mode']:x}=00000001"])
            try:
                lp.wait(timeout=60)
            except subprocess.TimeoutExpired:
                lp.kill()
        finally:
            if lp.poll() is None:
                lp.kill()
    evs = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
    hel = [x for x in evs if x.get("rx") == "0x35"]
    st = next((x["stats"] for x in evs if "stats" in x), None)
    got = [x for x in evs if str(x.get("sx", "")).startswith("f07d52542d016e")]
    print(f"    the core's hellos {hel[:2]}, stats {st}, reports it was handed {len(got)}")
    hs = [m for m in e.sent if len(m) > 4 and m[4] == 0x35]
    rp = [m for m in e.sent if len(m) > 7 and m[4] == 0x2d and m[6] == 0x6e]
    ck("oldhost: the Rytm sent the 13-byte hello and, with the mode poked on, 124-byte reports",
       hs and all(len(m) == 13 for m in hs) and len(rp) >= 3 and all(len(m) == 124 for m in rp), (len(hs), len(rp)))
    ck("oldhost: the core was handed the reports (2D 01 6E, at least 3: the link logged each SysEx it passed on), not only the Rytm sent them",
       len(got) >= 3 and len(got) <= len(rp), (len(got), len(rp)))
    ck("oldhost: the core read the hello (caps 127) and counted it, and no bad message (stats bad 0)",
       hel and all(x.get("caps") == 127 for x in hel) and st is not None and len(st) >= 22 and st[20] >= 1 and st[11] == 0, st)


def t_ring(e):
    """no room in the ring: a report is deferred, never queued"""
    fxo = fxo_at(e)
    if not fxo:
        return
    ev = [(300, "usb", ON)]
    s, rows, st = run(e, "fxo-ring-busy", 700, ev, extra=["--poke", f"{fxo + FXO['tbusy']:x}=00000003"])
    rp = reports(st)
    on = answers6d(st)
    print(f"    reports {[c for c, r in rp][:6]}, deferred {fx_peek(e, s, 'deferred')}")
    ck("ring: three tries found no room: deferred 3, the state answer was not held back", fx_peek(e, s, "deferred") == 3 and
       len(on) == 1 and on[0][0] <= 300 + 2 * TICK, (fx_peek(e, s, "deferred"), on[:1]))
    ck("ring: the first report after them is whole (124 bytes), the first the host sees (sequence 0), and came 3 ticks later",
       rp and rp[0][1]["n"] == 124 and rp[0][1]["seq"] == 0 and rp[0][0] >= 300 + 3 * TICK, rp[:1] and (rp[0][0], rp[0][1]["seq"]))
    ck("ring: no burst after it: at most one report a tick, the sequence contiguous",
       all(b - a >= TICK - 5 for (a, _), (b, _) in zip(rp, rp[1:])) and
       all((rp[i + 1][1]["seq"] - rp[i][1]["seq"]) % 128 == 1 for i in range(len(rp) - 1)), [c for c, r in rp][:8])
    # stock pattern dumps back to back with the reports changing every tick
    ccs = []
    for i in range(70):
        ccs += midi(e, 350 + TICK * i, fxcc("TIM", 20 if i % 2 else 90))
    dev = [(150, "usb", ON)]
    for i in range(3):
        dev += [(400 + 60 * i + 0.5 * k, "usb", W.DUMP_REQ) for k in range(8)]
    s, rows, st = run(e, "fxo-ring-dump", 1300, dev, extra=ccs, peek=[TX_LEVEL, TX_SYSEX], every=1)
    print(f"    the ring level reached {max(v[0] for c, v in rows)} (a report waits above {FXO_CEIL - 124}), the stock dump flag set in "
          f"{sum(1 for c, v in rows if v[1])} of {len(rows)} status lines, reports deferred {fx_peek(e, s, 'deferred')}")
    ck("ring: the dumps' fill stays under the report's ceiling (so the deferral count 0 is right: the ceiling's own cases are `ceil`)",
       max(v[0] for c, v in rows) <= FXO_CEIL - 124 and fx_peek(e, s, "deferred") == 0,
       (max(v[0] for c, v in rows), fx_peek(e, s, "deferred")))
    dumps = [m for c, m in st if m[:7] == bytes.fromhex("f000203c070054")]
    rp = reports(st)
    print(f"    dumps {len(dumps)} {set(len(m) for m in dumps)}, reports {len(rp)}, deferred {fx_peek(e, s, 'deferred')}")
    ck("ring: every stock dump whole (14988 B), every report whole (124 B), no report cut by a dump", len(dumps) >= 3 and all(len(m) == 14988 for m in dumps) and
       all(r["n"] == 124 for c, r in rp), (len(dumps), set(len(m) for m in dumps)))
    ck("ring: the sequence stays contiguous (a deferred report moves no sequence)",
       all((rp[i + 1][1]["seq"] - rp[i][1]["seq"]) % 128 == 1 for i in range(len(rp) - 1)), [r["seq"] for c, r in rp][:10])
    ck("ring: at most one report a UI tick, so no burst when the ring frees",
       all(b - a >= TICK - 5 for (a, _), (b, _) in zip(rp, rp[1:])), min((b - a for (a, _), (b, _) in zip(rp, rp[1:])), default=None))
    # a slot pull among reports changing every tick: answered on time
    ccs = []
    for i in range(40):
        ccs += midi(e, 300 + TICK * i, fxcc("TIM", 20 if i % 2 else 90))
    pev = [(150, "usb", ON), (400, "usb", W.pull_req(41, 2, 0, 256)), (500, "usb", W.pull_req(42, 3, 0, 256))]
    s, rows, st = run(e, "fxo-ring-pull", 700, pev, extra=ccs + W.pokes(e))
    pulls = [(c, m) for c, m in kinds(st, 0x67)]
    when = {m[8]: c for c, m in pulls}
    print(f"    pull answers {sorted(when.items())}")
    ck("ring: a 615-byte pull answer asked among 20 Hz reports comes within 3 ticks of its request",
       41 in when and 42 in when and 0 <= when[41] - 400 <= 3 * TICK + 5 and 0 <= when[42] - 500 <= 3 * TICK + 5, when)


def t_ceil(e):
    """the real ceiling (FXO_CEIL, 2264): with the ring holding L bytes a report (124 B) goes at L <= 2140 and is deferred above,
    counted, and sent when there is room; the other senders' higher ceilings are not starved (another sender's message goes at a fill
    a report does not). The ring's fill (TX_LEVEL) is poked in a continued run: the stock sender clears it as soon as its
    queue is empty (about 1.2 UI ticks on), so each case is one short window, with the report's shadow poked invalid (the next
    tick owes a full report). The first tick after a restore finds another sender's message in the ring first (a control run
    measures its size, `extra`, and the cases allow for it): the levels below are the ring's fill when the report is built."""
    fxo = fxo_at(e)
    if not fxo:
        return
    s1 = e.run("fxo-ceil-base", 400, [(150, "usb", ON)], save=True, host=True)
    c1 = e.clock + 400
    ck("ceil: the base run has the mode on and no deferral", fx_peek(e, s1, "mode") == 1 and fx_peek(e, s1, "deferred") == 0)
    sent0 = fx_peek(e, s1, "sent")
    sta = elek_sym(e, "rytm-0026-remote-ui:st")
    tick0 = u32(e.peek(s1, sta + 8, 4))

    def case(lvl):
        s, rows, st = run(e, f"fxo-ceil-{lvl}", 120, [], extra=["--poke", f"{TX_LEVEL:x}={lvl:08x}", "--poke", f"{fxo + FXO['valid']:x}=00000000"],
                          peek=[TX_LEVEL, sta + 8, fxo + FXO["sent"]], every=1, snap=s1, start=c1, host=False)
        rp = reports(st)
        gone = next((c for c, v in rows if v[0] != lvl), None)      # the M the ring's fill first moved (another sender's message)
        up = next((v[0] for c, v in rows if v[0] != lvl), None)
        # the UI ticks before the one that sent the report: each found the ring above the ceiling and deferred it. How many
        # meet the poked fill (it stands about 1.2 ticks) depends on the UI tick's phase at the restore: 1 when the tick
        # runs late after the restore, 2 when it runs right after it
        at = next((v[1] for c, v in rows if v[2] != sent0), None)
        r = dict(deferred=fx_peek(e, s, "deferred"), sent=fx_peek(e, s, "sent") - sent0, first=rp[0][0] if rp else None, gone=gone,
                 extra=(up - lvl) if up is not None and up > lvl else 0, others=sorted({(m[4], m[5], m[6], len(m)) for c, m in st if c <= 30 and not (m[4] == 0x2d and m[6] == 0x6e)}),
                 before=(at - tick0 - 1) if at is not None else None)
        print(f"    fill {lvl}: it moved at {gone} M (by {r['extra']}), first report at {r['first']} M, "
              f"deferred {r['deferred']}, sent {r['sent']}, ticks before the sending one {r['before']}, other messages in the first 30 M {r['others']}")
        return r

    def waited(r):
        """deferred, counted at every tick that held it, and sent by the next (nothing lost): the poked fill stands at most 2 ticks"""
        return r["sent"] >= 1 and r["before"] is not None and 1 <= r["before"] <= 2 and r["deferred"] == r["before"]
    hi = case(3000)
    extra = hi["extra"]
    at = case(FXO_CEIL - 124 - extra)
    over = case(FXO_CEIL - 123 - extra)
    ck("ceil: at 3000 bytes (above the report's ceiling, below the 3800 / 4091 senders') the report is deferred, counted, and the next "
       "tick sends it", waited(hi) and extra > 0, hi)
    ck(f"ceil: at {FXO_CEIL - 124 - extra} bytes (+ {extra} of another sender's + 124 = the ceiling) the report goes at the first tick, "
       f"nothing deferred", at["deferred"] == 0 and at["sent"] >= 1 and at["before"] == 0, at)
    ck(f"ceil: at {FXO_CEIL - 123 - extra} bytes (one byte more) the report is deferred, counted, and the next tick sends it "
       f"(nothing lost)", waited(over), over)
    ck("ceil: at 3000 bytes another sender's message (the ring's fill moved) went while the report waited: the others' ceilings are higher",
       hi["extra"] > 0 and hi["others"] and hi["deferred"] >= 1, hi)


def t_pend(e):
    """a request that arrives while a hello is stuck pending is kept and answered after the hello, not dropped. The stock dump
    flag (TX_SYSEX) is poked on in a continued run (the stock sender clears it again about a UI tick on): the re-hello cannot go in
    the first tick, the ON is already in; the hello goes at the next tick, the answer follows it, the mode is on, reports flow"""
    fxo = fxo_at(e)
    if not fxo:
        return
    s1 = e.run("fxo-pend-base", 300, [], save=True, host=True)
    c1 = e.clock + 300
    s, rows, st = run(e, "fxo-pend", 300, [(1, "usb", REHELLO), (2, "usb", ON)], peek=[TX_SYSEX], every=1, snap=s1, start=c1,
                      host=False, extra=["--poke", f"{TX_SYSEX:x}=00000001"])
    held = [c for c, v in rows if v[0] == 1]
    hs = [c for c, m in st if len(m) > 4 and m[4] == 0x35]
    ans = answers6d(st)
    rp = reports(st)
    print(f"    the dump flag stood {len(held)} status lines (to {held[-1:]}), hello out at {hs}, 6D answers {[(c, x['mode']) for c, x in ans]}, "
          f"reports {len(rp)}, mode {fx_peek(e, s, 'mode')}, ons {fx_peek(e, s, 'ons')}")
    ck("pend: the re-hello waited for the flag (out after it cleared)", held and hs and hs[0] >= held[-1], (held[-1:], hs))
    ck("pend: the ON that came meanwhile is answered after the hello (state: mode 1, ons 1), once",
       hs and len(ans) == 1 and ans[0][1]["mode"] == 1 and ans[0][1]["c"][0] == 1 and ans[0][0] >= hs[0], (hs, ans[:1]))
    ck("pend: the mode is on, its first report (a full one) follows the answer, then the beat", fx_peek(e, s, "mode") == 1 and len(rp) >= 2 and rp[0][0] >= ans[0][0] if ans else False,
       len(rp))   # (nothing changes: the full report, then the one-second beat)


NULL_ON_AT = 5            # M into a quiet window: the ON (the host message, so its handling is inside the window)


def t_null(e):
    """the codec's output with the mode on equals the output with it off, each window from one snapshot

    Each history (base-rs: the base project 1 s after an RS trig; A-stop: project A 2 s after STOP; A-play: project A
    playing) is taken once, with the mode off. Each window then runs twice from the same snapshot: as it is, and with the
    mode switched on at the window's start. In the quiet windows the switch is the host's ON (NULL_ON_AT: the command's
    handling and the reports are inside the window); while playing ON is refused, so the A-play window has the mode poked
    on before its first instruction (the first UI tick sends a full report). Nothing differs before the window, so no live
    input can race the UI task's extra work: a pad hit taken by the UI task lands in the next audio block, and UI work
    ahead of it in the same tick (the report's, or any other) can move it by one block (32 frames), which a history with
    the mode on would carry into the windows through the delay. The two runs of a window go from one point (U.aligned:
    the link guard's cut for both or for neither). The quiet windows compare all 16 channels, A-play the
    channels 0..11 (skips_emu.t_null: the FX returns 12..15 move with the analog model's timing while voices change).
    The mode is report_mode's: the report alone."""
    fxo = fxo_at(e)
    if not fxo:
        return
    import lag_emu as L
    rm = report_mode(e)
    card = os.path.join(e.tmp, "fxo-null.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    rs = e.run("fxo-null-rs", 330, [(40, "press", "RS")], save=True, card=card)
    ev, t = S.project(100, {3, 4}, {0, 1, 2})
    play = e.run("fxo-null-A", t, ev, save=True, card=card, extra=L.sample_pokes())
    tp = e.clock + t
    stop = e.run("fxo-null-stop", 400, [(10, "press", "STOP")], save=True, snap=play, start=tp, card=card)
    res = {}
    for name, snap, st, evs, quiet in (("base-rs", rs, e.clock + 330, S.UI_EVENTS, True), ("A-stop", stop, tp + 400, S.UI_EVENTS, True),
                                       ("A-play", play, tp, S.PLAY_EVENTS, False)):
        ck(f"null {name}: the history has the mode off and no report sent", fx_peek(e, snap, "mode") == 0 and fx_peek(e, snap, "sent") == 0,
           (fx_peek(e, snap, "mode"), fx_peek(e, snap, "sent")))
        def go(mode, at_cut):
            wav = os.path.join(e.tmp, f"fxo-null-{name}-{mode}.wav")
            on, pk = [], []
            if mode == "on" and quiet:
                on = [(NULL_ON_AT, "usb", op(rm))]
            elif mode == "on":
                pk = ["--poke", f"{fxo + FXO['mode']:x}={rm:08x}", "--poke", f"{fxo + FXO['valid']:x}=00000000"]
            end = e.run(f"fxo-null-{name}-{mode}-w", S.NULL_W, on + evs, save=True, snap=snap, start=st, card=card,
                        extra=pk + ["--wav", wav], at_cut=at_cut)
            return S.wav_data(wav), fx_peek(e, end, "mode"), fx_peek(e, end, "sent")
        for mode, r in U.aligned(e, ("off", "on"), go).items():
            res[(name, mode)] = r
    for name, quiet in (("base-rs", True), ("A-stop", True), ("A-play", False)):
        a, b = res[(name, "off")], res[(name, "on")]
        ck(f"null {name}: the mode is {rm} in the on window (and reports went out), off in the off window", b[1] == rm and b[2] and
           a[1] == 0 and not a[2], (a[1:], b[1:]))
        ck(f"null {name}: two outputs of the same length", len(a[0]) == len(b[0]) > 0, (len(a[0]), len(b[0])))
        dch, dn = S.wav_diff(a[0], b[0])
        print(f"    {name}: on vs off: {dn} words differ in channels {dch}")
        bad = [c for c in dch if quiet or c < 12]
        ck(f"null {name}: {'all 16 channels' if quiet else 'channels 0..11'} equal bit for bit with the mode on", not bad, (dch, dn))


# ---------------------------------------------------------------------------------------------------- stopped offsets
# Stopped, a report word is the live kit's word plus the live offsets the stage adds to it (PERF, LFO, pm offset, the
# routes): kit + (effective - smoother state >> 16), |d| <= 1 taken as 0; a word under an engaged scene lock is the
# effective word itself (a later stage replaces it); clamped to 0..0x7fff.

P = U.P
STATE_A = 0x8000ee84       # the smoother's state, u32 [g], value << 16 (what stage A follows; a trig snaps it)
ROUTES = 0x8000ebbc        # stage G (PERF): 48 x {amount s16 8.8, g u16}; their macro at SRCS (u8 x 48)
SRCS = 0x8000ec7c
SCN_GATE = 0x8000fce8      # stage D: a scene engaged; its 48 locks' g (u16) at SCN_G
SCN_G = 0x8000ecac


class Wd:
    """a report word: the FX track's word w, a voice track t's DEL / REV / PAN (w 40, 41, 38)"""

    def __init__(self, name, t, w):
        self.name, self.t, self.w = name, t, w
        self.g = 26 + 42 * t + w
        self.eff = ARR + 84 * t + 2 * w
        self.trig = TRIGA + 84 * t + 2 * w

    def kit(self, lk):
        return lk + (1866 + 2 * self.w if self.t == 12 else 62 + 152 * self.t + 2 * self.w)

    def rep(self, r):
        return r["fx"][self.w - 9] if self.t == 12 else r["tr"][self.t][{40: 0, 41: 1, 38: 2}[self.w]]


WD = {n: Wd(n, 12, w) for n, w in dict(TIM=9, DVOL=16, RDEC=20, RVOL=25).items()}
WD["DEL"] = Wd("DEL", 0, 40)
WD["RROUTE"] = Wd("RROUTE", 12, 26)       # (the last FX index, 17)
WD["REV5"] = Wd("REV5", 5, 41)
WD["PAN11"] = Wd("PAN11", 11, 38)          # (the last report index, 54)


def live_kit(e, snap=None):
    return X.LIVE_KIT0 + 2531 * (u32(e.peek(snap or e.snap, 0x800067b8, 4)) & 127)


def scene_locks(lk, locks):
    """the live kit's 48 scene locks (kit + 2190, 5 B: value u16, track s8, index u8, scene u8): scene 0 locks each
    (Wd, value) of `locks`; the rest a scene that never engages"""
    d = bytearray()
    for wd, v in locks:
        d += bytes([v >> 8, v & 0xff, wd.t, wd.w, 0])
    for i in range(48 - len(locks)):
        d += bytes([0, 0, 0xff, 0, 0xfe])
    return {lk + 2190: bytes(d)}


def perf_routes(routes):
    """stage G's route table poked: route i = macro 12 (source 11) x amount onto the word"""
    ed = {}
    for i, (wd, amt) in enumerate(routes):
        ed[ROUTES + 4 * i] = (amt & 0xffff).to_bytes(2, "big") + wd.g.to_bytes(2, "big")
        ed[SRCS + i] = bytes([11])
    return ed


def near(a, b, tol=2):
    return a is not None and b is not None and abs(a - b) <= tol


def eff_of(e, s, wd):
    return w16(e, s, wd.eff)


def state_of(e, s, wd):
    return u32(e.peek(s, STATE_A + 4 * wd.g, 4)) >> 16


def stop_run(e, name, words, ed=None, ev=(), length=600, **kw):
    """the report alone switched on at HOST_AT (stopped); words {Wd: (kit, trig)}: the live kit's word and the trig array's
    (kit != trig: as after LOAD KIT before the FX track's first trig); ed: more pokes. -> (snap, rows, stamped, reports)"""
    lk = live_kit(e)
    d = dict(ed or {})
    for wd, (vk, vt) in words.items():
        d[wd.kit(lk)] = vk.to_bytes(2, "big")
        d[wd.trig] = vt.to_bytes(2, "big")
    pk = X.pokes(e, e.snap, d)
    evs = sorted([(HOST_AT, "usb", op(report_mode(e)))] + list(ev), key=lambda x: x[0])
    s, rows, st = run(e, name, length, evs, extra=pk + list(kw.pop("extra", [])), **kw)
    ck(f"{name}: the port-up hello came before the report's switch", *hello_before(st))
    return s, rows, st, reports(st)


def t_stopscene(e):
    """stopped, a scene lock on DEL (track 1) and RVOL, the kit's words not the trig array's: the report carries the scene's
    values (stage D replaces the word), not the kit's; a word with no source stays the kit's"""
    fxo_at(e)
    dl, rv, tim = WD["DEL"], WD["RVOL"], WD["TIM"]
    more = [(WD["RROUTE"], 0x0100, 0x0000), (WD["REV5"], 0x4400, 0x1200), (WD["PAN11"], 0x6600, 0x2200)]   # (word, scene, kit)
    lk = live_kit(e)
    ed = scene_locks(lk, [(dl, 0x5a00), (rv, 0x1a00)] + [(wd, sv) for wd, sv, kv in more])
    words = {dl: (0x5000, 0x2e00), rv: (0x4000, 0x2e00), tim: (0x3200, 0x2400)}
    words.update({wd: (kv, 0x3000) for wd, sv, kv in more})
    s, rows, st, rp = stop_run(e, "fxo-stopscene", words, ed, [(150, "usb", P.host_cmd(P.HOST_SCENE, 1))], length=500)
    late = [r for c, r in rp if c >= 250]
    print(f"    scene gate {u32(e.peek(s, SCN_GATE, 4))}; eff DEL {eff_of(e, s, dl):04x} RVOL {eff_of(e, s, rv):04x} TIM {eff_of(e, s, tim):04x}; "
          f"last report DEL {dl.rep(late[-1]):04x} RVOL {rv.rep(late[-1]):04x} TIM {tim.rep(late[-1]):04x}" if late else "    no report")
    ck("stopscene: the scene is engaged (stage D's gate) and the effective words hold the scene's values",
       u32(e.peek(s, SCN_GATE, 4)) != 0 and eff_of(e, s, dl) == 0x5a00 and eff_of(e, s, rv) == 0x1a00,
       (u32(e.peek(s, SCN_GATE, 4)), hex(eff_of(e, s, dl)), hex(eff_of(e, s, rv))))
    ck("stopscene: reports came while stopped", bool(late))
    if not late:
        return
    ck("stopscene: every report after the scene holds DEL = the scene's 5a00 (not the kit's 5000)", all(dl.rep(r) == 0x5a00 for r in late),
       sorted({hex(dl.rep(r)) for r in late}))
    ck("stopscene: and RVOL = the scene's 1a00 (not the kit's 4000)", all(rv.rep(r) == 0x1a00 for r in late),
       sorted({hex(rv.rep(r)) for r in late}))
    ck("stopscene: TIM (no source) is the kit's 3200 (not the trig array's 2400)", all(tim.rep(r) == 0x3200 for r in late),
       sorted({hex(tim.rep(r)) for r in late}))
    for wd, sv, kv in more:
        ck(f"stopscene: {wd.name} (g {wd.g}) is the scene's {sv:04x} (not the kit's {kv:04x}): the lock's report index",
           eff_of(e, s, wd) == sv and all(wd.rep(r) == sv for r in late), (hex(eff_of(e, s, wd)), sorted({hex(wd.rep(r)) for r in late})))


def t_stopperf(e):
    """stopped, PERF routes on TIM (fresh: kit = trig array) and DVOL (stale: kit != trig array), macro 12 up by the host:
    report = kit + the route's offset (0x3200); macro back down: the kit's words"""
    fxo_at(e)
    tim, dv = WD["TIM"], WD["DVOL"]
    ed = perf_routes([(tim, 0x4000), (dv, 0x4000)])
    ev = [(150, "usb", P.host_cmd(P.HOST_PERF, 12, 100)), (450, "usb", P.host_cmd(P.HOST_PERF, 12, 0))]
    s, rows, st, rp = stop_run(e, "fxo-stopperf", {tim: (0x2e00, 0x2e00), dv: (0x1000, 0x2e00)}, ed, ev, length=800,
                               peek=[tim.eff & ~3, dv.eff & ~3])
    up = [r for c, r in rp if 250 <= c < 450]
    down = [r for c, r in rp if c >= 550]
    print(f"    macro up: TIM {sorted({hex(tim.rep(r)) for r in up})} DVOL {sorted({hex(dv.rep(r)) for r in up})}; "
          f"down: TIM {sorted({hex(tim.rep(r)) for r in down})} DVOL {sorted({hex(dv.rep(r)) for r in down})}")
    ck("stopperf: reports with the macro up and after it went down", bool(up) and bool(down), (len(up), len(down)))
    ck("stopperf: macro up, TIM (kit = trig 2e00) is kit + 0x3200 = 6000", up and all(near(tim.rep(r), 0x6000) for r in up),
       sorted({hex(tim.rep(r)) for r in up}))
    ck("stopperf: macro up, DVOL (kit 1000, trig 2e00) is the kit + 0x3200 = 4200 (not the stage's 6000, not the kit's 1000)",
       up and all(near(dv.rep(r), 0x4200) for r in up), sorted({hex(dv.rep(r)) for r in up}))
    ck("stopperf: macro down, the kit's words again (TIM 2e00, DVOL 1000)", down and all(tim.rep(r) == 0x2e00 and dv.rep(r) == 0x1000
       for r in down), [(hex(tim.rep(r)), hex(dv.rep(r))) for r in down][:3])


def t_stoplfo(e):
    """an LFO on RDEC, stopped (the LFO free-runs): the reports follow the effective word (kit = trig array, so it is
    the truth), each within about a tick of it; at most one a UI tick; nothing deferred"""
    fxo_at(e)
    rd = WD["RDEC"]
    base = TRIGA + 84 * 12
    ed = {base + 4: (0).to_bytes(2, "big"), base + 8: (rd.w << 8).to_bytes(2, "big"), base + 10: (0x7000).to_bytes(2, "big"),
          base + 16: (0x4a00).to_bytes(2, "big")}
    s, rows, st, rp = stop_run(e, "fxo-stoplfo", {rd: (0x3c00, 0x3c00)}, ed, length=700, peek=[rd.eff & ~3], every=2)
    sh = 0 if rd.eff % 4 else 16
    eff = [(c, (v[0] >> sh) & 0xffff) for c, v in rows]
    win = [(c, rd.rep(r)) for c, r in rp if 250 <= c < 650]
    vals = {v for c, v in win}
    lo, hi = min(v for c, v in eff if c >= 200), max(v for c, v in eff if c >= 200)
    print(f"    eff RDEC {lo:04x}..{hi:04x}; {len(win)} reports in 2 s, {len(vals)} distinct values")
    ck("stoplfo: the LFO moves the effective word by more than 0x800 while stopped", hi - lo > 0x800, (hex(lo), hex(hi)))
    ck("stoplfo: the report moves with it: more than 10 distinct RDEC values in 2 s", len(vals) > 10, len(vals))
    ck("stoplfo: about 20 reports a second, at most one a UI tick", 15 <= len(win) <= 41 and
       all(b - a >= TICK - 3 for (a, x), (b, y) in zip(win, win[1:])), (len(win), [c for c, v in win][:6]))
    bad = lfo_band(eff, win)
    ck("stoplfo: each report's RDEC is the effective word of the tick it was built in (within its range over that tick)", not bad, bad[:4])
    ck("stoplfo: no report deferred", fx_peek(e, s, "deferred") == 0, fx_peek(e, s, "deferred"))


def lfo_band(eff, win):
    """stoplfo's check: [(M, effective word)] sampled every 2 M, [(M, report's word)] -> the reports outside the range the
    effective word took over the two ticks before (each one's within its tick). The triangle can turn between two
    samples, past both by up to half the step between them: the band is the samples' range widened by half the largest
    step between neighbouring samples in it (+ 0x10), and at least 0x40. A tick's move (5 samples) is far more."""
    bad = []
    for c, v in win:
        near = [x for cc, x in eff if c - 2 * TICK - 2 <= cc <= c + 2]
        step = max((abs(b - a) for a, b in zip(near, near[1:])), default=0)
        m = max(0x40, step // 2 + 0x10)
        if not near or not (min(near) - m <= v <= max(near) + m):
            bad.append((c, hex(v), hex(m), [hex(x) for x in near]))
    return bad


def t_stopband(e):
    """stoplfo's band on rows dumped from a run whose report at 372 M caught the triangle's turn between two samples
    (tools/emu/fixtures/stoplfo-rows.json): every report passes; at the turn a report 0x200 under it fails, and the
    band's edge is exact (the lowest sample less half the step and 0x10 passes, one under fails)"""
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "stoplfo-rows.json")))
    eff, win = [tuple(x) for x in d["eff"]], [tuple(x) for x in d["rep"]]
    c = 372
    near = [x for cc, x in eff if c - 2 * TICK - 2 <= cc <= c + 2]
    edge = min(near) - max((abs(b - a) for a, b in zip(near, near[1:])), default=0) // 2 - 0x10
    print(f"    {len(eff)} samples, {len(win)} reports; at {c} M the report {dict(win).get(c, 0):#x}, the samples' lowest "
          f"{min(near):#x}, the band's edge {edge:#x}")
    ck(f"stopband: the dumped rows pass, the report at the turn ({c} M) too", c in dict(win) and not lfo_band(eff, win),
       lfo_band(eff, win)[:2])
    ck("stopband: at the turn a report 0x200 under it fails; the band's edge passes, one under it fails",
       lfo_band(eff, [(c, dict(win)[c] - 0x200)]) and not lfo_band(eff, [(c, edge)]) and lfo_band(eff, [(c, edge - 1)]),
       (lfo_band(eff, [(c, dict(win)[c] - 0x200)]), lfo_band(eff, [(c, edge - 1)])))


def t_stopkit(e):
    """(the probe's kitsw) a pattern on another kit, stopped; the new kit with a scene lock on RDEC (6a00) and a PERF route
    TIM += macro 12 x 0x2000 (macro 100: +0x1900): before PLAY the report is TIM 4200 + 1900 = 5b00 and RDEC 6a00 while the
    array still holds the old kit's; after PLAY the same, no step"""
    fxo_at(e)
    s0, card = kit_boot(e, "fxo-stopkit")
    a2 = X.ST_PAT + 13101 * 2
    kit1 = e.peek(e.snap, a2 + 0x3325, 1)[0]
    k1 = X.LIVE_KIT0 + 2531 * kit1
    new = {w: ((w * 7 + 3) & 0x7f) << 8 for w in range(9, 27)}
    new[18] = 0x0100
    new[26] = 0
    ed = {k1 + 1866 + 2 * w: v.to_bytes(2, "big") for w, v in new.items()}
    ed.update(scene_locks(k1, [(WD["RDEC"], 0x6a00)]))
    ed[k1 + 0x97e] = b"\x00"                 # the kit's active scene: 0, engaged at the load
    pr = bytearray(bytes([0x20, 0x00, 12, 9, 11]))   # the kit's PERF route 0 (kit + 1950, 5 B: amount, track, index, macro)
    for i in range(47):
        pr += bytes([0, 0, 0xff, 0, 0xff])
    ed[k1 + 1950] = bytes(pr)
    pk = X.pokes(e, s0, ed)
    sw, play = 300, 1600
    ev = [(150, "usb", op(report_mode(e))), (200, "usb", P.host_cmd(P.HOST_PERF, 12, 100)), (sw, "press", "BANK_A:200M"),
          (sw + 50, "press", "T2"), (play, "press", "PLAY")]
    ev.sort(key=lambda x: x[0])
    tim, rd = WD["TIM"], WD["RDEC"]
    s, rows, st = run(e, "fxo-stopkit-run", play + 500, ev, peek=[tim.trig & ~3], extra=pk, snap=s0, start=4400, card=card)
    rp = reports(st)
    mid = [(c, tim.rep(r), rd.rep(r)) for c, r in rp if sw + 150 <= c < play]
    after = [(c, tim.rep(r), rd.rep(r)) for c, r in rp if c >= play + 50]
    ta = first_at(rows, 0, lambda x: (x >> (0 if tim.trig % 4 else 16) & 0xffff) == new[9], sw)
    print(f"    kit {kit1}; before PLAY {sorted({(hex(a), hex(b)) for c, a, b in mid})}; after {sorted({(hex(a), hex(b)) for c, a, b in after})}; "
          f"the array took the new TIM at {ta}")
    ck("stopkit: A02 is on a kit other than 0, the array keeps the old kit's TIM until PLAY", kit1 != 0 and (ta is None or ta >= play), (kit1, ta))
    ck("stopkit: reports before and after PLAY", bool(mid) and bool(after), (len(mid), len(after)))
    ck("stopkit: before PLAY TIM is the new kit's 4200 + the PERF route's 1900 = 5b00", mid and all(near(a, 0x5b00) for c, a, b in mid),
       sorted({hex(a) for c, a, b in mid}))
    ck("stopkit: before PLAY RDEC is the scene's 6a00 (not the kit's 0f00, not 0f00 + an offset)", mid and all(b == 0x6a00 for c, a, b in mid),
       sorted({hex(b) for c, a, b in mid}))
    ck("stopkit: after PLAY the same words (no step at PLAY)", after and all(near(a, 0x5b00) and b == 0x6a00 for c, a, b in after),
       sorted({(hex(a), hex(b)) for c, a, b in after}))


def torn_pc(e):
    """the PC right after the stopped branch's effective-word load (the pair's PMO_EFF read, next to the PMO_STATE read), from the
    build's 0026 object (objdump): in fxo_off (its own function since x36d) or, before it, inlined in fxo_tick; None when not found"""
    o = os.path.join(U.ROOT, "build", "elek", e.tag, "mods", "rytm-sidecar", "out", "rytm-sidecar.work", "0026-remote-ui.s.o")
    if not os.path.exists(o):
        return None
    dis = subprocess.run(["m68k-elf-objdump", "-d", o], capture_output=True, text=True).stdout.splitlines()
    for fn in ("fxo_off", "fxo_tick"):
        at = elek_sym(e, f"rytm-0026-remote-ui:{fn}")
        if not at:
            continue
        ins, base, on = [], None, False
        for ln in dis:
            if ln.endswith(f"<{fn}>:"):
                on, base = True, int(ln.split()[0], 16)
                continue
            if on and ln.strip().endswith(">:"):
                break
            m = re.match(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4} ?)+\s+(\S+)\s*(.*)$", ln)
            if on and m:
                ins.append((int(m.group(1), 16), m.group(2), m.group(3)))
        st = [i for i, (a, mn, op) in enumerate(ins) if "-2147422588" in op]          # #0x8000ee84 (PMO_STATE)
        for j in st:
            ef = [i for i in range(max(0, j - 6), min(len(ins), j + 6)) if "-2147420300" in ins[i][2]]   # #0x8000f774 (PMO_EFF)
            for i in ef:
                for k in range(i + 1, min(len(ins) - 1, i + 6)):
                    a, mn, op = ins[k]
                    if mn in ("movew", "moveaw", "mvzw", "mvsw") and re.match(r"%a\d@,", op):
                        return at + (ins[k + 1][0] - base)
    return None


def t_stoptorn(e):
    """An audio block between the stopped branch's two loads: stopped at the instruction right after its effective-word
    load, the smoother's state and the effective word poked one glide step on (what that block would write), the rest of the tick
    run: the report built in that tick has no step against the glide (the old build: kit - step; now the word keeps its last
    report's value, the next tick reports it)"""
    fxo = fxo_at(e)
    tim = WD["TIM"]
    pc = torn_pc(e)
    ck("stoptorn: the pair's load found in fxo_tick (objdump of the build's 0026 object)", pc is not None)
    if pc is None:
        return
    lk = live_kit(e)
    pk = X.pokes(e, e.snap, {tim.kit(lk): (0x2e00).to_bytes(2, "big"), tim.trig: (0x2e00).to_bytes(2, "big")})
    s0, rows, st = run(e, "fxo-stoptorn-0", 400, [(HOST_AT, "usb", op(report_mode(e)))], extra=pk)
    ck("stoptorn: the port-up hello came before the report's switch", *hello_before(st))
    ck("stoptorn: settled: a report sent (valid), TIM's effective word 2e00, its state 2e00 +/- 1", fx_peek(e, s0, "valid") == 1 and
       near(state_of(e, s0, tim), 0x2e00, 1) and eff_of(e, s0, tim) == 0x2e00, (fx_peek(e, s0, "valid"), hex(state_of(e, s0, tim)), hex(eff_of(e, s0, tim))))
    c0 = e.clock + 400
    b = e.run("fxo-stoptorn-brk", 60, [], save=True, snap=s0, start=c0, extra=["--break", f"{pc:x}"])
    hit = f"BREAK at 0x{pc:08x}" in e.log
    ck(f"stoptorn: stopped at {pc:#x} (the next tick's first stopped word: TIM)", hit)
    if not hit:
        return
    sent0 = fx_peek(e, b, "sent")
    step = 0x0800
    ed = {STATE_A + 4 * tim.g: ((0x2e00 + step) << 16).to_bytes(4, "big"), tim.eff: (0x2e00 + step).to_bytes(2, "big")}
    end = e.run("fxo-stoptorn-go", 2, [], save=True, snap=b, start=c0, extra=X.pokes(e, b, ed))
    m = e.peek(end, fxo + 182, 16)
    built = m[13] << 8 | m[14] << 1
    print(f"    TIM in the report message after the tick: {built:04x}; sent {sent0} -> {fx_peek(e, end, 'sent')}")
    ck("stoptorn: the message holds TIM 2e00: no glide step against the turn (the old pair read gives 2e00 - 0800 = 2600)",
       near(built, 0x2e00), hex(built))


def t_stopknob(e):
    """stopped, the FX page's knob A turned up (TIM) and a CC down (RDEC): the report never moves against the turn
    (kit - trig array would: the trig array jumps at once, the live kit follows about 100 ms later)"""
    fxo_at(e)
    ev = [(150, "usb", op(report_mode(e))), (200, "press", "FX"), (400, "turn", ("0:+20", 3, 20))]
    tim, rd = WD["TIM"], WD["RDEC"]
    lk = live_kit(e)
    ka, kb = tim.kit(lk), rd.kit(lk)
    s, rows, st = run(e, "fxo-stopknob", 1000, ev, extra=midi(e, 700, fxcc("RDEC", 33)), every=2,
                      peek=[ka & ~3, (ka & ~3) + 4, kb & ~3, (kb & ~3) + 4])
    rp = reports(st)

    def kv(v, a, i0):
        b = v[i0].to_bytes(4, "big") + v[i0 + 1].to_bytes(4, "big")
        return int.from_bytes(b[a % 4:a % 4 + 2], "big")
    kt = {kv(v, ka, 0) & 0x7ffe for c, v in rows}
    kr = {kv(v, kb, 2) & 0x7ffe for c, v in rows}
    off = [(c, hex(tim.rep(r)), hex(rd.rep(r))) for c, r in rp
           if not any(abs(tim.rep(r) - x) <= 2 for x in kt) or not any(abs(rd.rep(r) - x) <= 2 for x in kr)]
    ck("stopknob: every report's TIM and RDEC is a value the live kit held (no source: no offset, no glide step from a torn "
       "read of the effective word and the smoother's state)", not off, off[:4])
    t0 = [tim.rep(r) for c, r in rp if c < 400]
    r0 = [rd.rep(r) for c, r in rp if c < 700]
    tt = [tim.rep(r) for c, r in rp if c >= 390]
    rr = [rd.rep(r) for c, r in rp if c >= 690]
    print(f"    TIM {[hex(x) for x in tt][:12]}; RDEC {[hex(x) for x in rr][:12]}")
    ck("stopknob: reports before and during both moves", bool(t0) and bool(r0) and bool(tt) and bool(rr))
    if not (t0 and r0 and tt and rr):
        return
    ck("stopknob: TIM never below its value before the turn and never steps down while it turns up",
       all(x >= t0[-1] for x in tt) and all(b >= a for a, b in zip(tt, tt[1:])), [hex(x) for x in tt][:12])
    ck("stopknob: TIM moved", tt[-1] > t0[-1], (hex(t0[-1]), hex(tt[-1])))
    ck("stopknob: RDEC never above its value before the CC and never steps up while it goes down",
       all(x <= r0[-1] for x in rr) and all(b <= a for a, b in zip(rr, rr[1:])), [hex(x) for x in rr][:12])
    ck("stopknob: RDEC moved to the CC's 2100", rr[-1] == 0x2100, hex(rr[-1]))


def t_stopstop(e):
    """PLAY with a scene lock (RDEC 6a00) and a PERF macro (TIM, +0x3200) on, then STOP: the words in the reports before and
    after STOP are equal (no step at STOP)"""
    fxo_at(e)
    tim, rd = WD["TIM"], WD["RDEC"]
    lk = live_kit(e)
    ed = scene_locks(lk, [(rd, 0x6a00)])
    ed.update(perf_routes([(tim, 0x4000)]))
    ev = [(150, "usb", P.host_cmd(P.HOST_SCENE, 1)), (160, "usb", P.host_cmd(P.HOST_PERF, 12, 100)), (300, "press", "PLAY"),
          (700, "press", "STOP")]
    s, rows, st, rp = stop_run(e, "fxo-stopstop", {tim: (0x2e00, 0x2e00), rd: (0x3000, 0x3000)}, ed, ev, length=1000)
    pl = [(c, tim.rep(r), rd.rep(r)) for c, r in rp if 400 <= c < 700 and r["flags"] & 1]
    sp = [(c, tim.rep(r), rd.rep(r)) for c, r in rp if c >= 720 and not r["flags"] & 1]
    print(f"    playing {sorted({(hex(a), hex(b)) for c, a, b in pl})}; stopped {sorted({(hex(a), hex(b)) for c, a, b in sp})}")
    ck("stopstop: reports while playing and after STOP", bool(pl) and bool(sp), (len(pl), len(sp)))
    if not (pl and sp):
        return
    ck("stopstop: playing, the effective words: TIM 6000 (2e00 + 3200), RDEC the scene's 6a00", near(pl[-1][1], 0x6000) and pl[-1][2] == 0x6a00,
       (hex(pl[-1][1]), hex(pl[-1][2])))
    ck("stopstop: after STOP every report has the same TIM (+/- 2) and RDEC as the last one playing",
       all(near(a, pl[-1][1]) and b == pl[-1][2] for c, a, b in sp), sorted({(hex(a), hex(b)) for c, a, b in sp}))


def t_stopclamp(e):
    """the range ends, stopped: kit + offset over 0x7fff reports 0x7ffe, under 0 reports 0 (not the word wrapped); the known
    limit: an offset that saturated the trig array's word is not recovered (Vt 7000 + 3200 -> 7fff: d = 0fff)"""
    fxo_at(e)
    tim, dv, rd = WD["TIM"], WD["DVOL"], WD["RDEC"]
    ed = perf_routes([(tim, 0x4000), (dv, -0x4000), (rd, 0x4000)])
    ev = [(150, "usb", P.host_cmd(P.HOST_PERF, 12, 100))]
    s, rows, st, rp = stop_run(e, "fxo-stopclamp", {tim: (0x6000, 0x2e00), dv: (0x1000, 0x5000), rd: (0x1000, 0x7000)}, ed, ev, length=450)
    late = [r for c, r in rp if c >= 250]
    print(f"    TIM {sorted({hex(tim.rep(r)) for r in late})} DVOL {sorted({hex(dv.rep(r)) for r in late})} RDEC {sorted({hex(rd.rep(r)) for r in late})}")
    ck("stopclamp: reports came", bool(late))
    if not late:
        return
    ck("stopclamp: TIM kit 6000 + 3200 is clamped to 7ffe (not 9200 wrapped to 1200)", all(tim.rep(r) == 0x7ffe for r in late),
       sorted({hex(tim.rep(r)) for r in late}))
    ck("stopclamp: DVOL kit 1000 - 3200 is clamped to 0", all(dv.rep(r) == 0 for r in late), sorted({hex(dv.rep(r)) for r in late}))
    ck("stopclamp: (known limit) RDEC kit 1000 with the trig array's 7000 + 3200 saturated: 1000 + 0fff = 1ffe",
       all(near(rd.rep(r), 0x1ffe) for r in late), sorted({hex(rd.rep(r)) for r in late}))


def t_stoppm(e):
    """stopped, the host's pm OFFSET (+600: +0x960) on TIM (stale: kit 5000, trig 2e00) and DEL (fresh): the report is the
    kit + the offset; the pm OVERRIDE (mix 127) on RDEC with the array fresh: the override's value (the stage's word)"""
    import pm_emu as PM
    fxo_at(e)
    tim, dl, rd = WD["TIM"], WD["DEL"], WD["RDEC"]
    k = PM.kit_of(e, e.snap)
    ev = []
    for at in range(170, 580, 20):
        ev.append((at, "usb", PM.off_msg(k, 0, [(tim.t, tim.w, 600), (dl.t, dl.w, 600)])))
        ev.append((at + 1, "usb", PM.ovr_msg(k, 0, [(rd.t, rd.w, 12000, 127, 1)])))
    s, rows, st, rp = stop_run(e, "fxo-stoppm", {tim: (0x5000, 0x2e00), dl: (0x2e00, 0x2e00), rd: (0x2000, 0x2000)}, ev=ev, length=600)
    late = [r for c, r in rp if 300 <= c < 580]
    want_rd = eff_of(e, s, rd)
    print(f"    TIM {sorted({hex(tim.rep(r)) for r in late})} DEL {sorted({hex(dl.rep(r)) for r in late})} RDEC {sorted({hex(rd.rep(r)) for r in late})}; "
          f"eff TIM {eff_of(e, s, tim):04x} RDEC {want_rd:04x}")
    ck("stoppm: reports came", bool(late))
    if not late:
        return
    ck("stoppm: TIM is the kit's 5000 + the offset 0960 = 5960", all(near(tim.rep(r), 0x5960) for r in late), sorted({hex(tim.rep(r)) for r in late}))
    ck("stoppm: DEL is 2e00 + 0960 = 3760", all(near(dl.rep(r), 0x3760) for r in late), sorted({hex(dl.rep(r)) for r in late}))
    ck("stoppm: RDEC (an override, the array fresh) is the stage's word", want_rd != 0x2000 and all(near(rd.rep(r), want_rd & 0x7ffe) for r in late),
       (hex(want_rd), sorted({hex(rd.rep(r)) for r in late})))


# ---------------------------------------------------------------------------------------------------- cost / patches

CST_ON_AT = 150          # M after the run's start: the port-up hello is out at about 100


def timing_missing():
    t = os.environ.get("RYTM_EMU_TIMING") or os.path.join(os.path.dirname(os.path.abspath(U.EMU)), "rytm-emu-timing")
    return None if os.path.exists(os.path.join(t, "target", "release", "dtboot")) else f"no timing emulator at {t}"


def turns(at, n=100):
    """the FX page's knob A turned up and down, one step a UI tick: the delay time changes every tick"""
    return [(at - 20, "press", "FX")] + [(at + TICK * i, "turn", ("0:+20" if i % 2 == 0 else "0:-20", 1, 4)) for i in range(n)]


def states_on(x, rm=1):
    """level_states' project A, but with the mode rm switched on before PLAY: [(name, snapshot, clock)]"""
    import lag_emu as L
    ev, t = S.project(100, **S.LEVEL_PROJ["A"])
    p = x.run("fxo-level-A-play", t, [(150, "usb", op(rm))] + ev, save=True, extra=L.sample_pokes())
    s = x.run("fxo-level-A-stop", 400, [(10, "press", "STOP")], save=True, snap=p, start=x.clock + t)
    ck(f"cost: the mode is {rm} in project A's snapshots (switched on before PLAY)", fx_peek(x, p, "mode") == rm and
       fx_peek(x, s, "mode") == rm, (fx_peek(x, p, "mode"), fx_peek(x, s, "mode")))
    return [("A stop", s, x.clock + t + 400), ("A play", p, x.clock + t)]


def clean(x, snap):
    """fxo_tick's own time as the build keeps it (TIMER counts, the 132 MHz bus clock): (sum, longest, calls) of the calls no audio block
    ran inside and (calls, longest) of all of them, at the end of a run"""
    a = elek_sym(x, "rytm-0026-remote-ui:fxo")
    if a is None:
        return None
    b = x.peek(snap, a + FXO["t_sum"], 20)
    return u32(b, 0), u32(b, 4), u32(b, 8), u32(b, 12), u32(b, 16)


def t_cost(e):
    """the audio interrupt's instructions a call with the mode off and on (and the build before); the UI task's time"""
    why = timing_missing()
    if why:
        raise S.NoTiming(why)
    shim = S.cost_shim(e)
    os.makedirs(os.path.join(U.ROOT, "build", "suites"), exist_ok=True)
    log = open(os.path.join(U.ROOT, "build", "suites", f"fxo-cost-{e.tag}.log"), "w")
    base = os.environ.get("FXO_BASE")
    ck("cost: the build has fxo_tick and its time counters (what the UI cost is read from)", elek_sym(e, "rytm-0026-remote-ui:fxo_tick") is not None
       and elek_sym(e, "rytm-0026-remote-ui:fxo") is not None)
    res = {}
    rm = report_mode(e)

    def window(x, name, snap, c, evs):
        """a COST_W window in the timing emulator: -> dict(ins, calls, us (the interrupt), clean: the UI task's rui_tick calls
        with no audio block inside: (their mean us, their longest us, how many), mode)"""
        nm = f"fxo-cost-{x.tag}-{name.replace(' ', '-')}"
        before = clean(x, snap)
        r = S.trun(x, shim, nm, S.COST_W, evs, fn=S.ISR, end=S.ISR_END, snap=snap, start=c, save=True)
        after = clean(x, r["snap"]) if r.get("snap") else None
        d = dict(ins=r.get("ins"), calls=r.get("calls"), us=r.get("us"), mode=fx_peek(x, r["snap"], "mode") if r.get("snap") else None)
        if before and after and after[2] > before[2]:
            n = after[2] - before[2]
            d["clean"] = ((after[0] - before[0]) / n / 132.0, after[1] / 132.0, n, after[4] / 132.0)
        line = (f"{x.tag} {name}: the audio interrupt {d['ins']} instr a call ({d['us']} us, {d['calls']} calls); rui_tick, calls with no audio "
                f"block inside: {d.get('clean') and tuple(round(v, 2) for v in d['clean'])}; mode {d['mode']}")
        print("    " + line)
        log.write(line + "\n")
        log.flush()
        return d

    tags = [e] + ([Emu(base)] if base else [])
    for x in tags:
        off_states = [("idle stop", x.snap, x.clock)] + [(f"A {k}", snap, c0) for k, snap, c0 in S.level_states(x, "A")]
        for name, snap, c in off_states:
            res[(x.tag, name, "off")] = window(x, f"{name} off", snap, c, [])
            if x is e:
                res[(x.tag, name, "off+turns")] = window(x, f"{name} off turning", snap, c, turns(CST_ON_AT + 40))
    for name, snap, c in [("idle stop", None, None)] + states_on(e, rm):
        evs = []
        if snap is None:   # the idle base: ON at the start of the window (stopped)
            evs, snap, c = [(CST_ON_AT, "usb", op(rm))], e.snap, e.clock
        res[(e.tag, name, "on")] = window(e, f"{name} on", snap, c, evs)
        res[(e.tag, name, "on+turns")] = window(e, f"{name} on, a delay word changing every tick", snap, c, evs + turns(CST_ON_AT + 40))
    for name in ("idle stop", "A stop", "A play"):
        for a, b in (("off", "on"), ("off+turns", "on+turns")):
            x, y = res[(e.tag, name, a)], res[(e.tag, name, b)]
            ck(f"cost {name}: the mode {b.replace('+turns', ', a delay word changing every tick')} runs; the audio interrupt's instructions a call "
               f"equal those of the same window with it off (+-{W.ISR_TOL}), as many calls", y["mode"] == rm and x["mode"] == 0 and
               None not in (x["ins"], y["ins"]) and abs(y["ins"] - x["ins"]) <= W.ISR_TOL and x["calls"] == y["calls"],
               (x["ins"], y["ins"], x["calls"], y["calls"], y["mode"]))
            if x.get("clean") and y.get("clean"):
                dm = y["clean"][0] - x["clean"][0]
                print(f"    {name}, {b}: fxo_tick mean {x['clean'][0]:.2f} us with the mode off -> {y['clean'][0]:.2f} us on; longest {x['clean'][1]:.1f} "
                      f"-> {y['clean'][1]:.1f} us (clean), {x['clean'][3]:.1f} -> {y['clean'][3]:.1f} us (every call, audio blocks inside included)")
                log.write(f"{name} {b}: fxo_tick mean {x['clean'][0]:.2f} -> {y['clean'][0]:.2f} us, longest {x['clean'][1]:.2f} -> {y['clean'][1]:.2f} us, "
                          f"every call {x['clean'][3]:.2f} -> {y['clean'][3]:.2f} us\n")
                ck(f"cost {name}: fxo_tick with the mode on ({b}) takes at most {UI_MEAN_US} us on average and {UI_MAX_US} us at most (the "
                   f"calls no audio block ran inside)", y["clean"][0] <= UI_MEAN_US and y["clean"][1] <= UI_MAX_US,
                   (round(y["clean"][0], 1), round(y["clean"][1], 1)))
    if base:
        for name in ("idle stop", "A stop", "A play"):
            a, r = res.get((e.tag, name, "off")), res.get((base, name, "off"))
            ck(f"cost {name}: with the mode off the audio interrupt's instructions a call equal the build before the report's {base} "
               f"(+-{W.ISR_TOL})", a and r and None not in (a["ins"], r["ins"]) and abs(a["ins"] - r["ins"]) <= W.ISR_TOL,
               (a and a["ins"], r and r["ins"]))
    log.close()


def t_nopatch(e):
    """no patch site, no detour and no byte of the patched main OS differs from the build before the report, but the pointers
    into the bundle (a jump target, core's tables: they move with 0026's code)"""
    base = os.environ.get("FXO_BASE")
    ck("nopatch: FXO_BASE names the build before the change (its manifest_<tag>.json is in build/)", bool(base), "set FXO_BASE=TAG")
    if not base:
        return
    mine = json.load(open(os.path.join(e.out, "manifest.json")))
    bdir = os.path.join(U.ROOT, "build")
    p = os.path.join(bdir, "manifest_%s.json" % base)
    ck("nopatch: the reference build's manifest is there", os.path.exists(p), p)
    if not os.path.exists(p):
        return
    ref = json.load(open(p))
    key = lambda l, drop=(): sorted(json.dumps({k: v for k, v in x.items() if k not in drop}, sort_keys=True) for x in l)   # noqa: E731
    ck("nopatch: the same patches, byte for byte", key(mine["patches"]) == key(ref["patches"]), (len(mine["patches"]), len(ref["patches"])))
    ck("nopatch: the same detours (site, displaced bytes, rejoin, mod), none added, none removed or moved; the target of an elek "
       "detour is an address in the bundle and moves with the code in front of it", key(mine["detours"], ("target",)) ==
       key(ref["detours"], ("target",)), (len(mine["detours"]), len(ref["detours"])))
    ma = open(os.path.join(bdir, "mainos_%s.bin" % base), "rb").read()
    mb = open(os.path.join(bdir, "mainos_%s.bin" % e.tag), "rb").read()
    n = min(len(ma), len(mb), os.path.getsize(os.path.join(bdir, "stock_mainos.bin")))   # the stock part (the bundle's payload follows it)
    lo, hi = 0x47b40000, 0x47c00000        # the bundle's DDR area: where 0026's code, and every pointer to it, lives
    word = lambda x, k: int.from_bytes(x[k:k + 4], "big")   # noqa: E731
    covered = set()
    for k in range(n - 3):
        if lo <= word(ma, k) < hi and lo <= word(mb, k) < hi and ma[k:k + 4] != mb[k:k + 4]:
            covered |= {k, k + 1, k + 2, k + 3}
    diff = [i for i in range(n) if ma[i] != mb[i]]
    stray = [hex(0x40000400 + i) for i in diff if i not in covered]
    print(f"    {len(diff)} bytes of the patched main OS differ, {len(diff) - len(stray)} of them inside a 32-bit pointer into the bundle "
          f"in both builds; the others: {stray[:6]}")
    ck("nopatch: every byte of the patched main OS that differs lies inside a pointer into the bundle (a detour's jump target, "
       "core's event table: they move with 0026's code); no opcode differs, the audio interrupt's included", not stray, stray[:6])


TESTS = {"caps": t_caps, "off": t_off, "on": t_on, "rate": t_rate, "fields": t_fields, "fieldsk": t_fieldsk, "knob": t_knob, "kit": t_kit, "kitload": t_kitload,
         "tempo": t_tempo, "lock": t_lock, "playing": t_playing, "bad": t_bad, "drop": t_drop, "quiet": t_quiet,
         "oldhost": t_oldhost, "ring": t_ring, "ceil": t_ceil, "pend": t_pend, "null": t_null,
         "stopscene": t_stopscene, "stopperf": t_stopperf, "stoplfo": t_stoplfo, "stopband": t_stopband, "stopkit": t_stopkit, "stopknob": t_stopknob,
         "stopstop": t_stopstop, "stopclamp": t_stopclamp, "stoppm": t_stoppm, "stoptorn": t_stoptorn}
NAMED = {"cost": t_cost, "nopatch": t_nopatch}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS and t not in NAMED for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS) + "\nnamed only: " + " ".join(NAMED))
    e = Emu(sys.argv[1])
    skipped = []
    for t in names:
        f = TESTS.get(t) or NAMED[t]
        print(f"-- {t}: {f.__doc__.splitlines()[0]}")
        try:
            f(e)
        except S.NoTiming as x:
            print(f"SKIP: {t}: not run: no usable timing emulator ({x})")
            skipped.append(t)
    if U.fails:
        print(f"\nFAILED: {', '.join(U.fails)}" + (f"; SKIPPED (not run): {', '.join(skipped)}" if skipped else ""))
    elif skipped:
        print(f"\nSKIPPED (not run): {', '.join(skipped)}; the rest passed")
    else:
        print("\nALL PASS")
    sys.exit(1 if U.fails else 2 if skipped else 0)


if __name__ == "__main__":
    main()
