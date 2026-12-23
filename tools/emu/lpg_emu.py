#!/usr/bin/env python3
"""Emulator tests of 0026's SIDECAR LFO 1 / 2 (lp, 0.6.0): two pages behind the stock LFO key, drawn by the host
(mods/0026-remote-ui/design.md "lp"). A host in this script: it claims the pages after each hello (4A 7E <flags>, bit 1),
answers each 30 that opens or re-aims a page with its mask (the eight encoders and YES; the SEQ page, 0x10 + t: its
catch mask, the trigs and page keys too) and a whole checkerboard frame, and logs the 30s (mode), keys (31) and turns
(32) it gets. With seq it makes BD a seq track (2E) after each hello.

    RYTM_EMU=... RYTM_TEENSY=... .venv/bin/python tools/emu/lpg_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build with its base from tools/emu/us_base.sh TAG. Every run under DTEMU_STRICT=1. Screens and logs:
build/emu/<TAG>/lpg_*. The lp state (rui.c `lp`): open +0, byte +1, jump +2 (unused since UP + LFO's jump went), k +3,
view +4, last +8, idx +12, pid +16, enters +20, aims +24, leaves +28, resets +32, jumps +36 (unused), gone +40, drop +44,
drops +48 (another host page took over; a build before them reads other memory there). The view: its page index +140, its id list +124..+128.
Page bytes: 0x30 + t SIDECAR LFO 1, 0x40 + t SIDECAR LFO 2 (t 0..11 the track, 12 the FX track).
LPG_BASE=<tag>: a build without the pages (its base made too): `stock` also compares the screens with that build's.
"""
import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import sys
import obclient
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import linkreset   # noqa: E402
import sv_emu as SV   # noqa: E402

EMU = SV.EMU
FAILS = SV.FAILS
check = SV.check
K_YES = 0x44
P1, P2 = 15, 16          # the page ids (rui.c LP_PAGE1 / LP_PAGE2)
PL2 = 17                 # LFO 2's page (rui.c LF2P_PAGE): the LFO key's page 2, drawn by stock, before SIDECAR LFO 1 / 2


# ---- the host ------------------------------------------------------------------------------------------------------
# the SEQ page's catch mask (the real host's kCatchKeys + T1..T16, encoders A..H and DATA): the page keys are its own
SEQ_KEYS = [0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x84, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x10] + list(range(16))


def host(link, log, frame, flags, stop_at, secs=900, seq=False, sends=None):
    import protocol as P
    h, p = link.rsplit(":", 1)
    t0 = time.time()
    s = obclient.connect(h, p, timeout=60)
    if s is None:
        sys.exit("no link")
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s.settimeout(0.05)
    s.sendall(bytes([ord("H"), 1, 1 | 2 | 4]))
    lg = open(log, "w")
    seqmode = seq
    frames, seq, last_tx, last_claim = 0, 0, -1.0, -10.0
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

    def claim():
        nonlocal last_claim
        if flags >= 0:
            midi(bytes([0xF0, 0x7D, 0x52, 0x54, 0x4A, 1, 0x7E, flags, 0xF7]))
        last_claim = emu()
    buf, rm = b"", b""
    todo = sorted(json.load(open(sends))) if sends else []   # (s, hex) host messages at emulated times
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
            if c == 0x30 and len(m) >= 10:
                ev(ev="mode", page=m[6], on=m[7], reason=m[8])
                if m[7]:
                    seq = (seq + 1) & 0x7F
                    midi(P.rui_mask(range(9), SEQ_KEYS) if 0x10 <= m[6] < 0x1C else P.rui_mask(range(8), [K_YES]))
                    midi(P.rui_rect(seq, 0, 0, 16, 8, fb) + P.rui_commit(seq))
                    ev(ev="commit", seq=seq)
            elif c == 0x35:
                ev(ev="hello", caps=m[8] if len(m) > 9 else 0, caps2=m[9] if len(m) > 10 else 0)
                claim()
                if seqmode:            # 2E: BD a seq track (seq mode in GRID REC)
                    midi(bytes([0xF0, 0x7D, 0x52, 0x54, 0x2E, 1, 1, 0, 0, 0xF7]))
            elif c == 0x31 and len(m) == 10:
                ev(ev="key", code=m[6] << 7 | m[7], down=m[8])
            elif c == 0x32 and len(m) >= 9:
                ev(ev="enc", enc=m[6], d=m[7] - 64)
            elif c == 0x49 and len(m) >= 9:
                ev(ev="disp", body=list(m[6:-1]))
            elif c == 0x2d and len(m) >= 8:
                ev(ev="rep", op=m[6], body=list(m[7:-1]))
        if frames and emu() - last_claim >= 2.0:
            claim()                    # (as the real host: the claim again every 2 s)
        if frames and emu() - last_tx >= 0.25:
            midi(P.rui_keepalive())
    open(frame, "wb").write(bytes(fb))
    s.close()


