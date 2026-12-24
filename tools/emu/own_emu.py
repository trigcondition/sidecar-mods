#!/usr/bin/env python3
"""Emulator tests of the owner of a shared voice (0025 "The owner of a shared voice", 0026 "vo"): RS/CP, MT/HT, CH/OH and
CY/CB each share a voice; while the host asked for it (5A 01 0F 1) the Rytm tells which of the two a voice plays.

    .venv/bin/python tools/emu/own_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

The wire: 2D 01 1A <owners: bit 0 RS/CP, 1 MT/HT, 2 CH/OH, 3 CY/CB (1: the second track); 40h: a state> <block hi7> <lo7>.
A change comes from the audio interrupt, stamped with the block (0x419ca2ac, 14 bits) of the change; a state (40h) from
the UI task, stamped with the last block it holds for: the answer to the op and to a hello, and the repeats of a change.
Every run is sampled more often than once an audio block: stock's owner table (0x40290dd8), the block counter, the
voices started in the block (0x8000586c) and the USB MIDI bytes out.
  owner      CH / OH in 16ths at 200 BPM, the four pairs by pads, mute, solo, live record: one message a change, with the owners
             of that moment and its block's stamp, 2 blocks or more after it, never in the block of a hit or the next; the
             host's owners (its rule: `Host`) are stock's
  ownerroll  retrig rolls of one track (no message inside a roll) and a choke (OH cut by CH)
  ownerlate  all 12 tracks on every step, the pairs taking turns: no message over 5 blocks after its change; a sender
             busy for the interrupt: the UI task tells; hits a block or a few apart
  ownerback  an owner back within the wait, then another change
  ownerlease a host that asked, one that asks at a new hello, one that does not (told nothing after 4 s)
  ownergap   a change while the port is down for less than a UI tick
  ownerload  over LOAD KIT, LOAD PROJECT and a pattern change, and with the Rytm's own FX off (FX OFFLOAD)
  ownerdrop  the cable gone for 10 ms (the UI tick sees it or not) around changes, for 1 s, and a host that asks again:
             the host's owners are right again by the next hit or within 100 ms; a hello and a state ask bring them
  owneroff   not asked, switched off, malformed: nothing is sent, the op answered
"""
import os
import re
import sys
import snapclean  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_emu as X          # noqa: E402
U, P = X.U, X.P
ck = X.ck

OWN = 0x40290ddc             # voices 4..7's owners: CH/OH, MT/HT, CY/CB, RS/CP
BLKC = 0x419ca2ac
STARTS = 0x8000586c          # the voices started in the block just run
TEMPO = 0x40287c9c           # 1/120 BPM; A01's own (the working pattern's tail)
TEMPO_A01 = 0x407dd8e3 + 85692
LENGTH = 0x407dd8e3 + 0x2c5  # A01's track t's length in steps, at + 917 t (led.img's OH has 18)
STEP = "0.06M"               # under half an audio block (133,333 instructions)
ON, OFF, ASK = (P._msg(0x5A, [0x0F, k]) for k in (1, 0, 4))
PADS = ["BD", "SD", "RS", "CP", "BT", "LT", "MT", "HT", "CH", "OH", "CY", "CB"]


def bits(o):
    """stock's four owner bytes as the wire's bits"""
    return (o & 1) | (o >> 16 & 1) << 1 | (o >> 24 & 1) << 2 | (o >> 8 & 1) << 3


def s14(x):
    x &= 0x3fff
    return x - 0x4000 if x & 0x2000 else x


class Host:
    """The Pi's rule (core/fx/voice_owner.h): a change is taken; a state only when it was read 8 blocks or more after the last change's block"""
    def __init__(self):
        self.own, self.at = None, None

    def take(self, m):
        o, b = m[7], m[8] << 7 | m[9]
        if o & 0x40 and self.at is not None and s14(b - self.at) < 8:
            return
        self.own = o & 15
        if not o & 0x40:
            self.at = b


