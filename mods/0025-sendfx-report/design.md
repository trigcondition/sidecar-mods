# 0025-sendfx-report: the Sidecar send FX values to the USB host (2026-10-16)

Milestone M1 of the Sidecar send FX plan (rytm-teensy `docs/superpowers/specs/2026-10-16-sidecar-send-fx-storage.md`,
which also holds M0's stock measurements and the designs of the tag move and of persistent FX 38..41 locks). OS 1.73
only. The reporter writes nothing the firmware reads; since M1b the mod also stores FX words 38..41 (below). Emulator
only; never flashed.

## What it sends

Every audio block it reads the per-track trig array (`trig_sound_array`, 0x8000e5b0 + 84 t: the words the trig loop
last wrote, after p-locks, before the LFO) and sends a track whose words changed since it last sent them:

| track | words | message (rytm-teensy `sim/protocol.py` SENDFX, 0x20) |
|---|---|---|
| 0..11 | sound index 0 | `F0 7D 52 54 20 01 <t> <hi> <lo> F7` (10 B) |
| 12 (FX) | FX words 0, 29, 38, 39, 40, 41 | `F0 7D 52 54 20 01 0C {<hi> <lo>} x 6 F7` (20 B) |

`hi` = word bits 8..14, `lo` = bits 1..7: the lock slot's value and its `0x80 0x80` fine slot, so every value a stock
lock or knob can hold goes out losslessly. Sound index 0 is SEND FX 1 (hi) / SEND FX 2 (lo) in the storage spec's
plan; FX words 29/38/39 are SEND FX 1's knobs and 0/40/41 SEND FX 2's.

- 0x20 is the next free host-link id: 0x1F is reserved for the profile message
  (rytm-teensy `2026-10-11-platform-architecture-design.md`). Receivers ignore commands they do not know; the
  rytm-teensy core's `host_sysex` passes 0x20 to `voice_report`, which returns for anything but 0x03/0x04 [code].
- **Per trig:** a p-lock reaches the host in the audio block its trig plays (measured below: the BD and FX reports of
  one step land in the same 5M-instruction window, 25 ms).
- **Round robin (until the dirty gate, below: gone):** one track in turn is marked unsent every `rr` blocks (default 115, ~77 ms, all 13 in ~1 s; 64 until browse-lag: 23 messages a second while idle), so all 13 go out again
  every ~0.55 s: a host that attaches late or lost a message has every value within that time (~24 messages/s,
  ~250 B/s).
- At most `maxb` messages a block (default 4); a track not sent stays pending (its shadow keeps the old value) and the
  scan resumes there next block, so 13 changes in one step take at most 4 blocks (2.7 ms).

## ISR safety

The hook runs in the audio interrupt (level 5) and never waits. It calls the OS's USB MIDI sender (0x400029e0, the
existing MIDI send path) only under 0021's measured conditions (`mods/0021-ext/ext.c`): the sender's mutex
(0x42f67a28) free, its SysEx state (0x413db244) idle, the ring fill (0x413db258) at most 3800 of 4 KB, two free USB
requests (pool head 0x413db390, next at +52), and in addition a host has configured the port (0x413db254 == 1),
because the sender would drop the message silently and the shadow would claim it sent. Messages are 10 or 20 B, under
0021's 48-B bound for the ring's wrap path. 0021's `ext_render` sends from the same interrupt; both test before each
call, nothing re-enters. No EMAC use (soft-float C); d0/d1/a0/a1 saved around the call.

## Hook and cave

