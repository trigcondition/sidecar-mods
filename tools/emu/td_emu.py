#!/usr/bin/env python3
"""Emulator tests of 0023-teensy-drive in rytm-emu: the SIDECAR folder never makes the UI task wait on the host (a
listing that comes late is shown when it is complete), a +Drive folder scrolls with no ask, no wait and no send, and
the SIDECAR files reach the Sidecar's pool (LOAD TO PROJ: 0F; a pool slot's pick in the slot browser: 12) by their
id in the listing.

    .venv/bin/python tools/emu/td_emu.py TAG TEST [TEST ...]|all     exit 0 when every check passes

TAG: a build with 0023, whose base tools/emu/us_base.sh TAG made. Every run under DTEMU_STRICT=1. The walk: FUNC+SMPL,
DOWN (the slot list), FUNC+YES (the sample browser at the +Drive root: Factory, incoming, SIDECAR); loadproj walks
GLOBAL > SAMPLES instead. Counted: sleep_us 0x40098c18 (the UI's wait), 0023's td_ask (the 0D), the node resolve
(0023's td_resolve_entry on a build that wraps it, else core's core_drive_resolve), the row drawer 0x400e5f28. Cache
state read from td_cache (folder, parent, total, received, valid, t_ask).
"""
import os
import subprocess
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U          # noqa: E402
P = U.P
SLEEP_US = 0x40098c18
ROW = 0x400e5f28
OPEN = [(100, "press", "FUNC:200M"), (150, "press", "SMPL"), (400, "press", "DOWN"), (500, "press", "FUNC:200M"),
        (550, "press", "YES")]


def listing(f, parent, total, ents):
    """A 0E (rytm-teensy core/sysex.cpp sysex_listing): ents = [(kind, id, size, name)]."""
    b = bytearray(b"\xf0\x7d\x52\x54\x0e")
    for v in (f, parent, 0, total):
        b += bytes([(v >> 7) & 0x7f, v & 0x7f])
    for kind, i, size, name in ents:
        b += bytes([kind, (i >> 7) & 0x7f, i & 0x7f, (size >> 21) & 0x7f, (size >> 14) & 0x7f, (size >> 7) & 0x7f,
                    size & 0x7f, len(name)]) + name.encode()
    return bytes(b) + b"\xf7"


GLOBAL_SAMPLES = [(100, "press", "GLOBAL")] + [(200 + 50 * i, "press", "UP") for i in range(7)] + \
    [(550, "press", "DOWN"), (600, "press", "YES")]          # GLOBAL > SAMPLES: the browser at the +Drive root
ROOT_ENTS = [(1, 1, 0, "Drums"), (0, 5, 3000, "Kick")]   # Kick: row 1 of SIDECAR, id 5 in the listing


def cache(e, snap):
    a = U.sym("td_cache", "0023-teensy-drive")
    d = e.peek(snap, a, 16)
    return dict(folder=int.from_bytes(d[0:2], "big"), total=int.from_bytes(d[4:6], "big"),
                received=int.from_bytes(d[6:8], "big"), valid=d[8], t_ask=int.from_bytes(d[12:16], "big"))


def sym_or_none(name, mod="0023-teensy-drive"):
    try:
        return U.sym(name, mod)
    except KeyError:
        return None


def msgs(e, op):
    return [m for m in e.sent if len(m) > 5 and m[:4] == b"\xf0\x7d\x52\x54" and m[4] == op]


def t_silent(e):
    """No host answer: the root read asks for SIDECAR at once, entering it and entering it again never sleeps."""
    ask = U.sym("td_ask", "0023-teensy-drive")
    ev = OPEN + [(700, "press", "DOWN"), (800, "press", "YES"), (1200, "press", "NO"), (1300, "press", "YES"),
                 (1700, "press", "NO"), (1800, "press", "YES")]
    s = e.run("td-silent", 2400, ev, save=True, count=(SLEEP_US, ask))
    c = cache(e, s)
    n = e.counts.get(SLEEP_US, -1)
    U.check("silent host: the UI task never sleeps (sleep_us 0 calls; before the fix 40 per entry, 400 ms)", n == 0,
            f"sleep_us {n}")
    U.check("silent host: SIDECAR was asked for (the root read's prefetch, then at most once a second)",
            1 <= e.counts.get(ask, 0) <= 6, f"td_ask {e.counts.get(ask)}")
    U.check("silent host: the cache holds no entries", c["valid"] == 0 and c["received"] == 0, str(c))


