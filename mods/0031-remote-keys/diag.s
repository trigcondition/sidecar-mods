| SPDX-License-Identifier: GPL-2.0-or-later
| Mod 0031 - remote keys: the REMOTE KEYS row, the USB diagnostics channel (HELLO, STATS, PEEK) and the
| detours' off path, for the Analog Rytm MKII OS 1.74. Phase 2 (design.md section 9): no figures any more (no
| context-switch hook, no heap walk, no render timing); STATS answers its header alone (DEV BUILD, not valid).
|
| Ported from analoghealth's sysinfo.s (Iced-Cream/analoghealth 3f71979, GPL-2.0-or-later), itself
| irpina's digihealth sysinfo.s with the Rytm's addresses; see NOTICE. What differs from it (design.md,
| "Deviations"):
| - the addresses from re/symbols.toml (below): written as 1.73's, built as 1.74's in tools/ostarget.py's port;
| - REMOTE KEYS is ON at every power-on, as analoghealth's (rk_off is initialised data, 0): dev builds only;
| - no SYSTEM INFO row, no top-bar readout, and since Phase 2 no measurement at all (STATS: its header);
| - the SysEx site is a registry detour (jmp, re-emit, rejoin) in place of elekloader's jsr site, so the
|   stack offsets below are one return address shorter; the button and panel sites enter rk.c's off path;
| - PEEK only while REMOTE KEYS is ticked (HELLO and STATS always);
| - HELLO's name; key requests through rk.c's pad lease (rk_lease_receive).

| ---- the OS (re/symbols.toml; symbols.inc) -----------------------------------------------
| OS 1.74 only (2026-11-19): CAPABILITIES (rk.c RK_OS_MINOR) and HELLO name 1.74, so this refuses to
| assemble in the 1.73 tree. Build it in the port (tools/ostarget.py port 1.74, then RUI_DEV=1 tools/build_rui.sh
| there). The test: os_minor, the OS's minor version (73 or 74), which tools/symbols.py writes into os_minor.inc from
| re/symbols.toml [meta] target: the OS by name, not by an address that happens to differ (review L3).
        .include "os_minor.inc"
        .if os_minor - 74
        .error "0031-remote-keys is built for OS 1.74 only: build it in tools/ostarget.py's port (build/os/1.74)"
        .endif
        .equ KEY_CONTINUE,   button_driver + 8     | past the 8 B the detour displaced
        .equ KEY_STATE,      panel_key_state
        .equ UI_QUEUE,       ui_event_queue
        .equ KEY_CLOCK,      DTCN0
        .equ KEY_STACK,      76                    | button_driver's lea -76(%sp),%sp
        .equ KEY_TABLE,      panel_key_table_ptr
        .equ ENC_INPUT,      panel_encoder_input
        .equ PANEL_CONTINUE, panel_receiver + 8
        .equ PANEL_IDLE,     panel_rx_idle
        .equ PAD_THRESHOLD,  pad_threshold
        .equ RK_KEYS,        1
        .equ STR_CTOR,       std_string_ctor
        .equ INVALIDATE,     view_invalidate
        .equ BLIT,           bitmap_blit
        .equ CHECKBOXES,     settings_checkboxes
        .equ SYSEX_SEND,     sysex_send
        .equ DTCN0,          0xFC07000C            | DMA timer 0 counter, 132 MHz bus clock (core starts it)
        .equ SYSEX_A3,       sysex_router_hdr      | what the SysEx site's lea loads into a3

        | The STATS reply (tools/analogusb.py decode_stats): u16 layout, u16 flags, then 92 bytes of figures.
        | Phase 2: flags 0x10 (DEV BUILD) alone, not 1 (valid), and the figures all zero.
        .equ SNAP_LAYOUT, 1
        .equ SNAP_BYTES,  96

        .section .run, "ax"

