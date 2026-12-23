#!/usr/bin/env python3
"""tools/oldfmt.py - a reader of the Sidecar 0.5.x project format: what the new core must keep (the core-ar2 port, design M1).

    python3 tools/oldfmt.py SLOT.bin [--json]       print what one +Drive slot image (2 MB) holds

A Rytm project saved to a +Drive slot (and the stored project in RAM, which the slot copies) holds, for the Sidecar
mods of 0.5.x, these values; this module decodes all of them from a slot image and nothing else, so that the core storage step's
adoption handlers and the converter are checked against it. Where each value is [measured on the 0.5.1.1 build, OS 1.74,
rytm-emu: tools/emu/mk_fixtures.py makes the images, tools/emu/imp_emu.py old checks every value against what the
emulator reports for the same project].

The slot image (2,097,152 B, at 0x10000000 + 0x200000 (n - 1) on the card):
  +0x00        24 B   header: 0xbeefbace, version 9 (BE u32), the project name (16 B)
  +0x18        129 patterns of 13,101 B: pattern 0 the working one, 1..128 the bank (A01 = 1)
  then         129 kit records of 2,610 B (kit 0 of the list is the active kit's project copy, then kits 0..127):
               46 B, 12 sounds of 162 B, 620 B of kit data; the first record is 4 B longer
  then         the pool: 128 sounds of 162 B (after a gap)
The sounds are found by their magic (0xbeefbace ... sentinel 0xbacef00c at +0x9e), not by a computed offset: the gaps
between the groups differ by a few bytes (a 4 B difference after the first kit record, 22,954 B before the pool).

A stored sound (162 B; slot k at +0x1c + 2 k, big-endian u16; re/subsystems/sound-storage.md):
  +0x6e  slot 41  sound index 0: SFX1 / SFX2 (stock): hi = bits 8..14 (SFX1), lo = bits 1..7 (SFX2)
  +0x78  slot 46  the arp code, 10 bits (0 = off; more than 0x3ff is read as 0 by 0021's load)
  +0x7a  slot 47  the tag, 14 bits; only for machines 35..39 (U1..U5) and 42 (MD: only 0x224d), else 0 on load
  +0x7c           the machine
  A tag set the old way (before 2026-10-16: slot 41 set, slot 47 zero, a U machine) is the tag of slot 41 & 0x3fff
  (0021's us_tag_load_c migrates it). The SAMPLER (machine 43) has no stored tag: the report says 0x29c1.
A stored kit: the four SEND FX words 38..41 at kit +0x816 (= the first sound + 2024), 4 x BE u16, each hi = bits 8..14
  (0025 "P2..P5 hi"), lo = bits 1..7; bits 15 and 0 are 0.
A stored pattern (13,101 B): trig bits at +4 + 641 t (t 0..12, 64 steps x 14 bits, BE; bit 0x80 of a step's 14 bits
  is the trig [sfx_emu.py]), the lock rows at +0x2091: 72 rows of 66 B = type, track, 64 steps (0xff = no lock;
  0xff in the type = unused row). A row whose bytes 0, 1 are 0x80 0x80 continues the row before it (the fine half).
  Lock types 0..41 are stock's (type 41 on a track = sound index 0, SFX1/SFX2: coarse + fine row), types 42..45
  on track 12 are the Sidecar's hi halves of SEND FX words 38..41 (0025) and 46..49 the lo halves.
"""
import gzip
import json
import re
import struct
import sys
from pathlib import Path

SLOT_SIZE = 0x200000
HEADER = 24
PATTERNS = 129
PAT_SIZE = 13101
SND = 162
KITS = 129            # the active kit's project copy, then kits 0..127
POOL = 128
FX_OFFSET = 2024      # the kit's FX words 38..41, from the kit's first sound
ROWS_AT, ROW_SIZE, NROWS = 0x2091, 66, 72
MAGIC, SENTINEL = bytes.fromhex("beefbace"), bytes.fromhex("bacef00c")

OFF_SFX, OFF_ARP, OFF_TAG, OFF_MACHINE = 0x6e, 0x78, 0x7a, 0x7c      # a stored sound's slots 41, 46, 47 and machine

