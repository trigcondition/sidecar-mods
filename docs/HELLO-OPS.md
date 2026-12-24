# The hello's capability bits and the 5A / 2D op numbers (0026-remote-ui)

One table of every capability bit the Rytm's hello carries and every op number on the host command (`5A`) and the
Rytm's reports (`2D`), so a new feature takes a bit and an op nobody uses. Update it in the same commit as the code
that takes one. Messages are `F0 7D 52 54 <cmd> 01 <body> F7`; `5A 01 <op> ...` is host -> Rytm (0026 `qp_cmd`),
`2D 01 <op> ...` Rytm -> host. A `5A` op the Rytm does not know is answered `2D 01 10 <op> 1` (refused).

Checked (2026-12-08) against the parameter gates, the load meter, the I-cache half lock, the LFO pages, the experiments in
development and the numbers reserved below, and the Sidecar host's constants (core/ui/remote.h, core/mod/rytm_*.h).

## The hello

`35 01 <up hi> <up lo> <caps> <caps2> [<layout> <caps3>]`

- Hosts read `<caps>` from 3 data bytes up and `<caps2>` when there are 4 (since 1023 / 0.5.0); bytes after those are
  ignored by every released host. So the hello grows by appending.
- `<layout>` (from the slot read on): the hello's layout, 2 = `<caps3>` follows. A hello of 4 data bytes is layout 1.
  A later layout appends after `<caps3>` and bumps this byte; a host reads the bytes it knows.

| byte | bit | value | meaning | since / where |
|---|---|---|---|---|
| caps | 0 | 1 | `36` (splash, popups) understood | 1023 |
| caps | 1 | 2 | 16 send FX label tables kept | 1049 |
| caps | 2 | 4 | `4B` project slot reports | 1052 |
| caps | 3 | 8 | `45` arpeggiator codes | 7ae |
| caps | 4 | 16 | the host command `5A` (and QPERF reports) | 0.5.0 |
| caps | 5 | 32 | FUNC in the host's browser (`32 7`) | 0.5.0 |
| caps | 6 | 64 | param modulation (`5A` 04..07) | 0.5.0 pm |
| caps2 | 0 | 1 | UP + LEFT / RIGHT as `49 1 1 15 / 16` once claimed (`4A 7E` bit 0) | 0.5.0 fk |
| caps2 | 1 | 2 | QPERF report's flags bit 2 = macros muted | scene morph |
| caps2 | 2 | 4 | the scene edit on stock pages (`5A 0B` / `08`, `2D 12` / `13`) | scene morph |
| caps2 | 3 | 8 | the Rytm-side morph (`5A 09` / `0A`) | scene morph |
| caps2 | 4 | 16 | answers `3C` flags bit 0 with the hello again (re-hello) | 0.5.2 |
| caps2 | 5 | 32 | TBLB's P13 list (`4A 7D 1`, `4A`'s 6th byte) | 0.5.2 |
| caps2 | 6 | 64 | **free**; wanted by the LFO pages (their design) and by a planned trig report: give it to one, the other takes caps3 | - |
| caps3 | 0 | 1 | **`slot info` / `slot pull` (`5A 66` / `67`, answered `2D 66` / `67`)** | slot read |
| caps3 | 1 | 2 | **reserved**: the sample take-over's switch and state (`5A 69`, `2D 69` to `2D 6C`) | - |
| caps3 | 2 | 4 | **reserved**: a planned trig report (`5A 0C`, `2D 15` / `16`) | - |
| caps3 | 3 | 8 | **the FX offload switch and state and the FX report (`5A 6D`, `2D 6D`, `2D 6E`)** | FX report |
| caps3 | 4 | 16 | **the FX gate: the Rytm's own send FX stop in FX offload's mode 1, and mode 2 (report only) is taken (`5A 6D`, the 47-byte `2D 6D`); set only when the gate passed its boot self-check** (wire fixed; a release carries it once its unit checks are signed off, docs/HAZARDS.md) | FX gate |
| caps3 | 5 | 32 | **LFO 2: its tables (`5A 0D`) and its status after pm's in `2D 11`; set only when 0026's boot clone of the LFO pass passed its checks and the FX gate (bit 4) is there** (emulator only) | LFO 2 |
| caps3 | 6 | | free | - |

A host reads caps3 only when layout >= 2.