| ev_settings handler: the REMOTE KEYS row. ON at power-on (rk_off is initialised data, 0, as analoghealth's:
| the build's choice for dev builds, 2026-11-19; access goes through the Sidecar's token-gated bridge); off,
| remote_keys.c refuses key commands and lets go of the keys it holds, and the detours take the off path
| (rk.c). Diagnostics answer either way.
        .globl  rk_settings
rk_settings:
        pea     row_keys
        move.l  8(%sp), -(%sp)          | the menu
        jsr     core_additem
        addq.l  #8, %sp
        rts

| label() -> std::string, returned through a0
rk_label:
        link    %a6, #-4
        move.l  %d2, -(%sp)
        pea     -1(%a6)
        pea     str_keys
        move.l  %a0, %d2
        move.l  %a0, -(%sp)
        jsr     STR_CTOR
        lea     12(%sp), %sp
        move.l  %d2, %d0
        move.l  -8(%a6), %d2
        unlk    %a6
        rts

| select(payload, item): toggle, then redraw the menu
rk_select:
        movea.l 4(%sp), %a0
        movea.l (%a0), %a0
        moveq   #0, %d0
        tst.b   rk_off
        seq     %d0
        andi.l  #1, %d0
        move.b  %d0, rk_off
        lea     0x38(%a0), %a0
        move.l  %a0, 4(%sp)
        jmp     INVALIDATE

rk_change:                              | change(payload, item, delta): RIGHT on, LEFT off
        movea.l 4(%sp), %a0
        movea.l (%a0), %a0
        move.l  12(%sp), %d0
        beq.s   1f
        sle     %d0
        andi.l  #1, %d0
        move.b  %d0, rk_off
        lea     0x38(%a0), %a0
        move.l  %a0, 4(%sp)
        jmp     INVALIDATE
1:      rts

| draw(payload, item, bmp, x, y): the checkbox
rk_draw:
        moveq   #0x1c, %d0
        tst.b   rk_off
        beq.s   1f
        moveq   #0, %d0
1:      add.l   CHECKBOXES, %d0
        move.l  12(%sp), %d1
        move.l  %d1, 4(%sp)
        move.l  %d0, 8(%sp)
        move.l  16(%sp), %d1
        move.l  %d1, 12(%sp)
        move.l  20(%sp), %d1
        move.l  %d1, 16(%sp)
        clr.l   20(%sp)
        jmp     BLIT

| ---- the USB diagnostics channel ------------------------------------------
| F0 00 20 3C 7D 00 <pack7: u16 seq, u8 cmd, args> F7, answered with
| F0 00 20 3C 7D 00 <pack7: u16 seq, u8 cmd|0x80, u8 status, payload> F7
| over USB. Diagnostics only read; key commands queue bounded key actions.
| analoghealth's tools/analogusb.py is the other end.
        .equ DIAG_PROTO,  1
        .equ C_HELLO,     1             | -> u16 channel version, u32 seconds, name
        .equ C_STATS,     2             | -> the snapshot
        .equ C_PEEK,      3             | u32 addr, u16 len -> u32 addr, bytes
        .equ PEEK_MAX,    1024
        .equ PEEK_NRANGES, 2            | peek_ranges: DDR and the SRAM, never
                                        | the peripheral space, where a read
                                        | can clear a status bit
        .equ RQ_MAX,      16

