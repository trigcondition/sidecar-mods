#!/usr/bin/env python3
"""Emulator tests of 0026's I-cache half lock (icl; mods/0026-remote-ui/design.md "icl: the I-cache half lock"): the
host's 5A 01 64 <cmd> [<table>] (0 lock off, 1 lock on, 2 the SRAM probe, 3 the push check, 4 state; lock on takes an
optional table byte: 0 the default table, 1 the second; answered 2D 01 64 <ver 1> <nw> {<word: 5 x 7 bits>}, a refusal
2D 01 10 64 1), what the lock routine leaves in the instruction cache, and the cache control the image runs.

    .venv/bin/python tools/emu/icl_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Runs as lm_emu.py does (a Sidecar host that
speaks; the Rytm's USB MIDI out read back). RYTM_EMU: an emulator with the half lock in its cache model (`cachectl:`,
DTEMU_CACHE_LOCKDUMP; docs/CACHE.md "Half lock"). The lock runs under the 8 KB model (DTEMU_CACHE=1
DTEMU_CACHE_KB=8: the MCF54418's 128 sets); snapshots carry no cache, so a run gets the lock by sending the op after
the load (the guest preloads). The table is the build's (re/os/<os>.toml [icache_lock], the tree's).
  routine   the lock routine as built (no run): icl_apply 16-aligned, at most 48 bytes (3 lines), SR saved and set to
            0x2700 first and restored last; icl_cv = 0xA40CE100, the build's table, 0, 0xA408E800; icl_info = the
            table's OS and lines; its only cache control words 2 MOVEC to CACR and 1 INTOUCH.
  answer    the state at boot (off, no apply: the base is a cold boot) and the answer's words: caps (15: the lock, the
            probe, the push check, the second table), the
            table's OS and lines, applies / offs counted, the apply's masked time measured (its 90 us bound only
            under DTEMU_TIMING, else a SKIP line: the gap test bounds it); the state command does nothing.
  refuse    5A 01 64 with 5, 6, 0x7f, no command byte, or lock on with table 2, is refused (2D 01 10 64 1); nothing
            runs (no CACR write).
  meter     the load meter labels its windows: flag 128 while the lock is on, 256 in the window an apply or an off
            came in, 512 in every window (the firmware has the lock for this OS).
  notable   an OS without the table (icl_info's line count poked to 0): lock off / on, the probe and the push check
            refused, the state answered with caps 0, no cache control, no meter window with 512.
  empty     lock on, on again, off, on: after each "on" ways 0-1 hold at least 252 table lines; every apply's first
            CACR write clears IHLCK, the second sets it and comes after the 256 INTOUCHes; "off" is the first write only.
  spills    one apply: intouch 256, fills 256, spills at most 4.
  window    the locked ways hold the table's lines and at most 3 of the routine's own (option c: it runs from
            ordinary cached memory) and nothing else (no interrupt ran between the two CACR writes: its lines would be
            there); the routine masks with SR 0x2700 only, and restores SR.
  values    the CACR writes after the load are exactly 0xA40CE100 then 0xA408E800, from the routine's two MOVECs;
            never DCINVA; every bit but IHLCK / ICINVA / BCINVA / DCINVA as stock's 0xA50CE100.
  probe     the SRAM fetch probe (5A 01 64 2): both runs timed and everything put back, only the probe writes
            the SRAM run (--watch); with DTEMU_SRAM_NOFETCH=1 (a fetch from the SRAM takes an access error, as a RAMBAR
            masking code fetches would) the stub answers "no" (4, vector 2), the vectors and bytes are back, the unit
            and the meter go on; at a break at the DDR run's first instruction and right after the SRAM run all 24
            vectors point at the stub; SP and the phase are noted before the vectors point at the stub; a TRAP #0 poked into
            the loop lands in the stub (3, vector 32) and everything is put back.
  cachectl  lock on, then the UI and the sequencer (pages, pads, PLAY, STOP): CACR writes only the routine's, no
            `cpushl ic` / `bc`, no INTOUCH but the routine's.
  spa       the cache-push check (5A 01 64 3): no cache model 0x10302, the 8 KB model by set and way 0x10202 or
            0x10302 (A = 2; B 2 or 3), DTEMU_CPUSHL_SPA=1 0x10301; CACR only its icl_si; with the lock on not run
            (0x20000), the lock whole.
  stale     the lock on through project save + load, a pattern's SysEx dump out and back in, the song menu playing:
            no stale fetch under the 8 KB model, CACR only the routine's, no `cpushl ic` / `bc`, INTOUCH only the
            routine's, the lock on and whole at the end. (Sample load and the sampler: no tour in these tools.)
  null      the codec's 16 channels: lock on with the model against without (bit for bit), and lock on against
            no lock (quiet windows all channels, playing 0..11), base after an RS trig and projects A / B stop / play.
  gap       the timing emulator (RYTM_EMU_ICL_TIMING, default the sibling emu-icache-timing): an apply while project A
            plays; the apply's masked time at most 90 us; the meter's window with it against the same window without:
            the longest gap at most the masked time (+5 us) longer, the worst block at most 20 us, no block lost.
            ICL_GAP_TABLE=1: the same with table 1.
  slotread  the lock on, then the slot read's requests (5A 01 66 / 67) and the state command in the same UI ticks: an
            info with a state, a pull with a state, an info, a pull and a state: every state answered (on, one apply),
            the info and the pulls answered (the pull's bytes the memory's), the info replaced within its tick by the
            pull gets none (the slot read's rule), nothing refused; the locked ways hold the same lines as after the
            apply alone. Once with table 0 (state 1), once with table 1 (state 2).
  tables    both tables as built: icl_cv1 = 0xA40CE100, table 1 (re/os/<os>.toml lines1), 0, 0xA408E800; icl_info = the
            OS, table 0's lines, table 1's lines; both 256 stock lines, 2 a set, different sets.
  table1    5A 01 64 1 1: answered state 2, cmd 0x101, caps 15; the locked ways hold table 1's lines exactly (a line
            missing only in a set the routine's own took); the same routine's CACR writes and 256 INTOUCHes.
  switch    table 0 -> 1, 1 -> 0 (with the table byte and the old form), 1 -> off: every apply's first CACR write clears
            IHLCK and invalidates, so the locked ways hold only the new table; the states 2 / 1 / 0.
  tabrefuse table 2 or 0x7f, a table byte on off / probe / push check / state, three bytes: refused, nothing runs; refused
            while locked with table 1 the state and the lines stay; an off right after a refused switch: state 0, the
            half lock off, no line locked.
  state2    locked with table 1, the push check (not run: 0x20000) and the probe (both runs timed): the state stays 2,
            CACR only the routine's two writes, table 1's lines exactly at the end.
  oldhost   the old form (no table byte): answers of 80 bytes, version 1, 14 words; states 0 1 1, cmds 4 1 4; table 0's
            lines locked exactly.
  meter1    the meter's flag 1024 (with 128) while table 1 is locked, 128 alone with table 0.
  held1     table 1 through project save + load and the song menu playing plus a UI tour: no stale fetch, CACR only the
            routine's, state 2 and table 1's lines exactly at the end.
Named only (long):
  staleup   the lock on (answered on, its two CACR writes, the half lock whole at the reset), then this build as an
            OS upgrade (Transfer's way) and YES under the 8 KB model: no stale fetch to the reset; then the same with
            --reboot: the new OS boots from the flash, the lock off (stock's start-up CACR write only, the half lock
            off, the Rytm's state 0 with no apply) and the link up (its hello, the state answered). ICL_STALE_TABLE=1:
            the lock on with table 1 (answered state 2) in staleup and staledown.
  staledown the lock on, then the stock OS of the tree (stock/) sent as the OS upgrade and YES: the lock answered on,
            its two CACR writes, no stale fetch to the reset, the half lock whole there; with --reboot stock boots from
            the flash (its MAIN OS hash): its start-up CACR write only (ICINVA, no IHLCK), no stale fetch, no bad-fetch
            exception, its tasks in its own code, USB MIDI answering, no 0026; once more without the cache model,
            sampled: no block start in this build's own code. Controls: ICL_DOWN_CMD=4, ICL_DOWN_TO=<.syx>.
  oldref    the old form's answers word by word against a reference build's (ICL_REF=TAG2, its base on the same
            emulator; the line before the second table): every word the same but caps (bit 3 more, 7 -> 15).
  f8        lock on against off in the timing emulator: busy % and the interrupt on projects A / B stop / play,
            SCOPE's frames a second (A), STOP with 4 held trigs, a project load's time: the lock on not worse.
  tabcost   the timing emulator: busy project A playing (ICL_TABCOST_STATE), the interrupt's mean us a block with the
            lock off / table 0 / table 1 (the guest's apply), counters set / global / alt and the unit-calibrated refill
            prices (ICL_TABCOST_PARAMS); a figure, no gate; written to build/icl/cost/TAG/tabcost/.
  cost      the cost table: projects A / B and idle, stopped and playing, DTEMU_IC_RR set / global / alt; the
            interrupt's us a block and worst, refills in / out a block, busy %: lock off against the guest's preload,
            and DTEMU_ILOCK on this build; written to build/icl/cost/TAG/table.md (ICL_COST_ONLY=state[:rr],... runs
            only those jobs; results cached as JSON there).
"""
import collections
import os
import re
import sys
from pathlib import Path
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import us_emu as U         # noqa: E402
import cacr_sites          # noqa: E402
import lm_emu as L         # noqa: E402
import icl_table           # noqa: E402
import ostarget            # noqa: E402
from us_emu import Emu, elek_sym, ck   # noqa: E402

FIELDS = "seq caps state applies offs tab_os tab_n cmd res t_apply p_res p_sram p_ddr spa".split()
CMD_OFF, CMD_ON, CMD_PROBE, CMD_SPA, CMD_STATE = 0, 1, 2, 3, 4
T_ON = 30                  # M after a run's start: the first command (the emulator's host has enumerated again)
GAP = 60                   # M between two commands (the answer comes at a UI tick of the host's; 60 as lm_emu.py refuse)
CACHE8 = {"DTEMU_CACHE": "1", "DTEMU_CACHE_KB": "8"}
CACR_OFF, CACR_ON, CACR_STOCK = 0xA40CE100, 0xA408E800, 0xA50CE100
IHLCK, ICINVA, BCINVA, DCINVA = 1 << 11, 1 << 8, 1 << 18, 1 << 24
MOD = "rytm-0026-remote-ui:"


def msg(cmd, tab=None):
    """the host's 5A 01 64 <cmd> [<table>] (the table byte only with lock on: 0 or 1; without it table 0)"""
    return bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x64, cmd] + ([] if tab is None else [tab]) + [0xf7])


def cmd_msg(c):
    """a lock_run command: CMD_* (the old host's form), (cmd, table) or a whole message"""
    return c if isinstance(c, bytes) else msg(*c) if isinstance(c, tuple) else msg(c)


def stale_on():
    """(the lock-on message, its table) of staleup / staledown: table 0, or table 1 with ICL_STALE_TABLE=1"""
    t = 1 if os.environ.get("ICL_STALE_TABLE") == "1" else 0
    return (msg(CMD_ON, 1) if t else msg(CMD_ON)), t


def decode(m):
    """a whole 2D 01 64 message -> dict (FIELDS), None when it is not a version 1 answer of len(FIELDS) words"""
    b = m[7:-1]
    if len(b) != 2 + 5 * len(FIELDS) or b[0] != 1 or b[1] != len(FIELDS):
        return None
    w = [(b[2 + 5 * i] << 28 | b[3 + 5 * i] << 21 | b[4 + 5 * i] << 14 | b[5 + 5 * i] << 7 | b[6 + 5 * i]) & 0xffffffff
         for i in range(b[1])]
    return dict(zip(FIELDS, w))


def answers(e):
    return [decode(m) for m in e.sent if len(m) > 7 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x64]


def nacks(e):
    return [bytes(m[7:-1]) for m in e.sent if len(m) > 8 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x10 and m[7] == 0x64]


def table(e):
    """the build's table: re/os/<the tree's OS>.toml [icache_lock] lines"""
    t = icl_table.load(ostarget.tree_os())
    return list(t["lines"]) if t else []


def table1(e):
    """the build's second table: re/os/<the tree's OS>.toml [icache_lock] lines1"""
    t = icl_table.load(ostarget.tree_os())
    return list(t.get("lines1", [])) if t else []


def sym(e, n):
    return elek_sym(e, MOD + n)


def routine_lines(e):
    """the 16-byte lines of the lock routine's code (icl_apply .. icl_end)"""
    a, b = sym(e, "icl_apply"), sym(e, "icl_end")
    if a is None or b is None:
        return set()
    return set(range(a & ~15, b, 16))


def cachectl(log):
    """-> (writes [(value, pc)], {kind: count}, sites {(kind, pc): n}) from dtboot's cachectl: lines"""
    m = re.search(r"^cachectl: cacr [0-9a-f]+, (\d+) writes: ([^;]*); intouch (\d+) cpushl dc (\d+) ic (\d+) bc (\d+)",
                  log, re.M)
    if not m:
        return [], {"intouch": 0, "dc": 0, "ic": 0, "bc": 0}, {}
    writes = [(int(v, 16), int(p, 16)) for v, p in re.findall(r"([0-9a-f]{8})@([0-9a-f]{8})", m.group(2))]
    ops = dict(zip(("intouch", "dc", "ic", "bc"), (int(m.group(i)) for i in range(3, 7))))
    s = re.search(r"^cachectl: sites: (.*)$", log, re.M)
    sites = {(k, int(p, 16)): int(n) for k, p, n in re.findall(r"(\w+)@([0-9a-f]{8})x(\d+)", s.group(1))} if s else {}
    return writes, ops, sites


def halflock(log):
    """-> dict of the cache model's half-lock line, or None"""
    m = re.search(r"^cache: I half-lock (on|off), (\d+) lines in ways 0-1; intouch (\d+) fills (\d+) spills (\d+); "
                  r"IHLCK changes (\d+); locked lines lost (\d+)", log, re.M)
    if not m:
        return None
    return dict(on=m.group(1) == "on", lines=int(m.group(2)), intouch=int(m.group(3)), fills=int(m.group(4)),
                spills=int(m.group(5)), changes=int(m.group(6)), lost=int(m.group(7)))


def stale(log):
    m = re.search(r"stale fetches: I-cache (\d+) no-push (\d+)", log)
    return (int(m.group(1)), int(m.group(2))) if m else None


