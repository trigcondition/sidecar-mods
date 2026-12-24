# Hazards

## The bootstrap is the only net - do not touch it

Section 2 of the container is the bootstrap: 42,302 B of ColdFire loaded at
0x07020000. It draws the STARTUP menu and implements the DIN-MIDI OS UPGRADE that
does not depend on MAIN OS. It is the reason a bad MAIN OS is recoverable.

Nothing in this project writes to it. `tools/verify.py` asserts that the bootstrap
section extracted from our rebuilt `.syx` still hashes to
`1b8d3b7288df118512740ac7c59d8dd9f71f44e6633a29628bcb068d756e2ed8`, and fails the
build if it does not. Keep that check. A mod that needs the bootstrap changed is a
mod that removes the ability to undo itself.

The one moment the net is genuinely down is Elektron's own bootstrap upgrade, which
runs on the first restart after some OS updates and rewrites that section. Do not
cut power there.

## The net has to be proven on the unit first

That the bootstrap's menu comes up after a bad MAIN OS is inferred from the image,
not seen on this unit, and its OS UPGRADE needs DIN MIDI and Transfer's legacy
mode. Before any modified image: back up, then do one full DIN legacy reflash of
stock 1.73 through FUNC + power > STARTUP MENU > 4 OS UPGRADE (docs/FLASHING.md,
stage S0 of docs/REVIEW-2026-10-09.md). The USB route is not a substitute: it
needs a MAIN OS that boots and a working [YES], and 0022 hooks the panel UART
writer and key dispatch that [YES] goes through. Then the stages S1..S5, one
change at a time.

## Projects saved under the mods carry machines stock does not list

A track on 6-OP FM, JUNO, DIGIDRUM, PLAITS, DSP SAMPLE or DAISYSP (machines 40,
41, 42, 44, 45, 51) is saved with that machine and with knob words of 0..127 at
sound words where stock 1.73 has short lists. rytm-emu (2026-10-09) shows stock
loading such projects and sounds cleanly as DISABLE tracks, copying, pasting,
storing and reloading them without fault, and resetting the words when a stock
machine is chosen (docs/FLASHING.md). That is an emulator result: until hardware
agrees, keep mod work in scratch projects and put stock machines on those
tracks before going back to stock. The DGN diagnostic's knob writes word 20 of a
DSP SAMPLE sound like any knob.

## The cave pool is a candidate, not a fact

`registry/allocations.toml` names a 1760-byte run at 0x402cc920. It was chosen
because it ends the code section - the bytes before it disassemble and finish on an
`rts`, the bytes after it are UTF-16 string data - so it reads as alignment padding
between `.text` and `.rodata`.

That is an argument, not a measurement. A zero run in the image can also be `.bss`,
which is written the moment the engine runs. octatrack-mods inherited exactly such a
region from someone else's survey, shipped a mod into it, and found the mod worked
with the sequencer stopped and not at all during playback, because the audio engine
was writing over its state between keypresses.

Before the first mod ships: fill the region with a known pattern, flash, run the
machine hard - playback, sampling, Overbridge, +Drive access - and read it back.
Only then set `status = "verified"`.

## The assembler target is ColdFire V4e, and it matters

Stubs assemble with `-mcpu=5475`: ISA_B plus EMAC. That is what the stock image
uses - `mvz`/`mvs` and `sats.l` throughout, and `mac`/`msac`/`movclr` in the audio
path - so it is the target the firmware was built for.

This was `-mcpu=5407` (ISA_A, the older MAC unit) until mod 0006 needed EMAC and
would not assemble. Nothing had gone wrong, because no mod until then reached past
ISA_A, and the switch rebuilt 0000/0002/0003/0004 byte-identically. The lesson is
the direction of the error: too *narrow* a target fails loudly at assembly time,
while too wide a one would silently accept instructions the chip does not have and
fail on hardware. Widen it only with the same byte-identical check.

## Verify before flashing, every time

`make verify` is not a formality. It asserts:

- the vendored tool rebuilds Elektron's own untouched `.syx` byte for byte
  (null repack) - if that fails, nothing else it says is worth anything
