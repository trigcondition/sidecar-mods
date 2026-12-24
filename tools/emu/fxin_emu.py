#!/usr/bin/env python3
"""Emulator tests of 0030-fx-in in rytm-emu: the host's FX IN switch (host-link 26) puts the delay + reverb
return on Overbridge IN channels 10/11 in place of AUDIO IN, and the Rytm reports its state (27).
0.6.0 (gain*): the USB return gain (host-link 5B / 5C), measured in the stock return mixers (design.md "The USB
return gain").

    .venv/bin/python tools/emu/fxin_emu.py TAG TEST [TEST ...]     exit 0 when every check passes
    .venv/bin/python tools/emu/fxin_emu.py TAG all

TAG: a build with 0030-fx-in and 0022-looper fxin=1, its base made by tools/emu/us_base.sh TAG. Every run is
under DTEMU_STRICT=1, with a simulated USB host streaming Overbridge (--usb-host --usb-midi-real --ob-link). The
host's SysEx goes in with dtboot --usb-midi at a fixed clock; the link client here records the Overbridge IN
frames (oblink R) and the Rytm's USB MIDI (M, after a HELLO_MIDI hello). Key walks and the DIN CCs (82 DEL
send, 83 REV send on the track's channel) are mods/0024-ob-mix's (ob-fx branch, research.md). RYTM_EMU:
rytm-emu's checkout. Firmware-derived files stay in rytm-emu's git-ignored fw/ and sections/ and in build/.
"""
import json
import os
import re
import socket
import struct
import subprocess
import sys
import obclient
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
import tempfile
import threading
import time
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EMU = os.environ.get("RYTM_EMU", "../rytm-emu")
FS = 48000
IPS = 200          # M instructions an emulated second
SILENT = -100      # dBFS: nothing on a channel (idle channels are digital zero in the emulator)
HDR = "F07D5254"
FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail else ""), flush=True)
    if not ok:
        FAILS.append(name)


def db(x):
    x = x.astype(np.float64) / 2 ** 31
    p = np.mean(x * x) if len(x) else 0.0
    return 10 * np.log10(p) if p > 0 else -200.0


def corr(a, b):
    a, b = a.astype(np.float64), b.astype(np.float64)
    d = np.sqrt(np.sum(a * a) * np.sum(b * b))
    return float(np.sum(a * b) / d) if d else 0.0


class Link(threading.Thread):
    """The Overbridge host stand-in: a HELLO_MIDI hello, then R frames (12 x int32) and the Rytm's USB MIDI (M)."""

    def __init__(self, port, attempt=0):
        super().__init__(daemon=True)
        self.port, self.attempt, self.frames, self.midi, self.err = port, attempt, [], bytearray(), None

    def run(self):
        s = obclient.connect("127.0.0.1", self.port, attempt=self.attempt)
        if s is None:
            self.err = "no link"
            return
        s.sendall(b"H" + bytes([1, 1]))       # version 1, HELLO_MIDI
        buf = b""

        def need(n):
            nonlocal buf
            while len(buf) < n:
                d = s.recv(1 << 20)
                if not d:
                    raise EOFError
                buf += d
        try:
            while True:
                need(1)
                k = buf[0]
                if k == ord("N"):
                    need(5); buf = buf[5:]
                elif k == ord("T"):
                    need(4); buf = buf[4:]
                elif k == ord("P"):
                    need(10); buf = buf[10:]
                elif k == ord("H"):
                    need(3); buf = buf[3:]
                elif k == ord("M"):
                    need(3)
                    n = struct.unpack_from("<H", buf, 1)[0]
                    need(3 + n)
                    self.midi += buf[3:3 + n]
                    buf = buf[3 + n:]
                elif k == ord("R"):
                    need(5)
                    n = struct.unpack_from("<I", buf, 1)[0]
                    need(5 + 48 * n)
                    self.frames.append(np.frombuffer(buf[5:5 + 48 * n], "<i4").reshape(n, 12))
                    buf = buf[5 + 48 * n:]
                else:
                    self.err = f"bad message {k:#x}"
                    return
        except (EOFError, ConnectionResetError, OSError):
            pass

    def array(self):
        return np.concatenate(self.frames) if self.frames else np.zeros((0, 12), "i4")


def reports(midi):
    """The Rytm's 27s, in order: [state, ...]."""
    return [int(m.group(1), 16) for m in re.finditer(r"f07d525427([0-9a-f]{2})f7", bytes(midi).hex())]


