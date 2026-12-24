| 0027-elekloader: the core's exact skips on at boot (design.md, "The core's exact skips on at boot").
| Assembled by elekloader's SDK, linked into its area with the bundle: no fixed address, no OS address.
|
| core-ar2 (0.16 and later) has three idle skips that leave out work whose result is known, so the
| output stays stock's, bit for bit: the sample layer's skip (sample.s, a slot that plays nothing and
| has a zero filter history), the UI's cast memo (cast.s, stock's __dynamic_cast answers kept by
| vtable pointer and types) and the FX send trim (fx.s, slots that send nothing; core_fx_skip_want is
| also the byte of core's delay skip, fx.c, but that skip's site is not installed since the core
| trim's fix round: design.md 20). Each is off at boot until a mod sets its byte; ours sets them
| here, once, from core's .boot (std_boot: the mods' RAM in place, their .bss clear, before the OS
| starts its tasks and audio). Each byte is read at every use and no one else writes them, so a test
| may poke one back to 0.
|
| Left off on purpose (they change the sound): core_voice_skip_want (a skipped slot's next note
| starts from the boot's digital state; and since the core trim its site is not installed, so
| setting it would do nothing: design.md 19, and tools/build.py refuses a mod that uses it),
| core_reverb_clear_want and core_delay_clear_want (a cleared tail starts from silence; and since
| the core trim's round 2 neither the reverb's site nor the delay's is installed, so both would do
| nothing: design.md 20, and tools/build.py refuses a mod that uses one). Holds (core_*_skip_hold)
| are not touched.

        .section .run, "ax"
        .globl  ek_skips_boot
        .align  2

| std_boot handler: void f(void), C convention (d0-d1/a0-a1 free). Runs once.
ek_skips_boot:
        moveq   #1,%d0
        move.b  %d0,core_sample_skip_want
        move.b  %d0,core_ui_skip_want
        move.b  %d0,core_fx_skip_want
        rts