def lock_run(e, name, cmds, tail=2 * GAP, events=(), env=None, snap=None, start=None, save=False, extra=()):
    """from the base (or snap), the commands cmds at T_ON, T_ON + GAP, ... under the 8 KB cache model; returns
    (answers, nacks, the locked ways' lines at the end, the snapshot when save)"""
    dump = os.path.join(e.tmp, f"{name}.lock")
    if os.path.exists(dump):
        os.remove(dump)
    ev = [(T_ON + i * GAP, "usb", cmd_msg(c)) for i, c in enumerate(cmds)] + list(events)
    length = max([T_ON + len(cmds) * GAP + tail] + [t + 20 for t, _k, _v in events])
    s = e.run(name, length, ev, env=dict(CACHE8, DTEMU_CACHE_LOCKDUMP=dump, **(env or {})), snap=snap, start=start,
              save=save, extra=extra)
    lines = [int(x, 16) for x in open(dump).read().split()] if os.path.exists(dump) else []
    return answers(e), nacks(e), lines, s


def answered(name, ans, nk, n):
    """the n answers came (as many as commands), none refused"""
    good = [a for a in ans if a]
    ck(f"{name}: each command answered (2D 01 64, version 1, {len(FIELDS)} words), none refused",
       len(good) == n and not nk, f"{len(good)} answers of {n}, refusals {[x.hex() for x in nk]}")
    return good


def t_routine(e):
    """the lock routine as built: 3 lines, SR only, the CACR values and the table around it."""
    a, b, cv, info = sym(e, "icl_apply"), sym(e, "icl_end"), sym(e, "icl_cv"), sym(e, "icl_info")
    ck("routine: the build has icl_apply, icl_end, icl_cv, icl_info", None not in (a, b, cv, info), (a, b, cv, info))
    if None in (a, b, cv, info):
        return
    ck("routine: icl_apply is 16-aligned and at most 48 bytes (3 lines)", a % 16 == 0 and b - a <= 48, (hex(a), b - a))
    body = e.peek(e.snap, a, b - a)
    ck("routine: move.w %sr,%d0; move.w #0x2700,%sr first, move.w %d0,%sr; rts last", body[:6] == bytes.fromhex(
       "40c046fc2700") and body.endswith(bytes.fromhex("46c04e75")), body.hex())
    tab = table(e)
    words = e.peek(e.snap, cv, 4 * (len(tab) + 3))
    w = [int.from_bytes(words[i:i + 4], "big") for i in range(0, len(words), 4)]
    ck("routine: icl_cv holds 0xA40CE100, the build's table, 0, 0xA408E800",
       w == [CACR_OFF] + tab + [0, CACR_ON], f"{len(w)} words, first {w[:2]}, last {w[-2:]}")
    i = e.peek(e.snap, info, 8)
    ck(f"routine: icl_info = the table's OS and lines ({ostarget.tree_os()}, {len(tab)})",
       (int.from_bytes(i[:4], "big"), int.from_bytes(i[4:], "big")) ==
       (int(ostarget.tree_os().rsplit(".", 1)[1]) if tab else 0, len(tab)), i.hex())
    w1, it, w2 = sym(e, "icl_w1"), sym(e, "icl_it"), sym(e, "icl_w2")
    got = [(x, k) for x, k in cacr_sites.scan_words(body, a)]
    ck("routine: its cache control words are a MOVEC to CACR at icl_w1, INTOUCH at icl_it, a MOVEC at icl_w2, nothing "
       "else", got == [(w1, "movec cacr"), (it, "intouch"), (w2, "movec cacr")], [(hex(x), k) for x, k in got])


def t_answer(e):
    """the state at boot and the answer's words."""
    ans, nk, _lines, _ = lock_run(e, "icl-answer", [CMD_STATE, CMD_ON, CMD_STATE, CMD_ON, CMD_OFF, CMD_STATE])
    good = answered("answer", ans, nk, 6)
    if len(good) != 6:
        return
    a0 = good[0]
    ck("answer: at boot the lock is off and was never applied (state 0, applies 0, offs 0)",
       (a0["state"], a0["applies"], a0["offs"]) == (0, 0, 0), a0)
    tab = table(e)
    ck(f"answer: caps bit 0 (the lock), the table's OS {ostarget.tree_os()} and its {len(tab)} lines, in every answer",
       all((a["caps"] & 1, a["tab_os"], a["tab_n"]) == (1, int(ostarget.tree_os().rsplit(".", 1)[1]), len(tab)) for a in good),
       [(a["caps"], a["tab_os"], a["tab_n"]) for a in good])
    ck("answer: seq 0..5, each answer's cmd the command, res 0",
       [a["seq"] for a in good] == list(range(6)) and [a["cmd"] for a in good] == [4, 1, 4, 1, 0, 4] and
       all(a["res"] == 0 for a in good), [(a["seq"], a["cmd"], a["res"]) for a in good])
    ck("answer: state / applies / offs follow the commands (0 0 0, 1 1 0, 1 1 0, 1 2 0, 0 2 1, 0 2 1)",
       [(a["state"], a["applies"], a["offs"]) for a in good] == [(0, 0, 0), (1, 1, 0), (1, 1, 0), (1, 2, 0), (0, 2, 1),
                                                                  (0, 2, 1)], [(a["state"], a["applies"], a["offs"]) for a in good])
    us_ = [a["t_apply"] * 2.0 / 264 for a in good]   # DTCN0 at the bus clock (132 MHz): counts / 132 = us
    ck("answer: an apply's masked time measured (> 0 for each on, 0 before the first)",
       all(u > 0 for u in (us_[1], us_[3])) and us_[0] == 0, [round(u, 1) for u in us_])
    if os.environ.get("DTEMU_TIMING"):
        ck("answer: an apply's masked time at most 90 us", all(u <= 90 for u in (us_[1], us_[3])),
           [round(u, 1) for u in us_])
    else:   # (the fills take no time here: any routine would pass; the gap test bounds it in the timing emulator)
        print(f"  SKIP  answer: an apply's masked time at most 90 us: this emulator does not time the cache fills "
              f"(DTEMU_TIMING unset; measured {us_[1]:.1f} us); the gap test checks it in the timing emulator")
    ck("answer: the probe words 0 (not run)", all(a[f] == 0 for a in good for f in ("p_res", "p_sram", "p_ddr", "spa")))
    ck("answer: caps 15 (the lock, the probe, the push check and the second table) in every answer",
       all(a["caps"] == 15 for a in good), [a["caps"] for a in good])
    writes, ops, _ = cachectl(e.log)
    ck("answer: the state command wrote no CACR: 5 writes for on, on, off", len(writes) == 5, len(writes))


def t_refuse(e):
    """5 / 6 / 0x7f / no command byte / lock on with a table the build lacks: refused, nothing runs (tabrefuse has the
    rest of the table byte's refusals)."""
    bad = [msg(5), msg(6), msg(0x7f), bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x64, 0xf7]),
           bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x64, 1, 2, 0xf7])]
    ev = [(T_ON + i * GAP, "usb", m) for i, m in enumerate(bad)]
    e.run("icl-refuse", T_ON + len(bad) * GAP + 2 * GAP, ev, env=CACHE8)
    nk = nacks(e)
    ck(f"refuse: each of the {len(bad)} refused (2D 01 10 64 1), no answer", nk == [bytes([0x64, 1])] * len(bad) and
       not [a for a in answers(e) if a], [x.hex() for x in nk])
    writes, ops, _ = cachectl(e.log)
    ck("refuse: no CACR write, no INTOUCH", not writes and ops["intouch"] == 0, (writes, ops))


def t_meter(e):
    """the meter's windows: flag 128 while locked, 256 in the window of an apply / off."""
    ev = L.lease(T_ON + 1300) + [(T_ON + 400, "usb", msg(CMD_ON)), (T_ON + 900, "usb", msg(CMD_OFF))]
    e.run("icl-meter", T_ON + 1300, ev)
    ds = [d for d in L.reports(e) if d]
    t = [(d["seq"], d["flags"] & 0x180) for d in ds]
    ck("meter: windows reported", len(ds) >= 10, len(ds))
    on = [i for i, (_s, f) in enumerate(t) if f & 128]
    chg = [i for i, (_s, f) in enumerate(t) if f & 256]
    ck("meter: two windows say the lock changed (256): the apply's and the off's", len(chg) == 2, t)
    if len(chg) == 2:
        ck("meter: flag 128 from the apply's window up to the window before the off's, and only there",
           on == list(range(chg[0], chg[1])), t)
    ck("meter: no window says the vectors were wrong or unmeasured", not any(d["flags"] & (16 | 32) for d in ds),
       [d["flags"] for d in ds])
    ck("meter: every window says the firmware has the lock for this OS (512)", all(d["flags"] & 512 for d in ds),
       [d["flags"] for d in ds])


def t_notable(e):
    """an OS without the lock's table (icl_info's line count poked to 0 in the run): 0 .. 3 refused, the state answered
    with caps 0, nothing runs, the meter's windows without 512."""
    info = sym(e, "icl_info")
    ck("notable: the build has icl_info", info is not None, info)
    if info is None:
        return
    cmds = [CMD_OFF, CMD_ON, CMD_PROBE, CMD_SPA, CMD_STATE]
    ev = L.lease(T_ON + 1000) + [(T_ON + 200 + i * GAP, "usb", msg(c)) for i, c in enumerate(cmds)]
    e.run("icl-notable", T_ON + 1000, ev, env=CACHE8, extra=["--poke", f"{info + 4:x}=0"])
    nk, good = nacks(e), [a for a in answers(e) if a]
    ck("notable: lock off, on, the probe and the push check each refused (2D 01 10 64 1)", nk == [bytes([0x64, 1])] * 4,
       [x.hex() for x in nk])
    ck("notable: the state answered: caps 0, no table, state 0, nothing run",
       len(good) == 1 and (good[0]["caps"], good[0]["tab_n"], good[0]["state"], good[0]["p_res"], good[0]["spa"]) ==
       (0, 0, 0, 0, 0), [(a["caps"], a["tab_n"], a["state"], a["p_res"], a["spa"]) for a in good])
    writes, ops, _ = cachectl(e.log)
    ck("notable: no CACR write, no cache push, no INTOUCH", not writes and not any(ops.values()), (writes, ops))
    ds = [d for d in L.reports(e) if d]
    ck("notable: the meter's windows reported, none says the lock (512, 256, 128)",
       len(ds) >= 5 and not any(d["flags"] & (512 | 256 | 128) for d in ds), [d["flags"] for d in ds])


def t_empty(e):
    """lock on, on again, off, on: ways 0-1 hold the table after each on; the first CACR write of an apply clears
    IHLCK."""
    tab = set(table(e))
    ck("empty: the build has a table of 256 lines", len(tab) == 256, len(tab))
    seq, want = [], []
    for k, cmds in enumerate(([CMD_ON], [CMD_ON, CMD_ON], [CMD_ON, CMD_ON, CMD_OFF], [CMD_ON, CMD_ON, CMD_OFF, CMD_ON])):
        ans, nk, lines, _ = lock_run(e, f"icl-empty{k}", cmds)
        good = answered(f"empty{k}", ans, nk, len(cmds))
        hl = halflock(e.log)
        on = cmds[-1] == CMD_ON
        held = len(tab & set(lines))
        if on:
            ck(f"empty{k} ({' '.join('on' if c else 'off' for c in cmds)}): the lock is on and ways 0-1 hold at least 252 "
               f"of the table's lines", hl is not None and hl["on"] and held >= 252, f"{hl}, table lines held {held}")
        else:
            ck(f"empty{k}: after off the lock is off", hl is not None and not hl["on"], hl)
        if good:
            last = good[-1]
            ck(f"empty{k}: the last answer's state is {'on' if on else 'off'}, applies {cmds.count(CMD_ON)}, offs "
               f"{cmds.count(CMD_OFF)}", last["state"] == (1 if on else 0) and last["applies"] == cmds.count(CMD_ON)
               and last["offs"] == cmds.count(CMD_OFF), {f: last[f] for f in ("state", "applies", "offs")})
        writes, ops, _ = cachectl(e.log)
        vals = [v for v, _pc in writes]
        exp = [x for c in cmds for x in ((CACR_OFF, CACR_ON) if c == CMD_ON else (CACR_OFF,))]
        ck(f"empty{k}: CACR written {len(exp)} times: each apply clears IHLCK first, sets it after its loop; off writes "
           f"only the first", vals == exp, " ".join(f"{v:08x}" for v in vals))
        ck(f"empty{k}: 256 INTOUCHes an apply ({256 * cmds.count(CMD_ON)})", ops["intouch"] == 256 * cmds.count(CMD_ON),
           ops)
        seq.append(hl)
        want.append(on)
    st = stale(e.log)
    ck("empty: no stale fetch", st == (0, 0), st)


def t_spills(e):
    """one apply: intouch 256 fills 256 spills <= 4."""
    ans, nk, lines, _ = lock_run(e, "icl-spills", [CMD_ON])
    answered("spills", ans, nk, 1)
    hl = halflock(e.log)
    ck("spills: intouch 256, fills 256, spills at most 4",
       hl is not None and hl["intouch"] == 256 and hl["fills"] == 256 and hl["spills"] <= 4, hl)
    ck("spills: no locked line lost", hl is not None and hl["lost"] == 0, hl)


def t_window(e):
    """the locked ways: the table and at most 3 routine lines, nothing else; SR 0x2700 only."""
    tab = set(table(e))
    own = routine_lines(e)
    ck("window: the routine's own code is 3 lines at most (icl_apply .. icl_end, 16-aligned)", 0 < len(own) <= 3,
       sorted(hex(x) for x in own))
    ans, nk, lines, _ = lock_run(e, "icl-window", [CMD_ON])
    answered("window", ans, nk, 1)
    got = set(lines)
    extra = got - tab
    ck("window: the locked ways hold the table's lines and at most 3 of the routine's own, nothing else (no other "
       "code ran between the two CACR writes)", len(got & tab) >= 252 and extra <= own and len(extra) <= 3,
       f"table {len(got & tab)}, routine {sorted(hex(x) for x in extra & own)}, other {sorted(hex(x) for x in extra - own)[:8]}")
    ck("window: table lines not locked = the routine's lines that took a table set's way (at most 4)",
       len(tab - got) <= 4 and len(tab - got) <= len(extra) + 1, f"{len(tab - got)} not locked, {len(extra)} own")
    a, b = sym(e, "icl_apply"), sym(e, "icl_end")
    body = e.peek(e.snap, a, b - a) if a and b else b""
    ck("window: the routine starts move.w %sr,%d0; move.w #0x2700,%sr and ends move.w %d0,%sr; rts (SR only, no INTC "
       "or module mask)", body[:6] == bytes.fromhex("40c046fc2700") and body.endswith(bytes.fromhex("46c04e75")),
       body[:8].hex())


