#!/usr/bin/env python3
"""Emulator tests of 0026's LFO 2 (lf2; mods/0026-remote-ui/design.md "lf2", docs/HELLO-OPS.md "LFO 2"): the Rytm's
own LFO pass run a second time a block, from a clone 0026 makes of the running OS's pass at boot, over LFO 2's own
state, settings and random words, on the active kit's tracks in the host's tables (5A 01 0D), only in blocks whose FX
the gate skipped (fxg.state 1).

    .venv/bin/python tools/emu/lfo2_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Addresses are the tree's (1.73's), as everywhere
here: tools/ostarget.py port writes 1.74's into the port's copy; the clone's own addresses are read from the build
(lf2_k: the source's first byte, then the pass's operands at +0x002 / +0x00a / +0x032). The struct `lf2`'s offsets are
LF2 (pinned by a _Static_assert in rui.c). Every test closes the FX gate first (fxg_emu's ON while stopped), as LFO 2
runs only then. The test byte lf2.test (0 in every build; only these tests poke it): 1 mirror (LFO 1's words 1..8 of the
active tracks forced to LFO 2's every block; once, LFO 2's state and random words LFO 1's), 2 compare (after LFO 1:
t_n blocks compared, t_mis with a difference outside the random fields +4 / +8 / +12, t_misr only there or in the
generators), 4 chain (t_hash: FNV over LFO 1's state and random words, every block), 8 keep (G_LF2 held), 16 no push,
32 no RND (with the mirror: LFO 1's tracks outside the set turned from RND to TRI every block; the base kit's track 1 is
RND), 64 open (the slow path runs without room: open_runs's control), 128 read-back (lf2_make changes a byte of the copy
before its read-back). With any bit set lf2_tpost runs after LFO 1 and counts open_runs (the clone ran in a block whose
gate was not closed).
  caps      the hello's caps3 has bit 5 (LFO 2) with lf2.ok and fxg.ok; lf2.ok 1, why 0 in the base.
  op0d      every form (off, one track, a kit), the malformed ones refused 2D 10 0D 1 (length, a byte over 7 bits, kit,
            t > 12, MUL > 23, WAV > 6, MOD > 4, DST 42..126, a mask's count); the tables as sent (w = v << 1), the mask the
            tracks with DST <= 41 (127: off), gen even after each.
  status    07's answer 2D 01 11: pm's 8 bytes as before, then LFO 2's flags (ok, on, room, ran), the mask lo7 hi6, why.
  exact     sets [0], [0..3], [0..11], [2, 7, 11] x settings A..E (every wave, mode, fade, both speed signs) x playing
            (trigs on every active track) and stopped, 600 M each: mirror + compare (LFO 1 kept off RND outside the
            set): t_mis 0, t_misr 0, t_n >= 4400, lf2.runs = t_n; LFO 2's state outside the set unchanged.
  exactall  [0..12], A and E, playing and stopped: as exact.
  exactrnd  set D on [0] (HOLD RND) with LFO 1's other tracks as the kit has them (track 1 RND), playing and stopped:
            t_mis 0 and t_misr > 0: only the random fields differ (LFO 2's own generator; LFO 1 draws on a track LFO 2
            skips).
  lfo1same  LFO 2 on 12 pitch tracks, RND on 11, against the same run with LFO 2's tables empty: LFO 1's state and random
            words identical in every block (t_hash).
  macsr     LFO 1's entry, 1st and 4th visit, LFO 2 on 12 tracks and off: MACSR and the accumulators the same, ACC0 0.
  setchange [0..3] live, then a 0D adds track 5 that ran before and was off since: its state starts from the clear
            (phase from 0) and advances; t_mis 0 on [0..3] throughout.
  kitswitch tables for the kit and the next ([0..3] A, [2, 7, 11] C), KIT > LOAD KIT the next: the copy the active kit's
            in every block (kit_lag 0), lf2_cfg the new kit's table, t_mis 0 on track 2 (in both) across.
  drop      1 pitch track, the port drops: no run after the drop (lf2.runs still), stop_why 1, the word at the base
            within 32 blocks with values between (a fade).
  hello     pmo.hello_n stepped (a new link): as drop, stop_why 2; still off later (no table since).
  rehello   3C 01 01 while live: no stop (runs go on, on 1, stop_why 0).
  room      live, OFF (the flush), stopped and playing; and the self-clear (no FX request for 10 s): no clone call with
            the gate not closed (open_runs 0, test bit 2), no run after the first flush block, stop_why 3, the base within
            32 blocks. The control: test bit 64 (runs with the gate open) makes open_runs count.
  fadebound a ROOM stop's fade on one track, and within it a 0D turning that track off (DST 127: its word would be
            26 + 42 t + 127): on track 12 (g 657, past the effective words) and on track 0 (g 153, track 3's word 1);
            a write watch there: no write from the mods' code, the fade goes on (fade_n set after the 0D's copy). The
            kit route too: LOAD KIT within the fade to the next kit, whose table has that track off (DST 127): the copy
            for it comes within the fade and keeps the track's own word, the fade goes on on it to its end; on track
            12 a watch on g: no write from the mods' code.
  kitnone   LFO 2 live on the kit, LOAD KIT the next (no table): a step (no fade: fade_n 0 throughout), no run after,
            on 1, stop_why 0; a table for that kit starts it again.
  refuse    a cold boot to lf2_make: why 1 with its expected hash poked wrong, and with a byte of the running source
            changed (the +0x2c operand; restored after lf2_make, so LFO 1 runs as stock); a random pair at 0 / 0: why
            2; test bit 128 (a byte of the copy changed before the read-back): why 3; no clone for this OS (lf2_k[0]
            0): why 4. Each: ok 0, caps3 without bit 5, 0D refused 2, 07 shows why, LFO 1 runs.
  stack     the stack under the interrupt: the clone's pass is entered at most LF2_STACK bytes deeper than LFO 1 in the
            same block (beneath both, the same stock helpers); printed.
  cache     under the 8 KB cache model (DTEMU_CACHE=log DTEMU_CACHE_KB=8) lf2_make run again (st.init poked 0: the next
            tick is a first one), then LFO 2 on [0..3]: no stale instruction fetch in the clone; with lf2.test 16 (no
            push): stale fetches in the clone (the control).
  page      LFO 2's page (lf2p; lpg_emu.py has its page tests) with the gate closed and no table from the host: LFO,
            LFO (LFO 2's page), DST turned from None (off) onto BD's first destination, DEP up: the table and the mask,
            on 1, the copy in lf2_cfg, the clone running every block from the edit (not before; 7.5 blocks a M), the word it moves
            (g 26 + DST) moving, LFO 1's own words as they were, and the Rytm's 2D 01 17 for kit and track with the
            table's words.
  cost      (named only; the timing emulator, LFO2_BASE=TAG2 the build before LFO 2) the audio interrupt, us a block,
            project A stopped and playing, closed: LFO 2 off within +0.3 us of LFO2_BASE (and open: else printed with
            both builds' instruction counts, layout when they are equal); on: pitch on track 0 <= +21, on track 11 <= +21,
            4 <= +36, 12 <= +50, 2/7/11 <= +35 (1 and 4 tracks include the OS's own work on the moving word, which LFO 1
            pays too); a table for another kit only <= +0.5.
            Printed: LFO 1 on the same settings in LFO2_BASE on track 0 and on 4 tracks (what the OS's own work on the
            moving words costs, LFO 2 or not) and LFO 2's own cost without it.
  budget    (named only; the timing emulator) project B playing: closed with LFO 2 on 12 pitch tracks, no audio block over
            the open twin's worst + 5 us (fxg_emu FL_BAR).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U         # noqa: E402
import skips_emu as S      # noqa: E402
import fxo_emu as F        # noqa: E402
import fxg_emu as G        # noqa: E402
from us_emu import Emu, elek_sym, ck   # noqa: E402

M26 = "rytm-0026-remote-ui:"
LF2_PASS = 0x1c                          # the pass in the clone
LF2 = dict(ok=0, why=1, on=2, test=3, gen=4, gen_seen=8, kit=12, rmask=16, ran_blk=20, runs=24, fade_n=28, live=32,
           fmask=36, hello_s=40, lost_s=44, stop_why=48, loads=52, kit_lag=56, open_runs=60, sets=64, stops=68, refused=72,
           t_cmp=76, gd=80, t_n=132, t_mis=136, t_misr=140, t_first=144, t_hash=148, t_done=152, mask=160, tab=416)
T_MIR, T_CMP, T_CHAIN, T_KEEP, T_NOPUSH, T_NORND, T_OPEN, T_RBK = 1, 2, 4, 8, 16, 32, 64, 128
EFF = 0x8000f774                         # the effective words, g = 26 + 42 t + w (u16)
ACTIVE_KIT = 0x800067b8
PMO_HELLO_N = 68
LFO1 = 0x4009e790                        # the stock pass's entry (LFO 1)
MOD_LO = 0x47000000                      # the mods' code lives above (the DDR area), the OS's below
CAPS3_LF2 = 32
ACK = 0x10                               # 2D 01 10 <op> <status>
PADS = S.PADS
WIN = 600                                # M a fidelity window (3 s, 4500 blocks)


def g_of(t, w):
    return 26 + 42 * t + w


# ---- the settings (lfo2cost's sets; cfg(mul, wav, mod, dst, spd, fad, sph, dep)): waves 0 TRI 1 SIN 2 SQR 3 SAW
# 4 EXP 5 RMP 6 RND; modes 0 FREE 1 TRIG 2 HOLD 3 ONE 4 HALF; SPD FAD DEP signed, 0x4000 = 0
def word(byte=None, v=None):
    return (byte << 8) if byte is not None else (0x4000 + int(v * 256)) & 0xFFFF


def cfg(mul, wav, mod, dst, spd, fad, sph, dep):
    return [word(mul), word(wav), word(mod), word(dst), word(v=spd), word(v=fad), word(sph), word(v=dep)]


OFFW = cfg(6, 1, 0, 127, 32, 0, 0, 24)   # DST 127: the track off
PITCH = cfg(6, 1, 0, 10, 32, 0, 0, 24)   # SIN on word 10 (TUN)


def mset(k):
    t0 = {"A": cfg(7, 1, 1, 10, 20, -16, 32, 30), "B": cfg(8, 3, 3, 10, 40, 8, 0, -40),
          "C": cfg(9, 0, 4, 10, -24, 0, 64, 50), "D": cfg(8, 6, 2, 10, 30, 0, 100, 40),
          "E": cfg(10, 6, 1, 10, 50, 20, 10, -30)}[k]
    rest = []
    for t in range(1, 13):
        i = t + ord(k)
        rest.append(cfg((i * 5) % 24, (i + t) % 7, (i * 3) % 5, 9 + (i * 7) % 33, ((i * 37) % 127) - 64,
                        ((i * 29) % 127) - 64, (i * 23) % 128, ((i * 11) % 127) - 64))
    return [t0] + rest


# ---- the wire
def cmd(*b):
    return bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01] + list(b) + [0xf7])


def enc(words):
    out = []
    for w in words:
        v = w >> 1
        out += [v >> 7 & 0x7f, v & 0x7f]
    return out


def m_off():
    return cmd(0x0d, 0)


def m_one(kit, t, words):
    return cmd(0x0d, 1, kit, t, *enc(words))


def m_kit(kit, rows):
    """rows {t: words}: a kit's tables, the other tracks off"""
    m = sum(1 << t for t in rows)
    b = [0x0d, 2, kit, m & 0x7f, m >> 7 & 0x3f]
    for t in sorted(rows):
        b += enc(rows[t])
    return cmd(*b)


