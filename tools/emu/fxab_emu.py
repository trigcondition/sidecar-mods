#!/usr/bin/env python3
"""fxab_emu.py - the Rytm lane of the A/B comparison (the Pi's stock-following delay and reverb against the Rytm's own): capture
scenes on a build with 0030's FX-in and 0026's report, for the Pi's host replay (core/tests/test_stockfx_replay.cpp).

    .venv/bin/python tools/emu/fxab_emu.py TAG OUTDIR SCENE [SCENE ...]|all      exit 0 when every scene was captured

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG (x35b: the FX gate, the 4x return; its mode 2 keeps the
Rytm's own FX running and reports). RYTM_EMU: rytm-emu's checkout. Tools only: no mod code is touched.

What a scene records (the same way fxin_emu.py reads the stream: dtboot --ob-link, a simulated Overbridge host):
  OUTDIR/<scene>.f32   little-endian float32 frames of 10: Overbridge IN 2..9 (the 8 stems), IN 10, IN 11 (the FX return words
                       with 0030's FX switch on), full scale 1.0 = 2^31
  OUTDIR/<scene>.rep   a line a report: the frame it left on (the stream's frames when its USB MIDI chunk arrived, within one
                       block), then the 2D 01 6E bytes after the kind, in hex
  OUTDIR/<scene>.json  the scene's settings, frames, report count, the stems' and the return's peaks
With --dac the codec's 16 channels (dtboot --wav, int16) go to <scene>.dac.npy: words 12..15 are the FX returns as the DAC gets
them (PRE L R, POST L R as the mixers write them), for the polarity check.
The first letter of a scene is the replay's bar (S static delay, D DOV, the others judged by the gates): S / D / R / B / H, S3 and
the polarity scenes P* (each effect alone: PD* delay, PR* reverb, at PRE and POST).
A scene = the base, then: 0030's FX IN on (26 01), mode 2 (5A 01 6D 02, stopped), a sample wave on the voice(s) (SRC page, the
test waves of lag_emu.sample_pokes), the FX words and the sends by DIN CCs, hits on the pads. The emulator's analog voices feed the
FX almost nothing, hence the samples.
Scenes the plan names and this file does not do: K (kit change with a tail), T (tempo step / ramp), P (p-locked DEL), L (LFO on
TIM / RVOL), M (FX track mute), S2 (double STOP with a tail): they need a playing pattern and p-lock / LFO key walks that the
fxin_emu / fxg_emu key sequences do not cover; the replay's bars for them come later. The scene case is approximated: a scene
is a morph of two sets of words, so the CCs move DEL / RVOL while stopped between pad hits (the report carries each move).
"""
import json
import os
import socket
import struct
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
import tempfile
import threading
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxin_emu as I      # noqa: E402
import fxo_emu as F       # noqa: E402
import lag_emu as L       # noqa: E402
import sidecar_host as SH  # noqa: E402

EMU = I.EMU
FS = 48000
IPS = 200                  # M instructions an emulated second
HDR = I.HDR
FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail else ""), flush=True)
    if not ok:
        FAILS.append(name)


class StampLink(threading.Thread):
    """fxin_emu.Link's stand-in that stamps each USB MIDI chunk with the frames received so far."""

    def __init__(self, port):
        super().__init__(daemon=True)
        self.port, self.frames, self.chunks, self.err, self.nframes = port, [], [], None, 0

    def run(self):
        t0 = time.time()
        while True:
            try:
                s = socket.create_connection(("127.0.0.1", self.port))
                break
            except OSError:
                if time.time() - t0 > 60:
                    self.err = "no link"
                    return
                time.sleep(0.05)
        s.sendall(b"H" + bytes([1, 1]))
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
                    self.chunks.append((self.nframes, bytes(buf[3:3 + n])))
                    buf = buf[3 + n:]
                elif k == ord("R"):
                    need(5)
                    n = struct.unpack_from("<I", buf, 1)[0]
                    need(5 + 48 * n)
                    self.frames.append(np.frombuffer(buf[5:5 + 48 * n], "<i4").reshape(n, 12))
                    self.nframes += n
                    buf = buf[5 + 48 * n:]
                else:
                    self.err = f"bad message {k:#x}"
                    return
        except (EOFError, ConnectionResetError, OSError):
            pass

    def array(self):
        return np.concatenate(self.frames) if self.frames else np.zeros((0, 12), "i4")

    def messages(self):
        """[(frame, sysex bytes)]: each F0..F7 of the Rytm's USB MIDI out, stamped with the frames when its F7 arrived."""
        out, cur = [], bytearray()
        for fr, ch in self.chunks:
            for b in ch:
                if b == 0xF0:
                    cur = bytearray([b])
                elif cur:
                    cur.append(b)
                    if b == 0xF7:
                        out.append((fr, bytes(cur)))
                        cur = bytearray()
        return out


