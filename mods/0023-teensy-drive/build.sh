#!/bin/bash
# Regenerate stub.s from teensy_drive.c (needs m68k-elf-gcc), as 0021-ext does.
# Compiled twice: TD_SLOTS=1 (the 12 B mailbox with td_pool_tab for 0021's user slots) and 0
# (the 8 B mailbox, no td_pool_tab); the build's param slots (--defsym P_SLOTS) picks one.
set -e
cd "$(dirname "$0")"
# the flags that turn off a pass with known wrong code on m68k, where the compiler has them (fold-mem-offsets,
# late-combine-instructions): tools/m68k_probed_cflags.sh
export M68K_GCC="${M68K_GCC:-m68k-elf-gcc}"   # one compiler for the probe and the compile
PROBED=$(../../tools/m68k_probed_cflags.sh)
# core-ar2's SDK headers (struct core_drive_folder, core_drive_refill): the pinned elekloader (ELEK_DIR, as build.py), else vendor/
SDK="${ELEK_DIR:-../../vendor/elekloader}/elekloader/sdk/include"
[ -f "$SDK/analog-rytm-mk2/drive.h" ] || { echo "no $SDK/analog-rytm-mk2/drive.h: set ELEK_DIR to the pinned elekloader"; exit 1; }
for v in 1 0; do
  "$M68K_GCC" -I "$SDK" -mcpu=5475 -msoft-float -Os -ffreestanding -fno-builtin -fomit-frame-pointer $PROBED -fno-tree-switch-conversion -DTD_SLOTS=$v -S teensy_drive.c -o td$v.s.tmp
done
{
  echo "| Mod 0023 - the Sidecar's SD card as a folder SIDECAR in the file browser (core-ar2's mod folders)."
  echo "| GENERATED from teensy_drive.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os, TD_SLOTS=1 and 0); edit teensy_drive.c."
  echo "	.ifne P_SLOTS"
  grep -v '^\s*\.section\s\+\.note' td1.s.tmp | sed -e 's/\.section\t\.text,"a"/.text/' -e 's/^\t\.section\t\.rodata[^\t]*\t*.*/\t.text/' -e 's/^\t\.data$/\t.text/'
  echo "	.else"
  grep -v '^\s*\.section\s\+\.note' td0.s.tmp | sed -e 's/\.section\t\.text,"a"/.text/' -e 's/^\t\.section\t\.rodata[^\t]*\t*.*/\t.text/' -e 's/^\t\.data$/\t.text/'
  echo "	.endif"
} > stub.s
rm td1.s.tmp td0.s.tmp
