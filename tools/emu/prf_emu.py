#!/usr/bin/env python3
"""Emulator tests of PERF on the Sidecar's parameters (0026 "prf"): while a host asked for it (5A 01 0E 1) the Rytm tells the final amount of
each of the 12 PERF macros, whatever moved it: a pad, QUICK PERF, a CC, an NRPN.

    .venv/bin/python tools/emu/prf_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

The wire: 2D 01 18 <0> <flags: 1 muted> <mask hi5> <mask lo7> {<amount hi7> <amount lo7>} x n, the amounts of the macros in the mask, stock's word
(0x8000e57c + 2 m, 0..0x7fff) / 2. Every run is sampled every 1 or 2 audio blocks: stock's 12 words, its mute, and the USB MIDI bytes out.
  prfpads     PERF mode: one pad, three pads at once, let go one by one
  prfqperf    QUICK PERF on three macros, a sweep up and down: every message holds all three, the resting value is exact
  prfcc       PERF CCs over USB and DIN, an NRPN (14 bits), 12 at once, 12 moving at 100 a second
  prfmix      the last source wins: QUICK PERF, then a CC, then a pad and its let-go, on one macro
  prfmute     FUNC + QUICK PERF: the mute told both ways, the amounts kept
  prfdest     ENCODER DEST INT / INT+EXT / EXT: ours as stock's own; nothing depends on the MIDI output
  prfstand    standing amounts over a pattern change to another kit, RELOAD KIT, LOAD KIT and LOAD PROJECT
  prfdrop     the cable gone for 10 ms and 1 s around a change, a hello, a state ask: the host's amounts are stock's again
  prfbusy     the sender held: the last 0 still comes
  prfring     a host that stops reading while macros move and the kit changes: the ring full, then all right again
  prflease    a host that does not ask again after a hello (an older one on the same cable): told nothing 4 s later, depths refused
  prfblips    20 drops of the port in a minute while macros move: nothing lost, no flood. A minute: named only
  prfpanel    a performance copied, pasted and cleared on the panel
  prfown      the host's own PERF command (5A 01 03) comes back as an amount
  prfoff      nothing unasked; off; malformed
The depths and a kit change: 2D 01 19 <kit> <num> <1 first part, 2 last> <n> {<track> <field, 40h negative> <macro> <depth>} x n, a kit's entries on the
Sidecar's fields in the list's order, ahead of its use; 2D 01 1B <kit> <num> <flags: 1 the end, 2 muted, 4 a state>: the begin before the first 0x20 of
the new kit, the end after the last, both from the audio interrupt.
  prfkit      a pattern on another kit and back, stopped, with standing amounts
  prfkitplay  another kit's pattern while playing
  prfreload   RELOAD KIT after edits (values and depths), LOAD KIT, LOAD PROJECT
  prfedit     a depth made and turned on the panel (SFX1, P2, P5, above, below and past 0); refused while no host asked
  prfpush     PERF and SCNE: a pad held, a knob pushed (with and without an entry, turned meanwhile, long): the entry of a stock parameter and of ours
  prfpushmore the pad let go before the encoder, the page changed while it is pushed, the sequencer playing
  prfpushbox  the box and the LOCKS count after a push took an entry away; an entry no host plays
  prfpushtype TYPE, ROUT, BASE, WID pushed: refused, and no stock parameter's entry goes
  prfpushsave a depth taken away with a push stays away over a project's save and load
  prftables   other kits' lists changed (copied, cleared): told within the scan; 48 entries; a restarted host gets them all
  prfkitdrop  a kit change while the port is down, and around a drop of 10 ms
  prfpdbox    the depth's box on the screen under PERF + pad, as a stock parameter's
  prfrec      PERF_REC=FILE: a recording for the host's test (core/tests/golden/rytm_perf.txt): the messages and a stock parameter with the same
              depths and base, as stock plays it. Named only (not in `all`)
  prfbusyt    the same as prfload in the timing emulator (RYTM_EMU_TIMING), projects A and B. Named only
  prfowner    the owner messages (own_emu.py) beside PERF and the FX report, in the timing emulator. Named only
  prfload     busy project A playing, 12 encoders and QUICK PERF: the rate and the wait
"""
import os
import re
import sys
import snapclean  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_emu as X          # noqa: E402
U, P = X.U, X.P
ck = X.ck

AMT = 0x8000e57c             # stock's 12 amounts
MUTE = 0x8000ed74            # the kit's QUICK PERF mute
KITN = 0x800067b8
BLKC = 0x419ca2ac
TXLEVEL = 0x413db258         # the USB MIDI ring's fill
TRYLOCK = 0x4000119c         # the OS's try-lock, which 0026 asks for the USB MIDI sender (stock's own senders wait instead)
DEST = 0x400b5654            # ENCODER DEST's getter: 0 INT, 1 INT+EXT, 2 EXT
ON, OFF, ASK = (P._msg(0x5A, [0x0E, k]) for k in (1, 0, 4))
CC = [35, 36, 37, 39, 40, 41, 42, 43, 44, 45, 46, 47]


def ccs(vals, ch=14):
    return b"".join(bytes([0xb0 | ch, CC[m], v]) for m, v in vals)


class Host:
    """the host's side: the last value of each macro"""
    def __init__(self):
        self.a, self.mute, self.n = [None] * 12, None, 0

    def take(self, m):
        mask, o = m[9] << 7 | m[10], 11
        assert len(m) == 12 + 2 * bin(mask).count("1") and mask < 0x1000, m.hex()
        self.mute, self.n = m[8] & 1, self.n + 1
        for i in range(12):
            if mask >> i & 1:
                self.a[i] = m[o] << 8 | m[o + 1] << 1
                o += 2


HELLO = 125                  # M after the port came up: the Rytm's hello (0.5 s) is out, and the Pi asks again, as at every one


