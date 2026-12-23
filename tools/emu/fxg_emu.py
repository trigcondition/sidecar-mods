#!/usr/bin/env python3
"""Emulator tests of 0026's FX gate (fxg; mods/0026-remote-ui/design.md "fxg: the FX gate", docs/HELLO-OPS.md "The FX
gate"): with FX OFFLOAD in mode 1 the audio interrupt skips the Rytm's own send FX, the FX pre-block (tree 0x4010e3b4)
and the FX block (fx_generate, tree 0x4010e650), through four static call sites whose jsr operands point at the gate's
wrappers fxg_pre and fxg_stage; opening runs a muted flush; caps3 bit 4; mode 2 is report only.

    .venv/bin/python tools/emu/fxg_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Addresses are the tree's (1.73's), as everywhere
here: tools/ostarget.py port writes 1.74's into the port's copy. The gate's state is the struct `fxg` (offsets in FXG,
pinned by a _Static_assert in rui.c); mode 1 is the host's 5A 01 6D 01, taken only while the transport is stopped.
  caps      the hello's caps3 is 25 (1 | 8 | 16); fxg.ok is 1 in the base (the boot self-check passed).
  sites     the four jsr operands hold fxg_pre (both pre-block sites) and fxg_stage (both FX block sites); the build's
            patches at them are 0026's from_symbol pointer patches (manifest elek.patches: the wrapper's name over stock's
            operand; the lookup proven first on 0030's fxin_ob patch); 0025's sfx_hook detour right after the normal
            stage site is still there; every jmp / jsr in a wrapper goes to the routine its sites called in stock (the
            operand their expect hash covers).
  state     the state answer is 47 bytes: the gate byte 0 / 1 / 2 as the interrupt's state (open, closed after ON,
            flushing after a 2, open again once the flush ends), the first six counters as the FX report's, in place,
            the six appended ones count closes, opens and the settled flush.
  fx        a ringing RS tail (DEL and REV up): mode 1 zeroes both FX outputs within 250 ms and the codec's FX returns
            12..15 carry nothing; the same window with the mode off rings (the control).
  prefreeze  closed, then project A plays 2 s: the FX SRAM, the LFO word, both line areas, the buses and outputs stay
            word for word as they were after the close; the pre-block and the FX block are never entered.
  prepair   closed -> flush -> open -> closed: the pre-block and the FX block run in the same blocks (at each window's end
            the running totals equal, or the pre-block one ahead when the cut falls inside a block; equal at the end), on
            the normal path and with the short path's flag poked; the bite (the stage opened for one block under a closed
            pre-block, a poke) is seen.
  clearonce  after the close both outputs read 0 and stay unwritten while closed (a write watch on their first and last
            words); in the closing block itself the stage wrapper's store is the only one.
  preprobe  (a probe of stock, any build with the gate open) MACSR and ACC0..3 before and after the pre-block and the FX
            block, block by block, stopped and playing: MACSR is 0x20 after the pre-block (the value the closed wrapper sets);
            what the skipped routines would have left in the accumulators is printed (STOCK lines).
  macsr     closed and open, MACSR right after each wrapper returns is 0x20, and the accumulators after the closed pre
            wrapper equal those after stock's pre-block run from the same snapshot.
  dry       mode 1 against off, each window from one snapshot (fxo's null method; playing with no live pad press): channels
            0..11 bit for bit, the FX returns 12..15 all 0 once closed, the gate closed in every status line after a tick.
  null      mode 2 (report only) against off, from one snapshot: all 16 channels in the quiet windows, 0..11 playing, the
            gate open in every status line; mode 2 kept across PLAY and STOP with the gate open throughout.
  retpass   the gate closed on the idle base (the report's mode poked 1), a host signal on Overbridge input 0 and 2
            (USB 0..3; in the emulator input 0 reaches return 15, 1 14, 2 12, 3 13, and only before the USB host streams):
            the codec's FX returns carry it exactly as with the gate open (the return mixers run; the Rytm's FX term is 0).
  fxback    OFF after closed: the FX returns 0 through the flush (at least FXG_FLUSH_MIN blocks by fxg.run, the interrupt's
            own count, and until the delay's read offset held still), the gate open after it, and a new trig sounds
            through the Rytm's FX.
  backtap   the first block of the flush: the reverb's two tap steps at most 1 (the LFO frozen with the taps).
  backtime  DELAY TIME turned and the tempo changed while closed, then OFF: when the gate opens the read offset is where
            an open reference run (the same turns, the gate never closed) settled, and the returns were 0 until then.
  reportlive  mode 1, closed, playing, TIM moved by the FX track's LFO, and by CCs every UI tick: the reports' FX words
            still move.
  flushcap  OFF, then PLAY with TIM moved every UI tick: the flush ends at 2 x FXG_FLUSH_MIN blocks (fxg.run), by the cap
            (counted).
  reclose   ON during a flush: closed again within a tick, the returns 0 throughout.
  staletail  a tail ringing at the close (the reverb at RDEC 116; the delay at 0.5 s, FDB 50; the delay at 3 s), 30 s
            closed (fed by a state ask every 2 s), OFF: from the flush's end to 3 s after it the returns' peak is at most
            what the flush leaves (measured) + 3 dB, a regression bound: the old tail may sound once after the gate opens
            (accepted); both line areas rang at the close, well above the control's (nothing ringing at the close); the
            OFF 1 s after the close is printed (not judged).
  play      closed, PLAY: a 1 refused (2D 10 6D 02; only a close needs the transport stopped), the gate closed through
            3 s of play.
  playoff   while playing: from closed a 0 and a 2 are taken within a tick and the gate opens (OPEN_GATE: 0 while an
            opening is immediate, 2 once it flushes), counted; with mode 0 a 0 is taken and changes nothing, a 1 and a 2
            are refused.
  answerorder  the 6D answers in order, each with the mode and gate when it leaves: (a) a state ask, OFF and an ask two
            ticks apart, stopped and playing: three answers, each within a tick; (b) 4, 0, 4 while a re-hello waits behind
            stock dumps: the hello, then one answer with mode 0, the gate opened once; (c) 0 and 4 in one tick, either order:
            one answer, mode 0; (d) OFF four times a second apart: four answers with mode 0, one opening, the gate open at
            the same block as after one OFF, and a 0 on the open gate starts no flush; (e) a state ask in the self-clear's
            tick: no answer with mode 1 after one with mode 0.
  quiet     mode 2, PLAY, the link back with a host that says nothing: the quiet clears the mode (counters 4 and 11), the
            reports stop, the gate stays open; mode 1: the self-clear comes first (counted once), the flush follows and the
            Rytm's FX sound again.
  drop      a 3 s port drop while closed: the gate stays closed, every audio block runs, the self-clear's count runs on
            through the drop; after a re-hello and a state ask still closed, the count fed again.
  dropclear  the port down with mode 1: closed to 9.9 s after the last FX request, the mode 0 and the flush by 10 s + a
            tick, the Rytm's FX back by 12.1 s (14.1 s at the cap), not before 11.95 s, counted; a flapping port clears at
            10 s too; a state ask every 2 s across short drops keeps it closed 30 s.
  silentclear  the port up, no FX request for 10 s with mode 1: cleared, stopped and playing, with the unasked 2D 01 6D
            (mode 0); a keepalive every 250 ms, another host command and malformed 6D requests every 1 s do not feed it,
            a state ask at 9.9 s does, and so does a 1 refused while playing; a state ask every 2 s keeps it closed 60 s; mode 0 and mode 2 are never cleared.
  projload  LOAD PROJECT > CREATE NEW and KIT > LOAD KIT while closed: the gate stays closed; OFF after them: the returns
            0 through the flush.
  fxin      0030's FX-in on (the FX returns on Overbridge IN 10/11): with the gate closed 10/11 carry nothing.
  sfxhook   (control) 0025's hook right after the normal stage site runs once every audio block, open and in mode 1.
  x5gate    (design.md x5) the gated slot in fxg_stage's closed path with its stand-in `x5`: off in the build
            (spin 0, ran 0); spin poked: it runs once every closed block (stopped and playing), never with mode 0 or 2
            (the gate open); through an unplug in every closed block until the self-clear's flush, in no flushing or open
            block.
  stores    static: every store in the gate's code (fxg_*) goes to `fxg`, the two FX outputs, `x5.ran` (the gated slot) or the
            stack, and the parser resolves every one (an UNKNOWN fails); no EMAC instruction but one MACSR store of 0x20 in
            each wrapper that has a closed path (its bne leads elsewhere than a jmp to stock's routine), none elsewhere; a
            hello with caps3 bit 4 needs a closed path in both; calls only to the pre-block, the FX block or the gate's
            helpers. The parser proven first on 0030's fxin_ob.
  reportmode  (fxo's report-only mode, the A/B for a host) mode 2 is taken, answered with mode 2 and gate 0, reports flow.
  cost      (named only; the timing emulator with its function probe; FXG_BASE=TAG2, the build before the gate;
            FXG_OFF=TAG3, the same sources with fxgate=0) the audio interrupt, instructions a call and us a block: mode 0
            and mode 2 equal FXG_BASE's plus K (the two fast paths' instructions, read from the build, at most 9) within
            ISR_TOL, at most +1.0 us a block against FXG_OFF (the same layout), and mode 0 at most +0.1 us against it in the
            model with no line fills; FXG_OFF against FXG_BASE (the layout's drift) printed only; closed at least 120 us a
            block under FXG_BASE on projects A and B, stopped and playing (and A playing with a delay word changing every
            tick), the two routines never entered; a flush block at most 5 us over the same build open, from the same
            point with the same window, in all five windows (A and B, stopped and playing, A turning); the wrappers' own
            time printed. Every switch is in a pre-run, never inside a measured window, and every build and mode gets the
            same pre-runs.
  sitebase  (named only; FXG_BASE=TAG2) the byte patches are FXG_BASE's, the loader's pointer patches FXG_BASE's plus the
            four sites, the detours FXG_BASE's.
  budget    (named only; the timing emulator) project B playing: the room the closed gate frees (open twin's mean
            - closed mean), the stand-in sized to fill it (its mean within 2 % of the open twin's); an unplug from that
            state through the 10 s closed, the self-clear, the flush and the open gate: the worst audio block at most the
            open twin's (the same unplug, stock FX all through) + FL_BAR and under one block (666.7 us); the stand-in only in
            closed blocks; control: twice the room is over the bar.
  flagoff   (named only; FXG_OFF=TAG3, the build with 0026's fxgate=0) caps3 9, stock's operands, no ok, mode 2
            refused as malformed, mode 1 report only (the FX ring on) and never cleared by itself (12 s silent); with the timing emulator and FXG_BASE, its audio
            interrupt equal FXG_BASE's (+-ISR_TOL).
  prepairphase  (named only) prepair's paths with the close window 0, 1 and 2 M longer (every cut on by about half and
            a tenth of a block): each passes; the running totals' check passes a cut inside a block and fails a lost FX
            block and an FX block ahead of its pre-block.
"""
import json
import os
import re
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U         # noqa: E402
import skips_emu as S      # noqa: E402
import sw_emu as W         # noqa: E402
import fxo_emu as F        # noqa: E402
from us_emu import Emu, elek_sym, ck   # noqa: E402

TICK = F.TICK
FR_M = S.FRAMES_M          # codec frames a M of run (240), frame 0 at the run's start once S.wav_run cut the carried part
WAV_CH = 16
BLOCK_M = 0.1333           # M an audio block (1500 a second)
FXG_FLUSH_MIN = 3000       # audio blocks: the shortest flush of an opening (2.0 s); the cap is twice it
SETTLE = 16                # blocks the delay's read offset must hold still before a flush may end
# the gate's struct (rui.c `fxg`, its offsets pinned by a _Static_assert): bytes want (UI), state (0 open, 1 closed,
# 2 flushing), done, cleared, ok (the boot self-check), then 32-bit flush, run, e1c4, still and the six counters
FXG = dict(want=0, state=1, done=2, cleared=3, ok=4, flush=8, run=12, e1c4=16, still=20, closes=24, opens=28, settled=32,
           capped=36, qplay=40, mismatch=44)
STATE_N = 47               # the state answer with the gate's counters (29 without)
CAPS3 = 1 | 8 | 16

PRE_BLOCK = 0x4010e3b4     # the FX pre-block (the reverb's LFO and taps, the delay's time smoother, the fetch)
FX_GEN = 0x4010e650        # fx_generate: the send buses, the delay and the reverb, their outputs
# the four call sites: (what, the jsr's operand, stock's target, the wrapper that replaces it)
SITES = (("the normal path's pre-block call", 0x40120c8a, PRE_BLOCK, "fxg_pre"),
         ("the short path's pre-block call", 0x4011fda0, PRE_BLOCK, "fxg_pre"),
         ("the normal path's FX block call", 0x4012139c, FX_GEN, "fxg_stage"),
         ("the short path's FX block call", 0x4011fdec, FX_GEN, "fxg_stage"))
R1_JSR, R1_RET = 0x40120c88, 0x40120c8e      # the normal path's pre-block jsr and the instruction after it
R3_JSR, R3_RET = 0x4012139a, 0x401213a0      # the normal path's FX block jsr; after it 0025's sfx_hook detour
SHORT_JSRS = (0x4011fd9e, 0x4011fdea)        # the short path's two jsr (taken when SHORT_FLAG is not 0)
SHORT_FLAG = 0x8000e578
REV_ENTRY = 0x4010d3c8     # the reverb's entry (tap A's step is current there)
AFTER_REV = 0x4010e7b6     # fx_generate after the reverb (tap B's step)
TAP_STEP = 0x8000cc1c
E1C4 = 0x8000e1c4          # the delay's read offset (the pre-block's time smoother writes it)
TIM_WORD = 0x8000fbaa      # the FX track's TIME word as the stage reads it
DOUT, ROUT, OUT_N = 0x80007c44, 0x80007b44, 0x100   # fx_delay_out, fx_reverb_out: 64 longs each
FREEZE = (("FX SRAM", 0x8000ca00, 0x8000e1d0 - 0x8000ca00), ("the reverb LFO's word", 0x42fb4ac4, 4),
          ("the reverb's lines", 0x4b000000, 0x98000), ("the delay's line", 0x4b400000, 0x400000),
          ("the send buses and the outputs", 0x80007a44, 0x300))
SFX_HOOK = R3_RET          # 0025's detour site (its jmp to sfx_hook)
BUNDLE = (0x47b40000, 0x47c00000)   # the bundle's DDR area: 0026's code
OUT_LO, OUT_HI = ROUT, DOUT + OUT_N
EMAC = re.compile(r"^(mac|msac|movclr)|%(macsr|acc|mask)")
FXIN_RX = 0x80007468       # rx_buffer's frame 0, word 10: where 0030's fxin_ob stores (the stores scanner's control)

# a ringing FX tail on the base: RS's DEL and REV turned up on the AMP page, then a trig
RING_KEY = [(10, "press", "RS"), (50, "press", "AMP"), (90, "turn", ("4:+8", 8, 6)), (170, "turn", ("5:+8", 8, 6)),
            (260, "press", "RS")]
RING_T = 450               # M: the tail rings (both outputs not 0; the first echo is about 70 M after the trig)
ON_AT = 5                  # M into a run: a host message


HAS_GATE = True            # gate_syms' finding for the build under test


def mode_msg(m):
    return F.op(m)


def gate_syms(e, quiet=False):
    """{fxg, fxg_pre, fxg_stage} from the build's manifest; a missing one fails (the build has no gate)"""
    s = {n: elek_sym(e, "rytm-0026-remote-ui:" + n) for n in ("fxg", "fxg_pre", "fxg_stage")}
    global HAS_GATE
    HAS_GATE = all(s.values())
    if not quiet:
        ck("the build has the gate (fxg, fxg_pre, fxg_stage)", all(s.values()), ", ".join(n for n, a in s.items() if not a))
    return s if all(s.values()) else None


def gpeek(e, snap, field):
    """an fxg field in a snapshot (bytes for the first five, else 32-bit); None without the gate"""
    a = elek_sym(e, "rytm-0026-remote-ui:fxg")
    if a is None:
        return None
    o = FXG[field]
    return e.peek(snap, a + o, 1)[0] if o < 8 else U.Emu.u32(e, snap, a + o)


def gpoke(e, snap, **fields):
    """--poke args setting fxg bytes (want, state, ...) in their word, the rest as the snapshot holds it"""
    a = elek_sym(e, "rytm-0026-remote-ui:fxg")
    if a is None:
        return []
    w = bytearray(e.peek(snap, a, 8))
    for k, v in fields.items():
        w[FXG[k]] = v
    return ["--poke", f"{a:x}={bytes(w[:4]).hex()}", "--poke", f"{a + 4:x}={bytes(w[4:]).hex()}"]


def state_word(e):
    """the address of fxg's first word (want, state, done, cleared) for a status-line peek; without the gate the block
    counter's (state_rows then reads None)"""
    a = elek_sym(e, "rytm-0026-remote-ui:fxg")
    return a if a is not None else S.BLOCKS


def st_of(word):
    return word >> 16 & 0xff     # the state byte of fxg's first word


def frames(data, ch, f0=0, f1=None):
    """channel ch's 16-bit words of a 16-channel wav's data, frames f0..f1"""
    n = len(data) // (2 * WAV_CH)
    f1 = n if f1 is None else min(f1, n)
    return [data[2 * (WAV_CH * i + ch):2 * (WAV_CH * i + ch) + 2] for i in range(max(f0, 0), f1)]


def nonzero(data, chans, f0=0, f1=None):
    """{channel: words not 0} over frames f0..f1"""
    return {c: sum(1 for x in frames(data, c, f0, f1) if x != b"\0\0") for c in chans}


def outs_zero(e, snap):
    return not any(e.peek(snap, DOUT, OUT_N)) and not any(e.peek(snap, ROUT, OUT_N))


def ring(e, name, card=None):
    """the base with an RS tail ringing on the delay and the reverb -> (snapshot, clock)"""
    s = e.run(f"{name}-ring", RING_T, RING_KEY, save=True, card=card)
    ck(f"{name}: the tail rings (both FX outputs not 0)", any(e.peek(s, DOUT, OUT_N)) and any(e.peek(s, ROUT, OUT_N)))
    return s, e.clock + RING_T


def close(e, name, snap, clock, card=None, length=100, extra=()):
    """ON (mode 1) from a stopped snapshot, `length` M -> (snapshot, clock); checks the gate closed. From the base itself
    the host speaks from its port-up hello on (F.CST_ON_AT), from a later snapshot at once (ON_AT)."""
    at = F.CST_ON_AT if snap == e.snap else ON_AT
    length = max(length, at + 50)
    s = e.run(f"{name}-close", length, [(at, "usb", F.ON)], save=True, snap=snap, start=clock, card=card, extra=extra)
    st = gpeek(e, s, "state")
    ck(f"{name}: ON while stopped closes the gate (fxg.state 1, the mode 1)", st == 1 and F.fx_peek(e, s, "mode") == 1,
       (st, F.fx_peek(e, s, "mode")))
    return s, clock + length


def state_rows(rows, i=0):
    """[(M, the gate's state byte)] from status rows whose peek i is state_word's (None: the build has no gate)"""
    return [(c, st_of(v[i]) if HAS_GATE else None) for c, v in rows]


def span(rows, i, st):
    """(first M, last M) the state byte read st, or None"""
    c = [m for m, s in state_rows(rows, i) if s == st]
    return (c[0], c[-1]) if c else None


def blocks_between(rows, ib, a, b):
    """the OS's audio blocks between the status rows at M a and b (peek ib is S.BLOCKS)"""
    va = next((v[ib] for c, v in rows if c >= a), None)
    vb = next((v[ib] for c, v in rows if c >= b), None)
    return None if va is None or vb is None else vb - va


