# Installing the Sidecar mods from the elekloader web page

The Sidecar's mods for the Analog Rytm MKII come as an [elekloader](https://github.com/irpina/elekloader) module. You
build your own firmware file from it in the web page at <https://irpina.github.io/elekloader/>, on your own computer,
from the stock OS file you download from Elektron. Then you flash that file like any OS update.

The Rytm firmware 0.5.3 is built for **OS 1.74 only** (the OS Elektron offers now): there is no 0.5.3 build for
OS 1.73. A Rytm on OS 1.73 needs Elektron's stock OS 1.74 first (below, "From 1.73 to 1.74"). elekloader refuses a
module made for another OS. The 0.4.4 release still has builds for both OSes. Read the whole page once before you
start, the recovery section included.

## What you need

| file | what | sha256 |
|---|---|---|
| `Analog-Rytm_MKII_OS1.74.syx` | the stock OS 1.74, in Elektron's `Analog-Rytm_MKII_OS1.74_dist.zip` | `cb0f99d620edde994fb860c0e79cc2464e427d06882828cfdfb00fc53700e123` |
| `core-0.23.elemod` | elekloader's core-ar2 0.23 at `a3b106ff71632d03489a42c839b0e8076c93c663` with our patches, for OS 1.74: the boot copier and hook bus every elekloader mod builds on | `b779f4e8fe4b42e6ab63771b91ba6d92c6447be2d196462de4c5dc576839eeff` |
| `rytm-sidecar-0.6.0-os1.74.elemod` | the Sidecar mods, all in one module, for OS 1.74 | `e8f569ca98fb5a5b43024a06aab964b7e6d3e9f38533315e86368fef09427e65` |

The two `.elemod` files are published together, with the storage lockfile `analog-rytm-mk2.lock.json`, `SHA256SUMS`, `LICENSE`, `NOTICE`, `TOOLCHAIN.txt` and the
source of elekloader's parts (`elekloader-a3b106f-core-ar2-src.tar.gz`, `elekloader-a3b106f-src.tar.gz`). Check both
hashes before you use them.

The bundle does not contain 0031-remote-keys (REMOTE KEYS, analoghealth's remote keys and diagnostics): it is a
development and test feature only, left out of production builds; its sources are in this repository (README,
"REMOTE KEYS"). The bundle does contain 0026's freeze probe: if the
Rytm's UI task ever stops for over 2 s, the Sidecar's log shows `rui: FREEZE PROBE` with where it stopped.

You also need, for flashing, Elektron Transfer (USB), or C6 / Transfer's legacy mode and a DIN MIDI interface (for the
recovery route).

The Sidecar module holds, built for one set: 0021 (the external machines), 0022 (the SysEx router), 0023 (the TEENSY
drive), 0025 and 0029 (the send FX), 0026 (the remote UI), 0030 (FX in) and 0032 (a DIN MIDI OUT fix). They come as one file because they only work together: their parameters are fixed at build time,
and they call each other at fixed addresses.

## Before the first time: back up, and prove recovery

1. Back up every project, sound and sample with Transfer.
2. Make sure the recovery route works on your unit: one full DIN reflash of your stock OS file through the STARTUP
   menu (below). Recovery is the stock file of the OS you want to be on, and both directions work with Elektron's files (checked on a unit). `docs/FLASHING.md` stage S0 says why: the USB route needs a firmware that boots.
3. Use a scratch project for the first session under the mods. Projects saved while a track plays a Sidecar
   machine show that track as DISABLE on stock (`docs/FLASHING.md`, "Projects saved under the mods, on stock").

## Build the firmware in the web page

1. Open <https://irpina.github.io/elekloader/>.
2. Choose your stock firmware: `Analog-Rytm_MKII_OS1.74.syx`. The page knows it by its hash.
3. Add your own mods: `core-0.23.elemod` and `rytm-sidecar-0.6.0-os1.74.elemod`. Use our core file, not
   one the page lists: the page's Rytm cores are newer ones (0.3 and up), which keep mod storage where the Sidecar keeps
   its settings, and are refused (below).
