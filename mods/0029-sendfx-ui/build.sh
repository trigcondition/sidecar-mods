#!/bin/bash
# Regenerate stub.s from sfu.c (needs m68k-elf-gcc), as 0025 does. The stub's sections become
# elekloader's .run (build.py elek_source): this mod lives in the 128 KB DDR area only.
set -e
cd "$(dirname "$0")"
# the flags that turn off a pass with known wrong code on m68k, where the compiler has them (fold-mem-offsets,
# late-combine-instructions): tools/m68k_probed_cflags.sh
export M68K_GCC="${M68K_GCC:-m68k-elf-gcc}"   # one compiler for the probe and the compile
PROBED=$(../../tools/m68k_probed_cflags.sh)
# core-ar2's SDK headers (struct core_page, struct core_view_page, CORE_VIEW_*): the pinned elekloader (ELEK_DIR, as build.py), else vendor/
ELEK="${ELEK_DIR:-../../vendor/elekloader}"
SDK="$ELEK/elekloader/sdk/include"
[ -f "$SDK/analog-rytm-mk2/pages.h" ] || { echo "no $SDK/analog-rytm-mk2/pages.h: set ELEK_DIR to the pinned elekloader"; exit 1; }
# the headers must be the pinned elekloader's (tools/build.py ELEK_REV): another rev could change a struct's layout silently
PIN=$(sed -n 's/^ELEK_REV = "\([0-9a-f]*\)".*/\1/p' ../../tools/build.py)
REV=$(git -C "$ELEK" rev-parse HEAD 2>/dev/null || true)
[ -n "$PIN" ] && [ "$REV" = "$PIN" ] || { echo "$ELEK is at ${REV:-no git rev}, not the pinned elekloader $PIN (tools/build.py ELEK_REV): set ELEK_DIR"; exit 1; }
"$M68K_GCC" -I "$SDK" -mcpu=5475 -msoft-float -Os -ffreestanding -fno-builtin -fomit-frame-pointer $PROBED -fno-tree-loop-distribute-patterns -S sfu.c -o sfu.s.tmp
{
  echo "| Mod 0029 - Sidecar send FX pages: AMPLITUDE 2 (SEND FX 1/2) and the SEND FX 1/2 pages behind DELAY/REVERB."
  echo "| GENERATED from sfu.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os); edit sfu.c."
  grep -v '^\s*\.section\s\+\.note' sfu.s.tmp | sed -e 's/\.section\t\.text,"a"/.text/' -e 's/^\t\.section\t\.rodata[^\t]*\t*.*/\t.text/' -e 's/^\t\.data$/\t.text/'
} > stub.s
rm sfu.s.tmp
