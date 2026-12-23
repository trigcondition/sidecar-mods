# 0031-remote-keys: analoghealth's remote keys and USB diagnostics (design, 2026-10-27, on OS 1.73; fixes 2026-10-28; OS 1.74 dev build 2026-11-19, section 8; Phase 2, section 9; fixes, section 10)

For Sidecar 0.3.0. [Iced-Cream's analoghealth](https://github.com/Iced-Cream/analoghealth) (commit 3f71979,
2026-10-26), which ports [irpina's digihealth](https://github.com/irpina/digihealth), gives the Rytm MKII on OS
1.74 a USB diagnostics channel and remote keys. This mod is the same firmware side on **our OS 1.73**, so that
analoghealth's own client - `tools/analogusb.py` (`cfw`, `stats`, `peek`, `keys`, `turn`, `pad`,
`padcap`, `padplay`, `watch`) and `analogrun.py` / elkbench on top of it - drives our Rytm. That is what lets an
agent run a hardware test plan, with the user's approval per run. The client runs as published except for one
line of its key table (section 4.2), which `tools/rkeys_client.sh` changes in its copy.

Both projects are GPL-2.0-or-later, as this repository is (the user's decision, 2026-10-27; the root LICENSE
arrives with the elek-bundle branch). Their copyright and attribution: `NOTICE`.

Tags: **[doc]** analoghealth's docs, not re-checked here; **[measured]** run here (both stock images, or the
emulator), 2026-10-27; **[inferred]** reasoned, not shown. Nothing was flashed; no device was contacted.

## 1. What it does

- **The channel**: SysEx `F0 00 20 3C 7D 00 <pack7: u16 seq, u8 cmd, args> F7` on USB (interfaces 2 and 4) only,
  answered on USB through the OS's SysEx sender. Device byte 0x7D is used by no Elektron machine, so a stock OS
  ignores it. Byte for byte digihealth's / analoghealth's protocol (`docs/REMOTE-KEYS.md`, `docs/PADS.md` there).
- **Diagnostics, read-only**: HELLO (channel 1, seconds since boot, the name) and STATS (the 96-byte snapshot
  once a second: render ticks, the longest render, renders, idle ticks, idle ticks inside renders, the heap by a
  validated walk of its buddy lists, faults, the top order, free sample memory, free blocks per order) always;
  PEEK (up to 1024 B of DDR 0x40000000-0x48000000 or the SRAM 0x80000000-0x80010000; never the peripherals) only
  while REMOTE KEYS is ticked (section 4.7).
- **Remote keys** (key revision 5): CAPABILITIES, OPEN, ACTION (PRESS with a 1..2000 ms lease, RELEASE, TAP of
  1..250 ms, TURN), STATUS, CANCEL (CAPABILITIES names product 3, OS 1.73); the 78 panel keys by their OS key codes (`ah/keys-ar2.def`; the panel slot of
  each from the unit's own table at run time), 128-bit key maps; TURN of encoders A..H and LEVEL as raw counts,
  one message a UI tick; up to four keys held at once, each on its own lease.
- **Pads** (pad revision 2): PAD CAPS, CAPTURE, CAPTURE READ (the last 512 bytes the panel sent, timed),
  PAD RUN / PAD NEXT (scripts of strike, pressure, release and key messages, played from the audio interrupt
  into the OS's own panel parser, so a pad sounds and sends aftertouch as a hand on it does). A script runs under
  the pad lease (section 5): it ends and lets go when its host goes quiet for 2 s.
- **SETTINGS > REMOTE KEYS** (the row after SYSTEM): unticked, every key and pad command, CAPABILITIES included,
  is answered "remote keys are off" (status 6), PEEK too, and the next UI tick lets go of every key the computer
  holds and stops a pad script. **Unticked at every power-on** (section 4). HELLO and STATS answer either way.

## 2. How it is built

- `area = "elek"`: the code lives in elekloader's DDR area (0027; the caves are full). the first remote-keys build: the area holds
  85 168 B with 45 904 B spare; 0031 is 7 292 B of .run and 7 140 B of .bss [measured, the build's map]; the second remote-keys build
  (the review fixes) adds about 200 B.
- `ah/`: analoghealth's C and assembly **unmodified** (`core_candidate.c/.h/.s`, `remote_keys.c/.h/.s`,
  `remote_pads.c/.h/.s`, `keys-ar2.def`). `rk.c` includes the three C files as one translation unit for the
  Rytm (`RK_PRODUCT 3`, `RK_OS_MINOR 73`) and adds the pad lease (`rk_lease_receive`, `rk_lease_tick`, which
  diag.s and ev_tick call in place of `rk_receive` / `rk_tick`; they reach remote_keys.c's statics because it is
  one translation unit). `diag.s` is analoghealth's `sysinfo.s`, ported (its head
  lists each change), and sets the `KEY_*`, `PANEL_*` names the `ah/` glue uses from `re/symbols.toml`.
  `build.sh` makes `stub.s` from the three (m68k-elf-gcc -mcpu=5475 -Os, as 0026 and 0030).
- **core-ar2 events**: `ev_settings` (the row, through `core_additem`), `ev_tick` (`si_tick`: the snapshot once a
  second; `rk_lease_tick`: the pad lease, then the key mailbox, at about 20 Hz), `ev_render_in` (`rp_render`: the pad player, 1500 times a
  second; `si_render_in`), `ev_render_out` (`si_render_out`: render time). The ev_tick table now has six
  subscribers; elekloader's collections have no fixed count (the `4` in core-ar2's mod.json is the entry size).
