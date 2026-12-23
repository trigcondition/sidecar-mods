# 0027-elekloader: more code space through elekloader (design, 2026-10-16)

The caves are full (about 8 B free in hwus1nl). This mod builds the image with
[elekloader](https://github.com/irpina/elekloader), which already does what we were going to write ourselves:
a blob appended to MAIN OS, copied at early boot to a fixed 128 KB DDR area and linked there. Its Rytm core
(core-ar2 0.1, `vendor/elekloader/mods/core-ar2`) booted on a unit on 2026-10-11, and the DDR area passed a canary
there. This replaces route A of rytm-teensy `docs/superpowers/specs/2026-10-16-drive-code-loader.md` (section 0).
We write no boot stub of our own.

Tags: **[doc]** elekloader's or a third-party mod project's own docs, not re-checked by us; **[measured]** run in rytm-emu, this
tree, 2026-10-16; **[inferred]** reasoned, not shown. No hardware was used and nothing was flashed.

## 1. Decision: our mods become ordinary elekloader modules

There were two candidate paths:

- **(a) Port the mods to elekloader's source format.** Every mod would be rewritten as a `mod.json` with `sites`.
  The registry, its `expect` guards and verify.py would then exist twice, or be lost.
- **(b) build.py emits elekloader modules (chosen).** build.py keeps everything it does today: the registry, layout
  validation, `expect` guards, assembly at the cave addresses, gates and params. Then, instead of repacking with
  elektron-firmware-tool, it hands the result to elekloader:
  - **one format-2 `.elemod` per rytm-mods mod** (`rytm-<mod id>`). Its sites are the bytes that mod's registry
    claims changed: caves, detours and patches as `bytes` sites. Each site's stock bytes are pinned again by
    sha256 inside the `.elemod`.
  - **mods whose code lives in the area** (`area = "elek"` in mod.toml, or `--area-elek MOD` for an existing mod in
    one build) also contribute:
    - their stub as the elemod's sources, with every section renamed `.run`;
    - their params as `defsym`;
    - their registry detours as `jmp` sites;
    - their `from_symbol` patches as `ptr` sites;
    - `[elek] subscribe` entries for core-ar2's events.

    elekloader's linker places these at 0x47BE0000 and resolves the addresses.
  - `python -m elekloader.patch --stock ... --mod core-0.1.elemod --mod rytm-*.elemod --version 1.73` links and
    appends the blob. It then repacks and verifies with its own checks.

Path (b) keeps one source of truth per thing: the registry holds the addresses, elekloader holds the boot copier,
the linker and the packer. Both checkers run on every build. It is also what makes our mods *compatible with
elekloader as a standard*: the output is plain `.elemod` files that elekloader, its web page or a third-party mod builder's kit can
combine with anyone else's Rytm mods under elekloader's own overlap, name and RAM checks (section 5).

## 2. How a build runs

```
.venv/bin/python tools/build.py --tag hwus1nlel --mods 0014-hidden-machines 0021-ext 0022-looper 0023-teensy-drive \
    0027-elekloader 0028-elek-hello --param 0014-hidden-machines:variants=0 --param 0014-hidden-machines:funcgen=0 \
    --param 0014-hidden-machines:test=0 --param slots=1 --param 0021-ext:diag=1 --param 0022-looper:keys=0
.venv/bin/python tools/verify.py --tag hwus1nlel
# the same with --area-elek 0022-looper: 0022's code (the SysEx router) moves from its five caves into the area
```

1. Everything up to the patched image is unchanged. Claims of area mods are skipped: their caves are not written,
   and their detours and `from_symbol` patches are queued for elekloader. Their stock bytes are still checked.
2. `elek_pinning`: `vendor/elekloader` must be at `ELEK_REV` (build.py and the Makefile name the same commit,
   8972d70 until 2026-10-27, now c150ac5 with the core from 8972d70's source: section 8). elekloader's Rytm 1.73 release must also match ours: stock .syx sha256 (`stock/SHA256SUMS`), MAIN OS
   sha256 and length (`re/symbols.toml` meta), and load address. **The two tools' hash pinning must agree, or the
   build stops.**
3. `owners_of_changes`: every byte that differs from stock is attributed to the applied claim that covers it. A
   byte no claim covers aborts the build, as in verify.py. The bytes are grouped per mod into runs, and those runs
   become that mod's `bytes` sites.
4. `elekloader.sdk.build` runs for core-ar2 and for each generated `build/elek/<tag>/mods/<id>/mod.json`, with
   `ELEKLOADER_CROSS=m68k-elf-`. elekloader re-checks every site's stock bytes, and every `jmp` site for whole
   instructions.
5. `elekloader.patch` links, appends, repacks and checks:
   - sections 1/2/5/8 byte for byte;
   - the main OS depacks in place from 0x40200000;
   - the container ends below 0x300000.

   The container's version field is kept at stock's `1.73`.
6. build.py extracts section 3 with *our* elektron-firmware-tool. It must equal elekloader's main OS by sha256. It
   is saved as `build/mainos_<tag>.bin`. The manifest records an `elek` entry containing:
   - the rev, the elemods and their hashes, the link layout, the area mods' symbols;
   - the elek detours and patches with their resolved targets;
   - flash end and in-place gap.

**verify.py** keeps every check and adds four:
- **The appended block.** It sits at the 16-byte-aligned end of stock (0x402ddff8): core's `.boot`, then the run
  image. Nothing else follows, and the run image plus `.bss` fit inside 0x47BE0000-0x47C00000.
- **The boot site.** 0x400008c0 holds `jsr` to that `.boot`.
- **The container header.** It is stock's (ELE3, build, version 1.73).
- **Area pointers.** An area mod's detours and pointers land on their elekloader-placed symbol, inside the area.
  Displaced and rejoin checks for area mods search the appended run image.

Changed bytes below stock's end must each lie in a claim the build made (the claim list is now filtered by the
manifest's `enabled` and gates). core-ar2's eight sites are claimed in the registry as `foreign` patches
(owner 0027, expect = stock bytes, no replace). As a result:
- layout.py keeps every other mod off them;
- verify.py accepts exactly those bytes.

The checks that stay: null repack, round-trip, bootstrap sha, other sections unchanged, frame check. For area mods
the frame check runs on a `-mcpu=5475` assembly of their stub, `build/obj/<id>.elf`.

A build without 0027 is byte-identical to before: hwus1nl is still `9b72c263...`, the file rytm-emu's
`fw/AR173_us_hwus1nl.syx` holds [measured].

## 3. Evidence in rytm-emu [measured, 2026-10-16]

### 3.1 elekloader's own proof of concept
core-ar2 + hello-marker-ar2 was built from our stock 1.73 by elekloader's CLI. The blob was 616 B and the file
sha256 was efdec1fa...

- Strict cold boot: the `.boot` at 0x402de00a copied the run image to 0x47BE0000 (`--watch-read`).
- The screen at 3G differs from stock in exactly the 3x3 marker's pixels.
- The strict access list matches stock's, except one more access to 0xFC04002D. That is core's PPMSR0 write when it
  starts DTIM0, as on hardware.

### 3.2 The area under heavy use (`tools/emu/el_area.py`, strict)
The free part of the area gets a canary every 32 B (address ^ 0xC0DEF00D, as the hardware canary) plus a read/write
watch over all of it. The watch covers both aliases, and dtboot turns the JIT off while a watch is set.

Run 1 is a busy cold-boot session:
- trigs recorded and played, pads;
- 80 DIN notes plus a CC sweep;
- USB host with the real USB MIDI sender;
- KIT SAVE and KIT RELOAD, a pattern switch, STOP.

Run 1b is a power off: the firmware writes its working state to the card. Run 2 is a cold boot on that card,
followed by PLAY and STOP.

Result: zero watch hits, all canary words intact (4079 / 4078), no fault, no strict access. This held for the PoC,
hwus1nlel and hwus1nlel2. In the hwus1nl builds, core's code in the area is still what elekloader appended. The
only words that change are the mods' own state.

Not covered: sampling, Overbridge audio streaming with a real host, SysEx dumps. The hardware canary
covered sampling and Overbridge [doc].

### 3.3 Milestone 1: hwus1nl + elekloader + 0028-elek-hello (`hwus1nlel`)
- The build is `b46a5b1b...`. It verifies: PASS, 542 checks. The area holds 532 B, with 130 524 B spare.
- **0028 runs from the area:**
  - its magic `EH01` is at 0x47BE01CC;
  - `eh_ticks` counts on core-ar2's `ev_tick`: 628 by the base snapshot (7.4G);
  - `eh_loops` counts through *our registry detour* at 0x400a4684 into the area: 1929.
- **Screen:** after boot plus dialogs plus PLAY/STOP, the screen is identical to hwus1nl's. So is that of
  `hwus1nle0` (0027 alone, no area mod: stock behaviour with the module absent).
- **Suites:**
  - `tools/emu/us_emu.py hwus1nlel all`: ALL PASS, 311 checks;
  - rytm-teensy `phase1.py --emu-only tracks` (PHASE1_TAG=hwus1nlel): ALL PASS.
- **Cache model:** `DTEMU_CACHE=log`, strict cold boot to 4G: `stale fetches: I-cache 0 no-push 0`. This held for
  the PoC, hwus1nlel and hwus1nlel2, as expected: the copy happens before CACR is set, and nothing is patched later.
- **Boot cost:** core's `.boot` runs once, with 133 copy iterations and 4 `.bss` iterations, about 425
  instructions (`--count`). That is about 2 us at 200 MIPS. The copy runs with caches off on DDR, so on hardware it
  is maybe tens of us [inferred]. A full 128 KB area would be about 100 k instructions, around a few ms uncached
  [inferred].

### 3.4 Milestone 2: an existing piece moved, `--area-elek 0022-looper` (`hwus1nlel2`)
0022 with keys=0 is the SysEx router that carries every host-to-Rytm message for 0021 and 0023:
- user slots 1A..1D, 0E, 14, 15..17, 07/08;
- 1628 B across five caves (cave4 tail, cave lp2/lp3/lp4, .lps data).

In hwus1nlel2 that code is linked into the area instead:
- **area:** 2140 B; the router's pointer patch at 0x40083d6e points to `looper_router` @ 0x47BE01EE;
- **caves:** all five of 0022's caves are free in this build.
- **checks:** it builds and verifies (`d55041bb...`, PASS). `el_area` passes and the strict cache-model boot is
  clean. us_emu all: ALL PASS, 311 checks, and every user-slot SysEx now goes through the router in the area.
  phase1 --emu-only tracks: ALL PASS.

**The cave limit is lifted.** 1.6 KB is back in the caves already, with 128 KB of area to move into.

## 4. Limits and open points

- **Only hwus1nl's mods are checked.** 0002..0013 have not been built through elekloader. They should work: their
  bytes are plain sites.
- **The ev_key conflict.** core-ar2 always patches all eight of its sites. Its `ev_key` site 0x400a47cc is the
  call whose operand 0022 keys=1 patches (`looper_key`). 0027 declares
  `excludes_params = ["0022-looper:keys"]`, so build.py refuses that combination, and layout.py treats 0022's
  `keys`-gated claims as exclusive with 0027. The looper should move to `ev_key`: a subscriber that returns
  nonzero takes the key. That is the clean fix, and it is also the elekloader-standard way.
- **ISR cost.** core-ar2 hooks the audio interrupt's entry and exit (`ev_render_in` / `ev_render_out`). With no
  subscriber, each block runs an empty table walk, about 10 instructions twice per 32 frames [inferred]. That is
  negligible next to the A.3 CPU budget in the rytm-teensy spec, but it is not measured.
- **DTIM0.** core-ar2 starts DTIM0 if it is held in reset. This is hardware-verified with core-ar2 on a unit
  [doc]. On the Digitakt II the same start broke a cold boot, which is why core-dt2 has NO_DTIM0. In rytm-emu the
  Rytm boots identically with it.
- **The assembler.** Area stubs are assembled by elekloader with `-mcpu=54455` and by build.py with
  `-mcpu=5475`, for the frame check. Both must accept the stub. EMAC and FPU instructions in area code need
  checking under 54455.
- **Generated elemods are per build.** Params are baked into the code, and the elemod version is the build tag.
  Cross-mod references are absolute: 0021 calls 0023's `td_pool_tab`, and 0022's router writes 0021's mailboxes.
  So the `rytm-*` elemods of one build only combine with each other (section 5).
- **Recovery is unchanged.** It is the untouched bootstrap: hold FUNC at power-on, TRIG 4, stock .syx over DIN.
- **The one-shot flag and run-time watchdog of route A** (rytm-teensy spec) are not part of elekloader's core.
  Add them later as an area mod on `ev_tick` if wanted.

## 5. Compatibility with elekloader as a standard, and with a third-party mod builder

**What fits as is:**
- The generated `rytm-<id>.elemod` files are standard format-2 mods: target pinned by sha256, sites with stock
  sha256, relocatable `.run`, event subscriptions. elekloader's `lint`, `patch --check`, its web page and a
  third-party mod builder's kit accept them like any mod. Anyone else's Rytm mod is checked against ours for overlapping bytes,
  names and RAM.
- 0028 is already shaped like an elekloader example: an `ev_tick` subscriber plus one `jmp` site.

**What needs adapting** before our mods are good standalone modules for other people:
1. **Fixed caves.** Our cave code is written to fixed image addresses as `bytes` sites. elekloader treats those as
   opaque bytes: correct, but not relocatable. Two other mods can still collide with our caves only by touching the
   same bytes, which elekloader refuses. elekloader's Rytm profile declares no `image_free`, so `fixed` sources are
   not available. Moving code into the area (`--area-elek`) is the long-term fix: it makes a mod relocatable and
   small in the image.
2. **Absolute cross-mod references.** These include 0021 to 0023 (`td_pool_tab`) and 0022 to 0021's mailboxes. To
   publish separately they should become exports/imports, resolved by elekloader's linker.
3. **Hooks on the shared event sites.** 0022 keys=1 conflicts with core-ar2 at 0x400a47cc. It should become an
   `ev_key` subscriber. No other registry claim overlaps a core-ar2 site; checked over the whole registry,
   2026-10-16. Our own hooks elsewhere in the UI loop are fine. When the same routine is hooked twice, prefer
   core-ar2's events, so other people's mods can share the site.
4. **Params.** That builder and elekloader have no build-time params. Each published variant would be its own elemod,
   or a param becomes a run-time setting (an `ev_settings` row).
5. **Metadata.** Each elemod needs a real `license` (now `NOASSERTION`), author and description. The builder also asks
   for its module contract, captures, a resource record and **hardware evidence on OS 1.73**.

**The third-party mod builder** (a public project, read as its README and docs only, not its source):
- **What it is.** A browser builder plus a reviewed module library [doc]. For the Octatrack it is built on octabam
  (its own manifest format). For the Digitakt/Digitone families it vendors **elekloader's kit**: the TypeScript
  engine, worker and catalog, pinned by a lock file. Its Digitakt/Digitone modules are elemods.
- **The Rytm.** The project already carries a core profile (`analog-rytm-mkii/core-profile/interface.json`): upstream
  core-ar2 0.1 with the same eight events. It has no Rytm module yet. A Rytm module is created with its
  `module:new` script for the `analog-rytm-mkii` machine. It needs its own reviewed module contract, docs,
  licensed source, captures, resource record and hardware evidence on 1.73 before it enters the public catalog
  [doc].
- **What publishing takes.** Our elemods are in the format that project's Rytm path consumes, so publishing there later
  means section 5's adaptations (1 to 5), plus a hardware run and a licence decision. It does not need a new format.
- **Licences.** Its backend is under Elastic-2.0 and its frontend under GPL-3.0-or-later; modules keep their
  own licences [doc].

## 6. Status

- **Built, verified, emulator only** (`status = "built"`): 0027 and 0028.
- **Suite results (2026-10-16):** hwus1nlel and hwus1nlel2 both pass every suite:
  - us_emu all: ALL PASS, 311 checks;
  - phase1 --emu-only tracks: ALL PASS;
  - el_area: PASS;
  - the strict cold boot under DTEMU_CACHE=log: 0 stale fetches.
- **Before any flash:**
  - review the generated elemods and core-ar2's .boot;
  - check the 0022 move against FLASHING.md's hwus1 checklist;
  - only then a hardware run of hwus1nlel. 0027 and 0028 are not hardware-verified, so no status is promoted.

## 7. Licence notes (for the user's decision before any public release)

- **elekloader is GPL-2.0-or-later** (LICENSE, NOTICE). Its TypeScript engine/kit (js/) is GPL-3.0-or-later, and
  so is the kit the third-party mod builder vendors.
- **Repository.** rytm-mods only *executes* the vendored checkout, like elektron-firmware-tool. Nothing of
  elekloader's code is copied into the repository, and our tools call it as a separate program. That alone does not
  make rytm-mods' sources a derivative work [inferred; not legal advice].
- **Built images.** A built `.syx` contains core-ar2's compiled code (its `.boot` and hook bus) linked with our mod
  code in one blob. Distributing such an image, or `rytm-*.elemod` files built to link against core-ar2, is
  distributing a combined work with GPL code. The mod code in it would then have to be offered under GPL-compatible
  terms. Our elemods carry only our own bytes, but they are written to be linked with core-ar2 by elekloader's
  linker.
- **Nothing is published now.** Firmware images are never published anyway: they contain Elektron code. rytm-mods'
  own licence is still undecided. If the mods are ever shared as elemods or through that builder, choosing
  GPL-2.0-or-later (or another GPL-compatible licence) for the mod sources avoids the question. Note that 0028's
  stub was written for this repository and copies no elekloader code.
- **Third-party input.** The core-ar2 site list and the area's evidence come from elekloader's docs and
  Iced-Cream/rytm-mods-src (GPL-2.0). They were used as facts and are cited, not copied.

## 8. Release 0.3.0: one bundle for the web page, on upstream c150ac5 (2026-10-27)

The user's decisions (2026-10-27): the Sidecar set ships as ONE `rytm-sidecar-0.3.0.elemod` with elekloader's
core-ar2 0.1 beside it, installable from the elekloader web page on OS 1.73; the build moves to the current upstream;
one hardware flash later, by the user; the mods are GPL-2.0-or-later. How a user installs it: `docs/ELEKLOADER.md`.
Feasibility: the assessment of 2026-10-27 (not in this tree). Tags as above; [measured] is this tree, rytm-emu,
2026-10-27. Nothing was flashed.

**The pin.** `ELEK_REV` is upstream `c150ac5` (2026-10-25, also the commit the live web page runs). Upstream's main
has moved core-ar2 to 0.6, OS 1.74 only, so build.py builds the core from its source as it was at `ELEK_CORE_REV`
(`8972d70`, core-ar2 0.1: `git archive` of `mods/core` and `mods/core-ar2`) with the current builder. That gives the
same `core-0.1.elemod` as before, sha256 `33de51c0...` [measured]. The rui1051 set built on the new pin: build and
verify PASS, MAIN OS `e4534dfb...` byte-identical to rui1051's [measured]. The `.syx` differs (`f0926cf4...`, was
`a5058810...`) only because upstream rewrote its aplib packer on 2026-10-24: the packed bytes are new, and the Rytm's
depacker has run them only in rytm-emu so far (below), not on a unit.

**The bundle.** `tools/build.py --elek-bundle` writes one elemod for every enabled mod: id `rytm-sidecar`, version
from `VERSION`, author trigcondition, licence GPL-2.0-or-later, the homepage in the description. Each area mod's stub
is one of its sources, with its params as `.set` lines (elekloader's `defsym` would give every source all of them),
its `.run` padded to 4 as the linker pads a mod's section. So the members land where their own elemods put them: the
bundle's image is byte-identical to the per-mod build's, MAIN OS `e4534dfb...` and `.syx` `f0926cf4...` [measured].
build.py refuses a bundle when a jmp / ptr / subscriber name is defined by two members, or when a member needs a mod
the bundle lacks.

**`requires` between per-mod files** (without `--elek-bundle`; still the default). Each file requires:
- `core` when it has area code;
- every mod whose cave claims a 32-bit word of its bytes points into (`cross_refs`: its sites' new bytes and its
  area code, every even offset): measured for the rui1051 set, 0021 -> 0023 (td_pool_tab, the pool table), 0022 ->
  0021, 0023, 0026, 0029, 0030 (the router's mailboxes and 0030's switch), 0026 -> 0021 (us_cubox), 0029 -> 0021
  (ext_stepbox);
- what its mod.toml names in `[requires] mods`, for what no address shows: 0021, 0023, 0026, 0030 -> 0022 (their
  host messages come only through the router), 0029 -> 0022 and 0025 (the names; FX words 38..41 in the kit).

The `excludes` become `conflicts` (`rytm-<id>`). elekloader then refuses `core + rytm-0021` alone ("requires
rytm-0023-teensy-drive") and `core + 0029 + 0030` [measured]. The manifest's `elek` record keeps `requires` and the
addresses found (`refs`).

**Not "core 0.1 only" in the format, so a guard.** `requires` names an id (every core is `core`) and
`resources.core` is a minimum. core-ar2 0.2 (92a99c9, the last 1.73 core, not released) keeps mod storage in the
sound's spare bytes (live +0x6d..+0x6f, stored +0x70..+0x73/+0x77) and the kit's (+0x816..+0x81d stored), where 0013
(HPF, stored slot 42 = +0x70), 0021 (slot 47 / live +0x6e) and 0025 (FX words 38..41, kit storage 0x816..0x81D)
already keep theirs. With the rui1051 per-mod files, core 0.2 combined: "OK: the mods combine" [measured]. Now
0013/0021 and 0025 (and so the bundle) carry, for their scope, a `bytes` site with new = stock over the first word of
core 0.2's st_sound_save / st_sound_load (0x4000843a, 0x400081f6) and st_kit_save / st_kit_load (0x400088d6,
0x4000863e): nothing in the image changes, and elekloader refuses core 0.2 with *"rytm-sidecar 0.3.0 site
0x400081f6 and core 0.2 site 0x400081f6 overlap"* [measured]. Its limits: it is bound to those
addresses and to today's overlap rule (elekloader's `common_checks`: any shared byte, identical bytes included). A
future 1.73 core that hooked storage at other instructions, or an elekloader that let byte-identical sites coexist,
would pass silently: release-check would catch the second at the next release, but files already published would then
combine on the live page. There is no later 1.73 core today (0.2 is the last; docs/CORES.md says each core keeps all
of the one before, so a 0.2.x would keep these sites). The rule in docs/ELEKLOADER.md therefore stands on its own:
core 0.1 by its sha256. The real fixes: a max-core version or a storage resource name upstream, or moving
0013/0021/0025 onto `core_store` fields (section 5, the 1.74 port).

**The release gate.** `make release` builds the set (`RELEASE_MODS` / `RELEASE_ARGS`: the rui1051 set without
0028-elek-hello, a test counter nothing needs) with `--elek-bundle`, runs verify.py, and puts in
`build/release/0.3.0/`: `core-0.1.elemod`, `rytm-sidecar-0.3.0.elemod`, the source of elekloader's parts
(`elekloader-8972d70-core-ar2-src.tar.gz`, `elekloader-c150ac5-src.tar.gz`: GPL-2.0 section 3), `TOOLCHAIN.txt`
(rytm-mods and elekloader commits, `m68k-elf-as` and Python versions: the bytes depend on the assembler), `LICENSE`,
`NOTICE` and `SHA256SUMS`. The tag is `rel<VERSION with - for .>` (rel0-3-0). `make release-check`
(`tools/release_check.py`) takes only the published files and the stock `.syx`: lint, `patch --check`,
`patch --out --version 1.73`, and the web page's own `web/bridge.py` (run in CPython, its `/work` on a scratch
folder): add both as the user's own files, tick the bundle (it ticks the core), check, build with 1.73 and with the
page's default `2.0a`. Every image: MAIN OS the release build's, sections 1/2/5/8 stock, the bootstrap at
`1b8d3b72...`. The CLI's and the web page's 1.73 builds must be build.py's `.syx`, the core its pinned sha256, the
refusal with core 0.2 at one of the guard's addresses, and docs/ELEKLOADER.md's three hashes the release's.