def t_values(e):
    """exactly 0xA40CE100 then 0xA408E800 from the routine's two MOVECs."""
    ans, nk, lines, _ = lock_run(e, "icl-values", [CMD_ON])
    answered("values", ans, nk, 1)
    writes, _ops, _ = cachectl(e.log)
    w1, w2 = sym(e, "icl_w1"), sym(e, "icl_w2")
    ck("values: the CACR writes are 0xA40CE100 at icl_w1 then 0xA408E800 at icl_w2",
       w1 is not None and writes == [(CACR_OFF, w1), (CACR_ON, w2)],
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes) + f" (icl_w1 {w1 and hex(w1)}, icl_w2 {w2 and hex(w2)})")
    keep = ~(IHLCK | ICINVA | BCINVA | DCINVA) & 0xffffffff
    ck("values: neither sets DCINVA; every other bit as stock's 0xA50CE100",
       not (CACR_OFF | CACR_ON) & DCINVA and CACR_OFF & keep == CACR_STOCK & keep == CACR_ON & keep and
       CACR_OFF & IHLCK == 0 and CACR_ON & IHLCK and CACR_OFF & ICINVA and not CACR_ON & ICINVA)
    hl = halflock(e.log)
    ck("values: IHLCK changed once (set)", hl is not None and hl["changes"] == 1, hl)


def t_cachectl(e):
    """lock on, then pages, pads, PLAY, STOP: CACR writes, INTOUCH only the routine's; no cpushl ic / bc."""
    ev = [(120, "press", "SRC"), (170, "press", "SMPL"), (220, "press", "FLTR"), (270, "press", "BD"),
          (300, "press", "SD"), (340, "press", "PLAY"), (600, "press", "TRIG"), (700, "press", "STOP"),
          (760, "press", "AMP")]
    ans, nk, lines, _ = lock_run(e, "icl-cachectl", [CMD_ON], events=ev)
    answered("cachectl", ans, nk, 1)
    writes, ops, sites = cachectl(e.log)
    w1, w2, it = sym(e, "icl_w1"), sym(e, "icl_w2"), sym(e, "icl_it")
    ck("cachectl: CACR written only by the routine", writes and all(p in (w1, w2) for _v, p in writes),
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes))
    ck("cachectl: no cpushl ic / bc ran", ops["ic"] == 0 and ops["bc"] == 0, ops)
    ck("cachectl: INTOUCH ran only at the routine's", all(p == it for (k, p) in sites if k == "intouch") and
       ops["intouch"] == 256, f"{ops}, sites {[(k, hex(p)) for k, p in sites]}")
    hl = halflock(e.log)
    tab = set(table(e))
    ck("cachectl: through the tour the locked ways keep the table (nothing lost, lock on)",
       hl is not None and hl["on"] and hl["lost"] == 0 and len(tab & set(lines)) >= 252, hl)
    st = stale(e.log)
    ck("cachectl: no stale fetch", st == (0, 0), st)



# ---- what the lock must not change ---------------------------------------------------------------------------------
def stock_movecs():
    """the stock MAIN OS's MOVEC to CACR sites (re/os/<the tree's OS>.toml [cacr_sites]: the start-up's, every reset)"""
    return {a for a, k in (cacr_sites.stock_allowed(ostarget.tree_os()) or {}).items() if k == "movec cacr"}
SH_KEEPALIVE = bytes.fromhex("f07d52543c01f7")   # the host's keepalive (sidecar_host.py)
PATTERN_DUMP_REQ = bytes.fromhex("f000203c0700640101000000" "0005f7")   # pattern 0's dump asked
DUMP_HEAD = b"\xf0\x00\x20\x3c\x07\x00\x54"


class Inject:
    """While active, every us_emu run of this build (not a run of another image) gets the host's 5A 01 64 <cmd> at
    T_ON after its start (scaled to cycles in a timing run), and env added: a test written for the lock off runs with
    the lock on. Each run's (name, log) is kept."""

    def __init__(self, cmd=CMD_ON, env=None):
        self.cmd, self.env, self.logs = cmd, dict(env or {}), []

    def __enter__(self):
        self.orig = orig = U.Emu.run
        me = self

        def run(emu, name, length, events=(), *a, **kw):
            fw = kw.get("fw")
            env = dict(me.env, **(kw.pop("env", None) or {}))
            if me.cmd is not None and fw in (None, emu.fw):
                sc = 1.32 if env.get("DTEMU_TIMING") else 1
                events = [(int(T_ON * sc), "usb", msg(me.cmd))] + list(events)
            r = orig(emu, name, length, events, *a, env=env, **kw)
            me.logs.append((name, emu.log))
            return r
        U.Emu.run = run
        return self

    def __exit__(self, *x):
        U.Emu.run = self.orig


def tour_checks(e, name, log, reset=False):
    """the lock's tour checks on one run's log: no stale fetch, CACR only the routine's (and stock's reset write when
    the tour ends in a reset), no cpushl ic / bc, INTOUCH only the routine's, the lock on and whole at the end"""
    w1, w2, it = sym(e, "icl_w1"), sym(e, "icl_w2"), sym(e, "icl_it")
    st = stale(log)
    ck(f"stale {name}: no stale fetch under the 8 KB model (I-cache 0, no-push 0)", st == (0, 0), st)
    writes, ops, sites = cachectl(log)
    ok_pc = {w1, w2} | (stock_movecs() if reset else set())
    ck(f"stale {name}: CACR written only by the routine" + (" (and stock's reset write)" if reset else ""),
       bool(writes) and all(p in ok_pc for _v, p in writes), " ".join(f"{v:08x}@{p:08x}" for v, p in writes[:8]))
    ck(f"stale {name}: no cpushl ic / bc", ops["ic"] == 0 and ops["bc"] == 0, ops)
    ck(f"stale {name}: INTOUCH only at the routine's", all(p == it for (k, p) in sites if k == "intouch"),
       [(k, hex(p)) for k, p in sites])
    if not reset:
        hl = halflock(log)
        ck(f"stale {name}: the lock on at the end, no locked line lost", hl is not None and hl["on"] and hl["lost"] == 0,
           hl)


def t_spa(e):
    """the cache-push check, 5A 01 64 3: CPUSHL by set and way against by address under stock's CACR (SPA set).
    Without the cache model both reach memory (0x10302); the 8 KB model by set and way (the default): A = 2; with
    DTEMU_CPUSHL_SPA=1 (the manual's reading): A = 1 (the set-and-way loop pushed nothing), B = 3 (0x10301). With the
    lock on it is not run (0x20000) and the lock stays whole."""
    si = sym(e, "icl_si")
    ck("spa: the build has the check (icl_spa, icl_sw, icl_sa, icl_si)", None not in (sym(e, "icl_spa"), sym(e, "icl_sw"),
                                                                                  sym(e, "icl_sa"), si), si)
    T = L.T_ON
    ev = L.lease(T + 400) + [(T + 200, "usb", msg(CMD_SPA)), (T + 300, "usb", msg(CMD_STATE))]
    for name, env, want in (("icl-spa-flat", {}, 0x10302), ("icl-spa-c8", CACHE8, None),
                            ("icl-spa-c8spa", dict(CACHE8, DTEMU_CPUSHL_SPA="1"), 0x10301)):
        e.run(name, T + 400, ev, env=env)
        good = answered(name, answers(e), nacks(e), 2)
        if len(good) != 2:
            continue
        a, st = good
        ck(f"{name}: caps say the check (bit 2), the answer and the state carry its result",
           a["caps"] & 4 and a["cmd"] == CMD_SPA and a["res"] == a["spa"] == st["spa"], (a["caps"], a["res"], st["spa"]))
        if want is None:
            ck(f"{name}: by set and way (the model's default): A = 2 (the loop pushed the dirty line), B = 2 or 3 (B's "
               "address read as a set and way: way 0 of the line's set; 3 only when the line sits there), ran (0x10000)",
               a["res"] in (0x10202, 0x10302), hex(a["res"]))
            print(f"    {name}: B = {a['res'] >> 8 & 0xff}; stale {stale(e.log)}")
        else:
            ck(f"{name}: the result {want:#x}", a["res"] == want, hex(a["res"]))
        writes, ops, _s = cachectl(e.log)
        ck(f"{name}: CACR written only by the check's icl_si (3 times), the lock off throughout",
           [p for _v, p in writes] == [si + 6] * 3 and all(v == 0xa40ce100 for v, _p in writes),   # (after its move.l #)
           " ".join(f"{v:08x}@{p:08x}" for v, p in writes))
        print(f"    {name}: {hex(a['res'])}, cache ops {ops}")
    ans, nk, lines, _ = lock_run(e, "icl-spa-locked", [CMD_ON, CMD_SPA, CMD_STATE])
    good = answered("icl-spa-locked", ans, nk, 3)
    if len(good) == 3:
        ck("icl-spa-locked: with the lock on the check is not run (0x20000), the lock stays on",
           good[1]["res"] == 0x20000 and good[2]["state"] == 1 and good[2]["spa"] == 0x20000,
           (hex(good[1]["res"]), good[2]["state"]))
    have = len(set(lines) & set(table(e)))
    ck("icl-spa-locked: the locked ways still hold 252+ of the table's lines (as after an apply)", have >= 252, have)
    writes, _ops, _s = cachectl(e.log)
    ck("icl-spa-locked: CACR written only by the routine (the check's MOVEC not run)",
       all(p in (sym(e, "icl_w1"), sym(e, "icl_w2")) for _v, p in writes), [hex(p) for _v, p in writes])



def t_stale(e):
    """the lock on through project save / load, a SysEx dump out and back in, the song menu playing and an OS
    upgrade's entry, under the 8 KB model: no stale fetch, no foreign cache control."""
    import sfx_emu as S
    env = dict(CACHE8)
    t = T_ON + GAP
    # project: SAVE PROJECT AS 003, then LOAD PROJECT (sfx_emu's walks)
    ev, t1 = S.proj_keys(t, True)
    ev2, t2 = S.proj_keys(t1, False)
    e.run("icl-stale-proj", t2 + 200, [(T_ON, "usb", msg(CMD_ON))] + ev + ev2, env=env)
    ck("stale: the project tour saved and loaded (0026 reported the project: 10 <name>)",
       any(len(m) > 5 and m[4] == 0x10 for m in e.sent), len(e.sent))
    tour_checks(e, "project save + load", e.log)
    # SysEx: pattern 0's dump asked, then sent back in (a fresh run: a dump the Rytm receives)
    e.run("icl-stale-dumpout", t + 600, [(T_ON, "usb", msg(CMD_ON)), (t, "usb", PATTERN_DUMP_REQ)], env=env)
    tour_checks(e, "dump out", e.log)
    d = b"".join(e.sent)
    i = d.find(DUMP_HEAD)
    dump = d[i:d.find(b"\xf7", i) + 1] if i >= 0 else b""
    ck("stale: the Rytm sent pattern 0's dump (14988 bytes)", len(dump) == 14988, len(dump))
    if dump:
        e.run("icl-stale-dumpin", t + 600, [(T_ON, "usb", msg(CMD_ON)), (t, "usb", dump)], env=env)
        tour_checks(e, "dump in", e.log)
    # the song menu (FUNC + PERF), PLAY in it, STOP, out
    ev = [(t, "press", "FUNC:400M"), (t + 100, "press", "PERF"), (t + 400, "press", "PLAY"), (t + 1000, "press", "STOP"),
          (t + 1100, "press", "NO"), (t + 1200, "press", "NO")]
    e.run("icl-stale-song", t + 1400, [(T_ON, "usb", msg(CMD_ON))] + ev, env=env)
    tour_checks(e, "song menu + play", e.log)


def t_staleup(e):
    """the lock on, then this build sent as an OS upgrade (Transfer's way) and YES: the lock answered on and loaded
    (its own CACR writes, the half lock whole at the reset), no stale fetch through the transfer, the erase and the
    programming; then the same with --reboot: the new OS boots from the flash, the lock is off (stock's start-up CACR
    write only, the half lock off, the Rytm's own state 0 with no apply), the link comes up (its hello, the answer)."""
    import subprocess
    stream = os.path.join(e.tmp, "icl-up.stream")
    tool = os.path.join(os.path.abspath(U.EMU), "tools", "osupgrade.py")
    fw = e.fw if os.path.isabs(e.fw) else os.path.join(os.path.abspath(U.EMU), e.fw)
    r = subprocess.run([sys.executable, "-I", tool, "encode", fw, stream], capture_output=True, text=True)
    ck("staleup: the upgrade stream encoded (the emulator's tools/osupgrade.py)", r.returncode == 0, r.stderr[-200:])
    if r.returncode:
        return
    at = e.clock + 400   # past the run's start (its restart wait included)
    up_m = int(os.environ.get("ICL_UP_M", "6000"))
    w1, w2 = sym(e, "icl_w1"), sym(e, "icl_w2")
    on, tb = stale_on()

    def upgrade(name, length, events=(), reboot=False):
        flash = os.path.join(e.tmp, f"{name}.flash")
        if os.path.exists(flash):
            os.remove(flash)
        e.run(name, length, [(T_ON, "usb", on)] + list(events), env=dict(CACHE8, DTEMU_SPI_INSTANT="1"),
              extra=["--flash", flash, "--usb-upgrade", f"{stream}@{at}M", "--usb-upgrade-press", "YES@1G",
                     "--every", "50M"] + (["--reboot"] if reboot else []))   # (the status line's chunks: short ones)
        open(os.path.join(U.ROOT, "build", "icl", f"{e.tag}-{name}-emu.log"), "w").write(e.log)
        up = re.findall(r"usb upgrade: (start answered.*|all received.*|request \d+ failed.*|no answer.*|YES at.*)", e.log)
        ck(f"{name}: the upgrade was received and YES pressed", any(u.startswith("all received") for u in up) and
           any(u.startswith("YES") for u in up), up[:4])
        ck(f"{name}: the flash erased and programmed, then the reset (RCR SOFTRST)",
           "spi flash: erasing" in e.log and "spi flash: programming" in e.log and "reset (RCR SOFTRST)" in e.log,
           [x for x in ("spi flash: erasing", "spi flash: programming", "reset (RCR SOFTRST)") if x not in e.log])
        m = re.search(r"\[\s*(\d+)\] reset \(RCR SOFTRST\)", e.log)
        return int(m.group(1)) // 1000000 if m else None

    reset = upgrade("icl-staleup", up_m)
    # the lock was really on through it: its answer, its own two CACR writes first, the half lock whole at the reset
    good = [a for a in answers(e) if a]
    ck(f"staleup: the lock command answered once, state {1 + tb}, applies 1 (not refused)",
       len(good) == 1 and (good[0]["cmd"], good[0]["state"], good[0]["applies"]) == (CMD_ON | tb << 8, 1 + tb, 1) and
       not nacks(e),
       ([(a["cmd"], a["state"], a["applies"]) for a in good], [x.hex() for x in nacks(e)]))
    writes, _ops, _s = cachectl(e.log)
    ck("staleup: the lock's own CACR writes (0xA40CE100 at icl_w1, 0xA408E800 at icl_w2) before the reset, and no "
       "other", w2 is not None and writes == [(CACR_OFF, w1), (CACR_ON, w2)],
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes) + f" (icl_w2 {w2 and hex(w2)})")
    hl = halflock(e.log)
    ck("staleup: at the reset the half lock is on and whole (252+ lines in ways 0-1, none lost)",
       hl is not None and hl["on"] and hl["lines"] >= 252 and hl["lost"] == 0, hl)
    tour_checks(e, "OS upgrade entry", e.log, reset=True)
    if reset is None:
        return
    # through the reset into the new OS: events after the reset run on the new boot's clock (dtboot --reboot), and the
    # emulator's output (USB MIDI, the cache lines) is the new boot's. The host speaks at the clock of the reset + 200 M
    # of the new boot (none can come earlier); the run ends 600 M after that.
    ask = reset + 200
    length = ask + 600 + reset - e.clock   # (the run's budget goes on past the reset on the new clock)
    upgrade("icl-staleup-boot", length, [(ask - 10 - e.clock, "usb", SH_KEEPALIVE),
                                         (ask - e.clock, "usb", msg(CMD_STATE))], reboot=True)
    ck("staleup-boot: the new OS booted from the flash", "rebooting from the flash" in e.log and
       len(re.findall(r"^profile: ", e.log, re.M)) >= 2, re.findall(r"^profile: .*", e.log, re.M)[:2])
    good = [a for a in answers(e) if a]
    ck("staleup-boot: the link came up (the Rytm's hello) and the state answered: state 0, no apply, no off (the lock "
       "off after the boot, nothing kept)", any(m[4] == 0x35 for m in e.sent if len(m) > 4) and len(good) == 1 and
       (good[0]["seq"], good[0]["state"], good[0]["applies"], good[0]["offs"]) == (0, 0, 0, 0),
       ([(a["seq"], a["state"], a["applies"], a["offs"]) for a in good], len(e.sent)))
    writes, ops, _s = cachectl(e.log)
    stock = stock_movecs()
    boot = {(a, a + length): count for s, (count, length) in cacr_sites.boot_writers(Path(U.ROOT)).items()
            if (a := sym(e, s)) is not None}
    ck("staleup-boot: CACR written only by stock's start-up and our registry-listed boot writers (lf2_inv: the "
       "lock's off value), never the lock routine, no INTOUCH",
       cacr_sites.boot_cacr_ok(writes, stock, boot, CACR_OFF) and ops["intouch"] == 0,
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes[:4]) + f"; {ops}")
    hl = halflock(e.log)
    cacr = re.search(r"^cachectl: cacr ([0-9a-f]+)", e.log, re.M)
    ck("staleup-boot: the half lock off in the new boot (IHLCK never set, CACR at the end without it)",
       (hl is None or (not hl["on"] and hl["changes"] == 0)) and cacr is not None and not int(cacr.group(1), 16) & IHLCK,
       (hl, cacr and cacr.group(1)))
    st = stale(e.log)
    ck("staleup-boot: no stale fetch in the new boot", st == (0, 0), st)


