#!/usr/bin/env python3
"""Emulator test of 0025-sendfx-report in rytm-emu: the host stand-in reads the Rytm's USB MIDI out and decodes
SENDFX (0x20, rytm-teensy sim/protocol.py decode_sendfx).

    .venv/bin/python tools/emu/sfx_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a build with 0025 (e.g. us1's mods + 0025-sendfx-report) whose base tools/emu/us_base.sh TAG made. The test
writes, into the base's stored working state (OS 1.73 addresses, rytm-teensy
docs/superpowers/specs/2026-10-16-sidecar-send-fx-storage.md): kit word 0 of BD = 0x1100, FX words 0/29 = 0x2a54 /
0x3b66, and in bank pattern A01 trigs on BD steps 1, 5, 9, 13 and FX steps 1, 9 with p-locks: BD type 41 (sound
index 0) 0x33 + fine 0x21 on step 1, 0x44 + fine 0x05 on step 5, 0x10 on step 9; FX type 37 (FX word 0) 0x55 on
step 1, type 20 (FX word 29) 0x66 on step 9. Power off, cold boot, PLAY, every run under DTEMU_STRICT=1. The host
must see per step: BD 3342 440a 1000 1100, FX word 0 5500 on step 1 (else 2a54), word 29 6600 on step 9 (else
3b66), each in the 5M-instruction window of its step (DTBOOT_PEEK's usb_midi_out count). Firmware-derived files
stay in rytm-emu's git-ignored sections/ and in build/.
"""
import os
import re
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U          # noqa: E402  (Emu, check, card_copy, the protocol module as U.P)
P = U.P

ST_PAT = 0x405c8f38          # stored working pattern; bank pattern i at + 13101 (i + 1)
ST_KIT = 0x407658e5          # stored project kit copy (0xA32, the active kit's)
B0 = ST_PAT + 13101          # bank pattern A01
FREE_SLOT = 14               # led.img's A01 uses lock slots 0..13 [measured]


def hook_addr(e):
    """Where to count sfx_hook's calls: its cave entry (0x402cc920), or with 0025 in elekloader's area (dtboot counts
    only inside the OS image) the detour site 0x401213a0, which runs once a call."""
    import json
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    for d in m.get("detours", []):
        if d.get("entry") == "sfx_hook":
            return d["addr"] if d.get("elek") else d["target"]
    return 0x402cc920


# core-ar2 0.22 mod p-locks: FX words 38..41 are 8 lockable kit fields of 7 bits, one a knob: word 38 + k's hi half
# sc_fx<38+k>h (bits 14..8), its lo half sc_fx<38+k>l (bits 7..1). A lock on one is a core row: the field's lock code,
# track 12, in the pattern's pool (0025's types 42..49 and stock's 38..41 rows on track 12 are gone).
FX_FIELDS = [f"sc_fx{38 + k}{h}" for k in range(4) for h in "hl"]


def fx_codes(e):
    """The build's lock codes of the 8 Send FX fields, from its lockfile (manifest.json's elek store): {sym: code}. A build
    without them (core-ar2 0.20's 15-bit fields: tb13) gives {}."""
    import json
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    lk = (m.get("elek") or {}).get("store") or {}
    return {c["sym"]: c["code"] for c in lk.get("codes", []) if c.get("mod") == "rytm-sidecar" and c.get("sym") in FX_FIELDS}


def lockslot(typ, track, steps):
    v = bytearray([0xff] * 64)
    for st, val in steps.items():
        v[st] = val
    return bytes([typ, track]) + bytes(v)


def trig_bits(e, snap, track, steps, flags=0x381):
    """A01's trig bits for `track` with `flags` (bit 0 trig) on `steps`: 64 x 14 bits, big-endian, at +4 + 641 t."""
    a = B0 + 4 + 641 * track
    n = int.from_bytes(e.peek(snap, a, 112), "big")
    for i in steps:
        sh = 14 * (63 - i)
        n = (n & ~(0x3fff << sh)) | (flags << sh)
    return {a: n.to_bytes(112, "big")}


def pokes(e, snap, edits):
    mem = {}
    for a, d in edits.items():
        for i, b in enumerate(d):
            mem[a + i] = b
    out = []
    words = sorted({a & ~3 for a in mem})
    runs = []   # consecutive words, one dtpeek a run (a 4.7 KB pool was 1188 dtpeek processes, about 4 minutes)
    for w in words:
        if runs and runs[-1][1] == w:
            runs[-1][1] = w + 4
        else:
            runs.append([w, w + 4])
    for lo, hi in runs:
        cur = bytearray(e.peek(snap, lo, hi - lo))
        for i in range(hi - lo):
            if lo + i in mem:
                cur[i] = mem[lo + i]
        for w in range(lo, hi, 4):
            out += ["--poke", f"{w:x}={cur[w - lo:w - lo + 4].hex()}"]
    # a test's own write into the trig array or a live kit has no writer to mark it: mark every track here, so the
    # sweep does not count it in sfx_missed (which the suites want 0)
    hg = gsym(e, "hook_gate") if gsym(e, "sfx_st") else None
    if hg and any(TRIG <= a < TRIG + 84 * 13 or LIVE_KIT0 <= a < LIVE_KIT0 + 2531 * 128 for a in mem):
        out += ["--poke", f"{hg + 8:x}=00001fff"]
    return out


DIALOGS = [(2600, "press", "YES"), (3000, "press", "NO"), (3400, "press", "NO"), (3800, "press", "NO")]
LIVE_KIT0 = 0x412558e3       # live kit k at + 2531 k
LIVE_LOCKS = 0x407c89e3 + 11921   # the working pattern's live locks: + 5674 t + 88 step + 2 index
STOCK = U.STOCK


def poke_boot(e, name, ed, snap=None, start=None, card=None, fw=None):
    """edits poked into the state at snap (default the base), power off, cold boot on that card (dialogs answered):
    -> (snapshot, card). Firmware fw (default the build) for the boot."""
    snap = snap or e.snap
    start = e.clock if start is None else start
    c = card or U.card_copy(e, name)
    e.run(f"{name}-poke", 300, snap=snap, start=start, card=c,
          extra=pokes(e, snap, ed) + ["--power-off", f"{start + 100}M"])
    s = e.run(f"{name}-boot", 4400, DIALOGS, cold=True, card=c, save=True, fw=fw)
    return s, c


def sendfx_rx(e, run):
    """The 0x20 messages of run `run` (its USB dump) in order: (clock M of the 5M window, track, words)."""
    marks, clock = [], None
    for line in e.log.splitlines():
        m = re.match(r"^\s*(\d+)M pc=", line)
        if m:
            clock = int(m.group(1))
        m = re.search(r"usb_midi_out=(\d+)", line)
        if m and clock is not None:
            marks.append((clock, int(m.group(1))))
    dump = open(os.path.join(e.tmp, f"{run}.usb"), "rb").read()
    got, pos = [], 0
    for msg in U.sysex(dump):
        pos = dump.index(msg, pos) + len(msg)
        r = P.parse(msg)
        if not r or r[0] != P.SENDFX:
            continue
        d = P.decode_sendfx(r[1])
        when = next((ck for ck, n in marks if n >= pos), None)
        got.append((when, d["track"], d["words"] if d else None))
    return got


def changes(rows, after):
    """(clock, value) rows -> the changes from clock `after` on."""
    out = []
    for w, v in rows:
        if w is not None and w >= after and (not out or out[-1][1] != v):
            out.append((w, v))
    return out


def t_report(e, name="sfx", extra=(), want_locks=True):
    """(M1) The reporter: BD's SFX1 / SFX2 and the FX words per step, as the host stand-in receives them. BD's values
    are an old project's (sidecar-mods#29): sound index 0 = 1100 in a sound of no layout ID and a half-word lock (type
    41 + its fine row), which the load takes into sc_sfx1 / sc_sfx2 and their rows 50 / 51."""
    ed = {ST_KIT + 0x2e + 0x6e: bytes.fromhex("1100"), ST_KIT + 0x2e + 0x73: bytes(5), ST_KIT + 0x814: bytes.fromhex("2a54"),
          ST_KIT + 0x7f2: bytes.fromhex("3b66"),
          B0 + 0x2091 + 66 * FREE_SLOT: lockslot(41, 0, {0: 0x33, 4: 0x44, 8: 0x10}) + bytes([0x80, 0x80]) +
          lockslot(0, 0, {0: 0x21, 4: 0x05})[2:] + lockslot(37, 12, {0: 0x55}) + lockslot(20, 12, {8: 0x66})}
    ed.update(trig_bits(e, e.snap, 0, [0, 4, 8, 12]))
    ed.update(trig_bits(e, e.snap, 12, [0, 8]))
    # the cold boot's dialogs answered as us_base.sh does (else MISSING CAL stays up and PLAY does nothing)
    s, c = poke_boot(e, "sfx", ed)
    U.check("sfx: the cold boot is on OVERBRIDGE (USB CONFIG 0x405c8e4c = 01)", e.peek(s, 0x405c8e4c, 1) == b"\x01")
    play = 4400 + 100
    # FX words 38..41 have no storage: written live into kit 0 (+1942, the storage spec's measured slots)
    live38 = pokes(e, s, {0x412558e3 + 1942: bytes.fromhex("1100220033004400")})
    g0 = gate_state(e, s)
    end = e.run(f"{name}-play", 900, [(100, "press", "PLAY")], snap=s, start=4400, card=c, save=True,
                extra=live38 + ["--every", "5M", "--count", "%x" % hook_addr(e)] + list(extra), env={"DTBOOT_PEEK": "8000e5b0"})
    got = sendfx_rx(e, f"{name}-play")
    dump = open(os.path.join(e.tmp, f"{name}-play.usb"), "rb").read()
    g1 = gate_state(e, end)
    if not want_locks:   # a control run of a dirty test: what came, for its own checks
        return [ws[0] for w, t, ws in got if t == 0 and w is not None and w >= 4500], \
               [tuple(ws) for w, t, ws in got if t == 12 and w is not None and w >= 4500], g0, g1
    U.check("sfx: SENDFX messages decode (sim/protocol.py)", bool(got) and all(g[2] is not None for g in got),
            f"{len(got)} messages of {len(U.sysex(dump))}")
    bd = [(w, ws[0]) for w, t, ws in got if t == 0]
    fx = [(w, ws[0], ws[1], ws[2:]) for w, t, ws in got if t == 12]
    for w, v in bd[:12]:
        print(f"    BD  {w}M {v:04x}")
    for w, a, b, rest in fx[:8]:
        print(f"    FX  {w}M w0 {a:04x} w29 {b:04x} w38..41 {' '.join('%04x' % x for x in rest)}")
    # the BD sequence after PLAY (changes; the round robin repeats the last value, filtered)
    seq = []
    for w, v in bd:
        if w is not None and w >= play and (not seq or seq[-1][1] != v):
            seq.append((w, v))
    vals = [v for _, v in seq]
    want = [0x3342, 0x440a, 0x1000, 0x1100] * 2
    U.check("sfx: BD's SFX1 / SFX2 per step - 3342 440a 1000 1100, twice (the converted locks, then the kit's)",
            vals[:8] == want, " ".join("%04x" % v for v in vals[:10]))
    steps = [w for w, _ in seq[:8]]
    gaps = [b - a for a, b in zip(steps, steps[1:])]
    U.check("sfx: one change per step - 4 steps apart (about 95M at 127 BPM)", all(85 <= g <= 105 for g in gaps), str(gaps))
    # the same step's trig array word (DTBOOT_PEEK 0x8000e5b0) - the window the change appeared in
    fxseq = []
    for w, a, b, rest in fx:
        if w is not None and w >= play and (not fxseq or fxseq[-1][1:] != (a, b)):
            fxseq.append((w, a, b))
    U.check("sfx: FX word 0 5500 on step 1, word 29 6600 on step 9, the kit's 2a54 / 3b66 otherwise",
            [(a, b) for _, a, b in fxseq[:4]] == [(0x5500, 0x3b66), (0x2a54, 0x6600)] * 2,
            " ".join("%04x/%04x" % (a, b) for _, a, b in fxseq[:6]))
    U.check("sfx: FX words 38..41 (live only) reported as written: 1100 2200 3300 4400",
            bool(fx) and fx[-1][3] == [0x1100, 0x2200, 0x3300, 0x4400], " ".join("%04x" % x for x in fx[-1][3]) if fx else "")
    U.check("sfx: the FX step 1 report in the BD step 1 report's window (same trig)",
            bool(fxseq) and bool(seq) and abs(fxseq[0][0] - seq[0][0]) <= 5, f"{fxseq[:1]} {seq[:1]}")
    rr = [w for w, t, ws in got if t == 5 and w is not None and w >= play]
    U.check("sfx: no resend of a quiet track while playing (track 6: nothing after PLAY; the round robin is gone)",
            not rr, str(len(rr)))
    hook = e.counts.get(hook_addr(e), 0)
    U.check("sfx: the hook ran about once an audio block (1500/s: ~6750 in 900M at 200M/s)", 5000 <= hook <= 8000,
            str(hook))
    if g1:
        runs = g1["runs"] - g0["runs"]
        print(f"    the dirty gate: sfx_block ran {runs} times of {hook}, sweeps {g1['sweeps'] - g0['sweeps']}, sfx_missed {g1['missed']}")
        ck("sfx: the compare ran for a fraction of the blocks (under 1500 of ~6750) and the sweep found nothing unmarked "
                "(sfx_missed 0)", runs < 1500 and g1["missed"] == 0, (runs, g1["missed"]))
    return [v for _, v in seq], fxseq, g0, g1


def steps_env(e, name):
    """SFX_STEPS=1: a PNG after each key (build/emu/<tag>/steps-<name>/), to look at a key walk."""
    if not os.environ.get("SFX_STEPS"):
        return {}
    d = os.path.join(e.out, f"steps-{name}")
    os.makedirs(d, exist_ok=True)
    return {"DTBOOT_STEPS": "1", "DTBOOT_PNG_DIR": d}


def proj_keys(at, save):
    """SAVE PROJECT AS the next free project (003 on led.img's card: the list's cursor on the current one, two DOWNs)
    or LOAD PROJECT of the current one, from anywhere: NOs out, GLOBAL, its menu's top (it keeps its cursor), PROJECT,
    the item. Measured on stock 1.73 (M0, 2026-10-16)."""
    seq = ["NO"] * 4 + ["GLOBAL"] + ["UP"] * 6 + ["YES"] + ["UP"] * 3
    seq += ["DOWN", "YES", "DOWN", "DOWN", "YES", "YES"] if save else ["YES", "YES"]
    return [(at + 150 * i, "press", k) for i, k in enumerate(seq)], at + 150 * len(seq) + (4000 if save else 5000)


def slots_of(e, snap, pat=B0, fw=None):
    """A stored pattern's used lock slots: [(type, track)] (0x80 0x80 continuations included)."""
    L = e.peek(snap, pat + 0x2091, 72 * 66, fw=fw)
    return [(L[66 * i], L[66 * i + 1]) for i in range(72) if L[66 * i] != 0xff]


def fx_locks(e, snap, idx, fw=None):
    """The working pattern's live FX-track lock words at FX index idx, 64 steps."""
    b = e.peek(snap, LIVE_LOCKS + 5674 * 12, 5674, fw=fw)
    return [int.from_bytes(b[88 * st + 2 * idx: 88 * st + 2 * idx + 2], "big") for st in range(64)]


def t_migrate(e):
    """(M1b-a) A U-sound tagged the old way (sound index 0 = the fp, slot 47 = 0) is migrated by sound_load (since core 0.20
    us_adopt): the tag to slot 47 / the field sc_tag, index 0 cleared; it keeps playing on its plugin (the 0x04's tag the fp, no '!')."""
    s, t = U.chosen(e, "migrate-chosen")
    rec = 0x40765913   # BD's project-copy record (stored format)
    # (core 0.20: and no layout ID or generation, +0x73..+0x77, as 0.5.x saved it: core hands such a sound to us_adopt)
    s2, c = poke_boot(e, "migrate", {rec + 0x6e: U.FP_A.to_bytes(2, "big"), rec + 0x7a: b"\0\0", rec + 0x73: bytes(5)},
                      snap=s, start=e.clock + t)
    U.check("migrate: after the cold boot BD is on U1, its live tag the fp, its live index 0 cleared",
            e.peek(s2, 0x8000ea00, 1)[0] == 35 and U.word0(e, s2)[0] == U.FP_A and U.index0(e, s2)[0] == 0,
            f"tag {U.word0(e, s2)}, index 0 {U.index0(e, s2)}, fp {U.FP_A:#x}")
    print(f"    project copy after the boot: slot 47 {U.word0(e, s2)[1]:#06x}, slot 41 {U.index0(e, s2)[1]:#06x}")
    ev = [(100, "usb", b"".join(U.u1_fp(U.FP_A))), (250, "usb", P.slots([5, 0, 0, 0, 0], 0)), (400, "press", "BD")]
    s3 = e.run("migrate-play", 700, ev, snap=s2, start=4400, card=c, save=True)
    tr = [x for x in U.trigs(e) if x.get("machine") == 0x50]
    U.check("migrate: BD's trig - 0x04 of U1 with the tag fp (the host plays it); no '!' (CHOOSE)",
            bool(tr) and tr[-1]["tag"] == U.FP_A and e.cstr(s3, U.sym("us_l1")) == "CHOOSE", f"{tr[-1:]} {e.cstr(s3, U.sym('us_l1'))}")