Not hello bits but claims (host -> Rytm `4A 7E <flags>`): bit 0 UP + LEFT / RIGHT (fk), bit 1 the LFO pages
(the LFO pages, in development; they set no hello bit yet). The I-cache half lock's capabilities are in its own answer (`2D 01 64`,
its caps word: bit 0 the lock, 1 the SRAM probe, 2 the cache-push check, 3 the second table), not in the hello.
With the second table every host sees caps 15 instead of 7; the released host prints the word and tests bits 0..2
only, so bit 3 changes nothing for it. One answer per UI tick: two lock commands within a tick fold into one (only
the later runs; its cmd word says which), so a host sends one command and waits for its answer before the next.

`3A <leave> <on>`: `<on>` 1 / 0 opens / closes the host's page. `<leave>` bit 0 with `<on>` 0 (0.6.0): the Rytm leaves GRID REC
too, as its RECORD key does, if the page was open and GRID REC on (NO on the Sidecar's SEQ page). No hello bit: an older Rytm
ignores the first byte and closes the page. A host sends 0 otherwise.

`2F <p1> <p2> <p3> <p4>`: the PATTERN PAGE LEDs 1:4 .. 4:4 (panel LEDs 64..67, red): a full palette colour shows bright, white
(96..111: the page playing) blinks while the transport runs, any other colour is dim, 7F is stock's. Builds before 0.6.0's second
image painted LEDs 43..40 in the colour itself.

## 5A ops (host -> Rytm)

| op | meaning | answer | line |
|---|---|---|---|
| 01 | mutes (set / clear masks) | `2D 10 01 <st>` | 0.5.0 |
| 02 | scene | `2D 10 02 <st>` | 0.5.0 |
| 03 | PERF amount | `2D 10 03 <st>` | 0.5.0 |
| 04 05 06 07 | param modulation: offset, override, clear, status | 07: `2D 11`; refusals `2D 10` | 0.5.0 pm |
| 08 | the scene edit's readout text | `2D 10 08 <st>` | scene morph |
| 09 0A | MORPH-SET, FADER | refusals `2D 10` | scene morph |
| 0B | scene edit arm | `2D 10 0B <st>` | scene morph |
| 0C | **reserved**: a planned trig report's enable (proposed; not built) | `2D 10 0C` | - |
| 0D | LFO 2's tables: 00 off, 01 one track, 02 a kit's tracks ("LFO 2" below; caps3 bit 5 only) | refusals `2D 10 0D <st>` | LFO 2 |
| **0E** | **PERF on the Sidecar's parameters: 0 off, 1 on, 4 state** | `2D 10 0E <st>` (1: another mode, or a length), then `2D 18` | PERF |
| **0F** | **the owner of a shared voice told: 0 off, 1 on, 4 state** | `2D 10 0F <st>` (1: another mode, or a length), then `2D 1A` | voice owner |
| 10..5F | free | | |
| 60 | load meter on / off | none (reports `2D 60`) | lm |
| 61 | free as a `5A` op (`2D 61` is taken, below) | | |
| 62 | offload ask, the CPU offload experiment's lease meaning; a host that still names 62 for it moves to a fresh op before it is built | `2D 10 62` | experiment |
| 63 | the CPU offload experiment's automatic gates | `2D 10 63` | experiment |
| 64 | the I-cache half lock: 0 off, 1 on (an optional table byte: 0 table 0, 1 table 1), 2 SRAM probe, 3 cache-push check, 4 state | `2D 64` (state 2: on with table 1) | icl |
| 65 | **reserved**: a per-block gate's switch: 0 off, 1 on, 4 state | `2D 65` | - |
| **66** | **slot info** (any transport state) | `2D 66` | **slot read** |
| **67** | **slot pull** (stopped only) | `2D 67` | **slot read** |
| 68 | **reserved**: slot changed (Rytm -> host event `2D 68`; not built: the host polls 66, whose `gen` carries a change) | | slot read |
| 69 | **reserved**: sample take-over: 0 off, 1 on, 2 dry, 4 state | `2D 69` | - |
| 6A 6B 6C | **reserved**: unused as host ops, so an op and its report number stay one pair | | - |
| **6D** | **FX offload: 0 off, 1 on, 2 report only (caps3 bit 4 only), 4 state; 4 any time; without caps3 bit 4 0 / 1 stopped only, with it 0 any time, 1 stopped only, 2 stopped only from mode 0 (`2D 10 6D 2` while the transport runs, `1` malformed, and 2 on a Rytm without caps3 bit 4)** | `2D 6D` | **FX report**, FX gate |
| 6E..7F | free | | |

## 2D reports (Rytm -> host)

| op | meaning | line |
|---|---|---|
| 01 | TRANSPORT | 1032 seq |
| 02 | PATTERN | 1032 seq |
| 03 | SWITCH | 1032 seq |
| 04 | SCALE | 1033 seq2 |
| 05 | MUTES | 1032 seq |
| 06 | REC | 1032 seq |
| 07 | TEMPO | 1032 seq |
| 08 | SEQMODE | 1032 seq |
| 09 | POS | 1032 seq |
| 0A | EDIT | 1033 seq2 |
| 0B | DIRTY | 1033 seq2 |
| 0C | FILL key | 1033 seq2 |
| 0D | SOLO | 1049 |
| 0E | QPERF (knob, macros, flags) | 0.5.0 |
| 0F | scene | 0.5.0 |
| 10 | the host command's answer `<op> <status>` | 0.5.0 |
| 11 | param modulation status / full; LFO 2's status appended after pm's 8 bytes (caps3 bit 5) | 0.5.0 pm, LFO 2 |
| 12 13 14 | the scene edit: turn, gesture, knob press | scene morph |
| 15 | **reserved**: a planned trig report | - |
| 16 | **reserved**: a planned trig report's state | - |
| 17 | LFO 2's page: a track's settings edited on the Rytm `<kit> <t> {<hi> <lo>} x 8` (caps3 bit 5) | LFO 2 |
| **18** | **the PERF macros' amounts `<0> <flags> <mask hi5> <mask lo7> {<amount hi7> <amount lo7>} x n`** | **PERF** |
| **19** | **a kit's PERF depths on the Sidecar's fields `<kit> <num> <part> <n> {<track> <field> <macro> <depth>} x n`** | **PERF** |
| **1A** | **which track each shared voice plays: `<owners> <block hi7> <block lo7>`** | **voice owner** |
| **1B** | **a kit change's begin / end `<kit> <num> <flags>`** | **PERF** |
| 1C..5F | free | |
| 60 | load meter report | lm |
| 61 | the per-block gates' counts (an experimental meter; the host's `kLinkGates`) | experiment |
| 62 63 | (none: those ops answer through `2D 10`) | |
| 64 | the I-cache half lock's answer | icl |
| 65 | **reserved**: the answer of `5A 65` | - |
| **66** | **slot info reply / NACK** | **slot read** |
| **67** | **slot pull reply / NACK** | **slot read** |
| 68 | **reserved**: slot changed | slot read |
| 69 | **reserved**: sample take-over state | - |
| 6A | **reserved**: a take-over trig | - |
| 6B | **reserved**: a take-over release | - |
| 6C | **reserved**: the take-over's words | - |
| **6D** | **FX offload state: `<st> <mode> <gate> {<counter 3 x 7 bits>} x 6`, x 12 with caps3 bit 4** | **FX report**, FX gate |
| **6E** | **the FX report** | **FX report** |
| 6F..7F | free | |

