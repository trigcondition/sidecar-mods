#!/usr/bin/env python3
"""Emulator tests of the old project format (the core-ar2 port, design M1): tools/oldfmt.py against what the 0.5.1.1
build reports for the same project.

    RYTM_EMU=... RYTM_OUT_ROOT=... RYTM_TEENSY=... .venv/bin/python tools/emu/imp_emu.py [TAG] old|TEST [TEST ...]

TAG: the 0.5.1.1 release image's build (default rel0-5-1-1; its base from tools/emu/us_base.sh TAG). `old` runs every
test. Each fixture (tools/emu/fixtures/old051/NAME.slot.gz, made by tools/emu/mk_fixtures.py) is put into slot 3 of a
clone of the base card and LOADed on 0.5.1.1 (LOAD PROJECT, as the panel does it); then
  live:    every value the reader decodes (machine, tag, arp, SFX word of all 128 kits and the active kit's copy, the
           four SEND FX words of each kit, the working pattern's FX and SFX locks) against the firmware's live memory
           (the loaded kits at 0x412558e3, the live locks at 0x407c89e3 + 11921; sfx_emu.py's addresses);
  reports: the host-side reports of the active kit: 45 (arp codes: a 3A open owes all twelve), 04 (a trig's machine and
           tag, the tag as 0x03 / 04 carry it; SAMPLER's fixed 0x29c1), 20 (SENDFX: each track's SFX word, the FX
           track's words 38..41 per step, from the PLAY run);
  pool:    pool entry 1 loaded onto a track (SOUND MANAGER, as tagpool / ar_emu do): its tag and arp.
`shift` is the failing-first check: the reader with one offset moved by a byte (or the FX lock halves swapped) must be
refused by those comparisons, by at least a measured floor. `oldway` loads `tags` with a test-only byte edit (the tag in slot 41).
"""
import gzip
import json
import os
import sys
import snapclean  # noqa: F401  (a named run deletes its end snapshots unless a test failed)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import us_emu as U          # noqa: E402
import sfx_emu as S         # noqa: E402
import pj_emu as PJ         # noqa: E402
import mk_fixtures as MK    # noqa: E402
import oldfmt as F          # noqa: E402

FIX = MK.OUT
SLOT = MK.SLOT
LIVE_KIT = 0x4125590d       # live kit k, track t: + 2531 k + 152 t (machine +0x68, arp +0x6d, tag +0x6e/+0x6f)
KIT_STEP, SND = 2531, 152
LIVE_FX = S.LIVE_KIT0 + 1942   # kit k's FX words 38..41, + 2531 k
LIVE_LOCKS = S.LIVE_LOCKS      # the working pattern's live locks: + 5674 t + 88 step + 2 index
NAMES = ["stock", "tags", "arps", "sendfx", "fullpat"]


def slot_bytes(name):
    """The slot image of a fixture. `oldway` is NOT a firmware-made fixture: it is `tags` with a test-only byte edit
    (old_way_edit), the shape of a +Drive slot written by 0.4.x / 0.5.0 / early 0.5.1, which 0.5.1.1 cannot write."""
    if name == "oldway":
        return old_way_edit(slot_bytes("tags"))
    return gzip.decompress(open(os.path.join(FIX, f"{name}.slot.gz"), "rb").read())


def old_way_edit(img):
    """TEST-ONLY BYTE EDIT of the 0.5.1.1 `tags` image: every U1..U5 sound (35..39) that has a tag in slot 47 gets the
    tag in slot 41 (the old way: the SFX1/SFX2 word, before 2026-10-16) and slot 47 zeroed. That is what 0021's load
    migrates and what a stock save then loses; found by the sound magic as oldfmt.Project does."""
    b = bytearray(img)
    start = F.HEADER + F.PAT_SIZE * F.PATTERNS
    n = 0
    for o in (m for m in range(start, len(b) - F.SND) if b[m:m + 4] == F.MAGIC and b[m + 0x9e:m + 0xa2] == F.SENTINEL):
        if F.U_FIRST <= b[o + F.OFF_MACHINE] < F.U_FIRST + F.U_SLOTS:
            tag = b[o + F.OFF_TAG] << 8 | b[o + F.OFF_TAG + 1]
            if tag:
                b[o + F.OFF_SFX:o + F.OFF_SFX + 2] = tag.to_bytes(2, "big")
                b[o + F.OFF_TAG:o + F.OFF_TAG + 2] = b"\0\0"
                n += 1
    assert n >= 10, n          # the tags fixture: 17 tagged U sounds (kit 0 and its copy, the other kits, the pool)
    return bytes(b)


