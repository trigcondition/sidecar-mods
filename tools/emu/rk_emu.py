#!/usr/bin/env python3
"""Emulator tests of 0031-remote-keys: analoghealth's own client (tools/analogusb.py; tools/rkeys_client.sh's copy,
unmodified) drives the Rytm over the emulator's USB MIDI port, carried over TCP.

    .venv/bin/python tools/emu/rk_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a build with 0031-remote-keys, OS 1.74 (build/Analog-Rytm_MKII_OS1.74_TAG.syx: RUI_DEV=1 tools/build_rui.sh TAG
in tools/ostarget.py's port, build/os/1.74). Needs, from the environment:
  RK_EMU_BIN    an analog-emu `rytm` with --usb-midi-tcp and --din-midi-tcp (analog-emu main after PR #9/#10;
                default ../rytm-emu-public/target/release/rytm beside this repository: `cargo build --release` there)
  ANALOGHEALTH  an analoghealth checkout (default ../analoghealth beside this repository); its tools/ are copied beside
                0031's client/mod.json by tools/rkeys_client.sh (only `watch` reads that file)
  RYTM_TEENSY   for `catch` only: rytm-teensy (sim/remote_ui.py as the Sidecar), with tools/emu/us_base.sh TAG's
                base in RYTM_EMU (it runs in rui_emu.py's dtboot harness); peekloop, uplr, nohold and funcupdn run
                in sq_emu.py's dtboot harness from the same base
  RYTM_EMU      rytm-emu's checkout, for its card sections/led.img (cloned, never written; default ../rytm-emu
                beside this repository; build/suites/run.sh sets it)
The runs are headless and follow the wall clock (SPEED 100%): each test boots from one snapshot taken after a cold
boot of TAG (its startup dialogs answered), presses panel keys at fixed times (`--press`) and runs client steps
at fixed times from the moment the USB MIDI port takes a connection. Screens are compared on the LCD only.
Firmware-derived files stay in this run's temporary folder (TMPDIR) and RYTM_OUT_ROOT (or build/emu)/TAG.
"""
import glob
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
import tempfile
import threading
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIBLINGS = os.path.dirname(ROOT)   # the defaults below are sibling checkouts, as RYTM_EMU's
EMU_BIN = os.environ.get("RK_EMU_BIN", os.path.join(SIBLINGS, "rytm-emu-public", "target", "release", "rytm"))
AH = os.environ.get("ANALOGHEALTH", os.path.join(SIBLINGS, "analoghealth"))
EMU = os.environ.get("RYTM_EMU", os.path.join(os.path.dirname(ROOT), "rytm-emu"))   # default: a sibling checkout
PY = sys.executable
FAILS = []

# rytm --press codes (analog-emu src/panel.rs key_name): the Digitakt-shaped codes it maps to Rytm keys
K = {"FUNC": 1, "TRK": 2, "GLOBAL": 6, "PLAY": 10, "STOP": 11, "YES": 12, "NO": 13, "UP": 14, "DOWN": 15,
     "LEFT": 16, "RIGHT": 17, "FLTR": 21, "T16": 39}
# REMOTE KEYS is ON from power-on in a dev build (Phase 2, the decision). ENABLE: the panel walk to SETTINGS >
# REMOTE KEYS (the 9th row, after SYSTEM [measured, first remote-keys build]) and out again, leaving it ticked and the menu's cursor on
# its row (the screens below were made with it); it ends by 11.5 s. TOGGLE: the same walk with YES on the row, which
# unticks it. Client steps start at 13 s or later.
ENABLE = [("GLOBAL", 1)] + [("DOWN", 2 + i) for i in range(8)] + [("NO", 11.5)]
TOGGLE = [("GLOBAL", 1)] + [("DOWN", 2 + i) for i in range(8)] + [("YES", 10.5), ("NO", 11.5)]
KEY_STATE = 0x418d1340          # re/symbols.toml panel_key_state


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail else ""), flush=True)
    if not ok:
        FAILS.append(name)


def png_rgb(path):
    """-> (w, h, rows of RGB bytes) of an 8-bit RGB/RGBA PNG (the emulator's screenshots)."""
    data = open(path, "rb").read()
    at, idat, w = 8, b"", 0
    while at < len(data):
        n, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack_from(">IIBB", body)
            if depth != 8 or ctype not in (2, 6):
                raise ValueError(f"{path}: PNG type {ctype}/{depth}")
            bpp = 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat += body
        at += 12 + n
    raw, rows, prev, stride = zlib.decompress(idat), [], bytearray(w * bpp), w * bpp
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b, c = prev[i], prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line[j] for j in range(stride) if bpp == 3 or j % 4 != 3))
        prev = line
    return w, h, rows


def lcd(path):
    """The screen's pixels in the emulator's window drawing (its LCD at 557..810 x 104..232)."""
    _w, _h, rows = png_rgb(path)
    return b"".join(r[557 * 3:810 * 3] for r in rows[104:232])


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Emu:
    def __init__(self, tag):
        self.tag = tag
        self.syx = (glob.glob(os.path.join(ROOT, "build", f"Analog-Rytm_MKII_OS*_{tag}.syx")) or [f"no .syx for {tag}"])[0]
        self.out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"), tag)
        os.makedirs(self.out, exist_ok=True)
        self.tmp = tempfile.mkdtemp(prefix="rk_")
        self.client_dir = os.path.join(self.tmp, "client")
        subprocess.run([os.path.join(ROOT, "tools", "rkeys_client.sh"), AH, self.client_dir], check=True,
                       capture_output=True)
        sys.path.insert(0, os.path.join(self.client_dir, "tools"))
        self.card = os.path.join(self.tmp, "base.img")
        subprocess.run(["cp", "-c", os.path.join(EMU, "sections", "led.img"), self.card], check=True)
        self.snap = os.path.join(self.tmp, "base.snap")
        # the cold boot: YES, then NO to the dialogs and the calibration popup, the state saved at 28 s
        p = subprocess.Popen([EMU_BIN, self.syx, "--card", self.card, "--snapshot", self.snap, "--headless",
                              "--no-audio", "--stdin-commands", "--after", "60", "--press", "12@14",
                              *[x for t in (16, 18, 20, 23) for x in ("--press", f"13@{t}")]],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             cwd=self.tmp, text=True)
        time.sleep(28)
        p.stdin.write("save\n")
        p.stdin.flush()
        time.sleep(3)
        p.stdin.write("quit\n")
        p.stdin.close()
        p.wait(60)
        if not os.path.exists(self.snap):
            raise SystemExit("rk_emu: the cold boot saved no snapshot")

    def run(self, name, length, presses=(), steps=None, din=False, card_from=None, cold=False, power_off=False):
        """One run of `length` s from the base snapshot on a clone of its card. presses: [(KEY, s[, hold s])]
        on the panel, from the emulator's start; steps(e): the client side, in a thread, its times (e.at) on the
        emulator's clock (self.t0, from its status lines). card_from: clone that card instead (a path); cold: boot
        from reset, no snapshot; power_off: switch the Rytm off at the end (it saves its state to the card, which
        is kept as self.tmp/NAME.img). -> the end screenshot's path."""
        card, snap = os.path.join(self.tmp, f"{name}.img"), os.path.join(self.tmp, f"{name}.snap")
        if os.path.exists(card):
            os.remove(card)
        subprocess.run(["cp", "-c", card_from or self.card, card], check=True)
        if not cold:
            shutil.copy(self.snap, snap)
        self.port, self.din = free_port(), free_port() if din else None
        png = os.path.join(self.out, f"rk_{name}.png")
        cmd = [EMU_BIN, self.syx, "--card", card, *([] if cold else ["--snapshot", snap]), "--headless",
               "--no-audio", "--after", str(length), "--usb-midi-tcp", f"127.0.0.1:{self.port}", "--screenshot", png]
        if power_off:
            cmd += ["--power-off"]
        if din:
            cmd += ["--din-midi-tcp", f"127.0.0.1:{self.din}"]
        for pr in presses:
            cmd += ["--press", f"{K[pr[0]]}@{pr[1]}" + (f":{pr[2]}" if len(pr) > 2 else "")]
        log = open(os.path.join(self.out, f"rk_{name}.emu.txt"), "w")
        proc = subprocess.Popen(cmd, cwd=self.tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.t0 = None

        def pump():
            # the emulator's status line, once a wall second from its own start ("  3.0 s  ANALOG RYTM ..."):
            # the first one dates its start, which its --press times count from
            for line in proc.stdout:
                log.write(line)
                m = re.match(r"\s*([0-9.]+) s ", line)
                if m and self.t0 is None:
                    self.t0 = time.monotonic() - float(m.group(1))
        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        t_start = time.monotonic()
        while time.monotonic() - t_start < 20 and self.t0 is None:
            time.sleep(0.02)
        while self.t0 is not None and time.monotonic() - t_start < 20:
            try:                                 # and its USB MIDI port takes connections
                socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.05)
        err = []
        if steps and self.t0 is not None:
            def body():
                try:
                    steps(self)
                except Exception as ex:          # a step's own checks report; this is a crash
                    err.append(repr(ex))
            th = threading.Thread(target=body, daemon=True)
            th.start()
            th.join(length + 10)
        proc.wait(length + 30)
        reader.join(5)
        log.close()
        if not power_off:
            os.remove(card)
        if not cold:
            os.remove(snap)
        check(f"{name}: the emulator ran, its USB MIDI port took a connection, the steps ran through",
              self.t0 is not None and proc.returncode == 0 and not err, "; ".join(err) or f"rc {proc.returncode}")
        return png

    def at(self, t):
        """Wait until t s after the run's start."""
        d = self.t0 + t - time.monotonic()
        if d > 0:
            time.sleep(d)

    def client(self, *args):
        """analoghealth's analogusb.py ARGS against this run's USB MIDI port -> (rc, output)."""
        r = subprocess.run([PY, os.path.join(self.client_dir, "tools", "analogusb.py"), "--port",
                            f"tcp:127.0.0.1:{self.port}", *args], capture_output=True, text=True, timeout=60)
        return r.returncode, (r.stdout + r.stderr).strip()

    def port_open(self):
        import midisock
        return midisock.Port(f"tcp:127.0.0.1:{self.port}")