### The slot read's messages (66 / 67)

| message | bytes |
|---|---|
| info request | `5A 01 66 <id> <first 1..127> <count 1..16> [<reserved>]` |
| pull request | `5A 01 67 <id> <slot> <offset 5> <frames lo7 hi7, 1..256>` |
| info answer | `2D 01 66 0 <id> <first> <count> <gen 5> <flags> {<frames 5> <fp 5> <hash 5> <size 5>} x count` |
| pull answer | `2D 01 67 0 <id> <slot> <offset 5> <frames 2> <crc 5> <gen 5> <flags> <the samples, 7-bit packed>` |
| refusals | `2D 01 66 <st> <id>`, `2D 01 67 <st> <id> <slot>`: 1 playing or paused (pull), 2 no such slot, 3 range, 4 busy (info: the slots changed while it was read) |

5-byte fields: 32 bits, 7 bits a byte, low first. `gen`: the load generation (moves when the slots' table or rows
change); `flags`: bit 0 busy (a change in the last 0.5 s), bit 1 no fingerprint read (info while the transport runs:
every fp 0), bits 2..6 reserved (0). Busy means only that: the Rytm cannot see a load or a recording until the table
or a row changes. gen covers the table and the rows, not sample RAM: bytes rewritten in place (the same pointer and
length) keep the gen, and only the fingerprint can show them, when they lie in what it reads. In the emulator no pull
has landed inside the stock loader's copy, so what a pull during a replace sees is not shown: treat it as untrusted.
The host's rules for a read (core/mod/rytm_slotwire.h `ReadGuard`): keep it only while every answer carries the info's
gen and none says busy, and only after a closing info of the slot (after its last pull) with that gen, not busy, and
the same frames, stock hash, size and fingerprint (when both infos have one); drop it at every hello from the Rytm (gen
restarts at 1 when the Rytm boots); with flags bit 1 an info's fp is unknown, never a fingerprint of 0. An earlier layout's full CRC and ready fields (6 bytes a slot) and its optional request
byte for the stock row are gone: the row is always there, the full CRC is computed on the host. Details: 0026's
design.md "sw"; the host's side: core/mod/rytm_slotwire.h (`enc_info_rep2`, `enc_pull_rep2`, `dec_reply2`).