def t_migrate2(e):
    """The old-way migration must last: the migrate set-up (BD's record: slot 41 the fp, slot 47 0, no
    layout ID), cold boot (us_adopt migrates), then an edit that core writes through to the stored sound (a 45: BD's arp
    code 5; the record then carries this layout's ID), then power-off and a cold boot: the record loads with no adopt. BD's
    index 0 must still be 0, live and in the project copy's slot 41 (not the old fingerprint as SEND FX 1/2), the tag the
    fp, the arp code 5. (RELOAD KIT reads the kit's saved record, not the project copy: it does not show this.)"""
    s, t = U.chosen(e, "migrate2-chosen")
    rec = 0x40765913   # BD's project-copy record (stored format)
    s2, c = poke_boot(e, "migrate2", {rec + 0x6e: U.FP_A.to_bytes(2, "big"), rec + 0x7a: b"\0\0", rec + 0x73: bytes(5)},
                      snap=s, start=e.clock + t)
    arp = bytes.fromhex("f07d5254") + bytes([0x45, 1, 0, 5, 0, 0xF7])   # 45: track 0, code 5
    s3 = e.run("migrate2-45", 400, [(100, "usb", arp)], snap=s2, start=4400, card=c, save=True)
    e.run("migrate2-off", 300, snap=s3, start=4800, card=c, extra=["--power-off", "4900M"])
    s4 = e.run("migrate2-cold", 4400, DIALOGS, cold=True, card=c, save=True)
    got = (U.index0(e, s4), U.word0(e, s4)[0], U.arp_at(e, s4, U.snd_of(0)))
    U.check("migrate2: a 45 (written through), power-off, cold boot - BD's index 0 still 0 (live, project copy slot 41), "
            "the tag the fp, arp 5", got == ((0, 0), U.FP_A, 5), f"{got} fp {U.FP_A:#x}")


def t_sendlock(e):
    """(M1b-a) SEND p-locks on a user-slot track: BD on U1 (tagged), type 41 locks with the fine slot on steps 1 and 5:
    the SENDFX reports carry them per step and every 0x04 keeps the tag (the locks no longer touch it)."""
    s, t = U.chosen(e, "sendlock-chosen")
    ed = {B0 + 0x2091 + 66 * FREE_SLOT: lockslot(41, 0, {0: 0x40, 4: 0x20}) + bytes([0x80, 0x80]) +
          lockslot(0, 0, {0: 0x10, 4: 0x7f})[2:]}
    ed.update(trig_bits(e, s, 0, [0, 4, 8, 12]))
    s2, c = poke_boot(e, "sendlock", ed, snap=s, start=e.clock + t)
    base = U.index0(e, s2)[0]
    ev = [(50, "usb", b"".join(U.u1_fp(U.FP_A))), (150, "usb", P.slots([5, 0, 0, 0, 0], 0)), (300, "press", "PLAY")]
    e.run("sendlock-play", 1000, ev, snap=s2, start=4400, card=c, extra=["--every", "5M"],
          env={"DTBOOT_PEEK": "8000e5b0"})
    seq = [v for _, v in changes([(w, ws[0]) for w, tr_, ws in sendfx_rx(e, "sendlock-play") if tr_ == 0], 4700)]
    want = [0x4020, 0x20fe, base] * 2
    U.check(f"sendlock: BD's SEND reports per step - 4020 20fe {base:04x}, twice", seq[:6] == want,
            " ".join("%04x" % v for v in seq[:8]))
    tags = [x["tag"] for x in U.trigs(e) if x.get("machine") == 0x50]
    U.check("sendlock: every U1 0x04 carries the tag fp (the SEND locks leave it)", len(tags) >= 6 and
            all(g == U.FP_A for g in tags), f"{len(tags)} trigs, tags {sorted(set(tags))}")


def _fx38_rows():
    return [("sc_fx38h", {0: 0x21}), ("sc_fx38l", {0: 0x11}), ("sc_fx41h", {8: 0x7e})]


def _fx38_check(e, snap, what, fw=None, codes=None):
    """The kit's FX words 38..41, core's rows of sc_fx38h / sc_fx38l (step 1) and sc_fx41h (step 9) in A01's stored
    pool, and no stock lock on words 38..41 (live words 0xffff, no fine flag)."""
    codes = codes or {}
    k = [int.from_bytes(e.peek(snap, LIVE_KIT0 + 1942 + 2 * i, 2, fw=fw), "big") for i in range(4)]
    L = e.peek(snap, B0 + 0x2091, 72 * 66, fw=fw)
    rows = {(L[66 * i], L[66 * i + 1]): L[66 * i + 2: 66 * i + 66] for i in range(72) if L[66 * i] != 0xff}
    got = {f: rows.get((codes.get(f, -1), 12)) for f, _ in _fx38_rows()}
    ok_rows = all(got[f] is not None and all(got[f][st] == v for st, v in steps.items()) for f, steps in _fx38_rows())
    stock = [fx_locks(e, snap, i, fw) for i in range(38, 42)]
    fine = e.peek(snap, LIVE_LOCKS + 5674 * 12 + 5632 + 38, 4, fw=fw)
    U.check(f"fx38: {what} - kit FX 38..41 1100 2200 3300 4400; core rows sc_fx38h 21 / sc_fx38l 11 on step 1, sc_fx41h "
            f"7e on step 9; no stock lock on words 38..41", k == [0x1100, 0x2200, 0x3300, 0x4400] and ok_rows and
            all(w.count(0xffff) == 64 for w in stock) and fine == bytes(4),
            f"kit {' '.join('%04x' % x for x in k)}, rows {dict((f, r[:9].hex() if r else None) for f, r in got.items())}, "
            f"stock locked {[i + 38 for i, w in enumerate(stock) if w.count(0xffff) != 64]}, fine {fine.hex()}")


def t_fx38(e):
    """(M1b-b; core 0.22) FX words 38..41: kit storage 0x816..0x81D and core's lock rows of the Send FX fields (sc_fx38h /
    sc_fx38l step 1, sc_fx41h step 9: the build's lock codes) load, play (0025 reports core's lock), survive SAVE PROJECT
    (the full rebuild of every pattern), LOAD PROJECT and a stock incremental save; no stock rows of words 38..41 (nor
    types 9..12) on track 12."""
    codes = fx_codes(e)
    U.check("fx38: the build's lockfile gives the 8 Send FX fields lock codes (42..126)",
            sorted(codes) == sorted(FX_FIELDS) and all(42 <= v <= 126 for v in codes.values()), str(codes))
    mine = {(codes.get(f, -1), 12) for f, _ in _fx38_rows()}
    ed = {ST_KIT + 0x816: bytes.fromhex("1100220033004400"),
          B0 + 0x2091 + 66 * FREE_SLOT: b"".join(lockslot(codes.get(f, 0xff), 12, st) for f, st in _fx38_rows())}
    ed.update(trig_bits(e, e.snap, 12, [0, 8]))
    s, c = poke_boot(e, "fx38", ed)
    _fx38_check(e, s, "after the cold boot (kit loader, lock loader)", codes=codes)
    e.run("fx38-play", 700, [(100, "press", "PLAY")], snap=s, start=4400, card=c, extra=["--every", "5M"],
          env={"DTBOOT_PEEK": "8000e5b0"})
    # the host's view from PLAY on: the last report before PLAY, then the changes. A build with 0025's dirty gate sends
    # a track only when its words change, and step 1's locks are there already before PLAY (core's boot seed: the
    # run's first report), so PLAY's step 1 sends nothing new
    rx = [(w, tuple(ws[2:])) for w, tr_, ws in sendfx_rx(e, "fx38-play") if tr_ == 12]
    before = [r for r in rx if r[0] is not None and r[0] < 4500]
    fx = changes(before[-1:] + [r for r in rx if r[0] is not None and r[0] >= 4500], 0)
    want = [(0x2122, 0x2200, 0x3300, 0x4400), (0x1100, 0x2200, 0x3300, 0x7e00)]
    U.check("fx38: SENDFX FX words 38..41 - step 1 2122 2200 3300 4400, step 9 1100 2200 3300 7e00",
            [v for _, v in fx][:4] == want * 2, str([tuple("%04x" % x for x in v) for _, v in fx[:4]]))
    ev, t = proj_keys(100, True)
    s2 = e.run("fx38-save", t, ev, snap=s, start=4400, card=c, save=True, count=[0x40009216])
    sl = slots_of(e, s2)
    U.check("fx38: SAVE PROJECT AS 003 - 129 full rebuilds; A01's stored slots hold core's three rows, no stock row of "
            "words 38..41 nor type 9..12 on track 12", e.counts.get(0x40009216) == 129 and mine <= set(sl) and
            not [x for x in sl if x[1] == 12 and (9 <= x[0] <= 12 or 38 <= x[0] <= 41)], f"{e.counts.get(0x40009216)} {sl}")
    U.check("fx38: the project copy's FX storage 0x816 holds 1100 2200 3300 4400 after the save (kit saver)",
            e.peek(s2, ST_KIT + 0x816, 8) == bytes.fromhex("1100220033004400"), e.peek(s2, ST_KIT + 0x816, 8).hex())
    # wipe the live kit words, the project copy's, the live locks and A01's stored slots, then LOAD PROJECT 003
    wipe = {LIVE_KIT0 + 1942: bytes(8), ST_KIT + 0x816: bytes(8), B0 + 0x2091: b"\xff" * (72 * 66 - 4)}
    for st in (0, 8):
        wipe[LIVE_LOCKS + 5674 * 12 + 88 * st + 76] = b"\xff" * 8
    s3 = e.run("fx38-wiped", 50, snap=s2, start=4400 + t, card=c, save=True, extra=pokes(e, s2, wipe))
    U.check("fx38: wiped", fx_locks(e, s3, 38)[0] == 0xffff and not slots_of(e, s3), str(slots_of(e, s3)[:3]))
    ev, t2 = proj_keys(100, False)
    s4 = e.run("fx38-load", t2, ev, snap=s3, start=4400 + t + 50, card=c, save=True)
    _fx38_check(e, s4, "LOAD PROJECT 003 (from the file)", codes=codes)
    # a stock incremental save: a p-lock on the FX track's page (T1 held, knob A turned)
    t3 = 4400 + t + 50 + t2
    ev = [(100 + 150 * i, "press", "NO") for i in range(4)] + [(800, "press", "FX"), (950, "press", "RECORD"),
          (1100, "press", "T1:500M"), (1200, "turn", ("0:+3", 4, 10)), (1700, "press", "RECORD")]
    s5 = e.run("fx38-incr", 2000, ev, snap=s4, start=t3, card=c, save=True, count=[0x4000940c, 0x40009216],
               env=steps_env(e, "incr"))
    incr = e.counts.get(0x4000940c, 0)
    sl5 = slots_of(e, s5)
    new = [x for x in sl5 if x not in slots_of(e, s4)]
    U.check("fx38: a stock p-lock on the FX track (RECORD, T1 held, knob A) - the incremental save ran once and added "
            "its slot; core's rows kept, no type 9..12 on track 12", incr >= 1 and bool(new) and
            mine <= set(sl5) and not [x for x in sl5 if x[1] == 12 and 9 <= x[0] <= 12],
            f"incremental saves {incr}, new slots {new}; {sl5}")
    # and the power-off after it (the state as stored, then a cold boot loads it again)
    e.run("fx38-incr-off", 400, snap=s5, start=t3 + 2000, card=c, extra=["--power-off", f"{t3 + 2100}M"])
    s6 = e.run("fx38-incr-boot", 4400, DIALOGS, cold=True, card=c, save=True)
    _fx38_check(e, s6, "the power-off and cold boot after it", codes=codes)
    _fx38_check(e, s5, "after the incremental save", codes=codes)
    e.fx38 = (s2, c, 4400 + t)   # the saved project's state, for t_stock


def t_lockbase(e):
    """A base edit of a Send FX knob is heard at once, as stock's own FX knobs and 0.5.x: FX step 1 locks P2 (sc_fx38h
    21), P3 (sc_fx38l 11) and P4 (sc_fx39h 31). PLAY, STOP right after step 1: the report holds the locks. Turning P2
    with no trig held: word 38's hi half follows the knob at once, its lo half keeps P3's lock (per half). A change of
    the kit field with no knob turn (as RANDOMIZE / RELOAD PAGE write it through core_store_set; here a poke of the live
    kit's word 39): word 39's hi half follows. PLAY again: step 1's trig brings the locks back (the edits last until
    the next trig only)."""
    codes = fx_codes(e)
    rows = [("sc_fx38h", {0: 0x21}), ("sc_fx38l", {0: 0x11}), ("sc_fx39h", {0: 0x31})]
    ed = {ST_KIT + 0x816: bytes.fromhex("1100220033004400"),
          B0 + 0x2091 + 66 * FREE_SLOT: b"".join(lockslot(codes.get(f, 0xff), 12, st) for f, st in rows)}
    ed.update(trig_bits(e, e.snap, 12, [0, 8]))
    s, c = poke_boot(e, "lockbase", ed)
    peek = {"env": {"DTBOOT_PEEK": "8000e5b0"}}
    ev = [(50, "press", "FX"), (150, "press", "SRC"), (300, "press", "PLAY"), (360, "press", "STOP"),
          (700, "turn", ("2:+10", 5, 10))]
    s1 = e.run("lockbase-stop", 1200, ev, snap=s, start=4400, card=c, save=True, extra=["--every", "5M"], **peek)
    fx = [(w, ws[2], ws[3]) for w, tr_, ws in sendfx_rx(e, "lockbase-stop") if tr_ == 12 and ws and len(ws) >= 6]
    # what the host holds at STOP: the last report before the knob (a gated build sends no repeat at STOP: step 1's
    # report came at the run's start or at the trig, and nothing changed since)
    at_stop = [(a, b) for w, a, b in fx if w is not None and w < 4400 + 700]
    after = [(a, b) for w, a, b in fx if w is not None and w >= 4400 + 750]
    kit38 = int.from_bytes(e.peek(s1, LIVE_KIT0 + 1942, 2), "big")
    print(f"    lockbase: at STOP {[('%04x %04x' % v) for v in at_stop[-1:]]}, after the P2 turn "
          f"{[('%04x %04x' % v) for v in after[-1:]]}, the kit's word 38 {kit38:04x}")
    U.check("lockbase: STOP right after step 1 - the report holds step 1's locks (word 38 2122, word 39 hi 31)",
            bool(at_stop) and at_stop[-1][0] == 0x2122 and at_stop[-1][1] >> 8 == 0x31,
            str([("%04x %04x" % v) for v in at_stop[-2:]]))
    U.check("lockbase: P2 turned with no trig held - word 38's hi half follows the knob (the kit's), its lo half keeps "
            "P3's lock (11)", bool(after) and kit38 >> 8 != 0x11 and after[-1][0] >> 8 == kit38 >> 8 and
            after[-1][0] >> 1 & 0x7f == 0x11, f"{[('%04x %04x' % v) for v in after[-1:]]} kit {kit38:04x}")
    # The poke is there from the run's start (the emulator has no timed poke): a gated build sends the change once, in
    # the run's first blocks (kit_watch's mark at the first tick), and a resumed run's first blocks are a new USB session
    # whose early bytes the dump does not hold (wrun's LEAD). Two checks, then (review 2026-12-04 M1): (1) the reporter's
    # sent copy (sfx_st's sh, the FX track's bytes at + 24) holds 55 with sfx_missed 0: the mark, not the sweep, found
    # it; (2) the bytes reach the host: after the lead the host asks again (3C 1: 0026's SFX_RESEND) and the dump must
    # hold word 39 hi 55 then. Control: with 0026's resend marks gone the same ask brings no FX report (the check reads
    # the wire, not the sender's copy).
    ask = [(200, "usb", P._msg(0x3C, [1]))]
    s2 = e.run("lockbase-kit", 300, ask, snap=s1, start=5600, card=c, save=True, extra=["--every", "5M"] +
               pokes(e, s1, {LIVE_KIT0 + 1944: b"\x55\x00"}), **peek)
    w39 = [ws[3] for w, tr_, ws in sendfx_rx(e, "lockbase-kit") if tr_ == 12 and ws and len(ws) >= 6 and w is not None
           and w > 5600 + 200]
    g = gate_state(e, s2)
    sh = e.peek(s2, gsym(e, "sfx_st") + 24, 12) if g else b""
    U.check("lockbase: the kit field changed without a knob turn (RANDOMIZE / RELOAD PAGE) - word 39's hi half follows "
            "(55): sent once marked (the sent copy, sfx_missed 0), and on the wire after the host's ask",
            bool(w39) and w39[-1] >> 8 == 0x55 and (g is None or (sh[6] == 0x55 and g["missed"] == 0)),
            str(["%04x" % v for v in w39[-2:]]) + (f" sent copy {sh.hex()} missed {g['missed']}" if g else ""))
    if g:
        pk, n = no_resend(e, s1)
        e.run("lockbase-kit-ctl", 300, ask, snap=s1, start=5600, card=c, extra=["--every", "5M"] + pk +
              pokes(e, s1, {LIVE_KIT0 + 1944: b"\x55\x00"}), **peek)
        c39 = [ws[3] for w, tr_, ws in sendfx_rx(e, "lockbase-kit-ctl") if tr_ == 12 and ws and len(ws) >= 6 and
               w is not None and w > 5600 + 200]
        U.check(f"lockbase: (control) with 0026's {n} resend marks gone the host's ask brings no FX report after the "
                "lead (the 55 above was on the wire)", n >= 1 and not c39, str(["%04x" % v for v in c39[-2:]]))
    e.run("lockbase-play", 300, [(50, "press", "PLAY"), (110, "press", "STOP")], snap=s2, start=5900, card=c,
          extra=["--every", "5M"], **peek)
    fx3 = [(ws[2], ws[3]) for w, tr_, ws in sendfx_rx(e, "lockbase-play") if tr_ == 12 and ws and len(ws) >= 6]
    U.check("lockbase: PLAY again - step 1's trig brings the locks back (word 38 hi 21 lo 11, word 39 hi 31)",
            bool(fx3) and fx3[-1][0] == 0x2122 and fx3[-1][1] >> 8 == 0x31, str([("%04x %04x" % v) for v in fx3[-2:]]))