class Cap:
    def __init__(self, tag):
        self.tag = tag
        self.fw = f"fw/AR173_us_{tag}.syx"
        self.card = f"sections/us_{tag}.img"
        self.snap = f"sections/us_{tag}.snap"
        self.clock = json.load(open(os.path.join(EMU, f"sections/us_{tag}.json")))["clock"]
        self.tmp = tempfile.mkdtemp()
        self.pokes = L.sample_pokes()

    def run(self, name, length, events, dac=False, samples=True, extra=()):
        """events: (M after the base, kind, value): sx HEX (USB MIDI SysEx), din HEX, press KEY[:hold], turn (SPEC, n, gap M)"""
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        cmd = ["./target/release/dtboot", self.fw, "--load", self.snap, "--card", self.card, "--instr", f"{length}M",
               "--every", f"{50 if dac else 100}M", "--usb-host", "--usb-midi-real", "--ob-link", f"127.0.0.1:{port}"]
        for at, kind, val in events:
            t = self.clock + at
            if kind == "sx":
                cmd += ["--usb-midi", f"{val}@{t}M"]
            elif kind == "din":
                cmd += ["--midi", f"{val}@{t}M"]
            elif kind == "press":
                k, _, hold = val.partition(":")
                cmd += ["--press", f"{k}@{t}M" + (f":{hold}" if hold else "")]
            elif kind == "turn":
                spec, n, gap = val
                cmd += ["--turn", f"{spec}@{t}Mx{n}/{gap}M"]
        cmd += SH.args(self.clock, length, self.clock)   # the Sidecar's keepalives: a Rytm hears no host and sends nothing past 10 s
        if samples:
            cmd += self.pokes
        wav = os.path.join(self.tmp, f"{name}.wav")
        if dac:
            cmd += ["--wav", wav]
        cmd += list(extra)
        link = StampLink(port)
        link.start()
        env = dict(os.environ, DTBOOT_END_PNG=os.path.join(self.tmp, f"{name}.png"))
        r = subprocess.run(cmd, cwd=EMU, env=env, capture_output=True, text=True)
        link.join(30)
        log = r.stdout + r.stderr
        open(os.path.join(self.tmp, f"{name}.dt.txt"), "w").write(log)
        bad = r.returncode != 0 or "FAULT" in log
        check(f"{name}: dtboot ran clean (no fault)", not bad, "" if not bad else f"rc {r.returncode}: {log[-300:]}")
        check(f"{name}: the Overbridge stream was captured", link.err is None and len(link.frames) > 0, link.err or "")
        self.link, self.ob, self.msgs = link, link.array(), link.messages()
        self.dacw = None
        if dac:
            import wave
            with wave.open(wav) as w:
                self.dacw = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels())


def fxcc(**words):
    return [(k, v) for k, v in words.items()]


# the scene table: name -> dict(fx=FX words by CC, sends={track channel (1..12): (DEL, REV)}, hits=[(M, pad)], len, moves=[(M, ...)])
# FX words not named are the kit's own (the base's default kit); the replay reads every word from the report.
SD_SETUP = [(10, "press", "SD"), (50, "press", "SRC"), (90, "turn", ("3:+8", 12, 6))]
HITS = [500, 900, 1300, 1700]
PORT_UP = 150


def hits(pad, at=HITS):
    return [(t, "press", pad) for t in at]