class Emu:
    def __init__(self, tag):
        self.tag = tag
        self.fw = f"fw/AR173_us_{tag}.syx"
        self.card = f"sections/us_{tag}.img"
        self.snap = f"sections/us_{tag}.snap"
        self.clock = json.load(open(os.path.join(EMU, f"sections/us_{tag}.json")))["clock"]
        self.out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"), tag)
        os.makedirs(self.out, exist_ok=True)
        self.tmp = tempfile.mkdtemp()

    def run(self, name, length, events=(), audio_in=None, dac=False, extra=()):
        """length M instructions from the base. events (M after the base): ("sx", HEX) host SysEx on USB MIDI,
        ("din", HEX) on DIN, ("press", KEY), ("gone", (from, to)) the host browns out and comes back."""
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        cmd = ["./target/release/dtboot", self.fw, "--load", self.snap, "--card", self.card,
               "--instr", f"{length}M", "--every", f"{50 if dac else 100}M", "--usb-host", "--usb-midi-real",
               "--ob-link", f"127.0.0.1:{port}", *extra]
        for at, kind, val in events:
            t = self.clock + at
            if kind == "sx":
                cmd += ["--usb-midi", f"{val}@{t}M"]
            elif kind == "din":
                cmd += ["--midi", f"{val}@{t}M"]
            elif kind == "press":
                cmd += ["--press", f"{val}@{t}M"]
            elif kind == "gone":
                cmd += ["--usb-host-gone", f"{self.clock + val[0]}M:{self.clock + val[1]}M"]
        if audio_in:
            cmd += ["--audio-in", audio_in]
        wav = os.path.join(self.tmp, f"{name}.wav")
        if dac:
            cmd += ["--wav", wav]
        env = dict(os.environ, DTEMU_STRICT="1", DTBOOT_END_PNG=os.path.join(self.out, f"fxin_{name}.png"))

        def start(attempt):
            link = Link(port, attempt)
            link.start()
            return link
        # the link drops the Rytm's MIDI until the client has said hello: a run whose client was late goes again
        r, link, _, miss = obclient.run(name, cmd, EMU, env, start, lambda link: link.join(30))
        log = r.stdout + r.stderr
        open(os.path.join(self.out, f"fxin_{name}.dt.txt"), "w").write(log)
        bad = r.returncode != 0 or "FAULT" in log or "strict:" in log
        check(f"{name}: dtboot ran clean (strict, no fault)", not bad,
              "" if not bad else str(re.findall(r".*(?:FAULT|strict:).*", log)[:3] or f"rc {r.returncode}"))
        check(f"{name}: the link client was there for all of the Rytm's MIDI", not miss,
              f"{miss} B lost before its hello" if miss else "")
        check(f"{name}: the Overbridge stream was captured and the link client had ended",
              link.err is None and len(link.frames) > 0 and not link.is_alive(),
              link.err or ("the link client was still running 30 s after dtboot ended" if link.is_alive() else ""))
        self.ob, self.midi = link.array(), link.midi
        if dac:
            with wave.open(wav) as w:
                self.dac = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels())


def sine_wav(e, secs):
    wav = os.path.join(e.tmp, "sine.wav")        # 1 kHz at -18 dBFS, both sides
    x = (np.sin(2 * np.pi * 1000 * np.arange(secs * FS) / FS) * 32767 * 10 ** (-18 / 20)).astype("<i2")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(FS)
        w.writeframes(np.repeat(x, 2).tobytes())
    return wav


def runs(mask):
    """[(start, length)] of the True runs in mask."""
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1) - np.flatnonzero(d == 1)))


def t_switch(e):
    """AUDIO IN (a sine) on 10/11 until 26 01, gone while on, back after 26 00; replies 27 00 (port up), 01, 00;
    26 7F asks without a change."""
    on_at, off_at, ask_at = 300, 700, 900
    e.run("switch", 1100, [(on_at, "sx", f"{HDR}2601F7"), (off_at, "sx", f"{HDR}2600F7"),
                           (ask_at, "sx", f"{HDR}267FF7")], audio_in=sine_wav(e, 7))
    a = e.ob
    blk = 32 * 16                                     # per-512-frame levels on channel 10
    n = len(a) // blk
    lv = np.array([max(db(a[i * blk:(i + 1) * blk, 10]), db(a[i * blk:(i + 1) * blk, 11])) for i in range(n)])
    gap = runs(lv < SILENT)                            # AUDIO IN gone: the FX return (silent, no sends) instead
    print(f"  {len(a)} frames; the sine's level {np.median(lv[lv > -60]) if np.any(lv > -60) else -200:.1f} dB; "
          f"silent runs (frames): {[(int(s) * blk, int(l) * blk) for s, l in gap]}")
    check("switch: the sine is on 10/11 before the switch", n > 4 and np.all(lv[:2] > -40))
    want = (off_at - on_at) / IPS * FS
    one = [g for g in gap if abs(g[1] * blk - want) < 0.15 * FS]
    check("switch: 10/11 leave AUDIO IN exactly once, for the time between 26 01 and 26 00 (+-0.15 s)",
          len(gap) == 1 and len(one) == 1, f"want {want / FS:.2f} s, got {[round(g[1] * blk / FS, 2) for g in gap]}")
    check("switch: the sine is back on 10/11 at the end", np.all(lv[-2:] > -40))
    rep = reports(e.midi)
    print(f"  27 reports: {rep}")
    check("switch: reports 27 00 (port up), 27 01, 27 00, 27 00 (the ask), in order", rep == [0, 1, 0, 0])


def t_delay(e):
    """26 01, then SD with DEL: the echoes on 10/11 (correlating with the dry hit), the dry hit only on channel 3,
    the stem at the DAC return words' level."""
    e.run("delay", 1900, [(50, "sx", f"{HDR}2601F7"), (100, "din", "B15264"), (110, "din", "B15300"),
                          (1100, "press", "SD")], dac=True)
    fx_hit(e, "delay", 3, 0.30)


def t_reverb(e):
    """26 01, then BD with REV: a stereo tail on 10/11 at the DAC return words' level."""
    e.run("reverb", 1900, [(50, "sx", f"{HDR}2601F7"), (100, "din", "B05200"), (110, "din", "B05364"),
                           (1100, "press", "BD")], dac=True)
    fx_hit(e, "reverb", 2, 0.0)


