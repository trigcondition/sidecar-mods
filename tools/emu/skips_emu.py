#!/usr/bin/env python3
"""Emulator tests of core-ar2's exact skips, set on at boot by 0027-elekloader (mods/0027-elekloader/design.md, "The
core's exact skips on at boot"): the sample layer's skip (core_sample_skip_want), the UI's cast memo (core_ui_skip_want)
and the FX send trim (core_fx_skip_want; core's delay skip is out of the build, its site not installed: design.md 20,
"No delay skip"); and the parameter gates of our core patch param-gates.patch (core_param_skip_want, 1 in the core's
own .data: design.md 23). The skips that change the sound (core_voice_skip_want, core_reverb_clear_want, core_delay_clear_want)
stay off.

    .venv/bin/python tools/emu/skips_emu.py TAG TEST [TEST ...]      exit 0 when every check passes
    .venv/bin/python tools/emu/skips_emu.py TAG all

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Every address comes from the build's manifest
(core's symbols); the tests poke the four bytes back to 0 for the reference runs (dtboot pokes whole words: the word is
read from the snapshot first and only the byte changes).
  boot   the four bytes read 1 in the base (a cold boot and the settings), the other three and the holds 0; 1 s on the
         idle main screen moves core's counters (sample skips, cast memo hits, the three parameter gates' skips);
         core_fx_skips stays 0 (no delay skip).
  null   2 s of the codec's output (dtboot --wav, 16 channels) with the skips as booted, with the four bytes poked to
         0, and a timing control, while the UI moves (page keys): the base project with its reverb ringing after an RS
         trig, and a busy project A (lag_emu's sample waves in every slot; a pattern on all 12
         tracks; LOP and SMP on 8 tracks; DEL on 2 tracks, REV on 3) 2 s after STOP: bit for bit on all 16 channels;
         A playing (and a pad): channels 0..11 bit for bit (12..15 see t_null), but where a UI timing control moves
         them too (the pad's trig is taken by the UI task). The parameter gates alone against all off: all 16 channels
         in the quiet windows, 0..11 playing, bit for bit. The runs with the skips on must move core's counters;
         core_fx_skips never moves.
  fxblock  the FX send trim one FX block at a time (FxProbe): from a snapshot at the block's first
         instruction, the block with core_fx_skip_want as booted and poked to 0, with the same poked receive frame and
         gains, must build the same send buses and leave the delay's and the reverb's state the same, word for word (no
         timing enters, unlike null). Idle, fed (1..7 slots: core's trim and stock's loop), the delay's echo, the silence
         exit; stock's delay is called in every block (never skipped); a bite (a sending slot left out) must be seen.
  busy   the timing emulator (RYTM_EMU_TIMING, default rytm-emu-timing beside RYTM_EMU's checkout; DTEMU_TIMING=exact) on the idle
         base, 4 s: the busy figure with the skips as booted against the four bytes poked to 0 (and each skip alone,
         printed). Must fall by at least 3 points.
  heldtrig  the timing emulator, playing on the TRIG page: 4 trigs held in GRID REC while encoder D turns 30 times,
         against none (the UI redraws and asks each held trig's records and locks every frame), on the build and on
         stock 1.74 under the same settings (USB CONFIG = OVERBRIDGE, TRANSPORT SEND on: us_base.sh's, the base
         `skips_stockob_os1.74`, made here when missing). The bar (2026-12-03): STOP right after the turns
         lands in at most half of stock's latency under the same settings, so a build without the fix (about stock's
         latency) fails. The cycles the 4 held trigs add are printed, against stock's, not checked.
  fxplay  the FX returns of a playing project: 12 FX blocks in a row of project A as it plays, each from the same state
         with the send trim on and off, leave the same FX state word for word (fxblock's method on real frames).
  heldbusy  (named only) 4 held trigs on the busy projects A and B, playing: UI ticks, drawn frames and encoder
         events a second and STOP's latency, with bars against getting worse.
  paramexact  the parameter gates, one pass at a time (ParamProbe): from a snapshot at the pass's first instruction,
         the pass with the gates on and with core_param_skip_want poked to 0 must leave the same 16 registers at C's
         end and the same SRAM at G's end (but the interrupt's stack and the codec's receive ring, which the eDMA
         fills with time), on project B playing through key events (rest, a knob turning, a p-lock recorded, two MIDI
         CC bursts on 12 channels, PERF with a pad held and knobs turned, a kit reload, STOP, PLAY) and with pokes the
         keys do not reach in the emulator (random words where a slide's 13 longs are built from, and random steps; performance macros with random route
         amounts; random velocity and aftertouch route amounts with velocities and aftertouch on), where the gate that
         must run is checked to have run; a C gate that always skips must be seen on the slide (the bite).
  nolfo  no mod parameter is an LFO destination (the core trim's no-lfo-apply.patch): the LFO flag poked into every
         code of core_lock_codes and core's table remade (lock.c's `made` poked to 0), the UI moving: lfo_ok stays 0
         for every code, so no destination list offers one.
The core trim's cost bars (0027 design.md, "The core trim"): the timing emulator with its function probe
(RYTM_EMU_TIMING, default rytm-emu-timing beside RYTM_EMU's checkout, built with the probe: a 12-line addition to
the timing emulator's Probe in src/timing.rs). Without the probe, or without the timing emulator, each
cost test fails with one line that says so and the next test runs. 2 s windows, the cycle model's us:
  cost       (named only) the audio interrupt a block on the idle base and the busy project (as null's A), stopped and
             playing, and the idle busy figure, under bars about half the trim's gain below the base it started from
             (trim build 0). Absolute bars, so any later work that adds about 2.5 us to the interrupt fails it although the
             trim is intact: run it by name for a trim change, and re-baseline COST_ISR / COST_BUSY (with the new
             figures in design.md 19) after an accepted change that costs time. The per-cut bars below stay in `all`.
  costvoice  the silent-voice site and its boot snapshot (core_voice_site, core_voice_boot): at most 0.2 us a block
             (a symbol the build lacks fails, never counts 0).
  costlfo    the LFO pass, from core_lfo_apply's site to the pass's return: at most stock 1.74's + 1 instruction a call
             and + 0.6 us a block (LFO_US: the build's layout alone moves it by up to 0.4, the cut adds about 1).
  costmeter  the load meter (core_load_in + core_load_out): at most 0.5 us a block (the block count stays; a symbol
             the build lacks fails).
  costfxdelay  no delay wrapper: core_fx_delay is never called, stock's delay in every block, on the idle base
             (never fed), in a thin tail (RS's DEL send up and one trig) and a dense one (project A after STOP).
             (The wrapper cost 12.9 / 10.7 us a block over stock's call in those tails, 7.8 / 6.6 with the second trim's
             first form of it.)
  delaytail  the delay's tail sample for sample: after that trig, three 2 s windows one after another of the codec's
             16 channels, the skips on against off and a timing control: bit for bit; the FX block's delay call is
             stock's own bytes.
  costsites  the sites the second trim leaves out: the delay's call, the reverb's call, the sample intake's call and the
             render's exit hold stock's instructions; core_fx_delay_site, core_fx_reverb_site, core_sample_intake_s,
             core_render_out and core_load_in together at most 0.2 us a block; core_block still counts every block.
  busylevel  (named only) the level bar (the second trim): two busy projects, A (null's: 12 tracks, LOP and SMP
             on 8, DEL on 2, REV on 3; two of its voices loop the OFF sample) and B (the same without OFF-looping
             voices), stopped and playing: the busy figure at most 0.5.3's on the same project, and the interrupt
             under a guard (LEVEL_BUSY, LEVEL_ISR).
  busyfps    (named only) the visible check of that bar: the SCOPE page open on both projects, the real engine core as
             the host (RYTM_TEENSY's libcore and sim/rui_link.py, its commits capped at 5 a second while the Rytm
             plays): at least 9 new frames a second on the Rytm's screen stopped and 4 playing.
  costlooks  (named only) base4 stopped, 4 held trigs on the TRIG page and 30 turns: their cycles at most stock's + 7 M.
  costmem    (named only) stock's memcpy (and memset, when it runs) a call: at most stock 1.74's + 0.08 us.
  paramcost  (named only) the parameter pass (from its first instruction to G's end, 0x40120c8e..0x40120fa8 in the
             tree) a block on the busy projects A and B, stopped and playing: at most PASS_US us and PASS_INS
             instructions, and C, G and R left out in every block (R 26 calls a block). 56.3 us and 11,351
             instructions before the gates, 39.6 us and 6,222 with them.
"""
import json
import os
import re
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U   # noqa: E402
from us_emu import Emu, elek_sym, ck, cut_frame, cut_drops   # noqa: E402  (fxg_emu.py: S.cut_frame, S.cut_drops)

ON = ("core_sample_skip_want", "core_ui_skip_want", "core_fx_skip_want", "core_param_skip_want")
OFF = ("core_voice_skip_want", "core_reverb_clear_want", "core_delay_clear_want")
HOLDS = ("core_voice_skip_hold", "core_ui_skip_hold", "core_fx_skip_hold")
COUNTERS = ("core_sample_skips", "core_ui_skip_hits", "core_fx_skips", "core_param_c_skips", "core_param_g_skips",
            "core_param_r_skips")
PADS = ["BD", "SD", "RS", "CP", "BT", "LT", "MT", "HT", "CH", "OH", "CY", "CB"]


def syms(e):
    s = {n: elek_sym(e, "core:" + n) for n in ON + OFF + HOLDS + COUNTERS}
    ck("skips: the build has core's skip bytes, holds and counters", all(s.values()),
       ", ".join(n for n, a in s.items() if not a))
    return s


def byte_pokes(e, snap, s, names, val):
    """--poke args setting each named byte to val, the rest of its word as the snapshot holds it."""
    words = {}
    for n in names:
        a = s[n]
        w = words.setdefault(a & ~3, bytearray(e.peek(snap, a & ~3, 4)))
        w[a & 3] = val
    return [x for a, w in sorted(words.items()) for x in ("--poke", f"{a:x}={bytes(w).hex()}")]


def in_cast(e, snap):
    """1 when the snapshot's CPU stands inside core_cast_site past its first instruction (the skip byte's test), else 0"""
    m = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]
    a = m.get("core:core_cast_site")
    nxt = min((v for v in m.values() if isinstance(v, int) and v > (a or 0)), default=0)
    pc = regs(snap)[16]
    return int(bool(a) and a < pc < nxt)


def counters(e, snap, s):
    return {n: e.u32(snap, s[n]) for n in COUNTERS}


def t_boot(e):
    """The four exact skips' bytes read 1 after boot; the sound-changing ones and the holds 0; the skips run."""
    s = syms(e)
    for n in ON:
        v = e.peek(e.snap, s[n], 1)[0]
        ck(f"boot: {n} = 1 after boot", v == 1, str(v))
    for n in OFF:
        v = e.peek(e.snap, s[n], 1)[0]
        ck(f"boot: {n} = 0 (it changes the sound)", v == 0, str(v))
    for n in HOLDS:
        v = e.u32(e.snap, s[n])
        ck(f"boot: {n} = 0", v == 0, str(v))
    c0 = counters(e, e.snap, s)
    s1 = e.run("skips-boot", 200, save=True)
    c1 = counters(e, s1, s)
    d = {n: c1[n] - c0[n] for n in COUNTERS}
    print(f"    1 s on the idle main screen: {d}")
    ck("boot: the sample layer's skip runs (core_sample_skips moves)", d["core_sample_skips"] > 0, str(d))
    ck("boot: the cast memo answers (core_ui_skip_hits moves)", d["core_ui_skip_hits"] > 0, str(d))
    ck("boot: no delay skip (its site is not installed): core_fx_skips stays 0", c1["core_fx_skips"] == 0, str(c1))
    ck("boot: the parameter gates run (C, G, R left out on the idle main screen)", all(d[n] > 0 for n in PARAM_COUNTERS), str(d))


def project(t0, dels, revs, nlop=8, lop=None):
    """Events from t0: a pattern on all 12 tracks (RECORD, 4 steps a pad), LOP and SMP on the first nlop tracks (or on
    the tracks in lop), AMP DEL up on the tracks in dels, AMP REV up on those in revs, PLAY. -> (events, end)."""
    ev, t = [(t0, "press", "RECORD")], t0 + 40
    for i, p in enumerate(PADS):
        ev.append((t, "press", p)); t += 40
        for n in sorted({1 + (i % 4), 5 + (i % 3), 9, 13 - (i % 2) * 2}):
            ev.append((t, "press", f"T{n}")); t += 30
        t += 20
    ev.append((t, "press", "RECORD")); t += 40
    for i in (range(nlop) if lop is None else lop):
        ev += [(t, "press", PADS[i]), (t + 40, "press", "SRC"), (t + 80, "press", "SMPL")]; t += 140
        ev.append((t, "turn", ("6:+8", 4, 8))); t += 70                       # LOP on
        ev.append((t, "turn", ("3:+8", 12 + 4 * (i % 4), 6))); t += 180       # SMP up a few slots
    for i in range(12):
        if i in dels or i in revs:
            ev += [(t, "press", PADS[i]), (t + 40, "press", "AMP")]; t += 100
            if i in dels:
                ev.append((t, "turn", ("4:+8", 8, 6))); t += 80               # DEL
            if i in revs:
                ev.append((t, "turn", ("5:+8", 8, 6))); t += 80               # REV
    ev += [(t, "press", "BD"), (t + 40, "press", "SRC"), (t + 80, "press", "PLAY")]
    return ev, t + 300


# The two busy projects of the level bars (busylevel, busyfps). A is null's: its SMP turn leaves BD and HT on the OFF
# sample with LOP on, so 2 of its voices loop the OFF sample (4 loop a wave, 2 are idle). B is A without that accident:
# LOP and SMP only on the five tracks whose SMP turn takes a wave (SD, RS, BT, LT, MT), so no voice loops the OFF
# sample (BD's voice and MT / HT's are idle or play a one-shot of nothing): what a real project looks like.
PROJ_A = dict(dels={3, 4}, revs={0, 1, 2})
PROJ_B = dict(dels={3, 4}, revs={0, 1, 2}, lop=(1, 2, 4, 5, 6))
REC0, REC_N, SMP_TAB0 = 0x80005b30, 0x5c, 0x41329e70   # the player's 8 voice records; the sample table's entry 0 (OFF)


def off_loops(e, snap):
    """the voices that play the OFF sample in a snapshot (record +0 = the OFF sample's data, +0x28 playing)"""
    off = e.peek(snap, SMP_TAB0, 4)
    rec = e.peek(snap, REC0, 8 * REC_N)
    return [v for v in range(8) if rec[REC_N * v + 0x28] and rec[REC_N * v:REC_N * v + 4] == off]


def looping(e, snap):
    """the voices that play a sample other than OFF"""
    off = e.peek(snap, SMP_TAB0, 4)
    rec = e.peek(snap, REC0, 8 * REC_N)
    return [v for v in range(8) if rec[REC_N * v + 0x28] and rec[REC_N * v:REC_N * v + 4] != off]


# UI activity in a null window (the same in all runs): page keys on the selected track, each a redraw that casts. No pad:
# a trig changes the voices' control frame, and the emulator's analog model takes a new control frame at the moment the
# CPU sends it, so how long the audio interrupt took moves where in the block the voices change (see t_null).
UI_EVENTS = [(20, "press", "FLTR"), (80, "press", "AMP"), (140, "press", "LFO"), (200, "press", "SRC"),
             (260, "press", "TRIG"), (320, "press", "AMP")]
PLAY_EVENTS = UI_EVENTS + [(230, "press", "SD")]
NULL_W = 400
# the FX returns (re/symbols.toml, the output ring): 12/13 the PRE pair (+48/+52), 14/15 the POST pair (+56/+60). All four
# carry the FX of the voices, so all four move with the analog model's timing (delayfeed moved
# 12/13 with the timing control alone)
TIMING_CHANNELS = {12, 13, 14, 15}


def wav_data(path):
    b = open(path, "rb").read()
    i = b.find(b"data")
    return b[i + 8:] if i >= 0 else b""


CARRY_FRAMES = 24000       # the codec capture ring dtboot keeps in every snapshot (rytm-emu io.ssi.out_cap, 48000 * 2 * 4 words
FRAMES_M = 240             # of 16 per frame), and codec frames a M of instructions (48000 a second, 200 M a second)
WAV_TOL = 8                # frames: wav_run's bound on the carried part (measured exact; 239.4 a M is 960 off at 1600 M)