def go(e, name, length, ev, snap, start, extra=(), step=STEP):
    """-> (end snapshot, rows [{clk, own, blk, starts, out}], msgs [(row index at which it was out, bytes)])"""
    a = [OWN, BLKC, STARTS]
    end = e.run(name, length, ev, snap=snap, start=start, save=True, extra=["--every", step] + list(extra),
                env={"DTBOOT_PEEK": ",".join("%x" % x for x in a)})
    rows, clk = [], None
    for line in e.log.splitlines():
        m = re.match(r"\s*([\d.]+)M ", line)
        if m:
            clk = float(m.group(1))
        m = re.search(r"usb_midi_out=(\d+)", line)
        if m and "peek" in line:
            v = {int(x, 16): int(y, 16) for x, y in re.findall(r"\[([0-9a-f]+)\]=([0-9a-f]+)", line)}
            rows.append(dict(clk=clk, own=v[OWN], blk=v[BLKC], starts=v[STARTS], out=int(m.group(1))))
    f = os.path.join(e.tmp, f"{name}.usb")
    dump = open(f, "rb").read() if os.path.exists(f) else b""
    msgs, pos, i = [], 0, 0
    for m in U.sysex(dump):
        pos = dump.index(m, pos) + len(m)
        while i < len(rows) and rows[i]["out"] < pos:
            i += 1
        msgs.append((i if i < len(rows) else len(rows) - 1, bytes(m)))
    return end, rows, msgs


def owns(msgs):
    return [(i, m) for i, m in msgs if m[4] == 0x2D and m[6] == 0x1A]


def acks(msgs):
    return [m[8] for _, m in msgs if m[4] == 0x2D and m[6] == 0x10 and m[7] == 0x0F]


def changes(rows):
    """[(row, block of the change +-1, owners)]: the counter goes up at the interrupt's end, so a sample after it reads block + 1"""
    return [(k, rows[k]["blk"], bits(rows[k]["own"])) for k in range(1, len(rows)) if rows[k]["own"] != rows[k - 1]["own"]]


def hits(rows):
    """the blocks a voice started in. The mask is the last block's until the interrupt writes the next, so a sample's
    mask is the block's before the counter it reads (or, inside the interrupt, the counter's own)"""
    h = set()
    for a, b in zip(rows, rows[1:]):
        if b["starts"] and (b["starts"] != a["starts"] or b["blk"] != a["blk"]):
            h.add(b["blk"] - 1)
    return h


def check(what, rows, msgs, frm=0, late=5, want=1):
    """every change of the owners from row frm on has its one message; the host ends with stock's owners"""
    ch = [c for c in changes(rows) if c[0] >= frm]
    om = [(i, m) for i, m in owns(msgs) if not m[7] & 0x40 and i >= frm]
    ck(f"{what}: owners changed", len(ch) >= want, len(ch))
    h, bad, waits, inhit, left = hits(rows), [], [], [], list(ch)
    for i, m in om:
        b = m[8] << 7 | m[9]
        near = [c for c in left if c[0] <= i and s14(b - c[1]) in (0, -1)]
        if not near or m[7] != bits(rows[i]["own"]):
            bad.append((i, m.hex(), [c for c in ch if abs(c[0] - i) < 40][:3]))
            continue
        left = [c for c in left if c[0] > i]          # (a message holds all four owners: changes before it are told)
        w = s14((rows[i]["blk"] - 1) - b)             # the block it was sent in: the last one that ended
        waits.append(w)
        if rows[i]["blk"] - 1 in h or (w < 5 and rows[i]["blk"] - 2 in h):
            inhit.append((rows[i]["blk"], w))
    tail = [c for c in left if rows[-1]["blk"] - c[1] > 8]
    print(f"    {what}: {len(ch)} changes, {len(om)} messages, waits {sorted(set(waits))} blocks (mean "
          f"{sum(waits) / max(1, len(waits)):.2f}), states {len(owns(msgs)) - len(om)}")
    ck(f"{what}: each message has the owners of its moment and the block of a change", not bad, bad[:3])
    ck(f"{what}: every change is told", not tail, tail[:3])
    ck(f"{what}: 2 blocks or more after the change (+-1: the reading), at most {late}", waits and min(waits) >= 1 and max(waits) <= late,
       sorted(set(waits)))
    ck(f"{what}: never in the block of a hit, nor (before the 5th) in the next", not inhit, inhit[:4])
    host = Host()
    for _, m in owns(msgs):
        host.take(m)
    ck(f"{what}: the host ends with stock's owners", host.own == bits(rows[-1]["own"]), (host.own, bits(rows[-1]["own"])))
    return ch, om


_sn = {}