def t_answer(e):
    """A host answering after the root read: the prefetch fills the cache, entering SIDECAR finds the listing at once."""
    ask = U.sym("td_ask", "0023-teensy-drive")
    ents = [(1, 1, 0, "Drums"), (0, 1, 3000, "Kick")]
    ev = OPEN + [(620, "usb", listing(0, 0, 2, ents)), (700, "press", "DOWN"), (800, "press", "YES")]
    s = e.run("td-answer", 1200, ev, save=True, count=(SLEEP_US, ask))
    c = cache(e, s)
    U.check("answering host: no sleep, one ask (the prefetch)", e.counts.get(SLEEP_US, -1) == 0 and
            e.counts.get(ask, 0) == 1, f"sleep_us {e.counts.get(SLEEP_US)} td_ask {e.counts.get(ask)}")
    U.check("answering host: the cache holds folder 0, 2 entries, valid",
            c["folder"] == 0 and c["received"] == 2 and c["total"] == 2 and c["valid"] == 1, str(c))
    print(f"    screen build/emu/{e.tag}/td-answer.png: SIDECAR with Drums and Kick 0.01MB")


def t_scroll(e):
    """Scrolling a +Drive folder: core's sites answer the stock paths (resolve); no ask, no sleep, no USB send."""
    ask = U.sym("td_ask", "0023-teensy-drive")
    res = sym_or_none("td_resolve_entry") or U.elek_sym(e, "core:core_drive_resolve")
    ev = OPEN + [(600, "press", "DOWN"), (700, "press", "YES")] + [(900 + 60 * i, "press", "DOWN") for i in range(30)]
    e.run("td-scroll", 3200, ev, count=(SLEEP_US, ask, res, ROW, 0x400029e0))
    c = e.counts
    U.check("scroll: no sleep and no ask while the folder scrolls (the one ask is the root read's)",
            c.get(SLEEP_US, -1) == 0 and c.get(ask, 0) <= 1, f"sleep {c.get(SLEEP_US)} ask {c.get(ask)}")
    U.check("scroll: no USB send but the root read's 0D (USB_MIDI_SEND 0x400029e0 at most once)",
            c.get(0x400029e0, 0) <= 1, f"USB sends {c.get(0x400029e0)}")
    U.check("scroll: core's sites answered the stock paths (resolve called)", c.get(res, 0) > 0,
            f"resolve calls {c.get(res)}")
    print(f"    rows drawn {c.get(ROW)}")


def t_late(e):
    """A subfolder's listing that comes after the YES: the UI task never waits for it, and it is shown when it is
    complete (fails where entering a folder sleeps on the host, as up to 400 ms before core's mod folders, and where
    the complete listing is not handed to core_drive_refill)."""
    ask = U.sym("td_ask", "0023-teensy-drive")
    ent = sym_or_none("td_entry")
    refill = U.elek_sym(e, "core:core_drive_refill")
    drums = [(0, 0, 1000, "BD One"), (0, 3, 2000, "BD Two")]
    ev = OPEN + [(620, "usb", listing(0, 0, 2, ROOT_ENTS)), (700, "press", "DOWN"), (800, "press", "YES"),
                 (900, "press", "DOWN"), (1000, "press", "YES")]
    cnt = [a for a in (SLEEP_US, ask, ent, refill) if a]
    s = e.run("td-late-wait", 1150, ev, save=True, count=cnt)      # Drums entered, its listing not yet come
    n = e.counts.get(SLEEP_US, -1)
    asked = msgs(e, 0x0d)
    c0 = cache(e, s)
    s = e.run("td-late", 370, [(10, "usb", listing(1, 0, 2, drums))], snap=s, start=e.clock + 1150, save=True,
              count=cnt)
    n2 = e.counts.get(SLEEP_US, -1)
    c = cache(e, s)
    U.check("late listing: the UI task never sleeps (sleep_us 0 calls)", n == 0 and n2 == 0, f"sleep_us {n} + {n2}")
    U.check("late listing: Drums (folder 1) was asked for (0D 00 01)", any(m[5:7] == b"\x00\x01" for m in asked),
            " ".join(m.hex() for m in asked))
    U.check("late listing: Drums open with no listing before it comes", c0["folder"] == 1 and c0["received"] == 0,
            str(c0))
    U.check("late listing: the cache holds folder 1, complete", c["folder"] == 1 and c["valid"] == 1 and
            c["received"] == 2 == c["total"], str(c))
    U.check("late listing: handed to core once (core_drive_refill 1 call after the 0E)",
            bool(refill) and e.counts.get(refill, 0) == 1, f"core_drive_refill {e.counts.get(refill) if refill else 'none'}")
    U.check("late listing: the open folder re-read after it (td_entry for both rows after the 0E)",
            bool(ent) and e.counts.get(ent, 0) >= 2, f"td_entry {e.counts.get(ent) if ent else 'none in this build'}")
    print(f"    screen build/emu/{e.tag}/td-late.png: Drums with .., BD One 0.00MB, BD Two 0.00MB")