- Detour 0x401213a0 (0006-comp-preview's site): the block driver right after `fx_generate`; `addql #4,%sp`,
  `clrl %d1` and the first half of `lea 0x8000e508,%a1` re-emitted after the call, rejoin 0x401213aa. 0006 is excluded
  (0021 excludes it too). The driver's other path (0x4011fe08) does not pass here: blocks on that path are not scanned,
  the next block on this path catches up [code; how often the other path runs on hardware is open, as for 0024].
  Measured: 6750 hook calls in 900M instructions = 1500 a second, every block in the emulator.
- Cave: 1098 B (reporter 646 incl. 52 B state, FX 38..41 storage 452) at 0x402cc920, 0002-euclid-accents' block at
  the head of `cave` (verified pool), claim 0x45c = 1116 B up to 0x402ccd7c, where 0021's `.ust` (302 B) takes the
  block's end. 0002 is excluded (0021 excludes it too), so every user-slot build has it free.
- Cost: 13 tracks x up to 6 compares a block (~150 instructions, ~0.1 % of the CPU) plus the sends.

## Params

| param | default | |
|---|---|---|
| `maxb` | 4 | at most `maxb` messages an audio block, 1..8 |

## Builds

`sfx1` = us1 + 0025 (emulator), `hwsfx1` = hwus1 + 0025, `sfxonly` = 0025 alone on stock; all three build and
`verify.py` PASS (2026-10-16):

    .venv/bin/python tools/build.py --tag sfx1 --mods 0014-hidden-machines 0021-ext 0022-looper 0023-teensy-drive \
        0025-sendfx-report --param 0014-hidden-machines:variants=1 --param 0014-hidden-machines:funcgen=0 \
        --param 0014-hidden-machines:test=0 --param slots=1
    .venv/bin/python tools/verify.py --tag sfx1

## Tests (rytm-emu, 2026-10-16) [measured]

`tools/emu/us_base.sh sfx1`, then `.venv/bin/python tools/emu/sfx_emu.py sfx1` (every run under DTEMU_STRICT=1): the
test writes kit BD word 0 = 0x1100 and FX words 0/29 = 0x2a54/0x3b66 into the stored working state, trigs on BD
steps 1/5/9/13 and FX steps 1/9 of A01, and p-locks BD type 41 0x33 + fine 0x21 (step 1), 0x44 + fine 0x05 (5),
0x10 (9), FX type 37 0x55 (step 1), type 20 0x66 (step 9); FX words 38..41 written live (1100 2200 3300 4400);
power-off, cold boot, PLAY. The host stand-in (the script, decoding with `sim/protocol.py`) received:

- BD: 3342 440a 1000 1100, repeating, one change each step (90-95M apart at 127 BPM);
- FX: word 0 5500 / word 29 3b66 on step 1, 2a54 / 6600 on step 9; words 38..41 1100 2200 3300 4400;
- the BD and FX reports of step 1 in the same 5M window; the round robin resent quiet tracks; no strict access.

Also on sfx1: `tools/emu/us_emu.py sfx1 all` and rytm-teensy `PHASE1_TAG=sfx1 pi/engine/tests/phase1.py --emu-only
tracks`: both ALL PASS (us_emu 311 checks; phase1 --emu-only: hello 0x7, the four tracks' trigs, the SD p-lock and
the CH knob turn, 90912 B of Rytm USB MIDI to the host, which now includes the 0x20 reports).

## Not done / open

- Hardware: never flashed. The real USB host's pacing under the extra ~250 B/s is untested (as 0021's sends).
- The block driver's second path (0x4011fe08) is not hooked.
- Shared voices: each track reports its own word 0; which track the voice plays is the host's business (owner table).
- The writers (AMP page 2, FX pages), the tag move and persistent FX 38..41 locks: storage spec, "Next steps".

## M1b-b: FX words 38..41 stored (2026-10-16)

Live-only before: in every kit (+1942..+1949), in the live lock array (indices 38..41 exist on every track) and
applied to the trig array [measured], but with no kit slot and no lock type. Worse, stock's incremental save
(0x40009454) and full rebuild (0x400092b2) map a lock index to a type through the FX reverse map 0x401c589c, which has
38 entries: for FX 38..41 they read the next table and write **types 9..12 on track 12**, which load as FX 18..21 locks
[code]. So these hooks come before any writer of FX 38..41 locks.