def asked(e):
    """the settled base with the op on (the owners told, the repeats over)"""
    if "s" not in _sn:
        s0, t0 = X.settled(e, "own-settle")
        s1, rows, msgs = go(e, "own-ask", 200, [(20, "usb", ON)], s0, t0)
        r = owns(msgs)
        ck("ask: 5A 01 0F 1 is answered 2D 01 10 0F 0", 0 in acks(msgs) and 1 not in acks(msgs), acks(msgs))
        ck("ask: the owners come at once as states (40h), stamped with the last block, 4 or more within 0.5 s (the host's clock)",
           len(r) >= 4 and all(m[7] == 0x40 | bits(rows[i]["own"]) and 0 <= s14(rows[i]["blk"] - (m[8] << 7 | m[9])) <= 6 for i, m in r),
           [(rows[i]["blk"] & 0x3fff, m.hex()) for i, m in r])
        _sn["s"] = (s1, t0 + 200)
    return _sn["s"]


def has_trigs(e, track):
    """the steps (1..16) A01 already has on this track (led.img's): a T key would take them out"""
    n = int.from_bytes(e.peek(e.snap, X.B0 + 4 + 641 * track, 112), "big")
    return {i + 1 for i in range(16) if n >> 14 * (63 - i) & 1}


def steps(e, name, tr):
    """A01 recorded from the panel: tr {pad: its steps, no others}; -> (snapshot, clock), stopped"""
    s, t0 = asked(e)
    ev, t = [(10, "press", "RECORD")], 60
    for p, st in tr.items():
        ev.append((t, "press", p))
        t += 40
        for n in sorted(set(st) ^ has_trigs(e, PADS.index(p))):
            ev.append((t, "press", f"T{n}"))
            t += 30
        t += 20
    ev.append((t, "press", "RECORD"))
    s = e.run(name, t + 80, ev, snap=s, start=t0, save=True, extra=X.pokes(e, s, {LENGTH + 917 * PADS.index(p): b"\x10" for p in tr}))
    return s, t0 + t + 80


def tempo(e, s, bpm):
    return X.pokes(e, s, {TEMPO: (bpm * 120).to_bytes(4, "big"), TEMPO_A01: (bpm * 120).to_bytes(2, "big")})


def t_owner(e):
    """one message a change: 16ths at 200 BPM, pads, mute, solo, live record"""
    s, t = steps(e, "own-hats", {"CH": range(1, 17, 2), "OH": range(2, 17, 2)})
    s1, rows, msgs = go(e, "own-16", 600, [(20, "press", "PLAY")], s, t, tempo(e, s, 200))
    ch, om = check("16ths at 200 BPM", rows, msgs, want=30)
    d = [b[1] - a[1] for a, b in zip(ch, ch[1:])]
    ck("16ths at 200 BPM: two changes each 225 blocks (A01 swings)", len(d) > 20 and all(222 <= x + y <= 228 for x, y in zip(d, d[1:])), d)
    s0, t0 = asked(e)
    ev = [(30 + 40 * i, "press", p) for i, p in enumerate(["CP", "RS", "HT", "MT", "OH", "CH", "CB", "CY", "CP", "HT", "OH", "CB"])]
    s1, rows, msgs = go(e, "own-pads", 600, ev, s0, t0)
    check("pads", rows, msgs, want=11)
    # mute OH while it plays, unmute, then CH in solo (FUNC + the pad in MUTE mode)
    s2, rows, msgs = go(e, "own-mute", 900, [(20, "press", "PLAY"), (250, "press", "MUTE"), (300, "press", "OH"), (600, "press", "OH")], s, t)
    ch, om = check("mute", rows, msgs, want=8)
    q = [c for c in ch if rows[0]["clk"] + 330 < rows[c[0]]["clk"] < rows[0]["clk"] + 590]
    ck("mute: with OH muted CH keeps the voice", not q, q[:3])
    s2, rows, msgs = go(e, "own-solo", 700, [(20, "press", "PLAY"), (200, "press", "MUTE"), (250, "press", "FUNC:100M"), (290, "press", "CH")], s, t)
    check("solo", rows, msgs, want=3)
    ev = [(20, "press", "RECORD:120M"), (60, "press", "PLAY")] + [(300 + 60 * i, "press", "OH" if i & 1 else "CH") for i in range(8)]
    s2, rows, msgs = go(e, "own-live", 1000, ev, s0, t0)
    check("live record", rows, msgs, want=7)