def cpu(snap):
    """macsr, mask, acc0..3, accext0..3 of a snapshot (rytm-emu's snapshot.rs CpuState after d, a, pc: sr u16,
    other_sp, vbr, cacr, ctl (a map: u64 count of (u16, u32)), macsr, mask, acc[4], accext[4] u16; bincode, little-endian)"""
    with open(snap, "rb") as f:
        b = f.read(4096)
    o = 12 + 8 + int.from_bytes(b[12:20], "little") + 17 * 4 + 2 + 12
    n = int.from_bytes(b[o:o + 8], "little")
    o += 8 + 6 * n
    w = [int.from_bytes(b[o + 4 * i:o + 4 * i + 4], "little") for i in range(6)]
    ext = [int.from_bytes(b[o + 24 + 2 * i:o + 26 + 2 * i], "little") for i in range(4)]
    return dict(macsr=w[0], mask=w[1], acc=tuple(w[2:6]), accext=tuple(ext))


def brk(e, name, snap, start, at, extra=(), length=3000, env=None, ev=()):
    """run from snap to the PC `at` -> its snapshot (None if it did not stop there)"""
    s = e.run(name, length, ev, save=True, snap=snap, start=start, extra=list(extra) + ["--break", f"{at:x}"], env=env)
    ok = "BREAK at 0x%08x" % at in e.log
    if ok:
        m = re.search(r"^macsr: ([0-9a-f]{8})", e.log, re.M)
        c = cpu(s)
        ck(f"{name}: the snapshot's MACSR read back as dtboot printed it", m and int(m.group(1), 16) == c["macsr"],
           (m and m.group(1), hex(c["macsr"])))
    return s if ok else None


# ---------------------------------------------------------------------------------------------------- the build


def t_caps(e):
    """the hello's caps3 is 25 (bit 4: the gate); fxg.ok 1"""
    e.run("fxg-caps", 500, [(300, "usb", F.REHELLO)])
    hs = [m for m in e.sent if len(m) > 4 and m[4] == 0x35]
    ck("caps: hellos came, 13 bytes, layout 2", len(hs) >= 2 and all(len(m) == 13 and m[10] == 2 for m in hs), [m.hex() for m in hs])
    ck(f"caps: caps3 is {CAPS3} (the slot read's bit 0, the FX report's bit 3, the gate's bit 4; bit 5, LFO 2's, is lfo2_emu's)",
       hs and all(m[11] & ~32 == CAPS3 for m in hs), [m[11] for m in hs if len(m) > 11])
    ok = gpeek(e, e.snap, "ok")
    ck("caps: fxg.ok is 1 in the base (the boot self-check found the four sites)", ok == 1, ok)


FXIN_SITE = 0x4012144e     # 0030's from_symbol patch: the normal path's ob_in_write jsr operand -> fxin_ob (the control)


def elek_patches(man, at):
    """the from_symbol patches at `at`: an area mod's [[patch]] with from_symbol goes to the loader as a pointer site and
    lands in manifest["elek"]["patches"] as {mod, addr, symbol, expect, target} (tools/build.py), not in the top-level
    "patches" (stock-site byte patches, {mod, addr, expect, replace})"""
    return [x for x in (man.get("elek") or {}).get("patches", []) if x["addr"] == at]


def ptr_patch_ok(e, man, at, mod, sym, stock):
    """one elek pointer patch at `at`: mod's, naming sym, over stock's operand, pointing at sym, and the image holds it"""
    p = elek_patches(man, at)
    t = elek_sym(e, f"rytm-{mod}:{sym}")
    return (len(p) == 1 and p[0]["mod"] == mod and p[0]["symbol"] == sym and (stock is None or p[0]["expect"] == f"{stock:08x}")
            and t is not None and p[0]["target"] == t and U.Emu.u32(e, e.snap, at) == t), p


def t_sites(e):
    """the four jsr operands hold the wrappers; 0026's patches there; 0025's detour after the normal stage site"""
    s = gate_syms(e)
    man = json.load(open(os.path.join(e.out, "manifest.json")))
    if elek_sym(e, "rytm-0030-fx-in:fxin_ob") is not None:
        ok, p = ptr_patch_ok(e, man, FXIN_SITE, "0030-fx-in", "fxin_ob", None)
        ck(f"sites: the lookup's control: 0030's from_symbol patch at {FXIN_SITE:#x} found in the loader's pointer sites "
           "(mod, symbol, target = fxin_ob, the image's operand)", ok and re.fullmatch(r"[0-9a-f]{8}", p[0]["expect"]), p)
    for what, at, stock, wrap in SITES:
        got = U.Emu.u32(e, e.snap, at)
        jsr = e.peek(e.snap, at - 2, 2)
        ck(f"sites: {what} ({at:#x}) is a jsr abs.l", jsr == b"\x4e\xb9", jsr.hex())
        ck(f"sites: {what} calls {wrap}, not stock's {stock:#x}", s is not None and got == s[wrap] and got != stock,
           f"{got:#x}")
        ok, p = ptr_patch_ok(e, man, at, "0026-remote-ui", wrap, stock)
        ck(f"sites: {what}: one pointer patch, 0026's, {wrap} over stock's operand {stock:#x}", ok, p)
        ck(f"sites: {what}: no byte patch there", not [x for x in man["patches"] if x["addr"] == at],
           [x for x in man["patches"] if x["addr"] == at])
    d = [x for x in man["detours"] if x["addr"] == SFX_HOOK]
    ck(f"sites: 0025's sfx_hook detour at {SFX_HOOK:#x}, right after the normal stage site, is still there",
       len(d) == 1 and d[0]["mod"] == "0025-sendfx-report", d)
    ck("sites: fxg.ok is 1 in the base", gpeek(e, e.snap, "ok") == 1, gpeek(e, e.snap, "ok"))
    if s is None:
        return
    # the self-check proves the operands call the wrappers; this proves the wrappers call stock's routines: every jmp / jsr in a
    # wrapper goes to the operand its sites held in stock (the one the sites' expect hash covers), so a wrong ported address
    # in the wrappers cannot pass
    every = sorted({a for a in man["elek"]["symbols"].values() if isinstance(a, int)})
    for wrap, stock in (("fxg_pre", PRE_BLOCK), ("fxg_stage", FX_GEN)):
        a = s[wrap]
        stop = min([x for x in every if x > a] + [a + 0x400])
        _, _, cl = stores_in(e, a, stop, f"fxg-sites-{wrap}")
        exp = {int(p["expect"], 16) for _, at, _, w in SITES if w == wrap for p in elek_patches(man, at)}
        tg = [x for _, _, x in cl]
        print(f"    {wrap} {a:#x}..{stop:#x}: jmp / jsr targets {[hex(x) if x is not None else x for x in tg]}; the sites' stock "
              f"operands {sorted(hex(x) for x in exp)}")
        ck(f"sites: every jmp / jsr in {wrap} goes to stock's routine, the operand its two sites held in stock ({stock:#x})",
           tg and all(x == stock for x in tg) and exp == {stock}, ([hex(x) if x is not None else x for x in tg], sorted(hex(x) for x in exp)))


def t_sitebase(e):
    """the build's patches are FXG_BASE's plus the four sites; the detours are FXG_BASE's"""
    base = os.environ.get("FXG_BASE")
    ck("sitebase: FXG_BASE names the build before the gate (its manifest_<tag>.json in build/)", bool(base), "set FXG_BASE=TAG")
    if not base:
        return
    p = os.path.join(U.ROOT, "build", f"manifest_{base}.json")
    ck("sitebase: the reference build's manifest is there", os.path.exists(p), p)
    if not os.path.exists(p):
        return
    ref, mine = json.load(open(p)), json.load(open(os.path.join(e.out, "manifest.json")))
    key = lambda l, drop=(): sorted(json.dumps({k: v for k, v in x.items() if k not in drop}, sort_keys=True) for x in l)   # noqa: E731
    sites = {a for _, a, _, _ in SITES}
    ck("sitebase: the stock-site byte patches are the base's", key(mine["patches"]) == key(ref["patches"]),
       (len(mine["patches"]), len(ref["patches"])))
    ep = lambda m: m.get("elek", {}).get("patches", [])   # noqa: E731
    ck("sitebase: the loader's pointer patches are the base's (targets aside: they move with the code before them) plus "
       "the four sites", key([x for x in ep(mine) if x["addr"] not in sites], ("target",)) == key(ep(ref), ("target",)) and
       len(ep(mine)) == len(ep(ref)) + 4, (len(ep(mine)), len(ep(ref))))
    ck("sitebase: the detours are the base's (an elek detour's target moves with the code before it)",
       key(mine["detours"], ("target",)) == key(ref["detours"], ("target",)), (len(mine["detours"]), len(ref["detours"])))


NUM = r"-?(?:0x[0-9a-f]+|\d+)"   # objdump's numbers: hex, or signed decimal for immediates (#-2147420252)
AREG = r"%(a[0-6]|fp)"           # fp is a6


def num(s):
    return int(s, 0) & 0xffffffff


def stores_in(e, start, stop, name):
    """(stores, emac, calls) of the code start..stop as the snapshot holds it, in a straight read of objdump's text:
    stores [(pc, text, target)] (a movem twice: its first and its last long), target None when the parser cannot resolve it ("unknown": an address register loaded from
    memory or moved, an indexed mode), never a guess; emac [(pc, text)]; calls [(pc, text, target or None)]. An address
    register is known after `lea ABS`, `lea %pc@(ABS)` or `move(a).l #IMM` into it and unknown after any other write to
    it, a store through it with post-increment or pre-decrement included. The stack: %sp@ / %a7@, and %fp@ once the code
    did `link %fp` (else fp is a6, an ordinary register)."""
    code = e.peek(e.snap, start, stop - start)
    path = os.path.join(e.tmp, f"{name}.bin")
    open(path, "wb").write(code)
    r = subprocess.run(["m68k-elf-objdump", "-D", "-b", "binary", "-m", "m68k:cfv4e", f"--adjust-vma={start:#x}", path],
                       capture_output=True, text=True)
    lines = [(int(m.group(1), 16), m.group(2).strip()) for m in re.finditer(r"^\s*([0-9a-f]+):\t(?:[0-9a-f]{4} ?)+\s*\t(.*)$",
                                                                            r.stdout, re.M)]
    areg, stores, emac, calls, frame = {}, [], [], [], False
    for pc, txt in lines:
        mn, _, ops = txt.partition(" ")
        ops = ops.strip()
        dst = ops.rsplit(",", 1)[-1] if ops else ""
        if mn == "link" and ops.startswith("%fp,"):
            frame = True
        m = (re.match(rf"lea (?:%pc@\()?(0x[0-9a-f]+)\)?,{AREG}$", txt) or
             re.match(rf"(?:moveal|movel) #({NUM}),{AREG}$", txt))
        if m:
            areg[m.group(2)] = num(m.group(1))
        elif re.search(rf",{AREG}$", ops) and not mn.startswith(("cmp", "tst")):
            areg.pop(re.search(rf",{AREG}$", ops).group(1), None)   # an address register loaded or moved otherwise: unknown
        if EMAC.search(txt):
            emac.append((pc, txt))
        if mn.startswith(("jsr", "jmp", "bsr")):
            m = re.match(r"^(?:%pc@\()?(0x[0-9a-f]+)\)?$", ops)
            calls.append((pc, txt, int(m.group(1), 16) if m else None))
        reads = mn.startswith(("tst", "cmp", "btst", "lea", "pea", "jmp", "jsr", "b", "db", "link", "unlk", "rts", "nop"))
        if reads and not mn.startswith(("bset", "bclr", "bchg")):
            continue
        if "@" not in dst and not re.match(r"^0x[0-9a-f]+$", dst):
            continue
        if re.search(r"%(sp|a7)@", dst) or (frame and dst.startswith("%fp@")):
            continue                                       # the stack
        tgt = None
        if re.match(r"^0x[0-9a-f]+$", dst):
            tgt = int(dst, 16)
        else:
            m = re.match(rf"{AREG}@(?:\(({NUM})\))?([+-]?)$", dst)
            if m and m.group(1) in areg:
                tgt = (areg[m.group(1)] + (int(m.group(2), 0) if m.group(2) else 0)) & 0xffffffff
            if m and m.group(3):
                areg.pop(m.group(1), None)                 # (aN)+ / -(aN) moved it
        stores.append((pc, txt, tgt))
        if mn.startswith("movem") and tgt is not None:     # a register list: its last long as a store of its own
            stores.append((pc, txt + " (its last long)", tgt + 4 * (movem_n(ops.rsplit(",", 1)[0]) - 1)))
    return stores, emac, calls


def movem_n(regs):
    """the registers in objdump's movem list (%d0-%d7/%a0, %d1-%d7)"""
    i = lambda r: int(r[-1]) + (8 if r[1] == "a" else 0) if r not in ("%fp", "%sp") else (14 if r == "%fp" else 15)   # noqa: E731
    return sum(i(b) - i(a) + 1 for a, _, b in (x.partition("-") if "-" in x else (x, "", x) for x in regs.split("/")))


def disasm(e, start, n, name):
    """[(pc, mnemonic, operands)] of n bytes of code at start as the base snapshot holds it (objdump, ColdFire V4e)"""
    path = os.path.join(e.tmp, f"{name}.bin")
    open(path, "wb").write(e.peek(e.snap, start, n))
    r = subprocess.run(["m68k-elf-objdump", "-D", "-b", "binary", "-m", "m68k:cfv4e", f"--adjust-vma={start:#x}", path],
                       capture_output=True, text=True)
    out = []
    for m in re.finditer(r"^\s*([0-9a-f]+):\t(?:[0-9a-f]{4} ?)+\s*\t(.*)$", r.stdout, re.M):
        mn, _, ops = m.group(2).strip().partition(" ")
        out.append((int(m.group(1), 16), mn, ops.strip()))
    return out


def has_closed_path(e, at):
    """a wrapper has a closed path when its first bne leads somewhere other than a jmp to the routine its fast path's jmp
    (the instruction after the bne) goes to"""
    ins = disasm(e, at, 0x40, f"fxg-shape-{at:x}")
    i = next((k for k, (_, mn, _) in enumerate(ins) if mn.startswith("bne")), None)
    if i is None or i + 1 >= len(ins) or not ins[i + 1][1].startswith("jmp"):
        return True                    # not the fast path's shape: count it as code that does something else
    to = int(ins[i][2], 16)
    tail = next((x for x in ins if x[0] == to), None)
    return not (tail and tail[1].startswith("jmp") and tail[2] == ins[i + 1][2])


def stores_control(e):
    """the scanner on a wrapper of the gate's shape that is in the build today: 0030's fxin_ob (top-level asm in the audio
    interrupt: an absolute store, stores through a lea'd register with post-increment, EMAC, a tail jmp) -> True when its
    reading is exactly what that code holds"""
    a = elek_sym(e, "rytm-0030-fx-in:fxin_ob")
    if a is None:
        print("    stores: no 0030 in the build, the scanner's control on fxin_ob not run")
        return None
    syms = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]
    stop = min(x for x in syms.values() if isinstance(x, int) and x > a)
    st, em, cl = stores_in(e, a, stop, "fxg-stores-control")
    got = [x for _, _, x in st]
    want = [elek_sym(e, "rytm-0030-fx-in:fxin_txsx_gap"), FXIN_RX, None]
    print(f"    control fxin_ob {a:#x}..{stop:#x}: stores {[hex(x) if x else x for x in got]}, {len(em)} EMAC, calls "
          f"{[hex(x) if x else x for _, _, x in cl]}")
    ck("stores: the scanner's control: 0030's fxin_ob read as it is (its gap flag and rx_buffer word 10 resolved, the store "
       "after the post-increment unknown, 13 EMAC lines with 3 MACSR moves, one tail jmp to ob_in_write)", got == want and
       len(em) == 13 and sum("%macsr" in t for _, t in em) == 3 and [x for _, _, x in cl] == [elek_sym(e, "rytm-0030-fx-in:ob_in_write")],
       (got, len(em), cl))
    return got == want


def t_stores(e):
    """every store of the gate's code goes to fxg, the two FX outputs or the stack; one MACSR store; known callees"""
    stores_control(e)
    s = gate_syms(e)
    if not s:
        return
    syms = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]
    # all of the gate's code is named fxg_* (0026 design.md "fxg"): what is scanned
    mine = sorted((a, n.split(":", 1)[1]) for n, a in syms.items() if n.startswith("rytm-0026-remote-ui:fxg_"))
    every = sorted({a for a in syms.values() if isinstance(a, int)})
    fxg = s["fxg"]
    # the gated slot's one store, the stand-in's block count `x5.ran` (0026 design.md "x5: the gated slot"): that word
    # only (`x5.spin` is the emulator's poke, never stored by the gate); the audio interrupt is its one writer, one
    # addq.l a closed block
    x5 = x5_at(e, quiet=True)
    allowed = lambda t: fxg <= t < fxg + 48 or OUT_LO <= t < OUT_HI or (x5 is not None and t == x5 + X5["ran"])   # noqa: E731
    bad, unknown, emacs, callees = [], [], [], []
    for a, n in mine:
        stop = min([x for x in every if x > a] + [a + 0x400])
        st, em, cl = stores_in(e, a, stop, f"fxg-stores-{n}")
        print(f"    {n} {a:#x}..{stop:#x}: {len(st)} stores, EMAC {em}, calls {[t for _, t, _ in cl]}")
        bad += [(n, hex(pc), t) for pc, t, x in st if x is not None and not allowed(x)]
        unknown += [(n, hex(pc), t) for pc, t, x in st if x is None]
        emacs += [(n, hex(pc), t) for pc, t in em]
        callees += [(n, hex(pc), t, x) for pc, t, x in cl if x not in (PRE_BLOCK, FX_GEN) and x not in [y for y, _ in mine]]
    for u in unknown:
        print(f"    UNKNOWN (for a reader: the parser could not resolve the target) {u}")
    ck("stores: every store the parser resolves goes to fxg, fx_delay_out / fx_reverb_out, x5.ran or the stack (unresolved ones are "
       "listed UNKNOWN above)", not bad, bad[:6])
    # the gate's code stores only through absolute addresses or a lea'd register, so an unresolved store is either a pointer
    # loaded from memory (not allowed in the gate) or a parser gap: either way a failure, never a pass (fix the parser for a
    # false one, not the product)
    ck("stores: the parser resolves every store of the gate's code (no UNKNOWN)", not unknown, unknown[:6])
    # the MACSR stores follow the code's shape, not a slice: one in each wrapper that has a closed path, none elsewhere
    closed = {n for n in ("fxg_pre", "fxg_stage") if has_closed_path(e, s[n])}
    gate = F.has_gate(e)
    print(f"    wrappers with a closed path {sorted(closed)}; the hello's caps3 bit 4 {gate}")
    ck("stores: a build that advertises the gate (caps3 bit 4) has a closed path in both wrappers", not gate or
       closed == {"fxg_pre", "fxg_stage"}, (gate, sorted(closed)))
    ck("stores: no EMAC instruction but one `move.l #32,%macsr` in each wrapper that has a closed path (stock leaves 0x20 after "
       "the pre-block and after the FX block; none in a wrapper without one, none in fxg_check or any other fxg_ code)",
       sorted(n for n, _, _ in emacs) == sorted(closed) and all(re.search(r"#32,%macsr$", t) for _, _, t in emacs), emacs)
    ck("stores: the gate calls or jumps only to the pre-block, the FX block or its own fxg_ helpers", not callees, callees[:6])


# ---------------------------------------------------------------------------------------------------- the switch