U_FIRST, U_SLOTS = 35, 5
DD_MACHINE, MD_TAG = 42, 0x224d
SAMPLER_MACHINE, SAMPLER_TAG = 43, 0x29c1
FX_FIRST_TYPE = 42    # types 42..45 hi, 46..49 lo, on track 12, FX words 38..41
FX_TRACK = 12
SFX_TYPE = 41


def u16(b, a):
    return b[a] << 8 | b[a + 1]


class Sound:
    def __init__(self, raw):
        self.raw = bytes(raw)
        r = self.raw
        self.machine = r[OFF_MACHINE]
        self.sfx = u16(r, OFF_SFX)            # slot 41: sound index 0
        self.slot46 = u16(r, OFF_ARP)
        self.slot47 = u16(r, OFF_TAG)

    @property
    def sfx1(self):
        return self.sfx >> 8 & 0x7f

    @property
    def sfx2(self):
        return self.sfx >> 1 & 0x7f

    @property
    def arp(self):
        """The arp code as 0021's load reads it: 10 bits, anything above is 0."""
        return self.slot46 if self.slot46 <= 0x3ff else 0

    @property
    def tag(self):
        """The tag as 0021's us_tag_load_c reads it (14 bits, 0 = none), incl. the old-way migration."""
        m, tag = self.machine, self.slot47
        if m == DD_MACHINE:
            tag = tag if tag == MD_TAG else 0
        elif not U_FIRST <= m < U_FIRST + U_SLOTS:
            tag = 0
        elif not tag and self.sfx:                    # tagged the old way: sound index 0 held it
            tag = self.sfx & 0x3fff
        return tag if tag <= 0x3fff else 0

    @property
    def old_way(self):
        """True when the tag comes from slot 41 (slot 47 zero, a U machine): a project saved before 2026-10-16."""
        return (U_FIRST <= self.machine < U_FIRST + U_SLOTS and not self.slot47 and bool(self.sfx)
                and (self.sfx & 0x3fff) != 0)

    @property
    def reported_tag(self):
        """The tag the 0x03 / 0x04 reports carry (0021 ext_render): SAMPLER's is fixed."""
        return SAMPLER_TAG if self.machine == SAMPLER_MACHINE else self.tag


class Kit:
    def __init__(self, sounds, fx_raw):
        self.sounds = sounds
        self.fx_raw = fx_raw
        self.fx = [u16(fx_raw, 2 * i) for i in range(4)]   # FX words 38..41

    def fx_hi(self, i):
        return self.fx[i] >> 8 & 0x7f

    def fx_lo(self, i):
        return self.fx[i] >> 1 & 0x7f


class Row:
    def __init__(self, raw):
        self.type, self.track = raw[0], raw[1]
        self.steps = bytes(raw[2:])
        self.used = self.type != 0xff
        self.cont = raw[0] == 0x80 and raw[1] == 0x80

    def value(self, step):
        v = self.steps[step]
        return None if v == 0xff else v


class Pattern:
    def __init__(self, raw):
        self.raw = bytes(raw)
        self.rows = [Row(self.raw[ROWS_AT + ROW_SIZE * i:ROWS_AT + ROW_SIZE * (i + 1)]) for i in range(NROWS)]

    def used(self):
        return [r for r in self.rows if r.used]

    def trig(self, track, step):
        """The trig bit of track `track` (0..12) on step 0..63."""
        a = 4 + 641 * track
        n = int.from_bytes(self.raw[a:a + 112], "big")
        return bool(n >> (14 * (63 - step)) & 0x80)

    def row_of(self, typ, track):
        for r in self.rows:
            if r.used and not r.cont and r.type == typ and r.track == track:
                return r
        return None

    def fx_lock(self, i, step):
        """(hi, lo) of FX word 38 + i's lock on `step`: each a 7-bit value or None (that half has no lock)."""
        hi, lo = self.row_of(FX_FIRST_TYPE + i, FX_TRACK), self.row_of(FX_FIRST_TYPE + 4 + i, FX_TRACK)
        return (hi.value(step) if hi else None, lo.value(step) if lo else None)

    def sfx_lock(self, track, step):
        """(coarse, fine) of track's sound index 0 lock on `step` (type 41 + the 0x80 0x80 row after it), None when absent."""
        for i, r in enumerate(self.rows):
            if r.used and not r.cont and r.type == SFX_TYPE and r.track == track:
                nxt = self.rows[i + 1] if i + 1 < NROWS else None
                fine = nxt.value(step) if nxt is not None and nxt.cont else None
                return r.value(step), fine
        return None, None


    def fx_word(self, i, step):
        """The lock word the firmware builds for FX word 38 + i on `step` (hi << 8 | lo << 1; a half with no lock is 0
        in it, not the kit's), None when neither half is locked [measured: the live lock array after LOAD PROJECT]."""
        hi, lo = self.fx_lock(i, step)
        return None if hi is None and lo is None else (hi or 0) << 8 | (lo or 0) << 1

    def sfx_word(self, track, step):
        """The same for the track's sound index 0 (SFX1 / SFX2): coarse << 8 | fine << 1, None without a coarse lock."""
        coarse, fine = self.sfx_lock(track, step)
        return None if coarse is None else coarse << 8 | (fine or 0) << 1