def t_loadproj(e):
    """GLOBAL > SAMPLES > SIDECAR, Kick ticked, LOAD TO PROJ: the Sidecar gets 10 <project> and 0F 00 00 00 05 (Kick's
    id in the listing, not its row), once; nothing else is loaded."""
    ev = GLOBAL_SAMPLES + [(650, "usb", listing(0, 0, 2, ROOT_ENTS)), (700, "press", "DOWN"), (750, "press", "DOWN"),
                           (800, "press", "YES"), (900, "press", "DOWN"), (950, "press", "DOWN"), (1000, "press", "YES"),
                           (1100, "press", "RIGHT"), (1150, "press", "DOWN"), (1200, "press", "DOWN"),
                           (1250, "press", "YES"), (1350, "press", "YES")]      # LOAD TO PROJ, CONFIRM
    e.run("td-loadproj", 1700, ev)
    f = msgs(e, 0x0f)
    i = next((k for k, m in enumerate(e.sent) if m in f), None)
    U.check("loadproj: one 0F, for folder 0 file 5", [m[5:9] for m in f] == [b"\x00\x00\x00\x05"],
            " ".join(m.hex() for m in f))
    U.check("loadproj: 10 <project> right before it", i is not None and i > 0 and e.sent[i - 1][4] == 0x10,
            e.sent[i - 1].hex() if i else "-")
    print(f"    screen build/emu/{e.tag}/td-loadproj.png: 1 SAMPLE LOADED")


def t_pick(e):
    """A pool slot's browser (the selected track's machine byte set to 45, DSP SAMPLE): slot 1, SIDECAR, Kick picked:
    the Sidecar gets 10 <project> and 12 01 00 00 00 05, nothing is loaded into the Rytm's slot; the browser still
    shown marks Kick with the slot (td_mark)."""
    m = e.peek(e.snap, 0x8000ea00, 4)
    mark = U.sym("td_mark", "0023-teensy-drive")
    poke = ["--poke", f"8000ea00={(45 << 24 | int.from_bytes(m[1:], 'big')):08x}"]
    ev = OPEN + [(620, "usb", listing(0, 0, 2, ROOT_ENTS)), (700, "press", "DOWN"), (800, "press", "YES"),
                 (900, "press", "DOWN"), (950, "press", "DOWN"), (1000, "press", "YES")]
    e.run("td-pick", 1300, ev, extra=poke, count=[mark, 0x4009df06])
    a = msgs(e, 0x12)
    U.check("pick: one 12, slot 1, folder 0 file 5", [x[5:10] for x in a] == [b"\x01\x00\x00\x00\x05"],
            " ".join(x.hex() for x in a))
    U.check("pick: no Rytm sample load (0x4009df06 not reached)", e.counts.get(0x4009df06, 0) == 0,
            str(e.counts.get(0x4009df06)))
    U.check("pick: the rows' marks asked td_mark", e.counts.get(mark, 0) > 0, str(e.counts.get(mark)))
    print(f"    screen build/emu/{e.tag}/td-pick.png: SIDECAR, Kick marked with slot 1")