def go(e, name, length, ev, snap, start, extra=(), step="0.12M"):
    """-> (end snapshot, rows [{clk, amt[12], mute, kit, blk, out}], msgs [(row at which it was out, bytes)])"""
    a = [AMT + 4 * i for i in range(6)] + [MUTE, KITN, BLKC] + go.more
    end = e.run(name, length, ev, snap=snap, start=start, save=True, extra=["--every", step] + list(extra),
                env={"DTBOOT_PEEK": ",".join("%x" % x for x in a), **go.env}, **go.kw)
    rows, clk = [], None
    for line in e.log.splitlines():
        m = re.match(r"\s*([\d.]+)M ", line)
        if m:
            clk = float(m.group(1))
        m = re.search(r"usb_midi_out=(\d+)", line)
        if m and "peek" in line:
            v = {int(x, 16): int(y, 16) for x, y in re.findall(r"\[([0-9a-f]+)\]=([0-9a-f]+)", line)}
            rows.append(dict(clk=clk, amt=[v[AMT + 4 * (i // 2)] >> (0 if i & 1 else 16) & 0xffff for i in range(12)], mute=int(v[MUTE] != 0),
                             kit=v[KITN], blk=v[BLKC], out=int(m.group(1)), more=[v[x] for x in go.more]))
    f = os.path.join(e.tmp, f"{name}.usb")
    dump = open(f, "rb").read() if os.path.exists(f) else b""
    msgs, pos, i = [], 0, 0
    for m in U.sysex(dump):
        pos = dump.index(m, pos) + len(m)
        while i < len(rows) and rows[i]["out"] < pos:
            i += 1
        msgs.append((i if i < len(rows) else len(rows) - 1, bytes(m)))
    go.dump = dump
    return end, rows, msgs


def ms(rows, a, b):
    """ms from row a to row b, by the audio blocks (1500 a second)"""
    return (rows[b]["blk"] - rows[a]["blk"]) / 1.5


go.more = []                 # further words to sample
go.env = {}
go.kw = {}                   # for e.run: a card kept over several runs


def amts(msgs):
    return [(i, m) for i, m in msgs if m[4] == 0x2D and m[6] == 0x18]


def mac(m):
    """{macro: amount} of one message"""
    h = Host()
    h.take(m)
    return {i: v for i, v in enumerate(h.a) if v is not None}


def acks(msgs):
    return [m[8] for _, m in msgs if m[4] == 0x2D and m[6] == 0x10 and m[7] == 0x0E]


def waits(rows, msgs):
    """[ms]: from each change of a macro's amount to the first message out after it that holds the macro (None: never)"""
    am = [(i, set(mac(m))) for i, m in amts(msgs)]
    r = []
    for k in range(1, len(rows)):
        for x in range(12):
            if rows[k]["amt"][x] != rows[k - 1]["amt"][x]:
                i = next((i for i, s in am if i >= k and x in s), None)
                r.append(None if i is None else ms(rows, k, i))
    return r


def check(e, what, end, rows, msgs, host=None, wait=40.0, moved=()):
    """the host's 12 amounts and the mute are stock's at the end; no message holds a value stock never had just before; the longest wait;
    none from the audio interrupt"""
    host = host or Host()
    bad, w = [], waits(rows, msgs)
    for i, m in amts(msgs):
        host.take(m)
        near = rows[max(0, i - 12):i + 1]
        bad += [(i, k, hex(v)) for k, v in mac(m).items() if not any(r["amt"][k] & ~1 == v for r in near)]
    got = [r for r in w if r is not None]
    print(f"    {what}: {len(w)} changes of stock's amounts, {len(amts(msgs))} messages, wait mean {sum(got) / max(1, len(got)):.1f} ms, longest {max(got, default=0):.1f} ms")
    for m in moved:
        ck(f"{what}: macro {m + 1} moved (else this shows nothing)", len({r["amt"][m] for r in rows}) > 1)
    ck(f"{what}: the host ends with stock's 12 amounts", host.a == [v & ~1 for v in rows[-1]["amt"]],
       ([v and hex(v) for v in host.a], [hex(v) for v in rows[-1]["amt"]]))
    ck(f"{what}: and its mute", host.mute == rows[-1]["mute"], (host.mute, rows[-1]["mute"]))
    ck(f"{what}: every value told was stock's at that time", not bad, bad[:3])
    tail = len([1 for r in w if r is None])
    ck(f"{what}: every change is told, within {wait:.0f} ms", not tail and max(got, default=0) <= wait, (tail, max(got, default=0)))
    a = X.gsym(e, "prf")
    if a:
        ck(f"{what}: no message left the audio interrupt", int.from_bytes(e.peek(end, a + 4 * PRF_ISR, 4), "big") == 0)
    return host


PRF_ISR = 8                  # struct prf_st: the long `isr` (rui.c asserts its place)
_sn = {}


def asked(e):
    """the settled base with the op on"""
    if "s" not in _sn:
        s0, t0 = X.settled(e, "prf-settle")
        s1, rows, msgs = go(e, "prf-ask", 200, [(20, "usb", ON)], s0, t0)
        ck("ask: 5A 01 0E 1 is answered 2D 01 10 0E 0", acks(msgs) == [0], acks(msgs))
        a = amts(msgs)
        ck("ask: all 12 amounts come at once", a and set(mac(a[0][1])) == set(range(12)), [m.hex() for _, m in a][:2])
        _sn["s"] = (s1, t0 + 200)
    return _sn["s"]


def base(e):
    """the host as `asked` leaves it"""
    h = Host()
    h.a, h.mute = [0] * 12, 0
    return h


def t_prfpads(e):
    """pads: one, three at once, their let-go"""
    s, t = asked(e)
    ev = [(20, "press", "PERF"), (150, "press", "BD:100M"), (400, "press", "BD:150M"), (405, "press", "SD:200M"), (410, "press", "RS:250M")]
    raw = [(155 + 3 * i, f"90{min(255, 20 * i):02x}") for i in range(14)] + [(249, "9000")]
    raw += [(420 + 3 * i, f"{0x90 | p:02x}{min(255, 30 * i + 5 * p):02x}") for i in range(9) for p in (0, 1, 2)]
    raw += [(549, "9000"), (604, "9100"), (659, "9200")]
    end, rows, msgs = go(e, "prf-pads", 900, ev, s, t, [x for at, h in raw for x in ("--raw", f"{h}@{int((t + at) * 1000)}k")])
    check(e, "pads", end, rows, msgs, base(e), moved=(0, 1, 2))
    ck("pads: all let go: 0", rows[-1]["amt"][:3] == [0, 0, 0], rows[-1]["amt"][:3])
    # a press from 0 goes out sooner than the gap allows a move
    k = next((k for k in range(1, len(rows)) if rows[k]["amt"][0] and not rows[k - 1]["amt"][0]), None)
    i = next((i for i, m in amts(msgs) if k is not None and i >= k and mac(m).get(0)), None)
    ck("pads: the press is told within 20 ms", i is not None and ms(rows, k, i) <= 20, i and ms(rows, k, i))


def assign(t):
    """QUICK PERF on macros 1..3"""
    return [(t, "press", "QPER:200M"), (t + 40, "press", "BD"), (t + 90, "press", "SD"), (t + 140, "press", "RS")]


def t_prfqperf(e):
    """QUICK PERF moves three macros: together in each message"""
    s, t = asked(e)
    q = ["--qperf-sweep", f"0:255:8@{t + 300}M/3333k", "--qperf-sweep", f"255:0:8@{t + 700}M/3333k", "--qperf", f"201@{t + 900}M"]
    end, rows, msgs = go(e, "prf-qperf", 1100, assign(20), s, t, q)
    check(e, "qperf", end, rows, msgs, base(e), moved=(0, 1, 2))
    a = [mac(m) for _, m in amts(msgs)]
    a = [d for d in a if len(d) < 12]
    ck("qperf: every message holds all three macros, with one value", len(a) > 20 and all(set(d) == {0, 1, 2} and len(set(d.values())) == 1 for d in a),
       [d for d in a if set(d) != {0, 1, 2}][:3])
    ck("qperf: it rests at the pot's value", rows[-1]["amt"][0] == rows[-1]["amt"][2] == 201 << 7, hex(rows[-1]["amt"][0]))
    r = [k for k, x in enumerate(rows) if t + 300 <= x["clk"] <= t + 400]
    n = len([1 for i, _ in amts(msgs) if r and r[0] <= i <= r[-1]])
    n *= 1000 / (ms(rows, r[0], r[-1]) if r else 1)
    print(f"    qperf: {n:.0f} messages a second in the sweep")
    ck("qperf: 33 to 75 messages a second in the sweep", 33 <= n <= 75, n)


def t_prfcc(e):
    """CC on USB and DIN, NRPN, 12 at once, 12 moving"""
    s, t = asked(e)
    ev = [(50, "usb", ccs([(0, 64)])), (150, "usb", ccs([(m, 10 + 9 * m) for m in range(12)]))]
    ev += [(300 + 2 * i, "usb", ccs([(m, (20 + 3 * i + 7 * m) % 128) for m in range(12)])) for i in range(60)]
    end, rows, msgs = go(e, "prf-cc", 700, ev, s, t)
    check(e, "cc usb", end, rows, msgs, base(e), moved=range(12))
    am = [(rows[i]["clk"], set(mac(m)), rows[i]["blk"] / 1.5) for i, m in amts(msgs)]
    age = [max(y - x for x, y in zip(z, z[1:])) for z in ([b for c, d, b in am if k in d and t + 300 <= c <= t + 420] for k in range(12)) if len(z) > 1]
    ck("cc usb: with 12 moving no macro waits longer than 45 ms between two values", len(age) == 12 and max(age) <= 45, [round(x) for x in age])
    ck("cc usb: at most 80 messages a second", len([1 for c, *_ in am if t + 300 <= c <= t + 420]) <= 0.6 * 80 + 2, len(am))
    midi = [(50, "be2350"), (100, "be6300620006402615"), (150, "be2400"), (200, "be247f"), (300, ccs([(m, 100 - 3 * m) for m in range(12)]).hex())]
    end, rows, msgs = go(e, "prf-din", 500, [], s, t, [x for at, h in midi for x in ("--midi", f"{h}@{int((t + at) * 1000)}k")])
    check(e, "cc din", end, rows, msgs, base(e), moved=range(12))
    k = next((k for k, r in enumerate(rows) if r["clk"] >= t + 299), 0)
    f = [ms(rows, k, i) for i, m in amts(msgs) if i >= k]
    ck("cc din: a controller's 12 at once (11.5 ms on the wire) are all told within 45 ms of the first byte", f and max(x for x in f if x < 200) <= 45, f[:6])
    v = {x["amt"][m] for x in rows for m in range(12)}
    ck("cc din: the NRPN's low bits come through", any(x & 0xfe for x in v if x), sorted(hex(x) for x in v if x & 0xff)[:4])


def t_prfmix(e):
    """one macro, three sources: the last wins, as stock's"""
    s, t = asked(e)
    ev = [(20, "press", "QPER:100M"), (60, "press", "BD"), (300, "usb", ccs([(0, 20)])), (350, "press", "PERF"), (450, "press", "BD:100M")]
    raw = [(455 + 3 * i, f"90{min(255, 10 * i):02x}") for i in range(14)] + [(549, "9000")]
    ex = [x for at, h in raw for x in ("--raw", f"{h}@{int((t + at) * 1000)}k")] + ["--qperf", f"200@{t + 200}M", "--qperf", f"202@{t + 700}M"]
    end, rows, msgs = go(e, "prf-mix", 900, ev, s, t, ex)
    check(e, "mix", end, rows, msgs, base(e), moved=(0,))
    seq = [mac(m).get(0) for _, m in amts(msgs) if 0 in mac(m)]
    at = [seq.index(v) if v in seq else None for v in (200 << 7, 0x1400)]
    ck("mix: 200 of the pot, then the CC's 20, then the pad, its 0, then the pot's 202", None not in at and at[0] < at[1] and 0 in seq[at[1]:] and seq[-1] == 202 << 7,
       [hex(v) for v in seq][:12])


def t_prfmute(e):
    """the macros muted and back"""
    s, t = asked(e)
    ev = [(30, "usb", ccs([(0, 100), (1, 50)])), (200, "press", "FUNC:120M"), (240, "press", "QPER"), (400, "press", "FUNC:120M"), (440, "press", "QPER")]
    end, rows, msgs = go(e, "prf-mute", 700, ev, s, t)
    check(e, "mute", end, rows, msgs, base(e), moved=(0, 1))
    ch = [k for k in range(1, len(rows)) if rows[k]["mute"] != rows[k - 1]["mute"]]
    ck("mute: on and off (else this shows nothing)", len(ch) == 2, len(ch))
    w = []
    for k in ch:
        i = next((i for i, m in amts(msgs) if i >= k and m[8] & 1 == rows[k]["mute"]), None)
        w.append(None if i is None else round(ms(rows, k, i), 1))
    ck("mute: told within 25 ms each time", None not in w and max(w, default=99) <= 25, w)
    ck("mute: the amounts stay", rows[-1]["amt"][:2] == [0x6400, 0x3200], rows[-1]["amt"][:2])


def t_prfdest(e):
    """ENCODER DEST"""
    s, t = asked(e)
    for n, nm in enumerate(("INT", "INT+EXT", "EXT")):
        q = ["--qperf-sweep", f"0:255:8@{t + 300}M/3333k"]
        end, rows, msgs = go(e, f"prf-dest{n}", 600, assign(20), s, t, q + X.pokes(e, s, {DEST: bytes([0x70, n, 0x4e, 0x75])}))
        cc = len(re.findall(rb"\xbe[\x23-\x2f].", go.dump))
        check(e, nm, end, rows, msgs, base(e), moved=() if n == 2 else (0, 1, 2))
        ck(f"{nm}: stock sends {'no' if not n else 'its'} CCs, and ours follow stock's amount", (cc > 0) == (n > 0) and (n == 2) == (rows[-1]["amt"][0] == 0),
           (cc, hex(rows[-1]["amt"][0])))


def t_prfstand(e):
    """amounts that stand"""
    import pj_emu as PJ
    s, t = asked(e)
    kit1 = e.peek(e.snap, X.ST_PAT + 13101 * 2 + 0x3325, 1)[0]
    st = [(20, "press", "QPER:100M"), (60, "press", "BD"), (200, "usb", ccs([(1, 77)]))]
    q = ["--qperf", f"255@{t + 170}M"]
    ev = st + [(400, "press", "BANK_A:200M"), (450, "press", "T2"), (900, "press", "BANK_A:200M"), (950, "press", "T1")]
    end, rows, msgs = go(e, "prf-kit", 1300, ev, s, t, q)
    check(e, "another kit and back", end, rows, msgs, base(e), moved=(0, 1))
    ck("another kit and back: it was", kit1 in {r["kit"] for r in rows} and rows[-1]["kit"] != kit1, sorted({r["kit"] for r in rows}))
    ck("another kit and back: the amounts stand", rows[-1]["amt"][:2] == [0x7f80, 0x4d00], [hex(x) for x in rows[-1]["amt"][:2]])
    ev = st + [(300 + 60 * i, "press", "NO") for i in range(4)] + [(640, "press", "NO:80M"), (660, "press", "PLAYMODE")]
    end, rows, msgs = go(e, "prf-reload", 1200, ev, s, t, q)
    check(e, "RELOAD KIT", end, rows, msgs, base(e), moved=(0, 1))
    ck("RELOAD KIT: the amounts stand", rows[-1]["amt"][:2] == [0x7f80, 0x4d00], [hex(x) for x in rows[-1]["amt"][:2]])
    for nm, tok in (("LOAD KIT", ["NO*4", "F+PLAYMODE", "w:200", "UP*3", "DOWN", "YES", "w:200", "DOWN", "YES", "w:600"]), ("LOAD PROJECT", PJ.seq("load", 2))):
        p, fin = PJ.presses(tok, t + 300)
        end, rows, msgs = go(e, "prf-" + nm.replace(" ", "").lower(), int(fin - t) + 400, st, s, t, q + p, step="0.5M")
        check(e, nm, end, rows, msgs, base(e), moved=(0, 1), wait=60)
        ck(f"{nm}: the amounts stand", rows[-1]["amt"][:2] == [0x7f80, 0x4d00], [hex(x) for x in rows[-1]["amt"][:2]])


def t_prfdrop(e):
    """the port gone"""
    s, t = asked(e)
    lost = 0
    for k, off in enumerate((-2.0, -0.6, -0.2, 0.2)):              # the cable gone for 10 ms around one last change
        end, rows, msgs = go(e, "prf-drop-ref", 260, [(100, "usb", ccs([(0, 99)]))], s, t)
        told = [i for i, m in amts(msgs) if mac(m).get(0)]
        at = rows[told[0] if told else 0]["clk"] + off
        end, rows, msgs = go(e, f"prf-drop-{k}", 400, [(100, "usb", ccs([(0, 99)]))], s, t, ["--usb-host-gone", f"{at:.2f}M:{at + 2:.2f}M"])
        h = base(e)
        w = None
        for i, m in amts(msgs):
            h.take(m)
            if w is None and h.a[0] == 0x6300:
                w = (rows[i]["clk"] - at) * 5
        lost += w is not None and w > 20
        print(f"    drop at {off:+} M from the message: the host has the value {w and round(w)} ms after it")
        if rows[-1]["amt"][0] == 0x6300:                           # (a drop that ate the CC itself changed nothing)
            ck(f"drop {off:+}: the host has stock's value within 400 ms", w is not None and w <= 400 and h.a[0] == 0x6300, (w, h.a[0]))
    ck("drop: at least one of them lost a message (else this shows nothing)", lost, lost)
    end, rows, msgs = go(e, "prf-gone", 900, [(20, "usb", ccs([(0, 127), (1, 77)])), (300 + HELLO, "usb", ON)], s, t, ["--usb-host-gone", f"{t + 100}M:{t + 300}M", "--midi", f"be2411@{t + 200}M"])
    check(e, "gone for 1 s, a DIN CC meanwhile", end, rows, msgs, base(e), moved=(0, 1), wait=700)
    k = next(k for k, r in enumerate(rows) if r["clk"] >= t + 300)
    f = next((m for i, m in amts(msgs) if i >= k), None)
    ck("gone: the first message after it has all 12", f is not None and len(mac(f)) == 12, f and f.hex())
    for nm, msg in (("hello", P._msg(0x3C, [1])), ("state ask", ASK)):
        s1, rows, msgs = go(e, "prf-" + nm.split()[0], 300, [(20, "usb", ccs([(3, 9)])), (150, "usb", msg)] + ([(180, "usb", ON)] if nm == "hello" else []), s, t)   # (the ask at a hello brings them)
        k = next(k for k, r in enumerate(rows) if r["clk"] >= t + 150)
        ck(f"{nm}: all 12 again", any(len(mac(m)) == 12 and mac(m)[3] == 0x900 for i, m in amts(msgs) if i >= k), len(amts(msgs)))


def t_prfbusy(e):
    """the USB MIDI sender busy while a pad comes back to 0"""
    s, t = asked(e)
    s1, rows, msgs = go(e, "prf-busy1", 100, [(20, "usb", ccs([(0, 100)]))], s, t)
    code = e.peek(s1, TRYLOCK, 4)
    s2, rows, msgs = go(e, "prf-busy2", 100, [(50, "usb", ccs([(0, 0)]))], s1, t + 100, X.pokes(e, s1, {TRYLOCK: b"\x70\0\x4e\x75"}))
    ck("busy: held: nothing goes, stock's amount is 0", not amts(msgs) and rows[-1]["amt"][0] == 0, (len(amts(msgs)), rows[-1]["amt"][0]))
    end, rows, msgs = go(e, "prf-busy3", 200, [], s2, t + 200, X.pokes(e, s2, {TRYLOCK: code}))
    # (the run starts from a snapshot, where the emulator's host connects anew after 80 ms: what goes before that is lost, and the repeat after
    # 250 ms brings it. So the send itself is read from the build's own block of the last send)
    a, p = amts(msgs), X.gsym(e, "prf")
    s3 = e.run("prf-busy4", 6, [], snap=s2, start=t + 200, save=True, extra=X.pokes(e, s2, {TRYLOCK: code})) if p else None
    owed, blk = (int.from_bytes(e.peek(s3, p + o, 4), "big") for o in (4, 16)) if p else (1, 0)
    ck("busy: free again: the 0 goes within 25 ms", not owed and 0 <= blk - rows[0]["blk"] <= 38, (owed, blk - rows[0]["blk"]))
    ck("busy: and it is there", a and mac(a[0][1]).get(0) == 0 and ms(rows, 0, a[0][0]) <= 300, a and a[0][1].hex())


def t_prfring(e):
    """the host stops reading for 1.5 s"""
    s, t, h, k1 = two(e)
    ev = [(100 + 4 * i, "usb", ccs([(m, (20 + 3 * i + 7 * m) % 128) for m in range(12)])) for i in range(90)]
    ev += [(200, "press", "BANK_A:200M"), (250, "press", "T2")]
    go.more = [TXLEVEL, X.gsym(e, "prf") + 24]
    end, rows, msgs = go(e, "prf-ring", 1000, ev, s, t, ["--usb-host-noread", f"{t + 90}M:{t + 390}M"])
    go.more = []
    top = max(r["more"][0] for r in rows)
    print(f"    ring: its fill {top} bytes at most")
    ref = rows[-1]["more"][1] - rows[0]["more"][1]
    # (the sender's 32 USB requests run out long before its 4 KB: from then on nothing of ours goes in)
    ck("ring: nothing went in for a second: the sender's tests refused our messages (else this shows nothing)", ref >= 40, ref)
    for _, m in msgs:
        h.take(m)
    ck("ring: the kit changed while nobody read", [r["kit"] for r in rows if r["clk"] < t + 390][-1] == k1)
    final(e, "ring", end, rows, h)
    k = next(k for k, r in enumerate(rows) if r["clk"] >= t + 392)
    g = Host()
    for i, m in amts(msgs):
        if rows[i]["clk"] <= t + 560:
            g.take(m)
    w = next(k for k in range(len(rows)) if rows[k]["clk"] >= t + 560)
    ck("ring: stock's amounts are here 0.8 s after the host reads again", all(a is None or a == v & ~1 for a, v in zip(g.a, rows[w]["amt"])) and g.n > 0, (g.a, rows[w]["amt"], k))


def t_prflease(e):
    """the cable moved to a host that does not ask at the hello"""
    s, t = asked(e)
    for nm, again in (("silent", False), ("asks", True)):
        ev = [(20 + 100 * i, "usb", ccs([(0, 1 + i)])) for i in range(16)] + ([(160 + HELLO, "usb", ON)] if again else [])
        end, rows, msgs = go(e, "prf-lease-" + nm, 1700, ev, s, t, ["--usb-host-gone", f"{t + 60}M:{t + 160}M"])
        hl = next((rows[i]["clk"] for i, m in msgs if m[4] == 0x35), None)
        last = max([rows[i]["clk"] for i, m in msgs if m[4] == 0x2D and m[6] in (0x18, 0x19, 0x1B)], default=0)
        ck(f"lease: {nm}: there was a hello", hl is not None and hl < t + 300, hl)
        if hl is None:
            continue
        if again:
            ck("lease: a host that asks at the hello goes on being told", last >= t + 1500, last - t)
        else:
            # (it says nothing at all here, so the Rytm says hello three times in 3 s: the 4 s count from the last one)
            hl = [rows[i]["clk"] for i, m in msgs if m[4] == 0x35][-1]
            print("    lease: hellos", [round((rows[i]["clk"] - t - 160) * 5) for i, m in msgs if m[4] == 0x35], "ms after the port's return, the last message", round((last - t - 160) * 5))
            print(f"    lease: the last message {(last - hl) * 5:.0f} ms after the last hello")
            ck("lease: a host that does not ask is told nothing from 4.2 s after the hello on", last - hl <= 840, last - hl)
            ck("lease: until then it is told as before (a host's first ask can be lost)", last - hl >= 700, last - hl)
            nav = [(50, "press", "FX"), (130, "press", "SRC")] + HOLD + [(650, "turn", ("2:+20", 3, 20))]
            s2, r2, m2 = go(e, "prf-lease-edit", 1000, nav, end, t + 1700)
            ck("lease: and the panel refuses a depth", ours(e, s2, 0) == [], ours(e, s2, 0))
            s3, r3, m3 = go(e, "prf-lease-back", 300, [(HELLO, "usb", ON)], end, t + 1700)
            ck("lease: it asks later: told again", amts(m3), len(m3))


def t_prfblips(e):
    """20 drops of 60 ms, one every 3 s, 12 macros' amounts from DIN, two of them standing"""
    s, t, h, k1 = two(e)
    n, per = 20, 600
    gone = [(200 + per * k, 212 + per * k) for k in range(n)]
    ev = [(HELLO, "usb", ON)] + [(b + HELLO, "usb", ON) for _, b in gone]
    midi = [(30, ccs([(m, 40 + m) for m in range(12)]))] + [(60 + 20 * i, ccs([(m, (30 + 5 * i + 9 * m) % 128) for m in range(2, 12)])) for i in range(per * n // 20)]
    ex = [x for a, b in gone for x in ("--usb-host-gone", f"{t + a}M:{t + b}M")] + [x for at, b in midi for x in ("--midi", f"{b.hex()}@{int((t + at) * 1000)}k")]
    end, rows, msgs = go(e, "prf-blips", per * n + 400, ev, s, t, ex, step="0.5M")
    late, bad, j, bytes_ = [], [], 0, 0
    size = [0] * (n + 1)
    for a, b in gone:
        i1 = next(k for k, r in enumerate(rows) if r["clk"] >= t + b)
        while j < len(msgs) and msgs[j][0] <= i1:
            h.take(msgs[j][1])
            j += 1
        g = next((i for i, m in amts(msgs) if i > i1 and len(mac(m)) == 12), None)
        late.append(None if g is None else round(ms(rows, i1, g)))
    for i, m in msgs:
        if m[4] == 0x2D and m[6] in (0x18, 0x19, 0x1B):
            size[min(n, max(0, int((rows[i]["clk"] - t - 200) // per)))] += len(m)
    for i, m in msgs[j:]:
        h.take(m)
    stand = [mac(m)[0] for _, m in amts(msgs) if 0 in mac(m) and mac(m)[0] != 40 << 8]
    print(f"    blips: all 12 amounts {min(x for x in late if x is not None)}..{max(x for x in late if x is not None)} ms after each return; PERF bytes a 3 s stretch {min(size[1:n])}..{max(size[1:n])}")
    ck("blips: the port dropped 20 times (else this shows nothing)", len([1 for _, m in msgs if m[4] == 0x35]) >= 19, len([1 for _, m in msgs if m[4] == 0x35]))
    ck("blips: all 12 amounts within 200 ms of each return", None not in late and max(late) <= 200, late)
    ck("blips: the standing macro was never told as anything else", not [x for x in stand if x], stand[:4])
    ck("blips: at most 2.5 kB a second of PERF messages, as without drops", max(size) <= 7500, size)
    final(e, "blips", end, rows, h)


def t_prfpanel(e):
    """PERF mode, FUNC and a pad held: RECORD copies its performance, STOP pastes, PLAY clears"""
    s, t, h, k1 = two(e)
    chord = lambda t, pad, key: [(t, "press", "FUNC:200M"), (t + 30, "press", f"{pad}:150M"), (t + 90, "press", key)]   # noqa: E731
    ev = [(20, "press", "PERF")]
    now, start = s, t
    seen = []
    for nm, pad, key in (("copy", "BD", "RECORD"), ("paste", "LT", "STOP"), ("clear", "BD", "PLAY")):
        ev += chord(150, pad, key)
        before = ours(e, now, 0)
        end, rows, msgs = go(e, "prf-panel-" + nm, 500, ev, now, start)
        for _, m in msgs:
            h.take(m)
        l = ours(e, end, 0)
        print(f"    panel: {pad} + {key}: {before} -> {l}")
        seen.append((before, l))
        final(e, f"panel {nm}", end, rows, h)
        now, start, ev = end, start + 500, []
    ck("panel: the paste made LT's performance BD's", sorted(x[3] for x in seen[1][1] if x[2] == 5) == sorted(x[3] for x in K0 if x[2] == 0), seen[1][1])
    ck("panel: the clear took BD's out", not [x for x in seen[2][1] if x[2] == 0] and seen[2][1], seen[2][1])


def t_prfown(e):
    """5A 01 03, the MIDI task's way in"""
    s, t = asked(e)
    ev = [(20 + 4 * i, "usb", P._msg(0x5A, [3, 1, (3 * i) % 128])) for i in range(60)]
    end, rows, msgs = go(e, "prf-own", 400, ev, s, t)
    check(e, "own", end, rows, msgs, base(e), moved=(0,))
    ck("own: the last one stands", rows[-1]["amt"][0] == (3 * 59 % 128) << 8, hex(rows[-1]["amt"][0]))


def t_prfoff(e):
    """unasked, off, malformed"""
    s0, t0 = X.settled(e, "prf-settle")
    ev = [(60 + 20 * i, "usb", ccs([(i, 100)])) for i in range(4)]
    end, rows, msgs = go(e, "prf-unasked", 300, ev, s0, t0)
    ck("off: not asked: stock's amounts move, nothing is sent", rows[-1]["amt"][3] == 0x6400 and not amts(msgs), (rows[-1]["amt"][:4], len(amts(msgs))))
    s, t = asked(e)
    end, rows, msgs = go(e, "prf-off", 300, [(20, "usb", OFF)] + ev, s, t)
    ck("off: 5A 01 0E 0 is answered and stops them", acks(msgs) == [0] and rows[-1]["amt"][3] == 0x6400 and not amts(msgs), (acks(msgs), len(amts(msgs))))
    end, rows, msgs = go(e, "prf-bad", 400, [(20, "usb", P._msg(0x5A, [0x0E])), (120, "usb", P._msg(0x5A, [0x0E, 2])), (220, "usb", P._msg(0x5A, [0x0E, 1, 0]))] + ev, s0, t0)
    ck("off: malformed (no mode, mode 2, a byte too many): refused, nothing sent", acks(msgs) == [1, 1, 1] and not amts(msgs), acks(msgs))


class KitHost(Host):
    """the host with its bases, the kits' depths and a kit change (core/mod/rytm_perf.h): `now()` is what plays"""
    def __init__(self):
        super().__init__()
        self.base, self.tab, self.kit, self.num, self.hold, self.kept, self.rx, self.log = {}, {}, None, None, False, {}, None, []

    def take(self, m):
        if m[4] == 0x20 and m[6] <= 12:
            (self.kept if self.hold else self.base)[m[6]] = bytes(m[7:-1])
        elif m[4] == 0x2D and m[6] == 0x18:
            super().take(m)
        elif m[4] == 0x2D and m[6] == 0x19:
            k, num, fl, n = m[7:11]
            assert len(m) == 12 + 4 * n, m.hex()
            if fl & 1:
                self.rx = (k, num, [])
            assert self.rx and self.rx[:2] == (k, num), m.hex()
            self.rx[2].extend((m[11 + 4 * i], m[12 + 4 * i] & 0x3f, m[13 + 4 * i], -m[14 + 4 * i] if m[12 + 4 * i] & 0x40 else m[14 + 4 * i]) for i in range(n))
            if fl & 2:
                self.tab[k] = (num, self.rx[2])
                if k == self.kit and not self.hold:
                    self.num = num
        elif m[4] == 0x2D and m[6] == 0x1B:
            k, num, fl = m[7:10]
            self.log.append((k, num, fl))
            if fl == 0:
                self.hold = True
                return
            if fl & 4 and self.hold:
                return
            self.kit, self.num, self.mute, self.hold = k, num, fl >> 1 & 1, False
            self.base.update(self.kept)
            self.kept = {}

    def depths(self):
        """the entries that play; None: its table is not here"""
        if self.num == 0:
            return []
        t = self.tab.get(self.kit)
        return t[1] if t and t[0] == self.num else None


FIELDS = [f"sc_fx{w}{h}" for h in "hl" for w in (38, 39, 40, 41)]


def ours(e, snap, k):
    """kit k's entries on the Sidecar's fields, as the wire has them"""
    c = X.sp_codes(e)
    fx, sf = [c[f] for f in FIELDS], [c["sc_sfx1"], c["sc_sfx2"]]
    b, r = e.peek(snap, X.LIVE_KIT0 + 2531 * k + X.PERF_LIST, 240), []
    for i in range(0, 240, 5):
        v, t, code, p = b[i] - 256 * (b[i] >> 7), b[i + 2], b[i + 3], b[i + 4]
        l = fx if t == 12 else sf if t < 12 else []
        if p < 12 and code in l:
            r.append((t, l.index(code), p, v))
    return r


def lists(e, snap, kits):
    """--poke: {kit: [(track, field, macro, depth)]} as those kits' whole PERF lists"""
    c, ed = X.sp_codes(e), {}
    for k, ents in kits.items():
        b = b"".join(bytes([d & 0xff, 0, t, c[FIELDS[f]] if t == 12 else c["sc_sfx1" if f == 0 else "sc_sfx2"], p]) for t, f, p, d in ents)
        ed[X.LIVE_KIT0 + 2531 * k + X.PERF_LIST] = b + bytes([0, 0, 0xff, 0xff, 0xff]) * (48 - len(ents))
    return ed


def base_vals(e, k, v):
    """--poke: kit k's SFX1 of each track v + t, SFX2 0"""
    return {X.LIVE_KIT0 + 2531 * k + 42 + 152 * t + 0x6d: bytes([(v + t) << 1, 0x00]) for t in range(12)}


def kit_of(e, pattern):
    return e.peek(e.snap, X.ST_PAT + 13101 * pattern + 0x3325, 1)[0]


K0 = [(0, 0, 0, 64), (0, 0, 1, -10)] + [(12, i % 8, i, 16 + i) for i in range(12)]
K1 = [(0, 0, 0, 127), (1, 1, 1, -64), (12, 6, 2, 8)]


def two(e):
    """the op on, kits 0 (A01's) and A02's with depths and values of their own, told -> (snapshot, clock, the host, A02's kit)"""
    if "two" not in _sn:
        s, t = asked(e)
        k1 = kit_of(e, 2)
        ed = {**lists(e, s, {0: K0, k1: K1}), **base_vals(e, k1, 20)}
        s1, rows, msgs = go(e, "prf-two", 1000, [(500, "usb", P._msg(0x3C, [1])), (540, "usb", ON)], s, t, X.pokes(e, s, ed))
        h = KitHost()
        for _, m in msgs:
            h.take(m)
        ck("two kits: their depths are told ahead", h.tab.get(0, (0, 0))[1] == K0 and h.tab.get(k1, (0, 0))[1] == K1, h.tab)
        _sn["two"] = (s1, t + 1000, h, k1)
    import copy
    s1, t1, h, k1 = _sn["two"]
    return s1, t1, copy.deepcopy(h), k1


def kit_check(e, what, end, rows, msgs, h, want=1, late=8.0):
    """each change of the active kit: the begin before any 0x20 of it, the end within `late` ms; at each end the host has the kit's own depths; at
    the end of the run its depths and values are the kit's"""
    ch = [k for k in range(1, len(rows)) if rows[k]["kit"] != rows[k - 1]["kit"]]
    ck(f"{what}: the kit changed", len(ch) == want, len(ch))
    grp, lens, wrong, stray, last = [], [], [], [], None
    for i, m in msgs:
        n = len(h.log)
        if m[4] == 0x20 and not h.hold and any(k - 1 <= i <= k + 12 for k in ch) and not any(g[0] <= i and g[2] == rows[i]["kit"] for g in grp):
            stray.append((rows[i]["blk"], m.hex()))
        h.take(m)
        if len(h.log) > n:
            k, num, fl = h.log[-1]
            if fl == 0:
                last = i
            elif fl & 1:
                grp.append((last, i, k))
                lens.append(ms(rows, last if last is not None else i, i))
                if h.depths() is None:
                    wrong.append((k, num, h.tab.get(k)))
    ck(f"{what}: one begin .. end a change, in the change's block (+-2)", len([g for g in grp if any(-2 <= rows[g[0]]["blk"] - rows[k]["blk"] <= 4 for k in ch)]) >= want,
       [(rows[g[0]]["blk"], rows[g[1]]["blk"], g[2]) for g in grp] + [rows[k]["blk"] for k in ch])
    print(f"    {what}: groups {[(rows[a]['blk'] - rows[0]['blk'], rows[b]['blk'] - rows[a]['blk'], 'kit', k) for a, b, k in grp]} blocks, changes {[rows[k]['blk'] - rows[0]['blk'] for k in ch]}")
    ck(f"{what}: no 0x20 of the new kit before its begin", not stray, stray[:3])
    ck(f"{what}: from begin to end at most {late} ms", lens and max(lens) <= late, lens)
    ck(f"{what}: at each end the kit's depths are here", grp and not wrong, wrong[:2])
    final(e, what, end, rows, h)


def final(e, what, end, rows, h):
    k = rows[-1]["kit"]
    ck(f"{what}: the host ends on stock's kit with its depths, in the list's order", h.kit == k and not h.hold and h.depths() == ours(e, end, k),
       (h.kit, k, h.num, h.depths(), ours(e, end, k)))
    if all(t in h.base for t in range(12)):
        own = [e.peek(end, X.LIVE_KIT0 + 2531 * k + 42 + 152 * t + 0x6d, 1)[0] >> 1 for t in range(12)]
        ck(f"{what}: and with its values", [h.base[t][0] for t in range(12)] == own, ([h.base[t][0] for t in range(12)], own))
    ck(f"{what}: the amounts and the mute are stock's", h.a == [v & ~1 for v in rows[-1]["amt"]] and h.mute == rows[-1]["mute"], (h.a, h.mute))


def t_prfkit(e):
    """another kit and back, stopped, a pot and a CC standing"""
    s, t, h, k1 = two(e)
    ev = [(20, "press", "QPER:100M"), (60, "press", "BD"), (200, "usb", ccs([(1, 77)])), (300, "press", "BANK_A:200M"), (350, "press", "T2"), (800, "press", "BANK_A:200M"), (850, "press", "T1")]
    end, rows, msgs = go(e, "prf-kits", 1200, ev, s, t, ["--qperf", f"255@{t + 170}M"])
    kit_check(e, "kit", end, rows, msgs, h, want=2)
    ck("kit: the amounts stood", rows[-1]["amt"][:2] == [0x7f80, 0x4d00], rows[-1]["amt"][:2])


def t_prfkitplay(e):
    """A02 (another kit) queued while A01 plays"""
    # (one change: some 2.7 s after it stock writes the project's copy of the kit over the live one, and with it over what this test poked there)
    s, t, h, k1 = two(e)
    ev = [(20, "usb", ccs([(0, 127), (1, 77)])), (100, "press", "PLAY"), (150, "press", "BANK_A:200M"), (200, "press", "T2")]
    end, rows, msgs = go(e, "prf-kitplay", 900, ev, s, t)
    kit_check(e, "kit playing", end, rows, msgs, h)


def t_prfreload(e):
    """RELOAD KIT, LOAD KIT, LOAD PROJECT"""
    import pj_emu as PJ
    s, t, h, k1 = two(e)
    # the depths and SFX1 of the tracks edited, then RELOAD KIT (NO + PLAYMODE): the stored kit's come back (none, 0)
    ev = [(20, "usb", ccs([(0, 127)]))] + [(50 + 60 * i, "press", "NO") for i in range(4)] + [(400, "press", "NO:80M"), (420, "press", "PLAYMODE")]
    s0, r0, m0 = go(e, "prf-rl0", 390, ev[:5], s, t, X.pokes(e, s, base_vals(e, 0, 40)))
    for _, m in m0:
        h.take(m)
    end, rows, msgs = go(e, "prf-rl1", 700, [(a - 390, b, c) for a, b, c in ev[5:]], s0, t + 390)
    h.log.clear()
    before = [k for k, (i, m) in enumerate(msgs) if m[4] == 0x2D and m[6] == 0x1B and m[9] == 0]
    for _, m in msgs:
        h.take(m)
    ck("RELOAD KIT: a begin, then the values, then the end", len(before) >= 1 and [x[2] & 5 for x in h.log[:2]] == [0, 1], h.log)
    ck("RELOAD KIT: it changed the kit (else this shows nothing)", ours(e, end, 0) != K0 or e.peek(end, X.LIVE_KIT0 + 42 + 0x6d, 1)[0] >> 1 != 40)
    if before:
        x = [m for _, m in msgs[:before[0]] if m[4] == 0x20 and m[6] < 12 and m[7] != 40 + m[6]]
        ck("RELOAD KIT: no value of the loaded kit before the begin", not x, [m.hex() for m in x][:3])
        a = msgs[before[0]][0]
        b = next((i for i, m in msgs[before[0]:] if m[4] == 0x2D and m[6] == 0x1B and m[9] & 1), None)
        print(f"    RELOAD KIT: begin to end {b and ms(rows, a, b):.1f} ms")
        ck("RELOAD KIT: from begin to end at most 40 ms", b is not None and ms(rows, a, b) <= 40, b and ms(rows, a, b))
    final(e, "RELOAD KIT", end, rows, h)
    for nm, tok in (("LOAD KIT", ["NO*4", "F+PLAYMODE", "w:200", "UP*3", "DOWN", "YES", "w:200", "DOWN", "YES", "w:600"]), ("LOAD PROJECT", PJ.seq("load", 2))):
        s, t, h, k1 = two(e)
        p, fin = PJ.presses(tok, t + 100)
        end, rows, msgs = go(e, "prf-d" + nm.replace(" ", "").lower(), int(fin - t) + 400, [(20, "usb", ccs([(1, 77)]))], s, t, p, step="0.5M")
        h.log.clear()
        for _, m in msgs:
            h.take(m)
        ck(f"{nm}: a begin and an end", [x[2] & 1 for x in h.log if not x[2] & 4][:2] == [0, 1], h.log[:4])
        final(e, nm, end, rows, h)
        bad = [k for k in range(128) if [x for x in (h.tab.get(k) or (0, []))[1]] != ours(e, end, k)]
        ck(f"{nm}: every kit's depths here are the Rytm's, 2 s after it", not bad, bad[:8])


HOLD = [(300, "press", "PERF:900M"), (500, "press", "BD:700M")]


def t_prfedit(e):
    """a depth on the panel: PERF + BD (macro 1) held and a knob turned"""
    import sfu_emu as F
    s, t = asked(e)
    for nm, nav, knob, want in (("SFX1", [(50, "press", "BD"), (130, "press", "AMP"), (210, "press", "AMP")], 0, (0, 0)),
                                ("P2", [(50, "press", "FX"), (130, "press", "SRC")], 2, (12, 0)), ("P5", [(50, "press", "FX"), (130, "press", "SRC")], 5, (12, 5))):
        for d in ("+20", "-20"):
            go.more = [((X.LIVE_KIT0 + X.PERF_LIST) & ~3) + 4 * i for i in range(61)]     # the kit's list
            end, rows, msgs = go(e, f"prf-edit-{nm}{d}", 1000, nav + HOLD + [(650, "turn", (f"{knob}:{d}", 3, 20))], s, t)
            go.more = []
            h = KitHost()
            for _, m in msgs:
                h.take(m)
            l = ours(e, end, 0)
            ck(f"edit {nm} {d}: the entry is made: macro 1, a depth {'above' if d == '+20' else 'below'} 0", len(l) == 1 and l[0][:3] == (*want, 0) and (l[0][3] > 0) == (d == "+20"), l)
            ck(f"edit {nm} {d}: the host has it", l and h.tab.get(0, (0, 0))[1] == l, h.tab.get(0))
            f = [k for k in range(1, len(rows)) if rows[k]["more"] != rows[k - 1]["more"] and rows[k]["clk"] >= t + 640]
            w = [next((ms(rows, k, i) for i, m in msgs if i >= k and m[4] == 0x2D and m[6] == 0x19), None) for k in f]
            ck(f"edit {nm} {d}: each step told within 25 ms of its place in the list", w and None not in w and max(w) <= 25, w)
            if nm == "SFX1" and d == "+20":
                s2, r2, m2 = go(e, "prf-edit-back", 700, [(100, "press", "PERF:500M"), (200, "press", "BD:380M"), (300, "turn", (f"{knob}:-20", 8, 20))], end, t + 1000)
                for _, m in m2:
                    h.take(m)
                l2 = ours(e, s2, 0)
                ck("edit: turned back past 0: the host follows", l2 != l and (not l2 or l2[0][3] <= 0) and h.tab.get(0, (0, 0))[1] == l2 and h.depths() == l2, (h.tab.get(0), l2))
    s0, t0 = X.settled(e, "prf-settle")
    end, rows, msgs = go(e, "prf-edit-off", 1000, [(50, "press", "FX"), (130, "press", "SRC")] + HOLD + [(650, "turn", ("2:+20", 3, 20))], s0, t0)
    ck("edit: not asked: refused, as before", ours(e, end, 0) == [], ours(e, end, 0))
    s1, r1, m1 = go(e, "prf-edit-offs", 100, [(20, "usb", OFF)], s, t)
    end, rows, msgs = go(e, "prf-edit-off2", 1000, [(50, "press", "FX"), (130, "press", "SRC")] + HOLD + [(650, "turn", ("2:+20", 3, 20))], s1, t + 100)
    ck("edit: switched off again: refused", ours(e, end, 0) == [], ours(e, end, 0))


PUSH_AT = {"push, no entry": (700, 60, ()), "push again": (900, 60, ()), "push, a third": (1100, 60, ()), "push + turn": (1300, 100, (1330,)),
           "long push": (1600, 300, ()), "push + turn, no entry": (2100, 100, (2130,)), "push after it": (2400, 60, ())}


def push_run(e, nm, key, which, nav, knob, s, t, codes):
    """a pad held under PERF / SCNE and the knob pushed in every way -> {gesture: (before, while down, after the release)}: the pad's entries of
    `codes` [(track, code)] in the kit's list, None or the value; the rows, the messages, the end snapshot"""
    a0 = X.LIVE_KIT0 + which
    ev = nav + [(300, "press", f"{key}:2400M"), (500, "press", "BD:2100M")]
    for at, d, turns in PUSH_AT.values():
        ev += [(at, "press", f"PUSH_{'ABCDEFGH'[knob]}:{d}M")] + [(x, "turn", (f"{knob}:+20", 3, 10)) for x in turns]
    go.more = [(a0 & ~3) + 4 * i for i in range(61)]
    end, rows, msgs = go(e, nm, 2650, sorted(ev, key=lambda x: x[0]), s, t, step="1M")
    go.more = []

    seen = set()

    def look(clk):
        b = b"".join(v.to_bytes(4, "big") for v in next(r for r in rows if r["clk"] >= t + clk)["more"])[a0 & 3:]
        n = [i for i in range(0, 240, 5) if b[i + 4] == 0 and (b[i + 2], b[i + 3]) in codes]
        if clk < 700:                    # (the kit's own locks of the stock parameters beside the knob's)
            seen.update(b[i + 3] for i in n)
        r = [b[i] - 256 * (b[i] >> 7) for i in n if b[i + 3] not in seen]
        return r[0] if len(r) == 1 else r or None
    got = {k: (look(at - 10), look(at + d - 8), look(at + d + 60)) for k, (at, d, _) in PUSH_AT.items()}
    return got, rows, msgs, end


def shape(got):
    """what a gesture does to the entry, whatever its value"""
    return {k: tuple("-" if x is None else "0" if x == 0 else "set" for x in v) for k, v in got.items()}


def t_prfpush(e):
    """A knob pushed with a pad held, PERF and SCNE: a stock parameter's entry after the press and after the release, then the same on SFX1, P2, P4"""
    s, t = asked(e)
    c = X.sp_codes(e)
    fx, amp = [(50, "press", "FX"), (130, "press", "SRC")], [(50, "press", "BD"), (130, "press", "AMP"), (210, "press", "AMP")]
    for key, which in (("PERF", X.PERF_LIST), ("SCNE", X.SCENE_LIST)):
        want = None
        # (the stock FX parameter: DELAY's knob E, FEEDBACK; the stock sound parameter: AMP's knob A... D, HOLD, its value not 0)
        for nm, nav, knob, codes in (("stock FX", fx + [(210, "press", "SRC")], 4, [(12, k) for k in range(42)]),
                                     ("stock AMP", amp[:2], 2, [(0, k) for k in range(42)]),
                                     ("SFX1", amp, 0, [(0, c["sc_sfx1"])]), ("P2", fx, 2, [(12, c["sc_fx38h"])]), ("P4", fx, 4, [(12, c["sc_fx39h"])])):
            got, rows, msgs, end = push_run(e, f"prf-push-{key}-{nm.replace(' ', '')}", key, which, nav, knob, s, t, codes)
            print(f"    {key} {nm}:")
            for k, v in got.items():
                print(f"        {k:24s} before {v[0]}, down {v[1]}, released {v[2]}")
            if nm.startswith("stock"):
                want = want or shape(got)
                ck(f"push {key} {nm}: stock makes the entry at the press where there is none, and takes one away at the release of a push without a turn", shape(got) == want and
                   {k: (v[0] != "-", v[2] != "-") for k, v in want.items()} == PUSH_WANT, got)
                continue
            # (where the entry is there and not turned stock's value may be 0 or not: only its presence is compared)
            gone = {k: tuple(x is not None for x in v) for k, v in got.items()}
            ck(f"push {key} {nm}: the entry comes and goes as a stock parameter's", gone == {k: tuple(x != "-" for x in v) for k, v in want.items()}, got)
            a = [k for k in range(1, len(rows)) if any(r != q for r, q in zip(rows[k]["more"], rows[k - 1]["more"]))]
            if key == "PERF":
                h = KitHost()
                for _, m in msgs:
                    h.take(m)
                ck(f"push {key} {nm}: the host has no depth left", ours(e, end, 0) == [] and h.depths() == [], (ours(e, end, 0), h.tab.get(0)))
                w = [next((ms(rows, k, i) for i, m in msgs if i >= k and m[4] == 0x2D and m[6] == 0x19), None) for k in a]
                ck(f"push {key} {nm}: each change of the list told within 25 ms", len(w) >= 8 and None not in w and max(w) <= 25, w)
                print(f"        told after at most {max(x for x in w if x is not None):.1f} ms ({len(w)} changes)")
            else:
                tr, b = codes[0][0], 7 if nm == "SFX1" else 7 + (4 if nm == "P2" else 6)
                v = [m[b] for _, m in msgs if m[4] == 0x20 and m[6] == tr]
                ck(f"push {key} {nm}: the host plays the lock, then the parameter's own value again", 80 in v and v[-1] == 0, v)


# the entry before a gesture and after its release
PUSH_WANT = {"push, no entry": (False, True), "push again": (True, False), "push, a third": (False, True), "push + turn": (True, True), "long push": (True, False),
             "push + turn, no entry": (False, True), "push after it": (True, False)}


def t_prfpushmore(e):
    """The second push of a knob with an entry, three more ways: the pad let go before the encoder, the page changed while it is pushed, the sequencer
    playing. The entry stays or goes as a stock parameter's"""
    s, t = asked(e)
    c = X.sp_codes(e)
    fx, amp = [(50, "press", "FX"), (130, "press", "SRC")], [(50, "press", "BD"), (130, "press", "AMP"), (210, "press", "AMP")]
    ways = {"padfirst": (300, 200, []), "page": (900, 300, [(800, "press", "LFO")]), "playing": (900, 60, [(20, "press", "PLAY")])}
    for key, which in (("PERF", X.PERF_LIST), ("SCNE", X.SCENE_LIST)):
        for way, (pad, d, more) in ways.items():
            want = None
            for nm, nav, knob, track, codes in (("stock", fx + [(210, "press", "SRC")], "E", 12, set(range(42))), ("P4", fx, "E", 12, {c["sc_fx39h"]}),
                                                ("SFX1", amp, "A", 0, {c["sc_sfx1"]})):
                ev = nav + [(300, "press", f"{key}:1300M"), (500, "press", f"BD:{pad}M"), (580, "press", f"PUSH_{knob}:60M"), (700, "press", f"PUSH_{knob}:{d}M")] + more
                a0 = X.LIVE_KIT0 + which
                go.more = [(a0 & ~3) + 4 * i for i in range(61)]
                end, rows, msgs = go(e, f"prf-pmore-{key}-{way}-{nm}", 1250, sorted(ev, key=lambda x: x[0]), s, t, step="1M")
                go.more = []

                def has(clk):
                    b = b"".join(v.to_bytes(4, "big") for v in next(r for r in rows if r["clk"] >= t + clk)["more"])[a0 & 3:]
                    return {b[i + 3] for i in range(0, 240, 5) if b[i + 4] == 0 and b[i + 2] == track} & codes
                got = tuple(bool(has(x) - has(570)) for x in (690, 700 + d - 8, 700 + d + 80))
                want = want or got
                print(f"    {key}, {way}, {nm}: an entry before the push {got[0]}, held {got[1]}, after the release {got[2]}")
                ck(f"pushmore {key} {way}: {nm}: an entry before the push" + ("" if nm == "stock" else ", then as stock's"), got[0] and got == want, (got, want))
                if key == "PERF" and nm != "stock":
                    h = KitHost()
                    for _, m in msgs:
                        h.take(m)
                    ck(f"pushmore {key} {way}: {nm}: the host's table is the Rytm's", h.tab.get(0, (0, []))[1] == ours(e, end, 0), (h.tab.get(0), ours(e, end, 0)))


def t_prfpushbox(e):
    """The screen after a push took the entry away: the box and the LOCKS count gone, as if nothing was pushed; an entry nobody plays (no host asked) goes too"""
    import sfu_emu as F
    s, t = asked(e)
    c = X.sp_codes(e)
    fx, amp = [(50, "press", "FX"), (130, "press", "SRC")], [(50, "press", "BD"), (130, "press", "AMP"), (210, "press", "AMP")]
    for key in ("PERF", "SCNE"):
        hold = [(300, "press", f"{key}:1300M"), (500, "press", "BD:1050M")]
        for nm, nav, knob in (("SFX1", amp, "A"), ("P4", fx, "E"), ("stock", fx + [(210, "press", "SRC")], "E")):
            lit = []
            for n in range(3):
                x = f"prf-pbox-{key}-{nm}-{n}"
                go(e, x, 1400, nav + hold + [(700 + 200 * i, "press", f"PUSH_{knob}:60M") for i in range(n)], s, t, step="20M")
                lit.append(F.png_lit(os.path.join(e.out, x + ".png")))
            ck(f"pushbox {key} {nm}: one push changes the screen, a second gives it back (the box, the value, the LOCKS count)", lit[1] != lit[0] and lit[2] == lit[0],
               (lit[1] != lit[0], lit[2] == lit[0]))
    s0, t0 = X.settled(e, "prf-settle")
    ents = X.pokes(e, s0, X.sp_entries(e, s0, X.PERF_LIST, [(0x1000, 0, c["sc_sfx1"], 0)]))
    end, rows, msgs = go(e, "prf-pbox-old", 1000, amp + HOLD + [(700, "press", "PUSH_A:60M")], s0, t0, ents)
    ck("pushbox: a depth no host plays (a 0.6.0 kit's): a push takes it away", ours(e, end, 0) == [], ours(e, end, 0))


def t_prfpushtype(e):
    """TYPE, ROUT, BASE and WID pushed under a pad: refused, and the entry of the stock FX parameter whose code stock takes for them stays"""
    s, t = asked(e)
    for key, which in (("PERF", X.PERF_LIST), ("SCNE", X.SCENE_LIST)):
        for page, code in (("SRC", 29), ("SMPL", 0)):
            ev = [(50, "press", "FX"), (130, "press", page), (300, "press", f"{key}:1300M"), (500, "press", "BD:1000M")]
            if page == "SMPL":
                ev.insert(2, (210, "press", page))       # REVERB first, SEND FX 2 behind it
            ev += [(700 + 100 * i, "press", f"PUSH_{k}:60M") for i, k in enumerate("ABGH")]
            end, rows, msgs = go(e, f"prf-ptype-{key}-{page}", 1200, ev, s, t, X.pokes(e, s, X.sp_entries(e, s, which, [(0x1000, 12, code, 0)])), step="20M")
            b = e.peek(end, X.LIVE_KIT0 + which, 240)
            l = [b[i] for i in range(0, 240, 5) if tuple(b[i + 2:i + 5]) == (12, code, 0)]
            ck(f"pushtype {key} {page}: the stock parameter's entry (code {code}) stays", l == [0x10], l)


def t_prfpushsave(e):
    """A depth taken away with a push, the project saved and loaded again: it stays away, the others stay"""
    import pj_emu as PJ
    s, t = asked(e)
    go.kw = dict(card=U.card_copy(e, "prf-psave"))
    kit = [(0, 0, 0, 30), (12, 1, 0, 40), (12, 1, 1, 41), (3, 1, 2, -5)]     # P4 (sc_fx39h) under macros 1 and 2, SFX1 / SFX2
    rest = [x for x in kit if x != (12, 1, 0, 40)]
    ev = [(50, "press", "FX"), (130, "press", "SRC")] + HOLD + [(700, "press", "PUSH_E:60M")]
    s1, rows, msgs = go(e, "prf-psave-rm", 1300, ev, s, t, X.pokes(e, s, lists(e, s, {0: kit})), step="1M")
    h = KitHost()
    for _, m in msgs:
        h.take(m)
    ck("pushsave: only macro 1's depth on P4 goes, the host follows", ours(e, s1, 0) == rest and h.depths() == rest, (ours(e, s1, 0), h.depths()))
    t += 1300
    for nm in ("saved", "loaded"):       # (SAVE PROJECT AS 003, then LOAD PROJECT of it, another list in the live kit before the load)
        wipe = []
        if nm == "loaded":
            wipe = X.pokes(e, s1, lists(e, s1, {0: [(5, 0, 5, 55)]}))
        tok = PJ.HOME + ["UP*2"] + (["DOWN"] if nm == "saved" else []) + ["YES", "F+UP*16"] + PJ.dn(3) + ["YES", "w:300", "YES", "w:4000"]
        p, fin = PJ.presses(tok, t + 100)
        s1, rows, msgs = go(e, "prf-psave-" + nm, int(fin - t), [], s1, t, wipe + p, step="2M")
        t = int(fin)
        for _, m in msgs:
            h.take(m)
        ck(f"pushsave: {nm}: the same depths", ours(e, s1, 0) == rest and h.depths() == rest, (ours(e, s1, 0), h.depths()))
        if nm == "loaded":
            ck("pushsave: the load changed the kit (else this shows nothing)", [m for _, m in msgs if m[4] == 0x2D and m[6] == 0x1B and m[9] == 0])
    go.kw = {}


def t_prftables(e):
    """the other kits' lists"""
    s, t, h, k1 = two(e)
    big = [(i % 12, i // 12 % 2, i % 12, (i * 7) % 255 - 127 or 1) for i in range(48)]
    ed = lists(e, s, {k1: [], 90: big, 127: K1})
    end, rows, msgs = go(e, "prf-tables", 900, [], s, t, X.pokes(e, s, ed))
    n = [i for i, m in msgs if m[4] == 0x2D and m[6] == 0x19]
    for _, m in msgs:
        h.take(m)
    ck("tables: a kit cleared, one with 48 entries, the last kit: all told", h.tab.get(k1) == (0, []) and h.tab.get(90, (0, 0))[1] == big == ours(e, end, 90) and h.tab.get(127, (0, 0))[1] == K1,
       (h.tab.get(k1), h.tab.get(127)))
    print(f"    tables: the last of them {n and ms(rows, 0, n[-1]):.0f} ms after the change")
    s2, rows, msgs = go(e, "prf-tables-again", 500, [(20, "usb", ON)], end, t + 900)
    g = KitHost()
    for _, m in msgs:
        g.take(m)
    ck("tables: a host that starts again and asks has them all, the active kit and its depths within 2.4 s", {k: v for k, v in g.tab.items() if v[1]} == {k: v for k, v in h.tab.items() if v[1]}
       and g.depths() == ours(e, s2, 0) and g.kit == 0, (sorted(g.tab), sorted(h.tab), g.kit))
    first = next((m[7] for i, m in msgs if m[4] == 0x2D and m[6] == 0x19), None)
    ck("tables: the active kit's first", first == 0, first)


def t_prfkitdrop(e):
    """a kit change and the port"""
    s, t, h0, k1 = two(e)
    import copy
    ev = [(100, "press", "BANK_A:200M"), (150, "press", "T2")]
    h = copy.deepcopy(h0)
    end, rows, msgs = go(e, "prf-kd-gone", 900, ev, s, t, ["--usb-host-gone", f"{t + 80}M:{t + 330}M"])
    for _, m in msgs:
        h.take(m)
    ck("drop: the kit changed while the port was down", rows[-1]["kit"] == k1 and [r["kit"] for r in rows if r["clk"] < t + 330][-1] == k1)
    final(e, "a kit change without a port", end, rows, h)
    end, rows, msgs = go(e, "prf-kd-ref", 400, ev, s, t)
    at = next((r["clk"] for a, r in zip(rows, rows[1:]) if r["kit"] != a["kit"]), t + 200)
    lost = 0
    for k, off in enumerate((-1.2, -0.4, 0.1)):
        h = copy.deepcopy(h0)
        end, rows, msgs = go(e, f"prf-kd-{k}", 900, ev, s, t, ["--usb-host-gone", f"{at + off:.2f}M:{at + off + 2:.2f}M"])
        for _, m in msgs:
            h.take(m)
        grp = [x for x in h.log if x[2] == 0 and x[0] == k1]
        lost += len([x for x in h.log if x[0] == k1 and not x[2] & 4]) != 2
        final(e, f"a drop of 10 ms at {off:+} M from the change", end, rows, h)
    print(f"    drop: {lost} of 3 disturbed the group")


def t_prfpdbox(e):
    """the box of a depth under PERF + BD: SFX1's as a stock parameter's"""
    import sfu_emu as F
    s, t = asked(e)
    code = X.sp_codes(e)["sc_sfx1"]
    nav = [(50, "press", "BD"), (150, "press", "AMP"), (230, "press", "AMP"), (300, "press", "PERF:900M"), (500, "press", "BD:700M")]
    lit = {}
    for nm, ents in (("none", []), ("ours", [(0, 0, code, 0)]), ("deep", [(0x1000, 0, code, 0)])):
        go(e, "prf-box-" + nm, 1000, nav, s, t, X.pokes(e, s, X.sp_entries(e, s, X.PERF_LIST, ents)) if ents else [])
        lit[nm] = F.png_lit(os.path.join(e.out, f"prf-box-{nm}.png"))
    knobs = len(lit["none"]) * 5 // 6
    d = sum(a != b for x, y in zip(lit["none"][:knobs], lit["ours"][:knobs]) for a, b in zip(x, y))
    ck("box: an entry of depth 0 on SFX1 shows on its knob (its value is the knob's own: only the box differs)", d > 0, d)
    s0, t0 = X.settled(e, "prf-settle")
    for nm, ents in (("none0", []), ("ours0", [(0, 0, code, 0)])):
        go(e, "prf-box-" + nm, 1000, nav, s0, t0, X.pokes(e, s0, X.sp_entries(e, s0, X.PERF_LIST, ents)) if ents else [])
        lit[nm] = F.png_lit(os.path.join(e.out, f"prf-box-{nm}.png"))
    d = sum(a != b for x, y in zip(lit["none0"][:knobs], lit["ours0"][:knobs]) for a, b in zip(x, y))
    ck("box: no host asked: none, as the depth does not play", d == 0, d)


def t_prfload(e):
    """a busy project"""
    import skips_emu as S
    st = {k: (n, c) for k, n, c, *_ in S.level_states(e, "A")}
    s, c = st["play"]
    s1 = e.run("prf-load-on", 60, [(20, "usb", ON)], save=True, snap=s, start=c)
    c += 60
    ev = [(20 + 2 * i, "usb", ccs([(m, (20 + 3 * i + 7 * m) % 128) for m in range(12)])) for i in range(150)]
    end, rows, msgs = go(e, "prf-load-cc", 420, ev, s1, c)
    h = Host()
    h.a, h.mute = [0] * 12, 0
    check(e, "A, 12 encoders", end, rows, msgs, h, wait=100, moved=range(12))
    n = len([1 for i, _ in amts(msgs) if c + 20 <= rows[i]["clk"] <= c + 320]) / 1.5
    print(f"    A, 12 encoders: {n:.0f} messages a second")
    ck("A, 12 encoders: 20 or more a second", n >= 20, n)
    q = ["--qperf-sweep", f"0:255:4@{c + 260}M/3333k", "--qperf-sweep", f"255:0:4@{c + 500}M/3333k"]
    end, rows, msgs = go(e, "prf-load-qp", 800, assign(20), s1, c, q)
    h = Host()
    h.a, h.mute = [0] * 12, 0
    check(e, "A, QUICK PERF", end, rows, msgs, h, wait=100, moved=(0, 1, 2))
    n = len([1 for i, _ in amts(msgs) if c + 260 <= rows[i]["clk"] <= c + 460]) / 1.0
    print(f"    A, QUICK PERF: {n:.0f} messages a second")
    ck("A, QUICK PERF: 20 or more a second", n >= 20, n)


def t_prfbusyt(e):
    """busy projects A and B in the timing emulator (the UI task has what the interrupt leaves): the rate and the wait"""
    import skips_emu as S
    shim, k = S.cost_shim(e), S.HT_SC
    for proj in ("A", "B"):
        st = {n: (x, c) for n, x, c, *_ in S.level_states(e, proj)}
        s, c = st["play"]
        s0 = e.run(f"prf-bt-on{proj}", 60, [(20, "usb", ON)], save=True, snap=s, start=c)
        s1 = e.run(f"prf-bt-as{proj}", 300, assign(20), save=True, snap=s0, start=c + 60)
        for nm, snap, at, ev, ex in (
                ("12 encoders", s0, c + 60, [((100 + 2 * i) * k, "usb", ccs([(m, (20 + 3 * i + 7 * m) % 128) for m in range(12)])) for i in range(150)], []),
                ("QUICK PERF", s1, c + 360, [], [x for j in range(3) for x in ("--qperf-sweep", f"{255 * (j & 1)}:{255 * (1 - (j & 1))}:6@{int((c + 360 + (100 + 142 * j) * k) * 1000)}k/{int(3333 * k)}k")])):
            real, U.EMU, go.env = U.EMU, shim, {"DTEMU_TIMING": "exact"}
            try:
                end, rows, msgs = go(e, f"prf-bt-{proj}-{nm[:2]}", int(560 * k), ev, snap, at, ex, step=f"{0.12 * k:.4f}M")
            finally:
                U.EMU, go.env = real, {}
            h = Host()
            h.a, h.mute = [0] * 12, 0
            for _, m in amts(msgs):
                h.take(m)
            w = [x for x in waits(rows, msgs) if x is not None]
            i = [i for i, m in amts(msgs) if len(mac(m)) < 12 or nm != "QUICK PERF"]
            i = [x for x in i if any(r["amt"] != rows[0]["amt"] for r in rows[max(0, x - 40):x + 1])]
            n = (len(i) - 1) * 1000 / max(1, ms(rows, i[0], i[-1]))
            print(f"    {proj}, {nm}: {n:.0f} messages a second, a change's wait mean {sum(w) / len(w):.0f} ms, longest {max(w):.0f} ms")
            ck(f"{proj}, {nm}: 20 or more a second", n >= 20, n)
            ck(f"{proj}, {nm}: a change waits 100 ms at most", max(w) <= 100, max(w))
            ck(f"{proj}, {nm}: the host ends with stock's amounts", h.a == [v & ~1 for v in rows[-1]["amt"]])


def everything(e, proj, prf=True):
    """the timing tests' worst case, playing: the owners (0F), the FX report with the Rytm's own FX running (6D 2) and, prf, the PERF amounts -> (snapshot, clock)"""
    import own_emu as W
    import skips_emu as S
    if proj == "dense":
        s, c = W.full(e)
        ex = W.tempo(e, s, 200)
    else:
        st = {n: (x, c) for n, x, c, *_ in S.level_states(e, proj)}
        (s, c), ex = st["stop"], []
    ev = [(20, "usb", W.ON)] + ([(24, "usb", ON)] if prf else []) + [(130, "usb", P._msg(0x5A, [0x6D, 2])), (200, "press", "PLAY")]
    ev += [(430, "usb", W.ON)] + ([(434, "usb", ON)] if prf else [])     # (after the last hello of this link, as the Pi does: else both end 4 s later)
    s = e.run(f"prf-all-{proj}{int(prf)}", 460, ev, snap=s, start=c, save=True, extra=ex)
    m = [x for x in e.sent if x[4] == 0x2D]
    ck(f"{proj}: the FX report and the owners{' and PERF' if prf else ''} are on (else this shows nothing)", any(x[6] == 0x6E for x in m) and any(x[6] == 0x1A for x in m) and
       (not prf or any(x[6] == 0x18 for x in m)), sorted({x[6] for x in m}))
    return s, c + 460


def t_prfowner(e):
    """how late the owner messages leave, in the timing emulator, with the FX report, without PERF and with 12 macros moving"""
    import own_emu as W
    import skips_emu as S
    shim, k = S.cost_shim(e), S.HT_SC
    ref = X.gsym(e, "vo")
    for proj in ("dense", "A", "B"):
        for prf in (False, True):
            s, c = everything(e, proj, prf)
            ev = [((20 + 2 * i) * k, "usb", ccs([(m, (20 + 3 * i + 7 * m) % 128) for m in range(12)])) for i in range(290)]
            real, U.EMU = U.EMU, shim
            run0 = e.run
            e.run = lambda *a, env=None, **kw: run0(*a, env={**(env or {}), "DTEMU_TIMING": "exact"}, **kw)
            try:
                end, rows, msgs = W.go(e, f"prf-ow-{proj}{int(prf)}", int(620 * k), ev, s, c, step=f"{0.06 * k:.4f}M")
            finally:
                U.EMU, e.run = real, run0
            ch = [x for x in W.changes(rows) if rows[-1]["blk"] - x[1] > 8]       # (one in the run's last blocks is still waiting)
            print("    untold:", [(x[1] - rows[0]["blk"], x[2]) for x in ch if not any(W.s14((m[8] << 7 | m[9]) - x[1]) in (0, -1) for i, m in W.owns(msgs) if not m[7] & 0x40)], "of", rows[-1]["blk"] - rows[0]["blk"], "blocks")
            w = {}
            for i, m in W.owns(msgs):
                b = m[8] << 7 | m[9]
                if not m[7] & 0x40 and any(x[0] <= i and W.s14(b - x[1]) in (0, -1) for x in ch):
                    d = W.s14((rows[i]["blk"] - 1) - b)
                    w[d] = w.get(d, 0) + 1
            f = [int.from_bytes(e.peek(end, ref + o, 4), "big") - int.from_bytes(e.peek(s, ref + o, 4), "big") for o in (28, 32)]
            print(f"    {proj}, PERF {'on, 12 macros moving' if prf else 'off, the same CCs'}: {len(ch)} changes, waits in blocks {dict(sorted(w.items()))}, the sender busy {f[0]} times, given up {f[1]}")
            ck(f"{proj}, PERF {'on' if prf else 'off'}: every change told by the interrupt, 5 blocks at most (+-1: the reading)", sum(w.values()) >= len(ch) - 1 and max(w, default=99) <= 6 and not f[1], (w, len(ch)))


WORD = 20                    # BD's sound word the stock entries move (the audio table's word 26 + 42 x track + code)
EFFW = 0x8000f774 + 52 + 2 * WORD


def t_prfrec(e):
    """the messages of QUICK PERF, a pad, CCs, a mute and a kit change, and a stock parameter beside them"""
    out = os.environ.get("PERF_REC")
    s, t = asked(e)
    k1, c = kit_of(e, 2), X.sp_codes(e)
    d0, d1 = [(0, 64), (1, -30), (2, 100)], [(1, 90), (0, -40)]
    ed = {}
    for k, d, v in ((0, d0, 30), (k1, d1, 30)):
        ents = [(x, 0, c["sc_sfx1"], m) for m, x in d] + [(x, 0, WORD, m) for m, x in d]
        ed[X.LIVE_KIT0 + 2531 * k + X.PERF_LIST] = b"".join(bytes([x & 0xff, 0, tr, code, m]) for x, tr, code, m in ents) + bytes([0, 0, 0xff, 0xff, 0xff]) * (48 - len(ents))
        ed[X.LIVE_KIT0 + 2531 * k + 42 + 0x6d] = bytes([v << 1, 0])
        ed[X.LIVE_KIT0 + 2531 * k + 42 + 20 + 2 * WORD] = bytes([v, 0])
    # (stock makes its audio table of the active kit's list at a load: kit 0's is poked, A02's kit's it makes itself)
    for i, (m, x) in enumerate(d0):
        ed[0x8000ebbc + 4 * i] = bytes([x & 0xff, 0, 0, 26 + WORD])
        ed[0x8000ec7c + i] = bytes([m])
    ev = [(380, "press", "BD"), (600, "press", "QPER:100M"), (640, "press", "BD"), (1300, "usb", ccs([(1, 80)])), (1500, "press", "PERF"), (1600, "press", "RS:60M"),
          (1750, "press", "FUNC:100M"), (1780, "press", "QPER"), (1900, "press", "FUNC:100M"), (1930, "press", "QPER"), (2100, "press", "BANK_A:120M"), (2140, "press", "T2"),
          (2300, "press", "BD")]
    raw = [(1605 + 3 * i, f"92{min(255, 25 * i):02x}") for i in range(12)] + [(1659, "9200")]
    q = ["--qperf-sweep", f"0:255:8@{t + 800}M/3333k", "--qperf-sweep", f"255:100:8@{t + 1000}M/3333k"] + [x for at, h in raw for x in ("--raw", f"{h}@{int((t + at) * 1000)}k")]
    go.more = [EFFW & ~3]
    end, rows, msgs = go(e, "prf-rec", 2500, ev, s, t, q + X.pokes(e, s, ed))
    go.more = []
    b0 = rows[0]["blk"]
    lines = [f"# prf_emu.py prfrec: <block> M <message> (Rytm -> host); <block> W <a stock parameter with SFX1's base and depths, x 256>"]
    k = 0
    for i, r in enumerate(rows):
        while k < len(msgs) and msgs[k][0] <= i:
            m = msgs[k][1]
            if (m[4] == 0x20 and m[6] == 0) or (m[4] == 0x2D and m[6] in (0x18, 0x19, 0x1B)):
                lines.append(f"{r['blk'] - b0} M {m.hex()}")
            k += 1
        # (the median of three: a sample inside the audio interrupt can find the table half made, the base without the macros)
        w = sorted(x["more"][0] >> (0 if EFFW & 2 else 16) & 0xffff for x in (rows[max(0, i - 1)], r, rows[min(len(rows) - 1, i + 1)]))[1]
        if not i or r["blk"] != rows[i - 1]["blk"]:
            lines.append(f"{r['blk'] - b0} W {w}")
    ws = {int(x.split()[2]) for x in lines[1:] if " W " in x}
    ck("rec: the stock parameter moved over its whole range", len(ws) > 100, len(ws))
    if out:
        open(out, "w").write("\n".join(lines) + "\n")
        print(f"    {out}: {len(lines)} lines, {len([1 for x in lines if ' M ' in x])} messages")


TESTS = {k[2:]: v for k, v in list(globals().items()) if k.startswith("t_")}


def main():
    names = [n for n in TESTS if n not in ("prfrec", "prfbusyt", "prfowner", "prfblips")] if sys.argv[2:] == ["all"] else sys.argv[2:]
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