- MAIN OS is unchanged in size and round-trips out of our own `.syx`
- sections 5, 2, 1 and 8 come back byte-identical to stock
- every byte that differs from stock lies inside a registry claim
- every detour jumps to a symbol resolved from the linked ELF, at an even address,
  inside one of its mod's own cave claims
- the bytes each detour displaced reappear verbatim in that mod's stub

## Status means what it says

`built` means the image assembled. It says nothing about whether the device runs.
Only `hardware-verified` counts, and only for the exact image that was flashed -
flash one mod at a time when bisecting.

## USB MAIN moves with the kit's VOL, and a little with the volume knob

Two things move MAIN in the USB stream against the voice slots and the
compressor's detector, which neither affects:
- The main volume knob, although in principle it sets only the analog outputs:
  there is an interaction worth a few dB over its full travel (the user,
  2026-09-22). Moving it shifted MAIN by 1.40 dB on both dry and wet paths
  (re/subsystems/compressor-hardware.md).
- The compressor's VOL, part of the kit: it sets the dry level at MIX 0 and
  scales the whole of MAIN. Left as authored across 16 patterns, 0006's input
  model read 2.4 to 7.5 dB hot by pattern.

Anything fitted or nulled against MAIN - `MAIN_CAL`, 0006's diag mode 3, every
`tools/comp` capture fit - holds only with VOL pinned (127, with DIST symmetry 64
and PRE routing, as tools/comp/calibrate.py sets) and the knob unmoved. The
remaining offset is removed per session from a voices-only reference: -1.39 dB,
the same on all 16 patterns, with the knob at 0 on 2026-09-22. Pattern switches
do not reset kit settings: CC edits persist in the working kit.
The on-device estimator does not read MAIN - its input is the voice slots, the
VCA words and the PRE return buffers - and is not affected.

## The FX gate opens through a flush, and the old tail may sound once after it