def t_state(e):
    """the 47-byte state answer: the gate byte as the interrupt's state, the old counters in place, the new ones"""
    gate_syms(e)
    sw = state_word(e)
    ev = [(150, "usb", F.STATE), (200, "usb", F.ON), (200 + 4 * TICK, "usb", F.STATE), (300, "usb", mode_msg(2)),
          (300 + 4 * TICK, "usb", F.STATE), (1000, "usb", F.STATE), (1050, "usb", F.OFF), (1100, "usb", F.STATE)]
    s, rows, st = F.run(e, "fxg-state", 1200, ev, peek=[sw])
    a = F.answers6d(st)
    print(f"    answers {[(c, x['n'], x['mode'], x['gate'], x['c']) for c, x in a]}; refusals {F.refusals6d(st)}")
    ck("state: every answer is 47 bytes (12 counters)", a and all(x["n"] == STATE_N and len(x["c"]) == 12 for c, x in a),
       [x["n"] for c, x in a])
    want = [(0, 0), (1, None), (1, 1), (2, None), (2, 2), (2, 0), (0, None), (0, 0)]   # (mode, gate) of each; None: either
    got = [(x["mode"], x["gate"]) for c, x in a]
    ck("state: 8 answers: STATE off (0, open), ON, STATE closed (1, 1), 2, STATE flushing (2, 2), STATE after the flush "
       "(2, open), OFF, STATE (0, open)", len(got) == 8 and all(w[0] == g[0] and w[1] in (None, g[1]) for w, g in zip(want, got)) and
       got[1][1] in (0, 1) and got[3][1] in (1, 2), got)
    if len(a) == 8:
        c = [x["c"] for _, x in a]
        ck("state: closes 1 from the close on, opens 1 from the 2 on, the flush ended by settling (1), not by the cap; "
           "no quiet clear while playing, no latch mismatch", c[2][6:] == [1, 0, 0, 0, 0, 0] and c[5][6:] == [1, 1, 1, 0, 0, 0] and
           c[7][6:] == [1, 1, 1, 0, 0, 0], [x[6:] for x in c])
    last = a[-1][1] if a else None
    fx = [F.fx_peek(e, s, k) for k in ("ons", "offs", "refused", "qclears", "sent", "deferred")]
    ck("state: the first six counters are the FX report's, in place (ons, offs, refused, quiet clears, sent, deferred: the "
       "struct's, the last answer asked with nothing after it)", last is not None and last["c"][:6] == fx[:4] + [last["c"][4], fx[5]]
       and fx[1] == 1 and fx[2] == 0, (last and last["c"][:6], fx))
    g = gpeek(e, s, "state")
    ck("state: the last answer's gate is the interrupt's state at the end", last is not None and g == last["gate"], (g, last and last["gate"]))
    seen = [x for _, x in state_rows(rows)]
    ck("state: the interrupt's state went 0 -> 1 -> 2 -> 0 (status lines)", HAS_GATE and
       [k for i, k in enumerate(seen) if i == 0 or k != seen[i - 1]] == [0, 1, 2, 0], seen[:1])


def t_reportmode(e):
    """mode 2 is taken: answered mode 2, gate 0; reports flow"""
    s, rows, st = F.run(e, "fxg-rmode", 600, [(150, "usb", mode_msg(2)), (150 + 4 * TICK, "usb", F.STATE)])
    a, rp = F.answers6d(st), F.reports(st)
    print(f"    answers {[(x['mode'], x['gate']) for c, x in a]}, refusals {F.refusals6d(st)}, {len(rp)} reports")
    ck("reportmode: 2 accepted (no refusal), answered mode 2 with the gate open, twice", not F.refusals6d(st) and len(a) == 2 and
       all(x["mode"] == 2 and x["gate"] == 0 for c, x in a), [(x["mode"], x["gate"]) for c, x in a])
    ck("reportmode: reports flow in mode 2", len(rp) >= 2, len(rp))
    ck("reportmode: the gate stays open (fxg.state 0)", gpeek(e, s, "state") == 0, gpeek(e, s, "state"))