def held(e, name, port=None):
    """Is panel key NAME down in the OS's button state (PEEK, as `watch` reads it)? On `port`, or on a connection
    of its own (the emulator serves one client at a time, the newest: a session's port is passed in)."""
    import analogusb
    own = port is None
    port = e.port_open() if own else port
    try:
        return name in analogusb.PanelWatch(analogusb.Diag(port)).held()
    finally:
        if own:
            port.close()


def raw(e, cmd, payload=b"", seq=0x4321):
    """One request on the channel -> the reply's (status, payload), or None when nothing came back in 1 s."""
    import analogusb
    port = e.port_open()
    try:
        port.send(analogusb.request(seq, cmd, payload))
        for m in port.receive(1.0, until=lambda ms: any(analogusb.parse(x) for x in ms)):
            r = analogusb.parse(m)
            if r and r["seq"] == seq:
                return r["status"], r["payload"]
        return None
    finally:
        port.close()


def t_diag(e):
    """Diagnostics with REMOTE KEYS unticked (TOGGLE): HELLO and STATS answer; PEEK, key and pad commands are
    refused as 'remote keys are off' (status 6); unknown commands get status 2; DIN gets no answer. STATS has no
    figures since Phase 2 (its measurement, the context-switch hook and the heap walk are gone): only its flags, 0x10
    DEV BUILD, not valid."""
    got = {}

    def steps(e):
        e.at(13)
        got["cfw"] = e.client("cfw")
        got["stats"] = e.client("stats", "2")
        got["stats_raw"] = raw(e, 0x02)
        got["peek"] = e.client("peek", "0x418d1340", "16")
        got["keys"] = e.client("keys", "GLOBAL")
        got["pad"] = e.client("pad", "BD")
        got["peek_io"] = raw(e, 0x03, struct.pack(">IH", 0xFC07000C, 4))
        got["peek_big"] = raw(e, 0x03, struct.pack(">IH", 0x40000000, 1025))
        got["unknown"] = raw(e, 0x07)
        got["caps"] = raw(e, 0x10)
        got["padcaps"] = raw(e, 0x18)
        # DIN: the same HELLO on the DIN input, nothing back on either port
        import analogusb
        usb = e.port_open()
        d = socket.create_connection(("127.0.0.1", e.din), timeout=2)
        d.sendall(analogusb.request(0x77, 0x01))
        d.settimeout(1.5)
        back = b""
        try:
            back = d.recv(4096)
        except socket.timeout:
            pass
        got["din"] = (back, usb.receive(0.5))
        d.close()
        usb.close()
    e.run("diag", 27, TOGGLE, steps=steps, din=True)
    rc, out = got.get("cfw", (1, ""))
    check("diag: cfw answers with 0031's name and OS 1.74", rc == 0 and "remote-keys" in out and "OS 1.74" in out, out)
    check("diag: HELLO's name says DEV BUILD (a dev build never passes as a release)",
          rc == 0 and "DEV BUILD" in out, out)
    check("diag: HELLO's name says STATS has no figures (the client prints STATS' zeros as readings and reads "
          "no flag, so `cfw` says it)", rc == 0 and "STATS: no figures" in out, out)
    rc, out = got.get("stats", (1, ""))
    import analogusb
    st = got.get("stats_raw")
    check("diag: STATS' flags are 0x10 DEV BUILD alone (CAPABILITIES cannot say it: the client takes exactly 28 B; "
          "no valid bit: no figures since Phase 2)",
          st is not None and st[0] == 0 and analogusb.decode_stats(st[1])["flags"] == 0x10,
          str(st and analogusb.decode_stats(st[1])["flags"]))
    check("diag: the client's `stats 2` returns (its seconds field moves: STATS replies counted, no clock left)",
          rc == 0, out[-120:])
    check("diag: STATS' figures all zero past header and count (no render, idle, heap or sample figures)",
          st is not None and st[0] == 0 and len(st[1]) == 96 and any(st[1][4:8]) and not any(st[1][8:]),
          str(st)[:120])
    rc, out = got.get("peek", (1, ""))
    check("diag: peek refused while REMOTE KEYS is off (status 6)", rc != 0 and "remote keys are off" in out,
          out.splitlines()[-1] if out else "")
    rc, out = got.get("keys", (0, ""))
    check("diag: keys GLOBAL refused while REMOTE KEYS is off (unticked)",
          rc != 0 and "remote keys are off" in out, out.splitlines()[-1] if out else "")
    rc, out = got.get("pad", (0, ""))
    check("diag: pad BD refused while off", rc != 0 and "remote keys are off" in out,
          out.splitlines()[-1] if out else "")
    check("diag: PEEK while off: status 6 before any range check", got.get("peek_io") == (6, b"") and
          got.get("peek_big") == (6, b""), f"{got.get('peek_io')} {got.get('peek_big')}")
    check("diag: an unknown command answered status 2", got.get("unknown") == (2, b""), str(got.get("unknown")))
    check("diag: CAPABILITIES while off: status 6, no payload", got.get("caps") == (6, b""), str(got.get("caps")))
    pc = got.get("padcaps")
    check("diag: PAD CAPS answers (revision 2, 12 pads, threshold 10, remote keys off)",
          pc is not None and pc[0] == 0 and pc[1][:4] == b"\x00\x02\x0c\x30" and pc[1][8] == 10 and pc[1][9] == 0,
          str(pc))
    din = got.get("din", (b"\x20\x3c\x7d", []))
    check("diag: a HELLO on DIN is not answered (USB only)",
          not any(b"\x7d\x00" in bytes(m) for m in din[1]) and b"\x20\x3c\x7d" not in din[0], repr(din)[:200])


def t_settings(e):
    """REMOTE KEYS ticked on the panel; then the remote NO, GLOBAL, UP, UP leave the same screen as the same
    keys on the panel (a SETTINGS menu, the cursor two rows above REMOTE KEYS)."""
    got = {}

    def steps(e):
        e.at(13)
        got["caps"] = raw(e, 0x10)
        got["keys"] = e.client("keys", "GLOBAL,UP,UP")
    a = e.run("settings_remote", 17, ENABLE, steps)
    b = e.run("settings_panel", 17, ENABLE + [("GLOBAL", 13), ("UP", 14), ("UP", 15)])
    caps = got.get("caps")
    ok = caps is not None and caps[0] == 0 and len(caps[1]) == 28
    rev, prod, maj, mnr = struct.unpack_from(">HBBB", caps[1]) if ok else (0, 0, 0, 0)
    bits = bin(int.from_bytes(caps[1][5:21], "big")).count("1") if ok else 0
    check("settings: CAPABILITIES once ticked - revision 5, product 3, OS 1.74, 78 keys, 9 encoders",
          ok and (rev, prod, maj, mnr) == (5, 3, 1, 74) and bits == 78 and caps[1][27] == 9,
          f"rev {rev} product {prod} OS {maj}.{mnr} keys {bits}")
    rc, out = got.get("keys", (1, ""))
    check("settings: keys 'GLOBAL,UP,UP' completed", rc == 0 and "completed" in out, out)
    check("settings: the same screen as GLOBAL, UP, UP on the panel", lcd(a) == lcd(b), f"{a} vs {b}")
    check("settings: and not the main screen (the menu is open)", lcd(a) != lcd(e.run("settings_none", 17, ENABLE)))


def t_funcplay(e):
    """keys 'FUNC(PLAY)' (FUNC held, PLAY tapped, FUNC let go) - the same screen as the panel's FUNC + PLAY, and
    no key left down."""
    got = {}

    def steps(e):
        e.at(13)
        got["keys"] = e.client("keys", "FUNC(PLAY)")
        e.at(15)
        got["held"] = held(e, "FUNC") or held(e, "PLAY")
    a = e.run("funcplay_remote", 18, ENABLE, steps)
    b = e.run("funcplay_panel", 18, ENABLE + [("FUNC", 13, 0.6), ("PLAY", 13.2)])
    rc, out = got.get("keys", (1, ""))
    check("funcplay: keys 'FUNC(PLAY)' completed", rc == 0 and "completed" in out, out)
    check("funcplay: FUNC and PLAY are up afterwards", got.get("held") is False, str(got.get("held")))
    check("funcplay: the same screen as FUNC + PLAY on the panel", lcd(a) == lcd(b), f"{a} vs {b}")