def t_stock(e):
    """(M1b) The mod's saved project on stock 1.73: a cold boot of the stock image on that card and LOAD PROJECT 003
    there - no FX 18..21 (or 38..41) lock appears, slot 47 ignored (the U track DISABLE); stock's SAVE PROJECT drops
    types 42..49 and writes no 9..12."""
    if not getattr(e, "fx38", None):
        t_fx38(e)
    s2, c, at = e.fx38
    s, _ = poke_boot(e, "stock", {}, snap=s2, start=at, card=c, fw=STOCK)
    def none_18_21(snap):
        return all(v == 0xffff for i in (18, 19, 20, 21, 38, 39, 40, 41) for v in fx_locks(e, snap, i, STOCK))
    sl = slots_of(e, s, fw=STOCK)
    U.check("stock: cold boot on the mod's card - no live FX 18..21 / 38..41 lock; the stored slots kept raw, no "
            "type 9..12 on track 12", none_18_21(s) and not [x for x in sl if x[1] == 12 and 9 <= x[0] <= 12],
            str(sl))
    ev, t = proj_keys(100, False)
    s3 = e.run("stock-load", t, ev, snap=s, start=4400, card=c, save=True, fw=STOCK)
    U.check("stock: LOAD PROJECT 003 (saved by the mod) - no live FX 18..21 / 38..41 lock", none_18_21(s3))
    ev, t2 = proj_keys(100, True)
    s4 = e.run("stock-save", t2, ev, snap=s3, start=4400 + t, card=c, save=True, fw=STOCK, env=steps_env(e, "stocksave"))
    ev, t3 = proj_keys(100, False)   # LOAD PROJECT of what stock saved (005: the cursor on 003, two DOWNs)
    s5 = e.run("stock-reload", t3, ev, snap=s4, start=4400 + t + t2, card=c, save=True, fw=STOCK)
    sl = slots_of(e, s5, fw=STOCK)
    U.check("stock: SAVE PROJECT on stock, then LOAD it - types 42..49 dropped, no type 9..12 on track 12, no live "
            "FX 18..21 lock", not [x for x in sl if x[1] == 12 and (9 <= x[0] <= 12 or 42 <= x[0] <= 49)] and
            none_18_21(s5), str(sl))


# ---- fxfull: the stock rebuild's 71-row cap and what it does to 0025's rows (reviewer finding F1, trackb-b2-review.md)
ROW = 66                     # a stored lock row: type, track, 64 step values (0xff = none)
REBUILD = 0x40009216         # stock's full pattern rebuild (SAVE PROJECT); the same address on OS 1.73 and 1.74
REBUILD_CAP = 0x400092a2     # in it: moveq #71,%d4; cmpl %d6,%d4; bltw skip-this-index (rows written + 1 + fine > 71)
ROW_CAP = 71