def main_os(e, syx):
    """(dest, size, sha256) of a .syx's MAIN OS (the emulator's fwinfo)"""
    import subprocess
    out = subprocess.run([os.path.join(os.path.abspath(U.EMU), "target", "release", "fwinfo"), syx], capture_output=True,
                         text=True, check=True).stdout
    m = re.search(r"MAIN_OS .* expanded= *(\d+) dest=0x([0-9a-f]+) sha256=([0-9a-f]{64})", out)
    return (int(m.group(2), 16), int(m.group(1)), m.group(3)) if m else None


def old_only(e):
    """[(lo, hi)] the code of this build that is not stock's: the boot stub and its blob after the MAIN OS, the run
    area in the DDR (manifest.json elek layout); the detours' words lie in stock's code and are not counted"""
    import json
    lay = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["layout"]
    lo = min(lay["boot"][0], lay["run_load"])
    return [(lo, max(lay["boot"][1], lay["run_load"] + lay["blob_len"])), tuple(lay["ddr"])]


def t_staledown(e):
    """the lock on, then the STOCK OS (the tree's stock/ .syx) sent as an OS upgrade (Transfer's way) and YES: the
    lock answered on and loaded (its own CACR writes, the half lock whole at the reset), no stale fetch through the
    transfer, the erase and the programming; then the same with --reboot: stock boots from the flash (its MAIN OS hash)
    with the lock off (stock's start-up CACR write only, with ICINVA, IHLCK never set), no stale fetch, no fault or
    exception of a bad fetch, its tasks running in its own code, USB MIDI answering, no 0026; and once more without the
    cache model, sampled (the model runs the interpreter, which does not sample): no block start in this build's own
    code. ICL_DOWN_CMD=4 (the state, not the lock) and ICL_DOWN_TO=<.syx> (another OS sent) are the checks' controls."""
    import subprocess
    cmd = int(os.environ.get("ICL_DOWN_CMD", CMD_ON))
    on, tb = stale_on()
    on = on if cmd == CMD_ON else msg(cmd)
    stock = os.environ.get("ICL_DOWN_TO") or str(ostarget.info()["stock_path"])
    fw = e.fw if os.path.isabs(e.fw) else os.path.join(os.path.abspath(U.EMU), e.fw)
    stream = os.path.join(e.tmp, "icl-down.stream")
    tool = os.path.join(os.path.abspath(U.EMU), "tools", "osupgrade.py")
    r = subprocess.run([sys.executable, "-I", tool, "encode", stock, stream], capture_output=True, text=True)
    ck("staledown: the stock upgrade stream encoded (the emulator's tools/osupgrade.py)", r.returncode == 0,
       f"{os.path.basename(stock)} {r.stderr[-200:]}")
    if r.returncode:
        return
    so, mine = main_os(e, stock), main_os(e, fw)
    old = old_only(e)
    ck("staledown: stock's MAIN OS and this build's differ, this build's own code lies past stock's image",
       so is not None and mine is not None and so[2] != mine[2] and all(lo >= so[0] + so[1] for lo, _hi in old),
       (so, mine and mine[2], [(hex(lo), hex(hi)) for lo, hi in old]))
    if so is None:
        return
    at = e.clock + 400
    up_m = int(os.environ.get("ICL_UP_M", "6000"))
    w1, w2 = sym(e, "icl_w1"), sym(e, "icl_w2")
    inquiry = bytes.fromhex("f07e7f0601f7")

    def in_old(pc):
        return any(lo <= pc < hi for lo, hi in old)

    def upgrade(name, length, events=(), reboot=False, model=True):
        flash, prof = (os.path.join(e.tmp, f"{name}.{x}") for x in ("flash", "prof"))
        for f in (flash, prof):
            if os.path.exists(f):
                os.remove(f)
        e.run(name, length, [(T_ON, "usb", on)] + list(events),
              env=dict(CACHE8 if model else {}, DTEMU_SPI_INSTANT="1", DTEMU_PROFILE_DUMP=prof),
              extra=["--flash", flash, "--usb-upgrade", f"{stream}@{at}M", "--usb-upgrade-press", "YES@1G",
                     "--every", "50M"] + (["--reboot"] if reboot else []) + ([] if model else ["--profile-after", "0"]))
        logs = os.environ.get("ICL_DOWN_LOGS") or os.path.join(U.ROOT, "build", "icl-staledown", e.tag)   # (not build/icl)
        os.makedirs(logs, exist_ok=True)
        open(os.path.join(logs, f"{name}-emu.log"), "w").write(e.log)
        up = re.findall(r"usb upgrade: (start answered.*|all received.*|request \d+ failed.*|no answer.*|YES at.*)", e.log)
        ck(f"{name}: the stock upgrade was received and YES pressed", any(u.startswith("all received") for u in up) and
           any(u.startswith("YES") for u in up), up[:4])
        ck(f"{name}: the flash erased and programmed, then the reset (RCR SOFTRST)",
           "spi flash: erasing" in e.log and "spi flash: programming" in e.log and "reset (RCR SOFTRST)" in e.log,
           [x for x in ("spi flash: erasing", "spi flash: programming", "reset (RCR SOFTRST)") if x not in e.log])
        m = re.search(r"\[\s*(\d+)\] reset \(RCR SOFTRST\)", e.log)
        samples = [int(a, 16) for a, _n in (x.split() for x in open(prof))] if os.path.exists(prof) else []
        return (int(m.group(1)) // 1000000 if m else None), samples

    reset, _ = upgrade("icl-staledown", up_m)
    good = [a for a in answers(e) if a]
    ck(f"staledown: the lock command answered once, state {1 + tb}, applies 1 (not refused)",
       len(good) == 1 and (good[0]["cmd"], good[0]["state"], good[0]["applies"]) == (CMD_ON | tb << 8, 1 + tb, 1) and
       not nacks(e),
       ([(a["cmd"], a["state"], a["applies"]) for a in good], [x.hex() for x in nacks(e)]))
    writes, _ops, _s = cachectl(e.log)
    ck("staledown: the lock's own CACR writes (0xA40CE100 at icl_w1, 0xA408E800 at icl_w2) before the reset, and no "
       "other", w2 is not None and writes == [(CACR_OFF, w1), (CACR_ON, w2)],
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes) + f" (icl_w2 {w2 and hex(w2)})")
    hl = halflock(e.log)
    ck("staledown: at the reset the half lock is on and whole (252+ lines in ways 0-1, none lost)",
       hl is not None and hl["on"] and hl["lines"] >= 252 and hl["lost"] == 0, hl)
    tour_checks(e, "stock upgrade entry", e.log, reset=True)
    if reset is None:
        return
    # through the reset into stock: events after the reset run on the new boot's clock; the host's keepalive, the
    # lock's state command (stock has no 0026: no answer) and a device inquiry 200 M after the reset on that clock
    ask = reset + 200
    length = ask + 600 + reset - e.clock
    ev = [(ask - 10 - e.clock, "usb", SH_KEEPALIVE), (ask - e.clock, "usb", msg(CMD_STATE)),
          (ask + 50 - e.clock, "usb", inquiry)]
    upgrade("icl-staledown-boot", length, ev, reboot=True)
    profs = re.findall(r"^profile: (.*), MAIN OS sha256 ([0-9a-f]{64})", e.log, re.M)
    ck("staledown-boot: stock booted from the flash (the rebooted profile's MAIN OS hash is stock's)",
       "rebooting from the flash" in e.log and len(profs) >= 2 and profs[0][1] == mine[2] and profs[1][1] == so[2],
       [(n, h[:16]) for n, h in profs])
    st = stale(e.log)
    ck("staledown-boot: no stale fetch in the new boot", st == (0, 0), st)
    writes, ops, _s = cachectl(e.log)
    stock_pc = stock_movecs()
    ck("staledown-boot: CACR written only by stock's start-up, the first write with ICINVA (every line cleared, locked "
       "ones too), none with IHLCK; no INTOUCH",
       bool(writes) and all(p in stock_pc for _v, p in writes) and writes[0][0] & ICINVA and
       not any(v & IHLCK for v, _p in writes) and ops["intouch"] == 0,
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes[:4]) + f"; {ops}")
    hl = halflock(e.log)
    cacr = re.search(r"^cachectl: cacr ([0-9a-f]+)", e.log, re.M)
    ck("staledown-boot: the half lock off in the new boot (IHLCK never set, CACR at the end without it)",
       (hl is None or (not hl["on"] and hl["changes"] == 0)) and cacr is not None and
       not int(cacr.group(1), 16) & IHLCK, (hl, cacr and cacr.group(1)))
    exc = dict((int(v), int(n)) for v, n in re.findall(r"(\d+):(\d+)", (re.findall(r"^cpu exceptions: (.*)$", e.log, re.M)
                                                                       or [""])[-1]))
    ck("staledown-boot: no access error, address error, illegal instruction, line-A / line-F or format error in the "
       "new boot (vectors 2, 3, 4, 10, 11, 14)", not any(exc.get(v) for v in (2, 3, 4, 10, 11, 14)), exc)
    tasks = re.findall(r"^  prio +\d+ entry ([0-9a-f]{8}) tcb [0-9a-f]{8}( \(running\))? sp [0-9a-f]{8} pc ([0-9a-f]{8})",
                       e.log, re.M)
    end = so[0] + so[1]
    ck("staledown-boot: stock's tasks run (10 or more, one running), every entry and pc in stock's own image",
       len(tasks) >= 10 and any(r for _a, r, _p in tasks) and
       all(so[0] <= int(x, 16) < end for a, _r, p in tasks for x in (a, p)),
       f"{len(tasks)} tasks, outside: {[(a, p) for a, _r, p in tasks if not all(so[0] <= int(x, 16) < end for x in (a, p))]}")
    ids = [m for m in e.sent if len(m) > 3 and m[1] == 0x7e]
    ours = [m for m in e.sent if len(m) > 4 and m[1:4] == b"\x7d\x52\x54"]
    ck("staledown-boot: stock's USB MIDI answers (a universal SysEx after the host's messages) and stock sent no 0026 "
       "message (no hello, no answer to the lock's state command)", bool(ids) and not ours,
       ([m.hex() for m in ids[:2]], [m[:8].hex() for m in ours[:4]]))
    # the same once more without the cache model, sampled: the new boot never starts a block in this build's own code
    _, samples = upgrade("icl-staledown-prof", length, ev, reboot=True, model=False)
    profs = re.findall(r"^profile: (.*), MAIN OS sha256 ([0-9a-f]{64})", e.log, re.M)
    ck("staledown-prof: stock booted from the flash here too", len(profs) >= 2 and profs[1][1] == so[2],
       [(n, h[:16]) for n, h in profs])
    bad = sorted({hex(a) for a in samples if in_old(a)})
    inside = sum(so[0] <= a < end for a in samples)
    ck("staledown-prof: the new boot sampled (block starts in stock's image), none in this build's own code (its boot "
       "stub and blob, its DDR run area)", inside >= 1000 and not bad,
       f"{len(samples)} distinct block starts sampled, {inside} in stock's image, in this build's code {bad[:8]}")


def windows(e, name, snap, start, lock, tail=400, events=(), env=None, at_cut=False):
    """one run from snap with the lock's op (lock: CMD_ON, CMD_OFF or None) at T_ON; -> the codec's words"""
    ev = ([(T_ON, "usb", msg(lock))] if lock is not None else []) + list(events)
    w = os.path.join(e.tmp, f"{name}.wav")
    e.run(name, tail, ev, snap=snap, start=start, env=env, extra=["--wav", w], at_cut=at_cut)
    import skips_emu as K
    return K.wav_data(w), e.log


def null_states(e):
    """[(name, snapshot, clock, events, quiet)]: the base after an RS trig (its reverb ringing), the busy projects A
    and B stopped (2 s after STOP) and playing; made once"""
    import skips_emu as K
    if not hasattr(e, "icl_states"):
        rs = e.run("icl-null-rs", 230, [(10, "press", "RS")], save=True)
        st = [("base-rs", rs, e.clock + 230, K.UI_EVENTS, True)]
        for proj in ("A", "B"):
            (_, s, c), (_, p, cp) = K.level_states(e, proj)
            st += [(f"{proj}-stop", s, c, K.UI_EVENTS, True), (f"{proj}-play", p, cp, K.PLAY_EVENTS, False)]
        e.icl_states = st
    return e.icl_states