def t_fx(e):
    """mode 1 stops the Rytm's own FX: both outputs 0 within 250 ms, the returns 12..15 carry nothing"""
    gate_syms(e)
    card = os.path.join(e.tmp, "fxg-fx.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    snap, clock = ring(e, "fxg-fx", card)
    res = {}
    for mode in ("off", "on"):
        wav = os.path.join(e.tmp, f"fxg-fx-{mode}.wav")
        ev = [(ON_AT, "usb", F.ON)] if mode == "on" else []
        mid = e.run(f"fxg-fx-{mode}-250", 50 + ON_AT, ev, save=True, snap=snap, start=clock, card=card)
        z = outs_zero(e, mid)
        # (a status line every 1 M drains the capture ring: with only the run's own at its end the wav held its last 0.5 s)
        end = e.run(f"fxg-fx-{mode}-w", 300, [], save=True, snap=mid, start=clock + 50 + ON_AT, card=card,
                    extra=["--every", "1M", "--wav", wav])
        res[mode] = (z, outs_zero(e, end), nonzero(S.wav_run(wav, 300), (12, 13, 14, 15)))
        print(f"    {mode}: outputs 0 at 250 ms {z}, at the end {res[mode][1]}; returns' nonzero words {res[mode][2]}")
    ck("fx: the control (mode off) rings: outputs not 0, the returns 12..15 carry the tail", not res["off"][0] and
       not res["off"][1] and all(res["off"][2].values()), res["off"])
    ck("fx: mode 1: both FX outputs 0 within 250 ms of ON and after", res["on"][0] and res["on"][1], res["on"][:2])
    ck("fx: mode 1: the codec's FX returns 12..15 carry nothing (no Rytm FX)", not any(res["on"][2].values()), res["on"][2])


def t_prefreeze(e):
    """closed, project A plays 2 s: the FX state stays as it was after the close; the two routines never entered"""
    gate_syms(e)
    (_, stop, sc), _ = S.level_states(e, "A")
    c, cc = close(e, "fxg-pf", stop, sc)
    p = e.run("fxg-pf-play", 420, [(10, "press", "PLAY")], save=True, snap=c, start=cc, count=[PRE_BLOCK, FX_GEN, S.BLOCKS])
    n = (e.counts.get(PRE_BLOCK, 0), e.counts.get(FX_GEN, 0))
    blocks = U.Emu.u32(e, p, S.BLOCKS) - U.Emu.u32(e, c, S.BLOCKS)
    print(f"    {blocks} blocks playing; visits of the pre-block {n[0]}, of the FX block {n[1]}")
    ck("prefreeze: more than 1000 blocks of play with the gate closed", blocks > 1000 and gpeek(e, p, "state") == 1,
       (blocks, gpeek(e, p, "state")))
    ck("prefreeze: the pre-block and the FX block never entered", n == (0, 0), n)
    for what, a, ln in FREEZE:
        x, y = e.peek(c, a, ln), e.peek(p, a, ln)
        d = [a + i for i in range(0, ln, 4) if x[i:i + 4] != y[i:i + 4]]
        ck(f"prefreeze: {what} ({a:#x}, {ln:#x} bytes) word for word as after the close", not d,
           f"{len(d)} words differ, first {[hex(v) for v in d[:4]]}")


def chain(e, name, snap, clock, windows, extra=()):
    """windows [(label, length, events)] one after another from snap, each counting the two routines' visits (and the
    short path's jsr) -> [(label, pre visits, stage visits, short jsr visits, end snapshot)]"""
    out = []
    for label, length, ev in windows:
        s = e.run(f"{name}-{label}", length, ev, save=True, snap=snap, start=clock, extra=extra,
                  count=[PRE_BLOCK, FX_GEN] + list(SHORT_JSRS))
        out.append((label, e.counts.get(PRE_BLOCK, 0), e.counts.get(FX_GEN, 0), sum(e.counts.get(a, 0) for a in SHORT_JSRS), s))
        snap, clock = s, clock + length
    return out


def pair_cuts(rows):
    """[(label, pre visits, stage visits, ...)] -> the running totals at each window's end [(label, pre, stage)]"""
    out, p, g = [], 0, 0
    for r in rows:
        p, g = p + r[1], g + r[2]
        out.append((r[0], p, g))
    return out


def pair_ok(rows):
    """The two routines ran in the same blocks: the pre-block runs first in a block, then the FX block, and a window's
    cut (a whole number of M from the snapshot) can fall between the two in an interrupt. So at every cut the running
    totals differ by 0 or 1 (pre ahead), and by 0 at the path's end (closed again: no block straddles that cut)."""
    cuts = pair_cuts(rows)
    return bool(cuts) and all(0 <= p - g <= 1 for _, p, g in cuts) and cuts[-1][1] == cuts[-1][2]


PP_SHIFTS = (0, 1, 2)            # prepairphase: the close window this many M longer (every later cut moves with it)


def pp_paths(e, what, shift=0):
    """prepair's windows from the close (its window `shift` M longer), on both paths, checked under `what`"""
    c, cc = close(e, f"fxg-pp{shift or ''}", e.snap, e.clock, length=max(100, F.CST_ON_AT + 50) + shift)
    wins = [("closed", 50, []), ("flush", 700, [(ON_AT, "usb", F.OFF)]), ("open", 50, []), ("reclosed", 60, [(ON_AT, "usb", F.ON)])]
    for path, ex in (("normal", []), ("short", ["--poke", f"{SHORT_FLAG:x}=00000001"])):
        rows = chain(e, f"fxg-pp{shift or ''}-{path}", c, cc, wins, ex)
        print(f"    {path}: {[(l, p, g, sh) for l, p, g, sh, _ in rows]}; running totals {pair_cuts(rows)}")
        ck(f"{what} {path}: closed: neither routine entered", rows[0][1:3] == (0, 0), rows[0][1:3])
        ck(f"{what} {path}: the pre-block and the FX block entered in the same blocks: at each window's end the running "
           "totals equal or the pre-block one ahead (a block across the cut), equal at the end; both in the flush and "
           "open windows", pair_ok(rows) and rows[1][1] > 0 and rows[2][1] > 0, pair_cuts(rows))
        if path == "short":
            ck(f"{what} short: the short path's calls ran (its flag poked)", all(r[3] > 0 for r in rows[1:3]),
               [r[3] for r in rows])
    return c, cc


def t_prepair(e):
    """the pre-block and the FX block run in the same blocks: closed, flush, open, closed; both paths; the bite"""
    s = gate_syms(e)
    c, cc = pp_paths(e, "prepair")
    if not s:
        return
    b = brk(e, "fxg-pp-bite-at", c, cc, s["fxg_stage"])
    ck("prepair bite: a closed block stopped at the stage wrapper", b is not None)
    if b:
        e.run("fxg-pp-bite", 5, [], snap=b, start=cc, extra=gpoke(e, b, state=0), count=[PRE_BLOCK, FX_GEN])
        n = (e.counts.get(PRE_BLOCK, 0), e.counts.get(FX_GEN, 0))
        ck("prepair bite: the stage opened for one block under a skipped pre-block shows as unequal visits", n[0] != n[1], n)


def t_prepairphase(e):
    """prepair's windows with every cut moved (the close window PP_SHIFTS M longer: about half and a tenth of a block on):
    the check holds at each, wherever a cut falls in the interrupt; and the check itself: a block lost, or the FX block
    run ahead of its pre-block, fails it"""
    for sh in PP_SHIFTS:
        pp_paths(e, f"prepairphase +{sh} M", sh)
    good = [("closed", 0, 0), ("flush", 5174, 5173), ("open", 374, 375), ("reclosed", 77, 77)]
    lost = [("closed", 0, 0), ("flush", 5174, 5172), ("open", 374, 375), ("reclosed", 77, 77)]
    ahead = [("closed", 0, 0), ("flush", 5173, 5174), ("open", 375, 374), ("reclosed", 77, 77)]
    ck("prepairphase: the running totals' check passes a cut inside a block (5174 / 5173, 374 / 375: as measured) and "
       "fails a lost FX block and an FX block ahead of its pre-block", pair_ok(good) and not pair_ok(lost) and
       not pair_ok(ahead), (pair_ok(good), pair_ok(lost), pair_ok(ahead)))


def t_clearonce(e):
    """after the close both outputs read 0 and nothing writes them while closed; the close's store is the stage wrapper's"""
    s = gate_syms(e)
    snap, clock = ring(e, "fxg-co")
    c, cc = close(e, "fxg-co", snap, clock, length=40)
    ck("clearonce: both FX outputs 0 after the close, fxg.cleared 1", outs_zero(e, c) and gpeek(e, c, "cleared") == 1,
       gpeek(e, c, "cleared"))
    for a in (DOUT, DOUT + OUT_N - 4, ROUT, ROUT + OUT_N - 4):
        e.run(f"fxg-co-watch-{a:x}", 30, [], snap=c, start=cc, extra=["--watch", f"{a:x}"], env={"DTEMU_NO_JIT": "1"})
        w = re.findall(r"watch: pc=([0-9a-f]+) \[([0-9a-f]+)\]", e.log)
        ck(f"clearonce: closed, no store to {a:#x} in 30 M", not w, w[:3])
    if not s:
        return
    b = brk(e, "fxg-co-pre", snap, clock, s["fxg_pre"])
    if not b:
        ck("clearonce: stopped at the pre wrapper", False)
        return
    fxo = F.fxo_at(e)
    pk = gpoke(e, b, want=1) + ["--poke", f"{fxo + F.FXO['mode']:x}=00000001"]
    for a in (DOUT, ROUT + OUT_N - 4):
        e.run(f"fxg-co-closing-{a:x}", 5, [], snap=b, start=clock, extra=pk + ["--watch", f"{a:x}"], env={"DTEMU_NO_JIT": "1"})
        w = [(int(p, 16), int(v, 16)) for p, v in re.findall(r"watch: pc=([0-9a-f]+) \[[0-9a-f]+\]\.\d <- ([0-9a-f]+)", e.log)]
        ck(f"clearonce: the closing block (want poked at the pre wrapper): one store to {a:#x}, a 0, from the gate's code",
           len(w) == 1 and w[0][1] == 0 and BUNDLE[0] <= w[0][0] < BUNDLE[1], [(hex(p), v) for p, v in w])


# ---------------------------------------------------------------------------------------------------- the accumulators


def acc_walk(e, name, snap, clock, n, sites):
    """n audio blocks from snap: at each (before, after) PC pair of `sites`, the CPU's MAC state -> [[(before, after)] x sites]"""
    out = []
    for k in range(n):
        row = []
        for j, (b, a) in enumerate(sites):
            s1 = brk(e, f"{name}-{k}-{j}-in", snap, clock, b)
            s2 = brk(e, f"{name}-{k}-{j}-out", s1, clock, a) if s1 else None
            if not s2:
                ck(f"{name}: block {k} reached {b:#x} and {a:#x}", False)
                return out
            row.append((cpu(s1), cpu(s2)))
            snap = s2
        out.append(row)
    return out


PROBE_N = 8


def t_preprobe(e):
    """stock's MACSR and accumulators around the pre-block and the FX block, block by block (with the gate open)"""
    (_, stop, sc), (_, play, pc) = S.level_states(e, "A")
    for st, snap, clock in (("idle", e.snap, e.clock), ("A stop", stop, sc), ("A play", play, pc)):
        rows = acc_walk(e, f"fxg-probe-{st.replace(' ', '-')}", snap, clock, PROBE_N, ((R1_JSR, R1_RET), (R3_JSR, R3_RET)))
        if not rows:
            continue
        for k, ((pb, pa), (gb, ga)) in enumerate(rows):
            print(f"    STOCK {st} block {k}: pre-block MACSR {pb['macsr']:#x} -> {pa['macsr']:#x}, ACC {[hex(x) for x in pb['acc']]} -> "
                  f"{[hex(x) for x in pa['acc']]}; FX block MACSR {gb['macsr']:#x} -> {ga['macsr']:#x}, ACC {[hex(x) for x in gb['acc']]} -> "
                  f"{[hex(x) for x in ga['acc']]}")
        ck(f"preprobe {st}: MACSR is 0x20 after the pre-block in every block (the closed wrapper's value)",
           all(r[0][1]["macsr"] == 0x20 for r in rows), [hex(r[0][1]["macsr"]) for r in rows])
        same = all(r[0][0]["acc"] == r[0][1]["acc"] and r[0][0]["accext"] == r[0][1]["accext"] for r in rows)
        print(f"    STOCK {st}: the pre-block leaves ACC0..3 as it found them in every block: {same}; the FX block leaves "
              f"MACSR {sorted({hex(r[1][1]['macsr']) for r in rows})}, ACC as found: "
              f"{all(r[1][0]['acc'] == r[1][1]['acc'] for r in rows)}")


def t_macsr(e):
    """MACSR 0x20 after each wrapper, closed and open; the closed pre wrapper's accumulators equal stock's pre-block's"""
    s = gate_syms(e)
    if not s:
        return
    (_, stop, sc), _ = S.level_states(e, "A")
    c, cc = close(e, "fxg-mac", stop, sc)
    for st, snap in (("closed", c), ("open", stop)):
        rows = acc_walk(e, f"fxg-mac-{st}", snap, cc if st == "closed" else sc, 4, ((R1_JSR, R1_RET), (R3_JSR, R3_RET)))
        ck(f"macsr {st}: MACSR 0x20 right after the pre wrapper and the stage wrapper return, 4 blocks",
           rows and all(r[0][1]["macsr"] == 0x20 and r[1][1]["macsr"] == 0x20 for r in rows),
           [(hex(r[0][1]["macsr"]), hex(r[1][1]["macsr"])) for r in rows])
    b = brk(e, "fxg-mac-at", c, cc, s["fxg_pre"])
    if not b:
        ck("macsr: stopped at the pre wrapper", False)
        return
    x = brk(e, "fxg-mac-closed1", b, cc, R1_RET)
    y = brk(e, "fxg-mac-stock1", b, cc, R1_RET, extra=gpoke(e, b, want=0, state=0))
    if x and y:
        cx, cy = cpu(x), cpu(y)
        print(f"    one block from the pre wrapper: closed MACSR {cx['macsr']:#x} ACC {[hex(v) for v in cx['acc']]}; the "
              f"pre-block run (state poked open) MACSR {cy['macsr']:#x} ACC {[hex(v) for v in cy['acc']]}")
        ck("macsr: the closed pre wrapper leaves MACSR and ACC0..3 as stock's pre-block does from the same state",
           (cx["macsr"], cx["acc"], cx["accext"]) == (cy["macsr"], cy["acc"], cy["accext"]), (cx, cy))


# ---------------------------------------------------------------------------------------------------- the sound


def windows(e, name, mode, card, play_events):
    """fxo's null method: the histories once with the mode off, each window from its snapshot as it is and with the mode
    `mode` switched on at its start (stopped: the host's message; playing: poked), both from one point (U.aligned), the
    gate's state read every 1 M ->
    {(window, off|on): (wav data, mode at the end, fxg.state at the end, [(M, the gate's state)])}. play_events: the
    A-play window's events."""
    import lag_emu as L
    fxo = F.fxo_at(e)
    rs = e.run(f"{name}-rs", 330, [(40, "press", "RS")], save=True, card=card)
    ev, t = S.project(100, {3, 4}, {0, 1, 2})
    play = e.run(f"{name}-A", t, ev, save=True, card=card, extra=L.sample_pokes())
    tp = e.clock + t
    stop = e.run(f"{name}-stop", 400, [(10, "press", "STOP")], save=True, snap=play, start=tp, card=card)
    res = {}
    for win, snap, st, evs, quiet in (("base-rs", rs, e.clock + 330, S.UI_EVENTS, True), ("A-stop", stop, tp + 400, S.UI_EVENTS, True),
                                      ("A-play", play, tp, play_events, False)):
        def go(m, at_cut):
            wav = os.path.join(e.tmp, f"{name}-{win}-{m}.wav")
            on, pk = [], []
            if m == "on" and quiet:
                on = [(F.NULL_ON_AT, "usb", mode_msg(mode))]
            elif m == "on" and fxo:
                pk = ["--poke", f"{fxo + F.FXO['mode']:x}={mode:08x}", "--poke", f"{fxo + F.FXO['valid']:x}=00000000"]
            end, rows, _ = F.run(e, f"{name}-{win}-{m}-w", S.NULL_W, on + evs, peek=[state_word(e)], every=1, snap=snap, start=st,
                                 card=card, extra=pk + ["--wav", wav], at_cut=at_cut)
            rows = [(c - e.moved, v) for c, v in rows]   # (M since the window's start, also from the cut)
            return S.wav_run(wav, S.NULL_W), F.fx_peek(e, end, "mode"), gpeek(e, end, "state"), state_rows(rows)
        for m, r in U.aligned(e, ("off", "on"), go).items():
            res[(win, m)] = r
    return res


def t_dry(e):
    """mode 1 against off from one snapshot: channels 0..11 bit for bit, the returns 0 once closed

    The A-play window has no live pad press (S.UI_EVENTS, the pattern's own trigs only): the closed gate shortens the
    audio interrupt by thousands of instructions a block, which moves the UI task's handling of a pad press in block phase
    and can play the hit one block (32 frames) later (fxo_emu.t_null), with no defect. Sequenced trigs do not go through
    the UI task."""
    gate_syms(e)
    card = os.path.join(e.tmp, "fxg-dry.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    res = windows(e, "fxg-dry", 1, card, S.UI_EVENTS)
    for win in ("base-rs", "A-stop", "A-play"):
        a, b = res[(win, "off")], res[(win, "on")]
        ck(f"dry {win}: the mode 1 window ends closed (mode 1, fxg.state 1), the off window open", b[1] == 1 and b[2] == 1 and a[1] == 0,
           (a[1:3], b[1:3]))
        t1 = (F.NULL_ON_AT if win != "A-play" else 0) + 2 * TICK
        on = {k for c, k in b[3] if c >= t1}
        ck(f"dry {win}: the gate closed in every status line from {t1} M (a tick after the switch) to the end, and open in "
           "every line of the off window", on == {1} and {k for c, k in a[3]} == {0}, (on, {k for c, k in a[3]}))
        dch, dn = S.wav_diff(a[0], b[0])
        print(f"    {win}: mode 1 vs off: {dn} words differ in channels {dch}")
        ck(f"dry {win}: channels 0..11 bit for bit with the Rytm's FX stopped", len(a[0]) == len(b[0]) > 0 and not [c for c in dch if c < 12],
           (dch, dn))
        nz = nonzero(b[0], (12, 13, 14, 15), int(t1 * FR_M))
        ck(f"dry {win}: the FX returns 12..15 all 0 from a tick after the switch (no Rytm FX, no host signal)", not any(nz.values()), nz)


def t_null(e):
    """mode 2 (report only) against off from one snapshot: the sound is the same, the gate open throughout"""
    gate_syms(e)
    card = os.path.join(e.tmp, "fxg-null.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    res = windows(e, "fxg-null", 2, card, S.PLAY_EVENTS)
    for win, quiet in (("base-rs", True), ("A-stop", True), ("A-play", False)):
        a, b = res[(win, "off")], res[(win, "on")]
        ck(f"null {win}: mode 2 in the on window, the gate open in both", b[1] == 2 and b[2] == 0 and a[2] == 0, (a[1:3], b[1:3]))
        ck(f"null {win}: the gate open in every status line of both windows", {k for c, k in a[3] + b[3]} == {0},
           {k for c, k in a[3] + b[3]})
        dch, dn = S.wav_diff(a[0], b[0])
        print(f"    {win}: mode 2 vs off: {dn} words differ in channels {dch}")
        bad = [c for c in dch if quiet or c < 12]
        ck(f"null {win}: {'all 16 channels' if quiet else 'channels 0..11'} bit for bit in mode 2", len(a[0]) == len(b[0]) > 0 and not bad,
           (dch, dn))
    # mode 2 left on across PLAY and STOP (a history, the gate's state only: no sound compared, so no pad race)
    s, rows, st = F.run(e, "fxg-null-hist", 750, [(F.CST_ON_AT, "usb", mode_msg(2)), (200, "press", "PLAY"), (600, "press", "STOP")],
                        peek=[state_word(e)], every=1)
    seen = {k for c, k in state_rows(rows)}
    print(f"    mode 2 across PLAY / STOP: the mode {F.fx_peek(e, s, 'mode')}, refusals {F.refusals6d(st)}, the gate's states {seen}")
    ck("null: mode 2 taken before PLAY and kept through 2 s of PLAY and the STOP", F.fx_peek(e, s, "mode") == 2 and not F.refusals6d(st),
       (F.fx_peek(e, s, "mode"), F.refusals6d(st)))
    ck("null: the gate open in every status line of that history (no close, no flush)", seen == {0}, seen)


def tone_wav(path, secs=2.0, hz=440.0, amp=0.25):
    import math
    import struct
    import wave
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(48000)
    w.writeframes(b"".join(struct.pack("<h", int(amp * 32767 * math.sin(2 * math.pi * hz * i / 48000))) for i in range(int(48000 * secs))))
    w.close()


RET_END = 390              # M: the run's length; the 2 s tone fed from its start lasts to about 400 M


def t_retpass(e):
    """closed, a host signal on Overbridge input 0 / 2: the FX returns carry it as with the gate open

    The gate is closed by the host's ON at F.CST_ON_AT, long after the USB host streams (about 13..18 M into a run from the
    base); the open run gets a state ask at the same point, so both runs carry the same host traffic. Closing earlier, by
    poking the mode before the stream is up, moves the hand-over from the direct ring feed to the USB stream (the closed audio
    interrupt is shorter, so the Rytm arms its first isochronous OUT packet one packet earlier): a 6-frame shift of the whole
    return that is the emulator's, not the firmware's. The frames reach the Rytm through the USB stream after the hand-over. A status line every 1 M (F.run) keeps dtboot
    draining its capture ring, so the wav is the whole run (after the carried ring). The run ends on a frame tick that
    dtboot may serve before the cut or not (S.cut_drops): both runs are taken up to the same codec frame."""
    gate_syms(e)
    tone = os.path.join(e.tmp, "fxg-tone.wav")
    tone_wav(tone)
    f0 = int((F.CST_ON_AT + 2 * TICK) * FR_M)
    for ch in (0, 2):
        res, cut = {}, {}
        for m in ("off", "on"):
            wav = os.path.join(e.tmp, f"fxg-ret-{ch}-{m}.wav")
            end, _, _ = F.run(e, f"fxg-ret-{ch}-{m}", RET_END, [(F.CST_ON_AT, "usb", F.ON if m == "on" else F.STATE)], every=1,
                              extra=["--ob-in", f"{tone}:{ch}", "--wav", wav])
            res[m], cut[m] = (wav, gpeek(e, end, "state"), outs_zero(e, end)), S.cut_frame(e.log)
        # the run is the wav's last frames: both taken up to the same codec frame (S.cut_drops: the one tick at the cut)
        drop = dict(zip(cut, S.cut_drops(f"retpass {ch}", list(cut.values()))))
        print(f"    input {ch}: the runs' cuts (codec frames) {cut}")
        res = {m: (S.wav_run(w, RET_END, drop=drop[m]),) + tuple(r) for m, (w, *r) in res.items()}
        nz = nonzero(res["off"][0], (12, 13, 14, 15), f0)
        print(f"    input {ch}: the returns' nonzero words with the gate open, {F.CST_ON_AT + 2 * TICK}..{RET_END} M: {nz}")
        ck(f"retpass {ch}: the host signal reaches the FX returns (open, the Rytm's own FX silent: outputs 0)",
           any(nz.values()) and res["off"][2], (nz, res["off"][2]))
        ck(f"retpass {ch}: the gate closed in the on run (the host's ON), open in the off run (a state ask)",
           res["on"][1] == 1 and res["off"][1] == 0, (res["on"][1], res["off"][1]))
        a = b"".join(b"".join(frames(res["off"][0], c, f0)) for c in (12, 13, 14, 15))
        b = b"".join(b"".join(frames(res["on"][0], c, f0)) for c in (12, 13, 14, 15))
        ck(f"retpass {ch}: the returns 12..15 with the gate closed equal those with it open, bit for bit, from a tick after the "
           "switch to the end", a == b and len(a) > 0, sum(1 for i in range(0, min(len(a), len(b)), 2) if a[i:i + 2] != b[i:i + 2]))


def run_word(e):
    """the address of fxg.run (the blocks of the current or last flush: set 0 at an opening, one more each flush block,
    held after the flush until the next opening) for a status-line peek; without the gate the block counter's"""
    a = elek_sym(e, "rytm-0026-remote-ui:fxg")
    return a + FXG["run"] if a is not None else S.BLOCKS


def flush_run(e, name, snap, clock, length, ev, card=None, extra=(), host=True):
    """a run with status lines every 1 M (fxg's first word, the read offset, the block counter, both outputs' first words,
    fxg.run) and the codec's output -> (end, rows, wav data, stamped)"""
    wav = os.path.join(e.tmp, f"{name}.wav")
    s, rows, st = F.run(e, name, length, ev, peek=[state_word(e), E1C4, S.BLOCKS, DOUT, ROUT, run_word(e)], every=1, snap=snap,
                        start=clock, card=card, extra=list(extra) + ["--wav", wav], host=host)
    return s, rows, S.wav_run(wav, length), st


def flush_len(rows, ist=0, iblk=2, irun=5):
    """the flush's length in blocks as the interrupt counted it: fxg.run (peek irun) on the first status row after the last
    row that read state 2 (peek ist); with the OS's block counter (peek iblk) as a bracket: at least the blocks between the
    first and the last row in state 2, at most those between the rows just outside them -> (run, low, high), or None (no
    flush, or none that ended inside the rows). Status rows come every 1 M = 7.5 blocks, so the bracket is that coarse;
    the count itself is exact."""
    st = state_rows(rows, ist)
    i = [k for k, (_, s) in enumerate(st) if s == 2]
    if not i or i[-1] + 1 >= len(rows) or i[0] == 0:
        return None
    a, b = i[0], i[-1]
    return rows[b + 1][1][irun], rows[b][1][iblk] - rows[a][1][iblk], rows[b + 1][1][iblk] - rows[a - 1][1][iblk]


def check_flush(e, name, rows, data, t_off, end_ok=True):
    """the flush after an opening at t_off (M): it lasts FXG_FLUSH_MIN blocks at least (fxg.run), the returns 0 through it
    and the read offset still for SETTLE blocks before it ends -> (start, end) M of the flush or None"""
    fl = span(rows, 0, 2)
    ck(f"{name}: a flush (state 2) follows the opening", fl is not None and fl[0] >= t_off, fl)
    if not fl:
        return None
    n = flush_len(rows)
    print(f"    {name}: the flush {fl} M, fxg.run after it, and the block counter's bracket: {n}")
    ck(f"{name}: the flush lasts at least FXG_FLUSH_MIN ({FXG_FLUSH_MIN}) blocks (fxg.run after it)", n is not None and
       n[0] >= FXG_FLUSH_MIN, n)
    ck(f"{name}: fxg.run agrees with the OS's block counter (inside its bracket, +-1)", n is not None and n[1] - 1 <= n[0] <= n[2] + 1, n)
    nz = nonzero(data, (12, 13, 14, 15), int(t_off * FR_M), int(fl[1] * FR_M))
    ck(f"{name}: the returns 12..15 are 0 from the opening to the flush's end", not any(nz.values()), nz)
    if end_ok:
        after = [(c, s) for c, s in state_rows(rows) if c > fl[1]]
        ck(f"{name}: the gate open after the flush", after and after[0][1] == 0, after[:1])
        offs = [v[1] for c, v in rows if fl[1] - SETTLE * BLOCK_M - 1 <= c <= fl[1]]
        ck(f"{name}: the delay's read offset held still before the flush ended", len(set(offs)) == 1, offs[:6])
    return fl


def t_fxback(e):
    """OFF after closed: the returns 0 through the flush, open after it, the FX sound on a new trig"""
    gate_syms(e)
    snap, clock = ring(e, "fxg-back")
    c, cc = close(e, "fxg-back", snap, clock, length=200)
    s, rows, data, st = flush_run(e, "fxg-back-off", c, cc, 1200, [(ON_AT, "usb", F.OFF), (900, "press", "RS")])
    fl = check_flush(e, "fxback", rows, data, ON_AT)
    nz = nonzero(data, (14, 15), int(900 * FR_M))
    ck("fxback: a trig after the flush sounds through the Rytm's FX (14/15 not 0, both outputs not 0)", all(nz.values()) and
       not outs_zero(e, s) and (fl is None or fl[1] < 900), (nz, fl))


def t_backtap(e):
    """the first block of the flush: the reverb's tap steps at most 1"""
    gate_syms(e)
    snap, clock = ring(e, "fxg-tap")
    c, cc = close(e, "fxg-tap", snap, clock, length=200)
    # closed, the reverb is never entered: the first entry after the OFF is the flush's first block
    a = brk(e, "fxg-tap-a", c, cc, REV_ENTRY, ev=[(ON_AT, "usb", F.OFF)], length=200)
    s = a
    b = brk(e, "fxg-tap-b", a, cc, AFTER_REV) if a else None
    ta = U.Emu.u32(e, a, TAP_STEP) if a else None
    tb = U.Emu.u32(e, b, TAP_STEP) if b else None
    print(f"    the first FX block after the OFF: tap A step {ta}, tap B step {tb}")
    ck("backtap: the gate was closed before the OFF, flushing after it", gpeek(e, c, "state") == 1 and gpeek(e, s, "state") == 2,
       (gpeek(e, c, "state"), gpeek(e, s, "state")))
    ck("backtap: both tap steps at most 1 in the flush's first block", ta is not None and tb is not None and ta <= 1 and tb <= 1, (ta, tb))


def delay_target(tim, tempo):
    """the delay's read offset the smoother goes to: ((TIM + 256) x 48000 >> 10) x 900 / tempo frames, at most 384000"""
    return min(((tim + 256) * 48000 >> 10) * 900 // tempo, 384000)


BT_SETTLE = 600            # M the open reference runs on after the turns: the delay's smoother has long stopped by then


def t_backtime(e):
    """DELAY TIME and the tempo changed while closed: the read offset where an open run settles when the gate opens"""
    gate_syms(e)
    snap, clock = ring(e, "fxg-time")
    c, cc = close(e, "fxg-time", snap, clock, length=50)
    knob = [(10, "press", "FX"), (60, "turn", ("0:+20", 8, 10)), (150, "press", "TEMPO"), (200, "press", "UP"), (250, "press", "UP"),
            (300, "press", "NO")]   # the FX page's knob A (TIM) up, the tempo up
    k = e.run("fxg-time-turn", 400, knob, save=True, snap=c, start=cc)
    tim, tempo = int.from_bytes(e.peek(k, TIM_WORD, 2), "big"), U.Emu.u32(e, k, F.TEMPO)
    off0 = U.Emu.u32(e, k, E1C4)
    # the reference: the same turns at the same times from the same ringing snapshot, the mode off (the gate open), then
    # BT_SETTLE M more: where stock's smoother stops (a few frames short of delay_target's formula, printed only)
    d = cc - clock
    r = e.run("fxg-time-ref", d + 400 + BT_SETTLE, [(d + t, kd, v) for t, kd, v in knob], save=True, snap=snap, start=clock)
    rtim, rtempo, ref = int.from_bytes(e.peek(r, TIM_WORD, 2), "big"), U.Emu.u32(e, r, F.TEMPO), U.Emu.u32(e, r, E1C4)
    ref_late = U.Emu.u32(e, e.run("fxg-time-ref2", 200, [], save=True, snap=r, start=cc + 400 + BT_SETTLE), E1C4)
    print(f"    after the turns: TIME word {tim:#x}, tempo {tempo}, read offset {off0} (frozen at the close: {U.Emu.u32(e, c, E1C4)}); "
          f"the open reference: TIME {rtim:#x}, tempo {rtempo}, offset {ref} ({ref_late} 200 M later); the formula's "
          f"{delay_target(tim, tempo)}")
    ck("backtime: the reference had the same turns (TIME word and tempo equal) and its offset stopped (the same 200 M later)",
       (rtim, rtempo) == (tim, tempo) and ref == ref_late, ((rtim, rtempo), (tim, tempo), ref, ref_late))
    ck("backtime: closed through the turns, the read offset frozen", gpeek(e, k, "state") == 1 and off0 == U.Emu.u32(e, c, E1C4),
       (gpeek(e, k, "state"), off0))
    ck("backtime: the turns moved the settled offset away from the frozen one", abs(ref - off0) > 1000, (ref, off0))
    s, rows, data, st = flush_run(e, "fxg-time-off", k, cc + 400, 1300, [(ON_AT, "usb", F.OFF)])
    fl = check_flush(e, "backtime", rows, data, ON_AT)
    at = next((v[1] for cl, v in rows if fl and cl > fl[1]), None)
    end = rows[-1][1][1] if rows else None
    ck("backtime: the read offset at the end of the OFF run is where the open reference settled (within 1 frame)",
       end is not None and abs(end - ref) <= 1, (end, ref))
    ck("backtime: when the gate opens the read offset is where the open reference settled (within 1 frame)", at is not None and
       abs(at - ref) <= 1, (at, ref))


LFO_CC = dict(SPD=0x66, DEST=0x69, DEP=0x6d)   # the FX track's LFO: speed, destination, depth (CCs on the FX channel)
LFO_DEST_TIM = 9                                # the destination list's DELAY TIME (TIM): after META None and 8 META ones


def lfo_on_tim(e, at=100):
    """--midi args: the FX track's LFO on TIM, full depth, fast (a CC each, 10 M apart from `at`)"""
    out = []
    for i, (k, v) in enumerate((("DEST", LFO_DEST_TIM), ("DEP", 0x7f), ("SPD", 0x70))):
        out += F.midi(e, at + 10 * i, "bc%02x%02x" % (LFO_CC[k], v))
    return out


def t_reportlive(e):
    """mode 1, closed, playing, TIM moved by the FX track's LFO (and by CCs every tick): the reports' FX words still move"""
    gate_syms(e)
    ccs = []
    for i in range(60):
        ccs += F.midi(e, 400 + TICK * i, F.fxcc("TIM", 20 if i % 2 else 90))
    for how, extra in (("the FX track's LFO on TIM", lfo_on_tim(e)), ("CCs every tick", ccs)):
        nm = "fxg-live-lfo" if "LFO" in how else "fxg-live"
        s, rows, st = F.run(e, nm, 400 + TICK * 60 + 50, [(150, "usb", F.ON), (250, "press", "PLAY")], peek=[state_word(e), TIM_WORD - 2],
                            extra=extra)
        rp = [(c, r) for c, r in F.reports(st) if c >= 420]
        tims = [r["fx"][0] for c, r in rp]
        moved = len({v[1] & 0xffff for c, v in rows if c >= 420})
        print(f"    {how}: {len(rp)} reports, {len(set(tims))} TIM values {sorted(set(tims))[:8]}; the array's TIM word took {moved} values")
        ck(f"reportlive, {how}: the gate closed through the window (playing)", gpeek(e, s, "state") == 1 and
           all(k == 1 for c, k in state_rows(rows) if c >= 300), gpeek(e, s, "state"))
        ck(f"reportlive, {how}: the reports keep coming, TIM moving (at least 40 reports, at least 4 TIM values)",
           len(rp) >= 40 and len(set(tims)) >= 4, (len(rp), sorted(set(tims))[:4]))


def t_flushcap(e):
    """OFF, PLAY with TIM moved every tick: the flush ends at the cap, counted"""
    gate_syms(e)
    c, cc = close(e, "fxg-cap", e.snap, e.clock, length=50)
    ccs = []
    for i in range(130):
        ccs += F.midi(e, 20 + TICK * i, F.fxcc("TIM", 20 if i % 2 else 90), start=cc)
    s, rows, data, st = flush_run(e, "fxg-cap-off", c, cc, 1400, [(ON_AT, "usb", F.OFF), (12, "press", "PLAY"), (1350, "usb", F.STATE)],
                                  extra=ccs)
    fl = span(rows, 0, 2)
    n = flush_len(rows)
    a = F.answers6d(st)
    print(f"    the flush {fl} M, fxg.run after it and the block counter's bracket {n}; the last answer {a[-1][1] if a else None}")
    ck(f"flushcap: the flush ends at the cap: fxg.run is 2 x FXG_FLUSH_MIN ({2 * FXG_FLUSH_MIN}) after it", n is not None and
       n[0] == 2 * FXG_FLUSH_MIN, n)
    ck("flushcap: fxg.run agrees with the OS's block counter (inside its bracket, +-1)", n is not None and n[1] - 1 <= n[0] <= n[2] + 1, n)
    ck("flushcap: counted as ended by the cap, not by settling", a and a[-1][1]["n"] == STATE_N and a[-1][1]["c"][8:10] == [0, 1],
       a[-1][1]["c"] if a else None)


def t_reclose(e):
    """ON during a flush closes again at once; the returns stay 0"""
    gate_syms(e)
    snap, clock = ring(e, "fxg-rec")
    c, cc = close(e, "fxg-rec", snap, clock, length=50)
    s, rows, data, st = flush_run(e, "fxg-rec-run", c, cc, 400, [(ON_AT, "usb", F.OFF), (100, "usb", F.ON), (300, "usb", F.STATE)])
    seen = state_rows(rows)
    back = next((cl for cl, k in seen if cl > 100 and k == 1), None)
    ck("reclose: flushing after the OFF, closed again within a tick of the ON", any(k == 2 for cl, k in seen if cl < 100) and
       back is not None and back <= 100 + TICK + 2, (back, [k for _, k in seen][::40]))
    nz = nonzero(data, (12, 13, 14, 15), int(ON_AT * FR_M))
    ck("reclose: the returns 12..15 are 0 throughout", not any(nz.values()), nz)
    a = F.answers6d(st)
    ck("reclose: the state: mode 1, gate 1, closes 2, opens 1", a and a[-1][1]["mode"] == 1 and a[-1][1]["gate"] == 1 and
       a[-1][1]["c"][6:8] == [2, 1], a[-1][1] if a else None)


ST_CASES = (("reverb RDEC 116", (("RDEC", 116),), None),
            ("delay 0.5 s FDB 50", (("TIM", 33), ("FDB", 50), ("DOV", 0)), None),
            ("delay 3 s (TIM 127 at 80 BPM)", (("TIM", 127),), 80 * 120))
ST_CLOSED = 30 * 200       # M closed before the OFF (30 s)
ST_RUN = 1600              # M of the OFF's run: the longest flush (4 s) and the window after it
ST_WIN = 600               # M judged from the flush's end (3 s)
ST_F = -60.0               # dBFS: "over the floor" in the printed tail length
ST_FLOOR = 32768 * 10 ** (ST_F / 20)   # ST_F as a sample value (32.8)
# the bound of each case: the peak the flush leaves, as measured in the emulator, + 3 dB (a regression
# test: the tail after the flush is accepted, a louder one fails). The control (nothing ringing at the close) is 1 LSB.
ST_BOUND = {"reverb RDEC 116": -50.8 + 3, "delay 0.5 s FDB 50": -46.8 + 3, "delay 3 s (TIM 127 at 80 BPM)": -30.8 + 3}
ST_LINES = ((0x4b000000, 0x98000), (0x4b400000, 0x400000))   # the two FX line areas in DDR (delay and reverb)
# "the tail rang": each line area's mean |16-bit word| at the close at least this and 10 x the control's (measured: the
# hits 6920..8212 and 387..743, the controls 96..104 and 0; the first area is never all 0, so a count of words not 0 is no
# measure)
ST_LINE_MIN = 100


# a loud tail: SD on a sample wave (lag_emu.sample_pokes; the emulator's analog voices are silent, so an analog hit feeds
# the FX almost nothing), its DEL and REV well up, hit three times; the returns peak at about -31 dBFS, the close comes
# 0.6 s after the last hit
ST_KEY = [(10, "press", "SD"), (50, "press", "SRC"), (90, "turn", ("3:+8", 12, 6)), (200, "press", "AMP"),
          (240, "turn", ("4:+8", 16, 6)), (360, "turn", ("5:+8", 16, 6)), (480, "press", "SD"), (530, "press", "SD"),
          (580, "press", "SD")]
ST_T = 700


def st_ring(e, name, ccs, tempo, trig):
    """the case's FX words set by CCs on the FX track (and the tempo poked: the TEMPO menu moves it 0.1 BPM a press), SD on
    a sample wave with its DEL and REV up, hit three times (trig) or not (the control) -> (snapshot, clock), ST_T M on"""
    import lag_emu as L
    keys = ST_KEY if trig else ST_KEY[:-3]
    ex = [x for i, (k, v) in enumerate(ccs) for x in F.midi(e, 100 + 10 * i, F.fxcc(k, v))] + L.sample_pokes()
    if tempo:
        ex += ["--poke", f"{F.TEMPO:x}={tempo:08x}"]
    s = e.run(f"{name}-ring", ST_T, keys, save=True, extra=ex)
    return s, e.clock + ST_T


def peak(data, chans, f0, f1):
    """the largest |sample| of chans over frames f0..f1, and the last frame (from f0) where one is at least ST_FLOOR"""
    import array
    a = array.array("h", data)
    n = len(a) // WAV_CH
    m, last = 0, None
    for i in range(max(f0, 0), min(f1, n)):
        for c in chans:
            v = abs(a[WAV_CH * i + c])
            if v > m:
                m = v
            if v >= ST_FLOOR:
                last = i
    return m, (None if last is None else last - f0)


def dbfs(v):
    import math
    return 20 * math.log10(v / 32768) if v else float("-inf")


def line_level(m):
    """the mean |16-bit word| (big-endian) of a line area's bytes"""
    import array
    h = array.array("h", m)
    h.byteswap()
    return sum(map(abs, h)) // max(len(h), 1)


def st_case(e, name, ccs, tempo, trig, closed=ST_CLOSED):
    """ring (or not), ON, `closed` M closed with a live host's state asks every 2 s, OFF -> {opened: M after the OFF the gate
    read 0, flush: (first, last) M it read 2 or None, peak / dBFS / last frame over the floor in the ST_WIN M from the opening,
    the first 100 ms' peak}"""
    snap, clock = st_ring(e, name, ccs, tempo, trig)
    line = [line_level(e.peek(snap, a, n)) for a, n in ST_LINES]
    c, cc = close(e, name, snap, clock, length=50)
    s1, rows1, _ = F.run(e, f"{name}-closed", closed, F.feed(ON_AT, closed), peek=[state_word(e)], every=50, snap=c, start=cc)
    held = {k for _, k in state_rows(rows1)}
    s, rows, data, st = flush_run(e, f"{name}-off", s1, cc + closed, ST_RUN, [(ON_AT, "usb", F.OFF)])
    seen = state_rows(rows)
    fl = span(rows, 0, 2)
    op = next((t for t, k in seen if t > ON_AT and k == 0 and (fl is None or t > fl[1])), None)
    r = dict(line=line, outs=not outs_zero(e, snap), held=held, opened=op, flush=fl)
    if op is not None:
        f0 = int(op * FR_M)
        r["peak"], r["last"] = peak(data, (12, 13, 14, 15), f0, f0 + int(ST_WIN * FR_M))
        r["first"] = peak(data, (12, 13, 14, 15), f0, f0 + 4800)[0]
    return r


def t_staletail(e):
    """the tail frozen at the close comes back after the OFF no louder than the flush leaves it: from the flush's end to
    3 s after it, the returns' peak at most the case's ST_BOUND (measured + 3 dB)

    The flush does not clear a tail frozen at the close (the lines keep it; accepted: the old tail may sound once after
    the gate opens), so this is a regression test of what the flush gives. Three cases, each with its control (the same
    FX words, the close with nothing ringing): the reverb at RDEC 116, the delay at 0.5 s with FDB 50 and DOV 0, the delay
    at 3 s (TIM 127 at 80 BPM: longer than the shortest flush, so the frozen audio itself is still ahead of the read
    position). The close comes 0.6 s after the last hit, the gate stays closed 30 s (a state ask every 2 s, as a live host
    keeps it fed), then the OFF. The tail rang at the close: both line areas hold far more than the control's. Recorded,
    not judged: the control's peak, and the same with the OFF 1 s after the close."""
    gate_syms(e)
    for what, ccs, tempo in ST_CASES:
        tag = "fxg-st" + "".join(ch for ch in what.split()[0] + str(ccs[0][1]) if ch.isalnum())
        ctl = st_case(e, tag + "-ctl", ccs, tempo, False)
        hit = st_case(e, tag, ccs, tempo, True)
        one = st_case(e, tag + "-1s", ccs, tempo, True, closed=200)
        for k, r in (("control", ctl), ("ringing", hit), ("OFF 1 s after the close (recorded)", one)):
            pk = r.get("peak")
            print(f"    {what}, {k}: the line areas' mean |word| {r['line']}, outputs {'not ' if r['outs'] else ''}0 at the close")
            print(f"    {what}, {k}: closed {r['held']}, flush {r['flush']} M, open at {r['opened']} M after the OFF; from there "
                  f"3 s: peak {pk} ({dbfs(pk) if pk is not None else None:.1f} dBFS), the first 100 ms {r.get('first')}, over "
                  f"{ST_F:.0f} dBFS until {None if r.get('last') is None else round(r['last'] / 48000, 3)} s" if pk is not None else
                  f"    {what}, {k}: closed {r['held']}, the gate never opened after the OFF ({r['flush']})")
        ck(f"staletail {what}: the tail rang at the close (both line areas' mean |word| at least {ST_LINE_MIN} and 10 x the "
           "control's, an output not 0), the gate held closed 30 s (fed), opened after the OFF",
           all(h >= ST_LINE_MIN and h >= 10 * c for h, c in zip(hit["line"], ctl["line"])) and hit["outs"] and
           hit["held"] == {1} and ctl["held"] == {1} and hit["opened"] is not None and ctl["opened"] is not None,
           (hit["line"], ctl["line"], hit["outs"], hit["held"], ctl["held"], hit["opened"], ctl["opened"]))
        if hit.get("peak") is None:
            continue
        ck(f"staletail {what}: from the flush's end 3 s, the returns' peak at most {ST_BOUND[what]:.1f} dBFS (what the flush "
           "leaves, + 3 dB)", dbfs(hit["peak"]) <= ST_BOUND[what], (hit["peak"], round(dbfs(hit["peak"]), 1)))


def t_play(e):
    """closed, PLAY: a 1 refused (only a close needs the transport stopped), the gate closed through 3 s of play"""
    gate_syms(e)
    c, cc = close(e, "fxg-play", e.snap, e.clock, length=50)
    ev = [(10, "press", "PLAY"), (200, "usb", F.ON), (250, "usb", F.STATE)]
    s, rows, st = F.run(e, "fxg-play-run", 650, ev, peek=[state_word(e)], snap=c, start=cc)
    ref = F.refusals6d(st)
    a = F.answers6d(st)
    ck("play: ON refused while playing (one 2D 10 6D 02)", ref == [2], ref)
    ck("play: the state says mode 1, gate 1, one refused", a and a[-1][1]["mode"] == 1 and a[-1][1]["gate"] == 1 and
       a[-1][1]["c"][2] == 1, [(x["mode"], x["gate"], x["c"][:3]) for c, x in a])
    seen = {k for _, k in state_rows(rows)}
    ck("play: closed in every status line of the 3 s", seen == {1}, seen)


# the gate byte right after an accepted opening (0, or 2 after 1): 2, flushing (it was 0 while an opening was immediate)
OPEN_GATE = 2


def t_playoff(e):
    """while playing: 0 taken (the gate opens), 2 after 1 taken (opens), with mode 0 a 0 taken and changes nothing, a 1 and a
    2 refused"""
    gate_syms(e)
    c, cc = close(e, "fxg-poff", e.snap, e.clock, length=50)
    for what, m in (("OFF", F.OFF), ("2", mode_msg(2))):
        ev = [(10, "press", "PLAY"), (100, "usb", m), (100 + 5 * TICK, "usb", F.STATE)]
        s, rows, st = F.run(e, f"fxg-poff-{what}", 300, ev, peek=[state_word(e)], every=1, snap=c, start=cc)
        a, ref = F.answers6d(st), F.refusals6d(st)
        want = 0 if what == "OFF" else 2
        print(f"    {what} while playing: answers {[(t, x['mode'], x['gate'], x['c'][:2], x['c'][6:8]) for t, x in a]}, refusals {ref}")
        ck(f"playoff: {what} while playing (closed): taken, answered within a tick (mode {want}, gate {OPEN_GATE} or 1), no refusal",
           not ref and a and a[0][1]["mode"] == want and a[0][1]["gate"] in (OPEN_GATE, 1) and a[0][0] <= 100 + TICK + 2,
           (ref, [(t, x["mode"], x["gate"]) for t, x in a]))
        ck(f"playoff: {what}: the state after it: mode {want}, gate {OPEN_GATE}; "
           f"{'offs +1' if what == 'OFF' else 'ons +1'}, opens 1", len(a) == 2 and a[1][1]["mode"] == want and
           a[1][1]["gate"] == OPEN_GATE and a[1][1]["c"][7] == 1 and a[1][1]["c"][1 if what == "OFF" else 0] == 1 + (what != "OFF"),
           [(x["mode"], x["gate"], x["c"][:2], x["c"][6:8]) for t, x in a])
        seen = state_rows(rows)
        late = {k for t, k in seen if t >= 100 + TICK + 2}
        ck(f"playoff: {what}: the gate {'open' if OPEN_GATE == 0 else 'flushing'} from a tick after it on (fxg.state {OPEN_GATE})",
           HAS_GATE and late == {OPEN_GATE}, late)
    # mode 0 while playing: a 0 is taken and changes nothing (no opening, no flush); 1 and 2 are refused
    ev = [(F.CST_ON_AT, "press", "PLAY"), (F.CST_ON_AT + 100, "usb", F.OFF), (F.CST_ON_AT + 150, "usb", F.ON),
          (F.CST_ON_AT + 200, "usb", mode_msg(2)), (F.CST_ON_AT + 250, "usb", F.STATE)]
    s, rows, st = F.run(e, "fxg-poff-zero", F.CST_ON_AT + 350, ev, peek=[state_word(e)], every=1)
    a, ref = F.answers6d(st), F.refusals6d(st)
    print(f"    mode 0 while playing: answers {[(t, x['mode'], x['gate'], x['c'][:3], x['c'][6:8]) for t, x in a]}, refusals {ref}")
    ck("playoff: mode 0, playing: the 0 taken (mode 0), the 1 and the 2 refused (2D 10 6D 02 each)", ref == [2, 2] and
       len(a) == 2 and all(x["mode"] == 0 for t, x in a), (ref, [(x["mode"], x["gate"]) for t, x in a]))
    ck("playoff: mode 0, playing: nothing opened or closed (closes 0, opens 0), the gate open in every status line, offs 1, "
       "refused 2", a and a[-1][1]["c"][6:8] == [0, 0] and a[-1][1]["c"][1:3] == [1, 2] and HAS_GATE and
       {k for t, k in state_rows(rows)} == {0}, (a[-1][1]["c"] if a else None, {k for t, k in state_rows(rows)}))


def sixd(st):
    """the Rytm's 6D messages in a run, in order: [(M, 'a' answer | 'r' refusal, decoded or the refusal's code)]"""
    out = []
    for c, m in st:
        if len(m) > 7 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x6d:
            out.append((c, "a", F.dec_state(m)))
        elif len(m) == 10 and m[4] == 0x2d and m[6] == 0x10 and m[7] == 0x6d:
            out.append((c, "r", m[8]))
    return out


def t_answerorder(e):
    """6D answers leave in order, each with the mode and gate as they are when it leaves; requests folded behind an owed answer
    or a waiting hello: the latest mode applied, one answer; a mode 1 never follows a mode 0 unless a 1 was taken between

    What each part catches: (a) the old answer length and order (a 29-byte answer fails it); (c) "0 then 4" is the part that
    bites the old fold (a state ask after a switch replaced it: the mode stays 1; it failed on the build before the fold
    rule). (b) checks the order of an owed answer behind a waiting hello; it has no positive control of its own (no build
    that sends the owed answer after a later one has been run against it), so a change to that order is covered by (b) only
    as far as its checks read, and by (c) for the fold."""
    gate_syms(e)
    c, cc = close(e, "fxg-ao", e.snap, e.clock, length=50)
    # (a) a state ask at tick n, OFF at n + 2, a state ask at n + 4: three answers in order, stopped and playing
    p = e.run("fxg-ao-play", 60, [(10, "press", "PLAY")], save=True, snap=c, start=cc)
    for how, snap, clock in (("stopped", c, cc), ("playing", p, cc + 60)):
        ev = [(20, "usb", F.STATE), (20 + 2 * TICK, "usb", F.OFF), (20 + 4 * TICK, "usb", F.STATE)]
        s, rows, st = F.run(e, f"fxg-ao-a-{how}", 120, ev, every=1, snap=snap, start=clock)
        x = sixd(st)
        print(f"    (a) {how}: {[(t, k, (v['mode'], v['gate'], v['n'], v['c'][1]) if k == 'a' else v) for t, k, v in x]}")
        ok = len(x) == 3 and all(k == "a" and v["n"] == STATE_N for _, k, v in x)
        ck(f"answerorder (a) {how}: three 47-byte answers on 6D and nothing else", ok, [(k, v if k == "r" else v["n"]) for _, k, v in x])
        if ok:
            (t1, _, a1), (t2, _, a2), (t3, _, a3) = x
            ck(f"answerorder (a) {how}: the ask answered within a tick: mode 1, gate 1", t1 <= 20 + TICK + 2 and
               (a1["mode"], a1["gate"]) == (1, 1), (t1, a1["mode"], a1["gate"]))
            ck(f"answerorder (a) {how}: the OFF answered within a tick: mode 0, gate {OPEN_GATE} (1 only if the gate has not "
               "opened yet), offs +1", t2 <= 20 + 3 * TICK + 2 and a2["mode"] == 0 and a2["gate"] in (OPEN_GATE, 1) and
               a2["c"][1] == a1["c"][1] + 1, (t2, a2["mode"], a2["gate"], a1["c"][1], a2["c"][1]))
            ck(f"answerorder (a) {how}: the second ask answered within a tick: mode 0, gate {OPEN_GATE}", t3 <= 20 + 5 * TICK + 2 and
               (a3["mode"], a3["gate"]) == (0, OPEN_GATE), (t3, a3["mode"], a3["gate"]))
    # (b) behind a waiting hello: stock dumps fill the ring, a re-hello waits; 4, 0, 4 meanwhile: the hello, then one answer
    ev = [(5 + 0.5 * k, "usb", W.DUMP_REQ) for k in range(AO_DUMPS)] + [(10, "usb", F.REHELLO), (20, "usb", F.STATE),
                                                                         (20 + 2 * TICK, "usb", F.OFF), (20 + 4 * TICK, "usb", F.STATE)]
    s, rows, st = F.run(e, "fxg-ao-b", 400, ev, peek=[F.TX_SYSEX], every=1, snap=c, start=cc)
    hs = [t for t, m in st if len(m) == 13 and m[4] == 0x35]
    x = sixd(st)
    held = [t for t, v in rows if v[0]]
    print(f"    (b) the dump flag stood {len(held)} status lines ({held[:1]}..{held[-1:]}); hellos at {hs}; 6D "
          f"{[(t, k, (v['mode'], v['gate']) if k == 'a' else v) for t, k, v in x]}; opens {gpeek(e, c, 'opens')} -> {gpeek(e, s, 'opens')}")
    ck("answerorder (b): the re-hello waited behind the dumps past the first request, and the dumps held the ring past the last "
       "one (so each request came while the hello or an answer waited)", hs and hs[0] > 20 and held and held[0] <= 20 and
       held[-1] >= 20 + 4 * TICK, (hs[:1], held[:1], held[-1:]))
    ck("answerorder (b): after the hello one 6D message: an answer with mode 0; nothing on 6D before it",
       hs and len(x) == 1 and x[0][1] == "a" and x[0][2]["mode"] == 0 and x[0][0] >= hs[0], [(t, k) for t, k, v in x])
    modes = [v["mode"] for t, k, v in x if k == "a"]
    ck("answerorder (b): no answer with mode 1 after one with mode 0", all(not (a == 0 and b == 1) for i, a in enumerate(modes)
       for b in modes[i + 1:]), modes)
    o0, o1 = gpeek(e, c, "opens"), gpeek(e, s, "opens")
    ck("answerorder (b): the gate opened once (opens +1), open at the end", o0 is not None and o1 == o0 + 1 and
       gpeek(e, s, "state") == OPEN_GATE, (o0, o1, gpeek(e, s, "state")))
    # (c) two requests in one tick (one USB message carries both): one answer, mode 0, either order
    for what, msg in (("0 then 4", F.OFF + F.STATE), ("4 then 0", F.STATE + F.OFF)):
        s, rows, st = F.run(e, f"fxg-ao-c-{what.replace(' ', '')}", 100, [(20, "usb", msg)], every=1, snap=c, start=cc)
        x = sixd(st)
        print(f"    (c) {what} in one tick: {[(t, k, (v['mode'], v['gate'], v['c'][1]) if k == 'a' else v) for t, k, v in x]}")
        ck(f"answerorder (c) {what} in one tick: one answer, mode 0 (offs +1), the gate open", len(x) == 1 and x[0][1] == "a" and
           x[0][2]["mode"] == 0 and x[0][2]["c"][1] == F.fx_peek(e, c, "offs") + 1 and gpeek(e, s, "state") == OPEN_GATE,
           ([(k, v if k == "r" else (v["mode"], v["c"][1])) for t, k, v in x], gpeek(e, s, "state")))
    # (d) a re-sent OFF does not restart the flush: OFF at t, t + 1 s, t + 2 s, t + 3 s against one OFF at t, each run from the
    # closed snapshot: every answer mode 0, opens +1, the gate open again at the same block; then a 0 on the open gate (at
    # 1200 M) starts no flush
    t, dl = 20, 1400
    pk = [state_word(e), S.BLOCKS, run_word(e)]
    _, r1, _ = F.run(e, "fxg-ao-d1", dl, [(t, "usb", F.OFF)], peek=pk, every=1, snap=c, start=cc)
    s, r4, st = F.run(e, "fxg-ao-d4", dl, [(t + 200 * k, "usb", F.OFF) for k in range(4)] + [(1200, "usb", F.OFF)], peek=pk, every=1,
                      snap=c, start=cc)
    o1, o4 = [next((m for m, k in state_rows(r) if m > t + TICK + 2 and k == 0), None) for r in (r1, r4)]
    n1, n4 = flush_len(r1, 0, 1, 2), flush_len(r4, 0, 1, 2)
    x = sixd(st)
    print(f"    (d) one OFF: open at {o1} M, fxg.run {n1}; four OFFs and one on the open gate: open at {o4} M, fxg.run {n4}; 6D "
          f"{[(m, k, (v['mode'], v['gate']) if k == 'a' else v) for m, k, v in x]}; opens {gpeek(e, c, 'opens')} -> {gpeek(e, s, 'opens')}")
    ck("answerorder (d): five OFFs, five answers, each mode 0, nothing else on 6D", len(x) == 5 and
       all(k == "a" and v["mode"] == 0 for _, k, v in x), [(k, v if k == "r" else v["mode"]) for _, k, v in x])
    ck("answerorder (d): opens +1 only (the OFFs after the first restart nothing)", gpeek(e, c, "opens") is not None and
       gpeek(e, s, "opens") == gpeek(e, c, "opens") + 1, (gpeek(e, c, "opens"), gpeek(e, s, "opens")))
    ck("answerorder (d): one flush of FXG_FLUSH_MIN .. 2 x FXG_FLUSH_MIN blocks from the first OFF, ending at the same block as "
       "with one OFF (fxg.run equal, the gate open in the same status line)", n1 is not None and n4 is not None and
       FXG_FLUSH_MIN <= n4[0] <= 2 * FXG_FLUSH_MIN and n1[0] == n4[0] and o1 is not None and o1 == o4, (n1, n4, o1, o4))
    ck("answerorder (d): a 0 on the open gate starts no flush (open in every status line from the opening on)", o4 is not None and
       o4 < 1200 and {k for m, k in state_rows(r4) if m >= o4} == {0}, (o4, {k for m, k in state_rows(r4) if o4 and m >= o4}))
    # (e) a state ask in the self-clear's tick: a first run with the host silent finds the unasked answer; then a 4 at points
    # across the 10 M (a tick) before it. Every run: no 6D answer with mode 1 after one with mode 0. The window in which a 4
    # meets the clear is under 1 M wide and sits within the 2 M before the answer's line, where in that M depends on the UI
    # tick's phase in the base snapshot (on one base 0.1 .. 0.9 M met and 1.1 M did not): a quarter-M grid there, then
    # the rest of the tick as before
    s, rows, st = F.run(e, "fxg-ao-e", t + HOST_M + 60, [(t, "usb", F.STATE)], every=1, snap=c, start=cc)
    un = [m for m, k, v in sixd(st) if k == "a" and v["mode"] == 0]
    ck("answerorder (e): the host silent 10 s: the self-clear's unasked answer (mode 0) came", bool(un),
       [(m, k, v if k == "r" else v["mode"]) for m, k, v in sixd(st)])
    if un:
        cleared = 0
        for d in [0.25 * k for k in range(1, 8)] + list(range(3, TICK + 1, 2)):
            s, rows, st = F.run(e, f"fxg-ao-e{d}", un[0] + 60, [(t, "usb", F.STATE), (un[0] - d, "usb", F.STATE)], every=1, snap=c,
                                start=cc)
            x = sixd(st)
            modes = [v["mode"] for _, k, v in x if k == "a"]
            sc = lpeek(e, s, "silentclears")
            cleared += sc == 1 and modes[-1:] == [0]
            print(f"    (e) a 4 {d} M before the unasked answer's line: 6D {[(m, k, v['mode'] if k == 'a' else v) for m, k, v in x]}, "
                  f"silent clears {sc}")
            ck(f"answerorder (e) the 4 {d} M before it: no 6D answer with mode 1 after one with mode 0",
               all(not (a == 0 and b == 1) for i, a in enumerate(modes) for b in modes[i + 1:]), modes)
        ck("answerorder (e): in at least one of those runs the 4 met the clear (cleared, the last answer mode 0)", cleared >= 1, cleared)


AO_DUMPS = 24              # stock pattern dumps asked back to back in answerorder (b): the ring busy past the last request


def t_quiet(e):
    """mode 2, PLAY, the link back with a host that says nothing: the quiet clears the mode while playing (counters 4 and 11
    +1), the reports stop, the gate stays open (no flush). Mode 1: the self-clear comes first (10 s after the ON, before the
    quiet), counted once, the flush follows and the Rytm's FX sound again"""
    gate_syms(e)
    (_, stop, sc), _ = S.level_states(e, "A")
    cut, n = 100, 194
    back = cut + n
    # mode 2 (report only): the quiet's own clear
    m2, c2 = e.run("fxg-quiet-m2", 50, [(ON_AT, "usb", mode_msg(2))], save=True, snap=stop, start=sc), sc + 50
    s, rows, st = F.run(e, "fxg-quiet-m2-run", back + 2250, [(10, "press", "PLAY")], peek=[state_word(e)], every=5, snap=m2,
                        start=c2, extra=gone(c2, cut, back), host=False)
    rp = F.reports(st)
    hs = [c for c, m in st if len(m) > 4 and m[4] == 0x35]
    up = next((c for c in hs if c >= back), None)
    seen = {k for _, k in state_rows(rows)}
    print(f"    mode 2: the link back at {back}, hello at {up}; {len(rp)} reports, the last at {rp[-1][0] if rp else None}; the gate {seen}")
    ck("quiet mode 2: taken (stopped), and reporting on the link that came back until the quiet", F.fx_peek(e, m2, "mode") == 2 and
       up is not None and any(up <= c < up + 150 * TICK for c, r in rp), (F.fx_peek(e, m2, "mode"), up, [c for c, r in rp][:3]))
    ck("quiet mode 2: the quiet clears it while playing: the mode 0, counter 4 +1, counter 11 +1",
       F.fx_peek(e, s, "mode") == 0 and F.fx_peek(e, s, "qclears") == F.fx_peek(e, m2, "qclears") + 1 and
       gpeek(e, s, "qplay") == (gpeek(e, m2, "qplay") or 0) + 1,
       (F.fx_peek(e, s, "mode"), F.fx_peek(e, s, "qclears"), gpeek(e, s, "qplay")))
    last = rp[-1][0] if rp else 0
    ck("quiet mode 2: the reports stop with the quiet (none after 10 s + 2 ticks on the new link, the last after 7.5 s of it)",
       rp and up is not None and up + 150 * TICK <= last <= up + 200 * TICK + 2 * TICK, (up, last))
    ck("quiet mode 2: the gate open in every status line (no close, no flush)", seen == {0}, seen)
    # mode 1: the self-clear counts from the ON and comes before the quiet
    c, cc = close(e, "fxg-quiet", stop, sc, length=50)
    t_on = ON_AT - 50
    length = back + 2250 + 700
    s, rows, data, st = flush_run(e, "fxg-quiet-run", c, cc, length, [(10, "press", "PLAY")], extra=gone(cc, cut, back), host=False)
    fl = span(rows, 0, 2)
    print(f"    mode 1: the flush {fl} M (the ON at {t_on}, the link back at {back}); fxl dropclears {lpeek(e, s, 'dropclears')}, "
          f"silentclears {lpeek(e, s, 'silentclears')}")
    ck("quiet mode 1: the mode cleared once: counter 4 +1 and counter 11 +1 (the self-clear; the quiet after it finds mode 0 "
       "and counts nothing), one self-clear in fxl", F.fx_peek(e, s, "mode") == 0 and F.fx_peek(e, s, "qclears") == 1 and
       gpeek(e, s, "qplay") == 1 and (lpeek(e, s, "dropclears") or 0) + (lpeek(e, s, "silentclears") or 0) == 1,
       (F.fx_peek(e, s, "mode"), F.fx_peek(e, s, "qclears"), gpeek(e, s, "qplay"), lpeek(e, s, "dropclears"), lpeek(e, s, "silentclears")))
    ck("quiet mode 1: the flush began 10 s (+ a tick) after the ON, before the quiet (10 s after the link came back)",
       fl is not None and t_on + HOST_M - 20 <= fl[0] <= t_on + HOST_M + TICK + 2 and fl[0] < back + HOST_M, (fl, t_on, back))
    if fl:
        check_flush(e, "quiet", rows, data, fl[0])
    nz = nonzero(data, (14, 15), int((length - 200) * FR_M))
    ck("quiet mode 1: the Rytm's FX sound again at the end (14/15 not 0, project A sending)", all(nz.values()), nz)


def t_drop(e):
    """a 3 s port drop while closed: the gate stays closed, every audio block runs, the self-clear's count runs on through
    the drop; after a re-hello and a state ask still closed, the ask feeding the count again"""
    gate_syms(e)
    c, cc = close(e, "fxg-drop", e.snap, e.clock, length=50)
    t_on = -50                 # the ON's M from the closed snapshot: close() from the base runs CST_ON_AT + 50 M, the ON at CST_ON_AT
    cut, n = 100, 600
    back = cut + n
    ask = back + 120
    ev = [(back + 30, "usb", F.REHELLO), (ask, "usb", F.STATE)]
    s, rows, st = F.run(e, "fxg-drop-run", back + 200, ev, peek=[state_word(e), S.BLOCKS, fxl_word(e, "silent")], snap=c, start=cc,
                        extra=gone(cc, cut, back))
    seen = {k for _, k in state_rows(rows)}
    ck("drop: closed in every status line, through the drop and after", seen == {1}, seen)
    nb = blocks_between(rows, 1, rows[0][0], rows[-1][0]) if rows else None
    want = (rows[-1][0] - rows[0][0]) / BLOCK_M if rows else 0
    ck("drop: every audio block ran (the block counter moved 1500 a second)", nb is not None and abs(nb - want) <= 3, (nb, round(want)))
    a = F.answers6d(st)
    ck("drop: after the re-hello the state says mode 1, gate 1", a and a[-1][1]["mode"] == 1 and a[-1][1]["gate"] == 1,
       [(x["mode"], x["gate"]) for c, x in a])
    has = lpeek(e, s, "silent") is not None
    at_back = next((v[2] for t, v in rows if t >= back), None) if has else None
    w = next(((t - t_on) / TICK for t, v in rows if t >= back), None)
    print(f"    fxl.silent when the link came back {at_back} (ticks since the ON: {w}); at the end {lpeek(e, s, 'silent')}")
    ck("drop: the self-clear's count ran on through the drop (fxl.silent when the link came back: the ticks since the ON, +-3)",
       at_back is not None and w is not None and abs(at_back - w) <= 3, (at_back, w))
    end = lpeek(e, s, "silent")
    ck("drop: the state ask after the re-hello fed it (fxl.silent at the end: the ticks since that ask, +-2)", end is not None and
       abs(end - (back + 200 - ask) / TICK) <= 2, (end, (back + 200 - ask) / TICK))

# ---------------------------------------------------------------------------------------------------- the self-clear


FXL = dict(req=0, reqn=4, silent=8, dropclears=12, silentclears=16)   # rui.c `fxl` (the self-clear; a _Static_assert pins it)
FXG_HOST_TICKS = 200       # UI ticks with no FX request before mode 1 clears itself (10 s)
HOST_M = FXG_HOST_TICKS * TICK
KEEP = bytes.fromhex("f07d52543c01f7")       # the host's keepalive (3C 01)
OTHER = bytes.fromhex("f07d52545a017ff7")    # a host command 0026 does not know (answered 2D 10 7F 01): no FX request
# M after the last FX request: the Rytm's FX back at the latest (the flush settled at its minimum: 12.1 s; ended by its cap:
# 14.1 s), and never before 11.95 s
SETTLED_M, CAPPED_M, EARLY_M = 2420, 2820, 2390


def lpeek(e, snap, field):
    """an fxl field (32-bit) in a snapshot; None without the self-clear"""
    a = elek_sym(e, "rytm-0026-remote-ui:fxl")
    return None if a is None else U.Emu.u32(e, snap, a + FXL[field])


def fxl_word(e, field):
    """an fxl field's address for a status-line peek; without fxl the block counter's (read it only when lpeek is not None)"""
    a = elek_sym(e, "rytm-0026-remote-ui:fxl")
    return a + FXL[field] if a is not None else S.BLOCKS


def clear_run(e, name, snap, clock, length, ev, extra=(), host=True, every=1):
    """a run with status lines: fxg's first word, the mode, fxl.silent, the block counter -> (end, rows, stamped)"""
    fxo = F.fxo_at(e)
    return F.run(e, name, length, ev, peek=[state_word(e), fxo + F.FXO["mode"], fxl_word(e, "silent"), S.BLOCKS], every=every,
                 snap=snap, start=clock, extra=extra, host=host)


def clear_times(rows, t0):
    """clear_run's rows after the last FX request at t0 (M) -> (the last M the gate read 1 with the mode 1 before the mode
    read 0, the first M the mode read 0, the first M the gate read 2, the first M after that it read 0); None: never"""
    st = state_rows(rows)
    m0 = next((c for c, v in rows if c > t0 and v[1] == 0), None)
    held = [c for (c, v), (_, k) in zip(rows, st) if c > t0 and k == 1 and v[1] == 1 and (m0 is None or c < m0)]
    g2 = next((c for c, k in st if c > t0 and k == 2), None)
    g0 = next((c for c, k in st if g2 is not None and c > g2 and k == 0), None)
    return (held[-1] if held else None), m0, g2, g0


def check_clear(e, name, rows, t0, c0, s, cause, play=False):
    """the self-clear after the last FX request at t0 (M; from the snapshot c0 to s): closed with mode 1 to 9.9 s, mode 0
    and the flush by 10 s + a tick, the Rytm's FX back (the gate open) by 12.1 s (14.1 s when the flush ran to its cap) and
    not before 11.95 s; counted once (counter 4, counter 11 when playing, fxl.dropclears or fxl.silentclears; cause None:
    either) -> the M the gate opened, or None"""
    held, m0, g2, g0 = clear_times(rows, t0)
    print(f"    {name}: closed with mode 1 to {held}, the mode 0 at {m0}, flushing at {g2}, open at {g0} M "
          f"(the last FX request at {t0} M)")
    ck(f"{name}: closed with mode 1 until 9.9 s after the last FX request", held is not None and held >= t0 + HOST_M - 20 and
       (m0 is None or m0 >= t0 + HOST_M - 20), (held, m0))
    ck(f"{name}: the mode 0 and the gate flushing by 10 s + a tick after it", m0 is not None and g2 is not None and
       m0 <= t0 + HOST_M + TICK + 2 and g2 <= t0 + HOST_M + TICK + 2, (m0, g2))
    capped = (gpeek(e, s, "capped") or 0) - (gpeek(e, c0, "capped") or 0)
    late = t0 + (CAPPED_M if capped else SETTLED_M)
    ck(f"{name}: the Rytm's FX back (the gate open) by {late - t0} M after it (the flush {'capped' if capped else 'settled'}), "
       f"not before {EARLY_M} M", g0 is not None and t0 + EARLY_M <= g0 <= late, (g0, t0))
    q = F.fx_peek(e, s, "qclears") - F.fx_peek(e, c0, "qclears")
    qp = (gpeek(e, s, "qplay") or 0) - (gpeek(e, c0, "qplay") or 0)
    dc, sc = lpeek(e, s, "dropclears"), lpeek(e, s, "silentclears")
    want = [(1, 0)] if cause == "drop" else [(0, 1)] if cause == "silent" else [(1, 0), (0, 1)]
    ck(f"{name}: counted once: counter 4 +1, counter 11 +{int(play)}, fxl {cause or 'drop or silent'} clears 1", q == 1 and
       qp == int(play) and (dc, sc) in want, (q, qp, dc, sc))
    return g0


def gone(cc, a, b):
    return ["--usb-host-gone", f"{cc + a}M:{cc + b}M"]


def t_dropclear(e):
    """the port down with mode 1: the self-clear's count runs through the drop (closed to 9.9 s after the last FX request,
    the mode 0 and the flush by 10 s + a tick, the Rytm's FX back by 12.1 s / 14.1 s, not before 11.95 s); a flapping port
    (3 s down, 2 s up) clears at 10 s too; the control: a state ask every 2 s across short drops keeps it closed 30 s"""
    gate_syms(e)
    c, cc = close(e, "fxg-dc", e.snap, e.clock, length=50)
    t0 = 5
    length = t0 + CAPPED_M + 100
    s, rows, st = clear_run(e, "fxg-dc-down", c, cc, length, [(t0, "usb", F.STATE)], extra=gone(cc, 20, length + 10))
    check_clear(e, "dropclear", rows, t0, c, s, "drop")
    ex = [x for k in range(6) for x in gone(cc, 20 + 1000 * k, 620 + 1000 * k)]
    s, rows, st = clear_run(e, "fxg-dc-flap", c, cc, t0 + SETTLED_M + 100, [(t0, "usb", F.STATE)], extra=ex)
    held, m0, g2, g0 = clear_times(rows, t0)
    print(f"    flapping: closed with mode 1 to {held}, the mode 0 at {m0}, flushing at {g2}, open at {g0} M")
    ck("dropclear flapping (3 s down, 2 s up, no FX request): closed to 9.9 s, the mode 0 and the flush by 10 s + a tick, "
       "counted once", held is not None and held >= t0 + HOST_M - 20 and m0 is not None and m0 <= t0 + HOST_M + TICK + 2 and
       g2 is not None and F.fx_peek(e, s, "qclears") == F.fx_peek(e, c, "qclears") + 1 and
       (lpeek(e, s, "dropclears") or 0) + (lpeek(e, s, "silentclears") or 0) == 1, (held, m0, g2, lpeek(e, s, "dropclears")))
    ex = [x for k in range(10) for x in gone(cc, 100 + 600 * k, 300 + 600 * k)]
    s, rows, st = clear_run(e, "fxg-dc-fed", c, cc, 6000, F.feed(t0, 6000), extra=ex, every=10)
    seen = {k for _, k in state_rows(rows)}
    ck("dropclear control: a state ask every 2 s across 1 s drops (every 3 s; the asks in a drop are lost): closed with mode 1 "
       "for 30 s, no clear", seen == {1} and F.fx_peek(e, s, "mode") == 1 and lpeek(e, s, "dropclears") == 0 and
       lpeek(e, s, "silentclears") == 0, (seen, F.fx_peek(e, s, "mode"), lpeek(e, s, "dropclears"), lpeek(e, s, "silentclears")))


def t_silentclear(e):
    """the port up, the host spoke, mode 1, then no FX request: the mode 0 at 10 s + a tick, stopped and playing (counter 11
    when playing), the unasked 2D 01 6D with mode 0, the flush, the Rytm's FX back; after it the host's ask answers mode 0
    and a 1 (stopped) closes again. The feed: a keepalive every 250 ms and another host command every 1 s do not keep it
    closed, a state ask at 9.9 s does. Controls: a state ask every 2 s keeps it closed 60 s; mode 0 and mode 2, silent
    30 s: no clear"""
    gate_syms(e)
    c, cc = close(e, "fxg-sc", e.snap, e.clock, length=50)
    t0 = 20
    for how, pre in (("stopped", []), ("playing", [(5, "press", "PLAY")])):
        ev = pre + [(t0, "usb", F.STATE)]
        back = t0 + CAPPED_M + 50
        if how == "stopped":
            ev += [(back, "usb", F.STATE), (back + 50, "usb", F.ON), (back + 100, "usb", F.STATE)]
        s, rows, st = clear_run(e, f"fxg-sc-{how}", c, cc, back + 150, ev)
        check_clear(e, f"silentclear {how}", rows, t0, c, s, "silent", play=how == "playing")
        x = [(t, k, v) for t, k, v in sixd(st) if t > t0 + TICK + 2 and t < back]
        print(f"    {how}: 6D after the ask's answer, before the host's next: {[(t, k, (v['mode'], v['gate']) if k == 'a' else v) for t, k, v in x]}")
        ck(f"silentclear {how}: the unasked 2D 01 6D at the clear, mode 0, the gate 1 or 2, and nothing else on 6D",
           len(x) == 1 and x[0][1] == "a" and x[0][2]["mode"] == 0 and x[0][2]["gate"] in (1, 2) and
           t0 + HOST_M - 20 <= x[0][0] <= t0 + HOST_M + TICK + 2, [(t, k, v if k == "r" else (v["mode"], v["gate"])) for t, k, v in x])
        if how == "stopped":
            y = [(t, v) for t, k, v in sixd(st) if k == "a" and t >= back]
            ck("silentclear: after the clear the host's ask answers mode 0, its 1 (stopped) is taken and closes again",
               len(y) == 3 and y[0][1]["mode"] == 0 and y[1][1]["mode"] == 1 and (y[2][1]["mode"], y[2][1]["gate"]) == (1, 1) and
               gpeek(e, s, "state") == 1, [(t, v["mode"], v["gate"]) for t, v in y])
    # the feed: other host messages flowing, none an FX request; malformed 6D requests (a mode 3, three bytes) are none either
    end = t0 + HOST_M + 200
    ev = [(t0, "usb", F.STATE)] + [(t, "usb", KEEP) for t in range(t0 + 50, end, 50)] + \
         [(t, "usb", OTHER) for t in range(t0 + 25, end, 200)] + [(t, "usb", F.op(3)) for t in range(t0 + 75, end, 200)] + \
         [(t, "usb", F.op(0, 0)) for t in range(t0 + 125, end, 200)]
    s, rows, st = clear_run(e, "fxg-sc-other", c, cc, end, ev)
    held, m0, g2, g0 = clear_times(rows, t0)
    print(f"    a keepalive every 250 ms, another command, a 6D 03 and a 6D 00 00 every 1 s: closed to {held}, the mode 0 at {m0}, "
          f"flushing at {g2}")
    ck("silentclear feed: a keepalive every 250 ms, another host command and two malformed 6D requests (5A 01 6D 03, "
       "5A 01 6D 00 00) every 1 s do not keep it closed (the mode 0 by 10 s + a tick, a silent clear)", held is not None and
       held >= t0 + HOST_M - 20 and m0 is not None and m0 <= t0 + HOST_M + TICK + 2 and lpeek(e, s, "silentclears") == 1,
       (held, m0, lpeek(e, s, "silentclears")))
    # a refused request feeds it: playing, a 1 every 2 s (refused while playing, 2D 01 10 6D 02) keeps it closed 12 s
    ons = list(range(t0, t0 + 2400, F.FEED))
    ev = [(5, "press", "PLAY")] + [(t, "usb", F.ON) for t in ons]
    s, rows, st = clear_run(e, "fxg-sc-refused", c, cc, t0 + 2400, ev, every=5)
    seen, rf = {k for _, k in state_rows(rows)}, F.refusals6d(st)
    print(f"    playing, a 1 every 2 s: the gate's states {seen}, the mode {F.fx_peek(e, s, 'mode')}, refusals {rf}")
    ck("silentclear feed: playing, a 1 every 2 s, each refused, keeps it closed 12 s (the mode 1, no clear)", seen == {1} and
       F.fx_peek(e, s, "mode") == 1 and lpeek(e, s, "silentclears") == 0 and len(rf) == len(ons) and set(rf) == {2},
       (seen, F.fx_peek(e, s, "mode"), lpeek(e, s, "silentclears"), rf))
    s, rows, st = clear_run(e, "fxg-sc-ask", c, cc, t0 + 2400, [(t0, "usb", F.STATE), (t0 + HOST_M - 20, "usb", F.STATE)], every=5)
    seen = {k for _, k in state_rows(rows)}
    ck("silentclear feed: a state ask at 9.9 s keeps it closed (to 12 s: closed, the mode 1, no clear)", seen == {1} and
       F.fx_peek(e, s, "mode") == 1 and lpeek(e, s, "silentclears") == 0, (seen, F.fx_peek(e, s, "mode"), lpeek(e, s, "silentclears")))
    # controls
    s, rows, st = clear_run(e, "fxg-sc-fed", c, cc, 12000, F.feed(t0, 12000), every=50)
    seen = {k for _, k in state_rows(rows)}
    ck("silentclear control: a state ask every 2 s keeps it closed 60 s (the mode 1, no clear)", seen == {1} and
       F.fx_peek(e, s, "mode") == 1 and lpeek(e, s, "silentclears") == 0 and lpeek(e, s, "dropclears") == 0,
       (seen, F.fx_peek(e, s, "mode"), lpeek(e, s, "silentclears")))
    for m in (0, 2):
        s, rows, st = clear_run(e, f"fxg-sc-mode{m}", e.snap, e.clock, F.CST_ON_AT + 6000, [(F.CST_ON_AT, "usb", mode_msg(m))], every=50)
        x = sixd(st)
        seen = {k for _, k in state_rows(rows)}
        ck(f"silentclear control: mode {m}, silent 30 s: no clear (the mode {m}, counter 4 0, one 6D message: the answer, the "
           "gate open throughout)", F.fx_peek(e, s, "mode") == m and F.fx_peek(e, s, "qclears") == 0 and len(x) == 1 and
           seen == {0} and lpeek(e, s, "silentclears") == 0, (F.fx_peek(e, s, "mode"), F.fx_peek(e, s, "qclears"), len(x), seen,
                                                              lpeek(e, s, "silentclears")))


def t_projload(e):
    """a project load and a kit load while closed keep the gate closed; OFF then: the returns 0 through the flush. The host
    asks for the state every 2 s through both loads (F.feed), as a live host does: CREATE NEW alone holds the gate closed
    about 23 s, past the self-clear's 10 s"""
    import pj_emu as PJ
    import pm_emu as PM
    gate_syms(e)
    card = os.path.join(e.tmp, "fxg-load.img")
    subprocess.run(["cp", "-c", e.card, card], check=True)
    snap, clock = ring(e, "fxg-load", card)
    c, cc = close(e, "fxg-load", snap, clock, card=card, length=50)
    pr, t = PJ.presses(PJ.seq("createnew"), cc + 10)
    s1 = e.run("fxg-load-proj", t - cc + 100, F.feed(10, t - cc + 100), save=True, snap=c, start=cc, card=card, extra=pr)
    ck("projload: CREATE NEW while closed: the mode and the gate kept (1, 1)", F.fx_peek(e, s1, "mode") == 1 and
       gpeek(e, s1, "state") == 1, (F.fx_peek(e, s1, "mode"), gpeek(e, s1, "state")))
    c1 = t + 100
    mev, t2 = PM.kit_menu_load(10)
    ev = [(x[0], x[1], x[2] + (":%dM" % x[3] if len(x) > 3 else "")) for x in mev]
    s2 = e.run("fxg-load-kit", t2 + 100, sorted(ev + F.feed(5, t2 + 100), key=lambda x: x[0]), save=True, snap=s1, start=c1, card=card)
    ck("projload: LOAD KIT while closed: the mode and the gate kept (1, 1)", F.fx_peek(e, s2, "mode") == 1 and
       gpeek(e, s2, "state") == 1, (F.fx_peek(e, s2, "mode"), gpeek(e, s2, "state")))
    s, rows, data, st = flush_run(e, "fxg-load-off", s2, c1 + t2 + 100, 900, [(ON_AT, "usb", F.OFF)], card=card)
    check_flush(e, "projload", rows, data, ON_AT)


def t_fxin(e):
    """0030's FX-in on: with the gate closed Overbridge IN 10/11 carry nothing"""
    gate_syms(e)
    snap, clock = ring(e, "fxg-fxin")
    burn = ["--poke", f"{S.fxin_word():x}=46584931"]   # 'FXI1'
    res = {}
    for m in ("off", "on"):
        usb = os.path.join(e.tmp, f"fxg-fxin-{m}.wav")
        ev = [(ON_AT, "usb", F.ON)] if m == "on" else []
        e.run(f"fxg-fxin-{m}", 200, ev, snap=snap, start=clock, extra=burn + ["--usb-wav", usb])
        d = S.wav_data(usb)
        n = len(d) // (2 * 12)
        f0 = int((ON_AT + 2 * TICK) * FR_M)
        res[m] = [sum(1 for i in range(f0, n) if d[2 * (12 * i + c):2 * (12 * i + c) + 2] != b"\0\0") for c in (10, 11)]
    print(f"    Overbridge IN 10/11 nonzero words: off {res['off']}, mode 1 {res['on']}")
    ck("fxin: the control: FX-in on, the gate open: 10/11 carry the tail", all(res["off"]), res["off"])
    ck("fxin: the gate closed: 10/11 carry nothing", not any(res["on"]), res["on"])


def t_sfxhook(e):
    """(control) 0025's hook after the normal stage site runs once every audio block, open and in mode 1"""
    for m, ev in (("open", []), ("mode 1", [(F.CST_ON_AT, "usb", F.ON)])):
        s = e.run(f"fxg-sfx-{m.replace(' ', '')}", 350, ev, save=True, count=[SFX_HOOK])
        n = U.Emu.u32(e, s, S.BLOCKS) - U.Emu.u32(e, e.snap, S.BLOCKS)
        print(f"    {m}: {e.counts.get(SFX_HOOK, 0)} visits of {SFX_HOOK:#x} in {n} blocks")
        if ev:
            ck("sfxhook mode 1: the mode taken", F.fx_peek(e, s, "mode") == 1, F.fx_peek(e, s, "mode"))
        ck(f"sfxhook {m}: 0025's hook runs every audio block", n > 2500 and abs(e.counts.get(SFX_HOOK, 0) - n) <= 1, (e.counts.get(SFX_HOOK), n))


# ---------------------------------------------------------------------------------------------------- the cost


def fast_k(e, s):
    """the instructions of the two fast paths, read from the build: fxg_pre's up to its first jmp, fxg_stage's likewise"""
    k = 0
    for n in ("fxg_pre", "fxg_stage"):
        code = e.peek(e.snap, s[n], 0x40)
        path = os.path.join(e.tmp, f"fxg-k-{n}.bin")
        open(path, "wb").write(code)
        r = subprocess.run(["m68k-elf-objdump", "-D", "-b", "binary", "-m", "m68k:cfv4e", f"--adjust-vma={s[n]:#x}", path],
                           capture_output=True, text=True)
        ins = re.findall(r"^\s*[0-9a-f]+:\t[0-9a-f ]+\t(\S+)", r.stdout, re.M)
        j = next((i for i, x in enumerate(ins) if x.startswith("jmp")), None)
        if j is None:
            return None
        k += j + 1
    return k


NOFILL = "imiss=0,imiss_seq=0,dmiss=0,wb=0"   # the timing model with no line fills (DTEMU_TIMING_PARAMS): instructions only
FL_W = S.COST_W - 40       # the flush window: with its pre-run (FL_PRE) it ends inside a flush of FXG_FLUSH_MIN blocks
FL_PRE = 25                # M: the OFF at ON_AT, the UI's tick, the interrupt's first flush block
# us a block: a flush block over the open gate. Measured with the zeroing loop +3.76..+4.53 us in the five windows, nearly
# all of it line fills of the gate's code (not cache-locked; the no-fill model gives about +1 us). It occurs only during
# a flush, 2 to 4 s after an opening, never in steady state. A movem.l zeroing was slower (+4.69..+5.49 us: longer code)
FL_BAR = 5.0


def t_cost(e):
    """Bar 1: open (mode 0, mode 2) = FXG_BASE + K; Bar 2: closed at least 120 us a block under it; a flush block"""
    why = F.timing_missing()
    if why:
        raise S.NoTiming(why)
    shim = S.cost_shim(e)
    s = gate_syms(e)
    base = os.environ.get("FXG_BASE")
    ck("cost: FXG_BASE names the build before the gate (its base made)", bool(base), "set FXG_BASE=TAG")
    k = fast_k(e, s) if s else None
    print(f"    K, the two fast paths' instructions: {k}")
    # the bound is the plan's cost (the fast paths add at most 9 instructions a block), not one encoding: ColdFire has
    # no or.b, and with want and state adjacent `tst.w fxg; bne; jmp` + `tst.b fxg+1; bne; jmp` is 6
    ck("cost: K read from the build (both fast paths end in a jmp), at most 9", k is not None and k <= 9, k)
    os.makedirs(os.path.join(U.ROOT, "build", "suites"), exist_ok=True)
    log = open(os.path.join(U.ROOT, "build", "suites", f"fxg-cost-{e.tag}.log"), "w")

    def win(x, name, snap, c, evs=(), fn=S.ISR, end=S.ISR_END, length=S.COST_W, params=None):
        old = os.environ.get("DTEMU_TIMING_PARAMS")
        if params:
            os.environ["DTEMU_TIMING_PARAMS"] = params
        try:
            r = S.trun(x, shim, f"fxg-cost-{x.tag}-{name.replace(' ', '-')}", length, evs, fn=fn, end=end,
                       snap=snap, start=c, save=True, count=[PRE_BLOCK, FX_GEN])
        finally:
            if params:
                if old is None:
                    os.environ.pop("DTEMU_TIMING_PARAMS", None)
                else:
                    os.environ["DTEMU_TIMING_PARAMS"] = old
        r["visits"] = (x.counts.get(PRE_BLOCK, 0), x.counts.get(FX_GEN, 0))
        r["state"] = gpeek(x, r["snap"], "state") if r.get("snap") and x is e else None
        line = f"{x.tag} {name}: {r.get('ins')} instr a call, {r.get('us')} us a call, busy {r.get('busy', 0):.2f} %, visits {r['visits']}, gate {r['state']}"
        print("    " + line)
        log.write(line + "\n")
        log.flush()
        return r

    levels = {}

    def states(x, on=None):
        """idle stop, A stop / play / play with a delay word changing every tick, B stop / play: [(name, snapshot, clock,
        the window's events)]. The switch (on: the mode's message; None: no message) is in a pre-run before every window,
        never inside one, and every build and mode gets the same pre-runs: idle 200 M from the base (the message at
        F.CST_ON_AT, after the port-up hello), stopped 30 M (the message at ON_AT), playing 150 M (the message at ON_AT,
        PLAY at 50 M)."""
        msg = (lambda at: [(at, "usb", F.op(on))]) if on is not None else (lambda at: [])
        tag = "x" if on is None else on

        def pre(name, snap, c, length, ev):
            return x.run(f"fxg-cost-pre-{name}-{tag}", length, ev, save=True, snap=snap, start=c), c + length
        sn, c = pre("idle", x.snap, x.clock, 200, msg(F.CST_ON_AT))
        out = [("idle stop", sn, c, [])]
        for proj in ("A", "B"):
            if (x.tag, proj) not in levels:
                levels[(x.tag, proj)] = S.level_states(x, proj)[0][1:]
            stop, sc = levels[(x.tag, proj)]
            s1, c1 = pre(f"{proj}-stop", stop, sc, 30, msg(ON_AT))
            s2, c2 = pre(f"{proj}-play", stop, sc, 150, msg(ON_AT) + [(50, "press", "PLAY")])
            out += [(f"{proj} stop", s1, c1, []), (f"{proj} play", s2, c2, [])]
            if proj == "A":
                out.append(("A play turning", s2, c2, F.turns(40)))
        return out
    names = ("idle stop", "A stop", "A play", "A play turning", "B stop", "B play")
    res, pres = {}, {}
    off = os.environ.get("FXG_OFF")
    ck("cost: FXG_OFF names the same sources built with fxgate=0 (the same layout: what the us bars compare with)", bool(off),
       "set FXG_OFF=TAG")
    if base:
        b = Emu(base)
        for name, snap, c, evs in states(b):
            res[("base", name)] = win(b, name + " base", snap, c, evs)
    if off:
        o = Emu(off)
        for name, snap, c, evs in states(o):
            res[("off", name)] = win(o, name + " flag-off", snap, c, evs)
            res[("off nofill", name)] = win(o, name + " flag-off, no fills", snap, c, evs, params=NOFILL)
    for m in (0, 2, 1):
        for name, snap, c, evs in states(e, None if m == 0 else m):
            pres[(m, name)] = (snap, c, evs)
            g = gpeek(e, snap, "state")
            ck(f"cost {name} mode {m}: the switch done before the window (fxg.state {1 if m == 1 else 0} at its start)",
               g == (1 if m == 1 else 0), g)
            res[(m, name)] = win(e, f"{name} mode {m}", snap, c, evs)
            if m == 0:
                res[("nofill", name)] = win(e, f"{name} mode 0, no fills", snap, c, evs, params=NOFILL)
    # Bar 1 (open): (i) instructions FXG_BASE's + K; (ii) us at most +1.0 against the same-layout flag-off build (the default
    # model: the wrappers' own line fills); (iii) at most +0.1 us against it with no line fills (the instructions alone);
    # (iv) the layout's drift (flag-off against FXG_BASE, no instruction changed) recorded, not judged
    for name in names:
        r0, r2, r1, rb = res[(0, name)], res[(2, name)], res[(1, name)], res.get(("base", name))
        ro, rof, r0f = res.get(("off", name)), res.get(("off nofill", name)), res.get(("nofill", name))
        for m, r in ((0, r0), (2, r2)):
            ck(f"cost {name}: mode {m}: the audio interrupt is FXG_BASE's + K instructions a call (+-{W.ISR_TOL})",
               rb and k is not None and None not in (r.get("ins"), rb.get("ins")) and abs(r["ins"] - rb["ins"] - k) <= W.ISR_TOL,
               (r.get("ins"), rb and rb.get("ins"), k))
            ck(f"cost {name}: mode {m}: at most +1.0 us a block against the same-layout flag-off build", ro and
               None not in (r.get("us"), ro.get("us")) and r["us"] - ro["us"] <= 1.0, (r.get("us"), ro and ro.get("us")))
        ck(f"cost {name}: mode 0, no line fills: at most +0.1 us a block against the flag-off build", r0f and rof and
           None not in (r0f.get("us"), rof.get("us")) and r0f["us"] - rof["us"] <= 0.1, (r0f and r0f.get("us"), rof and rof.get("us")))
        if ro and rb and None not in (ro.get("us"), rb.get("us")):
            d = ro["us"] - rb["us"]
            line = f"layout drift {name}: flag-off - FXG_BASE {d:+.2f} us a block ({ro.get('ins')} vs {rb.get('ins')} instr)" + \
                   (" NOTE: over 1.0 us (recorded, not judged)" if abs(d) > 1.0 else "")
            print("    " + line)
            log.write(line + "\n")
        ck(f"cost {name}: closed (mode 1): the pre-block and the FX block never entered", r1["visits"] == (0, 0) and r1["state"] == 1,
           (r1["visits"], r1["state"]))
        if name != "idle stop":
            ck(f"cost {name}: closed: at least 120 us a block under FXG_BASE", rb and None not in (r1.get("us"), rb.get("us")) and
               r1["us"] <= rb["us"] - 120, (r1.get("us"), rb and rb.get("us")))
    if s:
        for n in ("fxg_pre", "fxg_stage"):
            for m in (0, 1):
                snap, c, _ = pres[(m, "A stop")]
                r = win(e, f"{n} mode {m}", snap, c, fn=s[n], end=None)
                print(f"    {n}, A stop, mode {m}: {r.get('ins')} instructions, {r.get('us')} us a call")
    # the flush windows, A and B, stopped and playing: from the closed state the OFF in a pre-run (an opening is taken in
    # any transport state), the window wholly inside the flush (state 2 at both ends). Its reference is the same build
    # open (mode 0) from the same point: the same pre-run with a state ask in the OFF's place, the same window and events.
    # A flush block may cost at most FL_BAR us over it in every window; FXG_BASE's is printed only.
    for name in names[1:]:
        fl = {}
        for m in (1, 0):
            c, cc, evs = pres[(m, name)]
            f = e.run(f"fxg-cost-pre-flush-{name.replace(' ', '-')}-{m}", FL_PRE, [(ON_AT, "usb", F.OFF if m else F.STATE)],
                      save=True, snap=c, start=cc)
            g = gpeek(e, f, "state")
            ck(f"cost {name}: the {'flush' if m else 'open reference'} window starts {'flushing' if m else 'open'} (fxg.state "
               f"{2 if m else 0} after the pre-run)", g == (2 if m else 0), g)
            fl[m] = win(e, f"{name} {'flush' if m else 'open reference'}", f, cc + FL_PRE, evs, length=FL_W)
        r, ro, rb = fl[1], fl[0], res.get(("base", name))
        ck(f"cost {name}: the flush window ends flushing (fxg.state 2: no open block in it), the reference open",
           r["state"] == 2 and ro["state"] == 0, (r["state"], ro["state"]))
        ok = None not in (r.get("us"), ro.get("us"))
        line = (f"flush {name}: {r.get('us')} us a block, {r.get('ins')} instr; the open reference {ro.get('us')} us, "
                f"{ro.get('ins')} instr: {r['us'] - ro['us']:+.2f} us" if ok else f"flush {name}: not measured") + \
            (f"; FXG_BASE ({name}) {rb['us']} us: {r['us'] - rb['us']:+.2f} us (recorded)" if ok and rb and rb.get("us") else "")
        print("    " + line)
        log.write(line + "\n")
        ck(f"cost {name}: a flush block at most {FL_BAR} us over the same build open (the same point, the same window)",
           ok and r["us"] - ro["us"] <= FL_BAR, (r.get("us"), ro.get("us")))
    log.close()


def t_flagoff(e):
    """the fxgate=0 build: no gate, caps3 9, stock operands, mode 2 refused, mode 1 report only, its interrupt FXG_BASE's"""
    tag = os.environ.get("FXG_OFF")
    ck("flagoff: FXG_OFF names the build with 0026's fxgate=0 (its base made)", bool(tag), "set FXG_OFF=TAG")
    if not tag:
        return
    x = Emu(tag)
    x.run("fxg-off-caps", 300)
    hs = [m for m in x.sent if len(m) == 13 and m[4] == 0x35]
    ck("flagoff: caps3 9 (no gate bit)", hs and all(m[11] == 9 for m in hs), [m[11] for m in hs])
    for what, at, stock, _ in SITES:
        ck(f"flagoff: {what} is stock's jsr to {stock:#x}", U.Emu.u32(x, x.snap, at) == stock, hex(U.Emu.u32(x, x.snap, at)))
    ok = gpeek(x, x.snap, "ok")
    ck("flagoff: fxg.ok 0 (or no fxg at all)", ok in (None, 0), ok)
    s, rows, st = F.run(x, "fxg-off-modes", 400, [(150, "usb", mode_msg(2)), (200, "usb", F.ON), (250, "usb", F.STATE)])
    ck("flagoff: 2 refused as malformed (2D 10 6D 01)", F.refusals6d(st) == [1], F.refusals6d(st))
    a = F.answers6d(st)
    ck("flagoff: ON taken as report only: mode 1, gate 0, the 29-byte answer", a and all(y["n"] == 29 and y["gate"] == 0 for c, y in a) and
       a[-1][1]["mode"] == 1, [(y["n"], y["mode"], y["gate"]) for c, y in a])
    # no self-clear without the gate: mode 1 (report only) stays through 12 s with no FX request (the host speaks: no quiet)
    s, rows, st = F.run(x, "fxg-off-silent", F.CST_ON_AT + 2400, [(F.CST_ON_AT, "usb", F.ON)], every=50)
    ck("flagoff: mode 1 kept through 12 s with no FX request (no self-clear; fxl's counts 0 if it has one)",
       F.fx_peek(x, s, "mode") == 1 and F.fx_peek(x, s, "qclears") == 0 and
       all(lpeek(x, s, k) in (None, 0) for k in ("silentclears", "dropclears")),
       (F.fx_peek(x, s, "mode"), F.fx_peek(x, s, "qclears"), [lpeek(x, s, k) for k in ("silentclears", "dropclears")]))
    snap, clock = ring(x, "fxg-off")
    end = x.run("fxg-off-on", 100, [(ON_AT, "usb", F.ON)], save=True, snap=snap, start=clock)
    ck("flagoff: mode 1 leaves the Rytm's FX running (the outputs not 0)", not outs_zero(x, end))
    base = os.environ.get("FXG_BASE")
    if base and not F.timing_missing():
        shim = S.cost_shim(x)
        b = Emu(base)
        r1 = S.trun(x, shim, "fxg-off-isr", S.COST_W, fn=S.ISR, end=S.ISR_END)
        r2 = S.trun(b, S.cost_shim(b), "fxg-off-isr-base", S.COST_W, fn=S.ISR, end=S.ISR_END)
        ck(f"flagoff: the idle audio interrupt equals FXG_BASE's (+-{W.ISR_TOL} instructions a call)", None not in (r1.get("ins"), r2.get("ins"))
           and abs(r1["ins"] - r2["ins"]) <= W.ISR_TOL, (r1.get("ins"), r2.get("ins")))
    else:
        ck("flagoff: the interrupt compared with FXG_BASE's (needs FXG_BASE and the timing emulator)", False, "not run")


# ---------------------------------------------------------------------------------------------------- the gated slot

X5 = dict(spin=0, ran=4)   # rui.c `x5` (the gated slot's stand-in, offsets pinned by a _Static_assert): loop turns a block, blocks run
X5_SPIN = 40               # x5gate's stand-in: a few us a block
BLOCK_US = 2000.0 / 3      # an audio block (1500 a second): the absolute budget


def x5_at(e, quiet=False):
    """the stand-in's struct `x5` (the gated slot in fxg_stage's closed path), None without it"""
    a = elek_sym(e, "rytm-0026-remote-ui:x5")
    if not quiet:
        ck("the build has the gated slot's stand-in `x5` (rui.c, design.md x5)", a is not None)
    return a


def x5_poke(e, spin):
    """--poke args setting the stand-in's loop turns a block (0: off, as every build ships)"""
    a = x5_at(e, quiet=True)
    return [] if a is None else ["--poke", f"{a + X5['spin']:x}={spin:08x}"]


def x5_ran(e, snap):
    a = x5_at(e, quiet=True)
    return None if a is None else U.Emu.u32(e, snap, a + X5["ran"])


def x5_rows_ok(rows, ist, iran, iblk):
    """status rows (M, [peeks]): between two consecutive rows both closed (state 1) `ran` moved with the block counter
    (+-1), between two both open or flushing it did not move -> (closed pairs, other pairs, the bad pairs)"""
    nc = no = 0
    bad = []
    for (c0, v0), (c1, v1) in zip(rows, rows[1:]):
        s0, s1 = st_of(v0[ist]), st_of(v1[ist])
        dr, db = (v1[iran] - v0[iran]) & 0xffffffff, (v1[iblk] - v0[iblk]) & 0xffffffff
        if s0 == s1 == 1:
            nc += 1
            if abs(dr - db) > 1:
                bad.append((c0, c1, "closed", dr, db))
        elif s0 != 1 and s1 != 1:
            no += 1
            if dr:
                bad.append((c0, c1, f"state {s0}/{s1}", dr, db))
    return nc, no, bad


def t_x5gate(e):
    """The gated slot (fxg_stage's closed path) with its stand-in: off by default; with loop turns poked it runs once in
    every closed block, never open (mode 0, mode 2) or flushing; through an unplug until the self-clear's flush starts"""
    gate_syms(e)
    a = x5_at(e)
    if a is None:
        return
    ck("x5gate: the stand-in is off in the build (x5.spin 0, x5.ran 0 in the base)", U.Emu.u32(e, e.snap, a) == 0 and
       x5_ran(e, e.snap) == 0, (U.Emu.u32(e, e.snap, a), x5_ran(e, e.snap)))
    c, cc = close(e, "fxg-x5", e.snap, e.clock, length=50)
    peek = [state_word(e), a + X5["ran"], S.BLOCKS]
    s, rows, _ = F.run(e, "fxg-x5-off", 200, [(5, "press", "PLAY")], peek=peek, snap=c, start=cc)
    ck("x5gate: closed and playing with the stand-in off (spin 0): it never runs", x5_ran(e, s) == 0, x5_ran(e, s))
    s, rows, _ = F.run(e, "fxg-x5-closed", 200, [(5, "press", "PLAY")], peek=peek, snap=c, start=cc, extra=x5_poke(e, X5_SPIN))
    nc, no, bad = x5_rows_ok(rows, 0, 1, 2)
    nb = (rows[-1][1][2] - rows[0][1][2]) if rows else 0
    print(f"    closed: {x5_ran(e, s)} stand-in blocks, {nb} audio blocks in the rows; pairs closed {nc}, other {no}")
    ck("x5gate: closed (stopped, then playing), spin poked: the stand-in runs once every audio block", nc > 30 and not no and
       not bad and x5_ran(e, s) > 0, (nc, no, bad[:4]))
    for m in (0, 2):
        s, rows, _ = F.run(e, f"fxg-x5-mode{m}", F.CST_ON_AT + 200, [(F.CST_ON_AT, "usb", mode_msg(m)), (F.CST_ON_AT + 50, "press", "PLAY")],
                           peek=peek, extra=x5_poke(e, X5_SPIN))
        seen = {st_of(v[0]) for _, v in rows}
        ck(f"x5gate: mode {m} (the gate open), spin poked: the stand-in never runs", x5_ran(e, s) == 0 and seen == {0},
           (x5_ran(e, s), seen))
    # an unplug while closed and playing: the mode and the gate stay until the self-clear (10 s after the last FX request);
    # the stand-in runs every closed block to there and stops at the flush's first block
    t0 = 5
    length = t0 + CAPPED_M + 100
    s, rows, _ = F.run(e, "fxg-x5-unplug", length, [(t0, "usb", F.STATE), (t0 + 5, "press", "PLAY")], peek=peek, every=5,
                       snap=c, start=cc, extra=gone(cc, 20, length + 10) + x5_poke(e, X5_SPIN))
    nc, no, bad = x5_rows_ok(rows, 0, 1, 2)
    closed = [m for m, v in rows if st_of(v[0]) == 1]
    flush = [m for m, v in rows if st_of(v[0]) == 2]
    print(f"    unplug: closed to {closed[-1] if closed else None} M, flushing from {flush[0] if flush else None} M; pairs closed {nc}, "
          f"other {no}; stand-in blocks {x5_ran(e, s)}")
    ck("x5gate unplug: closed until 9.9 s after the last FX request, then the flush (the self-clear)", closed and flush and
       closed[-1] >= t0 + HOST_M - 20 and flush[0] > closed[-1], (closed[-1] if closed else None, flush[0] if flush else None))
    ck("x5gate unplug: the stand-in ran in every closed block through the drop and in no flushing or open block", nc > 300 and
       no > 100 and not bad, (nc, no, bad[:4]))


def isr_max(e):
    """the probe's longest call of the last timing run, in us (264 cycles a us), or None"""
    m = re.search(r"timing: fn \w+: .*max (\d+) cycles", e.log)
    return int(m.group(1)) / 264.0 if m else None


def gone_t(c, a, b):
    """--usb-host-gone for a timing run from a snapshot at clock c (M): its clock counts cycles from c on (HT_SC a M)"""
    return ["--usb-host-gone", f"{c + a * S.HT_SC:.3f}M:{c + b * S.HT_SC:.3f}M"]


BUDGET_PROJ = "B"          # the busy project without OFF-looping voices
BUDGET_RUN = 3000          # M: 15 s, the drop to past the self-clear's capped flush
BUDGET_CAL = 2000          # the stand-in's loop turns in the calibration window
BUDGET_MEAN = 0.02         # closed + the stand-in: its mean within 2 % of the open twin's


def t_budget(e):
    """The budget test: project B playing, the stand-in fills the freed room; an unplug runs the 10 s closed, the self-clear,
    the flush and the open gate with no audio block over the twin's (stock FX all through) + FL_BAR, none over a block"""
    why = F.timing_missing()
    if why:
        raise S.NoTiming(why)
    shim = S.cost_shim(e)
    gate_syms(e)
    a = x5_at(e)
    if a is None:
        return
    os.makedirs(os.path.join(U.ROOT, "build", "suites"), exist_ok=True)
    log = open(os.path.join(U.ROOT, "build", "suites", f"fxg-budget-{e.tag}.log"), "w")
    stop, sc = S.level_states(e, BUDGET_PROJ)[0][1:]
    pre = 150
    closed = e.run("fxg-bud-pre-closed", pre, [(ON_AT, "usb", F.ON), (50, "press", "PLAY")], save=True, snap=stop, start=sc)
    opened = e.run("fxg-bud-pre-open", pre, [(50, "press", "PLAY")], save=True, snap=stop, start=sc)
    c = sc + pre
    ck("budget: the twins: closed (mode 1, the gate 1) and open (mode 0, the gate 0), both playing",
       gpeek(e, closed, "state") == 1 and F.fx_peek(e, closed, "mode") == 1 and gpeek(e, opened, "state") == 0,
       (gpeek(e, closed, "state"), gpeek(e, opened, "state")))

    def win(name, snap, length=S.COST_W, extra=()):
        r = S.trun(e, shim, f"fxg-bud-{name}", length, fn=S.ISR, end=S.ISR_END, snap=snap, start=c, save=True, extra=list(extra))
        r["max"] = isr_max(e)
        line = f"{e.tag} {name}: {r.get('us')} us a block (mean), worst {r['max'] and round(r['max'], 2)} us, {r.get('calls')} blocks"
        print("    " + line)
        log.write(line + "\n")
        log.flush()
        return r
    ro = win("open", opened)
    r0 = win("closed", closed)
    rc = win("closed-cal", closed, extra=x5_poke(e, BUDGET_CAL))
    ok = None not in (ro.get("us"), r0.get("us"), rc.get("us"), ro["max"])
    ck("budget: the three windows measured", ok, (ro.get("us"), r0.get("us"), rc.get("us")))
    if not ok:
        return
    room = ro["us"] - r0["us"]
    turn = (rc["us"] - r0["us"]) / BUDGET_CAL
    spin = int(room / turn) if turn > 0 else 0
    line = f"room {room:.2f} us a block (open {ro['us']} - closed {r0['us']}); a loop turn {turn * 1000:.2f} ns; spin {spin}"
    print("    " + line)
    log.write(line + "\n")
    ck("budget: the freed room measured (at least 100 us a block) and the stand-in sized to it", room >= 100 and spin > 0, line)
    rf = win("closed-full", closed, extra=x5_poke(e, spin))
    ck(f"budget: connected, closed + the stand-in: its mean within {BUDGET_MEAN:.0%} of the open twin's (the room fully used)",
       rf.get("us") is not None and abs(rf["us"] - ro["us"]) <= BUDGET_MEAN * ro["us"], (rf.get("us"), ro["us"]))
    ck(f"budget: connected, closed + the stand-in: no audio block over the open twin's worst + {FL_BAR} us (review M5)",
       None not in (rf.get("max"), ro["max"]) and rf["max"] <= ro["max"] + FL_BAR, (rf.get("max"), ro["max"]))
    # the bar's controls: the room + 3 x FL_BAR of load is caught by the bar (its sensitivity), and twice the room
    over = spin + int(3 * FL_BAR / turn)
    r3 = win("closed-over", closed, extra=x5_poke(e, over))
    ck(f"budget control: the stand-in at the room + {3 * FL_BAR} us: worst block over the open twin's + FL_BAR (the bar catches it)",
       r3["max"] is not None and r3["max"] > ro["max"] + FL_BAR, (r3["max"], ro["max"]))
    r2 = win("closed-double", closed, extra=x5_poke(e, 2 * spin))
    ck("budget control: the stand-in at twice the room: worst block over the open twin's + FL_BAR (the bar catches it)",
       r2["max"] is not None and r2["max"] > ro["max"] + FL_BAR, (r2["max"], ro["max"]))
    # the unplug: from 10 M to the end, closed + the stand-in, and the open twin
    up = win("unplug-closed-full", closed, BUDGET_RUN, extra=x5_poke(e, spin) + gone_t(c, 10, BUDGET_RUN + 10))
    uo = win("unplug-open", opened, BUDGET_RUN, extra=x5_poke(e, spin) + gone_t(c, 10, BUDGET_RUN + 10))
    s = up.get("snap")
    ok = s is not None and None not in (up["max"], uo["max"])
    ck("budget unplug: both runs measured", ok, (up.get("max"), uo.get("max")))
    if not ok:
        return
    line = (f"unplug: worst block {up['max']:.2f} us (closed + stand-in, then the self-clear) vs {uo['max']:.2f} us (the open twin); "
            f"mean {up.get('us')} vs {uo.get('us')}")
    print("    " + line)
    log.write(line + "\n")
    dc = (lpeek(e, s, "dropclears") or 0) - (lpeek(e, closed, "dropclears") or 0)
    ck("budget unplug: the self-clear ran with the port down (the mode 0, the gate open at the end, one clear counted, a drop "
       "clear: the unplug took effect; review M3)", F.fx_peek(e, s, "mode") == 0 and gpeek(e, s, "state") == 0 and
       F.fx_peek(e, s, "qclears") - F.fx_peek(e, closed, "qclears") == 1 and dc == 1,
       (F.fx_peek(e, s, "mode"), gpeek(e, s, "state"), dc))
    nb = U.Emu.u32(e, s, S.BLOCKS) - U.Emu.u32(e, closed, S.BLOCKS)
    nr = (x5_ran(e, s) or 0) - (x5_ran(e, closed) or 0)
    fl = gpeek(e, s, "run")
    print(f"    unplug: {nb} audio blocks, the stand-in in {nr}, the flush {fl}")
    ck("budget unplug: the stand-in ran in the closed blocks only (at least 8.5 s of blocks, at most the blocks before the flush)",
       nr >= 8.5 * 1500 and nr + (fl or 0) <= nb, (nr, fl, nb))
    ck(f"budget unplug: no audio block over the open twin's worst + {FL_BAR} us", up["max"] <= uo["max"] + FL_BAR, (up["max"], uo["max"]))
    # (unplugged only: connected, project B's worst block is over a block's time on stock FX too, the USB host's load)
    ck("budget unplug: no audio block over one block's time (666.7 us)", up["max"] < BLOCK_US, up["max"])
    log.close()


TESTS = {"caps": t_caps, "sites": t_sites, "stores": t_stores, "state": t_state, "reportmode": t_reportmode, "fx": t_fx,
         "prefreeze": t_prefreeze, "prepair": t_prepair, "clearonce": t_clearonce, "preprobe": t_preprobe, "macsr": t_macsr,
         "dry": t_dry, "null": t_null, "retpass": t_retpass, "fxback": t_fxback, "backtap": t_backtap, "backtime": t_backtime,
         "reportlive": t_reportlive, "flushcap": t_flushcap, "reclose": t_reclose, "staletail": t_staletail, "play": t_play, "playoff": t_playoff,
         "answerorder": t_answerorder, "quiet": t_quiet, "drop": t_drop,
         "dropclear": t_dropclear, "silentclear": t_silentclear,
         "projload": t_projload, "fxin": t_fxin, "sfxhook": t_sfxhook, "x5gate": t_x5gate}
NAMED = {"cost": t_cost, "sitebase": t_sitebase, "flagoff": t_flagoff, "budget": t_budget, "prepairphase": t_prepairphase}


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