def wav_run(path, length, every=1, ch=16, drop=0):
    """the wav of a run of `length` M from a snapshot, without the frames the snapshot carried: dtboot saves its capture ring
    (CARRY_FRAMES frames = 0.5 s, held as CARRY_FRAMES - 1: a partial frame is dropped) in every snapshot and drains it into
    the wav only at a status line (every `every` M). Until the first one the run's frames push the oldest carried ones out
    of the full ring, so the wav is the carried ring less the run's first `every` M, then the whole run (measured: a run
    with a status line every 1 M holds 240 x length - 241 frames after CARRY_FRAMES, every 0.25 M 240 x length - 61; a
    status line only at the end keeps the last 0.5 s alone). So the run is the wav's last FRAMES_M x length frames, and
    frame f of the result is f / FRAMES_M M into the run. Fails the check (and still returns the run's part) when the
    carried part is not CARRY_FRAMES - 1 - FRAMES_M x every frames to within WAV_TOL, or the ring overflows before the
    first status line. drop: frames past the end left out first (cut_drops: a pair aligned at the cut)."""
    d = wav_data(path)
    d = d[:len(d) - 2 * ch * drop]
    n = len(d) // (2 * ch)
    run = round(length * FRAMES_M)
    head, want = n - run, CARRY_FRAMES - 1 - round(every * FRAMES_M)
    ck(f"{os.path.basename(path)}: the wav is the carried ring less the run's first {every} M ({want} frames) and the "
       f"{length} M run ({run} frames)", want > 0 and abs(head - want) <= WAV_TOL, f"{n} frames, {head} before the run")
    return d[2 * ch * min(max(head, 0), n):]


def wav_diff(a, b, ch=16, sw=2):
    """the channels whose words differ, and how many words"""
    n = min(len(a), len(b)) // sw
    d = [i for i in range(n) if a[i * sw:(i + 1) * sw] != b[i * sw:(i + 1) * sw]]
    return sorted({i % ch for i in d}), len(d)


def fxin_word():
    """0030's FX-in switch word (its fxin.c, as this tree has it: a port has the OS's address)"""
    t = open(os.path.join(U.ROOT, "mods", "0030-fx-in", "fxin.c")).read()
    return int(re.search(r"#define FXIN_WORD\s+\(\*\(volatile uint32_t \*\)(0x[0-9a-fA-F]+)u?\)", t).group(1), 16)