def t_ownerroll(e):
    """a roll tells nothing, a choke tells once"""
    s0, t0 = asked(e)
    s1, rows, msgs = go(e, "own-roll", 900, [(20, "press", "RTRG:700M"), (60, "press", "OH:150M"), (240, "press", "CH:150M"), (420, "press", "OH:150M"),
                                             (600, "press", "CP:100M")], s0, t0)
    ch, om = check("roll", rows, msgs, want=4)
    h = sorted(hits(rows))
    ck("roll: more hits than changes", len(h) > len(ch) + 4, (len(h), len(ch)))
    s1, rows, msgs = go(e, "own-choke", 400, [(50, "press", "OH:20M"), (90, "press", "CH:20M"), (130, "press", "CH:20M"), (170, "press", "CH:20M")], s0, t0)
    ch, om = check("choke", rows, msgs, want=2)
    ck("choke: OH, then CH: two messages for four hits", len(om) == 2 and len(hits(rows)) >= 4, (len(om), len(hits(rows))))


def full(e):
    """12 tracks on every step, the pairs taking turns"""
    odd, even = range(1, 17, 2), range(2, 17, 2)
    tr = {p: list(range(1, 17)) for p in ("BD", "SD", "BT", "LT")}
    tr.update({p: list(odd if k % 2 == 0 else even) for k, p in enumerate(["RS", "CP", "MT", "HT", "CH", "OH", "CY", "CB"])})
    return steps(e, "own-full", tr)


def dense(e):
    """own_dist.py's: that, playing at 200 BPM -> (snapshot, clock)"""
    s, t = full(e)
    return e.run("own-dense", 420, [(20, "press", "PLAY")], snap=s, start=t, save=True, extra=tempo(e, s, 200)), t + 420


def t_ownerlate(e):
    """no message over 5 blocks late; a held sender"""
    s, t = full(e)
    s1, rows, msgs = go(e, "own-late", 800, [(20, "press", "PLAY")], s, t, tempo(e, s, 200))
    check("12 tracks", rows, msgs, want=30)
    # the interrupt finds the sender busy for good (0025's can_send made to answer 0): the UI task tells
    s0, t0 = asked(e)
    import json
    a = json.load(open(os.path.join(e.out, "manifest.json")))["elek"]["symbols"]["rytm-0025-sendfx-report:can_send"]
    s1, rows, msgs = go(e, "own-busy", 400, [(100, "press", "OH:10M"), (250, "press", "CP:10M")], s0, t0, X.pokes(e, s0, {a: b"\x70\x00\x4e\x75"}))
    ch, r = changes(rows), owns(msgs)
    ck("busy: two changes, none told by the interrupt", len(ch) == 2 and all(m[7] & 0x40 for _, m in r), (len(ch), len(r)))
    for k, blk, o in ch:
        w = next((rows[i]["blk"] - blk for i, m in r if i > k and m[7] == 0x40 | o), None)
        ck("busy: the UI task tells it within 100 ms (two UI ticks)", w is not None and 8 <= w <= 150, w)


    # hits a block or a few apart, a new owner with each of the first: the message waits for a quiet block, 5 at most
    ev = [(60 + 60 * k + 0.13 * k * j, "press", p + ":10M") for k in range(9)
          for j, p in enumerate([("CP", "BD", "SD", "BT", "LT", "HT"), ("RS", "LT", "BT", "SD", "BD", "MT")][k & 1])]
    s1, rows, msgs = go(e, "own-burst", 660, ev, s0, t0)
    ch, om = check("bursts", rows, msgs, want=9)
    w = [min((rows[i]["blk"] - 1 - b for _, b, _ in ch if -1 <= s14((m[8] << 7 | m[9]) - b) <= 1), default=0) for i, m in om]
    ck("bursts: some waited longer than 2 blocks (else this shows nothing)", max(w) > 2, w)