| detour | site | what |
|---|---|---|
| `sfx_lock_load` | 0x40009040 (`cmpl %d4,%d6` / `bltw`, reimplemented: pc-relative; rejoin 0x40009046) | types 0..41 as stock; 42..49 on track 12 merged into live FX index 38 + (type - 42) % 4, hi (42..45, bits 8..14) or lo (46..49, bits 1..7, sets the index's fine flag), the step's lock count bumped once; then the next slot with no continuation context (d0 = d1 = -1); other types skipped as stock skips them |
| `sfx_rebuild` | 0x400092aa (the rebuild's track test `moveq #12,%d4` / `cmpl %d1,%d4` / `bnew`, reimplemented; rejoin 0x400092b2) | track 12, k >= 38: writes {42 + k - 38, 12, msb[64]} and with the fine flag {46 + k - 38, 12, lsb[64]} into exactly the slots stock reserved, then 0x4000932c. Not 0x400092b2 itself: tracks 0..11 branch back to 0x400092b6 |
| `sfx_incr` | 0x40009454 (`movel %a1@(0,%a0:l:4),%d5` / `clrl %d4`, re-emitted) | track 12, index >= 38: the incremental save's own tail call into the full rebuild (0x40009572) |
| `sfx_kload` | 0x40007f42 (`lsll #8,%d0` / `movew %d0,%a0@(8)`, re-emitted) | kit FX loader: storage +0x50..+0x57 (kit 0x816..0x81D) -> live FX 38..41 |
| `sfx_ksave` | 0x40007f8c (`lsll #8,%d0` / `movew %d0,%a2@(68)`, re-emitted) | kit FX saver: live FX 38..41 -> storage 0x816..0x81D |

- Never a `0x80 0x80` continuation after our types (stock would OR it into the previous valid slot).
- Capacity (corrected 2026-11-25, fxfull): the stored pool has 72 slots but stock's full rebuild writes at most **71**
  rows (0x400092a2: `moveq #71,%d4; cmpl %d6,%d4; bltw 0x40009330`, before the track-12 test where `sfx_rebuild` hooks
  in). It walks lock index 0..41 outer, track 0..12 inner; a (index, track) with a lock on any step is one row, two with
  the track's fine flag for the index (+5632), and a row pair that would pass 71 is skipped whole (pair-atomic) while
  later, smaller rows can still fit. FX 38..41 come last, and via 0029 every FX lock has the fine flag (2 rows), so a
  full pattern drops them first. Up to 8 of the 71 rows are ours. Since 0.5.2 0029 refuses every new lock that would
  pass 71 with stock's LOCK MEM FULL! (round 2, owner 2026-11-25): a Send FX or stock lock of any track and page, live
  record, FREEZE TRACK (all at stock's one lock-set, track_lock_set), and a track, page or trig paste as a whole
  (nothing pasted); a lock that adds no row is made as before. A pasted Send FX lock gets the FX track's fine flag (the
  pastes left it 0: the lo half's row was lost). Not checked in 0.5.2: UNDO (track / page) and RELOAD TRACK put locks
  back wholesale and can still take a pattern past 71 (the save then drops the Send FX rows first). 0029 design.md
  section 14.
- Stock: skips types 42..49 at load, drops them at its next full rebuild, never reads 0x816 (a zeroing kit save path
  erases it): harmless loss.
- The misaligned long moves in `sfx_kload` / `sfx_ksave`: ColdFire splits misaligned accesses; stock itself moves words
  at odd stored addresses (the project copy at 0x40765913).
- Not exercised: `sfx_incr`'s index >= 38 branch (no writer of FX 38..41 locks exists yet; its k < 38 path ran in the
  incremental-save test).

**Tests** (`tools/emu/sfx_emu.py sfx1b fx38 stock`, DTEMU_STRICT=1, 2026-10-16) [measured]:

- kit storage 0x816 = 1100 2200 3300 4400 and A01 slots (42,12) step 1 0x21, (46,12) step 1 0x11, (45,12) step 9 0x7e
  poked, power-off, cold boot: live kit FX 38..41 1100 2200 3300 4400, live locks FX 38 step 1 0x2122 (fine flag set),
  FX 41 step 9 0x7e00; playing, the host receives FX words 38..41 2122 2200 3300 4400 on step 1 and
  1100 2200 3300 7e00 on step 9;
- SAVE PROJECT AS 003 (129 full rebuilds): the project copy's 0x816 written by the saver; then the live words, the
  project copy, the live locks and A01's stored slots wiped, LOAD PROJECT 003: all back (from the file);
- a stock p-lock on the FX track (RECORD, T1 held, knob A): the incremental save ran and added its slot (0,12);
  ours kept, no type 9..12 on track 12; after a power-off and cold boot all values again;
- the card on **stock 1.73**: cold boot and LOAD PROJECT 003 (the mod's file) - no live FX 18..21 or 38..41 lock, no
  type 9..12 slot; stock's SAVE PROJECT AS 005 and LOAD 005 - types 42..49 dropped, no 9..12, no FX 18..21 lock.

Builds `sfx1b` (us1 + 0025, emulator) and `hwsfx1b` (hwus1 + 0025): build.py / verify.py PASS.

## In elekloader's area (branch `sendfx-ui`, 2026-10-16)

`--area-elek 0025-sendfx-report` links 0025 into the 128 KB DDR area (build `sfxel`, and `sfxui` with 0029). Its ISR
detour 0x401213a0 and rebuild detour 0x400092aa end mid-instruction at 6 B; elekloader's `jmp` sites must cover whole
instructions, so the registry gives them `elek_size` 10 / 8 (the displaced span, nop padded, never run: the stubs
rejoin). The cave claim 0x402cc920+0x45c is then unused in that build; 0021's `.ust` still holds the block's tail.
`tools/emu/sfx_emu.py` counts the hook at the detour site when 0025 is in the area (dtboot counts only inside the OS
image). Results on `sfxui`: mods/0029-sendfx-ui/design.md section 5. The `sfx_incr` >= 38 branch is now exercised by
0029's FX-page p-locks (0029 design, "locks").

## Kits: reload and switch (2026-10-30)

Report: after RELOAD KIT the Sidecar kept the old send FX values. Measured in rytm-emu (DTEMU_STRICT=1, the 0.3.0 set,
tag `sfxr1`; `sfx_emu.py reload`): RELOAD KIT and RELOAD ALL need nothing from 0025. Both end in kit_push
(0x4011f89e), which copies every track's sound and the FX block into the trig array (0x4011f558 / 0x4011f686 ->
0x4011da62, memcpy to 0x8000e5b0 + 84 t) [code]; after SAVE KIT, edits on the AMPLITUDE 2 / SEND FX pages and a
RELOAD (stopped), the next block reports the saved values and no later message (the round robin's included)
carries an edited one [measured, also on the unchanged 0.3.0 build]. **The reported case is not reproduced in the
emulator**; on the Rytm side its cause is not known.

The staleness the bug was thought to have is real for a **kit switch**: a pattern on another kit (A01 kit 0 -> A02
kit 1) sets the active kit (0x4011f82a) without kit_push, and the trig loop copies a track's kit sound only at its
next trig (trig_kit_copied 0x8000fc58 + 4 t != the trig's kit, 0x4012062e) [code]. Stopped, or for a track with no
trigs (often the FX track), the trig array keeps the old kit's values, so 0025 kept reporting them [measured on
0.3.0: `sfx_emu.py kitswitch` fails there].

Fix: on an active-kit change (0x800067b8 != the last seen) every track's bit in `km` is set; a track with its bit
reads its words from the active live kit (0x412558e3 + 2531 k: sound t at + 42 + 152 t + 20, FX at + 1866) instead
of the trig array, until its trig_kit_copied equals the active kit (its first trig copied the kit, p-locks on top),
then the trig array again. Nothing is written that the OS reads. Known limit: a sound lock copies the pool sound and stores -1 in
trig_kit_copied (0x401205ba, 0x401205e2) [code]. -1 is not the active kit, so a track whose km bit is set stays on the live kit's words until its next plain trig copies
the kit: consecutive sound locks after the switch keep reporting the kit's value, not the lock's, and p-locks on them
too; a track whose trigs are all sound locks reports the kit word until the next kit change [inferred from the code,
not run]. -1 must not count as done: a stale -1 from before the switch (a sound lock played on the old kit) would clear
the bit at once and expose the old trig array, i.e. the old pool sound, on the new kit. A UI edit while a track reads the kit
is reported when the bank drain writes the kit word (ms) [inferred].

`copied == k` can be stale (pre-existing, not changed by the fix): A02 played, then A01, then A02 while stopped: each
track's trig_kit_copied is already A02's kit, so km clears at once and the track reports the trig array, i.e. the
last trig's p-lock, not the kit's word. A knob edit made on the other kit leaks the same way, and a trig will not copy
it away (the track counts as copied) [inferred from the code, not run]. FX track: without FX trigs its km bit never
clears, so anything that writes only the FX trig array goes unreported; scenes and performance were not traced.

To fit the cave (1116 B) the shadows now hold the message bytes (2 a word) and a pending mask replaces the
0xffffffff "not sent" shadows: a change in a word's bit 0 or 15 alone (not in the message) no longer sends a copy.
Cave: 1068 -> 1098 B of 1116 (18 B left); elekloader area 56152 -> 56120 B spare.

NO + KIT (the user's key, 2026-10-30): the stock combo is 0x400cd484.., gated by 0x400365f4 (NO held: object +426 and
key 0x45 down via 0x40081bbc), then `jsr 0x400af0d2` at 0x400cd4ae: kit_reload itself, so 0026's kt_reload_det
(4C RELOAD) and kit_push (the trig array) run as for the KIT menu's RELOAD [code]. `sfx_emu.py nokit`: from the
SEND FX 1 page, stopped and playing, short and long NO holds: 4C 02 each time and the saved FX words from the next
block on, no revert [measured, rytm-emu]. The hardware log (no 4C 02 after NO + KIT) says kit_reload was not entered
there; why is not known (the combo's gate, or another reload path such as the swap 0x400a81e6, which 0026 does not
hook and which calls kit_push) [inferred]. The sound-lock limit above is confirmed in code: 0x401205ba copies the
pool sound, 0x401205e2 stores -1 in trig_kit_copied [code, not run].

`sfx_emu.py kitswitch` also covers (tag `sfxr2`, DTEMU_STRICT=1, `sfx_emu.py all`: 39 checks pass): A01 -> A02 -> A01 stopped
(kit 0's values again), a switch while playing (A02 queued), BD's trigs after PLAY on A02 (lock 7700, then kit 1's
4400) and UI edits of FX 38 / 40 (SEND FX 1 knob 3, SEND FX 2 knob 4) after a switch, reported with no revert.

## The dirty gate (slots=1 builds, emulator only)

Until here `sfx_block` compared all 13 tracks every audio block (2755 cycles a call in the cycle model). Now the stub
calls it only with a reason, and it compares only the tracks that have one.

**The gate** is in 0021's `hook_gate` line (one cache line for all per-block hooks; zero at boot):

| Byte | What |
|---|---|
| +5 | the active kit last seen, its low byte |
| +6 | `sfx_missed`, held at 255 (0026's STATUS answer: flags bit 2 when not 0) |
| +8 (long) | the marks: bit t = look at track t; bit 16 + t = send track t whatever was sent before; bit 15 = a track is held |
| +12 (long) | blocks to the next sweep |

The stub (`sfx_hook`, 0x401213a0 as before): the sweep's count down, the active kit (0x800067b8) against +5, the marks.
All quiet: the three displaced instructions and back. Else `sfx_block`.

**Who marks** (each one `or.l Dn` into +8, atomic against the audio interrupt, which alone clears):

| Writer of the 18 words | Marker | Site (1.73 / 1.74) |
|---|---|---|
| the trig array's only block copy `(src, track)`: every kit load, reload, paste, sound load, the trig loop's kit and sound-lock copies | `sfx_copy_det`, at its entry | 0x4011da62 / 0x4011dace, `lea -16(%sp),%sp; moveq #12,%d0` |
| the trig loop's p-lock overlay, per lock record | `sfx_lock_det` | 0x40120968 / 0x401209d4, `move.w (%a0),%d6; move.w 4(%a0),%d4` |
| the knob word writer `(value, track, index)`: a knob, a CC, an NRPN, 0021's SET_PARAM | `sfx_knob_det`, at its entry | 0x4011f3fa / 0x4011f466, `move.l 8(%sp),%d0; moveq #42,%d1` |
| 0029's FX 38..41 writer (`fx_write_hi`) | its own `or.l` (the FX track) | - |
| a pattern on another kit | the stub's kit compare | - |
| the port came up; 0026's hello and re-hello (`SFX_RESEND`) | all 13 marks and all 13 resend bits | - |

Each site is 6 bytes of two whole instructions with nothing pc-relative; the stub re-emits them. A track value above
12 marks nothing (the mark is masked to 13 bits). Registers: d0 / d1 are free at the two C entries; in the overlay d7
is loaded by the next instruction.

**What `sfx_block` does with a mark.** It compares the marked tracks. A changed one is sent (same block, as before).
A marked track with no change yet is *held*: the mark is taken (cleared) and the track is looked at for a while more,
because the two entry markers mark before the store, and a track that reads the live kit (`km`, after a pattern on
another kit) gets its value only when the UI task's bank drain writes the live kit. A new mark on a held track starts
the hold again (review M1: with one bit for both, a second knob inherited the first hold's time left).

- `HOT` = 4 blocks: a marked track, and every track after a kit change (the kit is there already).
- `HOT_KM` = 3000 blocks (2 s): a marked track that reads the live kit. **This is not the design note's 64 blocks.**
  Measured: the bank drain runs on a 675-block grid (0.45 s), so a knob's value reaches the live kit 0 to 675 blocks
  after the knob writer ran. 64 would have left most of those edits to the sweep. Cost: after any knob on such a track
  (the FX track in a project whose FX track never trigs) one track is compared every block for 2 s.

**The sweep.** Every 16th block all 13 tracks are compared. A change found on a track that was neither marked nor
held is sent then (at most 10.7 ms late) and counted in `sfx_missed`. So a writer nobody knows cannot lose a value,
and it shows: the suites want `sfx_missed` 0.

**Resend.** The round robin is gone (param `rr` removed). Every track is sent again when the port comes up (0025 sees
the port itself) and at each hello and re-hello of 0026. A host that lost one SysEx gets the value at its next
re-hello, not within a second as before.

**The two writers the research could not bound.** The three stores at `base + 18 + 2 i` (1.74 0x4011f3d8, 0x4011f40c,
0x4011f45c) copy the kit's words at +10 + 2 i, the 16 words before the sounds: below the trig array. The flat writer
1.74 0x4011f704 (`base[idx] = value`) has one caller, a setter thunk reached through a table; its index is not bounded
statically. Evidence instead: `tools/emu/sfxmiss.py` read `sfx_missed` after every run of the whole sfx suite (67
runs) and the whole sfu suite (141 runs): it went up in one, the sweep's own test. The sweep covers what is left.

**Cost** [measured, OS 1.74, cycle model, on top of the idle sample skip]: 12 tracks playing 85.4 -> 83.8 % busy,
stopped 83.4 -> 81.8 %; 4 tracks 84.0 -> 82.4 % / 81.7 -> 80.0 %. `sfx_block` runs in about 380 of 6000 blocks, stopped
or with 12 tracks playing (0.5.2: 6000). `modcost_emu`: the mods' total over stock -19.96 M -> -21.63 M instructions
a second. (The model's absolute shares are upper bounds, 0021 design.md.)

**Tests** (`tools/emu/sfx_emu.py`; each new one has a control that shows what it would see without its subject):
`gate` (stopped and 12 tracks playing: the compare at the sweeps and around trigs only; control: the stub's gate forced
open, every block), `sweep` (the knob writer's marker taken out: still reported within 16 blocks, counted), `resend`
(30 s with nothing sent; a re-hello: all 13 within 2 blocks; control: 0026's resend marks nopped, nothing comes),
`dirtyknob`, `dirtytrig`, `dirtyfx` (the sweep off: reported in the blocks of the write; control: the marker out, no
report), `dirtykm` (the lp52 load research's case: another kit, stopped, no trig: the gate is 0 again within 0.5 s;
then a knob on the FX track is reported as the drain writes it), `dirtykm2` (review M1, fails on the build before the
fix: no report with the sweep off, `sfx_missed` 1 with it on). `report`, `reload`, `kitswitch`, `nokit` check reports
that come once a change, and `sfx_missed` 0; the sfx and sfu suites check it at the end of every saved run.
Not written: a sound-lock step and a kit dump over USB MIDI (both end in the block copy, which `dirtytrig`'s control
and `reload` / `nokit` / `kitswitch` exercise from the trig loop and from kit_push).

## 0.5.3 quiet: no loop without a Sidecar host

> Superseded in part by the next section: 0.5.3 also has the dirty gate, so there is no `pend` and no per-block
> compare to stop. What still holds: `sfx_block` returns right after its active-kit test while quiet, and 0025
> needs 0026 in the image.

As the quiet fix was written (before the merge with the dirty gate): `sfx_block` returns right after its active-kit
test while 0026's `rui_quiet` is 1 (the port down, or no host message on this link 10 s after the port came up:
mods/0026-remote-ui/design.md "0.5.3 quiet"), and marks every track to send (`pend = 0x1fff`), so the first reports
after a host speaks are complete. With no Sidecar this saved the per-block compare (~1.8 M instr/s of the audio
interrupt, busy project) and the 13 SENDFX a second a computer's host used to get. The kit test stays before the
return, so `km` (the tracks still reading the live kit) is what it would have been. 0025 now needs 0026 in the image
(the release and build_rui sets have both; a cave build of 0025 alone no longer links).
Tests: `sfx_emu.py quiet quietwake quietback quietlate`.

## 0.5.3: quiet and the dirty gate together

While 0026 is quiet (no Sidecar host has spoken on this link) `sfx_block` treats the link as a port that is down:
nothing compared, nothing sent, the marks dropped, so the stub is back on its fast path. What is left: the gate's
test every block, and an early return from `sfx_block` at each sweep and in each block a writer marked a track (a
playing project's trigs). Measured in `sfx quiet`: the mods' instructions stay below stock's. When the host speaks,
0025 sees the link as up again and marks all 13 tracks
to be sent whatever was sent before (as at a port-up), and 0026's wake hello asks for the same (`SFX_RESEND`): one
full report, each track's current value, then the gate (a track is reported when it changes). Tests: `sfx quiet`
(no SysEx and no per-block loop while quiet), `sfx quietwake` (the full report at once at the wake; after it no
report repeats its track's last value), `quietback`, `quietlate`.