class Project:
    def __init__(self, image):
        b = bytes(image)
        if len(b) != SLOT_SIZE or b[:4] != MAGIC:
            raise ValueError("not a slot image")
        self.version = struct.unpack(">I", b[4:8])[0]
        if self.version != 9:
            raise ValueError(f"slot version {self.version}, not 9")
        self.name = b[8:24].split(b"\0")[0].decode("ascii", "replace")
        self.patterns = [Pattern(b[HEADER + PAT_SIZE * i:HEADER + PAT_SIZE * (i + 1)]) for i in range(PATTERNS)]
        start = HEADER + PAT_SIZE * PATTERNS
        offs = [m.start() for m in re.finditer(re.escape(MAGIC), b) if m.start() >= start]
        offs = [o for o in offs if b[o + 0x9e:o + 0xa2] == SENTINEL]
        if len(offs) != (KITS * 12 + POOL):
            raise ValueError(f"{len(offs)} sounds after the patterns, not {KITS * 12 + POOL}")
        snd = [Sound(b[o:o + SND]) for o in offs]
        self.kits = []
        for k in range(KITS):
            first = offs[12 * k]
            if offs[12 * k + 11] != first + 11 * SND:
                raise ValueError(f"kit record {k}'s sounds are not consecutive")
            self.kits.append(Kit(snd[12 * k:12 * k + 12], b[first + FX_OFFSET:first + FX_OFFSET + 8]))
        self.pool = snd[KITS * 12:]

    def summary(self):
        """The non-default values, as plain data (the --json output)."""
        out = {"name": self.name, "sounds": [], "kit_fx": [], "rows": []}
        for ki, k in enumerate(self.kits):
            for t, s in enumerate(k.sounds):
                if s.tag or s.arp or s.sfx or s.machine in (DD_MACHINE, SAMPLER_MACHINE):
                    out["sounds"].append({"kit": ki - 1, "track": t, "machine": s.machine, "tag": s.tag, "arp": s.arp,
                                          "sfx": s.sfx})
            if any(k.fx):
                out["kit_fx"].append({"kit": ki - 1, "fx": k.fx})
        for j, s in enumerate(self.pool):
            if s.tag or s.arp or s.sfx or s.machine in (DD_MACHINE, SAMPLER_MACHINE):
                out["sounds"].append({"pool": j, "machine": s.machine, "tag": s.tag, "arp": s.arp, "sfx": s.sfx})
        for pi, p in enumerate(self.patterns):
            u = p.used()
            if u:
                out["rows"].append({"pattern": pi, "used": len(u), "types": sorted({(r.type, r.track) for r in u})})
        return out


def load(path):
    """A fixture's slot image: raw, or gzipped (*.slot.gz)."""
    p = Path(path)
    return Project(gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    proj = load(args[0])
    s = proj.summary()
    if "--json" in sys.argv:
        print(json.dumps(s, indent=1))
    else:
        print(f"{proj.name}: {len(s['sounds'])} sounds with a value, {len(s['kit_fx'])} kits with FX words, "
              f"{len(s['rows'])} patterns with rows")
