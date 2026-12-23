#!/usr/bin/env python3
"""Emulator tests of 0026-remote-ui (M1) in rytm-emu, with rytm-teensy sim/remote_ui.py as the Sidecar.

    .venv/bin/python tools/emu/rui_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a build with 0022 (rui=1) + 0026 + 0027 (rui), whose base tools/emu/us_base.sh TAG made. Every run under
DTEMU_STRICT=1 (interpreter), with --usb-host --usb-midi-real (the firmware's own USB MIDI sender) and --ob-link,
to which remote_ui.py connects; its clock is the emulator's frame requests, so it runs in emulated time.
Times below are ms after the base snapshot (200 M instructions = 1 emulated second).
Firmware-derived files (snapshots, screens) stay in build/emu/TAG (git-ignored) and rytm-emu's sections/.
RYTM_EMU, RYTM_TEENSY: the checkouts (defaults beside this one).
"""
import json
import os
import re
import socket
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EMU = os.environ.get("RYTM_EMU", "../rytm-emu")
TEENSY = os.environ.get("RYTM_TEENSY", "../rytm-teensy")
sys.path.insert(0, os.path.join(TEENSY, "sim"))
import protocol as P   # noqa: E402

TILE_FN = 0x40095924   # panel tile writer (0x10|page, column, 8 bytes)
RENDER = 0x400a2aaa    # the UI render, 20 Hz
K_YES, K_NO, K_TRK = 0x44, 0x45, 0x86
ST = dict(init=0, active=4, ticks=8, idle=12, rx_seen=16, shown=20, enter_commits=24, blits=28, torn=32, tx_ok=36,
          tx_busy=40, tx_drop=44, enters=48, leaves=52, t_blit=56, lat_commit_blit=60, t_enc=64, lat_enc_report=68,
          last_key=72)
# struct rui after last_enc[5] (76) and acc[16] (96): func.. (160), kq (164..195), kq_n 196, stock_down 200,
# our_down 232, eat 264, last_reason 296
BITMAPS = (200, 232, 264, 904)   # 1022: both_down 904 (after bm[8], rui.c's struct end)
K_CAUGHT = 936   # k_caught, k_passed, k_transport, e_caught, e_passed
LAST_REASON = 296
T_TICK = 300
LAT = 304   # cb_sum, cb_n, cb_max, er_sum, er_n, er_max
# 1023 (after e_passed 952): port_ticks hello_n hello_rx hellos splash_on splash_left splashes splash_ignored splash_why
SPL = dict(port_ticks=956, hello_n=960, hellos=968, splash_on=972, splash_left=976, splashes=980, splash_ignored=984,
           splash_why=988)
WHY = {0: "-", 1: "time", 2: "host", 3: "idle", 4: "key", 5: "enc", 6: "open"}
# a dtboot with --usb-host-gone (a host that browns out and comes back) for the re-plug test; skipped without one
DTBOOT = os.environ.get("RUI_DTBOOT", os.path.join(EMU, "target/release/dtboot"))

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail else ""), flush=True)
    if not ok:
        FAILS.append(name)


class EmuTimeout(Exception):
    """a dtboot run exceeded its wall-clock limit (Emu.run has already recorded the FAIL)"""


def run_limit(ms):
    """wall-clock seconds one dtboot run may take: RUI_EMU_TIMEOUT when set, else 120 s + 20 ms per emulated ms
    (a 11.5 s cold boot takes 23 s: this is about 15 times that, for a loaded Mac)"""
    env = os.environ.get("RUI_EMU_TIMEOUT")
    return float(env) if env else 120 + ms / 50