def t_turn(e):
    """FLTR, then turn E -60 --step 4 (analoghealth's hardware check): FRQ moves, so the FILTER page differs from
    the FLTR-only run's."""
    got = {}

    def steps(e, turn):
        e.at(13)
        got["fltr"] = e.client("keys", "FLTR")
        if turn:
            got["turn"] = e.client("turn", "E", "-60", "--step", "4")
    a = e.run("turn_fltr", 17, ENABLE, lambda e: steps(e, False))
    b = e.run("turn_e", 17, ENABLE, lambda e: steps(e, True))
    rc, out = got.get("turn", (1, ""))
    check("turn: turn E -60 --step 4 completed", rc == 0 and "turn completed" in out, out)
    check("turn: the FILTER page changed (FRQ moved)", lcd(a) != lcd(b), f"{a} vs {b}")
    got.clear()
    c = e.run("turn_back", 18, ENABLE, lambda e: (steps(e, True), got.update(back=e.client("turn", "E", "60",
                                                                                              "--step", "4"))))
    rc, out = got.get("back", (1, ""))
    check("turn: turn E +60 --step 4 back completed and the page is FLTR's again", rc == 0 and lcd(c) == lcd(a),
          out)


def t_pad(e):
    """pad BD --vel 100 and pad SD --vel 64 with pressure: the Rytm plays them as panel hits - note on with that
    velocity and poly aftertouch of pressure / 2 on its MIDI out (DIN here)."""
    got = {}

    def steps(e):
        d = socket.create_connection(("127.0.0.1", e.din), timeout=2)
        d.settimeout(0.2)
        buf = bytearray()
        e.at(13)
        got["bd"] = e.client("pad", "BD", "--vel", "100")
        got["sd"] = e.client("pad", "SD", "--vel", "64", "--hold", "300", "--pressure", "40,90,160", "--every", "50")
        end = time.monotonic() + 1
        while time.monotonic() < end:
            try:
                buf += d.recv(4096)
            except socket.timeout:
                pass
        d.close()
        got["din"] = bytes(buf)
    e.run("pad", 20, ENABLE, steps, din=True)
    rc, out = got.get("bd", (1, ""))
    check("pad: pad BD --vel 100 struck", rc == 0 and "velocity 100" in out, out)
    rc, out = got.get("sd", (1, ""))
    check("pad: pad SD --vel 64 with pressure struck", rc == 0 and "velocity 64" in out, out)
    din = got.get("din", b"")
    check("pad: BD's note at velocity 100 on MIDI out", bytes([0x9d, 0x00, 0x64]) in din, din.hex(" "))
    check("pad: SD's note at 64, aftertouch 20 45 80, note off",
          bytes.fromhex("9d0140ad0114ad012dad01508d0100") in din, din.hex(" "))


def t_watch(e):
    """FUNC held on the panel: `watch` sees it, `keys 'FUNC(PLAY)'` is refused as a physical overlap (physical
    keys win), and once FUNC is up the same command completes."""
    got = {}

    def steps(e):
        e.at(13)
        got["watch"] = e.client("watch", "2.5")
        got["overlap"] = e.client("keys", "FUNC(PLAY)")
        e.at(18.5)
        got["after"] = e.client("keys", "FUNC(PLAY)")
    e.run("watch", 21, ENABLE + [("FUNC", 14, 3)], steps)
    rc, out = got.get("watch", (1, ""))
    check("watch: sees FUNC go down (78 keys located through the client's mod.json, from re/symbols.toml)",
          rc == 0 and "watching 78 keys" in out and "FUNC down" in out, out.replace("\n", " | "))
    rc, out = got.get("overlap", (0, ""))
    check("watch: a remote FUNC while the panel holds it is refused (physical overlap)",
          rc != 0 and "physical overlap" in out, out.splitlines()[-1] if out else "")
    rc, out = got.get("after", (1, ""))
    check("watch: after the panel lets go, keys 'FUNC(PLAY)' completes", rc == 0 and "completed" in out, out)


def t_lease(e):
    """The safety lease: a remote FUNC pressed for 500 ms is let go by the firmware on its own; one pressed for
    2000 ms by a host that then vanishes (its port closed, no cancel) is up 2.5 s later."""
    got = {}

    def steps(e):
        import analogusb
        e.at(13)
        port = e.port_open()
        keys = analogusb.RemoteKeys(analogusb.Diag(port))
        keys.press("FUNC", 500)
        got["down"] = held(e, "FUNC", port)
        time.sleep(1.0)
        got["expired"] = held(e, "FUNC", port)
        got["state"] = keys.status(0)["state"]
        port.close()
        e.at(16)
        port = e.port_open()
        keys = analogusb.RemoteKeys(analogusb.Diag(port))
        keys.press("FUNC", 2000)
        got["down2"] = held(e, "FUNC", port)
        port.close()                            # the host vanishes: no release, no cancel
        time.sleep(2.5)
        got["gone"] = held(e, "FUNC")
    e.run("lease", 22, ENABLE, steps)
    check("lease: a remote PRESS of FUNC holds it (the OS's key state)", got.get("down") is True, str(got.get("down")))
    check("lease: 0.5 s lease: up again 1 s later, the session expired",
          got.get("expired") is False and got.get("state") == "expired", f"{got.get('expired')} {got.get('state')}")
    check("lease: a host that vanishes holding FUNC: FUNC is up 2.5 s later",
          got.get("down2") is True and got.get("gone") is False, f"{got.get('down2')} {got.get('gone')}")


def t_survive(e):
    """A panel press of a key the computer holds survives the computer's release: FUNC stays down until the
    panel lets go."""
    got = {}

    def steps(e):
        import analogusb
        e.at(13)
        port = e.port_open()
        keys = analogusb.RemoteKeys(analogusb.Diag(port))
        keys.press("FUNC", 2000)
        e.at(14.5)                              # the panel's FUNC went down at 14
        keys.release("FUNC")
        got["after_release"] = held(e, "FUNC", port)
        keys.cancel()
        port.close()
        e.at(16.5)                              # the panel's FUNC came up at 16
        got["after_panel"] = held(e, "FUNC")
    e.run("survive", 19, ENABLE + [("FUNC", 14, 2)], steps)
    check("survive: the remote release leaves the panel's FUNC down", got.get("after_release") is True,
          str(got.get("after_release")))
    check("survive: FUNC up once the panel lets go", got.get("after_panel") is False, str(got.get("after_panel")))


def t_off(e):
    """Unticking REMOTE KEYS lets go of what the computer holds: a remote trig 16 held on a 2 s lease; the panel's
    YES on the REMOTE KEYS row unticks it (CAPABILITIES refused), a second YES ticks it again, and trig 16 is
    already up, well before its lease would have ended. (PEEK answers only while ticked, so the key state is read
    after the second YES.)"""
    got = {}

    def steps(e):
        import analogusb
        e.at(13)
        got["open"] = e.client("keys", "GLOBAL")        # the menu reopens on REMOTE KEYS (the row last used)
        port = e.port_open()
        keys = analogusb.RemoteKeys(analogusb.Diag(port))
        keys.press("16", 2000)
        got["pressed_at"] = time.monotonic() - e.t0
        got["down"] = held(e, "16", port)
        port.close()
        e.at(14.4)                                       # the panel's YES (off) at 14.0
        got["caps"] = raw(e, 0x10)
        e.at(15.0)                                       # the panel's YES (on again) at 14.7
        got["up"] = held(e, "16")
        got["up_at"] = time.monotonic() - e.t0
    png = e.run("off", 18, ENABLE + [("YES", 14.0), ("YES", 14.7)], steps)
    check("off: the remote trig 16 was down", got.get("down") is True, str(got.get("down")))
    check("off: CAPABILITIES refused while unticked (status 6)", got.get("caps") == (6, b""), str(got.get("caps")))
    pa, ua = got.get("pressed_at"), got.get("up_at")
    check("off: trig 16 up after the untick, before its 2 s lease ran out", got.get("up") is False and
          pa is not None and ua is not None and ua - pa < 1.9, f"{got.get('up')} pressed {pa} read {ua}")
    check("off: the row shows ticked again, as after ENABLE",
          lcd(png) == lcd(e.run("off_ref", 18, ENABLE + [("GLOBAL", 13.2)])))



class DinLog:
    """The DIN MIDI out, timestamped on the run's clock, read in a thread: [(t, bytes)] chunks."""

    def __init__(self, e):
        self.e, self.got, self.stop = e, [], False
        self.s = socket.create_connection(("127.0.0.1", e.din), timeout=2)
        self.s.settimeout(0.05)
        self.th = threading.Thread(target=self.loop, daemon=True)
        self.th.start()

    def loop(self):
        while not self.stop:
            try:
                d = self.s.recv(4096)
                if not d:
                    return
                self.got.append((time.monotonic() - self.e.t0, d))
            except socket.timeout:
                pass
            except OSError:
                return

    def close(self):
        self.stop = True
        self.th.join(1)
        self.s.close()

    def when(self, pattern):
        """The run time at which `pattern` (bytes) had fully arrived, or None."""
        buf = b""
        for t, d in self.got:
            buf += d
            if pattern in buf:
                return t
        return None


