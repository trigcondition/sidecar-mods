# 0030-fx-in: the delay + reverb return on Overbridge IN L/R, switched by the Sidecar (2026-10-18)

Status: **built**, emulator only (rytm-emu). Never run on a Rytm. OS 1.73 only.

The Sidecar records the Rytm's 12 Overbridge channels (MAIN L/R, 8 voices, AUDIO IN L/R). With this mod its web UI
can swap AUDIO IN L/R for the Rytm's own FX return (delay + reverb, stereo) at run time, so the FX can be recorded
and scoped as a stem (FX_L / FX_R). Off at every boot: stock's stream.

## Feasibility (the evidence)

Tags as in rytm-mods: **[code]** read in the 1.73 disassembly, **[measured]** in rytm-emu, **[inferred]**.

- **The FX run on the ColdFire, not on a separate DSP.** `fx_generate` (0x4010e650) builds the sends and runs the
  delay (0x4010d3c8) and the reverb, in the audio interrupt [code, 0024 research.md A1; re/subsystems/audio-engine.md:
  the EMAC block loops, no DSP in the self-test]. Their outputs stay separate until the return mixers: `fx_delay_out`
  0x80007c44 and `fx_reverb_out` 0x80007b44, 32 stereo frames each, int32 Q31 interleaved L,R [code]. The return
  mixers (0x4010eb26 PRE, 0x4010ebfe POST) write the DAC words; the analog side mixes them into MAIN.
- **The Overbridge IN frames are the receive buffer verbatim.** `ob_in_write` 0x40005c6e builds the Rytm -> host
  packets: 368 B, a 32-byte header then 7 frames x 12 int32 big-endian, a 16-block ring at 0x80008c00, queued on
  endpoint index 7 [code]. Its only callers are the block driver's `ob_in_write(rx_buffer 0x80007440, 0, 32)` at
  0x4012144c (normal path) and 0x4011fe08 (the hold path) [code]. `rx_buffer`: 32 frames x 12 words, 48-byte stride;
  words 10/11 are AUDIO IN L/R, stored negated from the raw ADC words by 0x4010e944 [code]; a sine into AUDIO IN is
  on channels 10/11 of the stream [measured, 0024 and here].
- **Order in the block** [code]: return mixers (previous block's FX) -> receive copy -> `fx_generate` (this block's
  FX) -> 0x4009ef40 (sampler / meters read the buffer) -> `ob_in_write`. So at the `ob_in_write` call this block's FX
  exists and nothing but the USB copy reads words 10/11 again: overwriting them there changes the stream only.
  Sampling and the analog AUDIO IN path keep the input.
- So: **feasible, directly** - no "MAIN minus dry" derivation needed. Prior work: 0024-ob-mix (branch ob-fx) did
  this as a build param (`fxret`), measured there; 0030 is that mix made switchable at run time and put in the
  Sidecar builds (elekloader area).

## What it does

`fxin_ob` replaces both `jsr ob_in_write` operands (0x4012144e, 0x4011fe0a; from_symbol patches into the area).
Off: one compare and `jmp ob_in_write` (stock). On: words 10/11 of the 32 frames become, per side,
`gd * delay + 2 gr * reverb` (EMAC fractional, saturating; `gd`/`gr` the PRE + POST return gain targets
0x42fb4ab4.. / 0x42fb4abc.., the bank an effect is not in is zero; the 2 is stock's: both return mixers MAC the
reverb twice [code]), then `jmp ob_in_write`. The same 32-frame block as the voices on 2..9: the stem lines up with
the voice stems sample for sample (MAIN's copy of the FX comes later, through DAC, analog mix, ADC; 4 blocks in
rytm-emu). Constant time, no allocation: ~534 instructions a block on (~0.3 % of the CPU), 4 off. MACSR saved and
restored, accumulators left clear, d2-d4 saved.

## The host-link messages (for the Sidecar firmware's `sim/protocol.py`)

