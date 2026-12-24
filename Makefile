# Analog Rytm MKII firmware mods.
PY := .venv/bin/python

.PHONY: all setup symbols layout build verify cavescan ghidra disasm clean port \
	comp-selftest comp-cal-gen comp-cal-check comp-cal-build cave-selftest release release-check overlaps

all: verify

# The container tool, pinned to the commit the build was verified against.
EFT_URL := https://github.com/mischa85/elektron-firmware-tool
EFT_REV := a5bce9a6af644386d900924082993a805e812874
# elekloader (GPL-2.0-or-later), executed only by builds with 0027-elekloader; tools/build.py
# checks this same commit (ELEK_REV). The core-ar2 the bundle links with is built here from the source at
# ELEK_CORE_REV (re/os/<os>.toml core_rev, with its version and the sha256 the build must reproduce) with our
# core_patches applied (re/os/<os>.toml; mods/0027-elekloader/core-patches/). mods/0027-elekloader/design.md.
ELEK_URL := https://github.com/elekloader/elekloader
ELEK_REV := a3b106ff71632d03489a42c839b0e8076c93c663
ELEK_SHORT := $(shell echo $(ELEK_REV) | cut -c1-7)
# the builder's checkout; ELEK_DIR=<path> in the environment (build.py and release_check.py read it too) for a
# checkout of ELEK_REV that is not the shared vendor/elekloader
# ELEK_DIR must be an absolute path without spaces (make -C changes the directory; the Makefile does not quote it).
# Never run `make setup` where vendor is a symlink to a shared checkout: it would check ELEK_REV out in that shared
# repository and break every worktree pinned to its HEAD. Give such a worktree its own checkout (ELEK_DIR).
ELEK_DIR ?= vendor/elekloader
# ELEK_CORE_ELEMOD=<file>: build.py links against that core elemod instead of building core 0.1 (TEST ONLY, the core-ar2 port:
# a core without the sites the bundle still overlaps, for the emulator; mods/0027-elekloader/design.md section 12).
# Never a release from it.
ifneq ($(ELEK_CORE_ELEMOD),)
ifneq ($(filter release release-check release-assets release-all,$(MAKECMDGOALS)),)
$(error ELEK_CORE_ELEMOD is set: a build on a test-only core is never released; unset it)
endif
endif

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt
	test -d vendor/elektron-firmware-tool/.git || git clone $(EFT_URL) vendor/elektron-firmware-tool
	git -C vendor/elektron-firmware-tool checkout --quiet $(EFT_REV)
	$(MAKE) -C vendor/elektron-firmware-tool
	test -e $(ELEK_DIR)/.git || git clone $(ELEK_URL) $(ELEK_DIR)
	git -C $(ELEK_DIR) checkout --quiet $(ELEK_REV)

symbols:
	$(PY) tools/symbols.py