### The FX report (6D / 6E)

FX OFFLOAD lets a host run the send effects itself: while it is on, the Rytm reports the words its own delay and reverb
read. A Rytm without caps3 bit 4 still runs its own effects; nothing in this section changes what is heard. With caps3
bit 4, mode 1 also stops them ("The FX gate", below). The switch is `5A 01 6D <mode>`: 0 off,
1 on, 4 state. On and off are accepted while the transport is stopped; while it plays or is paused they are refused
(`2D 01 10 6D 02`, the mode unchanged; with caps3 bit 4 an off is taken at any time, "The FX gate"), and a malformed
request (not two bytes, another mode) is refused `2D 01 10 6D 01`.
The state command is answered at any time. Every accepted request is answered `2D 01 6D`, with these exceptions: a request
that arrives while the port is down, before the first hello is out, or while the link is quiet is dropped, not kept for a
later link (send it again after the hello). State answers and the unasked state message leave in the order they are
built, through one ring; an answer carries the mode and gate as they are when it is sent, never older than the request
it answers. Requests that arrive while an answer is still owed or a re-hello waits, or two within one UI tick (50 ms),
are folded: only the latest switch among them (0, 1 or 2) is applied, a state ask among them changes nothing and
cancels no switch, and one answer follows. So `on` followed at once by `state` applies the `on` and is answered once,
with mode 1; `on` followed at once by `off` applies only the `off`. **A host sends one command at a time and waits for
its answer before the next.** That fold rule is not on every build: a build with the FX report made before it folds the
old way, where a state ask folded after a switch replaces it (the switch is lost, and the answer carries the old mode).
Every build with caps3 bit 4 has the new rule, but a build without bit 4 can have either, and its caps3 (9) is the same
word: the hello does not tell the two apart. So a host never relies on a fold; the rule that is right on both is to wait for
the answer to a mode request before sending a state ask. A request that arrives while a hello is waiting for room in
the ring (a stock dump is under way) is kept and answered behind the hello.

| message | bytes |
|---|---|
| state answer | `2D 01 6D <st 0> <mode 0/1> <gate 0> {<counter: 3 x 7 bits, high first>} x 6` (29 bytes with the framing) |
| report | `2D 01 6E <ver 1> <seq> <flags> <tempo: 3 x 7 bits> {<word: hi lo>} x 18 <level: hi lo> {<DEL hi lo> <REV hi lo> <PAN hi lo>} x 12` (124 bytes with the framing) |

Without caps3 bit 4 `st` and `gate` are reserved (0); with it `gate` is the FX gate's state and 6 counters follow (below). The state's counters, appended only and never reordered: ons, offs, refused while the
transport ran, quiet clears, reports sent, reports deferred. A report holds the words the Rytm's send FX read, as the
effective words while the transport plays (the knob, p-locks, LFOs, scene, PERF macros and a host's parameter modulation are
all in them; stopped: the live kit's, see below): the 18
words of the FX track's delay and reverb, in this order: TIM (the delay time: a note step in 1/256, always synced to
the tempo), X, WID, FDB, DHPF, DLPF, DREV, DVOL, DOV, DROUTE (0 PRE, else POST), PRE, RDEC, RFRQ, GAI, RHPF, RLPF, RVOL,
RROUTE; then the FX track's level (it scales both returns); then each voice track's DEL, REV and PAN (track 1 first;
a track's words are what the stage reads for it). A word `w` is sent as `hi = w >> 8 & 0x7f`, `lo = w >> 1 & 0x7f`
and read back as `w = hi << 8 | lo << 1`; a knob value is `hi`, the low bits are the fine steps. A route is PRE when
`hi` is 0. `seq`: reports sent, modulo 128 (a report that waited moves nothing). `flags`: bit 0 the transport plays or is
paused, bit 1 reserved, bits 2..6 0. `tempo`: the Rytm's tempo in 1/120 BPM (15240 is 127.0): the delay's length is
`((w + 256) x 48000 >> 10) x 900 / tempo` frames at 48 kHz for TIM's whole word `w` (`(hi + 1) x 90000 / BPM` for a whole knob
value), so a host needs both. Fields are only ever appended after the tracks: a
host reads the bytes it knows (at least 116 data bytes).

