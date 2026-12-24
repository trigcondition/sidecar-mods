| sfu_emu.py "coreexact" / "coreguard": core-ar2's patched lookups against their unpatched forms, id by id, in the
| emulator. The run pokes a `jmp stub` over sfu_tick's first word, so the stub runs in the UI task at 0029's tick; it
| runs the comparison once (the flag at RES) and returns to the dispatcher without the real tick.
| Assembled by the test: m68k-elf-as -mcpu=5475 --defsym PI=.. PICORE=.. LGVT=.. LGFULL=.. SET=.. STEP=.. UR=..
| URCORE=.. RES=.. LO=.. HI=..
| For each id LO..HI (signed), six longs at RES + 16 + 24 (id - LO):
|   page_info(id) (the OS entry: stock's code, core's site on its id > 11 branch), core_page_info(id) (upstream's site),
|   the sound set's lock get through core_lock_get_vt (the patched entry) and core_lock_get_full (the C path) for
|   (SET, id, STEP), uirec(id) (the OS site, core_uirec_hook's fast path) and core_uirec(id).
| RES + 0: 1 once done; RES + 4: the number of ids.
        .text
        .globl  stub
stub:
        tst.l   RES
        bne.s   9f
        lea     -24(%sp),%sp
        movem.l %d0-%d2/%a0-%a2,(%sp)
        move.l  #LO,%d2
        lea     RES+16,%a2
1:      move.l  %d2,-(%sp)                      | each call gets its own arguments (a callee may write them)
        jsr     PI
        move.l  %d0,(%a2)+
        move.l  %d2,(%sp)
        jsr     PICORE
        move.l  %d0,(%a2)+
        addq.l  #4,%sp
        bsr.s   lg_args
        jsr     LGVT
        move.l  %d0,(%a2)+
        lea     12(%sp),%sp
        bsr.s   lg_args
        jsr     LGFULL
        move.l  %d0,(%a2)+
        lea     12(%sp),%sp
        move.l  %d2,-(%sp)
        jsr     UR
        move.l  %d0,(%a2)+
        move.l  %d2,(%sp)
        jsr     URCORE
        move.l  %d0,(%a2)+
        addq.l  #4,%sp
        addq.l  #1,%d2
        cmpi.l  #HI,%d2
        ble.s   1b
        move.l  #HI-LO+1,%d0
        move.l  %d0,RES+4
        moveq   #1,%d0
        move.l  %d0,RES
        movem.l (%sp),%d0-%d2/%a0-%a2
        lea     24(%sp),%sp
9:      rts

| lg_args: (SET, id = %d2, STEP) pushed below the caller's return address, which is popped back on top of them
lg_args:
        move.l  (%sp)+,%a0
        move.l  #STEP,-(%sp)
        move.l  %d2,-(%sp)
        move.l  #SET,-(%sp)
        jmp     (%a0)