| id | direction | message | meaning |
|---|---|---|---|
| `0x26` FXIN | host -> Rytm | `F0 7D 52 54 26 <v> F7` | `v` = 1: FX return on IN L/R; 0: AUDIO IN (stock); 0x7F: ask, no change. Other `v`: ask. |
| `0x27` FXIN_STATE | Rytm -> host | `F0 7D 52 54 27 <s> F7` | `s` = 1 on, 0 off. The answer to every 26 (an ask too), and sent unasked each time the Rytm's USB port comes up. |

- 0x26 / 0x27 were free in every rytm-teensy `sim/protocol.py` (0x25 SLOT_PRINTS is the highest below 0x30).
- **Back to off when the USB port goes down** (host gone, cable pulled, host restarted): a DAW's Overbridge, or the
  Sidecar after a restart, never finds the FX on IN L/R without asking. So the host sends 26 01 after every
  connect if it wants the FX (the unasked 27 00 on connect is the cue), and shows the state from 27.
- The answer comes from the UI task (ev_tick, ~20 Hz) with a try-lock of the MIDI mutex: within ~50 ms, later if
  the USB MIDI ring is busy; never waits.
- On: the recorder's channels 10/11 are **FX_L / FX_R**; off: IN_L / IN_R. Overbridge itself keeps calling them
  Input L/R.
- **Never route channels 10/11 back into the Rytm** (Overbridge host -> Rytm MAIN FX / MAIN inputs): the return
  would feed the return mixers' host term and loop through the effects.

## Hooks, claims