SCENES = {
    # S: a static delay only: DOV 0, one echo (FDB 0) / a loop (FDB 32); the reverb off (RVOL 0)
    "S_fdb0_pre": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DOV=0, DREV=0, DVOL=110, RVOL=0, DROUTE=0, RROUTE=0), sd=(127, 0), len=2300),
    "S_fdb0_post": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DOV=0, DREV=0, DVOL=110, RVOL=0, DROUTE=1, RROUTE=1), sd=(127, 0), len=2300),
    "S_fdb32_pre": dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=0, DREV=0, DVOL=110, RVOL=0, DROUTE=0, RROUTE=0), sd=(127, 0), len=2700),
    # the delay time law: the same loop at other TIM words (the period against (TIM + 1) x 90000 / BPM)
    "Q_tim9": dict(fx=dict(TIM=9, X=1, WID=127, FDB=40, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300),
    "Q_tim47": dict(fx=dict(TIM=47, X=1, WID=127, FDB=40, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2700),
    # open delay filters (DHPF 0, DLPF 127): the arrival of the echo without the filters' group delay
    "Q_open23": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300),
    "Q_open47": dict(fx=dict(TIM=47, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2700),
    "Q_open14": dict(fx=dict(TIM=14, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300),
    "Q_open30": dict(fx=dict(TIM=30, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300),
    "Q_open70": dict(fx=dict(TIM=70, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300),
    "Q_open100": dict(fx=dict(TIM=100, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300),
    "Q_dv40": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=40, RVOL=0), sd=(127, 0), len=2300),
    "Q_dv80": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=80, RVOL=0), sd=(127, 0), len=2300),
    "Q_dv127": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=127, RVOL=0), sd=(127, 0), len=2300),
    "Q_lev30": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300, lev=30),
    "Q_lev60": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300, lev=60),
    "Q_lev90": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300, lev=90),
    "Q_lev127": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2300, lev=127),
    "Q_snd32": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(32, 0), len=2300),
    "Q_snd64": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(64, 0), len=2300),
    "Q_snd100": dict(fx=dict(TIM=23, X=1, WID=127, FDB=0, DHPF=0, DLPF=127, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(100, 0), len=2300),
    # D: DOV 64 and 127
    "D_dov64": dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=64, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2700),
    "D_dov127": dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=127, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=2700),
    # R: the reverb only at RDEC 32 / 64 / 116 / 126 (no delay send)
    "R_rdec32": dict(fx=dict(RDEC=32, DVOL=0, RVOL=110, DREV=0), sd=(0, 127), len=3000),
    "R_rdec64": dict(fx=dict(RDEC=64, DVOL=0, RVOL=110, DREV=0), sd=(0, 127), len=3000),
    "R_rdec116": dict(fx=dict(RDEC=116, DVOL=0, RVOL=110, DREV=0), sd=(0, 127), len=3000),
    "R_rdec126": dict(fx=dict(RDEC=126, DVOL=0, RVOL=110, DREV=0), sd=(0, 127), len=3000),
    "R_rdec64_post": dict(fx=dict(RDEC=64, DVOL=0, RVOL=110, DREV=0, RROUTE=1), sd=(0, 127), len=3000),
    # B: both and DREV
    "B_drev64": dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=0, DREV=64, DVOL=110, RVOL=110, RDEC=64), sd=(100, 100), len=3000),
    "B_drev127": dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=0, DREV=127, DVOL=110, RVOL=110, RDEC=64), sd=(100, 0), len=3000),
    # S3: stopped, DEL and RVOL moved between the pad hits (a scene's morph, approximated by CCs)
    "S3_scene": dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=0, DREV=0, DVOL=110, RVOL=110, RDEC=64), sd=(100, 100), len=3000,
                     moves=[(600, "DVOL", 40), (800, "RVOL", 30), (1100, "DVOL", 110), (1300, "RVOL", 110), (1500, "DVOL", 60)]),
    # H: CH dry / OH REV 100 alternating (they share one stem: the Pi's mapper takes the louder track's send)
    "H_chdry_ohrev": dict(fx=dict(DVOL=0, RVOL=110, DREV=0, RDEC=64), len=3000, hat=True),
}
# K: a kit load (KIT menu > LOAD KIT, the next kit) while an echo rings: the words in the report change to the new kit's.
# S2: the pattern project of fxg / skips (DEL up on 2 tracks, REV on 3) playing, then a double STOP with the echo still
# ringing. Neither has a bar: the replay prints them (the tail after the stop / the kit change is the thing to read).
SCENES["K_kitload"] = dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=0, DREV=0, DVOL=110, RVOL=0), sd=(127, 0), len=3200, kind="K")
SCENES["S2_dblstop"] = dict(fx=dict(TIM=23, X=1, WID=127, FDB=32, DOV=0, DREV=0, DVOL=110, RVOL=110), len=3200, kind="S2")
POLARITY = ("S_fdb0_pre", "S_fdb0_post", "R_rdec64", "R_rdec64_post")


