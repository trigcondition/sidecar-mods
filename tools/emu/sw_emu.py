#!/usr/bin/env python3
"""Emulator tests of 0026's slot read (sw; mods/0026-remote-ui/design.md "sw: the slot read") and the hello's room:
the host's 5A 01 66 (slot info, in any transport state) / 5A 01 67 (slot pull, stopped only), answered 2D 01 66 / 67
by the UI task, and the hello's layout byte and caps3 (docs/HELLO-OPS.md).

    .venv/bin/python tools/emu/sw_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a rui build (OS 1.74) with its base from tools/emu/us_base.sh TAG. Runs as lm_emu.py does (a Sidecar host that
speaks; the Rytm's USB MIDI out read back); the sample table is poked (lag_emu.sample_pokes: eight waves, slots 1..127)
plus a few slots of our own (SPECIAL). The expected values are computed here from the snapshot's memory, as the host's
core/mod/rytm_slotwire.h computes them (CRC-32 of the little-endian image).
  hello    the hello is 13 bytes: caps 127, caps2 63 as before, then layout 2 and caps3 bit 0 (the slot read); a
           re-hello the same bytes; an old reader (4 data bytes) reads the same caps and caps2.
  oldhost  the Sidecar host's engine core (RYTM_TEENSY: core/build/libcore.dylib, sim/rui_link.py) as the host: it
           takes the longer hello as before (a hello counted, the splash sent, no bad message).
  info     slot info: lengths and fingerprints equal what the memory holds (waves, an empty slot, a long sample, short
           ones, one outside the DDR refused); the stock hash row always (20 bytes a slot), a reserved fifth request
           byte ignored; gen and flags 0 (not busy); a range past slot 127 or slot 0 refused (2); a malformed request
           refused through 2D 10 66 1.
  pull     slot pull: the chunk's bytes equal the memory (little-endian), its CRC, offset, frames and slot echoed;
           the last chunk of a sample; past the end and a bad length refused (3); an empty slot and slot 0 refused (2);
           a malformed request refused through 2D 10 67 1.
  id       the request's id echoed (0, 1, 127); two requests in one tick: only the newer answered.
  playing  playing: info answered without fingerprints (flags bit 1, every fp 0; frames and the stock rows as
           stopped), pull refused (1); paused: pull refused too; after STOP both answered with fingerprints; PLAY in
           the middle of a long info (it spans ticks) still answers it, without fingerprints.
  gen      the load generation (real files, the base TAGw): answers with no change between them carry one gen, not
           busy; a file loaded into another slot by the stock browser while slot 2 is pulled moves gen and the next
           answer says busy (0.5 s); an info running across the load (under way before the YES and after slot 3's
           entry changed, seen in the same run cut there) is refused busy (4); after it one new gen, not busy.
  replace  the stock browser loads file 4 over file 3 in slot 3 while slot 3 is pulled all through it (the two files
           differ at every window pulled): every pull is all old or all new bytes (or refused 2), new bytes only with
           the new gen, the first of them busy; after it one new gen. (In the emulator no pull has landed inside the
           loader's copy: what a pull there would see is not shown.)
  rewrite  a slot's sample bytes rewritten in place (same pointer and length, test pokes between a read's pulls): the
           pulls carry the new bytes with the same gen, not busy; the closing info has the same frames, stock hash and
           size; its fp differs only when the bytes lie in the fingerprint's reads (in the first 4 KB: it does; between
           two windows: the closing info equals the opening one, the change is not seen by the slot read).
  swap     slots' contents (table entries and stock rows) swapped 8 apart, 16 apart, and three reordered, each from the
           same snapshot: gen moves by one each time (busy); unchanged, it stays.
  ring     pulls asked just after stock pattern dumps: an answer waits while a dump goes out (sw.busy counts the
           tries) and goes out after it, once and whole; every dump stays whole.
  drop     the port drops (--usb-host-gone) while a long info is under way (seen in the same run cut at the drop):
           a brown-out the UI ticks see, and one shorter than a UI tick, the host asking for the hello when it is
           back (3C); no answer to the info after the link is back; a new one after the new hello is answered.
  wav      real files (the base TAGw of tools/emu/lag_base.sh): lag_emu's first four WAVs loaded by the stock browser;
           each slot's memory is the stored file's PCM from the pointer on (the +Drive file: a 64-byte header, the
           PCM as the uploader converted it, 16 bytes after it), the info's frames and fingerprint are over that PCM
           only, the stock row's size is the file's, and pulls give its bytes.
  cost     (named only; the timing emulator with its function probe, else "SKIP: cost: not run ..." and exit 2, never
           ALL PASS; the figures also go to build/suites/sw-cost-TAG.log) the audio interrupt's instructions a call with
           pulls served all through the window equal those of the same window without them (+-10 of about 47000, as
           many calls), and
           with 8 infos of 16 long samples at the uncached alias (a host's startup scan) against a quiet window of the
           same length, on the idle base and project A stopped: the slot read adds nothing to the audio interrupt. With
           the infos, sw_tick's longest call (wall time, interrupts included) at most TICK_MAX_US: the UI task is not held
           up. SW_REF=TAG2 (a base built from the line before the slot read): the same windows on that build, equal too.
  costlock (named only) cost with the I-cache half lock on: the host's 5A 01 64 1 at the start of every run, so the
           slot read runs from the two unlocked ways; the same checks and bars, the timing emulator with the lock in its
           tags (RYTM_EMU_TIMING = emu-icache-timing: its timing log says the lock is on with at least 252 lines);
           the figures go to build/suites/sw-costlock-TAG.log. Run cost on the same timing emulator to compare.
  costlock1 (named only) costlock with the lock's second table (5A 01 64 1 1); build/suites/sw-costlock1-TAG.log.
"""
import json
import os
import re
import socket
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)
import time
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U         # noqa: E402
import skips_emu as S      # noqa: E402
import lag_emu as L        # noqa: E402
from us_emu import Emu, elek_sym, ck   # noqa: E402

T0 = 300                   # M after a run's start: the first request (the run's port-up hello is out at ~100 M)
GAP = 40                   # M between requests (0.2 s: 4 UI ticks)
IGAP = 250                 # M after an info of 16 long slots (1.25 s: it reads one long slot a tick)
TAB, ROW = 0x41329e70, 0x41940cd0
SW = dict(req=0, op=24, pend=48, infos=52, pulls=56, nacks=60, playing=64, sent=68, busy=72, drops=76, bad=80,
          bytes=84, gen=972, busyn=988, tbusy=992)   # rui.c's sw (the fields peeked; its _Static_assert keeps them)
IMG = 0x40010000           # code in the MAIN OS image: nonzero bytes to stand for a long sample
SPECIAL = {                # slot: (pointer, frames); "off": the OFF sample's entry (an empty slot)
    117: (IMG + 0x100, 40000),
    118: (IMG + 0x40002, 21),    # 42 bytes: under one 64-byte window, under 4 KB
    119: (IMG + 0x8000, 1),
    120: ("off", None),
    121: (IMG, 150001),          # 300002 bytes: the windows fall on odd offsets
    122: (IMG + 1, 100),          # odd pointer: refused (frames 0)
}


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "big")


def r35(p):
    p = bytes(p[:5]).ljust(5, b"\0")    # (a short field reads as its bytes and zeros: the length checks say so)
    return sum((p[i] & 0x7f) << (7 * i) for i in range(5)) & 0xffffffff


def info_req(rid, first, count, flags=None):
    return bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x66, rid, first, count] + ([flags] if flags is not None else [])
                 + [0xf7])


def pull_req(rid, slot, off, n):
    return bytes([0xf0, 0x7d, 0x52, 0x54, 0x5a, 0x01, 0x67, rid, slot] + [off >> (7 * i) & 0x7f for i in range(5)] +
                 [n & 0x7f, n >> 7 & 0x7f, 0xf7])


def answers(e, op):
    """the 2D 01 <op> messages of the last run, decoded"""
    out = []
    for m in e.sent:
        if len(m) < 10 or m[4] != 0x2d or m[5] != 1 or m[6] != op:
            continue
        b = m[7:-1]
        d = dict(status=b[0], id=b[1], raw=m)
        if b[0]:
            if op == 0x67:
                d["slot"] = b[2] if len(b) > 2 else None
            d["len"] = len(b)
        elif op == 0x66:
            d.update(first=b[2], count=b[3], gen=r35(b[4:9]), flags=b[9], slots=[])
            w = (len(b) - 10) // max(1, b[3])
            d["w"] = w
            for i in range(b[3]):
                q = b[10 + w * i:10 + w * (i + 1)]
                d["slots"].append(dict(frames=r35(q), fp=r35(q[5:]), hash=r35(q[10:]), size=r35(q[15:])))
            d["ok_len"] = (len(b) - 10) == w * b[3] and w == 20
        else:
            d.update(slot=b[2], off=r35(b[3:]), frames=b[8] | b[9] << 7, crc=r35(b[10:]), gen=r35(b[15:20]),
                     flags=b[20])
            raw, pk, good = bytearray(), b[21:], True
            for i in range(0, len(pk), 8):
                g = pk[i:i + 8]
                if len(g) < 2:
                    good = False
                    break
                top = g[-1]
                for j in range(len(g) - 1):
                    raw.append(g[j] | ((top >> j & 1) << 7))
            d.update(data=bytes(raw), unpacked=good)
        out.append(d)
    return out