def t_malformed(e):
    """Malformed requests with REMOTE KEYS ticked: no F7, unused header bits set (non-canonical packing), a key
    command one byte short, a truncated packed group, a command byte with its high bit set, a 2000-byte body.
    Each is refused or ignored, and HELLO answers afterwards."""
    import analogusb
    got = {}
    hdr = analogusb.HEADER

    def ask(port, sx, seq):
        port.send(sx)
        for m in port.receive(1.0, until=lambda ms: any(analogusb.parse(x) for x in ms)):
            r = analogusb.parse(m)
            if r and r["seq"] == seq:
                return r["status"], r["payload"]
        return None

    def steps(e):
        e.at(13)
        port = e.port_open()
        try:
            good = analogusb.request(0x101, 0x01)
            got["nof7"] = ask(port, good[:-1], 0x101)
            body = bytearray(analogusb.pack7(struct.pack(">HB", 0x102, 0x10)))
            body[0] |= 0x01                                       # an unused header bit of a 3-byte group
            got["noncanon"] = ask(port, hdr + bytes(body) + b"\xf7", 0x102)
            short = struct.pack(">HBIIBBH", 0x103, 0x12, 1, 1, 3, 30, 100)[:-1]   # ACTION, 14 bytes
            got["short"] = ask(port, hdr + analogusb.pack7(short) + b"\xf7", 0x103)
            trunc = analogusb.pack7(struct.pack(">HBI", 0x104, 0x11, 0x1234))[:-1]  # OPEN, its group cut
            got["trunc"] = ask(port, hdr + trunc + b"\xf7", 0x104)
            got["highcmd"] = ask(port, analogusb.request(0x105, 0x90), 0x105)
            got["long"] = ask(port, analogusb.request(0x106, 0x01, bytes(1990)), 0x106)
            got["hello"] = ask(port, analogusb.request(0x107, 0x01), 0x107)
        finally:
            port.close()
    e.run("malformed", 17, ENABLE, steps)
    check("malformed: a request without F7 is not answered", got.get("nof7") is None, str(got.get("nof7")))
    check("malformed: non-canonical packing (an unused header bit) refused, status 1",
          got.get("noncanon") == (1, b""), str(got.get("noncanon")))
    check("malformed: an ACTION one byte short refused, status 1", got.get("short") == (1, b""), str(got.get("short")))
    check("malformed: a truncated packed group refused, status 1", got.get("trunc") == (1, b""), str(got.get("trunc")))
    check("malformed: command 0x90 (high bit) answered as unknown, status 2", got.get("highcmd") == (2, b""),
          str(got.get("highcmd")))
    lg = got.get("long")
    check("malformed: a HELLO with a 1990-byte body: answered within its bounds (status 0)",
          lg is not None and lg[0] == 0 and b"remote-keys" in lg[1], str(lg)[:80])
    h = got.get("hello")
    check("malformed: HELLO answers afterwards", h is not None and h[0] == 0 and b"OS 1.74" in h[1], str(h)[:80])


def t_peekrange(e):
    """PEEK's limits, REMOTE KEYS ticked: DDR 0x40000000..0x48000000 and the SRAM 0x80000000..0x80010000, end
    included, 1..1024 bytes; everything else refused (status 1)."""
    cases = [((0x47FFFFFE, 2), 0), ((0x47FFFFFF, 2), 1), ((0x40000000, 1), 0), ((0x3FFFFFFF, 2), 1),
             ((0x8000FFFE, 2), 0), ((0x8000FFFF, 2), 1), ((0xFFFFFFFF, 1024), 1), ((0x40000000, 0), 1),
             ((0x40000000, 1024), 0), ((0x40000000, 1025), 1), ((0xFC07000C, 4), 1), ((0x7FFFFFFE, 4), 1)]
    got = {}

    def steps(e):
        e.at(13)
        for (a, n), _want in cases:
            got[(a, n)] = raw(e, 0x03, struct.pack(">IH", a, n))
    e.run("peekrange", 18, ENABLE, steps)
    for (a, n), want in cases:
        r = got.get((a, n))
        ok = r is not None and r[0] == want and (want != 0 or (len(r[1]) == 4 + n and
                                                                struct.unpack(">I", r[1][:4])[0] == a))
        check(f"peekrange: 0x{a:08x} + {n}: {'answered' if want == 0 else 'refused'}", ok,
              str(r)[:60] if r is None or r[0] else f"status 0, {len(r[1])} B")


def t_catch(e):
    """A remote key under 0026's catch mask goes where a panel key goes. This one runs in rui_emu's harness (dtboot
    from tools/emu/us_base.sh TAG's base, a simulated USB host, rytm-teensy's sim/remote_ui.py as the Sidecar over
    the Overbridge link): REMOTE KEYS ticked on the panel, the page opened by TRK + YES with the navigation keys in
    its mask, then OPEN and a TAP of DOWN as the analoghealth client sends them (USB MIDI in): the Sidecar gets DOWN
    down and up as 31 key reports, exactly as for a panel DOWN (the same run with the panel's DOWN). (The
    session would report the tap completed though 0026 took it, not the OS: design.md section 5.) REMOTE KEYS is on from
    power-on (the walk no longer presses YES on its row)."""
    import analogusb
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import rui_emu as R
    if not os.path.exists(os.path.join(R.EMU, f"sections/us_{e.tag}.snap")):
        check(f"catch: needs tools/emu/us_base.sh {e.tag}'s base in RYTM_EMU", False)
        return
    r_e = R.Emu(e.tag)
    # dtboot holds a key 150 ms: 200 ms apart, so no two overlap; 12 DOWNs reach the last row from anywhere
    walk = [(100, "press", "GLOBAL")] + [(400 + 200 * i, "press", "DOWN") for i in range(12)] + \
        [(3200, "press", "NO"), (3600, "press", "TRK", 300), (3700, "press", "YES")]
    sx = [analogusb.request(0x201, 0x11, struct.pack(">I", 0x5eed)),
          analogusb.request(0x202, 0x12, struct.pack(">IIBBH", 0x5eed, 1, 3, 33, 100))]
    usb = [x for t, m in zip((4300, 4400), sx) for x in ("--usb-midi", f"{m.hex()}@{r_e.at(t)}")]
    nav = ["--mask", "k=LEFT,RIGHT,UP,DOWN,YES,NO,PAGE"]
    a = r_e.run("rk-catch-remote", 5200, walk, script=nav, extra=usb)
    b = r_e.run("rk-catch-panel", 5200, walk + [(4400, "press", "DOWN")], script=nav)
    ka = [(x["key"], x["down"]) for x in R.evs(a, "key")]
    kb = [(x["key"], x["down"]) for x in R.evs(b, "key")]
    check("catch: the page opened (TRK + YES, a 30 on)", any(m["on"] for m in R.evs(a, "mode")), str(R.evs(a, "mode")))
    check("catch: the remote DOWN reached the Sidecar as key 0x43 down and up", (0x43, 1) in ka and (0x43, 0) in ka,
          str(ka))
    check("catch: the same key reports as the panel's DOWN", ka == kb, f"remote {ka} panel {kb}")
    check("catch: the Rytm stayed up (no fault: dtboot clean above)", a["rc"] == 0)

def t_reboot(e):
    """ON after a reboot (the dev default): REMOTE KEYS unticked, the Rytm switched off (its state saved to the card)
    and booted again from reset on that card: CAPABILITIES answers (ticked again), HELLO answers."""
    got = {}
    e.run("reboot_on", 13, TOGGLE, power_off=True)
    card = os.path.join(e.tmp, "reboot_on.img")

    def steps(e):
        e.at(27)
        got["caps"] = raw(e, 0x10)
        got["hello"] = raw(e, 0x01)
    e.run("reboot_cold", 30, [("YES", 14)] + [("NO", t) for t in (16, 18, 20, 23)], steps, card_from=card,
          cold=True)
    os.remove(card)
    c = got.get("caps")
    check("reboot: CAPABILITIES answers after the power cycle (REMOTE KEYS on again: the dev default)",
          c is not None and c[0] == 0 and len(c[1]) == 28, str(c)[:60])
    h = got.get("hello")
    check("reboot: HELLO answers", h is not None and h[0] == 0, str(h)[:60])


def t_leftright(e):
    """The row's LEFT / RIGHT: on the REMOTE KEYS row (ticked from power-on) LEFT unticks it (status 6), RIGHT ticks
    it again (CAPABILITIES answers)."""
    got = {}

    def steps(e):
        e.at(11.5)
        got["left"] = raw(e, 0x10)
        e.at(14)
        got["right"] = raw(e, 0x10)
    walk = [("GLOBAL", 1)] + [("DOWN", 2 + i) for i in range(8)]
    e.run("leftright", 16, walk + [("LEFT", 10.5), ("RIGHT", 13)], steps)
    r = got.get("right")
    check("leftright: RIGHT ticks REMOTE KEYS", r is not None and r[0] == 0 and len(r[1]) == 28, str(r)[:40])
    check("leftright: LEFT unticks it", got.get("left") == (6, b""), str(got.get("left")))


def t_untickturn(e):
    """Unticking during a TURN: a remote turn of encoder A, 30 counts one a tick (1.5 s), is cut short by the
    panel's YES on the REMOTE KEYS row; the client is refused (remote keys are off), CAPABILITIES too."""
    got = {}

    def steps(e):
        e.at(13)
        got["open"] = e.client("keys", "GLOBAL")
        e.at(14.5)
        got["turn"] = e.client("turn", "A", "30")
        got["caps"] = raw(e, 0x10)
    e.run("untickturn", 19, ENABLE + [("YES", 15.2)], steps)
    rc, out = got.get("turn", (0, ""))
    check("untickturn: the turn did not complete: refused once REMOTE KEYS is off", rc != 0 and
          "remote keys are off" in out, out.splitlines()[-1] if out else "")
    check("untickturn: CAPABILITIES refused (status 6)", got.get("caps") == (6, b""), str(got.get("caps")))