def stock_rows(n):
    """n stock lock rows as mk_fixtures' fullpat makes them: types 1..6 x tracks 0..11 (type 1 + i // 12, track
    i % 12), step 1 always set, no fine row (these types have none)."""
    return [lockslot(1 + i // 12, i % 12, {s: (7 * i + 3 * s) & 0x7f for s in range(0, 64, 9 + i % 5)}) for i in range(n)]


def pattern_rows(rows):
    """Poke edit: A01's row pool, `rows` from row 0, the rest unused (0xff), all 72 slots."""
    assert len(rows) <= 72, f"{len(rows)} rows: the stored pool has 72 slots"
    return {B0 + 0x2091: b"".join(rows) + b"\xff" * (ROW * (72 - len(rows)))}


FX_KIT = bytes.fromhex("1100220033004400")      # the project copy's FX words 38..41 (0x816)


SLOT0, SLOT_SIZE = 0x10000000, 0x200000    # +Drive slot n at SLOT0 + SLOT_SIZE * (n - 1) on the card (pj_emu.py)
HEADER, PAT_SIZE = 24, 13101               # a slot image: the header, then 129 patterns (the working one, then A01..)


def file_rows(card, slot=3, pat=1):
    """The lock rows [(type, track)] that SAVE PROJECT AS wrote for pattern `pat` (1 = A01) into `slot` of `card` (run
    with --card-save). The rebuild writes the file, not the RAM pool: the pool keeps what was loaded."""
    with open(card, "rb") as f:
        f.seek(SLOT0 + SLOT_SIZE * (slot - 1))
        img = f.read(SLOT_SIZE)
    assert img[:4] == bytes.fromhex("beefbace"), "no project in the slot"
    a = HEADER + PAT_SIZE * pat + 0x2091
    return [(img[a + ROW * i], img[a + ROW * i + 1]) for i in range(72) if img[a + ROW * i] != 0xff]


def fxfull_case(e, name, rows, live=None):
    """A01 holds `rows` (stored form), cold boot, SAVE PROJECT AS 003 (stock's full rebuild of every pattern):
    -> (rows in the RAM pool before the save, A01's rows in the saved file, the rebuild count)."""
    ed = pattern_rows(rows)
    ed[ST_KIT + 0x816] = FX_KIT
    ed.update(trig_bits(e, e.snap, 12, [0, 8]))
    s, c = poke_boot(e, name, ed)
    before = slots_of(e, s)
    ev, t = proj_keys(100, True)
    e.run(f"{name}-save", t, ev, snap=s, start=4400, card=c, save=True, count=[REBUILD],
          extra=["--card-save"] + (pokes(e, s, live) if live else []))
    return before, file_rows(c), e.counts.get(REBUILD)


def want_loaded(e, name, before, rows):
    U.check(f"{name}: the cold boot kept the {len(rows)} poked rows in A01's stored pool",
            len(before) == len(rows), f"{len(before)} rows")


class StockEmu(U.Emu):
    """The stock image without any mod (tag 'stock'): a fresh card and its post-boot snapshot as us_base.sh makes them
    for a build (the startup dialogs answered; no settings changed), under rytm-emu's fw/ and sections/ as us_ffstock."""

    def __init__(self, tag="stock"):
        self.tag = tag
        self.fw = os.path.join(U.EMU, "fw", "AR173_us_ffstock.syx")
        self.card = os.path.join(U.EMU, "sections", "us_ffstock.img")
        self.snap = os.path.join(U.EMU, "sections", "us_ffstock.snap")
        if not os.path.exists(self.snap):
            import shutil
            import subprocess
            shutil.copy(STOCK, self.fw)
            subprocess.run(["cp", "-c", os.path.join(U.EMU, "sections", "led.img"), self.card], check=True)
            subprocess.run(["./target/release/dtboot", self.fw, "--instr", "4800M", "--every", "4800M", "--card", self.card,
                            "--press", "YES@2600M", "--press", "NO@3000M", "--press", "NO@3400M", "--press", "NO@3800M",
                            "--save", self.snap], cwd=U.EMU, capture_output=True, check=True)
        self.clock = 4800
        self.out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(U.ROOT, "build", "emu"), tag)
        os.makedirs(self.out, exist_ok=True)
        import atexit
        import shutil
        import tempfile
        self.tmp = tempfile.mkdtemp()
        atexit.register(shutil.rmtree, self.tmp, True)
        self.log, self.sent, self.counts = "", [], {}
        self.strict = False
        U.OBJ = self.out
        self.params = {}


def t_fxfull(e):
    """(F1, trackb-b2-review) The stock rebuild keeps at most 71 lock rows per pattern and skips a lock index (coarse +
    fine together) that would pass 71; 0025's FX rows (types 42..49) come last, so a full pattern loses them on SAVE
    PROJECT. Stock only: 72 stock rows -> 71 (the cap), 71 -> 71, 70 -> 70. With the mods (core's rows, the build's
    lock codes of the 8 Send FX fields, one row a knob): 72 stock rows -> 71; 70 stock + sc_fx38h -> kept (71); 70 stock
    + sc_fx38h + sc_fx38l -> the lower code kept; a control with room (60 stock + all eight fields) keeps all eight rows.
    Every case: poke A01's rows, cold boot, SAVE PROJECT AS 003, A01's rows in the saved file."""
    stock_only = isinstance(e, StockEmu)
    print(f"    stock rebuild cap: {REBUILD_CAP:#x} in the rebuild at {REBUILD:#x} (moveq #71)")
    cases = []   # (name, rows, checks)

    def stock_part(got):
        return [x for x in got if x[0] < 42 and x[0] != 0x80]

    # 72 / 71 / 70 stock rows
    for n, kept in ((72, 71), (71, 71), (70, 70)) if stock_only else ((72, 71),):
        rows = stock_rows(n)
        before, got, rb = fxfull_case(e, f"fxfull-stock{n}", rows)
        want_loaded(e, f"fxfull-stock{n}", before, rows)
        lost = sorted(set(map((lambda r: (r[0], r[1])), rows)) - set(got))
        U.check(f"fxfull-stock{n}: {n} stock rows -> {kept} stored (stock's cap is {ROW_CAP}), {rb} full rebuilds",
                len(got) == kept and rb == 129, f"{len(got)} stored, dropped {lost}")
        if n == 72:
            U.check("fxfull-stock72: the row dropped is the last one the rebuild reaches (type 6, track 11), no other",
                    lost == [(6, 11)], str(lost))
    if stock_only:
        return
    # The Send FX locks are core's rows, one a knob (no fine pair); core's rebuild writes them after stock's, in code
    # order, each where one still fits under 71
    codes = fx_codes(e)
    U.check("fxfull: the build's lockfile gives the 8 Send FX fields lock codes (42..126)",
            sorted(codes) == sorted(FX_FIELDS) and all(42 <= v <= 126 for v in codes.values()), str(codes))
    if not codes:
        return
    mine = sorted(codes.values())

    def crow(f, v):
        return lockslot(codes[f], 12, {0: v})

    def fxtypes(got):
        return sorted(t for t, tr in got if tr == 12 and t in mine)

    # 70 stock rows + sc_fx38h: one row -> 71, kept
    rows = stock_rows(70) + [crow("sc_fx38h", 0x21)]
    before, got, rb = fxfull_case(e, "fxfull-odd", rows)
    want_loaded(e, "fxfull-odd", before, rows)
    U.check("fxfull-odd: 70 stock rows + sc_fx38h's core row (one row, no fine pair) -> kept, 71 stored",
            len(got) == 71 and fxtypes(got) == [codes["sc_fx38h"]], f"{len(got)} stored, FX rows {fxtypes(got)}")
    # 70 stock rows + sc_fx38h + sc_fx38l (72 poked): the lower code kept, the other dropped (stock's always first)
    rows = stock_rows(70) + [crow("sc_fx38h", 0x21), crow("sc_fx38l", 0x11)]
    before, got, rb = fxfull_case(e, "fxfull-pair", rows)
    want_loaded(e, "fxfull-pair", before, rows)
    lo = min(codes["sc_fx38h"], codes["sc_fx38l"])
    U.check("fxfull-pair: 70 stock rows + sc_fx38h and sc_fx38l's rows -> 71 stored: the 70 stock rows and the lower code's "
            "row (core writes one row where it fits)", len(got) == 71 and fxtypes(got) == [lo] and len(stock_part(got)) == 70,
            f"{len(got)} stored, FX rows {fxtypes(got)}")
    # control: room for everything
    rows = stock_rows(60) + [crow(f, 0x10 + i) for i, f in enumerate(FX_FIELDS)]
    before, got, rb = fxfull_case(e, "fxfull-fit", rows)
    want_loaded(e, "fxfull-fit", before, rows)
    U.check("fxfull-fit: 60 stock rows + all eight Send FX fields' rows -> all 68 stored, every code there, no stock row of "
            "words 38..41 on track 12", len(got) == 68 and fxtypes(got) == mine and
            not [x for x in got if x[1] == 12 and 38 <= x[0] <= 41], f"{len(got)} stored, FX rows {fxtypes(got)}")


TRIG = 0x8000e5b0            # trig_sound_array: track t at + 84 t
SFX_S = (0x1100, [0x2a54, 0x3b66, 0x1100, 0x2200, 0x3300, 0x4400])   # BD word 0; FX words 0, 29, 38..41


def kit_vals(kit, bd, fx, trig=True):
    """Pokes: BD's sound index 0 and FX words 0/29/38..41 in live kit `kit` (sound t's words at + 42 + 152 t + 20, the
    FX track's at + 1866) and, with trig, in the trig array. Since sidecar-mods#29 BD's SFX1 / SFX2 (bd = SFX1 << 8 |
    SFX2 << 1, as reported) are the sound's fields sc_sfx1 / sc_sfx2 (+ 0x6d / + 0x6e), so those bytes too."""
    k = LIVE_KIT0 + 2531 * kit
    ed = {k + 62: bd.to_bytes(2, "big"), k + 0x2a + 0x6d: sfx_field_bytes(bd)}
    for i, w in zip((0, 29, 38, 39, 40, 41), fx):
        ed[k + 1866 + 2 * i] = w.to_bytes(2, "big")
        if trig:
            ed[TRIG + 84 * 12 + 2 * i] = w.to_bytes(2, "big")
    if trig:
        ed[TRIG] = bd.to_bytes(2, "big")
    return ed


def sfx_field_bytes(w):
    """a sound's sc_sfx1 / sc_sfx2 bytes (+ 0x6d, + 0x6e: bits 0..6, 7..13) for the reported word SFX1 << 8 | SFX2 << 1"""
    a, b = w >> 8 & 0x7f, w >> 1 & 0x7f
    return bytes([a << 1 | b >> 6, (b & 0x3f) << 2])


def sfx_field_word(v):
    """the reported word SFX1 << 8 | SFX2 << 1 from a long peeked at a sound's + 0x6d (its field bytes first)"""
    b0, b1 = v >> 24 & 0xff, v >> 16 & 0xff
    return (b0 >> 1) << 8 | ((b0 & 1) << 6 | b1 >> 2) << 1


def sfx_rows(e, run):
    """A run's SENDFX messages of BD and the FX track as (clock M, (BD word,) or (FX words ...))."""
    return [(w, tr, tuple(ws)) for w, tr, ws in sendfx_rx(e, run) if tr in (0, 12) and w is not None]


def fmt(v):
    return " ".join("%04x" % x for x in v)


def _after(rows, frm, to, want):
    """rows from clock frm to to: (BD rows, FX rows, every one the wanted value). Since the dirty gate a value is
    reported when it changes and not again (no round robin): a track may have no row at all in the stretch."""
    bd = [v for w, tr, v in rows if frm <= w < to and tr == 0]
    fx = [v for w, tr, v in rows if frm <= w < to and tr == 12]
    return bd, fx, len(bd) + len(fx) >= 1 and all(v == (want[0],) for v in bd) and all(v == tuple(want[1]) for v in fx)


def t_reload(e):
    """(bug 2026-10-30) SAVE KIT, edits on the Rytm (AMPLITUDE 2 SFX1 on BD, SEND FX 1 / 2 knobs), RELOAD KIT, more
    edits (SEND FX 2), RELOAD ALL, stopped: after each reload the SENDFX messages carry the saved values (BD 1100, FX 2a54 3b66
    1100 2200 3300 4400) and none after it (the round robin's included) carries an edited one."""
    ev, t = U.kit_menu(100, 2)   # SAVE KIT: the kit list, its name, YES saves
    ev += [(t + 200, "press", "YES"), (t + 400, "press", "YES")]
    s = e.run("reload-save", t + 1200, ev, save=True, extra=pokes(e, e.snap, kit_vals(0, SFX_S[0], SFX_S[1])))
    def edits(at):
        return [(at - 600 + 150 * i, "press", "NO") for i in range(4)] + [(at, "press", "BD"), (at + 50, "press", "AMP"),
                (at + 100, "press", "AMP"), (at + 250, "turn", ("0:+20", 5, 20)), (at + 450, "press", "FX"),
                (at + 550, "press", "SRC"), (at + 650, "turn", ("0:+20", 2, 20)), (at + 750, "turn", ("2:+20", 4, 20)),
                (at + 850, "press", "SMPL"), (at + 950, "press", "SMPL"), (at + 1050, "turn", ("0:+20", 3, 20)),
                (at + 1150, "turn", ("3:+20", 3, 20))]
    def edits2(at):   # the page the first edits left (SEND FX 2 on the FX track): its knobs again
        return [(at - 600 + 150 * i, "press", "NO") for i in range(4)] + [(at, "turn", ("0:+20", 3, 20)),
                (at + 100, "turn", ("3:+20", 3, 20))]
    ev = edits(650)
    ev1, t1 = U.kit_menu(2200, 0)                      # RELOAD (KIT menu, its top), its YES
    yes1 = t1 + 200
    ev += ev1 + [(yes1, "press", "YES")] + edits2(yes1 + 1600)
    at = yes1 + 3200                                    # RELOAD ALL: the KIT menu's RELOAD set to ALL (RIGHT)
    ev += [(at, "press", "FUNC:300M"), (at + 20, "press", "PLAYMODE")]
    tt = at + 400
    for k in ["UP"] * 3 + ["RIGHT", "YES"]:
        ev.append((tt, "press", k))
        tt += U.UI["step_M"]
    yes2 = tt + 200
    ev.append((yes2, "press", "YES"))
    start = e.clock + t + 1200
    end = yes2 + 2000
    no_miss(e, "reload-run", e.run("reload-run", end, ev, snap=s, start=start, count=[0x400af0d2, 0x400b131a], extra=["--every", "5M"],
          env={"DTBOOT_PEEK": "8000e5b0"}, save=True))
    rows = sfx_rows(e, "reload-run")
    U.check("reload: RELOAD KIT ran once (0x400af0d2), RELOAD ALL once (0x400b131a)",
            e.counts.get(0x400af0d2) == 1 and e.counts.get(0x400b131a) == 1, str(e.counts))
    pre = [v for w, tr, v in rows if w < start + yes1]
    U.check("reload: the edits were reported before the reload (BD and FX values other than the saved ones)",
            any(v != (SFX_S[0],) for v in pre if len(v) == 1) and any(v != tuple(SFX_S[1]) for v in pre if len(v) == 6),
            " / ".join(fmt(v) for v in sorted(set(pre))[:6]))
    # (the reload runs at the menu's own YES, up to 400M before the YES counted here; its report comes once)
    first = next((w for w, tr, v in rows if w >= start + yes1 - 400 and v in ((SFX_S[0],), tuple(SFX_S[1]))), None)
    print(f"    RELOAD KIT's YES at {start + yes1}M, the first saved value reported at {first}M")
    bd, fx, ok = _after(rows, (first or 0), start + yes1 + 1000, SFX_S)   # (the next edits from + 1600)
    U.check("reload: after RELOAD KIT, every BD / FX report up to the next edits is the saved value (no revert)",
            first is not None and -400 <= first - (start + yes1) <= 200 and ok,
            f"{len(bd)} BD, {len(fx)} FX: {' / '.join(fmt(v) for v in sorted(set(bd + fx)))}")
    mid = [v for w, tr, v in rows if start + yes1 + 1600 <= w < start + yes2]
    U.check("reload: the second edits reported", any(v != tuple(SFX_S[1]) for v in mid if len(v) == 6),
            " / ".join(fmt(v) for v in sorted(set(mid))[:6]))
    first2 = next((w for w, tr, v in rows if w >= start + yes2 - 400 and v in ((SFX_S[0],), tuple(SFX_S[1]))), None)
    print(f"    RELOAD ALL's YES at {start + yes2}M, the first saved value reported at {first2}M")
    bd, fx, ok = _after(rows, (first2 or 0), start + end, SFX_S)
    U.check("reload: after RELOAD ALL, every BD / FX report to the end (2000M) is the "
            "saved value", first2 is not None and -400 <= first2 - (start + yes2) <= 200 and ok and len(fx) >= 1,
            f"{len(bd)} BD, {len(fx)} FX: {' / '.join(fmt(v) for v in sorted(set(bd + fx)))}")


def t_kitswitch(e):
    """(2026-10-30) A pattern on another kit, stopped: A01 (kit 0) to A02 (kit 1) leaves the trig array on kit 0's
    sounds until each track trigs; the reports carry kit 1's values from the switch on (BD 4400, FX 0600 0700 7700
    0800 0900 0a00) and none of kit 0's after. Then PLAY: A02's FX trigs (steps 1 and 9, a FX word 0 lock 0x55 on
    step 1) report the lock on step 1 and kit 1's 0600 on step 9."""
    a2 = ST_PAT + 13101 * 2      # bank pattern A02
    kit1 = e.peek(e.snap, a2 + 0x3325, 1)[0]
    used = [i for i in range(72) if e.peek(e.snap, a2 + 0x2091 + 66 * i, 1)[0] != 0xff]
    free = max(used) + 1 if used else 0
    ed = {a2 + 0x2091 + 66 * free: lockslot(37, 12, {0: 0x55})}
    ed[a2 + 0x2091 + 66 * (free + 1)] = lockslot(41, 0, {0: 0x77})   # BD: sound index 0 lock 0x77 on step 1
    for tr, steps in ((12, (0, 8)), (0, (0, 4))):                     # FX trigs on 1, 9; BD trigs on 1, 5
        n = int.from_bytes(e.peek(e.snap, a2 + 4 + 641 * tr, 112), "big")
        for i in steps:
            sh = 14 * (63 - i)
            n = (n & ~(0x3fff << sh)) | (0x381 << sh)
        ed[a2 + 4 + 641 * tr] = n.to_bytes(112, "big")
    s, c = poke_boot(e, "kitswitch", ed)
    k0 = (int.from_bytes(e.peek(s, TRIG, 2), "big"),
          [int.from_bytes(e.peek(s, TRIG + 84 * 12 + 2 * i, 2), "big") for i in (0, 29, 38, 39, 40, 41)])
    want = (0x4400, [0x0600, 0x0700, 0x7700, 0x0800, 0x0900, 0x0a00])
    U.check(f"kitswitch: A02 is on kit {kit1} (not 0), lock slot {free}; kit 0's values differ from kit 1's",
            kit1 != 0 and k0[0] != want[0] and k0[1] != want[1], f"kit 0: {k0[0]:04x} {fmt(k0[1])}")
    sw, play = 300, 1600
    ev = [(sw, "press", "BANK_A:200M"), (sw + 50, "press", "T2"), (play, "press", "PLAY")]
    no_miss(e, "kitswitch-run", e.run("kitswitch-run", play + 900, ev, snap=s, start=4400, card=c, env={"DTBOOT_PEEK": "8000e5b0"},
               extra=["--every", "5M"] + pokes(e, s, kit_vals(kit1, want[0], want[1], trig=False)), save=True))
    rows = sfx_rows(e, "kitswitch-run")
    first = next((w for w, tr, v in rows if w >= 4400 + sw and v in ((want[0],), tuple(want[1]))), None)
    print(f"    the switch at {4400 + sw}M (T2 {4400 + sw + 50}M), kit 1's values first reported at {first}M")
    bd, fx, ok = _after(rows, (first or 0) + 5, 4400 + play, want)
    bd, fx, ok = _after(rows, (first or 0), 4400 + play, want)
    U.check("kitswitch: stopped, from the switch on every BD / FX report is kit 1's, each track's once",
            first is not None and ok and len(fx) >= 1 and len(bd) >= 1, f"{len(bd)} BD, {len(fx)} FX: "
            f"{' / '.join(fmt(v) for v in sorted(set(bd + fx)))}")
    fxp = [v[0] for _, v in changes([(w, v) for w, tr, v in rows if tr == 12], 4400 + play)]
    U.check("kitswitch: PLAY on A02 - FX word 0 5500 (the step 1 lock), then 0600 (kit 1's, step 9)",
            fxp[:2] == [0x5500, 0x0600], fmt(fxp[:6]))
    U.check("kitswitch: the other FX words stay kit 1's while playing",
            all(v[1:] == tuple(want[1][1:]) for w, tr, v in rows if tr == 12 and w >= 4400 + play),
            " / ".join(sorted({fmt(v[1:]) for w, tr, v in rows if tr == 12 and w >= 4400 + play})))
    bdp = [v[0] for _, v in changes([(w, v) for w, tr, v in rows if tr == 0], 4400 + play)]
    U.check("kitswitch: PLAY on A02 - BD's trigs: the step 1 lock 7700, then kit 1's 4400 (step 5)",
            0x7700 in bdp and set(bdp) <= {0x7700, 0x4400} and bdp[bdp.index(0x7700):][:2] == [0x7700, 0x4400],
            fmt(bdp[:8]))
    ev = [(sw, "press", "BANK_A:200M"), (sw + 50, "press", "T2"), (sw + 800, "press", "BANK_A:200M"),
          (sw + 850, "press", "T1")]
    no_miss(e, "kitswitch-back", e.run("kitswitch-back", sw + 1700, ev, snap=s, start=4400, card=c, env={"DTBOOT_PEEK": "8000e5b0"},
          extra=["--every", "5M"] + pokes(e, s, kit_vals(kit1, want[0], want[1], trig=False)), save=True))
    rows = sfx_rows(e, "kitswitch-back")
    back = 4400 + sw + 800
    mid = [v for w, tr, v in rows if 4400 + sw <= w < back]
    first = next((w for w, tr, v in rows if w >= back and v in ((k0[0],), tuple(k0[1]))), None)
    bd, fx, ok = _after(rows, (first or 0), 4400 + sw + 1700, k0)
    U.check("kitswitch: A01 -> A02 -> A01, stopped - kit 1's values in between, then kit 0's again, none of kit 1's "
            "after", bool(mid) and all(v in ((want[0],), tuple(want[1])) for v in mid) and first is not None and ok,
            f"between {' / '.join(fmt(v) for v in sorted(set(mid)))}; back at {first}M; {len(bd)} BD, {len(fx)} FX: "
            f"{' / '.join(fmt(v) for v in sorted(set(bd + fx)))}")
    # a switch while playing: A01 plays, A02 is queued (it starts at A01's end)
    ev = [(100, "press", "PLAY"), (150, "press", "BANK_A:200M"), (200, "press", "T2")]
    no_miss(e, "kitswitch-live", e.run("kitswitch-live", 2400, ev, snap=s, start=4400, card=c, env={"DTBOOT_PEEK": "8000e5b0"},
          extra=["--every", "5M"] + pokes(e, s, kit_vals(kit1, want[0], want[1], trig=False)), save=True))
    rows = sfx_rows(e, "kitswitch-live")
    a2 = next((w for w, tr, v in rows if tr == 0 and v == (0x7700,)), None)
    print(f"    PLAY at {4400 + 100}M, A02 queued at {4400 + 150}M, its BD step 1 lock first reported at {a2}M")
    bd = [v[0] for w, tr, v in rows if tr == 0 and a2 is not None and w >= a2 - 5]
    fx = [v for w, tr, v in rows if tr == 12 and a2 is not None and w >= a2 - 5]
    U.check("kitswitch: switch while playing - from A02's start BD reports 7700 / 4400 only (kit 1's, not kit 0's), "
            "FX words 29..41 are kit 1's, word 0 5500 / 0600", a2 is not None and set(bd) == {0x7700, 0x4400} and
            len(fx) >= 2 and all(v[1:] == tuple(want[1][1:]) and v[0] in (0x5500, 0x0600) for v in fx),
            f"{len(bd)} BD {' '.join('%04x' % x for x in sorted(set(bd)))}; {len(fx)} FX {' / '.join(sorted({fmt(v) for v in fx}))}")
    # a UI edit of FX 38 (SEND FX 1 knob 3) and FX 40 (SEND FX 2 knob 4) after a switch, stopped
    ev = [(sw, "press", "BANK_A:200M"), (sw + 50, "press", "T2")] + [(sw + 300 + 150 * i, "press", "NO") for i in range(4)]
    at = sw + 1000
    ev += [(at, "press", "FX"), (at + 50, "press", "SRC"), (at + 150, "turn", ("2:+20", 4, 20)),
           (at + 250, "press", "SMPL"), (at + 350, "press", "SMPL"), (at + 450, "turn", ("3:+20", 3, 20))]
    no_miss(e, "kitswitch-ui", e.run("kitswitch-ui", at + 1100, ev, snap=s, start=4400, card=c, env={"DTBOOT_PEEK": "8000e5b0"},
          extra=["--every", "5M"] + pokes(e, s, kit_vals(kit1, want[0], want[1], trig=False)), save=True))
    rows = sfx_rows(e, "kitswitch-ui")
    pre = [v for w, tr, v in rows if tr == 12 and 4400 + sw <= w < 4400 + at]
    post = [v for w, tr, v in rows if tr == 12 and w >= 4400 + at][-1:]   # (the value in force at the end)
    bd = {v for w, tr, v in rows if tr == 0 and w >= 4400 + sw}
    ok = bool(post) and len(set(post)) == 1 and post[0][2] != want[1][2] and post[0][4] != want[1][4] and \
        (post[0][:2], post[0][3], post[0][5]) == (tuple(want[1][:2]), want[1][3], want[1][5])
    U.check("kitswitch: UI edits of FX 38 / 40 after the switch - kit 1's before, then the edited words (0, 29, 39, 41 "
            "kit 1's) with no revert; BD stays 4400", bool(pre) and set(pre) == {tuple(want[1])} and ok and
            bd == {(want[0],)}, f"before {' / '.join(sorted({fmt(v) for v in pre}))}; after "
            f"{' / '.join(sorted({fmt(v) for v in post}))}; BD {' '.join(fmt(v) for v in sorted(bd))}")


def t_nokit(e):
    """(2026-10-30, the user's key) SAVE KIT, SEND FX 1 / 2 knob edits on the FX track, NO + KIT (0x400cd4ae ->
    kit_reload) from that page, stopped; then PLAY, edits, NO + KIT again: each reload sends 4C RELOAD (0026) and the
    SENDFX reports carry the saved FX words from then on, none reverting."""
    ev, t = U.kit_menu(100, 2)
    ev += [(t + 200, "press", "YES"), (t + 400, "press", "YES")]
    s = e.run("nokit-save", t + 1200, ev, save=True, extra=pokes(e, e.snap, kit_vals(0, SFX_S[0], SFX_S[1])))
    def edits(at):
        return [(at, "turn", ("0:+20", 2, 20)), (at + 100, "turn", ("2:+20", 4, 20)), (at + 200, "turn", ("5:+20", 3, 20))]
    ev = [(50 + 150 * i, "press", "NO") for i in range(4)] + [(700, "press", "FX"), (800, "press", "SRC")] + edits(900)
    nk1, play, nk2, end = 1600, 2600, 3600, 5000
    ev += [(nk1, "press", "NO:80M"), (nk1 + 20, "press", "PLAYMODE"), (play, "press", "PLAY")] + edits(play + 300)
    ev += [(nk2, "press", "NO:80M"), (nk2 + 20, "press", "PLAYMODE")]
    start = e.clock + t + 1200
    no_miss(e, "nokit-run", e.run("nokit-run", end, ev, snap=s, start=start, count=[0x400cd4ae, 0x400af0d2], extra=["--every", "5M"],
          env={"DTBOOT_PEEK": "8000e5b0"}, save=True))
    kr = [m for m in e.sent if len(m) >= 7 and m[4] == 0x4c and m[6] == 2]
    U.check("nokit: NO + KIT twice - the stock combo's kit_reload call (0x400cd4ae) twice, 4C RELOAD twice",
            e.counts.get(0x400cd4ae) == 2 and e.counts.get(0x400af0d2) == 2 and len(kr) == 2,
            f"{e.counts}, {[m.hex() for m in kr]}")
    rows = [(w, v) for w, tr, v in sfx_rows(e, "nokit-run") if tr == 12]
    want = tuple(SFX_S[1])
    for name, a, b in (("stopped", nk1, play + 300), ("playing", nk2, end)):
        pre = [v for w, v in rows if w < start + a][-1:]   # (the value in force before it)
        first = next((w for w, v in rows if w >= start + a and v == want), None)
        after = [v for w, v in rows if first is not None and first <= w < start + b]
        U.check(f"nokit: {name} - edited FX words reported before NO + KIT, the saved ones within 200M after it and "
                f"every report after them up to {'PLAY' if b != end else 'the end'}", bool(pre) and want not in pre and
                first is not None and first - (start + a) <= 200 and bool(after) and all(v == want for v in after),
                f"before {fmt(pre[-1]) if pre else '-'}; first {first and first - start - a}M; "
                f"{' / '.join(sorted({fmt(v) for v in after}))}")


# ---- the dirty gate (0025 design.md "The dirty gate") -----------------------------------------------------------------
SFX_ST = dict(km=40, port=51, nosweep=52, missed=80, sweeps=84, runs=88, hotm=92)   # struct sfx_st's fields (longs on even addresses)


def ck(what, ok, detail=""):
    U.check(what, bool(ok), detail if isinstance(detail, str) else str(detail))


def gsym(e, name):
    import json
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    return m["elek"]["symbols"].get("rytm-sidecar:" + name)


def no_miss(e, what, snap):
    """sfx_missed 0 at a run's end (builds with the dirty gate): no writer of a reported word went unmarked"""
    g = gate_state(e, snap)
    if g:
        ck(f"{what}: sfx_missed 0 (the sweep found no change nobody marked)", g["missed"] == 0, g["missed"])


def gate_state(e, snap):
    """0025's dirty gate in a snapshot: the marks (hook_gate + 8), the sweep's countdown, the counts; None on a build
    without the gate."""
    st, hg = gsym(e, "sfx_st"), gsym(e, "hook_gate")
    if not st or not hg:
        return None
    u = lambda a: int.from_bytes(e.peek(snap, a, 4), "big")   # noqa: E731
    return dict(gate=u(hg + 8), div=u(hg + 12), miss=e.peek(snap, hg + 6, 1)[0], km=u(st + SFX_ST["km"]),
                port=e.peek(snap, st + SFX_ST["port"], 1)[0], missed=u(st + SFX_ST["missed"]),
                sweeps=u(st + SFX_ST["sweeps"]), runs=u(st + SFX_ST["runs"]))


def nosweep(e, snap):
    """--poke: the sweep off (sfx_st.nosweep), so only a marked track is compared: a writer without its mark shows"""
    return pokes(e, snap, {gsym(e, "sfx_st") + SFX_ST["nosweep"]: b"\x01"})


def unpatch(e, snap, entry):
    """--poke: a marker's site back to the stock bytes (its detour gone): the control of a dirty test"""
    import json
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    d = next(x for x in m["detours"] if x["entry"] == entry)
    return pokes(e, snap, {d["addr"]: bytes.fromhex(d["displaced"])})


def always_slow(e, snap):
    """--poke: the stub's first branch (`ble.s` after the sweep's countdown) made `bra.s`: sfx_block every block, as
    before the gate. The control of the tests that count its runs."""
    code, n = e.peek(snap, gsym(e, "sfx_hook"), 64), b"\x53\xb9" + (gsym(e, "hook_gate") + 12).to_bytes(4, "big")
    assert n in code, code.hex()
    a = gsym(e, "sfx_hook") + code.index(n) + 6
    assert e.peek(snap, a, 1) == b"\x6f", e.peek(snap, a, 2).hex()
    return pokes(e, snap, {a: b"\x60"})


def no_resend(e, snap):
    """--poke: 0026's SFX_RESEND or.l's (every `or.l Dn` into the gate's word inside 0026's code) replaced by nops:
    the control of `resend`"""
    import json
    sy = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]
    rui = [v for k, v in sy.items() if k.startswith("rytm-0026-remote-ui:")]
    r = subprocess.run([os.path.join(U.EMU, "target", "release", "dtpeek"), snap, "find", "%08x" % (gsym(e, "hook_gate") + 8)],
                       cwd=U.EMU, env=dict(os.environ, DTEMU_FW=e.fw), capture_output=True, text=True)
    ed = {}
    for x in re.findall(r"^([0-9a-f]{8})$", r.stdout, re.M):
        h = int(x, 16)
        op = e.peek(snap, h - 2, 2)
        if min(rui) <= h < max(rui) + 0x4000 and op[1] == 0xb9 and op[0] & 0xf1 == 0x81:
            ed[h - 2] = bytes.fromhex("4e714e714e71")
    return pokes(e, snap, ed), len(ed)


def wrun(e, name, length, ev, peek, snap=None, start=None, card=None, extra=()):
    """A run sampled every 0.25 M (under 2 audio blocks): -> (the end's snapshot, rows [(audio block, the long at
    peek, USB MIDI bytes out)], reports [(audio block of the window it left in, track, words)])."""
    end = e.run(name, length, ev, snap=snap, start=start, card=card, save=True,
                extra=["--every", "0.25M"] + list(extra), env={"DTBOOT_PEEK": "%x" % peek})
    rows, blk = [], None
    for line in e.log.splitlines():
        m = re.search(r"irq\[v174:(\d+)", line)
        if m:
            blk = int(m.group(1))
        m = re.search(r"peek \[[0-9a-f]+\]=([0-9a-f]+) usb_midi_out=(\d+)", line)
        if m and blk is not None:
            rows.append((blk, int(m.group(1), 16), int(m.group(2))))
    dump = open(os.path.join(e.tmp, f"{name}.usb"), "rb").read()
    got, pos = [], 0
    for msg in U.sysex(dump):
        pos = dump.index(msg, pos) + len(msg)
        r = P.parse(msg)
        if not r or r[0] != P.SENDFX:
            continue
        d = P.decode_sendfx(r[1])
        got.append((next((b for b, _, n in rows if n >= pos), None), d["track"], d["words"]))
    # every dtboot run is a new USB session: the port comes up again and all 13 tracks are sent (and 0026 says hello);
    # the tests act after LEAD blocks and look at what came after them
    return end, rows, [g for g in got if g[0] is not None and g[0] > rows[0][0] + LEAD]