def fixture(name):
    return F.Project(slot_bytes(name))


def loaded(e, name):
    """The fixture in slot 3 of a clone of the base card, LOAD PROJECT 3 (no save first): -> (snapshot, clock, card).
    On a core-storage build e._adopt[name] counts the load's calls of the adopt handlers and of core_store_set (adopt_addrs)."""
    if getattr(e, "_loaded", None) is None:
        e._loaded, e._adopt = {}, {}
    if name not in e._loaded:
        card = U.card_copy(e, "imp-" + name)
        with open(card, "r+b") as f:
            f.seek(PJ.SLOT0 + 0x200000 * (SLOT - 1))
            f.write(slot_bytes(name))
        # the firmware reads the card's slot headers at boot: a cold boot on the card first (dialogs answered)
        boot = e.run(f"imp-{name}-boot", 4400, S.DIALOGS, cold=True, card=card, save=True)
        ev, t = MK.tok_events(PJ.seq("load", SLOT), 100)
        at = adopt_addrs() if HOMES == "fields" and os.environ.get("IMP_HOMES") is None else {}
        s = e.run(f"imp-{name}-load", t + 300, ev, snap=boot, start=4400, save=True, card=card, count=list(at.values()))
        e._loaded[name] = (s, 4400 + t + 300, card)
        e._adopt[name] = {k: e.counts.get(a, 0) for k, a in at.items()}
    return e._loaded[name]


def adopt_addrs():
    """Core storage: the adopt handlers' and core_store_set's entries (the manifest's linker symbols)."""
    sy = json.load(open(os.path.join(U.OBJ, "manifest.json")))["elek"]["symbols"]
    return {"us_adopt": sy["rytm-sidecar:us_adopt"], "sfu_adopt": sy["rytm-sidecar:sfu_adopt"],
            "store_set": sy["core:core_store_set"]}


def no_adopt():
    """True (skip) on a build with no mod storage; a FAIL on one with storage but no adopt handlers."""
    store = json.load(open(os.path.join(U.OBJ, "manifest.json")))["elek"].get("store")
    if not store:
        print("  (a build with no mod storage: no adopt handlers)")
        return True
    sy = json.load(open(os.path.join(U.OBJ, "manifest.json")))["elek"]["symbols"]
    have = [n for n in ("rytm-sidecar:us_adopt", "rytm-sidecar:sfu_adopt") if n in sy]
    U.check(f"adopt: a build with storage (layout {store.get('id')}) has both adopt handlers {have}", len(have) == 2)
    return len(have) != 2


def layout_id():
    """The build's layout ID (its lockfile, from the manifest)."""
    return int(json.load(open(os.path.join(U.OBJ, "manifest.json")))["elek"]["store"]["id"], 16)


def live_kits(e, s):
    return e.peek(s, LIVE_KIT, KIT_STEP * 128)


# The live homes of the tag and the arp code: 0.5.x's (+0x6d..+0x6f) or, on a core-storage build (core storage: 0021's
# us_adopt), the core fields' (sc_arp +0x71 low 2 bits / +0x74, sc_tag +0x77 low 6 bits / +0x7a). IMP_HOMES=fields
# forces the fields' homes on an older build: the failing-first run of the adoption tests.
HOMES = None


def live_sound(b, k, t):
    r = b[KIT_STEP * k + SND * t:KIT_STEP * k + SND * t + SND]
    if HOMES == "fields":
        arp, tag = (r[0x71] & 3) << 8 | r[0x74], (r[0x77] & 0x3f) << 8 | r[0x7a]
    else:
        arp, tag = (r[0x6e] >> 6) << 8 | r[0x6d], (r[0x6e] & 0x3f) << 8 | r[0x6f]
    return {"machine": r[0x68], "arp": arp, "tag": tag, "sfx": r[0x14] << 8 | r[0x15]}