A report goes out when any of it changed since the last one sent, and at least once a second, at most one a UI tick, after
the slot read's answer and with the lowest ring ceiling of the senders (the ring must hold at most 2140 bytes: a report
waits while a stock dump or a long answer is in it, and is built again from the live words at the next tick, never
queued). The first report after an on and after every hello is a full one. A report may mix the words of two audio
blocks. A p-lock on an FX word reaches a host up to a tick (50 ms) after its step. While the transport is
stopped the report follows the live kit: a pattern on another kit, or a kit loaded from the KIT menu's LOAD KIT, shows its FX
words in the next report, before PLAY, and a knob turn or CC shows at once (a knob's turn reaches the live kit up to about a
second after it moves). Stopped, the report holds the kit's value with the live offsets: a word under an engaged scene lock is the scene's
value; a PERF macro, an LFO and a host's parameter modulation offset are added to the kit's value (and, by the same rule, a
velocity / aftertouch / CONTROL IN route: read from the code, not yet tested); an LFO on a reported word makes it up to 20 reports a second while stopped too. Known limits, only between a
kit change and the FX track's first trig: a host's parameter override (or morph) is exact only once the track has trigged
since the kit load, and an offset that saturated the previous kit's word (at 0 or the top) is not recovered; until that trig
the previous kit's LFO settings modulate the word, as the Rytm's own effects hear it. While the transport plays or is paused the report holds the words the Rytm's effects read (the
effective words); a kit that was changed while stopped is in them from the FX track's first trig, so with no trig on the FX
track's first step the report can step from the new kit's words to the previous kit's at PLAY, as the Rytm's own effects do.
Host advice: at PLAY with no FX trig on the first step the report can step back to the previous kit's values until the FX
track's first trig, as the FX stage itself does; the flags bit tells the host the transport is playing.

The mode is off after every boot. It is kept through a port drop (the host resumes with the first report after the new
hello, without a new `on`) and through a project load, and cleared by a link nobody has spoken on for 10 s (a host
that never sent a message since the port came up) and by power off. Without caps3 bit 4 a host that dies while the port
stays up (its process ends, the cable stays in) is not detected: the mode stays on and the reports go on, at least once a
second, until the port drops or the Rytm is powered off; with caps3 bit 4, mode 1 clears itself 10 s after the host's
last FX request ("The self-clear", below). A host therefore reads the state (`4`) after its hello and sets the mode it wants.
Nothing is sent while the port is down, before the hello is out, or while the link is quiet.

### The FX gate (caps3 bit 4; wire fixed; a release carries it once its unit checks are signed off)

With caps3 bit 4 the switch has four values and mode 1 stops the Rytm's own delay and reverb: the audio interrupt skips
the FX block (the send buses, both processors and what feeds them) while the gate is closed, and the FX return outputs
read 0. The Rytm's FX returns then carry only what a host sends back on its USB audio. The report (`2D 6E`) goes on as in
mode 1 without the gate: its words do not come from the skipped block.

| mode | meaning |
|---|---|
| 0 | off: no report; the gate opens (a flush, below) |
| 1 | on: the report, and the Rytm's own send FX stopped (the gate closes in the next audio block) |
| 2 | report only: the report, the Rytm's own send FX running (the gate opens, as for 0) |
| 4 | state |