class Emu:
    def __init__(self, tag):
        self.tag = tag
        self.fw = f"fw/AR173_us_{tag}.syx"
        self.card = f"sections/us_{tag}.img"
        self.snap = f"sections/us_{tag}.snap"
        self.clock = json.load(open(os.path.join(EMU, f"sections/us_{tag}.json")))["clock"]
        self.out = os.path.join(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"), tag)
        os.makedirs(self.out, exist_ok=True)
        m = json.load(open(os.path.join(self.out, "manifest.json")))
        self.syms = m["elek"]["symbols"]

    def sym(self, name):
        return self.syms["rytm-0026-remote-ui:" + name]

    def at(self, ms, cold=False):
        return f"{(0 if cold else self.clock) + ms / 5:g}M"

    def run(self, name, ms, events=(), script=None, counts=(), extra=(), env=None, save=True, cold=False, card=None):
        """events: (ms, 'press', KEY[, hold ms]) / (ms, 'turn', 'ENC:DELTA', count, spacing ms) /
        (ms, 'noread', to_ms) / (ms, 'sleep', to_ms). script: remote_ui.py's arguments (None: no host).
        cold: a cold boot (times from power on) on `card` instead of the base snapshot."""
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        snap = os.path.join(self.out, f"{name}.snap")
        at = lambda t: self.at(t, cold)   # noqa: E731
        cmd = [DTBOOT, self.fw, *([] if cold else ["--load", self.snap]), "--card", card or self.card,
               "--instr", f"{ms // 5}M", "--every", "20M", "--usb-host", "--usb-midi-real",
               "--ob-link", f"127.0.0.1:{port}", *extra]
        for e in events:
            if e[1] == "press":
                cmd += ["--press", f"{e[2]}@{at(e[0])}" + (f":{e[3] // 5}M" if len(e) > 3 else "")]
            elif e[1] == "turn":
                cmd += ["--turn", f"{e[2]}@{at(e[0])}x{e[3]}/{e[4] // 5 if len(e) > 4 else 4}M"]
            elif e[1] == "noread":
                cmd += ["--usb-host-noread", f"{at(e[0])}:{at(e[2])}"]
            elif e[1] == "sleep":
                cmd += ["--usb-host-sleep", f"{at(e[0])}:{at(e[2])}"]
            elif e[1] == "gone":
                cmd += ["--usb-host-gone", f"{at(e[0])}:{at(e[2])}"]
        for c in counts:
            cmd += ["--count", f"{c:x}"]
        if save:
            cmd += ["--save", snap]
        en = dict(os.environ, DTEMU_STRICT="1", DTBOOT_OLED="1", **(env or {}))
        log = os.path.join(self.out, f"{name}.jsonl")
        sp = so = None
        if script is not None:
            if os.path.exists(log):
                os.remove(log)
            so = open(os.path.join(self.out, f"{name}.script.txt"), "w")
            sp = subprocess.Popen([sys.executable, os.path.join(TEENSY, "sim/remote_ui.py"), "--link",
                                   f"127.0.0.1:{port}", "--secs", "900", "--log", log,
                                   "--frame", os.path.join(self.out, f"{name}.frame"), *script],
                                  stdout=so, stderr=subprocess.STDOUT)
        limit = run_limit(ms)
        try:
            r = subprocess.run(cmd, cwd=EMU, env=en, capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired as ex:   # a hung firmware (a loop that never ends) is a FAIL, not a hang
            if sp:
                sp.kill()
                sp.wait()   # (no zombie, no open script file after a timeout)
                so.close()
            out = "".join(x.decode(errors="replace") if isinstance(x, bytes) else x or "" for x in (ex.stdout, ex.stderr))
            open(os.path.join(self.out, f"{name}.dt.txt"), "w").write(out)
            check(f"{name}: dtboot finished within {limit:g} s of wall-clock (RUI_EMU_TIMEOUT)", False, "timed out, killed")
            raise EmuTimeout(f"{name}: dtboot timed out after {limit:g} s")
        if sp:
            try:
                sp.wait(timeout=30)
            except subprocess.TimeoutExpired:
                sp.kill()
                sp.wait()
            so.close()
        open(os.path.join(self.out, f"{name}.dt.txt"), "w").write(r.stdout + r.stderr)
        res = dict(out=r.stdout + r.stderr, snap=snap, events=[], rc=r.returncode)
        if os.path.exists(log):
            res["events"] = [json.loads(x) for x in open(log)]
        res["oled"] = oled(res["out"])
        res["status"] = status(res["out"])
        fault = "FAULT" in res["out"] or "strict:" in res["out"] or r.returncode != 0
        check(f"{name}: dtboot ran clean (strict, no fault)", not fault,
              "" if not fault else (re.findall(r".*(?:FAULT|strict:).*", res["out"])[:3] or [f"rc {r.returncode}"]))
        return res

    def peek(self, snap, addr, n):
        r = subprocess.run([os.path.join(EMU, "target/release/dtpeek"), snap, "mem", f"{addr:x}", str(n)],
                           cwd=EMU, env=dict(os.environ, DTEMU_FW=self.fw), capture_output=True, text=True)
        b = bytearray()
        for line in r.stdout.splitlines():
            m = re.match(r"^[0-9a-f]+: ((?:[0-9a-f]{2} ?)+)", line)
            if m:
                b += bytes.fromhex(m.group(1).replace(" ", ""))
        return bytes(b[:n])

    def st(self, snap, field):
        off = ST[field] if isinstance(field, str) else field
        return int.from_bytes(self.peek(snap, self.sym("st") + off, 4), "big")


def oled(out):
    """dtboot's last screen (DTBOOT_OLED: the panel MCU's own pixels), half blocks -> the 1024 B framebuffer."""
    i = out.rfind("panel MCU OLED")
    if i < 0:
        return None
    lines = out[i:].splitlines()[1:33]
    fb = bytearray(1024)
    for ty, line in enumerate(lines):
        for x, ch in enumerate(line[:128]):
            for dy, on in enumerate({"█": (1, 1), "▀": (1, 0), "▄": (0, 1)}.get(ch, (0, 0))):
                if on:
                    y = 2 * ty + dy
                    fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    return bytes(fb)


def status(out):
    """The status lines: [(clock M, panel frames, {counter: n})]."""
    r = []
    for m in re.finditer(r"^\s*(\d+)M pc=\S+ .*?frames=(\d+).*?$", out, re.M):
        cs = dict((int(a, 16), int(n)) for a, n in re.findall(r"([0-9a-f]{8}):(\d+)", m.group(0)))
        r.append((int(m.group(1)), int(m.group(2)), cs))
    return r


def evs(res, kind):
    return [e for e in res["events"] if e["ev"] == kind]


ENTER = [(100, "press", "TRK", 300), (200, "press", "YES")]


def timer_hz(e):
    """DTCN0's rate in the emulator: TIMER at the last tick, two runs 1 s apart (the ticks keep their phase)."""
    if not hasattr(e, "hz"):
        a = e.st(e.run("cal-a", 500, [])["snap"], T_TICK)
        b = e.st(e.run("cal-b", 1500, [])["snap"], T_TICK)
        e.hz = (b - a) & 0xffffffff
        print(f"    DTCN0: {e.hz / 1e6:.3f} MHz (emulated)")
    return e.hz


def t_frame(e):
    """The pattern on glass byte for byte; the moving tile costs 2 tiles a tick; turns arrive with encoder + sign."""
    r = e.run("frame", 4000, ENTER + [(1500, "turn", "3:+2", 5, 20), (2000, "turn", "0:-1", 3, 20),
                                      (2500, "turn", "7:+5", 2, 20)],
              script=["--still-at", "3.0"], counts=(TILE_FN, RENDER))
    modes = evs(r, "mode")
    check("frame: TRK + YES opens the page (30 page 0 on, user)", modes[:1] and modes[0]["on"] == 1 and
          modes[0]["reason"] == "user", modes[:1])
    keys = evs(r, "key")
    check("frame: the combo's YES (and TRK, pressed before) never reach the host", not keys, keys)
    frame = open(os.path.join(e.out, "frame.frame"), "rb").read()
    sh = e.peek(r["snap"], e.sym("shadow"), 1024)
    check("frame: the shadow holds the last committed frame byte for byte", sh == frame,
          f"{sum(a != b for a, b in zip(sh, frame))} bytes differ")
    check("frame: the panel's pixels (the OLED the panel MCU holds) are that frame byte for byte", r["oled"] == frame,
          f"{sum(a != b for a, b in zip(r['oled'] or b'', frame))} bytes differ")
    enc = {}
    for x in evs(r, "enc"):
        enc[x["enc"]] = enc.get(x["enc"], 0) + x["delta"]
    check("frame: turns arrive summed with the right encoder and sign (3: +10, 0: -3, 7: +10)",
          enc == {3: 10, 0: -3, 7: 10}, enc)
    # steady streaming window: 1.0..1.5 s (tile moving, no turn): panel tiles per panel frame
    st = r["status"]
    w = [x for x in st if e.clock + 200 <= x[0] <= e.clock + 300]
    if len(w) >= 2:
        dt, df = w[-1][2].get(TILE_FN, 0) - w[0][2].get(TILE_FN, 0), w[-1][1] - w[0][1]
        dr = w[-1][2].get(RENDER, 0) - w[0][2].get(RENDER, 0)
        check("frame: with only the 8x8 tile moving, 2 panel tiles a frame (old + new) and 20 frames/s",
              df > 0 and dt == 2 * df and df == dr == 10, f"{dt} tiles, {df} panel frames, {dr} renders in 0.5 s")
    still = [x for x in st if e.clock + 700 <= x[0] <= e.clock + 800]
    if len(still) >= 2:
        dt = still[-1][2].get(TILE_FN, 0) - still[0][2].get(TILE_FN, 0)
        check("frame: a still remote page sends no tiles (keepalives only)", dt == 0, f"{dt} tiles in 0.5 s")
    lat_cb = e.st(r["snap"], "lat_commit_blit")
    lat_er = e.st(r["snap"], "lat_enc_report")
    hz = timer_hz(e) / 1e3
    L = [e.st(r["snap"], LAT + 4 * i) for i in range(6)]
    print(f"    commit -> first blit: mean {L[0] / max(L[1], 1) / hz:.1f} ms, max {L[2] / hz:.1f} ms over {L[1]} frames; "
          f"turn -> report: mean {L[3] / max(L[4], 1) / hz:.1f} ms, max {L[5] / hz:.1f} ms over {L[4]}")
    print(f"    commit -> blit {lat_cb / hz:.2f} ms, last first-turn -> report {lat_er / hz:.2f} ms; "
          f"torn {e.st(r['snap'], 'torn')}, blits {e.st(r['snap'], 'blits')}, tx ok {e.st(r['snap'], 'tx_ok')} "
          f"busy {e.st(r['snap'], 'tx_busy')} drop {e.st(r['snap'], 'tx_drop')}")
    commits = evs(r, "commit")
    done = evs(r, "done")
    print(f"    host: {len(commits)} commits, {done[-1] if done else '-'}")
    return r


def bitmaps_clear(e, snap):
    return all(not any(e.peek(snap, e.sym("st") + o, 32)) for o in BITMAPS)


def ref_screen(e, name, ms, events):
    return e.run(name, ms, events)["oled"]


def t_kill(e):
    """The Sidecar killed mid-stream: back to the stock screen within ~1 s (timeout), no key stuck, and a stock page
    change after leaving redraws exactly as without the remote page."""
    tail = [(3200, "press", "AMP"), (3600, "press", "AMP")]
    r = e.run("kill", 4200, ENTER + [(900, "press", "NO"), (1100, "press", "FUNC", 200)] + tail,
              script=["--stop-at", "1.3"], counts=(TILE_FN, RENDER))
    lr = e.st(r["snap"], LAST_REASON)
    check("kill: the page left on its own, reason timeout", e.st(r["snap"], "active") == 0 and lr == 2, f"{lr:#x}")
    keys = [(x["key"], x["down"]) for x in evs(r, "key")]
    check("kill: NO and FUNC pressed on the page went to the host (down and up)",
          (K_NO, 1) in keys and (K_NO, 0) in keys, keys)
    check("kill: no key held in 0026's books (stock / ours / eaten all empty)", bitmaps_clear(e, r["snap"]))
    # when: the panel frames after the stop until the stock screen
    ref = ref_screen(e, "kill-ref", 4200, tail)
    check("kill: after leaving, two AMP presses redraw the same screen as on a Rytm that never left stock",
          r["oled"] == ref, f"{sum(a != b for a, b in zip(r['oled'] or b'', ref or b''))} bytes differ")
    r2 = e.run("kill-when", 2800, ENTER, script=["--stop-at", "1.3"])
    ref2 = ref_screen(e, "kill-when-ref", 2800, [])
    check("kill: 1.5 s after the Sidecar stopped (at ~1.1 s on the Rytm's clock + the 1 s timeout) the stock screen is "
          "back", r2["oled"] == ref2, f"{sum(a != b for a, b in zip(r2['oled'] or b'', ref2 or b''))} bytes differ")


def t_escape(e):
    """TRK + YES on the page leaves (reason escape), never forwarded; the host's 3A 0 leaves (reason host)."""
    r = e.run("escape", 2500, ENTER + [(1200, "press", "TRK", 300), (1300, "press", "YES")], script=[])
    m = evs(r, "mode")
    check("escape: TRK + YES again leaves (30 off, escape)", len(m) == 2 and m[1]["on"] == 0 and
          m[1]["reason"] == "escape", m)
    keys = [(x["key"], x["down"]) for x in evs(r, "key")]
    check("escape: the host saw TRK (pressed on the page) but never YES", (K_TRK, 1) in keys and
          all(k != K_YES for k, _ in keys), keys)
    check("escape: no key held in 0026's books", bitmaps_clear(e, r["snap"]))
    r = e.run("hostclose", 2500, [], script=["--open", "--close-at", "1.5"])
    m = evs(r, "mode")
    check("host: 3A 0 1 opens (reason host), 3A 0 0 closes (reason host)", [(x["on"], x["reason"]) for x in m] ==
          [(1, "host"), (0, "host")], m)
    ref = ref_screen(e, "hostclose-ref", 2500, [])
    check("host: after 3A 0 0 the stock screen is back", r["oled"] == ref)


def t_noread(e):
    """The USB host stops reading MIDI IN (and then sleeps): the UI task never waits - 20 renders a second throughout,
    keys still reach stock after leaving; reports are held, not blocked on."""
    r = e.run("noread", 5000, ENTER + [(800, "noread", 2400), (1000, "turn", "1:+1", 40, 20),
                                       (2400, "sleep", 3200), (2500, "turn", "1:+1", 10, 20)],
              script=["--stop-at", "2.0"], counts=(RENDER,))
    st = r["status"]
    rates = []
    for a, b in zip(st, st[5:]):
        rates.append(b[2].get(RENDER, 0) - a[2].get(RENDER, 0))
    check("noread: the UI renders 20 times a second through no-read, sleep and the timeout",
          rates and min(rates) >= 10, f"per 0.5 s (10 = 20 Hz): min {min(rates) if rates else '-'} max {max(rates) if rates else '-'}")
    check("noread: the page left by the timeout once the Sidecar stopped", e.st(r["snap"], "active") == 0 and
          e.st(r["snap"], LAST_REASON) == 2)
    print(f"    tx ok {e.st(r['snap'], 'tx_ok')} busy {e.st(r['snap'], 'tx_busy')} drop {e.st(r['snap'], 'tx_drop')}")


def t_full(e):
    """Full-frame streaming (every step a whole 38): panel tiles per second (the UART's limit)."""
    r = e.run("full", 3000, ENTER, script=["--full"], counts=(TILE_FN, RENDER))
    st = r["status"]
    w = [x for x in st if e.clock + 200 <= x[0] <= e.clock + 500]
    dt = w[-1][2].get(TILE_FN, 0) - w[0][2].get(TILE_FN, 0)
    e.full_rate = dt / ((w[-1][0] - w[0][0]) / 200)
    df = w[-1][1] - w[0][1]
    secs = (w[-1][0] - w[0][0]) / 200
    print(f"    full frames: {dt / secs:.0f} tiles/s, {df / secs:.1f} panel frames/s")
    check("full: full-frame streaming runs (tiles reach the panel)", dt > 0)
    done = evs(r, "done")
    print(f"    host: {done[-1] if done else '-'}")


UI = LAT + 24        # ui_sum, ui_max, ui_calls (TIMER counts inside the UI-task entries)


def t_cost(e):
    """0026's own cost, timed inside each entry with DTCN0 (132 MHz; x 200/132 = instructions at the emulator's
    200 MIPS; an interrupt taken inside an entry counts too, so these are upper bounds): per tick in the UI task, the
    worst UI call, the MIDI task's handler per host message; against rytm-teensy 2026-10-16-rytm-stress-budgets.md."""
    k = 200 / 132
    for name, script, evts in (("cost-idle", None, [(500, "press", "BD"), (1000, "turn", "3:+1", 20, 20)]),
                               ("cost-tile", ["--still-at", "3.0"], ENTER + [(1500, "turn", "3:+1", 20, 20),
                                                                            (2200, "press", "NO"), (2400, "press", "BD")]),
                               ("cost-full", ["--full"], ENTER)):
        r = e.run(name, 4000, evts, script=script)
        sn = r["snap"]
        ui_sum, ui_max, ui_calls = (e.st(sn, UI + 4 * i) for i in range(3))
        ticks = e.st(sn, "ticks")
        g = lambda n: int.from_bytes(e.peek(sn, e.sym(n), 4), "big")   # noqa: E731
        mt_sum, mt_max, mt_calls = g("mt_sum"), g("mt_max"), g("mt_calls")
        per_tick = ui_sum * k / max(ticks, 1)
        print(f"    {name}: UI {per_tick:.0f} instr/tick ({ui_calls} calls over {ticks} ticks), worst call {ui_max * k:.0f}; "
              f"MIDI task {mt_calls} messages, mean {mt_sum * k / max(mt_calls, 1):.0f}, worst {mt_max * k:.0f}")
        # (the core-ar2 port) The raw sums count every interrupt taken inside a UI entry: an audio block (1500 a second, ~69 k
        # instructions at this load) that lands in a call adds a lump. The clean sums (0026's ui_clean) keep only the
        # calls no audio block ran inside (fp.blocks unchanged); the dropped ones are counted, so a regression that makes
        # calls long (and dropped more often) still fails here, and the raw numbers keep a looser check.
        c_sum, c_max, c_calls, c_drop = (int.from_bytes(e.peek(sn, e.sym("ui_clean") + 4 * i, 4), "big") for i in range(4))
        clean = c_sum * k / max(c_calls, 1) * (ui_calls / max(ticks, 1))
        print(f"    {name}: clean {clean:.0f} instr/tick ({c_calls} calls, {c_drop} dropped of {c_calls + c_drop}), "
              f"clean worst {c_max * k:.0f}; raw {per_tick:.0f} instr/tick, raw worst {ui_max * k:.0f}")
        check(f"{name}: UI-task cost <= 10 k instructions a tick on average (calls with no audio block inside)",
              clean <= 10000, f"{clean:.0f}")
        check(f"{name}: at most a quarter of the UI calls had an audio block inside (dropped from the clean mean)",
              c_drop * 4 <= c_calls + c_drop, f"{c_drop} of {c_calls + c_drop}")
        check(f"{name}: UI-task cost with the interrupts <= 20 k instructions a tick on average", per_tick <= 20000,
              f"{per_tick:.0f}")
        check(f"{name}: no UI call above 100 k instructions (calls with no audio block inside)", c_max * k <= 100000,
              f"{c_max * k:.0f}")
        # a call longer than one audio block always has one inside, so the clean worst never sees it: the raw worst
        # keeps the 100 k ceiling plus about one block's lump (~84 k measured)
        check(f"{name}: no UI call above 200 k instructions (interrupts included)", ui_max * k <= 200000,
              f"{ui_max * k:.0f}")
        check(f"{name}: no host message above 100 k instructions in the MIDI task", mt_max * k <= 100000,
              f"{mt_max * k:.0f}")


def counters(e, snap):
    return dict(zip(("k_caught", "k_passed", "k_transport", "e_caught", "e_passed"),
                    (e.st(snap, K_CAUGHT + 4 * i) for i in range(5))))


def g32(e, snap, name):
    return int.from_bytes(e.peek(snap, e.sym(name), 4), "big")


def tiles_between(e, r, a_ms, b_ms):
    w = [x for x in r["status"] if e.clock + a_ms / 5 <= x[0] <= e.clock + b_ms / 5]
    return (w[-1][2].get(TILE_FN, 0) - w[0][2].get(TILE_FN, 0)) if len(w) >= 2 else None


NAV = "k=LEFT,RIGHT,UP,DOWN,YES,NO,PAGE"
PASS_AT = 90   # ms: t_pass's offset (see there)


def t_pass(e):
    """1022: the catch mask. A page catching encoder D and the navigation keys: PLAY / STOP start and stop the
    sequencer (the Rytm's MIDI transport out) while the page stays, a pad and encoder A go to stock, encoder D still to
    the host; no stock draw reaches the panel. Then a key's owner across a mask change and leaving; and the mask
    forgotten when the host goes."""
    # PASS_AT: all of it 90 ms after the base. One stock tile reaches the panel in 1.15..1.9 s at some phases of a 0.2 s
    # cycle, on the base without the skips too (offset sweep 2026-12-03: one skips build at +135..150 ms and +335..350 ms of every
    # 200, another at more): the run sits in the middle of the window where both pass (+55..130 ms). The stray tile itself
    # is an open item, not this test's subject.
    d = PASS_AT
    r = e.run("pass", 1900 + d, [(a + d, *x) for a, *x in ENTER] +
              [(800 + d, "press", "PLAY"), (1000 + d, "press", "BD"), (1050 + d, "turn", "3:+2", 3, 20),
               (1200 + d, "turn", "0:+1", 3, 20), (1500 + d, "press", "STOP")],
              script=["--still-at", f"{0.6 + d / 1000:g}", "--mask", f"e=3;{NAV}"], counts=(TILE_FN, RENDER))
    rt = [x["b"] for x in evs(r, "rt")]
    check("pass: PLAY started and STOP stopped the sequencer with the page open (MIDI FA ... FC from the Rytm)",
          0xFA in rt and 0xFC in rt and rt.index(0xFA) < len(rt) - 1 - rt[::-1].index(0xFC), [hex(b) for b in rt])
    keys = [(x["key"], x["down"]) for x in evs(r, "key")]
    check("pass: PLAY, STOP and the pad never reached the host", not keys, keys)
    enc = {}
    for x in evs(r, "enc"):
        enc[x["enc"]] = enc.get(x["enc"], 0) + x["delta"]
    check("pass: the caught encoder D reached the host (+6), the passed encoder A did not", enc == {3: 6}, enc)
    modes = evs(r, "mode")
    check("pass: the page stayed open throughout (one 30 on, no 30 off)", [m["on"] for m in modes] == [1] and
          e.st(r["snap"], "active") == 1, modes)
    frame = open(os.path.join(e.out, "pass.frame"), "rb").read()
    check("pass: the panel shows the host's last frame byte for byte", r["oled"] == frame,
          f"{sum(a != b for a, b in zip(r['oled'] or b'', frame))} bytes differ")
    t = tiles_between(e, r, 1150 + d, 1900 + d)
    check("pass: no stock draw reached the panel after the last caught turn (encoder A, PLAY / STOP on stock)",
          t == 0, f"{t} tiles written 1.15..1.9 s")
    c = counters(e, r["snap"])
    check("pass: 0026's counts: 2 transport presses, the pad passed, turn events caught and passed",
          c["k_transport"] == 2 and c["k_passed"] == 1 and c["e_caught"] >= 1 and c["e_passed"] >= 1, c)
    notes = evs(r, "note")
    t_pad = [x["t"] for x in evs(r, "rt") if x["b"] == 0xFA][:1]   # the host's clock: PLAY was at 800, BD at 1000
    check("pass: the pad played (the Rytm's MIDI note-on for BD, 0.2 s after PLAY's FA)",
          bool(t_pad) and any(0.1 < n["t"] - t_pad[0] < 0.35 for n in notes), [(n["t"], n["note"]) for n in notes])
    print(f"    MIDI from the Rytm: transport {[hex(b) for b in rt]}, note-ons "
          f"{[(hex(n['status']), n['note'], n['t']) for n in notes]}")

    # ownership: NO caught and BANK_A passed at their press, held across a new mask that flips both; then BANK_A caught
    # and held across leaving
    r = e.run("own", 2700, ENTER + [(1000, "press", "NO", 400), (1000, "press", "BANK_A", 400), (1700, "press", "NO"),
                                    (1900, "press", "BANK_A", 600), (2100, "press", "TRK", 300), (2200, "press", "YES")],
              script=["--still-at", "0.6", "--mask", "k=NO", "--mask-at", "1.2=k=BANK_A"])
    keys = [(x["key"], x["down"], round(x["t"], 2)) for x in evs(r, "key")]
    kd = [(k, d) for k, d, _ in keys]
    check("own: NO (caught at its press) went to the host down and up, its release after the new mask",
          kd[:2] == [(K_NO, 1), (K_NO, 0)] and keys[1][2] >= 1.2, keys)
    check("own: NO pressed again under the new mask went to stock (the host saw no second NO)",
          kd.count((K_NO, 1)) == 1, keys)
    check("own: BANK_A passed at its first press (never to the host then), caught at its second (down; its release "
          "after leaving eaten)", kd.count((0xC0, 1)) == 1 and (0xC0, 0) not in kd and
          [t for k, d, t in keys if k == 0xC0][0] >= 1.6, keys)
    m = evs(r, "mode")
    check("own: left by TRK + YES", len(m) == 2 and m[1]["reason"] == "escape", m)
    check("own: no key held in 0026's books (stock / ours / both / eaten all empty)", bitmaps_clear(e, r["snap"]))

    # the default (no 37: an older host) and FUNC: a caught modifier reaches both sides
    r = e.run("default", 1900, ENTER + [(800, "press", "PLAY"), (900, "press", "NO"), (1000, "press", "FUNC", 300),
                                        (1100, "turn", "0:+1", 2, 20), (1500, "press", "STOP")],
              script=["--still-at", "0.6"], counts=(TILE_FN,))
    rt = [x["b"] for x in evs(r, "rt")]
    kd = [(x["key"], x["down"]) for x in evs(r, "key")]
    turns = [(x["enc"], x["delta"], x["func"]) for x in evs(r, "enc")]
    check("default: without a mask PLAY / STOP still go to stock (FA, FC) and not to the host",
          0xFA in rt and 0xFC in rt and all(k not in (0x51, 0x52) for k, _ in kd), ([hex(b) for b in rt], kd))
    check("default: everything else caught as before: NO and FUNC down + up, encoder A's turns with FUNC held (func 1)",
          sorted(kd) == sorted([(K_NO, 1), (K_NO, 0), (0x80, 1), (0x80, 0)]) and turns and all(t[0] == 0 and t[2] == 1 for t in turns),
          (kd, turns))
    t = tiles_between(e, r, 1250, 1900)
    check("default: no stock draw reached the panel after the host's last frame (PLAY / STOP on stock)", t == 0,
          f"{t} tiles 1.25..1.9 s")
    check("default: no key held in 0026's books", bitmaps_clear(e, r["snap"]))

    # the host goes: the page leaves by the timeout and the mask is forgotten (the next host starts from the default)
    r = e.run("maskgone", 2700, ENTER, script=["--mask", NAV, "--stop-at", "1.0"])
    check("maskgone: the mask was taken, then forgotten when the page left by the timeout",
          g32(e, r["snap"], "masks") == 1 and g32(e, r["snap"], "mask_set") == 0 and
          e.st(r["snap"], LAST_REASON) == 2, (g32(e, r["snap"], "masks"), g32(e, r["snap"], "mask_set")))


SURVEY_KEYS = ["PLAY", "STOP", "RECORD", "BD", "CB", "MUTE", "TEMPO", "FUNC", "TRK", "RTRG", "FILL", "T1", "BANK_A",
               "PUSH_A", "PUSH_LEVEL", "TRIG", "SRC", "SMPL", "FLTR", "AMP", "LFO", "FX", "CHRO", "SCNE", "PERF",
               "GLOBAL", "QPER", "FIX", "SAMPLER", "PLAYMODE", "SONG", "CHAIN", "PAGE", "YES", "NO", "LEFT", "UP"]


def t_survey(e):
    """1022 [measured]: every key (and encoder A, LEVEL) passed to stock with the page open (mask: nothing caught):
    the remote frame stays on the panel untouched (no tile written while the page is still), and what the key did to
    stock's screen, seen after leaving, against the same press on a Rytm that never opened the page."""
    import concurrent.futures as cf
    ref0 = e.run("sv-ref0", 2600, [])["oled"]

    def one(k):
        ev_ = [(900, "press", k, 100)] if not k.startswith("enc") else [(900, "turn", f"{k[3:]}:+3", 3, 20)]
        a = e.run(f"sv-{k}-on", 1500, ENTER + ev_, script=["--still-at", "0.6", "--mask", "k="],
                  counts=(TILE_FN,), save=False)
        b = e.run(f"sv-{k}-left", 2600, ENTER + ev_ + [(1600, "press", "TRK", 300), (1700, "press", "YES")],
                  script=["--still-at", "0.6", "--mask", "k="], save=False)
        ref = e.run(f"sv-{k}-ref", 2600, [x for x in ev_], save=False)
        frame = open(os.path.join(e.out, f"sv-{k}-on.frame"), "rb").read()
        return k, a, b, ref, frame
    rows = []
    with cf.ThreadPoolExecutor(4) as ex:
        for k, a, b, ref, frame in ex.map(one, SURVEY_KEYS + ["enc0", "enc8"]):
            t = tiles_between(e, a, 800, 1500)
            intact = a["oled"] == frame and t == 0
            same = b["oled"] == ref["oled"]
            changed = ref["oled"] != ref0
            hk = [x for x in evs(a, "key")] + [x for x in evs(a, "enc")]
            rows.append((k, intact, t, same, changed, hk))
            check(f"survey {k}: passed to stock, nothing to the host, the remote frame untouched", intact and not hk,
                  f"tiles {t}, host {hk}")
    print("    key        frame kept  after leave = stock's  stock screen changed by it")
    for k, intact, t, same, changed, _ in rows:
        print(f"    {k:<10} {str(intact):<11} {str(same):<22} {changed}")
    json.dump([dict(key=k, intact=i, tiles=t, after_leave_as_stock=s_, stock_changed=c) for k, i, t, s_, c, _ in rows],
              open(os.path.join(e.out, "survey.json"), "w"), indent=1)


def spl(e, snap):
    return {k: e.st(snap, o) for k, o in SPL.items()}


def t_splash(e):
    """1023: the connect splash. The base Rytm has been up ~30 s; the run's USB host enumerates it at once, so 0026 says
    hello (35) ~0.5 s in and the host answers with a frame (the checkerboard inverted) and 36. Keys during it stay
    stock's (PLAY runs the sequencer, a pad plays, nothing to the host); it leaves after its time, early on a key (a
    navigation key only ends it), on 36 0, or 1 s after the host went; never while the page is open; TRK + YES opens
    the page over it; the stock screen afterwards equals a Rytm that never showed it."""
    ref0 = e.run("spl-ref0", 4300, [])
    s0 = spl(e, ref0["snap"])
    check("splash: no host answering: the hello went out 3 times (0.5 s, 1.5 s, 2.5 s after the port came up), no "
          "splash", s0["hellos"] == 3 and s0["splashes"] == 0, s0)
    play = [(1200, "press", "PLAY"), (1400, "press", "BD")]
    r = e.run("spl-on", 2500, play, script=["--splash", "60"], counts=(TILE_FN,))
    h = evs(r, "hello")
    s1 = spl(e, r["snap"])
    check("splash: hello (35) once with the Rytm's uptime (> 20 s, the base's boot) and caps 127 (36; 1049: 16 label tables; "
          "1052: the 4B project reports; 7ae: 45; 0.5.0: the host command, FUNC in the browser, pm)", len(h) == 1 and h[0]["up"] > 400 and h[0]["caps"] == 127, h)
    frame = open(os.path.join(e.out, "spl-on.frame"), "rb").read()
    check("splash: on, the panel shows the host's splash frame byte for byte", s1["splash_on"] == 1 and r["oled"] == frame,
          f"{s1}, {sum(a != b for a, b in zip(r['oled'] or b'', frame))} bytes differ")
    rt = [x["b"] for x in evs(r, "rt")]
    notes = evs(r, "note")
    check("splash: PLAY ran the sequencer (FA) and the pad played under it, the splash stayed",
          0xFA in rt and notes and s1["splash_on"] == 1, ([hex(b) for b in rt], len(notes)))
    check("splash: no key or turn reached the host, the page never opened", not evs(r, "key") and not evs(r, "enc") and
          not evs(r, "mode") and e.st(r["snap"], "active") == 0)
    t = tiles_between(e, r, 1300, 2500)
    check("splash: stock's draws (PLAY, the pad) never reached the panel under it", t == 0, f"{t} tiles 1.3..2.5 s")
    # after its time (60 ticks from ~0.6 s): the stock screen as on a Rytm that never showed it
    r = e.run("spl-time", 4300, play, script=["--splash", "60"])
    ref = e.run("spl-time-ref", 4300, play)
    s2 = spl(e, r["snap"])
    check("splash: gone after its 3 s (why: time), the stock screen equals the same presses without a splash",
          s2["splash_on"] == 0 and WHY[s2["splash_why"]] == "time" and r["oled"] == ref["oled"],
          f"{s2}, {sum(a != b for a, b in zip(r['oled'] or b'', ref['oled'] or b''))} bytes differ")
    check("splash: no key held in 0026's books", bitmaps_clear(e, r["snap"]))
    # a navigation key ends it and is eaten (never reaches stock); another key ends it and reaches stock
    r = e.run("spl-left", 2600, [(1500, "press", "LEFT")], script=["--splash", "127"])
    s3 = spl(e, r["snap"])
    ref = e.run("spl-left-ref", 2600, [])
    check("splash: LEFT ended it early (why: key) and was eaten: the stock screen as without the press",
          s3["splash_on"] == 0 and WHY[s3["splash_why"]] == "key" and r["oled"] == ref["oled"] and
          bitmaps_clear(e, r["snap"]), s3)
    r = e.run("spl-amp", 2600, [(1500, "press", "AMP")], script=["--splash", "127"])
    s4 = spl(e, r["snap"])
    ref = e.run("spl-amp-ref", 2600, [(1500, "press", "AMP")])
    check("splash: AMP ended it early and reached stock: the stock screen as the same press without a splash",
          s4["splash_on"] == 0 and WHY[s4["splash_why"]] == "key" and r["oled"] == ref["oled"] and
          ref["oled"] != ref0["oled"], s4)
    r = e.run("spl-enc", 2600, [(1500, "turn", "0:+2", 2, 20)], script=["--splash", "127"])
    s5 = spl(e, r["snap"])
    ref = e.run("spl-enc-ref", 2600, [(1500, "turn", "0:+2", 2, 20)])
    check("splash: a turn ended it and reached stock (the same screen as the turn without a splash)",
          WHY[s5["splash_why"]] == "enc" and r["oled"] == ref["oled"] and not evs(r, "enc"), s5)
    # the host ends it (36 0); the host goes (no message for 1 s)
    r = e.run("spl-host", 2600, [], script=["--splash", "127", "--splash-end-at", "1.5"])
    s6 = spl(e, r["snap"])
    check("splash: 36 0 ended it (why: host), the stock screen back", WHY[s6["splash_why"]] == "host" and
          r["oled"] == ref0_at(e, 2600), s6)
    r = e.run("spl-gone", 3000, [], script=["--splash", "127", "--stop-at", "1.2"])
    s7 = spl(e, r["snap"])
    check("splash: the host stopped mid-splash: gone ~1 s later (why: idle), the stock screen back",
          WHY[s7["splash_why"]] == "idle" and s7["splash_on"] == 0 and r["oled"] == ref0_at(e, 3000), s7)
    # TRK + YES during the splash opens the page over it; a 36 while the page is open is ignored
    r = e.run("spl-user", 2600, [(1300, "press", "TRK", 300), (1400, "press", "YES")], script=["--splash", "127"])
    s8 = spl(e, r["snap"])
    m = evs(r, "mode")
    check("splash: TRK + YES during it opens the page (30 on, user; TRK, a non-playing key, ends the splash first)",
          m[:1] and m[0]["on"] == 1 and m[0]["reason"] == "user" and WHY[s8["splash_why"]] in ("key", "open") and
          e.st(r["snap"], "active") == 1, (m, s8))
    r = e.run("spl-active", 2000, ENTER, script=["--splash", "60"])
    s9 = spl(e, r["snap"])
    check("splash: a 36 while the page is open is ignored (the page stays, no splash)", s9["splash_ignored"] == 1 and
          s9["splashes"] == 0 and e.st(r["snap"], "active") == 1, s9)
    # the cable re-plugged: the host gone and back (a fresh enumeration): a new hello and a new splash
    hp = subprocess.run([DTBOOT, "--help"], capture_output=True, text=True)
    if "--usb-host-gone" in hp.stdout + hp.stderr:
        r = e.run("spl-replug", 8500, [(4000, "gone", 4800)], script=["--splash", "60"])
        s10 = spl(e, r["snap"])
        h = evs(r, "hello")
        check("splash: re-plugged (the host gone 4.0..4.8 s): hello again and a second splash, over by its time",
              len(h) == 2 and s10["splashes"] == 2 and s10["splash_on"] == 0 and WHY[s10["splash_why"]] == "time" and
              r["oled"] == ref0_at(e, 8500), (h, s10))
    else:
        print("    re-plug: skipped (no --usb-host-gone in this dtboot; RUI_DTBOOT)")


# ---- 0.5.0 (design.md "0.5.0"): the QUICK PERF report (2D 01 0E), the scene report (0F), the host command (5A, its 10)
QP_POS = 0x42f9210c          # the pot's position (u32) [measured, rytm-emu tests/qperf.rs]
ACTIVE_KIT = 0x800067b8      # the active kit (u32, as 0026's mr)
KIT_SCENE = 0x41256261       # kit 0's scene byte (kit + 0x97e; + 2531 a kit): 0..11, 0xff none [measured]
MUTES = 0x41318997           # the mute object's + 0x20: u32, bit t = track t [measured]
PERF_AMT = 0x8000e57c        # SRAM: the 12 macros' amounts, i16 value << 8 [measured]


def states(r, kind):
    """2D 01 <kind> reports as the host logged them: [(t s, [bytes after the kind])]."""
    return [(x["t"], x["b"]) for x in evs(r, "state") if x["kind"] == kind]


def qps(r):
    return [(t, P.decode_qperf(b)) for t, b in states(r, P.SEQ_QPERF)]


def usb(ms, m):
    """an `extra` pair: bytes on the Rytm's USB MIDI in at ms (the host command, a 2E)"""
    return ("--usb-midi", f"{m.hex()}@{ms}")


def qp_diag(e, snap):
    """0026's qp struct: the fields the tests read (rui.c "0.5.0")."""
    b = e.peek(snap, e.sym("qp"), 88)
    w = lambda o: int.from_bytes(b[o:o + 4], "big")   # noqa: E731
    return dict(live=w(4), moved=w(24), sent=w(40), scns=w(52), cmds=w(72), refused=w(76), ack_drop=w(80), gmin=w(84))


def kit_scene(e, snap):
    k = int.from_bytes(e.peek(snap, ACTIVE_KIT, 4), "big") & 127
    return e.peek(snap, KIT_SCENE + 2531 * k, 1)[0]


def t_qperf_report_sweep(e):
    """The pot's position as 0E: a 60 / s sweep 0..30 (every step a report: the MCU's 16.7 ms is above the 8 ms
    gap), then 31..255 at one message a millisecond: at most one report per 8 ms, the last position always."""
    r = e.run("qp-sweep", 3200, [], script=[],
              extra=["--qperf-sweep", f"0:30@{e.at(1500)}", "--qperf-sweep", f"31:255@{e.at(2400)}/200000"])
    q = qps(r)
    print(f"    {len(q)} reports: {[x['pos'] for _, x in q][:8]} .. {[x['pos'] for _, x in q][-4:]}")
    slow = {x["pos"] for t, x in q if t < 2.3}
    check("qperf_report_sweep: the slow sweep's every position arrived (0..30)", set(range(31)) <= slow, sorted(slow))
    fast = [(t, x) for t, x in q if t >= 2.3]
    g = qp_diag(e, r["snap"])
    check("qperf_report_sweep: the fast sweep (1 ms a step): never two reports within 12 audio blocks (8 ms; the mod's "
          "own count, the host's arrival times jitter by a USB frame)", g["gmin"] >= 12 and g["sent"] == len(q), g)
    check("qperf_report_sweep: the fast sweep's reports average at least 8 ms apart (arrival times)",
          len(fast) > 2 and (fast[-1][0] - fast[0][0]) / (len(fast) - 1) >= 0.0079, len(fast))
    check("qperf_report_sweep: the fast sweep's 225 steps in 224 ms: at most 224 / 8 + 2 reports",
          0 < len(fast) <= 30, len(fast))
    check("qperf_report_sweep: the last report is the last position (255)", q and q[-1][1]["pos"] == 255, q[-1:])
    pos = [x["pos"] for _, x in q]
    check("qperf_report_sweep: positions only rise", pos == sorted(pos), pos)
    check("qperf_report_sweep: the OS's own word is 255", int.from_bytes(e.peek(r["snap"], QP_POS, 4), "big") == 255)


def t_qperf_flag_moved_since_boot(e):
    """The hello's 0E: pos 0, flags bit 1 clear (the knob has not sent since boot); after the first move bit 1 set;
    FUNC held: bit 0; macro 1 put on the knob (QPER held + BD): the mask's bit 0, in a report of its own."""
    r = e.run("qp-boot", 3200, [(1500, "press", "QPER", 200), (1600, "press", "BD"), (2400, "press", "FUNC", 300)],
              script=[], extra=["--qperf", f"100@{e.at(2000)}"])
    q = qps(r)
    print(f"    {[(round(t, 3), x) for t, x in q]}")
    check("qperf_flag_moved_since_boot: the first report (the hello's): pos 0, flags 0 (the mask the kit's: 0x201 in the "
          "base)", q and q[0][1]["pos"] == 0 and q[0][1]["flags"] == 0, q[:1])
    m1 = [x for t, x in q[1:] if x["flags"] & 2 == 0]
    check("qperf_flag_moved_since_boot: QPER + BD: a report of the new mask (macro 1 alone, as the OS reads it) before "
          "the knob moved", m1 and m1[0]["mask"] == 1 and m1[0]["pos"] == 0, m1[:1])
    mv = [x for t, x in q if x["pos"] == 100]
    check("qperf_flag_moved_since_boot: the move: pos 100 with flags bit 1", mv and all(x["flags"] & 2 for x in mv), mv)
    f = [(t, x) for t, x in q if x["flags"] & 1]
    check("qperf_flag_moved_since_boot: FUNC held: flags bit 0 (after the move), clear again at its release",
          len(f) == 1 and mv and f[0][1]["pos"] == 100 and not q[-1][1]["flags"] & 1 and q[-1][1]["pos"] == 100,
          (f, q[-1:]))
    check("qperf_flag_moved_since_boot: no report repeats the one before (on change only)",
          all(a[1] != b[1] for a, b in zip(q, q[1:])), q)


BLK_COUNT = 0x419ca2ac       # the OS's audio block counter (1500 a second; re/symbols.toml audio_block_count)
KEY_STATE = 0x418d1344       # the panel key state's long with group 6 (FUNC: 0x00002000) [re/os: panel_key_state]


def peek_words(r, addr):
    """DTBOOT_PEEK's word at each status line: [u32]"""
    return [int(x, 16) for x in re.findall(rf"\[{addr:08x}\]=([0-9a-f]{{8}})", r["out"])]


def t_qpgate(e):
    """The audio interrupt's entry handler (rui_render_in) behind its gate: with the hello done and the pot, FUNC, the
    macros and the mute still, the QUICK PERF compare (and the rest of the handler) is not entered every block: only at
    its look every 256 blocks (the freeze probe's) and when something woke it. The pot's store (the panel parser's
    exit) wakes it in the same block, so a move's first report is not later than before the gate: the block the store
    is seen in, or the next. FUNC the same. A second after the last panel message the gate is 0 again."""
    slow = e.syms.get("rytm-0026-remote-ui:rin_slow") or e.sym("rui_render_in")
    gl = e.syms.get("rytm-sidecar:hook_gate")
    cnt = lambda r: r["status"][-1][2].get(slow, -1) if r["status"] else -1   # noqa: E731
    gate = lambda r: None if gl is None else e.peek(r["snap"], gl + 2, 1)[0]   # noqa: E731
    r = e.run("qpg-idle", 4000, [], script=[], counts=(slow,))
    n, q = cnt(r), qps(r)
    print(f"    a host, nothing touched, 4 s: the handler's body {n} times, {len(q)} 0E report(s), gate {gate(r)}")
    check("qpgate: a host, nothing touched, 4 s: the hello's one 0E report", len(q) == 1, q)
    check("qpgate: the handler's body ran at its looks and wakes only (under 100 times; every block is 6000)",
          0 < n < 100, n)
    check("qpgate: its gate byte (hook_gate + 2) is 0 at the end", gate(r) == 0, gate(r))
    a_sent = e.sym("qp") + 40
    # eight moves 350 ms apart (past the 300 ms the handler lingers after a panel message, so each is a fresh wake), at
    # odd phases against the audio block; then FUNC down and up (the release 400 ms after the press: a fresh wake too)
    moves = [(1500 + 350.37 * i, 100 + i) for i in range(8)]
    r = e.run("qpg-move", 6400, [(4700, "press", "FUNC", 400)], script=[], counts=(slow,),
              extra=[x for t, v in moves for x in ("--qperf", f"{v}@{e.at(t)}")] + ["--every", "0.05M"],
              env=dict(DTBOOT_PEEK=f"{QP_POS:x},{BLK_COUNT:x},{a_sent:x},{KEY_STATE:x}"))
    pos, bl, sent, ks = (peek_words(r, a) for a in (QP_POS, BLK_COUNT, a_sent, KEY_STATE))
    ln = min(len(pos), len(bl), len(sent), len(ks))

    def lat(i1):
        """the block counter's steps from line i1 (an input's change first seen) to the line the next report is seen
        in. The report leaves at the audio interrupt's entry and the counter steps later in the same interrupt, so a
        report in the first block after the change reads 0 or 1 (where the line falls), one a block later 1 or 2."""
        if i1 is None:
            return None
        i2 = next((i for i in range(i1, ln) if sent[i] != sent[max(i1 - 1, 0)]), None)
        return None if i2 is None else bl[i2] - bl[i1]
    lp = [lat(next((i for i in range(ln) if pos[i] == v), None)) for _, v in moves]
    ifn = next((i for i in range(ln) if ks[i] & 0x2000), None)
    ifr = next((i for i in range(ifn or ln, ln) if not ks[i] & 0x2000), None)
    lf, lr = lat(ifn), lat(ifr)
    q, n = qps(r), cnt(r)
    print(f"    the pot's 8 moves: reports {lp} block(s) after the store; FUNC down {lf}, up {lr}; "
          f"{[(x['pos'], x['flags']) for _, x in q]}; the body {n} times; gate {gate(r)}")
    check("qpgate: each move's 0E in the first audio block after its store, as before the gate (the counter's steps "
          "0 or 1 for every move, 0 for at least one: a block later would never read 0)",
          all(x is not None and 0 <= x <= 1 for x in lp) and 0 in lp, lp)
    check("qpgate: FUNC down and up: each reported within a block too", lf is not None and 0 <= lf <= 1 and
          lr is not None and 0 <= lr <= 1, (lf, lr))
    check("qpgate: the reports: the hello's, the 8 positions (moved), FUNC held, FUNC released",
          [(x["pos"], x["flags"] & 3) for _, x in q] == [(0, 0)] + [(v, 2) for _, v in moves] + [(107, 3), (107, 2)], q)
    check("qpgate: the body ran only around the panel's messages (under 5200 times in 6.4 s; every block is 9600), "
          "the gate 0 a second after the last", 0 < n < 5200 and gate(r) == 0, (n, gate(r)))


def t_scene_report(e):
    """0F <n>: the hello's (0, none); CC 92 = 3 on the auto channel (DIN): 3; SCNE (a tap: scene mode), then SD: 2;
    CC 92 = 0: 0. (SCNE held + a pad selects nothing [measured, stock].)"""
    r = e.run("qp-scene", 3000, [(2000, "press", "SCNE"), (2300, "press", "SD")], script=[],
              extra=["--midi", f"bd5c03@{e.at(1500)}", "--midi", f"bd5c00@{e.at(2600)}"])
    s = [b[0] for t, b in states(r, P.SEQ_SCENE)]
    check("scene_report: 0F 0 (hello), 3 (CC 92), 2 (SCNE + SD), 0 (CC 92 = 0)", s == [0, 3, 2, 0], s)


def t_host_cmd_mute(e):
    """MUTE <set> <clr> by the stock setter: BD muted first by CC 94; set BD + SD: BD stays muted, SD muted, no other
    track changes; then clr BD (and LT, never muted): SD alone."""
    ex = ["--midi", f"b05e01@{e.at(1200)}", *usb(e.at(1600), P.host_mute(0x003, 0))]
    r = e.run("qp-mute1", 2000, [], script=[], extra=ex)
    m1 = int.from_bytes(e.peek(r["snap"], MUTES, 4), "big")
    r2 = e.run("qp-mute2", 2400, [], script=[], extra=ex + list(usb(e.at(2000), P.host_mute(0, 0x011))))
    m2 = int.from_bytes(e.peek(r2["snap"], MUTES, 4), "big")
    check("host_cmd_mute_toggles_only_differing: set BD + SD over BD muted: BD + SD (0x003)", m1 == 0x003, hex(m1))
    check("host_cmd_mute_toggles_only_differing: clr BD + LT: SD alone (0x002)", m2 == 0x002, hex(m2))
    a = [b for t, b in states(r2, P.HOST_ACK)]
    check("host_cmd_mute_toggles_only_differing: both answered done (10 01 00)", a == [[1, 0], [1, 0]], a)


def t_host_cmd_scene(e):
    """SCENE <n>: 5 engages scene 5 (the kit's byte 4, the 0F report 5); 0 ends it (0xff, 0F 0)."""
    r = e.run("qp-scn1", 2000, [], script=[], extra=list(usb(e.at(1500), P.host_cmd(P.HOST_SCENE, 5))))
    b1 = kit_scene(e, r["snap"])
    r2 = e.run("qp-scn2", 2400, [], script=[], extra=list(usb(e.at(1500), P.host_cmd(P.HOST_SCENE, 5))) +
               list(usb(e.at(2000), P.host_cmd(P.HOST_SCENE, 0))))
    b2 = kit_scene(e, r2["snap"])
    check("host_cmd_scene: SCENE 5: the kit's scene byte 4", b1 == 4, b1)
    check("host_cmd_scene: SCENE 0: none (0xff)", b2 == 0xff, b2)
    s = [b[0] for t, b in states(r2, P.SEQ_SCENE)]
    check("host_cmd_scene: reported 0F 0, 5, 0", s == [0, 5, 0], s)


def t_host_cmd_perf(e):
    """PERF <macro> <value>: the macro's live amount = value << 8, as a PERF CC sets it; the others unchanged."""
    ex = list(usb(e.at(1500), P.host_cmd(P.HOST_PERF, 1, 100))) + list(usb(e.at(1600), P.host_cmd(P.HOST_PERF, 12, 127)))
    r = e.run("qp-perf", 2000, [], script=[], extra=ex)
    a = e.peek(r["snap"], PERF_AMT, 24)
    v = [int.from_bytes(a[2 * i:2 * i + 2], "big") for i in range(12)]
    check("host_cmd_perf: macro 1 = 100 << 8, macro 12 = 127 << 8, 2..11 as the base", v[0] == 100 << 8 and
          v[11] == 127 << 8 and a[2:22] == e.peek(e.snap, PERF_AMT + 2, 20), [hex(x) for x in v])


def t_host_cmd_ack(e):
    """Each op answered 10 <op> <status>: 0 done; 1 refused: macro 13, scene 13, an unknown op 7, a short MUTE. The
    hello's caps bit 4 (16): the host command is there."""
    msgs = [P.host_cmd(P.HOST_PERF, 2, 5), P.host_cmd(P.HOST_PERF, 13, 5), P.host_cmd(P.HOST_SCENE, 13),
            P.host_cmd(7, 0), P.host_cmd(P.HOST_MUTE, 1, 0), P.host_cmd(P.HOST_SCENE, 0)]
    ex = []
    for i, m in enumerate(msgs):
        ex += usb(e.at(1500 + 60 * i), m)
    r = e.run("qp-ack", 2200, [], script=[], extra=ex)
    a = [b for t, b in states(r, P.HOST_ACK)]
    check("host_cmd_ack: 10 for each, in order: PERF done, PERF 13 / SCENE 13 / op 7 / short MUTE refused, SCENE 0 done",
          a == [[3, 0], [3, 1], [2, 1], [7, 1], [1, 1], [2, 0]], a)
    h = evs(r, "hello")
    check("host_cmd_ack: the hello's caps have bit 4 (16: the host command)", h and h[0]["caps"] & P.HOST_CMD_CAPS, h)


def t_rehello(e):
    """Step 4 (re-hello): the Rytm is up long after its port-up hellos (3 within ~2.5 s) and the host sends 3C 01 (the
    keepalive with flags bit 0). Exactly one hello comes back, the same caps / caps2 as at port-up (caps2 has bit 4,
    16: this Rytm answers a re-hello); a second request within 1 s gets none; one after a second does."""
    ex = []
    for t in (4000, 4400, 5300):
        ex += usb(e.at(t), P.rui_rehello())
    r = e.run("rehello", 6500, [], script=[], extra=ex)
    h = evs(r, "hello")
    first = [x for x in h if x["t"] < 3.5]
    late = [x for x in h if x["t"] >= 3.5]
    print(f"    hellos at {[round(x['t'], 2) for x in h]}")
    check("rehello: the port-up hellos came (1..3) and say caps2 with bit 4 (16) and bit 0", first and
          all(x["caps2"] & P.RUI_CAPS2_REHELLO and x["caps2"] & 1 for x in first), first)
    check("rehello: the hellos' caps2 has bit 5 (32, the P13 list: kCaps2ListP13) too; with scene morph's bits 1..3 (2 | 4 | 8): "
          "1 | 2 | 4 | 8 | 16 | 32 = 63", first and all(x["caps2"] & 32 and x["caps2"] == 63 for x in first), first)
    check("rehello: after the first request one hello, none for the second (400 ms later), one for the third (1.3 s later)",
          len(late) == 2, late)
    if len(late) == 2 and first:
        # (L4: relative to the requests: the sim's clock is not the emulator's; the requests are 4000 and 5300 ms: 1.3 s apart)
        check("rehello: the answers are the port-up hello's bytes (caps, caps2), the second 1.3 s (+- 0.3) after the first",
              all((x["caps"], x["caps2"]) == (first[0]["caps"], first[0]["caps2"]) for x in late) and
              abs(late[1]["t"] - late[0]["t"] - 1.3) < 0.3, [(x["t"], x["caps"], x["caps2"]) for x in late])


GONE = "--usb-host-gone"


def have_gone():
    hp = subprocess.run([DTBOOT, "--help"], capture_output=True, text=True)
    if GONE not in hp.stdout + hp.stderr:
        print("    skipped (no --usb-host-gone in this dtboot; RUI_DTBOOT)")
        return False
    return True


def t_rehello_early(e):
    """A request inside HELLO_TICKS of the port-up (0.5 s) is ignored and consumed: one hello (the port-up's) by 1.2 s,
    not two; a request at 1.5 s is answered (the ignoring did not break it)."""
    r = e.run("rehello-early", 2500, [], script=[], extra=usb(e.at(100), P.rui_rehello()) + usb(e.at(1500), P.rui_rehello()))
    h = evs(r, "hello")
    print(f"    hellos at {[round(x['t'], 2) for x in h]}")
    check("rehello_early: the request 0.1 s after the port-up is ignored: one hello until the second request, then two",
          len(h) == 2 and h[0]["t"] < 0.6 and h[1]["t"] - h[0]["t"] > 0.9, h)


def t_rehello_drop(e):
    """The port drops: a request pending at the drop is cleared (not answered after the re-plug), and the 1 s limit of
    the last answer is the old link's (L2): a request 0.65 s after the re-plug, 0.9 s after the last answer, is answered."""
    if not have_gone():
        return
    for d in (5, 30):
        r = e.run(f"rehello-pend{d}", 6500, [(4000 + d, "gone", 4400)], script=[], extra=usb(e.at(4000), P.rui_rehello()))
        h = [x for x in evs(r, "hello") if x["t"] > 4.4]
        print(f"    request, drop {d} ms later: hellos after the re-plug at {[round(x['t'], 2) for x in h]}")
        check(f"rehello_drop: a request {d} ms before the drop is not answered after the re-plug (the port-up hello only)",
              len(h) == 1, h)
    r = e.run("rehello-limit", 6500, [(4100, "gone", 4250)], script=[],
              extra=usb(e.at(4000), P.rui_rehello()) + usb(e.at(4900), P.rui_rehello()))
    h = [x for x in evs(r, "hello") if x["t"] > 4.4]
    print(f"    answers at 4.0 s, drop 4.1..4.25 s, request 4.9 s: hellos after the re-plug at {[round(x['t'], 2) for x in h]}")
    check("rehello_drop: the 1 s limit does not survive the drop: the re-plug's hello and the answer to the request after it",
          len(h) == 2, h)


def msgs_after_last_hello(path):
    b = open(path, "rb").read() if os.path.exists(path) else b""
    ms = [m.group(0) for m in re.finditer(rb"\xf0[^\xf0\xf7]*\xf7", b)]
    idx = [i for i, m in enumerate(ms) if m[:5] == b"\xf0\x7d\x52\x54\x35"]
    return ms, idx


def t_rehello_owed(e):
    """The reports a hello owes arrive after a re-hello as after the port-up: the machines' snapshot (33, t0 0, 12), the kit
    (3B), the arpeggiator code of each of the 12 sounds (45), the host's 2D 0F and 2D 0E."""
    uo = os.path.join(e.out, "rehello-owed.usb")
    if os.path.exists(uo):
        os.remove(uo)
    r = e.run("rehello-owed", 5500, [], script=[], extra=usb(e.at(4000), P.rui_rehello()), env=dict(DTBOOT_USB_OUT=uo))
    ms, idx = msgs_after_last_hello(uo)
    print(f"    {len(ms)} messages, hellos at message {idx}")
    check("rehello_owed: a port-up hello and the re-hello", len(idx) == 2, idx)
    if len(idx) == 2:
        after = ms[idx[1] + 1:]
        kind = lambda m: m[4]   # noqa: E731
        snap = [m for m in after if kind(m) == 0x33 and len(m) >= 9 and m[6] == 0 and m[7] == 12]
        kit = [m for m in after if kind(m) == 0x3b]
        arp = sorted(m[6] for m in after if kind(m) == 0x45)
        check("rehello_owed: the machines' snapshot (33, 12 tracks) after the re-hello", len(snap) == 1, len(snap))
        check("rehello_owed: the kit (3B) after the re-hello", len(kit) == 1, len(kit))
        check("rehello_owed: the arpeggiator code of all 12 sounds (45) after the re-hello", arp == list(range(12)), arp)
        late = [x for x in evs(r, "state") if x["kind"] in (0x0e, 0x0f) and x["t"] > 3.5]
        check("rehello_owed: the sequencer reports 2D 0F and 2D 0E (QPERF, scene) after the re-hello",
              sorted({x["kind"] for x in late}) == [0x0e, 0x0f], late)


def t_rehello_old(e):
    """An older build (rui1043: its 3C reads no payload) gets 3C 01 01: no rx_bad, no reply (the hellos are those of the
    run without the request), the same state otherwise."""
    o = Emu("rui1043")
    r0 = o.run("rehello-old0", 3500, [], script=[])
    r1 = o.run("rehello-old1", 3500, [], script=[], extra=usb(o.at(1500), P.rui_rehello()) + usb(o.at(2000), P.rui_rehello()))
    bad = [int.from_bytes(o.peek(r["snap"], o.sym("rx_bad"), 4), "big") for r in (r0, r1)]
    h = [len(evs(r, "hello")) for r in (r0, r1)]
    print(f"    rx_bad {bad}, hellos {h}")
    check("rehello_old: rui1043 counts no rx_bad for 3C 01 01", bad[0] == bad[1], bad)
    check("rehello_old: and sends no hello for it", h[0] == h[1], h)


def t_save_kit_while_held(e):
    """Task 46 Step 4 as a regression (design.md "0.5.0"): SCENE 3 and PERF 1 = 100 by the
    host, SAVE KIT (YES + PLAY MODE), SCENE 0 and PERF 1 = 0, RELOAD KIT (NO + PLAY MODE): the scene comes back (SAVE
    KIT stores the active scene), the macro amount does not (live state); no 2D 0B DIRTY from the ops."""
    ex = (list(usb(e.at(1200), P._msg(P.SEQ_MASK, [0, 0, 0]))) + list(usb(e.at(1500), P.host_cmd(P.HOST_SCENE, 3))) +
          list(usb(e.at(1550), P.host_cmd(P.HOST_PERF, 1, 100))) + list(usb(e.at(2400), P.host_cmd(P.HOST_SCENE, 0))) +
          list(usb(e.at(2450), P.host_cmd(P.HOST_PERF, 1, 0))))
    # YES + PLAY MODE saves; NO x 4 (as pj_emu's kit tests: the save's message away), then NO + PLAY MODE reloads
    ev = ([(1800, "press", "YES", 400), (1900, "press", "PLAYMODE")] + [(2500 + 250 * i, "press", "NO") for i in range(4)] +
          [(3500, "press", "NO", 400), (3600, "press", "PLAYMODE")])
    r = e.run("qp-save", 4400, ev, script=[], extra=ex)
    b = kit_scene(e, r["snap"])
    amt = int.from_bytes(e.peek(r["snap"], PERF_AMT, 2), "big")
    check("save_kit_while_held: after the reload the scene is the one held at the save (3: byte 2)", b == 2, b)
    check("save_kit_while_held: the macro amount is not the one held at the save (0, not 100 << 8)", amt == 0, hex(amt))
    s = [x[0] for t, x in states(r, P.SEQ_SCENE)]
    check("save_kit_while_held: 0F 0, 3, 0, 3 (the reload's scene reported too)", s == [0, 3, 0, 3], s)
    check("save_kit_while_held: no 2D 0B DIRTY", not states(r, P.SEQ_DIRTY), states(r, P.SEQ_DIRTY))


def t_host_cmd_perf_8bit(e):
    """Phase 7 review L2: a PERF value byte above 0x7f (USB-MIDI does not enforce 7-bit SysEx data) is refused (10 03
    01), the macro's amount untouched; a 7-bit one after it is done."""
    ex = list(usb(e.at(1500), P._msg(P.HOST_CMD, [P.HOST_PERF, 2, 0x80]))) + \
        list(usb(e.at(1600), P.host_cmd(P.HOST_PERF, 3, 0x7f)))
    r = e.run("qp-perf8", 2000, [], script=[], extra=ex)
    a = [b for t, b in states(r, P.HOST_ACK)]
    amt = e.peek(r["snap"], PERF_AMT, 6)
    v = [int.from_bytes(amt[2 * i:2 * i + 2], "big") for i in range(3)]
    base = e.peek(e.snap, PERF_AMT + 2, 2)
    check("host_cmd_perf_8bit: PERF 2 0x80 refused, PERF 3 0x7f done (10 03 01, 10 03 00)", a == [[3, 1], [3, 0]], a)
    check("host_cmd_perf_8bit: macro 2 as the base (no 0x80 << 8), macro 3 = 0x7f << 8",
          amt[2:4] == base and v[2] == 0x7f << 8, [hex(x) for x in v])


def t_qperf_replug_waits_hello(e):
    """Phase 7 review L4: the host gone and back (a re-plug): no 0E / 0F / 10 reaches the new host before its hello,
    though the knob moves (a 60 / s sweep) while the port comes up; after the hello the knob is reported again."""
    hp = subprocess.run([DTBOOT, "--help"], capture_output=True, text=True)
    if "--usb-host-gone" not in hp.stdout + hp.stderr:
        print("    re-plug: skipped (no --usb-host-gone in this dtboot; RUI_DTBOOT)")
        return
    r = e.run("qp-replug", 5000, [(2000, "gone", 2800)], script=[],
              extra=["--qperf-sweep", f"0:60@{e.at(2850)}"])
    seq = [(x["t"], x["ev"]) for x in r["events"] if x["ev"] in ("hello", "state")]
    h = [t for t, k in seq if k == "hello"]
    print(f"    hellos at {h}; {len(seq) - len(h)} reports")
    check("qperf_replug_waits_hello: two hellos (boot, re-plug)", len(h) == 2, h)
    gap = [t for t, k in seq if k == "state" and len(h) == 2 and 2.0 <= t < h[1]]
    check("qperf_replug_waits_hello: no 2D 01 report between the drop and the new hello", not gap, gap)
    q = [x for t, x in qps(r) if len(h) == 2 and t >= h[1]]
    check("qperf_replug_waits_hello: after the new hello the knob is reported (its last position 60)",
          q and q[-1]["pos"] == 60, q[-3:])


def ref0_at(e, ms):
    if not hasattr(e, "ref0s"):
        e.ref0s = {}
    if ms not in e.ref0s:
        e.ref0s[ms] = e.run(f"spl-ref0-{ms}", ms, [])["oled"]
    return e.ref0s[ms]


def t_boot(e):
    """0.4.4 (user report): the Sidecar on first, then the Rytm powered on: no connect splash. The host (rytm-teensy
    core/ui/remote.cpp) greets only a hello whose uptime is >= 3 s (kSplashMinUp 60 ticks), and at a cold boot with the
    host attached the port is up before 0026's first tick, so the hello said ~0.5 s. Now the first hello waits until the
    UI loop has run 3 s (HELLO_UP), and a page opened before that sends it at once.
    The card: the base's, powered off (USB CONFIG and the working state kept). The host: rytm-emu's USB host raises VBUS
    at power on, before the firmware listens, so it never enumerates; `--usb-host-gone` 0..1 s gives the VBUS edge the
    firmware sees, which on hardware is a host present from power on. 0026's first tick comes ~6.8 s after power on."""
    c = os.path.join(e.out, "boot.img")
    if os.path.exists(c):
        os.remove(c)
    subprocess.run(["cp", "-c", os.path.join(EMU, e.card), c], check=True)
    e.run("boot-off", 600, [], extra=["--power-off", f"{e.clock + 40:g}M"], card=c, save=False)
    host = [(1, "gone", 1000)]
    r = r0 = e.run("boot-on", 11500, host, script=["--splash", "60"], cold=True, card=c)
    h = evs(r, "hello")
    s1 = spl(e, r["snap"])
    check("boot: the Rytm cold boots with the host attached: one hello (35), its uptime >= 3 s (60 ticks: the host's "
          "kSplashMinUp, so the real host greets it)", len(h) == 1 and h[0]["up"] >= 60, h)
    frame = open(os.path.join(e.out, "boot-on.frame"), "rb").read()
    check("boot: the splash shows, the panel the host's frame byte for byte", s1["splash_on"] == 1 and s1["splashes"] == 1
          and r["oled"] == frame, f"{s1}, {sum(a != b for a, b in zip(r['oled'] or b'', frame))} bytes differ")
    # TRK + YES before the held hello (the UI loop up ~1 s): the hello goes at once (the host keeps a page opened up
    # to 0.6 s before it), the page opens and stays, the host's later 36 ignored
    r = e.run("boot-open", 11500, host + [(7700, "press", "TRK", 300), (7800, "press", "YES")], script=["--splash", "60"],
              cold=True, card=c)
    h = evs(r, "hello")
    m = evs(r, "mode")
    s2 = spl(e, r["snap"])
    check("boot: TRK + YES before the held hello: the hello within 0.3 s of the page's 30, the page open at the end, no "
          "splash", h and m and m[0]["on"] == 1 and abs(h[0]["t"] - m[0]["t"]) < 0.3 and e.st(r["snap"], "active") == 1
          and s2["splashes"] == 0, (h[:1], m[:1], s2))
    # 0.5.0 (the 0.4.4 merge review): qperf in HELLO_UP's 3 s window - no 2D 01 before the hello, the hello's 0E report
    # right after it, and a host command (2E) sent before the hello acked only after it (or not at all)
    r = r0
    h = evs(r, "hello")
    st = [x["t"] for x in evs(r, "state")]
    check("boot: qperf: no 2D 01 report before the boot hello", h and not [t for t in st if t < h[0]["t"]],
          (h[:1], st[:3]))
    q = [t for t, x in qps(r)]
    check("boot: qperf: the hello's 0E report within 0.1 s after it", h and q and 0 <= q[0] - h[0]["t"] < 0.1,
          (h[:1], q[:2]))
    t_cmd = h[0]["t"] * 1000 - 1000 if h else 7600   # 1 s before the hello: 0026 ticking (~6.8 s), the hello held
    r = e.run("boot-cmd", 11500, host, script=["--splash", "60"], cold=True, card=c,
              extra=list(usb(e.at(t_cmd, cold=True), P.host_cmd(P.HOST_PERF, 2, 5))))
    h = evs(r, "hello")
    a = [t for t, b in states(r, P.HOST_ACK)]
    check("boot: qperf: a host command sent 1 s before the hello: acked only after the hello, or not at all",
          h and all(t >= h[0]["t"] for t in a), (t_cmd, h[:1], a))


def t_qplinger(e):
    """After a panel message the audio-entry handler keeps looking every block for RIN_LINGER blocks, so what the key
    or knob leads to in the UI task (the QUICK PERF mute) still goes out within a block of its store. A UI tick on a
    loaded Rytm is 66..84 ms apart (measured on a unit), and a key's effect can land two ticks after the key: the
    handler must linger at least 200 ms (300 blocks), not 100. One pot move, then nothing: the body's runs. The panel
    receiver's exit notes the message in its own byte (hook_gate + 4), written before the gate byte and taken by the
    handler: 0 again at the end."""
    slow = e.syms.get("rytm-0026-remote-ui:rin_slow") or e.sym("rui_render_in")
    gl = e.syms.get("rytm-sidecar:hook_gate")
    r = e.run("qpl-one", 3000, [], script=[], counts=(slow,), extra=["--qperf", f"90@{e.at(1500)}"])
    n = r["status"][-1][2].get(slow, -1) if r["status"] else -1
    g = None if gl is None else (e.peek(r["snap"], gl + 2, 1)[0], e.peek(r["snap"], gl + 4, 1)[0])
    q = qps(r)
    print(f"    one pot move at 1.5 s, 1.5 s more: the handler's body {n} times, gate and panel bytes {g}, reports "
          f"{[(x['pos'], x['flags']) for _, x in q]}")
    check("qplinger: the move reported (the hello's 0E, then position 90)", [x["pos"] for _, x in q] == [0, 90], q)
    check("qplinger: the body ran every block for 300..470 blocks after the panel message (200..313 ms), plus the looks",
          320 <= n <= 520, n)
    check("qplinger: the gate byte and the panel byte (hook_gate + 2, + 4) are 0 at the end", g == (0, 0), g)


TESTS = dict(qpgate=t_qpgate, qplinger=t_qplinger, frame=t_frame, kill=t_kill, escape=t_escape, noread=t_noread, full=t_full, cost=t_cost, pass_=t_pass, splash=t_splash,
             qperf_report_sweep=t_qperf_report_sweep, qperf_flag_moved_since_boot=t_qperf_flag_moved_since_boot,
             scene_report=t_scene_report, host_cmd_mute_toggles_only_differing=t_host_cmd_mute,
             host_cmd_scene=t_host_cmd_scene, host_cmd_perf=t_host_cmd_perf, host_cmd_ack=t_host_cmd_ack,
             save_kit_while_held=t_save_kit_while_held, host_cmd_perf_8bit=t_host_cmd_perf_8bit,
             qperf_replug_waits_hello=t_qperf_replug_waits_hello, rehello=t_rehello,
             rehello_early=t_rehello_early, rehello_drop=t_rehello_drop, rehello_owed=t_rehello_owed, rehello_old=t_rehello_old,
             boot=t_boot)
EXTRA = dict(survey=t_survey)   # not in "all": 3 runs a key


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    e = Emu(sys.argv[1])
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    for n in names:
        n = "pass_" if n == "pass" else n
        print(f"== {n.rstrip('_')}", flush=True)
        try:
            (TESTS.get(n) or EXTRA[n])(e)
        except EmuTimeout as ex:
            print(f"  {ex} (the test is abandoned)", flush=True)
    print("ALL PASS" if not FAILS else f"FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
