# 0032-din-tx: a real-time byte at the end of a DIN MIDI transfer (2026-12-23)

Status: **built**, emulator only. Never run on a Rytm. OS 1.74 (sources in 1.73 addresses; both sites and the code around
them are at the same addresses and hold the same bytes in 1.73 and 1.74).

Tags: **[code]** read in our own disassembly of the stock image, **[emu]** seen in the emulator with DIN MIDI OUT at the
wire's rate, **[model]** the state model in `tools/test_din_tx.py`, **[inferred]**.

## The fault (stock's)

Stock sends DIN MIDI in two ways [code]:

- **Messages** (`din_send` 0x40001dea) go into a 4096-byte ring at 0x4b809000 and out by eDMA channel 37, one byte a
  request of UART9. One transfer runs at a time; bytes that come meanwhile wait (`din_tx_pending`) and make the next one.
- **Real-time bytes** (clock F8, start FA, continue FB, stop FC; `din_send_byte` 0x40001f1e) go straight into the UART when
  nothing runs, else into a queue of their own: the channel's request is taken off and the UART's interrupt sends them
  between two bytes of the transfer, then gives the channel back.

The books, all in RAM: the state 0x413da65c (0 idle, 1 a transfer runs, 2 real-time bytes wait), the state to go back to
0x413da660, the ring's base 0x413da664, tail 0x413da670, pending 0x413da678 and done mark 0x413da67c.

When the real-time bytes are out, the UART interrupt (0x4000175e) goes back to the saved state. For a saved 1 it looks at the
channel's DONE bit: not set, the transfer has bytes left, so its request is set again (0x400018c0). **Set, stock takes the
transfer as finished and booked, and sets up the pending bytes or goes idle (0x400017fa).** Neither has to be true:

- **F1, finished but not booked.** The DMA interrupt (0x400018da), which moves the done mark, still waits. Both interrupts
  have level 4; the UART's has the higher source number (53 to 29, both on INTC1) and is served first [code; the
  priority rule is the ColdFire's]. Stock sets up the next transfer, then the late interrupt books *that* one as done. The
  books are now ahead of the wire: the state goes idle under a running transfer, or a transfer with no request stays for ever.
  A writer that needs room then waits in 0x40001dfa..0x40001e34, a loop with no time-out. At STOP STOP that writer is the UI
  task: the screen and the keys freeze, the audio goes on.
- **F2, booked, and the next one set up but not begun.** DONE stays from the transfer before until the next one's first byte
  (up to one byte time, 320 us). Stock drops the waiting transfer: its messages are lost.

Without real-time bytes neither can happen [model]. CLOCK SEND and TRANSPORT SEND with OUTPUT TO on MIDI or MIDI + USB make them.

## Site 1: `din_race`, 0x400017fa

Displaced: `move.l 0x413da678,%d0` (6 bytes); the `ble 0x4000185e` at 0x40001800 uses its flags, so the detour runs it last.
SR is 0x2700, d0, d1 and a0 are saved by the interrupt, d0 and d1 are free [code].

The channel's source address (TCD 37 SADDR, 0xfc0454a0) tells the two cases apart. A transfer is always set up at
base + tail while done equals tail (each of the four places that do it, and this detour), so as long as no byte has gone,
SADDR = base + done. After the last byte SADDR = base + tail (last-address adjust 0, source modulo 4096), a different address
for 1 to 4095 bytes.

- Equal, and tail is not done: F2's transfer waits. Out by 0x400018c0, stock's own "bytes left" exit: the request on, the UART
  interrupt off.