**When a switch is taken.** Only a close cuts a tail, so only a close needs the transport stopped: 0 is taken in any
transport state (playing or paused too); 2 is taken in any transport state when the mode is 1 (an opening, as 0) and
while the transport is stopped when the mode is 0; 1 only while the transport is stopped. A 1 while the transport plays
or is paused, and a 2 then with the mode 0, are refused `2D 01 10 6D 02` (the mode unchanged, counted). A 0 with the
mode 0 is taken and changes nothing (no opening, no flush); a 2 with the mode 2 likewise. An opening while the
transport plays runs its flush as any other. A close cuts a ringing tail of the Rytm's own FX at once: both FX outputs
read 0 from the next audio block, and the delay's and the reverb's line state stays as it was at the close.
**A Rytm whose hello lacks caps3 bit 4** (a build before the gate, or one whose gate failed its boot self-check) refuses
2 as malformed (`2D 01 10 6D 01`) and takes 1 as report only; the answer's mode byte is only ever a mode the link's caps
allow (0 / 1 without bit 4, 0 / 1 / 2 with it). A host sends 2 only to a hello with bit 4.

The state answer with caps3 bit 4 (47 bytes with the framing):
`2D 01 6D <st 0> <mode 0/1/2> <gate> {<counter: 3 x 7 bits, high first>} x 12`