- **Four registry detours** (registry, the 0031 block): analoghealth's four sites, each a `jmp` into the area
  that re-emits what it displaced and rejoins, guarded by `expect`:

| site (1.73) | displaced | entry | role | 1.74 (analoghealth) |
|---|---|---|---|---|
| 0x40000438 | `move.l #0xffffdfff,%d0` | `ts_det` | idle time, at the context switch | 0x40000438 (jsr site) |
| 0x40083d98 | `lea 0x401d7b6e,%a3` | `sx_det` | the channel, in the SysEx router | 0x40083e04 (jsr site) |
| 0x40081d40 | `lea -76(%sp),%sp; movem.l` (8 B) | `core_panel_buttons` | the input bridge on the button driver | 0x40081dac |
| 0x40082084 | `lea -28(%sp),%sp; movem.l` (8 B) | `panel_rx` | the pad log and the pad player's busy flag | 0x400820f0 |

  analoghealth makes the first two elekloader `jsr` sites; as `jmp` detours the stack holds no return address,
  so `ts_det` reads the outgoing task's resume PC at 4(%sp), not 8(%sp). verify.py checks each re-emit and rejoin.

## 3. The 1.73 addresses and their evidence

`re/symbols.toml`, block "0031-remote-keys", has every address with its status and note. Method [measured]:

- **Code and image data**: analoghealth's 1.74 address (`ar174.inc`, `mod.json` defsym and guarded_sites; each
  guarded site's stock sha256 matched 1.74 stock `cb0f99d6...` first) translated by the measured 1.73<->1.74 map
  of rytm-mods `re/port-1.73-to-1.74.md` (main branch), and accepted only when the 48 bytes around the 1.73
  address equal those around the 1.74 one, every difference a 4-byte operand that is itself an image address
  translating by the map: 0 unexplained bytes for all 29 checked.
- **The compiled C calls the stock `memcpy`** (0x40098b54, verified; the struct copy in `let_go`), so `memcpy` is
  in mod.toml's required symbols.
- **RAM**: did not move. Every literal reference in 1.74 code sits, translated, at a literal reference to the
  same address in 1.73, the same count in both (panel_key_state 6, ui_event_queue 12, heap_mutex 8,
  settings_checkboxes 24, rtos_current_tcb 22, rtos_idle_tcb 2).
- **Read in the 1.73 disassembly** ("verified"): the context switch handler around 0x40000438 (which registers
  are live; nothing branches into the 6 bytes), the SysEx router's registers at 0x40083d98 (a0 = a1 = message,
  d1 length, d2 interface; the loop rejoins at 0x40083d9e), the button driver (called from the panel parser at
  0x40082162, its `lea 0x418d1340`), the panel parser (registered by `pea 0x40082084` at 0x40100714) and the
  encoder input (called from it at 0x40082172); and (2026-10-28) panel_rx_idle (tested at 0x40082092, cleared at
  0x400820a8), the idle task (its spin `bra.s .` at 0x40100a12; its TCB 0x419b2324, task_create's argument at
  0x40100a3a), sysex_send (chunks of at most 144 B through 0x4008575e, each taking the MIDI mutex on its own) and
  the UI event queue (below). The rest is "inferred": the translation, with analoghealth's reading of 1.74.