def compare_kits(e, s, proj):
    """The reader's kit k (list index k + 1) against the live kit k, and the active kit's copy (list index 0) against
    live kit 0: [] when every machine, tag, arp, SFX word and FX word agrees."""
    bad = []
    b = live_kits(e, s)
    fx = e.peek(s, LIVE_FX, KIT_STEP * 127 + 8)
    for k in range(128):
        kit = proj.kits[k + 1]
        for t, snd in enumerate(kit.sounds):
            lv = live_sound(b, k, t)
            want = {"machine": snd.machine, "arp": snd.arp, "tag": snd.tag, "sfx": 0 if snd.old_way else snd.sfx}
            if lv != want:
                bad.append((f"kit {k} t{t}", lv, want))
        words = [int.from_bytes(fx[KIT_STEP * k + 2 * i:KIT_STEP * k + 2 * i + 2], "big") for i in range(4)]
        if words != kit.fx:
            bad.append((f"kit {k} FX", words, kit.fx))
    if [x.raw for x in proj.kits[0].sounds] != [x.raw for x in proj.kits[1].sounds]:
        bad.append(("the project copy is not kit 0's", None, None))
    return bad


def check(what, bad, n=3):
    U.check(what, not bad, "; ".join(str(x) for x in bad[:n]) + (f" (+{len(bad) - n} more)" if len(bad) > n else ""))


def locks_live(e, s):
    """The working pattern's live lock words (BE u16, 0xffff = none): {(track, index): [64 steps]} for sound index 0 of
    tracks 0..11 and the FX track's (12) FX words 38..41."""
    b = e.peek(s, LIVE_LOCKS, 5674 * 12 + 88 * 64)
    out = {}
    for t in range(13):
        for idx in ((0,) if t < 12 else (38, 39, 40, 41)):
            out[(t, idx)] = [int.from_bytes(b[5674 * t + 88 * st + 2 * idx:5674 * t + 88 * st + 2 * idx + 2], "big")
                             for st in range(64)]
    return out


SX = bytes.fromhex("f07d5254")


def reports(e, name, s, clk, card, length=900):
    """The load's snapshot run with a 3A open (45 for all twelve tracks) and PLAY: -> (45s, 04 tags, 20 messages)."""
    e.run(f"imp-{name}-rep", length, [(50, "usb", SX + bytes([0x3A, 1, 0, 1, 0xF7])), (200, "press", "PLAY")], snap=s,
          start=clk, card=card, extra=["--every", "5M"], env={"DTBOOT_PEEK": "8000e5b0"})
    arp = [(m[6], m[7] | m[8] << 7) for m in e.sent if len(m) == 10 and m[4] == 0x45]
    return arp, U.trigs(e), S.sendfx_rx(e, f"imp-{name}-rep")


def compare_locks(e, s, proj):
    """The reader's FX and SFX lock words of the active pattern (A01 = list index 1) against the live lock array."""
    pat, bad = proj.patterns[1], []
    for (t, idx), words in locks_live(e, s).items():
        for st, w in enumerate(words):
            want = pat.sfx_word(t, st) if idx == 0 else pat.fx_word(idx - 38, st)
            if (None if w == 0xffff else w) != want:
                bad.append((f"track {t} index {idx} step {st}", w, want))
    return bad


def t_live(e, name, locks=False):
    s, clk, card = loaded(e, name)
    proj = fixture(name)
    check(f"live {name}: machine, tag, arp, SFX word and the four FX words of every kit and the copy = the firmware's "
          f"live kits after LOAD PROJECT", compare_kits(e, s, proj))
    if locks:
        check(f"live {name}: A01's SFX and FX lock words = the firmware's live locks", compare_locks(e, s, proj))
    return s, clk, card, proj


def tag_reports(e, name, s, clk, card, proj):
    arp, trig, fx = reports(e, name, s, clk, card)
    k0 = proj.kits[0].sounds
    check(f"reports {name}: 45 (a 3A open): each track's arp code = the reader's", [x for x in zip(arp[:12], enumerate(
        x.arp for x in k0)) if x[0] != x[1]] + ([] if len(arp) >= 12 else ["short"]))
    # 12 tracks share 8 voices (tracks 2/3, 6/7, 8/9, 10/11): when both trig, the later track's 04 is the one reported
    # [measured]. Only the Sidecar machines (35..39, 42, 43, 46..52) report a 04.
    win = (0, 1, 3, 4, 5, 7, 9, 11)
    want = sorted({k0[t].reported_tag for t in win if k0[t].machine in (*range(35, 40), 42, 43, *range(46, 53))})
    got = sorted({t["tag"] for t in trig})
    check(f"reports {name}: 04 (the trigs): the tags = the reader's (SAMPLER's 0x29c1 fixed)", [] if want == got else [(want, got)])
    return fx