def t_untickpad(e):
    """Unticking during a pad script: BD struck and held 3 s; the panel's YES on the REMOTE KEYS row 0.6 s in lets
    go of it at once (BD's note off on MIDI out well before the script's 3 s)."""
    got = {}

    def steps(e):
        e.at(13)
        got["open"] = e.client("keys", "GLOBAL")
        log = DinLog(e)
        e.at(14)
        got["pad"] = e.client("pad", "BD", "--vel", "100", "--hold", "3000")
        e.at(18)
        log.close()
        got["on"], got["off"] = log.when(bytes([0x9d, 0x00, 0x64])), log.when(bytes([0x8d, 0x00, 0x00]))
    e.run("untickpad", 20, ENABLE + [("YES", 14.8)], steps, din=True)
    on, off = got.get("on"), got.get("off")
    check("untickpad: BD struck", on is not None, str(on))
    check("untickpad: BD let go within 0.5 s of the untick, not after its 3 s",
          on is not None and off is not None and off - 14.8 < 0.5 and off - on < 2.0, f"on {on} off {off}")
    rc, out = got.get("pad", (0, ""))
    check("untickpad: the client's pad is refused or cancelled", rc != 0, out.splitlines()[-1] if out else "")


def t_padlease(e):
    """The pad lease (0031, review M2): a live client's 4 s pad plays out (note off after about 4 s); a host that
    vanishes during a 5 s script, with a second one queued behind it (PAD NEXT), leaves nothing down: BD's note off
    comes about 2 s after the host's last word and the queued SD never sounds."""
    import analogusb
    import analogpads as pads
    got = {}

    def steps(e):
        log = DinLog(e)
        e.at(13)
        got["live"] = e.client("pad", "BD", "--vel", "100", "--hold", "4000")
        e.at(19)
        port = e.port_open()
        keys = analogusb.RemoteKeys(analogusb.Diag(port))
        raw_v = pads.raw_for(100, 10)
        got["run"] = keys._pad_op(pads.req_pad_run, pads.hit("CP", raw_v, 5000))
        got["next"] = keys._pad_op(pads.req_pad_next, pads.hit("SD", raw_v, 100), 5500)
        got["gone_at"] = time.monotonic() - e.t0
        port.close()                                      # the host vanishes: no STATUS, no CANCEL
        e.at(27)
        log.close()
        got["log"] = log
    e.run("padlease", 28, ENABLE, steps, din=True)
    log = got.get("log")
    rc, out = got.get("live", (1, ""))
    check("padlease: a live client's 4 s BD completes", rc == 0 and "velocity 100" in out, out)
    if log is None:
        check("padlease: the DIN log", False)
        return
    on, off = log.when(bytes([0x9d, 0x00, 0x64])), log.when(bytes([0x8d, 0x00, 0x00]))
    check("padlease: the live BD held about 4 s (its note off 3.5..4.6 s after its note on)",
          on is not None and off is not None and 3.5 <= off - on <= 4.6, f"on {on} off {off}")
    check("padlease: the vanished host's script and its queued one were accepted",
          got.get("run") == "ok" and got.get("next") == "ok", f"{got.get('run')} {got.get('next')}")
    gone = got.get("gone_at")
    cp_on, cp_off = log.when(bytes([0x9d, 0x03])), log.when(bytes([0x8d, 0x03, 0x00]))
    check("padlease: CP let go 1.8..2.6 s after the host's last word (its script was 5 s)",
          cp_on is not None and cp_off is not None and gone is not None and 1.8 <= cp_off - gone <= 2.6,
          f"gone {gone} on {cp_on} off {cp_off}")
    check("padlease: the queued SD never sounded", log.when(bytes([0x9d, 0x01])) is None,
          b"".join(d for _t, d in log.got).hex(" ")[-90:])


# ---- in sq_emu.py's dtboot harness (DTEMU_STRICT, the simulated USB host, its base from tools/emu/us_base.sh TAG):
# times in M instructions after the base (200 M = 1 s, a UI tick 10 M). REMOTE KEYS is on from power-on (the dev
# default); TICK_WALK is the panel walk the tests were made with (GLOBAL, 12 DOWNs to the last row, NO: done by 680),
# TOGGLE_WALK the same with YES on the REMOTE KEYS row (it unticks it). Then the analoghealth client's requests go in
# as USB MIDI at fixed clocks (analogusb.request, the bytes analogusb.py sends) and the Rytm's USB out is read back:
# 0031's replies and 0026's messages to the Sidecar side by side on one port, as on the unit.
TICK_WALK = [(20, "press", "GLOBAL")] + [(80 + 40 * i, "press", "DOWN") for i in range(12)] + [(640, "press", "NO")]
TOGGLE_WALK = TICK_WALK[:-1] + [(580, "press", "YES"), (640, "press", "NO")]
SESSION = 0x5EED


def sq_harness(e, name):
    """sq_emu (its checks counted here) and its Emu for TAG, or None (a FAIL) without the tag's base."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sq_emu as S
    S.check = check
    if not os.path.exists(os.path.join(S.EMU, f"sections/us_{e.tag}.snap")):
        check(f"{name}: needs tools/emu/us_base.sh {e.tag}'s base in RYTM_EMU", False)
        return None, None
    return S, S.Emu(e.tag)


def key_ev(t, script, seq=0x300):
    """OPEN of SESSION at t, then each (M, action, KEY, ms) of `script` as an ACTION (operation 1, 2, ...): usb events."""
    import analogusb
    import keymap
    ids = keymap.KEYSETS[keymap.RYTM]
    ev = [(t, "usb", analogusb.request(seq, analogusb.OPEN, struct.pack(">I", SESSION)))]
    for i, (at, act, key, ms) in enumerate(script, 1):
        ev.append((at, "usb", analogusb.request(seq + i, analogusb.ACTION,
                                                struct.pack(">IIBBH", SESSION, i, act, ids[key], ms))))
    return ev


def usb_out(S, e, name):
    """The run's USB out, raw."""
    p = os.path.join(e.out, f"sq_{name}.usb")
    return open(p, "rb").read() if os.path.exists(p) else b""


def rk_replies(raw):
    """0031's replies on the USB out: [{'seq', 'cmd', 'status', 'payload'}] (analogusb.parse)."""
    import analogusb
    out, i = [], 0
    while True:
        i = raw.find(analogusb.HEADER, i)
        j = raw.find(b"\xf7", i) if i >= 0 else -1
        if j < 0:
            return out
        r = analogusb.parse(raw[i:j + 1])
        if r:
            out.append(r)
        i = j + 1


def actions_ok(raw, n, seq=0x300):
    """OPEN and the n ACTIONs answered, each status 0 (accepted)."""
    st = {r["seq"]: r["status"] for r in rk_replies(raw)}
    return all(st.get(seq + i) == 0 for i in range(n + 1)), {f"{k:x}": v for k, v in st.items()}


def stuck_state(S, se, snap):
    """Anything still down at the end of a run, in every book: 0026's (S.held_keys), 0031's own (masks, synthetic, held)
    and the OS's (panel_key_state, one byte a group): {name: hex} of what is not zero (review L6)."""
    sy, out = se.syms, dict(S.held_keys(se, snap))
    for what, sym, n in (("0031 masks", "masks", 11), ("0031 synthetic", "synthetic", 11), ("0031 held", "held", 4),
                         ("OS key state", "KEY_STATE", 11)):
        b = se.peek(snap, sy[f"rytm-0031-remote-keys:{sym}"], n)
        if any(b):
            out[what] = b.hex()
    return out


def os_key_bit(se, name):
    """(address of the OS key state's byte, bit mask) of the panel key NAME: the slot of its code in the OS's own key
    table (analogusb.PanelWatch's way), read from the base snapshot."""
    import analogusb
    sy = se.syms
    table, = struct.unpack(">I", se.peek(se.base[0], sy["rytm-0031-remote-keys:KEY_TABLE"], 4))
    codes = struct.unpack(">88I", se.peek(se.base[0], table, 352))
    i = codes.index(analogusb.MAPS[3][name])
    return sy["rytm-0031-remote-keys:KEY_STATE"] + i // 8, 1 << i % 8


def key_downs(r, addr, mask):
    """How often the OS wrote its key state byte at `addr` with `mask` set in the run (dtboot --watch addr): the key
    went down that many times."""
    return len([1 for v in re.findall(r"\[%x\]\.1 <- ([0-9a-f]+)" % addr, r["out"]) if int(v, 16) & mask])


def t_peekloop(e):
    """Review M1 (the 0026 send race): PEEK 1024 B forty times, 125 ms apart, while 0026's link is up and the sequencer
    plays (2E: BD a seq track, PLAY: 0026's POS report 2D 01 09 once a second, its task-level send). Every reply comes
    whole (1187 B on the wire, 9 chunks of the stock sender), the POS reports go out meanwhile, and no SysEx starts
    inside another on the USB out (0026's send waits while the stock sender's SysEx is open: rui.c SQ_SYSEX)."""
    import analogusb
    S, se = sq_harness(e, "peekloop")
    if not se:
        return
    peeks = [(800 + 25 * i, "usb", analogusb.request(0x400 + i, analogusb.PEEK, struct.pack(">IH", 0x40000400, 1024)))
             for i in range(40)]
    ev = TICK_WALK + [(700, "usb", S.mask2e((0,))), (720, "press", "PLAY")] + peeks + [(1900, "press", "STOP")]
    se.run("rk_peekloop", 2000, ev)
    raw = usb_out(S, se, "rk_peekloop")
    rp = {r["seq"]: r for r in rk_replies(raw) if 0x400 <= r["seq"] < 0x428}
    good = [r for r in rp.values() if r["status"] == 0 and len(r["payload"]) == 1028 and
            struct.unpack(">I", r["payload"][:4])[0] == 0x40000400]
    same = len({r["payload"] for r in good}) == 1
    check("peekloop: 40 PEEKs of 1024 B, every one answered whole (status 0, its address, 1024 B, the same bytes)",
          len(good) == 40 and same, f"{len(rp)} answered, {len(good)} whole, same {same}")
    pos = [m for m in re.finditer(rb"\xf0\x7d\x52\x54\x2d\x01\x09[^\xf0\xf7]*\xf7", raw)]
    check("peekloop: 0026's POS reports (2D 01 09) went out meanwhile, about one a second", len(pos) >= 4, len(pos))
    inside, start = [], None
    for i, b in enumerate(raw):
        if b == 0xF0:
            if start is not None:
                inside.append(start)
            start = i
        elif b == 0xF7:
            start = None
    check("peekloop: no SysEx began inside another on the USB out (nothing cut)", not inside,
          [raw[x:x + 7].hex(" ") for x in inside[:3]])


