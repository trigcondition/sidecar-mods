#!/usr/bin/env python3
"""Emulator tests of 0026's source banks (1038): GRANULAR SRC / WAVETABLE TBL / MULTISAMPLE INST as one 14-bit word
(index 0..127 in the integer byte, bank A..H in the fraction's top 3 bits: index << 8 | bank << 5), the Sidecar's
bank list opened by turning the knob, the 47 names with a bank byte, the 48 lock variant, UP + T6..T10; 1043:
bank A's text like B..H's (banka), WAVETABLE's default TBL 1 (tbldef).

    .venv/bin/python tools/emu/bk_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build with its base from tools/emu/us_base.sh TAG (BD PLASTIC on BD, the SRC page showing). Every run under
DTEMU_STRICT=1 with --usb-host --usb-midi-real --ob-link; the host is sv_emu.py's scripted host (--host mode: 3C every
250 ms, the 48 / 49 / 4A replies logged, its sends at emulated times) extended here with the 4A list reports. Times are
ms after the snapshot (200 M instructions = 1 s). RYTM_EMU, RYTM_TEENSY: the checkouts.
"""
import json
import os
import re
import socket
import subprocess
import sys
import obclient
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sv_emu as S   # noqa: E402
import struct   # noqa: E402
import time   # noqa: E402

EMU, ROOT, UI = S.EMU, S.ROOT, S.UI
check, evs, sx = S.check, S.evs, S.sx
LIVE_LOCKS_BD = 0x407e0774        # pc_emu.py: live locks +5674 t + 88 step + 2 k [measured]
ST_PAT = 0x405c8f38               # pc_emu.py: bank pattern i's stored copy at + 13101 (i + 1), +0x2091 the lock slots
DIALOGS = ["YES@2600M", "NO@3000M", "NO@3400M", "NO@3800M"]   # us_base.sh's cold-boot answers
B_REC_P1 = 0x401bf918 + 0x34 * 398          # the shared SRC record P1 (398): +0x0c max, +0x14 the fine flag
REC_FINE = B_REC_P1 + 0x14
DOWNS = dict(wt=26, gr=27, ms=32, ds=25, fm=20, jn=21, sa=23, sa_sd=26)   # sa_sd: SD's list (its U1 18, BD's 15)   # us_ui.json: (0.5.0: SAMPLER 23,) DSP SAMPLE 25, WAVETABLE 26, GRANULAR 27, (1051: LIVE IN 28, CHOP 29, 7o: MIDI 30,) DAISYSP 31, MULTISAMP last
MACH = dict(wt=46, gr=47, ms=52, ds=45, fm=40, jn=41, sa=43)