Release 0.3.0 without 0028 [measured, 2026-10-27]: bundle `63d603d4...`, core `33de51c0...`, `.syx` (version 1.73)
`74348b99...`, MAIN OS `5cb34202...`: no longer rui1051's `e4534dfb...`, by 0028's code (40 B of area code, its
ev_tick entry) and its detour at 0x400a4684. release-check PASS, 45 checks. The live page's commit that day,
`b893c93` (10 commits past c150ac5, linker changes), builds the same `.syx` from the published files [measured, CLI
at b893c93].

The earlier set with 0028 (`rel030`: MAIN OS `e4534dfb...` = rui1051's, `.syx` `f0926cf4...`) passed every suite but
rled's two stockupkeys failures, which rui1051 shows too (below).

**Emulator [measured, rytm-emu-seqp2 50a0139, rytm-teensy integ-1027's sim].** rytm-emu enters MAIN OS directly and
depacks it with its own reimplementation (rytm-emu src/machine.rs, src/firmware.rs), so the suites prove the image,
not the Rytm bootstrap's depacker on the new packer's stream. For that, the argument is the stream's tokens
(reviewer's count, 2026-10-27): the new stream uses only what Elektron's own stock 1.73 stream uses, within its
maxima: reuse of the last offset (43,917 times; stock 32,751), also right after a match (31; stock 27), offsets up
to 1,048,116 (stock 1,048,473), counts up to 2048 (stock 2048). Every Rytm depacks the stock stream at every boot. The
old packer, which booted on the unit, never used reuse or offsets above 64 K. Size and in-place gap sit between
stock's and rui1051's, both of which boot. So the first hardware boot is expected to work; the bootstrap (untouched)
is the way back if not.

Release 0.3.0 (`rel0-3-0`, without 0028): `tools/emu/us_base.sh rel0-3-0` booted
`build/Analog-Rytm_MKII_OS1.73_rel0-3-0.syx` (the web page's and the CLI's 1.73 file, `74348b99...`), and
`build/suites/run.sh -j 4 rel0-3-0` ran every suite: bk, cu, frz, fxin, mrep, pc, rui, sfu, sfx, sp, sq, sv, td, us
ALL PASS. rled: the same 2 failures, `stockupkeys gridtrig: UP held + RECORD / PLAY: CLASH`, which rled gives on
rui1051 as built today too (run in this tree on rytm-emu's us_rui1051 base, 2026-10-27): pre-existing, not from
elekloader or the bundle. The suites read the manifest's `rytm-<id>:<label>` names, which a bundle build writes for its
members (equal to the per-mod build's). bk's comparisons need build/emu/rui1043's manifest, copied from rytm-mods-1051.

**Status.** Still `built`. The new packer's first hardware boot is the user's flash of the page-built file. Then
0027's status can move.

**Open.**
- The mailboxes in cave23's tail (0x401b9e54..0x401b9e6a: 0029's, 0026's, 0030's switch) are written only at run
  time, so no site claims them: elekloader cannot refuse someone else's site there. Not an issue on 1.73 today (no
  one else's mods), but a third-party mod could take those bytes.
- Version field (hardware question, unmeasured): the web page's default version for the Rytm is `2.0a`. Whether a
  unit reporting 2.0a can go back to stock 1.73, by USB (MAIN OS carries "Downgrade not possible") or by the STARTUP
  menu (the bootstrap carries a VERSION CHECK, re/subsystems/os-upgrade.md), is untested. The guide says never to
  flash a build whose version is not 1.73.
- The live page moves: the guide pins c150ac5, says how to see the page's commit (`build.json`), and gives the pinned
  command line for when the hash differs.

## 9. The builder moves to upstream 2bcafa1 (2026-11-23)

`ELEK_REV` is upstream `2bcafa1` (150 commits past c150ac5; core-ar2 is 0.19 there). No behaviour change, measured:
the 0.5.1.1 set built at 2bcafa1 is byte for byte the one built at c150ac5, on both OSes: the MAIN OS, the `.syx`,
`core-0.1.elemod` (33de51c0..., 1.74's 89c00065...) and `rytm-sidecar-0.5.1.1[-os1.74].elemod` (9242f005... and
5edea14a...). The cores stay core-ar2 0.1 (8972d70 for 1.73, 13fa795 for 1.74). What changes:

- The Rytm profile has a second free area, `big` (0x47938000-0x47FFF000, 6.8 MB), and a bundle's `resources.regions`
  may lie in it (c150ac5 refused such a region: "outside every free area"). `tools/test_elek_region.py` pins both.
- `refuse_cores` (1.74) lists the cores the guard must refuse: 0.2 and 0.6 as before, and now 0.13 (3a7e943) and 0.19
  (0ec561d), the newest at the pinned builder (the versions between were not built). The guard refuses every one with
  the storage-overlap message at 0x400081f6. `release_check.py` builds these old sources with
  `-std=gnu17` added: GCC 15 and later default to C23, where their `f()` declarations take no arguments.
- `ELEK_DIR=<path>` in the environment points build.py, release_check.py and the Makefile at a checkout of `ELEK_REV`
  other than the shared `vendor/elekloader` (a `git worktree add` of it), so one worktree can move on while the
  others stay pinned to the shared checkout's HEAD.
- The builder's source archive in a release folder is `elekloader-2bcafa1-src.tar.gz`.

## 10. The bundle reserves the Sidecar's DDR block (step A2, 2026-11-23)

The bundle declares one region, `resources.regions = [{"name": "sidecar buffers", "lo": "0x47c00000", "hi": "0x47f00000"}]`:
3 MB of the profile's `big` area (0x47938000-0x47FFF000), just above elekloader's own 128 KB area (0x47BE0000-0x47C00000).
Step A3 moves 0026's and 0029's UI-task buffers into it (0026 and 0029 design.md, "big-ram"). OS 1.74 only: the 1.73 file has no
entry, and a bundle build for 1.73 is refused.

- **Why this block.** Not 0x47938000-0x47BE0000: core-ar2 0.11 and later keep their step-tag tables at
  0x47938000-0x47B10000, the OS clears a block at 0x479372E0 at boot, and sample memory ends at about 0x47937290. The
  stack is the last 4 KB below 0x48000000. 0x47C00000-0x47F00000 leaves 1 MB below the stack's page.
- **What declares it.** `tools/build.py` `bundle_regions()` reads the registry's pool `sidecar_buffers`
  (`kind = "ddr"`, `registry/allocations.toml`) and this OS's `[pool.sidecar_buffers]` in `re/os/<os>.toml` (the same
  bounds, a status and the evidence). It refuses the build when the OS file has no entry, other bounds, no status or no
  evidence; when the block is not wholly inside `big`; and when it touches elekloader's area. The last check is ours:
  elekloader compares regions only with regions. `tools/layout.py` assigns `[[buffer]]` claims inside the pool (none
  yet), refuses one that does not fit wholly in it (so none can reach elekloader's area), and refuses any in a pool whose
  status is `candidate`. `tools/ostarget.py` leaves the DDR pool untranslated (RAM, the same on every OS).
- **Evidence (1.74).** Upstream's hardware canary on stock 1.74, 2026-11-05 (elekloader `docs/DEVICES.md`): nothing of
  the OS wrote either side of the area. Ours: `tools/emu/el_area.py` now puts a canary (1 word in 128, every 512 B, in the region; 32 B
  in the area) and a read/write watch over the whole block, with the bounds from the build manifest
  (`elek.area`, `elek.regions`, `elek.buffers`; dtboot takes one watch range, so claimed ranges would split the run per
  span). Strict mode, OS 1.74, `rytm-emu`, no CPU (and probably eDMA) access and every canary word intact (1 word in 128) in both runs: (a) the busy session
  (trigs, MIDI, host attached, kit save and reload, power off) and a cold boot on its card; (b) `--samples-host`: the
  stock sample browser loads six 110 s wav files from the card (63.4 MB of the sample memory's 68 MB; the emulator has
  no other way to fill it, dtboot pokes single words), then BD and SD are set up from the host's meta messages and the
  Overbridge link is open to the host (5 s, a pattern playing). The watch itself is not blind: the same boot with the
  watch on the mods' own area at 0x47be0000 reports 40 accesses. `boot_emu.py --both` passes on the same `.syx` (26
  checks). `lag_emu.py` takes `LAG_WAV_SEC` (file length) and `LAG_LOAD_STEP` for the large files.
- **No code byte changes.** The 0.5.1.1 set built with the region and no claims has the same MAIN OS and `.syx`
  (1.74: `97c75ed6...`, `108c4749...`) and the same `core-0.1-os1.74.elemod`; only `rytm-sidecar-0.5.1.1-os1.74.elemod`
  differs, in its `resources` (the region): `ee9234c0...` (was `5edea14a...`). `docs/ELEKLOADER.md` gives the new hash.
  The published 0.5.1.1 release keeps its own; the next release bump moves every hash anyway.
- **The cost tools** (`hostcost_emu.py`, `mll_emu.py`, `modcost_emu.py`) take elekloader's area bounds from the manifest.

### Step A3 (2026-11-24): the first claims

0026's and 0029's UI-task buffers are `[[buffer]]` claims in the region (0026 and 0029 design.md, "big-ram"; based on
community pull request #34). Rules `tools/layout.py` enforces for each claim: a name (lower case, unique: the build gives its mod the
assembler symbols `RAM_<NAME>` and `RAM_<NAME>_SIZE`), a size above 0, address and size multiples of 16, wholly in the pool,
no overlap. `bundle_regions()` also refuses a pool that starts below 0x47C00000 (A2 review M2: elekloader's area ends there;
below it are the OS's boot-cleared block and, with a core 0.11 or later, its step tags). A build with claims needs
`--elek-bundle` (a per-mod elemod declares no region), `tools/build_rui.sh` passes it, and `tools/verify.py` checks that the
manifest's buffers are the registry's, inside a declared region, outside the area and not overlapping. The evidence wording
now says "CPU (and probably eDMA)": the emulator's watch sees CPU accesses, and the canary samples 1 word in 128.

## 11. The builder at 4e21a5d, OS 1.74 only, the overlap list (2026-11-25)

- `ELEK_REV` is upstream `4e21a5d` (core-ar2 0.21; past e196182, the storage field `offset`). No behaviour change,
  measured: the 0.5.2 set (rc1) built there is byte for byte the one built at 2bcafa1: MAIN OS, `.syx`,
  `core-0.1-os1.74.elemod` (89c00065...) and `rytm-sidecar-0.5.2-os1.74.elemod` (d398f548...). The cores stay core-ar2
  0.1 (13fa795). `tools/test_elek_offset.py` pins the new builder (offset accepted, the profile knows core 0.21's area).
- OS 1.73 is no longer built or checked: `make` defaults to `OS=1.74`, `OS=1.73` is refused, `release-all` is 1.74 only,
  `ostarget.py crosscheck` is retired (it compares a release built for both OSes). The sources keep 1.73's addresses and
  `re/os/1.74.toml` maps them. `tools/test_makefile_os.py`.
- `make overlaps` (`tools/overlaps.py`): the bundle's sites against core-ar2 0.21's, by mod: 38 on rc1, 39 on 4699638 (the lock-limit refusal's `track_lock_set` detour overlaps `core_lock_paste`; 0029 14 then, 0023 12,
  0021 6, 0026 3, 0022 2, 0025 2); 0014, 0027 and 0030 have none. `EXPECT=N` gates a port step's count, `--staged` names
  the mods already clear.
- **Not done: the pinned core 0.21.** Upstream has published no core-ar2 0.21 elemod (newest: 0.13, in elekloader 0.11.0).
  Until it does, the core stays 0.1 and the guard below stays.
- What changes for core 0.21 (the swap, with the core storage step and the swap to core's own area, not before: on core 0.1 the guard is what keeps core 0.2 and newer out):
  `CORE_STORE_GUARD` / `CORE_STORE_SCOPES` (the 4 guard sites of 0021 and 0025) and `refuse_cores` go; the bundle's
  `resources.core` is 0.21 (a minimum) and its description loses the "core 0.1 only" text; `elek_build` takes upstream's
  released elemod (file + pinned sha256 in `re/os/1.74.toml core_sha256`, refused otherwise) instead of building the core
  from source; `release_check` refuses a core older than 0.21 and any bundle with an overlap; the release folder's core
  source archive and NOTICE name the 0.21 source; `bundle_regions` drops the region (it lies inside the core's 0.21 area;
  B0 section 3).
- Pending test: `tools/test_store_offsets.py` (expected failure until the core storage step): sound fields at offsets 30 (10 bits) and 42
  (14 bits), kit FX fields at 0/16/32/48 (15 bits).

## 12. The builder at 247d316 (core-ar2 0.22), a test-only core (2026-11-27)

- `ELEK_REV` is upstream `247d316` (core-ar2 0.22: +Drive mods' machines reach the machine table, #430; builds on GCC 15
  and later, the device flags carry `-std=gnu17`, #431). No behaviour change, measured: the 0.5.2 release set built at
  247d316 is byte for byte the one built at 4e21a5d: MAIN OS, `.syx`, `core-0.1-os1.74.elemod` (89c00065...) and
  `rytm-sidecar-0.5.2-os1.74.elemod` (105391f1..., the released file). Only the builder's source archive changes
  (`elekloader-247d316-src.tar.gz`). `release_check.py` no longer adds `-std=gnu17` to the old cores it builds for the
  refusal checks: the builder's flags have it. `tools/test_elek_offset.py` pins core 0.22 and the flag.
- 0.22 adds no site (194, the same spans): `make overlaps` stays 39. Its machine-table writes happen only for
  `core_machines` entries (flashed ones at boot, +Drive ones after `ev_boot_drive`); the bundle has none, so 0014/0021's
  slots 35..39 are untouched at run time until the core-ar2 port moves them to `core_machines`.
- **A test-only core** (option A, 2026-11-26): until the bundle's sites are ported onto core's routes,
  the bundle cannot link against the full core 0.22 (39 overlaps). For the core storage step the emulator builds
  link against a core-ar2 0.22 elemod made outside this repository from upstream's source at 247d316 with the 29 core
  sites removed that the bundle overlaps (the store's four, `st_sound_load/save` and `st_kit_load/save`, kept; all
  other 165 sites kept). `ELEK_CORE_ELEMOD=<file>` makes `elek_build` link against that file instead of building
  core 0.1: the store guard is not claimed then (it exists to keep a storage core out), the area is the profile's
  for that core (`ddr_for`: 0x47B48000-0x47FFF000), the manifest says `test_core`. `make release`, `release-check`,
  `release-assets`, `release-all` and `tools/release_check.py` refuse to run while it is set (`tools/test_core_env.py`).
  Never shipped, never in a release asset.
- `tools/verify.py` for a core with storage: the run image starts at `.boot`'s end rounded up to 16, the lockfile's
  trailer may follow it (it must be the link's own), and a test core's sites are claimed from its elemod. The bundle's
  DDR buffers are checked against the linked span (.run to .bss end) with a test core: core 0.21+'s area contains the
  `sidecar_buffers` region (B0 section 3). Dropping the region (plain .bss), 0026's two pointer bounds
  (`rui.c` 0x47be0000) and the emulator tools that hard-code the old area (`ram_emu.py`) come with that swap.
- First link of the 0.5.2 bundle against the trimmed core: refused at exactly the four guard sites (0x400081f6,
  0x4000843a, 0x4000863e, 0x400088d6); with the hook (no guard): linked, RAM 0x47b48000-0x47b885f8, verify PASS, boots
  in the emulator.

## 13. The Sidecar's bytes as core storage fields (2026-11-27)

- Fields (pinned with `offset` to the bits 0.5.x used, no `init`): 0021's `sc_arp` (sound, 10 bits @30: stored slot 46)
  and `sc_tag` (sound, 14 bits @42: stored slot 47); 0029's `sc_fx38..41` (kit, 15 bits each @0/16/32/48: FX words
  38..41's bits 15..1, stored kit 0x816..0x81D). 0029 declares the kit fields, not 0025: 0025 is a cave mod (no C
  linked by elekloader) and 0029 is the one writer. `build.py` passes the members' `[elek] storage` into the bundle's
  mod.json and asks for `resources.core` 0.20 (`STORE_CORE`, ev_store_adopt's first core) when there is any.
- The lockfile is committed (`registry/analog-rytm-mk2.lock.json`, `build.LOCKFILE`); a build links with a work copy
  and warns when its layout moves. The manifest's `elek.store` is the lockfile the link used.
- Live homes (core's): sound field byte k at +0x6d + (k < 3 ? k : 3k - 5): `sc_arp` +0x71 low 2 bits and +0x74,
  `sc_tag` +0x77 low 6 bits and +0x7a. The kit fields' live bytes are the FX words themselves. The two audio-interrupt
  reads (ext_render's arp, us_tag_copy_c's tag) read the live bytes directly (option A); every UI-task reader and
  writer goes through core_store_get / core_store_set (0021 us_untag / us_defaults / us_tick3 / MD, 0026 arp_tick,
  0029 fx_write_hi); 0021's `sp_sounds` (asm, 25 SLOT PRINTS) reads the live bytes at the pinned home.
- Adoption: `us_adopt` (0021) and `sfu_adopt` (0029), ev_store_adopt, id 0 only (another layout's bytes are left
  alone): 0.5.x's sound_load rules (the arp for every machine; the tag for 35..39 and MD's own on 42; the old-way tag
  from slot 41, the live word 0 cleared) and the four FX words. Removed: the detours `us_tag_load`, `us_tag_save`,
  `us_snd_init` (0021) and `sfx_kload`, `sfx_ksave` (0025); core loads, saves and clears those bytes. The guard
  (`CORE_STORE_GUARD` / `CORE_STORE_SCOPES`) is gone: the storage fields keep a core older than 0.20 out; release_check
  accepts an overlap or that refusal.
- Not here (a later step): the FX track's p-locks of 38..41 (lock types 42..49, 0025's three lock-row detours) stay as they are.
- Found in this step, and what was done or accepted:
  - Fixed: `us_adopt`'s old-way branch also clears the record's slot 41 and writes its slot 47 (as 0.5.x did), the one
    write to `src`: a later write-through otherwise stamps the record with this layout's ID and stock brings slot 41 back as
    SEND FX 1/2 (sfx `migrate2`). Core reads nothing of src after the handlers.
    **A dependency on core's internals**: core's handler contract (store.c) says a handler only reads
    src; this write relies on core 0.20..0.22's st_sound_load reading nothing of src after the handlers (only the live
    homes: core_routes_load, the LFO block). A core that reads or compares src after them would break it silently. So on
    every core change (a new pinned core, a trimmed test core, the swap to core's own area) re-read st_sound_load / st_kit_load there and
    re-run `sfx_emu.py <tag> migrate migrate2` (migrate2 covers the project-copy path; kit, pool and library loads take
    the same core path).
  - Fixed: a link whose lockfile differs from the committed one refuses a rel* tag (`build.check_lockfile`), and
    release_check compares the .syx's lockfile with it (`build.lock_moved`; tools/test_lockfile.py).
  - Accepted: a later change of this step changed ext_render_body's machine code beyond the arp block (GCC dropped the frame pointer: a6 a
    general register, 11 saved, locals %sp-relative, same 168 B of stack); equivalent, modcost identical, us/ISR tests pass.
  - Accepted: core saves the tag for any machine (0.5.x only for U/MD), the same as 0.5.x's live behaviour before a save;
    us_untag clears it when a slot is chosen, and a stock machine never reports it.
  - Accepted: 0013 (stored slot 42 = core's stored byte 0 and ID) is not refused with a storage core any more; 0021
    excludes 0013, so no bundle has it, and 0013 is not published as a +Drive or area mod.
  - Accepted: stock edits FX words only in the working kit's set, which core writes through; any other set persists at
    its kit's next save.
  - Done: adopt tests FAIL on a storage build without the handlers; test_store_offsets derives the live homes
    from the lockfile and checks ext.c's and the emulator helpers' constants; israrp pokes the old home to B and ar trig
    checks track 0's 45s outside full sweeps; 0021's and 0025's design.md mark the removed hooks "until the core storage step".

## 14. Four core sites on core's routes (2026-11-27)

- Ported (our site gone, core's event or table instead; details in each mod's design.md):
  0022's SysEx router patch (0x40083d6c, `looper_router`) -> `ev_sysex_in` (`looper_sysex`, order 10);
  0026's `sq_end_det` (clock exit) -> `ev_seq_tick` (`sq_end`); 0026's `pj_save_det` (save's entry) ->
  `ev_project_save` (`pj_save(pre, how)`); 0026's `smpl_cycle_det` and 0029's `sfu_title` (the page key's cycle, one
  core site, `core_cycle`) -> a `core_view_pages` entry giving SMPL WAVEFORM a shown, and core's own title push.
- build.py: `[elek] contribute` entries pass into the bundle's mod.json (table entries such as `core_view_pages`); 0022
  is refused outside the area (it has no router site of its own any more).
- Overlaps on the branch's build: 35 (29 core sites) -> 29 (25): 0022 2 -> 0, 0026 3 -> 0, 0029 14 -> 13 (`make
  overlaps` itself still reads the 0.5.2 release build, 39). The core storage step's guards (0021 2, 0025 2) were already gone with it.
- The test-only trimmed core keeps the four ported sites (core_sysex_site, core_seq_exit_site, st_proj_save,
  core_cycle): 25 sites removed, 169 kept, so the emulator runs core's real code there.
- No change in the audio interrupt. `sq_end` runs in the sequencer clock's interrupt as before (now after core's
  ev_transport / ev_seq_step and its MIDI ring drain).

## 15. 0021's value-text tick (2026-11-28)

- Ported: 0021's `jmp.l ext_pvt` at param_value_text's entry (1.74 0x400a864c, core's `core_param_text`) -> a
  `core_params` entry (`ext_pvt_param`, order 0, ids up to 468) whose text runs `ext_ui_tick` and passes (0021
  design.md, "The value-text tick through core").
- Overlaps on the branch's build: 29 (25 core sites) -> 27 (24): 0021 4 -> 2. The test-only trimmed core keeps
  core_param_text too: 24 removed, 170 kept.
- Then (2026-11-28, audio interrupt): 0021's `us_tag_copy` at core_trig_sound (0x4011f5f6) -> ext_render and
  the MD guard read the tag from `core_track_sound(t)` (0021 design.md, "The trig's tag from core's item"). Overlaps 27
  -> 26 (23 core sites); trimmed core 23 removed, 171 kept.
- Left then: `ext_sr_filt` at core_sample_h2 (0x4011cd46); gone since core-ar2 0.23 (below).
- The audio interrupt changed in one place: ext_render's tag read (a call to core_track_sound and two byte loads
  instead of a load of us_tag[t]); the copy hook at the push is gone.

## 16. 0023's folder on core's mod folders (2026-11-28)

- Ported: 0023's twelve sites on the +Drive code (readdir, resolve, exists, the two sizes, id -> path, a reference's
  check, the load, a new root entry's name, mkdir, CREATE DIR, LOAD TO PROJ's reference) -> one `core_drive_folders`
  entry (`td_folder`: list, entry, parent, load; analog-rytm-mk2/drive.h). 0023 now lives in the area (mod.toml
  `area = "elek"`); its mailbox at 0x401b9a74 (1.74 0x401b9d18) is three registry patches, as 0021's JUNO one.
- The slot list's pool picks went through 0023's wrapper on the load function; that is core's site now, so the pick
  is taken one call earlier, at the slot browser's own `jsr` of the load (0x400e3ab4, `td_pick_entry`).
- Overlaps on the branch's build: 26 (23 core sites) -> 14 (11): 0023 12 -> 0. The test-only trimmed core keeps
  core's drive sites: 11 removed, 183 kept.
- Depends on core internals (0023 design.md, "On core's mod folders"): the slot list's mark and pick read core's ids
  for a mod folder's entries and SIDECAR's slot among the folders (drive.c, not the SDK header). Re-read drive.c at
  every core change.
- Nothing in the audio interrupt changed.

## 17. 0029's pages and lock gates on core's routes (2026-11-29)

- Ported: the page key's lists for AMPLITUDE / DELAY / REVERB (6 sites: core_view_3 / 5 / 6) -> three `core_view_pages`
  entries; page_info (core_page_info) -> three `core_pages` entries (0029's `sfu_pages`, a `struct core_page` each).
- Chained behind core's sites, where core has no route for a stock id (0029 design.md, last section, has the draft
  asks): page_get_value's gate at core_param_get's resume point (0x4003846a); the lock-set check at core_lock_paste's
  (0x400c0528 [1.74 0x400c0594]); the four lock wrappers at the entries of the stock lock get / set functions that
  core's lock vtables call for a stock id (0x400a9848 / 98ba / 99ba / 9a2c [1.74 0x400a98b4 / 9926 / 9a26 / 9a98]).
  None of them shares a byte with a core site.
- Overlaps on the branch's build: 14 (11 core sites) -> 1 (1): 0029 13 -> 0. Left: 0021's ext_sr_filt at
  core_sample_h2 (the audio interrupt; waits for the decision and the upstream ask). The test-only trimmed core
  keeps every core site but that one: 1 removed, 193 kept.
- Nothing in the audio interrupt changed.
- **core-ar2 0.23: overlaps 1 -> 0.** 0.23 has a per-slot sample-layer mute (`core_sample_mute`, its two sites in the
  sample player). 0021's ext_render stores the mute there and its own three sites (the mixer's call and two in the
  sample player's voice loop, the audio interrupt) are removed (0021 design.md, "The sample layer's mute on core-ar2
  0.23"). The bundle links against core-ar2 0.23 as it is, all 195 sites kept: no trimmed core is needed any more. The
  audio interrupt changed in that one place: a byte store in ext_render instead of a bit set, and core's sites doing
  what ours did.

## The core is built here from the pinned source (core-ar2 0.23)

The bundle now links with the core-ar2 the build makes itself, not with a core file made elsewhere.

- **One pin.** `ELEK_REV` (Makefile and `tools/build.py`) and `core_rev` (`re/os/1.74.toml`) name the same upstream
  commit, a3b106f (upstream main, the merge of #458; until 2026-12-03 9b14e0d, a merge-test commit only on PR
  branches): the builder and the core's source. `core_version` is 0.23 and `core_sha256` is the core elemod that
  source gives with our patches applied (94246156... with the late-combine pass off; 8c7c425d... after the core trim's second trim, section 20; 6285201b... after its first correction, section 19, 47006f57... after its cut 3; a3b106f unpatched gives a7eba459..., 9b14e0d gave 6fbee963...).
- **The toolchain is part of the pin.** The core has C in it, so its bytes depend on the compiler: m68k-elf-gcc 16.2.0
  and GNU as 2.47, with the flags elekloader's `sdk/build.py` at that commit passes (`-fno-fold-mem-offsets` where
  the compiler has it; the device's own `-std=gnu17`) and, since the core trim's no-delay-skip correction (section 20),
  `-fno-late-combine-instructions` where the compiler has it, which `build.py` writes into the core's `mod.json`. `build.py` (`check_core_sha`) refuses a core that comes out
  with another sha and names the compiler it found; a build never links such a core silently. Two builds here gave
  the same core and the same `.syx`.
- **The release records it.** `TOOLCHAIN.txt` names the commit, the core's version and sha256, the compiler and the
  assembler; the core's source and the builder's go beside the files as before (one commit, two archives).
- **Our patches on the core.** `re/os/<os>.toml` `core_patches` lists patch files in this repository
  (`mods/0027-elekloader/core-patches/`), applied in order to the core's source at `core_rev` before the build
  (`build.py` `apply_core_patches`: exact, no fuzz, never reversed; a patch already in the source is refused, which
  is the sign to drop it). The release's core source archive is the tree that was built (written by `build.py`,
  reproducible: sorted names, fixed times), with the patch files in `SIDECAR-PATCHES/` (and `CFLAGS.txt` there: the
  cflags in the core's `mod.json` are the build's, no patch file's), so `release_check`'s rebuild
  from the published archive still gives the published core. Each patch is a fix we report upstream; when upstream
  has it, delete the file and its `core_patches` line and repin. Today ten: the five below, then the three cuts of
  the core trim (section 19) and the two patches of its second trim (section 20: sample-skip-off and no-idle-sites; its
  delay-watch patch went out again with the delay's site), which take out or shorten work we do not
  use rather than fix anything:
  - `core-ar2-0.23-fx-trim-lr.patch` (2026-12-03): fx.s's send trim (`core_fx_skip_want`, section 18) put gain L x
    sample into ACC1 and gain R x sample into ACC0, and ACC0 is stored first as the bus's L word: every send bus that
    took the trim (1..5 sending slots) came out mirrored L/R against stock's loop. Found by `skips_emu.py fxblock`;
    the patch swaps the two `mac.l` accumulators (two instruction words in the core's `.run`).
  - `core-ar2-0.23-lock-id-bits.patch` (2026-12-03): with a trig held, stock asks a knob's lock (`core_lock_get_vt`)
    for every knob it draws, about 800 times a second per held trig, and `core_lock_set_param` first searched every
    registered lockable parameter for the id (`core_lock_by_id_in`), nearly always a stock id none has. The patch
    keeps a bit per id below 1024, set in `make()` for each parameter `by_code` takes, and answers 0 at once for an id
    whose bit is clear; ids from 1024 and negative ones still search. Exact (const tables made once; a stale bit only
    sends that id through the search). Measured with `skips_emu.py heldtrig`'s scenario in the timing emulator, 4
    held trigs, stopped: their extra cycles 37.8 -> 34.4 M (stock 17.5 M). Independent of the fx-trim patch; drop it
    alone to go back to upstream's search.
  - `core-ar2-0.23-page-info-low.patch` (2026-12-03): stock asks page_info (0x400ff5e0) for every knob it draws, and
    with trigs held on the TRIG page for each held step's pages, and core's site at the entry sent each ask into the
    area and back. The patch moves the site to 0x400ff5fe, stock's `move.l #0x401ec820,%d0` for a page id above 11
    (reached only from the range compare), where `core_page_info_hi` walks `core_page_fns` and `core_pages` as
    `core_page_info` does and answers stock's empty page otherwise. Exact while neither table has a page 0..11 (ours:
    0029's pages are 12..14); `core_page_info_guard` (after `ev_boot_drive`, the tables final) writes the entry's jmp
    back when one does, so such a bundle runs upstream's site. Measured as above: 33.9 -> 32.7 M (idle 465.5 ->
    464.8 M); `us_emu.py heldp2` checks that the bundle has no page 0..11 entry. The
    guard is kept, not refused at build time: a page 0..11 can come from a +Drive mod that the Drive Loader links at
    `ev_boot_drive`, which no build-time check of our bundle sees. It now writes the site as drive-loader-ar2's
    `dl_apply_site` / `dl_flush` do from the same boot hook (so in the same CPU mode): SR 0x2700 from the first store
    to the last push, the data-cache lines over the six bytes pushed with the set from An[12:4] (the first version
    masked 0x0ff0 and so pushed the wrong set for 0x400ff5e0 in a 32 KB cache) in all 4 ways and (2026-12-05) each
    line once more by its own address, since stock's CACR sets SPA and the manual has CPUSHL then search by address
    (unconfirmed on a unit: 0026's `icl=spa` check asks it; the guard is right under either reading), then CACR
    0xA40CE100 (the instruction and branch caches invalidated). `sfu_emu.py coreguard` makes it fire (a cold boot stopped at the
    guard, a core page 4 poked in; and from the UI task with page_info's code cached) under the emulator's cache
    model at 16 and 32 KB, with and without `DTEMU_CPUSHL_SPA=1`; `coreexact` compares page_info, the lock get and uirec with their unpatched forms id by
    id; 0021 reads page_info's entry word before it uses stock's table for ids 4 / 5 (`us_emu.py heldcore`).
  - `core-ar2-0.23-lock-get-stock.patch` (2026-12-03, on top of lock-id-bits): `core_lock_get_vt` (the sound set's
    +60) becomes a short entry in lock.c: once the tables are made, an id below 555 whose `id_bits` bit is clear jumps
    to stock's 0x400a98b4 with the caller's frame; every other id goes to rows.c's `lock_get` (now
    `core_lock_get_full`) as before. Exact: for such an id `core_lock_by_id_in` answers 0 and no `core_param_locks`
    entry is below 555, so `lock_get` ended in that same stock call. Measured as above: 32.7 -> 29.3 M.
  - `core-ar2-0.23-uirec-stock.patch` (2026-12-03): `core_uirec_hook` (looks.s, uirec's site 0x400ff5c2) answers
    0x419a4888 + 84 * id itself for an id 0..468 when `core_knob_faces` is empty (fixed at link) and the id's
    parameter record names a machine slot outside 34..52; every other id calls `core_uirec` as before. Exact:
    `core_knob_face` and `core_machine_look_of` both answer 0 for such an id, so `core_uirec` answered that record.
    Measured as above: 29.3 -> 27.5 M (idle 464.7 -> 462.4 M).
- **`ELEK_CORE_ELEMOD` stays test-only**, for a core made elsewhere; the release targets refuse it as before.
- **What the build records about the core** (the manifest's `elek`): `core_sites` (core 0.2 and newer patch the OS at
  their own sites, which `verify.py` then claims from the core's elemod) and `core_region` (core 0.21 and newer link
  into the large area that also holds the bundle's reserved DDR region, so the bundle's buffers must keep off the
  linked span, `.run` to the end of `.bss`, not off the whole area). `tools/emu/ram_emu.py` reads the same span.
- **The bundle asks for core 0.23** (`resources.core`, `STORE_CORE`): it uses `core_sample_mute` and the scaled lock
  turn. `tools/overlaps.py` counts against 0.23: 0.

### A link without the committed lockfile gives another layout: the release ships the lockfile

A link of the two published elemods with no lockfile gives layout 0x8e795d09 (kit generation 1, the eight FX lock
codes in the order hi, lo, hi, lo ...); the committed lockfile gives 0x57dfa60b (kit generation 2, one ancestor, the
codes in the order four hi then four lo). The fields' bits are pinned and equal; the layout ID and the lock codes
are not, so a unit linked without the lockfile would not read the FX locks of a project saved by a build made here,
and the reverse. Who is affected: only someone who links the elemods themselves. The patcher on our site applies
records that rebuild our `.syx` byte for byte and never links.

So the lockfile is part of the release: `make release` copies `registry/analog-rytm-mk2.lock.json` into the set (in
`SHA256SUMS`); `tools/combine_release.py` refuses a one-OS set without it; `tools/release_check.py` checks that the
published one is the committed one and gives it to every link it makes (the command line's `--lockfile`, the web
bridge's `store`), which then rebuild our `.syx`; `docs/ELEKLOADER.md` tells a user who links to do the same. A later
release that adds a field keeps bits and codes through the same file. (Committing the layout a fresh link gives
instead would only help until the next field.)

### The buffers are plain .bss; no region of ours inside core 0.23's area

With core 0.21 and newer the linker's area (0x47B48000-0x47FFF000) holds the DDR block the bundle used to reserve
for its ten UI buffers (0x47C00000-0x47F00000, registry pool `sidecar_buffers`). elekloader compares a region only
with other regions, and a +Drive loader lays out its mods and stages files in the area after the linked RAM, so it
would have run through that block and our buffers.

So the buffers are ordinary `.bss` of the linked RAM again (0026's shadow, staging, comp, comp_in, the three text
tables and ux; 0029's sfu_x and sfu_p; about 29 KB). The linker counts them in the RAM's end, and whatever comes
after it starts above them. In the mods the `DDR()` lines stay, the macro now just defines the buffer; each mod still
zeroes its buffers in its first tick. 0026 reaches 0029's `sfu_p.ovl` by the symbol (`sfu_p + 4704`, which 0029
asserts), not by a literal address, so 0026 now requires 0029. The registry holds no `[[buffer]]` claim and the
bundle declares no region.

What guards it:
- `verify.py`: with no buffer claim in the build, no symbol of the bundle may lie in the old block;
- `tools/emu/ram_emu.py` `region`: the ten buffers lie in the linked RAM's `.bss`, none in the old block, the RAM
  ends below it; `dirty`, `dirtyui` and `first` run as before on the buffers' new places;
- `release_check.py`: the bundle declares no region;
- kept for a later claim: a bundle that does declare a region with core 0.21+ gets `conflicts: ["drive-loader"]`
  (`region_conflicts`), the build refuses a link whose RAM reaches a region (`region_clear`), and `verify.py`
  checks a region against the linked RAM.

### What the release check proves about the core

It rebuilds the core from the published source archive with the pinned builder and the local toolchain and compares
the result with the published core, byte for byte. `build.py` refuses to link a source-built core when the OS file
names no `core_sha256`, and refuses a builder checkout with changed files. A core newer than the pinned one that
happens to link is not refused by an overlap any more (there is none): the release is the pair of files with their
hashes, and the guide says so.

## 18. The core's exact skips on at boot (2026-12-03)

core-ar2 (0.16 and later) has idle skips that are off at boot and run only while a mod sets their byte. No Sidecar mod
set any of them, so a build on the core-ar2 port ran without the equivalent of 0.5.3's sample skip (every test project of the M0
note sat at 100 % busy in the model). 0027 now sets the three that are exact, once, at boot.

**Where:** 0027 has its own code now (`stub.s`, `area = "elek"`): `ek_skips_boot`, subscribed to core's `std_boot`
table (core_boot_init's last call, from core's `.boot`: the mods' RAM image in place and its `.bss` clear, before the
OS starts its tasks and audio). 0027 is the mod that owns the core (it names it and pulls it in); 0028-elek-hello is
not in the release set; the other mods own their features, not core's settings. `std_boot` is a plain table of
`void f(void)`, so a subscription by its name needs no `"events": "std1"` (core's own std map sends std1's ev_boot
there). Each byte is read at every use and nothing else writes it, so a test can poke one back to 0.

| byte (skips build 1, 1.74) | what it turns on (core-ar2 SKIPS.md) | why the output is stock's, bit for bit |
|---|---|---|
| `core_sample_skip_want` (0x47b7f0ed) | sample.s at 0x4011cc08 / 0x4011cd46: a voice slot whose sample layer is not playing (+0x28 0), with no trig this block or the last, a zero filter history (+0x2c..+0x5b) and MACSR in stock's mode (0x20) skips the resample, the 2:1 filter and the output stage | such a slot fetches from a zero buffer: zero in with zero history gives exactly zero out and keeps the history at zero; core writes what the steps would have: the phase words (+0x1c, +0x20, +0x04, `rate << 10` added in 64 bits), the gain word (level^2 x 2, or the fade's last gain asr 2) and 32 zero longs, and leaves the accumulators, %a0 and %d6 as stock's last `movclr` does |
| `core_ui_skip_want` (0x47b870fc) | cast.s at 0x401b82f2: stock's `__dynamic_cast` answers from a 32 KB memo keyed by the source's vtable pointer, both types and the hint | the vtable pointer fixes the complete type and the subobject's place in it, and vtables and type infos never change, so the memo's offset is the one stock's search gives; a miss runs stock's search; only the UI's CPU changes |
| `core_fx_skip_want` (0x47b87340) | fx.s / fx.c at 0x4010e75e (send trim), 0x4010e7c4 (delay skip) | trim: a slot whose two gains and two increments are 0 adds exactly 0 (and keeps its gains), so the loop runs only the sending slots, in stock's order (none: the bus is written as zeros; more than 5: stock's loop). Delay: not called while its bus is 0, its parameters are those of its last call, that call changed none of its state and wrote 0, and nothing but 0 went into its 4 MB line for 16,400 blocks; the eDMA then moves zeros, as a call would. The reverb site (0x4010e81e) calls stock unless `core_reverb_clear_want` is set |

Left off: `core_voice_skip_want` (a skipped slot's next SYN note starts from the boot's digital state: the sound
changes; and its site is not installed since the core trim, section 19, so setting it would do nothing),
`core_reverb_clear_want` and `core_delay_clear_want` (a cleared tail starts from silence). The holds
(`core_*_skip_hold`) are untouched; no Sidecar mod takes one.

Since the core trim's no-delay-skip correction (section 20, "No delay skip") core's delay site (0x4010e7c4) is not installed: the FX
block calls stock's delay itself in every block, `core_fx_skip_want` turns on the send trim only, and the delay skip's
part of the table above and of the figures below is history.

Checked on OS 1.74 in skips build 1's image: core's `jsr` / `jmp` at each site above, over stock bytes as SKIPS.md gives them
(h1 `202b 0024 41f0 0a00`, h2 `41eb 002c 2f08`, the cast `4e56 ffd8 48d7 043c`, the send `2203 2003 ed89`, the delay
`4eba f25e 3639 8000 fbb6`). The addresses of the bytes are core's symbols as the build records them
(`build/manifest_TAG.json`, `elek.symbols`); the tests read them there. Adding 0027's code moves core's `.bss` by 28
bytes (skips build 0 0x47b7f0d1 -> skips build 1 0x47b7f0ed for the sample byte); core's code does not move.

Where a skip saves (idle base, stopped, timing emulator exact, 4 s; `tools/emu/skips_emu.py busy`): all three off 88.8 %,
the sample skip alone 78.7, the FX skip alone 84.6, the UI memo alone 86.0, all three 72.5 (-16.3 points).

Tests (`tools/emu/skips_emu.py`, suite `skips`): `boot`, `null` (the codec's output with the skips on and poked off,
bit for bit), `busy`. One limit of the emulator, in `null`'s docstring: its analog voices take the control frame
when the CPU sends it, so while the voices' frame changes (a trig, an envelope), how long the audio interrupt takes
moves the FX return (channels 14/15) by a few LSB; a timing-only control (0030's FX-in switch: about 534
instructions a block, no codec change) does the same. Quiet windows compare all 16 channels; the playing window
compares channels 0..13.

## 19. The core trim (2026-12-04)

core-ar2 installs every one of its sites whatever the bundle uses, and some of them run every block or every knob
record (cost research, 2026-12-03). The trim takes out the always-running ones that no Sidecar mod uses, as core patches
(a site list in core-ar2's `mod.json` plus early-outs), each exact for what we build and each with a failing-first cost
bar in `tools/emu/skips_emu.py` (the timing emulator with its function probe; the bars and their reasons are in the
script's docstring). Kept: store, rows, lock, scenes, pages, drive, seq, sysex, sound, sample, FX, cast, intake, USB
gain and the fixes. Each cut: every caller of what it removes grepped in core-ar2 (nothing else in the core may call
it), `skips null` (16 channels bit for bit), the area's named tests, the core rebuilt twice to the same sha and linked
with the committed lockfile to layout 0x57dfa60b. Trim builds 0 (the 0.5.3 base) to N.

| cut | patch | what goes | why it is exact | cost bar, base -> cut |
|---|---|---|---|---|
| 1 | `core-ar2-0.23-no-voice-site.patch` | the silent-voice skip's site (0x40121208) and its `ev_render_in` snapshot `core_voice_boot` | the skip changes the sound, so it stays off (`core_voice_skip_want` 0): off, the site gave stock's `%a1` and flags, and the snapshot is only read by a skipped slot's reset. `idle.c` / `idle.s` stay linked (`sample.s` reads `core_voice_skip_hold`) | `costvoice`: 2.85 / 2.94 us a block (idle stopped / playing) -> 0 |
| 2 | `core-ar2-0.23-no-lfo-apply.patch` | `core_lfo_apply`'s site in the LFO pass (0x4009eac0, 13 tracks a block) | a slot above 41 is a code only when the destination list offered one, and it offers only fields declared `"lfo"`: no Sidecar field is. Without it the pass is stock's and `core_lfo_code` stays 0, so `core_lfo_offset` answers 0, as it did | `costlfo`: the LFO pass 13.66 / 13.91 -> 12.38 / 12.64 us a block (stock 12.57 / 13.04) |
| 3 | `core-ar2-0.23-no-load-meter.patch` | the load meter: `core_load_out` off the render bus, `core_load_in` only counts blocks | nobody reads `core_audio_load` (0026 has its own meter); it stays 0, which its readers take as "not busy"; `core_block` (smooth.c, idle.c) counts as before | `costmeter`: 1.25 / 1.30 -> 0.20 / 0.23 us a block; `core_render_out` 1.82 -> 0.94 |
| 4 | (not made) | knob looks / faces / flags: early-outs for ids nobody registered | built and exact (trim build 4: range, flags and dial for ids -1..1100 as core's C, 0029's slots poked in; `coreexact`, `heldcore`, `heldp2`, null pass) | `costlooks` (4 held trigs over stock): 8.2 M on trim build 3 -> 9.9 M on trim build 4, no gain. The hooks' own cost is small since `uirec-stock`; the rest is stock redrawing. Not taken: no gain for more patched core |
| 5 | (not made) | an early-out in stock's memcpy / memset for copies under 88 bytes, before the jump to the area | a size test alone made the interrupt slower (419.86 -> 420.31 us a block); the interrupt's copies are 88 bytes and more (`ob_in_write`), so only a full fast path in a code cave helps, about 0.7 us a block | `costmem` stays as a named test. Not taken: a cave needs a site claim, is not upstreamable, for 0.1 % of a block |

All three cuts (trim build 3) against the base (trim build 0), the audio interrupt in us a block (the cycle model) and the idle busy
figure: idle stopped 426.53 -> 421.06 us (busy 68.23 -> 67.46 %), idle playing 526.38 -> 519.43 us (84.69 -> 83.67
%), busy project stopped 627.49 -> 619.57 us, playing 621.96 -> 615.66 us. 4 held trigs: +9.3 M over stock -> +8.2 M.
`costlooks` and `costmem` are named-only tests in `skips_emu.py` (not in `all`) and keep their bars for a later
round.

The guard and the cost tests (2026-12-04):
- **The guard** (`tools/build.py` `check_core_trim`, `tools/test_core_trim_guard.py`): while a cut's patch is in
  `core_patches` the build refuses a mod that relies on what it takes out: a storage field with `"lfo": true`
  (no-lfo-apply), a mod whose object uses `core_voice_skip_want` or `core_voice_skips` (no-voice-site), or
  `core_audio_load` (no-load-meter). Drop the patch (and repin) before such a mod goes in.
- **No LFO destination is offered.** no-lfo-apply.patch also makes lock.c's table mark no code an LFO destination
  (`lfo_ok` 0), so neither LFO's destination list offers a mod parameter that the pass would then not move (a
  +Drive mod's `"lfo"` field too, which no build-time check sees). Exact for our build: no field had the flag.
  `skips_emu.py nolfo` pokes the flag into every code and checks `lfo_ok` stays 0.
- **Patch order.** no-lfo-apply.patch's `mod.json` hunk has page-info-low.patch's 0x400ff5fe site as context, so it
  applies only after that patch (the order in `core_patches`); if upstream takes page-info-low in another form, it
  must be regenerated (apply_core_patches refuses it until then).
- **The cost tests' emulator.** The function probe is a small addition to the timing emulator's `Probe` (src/timing.rs),
  found through `RYTM_EMU_TIMING` (a timing-emulator build, beside `RYTM_EMU`'s checkout by default); without it a cost test fails with one line, not a
  traceback. `cost` (absolute bars on the whole interrupt) is named-only: unrelated work that adds time would fail
  it; costvoice / costlfo / costmeter stay in `all`. `site_blk` fails on a missing symbol instead of counting 0.

## 20. The core trim, second trim: a busy project back at 0.5.3's level (2026-12-04)

After the first trim a busy project still cost more than on 0.5.3: on the test project (project A of `skips_emu.py`: 12
tracks, LOP and SMP on 8, DEL on 2, REV on 3) the audio interrupt took 619.6 / 615.7 us of the 667 us block stopped /
playing against 0.5.3's 586.1 / 597.0, and the SCOPE page drew 0.3..0.7 new frames a second playing against 3..4.
Where the time went (research, 2026-12-04): two thirds was two voices that loop the OFF sample, which 0.5.3's own
sample skip took and core's did not; then core's delay wrapper, which copied and compared the delay's state every
block for a skip that could not follow; then sites that only pass through to stock.

**The bar** (`skips_emu.py`, named only: absolute, like `cost`): `busylevel`, the busy figure (the share of the CPU
taken: what is left is the UI's) at most 0.5.3's on the same project and windows, with a guard on the interrupt; and
`busyfps`, SCOPE on the same projects with the real engine core as the host, its commits capped at 5 a second while
playing: at least 9 new frames a second stopped and 4 playing. Two projects: A as above, where the SMP turn leaves
BD's and HT's slot OFF with LOP on, so two voices loop the OFF sample; and B, A without that accident (LOP and SMP
only on the five tracks whose slot takes a wave): no voice plays the OFF sample, as in most real projects. The bar is
the busy figure, not the interrupt's time: the core-ar2 port's UI side costs about 2 points of CPU less than 0.5.3's (core's
cast memo), so the same busy figure is reached with a longer interrupt.

| step | patch | what changes | why it is exact | test that failed first |
|---|---|---|---|---|
| A | `core-ar2-0.23-sample-skip-off.patch` | core's sample skip (sample.s h1) also takes a slot that plays the OFF sample: playing, and its data pointer +0 is sample table entry 0's (0x41329e70, read live) | the OFF sample is 248 frames of zero, so with a zero filter history every step gives 0, as for a slot that plays nothing; h1's trig test leaves out the block before a start and the block of it, the only blocks where stock's gain rule differs for a playing slot (0x4011ce88), so h2's gain word is stock's unchanged; the start, the loop and the end are set up outside the two sites. It is 0.5.3's shipped candidate rule | `us smpoff`: the OFF loop's voice ran its loops (7 voices skipped a block, not 8). With it: the 8 records, S and the mixer's ring the same with the skip on and off through retrigs, a one-shot's end, a rate off 1.0 and a wave looping beside it (which is not skipped); 2 s of the codec's words 0..13 the same |
| B | `core-ar2-0.23-delay-watch.patch` | `core_fx_delay` copies and compares the delay's 83 state longs only around a call that began with `d_zero_blocks + 1 >= LINE_BLOCKS`; `zero()` leaves at the first group of four longs that is not 0 | the skip reads `d_still` only once `d_zero_blocks` has reached LINE_BLOCKS, and it only gets and stays there through calls that began at LINE_BLOCKS - 1 or above and wrote 0: the last call before any skip is a compared one, so the same blocks are skipped | `skips costfxdelay`: the wrapper over stock's delay call, tail ringing: 12.9 us a block (a thin tail) and 10.7 (a dense one), now 7.8 and 6.6. `delayjoin`: the skip begins at the same block (LINE_BLOCKS calls that write 0, then every block; block by block against stock's call, idle and in a tail); `delaytail`: 6 s of a tail, all 16 channels, on against off |
| C | `core-ar2-0.23-no-idle-sites.patch` | the reverb's site (0x4010e81e) not installed | `core_fx_reverb` only calls stock's reverb unless `core_reverb_clear_want` is set, which changes the sound and stays 0 | `skips costsites` (the four below together: stock's instructions at the three addresses, no time under core's four symbols, `core_block` still +1 a block) |
| E | the same | the sample intake's site (0x40121134) not installed | with no `ev_sample_intake` handler it is a test and stock's call; no Sidecar mod subscribes | `costsites` |
| F | the same | `core_block` counted by `core_render_in` itself (its first instruction), `core_load_in` not subscribed | the count runs before every `ev_render_in` handler, as order 0 did; smooth.c and idle.c read it as before | `costsites`, `pm stack` |
| G | the same | the render's exit site (0x401216c2) not installed | `ev_render_out` has had no subscriber since the first trim's cut 3; with an empty list `core_render_out` was stock's `movem.l` | `costsites` |
| D | (not made) | 0031's `rp_render` off the render bus while no pad plays | it is 5 instructions when idle (about 1 us a block as cache lines). Taking it off the bus needs a gate that 0026's stub tests and 0031 sets, across two mods, with the pads' timing at stake, for a mod that only dev builds carry | |

For each of C, E, F and G every caller was grepped in core-ar2 (`core_fx_reverb_site`, `core_sample_intake_s`,
`core_render_out`, `core_load_in`: the site or the subscription was the only use). The guard (`tools/build.py`
`CORE_TRIM_GUARDS`, `tools/test_core_trim_guard.py`): while no-idle-sites.patch is in `core_patches` the build refuses
a mod whose object uses `core_reverb_clear_want`, and a mod that subscribes a handler to `ev_sample_intake` or
`ev_render_out` (it would never run). F takes nothing a mod can ask for. Offload M4 (the sample layer on the
Sidecar) needs `ev_sample_intake`: drop the patch then, or split it.

What B does not do: while the delay's bus is 0 the wrapper still reads the bus through (64 longs of SRAM, about 3 us),
and in a tail with gaps also the staging block and the output; and on a project that never fed the delay (the skip
taken every block) the wrapper is 0.7 us dearer than before (3.7 -> 4.4 us a block: the code around the call moved).

**The figures** (timing emulator, the cycle model, OS 1.74; the interrupt in us a block and the busy figure, stopped /
playing, 2 s windows; trim build 5 is the first trim's head):

| build | the idle base: us, busy % | project A: us, busy % | project B: us, busy % | 4 held trigs, M cycles over stock's |
|---|---|---|---|---|
| 0.5.3 | 437.3 / 523.1, 71.44 / 85.88 | 586.0 / 597.0, 94.73 / 97.96 | 584.3 / 596.1, 94.44 / 98.00 | +9.7 M |
| trim build 5 (first trim) | 421.1 / 519.4, 67.46 / 83.66 | 619.6 / 615.7, 97.89 / 98.77 | 606.0 / 606.9, 95.54 / 97.50 | +8.2 M |
| trim build 7: + A | 419.8 / 504.4, 67.28 / 81.39 | 605.1 / 604.2, 95.40 / 96.85 | 607.2 / 607.2, 95.74 / 97.56 | +8.1 M |
| trim build 8: + B | 422.0 / 506.2, 67.69 / 81.72 | 598.5 / 604.3, 94.35 / 96.88 | 599.7 / 606.5, 94.56 / 97.46 | +8.2 M |
| trim build 9: + C, E, F, G (all) | 419.6 / 503.8, 67.32 / 81.34 | 595.8 / 601.5, 93.92 / 96.42 | 597.1 / 603.6, 94.13 / 96.92 | +8.2 M |

SCOPE open, new frames a second on the Rytm's screen (the engine core as the host; capped: its commits paced to 5 a
second while the Rytm plays, as shipped; uncapped: never paced; one run each, a third of a frame is the resolution):

| build | A stopped: capped, uncapped | A playing | B stopped | B playing |
|---|---|---|---|---|
| 0.5.3 | 9.3, 9.7 | 4.3, 7.0 | 9.7, 9.7 | 5.0, 7.7 |
| trim build 5 (first trim) | 5.7, 6.3 | 1.3, 4.0 | 10.0, 10.0 | 4.7, 8.7 |
| trim build 7: + A | 9.7, 10.0 | 5.7, 9.3 | 9.7, 9.3 | 4.7, 8.7 |
| trim build 8: + B | 9.7, 10.0 | 5.0, 9.3 | 10.0, 10.0 | 4.7, 8.7 |
| trim build 9: + C, E, F, G (all) | 10.0, 10.7 | 5.0, 9.3 | 10.0, 10.0 | 5.3, 9.3 |

The bar holds on both projects at the last step: project A 93.92 / 96.42 % busy against 0.5.3's 94.73 / 97.96, project
B 94.13 / 96.92 % against 94.44 / 98.00, and SCOPE draws 10 new frames a second stopped and all 5 the capped core
sends while playing.
The interrupt itself stays longer than 0.5.3's on a busy project (A +9.8 / +4.4 us, B +12.8 / +7.5 us): core's FX
path with a zero bus and its sample sites against 0.5.3's lighter stubs. On the idle base it is shorter (-17.8 / -19.3
us). A alone gives nothing on project B (it has no such voice; its test in h1 costs the four playing voices 1 us
together); B alone costs the idle base 2 us, which C..G give back.

`skips null` passed at every step (the base and project A stopped: all 16 channels bit for bit; A playing: channels
0..11, and 12..15 only where the timing control moves them too).

### No delay skip (2026-12-04)

Step B is taken back, and with it core's delay skip as a whole. The skip leaves stock's delay out only while the
delay's bus is 0 and its 4 MB line holds nothing but 0, which is true until a project's first echo and never again
(stock's delay does not decay to exactly 0, and the delay clear changes the sound). A set that uses no delay on any
track is not the case to make faster; on a busy project the wrapper only cost time. So:

- **The delay's site (0x4010e7c4) is not installed**, as the reverb's: its line is out of the core's `mod.json` in
  `core-ar2-0.23-no-idle-sites.patch`, now four sites. The FX block keeps stock's own
  `jsr 0x4010da24; move.w 0x8000fbb6,%d3`. `core_fx_delay` stays linked and is never called (grep over core-ar2:
  `core_fx_delay_site` was its only caller, the site the only use of `core_fx_delay_site`).
- **`core-ar2-0.23-delay-watch.patch` is dropped**, not folded: it only changed `core_fx_delay` and `zero()`, code
  that no longer runs (`zero()`'s other caller is `core_fx_reverb`, not called either). fx.c is upstream's again and
  the series is one patch shorter (ten).
- **`core_fx_skip_want` stays 1**: it is also the send trim's byte (fx.s, `core_fx_send_site`), which is untouched.
  `core_fx_skips` now stays 0.
- **The guard**: while no-idle-sites.patch is in, `tools/build.py` also refuses a mod that uses
  `core_delay_clear_want` (it would do nothing) or `core_fx_skips` (it would read 0 for good);
  `tools/test_core_trim_guard.py`.
- **Tests** (`skips_emu.py`): `costsites` has the delay's site as its first (stock's bytes at 0x4010e7c4, no time
  under `core_fx_delay_site`); it failed on trim build 9 (core's `jsr` there, 4.75 us a block on the idle base). `boot`,
  `null` and `delaytail` check that `core_fx_skips` never moves; `fxblock` finds stock's own call in the FX block
  and no `jsr` to core's site, and that no block leaves the call out; `costfxdelay` is now "core_fx_delay is never
  called, stock's delay in every block" (idle, a thin tail, a dense one); `delayjoin` (the skip begins where it did)
  is gone with the skip, and so is `fxblock`'s second bite (the skip forced on). The sound is stock's by
  construction (stock's bytes at the call, stock's routine behind it) and by `null`, `delaytail` and `fxblock`,
  which pass: all 16 channels bit for bit in the quiet windows and through 6 s of a tail.

| build | the idle base: us, busy % | project A: us, busy % | project B: us, busy % |
|---|---|---|---|
| trim build 9 (second trim) | 419.6 / 503.8, 67.32 / 81.34 | 595.8 / 601.5, 93.92 / 96.42 | 597.1 / 603.6, 94.13 / 96.92 |
| trim build 11: the delay's site out | 441.6 / 527.0, 70.58 / 84.83 | 588.1 / 598.5, 92.72 / 95.92 | 590.1 / 601.4, 93.02 / 96.55 |

A busy project gains 7.7 / 3.0 us a block (A) and 7.0 / 2.2 (B): 1.2 / 0.5 and 1.1 / 0.4 points of busy. The idle
base, which never fed its delay, gives the skip's gain back: +22.0 / +23.2 us (stock's delay is 28.5 us a block), 3.3
/ 3.5 points; it stays under 0.5.3's busy figure (71.44 / 85.88 %). `skips busy` (the idle base with the three bytes
on against off) now shows 82.5 -> 70.6 %: the sample skip and the UI memo; the FX byte alone gives 0.1 point there.

### GCC's late-combine pass off (2026-12-04)

GCC 15 added the late-combine pass (`-flate-combine-instructions`, on at -O2 and -Os). On m68k it can fold an address
into a post-increment move (GCC PR 123853); elekloader 0.12.1 turns it off for m68k next to
`-fno-fold-mem-offsets`, after our pin. We build with GCC 16.2 and passed only `-fno-fold-mem-offsets`. With the pass
off the assembly differs in most of core-ar2's C and in all of our mods' C, so no single function was shown to be
wrong: the flag takes the pass out as a class, as the other one does.

- **The core**: `tools/build.py` (`probed_core_cflags`, `add_core_cflags`) asks the compiler for the flag exactly as
  the builder's `sdk/build.py` asks for its own probed flag (a one-line compile with `-Werror`), and writes what it
  takes into the `"cflags"` of `mods/core-ar2/mod.json` in the scratch source the core is built from, after our
  patches. The pinned elekloader checkout is not edited (the build refuses a changed one), and the core source
  archive carries the flag: the unchanged pinned builder rebuilds the published core from it (checked: the same
  sha). `tools/test_core_cflags.py`. Not a move to elekloader 0.12.1: the core stays our a3b106f line.
- **Our mods**: every `mods/*/build.sh` that compiles C takes its probed flags from `tools/m68k_probed_cflags.sh`
  (both flags, each only when the compiler takes it: the one build.sh compiles with, `M68K_GCC`, `m68k-elf-gcc`
  unless set). 0031's build.sh had neither; `-fno-fold-mem-offsets` changes
  none of its code. All `stub.s` are regenerated (before the change each regenerated byte-identical, so the diff is
  the flag's alone).
- **Size** (the linked `.run` of each mod, bytes; the build's own figures): 0021 +48, 0022 +4, 0023 +20, 0025 0,
  0026 +184, 0029 +68, 0030 -12, 0031 +36; the linked blob 187100 -> 187600 (the core's part +152), the area's spare
  RAM 4630908 -> 4630408, the flash's spare 981904 -> 981248 bytes.
- **Core**: 94246156..., built twice (trim build 12, trim build 13: the same core, source archive and `.syx`), layout 0x57dfa60b
  with the committed lockfile, byte-identical.

| build | the idle base: us, busy % | project A: us, busy % | project B: us, busy % |
|---|---|---|---|
| 0.5.3 | 437.3 / 523.1, 71.44 / 85.88 | 586.0 / 597.0, 94.73 / 97.96 | 584.3 / 596.1, 94.44 / 98.00 |
| trim build 11: the delay's site out | 441.6 / 527.0, 70.58 / 84.83 | 588.1 / 598.5, 92.72 / 95.92 | 590.1 / 601.4, 93.02 / 96.55 |
| trim build 12: + the late-combine pass off | 440.4 / 526.3, 70.40 / 84.74 | 587.8 / 598.3, 92.68 / 95.91 | 589.1 / 600.5, 92.86 / 96.42 |

The bar holds on both projects after it (`skips busylevel`, `busyfps` on trim build 12): project A 92.68 / 95.91 % busy and
B 92.86 / 96.42 % against 0.5.3's 94.73 / 97.96 and 94.44 / 98.00; SCOPE draws 12.0 / 5.0 new frames a second on A
and 10.7 / 5.3 on B (capped; the bar is 9 and 4). The audio interrupt is mostly assembly and stock's code, so the flag
moves it by under 1 us.
What the flag costs is in the UI's C: four held trigs on the TRIG page with 30 turns (the scenario of `skips
costlooks`, core's lock and look code) take 10.5 M cycles more than on stock, against 9.0 M on trim build 11 and 8.2 M on trim build 9
(the delay's site out adds 0.8 M: the interrupt is longer on the idle base that scenario runs on).

### The OFF-sample rule at the top of the pitch range (2026-12-04)

The review asked whether a block can step over more of the OFF sample than its 248 frames (TUN near +24, an LFO on
the tune), so that stock's fetch would hold something the rule has not looked at. It cannot. The player's rate word
(a record's +12; 4.28 of the resampler's 64 steps a block, 0x08000000 the sample's own pitch, 32 frames a block)
stays within 0x02000000 .. 0x1fffffff whatever is asked of it: TUN at +24 alone gives 0x1fffffff, and LFO 1 on the
sample's tune (destination 17) at full depth only moves it down from there, to 0x02000000, and back. So a block
steps over under 128 frames, about half the sample, and the fetch is the OFF sample's zeros (in the test's project
the memory behind it is zero as well, for 64 KB and more). `us smpoff`'s `tunlfo` case holds it: the rate reaches
both ends and never leaves them, the records, S and the mixer's ring are the same with the skip on and off, and so
are all 16 words of every codec frame over 2 s. It passed as built: a guard, not a fix; patch 9 is unchanged.

In the same round: one compiler for the mods' flag probe and compile (`M68K_GCC`), `costsites` / `delaytail` with all
of stock's bytes at the delay's and the reverb's sites, the registry's entry for the render's exit marked as a
reservation (not installed with no-idle-sites.patch), the guard and cflags unit tests in CI, and `CFLAGS.txt` in the
core source archive. No code of the core or of a mod changed: the same core (94246156...) and the same `.syx`.

## 21. no-idle-sites.patch split into three files (2026-12-04)

Section 20's `core-ar2-0.23-no-idle-sites.patch` took four sites out with one file, and the build's guard is keyed on
the file: whoever needs one site back had to drop all four. It is now three files, applied in this order (each is made
against the one before; sections 19 and 20 name the old file where they tell the history):

| file | leaves out | guard (`tools/build.py` `CORE_TRIM_GUARDS`) | who drops it |
|---|---|---|---|
| `core-ar2-0.23-no-fx-sites.patch` | the delay's site 0x4010e7c4, the reverb's site 0x4010e81e | a mod using `core_delay_clear_want`, `core_fx_skips` or `core_reverb_clear_want` | nobody planned (an FX offload skips the whole FX stage at its callers) |
| `core-ar2-0.23-no-intake-site.patch` | the sample intake's site 0x40121134 | a subscriber to `ev_sample_intake` | the sample offload's per-trig decision |
| `core-ar2-0.23-no-render-out.patch` | the render's exit site 0x401216c2; `core_block` counted in `core_render_in` | a subscriber to `ev_render_out` | nobody planned: the built-in load meter does not use it (0026 design.md "lm"), since the site costs time in every block whether or not a handler is subscribed |

The proof that the split changes nothing: the patched core source is the same tree, so the core builds to the same
bytes (core_sha256 94246156..., unchanged in re/os/1.74.toml), the lockfile is byte-identical and the `.syx` is the one built before the split
(a242bf72...). `tools/test_core_trim_guard.py` has the per-file cases (a subscriber to one event is refused by that
event's file alone, and passes with only that file dropped).

Each file can be dropped alone (as first split, no-intake-site's mod.json hunk had the
FX sites' lines as context, so it failed without no-fx-sites). Its hunk now has one line of context on each side,
neither of them an FX site's, so it applies with or without no-fx-sites; no-fx-sites' own context holds the intake's
line, which is there whether no-intake-site comes after it or not. `test_each_split_file_can_be_dropped_alone` applies
the 1.74 core_patches as build.py does (`patch -N -F0`, a dry run first) to core-ar2 at core_rev with each of the three
left out in turn (needs ELEK_DIR at a checkout that has core_rev). The patched tree with all three is unchanged: the
core still builds to 94246156... (the meter build).

## 22. Half-rate redraw when the UI is behind: measured, not built (2026-12-04)

The idea: when the UI task falls behind, draw the screen at half rate until it has caught up, and never drop an
input. The case: 4 trigs held in GRID REC on the TRIG page while a busy project plays and a knob turns (tools/emu/
skips_emu.py `heldbusy`, the timing emulator, projects A and B of `busylevel`). What that case does on this build:

| project, playing | UI ticks a second | frames drawn (stock's drawAll) | encoder events taken | STOP after the 30 turns |
|---|---|---|---|---|
| A, no trig held | 20.0 | 10.4 | 9.2 | |
| A, 4 held | 11.3 | 5.4 | 5.4 | 1417 ms late |
| B, no trig held | 20.0 | 12.1 | 9.2 | |
| B, 4 held | 11.3 | 5.4 | 5.4 | 1508 ms late |

Stock, measured by call boundaries only (the UI loop's frame routine 0x400a2b16 with its tick call 0x400a2c5a and
draw call 0x400a2cc2, core-ar2's two sites; no stock routine read): it draws on every other tick, and takes about one
encoder event a drawn frame, with or without load. With the 4 trigs held the CPU is saturated (99.7 %), a pass of
the loop takes 88 ms instead of 50, and the 30 turns (20 a second) queue up in front of STOP.

Where a pass's 88 ms go (wall time, project A, 4 held): the tick 3 ms, drawAll 28 ms on every other pass (14 ms a
pass), core's ev_draw handlers 0.2 ms; **72 ms are outside the frame routine**, in the UI task's message loop and
in the tasks and the audio interrupt that run before it gets the CPU again. The redraw is 15 % of the loop's time.

Tried, as a core patch on `core_draw` (a byte a mod sets; kept as a draft outside the repo, not in the build):

| | drawAll a second | UI ticks | encoder events | STOP |
|---|---|---|---|---|
| as built | 5.4 | 11.3 | 5.4 | 1405 ms |
| every other draw call left out | 5.0 | 11.3 | | 1367 ms |
| three of four draw calls left out | 2.9 | 12.1 | 6.3 | 1159 ms |

- Leaving out every other call changes nothing: stock asks again on the next tick until a frame has been drawn (the
  draw call's rate goes from 5.4 to 9.6 a second, drawAll's stays).
- Drawing one frame in four (under 3 frames a second on the screen) brings STOP from 1.4 s to 1.2 s. A true half
  rate would give about half of that.

**Decided in the round: not built.** A screen at half its rate (or a quarter) for a STOP that is still over a
second late is a visible loss for no usable gain, and it would be one more patch in the core. The lever is the
load itself: with the CPU under about 96 % the loop keeps its 20 ticks and STOP is immediate (`heldtrig`, the base
project). What takes load off the audio interrupt (the offload, the instruction cache lock) therefore fixes this
case; the built-in load meter (0026 design.md "lm") shows on the unit how close a project is. `heldbusy` stays as a
named test with bars at today's figures, so the case is measured again after each of those steps.

## 23. The parameter gates (2026-12-05)

Every audio block stock rebuilds the sound parameters of all 13 tracks (the pass 0x40120cfa..0x40121014 on 1.74),
whether anything moved or not: 56.3 us and 11,351 instructions a block on the busy projects, stopped or playing.
Three parts of it change nothing while a handful of words they read are 0. A core patch,
`core-patches/core-ar2-0.23-param-gates.patch` (a new file, param.s, and three core sites), tests those words every
block before the part runs, and runs the part as stock in the same block when one is not 0. Nothing is kept between
blocks.

| gate | site (1.74) | stock there | the part | runs while |
|---|---|---|---|---|
| C | 0x40120e56 | `lea 0x8000f7a8,%a0` | 0x40120e56..0x40120e9e | one of the 13 longs at 0x8000e438 is not 0 (a slide) |
| G | 0x40120fc0 | `tst.l 0x8000ed74` | 0x40120fc0..0x40121014 | one of the 12 macro words at 0x8000f774, or one of C's longs, is not 0, or one of the 48 performance routes' destination words has bit 15 set |
| R | 0x4011de2a | `lea -16(%sp),%sp; moveq #4,%d0` | the routine 0x4011de2a..0x4011de7c, 26 calls a block | its source (4(%sp)) and one of its four amounts are not 0, or one of C's longs is, or one of its four destination words has bit 15 set |

- C, left out, rejoins at 0x40120e9e with the registers stock's part leaves there (%d0 the long at 0x80006354, %d1,
  %d2, %d7 0, %d3 0x80000000, %a0 0x8000fbec, %a1 0x80006358, %a5 0x8000e46c). G, left out, lands where stock's own
  skip lands (0x40121014), with those registers stock's G leaves there that are the same in every run (%d0 0, %a0
  and %a5 0x8000f774, %a1 0x8000ec7c, %a4 0x8000ecac), or as it found them when 0x8000ed74 is set (stock's own skip).
  %d1, %d2 and %d3 hold G's last values (they follow the data: %d2 is the last route's index, which the first rules
  set to 0x19, project B's) and stay as found: scrambled at G's end, the interrupt's end (its rte, where it restores
  every register) and all SRAM are stock's.
- The destination range: G and R add with saturation, and stock's G or R, adding 0, still puts a
  destination word with bit 15 set back to 0 or 0x7fff (measured: random words poked before them, `paramrange`; words
  0..0x7fff are left alone). The first rules skipped them then, and changed the sound wherever such a word reached
  them. G now also runs while one of the 48 performance routes' destinations (eff[g], g the low word of each {amount,
  g} long at 0x8000ebbc) has bit 15 set, R while one of its four routes' has. The words are tested when G or R would
  run, so whoever wrote them in the block (a scene lock, control in, an LFO, 0026's stage) is covered. R, left out, returns 0 in %d0. In the stock image the pointer at 0x40120f5c (E's 26 calls)
  is its only reference; the Sidecar's 0026 calls it too, from its stage around the LFO call (pm: the host's
  VELOCITY MOD / AFTERTOUCH offsets, rui.c), where the gate applies the same rule (tested: `pm_emu.py vm`, the gate on
  against off).
- The skips count through %a0 (scratch there; G saves and restores it): `addq` to an address register and `move` leave
  X alone, so a skip passes the X flag on as it found it, as stock's own skip of G does.
- No branch goes into any site's six bytes. The sites are not in the registry (decided in the round): elekloader
  refuses two mods that patch the same bytes ("no overlaps"), so a clash fails the build.
- `core_param_skip_want` (core's .data, 1 at boot) is the tests' switch: 0 makes each site stock's instruction and a
  jump back. `core_param_[cgr]_skips` count the parts left out. Dropping the patch file (its line in re/os/1.74.toml
  core_patches) puts stock's pass back; `tools/test_core_trim_guard.py` builds the core without it.
- The rules were measured, not read from stock's code: a write watch over every write of each part, in blocks the gate
  would leave out, on real playing and fuzzed inputs (a tracing emulator build, kept outside the repo), and the pass
  compared word for word with the gates on and off (`paramexact`). The first build had G and R without C's
  longs: random words where C's longs are built from (0x80005e10..0x80005ea8) made the pass's SRAM differ in C's
  output (0x8000f7e4..0x8000fb80, 18 words) with G or R left out, and none with both forced to run. G and R now also
  run while C runs: the pass 39.6 us a block instead of 36.2. The destination range checks cost 6.7 us more: 46.3 us
  and 6,946 instructions a block (stock's pass 56.3 us and 11,351).

Tests (tools/emu/skips_emu.py): `paramcost` (named) the pass's us and instructions a block on projects A and B,
stopped and playing (bars PASS_US, PASS_INS); `paramexact` the pass on against off, block by block, through real key
events (a knob, a p-lock, CC bursts on 12 channels, PERF with a pad held and knobs turned, a kit reload, STOP, PLAY)
and pokes for what the emulator's keys do not reach (a slide's inputs, performance macros and routes, velocity and
aftertouch routes); the bites (C, G and R each always skipping) must be seen; the registers that live past G's end
(d2..d7, a2..a7) are compared there too; three transitions run pass by pass (two macros let go until the smoother
reaches 0, the route amounts set to 0 while the tracks keep their velocity, aftertouch back to 0). `paramrange`:
G and R add with saturation, so a destination word out of range before them would be clamped by stock's
G or R even with nothing to add; random 16-bit words (0x8000..0xffff too) in every effective word but the 12 macro
words, poked at C's end (before D, E, F and G), with the route inputs at rest, with source 0, with amounts 0, and with
stages D (scene locks) and F (control in) active: the pass's registers and SRAM the same with the gates on and off;
then, with every word in range, each destination alone out of range (all 48 of G's routes, R's four offsets), where
the gate that reads it must run, and three mutants of the checks poked into the code (G's loop one short, a wrong
index, R checking 3 of 4) that must each be caught; and a route with amount 0 and index 0xffff (no fault).
`null` adds the gates alone against all off.