def t_ownerback(e):
    """an owner that comes back within the wait: nothing to tell, and the next change has its own block"""
    s0, t0 = asked(e)
    n = 0
    for k, (a, b) in enumerate(((0.13, 0.9), (0.2, 1.1), (0.26, 1.3), (0.3, 0.8))):
        ev = [(60, "press", "OH:0.05M"), (60 + a, "press", "CH:0.05M"), (60 + b, "press", "OH:0.05M"), (200, "press", "CH:10M")]
        s1, rows, msgs = go(e, f"own-back-{k}", 300, ev, s0, t0)
        ch = changes(rows)
        back = [(x, y, z) for x, y, z in zip(ch, ch[1:], ch[2:]) if y[1] - x[1] <= 2 and 2 < z[1] - y[1] <= 12]
        print(f"    back {k}: changes at {[c[1] - ch[0][1] for c in ch]}, stamps {[s14((m[8] << 7 | m[9]) - ch[0][1]) for _, m in owns(msgs) if not m[7] & 0x40]}")
        for x, y, z in back:
            if any(m[7] == bits(rows[y[0]]["own"]) and y[0] <= i < z[0] for i, m in owns(msgs) if not m[7] & 0x40):
                continue                                         # (told in between: not this case)
            n += 1
            m = next((m for i, m in owns(msgs) if i >= z[0] and not m[7] & 0x40), None)
            ck(f"back {k}: the later change has its own block", m is not None and s14((m[8] << 7 | m[9]) - z[1]) in (0, -1),
               m and s14((m[8] << 7 | m[9]) - z[1]))
    ck("back: the case came up (else this shows nothing)", n > 0, n)


def t_ownergap(e):
    """a change while the port is down for less than a UI tick, and no hit after it: told by the next tick"""
    s0, t0 = asked(e)
    seen = 0
    for k in range(5):                                           # five phases of the 10 M tick
        t = 100 + 2 * k
        s1, rows, msgs = go(e, f"own-gap-{k}-ref", t + 20, [(t, "press", "OH:5M")], s0, t0)
        at = rows[changes(rows)[0][0]]["clk"]
        s1, rows, msgs = go(e, f"own-gap-{k}", t + 160, [(t, "press", "OH:5M")], s0, t0, ["--usb-host-gone", f"{at - 0.3:.2f}M:{at + 0.3:.2f}M"])
        ch = changes(rows)
        lost = not any(not m[7] & 0x40 for _, m in owns(msgs))
        w = next((rows[i]["clk"] - rows[ch[0][0]]["clk"] for i, m in owns(msgs) if i > ch[0][0] and m[7] & 15 == bits(rows[-1]["own"])), None)
        hello = any(m[4] == 0x35 for i, m in msgs if i > ch[0][0])
        seen += lost
        print(f"    gap {k}: the change told by the interrupt {not lost}, the host right after {None if w is None else round(w * 5)} ms, a hello {hello}")
        ck(f"gap {k}: right again within 110 ms", w is not None and w * 5 <= 110, w)
    ck("gap: a change was lost (else this shows nothing)", seen, seen)
    # the emulator's cable comes back after more than a tick, so the tick sees all of these; a shorter one shows in the mark the interrupt
    # leaves: read while the port is down (vo.owe)
    s1, rows, msgs = go(e, "own-gap-mark", 104, [(100, "press", "OH:5M")], s0, t0, ["--usb-host-gone", f"{t0 + 99}M:{t0 + 140}M"])
    owe = int.from_bytes(e.peek(s1, X.gsym(e, "vo") + 20, 4), "big")
    ck("gap: a change with the port down is owed to the UI tick", len(changes(rows)) == 1 and owe == 1, (len(changes(rows)), owe))


