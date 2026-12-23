# Emulator suites

`tools/emu/*_emu.py` are the emulator suites: each boots a build in rytm-emu (`RYTM_EMU`) from a saved post-boot
snapshot (`tools/emu/us_base.sh TAG` makes it once a build) and checks one area. Every suite takes `TAG all` or
`TAG TEST [TEST ...]`.

## How to run them

```
tools/emu/us_base.sh TAG                          # once, right after building TAG
tools/emu/suites.py TAG --changed REV --plan      # what would run, and why (runs nothing)
tools/emu/suites.py TAG --changed REV             # after a change: only the suites covering what changed since REV
tools/emu/suites.py TAG --full                    # once, before a flash (every suite)
tools/emu/suites.py TAG rled sq                   # named suites
```

- `us_base.sh` takes the base at the UI task's tick (the clock is then the next whole M after the tick's entry, `{"clock", "tick"}` in
  the base's json), so every build's base has the same phase against the tests' key and knob times; `US_BASE_FIXED=1` makes
  the old base at a fixed instruction count. Bases made before the change are on the fixed count: make a tag's base again
  to move it over (suites that read the base's clock take it from the json: frz does).
- `--changed REV`: the files differing from REV (commits, uncommitted edits, untracked files; `A..B` for a range)
  pick the suites: a mod's files the suites about that mod, a suite script that suite and the suites importing it,
  `mods/0000-shared`, `registry/`, `re/symbols.toml`, the build tools and the bases every suite. Docs and the RE notes
  pick none. The stock-site mods no suite is about (0002..0013, 0020) pick a quick smoke set (frz td fxin rui sv);
  `--full` covers them before a flash. A path not in the map picks every suite (and says so: map it in `suites.py`).
  A new `tools/emu/<x>_emu.py` not yet in `SUITES` runs alone (with a note to register it), not every suite.
  `re/os/` (the OS ports' address maps) picks every suite, on purpose.
  A change in the Sidecar host's checkout (`RYTM_TEENSY`) is outside this repo: `--host-changed REV` (alone, or with
  `--changed`) picks rui, pm, sv and bk when its `sim/protocol.py` or `sim/remote_ui.py` differs from REV.
- `--full` fails a suite on any skip line that is not on `SKIP_ALLOW` in `suites.py` (each allowed test for its own
  wording only). A machine without the timing emulator (`DTEMU_TIMING`, `RYTM_EMU_TIMING`) or without a dtboot option
  a suite uses (`--usb-host-gone`) prints skips there, so `--full` goes red for the machine, not the build: run
  `--full --plan` and `suites.py` notes first, and fix the environment before the real run.
- Output: one line a suite (verdict, PASS / FAIL counts, seconds, log path), a failing suite's FAIL lines, the wall
  clock. **Read a log only when its suite failed**, and then grep the log path that suite's line prints
  (`grep -n FAIL build/suites/rled.log`): the logs are 1..63 KB of PASS lines. With the external SSD mounted (see
  `suites.py`'s doc) the logs and summaries are in `$SIDECAR_SSD/out/<tree>/<tag>/suites`, `build/suites/LATEST` says
  so, and the internal disk's earlier `*.log` / `summary.*` are moved to `build/suites/stale/` (never read those as the
  run's verdict).
- `RYTM_TEENSY` must point at a Sidecar host checkout of the build's version (its `sim/protocol.py` and
  `sim/remote_ui.py`; for 0.5.0 builds a 0.5.0 one such as `sidecar/firmware-050t`). The default `../rytm-teensy`
  rarely exists beside a worktree, and an older protocol module makes `rui`, `pm` and their importers stop with a
  traceback (no `HOST_CMD`) instead of failing a check.
- `din` (0032, stock's DIN MIDI OUT) needs an emulator that sends DIN MIDI at the wire's rate (`DTEMU_DIN_TX=1`,
  `dtboot --midi-out-times`): its checkout is `RYTM_EMU_DIN`, else `RYTM_EMU` (fw and sections are always `RYTM_EMU`'s).
  Without `RYTM_EMU_DIN` on an emulator that cannot, its tests are SKIPs (allowed in a `--full` run and printed there): a flash
  candidate needs the suite's own run on the machine that has it. Its runs slow the CPU (`--ips`) to where the build meets the race; after
  a change that moves the timing, find the band with `din_emu.py TAG sweep` and set `DIN_BAND`.
- `skips` (core-ar2's exact skips, on at boot from 0027) has a test (`busy`) that runs the timing emulator: its
  checkout is `RYTM_EMU_TIMING`, by default `rytm-emu-timing` beside `RYTM_EMU` (its `dtboot` with `RYTM_EMU`'s fw
  and sections). Its `null` test reads the codec's 16 channels (`dtboot --wav`); its docstring says why the playing
  window compares channels 0..11 only (the emulator's analog voices take the control frame when the CPU sends it, so
  the four FX returns 12..15 move with timing). Its `fxblock` test is the FX skip's deterministic check: one FX block
  at a time from a snapshot at the block's first instruction (`--break`), the skip as booted and poked off, with a
  poked receive frame and gains (the analog model is not in a snapshot), compared word for word.
- Runs that a test compares with each other (the `null` tests of `skips`, `lm`, `icl`, `fxo` and `fxg`) go from one
  point: `us_emu.aligned()`. The link guard (`linkreset.py`) reruns a run whose restore resets the link from a cut 5 M
  later, and a host message early in a window can prime the link so that only one run of a pair moves. Two windows 5 M
  apart differ by a few LSB in a reverb tail with no change in the code (x36b, x36d). When the runs moved differently,
  the others run again from the same cut; what is compared, and how exactly, does not change.
- The same guard looks at the end of each `--usb-host-gone` window (the host's return is a second enumeration, and the
  stall check can drop the port 120 M after it): a run whose window end is followed by a stall drop in 150 M goes again
  with the end and every later event 5 M later. `us_emu.py` and `lpg_emu.py` pass the snapshot's clock for it. The count
  is the last of a run's status lines (`--every` prints it in each).
- The suites that read the Rytm's MIDI from `dtboot --ob-link` (fxin, sv, bk and lpg) share `obclient.py`. The emulator
  does not wait for the link's client: it drops the Rytm's USB MIDI until the client has said hello, so a client that
  starts late on a loaded machine misses the run's first messages (fxin gainstale's port-up 27 00, sv leave's 29 0 0) and the
  test fails on a good build. The client polls every 5 ms; a run whose link took fewer MIDI bytes than the Rytm sent
  (dtboot's `usb midi out` against `midi to host`) prints `HARNESS: ob-link client late` and goes again, up to 3 runs
  (`OBLINK_ATTEMPTS=1`: the old harness); what is still lost fails the suite's "the client was there for all of the Rytm's MIDI".
  A host that stops on purpose (`stop_at`) is never rerun. `OBLINK_CLIENT_DELAY=SECONDS` delays the first attempt's client,
  the late start made deterministic (`tools/test_obclient.py` and a run of either suite with it). A host that was killed or crashed fails the suite's check too.
  A host that stops on purpose (`stop_at`) has its own check name (it claims nothing about the Rytm's MIDI after it). The Rytm does not
  wait for its host either: one that answers late leaves its emulated clock behind (dtboot's `frames short`), so a host message "at t" lands
  later; bk's runs with timed sends go again then (`obclient.run(timed=True)`) and fail "the host kept up with the Rytm's clock" if they
  stay behind. The done-file holds the suite process's pid (`OBLINK_OWNER`), so two suite processes drawing one port do not meet.
- `skips costlfo` has two bars: the LFO pass's instructions a call (exact: the cut coming back adds 65) and its time,
  at most stock's + 0.6 us a block (`LFO_US`: the build's layout alone moves it by 0.17..0.40 us, the cut by about 1).
- `tools/emu/known_failures.json`: the checks that fail on every build and are not regressions (suite, the check's whole
  name as the FAIL line prints it, reason, since; `detail` to pin the line's detail too, `stem` for the name's passing form,
  `flaky` for one that fails only sometimes). A suite whose only failures are listed ones gets the verdict
  `KNOWN` (rc 0, no failure): each listed FAIL line is printed under it with its reason, and `summary.json` has them under
  `known`. A listed check that passes (a PASS line with its stem, not `flaky`) is reported as `UNEXPECTED PASS`: take it out
  of the file. Any other FAIL line, a failure the end line names that is not listed, a listed check with another detail, a crash or an exit
  without a FAIL line keeps the suite `FAIL`.
- `tools/fixloop.sh TAG SUITE:TEST[,TEST] ... [SUITE]`: the small-fix loop in one command: `build_rui.sh`, `verify`, `us_base.sh`,
  then the named tests as their own `suites.py --tests` runs, at most `-j` (2) at once and within the shared pool of emulator
  processes (`EMU_POOL`, 6), and one summary line (`tools/fixloop.py` says what it does and writes: `build/fixloop/TAG/`).
- Named runs delete their end snapshots unless a test failed: a suite script run by hand (and a `suites.py --tests` run)
  deletes the `.snap` files it made in `build/emu/TAG` at its end when it passed (`snapclean.py`, imported by every suite
  script); a failing run keeps everything of it; `KEEP_SNAPS=1` (`suites.py --keep-snaps`) keeps them.
- `-j N` (default 6). `rui` is rerun alone when it fails in the parallel phase (real-time host threads; it can flake
  under load); the alone result is its verdict, and both are in `build/suites/summary.txt`.
- `rled` runs as 7 shards (subsets of its tests, `UPKEYS` / `STOCKUP_KEYS` for its two key sweeps), each its own
  process: every check still runs. It falls back to one process when `sections/rled_stock.snap` is missing (the plan says so); a test
  / key added to `rled_emu.py` and not to `RLED_SHARDS` / `RLED_UPKEYS` in `suites.py` is a hard error at startup.
  `--no-shard` turns sharding off.
- `us`, `sfu`, `sfx`, `md`, `sq`, `bk`, `ms`, `pj`, `skips` (4 shards of about 700 s; it was one 2700 s process) and `icl` (3
  shards of 400..500 s; it was one 1330 s process) also run as shards (`SPLITS` in `suites.py`, the
  tests balanced by their seconds in a full OS 1.74 run; sfu's `pages` + `names` and sq's `pin` + `pinvel` stay together,
  as the second reads what the first made; sfu's and sfx's `stock` sit with the test whose result they read). A
  sharded suite's PASS count is higher than one process's: each shard repeats its setup checks. Its `.times` are
  per shard (`us.1.times`, ...); the merged log is `us.log`. A table that no longer matches the script's `TESTS` (a test in no shard, a
  shard naming a test the script does not have, a test in two shards, ms's `PAGECTX` groups against its `CTX`) is a hard error
  at startup of every `suites.py` run (`table_problems()`): a test in no shard would silently not run.
- Measured 2026-11-19 (OS 1.74, `--full -j 4`, same tag both runs): 5050 s before these shards, 3588 s after, the
  same checks and verdicts (rled's two known stockupkeys CLASH fails in both). The longest jobs now are sfx's and
  sfu's shards (~500..970 s); rled's 7 shards take ~640 s together.
- `build/suites/est.json` keeps each passing job's seconds, so `--plan` and the longest-first order use the last run's
  times, not the table's.
- Files: `build/suites/SUITE.log` (full output), `SUITE.times` (each line with its seconds since the start: where the
  time goes), `summary.txt` (as `build/suites/run.sh` writes it), `summary.json`. Each job's scratch dir
  `build/emu_jobs/JOB/` (its `.snap` files deleted at the end unless `--keep-snaps`).

`build/suites/run.sh` (all suites, no selection, no shards) still works.

## What costs time (measured 2026-10-29, rel0-3-0, run.sh -j 5: 6099 s wall)

- `rled`: 6099 s alone, the whole run's tail (every other suite was done after 2061 s). 603 dtboot runs, 723 s of
  emulation; the rest was `stock_state`'s 47 dtpeek processes a state (one a 256-byte item), about 0.2 s each.
  Now one dtpeek a range (5 a state, the same bytes, the same items).
- `us` 1649 s, `sfu` 1193 s, `pj` 904 s (860 s of it emulation), `sfx` 709 s, `bk` 665 s, `sq` 597 s.
- Boots: every dtboot run starts from the post-boot snapshot (9 MB), not a cold boot; only the tests about cold boots
  / power-off do.

## The codec capture in a run from a snapshot

dtboot keeps the codec's capture ring (the last 24000 frames, 0.5 s) in every snapshot, and a run without `--wav` never
drains it. A `--wav` run from a snapshot therefore carries it out in one of two ways, by `--every`: with a status line
every few M (`fxo_emu.run`, every 1 M) the wav starts with the audio of the run that made the snapshot: the ring holds
23999 whole frames, and until the first status line the run's frames push the oldest of them out, so 23999 - 240 x every
carried frames, then the whole run (240 frames a M: 48000 a second, 200 M a second; a 400 M run with a status line every
1 M is 23759 + 96000 frames). With `--every` as long as the run (`Emu.run`) the ring is overwritten and the wav is only
the last 24000 frames. A test that reads such a wav by time (a window, "0 from here on") uses
`skips_emu.wav_run(path, length, every)` on a status-line run: it keeps the wav's last 240 x length frames and fails its
check if the carried part is not 23999 - 240 x every frames to within 8. Frame f of the result is f / 240 M into the run.
A test that only compares two wavs from the same snapshot sees the same carried frames in both and is not affected in
its result, but with `--every` as long as the run it compares only the run's last 0.5 s.

## The area and `--count`

Since 0021 lives in elekloader's area (mdpage), a few of `us_emu.py`'s `--count` hooks are area addresses
(0x47BE....), past dtboot's 8 MB hook window, which panics "outside the hook window". dtboot needs `HOOK_WINDOW` =
0x0800_0000 (src/cpu.rs).

## Old-format fixtures and the reader

`tools/emu/mk_fixtures.py` makes `tools/emu/fixtures/old051/*.slot.gz` (five +Drive slot images, 68 KB gzipped in all, of
0.5.1.1 on OS 1.74) and `tools/oldfmt.py` reads them; `tools/emu/imp_emu.py old` checks the reader against what the
0.5.1.1 build reports for the same project (`TAG` default `rel0-5-1-1`, its `us_base` first). `tools/test_oldfmt.py` is
the emulator-free part (CI). A project is made as the firmware makes one: CREATE NEW, values into the stored arrays, power
off, cold boot (the firmware loads them), SAVE PROJECT AS 003; the image is read from the card file. Redo them with
`mk_fixtures.py [NAME ...]` (about 3 to 6 minutes each: the poke list is long); the same inputs give the same bytes.
