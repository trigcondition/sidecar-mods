#!/bin/bash
# tools/m68k_probed_cflags.sh - prints the compiler flags a mod's C is built with only when m68k-elf-gcc takes them
# (the mods' build.sh; elekloader's sdk/build.py probes the same way for the core, PROBED_CFLAGS). Both turn off an
# optimiser pass that can give wrong code on m68k / ColdFire:
#   -fno-fold-mem-offsets           GCC 14+: the pass can fold the add that sets an address register and miss the
#                                   destination of a memory-to-memory move through it (GCC PR 113357; core-ar2's
#                                   rows.c put() with GCC 16.2, mods/0029-sendfx-ui/design.md)
#   -fno-late-combine-instructions  GCC 15+: the pass can fold an address into a post-increment move (GCC PR 123853)
# A compiler without a pass rejects its option, so it is left out and that compiler's output stays what it was.
# The compiler asked is the one the build.sh compiles with: build.sh exports M68K_GCC (m68k-elf-gcc unless set) and
# uses it for both, so a probe of one compiler never decides the flags of another.
for f in -fno-fold-mem-offsets -fno-late-combine-instructions; do
  if echo 'int x;' | "${M68K_GCC:-m68k-elf-gcc}" "$f" -Werror -S -x c -o /dev/null - 2>/dev/null; then
    printf '%s ' "$f"
  fi
done
echo