LEAD = 1200   # audio blocks (0.8 s = 160 M)


def have_gate(e, what):
    ok = gsym(e, "sfx_st") is not None
    if not ok:
        ck(f"{what}: the build has the dirty gate (sfx_st; without it sfx_block compares all 13 tracks every block)", False, "no sfx_st")
    return ok


def settled(e, name="g-settle"):
    """the base with the port up and 0026's hellos done (0.5 s, + 1 s, + 2 s: each sends all 13 tracks): 3 s"""
    return e.run(name, 600, [], save=True), e.clock + 600


def t_gate(e):
    """The dirty gate: stopped, and with 12 tracks playing without locks, sfx_block runs at the sweeps (one block in
    16) and around the trigs, not every block; the gate is 0 at rest; sfx_missed 0; no report without a change."""
    if not have_gate(e, "gate"):
        return
    s0, t0 = settled(e)
    a = gate_state(e, s0)
    s1, rows, got = wrun(e, "gate-stop", 800, [], TRIG, snap=s0, start=t0)
    b = gate_state(e, s1)
    blocks = rows[-1][0] - rows[0][0]
    runs = b["runs"] - a["runs"]
    print(f"    stopped: {blocks} blocks, sfx_block {runs}, sweeps {b['sweeps'] - a['sweeps']}, marks {b['gate']:#x}, missed {b['missed']}, reports {len(got)}")
    ck("gate: stopped 4 s: sfx_block ran at the sweeps (blocks / 16) and for the port-up resend (under 14 more), the marks "
       "0, no report after it, sfx_missed 0", -2 <= runs - blocks / 16 <= 14 and b["gate"] == 0 and not got and b["missed"] == 0,
       (runs, blocks, b))
    s1, rows, got = wrun(e, "gate-ctl", 200, [], TRIG, snap=s0, start=t0, extra=always_slow(e, s0))
    c = gate_state(e, s1)
    ck("gate: (control) the stub's gate forced open: sfx_block runs every block (what this test sees on 0.5.2)",
       abs((c["runs"] - a["runs"]) - (rows[-1][0] - rows[0][0])) <= 3, (c["runs"] - a["runs"], rows[-1][0] - rows[0][0]))
    ev, t = [(20, "press", "RECORD")], 60
    for i, pad in enumerate(["BD", "SD", "RS", "CP", "BT", "LT", "MT", "HT", "CH", "OH", "CY", "CB"]):
        ev.append((t, "press", pad))
        t += 40
        for n in sorted({1 + (i % 4), 5 + (i % 3), 9, 13 - (i % 2) * 2}):
            ev.append((t, "press", f"T{n}"))
            t += 30
        t += 20
    ev += [(t, "press", "RECORD"), (t + 60, "press", "PLAY")]
    s2 = e.run("gate-rec", t + 400, ev, snap=s0, start=t0, save=True)
    a = gate_state(e, s2)
    s3, rows, got = wrun(e, "gate-play", 800, [], TRIG, snap=s2, start=t0 + t + 400)
    b = gate_state(e, s3)
    blocks = rows[-1][0] - rows[0][0]
    runs = b["runs"] - a["runs"]
    print(f"    12 tracks playing: {blocks} blocks, sfx_block {runs}, sweeps {b['sweeps'] - a['sweeps']}, missed {b['missed']}, reports {len(got)}")
    ck("gate: 12 tracks playing 4 s: sfx_block in under a quarter of the blocks (the sweeps and 3 looks a trig), "
            "no report (nothing changes), sfx_missed 0", blocks / 20 < runs < blocks / 4 and not got and b["missed"] == 0,
            (runs, blocks, len(got), b["missed"]))


def t_sweep(e):
    """The sweep: a write nobody marks (the knob word writer with its marker's site back to stock bytes and, since
    sidecar-mods#29, 0029's own marks of the SFX1 edit out: sfu_nomark) is still reported, within 16 blocks of the
    write, and counted in sfx_missed (and hook_gate + 6, 0026's STATUS bit 2)."""
    if not have_gate(e, "sweep"):
        return
    s0, t0 = settled(e)
    a = gate_state(e, s0)
    if not have_nomark(e, "sweep"):
        return
    # (BD's fields watched: without 0029's marks its trig-array word 0 is not written any more)
    wblk, bd, b, vals = _knob(e, "sweep-knob", s0, t0, unpatch(e, s0, "sfx_knob_det") + nomark(e, s0),
                              peek=LIVE_KIT0 + 0x2a + 0x6d)
    vals = tuple(sfx_field_word(v) << 16 for v in vals)
    late = bd[0][0] - wblk if bd and wblk is not None else None
    print(f"    BD word 0 {vals[0] >> 16:04x} -> {vals[1] >> 16:04x}, first written at block {wblk}; reports {bd[:4]}; "
          f"sfx_missed {a['missed']} -> {b['missed']} (the byte {b['miss']})")
    ck("sweep: the unmarked writes are reported, the first within 16 blocks of the write (+2: the sampling), the last "
       "word last", bd and 0 <= late <= 18 and bd[-1][1] == vals[1] >> 16, (wblk, bd[:2], bd[-1:]))
    ck("sweep: each counted: sfx_missed up by the reports, the STATUS byte not 0", b["missed"] - a["missed"] == len(bd)
       and b["miss"] >= 1, (a["missed"], b["missed"], len(bd), b["miss"]))


def t_resend(e):
    """Resend on the host's request only: after the port-up reports nothing is sent for 30 s; the host's re-hello
    (3C, flags bit 0) brings all 13 tracks again, within a few blocks (4 messages a block)."""
    if not have_gate(e, "resend"):
        return
    s0, t0 = settled(e, "resend-settle")
    s1, rows, got = wrun(e, "resend-quiet", 6000, [], TRIG, snap=s0, start=t0)
    ck("resend: 30 s with no change and no request: no 0x20 at all (0.5.2: 13 a second)", not got, len(got))
    s2, rows, got = wrun(e, "resend-ask", 300, [(200, "usb", P._msg(0x3C, [1]))], TRIG, snap=s1, start=t0 + 6000)
    tr = sorted(t for blk, t, ws in got)
    span = (max(blk for blk, t, ws in got) - min(blk for blk, t, ws in got)) if got else None
    b = gate_state(e, s2)
    print(f"    after the re-hello: tracks {tr}, over {span} blocks; marks {b['gate']:#x}, sfx_missed {b['missed']}")
    ck("resend: the re-hello brings each of the 13 tracks once, within 8 blocks, then the marks are 0 again",
            tr == list(range(13)) and span <= 8 and b["gate"] == 0 and b["missed"] == 0, (tr, span, b))
    pk, n = no_resend(e, s1)
    s3, rows, got = wrun(e, "resend-ctl", 300, [(200, "usb", P._msg(0x3C, [1]))], TRIG, snap=s1, start=t0 + 6000, extra=pk)
    ck(f"resend: (control) with 0026's {n} resend marks gone the same re-hello brings nothing", n >= 1 and not got,
       (n, sorted(t for blk, t, ws in got)))


KNOB_BD = [(220, "press", "BD"), (270, "press", "AMP"), (320, "press", "AMP"), (470, "turn", ("0:+20", 5, 20))]
KNOB_FX = [(220, "press", "FX"), (320, "press", "SRC"), (470, "turn", ("0:+20", 5, 20))]


KNOB_END = [None]   # the last _knob run's end snapshot


def _knob(e, name, s0, t0, extra, peek=TRIG, ev=KNOB_BD, track=0, word=0, length=800):
    """A knob through the knob word writer, after the run's lead: by default BD's AMPLITUDE 2 (0029's page) encoder A =
    SFX1, BD's sound word 0 (as `reload` edits it); KNOB_FX: the FX track's SEND FX 1 page, encoder A = FX word 29 (word=1 of its report). -> (the block
    the long at peek changed, the track's reports [(block, the word)], the gate at the end, the long before and after)"""
    s1, rows, got = wrun(e, name, length, ev, peek, snap=s0, start=t0, extra=extra)
    first = rows[0][1]
    wblk = next((blk for blk, v, n in rows if v != first), None)
    KNOB_END[0] = s1
    return wblk, [(blk, ws[word]) for blk, tr, ws in got if tr == track], gate_state(e, s1), (first, rows[-1][1])


def nomark(e, snap):
    """--poke: 0029's own marks of an SFX1 / SFX2 edit off (sfu_nomark, sidecar-mods#29): the control of dirtyknob /
    dirtyload; [] on a build without the flag"""
    a = gsym(e, "sfu_nomark")
    return pokes(e, snap, {a: b"\x01"}) if a else []


def have_nomark(e, what):
    ok = gsym(e, "sfu_nomark") is not None
    if not ok:
        ck(f"{what}: (control) the build has 0029's sfu_nomark (its marks can be taken out)", False, "no sfu_nomark")
    return ok


def t_dirtyknob(e):
    """A base edit's mark: stopped, BD's AMPLITUDE 2 SFX1 (encoder A) turned, the sweep off: each new value is reported
    in the blocks it was written (within 4: two samples); sfx_missed 0. Since sidecar-mods#29 SFX1 is the field
    sc_sfx1 and 0029 marks the edit itself (BD's trig-array word 0 gets the value with mark bit 15, 0025's gate the
    track). Control: 0029's marks out (sfu_nomark) and the knob word writer's marker (0x4011f466) back to stock bytes:
    the same turn is not reported."""
    if not have_gate(e, "dirtyknob"):
        return
    s0, t0 = settled(e)
    off = nosweep(e, s0)
    wblk, fx, g, vals = _knob(e, "dknob", s0, t0, off)
    print(f"    word 0 {vals[0] >> 16:04x} -> {vals[1] >> 16:04x}, first written at block {wblk}; BD reports {fx[:4]}; marks {g['gate']:#x}")
    ck("dirtyknob: the turn changed BD's word 0 (the control of the recipe)", wblk is not None and vals[0] != vals[1], vals)
    ck("dirtyknob: the first report within 4 blocks of the first write, the last report carries the last word, "
            "the marks 0 afterwards, sfx_missed 0", wblk is not None and fx and 0 <= fx[0][0] - wblk <= 4 and
            fx[-1][1] == (vals[1] >> 16) & 0x7ffe and g["gate"] == 0 and g["missed"] == 0, (wblk, fx[:2], fx[-1:], g))
    if not have_nomark(e, "dirtyknob"):
        return
    wblk, fx, g, vals = _knob(e, "dknob-ctl", s0, t0, off + unpatch(e, s0, "sfx_knob_det") + nomark(e, s0))
    ck("dirtyknob: (control) without 0029's marks, the knob writer's marker and the sweep the same turn is not reported",
       not fx, (wblk, fx[:3]))


def t_dirtytrig(e):
    """The trig loop's marks (the block copy 0x4011da62, the p-lock overlay 0x40120968, the played slot 0x4012046e), the
    sweep off: `report`'s pattern gives the same reports in the same windows, sfx_missed 0. Control: with the played
    slot's marker gone (sfx_play_det, 2026-12-13: a drum track's SFX1 / SFX2 locks are taken there) BD's locked steps'
    values do not come. (The copy's and the overlay's markers no longer carry BD's SFX values: no control for them.)"""
    if not have_gate(e, "dirtytrig"):
        return
    bd, fx, g0, g1 = t_report(e, "dtrig", nosweep(e, e.snap))
    ck("dirtytrig: the sweep was off (no sweep counted in the run) and sfx_missed is 0",
            g1["sweeps"] == g0["sweeps"] and g1["missed"] == 0, (g0, g1))
    full = bd[:8]
    for entry, what in (("sfx_play_det", "the played slot's"),):
        cbd, cfx, c0, c1 = t_report(e, "dtrig-" + entry[4:8], nosweep(e, e.snap) + unpatch(e, e.snap, entry), want_locks=False)
        seq = [v for i, v in enumerate(cbd) if i == 0 or cbd[i - 1] != v]
        print(f"    without {what} marker: BD {' '.join('%04x' % v for v in seq[:10])}")
        ck(f"dirtytrig: (control) without {what} marker the BD sequence is not the full one (3342 440a 1000 1100 twice)",
                seq[:8] != full, " ".join("%04x" % v for v in seq[:10]))


def t_dirtykm(e):
    """A pattern on another kit, stopped, no trig (the lp52 load research's case): A01 -> A02; the new kit's values are
    reported, and within 0.5 s the marks are 0 again and sfx_block runs at the sweeps only, though no track has
    trigged (every track still reads the live kit). Then BD's AMPLITUDE 2 SFX1 (encoder A): the live kit's word is reported in
    the blocks it is written (the sweep off), and the marks go back to 0."""
    if not have_gate(e, "dirtykm"):
        return
    s0, t0 = settled(e)
    kit1 = e.peek(e.snap, ST_PAT + 13101 * 2 + 0x3325, 1)[0]
    s1 = e.run("dkm-switch", 400, [(100, "press", "BANK_A:200M"), (150, "press", "T2")], snap=s0, start=t0, save=True)
    a = gate_state(e, s1)
    act = int.from_bytes(e.peek(s1, 0x800067b8, 4), "big")
    ck(f"dirtykm: A02 is on kit {kit1}, now the active kit; every track still reads the live kit (no trig); "
            "the marks are 0 again 1.2 s after the switch", kit1 != 0 and act == kit1 and a["km"] == 0x1fff and a["gate"] == 0,
            (kit1, act, a))
    s2, rows, got = wrun(e, "dkm-rest", 400, [], TRIG, snap=s1, start=t0 + 400)
    b = gate_state(e, s2)
    blocks, runs = rows[-1][0] - rows[0][0], b["runs"] - a["runs"]
    print(f"    after the switch, stopped, no trig: {blocks} blocks, sfx_block {runs}, marks {b['gate']:#x}, km {b['km']:#x}")
    ck("dirtykm: then sfx_block runs at the sweeps (blocks / 16) and for the port-up resend (under 14 more), no report "
       "after it, sfx_missed 0", -2 <= runs - blocks / 16 <= 14 and not got and b["missed"] == 0, (runs, blocks, len(got), b["missed"]))
    s9, rows9, got9 = wrun(e, "dkm-ctl", 200, [], TRIG, snap=s1, start=t0 + 400, extra=always_slow(e, s1))
    c = gate_state(e, s9)
    ck("dirtykm: (control) the stub's gate forced open: sfx_block every block (a reporter that never gets back to its "
       "fast path after a kit change, as 0.5.2 and a compare-only throttle)", abs((c["runs"] - a["runs"]) - (rows9[-1][0] - rows9[0][0])) <= 3,
       (c["runs"] - a["runs"], rows9[-1][0] - rows9[0][0]))
    live = LIVE_KIT0 + 2531 * kit1 + 1866
    w0 = [int.from_bytes(e.peek(s2, live + 2 * i, 2), "big") for i in (0, 29, 38, 39, 40, 41)]
    wblk, fx, g, vals = _knob(e, "dkm-knob", s2, t0 + 800, nosweep(e, s2), peek=live + 58, ev=KNOB_FX, track=12, word=1, length=1300)
    print(f"    the FX track (reads the live kit: km {g['km']:#x}): the live kit's FX word 29 {vals[0] >> 16:04x} -> {vals[1] >> 16:04x}, "
          f"first written at block {wblk}; FX reports {fx[:4]}; marks {g['gate']:#x}; the six words before {' '.join('%04x' % x for x in w0)}, after "
          f"{' '.join('%04x' % int.from_bytes(e.peek(KNOB_END[0], live + 2 * i, 2), 'big') for i in (0, 29, 38, 39, 40, 41))}")
    ck("dirtykm: the FX track still reads the live kit (its km bit set: no FX trig)", g["km"] >> 12 & 1, hex(g["km"]))
    ck("dirtykm: the knob's value reaches the live kit (the bank drain) and is reported within 4 blocks of that write, "
       "the sweep off; the last report carries the last word; 3.5 s after the turn the marks are 0 again; sfx_missed 0",
       wblk is not None and fx and 0 <= fx[0][0] - wblk <= 4 and fx[-1][1] == vals[1] >> 16 and g["gate"] == 0 and
       g["missed"] == 0, (wblk, fx[:2], fx[-1:], g))