4. Tick `rytm-sidecar`. Ticking it ticks the core it requires. The check should say there are no conflicts.
5. **Set the version to your OS: `1.74`.** The page's default for the Rytm is `2.0a`. **Never flash a
   build whose version is not your stock file's.** A 2.0a build has the same MAIN OS, but the unit then reports OS
   2.0a, and going back to stock from there is untested: the OS carries "Downgrade not possible" and the bootstrap a
   VERSION CHECK (`docs/FLASHING.md`, "Downgrades"), so either route, USB or the STARTUP menu, may refuse it.
6. Build, and download the `.syx`. Its sha256, as built from this branch, with version 1.74
:
   `fc82626a0544a685c56b8742d8a3a5b4afde6ca77a91bc3cfda6d8f9ce9082da`.

   If yours differs, do not flash it: see the next section.

### If your file's sha256 differs

The page builds with whatever elekloader commit it runs today. Our hash was made and checked with elekloader at
`247d316` (and at `c150ac5` before it: for the 1.74 files the same bytes, measured with the builders 2bcafa1, 4e21a5d and 247d316; nothing is claimed for OS 1.73 at `247d316`); on 2026-10-27 the live
page ran `b893c93`, which gives the same file (measured). A later packer or linker
can give another file. To see the page's commit: the page's footer names it, and
<https://irpina.github.io/elekloader/build.json> says it (`"commit"`). If the page has moved and your hash differs,
build with the command line at the pinned commit instead:

    git clone https://github.com/elekloader/elekloader && cd elekloader
    git checkout a3b106ff71632d03489a42c839b0e8076c93c663
    python3 -m elekloader.patch --stock Analog-Rytm_MKII_OS1.74.syx --mod core-0.23.elemod \
        --mod rytm-sidecar-0.6.0-os1.74.elemod --lockfile analog-rytm-mk2.lock.json --out sidecar.syx --version 1.74

and check that `sidecar.syx` has the sha256 above.

### Releases that keep mod storage: link with the release's lockfile

From the first release built on core-ar2 0.23 the Sidecar keeps its stored settings and its SEND FX locks in core's mod
storage, and the release holds one more file: `analog-rytm-mk2.lock.json`, the storage lockfile our build was linked
with. Link with a copy of it:

    cp analog-rytm-mk2.lock.json my.lock.json
    python3 -m elekloader.patch --stock Analog-Rytm_MKII_OS1.74.syx --mod core-<version>.elemod \
        --mod rytm-sidecar-<version>-os1.74.elemod --out sidecar.syx --version 1.74 --lockfile my.lock.json

Without it the linker places the fields and gives the lock codes afresh. The unit works, but its storage layout is
not the one of a unit patched with our web patcher: projects saved on one do not keep their SEND FX locks and stored
Sidecar settings on the other. A web page that cannot take a lockfile gives that other layout too, and another
sha256; use the command line for these releases. (The patcher on our site needs none of this: it writes our build
byte for byte.)

Never share the `.syx` you built: it contains Elektron's firmware. Share the `.elemod` files instead.

## Flash it

**Normal route, Elektron Transfer over USB:** connect and power on; Transfer > CONNECTION, MIDI IN and OUT set to the
Rytm; drag the `.syx` onto Transfer's DROP area; press `[YES]` on the Rytm. It restarts by itself. This route runs
inside the firmware, so it needs a firmware that boots.