def t_ownerload(e):
    """LOAD KIT, LOAD PROJECT, FX OFFLOAD's mode 1: the owners go on being told"""
    import pj_emu as PJ
    for nm, tok in (("loadkit", ["NO*4", "F+PLAYMODE", "w:200", "UP*3", "DOWN", "YES", "w:200", "DOWN", "YES", "w:600"]), ("loadproject", PJ.seq("load", 2))):
        s0, t0 = asked(e)
        p, end = PJ.presses(tok, t0 + 100)
        n = int(end - t0) + 300
        ev = [(30, "press", "OH")] + [(n + 60 * i, "press", k) for i, k in enumerate(["CH", "CP", "OH", "HT"])]
        s1, rows, msgs = go(e, "own-" + nm, n + 400, ev, s0, t0, p, step="0.12M")
        ch, _ = check(nm, rows, msgs, want=4)
    # A02 (another kit) queued while A01 plays, and back: the changes around both switches
    s, t = steps(e, "own-pat-rec", {"CH": range(1, 17, 2), "OH": range(2, 17, 2)})
    ev = [(20, "press", "PLAY"), (300, "press", "BANK_A:150M"), (360, "press", "T2"), (800, "press", "OH"), (850, "press", "CH"), (1000, "press", "BANK_A:150M"),
          (1060, "press", "T1")]
    s1, rows, msgs = go(e, "own-pattern", 2000, ev, s, t, step="0.12M")
    check("pattern change", rows, msgs, want=20)
    kits = [int.from_bytes(e.peek(x, 0x800067b8, 4), "big") for x in (s, e.run("own-pat-mid", 900, ev[:5], snap=s, start=t, save=True))]
    ck("pattern change: it was one, onto another kit", kits[0] != kits[1], kits)
    s, t = steps(e, "own-off-rec", {"CH": range(1, 17, 2), "OH": range(2, 17, 2)})
    s1, rows, msgs = go(e, "own-offload", 700, [(20, "usb", P._msg(0x5A, [0x6D, 1])), (150, "press", "PLAY"), (600, "usb", P._msg(0x5A, [0x6D, 4]))], s, t)
    ck("offload: the Rytm's own FX are off (2D 01 6D: mode 1, the gate closed)", any(m[4] == 0x2D and m[6] == 0x6D and m[8:10] == b"\1\1" for _, m in msgs),
       [m.hex() for _, m in msgs if m[4] == 0x2D and m[6] == 0x6D][:2])
    check("offload", rows, msgs, want=20)


def t_ownerdrop(e):
    """a lost message, a short and a long drop, a second ask, a hello"""
    s, t = steps(e, "own-drop-rec", {"CH": [1, 2, 3, 4, 9, 10, 11, 12], "OH": [5, 6, 7, 8, 13, 14, 15, 16]})
    s1, rows, msgs = go(e, "own-drop-ref", 700, [(20, "press", "PLAY")], s, t)
    ch, _ = check("drop: reference", rows, msgs, want=6)
    base = rows[0]["clk"]
    seen = []
    for k, off in enumerate((-1.0, 0.2, 0.6, 3.0, 5.0)):         # the cable gone 10 ms (2 M) around one change
        c = ch[3 + k % 3]
        at = rows[c[0]]["clk"] + off
        s2, r2, m2 = go(e, f"own-drop-{k}", 700, [(20, "press", "PLAY")], s, t, ["--usb-host-gone", f"{at:.2f}M:{at + 2:.2f}M"])
        host, wrong, run = Host(), 0, 0
        om = owns(m2)
        j = 0
        for i, r in enumerate(r2):
            while j < len(om) and om[j][0] <= i:
                host.take(om[j][1])
                j += 1
            if host.own is not None and r["clk"] > at + 2 and host.own != bits(r["own"]):
                run += 1
                wrong = max(wrong, run)
            else:
                run = 0
        lost = len([m for _, m in om if not m[7] & 0x40]) < len(changes(r2))
        seen.append(lost)
        ms = wrong * 0.06 / 0.2
        print(f"    drop at {off:+} M from a change: {len(changes(r2))} changes, a change lost: {lost}, the host wrong for {ms:.0f} ms at most")
        ck(f"drop {off:+}: the host is right again within 100 ms", ms <= 100, ms)
        ck(f"drop {off:+}: right at the end", host.own == bits(r2[-1]["own"]), host.own)
    ck("drop: at least one of the drops lost a change (else this shows nothing)", any(seen), seen)
    # 1 s without a cable: the switch stays on
    s0, t0 = asked(e)
    ev = [(100, "press", "OH"), (400, "press", "CH"), (450, "press", "CP")]
    s2, r2, m2 = go(e, "own-gone", 900, ev, s0, t0, ["--usb-host-gone", f"{t0 + 60}M:{t0 + 260}M"])
    r = owns(m2)
    ck("gone: 1 s without a cable (OH hit meanwhile): the first state after it has the owners, before the hello", r and r[0][1][7] == 0x44 and
       r[0][0] < next((i for i, m in m2 if m[4] == 0x35), 0), [m.hex() for _, m in r][:2])
    check("gone", r2, m2, frm=next(i for i, x in enumerate(r2) if x["clk"] >= t0 + 390), want=2)
    s3, r3, m3 = go(e, "own-gone-ask", 200, [(20, "usb", ON)], s2, t0 + 900)
    r = owns(m3)
    ck("gone: it asks: the owners now", r and r[0][1][7] == 0x40 | bits(r3[-1]["own"]), [m.hex() for _, m in r][:2])
    s3, r3, m3 = go(e, "own-hello", 200, [(40, "usb", P._msg(0x3C, [1]))], s0, t0)
    r = owns(m3)
    ck("hello: a re-hello brings the owners again", len(r) >= 2 and all(m[7] == 0x40 | bits(r3[-1]["own"]) for _, m in r), len(r))
    s3, r3, m3 = go(e, "own-state", 200, [(40, "usb", ASK)], s0, t0)
    ck("state: 5A 01 0F 4 answers and brings the owners", owns(m3) and acks(m3) == [0], (len(owns(m3)), acks(m3)))