def refusals(e, op):
    return [m[8] for m in e.sent if len(m) == 10 and m[4] == 0x2d and m[5] == 1 and m[6] == 0x10 and m[7] == op]


def pokes(e):
    """the eight waves (lag_emu) and SPECIAL's entries"""
    pk = L.sample_pokes()
    off0 = e.peek(e.snap, TAB, 16)
    for s, (a, n) in SPECIAL.items():
        ent = off0 if a == "off" else a.to_bytes(4, "big") + (0xBB800000).to_bytes(4, "big") + n.to_bytes(4, "big") + \
            (0x40000000).to_bytes(4, "big")
        for i in range(0, 16, 4):
            pk += ["--poke", f"{TAB + 16 * s + i:x}={ent[i:i + 4].hex()}"]
    return pk


def entry(e, snap, s):
    b = e.peek(snap, TAB + 16 * s, 16)
    return u32(b), u32(b, 8)


def le_image(e, snap, a, frames, off=0, n=None):
    """the little-endian byte image of frames [off, off + n) of the big-endian samples at a"""
    n = frames - off if n is None else n
    be = e.peek(snap, a + 2 * off, 2 * n)
    return bytes(be[i ^ 1] for i in range(len(be)))


def fingerprint(img):
    """core/mod/rytm_slotwire.h fingerprint() over a little-endian image"""
    n = len(img)
    if not n:
        return 0
    edge, win = min(n, 4096), min(n, 64)
    c = zlib.crc32(img[:edge])
    c = zlib.crc32(img[n - edge:], c)
    for k in range(64):
        o = (n - win) * k // 63
        c = zlib.crc32(img[o:o + win], c)
    return c