def t_stock(e):
    s, clk, card, proj = t_live(e, "stock", locks=True)
    tag_reports(e, "stock", s, clk, card, proj)


def t_tags(e):
    s, clk, card, proj = t_live(e, "tags")
    tag_reports(e, "tags", s, clk, card, proj)


def t_arps(e):
    s, clk, card, proj = t_live(e, "arps")
    tag_reports(e, "arps", s, clk, card, proj)


def fx_expect(proj, steps=range(16)):
    """The FX track's words 38..41 on each step as 20 reports them: a locked word replaces the kit's, per word."""
    k, pat = proj.kits[0], proj.patterns[1]
    return [tuple(pat.fx_word(i, st) if pat.fx_word(i, st) is not None else k.fx[i] for i in range(4)) for st in steps]


def t_sendfx(e):
    s, clk, card, proj = t_live(e, "sendfx", locks=True)
    fx = tag_reports(e, "sendfx", s, clk, card, proj)
    seen = {v for _, v in S.changes([(w, tuple(ws[2:])) for w, t, ws in fx if t == 12], 0)}
    want = set(fx_expect(proj))
    check("reports sendfx: 20 on the FX track: the word tuples over a bar (kit words, hi-only, lo-only, both-half locks) = "
          "the reader's", [] if want == seen else [(sorted(want - seen), sorted(seen - want))])
    sfx = {(t, w) for _, t, ws in fx if t < 12 and ws for w in ws[:1]}
    pat = proj.patterns[1]
    exp = {(t, w) for t in (0, 1) for st in range(16) if (w := pat.sfx_word(t, st)) is not None}
    check("reports sendfx: 20 on tracks 0 and 1: the locked SFX words are all reported", [] if exp <= sfx else [sorted(exp - sfx)])


def t_fullpat(e):
    s, clk, card, proj = t_live(e, "fullpat", locks=True)
    # 72 rows were given to each (A01: 64 stock + the 8 FX rows); the firmware's full rebuild kept these [measured]
    got = (len(proj.patterns[1].used()), len(proj.patterns[2].used()))
    check("fullpat: the reader sees A01's 70 rows (the rows of FX 41 dropped) and A02's 71", [] if got == (70, 71) else [got])
    fxrows = sorted(r.type for r in proj.patterns[1].used() if r.track == 12)
    check("fullpat: A01 keeps FX rows 42, 43, 44, 46, 47, 48", [] if fxrows == [42, 43, 44, 46, 47, 48] else [fxrows])


def t_pool(e):
    """Pool entry 1 loaded onto RS (track 2) by SOUND MANAGER: its tag and arp as the reader has them (tags: U1 tag 1;
    arps: arp 0x2a5). A pool entry is listed only when it has a name (mk_fixtures.py names the ones it sets)."""
    for name in ("tags", "arps"):
        s, clk, card = loaded(e, name)
        proj = fixture(name)
        ev, t2 = U.sound_manager(250, True, load=True)
        s2 = e.run(f"imp-{name}-pool", t2 + 300, [(50, "press", "RS")] + ev, snap=s, start=clk, card=card, save=True)
        lv = live_sound(live_kits(e, s2), 0, 2)
        w = proj.pool[0]
        want = {"machine": w.machine, "arp": w.arp, "tag": w.tag}
        if not 35 <= w.machine <= 43:      # a stock machine is mapped to what the track can play (8 on RS is 4)
            del want["machine"]
        check(f"pool {name}: entry 1 on RS: machine, arp and tag = the reader's", [] if {k: lv[k] for k in want} == want else [(lv, want)])