| Registry detour at 0x40083d98 (`lea SYSEX_A3,%a3`, re-emitted), inside the SysEx router (fn.sysex_router,
| after core-ar2's core_sysex_site at its entry) for every incoming SysEx message, in the MIDI task, no lock
| held: a0 = a1 = the message, F0 to F7; d1 = its length; d2 = where it came from (2 or 4 USB, 8 or
| 0x10 DIN). a0, a1, d1, d2 must survive; d0, d3, a2 are free. A stock OS ignores device 0x7D.
        .globl  sx_det
        .align  2
sx_det:
        lea     -16(%sp), %sp
        movem.l %d1-%d2/%a0-%a1, (%sp)
        bsr.w   sx_check
        movem.l (%sp), %d1-%d2/%a0-%a1
        lea     16(%sp), %sp
        lea     SYSEX_A3, %a3           | the displaced instruction
        jmp     0x40083d9e

| sx_check(a0 the message, d1 its length, d2 its source): answers ours.
| Uses d0, d3, a0, a2 and what diag_rx uses.
sx_check:
        moveq   #7, %d0
        cmp.l   %d0, %d1
        blt.s   9f                      | shorter than header + F7
        moveq   #2, %d0                 | USB only
        cmp.l   %d0, %d2
        beq.s   1f
        moveq   #4, %d0
        cmp.l   %d0, %d2
        bne.s   9f
1:      lea     diag_hdr, %a2           | F0 00 20 3C 7D 00
        moveq   #6, %d3
2:      move.b  (%a0)+, %d0
        cmp.b   (%a2)+, %d0
        bne.s   9f
        subq.l  #1, %d3
        bne.s   2b
        move.l  %d1, %d0                | a0 = the body; d0 = its length
        subq.l  #7, %d0
        moveq   #-9, %d3                | the last byte is F7?
        cmp.b   0(%a0,%d0.l), %d3
        bne.s   9f
        move.l  %d0, -(%sp)
        move.l  %a0, -(%sp)
        bsr.w   diag_rx
        addq.l  #8, %sp
9:      rts

| diag_rx(const u8 *body, u32 len): body is what lies between the 6-byte
| header and the F7. Answers on USB, through the OS's SysEx sender.
        .globl  diag_rx
diag_rx:
        lea     -20(%sp), %sp
        movem.l %d2-%d5/%a2, (%sp)
        movea.l 24(%sp), %a0
        move.l  28(%sp), %d0
        pea     RP_BYTES                | the reply's room (rk.c refuses less than rk_receive's largest)
        pea     rp
        move.l  %d0, -(%sp)
        move.l  %a0, -(%sp)
        jsr     rk_lease_receive        | rk.c: rk_receive, after noting the session's host heard
        lea     16(%sp), %sp
        tst.l   %d0
        beq.s   90f
        lea     rp, %a2
        lea     0(%a2,%d0.l), %a1
        bra.w   8f
90:     movea.l 24(%sp), %a0
        move.l  28(%sp), %d0
        lea     rq+1, %a1               | seq at rq+1 puts the PEEK args aligned
        moveq   #RQ_MAX, %d1
        bsr.w   unpack7
        move.l  %d0, %d5                | request bytes
        moveq   #3, %d1
        cmp.l   %d1, %d5
        blt.w   9f                      | too short to answer
        lea     rp, %a2
        move.b  rq+1, %d0               | seq
        move.b  %d0, (%a2)
        move.b  rq+2, %d0
        move.b  %d0, 1(%a2)
        moveq   #0, %d2
        move.b  rq+3, %d2               | cmd
        move.l  %d2, %d0
        bset    #7, %d0
        move.b  %d0, 2(%a2)
        clr.b   3(%a2)                  | status: ok
        lea     4(%a2), %a1             | the payload
        moveq   #C_HELLO, %d1
        cmp.l   %d1, %d2
        beq.s   1f
        moveq   #C_STATS, %d1
        cmp.l   %d1, %d2
        beq.s   3f
        moveq   #C_PEEK, %d1
        cmp.l   %d1, %d2
        beq.s   5f
        moveq   #2, %d0                 | unknown command
        move.b  %d0, 3(%a2)
        bra.w   8f
1:      moveq   #DIAG_PROTO, %d0        | HELLO
        move.w  %d0, (%a1)+
        clr.l   (%a1)+                  | seconds: STATS' count, none since Phase 2
        lea     str_name, %a0
2:      move.b  (%a0)+, %d0
        move.b  %d0, (%a1)+
        bne.s   2b
        bra.w   8f