def expect(e, snap, s, cache):
    """(frames, fp) the host must get for slot s: (0, 0) for an empty slot or one the Rytm must refuse"""
    a, n = entry(e, snap, s)
    a0, _ = entry(e, snap, 0)
    if a == a0 or not n or a & 1 or a < 0x40000000 or a + 2 * n > 0x50000000:
        return 0, 0
    if (a, n) not in cache:
        # the fingerprint reads only the edges and the windows: fetch those, not the whole sample
        img_n = 2 * n
        if img_n <= 16384:
            img = le_image(e, snap, a, n)
        else:
            img = bytearray(img_n)
            parts = [(0, 4096), (img_n - 4096, 4096)] + [((img_n - 64) * k // 63, 64) for k in range(64)]
            for o, m in parts:
                lo, hi = o & ~1, min(img_n, (o + m + 1) & ~1)
                be = e.peek(snap, a + lo, hi - lo)
                for i in range(lo, hi):
                    img[i] = be[(i ^ 1) - lo]
            img = bytes(img)
        cache[(a, n)] = (n, fingerprint(img))
    return cache[(a, n)]


def t_hello(e):
    """the 13-byte hello: caps and caps2 as before, layout 2, caps3 bit 0; a re-hello the same; an old reader"""
    s = e.run("sw-hello", 500, [(300, "usb", bytes.fromhex("f07d52543c0101f7"))], save=True)
    hs = [m for m in e.sent if len(m) > 4 and m[4] == 0x35]
    print(f"    hellos: {[m.hex() for m in hs]}")
    ck("hello: hellos came (the run's port-up and the re-hello's answer)", len(hs) >= 2, len(hs))
    ck("hello: each is 13 bytes: 35 01 <up> <up> <caps> <caps2> <layout> <caps3> F7", all(len(m) == 13 for m in hs),
       [len(m) for m in hs])
    ck("hello: caps 127 and caps2 63 as before", all(m[8] == 127 and m[9] == 63 for m in hs), [(m[8], m[9]) for m in hs])
    ck("hello: layout 2 (caps3 follows), caps3 bit 0 (the slot read)", all(len(m) == 13 and m[10] == 2 and m[11] & 1
                                                                          for m in hs), [m[10:12].hex() for m in hs])
    old = [(b[2], b[3] if len(b) >= 4 else 0) for b in (m[6:-1] for m in hs)]
    ck("hello: an old reader (caps from 3 data bytes, caps2 from 4, the rest ignored) reads 127 and 63",
       all(x == (127, 63) for x in old), old)
    ck("hello: the re-hello's answer is the port-up's bytes but the uptime", len(hs) >= 2 and
       hs[-1][8:] == hs[0][8:], [m[8:].hex() for m in hs])
    ck("hello: the slot read's state is the one struct `sw` in the build", elek_sym(e, "rytm-0026-remote-ui:sw") is not None)


def t_oldhost(e):
    """the Sidecar host's engine core takes the longer hello as before"""
    teensy = os.path.abspath(U.TEENSY)
    link, lib = os.path.join(teensy, "sim", "rui_link.py"), os.path.join(teensy, "core", "build", "libcore.dylib")
    ok = os.path.exists(link) and os.path.exists(lib)
    ck("oldhost: the engine core is built (RYTM_TEENSY: sim/rui_link.py, core/build/libcore.dylib)", ok, teensy)
    if not ok:
        return
    so = socket.socket()
    so.bind(("127.0.0.1", 0))
    port = so.getsockname()[1]
    so.close()
    od = os.path.join(e.tmp, "oldhost")
    os.makedirs(os.path.join(od, "corecard"), exist_ok=True)
    log, txt = os.path.join(od, "link.jsonl"), os.path.join(od, "link.txt")
    with open(txt, "w") as lt:
        lp = subprocess.Popen([sys.executable, link, "--link", f"127.0.0.1:{port}", "--card", os.path.join(od, "corecard"),
                               "--log", log], stdout=lt, stderr=subprocess.STDOUT, cwd=teensy)
        try:
            t0 = time.time()
            while "ready" not in open(txt).read():
                if time.time() - t0 > 60 or lp.poll() is not None:
                    ck("oldhost: the engine core's link started", False, open(txt).read()[-300:])
                    return
                time.sleep(0.05)
            e.run("sw-oldhost", 700, host=False, extra=["--ob-link", f"127.0.0.1:{port}"])
            try:
                lp.wait(timeout=60)
            except subprocess.TimeoutExpired:
                lp.kill()
        finally:
            if lp.poll() is None:
                lp.kill()
    evs = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
    hel = [x for x in evs if x.get("rx") == "0x35"]
    st = next((x["stats"] for x in evs if "stats" in x), None)
    spl = [x for x in evs if x.get("tx") == "0x36"]
    print(f"    the core's hellos {hel[:3]}, splashes sent {len(spl)}, stats {st}")
    hs = [m for m in e.sent if len(m) > 4 and m[4] == 0x35]
    ck("oldhost: the Rytm sent the 13-byte hello", hs and all(len(m) == 13 for m in hs), [len(m) for m in hs])
    ck("oldhost: the core read the hello: up and caps 127", hel and all(x.get("caps") == 127 for x in hel), hel[:3])
    ck("oldhost: the core counted it (stats hellos >= 1) and no bad message (stats bad 0)",
       st is not None and len(st) >= 22 and st[20] >= 1 and st[11] == 0, st)
    ck("oldhost: the core greeted it with its splash (36), as a hello from a Rytm up for a while", len(spl) >= 1, len(spl))


def t_info(e):
    """slot info equals the memory; the stock hash row; refusals"""
    ev = [(T0, "usb", info_req(5, 1, 16)), (T0 + IGAP, "usb", info_req(6, 112, 16, 1)),
          (T0 + 2 * IGAP, "usb", info_req(7, 120, 9)), (T0 + 2 * IGAP + GAP, "usb", info_req(8, 0, 4)),
          (T0 + 2 * IGAP + 2 * GAP, "usb", info_req(9, 1, 17)), (T0 + 2 * IGAP + 3 * GAP, "usb", info_req(10, 127, 1, 1)),
          (T0 + 2 * IGAP + 4 * GAP, "usb", bytes.fromhex("f07d52545a016601f7"))]
    s = e.run("sw-info", T0 + 2 * IGAP + 6 * GAP, ev, save=True, extra=pokes(e))
    a = answers(e, 0x66)
    print(f"    answers: {[(x['id'], x['status'], x.get('count')) for x in a]}")
    by = {x["id"]: x for x in a}
    ck("info: one answer to each request (ids 5..10)", sorted(by) == list(range(5, 11)) and len(a) == 6,
       [x["id"] for x in a])
    cache = {}
    for rid, first, count in ((5, 1, 16), (6, 112, 16), (10, 127, 1)):
        x = by.get(rid)
        ok = x and x["status"] == 0 and x["first"] == first and x["count"] == count and x["ok_len"]
        ck(f"info {rid}: answered 0 for slots {first}..{first + count - 1}, 20 bytes a slot", ok,
           x and (x["status"], x.get("first"), x.get("count"), x.get("w")))
        if not ok:
            continue
        ck(f"info {rid}: a gen, flags 0 (not busy, fingerprints read)", x["gen"] >= 1 and x["flags"] == 0,
           (x["gen"], x["flags"]))
        bad = []
        for i, q in enumerate(x["slots"]):
            sl = first + i
            fr, fp = expect(e, s, sl, cache)
            if (q["frames"], q["fp"]) != (fr, fp):
                bad.append((sl, q, (fr, fp)))
            row = e.peek(s, ROW + 16 * sl, 16)
            if (q["hash"], q["size"]) != (u32(row, 4), u32(row, 8)):
                bad.append((sl, "row", q["hash"], q["size"], row.hex()))
        ck(f"info {rid}: every slot's frames and fingerprint equal the memory's, the stock row's hash and size",
           not bad, bad[:3])
    ck("info: one gen in every answer (nothing changed between them)", len({x.get("gen") for x in by.values()
                                                                             if x["status"] == 0}) == 1,
       [x.get("gen") for x in by.values()])
    x6 = by.get(6)
    if x6 and x6["status"] == 0:
        sl = {112 + i: q for i, q in enumerate(x6["slots"])}
        ck("info 6: the empty slot (the OFF sample's entry) and the odd pointer read 0 frames; the long ones theirs",
           sl[120]["frames"] == 0 and sl[122]["frames"] == 0 and sl[121]["frames"] == 150001 and sl[117]["frames"] == 40000
           and sl[118]["frames"] == 21 and sl[119]["frames"] == 1, {k: v["frames"] for k, v in sl.items()})
    for rid in (7, 8, 9):
        x = by.get(rid)
        ck(f"info {rid}: a range outside 1..127 (or more than 16) refused: 2D 66 2 <id>, 3 data bytes",
           x and x["status"] == 2 and x["len"] == 2, x and (x["status"], x.get("len")))
    ck("info: the malformed request (no first / count) refused through 2D 10 66 1", refusals(e, 0x66) == [1],
       refusals(e, 0x66))
    sw = elek_sym(e, "rytm-0026-remote-ui:sw")
    if sw:
        b = e.peek(s, sw, 96)
        print(f"    sw: infos {u32(b, SW['infos'])} pulls {u32(b, SW['pulls'])} nacks {u32(b, SW['nacks'])} sent "
              f"{u32(b, SW['sent'])} busy {u32(b, SW['busy'])} drops {u32(b, SW['drops'])} bad {u32(b, SW['bad'])} bytes "
              f"{u32(b, SW['bytes'])}")


def pull_checks(e, snap, x, slot, off, n, rid, what):
    a, fr = entry(e, snap, slot)
    ok = x and x["status"] == 0 and x["slot"] == slot and x["off"] == off and x["frames"] == n and x["id"] == rid
    ck(f"pull {what}: answered 0, slot {slot}, offset {off}, {n} frames, id {rid} echoed", ok,
       x and {k: x.get(k) for k in ("status", "slot", "off", "frames", "id")})
    if not ok:
        return
    want = le_image(e, snap, a, fr, off, n)
    ck(f"pull {what}: unpacked {2 * n} bytes equal to the memory (little-endian)", x["unpacked"] and x["data"] == want,
       f"{len(x['data'])} bytes")
    ck(f"pull {what}: the chunk's CRC is the CRC-32 of its bytes", x["crc"] == zlib.crc32(x["data"]),
       f"{x['crc']:08x} / {zlib.crc32(x['data']):08x}")


def t_pull(e):
    """slot pull's bytes equal the memory; CRC; refusals"""
    L3 = L.LENGTHS[3]   # slot 3: 1536 frames
    reqs = [(11, 3, 0, 256), (12, 3, L3 - 256, 256), (13, 3, L3 - 36, 36), (14, 121, 1001, 256), (15, 118, 0, 21),
            (16, 3, L3, 1), (17, 3, L3 - 100, 101), (18, 3, 0, 0), (19, 3, 0, 257), (20, 120, 0, 1), (21, 0, 0, 1)]
    ev = [(T0 + GAP * i, "usb", pull_req(*r)) for i, r in enumerate(reqs)]
    ev.append((T0 + GAP * len(reqs), "usb", bytes.fromhex("f07d52545a016701030000f7")))
    s = e.run("sw-pull", T0 + GAP * (len(reqs) + 2), ev, save=True, extra=pokes(e))
    a = answers(e, 0x67)
    print(f"    answers: {[(x['id'], x['status'], x.get('slot')) for x in a]}")
    by = {x["id"]: x for x in a}
    ck("pull: one answer to each request", sorted(by) == [r[0] for r in reqs] and len(a) == len(reqs), [x["id"] for x in a])
    for rid, slot, off, n in reqs[:5]:
        pull_checks(e, s, by.get(rid), slot, off, n, rid, f"{rid}")
    for rid in (16, 17, 18, 19):
        x = by.get(rid)
        ck(f"pull {rid}: past the end or a bad length refused: 2D 67 3 <id> <slot>", x and x["status"] == 3 and
           x["slot"] == 3 and x["len"] == 3, x and (x["status"], x.get("slot"), x.get("len")))
    for rid, slot in ((20, 120), (21, 0)):
        x = by.get(rid)
        ck(f"pull {rid}: no sample in slot {slot}: refused 2D 67 2 <id> <slot>", x and x["status"] == 2 and
           x["slot"] == slot, x and (x["status"], x.get("slot")))
    ck("pull: the malformed request refused through 2D 10 67 1", refusals(e, 0x67) == [1], refusals(e, 0x67))


def t_id(e):
    """the id echoed; two requests in one tick: the newer answered. The pair (0.2 M apart) goes in at five points 2 M apart
    across a UI tick: whether a tick falls between the two depends on the tick's phase in the base snapshot (on one base a
    tick fell between them at 420 M, and 40 was answered before 41 came), so that may happen in one run, never in more"""
    sw = elek_sym(e, "rytm-0026-remote-ui:sw")
    replaced, seen = 0, []
    for k, at in enumerate(range(T0 + 3 * GAP, T0 + 3 * GAP + 10, 2)):
        ev = [(T0, "usb", info_req(0, 1, 1)), (T0 + GAP, "usb", pull_req(1, 2, 0, 8)), (T0 + 2 * GAP, "usb", info_req(127, 2, 1)),
              (at, "usb", pull_req(40, 2, 0, 8)), (at + 0.2, "usb", pull_req(41, 2, 8, 8))]
        s = e.run("sw-id", T0 + 5 * GAP, ev, save=True, extra=pokes(e))
        i6, i7 = answers(e, 0x66), answers(e, 0x67)
        ids = [x["id"] for x in i7]
        seen.append((at, ids))
        if k == 0:
            ck("id: info answers carry ids 0 and 127", [x["id"] for x in i6] == [0, 127] and all(x["status"] == 0 for x in i6),
               [(x["id"], x["status"]) for x in i6])
        ck(f"id {at} M: pull answers carry 1 and 41, each once, and 40 at most once and only before 41 (a tick between the two)",
           ids in ([1, 41], [1, 40, 41]) and all(x["status"] == 0 for x in i7), [(x["id"], x["status"]) for x in i7])
        if ids == [1, 41]:
            replaced += 1
            if replaced == 1:
                pull_checks(e, s, i7[1], 2, 8, 8, 41, "41")
            ck(f"id {at} M: one request counted replaced (sw.drops) or never taken (the newer read in the same tick)",
               sw and u32(e.peek(s, sw + SW['drops'], 4)) <= 1, sw and u32(e.peek(s, sw + SW['drops'], 4)))
    print(f"    pull ids per placement of the pair: {seen}")
    ck("id: pull answers carry 1 and 41 only (40, replaced within the tick, gets none) in at least 4 of the 5 runs", replaced >= 4,
       replaced)


def t_playing(e):
    """info answered while playing (no fingerprints), pull refused while playing or paused; a long info across PLAY"""
    big = []
    for sl in range(1, 17):   # 16 long samples: an info over them spans several ticks
        ent = (IMG + 0x1000 * sl).to_bytes(4, "big") + (0xBB800000).to_bytes(4, "big") + (60000).to_bytes(4, "big") + \
            (0x40000000).to_bytes(4, "big")
        big += [x for i in range(0, 16, 4) for x in ("--poke", f"{TAB + 16 * sl + i:x}={ent[i:i + 4].hex()}")]
    ev = [(T0 - 100, "usb", bytes.fromhex("f07d52542e01010000f7")),   # 2E: the sequencer's reports on (2D 01 01 transport)
          (T0, "press", "PLAY"), (T0 + GAP, "usb", info_req(30, 1, 4)), (T0 + 2 * GAP, "usb", pull_req(31, 2, 0, 16)),
          (T0 + 3 * GAP, "press", "PLAY"), (T0 + 4 * GAP, "usb", pull_req(36, 2, 0, 16)),
          (T0 + 4 * GAP + 20, "usb", info_req(37, 1, 2)), (T0 + 5 * GAP, "press", "STOP"),
          (T0 + 6 * GAP, "usb", info_req(32, 1, 4)), (T0 + 7 * GAP, "usb", pull_req(33, 2, 0, 16)),
          (T0 + 8 * GAP, "usb", info_req(34, 1, 16)), (T0 + 8 * GAP + 12, "press", "PLAY"),
          (T0 + 10 * GAP, "press", "STOP"), (T0 + 12 * GAP, "usb", info_req(35, 1, 16))]
    s = e.run("sw-play", T0 + 12 * GAP + IGAP, ev, save=True, extra=pokes(e) + big)
    a = {x["id"]: x for x in answers(e, 0x66) + answers(e, 0x67)}
    tr = [m[7] for m in e.sent if len(m) >= 9 and m[4] == 0x2d and m[5] == 1 and m[6] == 1]
    print(f"    answers: {sorted((k, v['status'], v.get('flags')) for k, v in a.items())}; transport reports {tr}")
    cache = {}
    want = [expect(e, s, sl, cache) for sl in range(1, 17)]
    rows = [e.peek(s, ROW + 16 * sl, 16) for sl in range(1, 17)]

    def same(x, n, fps):
        return x and x.get("status") == 0 and x["count"] == n and all(
            q["frames"] == want[i][0] and q["fp"] == (want[i][1] if fps else 0) and
            (q["hash"], q["size"]) == (u32(rows[i], 4), u32(rows[i], 8)) for i, q in enumerate(x["slots"]))
    x = a.get(30)
    ck("playing: info answered (0) with flags bit 1 (no fingerprint read), every fp 0, frames and stock rows as stopped",
       same(x, 4, False) and x["flags"] & 2, x and (x["status"], x.get("flags")))
    ck("playing: pull refused (1, playing)", a.get(31, {}).get("status") == 1 and a.get(31, {}).get("slot") == 2,
       a.get(31))
    ck("paused: the transport reported 2 (paused)", 2 in tr, tr)
    ck("paused: pull refused (1), info answered without fingerprints", a.get(36, {}).get("status") == 1 and
       same(a.get(37), 2, False) and a[37]["flags"] & 2, (a.get(36), a.get(37) and a[37].get("flags")))
    ck("after STOP: info with fingerprints (flags 0), pull answered (0)", same(a.get(32), 4, True) and
       a[32]["flags"] == 0 and a.get(33, {}).get("status") == 0, a.get(32) and a[32].get("flags"))
    ids = [x["id"] for x in answers(e, 0x66) if x["id"] == 34]
    ck("playing: PLAY in the middle of a long info: one answer, 0, without fingerprints (flags bit 1)",
       ids == [34] and same(a.get(34), 16, False) and a[34]["flags"] & 2, a.get(34) and (a[34]["status"],
                                                                                           a[34].get("flags")))
    ck("playing: the same info after STOP answered whole with fingerprints (16 slots, 60000 frames each)",
       same(a.get(35), 16, True) and a[35]["flags"] == 0, a.get(35) and a[35].get("count"))


def next_load(at, k, step=150):
    """the stock browser loading /incoming's file k into the next slot (L.load_events' walk for its file k, the list
    one slot before): (events, the end, the YES that loads it)"""
    ev, t = [], at
    for _ in range(5):
        ev.append((t, "turn", "3:+8"))
        t += step
    t += 2 * step
    ev += [(t, "press", "FUNC:30"), (t + 10, "press", "YES")]
    t += 3 * step
    for key in ["DOWN", "YES"] + ["DOWN"] * k + ["YES"]:
        ev.append((t, "press", key))
        t += step
    last = t - step
    for _ in range(3):
        ev.append((t, "press", "NO"))
        t += step
    return ev, t, last


GEN_CUT = 60               # M after the YES that loads file 3: its entry is in (the info of 16 long slots still read)


def t_gen(e):
    """the load generation and busy across a file loaded by the stock browser"""
    w = Emu(e.tag + "w")
    ev, t = L.load_events(100, 2)         # files 1 and 2 into slots 1 and 2; the list stays on slot 2
    t0 = t + 100
    ev += [(t0, "usb", pull_req(60, 2, 0, 64)), (t0 + GAP, "usb", info_req(61, 1, 2)),
           (t0 + 2 * GAP, "usb", pull_req(62, 2, 64, 64))]
    rl, t1, yes = next_load(t0 + 3 * GAP, 3)   # file 3 into slot 3
    ev += rl
    # pulls of slot 2 all through the load, 4 ticks apart; an info of 16 long slots started 0.1 s before the YES
    loop = list(range(t0 + 3 * GAP, t1 + 2 * GAP, GAP))
    ev += [(tt, "usb", pull_req(70 + i, 2, 0, 64)) for i, tt in enumerate(loop) if not yes - 28 <= tt < yes + 100]
    ev += [(yes - 20, "usb", info_req(63, INFO_SLOTS[0], 16))]
    t2 = t1 + 3 * GAP
    ev += [(t2, "usb", info_req(64, 1, 3)), (t2 + 300, "usb", info_req(65, 1, 3)), (t2 + 340, "usb", pull_req(66, 2, 0, 64))]
    s = w.run("sw-gen", t2 + 400, ev, save=True, extra=info_pokes())
    a = {x["id"]: x for x in answers(w, 0x66) + answers(w, 0x67)}
    print(f"    answers: {sorted((k, v['status'], v.get('gen'), v.get('flags')) for k, v in a.items())}")
    pre = [a.get(i) for i in (60, 61, 62)]
    ck("gen: before the load the answers carry one gen, not busy", all(x and x["status"] == 0 for x in pre) and
       len({x["gen"] for x in pre}) == 1 and all(x["flags"] & 1 == 0 for x in pre), [x and (x["gen"], x["flags"])
                                                                                    for x in pre])
    g0 = pre[0] and pre[0]["gen"]
    lp = [a[70 + i] for i in range(len(loop)) if 70 + i in a and a[70 + i]["status"] == 0]
    moved = [x for x in lp if x["gen"] != g0]
    ck("gen: a pull after the load carries a new gen", moved and all(x["gen"] > g0 for x in moved),
       [(x["id"], x["gen"]) for x in lp])
    ck("gen: the first answer with the new gen says busy", moved and moved[0]["flags"] & 1, moved and moved[0]["flags"])
    ck("gen: the info running across the load refused busy (4)", a.get(63, {}).get("status") == 4, a.get(63))
    # the load came between that info's ticks: the same run cut before the YES (the emulator is deterministic: the
    # events before a cut are the same) shows it under way with slot 3 not loaded yet, and cut after slot 3's entry
    # changed shows it not answered: still under way (the signature taken on its last tick only) or already refused
    sw = elek_sym(w, "rytm-0026-remote-ui:sw")
    files = wav_pcm(os.path.join(w.tmp, "wavs"))
    for nm, cut, loaded in (("before the YES", yes - 1, False), ("after slot 3 changed", yes + GEN_CUT, True)):
        c = w.run(f"sw-gen-cut-{nm.split()[0]}", cut, [x for x in ev if x[0] < cut], save=True, extra=info_pokes())
        b = w.peek(c, sw, 1000)
        op, rid, at, busyn = u32(b, SW["op"]), u32(b, 28), u32(b, 44), u32(b, SW["busyn"])
        fr3 = entry(w, c, 3)[1]
        going = op == 0x66 and rid == 63 and 0 < at < 16
        print(f"    cut {nm}: sw.op {op:#x}, id {rid}, slots read {at}, refused busy {busyn}; slot 3's frames {fr3}")
        if not loaded:
            ck("gen: before the YES: the info under way (sw.op 0x66, id 63, slots read 1..15), slot 3 not yet loaded",
               going and fr3 != files[2][1], (hex(op), rid, at, fr3))
        else:
            ck("gen: after slot 3 changed: the info not answered (under way, or refused 4 already)",
               fr3 == files[2][1] and 63 not in [x["id"] for x in answers(w, 0x66) if x["status"] == 0] and
               (going or busyn == 1), (hex(op), rid, at, busyn, fr3))
    x64, x65, x66 = a.get(64), a.get(65), a.get(66)
    ck("gen: after the load the info and pull carry the new gen, not busy once it settled",
       x65 and x66 and x65["status"] == 0 and x66["status"] == 0 and x65["gen"] == x66["gen"] and x65["gen"] > g0 and
       not x65["flags"] & 1 and not x66["flags"] & 1, (x64 and (x64["gen"], x64["flags"]), x65 and (x65["gen"], x65["flags"])))
    ck("gen: slot 3 holds file 3 now, the info says its frames", x65 and x65["slots"][2]["frames"] == files[2][1],
       x65 and x65["slots"][2]["frames"])


def replace_events(at, step=150, hold=200):
    """files 1..3 loaded into slots 1..3 by the stock browser (lag_emu.load_events), then, the browser still open on
    file 3, DOWN and YES load file 4 into slot 3 over it: (events, the YES that replaces, the end, file 3's YES)"""
    ev, t = L.load_events(at, 3, step)
    nos = [i for i, x in enumerate(ev) if x[1:] == ("press", "NO")][-3:]
    tn = ev[nos[0]][0]
    del ev[nos[0]:]
    loaded = tn - step                 # file 3's YES
    yes = tn + hold + step
    ev += [(tn + hold, "press", "DOWN"), (yes, "press", "YES")]
    t = yes + step + hold
    for _ in range(3):
        ev.append((t, "press", "NO"))
        t += step
    return ev, yes, t, loaded


REP_OFF = (0, 7000, 14400 - 256)   # the pulls' offsets: inside both the old sample (file 3, 14400 frames) and the new


def t_replace(e):
    """pulls of the slot being replaced: every answer all old or all new bytes, new bytes only with the new gen"""
    w = Emu(e.tag + "w")
    files = wav_pcm(os.path.join(w.tmp, "wavs"))
    ev, _, t1, loaded = replace_events(100)
    t0 = loaded + 60                   # file 3 in slot 3 (the browser still open): one info and one pull
    ev += [(t0, "usb", info_req(100, 3, 1)), (t0 + GAP, "usb", pull_req(101, 3, 0, 256))]
    # pulls of slot 3 all through the replacement, a UI tick and a bit apart (no window left out), then settled infos
    loop = list(range(t0 + 2 * GAP, t1 + 2 * GAP, 11))
    ev += [(tt, "usb", pull_req(1 + i % 99, 3, REP_OFF[i % 3], 256)) for i, tt in enumerate(loop)]
    t2 = t1 + 2 * GAP + 150
    ev += [(t2, "usb", info_req(110, 3, 1)), (t2 + 300, "usb", info_req(111, 3, 1))]
    s = w.run("sw-replace", t2 + 400, ev, save=True)
    old, new = files[2][2], files[3][2]
    # the classifier below needs file 3 and file 4 to differ at each window it reads, or equal bytes would read "old"
    same = [o for o in REP_OFF if old[2 * o:2 * o + 512] == new[2 * o:2 * o + 512]]
    ck("replace: file 3 and file 4 differ at each of the three windows pulled", not same, same)
    pre = [x for x in answers(w, 0x66) + answers(w, 0x67) if x["id"] in (100, 101)]
    ck("replace: before the load slot 3 holds file 3, one gen, not busy", len(pre) == 2 and
       all(x["status"] == 0 and not x["flags"] & 1 for x in pre) and pre[0]["gen"] == pre[1]["gen"] and
       pre[0]["slots"][0]["frames"] == files[2][1], [(x["id"], x["status"], x.get("gen"), x.get("flags")) for x in pre])
    g0 = pre and pre[0].get("gen")
    # (refused 2 is allowed: a pull that met the slot's entry at the OFF sample's would be; none has been seen)
    lp =[x for x in answers(w, 0x67) if x["id"] < 100]
    kinds, bad = [], []
    for x in lp:
        if x["status"]:
            k, g, b = f"refused {x['status']}", None, None
        else:
            o = 2 * x["off"]
            k = "old" if x["data"] == old[o:o + 512] else "new" if x["data"] == new[o:o + 512] else "mixed"
            g, b = x["gen"], x["flags"] & 1
        kinds.append((k, g, b))
        if k in ("mixed", "refused 1", "refused 3") or (k == "new" and g == g0):
            bad.append((x["id"], x.get("off"), k, g, x.get("flags")))
    runs = []
    for k, g, _ in kinds:
        if runs and runs[-1][:2] == [k, g]:
            runs[-1][2] += 1
        else:
            runs.append([k, g, 1])
    print(f"    pulls during the load: {len(lp)} answered of {len(loop)}; in order (kind, gen, how many): {runs}")
    ck("replace: pulls answered all through the load, some with the old bytes and some with the new",
       any(k == "old" for k, _, _ in kinds) and any(k == "new" for k, _, _ in kinds), runs)
    ck("replace: every pull is all old or all new bytes (or refused 2), new bytes only with the new gen", not bad, bad[:4])
    nw = [(g, b) for k, g, b in kinds if k == "new"]
    ck("replace: the first answer with the new bytes says busy", nw and nw[0][1] == 1, nw[:1])
    x = next((y for y in answers(w, 0x66) if y["id"] == 111), None)
    ck("replace: after the load an info of slot 3 says file 4's frames and fingerprint with a new gen, not busy once "
       "settled", x and x["status"] == 0 and x["slots"][0]["frames"] == files[3][1] and x["gen"] != g0 and
       not x["flags"] & 1 and x["slots"][0]["fp"] == fingerprint(new),
       x and (x["status"], x["slots"][0]["frames"], x["gen"], x["flags"]))
    ck("replace: the table entry is file 4's after it", entry(w, s, 3)[1] == files[3][1],
       [entry(w, s, i) for i in range(1, 6)])
    sw = elek_sym(w, "rytm-0026-remote-ui:sw")
    print(f"    slot 3's pointer after: {hex(entry(w, s, 3)[0])}; requests replaced unanswered (sw.drops) "
          f"{u32(w.peek(s, sw, 96), SW['drops'])}")


SWAPS = {                  # name: the slots whose table entries and stock rows move, [a, b, c] -> b gets a's, c b's, a c's
    "8 apart": [113, 121], "16 apart": [101, 117], "reorder": [117, 118, 119]}


def t_swap(e):
    """slots' contents swapped or reordered (table entries and stock rows) move gen: 8 apart, 16 apart, a reorder"""
    s1 = e.run("sw-swap", T0 + IGAP, [(T0, "usb", info_req(40, 101, 16))], save=True, extra=pokes(e))
    g = {x["id"]: x for x in answers(e, 0x66)}.get(40)
    ck("swap: the first info answered (0), its gen taken", g and g["status"] == 0, g and g["status"])
    g0 = g and g.get("gen")
    tab = {sl: e.peek(s1, TAB + 16 * sl, 16) for sl in range(101, 128)}
    row = {sl: e.peek(s1, ROW + 16 * sl, 16) for sl in range(101, 128)}
    e.restart_wait = 400   # (us_emu: a run from a saved snapshot waits out the restart's port drop)
    try:
        for name, sl in [("unchanged", [])] + list(SWAPS.items()):
            pk = []
            for i, to in enumerate(sl):
                fr = sl[i - 1]   # slot `to` gets the contents of the slot before it in the list (the first, the last's)
                for base, m in ((TAB, tab), (ROW, row)):
                    for j in range(0, 16, 4):
                        pk += ["--poke", f"{base + 16 * to + j:x}={m[fr][j:j + 4].hex()}"]
            differ = all(tab[a] + row[a] != tab[b] + row[b] for a in sl for b in sl if a != b)
            e.run(f"sw-swap-{name.replace(' ', '-')}", 200, [(100, "usb", info_req(41, 101, 1))], snap=s1,
                  start=e.clock + T0 + IGAP,
                  extra=pk)
            x = {y["id"]: y for y in answers(e, 0x66)}.get(41)
            want = g0 if not sl else (g0 or 0) + 1
            ck(f"swap {name}: " + ("the same slots: gen stays" if not sl else
                                   f"slots {sl} moved (their contents differ: {differ}): gen moves by one, busy"),
               x and x["status"] == 0 and x["gen"] == want and (not sl or x["flags"] & 1) and (not sl or differ),
               x and (x["status"], g0, x["gen"], x["flags"]))
    finally:
        e.restart_wait = 0


# a slot of 20000 frames of its own at the uncached alias, in RAM nothing else writes in these runs (the RAM behind
# info_pokes' slots is the OS's: a poke there is overwritten within a run)
REW_SLOT, REW_PCM, REW_N = 123, 0x4ba00000, 20000
REW_AT = {"inside": 100, "outside": 6600}   # bytes rewritten (64): in the first 4 KB; between windows 10 and 11


def fp_parts(nbytes):
    """the byte ranges the fingerprint reads (core/mod/rytm_slotwire.h fingerprint)"""
    edge, win = min(nbytes, 4096), min(nbytes, 64)
    return [(0, edge), (nbytes - edge, edge)] + [((nbytes - win) * k // 63, win) for k in range(64)]


def t_rewrite(e):
    """a slot's sample bytes rewritten in place (same pointer and length) between a read's pulls: what the host sees"""
    sl, n, a = REW_SLOT, REW_N, REW_PCM
    ent = a.to_bytes(4, "big") + (0xBB800000).to_bytes(4, "big") + n.to_bytes(4, "big") + (0x40000000).to_bytes(4, "big")
    slot_pk = [x for j in range(0, 16, 4) for x in ("--poke", f"{TAB + 16 * sl + j:x}={ent[j:j + 4].hex()}")]
    parts = fp_parts(2 * n)
    seen = {k: any(o < b + m and b < o + 64 for b, m in parts) for k, o in REW_AT.items()}
    ck("rewrite: the 'inside' bytes lie in the fingerprint's reads, the 'outside' bytes in none of them",
       seen == {"inside": True, "outside": False}, seen)
    # the read's opening: an info of the slot and a pull of each place, then cut (pokes go in before a run only)
    ev = [(T0, "usb", info_req(120, sl, 1)), (T0 + 60, "usb", pull_req(121, sl, REW_AT["outside"] // 2, 256)),
          (T0 + 100, "usb", pull_req(122, sl, 0, 256))]
    s1 = e.run("sw-rewrite", T0 + 140, ev, save=True, extra=pokes(e) + slot_pk)
    op = {x["id"]: x for x in answers(e, 0x66) + answers(e, 0x67)}
    x0 = op.get(120)
    ck("rewrite: the opening info and pulls answered (0), not busy", all(op.get(i, {}).get("status") == 0 and
       not op[i]["flags"] & 1 for i in (120, 121, 122)), [(i, op.get(i, {}).get("status")) for i in (120, 121, 122)])
    if not (x0 and x0["status"] == 0):
        return
    g0, before = x0["gen"], x0["slots"][0]
    old = {k: e.peek(s1, a + o, 64) for k, o in REW_AT.items()}
    e.restart_wait = 400
    try:
        for case in ("unchanged", "inside", "outside"):
            pk = []
            if case != "unchanged":
                for j in range(0, 64, 4):
                    pk += ["--poke", f"{a + REW_AT[case] + j:x}={bytes(~b & 0xff for b in old[case][j:j + 4]).hex()}"]
            # the read goes on: both places pulled again, then the closing info (the run's restart greets the host again:
            # a host's ReadGuard drops the read at that hello; the Rytm's answers are what this test looks at)
            ev = [(100, "usb", pull_req(123, sl, REW_AT["outside"] // 2, 256)), (140, "usb", pull_req(124, sl, 0, 256)),
                  (180, "usb", info_req(125, sl, 1))]
            s2 = e.run(f"sw-rewrite-{case}", 260, ev, snap=s1, start=e.clock + T0 + 140, save=True, extra=pk)
            got = {x["id"]: x for x in answers(e, 0x66) + answers(e, 0x67)}
            p3, p4, x = got.get(123), got.get(124), got.get(125)
            mem = {k: e.peek(s2, a + o, 64) for k, o in REW_AT.items()}
            ok = all(y and y["status"] == 0 for y in (p3, p4, x))
            ck(f"rewrite {case}: the pulls and the closing info answered (0)", ok, [y and y["status"] for y in (p3, p4, x)])
            if not ok:
                continue
            wrote = case != "unchanged" and mem[case] != old[case]
            img = {k: bytes(v[i ^ 1] for i in range(64)) for k, v in mem.items()}
            pulled = {"outside": p3["data"][:64], "inside": p4["data"][100:164]}
            ck(f"rewrite {case}: the pulls carry the memory's bytes as they are now" +
               (" (the rewritten ones)" if wrote else ""), pulled == img, case)
            if case == "outside":
                print(f"    outside: the read now holds the old bytes there (pull 121) and the new (pull 123): "
                      f"{op[121]['data'][:64] != p3['data'][:64]}")
            after = x["slots"][0]
            print(f"    {case}: gen {g0} -> pulls {p3['gen']}, {p4['gen']}, closing info {x['gen']}; flags "
                  f"{p3['flags']} {p4['flags']} {x['flags']}; fp {before['fp']:08x} -> {after['fp']:08x}; frames, hash, "
                  f"size the same: {all(before[f] == after[f] for f in ('frames', 'hash', 'size'))}")
            ck(f"rewrite {case}: gen stays and nothing says busy (the signature covers the table and rows only)",
               p3["gen"] == p4["gen"] == x["gen"] == g0 and not (p3["flags"] | p4["flags"] | x["flags"]) & 1,
               (g0, p3["gen"], p4["gen"], x["gen"]))
            ck(f"rewrite {case}: the closing info's frames, stock hash and size equal the opening's",
               all(before[f] == after[f] for f in ("frames", "hash", "size")), (before, after))
            want_fp = expect(e, s2, sl, {})[1]
            ck(f"rewrite {case}: the closing info's fp is the fingerprint of the memory now", after["fp"] == want_fp,
               (hex(after["fp"]), hex(want_fp)))
            if case == "inside":
                ck("rewrite inside: bytes in the fingerprint's reads rewritten: the closing fp differs from the opening "
                   "one (a host comparing the two drops the read)", wrote and after["fp"] != before["fp"])
            else:
                ck(f"rewrite {case}: " + ("bytes outside every fingerprint read rewritten: the closing info is the same "
                                          "as the opening one in every field (not seen by the slot read)"
                                          if case == "outside" else "nothing rewritten: the same info"),
                   (wrote or case == "unchanged") and after == before, (before, after))
    finally:
        e.restart_wait = 0


DUMP_REQ = bytes.fromhex("f000203c0700640101000000" "0005f7")   # the stock pattern dump's request (sq_emu.py fetch)


def t_ring(e):
    """answers wait while the sender has no room; none lost, doubled or inside a stock dump"""
    sw = elek_sym(e, "rytm-0026-remote-ui:sw")
    ev = [(T0, "usb", pull_req(80, 1, 0, 256)), (T0 + GAP, "usb", pull_req(81, 2, 0, 256))]
    for i in range(3):   # pulls among back-to-back stock pattern dumps (14988 B out each)
        ev += [(T0 + 3 * GAP + 60 * i + 0.5 * k, "usb", DUMP_REQ) for k in range(8)]
        ev += [(T0 + 3 * GAP + 60 * i + 1.7, "usb", pull_req(83 + i, 1 + i, 0, 256))]
    # the sender finds no room for the first 3 tries (sw.tbusy): 80's answer waits 3 ticks
    s = e.run("sw-ring", T0 + 3 * GAP + 60 * 3 + 200, ev, save=True,
              extra=pokes(e) + ["--poke", f"{sw + SW['tbusy']:x}=00000003"])
    a = answers(e, 0x67)
    b = e.peek(s, sw, 1000)
    dumps = [m for m in e.sent if m[:7] == bytes.fromhex("f000203c070054")]
    print(f"    answers {[x['id'] for x in a]}; dumps {len(dumps)} {set(len(m) for m in dumps)}; sw sent "
          f"{u32(b, SW['sent'])} busy {u32(b, SW['busy'])} drops {u32(b, SW['drops'])}")
    ids = [x["id"] for x in a]
    ck("ring: the answer waited while the sender had no room (sw.busy 3), then went out", u32(b, SW["busy"]) == 3 and
       ids[:1] == [80], (u32(b, SW["busy"]), ids[:1]))
    ck("ring: every answer once, whole and right", len(ids) == len(set(ids)) and all(
        x["status"] == 0 and x["unpacked"] and x["crc"] == zlib.crc32(x["data"]) for x in a), ids)
    ck("ring: the pulls among the dumps answered, every dump whole (14988 B: no answer inside one)",
       {83, 84, 85} <= set(ids) and len(dumps) >= 3 and all(len(m) == 14988 for m in dumps), (ids, len(dumps)))


DROP_CUT = 20             # M after the info's request: the port drops then (the info a few ticks under way)
DROP_LEN = {"brown-out": 194, "short": 1}   # M the host is gone: long (the UI ticks see the port down) / under a tick
REHELLO = bytes.fromhex("f07d52543c0101f7")   # the host's 3C asking for the hello again (a host back on the link)


def t_drop(e):
    """an info under way when the port drops is abandoned: no answer to it after the link is back; a new one answered"""
    big = []
    for sl in range(1, 17):
        ent = (IMG + 0x1000 * sl).to_bytes(4, "big") + (0xBB800000).to_bytes(4, "big") + (60000).to_bytes(4, "big") + \
            (0x40000000).to_bytes(4, "big")
        big += [x for i in range(0, 16, 4) for x in ("--poke", f"{TAB + 16 * sl + i:x}={ent[i:i + 4].hex()}")]
    sw = elek_sym(e, "rytm-0026-remote-ui:sw")
    for case, n in DROP_LEN.items():
        cut = T0 + DROP_CUT
        ev = [(T0, "usb", info_req(90, 1, 16)), (cut + n + 30, "usb", REHELLO), (T0 + 600, "usb", info_req(91, 1, 2))]
        # the state at the drop: the same run cut there (the emulator is deterministic: the events before it are the same)
        c = e.run(f"sw-drop-{case}-cut", cut, ev[:1], save=True, extra=pokes(e) + big)
        b = e.peek(c, sw, 96)
        op, rid, at = u32(b, SW["op"]), u32(b, 28), u32(b, 44)
        ck(f"drop {case}: at the drop the info is under way (sw.op 0x66, id 90, slots read so far > 0)",
           op == 0x66 and rid == 90 and 0 < at < 16, (hex(op), rid, at))
        s = e.run(f"sw-drop-{case}", T0 + 600 + IGAP, ev, save=True,
                  extra=pokes(e) + big + ["--usb-host-gone", f"{e.clock + cut}M:{e.clock + cut + n}M"])
        a = {x["id"]: x for x in answers(e, 0x66)}
        hs = [m for m in e.sent if len(m) > 4 and m[4] == 0x35]
        print(f"    {case}: answers {sorted((k, v['status']) for k, v in a.items())}; hellos {len(hs)}; sw drops "
              f"{u32(e.peek(s, sw, 96), SW['drops'])}")
        ck(f"drop {case}: the info under way at the drop never answered (no stale answer after the link is back)",
           90 not in a, a.get(90) and a[90]["status"])
        ck(f"drop {case}: the host greeted again after it came back", len(hs) >= 2, len(hs))
        ck(f"drop {case}: a new info after the new hello answered", a.get(91, {}).get("status") == 0, a.get(91))


WAV_N = 4                  # lag_emu's first four files: KICK 24000, SNARE 33600, HAT 14400, PAD 144000 frames
CARD_HEAD, CARD_TAIL = 64, 16   # a sample file on the +Drive: a 64-byte header, the PCM (16-bit big-endian), 16 bytes


def stored(pcm):
    """the little-endian image of a 16-bit WAV's PCM as stored on the +Drive by rytm-emu's dtcard (its wav_to_sample:
    x / 32768 * 32767, rounded half away from zero), which is what the stock loader reads"""
    out = bytearray()
    for i in range(0, len(pcm), 2):
        x = int.from_bytes(pcm[i:i + 2], "little", signed=True) * 32767
        v = (abs(x) + 16384) // 32768 * (1 if x >= 0 else -1)
        out += v.to_bytes(2, "little", signed=True)
    return bytes(out)


def wav_pcm(d):
    """[(name, frames, the stored PCM's little-endian image, the WAV's own PCM)] of lag_emu's files as lag_base.sh put
    them on the card"""
    import wave
    L.write_wavs(d)
    out = []
    for f in sorted(os.listdir(d))[:WAV_N]:
        w = wave.open(os.path.join(d, f), "rb")
        raw = w.readframes(w.getnframes())
        out.append((f, w.getnframes(), stored(raw), raw))
        w.close()
    return out


def t_wav(e):
    """real files: frames, fingerprint and pulled bytes over the audio data only"""
    w = Emu(e.tag + "w")       # tools/emu/lag_base.sh TAG: the base on a card whose /incoming holds lag_emu's files
    files = wav_pcm(os.path.join(w.tmp, "wavs"))
    ev, t = L.load_events(100, WAV_N)
    last = files[-1][1]
    ev += [(t + 100, "usb", info_req(50, 1, WAV_N, 1)), (t + 140, "usb", pull_req(51, 1, 0, 256)),
           (t + 180, "usb", pull_req(52, WAV_N, last - 256, 256)), (t + 220, "usb", pull_req(53, 2, 1001, 255))]
    s = w.run("sw-wav", t + 300, ev, save=True)
    tab = [entry(w, s, sl) for sl in range(1, WAV_N + 1)]
    print(f"    the table: {[(hex(a), n) for a, n in tab]}; the files: {[(f, n) for f, n, _, _ in files]}")
    ck("wav: the stock browser loaded the files (each slot's length the file's frames)",
       [n for _, n in tab] == [n for _, n, _, _ in files], [n for _, n in tab])
    ck("wav: the loaded samples sit at the uncached alias of the sample memory (0x48000000..0x50000000)",
       all(0x48000000 <= a < 0x50000000 for a, _ in tab), [hex(a) for a, _ in tab])
    for sl in range(1, WAV_N + 1):
        img = le_image(w, s, tab[sl - 1][0], tab[sl - 1][1])
        _, n, pcm, raw = files[sl - 1]
        diff = sum(1 for i in range(0, len(raw), 2) if img[i:i + 2] != raw[i:i + 2])
        print(f"    slot {sl}: memory = the stored PCM: {img == pcm}; samples that differ from the WAV's own PCM: {diff} of {n}")
        ck(f"wav: slot {sl}'s memory is the stored file's PCM exactly, from the pointer on (no header before it)",
           img == pcm)
    a = {x["id"]: x for x in answers(w, 0x66) + answers(w, 0x67)}
    x = a.get(50)
    ok = x and x["status"] == 0 and x["count"] == WAV_N and x["w"] == 20
    ck("wav: info answered for the loaded slots, with the stock hash row", ok, x and (x["status"], x.get("count")))
    if ok:
        got = [(q["frames"], q["fp"]) for q in x["slots"]]
        want = [(n, fingerprint(pcm)) for _, n, pcm, _ in files]
        ck("wav: frames = the file's frames and fp = the fingerprint over the stored PCM (audio data only, no padding)",
           got == want, (got, want))
        rows = [(q["hash"], q["size"]) for q in x["slots"]]
        print(f"    stock rows (hash, size): {[(hex(h), sz) for h, sz in rows]}")
        ck(f"wav: the stock row's size is the stored file's: {CARD_HEAD} + the PCM + {CARD_TAIL} bytes, a hash in each",
           [sz for _, sz in rows] == [CARD_HEAD + 2 * n + CARD_TAIL for _, n, _, _ in files] and all(h for h, _ in rows),
           rows)
    for rid, sl, off, n in ((51, 1, 0, 256), (52, WAV_N, last - 256, 256), (53, 2, 1001, 255)):
        p = a.get(rid)
        pcm = files[sl - 1][2]
        ck(f"wav: pull {rid} (slot {sl}, frames {off}..{off + n - 1}) is the stored PCM's bytes", p and p["status"] == 0 and
           p.get("unpacked") and p["data"] == pcm[2 * off:2 * (off + n)], p and p["status"])


UNC = 0x4b000000           # the uncached alias of the sample memory, where the stock loader's pointers sit (wav)
INFO_SLOTS = range(101, 117)   # 16 long samples for the info load (away from the waves project A's voices play)
TICK_MAX_US = 4000         # sw_tick's longest call (wall time, interrupts included) on a busy project stopped
# playing an info reads no sample RAM, but the stock send of its 338 bytes (MIDI_SEND, which every answer uses) takes
# up to 2.6 ms of wall time on project A playing (0.65 ms stopped), the audio interrupts included
TICK_PLAY_US = 5000
ISR_TOL = 10               # the audio interrupt's instructions a call, two windows of one build compared (about 47000)
# sw_sig's longest call: about 4700 instructions of its own (37 a slot), the rest the audio interrupts that land in it
# (measured: about 570 us on the idle base, 1300 us on project A stopped or playing); at most two calls a UI tick, and
# two an info (when it is taken and when its slots are all read), none on the ticks between
SIG_PER_INFO = 2
SIG_MAX_US = 1500
# M between the infos (4 s, 8 s, 2 s): stopped one reads 2 ms of wall time a UI tick, about 8 KB a tick on the idle
# base, under 2.4 KB on project A; playing it reads no sample RAM (one tick)
INFO_GAP = {"idle stop": 800, "A stop": 1600, "A play": 400}


def info_pokes():
    """slots 101..116: 60000 frames each at the uncached alias (the data is whatever the RAM holds)"""
    pk = []
    for i, sl in enumerate(INFO_SLOTS):
        ent = (UNC + 0x40000 * i).to_bytes(4, "big") + (0xBB800000).to_bytes(4, "big") + (60000).to_bytes(4, "big") + \
            (0x40000000).to_bytes(4, "big")
        pk += [x for j in range(0, 16, 4) for x in ("--poke", f"{TAB + 16 * sl + j:x}={ent[j:j + 4].hex()}")]
    return pk


def timing_missing():
    """why the timing emulator cannot run the cost test (None: it can): skips_emu.cost_shim's two checks, without failing"""
    timing = os.environ.get("RYTM_EMU_TIMING") or os.path.join(os.path.dirname(os.path.abspath(U.EMU)), "rytm-emu-timing")
    dt = os.path.join(timing, "target", "release", "dtboot")
    if not os.path.exists(dt):
        return f"no {dt}"
    with open(dt, "rb") as f:
        return None if b"instr a call" in f.read() else f"{dt} has no function probe"


ICL_ON = bytes.fromhex("f07d52545a016401f7")   # the host's I-cache half lock on (icl_emu.py)
ICL_ON1 = bytes.fromhex("f07d52545a01640101f7")   # the same with the second table
LOCK_AT = 30               # M after a run's start: the lock's command, before the first request (60)


def t_cost(e):
    """the audio interrupt's instructions a call with pulls and infos served equal those without; sw_tick's time"""
    cost_run(e, False)


def t_costlock(e):
    """cost with the I-cache half lock applied first: the same checks and bars"""
    cost_run(e, True)


def t_costlock1(e):
    """costlock with the lock's second table"""
    cost_run(e, True, 1)


def cost_run(e, lock, table=0):
    why = timing_missing()
    if why:
        raise S.NoTiming(why)
    shim = S.cost_shim(e)
    cn = ("costlock1" if table else "costlock") if lock else "cost"
    lk = [(LOCK_AT, "usb", ICL_ON1 if table else ICL_ON)] if lock else []
    os.makedirs(os.path.join(U.ROOT, "build", "suites"), exist_ok=True)
    log = open(os.path.join(U.ROOT, "build", "suites", f"sw-{cn}-{e.tag}.log"), "w")   # the figures, kept for a re-check
    tags = [e] + ([Emu(os.environ["SW_REF"])] if os.environ.get("SW_REF") and not lock else [])
    res = {}
    for x in tags:
        pk = pokes(x) + info_pokes()
        tick = elek_sym(x, "rytm-0026-remote-ui:sw_tick")
        states = [("idle stop", x.snap, x.clock)]
        for proj in ("A",):
            st = S.level_states(x, proj)
            states += [(f"{proj} stop", st[0][1], st[0][2]), (f"{proj} play", st[1][1], st[1][2])]
        for name, snap, c in states:
            nm = f"sw-{cn}-{x.tag}-{name.replace(' ', '-')}"
            reqs = lk + [(60 + 4 * i, "usb", pull_req(1 + i % 120, 1 + i % 8, 0, 256)) for i in range(80)]
            # 8 back-to-back infos of 16 long samples (a host's startup scan of 128 slots), each given time to end
            gap = INFO_GAP[name]
            infos = lk + [(T0 + gap * i, "usb", info_req(1 + i, INFO_SLOTS[0], 16, 1)) for i in range(8)]
            iw = T0 + 8 * gap + 100        # the infos' window
            stop = name.endswith("stop")   # (playing: pulls are refused; infos read no sample RAM)
            q = S.trun(x, shim, f"{nm}-quiet", S.COST_W, lk, fn=S.ISR, end=S.ISR_END, snap=snap, start=c, extra=pk)
            b = S.trun(x, shim, f"{nm}-busy", S.COST_W, reqs, fn=S.ISR, end=S.ISR_END, snap=snap, start=c,
                       extra=pk) if stop else {}
            served = sum(1 for m in x.sent if len(m) > 10 and m[4] == 0x2d and m[6] == 0x67 and m[7] == 0)
            q2 = S.trun(x, shim, f"{nm}-quiet2", iw, lk, fn=S.ISR, end=S.ISR_END, snap=snap, start=c, extra=pk)
            i = S.trun(x, shim, f"{nm}-info", iw, infos, fn=S.ISR, end=S.ISR_END, snap=snap, start=c, extra=pk)
            inf = sum(1 for m in x.sent if len(m) > 10 and m[4] == 0x2d and m[6] == 0x66 and m[7] == 0)
            t = S.trun(x, shim, f"{nm}-tick", iw, infos, fn=tick, snap=snap, start=c, extra=pk) if tick else {}
            mx = re.search(r"timing: fn \w+: \d+ calls.*max (\d+) cycles", x.log)
            t_max = int(mx.group(1)) / 264.0 if mx else None
            ml = re.search(r"lock (\w+) lines (\d+)", x.log)   # (the lock's timing emulator only)
            held = (ml.group(1), int(ml.group(2))) if ml else None
            sig = elek_sym(x, "rytm-0026-remote-ui:sw_sig")
            g = S.trun(x, shim, f"{nm}-sig", iw, infos, fn=sig, snap=snap, start=c, extra=pk) if sig else {}
            mx = re.search(r"timing: fn \w+: \d+ calls.*max (\d+) cycles", x.log)
            g_max = int(mx.group(1)) / 264.0 if mx else None
            res[(x.tag, name)] = q.get("ins")
            line = (f"{x.tag} {name}: the audio interrupt: quiet {q.get('ins')} instr a call ({q.get('us')} us, "
                    f"{q.get('calls')} calls), with pulls {b.get('ins')} ({b.get('us')} us, {b.get('calls')} calls); over "
                    f"the infos' window quiet {q2.get('ins')} ({q2.get('us')} us, {q2.get('calls')} calls), with infos "
                    f"{i.get('ins')} ({i.get('us')} us, {i.get('calls')} calls); pulls answered {served}, infos {inf}; "
                    f"sw_tick with infos: {t.get('calls')} calls, {t.get('us')} us a call, longest {t_max and round(t_max)} "
                    f"us; sw_sig: {g.get('calls')} calls, {g.get('us')} us a call ({g.get('ins')} instr), longest "
                    f"{g_max and round(g_max)} us" + (f"; lock {held}" if lock else ""))
            print("    " + line)
            log.write(line + "\n")
            log.flush()
            if x is e and stop:
                # (80 requests 20 ms apart, one answer a 50 ms UI tick: a newer request replaces one not answered yet)
                ck(f"{cn} {name}: pulls were served through the window (>= 20 answered)", served >= 20, served)
                # two-sided, +-ISR_TOL: the quiet run's own count moves by a few with the build's layout (one build
                # measured 47008.9 quiet / 47002.3 with pulls), so a drop below that band (a shorter path through the interrupt) fails as
                # much as a rise; the same window has the same number of audio blocks: the calls are equal
                ck(f"{cn} {name}: the audio interrupt's instructions a call the same with them (+-{ISR_TOL}), as many calls",
                   None not in (q.get("ins"), b.get("ins")) and abs(b["ins"] - q["ins"]) <= ISR_TOL and
                   q.get("calls") == b.get("calls"), (q.get("ins"), b.get("ins"), q.get("calls"), b.get("calls")))
            if x is e:
                if lock:
                    ck(f"{cn} {name}: the half lock held through the sw_tick run (on, at least 252 lines)",
                       held is not None and held[0] == "true" and held[1] >= 252, held)
                ck(f"{cn} {name}: the 8 infos answered", inf == 8, inf)
                ck(f"{cn} {name}: the audio interrupt's instructions a call the same with the infos (+-{ISR_TOL}), as many "
                   "calls", None not in (q2.get("ins"), i.get("ins")) and abs(q2["ins"] - i["ins"]) <= ISR_TOL and
                   q2.get("calls") == i.get("calls"), (q2.get("ins"), i.get("ins"), q2.get("calls"), i.get("calls")))
                bar = TICK_MAX_US if stop else TICK_PLAY_US
                ck(f"{cn} {name}: sw_tick's longest call with the infos (wall, interrupts included) <= {bar} us",
                   t_max is not None and t_max <= bar, t_max and round(t_max))
                ck(f"{cn} {name}: the signature's longest call (sw_sig, 508 words; wall, interrupts included) <= "
                   f"{SIG_MAX_US} us", g_max is not None and g_max <= SIG_MAX_US, g_max and round(g_max))
                ck(f"{cn} {name}: the signature taken at most {SIG_PER_INFO} times an info (8 infos, nothing else asked)",
                   g.get("calls") is not None and g["calls"] <= SIG_PER_INFO * 8, g.get("calls"))
    if len(tags) == 2:
        for name in ("idle stop", "A stop", "A play"):
            a, r = res.get((e.tag, name)), res.get((tags[1].tag, name))
            ck(f"cost {name}: the audio interrupt's instructions a call equal the reference build's {tags[1].tag} "
               f"(+-{ISR_TOL})", None not in (a, r) and abs(a - r) <= ISR_TOL, (a, r))
    log.close()


TESTS = {"hello": t_hello, "oldhost": t_oldhost, "info": t_info, "pull": t_pull, "id": t_id, "playing": t_playing,
         "wav": t_wav, "gen": t_gen, "replace": t_replace, "swap": t_swap, "rewrite": t_rewrite, "ring": t_ring,
         "drop": t_drop}
NAMED = {"cost": t_cost, "costlock": t_costlock, "costlock1": t_costlock1}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS and t not in NAMED for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS) + "\nnamed only: " + " ".join(NAMED))
    e = Emu(sys.argv[1])
    skipped = []
    for t in names:
        f = TESTS.get(t) or NAMED[t]
        print(f"-- {t}: {f.__doc__.splitlines()[0]}")
        try:
            f(e)
        except S.NoTiming as x:
            # a line of its own a runner counts as it counts "PASS:" / "FAIL:"; the run then never ends ALL PASS
            print(f"SKIP: {t}: not run: no usable timing emulator ({x})")
            skipped.append(t)
    if U.fails:
        print(f"\nFAILED: {', '.join(U.fails)}" + (f"; SKIPPED (not run): {', '.join(skipped)}" if skipped else ""))
    elif skipped:
        print(f"\nSKIPPED (not run): {', '.join(skipped)}; the rest passed")
    else:
        print("\nALL PASS")
    sys.exit(1 if U.fails else 2 if skipped else 0)


if __name__ == "__main__":
    main()
