#!/usr/bin/env python3
"""tools/emu/mk_fixtures.py - make the old-format project fixtures (the core-ar2 port, design M0) on the 0.5.1.1 build.

    RYTM_EMU=... RYTM_OUT_ROOT=... RYTM_TEENSY=... .venv/bin/python tools/emu/mk_fixtures.py [TAG] [NAME ...]

TAG: the 0.5.1.1 release image's build (default rel0-5-1-1: OS 1.74, `make release` at v0.5.1.1) with its base from
tools/emu/us_base.sh TAG. NAME: some of the projects below (default: all). Writes tools/emu/fixtures/old051/NAME.slot.gz
(the project's 2 MB +Drive slot image, as the card holds it, gzipped) and fixtures.json (what each project was given).

Nothing is edited in an image. Each project is made as the firmware makes one:
  1. LOAD PROJECT > CREATE NEW (the stock new project: generic names, no factory content);
  2. the project's values go into the RAM project's stored arrays (the same addresses the mods and sfx_emu.py use:
     the stored sounds' slots 41, 46, 47 and machine byte, the kits' FX words 0x816..0x81D, the pattern's row pool and
     trig bits), then POWER-OFF and a cold boot: the firmware loads them (sound_load, the kit loader, the lock
     loader: 0021's and 0025's detours run);
  3. SAVE PROJECT AS slot 3: the firmware writes the slot (sound_save, the kit saver, the 129 full pattern rebuilds).
The slot image is read from the card file. So the bytes are the 0.5.1.1 firmware's own output, and what a project
"holds" is whatever survived that load and save; tools/emu/imp_emu.py old compares the reader (tools/oldfmt.py)
with what the 0.5.1.1 emulator reports for the same project (live memory after LOAD PROJECT, and the host reports).
A pre-2026-10-16 tag (sound index 0 / slot 41, slot 47 zero) cannot be made: 0021's load migrates it, so the saved
slot already has it in slot 47 (see fixtures.json "notes").
"""
import gzip
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U          # noqa: E402
import sfx_emu as S         # noqa: E402
import pj_emu as PJ         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fixtures", "old051")
SLOT = 3                    # every project is saved as slot 3 of a fresh clone of the base card

# ---- the RAM project's stored arrays (OS 1.74, 0.5.1.1) [measured: pj_x1 snapshot against its slot image]
COPY = 0x407658e5           # the active kit's project copy (a stored kit record: 46 B, 12 sounds, kit data)
KIT0_S0 = 0x40766349        # stored kit 0's first sound; kit k at + 2610 k
KIT_STEP, SND = 2610, 162
POOL0 = 0x407bd2b7          # the pool's 128 sounds, 162 B each
PAT0 = 0x405c8f38           # stored pattern 0 = the working one, bank pattern i at + 13101 i (A01 = 1)
PAT = 13101
ROWS, ROW = 0x2091, 66      # a pattern's 72 lock rows


def kit_sound(k, t):
    """The stored sound (kit k, track t): its address; for kit 0 also the project copy's (power-off saves the copy)."""
    a = [KIT0_S0 + KIT_STEP * k + SND * t]
    if k == 0:
        a.append(COPY + 0x2e + SND * t)
    return a


def kit_fx(k):
    """The kit's four FX words 38..41: stored kit +0x816 (the sound 0 + 2024)."""
    a = [KIT0_S0 + KIT_STEP * k + 2024]
    if k == 0:
        a.append(COPY + 0x816)
    return a


def pool_sound(j):
    return [POOL0 + SND * j]


def pool_edit(j, **kw):
    return sound_edit(pool_sound(j), name=f"POOL {j + 1}", **kw)


def sound_edit(addrs, machine=None, arp=None, tag=None, sfx=None, name=None):
    """Stored sound: machine +0x7c, slot 46 (arp, +0x78/79), slot 47 (tag, +0x7a/7b), slot 41 (sound index 0, +0x6e/6f)."""
    ed = {}
    for a in addrs:
        if machine is not None:
            ed[a + 0x7c] = bytes([machine])
        if arp is not None:
            ed[a + 0x78] = arp.to_bytes(2, "big")
        if tag is not None:
            ed[a + 0x7a] = tag.to_bytes(2, "big")
        if sfx is not None:
            ed[a + 0x6e] = sfx.to_bytes(2, "big")
        if name is not None:       # a pool entry counts as occupied (SOUND MANAGER lists it) only with a name [measured]
            ed[a + 0x0c] = name.encode().ljust(16, b"\0")
    return ed


def row(typ, track, steps):
    v = bytearray([0xff] * 64)
    for s, x in steps.items():
        v[s] = x
    return bytes([typ, track]) + bytes(v)


def pattern_rows(p, rows):
    """The pattern's row pool: rows (66 B each, in order) from row 0, the rest unused (0xff)."""
    blob = b"".join(rows) + b"\xff" * (ROW * (72 - len(rows)))
    return {PAT0 + PAT * p + ROWS: blob}