def t_stockpick(e):
    """The slot browser's load call (td_pick_entry's fall-through to stock's load): on a stock machine a +Drive file
    (/incoming's 01-KICK) loads; a SIDECAR file is refused (the pick reaches core's load, which loads nothing: no 12,
    no 0F); on a pool slot (machine 45) a +Drive file is refused (the pick reaches td_assign, which sends no 12; no
    load). Runs on the base TAGw (tools/emu/lag_base.sh TAG: six wavs in /incoming), made here when missing."""
    w = U.Emu(e.tag + "w") if os.path.exists(os.path.join(U.EMU, "sections", f"us_{e.tag}w.snap")) else None
    if w is None:
        r = subprocess.run(["bash", os.path.join(U.ROOT, "tools", "emu", "lag_base.sh"), e.tag], cwd=U.ROOT,
                           capture_output=True, text=True)
        U.check("stockpick: base TAGw made (lag_base.sh)", r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
        if r.returncode:
            return
        w = U.Emu(e.tag + "w")
    w.strict = True
    load = 0x4009df06
    pick, assign = U.sym("td_pick_entry", "0023-teensy-drive"), U.sym("td_assign", "0023-teensy-drive")
    cload = U.elek_sym(w, "core:core_drive_load")
    m = w.peek(w.snap, 0x8000ea00, 4)
    pool = ["--poke", f"8000ea00={(45 << 24 | int.from_bytes(m[1:], 'big')):08x}"]
    root = OPEN + [(620, "usb", listing(0, 0, 2, ROOT_ENTS))]
    incoming = root + [(700, "press", "DOWN"), (780, "press", "UP"), (860, "press", "YES"), (1000, "press", "DOWN"),
                       (1100, "press", "YES")]                                   # /incoming, 01-KICK
    sidecar = root + [(700, "press", "DOWN"), (800, "press", "YES"), (900, "press", "DOWN"), (950, "press", "DOWN"),
                      (1000, "press", "YES")]                                    # SIDECAR, Kick
    # (name, events, extra, Rytm loads, the pick's path: td_pick_entry, core_drive_load, td_assign calls)
    for name, ev, extra, loads, path in (("stock", incoming, [], 1, (1, 1, 0)), ("sidecar", sidecar, [], 0, (1, 1, 0)),
                                         ("pool", incoming, pool, 0, (1, 0, 1))):
        w.run(f"td-stockpick-{name}", 1400, ev, extra=extra, count=[load, pick, assign] + ([cload] if cload else []))
        got = (w.counts.get(load, 0), len(msgs(w, 0x12)), len(msgs(w, 0x0f)))
        ran = (w.counts.get(pick, 0), w.counts.get(cload, 0) if cload else -1, w.counts.get(assign, 0))
        U.check(f"stockpick {name}: the pick ran (td_pick_entry, core_drive_load, td_assign calls {path})",
                ran[0] == path[0] and (ran[1] >= 1) == bool(path[1]) and ran[2] == path[2], f"calls {ran}")
        U.check(f"stockpick {name}: {'one Rytm sample load' if loads else 'no load'}, no 12, no 0F",
                got == (loads, 0, 0), f"load {got[0]} 12s {got[1]} 0Fs {got[2]}")
    U.OBJ = e.out
    print(f"    screens build/emu/{w.tag}/td-stockpick-*.png: stock: 01-KICK marked >1; sidecar / pool: no mark")


TESTS = {"silent": t_silent, "answer": t_answer, "scroll": t_scroll, "late": t_late, "loadproj": t_loadproj,
         "pick": t_pick, "stockpick": t_stockpick}


def main():
    names = list(TESTS) if sys.argv[2:] == ["all"] else sys.argv[2:]
    if len(sys.argv) < 3 or any(t not in TESTS for t in names):
        sys.exit(__doc__ + "\nTESTS: all " + " ".join(TESTS))
    e = U.Emu(sys.argv[1])
    e.strict = True
    for t in names:
        print(f"-- {t}: {TESTS[t].__doc__.splitlines()[0]}")
        TESTS[t](e)
    print(f"\n{'ALL PASS' if not U.fails else 'FAILED: ' + ', '.join(U.fails)}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