- `gate`: 0 open (the Rytm's own FX run), 1 closed (stopped), 2 flushing (opening: FX running, their outputs muted). It is
  the audio interrupt's state as the UI task last read it: the answer to an accepted 0 / 1 / 2 may still carry the old
  state. Within one UI tick (50 ms) the gate byte shows the switch: 1 for a close, 2 (flushing) for an opening; an
  opening reads 0 only once its flush has ended (2.0 to 4.0 s, below). A host asks the state (4) again about 50 ms after
  an accepted switch.
- The counters: the first six as before (ons, offs, refused while the transport ran, self-clears, reports sent, reports
  deferred), then closes, opens, flushes ended by settling, flushes ended by the cap, self-clears while the transport
  played, latch mismatches (0 by design: the skip of the FX block is decided once a block for both of its parts).
  Appended only, never reordered; a host reads the counters it knows. Counter 4 is the FX report's "quiet clears" and
  counter 11 was named "quiet clears while the transport played": the same bytes in the same places; with caps3 bit 4
  they count every clear the Rytm makes itself (the self-clear and the quiet, below).

**The flush.** Opening (0 or 2 after 1, or a self-clear) runs the Rytm's own FX again with their outputs muted, so no
glide of the delay time is heard. The flush does not clear a tail frozen at the close: the delay and the reverb run on
from the line state the close left, and what of that tail is still in a line when the flush ends is heard (a long reverb,
a delay with feedback, a delay time over the flush's length); nothing here promises that it is not.
**`FXG_FLUSH_MIN` = 3000 audio blocks = 2.0 s** is the one timing
constant of the gate a host depends on. Every opening mutes the Rytm's own FX for at least `FXG_FLUSH_MIN`; the flush then
ends once the delay's read position has held still for 16 blocks, at the latest at 2 x `FXG_FLUSH_MIN` (4.0 s: a delay time
an LFO or p-locks keep moving). A 1 during a flush closes again at once (outputs stay 0).

**The self-clear.** While the mode is 1 the Rytm counts the UI ticks since the host's last FX request, a well-formed
`5A 01 6D <mode>` (0, 1, 2 or 4; one refused because the transport plays counts, a malformed one does not). Nothing
else feeds the count: not the keepalive `3C`, not screen frames or keys, so a host whose FX logic has stopped while the
rest of it still talks is not taken for alive. After **`FXG_HOST_TICKS` = 200 UI ticks (10 s)** with no FX request the
mode clears to 0, in any port state (with the port down the count runs on through the drop, and a port that comes back
does not reset it) and in any transport state: the gate opens with its flush and the Rytm's own FX come back, at the
latest about 12.1 s after the last FX request (14.1 s when the flush runs to its cap). It is counted (counter 4, and
counter 11 when the transport played). When it clears with the port up and the hello out, the Rytm sends the state
message `2D 01 6D` unasked (mode 0, the gate as last read: 1 or 2), so a host that still listens learns at once; with
the port down nothing is sent, and the host's state ask after its next hello tells. Nothing is restored when the host
comes back: a 1 while stopped closes again, a 1 while playing is refused. A host that keeps mode 1 therefore sends an FX
request (the state ask is enough) well inside every 10 s, and asks again after every hello. In mode 0 nothing is
counted (nothing to clear), nor in mode 2 (the Rytm's own FX run).

**Quiet, drop, load, power.** The link's quiet (10 s with no host message at all since the port came up, as above) also
clears the mode, in any mode and transport state, counted the same way, with the flush as for an OFF; in mode 1 the
self-clear comes first (it counts from the last FX request, which is never later than the last message), and both in
one tick count once. A port drop alone changes nothing at once: the gate stays closed while the self-clear's count runs
on. A project or kit load keeps the mode and the gate. Power off: the gate is open after every boot (the mode is off).
A Rytm without caps3 bit 4 has no self-clear: the FX report's rules above hold there.

**What a host may play.** A host plays its own FX return in place of the Rytm's only on a link with caps3 bit 4 and the
last state answer saying mode 1 and gate 1 (closed); anything else (bit 3 only, mode 2, gate 0 or 2) means the Rytm's
own FX are, or are about to be, heard.

### LFO 2 (5A 0D; caps3 bit 5; emulator only)

LFO 2 is the Rytm's own LFO a second time on each track, with its own settings and state, running only while the FX
gate is closed (FX offload mode 1, gate 1): the room the skipped send FX free pays for it. The host sends the tables;
the Rytm keeps one table a kit (128) and runs the active kit's.

- `5A 01 0D 00`: off, every kit's table cleared (a step to the base, no fade).
- `5A 01 0D 01 <kit> <t> {<hi> <lo>} x 8`: one track of one kit (t 0..12).
- `5A 01 0D 02 <kit> <mask lo7> <mask hi6> {{<hi> <lo>} x 8} x n`: a kit's tracks, n = the mask's tracks in order; the
  kit's other tracks off.

The 8 values are LFO 2's words 1..8 in the order of the Rytm's own LFO words: MUL WAV MOD DST SPD FAD SPH DEP, each the
stock word >> 1 in 14 bits (`v = hi << 7 | lo`, the word `v << 1`). MUL <= 23, WAV <= 6, MOD <= 4, DST <= 41 or 127
(the track off); SPD, FAD, DEP 8.8 with 0x4000 = 0. A track is on when its DST <= 41 (the Rytm derives the mask). A
table sent while the gate is open waits and runs once it closes. Done ops are not answered; refusals are `2D 01 10 0D 1`
(malformed: a length, a byte over 7 bits, a kit, t > 12, a value out of range, DST 42..126) and `2D 01 10 0D 2` (not
available: no caps3 bit 5).

LFO 2 stops, and its last step fades to the base over 32 audio blocks (21 ms), at a port drop and at a new hello (not
at a re-hello, `3C 01 01`), both seen within a UI tick (50 ms), and when the gate opens after it ran (the FX offload
off, its self-clear): it stays off until the host's next `0D` table. A track that comes on starts from the cleared
state (phase 0); a kit change keeps the state, as the Rytm's own LFO, except across a kit with no LFO 2 track (LFO 2
stops there, a step, and the next kit's tracks start cleared). A table waiting for the gate, or for a kit with
tracks, starts within a UI tick of the gate closing or the kit loading.

The Rytm edits the same tables on its own page: the LFO key's page 2, "LFO 2", drawn as the stock LFO page (the same
knobs, ranges, steps and value texts; DST the stock LFO's destination list of the track, None = 127), on the active
kit and the selected track, with or without a host. An edit made with no host never sounds: LFO 2 runs only while a
host's FX offload closes the gate, that host's hello stops LFO 2, and its tables then replace the Rytm's (edits made
after the hello run, as the host's table). Each edit is reported as `2D 01 17 <kit> <t> {<hi> <lo>} x 8`, the
body of `0D 01` with the track's words when the report goes out (never words of a `0D` the Rytm is still storing; edits within a UI tick share one report; a track off
reports DST 127), so the host stores it as the host's own: it sends no `0D` back for it. Reports the port did not
take are dropped at the next hello (any, `3C 01 01` too) and at a drop: the host sends its tables after each hello.
A fine DEP's lowest bit is not on the wire (`v = w >> 1`, both ways).

`2D 01 11` (the answer of op 07) appends 4 bytes after pm's 8: `<flags> <mask lo7> <mask hi6> <why>`. flags: bit 0 the
clone is in place, 1 refused, 2 on (a table in force), 3 the gate closed, 4 LFO 2 ran in the last block, 5 fading.
The mask is the active kit's running tracks; why: 0, or the boot refusal (1 the running code's hash, 2 a word or an
operand, 3 the read-back, 4 no clone for this OS). A host that reads 8 bytes is unchanged.

Other top-level commands are outside this table; one note: `51` host -> Rytm is 0029's FULL NAMES (0022's router sends it
there), so a new Rytm -> host `51` must not be routed back in by a host.

## The owner of a shared voice (`5A 01 0F`, `2D 01 1A`)