def dump_sweep(e, name):
    """dumprace's sweep: [(request time M, whole, length, POS reports)], or None without the harness."""
    from concurrent.futures import ThreadPoolExecutor
    S, se = sq_harness(e, name)
    if not se:
        return None
    lo, hi, step = (int(x) for x in os.environ.get("RK_DUMPRACE", "430:471:5").split(":"))
    req = bytes.fromhex("f000203c0700640101000000" "0005f7")

    def one(t):
        r = se.run(f"rk_{name}{t}", 900, [(300, "usb", S.mask2e((0,))), (350, "press", "PLAY"), (t, "usb", req),
                                          (850, "press", "STOP")])
        d = usb_out(S, se, f"rk_{name}{t}")
        i = d.find(b"\xf0\x00\x20\x3c\x07\x00\x54")
        m = d[i:d.find(b"\xf7", i) + 1] if i >= 0 else b""
        ok = len(m) == 14988 and (m[-5] << 7 | m[-4]) == sum(m[9:-5]) & 0x3FFF and (m[-3] << 7 | m[-2]) == len(m) - 10
        return t, ok, len(m), len([1 for k in r["msgs"] if k[4:7] == b"\x2d\x01\x09"])
    with ThreadPoolExecutor(3) as ex:
        return list(ex.map(one, range(lo, hi, step)))


def t_dumpcal(e):
    """dumprace's calibration, for the scratch wait-out build of the tag under test (0026's rui.c
    txsx_wait() returning 0; never committed, never flashed; not in "all"). dumprace passes vacuously if its sweep no
    longer hits the race window; here, without the wait, at least one request time of the same sweep must cut the
    dump. A PASS: the window is still inside the sweep, so dumprace's PASS on the real build means the wait works. A
    FAIL: the window moved; re-sweep (RK_DUMPRACE=lo:hi:step) and move dumprace's default."""
    got = dump_sweep(e, "dumpcal")
    if got is None:
        return
    cut = [(t, n) for t, ok, n, _p in got if not ok]
    check(f"dumpcal: without 0026's wait, some request time in {got[0][0]}..{got[-1][0]} M cuts the stock pattern dump",
          bool(cut), cut or [(t, n) for t, _ok, n, _p in got])


def t_dumprace(e):
    """The check that has teeth against 0026's send-wait (rui.c SQ_SYSEX, 1052d) beside 0031. A stock pattern
    dump (14988 B, its parts give the USB MIDI mutex back while the sender's SysEx state stays set) is asked for while
    0026's link is up and the sequencer plays; 0026's once-a-second POS report (2D 01 09, a UI-tick send()) lands in
    it unless send() waits. Swept over 430..470 M in 5 M steps (RK_DUMPRACE=lo:hi:step): the window is narrow (on the
    scratch build with the wait patched out, only the request at 450 M is cut: 6204 B; the builds with it whole at all of
    them). Every answer must be whole: its length, its checksum and its length field. (peekloop cannot have teeth: a
    PEEK reply goes out in one go from the USB task, and on the build without the wait, no PEEK train - 125 ms apart, 2 M
    apart, bursts of 8, a saturating 0.5 M train over the POS time - ever put a POS inside one.)"""
    got = dump_sweep(e, "dumprace")
    if got is None:
        return
    lo, hi = got[0][0], got[-1][0] + 1
    bad = [(t, n) for t, ok, n, _p in got if not ok]
    check(f"dumprace: the stock pattern dump whole at every request time {lo}..{hi - 1} M (no 0026 message inside it)",
          not bad, bad)
    check("dumprace: the POS reports still sent (deferred, not dropped for good)", sum(p for *_a, p in got) > 0,
          [(t, p) for t, _ok, _n, p in got])


def t_uplr(e):
    """0026's fk (0.5.0, UP held + LEFT / RIGHT: the host's GENERATOR / FILL requests once it claims them, 4A 7E 1) with
    remote keys: a remote PRESS of UP, TAPs of RIGHT then LEFT, UP's RELEASE give 49 1 1 16 and 49 1 1 15 and no 31,
    the same as the panel's UP held + RIGHT, LEFT (rled uplr)."""
    S, se = sq_harness(e, "uplr")
    if not se:
        return
    import analogusb
    from sq_emu import sx
    pre = TICK_WALK + [(680, "usb", analogusb.request(0x2FF, analogusb.CAPS)), (700, "usb", sx(0x4A, 0x7E, 1))]
    pre += [(t, "usb", sx(0x3C)) for t in range(720, 1000, 100)]
    pages = lambda r: [m[7] for m in r["msgs"] if m[4:7] == b"\x49\x01\x01" and len(m) == 9]   # noqa: E731
    a = se.run("rk_uplr_remote", 1000, pre + key_ev(740, [(760, analogusb.PRESS, "UP", 2000),
                                                           (800, analogusb.TAP, "RIGHT", 60),
                                                           (840, analogusb.TAP, "LEFT", 60),
                                                           (880, analogusb.RELEASE, "UP", 0)]))
    b = se.run("rk_uplr_panel", 1000, pre + [(760, "press", "UP", 140), (800, "press", "RIGHT"), (840, "press", "LEFT")])
    raw = usb_out(S, se, "rk_uplr_remote")
    caps = [r for r in rk_replies(raw) if r["seq"] == 0x2FF]
    check("uplr: REMOTE KEYS on (CAPABILITIES answers)", bool(caps) and caps[0]["status"] == 0,
          str(caps)[:80])
    ok, st = actions_ok(raw, 4)
    check("uplr: OPEN, PRESS UP, TAP RIGHT, TAP LEFT, RELEASE UP accepted", ok, st)
    check("uplr: remote UP + RIGHT, UP + LEFT -> 49 1 1 16, 15; no 31", pages(a) == [16, 15] and not S.keys(a),
          (pages(a), S.keys(a)))
    check("uplr: the same as the panel's UP held + RIGHT, LEFT", pages(a) == pages(b) and S.keys(a) == S.keys(b),
          (pages(b), S.keys(b)))


def t_nohold(e):
    """0026's NO hold-back (1052d) with remote keys, on a page that catches NO (sq_emu CATCH): a remote TAP of NO is the
    page's back at its release (31 NO down / up); a remote PRESS of NO, a TAP of LEFT, NO's RELEASE: NO down, LEFT down /
    up, NO up in that order; a remote PRESS of NO and a TAP of PLAYMODE: stock's kit reload (once), neither key to the
    host. No key stuck in 0026's books."""
    S, se = sq_harness(e, "nohold")
    if not se:
        return
    import analogusb as A
    page = TICK_WALK + S.page_ev(S.CATCH, 1100, t0=700)
    cnt = ["--count", f"{S.RELOAD_KIT:x}"]
    for name, script, want in (
            ("alone", [(840, A.TAP, "NO", 60)], [(0x45, 1), (0x45, 0)]),
            ("left", [(840, A.PRESS, "NO", 2000), (880, A.TAP, "LEFT", 60), (920, A.RELEASE, "NO", 0)],
             [(0x45, 1), (0x40, 1), (0x40, 0), (0x45, 0)]),
            ("reload", [(840, A.PRESS, "NO", 2000), (880, A.TAP, "PLAYMODE", 60), (940, A.RELEASE, "NO", 0)], [])):
        r = se.run(f"rk_nohold_{name}", 1100, page + key_ev(820, script), extra=cnt)
        ok, st = actions_ok(usb_out(S, se, f"rk_nohold_{name}"), len(script))
        k = [x for x in S.keys(r) if x[0] in (0x45, 0x40, 0xB5)]
        stuck = stuck_state(S, se, r["snap"])
        check(f"nohold {name}: the remote keys accepted", ok, st)
        if name == "reload":
            check("nohold reload: remote NO held + PLAYMODE: stock's kit reload once, neither key to the host",
                  S.counted(r).get(S.RELOAD_KIT) == 1 and not k and not stuck, (S.counted(r), k, stuck))
        else:
            check(f"nohold {name}: the host gets {want}, nothing stuck", k == want and not stuck, (k, stuck))


