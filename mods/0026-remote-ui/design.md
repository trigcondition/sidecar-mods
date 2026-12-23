# 0026-remote-ui: the Rytm as a terminal for pages the Sidecar draws (M1, design and status, 2026-10-16)

Milestone M1 of rytm-teensy `docs/superpowers/specs/2026-10-16-remote-ui-research.md` (section 6), adapted: the code
lives in elekloader's DDR area (`area = "elek"`, needs 0027) as 0029 does, so space is not an issue. Branch
`remote-ui` = `sendfx-ui` (105dc35) + this mod + 0022's `rui` param. Design intent (user): no animation, Syntakt-style
widgets later, and the Rytm side stays blit + input only; all layout and drawing is Sidecar code.

Tags: **[code]** read in the 1.73 disassembly; **[measured]** rytm-emu, DTEMU_STRICT=1, this tree, 2026-10-16;
**[inferred]** reasoned, not shown. No hardware was used and nothing was flashed.

## 1. What the user sees

- **TRK + YES** (hold TRK, press YES) opens the remote page. The screen shows whatever the Sidecar sends; until its
  first frame the page is blank (at most 1 s: no Sidecar -> back to stock by the timeout). 1022: the keys and
  encoders the Sidecar's catch mask names go to the Sidecar, the rest to the Rytm as on its stock screen (section 10);
  before any mask, every key and encoder but RECORD / PLAY / STOP goes to the Sidecar. Pads keep playing (their sound path runs before the key event, 0022's
  finding); their key events go to the Sidecar.
- **Leaving:** TRK + YES again (the local escape, never forwarded), the Sidecar's `3A <page> 0`, or **1 s without a
  host message** (20 ticks; the host sends `3C` every 250 ms when idle). The stock views redraw and the stock diff
  repaints only the tiles that differ.
- **Why TRK + YES:** TRK is the track-select modifier for the pads, and stock has no TRK + YES function that we know
  of; on stock 1.73's main screen TRK + YES leaves the screen exactly as TRK alone [measured]. In a menu, YES with TRK
  held now opens the page instead of confirming [inferred: nobody holds TRK there]. The combo's YES press and release
  never reach stock or the host; TRK's own press and release (taken before the combo) stay stock's. 0022's TRK + REC
  stays free for the looper; FUNC combos are all stock's. [measured: the escape test and the after-leave screen equal
  a Rytm that never left stock]
- No LEDs and no menu item in M1.

## 2. Protocol (rytm-teensy `sim/protocol.py`, 0x30..0x3F; clear of send FX 0x20..0x23)

Every message `F0 7D 52 54 <cmd> <ver 1> ... F7`.

| dir | cmd | body | meaning |
|---|---|---|---|
| host -> Rytm | 38 | `<seq> <col0 0..15> <page0 0..7> <ncols 1..16> <npages 1..8> <packed>` | framebuffer bytes of a tile rectangle into staging, column-major (byte = page + 8 x column) |
| | 39 | `<seq>` | commit staging -> shadow when seq is the 38s' (a partial frame never shows) |
| | 3A | `<page> <on>` | open (1) / close (0) |
| | 3C | - | keepalive (every valid 3x counts) |
| | 3D | `<seq> <slot 0..63> <x> <y top 0..63> <font 0..16> <flags> <chars 0..32>` | 1021: a text slot into staging, committed with the frame by 39, drawn by the Rytm's own text routine (section 9); flags bits 0-1 align (0 left of x, 1 centred, 2 right ending at x), bit 2 inverted; no chars: the slot empty |
| | 3E | `<seq>` | 1021: every staging text slot empty (a whole frame follows) |
| | 3F | `<enc> <slot / 7F none> <value> <lo> <hi> <flags> <prefix 0..11>` | 1021: the encoder's local echo (section 9); flags bit 0 FUNC x 8, bit 1 shown as value - 64 signed |
| | 37 | `<e0> <e1> <e2> <k0 .. k36>` (3..40 bytes) | 1022: the catch mask (section 10): encoder i (0..15) caught when bit i % 7 of e(i / 7) is set, key code c (0..255) when bit c % 7 of k(c / 7) is; key bytes not sent = 0 |
| Rytm -> host | 30 | `<page> <on> <reason>` | reason 0 user, 1 host, 2 timeout, 3 escape |
| | 31 | `<code >> 7> <code & 0x7f> <down>` | a key (firmware codes: YES 0x44, NO 0x45, FUNC 0x80, TRK 0x86, pads 0x90..) |
| | 32 | `<enc> <delta + 64> <func>` | turns, delta -63..63; 1021: sent at the turn when the port takes it, else summed to the next tick |

`packed`: 7 bytes -> 8, groups of up to 7, each a byte of their MSBs (bit i = byte i's bit 7) then the low 7 bits; the
length must be exact. Framebuffer layout [measured, spec section 1]: glass pixel (x, y from the top) = byte
`(7 - y / 8) + 8 x`, bit `y % 8`; page 7 is the top band. A full frame is one `38 seq 0 0 16 8` (1183 B) + `39`.

## 3. How it is built

**core-ar2 events only, no patch site of its own.** The spec's two render patches and the key/encoder taps are
exactly core-ar2's sites, so 0026 subscribes instead of patching:

| event | core-ar2 site [code, 0027] | 0026 |
|---|---|---|
| `ev_tick` | 0x400a2bee (the dirty test before the render, 20 Hz, UI task) | `rui_tick`: mailbox init, host open/close, 1 s timeout, reports out, sets `ctrl + 0x20` (dirty) when a new frame was committed |
| `ev_draw` | 0x400a2c56 (after the stock `drawAll`, before `panel_diff`) | `rui_draw`: in remote mode the 1 KB shadow over the canvas pixels (`bmp + 16`, canvas ctor 0x4006f9c2 [code]) |
| `ev_key` | 0x400a47cc (`key_dispatch`) | `rui_key`: the combo; in remote mode takes every key (returns 1, stock never sees it) |
| `ev_enc` | 0x400a4816 (the encoder dispatcher 0x400a0364) | `rui_enc`: in remote mode takes every turn, sums it per encoder |

core-ar2's `ev_draw` gets the bitmap after the stock draw; 0026 copies raw bytes, so the canvas's y = 0 at the bottom
(fill_rect's view) does not matter: the bytes are the panel's. The stock draw still runs underneath (its cost is
stock's); the copy overwrites all 1024 B, so what the stock views drew never reaches the diff.

- **Event fields** [measured, `--turn 2:-3` / `--press YES`]: encoder event +12 = encoder index, +16 = signed delta,
  +8 a time stamp, +20 FUNC held (byte); key event +12 code, +16 flags (bit 0 down; a release had 0x10).
- **Host -> Rytm:** 0022's router (in the area, `rui=1`, needs `sfx=1`) passes 0x30..0x3F to the 8 B mailbox at
  0x401b9e5c (cave23's tail after 0029's `SFXU` at 0x401b9e54): magic `RUIP` + `rui_sysex`, written at the first
  `ev_tick`. The handler runs in the MIDI task and is the only writer of staging and the shadow; the shadow is under
  a seqlock (odd while copying), `rui_draw` copies when even and re-checks, else shows it next tick (`torn`, 0 in
  every run).
- **Memory:** shadow + staging 2 KB plus ~350 B of state in the area's `.bss` (zeroed by core-ar2's boot copier).
  No heap, no allocation at all (the spec's 2 KB from the firmware heap became static).
- **Nothing waits on USB** (the open hardware freeze after host brown-outs): the stock sender 0x400029e0 spins while
  its 4 KB ring is full (0x40002a4e: `while level + n > 4091`) and the request getter it calls can wait; the
  MIDI_LOCK mutex 0x40002914 pends forever. 0026 sends only when (a) the port is configured (0x413db254 == 1),
  (b) a **try-lock** of the same mutex succeeds (0x4000119c: owner 0 -> the current task, returns 1, else 0, never
  pends [code]; released with MIDI_UNLOCK's callee 0x400011ee), (c) the ring has room for 64 B more and (d) four free
  USB requests (0022's `usb_free`). Otherwise the report stays: keys in a 16-entry queue (dropped and counted when
  full), turns summed, the 30 kept (the newest replaces an unsent one) and the next tick tries again. The 1 s timeout
  counts ticks of host *input*, so it holds whatever the USB side does.
- **Keys at the edges:** a key whose press went to stock gets its release passed to stock; a key pressed on the page
  has its release eaten after leaving; the combo's YES is eaten both ways. No stuck keys [measured: books empty and the
  after-leave screen as stock's].

## 4. Builds

`rui` = `sfxui` + 0026 + 0022 `rui=1`:

    .venv/bin/python tools/build.py --tag rui --mods 0014-hidden-machines 0021-ext 0022-looper 0023-teensy-drive \
        0025-sendfx-report 0026-remote-ui 0027-elekloader 0028-elek-hello 0029-sendfx-ui \
        --param 0014-hidden-machines:variants=0 --param 0014-hidden-machines:funcgen=0 \
        --param 0014-hidden-machines:test=0 --param slots=1 --param 0021-ext:diag=1 --param 0022-looper:keys=0 \
        --param 0022-looper:sfx=1 --param 0022-looper:rui=1 --area-elek 0022-looper --area-elek 0025-sendfx-report
    .venv/bin/python tools/verify.py --tag rui          # PASS
    bash tools/emu/us_base.sh rui && .venv/bin/python tools/emu/rui_emu.py rui all

0022's `rui` defaults to 0: `stub.s` regenerates byte for byte for every existing variant (`.ifne P_RUI` wraps a
fourth compile), so `sfxui` and older builds are unchanged.

## 5. Coexistence with 0029 and 0022

- **No shared site.** 0026 claims only the mailbox (registry). The render path's two sites are core-ar2's; 0029's
  detours (page_info 0x400ff574, page_get_value 0x40038462, the page cycle 0x4003ab94) and vtable/record patches are
  not on it, and 0029 subscribes only to `ev_tick`. 0022 runs with `keys=0` (no key/pad/LED hook; 0027 refuses
  `keys=1`), so `ev_key`/`ev_enc` have one subscriber, 0026.
- **One router.** The router branch for 0x30..0x3F is in 0022 (the single dispatcher), beside 0029's 21/22 and 0021's
  and 0023's ranges; no second patch on 0x40083d6c.
- **Suites on `rui`** (section 6) pass, so 0029's pages and 0022's routing are unaffected.

## 6. Tests [measured] (`tools/emu/rui_emu.py rui all`, every run DTEMU_STRICT=1, `--usb-host --usb-midi-real
--ob-link`, rytm-teensy `sim/remote_ui.py` as the Sidecar, paced by the emulator's frame requests)

Results 2026-10-16: `rui_emu.py rui all` ALL PASS (44 checks); `us_emu.py rui all` ALL PASS (311); `sfu_emu.py rui
all` ALL PASS; strict cache-model cold boot 0 stale; build + verify PASS (624 checks). Latencies [measured, DTCN0]:
commit -> first blit mean 48 ms, max 49.1 ms (the script's 20 Hz steps run in phase just after the tick: worst case;
bounded by one tick); turn -> report mean 21 ms, max 38 ms (summed per tick); the host's frame request clock adds
< 1 ms. Full-frame streaming: 2560 tiles/s = 128 tiles x 20 frames/s (UART not modelled, section 7). The checks:
- **frame:** TRK + YES -> `30 0 1 user`; the combo's keys never reach the host; checkerboard + 1-px border, then an
  8x8 tile stepping a tile at 20 Hz and a bar for the last encoder value: the shadow **and the panel MCU's own OLED**
  equal the host's last frame byte for byte; with only the tile moving **2 panel tiles a frame** (old + new) at 20
  frames/s (`--count 0x40095924`), 0 tiles while the page is still; turns `3:+2 x5`, `0:-1 x3`, `7:+5 x2` arrive as
  +10 / -3 / +10 on encoders 3 / 0 / 7.
- **kill:** the Sidecar stops mid-stream -> the page leaves by the timeout (reason 2); NO and FUNC pressed on the page
  reached the host (down + up); 0026's key books are empty; two AMP presses after leaving give exactly the screen of
  a Rytm that never opened the page; 1.5 s after the stop the stock screen is back.
- **escape / host:** TRK + YES leaves (reason 3), the host saw TRK but never YES; `3A 0 1` / `3A 0 0` open and close
  (reason 1) and the stock screen returns.
- **noread:** the USB host stops reading MIDI IN, then suspends the bus, while turns go on: the UI renders 20 times a
  second throughout and the page still leaves by the timeout once the Sidecar stops.
- **full / cost:** full-frame streaming (the whole screen inverted every step: 128 tiles a frame) and per-entry
  timing (section 7).
- **Cache model:** strict cold boot to 4G under `DTEMU_CACHE=log`: 0 stale fetches.
- 0029's and 0022's suites on `rui`: `sfu_emu.py rui all`, `us_emu.py rui all`.

## 7. Cost against the budgets (rytm-teensy `2026-10-16-rytm-stress-budgets.md`)

Measured with DTCN0 (132 MHz [measured: two runs 1 s apart]) inside each entry, x 200/132 = instructions at the
emulator's 200 MIPS; an interrupt or a higher-priority task taken inside an entry counts too, so these are upper
bounds:
- **UI task:** ~350 instructions a tick idle (page closed), ~500 with the page streaming (budget 10 k). The worst
  single call timed at ~65 k in every run, identical with the page closed, i.e. a preemption inside an entry; the
  code's own worst paths [code]: `rui_draw` ~1.3 k (256-word copy), a tick with every report pending ~32 sends x a
  few hundred (the stock sender for 10 B) = < 15 k (budget 100 k).
- **MIDI task:** a full-frame 38 ~12 instructions a byte (~13 k) + the commit's 1 KB copy (~1 k); a tile 38 a few
  hundred. Timed worst 82 k with preemption (budget 100 k a call) [measured upper bound].
- **Audio ISR: nothing.** **Heap: none.** Nothing scales with patterns or locks: costs depend only on the host's
  rectangles and the keys/turns.
- **Panel link:** the emulator does not model UART8's 156 250 baud, so full-frame streaming measured 2560 tiles/s
  (128 tiles x 20 frames/s) there; on hardware the wire carries ~1560 tiles/s (15.9 KB/s / 10 B), i.e. ~12 full
  frames/s [inferred, spec section 1]. The Sidecar must diff (the design intent's widgets change a few tiles).

## 8. Open / M2

- **LEDs** (spec section 2, 0022's code): own the trig/pad LEDs at the UART writer 0x400019e4 and the selector
  callback 0x40287a10 while the page is on, `3B <led> <palette>` -> `B4`; re-send the cached slot colours and
  selectors on leaving. These are 0022's `keys=1` sites: move that code into 0022's area build as functions both
  can call (one filter, two owners), never a second patch.
- **Pads:** `33 <pad> <velocity | 0>` / `34 <pad> <pressure>`: pad key events already arrive in `ev_key`; muting the
  sound needs the pad handler 0x400c7854 (0022's `looper_pad` site) - one chained detour shared with the looper.
- **SIDECAR menu item -> Sidecar Manager:** append at 0021's track-menu detour 0x400f9e9c (the chain 0012/0021 use)
  or core-ar2's `ev_settings`; YES sends `30 <manager page> 1` and opens the page with a "WAITING FOR SIDECAR" line
  (a tiny built-in text) until the first commit; a stock popup "SIDECAR LOST" on the timeout.
- **0029's ASK** (`send_ask`) and 0022's looper reports still call the blocking MIDI_LOCK from the UI task; with a
  host that holds the mutex's owner stuck in the sender's ring spin they block the UI. Worth moving to 0026's
  try-lock `send` (a candidate for the open hardware freeze after host brown-outs; not shown).
- Hardware: never flashed. The 0x4000119c try-lock has no stock caller [code]; its use is [inferred] safe from its
  code (the same mutex layout MIDI_LOCK uses).

## 9. 1021: the Rytm's own text, the local echo, the round trip

Tags as above; [measured] = rytm-emu, this tree (rui1021), 2026-10-18, DTEMU_STRICT=1 for the suites. No hardware.

**Text in the Rytm's own fonts, drawn by its own routine at runtime.** The Sidecar sends pixels for graphics and,
for text, only (slot, x, y, font, flags, characters) - 3D. At the first blit of a newly committed frame (and when an
echo changes) the UI task composes: the shadow copied into `comp` (1 KB), a bitmap built over `comp` with stock's
`bitmap_ctor` 0x4006f9c2 (128 x 64, the stock canvas's geometry [code: the render 0x400a2c4a]), then for every
non-empty slot stock's `text_draw` 0x400714e0 (bitmap, font, x, y, align, box, the text as its own width string, "%s",
text). `rui_draw` then copies `comp` over the canvas as before. Nothing of the Rytm's glyphs or code is copied into
this repository or the Sidecar's: the Sidecar names a font by its index, the Rytm draws it.
- The fonts [code]: 17 objects of 8 B at 0x417e381c + 8 i (vtable, font data), set up at boot by 0x4018947a;
  `text_font` 0x40071b7c returns the data; its +4 word is (descent, height). 3D's font is i.
- Calling convention [measured, rui_probe.py on 0x3D items]: the first argument is the bitmap (the knob callbacks'
  "x" is their canvas; `re/symbols.toml` corrected), y the canvas's (0 at the bottom): 0026 passes
  64 - height - top so 3D's y is the glass top row; align 1 centres on x, 2 ends at x; box 1 inverts the text's box
  after drawing (clear text on a set bar: the title and bottom bars); the box (text width x height + descent) is
  cleared first.
- Which font matches stock [measured]: font 16 (`text_ctx` 0x417e389c, the knob label draw 0x40037ba0's) drawn at
  (2, 2) inverted on a set 9-row bar gives the stock main screen's title bar "K001:RYTMLINJE" pixel for pixel, and
  "TUN" / "BD LEV:" equal stock's label and bottom bar. Font heights (data +4) for reference: 5 (5, 16), 6 (8, 9,
  14), 6 + 1 (11..13), 8 (0), 9 (1, 2), 10 (7), 11 (15), 12 + 2 (10), 15 + 2 (6), 22 (3, 4).
- Geometry the Sidecar now uses (rytm-teensy core/ui/widgets.h) [measured on the stock main screen]: title bar rows
  0..8 inverted, text at x 2 rows 2..6; cells 32 px, dials rows 12..23 / 34..45 (a midpoint circle of radius 7
  without its lowest 3 rows), labels centred, rows 26..30 / 48..52; bottom bar rows 55..63 inverted, text at x 2.
- Storage: 64 slots x 44 B staged + committed (5.6 KB) and `comp` 1 KB in the area's .bss; area use 0x47be0000..
  0x47be8804 (96 KB spare).
- Cost [measured, DTCN0 132 MHz]: a compose of the PLAITS page (~14 slots) 0.35 ms mean; the SIDECAR status page
  (~30 slots) 0.77 ms max, i.e. ~25 us a slot (vsnprintf and two std::strings inside text_draw). Only on a new
  frame or an echo change, so a still page costs nothing; at the 20 Hz render at most ~1.5 % of the UI task. The
  stock draw underneath is unchanged.

**The local echo (3F).** The Sidecar binds each numeric encoder of the page to the bottom bar's slot with the value,
range and a prefix ("V1 HRM:"). A turn on the Rytm changes the value locally (FUNC x 8 as the Sidecar steps it),
writes prefix + value into that slot and marks the screen dirty: the next render shows it, before the round trip.
The echo holds 400 ms after the last turn (the Sidecar's own frame has the same value by then) and the Sidecar's
later 3F values for that encoder are not taken while it holds (no jump back). Lists (ENG) are not bound (the
Sidecar shows their names).

**The turn goes out at the turn.** `rui_enc` calls `flush()` itself (in order behind a pending 30 and keys, through
the same try-lock path), so a report no longer waits for the next tick; when the port is busy it is summed as before.

**Responsiveness [measured]** (rytm-teensy `sim/rui_e2e.py latency`: the real core as the Sidecar over the
Overbridge link, HRM +1 every 120 ms x 12; the Rytm's own clocks):

| | rui1020 + 1020 host | rui1021 + 1020 host | rui1021 + 1021 host |
|---|---|---|---|
| turn -> report (32 out) | 24.1 ms (max 38.0) | 0.0 | 0.0 |
| host: 32 in -> its frame out | 0.8 ms | 24.1 ms (max 38.1) | 0.6 ms (max 0.7) |
| commit -> first blit | 48.5 ms (max 49.1) | 48.8 ms (max 49.3) | 23.7 ms (max 48.1) |
| turn -> the host's frame on the panel | ~73 ms (sum) | 75.4 ms (max 88.7) | 24.9 ms (max 38.8) |
| turn -> the local echo on the panel | - | - | 24.9 ms (max 38.8) |

In the emulator the Sidecar answers within a millisecond, so the echo and the host's frame land at the same render;
the echo is for hardware, where USB, the Pi's control loop and the panel UART add their time. The 20 Hz render
itself (stock's UI loop) bounds both; 0026 does not change its rate.

## 10. 1022: the catch mask - only the page's keys and knobs

Tags as above; [measured] = rytm-emu, rui1022, 2026-10-18, DTEMU_STRICT=1. No hardware.

Hardware feedback on 1021: with the page open PLAY / STOP did nothing (every key went to the Sidecar). Now the page
takes only what it uses and everything else works as on the stock screen.

**37** (host -> Rytm, the next free id of the range; 33 / 34 / 3B stay reserved for M2's pads and LEDs):
`F0 7D 52 54 37 01 <e0> <e1> <e2> <k0 .. k36> F7`, 7 bits a byte. Encoder i (0..15; A..H = 0..7, LEVEL = 8
[measured: `--turn 8` is the LEVEL knob's event index]) is the host's when bit i % 7 of e(i / 7) is set; key code c
(the firmware's codes, 0..255) when bit c % 7 of k(c / 7) is. The key bytes may stop after the last caught code (the
rest 0). The MIDI task writes it word by word into 8 + 1 words; a key's decision reads one word, so a press during a
write sees the old or the new mask for its code, never a mix [code]. Malformed (fewer than 3 or more than 40 bytes):
`rx_bad`, the mask unchanged.

**Rules on the Rytm, whatever the mask** (`key_owner`, `rui_key`, `rui_enc`):
- **RECORD 0x50, PLAY 0x51, STOP 0x52: always stock's.** Also before any mask.
- **TRK + YES: always 0026's** (enter / leave; the YES never reaches either side).
- **A key's owner is taken at its press** (books `stock_down`, `our_down`, `both_down`, `eat`): its repeats and its
  release go to the same side, across a new mask and across leaving (a key pressed on the page and released after
  leaving: eaten; a key passed to stock: its release to stock). [measured: `rui_emu.py pass` "own", the books empty]
- **A caught FUNC reaches both sides:** stock keeps FUNC held (FUNC + PLAY / STOP / REC stay stock's combos) and the
  host gets 31 down / up. **A caught TRK is the host's alone** (as in 1021): stock opens a screen on a second TRK
  within ~1 s [measured: TRK twice 0.3 / 0.5 / 0.7 / 1.0 s apart changes the stock main screen, 1.3 s apart or held
  0.8 s does not], which leaving by TRK + YES shortly after a TRK on the page would do.
- **The FUNC flag in 32** is now the event's +20 or FUNC down in 0026's own books (every key event passes rui_key,
  whoever owns it), so FUNC x 8 works with FUNC passed to stock [measured: +20 stayed 0 with FUNC held in rytm-emu,
  stock or caught; with the books: func 1].
- **Default (no 37 since boot, or since the page left by the timeout):** every key and encoder caught but RECORD /
  PLAY / STOP, FUNC to both. So the 1021 host (which never sends 37) gets 1021's behaviour plus a working transport.
  The mask is forgotten when the page leaves by the timeout (the host is gone; the next one may be an older one); a
  leave by TRK + YES or 3A 0 keeps it, and the host sends it again after every open anyway.
- An encoder not in the mask goes to stock: it edits the stock parameter under the page (shown after leaving).

**What a passed key does under the page** [measured, `rui_emu.py rui1022 survey`: the page open with an empty mask,
each key pressed once; "frame kept" = the panel still the host's frame and **0 tiles written** while the page is still,
so no stock popup or redraw reaches the glass; "after leaving" = the stock screen after TRK + YES equals the same press
on a Rytm that never opened the page]: for **all 37 keys and encoders A and LEVEL** the frame was kept and after
leaving the stock screen was stock's own (TRK: once the escape's own TRK press is counted, see above). Stock's draw
runs underneath and `rui_draw` overwrites the whole canvas before the diff, so nothing flickers. The press changed the
stock screen (seen after leaving) for PLAY, RECORD, TEMPO, BANK A, PUSH A, TRIG, SMPL, FLTR, AMP, LFO, FX, GLOBAL,
SAMPLER, pad CB (selects its track), encoders A and LEVEL; not (on the main screen, a 100 ms press) for STOP, BD (track
1 already selected), MUTE, FUNC, RTRG, FILL, T1, PUSH LEVEL, SRC (already that page), CHRO, SCNE, PERF, QPER, FIX,
PLAYMODE, SONG, CHAIN, PAGE, YES, NO, LEFT, UP.

**The Sidecar's masks** (rytm-teensy core/ui/remote.cpp `kCatchKeys`, sent before a frame when it changes and after
every open): every page takes the navigation keys (LEFT RIGHT UP DOWN YES NO PAGE), the stock-screen keys (TRIG SRC
SMPL FLTR AMP LFO, FX, GLOBAL, SAMPLER, PLAYMODE, QPER, SONG, CHAIN: they open or change a stock screen, or are menus
whose effect is unknown [inferred for QPER / PLAYMODE / SONG / CHAIN]) and TRK; a voice page also its bound encoders
and their pushes; the status pages no encoder. Passed: transport, pads, T1..T16, BANK A..H, MUTE / CHRO / SCNE / PERF
(pad modes), FIX, RTRG, FILL, FUNC, TEMPO (tap tempo = FUNC + TEMPO stays stock's; TEMPO alone opens stock's tempo
screen under the page, shown after leaving), LEVEL and its push, unbound encoders.

**Tests** [measured]: `rui_emu.py rui1022 pass` (in `all`): a page catching encoder D and the navigation keys - PLAY
and STOP start and stop the sequencer (the Rytm's MIDI FA ... FC, transport send on in the base) while the page stays
open, the pad plays (the Rytm's note-on) and never reaches the host, D's turns reach the host and A's do not, the
panel equals the host's frame and 0 tiles are written after the last caught turn; ownership across a mask change and
leaving; the default (no 37): transport to stock, NO / FUNC to the host, FUNC + turn gives func 1; the mask forgotten
by the timeout. rytm-teensy `sim/rui_e2e.py keys`: the same against the real core (its masks per page).
The survey (`rui_emu.py rui1022 survey`, 117 runs, 4 at a time) and rui_e2e's `status` pass on an idle Mac; run beside
the other suites they failed a few rows (the scripted host is not paced by the emulator, so under load its mask or
frame arrived after the press) [measured: same build, both reruns alone ALL PASS].

Cost: one word test per key / turn; 37 is ~40 bytes once per page change. State +~170 B in .bss.

**updown044 (0.4.4): UP / DOWN only on a Sidecar page that uses them (host side, no mod change).** The user report:
CHRO's octave keys (UP / DOWN) did nothing while UP + TRIG's SEQ page or UP + FLTR's ARP page was open; on a poly
track's SEQ page they worked. The capture point is this mask: 0026 routes UP / DOWN by the host's 37 (key_owner; the one
exception, 1052d's FUNC + UP / DOWN before the host's next mask, stays), and 0022's router has no key path in the rui
builds (keys=0). The host named UP / DOWN in every page's mask but the SEQ page's (updown1029), and the SEQ page named
them under any question - UP + TRIG on a track that is no poly track shows the make / "not a poly machine" prompt, so
there they were caught and used by nothing [measured, rytm-emu f44a + the real core, sim/rui_link.py ad hoc: CHRO, UP +
TRIG or UP + FLTR, DOWN, the BD pad: before, DOWN reached the core (31 0 67) and the pad's note stayed 40; after, no
key to the core and the note 36]. The pages that use them: the SEQ page's track menu (its rows; FUNC + DOWN opens
it), POOL (rows), CHOP (DOWN: the trig keys' next bank), MENU / KEYS / WEB UI / USB-C (rows, scroll), and every ring
page (DOWN: the next page, as RIGHT). Unused: INSERT, ARP, LFO, POLY, and the SEQ page's other questions. The mechanism
is the smallest one already there: the host's per-page mask; ExtraPage gets `updown` (set on the pages above that stand
alone), a page that stands alone names UP / DOWN only with it, ring pages as before, the SEQ page per moment
(seq::updown_wanted: the menu or FUNC held). A list in the mod would duplicate the host's page knowledge and need a
flash for every new page. Host tests: test_polypat (make / RESTORE / TURN OFF prompts pass them, the menu takes them,
INSERT and ARP pass them, SIDECAR and POOL take them). Ring pages keeping DOWN is a choice left open (passing
it there would drop DOWN as "next page").

**nav044 (0.4.4): NO leaves a shortcut's page in one press (host side, no mod change).** The user report: after
visiting more than one tab, several NOs to leave; UP + AMP's NO odd. The cause was host-side: rui1051 kept a back
history of the pages shortcuts were opened over (two deep), so NO walked back through them (UP + T9 over SYSTEM: NO to
SYSTEM, NO to SIDECAR, NO out), and INSERT's OUT view (UP + AMP opens INSERT on it) took the first NO for itself (back
to the TRACK view), a second to leave. 0026 is not involved: NO is the host's key on a page (the 37 mask), and the
page closes by the host's 3A 0 0 as before. Now the host remembers only whether a shortcut put the page up (UP / TRK +
key, UP + T, a host page request; not the MENU's pick, not LEFT / RIGHT); NO there asks the page closed at once, and the
shortcut again on its own page leaves the same way. INSERT's OUT view opened by UP + AMP gives NO up to that (the view
it opened on is the top level); an OUT view reached by RIGHT keeps its NO (back to the TRACK view). Unchanged: a page
reached by the ring or picked in the MENU, and the MENU itself (review), go to SIDECAR on NO, SIDECAR's NO leaves (two presses from a ring page, as
before). Exit behaviour only: the stock SRC / AMP / FLTR keys over a page are 0.5.0 work. Host tests: test_ui (rui1051
block: SYSTEM + UP + T9, SIDECAR + UP + T9 + UP + LFO + UP + T12: one NO, 3A; a ring page: NO to SIDECAR), test_insert
(UP + AMP: one NO; UP + FX then UP + LFO: one NO), test_lfo (UP + LFO again leaves); review: the MENU's NO to SIDECAR (test_ui), LFO / POLY pass UP / DOWN and
SYSTEM keeps them (test_polypat).

## 11. 1023: the connect splash

Tags as above; [measured] = rytm-emu, rui1023, 2026-10-18, DTEMU_STRICT=1. No hardware.

The user's ask: when the Sidecar connects to a Rytm that is already on (cable plugged in, the Sidecar started later,
a host restart), the Rytm shows a Sidecar screen for 3 s, then the stock screen as it was.

**Trigger: the Rytm says hello, the host decides.** The USB port's state word 0x413db254 is 1 while a host has the
device configured (the sender's own first test, section 3) [measured: 0 in the base snapshot without a host, 1 about
0.1 s after `--usb-host` enumerates; back to 0 and up again across `--usb-host-gone`]. 0026 counts the ticks it is 1;
at 10 (0.5 s: the host reads MIDI by then) it queues **35** with its uptime, again at 1 s and 2 s later while no valid
host message has come (a host that answers stops it), and anew whenever the port drops and comes back. Uptime = ticks
since 0026's first tick (the UI loop's start, after the boot logo: ~7 s after power on in rytm-emu [measured: no tick
at 1300 M, 33 ticks at 1600 M on a cold boot]). The host (rytm-teensy core/ui/remote.cpp) shows the splash only when
the uptime is >= 3 s and the page is closed: a Sidecar that boots with the Rytm is usually up before the UI loop runs,
so its hello says ~0.5 s and there is no splash; a later link (plug, restart) gets one. A slow Sidecar boot (the Pi)
may still greet after the Rytm's boot screen - that is fine, the screen is then the stock one. [inferred: on hardware
the port may configure before or after the UI loop starts; either way the uptime says which case it is. rytm-emu does
not keep USB CONFIG over a cold boot, so the boot-together case was not run there.]

**36 `<ticks 0..127>`** (host -> Rytm, a free id; 33 / 34 / 3B stay reserved for M2): show the last committed frame for
ticks x 50 ms with the page closed; 0 ends it. The MIDI task writes `0x100 | ticks` into one word; the UI task takes it
at its next tick. Ignored (`splash_ignored`) while the page is open (a user's session is never touched) or when nothing
was ever committed. The host sends its frame (38 / 3D / 39) first, then 36; later frames (the animation) show as they
commit; the screen leaves:
- after its ticks (the host sends 64 = 3.2 s and ends it with 36 0 at 3 s);
- on **36 0**;
- **1 s without a host message** (the page's own timeout rule): a host that disappears mid-splash leaves stock;
- on a key or a turn (below); on TRK + YES the page opens (enter() ends the splash).
Leaving sets the dirty flag: the stock views redraw and the diff repaints what differs, exactly as leaving the page.

**Keys during the splash: everything stays stock's, nothing reaches the host.** Transport (RECORD / PLAY / STOP) and
the pads play under it and keep it; a navigation key (LEFT RIGHT UP DOWN YES NO) only ends it (eaten with its release:
no confirm or cancel under a hidden menu or the startup dialogs); any other key ends it and reaches stock (TRK too, so
TRK + YES still opens the page; FUNC, the trig keys, the page keys...); a turn ends it and reaches stock (the edited
value is on the stock screen at once). Releases follow the books (section 10).

**1023b (0.4.4): the splash when the Rytm boots with the host attached.** The user report: Rytm on first, then the
Sidecar: the splash; Sidecar on first, then the Rytm powered on: nothing. The cause is the rule above: at a cold boot
with the host attached the port is configured before 0026's first tick [measured, rytm-emu cold boot on a powered-off
card, the host present from 1 s: PORT_STATE 1 at ~1.1 s, the first tick ~6.8 s], so the hello went out at
port_ticks 10 = st.ticks 11 and said 0.55 s; the host (remote.cpp, kSplashMinUp 60) answered "alive", no splash
[measured with the real core, sim/rui_link.py: "rui: hello, Rytm up 0.5 s, caps 15: alive"]. Now the port's ticks
count only once the UI loop has run HELLO_UP - HELLO_TICKS ticks (or the port's count has begun), so the first hello
says >= 3 s (HELLO_UP 60) and the host greets it as it greets a later link: the splash once, ~3 s after the UI loop
started (the stock screen is up by then: ~0.5 s after the first tick in rytm-emu). Later links are unchanged (the UI
loop is long past 2.5 s). A page opened before that (TRK + YES in the UI loop's first 2.5 s) sets the count to
HELLO_TICKS: the hello goes at once, next to the page's 30, inside the host's kHelloOpenMs (0.6 s), which keeps the
page. Why the mod and not the host: the Rytm is the side that knows its UI is up; the host's rule and every host test
stay as they are, and an older host (0.4.3) greets the boot too. The cost: at a boot with the host attached the link's
first hello (33 / 3B snapshots, the host's voices silenced) comes ~2.5 s later than before; nothing before it waits on
it. Test: rui_emu `boot` (cold boot on the base card powered off, `--usb-host-gone` 0..1 s as the host present from
power on - rytm-emu's host raises VBUS before the firmware listens otherwise and never enumerates): one hello with up
>= 60 and the splash on the panel (fails on held5: up 11); TRK + YES at 7.7 s: the hello next to the 30, the page
open, the 36 ignored. Against the real core (sim/rui_link.py, ad hoc): held5 "alive", f44a 36 64 and the
CONNECTED screen.

**Old / new:** a 1022 host never answers 35 (its remote_sysex returns on any unknown id) and never sends 36; a 1022
0026 never sends 35, so a 1023 host never sends it 36 (and if one came: the `default` case counts it in `rx_bad`,
nothing else [code]).

**Tests** [measured, `rui_emu.py rui1023 splash`, remote_ui.py `--splash` as the host]: no host answering: three
hellos, no splash; hello once with up > 20 s and caps 1; the panel shows the host's splash frame byte for byte while
PLAY runs the sequencer (FA) and the pad plays (note-on), nothing reaches the host, 0 panel tiles written by stock's
draws under it; after 3 s (why `time`) the stock screen equals the same presses without a splash and the books are
empty; LEFT ends it and is eaten (screen as without the press); AMP ends it and reaches stock (screen as the press
without a splash); a turn likewise (`enc`); 36 0 (`host`); the host stopped mid-splash (`idle`, stock back); TRK + YES
during it opens the page (30 on, user); a 36 while the page is open is ignored; re-plugged (`--usb-host-gone` 4.0..4.8
s; rytm-emu's dtboot has the option in its working tree, uncommitted there; the test is skipped by a dtboot without
it, RUI_DTBOOT picks another): a second hello and a second splash, over
by its time, stock back. rytm-teensy `sim/rui_e2e.py splash` runs the real core: its splash (icon sliding in, the line
running down: 128 tiles, then <= 18 a frame for 3 frames, then <= 3), CONNECTED / the address drawn by the Rytm in its
own fonts, 36 0 at 3 s, NO eaten, TRK + YES to the SIDECAR page, the core gone -> stock.

Cost: a word test per tick for the port and one for 36; the splash draws exactly as the page (the compose on a new
commit). State +~40 B.

## 1025: the tracks' machines (33)

The Sidecar's voice pages need to know which machine each track is set to before the track sounds: 0021 reports a
voice (03 / 04) only while it plays, so a machine chosen in the SRC list, or a track switched from an EXT machine back
to an analog one, said nothing until the next trig. 0026 now reports the machines itself. It lives here rather than
in 0021 because 0021's caves are full and 0026 is already in elekloader's area, with the UI tick, the try-lock sender,
the port-up hello and the page's open; the reports serve its host (rytm-teensy core/ui remote.cpp's page list).
Builds with 0026 only (the rui builds); 0026 builds always have 0021.

| | message | when |
|---|---|---|
| Rytm -> host | `F0 7D 52 54 33 01 <t0> <n> {<machine> <vb>} x n F7` | a change: `t0` = the track, `n` = 1; the snapshot: `t0` = 0, `n` = 12 |

- `machine`: 0..52, the active kit's sound of track `t0 + i`, its machine byte (kit k's sound at
  0x4125590d + 2531 k + 152 t, +104; the active kit 0x800067b8) - what the SRC page shows. It follows the SRC list's
  cursor (the preview, before YES), YES / NO, a kit or sound load and a project load [measured, rytm-emu rui1025]. The
  live byte 0x8000ea00 (what the engine plays) follows it at the track's next trig after a kit load [measured: A02
  left it at BD 0x15 until a trig]; the preview moves both at once.
- `vb`: the voice byte the track's 0021 03 / 04 reports carry, voice | 0021's machine flag (voice by track, fixed in
  1027 from the voice owner table 0x40290dd8 = 00 04 01 05 08 06 0a 02 [measured]: BD 0, SD 2, RS/CP 7, BT 1, LT 3,
  MT/HT 5, CH/OH 4, CY/CB 6 - 1025's table, BD 0 SD 1 RS/CP 2 BT 3 LT 4 MT/HT 5 CH/OH 6 CY/CB 7, was wrong for SD..CY; flags 0x50..0x70 U1..U5, 0x48 6-OP FM, 0x08 JUNO, 0x40 DIGIDRUM,
  0x00 PLAITS, 0x20 DSP SAMPLE, 0x10 DAISYSP), or **0x7F: not a Sidecar machine** (an analog machine, 0020's on a build
  without user slots). A Sidecar machine is one whose engine entry (machine_engine_table 0x4029037c) is 0021's
  ext_render, compared with machine 44's (PLAITS is 0021's in every build). Measured: JUNO on BD -> vb 0x08, and BD's
  next 0x04 carries 0x08.
- **Snapshot** (`t0` 0, `n` 12): with every hello (35, 0.5 s after the port comes up, and its repeats) - after the 35;
  when the page opens (TRK + YES or the host's 3A on) - after the 30; and whenever more than one track changed in one
  tick (a kit or project load).
- **Timing:** polled every UI tick (20 Hz); a change goes out at that tick, later only while the sender is busy (the
  try-lock; the host is told the newest value, the shadow keeps what it was last told). Behind the hello and the 30 in
  order. Moving the SRC list's cursor reports each machine it passes (what the Rytm previews).
- Cost: 12 byte compares a tick, a 10 / 33 B message on a change. State 16 B.
- Old hosts ignore 33 (unknown ids are dropped by remote_sysex / host_sysex).

**Tests** [measured, `tools/emu/mrep_emu.py rui1025 all`, DTEMU_STRICT=1]: `portup` the snapshot after the hello,
all analog (vb 7F) on the base, nothing else; `juno` BD's 33 (41, 08) as its own message within 12 M (1.2 ticks) of the
DOWN that reaches JUNO, no trig sent, then BD's 0x04 after YES carries vb 08; `analog` JUNO chosen, then the list
again up to an analog machine: BD's last 33 (16, 7F); `open` TRK + YES: 30 on, then the snapshot; `kit` pattern A02
(kit 1): snapshots, BD 28 analog; `project` JUNO on BD, power-off, cold boot on that card, the host attaches: the
snapshot has BD (41, 08).

## 1026: TRK + LFO, the trig key LEDs (34), the host's close

Tags as above; [measured] = rytm-emu, rui1026, 2026-10-19, DTEMU_STRICT=1 (`tools/emu/rled_emu.py rui1026 all`). No
hardware.

**TRK + LFO opens the page on the Sidecar's LFO page.** Stock 1.73 binds nothing to it: on the main screen TRK + LFO
leaves exactly the screen LFO alone leaves (the stock LFO page), and TRK alone changes nothing [measured,
`rled_emu.py stockcombo`, the stock image]. 0026 takes it like TRK + YES: the LFO press and release reach neither stock
(no LFO page opens under the page) nor the host. The page byte of the 30, until now always 0 and read by no host (core
remote.cpp `kMode` reads only `on`; sim/protocol.py passes it on as `page`), says which page to show:

    F0 7D 52 54 30 01 <page> <on> <reason> F7     page 0 the host's default (SIDECAR), 1 LFO; a close always 0

TRK + LFO with the page open sends `30 01 01 01 00` again (the host goes to its LFO page; the page stays open). The
message is unchanged in length, so every host still parses it; an old host opens its SIDECAR page (and, on the repeat,
starts that page again). TRK + YES still sends page 0. [measured: `combo`]

**The trig keys' LEDs (34, host -> Rytm):**

    F0 7D 52 54 34 01 00 F7                    the LEDs stock's (stock's own colours back at once)
    F0 7D 52 54 34 01 01 <c1> .. <c16> F7      T1..T16 shown in palette colours c (0..111)

What the panel offers [measured in rytm-emu, from the OS's own panel stream]: each LED has 4 colour slots and a 2-bit
selector; a colour is an index into a 128-entry palette the OS loads at boot as eight ramps of 16, 5 bits a channel:
0..15 red (15 = full), 16..31 green, 32..47 blue (47 = full, 43 dim), 48..63 amber / orange / yellow (52 orange
(11,6,0), 63 yellow (31,26,0)), 64..79 cyan, 80..95 magenta, 96..111 white (111 (30,29,29)); index 0 of each ramp is
(1,1,1), the stock "off". 112..127 are refused: the OS animates 0x74..0x78 (the pads' glow). Stock lights the trig keys
red 0x0f (a trig), white 0x6f (the play position), 0x00 off, so they are RGB [inferred; brightness on the glass not
checked]. Suggested for the REC page: recording enabled 47 (blue, a colour stock never uses on the trig keys), disabled
52 (dim orange) - clearly "another mode" and still readable; the host chooses.

- **Only while the page is open.** A 34 counts only when it came after the page's last open (the host sends it after
  each 30 on, as the mask); a 34 while closed is ignored, also at the next open. Leaving (TRK + YES, the host's 3A 0, the
  1 s timeout, a host gone) always gives the LEDs back. Malformed (mode > 1, not 16 colours, a colour > 111): `rx_bad`.
- **How:** every byte for the panel MCU passes the UART8 writer 0x400019e4 (the tile writer and the selector sender
  call it a byte or a few at a time [code]). 0026 detours its entry (registry; the site 0022's keys=1 used, which 0027
  refuses, so never both) and follows the stream with the MCU's message lengths (rytm-emu panel.rs). It keeps the last
  colour stock sent to each slot of LEDs 0..15, and while the host owns them rewrites the colour bytes of those
  messages to the host's colour as they pass: the stream never changes length, the MCU stays in step whatever stock
  sends, and the selectors (the play position, blinking) can do what they like - every slot holds the host's colour.
  Taking over paints `B4 <id> c c c c` per key; giving back sends `B4 <id>` with stock's last four colours, exactly what
  stock believes the panel shows (stock's own cache 0x42fb6f49 is not used: it holds 0xff for slots stock set some
  other way at boot [measured]).
- **Never waits on USB** (nothing here touches it); the LED mutex stock's LED senders take (0x41920560) only by a
  try-lock, a miss retried at the next tick (`led_busy`). The UART writer's own room wait is stock's (the panel ring).
- Cost: a few instructions per panel byte (~1.3 KB a frame at most); 96 B to the panel per paint or give-back. State
  ~110 B.

Tests [measured, `rled_emu.py rui1026 leds ledexit bad`]: trigs on T1 / T5 in GRID RECORD, the page open, 34 1 with
T1..T8 47 and T9..T16 52: all 4 slots of LEDs 0..15 hold the host's colours while PLAY starts the sequencer underneath
(stock's play-position colour bytes rewritten), every other LED as in the same run without the 34; STOP, TRK + YES:
every LED's slots and every selector equal the run without the 34 (the trigs red again, the play position's white
where stock left it). 34 0 gives them back with the page open; the timeout does; a 34 before the open does nothing;
three malformed 34s are counted and change nothing.

**The trig keys on the page** [measured, `trigs`]: codes 0x00..0x0F (T1..T16) are ordinary key codes for the catch mask
(k0 bits 0..6 = T1..T7, k1 = T8..T14, k2 bits 0..1 = T15, T16). Caught, T3 in GRID RECORD reaches the host (31 0 2 down
/ up) and places no trig (LED 3 as with no press; the same press without the page places one); stock's trig keys have
no path before the key event (unlike the pads). The default mask (no 37) catches them too.

**The host's close (the Sidecar's NO on its first status page)**: the existing `F0 7D 52 54 3A 01 <page> 00 F7` (3A
`<page> <on 0>`; page ignored) is that message - it leaves exactly as TRK + YES does (the stock screen redrawn, the LEDs
given back, the 30 with reason 1 host instead of 3 escape). The key rules hold: the NO the host reacts to was pressed
on the page, so its release is eaten after leaving and never reaches stock (no NO under the stock screen). [measured,
`hostclose`: page open, 34, NO pressed, 3A 0 0 while NO is held: 30 0 0 1, the host saw only NO down, and the stock
screen, every LED slot and selector equal a Rytm that never opened the page]

**The active kit (3B, Rytm -> host), for the host's per-kit settings (its LFOs):**

    F0 7D 52 54 3B 01 <kit 0..127> F7

The active kit (0x800067b8 & 127, the word the machine reports read): after the 33 snapshot of each hello (35) and of
each open (30), and whenever it changes (polled with the machines every tick, behind them; the try-lock sender: a busy
tick tries again). 0x3B was one of M2's reserved ids (0x34 is the LEDs now). Old hosts drop unknown ids. [measured,
`rled_emu.py kit`: 35, 33, 3B 0 on the base; pattern A02: 33, 3B 1; TRK + YES: 30, 33, 3B 1]

The research on modulating the Rytm's own parameters from the host without CCs (1026 item 3) is in
`re/subsystems/lfo.md`, "Host modulation".

**Build rui1026** (rui1025's mods; 0021 now with diag = 0, so DSP SAMPLE's SMPL knob C is MOD - 0021 design.md "1026"):

    .venv/bin/python tools/build.py --tag rui1026 --mods 0014-hidden-machines 0021-ext 0022-looper 0023-teensy-drive \
        0025-sendfx-report 0027-elekloader 0028-elek-hello 0029-sendfx-ui 0026-remote-ui 0030-fx-in \
        --param 0014-hidden-machines:variants=0 --param 0014-hidden-machines:funcgen=0 \
        --param 0014-hidden-machines:test=0 --param slots=1 --param 0022-looper:keys=0 --param 0022-looper:sfx=1 \
        --area-elek 0022-looper --area-elek 0025-sendfx-report --param 0022-looper:rui=1 --param 0022-looper:fxin=1
    .venv/bin/python tools/verify.py --tag rui1026      # PASS

## 1027: the SRC view - the host's page over the stock SRC page

While the Rytm's own SRC page is the screen and the selected track's machine is a Sidecar machine (its `vb` in 33 is
not 0x7F: U1..U5, 6-OP FM, JUNO, DIGIDRUM, PLAITS, DSP SAMPLE, DAISYSP), 0026 shows the host's last committed frame
(38 / 3D / 39, the same frames as the page) over the stock page. Unlike TRK + YES nothing is caught: every key and knob
is the Rytm's, so the stock SRC page's knobs keep editing the sound (p-locks, kits, saving, the LFO as stock).

| | message | when |
|---|---|---|
| Rytm -> host | `F0 7D 52 54 29 01 <track 0..11> <on 0/1> F7` | 1: the view of `track` started - on entering SRC, on a track change, on a machine change of the track (the SRC list's preview included), and again after every hello (35) while it is on; 0: the view ended (another page or menu, an analog machine) |
| Rytm -> host | `F0 7D 52 54 2A 01 <track> <first 0..15> <n> {<hi> <lo>} x n F7` | P(first+1) .. P(first+n): all 16 (`first` 0, `n` 16) after each 29 1; then at each UI tick (20 Hz) the span from the lowest to the highest value that changed (`n` 1: one knob) |

- **2A's values**: P1..P8 = the SRC knobs A..H = the sound's kit words 0..7, P9..P16 = the SMPL page = kit words
  8..15 (0021's order in 03 / 04: its knob word 9 + i at sound + 18 + 2 i; 17..24 are their container indices), of the active kit (0x41255933 + 2531 kit + 152 t + 2 w, two bytes value . fraction).
  `hi` = the value byte & 0x7F (0..127), `lo` = the fraction byte >> 1 - exactly 0021's 14-bit encoding. They are the
  stored (kit) values the stock page edits: not a p-lock shown while a trig is held, not the LFO. A stock knob turn
  writes the kit word through the bank's drain in the UI loop, so the 2A follows within a tick or two [measured, the
  `knob` test: knob B +48 -> word 1 0x4000 -> 0x4900, two 2A 0 1 1].
- **When the frame shows**: the view is on, a frame was committed (39) since the view's latest 29 1 (or since the TRK +
  YES page closed, or the host's `3A <page> 00` while that page is not open - "give the screen back"), host messages
  keep coming (1 s timeout, as the page; the host's 3C), the TRK + YES page and the splash are not up, and nothing covers
  the SRC page. Otherwise the stock screen, redrawn at once (the views' redraw flag).
- **Covered** (no message; the frame returns when the cover goes): the machine list (SRC twice), a popup (e.g. TEMPO),
  TRK held, PERF, and a BANK key held (the pattern selection drawn in the bottom bar).
- **No host -> Rytm 29**: 0022's router passes only 0x30..0x3F to 0026 (all taken); a host says "no page" by not
  committing, or `3A x 00`.
- **TRK + YES** takes precedence: while open the view stays logically on (no 29 0); after it closes the stock SRC page
  shows until the host commits again.

How the SRC page is recognised [measured, rytm-emu rui1026; the vtables by their typeinfo names in the stock image]:
drawAll 0x40079086 draws the view controller's (ev_tick's ctrl) views from `*(ctrl + 28)` along node +0 until
`ctrl + 20`, the view at node +8, the last drawn on top. On the SRC page: MainScreenView, TransportView,
PatternGridView, KeyboardView, **SynthPageView (vtable 0x401e34fc)**, PatternSelectionView (0x401cca04), HelpBubbleView,
QuickPerformanceView, **SamplerLedView (0x40234cfc)**. SMPL and FLTR swap the page view (SamplePageView 0x401e3170,
SoundPageView 0x401e32c4); the machine list (MachineListView 0x401e5bf4), TRK held, TEMPO and PERF add a view after
SamplerLedView; GLOBAL and the SOUND menu replace the list. PatternSelectionView's byte +0x7f holds the BANK keys held (a
bit a key). (Its byte +0x84, used here until fix/popup-covered, is set by a BANK key and cleared only when a pattern is
picked: a BANK tapped and left kept the view covered until a restart; sv_emu.py `bank`.)
So: SRC = SynthPageView in the list; covered = the last view is not SamplerLedView, or that byte is set. Value turns on
SRC add no view (the value replaces the label in place). Not handled: HelpBubbleView / QuickPerformanceView's own
states (no flag found; neither drew over SRC in the walks tried). The selected track: 0x41318982 (0021's).

Cost: per tick a walk of ~9 list nodes, 16 kit-word reads and compares; messages through the same try-lock sender,
behind the hello, the 30, the keys / turns and the 33s / 3B.

Tests [measured, `tools/emu/sv_emu.py rui1027 all`, DTEMU_STRICT=1, a host in the script answering each 29 1 with a
whole checkerboard frame]: **juno** (BD to JUNO on its SRC list: 29 0 1, 2A 0 0 16 = the kit words, the panel = the
host's frame byte for byte; the list's preview sent a 29 0 1 for each Sidecar machine it passed), **knob** (knob B: kit
word 1 moves, 2A 0 1 1 with its value, the frame stays), **list** (SRC SRC: the stock list exactly as without a host,
the view on but covered, no 29 0; NO: the frame back), **leave** (FLTR: 29 0 0, the stock FLTR page exactly as without
a host; SRC: 29 0 1 and the frame), **gone** (the host stops: the stock SRC page 1 s later; an old host that never
commits: stock throughout), **trk** (TRK + YES opens the blank page over the view, TRK + YES again: the stock SRC page
as without a host). A track change between two Sidecar tracks is not tested in the emulator (the code path is the
machine-change one: 29 t 1 for the new track).

The 2A buffer: the first build had it one byte short (41 for 9 + 32 + 1) and crashed the UI task at the first 16-value
2A in the emulator (PC 0xf7be0014, a smashed return) - fixed before any flash; a reminder that the strict emulator run is
the gate.

### 1027b: 2A from the page's own values (the hardware report "super slow")

Hardware (the first rui1027, 754e5aa3): the page lagged knob turns. 2A read the kit words, and the kit word lags a turn
by the bank's drain: in rytm-emu word 1 stayed 0x40 through 1.3 s of turning (a count every 20 ms) and 2As went out
0.45..1.35 s apart [measured]; the sender was never busy (tx_busy 0). Now **P1..P8 are read through the SRC page's own
methods** - the knob's record id by the view's vtable +0x9c (0x400d3544), its value by vtable +0x54 (page_get_value
0x40038462, lock -1), 8.8 as the kit word - what the stock page draws, the moment the turn is applied; an unused knob
(id 0) and P9..P16 (the SMPL page, not the view) stay the kit words. Same message format. Every compare is the full
14-bit value (a fraction-only change is a change). Measured (`1:+8` x 50, 20 ms apart): the first 2A ~58 ms after the
first count, then one each 50 ms tick while it moves, ending at the kit's settled value (127.0).
Latency floor: the 2A waits for the next UI tick (0..50 ms) and the host's commit is blitted at the tick after (50 ms),
so a turn reaches the glass in about 50..100 ms (the TRK + YES page sends its turns at the event: 0..50 ms + the host).
Not covered: a p-locked edit with a trig held (the page shows the lock; 2A reports the sound's own value).

### 1027e: a held step's values in 2A

The hardware report on 0.4.3 (a PLAITS track: a turn with a trig held never showed; a locked step held showed the
sound's value): 2A carried the sound's own values only (1027b). Now while a step is held in GRID REC (stock's own held
steps, the grid object's +0x15c / +0x158 as the bank list's YES reads them, 1038; the first held step) the view stays
on and P1..P8 are that step's: the page's parameter set (view vtable +160 with -1) and its lock-get (+0x3c, set, id,
step), as 0029's `sfu_get`; no lock: page_get_value with -1 as before. page_get_value's own third argument is NOT a
step: with it >= 0 it reads a sound by that index (0x400ae494 on view +104) [code, 1.73 0x40038476..0x400384c4];
measured: lock 0 gave another sound's values. P9..P16 stay the kit words (the sound's).

The 2A's track byte carries 0x40 while a step is held (`2A 01 <t|0x40> <first> <n> ...`): the host draws the values
and keeps them out of the sound's (its banked knob's 14 bits for the song, a MIDI machine's knobs). A hold, another
step or a release sends all 16 (as they then are, flagged or not); a turn's lock as it moves, one value. An older host
refuses a track byte >= 12, so it keeps the sound's values (as before). Outside GRID REC a held trig changes nothing;
in seq mode the trigs are the host's. Test: sv_emu `held` (the lock moves 8192 -> 8448 -> 9088 in flagged 2As, the
kit word unchanged, the sound's 16 unflagged at release, the stored lock again at the next hold, the frame on all
along).

### 1027c: P9..P16 from the right words

The 1027b build read P9..P16 from kit words 17..24 counted from P1 (0x41255933 + 2 w), past the knob words: on DSP SAMPLE
it reported [0, 64, 0, 64, 127, 0, 0, 0] (host report, rytm-teensy srcsmp), so the host picked the wrong view. The 16
knob words are contiguous (0021 us_defaults: word 9 + i at sound + 18 + 2 i, i = 0..15; "17..24" are SET_PARAM's
container indices 9 + i), so P9..P16 are kit words 8..15. The `juno` test now compares all 16 with words 0..15.
Also 1027c: 0029 steps 0021's list knobs (ENG, INP, OUT, MOD, PAT, a U slot's enums: mods/0021-ext/design.md
"Stepped list knobs"), and its page_get_value wrapper answers the step index for them (DSP SAMPLE ENG read 1 where the
word is 80). For a knob whose ext_steps (0021's ext_stepbox at 0x4001a23c, 'XSTP') says it is stepped, 2A carries the
kit word when it lies in the step the page shows (exact), else the step's stored value (zones: ceil(128 k / N); a list
or all 128: the index), with fraction 0 - what the word settles to [measured, `sv_emu.py dsp`: ENG one step -> 2A 86,
the kit word then 0x56]. Tests: `dsp` (DSP SAMPLE: all 16 = words 0..15, P9..P16 = 64 64 0 0 0 120 0 100; ENG turned).

### 1027d: an unknown stacked view no longer covers for good; 2B diagnostic

Hardware (rui1027c + the Pi host): after a USB replug at the Pi the SRC view stayed stock for good. TRK + YES still
worked, and leaving and re-entering SRC (even via TRIG) did not help, but a Rytm reboot did. The Pi log showed 29 0 1,
2A, whole frames with their 39, no 3A, and keepalives. Only "covered" fits: some stock view stacked after
SamplerLedView at the re-enumeration and stayed there [inferred; candidates by class name: ObSyncInProgressMenuView,
BlockerWindow, TimeoutView, OverlayWindow - 2B will name it].
Now a view after SamplerLedView covers the page only if its class is a known cover: MachineListView, TrackSelectionView,
PerformanceView and TempoMenuView [measured], and PopupWindow 0x401d6e18, TextWindow 0x401d6f84, SampleListView
0x401e70d4 and QuickPerformanceSelectionView 0x40230d44 [code: vtable after the typeinfo of that name]. A view of any
other class covers only for its first 3 s on top (60 ticks, counted from when the top view changed), so a transient
popup of an unlisted class still shows. A list without SamplerLedView still counts as covered.
Risk: a long-lived stock overlay of an unlisted class (not met in the walks tried) would be drawn over by the host's
frame after 3 s. The page underneath still works and leaving SRC shows it.

**2B (Rytm -> host, diagnostic)**: `F0 7D 52 54 2B 01 <state> <views> <vt0..vt4> <age> F7`
- state: bit 0 view on, 1 covered, 2 committed since the view's start or give-back, 3 host idle >= 1 s, 4 TRK + YES page
  open, 5 splash, 6 the frame shown.
- views: the list's length (9 on a plain SRC page).
- vt: the top view's vtable, vt0 << 28 | vt1 << 21 | vt2 << 14 | vt3 << 7 | vt4.
- age: ticks since the top view changed (capped at 127).
- Sent on every change of state or top view, and once a second while the SRC page is in the list. It goes behind the 29
  and ahead of the 2A, through the same try-lock.
- Tests [measured, `sv_emu.py`]: juno - the last 2B is 0x45, 9 views, SamplerLedView; list - a 2B names
  MachineListView with the covered bit set. rytm-emu's replug (--usb-host-gone) stacks no view, so the hardware case
  itself is not reproduced; the timed rule is checked only by the existing cover tests still passing.

## 1030: chord write-back (poly chord, proof of concept, emulator only)

Purpose: a chord played on the chromatic pads while live recording is stored in the Rytm pattern as p-locks the Sidecar
host can read back (rytm-teensy `docs/POLYPHONY.md` option (c), the "cheaper variant"). Stock records one note per step:
the last pad's [measured]. The host sees every pad on USB MIDI, works out the chord, and sends one write-back for the
step. The Rytm stores it with stock's own writers. The format does not change, and a stock OS loads the pattern (it
plays the root note and ignores the meaning of P13..P16).

**Messages** (host <-> Rytm; a command byte of its own, 0x28):

    host -> Rytm  F0 7D 52 54 28 01 <track 0..11> <root> <CHD> <INV> <SPR> <VOI> F7   (13 B)
    Rytm -> host  F0 7D 52 54 28 02 <track> <step | 7F> <status> F7                   (10 B)

Why 0x28: 0x30..0x3F are all taken by 0026 (host -> Rytm 34 36..3A 3C..3F, Rytm -> host 30..33 35 3B). The first
version overloaded the keepalive 3C by length, and the coordinator decided against that. 0x28 is used by no handler in
0021 / 0025 / 0026 / 0029 / 0030, nor by the host (rytm-teensy poly-fm `core/host_link.cpp`, `sim/protocol.py`)
[checked 2026-10-19]. 0022's router (rui=1) now passes 0x28 to 0026's mailbox along with 0x30..0x3F; the router's other
builds are unchanged.

- root: the 0x04's note unit (60 = the track default). CHD/INV/SPR/VOI: the coarse values of sound words 21..24
  (P13..P16), stored as value << 8. Their meaning is the host's (rytm-teensy poly-fm `core/poly.h`).
- status: 0 ok; 1 no step live-recorded on that track in the last 1 s (20 UI ticks); 2 the pattern's lock slots are
  full, nothing written; 3 not live recording, not a Sidecar machine on the track (0021's voice byte 7F) or track > 11.
  The step is 7F with status 1 and 3.
- A 28 of any other length is refused (rx_bad). A valid 28 counts as a host message for the 1 s timeout, as every
  valid one does. Keepalives (3C, 7 B or 13 B) get no reply [measured].

**Where stock records** [measured, rytm-emu rui1027 and rui1030poly, BD on 6-OP FM, CHRO, RECORD + PLAY]:
- A pad: the UI task's record-event handler (0x400a13ae, gated by `live_rec_active` 0x40036370(0x40181528())) calls
  `live_rec_trig` 0x400b45e0(this, track, note, vel, step, micro, len, -1). This is its only caller. It places the trig
  (`trig_place`), the note (`track_note_set` 0x400c070a), the velocity, the micro timing (micro + 64; zeroed when record
  quantise is on, test 0x400b5b7a) and the length. The step arrives already computed: a BD pad 0.8 s after PLAY at 127
  BPM gave step 7 and micro -9.
- A knob: `live_lock_rec` 0x400af6f6 takes the track's current step, places a trigless lock trig when the step has no
  trig, and calls `track_lock_set` 0x400c0520 at 0x400af7ca. SMPL knobs E..H on 6-OP FM gave sound words 21..24 with
  fine flags 1, 1, 0, 0.
- The stored copy: each lock change posts to the prio-2 task, which runs `lock_mirror_incr` 0x4000940c over the
  working pattern's stored slots (bank pattern i at 0x405c8f38 + 13101 (i + 1), +0x2091). That routine silently refuses
  a new (type, track) when used + cost > 71 [code]. The lock then exists only in the live array.

**How 0026 does it:**
- A detour at `live_rec_trig`'s entry (registry; 6 bytes, `linkw` + `moveq`, re-emitted) notes (track, step, UI tick).
- The MIDI task copies the request under a seqlock. The UI tick does the rest:
  1. the checks above (status 3, then 1);
  2. block = `pattern_track(pattern_active(project_singleton()), track)`, the lock pool at block +44, its live array
     (vtable +40) and its stored slots (+0x20);
  3. the slot count stock's mirror update makes: occupied slots, plus 1 (2 with the track's fine flag for that word) for
     each of words 21..24 without a slot yet, refused past 71 (status 2, nothing written);
  4. `track_note_set(block, step, root)`, then `track_lock_set(block, step, 21..24, value << 8, flag)`, where flag is the
     track's existing fine flag for the word, so a fine lock made by hand keeps its slot pair;
  5. the reply goes through the try-lock sender, and a busy sender retries on the next tick.
- The recorded trig itself stays stock's (velocity, micro timing, length). Only its NOTE changes, and the 4 locks are
  added. Nothing waits.

**Tests** [measured, `tools/emu/pc_emu.py rui1030poly all`, DTEMU_STRICT=1]:
- rec: the chord BD+RS+CH (60, 62, 68) recorded on step 7, then 28 1 0 62 2 1 1 3 sent 150 ms later. Reply 28 2 0 7 0.
  Live NOTE 0x3e and locks 0x200 0x100 0x100 0x300. A01 stored NOTE 0xbe and slots of types 12..15 for track 0 with
  2 1 1 3 on step 7. No other step written. On the next loop the step's 0x04 is (0x48, 62, P13..P16 = 2 1 1 3).
- status:
  - not recording: 3, nothing written;
  - SD (analog): 3;
  - sent 1.6 s after the pad: 1, the note stays 68;
  - 71 slots used: 2, nothing written;
  - 67 used: all four stored by stock's update, 71 used after it.
- keep: a 7-byte keepalive, a 13-byte 3C with the chord's bytes and a short 28 during recording: no reply, nothing
  locked.
- copy: FUNC + RECORD, A02, FUNC + STOP: A02's stored NOTE and 4 slots match A01's.
- save: power off (the firmware's handler writes the state to the card), cold boot on that card: live and stored NOTE
  and locks back, and PLAY gives the step's 0x04 with the chord.

**Limits / open:**
- Emulator only, not on hardware.
- A chord is written to the step the last pad recorded. A chord spread across a step boundary lands where that pad
  landed.
- The 1 s window starts at the last recorded pad.
- Undo is not handled (stock's undo record covers the trig, not 0026's note and locks).
- MIDI note-in live recording reaches the same `live_rec_trig` [inferred], so a host keyboard chord could use the same
  write-back.
- The meaning of P13..P16 on a Sidecar machine (records, value texts CHD/INV/SPR/VOI) is not part of this build. The
  stock page still labels them as the machine's page-2 knobs (6-OP FM: STA END LOP LEV).

## 1031: 6-OP FM's chord knobs and the MULTISAMPLE machine (emulator only)

**What the user sees.** On a 6-OP FM track the SMPL page's E..H read CHD INV SPR VOI, stepped list knobs with the
host's value texts (rytm-teensy core/poly.cpp `value_text`, sim/protocol.py `chord_value_text`): CHD OFF MAJ MIN SUS2
SUS4 7 MAJ7 MIN7 DIM AUG 6 MIN6 9 ADD9 MIN9 5, INV0..INV3, SPR0..SPR2, VOI AUTO 1..6; the stored value is the index, a
value beyond the list reads as its first entry (as the host's `idx()`: an old sound's STA 0 / END 120 / LOP 0 / LEV 100
read OFF INV0 SPR0 AUTO). A..D stay stock's (TUN FIN BR SMP). MULTISAMPLE is the machine list's last entry on every
track (machine 52, voice flag 0x30 = rytm-teensy core/machines.h `kMultiMachine`: the host plays it without
`msamp=voice:V`): SRC INST VEL LEV RTRG / ATK DEC SUS REL (defaults 0 127 100 0 64 64 64 64; INST one value a detent,
RTRG OFF/ON), SMPL TUNE FINE STRT LOOP / CHD INV SPR VOI (LOOP AUTO / OFF / ON in the host's zones 0..42 / 43..85 /
86..127). INST shows the number (no instrument names from the host yet).

**How.** 0021 (cave code, full) gains only the hooks: machine 52's engine entry = ext_render and its records (registry),
voice flag 0x30 in `us_flag_tab`, and `us_cubox` (.ush, a fixed 12 B {'CHRD', setup, steps} at 0x4001a3dc). For
machines 40 and 52 `us_page_record` forgets the user slots' page-2 set-up (`us.p2_slot = 0`), calls `setup(m)` and
answers the shared page-2 records (`us_p2rec`; 6-OP FM only E..H); `us_param_record` answers the same records; for a
record no slot owns `ext_steps_us` asks `steps(r)`. Without 0026 the pointers stay 0 and both machines keep stock's
SMPL page. 0026 (`cu_tick`, first ev_tick): names and looks of MULTISAMPLE's SRC records 398 443 399 400 401 402 406
407 (BT IMPROVED's five, DSP SAMPLE's word-19 copy unused since 2026-10-09, FUNC. GEN.'s last two), the box's pointers;
`cu_setup(m)` writes the eight shared records (names, looks, value text `cu_text`, ranges) unless they still hold ours
(labels compared); `cu_steps` gives 0029 the stepped modes (chords mode 2 with bit 10 = beyond the end reads entry 0,
new in 0029's `xf[]`; LOOP 3 zones; RTRG 2 zones; INST all 128). Machine 52's mask (every track) and names are 0026's
registry patches, so it is unlisted without 0026. With 0014 variants=1, BT IMPROVED (34) lists without knobs (records 398..402 are machine 52's).
.us1 room: `us_copy`, `us_zero`, `us_text_in` and `ext_vflag` moved to the free tails .extx .extz .exty and .extw.

**Tests** [measured, rytm-emu, DTEMU_STRICT=1]: `tools/emu/cu_emu.py TAG all` - FM's SMPL labels and group, knob E six
steps -> word 21 = 6, CHD range 0..15 under 0029; the texts at the stock words and at MIN/1/1/3 (PNGs); MULTISAMPLE
from the list (machine byte 52), its SRC and SMPL labels, defaults written by the choice, a BD pad's 0x04 with voice
byte 0x30 and P1..P8 = the defaults; RTRG -> 64, LOOP two steps -> 86, VOI from 100 -> 1..6; back to FM (labels follow),
to U1 (stock SAMPLE page).

## 1032: seq - the sequencer link (Sidecar sequencer MVP, Rytm side; emulator only)

Design and measurements: rytm-teensy `docs/SEQUENCER.md` (branch seq-research). The host half (core/seq, the remote
SEQ page) is rytm-teensy's; the byte layouts below were agreed with it and are mirrored in rytm-teensy
`sim/protocol.py`. 0022's router passes 2E and 2F to 0026 (rui=1), as 28. Everything here is off until the host sends
a 2E: a host that never does sees a stock rui1031 (no new message, no key or LED taken; `sq_emu.py stock`).

### Protocol (F0 7D 52 54 <cmd> <ver 1> <body> F7)

blk4 = the audio block counter 0x419ca2ac (1500 a second; 32 frames at 48 kHz) as 4 x 7 bits, MSB first (28 bits).

    host -> Rytm  2E 1 <mask lo7: tracks 0..6> <mask hi5: tracks 7..11> <flags> [<clock lo7> <clock hi5>]
                     the seq tracks (ticked in 2C, seq mode, live record refused); the optional clock mask: tracks
                     only ticked (2C), nothing else changes on them. flags bit 1: resync now; bit 0 reserved (0).
                     Any 2E turns the reports on (also mask 0); the first one after a hello gets a whole resync.
                     Forgotten at each hello (35) and when the USB port goes down: the host sends 2E after every 35.
                  2F 1 <page 1> <page 2> <page 3> <page 4>   the PAGE LEDs (panel LEDs 64..67, red only: "pgl" at the
                     end; 43 42 41 40 until 0.6.0's first image), palette 0..111 as 34, 7F stock's. Honoured while the host owns the LEDs (below).
    Rytm -> host  2C 1 <blk4> <n> {<track 0..11> <step 0..127> <len 1..127> <speed 0..6>} x n
                     the steps that start in that audio block: the track's own step (a 2x track sends two per 1x
                     step), the length it wraps at (the track's in per-track scale mode, else the pattern's; capped at
                     127), the speed index (0 2x, 1 3/2x, 2 1x, 3 3/4x, 4 1/2x, 5 1/4x, 6 1/8x). Only while playing.
                  2D 1 01 <state 0 stop / 1 play / 2 pause> <blk4>   TRANSPORT (continue = pause -> play)
                       02 <now 0..127> <next 0..127 | 7F>          PATTERN: the active one, the one after it (queued /
                                                                    chained; 7F the same); on a change and in a resync
                       03 <from> <to> <blk4>                       SWITCH: the block where the new pattern's step 0
                                                                    starts (sent before that block's 2C); stopped: when
                                                                    the active pattern changes
                       05 <mask lo7> <mask hi6>                    MUTES, bit t = track t (0..12)
                       06 <live 0/1> <grid 0/1>                    REC: live recording, GRID REC
                       07 <t2> <t1> <t0>                           TEMPO, BPM x 120 as 21 bits
                       08 <on 0/1> <track | 7F>                    SEQMODE (below)
                       09 <blk4> <play> <master step & 7F> <drops> POS: once a second while playing and in a resync;
                                                                    master step for display only (2C is exact), drops:
                                                                    2C ticks lost to a full queue (127 max)
                     A resync: 08, 01 (the state now), 02, 05, 06, 07, 09.

Seq mode: reports on, the selected track (0x41318982) in the mask and GRID REC on. Then, with the remote page closed,
T1..T16 (0x00..0x0F) and PAGE (0x84) are the host's (31, press and release; the release goes where the press went,
also after seq mode ends), FUNC (0x80) both sides' (stock keeps its combos, the host gets 31), and encoders A..H
(0..7) the host's while one of those trig keys is held (32, summed, FUNC flag). With the page open (the host opens it on
08 1) its catch mask (37) decides, as before. The host owns the trig LEDs (34) and the PAGE LEDs (2F) while the page is
open or seq mode is on: from the moment it takes them only a 34 / 2F sent after that counts (as 1026), and seq mode keeps
them across the page's open and close; when neither holds, every LED is stock's again (B4 with stock's last slot
colours). PAGE is caught, so FUNC + PAGE (SCALE) is not reachable on a seq track in GRID REC: leave GRID REC first.
RECORD, PLAY and STOP stay stock's. Choice: GRID REC on, not "always on seq tracks", so the stock UX (select the track,
GRID REC, edit) is the gesture and a seq track with GRID REC off plays and mutes as any track.

Live recording (RECORD + PLAY) writes nothing on a seq track: rec_trig's detour (1030) returns at once for it; the pads
still play and report their notes (0x04 / note-ons) as always, so the host records them on its own grid. Knob locks
while recording (`live_lock_rec`) are not refused (a lock with no trig on an empty seq track does nothing audible).

### How it is built

- **Step ticks.** A detour at `trig_fire`'s entry (0x4009a9bc, 8 B displaced): the sequencer clock 0x4009b048 (a
  software interrupt at level 2, 96 PPQN) calls it once per track per step, trig or not, at the track's tick 0, with the
  current-step byte, which is one step ahead (trig_fire schedules the step it is given for the next boundary [code]); the
  step that starts at that call is the previous-step byte 0x405c8cea + t [measured: the 0x04 trig reports of 6-OP FM on
  BD fall between the 2C of their step and the next; 2D 01's play block = the first 2C's, step 0]. `sq_fire` queues
  (block, track, step, length, speed) for the ticked tracks while playing (at STOP trig_fire is called once more with
  step 0: not reported) in a 32-entry ring (IPL 7 for the few stores; a full ring drops and counts).
- **Transport, switch and the send.** A detour at the clock's only exit (0x4009bf9e, `moveml; lea; rte`; since the core-ar2 port
  core-ar2's ev_seq_tick there, see "Three sites on core-ar2's routes" at the end): `sq_end`
  compares the transport (0x405c8c90, 0 / 1 / 2 [measured]) and the active pattern (0x405c8d04) with the last call's,
  queues 2D 01 at once; the active pattern is written a step ahead (trig_fire schedules the new pattern's step 0 while
  the old one's last step starts [measured: 30 blocks before step 15, 207 before the new step 0]), so 03 is queued by
  `sq_fire` at the first track's step 0 after the change (stopped: at once). Then it sends what is queued, the 2D first,
  then one 2C per block, by 0021's interrupt rules (no task holds the USB MIDI mutex 0x42f67a28, the sender's SysEx
  state 0x413db244 clear, the ring under 3800, 2 free requests) at IPL 5, so 0021's own sender in the audio interrupt
  (level 5) cannot cut in. What does not go waits for the next clock call (5 ms at 127 BPM). Cost: the exit hook
  measured at most 980 TIMER counts (~10 us at the 100 MHz bus clock) with three ticked tracks, 18 (~0.2 us) with
  nothing queued.
- **The UI tick (20 Hz).** `sq_tick` takes the 2E (seqlock), decides seq mode (GRID REC = the grid object's +360 while
  +353, the object at 0x419f28d8 [measured: 0x4003625c's argument; RECORD writes +360 at 0x400362ec]), polls next pattern
  (0x412f3e91, BE word [measured: 1 / 4 after BANK + T2 / T5]), live record (`live_rec_active`), tempo (0x40287c9c),
  mutes (0x407c23c3, BE word) and sends the 2D through 0026's try-lock, in a fixed order, the rest at the next tick.
  `pg_tick` paints / restores the PAGE LEDs through the UART8 writer's detour (1026), which now also follows LEDs 40..43 (64..67 and TRIG's 38 since "pgl").

### Tests [measured, rytm-emu, DTEMU_STRICT=1]: `tools/emu/sq_emu.py TAG all`

- `ticks`: BD 16 steps 1x, SD poked to 32 steps 2x, CH on the clock mask: 2D 01 1 in the block of the first ticks (step
  0); BD 0..15, 0, 1.. (len 16, speed 2) every 177 blocks (+-2, 127 BPM), SD 0..31 (len 32, speed 0) every 88-89, CH
  as BD; no other track; nothing after STOP; no drop.
- `switch`: BANK_A + T2 at step 7: 02 0 1, then 03 0 1 at the block of the new pattern's step 0 (16 ticks after PLAY),
  sent before that block's 2C, then 02 1 7F (and 07: A02's own tempo).
- `pause`: 01 0, 1, 2, 1, 0; the steps continue across the pause (one long gap, no restart).
- `mode`: GRID REC on BD: 08 1 0, 06 0 1; T1 held + A 3 x +2 -> 31 T1, 32 0 +6; T5; PAGE; FUNC (both); 34 + 2F paint
  T1..T16 and PAGE 1..3 (page 4 7F stays stock's); BD's live track unchanged (stock writes trigs for the same keys,
  `stock`); GRID REC off: 08 0 7F, T9 stock's, every trig and PAGE LED as in the base.
- `stock`: no 2E: no 2C / 2D / 31 / 32; GRID REC + T1 / T5 write BD's trigs; 1.5 s of play with three seq tracks leaves
  the sequencer's state (0x405c8c90..0x405c8d40) identical to stock's, and the other reports identical (but the hello
  repeats and 2B's idle bit, which any host message moves); a 2E for SD with BD selected: no seq mode.
- `rec`: RECORD held + PLAY, pads BD and SD: 06 1 0 while live; BD's live track unchanged (rec_trig refused once), SD
  recorded as stock.
- `state`: the resync's order, tempo 15240 (127.0), MUTE + SD -> 05 02 00, flags bit 1 -> a second resync, 09 while
  playing.
- `hello`: a host brown-out and re-enumeration (`--usb-host-gone`): ticks before, none after the new hello, reports off.

### Not in 1032

Mod B (POLYPHONY.md 5: the analog AMP / filter held open on seq tracks, at the transport entry 0x4007a538) is not built.
Until it is, a seq track needs **one stock trig with AMP ATK 0 / DEC INF** (e.g. step 1, GRID REC off, or before marking
the track) so the analog chain stays open for the Sidecar's audio; 2C ticks do not need any trig. The phase-2 hooks
(copy / paste / clear, SCALE, reload / save reports: 2D 04 / 08-EDIT in SEQUENCER.md) are not built either; 2D's kind
08 is SEQMODE here, the edit report will take another kind.

All suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us) pass under DTEMU_STRICT=1 with rytm-emu poly-chord's
dtboot after its event fix (2026-10-20): dtboot dropped an event whose clock the CPU had already passed (it stops at
block boundaries, so an event at the same clock as the one before, or at a status-line boundary, could be skipped);
1032's extra code moved those boundaries and pc / rui lost a pad release, a STOP and a host 28 that way.

## 1033: seq2 - the analog pin (Mod B), edit reports, SCALE, pattern dirty (Sidecar sequencer phase 2; emulator only)

rytm-teensy `docs/SEQUENCER.md` ("Built: phase 2") and `docs/POLYPHONY.md` 5 (Mod B). Wire format mirrored in
rytm-teensy `sim/protocol.py`. Off until the host sends a 2E, as 1032: a host that never does sees rui1031.

### Protocol additions (F0 7D 52 54 <cmd> <ver 1> <body> F7)

    host -> Rytm  2E 1 <mask lo7> <mask hi5> <flags> [<clock lo7> <clock hi5> [<pin lo7> <pin hi5>]]
                     7 bytes: the pin mask, more tracks pinned (the host's poly tracks); every seq track is pinned unless
                     flags bit 2. 3 / 5 bytes as 1032 (pin = the seq tracks).
                  46 1 <silent lo7> <silent hi5>   the pinned tracks on which nothing of the host's sounds: VCA closed
                     (stock's decay record) until a 46 without them (one start, then held). 0022's router passes 46.
    Rytm -> host  2D 1 04 <track 0..11 | 7F> <len lo7> <len hi7> <speed> <mode> [<chg lo7> <chg hi7>]   SCALE: the
                     working pattern's track lengths (+0x2c5) and speeds (+0x2c7), the pattern's master length
                     (+85683), speed (+85690), mode (+85689) and change length (+85685, 7F only); polled at 20 Hz, on a
                     change and in each resync (13 reports)
                       0A <op> <pattern> <track | 7F> <ok> <src> <a0> <a1> <a2>   EDIT (below)
                       0B <pattern>                DIRTY: the working pattern's bytes changed (at most every 200 ms)
                       0C <held 0/1>               FILL: the FILL key (0xb2), seen in ev_key; stock keeps it
                     The 02 PATTERN report keeps the playing pattern until its 03: the active-pattern byte moves a step
                     before the switch (1032 reported the new one up to a step early).

### The analog pin (Mod B)

A detour at the voice frame sender's entry 0x4007a538 (`lea; moveq`, 6 B; registry). Every block path calls it with the
control frame 0x800063c0 after the filter and amp consumers wrote it; other callers pass other buffers, which are left
alone. `pin_frame`, per physical voice v whose owner track (0x40290dd8[v], the amp consumer's own table) is pinned:

- amp records +168+8v / +232+8v: the first block stock's trig record at ATK 0 (`4000007f`, `b0000000 | rate`), then stock's
  ATK-0 hold (`0000007f`, `30000000 | rate`) every block: every stock retrig's start command is masked, the envelope
  held at 127. The encodings are the consumer's own [code: 0x40109ae2..0x40109b9c]; the firmware clears the mode byte
  after each send, as on its own records [measured];
- filter record +296+8v: first word 0 (stock's ENV 64: no envelope) [measured POLYPHONY.md 5.1];
- velocity: the track's velocity word 0x800067c4 + 2t is set to 0x7f00 after the frame went out, so the consumer's next
  VCA words +10/+26 are velocity 127's; in a trig's own block the VCA words are rescaled x 0x7f00 / vel first. An
  empty track (velocity word 0, VCA 0 [measured]) gets an open VCA from its second pinned block;
- silent (46): stock's decay record (`00000080`, `b0100000 | DEC 40's rate`) every block; not silent again: one start;
- unpinned (the mask, a hello, a shared voice's owner moving to an unpinned track): the decay until stock starts the
  voice again (a record with the start command).

OVR, FRQ, RES, the filter type, level, pan and sends stay stock's. The hook costs at most 238 TIMER counts (~2.4 us) with
one pinned voice [measured]. rytm-emu's analog model now takes the frame as sent (its `voice_frame_sent` hook at
0x4007a598, rytm-emu seq-p2): it read the live frame, between the consumers' and the pin's writes.

### Edit reports

Each stock edit function is wrapped by a detour at its entry (`linkw` + the next instruction, 8 B, elek_size 8;
registry): ed_X_det calls it through ed_X_orig (the displaced bytes, then a jmp past them) with six argument words copied,
then `ed_report(op, arg1, arg2, d0)` queues 2D 0A and marks the pattern dirty; the caller gets d0 back. The UI tick sends
the queue (24 entries since 0.6.0 round 3, 8 before; a full queue drops and counts) through 0026's try-lock after 1032's reports.

| op | function | gesture |
|---|---|---|
| 1 COPY PAT / 2 PASTE PAT / 3 CLEAR PAT / 4 UNDO PAT | 0x400abde0 / 0x400abff6 / 0x400ac11c / 0x400abec0 | FUNC + REC / STOP / PLAY outside GRID REC |
| 5 COPY TRK / 6 PASTE TRK / 7 CLEAR TRK / 8 UNDO TRK | 0x400c2efc / 0x400c4754 / 0x400c494a / 0x400c3808 | GRID REC, FUNC + REC / STOP / PLAY |
| 9 COPY PAGE / 10 PASTE PAGE / 11 CLEAR PAGE / 12 UNDO PAGE | 0x400c4620 / 0x400c3342 / 0x400c444e / 0x400c35fa | GRID REC, PAGE held + FUNC + ... |
| 13 COPY TRIGS / 14 PASTE TRIGS | 0x400c4acc / 0x400c396a | GRID REC, trig held + FUNC + REC / STOP |

pattern = the working pattern (0x405c8d04), track = the selected one (7F for pattern ops), ok = the function's result
byte, arg = the undo kind (1 clear, 2 paste) for the undo functions, 1 for CLEAR PAT (below), else 0. Stock calls the undo function first on
every paste and clear: ok 0 (nothing undone, the paste follows) or ok 1 (undone, no paste): the host undoes on ok 1.
The page index is not located (arg 0).

Seq mode: the trig keys and PAGE are the host's, so stock's page and trig ops cannot happen on a seq track. A host-held
trig (or PAGE) + FUNC + RECORD / STOP / PLAY is caught instead (press and release eaten) and reported with src 1: ops
13 / 14 / 15 (copy / paste / clear the held trigs, arg = their mask) or 9 / 10 / 11 (the host's page); stock does nothing.
FUNC + RECORD / STOP / PLAY without a held key stays stock's (the track ops, reported). FUNC + PAGE is stock's again in
seq mode (PAGE with FUNC held is not caught): SCALE is reachable on a seq track in GRID REC.

### Pattern dirty, the dump

A rolling checksum of the working pattern's 85 760 bytes, 4 KB a UI tick (a pass in 1.05 s); a changed chunk or an
edit report sets dirty; 2D 0B goes out at most every 4 ticks. The host refetches the pattern by the stock SysEx dump:
request `F0 00 20 3C 07 00 64 01 01 <n> 00 00 00 05 F7` with n = the active pattern (2D 02): its answer is the working
buffer as edited, saved or not; `0x80` (the community's working-buffer number) answers the same, but 0x80 is not a MIDI
data byte and a byte-stream MIDI path cuts the SysEx there (rytm-emu's link did). The answer `F0 00 20 3C 07 00 54 01 01
<pattern> 00 <00 00 00 05: the record's header> <13097 B 7-bit packed> <checksum hi lo: the sum of the bytes from
<pattern> up to it & 0x3FFF> <length hi lo: size - 10> F7`, 14988 bytes, the record 13101 B [measured: sq_emu.py fetch;
an unsaved trig is in it; while playing with a seq track no tick is dropped].

### Tests [measured, rytm-emu seq-p2, DTEMU_STRICT=1]: `tools/emu/sq_emu.py TAG all` (1032's + these)

- `pin`: 2E BD, no trig anywhere: BD's records held (`0000007f` + the hold), filter word 0, velocity 0x7f00, VCA open
  (0 in the base), SD untouched, one start, the hook under 20 us; BD on 6-OP FM with a sine into its Overbridge input:
  the analog mix silent stock, RMS 0.075 pinned; 46 BD: the decay record, `closes` 1; 46 nothing: a second start; 2E
  mask 0: closing (decay); a host brown-out and new hello: the pin forgotten.
- `pinvel`: velocity-32 notes (9D 24 20): stock VCA 0x0cc4, pinned 0x32a9 (as sent, never dipping at a velocity-32 or -64
  trig: DTEMU_FRAME_TRACE); the pin mask without a seq track; BD on 6-OP FM pinned: its 0x04 still velocity 32; flags
  bit 2: stock's VCA.
- `edits`: pattern copy, the paste's undo check (0), paste, UNDO PASTE (1, kind 2), the clear's check (0, kind 1), clear;
  GRID REC: track copy / paste / clear with their checks, page copy / paste with its check, trig copy / paste.
- `seqedit`: seq mode on BD: T1 + T3 held + FUNC + REC -> 13 src 1 mask 5, T2 + FUNC + STOP / PLAY -> 14 / 15 mask 2, PAGE
  + FUNC + REC -> 9 src 1, FUNC + REC alone -> stock's 5; no stock change in BD's track; FUNC + PAGE: stock's SCALE (no
  31 PAGE), DOWN x 2 -> 2D 04 BD 15, 14.
- `scale`: the resync's 13 reports (SD poked to 32 steps at 2x reported so; the pattern: mode 1, chg 16).
- `dirty`: none in 3 s of play; a trig placed in GRID REC: 0B 00.
- `fetch`: the dump answer's layout, checksum and length rule while playing; no tick dropped; an unsaved trig in A01's
  answer, 00 and 80 the same bytes.

All suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us) pass under DTEMU_STRICT=1 with rytm-emu seq-p2.

### Not in 1033

Swing is not located (the 1.73 TEMPO screen shows BPM only; the swing menu reads byte +5 of an object the pattern's
vfunc returns [code]): the host keeps its own swing per track. A latched FILL is not followed (the key only). Page clear
was not run (its function is wrapped by its code address). The page index of stock page ops is not located (arg 0; on
seq tracks the host's own page is used). Hardware listening is mandatory before relying on the pin (clicks at the start
command, the open voice's noise floor, the close record's speed).

## 1034: WAVETABLE and GRANULAR (emulator only)

**What the user sees.** WAVETABLE (machine 46, voice flag 0x28) and GRANULAR (47, 0x38) on every track's machine list,
after DSP SAMPLE (so DAISYSP and MULTISAMP move two entries down). Names, looks, defaults and texts are the host's
(rytm-teensy docs/WAVETABLE.md 6, docs/GRANULAR.md 5):
- WAVETABLE SRC: TBL POS WARP AMT UNI SUB CUT RES (defaults 0 0 0 0 0 0 64 0; WARP OFF SYNC PWM FM, 4 zones); SMPL: ATK
  DEC SUS ENV / CHD INV SPR VOI (MULTISAMPLE's chord knobs).
- GRANULAR SRC: SRC POS SPRY SIZE DENS PRND REV WIN (defaults 10 0 20 64 64 0 0 0; SRC IN MAIN BD SD RS-CP BT LT MT-HT
  CH-OH CY-CB PAD BELLS for 0..11, a number above; WIN HANN TRI TUKEY PERC, 4 zones); SMPL: ATK REL HOLD ANIM / CHD INV SPR
  VOI (integ-0.3: HOLD 0..119 reads v x 99 / 119, 120..127 FRZ; ANIM 0 OFF, then 8BAR 4BAR 2BAR 1BAR 1/2 1/4 1/8 1/16 by
  16s; both continuous).
TBL is a number. The page-2 defaults in the tables (WAVETABLE 0 64 100 64, GRANULAR 10 60 0 0) are the records'; as for
MULTISAMPLE, a machine choice keeps the sound's sample words 17..24 (stock's set_machine writes only P1..P8).

**How.** No parameter records are free, so the three machines share MULTISAMPLE's SRC records (cu_src). The tables are
per machine (`cu_tab`: cu_srck / cu_p2k MULTISAMPLE, cu_wtk / cu_wtp2k, cu_grk / cu_grp2k; P11 / P12 of GRANULAR may
change with the host's ANIM). `cu_src_setup(m)` writes the eight records as m's (descriptor look and text, names, group,
range, default, and the machine field +0x00 = m, which US_COMMIT's drain compares) and copies machine 52's eight ids of
sound_param_id_for_index's table (0x413db5fc, built at boot from the machine fields) to 46 and 47. It runs from
`cu_setup` (0021's us_page_record for the selected track's machine, every UI tick) and from `cu_prep`, called by a
detour at set_machine's entry (0x400bd14e, `cu_setm_det`), so the machine's own defaults are written by the choice.
`cu_text` and `cu_steps` read the set the records hold (cu.p1m / cu.p2m). Names and masks: registry patches (cu_wt_name,
cu_gr_name, ...).

**Limit.** The shared records hold one machine's set at a time (the selected track's): a MIDI CC or a queued knob
commit for another track on a different one of the three machines lands where the record's machine field is that
track's machine only.

**Tests** [measured, rytm-emu, DTEMU_STRICT=1]: `tools/emu/cu_emu.py TAG wt gr swap` - each from the list (machine byte
46 / 47), SRC and SMPL labels and group, the records' machine field, 46's / 47's ids = 52's, P1..P8 = the defaults, a BD
pad's 0x04 with 0x28 / 0x38 and the defaults; WARP / WIN turned to a zone's low end, HOLD and ANIM turned (PNGs: SYNC, HANN, HOLD 37 -> 30, ANIM 4 -> 8BAR);
GRANULAR -> WAVETABLE -> MULTISAMPLE: each choice's labels and defaults.

## 1036: FUNC + LFO's SEQ page, p-lock keys in seq mode, the SRC view's pushes, source names (47), parameter writes (48) (emulator only)

Tags as above; [measured] = rytm-emu seq-p2, rui1036, 2026-10-20, DTEMU_STRICT=1. No hardware. Host half: rytm-teensy
`seq-ux` (docs/SEQUENCER.md "Built: seq-ux"; the wire in sim/protocol.py).

(1037 moved this gesture to TRK + TRIG and gave FUNC + LFO back to stock: "1037" below.)

**FUNC + LFO** opens the remote page on the Sidecar's SEQ page of the selected track (0x41318982). Stock 1.73's FUNC +
LFO is the same as LFO alone (the stock LFO page), and FUNC alone changes nothing on the main screen [measured, the stock
image]. So, as with TRK + LFO, 0026 takes the gesture: the LFO press and release reach neither stock nor the host, and
FUNC stays with whoever it went to. The 30's page byte carries the track:

    F0 7D 52 54 30 01 <0x10 + track> <on 1> <reason 0 user> F7     page 16..27: the SEQ page of track 0..11

When the page is already open (TRK + YES), FUNC + LFO sends the same 30 again and the page stays. Once FUNC + LFO has
sent the page there, FUNC + LFO again leaves (30 0 0 3, as TRK + YES does). TRK + LFO afterwards is the LFO page again.
An old host opens its SIDECAR page (it ignores the page byte). If the track is no seq track, the host asks whether to
make it one (rytm-teensy docs/SEQUENCER.md). [measured, `sq_emu.py funclfo`: 30 10 1 0, then 30 0 0 3; LFO never in a
31; the screen after leaving is the screen with no gesture; SD selected: 30 11; with the page open: 30 0 1 0, 30 10 1
0, 30 0 0 3; LFO alone afterwards is stock's LFO page]

**Seq mode, page closed, a trig held:** the page keys TRIG SRC SMPL FLTR AMP LFO (0x30..0x35), FX (0x10), NO (0x45)
and the encoder pushes (0x70..0x77) go to the host (31 down / up; the release goes where the press went: `sq.down`).
Stock does not get them: its page would open showing the sound's own values, and the turns under a held trig are the
host's anyway. These keys are the host's p-lock gestures (hold trig + SRC + turn = locks on the held steps; NO = clear
them; a push = clear that knob's lock). With the page open, its catch mask already routes them (they are in the SEQ
page's mask). FUNC + LFO with a trig held still opens the SEQ page. Without a held trig the keys stay stock's.
[measured, `sq_emu.py lockkeys`: T1 held, then SRC NO PUSH_A SMPL FLTR AMP FX LFO each down / up, and the turns A +6 /
B -2, all reach the host; the screen and BD's track are as in the run without them; FLTR after the release is stock's
FLTR page]

**The SRC view's pushes (31, nothing caught):** while the 1027 SRC view is on (a Sidecar track's stock SRC page), an
encoder push is reported as `31 01 00 <0x70..0x77> <down>` at its press and at its release, and stock still gets it.
The host keeps its source list (GRANULAR SRC, WAVETABLE TBL, MULTISAMPLE INST) open while P1's push is held.
[measured, `sv_emu.py push`: PUSH_A and PUSH_C down / up reported; screen and kit as in the run without them; on FLTR
no 31]

**Source names (47, host -> Rytm):**

    F0 7D 52 54 47 01 <list> <replace 0/1> <total 0..127> {<slot> <13 name bytes>} x 0..8 F7
    list 0 GRANULAR SRC, 1 WAVETABLE TBL, 2 MULTISAMPLE INST

The layout is 16 / 17's (JUNO, FM) with the list byte in front. 9 characters are kept per name (0021's JN_NAME), for
128 values, 3.8 KB in the area's .bss. cu_text gives those knobs (text kinds 9 and 12) the name of entry
min(value, total - 1). With no list (total 0), GRANULAR keeps its own IN MAIN BD .. BELLS texts and TBL / INST show the
number. Value texts are read by the stock page, its p-lock display and the bottom bar alike. Malformed (a list > 2, a
length that is not 3 + 14 n): rx_bad, names kept. [measured, `sv_emu.py names`: BD on GRANULAR, 4 names, SRC turned to
11: the page shows DRONE (sv_names.png) where the run without the list shows 11]

**Parameter write (48, host -> Rytm; the answer Rytm -> host):**

    host -> Rytm  F0 7D 52 54 48 01 <track 0..11> <param 0..15> <value 0..127> [<fraction 0..127>] F7
    Rytm -> host  F0 7D 52 54 48 01 <track> <param> <status 0 written / 1 refused / 2 no such parameter> F7

The MIDI task queues it (8 entries; a full queue drops and counts). The UI tick applies it as a knob turn does, through
0021's us_set path: SET_PARAM 0x4011f3fa (the live copy, container index 9 + param) and kit_param_changed 0x4003355c
on the KitBank (0x40194618()) with the record sound_param_id_for_index 0x40007028(9 + param, machine). The bank's drain
then writes the kit word and the project's copy (saved, kept over a power-off). Limit (1034): MULTISAMPLE, WAVETABLE
and GRANULAR share their SRC records. The drain keeps a record of the track's machine only, so a P1..P8 write to such
a track is refused (status 1) unless the records are set up for its machine (the selected track's machine). The host
keeps its own override then (rytm-teensy gr::pick). [measured, `sv_emu.py names`: 48 0 0 2 -> BD's kit word 0 =
0x0200, answered 48 1 0 0 0, the SRC view's 2A reports P1 = 2]

0022's router (rui=1) now also passes 47 and 48 to 0026 (46..48). The router's other builds are unchanged.

Tests [measured, DTEMU_STRICT=1]: `sq_emu.py rui1036 funclfo lockkeys` and `sv_emu.py rui1036 push names`, plus every
suite (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us) under DTEMU_STRICT=1. End to end with the real core as the
host (rytm-teensy `sim/seq_e2e.py ux lock`): FUNC + LFO on BD (6-OP FM) shows the make prompt on the Rytm's screen, YES
makes it a seq track, hold T1 + SRC + B / G shows LOCK SRC with the locked knobs marked, and a CY pattern with LEV
locked on steps 5 / 13 plays them at 12 / 100 of the others.

**Build rui1036** (rui1035's mods and parameters): `build/b.sh rui1036`; verify PASS.

### 1036b: UP + T1..T5, the Pi display's pages; the selected track for its VOICE view (49)

The user asked for a MegaCommand-style way to drive the whole Pi touchscreen from the Rytm: hold a key, press T1..T5 to
switch the display's page.

**Which combo is free [measured, rytm-emu, the stock 1.73 image (rled_stock), 2026-10-20]:** for 30 hold keys, the
probe compared two runs: the key held alone, and the key held + T3 + T5. It compared the screen, the working pattern,
the sequencer state, the next pattern, the kit and the active kit, the selected track, the mutes and every LED, on the
main screen and in GRID REC (UP and DOWN also on the FLTR page and in CHRO and MUTE mode).

- FUNC + trig: a no-op on the main screen, but in GRID REC it changes the pattern (a stock function).
- PERF and SCNE: open their own screens when pressed.
- CHRO: changes the pads' mode.
- PAGE + trig: seq mode's page select (1032).
- SRC + trig and FX + trig: the lock pages' keys (hold trig + SRC; the other order would collide).
- Every other key (TRK, MUTE, YES, NO, the BANKs, TEMPO, FIX, RTRG, FILL, QPER, SONG, CHAIN, PLAYMODE, GLOBAL, SAMPLER, the
  page keys) changes the result of the trig or the LEDs.
- **UP and DOWN** (the arrows) + trig leave exactly what the trig alone leaves, in every context tried, and the arrow
  alone changes nothing on the main screen or in GRID REC.

UP was chosen (up to the display). The cost: in a menu the arrow moves its cursor once, as it always does. FUNC + pad 1..5
were not needed.

**What 0026 does:** with UP held (whoever got its press), T1..T5 are eaten, press and release; no trig is placed and
nothing goes to the host's seq keys. Each one sends:

    Rytm -> host  F0 7D 52 54 49 01 01 <page 1..5> F7     1 HOME, 2 SEQ, 3 PAT, 4 VOICE, 5 SET

**The selected track (for VOICE and the touchscreen's follow):** polled every UI tick, sent through the try-lock after the
first hello, behind everything else:

    49 01 02 <track> <machine 0..52> <name 12 B>           on a track or machine change and after each hello
    49 01 03 <track> {<value 0..127> <label 4 B>} x 8      P1..P8 of the active kit's sound (kit words 0..7) and the
                                                           records' short names; on any change and after each hello

The long names come from the machine table (0x401befa4 + 8 m, long then short; 0026's own names for 46, 47 and 52 by
registry patch) [code]. Each label is the record's short-name pointer (+0x30, which cu_knob sets), the record from
sound_param_id_for_index(9 + k, m). An analog track sends its own names too (BD PLASTIC: LEV TUN DEC TYP MOD SWT SWD TIC
[measured]).

Tests [measured, `sq_emu.py rui1036 disp`]:
- UP + T1 / T2 / T5 -> 49 1 1 / 2 / 5. In GRID REC, BD's track is as in the base and no 31 is sent.
- 49 2 0 21 "BD PLASTIC", then TRK + SD -> 49 2 1 2 "SD HARD". 49 3 carries BD's values and labels.
- Turning knob B sends a 49 3 with the moved value.

## 1037: TRK + TRIG opens the SEQ page (FUNC + LFO stock's again); trig held + YES is the host's step preview (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1037, 2026-10-21, DTEMU_STRICT=1. No hardware. Host half:
rytm-teensy `song-mvp` (docs/SEQUENCER.md "Built: rui1037").

**Why:** the user asked for TRK + TRIG instead of FUNC + LFO (TRK + key is already the Sidecar's family: TRK + YES, TRK +
LFO), and for the stock FUNC + LFO back.

**Stock 1.73 binds nothing to TRK + TRIG [measured, `rled_emu.py stocktrktrig`, the stock image (rled_stock: a fresh
card, the startup dialogs answered)].** Four runs per context, on the main screen, in GRID REC (T1 / T5 placed) and on
the TRIG page: no key, TRK alone (held 0.3 s), TRIG alone, TRK held + TRIG. Compared at the end: the screen, every LED's
four colour slots and the selectors, the working pattern's 12 tracks (A01 live, 0x407dd8e3, 917 B a track), the
sequencer's state (0x405c8c90..+0xB0), the selected track (0x41318982) and the kit words (0x800067b0..+16).
- TRK alone changes only LED 55's slot 1 (0x52 -> 0x0f; TRK's own LED [inferred]), in every context.
- TRIG alone opens the TRIG page (the screen, the selectors, LEDs 38 / 39); on the TRIG page it changes the screen.
- TRK + TRIG leaves exactly what TRIG alone leaves, plus TRK's LED 55: nothing of its own.

So 0026 takes TRK + TRIG exactly as 1036 took FUNC + LFO; the code is the same block with the key and the modifier
swapped:

    TRK held (whoever got its press) + TRIG (0x30): 30 01 <0x10 + track> 01 00   the SEQ page of the selected track

TRIG's press and release reach neither stock nor the host; TRK stays whose it was. With the page open (TRK + YES) it
sends the same 30 again and the page stays; once TRK + TRIG has sent the page there, TRK + TRIG again leaves (30 0 0 3).
TRK + LFO afterwards is the LFO page again. The block sits before seq mode's held-trig keys, so with a trig held TRK +
TRIG still opens the SEQ page, and hold trig + TRIG without TRK stays the host's lock key (TRIG's lock page). The wire is
unchanged, so every host since 1036 works as before. FUNC + LFO has no 0026 code any more: stock's LFO page, and in seq
mode under a held trig the host's LFO lock key like LFO alone. [measured, `sq_emu.py trktrig`: 30 10 1 0 then 30 0 0 3, no
31 TRIG, the screen after leaving = no gesture; SD selected: 30 11; with the page open: 30 0 1 0, 30 10 1 0, 30 0 0 3;
TRIG alone afterwards is stock's TRIG page; FUNC + LFO: no 30, no 31 LFO, the screen LFO alone leaves (the stock LFO
page)]

**Trig held + YES: the host's step preview.** In seq mode (a Sidecar seq track selected, GRID REC on) with the page
closed and a host trig held, YES (0x44) joins the held-trig keys (the page keys, NO, the pushes): 31 down / up to the
host, the release where the press went (sq.down), stock gets neither. The host plays the held steps' notes
(rytm-teensy core/seq preview). With the page open YES is in every page's catch mask already (core/ui/remote.cpp
kCatchKeys), so no mask change.
- **What stock 1.73 does with trig held + YES [measured, `rled_emu.py stockyes`, the stock image]:** in GRID REC on the
  main screen and on the TRIG page, and outside GRID REC: T1 held + YES leaves what T1 held alone leaves, plus what YES
  alone leaves. YES alone changes one word, 0x405c8d20: 0 -> 0xffffffff (meaning not known), nothing else in the list
  (no screen, no LED, no trig). So stock has no trig preview or other function on this combo, and nothing is lost.
- **Only on Sidecar seq tracks:** seq mode needs the selected track in the host's 2E mask, so on any other track a held
  trig is stock's and so is YES [measured, `sq_emu.py yes`: SD the seq track and BD selected, T1 + YES: no 31, BD's track
  and the screen as with no 2E]. Without a held trig YES is stock's in seq mode too [measured: no 31 YES, the screen as on a
  Rytm with no seq tracks]. TRK + YES (the page in / out) still wins over a held trig (it is checked first).

Tests [measured, DTEMU_STRICT=1]: `rled_emu.py rui1036 stocktrktrig stockyes` (the stock image; the tag only names the
harness's symbols), `sq_emu.py rui1037 trktrig lockkeys yes` (lockkeys now also TRIG and YES under T1, TRK + TRIG with T1
held -> 30 10, FUNC + LFO with T1 held -> 31 LFO and no 30), and every suite (cu frz fxin mrep pc rled rui sfu sfx sp sq sv
td us). End to end with the real core as the host (rytm-teensy `sim/seq_e2e.py ux preview`, SEQ_TAG=rui1037): TRK + TRIG
on BD shows the make prompt; CY with a chord on step 1, GRID REC, T1 held + YES: the chord in the host's render with the
Rytm stopped.

**Build rui1037** (rui1036's mods and parameters): `build/b.sh rui1037`; verify PASS.

## 1038: source banks for GRANULAR / WAVETABLE / MULTISAMPLE, the bank list, UP + T6..T10 (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), 2026-10-21, DTEMU_STRICT=1. No hardware. Host half: rytm-teensy
`banks` (docs/SRC-BANKS.md, the full design and the host's pool model).

**The word.** GRANULAR SRC, WAVETABLE TBL and MULTISAMPLE INST (P1, the shared record 398) hold one 14-bit value:
index 0..127 in the integer byte, bank 0..7 (A..H) in the fraction's top 3 bits: `word = index << 8 | bank << 5`. On the
wire (03 / 04, 2A, 48) that is `hi = index`, `lo = bank << 4`. A word whose bank bits are 0 is bank A, so every existing
kit and project reads as before.

**The four checks before building (design note section 5), and what they changed:**
1. *A coarse knob's step and the fraction.* Stock keeps it [measured, rui1037 image, BD on GRANULAR, the word set to
   0x05a0 by 48: knob A +8 x 3 -> 0x07a0, -8 x 3 -> 0x03a0, the SRC record continuous]. 0029's stepped path (mode 3, all
   128: MULTISAMPLE INST in 1037) clears it [measured: 0x05a0 -> 0x0600 / 0x0400]. The record's fine flag (+0x14) does not
   change the knob's step [measured: poked to 1, the same 0x07a0 / 0x03a0]; the step is the look's. So 0029 got a keep
   rule (below) and all three knobs use it, one index a detent.
2. *A fine-flagged lock over a power-off.* With the flag, a lock made by knob A with T1 held in GRID REC saves P1's slot
   (type 0, track 0, the index) followed by the fine slot (0x80 0x80, `word >> 1 & 0x7f` = 0x50), and after the power-off
   handler and a cold boot on that card the live lock is 0x05a0 again [measured, rui1037 with the flag poked, and
   rui1038 `bk_emu.py lock`]. Without the flag only the index slot is saved (7 bits) [measured]. The per-track flag byte
   (+5632 + k of the live lock block) is set by track_lock_set from the record's flag [measured: 1 for k = 9].
3. *What stock sends on MIDI.* Nothing in the base (ENCODER DEST INT). With PARAM OUTPUT NRPN and ENCODER DEST INT+EXT
   (rytm-teensy sim/song_e2e.py's walk) every knob sends NRPN with MSB = the integer and LSB = the fraction's top 7 bits:
   STA (fine) 1:12 6 0 / 38 4, TUN 1:8 0x42 / 0, GRANULAR SRC (word 0x07a0) 1:0 7 / 0x50, flag or not [measured, DIN and
   USB alike]. **This corrects the design note's [inferred] "CC = index only, bank lost": in NRPN mode the bank is on
   the wire (LSB >> 4); only CC mode (CC 16) carries the index alone.** The host still records SRC from its own 14-bit
   reports (the user's rule), never from CC / NRPN.
4. *The display.* The page and the bottom bar show the name (bank F's names from 47: the name; none: `F002`; index 0 of
   B..H: `OFF`), never index.fraction [measured, `bk_emu.py text`, bk_text-*.png].

**The record and the knob.** cu_knob gives P1's record (only it: `CU_KEEP`, bit 11 of the steps word) the fine flag
(+0x14 = 1) and the range 0..0x7fe0 (bank H's 127 passes: 48 127 <H> -> 0x7fe0, a turn up keeps it, down 0x7ee0
[measured, `range`]). cu_steps answers 0x380 | 0x800 for the three P1s: 0029 mode 3 (all 128) plus keep. In 0029
(`sfu.c`, `xk[]` appended): x_knob carries the word's fraction bits 0xe0 into the knob's value (so the value text knows
the bank), x_half keeps them, and the set's write and lock-set (sfu_s_write, sfu_s_lset) store `index << 8 | the stored
word's (or lock's) 0xe0`, whatever the knob arithmetic did to the fraction; the range is (N - 1) << 8 | 0xe0. Knob A on
all three machines: one index a detent, the bank kept, the 2A with the 14 bits [measured, `knob`: 0x05a0 -> 0x06a0 /
0x04a0]. With a trig held stock's lock path through 0029 keeps the bank in the lock [measured, `lock`].

**The names (47).** A bank byte after `total`: `47 01 <list> <replace> <total> <bank 0..7> {<slot> <13 bytes>} x 0..8`
(4 + 14 n bytes; the old 3 + 14 n form is bank A, so older hosts work). The Rytm keeps one bank a list (`ux.nm_bank`, the
same 3.8 KB); a 47 of another bank replaces the names. cu_text: bank A as before (min(v, total - 1), GRANULAR's built-in
texts, a number); B..H: index 0 `OFF`, the name when that bank's names are held and the row has one, else `B005`.

**The bank list (4A), opened by turning knob A** (as stock's SMPL knob D opens SAMPLE SLOT [measured, the rui1037 image on
BD PLASTIC, stock's code path: the first turn opens the list on the current entry without moving it, later turns move
the cursor and retitle CONFIRM? Y/N, DOWN moves it, LEFT does nothing, NO closes with nothing changed, the list stays
open with no key (the title goes back), and with a trig held in GRID REC a turn opens it too]):
- When: the 1027 SRC view of a WAVETABLE / GRANULAR / MULTISAMPLE track is on **and shows the host's frame** (sv.show:
  a host that draws), the page and the splash closed, not seq mode with a held trig (1032's turns are the host's). Then
  the first turn of knob A is eaten (the value does not move) and `4A 01 <track> 1 <hi> <lo> 0` goes out (P1 then).
  Without a drawing host the knob is stock's (0029's step, the bank kept) [measured, `list` "no frame"].
- Open: knob A's turns go to the host as 32 0 (summed, at the event); LEFT RIGHT UP DOWN as 31 down / up (the release
  where the press went, `ls.down`); YES / NO close it (`4A .. 0 <hi> <lo> 1` / `2`), their release eaten, never a 31;
  another knob closes it (why 3) and goes to stock; another key (not transport, pads, trig keys, FUNC) closes it (why 4)
  and goes on; the view ending (another page, a cover, a track or machine change, the TRK + YES page, the host gone)
  closes it (why 5). The 4A goes through flush() behind the 30 and before the keys and turns, so the host sees the open
  before its turns.
- Commit: the host answers why 1 with `48 01 <track> 0 <index> <bank << 4> <flags 1>`. Flags bit 0 = the list's commit:
  if trig keys were held at the YES (GRID REC: the grid object's 64-bit held-trig bitmap, `*(0x419f28d8) + 0x158` steps
  32..63, `+0x15c` steps 0..31 [measured, rytm-emu: T1 T2 T4 T7 T9 held -> 0x14b, T3 T5 T6 T11 T12 -> 0xc34; steps past
  16 on page 2.. [inferred] from trig_keys_held's (1 << len) - 1 mask]) and the 48 comes within 1 s for that track, P1
  is locked on those steps (track_lock_set, k 9, fine 1; 1030's slot budget check first: status 3 full, nothing
  written) and the reply is status 4 (locked); else the kit is written as before (status 0). [measured, `listlock`: T1 +
  T3 held, YES: 48 .. 1 -> locks 0x0940 on steps 1 and 3, step 2 none, the kit word still 0x05a0, the track's fine flag
  1; `list`: no trig held -> the kit 0x0940, status 0]
- [measured, `list`]: 4A open with P1 = 5 . F (720), three turns +8 as 32 0, LEFT and DOWN down / up as 31, YES -> 4A 0
  why 1 and no 31 YES; NO -> why 2, the word 0x05a0 unchanged; knob B -> why 3 and stock's P2 edited; FLTR -> why 4.

**UP + T6..T10.** `code <= 4` became `code <= 9`: 49 1 1 6..10 (6 INSERT FX, 7 SAMPLE / AUTO, 8 REC, 9 SCOPE, 10 SIDECAR;
the host's side exists since song-mvp). Stock 1.73 first [measured, `rled_emu.py stockup`, the stock image: on the main
screen, in GRID REC, on FLTR, in CHRO and in MUTE mode UP held + Tn leaves what Tn alone leaves plus what UP alone
leaves, for each n of 6..10: 25 of 25]; the checker now compares each LED selector byte on its own (in CHRO, UP alone and
T6 / T7 / T10 alone change different selector bytes, which the old one-string compare called a combo). The trig keys
are eaten as for T1..T5 [measured, `upt`: 49 1 1 6..10, BD's track as the same run without the trig presses, no 31].

**FUNC + PAGE over the page: stock's SCALE menu** (hardware report on rui1037: on a seq track in GRID REC the host's SEQ
page stayed over the SCALE menu, PAGE being in every page's catch mask). Stock's SCALE menu is a view stacked on top,
ScaleMenuView (vtable 0x401d1e74) [measured: the top view while it is open; NO or FUNC + PAGE again removes it]. Now with
the page open, PAGE with FUNC held (whoever got FUNC) goes to stock and the page **steps aside** (`st.aside`): draw_body
leaves the canvas to stock, every key and knob is stock's, the tick no longer forces redraws; when ScaleMenuView has
been on top and is gone (or never came within 1 s) the page is back (the shadow, the host's last frame, composed again).
TRK + YES, the host's 3A 0 and the timeout still leave as before (aside cleared). ScaleMenuView is also a known cover of
the 1027 SRC view. The host needs nothing new: it never sees PAGE, it keeps committing frames (shown after the menu) and
gets the new scale by 2D 04 as before. [measured, `bk_emu.py scale`: page open with the host's checkerboard, BD a seq
track (2E): FUNC + PAGE -> ScaleMenuView on top, the screen byte for byte the same keys' on a Rytm whose page never
opened, no 31 PAGE (FUNC down / up only), LEVEL in the menu sets BD's length 16 -> 17 as without the page, 2D 04 0 17 0 2
1 to the host; NO -> the host's frame on the glass, the page still open (one 30 on)]

**Cost.** Per tick one compare for the list's view; per turn on the view one word test. Memory: ls ~60 B, ux +16 B. The
lock path walks the 72 stored slots once per commit.

**Tests** [measured, DTEMU_STRICT=1]: `tools/emu/bk_emu.py rui1038 all` (knob range text lock list listlock upt nrpn scale),
`rled_emu.py rui1038 stockup` (the stock image), and every suite (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us).
End to end with the real core as the host: rytm-teensy `sim/rui_e2e.py srclist` (RUI_TAG_1038=rui1038).

**Build rui1038** (rui1037's mods and parameters): `build/b.sh rui1038`; verify PASS.

## 1037b: the hardware report on rui1037 - YES on the make prompt with TRK held, PLAY MODE under the page, the dirty poll's cost (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1037 / rui1037b, 2026-10-21, DTEMU_STRICT=1, the host the real
core (rytm-teensy `dbg`, sim/seq_e2e.py) or the suites' scripted one. No hardware.

**1. "After leaving poly mode the trig keys are broken; the LEDs stay red on the steps I entered."** Cause: YES on the
make prompt while TRK is still held from TRK + TRIG (natural: TRK + TRIG, then YES at once). rui1037 took that YES as
TRK + YES and left the page (30 0 0 3): the prompt went unanswered, so no seq track was made (host mask 0x000), GRID
REC's trig keys then went to stock and placed stock trigs on the track's own pattern (red), which play the 6-OP FM voice
(its chord), and outside GRID REC the trig keys select tracks and play them, as stock 1.73 does [measured on the stock
image: T2 outside GRID REC selects SD]. Clearing the stock track removed them. [measured, real core: TRK held 1.5 s over
TRIG and YES, then GRID REC and T1 T2 T3 T4 T9 T11 T13: rui1037 mask 0x000, those 7 steps red stock trigs on BD; rui1037b
mask 0x001, the 7 steps the host's (blue), BD's own track unchanged; `seq_e2e.py makeheld`] No TRK was ever left held in
stock (TRK's LED 55 dark at the end of every variant tried: TRK released before / after TRIG, across the prompt, the
page's open and close, seq mode's start and end, TRK + TRIG / TRK + YES / NO / RECORD to leave).

Fix: TRK + TRIG and TRK + LFO mark the TRK hold (`tk.used`, cleared at TRK's release); YES during that hold with the page
open is the page's YES (by its mask, the host's prompt answer; `tk.yes_page` counts them), not TRK + YES. A fresh TRK
hold + YES leaves as before; with the page closed TRK + YES opens as before (also after TRK + TRIG closed it in the same
hold). [measured, `sq_emu.py trkyes`: TRK + TRIG then YES with TRK held: 30 10 1 0 only, 31 YES down / up; a fresh TRK +
YES 30 0 0 3; TRK + LFO the same; rui1037 fails it (30 0 0 3, no 31 YES)]

**2. "The UI is much slower with the SEQ page open while playing."** Two costs:
- 0026's own UI-task time per tick was dominated by the dirty poll (1033: a rolling checksum of 4 KB of the working
  pattern a tick, byte loads, from the first 2E on). Now a long word a load over the aligned span around the pattern
  (it starts at 0x407dd8e3: up to 3 bytes of the neighbouring patterns are in it, written only when those are), 1024
  loads a tick. [measured, 0026's ui_sum per UI tick x 200 / 132, 5 s at 127 BPM, real core: page open playing 162.8 k ->
  45.3 k instructions a tick; page closed in seq mode 105.1 k -> 15.0 k; a host with no seq track 88.3 k -> 14.0 k;
  the page open, stopped 85.7 k -> 14.3 k]
- Each host commit (39) redraws the stock screen under the page. The host's SEQ page moved its playhead every frame
  while playing; rytm-teensy `dbg` moves it at most every 250 ms (the trig LEDs still show every step). [measured: stock
  draws (0x400a2c56) in 100 UI ticks, page open playing: 100 with the host before that change (rui1037 or rui1037b) ->
  55 (rui1037b + dbg); 43 with the page closed (stock's own while playing in GRID REC); core/tests/test_traffic.cpp case
  7: 8 -> 4 commits a second]

**3. "From MUTE mode the PLAY (mode) key needs MUTE again."** PLAY MODE (0xB5) is a pad-mode key like MUTE and CHRO,
but the host's masks caught it (it is also FUNC + PLAY MODE = the KIT menu), so with the page open (seq mode opens it)
PLAY MODE never reached stock. [measured: stock 1.73 MUTE then PLAY MODE: play mode again (LED 50 lit, 49 dark); rui1037
with the page open (TRK + YES, or seq mode): MUTE mode stays; MUTE again leaves it] Fix: PLAY MODE without FUNC is always
stock's (key_owner); FUNC + PLAY MODE stays the mask's (the KIT menu would open unseen under the page). [measured,
`sq_emu.py playmode`: the host's mask, MUTE then PLAY MODE: LED 50 lit, no 31 0xB5; FUNC + PLAY MODE: 31 0xB5; rui1037
fails it]

Tests [measured, DTEMU_STRICT=1]: `sq_emu.py rui1037b trkyes playmode` and every suite (cu frz fxin mrep pc rled rui sfu
sfx sp sq sv td us); rytm-teensy `dbg`: `sim/seq_e2e.py` (all runs, SEQ_TAG=rui1037b; new: makeheld, fresh) and
`make -C core test` (test_traffic case 7, test_seq's fresh chord).

**Build rui1037b** (rui1037's mods and parameters): `build/b.sh rui1037b`; verify PASS.

## 1039: rui1038 + rui1037b merged (emulator only, no new behaviour)

`rui1039` = `rui1038` (d75ad0f) with `rui1037b` (d735b46) merged, both from rui1037 (495bb48). rui.c merged without
conflict; design.md / mod.toml keep both sides; stub.s regenerated from the merged rui.c by `build.sh` (the same
m68k-elf-gcc reproduces rui1038's stub.s byte for byte from its rui.c). The interactions, checked in the merged source
[inferred from the code; the tests below measure them]:
- 1037b's YES-to-page rule (`tk.used && st.active`) only applies with the page open; 1038's bank list only runs with the
  page closed (`!st.active && ls_key`), so the list's YES / NO and its nav keys (31 / 32 while open) are unchanged. With
  SCALE aside (1038), a YES under TRK + TRIG's hold falls through to `key_owner`'s `st.aside` test and stays stock's (the
  SCALE menu's YES), as every key there.
- 1037b's PLAY MODE rule sits in `key_owner`, reached only with the page open and not aside; with the bank list open
  PLAY MODE closes the list (ls_key's "another key") and is stock's, as in 1038.
- The dirty poll (1037b's long-word dk_poll) covers the aligned span around the working pattern (SQ_PATD, 85760 B);
  rui1038 changed neither SQ_PATD nor the pattern's size: 21 chunks of 1024 words, within dk_sum[24] / dk_init's bits.

**Tests** [measured, rytm-emu seq-p2, DTEMU_STRICT=1, 2026-10-21]: the 14 suites (cu frz fxin mrep pc rled rui sfu sfx sp
sq sv td us) all PASS (rui failed escape / full once with all 14 running in parallel, the scripted host starved; alone
ALL PASS), `bk_emu.py rui1039 all`, `rled_emu.py rui1039 stockup`, `sq_emu.py rui1039 trkyes playmode yes trktrig
lockkeys`. End to end with the real core as the host (rytm-teensy `song-mvp`, both host sides): `sim/seq_e2e.py` (all
runs, SEQ_TAG=rui1039) and `sim/rui_e2e.py srclist` (RUI_TAG_1038=rui1039).

**Build rui1039** (rui1038's mods and parameters): `build/b.sh rui1039`; verify PASS.

## 1040: the hardware report on rui1039 - step copy in seq mode, FUNC + YES's file browser, TRIG on seq tracks (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1039 / rui1040, 2026-10-21, DTEMU_STRICT=1, the host the real
core (rytm-teensy `fix1040`, sim/seq_e2e.py, sim/rui_e2e.py) or the suites' scripted one. No hardware. Host half:
rytm-teensy `fix1040` (docs/SEQUENCER.md "rui1040", docs/SRC-BANKS.md "rui1040").

**1. "Step copy in seq mode breaks out of the seq track" (trig held + FUNC + REC / STOP / PLAY).** Cause: 1033's catch
of the held-trig copy / paste / clear only ran with the remote page closed (`!st.active`), but seq mode opens the host's
SEQ page (core/seq on 2D 08 1). With the page open the held trigs and PAGE are the page's (st.our_down, by its catch
mask), not sq.down, and RECORD / STOP / PLAY are always stock's (key_owner). Stock got FUNC + REC in GRID REC with no trig
of its own held: COPY TRK, FUNC + STOP PASTE TRK, FUNC + PLAY CLEAR TRK (2D 0A ops 5 / 6 / 7, src 0), PAGE + FUNC + REC its
COPY PAGE (9, src 0), and the host applied them to its whole track. [measured, rui1039: `sq_emu.py seqpage` -> ops 5, 8 /
6, 8 / 7, 9 (src 0), 5; with the real core (seq_e2e stepedit's gesture): T1 + FUNC + PLAY cleared every step of BD,
T1 copy then T5 paste left T5 empty] TRK is not involved (no TRK in the gesture; key_body's TRK rules are not reached).
The red trig LEDs the user saw were not reproduced in the emulator (its LEDs stayed the host's); stock's track paste of
its own (red) trigs is the likely source on hardware [inferred].
Fix: the catch also runs with the page open (not with SCALE aside): held trigs = sq.down | st.our_down (T1..T16), PAGE
held from either. [measured, rui1040: `sq_emu.py seqpage` -> 13 mask 5, 14 mask 2, 15 mask 2, 9, all src 1, then FUNC +
REC alone stock's 5 (src 0); BD's track unchanged; end to end `seq_e2e.py stepedit`: T1 copy, T5 paste, T3 clear -> the
host's steps 1:60 5:60, reports 0D 0E 0F src 1, no stock track op] Without a held trig or PAGE the pattern / track
ops stay stock's (`sq_emu.py edits seqedit` unchanged). The host now also marks the held keys used on a src 1 report (no
tap toggle, no page step at their release).

**2. FUNC + YES on the bank list: the host's file browser for that row.** (Stock's sample list has the same Fn + YES
hint.) With the list open (1038) FUNC (stock's, it keeps the list open) + YES: YES's press and release are eaten and
`4A 01 <track> 3 <hi> <lo> 0` goes out (on 3). From then until the host gives them back, YES and NO go to the host as 31
down / up like LEFT RIGHT UP DOWN (their release where the press went: `ls.fwd`); knob A stays 32. New host -> Rytm
message (0022's router passes 4A with rui=1):

    host -> Rytm  F0 7D 52 54 4A 01 <track 0..11> <browse 0/1> F7   1: the browser is open (YES / NO the host's);
                                                                    0: closed (YES / NO the list's again)

The Rytm takes it at the UI tick (ls_tick) for the list's track. No answer within 1 s (an older host): YES / NO are the
list's again. Another knob, another key or the view ending close the list as before (and the browser with it; the 4A
off tells the host). The host's side: rytm-teensy docs/SRC-BANKS.md "rui1040" (banks B..H rows 1..127; bank A and row
000 refused with a note; YES on a file writes the pool line 128 * bank + row and returns to the list on that row).
[measured, `bk_emu.py browse`: 4A on 3, after the host's 4A 0 1 YES / NO / DOWN as 31, after its 4A 0 0 YES closes (why
1), the word unchanged; no answer: YES closes after 1 s; end to end `rui_e2e.py srcbrowse`: bank C row 1, FUNC + YES,
YES into /Banks, DOWN, YES on beta.wav -> C001 = /Banks/beta.wav, the list on 001 BETA, YES commits 48 0 0 1 0x20 1]

**3. "The bank indicator covers the bank letter".** Host side (rytm-teensy core/ui/page_wavegrain.cpp): the tab row was
one text item "< A B C D E F G H >" with the bank's letter drawn again, inverted, at 5 px a character; the Rytm's own
glyphs are narrower (its space ~2 px), so the box landed on the next letter and over it [measured, rytm-emu rui1039 +
the real core: bank B's box over "C"]. Now each letter is its own item at a 9 px pitch, the selected one in a filled box
with its letter inverted (as the row cursor), the arrows as pixels. No Rytm change.

**4. "I can go to the SRC page in seq mode when I press a step."** What happens [measured, rui1039 + the real core]: in
seq mode the host's SEQ page is open; T1 held + SRC shows the host's LOCK SRC page (the machine's P1..P8 with the held
step's lock values, locked knobs framed; turning locks), and releasing T1 returns to the SEQ page. SRC without a held
trig does nothing under the page (caught, the host ignores it). With the page closed in seq mode (after TRK + YES),
SRC alone is stock's SRC page, T1 held + SRC opens the host's page on LOCK SRC (1036), and after the release the SEQ page
stays. The user then asked for the stock-like model: TRIG on a seq track shows the SEQ page (the notes), TRIG again its
trig values (the host's TRIG view, with Elektron-style trig conditions), held step + SRC / SMPL / FX the lock pages with
the held step's values (as before), FLTR / AMP / LFO the host's page explaining they are not locked per step (the
Rytm's analog side, 1036's "Not built"). Rytm change: TRIG alone in seq mode with the page closed goes to the host (31;
with the page open its mask already sends it), so stock's TRIG page no longer opens over a seq track in GRID REC.
[measured, `sq_emu.py trigkey`: 31 0x30 down / up, the screen as without the press; without a 2E TRIG stock's. End to
end `seq_e2e.py trigview`: TRIG -> SEQ TRIG, TRIG again -> the notes view byte for byte, TRIG + T1 held + COND +9 ->
step 1 on 1:2, T1 + SRC -> LOCK SRC] Host-drawn pages were chosen over stock's own pages: stock's SRC / TRIG pages under
a held trig would show and lock the Rytm track's own (red) trigs, which a seq track does not play, and the host's lock
values never reach the Rytm's lock storage.

**5. "After selecting another track the pads and trigs still play the seq track's 6-OP FM" (and "TRK + pad does not
switch in seq mode").** Measured with the real core [rytm-emu, rui1039 / rui1040, `seq_e2e.py padsel`]:
- In GRID REC a plain pad press selects its track (stock), so the SD pad ends seq mode on the Rytm (2D 08 0) - but the
  SEQ page TRK + TRIG opened stayed open, so the trig keys were still the host's SEQ page's and T2 placed a host note on
  BD (host fix: the 49 02 selection change closes the SEQ view's page when the new track is no seq track).
- The pads: in the normal pad mode a pad sends note t (0..11, its track) on the auto channel (14), in CHRO the selected
  track's chromatic notes (12..) [measured: BD / SD / BT -> ch 14 notes 0 / 1 / 4; re/subsystems/midi-cc.md]. The host's
  live binding (rytm-teensy core/poly.cpp, a channel bound to the voice whose 0x04 trig coincides with its note-ons)
  bound ch 14 to BD's 6-OP FM voice from BD's own normal-mode pad hits, and from then every pad (SD's too) played that
  voice; no 0026 code forces or changes the pad mode. Host fix: notes 0..11 on the auto channel are pad triggers (no
  binding, no Sidecar note, no step entry), and a selection change unbinds a channel bound to another voice. CHRO on a
  seq track still plays its poly voice (the binding), CHRO on another track its own chromatic.
- TRK + pad under the page: the page's catch mask takes TRK (the host's alone), so stock saw the pad without TRK; in
  GRID REC + CHRO that is a chromatic note and no selection [measured, rui1039: `sq_emu.py trkpad` tp_grid selected stays
  BD; padsel: TRK + SD in CHRO under the page leaves seq mode on]. Fix (this mod): a pad pressed while a caught TRK is
  held first gives stock the TRK press - stock's key handler 0x400a02ca (the ev_key site 0x400a47cc's call, (brain, ev)
  [code]) with a copy of the pad's event as TRK down - then the pad; TRK's release then goes to stock too. TRK + YES /
  TRK + TRIG / TRK + LFO are unchanged (no pad). [measured, rui1040: trkpad SD selected in both contexts, TRK still 31
  to the host; padsel all checks]. Limit: the selecting pad's own CHRO note can reach the old binding once before the
  selection report (49 02, the next UI tick) arrives: one note on the old voice at the gesture [measured: 1 note].

Tests [measured, DTEMU_STRICT=1]: `sq_emu.py rui1040 seqpage trigkey trkpad` (rui1039 fails seqpage, trigkey and trkpad
tp_grid), `bk_emu.py rui1040 browse`,
the 14 suites, `bk_emu.py all`, `rled_emu.py stockup`; rytm-teensy `make -C core test`, `sim/seq_e2e.py` (all runs, new:
stepedit trigview cond padsel) and `sim/rui_e2e.py srclist srcbrowse` with the real core.

**Build rui1040** (rui1039's mods and parameters): `build/b.sh rui1040`; verify PASS.

## 1041: TRK + FX opens the INSERT page; the SRC view in every pad mode; stock's TRK LEVEL readout over the page (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1040 / rui1041, 2026-10-21, DTEMU_STRICT=1. No hardware. Host
half: rytm-teensy `fix1041` (the INSERT page's `30 02` was already there: core/ui/remote.cpp `kPageIns`; docs/INSERT-FX.md).

**1. TRK + FX opens the page on the Sidecar's INSERT page**, exactly as TRK + LFO opens its LFO page:

    TRK held (whoever got its press) + FX (0x10): 30 01 02 01 00      page 2: INSERT

With the page open TRK + FX sends `30 01 02 01 00` again (the host goes there; the page stays). FX's press and release
reach neither stock (its FX page would open under ours) nor the host. The block sits before seq mode's held-trig keys,
so a held trig + FX without TRK stays the host's FX lock key (INS locks, 1036), unchanged; TRK + FX with a trig held
opens the INSERT page. An old host opens its SIDECAR page (it ignores the page byte).
- **Stock 1.73 binds nothing to TRK + FX [measured, `rled_emu.py stocktrkfx`, the stock image (rled_stock)].** The
  same state list as stocktrktrig (screen, every LED slot and selector, the working pattern's 12 tracks, the sequencer
  state, the selected track, the kit words). On the main screen and in GRID REC (T1 / T5 placed; seq mode is a Sidecar
  seq track in GRID REC, so this is its stock context) TRK + FX = FX alone (the FX page, the FX track selected) plus
  TRK's own LED 55. On the FX page (also in GRID REC) TRK alone and FX alone each leave it (the FX track deselected),
  and TRK held + FX leaves exactly what TRK tapped, released, then FX leaves: each key's own action in turn, nothing of
  the combo's own. What 0026 takes there: FX's second press (the FX page again) is the INSERT page's instead.
- Tests [measured, `sq_emu.py rui1041 trkfx`]: 30 2 1 0, again 30 2 1 0, TRK + YES 30 0 0 3; no 31 FX, the screen after
  leaving = TRK + YES in and out; with the TRK + YES page open: 30 0 1 0, 30 2 1 0, 30 0 0 3; seq mode (BD a seq track,
  GRID REC): TRK + FX -> 30 2 1 0; T1 held + FX: 31 0x10 down / up, no 30.

**2. The SRC view in MUTE, CHRO, SCENE and PERF pad mode** (hardware report on rui1040: seconds late in MUTE / CHRO /
SCENE, never in PERF). Cause [measured, 2B in rytm-emu]: each pad mode other than PLAY stacks its own view on top of
SamplerLedView while the mode lasts - QuickMuteMenuView 0x401e290c, ChromPadsView 0x401e10e4, SceneSelectView 0x401e2dac,
PerformanceView 0x401e2414 (class names by typeinfo in the stock image) - 10 views instead of 9. 1027d takes an
unlisted view on top as a cover for its first 3 s (MUTE / CHRO / SCENE: the 2B went 0x3 covered, 0x7, and only after
3 s 0x45), and PerformanceView was in the cover list (1027's "PERF", then taken for a screen): covered for good. These
views draw nothing over the SRC page: the stock SRC screen in each pad mode equals the PLAY mode's, 0.2 / 0.6 / 1.7 s
after the mode key and with a pad held [measured]. Fix: they are skipped in the view walk (as if not stacked), and
PerformanceView left the cover list; a real cover above them (TRK held: TrackSelectionView) still covers.
Tests [measured, `sv_emu.py rui1041 padmode`]: in each of PLAY MUTE CHRO SCNE PERF, FLTR then SRC: the host's frame on
the glass 0.6 s after SRC, the last 2B 0x45 with SamplerLedView on top, the stock SRC page (no host) the PLAY mode's;
PERF + TRK held: covered. rui1041 before the fix failed all four modes (the 2B on the mode's view, covered).

**3. Stock's TRK LEVEL readout over the page** (the user: turning LEVEL with the page open changes the level, but
stock's notification is hidden). What stock does [measured, the stock image, main screen, LEVEL 3 x +3]: the header's
left field (glass rows 0..8, columns 0..69; the separator at 70, `BPM:127.0` and the transport icon to its right
unchanged) shows `TRK LEVEL 100` instead of the kit name (`K001:RYTMLINJE`), from the turn until ~2.4 s after the last
one (still shown 2.36 s after, gone 2.56 s after). The LEVEL / DATA encoder is index 8; every host page with knobs passes
it to stock (core/ui/remote.cpp send_mask), the status pages catch it.
Choice: (a), stock draws it. Stock keeps drawing its whole screen under the page on every draw (drawAll runs before
ev_draw's copy of the host's frame, as the SCALE aside relies on), so while the readout lasts 0026 keeps that field of
the canvas stock's: the 70 x 9 pixels saved before the page's copy and put back after it (the page's own row 8 bits
outside the field kept). The trigger is a LEVEL turn passed to stock with the page open or the SRC view shown; the
window is 47 ticks (2.35 s, inside stock's own time, so the field never shows stock's plain kit name), the page redrawn
each tick while it lasts and once at its end. (b) (a new report and the host drawing the same words) would need a new
message and a copy of stock's wording and font on the host, and could drift from stock; (a) is the stock readout
itself, for no host change.
- Tests [measured]: `rled_emu.py rui1041 levelhdr` (the page open, nothing committed: a blank page; the host's mask as
  for a page with knobs; LEVEL 3 x +3: 0.3 s later the field equals the run without the page bit for bit, the rest of
  the glass blank; 3 s later blank again), `sv_emu.py rui1041 level` (the SRC view shown: the field stock's, the rest
  the host's frame; 3 s later the whole frame).
- Other stock readouts: not handled - TEMPO (and its SWING) is TempoMenuView, a whole popup window, not the header:
  the host's mask does not catch TEMPO (core/ui/remote.cpp kCatchKeys), so with the page open it opens under the page,
  hidden, and its knobs are the host's [inferred from the mask; not run] - a candidate for the SCALE aside (1038) keyed
  on TempoMenuView on top, not built; under the SRC view it already covers (1027d). The pattern / kit name and the queued
  pattern are the header's normal content and the bottom bar (the host draws its own header); the master volume is an
  analog knob (no readout). Not measured: other encoder readouts in that field (knobs A..H are the host's on its
  pages).

**Build rui1041** (rui1040's mods and parameters): `build/b.sh rui1041`; verify PASS.

## 1042: stock overlays step the page aside; RELOAD / SAVE PATTERN and TRACK reported; pattern jumps (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1042, 2026-10-21, DTEMU_STRICT=1. No hardware. Host half:
rytm-teensy `fix1042` (docs/SEQUENCER.md "fix1042").

**1. Stock overlays hidden under the page.** The host's real catch mask (core/ui/remote.cpp kCatchKeys + a page with
knobs A..H) leaves TEMPO, FIX, RTRG, MUTE / PERF / SCNE / CHRO, the BANKs, FILL, the trig keys, RECORD / PLAY / STOP, FUNC
and the LEVEL push to stock. The probe (`bk_emu.py popups`, each gesture with the page open and on a Rytm whose page
never opened; the top view by sv's walk and its class by typeinfo):

| gesture | stock overlay (class, vtable) | rui1041 with the page open | rui1042 |
|---|---|---|---|
| TEMPO | tempo menu (TempoMenuView 401d55dc) | hidden, its UP / DOWN (the BPM) the host's | stock's on the glass, every key stock's |
| FUNC + TEMPO (held) | TAP TEMPO (TapTempoView 401d54c0) | hidden | shown |
| FUNC + BANK | PTN: mode toast (PopupWindow 401d6e18) | hidden | shown |
| FUNC + REC / PLAY | COPY / CLEAR PATTERN toast (PopupWindow) | hidden | shown, the page back when it goes |
| FUNC + FIX | FIXED VELOCITY (FixSetupMenuView 40234b90) | hidden | shown |
| FUNC + RTRG | CLICK menu (MetronomeMenuView 401cd758) | hidden, its keys the host's | shown |
| FUNC + MUTE | SOUND menu (SoundMenuView 401e8df8) | hidden | shown |
| FUNC + PERF | SONG menu (SongMenuView 401d2694); SAVE: the name prompt (NameView 401d6af4) | hidden | shown |
| FUNC + SCNE | PATTERN menu: RELOAD / SAVE PATTERN (PatternMenuView 401e6294), their toasts | hidden | shown; DOWN / NO stock's, NO: the page back |
| FUNC + CHRO | TRACK menu: RELOAD / SAVE TRACK (TrackMenuView 401ec0fc) | hidden | shown |
| FUNC + LEVEL push | the sound browser (SoundBrowser 401d2904) | hidden | shown |
| FUNC + PAGE | SCALE (ScaleMenuView) | shown (1038) | unchanged |
| FUNC + GLOBAL / SONG / CHAIN / PLAY MODE / SAMPLER / QPER / YES / NO / SRC / FX | (their key is in the mask: the host's) | not stock's | unchanged |
| BANK held, FIX, RTRG, FUNC + FILL / T1 / pad, LEVEL push | nothing stacked | - | - |

(SWING: SwingMenuView exists in the image; no gesture opened it in rytm-emu, FUNC + TEMPO is tap tempo [measured]. It is
covered by the rule below like any menu.)

Fix: `overlay(vt)` classifies the top view by its class name (vtable - 4 = typeinfo, typeinfo + 4 = the name; MAIN OS
keeps RTTI [code]): a name ending in MenuView (not QuickMuteMenuView, MUTE's pad-mode view, 1041) or Window, or one of
the browsers / managers / NameView / TapTempoView; the answer for the last vtable is kept. At the UI tick, when such a
view becomes the top while the page is open, the page steps aside exactly as 1038's SCALE menu (st.aside: stock draws,
every key and knob stock's) until no overlay is on top; an overlay already on top when the page opened does not count.
The SRC view's cover test takes any overlay too (FixSetupMenuView / TapTempoView were 1027d's 3 s unknowns). [measured,
`bk_emu.py popups`: for the 13 gestures the top view and the screen equal the run without the page byte for byte, no key
to the host; TEMPO + UP x 2 sets 15264 as stock (knobs A..H and LEVEL do not move the BPM in the tempo menu); NO: the
host's frame and the page still open; the PATTERN menu's DOWN / NO stock's; the COPY toast goes by itself, frame back.
rui1041 fails 13 screens, the BPM and the PATTERN menu's keys.]

**2. CHRO leftover (TRK + pad selecting another track played one note on the old seq voice).** Measured [rytm-emu
rui1041 + the real core, `seq_e2e.py padsel`]: with the page open TRK is the page's; stock sends the pad's note on the
auto channel (in CHRO the old track's chromatic note) before 1040's injected TRK press can make it a selection - the
note left before 0026's key hook ran (USB order: note-on, then 49 02, even with the 49 02 sent from the key hook first:
tried and reverted). With the page closed stock has TRK and sends no note for TRK + pad [measured: no note-on]. Fixed on
the host (rytm-teensy fix1042 core/poly.cpp): the page's TRK 31 marks TRK held; a note on the auto channel while it is
held is the selection's (no voice, no binding, no step entry), its note-off too; cleared at TRK's release, the page's
close or after 10 s. No Rytm change.

**3. RELOAD / SAVE PATTERN and RELOAD / SAVE TRACK (2D 0A ops 16..19).** Four more edit wrappers as 1033's (registry
detours, 8 B displaced: `lea; movem`, nothing pc-relative): 16 RELOAD PAT 0x400af5e0, 17 SAVE PAT 0x400ae588, 18 RELOAD
TRK 0x400af64a, 19 SAVE TRK 0x400ae614 [measured, rytm-emu: each ran once for its menu item, `--count`]. Pattern ops
carry track 7F, track ops the selected track; ok is the function's d0 (no success flag). [measured, `sq_emu.py
savereload`: 16 0 7F, 17 0 7F, 18 0 0, 19 0 0, src 0] The host keeps the saved state per pattern (fix1042).

**4. Pattern jumps.** FUNC + BANK_A..D = SEQUENTIAL / DIRECT START / DIRECT JUMP / TEMP JUMP [measured]. trig_fire is
called at once at the jump with the new pattern: DIRECT START with the starting-step byte 0xff (rui1041 reported a tick
of step 127), DIRECT / TEMP JUMP with the same starting step as the call before (a re-schedule: rui1041 reported that
step twice), and the new pattern's steps begin at the next boundary at the old position. 1032's 03 waited for the new
pattern's step 0: DIRECT JUMP 2 s late, TEMP JUMP never (back to the old pattern first). Now (sq_fire): a call with the
same starting step from another pattern is a re-schedule (no tick) and marks a jump; the 03 goes at the next call with a
new step (step 0 as before for the others); no tick for a 0xff step. [measured, `sq_emu.py jump`: each mode one 03 0 -> 1
at the block of A02's first step (0, 0, 8, 9: the step after the old one's last), before that block's 2C, no step 127, no
step twice; `switch ticks` unchanged] The host's step clock now restarts at the tick's step (fix1042).

**5. FILL** [measured, `sq_emu.py fill`]: FILL held while playing -> 2D 0C 1, released -> 0C 0, the page closed or open
(FILL is in no mask). A latched FILL is still not followed.

Tests [measured, DTEMU_STRICT=1]: `bk_emu.py rui1042 popups`, `sq_emu.py rui1042 savereload jump fill`, the 14 suites,
`bk_emu.py all`; rytm-teensy: `make -C core test`, `sim/seq_e2e.py` (all runs, padsel's new check) and `sim/rui_e2e.py`.

**Build rui1042** (rui1041's mods and parameters): `build/b.sh rui1042`; verify PASS.

## 1043: bank A's text like B..H's; WAVETABLE's default TBL 1 (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1043, 2026-10-22, DTEMU_STRICT=1. No hardware. Host half: the
pools redesign (rytm-teensy song-mvp docs/superpowers/specs/2026-10-22-pools-tonverk-design.md, 3.5 and open questions
2 and 5: the host sends bank A's names in the 47 form with bank byte 0, total 127, every row named, and its wavetable
list template has BASIC on A001). The wire is unchanged (47 / 4A / 48, the 14-bit word).

**1. cu_text: bank A like B..H** (GRANULAR SRC, WAVETABLE TBL, MULTISAMPLE INST alike). Before (1036 / 1038): bank A
showed name min(v, total - 1) of the held bank-A list, else GRANULAR's built-in IN MAIN BD .. BELLS for 0..11, else the
number; so after a cold boot, until the host's first 47, GRANULAR's rows 0..11 read IN, MAIN, ... and WAVETABLE /
MULTISAMPLE a bare number. Now one rule for every bank: index 0 `OFF`; the host's name when the list holds that bank's
names (`ux.nm_bank[l] == bank`) and the row has one; else the bank letter and three digits (`A005`). For bank A both 47
forms fill the list as before (with bank byte 0, or the old form without one: nm_bank 0); the 47 handler is unchanged.
GRANULAR's built-in texts (cu_srcn) are gone. `total` is still stored but no longer read by cu_text.
- What older hosts see [inferred from the code, not run against an old host]: an old bank-A list is shown row by row
  (no clamp: a row past the names reads `A0nn`), and its row 0 reads OFF instead of the old entry 0's name.
- [measured, `bk_emu.py banka`, each of GR / WT / MS: a screen equals the run where the host names that row with the
  expected text]: no 47, index 5 = `A005`, index 0 = `OFF`; a 47 with bank byte 0 (total 127) naming rows 0..7: row 5's
  name shown (differs from `A005`) and equal to the old form's (no bank byte, same rows); an unnamed row 9 = `A009`.
  The same checks on rui1042's code fail 9 of 15 (GR 5 read BT, WT / MS a number, index 0 IN / 0, row 9 clamped):
  that run was the first rui1043 build before stub.s was regenerated, byte-identical to rui1042's .syx (sha256 f46693ce..).
- `sv_emu.py names` (1036) relied on the clamp (4 names, row 11 read row 3's name): its names now sit on rows 8..11
  (total 12), the check unchanged otherwise.

**2. WAVETABLE's default TBL 1** (A001; was 0). The P1 default lives only in 0026's knob table (`cu_wtk[0].def`, written
into the shared record's default +0x10 by cu_knob; set_machine writes the records' defaults through cu_prep, 1034).
0021 holds no default of its own for these machines [code]. GRANULAR SRC 10 and MULTISAMPLE INST 0 stay.
- [measured, `bk_emu.py tbldef`]: BD to WAVETABLE from the machine list: P1 word 0x0100, record default 0x100; the text
  `A001` (equal to the host naming row 1 A001, differs from index 0's OFF); with bank A's names (row 1 BASIC) the name,
  the word still 0x0100. GRANULAR 0x0a00, MULTISAMPLE 0. rui1042: 0. `cu_emu.py` (wt, swap GR -> WT -> MS): WT_DEFAULTS
  now 1 0 0 0 0 0 64 0, passing.
- Kits and projects saved before keep their stored TBL (only a machine choice writes the default).

Tests [measured, DTEMU_STRICT=1, sequential]: the 14 suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us) PASS,
fxin after one rerun (its `gone` check missed the first 27 00 once, `[1, 0]` for `[0, 1, 0]`; alone it passed, nothing
of it touched here [inferred: timing]); `bk_emu.py all` (new banka tbldef) 224 checks; `rled_emu.py stockup` PASS.

**Build rui1043** (rui1042's mods and parameters): `build/b.sh rui1043`; verify PASS.

## 1044: TRK's LED blinks while the page has the keys; UP held alone asks the host for its combo map (emulator only)

Tags as above; [measured] = rytm-emu seq-p2, rui1044, 2026-10-22, DTEMU_STRICT=1. No hardware. Host half: rytm-teensy
`ux` (docs/UX-REVIEW-2026-10-22.md R5 and N3: the KEYS page on the Rytm's screen and T1..T10 lit while UP is held).

**1. TRK's LED (panel LED 55) while the page has the keys** (R5). The review's finding: with the Sidecar page open the
pads, trigs and knobs are the host's, and nothing on the panel says so outside the screen. Pad mode is not used for
this: the pad LEDs are stock's (and the host's in its own pages) and a pad-mode change would be a stock state change.
TRK is the key that opens the page (TRK + YES) and closes it, so its LED is where the mode is shown.
- Shadowed like the trig / PAGE LEDs (1032): stock's last four slot colours of LED 55 are kept from the UART8 stream
  (`sht`); while the page is open and not stepped aside (1042) every slot is white (0x6f) / off at 1 Hz (`trk_tick`,
  sent under a try-lock of the LED mutex, `ovt_on` / `ovt_col` rewrite stock's sends meanwhile); at the close or
  aside stock's slots are sent back once.
- TRK_LED 55 is [measured in rytm-emu: panel.rs RYTM_LEDS, a mode key lights its own on 1.73]; that this is the
  physical TRK key's LED on a Rytm is [inferred]: check on hardware.
- [measured, `rled_emu.py trkled`]: page open: all four slots one colour, white or off; at least 3 paints in 1.3 s;
  after TRK + YES out the slots equal the run without the page; one restore; no other key LED differs (T1..T16 aside).

**2. UP held alone on the stock screen: 49 1 4 1, its release 49 1 4 0** (N3: the combos are not discoverable). The
host answers with its KEYS page (the cheat sheet) and T1..T10 lit in their pages' colours, and closes it at the
release. UP stays stock's: the key still goes to stock (its cursor in stock's menus), the map is asked only when UP is
held UP_MAP_TICKS (8, 400 ms) with the page closed, no trig pressed with it and no stock menu up (overlay()). UP + Tn
is a page request as before, without the map; a trig pressed while the map shows does both.
- [measured, `rled_emu.py upmap`]: UP held 0.6 s: 49 1 4 1 then 49 1 4 0 (map_on 1, map_off 1); UP tapped: none;
  UP + T3: the page request 3, no map; the screen after UP held equals UP tapped (nothing drawn by the mod itself).
- An older host ignores 49 1 4 [code: song-mvp's 49 handler has no sub-id 4 and drops it].

Tests [measured, DTEMU_STRICT=1, sequential]: the 14 suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us)
PASS; `bk_emu.py all` PASS after `browse`'s last YES moved from 2400 to 2600 ms (rui1044's guest timing put that YES
37 ms after the host's 4A 0 0, before the mod had read it; 1043: 61 ms; nothing of the list code changed [inferred: timing]); `rled_emu.py trkled upmap` PASS; rytm-teensy `sim/seq_e2e.py`, `sim/rui_e2e.py` and
`sim/rui_e2e.py pools` with SEQ_TAG / RUI_TAG=rui1044 against the `ux` host.

Open: (a) TRK_LED on hardware; (b) the PAGE LEDs (1032) use panel LEDs 43..40 (rytm-emu `PAGE_LEDS`, the Digitakt /
Syntakt table) while rytm-emu's `RYTM_PAGE_LEDS` is 64..67 - which is right on a Rytm is to be checked on hardware. (Answered 2026-12-22 on
the owner's unit: 43..40 are the LFO AMP FLTR SMPL keys'; 64..67 since "pgl".)

**Build rui1044** (rui1043's mods and parameters): `build/b.sh rui1044`; verify PASS.

## 1045: DSP SAMPLE's SMP on the SAMPLES pool's eight banks (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1045, 2026-10-22, DTEMU_STRICT=1. No hardware. Host half:
rytm-teensy `dspbank` (docs/POOLS.md 7). The hardware report on rui1043: on a DSP SAMPLE track the POOL was not
reachable from the Rytm - turning knob A on its SRC page changed ENG (DSP SAMPLE's knob A is ENG, record 416, a 0029
stepped list: MODAL STRING RESON; the host's bottom bar then reads `BD ENG:nn` [measured, rytm-emu rui1043 + the real
core]; no "choosing" text exists in either repository or the stock image), and SMP (knob D of its SMPL page) was stock's
record 41: its turn opened stock's SAMPLE SLOT list (SampleListView) drawn from 0023's 14 table, bank A only (7 bits).

**The record.** SMP needs the fine flag and the range 0..0x7fe0 (1038's word) without touching stock's record 41 (every
stock machine's SMP). No record is free (334..460 are 0021's, 443 is the cu machines' P2), but DSP SAMPLE's word-17 TUN
record 441 is byte for byte stock's 39 in +0x00..+0x27 [measured, rytm-emu rui1043: records 39 and 441]. So TUN uses 39
and 441 becomes SMP: the registry patch gives it record 41's fields (index 19, its id / ordinal / CC words: SMP sends
NRPN 1:11 with the bank in the LSB, CC 27 with the index alone [measured, `bk_emu.py dspnrpn`]) with max 0x7fe0 and the
fine flag, record 41's names (Sample Slot / Sample / SMP); 0021 maps word 17 -> 39 and 19 -> 441 (us_param_record, the
.us1 claim widened to all of cave4, 2004 B; ext_param_record for slots=0), the SMPL page order 39 442 444 441 445..448,
441's look a dial. 0026 gives 441 cu_text (kind 12, list 0: the SAMPLES names, OFF / the name / C005) once 0021 has
given it the dial (cu_tick), and cu_steps answers CU_BANKED (0029 mode 3, all 128, keep the bank). Stock's 41 is
unchanged [measured: index 19, max 0x7f00, fine 0]; stock's SAMPLE SLOT list no longer opens on DSP SAMPLE, so 0023's
14-table hooks are idle there (left in place: the Rytm builds before this one still use them).

**The list from the SMPL page.** 1038's list is drawn by the host over the SRC view (sv.show). On DSP SAMPLE SMP is on
the SMPL page, where no view is on: sv_page now also finds SamplePageView (vtable 0x401e3170, its typeinfo
"14SamplePageView" [code]) and keeps it apart (sv.spage 1 the screen / 2 covered; never the view). ls_enc opens the list
on knob D when the selected track is a Sidecar DSP SAMPLE, sv.spage is 1, the page and the splash are closed and a host
is there that has drawn (PORT up, a message within the timeout, a commit since boot, and not refused since the last
hello): the turn is eaten, 4A 1 <t> 1 <P11 hi lo> 0 goes out (ls.p = 10: ls_queue reads P11), and ls_smpl makes sv_tick
turn the view on for that track over the SMPL page (29 1; sv.view 0: the 2A's values are the kit words), so the host's
list shows at its first frame. D's turns go to the host as 32 0 (the list's knob, whichever opened it); another knob
closes it (why 3); YES / NO / FUNC + YES as 1038 / 1040; the close ends the view (29 0). A host that draws nothing within
a second of the open (an older host, which ignores a 4A of a machine it has no list for) closes it (why 5) and SMP is the
stock knob until the next hello. The 48 that commits names P11 (48 1 <t> 10 <index> <bank << 4> 1); with trigs held
wr_tick locks P11 (ls_lock with the sound index 19: LOCK_TYPE(19), track_lock_set k 19, fine).

[measured, `bk_emu.py rui1045`]:
- `dspknob`: no host frame: 48 0 10 5 <C> -> 0x0540; SMP one detent up / down 0x0640 / 0x0440 (bank C kept), no
  SampleListView; record 441 index 19, 0x7fe0, fine 1; record 41 unchanged. On rui1043: 0x0640 / 0x0440 through stock's
  list (SampleListView on top), record 441 = TUN.
- `dsplist`: SMPL, D turned: 4A on (P11 5 . C = 672), 29 0 (SMPL) then 29 1 / 0 around the list, D's turns as 32 0,
  RIGHT as 31, YES why 1, the host's 48 0 10 9 <B> 1 -> 0x0920; NO why 2 (0x0540 kept); knob A why 3; knob A on the SRC
  view edits ENG, no list. On rui1043: no 4A.
- `dspbrowse`: FUNC + YES -> 4A on 3, the host's browser keys, YES after 4A 0 0 closes (why 1).
- `dsplistlock`: T1 + T3 held at the YES: 48 .. 10 9 <C> 1 answered 4, steps 1 and 3 locked 0x0940, step 2 none,
  the word 0x0540.
- `dsplock`: GRID REC, T1 held, SMP turned (no host frame): the live lock 0x0740 (bank C), the track's fine flag for k 19
  set, stored SMP's slot (07) then the fine slot (80 80, 0x20); power off, cold boot on that card: 0x0740 again.
- `dspold`: rui1043 (SMP stock's 41) sets SMP 5 (0x0500), powered off on a card; rui1045 cold-booted on it reads
  0x0500 (A005: bank A).
- `dsptext`: SMP's text: 5 . C with no names = C005, bank C's names name it, 0 = OFF, 0x0500 = A005.
- `dspoldhost`: a host that has drawn but sends no frame for the list: 4A on, 4A off why 5 a second later, then SMP
  steps as the stock knob (0x0640).
- `dspnrpn`: NRPN 1:11 = 6 / 0x20, CC 27 = 6.
End to end with the real core (rytm-teensy `sim/rui_e2e.py dspbank`, RUI_TAG_1043=rui1045): the list on bank C, FUNC +
YES into C020, the commit (48 0 10 20 0x20 1), the word 0x1440, the view's DSP SAMPLE page draws C020's waveform and the
BD pad plays it; FUNC + YES opens the core's browser on row 20 of every bank A..H.

Tests [measured, DTEMU_STRICT=1, sequential, rui1045]: the 14 suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td
us), `bk_emu.py all` (with dspknob dsplist dspbrowse dsptext dsplock dspold dsplistlock dspoldhost dspnrpn) and
`rled_emu.py stockup` PASS. (On the rui1043b trial build `rui` failed 5 checks of the TRK + YES page once while the core
tests ran beside it; on rui1045, run alone, it passes: nothing of it touched here [inferred: load].)

**Build rui1045** (rui1044's mods and parameters): `build/b.sh rui1045`; verify PASS. Package: build/sidecar-1045.

## 1046: UP + T11..T13; UP the one Sidecar modifier (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1046, 2026-10-22, DTEMU_STRICT=1. No hardware. Host half:
rytm-teensy `upt` (the device's shortcut table `core/ui/page_keys.h`, docs/UI-THEMES.md "The device's shortcuts").

**UP + T11..T13.** `code <= 9` became `code <= 12`: 49 1 1 11..13 (the host's table: 11 SONG, 12 PROJECT, 13 POOL; the
Pi's touchscreen pages when it has them, else the Rytm screen's). Stock 1.73 first [measured, `rled_emu.py stockup`, the
stock image, T6..T13]: on the main screen, in GRID REC, on FLTR, in CHRO and in MUTE mode UP held + Tn leaves what Tn
alone leaves plus what UP alone leaves; with a menu open (GLOBAL) UP held + Tn leaves exactly what UP tapped and
released, then Tn, leave (UP moves the list's cursor, Tn then acts as alone: each key's own action, nothing of the
combo's own), for T6..T10 as for T11..T13. The trigs are eaten as before [measured, `bk_emu.py upt`: 49 1 1 6..13, BD's
track as without the trig presses, no 31; `sq_emu.py upseq`: in seq mode with T1 held, UP + T11 / T12 / T13 -> 49 1
11, 12, 13, only T1 to the host].

**UP the one modifier (the user's request: TRK is stock's busiest key, UP held alone shows the map).** Stock 1.73 first
[measured, `rled_emu.py stockupkeys`, the stock image]: UP held + each of TRIG SRC SMPL FLTR AMP LFO FX YES NO RECORD
PLAY STOP PAGE, the 12 pads and T14..T16, on the main screen, in GRID REC, in GRID REC with T1 held and with GLOBAL's
menu open. FREE = the key alone + what UP alone leaves; SEQ = what UP tapped, then the key, leave (in a list):

| key | main | GRID REC | GRID REC, T1 held | menu |
|---|---|---|---|---|
| TRIG SMPL FLTR AMP LFO FX YES, pads SD..CB | FREE | FREE | FREE | SEQ |
| SRC NO STOP PAGE BD T14 T15 T16 | FREE | FREE | FREE | FREE |
| RECORD PLAY | FREE | FREE | **a combo of stock's own** | SEQ |

The one clash: with a trig held in GRID REC, stock's trig + RECORD shows COPY TRIG and trig + PLAY CLEAR LOCKS (their
popups); with UP held as well neither popup comes (nothing else tracked differs: the pattern, the sequencer, the LEDs).
So on a normal track rui1046 leaves UP + RECORD / PLAY to stock exactly as it was [measured, `rled_emu.py upstock`: the
deltas of UP + SMPL / FLTR / AMP / NO / PAGE / SD / T14 (main, GRID REC) and T1 + UP + SRC / RECORD / PLAY / STOP (GRID
REC) on rui1046 equal stock's]. **Held trig + UP / DOWN** (the user's caution: stock may use it) [measured, `rled_emu.py
stocktrigup`, GRID REC, T1 held, the arrow tapped, on the main screen and on TRIG SRC SMPL FLTR AMP LFO]: while the trig
is held stock opens a popup over the page (a framed box with the trig's values - its text reads like the retrig
settings, a RATE 1/16 among them [inferred from the screen]); UP, DOWN and RIGHT (the control) leave the same popup; a
single tap changes nothing in the pattern, the sequencer or the LEDs, and after the trig's release the screen is as
without the arrow. So stock does use held trig + arrow (its popup, edits from there [inferred]): rui1046 never takes UP
under a stock trig. On a poly track the trig is the host's (stock never saw it, so its popup never comes): there UP is
taken at once, no chord wait needed (the user's decision, 2026-10-22).

What rui1046 binds (rui.c `u46`, `UPH()` = UP held by stock, the page or taken on a poly track):
- **UP + TRIG / LFO / FX / YES** = TRK + TRIG / LFO / FX / YES, which stay (legacy). UP + YES needs UP held 3 ticks
  (100..150 ms) first: in a menu UP then YES pressed a little early stays stock's (u46.yes_early counts those). With UP's
  map on the glass (the host's KEYS page, opened by UP held) UP + YES asks the SIDECAR page (30 0 1 0 again) instead of
  leaving, so the map's release leaves it open. YES on the page UP + TRIG / LFO / FX opened while UP is still held is
  the page's (up_used, as tk.used). A combo marks k44.up_trig: no map for that hold.
- **UP + SRC** (the page closed, no trig held - seq mode's or stock's, whose SRC is the lock page): the selected track's
  source list in one press. SRC goes to stock (the SRC page, the 1027 view); on GRANULAR / WAVETABLE / MULTISAMPLE
  u46_tick opens the bank list on knob A once the view shows the host's frame (within a second), as knob A's first turn
  would (ls_enc); on DSP SAMPLE stock gets SMPL instead (a press and release through STOCK_KEY) and the list opens on
  knob D (1045's path). Any other track: SRC alone. Why SRC: SRC alone already shows the view; the one thing a single
  press can add is the list (the POOL bank), which otherwise needs a turn.
- **Poly track, a trig held: UP + RECORD / STOP / PLAY** = the steps' copy / paste / clear (2D 0A 13 / 14 / 15, src 1,
  the held mask), as trig + FUNC + REC / STOP / PLAY (kept). On a poly track (seq mode) with a trig held (sq.down, or
  the page's) UP is taken at its press (u46.seq; no chord wait): the user's call - stock never saw that trig (it is
  the host's), so stock's held trig + arrow has nothing to act on there. Order: the trig first, then UP (UP first, then
  a trig, is UP + Tn). Without a held trig UP + RECORD / STOP / PLAY is stock's transport, nothing new. On a normal
  track nothing here applies.
- Not bound (free on stock, kept for later): SMPL, FLTR, AMP, NO, PAGE, the pads, T14..T16.

[measured, `sq_emu.py upcombo`]: UP + TRIG -> 30 0x10 1 0, again 30 0 0 3, TRIG to neither side (the screen after =
no gesture), UP held 0.5 s with a combo asks no map; UP + LFO 30 1 1 0; UP + FX 30 2 1 0; UP + YES (UP 200 ms first)
30 0 1 0 / 30 0 0 3, YES never sent; YES 25 ms after UP: no 30 (yes_early 1); UP + TRIG, then YES with UP held: 31 YES
down / up, no close. With the page open UP's press reaches the page (31 UP) before the combo, as for UP + Tn.
[measured, `sq_emu.py upseq`]: T1 + T3 held, UP + REC -> 0A 13 src 1 mask 5; T2 + UP + STOP 14; T2 + UP + PLAY 15; no
31 of UP / REC / STOP / PLAY, BD's track as in the base, no map; seq mode without a trig, UP + PLAY -> 2D 01 1 (stock
played), no 0A.
[measured, `bk_emu.py upsrc`]: GRANULAR (the host draws), from FLTR: UP + SRC -> 4A on (P1 = 5 . F, why 0), the word
unmoved, knob A's turns then 32 0; no drawing host: no list; DSP SAMPLE: UP + SRC -> 29 1 (the view over the SMPL page)
and 4A on with P11 = 5 . C; T1 held in GRID REC (a stock track): no list.

**Cost.** Per key press a few bit tests; u46_tick one compare a tick while waiting (a second at most). Memory: u46 48 B.

Tests [measured, DTEMU_STRICT=1, sequential, rui1046]: the 14 suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td
us), `bk_emu.py all` (with upsrc), `rled_emu.py stockup stockupkeys stocktrigup upstock`, `sq_emu.py upcombo upseq`
PASS (stockupkeys reports its one clash, above). End to end with the real core (rytm-teensy `upt`, RUI_TAG =
RUI_TAG_1043 = SEQ_TAG = rui1046): `sim/seq_e2e.py` and `sim/rui_e2e.py pools latehello` PASS; the default
`sim/rui_e2e.py` run fails the same 36 checks with the host's base (song-mvp 0368224) as with `upt` (plaits keys scope
wave rec play gfx extmach lfo: older page orders), none new [measured: a second run of extmach machines srcwave on
`upt` = the base's].

**Build rui1046** (rui1045's mods and parameters): `build/b.sh rui1046`; verify PASS.


## 1047: UP + AMP opens the INSERT page on its OUT view (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1047, 2026-10-22, DTEMU_STRICT=1. No hardware. Host half:
rytm-teensy `upamp` (core/ui/remote.cpp `kPageInsOut`, page_ins.cpp `ins_open_out`, the device's table
`core/ui/page_keys.h`, docs/STEREO.md "Where to set it", docs/UI-THEMES.md "The device's shortcuts").

**What.** The user's request: UP + AMP opens the stereo / POST OUT view (OUT TRK / PRE / POST, LEV, PAN, WID, DEC; the
INSERT page's third view, otherwise YES twice away) of the selected track. Stock 1.73 first: UP held + AMP is FREE on the
main screen, in GRID REC and in GRID REC with a trig held (AMP alone + what UP alone leaves), and SEQ in a menu (UP tapped,
then AMP) [measured, `rled_emu.py stockupkeys`, the stock image, UPKEYS=AMP: main FREE, grid FREE, gridtrig FREE, menu SEQ;
all four contexts leave it free, as design 1046 had it]. A trig held in GRID REC + AMP is stock's lock page, so the new
combo is not taken under a held trig (the host's in seq mode, stock's otherwise), as UP + SRC.

**Message.** The form of UP + FX: `30 1 <page> <on> <reason>` with the page byte 3 (INSERT page on its OUT view; UP + LFO
1, UP + FX 2, TRK + TRIG 0x10 + t). No extra sub-view byte: the 30 stays 10 bytes. An older host reads the unknown
page byte as 0 (its SIDECAR page): UP + AMP then still opens the remote page, on SIDECAR, instead of doing nothing. With
the page already open UP + AMP sends the 30 again (the host goes to the OUT view), never a leave (as UP + FX). rui.c:
`PG_INSOUT 3`, `K_AMP 0x34`, the block after UP + FX's, `u46.amp` counts it; AMP press and release reach neither stock
(its AMP page would open under ours) nor the host (no 31 0x34). UP only: TRK + AMP stays stock's (`rled_emu.py upamp`:
AMP alone, TRK + AMP, UP tapped then AMP and T1 + AMP change on rui1047 what they change on stock, main screen and GRID REC).
UP + AMP is a combo as UP + FX: no map for that hold (k44.up_trig), YES on the page it opened while UP is still held is
the page's (up_used), the INSERT page's own opens counters (ins_opens / ins_hints) count it.

[measured, `sq_emu.py upcombo`]: UP + AMP -> 30 3 1 0 and nothing else, AMP not sent, no map asked, u46.amp 1; UP + AMP
twice (page open the second time) -> 30 3 1 0 twice, no 30 off; UP + LFO then UP + AMP with the page open -> 30 1 1 0, 30 3 1
0; T1 held (a trig, the page closed) + UP + AMP: no 30 3.

**Cost.** One compare per key press when AMP is pressed; u46 gained a word (52 B).

Tests [measured, DTEMU_STRICT=1, sequential, rui1047]: the 14 suites (cu frz fxin mrep pc rled rui sfu sfx sp sq sv td us)
PASS (rled with its 1046 list plus `stockup stockupkeys stocktrigup upstock upamp`: stockupkeys reports 1046's one clash,
gridtrig + RECORD / PLAY, and AMP FREE in main / GRID REC / trig held, SEQ in a menu), `bk_emu.py all` PASS (306 checks,
with the rui1043 base for dspold), `sq_emu.py upcombo upseq` PASS. End to end with the real core (rytm-teensy `upamp`,
RUI_TAG = RUI_TAG_1043 = SEQ_TAG = rui1047): `sim/rui_e2e.py pools latehello upamp` PASS (upamp: 30 page 3, the core's frame is
INSERT OUT with A OUT / B LEV / C PAN, the panel equals the frame) and `sim/seq_e2e.py` PASS.

**Build rui1047** (rui1046's mods and parameters): `build/b.sh rui1047`; verify PASS.


## 1048: POLY CONFIG in the track menu (FUNC + CHRO); E0's make prompt on every Sidecar machine (emulator only)

Tags as above; [measured] = rytm-emu seq-p2 (50a0139), rui1048, 2026-10-22, DTEMU_STRICT=1. No hardware. Host half:
rytm-teensy `polycfg` (core/ui/page_poly.cpp, docs/SEQUENCER.md "rui1048", docs/SEQ-IDEAS.md E0).

**The user's preferred place.** The per-track poly config (VOICES, ALLOCATION, UNISON, DETUNE, SPREAD, GROUP: the
Analog Four MKII's POLY CONFIG words, SEQ-IDEAS E0) belongs where a Rytm user looks for a track's settings: the stock
track menu, FUNC + CHRO. Research first [measured unless tagged]:
- The menu is TrackMenuView (vtable 0x401ec0fc; 1042's popups probe). On rui1048base (rui1047's sources) it lists
  TRIGS SETUP, PAD SCALE, RELOAD TRACK, SAVE TRACK, U1 .. U5 (0021's slot items, `slots=1`), opening on its first item;
  FUNC + DOWN moves five rows.
- How its list is built [code, re/symbols.toml 0x400f9b38 and 0012 / 0021's notes]: the constructor builds each item
  from four std::function objects (label, action, icon, empty) on its stack, a 0x54-byte MenuItem (menu_item_ctor
  0x40072f50) appended by 0x40072786 to a vector of shared_ptr<MenuItem> at the view's +4 (begin / end / capacity; the
  append also passes the item the list's size first, 0x40072caa: its index [inferred]). Items are built once, at boot. The label is an invoker called at
  draw time (0021's `U<n> <name>` changes without a rebuild).
- Two mods already append there: 0012's SLICE LOOP (a detour at the constructor's epilogue 0x400f9e96) and 0021's
  U1..U5 (0x400f9e9c, chained after 0012's: the two never name each other). A third detour in the epilogue would have
  to join that chain (0021's thunk returns itself, `rejoin = "none"`), and inserting in the middle of the vector would
  mean renumbering the items' indices: both rejected.
- The constructor has one caller [code: `jsr 0x400f9b38` only at 0x400cb5b8, the boot-time view setup], `this` in d6
  and pushed; after it `lea %sp@(24),%sp; tstl %d6` (6 B, nothing pc-relative) and a `beqs` on that test. [measured:
  `--break 400cb5be` on a cold boot of rui1048base is reached once, at ~1369 M, the new view (0x41bfad40) on the
  stack.]

**Built.** `pm_menu_det` (registry detour at 0x400cb5be, elek area) calls pm_menu_add(d6), re-emits the two
instructions and rejoins the `beqs` at 0x400cb5c4 (the flags from its own tstl; d0 / d1 / a0 / a1 are free there: the
constructor just returned). pm_menu_add builds one item exactly as stock (and 0021) do - SAVE TRACK's three
std::function managers (0x400f9a38 label, 0x400f9a8a action, 0x400f9ae6 icon: their captures match, nothing for the
label and icon, the menu for the action), our invokers (pm_label: `POLY CONFIG` into the std::string at a0 through
0x401bcd4c; pm_action: the functor's storage holds the menu; pm_icon: none), menu_item_ctor(item, label, action, icon,
empty, -1, 8), the append, the four functions destroyed. It is the last item, after U5: the stock items and 0012's /
0021's are untouched and nothing names another mod. A heap failure at boot (any of the four blocks null) adds no item.
YES on it (pm_pick, the UI task, as every menu action):
- a sound track selected (SEL_TRACK 0..11; else the popup SOUND TRACKS ONLY, the menu stays),
- a host there that has drawn - the USB port configured and a commit since the port's first hello (pm.c_hello: the
  commit count at that hello); else the popup NO SIDECAR (0021's words), the menu stays. The first build tested a host
  message within the 1 s timeout as ls_dsps does: against the real core (rui_e2e polycfg) that said NO SIDECAR, since an
  idle host sends nothing while the page is closed [measured]; fixed;
- then the menu closes (its vtable +128, as SAVE TRACK's action closes it) and pm.owed = track + 1; the next UI tick
  (pm_tick) opens the page on 30 page `PG_POLY + track` (0x20..0x2B, reason user), or, with the page already open and
  stepped aside under the menu (1042), sends the 30 again: the host goes to that page, and the aside ends when the menu
  has gone. A bank list open (1038) closes first (why 4).
The popup is SAVE TRACK's sequence (std::string, popup_ctor 0x400766e8, a shared_ptr with control block vtable
0x401ccab4, view_show_popup 0x400793f6 through the menu's +100), as 0021's us_popup.

**The message.** `30 1 <0x20 + t> 1 0`: one more page byte in the form 1036 began (0x10 + t the SEQ page of track t).
It names a device-neutral thing - "POLY CONFIG of track t" - the host's page (rytm-teensy `kPagePoly`), so the protocol
stays device-agnostic; the Rytm specifics (the track menu, FUNC + CHRO) are in the host's per-device table
(core/ui/page_keys.h row `poly`). The edits are the page's knobs (32) and keys (31) as on every Sidecar page; the host
applies them as its console's `seq=poly:T:...`. An older host reads an unknown page byte as 0: its SIDECAR page opens
(nothing breaks).

**The make prompt (UP + TRIG, 30 page 0x10 + t) on every Sidecar machine.** 0026 sends that 30 for any selected track
(1037); which tracks may become poly tracks is the host's (`can_seq`: since E0 only an analog machine is refused). So
no Rytm change was needed for it; the host's texts changed (the explain prompt now only for an analog track, its old
"mono machine" reasons gone, FREEZE's future place marked, `FUNC+CHRO: POLY CONFIG` on the make prompt).

Tests [measured, DTEMU_STRICT=1, sequential, rui1048 sha256 d0c9568b..; the machine shared with other builds]:
- `bk_emu.py rui1048 polymenu`: the host drew after the hello: FUNC + CHRO, DOWN x 9, YES -> 30 0x20 1 0 once, pm adds 1
  picks 1 opens 1, TrackMenuView no longer on top, the host's frame on the glass; TRK + SD first -> 30 0x21; the page
  open (TRK + YES, the host's real mask): the menu steps it aside, YES -> 30 0x20 again (hints 1, no leave), the frame
  back; no host frame: no 30, the PopupWindow (401d6e18) on top, nohost 1; a frame only before the hello: NO SIDECAR.
- `rled_emu.py rui1048a menustock` (rui1048's code before the host-test fix; the menu part is the same): items 0..8 equal
  rui1048base (rui1047's sources) without the scroll bar, the four stock items' rows equal stock 1.73's, item 9 new;
  YES on items 0..4 as rui1048base, on TRIGS SETUP / PAD SCALE as stock 1.73; the menu opened on both images.
- The 14 suites and bk: cu frz fxin mrep pc rui sfu sfx sp sq sv td us rc=0 each; `bk_emu.py all` rc=0 (321 checks, with
  polymenu; the rui1043 base for dspold); rled (1047's list plus menustock) rc=1: only 1046's known stockupkeys gridtrig clash (UP + RECORD / PLAY under a held trig in GRID REC), menustock and every other check PASS.
- End to end with the real core (rytm-teensy `polycfg`, RUI_TAG = RUI_TAG_1043 = SEQ_TAG = rui1048): `sim/rui_e2e.py pools
  latehello upamp polycfg polymake` rc=0 ALL PASS (polycfg: BD to PLAITS, the menu item -> 30 page 0x20, the core's POLY
  CONFIG page "PLAITS: NOT A POLY TRACK", YES -> "4 NOTES 4 INST 2.92%", knob A x 3 -> "3 NOTES 3 INST 2.19%", NO ->
  30 off and BD's SRC view again; polymake: UP + TRIG's make prompt on PLAITS JUNO DIGIDRUM DSP SAMPLE DAISYSP WAVETABLE
  GRANULAR MULTISAMPLE 6-OP FM, the analog BD explained); `sim/seq_e2e.py` rc=0 ALL PASS.
- A first suite run was void (the rui1048 base was rebuilt under it); its rui failure (one key-timing check) did not
  come back in the clean run.

**Cost.** Boot: one more item (0x54 B + three small blocks of heap, once). Per tick one load and compare (pm.owed).
Memory: pm 32 B. The menu's draw is stock's (one more row's label invoker when it scrolls into view).

**Build rui1048** (rui1047's mods and parameters): `build/b.sh rui1048`; verify PASS.

## 1049: SOLO reported (2D 0D); FUNC + YES on the SRC view opens the bank list's browser; 16 send FX label tables (emulator only)

Tags as above; [measured] = rytm-emu seq-p2, rui1049, 2026-10-23, DTEMU_STRICT=1. No hardware. Host half: rytm-teensy
`fixes1` (fix1049: core/seq/seq.cpp SOLO, core/ui/page_wavegrain.cpp, core/host_link.cpp; docs/SEQUENCER.md, POOLS.md).
From the hardware pass of rui1048 + the Pi (2026-10-23): (3) soloing a Rytm track left the Sidecar voices playing while
MUTE silenced them; (4) FUNC + YES on DSP SAMPLE's SRC page opened nothing (SMP OFF, the SAMPLES list empty: every project
made before the pools); (8) the Pi has 9 send FX TYPEs with labels since SPACE, 0029 kept 8.

**SOLO.** Stock keeps the soloed tracks in a BE word next to the mutes: `0x407c23c5`, bit t = track t [measured: CC 93
(Track Solo, re/subsystems/midi-cc.md) value 1 on SD's channel 2 -> 0x0002, on BD's channel 1 -> 0x0001, either value
1 or 127; CC 94 on channel 2 writes the mute word 0x407c23c3 -> 0x0002 as MUTE + SD does; mirrors 0x8000ed9e and the
settings copy 0x4131899d move with it]. sq_poll reads it beside the mutes (one more load and compare a tick) and sends
`2D 1 0D <lo7> <hi6>` on a change and in every resync (Q_SOLO, after 05: the resync is now 08 01 02 05 0D 06 07 09).
Device-neutral: "the soloed tracks" as 05 is "the muted tracks"; the host silences the tracks not soloed exactly as muted
ones. An older host ignores an unknown 2D kind (rytm-teensy seq.cpp's default), so no version or capability is needed;
an older Rytm never sends 0D. sq.solos is appended at the struct's end (sq_emu.py reads the fields before it by offset).

**FUNC + YES on the SRC view.** With the page and the bank list closed, the SRC view of a banked machine (GRANULAR,
WAVETABLE, MULTISAMPLE) or of DSP SAMPLE showing (the host draws it), its track selected, no seq-mode trig held: FUNC +
YES opens the list on the current entry (4A 1 .. why 0; DSP SAMPLE: P11, knob D) and asks the host's file browser at
once (4A 3 .. why 6, 1040's browse state set as its FUNC + YES in the list does). The YES and its release are eaten;
stock 1.73 binds nothing to FUNC + YES there (the hardware report: "opens nothing"). The host aims an OFF entry at the
bank's first free row (why 6 only; in the list FUNC + YES on row 000 stays refused). Then 1040 as before: YES on a file
sets the row, the browser ends (4A 0 0), the list stays on that row, YES commits (48). ls.srcyes counts these.

**16 label tables.** 0029 sfu.c NLT 8 -> 16 (2080 B of the elek area's .bss instead of 1040). The hello's caps byte is
now 3: bit 1 tells a host that the Rytm keeps 16 tables (the host sends the labels of 16 TYPEs, else 8 as before).
sfu_emu.py's offsets of the fields after lab[] move by 130 x 8 (DL), us_emu.py's one read too; rui_emu's splash check
reads caps 3.

Tests [measured, DTEMU_STRICT=1, rui1049 sha256 8104f08c..; the machine shared]:
- `sq_emu.py rui1049 solo`: SD soloed by CC 93 before the 2E -> the resync's 0D 02 00, BD too -> 03 00, SD off -> 01 00,
  BD off -> 00 00; the mutes stay 05 00 00; `state`: the resync 08 01 02 05 0D 06 07 09 (0D 0 0).
- The 14 suites and bk: cu frz fxin mrep pc sfu sfx sp sq sv td us rc=0; rui rc=1 in the first run (frame / escape / pass
  / own timing checks while the Pi kernel and the host tests built beside it), rc=0 run again alone; `bk_emu.py all`
  rc=0 (321 checks; it needs build/emu/rui1043's manifest, copied from rui1048's checkout); rled (1048's list) rc=1: only
  the known stockupkeys gridtrig clash (UP + RECORD / PLAY under a held trig in GRID REC), 873 PASS, menustock PASS.
- sfu: the first run failed typelist and cost - two offsets past lab[] (X_TIME, the order list at 1284, us_live at 5378)
  not moved with NLT; fixed (DL), rc=0.
- End to end with the real core (rytm-teensy fixes1, RUI_TAG = RUI_TAG_1043 = SEQ_TAG = rui1049): `sim/rui_e2e.py pools
  latehello upamp polycfg polymake dspsrcyes` rc=0 ALL PASS (dspsrcyes: SMP OFF on DSP SAMPLE's SRC view, FUNC + YES ->
  4A on, 4A on 3 srcyes, the core's browser on A003 - the first free row after the card's seeded A001 / A002 -, SET A003,
  YES -> 48 0 10 3 0 1, the waveform, the pad's trig smp 3 slot 3); `sim/seq_e2e.py` rc=0 ALL PASS (solo: BD's seq notes
  0 with SD soloed, 20 with BD soloed, 20 with none).

**Build rui1049** (rui1048's mods and parameters): `build/b.sh rui1049`; verify PASS.

## 1050: the Rytm side of the Sidecar sequencer's top 8; UP's map over an open page; SEED named on DAISYSP / DSP SAMPLE (emulator only)

Tags as above; [measured] = rytm-emu seq-p2, rui1050, 2026-10-24, DTEMU_STRICT=1. No hardware. Host half: rytm-teensy
`seqrytm` (core/seq/seq.cpp, core/ui/page_seq.cpp, core/ui/page_keys.h; docs/SEQUENCER.md "rui1050", docs/UI-THEMES.md).

**Almost all of it is the host's.** The SEQ page, its TRIG view and the lock pages are host-drawn pages; the Rytm already
sends what they need: TRIG, the trig keys, YES / NO / the arrows and the encoders' pushes (31) with the page open (the
host's catch mask) and in seq mode with the page closed (1032 / 1036), the turns with FUNC (32's func byte). The new pages
(DEFAULTS / SCALE / RANDOM without a held trig, TRIG / RTRG / FX under held trigs, the track menu's PLAY MODE and PRINT RND)
and the lock pages' gestures (a long encoder push: that lock's COND; FUNC + push: its SLIDE) need no new message:
- **FUNC at a push.** 31 carries no modifier. The host's SEQ page now catches FUNC (0x80) in its mask (37): key_owner gives a
  caught FUNC to both sides (2, as since 1022), so stock keeps it held (its FUNC combos are unchanged) and the host sees 31 0x80
  down / up. No Rytm change. [measured, `rled_emu.py rui1050 stocklockpush`: with the page open and the SEQ page's mask
  (the encoders, their pushes, FUNC) a long PUSH_A gives the host 31 0x70 1 / 0, FUNC + PUSH_A 31 0x80 1, 0x70 1, 0x70 0,
  0x80 0, and stock's state (the pattern, the sequencer, the selected track, every LED, the kit words) equals the run
  without the gesture.]
- **Stock on its own lock page** [measured, the same test on the stock image: GRID REC, T1 held, SRC]: PUSH_A held 0.5 s
  and FUNC + PUSH_A change only the glass - stock shows that knob's value in place of its label and its long name in the
  header while the push lasts (a peek), nothing in the pattern, the sequencer or the LEDs. So neither gesture clashes with
  a stock action; under the Sidecar's lock pages the pushes are caught (stock never sees them) and FUNC alone does nothing
  there.
- **A turn right after a push** [measured, rytm-emu, the stock image on FLTR and rui1050 with the page open alike]: a turn of
  the same encoder ~0.3 s after its push's release does not arrive (stock's screen does not change; 0026 gets no event, so
  no 32), 0.75 s after it does. Stock's own guard, not 0026's: after the long push (COND) the first turn wants a short wait.

**UP's map over an open page (the open item of bug 5).** 1044's map is asked only with the page closed (49 1 4). Now UP held
alone UP_MAP_TICKS with the page open (not stepped aside: then UP is a stock menu's cursor) sends `49 1 5 1`, its release
`49 1 5 0`. A new sub-id, device-neutral ("the modifier held alone over the open page"): an older host ignores an unknown
49 sub-id, where it would have closed its page at a 49 1 4 0. The host shows its KEYS page as the map and the page under
it again at the release; UP alone still steps no page (fix1049). UP + YES with that map up leaves as before (k44.map_page:
1044's SIDECAR request is only for a map asked over the stock screen). A trig or a combo with UP: no map, as before; a held
trig on a poly track takes UP (1046's u46.seq): no map. rui.c: k44 gains map_page and pmap_on / pmap_off (appended).
[measured, `rled_emu.py rui1050 upmappage`: TRK + YES, UP held 0.6 s -> 49 1 5 1 then 49 1 5 0, no 49 1 4, pmap 1 / 1;
UP tapped: none; UP + T3: 49 1 1 3, no map; UP held + YES: 30 off (no 30 0 1 0); `upmap` (page closed) unchanged; end to end
`sim/rui_e2e.py upmapover`: the core's KEYS map over SIDECAR, SIDECAR again after the release]

**SEED MOD's slot named SEED (0021).** R1b reads the seed's modulation from a machine param the machine leaves free (a scene
or PERF lock on it moves the seed). Measured against the host's machines (each P1..P16's reader in rytm-teensy core):
DAISYSP's SMPL B (P11, "FB") and DSP SAMPLE's SRC F (P6, "FB") are never read by the host (DSP SAMPLE's feedback is fixed);
both use record pointers to 0021's `dsp_n11` / `dsp_s11`, which now read `Seed` / `SEED` (EXT_SLOTS 1; the EXT_SLOTS 0 build
keeps c127fe8's bytes). 6-OP FM's P9..P12 and JUNO's P9..P16 are free too, but their SMPL page is stock's (6-OP FM's A..D
stock records, `us_page_record`'s `k < 4`); naming one would need code in 0021's .us1, which has 4 B left: not done - the
host takes P12 (stock's BR) as their SEED slot. PLAITS, DSP SAMPLE's SMPL page, MULTISAMPLE, WAVETABLE and GRANULAR read
all 16 params (no free slot); DIGIDRUM's P9..P16 drive the Rytm's own sample layer. A user machine names its free param
itself (1A META; the convention, docs/SEQUENCER.md).

**Messages.** New: `49 1 5 <on>` (Rytm -> host). None other (the host's sequencer state needs nothing new: SEQUENCER.md).

Also: with the page open UP's press still reaches the page (31 UP: a list's cursor there), and only a trig (UP + T1..T13)
or a combo marks the hold a combo; UP held 0.4 s with an arrow, a turn or T14..T16 also shows the map (harmless: the map
goes at the release).

**Cost.** UP's press: one more compare; dp_tick the same test with one flag more. Memory: k44 +12 B. 0021: `Seed` / `SEED`
for `Feedback` / `FB` (-4 / +2 B of .ext8 before alignment).


Tests [measured, DTEMU_STRICT=1, sequential, rui1050 sha256 720ab03f..]:
- The 14 suites and bk: cu frz fxin mrep pc rui sfu sfx sp sq sv td us rc=0; `bk_emu.py all` rc=1 in the run beside the
  host's builds (scale, dspold: timing), rc=0 run again alone (`bk_emu.py rui1050 scale dspold`); rled (1048's list plus
  upmappage stocklockpush) rc=1: only 1046's known stockupkeys gridtrig clash (UP + RECORD / PLAY under a held trig in GRID
  REC), every other check PASS.
- End to end with the real core (rytm-teensy seqrytm, SEQ_TAG = RUI_TAG = RUI_TAG_1043 = rui1050): `sim/seq_e2e.py` rc=0 ALL
  PASS (new: r50dir PEND's order 1 2 3 4 3 2, r50spd 3/2, r50key E4 -> Eb4 in C minor QNT PLAY, r50seed a fixed seed's
  same random notes on two PLAYs, r50rtrg CNT 4, r50fx JMP 4 (step 3 never), r50cond the lock on 1:2 in the file, r50slide
  the lock's slide in the file, r50menu PLAY MODE REV and PRINT RND; trigview's TRIG x4 back to the notes); `sim/rui_e2e.py
  pools latehello upamp polycfg polymake dspsrcyes upmapover` rc=0 ALL PASS.
- Flash rehearsal rui1049 -> rui1050 (rytm-emu-osup tools/rehearse_flash.py, the real erase / program timings): 9/9 PASS.

**Build rui1050** (rui1049's mods and parameters): `build/b.sh rui1050`; verify PASS.

## 1051: LIVE IN and CHOP in the machine list; UP's map not in stock lists; the trig LEDs after GRID REC and after PAGE (emulator only)

Tags as above; [measured] = rytm-emu seq-p2, rui1051, 2026-10-24, DTEMU_STRICT=1. No hardware. Host half: rytm-teensy
`chop` (core/chop, core/ui/page_chop.cpp, core/livein; docs/CHOP.md, docs/LIVE-IN.md section 4).

**Machines 48 LIVE IN and 49 CHOP** (0021: ext_render, voice flags 0x78 / 0x18; 0021 design.md "1051"). Listed on every
track (home / mask word 0x401bf1dc = -1, as 44) with 0026's names `LIVE IN` / `LVIN` and `CHOP` / `CHOP` (registry
patches 0x401bf124..0x401bf130). Their SRC pages list MULTISAMPLE's shared records (as 46 / 47, 1034), set up by cu_setup /
cu_src_setup for the machine using them (CU_IDS copied to 48 / 49): LIVE IN INPT GAIN GATE HOLD MON ATK DEC SUS (page 2:
REL on P9, the rest unused), CHOP SRC SLC TUNE MRPH SEED NBR VEL LEV (page 2: STUT SLEN TAPE TTIM ATK DEC DIR LOOP, each
fully down = the slice's own setting). Value texts 13..26 (cu_text: INPT L R L+R STR, MON ALW TRIG, GATE OFF / -80..-20 DB
rounded as the host, SLC 1..64, TUNE -24..+24, the percentages, SEED OFF / n, STUT SLC / X2..X16, TAPE SLC OFF STOP SPIN,
DIR SLC FWD REV, LOOP SLC OFF FWD PING, the times SLC / n, DEC SLC / n / HOLD at 127). CHOP's SRC is a SAMPLES row
(ls_banked: the bank list and its browser, as GRANULAR's).
- **Page-2 defaults.** set_machine leaves page 2 as the stock sample page's words (TUN 64, LOP 100 .. [measured, cu_emu]):
  on CHOP those would stutter, tape-stop, reverse and loop every hit. cu_prep (set_machine's entry; the detour now also
  passes the track) notes a LIVE IN / CHOP choice made in the machine list (MachineListView on top: a kit, sound or
  project load that calls set_machine keeps its own words [inferred: those paths not measured]); cu_defs_tick writes P9..P16's defaults as knob turns (SET_PARAM +
  kit_param_changed, us_set's way) once the machine list has closed (MachineListView 0x401e5bf4 not on top: its cursor's
  previews call set_machine too) and the track still plays that machine; a choice that went is dropped.
- **48 from the host** (wr_tick): LIVE IN / CHOP are refused (status 1) when the shared SRC records, or for P9..P16 page
  2's, are set up for another machine - as MULTISAMPLE / WAVETABLE / GRANULAR since 1036 (code review M1).

**UP's map in stock lists (the hardware report on rui1049).** UP held to scroll the machine list popped the host's map
(49 1 4 / 5): the list's held UP is stock's auto-repeat. overlay() now also notes a list view (a class name ending in
ListView, List or Browser: the machine list, the sound / sample browsers), and the map is asked only where UP is not a
stock cursor (up_cursor: an overlay or a list). The main screen and an open Sidecar page keep 1044's / 1050's map.
[measured, `rled_emu.py rui1051 upmaplist`: in the machine list UP held 2 s runs the cursor to the top, no 49 1 4 / 5,
the screen equal to stock 1.73's same run but for the list's scroll bar (rui's list is longer); `upmapmenu`: FUNC + CHRO's
track menu, UP held: no map, the menu's cursor at the top as with UP tapped; `upmap` / `upmappage` unchanged]

**The trig LEDs after GRID REC (the hardware report on rui1050: a poly track, GRID REC with the SEQ page open, the host's
34 on the trig keys; REC pressed: the screen stock's again, all 16 trig LEDs stayed GRID REC's dim red, 1 / 5 / 9 / 13
brighter, until stock changed each - PLAY's playhead, a TRK press).** Not reproduced: in rytm-emu stock's sends at REC
off reach the shadow and the hand-back writes them (`sq_emu.py recleds`, the page left after REC off with the host's 34
painted: every trig and PAGE LED equal to the same run without page and 34; `rytm-teensy sim/seq_e2e.py recleds` with the
real core: T1 / T3 placed in GRID REC, REC off, all 16 dark as stock's). Two changes from reading the code [inferred]:
- the hand-back (led_restore) writes stock's last selector bytes of LEDs 0..15 (0x20..0x23, now shadowed: shs) after its
  last slot colours, and the whole of it again LED_AGAIN (4) ticks later: a hand-back that crossed stock's own repaint of
  the same moment, or bytes the panel MCU lost at 156 250 baud (the emulator does not model the rate), end with what
  stock last sent either way;
- a 34 whose paint missed the LED lock (stock's LED senders hold it: a try-lock, `led_busy`) was dropped: `fresh` lasted
  one tick, so the trig LEDs kept the previous 34 until the host sent another. Now owed until painted (led_owed, as
  pg_tick's pg_fresh always was). This is the likely cause of the next report too.

**PAGE moved the PAGE LEDs, not the trig LEDs (the hardware report on rui1050: a 2-page poly track, GRID REC, stopped;
playing it worked).** The host's page did move (its PAGE LEDs are its 2F, painted at the next tick when the lock is busy:
pg_fresh); its 34 for page 2's trig LEDs could be lost to a busy lock (above) and, stopped, no later 34 came to repaint
them; playing, the playhead sends one every step. [inferred: the emulator never contends for the lock; end to end with the
real core, `rytm-teensy sim/seq_e2e.py pagestop` (page open) and its page-closed run: T1, PAGE, T3 stopped -> the host's
steps 1 and 19, the trig LEDs page 2's (T3 lit, T1 dark), page 2's PAGE LED the lit one - PASS before and after] The host
had a second cause, the same report's touchscreen half (one page while stopped, two once playing): on PATTERN scale the
host took a track's length from the track's own length byte until the clock ticked; it now takes the pattern's
(rytm-teensy docs/SEQUENCER.md "rui1051 fixes"). No Rytm change for that: 2D 04 already reports the pattern's length
and mode.

**Messages.** None new (LIVE IN / CHOP are 33's / 0x04's voice flags 0x78 / 0x18; the host side's).

**Cost.** uart_byte: one range compare more per byte; led_restore: 8 B more a hand-back, once again 0.2 s later. Memory:
shs 4 B, led_again 4 B, led_owed 1 B; cu +12 B (dm dt dtick defs).

## 1052: the project slot reports (4B) - the Sidecar's projects keyed by the Rytm's slot (emulator only)

Why: the Sidecar keyed a project's files by the Rytm's project name, so RENAME looked like a new project, SAVE AS left
the copy without its files, and the user's two projects named PRESETS (slots 1 and 2) shared one set of files. The Rytm
has 128 fixed project slots and no ID inside a project: the slot is the identity [measured, rytm-emu rui1051, the
research of 2026-10-26: rytm-teensy docs/superpowers/specs/2026-10-26-project-slot-identity-research.md]. 1052 reports
the active slot and the project manager's slot events; the Sidecar keys a project by its slot and copies / trashes its
files with them (rytm-teensy docs/superpowers/specs/2026-10-27-project-slot-keys-design.md).

**Messages (Rytm -> host; the host sends nothing new, 0022's router unchanged).** `F0 7D 52 54 4B 01 <op> ... F7`, slots
1-based in two 7-bit bytes `<n >> 7> <n & 0x7f>` (0 none):

| op | body | when |
|---|---|---|
| 00 ACTIVE | `<slot hi lo> <name, up to 15 ASCII>` | the active slot (0x405c8e4d, signed, 0-based, -1 none) or the name (0x407c89d3) changed - polled each UI tick; after each hello; every 5 s unchanged (PJ_EVERY) |
| 01 SAVE | `<from hi lo> <to hi lo>` | save's entry 0x400b0738(project, slot, cb), slot >= 0; from the active slot then (0: after CREATE NEW) |
| 02 PASTE | `<src hi lo> <dst hi lo>` | write-slot called from the paste (return 0x4003524c); src the slot the last COPY (0x4003502c) took, 0 none |
| 03 CLEAR | `<0 0> <slot hi lo>` | write-slot from the clear job (0x40051ae6: CLEAR, INIT NEW) or the init job (0x40051a74: FUNC + PLAY) |
| 04 DELETE | `<0 0> <slot hi lo>` | delete 0x40034a54(lib, slot), once per selected slot |
| 05 RENAME | `<0 0> <slot hi lo>` | write-slot from the rename job (0x400519a8) |
| 06 LOST | `<n hi lo> <0 0>` | n events dropped (the 32-entry ring full, or a second producer at the same instant) |
| 07 WRITE | `<0 0> <slot hi lo>` | write-slot from any other caller (Transfer / SysEx receive paths, not traced): the host logs it |

The hello's caps byte gains bit 2: 1052's caps = 7 (36, 1049's 16 label tables, 4B).

**Opcode registry.** 4B is the project reports' (sub-ids 00..07 used; 08..3F reserved for projects). 4C is the next free
opcode: the kits' SAVE / RELOAD reports planned on this branch take 4C (or a 4B sub-id range agreed here).

**Hooks (registry detours, four; the displaced bytes re-emitted as words).** All in the project job task [measured
stacks, a7 0x413e3bxx: the research's break points and `brk.sh t_saveas 7500 400b0738`, 2026-10-27]:
- write-slot 0x40034e98 (lib, slot), `lea -32(sp),sp; moveq #127,d1` (6 B): pj_write(return address, slot) - the caller
  by its return address (above), save's own write (0x400b082e) and write-slot's call of itself (0x40034f4a) skipped.
- delete 0x40034a54 (lib, slot), `move.l d2,-(sp); moveq #-1,d0; move.l 12(sp),d2` (8 B).
- copy 0x4003502c (lib, slot), `link.w fp,#-28; movem.l d2-d3/a2,(sp)` (8 B): the clipboard's slot, no message.
- save 0x400b0738 (project, slot, cb), `lea -48(sp),sp; movem.l d2-d4/a2-fp,(sp)` (8 B); since the core-ar2 port,
  ev_project_save from its own site there (see "Three sites on core-ar2's routes" at the end).
The C halves note (op, a, b) in a 32-entry ring under a TAS lock (one producer at a time; a second one at the same
instant counts as LOST, never spins - TAS is ISA_B, assembled for -mcpu=5475). pj_tick (UI task, from rui_tick after
the first hello) sends through send()'s try-lock: LOST first, the events in order, then the ACTIVE only when no event
waits (the host sees SAVE 1 -> 4 before ACTIVE 4). Nothing waits; a busy sender leaves the rest for the next tick.

**Tests [measured, rytm-emu seqp2, DTEMU_STRICT=1]:** `tools/emu/pj_emu.py rui1052 all` - the research's panel
sequences (its proj_ops.sh, ported) from the us_base snapshot (PRESETS in slots 1 and 2, slot 1 active and write
protected) with a host on the Overbridge link keeping every SysEx:
- hello: caps 7 in each 35, ACTIVE 1 PRESETS after it, no event;
- saveas (slot 4): SAVE 1 -> 4 before ACTIVE 4; saveto (occupied slot 2, OVERWRITE): SAVE 1 -> 2, ACTIVE 2;
  saveto_empty (slot 5): SAVE 1 -> 5, ACTIVE 5, the card's slot 5 written;
- copypaste (1 onto 3): PASTE 1 -> 3, the active stays 1, the card's slot 3 = PRESETS;
- clear (2): CLEAR 2, the card's slot 2 changed; delete (2): DELETE 2, slot 2 empty; init (empty slot 6): CLEAR 6;
- rename (2): RENAME 2, the card's slot 2 renamed, the active report unchanged;
- locked: CLEAR on the write-protected slot 1 - the Rytm refuses (WRITE PROTECTED), no event;
- from slot 2 loaded (loaded2): clearactive - CLEAR 2, the ACTIVE stays 2 PRESETS (the RAM project and its name kept
  while the card's slot 2 is NEW PROJECT); renameactive - RENAME 2, then ACTIVE 2 with the card's new name (QRESETS: the
  RAM name follows); loadsave (LOAD slot 1, saving first) - SAVE 2 -> 2, then ACTIVE 1;
- load (slot 2): no event, ACTIVE 1 then 2; createnew: no event, ACTIVE 0; then SAVE AS 5 from there: SAVE 0 -> 5,
  ACTIVE 5; lock (TOGGLE): no event.
The existing suites with rui1052: build/suites/run.sh -j (summary in the commit). rytm-teensy sim/prjslot_e2e.py: the
Sidecar's core against these messages end to end.

**Not in 1052.** A list of the 128 slots' names (for a migration with no questions): the Rytm keeps a 24-byte header
per slot in RAM (flag, version - -1 empty -, name; at 0x41b8134c in rytm-emu after a boot) but on the heap, reached
through objects not understood yet, so not read here. Loading the active slot again (same name) is not reported (the
setter 0x400fa694 with an unchanged value): a paste onto the active slot followed by that reload is seen only when the
slot is left.

**Cost.** Per hooked call ~40 instructions (a compare chain, the TAS, three bytes); per UI tick: one signed byte and up
to 16 name bytes compared. Memory: pj 160 B (the ring 128 B); code ~0.9 KB in the elek area (59120 bytes spare).

### 1052b: the slot list, LOAD, no stale events (the review of 2026-10-27; the user's decisions)

**Messages added** (Rytm -> host, 4B sub-ids; 4C stays free for the kits' reports):

| op | body | when |
|---|---|---|
| 08 LIST | `<first hi lo> <n 8> {<occ 0/1> <name 15, NUL padded>} x 8` | 16 messages (all 128 slots), one a UI tick, after the ACTIVE that follows each hello and after each LOST |
| 09 LIST END | `<count hi lo> <0 0>` | after the 16th LIST: the projects listed; 0x3fff: the table did not look right, no LIST sent |
| 0A LOAD | `<0 0> <slot hi lo>` | the active-slot setter 0x400fa694 called with a slot (a LOAD, also of the active slot again; inside SAVE AS with the new slot) |

**The slot table** [measured, rytm-emu rui1052]: a pointer in .bss at 0x419f2888 (0x41b81340 in every snapshot of these
runs, cold boot included); slot n's 24-byte header at +12 + 24 n: byte 0 = 1 a project there (0 empty or deleted - a
DELETE keeps the version and the name and clears the flag), the name at +8 (16 B, its tail not cleared on a rename:
LIST sends up to the NUL). It follows the card: matched after SAVE AS, PASTE, CLEAR, INIT, DELETE and RENAME (the
pj_*.snap of every pj_emu run). Read only when the pointer is in DDR below the elek area, 4-aligned, and all 128 flags
are 0 or 1; else LIST END 0x3fff and no list (the Sidecar then asks per slot, as before).

**LOAD**: a detour at the setter's entry (`mvs.b 0x405c8e4d,d1`, 6 B, an absolute address; rejoin 0x400fa69a). One call
per LOAD, two per SAVE AS (from 0x400aecde in the job task: the new slot) [measured counts and a break point]. The host
acts on a LOAD of the active slot (a paste onto it then a reload: resolved at once); the others it ignores.

**No host, no stale events**: rui_tick drains the ring while there is no host (the port down, or no hello sent yet):
every event but LOAD counts as LOST, so a host that connects later gets one LOST (and the LIST after it), never old
SAVE / PASTE / CLEAR replayed against the card as it is now. (A LOAD drained is not counted: the boot's own setter call
would otherwise make every connect a LOST.)

**Tests [measured, rytm-emu seqp2, DTEMU_STRICT=1]** `tools/emu/pj_emu.py rui1052 all`, the 1052 tests plus:
- hello: a LIST after the ACTIVE = the card's slots, END count 2, 128 slots a LIST;
- reloadactive: slot 2 loaded, slot 1 pasted onto it (PASTE 1 -> 2, no LOAD), then LOAD of slot 2 again (the active
  slot's load asks only "ANY CHANGES WILL BE LOST. PROCEED?"): LOAD 2, no other event;
- nohost: CLEAR and DELETE of slot 2 with no USB port, then a host: one LOST 2, no stale event, the LIST = the card now;
- load / saveas / loadsave / createnew: their LOADs (load: 2; saveas: the new slot).
Build gate: `tools/build_rui.sh rui1052` (build.py with the rui set + verify.py; `make verify` builds the mod.toml
default set, 0022 keys=1, which can never sit beside 0026's uart detour - registry "never both in one build").

### 1052c: LOAD only from LOAD PROJECT, each LIST twice (the round-2 re-review of 2026-10-27)

**LOAD filtered.** A second detour, at the entry of the helper 0x400aecc0 (`movea.l 4(sp),a0; movea.l (a0),a1`, 6 B,
rejoin 0x400aecc6), keeps the helper's return address in `pj_act_ret`. The setter's detour (1052b) reads and clears it
and pushes LOAD only when it is 0x400b405e (the call at 0x400b405a, LOAD PROJECT). The helper's 9 call sites [code],
driven in rytm-emu with `--count` break points (pj_emu setters) [measured]:

| path | sites hit | LOAD |
|---|---|---|
| LOAD PROJECT (also the active slot again) | 0x400b405a | yes |
| SAVE / SAVE AS / SAVE TO | 0x400b077a, 0x400b0842 (in save 0x400b0738) | no (the SAVE event says it) |
| LOAD + SAVE | all three | one |
| CREATE NEW | 0x400b3d6c | no |
| CLEAR / INIT / RENAME of the active slot, FUNC + PLAY | none | no |

The other sites were not reached by any panel path the emulator drives; a call from them sends no LOAD (fail safe: the
host does nothing it was not told). A same-slot set with no reload (the saves) so never reads as a reload to the host.

**LIST twice.** Each list (after a hello or a LOST) is sent two rounds: slots 1..128, END, slots 1..128, END. The host
acts on a list only when it is whole (all 16 messages, END count = the occupied slots, count > 0, the active slot
occupied) and two consecutive lists are identical. A hello or LOST restarts at slot 1 (a list cut short is never
ended).

**The slot table pointer** stays `inferred` in re/symbols.toml: a data watchpoint (`dtboot --watch 419f2888`, cold boot)
shows its only writes, the .bss clear (0x4000085a) and the lazy getter 0x4017d17e (`move.l %d0,0x419f2888` at
0x4017d1e6) [measured]; the header layout is inferred from snapshots, not traced through the getter.

**Tests [measured, rytm-emu seqp2, DTEMU_STRICT=1]** `tools/emu/pj_emu.py rui1052 all` plus: setters (the site counts
above and the LOADs: load [2], reloadactive [2], loadsave [1], none from saveas / saveto / createnew / clear of the active
slot / FUNC + PLAY); hello (each LIST sent twice, each END after slots 1..128 in order).

### 1052d: the kit reports (4C), the NO + reload key and YES timing rules, the round-3 LOWs (2026-10-28)

**Kit reports** (Rytm -> host, `4C 01 <op> <kit hi lo> <src hi lo>`, kits 1-based; rytm-teensy core/bundle/kits.h
mirrors them on the Sidecar's per-kit files). Through the 4B ring (in order with the project events; with no host
they drain into LOST like the others):

| op | when | function, its callers [measured: pj_emu kits' break-point counts] |
|---|---|---|
| 01 SAVE `<kit> <src>` | SAVE KIT, YES + KIT (PLAYMODE) | kit_save 0x400b119c (project, index, flag): 0x400cd562 (YES + KIT), 0x400dd69a (the KIT menu); src the active kit at its entry. SAVE KIT to K002 from K001: SAVE 2 1, and K002 is the active kit after it (a NO + KIT then reloads 2) |
| 02 RELOAD `<kit>` | RELOAD KIT, NO + KIT | kit_reload 0x400af0d2: 0x400cd4ae (NO + KIT), 0x400dd5de (the menu); the active kit after |
| 03 RESTORE `<kit>` | (kept for 0010-kit-ab's EDITS RESTORED) | not sent: 0010 cannot be in a build with 0021 (excludes, cave7 since fix-1020), so never in the rui set |
| 04 RELOAD ALL `<kit>` | the KIT menu's RELOAD set to ALL (LEFT / RIGHT on the item) | 0x400b131a (kit_reload_key's flag branch) |

Detours (6 B registry, 8 B displaced, as the 1042 wrappers): kit_save `lea -60(sp),sp; movem.l d2-d7/a2-fp,(sp)`,
kit_reload `lea -20(sp),sp; movem.l d2-d4/a2-a3,(sp)`, every kit `lea -28(sp),sp; movem.l d2-d4/a2-a5,(sp)`: the
stock function runs first, the report after it. A LOAD PROJECT sends no kit report (kit_apply is called from its own
stock site, not through these). Stock's NO / YES + SCNE / CHRO / PLAYMODE: the gestures measured by brute force on
the emulator (NO + SCNE 0x400af5e0 RELOAD PAT, NO + CHRO 0x400af64a RELOAD TRK, YES + SCNE / CHRO the saves).

**NO + a reload key under a page** (2026-10-27): a page that catches NO (its mask) keeps NO's press back
(nk.no_def) until NO's release (then the host gets NO down and up: the page's back, as before) or the next key. That
key SCNE / CHRO / PLAYMODE: NO's press is given to stock (an injected key event, as 1040's TRK) and booked stock's,
the key stock's too - stock's reload runs under the page, the host sees neither key. Any other key: NO's press goes
to the host first (order kept), then that key as always. Not when another of the page's keys is already held (a
host combo with NO: sent at once, as before).

**The YES timing rule** (ux1027's review): with the page open (not aside) YES is the host's whenever FUNC (any book)
or a page trig (our_down T1..T16) is down, before the mask is asked - FUNC + YES (UNDO) and trig + YES (the preview)
within the moment before the host's mask has YES. YES pressed with neither down goes by the mask, so on a page whose
mask leaves YES out (ux1027's poly SEQ page) YES held + SCNE / PLAYMODE / CHRO (stock's quick saves) work. The same
for UP / DOWN with FUNC down (the controller, 2026-10-28: the poly SEQ page leaves UP / DOWN to the Rytm - CHRO's
octave shift - and its track menu moves to FUNC + DOWN): FUNC then UP / DOWN is the host's before its mask with them
arrives; UP / DOWN without FUNC go by the mask.

**Releases stock takes**: stock's NO / YES + SCNE / CHRO / PLAYMODE takes that key's release before 0026's ev_key
sees it [measured, the page open or not: the key stayed in stock_down]; at NO's / YES's release those keys are
unbooked (nk.unbooked), and a later release of one still goes to stock (a press nobody booked).

**LOAD from the setter's own stack** (round-3 LOW): the helper detour and pj_act_ret are gone; the setter's detour
reads its return address ((sp) = 0x400aecde when the helper called it) and the helper's (8(sp): the helper has no
frame and saves nothing [code]) - nothing stale when the helper's check fails, nothing another task can overwrite.

**send() and a stock dump** (the sq fetch race, found by the REMOTE KEYS work): the UI-tick send() also waits while the
sender's SysEx state (0x413db244) is set, as isr_send does: a stock pattern / kit dump gives the mutex back between its
parts, and a POS report sent then cut it. The message goes at a later tick.

**Tests [measured, rytm-emu seqp2, DTEMU_STRICT=1]**: `pj_emu.py rui1052 kits` (the table above, the sites' counts, a
LOAD PROJECT without kit reports, no host -> one LOST); `sq_emu.py rui1052 noreload` (NO + PLAYMODE / SCNE / CHRO:
the reload once, neither key to the host, the page open, no key left in 0026's books; NO alone: 31 NO down / up; NO +
LEFT: NO down, LEFT down / up, NO up), `yestime` (FUNC + YES and T1 + YES the host's under a mask without YES; YES +
PLAYMODE stock's SAVE KIT, no YES to the host; FUNC + DOWN / UP the host's under a mask without them, DOWN / UP
alone the Rytm's), `fetchrace` (the stock pattern dump requested at 480..560 M while
playing: whole every time, the POS reports still sent).

### 1052d, review round 5 (2026-10-29)

- **FUNC + NO** (M1): NO is never kept back while FUNC is down (any book) or another of the page's keys is held: FUNC +
  NO reaches the host as FUNC + NO in the order pressed and released (a roll with FUNC let go first included - the
  host's NOTE EDIT delete).
- **Keys never left down on the host** (M2): queue_key drops a press (counted, tx_drop) when fewer than KQ_REL (6)
  places are left, and then its release too; a release is never dropped - with the queue full its own unsent press
  goes out with it, else it is owed (kq_owed) and goes first as room comes. send()'s wait for a stock dump is bounded
  (TXSX_TICKS, 2 s, then it sends anyway: txsx_over). The flag (0x413db244) is set and cleared per SysEx message by
  the sender (pc 0x40002c14 / 0x40002ab6, --watch [measured]); a dump cut by a cable pull (--usb-host-gone 3 M into
  it) leaves it clear [measured], so the bound is a guard only.
- **L5**: SCNE / CHRO / PLAYMODE are unbooked only at the release of a NO / YES that was stock's (the combo stock ran).
- **L6**: FUNC + UP / DOWN go to the host only until the host's next mask (masks unchanged since FUNC went down: the
  moment before it can answer), then its mask decides; only on the host's page (st.active, not aside). UP pressed with
  FUNC down starts no combo map (49 1 4 / 5).
- **L7**: the page leaving while NO is kept back books NO to be eaten: its release reaches neither stock nor a page
  opened again meanwhile.
- **kit_save's other callers** [code + measured]: 0x400cc34a ends in "KIT SAVED!" (0x40255e0f, as SAVE KIT's), a second
  kit-save view: a SAVE report is right for it. 0x40103b62 / 0x40103f46 (and kit_reload's 0x40103afc) are inside
  0x40102f64 (a 2.5 KB-frame job reached by the thunks 0x400a3842 / 0x400a3882, with the file-system strings "VERIFYING
  FILE SYSTEM...", "ERROR - File Not Found" near it: a +Drive / file transfer job, inferred). A SysEx kit dump sent to the
  Rytm (to stored kit 1, to kit 3, to the working kit) reaches none of them and sends no 4C [measured: kprobe, the
  kit dump requested with 0x62 and sent back]; SAVE PROJECT / SAVE AS send none (pj_emu's events lists). If the file
  job ever reports a SAVE, the Sidecar takes it as a SAVE KIT (its record of its working kit files): no data lost.
- **The active kit** 0x800067b8 is written only by 0x4011f82a, which refuses values above 127 (re/symbols.toml
  data.active_kit), 0 from the .bss clear: always 0..127, `& 127` never folds a "none".
- **REMOTE KEYS (0031, branch rkeys)**: it injects at the panel's button level (core_keys_set -> core_stock_buttons,
  the stock panel parser, into the UI event queue), so its keys reach 0026's ev_key / key_body like physical ones: the
  held-back NO, NO + reload key, the YES / UP / DOWN rules and the release books apply to them unchanged (a remote
  TAP of NO is the page's back at its release; a remote PRESS of NO, then a TAP of PLAYMODE, stock's reload). The
  merge must check: the elek area's room for both (0031: 7.3 KB .run + 7.1 KB .bss), the registry (no shared detour
  sites), and that 0031's own injected NO / FUNC go through ev_key (not STOCK_KEY): 0026's injected NO (NO + reload)
  uses STOCK_KEY and so never touches 0031's physical / synthetic books.
- Tests: sq_emu noreload (FUNC + NO rolled; the page closed and opened again while NO is kept back), yestime (FUNC +
  UP / DOWN after the host's next mask: the mask's; FUNC + UP held: no map), fetchrace (ten taps during the dump:
  every down matched by its up; a dump cut by a cable pull leaves the flag clear).

### 1052d, review round 6 (2026-10-29)

- **N1**: the dump wait's count runs on its own flag (txsx_on) and a signed compare - before, a count started on an even
  tick read as already run out (`st.ticks | 1`), so about half of all dumps had 0026's first-tick output inside them.
  fetchrace now checks txsx_over == 0 at every request time (nine, both tick parities).
- **N2**: the bound counts ticks with the flag never seen clear: the audio interrupt's entry (ev_render_in,
  rui_render_in, 1500 / s) notes any moment it is clear (txsx_gap), which restarts the count, so back-to-back stock
  messages are waited out whole (the flag is set and cleared per message [measured]). Tested: eight pattern dumps asked
  at once (about 120 KB): all whole, the wait never ran out. 0026 reports its dropped key presses and the waits run out
  to the host (4D 01 <dropped hi lo> <over hi lo>, on a change, at most once a second; rytm-teensy logs it). A test
  hook (txsx_test, poked: the flag held N ticks from the next key queued, with no gap) drives the overflow: 12 taps
  with it held 30 ticks - 7 presses dropped with their releases, every down on the host matched by its up, 4D 7; held
  100 ticks - the wait runs out after 2 s (4D's over), the keys go out balanced.
- **Parked for 0.3.1** (the user froze the flash scope, 2026-10-29):
  - N4: a repeat press dropped while the queue is full marks its key so the real release is dropped too (key_body
    never queues repeats today, so not reachable from the panel).
  - N7: after the page closes with NO kept back, NO + SCNE / CHRO / PLAYMODE is no longer stock's reload (NO is eaten).
  - L6: UP pressed before FUNC still starts the combo map (UP held alone, as before).

## 7h: DSP SAMPLE's picker on knob A (2026-10-31, emulator only)

One way to pick on every sample machine: knob A of the SRC page opens the list. ENG and SMP swap **places**, not words: SRC is
SMP STR BRI DMP MIX SEED TUN LEV, SMPL TUN FIN MOD ENG / STA END LOP LEV (0021 writes the SRC row at boot, dsps_p2_order). SMP stays
P11, word 19, record 441; ENG stays P1, word 9, record 416, so saved sounds, locks, NRPN, CC and the 04s are unchanged
(`md_emu.py dspold`: a project of the 0.3.0 image, the same words and 04). 2A keeps its P numbers: sv_word reads P11 through knob A,
P1 from the kit word. ls_enc takes DSP SAMPLE as the banked machines (ls.p 10): the SMPL-page path, ls_dsps, ls_smpl and UP + SRC's
SMPL press are gone, and with them 1045's fallback for a host older than 1045 that ignores the 4A (`dspoldhost`): as on the banked
machines, such a host gets a list nobody draws until NO; every host since 0.3.0 answers. No frame at all: no view, so knob A is 0029's
banked step, as D was. A 0.3.x Rytm with a new host: the host keeps ENG on its SRC view (the Rytm's slot asks tell).

## 7o: the MIDI machine, and 4F, the DIN port (2026-10-31, emulator only)

Host half: rytm-teensy core/midim/midim.h. 0021's half: its design.md "7o". Tags as above; [measured] = rytm-emu mdpage, DTEMU_STRICT=1.

**Machine 50** `MIDI`, on every track (0x401bf1e0 ffff, names by registry patch). SRC: DST CHAN BANK SBNK PROG PB AT MW. SMPL: VAL1..4 SEL1..4. As LIVE IN / CHOP: cu_tab, cu_grp,
CU_IDS, cu_prep's page-2 defaults (all 0; the sample page's stock words would set CC numbers), wr_tick's checks. DST and CHAN are stepped (0x104, 0x110). Value texts 27..32.
mr_flag 0x00: 33's vb says flag 0 with machine 50; the host goes by the machine byte. An older host shows PLAITS's page for it and ignores its reports.

**4F, host -> Rytm:** `F0 7D 52 54 4F 01 <status & 7F> <d1> [<d2>] F7`, one channel message; C0..DF two bytes, others three; anything else counts in rx_bad. 0022's router passes it.
It runs in the MIDI task and calls the OS's port switch 0x4008575e(len, data, 3): DIN only, without the USB mutex, whatever GLOBAL's MIDI port settings say [code]. The OS's sender
0x40001dea writes a 4 KB DMA ring with interrupts masked and spins while it is full, so sysex_body checks the room first (DIN_FREE, that wait's sum, read only): under 64 B spare the
message is dropped and counted (din_drop), the MIDI task never spins. The port is MIDI only when GLOBAL has not set it to DIN sync; the mod does not look. No gate on the machine:
4F sends for any host. [Correction, 2026-10-31: re/symbols.toml's note and the old rytm-mods/build/mainos_emac.dis disagree on these addresses; that .dis is stale. Disassemble
build/stock_mainos.bin.]

Tests [measured, `tools/emu/mi_emu.py TAG all`]: `list` (the list's 29th DOWN, labels, ids, defaults, a pad's 44 and 11, no 04), `steps`, `din` (each message's bytes on MIDI OUT in
order), `dinbad`, `dinburst` (1000 messages at once: no fault; the emulator's UART does not back up, so the drop path has not run), `play` (trigs and their 11s, nothing open after STOP),
`lock` (a PROG lock in its step's 44), `kit` (3B, 33), `saved` (a power-off and a cold boot: machine and words). Against the real core: rytm-teensy `sim/midim_e2e.py`.


## 7ae: the arpeggiator's code (2026-11-01)

`45 01 <track> <lo7> <hi3>` both ways. The MIDI task queues a host write; `arp_tick` (UI task, behind `mr_tick`) writes the active kit's live sound and the project copy, then compares the 12 sounds with what it last said and reports a change: a kit or
pattern change, a load, a paste and a reload all land there; a hello or an open reports all twelve. Cost: 12 byte compares a tick, 10 B a change. It does not follow a sound lock. Hello caps bit 3 (15). UP + FLTR: 30 page 4 (the ARP page), not under a
held trig; stock leaves it free [rled_emu.py stockupkeys, UPKEYS=FLTR]. 0022's router passes 45. The design of what the code means: rytm-teensy core/arp/arp.h.


## 0.5.0: the QUICK PERF knob, the Rytm's scene, a host command (plan-050 Tasks 46, 47; emulator only)

Host half: rytm-teensy core/mod/scene.h (the QPERF knob as the morph fader), core/mod/rytm_out.h (the host command).
Tags: [measured] rytm-emu `feature/qperf` (the pot modelled, `--qperf-sweep`) on the stock images, [code] the
disassembly; every address below is 1.73's, 1.74's by the map (`re/os/1.74.toml`; the code at each one is 1.73's byte
for byte once translated [code, `compare`]). The RAM ones are `[[data]]` entries in both OS tomls, each checked against
the stock instruction that names it (`tools/ostarget.py data OS`).

**Task 46, what the stock OS has (2026-11-05):**

| what | where | how known |
|---|---|---|
| the pot's position, u32 0..255, never cleared | 0x42f9210c, both OSes | [measured] tests/qperf.rs on 1.73 and 1.74: follows every step of a sweep; the panel parser's kind-4 store `move.l d0,0x42f9210c` (0x40082184 / 1.74 0x400821f0) |
| its time stamp (cleared when posted) | 0x42f92110 | [code] the same case, 0x4008217e |
| FUNC held | panel key state 0x418d1340 + 6, bit 5 (0x20) | [measured] FUNC held: byte 6 = 0x20, else 0 |
| the macros on the pot (12 bits) | kit + 0x9bb, a long clamped to 0..0xfff by its reader | [code] accessor 0x400a6da2 (the type-5 handler's), on the object app + 352 |
| the active scene | kit + 0x97e: 0..11, 0xff off (kit 0: 0x41256261) | [measured] SCNE + SD: 01; CC 92 = 3: 02; CC 92 = 0: ff; watch: the only writer is scene_set 0x400a7d68 |
| the mutes | the mute object's + 0x20, bit t = track t (0x41318997 + 3) | [measured] CC 94 on BD's channel and MUTE + SD: written by mute_set 0x400b7902; 0x407c23c3 (SEQUENCER.md's word) is a copy 0x40009a74 makes |
| the PERF macros' live amounts | SRAM 0x8000e57c, 12 x i16, value << 8 | [measured] CC 35 = 0x64: 0x6400 by 0x4011f69e |

`app()` is 0x4017f83e (a singleton, built at boot: 0x419f28a8). The kit is what the object's virtual +52 returns
(app + 352: the active kit's record, 0x412558e3 + 2531 x kit, the base 0026's MACHINE_OF uses).

The stock paths behind the three host ops [measured: `--break` at each setter, the caller and the running task's TCB
(0x42f67924)], 1.73 and 1.74 alike:

- **SCENE:** `scene_set(app + 352, scene 0..11 / -1 off, send)` 0x400a7d04. The SCENE pad (UI task, TCB 0x41943f00) calls
  it through 0x400d1840 with send 1; **CC 92** (the MIDI task, TCB 0x418f4c20) jumps to it from 0x4008558a with
  `value - 1` and send 0 (no CC echoed).
- **MUTE:** `mute_set(app + 48, track 0..11, on, send)` 0x400b786c: **a setter** (bit set or cleared, observers told),
  not a toggle. The MUTE pad calls `mute_toggle` 0x400b79ca (reads the bit, calls mute_set with its inverse, send 1);
  **CC 94** (MIDI task) jumps to mute_set from 0x400854fe with on = value != 0, send 0.
- **PERF:** **a PERF CC** (MIDI task) goes 0x400855b0 -> 0x400b0498 (finds the CC in the 12-entry table 0x401ddf44)
  -> `perf_amount(perf(), macro 0..11, value << 8)` 0x400b90a4, `perf()` 0x40194888 (a singleton). The pot instead
  calls `macro_set` 0x400b2bfe (the UI task), which skips the amount when the kit's state (+0xa0) is 2 and posts the CC.
- All three are what the OS itself runs **from the MIDI task**, without a lock of its own around them (the MIDI-in
  dispatcher 0x40082fce calls them directly) [code]. 0026's rui_sysex runs in the same task [measured: TCB 0x418f4c20 at its entry, a
  3C over USB] (0022's router, the MIDI-in SysEx path), so the host command calls them there, as a CC would: no UI-task queue.
- The macros-muted flag (FUNC + QPER): not found. A watch on the kit state words (+0xa0, +0xa4 of the object macro_set
  reads) saw no write on FUNC + QPER or FUNC + PERF. The report's flags bit 2 stays 0.

**SAVE KIT while the Sidecar holds a scene or a macro** [measured, stock 1.73: CC 92 / CC 35 as the host command calls
the same setters]: a scene set, YES + PLAY MODE (save), the scene changed, NO + PLAY MODE (reload): **the reload brings
back the scene set before the save** (kit + 0x97e: 02 after scene 3) - **SAVE KIT stores the active scene** (it is a
kit field; without the save the reload gives 0xff). The macro amounts: not restored by a reload, and the kit record is
unchanged by a save with an amount set (2531 B compared): they are live state, not saved with the kit. **For the
user** (a risk to know): a scene the Sidecar engages (RYTM:SCN) is saved with the kit as a scene the user
engages on the pads is; the macro values are not.

**The poll rate:** 0026's fastest periodic hook is ev_render_in (rui_render_in, the audio interrupt's entry, 1500 a
second [measured, fp.blocks]); the UI tick is 50 ms. So the pot is polled there, one load a block, no detour of the
type-5 handler, and the report leaves from the interrupt by isr_send (0021's rules: the mutex free, no stock SysEx under
way, room in the ring and the request pool; else the next block), at most one per 12 blocks (8 ms).

**Task 47, what 0026 does with it** (the wire as rui.c's "0.5.0" block; rytm-teensy sim/protocol.py SEQ_QPERF,
SEQ_SCENE, HOST_CMD, HOST_ACK; the engine's side core/mod/scene.h `qperf`, `rytm_scene_seen`, core/mod/rytm_out.h):

- **2D 01 0E <pos hi> <pos lo> <mask lo7> <mask hi5> <flags>**, Rytm -> host, from the audio interrupt (qp_isr in
  rui_render_in, every block): pos the OS's word & 0xff; mask the kit's macros on the knob (the stock accessor's value,
  clamped as the type-5 handler clamps it; read at the UI tick); flags bit 0 FUNC held, bit 1 the knob has sent since
  boot (the word or its stamp changed since 0026's first block, or the word was not 0 then: the MCU's message can only
  have put it there), bit 2 macros muted (scene morph, section "ms-mute": the gate 0x8000ed74; before it 0). Sent when any of them changes, or a hello owes one, at most
  one per 12 blocks (8 ms), by isr_send (none while the mutex is held, a stock SysEx is under way or the ring / pool is
  short: the next block tries again); nothing before this connection's hello (qp.hello, cleared when the port drops:
  Phase 7 review L4) or while the port is down. The newest value goes
  when the gap allows: values in between are skipped, the last never is.
- **2D 01 0F <n>**, Rytm -> host, the UI tick: the active kit's scene byte (kit + 0x97e) as 1..12 / 0, on a change (the
  pads, CC 92, the host command, a kit load or reload) and after each hello.
- **5A 01 <op> ...**, host -> Rytm (0022's router passes 5A with rui=1), the MIDI task (sysex_body -> qp_cmd):
  01 MUTE `<set lo7> <set hi5> <clr lo7> <clr hi5>`: mute_set(app + 48, t, 1 / 0, send 0) for each track named (set
  wins over clr): a setter, so nothing is read first and nothing toggles. 02 SCENE `<n 0..12>`: scene_set(app + 352,
  n - 1, send 0). 03 PERF `<macro 1..12> <value 0..0x7f>`: the amount value << 8 through the macros' owner, as a PERF
  CC (a value byte above 0x7f is refused: USB-MIDI does not enforce 7-bit SysEx data; review L2).
  Anything else (a bad op, length or range) is refused. Each is answered **2D 01 10 <op> <status>** (0 done, 1
  refused) from a 4-place queue the UI tick empties (a fifth before the tick: run, its answer dropped, ack_drop).
  A refusal the full queue would drop is kept apart (ref_op, ref_n: the latest such op) and sent after the queue
  (review L1): the host acts only on refusals (back to CCs), so a dropped "done" loses nothing and a refusal is never
  lost; every op is a setter, so a repeat or a reordered answer changes nothing. The entry's stores are ordered before
  the index that publishes it by a compiler barrier (review L3). The port dropping discards the old connection's
  answers.
- **Hello caps bit 4 (16)**: the host command and these reports (caps 31).
- Cost: the area grows 1064 B in the rui test set (32,344 -> 31,280 B spare); per block a few loads and compares; per UI
  tick the accessor, the kit getter and a compare.

Tests [measured, tools/emu/rui_emu.py with RYTM_TEENSY's sim/remote_ui.py logging the 2D reports, rytm-emu `feature/qperf`]:
`qperf_report_sweep` (a 60 / s sweep: every position; a 1 ms sweep: never two reports within 12 blocks (qp.gmin), on
average 8 ms apart, the last position 255), `qperf_flag_moved_since_boot` (the hello's report: pos 0, flags 0; QPER + BD:
a report of the new mask; the move: bit 1; FUNC: bit 0 and back), `scene_report` (0, CC 92 = 3, SCNE then SD, CC 92 =
0), `host_cmd_mute_toggles_only_differing` (BD muted by CC 94; set BD + SD: 0x003; clr BD + LT: 0x002), `host_cmd_scene`,
`host_cmd_perf`, `host_cmd_ack` (refusals; caps), `host_cmd_perf_8bit` (PERF 0x80 refused, the amount untouched),
`qperf_replug_waits_hello` (the host gone and back while the knob moves: no 2D 01 report before the new hello),
`save_kit_while_held` (Task 46's result kept as a regression: the scene
saved with the kit, the macro amount not; no 2D 0B). SCNE held + a pad selects nothing on stock [measured]: the scene
test taps SCNE first. NO + PLAY MODE right after a save does nothing: the test presses NO four times first, as
pj_emu.py's kit tests do.


## t14: UP + T14 asks for page 14 (MORPH) (0.5.0, emulator only)

The 0.5.0 host's page map (rytm-teensy core/ui/page_keys.h `sc_rytm_mk2_pages`) puts MORPH on code 14, UP + T14. rui.c
forwarded UP + T1..T13 only (`code <= 12`); now `code <= 13` in rui_key (the 1036b block): UP held + T14 is eaten (press
and release), sets `dp.page_req` = 14 (49 1 1 14 from dp_tick), counts in `dp.pages` and marks the hold a combo
(k44.up_trig: no map at UP's release), as T1..T13 do. The build changes one instruction: `moveq #12,%d6` -> `moveq
#13,%d6` at rui_key + 0xa8e (0x47bedd14 in the area, the rui test set); same size, no code space used (area spare
30,652 B before and after). No stock address: the area is the same on 1.73 and 1.74.

**Stock first** [measured, rytm-emu, the stock images 1.73 and 1.74, `rled_emu.py stockupkeys` (UPKEYS=T14,T15,T16) and
`stockup` (STOCKUP_KEYS=14-16)]: on both OSes UP held + T14 / T15 / T16 is FREE in all four stockupkeys contexts (main
screen, GRID REC, GRID REC with T1 held, GLOBAL's menu) and leaves what the trig alone leaves plus what UP alone leaves
in stockup's six (main, GRID REC, FLTR, CHRO, MUTE; the menu: UP tapped, then the trig). A control: T14 alone in GRID
REC changes BD's pattern words on 1.74 too (the 1.73 RAM address holds there). So T14 takes no stock combo.

**T15 / T16 stay stock's.** Stock leaves them free as well, but no page of the host's asks for them (the map ends at
14); taking them would only eat a trig for nothing. They are the next free page keys if a page needs one: then a
`code <= 15` here and a row in the host's table.

**An older host** (0.4.4: no page 14 in its table): `49 1 1 14` fails `sc_page_of_code` in remote_sysex's kDisplay
case, falls to the end of the switch and counts `s.stats.bad` (core/ui/remote.cpp at v0.4.4 and 0.5.0 alike): no page,
no popup, nothing else. On that host UP + T14 does nothing (before: T14 alone, stock's).

**LEDs.** The trig LEDs are the host's 34 (T1..T16, any slot) whenever it sends one; UP held shows the host's map (KEYS,
keys_leds: T14 amber 63 for MORPH, a Rytm-screen page). [measured, `rled_emu.py upt14`]: with the page open and UP's
map over it, a 34 with T14 = 63: LED 13 holds 63 in every slot, through the UP + T14 press as well.

Tests [measured, `rled_emu.py upt14`, t14a = feature/qperf 9fe8039 (syx b501059b..), t14b = this change]: GRID REC,
UP + T14: 49 1 1 14, no map, no 31, BD's track as without the T14 press; UP + T15 / T16: no 49 1 1, the trig placed
(stock's); page open, UP's map up: 49 1 5 1, UP + T14 -> 49 1 1 14 and no 31 for T14; LED 13 amber. On t14a three
checks FAIL (no 49 1 1 14, the trig placed on BD, T14 sent as 31 0 13); on t14b all pass. `upstock` now checks T15 /
T16 (T14 is the Sidecar's) and `stockup` runs to T14 (its second shard 10-14).

## Browser FUNC: FUNC-held keys in the list as 31 .. 2 (0.5.0, emulator only)

The sample browser's FUNC keys (preview, file menu, bank -/+). Until now the host could not tell them apart: `ls_key`
forwarded LEFT..NO as `31 <code> 1/0` with no FUNC information. **While the list is open (`ls.on`, the slot list or the
host's file browser)** a forwarded nav press (LEFT RIGHT UP DOWN YES NO) made with FUNC held (the same
`stock_down | both_down | our_down` test as 1040's FUNC + YES) is queued with down byte **2**: `31 <code> 2`. Its release
stays `31 <code> 0`; a plain press stays 1. `queue_key` stores the byte as given (0, 1, 2); flush sends it as is.

- **Slot list:** FUNC + LEFT / RIGHT / UP / DOWN -> 2. **FUNC + NO** is forwarded (2) instead of closing the list: it
  is the host's (a clear key); plain NO still closes (4A why 2). FUNC + YES still opens the browser (1040 / 1049, 4A 3,
  its YES never a 31).
- **FM's / JUNO's preset list** (`ls.mach` 40 / 41, 0.4.0): FUNC + NO closes the list as plain NO does (4A 0 why 2,
  not forwarded: no 31). The host closes its preset list on that 4A, so both sides close together; forwarding
  `31 NO 2` as well would reach the host after the 4A (flush sends the list's 4A before the keys) as a stray NO.
- **The host's browser** (after its 4A 1): FUNC + any of the six -> 2.
- FUNC itself is never a 31 and stays stock's; outside the open list nothing changed.
- **Hello caps bit 5 (32)** says this build does it (the hello's caps 31 -> 63).
- **An older host** reads any non-zero down byte as a press (core/ui/remote.cpp `b[2] != 0`), so 2 is today's press.
  With an old host FUNC + NO in the slot list does nothing (the host drops a NO outside its browser; before, the list
  closed): plain NO closes it.

No stock address is new (code in the area only); nothing to port for 1.74. Area spare 30,652 -> 30,640 B.

Tests [measured, rytm-emu-mdpage, `bk_emu.py TAG browsefunc`]: bfa's baseline t14b FAILS (FUNC + RIGHT/LEFT/YES as 1,
FUNC + NO closed the list); bfa passes: in the list FUNC + RIGHT / LEFT / NO -> 2, plain RIGHT 1, FUNC + YES -> 4A 3; in
the browser FUNC + YES / RIGHT -> 2, plain YES / DOWN 1; releases 0; no 31 for FUNC; the list closed: FUNC + RIGHT
sends nothing. `rui_emu.py splash` and `pj_emu.py hello` expect caps 63. Regressions `browse dspbrowse list dsplist` pass.
The preset-list FUNC + NO [measured, `bk_emu.py TAG preset`]: bfa FAILS (31 45 2 / 0, the list stayed open), bfd
passes for JUNO and FM (4A 0 why 2, no 31, PAT unchanged).

## Preview level: knob H in the host's browser (0.5.0, emulator only)

A hardware test of the 0.5.0 browser: the preview was too quiet and should have a
level knob on one of the browser view's unused encoders. Until now `ls_enc` closed the list (why 3) on any knob but
A, so no other turn reached the host while a Sidecar list was open. **While the host's file browser is open
(`ls.on && ls.browse`, from FUNC + YES / 4A on 3 until the host's 4A 0 or the close)** a turn of **knob H (encoder 7,
`LS_PREV_KNOB`)** is summed into `st.acc[7]` and flushed: the host gets `32 7 <delta + 64> <func>` (the func byte is
not refreshed on this path; the host ignores it for knob H) and the turn is eaten (stock's P8 unchanged, the list
stays open). `ls_close` clears `st.acc[7]` with `st.acc[0]`. In the slot list (`ls.browse` 0), and for every other
knob, nothing changed: the list closes (why 3) and the turn is stock's. No caps bit: an older host gets `32 7` with
its page closed and ignores it (core/ui/remote.cpp: `src_bank_enc` false, `on_enc` only with the page open); with an
older 0026 the host never sees knob H in the browser. The host: PREVIEW LEVEL (rytm-teensy docs/SRC-BANKS.md 8).

The hold preview needed no change: in the host's browser a FUNC-held YES goes out as `31 44 2` and its release as
`31 44 0` while FUNC is still held (`ls_release` forwards the release of every forwarded nav key; FUNC itself is never
forwarded) [measured, below and `browsefunc`]. The host stops the preview on YES's release.

No stock address is new (code in the area only); nothing to port for 1.74. elekloader RAM spare 29,648 -> 29,616 B.

Tests [measured, rytm-emu-mdpage, `bk_emu.py TAG browseknob`]: the baseline ph0 (feature/up-t14 5d789f1) FAILS (knob H
closed the list, why 3, and edited P8 0x0000 -> 0x2000); ph1 passes: in the browser knob H -> 32 7 (+16 +8 +8), 4A
stays [on, 3], P8 unchanged; FUNC + YES held 250 ms with FUNC held over it -> 31 44 2, 31 44 0; after the host's 4A 0 0
knob H closes the list (why 3) and edits P8; knob B in the browser still closes it. Regressions `browse browsefunc list`
pass.

**Review fixes (ph2).**
- M1: not in FM's / JUNO's card-preset browser (`ls.mach` 40 / 41: FUNC + YES there opens the host's preset files,
  also `ls.browse`). There knob H closes the list (why 3) and edits stock's P8 as before; the host has no level there.
- L1: `st.acc[7]` is also cleared when the browser ends without a close (the host's 4A <t> 0, the 1 s no-ack timeout),
  so a remainder a busy USB left behind never goes out as a stray `32 7`.
- Tests [measured, `bk_emu.py ph2 browseknob preset browse browsefunc`, ALL PASS]: on JUNO and FM, FUNC + YES -> 4A on
  1 / 3 (why 6), the host's 4A 0 1, knob H -1 x 6 -> 4A 0 why 3, P8 0x7f00 -> 0x7600, no 32 7 (ph1 FAILS: 32 7 sent,
  P8 kept; ph0 passes); browseknob-off: no 32 7 after the host's 4A 0 0. L1's remainder needs a refused USB send and
  has no emulator test.
- elekloader RAM spare 29,616 -> 29,572 B. 1.74: port 1344 / 0 refused, check none refused, data ok, crosscheck 0
  problems and 9 LOOK words: the 8 known ones and one inside the new 0026 block whose value moves with the code
  (ph1 +0x6098 0x40204cd7, ph2 +0x65d6 0x40164fef; ph0 has only the 8): instruction bytes, not an address.

## SAMPLER: machine 43's labels, texts and SMP list (0.5.0, emulator only)

0021 makes machine 43 SAMPLER (its design.md "0.5.0: SAMPLER": flag 0x20, tag 0x29C1 = bytes 53 41, P1..P8 reported 0).
0026's part, MULTISAMPLE's path:

- **Names and mask** (registry): 0x401bf0fc / 0x401bf100 = `cu_sa_name` "SAMPLER" / `cu_sa_short` "SMPR"; mask
  0x401bf1d2 = ffff (home -1, every voice). `mr_flag[8]` 0x7f -> 0x20: its 33 says machine 43, voice byte 0x20.
- **Records:** its SRC row (0021's registry patch) is 441 (SMP, DSP SAMPLE's) and the shared sample-word records
  `cu_p2`, knobs A..H 441 460 403 459 / 438 457 404 405 = SMP STRT END PLAY / TUNE FINE LOOP LEV (2026-11-12;
  was 441 438 457 459 / 460 403 404 405). `cu_tab(43, 1)` = `cu_sap2k`, in word order 17..24 (the entry for word 19 is
  unused: SMP is 441), set up by `cu_setup` through 0021's us_page_record (every UI tick for the selected track) and
  `cu_prep` / `cu_defs_tick` at a choice (words 17..24 = 64 64 0 0 0 120 0 100). `cu_tab(43, 0)` = 0: the SRC records
  `cu_src` are not touched. Group SMPR.
- **`struct cu_knob` gets lo / hi** (in the padding: still 16 B): `cu_knob` sets the record's range lo..hi when hi is
  not 0 (else 0..127 as before). TUNE 4..124 with the stock SMPL TUNE look (39: -60..+60), STRT END LOOP 0..120.
- **Texts:** PLAY kind 33 (9 zones, `v x 9 >> 7`: FWD REV FLP RLP SLICE GRAIN STRCH PLUCK WAVE), steps 0x109 (0029's
  zones: 0 15 29 43 57 72 86 100 114); LOOP kind 19 (0 OFF, else the number); SMP 441's kind 12 (the SAMPLES list's
  names, banked) as DSP SAMPLE's.
- **SMP list on knob A** as DSP SAMPLE's: `SMP_M(m)` (45 or 43) in `ls_enc`, 1049's FUNC + YES, 1046's UP + SRC and
  the 48 lock (P11 with trigs held); `sv_word`'s knob map for 43 (since the 2026-11-12 layout change): P11 A, P13 B, P14 C, P12 D, P9 E, P10 F, P15 G,
  P16 H, P1..P8 none (was P11 A, P9 B, P10 C, P12..P16 D..H).
  The host's 48 to P9..P16 answers 1 (busy) until the shared records are SAMPLER's (as LIVE IN / CHOP / MIDI).
- **No caps bit** (bit 6 stays free): the host knows SAMPLER by the 33's machine byte and the reports' tag.

No stock address is new beyond the three claims above (1.74: moved, see 0021's section). Area spare 30,628 (bfd) ->
29,900 B (saa).

Tests [measured, rytm-emu-mdpage]: `cu_emu.py TAG sa` (names, row, labels, group, ranges, defaults, the 04: 0x20, P1..P8
0, P9..P16 the words, tag 53 41), `saknobs` (TUNE 4 / 124 and -60 on the glass, PLAY zones to 114 WAVE and its text, LOOP
0, END 120), `bk_emu.py TAG salist` (4A with P11, the 48 write, the lock on held steps): fail on bfd, pass on saa.

### SAMPLER after the review (0.5.0, emulator only)

- **SMP kept from a sample machine :** a choice of SAMPLER writes words 17..24 = 64 64 . 0 0 120 0 100 and keeps
  word 19 (SMP) when the track came from DSP SAMPLE (45) or SAMPLER (43), the machines whose word 19 is a host sample
  (`SMP_M`); from any other machine SMP is 0 (OFF), from a stock machine too (its word 19 is stock's own sample slot).
  "Came from" is `cu.home`, the selected track's machine taken every UI tick while the machine list is not on top (so
  the list's previews on the way do not count), copied to `cu.dfrom` where the choice is noted (cu_prep, cu_steps'
  SOUND-menu path), and only when the chosen track is the track `cu.home` was taken from (`cu.home_t`), else SMP 0.
  `cu.home` / `home_t` are frozen while the list is up (a pad press closes the list and selects that track; measured,
  `cu_emu sakeep`). Known limit (re-review F2): in the SOUND menu every step is a choice, so from DSP SAMPLE the steps
  pass PLAITS (44) first and SMP is 0: SMP is kept only through the machine list. Choosing SAMPLER again on a SAMPLER
  track is no machine change: nothing is reset.
- **The host's 48 to SAMPLER's SMP (P11)** is never busy: its record is DSP SAMPLE's own 441, not a shared one (review
  M1; the host's sample editor writes P11 to tracks that are not selected and does not retry). After the re-review
  P9..P16 are never busy for SAMPLER either: the shared page-2 records (438 457 458 459 460 403 404 405) have kind
  0x36 (>= 53, measured on base, 43, 52 and 48), so the drain writes the kit word whatever machine they are set up for,
  and kit_param_changed does not clamp to the record's range. Only the SRC P1..P8 of the shared-SRC machines need the
  busy (their cu_src records' kind is the machine); LI / CP / MI keep their precautionary page-2 busy, MS / WT / GR / FM
  have none.
- **49 1 3 for SAMPLER** sends the labels of P1..P8 with value 0 (re-review F4; the host labels SAMPLER from its own
  table).
- **P1..P8 0 in the 2A and in 49 1 3** too (`sv_word`, `dp_tick`), as in the 03 / 04.
- **Record 458** (word 19's shared record, not on SAMPLER's page) is labelled "-" while SAMPLER is set up.

Tests [measured, rytm-emu-mdpage]: fail on saa, pass on sac: `cu_emu sa` (458 "-"), `sakeep` (DSP SAMPLE -> SAMPLER keeps
SMP 2, LEV back to 100; BD PLASTIC with stock SMP 3 -> 0), `bk_emu salist` (2A and 49 1 3 P1..P8 0), `sabusy` (48 1 10
on SD's SAMPLER with BD MULTISAMPLE selected: 0 and written; 48 1 12: 1). Pass on both (the review's gaps): `cu_emu sadsps`
(DSP SAMPLE's 04 tag 00 00, records 39 / 441 unchanged), `sarestore` (SAMPLER -> MULTISAMPLE: 438 457 458 0..127),
`sasound` (SAMPLER by the SOUND menu: the defaults), `bk_emu saopen` (UP + SRC, FUNC + YES), `browsefunc` (FUNC + UP /
DOWN -> 2). `sa44` is a suite in suites.py now. Area spare 29,900 (saa) -> 29,684 B (sac). Re-review (sad): fail on sac, pass on sad: `bk_emu sabusy` (48 1 12
STRT 30 and 48 1 8 TUNE 100 to SD's SAMPLER with BD MULTISAMPLE selected: 0 and written; BD and SD both SAMPLER: 48 1
11..15 to SD written), `sa44_emu` boot48 (48 1 12 / 1 8 / 1 10 to SD's SAMPLER after a cold boot, p2m 0: 0 and written).
`cu_emu sakeep` adds SAMPLER -> SAMPLER and the pad-with-list-open case (pass on both).

## pm: the Sidecar modulates the Rytm's own sound parameters (0.5.0, emulator only)

The contract and the decisions behind it are kept in the maintainer's design notes, which are not part of this
repository. This
section is the Rytm side's map: every address it uses and what it means. 1.73 first, 1.74 in brackets (both from
`tools/ostarget.py check` / `data`; the RAM addresses are the same on both and have `[[data]]` entries in
`re/os/1.73.toml` and `re/os/1.74.toml` naming the stock instruction that uses each).

**What it does.** The host sends 5A 01 04 OFFSET / 05 OVERRIDE / 06 CLEAR / 07 STATUS (rui.c's protocol comment above
`pmo_word_ok`). Per (track t 0..12, word w) one entry of 128: an offset and an override with a mix. Words: 1..41 the
sound words (not 0 and 4; the FX track 12 has no 29, 38..41), 48..51 VELOCITY MOD 1..4 and 52..55 AFTERTOUCH 1..4
amounts (offsets only, tracks 0..11), 56 trig velocity (tracks 0..11). The MIDI task checks a message (`pmo_cmd`, from
`qp_cmd` for ops 4..7) and pushes 8-byte records into a 256-record ring (one writer, one reader; a full ring counts
`ring_drop`); a message for another kit is dropped (`kit_drop`), and each record carries the kit byte (`pad`) so the
drain drops one pushed for the kit before a change too. The audio interrupt owns everything else.

**The sites.**

| site | 1.73 (1.74) | what |
|---|---|---|
| `jsr lfo_block` in the block ISR, 6 B | `0x40120fae` (`0x4012101a`) | detour `pmo_lfo_det`: `pmo_pre`, the stock `lfo_block` `0x4009e790` (`0x4009e7fc`) with its argument re-pushed, `pmo_post`, back at `0x40120fb4` (`0x40121020`). The site of the unreleased 0004 (O5: mod.toml `excludes`) |
| trig_fire, 6 B `movel %sp@(60),%d0; addal %a2,%a3` | `0x4009afa0` (`0x4009b00c`) | detour `pmo_vel_det`: the two instructions re-emitted, `d0 = pmo_vel(track 92(sp), velocity 60(sp))`, the step's own velocity << 8 at 72(sp) (-1 none) rewritten as 0003 did; back at `0x4009afa6` (`0x4009b012`). The site of the unreleased 0003 |
| stage E's route4 | `0x4011ddbe` (`0x4011de2a`) | called as stage E does, `(s32 src, {u16 amount, u16 g} x 4)`: `eff[g] = sat(eff[g] + (src x amount x 2) >> 16)` (EMAC, MACSR 0x20 as the LFO code leaves it) |

**The RAM it reads and writes** (SRAM, g = 26 + 42 t + w):

| address | type | meaning | pm |
|---|---|---|---|
| `0x8000f774` | u16 [g], 8.8, 0..0x7fff | the effective words the voices read; stage A rebuilds them from the state every block | writes: `eff = clamp(eff + mix x (ovr - base) + off)` |
| `0x8000ee84` | u32 [g], value << 16 | the smoother's state; holds a p-lock for the whole step (M0a) | reads: the override's base |
| `0x8000ecac` | u16 [48] | the active scene's locks' g (25: none) | reads: the scene mask (O3) |
| `0x8000fce8` | u32 | a scene engaged (stage D writes its locks) | reads |
| `0x800067c4` | u16 [t], velocity << 8 | the last trig's velocity, stage E's VM source | reads |
| `0x8000e53c` | u32 [t] | bit 3: stage E adds effective word 39 (ACC) to the source | reads |
| `0x800067de` | s16 [t] | the aftertouch, stage E's AT source | reads |
| `0x8000ea3c + 32 t` | {u16 amount, u16 g} x 4, then AT x 4 at +16 | the VELOCITY MOD / AFTERTOUCH routes, copied from the sound (`+0x70` / `+0x8c`, 3 B a route) by 1.73 `0x4011f59e` (1.74 `0x4011f60a`) | reads: each route's g |
| `0x800067b8` | int | the active kit (0026's `ACTIVE_KIT`) | reads: a kit change frees every entry |

Nothing else is written: not the kit, the sound, the pattern, the screen. The trig velocity changes the stack copy
in trig_fire only (test `velocity`: the pattern's 85760 bytes as without an entry).

**Stage S, per block** (`pmo_pre` before the LFO, `pmo_post` after it):

1. A kit change (`ACTIVE_KIT`) or a reload (`kt_reloaded`, `pmo.reload_n`): every entry freed at once. A new hello
   (flush, `pmo.hello_n`) or a USB port drop (`pmo.lost_n`): everything fades to 0 over 32 blocks (21 ms), and the
   records still in the ring (the old link's) are discarded (`link_drop`): no drain that block (re-review N1 / N2).
2. Drain at most 64 records from the ring (`pmo_take`): an offset sets its target and ramp, an override its value
   (at once for a new one) and its mix target (ramp 0 with the jump flag). CLEARs in a row are ORed into one mask
   (the last one's ramp) and faded once after the drain; a record after them waits for the next block, so a block
   makes one CLEAR pass at most (review F1: 64 CLEARs had been 64 passes, 816 us). Merged CLEARs fade with the last
   one's ramp (re-review N5: the host sends one 06 at a time, so this is harmless). A new entry takes a slot from the
   free-slot stack (`fstk`, pushed when an entry is freed) or the next one above the top: O(1) (review F3).
3. 375 blocks (250 ms) without a 04..06: a timeout, everything fades out (`timeouts`), unless the block already
   faded (a hello, a port drop, a CLEAR): then the next block. So a block makes one fade pass at most.
4. With a scene engaged and an entry live: the 48 scene g into a 572-bit mask, every block (so an override's
   first block already sees it; review F4).
5. One pass over the entries: the ramps; an entry with offset and mix at 0 and no ramp left is freed; words 1..8
   applied (LFO 1's own settings, which `lfo_block` reads); VM / AT offsets collected per track.
6. VM / AT: the sources as stage E took them (velocity + accent, aftertouch); each track's 8 routes read once into
   both halves of `rtab` (into words 1..8 / 9..41, `rany` says which have a change); route4 for the routes into
   words 1..8 now, the other half in `pmo_post` (re-review: building the tables twice had cost some 15 us). The accent word 39 is read here, after stages F / G: CONTROL IN or PERF on ACC
   would shift the source slightly from the one stage E used (negligible; review F8).
7. (the stock `lfo_block`)
8. `pmo_post`: words 9..41 applied, route4 for the routes into 9..41, the VEL words for trig_fire (`pmo.velw[t]`:
   s16 offset, override value, mix). When the last entry is gone the VEL words are cleared once (`vel_on`).

**Ramps without a divide.** A ramp's step is `((d >> 9) x pmo_rcp[ramp]) >> 6` with `pmo_rcp[r] = 32768 / r`: no
`divs.l` in the interrupt (on the V4e a divide takes some 35 cycles, which the emulator counts as one instruction, so
the fades had looked cheaper there than they are). The last step snaps to the target.

**Units.** OFFSET v (1/64 step) -> `off = v << 10` (8.8 << 8); OVERRIDE v (1/128 step) -> `ovr = v << 9`, mix 127 ->
`1 << 23` (1.0), else `mix x 66052`. VM / AT: the stored amount is the displayed amount << 8 (M0c), so the wire's
1/64 displayed step is `off >> 8` on the amount. VEL: `vel' = vel + (mix x (ovr - vel) + 64) >> 7 + round(off / 256)`,
clamped 1..127 (so a VEL word turns a velocity 0 trig into 1: the contract's range; review F9).

**Scene locks (O3).** A word in the scene mask keeps the scene's value: the override is skipped (counted, 07's flags
bit 0 for 1500 blocks), the offset still adds (test `scene`).

**Answers.** 07: `2D 01 11 <slots, 127 max> <ring drops hi lo> <kit drops hi lo> <timeouts, 127 max> <flags>` (15 B,
the UI task's `pmo_tick` once the hello is out); slots full: `2D 01 10 <op> 2` at most once every 20 ticks; a
refusal `2D 01 10 <op> 1` through `qp_cmd`'s kept-refusal path; a done 04..06 nothing. Hello caps 127 (bit 6).

**Velocity and pads [measured].** The BD pad's trig does not pass trig_fire's velocity site (its velocity stays 127
with a VEL entry): VEL acts on sequenced trigs only (CONTRACT CHANGES).

**Cost [measured, emulator at 132 MHz, test `cost`, build pmg].** Stage S per 667 us block: idle 0.2 us; 16 entries
6.6 us mean (15.8 max); 64: 20.5 (35.0); 128: 37.6 (51.0). Worst cases with 128 live: 64 CLEARs queued 57.3 us, 64 new
entries into freed slots in a burst 77.7 us, a timeout fade of 128 65.6 us. The bound for any message mix: one pass
over 128 entries (about 51 us), at most 64 records at O(1) each (about 27 us), at most one CLEAR fade (about 15 us) and
a hello / port-drop fade (about 15 us; a timeout cannot meet a drained record, which restarts its clock): about 110 us,
17 % of a block (estimated from the parts; the measured cases stay under 100 us). The real ISR's headroom is for
hardware to show (the emulator's timing is not the Rytm's).

**Tests** (`tools/emu/pm_emu.py`, suite `pm` in suites.py): caps, offset, ramp, stack, override, override_plock, scene,
lifetime, kit, kitload, never_kit, velocity, vm, refuse, full, status, clear, fx, cost; after the review scene_first,
ovr_ramp, hello_fade, and in kit / vm / cost: a record for the old kit in the ring, AFTERTOUCH, a route into words
1..8, track 1, a route at none, the worst cases; the M0 probes m0a, m0c, m0d
(not in `all`). On the baseline (5d789f1, build pma) the pm tests fail; on this build they pass.

## fk: UP + LEFT / RIGHT ask for pages 15 / 16 (GENERATOR / FILL), when the host claims them (0.5.0, emulator only)

The 0.5.0 host's track FILL menu opens on UP + RIGHT. Its PATTERN GENERATOR (0.5.1) will open on UP + LEFT. The design
is in the maintainer's design notes (not part of this repository). Before this change, 0026 did not handle UP with LEFT
or RIGHT at all: both went to stock, or to an open page as 31s.

**The wire.**
- Rytm -> host: `49 1 1 15` is UP + LEFT (GENERATOR) and `49 1 1 16` is UP + RIGHT (FILL). These are the next page codes
  after T14's 14, sent by dp_tick like UP + Tn's.
- Rytm -> host: the hello gets a 4th data byte, caps2: `35 1 <up hi> <up lo> <caps> <caps2>`. caps2 bit 0 (1) means
  "this build forwards UP + LEFT / RIGHT once claimed". The caps byte is full: bit 6 (64) is pm's. The host's kHello
  reads `n >= 3`, so the extra byte is safe for every host since 1023. rytm-teensy sim/protocol.py's decoder needs
  `len(b) >= 3`.
- Host -> Rytm: the claim, `4A 7E <flags>`, flags bit 0 (1): "I take UP + LEFT / RIGHT" (0 gives them back). It sits
  next to 0.4.0's `4A 7F <0/1>` (the presets flag), and bits 1..6 are left for later claims. fk2: any length from one
  flags byte up is taken (`n >= 2`), only the first byte read, so a later longer claim is not a bad message here;
  `4A 7E` without a flags byte counts rx_bad and leaves the claim as it was. A host sends it after each
  hello whose caps2 has bit 0. An older Rytm counts `4A 7E` as a bad message (b[0] > 11) and nothing else happens.
  The claim (`fk_claim`, written by the MIDI task) is cleared when the USB port goes down, as ls_host_presets is.

**The rule: when the arrow is the host's.** UP must be held (stock's UP, page closed), and the arrow is forwarded only
when all of these hold:
- the host claims the keys;
- the page is closed: on an open page UP and the arrow stay the page's 31s, so a host page reads UP + RIGHT itself
  (FILL closes on it);
- no splash is showing;
- no bank list is open (its nav keys);
- no stock menu, window, browser or list is on top (`up_cursor(sv.top_vt)`, 1051's rule: UP and the arrows are its
  cursor);
- neither TRK nor FUNC is held;
- no trig is held: neither stock's in GRID REC (where stock uses a held trig + arrow for its popup or micro timing,
  stocktrigup) nor seq mode's (where 1046's u46.seq takes UP).

When all of this holds, the arrow's press and release are eaten (`st.eat`), `dp.page_req` = 15 / 16, the hold counts
as a combo (k44.up_trig: no map at UP's release), and UP stays stock's. In every other case the arrow goes where it
went before this change, and `fk.stock` counts it. Diagnostics: `fk.reqs[0]` / `fk.reqs[1]` count LEFT / RIGHT
requests.

**Stock first (E0)** [measured, rytm-emu, `rled_emu.py stockupkeys` UPKEYS=LEFT,RIGHT]:
- On stock 1.73, UP held + LEFT / RIGHT is FREE in GRID REC, on the main screen and with T1 held in GRID REC: it
  leaves what the arrow alone leaves, plus what UP alone leaves.
- In GLOBAL's menu it is SEQ: UP tapped, then the arrow, each its own cursor move.
- So, claimed, the combo takes no stock function. While UP is held, it only takes the arrow's own action (on the main
  screen LEFT / RIGHT alone change the next-pattern words at 0x800067b0), as UP + T14 takes T14's.
- The menu case is excluded by the up_cursor guard anyway.
- Stock 1.74 gives the same table [measured, rytm-emu-qperf, stockupkeys on the rled_stock_os1.74 base].
- **fk2 (review M3): the other contexts, measured** [`rled_emu.py stockuparrows`: stock 1.73 on rytm-emu-mdpage, the 1.74
  port on rytm-emu-qperf]. UP held + LEFT / RIGHT is FREE on both OSes on the parameter pages SRC, SMPL, FLTR, AMP, LFO,
  TRIG, with BANK A held (the pattern select) and in the pad modes CHRO, SCNE, PERF, MUTE: it leaves what the arrow alone
  leaves plus what UP alone leaves, and the arrow alone changes only the word at 0x800067b0 (the next-pattern / kit words)
  in each. Stock has no function of its own on UP + arrow there, so no guard is added: claimed, the arrow is forwarded in
  all of these, and costs only that word's change while UP is held (as on the main screen). FX (the send FX page) was not measured.
- **fk2 (review L3, documented, not changed):** UP pressed with the page open (so it reaches the host as a 31 and sits in
  our_down, which HELD counts), the page then closed with UP still down: the next arrow tap counts as UP + arrow and is
  forwarded. For FILL that means a second UP + RIGHT after the host closed FILL opens it again. This is what the combo
  means while UP is held; a fix would need a held-since-closed flag for the one case.

**An older host** (no claim): nothing changes, and UP + LEFT / RIGHT stay stock's. **An older Rytm** with a new host:
no caps2, so the host sends no claim, and FILL is reached from the SIDECAR MENU only.

**Code.** rui.c: K_LEFT / K_RIGHT, `fk_claim`, struct `fk` (a new static, so no existing offsets move), the 4A 7E case
in sysex_body, the clear at the port's drop, an 11-byte hello, and the block in rui_key after UP + T1..T14. The area
spare went from 29,648 B (fka) to 29,368 B (fk1). **No stock address is new**: everything is in the area code and uses
existing symbols, so there is nothing new to port for 1.74.

**Tests.**
- fk2 (review round): `uplr` also pins the splash, seq-mode trig (poly track, T1 held), machine list and page-stepped-aside
  guards, with a non-vacuous hello check; `uplrclaim` (short, longer, bit 0 clear with other bits set, all bits, the
  port drop clearing the claim); `bk_emu.py uplrlist` (bank list open); `stockuparrows` (M3, above).
- `rled_emu.py uplr` (new). Claimed, on the main screen and in GRID REC: 49 1 1 15 / 16, no 31, and the state the same
  as with UP alone held. Not claimed, and 4A 7E 0 after a 1: no request, the arrow stock's (fk.stock 1). The hello is
  11 bytes with caps2 bit 0. Claimed with T1 held in GRID REC, in a menu, with TRK or FUNC held: no request. With the
  page open: the page's 31 0x41 down / up.
- Unclaimed, UP + LEFT / RIGHT = the arrow alone + what UP alone leaves (stock's FREE rule, in the same build: `uplr`).
  `upstock` cannot take the arrows: they move a word at 0x800067bc whose start value differs between the stock base
  and the mod's, so its absolute compare fails on the baseline (fka) as well. fka and fk1 give identical values there.
- `stockupkeys` UPKEYS adds LEFT and RIGHT (shard 3 is 19:30).

## 0.5.2 (F9): the SMPL key never lands on the stock waveform sub-page of a Sidecar machine

**The bug.** The SMPL key owns a two-page view, SamplePageView (vtable 0x401e3170, built once, one instance for all tracks): page
4 SAMPLE and page 5 SMPL WAVEFORM (the page table's entries 4 and 5 carry the same eight record ids). A second press on the
active view cycles the sub-page index (view +140) 0 -> 1 -> 0. On a Sidecar machine the second sub-page is the stock waveform
layout of the sound's own, muted, usually empty sample: the "empty sample" users saw on page 2 [measured, rytm-emu: header SMPL
WAVEFORM over a flat line, `cu_emu.py smplpage_sampler` on the baseline]. The index is **remembered**: the same view serves every
track and the index survives a page change and a track change [measured, `cu_emu.py smplprobe`: SMPL SMPL on BD = 1; SRC, SMPL =
1; SRC, SD, SMPL = 1], so an analog track left on index 1 brings the waveform to the next Sidecar track on one SMPL press.

**The fix** (rui.c, two parts, both for "a Sidecar machine's track": selected track t <= 11 and `mr_vb(t, MACHINE_OF(t)) != 0x7f`,
the predicate the SRC view uses; analog tracks and the FX track are untouched):

1. **The per-tick normaliser** (`sv_tick`): `sv_page` keeps the SamplePageView it walks past (`sv.smpl`, `VT_SAMPLEPAGE`, no new
   address). When its index (+0x8c) is not 0 on such a track, `sv_tick` calls the view's own set_page_index, vtable +0x60, with 0
   (stock's setter: bound check, store, refresh through vtable +0x50) and sets the redraw flag as the SRC view does. It covers the
   remembered index (the first SMPL press after the machine change) and any other way the index gets to 1.
2. **The cycle gate** (until the core-ar2 port; since then a `core_view_pages` shown, see "Three sites on core-ar2's routes" at the end) (`smpl_cycle_det`, the registry's second claim of 0x4003ab86, 6 B, `movel %a2@(140),%d1; addql #1,%d1`
   before the `remsl %d0,%d2,%d1` that makes d1 % count the new index; the site of 0013's `hpf_cycle`, which is not in
   RELEASE_MODS; 0026 now `excludes` 0013): re-emits the two instructions, calls `smpl_hold(view)` (SamplePageView and a Sidecar
   machine's track) and, when it holds, makes d1 0, so the index stays 0 and 0029's title detour (0x4003ab94, after the remsl)
   pushes SAMPLE. d0 (the count) and a0 / a1 are saved around the call, d2 is the remsl's; rejoin `page_cycle_remsl`
   (0x4003ab8c, a new `[data.*]` entry in re/symbols.toml; the asm includes symbols.inc, so no raw 0x4xxxxxxx literal is new
   in rui.c). Why it is needed: the normaliser alone leaves the stock frame in place for one UI tick **and the pushed header
   SMPL WAVEFORM for ~90 ms** (the title push is a timed header: SAMPLE comes back when it expires) [measured on smp1:
   `cu_emu.py smplpage_flash`, the frames from 165 to ~255 ms after the press differ from the screen before it, the knobs
   right]. With the gate the screen is identical to the one before the press at every sampled time (smp2).

**No new stock address that is not in the map.** Offsets are struct offsets (+0x8c the index, +0x60 the setter, +124 the id
list), unchanged between 1.73 and 1.74. 0x4003ab86 is 1.74's too (below the first shift, 0x400c02dc), its 6 stock bytes hash
the same on both OSes (re/os/1.74.toml already carries `0x4003ab86:6:d11e9d52863c6cee` for 0013's claim), and 0x4003ab8c
likewise: the port translated 1366 addresses (1365 before), 0 refused.

**Test counters** (the state struct `sv`, new fields at its end, sv + 128, 16 B): `smpl` the SamplePageView this tick (0: not on
the screen), `smpl_idx` its index after the tick, `smpl_seen` ticks it was on the screen, `smpl_fix` ticks the normaliser had to
put a Sidecar track's index back (0 when the gate held). The tests also read the view's +140 and the id it selects
(`ids[index]` at +124: 4 SAMPLE, 5 SMPL WAVEFORM).

**Tests** (cu_emu.py `smplpage_fm sampler ms wt gr`, `smplpage_mem`, `smplpage_flash`, `smplprobe`; us_emu.py `smplpage_u1`):
SMPL twice on each Sidecar machine = index 0, page SAMPLE, `smpl_fix` 0; the remembered index (analog BD SMPL twice = 1, then
6-OP FM, SMPL once = 0; back to analog BD, SMPL twice = 1: stock unchanged); U1 without a Sidecar; no frame of SMPL WAVEFORM at
165 / 210 / 260 ms after the press (a sample at 130 ms is before the press reaches the view). The baseline (smp0 = origin/dev + the counters only) fails all of them except the
analog guards; smp1 (normaliser only) passes all but `smplpage_flash`.

**Review fix round 1** (build smp3). A: the normaliser runs only when the SMPL page is the plain screen: `sv_page` leaves its `cov`
(a menu, PATSEL with a BANK key held, an unknown view on top) in `sv.smpl_cov` (a new field at the end, sv + 144; 1 until the walk
says otherwise), and the tick skips the set_page_index + redraw while it is set. A covered page keeps index 1 and its glass; when
the cover goes the next tick puts it to 0. Test `smplpage_cover` (SD SMPL twice, TEMPO menu, track poked to BD, NO). B: the first
SMPL press on a Sidecar track with index 1 remembered (page left, track switched): `smplpage_first` samples the glass from the press
to +300 ms (20..300 ms) against the SMPL WAVEFORM header and layout of an analog SD: never shown, on smp2 already (the normaliser
runs in the tick after the activation, before the first frame), so no change for B; the test stays (it fails on smp0).

**Not done (later feature):** a Sidecar-drawn waveform page for the SAMPLER on the SMPL key (design B of the research).

## 0.5.2 re-hello: the host asks the Rytm to say hello again

**Problem.** The hello (`35 1 <up hi> <up lo> <caps> <caps2>`) goes out only at the USB port-up (HELLO_TICKS after it, again at
+1 s and +2 s while the host says nothing). A host that starts later never learns caps / caps2, so the host command (`5A`),
QPERF, the edit arm and the `36` items stay off until the Rytm restarts.

**Design: a flag on 3C, no new opcode.** The host's keepalive `3C` already goes out every 250 ms and the Rytm's handler is
`case 0x3c: break;`, reading no payload. The request is `F0 7D 52 54 3C 01 <flags> F7` with flags bit 0 = "send your hello
again" (`n >= 1 && (b[0] & 1)`; further bits are free for later requests). No free opcode is used (0x56, a contributor's PARAMS
DELTA, and `2E` bit 3 stay untouched). Rytm side:

- The MIDI task only sets `host_rehello` (a volatile byte next to `host_open`). The UI task's tick takes it, inside the
  `PORT_STATE == 1` block, after the port has been up for HELLO_TICKS (earlier requests are dropped; the host asks again):
  `st.hello_n = 3` (no port-up repeat on top), `st.pend_hello = 1`, and the same owed reports as the port-up hello
  (`mr.all`, `mr.kit_owed`, `ar.owed`, `sq_forget()`), so a late host also gets the state it missed. `pm.c_hello` is not
  touched (it marks the port's first hello for the "host has drawn" test). The hello is built by `flush()`, the same code and
  bytes as at port-up (the uptime is current).
- Rate limit: `st.rh_t` = the tick of the last answer; a request within `REHELLO_TICKS` (20 ticks of 50 ms = 1 s) is dropped.
  Requests that arrive between two ticks collapse into one. A port drop clears the pending request.
- caps2 bit 4 (16) says "this Rytm answers a re-hello"; the hello then sent caps2 = 17 (bits 0 and 4); it sent 49 (1 | 16 | 32, TBLB's bit 5, see the `tblb` section) and, with
  scene morph ported, now sends 63 (bits 0..5: 2 the QUICK PERF mute flag, 4 the scene edit, 8 the Rytm-side morph; see `ms-mute`,
  `ms` and `pm morph`). Bit 3 was the morph-v2 branch's (caps2 15 there), so bit 4 was the next free one. The bit table is in the firmware's docs/core.md.
- New struct fields at the end of `st`: `rehellos` (answers), `rh_t` (offsets after `ov_asides`). Cost: 140 bytes of the
  elekloader RAM area (13388 -> 13248 bytes spare, 1.74 build).

**An older Rytm** (every 0026 build before this one, checked in rkss, rel0511 and this tree's base): `case 0x3c: break;` and the
payload is never read. The request is a plain keepalive: no `rx_bad`, no reply, nothing else. The host stops after 3 tries and
keeps its claim fallback.

**Host** (firmware docs/core.md): with Rytm traffic and no hello (`hellos == 0`), never for a box: one request, then every 5 s,
3 tries at most, until a hello comes. Its caps then turn everything gated on them on.

**Test** (rui_emu.py `rehello`; fails on the A2 tip, build rh0: caps2 1, no answer): the Rytm is up long after the port-up
hello; requests at 4.0 s, 4.4 s and 5.3 s: one hello at ~3.95 s (caps 127, caps2 17, the uptime current), none for the 4.4 s
request, one for the 5.3 s request.

**Fix round 1 (review M2, L1, L2).**

- **A re-hello does not fade param modulation (M2).** `flush()` stepped `pmo.hello_n` for every hello it sent, so a re-hello
  faded all modulation and dropped the link's ring records (`pmo_tick`). Least invasive: a flag `st.pm_hello`, set where the
  port-up hello is queued (the tick at HELLO_TICKS and its two repeats), cleared on a port drop; `flush()` steps
  `pmo.hello_n` only when it is set. A re-hello queues no flag, so the link, which did not change, keeps its modulation. A
  re-hello that falls into the same flush as a port-up hello collapses into it and the port-up's flag counts. Everything else
  a hello does (the owed reports, `st.hellos`, dp / pj) stays the same.
- **No lost request (L1).** The flag set by the MIDI task and cleared by the UI task could lose a set between the UI task's
  test and its clear. `host_rehello` is now a counter the MIDI task alone increments; the tick compares it with `st.rh_seen`
  and copies what it read (one read: a request after it is seen at the next tick, not lost; requests in the same tick
  collapse). A port drop copies it too: a request pending at the drop is the old link's.
- **L2.** A port drop clears `st.rh_t`: the 1 s limit is the old link's.
- New fields at the end of `st`: `rh_seen`, `pm_hello` (4 B each). Tests: rui_emu.py `rehello_early` (a request inside
  HELLO_TICKS is ignored), `rehello_drop` (a pending request does not outlive a drop; the limit does not survive it; the second
  fails on the previous tip), `rehello_owed` (the machines' snapshot, the kit, the 12 arpeggiator codes, 2D 0F / 2D 0E arrive),
  `rehello_old` (rui1043: no `rx_bad`, no reply); pm_emu.py `rehello_nofade` (fails on the previous tip: the word dips),
  `portup_fade` (the port-up hello still fades).

## big-ram: the frame, text and name buffers in the bundle's DDR region (next build, A3)

Based on a community pull request (#34): the idea, the buffer list and the placement. It is reshaped here: only buffers of the UI
and MIDI task move, through the bundle's declared region, with no sentinels and no per-buffer fallbacks.

**What moved** (registry `[[buffer]]` claims of the pool `sidecar_buffers`, 0x47C00000-0x47F00000, which the bundle declares
as `resources.regions`; see 0027's design.md section 10). 16,512 B of 0026's `.bss`:

| symbol | claim | size | who touches it |
|---|---|---|---|
| `shadow` | `rui_shadow` | 1024 | MIDI task commits `staging` into it (`sysex_body`, under `sh_seq`); UI task copies it in `compose` and `draw_page` |
| `staging` | `rui_staging` | 1024 | MIDI task only (`unpack_rect`, 0x39 / 0x3D) |
| `comp`, `comp_in` | `rui_comp`, `rui_comp_in` | 1024 each | UI task only (`compose`; the bitmap `st.bm` is built over `comp`) |
| `txt_st` | `rui_txt_st` | 2816 | MIDI task only (0x3D, 0x3E) |
| `txt_sh` | `rui_txt_sh` | 2816 | MIDI task commits it with `shadow`; UI task copies it |
| `txt_tl` | `rui_txt_tl` | 2816 | UI task only: `compose`'s copy of `txt_sh` (it was `static tl` in `compose`; now a named buffer) |
| `ux` | `rui_ux` | 3968 | MIDI task writes the source names (0x47) and the write queue (0x48); UI task reads them (`key_body` push bits, `cu_text`, `wr_tick`) |

None of them is read by the audio interrupt (`pmo_pre`, `pmo_post`, `pmo_vel`, `fp_check`, `isr_send`, `rui_uart`,
`rui_rec_note`: a grep of every use of the nine names finds only `sysex_body`, `compose`, `draw_page`, `key_body`, `cu_text`,
`wr_tick` and the tick). **`pmo` stays in `.bss`, with every init flag and the rest of `st`.** #34 moved `rui_pmo` too and its
review (pm `ramp` failing, the worst-case bound raised from 100 to 105 us) found that the interrupt's state does not belong
in a block nothing zeroes: `pm_emu.py ramp` passes here and the bound is 100 us.

**Access.** One line a buffer: `DDR(<declaration>, <name>, <CLAIM>)` declares `extern <declaration>` and an absolute symbol
`<name>` = the assembler symbol `RAM_<CLAIM>` that `tools/build.py` defines from the registry (with `RAM_<CLAIM>_SIZE`).
The names stay (`shadow`, `ux`, ...), so the emulator suites peek them as before; `txt_tl` is new. To put one back in
`.bss`: replace its `DDR()` line with `static <declaration>;` and drop its `ZERO()` in `ram_init`. A build without the
claim does not link (undefined `RAM_...`), and `build.py` refuses an OS without the region entry (`re/os/<os>.toml`); there
is no fallback branch and no 1.73 path (1.74 only).

**Zeroing and order.** Nothing zeroes the block at boot (only the area's `.bss`, by core's boot copier; DDR holds noise at
power-on). `ram_init()` runs in the first UI tick (`st.init == 0`), zeroes each buffer (`ZERO()`: the assembler refuses a
registry claim smaller than the buffer, with `.error`) and only then publishes `rui_sysex` in 0022's mailbox, so the MIDI
task cannot write a buffer before. `st.init` (in `.bss`) is the flag. What could run before the first tick, and what keeps
it off the buffers: `draw_page` returns unless `st.active`, `st.splash_on` or `sv.show` (all zero until the tick or the
host); `enter()` returns while `!st.init` (a TRK + YES held at power-on); the two readers of `ux` outside the tick
(`key_body`'s push release, `cu_text`'s name lookup) check `st.init`; `wr_tick` already runs only after it. The zeroing is
one pass of ~4,100 words in the boot tick.

**Cost.** 1.74 build, area spare 13,248 -> 36,236 bytes (the rehello tip -> a3b1: -22,988 B `.bss`, +232 B code and
tables for `ram_init` and the guards); 23,232 B of the 3 MB block are claimed (0026 16,512 B, 0029 6,720 B).

**Tests** (`tools/emu/ram_emu.py`, suite `ram`): `region` (each symbol lies in its claim, the claims in the bundle's region,
`pmo` / `fp` / `st` / `qp` stay in the area; fails on the rehello tip), `dirty` (a cold boot with every claim filled with
junk before the first instruction: no junk word is left, 0026's buffers read all zero, 0029 initialised) and `dirtyui` (the
same with the host attached: the splash is on the panel byte for byte). Mutants: a build that does not zero `comp_in` and `txt_tl`
fails `dirty` (253 and 701 junk words left, both buffers non-zero); one without the `ram_init()` call wedges the UI task on the
junk (the run does not finish). The features run on a dirty base: `US_BASE_DIRTY=1 tools/emu/us_base.sh <alias tag>`, then the suites.

## wtlabels: WAVETABLE v2's labels (0.5.2, emulator only)

The host's WAVETABLE v2 (second table, mix, nine warps, new filters; rytm-teensy docs/WAVETABLE.md 6) changed the machine's
parameter set; the Rytm showed the old labels. Changes, all in `rui.c` (no change in 0021, 0029 or the registry: the page-2
records are the shared ones and the steps and ranges come from the knob tables):

- **P13..P16** (SMPL E..H, records 460 403 404 405: `cu_p2[4..7]`) are `cu_wtp2k[4..7]`: TBLB (long Table B,
  text 12, steps `CU_BANKED`, default 0), POSB (Position B, dial), MIX (Mix A-B, dial, the plain number) and FTYP (Filter
  Type, text 34, steps 0x108: a stepped list of 8). They replace CHD INV SPR VOI (`CU_CHORD`) for machine 46 only; 6-OP
  FM, MULTISAMPLE and GRANULAR keep `CU_CHORD` and `cu_chd`. Defaults 0 0 0 0 (the host's `kPageTwo`).
- **P13 is a banked row word like P1.** The banked behaviour is the knob table's, not P1's code: `CU_BANKED` makes `cu_steps` answer
  0x380 | 0x800 (0029 mode 3, all 128, bank kept), `cu_knob` gives the record the fine flag and the range 0..0x7fe0, and text
  12 reads the host's WAVETABLE names (47, list 1, with its bank byte) through `cu.p1m == CU_WT`, which holds whenever the
  selected track is WAVETABLE. The host's 48 for P13 is `wr_tick`'s generic path (k = 12: `SPID(21, 46)`, `SET_PARAM`,
  `US_COMMIT`), which keeps the fraction (`lo << 1`): measured, index 5 bank F is 0x05a0, a knob turn goes to 0x06a0 / 0x04a0.
  **The list view (4A) and the p-lock of a pick for P13 are the `tblb` section below** (they were not done in this step).
- **WARP** has 9 zones: `cu_warp[9]` (OFF SYNC PWM FM FRMT QNT BEND SQZE RM, the host's short set), zone `(v * 9) >> 7`, steps
  0x109 (0029 mode 1, N = 9: stored `ceil(128 k / 9)`: 0 15 29 43 57 72 86 100 114).
- **FTYP** has 8 zones: `cu_ftyp[8]` (DJ LP12 LP24 BP12 BP24 HP12 HP24 LDR), text 34, `v >> 4`, steps 0x108.
- **No chord write-back for WAVETABLE:** `pc_apply` answers 28 2 <track> 7F 3 for a WAVETABLE track (its P13..P16 would be
  locked to CHD INV SPR VOI, i.e. to TBLB POSB MIX FTYP). The host does not send a 28 1 for it either; this is the guard.
- **LFO:** the Rytm's own LFO lists are stock's; the Sidecar's LFO page is the host's (page_lfo.cpp: its PAR list stops at P12 on a
  WAVETABLE voice). Nothing here.

Tests (OS 1.74): `cu_emu.py wt wttext` (labels, long names, 9 and 8 zone ranges, banked P13's range and fine flag, the text tables
in memory), `bk_emu.py wtwarp wtftyp wtbank` (the screens: nine and eight different zone texts, a zone's high end the same as its
low; P13 48 / knob / names with and without the bank), `pc_emu.py wt28` (the guard; `rec` keeps FM's write-back). Each fails on the
baseline build (wt0).

## ovl_pub: telling 0029 that the page or the splash is the screen (next build, step 6 fix round 1)

0029's page key (SRC / SMPL's further press on a user effect's SEND FX page) must not page the stock page hidden under
this page or its splash: both are overlays and push no view, so 0029's view list still shows SEND FX k. `ovl_pub()` writes
`st.active | st.splash_on` into the word `sfu_p.ovl` of 0029's claim (0x47C071F0, offset 4704; registry claim `sfu_p`),
at every change of either (`enter`, `leave`, `splash_end`, the splash coming on). The write waits for 0029's mailbox magic
`SFXU` (0x401b9e54), which 0029 sets after the first tick has zeroed its claims, so it is never the first access to the
claim (`ram_emu first`); without 0029 nothing is written. Order stays as it was (0029's `ev_key` 5, before this mod's 10):
0029 reads the word, passes the key on, and this mod handles it by its mask as before. Test: `sfu_emu.py xfix` (the page
open over SEND FX 1: SRC leaves the page alone, the host gets it when its mask names SRC).

## tblb: TBLB (P13) gets TBL's pool list (0.5.2, emulator only)

TBL's browser is a host-drawn list: the Rytm sends 4A open / close frames, the keys and the knob's turns, and the host draws the
list on the OLED over its view (29 1). P13 (TBLB, knob E of the SMPL page) has the same list now, on the SMPL page of a WAVETABLE
track. The protocol and the host half: the host's `docs/core.md` "The P13 list".

- **Announce.** The host sends `4A 7D 1` after each hello when the hello's caps2 has **bit 5 (32)** (this hello said
  caps2 = 1 | 16 | 32 = 49; with scene morph ported it says 63, bits 0..5). `ls_host_p13` (the rx case 4A, `n == 2 && b[0] == 0x7d`) is cleared at a port drop, at the
  port-up hello and when the Rytm answers a re-hello (not at the +1 s / +2 s port-up repeats: they would race the announce), so a
  host announces again after every hello. (`ls_host_presets` and `fk_claim` stay as they were: cleared at the port drop only.)
  Without it knob E on the SMPL page is stock's banked step, as before (`tblbold`); an older host never
  announces, so the Rytm never opens a list nobody draws.
- **Gates (fix round 1).** `ls_p13` also needs `mr_vb(t, 46) != 0x7f`, `sv.idle < TIMEOUT_TICKS` (a host alive) and `commits` (the
  host has drawn), and `ls.nd_hello != st.hellos + 1`: a P13 list that never showed within a second sets `ls.nd_hello`, and a host
  that announced but draws nothing is not asked again until the next hello (knob E is the banked step meanwhile).
- **The view over the SMPL page.** `sv_page` sets `sv.spage` (1 the SMPL page is the screen, 2 covered; new last field of `sv`)
  when the walk found the SamplePageView and no SynthPageView. `sv_tick` turns the view on over that page for as long as P13's
  list is open (`ls_smpl` = track + 1, set when it opens, cleared by `ls_close`): 29 0 1, the host's frame, 29 0 0 when the list
  ends. `ls_tick` gives it the first second to show (the view comes on a tick after the knob, the host's first frame after that),
  as 0.3.0's DSP SAMPLE list did (a92f331's `ls_smpl`, removed in step 7h when SMP moved to the SRC page).
  `sv.view` stays 0 on the SMPL page: the 2A's P1..P8 are the kit words there, and F9's normaliser is untouched.
- **Opening.** `ls_p13()`: announced, a WAVETABLE track selected, `sv.spage == 1` (not covered: a held BANK key, a menu), no page,
  no splash, the port up. Then knob E's first turn (`ls_enc`, encoder 4) opens the list (`ls.p = 12`, `ls.knob = 4`) and moves
  nothing; its turns go to the host as `32 4 <delta>` (the host takes 0 or 4); YES / NO / another knob / another key end it as
  for TBL. FUNC + YES on that page opens it with the host's file browser at once (the 1049 branch, `ls_p13()` as the other
  condition): 4A on, then 4A on 3 with why 6.
- **The frame.** `ls.q` has a 6th byte (12 for P13's list, else 0). `ls_flush` sends the 13-byte frame
  `4A 01 <track> <on> <hi> <lo> <why> 0C` for P13, every other list's the 12 bytes it was (byte-identical: `tblbcover`).
  The value is P13's kit word (`sv_word(t, 12)`: 14 bits, index . bank).
- **The commit.** The host's `48 <t> 12 <index> <bank << 4> 1` is `wr_tick`'s generic path (the bank kept) or, with trigs held
  at the YES, `ls_lock(t, v, 9 + 12)`: the lock branch now has `k == 12 && m == CU_WT` beside P1 and DSP SAMPLE's P11 (status 4
  locked, 3 slots full), the fine flag set on P13's slot (`tblblock`).
- **Cost:** 556 B of area RAM (31,852 -> 31,296 B spare, one build).

Known and left as they are (review of the TBLB Rytm part): a host that announces but whose first frame takes more than a second
once sets `ls.nd_hello`, and knob E is the banked step until the next hello, which on a stable link may be never (the 0.3.0
behaviour of `ls_dsps`; no timed retry); `commits == sv.base` as "the host drew nothing" could be fooled by a `leave()` that resets
`sv.base` under a long-open list, but `ls_tick` closes the list on `st.active` first and no path was found; the port-up clear of
`ls_host_p13` is redundant with the port-drop clear unless the drop is shorter than a tick (harmless). A later hello clears the
lock: `bk_emu.py tblbnodraw` (the non-drawing close, a re-hello, a new announce, the list opens again).

Tests (OS 1.74): `bk_emu.py tblblist tblbbrowse tblblock tblbold tblbguard tblbcover`, `sv_emu.py tblbview` (the view ends with
the list: YES, NO, another knob, FLTR; none without the announce), `rui_emu.py rehello` (caps2 = 63 since scene morph; 49 before), `bk_emu.py tblbgate` (the announce ends at a re-hello and at a port drop), `tblbnodraw` (a host that announces but draws nothing, or is silent: knob E is the banked step).
## ms-mute: the QUICK PERF mute in the 0E flags (scene morph, emulator only)

FUNC + QUICK PERF mutes the macros on the knob: the toggle at 0x400a6de8 (1.74; `move.l d2,a0@(2495)`) flips the
active kit's u32 at kit + 2495, and the store at 0x4011f882 (1.74; 1.73 0x4011f816) copies it every block into the
gate **0x8000ed74** (u32, nonzero = muted) that stage G tests (`tst.l 0x8000ed74` at 0x40120fc0, 1.73 0x40120f54).
It is per kit: a kit load or RELOAD changes it without any key [measured: ms_emu.py mute].

qp_isr reads the gate (QP_MUTED) and puts it in v as bit 2, so the report goes on a mute edge by itself (no FUNC, no
knob move: the host rebases its MORPH QPERF there); `m[11] = v & 7`. The hello's caps2 (4th byte) gains bit 1 (value
2): the host trusts the flag only then (an older 0026 always sent 0). Both OS: the gate's address is checked per OS in
re/os/1.74.toml (`[[data]]` qp_muted at site 0x40120fc0).

Test: `ms_emu.py <tag> qpmute` (toggle, a knob move while muted, RELOAD with no FUNC, caps2 in the hello).

## ms: the momentary edit on stock pages (scene morph, emulator only)

The host arms it (`5A 01 0B <1|0>`, ms.on); a port drop and **every hello** clear the arm (`ms.on`), and a port-up hello
(`st.pm_hello`: a new link, also its +1 s / +2 s repeats) also ends a held gesture and drops what is owed (the host arms
again after each hello, firmware-052 core/ui/remote.cpp 1556-1561). A **re-hello** (`3C 1`, see "0.5.2 re-hello": the
link stayed up) clears the arm and nothing else of `ms`: the gesture in progress goes on, the owed let-go (`2D 01 13 0`)
and a PAGE kept back (`pdef`) are still the link's, and the host's re-arm after the hello (`5A 01 0B 1`) completes it. A
host that does not arm again (an older one after a restart) no longer leaves PAGE + T15 / T16 swallowed: with `ms.on` 0
they are stock's (the turn reports of a gesture held across such a hello stop, its let-go still comes). Before the
re-hello rule the re-hello ended the gesture with no let-go reported and dropped PAGE's kept-back press (stock got its
release alone). Tests `ms_emu.py edrehello` (a re-hello without a re-arm: `ms.on` 0, PAGE + T15 stock's; with it: one
gesture). The hello's caps2 bit 2 (4) says the build has it.

- **PAGE deferred.** On a stock page (`ms_stock_ok`: armed, no host page, no splash, no list, not seq mode) PAGE
  without FUNC is kept from stock: tapped, stock gets press and release at its release; held past MS_PAGE_TICKS (6, 300
  ms) ms_tick gives stock the press then (fwd_late, its NORMAL PLAYBACK popup comes as unarmed); another key first:
  PAGE's press goes to stock before it (fwd_key). PAGE alone so behaves as stock (test edpage tap / held / chro).
- **PAGE + T15 / T16** (T15 side A, T16 side B): the gesture. PAGE and the key are eaten (stock_down: if stock already
  had PAGE, its release is synthesized first, which lets the popup go: ms.cut). `2D 01 13 <state> <side> <arg>`: 1 held,
  0 let go, 2 a scene pick (T1..T12 under the side: arg = the trig). T13..T16 under the side are eaten.
- **LEDs.** While PAGE is held on a stock page and armed: T15 blue (47), T16 yellow (60), all four slots (ovm, the
  override mask beside ov's; stock's own values come back on release: sh[14], sh[15], the selector shs[3]).
- **Knob turns under a side** (`ms_pad`, detour `ms_pad_det` at param_apply_delta 0x400378c2, 1.74 the same address,
  6 B `moveal %a2@,%a0; pea 0xffffffff`, where 0013's hpf_delta rejoins; registry). The record (0x401bf918 + 0x34 id,
  +4 the sound word) gives the word; the TRIG ids 28..38 and words outside 1..41 or not lockable (`pmo_word_ok`) are
  refused ("NOT LOCKABLE" readout, ms.nolock); else the turn is caught (stock's apply skipped: no kit, pattern or lock
  write) and its detents summed per track / word / FUNC. The base is stock's own getter, the view's parameter set
  (vtable +160, -1) and its value (+0x28): the kit's stored word, 8.8 [measured: base_raw 0x7f00 for BD FRQ 127], sent
  as 7.7. ms_tick sends `2D 01 12 <side> <t> <w> <detents & 7F> <func> <base hi7> <base lo7>` every tick while turned
  (the summed raw deltas / 16 with FUNC, / 256 without, clamped to +-63, the remainder kept; the host moves 8 resp.
  128 units of 7.7 a detent from the lock, else from the base).
- **Readout** `5A 01 08 <n 1..16> <text 0x20..0x5F>`: drawn by draw_body over the stock page's bottom (font 16) for
  MS_HDR_TICKS (20, 1 s), via a seqlock (rd_in / rd_gen), redraw flag ctrl + 0x20 while it shows.
- **M2** (review of P1): on a host page with PAGE held (ours or both), T15 / T16 then T1..T12 under it reach the host
  as keys (31), not stock, whatever the near-chord's order.

The queue's last slot is kept for a let-go (a let-go dropped by a full queue left the
host in EDIT); a repeat of PAGE while it is kept back is eaten (it would restart the 300 ms); PAGE kept back past 300
ms when a host page or the list has come meanwhile goes to nobody (its release eaten); the hello clears the arm before
it is sent (a host arming at once is not undone). FUNC + turn: stock's never calls param_apply_delta on FLTR FRQ and
writes nothing [measured, mv3, armed and not], so the func byte of 2D 01 12 is 0 in practice (kept for a page that
does pass it). Known limits: a turn summed while the queue is full is dropped
when the side ends; 0002 / 0003 / 0004 / 0013 (not in the release build) have param_apply_delta detours that run before
ms_pad_det and still write under a side.

ms is one struct (new fields at its end); ms_emu.py peeks its offsets (a `_Static_assert` pins them).

Tests: `ms_emu.py <tag> edcap edfx edgrid edpick edpage edleds edread edhello m2` (edcap FUNC and edpage pagekey
since the review); all but the edpage "PAGE alone" regression guards fail on mv0 (no ms). The tests arm at 140M, after the run's first hello (~100M).

After the flash review (mv4): a port-up hello and a port drop end a held gesture too, not only the arm (ms.side, acc_on,
page_held, pdef cleared with ms.on): before, PAGE + T15 held across a hello kept eating trigs as scene picks (test
edhold: T3 in GRID REC after the drop reaches stock; mv3 failed, side 1, picks 1). The readout lights the header
field (rows 0..8, columns 0..69, as stock's bar) before drawing its text, so a longer stock header no longer shows
past a short readout (test edclear: "A LEV 9" on FLTR and on AMP, the top rows the same; mv3 failed, rows 2..6).

## ms: a knob press under a held side removes that parameter's scene lock (0.5.2 rc3)

Requested on 2026-11-26: while setting a parameter in a scene edit, pressing the DATA ENTRY knob removes that
parameter's scene lock, as the Octatrack's trig + knob press removes a p-lock. Stock's own "trig held + knob press =
clear that p-lock" is the model.

**What stock does** [measured, emulator OS 1.74, `ms_emu.py edclr` and the probes behind it; the same bytes on 1.73]. The
nine DATA ENTRY pushes are key ids `PUSH_A..PUSH_H` 0x70..0x77 (LEVEL / DATA 0x78). Every stock parameter page class has
the same key handler (0x4003a544, at vtable +12 of the vtables at 0x401cc36c, 0x401e1454, 0x401e158c, 0x401e3144 and
0x401e3570). For a key 0x70..0x77 (0x4003a5d6) it takes `idx = key - 0x70`, the page's own id
lookup `id = vtable +156 (page, idx)` (the same id the turn's `param_apply_delta` gets at +0x1c: measured equal on TRIG,
SRC, SMPL, FLTR, AMP, LFO and the FX track's pages, FX track = track 12), and `word = ROM record(id) +4` (0x40006ea8). On
the press's release, when a trig is held (and the press found the knob's lock, byte 0x417e3241 [inferred from the code]),
it calls the page's vtable +168 (0x40038500): `track_lock_clear(page, step, word)` (0x400c05e2 -> 0x400ac7ac) for every held trig,
which writes 0xffff over the lock word (BD step 15 FRQ 0x407e0c80: `0x7f00`, the turn's `0x7a00`, the clear's `0xffff`,
by pc 0x400ac836). The press itself runs the knob's own press path (0x40039b8e, its vtable +128). So the scene edit case
resolves the same `(track, word)` the turn reports, from the same id.

**The hook.** `ms_knob_det` at 0x4003a5fc (`movel %d0,%fp@(-20); tstl %d4`, 6 B, nothing pc-relative; the page's id is in
d4, its word in d0 and the event in d2, the page in a2; registry `[[detour]]`, `re/os/1.74.toml`'s derived hash) calls
`ms_knob(page, event, id)`. It is the page handler itself, not 0026's key handler, because the id comes from the page
(which key handler instance has no other way to name it). 1 = the handler ends there with d3 = 1 (0x4003ac56, as its own
"no id" exit does); 0 = the two displaced instructions and 0x4003a602.

- **Press with a side held** (`ms.on`, `ms.side`; the gesture exists only on a stock page, `ms_stock_ok`): eaten, so
  stock's lock clear never runs (also for a trig held *before* PAGE + T15: test `edclr` "held", kc0 cleared its lock and
  wrote 5 bytes, kc1 nothing) and neither does its popup state. The word is checked as the turn's: ids 28..38 (TRIG page)
  and a record whose +4 is outside 1..41 or `pmo_word_ok` (the FX track's 29 and 38..41, word 0, 4) show **NOT
  LOCKABLE** (`ms.nolock`, nothing sent). Else one report is queued, in order after any turn still being coalesced
  (`ms_acc_out`; the rest of that turn is dropped, `ms.acc_on` 0, so the next turn re-bases from the kit):
  `2D 01 14 <side> <track> <word>` (side 0 A / 1 B, track 0..12, word 1..41, the same bytes as 2D 01 12's), `ms.clrs`.
- **Release.** `ms.pushd` bit i marks an eaten press of knob i. While the side is still held its repeats and its
  release are eaten (the release clears the bit; a repeat of the held press is eaten without a second report). **Known
  (rc3, next release): after the side let go** the first repeat of the still-held press is a down event with no side,
  which clears the bit and goes to stock, and the real release then goes to stock too, without the press it never had
  [measured: the branch addresses of `ms_knob` in the watch of `ms.pushd`, test `edclr` "late"]. Benign as measured: stock
  wrote nothing (memory diff 0, also with a GRID REC trig held on an FRQ lock). The behaviour fix (treat a repeat as
  belonging to whoever had the press: `if (ev[4] & 8) return (ms.pushd & bit) ? 1 : 0;` at the top of the press
  branch) waits for the next release, as the Rytm code is frozen for rc3. A press with no side held is stock's.
- **Outside a side** the press is stock's: trig held + press clears the p-lock (armed or not), a plain press as before.
- **Wire and caps.** `2D 01 14` is a new op (the ops 12 and 13 are the turn and the gesture). No caps bit: the Rytm
  always eats the press under a side; a host that does not know the op ignores it (the Sidecar engine's `seq.cpp`
  default), so with an older Pi the press under a side does nothing (stock's clear is eaten as well; nothing is
  written). The host removes only that parameter's lock from that side's scene and shows "A LEV CLR" (5A 01 08);
  `ms_emu.py edclr` checks the Rytm side, `core/tests/test_scene.cpp` the host's.

The ms struct got two fields at its end: `clrs` (268) and `pushd` (272); the `_Static_assert` and `ms_emu.py`'s MS_OFF
follow. Known limit: the LEVEL / DATA push (0x78) is not a parameter knob and stays stock's.

Tests: `ms_emu.py <tag> edclr` (side A and B on FLTR knob E: one `2D 01 14 <side> 0 30`; GRID REC under the side writes
nothing; the release after the side let go; TRIG page and FX SRC page: NOT LOCKABLE, nothing sent; a trig held before the
gesture keeps its lock; the release with the side held takes the release-eaten branch and after the side let go the
stale-drop branch (memory as without the knob); the op's (t, w) equals the turn's on another drum track (LT, AMP and
LFO pages) and on the FX track (DELAY, FILTER); outside the side stock's clear still runs, armed and unarmed). It fails on
kc0 (rc2) on every case but the two stock controls. `sv_emu.py <tag> pushside`: on the SRC view of a Sidecar track the
push under the side is still sent to the host (31 0x70).

Known, for the next release (review of rc3, 2026-11-26; the Pi side closes the first two for the Pi release):
- A push on the SRC view of a Sidecar-machine track under the side is sent to the host as key 31 (the `sv` branch of
  0026's key handler sits after the ms block, which catches T1..T16 / PAGE only) and also reaches stock. The Pi ignores
  SRC-view pushes (slice editor, SAMPLE EDIT, the source list and its row action) while a side is held, and their
  releases. Rytm fix: skip the host forward under `ms.side && ms.on`.
- The release bookkeeping above (after the side let go).
- A knob with no parameter (record 0, id 0) under a side shows NOT LOCKABLE; stock does nothing there. Harmless.
- A stale `pushd` bit (an eaten press whose release never reaches 0x4003a544) eats the next press of that knob under a
  side once, with no report; self-healing. Fix: clear `pushd` when the side starts.
- A 0x14 dropped on a full queue is silent (the press was eaten, no readout), as a dropped turn is.
- The comment at rui.c:4431 names 0x400b693e (1.74) while the code calls 0x400b68d2 (1.73, ported to 0x400b693e).

## ms: the scene edit on a Sidecar machine's SRC view (0.5.2 rc4)

On hardware (rc3): on the SRC view of a Sidecar-machine track (the host's frame over the stock SRC page, `sv.show`),
with PAGE + T15 / T16 held, turning the source knob opened the pool list and locked nothing, and no turn showed a readout
(TUNE, FINE did lock). Both measured in the emulator (`bk_emu.py <tag> srcside`, SAMPLER and GRANULAR drawn, armed, side A):

- **The list.** `enc_body` asks `ls_enc` before stock (the 1038 bank list): knob A on a banked SRC view (`ls_banked`,
  `SMP_M`) and TBLB's knob E opened the list (4A on) on the first turn and sent the later ones to the host (32), so the turn
  never reached `param_apply_delta` / `ms_pad`: no 2D 01 12, the source unchanged, the host's list on the glass.
- **The readout.** `draw_body` drew the 5A 01 08 readout only with `!sv.show`; on the SRC view the host's frame (draw_page)
  was all there was. The turns of TUNE / FINE were reported (2D 01 12) and locked by the host, whose readout came and was
  not drawn.

**The source is NOT LOCKABLE.** The source word (GRANULAR SRC, WAVETABLE TBL / TBLB, MULTISAMPLE INST, CHOP SRC, DSP SAMPLE /
SAMPLER SMP, JUNO / 6-OP FM's preset) is index << 8 | bank << 5 into a pool; the host's MORPH interpolates a Sidecar voice's
P (not a list cell on its pages: `ui::remote_is_list` is false for these), so a lock on it would sweep through the pool's
entries and banks. So, under a held side (`ms.on`, `ms.side`) `ls_enc` does not open the list: the turn is eaten (stock
never moves the source), `ms.nolock` counts it and the readout says NOT LOCKABLE (as `ms_pad` does for its refusals); a
0 delta (1046's UP + SRC asking) is just "no list". The host refuses the same words (scene.cpp `stock_target`:
`ui::remote_track_src_list`, for 2D 01 12 and 2D 01 14 alike), e.g. a DSP SAMPLE / SAMPLER SMP turned with no host frame.

**The readout over the view.** `draw_body` draws it whenever no page or splash is up, the SRC view included, over the
header field as on stock pages (lit, text cut out); ms_tick's redraw at its end gives the host's frame back.

The other ways to the list follow the same rule (fix round 1, review MED 1 / LOW 2): FUNC + YES on the SRC view (1049)
under a held side opens neither the list nor the host's browser (YES and its release eaten, NOT LOCKABLE); an UP + SRC
ask (1046's `u46`, retried up to a second) made under the side is dropped, so the list does not open by itself once the
side lets go. A knob press on the source under the side is the 2D 01 14 as for any knob; the host answers NOT LOCKABLE.

Outside a held side nothing changed: the list opens as before (`srcside` "no side", bk `list salist saopen upsrc dsplist
tblblist ...`). Knob press under the side on the view: unchanged (the Pi ignores SRC-view pushes under a side, rc3).
Tests: `bk_emu.py <tag> srcside` (fails on the rc3 build on the list, NOT LOCKABLE and the readout; on sp1 on FUNC + YES and
UP + SRC; also covers WAVETABLE TBL, TBLB knob E, DSP SAMPLE SMP, JUNO's preset, the knob press), core `test_scene`
capture_src_list_not_lockable (also MULTISAMPLE, CHOP, 6-OP FM; DSP SAMPLE P1, PLAITS P1, GRANULAR P11 still lock).

## BANK menu pattern copy / paste: the pattern in the 2D 0A report (P2)

pattern_copy 0x400abde0 and pattern_paste 0x400abff6 take the pattern's slot record, project + 16092 + 1468 p
(0x400ae510; project = project_singleton). FUNC + REC / STOP pass the working pattern's, the BANK menu (copy loop
0x400406ec; paste: PASTE PATTERN? confirmed by holding STOP while the trigs stay held, then 0x4003f296's loop) the held
trigs' [measured, mv0 --break]. ed_report now derives the pattern from that argument for ops 1 / 2 (else, or out of
range: the working pattern, as before). Test: `sq_emu.py <tag> bankcopy` (BANK + T3 + REC: COPY pattern 2; BANK + T2 +
STOP held: PASTE pattern 1): mv0 reported pattern 0 for both, mv2 2 and 1.

### CLEAR PAT, and the queue (0.6.0 round 3, 2026-12-23)

CLEAR PAT still named the working pattern, so BANK + trig + PLAY made the Sidecar clear the poly tracks of the pattern one was in. pattern_clear 0x400ac11c (1.74 0x400ac188)
takes (slot record, undo step, menu or key) and has three callers [code, 1.74]:

| caller | arguments | |
|---|---|---|
| the BANK menu's loop 0x4003f1d8 | (p, 0, 1) | the held trigs' patterns; no undo |
| FUNC + PLAY 0x400cc564 | (p, 1, 1) | the working pattern, after the undo check (op 4) |
| 0x400a3834, a loop over all 128 | (p, 0, 0) | the +Drive being set up (INITIALIZING +DRIVE, the factory project), at the start of the UI task's main function (0x400a3cb8), before its loop: no host is linked yet |

The report is `2D 0A 03 <pattern> 7F <ok> 00 01 00 00`: the pattern from the first argument, and argument 1 = "the pattern named is the one cleared" (older reports carry 0, so a host can tell
them apart). A record that does not resolve: the working pattern with argument 0, as before. A third argument of 0: no report at all, so that loop can neither fill the queue
nor clear 128 patterns on a host. For that `ed_pclear_det` hands `ed_report` the third argument in the second's place.

`ED_NQ` is 24: a BANK paste or clear does its up to 16 targets inside one UI event, before the UI tick can send. The next tick sends them all (16 x 16 bytes; the USB ring's room is asked per
message, and what does not fit waits for the next tick).

**Known limit.** A second BANK action on many patterns while the sender is held up (a stock SysEx dump going out) can still pass 24. The reports past it are dropped and counted
(`ed.drops`); the host is not told, so the Sidecar misses those patterns' edits.

Tests: `sq_emu.py bankclear bankmany bankcopy edits`.

## pm morph: the Rytm-side morph, ops 09 MORPH-SET / 0A FADER (scene morph, emulator only)

The host's MORPH no longer streams the Rytm's own params as 05 overrides on every fader move: it sends each lock's
A / B once (09) and then only the fader (0A); the audio interrupt interpolates. The hello's caps2 bit 3 says the mod
has it (caps2 was 15 on the morph-v2 branch, bits 0..3; with the re-hello and TBLB bits 63). An older host never sends 09 / 0A; a host that sees no bit 3 keeps the 05 path.

**Wire** (host -> Rytm, `qp_cmd` routes 4..7, 9 and 10 to `pmo_cmd`):

- `5A 01 09 <kit> <n 1..20> {<t> <w> <flags> <a hi7> <a lo7> <b hi7> <b lo7>} x n`: a and b 1/128 step (as 05's v);
  flags 1 has A, 2 has B, 3 both; 0 removes the entry's part. Checked as a 05 record (`pmo_word_ok(t, w, 5)`: no VM / AT
  words), w <= 0x3f, flags <= 3, n and the length exact; any bad record refuses the whole message (2D 01 10 09 1).
- `5A 01 0A <kit> <f hi7> <f lo7> <ramp>`: f 0..16383, ramped over `ramp` blocks (0: a jump). n == 5 exactly.
- Both count as traffic for the 250 ms timeout (`pmo.last_blk`), and both carry the kit (a message for the kit before
  is dropped, `kit_drop`, as 04..06).
- `pmo_cmd` refuses any op it does not know (`else return 1`, review L2): before P3 an op outside 4..6 fell through to
  the 05 parser. `pm_emu.py pmoop` is the guard (failed on the scratch build that routed 9/10 without it).
- 07 STATUS's answer has one more byte before F7: the parts in use (`pmo.mused`, 127 at most): 2D 01 11 is 8 bytes now.

**Records.** A 09 record goes into the ring as one 8-byte `pmo_rec`: `t`, `w`, `op` 9, `v` = flags << 14 | a,
`ramp` = b's high 7 bits, `mix` = b's low 7 (so b needs no wider field). A 0A is one record: `v` = f, `ramp` the ramp.

**State** (fields at the END of `pmo`, after `rany`; m68k aligns an int32 to 2 bytes, so `mpad[3]` puts `fad` on a
4-byte boundary; the static assert pins the offsets pm_emu.py peeks):

| offset in `pmo` | field | meaning |
|---|---|---|
| 10077 | `mpad[3]` | padding |
| 10080 | `fad`, `fad_st`, `fad_tg` (int32) | the fader, 1 << 23 = 1.0; its ramp step and target |
| 10092 | `fad_n` (u32) | blocks of the fader's ramp left |
| 10096 | `mused` (u32) | morph parts in use (07's last byte) |
| 10100 | `mph[128]` {int32 a, b; u32 fl} | the part of slot i (`ent[i]`): a, b 1/128 step, fl & 3: 1 A / 2 B / 3 both, 0 none; fl >> 8 the ramp-in's blocks left |

`PMO_MREL` (8 blocks): a removed part's mix ramps out over it. f -> 1 << 23 maps 16383 to exactly 1.0
(`x + (x + 8191) / 16383` with x = f << 9: one divide per 0A record, in the drain, not per block).

**The interrupt** (`pmo_pre`, stage S-pre, after the drain): the fader's ramp advances once a block, then for each entry
with a part (before its 05 ramps): both sides `ovr = 2a + ((b - a) x f7 + 2^14) >> 15` (f7 = fad >> 7, 0..65536), mix
1.0; A only `ovr = 2a`, mix `1.0 - fad`; B only `ovr = 2b`, mix `fad`. Written into the entry's `ovr` / `ovr_tg` /
`mix` / `mix_tg` (n_ovr 0), so the stage S code that applies an override (the scene mask, the base, the clamp) is the
05 path's, unchanged. An entry with a part is never freed by the "all at 0" check.

**Rules.**
- The part wins over a 05 on the same word (it rewrites the override every block). The host sends no 05 for a word
  with a part, and fills a one-sided part's other side with the step's p-lock value (`flags 3`).
- A new part (on a fresh word, or after its end) ramps its mix in over `PMO_MREL` (8 blocks, 5.3 ms; review M3): from
  the entry's mix, 1 / n of the way a block (`pmo_step`), the override value at once (as a new 05's). The part's pass
  is its own loop before the entries' (only while `mused`), so the loop below runs as before P3.
- A part ends (`pmo_mph_end`: fl 0, `mused--`, the mix to its target) on a 09 remove (8 blocks), a CLEAR or the
  timeout (`pmo_fade`: their ramp). Its last value stays as a plain override whose mix ramps out, as a 05 release.
- A kit change frees every entry and its part (`pmo_free_all`: `mused` 0; a slot taken again resets its part in
  `pmo_get`). The fader is kept across kits; the host sends 0A again before the parts anyway.
- A port-up hello (and a port drop) fades every entry and ends its part, as for 04 / 05 (`pmo.hello_n`). A re-hello
  (3C with flags bit 0, the `re-hello` section) does not: `flush()` steps `pmo.hello_n` only for a port-up hello
  (`st.pm_hello`), so the parts and the fader stay (next build: `morph_rehello`).
- The slots are shared with 04 / 05: a part needs a slot (`pmo_get`); none left: `full++`, `full_op` 9 (the "full"
  notice 2D 01 10 09 2, at most once a second).

**Host** (Sidecar engine `core/mod/rytm_param.cpp`, `rp_morph_set` / `rp_fader`): 0A on a move (at most one a 5 ms
grid, ramped over the fader's own pace) and every 100 ms while a part lives (the keepalive); 09 records once per change
of A / B / flags (removes first), every live part again every 1 s; stepped words and an older mod stay on 05.

**Tests** (pm_emu.py): `pmoop`, `status` (8 bytes), `morph` (4 parts, 0A sweep 0 -> 16383 -> 0, the effective word
the model's within 1 LSB, the kit word untouched), `morph_onesided`, `morph_ramp`, `morph_timeout`, `morph_kit`,
`morph_slots` (the 129th refused), `morph_mix_05`, `morph_remove`, `morph_refuse`, `morph_start` (a new part ramps in),
`morph_rehello` (a re-hello keeps the parts),
`morph_cost` (the ISR cost below).

**The ISR cost** (stage S a block, emulator, OS 1.74, `pm_emu.py cost` / `morph_cost`; mv4 = before P3, mv8 = P3):

| case | mv4 | mv8 |
| --- | --- | --- |
| idle | 0.25 us | 0.27 us |
| 128 entries live (mean / max) | 37.8 / 51.7 us | 38.6 / 54.1 us |
| 64 CLEARs queued (max) | 63.2 us | 66.3 us |
| 64 new entries into holes (max) | 79.4 us | 84.1 us |
| a timeout fade of 128 (max) | 83.6 us | 91.9 us |
| a hello + 64 records + CLEAR (max) | 83.6 us | 91.8 us |
| 128 with 96 route amounts (max) | 94.2 us | 97.2 us |
| 128 morph parts, the fader ramping (mean / max) | - | 74.5 / 92.4 us |

Every max under 100 us (15 % of the 667 us block). 128 parts (the slots full of parts, the worst case) cost about as
much again as 128 plain entries: mean 74.5 us (11 %). The first P3 build (mv5) measured 41.9 us mean for 128 plain
entries and 117.6 us for the timeout fade: -Os stopped inlining `pmo_step` and the part check sat in the entries' loop;
mv8 inlines it (`always_inline`) and gives the parts their own pass.

## Three sites on core-ar2's routes (2026-11-27)

Core-ar2 0.22 has its own site at three places 0026 detoured; elekloader refuses the overlap, so 0026 now takes core's
event or table there (the detours and their registry entries are gone):

- **The sequencer clock's exit** (0x4009bf9e on 1.73, 0x4009c00a on 1.74; was `sq_end_det`): `sq_end` is an
  `ev_seq_tick` handler (mod.toml [elek]). Core's `core_seq_exit_site` calls it at the same place, in the clock's
  interrupt, every tick (stopped or playing), after its own ev_transport / ev_seq_step and after it drained its USB MIDI
  ring (core_midi_irq_drain). sq_end is unchanged (it reads the transport and pattern itself; no 0026 subscriber to
  ev_transport). Not the audio interrupt.
- **Save** (0x400b0738 / 0x400b07a4; was `pj_save_det`): `pj_save(pre, how)` is an `ev_project_save` handler. Core's
  `st_proj_save` is the same routine's entry; at pre 1 (before anything is written, the active slot still the one before
  the save) `pj_save` queues SAVE with the active slot and `CORE_SAVE_SLOT(how)` when it is 0..127, as the detour did with
  its slot argument >= 0. One difference: for a call with slot < 0 stock saves the active slot, and core reports that slot
  (the detour sent nothing); no front-panel path is known to pass -1 (pj_emu drives SAVE, SAVE AS, SAVE TO, LOAD with
  save, CREATE NEW).
- **The page key's cycle** (0x4003ab86; was `smpl_cycle_det`, the F9 gate, with 0029's `sfu_title` after it at
  0x4003ab94): core's `core_cycle` covers both (0x4003ab86..0x4003ab9b). 0026 contributes a `core_view_pages` entry
  (`smpl_view_page` = {CORE_VIEW_SAMPLE, page 5, `smpl_shown`}): core 0.15+ gives the SAMPLE view's stock page 5 (SMPL
  WAVEFORM) that shown, which answers 0 on a Sidecar machine's track (`smpl_hold`, unchanged), so the key steps over it,
  the index stays 0 and core pushes the page's title (SAMPLE) to the header, as 0029's detour did. The per-tick
  normaliser (part 1 of F9) is unchanged. build.py passes `[elek] contribute` into the bundle's mod.json for this.

Tests: cu_emu.py smplpage_*, smplprobe; pj_emu.py saveas saveto saveto_empty loadsave createnew setters; sq_emu.py
ticks switch pause hello fill*; the emulator links against the trimmed test core with these four core sites kept.

Fixes (2026-11-27):

- **Save with slot < 0**. A probe counted, per emulator run, the entries of st_proj_save and the times its
  slot < 0 branch was taken: pj_emu.py all, 39 runs, 8 entries, slot < 0 never; bk_emu.py (every test but dspold), 243
  runs, 0 entries, slot < 0 never. No tested front-panel or Sidecar path reaches it, so the difference above stays a
  note and no test pins it.
- **Registers across the cycle** (an open question then). sfu_title restored d0/d1/a0/a1 around its call; core_cycle
  calls `smpl_shown` as a C function and does not promise them back. The cu suite (254 pass, 0 fail) and smplpage_*,
  smplprobe pass on the core-ar2 port build, so stock's code after 0x4003ab9b does not rely on them there.
- `smpl_view_page` now uses the SDK's `struct core_view_page` and `CORE_VIEW_SAMPLE` (`<analog-rytm-mk2/pages.h>`,
  build.sh adds the pinned elekloader's sdk/include); the code is byte for byte the same.
## Per-block gates: pm, the audio-entry handler and the analog pin run only when they have work (emulator only)

**Problem.** Three of this mod's hooks ran their whole body in every audio block (1500 a second) whether or not there was
anything to do: `pmo_pre` / `pmo_post` around the LFO call (pm), `rui_render_in` at the interrupt's entry (the QUICK PERF
compare, the stock SysEx flag's gaps, the freeze probe's count) and `pin_frame` at the voice frame's sender (the analog
pin). Few instructions (82 + 57 + 26 a block), but each touches its own code and data lines, and with a busy stock block
those are refilled every time: under the emulator's cycle model the three cost about 2.5 points of the CPU in a 12-track
project.

**Design: one byte a hook, in one cache line, tested in the stub before any call.** 0021's `hook_gate` is 16 bytes on a
16-byte boundary (one cache line of the V4e), zero at every boot (0021's `.usr`): byte 0 is 0021's own `ext_smute`,
bytes 1..3 are this mod's: `G_PMO` (+1), `G_RIN` (+2), `G_PIN` (+3). A byte not 0 means "this hook has work this
block"; 0: the stub runs the stock code alone. The three stubs sit back to back from a 16-byte boundary
(`rui_render_in`, `pmo_lfo_det`, `pin_det`: 58 bytes, four code lines; the paths with work are out of line behind them).

The rule that keeps a wake from being lost, the same for all three: **who sets a byte writes its state first and the byte
after; the audio interrupt, the only one that clears, writes the byte 0 first and looks at the state after**, setting it
again when something is there. Whichever way a setter (a task, or the panel UART's interrupt) and the audio interrupt
interleave, the byte ends set while work waits. Every setter is a single byte store.

**pm (`pmo_lfo_det`, G_PMO).** Gate 0: `pea <the site's next instruction>; jmp lfo_block`, the stock call with its
argument where it was. Set by: the MIDI task after it queued a message's records (`pmo_cmd`, once after the last record)
and for an 07 STATUS; the UI task where it bumps `hello_n` (a new link), `lost_n` (the port dropped) or `reload_n` (a kit
reload). Cleared at the end of `pmo_post` when no entry is in use and the fader is at rest; set again at once when the
ring is not empty or one of the three counters is not taken yet. So the hook runs from the block after a record arrives
(as before: the record waited for the next block then too) until the last entry is freed: for one OFFSET with no
follow-up, the 250 ms timeout plus the 32-block fade, 410 blocks.
- pm's block clock (`last_blk`, `scn_blk`, `ran`, the timeout) is the OS's audio block counter (0x419ca2ac, `SQ_BLK`), no
  longer 0026's own count: nothing of 0026 counts blocks any more.
- 07's flags bit 1 ("the hook ran in the last block") would read 0 with nothing modulated. The request wakes the hook for
  one block; `pmo_pre` notes the request it saw (`stat_ran`), and the answer's bit is set when the hook ran in the last
  block **or** for this request. If the request's audio block has not come when the UI tick wants to answer, the answer
  waits one tick (50 ms), once.
- A kit change with no entry needs nothing: `pmo.kit` is brought up to date by the next run, before it drains the ring.

**The audio-entry handler (`rui_render_in`, G_RIN).** core's ev_render_in subscriber is now a stub: the gate byte, then
the low byte of the OS block counter (0: a **look**, every 256th block, 0.17 s); neither: `rts`. Else `rin_slow`:
- clears the byte, then: a panel message (its own byte, `G_PAN` = `hook_gate + 4`, which the receiver's exit writes
  before the gate byte and only this handler clears) arms `rin.linger` = 450 blocks (300 ms). The panel's mark is not in
  the gate byte's value: a task's wake (`rin_wake`, one store of 1) and the handler's own clear could wipe it there. 300 ms,
  not 100: a UI tick on a loaded unit is 66 to 84 ms apart [measured on a unit] and a key's effect can land two ticks
  after the key;
- the stock SysEx flag's gap (`txsx_gap`), as before; `rin.txsx` (set to 450 by `txsx_wait` each time it finds the flag
  set, with a wake) keeps the handler running while 0026's sender waits for a gap in a stock dump, so the 2 s bound and
  its restart at a gap work as before;
- at a look: the freeze probe. `fp.looks` counts the looks since the UI task last ticked (the tick clears it); more than
  12 (2.05 s) is "stuck", so the first 4E leaves **2.05 to 2.22 s** after the last tick (it was 2.0 s), and again every 29
  looks (4.95 s). The seconds in the 4E are `looks * 256 / 1500`. Counting looks, not the counter's difference, keeps a
  test's poke of the OS counter from reading as a stall;
- `qp_isr`, which now says whether a change is still waiting (its 8 ms gap, or the sender busy);
- sets the byte again while the linger runs, `rin.txsx` runs or `qp_isr` waits.

What wakes it for the QUICK PERF report, input by input:

| Input of the 0E report | Changes where | Wake | Report delay against 0.5.2 |
|---|---|---|---|
| the pot's position | the panel receiver's kind-4 store (0x40082184; the panel UART's interrupt) | `rin_panel_det` at the receiver's exit | none: the audio block after the store, as before [measured] |
| FUNC | the button driver's key state, same receiver | the same exit | none [measured] |
| the macros' mute (0x8000ed74) | the UI task, after a key | the 300 ms linger after that key's panel message (per block, as before); else `qp_tick` | none after a panel gesture; up to a UI tick (50 ms) when it changes with no panel message (a kit load) |
| the macros on the pot (`qp.mask`) | `qp_tick` reads it, 20 Hz, as before | `qp_tick` | none (it was a tick's value before too) |
| the hello's owed report, `qp.live` | the UI task | `qp_tick`, same tick | none |

`qp_tick` compares the report's word (`qp_word`, the interrupt's own compare) with the last one sent and wakes the
handler when they differ: the net under every row.

**The new detour, `rin_panel_det`.** The panel receiver (fn.panel_receiver 0x40082084, 1.74 0x400820f0: the panel UART's
byte parser, in that UART's interrupt) leaves a finished message through `moveq #1,%d6; move.b %d6,<panel_rx_idle>`
at 0x400824bc (1.74 0x40082528; 8 B, registry), then its epilogue at 0x400824c4. Every message case branches to
0x400824bc after it stored its data; a header byte goes to 0x400824c4 and passes it by; nothing branches into the 8
bytes [code, both images]. The stub re-emits the pair, stores 2 in `hook_gate + 2` through d6 (the epilogue restores
d6; the flags are those of a positive byte moved, as the displaced pair left them) and jumps to 0x400824c4. One visit a
pot message, a key press and a key release [measured, `--count`]. Where the pot is stored was already known (0.5.0's
table above: 0x40082184 / 1.74 0x400821f0) and was confirmed with a write watch on 0x42f9210c (one writer, that store).
0031's `panel_rx` detours the receiver's entry (8 B at 0x40082084): no overlap, and keys it injects pass the exit too.
On hardware the panel MCU's message rate at rest is not known from the emulator (it sends on change there): if it
streams (pad pressure, a noisy pot), the handler runs as often as before and the gate saves nothing, but costs nothing.

**The analog pin (`pin_det`, G_PIN).** Gate 0: the two displaced instructions and back. Set by the UI task after it
wrote `pin.mask` (the 2E handler; the hello's `sq_forget`). `pin_frame` clears the byte before it reads the mask and
sets it again while a track is pinned, a voice was pinned in this block or a voice is closing. A closing voice keeps
the gate until stock starts it (its decay record is written every block until then, as before). `pin.calls` now counts
the frames seen with the gate set; the timer is read after the early return.

**Not gated here:** `sq_end_det` (the sequencer clock's exit, 203 a second), the UI tick's jobs, 0025's `sfx_block`.

**Cost (the cycle model, OS 1.74, cycles a block; 1 point = 1 % of the CPU).** Each build against the one before, the
12-track test project stopped / playing, the 4-track one stopped / playing:

| Step | Instructions a block | Cycles a block | Points |
|---|---|---|---|
| 0021 `ext_mix_det` | -8 | -204 / -135 / -150 / -145 | 0.12 / 0.08 / 0.09 / 0.08 |
| `pmo_lfo_det` | -78 | -2319 / -2626 / -2152 / -2363 | 1.32 / 1.49 / 1.22 / 1.34 |
| `pin_det` | -22 | -432 / -539 / -304 / -368 | 0.25 / 0.31 / 0.17 / 0.21 |
| `rui_render_in` | -52 | -1635 / -1659 / -1919 / -1674 | 0.93 / 0.94 / 1.09 / 0.95 |
| the three stubs back to back | 0 | -291 / -274 / -253 / -288 | 0.17 / 0.16 / 0.14 / 0.16 |
| **all** | **-160** | **-4881 / -5234 / -4778 / -4837** | **2.77 / 2.97 / 2.71 / 2.75** |

Busy, 12 tracks stopped: 97.20 % before, 94.43 % after; playing 99.53 % to 96.56 %. The model is high for code that
runs once a block (it charges a refill for nearly every line of it): expect about half of these points on the unit.
`modcost_emu` (instructions only, a stock pattern playing): the mods' total 2.554 M to 2.313 M instructions a second.

**Tests** (each fails on 0.5.2: the hook's body ran 6000 times in 4 s): `pm gate` (a silent host: `pmo_pre` once, for
the hello; one OFFSET: the word changes within a block of the record, 410 runs, then the gate 0; 07 with nothing
modulated answers with bit 1), `rui qpgate` (4 s with a host: the body 25 times; eight pot moves at odd phases: every
report in the first block after its store, the counter's steps 0 for all eight as on 0.5.2; FUNC down and up the same;
the gate 0 a second after the last message), `rui qplinger` (one pot move: the body runs 320 to 520 times, the 300 ms
linger, then both bytes 0; the build before ran it 169 times), `sq pingate` (no pin: 2 calls in 4 s; pinned: every block; unpinned and
stock's start: the gate 0 again), and 0021's `us mixgate`. `sq freezeprobe` and `fetchrace` cover the look and the
dump wait.

### 0025's dirty gate: the resend request and STATUS bit 2

0025 no longer resends its 13 SENDFX tracks in turn. 0026 asks for them at each port-up hello and at each re-hello
(`SFX_RESEND`: one `or.l` into the gate's word, hook_gate + 8), where it already owes the machines and the kit. The
pm STATUS answer's flags byte carries bit 2 while 0025's `sfx_missed` (hook_gate + 6) is not 0: its sweep found a
change of a reported word that no writer had marked (0025 design.md "The dirty gate").


## pm fast path: plain offsets without pmo_pre / pmo_post (emulator only)

**Problem.** The common case of pm is a Sidecar LFO on a Rytm parameter: plain OFFSET entries (op 04) on sound words
9..41, refreshed every 5 ms with a ramp. Once any entry lives, the full path (`pmo_pre`, the stock LFO, `pmo_post`) runs
every block: about 415 instructions for 2 entries, but spread over many code and data lines that the busy audio block
has evicted, so 16 us a block on the timing emulator, and +25.9 us a block for the whole interrupt over no messages.

**Design.** A packed copy of the live entries, used only while every live entry is a plain offset on 9..41: no
override mix and no override ramp (`mix`, `n_ovr`), no morph part (`mused`), no fader ramp (`fad_n`), no route amount
(48..55), no VEL word (56), no word 1..8, and at most 16 entries. `pmf` (16-byte aligned): a header line (n, the kit the
check compares, a busy byte, the kit; `sum`; `wr`; `dl`) and one line an entry {2 g, n_off, the slot; off, off_st,
off_tg}, in slot order.
- **Arm.** `pmo_post`'s end packs the entries when they qualify (`pmf_arm`); else the fast path stays off (n 0).
- **The stub** (`pmo_lfo_det`, gate set, armed): one compare of `pmo`'s counters line (stat_req, hello_n, lost_n,
  reload_n) plus `wr` against `sum` (what the interrupt has taken: rt, stat_ran, hello_s, lost_s, reload_s); the active
  kit against the kit byte; the OS block counter (SQ_BLK) not past `dl`, the 250 ms timeout's deadline (`last_blk` +
  375, kept by `pmf_chk` / `pmf_arm`), so the timeout cannot fall this block. The deadline is in OS blocks, the same
  compare as `pmo_pre`'s, so a block in which the site did not run cannot make it late. All pass: the stock LFO
  call, then `pmf_run`: per entry the ramp's step exactly as `pmo_pre` steps it, then `pmo_word`'s add without the
  override, clamped to 0..0x7fff. Back to the site's `addq.l #4,%sp`. The code is one run from a 16-byte boundary in the
  gated stubs' group, behind the closed-gate stubs (which are byte for byte as before: nothing live costs the one test
  it cost).
- **`wr`** mirrors the ring head: `pmo_cmd` adds 1 before it publishes each record (`rh = h + 1`). So `wr` equals `rt`
  only while the ring holds nothing new and no push is under way, and the check sees every record the full path would
  drain in the same block. Only the MIDI task writes it.
- **A check fails** (`pmf_chk`, C): a kit change, a reload, a hello, a port drop or a 07 hands the block to the full
  path (`pmf_fall`: the packed ramps back into `pmo.ent`, n 0; the full path runs this block exactly where the fast
  blocks left it). The ring is drained as `pmo_take` drains it, in order, at most 64 a block: a 04 on a packed entry
  sets its ramp (as `pmo_off`), a 04 of 0 on no entry does nothing, another kit's record counts `kit_drop`, a 04 of
  v on no entry makes the entry as `pmo_take` makes it (`pmo_get`, `pmo_off`) and packs it in slot order while it fits
  (`pmf_new`); any other record hands the block over at that record (`rt` there: the full path drains on from it).
  Then the timeout: due this block -> the full path. Then the entries this block's step ends (no ramp and off 0, or one
  step left to a target 0): freed as `pmo_pre`'s loop frees them (slot order, then the top), unless that is all of them
  (`pmf_free`; then the full path's block, where the gate closes as before).
- **The kit byte** is 0xff when an entry's next step lands on 0 (`pmf_run` marks it, `pmf_arm` too): the next block's
  check fails and its `pmf_chk` frees the entry in the same block the full path would have.
- **Not changed:** the wire, every record's meaning, the order of the stages (the offset is added after the stock LFO,
  as `pmo_post` adds it), the VEL words (all 0 while no VEL entry lives; the fast blocks leave them so), the gate's rule.
  What the fast blocks skip is bookkeeping no reader needs while they run: `runs`, `ran`, `stat_ran` (a 07 always takes
  the full path's block), the timing sums.

**Equivalence test.** `pm_emu.py fastexact` runs one script of poked segments twice, as built and with the fast path
forced off (`pmf.force`), and compares the effective words, `used`, the VEL word and the gate line in every block, and
pm's counters at the end: ramps, refreshes, clamps at both ends, 4 entries, an entry ramping to 0, all entries ending
at once, more than 16 entries, a CLEAR, an override, a VM amount, a VEL word, a word in 1..8, a scene lock with an
override, a push under way (`wr` ahead of `rh`), 84 records pending at once (more than one block drains), 13 FX track
words beside 3 others (16 entries) ending in one block, 07, a hello, a port drop, a reload, a kit change and back, the
OS block counter moved on by 360 (blocks the site missed: the timeout falls by OS blocks, as `pmo_pre`'s), the
timeout's fade. It also compares pm's own state at every segment's end: `rt`, `to_last`, `top`, `nfree` and
`fstk[0..nfree)`, `link_drop` and the `idx` table. The other-kit drop in `pmf_chk` (a record whose kit is not the
armed one while the active kit is) is not reached by a test: `pmo_cmd` drops another kit's message at the push, and a
kit change makes `pmf_chk` fall before it drains. Both runs start a quarter block after the audio interrupt returns
(a break at its `rte`), so a segment's pokes land between interrupts whatever the base snapshot's phase; `fastphase`
(named) runs it from three starts a third of a block apart. `fastlf2` runs pm's fast path with LFO 2 live (its words
set by pokes, with MIR, CMP and NORND, 4 tracks): as built and with the fast path forced off, LFO 2 and LFO 1 each run
once a block (`lf2_isr` and LFO 1 entered once a block, `runs` and `t_n` one more a block, `t_mis` / `t_misr` 0), and
the effective words equal in every block, through `.Lpmf_lf2` and the full path (an override). **Cost test.** `fastcost`
(timing emulator, 2 offsets on BD TUN / PAN at the 5 ms grid with ramp 8, playing): the S stage at most 4 us a block
(16.1 before) and the interrupt at most +15 us a block over no messages (+25.9 before); measured 3.96 us and +10.9 us
(4 offsets: +11.5) with the deadline compare (3.65 / +10.6 / +11.2 with the earlier per-call count).


## 0.5.3 quiet: nothing sent until a Sidecar speaks (emulator only)

> **As released (0.5.3 has the per-block gates too).** Where this section says 0025 sets `pend = 0x1fff`, keeps a
> round robin, or that reports flow "as 0.5.2": 0025 now has the dirty gate (its design.md). While quiet it treats
> the link as a port that is down: nothing compared, nothing sent, its marks dropped. At the wake the tick also asks
> 0025 for all 13 tracks (`SFX_RESEND`) and wakes the gated QUICK PERF compare (`rin_wake`); 0025 marks them itself
> as well when it sees the link up again. After that a track is reported when it changes; there is no round robin.
> The tests: `quietwake` checks the full report at the wake, that a later change is still reported, and that no
> report repeats its track's last value; `quietback` checks the port-up's full report.

**Problem.** A Rytm with the mods on a computer's USB (OVERBRIDGE mode, a DAW, no Sidecar) got 15-17 messages a second for
as long as the cable was in: 0025's SENDFX round robin (13/s) and 0021's `19 ASK` retries (2.2/s), plus on-change reports
(49, 4B ACTIVE, 10, 23, 25, 50). Every sender tested only that the port is configured (0x413db254 == 1), which a computer's
host is too. And 0025's per-block compare ran in the audio interrupt with or without a host: +1.8 M instr/s of the
+2.48 M/s the 0.5.2 set costs over stock 1.74 (busy 12-track project).

**How "a Sidecar is there" is decided.** The UI tick: a valid host message on this link (0026's `rx`, which every valid
30..3F, 28, 2E, 2F, 45..48, 4A, 4F, 5A counts) since the port last dropped (`st.q_rx`) sets `st.q_host`. The Pi always
speaks to 0026 first: it answers the port-up hello with 3C (or its splash, 38 / 39 / 36), and a host that missed the hellos
asks with 3C 01 (re-hello). A port drop clears it. A link is judged by the port only, not by a timeout: the Pi sends no
idle keepalive (its 3C every 250 ms is only for an open page, the SRC view or a popup).

**`rui_quiet`** (a global word in 0026's .bss; the UI tick is its only writer): 1 while the port is down, and once
QUIET_TICKS (200 ticks, 10 s) have passed since the port came up with no host message on this link; 0 otherwise. So the
first 10 s of every link are exactly 0.5.2 (the three hellos at 0.5 / 1.5 / 2.5 s, the link-up burst), and a host that
answers any hello is never quiet. While it is 1:

- 0026 `send()` and `isr_send()`: "not now", as with the port down (callers keep what they owe and try again); `qp_isr`
  returns before its compare (qp.last kept, so a change made in the quiet is reported at the wake).
  The one exception is the freeze report (4E, `fp_check`, `isr_send_any`): it tests the port only, since a stuck UI task
  never ticks and `rui_quiet` keeps whatever it last was (the port-down 1 when the task stuck before the port came up).
  It goes at most every 5 s and only while the UI task is stuck (`sq_emu.py freezeprobe`, failing on qn2).
  The beacon hello (below) is the other one: `send_any`.
- 0025 `sfx_block`: after the active-kit test (kept, so `km` is what 0.5.2 would have), the link counts as down (the marks dropped, return): no
  compare, no send. The first blocks after the wake send every track (4 a block), from the trig array or the live kit as
  usual, so the host's first values are complete and current.
- 0021 `ext_ui_lock()` (every UI-task send: 19 ASK, write-backs, names, the slot menu) "not now"; `ext_try_send()` (the
  audio interrupt's trig / 11 / 45 / 10) drops the message as the sender does with the port down (no stale trig at the
  wake; the wake's hello owes the 45s again, the next trig carries every word). Both only with EXT_SLOTS (area builds).
- 0029 and 0030 `try_send()`: "not now".
- Not gated: 0023 (a cave mod; it sends only on the user's file-browser actions on the Sidecar drive) and 0022's looper
  reports (looper mode, keys=1 only, never in a 0026 build).

**The wake.** When a host speaks after the quiet began (`st.q_host` set while `rui_quiet` is 1), the tick clears
`rui_quiet` and queues what a re-hello queues (the hello, `mr.all`, `mr.kit_owed`, `ar.owed`, `sq_forget()`,
`ls_host_p13 = 0`; `hello_n = 3`, no fade of param modulation). A re-hello request in the same tick collapses into it.
The Pi (firmware 0.5.3, core/ui/remote.cpp `remote_link_state`) now also asks for a re-hello when the Rytm's link comes
up and no hello was heard, since a quiet Rytm no longer produces the traffic that used to start its asking. An older Pi
(0.5.2) that missed the port-up hellos stays unanswered until the next port-up (a replug): the hellos themselves still go.

**Fields** at the end of `st`: `q_rx`, `q_host`, `q_beacon` (the tick of the last beacon, or the quiet's start),
`q_beacons` (beacons sent). The global `rui_qn[2]`: quiet periods begun, ended by a host (fix round 1: moved out of
`st`, so the tests read them by symbol).

**Fix round 1 (review 2026-11-27).**
- The beacon (MED-1): while quiet, one hello (35, the hello's bytes only, through `send_any`, which tests the port but
  not the quiet) every BEACON_TICKS (600 ticks, 30 s) from the quiet's start. Any Pi that is alive answers a hello
  (3C or its splash), including a 0.5.2 Pi whose engine missed the window, and the answer wakes the link as above (its
  own hello, the owed reports). It costs a computer's host 2 x 11 B a minute. `sfx_emu.py quietlate`.
- `rui_quiet` is 2 (not 1) while the port is down; every sender tests "not 0". 0021's slot-prints scan takes only 1
  as "no Sidecar" (LOW-3). At a port-up the flag is stale for up to one tick, and with 1 there the first scan after a
  link-up waited a second (sp_emu `prints`: 230M, limit 210M).
- The host-only ticks (LOW-4): `dp_tick`, `pj_tick`, `kd_tick`, `qp_tick` and `pmo_tick` also need `!rui_quiet`, so
  `pj_drain` runs while quiet. The 4B ring keeps nothing stale for the wake: one LOST, then the hello's LIST.
- A host must speak to 0026 first (LOW-9): only what 0022's LP_RUI routes to 0026 counts (30..3F, 28, 2E, 2F, 45..48,
  4A, 4F, 5A). A host that spoke only to 0021 (1A-1D), 0029 (21/22/24/51) or 0030 (26) would not wake the Rytm. Every
  Sidecar answers the hello through its remote UI, so this holds.
- Order at the wake (LOW-7, accepted): `rui_quiet` clears before the UI task's flush sends the hello, so 0025's 13
  SENDFX (and 0021's, the 2D) can reach the host before the 35, as at a 0.5.2 port-up. A merely slow Pi that answers a
  window hello after 10 s gets a second 35 from the wake. Harmless.
- Tests (fix round 1): `quietlate` (the beacons at 40 and 70 s, nothing else in 15..75 s; a 3C 100 ms after the first
  one wakes everything); `quietwake`, `quietback` and `quietlate` require all 13 tracks' SENDFX within 40 ms of the first
  one after the wake (MED-2: without 0025's `pend = 0x1fff` 2 of 13 come); `quiet` counts 0021's scans (at most 35 in
  30 s; 153 before). Every saved host=True run of us_emu's harness asserts `rui_qn` == {0, 0} (LOW-6). It found sfu
  `xreset-load`: after a project load the stand-in's single keepalive was spent and the link went quiet and woke, so the
  stand-in (tools/emu/sidecar_host.py) now speaks every 8 s of a run, as a Sidecar would within any link's window.
- A host that never reads (LOW-8, accepted): the window's burst stays queued (about 436 B, 16 of 30 requests) while
  it never drains. It does not grow; the senders need 2-4 free requests, so they still work. A class-compliant host polls
  the endpoint whether or not an application has the port open.

**Tests** (`sfx_emu.py quiet quietwake quietback`, the research's busy 12-track project, cold booted, PLAY, a host that
reads and does not answer; all fail on the 0.5.2 bytes, tag qn0, and pass on qn1):
- `quiet`: the three hellos in the window; 15 .. 45 s after the link came up no sysex at all (0.5.2: 558 in 30 s with a
  player's pads and turns), and the mods' executed instructions in that span at most 0.8 M/s above stock's
  (0.5.2 +2.48, qn1 +0.69).
- `quietwake`: silent to 20 s (BD's SFX1 turned at 17 s), then one plain 3C 1: the hello within 1 s, SENDFX of all 13 tracks
  within 2 s with their current values (BD the turned one), 19 ASK, 45 and 2D after it, the round robin to 40 s.
- `quietback`: a Sidecar speaks at 1 s (reports as 0.5.2), VBUS off 20 .. 22 s, back silent: the port-up hellos, quiet
  35 .. 45 s, a 3C at 45 s wakes everything as above.

## Stock's USB request queue after a port reset (usbq_link)

Stock keeps the USB requests in a ring of 16 slots (64 B apart; once the ring has been used, each slot's +52 holds its
successor, the last pointing back to the first; stock's add never initialises it) with a list on it: head 0x402d7394,
tail 0x402d7390. The add at 0x40005a00 either starts the list (type 2: head = tail = the request) or appends
(`movea.l tail,%a1; move.l %a0,tail; move.l %a0,52(%a1)`). The transfer loop (0x40005e9c) walks from the head,
re-queues each finished request with an append (0x400060d8), steps to `+52` and at its end stores the slot it
stopped at as the new head (0x40006110). The port reset at 0x40005c3c clears 0x402d73c4, then head and tail to 0:
after it, until the host's next list start, **head and tail are 0** and the loop is idle. A transfer loop that was
already walking when the reset came appends in that window, finds the tail 0 and writes its address to 52(0): the
strict fault `pc 40005ab6 write page 00000000 first 00000034` on a host brown-out or re-plug. On hardware that write
lands in low memory instead.

Whether the append falls in that window depends on timing, and the timing moves with the layout of the mods' code: the
same code with about 2.8 KB more before 0025 hits it at most brown-out offsets, whether or not the area's end crosses
a 4 KB page, and the release layout does not hit it at the offsets scanned. It is a stock race that layout exposes,
not a fault of the shifted code, so the test forces it (below).

usbq_link (detour at 0x40005aaa, the 6-byte `movea.l 0x402d7390,%a1`) does the append as stock when the tail is set.
When the tail is 0 (usbq_link_null) it clears the request's +52, sets head then tail to the request (a type 2
start's order) and rejoins stock at 0x40005aba (`tst.l %d1`, the type test, then the hardware prime 0x40003d24 as
before). The loop that appended then walks its old list into the request, stops at its cleared +52 and stores the
slot it stopped at as the head: head 0 (the request already completed) or the request (still in flight, a one-element
list the next completion walks). During the outage the loop is idle or has that one request, and the tail is the
request; the host's next list start sets head and tail again. Without the clear the loop stops one slot further and
leaves head on a ring slot no add queued (measured: head = tail + 64, tail+52 = head), which it would take as
pending. Only %a0 and %a1 are used, as stock does. It runs on the USB path only, never in the audio interrupt. Like
stock's add it takes no lock: the gap between the tail store and the link store stays as stock has it, with two more
instructions (the test and the branch) on the path with a tail.

Tests (frz): `usbq` forces the race on any layout: a first run lets the host enumerate and the stream run, the next
runs load its snapshot and poke the tail to 0 (the state the reset leaves for an append of a loop already walking).
Strict, no fault at pc 40005ab6; usbq_link_null runs; the tail is a request afterwards; stopped at the rejoin, head and
tail are the request and its +52 0; after the loop's head store, head 0 or the request; then a brown-out: after the host
is back the UI renders, play steps, a key reaches the UI, transfers complete at stock's rate, the port-up hello comes
again and head is the tail or the tail's +52. It fails on a build without the guard. `gone` (six brown-outs at
2000..2350 ms, strict) keeps the race (pc 40005ab6) apart from other strict accesses; on this branch's layout the race
shows, so usbq_link_null must run in at least one of the six, and gone-outage checks, at 2500 ms after the guarded
append, head 0 or the request, tail the request, its +52 0.

## lm: the built-in load meter (emulator only)

**What it is for.** A user (or a test of ours, such as a build with the instruction cache half locked against one
without) can read the Rytm's load on their own project: the audio interrupt's mean time a block, its **longest block**
and the **longest gap between two blocks**, the idle task's share, and the UI tick's rate and longest gap, per 0.5 s
window, each window tagged stopped / playing / panel in use. The host (the Sidecar's web page) asks; the Rytm measures
only while it is asked.

**Off costs nothing in the audio interrupt.** No site, no gate byte, no event subscription: with the meter off the
audio interrupt and the context switch run exactly the instructions of a build without the meter. What is added
outside them: the UI tick compares two counters (`lm_tick`), the host command has one more case.

**On: three exception vectors.** The OS's vector table is RAM (0x40000000, below the image). While the meter is on the
UI task points three of its entries at wrappers in this mod, and back when it goes off (each a single store):

| vector | stock's handler | wrapper |
|---|---|---|
| 191 (0x400002fc) | the audio interrupt, 0x4011fb66 (1.74) | `lm_avec`, then `lm_aexit` |
| 32 (0x40000080, trap #0) and 205 (0x40000334) | the context switch, 0x40000410 | `lm_svec` |

- `lm_avec` (10 instructions) pushes the time (DTCN0) and, under stock's frame, a second exception frame (format 4,
  the real frame's vector number, the status register as it is with every interrupt masked) whose pc is `lm_aexit`,
  then jumps to stock's handler with every register as it came. Stock's own `rte` therefore lands in `lm_aexit`.
- `lm_aexit` (20 instructions) reads the time again and books the block: its time into the window's sum, the
  window's longest block, the gap from the block before (start to start) into the window's longest gap, a block
  count, and, when the interrupted task is the idle task, the time into `idle_isr`; then `rte` through the real frame.
  Interrupts are masked from stock's `rte` to this one, so nothing an interrupt held back while stock ran is counted
  as the block's; such an interrupt runs 20 instructions later than without the meter.
- `lm_svec` starts with stock's own first instruction (`move.w #0x2700,%sr`: only a handler's first instruction runs
  before interrupts are sampled again, and stock relies on that), adds the time since the last switch to `idle_acc`
  when the idle task is the one going out (0x42f67924 still names the outgoing task there), notes the switch's time
  and count, and jumps to stock's handler with every register as it came.
- Stack: 12 bytes more on the interrupted task's stack while the audio interrupt runs, 20 in `lm_aexit`; 8 at a switch
  (popped before stock's switch runs). See "Stack" below.

**Before it writes a vector** the meter checks that the three entries hold stock's handlers (another build or mod
there: nothing is written, the reports carry flags bit 4 and no measurement). If a whole window passes with no block
measured (the table written is not the live one), it takes the wrappers out and says so (bit 5). Going off writes
stock's address back only into an entry that still holds the wrapper. After either refusal the meter keeps reporting
(with the flag) and, while the host renews, starts again on a renewal 5 s later (`LM_RETRY`): a vector that another
handler held for a while (stock rewriting an entry around a load, say) is measured again once it is stock's, and the
host still sees the flag between two tries (`lm_emu.py vecbusy`: the other handler at the start, put there while on,
the lease's end and the retry).

**No lost maximum.** The audio wrapper writes one of two 16-byte slots (`lmw.cur`). At a window's end the UI task
points `cur` at the other (zeroed) slot with one store; from the next block on the interrupt writes that one, so the
slot the UI task then reads and zeroes is no longer written: every block is in exactly one window, and a longest
block that falls on the window's edge is not lost. The switch wrapper's and `idle_isr`'s counts only grow; the
window takes differences.

**Wire.** Host -> Rytm `5A 01 60 <mode>`: 2 = on, a 3 s lease (the host renews it every second); 0 = off; neither
is answered. Any other mode is refused (`2D 01 10 60 1`), so a host that asks for an older test build's report
(mode 1) learns that this build does not send it, and a Rytm build without the meter refuses mode 2 the same way: the
refusal is the capability test (no hello bit is spent). Rytm -> host, once a window (750 audio blocks, closed at the
UI tick that sees them): `2D 01 60 <ver 2> <nw 13> {<word: 5 x 7 bits, MSB first>} x 13`:

| # | name | what |
|---|---|---|
| 0 | seq | window number since the meter went on |
| 1 | flags | bit 0 playing at the window's end; 1 the transport changed in the window; 2 the panel was used in it (a key, knob or pad message came between two of its UI ticks); 3 the first window (shorter); 4 the vectors were not stock's; 5 no block measured; 6 the window is over 10 s (the UI task stalled: over 32 s, words 2, 5, 8 and 11 are 2^32 - 1, saturated, as the 32-bit counter wraps at 32.5 s; `lm_emu.py long`) |
| 2, 3 | win_t, win_blk | the window in DTCN0 counts and in audio blocks (1500 a second: the two give the clock) |
| 4 | r_n | blocks measured (= win_blk +-1) |
| 5, 6 | r_sum, r_max | the audio interrupt: its time, its longest block |
| 7 | g_max | the longest gap between two blocks' starts |
| 8 | idle | the idle task's time less the audio interrupt's part of it (other interrupts that hit the idle task still count as idle) |
| 9 | sw_n | context switches |
| 10, 11 | ui_n, ui_gap | UI ticks, the longest gap between two |
| 12 | ui_own | this mod's own time in the UI entries |

A report that cannot be sent (a stock dump under way, the ring full) waits for the next tick; a newer one replaces
it (the host sees the gap in `seq`). A dropped port ends the meter with the lease, 3 s later.

**Cost (cycle model, tools/emu/lm_emu.py cost).** Off: the audio interrupt runs the same instructions as the build
without the meter. On: 30 instructions a block and about 3 us (the wrappers' code and data lines are refilled each
block, as all of the interrupt's code is). The reading is of the whole wrapped interrupt up to `lm_aexit`'s second
time read, so it is that much above a meter-off block. The sound is unchanged with the meter on (`lm_emu.py null`:
the codec's 16 channels bit for bit).

**Port notes.** The vector numbers are the hardware's (the interrupt controller's sources), the same on every OS of
this box; the two handler addresses are in the tree as 1.73's and translated by the port; `idle_tcb` is a `[[data]]`
guard in re/os, and so is the first-instruction rule: `lm_sw_first` (kind "code") says stock's context switch at
0x40000410 starts with `46fc 2700`, which `tools/ostarget.py data 1.74` checks in the stock image and `lm_emu.py boot`
in the running one. Another Elektron box needs its own three numbers and handlers, and that rule checked again.

**Stack.** At most 20 bytes more on the interrupted task's stack (12 while stock's handler runs, 20 for the 8
instructions of `lm_aexit` that hold d0/a0), never more: the audio interrupt does not nest with itself, and `lm_svec`'s
8 are popped before stock's switch runs, so the two never add up beyond 20. No task's headroom was measured: that
needs each task's stack bounds, which the build does not know (the idle task's stack sits in the 16 KB between its
TCB and its saved stack pointer; the others are not named). The plan: an emulator watermark (the lowest stack pointer
per task while project A plays, meter on against off: the difference must be 20 bytes at most, and the smallest
headroom must stay over 64), which needs a per-task low-water count in the emulator; until then the unit's own test
with the meter on for 10 minutes on a busy project is the check.

**The wrappers' own cost in a cache-lock A/B.** The meter reads the whole wrapped interrupt, its own 30 instructions
and two data lines included, and those lines are refilled each block like the rest of the interrupt's code. With
part of the instruction cache locked (notes on the cache-lock test) the wrappers compete for the unlocked part only:
their own miss cost can then differ between the two sides by up to the cost of refilling their lines (two to three
I-lines and two D-lines a block, a fraction of a us), so the A/B's difference has that much uncertainty on top of the
interrupt's own. To keep it out: run `lm_emu.py cost` on both builds (it measures the wrapper's own instructions and
us a block against a meter-off twin) and subtract each side's own on-cost, or, on the unit, put the wrappers'
lines in the locked part too (a placement for the lock build to decide).

## icl: the I-cache half lock (compiled into every build of this mod, release builds too; off after every boot, switched only by the host command; the table exists for OS 1.74 only; tested in the emulator, not yet on a unit)

**What it is for.** An A/B on the unit with the load meter (`lm`): the same project, the instruction cache's ways 0
and 1 locked with 256 lines of the audio interrupt's stock code, against the cache as stock leaves it. The model says
-40 .. -45 us a block on a busy project. Off after every boot; the host switches it (5A 01 64); nothing is stored.

**The table** is a per-OS list of stock addresses in the OS map, `re/os/1.74.toml [icache_lock]` (256 lines, 2 in each
of the 128 sets of the 8 KB cache; no core or mod line, so no build moves it). `tools/icl_table.py` checks it
(16-aligned, inside the MAIN OS, at most 2 a set, no line over code written at run time: page_info's entry) and the
build writes it into `build/icl_table.inc` (`icl_os`, `icl_n`, the lines), which this mod's assembly includes. An OS
without a table (1.73) gets `icl_n` 0 and the lock is refused. No image address is written in rui.c for it.
A second table, `[icache_lock] lines1`, gets the same checks and its own include, `build/icl_table1.inc` (`icl_n1`, the
lines; `icl_n1` 0 on an OS without one): see "Two tables" below.

**The routine** `icl_apply` (rui.c; 40 bytes from a 16-aligned start, 3 lines; `d1` = on, `a1` = a table's block,
`icl_cv` or `icl_cv1`):

| step | instruction | why |
|---|---|---|
| mask | `move.w %sr,%d0; move.w #0x2700,%sr` | SR alone: no INTC or module mask register is written (errata SECF180's window is never opened). Level 7 is not held off (none in the emulator) |
| `icl_w1` | `movec %a0,%cacr` with 0xA40CE100, `nop` | stock's 0xA50CE100 without DCINVA (dirty data is never dropped): IHLCK clear, ICINVA, BCINVA. The first write always clears the lock, so INTOUCH can fill ways 0 and 1 again |
| `icl_it` | `intouch (%a0)` (0xF428) for each line of the block's table up to its 0 | each line fills the lowest invalid way of its set: ways 0 and 1 |
| `icl_w2` | `movec %a0,%cacr` with 0xA408E800, `nop` | stock's bits with IHLCK set, nothing invalidated |
| restore | `move.w %d0,%sr; rts` | |

Off is `icl_w1` alone: an invalidated, unlocked cache (the A/B's two sides both start from an invalidated cache).
`icl_cv` follows the code: 0xA40CE100, the table, 0, 0xA408E800; `icl_cv1` the same with table 1; `icl_info` the
tables' OS (74), table 0's lines (256) and table 1's lines (256; the third word, appended).
**Where it runs (option c):** ordinary cached memory (the area's .run in DDR). After the invalidate its own three
lines are fetched again and take way 0 of their sets; where the table has two lines in such a set the second goes to
way 2 and is simply not locked: at most 3 of 256 slots (the emulator test allows 4). SRAM (0 slots lost) needs the
boot loader to allow code fetches there, which is not known. **When:** only from the UI task, on the host's request;
never at boot (the boot-time CACR writers, stock's start-up, core's page-info guard and LFO 2's clone (`lf2_inv`, at
0026's first tick, "lf2"), are done long before; code written at boot has left the data cache), never from the audio interrupt. Masked about 70 us once per apply.

**The guard on everything else** (`tools/cacr_sites.py`, run by the build): CACR is write-only, so nobody on the
Rytm could see the lock switched off or emptied. Every MOVEC to CACR, INTOUCH and CPUSHL in the built image is
checked against an allow-list: stock's words by address (`re/os/OS.toml [cacr_sites]`), core's and ours by symbol
(`registry/cacr_sites.toml`: core's page-info guard, these three, the push check's three). A new one fails the build.

**The switch** (host command, as the meter's): host `F0 7D 52 54 5A 01 64 <cmd> [<table>] F7`, cmd 0 = off (`icl_w1`
alone), 1 = on (again: the lines loaded again; the optional table byte: 0 table 0, 1 table 1), 2 = the SRAM fetch
probe, 3 = the cache-push check (both below), 4 = the state only. The MIDI task's `qp_cmd` hands it to `icl_cmd`
(a function of its own, so the MIDI handler's code does not grow with the lock's rules), which only notes it
(`icl.cmd` = the command | the table << 8, then `icl.req++`); the UI task's next tick (`icl_tick`, after `lm_tick`) runs `icl_apply` with SR 0x2700 around it and its
two DTCN0 reads (so an interrupt due meanwhile runs after the second read, not inside the time), and answers
`2D 01 64 <ver 1> <nw 14>` + 14 words of 5 x 7 bits, MSB first: seq, caps (bit 0 the lock; 1 the SRAM probe; 2 the
cache-push check; 3 table 1, the table byte), state (0 off, 1 on with table 0, 2 on with table 1), applies, offs, the
tables' OS (74) and the lines of the table locked (256), the command (| the table byte << 8), its result (0), the
apply's masked time (DTCN0 counts, 132 MHz), three probe words and the push check's (0: not run). Refused with the host
command's `2D 01 10 64 1`, nothing changed: any other command, a wrong length, 0 .. 3 on an OS without a table (4 is
always answered, with caps 0 there: the probe's SRAM run being free is known for 1.74 only), a table byte after any
command but 1, a table other than 0 and 1, or table 1 on an OS without one. 64, not 61: the host already reads `2D 01 61` as the older meter's gate counts. The hello's caps are
unchanged (caps2 keeps its last free bit); a host learns the lock from the answer to 4 or from a refusal.
**The SRAM fetch probe** (cmd 2; rui.c `icl_probe`; the first step before any code is placed in the SRAM): can the CPU fetch code from
the internal SRAM (RAMBAR, set by the boot loader, cannot be read back)? From the UI task with SR 0x2700: the 64
bytes at 0x80002b00 and 24 exception vectors (2 3 4 8 10 11 14, TRAP #0..15 = 32..47, 61 unsupported instruction; RAM
table at 0x40000000) saved; `icl_lp` (64 bytes, position independent: `move.l %d1,%d0`, 26 `tpf`, `subq`, `bne.w`,
`tpf`, `rts`) copied there and **read back as data first** (a difference: result 2, no jump); SP and the phase noted
(`iclp[0]`, `iclp[2]`), then the vectors pointed at `icl_prec`; the loop run 64 rounds from DDR and from the SRAM,
each timed with DTCN0; vectors, bytes and SR put back (vector 32 is the meter's wrapper while the meter is on: what was
there goes back). Not hooked: trace (9; SR's T bit is clear in the UI task), spurious (24) and the interrupt vectors
(SR 0x2700 holds levels 1..6 off), level 7. `iclp` (48 words, 16-aligned): [0] SP, [1] SR, [2] phase, [3] the frame's
first word, [4] its PC, [5] / [6] the two counts, [7..30] the vectors, [32..47] the SRAM's bytes. `icl_prec` (a fault in either run) notes
the frame's vector, takes SP back to its value before the jump and ends the same way with 3 (DDR run) or 4 (SRAM run:
"no"). The answer's res = the result, p_res = result | vector << 8, p_sram / p_ddr = the counts (fast and equal =
fetches served by the SRAM). Not covered: a masked fetch that reads something else instead of faulting (the manual
routes a masked SRAM access to the system bus, where nothing decodes 0x80000000: an access error, the case handled).
Emulator: `icl probe` (with `DTEMU_SRAM_NOFETCH=1` the fetch faults; `--watch 80002b00:40`: only the probe writes; a
TRAP #0 poked into the loop lands in the stub: 3, vector 32).
**The cache-push check** (cmd 3; rui.c `icl_spa`): does CPUSHL name a line by set and way (as core-ar2's pushes count
it) or by its address (CACR[SPA], set in stock's value: the manual's "search by physical address")? Only with the lock
off (with it on: 0x20000, not run, since the check invalidates the instruction cache), from the UI task with SR
0x2700: `iclp[16..19]` (16 bytes, a line of its own in cached DDR; `iclp` is 16-aligned; part of the probe's saved
vectors otherwise) gets `moveq #1,%d0; rts`, pushed both ways, the
instruction cache invalidated (`icl_si`, CACR 0xA40CE100 as `icl_w1`), called once; then A: `moveq #2` written (dirty
in the data cache), pushed by set and way (`icl_sw`: the set from bits 12..4, all 4 ways, as core_page_info_guard),
invalidated, called; then B: `moveq #3`, pushed by its address (`icl_sa`), invalidated, called. res = spa = A | B << 8
| 0x10000: A 2 = the set-and-way push reached memory (1: it did nothing), B 3 = the address push did. **Read it from
A**: B runs after A, so once A has put 2 in memory B reads 2 or 3 under either reading (a set-and-way CPUSHL takes B's
address as way 0 of the same set: 3 when the line sits in way 0, 2 otherwise). So A 2 (0x10302 or 0x10202) = by set
and way; A 1 and B 3 (0x10301) = by address; A 1 and B 1 = neither push reached memory; anything else is not a result
the check makes. A line that never stays dirty in the data cache (write-through) also gives A 2; the emulator without
its cache model is that case (0x10302). The Pi's `icl=spa` asks it and prints "push by set and way / by address /
neither / unexpected". Emulator: `icl spa` (no cache model 0x10302; the 8 KB model by set and way 0x10302 or 0x10202;
`DTEMU_CPUSHL_SPA=1` 0x10301). core_page_info_guard now pushes
both ways (each line by set and way and by its address), so it is right under either answer (`sfu coreguard` with and
without `DTEMU_CPUSHL_SPA=1`).
**The meter** says it: `lm_close`'s flags 128 (the lock on at the window's end) and 256 (an apply or an off ran in the
window, or a probe or a push check: its masked time is in that window's numbers, so the host books it in no
summary), 512 in every window when this firmware has the lock for the OS (a table): a host learns from the meter
that it may ask 5A 01 64, so a host never sends it to a Rytm that would refuse it; and 1024 with 128 when the lock on
at the window's end holds table 1 (state 2), so each window says which table its numbers were taken with.

**Two tables, switched at run time** (one flash can compare them on the unit). Table 0 (`lines`) is the profile of
stopped and playing busy projects: per set the pair of lines that leaves the fewest refills of the audio interrupt.
Table 1 (`lines1`) is the same pick with a refill of the line right after the one before counted at half the weight
of a refill after a jump, so it favours the lines entered by a jump. Which one is better on the unit depends on what a
sequential refill costs there against a refill after a jump, which the emulator charges alike (the unit's apply time
and its lock gain suggest sequential refills are cheaper); the model gives the two within a few us of each other. The
host picks: `5A 01 64 1 1` locks table 1, `5A 01 64 1` and `5A 01 64 1 0` table 0.
- **An old host** sends no table byte, so it gets table 0, exactly as before: the same CACR writes, the same lines,
  the same answer (80 bytes, version 1, 14 words: the released host's decoder takes exactly that, so no word is
  added); it never sees state 2. The one word that changes is caps: 15 instead of 7, in every answer, to every host
  (bit 3, the second table, is how a host learns that the switch exists before it sends a table byte). That is safe
  for the released host: its console prints the word as a number, and its web page tests bits 0, 1 and 2 one by one
  (the switch, the probe and the push check buttons), so a set bit 3 changes nothing there. A new host on a Rytm without
  the second table gets the refusal, and caps without bit 3 tells it beforehand.
- **Switching while locked** (table 0 -> 1 or back) is the same routine again: its first CACR write clears IHLCK and
  invalidates every way, then INTOUCH fills ways 0 and 1 with the new table and the second write locks them. So a
  switch always passes through a clean off, inside one masked apply, and never leaves lines of both tables (emulator:
  the locked ways hold the new table's lines exactly, and the first table's 256 are all dropped).
- **One answer a UI tick:** the MIDI task only notes the latest command (`icl.cmd`, `icl.req++`); the UI tick runs that
  one and answers once. Two commands inside one tick (50 ms) fold into one: only the second runs, and its answer's
  cmd word says which (e.g. `1 1` then `1 0`: table 0 locked, one answer with cmd 1). A host or an A/B script sends
  one command, waits for its answer (or the refusal) and only then sends the next; to switch tables it sends the new
  table's `1 <t>` alone and reads state 1 / 2 from the answer.
- **Nothing new in the cache control:** the same three instructions (`icl_w1`, `icl_it`, `icl_w2`), now taking the
  table's block in `a1` instead of loading `icl_cv` itself; the guard's lists are unchanged.
- **Cost:** 1036 bytes of table and block in the area's DDR (.run), about 180 bytes of code; the bundle's DDR spare
  goes from 4633128 to 4631896 bytes. No fixed code cave is touched.

Addresses (OS 1.74, the dev variant of this tree; the area moves with every build): `icl_apply` 0x47b62f40, `icl_w1`
0x47b62f48, `icl_it` 0x47b62f58, `icl_w2` 0x47b62f5e, `icl_cv` 0x47b62f68, `icl_cv1` 0x47b63374, `icl_info` 0x47b63780,
`icl_lp` 0x47b63790, `icl_probe` 0x47b63830, `icl_prec` 0x47b63938, `icl_spa` 0x47b6395c, `icl_si` 0x47b639dc,
`icl_cmd` 0x47b655de, `iclp` 0x47b88ca0.

Tests: `tools/test_icl_guard.py` (both tables' checks and includes, the cache-control guard), `tools/emu/icl_emu.py`
(routine, answer, refuse, meter, notable, empty, spills, window, values, cachectl, probe, spa, stale, null, gap,
slotread (both tables), and for the second table tables, table1, switch, tabrefuse (with an off after a refused
switch), oldhost, meter1, held1, state2 (the probe and the push check while table 1 is locked); named: staleup,
staledown (`ICL_STALE_TABLE=1` for table 1), f8, cost, tabcost, oldref (the old form's answers word by word against
the build before the second table); `tools/emu/sw_emu.py` costlock and costlock1 (table 1); under `DTEMU_CACHE=1 DTEMU_CACHE_KB=8` where the cache matters, the timing emulator with the lock in its tags
for gap, f8, cost and tabcost). The host side: firmware core/mod/rytm_icl.h (console `icl`, `icl=on|off|state|probe|spa`; the
web page's Settings > Rytm load asks the state only after the meter's windows carry 512, and shows the switch when
the Rytm answers with caps bit 0, the probe and push check with bits 1 and 2).

## sw: the slot read (`slot info`, `slot pull`) and the hello's room (sample offload, its first Rytm step; emulator only)

The Sidecar's sample store copies the Rytm's samples from sample RAM (no +Drive access): it asks which slots hold
what, then pulls what its library lacks. This build gives it the two read-only ops and grows the hello for the
capability bits the later steps need. Nothing else changes: no sample is played, muted or written, nothing in the audio
interrupt. The table of every hello bit and op number in use is `docs/HELLO-OPS.md`.

**The hello's room.** `35 01 <up hi> <up lo> <caps> <caps2> <layout> <caps3>` (13 bytes, was 11). Every host since 1023
reads caps from three data bytes and caps2 from four and ignores the rest (the Sidecar's core/ui/remote.cpp `n >= 3`,
`n >= 4`; its sim/protocol.py `len(b) >= 3`), so the hello grows by appending. `<layout>` 2 says caps3 follows (a
4-data-byte hello is layout 1); a later layout appends after caps3. caps 127 and caps2 63 are unchanged; caps2 bit 6
stays free (both the LFO pages and a planned trig report have asked for it: one takes it, the other caps3). caps3 bit
0 (1): this build answers `slot info` / `slot pull`. The beacon and the re-hello send the same bytes (`hello_bytes`,
`HELLO_N`).

**The wire** (the host's core/mod/rytm_slotwire.h: its `*2` functions, `enc_info_rep2` / `enc_pull_rep2` /
`dec_reply2`, are this layout byte for byte; its older 16-byte-slot replies are the host store's provisional wire until
the store moves onto these):

| dir | message | meaning |
|---|---|---|
| host -> Rytm | `5A 01 66 <id> <first 1..127> <count 1..16> [<reserved>]` | slot info, in any transport state |
| | `5A 01 67 <id> <slot> <offset 5> <frames lo7 hi7>` | slot pull, 1..256 frames, stopped only |
| Rytm -> host | `2D 01 66 0 <id> <first> <count> <gen 5> <flags> {<frames 5> <fp 5> <hash 5> <size 5>} x count` | info, 20 bytes a slot |
| | `2D 01 67 0 <id> <slot> <offset 5> <frames 2> <crc 5> <gen 5> <flags> <packed>` | a chunk: the samples, 16-bit little-endian, 7-bit packed |
| | `2D 01 66 <st> <id>`, `2D 01 67 <st> <id> <slot>` | refused: 1 playing or paused (pull), 2 no such slot, 3 range, 4 busy (info: the slots changed while it was read) |

5-byte fields are 32 bits, 7 bits a byte, low first. `id` (0..127) is the request's, echoed: the host takes only the
answer to the request it waits for. `frames` is the sample table's length; 0 for an empty slot (its entry is a copy of
entry 0, the OFF sample's, as the base project's are) or for an entry outside the DDR (an odd pointer, or one that
would read past 0x50000000: refused, counted `sw.bad`). `fp`: CRC-32 (zlib's) of the little-endian image's first
4 KB, last 4 KB and 64 windows of 64 bytes at `(bytes - 64) * k / 63` (a short sample: the edges and windows are the
whole of it, as the host computes), over the audio data only: the table's pointer is the first sample and its length
the file's frames, the stored file's 64-byte header and 16-byte tail are not in RAM (`sw_emu.py wav`: real files loaded
by the stock browser). `hash`, `size`: the slot's stock row `{inode, hash, size, inode}` (`SW_ROW`), the +Drive file's
own lookup3 hash and its size in bytes (64 + the PCM + 16), which change on a middle edit but are not checked at load:
a cheap change check, never the identity. The full CRC is computed on the host over the pulled bytes (the host's
decision), so the answer has no full CRC or ready field (an earlier layout's 6 bytes a slot are gone) and the stock row is
always there. `gen`, the load generation: `sw_gen` takes a signature of every slot's table pointer and length and its
row's hash and size (127 x 4 words in slot order, each mixed in by a multiply by 0x9e3779b1 and a shift right by 16, so
a word's place counts: contents swapped between any two slots, 8 or 16 apart too, or reordered move it; the first
cut's rotate-xor came back to the same value every 8 slots, `sw_emu.py swap`) when a request is taken, when an
info's slots are all read and after a pull is read (twice an info, at most twice a UI tick; about 4700 instructions a
call, 37 a slot in its loop, the rotate-xor's 30, measured with the audio interrupts in it at 336 us a call on the idle
base and 633 us on project A stopped, the longest 1.3 ms), and moves `gen` when it differs from the last one taken (a
load, a recording assigned, a project change; no loader hook). An info's closing signature and its answer come at a
tick that read no sample RAM (the tick after its last piece, while stopped), so the 2 ms of reading, the signature and
the send never fall in one tick. Not taken on an info's ticks between: a change on any of them is still there at its
end (gen counts up, never back), so the info is refused 4 all the same; only a change undone before then goes unseen
(`sw_emu.py gen`: an info under way across a load, refused 4). A slot read in between can then carry its passing state
with an unchanged gen. A host that compares the closing info (frames, stock hash, size, fingerprint) drops such a read;
a consumer that trusts a single info does not, so every consumer must do the closing comparison. The host keeps a read (an info and the pulls after it) only while every answer carries the
same gen. `flags`: bit 0 busy, such a change seen in the last `SW_SETTLE` ticks (0.5 s: ask again later); bit 1 (info)
no fingerprint read: the transport ran during the info, every `fp` is 0 (frames and the stock rows are read as
stopped); bits 2..6 reserved (0). An info whose slots changed while it ran (gen moved since it began) is refused 4
(busy) instead of mixing old and new slots. `crc` of a chunk: CRC-32 of its unpacked bytes. Packing: each group of up
to 7 bytes as their low 7 bits, then one byte of their top bits (bit j = byte j's), the host's `pack7` (not 38's
order). The longest answer is a pull's, 28 + 586 + 1 = 615 bytes (`SW_MSG`, `SW_PULLHEAD`; asserted at build time
with the info's 17 + 16 x 20 + 1 = 338). The writers place every field by the named offsets (`SW_HEAD` 9, a pull's
`SW_PULL_CRC` 17 and `SW_PULL_GEN` 22, `SW_PULLHEAD` 28, the info's `SW_INFOHEAD` 17), and `_Static_assert`s chain them
to each other and to the wire's widths, so a field added to one answer without its offsets fails the build.

A malformed request (another length) is refused the old way, `2D 01 10 66 1` / `2D 01 10 67 1`, which is also what an
older build answers to either op: the host sends them only to a hello with caps3 bit 0.

**A slot replaced while it is read** (`sw_emu.py replace`). What the test shows: the stock loader wrote file 4 over
file 3 in slot 3 into the slot's own memory (the same pointer, 0x4b953570, before and after), so a pull could in
principle read new bytes before the table says so. The test pulls slot 3 at three offsets a UI tick and a bit apart all
through such a load, with no window left out, and the two files differ at each of those offsets: 36 answers carried the
old bytes with gen 1, then 77 the new bytes with gen 2 (the first busy), none mixed, none refused. What is inferred, not
shown: `--watch` on the slot's entry saw two writes a load (0x4132a6a0, the OFF sample's, at 0x4011c08c, then the new
pointer at 0x4011bfc0), and the copy is done at 0x40098bdc; those were separate runs (dtboot keeps one watch), so the
order "entry to the OFF sample, copy, new entry" is inferred, and so is "a pull during the copy is refused 2". No pull
landed inside the copy (none was refused); whether the copy is shorter than a UI tick, or runs in the task that serves
pulls, is not known. What is unknown: which task runs the copy, and whether on the unit (another card and DDR timing; a 288 KB file) the copy spans UI ticks,
in which case a pull there could meet half-new bytes with the old gen. Busy means only "the slots changed in the last
0.5 s", not "a load or a recording is running": nothing tells the Rytm a copy is under way before the table changes.

**Bytes rewritten in place** (`sw_emu.py rewrite`, test pokes between a read's pulls, the same pointer and length). The
signature covers the table and the rows, not sample RAM: the pulls after the rewrite carry the new bytes with the same
gen, not busy, and the closing info has the same frames, stock hash and size. Its `fp` differs only when the rewritten
bytes lie in what the fingerprint reads (the edges and the 64 windows): 64 bytes in the first 4 KB moved it; 64 bytes
between two windows left the closing info equal to the opening one in every field, so the slot read does not see that
change at all. Nothing on this wire covers it: the Pi's full CRC over the pulled bytes (computed on the host) names what was pulled, it does not detect a change during the read. The host's rules close what the wire
can show and no more: end every read with a closing info of the slot (after the last pull) and keep it only with the
read's gen, not busy, and the same frames, stock hash, size and fingerprint (when both infos have one); treat a pull
during a replace as untrusted; drop every read at a hello from the Rytm (gen restarts at 1 on every boot); an info with
flags bit 1 has no fingerprint, never one of 0 (core/mod/rytm_slotwire.h `ReadGuard`).

**How it runs.** The MIDI task keeps the request (`sw_cmd`: the bytes, then the count that publishes them). The UI task
(`sw_tick`, every tick after `lm_tick`) takes the newest one (a newer request replaces one not answered yet,
`sw.drops`), refuses a pull while the transport runs (`SQ_PLAY != 0`: playing or paused), and answers. While the
transport runs an info reads no sample RAM: every slot's length and stock row in one tick, no fingerprint (flags bit
1); PLAY in the middle of an info ends its reading the same way. A pull is built in
one tick (512 bytes read, packed and CRC'd as they are read). An info reads sample RAM for at most `SW_TIME` (2 ms of
wall time, TIMER from sw_tick's start) a tick, in pieces of 64 bytes (a slot's fingerprint is 192 of them, about
12 KB; the piece and the CRC register, `sw.k` / `sw.c`, carry over to the next tick), at least one piece a tick. The stock loader's pointers are the sample memory's uncached alias
(0x4b......, `sw_emu.py wav`): each bus read there costs about 38 cycles, so the CRC reads a longword a bus read
(an aligned big-endian longword `b0 b1 b2 b3` is image bytes `b1 b0 b3 b2`), bytes only at a piece's ends, and the CRC
is a byte table (1 KB). Measured (`sw_emu.py cost`, timing emulator, 8 infos of 16 long slots): sw_tick's longest call
was 36.6 ms on the idle base and 95 ms on project A stopped with an earlier version's 48 KB a tick byte by byte; 4.0 / 12.0
ms with 12 KB a tick read by longwords; 2.5 / 2.6 ms with the 2 ms bound (an audio block can land after the last
check). The scan is slower on a busy project: about 3 KB a tick on project A stopped (one long slot in 4 ticks), 8 KB
on the idle base. An answer that waits for the port (the whole message must fit the sender's ring: `sw_send`, as `lm_send`) is resent at the next
tick (`sw.busy`; `sw.tbusy`, for the tests, makes the next sends find no room), or, a pull, refused if PLAY came
meanwhile. No host (the port down, no hello yet, quiet) forgets the request and any
answer.

**Rate.** One chunk an answer, one request out at a time on the host's side, one answer a UI tick: at most 20 chunks
(10 KB) a second. The design wants the unit's pull rate measured before the web drop is decided (`< ~50 KB/s`); this
wire caps it at 10 KB/s by construction. Raising it is a wire change on both sides (a pull of several chunks
answered in one tick while the ring has room, or several requests in flight): an open point.

**State.** One struct, `sw`, defined last in rui.c (its offsets for the tests: req 0, op 24, pend 48, infos 52, pulls
56, nacks 60, playing 64, sent 68, busy 72, drops 76, bad 80, bytes 84, msg 344, then the fields added after the first
cut at its end: k 960, c 964, sig 968, gen 972, chg 976, seeded 980, gen0 984, busyn 988, tbusy 992; a
`_Static_assert` keeps the ones the tests peek), 996 bytes of .bss with the answer's buffer.
Addresses: the sample table `SW_TAB` 0x41329e70 and the rows `SW_ROW` 0x41940cd0, DDR, the same on 1.73 and 1.74, each a
`[[data]]` guard in re/os (`smp_table`, `smp_rows`: the sample player's and the loader's `lea`).

**Left out on purpose.** The sliced full-CRC pass (dropped: the host computes the full CRC), the `slot changed` event
(`2D 68`, reserved, not built: the host polls `slot info`, answered while playing, and `gen` carries the change), the
UP + SMPL key.

**Tests** (`tools/emu/sw_emu.py`, suite `sw`): `hello` (13 bytes, caps / caps2 as before, layout 2, caps3 bit 0, the
re-hello the same; fails on the previous build: 11 bytes), `oldhost` (the Sidecar's engine core as the host takes the
hello: counted, splash sent, no bad message), `info`, `pull`, `id`, `playing` (info answered without fingerprints while
playing or paused, pull refused), `gen` (a file loaded by the stock browser moves gen and says busy; an info across it
refused 4), `replace` (pulls of a slot while the stock browser loads another file over it: all old or all new bytes,
new bytes only with the new gen; no pull landed inside the copy), `rewrite` (sample bytes rewritten in place: the same
gen, the closing fp moves only for bytes the fingerprint reads), `swap` (slots' contents swapped 8 and 16 apart and reordered move gen), `ring` (an answer waits while the sender has no room; pulls among stock dumps leave them whole), `drop` (a
long info cut by a host brown-out is forgotten), `wav` (real files loaded by the stock browser: the memory is the stored file's PCM from the pointer on, frames,
fingerprint and pulls over that PCM only), and `cost` (named; the timing emulator: the audio interrupt's instructions
a call the same with pulls served through the window and with 8 infos of 16 long slots, within 10 either way of about
47000 and with as many calls, sw_tick's longest call with the infos at most 4 ms, sw_sig's at most 1.5 ms and at most twice an info, and with
`SW_REF` the same as the previous build's; the figures go to build/suites/sw-cost-TAG.log. Without a timing emulator
that has the function probe it prints `SKIP: cost: not run ...`, ends "SKIPPED (not run): cost" and exits 2, never
ALL PASS).

## fxo: the FX report (FX OFFLOAD, first step; emulator only)

While FX OFFLOAD is on, the Rytm tells the host, from its UI task, the words its own send FX read: the FX track's delay
and reverb words, the FX level, each voice track's DEL / REV / PAN and the tempo. A host can then run the delay and the
reverb itself. This step only reports: the Rytm's effects run as before, nothing in the audio interrupt changed (no patch
site, no detour, no instruction), and nothing is sent while the mode is off. The wire (5A 01 6D, 2D 01 6D, 2D 01 6E, the
hello's caps3 bit 3) is in docs/HELLO-OPS.md "The FX report (6D / 6E)"; the code is the last block of rui.c (`fxo`).

**What the stock FX read** (measured in the emulator on 1.74; the addresses of the stage's loads are 1.74's). The stage's
loads, all 16-bit words of the effective-word array (the one pm calls PMO_EFF: word w of track t at
0x8000f7a8 + 84 t + 2 w, track 12 the FX track):

| word | address | what | read at |
|---|---|---|---|
| 9 TIM | 0x8000fbaa | delay time: `((w + 256) x 48000 >> 10) x 900 / SQ_TEMPO` frames (the whole word, fine bits included) | 0x4010e58c |
| 10..16 X WID FDB DHPF DLPF DREV DVOL | 0x8000fbac .. 0x8000fbb8 | delay parameters | the stage |
| 17 DOV, 18 DROUTE | 0x8000fbba, 0x8000fbbc | overdrive; the return's PRE / POST (the high byte tested: PRE when 0) | the stage; 0x4010e90c |
| 19..24 PRE RDEC RFRQ GAI RHPF RLPF | 0x8000fbbe .. 0x8000fbc8 | reverb parameters | the stage |
| 25 RVOL, 26 RROUTE | 0x8000fbca, 0x8000fbcc | reverb return level; PRE / POST | 0x4010e956; 0x4010e962 |
| the FX level (LEV) | 0x8000f7a4 | the FX track's level, effective-word index 24: the return gain multiplies DVOL / RVOL by it | 0x4010e924 |
| tempo | SQ_TEMPO, 0x40287c9c (1.73) / 0x40287ffc (1.74) | the delay's divisor: the stage reads it itself | 0x4010e5ac |

Probes (emulator, 1.74 base): the array is rebuilt every audio block from the
trig array (0x8000e5b0 + 84 t + 2 w): a poke of an array word at idle is back to the trig array's value within 10 ms,
a poke of the trig array shows in the array (what the `fields` test uses); the FX level word is rebuilt from
0x8000e5ac (the kit copy is the 16-bit word at the kit header's +0x28 like the other parameters: the UI changes its high byte, 0x4125590b for k = 0, and
the low byte, +41, goes into the array's word as it is; the report masks it as the others) A pattern on another kit, and the KIT menu's LOAD KIT (not RELOAD KIT, which moves the live kit, the trig array and the array
together), leave the array (and the trig array) on the old kit's words until the FX track's first trig (PLAY); a CC or knob turn
after the load moves its own word in the array and in the live kit and leaves the other array words stale. The live kit has
the new kit's words at once (a CC reaches it at once, a knob turn up to a second later, by the bank's drain).
0026's pm override on FX words 9 / 16 and a voice track's word 40 shows in the array (and not in the kit),
and fades back when it ends. A p-lock on an FX word shows at the step: FX lock type t on track 12 is word 9 + t for
t = 0..28 (TIM is type 0), the base value returns at the next unlocked step. DIN CCs on the FX channel set the words
(X, DROUTE, RROUTE as value << 8), the knob's turns glide (the array shows the smoother: a few audio blocks). A
tempo change (TEMPO + UP: +12 in 1/120 BPM a press) and a pattern's own tempo both land in SQ_TEMPO.
DEL / REV / PAN of a voice track are words 40 / 41 / 38 of its array slice (CC 82 / 83 / 10).

**Stopped: the live kit (the source of the words).** With `SQ_PLAY` 0 `fxo_run` reads the words from the live kit instead of the
array, so a kit load or a pattern switch to another kit shows in the next report, before PLAY, and a CC or knob turn still
shows at once. Addresses (1.73's, as everywhere in rui.c; the port makes them 1.74's): `FXO_LIVE` 0x412558e3, live kit k at
+ 2531 k (k = `ACTIVE_KIT & 127`); the FX track's word w at + 1866 + 2 w (`FXO_LK_FX`); the FX level word at + 40
(`FXO_LK_LEV`, a 16-bit word like the others; the stage's level 0x8000f7a4 is rebuilt from it, so the report reads both bytes and equals the array after PLAY [tested with a non-zero byte at + 41]); a voice track t's word w
at + 62 + 152 t + 2 w (DEL 40, REV 41, PAN 38) [measured: with the base project, the array's words equal these for every
track]. The words are 16-bit big-endian at odd addresses, read as two bytes (`fxo_kw`). Playing or paused (`SQ_PLAY` not 0) it
reads the array as before, so the report is what the stage hears. A CC reaches the live kit at once [measured, a reverb and a
delay CC after a LOAD KIT, stopped]; a knob turn reaches it by the bank's drain, about half a second to 1.3 s while the knob moves
(a fast change, as a CC every tick, is coalesced there: not 20 reports a second stopped; the `rate` test plays). Stopped, the
report adds the live offsets to the kit's value (below, "Stopped offsets"); before it was the kit's own value. At PLAY the source
changes to the array: with the FX track trigging on the first step (the usual) the array takes the new kit's words in that
step and the first report after PLAY already holds them [measured: the `kit` and `kitload` tests]; with no trig on the FX
track's first step the array keeps the old kit's words until its first trig and the report steps to them, as the stage does
(no rule of 0025's `trig_kit_copied` here). A source change is a change of words: the next tick sends a report. RELOAD KIT
moves the live kit, the trig array and the array together, so both sources agree.

**The code.** `fxo_cmd` (MIDI task, `noinline`: its own function, so the dispatch line in `qp_cmd` is all `rui_sysex` gains;
`rui_sysex`'s code still moves, which is why the cache guard's one operand count follows its branch displacements; the
dispatch line is before icl's) keeps a well-formed request (two bytes: the mode 0 / 1 / 4) in `fxo.cmd` and moves `fxo.req`;
anything else falls to the common refusal (`2D 01 10 6D 01`). `fxo_tick` (UI task, after `sw_tick` in `rui_tick`, `noinline`)
takes it: the mode is written there only. A 4 is answered at any time; 0 / 1 only while `SQ_PLAY` is 0 (playing or paused:
`2D 01 10 6D 02`, counted, the mode unchanged; with the FX gate the rule of "fxg": 0 at any time). The answers go out through `lm_send` (ceiling 4091 as the other
answers), the report through `fxo_send`: the same tests with the lowest ceiling, `TX_LEVEL + 124 <= 2264`, so a stock dump
or a long answer in the ring makes it wait. A report that cannot go is counted (`deferred`) and forgotten: the next tick builds
a fresh one from the live words, nothing is queued, the sequence moves only for one sent. A tick builds nothing while the
port is down, before the first hello is out, while a hello waits for room in the ring (`st.pend_hello`), or while quiet. A request
that arrives while no host is there (port down, no first hello out, quiet) is dropped (`seen` moves, `owe` clears); one that
arrives while only a re-hello is pending (a stock dump holds the ring) is kept and answered behind the hello. Requests in one
UI tick, behind an owed answer or behind a pending re-hello fold: the latest switch (0 / 1 / 2) among them is applied and one
answer follows; a 4 among them cancels no switch (`fxo_cmd` keeps a switch's mode and its own count in one word, `cmd`, and a
4 moves only `req`). The answer is built when it leaves, from the mode and gate then, through the one ring, so answers leave
in the order they are built. A host sends one command and waits for its answer (HELLO-OPS says so; the Pi's console sends
one at a time). The first report after an ON, a hello
or a quiet wake is a full one (the shadow is invalid). The shadow (55 words, flags, tempo) decides "changed"; with nothing
changed a report goes out every 20 ticks. Cost of a tick with nothing to do: a few compares; with the mode on 55 loads and
compares and, when it sends, a 124-byte build and one `MIDI_SEND`. The quiet clear is `rui_quiet == 1`: that value is 1 only
after QUIET_TICKS with no host message on this link since the port came up (`q_host` stays set once a host spoke, until the
port drops); it reads 2 while the port is down, so a port drop keeps the mode. A host that spoke and then died with the port
still up (its process ends, the cable stays in) is therefore not detected: the mode stays on and the Rytm keeps reporting, at
least once a second, until the port drops or the unit is powered off (with the FX gate, mode 1 clears itself: "fxg", the
self-clear). A
project load keeps it too (it is RAM, off after every boot).

**State.** One struct, `fxo` (offsets for the tests: req 0, cmd 4 (the latest switch: its count << 8 | its mode), seen 8,
mode 12, owe 16, hellos 20, ons 24,
offs 28, refused 32, qclears 36, sent 40, deferred 44, seq 48, last 52, tbusy 56 (tests: the next this many report sends find
no room), valid 60, flags 64, tempo 68, sh 72 (55 words), msg 182 (124 bytes), then fxo_tick's own time: t_sum 308,
t_max 312, t_calls 316, t_all 320, t_maxall 324 (TIMER counts, the 132 MHz bus clock; the calls no audio block ran inside,
as `ui_account` keeps the UI entries'), then cseen 328 (cmd's count as last taken); a `_Static_assert` keeps them), 332
bytes of .bss.

**Tests** (`tools/emu/fxo_emu.py`, suite `fxo`): `caps`, `off`, `on`, `rate` (playing, a word changing every tick: 90 to 105 reports in
5 s), `fields` (playing: every word poked into the array's source and the live kit, read back from the array), `fieldsk` (stopped: every word poked into the live kit), `knob` (stopped: shown at once), `kit` (a pattern on another kit, stopped: the new words before PLAY and from PLAY on), `kitload` (the same for LOAD KIT), `tempo`, `lock`, `playing`, `bad`,
`drop` (a short and a long drop keep the mode), `quiet` (the real quiet clears it; the wake says so), `oldhost` (the
released host core takes the report as an unknown message), `ring` (a report with no room is deferred, not queued; stock
dumps whole; a slot pull on time), `ceil` (the ring's fill poked in a continued run: the report goes at the ceiling and is deferred, counted and
then sent one byte above it, and at 3000 bytes while another sender's message still goes), `pend` (an ON behind a stuck re-hello is kept and answered after it), `null` (the codec's 16 channels with the mode on equal those with it off: each history taken once with the mode off, each window run twice from its snapshot, as it is and with the mode switched on at its start, so a pad hit the UI task takes cannot land a block apart in the two histories), `nopatch`
(named, `FXO_BASE=<the build before the change>`: the patches and detours equal its, the main OS differs only in pointers into the
bundle) and `cost` (named: the audio interrupt's instructions a call with the mode off, on and on with a word changing every tick, and
fxo_tick's own time).

### Stopped offsets

Before this the stopped report was the live kit's word alone: a scene lock, a PERF macro, an LFO or a host's pm offset was
missing while stopped and appeared as a step at PLAY / STOP (E2E M2). Now `fxo_run`'s stopped branch reports, per word
(g its effective-word index: FX word w 530 + w, a voice track t's word w 26 + 42 t + w):

- a word under an engaged scene lock (`PMO_SCN_ON` non-zero and g among the 48 `PMO_SCN_G`): the effective word
  `PMO_EFF[g]` itself. Stage D replaces the word with the scene's value, so the kit's word is not in it; `kit_loaded`
  rebuilds the lock list for a new kit at once, so this is right between a kit change and the FX track's first trig too.
- any other word: the kit's word + d, d = `PMO_EFF[g]` - (`PMO_STATE[g]` >> 16): the effective word less the smoother's
  state (what stage A follows: the unmodulated base), i.e. the PERF, LFO and pm offsets the later stages added (the
  velocity / aftertouch / CONTROL IN routes add the same way by reading stage E/F; not probed, not tested). The pair is read
  as one block's: state, eff, state again; if the state moved between the two reads the word keeps its last report's value
  this tick (no loop; the next tick sends it; before a first report d is 0); `fxo_off` (noinline) does it. The report's
  building (`fxo_build`, everything after "the mode is on") is its own noinline function too, so fxo_tick's code and frame with the
  report off no longer depend on the report's code: with the stopped-offsets code inlined fxo_tick's prologue and its mode-off
  cost moved by under 1 TIMER count a call, and exact-equality emulator tests (rled `upamp`, the null base-rs windows of lm, icl,
  skips and fxg, bk `scale`) flipped on that alone (mode 0, nothing sent). Mode-off fxo_tick, mean TIMER counts a call (idle /
  TRK+AMP / playing, 600 M): x35b 15.9 / 16.2 / 16.1, x36a 16.5 / 16.6 / 16.5, x36d 17.2 / 17.2 / 17.2, x36f 15.2 / 15.2 / 15.2 (an audio block between the loads during a glide
  would give d one glide step of the wrong sign; `stopknob` checks every report is a value the kit held). |d| <= 1 is taken as 0 (eff = round(state): no flicker of the low bit). The state, not
  the trig array: after a knob turn or a CC the trig array jumps at once while the live kit follows up to about 100 ms
  later, so kit + eff - trig would move against the turn; the state glides with eff and has no such step.
- the FX level (g 24): the kit's word, as before (no scene, PERF, LFO or pm reaches it).
- then clamped to 0..0x7fff and masked `& 0x7ffe` as before (kit + d can pass 0x7fff: it reports 0x7ffe, not the word wrapped).

The scene mask is built once a call while stopped and a scene is engaged: the 48 g mapped onto the report's indices
(FX 539..556 -> 0..17, a voice track's DEL / REV / PAN -> 19 + 3 t + 0 / 1 / 2) in two words on the stack. Playing or
paused nothing changed (the effective words, as before). Wire bytes unchanged. The lock list is read without a lock: a scene engaged or a
list rebuilt (scene_set, kit_loaded) between the mask and the words can give one report built from the other rule; the
next tick corrects it.

Addresses (all SRAM, the same on 1.73 and 1.74; each is already a `[[data]]` entry of re/os/1.74.toml, checked at its OS
site, and already used by pm, so the stopped offsets add no new address, no patch site, no detour and no claim):

| name in rui.c | address | what | 1.74 data entry (site) |
|---|---|---|---|
| `PMO_EFF` | 0x8000f774 u16 [g] | the effective words (what the stages leave) | `pmo_eff` (0x40120cfa) |
| `PMO_STATE` | 0x8000ee84 u32 [g] | the smoother's state, value << 16 | `pmo_state` (0x40120d00) |
| `PMO_SCN_ON` | 0x8000fce8 u32 | a scene engaged: stage D writes its locks | `pmo_scene_on` (0x40120e9e) |
| `PMO_SCN_G` | 0x8000ecac u16 x 48 | the active scene's locks' g (25: none) | `pmo_scene_g` (0x40120ea8) |
| `FXO_LIVE` | 0x412558e3 + 2531 k | the live kit (as before) | (as before) |

Known limits (all only between a kit change and the FX track's first trig, while the trig array still holds the old kit):
a pm override / morph (it replaces or blends against the old base) is exact only once the track trigged; an offset that
saturated the old kit's word (old word + offset past 0 or 0x7fff) is not recovered (`stopclamp` pins one case: Vt 7000,
PERF +3200, Vk 1000 reports 1ffe); stage H reads the LFO settings from the old array, so the old kit's LFO modulates the
new kit's word (faithful to what the Rytm's own effects hear). An LFO on a reported word while stopped makes a report each
UI tick (up to 20 a second, 124 B each), deferred on a busy ring as always. Cost: three loads more per word, 48 list loads
when a scene is engaged: well under `UI_MEAN_US`.

Evidence: an emulator probe. Tests (`fxo_emu.py`): `stopscene` (locks on report indices 16, 17, 19, 35 and 54: the mask's ends and the three voice
words DEL, REV, PAN),
`stopperf`, `stoplfo`, `stopkit` (a pattern on another kit with a scene lock and a PERF route: before PLAY the value the
stage hears after PLAY), `stopknob` (never against the turn), `stopstop` (no step at STOP), `stopclamp`, `stoppm`; the
older `fieldsk`, `knob`, `kit`, `kitload` (no sources: offsets 0) unchanged.

## fxg: the FX gate (FX OFFLOAD stops the Rytm's own send FX; the wire is fixed, the code follows)

> **The old tail may sound once after the gate opens (accepted 2026-12-10).** The code has the flush and the self-clear
> the wire text describes (below; emulator-tested). It does not clear a tail frozen at the close: the flush runs the delay
> and the reverb on from their frozen line state, muted for 2 to 4 s, and what of the tail is still in a line after it is
> heard once. Measured in the emulator (`staletail`): a long reverb about -51 dBFS, a 0.5 s delay at feedback 50 about
> -47 dBFS, a 3 s delay about -31 dBFS, against 1 LSB with nothing ringing at the close. The gate opens only when the
> host's switch is turned off or its cable is unplugged (the self-clear), so this is accepted; `staletail` bounds it at
> those levels + 3 dB. A build with the gate on may go on a unit after the emulator rehearsal, the full suites and an
> explicit go. It is released only after the unit checks docs/HAZARDS.md names, and `release_check.py` fails a gate build
> without a sign-off for that image; `fxgate=0` leaves stock's operands. docs/HAZARDS.md has the entry.

With FX OFFLOAD in mode 1 the Rytm stops running its own delay and reverb, so a host can play its own in their place and
the audio interrupt saves the FX block's time. The wire is in docs/HELLO-OPS.md "The FX gate (caps3 bit 4)"; in short:

- caps3 bit 4 (16): the hello's caps3 is `1 | 8 | 16` = 25 only when the gate passed its boot self-check (the four call
  sites hold the gate's entry points); else `1 | 8` = 9 and the build behaves as the FX report alone.
- `5A 01 6D <mode>`: 0 off, 1 on (report, the Rytm's own send FX stopped), 2 report only (the FX keep running), 4 state.
  Only a close needs the transport stopped: 0 in any transport state, 2 in any when the mode is 1 (an opening) and
  stopped when it is 0, 1 only stopped (`2D 01 10 6D 02` otherwise, counted, the mode unchanged); a 0 with the mode 0
  (or a 2 with the mode 2) is taken and changes nothing. Without caps3 bit 4 a 2 is refused as
  malformed (`2D 01 10 6D 01`), exactly as the FX report alone refuses it, 1 is report only and 0 / 1 are taken only
  stopped (the FX report's rule): the answer's mode byte is only ever a mode the link's caps allow.
- `2D 01 6D <st 0> <mode> <gate> {<counter 3 x 7 bits>} x 12` (47 bytes) with caps3 bit 4, else the 29-byte answer
  (6 counters, gate 0). `gate`: 0 open, 1 closed, 2 flushing, the audio interrupt's state as the UI task last read it
  (within one UI tick of an accepted switch it shows 1 for a close or 2 for an opening; an opening reads 0 only once its
  flush has ended). Counters 7..12, appended after the FX report's six: closes,
  opens, flushes ended by settling, flushes ended by the cap, self-clears while the transport played, latch mismatches.
  Counter 4 (the FX report's "quiet clears") and counter 11 (named "quiet clears while the transport played" before) keep
  their bytes and places and are named self-clears: with the gate they count every clear the Rytm makes itself.
- `FXG_FLUSH_MIN` (3000 audio blocks, 2.0 s) is the one timing constant a host depends on: every opening (0 or 2 after 1,
  a self-clear) runs the Rytm's FX muted for at least that long, then until the delay's read position (0x8000e1c4)
  has held still for 16 blocks, at most 2 x `FXG_FLUSH_MIN` (4.0 s). A 1 during a flush closes at once. The wire does
  not promise that a tail frozen at the close stays unheard after the flush, and it does not: measured (`staletail`), a
  tail still in a line after the flush is heard once (accepted, above).
- The self-clear (the gate's own timer): in mode 1 the UI task counts the ticks since the host's last FX request (a
  well-formed `5A 01 6D`, 0 / 1 / 2 / 4, a refused one included; only those feed it, not the keepalive, screen frames or
  keys), in any port state; at `FXG_HOST_TICKS` (200 ticks, 10 s, the value of `QUIET_TICKS` under its own name) the mode
  clears to 0 and the gate opens with its flush, in any transport state, counted in 4 (and 11 when the transport played).
  With the port up and the hello out the Rytm then sends `2D 01 6D` unasked (mode 0, the gate as last read). Nothing is
  restored when the host comes back. Not counted in mode 0 or 2, nor on a build without the gate. The link's quiet
  (`QUIET_TICKS`) still clears any mode; in mode 1 the self-clear comes first, and both in one tick count once.
- A port drop alone changes nothing at once (the gate stays closed, the self-clear's count runs on); a project or kit
  load keeps mode and gate; power off opens it.

**For the gate's code (the tests depend on each of these):**
- The struct `fxg`: its offsets are `FXG` in `tools/emu/fxg_emu.py`, normative (rui.c's `_Static_assert` mirrors them):
  bytes `want`, `state`, `done`, `cleared`, `ok` (offsets 0..4), then 32-bit `flush` 8, `run` 12, `e1c4` 16, `still` 20
  and the six counters 24..44 in the wire's order. The UI task writes `ok` (once, the boot self-check), `want`, and `qplay` (self-clears while the
  transport played, counted where a clear sets the mode 0: the one counter the UI writes); the interrupt writes the
  rest. `run` is set to 0 at an opening, counts every flush block, and keeps its total after the flush has ended, until
  the next opening: the tests read a flush's length there (the wire has no length, only how a flush ended). `run`
  counts the blocks in which the FX block ran in state 2: a flush ended by the cap ends with `run` exactly
  2 x `FXG_FLUSH_MIN`, one ended by settling with at least `FXG_FLUSH_MIN`. The tests bracket `run` by the OS's block
  counter (one count an audio interrupt), +-1.
- `cleared` is 0 at a close and 1 once the closed path has zeroed both FX outputs.
- `want` is recomputed from the FX report's mode word in every UI tick (1 when `ok` and the mode is 1), a level, not an
  edge of the `6D` message: a mode that changes any other way (the quiet clear, a test's poke) moves the gate.
- Each wrapper's closed path ends with its own `move.l #0x20,%macsr`, two in all: stock leaves MACSR 0x20 after the
  pre-block and after the FX block, while the code between them leaves other flags. None on a fast path or in the
  flush path (the FX block leaves 0x20 itself).
- All of the gate's code, top-level asm and C helpers, is named `fxg_*`: the `stores` test scans those symbols only.
- The fast paths: ColdFire has no `or.b` (OR, AND and EOR are long only); with `want` and `state` adjacent one `tst.w`
  tests both. The `cost` test reads the two fast paths' instructions from the build and bounds them together at 9, in
  any form.

**The four call sites** (registry, 0026's `[[patch]]` claims with `from_symbol`, applied only with 0026's `[params]
fxgate = 1`; `tools/build.py --param 0026-remote-ui:fxgate=0` leaves stock's operands). Each is the 4-byte operand of a
`jsr abs.l` in the audio interrupt's block driver; OS 1.73 addresses as everywhere here, 1.74's by the port map
(`re/os/1.74.toml` holds the four 1.74 expect hashes, `tools/ostarget.py check` compares the bytes in both images):

| operand (1.73) | 1.74 | stock target | wrapper | path |
|---|---|---|---|---|
| 0x40120c8a | 0x40120cf6 | `fx_pre_block` 0x4010e3b4 (1.74 0x4010e420) | `fxg_pre` | normal, every block |
| 0x4011fda0 | 0x4011fe0c | `fx_pre_block` | `fxg_pre` | short (0x8000e578 != 0) |
| 0x4012139c | 0x40121408 | `fx_generate` 0x4010e650 (1.74 0x4010e6bc) | `fxg_stage` | normal |
| 0x4011fdec | 0x4011fe58 | `fx_generate` | `fxg_stage` | short |

`fx_pre_block` (re/symbols.toml) runs first in every block on both paths, `fx_generate` about 0x700 bytes of interrupt
later on the same path. 0025's `sfx_hook` detour starts at 0x401213a0, right after the normal FX block operand, and
runs on (the wrapper returns there). 0030's `fxin_ob` operands (0x4012144e, 0x4011fe0a) are other jsr's. 0013's timing
detour at 0x40121396 re-emits `jsr fx_generate` and would bypass the gate: 0026 excludes 0013 (mod.toml).

The wrappers (top-level asm in rui.c, the struct `fxg` in 0026's `.bss`): `fxg_pre` is `tst.w fxg` (want and state),
`bne`, `jmp fx_pre_block`; `fxg_stage` is `tst.b fxg+1` (state), `bne`, `jmp fx_generate`: 3 + 3 instructions a block
while open, the CCR the only thing touched, the caller's frame, argument and return stock's (a tail jump). Each wrapper
starts a 16-byte line (`.balign 16`): its 14-byte fast path is one I-cache line, the slow path follows.
`fxg_pre`'s slow path (`want` or `state` not 0) is the block's one decision: `state` follows `want` (0 -> 1: a close,
`cleared` 0, closes + 1, also from 2: a re-close during a flush; 1 -> 2: an opening, the flush: `flush` =
`FXG_FLUSH_MIN`, `run`, `still` and `done` 0, opens + 1; 2 -> 0 once `done` is set); then, closed, `move.l #0x20,%macsr`
and `rts` (the pre-block skipped), else the tail jump. `fxg_stage`'s slow path, closed (`state` 1), zeroes `fx_reverb_out`
and `fx_delay_out` (128 longs back to back) when `cleared` is 0 and sets it, then `move.l #0x20,%macsr` and `rts` (the FX
block skipped). Flushing (`state` 2) it pushes the block argument again, calls `fx_generate`, zeroes both outputs after it
(the return mixers read the previous block's outputs, so they hear nothing), `run` + 1, `flush` - 1 while not 0, then
reads `fx_delay_offset`: equal to `e1c4`, `still` + 1, else stored in `e1c4` and `still` 0; `done` (counted `settled`)
when `flush` is 0 and `still` >= `FXG_SETTLE` (16), else (counted `capped`) when `run` reaches 2 x `FXG_FLUSH_MIN`, so a
capped flush ends with `run` exactly 6000. No MACSR store in the flush path (the FX block leaves 0x20). `FXG_FLUSH_MIN`
and `FXG_SETTLE` are C macros pasted into the asm (`FXG_STR`), one number each. `fx_delay_offset` is 0x8000e1c4 (SRAM,
the same on both OSes): the pre-block's `move.l %d2,0x8000e1c4`, 1.73 0x4010e5a0, 1.74 0x4010e60c (operand at +2;
re/os [[data]], `tools/ostarget.py data 1.73` 23 entries ok, `data 1.74` 25 ok); the pre-block reads it back the next
block (1.73 0x4010e58c, 1.74 0x4010e5f8). The two outputs are SRAM, the same on both
OSes (`fx_reverb_out` 0x80007b44, `fx_delay_out` 0x80007c44; re/os [[data]]: the PRE return mixer's `lea`s, 1.73
0x4010eb82 / 0x4010eb70, 1.74 0x4010ebee / 0x4010ebdc; `tools/ostarget.py data` checks them). The slow paths push and pop every register they
use (d0, a0), so the caller of stock's routine keeps all of its registers. The UI task sets `want = ok && mode == 1` in
`fxo_tick` after `fxo_run`, every tick, so an ON is closed in the next audio block and an OFF opened likewise; the hello's
caps3 has bit 4 when `ok`; the state answer carries `state` as the gate byte and the six counters after the FX report's.

**The self-clear** (UI task only): `fxl` (offsets req 0, reqn 4, silent 8, dropclears 12, silentclears 16;
20 bytes, `_Static_assert`) next to `fxg`. `fxo_cmd` moves `fxl.req` for every well-formed FX request (the one feed; a
keepalive or any other message does not). `rui_offs`, called in `rui_tick` once a tick before `fxo_tick`, holds every
clear of the mode: a moved `req` restarts `silent`; else, on a gate build (`ok`) in mode 1, `silent` + 1 a tick, in any
port state, and at `FXG_HOST_TICKS` (200) the self-clear: "drop" with the port down (`dropclears`), "silent" with it up
(`silentclears`, and `fxo.owe` = 1: the state message goes out unasked once the hello is out). Else the link's quiet
(`rui_quiet == 1`) clears any mode. A clear: mode 0, counter 4 + 1, counter 11 (`qplay`) + 1 when `SQ_PLAY` is not 0,
the shadow invalid, `silent` 0. `fxo_tick` then sets `want` = 0 in the same tick, so the gate opens with its flush in the
next audio block. Measured: the mode 0 at 10 s + a tick after the last request, the FX back about 12 s after it.

**The flush block's cost.** A flush block costs the audio interrupt more than the open gate, measured against the same
build open from the same point (`cost`, the default timing model): +4.50 us a block A stopped, +4.50 A playing, +3.76 A
playing with the delay time turning, +4.41 B stopped, +4.53 B playing. The bar is 5 us. In the model with no line fills
it is about +1 us (the flush path's 259 instructions), so nearly all of it is line fills of the gate's code, which lies
in 0026's DDR area and is not cache-locked. It occurs only during a flush, 2 to 4 s after an opening (a switch, an unplug
or a replug), never in steady state. A zeroing with 16 `movem.l` of eight zeroed registers was measured and was slower
(+4.69 to +5.49 us): 198 fewer instructions, but about 100 more bytes of code to fill.

**The cache lock.** The I-cache lock tables (re/os/1.74.toml `icache_lock`) hold FX lines that sit idle while the gate is
closed: table 0 26 FX-stage lines (8 of them the pre-block's), table 1 32 (8); the site lines are locked too (table 0
0x40120cf0, 0x40121400; table 1 0x40121400, 0x4011fe00). Locked, they stay in the cache unused while closed, and the
gate's own code (0026's DDR area) is not locked. Nothing is regenerated: the tables are stock addresses and the operands
are patched at build time. Noted only; no lock A/B with the gate yet.

The boot self-check, `fxg_check` (the UI task, once, at 0026's init, after the DDR buffers are zeroed): `fxg.ok = 1` when
all four operands above hold `fxg_pre` / `fxg_stage`, else it stays 0 (a partial patch; a build with fxgate 0, whose
operands are stock's), and then the gate is never asked to close and caps3 never gets bit 4. It reads the four operands
as data (OS 1.73 literals in rui.c, ported).

**Tests** (`tools/emu/fxg_emu.py`, suite `fxg`; written before the code, each fails on a build without the gate):
`caps`, `sites` (the four jsr operands, 0026's pointer patches there, 0025's detour after the normal FX block site),
`stores` (static: stores only to `fxg`, the two FX outputs or the stack; MACSR stores of 0x20 only), `state` (the 47-byte answer,
the gate byte 0 / 1 / 2), `reportmode`, `fx` (both FX outputs 0 within 250 ms, codec 12..15 silent), `prefreeze` (the FX
state word for word through 2 s of play, the two routines never entered), `prepair` (the pre-block and the FX block in
the same blocks, both paths), `clearonce`, `preprobe` (stock's MACSR and accumulators around both routines: MACSR 0x20
after each, ACC0..3 0), `macsr`, `dry` (mode 1: voices 0..11 bit for bit, the gate closed in every status line), `null`
(mode 2: the sound unchanged, the gate open in every status line, also across PLAY and STOP),
`retpass` (a host signal on Overbridge input 0 / 2 reaches the returns as with the gate open), `fxback`, `backtap`,
`backtime` (the flush: its length from `fxg.run`; backtime against an open run's settled delay), `reportlive` (closed and
playing, the report's FX words still move under the FX track's LFO on TIM and under CCs), `flushcap`, `reclose`,
`staletail` (a tail ringing at the close, both line areas well above the control's: from the flush's end 3 s, the
returns' peak at most what the flush leaves (measured above) + 3 dB; a flush shortened to 300 blocks fails it), `play`, `playoff`, `answerorder` (answers in order; (d) a re-sent OFF does not restart the
flush, (e) a state ask in the self-clear's tick), `quiet`, `drop`, `dropclear` (the self-clear with the port down,
flapping, and fed across short drops), `silentclear` (the port up: stopped and playing, the unasked answer, other host
messages do not feed it, a state ask does, modes 0 and 2 never clear), `projload`, `fxin`, `sfxhook` (a control: 0025's
hook every block). Named: `cost` (the timing
emulator; `FXG_BASE=<the build before the gate>`: open = base + the fast paths' instructions, closed at least 120 us a
block under it, a flush block at most 5 us over the same build open from the same point, in all five windows (A and B,
stopped and playing, A with the delay time turning), every switch in a pre-run), `sitebase` (`FXG_BASE`: the patches are its plus the four sites) and `flagoff` (`FXG_OFF=<the
fxgate=0 build>`: caps3 9, stock's operands, 2 refused, its interrupt equal to `FXG_BASE`'s). The FX report's `caps`
(caps3 25), `null` and `cost` (the report alone: mode 2 with the gate, else 1), `off` (47 bytes with the gate, else 29), `on` (the
gate byte 0 or 1 in the ON answer) and `bad` (2 is malformed only without the gate) follow the gate.

## x5: the gated slot ("needs FX OFFLOAD")

The room the closed gate frees (the FX pre-block and the FX block, about 128 us a block on project B playing in the
cycle model) is for features that FX OFFLOAD pays for. No feature uses it yet (decided 2026-12-04: build the gate and
the budget test, gate nothing until the meter has shown that room on the unit). What is built:

- **The audio side: the gated slot.** A few instructions in `fxg_stage`'s closed path, after the outputs' zeroing and before
  the registers come back. Code there runs only in a block whose FX block the gate skipped: never in a flush block and
  never with the gate open, so it cannot overlap the Rytm's own FX (the block's one decision is `fxg_pre`'s). It may use
  d0 and a0 (the closed path saves them); a real feature replaces the stand-in, or calls out of the slot, and must keep its
  worst block under the room (the `budget` test, sized to it).
- **The stand-in** `x5 { spin, ran }` (.bss, offsets pinned by a `_Static_assert`, tools/emu/fxg_emu.py `X5`): `spin` loop
  turns a closed block, each such block counted in `ran`. `spin` is 0 in every build and no message sets it (only the
  emulator pokes it): a shipped build pays a `move.l` and a `beq` in the closed path. `fxg_emu.py stores` allows the
  slot's one store (`ran`).
- **The UI side: `fx_room()`** = `fxg.ok && fxo.mode == 1`, "FX OFFLOAD is on in this project", the level `fxo_tick`
  writes into `fxg.want`. A UI-task control of a gated feature checks it; a Rytm-native one (a menu item, as POLY CONFIG)
  would say why with `pm_popup(menu, "NEEDS FX OFFLOAD")`. None exists: every planned gated control is on a Sidecar page
  the host draws, and the host shows the words there (its own state follows the Rytm's answers).
- **At a drop** the mode and the closed gate stay (as before this slot), so the room stays; the self-clear (10 s after the host's
  last FX request) opens the gate with a flush, and from that flush's first block the slot no longer runs.

Tests: `fxg_emu.py x5gate` (instruction emulator: off in the build; with `spin` poked once every closed block, never open
or flushing, through an unplug until the self-clear's flush) and `budget` (named only, the timing emulator: the stand-in
sized to the room on project B playing; an unplug through the self-clear and the flush with no audio block over the open
twin's worst + 5 us).

## The ACTIVE's name: no stale tail, no old slot with the new name (0.6.0, emulator only)

Found on hardware (every LOAD PROJECT made the Sidecar ask its PROJECT question), reproduced in the emulator. Two
stock habits of LOAD PROJECT [measured in the emulator on the build before this change, OS 1.74]:
- it copies the new name into the RAM name 0x407c89d3 **without its NUL**: a shorter name keeps the old one's tail
  ("ETS" loaded after "PRESETS" reads `ETSSETS`);
- it writes that name about 0.5 s **before** the active slot 0x405c8e4d, so an ACTIVE polled in between named the new
  project on the old slot (the host reads that as a rename of the old slot).

The slot's header (the table behind 0x419f2888, slot n at +12 + 24 n, name at +8, 16 B with its NUL written) is the
true name, the one the LIST (4B 08) sends.

`pj_tick` now sends the ACTIVE only when the RAM name **begins with** the active slot's header name, and sends it
**cut to that name's length** (`pj_name_len`). Otherwise the ACTIVE is held (`pj.n_hold` counts the ticks): during a
load until the slot is set, when the new slot and its own name go out as one message. The change detection stays on
the RAM bytes; the 5 s repeat and the hello's ACTIVE follow the same rule.

As before (the RAM name up to its first NUL, at most 15 characters):
- no active slot (a project never saved, CREATE NEW), the header table not readable, the slot empty, an empty header
  name;
- the active slot after a **CLEAR / INIT / PASTE / DELETE of it** (`pj_note`, as each event goes out: INIT is the
  clear op): the RAM project keeps its own name while the header changes (CLEAR: NEW PROJECT), and the host must
  still learn the real name. Kept in `pj.raw_slot` (1-based) until the active slot changes. With no host the events
  are drained into LOST and the exception is not set; the LIST after the hello carries the header and the ACTIVE
  waits for a fitting name.

Limits:
- A load right after a CLEAR / PASTE of the active slot sends, in its first 0.5 s, the new name on the old slot
  (the exception holds until the slot changes), as before this fix.
- A RAM name that changes without a slot change and without one of those events (not seen; CREATE NEW and INIT
  with the slot unchanged were not traced) holds the ACTIVE for at most 1 s (below), then the RAM name
  goes as before.
- The stale tail in the CLEAR / INIT / PASTE / DELETE exception (rename slot 2 to ETS, load it, PASTE
  1 -> 2, reconnect: `ACTIVE (2, ETSSETS)` while the LIST says `2: PRESETS`) stays as documented. The Pi's slot-list
  repair (the Sidecar firmware's `on_list` repairs a stale tail) handles it.
- 0021's `10 <name>` (the same RAM name) is not changed: out of code space; in slot mode the Pi keys by slot.
- No stock write: the RAM name keeps the tail (a SAVE stores it, as stock does).

New fields at the end of `pj` (after every field the tests read): `raw_slot`, `pad3[3]`, `n_hold`. No new address.
Test: `pj_emu.py <tag> loadshort` (slot 2 renamed PRESETS -> ETS, then loaded: the last ACTIVE `(2, ETS)` = the
LIST's name, and no ACTIVE `(1, <not PRESETS>)`); fails on the build before this change with `(2, ETSSETS)` and `(1, ETSSETS)`, passes on
the build with this change. `clearactive`, `renameactive`, `reloadactive` and `load` pass on both.

### The hold is bounded and does not stop the LIST

The hold had no time limit, and both the LIST start (after a hello) and `pj_list_step` sat behind it. A PASTE onto
the active slot with no host attached (the events go to LOST, so `raw_slot` is never set; after a power cycle too,
`raw_slot` is .bss) leaves a header name the RAM name never begins with: the Pi then got neither an ACTIVE nor a LIST
until the user loaded a project.

- `PJ_HOLD` = 20 ticks (1 s, twice the measured 0.5 s load gap): a hold begins at `pj.hold_t0` (`pj.hold_on`); after
  1 s the ACTIVE goes with the RAM name up to its first NUL, as before this change. `hold_on` clears when an ACTIVE
  went out or nothing needs sending (`same`). After a fallback the 5 s repeat and a new hello hold again for 1 s
  first.
- While held, a hello's LIST starts and steps one message a tick as it would after the ACTIVE; `pj.list_hello` (the
  hello whose LIST was started) keeps the ACTIVE that follows from restarting it. Without a hold the order is as
  before (the ACTIVE, then the LIST).
- New fields at the end of `pj`: `hold_t0`, `list_hello`, `hold_on`, `pad4[3]`.

Test `pj_emu.py <tag> pastenohost`. The no-host case: the whole sequence (rename slot 2 PRESETS -> ETS, load it,
PASTE 1 -> 2) runs from the base snapshot with no USB host at all (`host=False`), so the port is never configured and
the events are drained into LOST, as `nohost` does. (The probe started from a snapshot taken with a host:
there the port stayed configured, the events went out and `raw_slot` was set.) Then a run with a host from that
snapshot reads 0026's `st.hellos` (offset 968, checked against the hellos the host saw), `pj.n_act` (+176) and
`pj.n_list` (+184) every 2 M: the first ACTIVE (slot 2) and the first whole LIST must come within 300 M (1.5 s) of
the first hello. before the final fix: no ACTIVE and no LIST at all (4 FAIL); the final build: PASS.

## lp: SIDECAR LFO 1 and 2 behind the stock LFO key (0.6.0, emulator only)

The track's two Sidecar LFOs are pages 2 and 3 of the stock LFO key, as SEND FX sits behind SRC / SMPL: LFO shows the
Rytm's own LFO page, LFO again SIDECAR LFO 1, again SIDECAR LFO 2, again the Rytm's. The pages hold no stock knobs:
while one is the view's page, 0026's page mode shows the host's LFO page over it. UI task and MIDI task only: no audio
interrupt code, no stock site, no kit or pattern field, no new stock address.

**Pages and lists (core-ar2's routes; mod.toml `[elek] contribute`).** Two `core_pages` entries, `lp_pages`: page ids
15 and 16 (stock has 0..11, 0029 12..14), titles `SIDECAR LFO 1` / `SIDECAR LFO 2`, all eight knob ids 0. **The ids
are fixed numbers, as 0029's 12..14 are, not core's `"pages": n` / `CORE_PAGE`: page ids 12..16 are taken in this tree.
A mod that adds pages by `"pages"` gets linker-given ids past the named ones; one that names a fixed id must pick 17 or
above.** Four
`core_view_pages` entries, `lp_vp`: both pages on `CORE_VIEW_LFO` (the voice tracks) and on `CORE_VIEW_FX_LFO` (the FX
track), each with the shown `lp_shown`. One page id in two views works: core keeps a list of ids a view, and both
views' lists are `3, 15, 16` [measured, lpg_emu.py cycle and fx: the view's id list at +124..+128].

**The claim.** `lp_shown` answers 1 only while the port is up and the host has said it draws the pages: the existing
`4A 7E <flags>`, **flags bit 1** (bit 0 is fk's UP + LEFT / RIGHT). A build before this one reads bit 0 only, so the
host sends the bit to every mod that takes the message. The claim goes with the port, and it lapses when the host has
not repeated it for 6 s (`LP_CLAIM_TICKS`; the host repeats it every 2 s): a host that hangs with the port up would
otherwise leave the LFO key stepping to a page nobody draws. **No hello capability bit is taken** (caps2 bit 6 stays
free): nothing on the host needs to know the build before the first 30 with one of the page bytes arrives.

Without the claim the LFO key is stock's one page: core's cycle finds no page to step to, keeps index 0, invalidates
the view and pushes the same title. The glass is unchanged [measured, lpg_emu.py stock: the screen 165 / 210 / 260 ms
after a further press is the screen before it, with an older host and with none, and equal to a build without the
pages (`LPG_BASE`)].

**Finding the view.** The LFO key's page view is a `SoundPageView` on a voice track (the class FLTR and AMP use too,
another instance) and a `ParameterPageView` on the FX track [measured, 1.74: typeinfo names `13SoundPageView` at
vtable 0x401e3574, `17ParameterPageView` at 0x401cc370]. Both keep their page key's code at +136 (0x35 for LFO, 0x33
for FLTR), the id list as a vector at +124 (begin) / +128 (end) and the page index at +140. `lp_is_view` takes a view
of the list whose class name ends in `PageView` (by the vtable's typeinfo, with `overlay()`'s range checks) and whose
+136 is the LFO key: no vtable constant, no new address. `sv_page`'s walk of the view list sets `lp.view` each tick.

**The tick's rule** (`lp_tick`, after `sv_tick`):
1. Another host page took over (`lp.drop`, set by `lp_other`, below): the view, still on one of our pages under the
   new page, is put back on index 0 with its own setter (vtable +0x60: store and refresh, as the SMPL page's
   normaliser); that tick nothing opens or re-aims.
2. The view on one of our pages while `lp_ok()` is false (the port down, the claim gone or lapsed), or after the page
   mode we opened ended without us (the page's 1 s timeout, the host's own close): index 0 by the setter. Stock's LFO
   page is the screen again.
3. A view left on one of our pages that is no longer the screen (another page key; the other track kind's LFO view):
   its index is stored 0 (a plain store: nothing of it is drawn; and only after the object is checked again to be the
   LFO key's page view on one of our pages, so nothing is written should stock ever have freed it; the page views were
   at the same addresses in every run). So the LFO key always starts on the Rytm's own LFO
   (as SEND FX always comes back on page 1). A pop-up over the page does not do this: the view stays in the list.
4. On one of our pages: `enter(R_USER, byte)` when no host page is open, else `report_mode(1, R_USER, byte)` when the
   byte changed (the LFO key stepped on, another track selected) or another host page had the screen (the LFO key
   pressed again under it). The byte is stored before the 30 is queued, so `lp_other` sees our own page. The byte:
   **0x30 + t for SIDECAR LFO 1, 0x40 + t for SIDECAR LFO 2**, t 0..11 the selected track, 12 the FX track.
5. Off our pages with the page mode ours (`lp.open`): `leave(R_USER)`. Stock's screen is already right, because
   stock handled the key.

**Another host page over ours (`lp_other`).** While `lp.open`, any 30 the mod sends with another page byte
(`report_mode`: TRK + TRIG's SEQ page 0x10 + t, UP + FX's 2, UP + AMP's 3, UP + FLTR's 4, TRK + LFO's 1, UP + YES's map
over the page 0, POLY CONFIG 0x20 + t) and UP + T1..T14's page request (49 1 1 n, sent with the page open) drop ours:
`lp.open` 0, `lp.drop` 1, `lp.drops`++. The new page then sits over the Rytm's own LFO page (rule 1); nothing re-aims it,
`key_owner`'s page-key rule below is off (the new page's mask decides: a held trig + SRC on the SEQ page is the host's
lock page), and leaving the LFO view (FLTR, SRC under it) no longer closes the new page. The LFO key pressed again under
the new page steps stock's cycle as always: on SIDECAR LFO 1 the page is ours again (rule 4) [measured, lpg_emu.py
other, seqlock]. A 30 off is not such a page: a close by anyone else is rule 2's.

**Keys.** The LFO press is never taken: core's cycle steps it. Under one of these pages `key_owner` gives the page
keys (TRIG SRC SMPL FLTR AMP LFO, FX) to stock whatever the host's mask says, also in the moment before the page's
mask arrives. The host's mask for the page names the eight encoders and YES (its DESIGN view: T1..T16 and NO too);
everything else is stock's, so FLTR leaves, PLAY plays and a trig places in GRID REC as on any stock page.

**A pop-up** (TEMPO, a menu) is the page mode's own business (1042's aside): stock draws it, the page comes back when
it goes, no 30 either way [measured, lpg_emu.py cover].

**UP + LFO (decided 2026-12-05: the LFO key is the only way in).** With the claim UP + LFO is no shortcut: UP held +
LFO is the LFO key (stock's UP held + a page key is the key alone [rled_emu.py stockupkeys]); the press goes on as LFO
alone would, and only UP's map is kept off for that hold (`k44.up_trig`). UP counts as used (`u46.up_used`, as every
other UP combo): a YES with UP still held after it is the page's YES (a 31 to the host), not UP + YES's leave
[lpg_emu.py upyes]. No new address. From the main screen it shows the Rytm's own
LFO page, on SIDECAR LFO 1 it steps to SIDECAR LFO 2. Without the claim (an older host, which has no pages), and for the
legacy TRK + LFO, as before: the 30 with page 1. (The first build had UP + LFO jump to SIDECAR LFO 1 by the view's
setter; that code is gone, and `lp.jump` / `lp.jumps` stay in the struct, unused, for the tests' offsets.)

**Old and new together.** New host, older mods: the claim's bit 1 is not read; UP + LFO opens the page as before (30
page 1). Older host, these mods: no claim, the LFO key is stock's one page, UP + LFO as before. Both new: the cycle,
and UP + LFO is the LFO key.

**Between the press and the host's frame** the glass is blank for a moment (the page mode before its first frame, as
when any host page opens): the press reaches the view and the tick about 165 ms after the key, the 30 leaves then,
and the host's frame is on the glass by 300 ms in the emulator with the script's host [measured, lpg_emu.py lat: the
Rytm's own LFO page still at +200 ms, blank at +250 ms, the host's frame at +300 ms]. The empty page with its title was
not seen on the glass in any sample. Hardware must be looked at.

**State** (`lp`, .bss, new; rui.c): open +0, byte +1, jump +2 (unused), k +3, the view this tick +4, the view left
on our page +8, the index +12 and page id +16 after the tick, and counters for the tests (30s that opened +20 /
re-aimed +24 / closed +28, indexes put back +32, jumps +36 (unused), closes that were not ours +40); at the end the
pending drop +44 and the drops +48 (`lp_other`). `lp_is_view` reads the typeinfo's name word at ti + 4, so ti must be
4-aligned (`ti & 3`).

**Tests** (`tools/emu/lpg_emu.py`, OS 1.74, DTEMU_STRICT=1, a host in the script that claims the pages and answers
each 30 with its mask and a whole frame): `cycle` (fails on the base build: the list is `3` alone), `stock`, `fx`
(bytes 0x3C / 0x4C; leaving the FX track closes the page and the voice track starts on its own LFO; UP + LFO on the
FX track: the LFO key), `track` (TRK +
SD under SIDECAR LFO 2: the 30 again with 0x41), `keys` (a turn is a 32, PLAY / STOP stock's, FLTR leaves to stock's
FILTER page, then LFO shows the Rytm's own first), `cover`, `gone` (the host stops: stock's LFO page within the
page's timeout; 7.5 s later the LFO key is one page), `upcombo` (with the claim UP + LFO is the LFO key, from the main
screen and on SIDECAR LFO 1, no UP map; without the claim the 30 with page 1), `lat`, `other` (TRK + TRIG, UP + FX,
TRK + LFO, UP + T3 over SIDECAR LFO 1: ours dropped, the view on index 0 under the new page, the host's frame still
the glass; FLTR then closes nothing, on the SEQ page it is the page's 31), `seqlock` (seq mode, SIDECAR LFO 2, TRK +
TRIG: a held trig + SRC on the SEQ page reach the host, the page stays). Named: `oldmod`.

**Only hardware can show:** how the blank moment before the host's frame reads; the LFO key's LED on
pages 2 and 3; the feel of the cycle with the real host's frame rate.

## lf2: LFO 2 (the engine and the wire; 0.6.0, emulator only)

LFO 2 is the Rytm's own LFO a second time on each track: the stock LFO pass run again each audio block over LFO 2's own
state, settings and random words, adding into the same effective words as LFO 1. It runs only in a block whose send FX
the FX gate skipped (fxg.state 1, the room "x5" describes); the host sends the settings (`5A 01 0D`,
docs/HELLO-OPS.md "LFO 2"). This is the engine and the wire only: no LFO page, no Pi side yet.

**The clone.** No byte of the OS is in the mod. `lf2_make`, at 0026's first tick (after `fxg_check`, before the
mailbox publishes `rui_sysex`, so before any host can hello and before any lock), copies 876 bytes of the RUNNING OS
into `lf2_code` (55 lines, zeros in the image) and changes 9 sites. The range is the pass with the random helper it
calls pc-relative right before it: OS 1.74 0x4009e7e0 (1.73 0x4009e774), the pass at +0x01c (LFO 1's entry 0x4009e7fc
on 1.74, 0x4009e790 on 1.73), its tail at +0x340, the epilogue at +0x362, `rts` at +0x36a. `re/os/<os>.toml
[lfo2_clone]` holds lo, len 876 and the FNV-1a 32 (1.74 0x799d74ff, 1.73 0xfaeafa38); `tools/lf2_clone.py` checks the
entry against the stock image at build time (the range, the opcode words, the operand pairs, the hash) and writes
`build/lf2_clone.inc` (`lf2_os`, `lf2_lo`, `lf2_fnv`), which `lf2_k` holds. An OS without the entry builds with lf2_lo 0.

| site | stock | the clone's |
|---|---|---|
| +0x002, +0x016 | the second random word | `&lf2_rm.r[1]` |
| +0x00a, +0x010 | the first random word | `&lf2_rm.r[0]` |
| +0x02c | the settings base (`lea abs,%a3`; +0x2f2 the same base, left: the destination's, below) | `lf2_cfg - 4654` |
| +0x032 | LFO 1's state (`lea abs,%a2`) | `lf2_st` |
| +0x038 | the latch, state + 0x18 | `lf2_st + 0x18` |
| +0x050 | `mvs.w %a3@(4662),%d1` (the loop head) | `bra.w lf2_head` |
| +0x346 | the settings' stride 84 | 16 |

The settings are `lf2_cfg[13][8]`, the stock words 1..8 (MUL WAV MOD DST SPD FAD SPH DEP) at stride 16, so +4654 from
the patched base is word 1 of track 0 as in the stock kit. `lf2_head` (from the bra.w) reads the active mask
(`lf2_rm.mask`, the line with the random words) and t from the pass's frame: no track at or after t, the epilogue;
t outside the mask, the tail (the pointers one track on); else the displaced `mvs.w` and back to +0x054. The destination
write (+0x2f2's base) is the stock one: EFF word g = 26 + 42 t + DST (`PMO_EFF` 0x8000f774), clamped 0..0x7fff; a DST
over 41 is skipped by the pass's own unsigned compare.

**The refusals** (`lf2.why`, `lf2.ok` stays 0, caps3 bit 5 clear, `0D` refused 2): 1 the running bytes hash otherwise;
2 an opcode word, an operand pair, the head's displacement, or LFO 1's random words both 0 (a 0 / 0 pair stays 0 for
good); 3 the read-back (every byte outside the 9 sites equal to the source, each site as written); 4 no clone for this
OS. Then `lf2_clear` on all 13 tracks, `lf2_push(lf2_code, 55)` (each line by address and by set and way, all 4 ways)
and `lf2_inv` (CACR 0xA40CE100, icl_w1's value: the instruction and branch caches invalidated, nothing locked), and
`lf2.ok = 1` last. Both are allowed in registry/cacr_sites.toml (the third boot-time CACR writer: "icl").

**The call.** The audio interrupt's `jsr lfo_block` detour (`pmo_lfo_det`) tests G_LF2 and G_PMO in one `tst.w
hook_gate` (G_LF2 is hook_gate[0], 0021's byte for this mod). 0: the stock call alone, as before. Else `lf2_isr` before
LFO 1, in each of pm's paths (the fast path, the full path) as without pm: the stub's LFO call (`1:`) tests G_LF2,
calls `lf2_isr` when it is set, then jumps to LFO 1 with the argument where the caller left it. The gate word set with
G_PMO 0 is LFO 2 alone (`3:`). pm's fast path keeps its stock call in line and goes to `1:` (out of line) only with
G_LF2 set; with G_LF2 clear it runs 4 instructions more than without LFO 2 (the G_PMO test and the G_LF2 test, a test
and a branch each). `lf2_isr` is the
steady block: on, the same gen and kit as the copy, the gate closed (fxg.state 1), the same tracks as the last run, no
request, no test bit 1 or 8: each track's word noted, MACSR saved, the clone called with the interrupt's argument, MACSR
restored (the pass's MACs leave the condition flags; LFO 1 must get them as they were), each track's step kept
(`gd[t].d`, for the fade), `ran_blk` and `runs`; G_LF2 stays set. Its code is 14 lines and its data 3 lines of `lf2`
(the fields it reads are packed at the start) and `lf2_rm`: what LFO 2 costs a block besides the clone. Anything else
goes through `lf2_pre` (the slow path): G_LF2 and `lf2_rm.req` cleared; a new hello or a drop since the table stops it;
an even `gen` with a new gen or kit copies the active kit's table into `lf2_cfg`, its mask and each track's word g;
then, with on, room, a mask and ok: the tracks new in the mask cleared, the test's mirror, G_LF2 set, and the run as
above. Without a run: the gate open after a run stops it (room), a kit with no track stops it (live 0, rmask 0: a step),
the fade steps, and G_LF2 is set again only while fading (or `test & 8`).

**Each track's word** (`gd[t].g`, `lf2_gset`). g = 26 + 42 t + DST is the effective word the track moves; `lf2_isr`
reads it around the clone for the step `gd[t].d`, and the fade adds the scaled step back into it. A track switched off
has DST 127, and 26 + 42 t + 127 is not its word: it is word 1 of track t + 3, or for t 10..12 past the 572 effective
words (t 12: g 657, 0x8000fc96). So the copy sets g only for the tracks that neither ran last (rmask) nor fade (fmask
while fade_n): those keep the word they moved, the stop below the copy fades them on it, and a fade goes on with it.
Every run recomputes all 13 (a run's mask has DST <= 41 only), and so does the fade's last block. The fade also writes a
track's word only when it is one of its own 42 (g - 26 - 42 t <= 41, so g <= 571), a guard on every write it makes;
the clone's own write is the stock one (DST over 41 skipped), the test mirror's are the track's words 1..8.

**Stack.** LFO 2 runs on the interrupted task's stack, as the whole audio interrupt does: the clone's pass is entered
24 bytes deeper than LFO 1 in the same block (`lfo2_emu.py stack`: the detour's `pea` or `bsr` and
`lf2_isr`'s argument, return and frame, the clone's argument and return), and beneath both the same stock helpers. The
audio interrupt does not nest with itself, so that is LFO 2's whole addition to any task's worst case. As for the load
meter (above: "Stack"), no task's headroom is measured; the unit's test with LFO 2 on 12 tracks on a busy project is
the check.

**Sleeping.** With nothing to run (a table for another kit only, a table waiting for the gate, off) G_LF2 stays clear
and the audio interrupt pays nothing (the `nothing active` bar). The MIDI task sets G_LF2 with every table;
`lf2_wake`, every UI tick (50 ms), sets it for another kit, for the gate closed over the active kit's table, and, with
`lf2_rm.req`, for a new hello or a drop (the steady block does not read pmo's counters), so those stops come within a
tick.

**Decisions:**
1. RND: the bar is a bit-exact mirror of LFO 1 with the same active set (`exact`, and `exactrnd` on the base kit's own
   RND track). The random words are LFO 2's own pair, seeded from LFO 1's at boot.
2. No timeout. LFO 2 stops at the port drop (`pmo.lost_n`), at a new hello (`pmo.hello_n`; a re-hello `3C 01 01` is
   not one) and when the gate opens after it ran (the FX offload off, or its self-clear 10 s after the host's last FX
   request): stop_why 1 / 2 / 3. It stays off until the next `0D` table. A table that arrives while the gate is open
   waits and starts when it closes.
3. A track that comes into the mask starts from the cleared state (as stock's clear leaves LFO 1's: zeros, the fade
   word 0x3fffffff). A kit change keeps the state, as LFO 1 does, except across a kit with no LFO 2 track (there LFO 2
   stops with a step, and the next kit's tracks start cleared).
4. The stop is a fade, not a step: over `PMO_FADE` (32) blocks the last step on each track's word, scaled by n / 32, is
   added back (clamped), the base in the last. The host's off (`0D 00`) is a step.
5. A run ends a fade at once: a new table during a fade (a host that re-sends right after its hello) gives a step on the
   tracks still fading, and the tracks in the new mask start cleared. A kit change during a fade goes on fading on the
   same words of the new kit (a residue of at most one step, scaled down). Both are rare and short (32 blocks, 21 ms).
6. The stops on a drop and a new hello are asked for by the UI task (`lf2_wake`, every 50 ms tick): the steady block
   does not read pmo's counters. A UI task held up for longer delays them as long (LFO 2 runs on meanwhile, with no
   host; the gate's own 10 s self-clear still stops it).

**One writer of the tables at a time.** `gen` is a sequence count with one writer: the MIDI task makes it odd, writes
`tab` and `mask`, makes it even. A second writer of `tab` (an LFO page on the Rytm writing from the UI task) must not
interleave with it: either the page sends its changes through the same path, or the two take turns (one `gen` writer
at a time), or the interrupt could copy a table half from each.

**State** (.bss; offsets pinned by `_Static_assert`, tools/emu/lfo2_emu.py `LF2`): `lf2` (16-aligned; ok +0, why +1,
on +2, test +3, gen +4, gen_seen +8, kit +12, rmask +16, ran_blk +20, runs +24, fade_n +28, live +32, fmask +36,
hello_s +40, lost_s +44, stop_why +48, counters to +76, t_cmp +76, gd +80 (13 x {g, d}), t_n +132 .. t_done +152, mask
+160 (128 kits), tab +416 (128 x 13 x 8 words)); `lf2_st` (13 x 40 B), `lf2_rm` (16 B: the random words, the active
mask, req), `lf2_cfg` (208 B). The tables are per kit; the MIDI task writes them under `gen` (odd while writing), the
interrupt copies the active kit's on an even gen.

**The wire** (docs/HELLO-OPS.md "LFO 2"): caps3 bit 5 (`lf2.ok && fxg.ok`); `5A 01 0D` 00 off / 01 one track / 02 a
kit (`lf2_cmd`, the MIDI task, refusals `2D 10 0D` 1 malformed, 2 not available); op 07's `2D 11` gets 4 bytes after
pm's 8 (`lf2_status`: flags, the running mask lo7 / hi6, why).

**The test bits** (`lf2.test`, 0 in every build; only the emulator pokes it; with any bit set the detour runs LFO 1 and
then `lf2_tpost`, which counts `open_runs`: the clone ran in a block whose gate was not closed): 1 MIR (LFO 1 on the
same settings over the mask's tracks, and once LFO 2 from LFO 1's state and random words), 2 CMP (compare LFO 2's state
with LFO 1's after it: t_mis outside the random fields 1..3, t_misr in them), 4 CHAIN (a hash of LFO 1's state), 8 KEEP,
16 NOPUSH (lf2_make skips the push: the cache test's control), 32 NORND (with MIR: LFO 1's tracks outside the mask off
RND, so LFO 1 draws its random words only where LFO 2 does; the base kit's track 1 is RND, and without it the two pairs
part), 64 OPEN (the slow path runs without room: `open_runs`'s control), 128 RBK (lf2_make changes a byte of the copy
before its read-back: why 3's test).

**Tests** (`tools/emu/lfo2_emu.py`, OS 1.74; the harness is us_emu's base snapshot and fxo_emu's host script, not
rui_emu): `caps`, `op0d`, `status`, `exact`, `exactall`, `exactrnd`, `lfo1same`, `macsr`, `setchange`, `kitswitch`
(t_mis 0 across the switch; t_misr counts: the tracks the switch brings in start cleared while LFO 1's keep their state,
so their random draws part, by design), `drop`, `hello`, `rehello`, `room` (open_runs 0 with CMP set; OPEN, the control,
makes it count), `fadebound` (a ROOM stop's fade and a 0D turning the fading track off within it, on track 12 and track
0: a write watch on g 657 and g 153 sees no write by the mods; and LOAD KIT within the fade to a kit whose table has
that track off: the copy keeps the track's own word, the fade runs on to its end, no write by the mods to g 657), `kitnone` (a kit with no table: a step, no fade),
`refuse` (a cold boot to lf2_make: why 1 with the expected hash poked wrong and with a running byte changed, 2 LFO 1's
random words 0 / 0, 3 RBK, 4 lf2_k[0] 0), `stack`, `cache` (lf2_make run again under the 8 KB and a 32 KB cache model,
st.init poked 0: no stale fetch in the clone; the 32 KB run with NOPUSH logs one, the control; snapshots carry no cache,
so the result is read from the log, and the cache test sets its tables by pokes, not by the host). Named: `cost` (the
timing emulator, against `LFO2_BASE`) and `budget`.

**Cost** (`lfo2_emu.py cost`, the timing emulator, project A, the gate closed, us a block over LFO 2 off; pitch on
SIN): stopped / playing, 1 track (0) +20.39 / +20.44, 1 track (11) +13.65 / +13.91, 4 tracks +31.38 / +35.54, 12
tracks +44.24 / +48.88, 2/7/11 +26.08 / +24.92, a table for another kit only +0.00 / +0.01 (LFO 2 sleeps). The bars:
1 track 21, 4 tracks 36 (they include the OS's own work on the moving word, which LFO 1 pays too: LFO 1 on the same
settings in the build before LFO 2 costs +8.2 / +7.9 us on track 0, +13.1 / +15.9 on 4 tracks; LFO 2's own share is
about +12.5 us for one track and +18.3 / +19.6 for four), 12 tracks 50, 2/7/11 35. The steady block is the clone (about
9.7 us for one track, 21 for twelve, mostly line fills) and about 3.6 us of its own; the rest is the stock lines the
clone's displace. LFO 2 off against the build before it: +1.2 .. +1.8 us a block with 15 .. 20 instructions fewer; the
same bytes on a base snapshot taken 1 M later read 1.5 .. 3.2 instructions under that build and still +1.6 .. +2.3 us,
so the instructions are the base snapshot's state (the code with LFO 2 off is the same count). Where the us come from
is open: layout is one reading, not shown; it waits for a re-measure on fixed-tick bases. The
I-cache lock options (clone lines locked in place of each set's weaker line) were measured apart: no lock change.

**Only hardware can show:** the cache's real behaviour on the clone (the model's push and invalidate are the
emulator's); the sound of the fade; the cost on the unit's own caches.

## lf2p: LFO 2's page (the LFO key's page 2; 0.6.0, emulator only)

The LFO key steps the Rytm's LFO page, then **LFO 2**, then SIDECAR LFO 1 and 2 (while the host claims them, lp), then
the Rytm's page again; on the voice tracks' LFO view and the FX track's. LFO 2 is drawn by stock as its own LFO page:
the title "LFO 2", eight knobs that look, step, range and read as the stock LFO knobs in the same places, and the
values of LFO 2's table (lf2.tab) of the active kit and the selected track. It is shown while lf2.ok and fxg.ok (the
clone in place, the FX gate there), with or without a host. Without one it edits the Rytm's own table, but such an edit
never sounds: LFO 2 runs only while a host's FX offload closes the gate, and that host's hello first stops LFO 2
(LF2_HELLO; the gate can close only after the hello), then its tables replace the Rytm's (the owed reports are dropped
at the hello). An edit made after the hello runs from that edit, as the host's table. Leaving it for another page key puts the view back on the Rytm's page (lp_tick's
rule for its own pages, now for page 17 too), so the LFO key always starts there.

**The routes** (mod.toml [elek] contribute, core-ar2's pages.h):
- `core_pages` (order 55): page 17, `lf2p_page`, knobs A..H the own ids 555..562 (SPD MUL FAD DST WAV SPH MOD DEP, the
  stock LFO page's 64..71 in its places; fixed ids, as the page ids are: build.py does not pass `knobs`).
- `core_view_pages` (order 55, before lp's 60): page 17 on CORE_VIEW_LFO and CORE_VIEW_FX_LFO, shown `lf2p_shown`.
- `core_knob_looks`: each id the look of its stock knob (64..71): the graphic, the UI record's steps and pop-ups, the
  range.
- `core_param_locks`: the label and the name of the stock knob (its record's +0x30 / +0x28: the header shows "TRIG
  MODE" for MOD); no locks (get / turn / set / clear 0: a held trig shows the table's value, a turn with a trig held
  makes no lock).
- `core_params`: get (the table's word; DST off, 127, or a track out of the kit's mask, reads 0, stock's None), delta,
  text (CORE_TEXT_STOCK with the stock id: stock's own texts, DST's destination names).

**A turn** (`lf2p_delta`): the new value is the one stock would give the stock knob on this view: the view's parameter
set (vtable +160) and its new-value call (set vtable +32, `(set, id, value, delta)`), which stock's apply-delta
(0x400a9648) asks before its setter: value + delta clamped to the record's range, skipping values the set does not
take; for DST (67) 0x400aa546, the delta's whole steps through the set's destinations (0x400aa280: the container indexes
0..41 whose id has both flags of 0x600; the LFO's own words 1..8 have 0x200 only, so they are not offered, and one step
from None lands on index 9), held at the list's ends. It reads only (the list is a heap vector it frees). The delta
itself is stock's (core passes the turn handler's 8.8 delta, from the look's UI record): how many steps a few turns
give follows the UI ticks the turns fall in, as on the stock page. DST steps in place: stock's list window is not
opened (core's CORE_KNOB_LIST would commit an own id through stock's setter, which writes a sound word by the id: not
for an id with no record). FUNC's fine path (a UI record's +76) is not taken; the LFO knobs have none. None is DST 127.
Core marks the project edited after a turn a core_params entry takes (the save prompt), as for any own knob.

**One writer of the tables at a time.** The MIDI task's lf2_cmd writes with gen odd; the UI task writes only with gen
even, under SR 0x2700 from the first gen step to the second (nothing preempts it there), and only the words the edit
changed (`pend`'s bits): a host's write of the track's other words between the page's read and its write stays. An
edit that finds gen odd (the MIDI task preempted mid-write) is kept (`pend`, counted `deferred`) and written by the next
UI tick (lf2p_tick), to the kit and track it was made on: a turn on another track or kit while it waits first tries to
write it, and while gen is still odd that turn is not taken (counted `busy`; the knob does not move). Then on (with
lf2.ok) and G_LF2, as lf2_cmd; hello_s / lost_s only when LFO 2 was off. While it is on, a new link or a drop that
lf2_pre has not seen yet stays for lf2_pre to stop LFO 2 (lf2_cmd re-arms them, as the host's table is the new link's;
the page's edit is not): an edit in that window runs from the next table or edit, and after a hello the host's tables
replace it anyway. The interrupt copies the active kit's table at its next block. DST decides the track's mask bit; another word leaves it (a track off stays off).

**The host learns of it** by `2D 01 17 <kit> <t> {hi lo} x 8` (docs/HELLO-OPS.md "LFO 2"): `owed[kit]` gets the
track's bit at each write; lf2p_tick sends one a tick while the port takes it (the hello out, not quiet, no hello
pending), with the table's words at send time (a track out of the mask: DST 127), read under one even gen: with gen odd
before the read or another gen after it (the MIDI task mid-write), nothing is sent and the report stays owed for the
next tick (counted `held`), so a report never mixes old and new words. Owed reports are dropped (counted) at
any hello (st.hellos) and at a drop (pmo.lost_n): the host sends its tables after each hello, and those win.
`lf2p.test` (0 in every build) 1 holds the reports back, as a port that takes nothing (the owed test's).

**Boot**: the first UI ticks' work is split over three ticks (lf2p_init; ram_init and fxg_check; lf2_make and the
mailbox): in one tick the call was long enough to take two audio blocks inside, over rui_emu.py cost's 200 k worst call
(311 k measured with all of it in one tick, 154 k for the longest of the three). lf2p_init comes before lf2_make so the
clone's copy is the last write before its push: the fill's 26 KB of stores would otherwise evict the clone's lines from
the data cache, and the cache test's no-push control would see no stale fetch. lf2p_init, once, a row of 4 longs at a
time, fills every kit's table with the stock LFO records' defaults (+0x10: SPD 0x7000, MUL 0x400 (x16),
FAD 0x4000, WAV 0, SPH 0, MOD 0, DEP 0x4000) and DST 127 (off). So the page shows what a fresh stock LFO shows. The
host's `0D 00` clears the masks only: the page then shows those tracks with DST None.

**Redraw**: while the LFO view is on page 17, a new gen or kit sets the view's redraw (ctrl + 0x20), so a host's table
shows at once.

**The record base** (`lf2p_rec`): MS_REC goes through an empty asm so gcc cannot fold `MS_REC + 52 x a constant` into
one decimal: tools/ostarget.py translates such a decimal by the shift of the address it lands on, and the port moved
the folded base 12 bytes off (the flags read as the name: a strlen on 0x200, seen as a strict fault while drawing).

**Tests**: `tools/emu/lpg_emu.py` (the page): `cycle` (5 presses: 3, 17, 15, 16, 3; no 30 on 17), `stock` (no claim, an
old host and no host: 3, 17, 3), `fx`, `gone`, `otherback`, `seqlock`, `lat` (the press counts one more), `l2draw` (BD
with the defaults, SD with LFO 1's words sent as LFO 2's, the FX track: the glass is the Rytm's LFO page but for the
title's " 2"), `l2knobs` (each knob its own word; far turns end where the Rytm's page leaves LFO 1's: the record's max
and min; LFO 1's words untouched), `l2dst` (BD, SD, the FX track: the reports name only the list's entries, in order,
held at the end, back to None = 127), `l2owed`, `l2writers` (gen odd: put off; then written, only DEP: a poked SPD
stays), `l2reset`, `l2gensend` (an owed report with gen odd and a poked half-written SPD: nothing sent, still owed; gen
even: one report with the whole table), `l2pendtrk` (gen odd: a DEP turn on BD put off, then SD selected and its DEP
turned: BD's edit stays bound to BD, SD's turn is not taken; gen even: BD's DEP written, SD's as it was). `tools/emu/lfo2_emu.py page`: the gate closed, no table: DST and DEP turned on the page, the clone
runs every block from the edit, the moved word moves, LFO 1's words stay, the 17 report.

**Only hardware can show:** the page and its turns on the unit's panel; a 17 report the real host stores (its follow-up
on the host side: parse 17 into the kit file, no 0D back, the web's DST list the stock list above).

## pgb: the PAGE LEDs' hand-back, said twice (the tester's report on the 0.6.x line)

**The report.** After a poly track (GRID REC, the host's page colours on the keys) the track select to a non-poly track left the
SMPL / FLTR / AMP keys lit on the normal SYNTH page; any key press cleared it. Panel LEDs 40..43 are, on a Rytm, the
SMPL / FLTR / AMP / LFO key LEDs (rytm-emu `RYTM_LEDS`; the PAGE key's own LEDs are 64..67, see 1044's open point (b)): 1032's 2F
paints them as "page 1..4" (LEDs 43 42 41 40), so they show the host's page colours in seq mode and are handed back to stock's
last colours (`shp`) when the host stops owning them.

**Not reproduced.** In rytm-emu every flow ends with stock's state on LEDs 0..15 and 40..43: the SD pad, TRK + SD, the SEQ page open
and closed by the host (3A 0 0) before or after, 1 and 4 pages, playing, stopped, a stock page-key press while the host owns the
LEDs, poly -> poly -> non-poly (also end to end with the real core, `rytm-teensy sim/seq_e2e.py`-style runs on BD / SD). The
emulator does not model the UART's queue or rate. Same class as 1051's trig LEDs ("GRID REC's red left on all 16"): the
hand-back is one burst of up to 4 x 6 bytes at the moment a track select makes stock repaint the whole panel; a burst lost there
leaves the host's colours on the panel until a key makes stock repaint (what the tester saw) [inferred, not measured: only
hardware can show].

**The change.** (rui.c, appended statics `shps`, `pg_back`, `pg_again`, `pg_agains`; no new OS address)
- the hand-back (pg_tick) also writes stock's selector byte of group 10 (header 0x2A, LEDs 40..43; shadowed in uart_byte as the
  trig groups' `shs`);
- and goes out a second time PG_AGAIN (4) ticks later (pg_again_tick, after pg_tick): stock's current colours (`shp`) and selector
  for the LEDs handed back that the host has not taken again meanwhile; a busy LED lock tries again next tick.
Cost: up to 26 B of UART per pass (6 B per LED handed back, + 2 B selector), twice; 10 B of RAM statics.

**Tests.** `rled_emu.py pgback`: LEDs 0..15 and 40..43 (slots and selectors) equal the run without the host's paints for the SD pad,
TRK + SD and the page open then closed by the host; one second pass (`pg_agains`) each, none when the host never painted; the
reverse (SD -> BD: the host's 2F / 34 after the select are on the panel and the second pass leaves them). Fails on the baseline
(no second pass: the emulator's end state is already right there), passes on the fix.

## sqn: the 2D 02's next pattern from the row stock is on (0.6.0, the owner's unit test 2026-12-22)

SQ_NEXT was the fixed word 0x412f3e91: row 0 of stock's chain table. Once a chain had moved on, the row stayed where it was,
also back in pattern mode, and every 2D 02 named row 0's old pattern as next, for good; the Pi then sent that pattern's
track mask before each loop and the SEQ page closed for a quarter second (notes: seq-close-at-wrap).

Stock [code, 1.73 addresses; RAM is the same on 1.74]: the next-pattern provider 0x40099e70, called by the sequencer clock on
the third tick of the loop's last step. RAM: 0x412f3e7f + 20 row (256 rows): +0 the row after it (BE word, negative: the section's
last), +4 the section, +18 the pattern; 0x412f59ff the row it is on, 0x412f5a03 the row queued over it (negative: none);
0x412f5283 + 30 section: the section's first row; 0x413189a3 the mode (0 pattern, 1 chain, 2 song). When it has run,
0x405c8dd8 is 1 and 0x405c8d05 the pattern that starts at the loop's end (the row has moved on already), until it starts.

`sq_next`: the queued row, else in pattern mode the row it is on (a pick writes its pattern there), else the row after it
(at a chain's end its first); a song's section end (its repeats, then the next section) is not followed: 7F until stock has worked it out, in the loop's last step. The flag is
read last, so an interrupt between the reads cannot name the pattern after the next. [measured, `sq_emu.py nextpat`: chains of 2
and 3, each switch named from the start of the loop before it, the return too; back in pattern mode nothing but a queue; a
queue, a cancelled queue; a song's rows.] A chain's next is now said with the pattern change before it, not in its last
step: a Pi of 0.6.0 (33f3d717's rule) predicts a chain's switches from the second pass on.

## spk: the trig keys and LEDs are stock's while a stock view uses them

BANK held or tapped in seq mode left the host's steps on T1..T16; with the page open a trig pressed under a held BANK was even
the host's key (31), not the pick. `sv_page` now sets `sv.pick` while a BANK key is held (PatternSelectionView +0x7f) or
one of `sv_picks` is the top view: BankSelectMenuView (a BANK tapped), ScaleMenuView (FUNC + PAGE), TrigMuteMenuView,
AccentMenuView, SwingMenuView, ParamSlideMenuView (FUNC + BANK_E..H), QuickPerformanceSelectionView (QPER held), SoundBrowser
(FUNC + LEVEL's push). That is every stock view that changes T1..T16's colours in GRID REC on the same track [measured: each
key held, tapped and with FUNC]; CHAIN's edit is BANK held + trigs; MUTE, SCNE, PERF, CHRO, CHAIN and SONG alone change
none. While it is set `led_tick` and `pg_tick` hand back T1..T16, the page LEDs and TRIG (ownership and the host's last 34 / 2F kept,
repainted after). `pick_view` walks the view list; a key reads it itself (`pick_key`), so the first trig after a BANK or menu key
is already stock's. The trigs, PAGE (SCALE's page count, the four menus' step page) and TRIG are stock's then, the page open or
closed. 0026's key books are not asked; the tick clears a BANK key left in them when no selection is open (none was found
stuck: `sq_emu.py bankbook`, BANK_A with NO YES RECORD PLAY STOP FUNC PAGE BANK_B in three orders). `rled_emu.py pick`.

## pgl: the page LEDs are 64..67, red only, and TRIG blue

1032 painted "page 1..4" on LEDs 43 42 41 40, the Digitakt's PAGE LEDs; on a Rytm they are the LFO / AMP / FLTR / SMPL keys'
(seen on the owner's unit; 1044's open point (b); probably also the "SMPL / FLTR / AMP stay lit" of pgb). The Rytm's
PATTERN PAGE LEDs 1:4 .. 4:4 are 64 .. 67:
- [code] PatternGridView's painter 0x4003c106..0x4003c1f2 walks page 0..3 over the OS's LEDs 0x70..0x73 with the count of
  pages, the page viewed and the page playing; the OS's LED table 0x40287b14 has 0x70..0x73 at entries 64..67.
- [code] It calls 0x400a05ca (LED, on, blink, level), which passes colour family 0 (red) always; the keys' setter 0x400a053e
  takes a family. Whether the parts are red only cannot be read from code: [inferred], as every value ever sent is red.
- [measured, rytm-emu, a pattern of 64 steps in GRID REC] the page viewed 0x0f, the others 0x04, the page playing, when not
  viewed, 0x04 and 0 by turns every two steps; PAGE steps the bright one 64, 65, 66, 67, 64.

So 2F's colours are shown as stock shows them (`pg_red`): a full colour 0x0f, white (the page playing) 0x04 / 0 by the master step's
bit 1, any other 0x04, an off one 0. LEDs 40..43 are never touched. TRIG's LED 38 (the OS's 0x40; stock lights it red on the TRIG
page) is blue 47 while the host's 34 is on the trig keys and its 2F names a page. Both go through 1032's overlay as five LEDs, with
pgb's second pass, which stays: it now covers these LEDs, with the selector bytes of groups 16 (0x30) and 9 (0x29).
`rled_emu.py pgleds`, `pgback`.

## nog: 3A 1 0 closes the page and leaves GRID REC

NO on the host's SEQ page closed the page only; seq mode stayed on. The host now sends `3A 1 0` for it: `leave()`, then
`rec_off()`: with GRID REC on, live record off (0x4003638a (grid object, 0)) and the grid object's toggle 0x40036304, the two calls
RECORD's handler makes (0x400418da..0x400418ea): the toggle also ends step record, lets held trigs go and tells the views. In step
record also 0x40036040, as RECORD's branch there (0x40041896) does. In live record GRID REC is off (RECORD would turn it on): only the
page closes. A 3A 0 0 after it in the same tick does not take it back. Nothing if the page is already closed. An older build reads the second byte only: it closes. `3A 0 0` is unchanged. `sq_emu.py recout recouts`.

sqn's RAM is in re/os/1.74.toml's [[data]] (`ostarget.py data 1.74`) and re/symbols.toml, with the two RECORD calls.

## The owner of a shared voice: the switch and the states (vo, 2026-12-22)

0025 design.md "The owner of a shared voice" has the whole; here: `vo_cmd` (the MIDI task, from `qp_cmd`: `5A 01 0F 0 / 1 / 4`, answered by the ack
ring) and `vo_tick` (the UI tick, last in `rui_tick`): the switch, and the states `2D 01 1A` with 40h set. The switch
stays on over a port drop, so the first tick after a short one brings the host up to date, before the hello (10 ticks later); a quiet link
clears it. Asked for by nobody it is a few compares a tick. A state is read, checked against 0025's `vo.raw` (a change that waits
is told by the interrupt, not here) and stamped with the block before the running one; an interrupt between the read and the send is the
host's business (it goes by the blocks). `rui_tick`'s two branch displacements that read as `cpushl bc` are gone (registry/cacr_sites.toml).

## PERF on the Sidecar's parameters: the amounts (prf, 2026-12-22)

SFX1 / SFX2 and SEND FX P2..P5 are played by the host, so a PERF macro has to move them there. The host gets the macros' **final amounts** and
the kit's depths and does the sum itself; the audio interrupt sends nothing for it.

**Where** (1.74 addresses). Stock keeps one amount a macro, 12 words at 0x8000e57c, and stores them in one place: `perf_amount` 0x400b9110 calls
0x4011f704, and nothing else does. All sources come through it: `macro_set` 0x400b2c6a (pads, QUICK PERF: the UI task), the CC path 0x400b0504, the
NRPN path 0x400b05d8 (the MIDI task), Overbridge 0x401035fc. The last one to write wins; nothing is added up. The target of that call (4 bytes at
0x400b9120) is `prf_amount`: stock's store, then the macro's mark. With ENCODER DEST = EXT stock stores nothing, and its own sound stands still
too. The MIDI output is no place to read it: with INT, the default, nothing goes out there.

**When.** `prf_loop` runs in the UI task's event loop, right before it waits for the next event (the target of its call of the queue's receive, 0x400a46fa, is
`prf_recv`), so after every event and 60 times a second at rest: one message with
every marked macro, so what one turn of QUICK PERF moves lands together. While more events are queued they go first, 50 ms at most. An amount
set by another task (a CC, an NRPN) is sent by that task at once if the gap has passed, as a busy project makes the UI task late. The gap is 20 blocks
(13 ms); a macro that leaves 0 or comes back to it waits 12 (8 ms). A sender that is busy keeps the marks for the next pass. `prf.in` lets one
task at a time build a message, or the one that read first could send last. The marks go before the amounts are read.

**What** (docs/HELLO-OPS.md "PERF"): `5A 01 0E <0 off | 1 on | 4 state>`, `2D 01 18`. All 12 after an on, a state ask, the port's return, a
change of the mute, and once 250 ms after the last change: a drop of the port for some ms can swallow a message in the sender's ring unseen. The
switch stays on over a port drop; a quiet link clears it. Not asked: the hook stores and returns.

`prf_emu.py`; `prf.isr` counts messages made at an interrupt level (never), `prf.stray` amounts that changed by another path (none known).

### The depths and a kit change

The kit's performance list (live kit + 1950, 48 x {depth 8.8, track, code, macro}) holds the entries on the Sidecar's 10 fields with their own lock codes (0029's
`sfu_codes`); stock's table for the audio interrupt takes a code it does not know as a word nobody uses. The host gets each kit's entries on them as a table (`2D 01 19`), **ahead of its use**, so
that a kit change needs two short messages only.
- `prf_look(k)`: kit k's list against the last look (a hash of the entries, `prf_sig`); a change gives the table another number (`prf_num`, 1..127, 0 none) and
  marks it. Looked at: the active kit each UI tick, two of the others in turn (a round 3.2 s; 8 a tick after a load or an on: 0.8 s), 0029's set of a depth
  at once (`prf_edit`), the end of a kit copy. The marked tables leave from `prf_loop`, one a pass, the active kit's first.
- `2D 01 1B` begin / end come from 0025's `sfx_block`, as only the interrupt knows which `0x20` is the first and the last of a new kit. Both count in its 4 messages a block.
  It sees a pattern's other kit itself. A load goes through the kit copy (kit_push, 1.74 0x4011f90a; core-ar2 has the first 8 bytes): `prf_push_a` (0x4011f912)
  asks for the begin and holds the end (`prf_kx.hold`), `prf_push_b` (0x4011f98c, after the PERF table's rebuild) looks at the list and lets the end go once a
  changed table is out. The mute is the kit's (its + 2495), so the end carries it.
- the end's kit and number once more 250 ms later, from the UI tick, as a state: it repairs a group a short port drop swallowed.

0029 lets a depth on the 10 fields be made, and draws its box, while `prf.on` is set (a host plays them), else as before.

**The way back.** Nothing new is stored: the entries are those core-ar2's lockable fields make (perfs of a 0.6.0 kit had them), and an older OS reads their code as
"None" and moves nothing.

**When the switch goes off** (`OP_LEASE`, prf's and vo's): a host that knows the op asks for it at every hello, at once and six times in 3 s. If none comes within 4 s of a hello,
another host is on the cable, one that does not know it: off, and 0029 refuses the depths again. It counts from the hello of a link that is up, so drops do not run it
out: with one every few seconds each hello starts it again. After a drop the amounts and the kit go at the port's return, the tables with the ask at the hello to come; a drop too short for a
hello (only 0025 saw it) brings the tables too. `prf_emu.py prflease prfblips`.

**Known limits, accepted.** A change of a kit's table is found by a 32-bit hash of its entries: two tables with the same hash would pass as one until the next change or ask. The number
goes round after 127 changes. Between a depth's change and its table (one UI pass) a kit change can name a number the host has not got: it then plays that kit without depths until the
table comes, some ms later. Stock writes the kit's mute (0x8000ed74) in the kit copy's tail call, after `prf_push_b`; an end
sent in between carries the old mute until the UI loop's next message with flags (one pass; at the latest the state 250 ms later).

## The freeze probe: where a running task is (2026-12-23)

A UI task that loops was reported as `4E 01 1 <s>` with nine zero words: the probe knew the pc only of a task that had been switched out
(TCB + 72). Now a RUNNING task's words are the interrupted PC and up to eight return addresses, nearest caller first. The message, its
length and its rate (2.05 .. 2.22 s after the last tick, then every 4.95 s) are as before; a host that prints the nine words needs no change.

- **The PC.** The audio interrupt (1.74 0x4011fb66, `linkw %fp,#-180`) runs on the interrupted task's stack, so its exception frame is at the
  interrupt's a6 + 4, the PC in the long after. `rui_render_in`'s stub writes a6 to `fp_a6` on its way to `rin_slow`, before any compiled code of ours. Up to there a6 is the
  interrupt's [code, r32's image]: 0x4011fb6a saves the registers, 0x4011fb6e is core's `core_render_in` (0x47b4818a: a2 for its table, d1 / a0 / a1 saved), and the handlers before
  ours are C or asm functions that keep a6. Checked at every look: format 4..7, vector 191 (forced on INTC1 source 63), SR's supervisor bit
  (`(w & 0xcffc2000) == 0x42fc2000`), a PC that is even and in the OS's code or the mods' area; else the words stay 0. The first version searched upward from its own frame
  and took a false match in the dead slots of the interrupt's 180 bytes, where the task's older frames lie (the review: 1 of 120 blocks).
- **The callers.** Above the frame, at most 192 longs of the task's stack are read; a long counts when it is even, points into the OS's
  code or the mods' area, and a `jsr` (every form) or `bsr` (.b .w .l) ends right before it. A stale return address left in a dead local can be among them.
- **Another interrupt.** When the frame's SR has a mask level, the audio interrupt cut into another interrupt or a masked stretch: the
  look is given up and the next one (0.17 s) tried, at most 6 times (`fp.spare` counts them; cleared when the UI ticks).
- **What "running" proves.** Only that the UI task was the current one (0x42f67924) at the look. A task of a higher priority that spins
  or an exhausted CPU below the interrupts reads otherwise: the first as "blocked" with the PC the UI task was cut off at, the second as "running" with PCs that
  differ from report to report. A loop shows the same few PCs and the same callers in every report.
- **Cost.** `fp_check` runs only past `FP_LOOKS`, and `fp_where` is not inlined, so `rin_slow` (every 256th block, and the blocks after a
  panel message) saves as many registers as before (7) and does nothing new while the UI task ticks. Stuck, at most 194 longs are read
  once in 4.95 s. The stub's store of a6 is on the way to `rin_slow` only.

Tests: `sq freezeprobe` (the forced loop's PC in `rui_tick`, a caller in the stock UI loop, in every 4E; 0 on the build before); `sq freezeframe` (a loop that keeps false
frames dead below its stack and moves its stack depth, a report at every look: every PC in the loop, its callers by `bsr.l` and both indexed `jsr`; a core or a compiler that touched
a6 before the stub would fail here); `sq freezeport` (stuck with the port down, then up).