def stat_msg():
    return cmd(7)


def acks(sent, op=0x0d):
    return [m[8] for m in sent if len(m) == 10 and m[4] == 0x2d and m[5] == 1 and m[6] == ACK and m[7] == op]


def stats(sent):
    return [m[7:-1] for m in sent if len(m) > 8 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x11]


def hellos(sent):
    return [m for m in sent if len(m) == 13 and m[4] == 0x35]


# ---- the build
def sym(e, n):
    return elek_sym(e, M26 + n)


def has_lf2(e, what):
    a = sym(e, "lf2")
    ck(f"{what}: the build has LFO 2 (lf2, lf2_st, lf2_code)", a is not None and sym(e, "lf2_st") is not None and
       sym(e, "lf2_code") is not None)
    return a is not None


def lpeek(e, snap, f):
    a = sym(e, "lf2")
    if a is None:
        return None
    o = LF2[f]
    return e.peek(snap, a + o, 1)[0] if o < 4 else U.Emu.u32(e, snap, a + o)


def src_of(e, snap):
    """the clone's source in the running OS (lf2_k[0]) and the pass's operands: (lo, LFO 1's state, random words 1, 2)"""
    lo = U.Emu.u32(e, snap, sym(e, "lf2_k"))
    return lo, U.Emu.u32(e, snap, lo + 0x32), U.Emu.u32(e, snap, lo + 0x0a), U.Emu.u32(e, snap, lo + 0x02)


def kit_of(e, snap):
    return U.Emu.u32(e, snap, ACTIVE_KIT) & 127


def w16(e, snap, a):
    return int.from_bytes(e.peek(snap, a, 2), "big")


def test_poke(e, snap, test, t_cmp=None):
    """--poke args: lf2.test (its word with ok, why, on as the snapshot holds them), t_cmp"""
    a = sym(e, "lf2")
    if a is None:
        return []
    w = bytearray(e.peek(snap, a, 4))
    w[3] = test
    out = ["--poke", f"{a:x}={bytes(w).hex()}"]
    if t_cmp is not None:
        out += ["--poke", f"{a + LF2['t_cmp']:x}={t_cmp:08x}"]
    return out


def gate_poke(e, snap):
    """--poke: G_LF2 (hook_gate[0]) set in its word"""
    a = elek_sym(e, "rytm-sidecar:hook_gate")
    w = bytearray(e.peek(snap, a, 4))
    w[0] = 1
    return ["--poke", f"{a:x}={bytes(w).hex()}"]


# ---- the states: the gate closed (ON while stopped), playing with trigs on the given tracks
STATES = {}


def pattern(e, tracks):
    """GRID REC: trigs on steps 1 and 9 of each track (its pad, then the steps) -> (snapshot, clock)"""
    ev, t = [(10, "press", "RECORD")], 40
    for tr in tracks:
        ev.append((t, "press", PADS[tr])); t += 20
        for s in (1, 9):
            ev.append((t, "press", f"T{s}")); t += 20
    ev.append((t, "press", "RECORD"))
    n = "lf2-pat-" + "-".join(map(str, tracks))
    s = e.run(n, t + 30, ev, save=True)
    return s, e.clock + t + 30


def closed(e, play, tracks=()):
    """the gate closed, stopped or playing (trigs on `tracks` ∩ 0..11) -> (snapshot, clock)"""
    pads = tuple(t for t in tracks if t < 12) if play else ()
    key = (play, pads)
    if key not in STATES:
        snap, c = pattern(e, pads) if pads else (e.snap, e.clock)
        name = f"lf2-{'play' if play else 'stop'}-{len(pads)}-{'-'.join(map(str, pads))}"
        s, c = G.close(e, name, snap, c)
        if play:
            s2 = e.run(name + "-play", 60, [(5, "press", "PLAY")], save=True, snap=s, start=c)
            s, c = s2, c + 60
        STATES[key] = (s, c)
    return STATES[key]