3:      move.l  #(SNAP_LAYOUT<<16)+0x10, (%a1)+ | STATS: its header (0x10 DEV BUILD; not valid) and no
        addq.l  #1, st_count            | figures (Phase 2): CAPABILITIES cannot say DEV (the client
        move.l  st_count, (%a1)+        | takes exactly 28 bytes), so HELLO's name and this say it.
        moveq   #SNAP_BYTES/4-2, %d0    | The seconds field counts STATS replies: analoghealth's
4:      clr.l   (%a1)+                  | `stats N` waits for it to change, and no clock is left
        subq.l  #1, %d0
        bne.s   4b
        bra.w   8f
5:      tst.b   rk_off                  | PEEK only while REMOTE KEYS is ticked (0031; review L3):
        bne.s   71f                     | it reads all of DDR, projects included
        moveq   #9, %d1                 | PEEK: seq, cmd, addr, len
        cmp.l   %d1, %d5
        blt.s   7f
        move.l  rq+4, %d3               | address
        moveq   #0, %d4
        move.w  rq+8, %d4               | length
        beq.s   7f
        cmpi.l  #PEEK_MAX, %d4
        bhi.s   7f
        lea     peek_ranges, %a0        | inside one range, end included
        moveq   #PEEK_NRANGES, %d2
55:     move.l  %d3, %d1
        sub.l   (%a0), %d1              | the offset into this range
        bcs.s   56f                     | below it
        add.l   %d4, %d1                | where the read ends
        move.l  4(%a0), %d0
        sub.l   (%a0), %d0              | the range's size
        cmp.l   %d0, %d1
        bls.s   57f
56:     addq.l  #8, %a0
        subq.l  #1, %d2
        bne.s   55b
        bra.s   7f
57:     move.l  %d3, (%a1)+
        movea.l %d3, %a0
6:      move.b  (%a0)+, %d0
        move.b  %d0, (%a1)+
        subq.l  #1, %d4
        bne.s   6b
        bra.s   8f
7:      moveq   #1, %d0                 | refused
        move.b  %d0, 3(%a2)
        bra.s   8f
71:     moveq   #6, %d0                 | remote keys are off (the key protocol's status 6)
        move.b  %d0, 3(%a2)
8:      move.l  %a1, %d0                | send: the reply ends at a1
        sub.l   %a2, %d0
        movea.l %a2, %a0
        lea     tx+6, %a1
        bsr.w   pack7
        lea     tx, %a0
        move.l  diag_hdr, %d1           | F0 00 20 3C
        move.l  %d1, (%a0)
        move.w  diag_hdr+4, %d1         | 7D 00
        move.w  %d1, 4(%a0)
        addq.l  #6, %d0
        moveq   #-9, %d1                | F7
        move.b  %d1, 0(%a0,%d0.l)
        addq.l  #1, %d0
        pea     2.w                     | port: USB
        clr.l   -(%sp)                  | no abort flag
        move.l  %d0, -(%sp)
        pea     tx
        jsr     SYSEX_SEND
        lea     16(%sp), %sp
9:      movem.l (%sp), %d2-%d5/%a2
        lea     20(%sp), %sp
        rts

| unpack7(a0 src, d0 len, a1 dst, d1 room) -> d0 bytes out. MidiRpc's packing:
| each group of up to 7 bytes follows a byte whose bit 6-k is byte k's bit 7.
unpack7:
        lea     -16(%sp), %sp
        movem.l %d2-%d5, (%sp)
        move.l  %d0, %d2                | bytes left
        moveq   #0, %d3                 | bytes out
1:      tst.l   %d2
        beq.s   9f
        moveq   #0, %d4
        move.b  (%a0)+, %d4             | the group's top bits
        subq.l  #1, %d2
        moveq   #7, %d0
2:      tst.l   %d2
        beq.s   9f
        add.l   %d4, %d4                | this byte's top bit to bit 7
        move.b  (%a0)+, %d5
        subq.l  #1, %d2
        bclr    #7, %d5
        btst    #7, %d4
        beq.s   3f
        bset    #7, %d5
3:      cmp.l   %d1, %d3
        bcc.s   4f                      | no room: drop it
        move.b  %d5, (%a1)+
        addq.l  #1, %d3