def trigs(e, snap, p, track, steps, flags=0x381):
    """Pattern p's trig bits for `track` on `steps` (64 x 14 bits at +4 + 641 t), as sfx_emu.trig_bits."""
    a = PAT0 + PAT * p + 4 + 641 * track
    n = int.from_bytes(e.peek(snap, a, 112), "big")
    for i in steps:
        sh = 14 * (63 - i)
        n = (n & ~(0x3fff << sh)) | (flags << sh)
    return {a: n.to_bytes(112, "big")}


U1, U2, U3, U4, U5, DD, SAMPLER = 35, 36, 37, 38, 39, 42, 43
MD_TAG, SAMPLER_TAG = 0x224d, 0x29c1


def p_stock(e, snap):
    return {}, "the stock new project: no tag, arp, FX word or FX lock"


def p_tags(e, snap):
    ed = {}
    # kit 0 (the active kit: its tracks play, so the host reports them): U1..U5, MD, SAMPLER, then stock Sidecar machines
    for t, (m, tag) in enumerate([(U1, 1), (U2, 0x3fff), (U3, 0x1234), (U4, 0x2000), (U5, 0x0155), (DD, MD_TAG),
                                  (SAMPLER, 0), (46, 0), (47, 0), (48, 0), (49, 0), (50, 0)]):
        ed.update(sound_edit(kit_sound(0, t), machine=m, tag=tag))
    # other kits: all five U slots, an untagged U sound, MD, the last kit
    for k, t, m, tag in [(1, 0, U1, 0x0a0a), (1, 3, DD, MD_TAG), (2, 4, U2, 0), (64, 5, U3, 2), (127, 11, U5, 0x3fff),
                         (127, 0, U4, 0x1111)]:
        ed.update(sound_edit(kit_sound(k, t), machine=m, tag=tag))
    # the pool
    for j, m, tag in [(0, U1, 1), (1, DD, MD_TAG), (5, U5, 0x3fff), (127, U2, 0x1111)]:
        ed.update(pool_edit(j, machine=m, tag=tag))
    for t in range(12):
        ed.update(trigs(e, snap, 1, t, [0]))
    return ed, "tags: U1..U5, MD, SAMPLER and stock Sidecar machines in kit 0, other kits, pool entries"


ARPS0 = [0x001, 0x3ff, 0x2a5, 0x31a, 0x200, 0x100, 0x0ff, 0x155, 0x2aa, 0x007, 0x3c0, 0x040]


def p_arps(e, snap):
    ed = {}
    for t, a in enumerate(ARPS0):                          # every track of kit 0, whatever its machine
        ed.update(sound_edit(kit_sound(0, t), arp=a))
    ed.update(sound_edit(kit_sound(0, 0), machine=U1, arp=0x3ff, tag=0x1234))        # tag and code side by side
    ed.update(sound_edit(kit_sound(3, 0), machine=U2, arp=0x2a5, tag=0x0777))
    ed.update(sound_edit(kit_sound(127, 0), arp=0x155))
    ed.update(sound_edit(kit_sound(60, 7), arp=0x3ff))
    ed.update(pool_edit(0, machine=8, arp=0x2a5))
    ed.update(pool_edit(9, machine=U3, arp=0x001, tag=0x3fff))
    for t in range(12):
        ed.update(trigs(e, snap, 1, t, [0]))
    return ed, "arp codes (10 bits) on every track of kit 0, with a tag, in other kits and in the pool"


def lock_rows_sendfx():
    """A01's FX track (12) rows 42..45 (hi, FX 38..41) and 46..49 (lo): hi-only, lo-only and both-half locks."""
    return [row(42, 12, {0: 0x21, 4: 0x55}),                # FX 38: step 1 hi only, step 5 hi + lo
            row(43, 12, {}),                                # FX 39: lo only on step 2 (its hi row empty)
            row(44, 12, {8: 0x30}),                         # FX 40: step 9 both halves
            row(45, 12, {8: 0x7e, 12: 0x01}),               # FX 41: step 9 hi + lo, step 13 hi only
            row(46, 12, {4: 0x03}),
            row(47, 12, {1: 0x11}),
            row(48, 12, {8: 0x05}),
            row(49, 12, {8: 0x7f})]