A build with the FX gate in it (the registry parameter `fxgate` is 1 by default; the hello's caps3 has bit 4) closes the
Rytm's own delay and reverb on a host's `on` and opens them again on `off`, mode 2, the link's quiet or its own
self-clear. What holds (emulator-tested, docs/HELLO-OPS.md "The FX gate"):

- **The flush.** Every opening runs the FX muted for 2.0 s at least, then until the delay's offset has held still,
  4.0 s at most; a delay-time glide is not heard. A 1 during a flush closes again at once. A flush block costs the
  audio interrupt up to about 4.5 us more than the open gate, a bar of 5 us (measured: +4.50 A stopped, +4.50 A
  playing, +3.76 A playing with the delay time turning, +4.41 B stopped, +4.53 B playing). Nearly all of it is line
  fills of the gate's code, which is not cache-locked, and it occurs only during a flush, for 2 to 4 s after a switch,
  an unplug or a replug, never in steady state.
- **The self-clear.** In mode 1, 10 s without an FX request from the host clears the mode in any port and transport
  state; the gate opens with its flush and the Rytm's FX are back about 12 s after the host's last request (14 s at the
  flush's cap). A host that dies or loses the link no longer leaves the unit without its delay and reverb.
- **The old tail (accepted 2026-12-10).** The flush runs the delay and the reverb on from the line state they were
  frozen in at the close, so a tail still ringing then may sound once after the gate opens (emulator: a long reverb
  about -51 dBFS, a 0.5 s delay at feedback 50 about -47 dBFS, a 3 s delay about -31 dBFS, each above -60 dBFS for 1.4
  to 3 s; a close with nothing ringing is at 1 LSB). The gate opens only when the host's switch is turned off or its
  cable is unplugged, so this is accepted; the `staletail` test fails if it gets louder.

**Where a gate build may go.** A build with the gate on may go on a unit after the emulator rehearsal, the full
suites and an explicit go, as for any build. It is released only when three things have been checked on a real unit
with that exact build:

1. A knob turn on the Rytm while the transport is stopped shows in the FX report within about one second (the live kit
   takes it through the bank's drain).
2. After a kit load a CC moves FX word 20 in the report, with no word left on its old value until a restart.
3. A console command whose answer comes after the Pi's 500 ms wait is neither lost nor folded into the next command.

`tools/release_check.py` fails a build with the gate on
unless `registry/fxgate-signoff` names that image's SHA256 and the date of the checks; a sign-off for
another image does not count, and a build with `fxgate=0` needs none.
A build that must keep the Rytm's own FX whatever a host does sets `--param 0026-remote-ui:fxgate=0`, which leaves
stock's operands at the gate's four call sites.

**At a unit.** While the gate is closed the Rytm's own delay and reverb are silent. They come back when the host sends
its "off" request (or mode 2), when the host is stopped or unplugged (the Rytm clears itself after about 10 s without an
FX request, its FX are back about 12 s after the last one), or when the link has been quiet for 10 s. The unit has no
switch of its own for the gate.

## The 4x USB return gain runs the returns +12 dB hot when the host does not scale by 1/4

A build with 0030's return gain (host-link 5B / 5C) lets a Sidecar ask the Rytm to multiply the USB
returns (the stock return mixers' USB term) by 4 (x0.651 in place of x0.163, +12 dB). The Pi then scales its own
output by 1/4 once the Rytm has answered 5C 01. Until the host does, or when it can no longer, the returns are +12 dB hot
(a hot sum clips at full scale, it does not wrap; test `gainclip`). What holds (emulator-tested, 0030 design.md "The USB
return gain" and "With 0026's FX gate"):

- **An engine that dies with the port up.** The word stays 4x until the port drops, the next host's re-hello ask
  (`3C 01` flags bit 0) or a 5B 00. A host that stops, crashes or is replaced without a port drop leaves the returns at
  4x, and whatever the Rytm then receives on the USB returns plays +12 dB hot. The gate does not help: the self-clear,
  the quiet and the flush leave the gain alone (`gainclear`, `gaingate`, `gainopen`).
- **The gap before the 5C reaches the Pi.** The Rytm switches when it takes the 5B; the 5C goes out at the next 50 ms tick
  at the earliest, and is held longer while a stock SysEx transfer runs (a stock dump: up to 2 s per wait, `txsx_wait`
  bound), while the MIDI mutex or the USB pool is busy, and while 0026's `rui_quiet` is set. A 5B is never counted as a
  host message, so on a host whose only traffic is 5B the link stays quiet after its first 10 s and the 5C is held: the Pi
  keeps scale 1 and the returns are +12 dB hot (the Pi's 3C keepalive ends the quiet, so this is theoretical for a
  Sidecar). A 5C later than the Pi's 3 x 1 s tries leaves the Pi at "unsupported" (scale 1) with the Rytm at 4x until
  the late 5C 01 arrives.
- **The step is not ramped.** The word changes between two blocks, so a 5B while the returns sound can click. The host
  switches while its returns are silent, or fades its output around the switch.
- **What resets it:** the USB port down (every 50 ms tick it is not configured) and a host's re-hello ask. A port bounce
  shorter than one tick keeps 4x. A project load or a gate self-clear does not reset it (decided, Q4).
- **Only a unit shows:** the level at MAIN, the click, and whether the last USB block is repeated after a port drop (up
  to 50 ms at 4x).

## A transmitter's books may only say what the hardware has done

Stock's DIN MIDI OUT freezes or drops messages when a real-time byte ends at the moment a DMA transfer does: its UART
interrupt reads the channel's DONE bit as "booked", while the DMA interrupt that books it still waits (0032 design.md). What
it means for a mod:

- **DONE is not the interrupt.** An eDMA channel's DONE bit is set before the completion's interrupt is served and stays set
  until the next transfer's first byte. Code in another interrupt may not take it for "handled" or for "nothing set up".
- **A mod that sends on DIN waits like stock does.** `din_send` has no time-out while the ring is full. Do not call it from
  the audio interrupt or with a lock held; check the room first and drop, as 0026's MIDI out does.
- **A stock interrupt handler keeps its exits.** 0032's detours run at SR 0x2700 in or under stock's handler, use only
  the registers it saved, and leave by stock's own exits.
- **The emulator shows this only with the wire's rate on** (`DTEMU_DIN_TX=1`, tools/emu/din_emu.py): without it the UART takes a
  byte at once and no transfer is ever caught half way.
- **Only a unit shows** how often it happens there. The race needs CLOCK SEND or TRANSPORT SEND on and OUTPUT TO on MIDI
  or MIDI + USB.