# ---- the runs ------------------------------------------------------------------------------------------------------
class Emu(SV.Emu):
    def run(self, name, ms, events=(), flags=3, stop_at=None, snap=None, host=True, seq=False, sends=(), extra=()):
        """events as sv_emu's; flags: the host's 4A 7E byte (3: UP + LEFT / RIGHT and the LFO pages; 1: no LFO pages;
        -1: no claim at all); host False: no host on the link; seq: the host makes BD a seq track (2E) after each hello;
        sends: (ms, bytes) host messages at those times of the run; extra: more dtboot arguments (--poke ...)."""
        snap = snap or self.base
        wait = SV.restart_ms(snap, host)
        ms += wait
        at = lambda t: f"{snap[1] + (t + wait) / 5:g}M"   # noqa: E731
        save = os.path.join(self.out, f"lpg_{name}.snap")
        cmd = [os.path.join(EMU, "target/release/dtboot"), self.fw, "--load", snap[0], "--card", self.card,
               "--instr", f"{ms // 5}M", "--every", "100M", "--usb-host", "--usb-midi-real",
               "--ob-link", "127.0.0.1:0", "--save", save] + list(extra)
        for e in events:
            if e[1] == "press":
                cmd += ["--press", f"{e[2]}@{at(e[0])}" + (f":{e[3] // 5}M" if len(e) > 3 else "")]
            else:
                cmd += ["--turn", f"{e[2]}@{at(e[0])}x{e[3]}/{e[4] // 5}M"]
        cmd += linkreset.count_args()
        log = os.path.join(self.out, f"lpg_{name}.jsonl")
        frame = os.path.join(self.out, f"lpg_{name}.frame")
        png = os.path.join(self.out, f"lpg_{name}.png")
        usb = os.path.join(self.out, f"lpg_{name}.usb")
        sf = os.path.join(self.out, f"lpg_{name}.sends.json")
        json.dump([((t + wait) / 1000.0, m.hex()) for t, m in sends], open(sf, "w"))
        rc = [0]
        seen = {}   # a run's output -> (the Rytm's MIDI its host missed, whether its host ended by itself): of the run that stands

        def go(c):
            """one run of c with its own host on a fresh link (the guard's probes and reruns too): its output and the
            Rytm's USB MIDI bytes"""
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
            s.close()
            c = list(c)
            c[c.index("--ob-link") + 1] = f"127.0.0.1:{port}"
            for f in (log, frame, usb):
                if os.path.exists(f):
                    os.remove(f)
            env = linkreset.run_env(c, dict(os.environ, DTEMU_STRICT="1", DTBOOT_OLED="1", DTBOOT_END_PNG=png,
                                            DTBOOT_USB_OUT=usb), save)

            def launch(attempt):
                return subprocess.Popen([sys.executable, os.path.abspath(__file__), "--host", f"127.0.0.1:{port}", log, frame,
                                         str(flags), "" if stop_at is None else str(stop_at + wait / 1000.0), "1" if seq else "0", sf],
                                        env=dict(os.environ, OBLINK_ATTEMPT=str(attempt)), stdout=subprocess.DEVNULL,
                                        stderr=open(log + ".err", "w"))

            ended = []

            def finish(hp):
                ended.append(obclient.wait_host(hp))
            # the link drops the Rytm's MIDI until the host has said hello: a run whose host was late goes again (obclient.py)
            r, _, _, miss = obclient.run(name, c, EMU, env, launch, finish, stays=stop_at is None) if host else \
                (subprocess.run(c, cwd=EMU, env=env, capture_output=True, text=True), None, 1, 0)
            rc[0] = r.returncode
            seen[r.stdout + r.stderr] = (miss, ended)
            return r.stdout + r.stderr, open(usb, "rb").read() if os.path.exists(usb) else b""
        # a link reset at the restore: rerun from a cut later (linkreset.py)
        out, moved = linkreset.guard(name, cmd, go, EMU, self.syms.get("rytm-0026-remote-ui:st"), check, clock=snap[1])
        open(os.path.join(self.out, f"lpg_{name}.dt.txt"), "w").write(out)
        bad = rc[0] != 0 or "FAULT" in out or "strict:" in out
        check(f"{name}: dtboot ran clean (strict, no fault)", not bad,
              "" if not bad else str(re.findall(r".*(?:FAULT|strict:).*", out)[:3] or f"rc {rc[0]}"))
        lost, ended = seen[out]   # (the run that stands, whichever run the guard made last)
        what, ok, why = obclient.host_check(stop_at, lost, ended)
        check(f"{name}: {what}", ok, why)
        from rui_emu import oled
        res = dict(snap=(save, snap[1] + ms // 5 + moved), oled=oled(out), events=[], name=name)
        if os.path.exists(log):
            res["events"] = obclient.read_events(log)
        SV.restart_split(name, res, wait)
        SV.HOSTED.add(save) if host else SV.HOSTED.discard(save)
        res["frame"] = open(frame, "rb").read() if os.path.exists(frame) else None
        return res

    def has_lp(self):
        return "rytm-0026-remote-ui:lp" in self.syms

    def lp(self, snap):
        """rui.c's lp, the view's index and page id read from the view itself too; {} on a build without the pages"""
        if not self.has_lp():
            return {}
        b = self.peek(snap[0], self.sym("lp"), 52)
        w = lambda o: int.from_bytes(b[o:o + 4], "big")   # noqa: E731
        d = dict(open=b[0], byte=b[1], jump=b[2], k=b[3], view=w(4), last=w(8), idx=w(12), pid=w(16), enters=w(20),
                 aims=w(24), leaves=w(28), resets=w(32), jumps=w(36), gone=w(40), drop=b[44], drops=w(48))
        d["active"] = int.from_bytes(self.peek(snap[0], self.sym("st") + 4, 4), "big")
        if d["view"]:
            v = self.peek(snap[0], d["view"], 144)
            lst, end = int.from_bytes(v[124:128], "big"), int.from_bytes(v[128:132], "big")
            d["ids"] = [int.from_bytes(self.peek(snap[0], lst + 4 * i, 4), "big") for i in range((end - lst) // 4)]
            d["vidx"] = int.from_bytes(v[140:144], "big")
        return d


def modes(r):
    return [(x["page"], x["on"]) for x in SV.evs(r, "mode")]


def md5(e, name):
    return hashlib.md5(open(os.path.join(e.out, f"lpg_{name}.png"), "rb").read()).hexdigest()


def sel(e, snap):
    return e.peek(snap[0], 0x41318982, 1)[0]


C = {}   # snapshots shared by the tests: "p1" (BD, SIDECAR LFO 1 open), made by t_cycle


def page1(e):
    """BD's LFO page, then the LFO key twice: LFO 2 (stock's drawing), then SIDECAR LFO 1, the host's frame on the glass"""
    if "p1" not in C:
        C["r0"] = e.run("lfo", 1500, [(400, "press", "LFO")])
        C["rl"] = e.run("l2", 1500, [(300, "press", "LFO")], snap=C["r0"]["snap"])
        C["r1"] = e.run("p1", 1500, [(300, "press", "LFO")], snap=C["rl"]["snap"])
        C["p1"] = C["r1"]["snap"]
    return C["p1"]


# ---- the tests -----------------------------------------------------------------------------------------------------
def t_cycle(e):
    """the host has claimed the pages: LFO x5 = the Rytm's LFO page, LFO 2 (stock's drawing, no host page), SIDECAR LFO 1,
    SIDECAR LFO 2, the Rytm's"""
    page1(e)
    r0, rl, r1 = C["r0"], C["rl"], C["r1"]
    s0, sl, s1 = e.lp(r0["snap"]), e.lp(rl["snap"]), e.lp(r1["snap"])
    print(f"  LFO: {s0}\n  LFO again: {sl}; 30s {modes(rl)}\n  LFO again: {s1}; 30s {modes(r1)}")
    check("cycle: the LFO key's first press shows the Rytm's own LFO page (index 0, page 3), no 30", s0.get("vidx") == 0 and
          s0.get("pid") == 3 and not modes(r0) and not s0.get("active"), (s0, modes(r0)))
    check("cycle: the LFO view lists four pages: 3, LFO 2 (17), SIDECAR LFO 1 (15), SIDECAR LFO 2 (16)",
          s0.get("ids") == [3, PL2, P1, P2], s0.get("ids"))
    check("cycle: the second press: index 1, LFO 2; no 30, no host page (stock draws it), the glass not the host's frame",
          sl.get("vidx") == 1 and sl.get("pid") == PL2 and not modes(rl) and not sl.get("active") and sl.get("open") == 0 and
          rl["oled"] != rl["frame"], (sl, modes(rl)))
    check("cycle: the third press: index 2, SIDECAR LFO 1; one 30 opens the host's page with byte 0x30 (track 1)",
          s1.get("vidx") == 2 and s1.get("pid") == P1 and modes(r1) == [(0x30, 1)] and s1.get("open") == 1 and s1.get("byte") == 0x30 and
          s1.get("active") == 1, (s1, modes(r1)))
    check("cycle: the host's frame is on the glass, byte for byte", r1["oled"] == r1["frame"], SV.diff(r1["oled"], r1["frame"]))
    r2 = e.run("p2", 1500, [(300, "press", "LFO")], snap=r1["snap"])
    s2 = e.lp(r2["snap"])
    print(f"  fourth press: {s2}; 30s {modes(r2)}")
    check("cycle: the fourth press: index 3, SIDECAR LFO 2; the page re-aimed by one 30 with byte 0x40, never closed",
          s2.get("vidx") == 3 and s2.get("pid") == P2 and modes(r2) == [(0x40, 1)] and s2.get("open") == 1 and s2.get("active") == 1,
          (s2, modes(r2)))
    check("cycle: the LFO key reached stock, not the host (no 31 for it)", not [x for x in SV.evs(r1, "key") + SV.evs(r2, "key") if x["code"] == 0x35],
          SV.evs(r1, "key") + SV.evs(r2, "key"))
    check("cycle: the host's frame again", r2["oled"] == r2["frame"], SV.diff(r2["oled"], r2["frame"]))
    r3 = e.run("p3", 1500, [(300, "press", "LFO")], snap=r2["snap"])
    s3 = e.lp(r3["snap"])
    print(f"  fifth press: {s3}; 30s {modes(r3)}")
    check("cycle: the fifth press: the Rytm's own LFO page again (index 0), the host's page closed by one 30",
          s3.get("vidx") == 0 and s3.get("pid") == 3 and [m[1] for m in modes(r3)] == [0] and s3.get("open") == 0 and not s3.get("active"),
          (s3, modes(r3)))
    check("cycle: the glass is the Rytm's LFO page as after the first press", md5(e, "p3") == md5(e, "lfo"), (md5(e, "p3")[:8], md5(e, "lfo")[:8]))


def t_stock(e):
    """no claim of the LFO pages (an older host: 4A 7E 1; and no host at all): the LFO key steps stock's page and LFO 2
    only (LFO 2 needs no host) - indexes 0, 1, 0, no 30, the glass after the third press the one after the first - and
    no flash in between: after a further press the glass is one of the two pages (and, with LPG_BASE, the first press's
    screen that of a build without the pages)"""
    base = os.environ.get("LPG_BASE")
    for label, kw in (("old host", dict(flags=1)), ("no host", dict(host=False))):
        tagn = label.replace(" ", "")
        # (1500 ms is a point where every restore of this snapshot resets the link, four runs from it: the link guard's
        # relabels for the whole suite used up; 1510..1600 ms restore clean)
        r0 = e.run(f"st_{tagn}0", 1540, [(400, "press", "LFO")], **kw)
        ref = md5(e, f"st_{tagn}0")
        r1 = e.run(f"st_{tagn}1", 1200, [(300, "press", "LFO")], snap=r0["snap"], **kw)
        s1 = e.lp(r1["snap"])
        r2 = e.run(f"st_{tagn}2", 1200, [(300, "press", "LFO")], snap=r1["snap"], **kw)
        s = e.lp(r2["snap"])
        print(f"  {label}: LFO twice {s1}; three times {s}")
        check(f"stock ({label}): LFO twice: the view's index 1, LFO 2 (17)", s1.get("vidx") == 1 and s1.get("pid") == PL2, s1)
        check(f"stock ({label}): LFO three times: the view's index 0, page 3", s.get("vidx") == 0 and s.get("pid") == 3, s)
        check(f"stock ({label}): no 30 at all", not modes(r0) + modes(r1) + modes(r2), modes(r0) + modes(r1) + modes(r2))
        l2 = md5(e, f"st_{tagn}1")
        check(f"stock ({label}): the glass after the third press is the one after the first, after the second another (LFO 2)",
              md5(e, f"st_{tagn}2") == ref and l2 != ref, (ref[:8], l2[:8], md5(e, f"st_{tagn}2")[:8]))
        for d in (165, 210, 260):      # no flash in between: the cycle's redraw and title push show one of the two pages
            e.run(f"st_{tagn}f{d}", d, [(5, "press", "LFO")], snap=r1["snap"], **kw)
            check(f"stock ({label}): {d} ms after a press on LFO 2 the glass is LFO 2's or the Rytm's LFO page",
                  md5(e, f"st_{tagn}f{d}") in (ref, l2), (ref[:8], l2[:8], md5(e, f"st_{tagn}f{d}")[:8]))
        if base:
            b = Emu(base)
            b.run(f"st_{tagn}0", 1540, [(400, "press", "LFO")], **kw)   # (as ref's run: 1500 is a point where every restore resets)
            check(f"stock ({label}): the first press's screen is that of {base} (a build without the pages)",
                  md5(b, f"st_{tagn}0") == ref, (md5(b, f"st_{tagn}0")[:8], ref[:8]))


def t_fx(e):
    """the FX track: its LFO view has the pages too (LFO 2 first); the bytes are 0x3C and 0x4C"""
    r0 = e.run("fx0", 2200, [(400, "press", "FX"), (1000, "press", "LFO")])
    s0 = e.lp(r0["snap"])
    rl = e.run("fxl", 1500, [(300, "press", "LFO")], snap=r0["snap"])
    sl = e.lp(rl["snap"])
    r1 = e.run("fx1", 1500, [(300, "press", "LFO")], snap=rl["snap"])
    s1 = e.lp(r1["snap"])
    r2 = e.run("fx2", 1500, [(300, "press", "LFO")], snap=r1["snap"])
    s2 = e.lp(r2["snap"])
    print(f"  FX, LFO: track {sel(e, r0['snap'])} {s0}\n  LFO: {sl} {modes(rl)}\n  LFO: {s1} {modes(r1)}\n  LFO: {s2} {modes(r2)}")
    check("fx: the FX track's LFO view: the Rytm's page first, the list 3, 17, 15, 16", sel(e, r0["snap"]) == 12 and
          s0.get("ids") == [3, PL2, P1, P2] and s0.get("vidx") == 0 and not modes(r0), (s0, modes(r0)))
    check("fx: LFO again: LFO 2 (17), no 30", sl.get("pid") == PL2 and sl.get("vidx") == 1 and not modes(rl), (sl, modes(rl)))
    check("fx: LFO again: SIDECAR LFO 1 with byte 0x3C", s1.get("pid") == P1 and modes(r1) == [(0x3C, 1)], (s1, modes(r1)))
    check("fx: LFO again: SIDECAR LFO 2 with byte 0x4C", s2.get("pid") == P2 and modes(r2) == [(0x4C, 1)], (s2, modes(r2)))
    r3 = e.run("fx3", 2200, [(300, "press", "FX"), (1100, "press", "LFO")], snap=r2["snap"])
    s3 = e.lp(r3["snap"])
    print(f"  FX (back to the voice track), LFO: track {sel(e, r3['snap'])} {s3} {modes(r3)}")
    check("fx: leaving the FX track closes the page; the voice track's LFO key starts on the Rytm's own page",
          sel(e, r3["snap"]) != 12 and s3.get("vidx") == 0 and s3.get("pid") == 3 and modes(r3)[-1:] == [(0, 0)] and not s3.get("active"),
          (s3, modes(r3)))
    r4 = e.run("fx4", 3600, [(1500, "press", "FX"), (2100, "press", "UP", 400), (2250, "press", "LFO")])
    s4 = e.lp(r4["snap"])
    print(f"  FX, UP + LFO: track {sel(e, r4['snap'])} {s4} {modes(r4)}")
    check("fx: UP + LFO on the FX track is the LFO key: its LFO view on the Rytm's own page (index 0), no 30, no jump",
          sel(e, r4["snap"]) == 12 and s4.get("pid") == 3 and s4.get("vidx") == 0 and s4.get("jumps") == 0 and not modes(r4) and
          not s4.get("active"), (s4, modes(r4)))


def t_track(e):
    """another track selected while SIDECAR LFO 2 shows: the page is re-aimed at it (the 30 again, the new byte)"""
    p1 = page1(e)
    r2 = e.run("tr2", 1500, [(300, "press", "LFO")], snap=p1)
    r = e.run("tr3", 2000, [(300, "press", "TRK", 500), (500, "press", "SD")], snap=r2["snap"])
    s = e.lp(r["snap"])
    print(f"  TRK + SD: track {sel(e, r['snap'])} {s} {modes(r)}")
    check("track: TRK + SD selected SD", sel(e, r["snap"]) == 1, sel(e, r["snap"]))
    check("track: the page stays SIDECAR LFO 2, re-aimed with byte 0x41 (never closed)", s.get("pid") == P2 and s.get("open") == 1 and
          modes(r)[-1:] == [(0x41, 1)] and all(m[1] for m in modes(r)), (s, modes(r)))


def t_keys(e):
    """under SIDECAR LFO 1: an encoder turn is the host's (32), PLAY is stock's, FLTR leaves to stock's FILTER page"""
    p1 = page1(e)
    r = e.run("k1", 1500, [(300, "turn", "3:+1", 3, 40), (700, "press", "PLAY"), (1100, "press", "STOP")], snap=p1)
    s = e.lp(r["snap"])
    encs = SV.evs(r, "enc")
    print(f"  turn, PLAY, STOP: {s}; 32s {encs[:4]}; keys {SV.evs(r, 'key')[:4]}")
    check("keys: the encoder's turns reach the host (32 for encoder 3)", len(encs) >= 1 and all(x["enc"] == 3 for x in encs), encs[:4])
    check("keys: PLAY and STOP are not the host's (no 31), the page stays", not SV.evs(r, "key") and s.get("open") == 1 and s.get("pid") == P1,
          (SV.evs(r, "key"), s))
    r2 = e.run("k2", 1500, [(300, "press", "FLTR")], snap=r["snap"])
    s2 = e.lp(r2["snap"])
    ref = e.run("k2ref", 3000, [(400, "press", "LFO"), (1800, "press", "FLTR")], flags=1)
    print(f"  FLTR: {s2}; 30s {modes(r2)}")
    check("keys: FLTR closes the host's page (one 30 off) and the LFO view, left on our page, is back on index 0",
          [m[1] for m in modes(r2)] == [0] and not s2.get("active") and s2.get("view") == 0 and s2.get("resets", 0) >= 1, (s2, modes(r2)))
    check("keys: the glass is stock's FILTER page (as with a host that claims nothing)", md5(e, "k2") == md5(e, "k2ref"),
          (md5(e, "k2")[:8], md5(e, "k2ref")[:8]))
    r3 = e.run("k3", 1500, [(300, "press", "LFO")], snap=r2["snap"])
    s3 = e.lp(r3["snap"])
    print(f"  LFO: {s3}; 30s {modes(r3)}")
    check("reset: back on the LFO key: the Rytm's own LFO page first (index 0, no 30)", s3.get("vidx") == 0 and s3.get("pid") == 3 and
          not modes(r3) and not s3.get("active"), (s3, modes(r3)))


def t_cover(e):
    """a pop-up (TEMPO) over SIDECAR LFO 1: stock draws it (the page aside); gone, the page is back, never closed"""
    p1 = page1(e)
    r = e.run("cv1", 1500, [(300, "press", "TEMPO")], snap=p1)
    s = e.lp(r["snap"])
    aside = int.from_bytes(e.peek(r["snap"][0], e.sym("st") + SV_ASIDE, 1), "big") if SV_ASIDE else None
    print(f"  TEMPO: {s}; 30s {modes(r)}; glass is the host's frame: {r['oled'] == r['frame']}")
    check("cover: TEMPO's menu is on the glass (not the host's frame), no 30, the view still on SIDECAR LFO 1",
          r["oled"] != r["frame"] and not modes(r) and s.get("pid") == P1 and s.get("open") == 1, (s, modes(r), aside))
    r2 = e.run("cv2", 1800, [(300, "press", "NO")], snap=r["snap"])
    s2 = e.lp(r2["snap"])
    print(f"  NO: {s2}; 30s {modes(r2)}")
    check("cover: the menu closed: the host's frame is back, still no 30", r2["oled"] == r2["frame"] and not modes(r2) and s2.get("pid") == P1,
          (s2, modes(r2), SV.diff(r2["oled"], r2["frame"])))


SV_ASIDE = None


def t_gone(e):
    """the host stops answering under SIDECAR LFO 1: within the page's timeout the Rytm's own LFO page (index 0); and
    once its claim has lapsed (6 s without the host's 4A 7E) the LFO key is stock's one page again"""
    r0 = e.run("g0", 2200, [(400, "press", "LFO"), (1200, "press", "LFO")])   # (the Rytm's LFO page, then LFO 2)
    r = e.run("g1", 3500, [(300, "press", "LFO")], snap=r0["snap"], stop_at=1.2)
    s = e.lp(r["snap"])
    print(f"  host stopped at 1.2 s: {s}; 30s {modes(r)}")
    check("gone: the page opened first", modes(r)[:1] == [(0x30, 1)], modes(r))
    check("gone: the view is back on the Rytm's own LFO page (index 0), the page mode closed, counted once",
          s.get("vidx") == 0 and s.get("pid") == 3 and not s.get("active") and s.get("gone") == 1 and s.get("open") == 0, s)
    e.run("gref", 5000, [(400, "press", "LFO")], flags=1)   # (the same 4.6 s after the LFO press: the header's title has timed out in both)
    check("gone: the glass is the Rytm's LFO page", md5(e, "g1") == md5(e, "gref"), (md5(e, "g1")[:8], md5(e, "gref")[:8]))
    r2 = e.run("g2", 8500, [(7500, "press", "LFO")], snap=r["snap"], stop_at=0.0)
    s2 = e.lp(r2["snap"])
    r3 = e.run("g3", 1500, [(300, "press", "LFO")], snap=r2["snap"], host=False)   # (no host: a restarted one would claim)
    s3 = e.lp(r3["snap"])
    print(f"  LFO 7.5 s after the host stopped (the port still up): {s2}; 30s {modes(r2)}; LFO again: {s3}")
    check("gone: the claim lapsed: the LFO key steps to LFO 2 (index 1) and back to the Rytm's (index 0) only, no 30, "
          "the page mode never opened", s2.get("vidx") == 1 and s2.get("pid") == PL2 and s3.get("vidx") == 0 and
          not s3.get("active") and not modes(r2) + modes(r3) and s3.get("enters") == s.get("enters"), (s2, s3, modes(r2)))


def t_upcombo(e):
    """UP + LFO with the host's claim of the pages: no shortcut any more (the LFO key is the only way in): UP held + LFO
    is the LFO key - from the main screen the Rytm's own LFO page, on SIDECAR LFO 1 the step to SIDECAR LFO 2 - and no
    UP map comes up while UP stays held. Without the claim (an older host), as before: the 30 with page 1"""
    # (pressed 1.5 s in: a run from the base starts with the port's hello half a second in, and the host's claim after it)
    r = e.run("up1", 3200, [(1500, "press", "UP", 700), (1650, "press", "LFO")])
    s = e.lp(r["snap"])
    maps = [x["body"] for x in SV.evs(r, "disp") if x["body"][:1] in ([4], [5])]
    print(f"  claim, UP + LFO from the main screen: {s}; 30s {modes(r)}; 49 1 4/5 {maps}")
    check("upcombo: with the claim: UP + LFO shows the Rytm's own LFO page (index 0, page 3), no 30, no jump",
          s.get("pid") == 3 and s.get("vidx") == 0 and not modes(r) and s.get("jumps") == 0 and not s.get("active"), (s, modes(r)))
    check("upcombo: with the claim: no UP map while UP stays held after UP + LFO (no 49 1 4)", not maps, maps)
    r2 = e.run("up3", 1500, [(300, "press", "UP", 400), (450, "press", "LFO")], snap=page1(e))
    s2 = e.lp(r2["snap"])
    print(f"  claim, UP + LFO on SIDECAR LFO 1: {s2}; 30s {modes(r2)}")
    check("upcombo: with the claim: UP + LFO on SIDECAR LFO 1 steps to SIDECAR LFO 2 as the LFO key (one 30 with 0x40)",
          s2.get("pid") == P2 and modes(r2) == [(0x40, 1)] and s2.get("open") == 1, (s2, modes(r2)))
    r1 = e.run("up2", 3200, [(1500, "press", "UP", 400), (1650, "press", "LFO")], flags=1)
    s1 = e.lp(r1["snap"])
    print(f"  no claim of the pages, UP + LFO: {s1}; 30s {modes(r1)}")
    check("upcombo: without the claim: the 30 with page 1, on (as before), the LFO view untouched", modes(r1) == [(1, 1)] and
          (not s1 or (s1.get("view") == 0 and s1.get("jumps") == 0)), (s1, modes(r1)))


def t_upyes(e):
    """with the host's claim, UP + LFO on SIDECAR LFO 1 (the step to SIDECAR LFO 2) and then YES with UP still held: UP
    was used by that combo, so YES is the page's (a 31 YES to the host), not UP + YES (which would leave the page)"""
    p1 = page1(e)
    s0 = e.lp(p1)
    r = e.run("upyes", 1800, [(300, "press", "UP", 1000), (450, "press", "LFO"), (900, "press", "YES")], snap=p1)
    s = e.lp(r["snap"])
    k = [(x["code"], x["down"]) for x in SV.evs(r, "key")]
    print(f"  UP held, LFO, YES (UP still down): {s}; 30s {modes(r)}; keys {k}")
    check("upyes: UP + LFO stepped to SIDECAR LFO 2 (one 30 with 0x40) and nothing closed it (no 30 off)",
          modes(r) == [(0x40, 1)] and s.get("pid") == P2 and s.get("open") == 1 and s.get("active") == 1 and
          s.get("leaves") == s0.get("leaves"), (s, modes(r)))
    check("upyes: YES with UP still held reaches the host's page (31 YES down)", (K_YES, 1) in k, k)


def t_otherback(e):
    """another host page over SIDECAR LFO 1 and back, seen from the Rytm (the host's test of the same sequence feeds
    these 30s by hand): UP + FX takes over (ours dropped); the LFO key twice under it = SIDECAR LFO 1, then SIDECAR LFO 2,
    ours again; TRK + LFO = the host's own LFO page (30 page 1), ours dropped again; TRK + LFO again asks that page
    again (the host closes it) and lp closes nothing itself"""
    p1 = page1(e)
    s0 = e.lp(p1)
    r1 = e.run("ob_upfx", 1500, [(300, "press", "UP", 500), (450, "press", "FX")], snap=p1)
    s1 = e.lp(r1["snap"])
    print(f"  UP + FX: {s1}; 30s {modes(r1)}")
    check("otherback: UP + FX over SIDECAR LFO 1: 30 page 2, ours dropped (open 0, the LFO view on index 0)",
          modes(r1) == [(2, 1)] and s1.get("open") == 0 and s1.get("vidx") == 0 and s1.get("active") == 1, (s1, modes(r1)))
    r2 = e.run("ob_lfo2", 2400, [(300, "press", "LFO"), (900, "press", "LFO"), (1500, "press", "LFO")], snap=r1["snap"])
    s2 = e.lp(r2["snap"])
    print(f"  LFO x3: {s2}; 30s {modes(r2)}")
    check("otherback: the LFO key three times under the INSERT page: LFO 2 (nothing sent), SIDECAR LFO 1 then SIDECAR LFO 2 "
          "(30s 0x30, 0x40), ours again",
          modes(r2) == [(0x30, 1), (0x40, 1)] and s2.get("pid") == P2 and s2.get("vidx") == 3 and s2.get("open") == 1 and
          s2.get("byte") == 0x40 and s2.get("active") == 1, (s2, modes(r2)))
    r3 = e.run("ob_trklfo", 1500, [(300, "press", "TRK", 500), (450, "press", "LFO")], snap=r2["snap"])
    s3 = e.lp(r3["snap"])
    print(f"  TRK + LFO: {s3}; 30s {modes(r3)}")
    check("otherback: TRK + LFO from SIDECAR LFO 2: 30 page 1, ours dropped (open 0, index 0), the host's frame the glass",
          modes(r3) == [(1, 1)] and s3.get("open") == 0 and s3.get("vidx") == 0 and s3.get("active") == 1 and
          r3["oled"] == r3["frame"], (s3, modes(r3)))
    r4 = e.run("ob_trklfo2", 1500, [(300, "press", "TRK", 500), (450, "press", "LFO")], snap=r3["snap"])
    s4 = e.lp(r4["snap"])
    print(f"  TRK + LFO again: {s4}; 30s {modes(r4)}")
    check("otherback: TRK + LFO again: the same page asked again (30 page 1), lp left nothing (no lp leave, open 0)",
          modes(r4) == [(1, 1)] and s4.get("open") == 0 and s4.get("leaves") == s0.get("leaves"), (s4, modes(r4)))


def t_other(e):
    """another host page taking over from SIDECAR LFO 1 (TRK + TRIG: the SEQ page; UP + FX: INSERT; TRK + LFO: the
    host's own LFO page, 30 page 1; UP + T3: the host's page 3, 49 1 1 3): ours is dropped - the LFO view back on the
    Rytm's own LFO page (index 0) under the new page, `open` 0, the new page still the screen - and a page key then
    (FLTR) does not close the new page (no 30 off: the SEQ page's mask takes FLTR as a 31, the others leave it to stock)"""
    p1 = page1(e)
    cases = (("trktrig", [(300, "press", "TRK", 500), (450, "press", "TRIG")], [(0x10, 1)]),
             ("upfx", [(300, "press", "UP", 500), (450, "press", "FX")], [(2, 1)]),
             ("trklfo", [(300, "press", "TRK", 500), (450, "press", "LFO")], [(1, 1)]),
             ("upt3", [(300, "press", "UP", 500), (450, "press", "T3")], []))
    for name, ev, want in cases:
        r = e.run(f"ot_{name}", 1500, ev, snap=p1)
        s = e.lp(r["snap"])
        d = [x["body"] for x in SV.evs(r, "disp") if x["body"][:1] == [1]]
        print(f"  {name}: {s}; 30s {modes(r)}; 49 1 1 {d}")
        check(f"other ({name}): the new page asked: 30s {want}" + (" and 49 1 1 3" if name == "upt3" else ""),
              modes(r) == want and (name != "upt3" or [1, 3] in d), (modes(r), d))
        check(f"other ({name}): ours dropped: open 0, the LFO view on the Rytm's own LFO page (index 0), the page mode on",
              s.get("open") == 0 and s.get("vidx") == 0 and s.get("pid") == 3 and s.get("active") == 1, s)
        check(f"other ({name}): the host's frame is still the glass", r["oled"] == r["frame"], SV.diff(r["oled"], r["frame"]))
        r2 = e.run(f"ot_{name}_f", 1500, [(300, "press", "FLTR")], snap=r["snap"])
        s2 = e.lp(r2["snap"])
        k = [(x["code"], x["down"]) for x in SV.evs(r2, "key")]
        print(f"  {name}, FLTR: {s2}; 30s {modes(r2)}; keys {k}")
        check(f"other ({name}): FLTR then: no 30 off, the page mode still on, nothing closed by lp",
              not modes(r2) and s2.get("active") == 1 and s2.get("leaves") == s.get("leaves") and s2.get("open") == 0, (s2, modes(r2)))
        if name == "trktrig":
            check("other (trktrig): FLTR on the SEQ page is the page's (its mask): a 31 FLTR down", (0x33, 1) in k, k)


def t_seqlock(e):
    """seq mode (the host's 2E makes BD a seq track; GRID REC): SIDECAR LFO 2, then TRK + TRIG opens the host's SEQ page
    (its catch mask: the trigs and the page keys). A held trig + SRC there - a lock page - reaches the host as 31s, and
    the SEQ page stays open (no 30 off)"""
    r0 = e.run("sl0", 4800, [(1500, "press", "RECORD"), (2200, "press", "LFO"), (2900, "press", "LFO"), (3500, "press", "LFO"),
                             (4100, "press", "LFO")], seq=True)
    s0 = e.lp(r0["snap"])
    print(f"  GRID REC, LFO x4: {s0}; 30s {modes(r0)}")
    check("seqlock: seq mode, LFO four times: SIDECAR LFO 2 (0x30 then 0x40)", s0.get("pid") == P2 and
          modes(r0) == [(0x30, 1), (0x40, 1)] and s0.get("open") == 1, (s0, modes(r0)))
    r1 = e.run("sl1", 2200, [(300, "press", "TRK", 400), (450, "press", "TRIG"), (1000, "press", "T1", 700), (1250, "press", "SRC")],
               snap=r0["snap"], seq=True)
    s1 = e.lp(r1["snap"])
    k = [(x["code"], x["down"]) for x in SV.evs(r1, "key")]
    print(f"  TRK + TRIG, T1 held + SRC: {s1}; 30s {modes(r1)}; keys {k}")
    check("seqlock: TRK + TRIG: the SEQ page (one 30 with 0x10), ours dropped", modes(r1)[:1] == [(0x10, 1)] and s1.get("open") == 0,
          (s1, modes(r1)))
    check("seqlock: the held trig and SRC reach the host (31 T1 down, 31 SRC down)", (0, 1) in k and (0x31, 1) in k, k)
    check("seqlock: the SEQ page stays open (no 30 off, the page mode on)", all(m[1] for m in modes(r1)) and s1.get("active") == 1,
          (s1, modes(r1)))


def t_lat(e):
    """from the press to the host's frame on the glass (reported; a loose bar: under 400 ms in the emulator)"""
    r0 = e.run("lat0", 2200, [(400, "press", "LFO"), (1200, "press", "LFO")])   # (on LFO 2: the next press SIDECAR LFO 1)
    got = None
    for d in (150, 200, 250, 300, 400):
        r = e.run(f"lat{d}", d, [(5, "press", "LFO")], snap=r0["snap"])
        m, c = SV.evs(r, "mode"), SV.evs(r, "commit")
        print(f"  +{d} ms: 30s {[(x['page'], x['on'], x['t']) for x in m]}, commits {[x['t'] for x in c]}, frame on the glass: {r['oled'] == r['frame'] if r['frame'] else None}")
        if got is None and r["frame"] and r["oled"] == r["frame"]:
            got = d
    check("lat: the host's frame is on the glass within 400 ms of the press", got is not None, got)
    print(f"  first sample with the host's frame: +{got} ms")


def t_oldmod(e):
    """a build WITHOUT the pages (the base tag) under a host that claims them (4A 7E 3): the bit is not read - the LFO
    key is stock's one page, UP + LFO opens the host's page as before (30 page 1), and bit 0 still works (UP + RIGHT is
    the host's page request 49 1 1 16). Named only: on a build with the pages it says so and checks nothing."""
    if e.has_lp():
        print("  (this build has the pages: run it on the base tag)")
        return
    r0 = e.run("om0", 3000, [(1500, "press", "LFO"), (2200, "press", "LFO")])
    check("oldmod: LFO twice under a claiming host: no 30, nothing opened", not modes(r0), modes(r0))
    r1 = e.run("om1", 3200, [(1500, "press", "UP", 400), (1650, "press", "LFO")])
    check("oldmod: UP + LFO: the 30 with page 1, as before", modes(r1) == [(1, 1)], modes(r1))
    r2 = e.run("om2", 3200, [(1500, "press", "UP", 400), (1650, "press", "RIGHT")])
    d = [x["body"] for x in SV.evs(r2, "disp") if x["body"][:1] == [1]]   # (the bodies after the version byte: 1 <page>)
    check("oldmod: UP + RIGHT is still the host's (49 1 1 16): the claim's bit 0 is read as before", [1, 16] in d, d)


# ---- LFO 2's page (rui.c lf2p: the LFO key's page 2, drawn by stock in the stock LFO page's look, editing LFO 2's table)
LF2_GEN, LF2_MASK, LF2_TAB = 4, 160, 416   # rui.c lf2's offsets (lfo2_emu.py LF2)
LF2P = dict(edits=0, deferred=4, reports=8, dropped=12, held=308, busy=312)   # rui.c lf2p's counters (held, busy: a build
                          # before them reads other memory there)
LF2P_PEND, LF2P_TEST, LF2P_OWED = 32, 35, 52   # lf2p.pend (pkit +33, pt +34), test, owed[128]
SND = 0x8000e5b0          # the unmodulated live sounds a trig plays, 84 B a track (words 0..41): LFO 1's words 1..8
KIT_SND = 0x4125590d      # kit k's sound of track t at + 2531 k + 152 t (the Sound layout: words at +0x14, the machine +0x68)
REC = 0x401bf918          # the ROM parameter records, 52 B an id (+4 container index, +8 min, +0xc max, +0x10 default,
                          # +0x24 flags)
SND_IDS, FX_IDS, MACH_IDS = 0x413db554, 0x413db4ac, 0x413db5fc   # index -> id: the sound's 42, the FX track's 42, and
                          # words 9..16 per machine (m * 8 + w - 9): the tables stock's destination list reads
KW = [4, 0, 5, 3, 1, 6, 2, 7]   # knob j (A..H: SPD MUL FAD DST WAV SPH MOD DEP, stock ids 64 + j): its word in LFO 2's table
REP_L2 = 0x17             # 2D 01 17 <kit> <t> {hi lo} x 8: a page edit, for the host to keep


def has_l2(e):
    return "rytm-0026-remote-ui:lf2p" in e.syms


def words(b):
    return [int.from_bytes(b[2 * i:2 * i + 2], "big") for i in range(len(b) // 2)]


def l2tab(e, snap, kit, t):
    return words(e.peek(snap[0], e.sym("lf2") + LF2_TAB + 2 * (104 * kit + 8 * t), 16))


def lfo1(e, snap, t):
    """LFO 1's words 1..8 of track t (the live sound a trig plays), in the table's order"""
    return words(e.peek(snap[0], SND + 84 * t + 2, 16))


def l2p(e, snap):
    b = e.peek(snap[0], e.sym("lf2p"), max(LF2P.values()) + 4)
    return {k: int.from_bytes(b[o:o + 4], "big") for k, o in LF2P.items()}


def u32s(b):
    return [int.from_bytes(b[4 * i:4 * i + 4], "big") for i in range(len(b) // 4)]


def rec(e, snap, i):
    return u32s(e.peek(snap[0], REC + 52 * i, 52))


def dst_list(e, snap, t, kit=0):
    """the stock LFO's destinations for track t, in the order stock's list shows them: the container indices 0..41 whose
    parameter id (the FX track's table; a voice track's 42, words 9..16 its machine's) is not 0 and whose record's flags
    have both bits of 0x600 (stock's list build, 0x400aa280, with the LFO DST's mask: so not the LFO's own words 1..8,
    whose records have 0x200 only; on the Rytm's own page one DST step from None lands on index 9)"""
    if t == 12:
        ids = u32s(e.peek(snap[0], FX_IDS, 168))
    else:
        m = e.peek(snap[0], KIT_SND + 2531 * kit + 152 * t + 0x68, 1)[0]
        ids = u32s(e.peek(snap[0], SND_IDS, 168))
        ids[9:17] = u32s(e.peek(snap[0], MACH_IDS + 32 * m, 32))
    return [i for i in range(42) if ids[i] and ids[i] < 469 and rec(e, snap, ids[i])[9] & 0x600 == 0x600]


def reps(r, op=REP_L2):
    return [x["body"] for x in SV.evs(r, "rep") if x["op"] == op]


def rep_words(body):
    """2D 01 17's body (kit, t, 8 x hi lo) -> (kit, t, the words: v << 1)"""
    return body[0], body[1], [(body[2 + 2 * k] << 7 | body[3 + 2 * k]) << 1 for k in range(8)]


def title_only(a, b):
    """the pixels where two frames differ (x, y from the top left) all lie in the title's box (the header's left half: x <
    64, the top 10 rows)"""
    out = []
    for x in range(128):
        for y in range(64):
            pa = a[(7 - y // 8) + 8 * x] >> (y % 8) & 1
            pb = b[(7 - y // 8) + 8 * x] >> (y % 8) & 1
            if pa != pb:
                out.append((x, y))
    return out, all(x < 64 and y < 10 for x, y in out)


def lfo2_pages(e, name, pre=(), sends=(), host=True, snap=None):
    """from the base (or snap): `pre` (track selection), then LFO (the Rytm's LFO page) and LFO again (LFO 2) -> the two
    runs"""
    t0 = (max([x[0] for x in pre]) + 600) if pre else 400
    r0 = e.run(f"{name}_st", t0 + 1100, list(pre) + [(t0, "press", "LFO")], sends=sends, host=host, snap=snap)
    r1 = e.run(f"{name}_l2", 1500, [(300, "press", "LFO")], snap=r0["snap"], host=host)
    return r0, r1


def t_l2draw(e):
    """LFO 2's page in the stock LFO page's look: with LFO 2's settings equal to LFO 1's, the glass is the Rytm's own LFO
    page but for the title (LFO 2). BD with no table at all (the boot's defaults are the stock records' defaults, and BD's
    LFO 1 has them), SD with LFO 1's words sent as LFO 2's (0D 01: RND on a destination), the FX track with the defaults.
    Screens: build/emu/TAG/lpg_l2d_*_st.png (the Rytm's) and _l2.png (LFO 2's)"""
    if not has_l2(e):
        check("l2draw: the build has LFO 2's page (lf2p)", False)
        return
    rs = e.run("l2d_sdsel", 1500, [(300, "press", "TRK", 500), (500, "press", "SD")])
    v = [w >> 1 for w in lfo1(e, rs["snap"], 1)]
    m0d = bytes([0xF0, 0x7D, 0x52, 0x54, 0x5A, 1, 0x0D, 1, 0, 1] + sum([[x >> 7 & 0x7F, x & 0x7F] for x in v], []) + [0xF7])
    for name, pre, sends, snap in (("bd", (), (), None), ("sd", (), ((100, m0d),), rs["snap"]),
                                   ("fx", ((300, "press", "FX"),), (), None)):
        r0, r1 = lfo2_pages(e, f"l2d_{name}", pre, sends, snap=snap)
        s1 = e.lp(r1["snap"])
        t = 1 if name == "sd" else 12 if name == "fx" else 0
        diff, ok = title_only(r0["oled"], r1["oled"])
        print(f"  {name}: track {sel(e, r1['snap'])}, LFO 2's table {[hex(x) for x in l2tab(e, r1['snap'], 0, t)]}, LFO 1 "
              f"{[hex(x) for x in lfo1(e, r1['snap'], t)]}; {len(diff)} pixels differ, x {min([d[0] for d in diff] or [0])}.."
              f"{max([d[0] for d in diff] or [0])}, y {min([d[1] for d in diff] or [0])}..{max([d[1] for d in diff] or [0])}")
        check(f"l2draw ({name}): the second press shows LFO 2's page (17), the track {t}", s1.get("pid") == PL2 and
              sel(e, r1["snap"]) == t, (s1, sel(e, r1["snap"])))
        check(f"l2draw ({name}): LFO 2's table for the track holds LFO 1's words", l2tab(e, r1["snap"], 0, t)[:3] + l2tab(e, r1["snap"], 0, t)[4:] ==
              lfo1(e, r1["snap"], t)[:3] + lfo1(e, r1["snap"], t)[4:] and (l2tab(e, r1["snap"], 0, t)[3] == lfo1(e, r1["snap"], t)[3] or
              (lfo1(e, r1["snap"], t)[3] == 0 and l2tab(e, r1["snap"], 0, t)[3] == 0x7F00)),
              (l2tab(e, r1["snap"], 0, t), lfo1(e, r1["snap"], t)))
        check(f"l2draw ({name}): the glass is the Rytm's LFO page but for the title: every differing pixel in the title's box, "
              f"and some do", diff and ok, diff[:8])


def turns(knobs, d, n, spacing, t0=300):
    """each knob in turn: n turns of d (the encoder's delta) spacing ms apart"""
    gap = n * spacing + 300
    return [(t0 + i * gap, "turn", f"{j}:{d:+d}", n, spacing) for i, j in enumerate(knobs)]


def t_l2knobs(e):
    """each knob of LFO 2's page (BD, kit 1) edits its own word of LFO 2's table with stock's steps and range: the same
    turns on the Rytm's LFO page and on LFO 2's (knobs A..H but DST, one after the other) move the same words the same
    way, LFO 1's on the one, LFO 2's on the other (a few turns: each word up, by whole steps on the coarse knobs - how
    many a turn gives follows the UI ticks the turns fall in, so the amounts are printed, not compared; far turns: every
    word where the Rytm's page leaves LFO 1's, the stock record's max or min); LFO 1's words stay under LFO 2's page"""
    if not has_l2(e):
        check("l2knobs: the build has LFO 2's page (lf2p)", False)
        return
    page1(e)
    st, l2 = C["r0"]["snap"], C["rl"]["snap"]
    kn = [0, 1, 2, 4, 5, 6, 7]
    a1, b1, c1 = lfo1(e, st, 0), l2tab(e, l2, 0, 0), lfo1(e, l2, 0)
    print(f"  LFO 1 {[hex(x) for x in a1]}, LFO 2 {[hex(x) for x in b1]}")
    check("l2knobs: BD's LFO 1 and LFO 2's table (the boot's defaults) start equal (DST: None, 127)",
          a1[:3] + a1[4:] == b1[:3] + b1[4:] and a1[3] == 0 and b1[3] == 0x7F00, (a1, b1))
    for label, d, n, sp in (("few", 5, 8, 40), ("up", 8, 60, 20), ("down", -8, 90, 20)):
        ev = turns(kn, d, n, sp)
        ln = max(x[0] for x in ev) + n * sp + 600
        rs = e.run(f"l2k_st_{label}", ln, ev, snap=st)
        rl = e.run(f"l2k_l2_{label}", ln, ev, snap=l2)
        a2, b2, c2 = lfo1(e, rs["snap"], 0), l2tab(e, rl["snap"], 0, 0), lfo1(e, rl["snap"], 0)
        print(f"  {label}: LFO 1 after the Rytm's page {[hex(x) for x in a2]}\n  {label}: LFO 2 after its page       {[hex(x) for x in b2]}")
        for j in kn:
            k, r = KW[j], rec(e, st, 64 + j)
            name = f"knob {'ABCDEFGH'[j]} (word {k + 1})"
            if label == "few":
                check(f"l2knobs ({label}): {name} up on both pages (LFO 1 {a1[k]:#x} -> {a2[k]:#x}, LFO 2 -> {b2[k]:#x})"
                      + ("" if j == 7 else ", by whole steps"), (b2[k] > b1[k] or b1[k] == r[3]) and (a2[k] > a1[k] or a1[k] == r[3])
                      and (j == 7 or b2[k] % 0x100 == 0), (hex(b1[k]), hex(b2[k])))
            else:
                want = r[3] if d > 0 else r[2]
                check(f"l2knobs ({label}): {name} where the Rytm's page leaves LFO 1's ({a2[k]:#x}; the record's "
                      f"{'max' if d > 0 else 'min'} {want:#x})", b2[k] == a2[k], (hex(b2[k]), hex(a2[k])))
        check(f"l2knobs ({label}): LFO 1's words untouched under LFO 2's page", c2 == c1, (c2, c1))
        check(f"l2knobs ({label}): LFO 2's DST untouched (off)", b2[3] == 0x7F00, hex(b2[3]))
        st, l2, a1, b1, c1 = rs["snap"], rl["snap"], a2, b2, c2


def t_l2dst(e):
    """DST on LFO 2's page steps through the stock LFO's destination list of the selected track, in the list's order, and
    nothing else (BD, SD, the FX track: each its own list): short bursts of turns, each a step, the host's 2D 01 17
    reports name only the list's entries, in order, up to its end (held there), then back down to None, which the table
    keeps as 127 (off)"""
    if not has_l2(e):
        check("l2dst: the build has LFO 2's page (lf2p)", False)
        return
    for name, pre, t in (("bd", (), 0), ("sd", ((300, "press", "TRK", 500), (500, "press", "SD")), 1),
                         ("fx", ((300, "press", "FX"),), 12)):
        r0, r1 = lfo2_pages(e, f"l2s_{name}", pre)
        want = dst_list(e, r1["snap"], t)
        n = len(want) + 3
        up = e.run(f"l2s_{name}_up", n * 300 + 800, [(300 + 300 * i, "turn", "3:+5", 4, 20) for i in range(n)], snap=r1["snap"])
        dn = e.run(f"l2s_{name}_dn", n * 300 + 800, [(300 + 300 * i, "turn", "3:-5", 4, 20) for i in range(n)], snap=up["snap"])
        gu = [rep_words(b) for b in reps(up)]
        gd = [rep_words(b) for b in reps(dn)]
        du = [w[3] >> 8 for k, tt, w in gu]
        dd = [w[3] >> 8 for k, tt, w in gd]
        pos = lambda x: want.index(x) if x in want else (0 if x == 127 else -1)   # noqa: E731
        du = [x for i, x in enumerate(du) if not i or x != du[i - 1]]   # (a turn held at an end writes the same again)
        dd = [x for i, x in enumerate(dd) if not i or x != dd[i - 1]]
        print(f"  {name}: the stock list {want}\n    up {du}\n    down {dd}")
        check(f"l2dst ({name}): up: only the list's entries, in its order, to its end (each entry: {du == want[1:]})",
              du and all(x in want for x in du) and all(pos(a) < pos(b) for a, b in zip(du, du[1:])) and du[-1] == want[-1], du)
        check(f"l2dst ({name}): down: only the list's entries, back in order, to None, reported as 127 (off) (each entry: "
              f"{dd == want[-2:0:-1] + [127]})", dd and all(x in want or x == 127 for x in dd) and
              all(pos(a) > pos(b) for a, b in zip(dd, dd[1:])) and dd[-1] == 127, dd)
        check(f"l2dst ({name}): every report names kit 0 and the track, its other words the table's",
              all(k == 0 and tt == t and w[:3] + w[4:] == l2tab(e, dn["snap"], 0, t)[:3] + l2tab(e, dn["snap"], 0, t)[4:]
                  for k, tt, w in gu + gd), [(k, tt) for k, tt, w in gu + gd][:4])
        check(f"l2dst ({name}): the table ends off (127), the kit's mask without the track",
              l2tab(e, dn["snap"], 0, t)[3] == 0x7F00 and not (int.from_bytes(e.peek(dn["snap"][0], e.sym("lf2") + LF2_MASK, 2), "big") >> t & 1),
              hex(l2tab(e, dn["snap"], 0, t)[3]))


def t_l2owed(e):
    """an edit the port does not take is owed, and an owed report is dropped at the next hello (the host sends its own
    tables after each): the reports held back (lf2p.test 1, as a port that takes nothing), a DEP turn on LFO 2's page is
    in the table and owed, nothing sent; the host's 3C (a hello again) drops it (counted), nothing sent for it; the hold
    off, the next turn is reported (its DEP, not the held one's)"""
    if not has_l2(e):
        check("l2owed: the build has LFO 2's page (lf2p)", False)
        return
    page1(e)
    a = e.sym("lf2p")
    r0 = e.run("l2o0", 1200, [(300, "turn", "7:+5", 8, 40)], snap=C["rl"]["snap"], extra=["--poke", f"{a + 32:x}=00000001"])
    s0, t0 = l2p(e, r0["snap"]), l2tab(e, r0["snap"], 0, 0)
    ow0 = int.from_bytes(e.peek(r0["snap"][0], a + 52, 2), "big")
    r1 = e.run("l2o1", 1200, [], snap=r0["snap"], sends=[(200, bytes.fromhex("f07d52543c0101f7"))])
    s1 = l2p(e, r1["snap"])
    ow1 = int.from_bytes(e.peek(r1["snap"][0], a + 52, 2), "big")
    r2 = e.run("l2o2", 1500, [(500, "turn", "7:+5", 8, 40)], snap=r1["snap"], extra=["--poke", f"{a + 32:x}=00000000"])
    s2, t2 = l2p(e, r2["snap"]), l2tab(e, r2["snap"], 0, 0)
    g = [(x["t"], rep_words(x["body"])) for x in SV.evs(r2, "rep") if x["op"] == REP_L2]
    print(f"  held: DEP {t0[7]:#x}, owed {ow0:#x}, {s0}\n  3C: hellos {[x['t'] for x in SV.evs(r1, 'hello')]}, owed {ow1:#x}, "
          f"reports {reps(r1)}, {s1}\n  free: reports {[(round(t, 2), hex(w[2][7])) for t, w in g]}, DEP {t2[7]:#x}, {s2}")
    check("l2owed: held: the edit in the table (DEP up), owed for kit 0 track 0, nothing sent", t0[7] > 0x4000 and ow0 == 1 and
          s0["reports"] == 0 and not reps(r0), (t0, ow0, s0))
    check("l2owed: the host's 3C: a hello, the owed report dropped (counted), none sent", SV.evs(r1, "hello") and ow1 == 0 and
          s1["dropped"] == s0["dropped"] + 1 and not reps(r1), (ow1, s1, reps(r1)))
    check("l2owed: free again: the next turn reported, only after it (every report's DEP above the held edit's), the last "
          "report DEP as the table holds it", g and all(w[2][7] > t0[7] for t, w in g) and g[-1][1][2][7] == t2[7], g)


def t_l2writers(e):
    """one writer of LFO 2's tables at a time: a page edit (DEP) while the MIDI task is mid-write (gen odd, poked, and its
    write of SPD poked into the table) is put off, not written (DEP as it was, counted deferred); once gen is even again,
    the next UI tick writes it (DEP, gen +2, the report) and only it: SPD stays the MIDI task's"""
    if not has_l2(e):
        check("l2writers: the build has LFO 2's page (lf2p)", False)
        return
    page1(e)
    l2 = C["rl"]["snap"]
    a = e.sym("lf2") + LF2_GEN
    g = int.from_bytes(e.peek(l2[0], a, 4), "big")
    b0 = l2tab(e, l2, 0, 0)
    r = e.run("l2w0", 1200, [(300, "turn", "7:+5", 8, 40)], snap=l2, extra=["--poke", f"{a:x}={g | 1:08x}", "--poke",
              f"{e.sym('lf2') + LF2_TAB + 8:x}=50004000"])
    b1, s1 = l2tab(e, r["snap"], 0, 0), l2p(e, r["snap"])
    g1 = int.from_bytes(e.peek(r["snap"][0], a, 4), "big")
    r2 = e.run("l2w1", 600, [], snap=r["snap"], extra=["--poke", f"{a:x}={g1 + 1:08x}"])
    b2, s2 = l2tab(e, r2["snap"], 0, 0), l2p(e, r2["snap"])
    g2 = int.from_bytes(e.peek(r2["snap"][0], a, 4), "big")
    print(f"  gen odd ({g | 1}): DEP {b0[7]:#x} -> {b1[7]:#x}, {s1}; gen even ({g1 + 1}): DEP {b2[7]:#x}, gen {g2}, {s2}; "
          f"reports {[hex(rep_words(x)[2][7]) for x in reps(r2)]}")
    check("l2writers: gen odd: the edit is not written (DEP as before, gen still odd), put off", b1[7] == b0[7] and g1 == g | 1 and
          s1["deferred"] >= 1, (b1, g1, s1))
    check("l2writers: gen even again: the put-off edit written (DEP up, gen + 2) and reported (lf2p.reports + 1: it goes out on "
          "the run's first tick, while the host's link is still restarting)", b2[7] > b0[7] and g2 == g1 + 3 and
          s2["edits"] == s1["edits"] + 1 and s2["reports"] == s1["reports"] + 1, (b2, g2, s1, s2))
    check("l2writers: only the edited word written: SPD the MIDI task's 0x5000, FAD as it was", b2[4] == 0x5000 and b2[5] == 0x4000,
          (hex(b2[4]), hex(b2[5])))


def t_l2gensend(e):
    """an owed 2D 01 17 is read under one even gen, never while the MIDI task is mid-write: a DEP turn with the reports
    held back (owed); then the hold off with gen odd (poked) and SPD / FAD poked as the MIDI task's half-done write:
    nothing sent, the report still owed (counted held); gen even again: the report sent (lf2p.reports + 1: it goes out on
    the run's first tick, while the host's link is still restarting, so its bytes are not seen here), nothing owed, the
    table whole (the poked SPD, the edited DEP)"""
    if not has_l2(e):
        check("l2gensend: the build has LFO 2's page (lf2p)", False)
        return
    page1(e)
    a, g0 = e.sym("lf2p"), e.sym("lf2") + LF2_GEN
    r0 = e.run("l2g0", 1200, [(300, "turn", "7:+5", 8, 40)], snap=C["rl"]["snap"], extra=["--poke", f"{a + LF2P_PEND:x}=00000001"])
    s0, t0 = l2p(e, r0["snap"]), l2tab(e, r0["snap"], 0, 0)
    ow0 = int.from_bytes(e.peek(r0["snap"][0], a + LF2P_OWED, 2), "big")
    g = int.from_bytes(e.peek(r0["snap"][0], g0, 4), "big")
    r1 = e.run("l2g1", 1200, [], snap=r0["snap"], extra=["--poke", f"{a + LF2P_PEND:x}=00000000", "--poke", f"{g0:x}={g | 1:08x}",
                                                       "--poke", f"{e.sym('lf2') + LF2_TAB + 8:x}=50004000"])
    s1 = l2p(e, r1["snap"])
    ow1 = int.from_bytes(e.peek(r1["snap"][0], a + LF2P_OWED, 2), "big")
    g1 = int.from_bytes(e.peek(r1["snap"][0], g0, 4), "big")
    r2 = e.run("l2g2", 800, [], snap=r1["snap"], extra=["--poke", f"{g0:x}={g1 + 1:08x}"])
    s2, t2 = l2p(e, r2["snap"]), l2tab(e, r2["snap"], 0, 0)
    ow2 = int.from_bytes(e.peek(r2["snap"][0], a + LF2P_OWED, 2), "big")
    w1, w2 = [rep_words(b) for b in reps(r1)], [rep_words(b) for b in reps(r2)]
    print(f"  held: DEP {t0[7]:#x}, owed {ow0:#x}, {s0}\n  gen odd ({g1}): reports {w1}, owed {ow1:#x}, {s1}\n"
          f"  gen even: reports {w2}, owed {ow2:#x}, table {[hex(x) for x in t2]}, {s2}")
    check("l2gensend: the edit owed (kit 0 track 0), nothing sent while held", t0[7] > 0x4000 and ow0 == 1 and not reps(r0),
          (hex(t0[7]), ow0, reps(r0)))
    check("l2gensend: gen odd (the MIDI task mid-write): no report, still owed, counted held", not w1 and ow1 == 1 and
          g1 == g | 1 and s1["held"] > s0["held"], (w1, ow1, g1, s1))
    check("l2gensend: gen even again: the report sent once, nothing owed, none put off since; the table whole (SPD 0x5000 "
          "as poked, DEP the edit)", s2["reports"] == s1["reports"] + 1 and ow2 == 0 and s2["held"] == s1["held"] and
          t2[4] == 0x5000 and t2[7] == t0[7] and len(w2) <= 1, (s1, s2, ow2, [hex(x) for x in t2], w2))


def t_l2pendtrk(e):
    """an edit put off (gen odd) stays bound to the track it was made on: on BD's LFO 2 page with gen odd (poked) a DEP
    turn waits; then TRK + SD and a DEP turn on SD: BD's edit still waits (pend, kit 0, track 0), SD's turn is not taken
    (counted busy); gen even again: BD's DEP written, SD's as it was"""
    if not has_l2(e):
        check("l2pendtrk: the build has LFO 2's page (lf2p)", False)
        return
    page1(e)
    l2 = C["rl"]["snap"]
    a, g0 = e.sym("lf2p"), e.sym("lf2") + LF2_GEN
    g = int.from_bytes(e.peek(l2[0], g0, 4), "big")
    bd0, sd0 = l2tab(e, l2, 0, 0), l2tab(e, l2, 0, 1)
    r = e.run("l2pt0", 2600, [(300, "turn", "7:+5", 8, 40), (900, "press", "TRK", 500), (1100, "press", "SD"),
                             (1800, "turn", "7:+5", 8, 40)], snap=l2, extra=["--poke", f"{g0:x}={g | 1:08x}"])
    bd1, sd1, s1, l1 = l2tab(e, r["snap"], 0, 0), l2tab(e, r["snap"], 0, 1), l2p(e, r["snap"]), e.lp(r["snap"])
    p = e.peek(r["snap"][0], a + LF2P_PEND, 3)
    g1 = int.from_bytes(e.peek(r["snap"][0], g0, 4), "big")
    r2 = e.run("l2pt1", 600, [], snap=r["snap"], extra=["--poke", f"{g0:x}={g1 + 1:08x}"])
    bd2, sd2, s2 = l2tab(e, r2["snap"], 0, 0), l2tab(e, r2["snap"], 0, 1), l2p(e, r2["snap"])
    g2 = int.from_bytes(e.peek(r2["snap"][0], g0, 4), "big")
    print(f"  gen odd ({g | 1}): track {sel(e, r['snap'])}, page {l1.get('pid')}, pend {p[0]:#x} kit {p[1]} track {p[2]}, "
          f"DEP BD {bd0[7]:#x} -> {bd1[7]:#x}, SD {sd0[7]:#x} -> {sd1[7]:#x}, {s1}\n  gen even ({g1 + 1}): DEP BD {bd2[7]:#x}, "
          f"SD {sd2[7]:#x}, gen {g2}, {s2}")
    check("l2pendtrk: SD selected, still on LFO 2's page", sel(e, r["snap"]) == 1 and l1.get("pid") == PL2, (sel(e, r["snap"]), l1))
    check("l2pendtrk: gen odd: BD's edit still put off for kit 0 track 0 (DEP's bit), SD's turn not taken (counted busy), "
          "neither written", p[0] == 0x80 and p[1] == 0 and p[2] == 0 and s1["busy"] >= 1 and bd1[7] == bd0[7] and
          sd1[7] == sd0[7] and g1 == g | 1, (hex(p[0]), p[1], p[2], s1, hex(bd1[7]), hex(sd1[7])))
    check("l2pendtrk: gen even again: BD's DEP written (up, gen + 2), SD's as it was", bd2[7] > bd0[7] and sd2 == sd0 and
          g2 == g1 + 3 and s2["edits"] == s1["edits"] + 1, (hex(bd2[7]), [hex(x) for x in sd2], g2, s2))


def t_l2reset(e):
    """LFO 2's page left for another page key (FLTR): back on the LFO key the Rytm's own LFO page comes first (as from
    the host's pages)"""
    if not has_l2(e):
        check("l2reset: the build has LFO 2's page (lf2p)", False)
        return
    page1(e)
    r = e.run("l2r0", 1500, [(300, "press", "FLTR")], snap=C["rl"]["snap"])
    r2 = e.run("l2r1", 1500, [(300, "press", "LFO")], snap=r["snap"])
    s = e.lp(r2["snap"])
    print(f"  FLTR, LFO: {s}; 30s {modes(r) + modes(r2)}")
    check("l2reset: back on the LFO key: the Rytm's own LFO page (index 0), no 30", s.get("vidx") == 0 and s.get("pid") == 3 and
          not modes(r) + modes(r2), (s, modes(r) + modes(r2)))


TESTS = dict(cycle=t_cycle, stock=t_stock, fx=t_fx, track=t_track, keys=t_keys, cover=t_cover, gone=t_gone, upcombo=t_upcombo,
             lat=t_lat, other=t_other, seqlock=t_seqlock, upyes=t_upyes, otherback=t_otherback, l2draw=t_l2draw, l2knobs=t_l2knobs,
             l2dst=t_l2dst, l2owed=t_l2owed, l2writers=t_l2writers, l2reset=t_l2reset,
             l2gensend=t_l2gensend, l2pendtrk=t_l2pendtrk)
NAMED = dict(oldmod=t_oldmod)          # not in `all`: for a build without the pages


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--host":
        link, log, frame, flags, stop, seq, sends = sys.argv[2:9]
        host(link, log, frame, int(flags), float(stop) if stop else None, seq=seq == "1", sends=sends)
        return
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    e = Emu(sys.argv[1])
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    for n in names:
        print(f"== {n}", flush=True)
        (TESTS.get(n) or NAMED[n])(e)
    print("ALL PASS" if not FAILS else f"FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