def t_off(e):
    """No 26 (the boot's state): SD with DEL leaves 10/11 silent (stock: AUDIO IN, nothing connected); 27 00 on
    port up only."""
    e.run("off", 1900, [(100, "din", "B15264"), (110, "din", "B15300"), (1100, "press", "SD")])
    a = e.ob
    o = np.flatnonzero(np.abs(a[:, 3].astype(np.int64)) > 1 << 22)
    check("off: the SD hit is on channel 3", len(o) > 0)
    l10, l11 = db(a[:, 10]), db(a[:, 11])
    check("off: 10/11 silent (AUDIO IN, unplugged; no FX)", max(l10, l11) < SILENT, f"{l10:.1f} / {l11:.1f} dB")
    check("off: one 27 00 (the port came up), nothing else", reports(e.midi) == [0], str(reports(e.midi)))


def t_gone(e):
    """26 01, then the host browns out and comes back: the Rytm is off again (AUDIO IN on 10/11) and says so
    (27 00 when the port is up again) without being asked."""
    e.run("gone", 1100, [(150, "sx", f"{HDR}2601F7"), (450, "gone", (450, 600))], audio_in=sine_wav(e, 7))
    a = e.ob
    rep = reports(e.midi)
    print(f"  27 reports: {rep}; {len(a)} frames")
    check("gone: 27 00 (up), 27 01, then 27 00 after the re-plug", rep[:3] == [0, 1, 0] and len(rep) == 3, str(rep))
    tail = a[-FS // 2:]
    check("gone: AUDIO IN back on 10/11 after the re-plug", min(db(tail[:, 10]), db(tail[:, 11])) > -40,
          f"{db(tail[:, 10]):.1f} dB")


def fx_hit(e, name, ch, dry_s):
    a = e.ob
    rep = reports(e.midi)
    check(f"{name}: reports 27 00 (up) then 27 01", rep == [0, 1], str(rep))
    o = np.flatnonzero(np.abs(a[:, ch].astype(np.int64)) > 1 << 22)
    check(f"{name}: the hit is on channel {ch}", len(o) > 0)
    if not len(o):
        return
    o = int(o[0])
    wet = slice(o + int(max(dry_s, 0.05) * FS), o + int(2.5 * FS))
    w10, w11 = db(a[wet, 10]), db(a[wet, 11])
    others = max(db(a[wet, c]) for c in range(2, 10) if c != ch)
    print(f"  tail: ch10 {w10:.1f} dB, ch11 {w11:.1f} dB, other voices {others:.1f} dB")
    check(f"{name}: the return is on channels 10 and 11", min(w10, w11) > -80, f"{w10:.1f} / {w11:.1f} dB")
    check(f"{name}: nothing on the other voice channels", others < SILENT)
    check(f"{name}: the two sides differ (stereo)", not np.array_equal(a[wet, 10], a[wet, 11]))
    if dry_s:
        d3, d10 = db(a[o:o + int(dry_s * FS), ch]), max(db(a[o:o + int(dry_s * FS), c]) for c in (10, 11))
        check(f"{name}: the dry hit is not on 10/11 (30 dB under channel {ch})", d10 < d3 - 30,
              f"{d3:.1f} / {d10:.1f} dB")
        seg = a[o:o + int(0.25 * FS), ch]
        best = max((abs(corr(seg, a[o + k:o + k + len(seg), c])), k, c) for c in (10, 11)
                   for k in range(int(0.30 * FS), int(0.80 * FS), 16))
        check(f"{name}: an echo correlates with the dry hit", best[0] > 0.5,
              f"{best[0]:+.2f} at {best[1] * 1000 / FS:.0f} ms on channel {best[2]}")
    # the stem against the FX return words stock writes for the DAC (frame words 12..15: (gd delay + 2 gr reverb)
    # >> 8 per side, 0024 research.md A1), as energy over the run; Q31 against the WAV's int16: one full scale
    st = a[:, 10:12].astype(np.float64) / 2 ** 31
    dw = e.dac.astype(np.float64) / 2 ** 15
    ref = 10 * np.log10(max(np.sum(dw[:, 12:16] ** 2), 1e-30))
    got = 10 * np.log10(max(np.sum(st ** 2), 1e-30))
    check(f"{name}: the stem's level is the DAC return's (within 1 dB)", abs(got - ref) < 1.0,
          f"stem {got:.2f} dB, DAC FX words {ref:.2f} dB")


def mix_reports(midi):
    """The Rytm's 50s, in order: [(pans 0..7, route byte), ...]."""
    out = []
    for m in re.finditer(r"f07d525450((?:[0-9a-f]{2}){10})f7", bytes(midi).hex()):
        b = bytes.fromhex(m.group(1))
        out.append((list(b[:8]), b[8] << 7 | b[9]))
    return out


def t_mix(e):
    """The mix report (host-link 50): sent with the FX switch off; a pan knob's CC 10 on BD and on MT (a shared voice, its owning
    track) shows on its stem; the route byte; nothing else moves; a quiet Rytm repeats it about once a second."""
    bd_at, mt_at = 300, 500
    e.run("mix", 800, [(bd_at, "din", "B00A14"), (mt_at, "din", "B60A6E")])
    r = mix_reports(e.midi)
    print(f"  50 reports: {len(r)}; first {r[:1]}; last {r[-1:]}")
    check("mix: reports on a connected host", len(r) >= 2)
    check("mix: centred, every track on main at the start", bool(r) and r[0] == ([64] * 8, 0))
    check("mix: BD's pan, stem 0, MT's on stem 5, nothing else",
          bool(r) and r[-1] == ([20, 64, 64, 64, 64, 110, 64, 64], 0), str(r[-1:]))
    secs = 800 / IPS
    check("mix: a quiet Rytm once a second, about", secs * 0.6 <= len(r) - 2 <= secs * 2 + 2, f"{len(r)} in {secs:.1f} s")
    e.run("mixroute", 500, extra=("--poke", "8000ed6c=00000fff", "--poke", "8000ee58=00000fff"))
    r = mix_reports(e.midi)
    print(f"  50 reports: {len(r)}; last {r[-1:]}")
    check("mix: every track off ROUTE TO MAIN: route byte 0xFF", bool(r) and r[-1][1] == 0xFF, str(r[-1:]))
    e.run("mixroute2", 500, extra=("--poke", "8000ed6c=00000101", "--poke", "8000ee58=00000101"))   # BD, CH
    r = mix_reports(e.midi)
    print(f"  50 reports: {len(r)}; last {r[-1:]}")
    check("mix: BD and CH off main: the bits core/fx/master.cpp reads as stems 0 and 6", bool(r) and r[-1][1] == (1 << 3 | 1 << 4), str(r[-1:]))


def t_dumpcut(e):
    """No 50 inside a stock dump: 0030's report waits while the sender's SysEx state (0x413db244) is set, as 0026's send()
    does (1052d). Eight pattern dumps asked at once (about 120 KB, fetchrace's fetch8) while BD's pan (CC 10) changes every
    4 M, so a 50 is due at every 20 Hz tick through the whole transfer: every answer whole (14988 B, no F0 inside, its
    checksum and length right) and the 50s still sent, deferred, the last one BD's last pan; the 50s due during the
    transfer go out after it (back-to-back dumps keep the flag set at every tick: the reports wait the transfer out,
    design.md); a 26 7F (ask) sent during the transfer is answered (27 00) and never inside a dump (fix round 1)."""
    req = bytes.fromhex("f000203c0700640101000000" "0005f7")
    at, end = 400, 1500
    cc = [(t, "din", f"B00A{(20 if i % 2 else 100):02X}") for i, t in enumerate(range(at - 10, at + 900, 4))]
    cc.append((at + 904, "din", "B00A14"))
    e.run("dumpcut", end, [(at, "sx", b"".join(req[:9] + bytes([p]) + req[10:] for p in range(8)).hex().upper()),
                           (at + 60, "sx", f"{HDR}267FF7")] + cc)
    d = bytes(e.midi)
    got, pos, i = [], [], 0
    while True:
        i = d.find(b"\xf0\x00\x20\x3c\x07\x00\x54", i)
        if i < 0:
            break
        j = d.find(b"\xf7", i)
        got.append(d[i:j + 1] if j >= 0 else d[i:])
        pos.append((i, j))
        i += 1
    cut = [k for k, m in enumerate(got) if not (len(m) == 14988 and b"\xf0" not in m[1:]
           and (m[-5] << 7 | m[-4]) == sum(m[10:-5]) & 0x3FFF and (m[-3] << 7 | m[-2]) == len(m) - 10)]
    r = mix_reports(d)
    inside = [got[k][got[k].find(b"\xf0", 1):][:6].hex(" ") for k in cut if b"\xf0" in got[k][1:]]
    print(f"  answers {[len(m) for m in got]}; cut {cut} (inside: {inside}); 50 reports {len(r)}, last {r[-1:]}")
    check("dumpcut: 8 dumps asked, 8 answers", len(got) == 8, len(got))
    check("dumpcut: every dump whole (no 0030 message inside)", len(got) == 8 and not cut, cut)
    check("dumpcut: the 50s still sent (deferred), the last one BD's last pan", len(r) >= 2 and r[-1][0][0] == 20, str(r[-1:]))
    h = d.hex()
    at50 = [m.start() // 2 for m in re.finditer(r"f07d525450(?:[0-9a-f]{2}){10}f7", h) if m.start() % 2 == 0]
    mid = [a for a in at50 if pos and pos[0][0] < a < pos[-1][1]]
    after = [a for a in at50 if pos and a > pos[-1][1]]
    print(f"  50s during the transfer {len(mid)}, after it {len(after)}")
    check("dumpcut: the 50s due during the transfer go out after it (deferred, not dropped)", len(after) > 0,
          f"{len(mid)} during, {len(after)} after")
    rep = reports(d)
    check("dumpcut: the 26 7F asked during the transfer answered: 27 00 (port up), 27 00 (the ask)", rep == [0, 0], str(rep))


def t_flagreset(e):
    """Fix round 1 (the review's M1: a flag left set by a port reset): the sender's SysEx state 0x413db244 poked set
    over the base, then the USB host enumerates: stock's port setup clears it (pc 0x4000275a, [measured] here) before
    the sender's first write, so 0030 is not held: the 27 00 (port up) and the 50s go out. The emulator cannot hold the
    flag set for longer (no timed poke; the port setup clears it), so the 2 s bound itself (try_send's txsx_wait, as
    0026's) is shown by 0026's own test of the same code (sq_emu fetchrace, txsx_test: the wait runs out after 2 s)."""
    e.run("flagreset", 500, extra=("--poke", "413db244=00000001", "--watch", "413db244"))
    log = open(os.path.join(e.out, "fxin_flagreset.dt.txt")).read()
    w = re.findall(r"watch: pc=([0-9a-f]+) \[413db244\]\.4 <- ([0-9a-f]+)", log)
    r, k = mix_reports(e.midi), reports(e.midi)
    print(f"  flag writes {len(w)}, first {w[:2]}; 50s {len(r)}, 27s {k}")
    check("flagreset: stock's port setup clears the poked flag first (pc 0x4000275a, 0)", w[:1] == [("4000275a", "00000000")],
          w[:1])
    check("flagreset: 0030 not held: the 27 00 (port up) and the 50s sent", k[:1] == [0] and len(r) >= 2, (len(r), k))


# ---- 0.6.0, F3b: the USB return gain (design.md "The USB return gain"): host 5B <v> (1 four times, 0 stock, 7F ask),
# the Rytm's answer 5C <on>. Measured in the stock return mixers themselves, as notes' mixprobe: a run with the host
# ends in a snapshot; from it a stop at the mixer's entry; from there one run to its rts with ring channels 2/3 (PRE)
# or 0/1 (POST) of this block poked to a constant and the delay / reverb returns at 0, one with all three at 0; the
# difference at the mixer's output word, over the poked sample, is the USB coefficient (stock +0.16277).
MIX = {"pre": dict(entry=0x4010eb26, rts=0x4010ebfc, off=0x30, ch=(2, 3)),
       "post": dict(entry=0x4010ebfe, rts=0x4010edd6, off=0x38, ch=(0, 1))}
DELAY_BUF, REVERB_BUF, MIX_RING, MIX_IDX = 0x80007c44, 0x80007b44, 0x42ac6f30, 0x8000fef4
GAINS = (0x419ca020, 0x419ca024, 0x42fb4ab4, 0x42fb4ab8, 0x419ca018, 0x419ca01c, 0x42fb4abc, 0x42fb4ac0)
STOCK_K, K4 = 0xeb2a7c30, 0xaca9f0c0     # the coefficients: -0.162766, -0.651064 (Q31; the mixers msac them)
XS = 0x08000000                          # the poked sample, 1/16 of full scale


def gain_reports(midi):
    """The Rytm's 5Cs, in order: [state, ...]."""
    return [int(m.group(1), 16) for m in re.finditer(r"f07d52545c([0-9a-f]{2})f7", bytes(midi).hex())]


def dt(e, load, save, brk, pokes=(), host=False):
    cmd = ["./target/release/dtboot", e.fw, "--load", load, "--card", e.card, "--instr", "50M", "--every", "1000M",
           "--break", f"{brk:x}", "--save", save]
    if host:
        cmd += ["--usb-host", "--usb-midi-real"]
    for a, v in pokes:
        cmd += ["--poke", f"{a:x}={v & 0xffffffff:08x}"]
    r = subprocess.run(cmd, cwd=EMU, env=dict(os.environ, DTEMU_STRICT="1"), capture_output=True, text=True)
    out = r.stdout + r.stderr
    ok = r.returncode == 0 and os.path.exists(save) and f"BREAK at {brk:#x}" in out and "FAULT" not in out
    return ok, out


def peek(e, snap, a, n):
    r = subprocess.run([os.path.join(EMU, "target/release/dtpeek"), snap, "mem", f"{a:x}", str(n)], cwd=EMU,
                       env=dict(os.environ, DTEMU_FW=e.fw), capture_output=True, text=True, check=True)
    return bytes(int(x, 16) for line in r.stdout.splitlines() for x in line.split(":", 1)[1].split())


def out_words(e, snap, off):
    """the 16 output slots' 32 frames x (L, R) at +off, signed 24-bit"""
    d = peek(e, snap, 0x80000000, 16 * 2048)
    s24 = lambda v: (v & 0xffffff) - (1 << 24) if v & 0x800000 else v & 0xffffff
    return [[s24(int.from_bytes(d[s * 2048 + 64 * f + off + 4 * c:][:4], "big")) for f in range(32) for c in (0, 1)]
            for s in range(16)]


def mix_coef(e, name, snap, clip=False):
    """{"pre": k, "post": k}: the USB coefficient each mixer applies now (from snap, a snapshot of a run). clip: the
    ring at full scale with the delay at full scale and full gain on the same sign (the sum 1.65 x full scale at 4x):
    the output words instead (they must sit at the clip, 0x7fffff / 0x800000, not wrap)."""
    res, at = {}, snap
    for mx in ("pre", "post"):
        m = MIX[mx]
        ent = os.path.join(e.tmp, f"{name}_{mx}_entry.snap")
        ok, out = dt(e, at, ent, m["entry"])
        check(f"{name}: a stop at the {mx.upper()} mixer's entry", ok, "" if ok else out[-300:])
        if not ok:
            return None
        at = ent
        blk = MIX_RING + int.from_bytes(peek(e, ent, MIX_IDX, 4), "big") * 1536
        zero = [(a, 0) for a in GAINS] + [(DELAY_BUF + 4 * i, 0) for i in range(64)] + \
               [(REVERB_BUF + 4 * i, 0) for i in range(64)] + [(blk + 48 * f + 4 * c, 0) for f in range(32) for c in m["ch"]]
        cases = {}
        for case in ("zero", "ring"):
            p = dict(zero)
            if case == "ring" or clip:
                sample = (0x7fffffff if mx == "post" else -0x7fffffff) if clip else XS
                p.update({blk + 48 * f + 4 * c: sample for f in range(32) for c in m["ch"]})
            if clip:   # the delay on the ring term's sign at full gain (PRE subtracts it, POST adds it)
                p.update({DELAY_BUF + 4 * i: 0x7fffffff for i in range(64)})
                p.update({a: 0x7fffffff for a in GAINS})
            sn = os.path.join(e.tmp, f"{name}_{mx}_{case}.snap")
            ok, out = dt(e, ent, sn, m["rts"], sorted(p.items()))
            check(f"{name}: {mx.upper()} run to its rts ({case})", ok, "" if ok else out[-300:])
            if not ok:
                return None
            cases[case] = out_words(e, sn, m["off"])
            if clip:
                break
        if clip:
            before = out_words(e, ent, m["off"])
            slot = max(range(16), key=lambda s: sum(a != b for a, b in zip(before[s], cases["zero"][s])))
            res[mx] = sorted(set(cases["zero"][slot]))
            continue
        slot = max(range(16), key=lambda s: sum(a != b for a, b in zip(cases["zero"][s], cases["ring"][s])))
        d = sorted(set(a - b for a, b in zip(cases["ring"][slot], cases["zero"][slot])))
        res[mx] = d[0] / (XS >> 8) if len(d) == 1 else None
        print(f"  [{name}] {mx}: output slot {slot}, ring alone minus zero: {d[:4]} -> x{res[mx]}", flush=True)
    return res


def near(k, want):
    return k is not None and abs(k - want) < 0.002


def gain_run(e, name, length, events=(), extra=()):
    snap = os.path.join(e.tmp, f"{name}.snap")
    e.run(name, length, events, extra=(*extra, "--save", snap))
    return snap


def t_gainon(e):
    """5B 01: both mixers take the host's USB channels at 4x (0.651); answered 5C 01."""
    snap = gain_run(e, "gainon", 500, [(300, "sx", f"{HDR}5B01F7")])
    rep = gain_reports(e.midi)
    check("gainon: answered 5C 01", rep == [1], rep)
    k = mix_coef(e, "gainon", snap)
    check("gainon: PRE takes USB 2/3 at x0.651 (4 x stock's 0.163)", k and near(k["pre"], 0.651064), k)
    check("gainon: POST takes USB 0/1 at x0.651", k and near(k["post"], 0.651064), k)


def t_gainoff(e):
    """5B 01, 5B 00, 5B 7F: back to stock's 0.163 in both mixers; answered 5C 01, 00, 00 (the ask)."""
    snap = gain_run(e, "gainoff", 600, [(200, "sx", f"{HDR}5B01F7"), (300, "sx", f"{HDR}5B00F7"),
                                        (400, "sx", f"{HDR}5B7FF7")])
    rep = gain_reports(e.midi)
    check("gainoff: answered 5C 01, 00, 00", rep == [1, 0, 0], rep)
    k = mix_coef(e, "gainoff", snap)
    check("gainoff: PRE at stock's x0.163", k and near(k["pre"], 0.162766), k)
    check("gainoff: POST at stock's x0.163", k and near(k["post"], 0.162766), k)


def t_gaindown(e):
    """5B 01, then the host browns out and comes back (port down): stock again without a word from the host; its
    ask after the re-plug is answered 5C 00."""
    snap = gain_run(e, "gaindown", 1100, [(150, "sx", f"{HDR}5B01F7"), (450, "gone", (450, 600)),
                                          (900, "sx", f"{HDR}5B7FF7")])
    rep = gain_reports(e.midi)
    check("gaindown: answered 5C 01, then 5C 00 to the ask after the re-plug", rep == [1, 0], rep)
    k = mix_coef(e, "gaindown", snap)
    check("gaindown: PRE back at stock's x0.163", k and near(k["pre"], 0.162766), k)
    check("gaindown: POST back at stock's x0.163", k and near(k["post"], 0.162766), k)


def t_gainnohost(e):
    """No 5B on USB (Overbridge, or a Sidecar that never asks): stock's 0.163 and no 5C; FX IN (26 01) and a 5B 01 on
    DIN (not a host link) change nothing either."""
    snap = gain_run(e, "gainnohost", 600, [(200, "sx", f"{HDR}2601F7"), (300, "din", f"{HDR}5B01F7")])
    rep = gain_reports(e.midi)
    check("gainnohost: no 5C", rep == [], rep)
    k = mix_coef(e, "gainnohost", snap)
    check("gainnohost: PRE at stock's x0.163", k and near(k["pre"], 0.162766), k)
    check("gainnohost: POST at stock's x0.163", k and near(k["post"], 0.162766), k)


def t_gainclip(e):
    """At 4x a full-scale USB sample plus a full delay return on the same sign (1.65 x full scale): every output word
    at the clip (PRE 0x800000, POST 0x7fffff, as stock's own sum), none wrapped: the caller's MACSR saturates."""
    snap = gain_run(e, "gainclip", 500, [(300, "sx", f"{HDR}5B01F7")])
    w = mix_coef(e, "gainclip", snap, clip=True)
    check("gainclip: PRE's words all at -full scale (0x800000)", w and w["pre"] == [-0x800000], w and w["pre"][:4])
    check("gainclip: POST's words all at +full scale (0x7fffff)", w and w["post"] == [0x7fffff], w and w["post"][:4])

def t_gainstale(e):
    """A 5B whose answer is still owed when the port drops is not answered to the next host. 5B 01, the
    host gone 0.5 M (2.5 ms) later, before fxin_tick's answer (a 50 ms tick); back at 500. No 5C from the old ask; the
    new host's own ask (5B 7F at 900) is answered once, 5C 00 (stock: the port went down).
    Whether the tick lands in those 0.5 M depends on the UI tick's phase in the base snapshot (on some bases it does, and
    the 5C 01 goes to the old host before the drop), so the 5B goes in at five points across a tick: in every run the
    new link gets no 5C 01 (none after its port-up 27 00), and in at least one the answer was still owed at the drop."""
    owed = 0
    for at in range(300, 310, 2):
        snap = gain_run(e, "gainstale", 1100, [(at, "sx", f"{HDR}5B01F7"), (at, "gone", (at + 0.5, 500)),
                                               (900, "sx", f"{HDR}5B7FF7")])
        rep = gain_reports(e.midi)
        h = bytes(e.midi).hex()
        ups = [m.start() for m in re.finditer(r"f07d52542700f7", h) if m.start() % 2 == 0]
        new = gain_reports(bytes.fromhex(h[ups[1]:])) if len(ups) >= 2 else None
        owed += rep == [0]
        print(f"  [gainstale] 5B at {at} M: 5Cs {rep}, on the new link {new}")
        check(f"gainstale {at} M: the new link gets only its own ask's answer (5C 00), nothing owed from before the drop",
              new == [0], (rep, new))
    check("gainstale: in at least one run the answer was owed at the drop (5C 00 only)", owed >= 1, owed)
    k = mix_coef(e, "gainstale", snap)
    check("gainstale: PRE at stock's x0.163", k and near(k["pre"], 0.162766), k)
    check("gainstale: POST at stock's x0.163", k and near(k["post"], 0.162766), k)


def t_gainhello(e):
    """A host that restarts with the USB port up (an engine restart or rollback) asks for the hello again
    (3C 01 01: flags bit 0, 0026's re-hello); the gain goes back to stock then, before the hello, so 4x lasts only
    while the host that asked for it is there: 5B 01, then the re-hello ask with no 5B after it: x0.163 in both
    mixers. A keepalive without the flag (3C 01 00) leaves 4x on."""
    snap = gain_run(e, "gainhello", 800, [(200, "sx", f"{HDR}5B01F7"), (300, "sx", f"{HDR}3C0100F7"),
                                          (450, "sx", f"{HDR}3C0101F7")])
    rep = gain_reports(e.midi)
    check("gainhello: the 5B 01 answered 5C 01, nothing unasked after the re-hello", rep == [1], rep)
    hellos = len(re.findall(r"f07d525435", bytes(e.midi).hex()))
    check("gainhello: a hello after the ask (the link's hellos: at least 2)", hellos >= 2, hellos)
    k = mix_coef(e, "gainhello", snap)
    check("gainhello: PRE back at stock's x0.163 after the re-hello ask", k and near(k["pre"], 0.162766), k)
    check("gainhello: POST back at stock's x0.163", k and near(k["post"], 0.162766), k)
    snap = gain_run(e, "gainkeep", 600, [(200, "sx", f"{HDR}5B01F7"), (300, "sx", f"{HDR}3C0100F7")])
    k = mix_coef(e, "gainkeep", snap)
    check("gainhello: a keepalive without the flag keeps 4x (PRE x0.651)", k and near(k["pre"], 0.651064), k)


# ---- the 4x return gain with 0026's FX gate (fxg; x3-plan O3): the return mixers sit outside the gate's skipped
# ranges, so they run with the gate closed and during its flush, and the gain is the host's alone (the gate couples
# nothing to it). The gate's state from 0026's `fxg` (offsets as fxg_emu.py's FXG: state byte +1, opens +28).
GATE_ON, GATE_OFF = f"{HDR}5A016D01F7", f"{HDR}5A016D00F7"


def gate(e, snap):
    """(fxg.state, fxg.opens) in snap, or None when the build has no gate"""
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    a = (m.get("elek") or {}).get("symbols", {}).get("rytm-0026-remote-ui:fxg")
    if a is None:
        return None
    return peek(e, snap, a + 1, 1)[0], int.from_bytes(peek(e, snap, a + 28, 4), "big")


def t_gaingate(e):
    """The gate closed (the host's 5A 01 6D 01, stopped), then 5B 01: answered 5C 01, the gate still closed, and both
    mixers take the host's USB channels at 4x (the mixers run while the gate is closed)."""
    snap = gain_run(e, "gaingate", 600, [(200, "sx", GATE_ON), (300, "sx", f"{HDR}5B01F7")])
    rep = gain_reports(e.midi)
    check("gaingate: answered 5C 01", rep == [1], rep)
    g = gate(e, snap)
    check("gaingate: the gate closed (fxg.state 1)", g is not None and g[0] == 1, g)
    k = mix_coef(e, "gaingate", snap)
    check("gaingate: PRE takes USB 2/3 at x0.651 with the gate closed", k and near(k["pre"], 0.651064), k)
    check("gaingate: POST takes USB 0/1 at x0.651 with the gate closed", k and near(k["post"], 0.651064), k)


def t_gainopen(e):
    """5B 01, the gate closed, then opened (5A 01 6D 00): 4x stays through the flush (state 2, 2 s) and after it (the
    gate open, opened once); no 5C but the one answer."""
    ev = [(200, "sx", f"{HDR}5B01F7"), (300, "sx", GATE_ON), (400, "sx", GATE_OFF)]
    for name, length, want in (("gainflush", 600, 2), ("gainopen", 1100, 0)):
        snap = gain_run(e, name, length, ev)
        rep = gain_reports(e.midi)
        check(f"{name}: answered 5C 01 only", rep == [1], rep)
        g = gate(e, snap)
        check(f"{name}: the gate {'flushing (fxg.state 2)' if want == 2 else 'open after the flush (fxg.state 0)'}, "
              "opened once", g is not None and g[0] == want and g[1] == 1, g)
        k = mix_coef(e, name, snap)
        check(f"{name}: PRE at x0.651", k and near(k["pre"], 0.651064), k)
        check(f"{name}: POST at x0.651", k and near(k["post"], 0.651064), k)


def sym_peek(e, snap, name, off, n=4):
    """n bytes at offset off of one of 0026's symbols in snap, as a big-endian int; None without the symbol"""
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    a = (m.get("elek") or {}).get("symbols", {}).get("rytm-0026-remote-ui:" + name)
    return None if a is None else int.from_bytes(peek(e, snap, a + off, n), "big")


def t_gainclear(e):
    """Q4 pinned: the gate's own clears leave the gain alone. (a) 5B 01, the gate closed (6D 01), then the
    host sends keepalives only: the self-clear (10 s without an FX request; fxl.silentclears 1) opens the gate through its
    flush and 4x stays, no second 5C. (b) 6D 02, the link drops and comes back, 5B 01 on the new link, then nothing but
    the 5B: the quiet (10 s after the port came up) clears the mode (fxo.mode 0, qclears 1), the gate stays open and 4x
    stays. 5C 01 only in each."""
    keep = [(t, "sx", f"{HDR}3C0100F7") for t in range(400, 3800, 100)]
    snap = gain_run(e, "gainclear", 3900, [(200, "sx", f"{HDR}5B01F7"), (300, "sx", GATE_ON), *keep])
    rep = gain_reports(e.midi)
    check("gainclear self-clear: answered 5C 01 only", rep == [1], rep)
    sc = sym_peek(e, snap, "fxl", 16)
    g = gate(e, snap)
    check("gainclear self-clear: one self-clear (fxl.silentclears 1)", sc == 1, sc)
    check("gainclear self-clear: the gate open after its flush (fxg.state 0, opened once)", g is not None and g[0] == 0 and g[1] == 1, g)
    k = mix_coef(e, "gainclear", snap)
    check("gainclear self-clear: PRE at x0.651", k and near(k["pre"], 0.651064), k)
    check("gainclear self-clear: POST at x0.651", k and near(k["post"], 0.651064), k)
    # the 6D 02 after the base link's first hello (about 110 M): at 100 M it can meet the tick before the hello
    # (depending on the tick's phase in the base snapshot), and fxo_run drops a request with no hello out by design
    snap = gain_run(e, "gainquiet", 2900, [(160, "sx", f"{HDR}5A016D02F7"), (200, "gone", (200, 394)),
                                           (500, "sx", f"{HDR}5B01F7")])
    rep = gain_reports(e.midi)
    check("gainclear quiet: the 6D 02 taken before the drop (answered 2D 01 6D 00, mode 2)",
          re.search(r"f07d52542d016d0002", bytes(e.midi).hex()) is not None)
    check("gainclear quiet: answered 5C 01 only", rep == [1], rep)
    g = gate(e, snap)
    mode, qc = sym_peek(e, snap, "fxo", 12), sym_peek(e, snap, "fxo", 36)
    check("gainclear quiet: the quiet cleared the mode (fxo.mode 0, qclears 1)", mode == 0 and qc == 1, (mode, qc))
    check("gainclear quiet: the gate open throughout (fxg.state 0, never opened)", g is not None and g[0] == 0 and g[1] == 0, g)
    k = mix_coef(e, "gainquiet", snap)
    check("gainclear quiet: PRE at x0.651", k and near(k["pre"], 0.651064), k)
    check("gainclear quiet: POST at x0.651", k and near(k["post"], 0.651064), k)


TESTS = {"switch": t_switch, "delay": t_delay, "reverb": t_reverb, "off": t_off, "gone": t_gone, "mix": t_mix, "dumpcut": t_dumpcut, "flagreset": t_flagreset,
         "gainon": t_gainon, "gainoff": t_gainoff, "gaindown": t_gaindown, "gainnohost": t_gainnohost, "gainclip": t_gainclip,
         "gainstale": t_gainstale, "gainhello": t_gainhello, "gaingate": t_gaingate, "gainopen": t_gainopen,
         "gainclear": t_gainclear}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    tag, names = sys.argv[1], sys.argv[2:]
    if names == ["all"]:
        names = list(TESTS)
    e = Emu(tag)
    for n in names:
        print(f"{n}:", flush=True)
        TESTS[n](e)
    print(f"{'ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