def t_funcupdn(e):
    """0026's UP / DOWN rule (1052d: `masks == nk.func_masks`) with remote keys, under a page whose mask
    leaves UP and DOWN out (sq_emu yestime's): FUNC held + DOWN, UP: the host's (31 down / up each) until the host's next
    mask; after a new mask (sent once FUNC is down) the mask decides: DOWN the Rytm's; DOWN alone the Rytm's."""
    S, se = sq_harness(e, "funcupdn")
    if not se:
        return
    import analogusb as A
    seqm = tuple(k for k in S.CATCH if k != 0x44) + (0x80,) + tuple(range(16))
    updn = tuple(k for k in seqm if k not in (0x42, 0x43))
    page = TICK_WALK + S.page_ev(updn, 1100, t0=700)
    # review L6: "accepted" is not "delivered". The OS's key state byte of DOWN is watched (dtboot --watch): the run
    # without a remote key counts the panel walk's own DOWN presses (n0); each case must add one: the remote DOWN reached
    # the OS (a 0031 that accepted its actions and delivered nothing fails here, not only in the "func" case).
    addr, bit = os_key_bit(se, "DOWN")
    watch = ["--watch", f"{addr:x}"]
    n0 = key_downs(se.run("rk_funcupdn_ctl", 1100, page, extra=watch), addr, bit)
    check("funcupdn ctl: the panel walk's own DOWN presses are seen in the OS's key state (the watch works)", n0 > 0, n0)
    for name, script, extra, want in (
            ("func", [(840, A.PRESS, "FUNC", 2000), (870, A.TAP, "DOWN", 60), (910, A.TAP, "UP", 60),
                      (950, A.RELEASE, "FUNC", 0)], [], [(0x43, 1), (0x43, 0), (0x42, 1), (0x42, 0)]),
            ("mask", [(840, A.PRESS, "FUNC", 2000), (890, A.TAP, "DOWN", 60), (930, A.RELEASE, "FUNC", 0)],
             [(860, "usb", S.mask37(updn))], []),
            ("alone", [(840, A.TAP, "DOWN", 60)], [], [])):
        r = se.run(f"rk_funcupdn_{name}", 1100, page + extra + key_ev(820, script), extra=watch)
        ok, st = actions_ok(usb_out(S, se, f"rk_funcupdn_{name}"), len(script))
        k = [x for x in S.keys(r) if x[0] in (0x42, 0x43)]
        stuck = stuck_state(S, se, r["snap"])
        n = key_downs(r, addr, bit)
        check(f"funcupdn {name}: the remote keys accepted", ok, st)
        check(f"funcupdn {name}: UP / DOWN to the host {want}, nothing stuck (0026's, 0031's, the OS's key state)",
              k == want and not stuck, (k, stuck))
        check(f"funcupdn {name}: the remote DOWN reached the OS's key state (+1 over the run without it)", n == n0 + 1,
              f"{n} vs {n0}")


def t_zerocost(e):
    """Phase 2's off path (the A2 choice: the registry detours stay, each starts with a test of the REMOTE KEYS row):
    unticked (TOGGLE_WALK), 2.5 s of panel presses and idle run none of 0031's key code: the button driver's detour
    is entered (its site counted) but core_panel_buttons, the interrupt mask (core_keys_lock), the panel receiver's
    logger (panel_rx) and the tick's key engine (rk_tick) never are. Ticked again (the walk once more), a panel press
    goes through core_panel_buttons again and CAPABILITIES answers."""
    S, se = sq_harness(e, "zerocost")
    if not se:
        return
    import analogusb
    sy = se.syms
    names = ("button_driver", "panel_receiver", "core_panel_buttons", "core_keys_lock", "panel_rx", "rk_tick")
    a = {n: sy.get(f"rytm-0031-remote-keys:{n}") for n in names}
    if None in a.values():
        check("zerocost: 0031's symbols in the build", False, a)
        return
    cnt = [x for n in names for x in ("--count", f"{a[n]:x}")]
    caps = analogusb.request(0x2F0, analogusb.CAPS)
    r1 = se.run("rk_zc_off", 900, TOGGLE_WALK + [(860, "usb", caps)])
    c1 = [x["status"] for x in rk_replies(usb_out(S, se, "rk_zc_off")) if x["seq"] == 0x2F0]
    check("zerocost: unticked by the walk (CAPABILITIES status 6)", c1 == [6], c1)
    keys = [(40 + 60 * i, "press", k) for i, k in enumerate(("LEFT", "RIGHT", "UP", "DOWN", "T1", "T1", "NO"))]
    r2 = se.run("rk_zc_idle", 500, keys, extra=cnt, base=(r1["snap"], se.base[1] + 900))
    c = {n: S.counted(r2).get(a[n], 0) for n in names}
    check("zerocost: off: the panel's bytes pass the detours (counted at both sites) to stock alone: no "
          "core_panel_buttons, no core_keys_lock, no panel_rx, no rk_tick",
          c["button_driver"] > 0 and c["panel_receiver"] > 0 and
          not (c["core_panel_buttons"] or c["core_keys_lock"] or c["panel_rx"] or c["rk_tick"]), c)
    r3 = S.counted(se.run("rk_zc_on", 900, TOGGLE_WALK + [(760, "press", "LEFT"), (860, "usb", caps)], extra=cnt,
                          base=(r2["snap"], se.base[1] + 1400)))
    c3 = [x["status"] for x in rk_replies(usb_out(S, se, "rk_zc_on")) if x["seq"] == 0x2F0]
    check("zerocost: ticked again: CAPABILITIES answers and a panel press goes through core_panel_buttons",
          c3 == [0] and r3.get(a["core_panel_buttons"], 0) > 0, (c3, {n: r3.get(a[n], 0) for n in names}))


def t_noidle(e):
    """Phase 2: nothing of the idle meter is left (plan 7p: no detour on the context switch, no heap mutex from the UI
    task). The context switch's instruction at 0x40000438 is stock's (move.l #0xffffdfff,%d0) in the running image;
    0031's code calls neither the RTOS mutex lock (0x40001124) nor names the heap's mutex (0x418f1350) or the switch's
    rejoin (0x4000043e); its symbols have no ts_det, si_tick, si_render_in / _out or stats."""
    S, se = sq_harness(e, "noidle")
    if not se:
        return
    import json
    site = se.peek(se.base[0], 0x40000438, 6)
    check("noidle: 0x40000438 holds stock's move.l #0xffffdfff,%d0", site == bytes.fromhex("203cffffdfff"), site.hex())
    sy = se.syms
    gone = [n for n in ("ts_det", "si_tick", "si_render_in", "si_render_out", "stats")
            if f"rytm-0031-remote-keys:{n}" in sy]
    check("noidle: no ts_det, si_tick, si_render_in / _out or stats in 0031", not gone, gone)
    lay = json.load(open(os.path.join(se.out, "manifest.json")))["elek"]["layout"]
    secs = sorted(lay["sections"].items(), key=lambda kv: kv[1])
    lo = lay["sections"].get("rytm-0031-remote-keys .run")
    hi = min([v for k, v in secs if v > (lo or 0)] + [lay["ddr"][1]])
    if lo is None:
        # a bundle build: 0031 has no section of its own. Its code is the span of its symbols in the run image, up to
        # the next symbol of another member.
        run0, run1 = lay["ddr"]
        mine = sorted(v for k, v in sy.items() if k.startswith("rytm-0031-remote-keys:") and run0 <= v < run1)
        if mine:
            lo = mine[0]
            hi = min([v for k, v in sy.items() if not k.startswith("rytm-0031-remote-keys:") and mine[-1] < v < run1]
                     + [run1])
    code = se.peek(se.base[0], lo, hi - lo) if lo else b""
    bad = [h for h in ("4eb940001124", "418f1350", "4000043e") if bytes.fromhex(h) in code]
    check("noidle: 0031's code has no jsr mutex_lock, no heap_mutex, no jump back into the context switch",
          code and not bad, (len(code), bad))


def t_defon(e):
    """Default ON in a dev build (Phase 2, the decision): from the snapshot after the cold boot, with no
    panel walk, CAPABILITIES answers (status 0, 28 B) and PEEK reads (status 0); PAD CAPS says remote keys on."""
    got = {}

    def steps(e):
        e.at(2)
        got["caps"] = raw(e, 0x10)
        got["peek"] = raw(e, 0x03, struct.pack(">IH", 0x40000400, 4))
        got["padcaps"] = raw(e, 0x18)
    e.run("defon", 5, steps=steps)
    c, p, pc = got.get("caps"), got.get("peek"), got.get("padcaps")
    check("defon: CAPABILITIES answers at power-on (REMOTE KEYS on)", c is not None and c[0] == 0 and len(c[1]) == 28,
          str(c)[:60])
    check("defon: PEEK reads at power-on", p is not None and p[0] == 0 and len(p[1]) == 8, str(p)[:60])
    check("defon: PAD CAPS says remote keys on", pc is not None and pc[0] == 0 and pc[1][9] == 1, str(pc)[:60])


def t_devmark(e):
    """A build that carries 0031 as its own elemod (tools/build_rui.sh, not an
    --elek-bundle) says DEV as the bundle does: its version ends in -rkdev (and so its file name), its title and
    description start DEV BUILD, NOT A RELEASE (tools/build.py bundle_identity)."""
    import glob as G
    import json
    man = G.glob(os.path.join(ROOT, "build", f"Analog-Rytm_MKII_OS*_{e.tag}.syx.json"))
    mods = json.load(open(man[0]))["mods"] if man else []
    # 0031 as its own elemod, or (a bundle build) inside the one bundle elemod: the elemod that carries it says DEV
    eid = "rytm-0031-remote-keys" if any(m["id"] == "rytm-0031-remote-keys" for m in mods) else "rytm-sidecar"
    ent = [m for m in mods if m["id"] == eid]
    v = ent[0]["version"] if ent else None
    check(f"devmark: the elemod that carries 0031 ({eid}) has a version ending in -rkdev", bool(v) and v.endswith("-rkdev"), v)
    mj = os.path.join(ROOT, "build", "elek", e.tag, "mods", eid, "mod.json")
    m = json.load(open(mj)) if os.path.exists(mj) else {}
    dev = "DEV BUILD, NOT A RELEASE"
    check("devmark: its title and description say DEV BUILD, NOT A RELEASE",
          m.get("title", "").startswith(dev) and m.get("description", "").startswith(dev),
          (m.get("title"), m.get("description", "")[:40]))