4:      subq.l  #1, %d0
        bne.s   2b
        bra.s   1b
9:      move.l  %d3, %d0
        movem.l (%sp), %d2-%d5
        lea     16(%sp), %sp
        rts

| pack7(a0 src, d0 len, a1 dst) -> d0 bytes out.
pack7:
        lea     -16(%sp), %sp
        movem.l %d2-%d4/%a2, (%sp)
        move.l  %a1, %d4                | where the output starts
1:      tst.l   %d0
        beq.s   9f
        movea.l %a1, %a2                | the group's header byte
        addq.l  #1, %a1
        moveq   #0, %d2                 | header
        moveq   #0x40, %d3              | its bit for this byte
2:      move.b  (%a0)+, %d1
        btst    #7, %d1
        beq.s   3f
        or.l    %d3, %d2
3:      bclr    #7, %d1
        move.b  %d1, (%a1)+
        subq.l  #1, %d0
        beq.s   4f
        lsr.l   #1, %d3
        bne.s   2b
4:      move.b  %d2, (%a2)
        bra.s   1b
9:      move.l  %a1, %d0
        sub.l   %d4, %d0
        movem.l (%sp), %d2-%d4/%a2
        lea     16(%sp), %sp
        rts

| The constants.
        .balign 4
peek_ranges: .long  0x40000000, 0x48000000     | DDR, cached
             .long  0x80000000, 0x80010000     | the 64 KB SRAM
diag_hdr:   .byte   0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x00
        .balign 4
row_keys:   .long   rk_label, rk_select, rk_draw, rk_change
str_keys:   .asciz  "REMOTE KEYS"
| The name says DEV BUILD and that STATS has no figures: analoghealth's client prints STATS' zeros as
| readings (it reads no flag); `cfw` shows this (design.md section 10).
str_name:   .asciz  "rytm-mods remote-keys 1.0 DEV BUILD, STATS: no figures (OS 1.74; analoghealth 1.3 protocol)"
        .balign 4
| REMOTE KEYS off (byte 0): 0 at every power-on (on: dev builds only, the build's choice). Initialised data in
| .run, which the core copies to the area at boot; the row's select/change write it.
        .globl  rk_off
rk_off:     .byte 0, 0, 0, 0

        .section .bss
        .balign 4
rq:         .skip RQ_MAX + 4        | a request, unpacked
st_count:   .skip 4                 | STATS replies so far
| A reply is built at rp, inside tx, and packed forward into tx+6 (Phase 2: 1044 B less area). pack7 writes
| data byte j of group k at tx+7+8k+j after reading it from rp+7k+j, and the group's header at tx+6+8k after
| its last read, so no write reaches an unread byte while RP_AT > k+6 for every group: a reply of at most
| RP_BYTES (rk_receive's and PEEK's, as before) has groups k <= 148, so RP_AT 156 (155 would do for this, but
| then tx, RP_AT + RP_BYTES, would be a byte short of 6 + 1189 + F7). The two
| bounds are checked here when it assembles (tools/test_rk_buffers.py): the last group's k + 6
| below RP_AT, and the packed reply with its header and F7 inside tx.
        .equ RP_BYTES,  8 + PEEK_MAX + 8
        .equ RP_AT,     156
        .equ TX_BYTES,  RP_AT + RP_BYTES    | 1196: also 6 + pack7(RP_BYTES) 1189 + F7
| rp-bound-begin
        .if ((RP_BYTES + 6) / 7) - 1 + 6 >= RP_AT
        .error "0031: rp overlaps tx: pack7 would overwrite reply bytes it has not read (RP_AT too small)"
        .endif
        .if 6 + RP_BYTES + ((RP_BYTES + 6) / 7) + 1 > TX_BYTES
        .error "0031: a packed reply does not fit in tx"
        .endif
| rp-bound-end
tx:         .skip TX_BYTES          | a reply as sent
        .set    rp, tx + RP_AT          | a reply, before packing