- **The UI queue's count and capacity** (the guard that keeps injected keys from overflowing the UI's events):
  0x41943f54 is an RTOS queue. queue_send 0x400013b2 writes at buffer +20 index +24, masks the index with +16,
  increments +4 and posts +8; queue_recv 0x40001444 waits on +4 and decrements it [code]. In rytm-emu (the first remote-keys build,
  `dtboot --watch 41943f58` with a DOWN press, 2026-10-28) every write of +4 came from 0x400013ea (+1) or 0x40001492
  (-1), and +16 reads 0x3ff [measured]. So word [1] is the events waiting and word [4] + 1 the capacity (1024),
  as analoghealth reads them: it injects only while 16 or fewer wait.
- **The emulator agrees** [measured in the emulator, first remote-keys build]: STATS gives 1500 renders a second at 132.001
  MHz, CPU 51 %, DSP 48.7 %, heap 13.22 MB free with no fault, 64.00 MB of samples free (analoghealth's 1.74
  figures in the same emulator [doc]: 51 % / 49 %, 13.26 MB, 64.00 MB); `watch` finds all 78 keys in the slot
  table through `panel_key_table_ptr`; pad strikes come out as MIDI notes at the predicted velocity, so
  `pad_threshold` reads 10.

| name | 1.73 | 1.74 | status |
|---|---|---|---|
| context_switch_mask (site) | 0x40000438 | 0x40000438 | verified |
| button_driver | 0x40081d40 | 0x40081dac | verified |
| panel_encoder_input | 0x40081fca | 0x40082036 | verified |
| panel_receiver | 0x40082084 | 0x400820f0 | verified |
| sysex_router_hdr (the lea at 0x40083d98) | 0x401d7b6e | 0x401d7e1e | verified |
| panel_key_state | 0x418d1340 | same | verified |
| rtos_current_tcb | 0x42f67924 | same | verified |
| panel_rx_idle | 0x40285600 | 0x40285960 | verified |
| panel_key_table_ptr | 0x40285610 | 0x40285970 | inferred |
| pad_threshold | 0x40285624 | 0x40285984 | inferred |
| heap_cb | 0x40285830 | 0x40285b90 | inferred |
| ui_event_queue | 0x41943f54 | same | verified |
| heap_mutex | 0x418f1350 | same | inferred |
| settings_checkboxes | 0x419f0910 | same | inferred |
| rtos_idle_tcb | 0x419b2324 | same | verified |
| rtos_idle_wait_pc | 0x40100a12 | 0x40100a7e | verified |
| sample_mem_free | 0x4009cfb6 | 0x4009d022 | inferred |
| sysex_send | 0x400859ac | 0x40085a18 | verified |
| mutex_lock / mutex_unlock | 0x40001124 / 0x40001246 | same | inferred |
| std_string_ctor | 0x401bcd4c | 0x401bcff0 | inferred |
| view_invalidate | 0x40078514 | 0x40078580 | inferred |
| bitmap_blit | 0x40071674 | 0x400716e0 | inferred |

DTIM0's counter (0xFC07000C, the 132 MHz time base) is started by core-ar2's boot [doc, 0027 design.md].

## 4. Deviations from analoghealth

1. **REMOTE KEYS is OFF at every power-on** (analoghealth: on). On our unit the Pi hosts the Rytm's USB, and
   another device on that USB path must not be able to press keys unless the user ticked the row since the last
   power-on. `rk_off` is initialised data (1) in the area, which core copies at every boot; analoghealth keeps it
   in `.bss` (0, on). A test plan starts with the user ticking SETTINGS > REMOTE KEYS (GLOBAL, eight DOWNs, YES,
   or RIGHT on the row). rk_emu reboot: after a power cycle it is off again.