**Or C6** (or Transfer's legacy mode) over DIN MIDI, through the STARTUP menu's OS UPGRADE: the steps of the
recovery route below, with your built `.syx` in place of the stock one. Slower (16 minutes or more), but it works
whatever firmware the unit has.

After an OS upgrade the Rytm may also upgrade its bootstrap on the first restart. Do not turn the power off then.

## Recovery

If the Rytm does not boot after flashing, the STARTUP menu still works: our builds and elekloader never change the
bootstrap (section 2), and the release check (below) checks that byte for byte.

1. Hold `[FUNC]` while you power on. The STARTUP menu comes up.
2. Press `[TRIG 4]`: OS UPGRADE.
3. Send the **stock** OS file (`Analog-Rytm_MKII_OS1.74.syx`, or the 1.73 one) over **DIN MIDI** (Transfer > CONNECTION, "LEGACY OS UPGRADE
   mode", or C6). USB does not work in this menu. It takes about 16 minutes or more.

The web page shows the same steps before every download.

### From 1.73 to 1.74

A unit on 1.73 (stock or with the Sidecar's 1.73 build) can take the 1.74 build directly: the file is a whole OS.
Projects should carry over: 1.74's kit, sound, pattern, global and project code is 1.73's with only its addresses
moved (its additions are the Outbox's main-output routing), checked in the code of both images and in the emulator.
A kit saved and reloaded on a unit running the 1.74 build; back up every project first, as before any OS change.
The move is **not one-way**: you can always flash back to 1.73 or 1.74 with Elektron's own stock files (checked on a
unit, 2026-11-04). Recovery is the stock file of the OS you want to be on. Elektron's site offers only 1.74, so keep
your own copy of the 1.73 file if you want to go back to it.

## What you cannot do yet

- **Mix it with other people's mods.** On 1.73 no one else publishes Rytm mods. On 1.74 the other Rytm mods
  (Iced-Cream's rytm2_mods) need core-ar2 0.3 or newer, which this module refuses (next point), and they patch some of
  the same firmware places. elekloader refuses a set that overlaps, so expect it to be refused.
- **Use core-ar2 0.2 or newer.** Use our core 0.1 file only (`core-0.1.elemod`, or `core-0.1-os1.74.elemod`). Core
  0.2 and newer (0.2 is the last for 1.73; it is not released, but can be built from upstream's source; 0.3 to 0.6 are
  the web page's cores for 1.74) keep their "mod storage" in a sound's and a kit's spare bytes,
  the same bytes the Sidecar mods already keep their own settings in (0013/0021: the sound's spare bytes; 0025: kit
  FX words 38..41). Both would overwrite each other's settings, silently. The module says so in a way elekloader
  enforces: it claims the first two bytes of each of core 0.2's storage hooks (without changing them), so elekloader
  refuses the build with *"rytm-sidecar 0.5.3 site ... and core 0.2 site ... overlap"*. The format has no way to say
  "core 0.1 only" directly (`resources.core` is a minimum). If you see that message, you ticked a newer core: untick
  it and tick `core-0.1.elemod`. The guard has limits: it catches core 0.2's own storage hooks, at those addresses,
  under today's elekloader, whose overlap check counts any shared byte (on 1.74 the cores 0.2 to 0.6 hook the same
  storage sites, and are refused alike). A future core that hooked storage elsewhere, or an elekloader that let
  byte-identical sites coexist, would not be refused. So the rule stands on its own: core 0.1, by its sha256 above,
  and nothing newer.
- **Pick single Sidecar mods.** The module is all or nothing (above).
- **Use one OS's module with the other OS's stock file.** Each module names its OS; elekloader refuses the pair.

## Status

0.5.3 (`rytm-sidecar-0.5.3-os1.74.elemod`, sha256 `283261f853637d72621469d1331d03808e73595482a68602d1442649f7210537`; OS 1.74) is 0.5.2 plus the lag fix
for heavy projects, the quiet until a Sidecar says hello and the stock USB queue guard. It has passed the full emulator suites
(OS 1.74; all ok but the known ones: stock's own UP+RECORD / UP+PLAY CLASH pair and three timing checks that pass on a
tick-aligned base) and flash rehearsals 9/9 in all four directions (stock 1.74 to 0.5.3 and back, 0.5.2 to 0.5.3 and back).
It has run on a real Rytm with the Sidecar 0.5.3 Pi build, and heavy projects were tried with and without a Sidecar attached.

0.5.2 (`rytm-sidecar-0.5.2-os1.74.elemod`, sha256 `105391f18f6cd548a94d0c2ea65f3177a804f4b20ec3dfa2c7eecd0f03ad6600`; OS 1.74) was 0.5.1.1 plus the Rytm side of MORPH, the
full effect names and further SEND FX pages, the WAVETABLE labels and the re-hello.

0.5.1.1 (`rytm-sidecar-0.5.1.1-os1.74.elemod`, sha256 `01b71f88ffe257d7efd00d82c7f3017117693e432d0dce3961ad752e488d6844`; OS 1.74) is 0.5.0 plus two fixes: the stock sample player skips the voices under a Sidecar
machine, and the SMPL key never shows the waveform sub-page of a Sidecar machine. It has passed the emulator suites
(4329 checks; the two known failures are stock's own UP+RECORD / UP+PLAY CLASH), the sample player checks on the
release image and flash rehearsals 9/9 from stock 1.74, back to stock 1.74, from 0.5.0 and from the previous test
builds. 0.5.0 (`rytm-sidecar-0.5.0-os1.74.elemod`, sha256
`328cecb336e270348ef4936c386a7a3bad19075f3486561385e8c7a7a164012e`) has run on real Rytms since 2026-11-13, the 1.74
builds since 2026-11-04 (0.4.0, then 0.4.4), and flashing back and forth between stock 1.73 and stock 1.74 works.

## Source and licence

The mods are GPL-2.0-or-later (`LICENSE`, `NOTICE`). The source of this release is the tag `v0.5.3` of
<https://github.com/trigcondition/sidecar-mods>: `make setup` then
`make release OS=1.74` builds the 1.74 `.elemod` files from it (on this line OS 1.74 is the only OS built and `OS=1.73` is refused; 0.5.2 itself is also built for 1.73 on its own branch), byte for byte with the toolchain in `TOOLCHAIN.txt` (GNU
binutils 2.47 `m68k-elf-as`, Python 3.14; another assembler version may give other bytes). `NOTICE` names the exact
elekloader commits: the core is core-ar2 0.1 built unchanged from elekloader's `mods/core-ar2` at `8972d70` (for 1.74:
its upstream port at `13fa795`), with elekloader's builder at `247d316`; the source of both is in the release folder
beside the files.

### The core from the next release on: upstream a3b106f plus patches of ours

Builds after 0.5.3 link with core-ar2 0.23 built here from elekloader's main at
`a3b106ff71632d03489a42c839b0e8076c93c663` (<https://github.com/elekloader/elekloader>, the merge of #458), and the
same commit is the builder. On that source we apply patches of our own before the build. The first,
`mods/0027-elekloader/core-patches/core-ar2-0.23-fx-trim-lr.patch`: in `fx.s`, the FX send trim (the loop core-ar2
runs instead of stock's when only a few voices send to the delay and reverb) multiplied gain L into the accumulator
that is stored as the bus's R word and gain R into the L word, so those sends came out mirrored left/right. The patch
swaps the two accumulator operands (two instruction words). The second,
`mods/0027-elekloader/core-patches/core-ar2-0.23-lock-id-bits.patch`: in `lock.c`, a bit per parameter id lets the
lookup stock makes for every knob drawn with a trig held answer at once for an id no mod parameter has, instead of
searching them all (the UI's load with several trigs held). The third,
`mods/0027-elekloader/core-patches/core-ar2-0.23-page-info-low.patch`: core's hook on stock's page lookup moves from
its first instruction to the branch stock takes for a page above 11, so the lookups of stock's own pages (again many
with trigs held) stay in the OS; a mod that adds a page 0..11 gets upstream's hook back at boot. The fourth,
`mods/0027-elekloader/core-patches/core-ar2-0.23-lock-get-stock.patch`: core's lock-get hands a stock id that no mod
parameter has straight to stock's lock-get from a few instructions, without its C path. The fifth,
`mods/0027-elekloader/core-patches/core-ar2-0.23-uirec-stock.patch`: core's hook on stock's knob-look lookup answers
a stock knob that no mod restyles with stock's own record at once. So our core file is not upstream's core-ar2 0.23 byte for
byte: use the core file of the same release, not one built from upstream. The release's
`elekloader-a3b106f-core-ar2-src.tar.gz` is the patched source (the patches themselves in `SIDECAR-PATCHES/`), and
`TOOLCHAIN.txt` names the patches. We report them upstream; once upstream carries one, its patch is dropped
(`re/os/1.74.toml` `core_patches`).

## For maintainers: the release

    make release          # OS 1.74 (the only OS built; OS=1.73 is refused): build/release/<VERSION>-os1.74/ (the port's tree: build/os/1.74):
                          # the two elemods, elekloader's source archives, TOOLCHAIN.txt, LICENSE, NOTICE, SHA256SUMS
    make release-check    # those files only, through upstream's code
    make release-all      # both, the release checked
    make release-assets   # the GitHub release's one folder: build/release/<VERSION>-assets/ (RELEASE_OSES, default 1.74)

- One source tree, two OSes: the sources hold OS 1.73's addresses; `re/os/1.74.toml` maps them to 1.74's
  (segments with their shifts, the regions 1.74 really changed, which refuse any address, and 1.74's stock-byte
  hashes for every claim), and `tools/ostarget.py port 1.74` writes the translated tree that `make OS=1.74` builds.
  Maintainers with both stock files: `tools/ostarget.py derive` remakes the map, `check` compares every address the
  tree uses in both images. (`crosscheck`, which compared one release built for both OSes, is retired: no 1.73 image is built.) A new mod's addresses need nothing extra, unless they fall in a changed region: the port then refuses.

- The version is set in one place, `VERSION`. The set and its params are `RELEASE_MODS` / `RELEASE_ARGS` in the
  Makefile (the rui1051 set without 0028-elek-hello, a test counter). `tools/build.py --elek-bundle` writes one elemod for every enabled mod; without it,
  one per mod (`rytm-<id>-<tag>.elemod`), each with `requires` for the mods it needs. A build with a mod that claims DDR
  buffers (0026, 0029: the registry's `[[buffer]]` claims in the bundle's region) is bundle-only: `build.py` refuses it
  without `--elek-bundle`, so the per-mod elemods of 0026 and 0029 are not made. `tools/build_rui.sh` always builds the bundle.
- `make release` runs `tools/verify.py` on the build, as every build.
- `make release-assets` (`tools/combine_release.py`) makes the release's one asset folder from the OS folder(s) the
  release builds (`RELEASE_OSES`, default `1.74`). One OS (0.5.x): that folder's seven files and one new `SHA256SUMS`.
  Two (`RELEASE_OSES="1.73 1.74"`, as 0.4.x): all of the 1.73 folder, the 1.74 folder's `.elemod` files and core source
  archive, its `TOOLCHAIN.txt` as `TOOLCHAIN-os1.74.txt`, and one `SHA256SUMS` over the twelve files. It refuses when a folder does not match its own
  `SHA256SUMS`, when `LICENSE`, `NOTICE` or the builder's archive differ between two folders, on a file a release does not
  hold (a `.syx`), and on a `TOOLCHAIN.txt` with uncommitted changes. It runs `tools/check_unreleased.py` first, which
  refuses while an `UNRELEASED` mark is left in the tree.
- `make release-check` (`tools/release_check.py`) takes only the published files and the stock `.syx`:
  - `elekloader.lint`, `patch --check` and `patch --out`;
  - the web page's own module (`web/bridge.py`, run in CPython in place of the page's Pyodide): add both files,
    tick, check, build with version 1.73 and with the page's default;
  - each image's MAIN OS must be the release build's byte for byte, sections 1/2/5/8 stock, the bootstrap at its
    pinned sha256;
  - the CLI's and the web page's 1.73 builds must be build.py's `.syx` (the one the suites run), the core its pinned
    sha256, and this guide's three hashes the release's;
  - the module must be refused without a core, and with core-ar2 0.2 (built from upstream's `92a99c9`; on 1.74
    also 0.6, the pinned elekloader's own): by an overlap, or as older than the core its storage fields ask for.
- Then boot the image in rytm-emu and run the suites: `tools/emu/us_base.sh <tag>`, then
  `build/suites/run.sh -j 4 <tag>` (with `RYTM_EMU` and `RYTM_TEENSY` set); for 1.74 the same in `build/os/1.74`.
  The image the web page builds with the OS's version is the same file as
  `build/Analog-Rytm_MKII_OS<os>_<tag>.syx`, so the suites run on exactly what a user flashes.
- Merging new mods (rui1052 and later): add them to `RELEASE_MODS` / `RELEASE_ARGS`. build.py refuses a bundle that
  lacks a mod one of its members needs, from the addresses in their bytes and their `[requires] mods`.