def t_oldway(e):
    """M2 (B2 review): a slot with the tag in slot 41 (the old way) loaded BY THE FIRMWARE, compared with the live kit as
    `live` does. The image is `tags` with a test-only byte edit (old_way_edit; 0.5.1.1 cannot write such a slot): 0021's
    load migrates the tag out of slot 41 (and clears it there), so the live tags must equal the reader's."""
    proj = fixture("oldway")
    old = [s for k in proj.kits for s in k.sounds if s.old_way]
    check("oldway: the edited image holds old-way sounds (reader: slot 47 zero, slot 41 the tag)", [] if len(old) >= 10 else [len(old)])
    s, clk, card, proj = t_live(e, "oldway")
    lk = live_kits(e, s)
    got = [live_sound(lk, 0, t)["tag"] for t in range(12) if 35 <= proj.kits[1].sounds[t].machine <= 39]
    want = [x.tag for x in proj.kits[1].sounds if 35 <= x.machine <= 39]
    check("oldway: kit 0's U1..U5 tags are live (migrated out of slot 41, not lost)", [] if got == want and len(want) >= 5 and all(want) else [(got, want)])
    tag_reports(e, "oldway", s, clk, card, proj)
    # failing first: a reader that does not migrate (the tag stays 0, the SFX word is the tag) must disagree
    orig = F.Sound.tag
    F.Sound.tag = property(lambda self: self.slot47 if self.machine in range(35, 40) else orig.fget(self))
    try:
        n = len(compare_kits(e, s, fixture("oldway")))
    finally:
        F.Sound.tag = orig
    U.check(f"oldway: a reader without the old-way migration fails the live comparison ({n} mismatches, floor 9)", n >= 9)


def t_adoptstock(e):
    """Core storage: 0.5.1.1's `stock` project (no tag, no arp code, no FX word 38..41) loads through the adopt handlers (both
    called: its sounds and kits carry no layout ID) and adopts nothing: no core_store_set in the load, every sound's and
    kit's field 0 (the live comparison against the reader as `live`)."""
    if no_adopt():
        return
    s, clk, card, proj = t_live(e, "stock")
    n = e._adopt.get("stock", {})
    U.check(f"adoptstock: the load calls us_adopt and sfu_adopt and no core_store_set ({n})",
            n.get("us_adopt", 0) >= 12 * 128 and n.get("sfu_adopt", 0) >= 128 and n.get("store_set", 0) == 0)
    b = live_kits(e, s)
    fx = e.peek(s, LIVE_FX, KIT_STEP * 127 + 8)
    bad = [(k, t) for k in range(128) for t in range(12) if live_sound(b, k, t)["arp"] or live_sound(b, k, t)["tag"]]
    bad += [(k, "FX") for k in range(128) if any(fx[KIT_STEP * k:KIT_STEP * k + 8])]
    check("adoptstock: every field of the 128 kits 0", bad)


def t_adoptsave(e):
    """Core storage: SAVE carries the layout ID. `tags` (sound fields) and `sendfx` (kit fields) loaded, then LOAD PROJECT of the
    same slot after a SAVE TO it (pj_emu saveto, then load): the card's slot holds this build's layout ID in every sound and kit,
    the fields read as the reader's (`live`), and the reload adopts nothing (no us_adopt / sfu_adopt call)."""
    if no_adopt():
        return
    lid = layout_id()
    for name in ("tags", "sendfx"):
        s, clk, card = loaded(e, name)
        at = adopt_addrs()
        ev, t = MK.tok_events(PJ.seq("saveto", SLOT), 100)     # PROJECT MANAGER: SAVE TO the slot it came from
        s1 = e.run(f"imp-{name}-resave", t + 300, ev, snap=s, start=clk, save=True, card=card, extra=["--card-save"])
        clk += t + 300
        ev, t = MK.tok_events(PJ.seq("load", SLOT), 100)
        s2 = e.run(f"imp-{name}-reload", t + 300, ev, snap=s1, start=clk, save=True, card=card,
                   count=[at["us_adopt"], at["sfu_adopt"]])
        calls = (e.counts.get(at["us_adopt"], 0), e.counts.get(at["sfu_adopt"], 0))
        with open(card, "rb") as f:
            f.seek(PJ.SLOT0 + 0x200000 * (SLOT - 1))
            img = f.read(0x200000)
        p = F.Project(img)
        sid = {int.from_bytes(x.raw[0x73:0x77], "big") for k in p.kits for x in k.sounds}
        sid |= {int.from_bytes(x.raw[0x73:0x77], "big") for x in p.pool}
        start = F.HEADER + F.PAT_SIZE * F.PATTERNS
        offs = [m for m in range(start, len(img) - F.SND) if img[m:m + 4] == F.MAGIC and img[m + 0x9e:m + 0xa2] == F.SENTINEL]
        kid = {int.from_bytes(img[offs[12 * k] + F.FX_OFFSET + 8:offs[12 * k] + F.FX_OFFSET + 12], "big") for k in range(F.KITS)}
        U.check(f"adoptsave {name}: the saved slot's sounds and kits all carry the layout ID {lid:#010x} (sounds {sorted(map(hex, sid))[:3]}, "
                f"kits {sorted(map(hex, kid))[:3]})", sid == {lid} and kid == {lid})
        U.check(f"adoptsave {name}: the reload calls no adopt handler {calls}", calls == (0, 0))
        check(f"adoptsave {name}: after SAVE and reload the fields = the reader's of the fixture", compare_kits(e, s2, fixture(name)))