def p_sendfx(e, snap):
    ed = {}
    words = {0: [0x1100, 0x2200, 0x3300, 0x4400], 1: [0x7f7e, 0x0002, 0x7e00, 0x017e], 127: [0x2a54, 0x0000, 0x0100, 0x7e7e]}
    for k, w in words.items():
        b = b"".join(x.to_bytes(2, "big") for x in w)
        for a in kit_fx(k):
            ed[a] = b
    # SFX1/SFX2 (sound index 0, slot 41) in sounds, and SFX locks (stock type 41 + the fine slot 0x80 0x80)
    ed.update(sound_edit(kit_sound(0, 0), sfx=0x1100))
    ed.update(sound_edit(kit_sound(0, 3), sfx=0x7f7e))
    ed.update(sound_edit(kit_sound(5, 2), sfx=0x0002))
    ed.update(sound_edit(kit_sound(127, 11), sfx=0x0100))
    rows = [row(41, 0, {0: 0x33, 4: 0x44, 8: 0x10}), bytes([0x80, 0x80]) + row(0, 0, {0: 0x21, 4: 0x05})[2:],   # coarse + fine
            row(41, 1, {2: 0x44})] + lock_rows_sendfx()
    ed.update(pattern_rows(1, rows))
    for t in (0, 1, 12):
        ed.update(trigs(e, snap, 1, t, [0, 1, 2, 4, 8, 12]))
    return ed, "SEND FX words in kits, SFX in sounds, SFX locks, FX locks (hi-only, lo-only, both) in A01"


def p_fullpat(e, snap):
    stock = [row(1 + i // 12, i % 12, {s: (7 * i + 3 * s) & 0x7f for s in range(0, 64, 9 + i % 5)}) for i in range(64)]
    ed = pattern_rows(1, stock + lock_rows_sendfx())           # 64 stock + 8 Sidecar = all 72 rows
    full = [row(1 + i // 12, i % 12, {s: (5 * i + s) & 0x7f for s in range(0, 64, 7 + i % 4)}) for i in range(72)]
    ed.update(pattern_rows(2, full))                           # A02: 72 stock rows, no room for ours
    for k_a in kit_fx(0):
        ed[k_a] = bytes.fromhex("1100220033004400")
    for t in (0, 5, 12):
        ed.update(trigs(e, snap, 1, t, [0, 1, 4, 8, 12]))
    return ed, "A01 with all 72 rows (64 stock + the 8 FX rows), A02 with 72 stock rows"


PROJECTS = {"stock": p_stock, "tags": p_tags, "arps": p_arps, "sendfx": p_sendfx, "fullpat": p_fullpat}


def tok_events(tokens, at):
    """pj_emu's panel tokens ("DOWN*2", "F+UP*16", "w:100") as Emu.run events from M-instruction `at`."""
    ev, t = [], at
    for tok in tokens:
        if tok.startswith("w:"):
            t += int(tok[2:])
            continue
        n = 1
        if "*" in tok:
            tok, n = tok.split("*")
            n = int(n)
        for _ in range(n):
            if "+" in tok:
                hold, key = tok.split("+", 1)
                ev += [(t, "press", ("FUNC" if hold == "F" else hold) + ":80M"), (t + 20, "press", key)]
                t += 130
            else:
                ev.append((t, "press", tok))
                t += 50
    return ev, t


def slot_image(card, n):
    with open(card, "rb") as f:
        f.seek(PJ.SLOT0 + 0x200000 * (n - 1))
        return f.read(0x200000)


def make(e, name):
    card = U.card_copy(e, "mk-" + name)
    ev, t = tok_events(PJ.seq("createnew"), 100)
    s = e.run(f"mk-{name}-new", t + 200, ev, save=True, card=card, extra=["--card-save"])
    clk = e.clock + t + 200
    ed, what = PROJECTS[name](e, s)
    s, _ = S.poke_boot(e, f"mk-{name}", ed, snap=s, start=clk, card=card)      # poke, power-off, cold boot
    ev, t = tok_events(PJ.seq("saveas", SLOT), 100)
    e.run(f"mk-{name}-save", t + 300, ev, snap=s, start=4400, save=True, card=card, extra=["--card-save"])
    img = slot_image(card, SLOT)
    assert img[:4] == bytes.fromhex("beefbace"), name
    return img, what


def main():
    args = sys.argv[1:]
    tag = args.pop(0) if args and args[0] not in PROJECTS else "rel0-5-1-1"
    names = args or list(PROJECTS)
    e = U.Emu(tag)
    os.makedirs(OUT, exist_ok=True)
    meta_path = os.path.join(OUT, "fixtures.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    for name in names:
        print(f"== {name}", flush=True)
        img, what = make(e, name)
        with open(os.path.join(OUT, f"{name}.slot.gz"), "wb") as f:
            f.write(gzip.compress(img, 9, mtime=0))
        meta[name] = {"what": what, "sha256": hashlib.sha256(img).hexdigest(), "build": tag, "slot": SLOT}
        print(f"   {name}: {meta[name]['sha256'][:16]}  {os.path.getsize(os.path.join(OUT, name + '.slot.gz'))} B gz")
    meta["notes"] = ("0.5.1.1 (v0.5.1.1, OS 1.74). An old-way tag (before 2026-10-16: sound index 0 / slot 41 set, slot 47 "
                     "zero) cannot be made: 0021's sound load migrates it, so the saved slot holds it in slot 47.")
    json.dump(meta, open(meta_path, "w"), indent=1, sort_keys=True)
    print("fails:", U.fails)
    sys.exit(1 if U.fails else 0)


if __name__ == "__main__":
    main()