RS/CP, MT/HT, CH/OH and CY/CB each share a voice. While a host asked for it, the Rytm tells which of the two a voice plays
(mods/0025-sendfx-report/design.md "The owner of a shared voice"). All fields high byte first.

- `5A 01 0F <0 off | 1 on | 4 state>`, answered `2D 01 10 0F <0 done | 1 refused>`. No hello bit: an older Rytm refuses it. The
  switch stays on over a port drop; a quiet link (10 s without a host), an off, and no ask within 4 s after a hello clear it.
- `F0 7D 52 54 2D 01 1A <owners> <block hi7> <block lo7> F7`, 11 bytes. Owners: bit 0 RS/CP, 1 MT/HT, 2 CH/OH, 3 CY/CB, set = the pair's
  second track; always all four. Bit 6 (`40`): a state. The block: the low 14 bits of the audio block counter (32 frames each).
  - **a change** (bit 6 clear), from the audio interrupt: the block is the one of the change; sent 2 blocks after it, up to 5 when
    more hits follow. Two changes within the wait: one message, the first one's block, both changes' owners.
  - **a state** (bit 6 set), from the UI task: these owners hold after that block, the last one that ended. After an on, a state ask, a
    hello and a port that came up: at once and 50, 100 and 250 ms later. After a change: 20 ms (the next 50 ms tick then) and 250 ms later.
- A host takes every change. It takes a state only if its block is 8 or more after the last change's: the two come from two parts of the
  Rytm and a state read in a change's wait can arrive after it. The states' blocks also tell it how long a message takes.

## PERF on the Sidecar's parameters (`5A 01 0E`, `2D 01 18 / 19 / 1B`)

The final amount of each PERF macro, whatever moved it: a pad, QUICK PERF, a CC, an NRPN (mods/0026-remote-ui/design.md "PERF on the Sidecar's parameters"). All fields high byte first.

- `5A 01 0E <0 off | 1 on | 4 state>`, answered `2D 01 10 0E <0 done | 1 refused>`. No hello bit: an older Rytm refuses it. The switch stays on over a
  port drop; a quiet link (10 s without a host), an off, and no ask of any mode within 4 s after a hello clear it: a host asks at every hello.
- `F0 7D 52 54 2D 01 18 <0> <flags> <mask hi5> <mask lo7> {<amount hi7> <amount lo7>} x n F7`, 14 to 36 bytes. Mask bit m: macro m + 1 is in the message;
  amounts in the macros' order, 14 bits: stock's word / 2 (0..0x3fff; the pot's top 0x3fc0, a CC's 0x3f80). Flags bit 0: the macros are muted
  (FUNC + QUICK PERF); the amounts stay as they are. A message with all 12 is a state: after an on, a state ask, the port's return, a mute
  change, and 250 ms after the last change.
- At most one message in 20 audio blocks (13 ms), 12 (8 ms) when a macro leaves 0 or comes back to it. Stock smooths an amount by 3 % a block (1500 a second)
  before it uses it; a host does the same.
- `2D 01 19 <kit> <num> <part: 1 the first, 2 the last> <n 0..10> {<track 0..12> <field, 40h: negative> <macro 0..11> <depth 0..127>} x n`, 12 to 52 bytes: kit's
  whole table in one to five messages, ahead of the kit's use. Field: a drum track's 0 / 1 SFX1 / SFX2; track 12 (FX): 0..3 the hi halves of
  the words 38..41, 4..7 their lo halves (SEND FX 1's P2 P4, SEND FX 2's P2 P4, then the P3 P5 of both). The entries keep the kit list's order: stock clamps after each. `num`: 1..127, another
  one with every change of the kit's table; 0: it has none. After an on, a state ask and a port drop too short for a hello all tables that are not empty come again, the active kit's first.
- `2D 01 1B <kit> <num> <flags: 1 the end, 2 the macros muted, 4 a state>`, 11 bytes, from the audio interrupt: the begin before the first `20` of a kit change,
  a kit or project load (and of the answer to an on, a state ask, the port's return), the end after the last, when `num`'s table is on its way or out. A host keeps the old
  values and depths until the end and then takes both; an end whose `num` it has no table for: no depths until it comes (a state ask brings it). Flags 4, from the UI task 250 ms after an end:
  the kit and `num` once more; a host in a begin .. end leaves it.
- A new depth is taken on the Rytm's panel only while the switch is on (else refused with a message).