# the mismatches each shifted reader must produce on the 0.5.1.1 build's live memory: measured, then used as floors
SHIFT_FLOOR = {"OFF_TAG": 12, "OFF_ARP": 15, "FX_OFFSET": 3, "OFF_SFX": 4, "OFF_MACHINE": 1536, "ROWS_AT": 10, "FX_SWAP": 6}


def t_shift(e):
    """Failing first: a reader with one offset moved by a byte must disagree with the firmware, by at least the floor.
    Kit fields against the live kits; the lock-row decode (ROWS_AT, the FX types' halves swapped) against the live locks."""
    for name, attr, delta, what in (("tags", "OFF_TAG", 1, "kits"), ("arps", "OFF_ARP", 1, "kits"),
                                    ("sendfx", "FX_OFFSET", 2, "kits"), ("sendfx", "OFF_SFX", 1, "kits"),
                                    ("tags", "OFF_MACHINE", 1, "kits"), ("sendfx", "OFF_MACHINE", 1, "kits"),
                                    ("sendfx", "ROWS_AT", 1, "locks"), ("sendfx", "FX_SWAP", 0, "locks")):
        s, clk, card = loaded(e, name)
        if attr == "FX_SWAP":          # the hi and lo halves of an FX lock read from each other's rows
            orig = F.Pattern.fx_lock
            F.Pattern.fx_lock = lambda self, i, step: orig(self, i, step)[::-1]
            try:
                n = len(compare_locks(e, s, fixture(name)))
            finally:
                F.Pattern.fx_lock = orig
        else:
            old = getattr(F, attr)
            setattr(F, attr, old + delta)
            try:
                p = fixture(name)
                n = len(compare_kits(e, s, p) if what == "kits" else compare_locks(e, s, p))
            finally:
                setattr(F, attr, old)
        floor = SHIFT_FLOOR[attr]
        U.check(f"shift: {attr} {'+ %d ' % delta if delta else 'halves swapped '}on {name}: the {what} comparison fails "
                f"({n} mismatches, floor {floor})", n >= floor)


def t_reader(e):
    import unittest
    import test_oldfmt
    r = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromModule(test_oldfmt))
    U.check("reader: tools/test_oldfmt.py passes", r.wasSuccessful())


TESTS = {"reader": t_reader, "stock": t_stock, "tags": t_tags, "arps": t_arps, "sendfx": t_sendfx, "fullpat": t_fullpat,
         "pool": t_pool, "oldway": t_oldway, "shift": t_shift, "adoptstock": t_adoptstock, "adoptsave": t_adoptsave}


def main():
    args = sys.argv[1:]
    tag = args.pop(0) if args and args[0] not in TESTS and args[0] not in ("old", "all") else "rel0-5-1-1"
    names = list(TESTS) if not args or args in (["old"], ["all"]) else args
    e = U.Emu(tag)
    global HOMES
    try:
        HOMES = os.environ.get("IMP_HOMES") or ("fields" if U.sym("us_adopt") else "old")
    except KeyError:
        HOMES = os.environ.get("IMP_HOMES") or "old"
    print(f"homes: {HOMES}")
    for n in names:
        print(f"== {n}", flush=True)
        TESTS[n](e)
    print(f"\nimp: {'ALL PASS' if not U.fails else 'FAILED: ' + str(len(U.fails))}")
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