def t_null(e):
    """the lock changes no computed value: the codec's 16 channels with the lock on under the 8 KB model against
    the same run without the model (the same instructions; only a stale line could differ) bit for bit; and lock on
    against no lock (both under the model): quiet windows all 16 channels, playing 0..11 (12..15 move with timing). The
    three runs of a window go from one point (U.aligned)."""
    import skips_emu as K
    for name, snap, c, evs, quiet in null_states(e):
        how = {"on": (CMD_ON, CACHE8), "nomodel": (CMD_ON, None), "none": (None, CACHE8)}
        (on, log), (flat, _), (off, _) = U.aligned(e, tuple(how), lambda k, at_cut: windows(
            e, f"icl-null-{name}-{k}", snap, c, how[k][0], events=evs, env=how[k][1], at_cut=at_cut)).values()
        hl = halflock(log)
        ck(f"null {name}: the lock was on through the window (the model's half lock, 252+ lines)",
           hl is not None and hl["on"] and hl["lines"] >= 252, hl)
        ck(f"null {name}: three outputs of the same length", len(on) == len(flat) == len(off) > 0,
           (len(on), len(flat), len(off)))
        mch, mn = K.wav_diff(on, flat)
        ck(f"null {name}: lock on, with the cache model against without, all 16 channels bit for bit", not mch,
           f"{mn} words in {mch}")
        dch, dn = K.wav_diff(on, off)
        print(f"    {name}: lock on vs no lock: {dn} words differ in channels {dch}")
        if quiet:
            ck(f"null {name}: quiet window: lock on against no lock, all 16 channels bit for bit", not dch,
               f"{dn} words in {dch}")
        else:
            ck(f"null {name}: playing: lock on against no lock, channels 0..11 bit for bit (12..15: the FX returns, which "
               "move with the interrupt's timing; skips_emu.py null)", set(dch) <= K.TIMING_CHANNELS, f"{dn} words in {dch}")


# the timing emulator with the lock in its tags (feature/icache-lock; RYTM_EMU_ICL_TIMING, default the sibling
# emu-icache-timing): the guest's own preload, the host's op at the start of the run
def icl_shim(e):
    timing = os.environ.get("RYTM_EMU_ICL_TIMING") or os.path.join(os.path.dirname(os.path.abspath(U.EMU)),
                                                                     "emu-icache-timing")
    dt = os.path.join(timing, "target", "release", "dtboot")
    ok = os.path.exists(dt)
    ck("timing: the lock's timing emulator is built (RYTM_EMU_ICL_TIMING)", ok, dt)
    shim = os.path.join(e.tmp, "icl-timing")
    os.makedirs(shim, exist_ok=True)
    for d, src in (("target", os.path.join(timing, "target")), ("fw", os.path.join(os.path.abspath(U.EMU), "fw")),
                   ("sections", os.path.join(os.path.abspath(U.EMU), "sections"))):
        if not os.path.exists(os.path.join(shim, d)):
            os.symlink(src, os.path.join(shim, d))
    return shim if ok else None


def tparse(log):
    """the timing summary of one run"""
    r = {}
    m = re.search(r"(\d+) instructions \((\d+) executed", log)
    if m:
        r.update(total=int(m.group(1)), ex=int(m.group(2)))
    m = re.search(r"timing: fn \w+: (\d+) calls, (\d+) cycles = ([\d.]+) us a call, ([\d.]+) instr a call, max (\d+) "
                  r"cycles", log)
    if m:   # (the cycles printed are a call's mean: the total from the us, 264 MHz)
        r.update(calls=int(m.group(1)), cyc=int(m.group(1)) * float(m.group(3)) * 264.0, max=int(m.group(5)))
    m = re.search(r"fills: i outside (\d+) inside (\d+); d outside (\d+) inside (\d+); blocks (\d+); icinva (\d+) "
                  r"cpushl_i (\d+); lock (\w+) lines (\d+); intouch (\d+) fills (\d+) spills (\d+); locked lines lost (\d+)",
                  log)
    if m:
        r.update(i_out=int(m.group(1)), i_in=int(m.group(2)), lock=m.group(8), nlock=int(m.group(9)),
                 intouch=int(m.group(10)), lost=int(m.group(13)))
    return r


def tdiff(e, shim, name, snap, start, lock, rr="set", lead=120, length=400, extra_env=None):
    """the window [lead, lead + length] (M instructions-equivalent) of a timing run from snap, with the host's op
    (lock: CMD_ON / CMD_OFF / None) at T_ON: two runs (lead, lead + length; the emulator is exact, so their first
    lead is the same) and their difference -> {us, max_us?, busy, i_in, i_out a block, calls, lock, nlock, lost}"""
    import skips_emu as K
    sc = lambda x: int(x * K.HT_SC)   # noqa: E731
    env = dict({"DTEMU_TIMING": "exact", "DTEMU_TIMING_FN": f"{K.ISR:x}", "DTEMU_TIMING_FN_END": f"{K.ISR_END:x}",
                "DTEMU_IC_RR": rr}, **(extra_env or {}))
    ev = [(sc(T_ON), "usb", cmd_msg(lock))] if lock is not None else []
    real, U.EMU = U.EMU, shim
    out = []
    try:
        for n in (lead, lead + length):
            e.run(f"{name}-{n}", sc(n), ev, snap=snap, start=start, env=env)
            out.append(tparse(e.log))
    finally:
        U.EMU = real
    a, b = out
    if not all(k in a and k in b for k in ("calls", "cyc", "ex", "total")):
        return dict(b, bad=True)
    calls = b["calls"] - a["calls"]
    r = dict(calls=calls, us=(b["cyc"] - a["cyc"]) / calls / 264.0 if calls else 0.0,
             busy=100.0 * (b["ex"] - a["ex"]) / (b["total"] - a["total"]), lock=b.get("lock"), nlock=b.get("nlock"),
             lost=b.get("lost"), intouch=b.get("intouch"))
    if "i_in" in a and "i_in" in b and calls:
        r.update(i_in=(b["i_in"] - a["i_in"]) / calls, i_out=(b["i_out"] - a["i_out"]) / calls)
    r["max_us"] = b.get("max", 0) / 264.0   # the whole run's worst call (the lead's included)
    return r


def level_cached(e, proj):
    if not hasattr(e, "icl_levels"):
        e.icl_levels = {}
    if proj not in e.icl_levels:
        import skips_emu as K
        e.icl_levels[proj] = K.level_states(e, proj)
    return e.icl_levels[proj]


def t_gap(e):
    """an apply while project A plays (the timing emulator, the lock in its tags): the load meter's window with the
    apply against the same window without it: the longest gap between two blocks at most 100 us longer and under two
    blocks, no block lost (interrupts = blocks), the worst block at most 100 us longer."""
    import skips_emu as K
    shim = icl_shim(e)
    if not shim:
        return
    (_, _, _), (_, play, c) = level_cached(e, "A")
    sc = lambda x: int(x * K.HT_SC)   # noqa: E731
    res = {}
    for mode in ("apply", "none"):
        ev = [(sc(t), k, v) for t, k, v in L.lease(1000)]
        if mode == "apply":   # (ICL_GAP_TABLE=1: the apply locks table 1)
            ev.append((sc(600), "usb", msg(CMD_ON, 1) if os.environ.get("ICL_GAP_TABLE") == "1" else msg(CMD_ON)))
        real, U.EMU = U.EMU, shim
        try:
            e.run(f"icl-gap-{mode}", sc(1000), ev, snap=play, start=c, env={"DTEMU_TIMING": "exact"})
        finally:
            U.EMU = real
        res[mode] = [d for d in L.reports(e) if d]
        if mode == "apply":
            res["ans"] = [a for a in answers(e) if a]
    ap = [d for d in res["apply"] if d["flags"] & 256]
    ck("gap: the apply was answered and one window says so (256)", len(res["ans"]) == 1 and len(ap) == 1,
       ([d["flags"] for d in res["apply"]], len(res["ans"])))
    if len(ap) != 1:
        return
    w = ap[0]
    same = [d for d in res["none"] if d["seq"] == w["seq"]]
    ck("gap: the run without the apply has that window", bool(same), [d["seq"] for d in res["none"]])
    if not same:
        return
    n = same[0]
    us = lambda x, d: x * d["win_blk"] * 2000.0 / 3 / d["win_t"] if d["win_t"] else 0   # noqa: E731
    g1, g0, m1, m0 = us(w["g_max"], w), us(n["g_max"], n), us(w["r_max"], w), us(n["r_max"], n)
    print(f"    the apply's window: longest gap {g1:.0f} us (without the apply {g0:.0f}), worst block {m1:.0f} us "
          f"({m0:.0f}); the apply's masked time {res['ans'][0]['t_apply'] / 132.0:.1f} us")
    ta = res["ans"][0]["t_apply"] / 132.0
    # the apply masks every interrupt for ta: a block due then starts late by ta at most, so the longest gap grows by at
    # most ta (+5 us: the window's gap is measured between two entries, a few instructions apart from the mask's ends).
    # 3 lines of routine, 256 INTOUCH fills: 75.9 us here; a slower routine (a 4th line, an extra loop) goes over 90.
    # How much of ta shows in the gap depends on where in the audio block period the apply lands, not on the code:
    # the lock build with the apply at 600 / 650 / 700 / 750 / 800 ms measured +41 / +46 / +35 / +41 / +13 us (masked
    # 76.0 us each), so the earlier build's +28 and this one's +41 are two such phases; the bound stays ta + 5.
    ck("gap: the apply's masked time at most 90 us (the timing emulator: 256 fills from DDR)", 0 < ta <= 90, f"{ta:.1f} us")
    ck("gap: the longest gap at most the masked time (+5 us) longer than without the apply",
       g1 <= g0 + ta + 5, f"{g1:.0f} vs {g0:.0f} us, masked {ta:.1f} us")
    ck("gap: no block lost in that window (interrupts = blocks)", w["r_n"] == w["win_blk"], (w["r_n"], w["win_blk"]))
    # the first block after the apply runs with the unlocked half emptied (refills); measured -3 us at 600 ms (-37..-1
    # at the four other ticks: the worst block of the window is not always the one after the apply)
    ck("gap: the worst block at most 20 us longer than without the apply", m1 <= m0 + 20, f"{m1:.0f} vs {m0:.0f} us")


def t_f8(e):
    """lock on against off where the rest of the Rytm could pay: busy % and the interrupt on the busy projects
    (busylevel's states), SCOPE's frames a second (busyfps), STOP with held trigs (heldtrig) and a project load's
    time; the lock on must not be worse."""
    import skips_emu as K
    import sfx_emu as S
    shim = icl_shim(e)
    if not shim:
        return
    for proj in ("A", "B"):
        for st, snap, c in level_cached(e, proj):
            off = tdiff(e, shim, f"icl-f8-{proj}-{st}-off", snap, c, None)
            on = tdiff(e, shim, f"icl-f8-{proj}-{st}-on", snap, c, CMD_ON)
            print(f"    busylevel {proj} {st}: busy {off.get('busy', 0):.2f} -> {on.get('busy', 0):.2f} %, the interrupt "
                  f"{off.get('us', 0):.1f} -> {on.get('us', 0):.1f} us a block (lock {on.get('lock')} {on.get('nlock')})")
            ck(f"f8 busylevel {proj} {st}: the lock on in the timing emulator's tags (252+ lines in ways 0-1)",
               on.get("lock") == "true" and (on.get("nlock") or 0) >= 252, (on.get("lock"), on.get("nlock")))
            ck(f"f8 busylevel {proj} {st}: lock on not busier and the interrupt not longer than off",
               not off.get("bad") and not on.get("bad") and on["busy"] <= off["busy"] and on["us"] <= off["us"],
               (off.get("busy"), on.get("busy"), off.get("us"), on.get("us")))
    # SCOPE frames (the engine core as the host); the op over USB at T_ON into each run
    real_run = K.subprocess.run
    for proj in ("A",):
        card = os.path.join(e.tmp, f"icl-fps-{proj}.img")
        import subprocess as sp
        sp.run(["cp", "-c", e.card, card], check=True)
        (_, _, _), (_, play, clock) = level_cached(e, proj)
        for st in ("stop", "play"):
            fr = {}
            for mode in ("off", "on"):
                c2 = os.path.join(e.tmp, f"icl-fps-{proj}-{st}-{mode}.img")
                sp.run(["cp", "-c", card, c2], check=True)
                f = os.path.join(e.tmp, "icl-lock-on.syx")
                open(f, "wb").write(msg(CMD_ON))

                class P:
                    def __getattr__(self, k):
                        return getattr(sp, k)

                    def run(self, cmd, *a, **kw):
                        if mode == "on" and isinstance(cmd, list) and cmd and cmd[0].endswith("dtboot"):
                            cmd = cmd + ["--usb-midi-file", f"{f}@{clock + int(T_ON * K.HT_SC)}M"]
                        return real_run(cmd, *a, **kw)
                K.subprocess = P()
                try:
                    r = K.fps_run(e, shim, f"icl-fps-{proj}-{st}-{mode}", play, clock, c2, st == "stop")
                finally:
                    K.subprocess = sp
                fr[mode] = r.get("frames") or 0
            print(f"    busyfps {proj} {st}: {fr['off']:.1f} -> {fr['on']:.1f} new frames a second")
            ck(f"f8 busyfps {proj} {st}: lock on at least as many frames a second as off (0.3 slack: whole frames in "
               "a 3 s window)", fr["on"] >= fr["off"] - 0.3, fr)
    # held trigs: STOP's latency with 4 held (heldtrig's runs on this build), off and on
    lat = {}
    for mode in ("off", "on"):
        with Inject(CMD_ON if mode == "on" else None):
            bx, lt = K.heldtrig_runs(e, U.EMU, shim, False)
        lat[mode] = (lt, bx)
    print(f"    heldtrig: STOP with 4 held {lat['off'][0]} -> {lat['on'][0]} ms; busy cycles N=0/4 {lat['off'][1]} -> "
          f"{lat['on'][1]}")
    ck("f8 heldtrig: STOP with 4 held trigs no later with the lock on (2 ms slack: 1 M-cycle steps)",
       None not in (lat["off"][0], lat["on"][0]) and lat["on"][0] <= lat["off"][0] + 2, (lat["off"][0], lat["on"][0]))
    # a project load's time: LOAD PROJECT's YES to 0026's 10 <project> (the timing emulator, from the base)
    tl = {}
    for mode in ("off", "on"):
        ev, t = S.proj_keys(T_ON + GAP, False)
        yes = ev[-1][0]
        evs = ([(int(T_ON * K.HT_SC), "usb", msg(CMD_ON))] if mode == "on" else []) + \
              [(int(a * K.HT_SC), k, v) for a, k, v in ev]
        real, U.EMU = U.EMU, shim
        try:
            e.run(f"icl-load-{mode}", int((yes + 2500) * K.HT_SC), evs,
                  env={"DTEMU_TIMING": "exact", "DTBOOT_PEEK": "40000000"}, extra=["--every", "2M"])
        finally:
            U.EMU = real
        tl[mode] = load_time(e, f"icl-load-{mode}", e.clock + int(yes * K.HT_SC))
    print(f"    project load (YES to 10 <project>): {tl['off']} -> {tl['on']} M cycles")
    ck("f8 load: a project load no slower with the lock on (1 % slack)", None not in tl.values() and
       tl["on"] <= tl["off"] * 1.01, tl)