def t_dirtykm2(e):
    """(review M1) A second mark while a track is held starts its hold again. After A01 -> A02 (the FX track reads the
    live kit for good), a FX knob the reporter does not send marks the FX track (held 2 s for the bank drain); shortly
    before that hold ends SEND FX 1's encoder A (FX word 29) is turned: its value reaches the live kit at the next
    drain, after the first hold has run out. The sweep off: it is still reported within 4 blocks of the live kit's write. The sweep on: the same,
    and sfx_missed stays 0. Also 0029's FX 38 (encoder C) with the FX track on the live kit: reported as it is written."""
    if not have_gate(e, "dirtykm2"):
        return
    s0, t0 = settled(e)
    kit1 = e.peek(e.snap, ST_PAT + 13101 * 2 + 0x3325, 1)[0]
    s1 = e.run("dkm2-switch", 400, [(100, "press", "BANK_A:200M"), (150, "press", "T2")], snap=s0, start=t0, save=True)
    live = LIVE_KIT0 + 2531 * kit1 + 1866
    # The bank drain writes the live kit on a 675-block grid (0.45 s) [measured: writes at 601 + 675 k blocks of a run
    # from this snapshot whenever the knob was turned]. Its phase first, from a plain turn; then the two knobs placed
    # so that the second's marks fall in the first hold's last 330 blocks and the next drain 120 or more after it ends.
    end, rows, got = wrun(e, "dkm2-grid", 1000, KNOB_FX, live + 58, snap=s1, start=t0 + 400, extra=nosweep(e, s1))
    b0 = rows[0][0]
    w = next((blk for blk, v, n in rows if v != rows[0][1]), None)
    ck("dirtykm2: (the recipe) a turn of SEND FX 1's A reaches the live kit", w is not None, w)
    if w is None:
        return
    tick = (w - b0) % 675
    while tick < 5400:
        tick += 675
    two = [(220, "press", "FX"), ((tick + 480 - 3000) / 7.5, "turn", ("1:+20", 4, 6)),   # the FX page (DELAY), encoder B: a
           ((tick - 600) / 7.5, "press", "SRC"), ((tick + 150) / 7.5, "turn", ("0:+20", 4, 6))]   # word not reported; then A
    print(f"    the drain's grid: block {(w - b0) % 675} + 675 k; first knob at block {tick + 480 - 3000}, second at {tick + 150}, "
          f"the drains at {tick} (before it) and {tick + 675}; the first hold ends about {tick + 480}..{tick + 555}")
    for name, off in (("off", nosweep(e, s1)), ("on", [])):
        wblk, fx, g, vals = _knob(e, "dkm2-" + name, s1, t0 + 400, off, peek=live + 58, ev=two, track=12, word=1,
                                  length=int((tick + 675 + 900) / 7.5))
        late = fx[0][0] - wblk if fx and wblk is not None else None
        print(f"    the sweep {name}: the live kit's FX word 29 {vals[0] >> 16:04x} -> {vals[1] >> 16:04x}, first written at block "
              f"{wblk}; its reports {fx[:3]}; km {g['km']:#x}, sfx_missed {g['missed']}")
        ck(f"dirtykm2: the sweep {name}: the second knob's value is reported within 4 blocks of the live kit's write, "
           "the last report carries the last word, sfx_missed 0", wblk is not None and fx and 0 <= late <= 4 and
           fx[-1][1] == vals[1] >> 16 and g["km"] >> 12 & 1 and g["missed"] == 0, (wblk, fx[:2], fx[-1:], g))
    wblk, fx, g, vals = _knob(e, "dkm2-fx38", s1, t0 + 400, nosweep(e, s1), peek=live + 76, ev=KNOB_FX38, track=12, word=2, length=900)
    print(f"    0029's FX 38 with the FX track on the live kit: {vals[0] >> 16:04x} -> {vals[1] >> 16:04x}, first written at block {wblk}; reports {fx[:3]}")
    ck("dirtykm2: FX word 38 (0029's writer) with the FX track reading the live kit, the sweep off: reported within 4 "
       "blocks of the live kit's write, the last word last, sfx_missed 0", wblk is not None and fx and
       0 <= fx[0][0] - wblk <= 4 and fx[-1][1] == vals[1] >> 16 and g["missed"] == 0, (wblk, fx[:2], fx[-1:], g))


KNOB_FX38 = [(220, "press", "FX"), (320, "press", "SRC"), (470, "turn", ("2:+20", 4, 20))]


def t_dirtyfx(e):
    """0029's FX 38..41 writer marks the FX track (its own or.l, no stock site): stopped, SEND FX 1's encoder C (FX
    word 38), the sweep off: reported within 4 blocks of the write, sfx_missed 0. Control: the or.l in 0029 replaced
    by nops (found in the snapshot: the one reference to the gate's word inside 0029's write path): no report.
    the core-ar2 port: the trig array's word carries mark_trig's half marks (bit 15, bit 0), which the report leaves out, so the
    last report is compared with the word's bits 14..1; the write path's or.l is the one in mark_trig (fx_write's and
    kit_watch's), the others (sfu_seq_step, sfu_adopt, lock_watch) lie elsewhere."""
    if not have_gate(e, "dirtyfx"):
        return
    s0, t0 = settled(e)
    w38 = TRIG + 84 * 12 + 2 * 38
    wblk, fx, g, vals = _knob(e, "dfx", s0, t0, nosweep(e, s0), peek=w38, ev=KNOB_FX38, track=12, word=2)
    print(f"    FX word 38 {vals[0] >> 16:04x} -> {vals[1] >> 16:04x}, first written at block {wblk}; reports {fx[:4]}; marks {g['gate']:#x}")
    ck("dirtyfx: the first report within 4 blocks of the first write, the last report carries the last word (bits 14..1), "
       "the marks 0 afterwards, sfx_missed 0", wblk is not None and fx and 0 <= fx[0][0] - wblk <= 4 and
       fx[-1][1] == vals[1] >> 16 & 0x7ffe and g["gate"] == 0 and g["missed"] == 0, (wblk, fx[:2], fx[-1:], g))
    r = subprocess.run([os.path.join(U.EMU, "target", "release", "dtpeek"), s0, "find", "%08x" % (gsym(e, "hook_gate") + 8)],
                       cwd=U.EMU, env=dict(os.environ, DTEMU_FW=e.fw), capture_output=True, text=True)
    mt = gsym(e, "mark_trig")
    if mt:   # mark_trig's body: up to the next symbol
        import json
        syms = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"].values()
        lo, hi = mt, min((a for a in syms if isinstance(a, int) and a > mt), default=mt + 0x60)
    else:
        lo, hi = gsym(e, "sfu_s_write"), gsym(e, "sfu_f_write") + 0x300
    hits = [int(x, 16) for x in re.findall(r"^([0-9a-f]{8})$", r.stdout, re.M) if lo <= int(x, 16) < hi]
    ok = len(hits) == 1 and e.peek(s0, hits[0] - 2, 2)[1] == 0xb9 and e.peek(s0, hits[0] - 2, 1)[0] & 0xf1 == 0x81
    ck("dirtyfx: (control) one or.l Dn into the gate's word in 0029's write path", ok, [hex(h) for h in hits])
    if ok:
        wblk, fx, g, vals = _knob(e, "dfx-ctl", s0, t0, nosweep(e, s0) + pokes(e, s0, {hits[0] - 2: bytes.fromhex("4e714e714e71")}),
                                  peek=w38, ev=KNOB_FX38, track=12, word=2)
        ck("dirtyfx: (control) without that or.l and without the sweep the same turn is written but not reported",
           wblk is not None and not fx, (wblk, fx[:3]))


def t_dirtycore(e):
    """The dirty gate sees core-ar2's writers of FX words 38..41 (the core-ar2 port: the 8 Send FX fields are core's lockable kit
    fields, 0029 design.md). lockbase's set-up (FX step 1 locks P2 = sc_fx38h 21, P3 = sc_fx38l 11, P4 = sc_fx39h 31; the
    kit's words 38 / 39 1100 / 2200; a trig on steps 1 and 9), the sweep off, so only a marked track is compared.
    (1) A lock set by core: PLAY through step 9 (no locks: the kit's words reported, 1100 2200) and step 1 again
    (its locks reported, 2122 / 31), then STOP. (2) A core page knob: P2 turned with no trig held (0029's fx_write,
    core_store_set): word 38's hi half reported as the kit's, its lo half keeps P3's lock. (3) PLAY again: step 1's trig
    reports its locks again. Each after the run's lead (the port-up's full report already holds step 1's locks: core
    keeps the trig's locks from the boot's seed, so the first PLAY itself changes nothing to report)."""
    if not have_gate(e, "dirtycore"):
        return
    codes = fx_codes(e)
    rows = [("sc_fx38h", {0: 0x21}), ("sc_fx38l", {0: 0x11}), ("sc_fx39h", {0: 0x31})]
    ed = {ST_KIT + 0x816: bytes.fromhex("1100220033004400"),
          B0 + 0x2091 + 66 * FREE_SLOT: b"".join(lockslot(codes.get(f, 0xff), 12, st) for f, st in rows)}
    ed.update(trig_bits(e, e.snap, 12, [0, 8]))
    s, c = poke_boot(e, "dcore", ed)
    w38 = TRIG + 84 * 12 + 2 * 38
    # 120 BPM: a step is 25 M; from PLAY at 300 step 9 is at about 500, step 1 again at about 700
    ev = [(50, "press", "FX"), (150, "press", "SRC"), (300, "press", "PLAY"), (760, "press", "STOP"),
          (900, "turn", ("2:+10", 5, 10)), (1200, "press", "PLAY"), (1260, "press", "STOP")]
    s1, rws, got = wrun(e, "dcore", 1500, ev, w38, snap=s, start=4400, card=c, extra=nosweep(e, s))
    fx = [(blk, ws[2], ws[3]) for blk, tr, ws in got if tr == 12 and ws and len(ws) >= 6]
    kit38 = int.from_bytes(e.peek(s1, LIVE_KIT0 + 1942, 2), "big")
    blk = {k: rws[0][0] + int(t * 7.5) for k, t in (("turn", 900), ("play2", 1200))}
    first = [(a, b) for w, a, b in fx if w < blk["turn"]]
    knob = [(a, b) for w, a, b in fx if blk["turn"] <= w < blk["play2"]]
    again = [(a, b) for w, a, b in fx if w >= blk["play2"]]
    show = lambda x: [("%04x %04x" % v) for v in x[-3:]]   # noqa: E731
    print(f"    reports of track 12: playing {show(first)}; after the P2 turn {show(knob)}; after PLAY again "
          f"{show(again)}; the kit's word 38 {kit38:04x}; the gate at the end {gate_state(e, s1)}")
    ck("dirtycore: locks set by core (the sweep off): step 9 reported without them (1100 2200), step 1 again with them "
       "(2122, 31)", len(first) >= 2 and first[-2] == (0x1100, 0x2200) and first[-1][0] == 0x2122 and
       first[-1][1] >> 8 == 0x31, show(first))
    ck("dirtycore: a core page knob (P2, no trig held, the sweep off): word 38's hi half reported as the kit's, lo keeps "
       "P3's lock (11)", bool(knob) and kit38 >> 8 != 0x11 and knob[-1][0] >> 8 == kit38 >> 8 and
       knob[-1][0] >> 1 & 0x7f == 0x11, f"{show(knob)} kit {kit38:04x}")
    ck("dirtycore: PLAY again (the sweep off): step 1's trig reports its locks again (word 38 2122, word 39 hi 31)",
       bool(again) and again[-1][0] == 0x2122 and again[-1][1] >> 8 == 0x31, show(again))
    g = gate_state(e, s1)
    ck("dirtycore: sfx_missed 0 at the end, from the cold boot on (the boot's own lock changes were marked as well)",
       g["missed"] == 0, g)


def _dcore_set_up(e, name):
    """dirtycore's project (FX step 1 locks P2 = sc_fx38h 21, P3 = sc_fx38l 11, P4 = sc_fx39h 31; the kit's words 38 / 39
    1100 / 2200; FX trigs on steps 1 and 9), cold booted: (snapshot, card)"""
    codes = fx_codes(e)
    rows = [("sc_fx38h", {0: 0x21}), ("sc_fx38l", {0: 0x11}), ("sc_fx39h", {0: 0x31})]
    ed = {ST_KIT + 0x816: bytes.fromhex("1100220033004400"),
          B0 + 0x2091 + 66 * FREE_SLOT: b"".join(lockslot(codes.get(f, 0xff), 12, st) for f, st in rows)}
    ed.update(trig_bits(e, e.snap, 12, [0, 8]))
    return poke_boot(e, name, ed)


def t_dirtystop(e):
    """(review 2026-12-04 M2) core's playing-trig locks change while stopped with no trig and no stock writer (as
    core_rows_now_reset at a load / CREATE NEW / a stopped kit change, or core_rows_trig from the clock): after PLAY / STOP
    left FX step 1's locks in force (word 38 2122), sc_fx38h's entry of core_lock_now is cleared by a poke, the sweep on.
    At 8 phases 1.3 M apart (against the 16-block sweep, 2.1 M, and 0029's 20 Hz UI tick, 10 M) the change is reported
    (word 38 1122: the kit's hi half, P3's lo lock) and sfx_missed does not move: a marker found it, not the sweep."""
    if not have_gate(e, "dirtystop"):
        return
    s, c = _dcore_set_up(e, "dstop")
    ev = [(50, "press", "FX"), (150, "press", "SRC"), (300, "press", "PLAY"), (760, "press", "STOP")]
    s1 = e.run("dstop-play", 1100, ev, snap=s, start=4400, card=c, save=True, extra=["--every", "5M"],
               env={"DTBOOT_PEEK": "8000e5b0"})
    fx = [(ws[2], ws[3]) for w, tr_, ws in sendfx_rx(e, "dstop-play") if tr_ == 12 and ws and len(ws) >= 6 and w is not None]
    ck("dirtystop: (the recipe) after PLAY / STOP the host holds FX step 1's locks (word 38 2122, word 39 hi 31)",
       fx and fx[-1][0] == 0x2122 and fx[-1][1] >> 8 == 0x31, [("%04x %04x" % v) for v in fx[-2:]])
    import json
    sy = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]
    code = e.peek(s1, next(v for k, v in sy.items() if k.endswith(":sfu_codes")), 1)[0]   # sc_fx38h's lock code
    now = sy["core:core_lock_now"] + 2 * (12 * 86 + code - 42)   # core_lock_now[13][86] (rows.c: codes 42..127), + 1
    v0 = int.from_bytes(e.peek(s1, now, 2), "big")
    ck("dirtystop: (the recipe) core_lock_now holds sc_fx38h's lock 21 (+ 1) for the FX track", v0 == 0x22, hex(v0))
    t1, res = 4400 + 1100, []
    for i in range(8):
        sn, cn = s1, t1
        if i:
            lead = round(1.3 * i, 2)
            sn = e.run(f"dstop-lead{i}", lead, snap=s1, start=t1, card=c, save=True)
            cn = t1 + lead
        g0 = gate_state(e, sn)
        name = f"dstop-poke{i}"
        s2 = e.run(name, 400, [], snap=sn, start=cn, card=c, save=True, extra=["--every", "5M"] + pokes(e, sn, {now: b"\0\0"}),
                   env={"DTBOOT_PEEK": "8000e5b0"})
        g2 = gate_state(e, s2)
        sh = e.peek(s2, gsym(e, "sfx_st") + 24, 12)
        res.append((i, g2["missed"] - g0["missed"], sh[4:6].hex()))
    print("    the change at 8 phases: (phase, sfx_missed added, word 38 as last sent) " + str(res))
    ck("dirtystop: core's lock dropped while stopped, 8 phases against the sweep: each sent (word 38 hi 11, lo 11: "
       "1122) and none adds to sfx_missed", all(m == 0 and w == "1111" for i, m, w in res), res)


def _pool_bd(at):
    """BD's SFX1 (sound word 0) turned up, then BD's sound stored to the project's sound pool, entry 1 (SOUND MANAGER,
    as `us tagpool`): (events, the time they end)"""
    ev = [(at, "press", "BD"), (at + 50, "press", "AMP"), (at + 100, "press", "AMP"), (at + 250, "turn", ("0:+20", 5, 20))]
    sm, t = U.sound_manager(at + 450, True, load=False)
    return ev + sm, t + 100


def _rs(e, name, s0, t0, ev, length, extra, peek=TRIG + 84 * 2):
    """a run watching a long (default RS's word 0 in the trig array): (the blocks it changed [(block, long)], RS's
    reports, the gate at the end, BD's word 0 at the end)"""
    s1, rows, got = wrun(e, name, length, ev, peek, snap=s0, start=t0, extra=extra)
    ch = [(blk, v) for (blk, v, n), (_, pv, _) in zip(rows[1:], rows) if v != pv and blk > rows[0][0] + LEAD]
    return ch, [(blk, ws[0]) for blk, tr, ws in got if tr == 2], gate_state(e, s1), int.from_bytes(e.peek(s1, TRIG, 2), "big")


def in_time(ch, rs):
    """the changes ch [(block, ...)] with an RS report within 4 blocks after them, and those without"""
    ok = [c for c in ch if any(0 <= r[0] - c[0] <= 4 for r in rs)]
    return ok, [c for c in ch if c not in ok]


RS_SND = LIVE_KIT0 + 0x2a + 152 * 2 + 0x6d   # kit 0's RS live sound: its SFX1 / SFX2 field bytes (+0x6d, +0x6e)


def t_dirtysnd(e):
    """A sound-lock step: BD's sound, its SFX1 turned up, stored to the sound pool; RS's step 1 locked to that pool
    sound (GRID REC, T1 held, LEVEL / DATA), a plain trig on step 9; PLAY, the sweep off: RS reports BD's SFX1 / SFX2
    (the pool sound's) at step 1 and its own again at step 9, each within 4 blocks of the trig that plays it (core's
    sound item of RS, core_trig_items[2], changing); sfx_missed 0. Since sidecar-mods#29 the values are the fields of
    the sound the trig plays (core_track_sound) and the trig loop's played-slot marker (sfx_play_det) marks RS. Control:
    that marker and the block copy's out: a step's change is not reported in time (the locked step still can be: the
    p-lock overlay's marker marks RS too; the plain step's is not)."""
    if not have_gate(e, "dirtysnd"):
        return
    s0, t0 = settled(e)
    ev, t = _pool_bd(220)
    ev += [(t, "press", "RS"), (t + 200, "press", "RECORD"), (t + 400, "press", "T1:400M"), (t + 900, "press", "T9"),
           (t + 1000, "press", "RECORD"), (t + 1200, "press", "PLAY")]
    nudge = ["--nudge", f"8:1@{t0 + t + 460}Mx4/40M"]   # LEVEL / DATA while T1 is held: the lock list, to pool entry 1
    import json
    item = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]["core:core_trig_items"] + 4 * 2
    ch, rs, g, bd = _rs(e, "dsnd", s0, t0, ev, t + 1200 + 900, nosweep(e, s0) + nudge, peek=item)
    bd &= 0x7ffe   # (BD's trig-array word 0: its SFX values with 0029's base-edit marks)
    vals = [v for i, (_, v) in enumerate(rs) if i == 0 or rs[i - 1][1] != v]
    ok, late = in_time(ch, rs)
    print(f"    BD's SFX {bd:04x}; RS's sound item {[(b, '%x' % v) for b, v in ch[:6]]}; RS's reports {rs[:6]}; "
          f"sfx_missed {g['missed']}")
    ck("dirtysnd: RS reports BD's SFX1 / SFX2 (the pool sound's) and its own again while playing, the sweep off; "
       "sfx_missed 0", bd != 0 and bd in vals and any(v != bd for v in vals[vals.index(bd) + 1:]) and g["missed"] == 0,
       (hex(bd), vals[:6], g["missed"]))
    ck("dirtysnd: every change of RS's sound item (its trigs, step 1's pool sound and step 9's own) is reported within "
       "4 blocks", len(ch) >= 2 and not late, (ch[:4], rs[:4]))
    ch, rs, g, _ = _rs(e, "dsnd-ctl", s0, t0, ev, t + 1200 + 900, nosweep(e, s0) + nudge + unpatch(e, s0, "sfx_copy_det") +
                       unpatch(e, s0, "sfx_play_det"), peek=item)
    ok, late = in_time(ch, rs)
    ck("dirtysnd: (control) without the played slot's and the block copy's markers and without the sweep a step's "
       "change is not reported in time", ch and late, (ch[:3], rs[:3]))


