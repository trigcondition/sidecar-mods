| Mod 0032 - DIN MIDI out: the real-time byte at a DMA transfer's end (design.md).
        .include "symbols.inc"

        .text
        .globl  din_race, din_save
| Detour from 0x400017fa in the UART interrupt (0x4000175e; SR 0x2700, d0 / d1 / a0 saved by it, d0 / d1 free here): the
| real-time bytes are out, the saved state is 1 (a transfer runs) and the channel's DONE bit is set. That is either
| - the next transfer, set up by the DMA interrupt but without a byte gone yet (DONE stays from the one before): its source
|   address is still the ring's done mark, where it was set up, and the tail is past it. Its request was taken off for the
|   real-time byte: set it again, by stock's own exit for a transfer in progress; or
| - the running transfer, finished, its DMA interrupt not served yet: the source address is at the tail. Book it here as that
|   interrupt does (done := tail) and take the interrupt's request away, then stock's own code: the pending bytes, or state 0.
| An address that is neither takes the second way, stock's. So does a transfer of the whole ring (4096 bytes: tail = done, the
| address the same before and after it): a request set on a finished channel would send all of it twice.
        .align  2
din_race:
        move.l  din_tx_saddr, %d0
        sub.l   din_tx_base, %d0
        move.l  din_tx_done, %d1
        cmp.l   %d1, %d0
        bne.s   2f
        cmp.l   din_tx_tail, %d1
        bne.s   1f
2:      move.l  din_tx_tail, %d0
        move.l  %d0, din_tx_done
        moveq   #37, %d0
        move.b  %d0, edma_cint
        move.l  din_tx_pending, %d0             | displaced: its flags are the ble's at 0x40001800
        jmp     0x40001800
1:      jmp     0x400018c0

| Detour from 0x40001f96 in the one-byte writer (0x40001f1e; SR 0x2700, d2 / d3 saved by it): the byte is queued behind a
| transfer or a byte in the UART, a0 = the state's address, d0 = 2, the state stock sets next. Stock saves the state it finds;
| when that is 2 already, an earlier byte saved the one to go back to and it must stay.
        .align  2
din_save:
        cmp.l   (%a0), %d0
        beq.s   1f
        move.l  (%a0), din_tx_saved             | displaced; no flag of it is read
1:      jmp     0x40001f9c