def load_time(e, run, yes):
    """M cycles from yes to the first 10 <project> 0026 sent after it, or None (the run printed usb_midi_out's length
    every 2 M: --every 2M and DTBOOT_PEEK, as sp_emu.py's timed())"""
    marks, clock = [], None
    for line in e.log.splitlines():
        m = re.match(r"^\s*(\d+)M (?:pc|busy)=", line)
        if m:
            clock = int(m.group(1))
        m = re.search(r"usb_midi_out=(\d+)", line)
        if m and clock is not None:
            marks.append((clock, int(m.group(1))))
    path = os.path.join(e.tmp, f"{run}.usb")
    dump = open(path, "rb").read() if os.path.exists(path) else b""
    pos = 0
    for m in U.sysex(dump):
        pos = dump.index(m, pos) + len(m)
        if len(m) > 5 and m[4] == 0x10:
            c = next((ck for ck, n in marks if n >= pos), None)
            if c is not None and c >= yes:
                return c - yes
    return None


# ---- the cost table (the timing emulator with the lock in its tags) -----------------------------------------------
# Per state (busy projects A and B as busylevel's, the idle base; stopped and playing) and replacement counter
# (DTEMU_IC_RR set / global / alt): the audio interrupt's us a block and worst block, I-refills a block inside / outside
# it, busy %: lock off against the guest's own preload (the host's op at T_ON; the window [COST_LEAD, COST_LEAD +
# COST_W] by two runs' difference, the same window for off), and the earlier study's method on this build (DTEMU_ILOCK
# with the table, one run from the snapshot, against the same run with nothing).
COST_W, COST_LEAD = 400, 120
COST_STATES = ("busyA-stop", "busyA-play", "busyB-stop", "busyB-play", "idle-stop", "idle-play")
COST_RR = ("set", "global", "alt")
# the earlier study's reference figures (lock S; its build and DTEMU_ILOCK): (base us, lock us) by state and counter
REF_COST = {("busyA-stop", "set"): (587.8, 544.2), ("busyA-stop", "alt"): (587.8, 543.8), ("busyA-stop", "global"): (584.5, 544.1),
         ("busyA-play", "set"): (598.3, 554.0), ("busyA-play", "alt"): (598.3, 553.3), ("busyA-play", "global"): (596.2, 553.8),
         ("idle-stop", "set"): (441.2, 412.4), ("idle-stop", "alt"): (441.2, 412.4), ("idle-stop", "global"): (423.2, 410.0),
         ("idle-play", "set"): (526.4, 486.7), ("idle-play", "alt"): (526.4, 486.1), ("idle-play", "global"): (519.9, 485.9)}


def cost_dir(e):
    d = os.path.join(U.ROOT, "build", "icl", "cost", e.tag)
    os.makedirs(os.path.join(d, "snaps"), exist_ok=True)
    return d


def cost_states(e):
    """the six states' snapshots, made once into build/icl/cost/<tag>/snaps: {state: (snapshot, start)}"""
    import shutil
    import json
    d = os.path.join(cost_dir(e), "snaps")
    out = {}
    for st in COST_STATES:
        f = os.path.join(d, f"{st}.snap")
        if os.path.exists(f) and os.path.exists(f + ".json"):
            out[st] = (f, json.load(open(f + ".json"))["start"])
    if len(out) == len(COST_STATES):
        return out
    made = {}
    for proj in ("A", "B"):
        for st, snap, c in level_cached(e, proj):
            made[f"busy{proj}-{st}"] = (snap, c)
    made["idle-stop"] = (e.snap, e.clock)
    p = e.run("icl-cost-idle-play", 300, [(10, "press", "PLAY")], save=True)
    made["idle-play"] = (p, e.clock + 300)
    for st, (snap, c) in made.items():
        f = os.path.join(d, f"{st}.snap")
        shutil.copy(snap, f)
        start = c + e.late.get(snap, 0)
        json.dump({"start": start}, open(f + ".json", "w"))
        out[st] = (f, start)
    return out


def ilock_file(e):
    f = os.path.join(cost_dir(e), "table.txt")
    open(f, "w").write("".join(f"{a:x}\n" for a in table(e)))
    return f


def cost_job(e, shim, st, rr, snap, start):
    """one state and counter: four measurements, cached as JSON"""
    import json
    import skips_emu as K
    f = os.path.join(cost_dir(e), f"{st}.{rr}.json")
    if os.path.exists(f):
        return json.load(open(f))
    r = {"off": tdiff(e, shim, f"icl-cost-{st}-{rr}-off", snap, start, None, rr, COST_LEAD, COST_W),
         "guest": tdiff(e, shim, f"icl-cost-{st}-{rr}-guest", snap, start, CMD_ON, rr, COST_LEAD, COST_W)}
    sc = lambda x: int(x * K.HT_SC)   # noqa: E731
    env = {"DTEMU_TIMING": "exact", "DTEMU_TIMING_FN": f"{K.ISR:x}", "DTEMU_TIMING_FN_END": f"{K.ISR_END:x}",
           "DTEMU_IC_RR": rr}
    for mode, extra in (("ref_off", {}), ("ref_ilock", {"DTEMU_ILOCK": ilock_file(e)})):
        real, U.EMU = U.EMU, shim
        try:
            e.run(f"icl-cost-{st}-{rr}-{mode}", sc(COST_W), [], snap=snap, start=start, env=dict(env, **extra))
        finally:
            U.EMU = real
        t = tparse(e.log)
        if "calls" in t:
            t.update(us=t["cyc"] / t["calls"] / 264.0, busy=100.0 * t["ex"] / t["total"], max_us=t["max"] / 264.0)
            if "i_in" in t:
                t.update(i_in=t["i_in"] / t["calls"], i_out=t["i_out"] / t["calls"])
        r[mode] = t
    json.dump(r, open(f, "w"))
    return r


def t_cost(e):
    """the cost table: lock off against the guest's preload, and the earlier study's DTEMU_ILOCK method on this build,
    per state and counter; the guest's gain within 1 us of DTEMU_ILOCK's on this build, and of the study's figures (reported)."""
    shim = icl_shim(e)
    if not shim:
        return
    states = cost_states(e)
    only = [x for x in os.environ.get("ICL_COST_ONLY", "").split(",") if x]
    rows = []
    for st in COST_STATES:
        for rr in COST_RR:
            if only and f"{st}:{rr}" not in only and st not in only:
                continue
            snap, start = states[st]
            rows.append((st, rr, cost_job(e, shim, st, rr, snap, start)))
    if only:
        return
    lines = ["| state | counter | off us (max) | guest lock us (change) (max) | refills in/out off -> on | busy off -> on | "
             "ILOCK: off -> lock (change) | study: base -> lock S (change) |", "|" + "---|" * 8]
    for st, rr, r in rows:
        o, g, no, nl = r["off"], r["guest"], r["ref_off"], r["ref_ilock"]
        if o.get("bad") or g.get("bad") or "us" not in no or "us" not in nl:
            ck(f"cost {st} {rr}: every run measured", False, r)
            continue
        dg, dn = g["us"] - o["us"], nl["us"] - no["us"]
        note = REF_COST.get((st, rr))
        nd = (note[1] - note[0]) if note else None
        lines.append(f"| {st} | {rr} | {o['us']:.1f} ({o['max_us']:.0f}) | {g['us']:.1f} ({dg:+.1f}) ({g['max_us']:.0f}) | "
                     f"{o.get('i_in', 0):.0f}/{o.get('i_out', 0):.0f} -> {g.get('i_in', 0):.0f}/{g.get('i_out', 0):.0f} | "
                     f"{o['busy']:.1f} -> {g['busy']:.1f} | {no['us']:.1f} -> {nl['us']:.1f} ({dn:+.1f}) | "
                     + (f"{note[0]:.1f} -> {note[1]:.1f} ({nd:+.1f})" if note else "-") + " |")
        ck(f"cost {st} {rr}: the guest's lock is on in the tags (252+ lines), nothing lost",
           g.get("lock") == "true" and (g.get("nlock") or 0) >= 252 and g.get("lost") == 0, (g.get("lock"), g.get("nlock")))
        ck(f"cost {st} {rr}: the guest's gain within 1 us of DTEMU_ILOCK's on this build ({dg:+.1f} vs {dn:+.1f})",
           abs(dg - dn) <= 1.0, (round(dg, 2), round(dn, 2)))
        if note:
            print(f"    {st} {rr}: gain {dg:+.1f} us (ILOCK {dn:+.1f}), the study's {nd:+.1f}: "
                  f"{'within' if abs(dg - nd) <= 1.0 else 'NOT within'} 1 us")
    table_md = "\n".join(lines)
    open(os.path.join(cost_dir(e), "table.md"), "w").write(table_md + "\n")
    print(table_md)


SRAM_RUN = 0x80002B00
VECS = [2, 3, 4, 8, 10, 11, 14] + list(range(32, 48)) + [61]   # the vectors the probe points at its stub


def faults(log):
    """dtboot's fault lines -> [(vector, pc)]"""
    return [(int(v), int(pc, 16)) for v, pc in re.findall(r"fault vector (\d+) at 0x([0-9a-f]+)", log)]


def watch_sites(log):
    """dtboot's `watch: sites:` line -> {pc: writes}"""
    m = re.search(r"watch: sites: \d+ of \d+ logged: (.*)", log)
    return {int(a, 16): int(n) for a, n in re.findall(r"([0-9a-f]{8})x(\d+)", m.group(1))} if m else {}


def probe_state(e, snap):
    """(the SRAM run's 64 bytes, the vectors) in a snapshot"""
    v = e.peek(snap, 0x40000000, 256)
    vec = [v[4 * n:4 * n + 4].hex() for n in VECS]
    return e.peek(snap, SRAM_RUN, 64), vec


def probe_want(e, base):
    """the state a probe run must end in: the base's, but vector 32 the meter's lm_svec (its lease runs to the end)"""
    sv = sym(e, "lm_svec")
    vec = [f"{sv:08x}" if n == 32 and sv is not None else x for n, x in zip(VECS, base[1])]
    return base[0], vec


def t_probe(e):
    """the SRAM fetch probe: both runs timed, then everything as it was; with the fetch refused (as a RAMBAR that
    masks code fetches would: the emulator's DTEMU_SRAM_NOFETCH=1) the stub answers "no" and the unit keeps running."""
    a, z, lp = sym(e, "icl_probe"), sym(e, "icl_prec"), sym(e, "icl_lp")
    have = None not in (a, z, lp)
    ck("probe: the build has icl_probe, icl_prec, icl_lp (64 bytes)", have and sym(e, "icl_lpe") - lp == 64, (a, z, lp))
    a, stub_end = (a, z + 32) if have else (1, 0)   # (without them every write below counts as foreign)
    base = probe_state(e, e.snap)
    T = L.T_ON
    ev = L.lease(T + 900) + [(T + 300, "usb", msg(CMD_PROBE)), (T + 400, "usb", msg(CMD_STATE)),
                             (T + 500, "usb", msg(CMD_PROBE)), (T + 600, "usb", msg(CMD_STATE))]
    for name, env in (("icl-probe", {}), ("icl-probe-nofetch", {"DTEMU_SRAM_NOFETCH": "1"})):
        no = bool(env)
        snap = e.run(name, T + 900, ev, env=dict({"DTEMU_NO_JIT": "1"}, **env), save=True,
                     extra=["--watch", f"{SRAM_RUN:x}:40"])
        good = answered(name, answers(e), nacks(e), 4)
        if len(good) != 4:
            continue
        p0, p1 = good[0], good[2]
        want = 4 | 2 << 8 if no else 1
        ck(f"{name}: caps say the probe (bit 1); each probe's res and p_res {want:#x}" +
           (" (a fault in the SRAM run, vector 2: no)" if no else " (both ran)"),
           all(g["caps"] & 2 for g in good) and (p0["res"], p0["p_res"], p1["res"], p1["p_res"]) == (want & 0xff, want,
                                                                                                    want & 0xff, want),
           [(g["cmd"], g["res"], g["p_res"]) for g in good])
        ck(f"{name}: the DDR run timed" + (", the SRAM run not (0)" if no else " and the SRAM run timed"),
           p0["p_ddr"] > 0 and ((p0["p_sram"] == 0) if no else p0["p_sram"] > 0), (p0["p_ddr"], p0["p_sram"]))
        ck(f"{name}: the state answers carry the last probe", good[1]["p_res"] == want and good[3]["p_res"] == want,
           (good[1]["p_res"], good[3]["p_res"]))
        f = faults(e.log)
        ck(f"{name}: " + ("exactly two faults, vector 2 at the SRAM run's first word (one a probe)" if no else
                          "no fault"), f == ([(2, SRAM_RUN)] * 2 if no else []), f)
        end = probe_state(e, snap)
        ck(f"{name}: the 64 bytes and the {len(VECS)} vectors at the end as in the base, vector 32 the meter's (put back)",
           end == probe_want(e, base), (end[0].hex()[:32], end[1], base[1]))
        w = watch_sites(e.log)
        ck(f"{name}: only the probe wrote the SRAM run: 64 writes (2 probes x 16 copied + 16 put back), all from "
           "icl_probe", sum(w.values()) == 64 and all(a <= pc < stub_end for pc in w), {hex(k): v for k, v in w.items()})
        ds = [d for d in L.reports(e) if d]
        late = [d for d in ds if d["seq"] >= 1 and d["flags"] & 256]
        ck(f"{name}: the meter goes on after the probes (windows up to the end), two windows say 256, none lost its "
           "vectors", len(ds) >= 6 and len(late) == 2 and not any(d["flags"] & 48 for d in ds),
           [(d["seq"], d["flags"]) for d in ds])
    if not have:
        return
    # every one of the 24 vectors points at the stub while the loop runs, not only back as before after it (the end
    # state above passes too when a vector is never hooked): a break at the DDR run's first instruction (icl_lp) and
    # at the instruction after the SRAM run's jsr (dtboot breaks in DDR only; nothing writes the vectors between the
    # two), the vector table read from the snapshot taken at the break
    body = e.peek(e.snap, a, z - a)
    j = body.find(bytes.fromhex("4eb9") + SRAM_RUN.to_bytes(4, "big"))   # jsr (SRAM_RUN).l
    ck("probe: icl_probe calls the SRAM run (jsr 0x80002b00)", j >= 0, j)
    ev = L.lease(T + 600) + [(T + 300, "usb", msg(CMD_PROBE))]
    for name, at, where in (("icl-probe-ddr", lp, "at the DDR run's first instruction"),
                            ("icl-probe-sram", a + j + 6, "right after the SRAM run")):
        if j < 0 and at != lp:
            continue
        snap = e.run(name, T + 600, ev, env={"DTEMU_NO_JIT": "1"}, save=True, extra=["--break", f"{at:x}"])
        hit = f"BREAK at 0x{at:08x}" in e.log
        vec = probe_state(e, snap)[1] if hit else []
        off = [n for n, x in zip(VECS, vec) if int(x, 16) != z]
        ck(f"{name}: {where} all {len(VECS)} vectors (2 3 4 8 10 11 14, 32..47, 61) point at icl_prec",
           hit and len(vec) == len(VECS) and not off, f"break hit {hit}; vectors not on the stub: {off}")
    # the recovery state is written before any vector points at the stub: SP (move.l %sp,iclp) and the phase come
    # before `lea icl_prec,%a1`, the start of the loop that points the vectors (body: icl_probe's bytes, above)
    iclp = sym(e, "iclp")
    sp_at = body.find(bytes.fromhex("23cf") + (iclp or 0).to_bytes(4, "big"))
    ph_at = body.find(bytes.fromhex("23c0") + ((iclp or 0) + 8).to_bytes(4, "big"))
    stub_at = next((i for i in range(0, len(body) - 3, 2) if body[i:i + 2] == b"\x43\xfa" and
                    a + i + 2 + int.from_bytes(body[i + 2:i + 4], "big", signed=True) == z),
                   body.find(bytes.fromhex("43f9") + z.to_bytes(4, "big")))   # lea (icl_prec,%pc),%a1 or its abs.l form
    ck("probe: SP and the phase are noted before the vectors point at the stub (a fault in between finds them)",
       iclp is not None and 0 <= sp_at < stub_at and 0 <= ph_at < stub_at, (sp_at, ph_at, stub_at))
    # a TRAP #0 at the loop's start (icl_lp's first word poked: the copy in the SRAM gets it too, the read-back agrees):
    # the DDR run takes vector 32 (stock's context switch, or the meter's wrapper of it) into the stub, not into stock
    ev = L.lease(T + 600) + [(T + 300, "usb", msg(CMD_PROBE)), (T + 400, "usb", msg(CMD_STATE))]
    snap = e.run("icl-probe-trap", T + 600, ev, env={"DTEMU_NO_JIT": "1"}, save=True,
                 extra=["--poke", f"{lp:x}=4e4051fc"])
    good = answered("icl-probe-trap", answers(e), nacks(e), 2)
    if len(good) == 2:
        ck("icl-probe-trap: the DDR run's TRAP #0 landed in the stub: res 3, vector 32; the state answer carries it",
           (good[0]["res"], good[0]["p_res"], good[1]["p_res"]) == (3, 3 | 32 << 8, 3 | 32 << 8),
           [(g["res"], hex(g["p_res"])) for g in good])
    end = probe_state(e, snap)
    ck(f"icl-probe-trap: the 64 bytes and the {len(VECS)} vectors at the end as in the base, vector 32 the meter's (put "
       "back)", end == probe_want(e, base), (end[0].hex()[:32], end[1][7:9], base[1][7:9]))
    ds = [d for d in L.reports(e) if d]
    ck("icl-probe-trap: the meter goes on to the end, no window lost its vectors",
       len(ds) >= 4 and not any(d["flags"] & 48 for d in ds), [(d["seq"], d["flags"]) for d in ds])