def lrun(e, name, snap, c, length, ev=(), extra=(), peek=(), every=None):
    """a run from snap with the host's state asks (FX OFFLOAD fed) -> (snapshot, rows, stamped) as F.run"""
    evs = list(ev) + F.feed(F.FEED // 2, length)
    return F.run(e, name, length, evs, peek=peek, every=every or max(5, length), extra=extra, snap=snap, start=c)


def wrun(e, name, snap, c, length, ev=(), extra=(), peek=(), every=0.1, env=None):
    """lrun with an environment (DTEMU_NO_JIT=1: an SRAM write watch sees every write) -> (snapshot, rows) as F.run"""
    evs = list(ev) + F.feed(F.FEED // 2, length)
    s = e.run(name, length, evs, save=True, snap=snap, start=c, extra=["--every", f"{every}M"] + list(extra),
              env=dict(env or {}, DTBOOT_PEEK=",".join("%x" % a for a in peek)))
    rows, clk = [], None
    for line in e.log.splitlines():
        m = re.match(r"^\s*(\d+)M pc=", line)
        if m:
            clk = int(m.group(1))
        m = re.match(r"^\s*peek (.*) usb_midi_out=", line)
        if m and clk is not None:
            rows.append((clk - c, [int(x.split("=")[1], 16) for x in m.group(1).split()]))
    return s, rows


def watched(e):
    """the run's watch log: [(pc, address, size, value)] (dtboot prints the first 40)"""
    return [(int(p, 16), int(a, 16), int(n), int(v, 16)) for p, a, n, v in
            re.findall(r"watch: pc=([0-9a-f]+) \[([0-9a-f]+)\]\.(\d) <- ([0-9a-f]+)", e.log)]


def outside_rnd(e, snap, tracks):
    """LFO 1's wave (effective word 2) of the tracks outside `tracks`: those at RND"""
    return [t for t in range(13) if t not in tracks and w16(e, snap, EFF + 2 * g_of(t, 2)) >> 8 >= 6]


def mirror(e, name, tracks, k, play, length=WIN, t_cmp=None, ev_extra=(), extra=(), rnd=False):
    """mirror + compare: LFO 2's table (set k on `tracks`) at 5 M; rnd False: LFO 1's tracks outside the set kept off
    RND (test bit 32; the base kit's track 1 is RND) -> (snapshot, fields, the clock at its end)"""
    snap, c = closed(e, play, tracks)
    kit = kit_of(e, snap)
    rows = mset(k)
    ev = [(5, "usb", m_kit(kit, {t: rows[t] for t in tracks}))] + list(ev_extra)
    s, rows_, st = lrun(e, name, snap, c, length, ev,
                        extra=test_poke(e, snap, T_MIR | T_CMP | (0 if rnd else T_NORND), t_cmp) + list(extra))
    f = {n: lpeek(e, s, n) for n in ("t_n", "t_mis", "t_misr", "runs", "open_runs", "t_first", "on")}
    f["kit"] = kit
    return s, f, c + length


# ---------------------------------------------------------------------------------------------------- the tests


def t_caps(e):
    """the hello's caps3 has bit 5 with lf2.ok and fxg.ok; lf2 ok, why 0"""
    has_lf2(e, "caps")
    e.run("lf2-caps", 500, [(300, "usb", F.REHELLO)])
    hs = hellos(e.sent)
    s = e.snap
    ok, why, fok = lpeek(e, s, "ok"), lpeek(e, s, "why"), G.gpeek(e, s, "ok")
    ck("caps: lf2.ok 1, why 0, fxg.ok 1 in the base", ok == 1 and why == 0 and fok == 1, (ok, why, fok))
    ck("caps: every hello's caps3 has bit 5 (LFO 2)", hs and all(m[11] & CAPS3_LF2 for m in hs), [m[11] for m in hs])


def t_op0d(e):
    """every 0D form; malformed refused 1; the tables as sent, the mask the tracks with DST <= 41"""
    if not has_lf2(e, "op0d"):
        return
    snap, c = closed(e, False)
    kit = kit_of(e, snap)
    a = sym(e, "lf2")
    bad = [cmd(0x0d), cmd(0x0d, 1, kit, 0, *enc(PITCH)[:-1]), cmd(0x0d, 3), cmd(0x0d, 1, kit, 13, *enc(PITCH)),
           m_one(kit, 0, cfg(24, 1, 0, 10, 0, 0, 0, 0)), m_one(kit, 0, cfg(1, 7, 0, 10, 0, 0, 0, 0)),
           m_one(kit, 0, cfg(1, 1, 5, 10, 0, 0, 0, 0)), m_one(kit, 0, cfg(1, 1, 0, 42, 0, 0, 0, 0)),
           m_one(kit, 0, cfg(1, 1, 0, 126, 0, 0, 0, 0)), cmd(0x0d, 2, kit, 3, 0, *enc(PITCH)),
           cmd(0x0d, 2, kit, 1, 0x40, *enc(PITCH)), cmd(0x0d, 0, 0)]
    good1 = cfg(23, 6, 4, 41, -63, 62, 127, 63)
    rows = {0: PITCH, 3: cfg(2, 3, 1, 127, 5, 0, 0, 10), 12: cfg(0, 0, 0, 0, -1, 1, 0, -1)}
    # (a UI tick apart, from 30 M: an answer queued in a restored run's first UI ticks is not sent, as for any op)
    ev = [(30 + 12 * i, "usb", m) for i, m in enumerate(bad)]
    t = 30 + 12 * len(bad) + 10
    ev += [(t, "usb", m_one(kit + 1, 7, good1)), (t + 5, "usb", m_kit(kit, rows))]
    s, rows_, st = lrun(e, "lf2-op0d", snap, c, t + 30, ev)
    ac = acks(e.sent)
    ck(f"op0d: the {len(bad)} malformed refused 2D 10 0D 1, the good ones not answered", ac == [1] * len(bad), ac)
    tab = lambda k, tr: [w16(e, s, a + LF2["tab"] + 2 * (8 * (13 * k + tr) + i)) for i in range(8)]   # noqa: E731
    mk = lambda k: w16(e, s, a + LF2["mask"] + 2 * k)   # noqa: E731
    ck("op0d: one track: the words as sent (w = v << 1), its bit in the mask (DST 41)", tab(kit + 1, 7) == good1 and
       mk(kit + 1) == 1 << 7, (tab(kit + 1, 7), good1, mk(kit + 1)))
    ck("op0d: a kit: each track's words, the mask the tracks with DST <= 41 (3 has DST 127: off)",
       all(tab(kit, tr) == w for tr, w in rows.items()) and mk(kit) == (1 | 1 << 12), (mk(kit), [tab(kit, tr) for tr in rows]))
    g = lpeek(e, s, "gen")
    ck("op0d: gen even after (two writes: 4), on, sets 2, refused 12", g == 4 and lpeek(e, s, "on") == 1 and
       lpeek(e, s, "sets") == 2 and lpeek(e, s, "refused") == len(bad), (g, lpeek(e, s, "sets"), lpeek(e, s, "refused")))
    s2, _, _ = lrun(e, "lf2-op0d-off", s, c + t + 30, 30, [(5, "usb", m_off())])
    ck("op0d: off: on 0, every mask 0, the interrupt's copy 0", lpeek(e, s2, "on") == 0 and mk(kit) and
       all(w16(e, s2, a + LF2["mask"] + 2 * k) == 0 for k in range(128)) and
       U.Emu.u32(e, s2, sym(e, "lf2_rm") + 8) == 0, lpeek(e, s2, "on"))


def t_status(e):
    """07: pm's 8 bytes, then LFO 2's flags, mask lo7 hi6, why"""
    if not has_lf2(e, "status"):
        return
    snap, c = closed(e, False)
    kit = kit_of(e, snap)
    s, _, _ = lrun(e, "lf2-status", snap, c, 60, [(5, "usb", m_kit(kit, {0: PITCH, 8: PITCH})), (40, "usb", stat_msg())])
    st = stats(e.sent)
    want = 1 | 4 | 8 | 16
    ck("status: one answer, 12 bytes: pm's 8, flags ok + on + room + ran (29), mask 0x101 (1, 2), why 0",
       len(st) == 1 and len(st[0]) == 12 and st[0][8] == want and st[0][9:12] == bytes([1, 2, 0]), [list(x) for x in st])


def exact_cases(sets, ks):
    for tracks in sets:
        for k in ks:
            for play in (True, False):
                yield tracks, k, play


def run_exact(e, what, sets, ks):
    if not has_lf2(e, what):
        return
    for tracks, k, play in exact_cases(sets, ks):
        nm = f"{what} {k} {'play' if play else 'stop'} [{','.join(map(str, tracks))}]"
        s, f, sc = mirror(e, f"lf2-{what}-{k}-{int(play)}-{'-'.join(map(str, tracks))}", tracks, k, play)
        ck(f"{nm}: t_mis 0, t_misr 0, t_n >= 4400, runs = t_n, open_runs 0", f["t_mis"] == 0 and f["t_misr"] == 0 and
           (f["t_n"] or 0) >= 4400 and f["runs"] == f["t_n"] and f["open_runs"] == 0, f)
        st = sym(e, "lf2_st")
        s2, _, _ = lrun(e, f"lf2-{what}-more", s, sc, 20)
        a0, a1 = e.peek(s, st, 520), e.peek(s2, st, 520)
        out = [t for t in range(13) if t not in tracks and a0[40 * t:40 * t + 40] != a1[40 * t:40 * t + 40]]
        ck(f"{nm}: LFO 2's state outside the set unchanged", not out, out)


def t_exact(e):
    """mirror + compare on 4 sets x A..E x playing / stopped: bit-exact against LFO 1 with the same active set"""
    run_exact(e, "exact", ([0], [0, 1, 2, 3], list(range(12)), [2, 7, 11]), "ABCDE")


def t_exactall(e):
    """all 13 tracks, A and E"""
    run_exact(e, "exactall", (list(range(13)),), "AE")


def t_exactrnd(e):
    """set D on [0], LFO 1's other tracks as the kit has them (track 1 RND): only the random fields differ"""
    if not has_lf2(e, "exactrnd"):
        return
    for play in (True, False):
        snap, c = closed(e, play, [0])
        r = outside_rnd(e, snap, [0])
        ck(f"exactrnd {'play' if play else 'stop'}: LFO 1 RND on a track outside the set (the kit's)", bool(r), r)
        s, f, _ = mirror(e, f"lf2-exactrnd-{int(play)}", [0], "D", play, rnd=True)
        ck(f"exactrnd {'play' if play else 'stop'}: t_mis 0, t_misr > 0 (the random fields only), t_n >= 4400",
           f["t_mis"] == 0 and (f["t_misr"] or 0) > 0 and (f["t_n"] or 0) >= 4400, f)


def t_lfo1same(e):
    """LFO 1's state and random words identical with LFO 2 on 12 pitch tracks (RND on 11) and off"""
    if not has_lf2(e, "lfo1same"):
        return
    snap, c = closed(e, True, list(range(12)))
    kit = kit_of(e, snap)
    rows = {t: PITCH for t in range(12)}
    rows[11] = cfg(6, 6, 0, 10, 32, 0, 0, 24)
    pk = test_poke(e, snap, T_CHAIN | T_KEEP) + gate_poke(e, snap)
    on, _, _ = lrun(e, "lf2-lfo1same-on", snap, c, WIN, [(5, "usb", m_kit(kit, rows))], extra=pk)
    off, _, _ = lrun(e, "lf2-lfo1same-off", snap, c, WIN, [], extra=pk)
    h1, h0 = lpeek(e, on, "t_hash"), lpeek(e, off, "t_hash")
    ck("lfo1same: LFO 2 ran (>= 4400 blocks) in the on run, never in the off run", (lpeek(e, on, "runs") or 0) >= 4400 and
       lpeek(e, off, "runs") == 0, (lpeek(e, on, "runs"), lpeek(e, off, "runs")))
    ck("lfo1same: t_hash equal (LFO 1's state and generator the same in every block)", h1 is not None and h1 == h0 and h1 != 0,
       (h1, h0))


def t_macsr(e):
    """LFO 1's entry: MACSR and the accumulators the same with LFO 2 on and off, ACC0 0"""
    if not has_lf2(e, "macsr"):
        return
    snap, c = closed(e, True, list(range(12)))
    kit = kit_of(e, snap)
    on, _, _ = lrun(e, "lf2-macsr-pre-on", snap, c, 30, [(5, "usb", m_kit(kit, {t: PITCH for t in range(12)}))])
    off, _, _ = lrun(e, "lf2-macsr-pre-off", snap, c, 30, [(5, "usb", m_kit(kit + 1, {0: PITCH}))])
    for n in (0, 3):
        a = G.brk(e, f"lf2-macsr-on-{n}", on, c + 30, LFO1, extra=["--break-after", str(n)], length=50)
        b = G.brk(e, f"lf2-macsr-off-{n}", off, c + 30, LFO1, extra=["--break-after", str(n)], length=50)
        ca, cb = (G.cpu(a) if a else None), (G.cpu(b) if b else None)
        ck(f"macsr: visit {n + 1}: both stopped at LFO 1's entry; MACSR, ACC0..3, ACCEXT the same, ACC0 0",
           ca and cb and ca == cb and ca["acc"][0] == 0, (ca, cb))
    ck("macsr: LFO 2 ran in the on twin", (lpeek(e, on, "runs") or 0) > 0, lpeek(e, on, "runs"))


def t_setchange(e):
    """[0..3] live; track 5 on, off, on again: when it comes back its state is cleared first; t_mis 0 on [0..3]"""
    if not has_lf2(e, "setchange"):
        return
    snap, c = closed(e, True, [0, 1, 2, 3, 5])
    kit = kit_of(e, snap)
    rows = mset("A")
    fade5 = sym(e, "lf2_st") + 40 * 5 + 16      # the fade word: the clear writes 0, then 0x3fffffff there
    code = sym(e, "lf2_code")
    ev = [(5, "usb", m_kit(kit, {t: rows[t] for t in (0, 1, 2, 3, 5)})), (200, "usb", m_kit(kit, {t: rows[t] for t in (0, 1, 2, 3)}))]
    s1, _, _ = lrun(e, "lf2-setchange-1", snap, c, 290, ev, extra=test_poke(e, snap, T_MIR | T_CMP, 0xf))
    # (dtboot logs a watch's first 40 writes: track 5 is off at this run's start, so they begin where it comes back)
    s, _, _ = lrun(e, "lf2-setchange-2", s1, c + 290, 110, [(10, "usb", m_one(kit, 5, rows[5]))], extra=["--watch", f"{fade5:x}"])
    w = [(int(p, 16), int(v, 16)) for p, v in re.findall(r"watch: pc=([0-9a-f]+) \[[0-9a-f]+\]\.4 <- ([0-9a-f]+)", e.log)]
    seq = "".join("C" if code <= p < code + 880 else "x" if v == 0x3fffffff else "o" if v == 0 else "?" for p, v in w)
    print(f"    track 5's fade word, its writes from the run's start: {seq}")
    i = seq.find("x")
    ck("setchange: track 5 back on: the clear (0, then 0x3fffffff, not by the clone) before any write of the clone, then "
       "the clone's", i > 0 and seq[:i].strip("o") == "" and "C" in seq[i:], seq)
    t_n, mis = lpeek(e, s, "t_n"), lpeek(e, s, "t_mis")
    ck("setchange: t_mis 0 and t_misr 0 on [0..3] throughout (t_n >= 2900)", mis == 0 and lpeek(e, s, "t_misr") == 0 and
       (t_n or 0) >= 2900, (t_n, mis, lpeek(e, s, "t_misr")))


def kit_load(at):
    """FUNC + PLAYMODE: the KIT menu, LOAD KIT, the next kit (pm_emu.kit_menu_load, in M)"""
    ev = [(at, "press", "FUNC:60M"), (at + 12, "press", "PLAYMODE")]
    t = at + 100
    for key in ["UP", "UP", "UP", "DOWN", "YES", "DOWN", "YES"]:
        ev.append((t, "press", key))
        t += 50
    return ev, t


def t_kitswitch(e):
    """tables for the kit and the next; LOAD KIT the next: the copy follows in every block, t_mis 0 on track 2"""
    if not has_lf2(e, "kitswitch"):
        return
    snap, c = closed(e, True, [0, 1, 2, 3, 7, 11])
    k = kit_of(e, snap)
    ra, rc = mset("A"), mset("C")
    ev, t = kit_load(60)
    ev = [(5, "usb", m_kit(k, {x: ra[x] for x in (0, 1, 2, 3)})), (10, "usb", m_kit(k + 1, {x: rc[x] for x in (2, 7, 11)}))] + ev
    s, _, _ = lrun(e, "lf2-kitswitch", snap, c, t + 150, ev, extra=test_poke(e, snap, T_MIR | T_CMP, 1 << 2))
    k2 = kit_of(e, s)
    a = sym(e, "lf2")
    cfgw = [w16(e, s, sym(e, "lf2_cfg") + 2 * i) for i in range(104)]
    want = [w for x in range(13) for w in (rc[x] if x in (2, 7, 11) else
                                           [w16(e, s, a + LF2["tab"] + 2 * (8 * (13 * k2 + x) + i)) for i in range(8)])]
    ck("kitswitch: the active kit is the next one", k2 == k + 1, (k, k2))
    ck("kitswitch: kit_lag 0, the copy's kit the active one, lf2_cfg its table, the mask 2 7 11",
       lpeek(e, s, "kit_lag") == 0 and lpeek(e, s, "kit") == k2 and cfgw == want and
       U.Emu.u32(e, s, sym(e, "lf2_rm") + 8) == (1 << 2 | 1 << 7 | 1 << 11), (lpeek(e, s, "kit_lag"), lpeek(e, s, "kit")))
    lo, st1, r0, r1 = src_of(e, s)
    print(f"    t_n {lpeek(e, s, 't_n')}, t_mis {lpeek(e, s, 't_mis')}, t_misr {lpeek(e, s, 't_misr')}, first at block "
          f"{lpeek(e, s, 't_first')}; the end at {U.Emu.u32(e, s, S.BLOCKS)}; random words LFO 1 "
          f"{U.Emu.u32(e, s, r0):08x} {U.Emu.u32(e, s, r1):08x}, LFO 2 {e.peek(s, sym(e, 'lf2_rm'), 8).hex()}")
    ck("kitswitch: t_mis 0 on track 2 across the switch (the random fields aside), LFO 2 ran", lpeek(e, s, "t_mis") == 0 and
       (lpeek(e, s, "t_n") or 0) > 1000, (lpeek(e, s, "t_n"), lpeek(e, s, "t_mis"), lpeek(e, s, "t_misr")))


def fade_check(e, name, rows, addr, t0):
    """rows [(M, [lf2.runs, the word's aligned long])]: the stop (the last row whose runs moved) at or after t0, well before
    the end; the word moved before it; after it no run, the word at the base (the window's last value) within 32 blocks
    (4.3 M; rows print whole M) with values between (a fade, not a step)"""
    sh = 16 if addr % 4 == 0 else 0
    runs = [(m, v[0]) for m, v in rows]
    x = [(m, v[1] >> sh & 0xffff) for m, v in rows]
    ch = [runs[i][0] for i in range(1, len(runs)) if runs[i][1] != runs[i - 1][1]]
    stop = ch[-1] if ch else None
    end = rows[-1][0] if rows else None
    ck(f"{name}: LFO 2 ran, then stopped at or after the cause ({t0} M), well before the window's end", stop is not None and
       t0 <= stop <= end - 30, (stop, t0, end))
    if stop is None:
        return
    base = x[-1][1]
    moving = {v for m, v in x if stop - 20 <= m < stop}
    off = [(m, v) for m, v in x if m > stop and v != base]
    ck(f"{name}: LFO 2 moved the word before the stop", len(moving) > 3, len(moving))
    ck(f"{name}: after the stop the base within 32 blocks, with values between (a fade)",
       (not off or off[-1][0] <= stop + 5) and len({v for m, v in off}) >= 2, (stop, off[:2], off[-1:], base))


def live(e, name, play=False, tracks=(0,)):
    snap, c = closed(e, play, list(tracks))
    kit = kit_of(e, snap)
    s, _, _ = lrun(e, name + "-on", snap, c, 30, [(5, "usb", m_kit(kit, {t: PITCH for t in tracks}))])
    return s, c + 30, kit


def t_drop(e):
    """the port drops: the clone stops, stop_why 1, a fade to the base"""
    if not has_lf2(e, "drop"):
        return
    s, c, kit = live(e, "lf2-drop")
    addr = EFF + 2 * g_of(0, 10)
    t0 = 40
    s2, rows, _ = lrun(e, "lf2-drop", s, c, 200, [], extra=G.gone(c + e.lead(s), t0, 150),
                       peek=[sym(e, "lf2") + LF2["runs"], addr & ~3], every=0.1)
    fade_check(e, "drop", rows, addr, t0)
    ck("drop: stop_why 1, on 0", lpeek(e, s2, "stop_why") == 1 and lpeek(e, s2, "on") == 0,
       (lpeek(e, s2, "stop_why"), lpeek(e, s2, "on")))


def t_hello(e):
    """a new link (pmo.hello_n stepped): stop, stop_why 2, a fade; still off later"""
    if not has_lf2(e, "hello"):
        return
    s, c, kit = live(e, "lf2-hello")
    a = elek_sym(e, M26 + "pmo")
    hn = U.Emu.u32(e, s, a + PMO_HELLO_N)
    addr = EFF + 2 * g_of(0, 10)
    # the poke at the run's start: the stop in its first block; the 30 M before it come from the "on" run's last rows
    s0, rows0, _ = lrun(e, "lf2-hello-ref", s, c, 30, [], peek=[sym(e, "lf2") + LF2["runs"], addr & ~3], every=0.1)
    s2, rows, _ = lrun(e, "lf2-hello", s0, c + 30, 150, [], extra=["--poke", f"{a + PMO_HELLO_N:x}={hn + 1:08x}"],
                       peek=[sym(e, "lf2") + LF2["runs"], addr & ~3], every=0.1)
    rows = [(m - 30, v) for m, v in rows0] + rows
    fade_check(e, "hello", rows, addr, 0)
    ck("hello: stop_why 2, on 0 (no table since: off)", lpeek(e, s2, "stop_why") == 2 and lpeek(e, s2, "on") == 0,
       (lpeek(e, s2, "stop_why"), lpeek(e, s2, "on")))


def t_rehello(e):
    """3C 01 01 while live: no stop"""
    if not has_lf2(e, "rehello"):
        return
    s, c, kit = live(e, "lf2-rehello")
    r0 = lpeek(e, s, "runs")
    pre = sym(e, "lf2_pre")
    os.environ["US_EMU_COUNT"] = f"{pre:x}"
    try:
        s2, _, _ = lrun(e, "lf2-rehello", s, c, 300, [(20, "usb", F.REHELLO)])
    finally:
        os.environ.pop("US_EMU_COUNT", None)
    n = (lpeek(e, s2, "runs") or 0) - (r0 or 0)
    ck("rehello: a hello came", bool(hellos(e.sent)), len(hellos(e.sent)))
    ck("rehello: no stop: runs every block (>= 2200 of 2250), on 1, stop_why 0", n >= 2200 and lpeek(e, s2, "on") == 1 and
       lpeek(e, s2, "stop_why") == 0, (n, lpeek(e, s2, "on"), lpeek(e, s2, "stop_why")))
    ck("rehello: the steady block (no test bit) runs without the slow path: lf2_pre entered at most 10 times in 2250 blocks",
       e.counts.get(pre) is not None and e.counts[pre] <= 10, e.counts.get(pre))


def t_room(e):
    """the gate opens (OFF; the self-clear): no clone call unless closed; stop in the first flush block; a fade"""
    if not has_lf2(e, "room"):
        return
    addr = EFF + 2 * g_of(0, 10)
    fa = G.state_word(e)
    for play in (False, True):
        nm = f"room {'play' if play else 'stop'}"
        s, c, kit = live(e, f"lf2-room-{int(play)}", play)
        t0 = 40
        s2, rows, _ = lrun(e, f"lf2-room-{int(play)}", s, c, 200, [(t0, "usb", F.OFF)],
                           peek=[sym(e, "lf2") + LF2["runs"], addr & ~3, fa], every=0.1, extra=test_poke(e, s, T_CMP))
        fl = [m for m, v in rows if G.st_of(v[2]) == 2]
        r2 = [(m, v[:2]) for m, v in rows]
        fade_check(e, nm, r2, addr, t0)
        ck(f"{nm}: stop_why 3, open_runs 0, the gate flushing or open at the end", lpeek(e, s2, "stop_why") == 3 and
           lpeek(e, s2, "open_runs") == 0 and G.gpeek(e, s2, "state") != 1, (lpeek(e, s2, "stop_why"), lpeek(e, s2, "open_runs")))
        ran_open = [m for m, v in rows if G.st_of(v[2]) != 1 and m > (fl[0] if fl else t0) + 1]
        runs_open = {v[0] for m, v in rows if m in ran_open}
        ck(f"{nm}: no run in any block after the first flush block (runs still)", len(runs_open) <= 1, sorted(runs_open)[:3])
    # the self-clear: no FX request for 10 s
    s, c, kit = live(e, "lf2-room-quiet")
    s2 = e.run("lf2-room-quiet", 2200, [], save=True, snap=s, start=c, extra=test_poke(e, s, T_CMP))
    ck("room quiet: the self-clear opened the gate; LFO 2 stopped (stop_why 3), open_runs 0, on 0",
       G.gpeek(e, s2, "state") != 1 and lpeek(e, s2, "stop_why") == 3 and lpeek(e, s2, "open_runs") == 0 and
       lpeek(e, s2, "on") == 0, (G.gpeek(e, s2, "state"), lpeek(e, s2, "stop_why"), lpeek(e, s2, "on")))
    # the control: test bit 64 lets the slow path run with the gate open; open_runs must count those runs
    s, c, kit = live(e, "lf2-room-ctl")
    s2, _, _ = lrun(e, "lf2-room-ctl", s, c, 100, [(40, "usb", F.OFF)], extra=test_poke(e, s, T_CMP | T_OPEN))
    n = lpeek(e, s2, "open_runs") or 0
    ck("room control (test bit 64: runs with the gate open): open_runs counts them (> 100)", n > 100 and
       G.gpeek(e, s2, "state") != 1, (n, G.gpeek(e, s2, "state")))


def t_fadebound(e):
    """a ROOM stop's fade, a 0D turning the fading track off within it: the fade writes the track's own word only"""
    if not has_lf2(e, "fadebound"):
        return
    a = sym(e, "lf2")
    pk = [a + LF2["fade_n"], a + LF2["gen"], a + LF2["runs"]]
    t0 = 20
    for t, g in ((12, g_of(12, 127)), (0, g_of(0, 127))):
        s, c, kit = live(e, f"lf2-fb-{t}", tracks=(t,))
        _, rows, _ = lrun(e, f"lf2-fb-{t}-ref", s, c, 50, [(t0, "usb", F.OFF)], peek=pk, every=0.1)
        fs = [m for m, v in rows if v[0]]
        ck(f"fadebound {t}: the ROOM stop fades (fade_n set after OFF)", bool(fs), rows[-3:])
        if not fs:
            continue
        # the 0D 1 M into the fade (32 blocks, 4.3 M); the watched run starts 1 M after it, the fade still on and the
        # table copied (the watch log keeps 40 writes: the OS writes these words too, so the window is short)
        n = fs[0] + 2
        s1, _, _ = lrun(e, f"lf2-fb-{t}-0d", s, c, n, [(t0, "usb", F.OFF), (fs[0] + 1, "usb", m_one(kit, t, OFFW))])
        fn, gen, seen = lpeek(e, s1, "fade_n"), lpeek(e, s1, "gen"), lpeek(e, s1, "gen_seen")
        ck(f"fadebound {t}: at the watched run's start the fade is on (fade_n > 2), the 0D's table copied (gen_seen = "
           f"gen), on 1, stop_why 3", fn > 2 and gen == seen and gen > 2 and lpeek(e, s1, "on") == 1 and
           lpeek(e, s1, "stop_why") == 3, (fn, gen, seen, lpeek(e, s1, "on"), lpeek(e, s1, "stop_why")))
        wa = (EFF + 2 * g) & ~3
        s2, _ = wrun(e, f"lf2-fb-{t}", s1, c + n, 2, peek=pk, extra=["--watch", f"{wa:x}"], env={"DTEMU_NO_JIT": "1"})
        w = watched(e)
        mine = [x for x in w if x[0] >= MOD_LO]
        print(f"    track {t}: the word g {g} ({EFF + 2 * g:#x}): {len(w)} writes logged, by the mods' code: "
              f"{[(hex(p), hex(ad), n, hex(v)) for p, ad, n, v in mine[:4]]}")
        ck(f"fadebound {t}: the fade ran on in the watched run (fade_n down to 0)", lpeek(e, s2, "fade_n") < fn,
           (fn, lpeek(e, s2, "fade_n")))
        where = "past the effective words" if t == 12 else "track 3's word 1"
        ck(f"fadebound {t}: no write by the mods' code to g {g} ({where}); fewer than 40 writes logged (the log is whole)",
           not mine and len(w) < 40, (len(w), mine[:4]))
        fade_kit(e, t, g, s, c, kit)


def fade_kit(e, t, g, s, c, kit):
    """fadebound's kit route: LOAD KIT, within the ROOM stop's fade, to the next kit, whose table has track t off (DST
    127): the copy for that kit keeps the fading track's word (gd[t].g, PITCH's DST 10 word, never g), the fade goes on
    on it to its end. The kit changes at the last YES's release, the stop comes at a UI tick after OFF (the tick writes
    the gate's want; a tick held up by the load would stop it with the copy, not before): a reference run with OFF
    during the last YES finds the stop's block, the run releases YES 2 M after it (the fade lasts 4.3 M). On track 12 a
    write watch on g over the whole run (nothing else writes there): no write from the mods' code. (Track 0's g, track
    3's word 1, the OS writes twice a block: more than the watch log's 40 in one run.)"""
    a = sym(e, "lf2")
    own = g_of(t, 10)
    pk = [a + LF2["fade_n"], a + LF2["kit"], a + LF2["loads"], a + LF2["gd"] + 4 * t, (EFF + 2 * own) & ~3]
    menu, end = kit_load(60)
    last = menu[-1][0]
    ev = [(5, "usb", m_kit(kit + 1, {t: OFFW})), (last - 4, "usb", F.OFF)] + menu
    _, rows, _ = lrun(e, f"lf2-fbk-{t}-ref", s, c, last + 20, ev[:-1] + [(last, "press", "YES:20M")], peek=pk[:1], every=0.1)
    st = next((m for m, v in rows if v[0]), None)
    hold = None if st is None else max(2, st + 2 - last)
    ck(f"fadebound kit {t}: the stop's fade starts while the last YES is held (reference run), early enough to release it "
       "2 M on, within the fade", st is not None and hold <= 20 and st + 3 >= last + hold, (st, last, hold))
    if st is None or hold > 20 or st + 3 < last + hold:
        return
    ev = ev[:-1] + [(last, "press", f"YES:{hold}M")]
    wa = (EFF + 2 * g) & ~3
    watch = ["--watch", f"{wa:x}"] if t == 12 else []
    s2, r = wrun(e, f"lf2-fbk-{t}", s, c, last + hold + 8, ev, peek=pk, extra=watch,
                 env={"DTEMU_NO_JIT": "1"} if watch else None)
    sw = next((i for i, (m, v) in enumerate(r) if v[1] == kit + 1), None)
    sh = 16 if own % 2 == 0 else 0
    after = [v[4] >> sh & 0xffff for m, v in r[sw or 0:] if v[0]] if sw else []
    print(f"    kit route, track {t}: the stop at {st} M, YES released at {last + hold} M, the copy for kit {kit + 1} at "
          f"{r[sw][0] if sw else None} M; fade_n around it {[v[0] for m, v in r[max(0, (sw or 0) - 2):(sw or 0) + 3]]}; "
          f"gd[{t}].g {sorted({v[3] >> 16 for m, v in r if v[0]})} while fading; the word {own} while fading after it: "
          f"{len(set(after))} values")
    ck(f"fadebound kit {t}: the copy for the new kit came within the fade (fade_n set before and after it, loads one more)",
       bool(sw) and r[sw - 1][1][0] > 0 and r[sw][1][0] > 0 and r[sw][1][2] == r[sw - 1][1][2] + 1,
       r[max(0, (sw or 0) - 1):(sw or 0) + 1])
    ck(f"fadebound kit {t}: gd[{t}].g the track's own word {own} while fading (kept at the copy, not {g}; the fade's last "
       "block sets every g anew)", all(v[3] >> 16 == own for m, v in r if v[0]) and any(v[0] for m, v in r),
       sorted({v[3] >> 16 for m, v in r if v[0]}))
    ck(f"fadebound kit {t}: the fade went on on that word after the copy (values between) to its end (fade_n 0); off, "
       "stop_why 3", len(set(after)) >= 2 and r and r[-1][1][0] == 0 and lpeek(e, s2, "on") == 0 and
       lpeek(e, s2, "stop_why") == 3, (len(set(after)), r[-1][1] if r else None, lpeek(e, s2, "stop_why")))
    if watch:
        w = watched(e)
        mine = [x for x in w if x[0] >= MOD_LO]
        ck(f"fadebound kit {t}: no write by the mods' code to g {g} over the run; fewer than 40 writes logged",
           not mine and len(w) < 40, (len(w), mine[:4]))


def t_kitnone(e):
    """LFO 2 live; LOAD KIT the next, which has no table: a step (no fade), no run after, on 1; a table restarts it"""
    if not has_lf2(e, "kitnone"):
        return
    snap, c = closed(e, True, [0])
    k = kit_of(e, snap)
    a = sym(e, "lf2")
    ev, t = kit_load(60)
    ev = [(5, "usb", m_kit(k, {0: PITCH}))] + ev
    s, rows, _ = lrun(e, "lf2-kitnone", snap, c, t + 100, ev, peek=[a + LF2["runs"], a + LF2["fade_n"], ACTIVE_KIT], every=0.5)
    k2 = kit_of(e, s)
    sw = [m for m, v in rows if v[2] & 127 != k]
    ck("kitnone: the active kit is the next one", k2 == k + 1 and bool(sw), (k, k2))
    if not sw:
        return
    r_sw = [v[0] for m, v in rows if m >= sw[0] + 2]
    ck("kitnone: LFO 2 ran before the switch, not after it (runs still)", (rows[0][1][0] or 0) < r_sw[0] and
       len(set(r_sw)) == 1, (rows[0][1][0], r_sw[:1], r_sw[-1:]))
    ck("kitnone: a step: no fade (fade_n 0 in every row), on 1, stop_why 0, live 0", all(v[1] == 0 for m, v in rows) and
       lpeek(e, s, "on") == 1 and lpeek(e, s, "stop_why") == 0 and lpeek(e, s, "live") == 0,
       ([m for m, v in rows if v[1]][:3], lpeek(e, s, "on"), lpeek(e, s, "stop_why"), lpeek(e, s, "live")))
    r0 = lpeek(e, s, "runs")
    s2, _, _ = lrun(e, "lf2-kitnone-2", s, c + t + 100, 60, [(5, "usb", m_one(k2, 0, PITCH))])
    ck("kitnone: a table for the new kit starts LFO 2 again", (lpeek(e, s2, "runs") or 0) > (r0 or 0) + 300,
       (r0, lpeek(e, s2, "runs")))


LF2_STACK = 32


def a7_of(e):
    m = re.search(r"^a: (.*)$", e.log, re.M)
    return int(m.group(1).split()[7], 16) if m else None


def t_stack(e):
    """the clone's pass entered at most LF2_STACK bytes deeper than LFO 1, in the same block"""
    if not has_lf2(e, "stack"):
        return
    s, c, kit = live(e, "lf2-stack", tracks=(0,))
    code = sym(e, "lf2_code")
    s1 = G.brk(e, "lf2-stack-clone", s, c, code + LF2_PASS, length=50)
    sp_c = a7_of(e) if s1 else None
    s2 = G.brk(e, "lf2-stack-lfo1", s1, c, LFO1, length=5) if s1 else None
    sp_1 = a7_of(e) if s2 else None
    d = None if None in (sp_c, sp_1) else sp_1 - sp_c
    print(f"    sp at the clone's pass {sp_c and hex(sp_c)}, at LFO 1's entry in the same block {sp_1 and hex(sp_1)}: "
          f"LFO 2 adds {d} bytes")
    ck(f"stack: the clone's pass at most {LF2_STACK} bytes deeper than LFO 1 (the same block)", d is not None and
       0 < d <= LF2_STACK, (sp_c, sp_1, d))


BOOT_PRESS = [(2600, "press", "YES"), (3000, "press", "NO"), (3400, "press", "NO"), (3800, "press", "NO")]


def cold_break(e, name, env=None):
    """a cold boot (us_base's presses) to lf2_make's entry -> its snapshot and clock, or (None, None)"""
    at = sym(e, "lf2_make")
    ck(f"{name}: the build has lf2_make", at is not None)
    if at is None:
        return None, None
    s = e.run(name + "-break", 4400, BOOT_PRESS, save=True, cold=True, host=False, extra=["--break", f"{at:x}"], env=env)
    m = re.search(r"BREAK at 0x%08x.* at (\d+)M" % at, e.log) or re.search(r"(\d+)M pc=%08x" % at, e.log)
    hit = "BREAK at 0x%08x" % at in e.log
    ck(f"{name}: the cold boot reached lf2_make", hit, e.log[-300:])
    clk = int(m.group(1)) if m else None
    if clk is None:
        x = re.findall(r"^\s*(\d+)M pc=", e.log, re.M)
        clk = int(x[-1]) if x else None
    return (s if hit else None), clk


def t_refuse(e):
    """a cold boot to lf2_make: why 1 (the expected hash; a running byte), 2 (random words 0 / 0), 3 (the read-back),
    4 (no clone): refused"""
    if not has_lf2(e, "refuse"):
        return
    s, clk = cold_break(e, "lf2-refuse")
    if not s:
        return
    k = sym(e, "lf2_k")
    h = U.Emu.u32(e, s, k + 4)
    lo, st1, r0, r1 = src_of(e, s)
    op = lo + 0x2c                       # the pass's settings base operand (a long, aligned)
    ov = U.Emu.u32(e, s, op)
    lw = bytearray(e.peek(s, sym(e, "lf2"), 4))
    lw[3] = T_RBK
    cases = (("1", 1, ["--poke", f"{k + 4:x}={h ^ 1:08x}"], None),
             ("1src", 1, ["--poke", f"{op:x}={ov ^ 0x10:08x}"], ["--poke", f"{op:x}={ov:08x}"]),
             ("2", 2, ["--poke", f"{r0:x}=00000000", "--poke", f"{r1:x}=00000000"], None),
             ("3", 3, ["--poke", f"{sym(e, 'lf2'):x}={bytes(lw).hex()}"], None),
             ("4", 4, ["--poke", f"{k:x}=00000000"], None))
    for nm, why, pk, back in cases:
        n = f"lf2-refuse-{nm}"
        ev = [(t - clk, kind, v) for t, kind, v in BOOT_PRESS if t > clk]
        ev += [(6000 - clk, "usb", cmd(0x0d, 1, 0, 0, *enc(PITCH))), (6100 - clk, "usb", stat_msg())]
        if back:   # the running byte changed for lf2_make only (2 M: it runs at the break), then restored
            s1 = e.run(n + "-a", 2, [], save=True, snap=s, start=clk, extra=pk)
            ck(f"refuse {nm}: lf2_make ran with the running byte changed: why {why}", lpeek(e, s1, "why") == why,
               lpeek(e, s1, "why"))
            s2 = e.run(n, 6500 - clk - 2, [(x - 2, kind, v) for x, kind, v in ev], save=True, snap=s1, start=clk + 2,
                       extra=back)
            ck(f"refuse {nm}: the running byte back as stock's", U.Emu.u32(e, s2, op) == ov, hex(U.Emu.u32(e, s2, op)))
        else:
            s2 = e.run(n, 6500 - clk, ev, save=True, snap=s, start=clk, extra=pk)
        ok, w = lpeek(e, s2, "ok"), lpeek(e, s2, "why")
        ck(f"refuse {nm}: ok 0, why {why}", ok == 0 and w == why, (ok, w))
        hs = hellos(e.sent)
        ck(f"refuse {nm}: a hello came, caps3 without bit 5", hs and not any(m[11] & CAPS3_LF2 for m in hs), [m[11] for m in hs])
        ck(f"refuse {nm}: 0D refused 2D 10 0D 2", acks(e.sent) == [2], acks(e.sent))
        st = stats(e.sent)
        ck(f"refuse {nm}: 07 shows refused (flags bit 1, not ok) and why", st and len(st[0]) == 12 and st[0][8] & 3 == 2 and
           st[0][11] == why, [list(x) for x in st])
        a0 = e.peek(s, st1, 520)
        ck(f"refuse {nm}: LFO 1 runs (its state advanced)", e.peek(s2, st1, 520) != a0)


def overlay(e, snap, writes):
    """--poke args for byte strings {addr: bytes} laid over the snapshot's words"""
    words = {}
    for a, b in writes.items():
        for i, x in enumerate(b):
            w = (a + i) & ~3
            if w not in words:
                words[w] = bytearray(e.peek(snap, w, 4))
            words[w][(a + i) - w] = x
    out = []
    for w, b in sorted(words.items()):
        out += ["--poke", f"{w:x}={bytes(b).hex()}"]
    return out


def t_page(e):
    """LFO 2's page edits run LFO 2 (no table from the host): see the doc's "page" """
    if not has_lf2(e, "page") or sym(e, "lf2p") is None:
        ck("page: the build has LFO 2's page (lf2p)", False)
        return
    snap, c = closed(e, False)
    kit = kit_of(e, snap)
    a = sym(e, "lf2")
    tab = a + LF2["tab"] + 2 * 104 * kit
    ev = [(5, "press", "LFO"), (65, "press", "LFO"), (140, "turn", ("3:+5", 8, 8)), (230, "turn", ("7:+5", 8, 8))]
    s1, rows, stamped = lrun(e, "lf2-page", snap, c, 500, ev, peek=[a + LF2["runs"], tab + 4], every=1)
    w = [w16(e, s1, tab + 2 * k) for k in range(8)]
    d = w[3] >> 8
    cfg = [w16(e, s1, sym(e, "lf2_cfg") + 2 * k) for k in range(8)]
    m = w16(e, s1, a + LF2["mask"] + 2 * kit)
    l1 = [w16(e, s1, 0x8000e5b0 + 2 + 2 * k) for k in range(8)]
    l10 = [w16(e, snap, 0x8000e5b0 + 2 + 2 * k) for k in range(8)]
    s2, rows2, _ = lrun(e, "lf2-page-run", s1, c + 500, 200, [], peek=[a + LF2["runs"], EFF + 2 * g_of(0, d) & ~3], every=1)
    runs = [r[1][0] for r in rows]
    step = [rows[i][0] for i in range(1, len(runs)) if runs[i] != runs[i - 1]]
    sh = 16 if (EFF + 2 * g_of(0, d)) % 4 == 0 else 0
    eff = [r[1][1] >> sh & 0xffff for r in rows2]
    rep = [mm for _, mm in stamped if mm[4:7] == bytes([0x2d, 1, 0x17])]
    last = rep[-1] if rep else b""
    words = [((last[9 + 2 * k] << 7 | last[10 + 2 * k]) << 1) for k in range(8)] if len(last) == 26 else []
    print(f"  kit {kit}: table {[hex(x) for x in w]}, lf2_cfg {[hex(x) for x in cfg]}, mask {m:#x}, on {lpeek(e, s1, 'on')}; "
          f"runs from M {step[:1]} (+{runs[-1] - runs[0]}), then +{lpeek(e, s2, 'runs') - runs[-1]} in 200 M; the word "
          f"g {g_of(0, d)}: {len(set(eff))} values {min(eff):#x}..{max(eff):#x}; 17s {len(rep)}, the last {words}")
    ck("page: DST on a destination of BD's list (index 9..41), DEP up, the other words the boot's defaults",
       9 <= d <= 41 and w[7] > 0x4000 and w[:3] + w[4:7] == [0x400, 0, 0, 0x7000, 0x4000, 0], w)
    ck("page: the kit's mask has track 0, on 1, lf2_cfg the table's words", m & 1 and lpeek(e, s1, "on") == 1 and cfg == w,
       (m, cfg))
    ck("page: the clone runs from the DST edit (140 M on), not before; every block after (>= 1450 of 1500 in 200 M)",
       step and step[0] >= 140 and lpeek(e, s2, "runs") - runs[-1] >= 1450, (step[:3], runs[-1], lpeek(e, s2, "runs")))
    ck("page: the word LFO 2 moves (g 26 + DST) takes many values", len(set(eff)) >= 10, sorted(set(eff))[:12])
    ck("page: LFO 1's words as before the page", l1 == l10, (l1, l10))
    ck("page: the Rytm reported the edit (2D 01 17, kit and track 0, the table's words; the wire's v = w >> 1 drops a fine "
       "DEP's lowest bit)", len(last) == 26 and last[7] == kit and last[8] == 0 and words == [x & ~1 for x in w], (rep[-2:], w))


def t_cache(e):
    """lf2_make again under the 8 KB cache model, then LFO 2 on [0..3]: no stale fetch in the clone; the no-push control
    shows them"""
    if not has_lf2(e, "cache"):
        return
    rows = mset("A")
    code, head = sym(e, "lf2_code"), sym(e, "lf2_head")
    st = sym(e, "st")
    res = {}
    # the unit's model (8 KB: the MCF54418's 128 sets) and a 32 KB one, where an unpushed line stays dirty long enough
    # for the first block to fetch it (in the 8 KB model the UI task's traffic evicts it first: no control there)
    for kb, ctl in ((8, False), (32, False), (32, True)):
        env = {"DTEMU_CACHE": "log", "DTEMU_CACHE_KB": str(kb)}
        n = f"lf2-cache-{kb}-{int(ctl)}"
        # Snapshots carry no cache, and a run from a cold boot's snapshot stalls under the cache model, so the clone is
        # made again in a run from the base: 0026's st.init poked 0 makes its next tick the boot's last one again (lf2_make:
        # the copy rewritten, pushed and the I-cache invalidated, as at boot, over the image's zeros; with test 16 not
        # pushed. The boot's earlier ticks, lf2p's table fill and ram_init / fxg_check, are not redone: the rows poked
        # below stay). lf2.ok poked 0 with the tables, on, G_LF2, FX OFFLOAD's mode and the gate's
        # want: the interrupt enters the clone from the first block after lf2_make sets ok, while a line it did not push
        # would still be dirty. The results come from the log (dirty lines are not in a snapshot): the stale fetches
        # and the clone's visits.
        test = T_MIR | T_CMP | T_NORND | (T_NOPUSH if ctl else 0)
        a, fx, gate, kit = sym(e, "lf2"), sym(e, "fxo"), elek_sym(e, "rytm-sidecar:hook_gate"), kit_of(e, e.snap)
        wr = {st: bytes(4), a: bytes([0, 0, 1, test]), a + LF2["gen"]: (2).to_bytes(4, "big"),
              a + LF2["t_cmp"]: (0xf).to_bytes(4, "big"), a + LF2["mask"] + 2 * kit: (0xf).to_bytes(2, "big"),
              a + LF2["tab"] + 208 * kit: b"".join(w.to_bytes(2, "big") for t in range(4) for w in rows[t]),
              fx + F.FXO["mode"]: (1).to_bytes(4, "big"), gate: bytes([1]), sym(e, "fxg") + G.FXG["want"]: bytes([1]),
              code: bytes(880)}   # the clone's memory zeros, as in the image at boot
        e.run(n, 300, [], extra=overlay(e, e.snap, wr), env=env,
              count=[code + 0x1c, sym(e, "lf2_push"), sym(e, "lf2_inv")])
        found = re.findall(r"cache: stale (\w+) line ([0-9a-f]+) first pc ([0-9a-f]+) x(\d+)", e.log)
        mine = [x for x in found if code <= int(x[1], 16) < head + 64]
        res[(kb, ctl)] = dict(visits=e.counts.get(code + 0x1c, 0), push=e.counts.get(sym(e, "lf2_push"), 0),
                        inv=e.counts.get(sym(e, "lf2_inv"), 0), stale=len(found), mine=mine)
        print(f"    {n}: {res[(kb, ctl)]}")
    for kb in (8, 32):
        a = res[(kb, False)]
        ck(f"cache {kb} KB: the clone made again (push and invalidate once) and run (>= 500 visits)",
           a["push"] == 1 and a["inv"] == 1 and a["visits"] >= 500, a)
        ck(f"cache {kb} KB: no stale instruction fetch in the clone or its loop stub", not a["mine"], a["mine"][:4])
    b = res[(32, True)]
    ck("cache control (32 KB, no push): a stale fetch in the clone (the test sees a missing push)", b["push"] == 0 and
       bool(b["mine"]), b)


# ---- the cost (timing emulator)
BARS = (("1 track (0)", (0,), 21.0), ("1 track (11)", (11,), 21.0), ("4 tracks", (0, 1, 2, 3), 36.0),
        ("12 tracks", tuple(range(12)), 50.0), ("2/7/11", (2, 7, 11), 35.0))
OFF_BAR, NONE_BAR = 0.3, 0.5
OFF_INS = 10                             # off over OFF_BAR: layout when the instructions a block are within +- this of the
                                         # base's (fxg's ISR_TOL)


TGT = 0x8000e57c                         # the kit's target words (u16), g = 26 + 42 t + w: LFO 1's settings at w 1..8


def lfo1_pokes(tracks):
    """--poke args: LFO 1 on PITCH's settings on `tracks` (the target words; the OS carries them into the effective)"""
    px = []
    for t in tracks:
        a = TGT + 2 * (26 + 42 * t + 1)
        for i in range(0, 8, 2):
            px += ["--poke", f"{a + 2 * i:x}={PITCH[i]:04x}{PITCH[i + 1]:04x}"]
    return px


def t_cost(e):
    """the audio interrupt's us a block: off against LFO2_BASE, on against off"""
    why = F.timing_missing()
    if why:
        raise S.NoTiming(why)
    shim = S.cost_shim(e)
    has_lf2(e, "cost")
    base = os.environ.get("LFO2_BASE")
    ck("cost: LFO2_BASE names the build before LFO 2 (its base made)", bool(base), "set LFO2_BASE=TAG")
    os.makedirs(os.path.join(U.ROOT, "build", "suites"), exist_ok=True)
    log = open(os.path.join(U.ROOT, "build", "suites", f"lfo2-cost-{e.tag}.log"), "w")

    def win(x, name, snap, c, extra=()):
        r = S.trun(x, shim, f"lf2-cost-{x.tag}-{name.replace(' ', '-').replace('/', '-')}", S.COST_W, fn=S.ISR, end=S.ISR_END,
                   snap=snap, start=c, save=True, extra=list(extra))
        line = f"{x.tag} {name}: {r.get('us')} us a block, {r.get('ins')} instr, runs {lpeek(x, r['snap'], 'runs') if r.get('snap') else None}"
        print("    " + line)
        log.write(line + "\n")
        log.flush()
        return r

    def pre(x, name, stop, sc, play, close, msg=None):
        ev = ([(G.ON_AT, "usb", F.ON)] if close else []) + ([(50, "press", "PLAY")] if play else []) + \
             ([(60, "usb", msg(kit_of(x, stop)))] if msg else [])
        return x.run(f"lf2-cost-pre-{name.replace('/', '-')}", 150, ev, save=True, snap=stop, start=sc), sc + 150

    res = {}
    for x in ([Emu(base)] if base else []) + [e]:
        stop, sc = S.level_states(x, "A")[0][1:]
        for play in (False, True):
            stn = "A play" if play else "A stop"
            for close in (True, False):
                sn, c = pre(x, f"{x.tag}-{int(play)}-{int(close)}", stop, sc, play, close)
                res[(x.tag, stn, close)] = win(x, f"{stn} {'closed' if close else 'open'} off", sn, c)
                if close and x is not e:   # the control: LFO 1 on the same settings (its target words), no LFO 2
                    for n, tracks, bar in (BARS[0], BARS[2]):
                        res[("lfo1", n, stn)] = win(x, f"{stn} closed LFO 1 {n}", sn, c, lfo1_pokes(tracks))
                for n, tracks, bar in BARS:
                    sn, c = pre(x, f"{x.tag}-{int(play)}-{n}", stop, sc, play, True,
                                lambda k, tr=tracks: m_kit(k, {t: PITCH for t in tr}))
                    res[(n, stn)] = win(x, f"{stn} closed {n}", sn, c)
                sn, c = pre(x, f"{x.tag}-{int(play)}-none", stop, sc, play, True, lambda k: m_kit((k + 1) & 127, {0: PITCH}))
                res[("none", stn)] = win(x, f"{stn} closed, a table for another kit only", sn, c)
    for stn in ("A stop", "A play"):
        for close in (True, False):
            r, rb = res.get((e.tag, stn, close)), res.get((base, stn, close))
            ok = r and rb and None not in (r.get("us"), rb.get("us"), r.get("ins"), rb.get("ins"))
            lay = ok and r["us"] - rb["us"] > OFF_BAR and abs(r["ins"] - rb["ins"]) <= OFF_INS
            if ok:
                line = (f"{stn} {'closed' if close else 'open'} off: {r['us'] - rb['us']:+.2f} us, {r['ins'] - rb['ins']:+.1f} "
                        f"instructions a block ({r['ins']} vs {rb['ins']}){': layout' if lay else ''}")
                print("    " + line)
                log.write(line + "\n")
            ck(f"cost {stn} {'closed' if close else 'open'}: LFO 2 off within +{OFF_BAR} us of LFO2_BASE, or over it with "
               f"the instructions a block within +-{OFF_INS} of its (equal: layout)", ok and (r["us"] - rb["us"] <= OFF_BAR or lay),
               (r and r.get("us"), rb and rb.get("us"), r and r.get("ins"), rb and rb.get("ins")))
        r0 = res[(e.tag, stn, True)]
        for n, tracks, bar in BARS:
            r = res[(n, stn)]
            ok = None not in (r.get("us"), r0.get("us"))
            ck(f"cost {stn}: {n}: at most +{bar:g} us a block over LFO 2 off", ok and r["us"] - r0["us"] <= bar and
               (lpeek(e, r["snap"], "runs") or 0) > 0, (r.get("us"), r0.get("us"), ok and round(r["us"] - r0["us"], 2)))
        for n in (BARS[0][0], BARS[2][0]):
            r1, rb = res.get(("lfo1", n, stn)), res.get((base, stn, True))
            if r1 and rb and None not in (r1.get("us"), rb.get("us")):
                own = res[(n, stn)]["us"] - r0["us"] - (r1["us"] - rb["us"])
                line = (f"{stn}: {n}: LFO 1 on the same settings in {base}: +{r1['us'] - rb['us']:.2f} us (the stock's own "
                        f"work on the moving words); LFO 2's own: +{own:.2f} us (printed, not judged)")
                print("    " + line)
                log.write(line + "\n")
        r = res[("none", stn)]
        ck(f"cost {stn}: nothing active (a table for another kit): at most +{NONE_BAR} us", None not in (r.get("us"), r0.get("us"))
           and r["us"] - r0["us"] <= NONE_BAR, (r.get("us"), r0.get("us")))
    log.close()


def t_budget(e):
    """project B playing, closed, LFO 2 on 12 pitch tracks: no block over the open twin's worst + FL_BAR"""
    why = F.timing_missing()
    if why:
        raise S.NoTiming(why)
    shim = S.cost_shim(e)
    if not has_lf2(e, "budget"):
        return
    stop, sc = S.level_states(e, G.BUDGET_PROJ)[0][1:]
    k = kit_of(e, stop)
    cl = e.run("lf2-bud-pre-closed", 150, [(G.ON_AT, "usb", F.ON), (50, "press", "PLAY"),
                                           (60, "usb", m_kit(k, {t: PITCH for t in range(12)}))], save=True, snap=stop, start=sc)
    op = e.run("lf2-bud-pre-open", 150, [(50, "press", "PLAY")], save=True, snap=stop, start=sc)
    c = sc + 150
    out = {}
    for n, s in (("open", op), ("closed-lf2", cl)):
        r = S.trun(e, shim, f"lf2-bud-{n}", S.COST_W, fn=S.ISR, end=S.ISR_END, snap=s, start=c, save=True)
        r["max"] = G.isr_max(e)
        out[n] = r
        print(f"    {n}: {r.get('us')} us a block (mean), worst {r['max']} us, runs {lpeek(e, r['snap'], 'runs') if r.get('snap') else None}")
    o, x = out["open"], out["closed-lf2"]
    ck("budget: LFO 2 ran in the closed window", x.get("snap") and (lpeek(e, x["snap"], "runs") or 0) > 2000)
    ck(f"budget: closed + LFO 2 on 12 tracks: no audio block over the open twin's worst + {G.FL_BAR} us",
       None not in (o.get("max"), x.get("max")) and x["max"] <= o["max"] + G.FL_BAR, (x.get("max"), o.get("max")))


TESTS = {"caps": t_caps, "op0d": t_op0d, "status": t_status, "exact": t_exact, "exactall": t_exactall,
         "exactrnd": t_exactrnd, "lfo1same": t_lfo1same, "macsr": t_macsr, "setchange": t_setchange,
         "kitswitch": t_kitswitch, "drop": t_drop, "hello": t_hello, "rehello": t_rehello, "room": t_room,
         "fadebound": t_fadebound, "kitnone": t_kitnone, "refuse": t_refuse, "stack": t_stack, "cache": t_cache,
         "page": t_page}
NAMED = {"cost": t_cost, "budget": t_budget}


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