def t_dirtyload(e):
    """A sound load (SOUND MANAGER's LOAD TO TRACK): BD's sound, its SFX1 turned up, stored to the sound pool, then
    loaded onto RS, stopped, the sweep off: RS reports BD's SFX1 / SFX2 within 4 blocks of the load changing RS's
    fields (0029's tick sees it, snd_watch, and marks RS), and the last report is BD's; sfx_missed 0. Control: 0029's
    marks out (sfu_nomark): not reported in time (only at RS's next trig, its pad)."""
    if not have_gate(e, "dirtyload"):
        return
    s0, t0 = settled(e)
    ev, t = _pool_bd(220)
    ld, t2 = U.sound_manager(t + 300, True, load=True)
    ev += [(t + 150, "press", "RS")] + ld + [(t2 + 150, "press", "RS")]
    ch, rs, g, bd = _rs(e, "dload", s0, t0, ev, t2 + 500, nosweep(e, s0), peek=RS_SND)
    bd &= 0x7ffe
    print(f"    BD's SFX {bd:04x}; RS's field bytes {[(b, '%08x' % v) for b, v in ch[:4]]}; RS's reports {rs[:4]}; "
          f"sfx_missed {g['missed']}")
    ck("dirtyload: RS's fields changed with the load and the first change is reported within 4 blocks; the last report "
       "is BD's SFX1 / SFX2 (the loaded sound's), the sweep off; sfx_missed 0",
       bd != 0 and ch and rs and in_time(ch[:1], rs)[0] and rs[-1][1] == bd and g["missed"] == 0,
       (hex(bd), ch[:2], rs[:3], g["missed"]))
    if not have_nomark(e, "dirtyload"):
        return
    ch, rs, g, _ = _rs(e, "dload-ctl", s0, t0, ev, t2 + 500, nosweep(e, s0) + nomark(e, s0), peek=RS_SND)
    ck("dirtyload: (control) without 0029's marks and without the sweep the load's change is not reported in time",
       ch and not in_time(ch[:1], rs)[0], (ch[:2], rs[:3]))


# ---- quiet: no Sidecar host, no sysex (0.5.3; 0026 design.md "quiet") --------------------------------------------------
# A USB host that reads the Rytm's MIDI and never answers (an Overbridge computer): after the link-up window (the hellos,
# then QUIET_TICKS from the port-up) the mods send nothing and 0025's loop stops; a host message wakes them all again.
PORT_ST = 0x413db254         # the USB port's state word (1: configured)
PADS = ["BD", "SD", "RS", "CP", "BT", "LT", "MT", "HT", "CH", "OH", "CY", "CB"]
KEEPALIVE = bytes.fromhex("f07d52543c01f7")   # 3C 1: the plainest valid host message
_busy = {}


def busy(e, fw=None):
    """A busy 12-track project, cold booted on a copy of the base card: every track 4-5 trigs (grid record), the AMP
    page's DEL and REV sends up on every track, a two-knob p-lock on step 1 of every track, PLAY. -> (snapshot, clock,
    card). Cached per firmware (the stock image's is the cost reference)."""
    key = fw or "mods"
    if key in _busy:
        return _busy[key]
    ev, t = [(4500, "press", "RECORD")], 4540
    for i, p in enumerate(PADS):
        ev.append((t, "press", p)); t += 40
        for n in sorted({1 + (i % 4), 5 + (i % 3), 9, 13 - (i % 2) * 2, 3 + 4 * (i % 2) + 2 * (i % 3)}):
            ev.append((t, "press", f"T{n}")); t += 30
        t += 20
    ev.append((t, "press", "RECORD")); t += 40
    ev.append((t, "press", "AMP")); t += 40
    for p in PADS:
        ev += [(t, "press", p), (t + 40, "turn", ("4:+40", 3, 8)), (t + 100, "turn", ("5:+40", 3, 8))]; t += 160
    for p in PADS:
        ev += [(t, "press", p), (t + 40, "press", "T1:90"), (t + 60, "turn", ("0:+25", 3, 10)),
               (t + 90, "turn", ("2:-25", 3, 10))]; t += 170
    ev.append((t, "press", "PLAY"))
    name = f"busy-{'stock' if fw else 'mods'}"
    c = U.card_copy(e, name)
    s = e.run(name, t + 500, DIALOGS + ev, cold=True, card=c, fw=fw, save=True)
    _busy[key] = (s, t + 500, c)
    return _busy[key]


def timed(e, run):
    """A run's Rytm sysex as (clock M of the status line it was counted by, message): the status lines' usb_midi_out
    counts (DTBOOT_PEEK set, --every 200M)."""
    marks, clock = [], None
    for line in e.log.splitlines():
        m = re.match(r"^\s*(\d+)M pc=", line)
        if m:
            clock = int(m.group(1))
        m = re.search(r"usb_midi_out=(\d+)", line)
        if m and clock is not None:
            marks.append((clock, int(m.group(1))))
    dump = open(os.path.join(e.tmp, f"{run}.usb"), "rb").read()
    out, pos = [], 0
    for msg in U.sysex(dump):
        pos = dump.index(msg, pos) + len(msg)
        out.append((next((ck for ck, n in marks if n >= pos), 1 << 40), msg))
    return out


def executed(e):
    return int(re.search(r"\d+ instructions \((\d+) executed", e.log).group(1))


def ours(rows, frm, to=1 << 40):
    """The mods' messages (F0 7D 52 54 ..) counted in [frm, to)."""
    return [m for w, m in rows if frm <= w < to and m[:4] == b"\xf0\x7d\x52\x54"]


def cmds(msgs):
    out = {}
    for m in msgs:
        out[m[4]] = out.get(m[4], 0) + 1
    return " ".join(f"{k:02x}:{v}" for k, v in sorted(out.items())) or "none"


def qrun(e, name, length, s, clock, card, events=(), fw=None, extra=(), every=200, count=()):
    # A run from a snapshot whose link is up starts with the emulator's host attaching again: the port is down for
    # under 1 M (5 ms) [measured], which 0026's 50 ms tick sees or not by the phase of the snapshot; unseen, there is
    # no new link, no hello and no quiet to test. So the host is gone for 0.3 s at the run's start (a replug), in
    # every run (dtboot takes several --usb-host-gone: quietback takes the host away again later).
    extra = list(extra) + ["--usb-host-gone", f"{clock + 2}M:{clock + 62}M"]
    e.run(name, length, events, snap=s, start=clock, card=card, fw=fw, env={"DTBOOT_PEEK": f"{PORT_ST:x}"}, count=count,
          extra=["--every", f"{every}M"] + extra, host=False)   # (a host that speaks only in the events)
    return timed(e, name)


def inputs(at, n):
    """n seconds of a player from `at`: a pad (the track) and a turn of a send every 2.5 s."""
    ev = []
    for k in range(int(n / 2.5)):
        t = at + 500 * k
        ev += [(t, "press", PADS[k % 12]), (t + 100, "turn", ("4:+2" if k % 2 else "5:-2", 2, 6))]
    return ev


def t_quiet(e):
    """(0.5.3) The busy project, a USB host that reads and never answers, a player's pads and turns: from 15 s after the
    link came up over 30 s no sysex from the mods (0.5.2: ~450, SENDFX 13/s and 19 ASK 2.2/s), and the mods' executed
    instructions over that span at most 0.8 M/s above stock 1.74's (0.5.2: +2.48 M/s, mostly 0025's per-block loop).
    The hellos still go in the window."""
    s, clock, c = busy(e)
    ss, sclock, sc = busy(e, fw=STOCK)
    ev = inputs(1000, 40)
    ex = {}
    spa = U.sym("sp_sounds")   # 0021's slot-prints scan: 129 calls a scan (128 kits and the pool)
    for fw, (a, k, cc) in ((None, (s, clock, c)), (STOCK, (ss, sclock, sc))):
        tag = "stock" if fw else "mods"
        cnt = () if fw else (spa,)
        qrun(e, f"quiet-{tag}15", 3000, a, k, cc, ev, fw=fw, count=cnt)
        x15, sp15 = executed(e), e.counts.get(spa, 0)
        rows = qrun(e, f"quiet-{tag}45", 9000, a, k, cc, ev, fw=fw, count=cnt)
        ex[tag] = (executed(e) - x15) / 30e6
        if fw is None:
            scans = (e.counts.get(spa, 0) - sp15) / 129
        if fw is None:
            late, early = ours(rows, k + 3000), ours(rows, 0, k + 3000)
    U.check("quiet: the link-up window has the hellos (35 x 3)", sum(1 for m in early if m[4] == 0x35) == 3, cmds(early))
    beacon = [m for m in late if m[4] == 0x35]
    U.check("quiet: 15 .. 45 s after the link came up: no sysex from the mods but the beacon hello (35, at most 1)",
            len(late) == len(beacon) <= 1, f"{len(late)}: {cmds(late)}")
    U.check("quiet: 0021's slot-prints scan as with no host in the quiet: once a second (15 .. 45 s: at most 35 scans)",
            scans <= 35, f"{scans:.0f} scans")
    d = ex["mods"] - ex["stock"]
    U.check("quiet: the mods' executed instructions 15 .. 45 s at most 0.8 M/s above stock's", d <= 0.8,
            f"mods {ex['mods']:.3f} M/s, stock {ex['stock']:.3f} M/s, delta {d:+.3f}")


def sendfx_by_track(msgs):
    out = []
    for m in msgs:
        r = P.parse(m)
        if r and r[0] == P.SENDFX:
            d = P.decode_sendfx(r[1])
            out.append((d["track"], tuple(d["words"])))
    return out


def woke(name, rows, at, to, every=None):
    """The checks after a host spoke at `at` (quiet before): a hello within 1 s, then SENDFX for all 13 tracks within
    2 s (each first report equal to the track's last of the run: complete and current, nothing stale from the quiet),
    19 ASK, 45 and 2D. every (the run's status-line spacing, M; small): all 13 tracks within two lines (<= 40 ms at 4M)
    of the first SENDFX after it: owed at the wake (the dirty gate's resend bits, set by 0025 itself and by 0026's wake hello), 4 a block."""
    at += 1   # (a status line's clock counts what came before it: at's own line is still the quiet's)
    after = ours(rows, at, to)
    if every:
        fx = [(w, m) for w, m in rows if at <= w < to and m[:4] == b"\xf0\x7d\x52\x54" and sendfx_by_track([m])]
        t0 = fx[0][0] if fx else None
        burst = {sendfx_by_track([m])[0][0] for w, m in fx if w <= t0 + 2 * every} if fx else set()
        U.check(f"{name}: all 13 tracks' SENDFX within {2 * every * 5} ms of the first after the wake (all owed at once)",
                len(burst) == 13, f"first at {t0}M: {len(burst)} tracks {sorted(burst)}")
    first, last = {}, {}
    for tr, w in sendfx_by_track(ours(rows, at, at + 400)):
        first.setdefault(tr, w)
    for tr, w in sendfx_by_track(after):
        last[tr] = w
    U.check(f"{name}: a hello (35) within 1 s of the host's message", any(m[4] == 0x35 for m in ours(rows, at, at + 200)),
            cmds(ours(rows, at, at + 200)))
    U.check(f"{name}: SENDFX for all 13 tracks within 2 s, each first report the track's current value",
            sorted(first) == list(range(13)) and all(first[t] == last[t] for t in first),
            f"tracks {sorted(first)}; differ: {[t for t in first if first[t] != last.get(t)]}")
    for c, what in ((0x19, "19 ASK"), (0x45, "45 (the arpeggiator codes)"), (0x2d, "2D reports")):
        U.check(f"{name}: {what} after it", any(m[4] == c for m in after), cmds(after))
    return first


def t_quietwake(e):
    """(0.5.3) The busy project, the host silent for 20 s (quiet from the window's end; BD's SFX1 turned at 17 s),
    then one keepalive (3C 1, a Sidecar speaking): a hello, every track's SENDFX at once with its current value (BD the
    turned one, not the one of before the quiet), 19 ASK, 45, 2D; from then on the dirty gate: a track is reported when
    its value changes and not otherwise (to 40 s). The combination of 0.5.3's two parts: quiet keeps 0025 off, the
    host's first message brings the full report once, then gating."""
    s, clock, c = busy(e)
    ev = [(3400, "press", "BD"), (3450, "press", "AMP"), (3600, "turn", ("0:+20", 5, 20)),
          (4000, "usb", KEEPALIVE),   # busy() left AMPLITUDE 1 up: AMP once is page 2, knob A SFX1 (BD's sound index 0)
          (5000, "turn", ("0:-20", 3, 20))]   # and 5 s after the wake the same knob again: a change under the dirty gate
    rows = qrun(e, "quietwake", 8000, s, clock, c, ev, every=4)
    quiet = ours(rows, clock + 3000, clock + 4000)
    U.check("quietwake: 15 .. 20 s, before the host speaks: no sysex", not quiet, f"{len(quiet)}: {cmds(quiet)}")
    bd_before = [w for tr, w in sendfx_by_track(ours(rows, 0, clock + 3000)) if tr == 0]
    first = woke("quietwake", rows, clock + 4000, clock + 5000, every=4)   # (to the second turn)
    U.check("quietwake: BD's first report after it is the value turned in the quiet (not the last one sent before)",
            0 in first and bool(bd_before) and first[0] != bd_before[-1],
            f"before {fmt(bd_before[-1]) if bd_before else '-'}, after {fmt(first[0]) if 0 in first else '-'}")
    # a change after the wake is still reported (review: the wake's full report alone would also pass with the reporter
    # stuck off): BD's SFX1 turned again at 25 s
    bd_late = [w for tr, w in sendfx_by_track(ours(rows, clock + 5001, clock + 5400)) if tr == 0]
    U.check("quietwake: BD's SFX1 turned 5 s after the wake: a new BD report within 2 s, another value than the wake's",
            bool(bd_late) and 0 in first and bd_late[-1] != first[0],
            f"wake {fmt(first[0]) if 0 in first else '-'}, after the turn {[fmt(w) for w in bd_late[:3]]}")
    if gsym(e, "sfx_st") and have_nomark(e, "quietwake"):   # control: every mark of BD's SFX1 out, the sweep off: that
        # turn is not reported. Since sidecar-mods#29: 0029's own marks (sfu_nomark) and, BD playing, the played slot's
        # and the block copy's markers (BD's next trig reports its new SFX1, the owner's rc1 timing) besides the knob
        # writer's
        rc = qrun(e, "quietwake-ctl", 5400, s, clock, c, ev, every=4,
                  extra=nosweep(e, s) + unpatch(e, s, "sfx_knob_det") + nomark(e, s) + unpatch(e, s, "sfx_play_det") +
                  unpatch(e, s, "sfx_copy_det"))
        ctl = [w for tr, w in sendfx_by_track(ours(rc, clock + 5001, clock + 5400)) if tr == 0]
        woke_c = {tr for tr, w in sendfx_by_track(ours(rc, clock + 4001, clock + 4400))}
        U.check("quietwake: (control) without the knob writer's, 0029's, the played slot's and the block copy's marks and the sweep the wake's full report still "
                "comes (13 tracks) but the later turn is not reported", len(woke_c) == 13 and not ctl,
                f"{len(woke_c)} tracks at the wake; after the turn {[fmt(w) for w in ctl[:3]]}")
    # the dirty gate after the wake's full report: a track is reported when its value changes (the playing project's
    # locked steps), never again with the value it was last reported with (no round robin)
    cur, again, n = dict(first), [], 0
    for tr, w in sendfx_by_track(ours(rows, clock + 4400, clock + 8000)):
        n += 1
        if cur.get(tr) == w:
            again.append(tr)
        cur[tr] = w
    U.check("quietwake: after the wake's full report (22 .. 40 s) a track is reported only when it changes: none repeats its track's "
            "last value (0.5.2's round robin: 13 repeats a second)", not again, f"{n} reports, repeats on {sorted(set(again))}")


def t_quietback(e):
    """(0.5.3) A Sidecar speaks at 1 s (3C 1): SENDFX flows (changes) up to 20 s; the host goes (VBUS off 20 .. 22 s)
    and comes back silent: the hellos again, then quiet (35 .. 45 s: no sysex); it speaks again at 45 s: the hello and
    every report as in quietwake, to 60 s."""
    s, clock, c = busy(e)
    ev = [(200, "usb", KEEPALIVE), (9000, "usb", KEEPALIVE)]
    rows = qrun(e, "quietback", 12000, s, clock, c, ev, extra=["--usb-host-gone", f"{clock + 4000}M:{clock + 4400}M"], every=4)
    up = sendfx_by_track(ours(rows, clock, clock + 4000))
    U.check("quietback: a Sidecar host (spoke at 1 s): every track's SENDFX in the first 20 s (the port-up's full report; "
            "no round robin since the dirty gate)", len({t for t, _ in up}) == 13, str(sorted({t for t, _ in up})))
    back = ours(rows, clock + 4400, clock + 6000)
    U.check("quietback: the host back at 22 s: the port-up hellos (35 x 3)", sum(1 for m in back if m[4] == 0x35) == 3,
            cmds(back))
    quiet = ours(rows, clock + 7000, clock + 9000)
    U.check("quietback: back and silent, 35 .. 45 s: no sysex", not quiet, f"{len(quiet)}: {cmds(quiet)}")
    woke("quietback", rows, clock + 9000, clock + 12000, every=4)