def build(name, sc):
    """-> (events, the scene's stamp)"""
    ev = [(20, "sx", HDR + "2601F7"), (30, "sx", F.op(2).hex())]
    if sc.get("kind") == "S2":
        import skips_emu as SK
        pe, t = SK.project(300, {3, 4}, {0, 1, 2})
        ev += [(a, b, c) for a, b, c in pe] + [(t + 400, "press", "STOP"), (t + 415, "press", "STOP")]
        for i, (k, v) in enumerate(sc["fx"].items()):
            ev.append((310 + 4 * i, "din", F.fxcc(k, v)))
        return [(t_ + PORT_UP, k, v) for t_, k, v in ev]
    if sc.get("hat"):
        ev += [(10, "press", "CH"), (50, "press", "SRC"), (90, "turn", ("3:+8", 12, 6)),
               (130, "press", "OH"), (150, "press", "SRC"), (170, "turn", ("3:+8", 12, 6))]
        for i, (ch, d, r) in enumerate(((9, 0, 0), (10, 0, 100))):   # CH (track 9, channel 9): no sends; OH (10): REV 100
            ev += [(220 + 6 * i + 1, "din", "b%x5200" % (ch - 1)), (220 + 6 * i + 3, "din", "b%x53%02x" % (ch - 1, r))]
        pads = []
        for i, t in enumerate((500, 800, 1100, 1400, 1700, 2000)):
            pads.append((t, "press", "CH" if i % 2 == 0 else "OH"))
        ev += pads
    else:
        ev += [(1, "din", "b15200"), (3, "din", "b15300")]   # (the setup's pad presses sound: no sends yet, nothing for the FX before the report flows)
        ev += SD_SETUP
        d, r = sc["sd"]
        ev += [(300, "din", "b152%02x" % d), (303, "din", "b153%02x" % r)]
        ev += hits("SD")
    for i, (k, v) in enumerate(sc["fx"].items()):
        ev.append((310 + 4 * i, "din", F.fxcc(k, v)))
    if sc.get("kind") == "K":
        import pm_emu as PM
        ev += [(x[0], x[1], x[2] + (":%d" % x[3] if len(x) > 3 else "")) for x in PM.kit_menu_load(700)[0]]
    if "lev" in sc:   # the FX track's LEV (CC 95 on the FX track's channel 13)
        ev.append((300, "din", "bc5f%02x" % sc["lev"]))
    for t, k, v in sc.get("moves", []):
        ev.append((t, "din", F.fxcc(k, v)))
    return [(t + PORT_UP, k, v) for t, k, v in ev]   # (the port-up hello is out at about 100 M: nothing earlier is heard)


# Q7, the report gap: the longest silence of the report stream (2D 01 6E, about 20 Hz) through the things that stall the UI loop:
# SAVE PROJECT, LOAD PROJECT, LOAD KIT, a held trig. fx_switch's kReportGapMs (1500) must lie above the longest of these.
GAP_SCENES = ("G_save", "G_load", "G_kit", "G_hold")