def off_walk(S, se, name):
    """The TOGGLE_WALK run that unticks REMOTE KEYS (checked: CAPABILITIES status 6) -> its result, or None."""
    import analogusb
    caps = analogusb.request(0x2F0, analogusb.CAPS)
    r = se.run(f"rk_{name}_walk", 900, TOGGLE_WALK + [(860, "usb", caps)])
    c = [x["status"] for x in rk_replies(usb_out(S, se, f"rk_{name}_walk")) if x["seq"] == 0x2F0]
    check(f"{name}: unticked by the walk (CAPABILITIES status 6)", c == [6], c)
    return r if c == [6] else None


def syms31(se, name, names):
    """{n: 0031's symbol n} or None (a FAIL) when one is missing."""
    a = {n: se.syms.get(f"rytm-0031-remote-keys:{n}") for n in names}
    if None in a.values():
        check(f"{name}: 0031's symbols in the build", False, a)
        return None
    return a


def t_offpad(e):
    """Review M1: unticked, the button driver's off path must also wait for the pad player to be idle. The audio
    interrupt (level 5, rp_render) calls the stock driver for a pad script's key events (type 0) and release_all's
    releases; the panel's call (level 3) must then go through core_panel_buttons (IPL 7), not straight to the stock
    driver, or that interrupt can cut into it (shared repeat state, record pool). Unticked (TOGGLE_WALK), the pad player
    is put in a release it cannot finish (pad_state RP_RELEASING, bridged bit 15: no pad 15, so release_all never
    clears it; as a release that meets CORE_KEYS_BUSY retries every block), then panel keys in groups with no remote
    key: each must enter core_panel_buttons (and the receiver panel_rx). the unmasked off path was taken once."""
    S, se = sq_harness(e, "offpad")
    if not se:
        return
    a = syms31(se, "offpad", ("button_driver", "core_panel_buttons", "panel_rx", "pad_state", "bridged"))
    r1 = off_walk(S, se, "offpad") if a else None
    if not r1:
        return
    pk = ["--poke", f"{a['pad_state']:x}=00000002", "--poke", f"{a['bridged']:x}=00008000"]
    cnt = [x for n in ("button_driver", "core_panel_buttons", "panel_rx") for x in ("--count", f"{a[n]:x}")]
    keys = [(40 + 60 * i, "press", k) for i, k in enumerate(("LEFT", "RIGHT", "T1", "NO"))]
    r2 = se.run("rk_offpad", 400, keys, extra=pk + cnt, base=(r1["snap"], se.base[1] + 900))
    c = {n: S.counted(r2).get(a[n], 0) for n in ("button_driver", "core_panel_buttons", "panel_rx")}
    st = int.from_bytes(se.peek(r2["snap"], a["pad_state"], 4), "big")
    check("offpad: the pad player stayed in its release through the run (pad_state RP_RELEASING)", st == 2, st)
    check("offpad: unticked, pad player not idle: the panel's keys enter the driver masked (core_panel_buttons, as "
          "often as the driver's site) and the receiver's full path (panel_rx)",
          c["button_driver"] > 0 and c["core_panel_buttons"] == c["button_driver"] and c["panel_rx"] > 0, c)


def t_offheld(e):
    """Unticked, the off path must give way to the full one where 0031 still has state. (1) A remote key
    held in a group (synthetic[group], poked: an untick lets go of it at the next UI tick, too soon to aim a press at):
    a panel key of that group enters core_panel_buttons (the merge with synthetic), every time. (2) CAPTURE on (not
    gated by REMOTE KEYS: the client's CAPTURE 1 while unticked): the panel's bytes go through panel_rx, which logs
    them (CAPTURE READ counts them). zerocost is the other side: nothing held, no CAPTURE, no pad: the off path."""
    import analogpads as pads
    S, se = sq_harness(e, "offheld")
    if not se:
        return
    a = syms31(se, "offheld", ("button_driver", "core_panel_buttons", "panel_rx", "synthetic", "KEY_STATE"))
    r1 = off_walk(S, se, "offheld") if a else None
    if not r1:
        return
    cnt = [x for n in ("button_driver", "core_panel_buttons", "panel_rx") for x in ("--count", f"{a[n]:x}")]
    addr, bit = os_key_bit(se, "LEFT")
    g = addr - a["KEY_STATE"]
    keys = [(40 + 60 * i, "press", "LEFT") for i in range(3)]
    r2 = se.run("rk_offheld_key", 300, keys, extra=se.pokes({a["synthetic"] + g: bytes([bit])}) + cnt,
                base=(r1["snap"], se.base[1] + 900))
    c = {n: S.counted(r2).get(a[n], 0) for n in ("button_driver", "core_panel_buttons", "panel_rx")}
    check(f"offheld key: unticked, a remote key held in LEFT's group ({g}): LEFT enters core_panel_buttons every time",
          c["button_driver"] > 0 and c["core_panel_buttons"] == c["button_driver"], c)
    ev = [(10, "usb", pads.req_capture(0x2F1, 1))] + [(40 + 60 * i, "press", k) for i, k in
                                                       enumerate(("LEFT", "RIGHT", "NO"))]
    ev += [(260, "usb", pads.req_capture_read(0x2F2, 0)), (280, "usb", pads.req_capture(0x2F3, 0))]   # its u32 logged
    r3 = se.run("rk_offheld_cap", 300, ev, extra=cnt, base=(r1["snap"], se.base[1] + 900))
    c = {n: S.counted(r3).get(a[n], 0) for n in ("button_driver", "core_panel_buttons", "panel_rx")}
    rd = {x["seq"]: x for x in rk_replies(usb_out(S, se, "rk_offheld_cap"))}.get(0x2F2)
    logged = int.from_bytes(rd["payload"][:4], "big") if rd and rd["status"] == 0 and len(rd["payload"]) >= 4 else -1
    check("offheld capture: unticked, CAPTURE on: the panel's bytes go through panel_rx and are logged",
          c["panel_rx"] > 0 and logged > 0, (c, logged))


def t_locatefree(e):
    """locate() (the key map from the OS's key table, about 6.9k iterations) runs once, at the first UI
    tick with REMOTE KEYS on (from power-on in a dev build), and must not run with interrupts masked (once: inside
    rk_tick's core_keys_lock, IPL 7). `located` poked to 0 on the base (as at the first tick after a boot), a 30 M run
    with a status line every 1 k: every line whose PC is in locate is at an IPL below 7, and it ran (located 1)."""
    S, se = sq_harness(e, "locatefree")
    if not se:
        return
    pre = "rytm-0031-remote-keys:"
    loc = [v for k, v in se.syms.items() if k.startswith(pre + "locate")]
    at = se.syms.get(pre + "located")
    if not loc or at is None:
        check("locatefree: 0031's locate and located in the build", False, (loc, at))
        return
    lo = min(loc)
    hi = min(v for v in se.syms.values() if v > lo)
    r = se.run("rk_locatefree", 30, [], extra=["--poke", f"{at:x}=00000000", "--every", "1k"])
    lines = [(int(p, 16), int(sr, 16)) for p, sr in re.findall(r"^\s*\S+ pc=([0-9a-f]{8}) sr=([0-9a-f]{4})", r["out"], re.M)]
    inside = [sr for p, sr in lines if lo <= p < hi]
    masked = [sr for sr in inside if sr >> 8 & 7 == 7]
    done = int.from_bytes(se.peek(r["snap"], at, 4), "big")
    check("locatefree: locate ran again (located 1 at the end; status lines in it)", done == 1 and len(inside) >= 5,
          (done, len(inside), len(lines)))
    check("locatefree: locate never ran with interrupts masked (no status line in it at IPL 7)",
          inside and not masked, f"{len(masked)} of {len(inside)} lines at IPL 7")


TESTS = {"diag": t_diag, "settings": t_settings, "funcplay": t_funcplay, "turn": t_turn, "pad": t_pad,
         "watch": t_watch, "lease": t_lease, "survive": t_survive, "off": t_off, "malformed": t_malformed,
         "peekrange": t_peekrange, "catch": t_catch, "reboot": t_reboot, "leftright": t_leftright,
         "untickturn": t_untickturn, "untickpad": t_untickpad, "padlease": t_padlease, "peekloop": t_peekloop, "dumprace": t_dumprace,
         "uplr": t_uplr, "nohold": t_nohold, "funcupdn": t_funcupdn, "zerocost": t_zerocost, "noidle": t_noidle,
         "defon": t_defon, "devmark": t_devmark, "dumpcal": t_dumpcal, "offpad": t_offpad, "offheld": t_offheld,
         "locatefree": t_locatefree}
NOT_ALL = ("dumpcal",)   # for the scratch wait-out build only


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    tag, names = sys.argv[1], sys.argv[2:]
    if names == ["all"]:
        names = [n for n in TESTS if n not in NOT_ALL]
    bad = [n for n in names if n not in TESTS]
    if bad:
        sys.exit(f"unknown test(s) {bad}; known: {', '.join(TESTS)}")
    for need, what in ((EMU_BIN, "RK_EMU_BIN"), (os.path.join(AH, "tools", "analogusb.py"), "ANALOGHEALTH"),
                       (os.path.join(EMU, "sections", "led.img"), "RYTM_EMU")):
        if not os.path.exists(need):
            sys.exit(f"rk_emu: {need} missing (set {what})")
    e = Emu(tag)
    try:
        for n in names:
            print(f"== {n}", flush=True)
            TESTS[n](e)
    finally:
        shutil.rmtree(e.tmp, ignore_errors=True)
    print(f"{'ALL PASS' if not FAILS else 'FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