def t_quietlate(e):
    """(0.5.3 fix round 1) A Sidecar that missed the link-up window (a 0.5.2 Pi whose engine came up late: it says
    nothing in the first 10 s and only answers hellos, with 3C 1): while quiet the Rytm sends one hello every 30 s (the
    beacon) and nothing else, 2 x 11 B a minute to a computer; the Pi answers the first beacon (100 ms later, as a Pi
    does) and everything wakes as in quietwake. Run a: silent 75 s (the beacons); run b: the answer, to 10 s after it."""
    s, clock, c = busy(e)
    rows = qrun(e, "quietlate-a", 15000, s, clock, c, every=4)
    late = ours(rows, clock + 3000, clock + 15000)
    beacons = [w for w, m in rows if clock + 3000 <= w < clock + 15000 and m[:5] == b"\xf0\x7d\x52\x54\x35"]
    U.check("quietlate: 15 .. 75 s silent: only beacon hellos (35), 2 (one every 30 s: the first within 31 s of the quiet's start)",
            len(late) == len(beacons) == 2 and beacons[0] <= clock + 2000 + 6200 and 5800 <= beacons[1] - beacons[0] <= 6200,
            f"{len(late)}: {cmds(late)}; beacons at {[round((w - clock) / 200, 2) for w in beacons]} s")
    if not beacons:
        U.check("quietlate: the Pi answers the first beacon: everything wakes", False, "no beacon")
        return
    at = beacons[0] + 20 - clock
    rows = qrun(e, "quietlate-b", at + 2000, s, clock, c, [(at, "usb", KEEPALIVE)], every=4)
    woke("quietlate", rows, clock + at, clock + at + 2000, every=4)


PERF_LIST, SCENE_LIST, KIT_SCENE = 1950, 2190, 0x97e   # a live kit's lists (48 x {value 8.8, track, code, pad}), the active scene


def sp_codes(e):
    """The lock codes of the 10 Sidecar fields the reporter sends: FX P2..P5 halves (sc_fx38h ..) and SFX1 / SFX2."""
    import json
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    lk = (m.get("elek") or {}).get("store") or {}
    want = set(FX_FIELDS) | {"sc_sfx1", "sc_sfx2"}
    return {c["sym"]: c["code"] for c in lk.get("codes", []) if c.get("mod") == "rytm-sidecar" and c.get("sym") in want}


def sp_entries(e, snap, which, ents):
    """Edits putting entries [(value 8.8, track, code, pad)] into free places (pad byte above 11) of the active live
    kit's list `which`: {addr: bytes}"""
    k = int.from_bytes(e.peek(snap, 0x800067b8, 4), "big")
    a = LIVE_KIT0 + 2531 * k + which
    b = e.peek(snap, a, 48 * 5)
    free = [i for i in range(48) if b[5 * i + 4] > 11]
    assert len(free) >= len(ents), free
    return {a + 5 * i: bytes([v >> 8 & 0xff, v & 0xff, t, c, p]) for i, (v, t, c, p) in zip(free, ents)}


def sp_last(got, frm, to, track):
    """the last words of `track` among reports [(block, track, words)] with frm <= block < to (None: none)"""
    r = [ws for b, t, ws in got if t == track and frm <= b < to]
    return r[-1] if r else None


def sp_all(e, name, rows):
    """every 0x20 report of wrun's run `name`, the port-up resend's included: [(block, track, words)]"""
    dump = open(os.path.join(e.tmp, f"{name}.usb"), "rb").read()
    got, pos = [], 0
    for msg in U.sysex(dump):
        pos = dump.index(msg, pos) + len(msg)
        r = P.parse(msg)
        if not r or r[0] != P.SENDFX:
            continue
        d = P.decode_sendfx(r[1])
        got.append((next((b for b, _, n in rows if n >= pos), 1 << 30), d["track"], d["words"]))
    return got


def t_scenepf(e):
    """(#71 option B) Scene locks on the Sidecar's fields reach the host; performance depths do not play. Entries poked into the
    active kit's lists: scene 6 (pad LT) locks BD's SFX1 0x2a and SFX2 0x33, FX P2 (sc_fx38h) 0x15 and sc_fx40l 0x64;
    performance 1 (macro 1, on the QUICK PERF pot in the base) gives BD's SFX1 +32 (0x2000), SFX2 2 x +126 (clamped at
    127), FX sc_fx39h -95 (clamped at 0) and sc_fx41l +16; the FX words 38..41 are 0x4040 (halves 0x40 / 0x20) in the
    trig array and the kit. (1) SCNE + LT (scene 6 on): the scene's values reported in place of the base; LT again
    (off): the base again. (2) the pot to 255 (the macro's amount 0x7f00) and back to 0: the base throughout (option 2:
    a performance's depth on these fields does not play; 0029 refuses such entries, these are poked in past it).
    Each also with the sweep off (the change marks the tracks, not the 16-block sweep); sfx_missed 0. On rc3 the lists
    are never reported: only the base."""
    if not have_gate(e, "scenepf"):
        return
    codes = sp_codes(e)
    if len(codes) != 10:
        ck("scenepf: the build has the 10 Sidecar fields' lock codes", False, codes)
        return
    s0, t0 = settled(e)
    sc = [(0x2a00, 0, codes["sc_sfx1"], 5), (0x3300, 0, codes["sc_sfx2"], 5), (0x1500, 12, codes["sc_fx38h"], 5),
          (0x6400, 12, codes["sc_fx40l"], 5)]
    pf = [(0x2000, 0, codes["sc_sfx1"], 0), (0x7f00, 0, codes["sc_sfx2"], 0), (0x7f00, 0, codes["sc_sfx2"], 0),
          (0xa000, 12, codes["sc_fx39h"], 0), (0x1000, 12, codes["sc_fx41l"], 0)]
    k = int.from_bytes(e.peek(s0, 0x800067b8, 4), "big")
    fxw = {TRIG + 84 * 12 + 2 * 38: bytes.fromhex("40404040" * 2), LIVE_KIT0 + 2531 * k + 1866 + 2 * 38: bytes.fromhex("40404040" * 2)}
    for sweep in (True, False):
        tag = "" if sweep else "-nosw"
        # (1) the scene
        ev = [(250, "press", "SCNE"), (330, "press", "LT"), (600, "press", "LT"), (700, "press", "SCNE")]
        s1, rows, got = wrun(e, "scenepf-scene" + tag, 900, ev, TRIG, snap=s0, start=t0,
                             extra=pokes(e, s0, {**fxw, **sp_entries(e, s0, SCENE_LIST, sc)}) + ([] if sweep else nosweep(e, s0)))
        blk = lambda t: rows[0][0] + int(t * 7.5)   # noqa: E731  (the run's M -> its audio block)
        allr = sp_all(e, "scenepf-scene" + tag, rows)
        base_bd, base_fx = sp_last(allr, 0, blk(330), 0), sp_last(allr, 0, blk(330), 12)
        on_bd, on_fx = sp_last(got, blk(330), blk(600), 0), sp_last(got, blk(330), blk(600), 12)
        off_bd, off_fx = sp_last(got, blk(600), 1 << 30, 0), sp_last(got, blk(600), 1 << 30, 12)
        print(f"    scene{tag}: BD {base_bd} -> on {on_bd} -> off {off_bd}; FX {base_fx} -> on {on_fx} -> off {off_fx}")
        ck(f"scenepf-scene{tag}: scene 6 on: BD reports SFX1 0x2a / SFX2 0x33 (the scene's, in place of the base)",
           on_bd == [0x2a00 | 0x33 << 1], (base_bd, on_bd))
        ck(f"scenepf-scene{tag}: scene 6 on: FX word 38's hi half 0x15, word 40's lo half 0x64, the rest the base",
           on_fx is not None and base_fx is not None and on_fx[2] == (0x1500 | base_fx[2] & 0xff) and
           on_fx[4] == (base_fx[4] & 0xff00 | 0x64 << 1) and on_fx[:2] == base_fx[:2] and on_fx[3] == base_fx[3] and
           on_fx[5] == base_fx[5], (base_fx, on_fx))
        ck(f"scenepf-scene{tag}: scene 6 off again: BD and FX report the base", off_bd == base_bd and off_fx == base_fx,
           (off_bd, off_fx, base_bd, base_fx))
        no_miss(e, f"scenepf-scene{tag}", s1)
        # (2) the performance
        qp = ["--qperf", f"255@{t0 + 250}M", "--qperf", f"0@{t0 + 600}M"]
        s1, rows, got = wrun(e, "scenepf-perf" + tag, 900, [], TRIG, snap=s0, start=t0,
                             extra=pokes(e, s0, {**fxw, **sp_entries(e, s0, PERF_LIST, pf)}) + qp + ([] if sweep else nosweep(e, s0)))
        blk = lambda t: rows[0][0] + int(t * 7.5)   # noqa: E731
        allr = sp_all(e, "scenepf-perf" + tag, rows)
        base_bd, base_fx = sp_last(allr, 0, blk(250), 0), sp_last(allr, 0, blk(250), 12)
        on_bd, on_fx = sp_last(got, blk(250), blk(600), 0), sp_last(got, blk(250), blk(600), 12)
        off_bd, off_fx = sp_last(got, blk(600), 1 << 30, 0), sp_last(got, blk(600), 1 << 30, 12)
        n_on = len([1 for b, t, _ in got if t in (0, 12) and blk(250) <= b < blk(600)])
        print(f"    perf{tag}: BD {base_bd} -> pot 255 {on_bd} -> pot 0 {off_bd}; FX {base_fx} -> {on_fx} -> {off_fx}; "
              f"{n_on} reports while the amount moved")
        if base_bd is None or base_fx is None:
            ck(f"scenepf-perf{tag}: the port-up report gives the base", False, (base_bd, base_fx))
            continue
        # (option 2, 2026-12-19: a performance's depth on these fields does not play; 0029 refuses such entries, and
        # an entry poked in past it changes nothing)
        ck(f"scenepf-perf{tag}: pot 255 and back to 0: BD and FX report nothing but the base (performance depths on these "
           "fields do not play)", on_bd in (None, base_bd) and on_fx in (None, base_fx) and off_bd in (None, base_bd) and
           off_fx in (None, base_fx) and base_fx[3] == 0x4040, (base_bd, on_bd, off_bd, base_fx, on_fx, off_fx))
        no_miss(e, f"scenepf-perf{tag}", s1)


# (#71) the cost bars: sfx_block's us a block (the timing emulator's function probe) at rest, with a scene's entries
# active and with a performance's amount moving every block, and the whole interrupt's against the build before #71
# (coordinator's bars, 2026-12-18, the whole interrupt a block against the base build's): rest at most + 1 us, a scene
# active + 3 us mean, the PERF sweep + 5 us mean and its worst block at most the base's worst + 8 us. sfx_block's own
# figures are printed.
SPCOST_ISR = {"rest": 1.0, "scene": 3.0, "perf": 5.0}
SPCOST_WORST = 8.0


def t_scenemany(e):
    """(#71, review M1) A scene change on more tracks than one block sends (maxb 4): scene 6 (pad LT) locks SFX1 on the
    8 drum tracks BD..CY (0x20 + t) and FX P2 (sc_fx38h 0x15); SCNE + LT turns it on, with the sweep off (so nothing
    but the scene watch can send them). Every one of the 9 tracks reports the scene's value before LT turns it off, and
    sfx_missed stays 0. On p71e the tracks past the first block's break were left to the sweep: lost with it off."""
    if not have_gate(e, "scenemany"):
        return
    codes = sp_codes(e)
    if len(codes) != 10:
        ck("scenemany: the build has the 10 Sidecar fields' lock codes", False, codes)
        return
    s0, t0 = settled(e)
    sc = [((0x20 + t) << 8, t, codes["sc_sfx1"], 5) for t in range(8)] + [(0x1500, 12, codes["sc_fx38h"], 5)]
    ev = [(250, "press", "SCNE"), (330, "press", "LT"), (600, "press", "LT"), (700, "press", "SCNE")]
    s1, rows, got = wrun(e, "scenemany", 900, ev, TRIG, snap=s0, start=t0,
                         extra=pokes(e, s0, sp_entries(e, s0, SCENE_LIST, sc)) + nosweep(e, s0))
    blk = lambda t: rows[0][0] + int(t * 7.5)   # noqa: E731
    on = {t: sp_last(got, blk(330), blk(600), t) for t in list(range(8)) + [12]}
    print(f"    scene on: {on}")
    ck("scenemany: scene 6 on, the sweep off: each of BD..CY reports SFX1 0x20 + t", all(on[t] is not None and
       on[t][0] >> 8 == 0x20 + t for t in range(8)), on)
    ck("scenemany: ... and FX word 38's hi half 0x15", on[12] is not None and on[12][2] >> 8 == 0x15, on[12])
    no_miss(e, "scenemany", s1)


def t_spcost(e):
    """(#71) What reading the scene and performance lists costs the audio interrupt, on the timing emulator: sfx_block
    (the function probe: its calls and cycles) and the whole interrupt, a block, over a 2 s window, against SPCOST_BASE
    (the build before #71, its base made). States: rest (no entry of ours: the look every 16 blocks only); scene (4
    entries of ours on scene 6, which is active: the watch every block); perf (5 entries of ours on performance 1 and the
    QUICK PERF pot swept 0..255..0: its amount moves every block). Bars over the base, the whole interrupt: SPCOST_ISR
    (mean a block) and SPCOST_WORST (the sweep's worst block)."""
    import skips_emu as S
    base = os.environ.get("SPCOST_BASE")
    ck("spcost: SPCOST_BASE names the build before #71 (its base made)", bool(base), "set SPCOST_BASE=TAG")
    try:
        shim = S.cost_shim(e)
    except S.NoTiming as ex:
        ck("spcost: the timing emulator", False, str(ex))
        return
    res = {}
    for x in ([U.Emu(base)] if base else []) + [e]:
        x.strict = False
        s0, t0 = settled(x, f"spc-settle-{x.tag}")
        codes = sp_codes(x)
        k = int.from_bytes(x.peek(s0, 0x800067b8, 4), "big")
        kit = LIVE_KIT0 + 2531 * k
        sc = [(0x2a00, 0, codes.get("sc_sfx1", 50), 5), (0x3300, 0, codes.get("sc_sfx2", 51), 5),
              (0x1500, 12, codes.get("sc_fx38h", 42), 5), (0x6400, 12, codes.get("sc_fx40l", 52), 5)]
        pf = [(0x2000, 0, codes.get("sc_sfx1", 50), 0), (0x7f00, 0, codes.get("sc_sfx2", 51), 0),
              (0x1000, 1, codes.get("sc_sfx1", 50), 0), (0xa000, 12, codes.get("sc_fx39h", 43), 0),
              (0x1000, 12, codes.get("sc_fx41l", 49), 0)]
        sc_ = lambda m: int(m * S.HT_SC)   # noqa: E731  (the timing emulator's clock: cycles; trun scales events so)
        sweep = ["--qperf-sweep", f"0:255:2@{t0 + sc_(10)}M/{sc_(1.2) * 1000}k",
                 "--qperf-sweep", f"255:0:2@{t0 + sc_(200)}M/{sc_(1.2) * 1000}k"]
        states = {"rest": [], "scene": pokes(x, s0, {**sp_entries(x, s0, SCENE_LIST, sc), kit + KIT_SCENE: b"\x05"}),
                  "perf": pokes(x, s0, sp_entries(x, s0, PERF_LIST, pf)) + sweep}
        fn = gsym(x, "sfx_block")
        for st, ex in states.items():
            for what, a, end in (("sfx_block", fn, None), ("isr", S.ISR, S.ISR_END)):
                r = S.trun(x, shim, f"spc-{x.tag}-{st}-{what}", S.COST_W, fn=a, end=end, snap=s0, start=t0, extra=ex,
                           must_call=False)
                res[(x.tag, st, what)] = r.get("blk")
                m = re.search(r"timing: fn \w+: .* max (\d+) cycles", x.log)
                res[(x.tag, st, what, "max")] = int(m.group(1)) / 264.0 if m else None
                print(f"    {x.tag} {st} {what}: {r.get('calls')} calls, {r.get('us')} us a call, {r.get('blk')} us a block, "
                      f"worst call {res[(x.tag, st, what, 'max')]} us")
    if not base:
        return
    for st in SPCOST_ISR:
        a, b = res.get((e.tag, st, "isr")), res.get((base, st, "isr"))
        d = None if a is None or b is None else a - b
        ck(f"spcost: {st}: the interrupt at most {SPCOST_ISR[st]} us a block over {base}'s", d is not None and
           d <= SPCOST_ISR[st], f"{e.tag} {a} vs {b}: {d}")
    a, b = res.get((e.tag, "perf", "isr", "max")), res.get((base, "perf", "isr", "max"))
    ck(f"spcost: perf: the interrupt's worst block at most {base}'s + {SPCOST_WORST} us", a is not None and b is not None
       and a - b <= SPCOST_WORST, f"{a} vs {b}")


TESTS = {"report": t_report, "migrate": t_migrate, "migrate2": t_migrate2, "sendlock": t_sendlock, "fx38": t_fx38, "lockbase": t_lockbase, "stock": t_stock,
         "reload": t_reload, "kitswitch": t_kitswitch, "nokit": t_nokit, "gate": t_gate, "sweep": t_sweep,
         "resend": t_resend, "dirtyknob": t_dirtyknob, "dirtytrig": t_dirtytrig, "dirtykm": t_dirtykm, "dirtyfx": t_dirtyfx, "dirtykm2": t_dirtykm2, "dirtysnd": t_dirtysnd,
         "dirtyload": t_dirtyload, "dirtycore": t_dirtycore, "dirtystop": t_dirtystop,
         "quiet": t_quiet, "quietwake": t_quietwake, "quietback": t_quietback, "quietlate": t_quietlate,
         "scenepf": t_scenepf}

# named only, never in "all" (a probe of stock's cap, not a regression test; it also runs on TAG stock = no mods)
NAMED = {"fxfull": t_fxfull, "spcost": t_spcost, "scenemany": t_scenemany}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS and t not in NAMED for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS) + "\nNamed only: " + " ".join(NAMED) +
                 "   (TAG stock: the stock image, no mods; fxfull only)")
    e = StockEmu() if sys.argv[1] == "stock" else U.Emu(sys.argv[1])
    e.strict = True
    for t in names:
        fn = TESTS.get(t) or NAMED[t]
        print(f"-- {t}: {fn.__doc__.splitlines()[0]}")
        fn(e)
    U.check_sfx_missed()
    print(f"\n{'ALL PASS' if not U.fails else 'FAILED: ' + ', '.join(U.fails)}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