class Emu(S.Emu):
    def run(self, name, ms, events=(), host=True, answer=False, stop_at=None, snap=None, sends=(), extra=(),
            cold_card=None, midi_out=False):
        """sv_emu's run, plus extra dtboot arguments, a cold boot on a card (the dialogs answered) and DIN MIDI out."""
        snap = snap or self.base
        start = 0 if cold_card else snap[1]
        wait = 0 if cold_card else S.restart_ms(snap, host)   # sv_emu: the restart's port drop waited out
        ms += wait
        at = lambda t: f"{start + (t + wait) / 5:g}M"   # noqa: E731
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        save = os.path.join(self.out, f"bk_{name}.snap")
        cmd = [os.path.join(EMU, "target/release/dtboot"), self.fw]
        cmd += ["--card", cold_card] if cold_card else ["--load", snap[0], "--card", self.card]
        cmd += ["--instr", f"{ms // 5}M", "--every", "100M", "--save", save]
        if host:
            cmd += ["--usb-host", "--usb-midi-real", "--ob-link", f"127.0.0.1:{port}"]
        if cold_card:
            for p in DIALOGS:
                cmd += ["--press", p]
        mo = os.path.join(self.out, f"bk_{name}.midi")
        if midi_out:
            cmd += ["--midi-out", mo]
        for e in events:
            if e[1] == "press":
                cmd += ["--press", f"{e[2]}@{at(e[0])}" + (f":{e[3] // 5}M" if len(e) > 3 else "")]
            else:
                cmd += ["--turn", f"{e[2]}@{at(e[0])}x{e[3]}/{e[4] // 5}M"]
        cmd += list(extra)
        log = os.path.join(self.out, f"bk_{name}.jsonl")
        frame = os.path.join(self.out, f"bk_{name}.frame")
        uo = os.path.join(self.out, f"bk_{name}.usb")
        for f in (log, frame, uo, mo):
            if os.path.exists(f):
                os.remove(f)
        sf = os.path.join(self.out, f"bk_{name}.sends.json")
        json.dump([((t + wait) / 1000.0, m.hex()) for t, m in sends], open(sf, "w"))
        env = dict(os.environ, DTEMU_STRICT="1", DTBOOT_OLED="1", DTBOOT_USB_OUT=uo,
                   DTBOOT_END_PNG=os.path.join(self.out, f"bk_{name}.png"))

        def launch(attempt):
            return subprocess.Popen([sys.executable, os.path.abspath(__file__), "--host", f"127.0.0.1:{port}", log, frame,
                                     "1" if answer else "0", "" if stop_at is None else str(stop_at + wait / 1000.0), sf],
                                    env=dict(os.environ, OBLINK_ATTEMPT=str(attempt)), stdout=subprocess.DEVNULL,
                                    stderr=open(log + ".err", "w"))

        ended = []

        def finish(hp):
            ended.append(obclient.wait_host(hp))
        # the link drops the Rytm's MIDI until the host has said hello: a run whose host was late goes again (obclient.py)
        r, _, _, miss = obclient.run(name, cmd, EMU, env, launch, finish, stays=stop_at is None, timed=bool(sends)) if host else \
            (subprocess.run(cmd, cwd=EMU, env=env, capture_output=True, text=True), None, 1, 0)
        out = r.stdout + r.stderr
        open(os.path.join(self.out, f"bk_{name}.dt.txt"), "w").write(" ".join(cmd) + "\n" + out)
        bad = r.returncode != 0 or "FAULT" in out or "strict:" in out
        check(f"{name}: dtboot ran clean (strict, no fault)", not bad,
              "" if not bad else str(re.findall(r".*(?:FAULT|strict:).*", out)[:3] or f"rc {r.returncode}"))
        what, ok, why = obclient.host_check(stop_at, miss, ended)
        check(f"{name}: {what}", ok, why)
        if host and sends:   # a host message at a time is only at that time while the host keeps up with the Rytm's clock
            behind = obclient.short(out)
            check(f"{name}: the host kept up with the Rytm's clock (its sends landed when sent)", not behind,
                  f"{behind} frames behind" if behind else "")
        from rui_emu import oled
        res = dict(snap=(save, start + ms // 5), oled=oled(out), events=[], out=out)
        if os.path.exists(log):
            res["events"] = obclient.read_events(log)
        S.restart_split(name, res, wait)
        S.HOSTED.add(save) if host else S.HOSTED.discard(save)
        res["frame"] = open(frame, "rb").read() if os.path.exists(frame) else None
        res["midi"] = open(mo, "rb").read() if os.path.exists(mo) else b""
        res["usb"] = open(uo, "rb").read() if os.path.exists(uo) else b""
        return res

    def pokes(self, snap, edits):
        """--poke arguments (32-bit words) writing edits {addr: bytes} over the snapshot's memory (pc_emu.py's)."""
        mem = {}
        for a, d in edits.items():
            for i, b in enumerate(d):
                mem[a + i] = b
        out = []
        for w in sorted({a & ~3 for a in mem}):
            cur = bytearray(self.peek(snap, w, 4))
            for i in range(4):
                if w + i in mem:
                    cur[i] = mem[w + i]
            out += ["--poke", f"{w:x}={cur.hex()}"]
        return out

    def word0(self, snap, t=0):
        return int.from_bytes(self.kword(snap, t, 0), "big")

    def live_lock(self, snap, step, k=9, t=0):
        return int.from_bytes(self.peek(snap, LIVE_LOCKS_BD + 5674 * t + 88 * step + 2 * k, 2), "big")

    def stored_slots(self, snap, pat=0):
        """bank pattern pat's 72 stored lock slots (type, track, 64 values)."""
        L = self.peek(snap, ST_PAT + 13101 * (pat + 1) + 0x2091, 72 * 66)
        return [(L[66 * j], L[66 * j + 1], L[66 * j + 2:66 * j + 66]) for j in range(72)]


# ---- the host (sv_emu.py's, plus 4A / 32 / 49 logged) ----------------------------------------------------
def host(link, log, frame, answer, stop_at, secs=900, sends=None):
    import protocol as P  # noqa: F811
    h, p = link.rsplit(":", 1)
    t0 = time.time()
    s = obclient.connect(h, p, timeout=60)
    if s is None:
        sys.exit("no link")
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s.settimeout(0.05)
    s.sendall(bytes([ord("H"), 1, 1 | 2 | 4]))
    lg = open(log, "w")
    frames, seq, last_tx = 0, 0, -1.0
    fb = bytearray(1024)
    for x in range(128):
        for y in range(64):
            if x in (0, 127) or y in (0, 63) or (x // 4 + y // 4) & 1:
                fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    emu = lambda: frames / 48000   # noqa: E731

    def midi(m):
        nonlocal last_tx
        s.sendall(b"M" + struct.pack("<H", len(m)) + m)
        last_tx = emu()

    def ev(**kw):
        kw["t"] = round(emu(), 4)
        lg.write(json.dumps(kw) + "\n")
        lg.flush()
    buf, rm = b"", b""
    todo = sorted(json.load(open(sends))) if sends else []   # 1036: (s, hex) host messages at emulated times
    while time.time() - t0 < secs:
        while todo and frames and emu() >= todo[0][0]:
            midi(bytes.fromhex(todo.pop(0)[1]))
            ev(ev="sent")
        if stop_at is not None and emu() >= stop_at:
            ev(ev="stop")
            break
        try:
            d = s.recv(65536)
            if not d:
                break
            buf += d
        except socket.timeout:
            pass
        while buf:
            k = buf[0:1]
            if k == b"N" and len(buf) >= 5:
                n = struct.unpack("<I", buf[1:5])[0]
                buf = buf[5:]
                s.sendall(b"a" + struct.pack("<I", n) + bytes(16 * n))
                frames += n
            elif k == b"H" and len(buf) >= 3:
                buf = buf[3:]
            elif k == b"M" and len(buf) >= 3 and len(buf) >= 3 + struct.unpack("<H", buf[1:3])[0]:
                n = struct.unpack("<H", buf[1:3])[0]
                rm += buf[3:3 + n]
                buf = buf[3 + n:]
            elif k == b"T" and len(buf) >= 4:
                buf = buf[4:]
            elif k == b"P" and len(buf) >= 10:
                buf = buf[10:]
            elif k == b"R" and len(buf) >= 5 and len(buf) >= 5 + 48 * struct.unpack("<I", buf[1:5])[0]:
                buf = buf[5 + 48 * struct.unpack("<I", buf[1:5])[0]:]
            elif k in (b"N", b"H", b"M", b"T", b"P", b"R"):
                break
            else:
                sys.exit(f"bad message {buf[:8]!r}")
        while b"\xf0" in rm and b"\xf7" in rm[rm.index(b"\xf0"):]:
            i = rm.index(b"\xf0")
            j = rm.index(b"\xf7", i)
            m, rm = rm[i:j + 1], rm[j + 1:]
            if m[:4] != b"\xf0\x7d\x52\x54" or len(m) < 7:
                continue
            c = m[4]
            if c == 0x29 and len(m) == 9:
                ev(ev="v29", track=m[6], on=m[7])
                if m[7] and answer:
                    seq = (seq + 1) & 0x7F
                    midi(P.rui_rect(seq, 0, 0, 16, 8, fb) + P.rui_commit(seq))
                    ev(ev="commit", seq=seq)
            elif c == 0x2A and len(m) >= 10:
                n = m[8]
                vals = [(m[9 + 2 * i] << 7) | m[10 + 2 * i] for i in range(n)]
                ev(ev="v2a", track=m[6], first=m[7], n=n, vals=vals, ok=len(m) == 10 + 2 * n)
            elif c == 0x2B and len(m) == 15:
                vt = m[8] << 28 | m[9] << 21 | m[10] << 14 | m[11] << 7 | m[12]
                ev(ev="v2b", state=m[6], views=m[7], vt=f"{vt:08x}", age=m[13])
            elif c == 0x30 and len(m) >= 10:
                ev(ev="mode", page=m[6], on=m[7], reason=m[8])
            elif c == 0x35:
                ev(ev="hello")
            elif c == 0x31 and len(m) == 10:
                ev(ev="key", code=m[6] << 7 | m[7], down=m[8])
            elif c == 0x48 and len(m) == 10:
                ev(ev="w48", track=m[6], param=m[7], status=m[8])
            elif c == 0x4A and len(m) in (12, 13):
                ev(ev="ls", track=m[6], on=m[7], v=m[8] << 7 | m[9], why=m[10], p=m[11] if len(m) == 13 else None)
            elif c == 0x32 and len(m) == 10:
                ev(ev="enc", enc=m[6], delta=m[7] - 64, func=m[8])
            elif c == 0x49 and len(m) >= 9:
                ev(ev="d49", kind=m[6], body=list(m[7:-1]))
            elif c == 0x2D and len(m) >= 8:
                ev(ev="s2d", kind=m[6], body=list(m[7:-1]))
        if frames and emu() - last_tx >= 0.25:
            midi(P.rui_keepalive())
    open(frame, "wb").write(bytes(fb))
    s.close()



SNAPS = {}


def machine(e, key, drawn=False):
    """BD on WAVETABLE / GRANULAR / MULTISAMPLE from the base, the stock SRC page; drawn: the host answered the view's
    29 with a frame (the view shows the host's frame: the list can open), else no frame (the stock page)."""
    if (key, drawn) not in SNAPS:
        keys = UI["list_open"] + ["DOWN"] * DOWNS[key] + [UI["list_confirm"]]
        ev = [(500 + 300 * i, "press", k) for i, k in enumerate(keys)]
        r = e.run(key + ("-drawn" if drawn else ""), 500 + 300 * len(keys) + 1500, ev, answer=drawn)
        m = e.peek(r["snap"][0], 0x8000EA00, 1)[0]
        check(f"{key}: BD's machine is {MACH[key]}", m == MACH[key], m)
        SNAPS[(key, drawn)] = r["snap"]
    return SNAPS[(key, drawn)]


def w48(v, bank, *extra):
    """48 0 0 <index> <bank << 4> [flags]: BD's P1 = index << 8 | bank << 5."""
    return sx(0x48, 0, 0, v, bank << 4, *extra)


def word(v, bank):
    return v << 8 | bank << 5


def w48k(k, v, lo=0):
    """48 0 <param k> <hi> <lo>: BD's P(k + 1) = hi << 8 | lo << 1 (the host's pick / write)."""
    return sx(0x48, 0, k, v, lo)


def zone_frames(e, sn, name, k, vals, smpl):
    """The screen with BD's P(k + 1) written to each value (SRC page, or SMPL when smpl): {value: frame}."""
    out = {}
    for v in vals:
        ev = [(700, "press", "SMPL")] if smpl else []
        r = e.run(f"{name}-{v}", 1800, ev, snap=sn, sends=[(300, w48k(k, v))])
        out[v] = r["oled"]
        check(f"{name} {v}: the word was written", e.kword(r["snap"][0], 0, k) == bytes([v, 0]), e.kword(r["snap"][0], 0, k).hex())
    return out


def t_wtwarp(e):
    """0.5.2: WARP (P3) has nine zones, zone = (v * 9) >> 7 (OFF SYNC PWM FM FRMT QNT BEND SQZE RM): the nine zones' lows
    read nine different texts, a zone's high end the same as its low (the screens; cu_emu wttext has the strings)."""
    sn = machine(e, "wt")
    lows = [0, 15, 29, 43, 57, 72, 86, 100, 114]
    highs = {0: 14, 1: 28, 4: 71, 7: 113, 8: 127}
    f = zone_frames(e, sn, "wtwarp", 2, lows + list(highs.values()), False)
    check("wtwarp: the nine zones' lows read nine different screens", len({f[v] for v in lows}) == 9,
          len({f[v] for v in lows}))
    for z, h in highs.items():
        check(f"wtwarp: {h} is zone {z}'s high end: the screen of {lows[z]}", f[h] == f[lows[z]], S.diff(f[h], f[lows[z]]))


def t_wtftyp(e):
    """0.5.2: FTYP (P16, SMPL H) has eight zones, zone = v >> 4 (DJ LP12 LP24 BP12 BP24 HP12 HP24 LDR): the eight lows read
    eight different texts, a zone's high end the same as its low."""
    sn = machine(e, "wt")
    lows = list(range(0, 128, 16))
    highs = {0: 15, 3: 63, 7: 127}
    f = zone_frames(e, sn, "wtftyp", 15, lows + list(highs.values()), True)
    check("wtftyp: the eight zones' lows read eight different screens", len({f[v] for v in lows}) == 8,
          len({f[v] for v in lows}))
    for z, h in highs.items():
        check(f"wtftyp: {h} is zone {z}'s high end: the screen of {lows[z]}", f[h] == f[lows[z]], S.diff(f[h], f[lows[z]]))


def t_wtbank(e):
    """0.5.2: TBLB (P13, SMPL E) is a 14-bit row word like TBL: the host's 48 writes index 5 bank F (0x05a0); knob E steps one
    index a detent and keeps the bank (0x06a0 / 0x04a0, 0029's banked list); the host's 47 names (list 1, the WAVETABLES)
    with the bank byte name it on the SMPL page (bank F's names change the screen, bank A's do not), index 0 reads OFF."""
    sn = machine(e, "wt")
    r = e.run("wtb-set", 1500, snap=sn, sends=[(300, w48k(12, 5, 5 << 4))])
    check("wtbank: 48 P13 5 <F> -> word 0x05a0, answered 0", e.kword(r["snap"][0], 0, 12) == bytes([5, 0xa0]) and
          [x["status"] for x in evs(r, "w48")] == [0], (e.kword(r["snap"][0], 0, 12).hex(), evs(r, "w48")))
    for d, want in (("+8", bytes([6, 0xa0])), ("-8", bytes([4, 0xa0]))):
        r = e.run(f"wtb{d}", 3500, [(700, "press", "SMPL"), (1200, "turn", f"4:{d}", 3, 100)], snap=sn,
                  sends=[(300, w48k(12, 5, 5 << 4))])
        w = e.kword(r["snap"][0], 0, 12)
        check(f"wtbank knob E {d}: one index a detent, the bank kept ({want.hex()})", w == want, w.hex())
    smpl = [(700, "press", "SMPL")]
    nmf = names47(1, 1, 4, 5, 0, ["OFF", "SAW F1", "ORGAN F2", "VOX F3"])
    nma = names47(1, 1, 4, None, 0, ["OFF", "SAW", "A-TWO", "A-THREE"])
    a = e.run("wtb-none", 1800, smpl, snap=sn, sends=[(300, w48k(12, 2, 5 << 4))])
    f = e.run("wtb-f", 1800, smpl, snap=sn, sends=[(200, nmf), (300, w48k(12, 2, 5 << 4))])
    o = e.run("wtb-a", 1800, smpl, snap=sn, sends=[(200, nma), (300, w48k(12, 2, 5 << 4))])
    z = e.run("wtb-off", 1800, smpl, snap=sn, sends=[(200, nmf), (300, w48k(12, 0, 5 << 4))])
    check("wtbank: bank F's names change TBLB's text (the screen differs from no names)", f["oled"] != a["oled"])
    check("wtbank: bank A's names leave a bank F word as without names", o["oled"] == a["oled"], S.diff(o["oled"], a["oled"]))
    check("wtbank: index 0 of bank F differs from index 2", z["oled"] != f["oled"])



def t_knob(e):
    """Check 1 [stock], and the banked knob: the word index 5 bank F (0x05a0) written by 48; knob A turned up / down
    (no frame from the host: no list, the stock page's knob) steps the index and keeps the bank, on all three machines
    (0029 mode 3 + bit 11); the 2A reports the 14 bits."""
    for key in ("gr", "wt", "ms"):
        sn = machine(e, key)
        r = e.run(f"knob-{key}-set", 1500, snap=sn, sends=[(300, w48(5, 5))])
        check(f"knob {key}: 48 0 0 5 <F> -> word 0x05a0, answered 0", e.word0(r["snap"][0]) == 0x05a0 and
              [x["status"] for x in evs(r, "w48")] == [0], (hex(e.word0(r["snap"][0])), evs(r, "w48")))
        for d, want in (("+8", 0x06a0), ("-8", 0x04a0)):
            r = e.run(f"knob-{key}{d}", 3500, [(1000, "turn", f"0:{d}", 3, 100)], snap=sn, sends=[(300, w48(5, 5))])
            w = e.word0(r["snap"][0])
            a = [x["vals"][0] for x in evs(r, "v2a") if x["first"] == 0]
            print(f"  {key} {d}: word {w:#06x}, 2A P1 {[(v >> 7, v & 0x7f) for v in a][-3:]}")
            check(f"knob {key} {d}: one index a detent, the bank kept (word {want:#06x})", w == want, hex(w))
            check(f"knob {key} {d}: the last 2A carries the word's 14 bits", bool(a) and a[-1] == (want >> 8) << 7 |
                  (want & 0xff) >> 1, a[-1:])


def t_range(e):
    """Bank H index 127 (0x7fe0) passes the record's range (0x7fe0, not 0x7f00); turned up it stays, down it keeps H."""
    sn = machine(e, "gr")
    r = e.run("range", 3500, [(1000, "turn", "0:+8", 3, 100)], snap=sn, sends=[(300, w48(127, 7))])
    check("range: 48 127 <H> -> 0x7fe0 kept through a turn up", e.word0(r["snap"][0]) == 0x7fe0, hex(e.word0(r["snap"][0])))
    r = e.run("range-dn", 3500, [(1000, "turn", "0:-8", 3, 100)], snap=sn, sends=[(300, w48(127, 7))])
    check("range: down -> 0x7ee0 (bank H kept)", e.word0(r["snap"][0]) == 0x7ee0, hex(e.word0(r["snap"][0])))
    rec = e.peek(sn[0], B_REC_P1, 0x34)
    print(f"  record 398: max {rec[12:16].hex()} fine {rec[20:24].hex()}")
    check("range: record P1's max 0x7fe0 and fine flag 1", rec[12:16] == bytes.fromhex("00007fe0") and
          rec[20:24] == bytes.fromhex("00000001"), rec.hex())


def names47(lst, replace, total, bank, first, names):
    body = [lst, replace, total] + ([bank] if bank is not None else [])
    for i, n in enumerate(names):
        body += [first + i] + list(n.encode()[:13].ljust(13, b"\0"))
    return sx(0x47, *body)


def t_text(e):
    """Check 4: the page shows the name, never index.fraction: GRANULAR on SRC with the word 2 . bank F; without names the
    knob reads F002 (bt_text_none.png); with bank F's names (47 + bank byte 5) the name (bt_text_f.png); bank A's names
    (an old 47, no bank byte) do not name a bank F word; index 0 of bank F reads OFF. The three screens differ."""
    sn = machine(e, "gr")
    nmf = names47(0, 1, 4, 5, 0, ["OFF", "VOX F1", "DRONE F2", "PAD F3"])
    nma = names47(0, 1, 4, None, 0, ["IN", "MAIN", "A-TWO", "A-THREE"])
    a = e.run("text-none", 1500, snap=sn, sends=[(300, w48(2, 5))])
    f = e.run("text-f", 1500, snap=sn, sends=[(200, nmf), (300, w48(2, 5))])
    o = e.run("text-a", 1500, snap=sn, sends=[(200, nma), (300, w48(2, 5))])
    z = e.run("text-off", 1500, snap=sn, sends=[(200, nmf), (300, w48(0, 5))])
    check("text: bank F's names change the knob's text (the screen differs from no names)", f["oled"] != a["oled"])
    check("text: bank A's names leave a bank F word as without names", o["oled"] == a["oled"], S.diff(o["oled"], a["oled"]))
    check("text: index 0 of bank F differs from index 2", z["oled"] != f["oled"])
    ux = e.sym("ux")
    nb = e.peek(f["snap"][0], ux + 4 * 9 + 3 + 1 + 3 * 128 * 10 + 8 + 8 * 4 + 8 * 3 + 4, 3)
    print(f"  nm_bank {nb.hex()}")
    check("text: the Rytm holds bank F's names for list 0 (ux.nm_bank[0] = 5)", nb[0] == 5, nb.hex())


def lockrun(e, name, sn, extra=(), sends=()):
    ev = [(800, "press", "RECORD"), (1500, "press", "T1", 1600), (1800, "turn", "0:+8", 3, 100), (3600, "press", "RECORD")]
    return e.run(name, 4500, ev, snap=sn, sends=[(300, w48(5, 5))] + list(sends), extra=extra)


def t_lock(e):
    """Check 2 on this build: GRID REC, T1 held, knob A turned (no host frame: stock's lock path through 0029): BD's
    step 1 lock keeps bank F (0x?? a0); the stored copy has P1's slot followed by its fine slot (0x80 0x80); power off,
    cold boot on that card: the live lock is back at 16 bits."""
    sn = machine(e, "gr")
    r = lockrun(e, "lock", sn)
    s = r["snap"]
    lk, w = e.live_lock(s[0], 0), e.word0(s[0])
    print(f"  lock {lk:#06x}, word {w:#06x}")
    check("lock: the step's live lock is index . bank F (fraction 0xa0), the sound's word still 0x05a0",
          lk != 0xffff and lk & 0xff == 0xa0 and w == 0x05a0, (hex(lk), hex(w)))
    sl = e.stored_slots(s[0])
    ty = [j for j, (t, tr, v) in enumerate(sl) if tr == 0 and t == 0]
    ok = bool(ty) and ty[0] + 1 < 72 and sl[ty[0] + 1][0] == 0x80 and sl[ty[0] + 1][2][0] == 0x50 and \
        sl[ty[0]][2][0] == lk >> 8
    check("lock: stored: P1's slot (type 0, BD) with the index, then the fine slot (80 80) with 0x50", ok,
          [(j, t, tr, v[:2].hex()) for j, (t, tr, v) in enumerate(sl) if t != 0xff][-4:])
    card = os.path.join(e.out, "bk_lock.img")
    if os.path.exists(card):
        os.remove(card)
    subprocess.run(["cp", "-c", os.path.join(EMU, e.card), card], check=True)
    try:
        p = e.run("lock-off", 1000, snap=s, host=False, extra=["--card", card, "--power-off", f"{s[1] + 100}M"])
        check("lock: the power-off handler saved the state", "power off: handler finished" in p["out"])
        c = e.run("lock-cold", 22000, cold_card=card, host=False)
        cl = e.live_lock(c["snap"][0], 0)
        print(f"  after the cold boot: lock {cl:#06x}, word {e.word0(c['snap'][0]):#06x}")
        check("lock: after the cold boot the lock is back at 16 bits (the bank kept)", cl == lk, hex(cl))
    finally:
        os.remove(card)


def lsev(r):
    return [(x["on"], x["v"], x["why"]) for x in evs(r, "ls")]


def t_list(e):
    """The list (the host draws the SRC view: answer on): knob A's first turn opens it (4A 0 1 <P1> 0) and moves nothing;
    further turns go to the host (32 0), LEFT / DOWN as 31 down / up; YES closes it (4A 0 0 .. 1), its release unseen,
    the word still the old one; the host's 48 0 0 9 <C> 1 (no trig held) writes the kit: 0x0940, answered 0; NO closes
    with 4A why 2 and nothing written; knob B closes it (why 3) and edits stock's P2; FLTR closes it (why 4)."""
    sn = machine(e, "gr", True)
    ev = [(800, "turn", "0:+8", 1, 50), (1100, "turn", "0:+8", 3, 100), (1600, "press", "LEFT", 100),
          (1900, "press", "DOWN", 100), (2300, "press", "YES", 100)]
    r = e.run("list", 3500, ev, snap=sn, answer=True, sends=[(300, w48(5, 5)), (2700, w48(9, 2, 1))])
    ls_, k, en = lsev(r), [(x["code"], x["down"]) for x in evs(r, "key")], evs(r, "enc")
    w = e.word0(r["snap"][0])
    print(f"  4A {ls_}; keys {k}; turns {[(x['enc'], x['delta']) for x in en]}; word {w:#06x}; 48 {evs(r, 'w48')}")
    v0 = 5 << 7 | 0x50
    check("list: opened by knob A (4A on, P1 = 5 . F, why 0), closed by YES (why 1)", ls_ == [(1, v0, 0), (0, v0, 1)], ls_)
    check("list: the turns after the opening one reach the host on encoder 0", bool(en) and all(x["enc"] == 0 for x in en)
          and sum(x["delta"] for x in en) > 0, en)
    check("list: LEFT and DOWN down / up reach the host, YES never as a 31", k == [(0x40, 1), (0x40, 0), (0x42 + 1, 1),
          (0x43, 0)], k)
    check("list: the host's 48 (flags 1, no trig held) wrote the kit: 9 . C (0x0940), answered 0",
          w == 0x0940 and [x["status"] for x in evs(r, "w48")][-1:] == [0], (hex(w), evs(r, "w48")))
    r = e.run("list-no", 2500, [(800, "turn", "0:+8", 1, 50), (1100, "turn", "0:+8", 3, 100), (1600, "press", "NO")],
              snap=sn, answer=True, sends=[(300, w48(5, 5))])
    check("list: NO closes it (why 2), the word unchanged (0x05a0)", lsev(r)[-1:] == [(0, v0, 2)] and
          e.word0(r["snap"][0]) == 0x05a0, (lsev(r), hex(e.word0(r["snap"][0]))))
    b0 = e.kword(sn[0], 0, 1)
    r = e.run("list-knob", 3000, [(800, "turn", "0:+8", 1, 50), (1200, "turn", "1:+8", 6, 50)], snap=sn, answer=True,
              sends=[(300, w48(5, 5))])
    check("list: knob B closes it (why 3) and edits stock's P2", lsev(r)[-1:] == [(0, v0, 3)] and
          e.kword(r["snap"][0], 0, 1) != b0, (lsev(r), b0.hex(), e.kword(r["snap"][0], 0, 1).hex()))
    r = e.run("list-page", 2500, [(800, "turn", "0:+8", 1, 50), (1200, "press", "FLTR")], snap=sn, answer=True,
              sends=[(300, w48(5, 5))])
    check("list: FLTR closes it (why 4)", lsev(r)[-1:] == [(0, v0, 4)], lsev(r))
    r = e.run("list-nohost", 2500, [(800, "turn", "0:+8", 3, 100)], snap=machine(e, "gr"), sends=[(300, w48(5, 5))])
    check("list: no frame from the host: no list, the knob steps as stock's (0x06a0)", not lsev(r) and
          e.word0(r["snap"][0]) == 0x06a0, (lsev(r), hex(e.word0(r["snap"][0]))))


def t_browse(e):
    """1040: FUNC + YES on the open list -> 4A 0 3 <P1> 0 (the host's file browser for the row), YES's press and release
    never a 31, the list stays open; the host's 4A 0 1: YES and NO now reach the host (31 down / up), the list still open;
    the host's 4A 0 0: YES closes the list again (why 1). No answer from the host within 1 s: YES / NO are the list's
    again (why 1)."""
    sn = machine(e, "gr", True)
    v0 = 5 << 7 | 0x50
    ev = [(800, "turn", "0:+8", 1, 50), (1100, "press", "FUNC", 150), (1150, "press", "YES", 50), (1500, "press", "YES", 50),
          (1700, "press", "NO", 50), (1900, "press", "DOWN", 50), (2600, "press", "YES", 50)]
    r = e.run("browse", 3200, ev, snap=sn, answer=True, sends=[(300, w48(5, 5)), (1300, sx(0x4A, 0, 1)), (2200, sx(0x4A, 0, 0))])
    ls_, k = lsev(r), [(x["code"], x["down"]) for x in evs(r, "key")]
    print(f"  4A {ls_}; keys {k}")
    check("browse: opened, FUNC + YES -> 4A on 3 (the row's files), then closed by YES after the host's 4A 0 0 (why 1)",
          ls_ == [(1, v0, 0), (3, v0, 0), (0, v0, 1)], ls_)
    check("browse: with the host's browser open YES, NO and DOWN reach the host (31 down / up); FUNC + YES's YES never",
          k == [(0x44, 1), (0x44, 0), (0x45, 1), (0x45, 0), (0x43, 1), (0x43, 0)], k)
    check("browse: the word unchanged (0x05a0)", e.word0(r["snap"][0]) == 0x05a0, hex(e.word0(r["snap"][0])))
    r = e.run("browse-noack", 3200, [(800, "turn", "0:+8", 1, 50), (1100, "press", "FUNC", 150), (1150, "press", "YES", 50),
                                     (2500, "press", "YES", 50)], snap=sn, answer=True, sends=[(300, w48(5, 5))])
    check("browse: no host answer within 1 s: YES is the list's again (4A why 1, no 31 YES)",
          lsev(r) == [(1, v0, 0), (3, v0, 0), (0, v0, 1)] and not [x for x in evs(r, "key") if x["code"] == 0x44],
          (lsev(r), evs(r, "key")))


def t_browsefunc(e):
    """0.5.0 (browser FUNC): while the list is open, a forwarded nav press made with FUNC held goes out as 31 <code> 2
    (its release 31 <code> 0), a plain one as 1. In the list: FUNC + RIGHT / LEFT / NO -> 2 (FUNC + NO no longer closes the
    list: the host's clear key), plain RIGHT 1; FUNC + YES still opens the browser (4A 3, its YES never a 31). In the
    host's browser: FUNC + YES / RIGHT -> 2, plain YES / DOWN 1. FUNC itself is never a 31. The list closed: FUNC + RIGHT
    stays stock's (no 31, no 4A). (The hello's caps bit 5: rui_emu.py splash.)"""
    sn = machine(e, "gr", True)
    v0 = 5 << 7 | 0x50
    ev = [(800, "turn", "0:+8", 1, 50),
          (1000, "press", "FUNC", 450), (1050, "press", "RIGHT", 50), (1200, "press", "LEFT", 50), (1300, "press", "NO", 50),
          (1600, "press", "RIGHT", 50),
          (1800, "press", "FUNC", 200), (1850, "press", "YES", 50),
          (2400, "press", "FUNC", 350), (2450, "press", "YES", 50), (2600, "press", "RIGHT", 50),
          (2900, "press", "YES", 50), (3100, "press", "DOWN", 50)]
    r = e.run("browsefunc", 3700, ev, snap=sn, answer=True, sends=[(300, w48(5, 5)), (2000, sx(0x4A, 0, 1))])
    ls_, k = lsev(r), [(x["code"], x["down"]) for x in evs(r, "key")]
    print(f"  4A {ls_}; keys {k}")
    check("browsefunc: opened, FUNC + NO left it open, FUNC + YES -> 4A on 3", ls_ == [(1, v0, 0), (3, v0, 0)], ls_)
    want = [(0x41, 2), (0x41, 0), (0x40, 2), (0x40, 0), (0x45, 2), (0x45, 0), (0x41, 1), (0x41, 0),
            (0x44, 2), (0x44, 0), (0x41, 2), (0x41, 0), (0x44, 1), (0x44, 0), (0x43, 1), (0x43, 0)]
    check("browsefunc: FUNC-held presses as 31 .. 2, plain ones 1, releases 0; FUNC + YES's opening YES never a 31",
          k == want, k)
    check("browsefunc: FUNC itself never a 31", not [x for x in k if x[0] == 0x80], k)
    check("browsefunc: the word unchanged (0x05a0)", e.word0(r["snap"][0]) == 0x05a0, hex(e.word0(r["snap"][0])))
    ev = [(800, "turn", "0:+8", 1, 50), (1000, "press", "FUNC", 450), (1050, "press", "UP", 50), (1200, "press", "DOWN", 50),
          (1600, "press", "DOWN", 50)]
    r = e.run("browsefunc-updown", 2200, ev, snap=sn, answer=True, sends=[(300, w48(5, 5))])
    k = [(x["code"], x["down"]) for x in evs(r, "key")]
    check("browsefunc: in the list FUNC + UP / DOWN -> 2, plain DOWN 1", k == [(0x42, 2), (0x42, 0), (0x43, 2), (0x43, 0), (0x43, 1), (0x43, 0)], k)
    r = e.run("browsefunc-out", 2000, [(1000, "press", "FUNC", 300), (1100, "press", "RIGHT", 50)], snap=sn, answer=True,
              sends=[(300, w48(5, 5))])
    check("browsefunc: the list closed: FUNC + RIGHT is stock's (no 31, no 4A)", not evs(r, "key") and not lsev(r),
          (evs(r, "key"), lsev(r)))


def t_browseknob(e):
    """0.5.0 (preview level): while the host's file browser is open (after its 4A 0 1), knob H's turns go to the host as
    32 7 and the list stays open (stock's P8 unchanged); the host's preview level knob. Its browser closed again (4A 0 0),
    knob H closes the list as any other knob (why 3) and edits stock's P8. Knob B in the browser still closes it (why 3).
    YES pressed and released with FUNC held in the browser: 31 44 2, then 31 44 0 (the hold preview's start and stop)."""
    sn = machine(e, "gr", True)
    v0 = 5 << 7 | 0x50
    h0 = e.kword(sn[0], 0, 7)
    ev = [(800, "turn", "0:+8", 1, 50), (1000, "press", "FUNC", 150), (1050, "press", "YES", 50),
          (1500, "turn", "7:+8", 4, 50), (1900, "press", "FUNC", 400), (1950, "press", "YES", 250)]
    r = e.run("browseknob", 2800, ev, snap=sn, answer=True, sends=[(300, w48(5, 5)), (1200, sx(0x4A, 0, 1))])
    ls_, en = lsev(r), evs(r, "enc")
    k = [(x["code"], x["down"]) for x in evs(r, "key")]
    print(f"  4A {ls_}; turns {[(x['enc'], x['delta']) for x in en]}; keys {k}")
    check("browseknob: in the host's browser knob H reaches the host (32 7), the list stays open",
          ls_ == [(1, v0, 0), (3, v0, 0)] and bool(en) and all(x["enc"] == 7 for x in en) and
          sum(x["delta"] for x in en) > 0, (ls_, en))
    check("browseknob: knob H's turns never reach stock's P8", e.kword(r["snap"][0], 0, 7) == h0,
          (h0.hex(), e.kword(r["snap"][0], 0, 7).hex()))
    check("browseknob: FUNC + YES held in the browser: 31 44 2, its release 31 44 0 (FUNC still held)",
          k == [(0x44, 2), (0x44, 0)], k)
    ev = [(800, "turn", "0:+8", 1, 50), (1000, "press", "FUNC", 150), (1050, "press", "YES", 50),
          (1800, "turn", "7:+8", 6, 50)]
    # the host's clock is the frames it was asked for: it reads about 0.15 s behind the Rytm's even on a quiet machine, and
    # further when it falls behind (run() goes again then). So the close is sent 350 ms before the turn, not 200.
    r = e.run("browseknob-off", 2700, ev, snap=sn, answer=True,
              sends=[(300, w48(5, 5)), (1200, sx(0x4A, 0, 1)), (1450, sx(0x4A, 0, 0))])
    check("browseknob: the browser closed: knob H closes the list (why 3) and edits stock's P8",
          lsev(r)[-1:] == [(0, v0, 3)] and e.kword(r["snap"][0], 0, 7) != h0,
          (lsev(r), h0.hex(), e.kword(r["snap"][0], 0, 7).hex()))
    check("browseknob: the browser closed: no 32 7 after the host's 4A 0 0 (review L2)",
          not [x for x in evs(r, "enc") if x["enc"] == 7], evs(r, "enc"))
    ev = [(800, "turn", "0:+8", 1, 50), (1000, "press", "FUNC", 150), (1050, "press", "YES", 50),
          (1500, "turn", "1:+8", 6, 50)]
    r = e.run("browseknob-b", 2400, ev, snap=sn, answer=True, sends=[(300, w48(5, 5)), (1200, sx(0x4A, 0, 1))])
    check("browseknob: in the browser knob B still closes the list (why 3)", lsev(r)[-1:] == [(0, v0, 3)], lsev(r))
    # review M1: JUNO's / 6-OP FM's card-preset browser (FUNC + YES on the page, the host's 4A 0 1) is not the sample
    # browser: knob H closes the list there (why 3) and edits stock's P8, as before, never a 32 7
    for key in ("jn", "fm"):
        sp = machine(e, key, True)
        p0 = e.kword(sp[0], 0, 7)
        r = e.run(key + "-browseknob", 2800, [(1200, "press", "FUNC", 500), (1400, "press", "YES", 100), (1900, "turn", "7:-8", 6, 50)],
                  snap=sp, answer=True, sends=[(300, sx(0x4A, 0x7F, 1)), (1650, sx(0x4A, 0, 1))])
        ls_, p1 = lsev(r), e.kword(r["snap"][0], 0, 7)
        print(f"  {key}: 4A {ls_}; turns {[(x['enc'], x['delta']) for x in evs(r, 'enc')]}; P8 {p0.hex()} -> {p1.hex()}")
        check(f"browseknob {key}: the preset browser: knob H closes the list (why 3), edits stock's P8, no 32 7",
              [(x[0], x[2]) for x in ls_][:2] == [(1, 0), (3, 6)] and ls_[-1:] and ls_[-1][0] == 0 and ls_[-1][2] == 3 and
              p1 != p0 and not [x for x in evs(r, "enc") if x["enc"] == 7], (ls_, p0.hex(), p1.hex(), evs(r, "enc")))


def t_listlock(e):
    """GRID REC, T1 and T3 held, the list opened by knob A and YES pressed while they are held: the host's 48 0 0 9 <C> 1
    locks P1 on steps 1 and 3 (answered 4: locked) at 0x0940 (fine), the kit word stays 0x05a0."""
    sn = machine(e, "gr", True)
    ev = [(600, "press", "RECORD"), (900, "press", "T1", 1500), (950, "press", "T3", 1450), (1200, "turn", "0:+8", 1, 50),
          (1500, "turn", "0:+8", 2, 100), (1900, "press", "YES"), (2800, "press", "RECORD")]
    r = e.run("listlock", 3500, ev, snap=sn, answer=True, sends=[(300, w48(5, 5)), (2100, w48(9, 2, 1))])
    s = r["snap"][0]
    l1, l3, l2, w = e.live_lock(s, 0), e.live_lock(s, 2), e.live_lock(s, 1), e.word0(s)
    print(f"  4A {lsev(r)}; 48 {evs(r, 'w48')}; locks {l1:#06x} {l2:#06x} {l3:#06x}; word {w:#06x}")
    check("listlock: 4A open then YES", [x[2] for x in lsev(r)] == [0, 1], lsev(r))
    check("listlock: answered 48 1 0 0 4 (locked)", [x["status"] for x in evs(r, "w48")][-1:] == [4], evs(r, "w48"))
    check("listlock: steps 1 and 3 locked to 0x0940, step 2 not, the kit word still 0x05a0",
          l1 == 0x0940 and l3 == 0x0940 and l2 == 0xffff and w == 0x05a0, (hex(l1), hex(l2), hex(l3), hex(w)))
    fl = e.peek(s, LIVE_LOCKS_BD + 5632 + 9, 1)[0]
    check("listlock: the track's fine flag for P1 is set (the saved lock keeps the bank)", fl == 1, fl)


def t_upt(e):
    """UP held + T6..T13 -> 49 1 1 6..13 (the Pi display's pages, 1036b's T1..T5 extended; 1046: T11 SONG, T12 PROJECT,
    T13 POOL); in GRID REC the trigs are eaten (no trig placed on BD: its trig bytes as before)."""
    ev = [(330, "press", "RECORD")]
    t = 500
    for k in range(6, 14):
        ev += [(t, "press", "UP", 300), (t + 100, "press", f"T{k}")]
        t += 500
    ev += [(t, "press", "RECORD")]
    r = e.run("upt", t + 800, ev)
    ref = e.run("upt-ref", t + 800, [x for x in ev if not x[2].startswith("T")])
    pages = [x["body"][0] for x in evs(r, "d49") if x["kind"] == 1]
    print(f"  49 1 pages {pages}")
    check("upt: UP + T6..T13 -> 49 1 1 6, 7, .., 13", pages == list(range(6, 14)), pages)
    before = e.peek(ref["snap"][0], 0x407dd8e3, 917)
    after = e.peek(r["snap"][0], 0x407dd8e3, 917)
    check("upt: no trig placed on BD (its track as in the same run without the trig presses)", before == after)
    check("upt: no key reached the host's seq (no 31)", not evs(r, "key"), evs(r, "key"))


def t_nrpn(e):
    """Check 3 on this build: with PARAM OUTPUT NRPN, ENCODER DEST INT+EXT (rytm-teensy sim/song_e2e.py's walk), knob A on
    a banked GRANULAR SRC (no host frame: the stock knob) sends NRPN 1:0 with MSB = the index and LSB = the fraction's
    top 7 bits (the bank survives on NRPN; on CC only the index would)."""
    sys.path.insert(0, os.path.join(S.TEENSY, "sim"))
    from song_e2e import WALK
    ev = [(500 + 400 * i, "press", k) for i, k in enumerate(WALK)]
    W = e.run("nrpn-walk", 500 + 400 * len(WALK) + 1000, ev)["snap"]
    keys = UI["list_open"] + ["DOWN"] * DOWNS["gr"] + [UI["list_confirm"]]
    G = e.run("nrpn-gr", 500 + 300 * len(keys) + 1500, [(500 + 300 * i, "press", k) for i, k in enumerate(keys)],
              snap=W)["snap"]
    r = e.run("nrpn", 3000, [(1000, "turn", "0:+8", 3, 100)], snap=G, sends=[(300, w48(5, 5))], midi_out=True)
    m = r["midi"]
    want = bytes([0xB0, 0x63, 0x01, 0xB0, 0x62, 0x00, 0xB0, 0x06, 0x06, 0xB0, 0x26, 0x50])
    print(f"  DIN {m[-24:].hex(' ')}")
    check("nrpn: NRPN 1:0 = 6 / 0x50 (index 6, bank F in the LSB)", want in m, m.hex(" ")[:200])


def t_scale(e):
    """Hardware report on rui1037: on a seq track in GRID REC the host's page hid stock's SCALE menu (FUNC + PAGE). With the
    page open (TRK + YES, the host's frame on the glass) and BD a seq track (2E), FUNC + PAGE: stock's SCALE menu on the
    glass (its ScaleMenuView on top; the screen equals the same keys on a Rytm whose page never opened), PAGE never
    reaches the host, LEVEL in the menu edits stock's scale (BD's length as without the page) and 2D 04 reports it; NO closes the menu: the host's frame again, the page still open."""
    import protocol as P
    fb = bytearray(1024)
    for x in range(128):
        for y in range(64):
            if (x // 8 + y // 8) & 1:
                fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    frame = P.rui_rect(5, 0, 0, 16, 8, bytes(fb)) + P.rui_commit(5)
    seq = sx(0x2E, 1, 0, 0)   # BD the seq track (reports on)
    keys = [(1200, "press", "FUNC", 400), (1300, "press", "PAGE"), (1800, "turn", "8:+8", 3, 100)]   # LEVEL: BD's length
    opened = [(300, "press", "TRK", 200), (400, "press", "YES")]
    sends = [(800, seq), (700, frame)]   # the 2E after the hello (0.5 s: the Rytm forgets the seq tracks at it)
    a = e.run("scale-page", 2600, opened, sends=sends)
    r = e.run("scale-open", 2600, opened + keys, sends=sends)
    ref = e.run("scale-ref", 2600, keys, sends=[(800, seq)])
    sv = e.peek(r["snap"][0], e.sym("sv") + 88, 4).hex()
    print(f"  top view {sv}; keys to the host {[(x['code'], x['down']) for x in evs(r, 'key')]}")
    check("scale: (control) the page open shows the host's frame", a["oled"] == bytes(fb), S.diff(a["oled"], bytes(fb)))
    check("scale: FUNC + PAGE with the page open: stock's SCALE menu on top (ScaleMenuView 401d1e74)", sv == "401d1e74", sv)
    check("scale: the screen is stock's SCALE menu, as on a Rytm whose page never opened", r["oled"] == ref["oled"] and
          r["oled"] != bytes(fb), S.diff(r["oled"], ref["oled"]))
    check("scale: PAGE never reached the host", 0x84 not in [x["code"] for x in evs(r, "key")], evs(r, "key"))
    ln = lambda x: e.peek(x["snap"][0], 0x407dd8e3 + 0x2C5, 1)[0]   # noqa: E731  BD's length (sc_poll's)
    print(f"  BD's length: page {ln(a)}, SCALE edit {ln(r)}, stock {ln(ref)}")
    check("scale: the SCALE menu's edit (LEVEL: BD's length) applied as without the page", ln(r) == ln(ref) != ln(a),
          (ln(a), ln(r), ln(ref)))
    s4 = [x for x in evs(r, "s2d") if x["kind"] == 4 and x["t"] > 1.8 and x["body"][0] == 0]
    check("scale: 2D 04 (SCALE) reports BD's new length", bool(s4) and s4[-1]["body"][1] == ln(r), evs(r, "s2d")[-3:])
    n = e.run("scale-no", 3200, opened + keys + [(2500, "press", "NO")], sends=sends)
    m = [(x["on"], x["reason"]) for x in evs(n, "mode")]
    check("scale: NO closes the menu: the host's frame again, the page still open", n["oled"] == bytes(fb) and
          m == [(1, 0)], (S.diff(n["oled"], bytes(fb)), m))


# 1042: the real host's catch mask (rytm-teensy core/ui/remote.cpp kCatchKeys + a page with knobs A..H: send_mask)
HOST_KEYS = [0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x84, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x10, 0xB0, 0xB4, 0xB5, 0xB1,
             0x81, 0x82, 0x86] + list(range(0x70, 0x78))
# the stock overlays the host's mask leaves reachable with the page open: (name, keys, the overlay's vtable) [measured,
# rytm-emu rui1042: each one's top view on a Rytm whose page never opened]
POPUPS = [
    ("tempo", [(1200, "press", "TEMPO")], "401d55dc"),                                          # TempoMenuView
    ("taptempo", [(1200, "press", "FUNC", 1000), (1300, "press", "TEMPO", 800)], "401d54c0"),    # TapTempoView
    ("ptnmode", [(1200, "press", "FUNC", 400), (1300, "press", "BANK_A")], "401d6e18"),          # PopupWindow PTN: ...
    ("copy", [(1200, "press", "FUNC", 400), (1300, "press", "RECORD")], "401d6e18"),             # PopupWindow COPY PATTERN
    ("fix", [(1200, "press", "FUNC", 400), (1300, "press", "FIX")], "40234b90"),                 # FixSetupMenuView
    ("click", [(1200, "press", "FUNC", 400), (1300, "press", "RTRG")], "401cd758"),              # MetronomeMenuView
    ("sound", [(1200, "press", "FUNC", 400), (1300, "press", "MUTE")], "401e8df8"),              # SoundMenuView
    ("song", [(1200, "press", "FUNC", 400), (1300, "press", "PERF")], "401d2694"),               # SongMenuView
    ("pattern", [(1200, "press", "FUNC", 400), (1300, "press", "SCNE")], "401e6294"),            # PatternMenuView
    ("track", [(1200, "press", "FUNC", 400), (1300, "press", "CHRO")], "401ec0fc"),              # TrackMenuView
    ("browser", [(1200, "press", "FUNC", 400), (1300, "press", "PUSH_LEVEL")], "401d2904"),      # SoundBrowser
    ("save", [(1150, "press", "FUNC", 250), (1200, "press", "SCNE"), (1400, "press", "DOWN"), (1550, "press", "YES")],
     "401d6e18"),                                                     # PATTERN menu, SAVE PATTERN: PopupWindow SAVED
    ("songname", [(1100, "press", "FUNC", 400), (1200, "press", "PERF"), (1500, "press", "DOWN"), (1600, "press", "DOWN"),
                  (1700, "press", "YES")], "401d6af4", 2400),               # SONG menu, SAVE: NameView (the name prompt)
]


def t_popups(e):
    """1042: the stock overlays under the page. With the page open (TRK + YES, the host's frame and its real catch mask),
    each stock menu / popup the mask leaves reachable (TEMPO, FUNC + TEMPO, FUNC + BANK / REC / FIX / RTRG / MUTE / PERF /
    SCNE / CHRO / LEVEL's push) is on the glass as on a Rytm whose page never opened (the page steps aside, as 1038's
    SCALE), no key of the gesture reaches the host; TEMPO's knob edits the tempo as stock; NO closes TEMPO and the
    PATTERN menu (its DOWN / NO stock's) and the host's frame is back with the page still open; the COPY toast goes by
    itself and the frame comes back."""
    import protocol as P
    from concurrent.futures import ThreadPoolExecutor
    fb = bytearray(1024)
    for x in range(128):
        for y in range(64):
            if (x // 8 + y // 8) & 1:
                fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    frame = P.rui_rect(5, 0, 0, 16, 8, bytes(fb)) + P.rui_commit(5)
    mask = P.rui_mask(encs=range(8), keys=HOST_KEYS)
    opened = [(300, "press", "TRK", 200), (400, "press", "YES")]
    sends = [(650, mask), (700, frame)]
    top = lambda x: e.peek(x["snap"][0], e.sym("sv") + 88, 4).hex()   # noqa: E731

    def pair(p):
        n, keys, vt = p[:3]
        end = p[3] if len(p) > 3 else 1800
        return n, vt, e.run(f"pop-{n}", end, opened + keys, sends=sends), e.run(f"pop-{n}-ref", end, keys)
    sel = [p for p in POPUPS if not os.environ.get("POPUPS") or p[0] in os.environ["POPUPS"].split(",")]
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(pair, sel))
    for n, vt, r, f in res:
        k = [(x["code"], x["down"]) for x in evs(r, "key")]
        print(f"  {n}: top {top(r)} (stock {top(f)}), keys to the host {k}")
        check(f"popups {n}: stock's overlay on top ({vt}), as without the page", top(r) == top(f) == vt, (top(r), top(f)))
        check(f"popups {n}: the screen is stock's overlay, as on a Rytm whose page never opened",
              r["oled"] == f["oled"] and r["oled"] != bytes(fb), S.diff(r["oled"], f["oled"]))
        check(f"popups {n}: no key of the gesture reached the host", not k, k)
    # TEMPO's UP edits the tempo as stock (+0.1 BPM a press; knobs A..H and LEVEL do not, stock 1.73 in rytm-emu); NO
    # closes the menu: the host's frame, the page still open
    tk = [(1200, "press", "TEMPO"), (1500, "press", "UP"), (1700, "press", "UP")]
    tempo = lambda x: int.from_bytes(e.peek(x["snap"][0], 0x40287c9c, 4), "big")   # noqa: E731
    a = e.run("pop-tempo-knob", 2200, opened + tk, sends=sends)
    b = e.run("pop-tempo-knob-ref", 2200, tk)
    print(f"  tempo word: page {tempo(a)}, stock {tempo(b)}; keys to the host {evs(a, 'key')[:3]}")
    check("popups tempo: the menu's UP edits the tempo as without the page", tempo(a) == tempo(b) != 15240,
          (tempo(a), tempo(b)))
    c = e.run("pop-tempo-no", 2600, opened + tk + [(2200, "press", "NO")], sends=sends)
    m = [(x["on"], x["reason"]) for x in evs(c, "mode")]
    check("popups tempo: NO closes the menu: the host's frame again, the page still open",
          c["oled"] == bytes(fb) and m == [(1, 0)], (S.diff(c["oled"], bytes(fb)), m))
    check("popups tempo: no key or turn to the host", not evs(c, "key") and not evs(c, "enc"),
          (evs(c, "key"), evs(c, "enc")[:2]))
    pk = [(1200, "press", "FUNC", 400), (1300, "press", "SCNE"), (1700, "press", "DOWN"), (2000, "press", "NO")]
    p = e.run("pop-pattern-no", 2600, opened + pk, sends=sends)
    m = [(x["on"], x["reason"]) for x in evs(p, "mode")]
    check("popups pattern: DOWN / NO in the PATTERN menu are stock's; after NO the host's frame, the page open",
          p["oled"] == bytes(fb) and m == [(1, 0)] and not evs(p, "key"), (S.diff(p["oled"], bytes(fb)), m, evs(p, "key")))
    q = e.run("pop-copy-gone", 4000, opened + [(1200, "press", "FUNC", 400), (1300, "press", "RECORD")], sends=sends)
    check("popups copy: the COPY PATTERN toast goes by itself and the host's frame is back", q["oled"] == bytes(fb),
          S.diff(q["oled"], bytes(fb)))


LIST = dict(gr=0, wt=1, ms=2)   # 47's list byte: 0 GRANULAR SRC, 1 WAVETABLE TBL, 2 MULTISAMPLE INST


def t_banka(e):
    """1043: bank A's text like B..H's on all three machines (no more GRANULAR's IN MAIN .. texts or a number, no more
    min(v, total - 1)). Each screen is compared with a run where the host names that row with the text expected, so
    equal screens mean that text: before any 47, index 5 reads A005 and index 0 OFF; a 47 with bank byte 0 (the host's
    form from now on, total 127) names its rows (row 5 VOX A5: the screen differs from A005 and equals the old bank-A
    form's, no bank byte, with the same row); a row the 47 left unnamed reads A009. rui1042 fails: GRANULAR's 5 read BT,
    WAVETABLE's / MULTISAMPLE's a number, index 0 IN / 0, the old form clamped."""
    for key in ("gr", "wt", "ms"):
        sn, l = machine(e, key), LIST[key]
        run = lambda n, v, *nm: e.run(f"banka-{key}-{n}", 1500, snap=sn,   # noqa: E731
                                      sends=[(150 + 20 * i, m) for i, m in enumerate(nm)] + [(300, w48(v, 0))])
        n5, a5 = run("n5", 5), run("a5", 5, names47(l, 1, 127, 0, 5, ["A005"]))
        n0, o0 = run("n0", 0), run("o0", 0, names47(l, 1, 127, 0, 0, ["OFF"]))
        check(f"banka {key}: no names, index 5 reads A005", n5["oled"] == a5["oled"], S.diff(n5["oled"], a5["oled"]))
        check(f"banka {key}: no names, index 0 reads OFF", n0["oled"] == o0["oled"], S.diff(n0["oled"], o0["oled"]))
        rows = ["OFF", "ONE", "TWO", "THREE", "FOUR", "VOX A5", "SIX", "SEVEN"]
        new = run("b0", 5, names47(l, 1, 127, 0, 0, rows))
        old = run("old", 5, names47(l, 1, 8, None, 0, rows))
        check(f"banka {key}: a 47 with bank byte 0 names row 5 (the screen differs from A005)", new["oled"] != n5["oled"])
        check(f"banka {key}: the old bank-A 47 (no bank byte) shows the same row 5 name", old["oled"] == new["oled"],
              S.diff(old["oled"], new["oled"]))
        nine, a9 = run("n9", 9, names47(l, 1, 127, 0, 0, rows)), run("a9", 9, names47(l, 1, 127, 0, 9, ["A009"]))
        check(f"banka {key}: a row the 47 left unnamed reads A009", nine["oled"] == a9["oled"], S.diff(nine["oled"], a9["oled"]))


def t_tbldef(e):
    """1043: WAVETABLE's default TBL 1 (A001): a new WAVETABLE track's P1 word is 0x0100 and the record's default (+0x10)
    0x100; its text is row 1's (A001 with no names: the screen equals the host naming row 1 A001; with bank A's names
    row 1's name). GRANULAR SRC stays 10 (0x0a00), MULTISAMPLE INST 0. rui1042 fails WAVETABLE's (0)."""
    for key, want in (("gr", 0x0a00), ("wt", 0x0100), ("ms", 0x0000)):
        sn = machine(e, key)
        w, d = e.word0(sn[0]), int.from_bytes(e.peek(sn[0], B_REC_P1 + 0x10, 4), "big")
        print(f"  {key}: P1 word {w:#06x}, record default {d:#x}")
        check(f"tbldef {key}: the new track's P1 word {want:#06x}", w == want, hex(w))
        check(f"tbldef {key}: the record's default {want:#x}", d == want, hex(d))
    sn = machine(e, "wt")
    n = e.run("tbldef-none", 1500, snap=sn)
    a = e.run("tbldef-a001", 1500, snap=sn, sends=[(300, names47(1, 1, 127, 0, 1, ["A001"]))])
    b = e.run("tbldef-basic", 1500, snap=sn, sends=[(300, names47(1, 1, 127, 0, 0, ["OFF", "BASIC"]))])
    z = e.run("tbldef-off", 1500, snap=sn, sends=[(300, w48(0, 0))])
    check("tbldef wt: the default's text is A001 with no names", n["oled"] == a["oled"], S.diff(n["oled"], a["oled"]))
    check("tbldef wt: the default's text is not index 0's (OFF)", n["oled"] != z["oled"])
    check("tbldef wt: with bank A's names the default shows row 1's name (differs from A001)", b["oled"] != n["oled"])
    check("tbldef wt: the word is still 0x0100 after the names", e.word0(b["snap"][0]) == 0x0100, hex(e.word0(b["snap"][0])))


# ---- 1045: DSP SAMPLE's SMP banked (word 19, P11: index << 8 | bank << 5, the SAMPLES pool's 8 banks) -------------
REC = lambda r: 0x401bf918 + 0x34 * r   # noqa: E731  (a parameter record: +0x04 index, +0x0c max, +0x14 fine)
REC_SMP = 441          # DSP SAMPLE's own word-19 record since 1045 (was stock's 41; TUN, word 17, is stock's 39)
P_SMP = 10             # P11 = word 19 (sound index 9 + 10)


def w48s(v, bank, *extra):
    """48 0 10 <index> <bank << 4> [flags]: BD's P11 (SMP) = index << 8 | bank << 5."""
    return sx(0x48, 0, P_SMP, v, bank << 4, *extra)


def smp(e, snap, t=0):
    return int.from_bytes(e.kword(snap, t, P_SMP), "big")


def t_dspknob(e):
    """DSP SAMPLE (BD), its SMPL page, SMP (knob A) with no host frame: the word C005 (0x0540) set by 48 0 10 5 <C>,
    answered 0; turned up / down one detent (3 x 8 counts, as t_knob) it steps the index and keeps bank C (0x0640 /
    0x0440), never opens stock's
    SAMPLE SLOT list (SampleListView); its 2A P11 carries the 14 bits. The records: SMP 441 (index 19, max 0x7fe0, fine
    1), TUN back on stock's 39, stock's 41 untouched (0x7f00, fine 0)."""
    sn = machine(e, "ds")
    r = e.run("dspknob-set", 1500, snap=sn, sends=[(300, w48s(5, 2))])
    check("dspknob: 48 0 10 5 <C> -> word 19 = 0x0540, answered 0", smp(e, r["snap"][0]) == 0x0540 and
          [x["status"] for x in evs(r, "w48")] == [0], (hex(smp(e, r["snap"][0])), evs(r, "w48")))
    for d, want in (("+8", 0x0640), ("-8", 0x0440)):
        r = e.run(f"dspknob{d}", 3500, [(1200, "turn", f"0:{d}", 3, 100)], snap=sn,
                  sends=[(300, w48s(5, 2))])
        w = smp(e, r["snap"][0])
        b2 = [x["vt"] for x in evs(r, "v2b")]
        print(f"  {d}: word 19 {w:#06x}, tops {sorted(set(b2))}")
        check(f"dspknob {d}: one index a detent, bank C kept ({want:#06x})", w == want, hex(w))
        check(f"dspknob {d}: stock's SAMPLE SLOT list never opened (no SampleListView on top)", "401e70d4" not in b2, b2)
    rs = e.peek(sn[0], REC(REC_SMP), 0x34)
    r41 = e.peek(sn[0], REC(41), 0x34)
    r39 = e.peek(sn[0], REC(39), 0x28)
    print(f"  441 {rs[:0x28].hex()}\n  41  {r41[:0x28].hex()}\n  39  {r39.hex()}")
    check("dspknob: record 441 = SMP: index 19, max 0x7fe0, fine 1", rs[4:8] == bytes.fromhex("00000013") and
          rs[12:16] == bytes.fromhex("00007fe0") and rs[20:24] == bytes.fromhex("00000001"), rs[:24].hex())
    check("dspknob: stock's record 41 untouched (index 19, max 0x7f00, fine 0)", r41[4:8] == bytes.fromhex("00000013") and
          r41[12:16] == bytes.fromhex("00007f00") and r41[20:24] == bytes.fromhex("00000000"), r41[:24].hex())


def t_dsplist(e):
    """The list on DSP SAMPLE (7h): SMP, knob A of the SRC page, the host drawing: the first turn opens it (4A 0 1 <P11 =
    5 . C> 0, the word unmoved); further turns reach the host as 32 0, RIGHT as 31; YES closes it (why 1); the host's
    48 0 10 9 <B> 1 (no trig held) writes the kit: 0x0920, answered 0. NO closes with why 2, nothing written; another knob
    closes it (why 3); ENG never moves."""
    sn = machine(e, "ds", True)
    v0 = 5 << 7 | 0x20
    ev = [(1200, "turn", "0:+8", 1, 50), (1500, "turn", "0:+8", 3, 100), (1900, "press", "RIGHT", 100),
          (2300, "press", "YES", 100)]
    r = e.run("dsplist", 3600, ev, snap=sn, answer=True, sends=[(300, w48s(5, 2)), (2800, w48s(9, 1, 1))])
    ls_, k, en = lsev(r), [(x["code"], x["down"]) for x in evs(r, "key")], evs(r, "enc")
    v29 = [(x["track"], x["on"]) for x in evs(r, "v29")]
    w = smp(e, r["snap"][0])
    print(f"  4A {ls_}; 29 {v29}; keys {k}; turns {[(x['enc'], x['delta']) for x in en]}; word {w:#06x}; 48 {evs(r, 'w48')}")
    check("dsplist: opened by SMP (4A on, P11 = 5 . C, why 0), closed by YES (why 1)", ls_ == [(1, v0, 0), (0, v0, 1)], ls_)
    check("dsplist: no 29 around it: the SRC view stays on", (0, 0) not in v29, v29)
    check("dsplist: the turns after the opening one reach the host on encoder 0", bool(en) and
          all(x["enc"] == 0 for x in en) and sum(x["delta"] for x in en) > 0, en)
    check("dsplist: RIGHT down / up reaches the host, YES never as a 31", k == [(0x41, 1), (0x41, 0)], k)
    check("dsplist: the host's 48 0 10 9 <B> 1 wrote the kit: 0x0920, answered 0",
          w == 0x0920 and [x["status"] for x in evs(r, "w48")][-1:] == [0], (hex(w), evs(r, "w48")))
    a = [x["vals"][P_SMP - x["first"]] for x in evs(r, "v2a") if x["first"] <= P_SMP < x["first"] + x["n"]]
    check("dsplist: the view's 2A carries P11's 14 bits, the host's write in the end (9 . B)", a[-1:] == [9 << 7 | 0x10], a)
    r = e.run("dsplist-no", 2600, [(1200, "turn", "0:+8", 1, 50), (1600, "press", "NO")],
              snap=sn, answer=True, sends=[(300, w48s(5, 2))])
    check("dsplist: NO closes it (why 2), the word unchanged (0x0540)", lsev(r)[-1:] == [(0, v0, 2)] and
          smp(e, r["snap"][0]) == 0x0540, (lsev(r), hex(smp(e, r["snap"][0]))))
    e0 = e.kword(sn[0], 0, 0)
    r = e.run("dsplist-knob", 3000, [(1200, "turn", "0:+8", 1, 50), (1600, "turn", "1:+8", 6, 50)],
              snap=sn, answer=True, sends=[(300, w48s(5, 2))])
    check("dsplist: knob B closes it (why 3) and goes to stock; ENG (word 0) unmoved", lsev(r)[-1:] == [(0, v0, 3)] and
          e.kword(r["snap"][0], 0, 0) == e0, (lsev(r), e0.hex()))
    r = e.run("dsplist-nohost", 2600, [(1200, "turn", "0:+8", 3, 100)], snap=machine(e, "ds"),
              host=False, sends=[(300, w48s(5, 2))])
    check("dsplist: no host: no list", not lsev(r), lsev(r))


def t_dspbrowse(e):
    """FUNC + YES on DSP SAMPLE's open list -> 4A 0 3 <P11> 0 (the host's file browser for the row), as on GRANULAR."""
    sn = machine(e, "ds", True)
    v0 = 5 << 7 | 0x20
    ev = [(1200, "turn", "0:+8", 1, 50), (1500, "press", "FUNC", 150), (1550, "press", "YES", 50),
          (1900, "press", "DOWN", 50), (2600, "press", "YES", 50)]
    # (the host's clock runs ~0.2 s behind the emulator's here: its 4A 0 0 well before the YES)
    r = e.run("dspbrowse", 3400, ev, snap=sn, answer=True, sends=[(300, w48s(5, 2)), (1700, sx(0x4A, 0, 1)),
                                                                 (2100, sx(0x4A, 0, 0))])
    ls_, k = lsev(r), [(x["code"], x["down"]) for x in evs(r, "key")]
    print(f"  4A {ls_}; keys {k}")
    check("dspbrowse: opened, FUNC + YES -> 4A on 3, closed by YES after the host's 4A 0 0 (why 1)",
          ls_ == [(1, v0, 0), (3, v0, 0), (0, v0, 1)], ls_)
    check("dspbrowse: DOWN reaches the host while its browser is open", (0x43, 1) in k, k)


def t_dsptext(e):
    """SMP's value text on the SMPL page (no host frame): the word C005 with no names reads C005 (the screen equals the
    host naming row 5 of bank C "C005"); bank C's names (47 list 0, bank byte 2) name it (the screen differs); index 0
    reads OFF; an old bank-A word 0x0500 reads A005."""
    sn = machine(e, "ds")
    run = lambda n, v, b, *nm: e.run(f"dsptext-{n}", 1800, [], snap=sn,   # noqa: E731
                                     sends=[(150 + 20 * i, m) for i, m in enumerate(nm)] + [(300, w48s(v, b))])
    n5, c5 = run("n5", 5, 2), run("c5", 5, 2, names47(0, 1, 127, 2, 5, ["C005"]))
    v5 = run("v5", 5, 2, names47(0, 1, 127, 2, 0, ["OFF", "ONE", "TWO", "THREE", "FOUR", "VOX C5"]))
    o0, f0 = run("o0", 0, 2), run("f0", 0, 2, names47(0, 1, 127, 2, 0, ["OFF"]))
    a5, aa = run("a5", 5, 0), run("aa", 5, 0, names47(0, 1, 127, 0, 5, ["A005"]))
    check("dsptext: no names, 5 . C reads C005", n5["oled"] == c5["oled"], S.diff(n5["oled"], c5["oled"]))
    check("dsptext: bank C's names name it (the screen differs from C005)", v5["oled"] != n5["oled"])
    check("dsptext: index 0 reads OFF", o0["oled"] == f0["oled"], S.diff(o0["oled"], f0["oled"]))
    check("dsptext: an old word 0x0500 reads A005", a5["oled"] == aa["oled"], S.diff(a5["oled"], aa["oled"]))


def t_dsplock(e):
    """A DSP SAMPLE lock on bank C over a power-off: GRID REC, T1 held, SMP turned on the SMPL page (no host frame: stock's
    lock path through 0029) from 5 . C: step 1's live lock keeps bank C (fraction 0x40), the word still 0x0540; the stored
    copy has SMP's slot then its fine slot (80 80); power off, cold boot on that card: the lock is back at 16 bits."""
    sn = machine(e, "ds")
    ev = [(800, "press", "RECORD"), (1500, "press", "T1", 1900), (1800, "turn", "0:+8", 9, 100),
          (3600, "press", "RECORD")]
    r = e.run("dsplock", 4500, ev, snap=sn, sends=[(300, w48s(5, 2))])
    s = r["snap"]
    lk, w = e.live_lock(s[0], 0, k=19), smp(e, s[0])
    print(f"  lock {lk:#06x}, word {w:#06x}")
    check("dsplock: step 1's live lock is index . bank C (fraction 0x40), the word still 0x0540",
          lk != 0xffff and lk & 0xff == 0x40 and lk >> 8 != 5 and w == 0x0540, (hex(lk), hex(w)))
    fl = e.peek(s[0], LIVE_LOCKS_BD + 5632 + 19, 1)[0]
    check("dsplock: the track's fine flag for SMP is set", fl == 1, fl)
    sl = e.stored_slots(s[0])
    used = [(j, t, tr, v[:2].hex()) for j, (t, tr, v) in enumerate(sl) if t != 0xff]
    ty = [j for j, (t, tr, v) in enumerate(sl) if tr == 0 and t != 0xff and t != 0x80 and v[0] == lk >> 8]
    ok = bool(ty) and ty[-1] + 1 < 72 and sl[ty[-1] + 1][0] == 0x80 and sl[ty[-1] + 1][2][0] == (lk & 0xff) >> 1
    check("dsplock: stored: SMP's slot with the index, then the fine slot (80 80) with 0x20", ok, used[-4:])
    card = os.path.join(e.out, "bk_dsplock.img")
    if os.path.exists(card):
        os.remove(card)
    subprocess.run(["cp", "-c", os.path.join(EMU, e.card), card], check=True)
    try:
        p = e.run("dsplock-off", 1000, snap=s, host=False, extra=["--card", card, "--power-off", f"{s[1] + 100}M"])
        check("dsplock: the power-off handler saved the state", "power off: handler finished" in p["out"])
        c = e.run("dsplock-cold", 22000, cold_card=card, host=False)
        cl, cw = e.live_lock(c["snap"][0], 0, k=19), smp(e, c["snap"][0])
        print(f"  after the cold boot: lock {cl:#06x}, word {cw:#06x}")
        check("dsplock: after the cold boot the lock is back at 16 bits (bank C kept), the word 0x0540", cl == lk and cw == 0x0540,
              (hex(cl), hex(cw)))
    finally:
        os.remove(card)


def t_dspold(e):
    """Old kits read as bank A: on the previous build (OLD_TAG, default rui1043: SMP stock's record 41) BD on DSP SAMPLE with
    SMP 5 (stock's slot record: 7 bits) and a step-1 lock of 7 (T1 held, 48 cannot lock: the knob through stock's list is
    not scriptable, so the lock is made by 48 with flags 1 while T1 is held in GRID REC... on that build 48 1 on P11 writes
    the kit); powered off on a card; this build cold-booted on that card: word 19 = 0x0500 (A005: bank A), its 2A P11
    5 << 7 | 0."""
    old = os.environ.get("OLD_TAG", "rui1043")
    o = Emu(old)
    keys = UI["list_open"] + ["DOWN"] * DOWNS["ds"] + [UI["list_confirm"]]
    ev = [(500 + 300 * i, "press", k) for i, k in enumerate(keys)]
    t = 500 + 300 * len(keys) + 1500
    r = o.run("dspold-make", t + 1000, ev, sends=[(t, sx(0x48, 0, P_SMP, 5))])
    w_old = smp(o, r["snap"][0])
    check(f"dspold: on {old} SMP = 5 (0x0500)", w_old == 0x0500, hex(w_old))
    card = os.path.join(e.out, "bk_dspold.img")
    if os.path.exists(card):
        os.remove(card)
    subprocess.run(["cp", "-c", os.path.join(EMU, o.card), card], check=True)
    try:
        p = o.run("dspold-off", 1000, snap=r["snap"], host=False, extra=["--card", card, "--power-off", f"{r['snap'][1] + 100}M"])
        check("dspold: the power-off handler saved the state", "power off: handler finished" in p["out"])
        c = e.run("dspold-cold", 22000, cold_card=card, host=True)
        cw = smp(e, c["snap"][0])
        a = [x["vals"][P_SMP - x["first"]] for x in evs(c, "v2a") if x["first"] <= P_SMP < x["first"] + x["n"]]
        print(f"  this build on the old card: word 19 {cw:#06x}, machine {e.peek(c['snap'][0], 0x8000EA00, 1)[0]}")
        check("dspold: this build reads the old SMP 5 as 0x0500 (A005, bank A)", cw == 0x0500, hex(cw))
    finally:
        os.remove(card)


def t_salist(e):
    """0.5.0 SAMPLER (43): SMP is knob A of its SRC page, as DSP SAMPLE's (P11, word 19, record 441): the host drawing,
    the first turn opens the list (4A 0 1 <P11 = 5 . C> 0, the word unmoved), YES closes it (why 1), the host's
    48 0 10 9 <B> 1 writes the kit (0x0920, answered 0); GRID REC with T1 and T3 held: 48 0 10 9 <C> 1 locks P11 on
    steps 1 and 3 (answered 4), the kit word unchanged."""
    sn = machine(e, "sa", True)
    v0 = 5 << 7 | 0x20
    ev = [(1200, "turn", "0:+8", 1, 50), (1500, "turn", "0:+8", 3, 100), (2300, "press", "YES", 100)]
    r = e.run("salist", 3600, ev, snap=sn, answer=True, sends=[(300, w48s(5, 2)), (2800, w48s(9, 1, 1))])
    ls_, w = lsev(r), smp(e, r["snap"][0])
    print(f"  4A {ls_}; word {w:#06x}; 48 {evs(r, 'w48')}")
    check("salist: opened by SMP (4A on, P11 = 5 . C, why 0), closed by YES (why 1)", ls_ == [(1, v0, 0), (0, v0, 1)], ls_)
    check("salist: the host's 48 0 10 9 <B> 1 wrote the kit: 0x0920, answered 0",
          w == 0x0920 and [x["status"] for x in evs(r, "w48")][-1:] == [0], (hex(w), evs(r, "w48")))
    # the SRC view again (29 0 1: the full 2A) and BD selected again (49 1 2 / 3 for it)
    r = e.run("salist-2a", 3000, [(500, "press", "FLTR"), (1000, "press", "SD"), (1400, "press", "BD"), (1800, "press", "SRC")],
              snap=sn, answer=True)
    p18 = [v for x in evs(r, "v2a") if x["track"] == 0 for i, v in enumerate(x["vals"]) if x["first"] + i < 8]
    k8 = [list(e.kword(sn[0], 0, i)) for i in range(8)]
    print(f"  2A {[(x['first'], x['n']) for x in evs(r, 'v2a')]}; 49 1 3 {[x['body'][:11] for x in evs(r, 'd49') if x['kind'] == 3]}")
    check("salist: the 2A's P1..P8 are 0 (as the 03 / 04), whatever the kit words", bool(p18) and not any(p18), (p18, k8))
    d3 = [x["body"] for x in evs(r, "d49") if x["kind"] == 3 and x["body"][0] == 0]
    check("salist: 49 1 3 (the Pi display) reports SAMPLER's P1..P8 as 0", bool(d3) and all(not any(b[1 + 5 * k] for k in range(8)) for b in d3),
          d3[-1:])
    ev = [(700, "press", "RECORD"), (900, "press", "T1", 1500), (950, "press", "T3", 1450),
          (1200, "turn", "0:+8", 1, 50), (1500, "turn", "0:+8", 2, 100), (1900, "press", "YES"), (2800, "press", "RECORD")]
    r = e.run("salistlock", 3500, ev, snap=sn, answer=True, sends=[(300, w48s(5, 2)), (2050, w48s(9, 2, 1))])
    s = r["snap"][0]
    l1, l3, l2, w = e.live_lock(s, 0, k=19), e.live_lock(s, 2, k=19), e.live_lock(s, 1, k=19), smp(e, s)
    print(f"  4A {lsev(r)}; 48 {evs(r, 'w48')}; locks {l1:#06x} {l2:#06x} {l3:#06x}; word {w:#06x}")
    check("salist: trigs held: answered 4 (locked), steps 1 and 3 at 0x0940, step 2 not, the kit word 0x0540",
          [x["status"] for x in evs(r, "w48")][-1:] == [4] and l1 == 0x0940 and l3 == 0x0940 and l2 == 0xffff and w == 0x0540,
          (evs(r, "w48"), hex(l1), hex(l2), hex(l3), hex(w)))


def t_saopen(e):
    """SAMPLER's list by the other ways in (as DSP SAMPLE's): UP + SRC from FLTR -> the list on SMP (4A on, P11 = 5 . C,
    why 0); FUNC + YES on its SRC view -> the list and the host's browser (4A on, then 3 why 6)."""
    sn = machine(e, "sa", True)
    v0 = 5 << 7 | 0x20
    r = e.run("saupsrc", 3000, [(500, "press", "FLTR"), (900, "press", "UP", 300), (1000, "press", "SRC")], snap=sn, answer=True,
              sends=[(300, w48s(5, 2))])
    print(f"  UP + SRC: 4A {lsev(r)}")
    check("saopen: UP + SRC -> the list on SMP (4A on, P11 = 5 . C, why 0)", lsev(r)[:1] == [(1, v0, 0)], lsev(r))
    r = e.run("safuncyes", 2600, [(1200, "press", "FUNC", 500), (1400, "press", "YES", 100)], snap=sn, answer=True,
              sends=[(300, w48s(5, 2))])
    print(f"  FUNC + YES: 4A {lsev(r)}")
    check("saopen: FUNC + YES on the SRC view -> the list and its browser (on, then 3 why 6), P11",
          [(x[0], x[1], x[2]) for x in lsev(r)][:2] == [(1, v0, 0), (3, v0, 6)], lsev(r))


def t_sa2a(e):
    """SAMPLER's 2A while its SRC view is on (knobs SMP STRT END PLAY / TUNE FINE LOOP LEV): P9..P16 are the words 17..24
    whichever knob shows them. The host's 48 0 8..15 set TUNE 40 FINE 50 PLAY 29 STRT 10 END 100 LOOP 60 LEV 90 (and
    SMP 5 . C); each P's last 2A value is its kit word (14 bits); STRT (B) turned up then reports P13 = word 21, P9 unmoved."""
    sn = machine(e, "sa", True)
    vals = {8: 40, 9: 50, 11: 29, 12: 10, 13: 100, 14: 60, 15: 90}
    sends = [(300, w48s(5, 2))] + [(500 + 200 * i, sx(0x48, 0, p, v, 0)) for i, (p, v) in enumerate(vals.items())]
    ev = [(500, "press", "FLTR"), (900, "press", "SRC"), (2600, "turn", "1:+8", 3, 100)]
    r = e.run("sa2a", 3800, ev, snap=sn, answer=True, sends=sends)
    s = r["snap"][0]
    last = {}
    for x in evs(r, "v2a"):
        if x["track"] == 0:
            for i, v in enumerate(x["vals"]):
                last[x["first"] + i] = v
    words = {p: int.from_bytes(e.kword(s, 0, p), "big") for p in range(8, 16)}
    want = {p: (w >> 8) << 7 | (w & 0xff) >> 1 for p, w in words.items()}
    print(f"  48 {[(x['param'], x['status']) for x in evs(r, 'w48')]}; words {[(p, hex(w)) for p, w in words.items()]}; "
          f"2A {[(p, last.get(p)) for p in range(8, 16)]}")
    check("sa2a: the host's 48s written (FINE 50, PLAY 29, END 100, LEV 90)", words[9] >> 8 == 50 and words[11] >> 8 == 29 and
          words[13] >> 8 == 100 and words[15] >> 8 == 90, words)
    check("sa2a: STRT (B) turned up: word 21 past 10, TUNE (word 17) still 40", words[12] >> 8 > 10 and words[8] >> 8 == 40, words)
    check("sa2a: each P9..P16's last 2A value is its word 17..24 (P-number = word, not knob)",
          all(last.get(p) == want[p] for p in range(8, 16)), ([(p, last.get(p), want[p]) for p in range(8, 16)]))


def t_sabusy(e):
    """A host 48 to a SAMPLER track that is not the selected one is written (answered 0) even while the shared records are
    another machine's (BD MULTISAMPLE selected): SMP (P11, DSP SAMPLE's own record 441) and, since the re-review, P9..P16
    too (the shared records' kind is 0x36, >= 53: the kit's drain writes the word whatever machine they are set up for, and
    kit_param_changed does not clamp to their range): STRT (P13) 30, TUNE (P9) 100 (beyond MULTISAMPLE's own TUNE look)."""
    sn = machine(e, "ms")
    keys = ["SD"] + UI["list_open"] + ["DOWN"] * DOWNS["sa_sd"] + [UI["list_confirm"]] + ["BD"]
    r = e.run("sabusy-sd", 500 + 300 * len(keys) + 1500, [(500 + 300 * i, "press", k) for i, k in enumerate(keys)], snap=sn)
    m = [e.peek(r["snap"][0], 0x8000EA00 + t, 1)[0] for t in (0, 1)]
    check("sabusy: BD MULTISAMPLE (selected), SD SAMPLER", m == [52, 43], m)
    r = e.run("sabusy", 2000, [], snap=r["snap"], answer=True,
              sends=[(500, sx(0x48, 1, P_SMP, 9, 1 << 4)), (900, sx(0x48, 1, 12, 30, 0)), (1300, sx(0x48, 1, 8, 100, 0))])
    st = [(x["track"], x["param"], x["status"]) for x in evs(r, "w48")]
    w, w21, w17 = smp(e, r["snap"][0], 1), e.kword(r["snap"][0], 1, 12)[0], e.kword(r["snap"][0], 1, 8)[0]
    print(f"  48 {st}; SD's word 19 {w:#06x}, 21 {w21}, 17 {w17}")
    check("sabusy: 48 1 10 (SMP) answered 0 and written (9 . B = 0x0920)", st[:1] == [(1, P_SMP, 0)] and w == 0x0920, (st, hex(w)))
    check("sabusy: 48 1 12 (STRT) and 48 1 8 (TUNE) answered 0 and written (30, 100) while BD's MULTISAMPLE holds the records",
          st[1:] == [(1, 12, 0), (1, 8, 0)] and w21 == 30 and w17 == 100, (st, w21, w17))
    # both tracks SAMPLER (BD selected: the shared records SAMPLER's): P12..P16 accepted on SD
    sn = machine(e, "sa")
    keys = ["SD"] + UI["list_open"] + ["DOWN"] * DOWNS["sa_sd"] + [UI["list_confirm"]] + ["BD"]
    r = e.run("sabusy-sd2", 500 + 300 * len(keys) + 1500, [(500 + 300 * i, "press", k) for i, k in enumerate(keys)], snap=sn)
    m = [e.peek(r["snap"][0], 0x8000EA00 + t, 1)[0] for t in (0, 1)]
    vals = [57, 20, 100, 40, 90]
    r = e.run("sabusy2", 2600, [], snap=r["snap"], answer=True, sends=[(500 + 300 * i, sx(0x48, 1, 11 + i, v, 0)) for i, v in enumerate(vals)])
    st = [(x["param"], x["status"]) for x in evs(r, "w48")]
    got = [e.kword(r["snap"][0], 1, 11 + i)[0] for i in range(5)]
    check("sabusy: BD and SD SAMPLER (BD selected): 48 1 11..15 answered 0, SD's words 20..24 written", m == [43, 43] and
          st == [(11 + i, 0) for i in range(5)] and got == vals, (m, st, got))


def t_dsplistlock(e):
    """GRID REC, T1 and T3 held, DSP SAMPLE's list opened by SMP on the SMPL page and YES pressed while they are held: the
    host's 48 0 10 9 <C> 1 locks P11 on steps 1 and 3 (answered 4) at 0x0940 (fine), the kit word stays 0x0540."""
    sn = machine(e, "ds", True)
    ev = [(700, "press", "RECORD"), (900, "press", "T1", 1500), (950, "press", "T3", 1450),
          (1200, "turn", "0:+8", 1, 50), (1500, "turn", "0:+8", 2, 100), (1900, "press", "YES"), (2800, "press", "RECORD")]
    r = e.run("dsplistlock", 3500, ev, snap=sn, answer=True, sends=[(300, w48s(5, 2)), (2050, w48s(9, 2, 1))])
    s = r["snap"][0]
    l1, l3, l2, w = e.live_lock(s, 0, k=19), e.live_lock(s, 2, k=19), e.live_lock(s, 1, k=19), smp(e, s)
    print(f"  4A {lsev(r)}; 48 {evs(r, 'w48')}; locks {l1:#06x} {l2:#06x} {l3:#06x}; word {w:#06x}")
    check("dsplistlock: 4A open then YES", [x[2] for x in lsev(r)] == [0, 1], lsev(r))
    check("dsplistlock: answered 48 1 0 10 4 (locked)", [x["status"] for x in evs(r, "w48")][-1:] == [4], evs(r, "w48"))
    check("dsplistlock: steps 1 and 3 locked to 0x0940, step 2 not, the kit word still 0x0540",
          l1 == 0x0940 and l3 == 0x0940 and l2 == 0xffff and w == 0x0540, (hex(l1), hex(l2), hex(l3), hex(w)))


# ---- TBLB (P13, word 12, SMPL E) gets TBL's pool list on the SMPL page of a WAVETABLE track (the host's 4A 7D 1 announce,
# the 4A frame's 6th byte 12, knob E = encoder 4) --------------------------------------------------------------------
P_TBLB = 12
ANN = sx(0x4A, 0x7D, 1)                # the host's announce: it draws the P13 list (after each hello)
SMPL = [(700, "press", "SMPL")]
TB0 = 5 << 7 | 0x50                    # P13's word 5 . F as the 4A carries it


def w48b(v, bank, *extra):
    """48 0 12 <index> <bank << 4> [flags]: BD's P13 (TBLB) = index << 8 | bank << 5."""
    return sx(0x48, 0, P_TBLB, v, bank << 4, *extra)


def lsp(r):
    return [x.get("p") for x in evs(r, "ls")]


def t_tblblist(e):
    """TBLB's list: WAVETABLE (BD), the SMPL page, the host announced (4A 7D 1) and drawing: knob E's first turn opens it
    (4A 0 1 <P13 = 5 . F> 0 with the 6th byte 12, the word unmoved); 29 0 1 turns the view on over the SMPL page; further
    turns reach the host on encoder 4; YES closes it (why 1, byte 12), the view goes (29 0 0); the host's 48 0 12 9 <B> 1
    writes P13 (0x0920, answered 0) and P1 stays."""
    sn = machine(e, "wt", True)
    ev = SMPL + [(1200, "turn", "4:+8", 1, 50), (1500, "turn", "4:+8", 3, 100), (2300, "press", "YES", 100)]
    r = e.run("tblblist", 3600, ev, snap=sn, answer=True, sends=[(300, w48b(5, 5)), (350, ANN), (2800, w48b(9, 1, 1))])
    ls_, en, k = lsev(r), evs(r, "enc"), [(x["code"], x["down"]) for x in evs(r, "key")]
    v29 = [(x["track"], x["on"]) for x in evs(r, "v29")]
    w = int.from_bytes(e.kword(r["snap"][0], 0, P_TBLB), "big")
    print(f"  4A {ls_} p {lsp(r)}; 29 {v29}; turns {[(x['enc'], x['delta']) for x in en]}; keys {k}; word {w:#06x}; 48 {evs(r, 'w48')}")
    check("tblblist: opened by knob E (4A on, P13 = 5 . F, why 0), closed by YES (why 1)", ls_ == [(1, TB0, 0), (0, TB0, 1)], ls_)
    check("tblblist: both frames carry the 6th byte 12", lsp(r) == [12, 12], lsp(r))
    check("tblblist: the view comes on over the SMPL page (29 0 1) and goes with the list (29 0 0 last)",
          (0, 1) in v29 and v29[-1] == (0, 0), v29)
    check("tblblist: the turns after the opening one reach the host on encoder 4",
          bool(en) and all(x["enc"] == 4 for x in en) and sum(x["delta"] for x in en) > 0, en)
    check("tblblist: YES never goes to the host as a 31", not k, k)
    check("tblblist: the host's 48 0 12 9 <B> 1 wrote P13: 0x0920, answered 0",
          w == 0x0920 and [x["status"] for x in evs(r, "w48")][-1:] == [0], (hex(w), evs(r, "w48")))
    check("tblblist: P1 (TBL) untouched", e.kword(r["snap"][0], 0, 0) == e.kword(sn[0], 0, 0),
          (e.kword(r["snap"][0], 0, 0).hex(), e.kword(sn[0], 0, 0).hex()))


def t_tblbbrowse(e):
    """The open P13 list as TBL's: RIGHT down / up reach the host (31); NO closes it (why 2, the word unchanged); knob F
    closes it (why 3); FUNC + YES on the open list -> 4A 0 3 <P13> 0 with the byte 12 (the host's browser); FUNC + YES on the
    SMPL page of a WAVETABLE track opens the list with the browser at once (4A on, then 4A 3 why 6)."""
    sn = machine(e, "wt", True)
    send = [(300, w48b(5, 5)), (350, ANN)]
    r = e.run("tblbbrowse-keys", 3000, SMPL + [(1200, "turn", "4:+8", 1, 50), (1600, "press", "RIGHT", 100),
                                                (2000, "press", "NO")], snap=sn, answer=True, sends=send)
    k = [(x["code"], x["down"]) for x in evs(r, "key")]
    check("tblbbrowse: RIGHT down / up reaches the host, NO closes (why 2), P13 unchanged (0x05a0)",
          k == [(0x41, 1), (0x41, 0)] and lsev(r)[-1:] == [(0, TB0, 2)] and
          e.kword(r["snap"][0], 0, P_TBLB) == bytes([5, 0xa0]), (k, lsev(r)))
    r = e.run("tblbbrowse-knob", 3000, SMPL + [(1200, "turn", "4:+8", 1, 50), (1600, "turn", "5:+8", 6, 50)], snap=sn,
              answer=True, sends=send)
    check("tblbbrowse: knob F closes it (why 3)", lsev(r)[-1:] == [(0, TB0, 3)], lsev(r))
    ev = SMPL + [(1200, "turn", "4:+8", 1, 50), (1500, "press", "FUNC", 150), (1550, "press", "YES", 50)]
    r = e.run("tblbbrowse-fy", 3000, ev, snap=sn, answer=True, sends=send + [(2200, sx(0x4A, 0, 1))])
    check("tblbbrowse: FUNC + YES on the open list -> 4A on 3 with the byte 12", lsev(r) == [(1, TB0, 0), (3, TB0, 0)] and
          lsp(r) == [12, 12], (lsev(r), lsp(r)))
    ev = SMPL + [(1200, "press", "FUNC", 150), (1250, "press", "YES", 50)]
    r = e.run("tblbbrowse-smpl", 3000, ev, snap=sn, answer=True, sends=send + [(2200, sx(0x4A, 0, 1))])
    check("tblbbrowse: FUNC + YES on the SMPL page: the list with the browser (4A on 0, 4A 3 why 6), byte 12",
          lsev(r)[:2] == [(1, TB0, 0), (3, TB0, 6)] and lsp(r)[:2] == [12, 12], (lsev(r), lsp(r)))


def t_tblblock(e):
    """GRID REC, T1 and T3 held, the P13 list opened by knob E and YES pressed while they are held: the host's 48 0 12 9 <C> 1
    locks P13 on steps 1 and 3 (answered 4) at 0x0940 (fine), step 2 not, the kit word stays 0x05a0, P1 not locked."""
    sn = machine(e, "wt", True)
    ev = [(600, "press", "RECORD"), (700, "press", "SMPL"), (900, "press", "T1", 1500), (950, "press", "T3", 1450),
          (1200, "turn", "4:+8", 1, 50), (1500, "turn", "4:+8", 2, 100), (1900, "press", "YES"), (2800, "press", "RECORD")]
    r = e.run("tblblock", 3500, ev, snap=sn, answer=True, sends=[(300, w48b(5, 5)), (350, ANN), (2100, w48b(9, 2, 1))])
    s = r["snap"][0]
    k = 9 + P_TBLB
    l1, l3, l2 = (e.live_lock(s, i, k=k) for i in (0, 2, 1))
    p1 = e.live_lock(s, 0, k=9)
    w = int.from_bytes(e.kword(s, 0, P_TBLB), "big")
    print(f"  4A {lsev(r)}; 48 {evs(r, 'w48')}; locks {l1:#06x} {l2:#06x} {l3:#06x}; P1 lock {p1:#06x}; word {w:#06x}")
    check("tblblock: 4A open then YES", [x[2] for x in lsev(r)] == [0, 1], lsev(r))
    check("tblblock: answered 48 1 0 12 4 (locked)", [x["status"] for x in evs(r, "w48")][-1:] == [4], evs(r, "w48"))
    check("tblblock: steps 1 and 3 locked to 0x0940, step 2 not, the kit word still 0x05a0",
          l1 == 0x0940 and l3 == 0x0940 and l2 == 0xffff and w == 0x05a0, (hex(l1), hex(l2), hex(l3), hex(w)))
    check("tblblock: P1 not locked on step 1", p1 == 0xffff, hex(p1))
    fl = e.peek(s, LIVE_LOCKS_BD + 5632 + k, 1)[0]
    check("tblblock: the track's fine flag for P13 is set (the saved lock keeps the bank)", fl == 1, fl)


def t_tblbold(e):
    """An old host (no 4A 7D 1): knob E on the SMPL page is the banked step as before (0x05a0 -> 0x06a0 / 0x04a0), no 4A, no
    view (no 29 0 1 after the page change), the host drawing or not."""
    sn = machine(e, "wt", True)
    for d, want in (("+8", bytes([6, 0xa0])), ("-8", bytes([4, 0xa0]))):
        r = e.run(f"tblbold{d}", 3500, SMPL + [(1200, "turn", f"4:{d}", 3, 100)], snap=sn, answer=True,
                  sends=[(300, w48b(5, 5))])
        v29 = [(x["track"], x["on"]) for x in evs(r, "v29") if x["t"] > 1.0]
        w = e.kword(r["snap"][0], 0, P_TBLB)
        check(f"tblbold knob E {d}: no announce: one index a detent, the bank kept ({want.hex()}), no 4A, no 29 1",
              w == want and not lsev(r) and (0, 1) not in v29, (w.hex(), lsev(r), v29))


def t_tblbguard(e):
    """The announce alone opens nothing: a GRANULAR and a DSP SAMPLE track's knob E on its SMPL page, and a WAVETABLE track's
    knob E on the SRC page (that is P5, not P13), give no list; the P13 list is for WAVETABLE's SMPL page only."""
    for key, page, enc in (("gr", SMPL, "4"), ("ds", SMPL, "4"), ("wt", [], "4")):
        sn = machine(e, key)
        r = e.run(f"tblbguard-{key}", 2800, page + [(1200, "turn", f"{enc}:+8", 1, 50), (1500, "turn", f"{enc}:+8", 3, 100)],
                  snap=sn, answer=True, sends=[(350, ANN)])
        check(f"tblbguard {key}: knob E after the announce opens no list", not lsev(r), lsev(r))

def t_tblbgate(e):
    """The announce lives for one hello (M1): after a re-hello answer (3C with flags bit 0) with no new announce knob E on the
    SMPL page is the banked step again (0x06a0), no 4A; announced again after the re-hello it opens the list; a port drop
    clears it too (the host gone 1.0..1.6 s, no announce after the re-plug)."""
    sn = machine(e, "wt", True)
    turn = [(2600, "turn", "4:+8", 3, 100)]
    r = e.run("tblbgate-rehello", 3800, SMPL + turn, snap=sn, answer=True,
              sends=[(300, w48b(5, 5)), (350, ANN), (900, sx(0x3C, 1))])
    w = e.kword(r["snap"][0], 0, P_TBLB)
    hh = [round(x["t"], 2) for x in evs(r, "hello")]
    check("tblbgate: a re-hello answered (a hello went out) and no new announce: knob E is the banked step (0x06a0), no 4A",
          bool(hh) and w == bytes([6, 0xa0]) and not lsev(r), (hh, w.hex(), lsev(r)))
    r = e.run("tblbgate-again", 3800, SMPL + [(2600, "turn", "4:+8", 1, 50)], snap=sn, answer=True,
              sends=[(300, w48b(5, 5)), (350, ANN), (900, sx(0x3C, 1)), (1500, ANN)])
    check("tblbgate: announced again after the re-hello: knob E opens the list", lsev(r)[:1] == [(1, TB0, 0)], lsev(r))
    base = sn[1] + S.restart_ms(sn) / 5   # (the run's own wait first)
    r = e.run("tblbgate-drop", 6500, SMPL + [(5000, "turn", "4:+8", 3, 100)], snap=sn, answer=True,
              sends=[(300, w48b(5, 5)), (350, ANN)], extra=["--usb-host-gone", f"{base + 1000 / 5:g}M:{base + 1600 / 5:g}M"])
    w = e.kword(r["snap"][0], 0, P_TBLB)
    check("tblbgate: a port drop clears it: after the re-plug (no announce) knob E is the banked step, no 4A",
          w == bytes([6, 0xa0]) and not lsev(r), (w.hex(), lsev(r)))


def t_tblbnodraw(e):
    """A host that announced but does not draw (M2): its 4A open is dropped (no frame): the list closes after ~1 s (why 5);
    the next knob E turn is the banked step (0x06a0), no second list, until the next hello. A host that went silent after the
    announce (stopped at 0.6 s, idle 1 s): knob E is the banked step too."""
    sn = machine(e, "wt", True)
    ev = SMPL + [(1200, "turn", "4:+8", 1, 50), (3500, "turn", "4:+8", 3, 100)]
    r = e.run("tblbnodraw", 4500, ev, snap=sn, answer=False, sends=[(300, w48b(5, 5)), (350, ANN)])
    w = e.kword(r["snap"][0], 0, P_TBLB)
    ons = [x for x in lsev(r) if x[0] == 1]
    check("tblbnodraw: one open (why 5 close after ~1 s), then knob E is the banked step (0x06a0) and opens nothing",
          len(ons) == 1 and lsev(r)[-1:] == [(0, TB0, 5)] and w == bytes([6, 0xa0]), (lsev(r), w.hex()))
    r = e.run("tblbidle", 4500, SMPL + [(3000, "turn", "4:+8", 3, 100)], snap=sn, answer=True, stop_at=0.6,
              sends=[(300, w48b(5, 5)), (350, ANN)])
    w = e.kword(r["snap"][0], 0, P_TBLB)
    check("tblbnodraw: a host silent for over a second: knob E is the banked step, no 4A", w == bytes([6, 0xa0]) and not lsev(r), (w.hex(), lsev(r)))
    r = e.run("tblbnodraw-hello", 4500, SMPL + [(1200, "turn", "4:+8", 1, 50), (3000, "turn", "4:+8", 1, 50)], snap=sn,
              answer=False, sends=[(300, w48b(5, 5)), (350, ANN), (2500, sx(0x3C, 1)), (2700, ANN)])
    hh = [round(x["t"], 2) for x in evs(r, "hello")]
    check("tblbnodraw: a later hello clears the lock (review L-C): after the non-drawing close, a re-hello (3C 1) and a new "
          "announce, knob E opens the list again (a second open, closed again why 5: still no frame)",
          bool(hh) and [x[0] for x in lsev(r)] == [1, 0, 1, 0] and lsev(r)[2][1] == TB0 and lsev(r)[3][2] == 5, (hh, lsev(r)))


def t_tblbcover(e):
    """Every other list's frames stay as they were, the announce seen: WAVETABLE's TBL (knob A, SRC page) and GRANULAR's SRC:
    12-byte 4A frames, open and close; DSP SAMPLE's SMP on its SRC page the same; and a P13 list does not open when a BANK key
    is held over the SMPL page (the page covered)."""
    for key, name in (("wt", "TBL"), ("gr", "SRC"), ("ds", "SMP")):
        sn = machine(e, key, True)
        r = e.run(f"tblbcover-{key}", 3000, [(800, "turn", "0:+8", 1, 50), (1100, "turn", "0:+8", 3, 100),
                                             (2000, "press", "YES", 100)], snap=sn, answer=True, sends=[(350, ANN)])
        check(f"tblbcover {name}: its list opens and closes with 12-byte frames (no 6th byte)",
              [x[0] for x in lsev(r)] == [1, 0] and lsp(r) == [None, None], (lsev(r), lsp(r)))
    sn = machine(e, "wt", True)
    r = e.run("tblbcover-bank", 2800, SMPL + [(1000, "press", "BANK_A", 1500), (1200, "turn", "4:+8", 1, 50)], snap=sn,
              answer=True, sends=[(350, ANN)])
    check("tblbcover: a BANK key held over the SMPL page: knob E opens no list", not lsev(r), lsev(r))


def t_preset(e):
    """0.4.0: JUNO's and 6-OP FM's PAT as the bank list, the host drawing: knob A's first turn opens it (4A 0 1 <P1> 0) with
    PAT unmoved, YES closes it (why 1), the host's 48 0 0 <row> 0 1 sets PAT, answered 0; NO closes with why 2, PAT unchanged
    (0.5.0: FUNC + NO too, as NO: no 31, unlike the sample lists' FUNC + NO);
    FUNC + YES on the page: the list with the card's presets (on 3, why 6); no frame from the host: no list (0029's stepped
    knob stays); trigs held: PAT locked on those steps, the kit's word unchanged."""
    for key in ("jn", "fm"):
        sn = machine(e, key, True)
        w0 = e.kword(sn[0], 0, 0)
        cap = (300, sx(0x4A, 0x7F, 1))   # the host's "I draw the preset list"
        r = e.run(key + "-preset-old", 2600, [(1200, "turn", "0:+8", 3, 100)], snap=sn, answer=True)
        check(f"preset {key}: an older host (its frame, no 4A 7F): no list, the plain PAT knob", not lsev(r) and e.kword(r["snap"][0], 0, 0) != w0,
              (lsev(r), e.kword(r["snap"][0], 0, 0).hex()))
        r = e.run(key + "-preset", 3000, [(1200, "turn", "0:+8", 1, 50), (1500, "turn", "0:+8", 3, 100), (1900, "press", "YES", 100)],
                  snap=sn, answer=True, sends=[cap, (2300, sx(0x48, 0, 0, 7, 0, 1))])
        ls_, w, en = lsev(r), e.kword(r["snap"][0], 0, 0), evs(r, "enc")
        print(f"  {key}: 4A {ls_}; word {w.hex()} (was {w0.hex()}); 48 {evs(r, 'w48')}; turns {[(x['enc'], x['delta']) for x in en]}")
        check(f"preset {key}: opened by knob A, closed by YES", [x[0] for x in ls_] == [1, 0] and ls_[-1][2] == 1, ls_)
        check(f"preset {key}: the turns reach the host", bool(en) and all(x["enc"] == 0 for x in en), en)
        check(f"preset {key}: the host's 48 set PAT 7, answered 0", [x["status"] for x in evs(r, "w48")][-1:] == [0] and w[0] == 7, (w.hex(), evs(r, "w48")))
        r = e.run(key + "-preset-no", 2600, [(1200, "turn", "0:+8", 1, 50), (1600, "press", "NO")], snap=sn, answer=True, sends=[cap])
        check(f"preset {key}: NO closes it (why 2), PAT unchanged", lsev(r)[-1:] and lsev(r)[-1][2] == 2 and e.kword(r["snap"][0], 0, 0) == w0,
              (lsev(r), e.kword(r["snap"][0], 0, 0).hex()))
        r = e.run(key + "-preset-fno", 2600, [(1200, "turn", "0:+8", 1, 50), (1500, "press", "FUNC", 300), (1600, "press", "NO", 50)],
                  snap=sn, answer=True, sends=[cap])
        check(f"preset {key}: FUNC + NO closes it as NO does (why 2, no 31: the host's 4A 0 closes its list), PAT unchanged",
              [(x[0], x[2]) for x in lsev(r)] == [(1, 0), (0, 2)] and not evs(r, "key") and e.kword(r["snap"][0], 0, 0) == w0,
              (lsev(r), evs(r, "key"), e.kword(r["snap"][0], 0, 0).hex()))
        r = e.run(key + "-preset-add", 2600, [(1200, "press", "FUNC", 500), (1400, "press", "YES", 100)], snap=sn, answer=True, sends=[cap])
        print(f"  {key}: FUNC + YES {lsev(r)}")
        check(f"preset {key}: FUNC + YES: the list and its files (on 1, on 3 why 6)", [(x[0], x[2]) for x in lsev(r)][:2] == [(1, 0), (3, 6)], lsev(r))
        r = e.run(key + "-preset-nohost", 2600, [(1200, "turn", "0:+8", 3, 100)], snap=machine(e, key), host=False)
        check(f"preset {key}: no host: no list, the knob steps PAT", not lsev(r) and e.kword(r["snap"][0], 0, 0) != e.kword(machine(e, key)[0], 0, 0),
              (lsev(r), e.kword(r["snap"][0], 0, 0).hex()))
        ev = [(700, "press", "RECORD"), (900, "press", "T1", 1500), (950, "press", "T3", 1450),
              (1200, "turn", "0:+8", 1, 50), (1500, "turn", "0:+8", 2, 100), (1900, "press", "YES"), (2800, "press", "RECORD")]
        r = e.run(key + "-preset-lock", 3500, ev, snap=sn, answer=True, sends=[cap, (2050, sx(0x48, 0, 0, 9, 0, 1))])
        s = r["snap"][0]
        l1, l2, l3, w = e.live_lock(s, 0, k=9), e.live_lock(s, 1, k=9), e.live_lock(s, 2, k=9), e.kword(s, 0, 0)
        print(f"  {key}: locks {l1:#06x} {l2:#06x} {l3:#06x}; word {w.hex()}; 48 {evs(r, 'w48')}")
        check(f"preset {key}: trigs held: PAT 9 locked on steps 1 and 3, the kit's word kept", l1 >> 8 == 9 and l3 >> 8 == 9 and l2 == 0xffff and w == w0 and
              [x["status"] for x in evs(r, "w48")][-1:] == [4], (hex(l1), hex(l2), hex(l3), w.hex()))


def t_dspnrpn(e):
    """What SMP sends on MIDI (rytm-teensy sim/song_e2e.py's walk: ENCODER DEST INT+EXT; the song recorder drops a banked
    track's SMP CC / NRPN, its kSrc has the 14 bits): with PARAM OUTPUT NRPN, SMP from 5 . C one detent up sends NRPN
    1:11 = 6 / 0x20 (the bank in the LSB) [measured]; with PARAM OUTPUT CC (the walk without its CC -> NRPN step) a CC
    with the index alone."""
    sys.path.insert(0, os.path.join(S.TEENSY, "sim"))
    from song_e2e import WALK
    k = next(i for i in range(len(WALK) - 1) if WALK[i:i + 2] == ["DOWN", "LEFT"])
    out = {}
    for mode, walk in (("nrpn", list(WALK)), ("cc", list(WALK[:k + 1]) + list(WALK[k + 2:]))):
        ev = [(500 + 400 * i, "press", x) for i, x in enumerate(walk)]
        W = e.run(f"dspnrpn-walk-{mode}", 500 + 400 * len(walk) + 1000, ev)["snap"]
        keys = UI["list_open"] + ["DOWN"] * DOWNS["ds"] + [UI["list_confirm"]]
        D = e.run(f"dspnrpn-ds-{mode}", 500 + 300 * len(keys) + 1500, [(500 + 300 * i, "press", x) for i, x in enumerate(keys)],
                  snap=W)["snap"]
        r = e.run(f"dspnrpn-{mode}", 3000, [(1000, "turn", "0:+8", 3, 100)], snap=D,
                  sends=[(300, w48s(5, 2))], midi_out=True)
        out[mode] = r["midi"]
        print(f"  {mode}: DIN {r['midi'][-24:].hex(' ')}")
    want = bytes([0xB0, 0x63, 0x01, 0xB0, 0x62, 0x0B, 0xB0, 0x06, 0x06, 0xB0, 0x26, 0x20])
    check("dspnrpn: NRPN 1:11 = 6 / 0x20 (index 6, bank C in the LSB)", want in out["nrpn"], out["nrpn"].hex(" ")[-120:])
    cc = [(out["cc"][i + 1], out["cc"][i + 2]) for i in range(len(out["cc"]) - 2) if out["cc"][i] == 0xB0]
    check("dspnrpn: CC mode: a CC with the index alone (6)", any(v == 6 for _, v in cc), cc[-4:])


def t_upsrc(e):
    """1046, UP + SRC: the selected track's source list in one press. GRANULAR (the host draws): from FLTR, UP + SRC ->
    the SRC page (stock's: SRC reaches it), and the list opens on knob A once the view shows the host's frame (4A 0 1
    <P1 = 5 . F> 0, the word unmoved); knob A's turns then go to the host (32 0). DSP SAMPLE the same (7h), 4A with P11 =
    5 . C. No drawing host: no list (the
    SRC page as SRC alone). A held trig: UP + SRC is not taken (seq mode's lock key; here GRID REC on a stock track:
    stock's SRC)."""
    v0 = 5 << 7 | 0x50
    sn = machine(e, "gr", True)
    r = e.run("upsrc", 3000, [(500, "press", "FLTR"), (900, "press", "UP", 300), (1000, "press", "SRC"),
                              (2000, "turn", "0:+8", 2, 100)], snap=sn, answer=True, sends=[(300, w48(5, 5))])
    en = evs(r, "enc")
    print(f"  gr: 4A {lsev(r)}; turns {[(x['enc'], x['delta']) for x in en]}; word {e.word0(r['snap'][0]):#06x}")
    check("upsrc: GRANULAR, UP + SRC -> the list (4A on, P1 = 5 . F, why 0), the word unmoved",
          lsev(r)[:1] == [(1, v0, 0)] and e.word0(r["snap"][0]) == 0x05a0, (lsev(r), hex(e.word0(r["snap"][0]))))
    check("upsrc: knob A then the list's (32 0 to the host)", bool(en) and all(x["enc"] == 0 for x in en), en)
    r = e.run("upsrc-nohost", 2500, [(500, "press", "FLTR"), (900, "press", "UP", 300), (1000, "press", "SRC")],
              snap=machine(e, "gr"), sends=[(300, w48(5, 5))])
    check("upsrc: no frame from the host: no list", not lsev(r), lsev(r))
    ds = machine(e, "ds", True)
    r = e.run("upsrc-ds", 3000, [(900, "press", "UP", 300), (1000, "press", "SRC")], snap=ds, answer=True,
              sends=[(300, w48s(5, 2))])
    v29 = [(x["track"], x["on"]) for x in evs(r, "v29")]
    print(f"  ds: 4A {lsev(r)}; 29 {v29}")
    check("upsrc: DSP SAMPLE, UP + SRC -> the list on SMP (4A on, P11 = 5 . C), the view on",
          lsev(r)[:1] == [(1, 5 << 7 | 0x20, 0)], (lsev(r), v29))
    r = e.run("upsrc-trig", 2500, [(500, "press", "FLTR"), (700, "press", "RECORD"), (800, "press", "T1", 600),
                                   (900, "press", "UP", 300), (1000, "press", "SRC")], snap=sn, answer=True,
              sends=[(300, w48(5, 5))])
    check("upsrc: a trig held (GRID REC, a stock track: SRC its lock page): UP + SRC is stock's SRC, no list",
          not lsev(r), lsev(r))


def t_latehost(e):
    """A Sidecar that arrives long after the Rytm's boot (a cable moved, no host until now) with a SRC page already up, on WAVETABLE:
    the Rytm's hello, its 29 0 1, the host's frame, the panel shows it, knob A opens the list. The same after a USB drop."""
    keys = UI["list_open"] + ["DOWN"] * DOWNS["wt"] + [UI["list_confirm"]]
    ev = [(500 + 300 * i, "press", k) for i, k in enumerate(keys)]
    a = e.run("late-nohost", 500 + 300 * len(keys) + 1500, ev, host=False)
    r = e.run("late", 4000, [(2500, "turn", "0:+8", 1, 50)], snap=a["snap"], answer=True)
    v29 = [(x["track"], x["on"]) for x in evs(r, "v29")]
    print(f"  29 {v29}; 4A {lsev(r)}; show {e.sv(r['snap'][0]).get('show')}")
    check("latehost: 29 0 1 after the hello", (0, 1) in v29, v29)
    check("latehost: knob A opens the list", bool(lsev(r)) and lsev(r)[0][0] == 1, lsev(r))
    base = e.base[1] if False else a["snap"][1]
    t0, t1 = base + 1000 / 5, base + 3000 / 5
    d = e.run("late-drop", 7000, [(6000, "turn", "0:+8", 1, 50)], snap=a["snap"], answer=True, extra=["--usb-host-gone", f"{t0:g}M:{t1:g}M"])
    v29 = [(x["track"], x["on"]) for x in evs(d, "v29")]
    print(f"  drop: 29 {v29}; 4A {lsev(d)}")
    check("latehost: a drop: 29 again, knob A opens the list", v29.count((0, 1)) >= 2 and bool(lsev(d)), (v29, lsev(d)))


# 1048: POLY CONFIG, the track menu's last item (FUNC + CHRO; TRIGS SETUP, PAD SCALE, RELOAD TRACK, SAVE TRACK, U1..U5,
# POLY CONFIG [measured]). The menu opens on its first item; nine DOWNs reach the tenth.
VT_TRACKMENU, VT_POPUP = "401ec0fc", "401d6e18"
TO_POLY = [(1000, "press", "FUNC", 300), (1050, "press", "CHRO")] + [(1600 + 200 * i, "press", "DOWN") for i in range(9)]
PM = ("owed", "adds", "picks", "opens", "hints", "nohost", "notrack")


def pm(e, r):
    b = e.peek(r["snap"][0], e.sym("pm"), 4 * len(PM))
    return {k: int.from_bytes(b[4 * i:4 * i + 4], "big") for i, k in enumerate(PM)}


def checker():
    fb = bytearray(1024)
    for x in range(128):
        for y in range(64):
            if (x // 8 + y // 8) & 1:
                fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    return fb


def t_polymenu(e):
    """1048: POLY CONFIG in the track menu. With a host that has drawn (a frame committed, the page closed): FUNC + CHRO,
    DOWN x 9, YES -> 30 0x20 1 0 (the page opens on BD's POLY CONFIG), the menu gone, the host's frame on the glass; the
    item was added once at boot. With TRK + SD selecting SD first: 30 0x21. With the page open (TRK + YES) the menu steps
    it aside (1042), YES on POLY CONFIG sends the 30 again (0x20, no leave) and the host's frame is back. Without a
    host that drew: no 30, the NO SIDECAR popup over the menu, pm.nohost 1; a frame drawn before the port's hello does
    not count (a host that has drawn on this connection)."""
    import protocol as P
    fb = checker()
    frame = P.rui_rect(5, 0, 0, 16, 8, bytes(fb)) + P.rui_commit(5)
    top = lambda x: e.peek(x["snap"][0], e.sym("sv") + 88, 4).hex()   # noqa: E731
    yes = [(3500, "press", "YES")]
    frame2 = P.rui_rect(6, 0, 0, 16, 8, bytes(fb)) + P.rui_commit(6)
    a = e.run("poly-menu", 4300, TO_POLY + yes, sends=[(800, frame), (3900, frame2)])   # (the real host draws after the 30)
    m = [(x["page"], x["on"], x["reason"]) for x in evs(a, "mode")]
    s = pm(e, a)
    print(f"  menu: 30s {m}, top {top(a)}, pm {s}")
    check("polymenu: POLY CONFIG's YES -> 30 0x20 1 0 (BD), once", m == [(0x20, 1, 0)], m)
    check("polymenu: the item added once at boot; one pick, one open", s["adds"] == 1 and s["picks"] == 1 and
          s["opens"] == 1 and not s["nohost"], s)
    check("polymenu: the menu closed (TrackMenuView no longer on top), the host's frame on the glass",
          top(a) != VT_TRACKMENU and a["oled"] == bytes(fb), (top(a), S.diff(a["oled"], bytes(fb))))
    b = e.run("poly-menu-sd", 4300, [(600, "press", "TRK", 250), (700, "press", "SD")] + TO_POLY + yes,
              sends=[(800, frame)])
    m = [(x["page"], x["on"], x["reason"]) for x in evs(b, "mode")]
    check("polymenu: SD selected (TRK + SD): 30 0x21 1 0", m == [(0x21, 1, 0)], m)
    opened = [(600, "press", "TRK", 200), (700, "press", "YES")]   # (after the port's hello, ~0.5 s)
    mask = P.rui_mask(encs=range(8), keys=HOST_KEYS)   # the real host's mask (1042's popups)
    later = [(x[0] + 1000,) + tuple(x[1:]) for x in TO_POLY + yes]   # (the mask on the Rytm before FUNC + CHRO)
    c = e.run("poly-menu-aside", 5300, opened + later, sends=[(850, mask), (900, frame)])
    m = [(x["page"], x["on"], x["reason"]) for x in evs(c, "mode")]
    s = pm(e, c)
    print(f"  aside: 30s {m}, pm {s}")
    check("polymenu: the page open, the menu over it: YES -> the 30 again (0x20), no leave", m == [(0, 1, 0), (0x20, 1, 0)]
          and s["hints"] == 1 and not s["opens"], (m, s))
    check("polymenu: the menu gone, the host's frame back", c["oled"] == bytes(fb) and top(c) != VT_TRACKMENU,
          (top(c), S.diff(c["oled"], bytes(fb))))
    d = e.run("poly-menu-nohost", 4300, TO_POLY + yes)
    m = [(x["page"], x["on"], x["reason"]) for x in evs(d, "mode")]
    s = pm(e, d)
    print(f"  no host: 30s {m}, top {top(d)}, pm {s}")
    check("polymenu: no host that drew: no 30, the popup (NO SIDECAR), nohost 1", not m and s["nohost"] == 1 and
          not s["owed"] and top(d) in (VT_POPUP, VT_TRACKMENU), (m, s, top(d)))
    f = e.run("poly-menu-early", 4300, TO_POLY + yes, sends=[(200, frame)])
    check("polymenu: a frame only before the hello: NO SIDECAR (nohost 1, no 30)",
          not evs(f, "mode") and pm(e, f)["nohost"] == 1, (evs(f, "mode"), pm(e, f)))
    ref = e.run("poly-menu-nohost-ref", 4300, TO_POLY)
    check("polymenu: no host: the screen is not the menu's alone (the popup over it)", d["oled"] != ref["oled"])


def t_uplrlist(e):
    """fk2 (review M1: the bank-list guard): the host claims UP + LEFT / RIGHT (4A 7E 1). UP held + SRC opens GRANULAR's
    list (1046) while UP is still held; RIGHT then is the list's (31 0x41 down / up to the host), never 49 1 1 16."""
    v0 = 5 << 7 | 0x50
    sn = machine(e, "gr", True)
    r = e.run("uplrlist", 3000, [(500, "press", "FLTR"), (900, "press", "UP", 1000), (1000, "press", "SRC"),
                                 (1600, "press", "RIGHT", 50)], snap=sn, answer=True,
              sends=[(300, w48(5, 5)), (350, sx(0x4A, 0x7E, 1))])
    pages = [x["body"][0] for x in evs(r, "d49") if x["kind"] == 1]
    k = [(x["code"], x["down"]) for x in evs(r, "key")]
    print(f"  4A {lsev(r)}; 49 1 1 {pages}; keys {k}")
    check("uplrlist: claimed, the list open (UP + SRC), UP still held + RIGHT: the list's 31 0x41 down / up, no 49 1 1 16",
          lsev(r)[:1] == [(1, v0, 0)] and 16 not in pages and (0x41, 1) in k and (0x41, 0) in k, (lsev(r), pages, k))


MS_ARM = sx(0x5A, 0x0B, 1)   # ms_emu.py's ARM (5A 01 0B 1), sent at 140 ms as there
MS_NOLOCK = 248                # ms_emu.py's MS_OFF


def t_srcside(e):
    """0.5.2 rc4 (rc3 on hardware): SAMPLER's SRC view drawn by the host, armed, PAGE + T15 held (side A). Knob A
    (SMP, the source) opens no list (no 4A), moves nothing (the word as before) and is NOT LOCKABLE (ms.nolock), no
    2D 01 12 for it; knob B: a 2D 01 12 0 0 <w> (side A, BD, a P word, not SMP's 19) and the host's readout (5A 01 08)
    drawn over the view: the header's field (rows 0..8, columns 0..69) is not the host's frame, the rest is. Without the
    side: knob A opens the list as before (4A on, why 0)."""
    sn = machine(e, "sa", True)
    w0 = smp(e, sn[0])
    side = [(600, "press", "PAGE", 1800), (650, "press", "T15", 1700)]
    r = e.run("srcside-a", 2600, side + [(1200, "turn", "0:+8", 3, 100)], snap=sn, answer=True, sends=[(140, MS_ARM)])
    s = r["snap"][0]
    nl = int.from_bytes(e.peek(s, e.sym("ms") + MS_NOLOCK, 4), "big")
    d12 = [x["body"] for x in evs(r, "s2d") if x["kind"] == 0x12]
    print(f"  knob A under the side: 4A {lsev(r)}; word {w0:#06x} -> {smp(e, s):#06x}; nolock {nl}; 2D 12 {d12}")
    check("srcside: knob A under the side opens no list (no 4A)", not lsev(r), lsev(r))
    check("srcside: knob A under the side leaves the source (SMP word unchanged)", smp(e, s) == w0, (hex(w0), hex(smp(e, s))))
    check("srcside: knob A under the side is NOT LOCKABLE (ms.nolock, no 2D 01 12)", nl >= 1 and not d12, (nl, d12))
    rd = sx(0x5A, 0x08, 8, *b"A TUN 64")
    r = e.run("srcside-b", 1900, side + [(1200, "turn", "1:+8", 3, 100)], snap=sn, answer=True,
              sends=[(140, MS_ARM), (1500, rd)])
    d12 = [x["body"] for x in evs(r, "s2d") if x["kind"] == 0x12]
    print(f"  knob B under the side: 2D 12 {d12}")
    check("srcside: knob B under the side: 2D 01 12 side A, track 0, a P word (9..24, not SMP 19)",
          bool(d12) and all(b[0] == 0 and b[1] == 0 and 9 <= b[2] <= 24 and b[2] != 19 for b in d12), d12)
    o, f = r["oled"] or b"", r["frame"] or b""

    def bits(fb, x, y):
        return fb[8 * x + 7 - (y >> 3)] >> (y & 7) & 1
    inf = [(x, y) for x in range(70) for y in range(9)]
    out = [(x, y) for x in range(128) for y in range(64) if not (x < 70 and y < 9)]
    check("srcside: the readout drawn over the view (the header field is not the host's frame)",
          bool(o) and bool(f) and any(bits(o, x, y) != bits(f, x, y) for x, y in inf))
    check("srcside: the rest of the glass is the host's frame", bool(o) and bool(f) and
          all(bits(o, x, y) == bits(f, x, y) for x, y in out))
    r = e.run("srcside-late", 3200, side + [(1200, "turn", "1:+8", 3, 100)], snap=sn, answer=True,
              sends=[(140, MS_ARM), (1500, rd)])
    check("srcside: 1.7 s after the readout the whole glass is the host's frame again", r["oled"] == r["frame"],
          S.diff(r["oled"], r["frame"]))
    g = machine(e, "gr", True)
    r = e.run("srcside-gr", 2600, side + [(1200, "turn", "0:+8", 3, 100)], snap=g, answer=True,
              sends=[(140, MS_ARM), (300, w48(5, 5))])
    print(f"  GRANULAR knob A under the side: 4A {lsev(r)}; word {e.word0(r['snap'][0]):#06x}")
    check("srcside: GRANULAR's SRC under the side: no list, the word the host's 5 . F (0x05a0)",
          not lsev(r) and e.word0(r["snap"][0]) == 0x05a0, (lsev(r), hex(e.word0(r["snap"][0]))))
    r = e.run("srcside-none", 2000, [(1200, "turn", "0:+8", 1, 50)], snap=sn, answer=True, sends=[(140, MS_ARM)])
    check("srcside: armed, no side: knob A opens the list as before (4A on, why 0)", lsev(r)[:1] == [(1, w0 >> 1, 0)],
          (lsev(r), hex(w0)))
    # fix round 1 (review MED 1, LOW 2, LOW 3): the other ways to the list and the other source knobs, all under side A
    r = e.run("srcside-funcyes", 2600, side + [(1200, "press", "FUNC", 500), (1400, "press", "YES", 100)], snap=sn,
              answer=True, sends=[(140, MS_ARM)])
    nl = int.from_bytes(e.peek(r["snap"][0], e.sym("ms") + MS_NOLOCK, 4), "big")
    k = [(x["code"], x["down"]) for x in evs(r, "key")]
    print(f"  FUNC + YES under the side: 4A {lsev(r)}; keys {k}; nolock {nl}; word {smp(e, r['snap'][0]):#06x}")
    check("srcside: FUNC + YES under the side opens no list and no browser (no 4A), YES not sent, NOT LOCKABLE",
          not lsev(r) and (0x44, 1) not in k and nl >= 1 and smp(e, r["snap"][0]) == w0, (lsev(r), k, nl))
    r = e.run("srcside-push", 2600, side + [(1200, "press", "PUSH_A", 100)], snap=sn, answer=True, sends=[(140, MS_ARM)])
    d14 = [x["body"] for x in evs(r, "s2d") if x["kind"] == 0x14]
    print(f"  PUSH_A under the side: 2D 14 {d14}; 4A {lsev(r)}")
    check("srcside: the knob press on SMP under the side: 2D 01 14 0 0 19 (the Pi answers NOT LOCKABLE: core test), no list,"
          " the source unchanged", d14 == [[0, 0, 19]] and not lsev(r) and smp(e, r["snap"][0]) == w0, (d14, lsev(r)))
    up = [(300, "press", "FLTR"), (600, "press", "PAGE", 900), (650, "press", "T15", 850), (900, "press", "UP", 300),
          (1000, "press", "SRC")]
    r = e.run("srcside-upsrc", 2800, up, snap=sn, answer=True, sends=[(140, MS_ARM)])
    print(f"  UP + SRC under the side, the side let go 0.5 s later: 4A {lsev(r)}")
    check("srcside: UP + SRC asked under the side opens no list, also after the side let go (the ask dropped)",
          not lsev(r), lsev(r))
    cases = [("wt", "TBL knob A", [], "0:+8", [], 0), ("ds", "DSP SAMPLE SMP knob A", [], "0:+8", [], P_SMP),
             ("jn", "JUNO preset knob A", [], "0:+8", [(300, sx(0x4A, 0x7F, 1))], 0),
             ("wt", "TBLB knob E (SMPL page)", [(400, "press", "SMPL")], "4:+8", [(350, ANN)], P_TBLB)]
    for key, what, pre, knob, snd, k in cases:
        m = machine(e, key, True)
        wk = e.kword(m[0], 0, k)
        r = e.run(f"srcside-{key}{k}", 2600, pre + side + [(1200, "turn", knob, 3, 100)], snap=m, answer=True,
                  sends=[(140, MS_ARM)] + snd)
        nl = int.from_bytes(e.peek(r["snap"][0], e.sym("ms") + MS_NOLOCK, 4), "big")
        print(f"  {what} under the side: 4A {lsev(r)}; word {wk.hex()} -> {e.kword(r['snap'][0], 0, k).hex()}; nolock {nl}")
        check(f"srcside: {what} under the side: no list, the word unchanged, NOT LOCKABLE",
              not lsev(r) and e.kword(r["snap"][0], 0, k) == wk and nl >= 1, (lsev(r), nl))


TESTS = dict(srcside=t_srcside, wtwarp=t_wtwarp, wtftyp=t_wtftyp, wtbank=t_wtbank, preset=t_preset, knob=t_knob, range=t_range, text=t_text, lock=t_lock, list=t_list, browse=t_browse, browsefunc=t_browsefunc, browseknob=t_browseknob, salist=t_salist, saopen=t_saopen, sa2a=t_sa2a, sabusy=t_sabusy, listlock=t_listlock, upt=t_upt,
             nrpn=t_nrpn, scale=t_scale, popups=t_popups, banka=t_banka, tbldef=t_tbldef,
             dspknob=t_dspknob, dsplist=t_dsplist, dspbrowse=t_dspbrowse, dsptext=t_dsptext, dsplock=t_dsplock,
             dspold=t_dspold, dsplistlock=t_dsplistlock,
             tblblist=t_tblblist, tblbbrowse=t_tblbbrowse, tblblock=t_tblblock, tblbold=t_tblbold, tblbguard=t_tblbguard, tblbcover=t_tblbcover, tblbgate=t_tblbgate, tblbnodraw=t_tblbnodraw,
             dspnrpn=t_dspnrpn, upsrc=t_upsrc, latehost=t_latehost, polymenu=t_polymenu, uplrlist=t_uplrlist)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--host":
        link, log, frame, ans, stop = sys.argv[2:7]
        host(link, log, frame, ans == "1", float(stop) if stop else None, sends=sys.argv[7] if len(sys.argv) > 7 else None)
        return
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    e = Emu(sys.argv[1])
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    for n in names:
        print(f"== {n}", flush=True)
        TESTS[n](e)
    print("ALL PASS" if not S.FAILS else f"FAILED: {S.FAILS}")
    sys.exit(1 if S.FAILS else 0)


if __name__ == "__main__":
    main()