def t_null(e):
    """The codec's output is bit-identical with the four skips on (as booted) and poked off, playing and stopped.

    The emulator's analog voices (rytm-emu src/analog.rs) render the receive frames the FX sends read from the control
    frame as the CPU last sent it and the FX words as SRAM holds them at that moment: while the voices' control frame
    changes (a trig, a note's envelope), anything that changes how long the audio interrupt takes moves where in the
    block the voices change, and with it the FX returns (the PRE pair 12/13, the POST pair 14/15). A timing control
    shows it: all four skips off, plus 0030's FX-in switch on (fxin_ob, about 534 instructions a block in the audio interrupt; it
    writes only the USB copy, not the codec). So:
      quiet windows (no trig, the voices' frame still: the timing control is bit-identical to the reference): all 16
      channels must match, bit for bit. base-rs: the base project 1 s after an RS trig, its reverb ringing, the idle
      slots skipped. A-stop: project A (samples looping on 8 slots,
      DEL on 2 tracks and REV on 3: the send trim on both buses) 2 s after STOP.
      the playing window (A-play: the pattern and a pad): channels 0..11 (the sample layer's 8 voice columns and the
      rest) must match bit for bit; channels 12..15 may differ only if the timing control moves them too (it does or
      not by where a build's timing falls: on one skips build it did not, on another it moved 7340 words). The control moves only
      some of 12..15 in some builds (14 and 15 alone with the parameter gates, while the gates alone moved all four),
      so for the parameter gates channels 12..15 rest on paramexact and paramrange (all SRAM at the pass's end the
      same, gates on and off), not on this test; a control with a matching instruction delta would close that."""
    import lag_emu as L
    s = syms(e)
    card = os.path.join(e.tmp, "skips.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    burn = ["--poke", f"{fxin_word():x}=46584931"]   # 'FXI1'
    rs = e.run("skips-rs", 230, [(10, "press", "RS")], save=True, card=card)
    ev, t = project(100, {3, 4}, {0, 1, 2})
    play = e.run("skips-A", t, ev, save=True, card=card, extra=L.sample_pokes())
    tp = e.clock + t
    stop = e.run("skips-A-stop", 400, [(10, "press", "STOP")], save=True, snap=play, start=tp, card=card)
    for name, snap, st, evs, quiet in (("base-rs", rs, e.clock + 230, UI_EVENTS, True),
                                      ("A-stop", stop, tp + 400, UI_EVENTS, True),
                                      ("A-play", play, tp, PLAY_EVENTS, False)):
        ck(f"null {name}: the snapshot has the skips on", all(e.peek(snap, s[n], 1)[0] == 1 for n in ON),
           str([e.peek(snap, s[n], 1)[0] for n in ON]))
        out = {}

        def go(mode, at_cut):
            wav = os.path.join(e.tmp, f"skips-{name}-{mode}.wav")
            keep = {"gates": "core_param_skip_want", "uitime": "core_ui_skip_want"}.get(mode)
            pk = [] if mode == "on" else byte_pokes(e, snap, s, [n for n in ON if n != keep], 0) + (burn if mode == "timing" else [])
            end = e.run(f"skips-{name}-{mode}", NULL_W, evs, save=True, snap=snap, start=st, card=card,
                        extra=pk + ["--wav", wav], at_cut=at_cut)
            return wav_data(wav), end, e.loaded
        runs = U.aligned(e, ("on", "off", "timing", "gates") + (() if quiet else ("uitime",)), go)
        for mode, (out[mode], end, start) in runs.items():
            keep = {"gates": "core_param_skip_want", "uitime": "core_ui_skip_want"}.get(mode)
            c0 = counters(e, start, s)   # (from the cut, when the link guard moved the run there)
            c1 = counters(e, end, s)
            d = {n: c1[n] - c0[n] for n in COUNTERS}
            nz = [sum(1 for i in range(c, len(out[mode]) // 2, 16) if out[mode][2 * i:2 * i + 2] != b"\0\0") for c in range(16)]
            print(f"    {name} {mode}: {len(out[mode])} bytes, nonzero words by channel {nz}, counters +{d}")
            if mode in ("gates", "uitime"):
                ran = PARAM_COUNTERS if mode == "gates" else ("core_ui_skip_hits",)
                fl = in_cast(e, start)
                ck(f"null {name}: only {keep} ran ({mode})",
                   all(d[n] > 0 for n in ran) and all(d[n] <= (fl if n == "core_ui_skip_hits" else 0)
                                                     for n in COUNTERS if n not in ran), str(d))
            elif mode == "on":
                ck(f"null {name}: the sample layer's skip ran (on)", d["core_sample_skips"] > 0, str(d))
                ck(f"null {name}: the cast memo answered (on)", d["core_ui_skip_hits"] > 0, str(d))
                ck(f"null {name}: no delay or reverb call left out (core_fx_skips does not move)",
                   d["core_fx_skips"] == 0, str(d))
                ck(f"null {name}: the FX return sounds (channels 14/15 not all 0)", nz[14] and nz[15], str(nz[14:]))
                ck(f"null {name}: the parameter gates ran (on: C, G and R left their parts out)",
                   all(d[n] > 0 for n in PARAM_COUNTERS), str({n: d[n] for n in PARAM_COUNTERS}))
            else:
                # a cast in flight at the snapshot (its CPU inside core_cast_site, past the byte's test) counts its
                # hit once: the poke reaches the calls after it
                fl = in_cast(e, start)
                ck(f"null {name}: no skip ran with the bytes poked to 0 ({mode})",
                   not any(v for n, v in d.items() if n != "core_ui_skip_hits") and d["core_ui_skip_hits"] <= fl,
                   f"{d}, cast in flight at the snapshot: {bool(fl)}")
        a, b, c = out["on"], out["off"], out["timing"]
        ck(f"null {name}: three outputs of the same length", len(a) == len(b) == len(c) > 0, f"{len(a)} {len(b)} {len(c)}")
        dch, dn = wav_diff(a, b)
        tch, tn = wav_diff(c, b)
        print(f"    {name}: on vs off: {dn} words differ in channels {dch}; timing control vs off: {tn} in {tch}")
        gch, gn = wav_diff(out["gates"], b)
        print(f"    {name}: the parameter gates alone vs off: {gn} words differ in channels {gch}")
        if quiet:
            ck(f"null {name}: quiet window: the timing control is bit-identical to the reference", not tch, str(tch))
            ck(f"null {name}: the output with the skips on is the output with them off, all 16 channels, bit for bit",
               not dch, f"{dn} words in channels {dch}")
            ck(f"null {name}: the parameter gates alone against all off, all 16 channels, bit for bit", not gch,
               f"{gn} words in channels {gch}")
        else:
            ck(f"null {name}: the parameter gates alone against all off, channels 0..11 bit for bit",
               set(gch) <= TIMING_CHANNELS, f"{gn} words in channels {gch}")
            # the pad's trig is taken by the UI task, so the block it lands in follows how much CPU the UI task gets:
            # the cast memo alone (a UI-task skip, nothing in the audio interrupt) is the control for that. A voice
            # column may differ with all skips on only where that control moves it too.
            uch, un = wav_diff(out["uitime"], b)
            print(f"    {name}: UI timing control (the cast memo alone) vs off: {un} words in {uch}")
            ck(f"null {name}: channels 0..11 with the skips on are those with them off, bit for bit, but where the UI "
               f"timing control moves them too", set(dch) - TIMING_CHANNELS <= set(uch) - TIMING_CHANNELS,
               f"on vs off {dn} words in {dch}; UI timing control {un} in {uch}")
            # (the control moves them or not by where the build's timing falls; it is needed only when on and off differ)
            ck(f"null {name}: where channels 12..15 differ, the timing control moves them too (and nothing else)",
               not dch or (tch and set(tch) <= TIMING_CHANNELS), f"on vs off {dch}, timing control {tn} words in {tch}")


# ---------------------------------------------------------------------------- fxblock: the FX skip, one block at a time
# The FX block (fx_generate, from the build's manifest; core-ar2's fx.s and fx.c name its OS 1.74 addresses) builds the two
# send buses from the voices' receive frame (32 frames of 48 bytes, its argument), calls the delay and the reverb
# (stock's own calls: core's sites for them are not installed). A run
# from a snapshot taken at the block's first instruction does the same thing whatever core_fx_skip_want holds until the
# block reads it (the send site), so the two runs, the skip as booted and poked off, start the block from the same state
# and the same receive frame: what the block leaves must be equal, word for word. Unlike the codec's output (t_null), no
# timing enters. Each block of a chain starts from the skip-on run's state, so blocks that match one by one make the
# skip-on history stock's history, block by block.
FX_REGIONS = (("send buses", 0x80007a44, 0x200), ("delay out", 0x80007c44, 0x100),
              ("delay state A", 0x8000ca00, 0x10), ("reverb tap", 0x8000cc2c, 4), ("reverb state", 0x8000cc3c, 0x80),
              ("reverb blocks", 0x8000d1f0, 0xb14), ("delay state B", 0x8000dff0, 0x13c),
              ("delay write position", 0x8000e1c8, 4), ("delay params", 0x8000fbaa, 0x12),
              ("send increments", 0x419c9f58, 0x40), ("send gains", 0x419c9f98, 0x80))
SRAM_SPAN = (0x80007a44, 0x8000fbbc - 0x80007a44)   # one peek for the SRAM regions
STAGING_PTR = 0x8000ddb0                             # fx.c: the staging block the eDMA writes into the delay's line


class FxProbe:
    def __init__(self, e):
        self.e = e
        self.s = syms(e)
        self.gen = elek_sym(e, "rytm-sidecar:fx_generate")
        ck("fxblock: the build names the FX block (fx_generate)", bool(self.gen), "")
        code = e.peek(e.snap, self.gen, 0x200)
        # the reverb's call: stock's own `jsr (pc); move.l #0x1000,%d4` since the second trim (core's reverb
        # site is not installed: design.md 20); before it core's jsr to its site and two nops. 10 bytes either way.
        i = code.find(b"\x28\x3c\x00\x00\x10\x00") - 4
        if i > 0 and code[i:i + 2] == b"\x4e\xba":
            pass
        else:
            rev = elek_sym(e, "core:core_fx_reverb_site")
            i = code.find(b"\x4e\xb9" + rev.to_bytes(4, "big"))
            ck("fxblock: the FX block calls the reverb (stock's call, or core's site)", i > 0, f"{rev:x}")
            ck("fxblock: two nops after the reverb site", code[i + 6:i + 10] == b"\x4e\x71\x4e\x71", code[i + 6:i + 10].hex())
        self.done = self.gen + i + 10                    # the block's next instruction after the reverb
        # the delay's call: stock's own `jsr (pc); move.w 0x8000fbb6,%d3` (core's delay site is not installed: design.md
        # 20, "No delay skip"), never a jsr to core's site
        j = code.find(b"\x36\x39\x80\x00\xfb\xb6") - 4
        ck("fxblock: the FX block calls the delay with stock's own jsr (pc)", 0 < j < i and code[j:j + 2] == b"\x4e\xba",
           f"{j} {code[max(j, 0):max(j, 0) + 10].hex()}")
        dsite = elek_sym(e, "core:core_fx_delay_site")
        ck("fxblock: no jsr to core's delay site in the FX block",
           bool(dsite) and code.find(b"\x4e\xb9" + dsite.to_bytes(4, "big")) < 0, f"{dsite or 0:x}")
        self.mid = self.gen + j                          # the delay's call: the send buses are built
        site = elek_sym(e, "core:core_fx_send_site")
        sc = e.peek(e.snap, site, 0x140)
        after = b"\x4e\xf9" + (self.gen + 0xf0).to_bytes(4, "big")    # jmp AFTER_LOOP (fx.s; the block + 0xf0)
        a1 = sc.find(after)
        a2 = sc.find(after, a1 + 1)
        a3 = sc.find(b"\x4e\xf9" + (self.gen + 0xa8).to_bytes(4, "big"))  # jmp STOCK_LOOP (the block + 0xa8)
        ck("fxblock: core's send site has its trim, silence and stock exits", 0 < a1 < a2 < a3, f"{a1} {a2} {a3}")
        self.paths = {"trim": site + a1, "silence": site + a2, "stock": site + a3}
        b = sc.find(b"\x8a\xa8\x00\x04\x67")             # or.l (4,%a0),%d5; beq.s 2f: a slot that sends nothing
        ck("fxblock: the trim's 'sends nothing' branch found", 0 < b < a1, str(b))
        self.beq = site + b + 4
        self.frame = {}

    def clock(self):
        a = re.search(r"at clock (\d+)", self.e.log)
        n = re.search(r"\n(\d+) instructions \(", self.e.log)
        return int(a.group(1)) + int(n.group(1))

    def to_block(self, name, snap, events=(), start=None, length=0, extra=()):
        """the next FX block's first instruction, `length` M (with events) after snap or the base -> (its snapshot, its
        clock in instructions). A run from a snapshot at a break stops there at once, so a run from a snapshot first
        goes past the end of the block it is in. (dtboot's --break-after works on a cold boot only.)"""
        if length:
            snap = self.e.run(name + "-lead", length, events, save=True, snap=snap, start=start, extra=extra)
            events = ()
        if snap:
            snap = self.e.run(name + "-out", 3000, events, save=True, snap=snap, start=start,
                              extra=["--break", f"{self.done:x}"])
            ck(f"{name}: past the FX block", "BREAK at 0x%08x" % self.done in self.e.log, self.e.log[-300:])
            events = ()
        end = self.e.run(name, 3000, events, save=True, snap=snap, start=start, extra=["--break", f"{self.gen:x}"])
        ck(f"{name}: stops at the FX block", "BREAK at 0x%08x" % self.gen in self.e.log, self.e.log[-300:])
        st = re.search(r"stack at a7=[0-9a-f]+: [0-9a-f]+ ([0-9a-f]+)", self.e.log)
        self.frame[end] = int(st.group(1), 16)   # the block's argument: its receive frame
        return end, self.clock()

    def state(self, snap, frame=None):
        e = self.e
        sram = e.peek(snap, *SRAM_SPAN)
        r = {n: (sram[a - SRAM_SPAN[0]:a - SRAM_SPAN[0] + ln] if a >> 28 == 8 else e.peek(snap, a, ln))
             for n, a, ln in FX_REGIONS}
        st = int.from_bytes(sram[STAGING_PTR - SRAM_SPAN[0]:STAGING_PTR - SRAM_SPAN[0] + 4], "big")
        r["staging block"] = e.peek(snap, st, 0x210)
        if frame:
            r["receive frame"] = e.peek(snap, frame, 0x600)
        return r

    def block(self, name, snap, on_extra=(), both=()):
        """one FX block from snap (at its first instruction), the skip as booted (plus on_extra) and poked off ->
        (the on run's end, the regions that differ, the on run's send-site exits, its delay skips, its state)"""
        e, s = self.e, self.s
        res = {}
        for mode in ("on", "off"):
            pk = list(both) + (list(on_extra) if mode == "on" else byte_pokes(e, snap, s, ["core_fx_skip_want"], 0))
            c0 = e.u32(snap, s["core_fx_skips"])
            mid = e.run(f"{name}-{mode}-sends", 5, save=True, snap=snap, count=list(self.paths.values()),
                        extra=pk + ["--break", f"{self.mid:x}"])
            ck(f"{name}-{mode}: the block reached the delay's call", "BREAK at 0x%08x" % self.mid in e.log, e.log[-300:])
            paths = {k: e.counts.get(a, 0) for k, a in self.paths.items()}
            sends = e.peek(mid, 0x80007a44, 0x200)
            end = e.run(f"{name}-{mode}", 5, save=True, snap=mid, extra=["--break", f"{self.done:x}"])
            ck(f"{name}-{mode}: the block ran to its end", "BREAK at 0x%08x" % self.done in e.log, e.log[-300:])
            st = self.state(end)
            st["send buses, built"] = sends
            res[mode] = (end, st, paths, e.u32(end, s["core_fx_skips"]) - c0)
        diff = [n for n in res["on"][1] if res["on"][1][n] != res["off"][1][n]]
        fr = self.frame.get(snap)
        res["on"][1]["receive frame"] = e.peek(snap, fr, 0x600) if fr else b""   # (the block's input, for the report)
        ck(f"{name}: the skip-off run took the send site's stock exit, no FX call left out",
           res["off"][2]["trim"] == res["off"][2]["silence"] == 0 and res["off"][3] == 0,
           f"{res['off'][2]} {res['off'][3]}")
        return res["on"][0], diff, res["on"][2], res["on"][3], res["on"][1]

    def chain(self, name, snap, n, on_extra=(), both=()):
        """n FX blocks in a row from snap -> [(regions that differ, exits, delay skips, on state)], the last on end"""
        out, end = [], None
        for k in range(n):
            end, diff, paths, dsk, st = self.block(f"{name}{k}", snap, on_extra, both)
            out.append((diff, paths, dsk, st))
            if k + 1 < n:
                snap, _ = self.to_block(f"{name}{k}-next", end)
        return out, end


def mem_pokes(e, snap, writes):
    """--poke args writing {address: bytes} into the snapshot's memory, whole aligned words (the rest as it holds)"""
    words = {}
    for a, data in writes.items():
        lo, hi = a & ~3, (a + len(data) + 3) & ~3
        held = e.peek(snap, lo, hi - lo)          # one peek for the span
        for i, b in enumerate(data):
            x = a + i
            w = words.setdefault(x & ~3, bytearray(held[(x & ~3) - lo:(x & ~3) - lo + 4]))
            w[x & 3] = b
    return [y for a, w in sorted(words.items()) for y in ("--poke", f"{a:x}={bytes(w).hex()}")]


# The emulator's analog model (rytm-emu src/analog.rs) is not in a snapshot: a run from one starts with the analog voices
# silent, so a block run from a saved state reads a silent receive frame. The block's input is therefore poked: a
# receive frame and the send gains are written at the block's first instruction, the same in both runs (a seeded
# random frame in all 8 voice columns; random current gains for a number of slots, which the block ramps towards the
# kit's send levels: nonzero increments). The block's code is the build's own: stock's send loop and core's site.
GAINS, INCS = 0x419c9f98, 0x419c9f58       # fx.s: bus x 0x40 + slot x 8: gain L, gain R; slot x 8: increments
FED = (1, 2, 3, 4, 5, 6, 7, 0)             # slots given a gain on top of the kit's sends, block by block (both buses)
TAIL_N = 4
TAIL_AT = 100                              # M after the feed: the delay's echo out of its line


def fed_pokes(rng, frame, extra):
    """--poke args: a random receive frame (32 frames of 12 longs, 24-bit samples) and random current gains on
    `extra` slots of each bus (rng's order)"""
    pk = []
    for i in range(32 * 12):
        v = rng.randrange(-0x800000, 0x800000) << 8
        pk += ["--poke", f"{frame + 4 * i:x}={v & 0xffffffff:08x}"]
    for bus in (0, 1):
        for s in rng.sample(range(8), extra):
            for h in (0, 4):
                pk += ["--poke", f"{GAINS + 0x40 * bus + 8 * s + h:x}={rng.randrange(1, 0x16000000) & ~0x1f:08x}"]
    return pk


def t_fxblock(e):
    """The FX send trim block by block (FxProbe): from the same state at an FX block's first
    instruction, the block with core_fx_skip_want as booted and poked to 0 builds the same send buses and leaves the
    delay's output, state, parameters and write position, the staging block, the reverb's state and the gains word for
    word the same. On the base: idle blocks; then the sends turned up: blocks with a poked receive frame and 1..7
    slots' gains poked on both buses (core's trim up to TRIM_MAX slots, stock's loop above it; the delay fed); then the
    delay's tail (its bus 0 again). Then the silence exit: LT's DEL send turned to 0 (no slot sends on the delay's
    bus). No block leaves the delay's call out (core's delay skip is not in the build). The probe bites: the trim's
    "sends nothing" branch made a bra (a sending slot left out) must make the block differ."""
    import random
    p = FxProbe(e)
    rng = random.Random(0x5c1b)
    print(f"    FX block {p.gen:x}..{p.done:x}; send site exits {', '.join(f'{k} {a:x}' for k, a in p.paths.items())}")
    rows = []

    def go(tag, snap, n, poke=None):
        """n blocks from snap (at an FX block's first instruction); poke(k, snap) -> the block's pokes, both runs"""
        end = None
        for k in range(n):
            pk = poke(k, snap) if poke else []
            end, diff, paths, dsk, st = p.block(f"fx-{tag}{k}", snap, both=pk)
            rows.append((tag, k, diff, paths, dsk, st))
            print(f"    {tag} {k}: exits {paths}, delay skipped {dsk}; delay bus "
                  f"{'x' if any(st['send buses, built'][:0x100]) else '0'}, reverb bus "
                  f"{'x' if any(st['send buses, built'][0x100:]) else '0'}, delay out {'x' if any(st['delay out']) else '0'}"
                  f"{'  DIFF ' + str(diff) if diff else ''}")
            if k + 1 < n:
                snap, _ = p.to_block(f"fx-{tag}{k}-next", end)
        return end, rows[-n:]

    snap, _ = p.to_block("fx-base", None)
    end, idle = go("idle", snap, 3)
    ck("fxblock idle: the delay is called in every block (no delay skip)", all(r[4] == 0 for r in idle), str([r[4] for r in idle]))
    snap, _ = p.to_block("fx-fed", end)
    fed_at = []

    def fed_poke(k, s):
        fed_at.append(s)
        return fed_pokes(rng, p.frame[s], FED[k])
    end, fed = go("fed", snap, len(FED), fed_poke)
    ck("fxblock fed: the delay fed and called in every fed block",
       all(r[4] == 0 and any(r[5]["send buses, built"][:0x100]) for r in fed), str([r[4] for r in fed]))
    ck("fxblock fed: both buses built, core's trim and stock's loop (more than TRIM_MAX slots) both ran",
       all(any(r[5]["send buses, built"][0x100:]) for r in fed) and any(r[3]["trim"] for r in fed) and
       any(r[3]["stock"] for r in fed), str([r[3] for r in fed]))
    snap, _ = p.to_block("fx-tail", end, length=TAIL_AT)   # (the echo comes back from the line)
    end, tail = go("tail", snap, TAIL_N)
    ck("fxblock tail: the delay bus 0, the delay called, its output not 0 (the echo)",
       all(not any(r[5]["send buses, built"][:0x100]) and r[4] == 0 for r in tail) and any(any(r[5]["delay out"]) for r in tail),
       str([(any(r[5]["send buses, built"][:0x100]), any(r[5]["delay out"]), r[4]) for r in tail]))
    # the silence exit: no slot sends on the delay's bus (LT's DEL to 0; the gains ramp down in 32 blocks)
    snap, _ = p.to_block("fx-quiet", None, [(10, "press", "LT"), (50, "press", "AMP"), (90, "turn", ("4:-8", 20, 4))],
                         length=300)
    end, quiet = go("quiet", snap, 2)
    ck("fxblock quiet: no slot sends on the delay's bus: core's silence exit", all(r[3]["silence"] == 1 for r in quiet),
       str([r[3] for r in quiet]))
    ck("fxblock: every block, the skip on and off leave the same state", not any(r[2] for r in rows),
       str([(r[0], r[1], r[2]) for r in rows if r[2]]))
    # the probe bites: the trim's "sends nothing" branch forced (beq.s -> bra.s): a slot that sends is left out
    a = p.beq
    w = bytearray(e.peek(fed_at[0], a & ~3, 4))
    ck("fxblock bite: the branch is a beq.s", w[a & 3] == 0x67, w.hex())
    w[a & 3] = 0x60
    _, diff, paths, _, _ = p.block("fx-bite-trim", fed_at[0], on_extra=["--poke", f"{a & ~3:x}={bytes(w).hex()}"],
                                   both=fed_pokes(random.Random(0x5c1b), p.frame[fed_at[0]], FED[0]))
    print(f"    bite, a sending slot left out of the trim: exits {paths}, differs in {diff}")
    ck("fxblock bite: a sending slot left out of the trim is seen (the send buses differ)", "send buses, built" in diff,
       str(diff))
    ck("fxblock: no block left the delay's call out (core_fx_skips never moved)", not any(r[4] for r in rows),
       str([(r[0], r[1], r[4]) for r in rows if r[4]]))


FXPLAY_N = 12   # FX blocks in a row (8 ms of the pattern)


def t_fxplay(e):
    """The FX returns while a busy project plays are stock's: 12 FX blocks in a row of project A, the send trim on and off, word for word."""
    # null's playing window lets channels 12..15 differ where a timing control moves
    # them, so it cannot show that the FX returns of a playing project are stock's. This does, with fxblock's method on
    # project A as it plays (its own send gains, DEL on 2 tracks and REV on 3, 8 slots looping, and a seeded random
    # receive frame in each block, since a snapshot has no analog voices): each
    # block starts from the skip-on run's state at the block's first instruction, so no timing enters, and what the
    # block leaves (the send buses, the delay's output, state and write position, the staging block, the reverb's
    # state, the gains) must be the same with core_fx_skip_want as booted and poked to 0. Blocks that match one by one
    # make the skip-on history stock's.
    p = FxProbe(e)
    (_, _, _), (_, play, clock) = level_states(e, "A")
    snap, _ = p.to_block("fxplay", play, start=clock, length=40)
    import random
    rng, rows = random.Random(0xf1a7), []
    for k in range(FXPLAY_N):   # (a run from a snapshot has silent analog voices: the receive frame is poked, see GAINS)
        end, diff, paths, dsk, st = p.block(f"fxplay{k}", snap, both=fed_pokes(rng, p.frame[snap], 0))
        rows.append((diff, paths, dsk, st))
        if k + 1 < FXPLAY_N:
            snap, _ = p.to_block(f"fxplay{k}-next", end)
    fed = [any(r[3]["send buses, built"][:0x100]) for r in rows], [any(r[3]["send buses, built"][0x100:]) for r in rows]
    out = [any(r[3]["delay out"]) for r in rows]
    print(f"    {len(rows)} blocks: delay bus fed in {sum(fed[0])}, reverb bus in {sum(fed[1])}, the delay's output not 0 "
          f"in {sum(out)}; exits {[r[1] for r in rows][:3]} ...")
    ck("fxplay: the project feeds both buses and the delay sounds (most blocks)",
       sum(fed[0]) >= FXPLAY_N // 2 and sum(fed[1]) >= FXPLAY_N // 2 and sum(out) >= FXPLAY_N // 2, f"{fed} {out}")
    ck("fxplay: core's send trim ran in the skip-on runs", any(r[1]["trim"] for r in rows), str([r[1] for r in rows]))
    ck("fxplay: no delay call left out", not any(r[2] for r in rows), str([r[2] for r in rows]))
    ck(f"fxplay: every one of the {FXPLAY_N} playing blocks leaves the same FX state with the trim on and off",
       not any(r[0] for r in rows), str([(k, r[0]) for k, r in enumerate(rows) if r[0]]))


# ---- the delay (the core trim's no-delay-skip correction): core's delay site is not installed, so the FX block calls stock's delay
# itself in every block and core_fx_delay (fx.c: the delay skip and the delay clear) is never called.
FX_DELAY = 0x4010d9b8          # stock's delay (the tree's address; fx.c's DELAY on 1.74)
BLOCKS = 0x419ca2ac            # the OS's audio block counter
# RS's AMP DEL turned up (as project() does), then a trig: the delay is fed, and rings from then on
TAIL_KEY = [(10, "press", "RS"), (50, "press", "AMP"), (90, "turn", ("4:+8", 8, 6)), (200, "press", "RS")]
TAIL_T = 200


def t_costfxdelay(e):
    """No delay wrapper: core_fx_delay is never called and stock's delay runs in every block, idle and in a tail."""
    shim = cost_shim(e)
    fn = elek_sym(e, "core:core_fx_delay")
    ck("costfxdelay: the build has core_fx_delay (linked, not called)", bool(fn), "")
    if not fn:
        return
    tail = e.run("cfd-tail", TAIL_T + 430, TAIL_KEY, save=True)
    (_, dense, dclock), _ = level_states(e, "A")
    for name, snap, clock in (("idle", e.snap, e.clock), ("echo", tail, e.clock + TAIL_T + 430), ("dense", dense, dclock)):
        rings = any(e.peek(snap, 0x80007c44, 0x100))
        ck(f"costfxdelay {name}: the delay's output is {'0 (never fed)' if name == 'idle' else 'not 0 (the tail rings)'}",
           rings == (name != "idle"), str(rings))
        w = trun(e, shim, f"cfd-{name}-wrapper", COST_W, fn=fn, snap=snap, start=clock)
        d = trun(e, shim, f"cfd-{name}-stock", COST_W, fn=FX_DELAY, snap=snap, start=clock)
        print(f"    {name}, stopped: core_fx_delay {w.get('calls')} calls, stock's delay {d.get('blk')} us a block "
              f"({d.get('calls')} calls)")
        ck(f"costfxdelay {name}: core_fx_delay is never called", w.get("calls") == 0, str(w.get("calls")))
        ck(f"costfxdelay {name}: stock's delay is called in every block", (d.get("calls") or 0) > 2900, str(d.get("calls")))


TAIL_WINDOWS = 3


def t_delaytail(e):
    """The delay's tail, sample for sample: after a trig that feeds it, 6 s of the codec's output with the skips on and off."""
    s = syms(e)
    card = os.path.join(e.tmp, "tail.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    burn = ["--poke", f"{fxin_word():x}=46584931"]
    snap, st = e.run("tail-pre", TAIL_T + 230, TAIL_KEY, save=True, card=card), e.clock + TAIL_T + 230
    for k in range(TAIL_WINDOWS):   # 2 s windows one after another, each from the skip-on run's end
        c0 = counters(e, snap, s)
        out, cut, nxt = {}, {}, None
        for mode in ("on", "off", "timing"):
            wav = os.path.join(e.tmp, f"tail-{k}-{mode}.wav")
            pk = [] if mode == "on" else byte_pokes(e, snap, s, ON, 0) + (burn if mode == "timing" else [])
            end = e.run(f"tail-{k}-{mode}", NULL_W, UI_EVENTS, save=True, snap=snap, start=st, card=card, extra=pk + ["--wav", wav])
            out[mode], cut[mode] = wav_data(wav), cut_frame(e.log)
            if mode == "on":
                nxt = end
                d = {n: counters(e, end, s)[n] - c0[n] for n in COUNTERS}
                nz = [sum(1 for i in range(c, len(out[mode]) // 2, 16) if out[mode][2 * i:2 * i + 2] != b"\0\0") for c in (14, 15)]
                print(f"    window {k}: nonzero words in channels 14 / 15: {nz}, counters +{d}")
                ck(f"delaytail {k}: the delay is called in every block (core_fx_skips does not move)",
                   d["core_fx_skips"] == 0, str(d))
                ck(f"delaytail {k}: the tail sounds (channels 14 / 15 not all 0)", nz[0] and nz[1], str(nz))
        ck(f"delaytail {k}: three outputs of the same length", len(out["on"]) == len(out["off"]) == len(out["timing"]) > 0,
           " ".join(str(len(x)) for x in out.values()))
        # each wav is the capture's last 0.5 s before its run's end: compared from the end, at the same codec frame
        drop = dict(zip(out, cut_drops(f"delaytail {k}", list(cut.values()))))
        keep = len(out["on"]) - 32 * max(drop.values())
        a, b, c = (out[m][len(out[m]) - 32 * drop[m] - keep:len(out[m]) - 32 * drop[m]] for m in ("on", "off", "timing"))
        dch, dn = wav_diff(a, b)
        tch, tn = wav_diff(c, b)
        print(f"    window {k}: cuts {cut}; on vs off: {dn} words differ in channels {dch}; timing control vs off: {tn} in {tch}")
        ck(f"delaytail {k}: quiet window: the timing control is bit-identical to the reference", not tch, str(tch))
        ck(f"delaytail {k}: the tail with the skips on is the tail with them off, all 16 channels, bit for bit",
           not dch, f"{dn} words in channels {dch}")
        snap, st = nxt, st + NULL_W
    _, at, stock, what = TRIM_SITES[0]
    got = e.peek(e.snap, at, 10)
    ck(f"delaytail: {what} ({at:#x}) is stock's own (jsr (pc); move.w 0x8000fbb6,%d3): the delay that rang is stock's",
       got == bytes.fromhex(stock), got.hex())


BUSY_W = 800


def t_busy(e):
    """The idle base's busy figure (timing emulator, exact) falls with the skips on, against all four poked off."""
    s = syms(e)
    timing = os.environ.get("RYTM_EMU_TIMING") or os.path.join(os.path.dirname(os.path.abspath(U.EMU)), "rytm-emu-timing")
    ck("busy: the timing emulator is built", os.path.exists(os.path.join(timing, "target", "release", "dtboot")), timing)
    shim = os.path.join(e.tmp, "timing")   # its dtboot with this emulator's fw and sections
    os.makedirs(shim, exist_ok=True)
    for d, src in (("target", os.path.join(timing, "target")), ("fw", os.path.join(os.path.abspath(U.EMU), "fw")),
                   ("sections", os.path.join(os.path.abspath(U.EMU), "sections"))):
        if not os.path.exists(os.path.join(shim, d)):
            os.symlink(src, os.path.join(shim, d))
    rows = (("as booted", []), ("all off", ON)) + tuple((f"{n.split('_')[1]} only", tuple(x for x in ON if x != n)) for n in ON)
    busy = {}
    real = U.EMU
    try:
        for name, off in rows:
            pk = byte_pokes(e, e.snap, s, off, 0) if off else []
            U.EMU = shim
            e.run("skips-busy", BUSY_W, [], extra=pk, env={"DTEMU_TIMING": "exact"})
            U.EMU = real
            b = re.findall(r"busy=([\d.]+)%", e.log)
            busy[name] = float(b[-1]) if b else None
            print(f"    idle base, {name}: busy {busy[name]} %")
    finally:
        U.EMU = real
    on, off = busy["as booted"], busy["all off"]
    ck("busy: both rows measured", on is not None and off is not None, str(busy))
    if on is not None and off is not None:
        ck("busy: the idle base's busy figure falls by at least 3 points with the skips on", off - on >= 3,
           f"{off} -> {on}")


HT_STEPS = (1, 5, 9, 13)   # the base project's BD trigs set in GRID REC, then held
HT_SC = 1.32               # the timing emulator's clock: cycles, 264 M a second (instruction runs: 200 M)
HT_TRANSPORT = 0x405c8c90  # the sequencer's state word: 0 once stopped


HT_STOCK_FW = "fw/AR173_rled_stock_os1.74.syx"   # stock 1.74 (rled_emu.py puts it there)
HT_STOCK = "skips_stockob_os1.74"                # its base with us_base.sh's settings


def stockob_base(real):
    """The stock base, made once: -> its clock (M). Shards of this suite (suites.py SPLITS) run as processes at once and
    several of their tests need it: the one that finds it missing makes it under a lock, the others wait for it."""
    import fcntl
    os.makedirs(os.path.join(os.path.abspath(real), "sections"), exist_ok=True)
    with open(os.path.join(os.path.abspath(real), "sections", HT_STOCK + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _stockob_made(real)


def _stockob_made(real):
    """sections/skips_stockob_os1.74.{img,snap,json} in rytm-emu `real`: stock 1.74 cold-booted on a copy of led.img
    (the startup dialogs answered as us_base.sh does), then USB CONFIG = OVERBRIDGE and TRANSPORT SEND on, the same walk
    as us_base.sh, so the build's base and stock's differ only in the OS. Made once; -> its clock (M)."""
    sec = os.path.join(os.path.abspath(real), "sections")
    snap, card, js = (os.path.join(sec, HT_STOCK + x) for x in (".snap", ".img", ".json"))
    if os.path.exists(snap) and os.path.exists(js):
        return json.load(open(js))["clock"]
    dt = os.path.join(os.path.abspath(real), "target", "release", "dtboot")
    pk = os.path.join(os.path.abspath(real), "target", "release", "dtpeek")
    subprocess.run(["cp", "-c", os.path.join(sec, "led.img"), card], check=True)
    cold = snap + ".cold"
    subprocess.run([dt, HT_STOCK_FW, "--instr", "4400M", "--every", "4400M", "--card", card, "--press", "YES@2600M",
                    "--press", "NO@3000M", "--press", "NO@3400M", "--press", "NO@3800M", "--save", cold],
                   cwd=real, check=True, capture_output=True)

    def byte(a):
        r = subprocess.run([pk, cold, "mem", f"{a:x}", "1"], cwd=real, check=True, capture_output=True, text=True,
                           env=dict(os.environ, DTEMU_FW=HT_STOCK_FW))
        return r.stdout.split(":", 1)[1].split()[0]
    ts, usb = byte(0x407c2d32), byte(0x405c8e4c)
    yes = lambda b: [] if b == "01" else ["YES"]   # noqa: E731
    keys = (["GLOBAL", "DOWN", "DOWN", "DOWN", "YES", "YES", "DOWN", "DOWN", "DOWN"] + yes(ts) + ["NO", "NO"] +
            ["DOWN", "DOWN", "DOWN", "DOWN", "YES", "DOWN", "YES"] + yes(usb) + ["NO", "NO", "NO"])
    press = [x for i, k in enumerate(keys) for x in ("--press", f"{k}@{4500 + 100 * i}M")]
    end = 4500 + 100 * len(keys) + 600
    subprocess.run([dt, HT_STOCK_FW, "--load", cold, "--card", card, "--instr", f"{end - 4400}M", "--every", "100000M",
                    "--save", snap] + press, cwd=real, check=True, capture_output=True)
    os.remove(cold)
    json.dump({"clock": end}, open(js, "w"))
    print(f"    made sections/{HT_STOCK}.snap (stock 1.74, OVERBRIDGE; transport send was {ts}, usb config {usb})")
    return end


def heldtrig_runs(e, real, shim, stock):
    """Playing on the TRIG page, N = 0 and 4 held trigs while encoder D turns 30 times (timing emulator): the busy
    cycles (M) per N and STOP's latency at N = 4 (ms; None: not stopped within 400 M cycles)."""
    kw = {}
    if stock:   # stock 1.74 with the build's base's settings (USB CONFIG = OVERBRIDGE, TRANSPORT SEND on)
        clock = stockob_base(real)
        kw = dict(fw=HT_STOCK_FW, snap=f"sections/{HT_STOCK}.snap",
                  card=os.path.join(os.path.abspath(real), "sections", f"{HT_STOCK}.img"))
    old = e.clock, e.snap
    if stock:
        e.clock, e.snap = clock, kw["snap"]
    try:
        ev, t = [(100, "press", "RECORD")], 140
        for n in HT_STEPS:
            ev.append((t, "press", f"T{n}"))
            t += 30
        ev += [(t, "press", "TRIG"), (t + 60, "press", "PLAY")]
        t += 460
        s = e.run(f"ht-{'stock' if stock else e.tag}-setup", t, ev, save=True, **kw)
        c0 = e.clock + t
        kw2 = {k: v for k, v in kw.items() if k != "snap"}
        t0, turns, gap = 80, 30, 10
        end = t0 + turns * gap
        sc = lambda x: int(x * HT_SC)   # noqa: E731
        ex, lat = {}, None
        for n in (0, 4):
            hold = [(sc(t0 - 60 + 5 * i), "press", f"T{HT_STEPS[i]}:{sc(end - t0 + 20)}M") for i in range(n)]
            ev = hold + [(sc(t0), "turn", ("3:+1", turns, sc(gap)))]
            U.EMU = shim
            try:
                e.run(f"ht-{n}", sc(end + 100), ev, snap=s, start=c0, env={"DTEMU_TIMING": "exact"}, **kw2)
            finally:
                U.EMU = real
            m = re.search(r"(\d+) instructions \((\d+) executed", e.log)
            ex[n] = int(m.group(2)) / 1e6 if m else None
            if n == 4:
                U.EMU = shim
                try:
                    e.run(f"ht-{n}-stop", sc(end + 400), ev + [(sc(end), "press", "STOP")], snap=s, start=c0,
                          extra=["--every", "1M"], env={"DTEMU_TIMING": "exact", "DTBOOT_PEEK": f"{HT_TRANSPORT:x}"}, **kw2)
                finally:
                    U.EMU = real
                clk, at = 0, c0 + sc(end)
                for line in e.log.splitlines():
                    mm = re.match(r"\s*(\d+)M ", line)
                    if mm:
                        clk = int(mm.group(1))
                        continue
                    mm = re.search(rf"peek \[{HT_TRANSPORT:x}\]=([0-9a-f]{{8}})", line)
                    if mm and clk >= at and mm.group(1) == "00000000":
                        lat = round((clk - at) / (0.2 * HT_SC), 1)
                        break
        return ex, lat
    finally:
        e.clock, e.snap = old


def t_heldtrig(e):
    """Held trigs on the TRIG page: STOP within half of stock's latency under the same settings (timing emulator)."""
    timing = os.environ.get("RYTM_EMU_TIMING") or os.path.join(os.path.dirname(os.path.abspath(U.EMU)), "rytm-emu-timing")
    ck("heldtrig: the timing emulator is built", os.path.exists(os.path.join(timing, "target", "release", "dtboot")), timing)
    real = U.EMU
    ck("heldtrig: stock 1.74's firmware is there (rled_emu.py puts it there)",
       os.path.exists(os.path.join(real, HT_STOCK_FW)), real)
    shim = os.path.join(e.tmp, "timing")
    os.makedirs(shim, exist_ok=True)
    for d, src in (("target", os.path.join(timing, "target")), ("fw", os.path.join(os.path.abspath(real), "fw")),
                   ("sections", os.path.join(os.path.abspath(real), "sections"))):
        if not os.path.exists(os.path.join(shim, d)):
            os.symlink(src, os.path.join(shim, d))
    sx, slat = heldtrig_runs(e, real, shim, True)
    bx, blat = heldtrig_runs(e, real, shim, False)
    ok = None not in (sx[0], sx[4], bx[0], bx[4])
    ck("heldtrig: all runs measured", ok, f"stock {sx} build {bx}")
    if not ok:
        return
    sd, bd = sx[4] - sx[0], bx[4] - bx[0]
    print(f"    playing, busy cycles N=0 / N=4 (M): stock {sx[0]:.1f} / {sx[4]:.1f} (+{sd:.1f}, STOP {slat} ms), "
          f"{e.tag} {bx[0]:.1f} / {bx[4]:.1f} (+{bd:.1f}, STOP {blat} ms)")
    print(f"    the 4 held trigs' cycles: {bd / sd if sd else 0:.2f}x stock's (reported, not a bar)")
    ck("heldtrig: STOP with 4 held trigs within half of stock's latency (OVERBRIDGE settings, both)",
       blat is not None and slat is not None and blat * 2 <= slat,
       f"{blat} ms vs stock {slat} ms ({blat / slat if blat is not None and slat else 0:.2f}x)")


# heldbusy: the held trigs where it hurts, on a busy project that plays (the timing emulator). On the base project
# (heldtrig) the CPU has room and STOP is immediate; on projects A and B (busylevel's) the 4 held trigs take the last
# of it, the UI loop falls from 20 to about 11 passes a second, its input queue backs up behind the 30 turns and STOP
# waits for all of them. Measured on the build this test came with (0027 design.md 22): STOP 1.4 s (A) and 1.5 s (B)
# late, 11.3 UI ticks, 5.4 drawn frames and 5.4 encoder events a second. The bars keep that from getting worse; a
# fix has to move them down.
HB_STOP = {"A": 1650.0, "B": 1750.0}   # ms
HB_TICKS = 10.0                         # UI ticks a second with the 4 trigs held
HB_ENC = 0x4006ee7c                     # the UI loop's encoder event fetch (the tree's address), counted
HB_DRAWALL = 0x40079086                 # stock's drawAll (the tree's address; core-ar2's DRAWALL on 1.74)


def t_heldbusy(e):
    """4 held trigs on the busy projects, playing: the UI's ticks, frames and encoder events a second, STOP's latency (measured, with bars against getting worse)."""
    shim = cost_shim(e)
    tick = elek_sym(e, "core:core_tick")
    sc = lambda x: int(x * HT_SC)   # noqa: E731
    real = U.EMU
    for proj in ("A", "B"):
        (_, _, _), (_, play0, c0) = level_states(e, proj)
        play = e.run(f"hb-{proj}", 120, [(10, "press", "RECORD"), (50, "press", "TRIG")], save=True, snap=play0, start=c0)
        clock = c0 + 120
        t0, turns, gap = 80, 30, 10
        end = t0 + turns * gap
        secs = sc(end + 100) / 264.0
        row = {}
        for n in (0, 4):
            hold = [(sc(t0 - 60 + 5 * i), "press", f"T{HT_STEPS[i]}:{sc(end - t0 + 20)}M") for i in range(n)]
            ev = hold + [(sc(t0), "turn", ("3:+1", turns, sc(gap)))]
            U.EMU = shim
            try:
                e.run(f"hb-{proj}-{n}", sc(end + 100), ev, snap=play, start=clock, count=[tick, HB_DRAWALL, HB_ENC],
                      env={"DTEMU_TIMING": "exact"})
            finally:
                U.EMU = real
            m = re.search(r"(\d+) instructions \((\d+) executed", e.log)
            row[n] = dict(busy=100.0 * int(m.group(2)) / int(m.group(1)) if m else None,
                          ticks=e.counts.get(tick, 0) / secs, frames=e.counts.get(HB_DRAWALL, 0) / secs,
                          enc=e.counts.get(HB_ENC, 0) / secs)
        U.EMU = shim
        try:
            e.run(f"hb-{proj}-stop", sc(end + 500), ev + [(sc(end), "press", "STOP")], snap=play, start=clock,
                  extra=["--every", "1M"], env={"DTEMU_TIMING": "exact", "DTBOOT_PEEK": f"{HT_TRANSPORT:x}"})
        finally:
            U.EMU = real
        clk, at, lat = 0, clock + sc(end), None
        for line in e.log.splitlines():
            mm = re.match(r"\s*(\d+)M ", line)
            if mm:
                clk = int(mm.group(1))
                continue
            mm = re.search(rf"peek \[{HT_TRANSPORT:x}\]=([0-9a-f]{{8}})", line)
            if mm and clk >= at and mm.group(1) == "00000000":
                lat = round((clk - at) / (0.2 * HT_SC), 1)
                break
        for n in (0, 4):
            r = row[n]
            print(f"    project {proj} playing, {n} trigs held: busy {r['busy']:.2f} %, {r['ticks']:.1f} UI ticks, "
                  f"{r['frames']:.1f} frames drawn, {r['enc']:.1f} encoder events a second")
        print(f"    project {proj}: STOP after the 30 turns with 4 trigs held: {lat} ms")
        ck(f"heldbusy {proj}: with no trig held the UI keeps its 20 ticks a second", row[0]["ticks"] >= 19.5, f"{row[0]['ticks']:.1f}")
        ck(f"heldbusy {proj}: with 4 held at least {HB_TICKS} UI ticks a second", row[4]["ticks"] >= HB_TICKS, f"{row[4]['ticks']:.1f}")
        ck(f"heldbusy {proj}: STOP lands within {HB_STOP[proj]} ms", lat is not None and lat <= HB_STOP[proj], f"{lat} ms")


# ---- the core trim's cost bars (mods/0027-elekloader/design.md, "The core trim"). They run the timing emulator with
# its function probe (DTEMU_TIMING_FN: from a PC's first visit until the stack rises above it, or until
# DTEMU_TIMING_FN_END; it prints "timing: fn ...: N calls, C cycles = U us a call, I instr a call, max M cycles"), a
# 12-line addition to the timing emulator's Probe (src/timing.rs). cost_shim checks the dtboot before any run: no timing emulator, or one
# without the probe (its binary lacks the probe's "instr a call"), fails that test with one line and goes on to the
# next (NoTiming), never a traceback. Every figure is the cycle model's (264 M cycles a second, a block 667 us), exact
# for a build and a snapshot. A bar compares like with like: stock 1.74 under the build's settings (heldtrig's base
# skips_stockob_os1.74) where the code measured is stock's own routine, else a limit from the base the trim started
# from (trim build 0, the 0.5.3 base's image).
COST_W = 400                           # M instructions-equivalent: 2 s of the model's clock, 3000 blocks
# (the tree's addresses, 1.73's, as everywhere here; tools/ostarget.py port writes 1.74's into the port's copy)
# A 1.74 build run from the unported tree probes 1.73's addresses: trun fails that run (0 calls), it never reads 0.0 us.
ISR, ISR_END = 0x4011fafa, 0x4012165e  # the audio interrupt's entry and its rte
LFO_SITE = 0x4009ea54                  # core_lfo_apply's site in the LFO pass; to the pass's return: its 13 tracks
MEMCPY, MEMSET = 0x40098b54, 0x40098b9c


class NoTiming(Exception):
    """A cost test cannot run: no timing emulator, or one without the function probe (its check has failed)."""


def cost_shim(e):
    """A dtboot of the timing emulator with this emulator's fw and sections (as t_busy); NoTiming when it is missing
    or lacks the function probe (DTEMU_TIMING_FN_END, "instr a call")."""
    timing = os.environ.get("RYTM_EMU_TIMING") or os.path.join(os.path.dirname(os.path.abspath(U.EMU)), "rytm-emu-timing")
    dt = os.path.join(timing, "target", "release", "dtboot")
    ok = os.path.exists(dt)
    ck("cost: the timing emulator is built", ok, dt if ok else f"no {dt}: build {timing} (cargo build --release --bin dtboot)")
    if not ok:
        raise NoTiming(dt)
    with open(dt, "rb") as f:
        ok = b"instr a call" in f.read()
    ck("cost: the timing emulator has the function probe (DTEMU_TIMING_FN_END)", ok,
       "" if ok else f"{dt} is built without the function probe (DTEMU_TIMING_FN_END): use a timing emulator that has it")
    if not ok:
        raise NoTiming(dt)
    shim = os.path.join(e.tmp, "timing")
    os.makedirs(shim, exist_ok=True)
    for d, src in (("target", os.path.join(timing, "target")), ("fw", os.path.join(os.path.abspath(U.EMU), "fw")),
                   ("sections", os.path.join(os.path.abspath(U.EMU), "sections"))):
        if not os.path.exists(os.path.join(shim, d)):
            os.symlink(src, os.path.join(shim, d))
    return shim


def trun(e, shim, name, length, events=(), fn=None, end=None, must_call=None, **kw):
    """A run in the timing emulator (exact); length and event times in M instructions-equivalent, scaled to cycles.
    -> {busy (%), ex (executed cycles), snap (with save=True), and with fn: calls, us (a call), ins (a call), blk (us a
    block)}. A probe on the audio interrupt (fn == ISR; must_call forces or lifts that) that counts no call measured
    nothing: that is a failure (a wrong address for this OS), and r has no us, ins or blk, so every bar on them fails
    too, never 0.0 us."""
    sc = lambda x: int(x * HT_SC)   # noqa: E731
    ev = []
    for t, kind, v in events:
        if kind == "press" and ":" in v and v.endswith("M"):
            k, h = v.split(":")
            v = f"{k}:{sc(int(h[:-1]))}M"
        elif kind == "turn":
            v = (v[0], v[1], sc(v[2]))
        ev.append((sc(t), kind, v))
    env = {"DTEMU_TIMING": "exact"}
    if fn is not None:
        env["DTEMU_TIMING_FN"] = f"{fn:x}"
        if end is not None:
            env["DTEMU_TIMING_FN_END"] = f"{end:x}"
    real = U.EMU
    U.EMU = shim
    try:
        out = e.run(name, sc(length), ev, env=env, **kw)
    finally:
        U.EMU = real
    r = {"snap": out} if out else {}
    m = re.search(r"(\d+) instructions \((\d+) executed", e.log)
    if m:
        r.update(busy=100.0 * int(m.group(2)) / int(m.group(1)), ex=int(m.group(2)))
    m = re.search(r"timing: fn \w+: (\d+) calls, (\d+) cycles = ([\d.]+) us a call, ([\d.]+) instr a call", e.log)
    if fn is not None:
        ck(f"{name}: the timing emulator has the function probe (DTEMU_TIMING_FN)", m is not None,
           "RYTM_EMU_TIMING needs the probe patch")
    if m and int(m.group(1)) == 0 and (fn == ISR if must_call is None else must_call):
        ck(f"{name}: the probe counted calls of {fn:x}", False,
           f"0 calls in the window: nothing runs at {fn:x} in this OS's image (a wrong address for it?), "
           f"nothing was measured")
        r.update(calls=0)
    elif m:
        calls = int(m.group(1))
        blocks = sc(length) / 264.0 * 1e6 / 667.0
        r.update(calls=calls, us=float(m.group(3)), ins=float(m.group(4)), blk=calls * float(m.group(3)) / blocks)
    return r


def stock_on(real):
    """(clock, kw for e.run) of stock 1.74 with the build's settings (heldtrig's base; kw's snap is its snapshot)."""
    clock = stockob_base(real)
    sec = os.path.join(os.path.abspath(real), "sections")
    return clock, dict(fw=HT_STOCK_FW, snap=os.path.join(sec, f"{HT_STOCK}.snap"), card=os.path.join(sec, f"{HT_STOCK}.img"))


def idle_states(e, stock=False):
    """[(state, snapshot, its clock, run kw)] for the idle base, stopped and playing (an empty pattern), on the build
    or on stock 1.74."""
    kw, clock, snap = {}, e.clock, e.snap
    if stock:
        clock, kw = stock_on(U.EMU)
        snap = kw.pop("snap")
    p = e.run(f"cost-{'stock' if stock else e.tag}-idle-play", 420, [(20, "press", "PLAY")], save=True, snap=snap,
              start=clock, **kw)
    return [("stop", snap, clock, kw), ("play", p, clock + 420, kw)]


def site_blk(e, shim, states, name, fn, end=None):
    """{state: us a block in fn}; a symbol the build does not have (fn None: renamed upstream?) fails, and gives
    None for every state (never 0, which would pass a bar)."""
    ck(f"{name}: the build has the symbol", fn is not None, "not in the manifest's elek symbols")
    if fn is None:
        return {st: None for st, *_ in states}
    return {st: trun(e, shim, f"{name}-{st}", COST_W, fn=fn, end=end, snap=snap, start=c, **kw).get("blk")
            for st, snap, c, kw in states}


def t_costvoice(e):
    """The silent-voice skip's site and its boot snapshot: off for good, so no time in the audio interrupt."""
    shim, states = cost_shim(e), idle_states(e)
    tot = {st: 0.0 for st, *_ in states}
    for n in ("core_voice_site", "core_voice_boot"):
        b = site_blk(e, shim, states, f"cv-{n}", elek_sym(e, "core:" + n))
        print(f"    {n}: us a block {b}")
        for st in tot:
            tot[st] = None if tot[st] is None or b[st] is None else tot[st] + b[st]
    for st, v in tot.items():
        ck(f"costvoice: idle {st}: core_voice_site + core_voice_boot at most 0.2 us a block", v is not None and v <= 0.2,
           "not measured" if v is None else f"{v:.2f} us")


# costlfo's bars. The build's LFO pass runs stock's own instructions (the site is not installed), so against stock it
# differs only in the cycles an instruction takes: where the build's code lies decides which of the pass's lines the
# cache keeps. Measured on 8 builds (eight builds of the FX lines; the model is exact, a rerun gives the same
# figure): stock's + 0.17 .. 0.40 us a block, with the same instructions a call as stock (1753.6 stopped, 1735.5 / 1735.6
# playing). The cut coming back (core_lfo_apply's site installed: 5 instructions a track) adds 65 instructions a call
# and 0.76 .. 1.0 us a block, stock's + 1.01 .. 1.26. So the instructions are the exact bar (no layout enters) and the
# time bar sits between the two: above the layout spread, below the cut.
LFO_US = 0.6          # us a block over stock's
LFO_INS = 1.0         # instructions a call over stock's (the cut: 65)


def t_costlfo(e):
    """core_lfo_apply: the LFO pass (from its site to the pass's return, 13 tracks a block) costs what stock's does."""
    shim = cost_shim(e)
    for (st, snap, c, kw), (_, ssnap, sc_, skw) in zip(idle_states(e), idle_states(e, True)):
        b = trun(e, shim, f"cl-{st}", COST_W, fn=LFO_SITE, snap=snap, start=c, **kw)
        s = trun(e, shim, f"cl-stock-{st}", COST_W, fn=LFO_SITE, snap=ssnap, start=sc_, **skw)
        print(f"    idle {st}: the LFO pass {b.get('blk')} us a block, {b.get('ins')} instructions a call; stock "
              f"{s.get('blk')}, {s.get('ins')}")
        ok = all(x.get(k) is not None for x in (b, s) for k in ("blk", "ins"))
        ck(f"costlfo: idle {st}: the LFO pass at most stock's + {LFO_INS:g} instructions a call",
           ok and b["ins"] <= s["ins"] + LFO_INS, f"{b.get('ins')} vs stock {s.get('ins')}")
        ck(f"costlfo: idle {st}: the LFO pass at most stock's + {LFO_US:g} us a block",
           ok and b["blk"] <= s["blk"] + LFO_US, f"{b.get('blk')} vs stock {s.get('blk')}")


def t_costmeter(e):
    """The audio load meter (core_load_in / core_load_out on the render bus): nobody reads it; only the block count."""
    shim, states = cost_shim(e), idle_states(e)
    tot = {st: 0.0 for st, *_ in states}
    for n in ("core_load_in", "core_load_out"):
        b = site_blk(e, shim, states, f"cm-{n}", elek_sym(e, "core:" + n))
        print(f"    {n}: us a block {b}")
        for st in tot:
            tot[st] = None if tot[st] is None or b[st] is None else tot[st] + b[st]
    for n in ("core_render_in", "core_render_out"):
        print(f"    {n}: us a block {site_blk(e, shim, states, f'cm-{n}', elek_sym(e, 'core:' + n))}")
    for st, v in tot.items():
        ck(f"costmeter: idle {st}: core_load_in + core_load_out at most 0.5 us a block", v is not None and v <= 0.5,
           "not measured" if v is None else f"{v:.2f} us")


# the sites the second trim leaves out (design.md 20): the tree's addresses and what stock has there. The
# delay's and the reverb's are all of stock's bytes on OS 1.74 (the OS these tests run on), the jsr with its
# displacement and the instruction after it (jsr 0x4010da24; move.w 0x8000fbb6,%d3 and jsr 0x4010d434; move.l
# #0x1000,%d4 at 1.74's addresses), so a pc-relative jsr to another target fails too
TRIM_SITES = (("core_fx_delay_site", 0x4010e758, "4ebaf25e36398000fbb6", "the delay's call"),
              ("core_fx_reverb_site", 0x4010e7b2, "4ebaec14283c00001000", "the reverb's call"),
              ("core_sample_intake_s", 0x401210c8, "4eb9", "the sample intake's call"),
              ("core_render_out", 0x40121656, "4cee3fffff4c", "the render's exit"))


def t_costsites(e):
    """The sites the second trim leaves out (delay, reverb, sample intake, render exit) and core_load_in cost nothing; the blocks are still counted."""
    shim, states = cost_shim(e), idle_states(e)
    for n, at, stock, what in TRIM_SITES:
        got, sym = e.peek(e.snap, at, max(6, len(stock) // 2)), elek_sym(e, "core:" + n) or 0
        ck(f"costsites: {what} ({at:#x}) is stock's instruction ({stock}), not a jsr to core's {n}",
           got.hex().startswith(stock) and got[:6] != b"\x4e\xb9" + sym.to_bytes(4, "big") and
           not (stock == "4eb9" and got[2] == 0x47), got.hex())
    tot = {st: 0.0 for st, *_ in states}
    for n in [x[0] for x in TRIM_SITES] + ["core_load_in"]:
        b = site_blk(e, shim, states, f"cs-{n}", elek_sym(e, "core:" + n))
        print(f"    {n}: us a block {b}")
        for st in tot:
            tot[st] = None if tot[st] is None or b[st] is None else tot[st] + b[st]
    for st, v in tot.items():
        ck(f"costsites: idle {st}: the four sites and core_load_in at most 0.2 us a block", v is not None and v <= 0.2,
           "not measured" if v is None else f"{v:.2f} us")
    cb = elek_sym(e, "core:core_block")
    ck("costsites: the build has core_block", bool(cb), "")
    if cb:
        end = e.run("cs-blocks", 200, UI_EVENTS[:3], save=True)
        d, n = e.u32(end, cb) - e.u32(e.snap, cb), e.u32(end, BLOCKS) - e.u32(e.snap, BLOCKS)
        print(f"    1 s: core_block +{d}, the OS's block counter +{n}")
        ck("costsites: core_block still counts every audio block (core_render_in counts it)", d == n and n > 1400, f"{d} of {n}")


def t_costmem(e):
    """Stock's memcpy and memset (core's detours): a copy under 88 bytes never leaves stock's code."""
    shim = cost_shim(e)
    for (st, snap, c, kw), (_, ssnap, sc_, skw) in zip(idle_states(e), idle_states(e, True)):
        for name, a in (("memcpy", MEMCPY), ("memset", MEMSET)):
            b = trun(e, shim, f"cmem-{name}-{st}", COST_W, fn=a, snap=snap, start=c, **kw)
            s = trun(e, shim, f"cmem-stock-{name}-{st}", COST_W, fn=a, snap=ssnap, start=sc_, **skw)
            print(f"    idle {st}: {name} {b.get('calls')} calls, {b.get('us')} us a call ({b.get('blk', 0):.2f} a "
                  f"block); stock {s.get('calls')} calls, {s.get('us')} us a call")
            if name == "memcpy" or b.get("calls"):
                ck(f"costmem: idle {st}: {name} at most stock's + 0.08 us a call",
                   b.get("us") is not None and s.get("us") is not None and b["us"] <= s["us"] + 0.08,
                   f"{b.get('us')} vs stock {s.get('us')}")


def held_extra(e, shim, stock):
    """base4 stopped on the TRIG page, 30 turns of encoder D with no trig and with 4 trigs held: {N: M cycles}."""
    kw, clock, snap = {}, e.clock, e.snap
    if stock:
        clock, kw = stock_on(U.EMU)
        snap = kw.pop("snap")
    ev, t = [(100, "press", "RECORD")], 140
    for n in HT_STEPS:
        ev.append((t, "press", f"T{n}"))
        t += 30
    ev.append((t, "press", "TRIG"))
    t += 460
    who = "stock" if stock else e.tag
    s = e.run(f"ch-{who}-setup", t, ev, save=True, snap=snap, start=clock, **kw)
    t0, turns, gap = 80, 30, 10
    end = t0 + turns * gap
    ex = {}
    for n in (0, 4):
        hold = [(t0 - 60 + 5 * i, "press", f"T{HT_STEPS[i]}:{end - t0 + 20}M") for i in range(n)]
        r = trun(e, shim, f"ch-{who}-{n}", end + 100, hold + [(t0, "turn", ("3:+1", turns, gap))], snap=s,
                 start=clock + t, **kw)
        ex[n] = r.get("ex", 0) / 1e6
    return ex


COST_LOOKS = 7.0   # M cycles over stock's for the 4 held trigs (the base, trim build 0: +9.3)


def t_costlooks(e):
    """Knob looks, faces and flags: with no entry registered, 4 held trigs cost at most stock's + COST_LOOKS M."""
    shim = cost_shim(e)
    sx, bx = held_extra(e, shim, True), held_extra(e, shim, False)
    sd, bd = sx[4] - sx[0], bx[4] - bx[0]
    print(f"    stopped, 4 held trigs: stock +{sd:.1f} M ({sx[0]:.1f} -> {sx[4]:.1f}), {e.tag} +{bd:.1f} M "
          f"({bx[0]:.1f} -> {bx[4]:.1f}): {bd - sd:+.1f} M over stock")
    ck(f"costlooks: 4 held trigs at most stock's + {COST_LOOKS} M cycles", bd - sd <= COST_LOOKS, f"{bd - sd:+.1f} M")


# the trim's bars on the whole interrupt and the busy figure: about half the trim's expected gain under the base
# (trim build 0: idle 426.5 / 526.4 us, busy project 627.5 / 622.0 us; idle busy 68.2 / 84.7 %)
COST_ISR = {("idle", "stop"): 423.5, ("idle", "play"): 523.5, ("busy", "stop"): 625.0, ("busy", "play"): 619.5}
COST_BUSY = {"stop": 67.8, "play": 84.3}


def t_cost(e):
    """The interrupt a block and the busy figure on the idle and the busy project, stopped and playing, against bars."""
    import lag_emu as L
    shim = cost_shim(e)
    states = [("idle",) + x for x in idle_states(e)]
    ev, t = project(100, {3, 4}, {0, 1, 2})
    p = e.run("cost-busy-play", t, ev, save=True, extra=L.sample_pokes())
    s = e.run("cost-busy-stop", 400, [(10, "press", "STOP")], save=True, snap=p, start=e.clock + t)
    states += [("busy", "stop", s, e.clock + t + 400, {}), ("busy", "play", p, e.clock + t, {})]
    for proj, st, snap, c, kw in states:
        r = trun(e, shim, f"cost-{proj}-{st}", COST_W, fn=ISR, end=ISR_END, snap=snap, start=c, **kw)
        us, ins, busy = r.get("us"), r.get("ins"), r.get("busy", 0.0)
        print(f"    {proj} {st}: the interrupt {us} us a block ({ins} instructions), busy {busy:.2f} %")
        ck(f"cost: {proj} {st}: the interrupt at most {COST_ISR[(proj, st)]} us a block",
           us is not None and us <= COST_ISR[(proj, st)], f"{us} us")
        if proj == "idle":
            ck(f"cost: idle {st}: busy at most {COST_BUSY[st]} %", busy <= COST_BUSY[st], f"{busy:.2f} %")


# ---- the level bars (the second trim: mods/0027-elekloader/design.md 20): a busy project costs at most what
# it does on 0.5.3 (rel0-5-3, 13d04dfb), measured the same way on the same two projects and windows:
#   project A: busy 94.73 / 97.96 % stopped / playing, the interrupt 586.1 / 597.0 us a block
#   project B: busy 94.44 / 98.00 %,                   the interrupt 584.3 / 596.1 us
# The bar is the busy figure (what is left for the UI: the core-ar2 port's UI side costs about 2 points less than 0.5.3's, so the
# same busy figure is reached with a longer interrupt). LEVEL_ISR is a guard under it, not 0.5.3's figure: the trimmed
# build's interrupt plus about 2 us. Absolute bars, so named only (as cost): a later feature that costs time in the
# interrupt must be weighed against them, and re-baselined only on purpose.
LEVEL_BUSY = {"A": {"stop": 94.8, "play": 98.0}, "B": {"stop": 94.5, "play": 98.0}}
LEVEL_ISR = {"A": {"stop": 600.0, "play": 606.0}, "B": {"stop": 600.0, "play": 606.0}}
LEVEL_PROJ = {"A": PROJ_A, "B": PROJ_B}


def level_states(e, proj, card=None):
    """[(state, snapshot, clock)] of a busy project, stopped (2 s after STOP) and playing; its voices checked: A has
    the two OFF-looping voices, B has none, both loop a wave on four."""
    import lag_emu as L
    kw = {"card": card} if card else {}
    ev, t = project(100, **LEVEL_PROJ[proj])
    p = e.run(f"level-{proj}-play", t, ev, save=True, extra=L.sample_pokes(), **kw)
    s = e.run(f"level-{proj}-stop", 400, [(10, "press", "STOP")], save=True, snap=p, start=e.clock + t, **kw)
    for st, snap in (("stop", s), ("play", p)):
        off, lp = off_loops(e, snap), looping(e, snap)
        ck(f"level {proj} {st}: {'two voices loop' if proj == 'A' else 'no voice plays'} the OFF sample, four loop a wave",
           len(off) == (2 if proj == "A" else 0) and len(lp) == 4, f"OFF {off}, waves {lp}")
    return [("stop", s, e.clock + t + 400), ("play", p, e.clock + t)]


def t_busylevel(e):
    """The busy projects (A: null's; B: without OFF-looping voices) cost at most what they do on 0.5.3: busy % and the interrupt."""
    shim = cost_shim(e)
    for proj in ("A", "B"):
        for st, snap, c in level_states(e, proj):
            r = trun(e, shim, f"level-{proj}-{st}", COST_W, fn=ISR, end=ISR_END, snap=snap, start=c)
            print(f"    project {proj} {st}: busy {r.get('busy', 0):.2f} %, the interrupt {r.get('us')} us a block "
                  f"({r.get('ins')} instructions)")
            ck(f"busylevel: {proj} {st}: busy at most {LEVEL_BUSY[proj][st]} % (0.5.3's)",
               r.get("busy", 100) <= LEVEL_BUSY[proj][st], f"{r.get('busy', 0):.2f} %")
            ck(f"busylevel: {proj} {st}: the interrupt at most {LEVEL_ISR[proj][st]} us a block",
               (r.get("us") or 1e9) <= LEVEL_ISR[proj][st], f"{r.get('us')} us")


# busyfps: SCOPE on the busy projects, the real engine core as the host (RYTM_TEENSY: its core/build/libcore and
# sim/rui_link.py, with RUI_SEQ_TICK=1 so the core paces its commits to 5 a second while the Rytm plays: the "capped"
# case, what a user sees). 0.5.3 on project A draws 9.0 new frames a second stopped and 3..4 playing; the build before
# the second trim (trim build 5) 4.7..5.7 and 0.3..0.7.
FPS_MIN = {"stop": 9.0, "play": 4.0}   # new frames a second on the Rytm's screen
FPS_WIN = (2.0, 5.0)                   # s into the run
FPS_MS = 5200
RUI_CB_N = 308                         # 0026's st: the new frames blitted (cb_n)


def fps_run(e, shim, name, snap, clock, card, stop, cap=True):
    """One SCOPE run in the timing emulator from a busy project's playing snapshot: NO at 0.7 s (ends the connect
    splash), UP + T9 at 0.9 s (SCOPE), STOP at 1.3 s (stop: the sound rings out), counted over FPS_WIN.
    cap False: the core without its sequencer tick, so it never paces its commits (a measurement, not the bar).
    -> {frames (new frames a second on the Rytm), sent (commits a second the core sent), ticks, busy, us}."""
    import socket
    import time
    st, commits = elek_sym(e, "rytm-sidecar:st"), elek_sym(e, "rytm-sidecar:commits")
    ck(f"{name}: the build has 0026's st and commits", bool(st and commits), f"{st} {commits}")
    link = os.path.join(os.path.abspath(U.TEENSY), "sim", "rui_link.py")
    lib = os.path.join(os.path.abspath(U.TEENSY), "core", "build", "libcore.dylib")
    ok = os.path.exists(link) and os.path.exists(lib)
    ck(f"{name}: the engine core is built (RYTM_TEENSY: sim/rui_link.py, core/build/libcore.dylib)", ok,
       "" if ok else f"{link} / {lib}: make -C core in {U.TEENSY}")
    if not (st and commits and ok):
        return {}
    ms = lambda m: f"{clock + m * 0.2 * HT_SC:.1f}M"   # noqa: E731  (an event m ms into the run, in cycles)
    ev = ["--press", f"NO@{ms(700)}", "--press", f"UP@{ms(900)}:{200 * 0.2 * HT_SC:.0f}M", "--press", f"T9@{ms(960)}"]
    if stop:
        ev += ["--press", f"STOP@{ms(1300)}"]
    so = socket.socket()
    so.bind(("127.0.0.1", 0))
    port = so.getsockname()[1]
    so.close()
    od = os.path.join(e.tmp, name)
    os.makedirs(os.path.join(od, "corecard"), exist_ok=True)
    log, txt = os.path.join(od, "link.jsonl"), os.path.join(od, "link.txt")
    with open(txt, "w") as lt:
        lp = subprocess.Popen([sys.executable, link, "--link", f"127.0.0.1:{port}", "--card", os.path.join(od, "corecard"),
                               "--log", log], stdout=lt, stderr=subprocess.STDOUT, cwd=os.path.abspath(U.TEENSY),
                              env=dict(os.environ, RUI_TAP="synth", **({"RUI_SEQ_TICK": "1"} if cap else {})))
        try:
            t0 = time.time()
            while "ready" not in open(txt).read():
                if time.time() - t0 > 60 or lp.poll() is not None:
                    ck(f"{name}: the engine core's link started", False, open(txt).read()[-300:])
                    return {}
                time.sleep(0.05)
            peek = [st + RUI_CB_N, st + 8]
            cmd = [os.path.join(shim, "target", "release", "dtboot"), e.fw, "--load", snap, "--card", card,
                   "--instr", f"{FPS_MS * 0.2 * HT_SC:.0f}M", "--every", "33M", "--usb-host", "--usb-midi-real",
                   "--ob-link", f"127.0.0.1:{port}"] + ev
            r = subprocess.run(cmd, cwd=shim, capture_output=True, text=True,
                               env=dict(os.environ, DTEMU_TIMING="exact", DTEMU_TIMING_FN=f"{ISR:x}",
                                        DTEMU_TIMING_FN_END=f"{ISR_END:x}", DTBOOT_PEEK=",".join(f"{x:x}" for x in peek),
                                        DTBOOT_END_PNG=os.path.join(e.out, f"{name}.png")))
            out = r.stdout + r.stderr
            ck(f"{name}: runs without a fault", "FAULT" not in out and r.returncode == 0, out[-300:] if r.returncode else "")
            try:
                lp.wait(timeout=60)
            except subprocess.TimeoutExpired:
                lp.kill()
        finally:
            if lp.poll() is None:
                lp.kill()
    rows, cur = [], None
    for line in out.splitlines():   # a status line "<clock>M busy=..." then its "peek [a]=v ..."
        m = re.match(r"\s*(\d+)M busy=", line)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r"\s*peek (.*)", line)
        if m and cur is not None:
            rows.append((cur, {int(x, 16): int(v, 16) for x, v in re.findall(r"\[([0-9a-f]{8})\]=([0-9a-f]{8})", line)}))
            cur = None
    sec = lambda c: (c - clock) / 264.0   # noqa: E731
    w = [x for x in rows if FPS_WIN[0] - 0.07 <= sec(x[0]) <= FPS_WIN[1] + 0.07]
    res = {}
    if len(w) >= 2 and all(k in w[0][1] and k in w[-1][1] for k in peek):
        span = sec(w[-1][0]) - sec(w[0][0])
        res.update(frames=((w[-1][1][peek[0]] - w[0][1][peek[0]]) % (1 << 32)) / span,
                   ticks=((w[-1][1][peek[1]] - w[0][1][peek[1]]) % (1 << 32)) / span)
    evs = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
    res["sent"] = sum(1 for x in evs if x.get("tx") == "commit" and FPS_WIN[0] <= x["t"] < FPS_WIN[1]) / (FPS_WIN[1] - FPS_WIN[0])
    m = re.search(r"(\d+) instructions \((\d+) executed", out)
    if m:
        res["busy"] = 100.0 * int(m.group(2)) / int(m.group(1))
    m = re.search(r"timing: fn \w+: (\d+) calls, (\d+) cycles = ([\d.]+) us a call", out)
    if m and int(m.group(1)) == 0:
        ck(f"{name}: the probe counted calls of the audio interrupt", False,
           f"0 calls in the window: nothing runs at {ISR:x} in this OS's image, nothing was measured")
    elif m:
        res["us"] = float(m.group(3))
    return res


def t_busyfps(e):
    """SCOPE on the busy projects (A and B), the engine core as the host: at least 9 new frames a second stopped, 4 playing."""
    shim = cost_shim(e)
    for proj in ("A", "B"):
        card = os.path.join(e.tmp, f"fps-{proj}.img")
        subprocess.run(["cp", "-c", e.card, card], check=True)
        (_, _, _), (_, play, clock) = level_states(e, proj, card=card)
        for st in ("stop", "play"):
            c2 = os.path.join(e.tmp, f"fps-{proj}-{st}.img")
            subprocess.run(["cp", "-c", card, c2], check=True)
            r = fps_run(e, shim, f"fps-{proj}-{st}", play, clock, c2, st == "stop")
            print(f"    project {proj} {st}: {r.get('frames')} new frames a second on the Rytm ({r.get('sent')} commits a "
                  f"second sent, {r.get('ticks')} UI ticks a second; busy {r.get('busy', 0):.2f} %, the interrupt {r.get('us')} us)")
            ck(f"busyfps: {proj} {st}: the core sent SCOPE frames (the page is open)", (r.get("sent") or 0) >= 3, str(r.get("sent")))
            ck(f"busyfps: {proj} {st}: at least {FPS_MIN[st]} new frames a second on the Rytm's screen",
               (r.get("frames") or 0) >= FPS_MIN[st], f"{r.get('frames')}")


LFO_FLAG = 0x100   # lock.c's LFO, in a core_lock_codes code: an LFO destination


# ---------------------------------------------------------------------------- the parameter gates (core patch
# core-ar2-0.23-param-gates.patch, param.s; 0027 design.md 23): three exact skips in the audio interrupt's parameter
# pass, which stock runs in full every block. The tree's addresses (OS 1.73; the port translates them):
PARAM_COUNTERS = ("core_param_c_skips", "core_param_g_skips", "core_param_r_skips")
PASS0, PASS_END = 0x40120c8e, 0x40120fa8       # the pass's first instruction (the smoother), G's end (stock's own skip lands there)
C_SITE, C_JOIN = 0x40120dea, 0x40120e32        # C (lea 0x8000f7a8,%a0) and where it ends
G_SITE, R_SITE = 0x40120f54, 0x4011ddbe        # G (tst.l 0x8000ed74), R (the route routine's entry)
PARAM_STOCK = ((C_SITE, "41f98000f7a8", "core_param_c"), (G_SITE, "4ab98000ed74", "core_param_g"),
               (R_SITE, "4feffff07004", "core_param_r"))
# what the rules read (SRAM; the same on both OSes): C's 13 longs, the 12 macro words (the first 12 words of the
# smoother's target, state (longs) and effective arrays), the 13 tracks' velocity / aftertouch routes (4 + 4 of {amount,
# index} each), their sources, the 48 performance routes ({amount, index})
C_LONGS, TARGET, STATE, EFF, ROUTES = 0x8000e438, 0x8000e57c, 0x8000ee84, 0x8000f774, 0x8000ea3c
STEPS, VELS, ATS, PERF_ROUTES = 0x80005f10, 0x800067c4, 0x800067de, 0x8000ebbc
# C's 13 longs are rebuilt every block, before C, from the words at C_IN (a poke of the longs themselves is overwritten
# before C reads them): random words there are the slide poke (measured: random C_IN gives 12 of the 13 longs not 0)
C_IN, C_IN_N = 0x80005e10, 0x98
SCN_G, SCN_V, SCN_N = 0x8000ecac, 0x8000ed0c, 0x60   # the scene locks' g and value words (pm_emu.py's SCN_G / SCN_V)
SRAM0, SRAM_N = 0x80000000, 0x10000
# the bars (named paramcost; the timing emulator, 2 s windows): the pass from its first instruction to G's end, a block,
# on the busy projects A and B, stopped and playing. Before the gates: 56.3 us and 11,351 instructions in all
# four states; with them 39.6 us and 6,222 (G and R also test C's 13 longs; 36.2 us and 5,806 without that,
# which was not exact during a slide: design.md 23). With G and R also testing their destination words' range:
# 46.3 us and 6,946. The instruction bar is exact (no cache, no layout in it) and fails if any one gate
# stops skipping (G, the smallest, saves about 920); the us bar leaves 2.2 us for layout.
PASS_US, PASS_INS = 48.5, 7300
# compared at G's end too: all but d1, d2 and d3, G's last values (they follow the data), which the
# skip leaves as found; paramexact's "dead" case scrambles them and compares the interrupt's end (ISR_END, its rte)
END_REGS = (0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)
# the inputs of stages D (scene locks: its gate word) and F (control in), between C's end and G
D_GATE, F_IN = 0x8000fce8, (0x8000fcf8, 0x8000fcfc, 0x8000fd00)


def dma_ring(e, snap):
    """(lo, n) of the codec's receive ring in SRAM: eDMA channel 52's destination (it writes the ring with time, not
    the CPU: a run whose CPU got to a point sooner finds fewer frames in it)"""
    r = subprocess.run([os.path.join(U.EMU, "target", "release", "dtpeek"), snap, "tcd", "52"], cwd=U.EMU,
                       env=dict(os.environ, DTEMU_FW=e.fw), capture_output=True, text=True, check=True).stdout
    f = {k: int(v, 16) for k, v in re.findall(r"(\w+): ([0-9a-f]+)", r)}
    nb, span = f["nbytes"] & 0xffff, (-f["dlast"]) & 0xffffffff
    return f["daddr"] - (f["biter"] - f["citer"]) * nb, span


def regs(snap):
    """d0..d7, a0..a7, pc of a snapshot (rytm-emu's snapshot.rs: the header, the main OS's sha256 as a bincode string,
    then CpuState's d[8], a[8], pc, little-endian)"""
    with open(snap, "rb") as f:
        b = f.read(160)
    o = 12 + 8 + int.from_bytes(b[12:20], "little")
    return [int.from_bytes(b[o + 4 * i:o + 4 * i + 4], "little") for i in range(17)]


def param_syms(e):
    s = {n: elek_sym(e, "core:" + n) for n in ("core_param_skip_want", "core_param_c", "core_param_g", "core_param_r",
                                                "core_param_c_skip", "core_param_g_skip", "core_param_r_skip") + PARAM_COUNTERS}
    ck("param: the build has the parameter gates (core's param.s)", all(s.values()), ", ".join(n for n, a in s.items() if not a))
    return s if all(s.values()) else None


def param_sites(e, snap, s):
    """the three sites hold core's jmp to its gate"""
    for at, stock, n in PARAM_STOCK:
        got = e.peek(snap, at, 6)
        ck(f"param: {at:#x} (stock {stock}) jumps to core's {n}", got == b"\x4e\xf9" + s[n].to_bytes(4, "big"), got.hex())


def pcounts(e, snap, s):
    return {n: e.u32(snap, s[n]) for n in PARAM_COUNTERS}


def t_paramcost(e):
    """The parameter pass a block on the busy projects A and B, stopped and playing: at most PASS_US us and PASS_INS instructions; the gates leave C, G and R out."""
    shim = cost_shim(e)
    s = param_syms(e)
    for proj in ("A", "B"):
        for st, snap, c in level_states(e, proj):
            r = trun(e, shim, f"pcost-{proj}-{st}", COST_W, fn=PASS0, end=PASS_END, snap=snap, start=c, save=True)
            us, ins, calls = r.get("us"), r.get("ins"), r.get("calls")
            blk = r.get("blk")
            d = {}
            if s and r.get("snap"):
                c1 = pcounts(e, r["snap"], s)
                d = {n: c1[n] - v for n, v in pcounts(e, snap, s).items()}
            print(f"    project {proj} {st}: the pass {us} us a call, {ins} instructions, {calls} calls ({blk} us a block); "
                  f"left out: {d}")
            ck(f"paramcost: {proj} {st}: the pass at most {PASS_US} us a block", blk is not None and blk <= PASS_US, f"{blk}")
            ck(f"paramcost: {proj} {st}: the pass at most {PASS_INS} instructions", ins is not None and ins <= PASS_INS, f"{ins}")
            if s and calls:
                ck(f"paramcost: {proj} {st}: C and G left out in every block, R in all 26 calls a block (nothing moves)",
                   d.get("core_param_c_skips", 0) >= calls and d.get("core_param_g_skips", 0) >= calls and
                   d.get("core_param_r_skips", 0) >= 26 * calls, f"{d}, {calls} blocks")


class ParamProbe:
    """The parameter pass one block at a time: from a snapshot at its first instruction (PASS0), the block with the gates
    as booted and with core_param_skip_want poked to 0 (stock's pass), the same state in: at C's end (C_JOIN) all 16
    registers, at G's end (PASS_END) all of SRAM but the interrupt's stack and the codec's receive ring (the eDMA's,
    which moves with the instructions run, not with the pass) must be the same."""

    def __init__(self, e):
        self.e, self.s = e, param_syms(e)
        self.ring = dma_ring(e, e.snap)
        ck("param: the codec's receive ring is in SRAM (eDMA 52), left out of the compare",
           SRAM0 <= self.ring[0] and self.ring[0] + self.ring[1] <= SRAM0 + SRAM_N and 0 < self.ring[1] <= 0x2000,
           f"{self.ring[0]:#x} +{self.ring[1]:#x}")

    def to_pass(self, name, snap, start, events=(), length=0, extra=()):
        """the next pass's first instruction after `length` M (with events) from snap -> its snapshot"""
        if length:
            snap = self.e.run(name + "-lead", length, events, save=True, snap=snap, start=start, extra=extra)
            extra = ()
        end = self.e.run(name, 50, save=True, snap=snap, extra=list(extra) + ["--break", f"{PASS0:x}"])
        ck(f"{name}: stops at the parameter pass", "BREAK at 0x%08x" % PASS0 in self.e.log, self.e.log[-300:])
        return end

    def block(self, name, snap, both=(), on_extra=(), join=()):
        """one pass from snap, gates on (as booted, plus on_extra) and off -> (on run's end, what differs, on's counts).
        join: --poke args written at C's end (C_JOIN), before D..G, in both runs. What differs: all 16 registers at C's
        end, END_REGS at G's end (PASS_END: G's skip leaves the registers stock's G leaves there, but d1, d2 and d3), and all
        SRAM at G's end."""
        e, s = self.e, self.s
        res = {}
        for mode in ("on", "off"):
            pk = list(both) + (list(on_extra) if mode == "on" else byte_pokes(e, snap, s, ["core_param_skip_want"], 0))
            j = e.run(f"{name}-{mode}-c", 5, save=True, snap=snap, extra=pk + ["--break", f"{C_JOIN:x}"])
            ck(f"{name}-{mode}: reached C's end", "BREAK at 0x%08x" % C_JOIN in e.log, e.log[-300:])
            rj = regs(j)
            end = e.run(f"{name}-{mode}", 5, save=True, snap=j, extra=list(join) + ["--break", f"{PASS_END:x}"])
            ck(f"{name}-{mode}: reached the pass's end", "BREAK at 0x%08x" % PASS_END in e.log, e.log[-300:])
            sp = regs(end)[15]
            mem = bytearray(e.peek(end, SRAM0, SRAM_N))
            if SRAM0 <= sp < SRAM0 + SRAM_N:      # the stack below the interrupt's frame: scratch
                lo = max(0, sp - SRAM0 - 0x400)
                mem[lo:sp - SRAM0] = bytes(sp - SRAM0 - lo)
            lo, n = self.ring[0] - SRAM0, self.ring[1]
            mem[lo:lo + n] = bytes(n)
            c0, c1 = pcounts(e, snap, s), pcounts(e, end, s)
            res[mode] = (end, rj, bytes(mem), {n: c1[n] - c0[n] for n in PARAM_COUNTERS}, regs(end))
        on, off = res["on"], res["off"]
        ck(f"{name}: no gate counts with the byte poked to 0", not any(off[3].values()), str(off[3]))
        rd = [i for i in range(16) if on[1][i] != off[1][i]]
        rd += [100 + i for i in END_REGS if on[4][i] != off[4][i]]   # 100 + i: a register at G's end
        md = [i for i in range(0, SRAM_N, 4) if on[2][i:i + 4] != off[2][i:i + 4]]
        return on[0], rd, md, on[3]

    def chain(self, name, snap, n, both=(), on_extra=(), per=None):
        """n passes in a row from snap -> [(registers that differ (at C's end; 100 + i at G's end), SRAM words that
        differ, counts)]. per: a function (k, snapshot) -> the --poke args of pass k (both runs), instead of `both`"""
        out = []
        for k in range(n):
            end, rd, md, cnt = self.block(f"{name}{k}", snap, per(k, snap) if per else both, on_extra)
            out.append((rd, md, cnt))
            if k + 1 < n:
                snap = self.e.run(f"{name}{k}-next", 50, save=True, snap=end, extra=["--break", f"{PASS0:x}"])
                ck(f"{name}{k}: the next pass", "BREAK at 0x%08x" % PASS0 in self.e.log, self.e.log[-300:])
        return out


def poke_words(e, snap, addr, vals, size=2):
    """--poke args writing big-endian values of `size` bytes from addr (whole words, the rest as the snapshot holds)"""
    b = bytearray(e.peek(snap, addr & ~3, (addr & 3) + len(vals) * size + 4))
    for i, v in enumerate(vals):
        o = (addr & 3) + i * size
        b[o:o + size] = (v & ((1 << 8 * size) - 1)).to_bytes(size, "big")
    return mem_pokes(e, snap, {addr & ~3: bytes(b[:(len(b) // 4) * 4])})


def amounts(e, snap, addr, n, rng):
    """--poke args: n {amount, index} longs from addr with random amounts (the high words), the indexes kept"""
    b = bytearray(e.peek(snap, addr, 4 * n))
    for j in range(n):
        b[4 * j:4 * j + 2] = rng.randrange(0x10000).to_bytes(2, "big")
    return mem_pokes(e, snap, {addr: bytes(b)})


def always_skip(e, snap, s, g):
    """--poke args turning gate g's first instruction (core_param_<g>) into a bra.w to its skip label"""
    at, to = s[f"core_param_{g}"], s[f"core_param_{g}_skip"]
    return mem_pokes(e, snap, {at: bytes([0x60, 0x00]) + (to - (at + 2)).to_bytes(2, "big")})


def amounts0(e, snap):
    """--poke args setting the 13 x 8 velocity / aftertouch route amounts (the high words) to 0, the indexes kept"""
    b = bytearray(e.peek(snap, ROUTES, 4 * 13 * 8))
    for j in range(13 * 8):
        b[4 * j:4 * j + 2] = bytes(2)
    return mem_pokes(e, snap, {ROUTES: bytes(b)})


def t_paramexact(e):
    """The parameter gates change nothing: pass by pass, gates on against off from the same state (registers at C's end, all SRAM at the pass's end), through knob moves, a p-lock, MIDI CC bursts, a kit reload, STOP / PLAY, and poked slides, velocity routes and performance macros."""
    import random
    import lag_emu as L
    pp = ParamProbe(e)
    s = pp.s
    if not s:
        return
    param_sites(e, e.snap, s)
    ck("paramexact: the gates are on after boot (core_param_skip_want 1)", e.peek(e.snap, s["core_param_skip_want"], 1)[0] == 1,
       str(e.peek(e.snap, s["core_param_skip_want"], 1)[0]))
    ev, t = project(100, **PROJ_B)
    play = e.run("pe-B", t, ev, save=True, extra=L.sample_pokes())
    tp = e.clock + t
    cc = lambda v: bytes(b for ch in range(12) for n in (7, 10, 74, 71, 16, 17, 82, 83, 84, 85, 95, 3, 11, 102, 103, 104, 105)
                         for b in (0xB0 | ch, n, v))   # noqa: E731
    reload = [(0, "press", "FUNC:300M"), (20, "press", "PLAYMODE"), (400, "press", "UP"), (500, "press", "UP"),
              (600, "press", "UP"), (700, "press", "YES"), (1000, "press", "YES")]
    # (name, lead events (M from the playing snapshot), lead length, blocks, the gates expected to run (not skip) in
    # some block: a set of "C", "G", "R")
    keys = [
        ("rest", [], 10, 4, set()),
        ("knob", [(10, "press", "FLTR"), (20, "turn", ("1:+1", 40, 2))], 60, 6, set()),
        ("plock", [(10, "press", "RECORD"), (40, "press", "T3:200M"), (60, "turn", ("1:+8", 10, 6)),
                   (300, "press", "RECORD")], 320, 6, set()),
        ("ccburst", [(10, "usb", cc(90)), (60, "usb", cc(30))], 64, 6, set()),
        ("perfkeys", [(10, "press", "PERF"), (40, "press", "BD:300M"), (60, "turn", ("1:+8", 10, 6)),
                      (200, "turn", ("0:+8", 10, 6))], 300, 6, set()),
        ("reload", reload, 1080, 4, set()),
        ("stop", [(10, "press", "STOP")], 20, 4, set()),
        ("play", [(10, "press", "STOP"), (200, "press", "PLAY")], 210, 4, set()),
    ]
    for name, evs, ln, n, want in keys:
        sn = pp.to_pass(f"pe-{name}", play, tp, evs, ln)
        out = pp.chain(f"pe-{name}-", sn, n)
        summ = [(len(rd), len(md), cnt) for rd, md, cnt in out]
        print(f"    {name}: {n} passes: (registers, SRAM words that differ, counts) {summ}")
        ck(f"paramexact {name}: registers at C's end and G's end the same, gates on and off, every pass",
           not any(rd for rd, _, _ in out),
           str([rd for rd, _, _ in out]))
        ck(f"paramexact {name}: all SRAM the same at the pass's end, gates on and off, every pass",
           not any(md for _, md, _ in out), str([[hex(SRAM0 + i) for i in md[:6]] for _, md, _ in out]))
    # the macros as the perf keys left them (the emulator's pads may move none): said, not checked
    end = e.run("pe-perfkeys-held", 250, [(10, "press", "PERF"), (40, "press", "BD:300M"), (60, "turn", ("1:+8", 10, 6))],
                save=True, snap=play, start=tp)
    print(f"    perf keys: the 12 macro words while BD is held {e.peek(end, EFF, 24).hex()}")
    # the inputs the keys do not reach in the emulator, poked into the pass's snapshot (the "runs" side of each rule)
    rng = random.Random(1205)
    base = pp.to_pass("pe-poke", play, tp, [], 10)
    mac = [0, 0, 0, 0x3000, 0, 0, 0, 0, 0, 0x7f00, 0, 0]
    pokes = [
        ("slide", mem_pokes(e, base, {C_IN: bytes(rng.randrange(256) for _ in range(C_IN_N)),
                                      STEPS: bytes(rng.randrange(256) for _ in range(1092))}), {"C", "G", "R"}),
        ("steps", mem_pokes(e, base, {STEPS: bytes(rng.randrange(256) for _ in range(1092))}), set()),
        ("macro", poke_words(e, base, TARGET, mac) + poke_words(e, base, STATE, [v << 16 for v in mac], 4) +
         poke_words(e, base, EFF, mac) + amounts(e, base, PERF_ROUTES, 48, rng), {"G"}),
        ("perfroutes", amounts(e, base, PERF_ROUTES, 48, rng), set()),
        ("velroute", amounts(e, base, ROUTES, 13 * 8, rng) +
         poke_words(e, base, VELS, [rng.randrange(1, 0x8000) for _ in range(13)]), {"R"}),
        ("atroute", poke_words(e, base, ATS, [rng.randrange(1, 0x8000) for _ in range(13)]), set()),
        ("vel0", amounts(e, base, ROUTES, 13 * 8, rng) + poke_words(e, base, VELS, [0] * 13) +
         poke_words(e, base, ATS, [0] * 13), set()),
    ]
    for name, pk, want in pokes:
        out = pp.chain(f"pe-p{name}-", base, 2, both=pk)
        summ = [(len(rd), len(md), cnt) for rd, md, cnt in out]
        print(f"    poked {name}: (registers, SRAM words that differ, counts) {summ}")
        ck(f"paramexact poked {name}: registers at C's and G's end and all SRAM the same, gates on and off",
           not any(rd or md for rd, md, _ in out), str([(rd, [hex(SRAM0 + i) for i in md[:6]]) for rd, md, _ in out]))
        cnt = out[0][2]
        ran = {g for g, n in (("C", "core_param_c_skips"), ("G", "core_param_g_skips")) if cnt[n] == 0}
        if cnt["core_param_r_skips"] < 26:
            ran.add("R")
        ck(f"paramexact poked {name}: the gates that must run did (C/G not counted, R under 26): {sorted(want)}",
           want <= ran, f"ran {sorted(ran)}, counts {cnt}")
    # the bite: a C gate that always skips (its first test a bra to its skip) must be seen on the poked slide
    sl = pokes[0][1]
    bra = s["core_param_c_skip"] - (s["core_param_c"] + 2)
    word = e.peek(base, s["core_param_c"] & ~3, 4)
    o = s["core_param_c"] & 3
    bad = bytearray(word)
    bad[o:o + 2] = bytes([0x60, bra])
    bite = mem_pokes(e, base, {s["core_param_c"] & ~3: bytes(bad)})
    _, rd, md, cnt = pp.block("pe-bite", base, both=sl, on_extra=bite)
    print(f"    bite (C always skips, a slide poked): registers {rd}, SRAM words {len(md)}, counts {cnt}")
    ck("paramexact: a C gate that skips a slide is seen (registers or SRAM differ)", rd or md, f"{rd} {len(md)}")
    # G and R bites: each gate's first instruction a bra.w to its skip, on the input that makes it run
    # (G's bite on all 12 macros held: the "macro" poke's two macros may have no route assigned in project B, and G then
    # writes nothing either way)
    mac12 = [rng.randrange(0x100, 0x7f00) for _ in range(12)]
    allmac = (poke_words(e, base, TARGET, mac12) + poke_words(e, base, STATE, [v << 16 for v in mac12], 4) +
              poke_words(e, base, EFF, mac12) + amounts(e, base, PERF_ROUTES, 48, rng))
    for g, pk in (("g", allmac), ("r", pokes[4][1])):
        _, rd, md, cnt = pp.block(f"pe-bite{g}", base, both=pk, on_extra=always_skip(e, base, s, g))
        print(f"    bite ({g.upper()} always skips, its input poked): registers {rd}, SRAM words {len(md)}, counts {cnt}")
        ck(f"paramexact: a {g.upper()} gate that always skips is seen (registers or SRAM differ)", rd or md, f"{rd} {len(md)}")
    # d1, d2 and d3 at G's end: G's last values (d2 the last route's index), which the skip leaves as found.
    # Scrambled (the skip's counter load, movea.l core_param_g_skips,%a0, poked into moveq #-91,%d1 / moveq #-61,%d2 /
    # moveq #-1,%d3: the count then goes wrong, %a0 is restored after it), the interrupt's end (its rte: every
    # register restored; the stack and the codec's receive ring left out) and all SRAM the same as stock's: nothing
    # reads them before
    code = e.peek(base, s["core_param_g_skip"], 0x40)
    ld = bytes.fromhex("2079") + s["core_param_g_skips"].to_bytes(4, "big")
    i0 = code.find(ld)
    ck("paramexact: G's skip path loads its counter (movea.l) where the scramble expects it", i0 >= 0, str(i0))
    scr = mem_pokes(e, base, {s["core_param_g_skip"] + i0: bytes.fromhex("72a574c376ff")})
    for name, pk in (("rest", []), ("steps", pokes[1][1])):
        res = {}
        for mode in ("on", "off"):
            x = list(pk) + (scr if mode == "on" else byte_pokes(e, base, s, ["core_param_skip_want"], 0))
            g = e.run(f"pe-dead{name}-{mode}-g", 5, save=True, snap=base, extra=x + ["--break", f"{PASS_END:x}"])
            r = e.run(f"pe-dead{name}-{mode}", 5, save=True, snap=g, extra=["--break", f"{ISR_END:x}"])
            ck(f"pe-dead{name}-{mode}: reached the interrupt's rte", "BREAK at 0x%08x" % ISR_END in e.log, e.log[-300:])
            mem = bytearray(e.peek(r, SRAM0, SRAM_N))
            sp = regs(r)[15]
            if SRAM0 <= sp < SRAM0 + SRAM_N:
                lo = max(0, sp - SRAM0 - 0x400)
                mem[lo:sp - SRAM0] = bytes(sp - SRAM0 - lo)
            lo, n = pp.ring[0] - SRAM0, pp.ring[1]
            mem[lo:lo + n] = bytes(n)
            res[mode] = (regs(g), regs(r), bytes(mem))
        a, b = res["on"], res["off"]
        gd = [i for i in (1, 2, 3) if a[0][i] != b[0][i]]
        rd = [i for i in range(16) if a[1][i] != b[1][i]]
        md = [i for i in range(0, SRAM_N, 4) if a[2][i:i + 4] != b[2][i:i + 4]]
        print(f"    dead {name}: d1/d2/d3 at G's end differ {gd}; at the rte registers {rd}, SRAM words {len(md)}")
        ck(f"paramexact dead {name}: d1, d2 and d3 scrambled at G's end, the interrupt's end and all SRAM stock's",
           gd == [1, 2, 3] and not rd and not md, f"{gd} {rd} {[hex(SRAM0 + i) for i in md[:6]]}")
    # transitions: an input that makes a gate run, then back to 0, pass by pass (each pass gates on against
    # off from the same state); the gate must run in some pass and skip in a later one
    small = [0, 0, 0, 0x0100, 0, 0, 0, 0, 0, 0x0080, 0, 0]       # two macros a little above 0 (8.8), held then let go
    held = (poke_words(e, base, TARGET, small) + poke_words(e, base, STATE, [v << 16 for v in small], 4) +
            poke_words(e, base, EFF, small) + amounts(e, base, PERF_ROUTES, 48, rng))
    vel = amounts(e, base, ROUTES, 13 * 8, rng)
    vels = [rng.randrange(1, 0x8000) for _ in range(13)]
    trans = [
        # the macros let go after the first pass: the targets 0 and the smoother's state half a unit above it (the last
        # step of its way down), so eff reaches 0 and G stops
        ("release", "G", 4, lambda k, sn: held if k == 0 else poke_words(e, sn, TARGET, [0] * 12) +
         (poke_words(e, sn, STATE, [0x8000 if v else 0 for v in small], 4) if k == 1 else [])),
        # the route amounts to 0 while the tracks keep their velocity
        ("amount0", "R", 3, lambda k, sn: vel + poke_words(e, sn, VELS, vels) if k == 0 else
         amounts0(e, sn) + poke_words(e, sn, VELS, vels)),
        # aftertouch back to 0 (velocity 0 throughout)
        ("at0", "R", 3, lambda k, sn: vel + poke_words(e, sn, VELS, [0] * 13) +
         poke_words(e, sn, ATS, [rng.randrange(1, 0x8000) for _ in range(13)] if k == 0 else [0] * 13)),
    ]
    cn = {"G": "core_param_g_skips", "R": "core_param_r_skips"}
    for name, g, n, per in trans:
        out = pp.chain(f"pe-t{name}-", base, n, per=per)
        summ = [(len(rd), len(md), cnt[cn[g]]) for rd, md, cnt in out]
        ran = [cnt[cn[g]] < (26 if g == "R" else 1) for _, _, cnt in out]
        print(f"    {name}: {n} passes (registers, SRAM words that differ, {g}'s skips) {summ}")
        ck(f"paramexact {name}: registers and all SRAM the same, gates on and off, every pass",
           not any(rd or md for rd, md, _ in out), str([(rd, [hex(SRAM0 + i) for i in md[:6]]) for rd, md, _ in out]))
        ck(f"paramexact {name}: {g} runs, then skips in a later pass (the transition is in the run)",
           True in ran and False in ran[ran.index(True):], str(ran))


def t_paramrange(e):
    """G and R write their destinations with a saturating add, so in a pass where they would add 0 stock's
    G and R can still change a destination word that was out of range before them. The rules skip them then: exact only
    if no such word reaches them. Tested directly: at C's end (after A rebuilt the effective array, before D, E, F and
    G) random 16-bit words (0x8000..0xffff too) poked into every effective word but the 12 macro words (left 0: G
    skips), gates on against off from the same state: registers and all SRAM at G's end the same. With the route
    inputs at rest (R skips on amounts 0), with random amounts and velocity / aftertouch 0 (R skips on its source 0),
    with velocities and amounts 0; and with stages D (scene locks: the gate word set, random scene-lock pairs) and F
    (control in: random input words) active between C's end and G."""
    import random
    import lag_emu as L
    pp = ParamProbe(e)
    if not pp.s:
        return
    ev, t = project(100, **PROJ_B)
    play = e.run("pr-B", t, ev, save=True, extra=L.sample_pokes())
    base = pp.to_pass("pr-poke", play, e.clock + t, [], 10)
    rng = random.Random(1206)

    def rand_eff():   # eff[12..571] random, the 12 macro words as the snapshot holds them (0)
        return mem_pokes(e, base, {EFF + 24: bytes(rng.randrange(256) for _ in range(2 * (572 - 12)))})

    def d_on():
        return mem_pokes(e, base, {D_GATE: rng.randrange(1, 1 << 16).to_bytes(4, "big"),
                                   SCN_G: b"".join(rng.randrange(572).to_bytes(2, "big") for _ in range(SCN_N // 2)),
                                   SCN_V: bytes(rng.randrange(256) for _ in range(SCN_N))})

    def f_on():
        return mem_pokes(e, base, {a: rng.randrange(1, 1 << 16).to_bytes(4, "big") for a in F_IN})

    cases = []
    for k in range(3):
        cases.append((f"rest{k}", [], rand_eff()))
    cases += [
        ("vel0", amounts(e, base, ROUTES, 13 * 8, rng) + poke_words(e, base, VELS, [0] * 13) + poke_words(e, base, ATS, [0] * 13),
         rand_eff()),
        ("amt0", poke_words(e, base, VELS, [rng.randrange(1, 0x8000) for _ in range(13)]) + amounts0(e, base), rand_eff()),
        ("scene0", [], rand_eff() + d_on()),
        ("scene1", [], rand_eff() + d_on()),
        ("ctlin0", [], rand_eff() + f_on()),
        ("ctlin1", [], rand_eff() + f_on()),
        ("both", [], rand_eff() + d_on() + f_on()),
    ]
    for name, both, join in cases:
        _, rd, md, cnt = pp.block(f"pr-{name}", base, both=both, join=join)
        print(f"    {name}: registers {rd}, SRAM words {len(md)}, counts {cnt}")
        ck(f"paramrange {name}: registers and all SRAM at G's end the same, gates on and off",
           not rd and not md, f"{rd} {[hex(SRAM0 + i) for i in md[:8]]}")
        ck(f"paramrange {name}: G and R ran (a destination word out of range)",
           cnt["core_param_g_skips"] == 0 and cnt["core_param_r_skips"] < 26, str(cnt))
    # words in range (0..0x7fff) are left alone by stock's G and R: there the gates still skip, and the pass is the same
    _, rd, md, cnt = pp.block("pr-inrange", base, join=mem_pokes(e, base, {EFF + 24: b"".join(
        rng.randrange(0x8000).to_bytes(2, "big") for _ in range(572 - 12))}))
    print(f"    inrange: registers {rd}, SRAM words {len(md)}, counts {cnt}")
    ck("paramrange inrange: registers and all SRAM at G's end the same, gates on and off, G and R skipped",
       not rd and not md and cnt["core_param_g_skips"] == 1 and cnt["core_param_r_skips"] == 26, f"{rd} {len(md)} {cnt}")
    paramrange_each(e, pp, base, rng)


def paramrange_each(e, pp, base, rng):
    """Each destination alone: the effective words all in range (0..0x7fff), then exactly one of them out of range
    (0x8000..0xffff), the destination of one route, gates on against off: registers and all SRAM at G's end the same,
    and the gate that reads that route ran (G's skip count 0, or R's 25 of 26). So a range check that misses a route
    (G's loop one short, R's check of 3 of its 4) or reads the wrong word (a wrong index) fails here; with random
    words everywhere (t_paramrange's cases) some other word would make the gate run anyway. The routes' indexes are
    poked distinct in both runs, so each case has one route's word alone: G's 48 at the first free indexes from 12, R's (the 12 tracks' 8
    {amount, g} longs from ROUTES, read by R four at a time, offsets 2/6/10/14) at 60 + i. Shown by mutation: the same
    cases with G's loop cut to 47 routes, R's fourth check reading its third route, and G's index scaled by 1 instead
    of 2, poked into the gates' code in the gates-on run, must each be caught. And a route with amount 0 and the
    index 0xffff (G reads eff[g] of every route, also those stock may leave alone): no fault, the pass the same."""
    s = pp.s
    rs = [60 + i for i in range(96)]
    # G's indexes: none that a route R reads before G could also name (R's 26 calls read more than the 96 longs poked
    # here: an index of theirs is clamped by R before G tests it, and G then rightly skips), nor R's poked ones
    held = e.peek(base, ROUTES, 4 * 104) + e.peek(base, PERF_ROUTES, 4 * 48)
    taken = {int.from_bytes(held[4 * i + 2:4 * i + 4], "big") for i in range(len(held) // 4)} | set(rs)
    gs = [g for g in range(12, 572) if g not in taken][:48]
    both = mem_pokes(e, base, {PERF_ROUTES: b"".join(e.peek(base, PERF_ROUTES + 4 * i, 2) + g.to_bytes(2, "big")
                                                     for i, g in enumerate(gs)),
                               ROUTES: b"".join(e.peek(base, ROUTES + 4 * i, 2) + g.to_bytes(2, "big")
                                                for i, g in enumerate(rs))})
    inr = [rng.randrange(0x80) << 8 | rng.randrange(0x80) for _ in range(572 - 12)]   # (both bytes < 0x80: a word
    # read one byte off, as a wrong index would, is in range too, so it cannot make the gate run by chance)

    def eff_join(g=None):
        w = list(inr)
        if g is not None:
            w[g - 12] = rng.randrange(0x8000, 0x10000)
        return mem_pokes(e, base, {EFF + 24: b"".join(v.to_bytes(2, "big") for v in w)})

    def case(name, g, want, on_extra=(), extra_both=()):
        _, rd, md, cnt = pp.block(name, base, both=both + list(extra_both), on_extra=on_extra, join=eff_join(g))
        ran = (cnt["core_param_g_skips"], cnt["core_param_r_skips"])
        return (not rd and not md and ran == want), (rd, len(md), ran)

    _, rd, md, cnt = pp.block("pr-each-none", base, both=both, join=eff_join())
    ck("paramrange each: the routes' indexes poked distinct, every word in range: the pass the same, G and R skipped",
       not rd and not md and cnt["core_param_g_skips"] == 1 and cnt["core_param_r_skips"] == 26, f"{rd} {len(md)} {cnt}")
    bad = []
    for i, g in enumerate(gs):
        ok, got = case(f"pr-each-g{i}", g, (0, 26))
        print(f"    G route {i} (index {g}) alone out of range: {'ok' if ok else 'WRONG'} (registers, SRAM words, "
              f"G and R skips) {got}")
        if not ok:
            bad.append((i, got))
    print(f"    each G route alone out of range: 48 cases, wrong {len(bad)}: {bad[:6]}")
    ck("paramrange each G route (all 48): its destination alone out of range: the pass the same and G ran", not bad, bad[:6])
    bad, picks = [], [t * 8 + j for t in (0, 5, 11) for j in range(4)] + [t * 8 + 4 + j for t in (2, 9) for j in range(4)]
    for li in picks:
        ok, got = case(f"pr-each-r{li}", rs[li], (1, 25))
        print(f"    R route {li} (offset {2 + 4 * (li % 4)}, index {rs[li]}) alone out of range: {'ok' if ok else 'WRONG'} {got}")
        if not ok:
            bad.append((li, got))
    print(f"    each R route alone out of range: {len(picks)} cases (each of the 4 offsets on 5 tracks' velocity or "
          f"aftertouch routes), wrong {len(bad)}: {bad[:6]}")
    ck("paramrange each R route (offsets 2/6/10/14): its destination alone out of range: the pass the same and R ran "
       "for that one call", not bad, bad[:6])
    # the mutants: each must be caught by the case above it would break
    code = lambda a, b: e.peek(base, a, b - a)   # noqa: E731
    gcode, rcode = code(s["core_param_g"], s["core_param_g_skip"]), code(s["core_param_r"], s["core_param_r_skip"])
    cmpa = bytes([0xB1, 0xFC]) + (PERF_ROUTES + 2 + 192).to_bytes(4, "big")
    tstw = bytes([0x4A, 0x71, 0x0A, 0x00])   # tst.w (%a1,%d0.l*2)
    mvz14 = bytes([0x71, 0xE8, 0x00, 0x0E])  # mvz.w (14,%a0),%d0
    found = [gcode.count(cmpa), gcode.count(tstw), rcode.count(mvz14)]
    ck("paramrange mutants: G's loop end, G's indexed test and R's fourth check are found once each", found == [1, 1, 1],
       str(found))
    if found == [1, 1, 1]:
        at = lambda c, x, base_: base_ + c.index(x)   # noqa: E731
        cut = PERF_ROUTES + 2 + 188
        muts = [("G's loop cut to 47 routes", gs[47], (0, 26),
                 mem_pokes(e, base, {at(gcode, cmpa, s["core_param_g"]) + 2: cut.to_bytes(4, "big")})),
                ("G's index scaled by 1", gs[30], (0, 26),
                 mem_pokes(e, base, {at(gcode, tstw, s["core_param_g"]) + 2: bytes([0x08, 0x00])})),
                ("R's fourth check reading its third route", rs[3], (1, 25),
                 mem_pokes(e, base, {at(rcode, mvz14, s["core_param_r"]) + 2: bytes([0x00, 0x0A])}))]
        caught = []
        for name, g, want, pk in muts:
            ok, got = case(f"pr-mut-{len(caught)}", g, want, on_extra=pk)
            print(f"    mutant: {name}: {'caught' if not ok else 'NOT caught'} {got}")
            caught.append(not ok)
        ck("paramrange mutants: each of the three is caught (G's loop short by one, a wrong index, R checking 3 of 4)",
           all(caught), str(caught))
    # a route with amount 0 and the index 0xffff (eff[0xffff] is EFF + 0x1fffe): G's check reads it, no fault
    big = mem_pokes(e, base, {PERF_ROUTES + 4 * 47: (0xFFFF).to_bytes(4, "big")})
    _, rd, md, cnt = pp.block("pr-each-bigg", base, both=both + big, join=eff_join())
    print(f"    route 47 amount 0, index 0xffff: registers {rd}, SRAM words {len(md)}, counts {cnt}")
    ck("paramrange big index: a route with amount 0 and index 0xffff: no fault, the pass the same", not rd and not md,
       f"{rd} {len(md)} {cnt}")


def t_nolfo(e):
    """No mod parameter is an LFO destination: the LFO flag poked into every code, core's table remade: lfo_ok all 0."""
    mp = json.load(open(os.path.join(U.ROOT, "build", f"Analog-Rytm_MKII_OS1.74_{e.tag}.syx.map.json")))
    codes, made, ok = (int(mp[n], 16) if n in mp else None for n in ("core_lock_codes", "core:made", "core:lfo_ok"))
    ck("nolfo: the build has core_lock_codes, lock.c's made and lfo_ok", None not in (codes, made, ok),
       f"{codes} {made} {ok}")
    if None in (codes, made, ok):
        return
    tab = e.peek(e.snap, codes, 8 * 87)
    pk, n = [], 0
    for i in range(0, len(tab), 8):
        field, code = int.from_bytes(tab[i:i + 4], "big"), int.from_bytes(tab[i + 4:i + 8], "big")
        if not field:
            break
        pk += ["--poke", f"{codes + i + 4:x}={code | LFO_FLAG:08x}"]
        n += 1
    ck("nolfo: core_lock_codes has codes to flag (0029's eight FX fields)", n >= 8, str(n))
    end = e.run("nolfo", 400, UI_EVENTS, save=True, extra=pk + ["--poke", f"{made:x}=00000000"])
    ck("nolfo: core remade its table after the poke (made 1)", e.peek(end, made, 4) == b"\0\0\0\1",
       e.peek(end, made, 4).hex())
    got = e.peek(end, ok, 128)
    on = [c for c in range(42, 128) if got[c]]
    ck("nolfo: with the LFO flag on every code, no code is an LFO destination (lfo_ok all 0)", not on, str(on))


TESTS = {"boot": t_boot, "null": t_null, "fxblock": t_fxblock, "fxplay": t_fxplay, "busy": t_busy, "heldtrig": t_heldtrig,
         "nolfo": t_nolfo, "costvoice": t_costvoice, "costlfo": t_costlfo, "costmeter": t_costmeter,
         "costfxdelay": t_costfxdelay, "delaytail": t_delaytail,
         "costsites": t_costsites, "paramexact": t_paramexact, "paramrange": t_paramrange}
# named only, not in "all": two cuts were not made (0027 design.md 19). costmem: the audio interrupt's copies are 88
# bytes and more, so a size test before the jump does not reach them. costlooks: the knob early-outs were exact but
# bought nothing measurable (the hooks' own cost is small since uirec-stock). Their bars stay for those decisions.
# cost: absolute bars on the whole interrupt, which unrelated work moves; the
# per-cut bars (costvoice, costlfo, costmeter) catch each cut coming back and stay in "all".
# busylevel, busyfps: the level bars, absolute like cost's (the second trim); busyfps also needs the engine core.
NAMED = {"cost": t_cost, "costlooks": t_costlooks, "costmem": t_costmem, "busylevel": t_busylevel,
         "busyfps": t_busyfps, "heldbusy": t_heldbusy, "paramcost": t_paramcost}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS and t not in NAMED for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS) + "\nnamed only: " + " ".join(NAMED))
    e = Emu(sys.argv[1])
    for t in names:
        f = TESTS.get(t) or NAMED[t]
        print(f"-- {t}: {f.__doc__.splitlines()[0]}")
        try:
            f(e)
        except NoTiming as x:
            print(f"    {t}: not run: no usable timing emulator ({x})")
    print(f"\n{'ALL PASS' if not U.fails else 'FAILED: ' + ', '.join(U.fails)}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