| claim | where | |
|---|---|---|
| patch (from_symbol `fxin_ob`) | 0x4012144e, 0x4011fe0a, expect `40005c6e` | the two `jsr ob_in_write` operands (0024's sites) |
| cave (claim only) | 0x401b9e64, 6 B (cave23's last bytes, after 0026's mailbox) | the switch: u32 `'FXI1'` on, anything else off (stock's bytes `4a816ed8` at boot); u16 request count at +4 |
| ev_tick | `fxin_tick`, order 75 | the 27s, the reset to off on port down |
| 0022-looper `fxin=1` (needs `rui=1`) | the router | writes the switch on a 26: `'FXI0' + v` for v 0/1, the count += 1 always |

The router writes from the MIDI task, `fxin_tick` reads and writes from the UI task, `fxin_ob` reads in the audio
interrupt; aligned long / word stores, one writer at a time in practice (the reset happens only with the port down,
when no 26 can arrive). 0022 `fxin=0` (default) is its router byte for byte as before (the stub's other variants
are unchanged).

`excludes = ["0006-comp-preview"]` (its telemetry/calibration builds write the same words). 0024-ob-mix (not in this
branch) patches the same two operands: the two would collide in the registry.

## Tests (rytm-emu, DTEMU_STRICT=1) [measured]

`tools/emu/us_base.sh rui1024`, then `.venv/bin/python tools/emu/fxin_emu.py rui1024 all`. Simulated USB host
streaming Overbridge (`--usb-host --usb-midi-real --ob-link`), host SysEx in with `--usb-midi` at a fixed clock;
the link client records the IN frames (oblink R) and the Rytm's USB MIDI (M).

| test | checks |
|---|---|
| switch | a -18 dBFS sine into AUDIO IN: on 10/11, gone for exactly the 2.00 s between 26 01 and 26 00 (measured 1.99 s), back; 27 00 (port up), 01, 00, 00 (26 7F) in order |
| delay | 26 01, SD with DEL: echoes on 10/11 (first at 354 ms, correlation +0.62 with the dry hit), the dry hit only on channel 3, nothing on the other voices, stereo; stem energy = the DAC return words' (-8.39 / -8.39 dB) |
| reverb | 26 01, BD with REV: stereo tail on 10/11; stem energy = the DAC return words' (6.46 / 6.46 dB) |
| off | no 26: SD with DEL leaves 10/11 silent; only the 27 00 of the port coming up |
| gone | 26 01, the host browns out and comes back (`--usb-host-gone`): 27 00 unasked after the re-plug, AUDIO IN back on 10/11 |

## Limits / open

- Hardware: never flashed. **Polarity and scale against MAIN are not known for the hardware** (0024 design.md,
  Limits: the null test, delay-only and reverb-only separately). The stem is the DAC-side level, before the analog
  return amplifier. Keep the monitor low on the first tests.
- The master compressor and distortion are not on the stem (they act on MAIN after the analog mix).
- The return level steps once a block (the gain targets, not stock's 32-frame ramp): inaudible for a set level.
- The block driver's hold path (0x4011fe08, while 0x8000e578 != 0) is patched the same way but no emulator run
  enters it (as 0024).
- A 26 that arrives before the first ev_tick after boot is applied but its answer is lost (the port is not up then
  in practice; the unasked 27 on port up covers it).

## The mix report (2026-11-01, the Sidecar's master FX, through mode)

With every track off ROUTE TO MAIN the Sidecar mixes the 8 stems itself. VOL, level, velocity and accent are in a stem;
PAN and the route are not (re/subsystems/compressor-hardware.md "Voices"). So `fxin_tick` reports them, to the USB host,
from the UI loop (about 20 Hz), through the same try-lock send as the 27; nothing is written that the OS reads.

`F0 7D 52 54 50 <p0..p7> <route bit 7> <route bits 0..6> F7`, 16 B, on a change, and once a second. At most 320 B/s under
an LFO on every pan.

- **Pan:** word 38 of `lfo_track_array` + 84 t (as the unreleased 0024-ob-mix's mix CCs, [measured] there: the modulated copy,
  p-locks, slides and LFOs in), rounded the same way; t = the voice's owner (0x40290dd8), so a shared voice reports the track that plays it.
- **Route:** the byte 0x80006466 as the block driver packed it, global and kit settings included. The host unpacks it.
- **Stem order:** physical voices 0,2,7,1,3,5,4,6, 0x401ef1d0 inverted [code].
- A kit's change, a p-lock or an LFO reaches the host within one tick plus the USB; the Sidecar ramps the gains over
  at most 10 ms. A pan lags the analog one by up to 50 ms: a pan LFO at audio-ish rates is smoothed there.

Older hosts ignore 50 (`voice_report` returns for anything but 03 / 04). A Sidecar on older mods gets no 50 and sums the
stems centred.

## No report inside a stock dump (0.5.0, 2026-11-13)

Found by the FILL host work (sq_emu `fillwrite`, branch feature/fill-emu): a 50 landed inside a stock 0x54 pattern dump
(the answer to a pattern request), cutting it; the host drops a cut answer and asks again (safe, slow: a FILL could end
NO ANSWER, a SONG dump fail). A stock dump gives the MIDI mutex back between its parts while the sender's SysEx state
**0x413db244** stays set [0026 design.md 1052d, measured there with --watch: set and cleared per message by pc
0x40002c14 / 0x40002ab6]. `try_send` took the mutex in such a gap.

- `try_send` now returns "not now" while 0x413db244 is non-zero, tested before the try-lock and again holding the mutex,
  as 0026's `send()` does. The 27 and the 50 wait for the next tick (the 50 keeps its "changed" / once-a-second state,
  so nothing is lost: the next one carries the current pans).
- Bounded as 0026's (fix round 1, review M1): `txsx_wait` counts ticks with the flag set and the report goes anyway
  after TXSX_TICKS (40, 2 s) with the flag never seen clear (`st.tx_over` counts those; `st` fields added at the end:
  ticks, tx_t0, tx_on, tx_over). `fxin_ob` (the audio interrupt, 1500 / s) sets `fxin_txsx_gap` whenever it sees the
  flag clear (4 instructions a block, before the FXI1 test), which restarts the count, as 0026's `rui_render_in` does.
  A flag left set after a port reset: stock's port setup clears it (pc 0x4000275a writes 0 when the host enumerates,
  [measured] `fxin_emu flagreset`), and a dump cut by a cable pull leaves it clear [measured, 0026 `fetchcut`]; the bound
  is a guard only. The emulator cannot hold the flag set for longer, so the bound is the same code as 0026's, whose
  test (sq_emu fetchrace, txsx_test) drives it.
- **A long stock transfer delays the reports:** during a SONG dump or a C6-style run of back-to-back stock messages the
  27 and the 50 wait for the transfer to end (the gaps between messages restart the bound; a gap at a tick lets one
  out). A 50 can lag by the length of the transfer (seconds), a 27 answering a 26 too: the host must not read a
  missing 50 / 27 during a transfer as a lost link.
- New address: 0x413db244 (data, already 0026's `TX_SYSEX`): now `tx_sysex` in re/os/1.73.toml and 1.74.toml
  [[data]] (the sender's store at 0x40002c14), checked by `tools/ostarget.py data`.
- Test: `fxin_emu.py <tag> dumpcut`: eight pattern dumps asked at once while BD's pan changes every 4 M (a 50 due at
  every tick): every answer whole, the 50s due during the transfer sent after it, and a 26 7F
  asked during the transfer answered (27). Fails on the baseline (2 of 8 cut by `F0 7D 52 54 50`), OS 1.73 and 1.74.

## 0.5.3 quiet

While 0026's `rui_quiet` is 1 (no Sidecar host has spoken on the USB link: the port down, or 10 s after the port came up
with no host message; mods/0026-remote-ui/design.md "0.5.3 quiet") this mod's sends are held: see that section for which
helper does what. Tests: `sfx_emu.py quiet quietwake quietback`.

**The 5C is held while quiet, the gain is not** (no code change). 0026's `rui_quiet` is 1 only on a
link where no counted host message has come in the first 10 s after the port came up; once 0026 counts any host
message (`q_host`, rui.c `rx`), quiet is latched off for the rest of the link. A 5B is taken by `fxin_sysex` at order 5,
before 0026 sees it, so it is never counted and can never end quiet. So on a host whose only traffic is 5B, with nothing
else for more than 10 s after the port came up, the gain switches at once (the mixers read `fxin_gain`, not quiet) while
the 5C is held by `try_send`: the host keeps its scale at 1 and the returns run +12 dB hot until some counted message
(any other host message: the Pi's 3C keepalive, a 26, a 5A) arrives. A Sidecar's keepalive makes this theoretical. A host
that asks for 4x must send something else too, or must not rely on the 5C alone. The quiet's own clears (the mode) leave
the gain alone: `fxin_emu.py gainclear`.

## The USB return gain (0.6.0, F3b; emulator only)

The Sidecar's audio reaches MAIN through the stock return mixers, which multiply the host's USB channels by a fixed
coefficient: the Pi's full scale is only 0.163 of a stock return word. This switch lets a Sidecar ask for 4x.
Research: the decode, measured in the emulator.

### The sites (each `move.l #imm,Dn` becomes `move.l (abs).l,Dn`: the same 6 bytes)

| mixer | 1.73 | 1.74 | stock | patched |
|---|---|---|---|---|
| `fx_return_mix_pre` (USB 2/3, output ring + 0x30) | 0x4010eb6a | 0x4010ebd6 | `2a3c eb2a7c30` (d5) | `2a39 <&fxin_gain>` |
| `fx_return_mix_post` (USB 0/1, output ring + 0x38) | 0x4010ed42 | 0x4010edae | `2c3c eb2a7c30` (d6) | `2c39 <&fxin_gain>` |

- Registry: two `[[patch]]` a site, the opcode word (`replace`) and the operand (`from_symbol = "fxin_gain"`); the 1.74
  hashes in `re/os/1.74.toml [expect]` (the bytes are the same in both OSes; the port's shift is +0x6c).
- **Not patched:** the same immediate at 1.73 0x4010ecd4 / 1.74 0x4010ed40 (`movea.l #imm,a3`: the gain of a third,
  mono source of POST, not traced) and 1.73 0x4010ed00 / 1.74 0x4010ed6c (`move.l #imm,d2`, stored at sp+68, unread).
- Both mixers are called from 0x4010ede2 (1.74 0x4010ee4e) with MACSR 0xa0 (fractional, saturating): a hot sum clips
  at full scale and does not wrap (test `gainclip`: PRE 0x800000, POST 0x7fffff with 1.65 x full scale summed).
- Cost in the audio interrupt: one absolute long read of `fxin_gain` per mixer and block, in place of an immediate (the
  same instruction length and count; both reads hit the same 16-byte line). The line is in DDR, not cache-locked, so it
  can miss: about 0.16 us a block when it does (timing model), about 0.01 us warm. Measured on the gate line: x35-report.md
  the correction round (the flush bar and Bar 1, against a same-layout flag-off build).

### The word

`fxin_gain` (0030's, in the area, 4-aligned, initialised in the image; the registry's two operand patches carry
`align = 4` and build.py refuses a build that places it otherwise): **0xeb2a7c30** (-0.162766 Q31, stock's), or
**0xaca9f0c0** (-0.651064 = 4 x stock's) while on. The mixers `msac` it, so the USB term is +0.163 / +0.651 of the
sample. With the switch off the mixers compute exactly what stock does (tests `gainoff`, `gainnohost`).

Writers: `fxin_sysex` (MIDI task) and `fxin_tick` (UI task, the reset); reader: the audio interrupt. One aligned long
store each: the interrupt sees the old or the new value, never a mix.

### The host-link messages (for the Sidecar firmware's `sim/protocol.py`)

| id | direction | message | meaning |
|---|---|---|---|
| `0x5B` RETURN_GAIN | host -> Rytm | `F0 7D 52 54 5B <v> F7` | `v` 1: the USB returns at 4x; 0: stock's; 0x7F (or any other `v`): ask, no change |
| `0x5C` RETURN_GAIN_STATE | Rytm -> host | `F0 7D 52 54 5C <s> F7` | `s` 1 at 4x, 0 stock's. The answer to each 5B (an ask too), from `fxin_tick` |

- 0x5B / 0x5C were free in the mods and in the Sidecar firmware (`sim/protocol.py`, `core/host_link.cpp`); 0x55 (#34) and
  0x56 (QPERF's design) were avoided.
- **Taken by 0030's own `ev_sysex_in` handler** (`fxin_sysex`, order 5, before 0022's router at order 10, which would
  swallow any id >= 0x0A). Only from USB (iface 2 or 4; a 5B from DIN, 8 / 0x10, is taken and ignored) and only while
  the port is configured (0x413db254 = 1).
- **Back to stock whenever the USB port is down** (`fxin_tick`, every tick the port is not configured): a host that
  left, a restart, a DAW's Overbridge after it, never finds the 4x without asking. A Sidecar that wants it sends 5B 01
  after every connect.
- **Back to stock at a host's ask for the hello again**: `F0 7D 52 54 3C 01 <flags> F7`
  with flags bit 0 (0026's re-hello, from USB) sets the word to stock in `fxin_sysex` and is passed on to 0026. That
  ask is how a host gets a hello on a link that stays up (an engine restart or a rollback with the USB configured);
  the port-up hellos follow a port-down, which already reset the word. So a host has 4x only when it asked after its
  hello. A rate-limited ask (0026 answers at most one a second) still resets: stricter than the hello itself. Not
  covered: a host older than 0.5.2 (it never asks for a re-hello) that replaces a running engine without a port drop.
- **An answer still owed is dropped when the port goes down**: `fxin_tick` sets
  `gain_seen = gain_req` every tick the port is down, so a 5B the old host sent (its 5C not yet out: stock SysEx
  busy, the mutex, the USB pool) is never answered to the next host.
- **A port bounce shorter than one tick** (about 50 ms) is not seen by `fxin_tick`'s 20 Hz look at the
  port and keeps 4x. Acceptable: a real reconnect re-enumerates (longer than that) and the new host asks for a
  re-hello, which resets (above).
- **5C is never sent unasked.** An older Sidecar takes an unknown Rytm -> host id for a voice report (its
  `voice_report` marks the voice reported), so only a host that asked gets a 5C. A new Sidecar on an older mod gets no
  answer (0022's router swallows the 5B): it keeps its stock scale (K 6).
- The step is not ramped: the host switches while its returns are silent, or fades its output around the switch.
- The host must scale all of its USB 0..3 audio by 1/4 while the Rytm reports 4x (K 6.06 -> about 1.52).

### Tests (`fxin_emu.py <tag> gainon gainoff gaindown gainnohost gainclip gainstale gainhello`)

Measured in the stock mixers themselves (as `mixprobe.py`): the run with the host ends in a snapshot, a stop at the
mixer's entry, then one run to its `rts` with this block's ring channels poked to 1/16 of full scale and the delay /
reverb returns at 0, against one with all at 0; the difference over the sample is the coefficient.

| test | checks | before | intermediate | final |
|---|---|---|---|---|
| gainon | 5B 01: 5C 01; PRE and POST x0.651 | FAIL (x0.163, no 5C) | PASS | PASS |
| gainoff | 5B 01, 00, 7F: 5C 01, 00, 00; x0.163 | FAIL (no 5C) | PASS | PASS |
| gaindown | 5B 01, the host browns out and comes back, 5B 7F: 5C 01, 00; x0.163 | FAIL (no 5C) | PASS | PASS |
| gainnohost | 26 01 on USB, 5B 01 on DIN: no 5C, x0.163 | PASS (guard) | PASS | PASS |
| gainclip | 4x, 1.65 x full scale summed: PRE all 0x800000, POST all 0x7fffff | PASS (guard) | PASS | PASS |
| gainstale | 5B 01, the host gone 0.5 M later (before the answer), back; 5B 7F: only 5C 00; x0.163 | | FAIL (5C 00, 00) | PASS |
| gainhello | 5B 01, 3C 01 00 (keeps 4x), 3C 01 01 (re-hello ask): 5C 01 only; x0.163 after the ask | | FAIL (x0.651) | PASS |

### With 0026's FX gate (fxg; the FX gate line)

The return mixers lie outside the gate's skipped ranges (the pre-block and `fx_generate`), so they run with the gate
closed and during its flush; the gain word is the host's alone: the gate neither reads nor writes it, and 0030 does not
read the gate. Measured as above (`fxin_emu.py <tag> gaingate gainopen`):

| test | checks | x35a (the gate line, before) | x35b |
|---|---|---|---|
| gaingate | 5A 01 6D 01 (closed), then 5B 01: 5C 01, the gate closed, PRE and POST x0.651 | FAIL (x0.163, no 5C) | PASS |
| gainopen | 5B 01, 6D 01, 6D 00: in the flush (state 2) and after it (open, opened once) 5C 01 only, x0.651 | FAIL (x0.163, no 5C) | PASS |

The other gain tests on the gate line: gainon, gainoff, gaindown, gainstale, gainhello FAIL on x35a, PASS on x35b;
gainnohost and gainclip PASS on both (guards).

`gainclear` pins "the gate couples nothing to the gain" for the gate's own clears: (a) 5B 01,
the gate closed (6D 01), then 3C keepalives only: the self-clear (10 s without an FX request, `fxl.silentclears` 1)
opens the gate through its flush, 4x stays, 5C 01 only, PRE and POST x0.651; (b) mode 2, the link dropped and back, 5B 01
on the new link, nothing else: the quiet clears the mode (`fxo.mode` 0, `qclears` 1), the gate stays open, 4x stays, 5C
01 only. PASS on x35b. On x35a it fails on the gain only: no 5C and x0.163 (the gate checks, `silentclears` 1, the gate
open, the mode cleared, pass there).

### Limits

- Emulator only: the emulator's EMAC is a second reading of the same instructions. Only hardware shows the level at
  MAIN (PRE and POST, the analog path after the DAC), that nothing clicks when the word changes mid-stream, and the
  new K on the Pi.
- The third POST source's gain (0x4010ed40) keeps stock's constant: what it is was not traced.
