#!/bin/bash
# Regenerate stub.s from ext.c (needs m68k-elf-gcc), as 0020-dmach does.
# Compiled twice: with EXT_SLOTS=1 (the user slots) and EXT_SLOTS=0 (the pre-slot image of
# c127fe8, byte for byte); the build's param slots (--defsym P_SLOTS) picks one with .if.
set -e
cd "$(dirname "$0")"
# the flags that turn off a pass with known wrong code on m68k, where the compiler has them (fold-mem-offsets,
# late-combine-instructions): tools/m68k_probed_cflags.sh
export M68K_GCC="${M68K_GCC:-m68k-elf-gcc}"   # one compiler for the probe and the compile
PROBED=$(../../tools/m68k_probed_cflags.sh)
# core-ar2's SDK headers (struct core_param, core_text): the pinned elekloader (ELEK_DIR, as build.py), else vendor/
SDK="${ELEK_DIR:-../../vendor/elekloader}/elekloader/sdk/include"
[ -f "$SDK/analog-rytm-mk2/pages.h" ] || { echo "no $SDK/analog-rytm-mk2/pages.h: set ELEK_DIR to the pinned elekloader"; exit 1; }
for v in 1 0; do
  "$M68K_GCC" -I "$SDK" -mcpu=5475 -msoft-float -Os -ffreestanding -fno-builtin -fomit-frame-pointer $PROBED -fno-tree-switch-conversion -DEXT_SLOTS=$v -S ext.c -o ext$v.s.tmp
done
{
  echo "| Mod 0021 - external voice machines (PLAITS, DAISYSP) reporting trigs and P1..P16 over USB."
  echo "| GENERATED from ext.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os, EXT_SLOTS=1 and 0); edit ext.c."
  echo "	.ifne P_SLOTS"
  grep -v '^\s*\.section\s\+\.note' ext1.s.tmp | sed 's/\.section\t\.text,"a"/.text/'
  echo "	.else"
  grep -v '^\s*\.section\s\+\.note' ext0.s.tmp | sed 's/\.section\t\.text,"a"/.text/'
  echo "	.endif"
} > stub.s
rm ext1.s.tmp ext0.s.tmp