- Else: F1's transfer has finished. done := tail, as its interrupt does, and that interrupt's request is cleared (eDMA CINT,
  0xfc04401c = 37, the same write stock's handler makes); then stock's code at 0x40001800. Nothing was waiting and DONE is
  set, so no other completion can be the one cleared.

**Why SADDR = base + done at every set-up** [code]. The places that set a transfer up, with the detours in:

| where | done = tail there because |
|---|---|
| the DMA interrupt, 0x40001908..0x40001914 | it set done := tail at 0x400018ea..0x400018f0 |
| `din_send`, 0x40001eb8..0x40001ec6 | it does so only in state 0, and the state gets 0 only after a done := tail (below) |
| the UART interrupt, saved state not 1, 0x4000186e..0x4000187a | the saved state is 0: found in state 0, or put there by the DMA interrupt after done := tail |
| the UART interrupt after this detour, 0x40001802..0x4000180e | the detour's second way has just set done := tail |

Each writes SADDR = base + tail. State 0 comes from the DMA interrupt (0x40001964), from 0x4000185e (reached only through the
detour's second way), from a saved 0, and from the boot (done 0 there: zeroed memory [inferred], the set-up at 0x4000201c does not
write it). The tail moves only when a transfer is set up. The channel's set-up (0x40002176..0x400021c2) writes SLAST 0 and ATTR
0x6000 (source modulo 12 bits, bytes), so a finished transfer of n bytes leaves SADDR at start + n in the ring.

**An unexpected SADDR is never worse than stock.** Any other value takes the second way. If the transfer had finished, that
is the right one. If one waits, stock's own code follows and drops it, which is what stock does today, but with done = tail, so
no writer hangs behind it; the CINT then clears nothing, because the transfer before was booked. The one harmful answer would be
"equal" for a finished transfer of 1 to 4095 bytes: the channel would have to put SADDR back to the start by itself, which SLAST 0
says it does not. The DMA's interrupt flag (eDMA INTH) would tell the cases apart too, but stock never reads that register, so
nobody has seen it read right on a unit; stock does read back other fields of these descriptors.

**A transfer of the whole ring, 4096 bytes.** Its start and its end are the same address, and tail = done, finished or not. Stock's
room count makes it possible: 4096 - ((tail - done + CITER - BITER) & 4095) lets pending grow to exactly 4096 while a real-time
byte waits. Without the look at the tail the detour took a finished one for a waiting one and sent all of it again [model]. With
it, both take the second way: right for a finished one; one that had not begun is lost, as in stock, with the books right.

**The order of the two interrupts** is not measured on a unit: the levels and sources are stock's code, "the higher source
first" is the chip family's rule, and the emulator has the same rule built in. The other way round F1 does not come from this
branch (the DMA interrupt finds state 2 and saves 0). The detours are right in both orders [model].

**Cost:** the branch runs only in the race. It adds at most twelve instructions to an interrupt that runs once a real-time byte. No
instruction is added to a message's path or to the audio interrupt.

## Site 2: `din_save`, 0x40001f96

- **F3, the saved state overwritten.** A real-time byte that has to wait saves the state it finds and sets 2 (0x40001f7a..0x40001fa0).
  A second one before the first is out finds 2 and saves that. The UART interrupt then goes back to 2, "real-time bytes
  wait", with none waiting: the transfer they interrupted never gets its request back, and its rest leaves at some later
  real-time byte or is overwritten by the next transfer: lost messages. With no further real-time byte (TRANSPORT SEND on,
  CLOCK SEND off) the state can stay 2 while what `din_send` gets piles up as pending until the ring is full; the writer then waits
  in 0x40001dfa for ever, the same freeze as F1's [model, a small ring]. An F8 and an FC inside one byte time do it. Seen on the
  build without this mod [emu]: F8 and FC 0.32 ms apart in STOP STOP's burst (`din_emu.py` seed 33 at 92 M; the race branch
  never entered in that run), and the 19 bytes left of the running transfer never came.

Displaced: `move.l (%a0),0x413da660` (6 bytes; a0 = 0x413da65c, d0 = 2, SR 0x2700). The next instruction, at 0x40001f9c, stores
d0 in the state; nothing reads the displaced one's flags [code]. The detour skips the save when the state is 2 already, so the
state from before the first byte stays. If the DMA interrupt comes while the bytes wait, it books the transfer and sets the
saved state to 0 itself (0x400018fc..), as before: that is a later write and stands.

**Cost:** a jump there and back, a compare and a branch for a real-time byte that has to wait; none for one that goes straight
out. Interrupts are off there as before, and the byte is in its queue already.

This site is a commit of its own. Without it the hang is gone but messages can still be lost [model, emu].

## Where it lives

A mod of its own, not 0026: 0026's stub is generated from one C file, and any change there moves the code of the mods linked
after it. The bundle links its members in id order, so 0032 is the last: no other mod's code moves, only the zeroed data after
the code (by this mod's size). It can be left out by taking it off the list.

The code sits in elekloader's DDR area, copied there at reset (0x400008c0), before stock sets up the UART and its interrupts.

## Tests

- `tools/test_din_tx.py`: the state model. Every order of up to 4 writes and 3 real-time bytes from interrupt level, every
  interleaving, in the unit's ring and in two small ones (it fills; a transfer of the whole ring).
- `tools/emu/din_emu.py TAG race|wire|clock|same`: PLAY / STOP / STOP cycles with both sends on, against the bytes on the wire.