def t_slotread(e):
    """the lock and the slot read in the same UI ticks: every answer out, the locked lines as after the apply alone
    (table 0, then table 1)."""
    for k, on in (("", CMD_ON), ("1", (CMD_ON, 1))):
        slotread_run(e, k, on)


def slotread_run(e, k, on):
    import sw_emu as W
    pk = W.pokes(e)
    t1 = W.T0                  # after the port-up hello (the slot read answers from then on) and the apply's answer;
    # requests 0.1 M (0.5 ms) apart fall in one UI tick
    ev = [(t1, "usb", W.info_req(70, 1, 2)), (t1 + 0.1, "usb", msg(CMD_STATE)),
          (t1 + GAP, "usb", W.pull_req(71, 3, 0, 256)), (t1 + GAP + 0.1, "usb", msg(CMD_STATE)),
          (t1 + 2 * GAP, "usb", W.info_req(72, 1, 1)), (t1 + 2 * GAP + 0.1, "usb", W.pull_req(73, 2, 0, 256)),
          (t1 + 2 * GAP + 0.2, "usb", msg(CMD_STATE))]
    tail = t1 + 4 * GAP - T_ON - GAP
    n, state = f"slotread{k}", 2 if k else 1
    _, _, alone, _ = lock_run(e, f"icl-{n}-alone", [on], tail=tail, extra=pk)
    ans, nk, lines, s = lock_run(e, f"icl-{n}", [on], tail=tail, events=ev, save=True, extra=pk)
    i6, i7 = W.answers(e, 0x66), W.answers(e, 0x67)
    good = answered(n, ans, nk, 4)
    ck(f"{n}: every state answer says the lock is on, applied once (state {state}, applies 1)",
       len(good) == 4 and all((a["state"], a["applies"]) == (state, 1) for a in good[1:]),
       [(a["cmd"], a["state"], a["applies"]) for a in good])
    ck(f"{n}: the info beside a state answered (id 70, 2 slots), the one replaced within its tick (72) not",
       [(x["id"], x["status"], x.get("count")) for x in i6] == [(70, 0, 2)], [(x["id"], x["status"]) for x in i6])
    ck(f"{n}: both pulls answered (71 beside a state, 73 beside an info and a state)",
       [(x["id"], x["status"]) for x in i7] == [(71, 0), (73, 0)], [(x["id"], x["status"]) for x in i7])
    by = {x["id"]: x for x in i7}
    if 71 in by and 73 in by:
        W.pull_checks(e, s, by[71], 3, 0, 256, 71, f"{n} 71")
        W.pull_checks(e, s, by[73], 2, 0, 256, 73, f"{n} 73")
    ck(f"{n}: nothing refused by the slot read", not W.refusals(e, 0x66) and not W.refusals(e, 0x67),
       (W.refusals(e, 0x66), W.refusals(e, 0x67)))
    ck(f"{n}: the locked ways hold the same lines as after the apply alone", bool(alone) and sorted(lines) ==
       sorted(alone), (len(alone), len(lines), len(set(alone) ^ set(lines))))


# ---- the second table (the host's 5A 01 64 1 <table>: 0 the default, 1 the second; state 2 = locked with table 1) ----
ON1, ON0 = (CMD_ON, 1), (CMD_ON, 0)


def locked_exactly(name, lines, want, own):
    """the locked ways hold the table want and nothing else: at most 3 of the routine's own lines (option c), and a
    table line missing only in a set where one of those took a way"""
    got, want = set(lines), set(want)
    mine = got & own
    other = got - want - own
    missing = want - got
    own_sets = {a >> 4 & 127 for a in mine}
    ck(f"{name}: the locked ways hold exactly the table's {len(want)} lines (a line missing only where one of the "
       f"routine's own, at most 3, took its set's way), no line of the other table or anything else",
       len(want) == 256 and not other and len(mine) <= 3 and all(a >> 4 & 127 in own_sets for a in missing),
       f"held {len(got & want)}, missing {len(missing)}, routine {len(mine)}, other {sorted(hex(x) for x in other)[:8]}")


def t_tables(e):
    """both tables as built (no run): icl_cv1 = 0xA40CE100, table 1, 0, 0xA408E800; icl_info = the OS, table 0's lines,
    table 1's lines (appended); both tables 256 stock lines, 2 a set, and not the same."""
    t0, t1 = table(e), table1(e)
    ck("tables: the tree has both tables of 256 lines, 128 sets of 2 each, not the same set",
       len(t0) == len(t1) == 256 and set(t0) != set(t1) and all(
           sorted(collections.Counter(a >> 4 & 127 for a in t).values()) == [2] * 128 for t in (t0, t1)),
       (len(t0), len(t1)))
    cv1, info = sym(e, "icl_cv1"), sym(e, "icl_info")
    ck("tables: the build has icl_cv1 (table 1's block)", cv1 is not None and info is not None, (cv1, info))
    if cv1 is None or info is None:
        return
    words = e.peek(e.snap, cv1, 4 * (len(t1) + 3))
    w = [int.from_bytes(words[i:i + 4], "big") for i in range(0, len(words), 4)]
    ck("tables: icl_cv1 holds 0xA40CE100, table 1, 0, 0xA408E800", w == [CACR_OFF] + t1 + [0, CACR_ON],
       f"{len(w)} words, first {w[:2]}, last {w[-2:]}")
    i = e.peek(e.snap, info, 12)
    ck(f"tables: icl_info = the OS, table 0's lines, table 1's lines ({ostarget.tree_os()}, 256, 256)",
       [int.from_bytes(i[k:k + 4], "big") for k in (0, 4, 8)] == [int(ostarget.tree_os().rsplit(".", 1)[1]), 256, 256],
       i.hex())


def t_table1(e):
    """lock on with table 1: answered state 2 (cmd 0x101, caps bit 3), its 256 lines locked and nothing else, the same
    routine (CACR 0xA40CE100 then 0xA408E800 at icl_w1 / icl_w2, 256 INTOUCHes at icl_it), no stale fetch."""
    ans, nk, lines, _ = lock_run(e, "icl-table1", [ON1, CMD_STATE])
    good = answered("table1", ans, nk, 2)
    if len(good) == 2:
        a, st = good
        ck("table1: the answer: state 2 (locked, table 1), cmd 0x101 (on, table 1), applies 1, res 0, table 1's 256 "
           "lines", (a["state"], a["cmd"], a["applies"], a["offs"], a["res"], a["tab_n"]) == (2, 0x101, 1, 0, 0, 256),
           {f: a[f] for f in ("state", "cmd", "applies", "offs", "res", "tab_n")})
        ck("table1: the state command after it: state 2, cmd 4", (st["state"], st["cmd"]) == (2, 4), st)
        ck("table1: caps 15 (the lock, the probe, the push check and the second table)",
           all(x["caps"] == 15 for x in good), [x["caps"] for x in good])
    locked_exactly("table1", lines, table1(e), routine_lines(e))
    hl = halflock(e.log)
    ck("table1: the half lock on, intouch 256, fills 256, spills at most 4, nothing lost",
       hl is not None and hl["on"] and hl["intouch"] == 256 and hl["fills"] == 256 and hl["spills"] <= 4 and
       hl["lost"] == 0, hl)
    writes, ops, sites = cachectl(e.log)
    w1, w2, it = sym(e, "icl_w1"), sym(e, "icl_w2"), sym(e, "icl_it")
    ck("table1: the same routine: 0xA40CE100 at icl_w1, 0xA408E800 at icl_w2, INTOUCH only at icl_it",
       writes == [(CACR_OFF, w1), (CACR_ON, w2)] and all(p == it for (k, p) in sites if k == "intouch") and
       ops["intouch"] == 256, " ".join(f"{v:08x}@{p:08x}" for v, p in writes) + f"; {ops}")
    st = stale(e.log)
    ck("table1: no stale fetch", st == (0, 0), st)


def t_switch(e):
    """table 0 -> table 1 while locked, and back, and off: each apply starts with the off write (IHLCK clear, every way
    invalidated), so the locked ways hold only the new table; an off after table 1 leaves it off."""
    own = routine_lines(e)
    t0, t1 = table(e), table1(e)
    for name, cmds, want, state in (("0to1", [CMD_ON, ON1, CMD_STATE], t1, 2), ("1to0", [ON1, ON0, CMD_STATE], t0, 1),
                                    ("1to0old", [ON1, CMD_ON, CMD_STATE], t0, 1), ("1off", [ON1, CMD_OFF, CMD_STATE], None, 0)):
        ans, nk, lines, _ = lock_run(e, f"icl-switch-{name}", cmds)
        good = answered(f"switch {name}", ans, nk, len(cmds))
        n_on = sum(1 for c in cmds if c != CMD_OFF and c != CMD_STATE)
        if len(good) == len(cmds):
            ck(f"switch {name}: the states answered follow (last {state}), applies {n_on}, offs {cmds.count(CMD_OFF)}",
               good[-1]["state"] == state and good[-1]["applies"] == n_on and good[-1]["offs"] == cmds.count(CMD_OFF),
               [(a["cmd"], a["state"], a["applies"], a["offs"]) for a in good])
        writes, ops, _ = cachectl(e.log)
        exp = [x for c in cmds if c != CMD_STATE for x in ((CACR_OFF,) if c == CMD_OFF else (CACR_OFF, CACR_ON))]
        ck(f"switch {name}: CACR {' '.join(f'{x:08x}' for x in exp)}: every apply clears IHLCK and invalidates first",
           [v for v, _p in writes] == exp, " ".join(f"{v:08x}" for v, _p in writes))
        ck(f"switch {name}: {256 * n_on} INTOUCHes", ops["intouch"] == 256 * n_on, ops)
        hl = halflock(e.log)
        if want is None:
            ck(f"switch {name}: the half lock off", hl is not None and not hl["on"], hl)
        else:   # (the model counts a locked line the next apply's invalidate drops as lost: that is the clean off)
            ck(f"switch {name}: the half lock on; the first table's 256 lines all dropped by the second apply's first "
               "write (lost 256), none otherwise", hl is not None and hl["on"] and hl["lost"] == 256, hl)
            locked_exactly(f"switch {name}", lines, want, own)
        st = stale(e.log)
        ck(f"switch {name}: no stale fetch", st == (0, 0), st)