# The OS: 1.74 only (the core-ar2 port: core-ar2 0.21 has no 1.73 port, and the Sidecar ships for 1.74 from 0.5.0 on). The sources
# still hold 1.73's addresses (re/symbols.toml [meta] target, the "tree's own" OS) and re/os/1.74.toml translates them:
# `make release` / `release-check` / `build` / `verify` write the port's tree (tools/ostarget.py port, build/os/1.74)
# and run there; the release lands in build/release/<VERSION>-os1.74/ here. Nothing builds a 1.73 image any more.
TREE_OS := $(shell sed -n 's/^target *= *"OS\(.*\)"/\1/p' re/symbols.toml | head -1)
OS ?= 1.74
ifeq ($(OS),1.73)
$(error OS 1.73 is no longer built: use OS=1.74 (the default). The sources keep 1.73's addresses; re/os/1.74.toml maps them)
endif
osfact = $(shell $(PY) tools/ostarget.py info $(1))

# The release for the elekloader web page (docs/ELEKLOADER.md): the Sidecar set as ONE elemod,
# rytm-sidecar-$(VERSION).elemod (on 1.74 rytm-sidecar-$(VERSION)-os1.74.elemod), with the core-ar2 it was linked with beside it (built here from the pinned source), in
# build/release/$(VERSION)/ (1.74: build/release/$(VERSION)-os1.74/). The set and its params are the rui1051 image's
# (the one on the user's unit). VERSION is the one place the release version is set (build.py reads it too).
VERSION := $(shell cat VERSION)
REL_TAG := rel$(subst .,-,$(VERSION))
# the rui1051 set without 0028-elek-hello (a test counter; nothing needs it). 0031-remote-keys (REMOTE KEYS) is not in
# production builds (a dev / test feature: RUI_DEV=1 tools/build_rui.sh TAG adds it); tools/release_check.py refuses a
# release that carries it
RELEASE_MODS := 0014-hidden-machines 0021-ext 0022-looper 0023-teensy-drive 0025-sendfx-report \
	0026-remote-ui 0027-elekloader 0029-sendfx-ui 0030-fx-in 0032-din-tx
RELEASE_ARGS := --param 0014-hidden-machines:variants=0 --param 0014-hidden-machines:funcgen=0 \
	--param 0014-hidden-machines:test=0 --param slots=1 --param 0022-looper:keys=0 \
	--param 0022-looper:sfx=1 --param 0022-looper:rui=1 --param 0022-looper:fxin=1 \
	--area-elek 0021-ext --area-elek 0022-looper --area-elek 0025-sendfx-report

.PHONY: port release-all release-assets
ifneq ($(OS),$(TREE_OS))
# ---- another OS: the port's tree, and the same targets run there
PORT := build/os/$(OS)
PORT_REL := build/release/$(VERSION)-os$(OS)

port:
	$(PY) tools/ostarget.py port $(OS)

build verify: port
	$(MAKE) -C $(PORT) $@ $(if $(TAG),TAG=$(TAG),)

overlaps: port
	$(MAKE) -C $(PORT) overlaps

release: port
	$(MAKE) -C $(PORT) release
	rm -rf $(PORT_REL) && mkdir -p build/release && cp -R $(PORT)/build/release/$(VERSION) $(PORT_REL)
	cp $(PORT)/build/Analog-Rytm_MKII_OS$(OS)_$(REL_TAG).syx build/
	@echo "OS $(OS) release: $(PORT_REL)"

release-check:
	$(MAKE) -C $(PORT) release-check

else
# ---- the tree's own OS
REL := build/release/$(VERSION)
CORE_REV := $(call osfact,core_rev)
CORE_SHORT := $(shell echo $(CORE_REV) | cut -c1-7)
BUNDLE_SUFFIX := $(call osfact,bundle_suffix)

release: symbols layout
	$(PY) tools/comp/calib_tables.py --check
	$(PY) tools/build.py --tag $(REL_TAG) --elek-bundle --mods $(RELEASE_MODS) $(RELEASE_ARGS)
	$(PY) tools/verify.py --tag $(REL_TAG)
	rm -rf $(REL) && mkdir -p $(REL)
	cp build/elek/$(REL_TAG)/core/core-*.elemod $(REL)/
	cp build/elek/$(REL_TAG)/mods/rytm-sidecar/out/rytm-sidecar-$(VERSION).elemod \
		$(REL)/rytm-sidecar-$(VERSION)$(BUNDLE_SUFFIX).elemod
	cp LICENSE NOTICE $(REL)/
	# the storage lockfile the bundle was linked with: a link of the two elemods with it gives this build's layout
	cp registry/analog-rytm-mk2.lock.json $(REL)/
	# GPL-2.0 section 3: the corresponding source of the core elemod (and the builder) beside it. The core's is the
	# tree build.py built it from: CORE_REV with our core_patches applied (the patch files in SIDECAR-PATCHES/)
	cp build/elek/$(REL_TAG)/elekloader-$(CORE_SHORT)-core-ar2-src.tar.gz $(REL)/
	git -C $(ELEK_DIR) archive --format=tar.gz --prefix=elekloader-$(ELEK_SHORT)/ \
		$(ELEK_REV) > $(REL)/elekloader-$(ELEK_SHORT)-src.tar.gz
	{ echo "release $(VERSION) for OS $(TREE_OS), built from sidecar-mods $$(git rev-parse HEAD)$$([ -z "$$(git status --porcelain)" ] || echo ' (uncommitted changes)')"; \
	  echo "elekloader $$(git -C $(ELEK_DIR) rev-parse HEAD) (builder), core-ar2 from $(CORE_REV)"; \
	  echo "core-ar2 patches (applied in this order; the core source archive has them in SIDECAR-PATCHES/): $(call osfact,core_patches)"; \
	  echo "core-ar2 $(call osfact,core_version) sha256 $(call osfact,core_sha256) (the same source, builder and toolchain rebuild it byte for byte)"; \
	  m68k-elf-gcc --version | head -1; echo "core C flags: elekloader's sdk/build.py at the builder commit (-fno-fold-mem-offsets where the compiler has it), and the cflags in the core source archive's mods/core-ar2/mod.json (tools/build.py: -fno-late-combine-instructions where the compiler has it)"; \
	  m68k-elf-gcc -v 2>&1 | grep '^Configured with' | cut -c1-400; \
	  m68k-elf-as --version | head -1; m68k-elf-ld --version | head -1; m68k-elf-objcopy --version | head -1; \
	  $(PY) --version; uname -sm; } > $(REL)/TOOLCHAIN.txt
	cd $(REL) && { command -v sha256sum > /dev/null && SUM="sha256sum" || SUM="shasum -a 256"; \
		$$SUM *.elemod *.tar.gz *.lock.json LICENSE NOTICE TOOLCHAIN.txt > SHA256SUMS; } && cat SHA256SUMS

# Where the built bundle's sites overlap the pinned core-ar2's, by mod (tools/overlaps.py; after `make release`). Each port step
# onto core's routes lowers the count; --expect N gates it, --staged names the mods already clear.
overlaps:
	$(PY) tools/overlaps.py --tag $(REL_TAG) $(if $(EXPECT),--expect $(EXPECT),) $(if $(LIST),--list,)

# Only the published files + the stock .syx, through upstream's command line and the web
# page's code path: MAIN OS must be the release build's, sections 1/2/5/8 stock.
release-check:
	$(PY) tools/release_check.py --dir $(REL) --expect build/mainos_$(REL_TAG).bin \
		--expect-syx build/Analog-Rytm_MKII_OS$(TREE_OS)_$(REL_TAG).syx --doc docs/ELEKLOADER.md
endif

# The release, built and checked (OS 1.74 only).
release-all:
	$(MAKE) release release-check OS=1.74

# The GitHub release's one asset folder, build/release/$(VERSION)-assets/, from the folders `make release` (1.73, the
# tree's own) and `make release OS=1.74` write. RELEASE_OSES names the OSes the release builds: 1.74 (the default;
# 0.5.x ships no 1.73 build) gives that folder's files with one TOOLCHAIN.txt and one SHA256SUMS; "1.73 1.74" (0.4.x:
# `make release-all` first) all of the 1.73 folder, the 1.74 folder's own files, its TOOLCHAIN.txt as
# TOOLCHAIN-os1.74.txt, one SHA256SUMS over the lot. It refuses while an UNRELEASED mark is left in the tree, when a
# shared file (LICENSE, NOTICE, the builder's archive) differs between two folders, or when a folder does not match
# its own SHA256SUMS.
RELEASE_OSES ?= 1.74
osdir = build/release/$(VERSION)$(if $(filter $(1),$(TREE_OS)),,-os$(1))
release-assets:
	python3 tools/check_unreleased.py
ifeq ($(words $(RELEASE_OSES)),1)
	python3 tools/combine_release.py $(call osdir,$(RELEASE_OSES)) build/release/$(VERSION)-assets \
		--os-a $(RELEASE_OSES)
else ifeq ($(words $(RELEASE_OSES)),2)
	python3 tools/combine_release.py $(call osdir,$(word 1,$(RELEASE_OSES))) $(call osdir,$(word 2,$(RELEASE_OSES))) \
		build/release/$(VERSION)-assets --os-a $(word 1,$(RELEASE_OSES)) --os-b $(word 2,$(RELEASE_OSES))
else
	$(error RELEASE_OSES names one or two OSes, not $(words $(RELEASE_OSES)))
endif

layout:
	$(PY) tools/layout.py

# Mod 0006's calib.inc must be what its calibration.toml gives before anything
# is assembled from it.
ifeq ($(OS),$(TREE_OS))
build: symbols layout
	$(PY) tools/comp/calib_tables.py --check
	$(PY) tools/build.py

verify: build
	$(PY) tools/verify.py $(if $(TAG),--tag $(TAG),)
endif

# Candidate code caves in the stock image. The cave pool in
# registry/allocations.toml comes from this scan, not from anyone else's survey.
cavescan: build
	$(PY) tools/cavescan.py

ghidra:
	./re/ghidra/import.sh

# Whole-image disassembly with ColdFire EMAC decoding. objdump takes the ISA
# from the ELF header, so a raw binary is read as plain m68k and every EMAC
# opcode - mac, msac and the movclr that reads an accumulator and clears it -
# comes out as ".short". The .archtag section holds one EMAC instruction purely
# so the assembler stamps the ISA; .text carries the image at its own addresses.
MAINOS_BASE := 0x40000400
disasm: build
	printf '\t.section .archtag,"a"\n\tmovclr.l %%acc0,%%d0\n\t.text\n\t.incbin "build/stock_mainos.bin"\n' \
		> build/mainos_wrap.s
	m68k-elf-as -mcpu=5475 build/mainos_wrap.s -o build/mainos_wrap.o
	m68k-elf-objdump -d -j .text --adjust-vma=$(MAINOS_BASE) build/mainos_wrap.o \
		| sed 's/^ *//' > build/mainos_emac.dis

# Regression tests for the cave analysis. Needs `make build` for the image and
# `make disasm` for the dead-code pass; the tests that need either skip without it.
cave-selftest:
	$(PY) tools/test_cavescan.py

# Mod 0006's calibration (re/subsystems/compressor-calibration.md). Every
# calibrated value lives in mods/0006-comp-preview/calibration.toml; the fits
# run from tools/comp/calibrate.py on a calibration's recordings.
# comp-selftest: host checks of the calibration frames' decoding, and of a
# run's preflight, verification and report on synthetic captures.
# comp-cal-gen: write calib.inc from calibration.toml.
# comp-cal-check: calib.inc is current.
comp-selftest:
	$(PY) tools/comp/calframes_selftest.py
	$(PY) tools/comp/verify_selftest.py > /dev/null && echo "verify: PASS"
	$(PY) tools/comp/preflight_selftest.py

comp-cal-gen:
	$(PY) tools/comp/calib_tables.py

comp-cal-check:
	$(PY) tools/comp/calib_tables.py --check

# The calibration image: 0006 alone, cal = 1. Flash
# build/Analog-Rytm_MKII_OS1.73_cal.syx, then calibrate.py.
comp-cal-build: symbols layout
	$(PY) tools/comp/calib_tables.py --check
	$(PY) tools/build.py --tag cal --mods 0006-comp-preview --param 0006-comp-preview:cal=1
	$(PY) tools/verify.py --tag cal

# Everything under build/ is regenerated from the image except build/comp, a
# calibration's recordings off the hardware, and build/comp_rig.json, the rig's
# ports and the calibration project's roles.
clean:
	find build -mindepth 1 -maxdepth 1 ! -name comp ! -name comp_rig.json -exec rm -rf {} +