def gap_events(name):
    import sfx_emu as SF
    import pm_emu as PM
    ev = [(20, "sx", HDR + "2601F7"), (30, "sx", F.op(2).hex())]
    if name == "G_save":
        k, t = SF.proj_keys(300, True)
    elif name == "G_load":
        k, t = SF.proj_keys(300, False)
    elif name == "G_kit":
        k, t = PM.kit_menu_load(300)
    else:
        k, t = [(300 + 400 * i, "press", "SD:300") for i in range(20)], 300 + 400 * 20 + 300
    return [(a + PORT_UP, b, c) for a, b, c in ev + [tuple(x[:3]) + () for x in k]], t + 1500


def gaps(cap, t0_frame=0):
    """-> (the report count, the longest gap between two reports in ms with where it began (frame), the sorted top 3)"""
    fr = [f for f, m in cap.msgs if len(m) > 7 and m[4] == 0x2D and m[5] == 1 and m[6] == 0x6E and f >= t0_frame]
    g = sorted(((b - a) / 48.0, a) for a, b in zip(fr, fr[1:]))
    return len(fr), g[-1] if g else (0, 0), g[-3:]


def write_scene(cap, name, sc, outdir, dac):
    a = cap.ob
    f = (a[:, 2:12].astype(np.float32) / 2 ** 31).astype("<f4")
    f.tofile(os.path.join(outdir, name + ".f32"))
    reps = [(fr, m) for fr, m in cap.msgs if len(m) > 7 and m[4] == 0x2D and m[5] == 1 and m[6] == 0x6E]
    with open(os.path.join(outdir, name + ".rep"), "w") as fh:
        for fr, m in reps:
            fh.write(f"{fr} {m[7:-1].hex()}\n")
    states = [m for fr, m in cap.msgs if len(m) > 7 and m[4] == 0x2D and m[5] == 1 and m[6] == 0x6D]
    info = dict(scene=name, frames=int(len(a)), reports=len(reps), states=len(states),
                stem_peak=[float(np.abs(f[:, s]).max()) for s in range(8)],
                ret_peak=[float(np.abs(f[:, 8]).max()), float(np.abs(f[:, 9]).max())],
                fx={k: v for k, v in sc["fx"].items()}, sd=sc.get("sd"))
    json.dump(info, open(os.path.join(outdir, name + ".json"), "w"), indent=1)
    if dac and cap.dacw is not None:
        np.save(os.path.join(outdir, name + ".dac.npy"), cap.dacw)
    return info, reps


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dac = "--dac" in sys.argv
    if len(args) < 3:
        sys.exit(__doc__)
    tag, outdir, names = args[0], args[1], args[2:]
    os.makedirs(outdir, exist_ok=True)
    if names == ["all"]:
        names = list(SCENES) + list(GAP_SCENES)
    cap = Cap(tag)
    for name in [n for n in names if n in GAP_SCENES]:
        ev, length = gap_events(name)
        cap.run(name, length, ev, samples=False, extra=["--every", "100M"] if False else ())
        n, (gap, at), top = gaps(cap)
        print(f"  {name}: {n} reports, longest gap {gap:.0f} ms (at frame {at}); top 3 {[round(g) for g, _ in top]}")
        check(f"{name}: reports flowed before and after", n >= 20, n)
    names = [n for n in names if n not in GAP_SCENES]
    for name in names:
        sc = SCENES[name]
        cap.run(name, sc["len"], build(name, sc), dac=dac or name in POLARITY)
        info, reps = write_scene(cap, name, sc, outdir, dac or name in POLARITY)
        pk = max(info["stem_peak"])
        rp = max(info["ret_peak"])
        print(f"  {name}: {info['frames']} frames, {info['reports']} reports, stems peak {20 * np.log10(max(pk, 1e-9)):.1f} dBFS, "
              f"return peak {20 * np.log10(max(rp, 1e-9)):.1f} dBFS")
        check(f"{name}: reports flow (mode 2) and the return is not silent", info["reports"] >= 10 and rp > 1e-6,
              f"{info['reports']} reports, return peak {rp:.2e}")
        check(f"{name}: a stem carries the hits", pk > 1e-3, f"stem peak {pk:.2e}")
    print("ALL CAPTURED" if not FAILS else f"{len(FAILS)} FAIL")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