def t_tabrefuse(e):
    """a table byte the build does not have (2, 0x7f), on a command other than lock on (off, probe, push check, state),
    or two of them: refused (2D 01 10 64 1), nothing runs; refused while locked with table 1 the state stays (2, the
    same lines)."""
    bad = [msg(CMD_ON, 2), msg(CMD_ON, 0x7f), msg(CMD_OFF, 1), msg(CMD_PROBE, 1), msg(CMD_SPA, 1), msg(CMD_STATE, 1),
           msg(CMD_OFF, 0), msg(CMD_STATE, 0), bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x64, 1, 1, 1, 0xf7])]
    ev = [(T_ON + i * GAP, "usb", m) for i, m in enumerate(bad)]
    e.run("icl-tabrefuse", T_ON + len(bad) * GAP + 2 * GAP, ev, env=CACHE8)
    nk = nacks(e)
    ck(f"tabrefuse: each of the {len(bad)} refused (2D 01 10 64 1), no answer", nk == [bytes([0x64, 1])] * len(bad) and
       not [a for a in answers(e) if a], [x.hex() for x in nk])
    writes, ops, _ = cachectl(e.log)
    ck("tabrefuse: no CACR write, no INTOUCH", not writes and ops["intouch"] == 0, (writes, ops))
    ans, nk, lines, _ = lock_run(e, "icl-tabrefuse-locked", [ON1, msg(CMD_ON, 2), msg(CMD_OFF, 1), CMD_STATE])
    good = [a for a in ans if a]
    ck("tabrefuse locked: the two bad ones refused, the apply and the state answered",
       nk == [bytes([0x64, 1])] * 2 and len(good) == 2, ([x.hex() for x in nk], len(good)))
    if len(good) == 2:
        ck("tabrefuse locked: the state unchanged (2, applies 1, offs 0)",
           (good[1]["state"], good[1]["applies"], good[1]["offs"]) == (2, 1, 0), good[1])
    writes, ops, _ = cachectl(e.log)
    ck("tabrefuse locked: only the apply's two CACR writes", [v for v, _p in writes] == [CACR_OFF, CACR_ON], writes)
    locked_exactly("tabrefuse locked", lines, table1(e), routine_lines(e))
    # an off right after a refused switch: the off as ever (the refusal left nothing behind it)
    ans, nk, lines, _ = lock_run(e, "icl-tabrefuse-off", [ON1, msg(CMD_ON, 2), CMD_OFF, CMD_STATE])
    good = [a for a in ans if a]
    ck("tabrefuse off: the bad switch refused, the apply, the off and the state answered",
       nk == [bytes([0x64, 1])] and len(good) == 3, ([x.hex() for x in nk], len(good)))
    if len(good) == 3:
        ck("tabrefuse off: state 0, applies 1, offs 1, cmd 4 at the end",
           (good[2]["state"], good[2]["applies"], good[2]["offs"], good[2]["cmd"]) == (0, 1, 1, CMD_STATE), good[2])
    writes, ops, _ = cachectl(e.log)
    ck("tabrefuse off: CACR the apply's two writes, then the off's one", [v for v, _p in writes] ==
       [CACR_OFF, CACR_ON, CACR_OFF], " ".join(f"{v:08x}" for v, _p in writes))
    hl = halflock(e.log)
    # (after the off ways 0-1 are ordinary ways again and fill with what runs: the dump is not empty)
    ck("tabrefuse off: the half lock off, table 1's 256 locked lines all dropped by the off (lost 256), IHLCK set once "
       "and cleared once", hl is not None and not hl["on"] and hl["lost"] == 256 and hl["changes"] == 2, hl)


def t_state2(e):
    """locked with table 1: the push check (not run, 0x20000) and the probe (both runs timed) leave state 2, CACR only
    the routine's two writes and table 1's lines exactly."""
    ans, nk, lines, _ = lock_run(e, "icl-state2", [ON1, CMD_SPA, CMD_PROBE, CMD_STATE])
    good = answered("state2", ans, nk, 4)
    if len(good) == 4:
        a, s, p, st = good
        ck("state2: the push check not run with the lock on (res and spa 0x20000), state 2",
           (s["cmd"], s["res"], s["spa"], s["state"]) == (CMD_SPA, 0x20000, 0x20000, 2),
           {f: hex(s[f]) for f in ("cmd", "res", "spa", "state")})
        ck("state2: the probe ran (res 1, both runs timed), state 2", (p["cmd"], p["res"], p["p_res"], p["state"]) ==
           (CMD_PROBE, 1, 1, 2) and p["p_ddr"] > 0 and p["p_sram"] > 0,
           {f: p[f] for f in ("cmd", "res", "p_res", "p_ddr", "p_sram", "state")})
        ck("state2: the state at the end 2, applies 1, offs 0, table 1's 256 lines, the probe's result kept",
           (st["state"], st["applies"], st["offs"], st["tab_n"], st["p_res"], st["spa"]) == (2, 1, 0, 256, 1, 0x20000),
           st)
    writes, ops, _ = cachectl(e.log)
    w1, w2 = sym(e, "icl_w1"), sym(e, "icl_w2")
    ck("state2: CACR only the routine's two writes (the push check's MOVEC not run), 256 INTOUCHes",
       writes == [(CACR_OFF, w1), (CACR_ON, w2)] and ops["intouch"] == 256,
       " ".join(f"{v:08x}@{p:08x}" for v, p in writes) + f"; {ops}")
    locked_exactly("state2", lines, table1(e), routine_lines(e))
    st = stale(e.log)
    ck("state2: no stale fetch", st == (0, 0), st)


def t_oldhost(e):
    """an old host (5A 01 64 <cmd>, no table byte; its strict parser: version 1, 14 words, 80 bytes): table 0, as
    before: the answer is the same length and layout, state 1, cmd 1, table 0's lines locked exactly."""
    ans, nk, lines, _ = lock_run(e, "icl-oldhost", [CMD_STATE, CMD_ON, CMD_STATE])
    raw = [m for m in e.sent if len(m) > 7 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x64]
    ck("oldhost: every answer is 80 bytes, version 1, 14 words (what the released host's decoder takes)",
       len(raw) == 3 and all(len(m) == 80 and m[7] == 1 and m[8] == 14 for m in raw), [len(m) for m in raw])
    good = answered("oldhost", ans, nk, 3)
    if len(good) == 3:
        ck("oldhost: states 0, 1, 1 and cmds 4, 1, 4 (as before: no table in the state or cmd words)",
           [(a["state"], a["cmd"]) for a in good] == [(0, 4), (1, 1), (1, 4)], [(a["state"], a["cmd"]) for a in good])
        ck("oldhost: caps keeps bits 0..2 (the lock, the probe, the push check); table 0's 256 lines",
           all(a["caps"] & 7 == 7 and a["tab_n"] == 256 for a in good), [(a["caps"], a["tab_n"]) for a in good])
    locked_exactly("oldhost", lines, table(e), routine_lines(e))


def t_oldref(e):
    """(named) the old form's answers (state, lock on, state) word by word against a reference build's (ICL_REF=TAG2,
    the line before the second table, its base on the same emulator): all the same but caps, 7 -> 15, and t_apply (a
    timer reading of the masked apply, which now picks the table inside it: within 1 %)."""
    ref = os.environ.get("ICL_REF")
    ck("oldref: a reference build given (ICL_REF=TAG2)", bool(ref), ref)
    if not ref:
        return
    r = Emu(ref)
    got = {}
    for x in (e, r):
        ans, nk, _lines, _ = lock_run(x, "icl-oldref", [CMD_STATE, CMD_ON, CMD_STATE])
        got[x.tag] = answered(f"oldref {x.tag}", ans, nk, 3)
    a, b = got[e.tag], got[r.tag]
    if len(a) != 3 or len(b) != 3:
        return
    diff = [(i, f, b[i][f], a[i][f]) for i in range(3) for f in FIELDS if a[i][f] != b[i][f]]
    ck(f"oldref: every word of the 3 answers as {ref}'s but caps and t_apply", all(f in ("caps", "t_apply") for _i, f, _b,
                                                                                  _a in diff),
       [d for d in diff if d[1] not in ("caps", "t_apply")])
    ck(f"oldref: t_apply within 1 % of {ref}'s", all(abs(a[i]["t_apply"] - b[i]["t_apply"]) * 100 <= b[i]["t_apply"]
                                                     for i in range(3)),
       [(b[i]["t_apply"], a[i]["t_apply"]) for i in range(3)])
    ck(f"oldref: caps {ref} 7, this build 15 (bit 3: the second table)",
       [x["caps"] for x in b] == [7] * 3 and [x["caps"] for x in a] == [15] * 3,
       ([x["caps"] for x in b], [x["caps"] for x in a]))


def t_meter1(e):
    """the load meter labels a window locked with table 1: flag 1024 with 128 while table 1 is locked, 128 alone with
    table 0; 256 in the window of each apply / off."""
    ev = L.lease(T_ON + 1300) + [(T_ON + 400, "usb", msg(*ON1)), (T_ON + 700, "usb", msg(CMD_ON)),
                                 (T_ON + 1000, "usb", msg(CMD_OFF))]
    e.run("icl-meter1", T_ON + 1300, ev)
    ds = [d for d in L.reports(e) if d]
    t = [(d["seq"], d["flags"] & 0x580) for d in ds]
    chg = [i for i, (_s, f) in enumerate(t) if f & 256]
    ck("meter1: three windows say the lock changed (256)", len(chg) == 3, t)
    if len(chg) == 3:
        ck("meter1: flag 1024 from table 1's apply up to the window before table 0's, and only there",
           [i for i, (_s, f) in enumerate(t) if f & 1024] == list(range(chg[0], chg[1])), t)
        ck("meter1: flag 128 from the first apply up to the window before the off's",
           [i for i, (_s, f) in enumerate(t) if f & 128] == list(range(chg[0], chg[2])), t)


def t_held1(e):
    """table 1 held through the stale tour's events (project save + load, the song menu playing) and the UI tour of
    cachectl: no stale fetch, CACR only the routine's, the lock on and table 1's lines exactly at the end."""
    import sfx_emu as S
    own, t1 = routine_lines(e), table1(e)
    dump = os.path.join(e.tmp, "icl-held1.lock")
    env = dict(CACHE8, DTEMU_CACHE_LOCKDUMP=dump)
    t = T_ON + GAP
    ev, t1_ = S.proj_keys(t, True)
    ev2, t2 = S.proj_keys(t1_, False)
    song = [(t, "press", "FUNC:400M"), (t + 100, "press", "PERF"), (t + 400, "press", "PLAY"), (t + 1000, "press", "STOP"),
            (t + 1100, "press", "NO"), (t + 1200, "press", "NO"), (t + 1300, "press", "SRC"), (t + 1350, "press", "BD"),
            (t + 1400, "press", "PLAY"), (t + 1600, "press", "STOP"), (t + 1650, "press", "AMP")]
    for name, events, length in (("proj", ev + ev2, t2 + 200), ("song+ui", song, t + 1800)):
        if os.path.exists(dump):
            os.remove(dump)
        e.run(f"icl-held1-{name}", length, [(T_ON, "usb", msg(*ON1))] + events +
              [(length - 20, "usb", msg(CMD_STATE))], env=env)
        tour_checks(e, f"held1 {name}", e.log)
        good = [a for a in answers(e) if a]
        ck(f"held1 {name}: the state at the end: 2 (table 1), applies 1", bool(good) and
           (good[-1]["state"], good[-1]["applies"]) == (2, 1), [(a["state"], a["applies"]) for a in good])
        lines = [int(x, 16) for x in open(dump).read().split()] if os.path.exists(dump) else []
        locked_exactly(f"held1 {name}", lines, t1, own)


def t_tabcost(e):
    """(named; the timing emulator) the audio interrupt's mean us a block on busy project A playing with the lock off,
    table 0 and table 1 applied by the guest, under DTEMU_IC_RR set / global / alt, and at the unit-calibrated refill
    prices (ICL_TABCOST_PARAMS, default imiss=27,imiss_seq=20 and imiss=27,imiss_seq=15); a sanity figure, no gate but
    the lock on in the tags with each table."""
    import json
    shim = icl_shim(e)
    if not shim:
        return
    st = os.environ.get("ICL_TABCOST_STATE", "busyA-play")
    snap, start = cost_states(e)[st]
    d = os.path.join(cost_dir(e), "tabcost")
    os.makedirs(d, exist_ok=True)
    params = [""] + [p for p in os.environ.get("ICL_TABCOST_PARAMS", "imiss=27,imiss_seq=20;imiss=27,imiss_seq=15")
                     .split(";") if p]
    only = [x for x in os.environ.get("ICL_TABCOST_ONLY", "").split(",") if x]
    rows = []
    for prm in params:
        for rr in (COST_RR if not prm else ("set",)):
            key = f"{st}.{rr}.{prm or 'default'}"
            if only and key not in only:
                continue
            f = os.path.join(d, key + ".json")
            if os.path.exists(f):
                r = json.load(open(f))
            else:
                env = {"DTEMU_TIMING_PARAMS": prm} if prm else None
                r = {lk: tdiff(e, shim, f"icl-tabcost-{key}-{lk}", snap, start, c, rr, COST_LEAD, COST_W, env)
                     for lk, c in (("off", None), ("t0", (CMD_ON,)), ("t1", ON1))}
                json.dump(r, open(f, "w"))
            rows.append((rr, prm or "default (42/42)", r))
            for lk in ("t0", "t1"):
                ck(f"tabcost {key} {lk}: the lock on in the tags (252+ lines), nothing lost",
                   r[lk].get("lock") == "true" and (r[lk].get("nlock") or 0) >= 252 and r[lk].get("lost") == 0,
                   (r[lk].get("lock"), r[lk].get("nlock"), r[lk].get("lost")))
    lines = [f"| {st} | counter | refill price | off us (max) | table 0 us (change) | table 1 us (change) | table 1 - "
             "table 0 |", "|" + "---|" * 7]
    for rr, prm, r in rows:
        o, a, b = r["off"], r["t0"], r["t1"]
        if any(x.get("bad") for x in (o, a, b)):
            ck(f"tabcost {rr} {prm}: every run measured", False, r)
            continue
        lines.append(f"| | {rr} | {prm} | {o['us']:.1f} ({o['max_us']:.0f}) | {a['us']:.1f} ({a['us'] - o['us']:+.1f}) | "
                     f"{b['us']:.1f} ({b['us'] - o['us']:+.1f}) | {b['us'] - a['us']:+.1f} |")
    md = "\n".join(lines)
    open(os.path.join(d, f"{st}.md"), "w").write(md + "\n")
    print(md)


TESTS = {"routine": t_routine, "answer": t_answer, "refuse": t_refuse, "meter": t_meter, "notable": t_notable, "empty": t_empty, "spills": t_spills, "window": t_window, "values": t_values, "cachectl": t_cachectl, "probe": t_probe,
         "stale": t_stale, "null": t_null, "gap": t_gap, "spa": t_spa, "slotread": t_slotread, "tables": t_tables,
         "table1": t_table1, "switch": t_switch, "tabrefuse": t_tabrefuse, "oldhost": t_oldhost, "meter1": t_meter1,
         "held1": t_held1, "state2": t_state2}
NAMED = {"staleup": t_staleup, "staledown": t_staledown, "f8": t_f8, "cost": t_cost, "tabcost": t_tabcost,
         "oldref": t_oldref}   # long: an OS upgrade under the cache model; the timing emulator


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS and t not in NAMED for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS) + "\nnamed only: " + " ".join(NAMED))
    e = Emu(sys.argv[1])
    for t in names:
        f = TESTS.get(t) or NAMED[t]
        print(f"-- {t}: {f.__doc__.splitlines()[0]}")
        f(e)
    print(f"\n{'ALL PASS' if not U.fails else 'FAILED: ' + ', '.join(U.fails)}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
