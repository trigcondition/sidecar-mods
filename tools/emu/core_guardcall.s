| sfu_emu.py "coreguard" (its warm part): core_page_info_guard called from the UI task once page_info's code is in the
| instruction cache, so a site write that leaves a stale cache line is seen (DTEMU_CACHE). The run pokes a `jmp stub`
| over sfu_tick's first word; each tick counts at RES and returns to the dispatcher without the real tick; tick AT
| asks page_info for page 4 (its code into the instruction cache), calls the guard and asks page_info for page 4 again
| at once: RES + 4 the answer before, RES + 8 after (core's entry once the jmp is fetched).
| Assembled by the test: m68k-elf-as -mcpu=5475 --defsym GUARD=.. PI=.. RES=.. AT=..
        .text
        .globl  stub
stub:
        lea     -16(%sp),%sp
        movem.l %d0-%d1/%a0-%a1,(%sp)
        move.l  RES,%d0
        addq.l  #1,%d0
        move.l  %d0,RES
        cmpi.l  #AT,%d0
        bne.s   9f
        pea     4
        jsr     PI
        move.l  %d0,RES+4
        jsr     GUARD
        moveq   #4,%d0
        move.l  %d0,(%sp)
        jsr     PI
        move.l  %d0,RES+8
        addq.l  #4,%sp
9:      movem.l (%sp),%d0-%d1/%a0-%a1
        lea     16(%sp),%sp
        rts