2. **CAPABILITIES names OS 1.73** (`RK_OS_MINOR 73`), the truth; analoghealth builds name 1.74. Its client
   accepts the Rytm only as (product 3, OS 1.74) (`tools/keymap.py` PRODUCTS, checked in `RemoteKeys.__init__`).
   `tools/rkeys_client.sh` copies analoghealth's client and changes that one entry in the copy to (1, 73); the key
   codes, the panel table's shape, the encoder count, the protocol and the pad velocity curve are the same on 1.73
   [measured: keys-ar2.def's codes all found in 1.73's table; velocity 100 -> note velocity 0x64]. **Suggested
   upstream** (analoghealth): accept (3, 1.73) in `PRODUCTS` - e.g. a set of OS versions per product, with
   `keys-ar2.def` for both - so 0031 works with an unpatched client; until then the one-line copy patch.
3. **No SYSTEM INFO row and no top-bar readout.** Only the REMOTE KEYS row. STATS' overlay flag (2) stays clear
   (the client prints "(SYSTEM INFO off)"); the figures are all there. Keeps 0026's screens and the header ours.
4. **`watch` needs 0031's addresses.** The client reads KEY_STATE and KEY_TABLE from the `mod.json` of the
   checkout it runs from (1.74's). `tools/rkeys_client.sh ANALOGHEALTH DEST` makes a client folder: a copy of
   analoghealth's `tools/` (with 4.2's line), its key files, and `client/mod.json` with the 1.73 pair. Every other command
   needs no address. As in analoghealth, `watch` asks CAPABILITIES first, so it too needs REMOTE KEYS ticked.
5. **The task-switch and SysEx hooks are registry detours**, not elekloader jsr sites (section 2).
6. **The SysEx hook sits behind 0022's router**: 0022's `looper_router` takes the router's entry and passes
   everything that is not `F0 7D 52 54` on; 0031's detour is 0x2c further on, so both see their own messages.
7. **PEEK only while REMOTE KEYS is ticked** (analoghealth: always). PEEK reads all of DDR, projects and samples
   included, so with the row off any USB host gets status 6 for it; HELLO and STATS (figures only) stay always on.
8. **The pad lease** (section 5): analoghealth leaves a pad script outside the 2 s lease (up to 10 s, plus up to
   three queued scripts).
9. **The heap walk is bounded to the heap**: a free-list index whose block would end past 1 << top order units
   (16 MB on 1.73 [measured]) counts as a fault and ends that list; a top order past 30 walks nothing.
   analoghealth's walk checks alignment and the size word but follows any index.

## 5. With 0026, 0022 and the rest

- **Remote keys are panel presses** to the OS: the bridge ORs the computer's bits into the panel's state and
  calls the stock button driver, which makes every key event, repeat and release, so core-ar2's `ev_key` - and
  0026's `rui_key` behind it - sees remote keys exactly as panel keys (its catch mask, TRK + YES, seq mode).
  TURN goes through the panel's encoder input, so `ev_enc` / `rui_enc` see it too. Remote pads go into the
  panel's own parser. Nothing in 0026 had to change, and 0031 claims no 0026 site or message.
- **0026's catch mask**: a remote key 0026 catches goes to the Sidecar, as a panel key would, and the OS never
  sees it (rk_emu catch: a remote DOWN with the page open gives the Sidecar the same 31 reports as a panel DOWN).
  The key protocol still reports the action **completed**: "completed" means the button driver took the
  transition. The protocol has no "caught" status (its reasons are 0..6, and analoghealth's client rejects any
  other), so a client that needs to know reads the screen, or asks 0026's host.
- **Physical keys win - for presses**: a key the panel holds cannot be taken (status 5, physical overlap); a panel
  press of a key the computer holds survives the computer's release. Both measured in the emulator (rk_emu watch,
  survive). The other way round there is no event: while the computer holds a key, a panel press and release of
  it change nothing the OS sees (the merged bit stays set), so that release waits for the computer's release or
  its lease (2 s at most).
- **0022 keys=0** in our builds; keys=1 hooks the key dispatch, which 0027 refuses anyway. No overlap with
  0022's router patch (0x40083d6c..71) or with core-ar2's eight sites (layout.py, verify.py).
