#!/bin/bash
# Regenerate stub.s from dmach.c (needs m68k-elf-gcc). The build assembles stub.s
# like any other mod's; this is the only step that needs a C compiler.
set -e
cd "$(dirname "$0")"
# the flags that turn off a pass with known wrong code on m68k, where the compiler has them (fold-mem-offsets,
# late-combine-instructions): tools/m68k_probed_cflags.sh
export M68K_GCC="${M68K_GCC:-m68k-elf-gcc}"   # one compiler for the probe and the compile
PROBED=$(../../tools/m68k_probed_cflags.sh)
python3 gen_tables.py
"$M68K_GCC" -mcpu=5475 -msoft-float -Os -ffreestanding -fno-builtin -fomit-frame-pointer $PROBED -S dmach.c -o dmach.s.tmp
{
  echo "| Mod 0020 - digital machines on the digital layer (machines 35, 38, 39, 41, 42)."
  echo "| GENERATED from dmach.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os); edit dmach.c."
  echo "| The FM core follows Mutable Instruments Braids (MIT, (c) 2012 Emilie Gillet)."
  grep -v '^\s*\.section\s\+\.note' dmach.s.tmp | sed 's/\.section\t\.text,"a"/.text/'
} > stub.s
rm dmach.s.tmp