def t_owneroff(e):
    """nothing unasked; off; malformed"""
    s0, t0 = X.settled(e, "own-settle")
    ev = [(30 + 60 * i, "press", p) for i, p in enumerate(["OH", "CH", "CP", "RS"])]
    s1, rows, msgs = go(e, "own-unasked", 400, ev, s0, t0)
    ck("off: not asked: the owners change, nothing is sent", len(changes(rows)) >= 4 and not owns(msgs), (len(changes(rows)), len(owns(msgs))))
    s, t = asked(e)
    s1, rows, msgs = go(e, "own-off", 500, [(20, "usb", OFF)] + [(100 + a, b, c) for a, b, c in ev], s, t)
    ck("off: 5A 01 0F 0 is answered and stops them", acks(msgs) == [0] and not owns(msgs) and len(changes(rows)) >= 4, (acks(msgs), len(owns(msgs))))
    s1, rows, msgs = go(e, "own-bad", 400, [(20, "usb", P._msg(0x5A, [0x0F])), (120, "usb", P._msg(0x5A, [0x0F, 2])),
                                            (220, "usb", P._msg(0x5A, [0x0F, 1, 0]))], s0, t0)
    ck("off: malformed (no mode, mode 2, a byte too many): refused, nothing sent", acks(msgs) == [1, 1, 1] and not owns(msgs), acks(msgs))


def t_ownerlease(e):
    """a host that asked stays told; one that does not ask at a new link's hello is told nothing 4 s later"""
    s, t = asked(e)
    pads = [(100 + 100 * i, "press", "CH" if i & 1 else "OH") for i in range(15)]
    s1, rows, msgs = go(e, "own-lease-on", 1650, pads, s, t, step="0.12M")
    ck("lease: 8 s after its ask the host is still told", owns(msgs) and rows[owns(msgs)[-1][0]]["clk"] > t + 1490, owns(msgs) and rows[owns(msgs)[-1][0]]["clk"] - t)
    for nm, ev in (("asks", [(285, "usb", ON)]), ("silent", [])):
        s1, rows, msgs = go(e, "own-lease-" + nm, 1850, pads + [(1600, "press", "CH"), (1700, "press", "OH")] + ev, s, t, ["--usb-host-gone", f"{t + 60}M:{t + 160}M"], step="0.12M")
        last = rows[owns(msgs)[-1][0]]["clk"] - t if owns(msgs) else 0
        hello = [rows[i]["clk"] - t for i, m in msgs if m[4] == 0x35]
        print(f"    lease {nm}: hellos at {hello} M, the last owner message at {last} M")
        ck(f"lease: {nm}: {'told to the end' if ev else 'nothing from 4.2 s after the last hello on'}", hello and (last > 1690 if ev else hello[-1] + 650 <= last <= hello[-1] + 840), (hello, last))


TESTS = {"ownerlease": t_ownerlease, "owner": t_owner, "ownerroll": t_ownerroll, "ownerlate": t_ownerlate, "ownerback": t_ownerback, "ownergap": t_ownergap, "ownerload": t_ownerload, "ownerdrop": t_ownerdrop, "owneroff": t_owneroff}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(n not in TESTS for n in names):
        sys.exit(__doc__)
    e = U.Emu(sys.argv[1])
    e.strict = True
    for n in names:
        print(f"-- {n}: {TESTS[n].__doc__.splitlines()[0]}", flush=True)
        TESTS[n](e)
    U.check_sfx_missed()
    print(f"\n{'ALL PASS' if not U.fails else 'FAILED: ' + ', '.join(U.fails)}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