- **The lease**: a PRESS is a lease of at most 2 s; the first to run out lets go of every held key; an accepted
  action not done in 2 s expires. A host that vanishes without CANCEL leaves nothing held after 2 s (rk_emu
  lease: FUNC up 2.5 s after the client's port closed).
- **The pad lease** (0031's own, rk.c; review M2): a pad script (PAD RUN, PAD NEXT) may run longer than 2 s, so it
  is not on the PRESS lease; instead it expires once the session's host has sent nothing naming the session for
  2 s. The player then lets go of every pad and pad key and drops the queued scripts, as a CANCEL does. A live
  client keeps it going: analogusb.py asks STATUS every 20 ms while a script plays, and PAD NEXT while its queue
  is full (rk_emu padlease: a client's 4 s pad held about 4 s; a host gone during a 5 s CP script, an SD queued:
  CP let go about 2 s after the host's last word, SD never sounded). Unticking REMOTE KEYS lets go at the next UI tick (rk_emu
  off: within 0.3 s). Deadlines are checked in the UI tick, so a stalled UI task delays them [doc].
- **Cost** [inferred]: the context-switch detour adds about 15 instructions to each task switch; the render
  handlers a few each, 1500 times a second; the pad player returns at once when idle. analoghealth measured
  nothing worse on hardware [doc].

## 6. Tests

- `tools/emu/rk_emu.py TAG all` (in build/suites/run.sh as `rk`): analoghealth's `analogusb.py` (rkeys_client.sh's
  copy) against the emulator's `--usb-midi-tcp` (the client takes `--port tcp:HOST:PORT` itself:
  `tools/midisock.py`). Needs `RK_EMU_BIN` (an emulator `rytm` build with --usb-midi-tcp and --din-midi-tcp),
  `ANALOGHEALTH`, `RYTM_EMU` (its led.img card); `catch` also `RYTM_TEENSY` and `tools/emu/us_base.sh TAG`.
  - diag, settings, funcplay, turn, pad, watch, lease, survive, off (2026-10-27);
  - review M4 (2026-10-28): malformed (no F7, non-canonical packing, a short ACTION, a truncated group, a command
    with its high bit, a 1990-byte body; HELLO afterwards), peekrange (both ends of DDR and the SRAM, 0 / 1024 /
    1025 bytes, 0xFFFFFFFF, the peripherals), catch (0026's mask), reboot (off again after a power cycle),
    leftright (the row's RIGHT / LEFT), untickturn, untickpad (BD let go within 0.5 s of the untick), padlease.
- **the second remote-keys build, 2026-10-28/29: ALL PASS, 98 checks** alone; inside `run.sh -j 4 the second remote-keys build` every rk test passed except
  `off`, whose old version read the key state by PEEK after the untick (refused now, L3) - rewritten, it passes.
- the first remote-keys build, 2026-10-27: ALL PASS, 52 checks alone and inside `run.sh -j 4`.
- The other suites, `run.sh -j 4 the second remote-keys build` (RYTM_TEENSY the Sidecar firmware's checkout, MENU_PREV the build without 0031): cu, frz, fxin, mrep,
  pc, rui, sfu, sfx, sp, sv, td, us ALL PASS; bk 275 PASS / 0 FAIL, its last test (dspold) needs an OLD_TAG build
  absent here; rled: only the two stockupkeys CLASH checks that fail on the build without 0031 too (pre-existing); sq: `fetch`
  (below). the build without 0031 = the same build without 0031, byte-identical to rui1051's a5058810....
- **sq fetch** (the stock pattern dump while playing) fails on the first remote-keys build and the second remote-keys build with the request at 500 M and
  passes at 480..560 M (9 of 10 timings); the build without 0031 passes at all 11 [measured]. The dump is cut where 0026's
  once-a-second `2D 01 09` POS lands inside it: 0026's UI-tick `send()` takes the USB MIDI mutex but does not
  check the sender's SysEx state (its interrupt path, `isr_send`, does), and stock sysex_send gives the mutex back
  between its 144-byte chunks. A latent 0026 race (review M1, fixed on rui1052) whose window 0031's timing moved
  onto that request time; 0031 sends nothing there. 0031's own replies over about 110 B are multi-chunk too, so
  the same fix protects them.

## 7. Status

`built`, emulator only. Nothing here is hardware-verified, on 1.73 or on 1.74. The 1.73 gates below are history (the
1.73 build is not used any more); the gates for the 1.74 dev build are:

- an explicit go for a flash, after the 1.74 equivalent of the 1.73 DIN recovery is proven: the stock 1.74
  image (stock/Analog-Rytm_MKII_OS1.74.syx) restored over the bootstrap from a device that has this build on it, in the
  emulator first, then once on the unit (docs/HAZARDS.md "Verify before flashing, every time");
- a rehearsal of this very .syx in the emulator (`rk_emu.py TAG all`, `suites.py TAG --changed BASE`, the full
  suites once), verify.py PASS on the exact .syx, and a test plan that ticks REMOTE KEYS first;
- **no build before Phase 2 is a flash candidate** (2026-11-19): the first four builds still carry the 2026-10-29 freeze
  suspects (open item 7p): ts_det, STATS' heap-mutex lock from the UI task once a second, the always-installed
  masked-interrupt detours, and `locate()` (about 6.9k iterations on the first key request, interrupts masked). Phase 2
  (the off path a first-instruction test, ts_det / STATS / heap walk removed, zerocost / noidle / refuse tests) comes
  first.

## 8. The OS 1.74 dev build (2026-11-19)

0031 was revived as a dev-only mod on the 0.5.x line, OS 1.74 only. Sections 1..7 describe the 1.73 build;
this is what changed for 1.74.

- **Built in the port only.** The sources stay written against 1.73's addresses; `tools/ostarget.py port 1.74`
  translates them (all four detour sites and every symbol sit in unchanged segments; the registry and re/os/1.74.toml
  already hold the 1.74 expect hashes). diag.s refuses to assemble in the 1.73 tree (`.error` on `os_minor - 74`:
  tools/symbols.py writes `os_minor` (73 or 74, from re/symbols.toml [meta] target) into build/os_minor.inc, which only
  0031 includes (build.py copies it beside a source that asks): the OS is asked by name, not by an address that
  happens to differ, and no release elemod gets a new symbol; review L3), and tools/rkeys_client.sh refuses the 1.73 tree too
  (L4).
- **CAPABILITIES and HELLO name OS 1.74** (rk.c RK_OS_MINOR 74), so analoghealth's client runs unmodified;
  tools/rkeys_client.sh copies it as it is and writes the copy's mod.json (KEY_STATE, KEY_TABLE for `watch`) from the
  tree's re/symbols.toml: 0x418d1340 and 0x40285970 on 1.74, analoghealth's own values. client/mod.json is gone.
- **The dev set** (superseded by section 9): `RUI_DEV=1 tools/build_rui.sh TAG` in build/os/1.74: the rui set with 0031, without 0028-elek-hello
  and 0030-fx-in (0022 fxin=0). With them the elek area is 764 B short for 0031 as built (.run 7480 B, .bss 7144 B);
  without them 276 B spare (14924 B before 0031). The build allows a per-dev-tag set of the mods under test.
- **Never in a release** (2026-11-19: one enforcement point was not enough, and a dev bundle looked
  like the release):
  - tools/build.py: any `--elek-bundle` with 0031 in it is versioned `<VERSION>-rkdev` (so its file is
    rytm-sidecar-<VERSION>-rkdev.elemod), its title starts "DEV BUILD, NOT A RELEASE" and so does its description;
  - HELLO's name says "DEV BUILD" and STATS' flags carry 0x10 (diag.s). CAPABILITIES cannot say it: the unmodified
    client takes exactly 28 bytes there and every field in them is checked (tried: a 29th byte makes `keys` refuse);
  - tools/release_check.py fails a release whose bundle was built from 0031, names it, carries `rkdev` in its version
    or an elemod's name, has a site on one of its registry claims, whose MAIN OS is not stock at those claims, or
    whose claim has no stock hash to check (L1);
  - tools/combine_release.py (and so `make release-assets`) refuses a folder whose bundle is not readable JSON or that
    release_check.dev_only_problems flags (the metadata part: no MAIN OS needed). Tests: test_release_check.py,
    test_combine_release.py, test_build_excludes.py (DevBundle), test_ostarget.py (os_minor).
- **Tests**: tools/emu/rk_emu.py (OS 1.74 expectations) plus five cases in sq_emu.py's dtboot harness: peekloop
  (PEEK 1024 B forty times while 0026's link is up and playing; every reply whole, POS reports out, no SysEx
  inside another: a smoke test only, see dumprace), dumprace (the test with teeth against 0026's SQ_SYSEX
  wait: a stock pattern dump asked for at 430..470 M while playing must come whole; it is cut at 450 M on a scratch
  build with the wait patched out), uplr (0026's fk: remote UP + RIGHT / LEFT give 49 1 1 16 / 15, as the panel's), nohold (0026's NO
  hold-back with a remote NO: alone, + LEFT, + PLAYMODE's kit reload), funcupdn (the UP / DOWN rule, masks ==
  func_masks, with a remote FUNC held; its "mask" and "alone" cases also watch the OS's key state byte of DOWN, so
  an accepted action that is never delivered fails them, L6). The end-of-case stuck-key check reads 0026's books,
  0031's masks / synthetic / held and the OS's key state. `rk_emu.py TAG all` is the gate.
- Until Phase 2 (section 9): ts_det, STATS and the heap walk were still in, the detours took the masked path always,
  and REMOTE KEYS was OFF at power-on.

## 9. Phase 2 (2026-11-19): slim, an off path, ON at power-on

The decisions of 2026-11-19 (A2 for the first dev flash; DEV elemod defaults REMOTE KEYS ON) over the
revival plan's Phase 2. Sections 1..8 still describe the rest; this supersedes them where they differ.

- **Gone**: ts_det and its registry detour at the context switch (0x40000438 is stock again), si_tick, si_render_in /
  _out, the STATS snapshot, the heap walk and every RTOS / heap symbol (mutex_lock, heap_mutex, heap_cb,
  sample_mem_free, rtos_*). STATS still answers (analoghealth's client asks it): its header alone, flags 0x10 (DEV
  BUILD) without 1 (valid), its seconds field the count of STATS replies (analoghealth's `stats N` waits for that
  field to change; with a 0 it hung), the other 88 bytes of figures zero. HELLO's seconds field is 0. No overlay row
  ever existed.
- **A2, the off path** (rk.c): the detours stay installed (A1, installing them at run time, waits for the CPU-offload
  `code_set` soak). Their entries are rk_buttons and rk_panel_rx: with REMOTE KEYS unticked (and, for the buttons, no
  remote key in that group; for the receiver, no CAPTURE and the pad player idle) they call the stock driver /
  parser and no interrupt mask, core_panel_buttons or panel_rx; rk_buttons also writes 0031's own physical[]
  (the panel's mask, so a later tick merges from the right state). rk_lease_tick returns at once while
  unticked and nothing of a session is left to undo (no cleanup, no accepted action, no held, tapped or owned key, no
  pad down or playing), so rk_tick and its lock do not run. Ticked, the full analoghealth path runs as before.
- **ON at power-on**: rk_off is initialised data 0 (dev builds only; release builds never contain 0031). The row
  unticks it; a cold boot ticks it again.
- **Area**: the reply is built inside the send buffer (rp at tx+156, packed forward; diag.s states the bound), 1044 B
  less .bss. With section 8's numbers gone, 0031 takes 7086 B of .run and 5868 B of .bss (12954 B); the full rui set
  (0028-elek-hello and 0030-fx-in back in, 0022 fxin=1) leaves 928 B of the area spare with it, and RUI_DEV=1
  builds that set again.
- **Tests** (rk_emu.py): zerocost (unticked: panel presses reach both detour sites, and nothing of core_panel_buttons,
  core_keys_lock, panel_rx or rk_tick runs; ticked again: they do), noidle (0x40000438 stock, no ts_det / si_* /
  stats symbol, no jsr mutex_lock, heap_mutex or context-switch rejoin in 0031's code), defon (CAPABILITIES, PEEK and
  PAD CAPS answer at power-on with no panel walk), devmark (a non-bundle build's 0031 elemod is versioned
  -rkdev and titled DEV BUILD), dumpcal (not in "all": run on the scratch wait-out build of a tag, it fails if
  dumprace's sweep no longer hits the race window). The walks that ticked the row now untick it (TOGGLE).
- **A1's `refuse` test** (a refused install leaves the site stock) is not written: under A2 nothing is installed at
  run time; the stock bytes at each site stay checked at build time (registry expect hashes, verify.py).

## 10. Fixes (2026-11-19)

- **M1, the button driver unmasked beside the pad player** (rk.c rk_buttons): the off path also requires
  pad_state == RP_IDLE, as rk_panel_rx does. The panel receiver is the UART8 interrupt (level 3); the audio interrupt
  (level 5, rp_render) calls the stock driver for a pad script's key events (type 0, rk_pad_key -> core_keys_set)
  and for release_all's releases, so while the pad player runs or releases, the panel's call goes through
  core_panel_buttons at IPL 7 and cannot be cut into. pad_state cannot leave RP_IDLE while the panel interrupt runs
  (only rk_receive, in the USB task, starts a script). Test: rk_emu `offpad` (unticked, the pad player held in a
  release it cannot finish by a poke, panel keys: core_panel_buttons as often as the driver's site).
- **The reply buffer's bounds** (diag.s, rk.c): diag.s refuses to assemble when pack7 could overwrite reply
  bytes it has not read (the last group's k + 6 not below RP_AT) or when the packed reply, its header and F7 do
  not fit in tx (tools/test_rk_buffers.py assembles the block with breaking values). diag_rx passes the reply's room
  (RP_BYTES) to rk_lease_receive, which answers 0 (not a key request: diag.s says "unknown command") rather than
  call rk_receive with less room than its largest reply (PAD LOG: 4 + 9 + 6 x RP_READ_MAX = 253 B); rk_receive
  itself stays analoghealth's, unbounded.
- **locate() outside the lock**: rk_lease_tick calls locate() before core_keys_lock, so the first UI tick
  after a boot (REMOTE KEYS on) builds the key map with interrupts unmasked; rk_tick's own call returns at once.
  locate() only reads the stock key table and writes the key map, which nothing reads before `located` is set; a
  concurrent call from rk_receive (the USB task, also unlocked, as before) writes the same values. Test: rk_emu
  `locatefree` (located poked to 0, a status line every 1 k: no line in locate at IPL 7; an earlier build had all of them).
- **The full path while unticked**: rk_emu `offheld`: a remote key held in a group (synthetic, poked) sends a
  panel key of that group through core_panel_buttons, and CAPTURE (not gated by REMOTE KEYS) sends the panel's
  bytes through panel_rx, which logs them. A scratch build without those two conditions fails both.
- **STATS without figures**: analoghealth's client prints STATS' zeros as readings ("heap free 0.00 MB",
  "no renders this second"; analogrun's "CPU 0.0 %") and reads no flag but the valid bit, which it does not print.
  The client is analoghealth's and runs unmodified (section 4), so: STATS' flags stay 0x10 without the valid bit
  (rk_emu diag checks them), HELLO's name says "DEV BUILD, STATS: no figures" (what `cfw` prints; rk_emu diag checks
  it) and tools/rkeys_client.sh says so when it makes the client folder. A hardware test plan must not read `stats`
  on this build.
- **The pm harness**: tools/emu/pm_emu.py `teeth` keeps a negative control (stock's jsr lfo_block
  poked back at pmo_lfo_det's site: offset and ramp must FAIL, every read outside the stage), and align() measures
  the stage over 16 audio blocks (was 2) and prints the margins.
- **The off path**: section 9 and rk.c say that the off path also writes physical[].

### Open items

- **SysEx from other sources** (Phase 2 review, open question, low confidence): does the Pi forward SysEx from other
  sources (a USB MIDI controller, the network) to the Rytm's USB port? If so, F0 00 20 3C 7D 00 from those reaches
  0031 (keys, PEEK of all DDR) without the bridge token on a default-ON dev build: the Rytm side has no token, and
  REMOTE KEYS is ticked from power-on. To be answered on the Sidecar side before a dev flash is used with other
  MIDI sources attached (not decided; a stopgap would be to untick REMOTE KEYS when the bridge is not the only
  source).
