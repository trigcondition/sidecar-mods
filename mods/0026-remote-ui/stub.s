| Mod 0026 - remote UI: the Rytm as a terminal for Sidecar-drawn pages (M1).
| GENERATED from rui.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os); edit rui.c.
#NO_APP
	.file	"rui.c"
	.text
#APP
	  .text
  .balign 16
  .globl rui_render_in, pmo_lfo_det, pin_det
rui_render_in:
  tst.b hook_gate+2
  bne.s 9f
  tst.b 0x419ca2ac+3
  beq.s 9f
  rts
pmo_lfo_det:
  tst.w hook_gate
  bne.s 8f
  pea 0x40120fb4
  jmp 0x4009e790
pin_det:
  tst.b hook_gate+3
  bne.s 7f
6:
  .short 0x4fef,0xffec,0x7001
  jmp 0x4007a53e
9:
  move.l %a6,fp_a6
  jmp rin_slow
7:
  move.l 4(%sp),-(%sp)
  jsr pin_frame
  addq.l #4,%sp
  bra.s 6b
.Lpmf_chk:
  jsr pmf_chk
  tst.l %d0
  bne.s .Lpmf_go
.Lpmo_full:
  jsr pmo_pre
  bsr.w 1f
  jsr pmo_post
  jmp 0x40120fb4
  .balign 16
8:
  tst.b hook_gate+1
  beq.w 3f
  lea pmf,%a1
  tst.b (%a1)
  beq.s .Lpmo_full
  lea pmo+64,%a0
  move.l (%a0)+,%d0
  add.l (%a0)+,%d0
  add.l (%a0)+,%d0
  add.l (%a0),%d0
  add.l 8(%a1),%d0
  cmp.l 4(%a1),%d0
  bne.s .Lpmf_chk
  moveq #127,%d0
  and.l 0x800067b8,%d0
  mvz.b 1(%a1),%d1
  cmp.l %d1,%d0
  bne.s .Lpmf_chk
  move.l 12(%a1),%d0
  sub.l 0x419ca2ac,%d0
  bmi.s .Lpmf_chk
.Lpmf_go:
  moveq #1,%d0
  move.b %d0,pmf+2
  tst.b hook_gate
  bne.w .Lpmf_lf2
  move.l (%sp),-(%sp)
  jsr 0x4009e790
  addq.l #4,%sp
  .globl pmf_run
pmf_run:
  move.l %d2,-(%sp)
  lea pmf+16,%a0
  lea 0x8000f774,%a1
.Lpr_ent:
  mvz.b 2(%a0),%d0
  beq.s .Lpr_hold
  subq.l #1,%d0
  move.b %d0,2(%a0)
  beq.s .Lpr_last
  move.l 8(%a0),%d1
  add.l %d1,4(%a0)
  subq.l #1,%d0
  beq.s .Lpr_one
.Lpr_word:
  mvz.w (%a0),%d0
  mvz.w 0(%a1,%d0.l),%d1
  move.l 4(%a0),%d2
  asr.l #8,%d2
  add.l %d1,%d2
  bmi.s .Lpr_neg
  cmpi.l #0x7fff,%d2
  bgt.s .Lpr_high
.Lpr_put:
  move.w %d2,0(%a1,%d0.l)
  lea 16(%a0),%a0
  tst.w (%a0)
  bne.s .Lpr_ent
  move.l (%sp)+,%d2
  clr.b pmf+2
  jmp 0x40120fb4
.Lpr_hold:
  tst.l 4(%a0)
  bne.s .Lpr_word
  bra.s .Lpr_end
.Lpr_last:
  move.l 12(%a0),4(%a0)
  bne.s .Lpr_word
  bra.s .Lpr_end
.Lpr_one:
  tst.l 12(%a0)
  bne.s .Lpr_word
.Lpr_end:
  moveq #-1,%d1
  move.b %d1,pmf+1
  bra.s .Lpr_word
.Lpr_neg:
  moveq #0,%d2
  bra.s .Lpr_put
.Lpr_high:
  move.w #0x7fff,%d2
  bra.s .Lpr_put
.Lpmf_lf2:
  bsr.s 1f
  bra.w pmf_run
3:
  pea 0x40120fb4
1:
  tst.b hook_gate
  beq.s 2f
  move.l 4(%sp),-(%sp)
  jsr lf2_isr
  addq.l #4,%sp
  tst.b lf2+3
  bne.s 4f
2:
  jmp 0x4009e790
4:
  move.l 4(%sp),-(%sp)
  jsr 0x4009e790
  addq.l #4,%sp
  jmp lf2_tpost
  .globl rin_panel_det
rin_panel_det:
  moveq #1,%d6
  move.b %d6,0x40285600
  move.b %d6,hook_gate+4
  move.b %d6,hook_gate+2
  jmp 0x400824c4

	  .text
  .globl pm_menu_det, pm_label, pm_action, pm_icon
  .align 2
pm_menu_det:
  move.l %d6,-(%sp)
  jsr pm_menu_add
  addq.l #4,%sp
  lea 24(%sp),%sp
  tst.l %d6
  jmp 0x400cb5c4
  .align 2
pm_label:
  link.w %fp,#-4
  move.l %a2,-(%sp)
  move.l %a0,%a2
  pea -1(%fp)
  pea pm_text
  move.l %a2,-(%sp)
  jsr 0x401bcd4c
  lea 12(%sp),%sp
  move.l %a2,%d0
  move.l (%sp)+,%a2
  unlk %fp
  rts
  .align 2
pm_action:
  move.l 4(%sp),%a0
  move.l (%a0),%a0
  move.l (%a0),-(%sp)
  jsr pm_pick
  addq.l #4,%sp
  rts
  .align 2
pm_icon:
  rts

	  .text
  .globl cu_setm_det
  .align 2
cu_setm_det:
  move.l 12(%sp),-(%sp)
  move.l 12(%sp),-(%sp)
  jsr cu_prep
  addq.l #8,%sp
  link.w %fp,#-40
  movem.l %d2-%d6/%a2-%a4,(%sp)
  jmp 0x400bd156

	  .text
  .globl ms_pad_det
  .align 2
ms_pad_det:
  move.l %d0,-(%sp)
  move.l 36(%sp),-(%sp)
  move.l 36(%sp),-(%sp)
  move.l %d0,-(%sp)
  move.l 40(%sp),-(%sp)
  move.l 40(%sp),-(%sp)
  jsr ms_pad
  lea 20(%sp),%sp
  tst.l %d0
  bne.s 1f
  move.l (%sp)+,%d0
  movea.l (%a2),%a0
  pea 0xffffffff
  jmp 0x400378c8
1:
  addq.l #8,%sp
  movem.l (%sp),%d2-%d3/%a2
  lea 12(%sp),%sp
  moveq #0,%d0
  rts

	  .text
  .globl ms_knob_det
  .align 2
ms_knob_det:
  lea -16(%sp),%sp
  movem.l %d0-%d1/%a0-%a1,(%sp)
  move.l %d4,-(%sp)
  move.l %d2,-(%sp)
  move.l %a2,-(%sp)
  jsr ms_knob
  lea 12(%sp),%sp
  tst.l %d0
  bne.s 1f
  movem.l (%sp),%d0-%d1/%a0-%a1
  lea 16(%sp),%sp
  move.l %d0,-20(%fp)
  tst.l %d4
  jmp 0x4003a602
1:
  lea 16(%sp),%sp
  moveq #1,%d3
  jmp 0x4003ac56

	  .text
  .globl pmo_vel_det
  .align 2
  .align 2
pmo_vel_det:
  move.l 60(%sp),%d0
  adda.l %a2,%a3
  move.l %d0,-(%sp)
  move.l 96(%sp),-(%sp)
  jsr pmo_vel
  addq.l #8,%sp
  moveq #-1,%d1
  cmp.l 72(%sp),%d1
  beq.s 1f
  move.l %d0,%d1
  lsl.l #8,%d1
  move.l %d1,72(%sp)
1:
  jmp 0x4009afa6

	  .text
  .balign 16
  .globl lm_avec, lm_aexit, lm_svec
lm_avec:
  move.l 0xfc07000c,-(%sp)
  pea lm_aexit
  subq.l #4,%sp
  move.l %d0,-(%sp)
  move.l 16(%sp),%d0
  andi.l #0x03fc0000,%d0
  move.w %sr,%d0
  ori.l #0x40000700,%d0
  move.l %d0,4(%sp)
  move.l (%sp)+,%d0
  jmp 0x4011fafa
lm_aexit:
  lea -8(%sp),%sp
  movem.l %d0/%a0,(%sp)
  move.l 0xfc07000c,%d0
  sub.l 8(%sp),%d0
  movea.l 0x42f67924,%a0
  cmpa.l #0x419b2324,%a0
  bne.s 1f
  add.l %d0,lmw+8
1:
  movea.l lmw,%a0
  add.l %d0,(%a0)
  addq.l #1,12(%a0)
  cmp.l 4(%a0),%d0
  bls.s 2f
  move.l %d0,4(%a0)
2:
  move.l 8(%sp),%d0
  sub.l lmw+4,%d0
  cmp.l 8(%a0),%d0
  bls.s 3f
  move.l %d0,8(%a0)
3:
  move.l 8(%sp),%d0
  move.l %d0,lmw+4
  movem.l (%sp),%d0/%a0
  lea 12(%sp),%sp
  rte
lm_svec:
  move.w #0x2700,%sr
  lea -8(%sp),%sp
  movem.l %d0-%d1,(%sp)
  move.l 0xfc07000c,%d0
  move.l 0x42f67924,%d1
  cmp.l #0x419b2324,%d1
  bne.s 1f
  move.l %d0,%d1
  sub.l lmw+12,%d1
  add.l %d1,lmw+16
1:
  move.l %d0,lmw+12
  addq.l #1,lmw+20
  movem.l (%sp),%d0-%d1
  lea 8(%sp),%sp
  jmp 0x40000410

	  .text
  .balign 16
  .globl icl_apply, icl_end, icl_cv, icl_cv1, icl_info
icl_apply:
  move.w %sr,%d0
  move.w #0x2700,%sr
  movea.l (%a1)+,%a0
icl_w1:
  movec %a0,%cacr
  nop
  tst.l %d1
  beq.s 2f
1:
  move.l (%a1)+,%d1
  beq.s 3f
  movea.l %d1,%a0
icl_it:
  .word 0xf428
  bra.s 1b
3:
  movea.l (%a1),%a0
icl_w2:
  movec %a0,%cacr
  nop
2:
  move.w %d0,%sr
  rts
icl_end:
  .balign 4
icl_cv:
  .long 0xa40ce100
  .include "icl_table.inc"
  .long 0
  .long 0xa408e800
icl_cv1:
  .long 0xa40ce100
  .include "icl_table1.inc"
  .long 0
  .long 0xa408e800
icl_info:
  .long icl_os, icl_n, icl_n1

	  .text
  .balign 16
  .globl icl_lp, icl_lpe, icl_probe, icl_prec
icl_lp:
  move.l %d1,%d0
1:
  .rept 26
  .word 0x51fc
  .endr
  subq.l #1,%d0
  .word 0x6600, 1b - . 
  .word 0x51fc
  rts
icl_lpe:
  .if icl_lpe - icl_lp - 64
  .error "icl_lp must be 64 bytes"
  .endif
  .balign 4
icl_pvo:
  .long 0x40000008, 0x4000000c, 0x40000010, 0x40000020, 0x40000028, 0x4000002c, 0x40000038
  .long 0x40000080, 0x40000084, 0x40000088, 0x4000008c, 0x40000090, 0x40000094, 0x40000098, 0x4000009c
  .long 0x400000a0, 0x400000a4, 0x400000a8, 0x400000ac, 0x400000b0, 0x400000b4, 0x400000b8, 0x400000bc
  .long 0x400000f4
icl_probe:
  lea -8(%sp),%sp
  movem.l %d2/%a2,(%sp)
  move.l %d1,%d2
  move.w %sr,%d0
  move.l %d0,iclp+4
  move.w #0x2700,%sr
  lea 0x80002b00,%a0
  lea iclp+128,%a1
  moveq #15,%d0
1: move.l (%a0)+,(%a1)+
  subq.l #1,%d0
  bpl.s 1b
  lea icl_pvo,%a2
  lea iclp+28,%a1
  moveq #23,%d0
2: movea.l (%a2)+,%a0
  move.l (%a0),(%a1)+
  subq.l #1,%d0
  bpl.s 2b
  lea 0x80002b00,%a0
  lea icl_lp,%a1
  moveq #15,%d0
3: move.l (%a1)+,(%a0)+
  subq.l #1,%d0
  bpl.s 3b
  lea 0x80002b00,%a0
  lea icl_lp,%a1
  moveq #15,%d0
4: move.l (%a0)+,%d1
  cmp.l (%a1)+,%d1
  bne icl_pbad
  subq.l #1,%d0
  bpl.s 4b
  move.l %sp,iclp
  moveq #1,%d0
  move.l %d0,iclp+8
  lea icl_pvo,%a2
  lea icl_prec,%a1
  moveq #23,%d0
5: movea.l (%a2)+,%a0
  move.l %a1,(%a0)
  subq.l #1,%d0
  bpl.s 5b
  move.l %d2,%d1
  movea.l 0xfc07000c,%a2
  jsr icl_lp
  move.l 0xfc07000c,%d0
  sub.l %a2,%d0
  move.l %d0,iclp+20
  moveq #2,%d0
  move.l %d0,iclp+8
  move.l %d2,%d1
  movea.l 0xfc07000c,%a2
  jsr 0x80002b00
  move.l 0xfc07000c,%d0
  sub.l %a2,%d0
  move.l %d0,iclp+24
  moveq #1,%d0
icl_pres:
  lea icl_pvo,%a2
  lea iclp+28,%a1
  moveq #23,%d1
6: movea.l (%a2)+,%a0
  move.l (%a1)+,(%a0)
  subq.l #1,%d1
  bpl.s 6b
icl_pres2:
  lea 0x80002b00,%a0
  lea iclp+128,%a1
  moveq #15,%d1
7: move.l (%a1)+,(%a0)+
  subq.l #1,%d1
  bpl.s 7b
  move.l iclp+4,%d1
  move.w %d1,%sr
  movem.l (%sp),%d2/%a2
  lea 8(%sp),%sp
  rts
icl_pbad:
  moveq #2,%d0
  bra icl_pres2
icl_prec:
  move.l (%sp),%d0
  move.l %d0,iclp+12
  move.l 4(%sp),%d0
  move.l %d0,iclp+16
  movea.l iclp,%sp
  move.l iclp+8,%d0
  addq.l #2,%d0
  bra icl_pres

	  .text
  .globl icl_spa, icl_sw, icl_sa, icl_si
icl_spa:
  move.w %sr,%d0
  move.l %d0,iclp+4
  move.w #0x2700,%sr
  lea iclp+64,%a1
  move.l #0x70014e75,(%a1)
  bsr icl_sw
  bsr icl_sa
  bsr icl_si
  jsr (%a1)
  move.l #0x70024e75,(%a1)
  bsr icl_sw
  bsr icl_si
  jsr (%a1)
  move.l %d0,iclp+8
  move.l #0x70034e75,(%a1)
  bsr icl_sa
  bsr icl_si
  jsr (%a1)
  lsl.l #8,%d0
  or.l iclp+8,%d0
  move.l iclp+4,%d1
  move.w %d1,%sr
  rts
icl_sw:
  move.l %a1,%d1
  andi.l #0x1FF0,%d1
  movea.l %d1,%a0
  cpushl %dc,(%a0)
  addq.l #1,%a0
  cpushl %dc,(%a0)
  addq.l #1,%a0
  cpushl %dc,(%a0)
  addq.l #1,%a0
  cpushl %dc,(%a0)
  nop
  rts
icl_sa:
  cpushl %dc,(%a1)
  nop
  rts
icl_si:
  move.l #0xa40ce100,%d1
  movec %d1,%cacr
  nop
  rts

	  .text
  .globl rui_uart_det, rui_uart_raw
  .align 2
rui_uart_det:
  move.l 8(%sp),-(%sp)
  move.l 8(%sp),-(%sp)
  jsr rui_uart
  addq.l #8,%sp
  tst.l %d0
  beq.s rui_uart_raw
  rts
  .align 2
rui_uart_raw:
  lea -12(%sp),%sp
  movem.l %d2-%d4,(%sp)
  jmp 0x400019ec

	  .text
  .globl rui_rec_det
  .align 2
rui_rec_det:
  move.l 20(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  jsr rui_rec_note
  lea 12(%sp),%sp
  tst.l %d0
  beq.s 1f
  rts
1:
  link.w %fp,#-48
  moveq #12,%d0
  jmp 0x400b45e6

	  .text
  .globl sq_fire_det
  .align 2
sq_fire_det:
  move.l 12(%sp),-(%sp)
  move.l 12(%sp),-(%sp)
  move.l 12(%sp),-(%sp)
  jsr sq_fire
  lea 12(%sp),%sp
  lea -88(%sp),%sp
  move.l 96(%sp),%d0
  jmp 0x4009a9c4

	  .text
  .globl ed_pcopy_det
  .align 2
ed_pcopy_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_pcopy_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #1,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_pcopy_orig:
  .short 0x4e56,0xffdc,0x48d7,0x1c0c
  jmp 0x400abde8
  .globl ed_ppaste_det
  .align 2
ed_ppaste_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_ppaste_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #2,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_ppaste_orig:
  .short 0x4e56,0xffd4,0x48d7,0x3c04
  jmp 0x400abffe
  .globl ed_pclear_det
  .align 2
ed_pclear_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_pclear_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 20(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #3,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_pclear_orig:
  .short 0x4e56,0xffd8,0x48d7,0x3c0c
  jmp 0x400ac124
  .globl ed_pundo_det
  .align 2
ed_pundo_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_pundo_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #4,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_pundo_orig:
  .short 0x4e56,0xffe4,0x48d7,0x0c04
  jmp 0x400abec8
  .globl ed_tcopy_det
  .align 2
ed_tcopy_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_tcopy_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #5,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_tcopy_orig:
  .short 0x4e56,0xffd8,0x48d7,0x3c0c
  jmp 0x400c2f04
  .globl ed_tpaste_det
  .align 2
ed_tpaste_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_tpaste_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #6,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_tpaste_orig:
  .short 0x4e56,0xffc4,0x48d7,0x3c7c
  jmp 0x400c475c
  .globl ed_tclear_det
  .align 2
ed_tclear_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_tclear_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #7,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_tclear_orig:
  .short 0x4e56,0xffd4,0x48d7,0x3c1c
  jmp 0x400c4952
  .globl ed_tundo_det
  .align 2
ed_tundo_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_tundo_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #8,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_tundo_orig:
  .short 0x4e56,0xffd0,0x48d7,0x3c3c
  jmp 0x400c3810
  .globl ed_gcopy_det
  .align 2
ed_gcopy_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_gcopy_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #9,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_gcopy_orig:
  .short 0x4e56,0xffd8,0x48d7,0x3c0c
  jmp 0x400c4628
  .globl ed_gpaste_det
  .align 2
ed_gpaste_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_gpaste_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #10,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_gpaste_orig:
  .short 0x4e56,0xffb8,0x48d7,0x3cfc
  jmp 0x400c334a
  .globl ed_gclear_det
  .align 2
ed_gclear_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_gclear_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #11,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_gclear_orig:
  .short 0x4e56,0xffc8,0x48d7,0x3cfc
  jmp 0x400c4456
  .globl ed_gundo_det
  .align 2
ed_gundo_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_gundo_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #12,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_gundo_orig:
  .short 0x4e56,0xffc8,0x48d7,0x3cfc
  jmp 0x400c3602
  .globl ed_rcopy_det
  .align 2
ed_rcopy_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_rcopy_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #13,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_rcopy_orig:
  .short 0x4e56,0xff84,0x48d7,0x3cfc
  jmp 0x400c4ad4
  .globl ed_rpaste_det
  .align 2
ed_rpaste_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_rpaste_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #14,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_rpaste_orig:
  .short 0x4e56,0xff90,0x41ee,0xffb8
  jmp 0x400c3972
  .globl ed_preload_det
  .align 2
ed_preload_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_preload_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #16,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_preload_orig:
  .short 0x4fef,0xfff4,0x48d7,0x0c04
  jmp 0x400af5e8
  .globl ed_psave_det
  .align 2
ed_psave_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_psave_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #17,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_psave_orig:
  .short 0x4fef,0xfff4,0x48d7,0x040c
  jmp 0x400ae590
  .globl ed_treload_det
  .align 2
ed_treload_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_treload_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #18,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_treload_orig:
  .short 0x4fef,0xffe8,0x48d7,0x3c0c
  jmp 0x400af652
  .globl ed_tsave_det
  .align 2
ed_tsave_det:
  lea -24(%sp),%sp
  move.l 28(%sp),(%sp)
  move.l 32(%sp),4(%sp)
  move.l 36(%sp),8(%sp)
  move.l 40(%sp),12(%sp)
  move.l 44(%sp),16(%sp)
  move.l 48(%sp),20(%sp)
  jsr ed_tsave_orig
  lea 24(%sp),%sp
  move.l %d0,-(%sp)
  move.l %d0,-(%sp)
  move.l 16(%sp),-(%sp)
  move.l 16(%sp),-(%sp)
  move.l #19,-(%sp)
  jsr ed_report
  lea 16(%sp),%sp
  move.l (%sp)+,%d0
  rts
ed_tsave_orig:
  .short 0x4fef,0xffe8,0x48d7,0x3c0c
  jmp 0x400ae61c

	  .text
  .globl pj_write_det, pj_delete_det, pj_copy_det, pj_act_det
  .globl kt_save_det, kt_reload_det, kt_all_det
  .align 2
pj_write_det:
  move.l 8(%sp),-(%sp)
  move.l 4(%sp),-(%sp)
  jsr pj_write
  addq.l #8,%sp
  .short 0x4fef,0xffe0,0x727f
  jmp 0x40034e9e
  .align 2
pj_delete_det:
  move.l 8(%sp),-(%sp)
  jsr pj_delete
  addq.l #4,%sp
  .short 0x2f02,0x70ff,0x242f,0x000c
  jmp 0x40034a5c
  .align 2
pj_copy_det:
  move.l 8(%sp),-(%sp)
  jsr pj_copy
  addq.l #4,%sp
  .short 0x4e56,0xffe4,0x48d7,0x040c
  jmp 0x40035034
  .align 2
pj_act_det:
  move.l 8(%sp),-(%sp)
  move.l 4(%sp),-(%sp)
  move.l 12(%sp),-(%sp)
  jsr pj_activate
  lea 12(%sp),%sp
  .short 0x7339,0x405c,0x8e4d
  jmp 0x400fa69a
  .align 2
kt_save_det:
  move.l 0x800067b8,-(%sp)
  lea -16(%sp),%sp
  move.l 24(%sp),(%sp)
  move.l 28(%sp),4(%sp)
  move.l 32(%sp),8(%sp)
  move.l 36(%sp),12(%sp)
  jsr kt_save_orig
  lea 16(%sp),%sp
  move.l %d0,-(%sp)
  move.l 4(%sp),-(%sp)
  move.l 20(%sp),-(%sp)
  jsr kt_saved
  addq.l #8,%sp
  move.l (%sp)+,%d0
  addq.l #4,%sp
  rts
kt_save_orig:
  .short 0x4fef,0xffc4,0x48d7,0x7cfc
  jmp 0x400b11a4
  .align 2
kt_reload_det:
  move.l 8(%sp),-(%sp)
  move.l 8(%sp),-(%sp)
  jsr kt_reload_orig
  addq.l #8,%sp
  move.l %d0,-(%sp)
  pea 0x42
  jsr kt_reloaded
  addq.l #4,%sp
  move.l (%sp)+,%d0
  rts
kt_reload_orig:
  .short 0x4fef,0xffec,0x48d7,0x0c1c
  jmp 0x400af0da
  .align 2
kt_all_det:
  move.l 8(%sp),-(%sp)
  move.l 8(%sp),-(%sp)
  jsr kt_all_orig
  addq.l #8,%sp
  move.l %d0,-(%sp)
  pea 0x44
  jsr kt_reloaded
  addq.l #4,%sp
  move.l (%sp)+,%d0
  rts
kt_all_orig:
  .short 0x4fef,0xffe4,0x48d7,0x3c1c
  jmp 0x400b1322

	  .text
  .align 2
  .globl usbq_link, usbq_link_null
usbq_link:
  movea.l 0x402d7390,%a1
  tst.l %a1
  beq.s usbq_link_null
  move.l %a0,0x402d7390
  move.l %a0,52(%a1)
  jmp 0x40005aba
usbq_link_null:
  clr.l 52(%a0)
  move.l %a0,0x402d7394
  move.l %a0,0x402d7390
  jmp 0x40005aba

	  .text
  .include "symbols.inc"
  .globl fxg_pre, fxg_stage
  .balign 16
fxg_pre:
  tst.w fxg
  bne.s 1f
  jmp fx_pre_block
1:
  move.l %d0,-(%sp)
  move.b fxg+1,%d0
  tst.b fxg
  beq.s 2f
  cmpi.b #1,%d0
  beq.s 5f
  moveq #1,%d0
  move.b %d0,fxg+1
  clr.b fxg+3
  addq.l #1,fxg+24
  bra.s 5f
2:
  cmpi.b #1,%d0
  bne.s 3f
  moveq #2,%d0
  move.b %d0,fxg+1
  clr.b fxg+2
  move.l #3000,%d0
  move.l %d0,fxg+8
  clr.l fxg+12
  clr.l fxg+20
  addq.l #1,fxg+28
  bra.s 4f
3:
  tst.b fxg+2
  beq.s 4f
  clr.b fxg+1
4:
  move.l (%sp)+,%d0
  jmp fx_pre_block
5:
  move.l (%sp)+,%d0
  move.l #0x20,%macsr
  rts
  .balign 16
fxg_stage:
  tst.b fxg+1
  bne.s 1f
  jmp fx_generate
1:
  move.l %d0,-(%sp)
  move.l %a0,-(%sp)
  move.b fxg+1,%d0
  cmpi.b #2,%d0
  beq.s 4f
  tst.b fxg+3
  bne.s 3f
  lea fx_reverb_out,%a0
  moveq #31,%d0
12:
  clr.l (%a0)
  clr.l 4(%a0)
  clr.l 8(%a0)
  clr.l 12(%a0)
  lea 16(%a0),%a0
  subq.l #1,%d0
  bpl.s 12b
  moveq #1,%d0
  move.b %d0,fxg+3
3:
  move.l x5,%d0
  beq.s 14f
  addq.l #1,x5+4
15:
  subq.l #1,%d0
  bne.s 15b
14:
  move.l (%sp)+,%a0
  move.l (%sp)+,%d0
  move.l #0x20,%macsr
  rts
4:
  move.l 12(%sp),-(%sp)
  jsr fx_generate
  addq.l #4,%sp
  lea fx_reverb_out,%a0
  moveq #31,%d0
13:
  clr.l (%a0)
  clr.l 4(%a0)
  clr.l 8(%a0)
  clr.l 12(%a0)
  lea 16(%a0),%a0
  subq.l #1,%d0
  bpl.s 13b
  addq.l #1,fxg+12
  tst.l fxg+8
  beq.s 5f
  subq.l #1,fxg+8
5:
  move.l fx_delay_offset,%d0
  cmp.l fxg+16,%d0
  bne.s 6f
  addq.l #1,fxg+20
  bra.s 7f
6:
  move.l %d0,fxg+16
  clr.l fxg+20
7:
  tst.l fxg+8
  bne.s 8f
  moveq #16,%d0
  cmp.l fxg+20,%d0
  bhi.s 8f
  addq.l #1,fxg+32
  bra.s 10f
8:
  move.l fxg+12,%d0
  cmpi.l #3000*2,%d0
  bcs.s 11f
  addq.l #1,fxg+36
10:
  moveq #1,%d0
  move.b %d0,fxg+2
11:
  move.l (%sp)+,%a0
  move.l (%sp)+,%d0
  rts

	  .text
  .include "lf2_clone.inc"
  .globl lf2_k, lf2_code, lf2_head, lf2_push, lf2_inv
  .balign 4
lf2_k:
  .long lf2_lo, lf2_fnv, lf2_os
  .balign 16
lf2_code:
  .space 880
lf2_head:
  move.l lf2_rm+8,%d0
  move.l %sp@(48),%d1
  lsr.l %d1,%d0
  beq.s 9f
  btst #0,%d0
  beq.s 8f
  mvs.w %a3@(4662),%d1
  bra.w lf2_code+0x54
8:
  bra.w lf2_code+0x340
9:
  bra.w lf2_code+0x362
lf2_push:
  movea.l 4(%sp),%a1
  move.l 8(%sp),%d0
1:
  cpushl %dc,(%a1)
  move.l %a1,%d1
  andi.l #0x1FF0,%d1
  movea.l %d1,%a0
  cpushl %dc,(%a0)
  addq.l #1,%a0
  cpushl %dc,(%a0)
  addq.l #1,%a0
  cpushl %dc,(%a0)
  addq.l #1,%a0
  cpushl %dc,(%a0)
  lea 16(%a1),%a1
  subq.l #1,%d0
  bne.s 1b
  nop
  rts
lf2_inv:
  move.w %sr,%d0
  move.w #0x2700,%sr
  move.l #0xa40ce100,%d1
  movec %d1,%cacr
  nop
  move.w %d0,%sr
  rts

	  .text
  .globl prf_push_a, prf_push_b
  .align 2
prf_push_a:
  jsr prf_push_in
  movea.l 28(%sp),%a2
  clr.l %d2
  jmp 0x4011f8ac
prf_push_b:
  jsr prf_push_out
  move.l %a2,52(%sp)
  movem.l 24(%sp),%d2-%d3/%a2-%a5
  jmp 0x4011f92a

	  .text
  .globl prf_recv
  .align 2
prf_recv:
  tst.l prf
  beq.s 1f
  jsr prf_loop
1:
  jmp 0x40001444

#NO_APP
	.align	2
	.type	copy32, @function
copy32:
	move.l %a2,-(%sp)
	mvz.w 18(%sp),%d1
	move.l 8(%sp),%a0
	clr.l %d0
	move.l 12(%sp),%a1
	lsl.l #2,%d1
.L2:
	cmp.l %d0,%d1
	jne .L3
	move.l (%sp)+,%a2
	rts
.L3:
	lea (%a1,%d0.l),%a2
	move.l (%a2),(%a0,%d0.l)
	addq.l #4,%d0
	jra .L2
	.size	copy32, .-copy32
	.align	2
	.type	usb_free, @function
usb_free:
	move.l 4(%sp),%d0
	move.l 1094562704,%a0
.L6:
	tst.l %a0
	jeq .L7
	move.l 52(%a0),%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L6
	mov3q.l #1,%d0
.L4:
	rts
.L7:
	clr.l %d0
	jra .L4
	.size	usb_free, .-usb_free
	.align	2
	.type	txsx_wait, @function
txsx_wait:
	move.l txsx_test_on,%d0
	tst.l %d0
	jeq .L11
	move.l st+8,%d1
	sub.l txsx_test_end,%d1
	jmi .L11
	clr.l txsx_test_on
	clr.l %d0
.L11:
	move.l 1094562372,%d1
	or.l %d0,%d1
	jne .L13
	clr.l txsx_on
	clr.l txsx_gap
.L18:
	clr.l %d0
.L9:
	rts
.L13:
	mvz.w #450,%d1
	move.l %d1,rin+12
	moveq #1,%d1
	move.b %d1,hook_gate+2
	tst.l txsx_on
	jeq .L15
	tst.l txsx_gap
	jeq .L16
	tst.l %d0
	jne .L16
.L15:
	lea st+8,%a0
	mov3q.l #1,txsx_on
	move.l (%a0),txsx_t0
	clr.l txsx_gap
.L17:
	mov3q.l #1,%d0
	jra .L9
.L16:
	move.l st+8,%d0
	moveq #39,%d1
	sub.l txsx_t0,%d0
	cmp.l %d0,%d1
	jge .L17
	addq.l #1,txsx_over
	jra .L18
	.size	txsx_wait, .-txsx_wait
	.align	2
	.type	mr_vb, @function
mr_vb:
	move.l %d2,-(%sp)
	moveq #17,%d2
	move.l 12(%sp),%d0
	move.l %d0,%d1
	add.l #-35,%d1
	cmp.l %d1,%d2
	jcc .L23
.L25:
	moveq #127,%d0
.L22:
	move.l (%sp)+,%d2
	rts
.L23:
	mvz.w %d0,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #1076429692,%a0
	move.l 1076429868,%d0
	cmp.l (%a0),%d0
	jne .L25
	lea mr_flag,%a0
	moveq #127,%d2
	move.b (%a0,%d1.l),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jeq .L22
	move.l 8(%sp),%d1
	lea mr_voice,%a0
	move.b (%a0,%d1.l),%d1
	or.l %d1,%d0
	jra .L22
	.size	mr_vb, .-mr_vb
	.align	2
	.type	lp_ok, @function
lp_ok:
	tst.l st+956
	jne .L30
.L32:
	clr.l %d0
.L29:
	rts
.L30:
	tst.l lp_claim
	jeq .L32
	move.l st+8,%d0
	moveq #119,%d1
	sub.l lp_claim_at,%d0
	cmp.l %d0,%d1
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L29
	.size	lp_ok, .-lp_ok
	.align	2
	.type	lp_shown, @function
lp_shown:
	jra lp_ok
	.size	lp_shown, .-lp_shown
	.align	2
	.type	pick_view, @function
pick_view:
	lea (-12,%sp),%sp
	move.l 16(%sp),%a1
	movem.l #1036,(%sp)
	moveq #16,%d3
	clr.l %d2
	move.l 28(%a1),%a0
	lea (20,%a1),%a1
.L38:
	tst.l %a0
	jeq .L47
	cmp.l %a0,%a1
	jeq .L47
	move.l 8(%a0),%d0
	tst.l %d0
	jeq .L37
	move.l %d0,%a2
	move.l (%a2),%d1
	cmp.l #1075628548,%d1
	jne .L40
	tst.b 127(%a2)
	jne .L50
.L65:
	move.l %d1,%d2
	jra .L41
.L40:
	cmp.l #1075718412,%d1
	jeq .L41
	cmp.l #1075712228,%d1
	jeq .L41
	cmp.l #1075719596,%d1
	jeq .L41
	cmp.l #1075717140,%d1
	jne .L65
.L41:
	move.l (%a0),%a0
	subq.l #1,%d3
	tst.l %d3
	jne .L38
.L47:
	lea sv_picks,%a0
	moveq #8,%d0
.L44:
	cmp.l (%a0),%d2
	jeq .L50
	addq.l #4,%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L44
.L37:
	movem.l (%sp),#1036
	lea (12,%sp),%sp
	rts
.L50:
	mov3q.l #1,%d0
	jra .L37
	.size	pick_view, .-pick_view
	.align	2
	.type	sv_word, @function
sv_word:
	lea (-32,%sp),%sp
	movem.l #3196,(%sp)
	move.w 38(%sp),%d3
	move.l #-2147457096,%a0
	moveq #43,%d4
	move.l (%a0),%d1
	move.l 40(%sp),%d0
	move.l 44(%sp),%d2
	mulu.w #152,%d3
	move.l %d3,%a1
	moveq #127,%d3
	and.l (%a0),%d3
	mulu.w #2531,%d3
	move.l %d3,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%a1.l),%d3
	cmp.l %d3,%d4
	jne .L67
	mov3q.l #7,%d5
	cmp.l %d0,%d5
	jge .L87
.L67:
	moveq #127,%d6
	moveq #45,%d3
	and.l %d6,%d1
	move.l #-2147457096,%a3
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966707,%a0
	mvz.w %d0,%d1
	lea (%a0,%d1.l*2),%a2
	moveq #127,%d1
	and.l (%a3),%d1
	add.l %a1,%a2
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%a1.l),%d1
	cmp.l %d1,%d3
	jne .L69
	moveq #10,%d4
	cmp.l %d0,%d4
	jeq .L88
	tst.l %d0
	jeq .L71
.L72:
	mov3q.l #7,%d4
	cmp.l %d0,%d4
	jge .L70
.L71:
	move.b (%a2),%d0
	mvz.b 1(%a2),%d1
	lsr.l #1,%d1
	lsl.l #7,%d0
	and.l #16256,%d0
	jra .L107
.L69:
	moveq #127,%d1
	moveq #43,%d5
	and.l (%a3),%d1
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%a1.l),%d1
	cmp.l %d1,%d5
	jne .L72
	move.l %d0,%d1
	mov3q.l #5,%d6
	subq.l #8,%d1
	cmp.l %d1,%d6
	jcs .L74
	lea CSWTCH.768,%a0
	mvs.b (%a0,%d1.l),%d0
.L70:
	move.l sv+80,%a0
	tst.l %a0
	jeq .L71
	move.l (%a0),%a3
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	move.l 156(%a3),%a0
	jsr (%a0)
	addq.l #8,%sp
	move.l %d0,%d4
	tst.l %d0
	jle .L71
	tst.l %d2
	jlt .L75
	mov3q.l #-1,-(%sp)
	move.l 160(%a3),%a0
	move.l sv+80,-(%sp)
	jsr (%a0)
	addq.l #8,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L75
	move.l (%a0),%a1
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	move.l 60(%a1),%a0
	move.l %d0,-(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jge .L89
.L75:
	mov3q.l #-1,-(%sp)
	move.l %d4,-(%sp)
	move.l 84(%a3),%a0
	clr.l %d3
	move.l sv+80,-(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	move.l %d0,%d2
.L76:
	move.l %d2,%d1
	move.l #1481856080,%d5
	asr.l #8,%d1
	cmp.l 1073848892.l,%d5
	jne .L77
	move.l 1073848896,%a0
	mov3q.l #2,%d5
	move.l %d4,-(%sp)
	move.l %d1,32(%sp)
	jsr (%a0)
	move.b (%a2),%d6
	addq.l #4,%sp
	move.l %d0,%d4
	asr.l #8,%d4
	move.l 28(%sp),%d1
	move.l %d4,%a0
	subq.l #1,%a0
	move.w %d6,%a1
	cmp.l %a0,%d5
	jcs .L77
	move.l %d0,%d6
	mvz.b %d6,%d6
	move.l %d6,%a0
	tst.b %d0
	jeq .L77
	mvz.b %d1,%d1
	tst.l %d3
	jne .L78
	moveq #127,%d5
	move.l %a1,%d0
	and.l %d5,%d0
	mov3q.l #1,%d5
	cmp.l %d4,%d5
	jne .L79
	move.l %a0,%d2
	muls.l %d0,%d2
	asr.l #7,%d2
	cmp.l %d1,%d2
	jne .L81
.L80:
	move.l %d0,%d1
	lsl.l #7,%d1
	mvz.b 1(%a2),%d0
	lsr.l #1,%d0
.L107:
	or.l %d1,%d0
	jra .L66
.L74:
	moveq #13,%d3
	cmp.l %d0,%d3
	jge .L71
	move.l %d1,%d0
	jra .L72
.L88:
	clr.l %d0
	jra .L70
.L89:
	mov3q.l #1,%d3
	jra .L76
.L79:
	cmp.l %d1,%d0
	jeq .L80
	subq.l #3,%d4
	tst.l %d4
	jne .L84
	jra .L86
.L78:
	mov3q.l #3,%d6
	cmp.l %d4,%d6
	jne .L83
.L86:
	move.l %d2,%d3
	asr.l #1,%d3
	moveq #112,%d0
	and.l %d0,%d3
.L84:
	moveq #127,%d4
	cmp.l %d1,%d4
	jlt .L91
	move.l %d1,%d0
	lsl.l #7,%d0
.L85:
	or.l %d3,%d0
.L66:
	movem.l (%sp),#3196
	lea (32,%sp),%sp
	rts
.L83:
	subq.l #1,%d4
	tst.l %d4
	jne .L90
.L81:
	mvs.w %d1,%d1
	move.l %a0,%d2
	lsl.l #7,%d1
	lea -1(%a0,%d1.l),%a1
	move.l %a1,%d1
	divs.l %d2,%d1
.L90:
	clr.l %d3
	jra .L84
.L91:
	move.w #16256,%d0
	jra .L85
.L77:
	lsl.l #7,%d1
	asr.l #1,%d2
	moveq #127,%d5
	and.l %d5,%d2
	and.l #16256,%d1
	move.l %d1,%d0
	or.l %d2,%d0
	jra .L66
.L87:
	clr.w %d0
	jra .L66
	.size	sv_word, .-sv_word
	.align	2
	.type	lp_pid, @function
lp_pid:
	move.l 4(%sp),%a0
	move.l 124(%a0),%a1
	move.l 128(%a0),%d0
	sub.l %a1,%d0
	lsr.l #2,%d0
	move.l 140(%a0),%d1
	cmp.l %d0,%d1
	jcc .L110
	move.l (%a1,%d1.l*4),%d0
.L108:
	rts
.L110:
	clr.l %d0
	jra .L108
	.size	lp_pid, .-lp_pid
	.align	2
	.type	host_shut, @function
host_shut:
	move.l %d2,-(%sp)
	mov3q.l #1,%d0
	and.l 8(%sp),%d0
	mvz.b host_close,%d2
	move.l %d0,%d1
	addq.l #1,%d1
	cmp.l %d2,%d1
	jls .L111
	move.b %d1,host_close
.L111:
	move.l (%sp)+,%d2
	rts
	.size	host_shut, .-host_shut
	.align	2
	.type	uart_byte, @function
uart_byte:
	move.b ps_left,%d1
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.b 19(%sp),%d0
	addq.l #1,uart_bytes
	tst.b %d1
	jne .L114
	move.b %d1,ps_pos
	mvz.b %d0,%d1
	move.b %d0,ps_hdr
	mov3q.l #1,%d3
	move.l %d1,%d2
	lsr.l #4,%d2
	cmp.l %d2,%d3
	jeq .L136
	moveq #11,%d4
	cmp.l %d2,%d4
	jeq .L116
	tst.l %d2
	jne .L137
.L140:
	mov3q.l #1,%d1
	jra .L115
.L116:
	cmp.l #179,%d1
	jhi .L117
.L118:
	mov3q.l #3,%d1
.L115:
	subq.l #1,%d1
	move.b %d1,ps_left
.L119:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L117:
	cmp.l #182,%d1
	jeq .L118
	cmp.l #180,%d1
	jeq .L138
	cmp.l #181,%d1
	jeq .L139
	cmp.l #184,%d1
	jeq .L140
.L137:
	mov3q.l #2,%d1
	jra .L115
.L136:
	moveq #10,%d1
	jra .L115
.L138:
	mov3q.l #6,%d1
	jra .L115
.L139:
	mov3q.l #5,%d1
	jra .L115
.L114:
	subq.l #1,%d1
	move.b %d1,ps_left
	move.b ps_pos,%d1
	mov3q.l #3,%d3
	move.l %d1,%a1
	addq.l #1,%a1
	move.w %a1,%d1
	move.b %d1,ps_pos
	move.b ps_hdr,%d1
	move.l %d1,%d2
	add.l #-32,%d2
	mvz.b %d2,%d2
	cmp.l %d2,%d3
	jcs .L120
	and.l %d3,%d1
	lea shs,%a0
	move.b %d0,(%a0,%d1.l)
	jra .L119
.L120:
	mvz.b %d1,%d3
	moveq #48,%d4
	cmp.l %d3,%d4
	jne .L122
	move.b %d0,shps
	jra .L119
.L122:
	moveq #41,%d2
	cmp.l %d3,%d2
	jne .L123
	move.b %d0,shps+1
	jra .L119
.L123:
	move.l %d1,%d2
	add.l #80,%d2
	mvz.b %d2,%d2
	mov3q.l #4,%d4
	cmp.l %d2,%d4
	jcs .L119
	move.w %a1,%d2
	mov3q.l #1,%d4
	mvz.b %d2,%d2
	move.l %d2,%a1
	cmp.l %d2,%d4
	jne .L124
	move.b %d0,ps_id
	jra .L119
.L124:
	move.b ps_id,%d2
	mvz.b %d2,%d4
	move.l %d4,%a0
	moveq #55,%d4
	cmp.l %a0,%d4
	jne .L125
	cmp.l #180,%d3
	jne .L126
	move.l %a1,%d1
	subq.l #2,%d1
.L127:
	lea sht,%a0
	move.b %d0,(%a0,%d1.l)
	tst.b ovt_on.l
	jeq .L119
	move.b ovt_col,%d0
	addq.l #1,uart_sub
	jra .L119
.L126:
	mov3q.l #3,%d2
	and.l %d2,%d1
	jra .L127
.L125:
	add.l #-64,%d2
	mvz.b %d2,%d2
	lsr.l #2,%d2
	jeq .L128
	moveq #38,%d2
	cmp.l %a0,%d2
	jne .L157
	mov3q.l #4,%a0
	jra .L129
.L128:
	lea (-64,%a0),%a0
.L129:
	cmp.l #180,%d3
	jne .L131
	move.l %a1,%d1
	subq.l #2,%d1
.L132:
	move.l %a0,%d2
	move.l %a0,%d4
	lsl.l #2,%d2
	move.l %d2,%a1
	add.l #shp,%a1
	move.b %d0,(%a1,%d1.l)
	mvz.b ovp_on,%d1
	btst %d4,%d1
	jeq .L119
	addq.l #1,uart_sub
	lea ovp_col,%a1
.L158:
	move.b (%a1,%a0.l),%d0
	jra .L119
.L131:
	mov3q.l #3,%d3
	and.l %d3,%d1
	jra .L132
.L157:
	moveq #15,%d2
	cmp.l %a0,%d2
	jcs .L119
	cmp.l #180,%d3
	jne .L133
	move.l %a1,%d1
	subq.l #2,%d1
.L134:
	move.l %a0,%d2
	lsl.l #2,%d2
	move.l %d2,%a1
	add.l #sh,%a1
	move.b %d0,(%a1,%d1.l)
	tst.b ov_on.l
	jne .L135
	moveq #13,%d4
	cmp.l %a0,%d4
	jcc .L135
	mvz.b ovm_on,%d2
	move.l %a0,%d1
	add.l #-14,%d1
	btst %d1,%d2
	jeq .L135
	lea ovm_col,%a0
	move.b (%a0,%d1.l),%d0
	addq.l #1,uart_sub
	jra .L119
.L133:
	mov3q.l #3,%d3
	and.l %d3,%d1
	jra .L134
.L135:
	tst.b ov_on.l
	jeq .L119
	addq.l #1,uart_sub
	lea ov_col,%a1
	jra .L158
	.size	uart_byte, .-uart_byte
	.align	2
	.type	ipl_raise, @function
ipl_raise:
	move.l %d2,-(%sp)
	move.l 8(%sp),%a0
#APP
| 2437 "rui.c" 1
	move.w %sr,%d1
| 0 "" 2
#NO_APP
	move.l %d1,%d2
	move.l %d1,%d0
	and.l #1792,%d2
	mvz.w %d0,%d0
	cmp.l %d2,%a0
	jls .L159
	and.l #63743,%d1
	move.l %a0,%d2
	or.l %d2,%d1
#APP
| 2441 "rui.c" 1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
.L159:
	move.l (%sp)+,%d2
	rts
	.size	ipl_raise, .-ipl_raise
	.align	2
	.type	blk4, @function
blk4:
	move.l %d2,-(%sp)
	moveq #21,%d2
	move.l 12(%sp),%d1
	move.l %d1,%d0
	lsr.l %d2,%d0
	moveq #127,%d2
	move.l 8(%sp),%a0
	and.l %d2,%d0
	moveq #14,%d2
	move.b %d0,(%a0)
	move.l %d1,%d0
	lsr.l %d2,%d0
	moveq #127,%d2
	and.l %d2,%d0
	move.b %d0,1(%a0)
	move.l %d1,%d0
	lsr.l #7,%d0
	and.l %d2,%d1
	and.l %d2,%d0
	move.b %d1,3(%a0)
	move.b %d0,2(%a0)
	move.l %a0,%d0
	addq.l #4,%d0
	move.l (%sp)+,%d2
	rts
	.size	blk4, .-blk4
	.align	2
	.type	fp_where, @function
fp_where:
	move.l fp_a6,%d0
	mov3q.l #3,%d1
	move.l %d2,-(%sp)
	and.l %d0,%d1
	tst.l %d1
	jeq .L163
.L165:
	mov3q.l #1,%d0
.L162:
	move.l (%sp)+,%d2
	rts
.L163:
	move.l %d0,%d1
	add.l #-1073741824,%d1
	cmp.l #134217715,%d1
	jhi .L165
	move.l %d0,%a1
	addq.l #4,%a1
	move.l (%a1),%d1
	and.l #-805560320,%d1
	cmp.l #1123819520,%d1
	jne .L165
	lea (4,%a1),%a0
	btst #0,3(%a0)
	jne .L165
	move.l #1073742847,%d1
	cmp.l 4(%a1),%d1
	jcc .L166
	move.l #1075838975,%d2
	cmp.l 4(%a1),%d2
	jcc .L167
.L166:
	move.l #1202716671,%a0
	cmp.l 4(%a1),%a0
	jcc .L165
	move.l #1203634175,%d1
	cmp.l 4(%a1),%d1
	jcs .L165
.L167:
	move.l (%a1),%d1
	and.l #1792,%d1
	tst.l %d1
	jeq .L168
	mov3q.l #5,%d2
	cmp.l fp+4.l,%d2
	jcs .L168
	addq.l #1,fp+4
	clr.l %d0
	jra .L162
.L168:
	move.l 8(%sp),%a0
	addq.l #8,%a1
	clr.l fp+4
	add.l #776,%d0
	move.l -4(%a1),(%a0)
	mov3q.l #1,%d1
.L169:
	cmp.l #1207959551,%a1
	jhi .L165
	move.l (%a1),%a0
	move.l %a0,%d2
	btst #0,%d2
	jne .L175
	add.l #-1073742848,%d2
	cmp.l #2096127,%d2
	jhi .L171
.L174:
	mvz.w -6(%a0),%d2
	cmp.l #20153,%d2
	jne .L196
.L172:
	mvz.w %d1,%d2
	move.l 8(%sp),%a0
	addq.l #1,%d1
	move.l (%a1),(%a0,%d2.l*4)
	jra .L175
.L171:
	move.l %a0,%d2
	add.l #-1202716672,%d2
	cmp.l #917504,%d2
	jcs .L174
.L175:
	cmp.l %d0,%a1
	jeq .L165
	addq.l #4,%a1
	moveq #9,%d2
	cmp.l %d1,%d2
	jne .L169
	jra .L165
.L196:
	mvz.w -6(%a0),%d2
	cmp.l #25087,%d2
	jeq .L172
	mvz.w -4(%a0),%d2
	cmp.l #20135,%d2
	jls .L176
	mvz.w -4(%a0),%d2
	cmp.l #20155,%d2
	jhi .L176
	mvz.w -4(%a0),%d2
	cmp.l #20153,%d2
	jne .L172
.L176:
	mvz.w -4(%a0),%d2
	cmp.l #24832,%d2
	jeq .L172
	move.w -2(%a0),%d2
	and.l #65528,%d2
	cmp.l #20112,%d2
	jeq .L172
	mvz.w -2(%a0),%d2
	cmp.l #24832,%d2
	jls .L175
	mvz.w -2(%a0),%d2
	cmp.l #25086,%d2
	jhi .L175
	jra .L172
	.size	fp_where, .-fp_where
	.align	2
	.type	sq_event, @function
sq_event:
	move.l sq+344,%d0
	mov3q.l #3,%d1
	move.l %a2,-(%sp)
	cmp.l %d0,%d1
	jcc .L198
	addq.l #1,sq+384
.L197:
	move.l (%sp)+,%a2
	rts
.L198:
	lsl.l #4,%d0
	move.w #11521,%a1
	move.l %d0,%a2
	add.l #sq+276,%a2
	move.w %a1,4(%a2)
	move.b 11(%sp),6(%a2)
	move.b 15(%sp),7(%a2)
	move.l #-260222380,(%a2)
	mov3q.l #2,%d0
	cmp.l 20(%sp),%d0
	jeq .L200
	move.l %a2,%d0
	addq.l #8,%d0
.L201:
	move.l 24(%sp),-(%sp)
	move.l %d0,-(%sp)
	jsr blk4
	addq.l #8,%sp
	move.l %d0,%a0
	move.b #-9,(%a0)+
	move.l sq+344,%d0
	move.l %d0,%d1
	addq.l #1,%d1
	move.l %d1,sq+344
	sub.l %a2,%a0
	move.w %a0,%d1
	add.l #sq,%d0
	move.l %d0,%a1
	move.b %d1,340(%a1)
	jra .L197
.L200:
	move.l %a2,%d0
	add.l #9,%d0
	move.b 19(%sp),8(%a2)
	jra .L201
	.size	sq_event, .-sq_event
	.align	2
	.type	sq_grid, @function
sq_grid:
	move.l 1100949720,%a0
	move.l %a0,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L205
	tst.b 353(%a0)
	jeq .L205
	tst.b 360(%a0)
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L202:
	rts
.L205:
	clr.l %d0
	jra .L202
	.size	sq_grid, .-sq_grid
	.align	2
	.type	sq_forget, @function
sq_forget:
	moveq #1,%d0
	clr.l sq
	clr.l sq+4
	clr.l pin
	clr.l pin+4
	clr.l sq+404
	clr.l sq+408
	move.b %d0,hook_gate+3
	clr.l sq+8
	rts
	.size	sq_forget, .-sq_forget
	.align	2
	.type	ls_banked, @function
ls_banked:
	move.l 4(%sp),%d0
	moveq #41,%d1
	cmp.l %d0,%d1
	jcs .L209
	moveq #39,%d1
	cmp.l %d0,%d1
	jcs .L210
.L211:
	clr.l %d0
	jra .L208
.L209:
	move.l %d0,%d1
	mov3q.l #6,%d0
	add.l #-46,%d1
	cmp.l %d1,%d0
	jcs .L211
	moveq #75,%d0
	lsr.l %d1,%d0
	mov3q.l #1,%d1
	and.l %d1,%d0
.L208:
	rts
.L210:
	tst.l ls_host_presets
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L208
	.size	ls_banked, .-ls_banked
	.align	2
	.type	ls_queue, @function
ls_queue:
	lea (-16,%sp),%sp
	movem.l #1052,(%sp)
	mvz.b ls+128,%d0
	mov3q.l #-1,-(%sp)
	lea ls,%a2
	mov3q.l #3,%d2
	move.l %d0,-(%sp)
	mvz.b ls+1,%d0
	move.l %d0,-(%sp)
	jsr sv_word
	lea (12,%sp),%sp
	move.l ls+28,%d1
	cmp.l %d1,%d2
	jcc .L215
	addq.l #1,ls+96
.L214:
	movem.l (%sp),#1052
	lea (16,%sp),%sp
	rts
.L215:
	mov3q.l #6,%d2
	muls.l %d1,%d2
	lea ls+1,%a1
	mov3q.l #6,%d4
	lea (%a2,%d2.l),%a0
	move.b (%a1),4(%a0)
	move.l %d1,%a1
	addq.l #1,%a1
	move.l %a1,%d3
	muls.l %d4,%d3
	move.b 23(%sp),5(%a0)
	move.b 27(%sp),8(%a0)
	moveq #12,%d4
	move.l %d3,%a1
	move.l %d0,%d3
	lsr.l #7,%d3
	move.b %d3,(%a2,%a1.l)
	moveq #127,%d3
	and.l %d3,%d0
	move.b %d0,7(%a0)
	move.b ls+128,%d0
	mvz.b %d0,%d3
	cmp.l %d3,%d4
	jeq .L217
	clr.b %d0
.L217:
	addq.l #1,%d1
	move.b %d0,9(%a2,%d2.l)
	move.l %d1,ls+28
	jra .L214
	.size	ls_queue, .-ls_queue
	.align	2
	.type	ls_p13, @function
ls_p13:
	move.b 1093765506,%d1
	tst.l ls_host_p13
	jne .L220
.L222:
	clr.l %d0
.L219:
	rts
.L220:
	mvz.b %d1,%d0
	move.l %d0,%a1
	moveq #11,%d0
	cmp.l %a1,%d0
	jlt .L222
	mov3q.l #1,%d0
	cmp.l sv+148.l,%d0
	jne .L222
	moveq #127,%d0
	ext.w %d1
	and.l -2147457096,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	moveq #46,%d1
	cmp.l %d0,%d1
	jne .L222
	pea 46.w
	move.l %a1,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L222
	move.l st+4,%d0
	or.l st+972,%d0
	jne .L222
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L222
	moveq #19,%d1
	cmp.l sv+16.l,%d1
	jcs .L222
	tst.l commits
	jeq .L222
	move.l st+968,%d0
	addq.l #1,%d0
	cmp.l ls+138.l,%d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L219
	.size	ls_p13, .-ls_p13
	.align	2
	.type	pm_popup, @function
pm_popup:
	link.w %fp,#-24
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	pea -17(%fp)
	move.l 12(%fp),-(%sp)
	move.l %fp,%d3
	add.l #-16,%d3
	move.l %d3,-(%sp)
	jsr 1075563852
	pea 160.w
	jsr 1074276820
	pea 16.w
	move.l %d0,%d2
	jsr 1074276820
	lea (20,%sp),%sp
	move.l %d0,-24(%fp)
	tst.l %d2
	jeq .L230
	tst.l %d0
	jeq .L230
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr 1074226920
	move.l -24(%fp),%a0
	move.l #1075628724,(%a0)
	mov3q.l #1,4(%a0)
	mov3q.l #1,8(%a0)
	move.l %d2,12(%a0)
	move.l %a0,-4(%fp)
	clr.l -(%sp)
	pea -8(%fp)
	move.l %d2,-8(%fp)
	move.l 8(%fp),%a0
	move.l 100(%a0),-(%sp)
	jsr 1074238454
	pea -4(%fp)
	jsr 1075251724
	lea (24,%sp),%sp
.L230:
	move.l %d3,-(%sp)
	jsr 1075557020
	move.l -32(%fp),%d2
	addq.l #4,%sp
	move.l -28(%fp),%d3
	unlk %fp
	rts
	.size	pm_popup, .-pm_popup
	.align	2
	.type	ram_zero, @function
ram_zero:
	move.l %d2,-(%sp)
	move.l 12(%sp),%d1
	addq.l #3,%d1
	lsr.l #2,%d1
	move.l 8(%sp),%a0
	clr.l %d0
.L238:
	mvz.w %d0,%d2
	addq.l #1,%d0
	clr.l (%a0,%d2.l*4)
	cmp.l %d0,%d1
	jne .L238
	move.l (%sp)+,%d2
	rts
	.size	ram_zero, .-ram_zero
	.align	2
	.type	pick_key, @function
pick_key:
	move.l 8(%sp),%d0
	moveq #15,%d1
	move.l 4(%sp),%a0
	cmp.l %d0,%d1
	jcc .L241
	cmp.l #132,%d0
	jeq .L241
	moveq #48,%d1
	cmp.l %d0,%d1
	jne .L242
.L241:
	move.l 32(%a0),4(%sp)
	jra pick_view
.L242:
	clr.l %d0
	rts
	.size	pick_key, .-pick_key
	.align	2
	.type	ms_stock_ok, @function
ms_stock_ok:
	tst.l ms
	jne .L247
.L249:
	clr.l %d0
.L246:
	rts
.L247:
	tst.b ls.l
	jne .L249
	move.l st+4,%d0
	or.l st+972,%d0
	or.l sq+408,%d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L246
	.size	ms_stock_ok, .-ms_stock_ok
	.align	2
	.type	ms_say, @function
ms_say:
	move.l 4(%sp),%a0
	clr.l %d0
	lea ms+192,%a1
.L251:
	move.b (%a0,%d0.l),%d1
	jeq .L252
	move.b %d1,(%a1,%d0.l)
	addq.l #1,%d0
	moveq #19,%d1
	cmp.l %d0,%d1
	jne .L251
.L252:
	clr.b %d1
	add.l #ms,%d0
	move.l %d0,%a0
	move.b %d1,192(%a0)
	move.l st+8,%a0
	lea (20,%a0),%a0
	move.l %a0,%d0
	tst.l %a0
	jne .L254
	mov3q.l #1,%d0
.L254:
	move.l %d0,ms+188
	rts
	.size	ms_say, .-ms_say
	.align	2
	.type	cu_tab, @function
cu_tab:
	move.l %d2,-(%sp)
	moveq #12,%d2
	move.l 8(%sp),%d1
	add.l #-40,%d1
	move.l 12(%sp),%d0
	cmp.l %d1,%d2
	jcs .L269
	move.w .L261(%pc,%d1.l*2),%d1
	ext.l %d1
	jmp %pc@(2,%d1:l)
	.balignw 2,0x284c
	.swbeg	&13
.L261:
	.word .L268-.L261
	.word .L269-.L261
	.word .L269-.L261
	.word .L267-.L261
	.word .L269-.L261
	.word .L269-.L261
	.word .L266-.L261
	.word .L265-.L261
	.word .L264-.L261
	.word .L263-.L261
	.word .L262-.L261
	.word .L269-.L261
	.word .L260-.L261
.L266:
	tst.l %d0
	jeq .L270
	move.l #cu_wtp2k,%d0
.L258:
	move.l (%sp)+,%d2
	rts
.L265:
	tst.l %d0
	jeq .L271
	move.l #cu_grp2k,%d0
	jra .L258
.L260:
	tst.l %d0
	jne .L277
	move.l #cu_srck,%d0
	jra .L258
.L264:
	tst.l %d0
	jeq .L273
	move.l #cu_lip2k,%d0
	jra .L258
.L263:
	tst.l %d0
	jeq .L274
	move.l #cu_cpp2k,%d0
	jra .L258
.L262:
	tst.l %d0
	jeq .L275
	move.l #cu_mip2k,%d0
	jra .L258
.L267:
	tst.l %d0
	jeq .L258
	move.l #cu_sap2k,%d0
	jra .L258
.L268:
	tst.l %d0
	jeq .L258
.L277:
	move.l #cu_p2k,%d0
	jra .L258
.L269:
	clr.l %d0
	jra .L258
.L270:
	move.l #cu_wtk,%d0
	jra .L258
.L271:
	move.l #cu_grk,%d0
	jra .L258
.L273:
	move.l #cu_lik,%d0
	jra .L258
.L274:
	move.l #cu_cpk,%d0
	jra .L258
.L275:
	move.l #cu_mik,%d0
	jra .L258
	.size	cu_tab, .-cu_tab
	.align	2
	.globl	cu_text
	.type	cu_text, @function
cu_text:
	lea (-44,%sp),%sp
	moveq #84,%d1
	movem.l #15612,(%sp)
	move.l 48(%sp),%d6
	add.l #-1100630172,%d6
	divu.l %d1,%d6
	move.b cu+8,%d5
	move.l 52(%sp),%d4
	move.l %d4,%d3
	move.l 56(%sp),%d2
	asr.l #8,%d3
	clr.l -(%sp)
	lea cu_tab,%a2
	lea cu_src,%a3
	lea cu_p2,%a4
	mvz.b %d5,%d0
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	mov3q.l #1,-(%sp)
	move.l %d0,%d7
	mvz.b cu+1,%d0
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	move.l %d7,%a1
	sub.l %a0,%a0
	move.l %d0,%a5
	clr.l %d1
	lea (10,%a5),%a2
	lea (10,%a1),%a1
.L283:
	mvs.w (%a3,%a0.l),%d0
	cmp.l %d0,%d6
	jne .L279
	tst.l %d7
	jeq .L281
	mvz.b (%a1),%d1
.L281:
	lea (16,%a2),%a2
	addq.l #2,%a0
	lea (16,%a1),%a1
	moveq #16,%d0
	cmp.l %a0,%d0
	jne .L283
	cmp.l #441,%d6
	jne .L284
	moveq #12,%d1
.L284:
	move.l %d3,%d0
	moveq #127,%d7
	cmp.l %d3,%d7
	jge .L285
	moveq #127,%d0
.L286:
	addq.l #1,cu+4
	subq.l #1,%d1
	moveq #33,%d7
	cmp.l %d1,%d7
	jcs .L287
	move.w .L289(%pc,%d1.l*2),%d1
	ext.l %d1
	jmp %pc@(2,%d1:l)
	.balignw 2,0x284c
	.swbeg	&34
.L289:
	.word .L320-.L289
	.word .L319-.L289
	.word .L318-.L289
	.word .L317-.L289
	.word .L316-.L289
	.word .L315-.L289
	.word .L314-.L289
	.word .L313-.L289
	.word .L310-.L289
	.word .L312-.L289
	.word .L311-.L289
	.word .L310-.L289
	.word .L309-.L289
	.word .L308-.L289
	.word .L307-.L289
	.word .L306-.L289
	.word .L305-.L289
	.word .L304-.L289
	.word .L303-.L289
	.word .L302-.L289
	.word .L287-.L289
	.word .L301-.L289
	.word .L300-.L289
	.word .L299-.L289
	.word .L298-.L289
	.word .L297-.L289
	.word .L296-.L289
	.word .L295-.L289
	.word .L294-.L289
	.word .L293-.L289
	.word .L292-.L289
	.word .L291-.L289
	.word .L290-.L289
	.word .L288-.L289
.L279:
	mvs.w (%a4,%a0.l),%d0
	cmp.l %d0,%d6
	jne .L281
	tst.l %a5
	jeq .L281
	mvz.b (%a2),%d1
	jra .L281
.L285:
	tst.l %d3
	jge .L286
	clr.l %d0
	jra .L286
.L320:
	moveq #63,%d0
	cmp.l %d3,%d0
	jge .L337
	move.l #cu_loop+10,%d0
.L371:
	move.l %d0,56(%sp)
	move.l #cu_fmt_s,%d1
.L360:
	move.l %d1,52(%sp)
	jra .L356
.L337:
	move.l #cu_loop+5,%d0
	jra .L371
.L319:
	muls.w #3,%d0
	asr.l #7,%d0
	mulu.w #5,%d0
	add.l #cu_loop,%d0
.L369:
	move.l %d0,56(%sp)
	move.l #cu_fmt_s,%d3
	jra .L362
.L318:
	moveq #15,%d5
	cmp.l %d3,%d5
	jge .L322
	clr.l %d0
.L322:
	mulu.w #5,%d0
	add.l #cu_chd,%d0
.L373:
	move.l %d0,56(%sp)
	move.l #cu_fmt_s,%d7
	jra .L361
.L317:
	mov3q.l #3,%d1
	cmp.l %d3,%d1
	jge .L323
	clr.l %d0
.L323:
	move.l %d0,56(%sp)
	move.l #cu_fmt_inv,%d3
.L362:
	move.l %d3,52(%sp)
.L356:
	move.l %d2,48(%sp)
	movem.l (%sp),#15612
	lea (44,%sp),%sp
	jmp 1074365954
.L316:
	mov3q.l #2,%d5
	cmp.l %d3,%d5
	jge .L324
	clr.l %d0
.L324:
	move.l %d0,56(%sp)
	move.l #cu_fmt_spr,%d7
.L361:
	move.l %d7,52(%sp)
	jra .L356
.L315:
	move.l %d0,%d1
	mov3q.l #5,%d3
	subq.l #1,%d1
	cmp.l %d1,%d3
	jcs .L325
.L372:
	move.l %d0,56(%sp)
	move.l #cu_fmt_d,%d5
	jra .L363
.L325:
	move.l #cu_loop,%d7
	move.l %d7,56(%sp)
.L364:
	lea cu_fmt_s,%a0
	jra .L368
.L314:
	muls.w #9,%d0
	asr.l #7,%d0
	mulu.w #5,%d0
	add.l #cu_warp,%d0
.L358:
	move.l %d0,56(%sp)
	jra .L359
.L313:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #6,%d0
	add.l #cu_win,%d0
	jra .L371
.L312:
	moveq #119,%d5
	cmp.l %d3,%d5
	jlt .L326
	muls.w #99,%d0
	divs.l %d5,%d0
.L365:
	move.l %d0,56(%sp)
	move.l #cu_fmt_d,%d7
	jra .L361
.L326:
	lea cu_frz,%a0
	move.l %a0,56(%sp)
.L359:
	move.l #cu_fmt_s,%d0
.L357:
	move.l %d0,52(%sp)
	jra .L356
.L311:
	tst.l %d3
	jle .L327
	asr.l #4,%d0
	mulu.w #5,%d0
	add.l #cu_anim,%d0
	jra .L371
.L327:
	move.l #cu_off,%d3
.L366:
	move.l %d3,56(%sp)
	move.l #cu_fmt_s,%d5
	jra .L363
.L309:
	mvs.w %d0,%d0
	lsr.l #3,%d0
	and.l #262140,%d0
	add.l #cu_inpt,%d0
	jra .L373
.L308:
	mvs.w %d0,%d0
	asr.l #6,%d0
	mulu.w #5,%d0
	add.l #cu_mon,%d0
.L367:
	move.l %d0,56(%sp)
	jra .L364
.L307:
	tst.l %d3
	jle .L327
	muls.w #60,%d0
	moveq #126,%d3
	move.l #cu_fmt_db,%d5
	addq.l #3,%d0
	divs.l %d3,%d0
	add.l #-80,%d0
	move.l %d0,56(%sp)
.L363:
	move.l %d5,52(%sp)
	jra .L356
.L306:
	asr.l #1,%d0
	addq.l #1,%d0
	jra .L365
.L305:
	moveq #63,%d1
	cmp.l %d3,%d1
	jge .L328
	muls.w #48,%d0
	moveq #126,%d3
	add.l #-3009,%d0
	divs.l %d3,%d0
	tst.l %d0
	jeq .L342
.L370:
	move.l #cu_fmt_pd,%d1
.L331:
	move.l %d0,56(%sp)
	jra .L360
.L328:
	moveq #64,%d1
	moveq #-126,%d5
	sub.l %d0,%d1
	muls.w #48,%d1
	move.l %d1,%d0
	add.l #63,%d0
	divs.l %d5,%d0
.L342:
	move.l #cu_fmt_d,%d1
	jra .L331
.L304:
	muls.w #100,%d0
	moveq #127,%d7
	lea cu_fmt_pct,%a0
	add.l #63,%d0
	divs.l %d7,%d0
	move.l %d0,56(%sp)
.L368:
	move.l %a0,52(%sp)
	jra .L356
.L303:
	tst.l %d3
	jle .L327
.L287:
	move.l %d0,56(%sp)
	move.l #cu_fmt_d,%d0
	jra .L357
.L302:
	mvs.w %d0,%d0
	asr.l #3,%d0
	jeq .L330
	addq.l #1,%d0
	move.l %d0,56(%sp)
	move.l #cu_fmt_x,%d1
	jra .L360
.L301:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #5,%d0
	add.l #cu_tape,%d0
	jra .L373
.L300:
	muls.w #3,%d0
	lsr.l #5,%d0
	and.l #262140,%d0
	add.l #cu_dir,%d0
	jra .L367
.L299:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #5,%d0
	add.l #cu_cloop,%d0
	jra .L358
.L298:
	tst.l %d3
	jle .L330
	move.l %d0,56(%sp)
	move.l #cu_fmt_d,%d1
	jra .L360
.L296:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #5,%d0
	add.l #cu_dst,%d0
	jra .L369
.L295:
	mvs.w %d0,%d0
	asr.l #3,%d0
	addq.l #1,%d0
	jra .L372
.L294:
	tst.l %d3
	jle .L327
	add.l #-64,%d0
	moveq #64,%d7
	cmp.l %d3,%d7
	jge .L342
	jra .L370
.L293:
	tst.l %d3
	jle .L327
	subq.l #1,%d0
	move.l %d0,56(%sp)
	lea cu_fmt_d,%a0
	jra .L368
.L292:
	tst.l %d3
	jle .L327
	subq.l #1,%d0
	muls.w #127,%d0
	moveq #126,%d3
	divs.l %d3,%d0
	jra .L372
.L291:
	tst.l %d3
	jle .L327
	subq.l #1,%d0
	jra .L365
.L290:
	muls.w #9,%d0
	asr.l #7,%d0
	mulu.w #6,%d0
	add.l #cu_play,%d0
	jra .L367
.L288:
	asr.l #4,%d0
	mulu.w #5,%d0
	add.l #cu_ftyp,%d0
	jra .L358
.L297:
	moveq #126,%d1
	cmp.l %d3,%d1
	jge .L332
	move.l #cu_hold,%d3
	jra .L366
.L332:
	tst.l %d3
	jgt .L365
.L330:
	move.l #cu_slc,%d3
	jra .L366
.L310:
	cmp.l #441,%d6
	jeq .L343
	add.l #-46,%d5
	mvz.b %d5,%d5
	mov3q.l #6,%d1
	cmp.l %d5,%d1
	jcs .L344
	lea CSWTCH.847,%a0
	mvs.b (%a0,%d5.l),%d1
.L333:
	tst.l %d3
	jle .L327
	asr.l #5,%d4
	mov3q.l #7,%d3
	mov3q.l #-1,%d5
	and.l %d3,%d4
	cmp.l %d1,%d5
	jeq .L334
	tst.l st
	jeq .L334
	lea ux,%a1
	lea (%a1,%d1.l),%a0
	mvz.b 3948(%a0),%d3
	cmp.l %d3,%d4
	jne .L334
	mvz.w #1280,%d3
	moveq #10,%d7
	muls.l %d0,%d7
	muls.l %d1,%d3
	move.l %d7,%a0
	add.l %d3,%a0
	tst.b 40(%a1,%a0.l)
	jeq .L334
	mulu.w #10,%d0
	mulu.w #1280,%d1
	move.l %d0,%a0
	lea 40(%a0,%d1.l),%a0
	move.l %a0,%d0
	add.l %a1,%d0
	jra .L358
.L343:
	clr.l %d1
	jra .L333
.L344:
	mov3q.l #-1,%d1
	jra .L333
.L334:
	move.l %d0,-(%sp)
	move.l %d4,%a0
	pea 65(%a0)
	pea cu_fmt_bk
	move.l %d2,-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#15612
	lea (60,%sp),%sp
	rts
	.size	cu_text, .-cu_text
	.align	2
	.type	cu_knob, @function
cu_knob:
	lea (-16,%sp),%sp
	move.l 20(%sp),%d0
	move.l 24(%sp),%a1
	movem.l #7172,(%sp)
	move.w %d0,%d1
	mulu.w #84,%d0
	add.l #1100630152,%d0
	mulu.w #52,%d1
	move.l %d1,%a0
	add.l #1075575064,%a0
	move.w 8(%a1),%d1
	muls.w #84,%d1
	move.l %d1,%a2
	clr.l %d1
	add.l #1100630152,%a2
.L375:
	lea (%a2,%d1.l),%a4
	moveq #84,%d2
	move.l %d0,%a3
	move.l (%a4),(%a3,%d1.l)
	addq.l #4,%d1
	cmp.l %d1,%d2
	jne .L375
	tst.b 10(%a1)
	jeq .L376
	lea cu_text,%a2
	move.l %a2,32(%a3)
.L376:
	move.l (%a1),40(%a0)
	move.l 4(%a1),48(%a0)
	move.l 28(%sp),44(%a0)
	mvz.b 14(%a1),%d0
	move.w 12(%a1),%d1
	lsl.l #8,%d0
	and.l #2048,%d1
	move.l %d0,8(%a0)
	move.b 15(%a1),%d0
	jeq .L377
	mvz.b %d0,%d0
	lsl.l #8,%d0
.L378:
	move.l %d0,12(%a0)
	mvz.b 11(%a1),%d0
	lsl.l #8,%d0
	move.l %d0,16(%a0)
	tst.w %d1
	jeq .L374
	mov3q.l #1,20(%a0)
.L374:
	movem.l (%sp),#7172
	lea (16,%sp),%sp
	rts
.L377:
	tst.w %d1
	jeq .L380
	mvz.w #32736,%d0
	jra .L378
.L380:
	mvz.w #32512,%d0
	jra .L378
	.size	cu_knob, .-cu_knob
	.align	2
	.type	cu_src_setup, @function
cu_src_setup:
	lea (-36,%sp),%sp
	movem.l #31804,(%sp)
	move.l 40(%sp),%d2
	clr.l -(%sp)
	move.l %d2,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L385
	moveq #40,%d0
	cmp.l %d2,%d0
	jeq .L385
	move.l #1094564988,%a0
.L387:
	move.l (%a0),%d0
	addq.l #4,%a0
	move.l %d0,-68(%a0)
	move.l %d0,-100(%a0)
	move.l %d0,-132(%a0)
	move.l %d0,-164(%a0)
	move.l %d0,-196(%a0)
	cmp.l #1094565020,%a0
	jne .L387
	mvz.b cu+8,%d0
	cmp.l %d0,%d2
	jeq .L388
.L390:
	move.l %d2,%d5
	clr.l %d3
	add.l #-43,%d5
	lea cu_src,%a6
	lea CSWTCH.845,%a5
	lea cu_knob,%a4
	move.l #1075575064,%a3
.L389:
	moveq #9,%d0
	cmp.l %d5,%d0
	jcs .L392
	move.l (%a5,%d5.l*4),%d0
.L391:
	move.w (%a6)+,%d4
	move.l %d0,-(%sp)
	mvz.w %d3,%d0
	addq.l #1,%d3
	lsl.l #4,%d0
	pea (%a2,%d0.l)
	mvs.w %d4,%d0
	mulu.w #52,%d4
	move.l %d0,-(%sp)
	jsr (%a4)
	lea (12,%sp),%sp
	move.l %d2,(%a3,%d4.l)
	moveq #8,%d0
	cmp.l %d3,%d0
	jne .L389
	move.b %d2,cu+8
	jra .L385
.L388:
	move.l 1075595808,%d0
	cmp.l 4(%a2),%d0
	jne .L390
	move.l 1075596276,%d0
	cmp.l 116(%a2),%d0
	jne .L390
	cmp.l 1075595760.l,%d2
	jne .L390
.L385:
	movem.l (%sp),#31804
	lea (36,%sp),%sp
	rts
.L392:
	move.l #cu_fm_short,%d0
	jra .L391
	.size	cu_src_setup, .-cu_src_setup
	.align	2
	.globl	cu_steps
	.type	cu_steps, @function
cu_steps:
	move.l %d3,-(%sp)
	moveq #-12,%d1
	move.l %d2,-(%sp)
	move.l 12(%sp),%d2
	move.b 1093765506,%d0
	cmp.l %d2,%d1
	jle .L402
	moveq #127,%d0
	moveq #-13,%d1
	and.l -2147457096,%d0
	sub.l %d2,%d1
	moveq #-24,%d3
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966773,%a0
	mvz.w #152,%d0
	muls.l %d1,%d0
	move.b (%a0,%d0.l),%d0
	cmp.l %d2,%d3
	jgt .L403
	mvz.b %d0,%d2
	mov3q.l #2,%d3
	move.l %d2,%a0
	lea (-48,%a0),%a0
	cmp.l %a0,%d3
	jcc .L404
	moveq #43,%d3
	cmp.l %d2,%d3
	jne .L403
.L404:
	move.b %d0,cu+9
	mvz.b cu+30,%d0
	lea st+8,%a0
	move.b %d1,cu+10
	move.l (%a0),cu+16
	cmp.l %d0,%d1
	jne .L417
	move.b cu+28,%d0
.L405:
	move.b %d0,cu+29
.L403:
	clr.l %d0
.L401:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L417:
	clr.b %d0
	jra .L405
.L402:
	tst.l %d2
	jge .L407
	mvz.b cu+9,%d0
	moveq #50,%d1
	cmp.l %d0,%d1
	jne .L408
	mvz.b cu+10,%d1
	move.l %d2,%d0
	not.l %d0
	cmp.l %d1,%d0
	jeq .L418
.L408:
	mvz.b cu+11,%d0
	neg.l %d2
	cmp.l %d0,%d2
	jne .L403
	move.l st+8,%d0
	mov3q.l #3,%d3
	sub.l cu+24,%d0
	cmp.l %d0,%d3
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L401
.L407:
	cmp.l #441,%d2
	jeq .L419
	lea cu_src,%a0
	clr.l %d3
.L410:
	mvs.w (%a0),%d1
	cmp.l %d1,%d2
	jne .L409
	mvz.b cu+8,%d0
	clr.l -(%sp)
	move.l %d0,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L403
	mvz.w %d3,%d3
	lsl.l #4,%d3
	mvz.w 12(%a0,%d3.l),%d0
	jra .L401
.L409:
	addq.l #2,%a0
	addq.l #1,%d3
	moveq #8,%d1
	cmp.l %d3,%d1
	jne .L410
	mvz.b %d0,%d0
	moveq #11,%d3
	cmp.l %d0,%d3
	jge .L411
	clr.l %d0
.L411:
	moveq #127,%d1
	and.l -2147457096,%d1
	mulu.w #152,%d0
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%d0.l),%d3
	mvz.b cu+1,%d0
	cmp.l %d3,%d0
	jne .L403
	mov3q.l #1,-(%sp)
	move.l %d3,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L403
	move.l 1075596172,%d0
	cmp.l 116(%a0),%d0
	jne .L403
	lea cu_p2,%a1
	clr.l %d1
.L412:
	mvs.w (%a1),%d0
	cmp.l %d0,%d2
	jne .L413
	moveq #40,%d0
	cmp.l %d3,%d0
	jne .L416
	mov3q.l #3,%d3
	cmp.l %d1,%d3
	jge .L403
.L416:
	mvz.w %d1,%d1
	lsl.l #4,%d1
	mvz.w 12(%a0,%d1.l),%d0
	jra .L401
.L413:
	addq.l #2,%a1
	addq.l #1,%d1
	moveq #8,%d0
	cmp.l %d1,%d0
	jne .L412
	jra .L403
.L418:
	mov3q.l #1,%d0
	jra .L401
.L419:
	mvz.w #2944,%d0
	jra .L401
	.size	cu_steps, .-cu_steps
	.align	2
	.type	qp_word, @function
qp_word:
	move.l qp,%a0
	move.l -2147422860,%d0
	tst.l qp+24
	sne %d1
	move.l %d2,-(%sp)
	tst.l %d0
	sne %d0
	mov3q.l #1,%d2
	mvs.b %d1,%d1
	mvs.b %d0,%d0
	neg.l %d1
	add.l %d1,%d1
	neg.l %d0
	lsl.l #2,%d0
	or.l %d0,%d1
	move.l %a0,%d0
	lsl.l #4,%d0
	mvz.w %d0,%d0
	or.l %d0,%d1
	mvz.b 1099764550,%d0
	lsr.l #5,%d0
	and.l %d2,%d0
	or.l %d0,%d1
	move.l 8(%sp),%d0
	move.l (%sp)+,%d2
	swap %d0
	clr.w %d0
	and.l #16711680,%d0
	or.l %d1,%d0
	rts
	.size	qp_word, .-qp_word
	.align	2
	.type	pmo_off, @function
pmo_off:
	move.l %d2,-(%sp)
	move.l 8(%sp),%a0
	move.l 12(%sp),%d0
	move.l 16(%sp),%d1
	move.l %d0,12(%a0)
	tst.l %d1
	jne .L434
	move.l %d0,4(%a0)
.L435:
	move.b %d1,2(%a0)
	move.l (%sp)+,%d2
	rts
.L434:
	sub.l 4(%a0),%d0
	moveq #9,%d2
	lea pmo_rcp,%a1
	asr.l %d2,%d0
	moveq #127,%d2
	and.l %d1,%d2
	mvz.w (%a1,%d2.l*2),%d2
	muls.l %d2,%d0
	asr.l #6,%d0
	move.l %d0,8(%a0)
	jra .L435
	.size	pmo_off, .-pmo_off
	.align	2
	.type	pmo_mix, @function
pmo_mix:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a0
	move.l 16(%sp),%d0
	move.l 24(%a0),%d1
	move.l %d0,36(%a0)
	tst.l 20(%sp)
	jne .L437
	move.l %d0,28(%a0)
	clr.b %d0
	move.l %d1,16(%a0)
.L438:
	move.b %d0,3(%a0)
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L437:
	moveq #127,%d3
	and.l 20(%sp),%d3
	sub.l 28(%a0),%d0
	lea pmo_rcp,%a1
	sub.l 16(%a0),%d1
	mvz.w (%a1,%d3.l*2),%d2
	moveq #9,%d3
	asr.l %d3,%d0
	asr.l %d3,%d1
	muls.l %d2,%d0
	muls.l %d2,%d1
	asr.l #6,%d0
	asr.l #6,%d1
	move.l %d0,32(%a0)
	move.b 23(%sp),%d0
	move.l %d1,20(%a0)
	jra .L438
	.size	pmo_mix, .-pmo_mix
	.align	2
	.type	pmo_time, @function
pmo_time:
	move.l -66650100,%d0
	add.l pmo+116,%d0
	sub.l 4(%sp),%d0
	move.l %d0,pmo+116
	rts
	.size	pmo_time, .-pmo_time
	.align	2
	.type	lm_out, @function
lm_out:
	move.l #lm_avec,%d0
	cmp.l 1073742588.l,%d0
	jne .L441
	move.l #1074920186,%d1
	move.l %d1,1073742588
.L441:
	move.l #lm_svec,%d0
	cmp.l 1073741952.l,%d0
	jne .L442
	move.l #1073742864,%d1
	move.l %d1,1073741952
.L442:
	cmp.l 1073742644.l,%d0
	jne .L443
	move.l #1073742864,%d0
	move.l %d0,1073742644
.L443:
	clr.l lm+20
	rts
	.size	lm_out, .-lm_out
	.align	2
	.type	lm_w, @function
lm_w:
	move.l %d2,-(%sp)
	moveq #28,%d2
	move.l 12(%sp),%d1
	move.l %d1,%d0
	lsr.l %d2,%d0
	move.l 8(%sp),%a0
	moveq #21,%d2
	move.b %d0,(%a0)
	move.l %d1,%d0
	lsr.l %d2,%d0
	moveq #127,%d2
	and.l %d2,%d0
	moveq #14,%d2
	move.b %d0,1(%a0)
	move.l %d1,%d0
	lsr.l %d2,%d0
	moveq #127,%d2
	and.l %d2,%d0
	move.b %d0,2(%a0)
	move.l %d1,%d0
	lsr.l #7,%d0
	and.l %d2,%d1
	and.l %d2,%d0
	move.b %d1,4(%a0)
	move.b %d0,3(%a0)
	move.l %a0,%d0
	addq.l #5,%d0
	move.l (%sp)+,%d2
	rts
	.size	lm_w, .-lm_w
	.align	2
	.type	icl_cmd, @function
icl_cmd:
	move.l %d2,-(%sp)
	move.l 8(%sp),%a0
	mov3q.l #3,%d0
	mvz.b 1(%a0),%d1
	cmp.l 12(%sp),%d0
	jeq .L446
	mov3q.l #4,%d2
	cmp.l %d1,%d2
	jne .L447
.L452:
	clr.l %d0
.L448:
	lsl.l #8,%d0
	lea icl,%a0
	or.l %d1,%d0
	move.l %d0,icl+4
	mov3q.l #1,%d0
	addq.l #1,(%a0)
	jra .L445
.L446:
	mov3q.l #1,%d0
	cmp.l %d1,%d0
	jeq .L449
.L451:
	clr.l %d0
.L445:
	move.l (%sp)+,%d2
	rts
.L449:
	mvz.b 2(%a0),%d0
	mov3q.l #1,%d2
	cmp.l %d0,%d2
	jcs .L451
	tst.l icl_info+4
	jeq .L451
	tst.l %d0
	jeq .L448
	tst.l icl_info+8
	jeq .L451
	mov3q.l #1,%d0
	jra .L448
.L447:
	mov3q.l #3,%d0
	cmp.l %d1,%d0
	jcs .L451
	tst.l icl_info+4
	jne .L452
	jra .L451
	.size	icl_cmd, .-icl_cmd
	.align	2
	.type	pj_table, @function
pj_table:
	move.l 1100949640,%d1
	mov3q.l #3,%d0
	move.l %d2,-(%sp)
	and.l %d1,%d0
	tst.l %d0
	jne .L457
	move.l %d1,%d0
	add.l #-1073741824,%d0
	cmp.l #129892351,%d0
	jls .L458
.L457:
	clr.l %d0
.L456:
	move.l (%sp)+,%d2
	rts
.L458:
	move.l %d1,%d0
	add.l #12,%d0
	add.l #3084,%d1
	move.l %d0,%a0
.L460:
	mvz.b (%a0),%d2
	move.l %d2,%a1
	mov3q.l #1,%d2
	cmp.l %a1,%d2
	jcs .L457
	lea (24,%a0),%a0
	cmp.l %a0,%d1
	jne .L460
	jra .L456
	.size	pj_table, .-pj_table
	.align	2
	.type	sw_w, @function
sw_w:
	move.l %d2,-(%sp)
	move.l 8(%sp),%a0
	clr.l %d1
	move.l 12(%sp),%d0
.L463:
	moveq #127,%d2
	and.l %d0,%d2
	lsr.l #7,%d0
	move.b %d2,(%a0,%d1.l)
	addq.l #1,%d1
	mov3q.l #5,%d2
	cmp.l %d1,%d2
	jne .L463
	move.l (%sp)+,%d2
	move.l %a0,%d0
	addq.l #5,%d0
	rts
	.size	sw_w, .-sw_w
	.align	2
	.type	sw_slot, @function
sw_slot:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d0
	add.l #68364775,%d0
	lsl.l #4,%d0
	move.l 12(%sp),%a1
	move.l %d0,%a0
	move.l (%a0),%d0
	move.l 8(%a0),%d1
	clr.l (%a1)
	cmp.l 1093836400.l,%d0
	jeq .L466
	tst.l %d1
	jne .L467
.L466:
	clr.l %d0
.L465:
	move.l (%sp)+,%d2
	rts
.L467:
	btst #0,%d0
	jne .L469
	cmp.l #1073741823,%d0
	jls .L469
	cmp.l #134217728,%d1
	jhi .L469
	move.l #671088640,%a0
	sub.l %d1,%a0
	move.l %a0,%d2
	add.l %d2,%d2
	cmp.l %d2,%d0
	jls .L470
.L469:
	addq.l #1,sw+80
	jra .L466
.L470:
	move.l %d1,(%a1)
	jra .L465
	.size	sw_slot, .-sw_slot
	.align	2
	.type	sw_sig, @function
sw_sig:
	move.l %d2,-(%sp)
	move.l #-2128831035,%d0
	move.l #1093836416,%a0
.L472:
	move.l (%a0),%d1
	move.l #6385248,%a1
	move.l 8(%a0),%d2
	add.l %a0,%a1
	lea (16,%a0),%a0
	eor.l %d1,%d0
	move.l #-1640531535,%d1
	muls.l %d0,%d1
	move.l %d1,%d0
	clr.w %d0
	swap %d0
	eor.l %d1,%d0
	move.l #-1640531535,%d1
	eor.l %d2,%d0
	move.l 4(%a1),%d2
	muls.l %d1,%d0
	move.l %d0,%d1
	clr.w %d1
	swap %d1
	eor.l %d2,%d0
	move.l 8(%a1),%d2
	eor.l %d1,%d0
	move.l #-1640531535,%d1
	muls.l %d1,%d0
	move.l %d0,%d1
	eor.l %d2,%d0
	clr.w %d1
	swap %d1
	eor.l %d0,%d1
	move.l #-1640531535,%d0
	muls.l %d0,%d1
	move.l %d1,%d0
	clr.w %d0
	swap %d0
	eor.l %d1,%d0
	cmp.l #1093838448,%a0
	jne .L472
	move.l (%sp)+,%d2
	rts
	.size	sw_sig, .-sw_sig
	.align	2
	.type	sw_gen, @function
sw_gen:
	jsr sw_sig
	tst.l sw+980
	jne .L475
	move.l st+8,%a0
	mov3q.l #1,sw+980
	move.l %d0,sw+968
	lea (-10,%a0),%a0
	mov3q.l #1,sw+972
	move.l %a0,sw+976
.L474:
	rts
.L475:
	cmp.l sw+968.l,%d0
	jeq .L474
	lea st+8,%a0
	move.l %d0,sw+968
	addq.l #1,sw+972
	move.l (%a0),sw+976
	jra .L474
	.size	sw_gen, .-sw_gen
	.align	2
	.type	sw_genf, @function
sw_genf:
	move.l %d2,-(%sp)
	moveq #9,%d2
	move.l sw+972,-(%sp)
	move.l 12(%sp),-(%sp)
	jsr sw_w
	addq.l #8,%sp
	move.l st+8,%d1
	move.l %d0,%a0
	sub.l sw+976,%d1
	cmp.l %d1,%d2
	scc %d1
	neg.l %d1
	or.l 12(%sp),%d1
	move.b %d1,(%a0)+
	move.l (%sp)+,%d2
	move.l %a0,%d0
	rts
	.size	sw_genf, .-sw_genf
	.align	2
	.type	sw_head, @function
sw_head:
	move.w #11521,%a0
	move.l #-260222380,%d0
	move.l %d0,sw+344
	move.w %a0,sw+348
	lea (7,%sp),%a0
	move.b (%a0),sw+350
	lea (11,%sp),%a0
	move.b (%a0),sw+351
	lea (15,%sp),%a0
	move.b (%a0),sw+352
	rts
	.size	sw_head, .-sw_head
	.align	2
	.type	fxo_cmd, @function
fxo_cmd:
	mov3q.l #2,%d0
	cmp.l 8(%sp),%d0
	jeq .L480
.L483:
	clr.l %d0
.L479:
	rts
.L480:
	move.l 4(%sp),%a0
	mov3q.l #2,%d1
	mvz.b 1(%a0),%d0
	cmp.l %d0,%d1
	jcc .L482
	subq.l #4,%d0
	tst.l %d0
	jne .L483
.L484:
	addq.l #1,fxo
	addq.l #1,fxl
	mov3q.l #1,%d0
	jra .L479
.L482:
	mov3q.l #2,%d1
	cmp.l %d0,%d1
	jne .L485
	tst.b fxg+4.l
	jeq .L483
.L485:
	move.l fxo+4,%d1
	and.l #-256,%d1
	add.l #256,%d1
	or.l %d0,%d1
	move.l %d1,fxo+4
	jra .L484
	.size	fxo_cmd, .-fxo_cmd
	.align	2
	.type	fxo_off, @function
fxo_off:
	subq.l #4,%sp
	mvz.w 10(%sp),%d0
	move.l %d0,%d1
	lsl.l #2,%d1
	add.l %d0,%d0
	move.l %d1,%a1
	add.l #-2147422588,%a1
	move.l (%a1),(%sp)
	move.l %d0,%a0
	add.l #-2147420300,%a0
	move.w (%a0),%d0
	move.l (%a1),%d1
	cmp.l (%sp),%d1
	jeq .L490
	tst.l fxo+60
	jeq .L492
	move.l 12(%sp),%d0
	lea fxo,%a0
	mvz.w 72(%a0,%d0.l*2),%d0
	sub.l 16(%sp),%d0
.L489:
	addq.l #4,%sp
	rts
.L490:
	clr.w %d1
	swap %d1
	mvz.w %d0,%d0
	sub.l %d1,%d0
	jra .L489
.L492:
	clr.l %d0
	jra .L489
	.size	fxo_off, .-fxo_off
	.align	2
	.type	rui_offs, @function
rui_offs:
	move.l fxl,%d0
	cmp.l fxl+4.l,%d0
	jeq .L494
	move.l %d0,fxl+4
	clr.l fxl+8
.L495:
	mov3q.l #1,%d0
	cmp.l rui_quiet.l,%d0
	jne .L493
	tst.l fxo+12
	jeq .L493
	mov3q.l #3,%d0
.L496:
	clr.l fxo+12
	addq.l #1,fxo+36
	clr.l fxo+60
	clr.l fxl+8
	tst.l 1079807120
	jeq .L498
	addq.l #1,fxg+40
.L498:
	mov3q.l #1,%d1
	cmp.l %d0,%d1
	jne .L499
	addq.l #1,fxl+12
.L493:
	rts
.L494:
	tst.b fxg+4.l
	jeq .L495
	move.l fxo+12,%d0
	mov3q.l #1,%d1
	cmp.l %d0,%d1
	jne .L495
	move.l fxl+8,%d1
	addq.l #1,%d1
	move.l %d1,fxl+8
	cmp.l #199,%d1
	jls .L495
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L496
	mov3q.l #2,%d0
	jra .L496
.L499:
	subq.l #2,%d0
	tst.l %d0
	jne .L493
	addq.l #1,fxl+16
	mov3q.l #1,fxo+16
	jra .L493
	.size	rui_offs, .-rui_offs
	.align	2
	.type	fxg_check, @function
fxg_check:
	move.l 1074924682,%d0
	cmp.l #fxg_pre,%d0
	jeq .L508
.L510:
	clr.l %d0
.L509:
	move.b %d0,fxg+4
	rts
.L508:
	cmp.l 1074920864.l,%d0
	jne .L510
	move.l 1074926492,%d0
	cmp.l #fxg_stage,%d0
	jne .L510
	cmp.l 1074920940.l,%d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L509
	.size	fxg_check, .-fxg_check
	.align	2
	.type	lf2_op, @function
lf2_op:
	move.l 4(%sp),%a0
	move.l 8(%sp),%d0
	move.l (%a0,%d0.l),%d0
	rts
	.size	lf2_op, .-lf2_op
	.align	2
	.type	lf2_clear, @function
lf2_clear:
	move.w 6(%sp),%d0
	mulu.w #40,%d0
	move.l %d0,%a0
	add.l #lf2_st,%a0
	move.l %a0,%d0
	move.l %a0,%a1
	add.l #40,%d0
.L513:
	clr.l (%a1)+
	cmp.l %a1,%d0
	jne .L513
	move.l #1073741823,%d0
	move.l %d0,16(%a0)
	rts
	.size	lf2_clear, .-lf2_clear
	.align	2
	.type	lf2_stop, @function
lf2_stop:
	clr.b %d0
	lea (4,%sp),%a0
	move.l (%a0),lf2+48
	addq.l #1,lf2+68
	move.b %d0,lf2+2
	tst.l lf2+32
	jeq .L516
	move.l lf2+16,%d0
	tst.l %d0
	jeq .L516
	move.l %d0,lf2+36
	moveq #32,%d0
	move.l %d0,lf2+28
.L516:
	clr.l lf2+32
	clr.l lf2+16
	rts
	.size	lf2_stop, .-lf2_stop
	.align	2
	.type	lf2_gset, @function
lf2_gset:
	moveq #26,%d0
	move.l %d2,-(%sp)
	lea lf2_cfg+6,%a1
	clr.l %d1
	lea lf2+80,%a0
.L522:
	move.l 8(%sp),%d2
	btst %d1,%d2
	jne .L521
	mvz.b (%a1),%d2
	add.l %d0,%d2
	move.w %d2,(%a0)
.L521:
	addq.l #1,%d1
	lea (16,%a1),%a1
	add.l #42,%d0
	addq.l #4,%a0
	moveq #13,%d2
	cmp.l %d1,%d2
	jne .L522
	move.l (%sp)+,%d2
	rts
	.size	lf2_gset, .-lf2_gset
	.align	2
	.type	lf2_pre, @function
lf2_pre:
	clr.b %d0
	lea (-20,%sp),%sp
	movem.l #3100,(%sp)
	moveq #127,%d2
	and.l -2147457096,%d2
	move.l lf2+4,%d4
	clr.l lf2_rm+12
	move.b %d0,hook_gate
	mvz.b fxg+1,%d0
	mov3q.l #1,%d1
	cmp.l %d0,%d1
	jeq .L558
	mvz.b lf2+3,%d3
	lsr.l #6,%d3
	and.l %d1,%d3
.L525:
	tst.b lf2+2.l
	jeq .L526
	move.l lf2+40,%a0
	cmp.l pmo+68.l,%a0
	jne .L527
	move.l lf2+44,%a1
	cmp.l pmo+72.l,%a1
	jeq .L526
.L527:
	move.l lf2+44,%a2
	cmp.l pmo+72.l,%a2
	jeq .L559
	mov3q.l #1,%d0
.L528:
	move.l %d0,-(%sp)
	jsr lf2_stop
	addq.l #4,%sp
.L526:
	tst.b lf2+2.l
	jne .L529
	clr.l lf2+32
	clr.l lf2+16
.L529:
	mov3q.l #1,%d0
	and.l %d4,%d0
	lea lf2,%a2
	btst #0,%d4
	jne .L530
	cmp.l lf2+8.l,%d4
	jne .L531
	cmp.l lf2+12.l,%d2
	jeq .L532
.L531:
	move.w %d2,%d1
	lea lf2_cfg,%a1
	mulu.w #208,%d1
	move.l %d1,%a0
	add.l #lf2+416,%a0
.L533:
	lea (%a0,%d0.l),%a3
	move.l (%a3),(%a1,%d0.l)
	addq.l #4,%d0
	cmp.l #208,%d0
	jne .L533
	move.l lf2+28,%d0
	tst.l %d0
	jeq .L534
	move.l lf2+36,%d0
.L534:
	or.l lf2+16,%d0
	move.l %d0,-(%sp)
	jsr lf2_gset
	move.l %d4,lf2+8
	move.l %d2,lf2+12
	addq.l #4,%sp
	move.l %d2,%d0
	add.l #80,%d0
	addq.l #1,lf2+52
	mvz.w (%a2,%d0.l*2),%d0
	move.l %d0,lf2_rm+8
.L532:
	move.l lf2_rm+8,%d2
	tst.b lf2+2.l
	jeq .L535
	tst.l %d3
	jeq .L535
	tst.l %d2
	jeq .L535
	tst.b (%a2)
	jeq .L535
	move.l lf2+16,%d3
	not.l %d3
	and.l %d2,%d3
	clr.l %d4
	lea lf2_clear,%a2
.L536:
	tst.l %d3
	jne .L538
	move.b lf2+3,%d0
	btst #0,%d0
	jeq .L539
	lea lf2_cfg,%a1
	moveq #27,%d1
	move.l %d2,%d0
.L542:
	btst #0,%d0
	jeq .L540
	move.l %d1,%d3
	add.l #-1073710150,%d3
	add.l %d3,%d3
	sub.l %a0,%a0
.L541:
	lea (%a1,%a0.l),%a2
	moveq #16,%d4
	move.w (%a2),(%a0,%d3.l)
	addq.l #2,%a0
	cmp.l %a0,%d4
	jne .L541
.L540:
	lsr.l #1,%d0
	add.l #42,%d1
	lea (16,%a1),%a1
	tst.l %d0
	jne .L542
	move.b lf2+3,%d1
	btst #5,%d1
	jeq .L543
	move.l #-2147420244,%a0
.L545:
	btst %d0,%d2
	jne .L544
	mvz.w (%a0),%d1
	cmp.l #1535,%d1
	jls .L544
	clr.w (%a0)
.L544:
	addq.l #1,%d0
	lea (84,%a0),%a0
	moveq #13,%d1
	cmp.l %d0,%d1
	jne .L545
.L543:
	move.l lf2+152,%d3
	tst.l %d3
	jne .L539
	move.l lf2_k,%d4
	pea 50.w
	lea lf2_op,%a2
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	lea lf2_st,%a0
.L546:
	move.l %d0,%a1
	lea (%a1,%d3.l),%a3
	move.l (%a3),(%a0,%d3.l)
	addq.l #4,%d3
	cmp.l #520,%d3
	jne .L546
	pea 10.w
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	move.l %d0,%a0
	move.l (%a0),lf2_rm
	mov3q.l #2,-(%sp)
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	move.l %d0,%a1
	move.l (%a1),lf2_rm+4
	mov3q.l #1,lf2+152
.L539:
	clr.l -(%sp)
	clr.l lf2+28
	jsr lf2_gset
	move.l %d2,lf2+16
	mov3q.l #1,lf2+32
	addq.l #4,%sp
	moveq #1,%d0
	move.b %d0,hook_gate
.L524:
	move.l %d2,%d0
	movem.l (%sp),#3100
	lea (20,%sp),%sp
	rts
.L558:
	mov3q.l #1,%d3
	jra .L525
.L559:
	mov3q.l #2,%d0
	jra .L528
.L530:
	cmp.l lf2+12.l,%d2
	jeq .L532
	addq.l #1,lf2+56
	jra .L532
.L538:
	btst #0,%d3
	jeq .L537
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #4,%sp
.L537:
	lsr.l #1,%d3
	addq.l #1,%d4
	jra .L536
.L535:
	tst.b lf2+2.l
	jeq .L548
	tst.l %d3
	jne .L548
	tst.l lf2+32
	jeq .L548
	mov3q.l #3,-(%sp)
	jsr lf2_stop
	addq.l #4,%sp
.L549:
	move.l lf2+28,%d1
	tst.l %d1
	jeq .L550
	subq.l #1,%d1
	move.l %d1,lf2+28
	tst.l %d1
	jeq .L551
	move.l lf2+36,%d2
	clr.l %d3
	lea lf2+80,%a1
.L552:
	tst.l %d2
	jne .L555
.L556:
	moveq #1,%d0
	move.b %d0,hook_gate
	jra .L557
.L548:
	tst.b lf2+2.l
	jeq .L549
	tst.l %d2
	jne .L549
	clr.l lf2+32
	clr.l lf2+16
	jra .L549
.L555:
	btst #0,%d2
	jeq .L553
	move.w #-26,%a0
	mvz.w (%a1),%d0
	moveq #41,%d4
	sub.l %d3,%a0
	add.l %d0,%a0
	cmp.l %a0,%d4
	jcs .L553
	add.l %d0,%d0
	move.l %d0,%a0
	add.l #-2147420300,%a0
	mvs.w 2(%a1),%d0
	mvz.w (%a0),%d4
	muls.l %d1,%d0
	asr.l #5,%d0
	add.l %d4,%d0
	tst.l %d0
	jlt .L560
	cmp.l #32767,%d0
	jgt .L561
.L554:
	move.w %d0,(%a0)
.L553:
	lsr.l #1,%d2
	addq.l #4,%a1
	add.l #42,%d3
	jra .L552
.L560:
	clr.w %d0
	jra .L554
.L561:
	move.w #32767,%d0
	jra .L554
.L551:
	clr.l -(%sp)
	jsr lf2_gset
	addq.l #4,%sp
.L550:
	move.b lf2+3,%d0
	move.w %d0,%ccr
	jmi .L556
.L557:
	clr.l %d2
	jra .L524
	.size	lf2_pre, .-lf2_pre
	.align	2
	.type	lf2_status, @function
lf2_status:
	move.b lf2,%d0
	subq.l #4,%sp
	move.l %d2,-(%sp)
	move.b lf2+1,%d2
	move.l 12(%sp),%a1
	move.l lf2_rm+8,%a0
	move.b %d0,7(%sp)
	move.b lf2+2,%d0
	move.b fxg+1,%d1
	tst.b %d2
	sne %d2
	tst.b %d0
	sne %d0
	neg.l %d2
	add.l %d2,%d2
	neg.l %d0
	lsl.l #2,%d0
	or.l %d2,%d0
	tst.b 7(%sp)
	sne %d2
	neg.l %d2
	or.l %d2,%d0
	mov3q.l #1,%d2
	eor.l %d2,%d1
	tst.b %d1
	seq %d1
	neg.l %d1
	lsl.l #3,%d1
	or.l %d1,%d0
	tst.l lf2+24
	jeq .L611
	move.l 1100784300,%d1
	sub.l lf2+20,%d1
	cmp.l %d1,%d2
	scc %d1
	neg.l %d1
	lsl.l #4,%d1
.L610:
	tst.l lf2+28
	sne %d2
	neg.l %d2
	lsl.l #5,%d2
	or.l %d2,%d0
	moveq #63,%d2
	or.l %d1,%d0
	moveq #127,%d1
	move.b %d0,(%a1)
	move.l %a0,%d0
	and.l %d1,%d0
	move.b %d0,1(%a1)
	move.l %a0,%d0
	lsr.l #7,%d0
	and.l %d2,%d0
	move.b %d0,2(%a1)
	move.b lf2+1,%d0
	and.l %d1,%d0
	move.b %d0,3(%a1)
	move.l (%sp)+,%d2
	addq.l #4,%sp
	rts
.L611:
	clr.b %d1
	jra .L610
	.size	lf2_status, .-lf2_status
	.align	2
	.type	lf2p_shown, @function
lf2p_shown:
	tst.b lf2.l
	jeq .L614
	tst.b fxg+4.l
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L612:
	rts
.L614:
	clr.l %d0
	jra .L612
	.size	lf2p_shown, .-lf2p_shown
	.align	2
	.type	lf2p_init, @function
lf2p_init:
	lea (-20,%sp),%sp
	move.l %a6,-(%sp)
	move.l %a2,-(%sp)
	tst.b lf2p+316.l
	jne .L619
	moveq #1,%d0
	move.w #3328,%a0
	lea lf2p_kw,%a1
	move.b %d0,lf2p+316
	move.l #1075575064,%d0
.L617:
	lea 18(%a0,%d0.l),%a2
	mvz.b (%a1)+,%d1
	lea (52,%a0),%a0
	move.w (%a2),12(%sp,%d1.l*2)
	cmp.l #3744,%a0
	jne .L617
	move.w #32512,%d0
	move.l 12(%sp),%a2
	move.l 20(%sp),%a1
	move.l 24(%sp),%d1
	move.l %a2,8(%sp)
	lea lf2+416,%a0
	move.w %d0,18(%sp)
	mvz.w #1664,%d0
	move.l 16(%sp),%a6
.L618:
	move.l 8(%sp),(%a0)
	move.l %a6,4(%a0)
	move.l %a1,8(%a0)
	move.l %d1,12(%a0)
	lea (16,%a0),%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L618
	mov3q.l #1,%d0
.L615:
	move.l (%sp)+,%a2
	move.l (%sp)+,%a6
	lea (20,%sp),%sp
	rts
.L619:
	clr.l %d0
	jra .L615
	.size	lf2p_init, .-lf2p_init
	.align	2
	.type	lf2p_words, @function
lf2p_words:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%d1
	move.l 20(%sp),%a1
	tst.b lf2p+32.l
	jne .L623
.L625:
	move.w %d1,%d0
	mulu.w #13,%d0
	add.l 16(%sp),%d0
	mvz.w %d0,%d0
	lsl.l #4,%d0
	move.l %d0,%a0
	clr.l %d0
	add.l #lf2+416,%a0
.L624:
	lea (%a0,%d0.l),%a2
	moveq #16,%d2
	move.w (%a2),(%a1,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d2
	jne .L624
	add.l #80,%d1
	lea lf2,%a0
	mvz.w (%a0,%d1.l*2),%d0
	move.l 16(%sp),%d1
	btst %d1,%d0
	jeq .L628
	mvz.b 6(%a1),%d0
	moveq #41,%d2
	cmp.l %d0,%d2
	jcc .L622
.L628:
	move.w #32512,%a2
	move.w %a2,6(%a1)
	jra .L622
.L623:
	mvz.b lf2p+33,%d0
	cmp.l %d0,%d1
	jne .L625
	mvz.b lf2p+34,%d0
	cmp.l 16(%sp),%d0
	jne .L625
	clr.l %d0
	lea lf2p+36,%a0
.L626:
	lea (%a0,%d0.l),%a2
	moveq #16,%d1
	move.w (%a2),(%a1,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d1
	jne .L626
.L622:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
	.size	lf2p_words, .-lf2p_words
	.align	2
	.type	lf2p_flush, @function
lf2p_flush:
	lea (-24,%sp),%sp
	movem.l #3132,(%sp)
	tst.b lf2p+32.l
	jeq .L634
	pea 1792.w
	move.b lf2p+33,%d4
	move.b lf2p+34,%d3
	jsr ipl_raise
	addq.l #4,%sp
	move.l %d0,%d2
	mov3q.l #1,%d0
	and.l lf2+4,%d0
	move.l %d0,%a1
	tst.l %d0
	jeq .L636
#APP
| 2446 "rui.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	addq.l #1,lf2p+4
.L634:
	movem.l (%sp),#3132
	lea (24,%sp),%sp
	rts
.L636:
	mvz.b %d4,%d0
	mvz.b %d3,%d3
	addq.l #1,lf2+4
	move.w %d0,%d1
	move.b lf2p+32,%d4
	lea lf2p,%a3
	move.l %a3,%a2
	mulu.w #13,%d1
	mvz.b %d4,%d5
	add.l %d3,%d1
	lsl.l #4,%d1
	move.l %d1,%a0
	add.l #lf2,%a0
.L638:
	move.l %a1,%d1
	btst %d1,%d5
	jeq .L637
	move.w 36(%a3),416(%a0)
.L637:
	addq.l #1,%a1
	addq.l #2,%a3
	addq.l #2,%a0
	moveq #8,%d1
	cmp.l %a1,%d1
	jne .L638
	mov3q.l #1,%d1
	lsl.l %d3,%d1
	lea lf2,%a1
	move.w %d4,%ccr
	jpl .L639
	move.l %d0,%d3
	add.l #80,%d3
	move.w (%a1,%d3.l*2),%d4
	move.l %d1,%d5
	not.l %d5
	and.l %d4,%d5
	mvz.b lf2p+42,%d4
	move.l %d5,%a0
	moveq #41,%d5
	cmp.l %d4,%d5
	jcc .L643
	clr.w %d4
.L640:
	move.l %a0,%d5
	or.l %d4,%d5
	move.w %d5,(%a1,%d3.l*2)
.L639:
	addq.l #1,lf2+4
	tst.b lf2+2.l
	jne .L641
	lea pmo+68,%a0
	move.l (%a0),lf2+40
	lea pmo+72,%a0
	move.l (%a0),lf2+44
.L641:
	tst.b (%a1)
	jeq .L642
	moveq #1,%d3
	move.b %d3,lf2+2
.L642:
#APP
| 2446 "rui.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	clr.b %d2
	add.l #26,%d0
	moveq #1,%d5
	addq.l #1,(%a2)
	move.b %d2,lf2p+32
	move.w (%a2,%d0.l*2),%d2
	move.b %d5,hook_gate
	or.l %d2,%d1
	move.w %d1,(%a2,%d0.l*2)
	jra .L634
.L643:
	move.w %d1,%d4
	jra .L640
	.size	lf2p_flush, .-lf2p_flush
	.align	2
	.type	lf2p_get, @function
lf2p_get:
	link.w %fp,#-20
	move.l 8(%fp),%a0
	move.l %d2,-(%sp)
	moveq #12,%d2
	lea (-555,%a0),%a0
	move.l %a0,-20(%fp)
	move.b 1093765506,%d0
	move.l -2147457096,%d1
	pea -16(%fp)
	mvz.b %d0,%d0
	cmp.l %d0,%d2
	jcc .L655
	moveq #12,%d0
.L655:
	move.l %d0,-(%sp)
	moveq #127,%d0
	and.l %d1,%d0
	move.l %d0,-(%sp)
	jsr lf2p_words
	lea (12,%sp),%sp
	mov3q.l #3,%d1
	cmp.l -20(%fp),%d1
	jne .L656
	mvz.w -10(%fp),%d0
	cmp.l #32512,%d0
	jeq .L658
.L656:
	move.l -20(%fp),%d2
	lea lf2p_kw,%a0
	mvz.b (%a0,%d2.l),%d0
	mvz.w -16(%fp,%d0.l*2),%d0
.L657:
	move.l 12(%fp),%a0
	move.l -24(%fp),%d2
	move.l %d0,(%a0)
	mov3q.l #1,%d0
	unlk %fp
	rts
.L658:
	clr.l %d0
	jra .L657
	.size	lf2p_get, .-lf2p_get
	.align	2
	.type	lf2p_delta, @function
lf2p_delta:
	lea (-52,%sp),%sp
	moveq #12,%d0
	movem.l #17660,(%sp)
	moveq #127,%d4
	and.l -2147457096,%d4
	move.l 60(%sp),%a6
	move.l %a6,%d6
	move.l 56(%sp),%a2
	add.l #-555,%d6
	move.b 1093765506,%d3
	mvz.b %d3,%d7
	move.l %d7,32(%sp)
	cmp.l %d7,%d0
	jcc .L660
	moveq #12,%d7
.L660:
	lea lf2p_kw,%a0
	move.b (%a0,%d6.l),%d5
	tst.b lf2p+32.l
	jeq .L661
	mvz.b lf2p+33,%d0
	cmp.l %d0,%d4
	jne .L662
	mvz.b lf2p+34,%d0
	cmp.l %d0,%d7
	jeq .L661
.L662:
	jsr lf2p_flush
	tst.b lf2p+32.l
	jeq .L661
	addq.l #1,lf2p+312
.L663:
	movem.l (%sp),#17660
	mov3q.l #1,%d0
	lea (52,%sp),%sp
	rts
.L661:
	tst.l %a2
	jeq .L663
	move.l (%a2),%d0
	move.l %d0,%d1
	add.l #-1073742852,%d1
	cmp.l #2997243,%d1
	jhi .L663
	mov3q.l #3,%d2
	and.l %d0,%d2
	tst.l %d2
	jne .L663
	mov3q.l #-1,-(%sp)
	move.l %d0,%a1
	move.l 160(%a1),%a0
	move.l %a2,-(%sp)
	jsr (%a0)
	addq.l #8,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L663
	pea 36(%sp)
	move.l %d7,-(%sp)
	move.l %d4,-(%sp)
	jsr lf2p_words
	mvz.b %d5,%d5
	lea (12,%sp),%sp
	move.l (%a2),%a0
	mov3q.l #3,%d0
	move.l 32(%a0),%a0
	cmp.l %d6,%d0
	jne .L664
	mvz.w 42(%sp),%d0
	cmp.l #32512,%d0
	jeq .L673
.L664:
	mvz.w 36(%sp,%d5.l*2),%d1
.L665:
	move.l 64(%sp),-(%sp)
	move.l %d1,-(%sp)
	lea (-491,%a6),%a6
	subq.l #3,%d6
	move.l %a6,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a0)
	lea (16,%sp),%sp
	tst.l %d6
	jne .L666
	move.l %d0,%d1
	asr.l #8,%d1
	moveq #40,%d6
	subq.l #1,%d1
	cmp.l %d1,%d6
	jcs .L674
	and.l #32512,%d0
.L667:
	move.w %d0,42(%sp)
.L668:
	lea lf2p+36,%a0
.L671:
	lea 36(%sp,%d2.l),%a1
	moveq #16,%d0
	move.w (%a1),(%a0,%d2.l)
	addq.l #2,%d2
	cmp.l %d2,%d0
	jne .L671
	move.b %d4,lf2p+33
	moveq #12,%d1
	cmp.l 32(%sp),%d1
	jcc .L672
	moveq #12,%d3
.L672:
	mov3q.l #1,%d0
	move.b lf2p+32,%d1
	lsl.l %d5,%d0
	move.b %d3,lf2p+34
	or.l %d1,%d0
	move.b %d0,lf2p+32
	jsr lf2p_flush
	jra .L663
.L673:
	clr.l %d1
	jra .L665
.L674:
	move.w #32512,%d0
	jra .L667
.L666:
	move.l %a6,%d7
	moveq #52,%d6
	muls.l %d6,%d7
	move.l #1075575064,%d1
	move.l %d7,%a6
	add.l %d1,%a6
	move.l 8(%a6),%d1
	cmp.l %d1,%d0
	jle .L669
	move.l %d0,%d1
.L669:
	move.l 12(%a6),%a0
	move.l %d1,%d0
	cmp.l %d1,%a0
	jge .L670
	move.l %a0,%d0
.L670:
	move.w %d0,36(%sp,%d5.l*2)
	jra .L668
	.size	lf2p_delta, .-lf2p_delta
	.align	2
	.type	lf2p_text, @function
lf2p_text:
	mvs.w #-491,%d0
	move.l 4(%sp),%a0
	add.l %d0,4(%a0)
	mov3q.l #2,%d0
	rts
	.size	lf2p_text, .-lf2p_text
	.align	2
	.type	lf2p_label, @function
lf2p_label:
	move.l %d2,-(%sp)
	moveq #52,%d2
	move.l 8(%sp),%d0
	add.l #-491,%d0
	muls.l %d2,%d0
	move.l #1075575064,%d1
	move.l %d1,%a0
	move.l (%sp)+,%d2
	move.l 48(%a0,%d0.l),%d0
	rts
	.size	lf2p_label, .-lf2p_label
	.align	2
	.type	lf2p_name, @function
lf2p_name:
	move.l %d2,-(%sp)
	moveq #52,%d2
	move.l 8(%sp),%d0
	add.l #-491,%d0
	muls.l %d2,%d0
	move.l #1075575064,%d1
	move.l %d1,%a0
	move.l (%sp)+,%d2
	move.l 40(%a0,%d0.l),%d0
	rts
	.size	lf2p_name, .-lf2p_name
	.align	2
	.type	vo_cmd, @function
vo_cmd:
	lea vou,%a0
	move.l (%a0),%d0
	and.l #-256,%d0
	add.l #256,%d0
	or.l 4(%sp),%d0
	move.l %d0,(%a0)
	rts
	.size	vo_cmd, .-vo_cmd
	.align	2
	.type	prf_cmd, @function
prf_cmd:
	move.l prf+48,%d0
	and.l #-256,%d0
	add.l #256,%d0
	or.l 4(%sp),%d0
	move.l %d0,prf+48
	rts
	.size	prf_cmd, .-prf_cmd
	.align	2
	.type	prf_all, @function
prf_all:
	tst.l prf+4
	jne .L688
	move.l #1100784300,%a0
	move.l (%a0),prf+12
.L688:
	mvz.w #4095,%d0
#APP
| 8947 "rui.c" 1
	or.l %d0,prf+4
| 0 "" 2
#NO_APP
	rts
	.size	prf_all, .-prf_all
	.align	2
	.type	prf_field, @function
prf_field:
	move.l %a2,-(%sp)
	moveq #12,%d1
	move.l %d2,-(%sp)
	move.l 12(%sp),%d0
	move.l 16(%sp),%a1
	cmp.l %d0,%d1
	jeq .L696
	jcc .L697
.L692:
	mov3q.l #-1,%d0
.L689:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L696:
	move.w #8,%a0
	clr.l %d1
.L690:
	moveq #41,%d0
	cmp.l %a1,%d0
	jcc .L692
	move.l %d1,%d0
	lea sfu_codes,%a2
.L693:
	cmp.l %d0,%a0
	jeq .L692
	mvz.b (%a2,%d0.l),%d2
	cmp.l %d2,%a1
	jne .L694
	sub.l %d1,%d0
	jra .L689
.L697:
	move.w #10,%a0
	moveq #8,%d1
	jra .L690
.L694:
	addq.l #1,%d0
	jra .L693
	.size	prf_field, .-prf_field
	.align	2
	.type	prf_look, @function
prf_look:
	lea (-28,%sp),%sp
	movem.l #3196,(%sp)
	mvz.w #2531,%d4
	move.l 32(%sp),%d3
	clr.l %d5
	clr.l %d2
	lea prf_field,%a2
	muls.l %d3,%d4
	add.l #1092968577,%d4
.L702:
	move.l %d4,%a3
	add.l %d5,%a3
	mvz.b 4(%a3),%d0
	moveq #11,%d1
	cmp.l %d0,%d1
	jcs .L701
	move.b 3(%a3),%d1
	move.b 2(%a3),%d0
	mvz.b %d1,%d1
	mvz.b %d0,%d0
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	tst.l %d0
	jlt .L701
	move.l %d2,%d0
	moveq #27,%d6
	lsl.l #5,%d2
	lsr.l %d6,%d0
	moveq #24,%d6
	add.l %d0,%d2
	move.b (%a3),%d0
	move.b 2(%a3),%d1
	lsl.l %d6,%d0
	move.w %d1,%a0
	move.b 3(%a3),%d1
	move.w %a0,%d6
	mvz.b %d1,%d1
	lsl.l #8,%d1
	mvz.b %d6,%d6
	swap %d6
	clr.w %d6
	or.l %d6,%d0
	mvz.b 4(%a3),%d6
	or.l %d6,%d0
	or.l %d1,%d0
	cmp.l %d2,%d0
	jeq .L705
	eor.l %d0,%d2
	move.l #-1640531535,%d0
	muls.l %d0,%d2
.L701:
	addq.l #5,%d5
	cmp.l #240,%d5
	jne .L702
	lea prf_sig,%a0
	cmp.l (%a0,%d3.l*4),%d2
	jeq .L698
	move.l %d2,(%a0,%d3.l*4)
	lea prf_num,%a0
	tst.l %d2
	jeq .L706
	mvz.b (%a0,%d3.l),%d0
	move.w %d0,%d1
	move.l %d0,%d2
	mulu.w #517,%d1
	clr.w %d1
	swap %d1
	sub.l %d1,%d2
	mvz.w %d2,%d2
	lsr.l #1,%d2
	add.l %d2,%d1
	lsr.l #6,%d1
	muls.w #127,%d1
	sub.l %d1,%d0
	addq.l #1,%d0
.L704:
	move.b %d0,(%a0,%d3.l)
	move.l %d3,%d0
	lsr.l #5,%d0
	moveq #31,%d1
	and.l %d1,%d3
	lsl.l #2,%d0
	move.l %d0,%a0
	mov3q.l #1,%d0
	add.l #prf+84,%a0
	lsl.l %d3,%d0
#APP
| 8996 "rui.c" 1
	or.l %d0,(%a0)
| 0 "" 2
#NO_APP
.L698:
	movem.l (%sp),#3196
	lea (28,%sp),%sp
	rts
.L705:
	mov3q.l #1,%d2
	jra .L701
.L706:
	clr.b %d0
	jra .L704
	.size	prf_look, .-prf_look
	.align	2
	.type	prf_every, @function
prf_every:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	tst.l 12(%sp)
	jeq .L709
	clr.l %d1
	lea prf_num,%a1
	mov3q.l #1,%d2
.L711:
	tst.b (%a1,%d1.l)
	jeq .L710
	move.l %d1,%d0
	lsr.l #5,%d0
	moveq #31,%d3
	and.l %d1,%d3
	add.l #21,%d0
	mvz.w %d0,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	move.l %d2,%d0
	add.l #prf,%a0
	lsl.l %d3,%d0
#APP
| 9057 "rui.c" 1
	or.l %d0,(%a0)
| 0 "" 2
#NO_APP
.L710:
	addq.l #1,%d1
	cmp.l #128,%d1
	jne .L711
	move.l %d1,prf+108
.L709:
#APP
| 9059 "rui.c" 1
	addq.l #1,prf_kx
| 0 "" 2
#NO_APP
	mvz.w #32768,%d0
#APP
| 9059 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	move.l #536813567,%d0
#APP
| 9060 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
	.size	prf_every, .-prf_every
	.align	2
	.type	led_send4, @function
led_send4:
	moveq #-76,%d0
	link.w %fp,#-8
	move.l 12(%fp),%a0
	move.b 11(%fp),-5(%fp)
	move.l (%a0),-4(%fp)
	pea -6(%fp)
	mov3q.l #6,-(%sp)
	move.b %d0,-6(%fp)
	jsr rui_uart_raw
	addq.l #8,%sp
	unlk %fp
	rts
	.size	led_send4, .-led_send4
	.align	2
	.type	led_stock, @function
led_stock:
	lea (-24,%sp),%sp
	movem.l #19468,(%sp)
	move.l #sh,%d2
	sub.l %a6,%a6
	lea led_send4,%a2
.L721:
	move.l %d2,-(%sp)
	move.l %a6,-(%sp)
	jsr (%a2)
	addq.l #1,%a6
	addq.l #4,%d2
	addq.l #8,%sp
	moveq #16,%d0
	cmp.l %a6,%d0
	jne .L721
	move.l %sp,%d2
	sub.l %a6,%a6
	lea shs,%a3
	add.l #22,%d2
	lea rui_uart_raw,%a2
.L723:
	move.b (%a3,%a6.l),%d0
	mvz.b %d0,%d1
	cmp.l #255,%d1
	jeq .L722
	move.l %a6,%d1
	moveq #32,%d3
	or.l %d3,%d1
	move.b %d0,23(%sp)
	move.b %d1,22(%sp)
	move.l %d2,-(%sp)
	mov3q.l #2,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
.L722:
	addq.l #1,%a6
	mov3q.l #4,%d0
	cmp.l %a6,%d0
	jne .L723
	movem.l (%sp),#19468
	lea (24,%sp),%sp
	rts
	.size	led_stock, .-led_stock
	.align	2
	.type	pg_stock, @function
pg_stock:
	link.w %fp,#-8
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l #shp,%d2
	clr.l -8(%fp)
	lea led_send4,%a2
.L732:
	move.l 8(%fp),%d0
	move.l -8(%fp),%d1
	btst %d1,%d0
	jeq .L730
	mov3q.l #4,%d0
	cmp.l %d1,%d0
	jeq .L735
	move.l %d1,%d0
	add.l #64,%d0
.L731:
	move.l %d2,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
.L730:
	addq.l #4,%d2
	mov3q.l #5,%d1
	addq.l #1,-8(%fp)
	cmp.l -8(%fp),%d1
	jne .L732
	moveq #15,%d0
	and.l 8(%fp),%d0
	tst.l %d0
	jeq .L733
	move.b shps,%d0
	mvz.b %d0,%d1
	cmp.l #255,%d1
	jeq .L733
	moveq #48,%d1
	pea -2(%fp)
	mov3q.l #2,-(%sp)
	move.b %d0,-1(%fp)
	move.b %d1,-2(%fp)
	jsr rui_uart_raw
	addq.l #8,%sp
.L733:
	move.l 8(%fp),%d0
	btst #4,%d0
	jeq .L729
	move.b shps+1,%d0
	mvz.b %d0,%d1
	cmp.l #255,%d1
	jeq .L729
	moveq #41,%d1
	pea -2(%fp)
	mov3q.l #2,-(%sp)
	move.b %d0,-1(%fp)
	move.b %d1,-2(%fp)
	jsr rui_uart_raw
	addq.l #8,%sp
.L729:
	move.l -16(%fp),%d2
	move.l -12(%fp),%a2
	unlk %fp
	rts
.L735:
	moveq #38,%d0
	jra .L731
	.size	pg_stock, .-pg_stock
	.align	2
	.type	lf2_make, @function
lf2_make:
	lea (-20,%sp),%sp
	movem.l #15364,(%sp)
	move.l lf2_k,%a2
	tst.l %a2
	jne .L772
	moveq #4,%d0
.L781:
	move.b %d0,lf2+1
.L752:
	movem.l (%sp),#15364
	lea (20,%sp),%sp
	rts
.L772:
	sub.l %a0,%a0
	move.l #-2128831035,%d0
.L753:
	mvz.b (%a2,%a0.l),%d1
	addq.l #1,%a0
	eor.l %d1,%d0
	move.l #16777619,%d1
	muls.l %d1,%d0
	cmp.l #876,%a0
	jne .L753
	cmp.l lf2_k+4.l,%d0
	jeq .L755
	moveq #1,%d2
.L782:
	move.b %d2,lf2+1
	jra .L752
.L755:
	lea (ow.0),%a0
	clr.l %d0
.L757:
	mvz.w (%a0),%d1
	mvz.w (%a2,%d1.l),%d2
	mvz.w 2(%a0),%d1
	cmp.l %d2,%d1
	jeq .L756
.L783:
	moveq #2,%d0
	jra .L781
.L756:
	addq.l #2,%d0
	addq.l #4,%a0
	moveq #28,%d1
	cmp.l %d0,%d1
	jne .L757
	mov3q.l #2,-(%sp)
	move.l %a2,-(%sp)
	lea lf2_op,%a3
	jsr (%a3)
	addq.l #8,%sp
	pea 22.w
	move.l %a2,-(%sp)
	move.l %d0,%a4
	jsr (%a3)
	addq.l #8,%sp
	move.l %d0,%d2
	cmp.l %d0,%a4
	jne .L758
	pea 10.w
	move.l %a2,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	pea 16.w
	move.l %a2,-(%sp)
	move.l %d0,%a5
	jsr (%a3)
	addq.l #8,%sp
	move.l %d0,%a4
	cmp.l %d0,%a5
	jne .L758
	lea (4,%a4),%a5
	cmp.l %a5,%d2
	jne .L758
	pea 44.w
	move.l %a2,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	pea 754.w
	move.l %a2,-(%sp)
	move.l %d0,%d2
	jsr (%a3)
	addq.l #8,%sp
	cmp.l %d2,%d0
	jne .L758
	pea 56.w
	move.l %a2,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	pea 50.w
	move.l %a2,-(%sp)
	move.l %d0,%d2
	jsr (%a3)
	addq.l #8,%sp
	add.l #24,%d0
	cmp.l %d2,%d0
	jne .L758
	move.l #lf2_head,%d1
	sub.l #lf2_code+82,%d1
	cmp.l #32767,%d1
	jls .L759
.L758:
	moveq #2,%d2
	jra .L782
.L759:
	move.l (%a4),%d0
	move.l %d0,lf2_rm
	move.l (%a5),%d2
	move.l %d2,lf2_rm+4
	or.l %d2,%d0
	jeq .L783
	sub.l %a0,%a0
	lea lf2_code,%a3
.L760:
	lea (%a2,%a0.l),%a1
	move.b (%a1),(%a3,%a0.l)
	addq.l #1,%a0
	cmp.l #876,%a0
	jne .L760
	tst.b lf2+3.l
	jge .L761
	move.b lf2_code+256,%d0
	mov3q.l #1,%d2
	eor.l %d2,%d0
	move.b %d0,lf2_code+256
.L761:
	move.l #lf2_rm,%d0
	sub.l %a0,%a0
	move.l #lf2_cfg-4654,%d2
	move.l %d0,lf2_code+10
	move.l %d0,lf2_code+16
	move.l #lf2_st+24,%d0
	move.l %d2,lf2_code+44
	move.l %d0,lf2_code+56
	lea lf2_rm+4,%a1
	move.l %a1,lf2_code+2
	move.l %a1,lf2_code+22
	lea lf2_st,%a1
	move.w #24576,%d2
	move.l %a1,lf2_code+50
	moveq #16,%d0
	move.w %d1,lf2_code+82
	move.w %d2,lf2_code+80
	move.w %d0,lf2_code+838
.L762:
	lea lf2_sites,%a1
	clr.l %d0
	jra .L767
.L764:
	addq.l #1,%d0
	addq.l #4,%a1
	moveq #9,%d1
	cmp.l %d0,%d1
	jeq .L763
.L767:
	mvz.w (%a1),%d2
	cmp.l %d2,%a0
	jcs .L764
	mvz.w 2(%a1),%d1
	add.l %d2,%d1
	cmp.l %d1,%a0
	jcc .L764
	addq.l #1,%a0
	jra .L762
.L780:
	addq.l #1,%a0
	cmp.l #876,%a0
	jne .L762
	sub.l %a2,%a2
	lea lf2_clear,%a3
.L766:
	move.l %a2,-(%sp)
	jsr (%a3)
	addq.l #1,%a2
	addq.l #4,%sp
	moveq #13,%d0
	cmp.l %a2,%d0
	jne .L766
	move.b lf2+3,%d0
	btst #4,%d0
	jne .L768
	pea 55.w
	pea lf2_code
	jsr lf2_push
	addq.l #8,%sp
.L768:
	jsr lf2_inv
	moveq #1,%d1
	move.b %d1,lf2
	jra .L752
.L763:
	mvz.b (%a3,%a0.l),%d1
	mvz.b (%a2,%a0.l),%d0
	cmp.l %d1,%d0
	jeq .L780
	moveq #3,%d2
	jra .L782
	.size	lf2_make, .-lf2_make
	.align	2
	.type	send_any, @function
send_any:
	subq.l #4,%sp
	move.l %a2,-(%sp)
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L794
	lea txsx_wait,%a2
	jsr (%a2)
	tst.l %d0
	jeq .L786
	addq.l #1,st+40
.L794:
	clr.l %d0
	jra .L784
.L786:
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L788
	addq.l #1,st+40
.L784:
	move.l (%sp)+,%a2
	addq.l #4,%sp
	rts
.L788:
	jsr (%a2)
	tst.l %d0
	jeq .L789
.L790:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #1,st+40
	addq.l #4,%sp
	jra .L794
.L789:
	mvz.w #4027,%d0
	cmp.l 1094562392.l,%d0
	jlt .L790
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L790
	move.l 12(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l %d0,12(%sp)
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	lea (12,%sp),%sp
	addq.l #1,st+36
	move.l 4(%sp),%d0
	jra .L784
	.size	send_any, .-send_any
	.align	2
	.type	send, @function
send:
	move.l 4(%sp),%d0
	move.l 8(%sp),%d1
	tst.l rui_quiet
	jne .L796
	move.l %d1,8(%sp)
	move.l %d0,4(%sp)
	jra send_any
.L796:
	clr.l %d0
	rts
	.size	send, .-send
	.align	2
	.type	send3, @function
send3:
	link.w %fp,#-12
	move.l #-260222380,%d0
	move.l %d0,-10(%fp)
	moveq #1,%d0
	pea 10.w
	pea -10(%fp)
	move.b 11(%fp),-6(%fp)
	move.b 15(%fp),-4(%fp)
	move.b 19(%fp),-3(%fp)
	move.b 23(%fp),-2(%fp)
	move.b %d0,-5(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr send
	addq.l #8,%sp
	unlk %fp
	rts
	.size	send3, .-send3
	.align	2
	.type	mr_send, @function
mr_send:
	move.w #13057,%d1
	link.w %fp,#-52
	move.b 11(%fp),-27(%fp)
	movem.l #3084,(%sp)
	move.l 12(%fp),%d2
	move.l #-260222380,%d0
	move.l %d0,-33(%fp)
	move.l 8(%fp),%d3
	add.l %d2,%d3
	move.b %d2,-26(%fp)
	lea (-25,%fp),%a2
	lea mr_vb,%a3
	move.w %d1,-29(%fp)
.L799:
	move.l 8(%fp),%d1
	addq.l #2,%a2
	move.l 16(%fp),%a0
	move.b (%a0,%d1.l),%d0
	moveq #127,%d1
	and.l %d0,%d1
	mvz.b %d0,%d0
	move.b %d1,-2(%a2)
	move.l %d0,-(%sp)
	move.l 8(%fp),-(%sp)
	jsr (%a3)
	addq.l #1,8(%fp)
	addq.l #8,%sp
	move.b %d0,-1(%a2)
	cmp.l 8(%fp),%d3
	jgt .L799
	moveq #-9,%d0
	move.b %d0,-25(%fp,%d2.l*2)
	add.l %d2,%d2
	move.l %d2,%a0
	pea 9(%a0)
	pea -33(%fp)
	jsr send
	movem.l -52(%fp),#3084
	addq.l #8,%sp
	unlk %fp
	rts
	.size	mr_send, .-mr_send
	.align	2
	.type	kit_tick, @function
kit_tick:
	link.w %fp,#-12
	moveq #127,%d0
	and.l -2147457096,%d0
	move.l #-260222380,%a0
	move.l %a0,-8(%fp)
	move.l %d0,-12(%fp)
	move.l #989921527,%d0
	move.l %d0,-4(%fp)
	tst.b mr+19.l
	jne .L802
	mvz.b mr+18,%d0
	cmp.l -12(%fp),%d0
	jeq .L801
.L802:
	pea 8.w
	pea -8(%fp)
	move.b -9(%fp),-2(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L801
	clr.b %d0
	lea (-9,%fp),%a0
	move.b (%a0),mr+18
	move.b %d0,mr+19
	move.w mr+20,%d0
	addq.l #1,%d0
	move.w %d0,mr+20
.L801:
	unlk %fp
	rts
	.size	kit_tick, .-kit_tick
	.align	2
	.type	sq_send2, @function
sq_send2:
	link.w %fp,#-16
	move.l #-260222380,%d0
	move.l %a2,-(%sp)
	move.w #11521,%a2
	move.l %d0,-16(%fp)
	move.b 11(%fp),-10(%fp)
	clr.l %d0
	move.l 12(%fp),%a1
	move.w %a2,-12(%fp)
.L808:
	lea (%a1,%d0.l),%a2
	move.b (%a2),-9(%fp,%d0.l)
	move.l %d0,%a0
	addq.l #1,%d0
	cmp.l 16(%fp),%d0
	jne .L808
	moveq #-9,%d0
	move.b %d0,-8(%fp,%a0.l)
	pea 9(%a0)
	pea -16(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L807
	addq.l #1,sq+456
.L807:
	move.l -20(%fp),%a2
	unlk %fp
	rts
	.size	sq_send2, .-sq_send2
	.align	2
	.type	ms_send, @function
ms_send:
	lea (-44,%sp),%sp
	movem.l #23580,(%sp)
	move.l #ms+88,%d2
	sub.l %a6,%a6
	move.l %d2,%a2
	move.l #-260222380,%d3
	lea (29,%sp),%a3
	lea send,%a4
.L815:
	cmp.l ms+152.l,%a6
	jcc .L821
	move.w #11521,%d0
	move.l %d3,29(%sp)
	moveq #18,%d1
	move.w %d0,33(%sp)
	move.b (%a2),%d0
	move.b %d0,35(%sp)
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jne .L824
	mov3q.l #7,%d0
.L816:
	sub.l %a0,%a0
.L817:
	addq.l #1,%a0
	lea (%a2,%a0.l),%a1
	move.b (%a1),35(%a0,%sp.l)
	cmp.l %a0,%d0
	jne .L817
	moveq #-9,%d0
	move.b %d0,36(%sp,%a0.l)
	pea 8(%a0)
	move.l %a3,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
	tst.l %d0
	jne .L818
.L821:
	move.l ms+152,%a2
	move.l %a6,%d0
	clr.l %d1
.L819:
	cmp.l %a2,%d0
	jcs .L823
	sub.l %a6,%a2
	move.l %a2,ms+152
	movem.l (%sp),#23580
	lea (44,%sp),%sp
	rts
.L824:
	mov3q.l #3,%d0
	jra .L816
.L818:
	addq.l #8,%a2
	addq.l #1,%a6
	addq.l #1,ms+244
	jra .L815
.L823:
	move.l %d0,%d3
	move.l %d2,%a1
	lsl.l #3,%d3
	sub.l %d1,%a1
	sub.l %a0,%a0
.L822:
	lea (%a1,%d1.l),%a3
	addq.l #1,%a0
	move.b (%a3,%d3.l),(%a1)+
	moveq #8,%d4
	cmp.l %a0,%d4
	jne .L822
	addq.l #1,%d0
	subq.l #8,%d1
	jra .L819
	.size	ms_send, .-ms_send
	.align	2
	.type	pj_send, @function
pj_send:
	link.w %fp,#-12
	move.l #-260222380,%d0
	move.l %d2,-(%sp)
	moveq #64,%d2
	move.l %d0,-12(%fp)
	pea 12.w
	move.b 11(%fp),%d0
	pea -12(%fp)
	move.l 16(%fp),%d1
	and.l %d2,%d0
	moveq #63,%d2
	tst.b %d0
	seq %d0
	add.l #76,%d0
	move.b %d0,-8(%fp)
	moveq #1,%d0
	move.b %d0,-7(%fp)
	move.b 11(%fp),%d0
	and.l %d2,%d0
	moveq #127,%d2
	move.b %d0,-6(%fp)
	move.l 12(%fp),%d0
	lsr.l #7,%d0
	and.l %d2,%d0
	moveq #-9,%d2
	move.b %d0,-5(%fp)
	moveq #127,%d0
	and.l 12(%fp),%d0
	move.b %d2,-1(%fp)
	move.b %d0,-4(%fp)
	move.l %d1,%d0
	lsr.l #7,%d0
	move.b %d0,-3(%fp)
	moveq #127,%d0
	and.l %d0,%d1
	move.b %d1,-2(%fp)
	jsr send
	move.l -16(%fp),%d2
	addq.l #8,%sp
	unlk %fp
	rts
	.size	pj_send, .-pj_send
	.align	2
	.type	vo_tick, @function
vo_tick:
	link.w %fp,#-16
	mov3q.l #1,%d1
	move.l %d3,-(%sp)
	move.l vou,%d0
	move.l %d2,-(%sp)
	cmp.l rui_quiet.l,%d1
	jne .L831
	clr.l vo+16
.L831:
	tst.l st
	jeq .L832
	mov3q.l #1,%d2
	cmp.l 1094562388.l,%d2
	jne .L832
	move.l rui_quiet,%a0
	tst.l %a0
	jeq .L833
.L832:
	move.l %d0,vou+4
	mov3q.l #1,vou+32
.L830:
	move.l -24(%fp),%d2
	move.l -20(%fp),%d3
	unlk %fp
	rts
.L833:
	cmp.l vou+4.l,%d0
	jeq .L835
	move.l %d0,vou+4
	mvz.b %d0,%d0
	mov3q.l #4,%d3
	cmp.l %d0,%d3
	jeq .L836
	move.l %d0,vo+16
.L836:
	move.l vo+16,%d0
	tst.l %d0
	jeq .L837
	moveq #29,%d0
.L837:
	move.l #1100784300,%a1
	move.l %d0,vou+16
	move.l (%a1),vou+20
	lea st+968,%a1
	clr.l vou+36
	clr.l vou+32
	move.l (%a1),vou+8
.L835:
	tst.l vo+16
	jeq .L830
	move.l vou+8,%d1
	move.l st+968,%d0
	cmp.l %d1,%d0
	jeq .L838
	mov3q.l #1,%d2
	or.l st+8,%d2
	move.l %d2,vou+36
.L838:
	move.l vou+36,%a1
	tst.l %a1
	jeq .L839
	move.l st+8,%d3
	moveq #79,%d2
	sub.l %a1,%d3
	cmp.l %d3,%d2
	jge .L839
	clr.l vou+36
	clr.l vo+16
	jra .L830
.L839:
	tst.l vou+32
	jne .L840
	cmp.l %d1,%d0
	jeq .L841
.L840:
	moveq #29,%d3
	clr.l vou+32
	move.l #1100784300,%a1
	move.l %d0,vou+8
	move.l %d3,vou+16
	move.l (%a1),vou+20
.L841:
	move.l vo+24,%d0
	cmp.l vou+12.l,%d0
	jeq .L842
	moveq #18,%d0
	or.l %d0,vou+16
	lea vo+24,%a1
	move.l (%a1),vou+12
	lea vo+12,%a1
	move.l (%a1),vou+20
.L842:
	tst.l vo+20
	jeq .L843
	mov3q.l #1,%d0
	or.l %d0,vou+16
	clr.l vo+20
.L843:
	move.l vou+16,%a1
	tst.l %a1
	jeq .L830
	move.l 1100784300,%d0
	move.l %d0,%d2
	sub.l vou+20,%d2
	move.l voice_owner_track+4,%d1
	move.l %d2,-16(%fp)
.L844:
	move.l %a1,%d3
	move.l %a0,%d2
	btst %d2,%d3
	jeq .L845
	lea vo_when,%a1
	mvz.w (%a1,%a0.l*2),%d3
	cmp.l -16(%fp),%d3
	jhi .L830
	cmp.l vo.l,%d1
	jne .L830
	move.l %d0,%a0
	moveq #9,%d2
	sub.l vo+12,%a0
	cmp.l %a0,%d2
	jcc .L830
	cmp.l 1100784300.l,%d0
	jne .L830
	move.l %d0,%a0
	moveq #15,%d2
	moveq #26,%d0
	move.l #-260222380,%d3
	subq.l #1,%a0
	move.l %d3,-11(%fp)
	mov3q.l #2,%d3
	move.w #11521,%a1
	pea 11.w
	pea -11(%fp)
	move.b %d0,-5(%fp)
	move.l %d1,%d0
	lsr.l %d2,%d0
	move.l %d1,%d2
	lsr.l #5,%d2
	move.w %a1,-7(%fp)
	and.l %d3,%d0
	moveq #8,%d3
	and.l %d3,%d2
	moveq #22,%d3
	or.l %d2,%d0
	mov3q.l #1,%d2
	and.l %d1,%d2
	lsr.l %d3,%d1
	moveq #64,%d3
	or.l %d2,%d0
	mov3q.l #4,%d2
	and.l %d2,%d1
	moveq #-9,%d2
	or.l %d1,%d0
	moveq #127,%d1
	move.b %d2,-1(%fp)
	or.l %d3,%d0
	move.b %d0,-4(%fp)
	move.l %a0,%d0
	lsr.l #7,%d0
	and.l %d1,%d0
	move.b %d0,-3(%fp)
	move.l %a0,%d0
	and.l %d1,%d0
	move.b %d0,-2(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jne .L846
	addq.l #1,vou+28
	jra .L830
.L845:
	addq.l #1,%a0
	jra .L844
.L846:
	move.l vou+16,%d1
	moveq #29,%d3
	addq.l #1,vou+24
	cmp.l -16(%fp),%d3
	jcs .L847
	moveq #-2,%d0
.L870:
	and.l %d1,%d0
.L848:
	move.l %d0,vou+16
	jra .L830
.L847:
	moveq #74,%d0
	cmp.l -16(%fp),%d0
	jcs .L849
	moveq #-4,%d0
	jra .L870
.L849:
	move.l -16(%fp),%d2
	cmp.l #149,%d2
	jhi .L850
	moveq #-8,%d0
	jra .L870
.L850:
	move.l -16(%fp),%d3
	moveq #-32,%d0
	and.l %d1,%d0
	cmp.l #374,%d3
	jhi .L848
	moveq #-16,%d0
	jra .L870
	.size	vo_tick, .-vo_tick
	.align	2
	.type	prf_out, @function
prf_out:
	lea (-68,%sp),%sp
	movem.l #19580,(%sp)
	move.l 1100784300,%d4
	move.l %d4,%d1
	sub.l prf+16,%d1
	tst.l prf+8
	jeq .L883
	moveq #12,%d0
.L872:
	cmp.l %d1,%d0
	jhi .L871
	lea prf+40,%a0
#APP
| 8919 "rui.c" 1
	bset.b #0,(%a0)
  sne %d0
| 0 "" 2
#NO_APP
	tst.b %d0
	jne .L871
	move.l prf+4,%d2
	move.l prf+8,%d3
	and.l #4095,%d2
	and.l #4095,%d3
	move.l %d3,%d0
	not.l %d0
#APP
| 8922 "rui.c" 1
	and.l %d0,prf+8
| 0 "" 2
#NO_APP
	move.l %d2,%d0
	not.l %d0
#APP
| 8923 "rui.c" 1
	and.l %d0,prf+4
| 0 "" 2
#NO_APP
	clr.l %d0
	lea (43,%sp),%a0
	lea prf,%a2
.L875:
	btst %d0,%d2
	jeq .L874
	move.l %d0,%d1
	add.l #-1073712450,%d1
	add.l %d1,%d1
	moveq #127,%d6
	addq.l #2,%a0
	move.l %d1,%a3
	move.w (%a3),%a1
	move.l %a1,%d1
	move.l %d1,%d5
	lsr.l #1,%d1
	lsr.l #8,%d5
	move.w %a1,60(%a2,%d0.l*2)
	and.l %d6,%d1
	and.l %d6,%d5
	move.b %d1,-1(%a0)
	move.b %d5,-2(%a0)
.L874:
	addq.l #1,%d0
	moveq #12,%d1
	cmp.l %d0,%d1
	jne .L875
	tst.l -2147422860
	sne %d0
	move.l #-260222380,%d5
	move.l #755046400,%d6
	lea prf+41,%a1
	move.l %d5,32(%sp)
	move.l %d6,36(%sp)
	neg.l %d0
	move.b %d0,prf+41
	move.l %d2,%d0
	lsr.l #7,%d0
	move.b %d0,41(%sp)
	moveq #127,%d0
	and.l %d2,%d0
	move.b (%a1),40(%sp)
	move.b %d0,42(%sp)
	move.b #-9,(%a0)
#APP
| 8933 "rui.c" 1
	move.w %sr,%d0
| 0 "" 2
#NO_APP
	and.l #1792,%d0
	tst.l %d0
	jeq .L876
	addq.l #1,prf+32
.L876:
	tst.l %d2
	jeq .L877
	addq.l #1,%a0
	move.l %sp,%d5
	add.l #32,%d5
	move.l %a0,%a6
	sub.l %d5,%a6
	tst.l 72(%sp)
	jeq .L878
	move.l %a6,-(%sp)
	move.l %d5,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jne .L879
.L880:
	addq.l #1,prf+24
#APP
| 8939 "rui.c" 1
	or.l %d2,prf+4
| 0 "" 2
| 8940 "rui.c" 1
	or.l %d3,prf+8
| 0 "" 2
#NO_APP
	jra .L877
.L883:
	moveq #20,%d0
	jra .L872
.L878:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L880
	tst.l rui_quiet
	jne .L880
	move.l #1094562372,%a2
	tst.l (%a2)
	jne .L880
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jeq .L880
	tst.l (%a2)
	jne .L881
	move.l %a6,%d0
	add.l 1094562392,%d0
	cmp.l #4027,%d0
	jgt .L881
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jne .L882
.L881:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #4,%sp
	jra .L880
.L882:
	move.l %d5,-(%sp)
	move.l %a6,-(%sp)
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	lea (12,%sp),%sp
.L879:
	move.l %d4,prf+16
	addq.l #1,prf+20
	tst.l 72(%sp)
	jne .L877
	addq.l #1,prf+28
.L877:
	clr.b %d1
	move.b %d1,prf+40
.L871:
	movem.l (%sp),#19580
	lea (68,%sp),%sp
	rts
	.size	prf_out, .-prf_out
	.align	2
	.type	prf_tick, @function
prf_tick:
	link.w %fp,#-28
	move.l #1123449124,%a0
	mov3q.l #1,%d1
	movem.l #3076,(%sp)
	move.l prf+48,%d0
	lea prf,%a2
	move.l (%a0),prf+44
	cmp.l rui_quiet.l,%d1
	jne .L898
	clr.l prf
.L898:
	tst.l st
	jeq .L899
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L899
	move.l rui_quiet,%d2
	tst.l %d2
	jeq .L900
.L899:
	move.l %d0,prf+52
	moveq #1,%d0
	move.b %d0,prf+43
.L897:
	movem.l -28(%fp),#3076
	unlk %fp
	rts
.L900:
	cmp.l prf+52.l,%d0
	jeq .L902
	move.l %d0,prf+52
	mvz.b %d0,%d0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jeq .L903
	move.l %d0,(%a2)
.L903:
	tst.l (%a2)
	jeq .L904
	jsr prf_all
	moveq #1,%d0
	mov3q.l #1,-(%sp)
	move.b %d0,prf+42
	jsr prf_every
	addq.l #4,%sp
.L904:
	clr.b %d0
	clr.l prf+124
	lea st+968,%a0
	move.l (%a0),prf+56
	lea prf_kx+16,%a0
	move.b %d0,prf+43
	move.l (%a0),prf+120
.L902:
	tst.l (%a2)
	jeq .L897
	move.l st+968,%d0
	cmp.l prf+56.l,%d0
	jeq .L905
	move.l %d0,prf+56
	mov3q.l #1,%d0
	or.l st+8,%d0
	move.l %d0,prf+124
.L905:
	tst.l prf+124
	jeq .L906
	move.l st+8,%d0
	moveq #79,%d1
	sub.l prf+124,%d0
	cmp.l %d0,%d1
	jge .L906
	clr.l prf+124
	clr.l prf
	jra .L897
.L906:
	tst.b prf+43.l
	jne .L907
	move.l prf_kx+16,%a0
	cmp.l prf+120.l,%a0
	jeq .L908
.L907:
	tst.b prf+43.l
	jne .L920
	moveq #10,%d1
	cmp.l st+956.l,%d1
	scs %d0
	mvs.b %d0,%d0
	neg.l %d0
	move.l %d0,-16(%fp)
.L909:
	clr.b %d0
	lea prf_kx+16,%a0
	move.b %d0,prf+43
	move.l (%a0),prf+120
	jsr prf_all
	moveq #1,%d0
	move.l -16(%fp),-(%sp)
	move.b %d0,prf+42
	jsr prf_every
	addq.l #4,%sp
.L908:
	move.l #-2147457096,%a0
	moveq #127,%d1
	lea prf_look,%a3
	cmp.l (%a0),%d1
	jcs .L910
	move.l (%a0),-(%sp)
	jsr (%a3)
	addq.l #4,%sp
.L910:
	tst.l prf+108
	jeq .L921
	moveq #8,%d0
	subq.l #8,prf+108
	move.l %d0,-16(%fp)
.L912:
	move.l prf+104,%d0
	move.l %d0,%d1
	addq.l #1,%d1
	move.l %d1,prf+104
	moveq #127,%d1
	addq.l #1,%d2
	and.l %d0,%d1
	move.l %d1,-(%sp)
	jsr (%a3)
	addq.l #4,%sp
	cmp.l -16(%fp),%d2
	jne .L912
	move.l prf_kx+12,%a0
	cmp.l prf+112.l,%a0
	jeq .L913
	lea prf_kx+12,%a0
	move.l (%a0),prf+112
	mov3q.l #1,prf+116
.L913:
	tst.l prf+116
	jeq .L914
	move.l 1100784300,%d0
	lea prf_kx,%a0
	sub.l prf_kx+8,%d0
	cmp.l #374,%d0
	jls .L914
	move.l (%a0),%d2
	moveq #127,%d0
	move.l prf_kx+12,%a1
	move.l #-260222380,%d1
	and.l -2147457096,%d0
	move.l %d1,-11(%fp)
	move.w #11521,%d1
	lea prf_num,%a3
	add.l %d0,%a3
	move.b %d0,-4(%fp)
	move.w %d1,-7(%fp)
	moveq #27,%d1
	move.b (%a3),-3(%fp)
	move.b %d1,-5(%fp)
	tst.l -2147422860
	jeq .L922
	moveq #6,%d1
.L915:
	move.b %d1,-2(%fp)
	moveq #-9,%d1
	move.b %d1,-1(%fp)
	cmp.l (%a0),%d2
	jne .L914
	cmp.l prf_kx+12.l,%a1
	jne .L914
	moveq #127,%d1
	and.l -2147457096,%d1
	cmp.l %d0,%d1
	jne .L914
	pea 11.w
	pea -11(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L914
	clr.l prf+116
.L914:
	tst.b prf+42.l
	jeq .L917
	tst.l prf+4
	jne .L917
	move.l 1100784300,%d0
	sub.l prf+16,%d0
	cmp.l #374,%d0
	jls .L917
	clr.b %d0
	move.b %d0,prf+42
	jsr prf_all
.L917:
	move.l prf+4,%d0
	tst.l %d0
	jne .L897
.L919:
	move.l %d0,%d1
	add.l #-1073712450,%d1
	add.l %d1,%d1
	move.l %d1,%a0
	move.w (%a0),%d1
	mvz.w 60(%a2,%d0.l*2),%d2
	mvz.w %d1,%d1
	cmp.l %d1,%d2
	jeq .L918
	movem.l -28(%fp),#3076
	addq.l #1,prf+36
	unlk %fp
	jra prf_all
.L920:
	clr.l -16(%fp)
	jra .L909
.L921:
	mov3q.l #2,-16(%fp)
	jra .L912
.L922:
	moveq #4,%d1
	jra .L915
.L918:
	addq.l #1,%d0
	moveq #12,%d1
	cmp.l %d0,%d1
	jne .L919
	jra .L897
	.size	prf_tick, .-prf_tick
	.align	2
	.type	kq_owed_in.part.0, @function
kq_owed_in.part.0:
	lea (-32,%sp),%sp
	clr.l %d1
	movem.l #3324,(%sp)
	clr.b %d2
	move.l kq_owes,%a0
	mov3q.l #1,%d5
	move.l st+196,%d0
	lea kq_owed,%a2
	lea st,%a3
.L947:
	moveq #15,%d3
	cmp.l %d0,%d3
	jcs .L962
	moveq #31,%d6
	and.l %d1,%d6
	move.l %d5,%d7
	move.l %d1,%d3
	lsr.l #5,%d3
	move.l (%a2,%d3.l*4),%d4
	lsl.l %d6,%d7
	move.l %d7,%d6
	and.l %d4,%d6
	tst.l %d6
	jeq .L948
	move.l %d7,%d2
	not.l %d2
	and.l %d4,%d2
	move.l %d0,%a1
	subq.l #1,%a0
	lea (82,%a1),%a1
	move.b %d1,(%a3,%a1.l*2)
	lea (%a3,%d0.l*2),%a1
	addq.l #1,%d0
	move.l %d2,(%a2,%d3.l*4)
	clr.b %d2
	move.b %d2,165(%a1)
	moveq #1,%d2
.L948:
	addq.l #1,%d1
	cmp.l #256,%d1
	jne .L947
.L962:
	tst.b %d2
	jeq .L946
	move.l %a0,kq_owes
	move.l %d0,st+196
.L946:
	movem.l (%sp),#3324
	lea (32,%sp),%sp
	rts
	.size	kq_owed_in.part.0, .-kq_owed_in.part.0
	.align	2
	.type	lp_other, @function
lp_other:
	tst.b lp.l
	jeq .L963
	mvz.b lp+1,%d1
	mvz.b 7(%sp),%d0
	cmp.l %d1,%d0
	jeq .L963
	clr.b %d0
	addq.l #1,lp+48
	move.b %d0,lp
	moveq #1,%d0
	move.b %d0,lp+44
.L963:
	rts
	.size	lp_other, .-lp_other
	.align	2
	.type	ovl_pub, @function
ovl_pub:
	move.l #1397119061,%d0
	cmp.l 1075551828.l,%d0
	jne .L965
	move.l st+4,%d0
	or.l st+972,%d0
	move.l %d0,sfu_p+4704
.L965:
	rts
	.size	ovl_pub, .-ovl_pub
	.align	2
	.type	splash_end, @function
splash_end:
	tst.l st+972
	jeq .L967
	clr.l st+972
	jsr ovl_pub
	moveq #1,%d0
	lea (8,%sp),%a0
	move.l (%a0),st+988
	move.l 4(%sp),%a0
	move.b %d0,32(%a0)
.L967:
	rts
	.size	splash_end, .-splash_end
	.align	2
	.type	isr_send_any.part.0, @function
isr_send_any.part.0:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	pea 1280.w
	jsr ipl_raise
	addq.l #4,%sp
	move.l %d0,%d2
	tst.l 1123449384
	jeq .L970
.L972:
#APP
| 2446 "rui.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	addq.l #1,sq+388
	clr.l %d0
	jra .L969
.L970:
	tst.l 1094562372
	jne .L972
	move.l 16(%sp),%d0
	add.l 1094562392,%d0
	cmp.l #3800,%d0
	jgt .L972
	mov3q.l #2,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L972
	move.l 12(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l %d0,12(%sp)
	jsr 1073752544
#APP
| 2446 "rui.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	addq.l #8,%sp
	move.l 4(%sp),%d0
.L969:
	move.l (%sp)+,%d2
	addq.l #4,%sp
	rts
	.size	isr_send_any.part.0, .-isr_send_any.part.0
	.align	2
	.type	ed_queue_pat, @function
ed_queue_pat:
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.l 16(%sp),%a1
	move.l 28(%sp),%d1
	addq.l #1,ed+208
	mov3q.l #1,ed+504
	tst.l sq
	jeq .L976
	move.l ed+192,%d0
	move.l %d0,%a0
	moveq #23,%d2
	sub.l ed+196,%a0
	cmp.l %a0,%d2
	jcc .L978
	addq.l #1,ed+200
.L976:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L978:
	move.l %d0,%d3
	moveq #24,%d4
	remu.l %d4,%d2:%d3
	move.w %a1,%d3
	mov3q.l #4,%d4
	move.l %d2,%d0
	lsl.l #3,%d0
	move.l %d0,%a0
	moveq #127,%d0
	and.l 32(%sp),%d0
	add.l #ed,%a0
	move.b %d3,(%a0)
	move.b %d0,1(%a0)
	cmp.l %a1,%d4
	jcc .L979
	lea (-16,%a1),%a1
	mov3q.l #1,%d0
	cmp.l %a1,%d0
	jcc .L979
	move.l #1093765506,%a1
	moveq #11,%d2
	mvz.b (%a1),%d0
	cmp.l %d0,%d2
	jcc .L980
.L979:
	moveq #127,%d0
.L981:
	move.b %d0,2(%a0)
	tst.l 20(%sp)
	sne %d0
	moveq #127,%d3
	moveq #14,%d4
	move.b 27(%sp),4(%a0)
	neg.l %d0
	move.b %d0,3(%a0)
	moveq #127,%d0
	and.l %d1,%d0
	move.b %d0,5(%a0)
	move.l %d1,%d0
	lsr.l #7,%d0
	lsr.l %d4,%d1
	and.l %d3,%d0
	move.b %d1,7(%a0)
	move.b %d0,6(%a0)
	addq.l #1,ed+192
	jra .L976
.L980:
	move.b (%a1),%d0
	jra .L981
	.size	ed_queue_pat, .-ed_queue_pat
	.align	2
	.type	ls_close, @function
ls_close:
	lea ls,%a0
	tst.b ls.l
	jeq .L985
	clr.b %d0
	mvz.b ls+129,%d1
	clr.l ls+40
	addq.l #1,ls+84
	clr.l ls_smpl
	move.b %d0,ls
	mvz.b 7(%sp),%d0
	addq.l #1,104(%a0,%d0.l*4)
	lea st,%a0
	clr.l 96(%a0,%d1.l*4)
	move.l %d0,-(%sp)
	clr.l -(%sp)
	clr.l st+124
	jsr ls_queue
	addq.l #8,%sp
.L985:
	rts
	.size	ls_close, .-ls_close
	.align	2
	.type	key_owner.part.0, @function
key_owner.part.0:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d0
	tst.b lp.l
	jeq .L988
	move.l %d0,%d1
	mov3q.l #5,%d2
	add.l #-48,%d1
	cmp.l %d1,%d2
	jcs .L989
.L991:
	clr.l %d0
.L987:
	move.l (%sp)+,%d2
	rts
.L989:
	moveq #16,%d1
	cmp.l %d0,%d1
	jeq .L991
.L988:
	tst.l mask_set
	jeq .L992
	move.l %d0,%d1
	lsr.l #5,%d1
	lea mask_keys,%a0
	move.l (%a0,%d1.l*4),%a0
	moveq #31,%d1
	and.l %d0,%d1
	move.l %a0,%d2
	btst %d1,%d2
	jeq .L991
.L992:
	cmp.l #128,%d0
	jne .L993
	mov3q.l #2,%d0
	jra .L987
.L993:
	mov3q.l #1,%d0
	jra .L987
	.size	key_owner.part.0, .-key_owner.part.0
	.align	2
	.type	ms_push, @function
ms_push:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	moveq #19,%d2
	move.l 12(%sp),%a1
	move.l ms+152,%d1
	mvz.b (%a1),%d0
	cmp.l %d0,%d2
	jne .L1008
	tst.b 1(%a1)
	jeq .L1009
.L1008:
	mov3q.l #7,%d0
.L1004:
	cmp.l %d1,%d0
	jhi .L1005
	addq.l #1,ms+156
.L1003:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L1009:
	moveq #8,%d0
	jra .L1004
.L1005:
	move.l %d1,%d0
	lsl.l #3,%d0
	move.l %d0,%a0
	clr.l %d0
	add.l #ms,%a0
.L1007:
	lea (%a1,%d0.l),%a2
	moveq #8,%d2
	move.b (%a2),88(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d2
	jne .L1007
	addq.l #1,%d1
	move.l %d1,ms+152
	jra .L1003
	.size	ms_push, .-ms_push
	.align	2
	.type	ms_acc_out, @function
ms_acc_out:
	link.w %fp,#-12
	move.l ms+76,%a1
	move.l %d2,-(%sp)
	tst.l %a1
	jeq .L1015
	moveq #16,%d1
.L1012:
	tst.l ms+60
	jeq .L1011
	move.l ms+84,%a0
	move.l %a0,%d0
	divs.l %d1,%d0
	moveq #63,%d2
	cmp.l %d0,%d2
	jlt .L1016
	moveq #-63,%d2
	cmp.l %d0,%d2
	jgt .L1017
	tst.l %d0
	jeq .L1011
.L1014:
	mov3q.l #6,%d2
	cmp.l ms+152.l,%d2
	jcs .L1011
	muls.l %d0,%d1
	move.w %a1,%d2
	sub.l %d1,%a0
	moveq #18,%d1
	move.l %a0,ms+84
	lea ms+71,%a0
	move.b %d2,-3(%fp)
	moveq #127,%d2
	move.b (%a0),-6(%fp)
	lea ms+75,%a0
	move.b (%a0),-5(%fp)
	pea -8(%fp)
	move.b %d1,-8(%fp)
	move.l ms+64,%d1
	subq.l #1,%d1
	move.b %d1,-7(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-4(%fp)
	move.l ms+80,%d0
	move.l %d0,%d1
	lsr.l #7,%d1
	and.l %d2,%d0
	and.l %d2,%d1
	move.b %d0,-1(%fp)
	move.b %d1,-2(%fp)
	jsr ms_push
	addq.l #1,ms+240
	addq.l #4,%sp
.L1011:
	move.l -16(%fp),%d2
	unlk %fp
	rts
.L1015:
	mvz.w #256,%d1
	jra .L1012
.L1016:
	moveq #63,%d0
	jra .L1014
.L1017:
	moveq #-63,%d0
	jra .L1014
	.size	ms_acc_out, .-ms_acc_out
	.align	2
	.type	ms_ev, @function
ms_ev:
	moveq #19,%d0
	link.w %fp,#-8
	move.b 11(%fp),-7(%fp)
	move.b 15(%fp),-6(%fp)
	move.b 19(%fp),-5(%fp)
	clr.l -4(%fp)
	move.b %d0,-8(%fp)
	jsr ms_acc_out
	pea -8(%fp)
	jsr ms_push
	addq.l #4,%sp
	unlk %fp
	rts
	.size	ms_ev, .-ms_ev
	.align	2
	.type	ms_acc_drop, @function
ms_acc_drop:
	move.l %d2,-(%sp)
	tst.l ms+60
	jeq .L1022
	move.l ms+84,%d0
	tst.l ms+76
	jeq .L1025
	moveq #16,%d1
.L1024:
	divs.l %d1,%d0
	tst.l %d0
	jeq .L1022
	addq.l #1,ms+156
.L1022:
	move.l (%sp)+,%d2
	rts
.L1025:
	mvz.w #256,%d1
	jra .L1024
	.size	ms_acc_drop, .-ms_acc_drop
	.align	2
	.type	pmo_word_ok, @function
pmo_word_ok:
	move.l %d2,-(%sp)
	moveq #12,%d2
	move.l 8(%sp),%d0
	move.l 12(%sp),%d1
	cmp.l %d0,%d2
	jcc .L1030
.L1033:
	clr.l %d0
.L1029:
	move.l (%sp)+,%d2
	rts
.L1030:
	move.l %d1,%a0
	moveq #40,%d2
	subq.l #1,%a0
	cmp.l %a0,%d2
	jcs .L1032
	mov3q.l #4,%d2
	cmp.l %d1,%d2
	jeq .L1033
	moveq #12,%d2
	cmp.l %d0,%d2
	jne .L1035
	moveq #29,%d0
	cmp.l %d1,%d0
	jeq .L1033
	moveq #37,%d2
	cmp.l %d1,%d2
	scc %d1
	mvs.b %d1,%d0
.L1046:
	neg.l %d0
	jra .L1029
.L1032:
	move.l %d1,%a0
	mov3q.l #7,%d2
	lea (-48,%a0),%a0
	cmp.l %a0,%d2
	jcs .L1034
	moveq #12,%d1
	cmp.l %d0,%d1
	jeq .L1033
	mov3q.l #4,%d2
	cmp.l 16(%sp),%d2
	seq %d0
.L1045:
	mvs.b %d0,%d0
	jra .L1046
.L1034:
	moveq #56,%d2
	cmp.l %d1,%d2
	jne .L1033
	moveq #12,%d1
	cmp.l %d0,%d1
	sne %d0
	jra .L1045
.L1035:
	mov3q.l #1,%d0
	jra .L1029
	.size	pmo_word_ok, .-pmo_word_ok
	.align	2
	.type	pmo_get, @function
pmo_get:
	lea (-24,%sp),%sp
	movem.l #1148,(%sp)
	move.l 28(%sp),%d4
	move.l %d4,%d3
	lsl.l #6,%d3
	lea pmo,%a1
	move.l 32(%sp),%d6
	lea (%a1,%d3.l),%a0
	add.l %d6,%a0
	mvz.b 584(%a0),%d0
	tst.l %d0
	jne .L1048
	clr.b %d1
	move.l pmo+104,%d5
	move.l pmo+9096,%d0
	lea pmo+9100,%a0
.L1049:
	tst.l %d0
	jne .L1051
	tst.b %d1
	jeq .L1052
	clr.l pmo+9096
.L1052:
	moveq #127,%d0
	cmp.l %d5,%d0
	jcc .L1058
	clr.l %d0
	jra .L1047
.L1048:
	mulu.w #44,%d0
	add.l #pmo+3420,%d0
.L1047:
	movem.l (%sp),#1148
	lea (24,%sp),%sp
	rts
.L1051:
	subq.l #1,%d0
	moveq #1,%d1
	mvz.b (%a0,%d0.l),%d2
	cmp.l %d2,%d5
	jls .L1049
	move.l %d0,pmo+9096
	add.l %a1,%d0
	move.l %d0,%a0
	mvz.b 9100(%a0),%d2
	jra .L1056
.L1058:
	move.l %d5,%d2
.L1056:
	moveq #44,%d1
	muls.l %d2,%d1
	move.w %d2,%d0
	move.l %d6,%a2
	addq.l #1,(%a1)
	lea (%a1,%d1.l),%a0
	move.l %d4,%d1
	addq.l #1,%d1
	move.b %d1,3464(%a0)
	clr.w %d1
	mulu.w #42,%d4
	mulu.w #44,%d0
	move.b %d6,3465(%a0)
	clr.l 3500(%a0)
	clr.l 3492(%a0)
	clr.l 3488(%a0)
	clr.l 3480(%a0)
	clr.l 3476(%a0)
	clr.l 3468(%a0)
	add.l #pmo+3464,%d0
	lea 26(%a2,%d4.l),%a2
	move.w %d1,3466(%a0)
	moveq #12,%d1
	muls.l %d2,%d1
	addq.l #1,%d2
	move.l %a2,3504(%a0)
	move.l %d1,%a0
	add.l #pmo+10108,%a0
	clr.l (%a0)
	lea (%a1,%d3.l),%a0
	add.l %d6,%a0
	move.b %d2,584(%a0)
	cmp.l %d5,%d2
	jls .L1047
	move.l %d2,pmo+104
	jra .L1047
	.size	pmo_get, .-pmo_get
	.align	2
	.type	pmf_new, @function
pmf_new:
	lea (-16,%sp),%sp
	movem.l #7172,(%sp)
	lea pmf,%a3
	move.l 20(%sp),%a4
	move.b (%a3),%d2
	mvz.b %d2,%d0
	lsr.l #4,%d0
	jeq .L1064
.L1066:
	clr.l %d0
.L1063:
	movem.l (%sp),#7172
	lea (16,%sp),%sp
	rts
.L1064:
	move.b 1(%a4),%d0
	moveq #63,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	mvz.b (%a4),%d0
	move.l %d0,-(%sp)
	jsr pmo_get
	addq.l #8,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L1066
	mvz.b 3(%a4),%d0
	moveq #10,%d1
	move.l %d0,-(%sp)
	move.l 32(%sp),%d0
	lsl.l %d1,%d0
	move.l %d0,-(%sp)
	move.l %a2,-(%sp)
	jsr pmo_off
	lea (12,%sp),%sp
	move.l %a2,%d0
	sub.l #pmo+3464,%d0
	asr.l #2,%d0
	move.l #-1171354717,%d1
	lea pmf+16,%a1
	muls.l %d1,%d0
.L1067:
	tst.w (%a1)
	jne .L1068
.L1071:
	move.b %d2,%d1
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #4,%d1
	move.l %d1,%a0
	add.l #pmf+16,%a0
.L1069:
	cmp.l %a1,%a0
	jcc .L1072
	move.b %d0,3(%a1)
	move.w 26(%sp),(%a1)
	addq.l #1,%d2
	move.b %d2,(%a3)
	mov3q.l #1,%d0
	move.b 2(%a2),2(%a1)
	move.l 4(%a2),4(%a1)
	move.l 8(%a2),8(%a1)
	move.l 12(%a2),12(%a1)
	jra .L1063
.L1068:
	mvz.b 3(%a1),%d1
	cmp.l %d1,%d0
	jls .L1071
	lea (16,%a1),%a1
	jra .L1067
.L1072:
	move.l (%a0),16(%a0)
	move.l 4(%a0),20(%a0)
	move.l 8(%a0),24(%a0)
	move.l 12(%a0),28(%a0)
	lea (-16,%a0),%a0
	jra .L1069
	.size	pmf_new, .-pmf_new
	.align	2
	.type	lm_send, @function
lm_send:
	subq.l #4,%sp
	move.l %a2,-(%sp)
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L1077
	tst.l rui_quiet
	jne .L1077
	move.l #1094562372,%a2
	tst.l (%a2)
	jne .L1077
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jeq .L1076
	tst.l (%a2)
	jeq .L1079
.L1080:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #4,%sp
.L1077:
	clr.l %d0
.L1076:
	move.l (%sp)+,%a2
	addq.l #4,%sp
	rts
.L1079:
	move.l 16(%sp),%d0
	add.l 1094562392,%d0
	cmp.l #4027,%d0
	jgt .L1080
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L1080
	move.l 12(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l %d0,12(%sp)
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	lea (12,%sp),%sp
	addq.l #1,lm+96
	move.l 4(%sp),%d0
	jra .L1076
	.size	lm_send, .-lm_send
	.align	2
	.type	ui_account, @function
ui_account:
	move.l 4(%sp),%d0
	move.l 8(%sp),%d1
	addq.l #1,st+336
	add.l %d0,st+328
	cmp.l st+332.l,%d0
	jls .L1088
	move.l %d0,st+332
.L1088:
	cmp.l 1100784300.l,%d1
	jeq .L1089
	addq.l #1,ui_clean+12
.L1087:
	rts
.L1089:
	add.l %d0,ui_clean
	addq.l #1,ui_clean+8
	cmp.l ui_clean+4.l,%d0
	jls .L1087
	move.l %d0,ui_clean+4
	jra .L1087
	.size	ui_account, .-ui_account
	.align	2
	.type	pj_push, @function
pj_push:
	lea (-16,%sp),%sp
	movem.l #1052,(%sp)
	move.l 24(%sp),%d1
	move.l 28(%sp),%a1
	lea pj,%a2
#APP
| 7140 "rui.c" 1
	tas pj+136
	smi %d2
| 0 "" 2
#NO_APP
	tst.b %d2
	jeq .L1092
	addq.l #1,pj+156
.L1091:
	movem.l (%sp),#1052
	lea (16,%sp),%sp
	rts
.L1092:
	move.l (%a2),%d3
	move.l %d3,%d0
	sub.l pj+4,%d0
	lsr.l #5,%d0
	jeq .L1094
	addq.l #1,pj+156
.L1095:
	clr.b %d0
	move.b %d0,pj+136
	jra .L1091
.L1094:
	moveq #31,%d0
	and.l %d3,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #pj+8,%a0
	move.b 23(%sp),(%a0)
	moveq #127,%d0
	cmp.l %d1,%d0
	jcs .L1098
	move.l %d1,%d0
	addq.l #1,%d0
.L1096:
	move.b %d0,1(%a0)
	moveq #127,%d4
	cmp.l %a1,%d4
	jcs .L1097
	move.l %a1,%d2
	addq.l #1,%d2
.L1097:
	move.b %d2,2(%a0)
	addq.l #1,%d3
	move.l %d3,(%a2)
	jra .L1095
.L1098:
	clr.b %d0
	jra .L1096
	.size	pj_push, .-pj_push
	.align	2
	.type	sw_nack, @function
sw_nack:
	move.l 12(%sp),-(%sp)
	move.l 12(%sp),-(%sp)
	move.l 12(%sp),-(%sp)
	jsr sw_head
	lea (31,%sp),%a0
	moveq #103,%d0
	move.b (%a0),sw+353
	lea (12,%sp),%sp
	cmp.l 4(%sp),%d0
	jne .L1100
	moveq #-9,%d0
	move.b %d0,sw+354
	moveq #11,%d0
.L1101:
	move.l %d0,sw+48
	clr.l sw+24
	addq.l #1,sw+60
	mov3q.l #1,%d0
	cmp.l 8(%sp),%d0
	jne .L1099
	addq.l #1,sw+64
.L1099:
	rts
.L1100:
	moveq #-9,%d0
	move.b %d0,sw+353
	moveq #10,%d0
	jra .L1101
	.size	sw_nack, .-sw_nack
	.align	2
	.type	lf2_words, @function
lf2_words:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l 16(%sp),%a0
	clr.l %d1
.L1107:
	move.l 12(%sp),%a1
	move.b (%a1,%d1.l),%d0
	jpl .L1104
.L1106:
	clr.l %d0
.L1103:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L1104:
	move.l 12(%sp),%a2
	move.b 1(%a2,%d1.l),%d2
	jmi .L1106
	ext.w %d2
	ext.w %d0
	move.w %d2,%a1
	lsl.l #7,%d0
	move.l %a1,%d2
	or.l %d2,%d0
	add.l %d0,%d0
	move.w %d0,(%a0,%d1.l)
	addq.l #2,%d1
	moveq #16,%d0
	cmp.l %d1,%d0
	jne .L1107
	mvz.b (%a0),%d0
	moveq #23,%d1
	cmp.l %d0,%d1
	jcs .L1106
	mvz.b 2(%a0),%d0
	mov3q.l #6,%d2
	cmp.l %d0,%d2
	jcs .L1106
	mvz.b 4(%a0),%d0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jcs .L1106
	mvz.b 6(%a0),%d0
	moveq #41,%d2
	cmp.l %d0,%d2
	jcc .L1108
	moveq #127,%d1
	cmp.l %d0,%d1
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L1103
.L1108:
	mov3q.l #1,%d0
	jra .L1103
	.size	lf2_words, .-lf2_words
	.align	2
	.type	lf2_cmd, @function
lf2_cmd:
	link.w %fp,#-56
	move.l 12(%fp),%d0
	mov3q.l #2,%d1
	movem.l #15612,(%sp)
	cmp.l %d0,%d1
	jne .L1111
	move.l 8(%fp),%a0
	tst.b 1(%a0)
	jeq .L1112
.L1113:
	mov3q.l #1,%d0
.L1117:
	addq.l #1,lf2+72
.L1110:
	movem.l -56(%fp),#15612
	unlk %fp
	rts
.L1111:
	moveq #20,%d1
	cmp.l %d0,%d1
	jne .L1114
	move.l 8(%fp),%a0
	mvz.b 1(%a0),%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L1115
	tst.b 2(%a0)
	jlt .L1113
	move.l 8(%fp),%a0
	moveq #12,%d1
	mvz.b 3(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1113
	pea -16(%fp)
	pea 4(%a0)
	jsr lf2_words
	mov3q.l #1,%d2
	addq.l #8,%sp
	eor.l %d2,%d0
.L1118:
	tst.l %d0
	jne .L1117
.L1112:
	lea lf2,%a2
	tst.b (%a2)
	jeq .L1123
	tst.b fxg+4.l
	jne .L1124
.L1123:
	mov3q.l #2,%d0
	jra .L1117
.L1114:
	mov3q.l #4,%d3
	cmp.l %d0,%d3
	jge .L1113
.L1115:
	move.l 8(%fp),%a0
	mvz.b 1(%a0),%d1
	subq.l #2,%d1
	tst.l %d1
	jne .L1113
	tst.b 2(%a0)
	jlt .L1113
	move.b 3(%a0),%d1
	jmi .L1113
	mvz.b 4(%a0),%d2
	moveq #63,%d3
	cmp.l %d2,%d3
	jcs .L1113
	lsl.l #7,%d2
	mvz.b %d1,%d1
	clr.l %d3
	or.l %d1,%d2
.L1119:
	tst.l %d2
	jne .L1120
	move.l %d3,%d1
	lsl.l #4,%d1
	addq.l #5,%d1
	cmp.l %d1,%d0
	jne .L1113
	move.l 8(%fp),%d4
	move.l %fp,%d5
	addq.l #5,%d4
	clr.l %d0
	add.l #-16,%d5
	lea lf2_words,%a2
.L1121:
	cmp.l %d2,%d3
	jeq .L1118
	tst.l %d0
	jne .L1117
	move.l %d5,-(%sp)
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #1,%d2
	add.l #16,%d4
	addq.l #8,%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
	jra .L1121
.L1120:
	mov3q.l #1,%d1
	and.l %d2,%d1
	lsr.l #1,%d2
	add.l %d1,%d3
	jra .L1119
.L1124:
	addq.l #1,lf2+4
	move.l 8(%fp),%a0
	move.b 1(%a0),%d0
	jne .L1126
	mvz.w #128,%d0
	lea lf2+160,%a0
.L1127:
	clr.w (%a0)+
	subq.l #1,%d0
	tst.l %d0
	jne .L1127
.L1128:
	addq.l #1,lf2+4
	lea pmo+68,%a0
	move.l (%a0),lf2+40
	lea pmo+72,%a1
	move.l (%a1),lf2+44
	move.l 8(%fp),%a0
	tst.b 1(%a0)
	sne %d0
	addq.l #1,lf2+64
	neg.l %d0
	move.b %d0,lf2+2
	moveq #1,%d0
	move.b %d0,hook_gate
	clr.l %d0
	jra .L1110
.L1126:
	mvz.b %d0,%d0
	move.l 8(%fp),%a1
	subq.l #1,%d0
	mvz.b 3(%a1),%d3
	mvz.b 2(%a1),%d2
	tst.l %d0
	jne .L1129
	lea (-16,%fp),%a3
	move.l %a3,-(%sp)
	pea 4(%a1)
	jsr lf2_words
	move.w %d2,%d0
	addq.l #8,%sp
	mulu.w #13,%d0
	add.l %d3,%d0
	lsl.l #4,%d0
	move.l %d0,%a0
	clr.l %d0
	add.l #lf2+416,%a0
.L1130:
	lea (%a3,%d0.l),%a1
	moveq #16,%d1
	move.w (%a1),(%a0,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d1
	jne .L1130
	mov3q.l #1,%d0
	lsl.l %d3,%d0
	add.l #80,%d2
	move.w (%a2,%d2.l*2),%d3
	moveq #41,%d4
	move.w %d0,%d1
	not.l %d0
	and.l %d3,%d0
	mvz.b -10(%fp),%d3
	cmp.l %d3,%d4
	jcc .L1131
	clr.w %d1
.L1131:
	or.l %d1,%d0
	move.w %d0,(%a2,%d2.l*2)
	jra .L1128
.L1129:
	move.l 8(%fp),%a0
	clr.l %d6
	move.w %d2,%d0
	lea (-16,%fp),%a5
	mov3q.l #1,%d5
	mvz.b 4(%a0),%d4
	lea lf2_words,%a4
	lsl.l #7,%d4
	mulu.w #208,%d0
	or.l %d3,%d4
	move.l %d0,%a3
	clr.l %d3
	add.l #lf2+416,%a3
	clr.l %d0
.L1134:
	btst %d3,%d4
	jeq .L1132
	move.l %d0,%d7
	addq.l #1,%d7
	lsl.l #4,%d0
	move.l 8(%fp),%a1
	move.l %a5,-(%sp)
	pea 5(%a1,%d0.l)
	jsr (%a4)
	addq.l #8,%sp
	sub.l %a0,%a0
.L1133:
	lea (%a5,%a0.l),%a1
	moveq #16,%d0
	move.w (%a1),(%a3,%a0.l)
	addq.l #2,%a0
	cmp.l %a0,%d0
	jne .L1133
	mvz.b -10(%fp),%d0
	moveq #41,%d1
	cmp.l %d0,%d1
	jcs .L1135
	move.l %d5,%d0
	lsl.l %d3,%d0
	or.l %d0,%d6
.L1135:
	move.l %d7,%d0
.L1132:
	addq.l #1,%d3
	lea (16,%a3),%a3
	moveq #13,%d1
	cmp.l %d3,%d1
	jne .L1134
	add.l #80,%d2
	move.w %d6,(%a2,%d2.l*2)
	jra .L1128
	.size	lf2_cmd, .-lf2_cmd
	.align	2
	.type	led_restore, @function
led_restore:
	tst.b ov_on.l
	jeq .L1146
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L1148
	addq.l #1,st+1018
.L1146:
	rts
.L1148:
	clr.b %d0
	move.b %d0,ov_on
	jsr led_stock
	move.l #1100088672,-(%sp)
	jsr 1073746414
	addq.l #4,%sp
	move.l st+8,%d0
	addq.l #4,%d0
	tst.l %d0
	jne .L1149
	mov3q.l #1,%d0
.L1149:
	move.l %d0,led_again
	addq.l #1,st+1014
	jra .L1146
	.size	led_restore, .-led_restore
	.align	2
	.type	led_again_tick, @function
led_again_tick:
	move.l led_again,%d0
	tst.l %d0
	jeq .L1153
	tst.b ov_on.l
	jne .L1153
	move.l st+8,%d1
	sub.l %d0,%d1
	jmi .L1153
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L1155
	addq.l #1,st+1018
.L1153:
	rts
.L1155:
	jsr led_stock
	move.l #1100088672,-(%sp)
	jsr 1073746414
	clr.l led_again
	addq.l #4,%sp
	jra .L1153
	.size	led_again_tick, .-led_again_tick
	.align	2
	.type	sw_tick, @function
sw_tick:
	link.w %fp,#-112
	lea sw,%a0
	movem.l #15612,(%sp)
	move.l (%a0),%d1
	move.l -66650100,%d2
	move.l %d2,-44(%fp)
	tst.l st
	jeq .L1160
	mov3q.l #1,%d5
	cmp.l 1094562388.l,%d5
	jne .L1160
	tst.l st+968
	jeq .L1160
	tst.l rui_quiet
	jeq .L1161
.L1160:
	move.l %d1,sw+20
	clr.l sw+24
	clr.l sw+48
.L1159:
	movem.l -112(%fp),#15612
	unlk %fp
	rts
.L1161:
	move.l 1079807120,%d6
	move.l %d6,-60(%fp)
	cmp.l sw+20.l,%d1
	jeq .L1163
	move.l sw+16,%a1
	clr.l %d0
	lea sw+4,%a2
.L1164:
	cmp.l %d0,%a1
	jeq .L1165
	moveq #12,%d2
	cmp.l %d0,%d2
	jne .L1166
.L1165:
	cmp.l (%a0),%d1
	jne .L1159
	move.l sw+24,%d0
	move.l %d1,sw+20
	or.l sw+48,%d0
	jeq .L1167
	addq.l #1,sw+76
.L1167:
	mvz.b -12(%fp),%d0
	move.b -10(%fp),%d5
	mvz.b -11(%fp),%d6
	clr.l sw+24
	moveq #102,%d7
	clr.l sw+48
	cmp.l %d0,%d7
	jne .L1168
	tst.b %d5
	jeq .L1169
	move.b -9(%fp),%d0
	move.l %d0,%d1
	subq.l #1,%d1
	mvz.b %d1,%d1
	lsr.l #4,%d1
	jne .L1169
	mvz.b %d5,%d5
	mvz.b %d0,%d1
	add.l %d5,%d1
	cmp.l #128,%d1
	jle .L1170
.L1169:
	clr.l -(%sp)
	move.l %d6,-(%sp)
	mov3q.l #2,-(%sp)
	pea 102.w
.L1244:
	jsr sw_nack
.L1243:
	lea (16,%sp),%sp
	jra .L1163
.L1166:
	lea (%a2,%d0.l),%a3
	addq.l #1,%d0
	move.b (%a3),-13(%fp,%d0.l)
	jra .L1164
.L1170:
	mvs.b %d0,%d0
	moveq #102,%d7
	move.l %d7,sw+24
	move.l %d6,sw+28
	move.l %d5,sw+36
	move.l %d0,sw+40
	clr.l sw+32
	clr.l sw+44
	clr.l sw+960
	mov3q.l #-1,sw+964
	jsr sw_gen
	lea sw+972,%a0
	move.l (%a0),sw+984
.L1163:
	moveq #102,%d6
	cmp.l sw+24.l,%d6
	jne .L1180
	tst.l -60(%fp)
	jeq .L1181
	mov3q.l #2,%d7
	or.l %d7,sw+32
.L1181:
	clr.l %d2
	lea sw_crct,%a2
	jra .L1203
.L1168:
	mvz.b %d5,%d1
	move.l %d1,-56(%fp)
	tst.l -60(%fp)
	jeq .L1171
	move.l %d1,-(%sp)
	move.l %d6,-(%sp)
	mov3q.l #1,-(%sp)
.L1245:
	pea 103.w
	jra .L1244
.L1171:
	move.b -4(%fp),%d2
	move.b -9(%fp),%d7
	move.b -5(%fp),%d0
	move.b -3(%fp),%d4
	move.b -8(%fp),%d3
	clr.l -16(%fp)
	moveq #126,%d1
	move.w %d2,%a4
	move.w %d7,%a3
	move.w %d0,%a2
	move.l -56(%fp),%d0
	subq.l #1,%d0
	move.b -7(%fp),%d2
	move.b -6(%fp),%d7
	cmp.l %d0,%d1
	jcs .L1172
	pea -16(%fp)
	move.l -56(%fp),-(%sp)
	jsr sw_slot
	addq.l #8,%sp
	move.l %d0,%a5
	tst.l %d0
	jne .L1173
.L1172:
	move.l -56(%fp),-(%sp)
	move.l %d6,-(%sp)
	mov3q.l #2,-(%sp)
	jra .L1245
.L1173:
	move.w %a4,%d1
	mvz.b %d4,%d4
	lsl.l #7,%d4
	mvz.b %d1,%d0
	or.l %d0,%d4
	move.l %d4,%d0
	subq.l #1,%d0
	lsr.l #8,%d0
	jne .L1175
	mvz.b %d3,%d3
	mvz.b %d2,%d2
	moveq #14,%d0
	move.w %a3,%d1
	lsl.l #7,%d3
	lsl.l %d0,%d2
	mvz.b %d7,%d7
	mvz.b %d1,%d0
	moveq #28,%d1
	or.l %d3,%d2
	or.l %d0,%d2
	moveq #21,%d0
	lsl.l %d0,%d7
	move.l %a2,%d0
	lsl.l %d1,%d0
	or.l %d7,%d2
	or.l %d0,%d2
	move.l -16(%fp),%d0
	cmp.l %d0,%d2
	jcc .L1175
	sub.l %d2,%d0
	cmp.l %d4,%d0
	jcc .L1176
.L1175:
	move.l -56(%fp),-(%sp)
	move.l %d6,-(%sp)
	mov3q.l #3,-(%sp)
	jra .L1245
.L1176:
	move.l %d6,-(%sp)
	clr.l -(%sp)
	pea 103.w
	jsr sw_head
	move.l %d2,-(%sp)
	pea sw+354
	mov3q.l #-1,%d3
	move.b %d5,sw+353
	jsr sw_w
	lea (20,%sp),%sp
	add.l %d2,%d2
	lea sw_crct,%a3
	sub.l %a1,%a1
	move.l %d0,%a0
	moveq #127,%d0
	and.l %d4,%d0
	lea (13,%a0),%a0
	move.l %d2,%a4
	move.b %d0,-13(%a0)
	move.l %d4,%d0
	lsr.l #7,%d0
	add.l %d4,%d4
	move.b %d0,-12(%a0)
.L1179:
	move.l %d4,%d0
	mov3q.l #7,%d2
	sub.l %a1,%d0
	cmp.l %d0,%d2
	jcc .L1177
	mov3q.l #7,%d0
.L1177:
	clr.b %d5
	clr.l %d6
.L1178:
	move.l %d6,%d1
	mov3q.l #1,%d7
	add.l %a1,%d1
	eor.l %d7,%d1
	add.l %a4,%d1
	move.b (%a5,%d1.l),%d7
	move.l %d3,%d1
	lsr.l #8,%d1
	move.l %d1,%a2
	move.l %a2,%d2
	mvz.b %d7,%d1
	eor.l %d1,%d3
	lsr.l #7,%d1
	lsl.l %d6,%d1
	mvz.b %d3,%d3
	or.l %d5,%d1
	move.l (%a3,%d3.l*4),%d3
	eor.l %d2,%d3
	moveq #127,%d2
	and.l %d2,%d7
	move.b %d1,%d5
	move.b %d7,(%a0,%d6.l)
	addq.l #1,%d6
	cmp.l %d0,%d6
	jne .L1178
	move.l %a0,%d5
	move.l %d0,%a2
	add.l %d5,%a2
	lea 1(%a0,%d0.l),%a0
	move.b %d1,(%a2)
	addq.l #7,%a1
	cmp.l %a1,%d4
	jhi .L1179
	moveq #-9,%d5
	not.l %d3
	move.l %d3,-(%sp)
	pea sw+361
	jsr sw_w
	jsr sw_gen
	clr.l -(%sp)
	pea sw+366
	jsr sw_genf
	move.b %d5,1(%a2)
	sub.l #sw+342,%a2
	move.l %a2,sw+48
	add.l %d4,sw+84
	addq.l #1,sw+56
	jra .L1243
.L1205:
	add.l sw+36,%d0
	pea -16(%fp)
	move.l %d0,-(%sp)
	move.l %d0,-40(%fp)
	jsr sw_slot
	move.l sw+44,%d3
	addq.l #8,%sp
	move.l %d0,-64(%fp)
	mov3q.l #2,%d0
	and.l sw+32,%d0
	tst.l %d0
	jne .L1215
	tst.l -64(%fp)
	jeq .L1182
	move.l sw+960,%a0
	tst.l %a0
	jne .L1183
	tst.l %d3
	jeq .L1183
	move.l -66650100,%d0
	sub.l -44(%fp),%d0
	cmp.l #263999,%d0
	jhi .L1184
.L1183:
	move.l -16(%fp),%d0
	add.l %d0,%d0
	move.l %d0,%a4
	cmp.l #4096,%d0
	jls .L1185
	move.w #4096,%a4
.L1185:
	move.l %d0,-56(%fp)
	moveq #64,%d1
	cmp.l %d0,%d1
	jcc .L1186
	moveq #64,%d2
	move.l %d2,-56(%fp)
.L1186:
	move.l %d0,%d1
	moveq #63,%d5
	sub.l -56(%fp),%d1
	move.l %a4,%d4
	add.l #63,%d4
	lsr.l #6,%d4
	sub.l %a4,%d0
	remu.l %d5,%d6:%d1
	divu.l %d5,%d1
	move.l %d0,-20(%fp)
	move.l %d1,-32(%fp)
	move.l %d4,%d1
	add.l #32,%d1
	mvz.w %d1,%d1
	move.l -32(%fp),%d2
	move.l %d6,%d7
	move.l %d6,-28(%fp)
	add.l %d1,%d1
	move.l %d1,-52(%fp)
	mvz.w %d4,%d1
	add.l %d1,%d1
	move.l %d1,-24(%fp)
	moveq #64,%d1
	sub.l -52(%fp),%d1
	add.l %a0,%d1
	muls.l %d1,%d2
	muls.l %d1,%d7
	move.l %d2,%a5
.L1187:
	cmp.l -52(%fp),%a0
	jcs .L1201
	mov3q.l #1,%d2
.L1182:
	lea sw,%a1
	lea (-16,%fp),%a3
	move.l (%a3),88(%a1,%d3.l*4)
	tst.l -64(%fp)
	jeq .L1218
	move.l sw+964,%d0
	not.l %d0
.L1202:
	move.l %d3,%d1
	add.l #38,%d1
	move.l %d0,(%a1,%d1.l*4)
	move.l -40(%fp),%d0
	add.l #16,%d1
	lsl.l #4,%d0
	move.l %d0,%a0
	add.l #1100221652,%a0
	move.l (%a0),(%a1,%d1.l*4)
	move.l %d3,%d0
	addq.l #4,%a0
	add.l #70,%d0
	addq.l #1,%d3
	move.l (%a0),(%a1,%d0.l*4)
	move.l %d3,sw+44
	clr.l sw+960
	mov3q.l #-1,sw+964
.L1203:
	move.l sw+44,%d0
	cmp.l sw+40.l,%d0
	jcs .L1205
	jra .L1204
.L1201:
	cmp.l -24(%fp),%a0
	jcc .L1188
	move.l %a0,%d1
	cmp.l %d4,%a0
	jcs .L1216
	move.l -20(%fp),%d0
	sub.l %d4,%d1
.L1189:
	lsl.l #6,%d1
	move.l %a4,%d5
	moveq #64,%d6
	add.l %d1,%d0
	sub.l %d1,%d5
	cmp.l %d5,%d6
	jcc .L1191
	moveq #64,%d5
.L1191:
	move.l sw+964,%d1
	move.l %d5,%a1
.L1192:
	move.l -64(%fp),%d2
	add.l %d0,%d2
	tst.l %a1
	jne .L1193
.L1196:
	move.l %d2,-36(%fp)
	move.l %a1,-72(%fp)
.L1194:
	mov3q.l #3,%d2
	cmp.l -72(%fp),%d2
	jcs .L1197
	move.l %a1,%d6
	and.l %d2,%d6
	move.l %a1,%d2
	move.l %d6,-48(%fp)
	moveq #-4,%d6
	and.l %d6,%d2
	clr.l %d6
	move.l %d2,%a1
	add.l %d0,%a1
	move.l %a1,-36(%fp)
.L1198:
	cmp.l -48(%fp),%d6
	jne .L1199
	move.l -66650100,%d0
	addq.l #1,%a0
	move.l %d1,sw+964
	move.l %a0,sw+960
	sub.l -44(%fp),%d0
	add.l %d5,sw+84
	cmp.l #263999,%d0
	jls .L1200
	cmp.l -52(%fp),%a0
	jcs .L1217
.L1200:
	add.l -28(%fp),%d7
	add.l -32(%fp),%a5
	jra .L1187
.L1216:
	clr.l %d0
	jra .L1189
.L1188:
	move.l %d7,%d0
	moveq #63,%d2
	divu.l %d2,%d0
	move.l -56(%fp),%d5
	add.l %a5,%d0
	jra .L1191
.L1193:
	mov3q.l #3,%d6
	and.l %d2,%d6
	tst.l %d6
	jeq .L1196
	mov3q.l #1,%d2
	eor.l %d0,%d2
	move.l -64(%fp),%a3
	move.l %d1,%d6
	lsr.l #8,%d6
	addq.l #1,%d0
	subq.l #1,%a1
	mvz.b (%a3,%d2.l),%d2
	eor.l %d1,%d2
	mvz.b %d2,%d2
	move.l (%a2,%d2.l*4),%d1
	eor.l %d6,%d1
	jra .L1192
.L1197:
	move.l -36(%fp),%a3
	move.l %d1,%d6
	lsr.l #8,%d6
	addq.l #4,-36(%fp)
	move.l (%a3)+,%d2
	subq.l #4,-72(%fp)
	move.l %d6,%a3
	move.l %d2,%d6
	clr.w %d6
	swap %d6
	eor.l %d1,%d6
	move.l %a3,%d1
	mvz.b %d6,%d6
	move.l (%a2,%d6.l*4),%d6
	eor.l %d1,%d6
	moveq #24,%d1
	move.l %d6,%a3
	lsr.l #8,%d6
	move.l %d6,-68(%fp)
	move.l %d2,%d6
	lsr.l %d1,%d6
	move.l %d6,%d1
	move.l %a3,%d6
	eor.l %d1,%d6
	move.l -68(%fp),%d1
	mvz.b %d6,%d6
	move.l (%a2,%d6.l*4),%d6
	eor.l %d6,%d1
	move.l %d1,%d6
	lsr.l #8,%d6
	eor.l %d2,%d1
	lsr.l #8,%d2
	mvz.b %d1,%d1
	move.l (%a2,%d1.l*4),%d1
	eor.l %d1,%d6
	eor.l %d6,%d2
	move.l %d6,%d1
	lsr.l #8,%d1
	mvz.b %d2,%d2
	move.l (%a2,%d2.l*4),%d2
	eor.l %d2,%d1
	jra .L1194
.L1199:
	move.l %d1,%d0
	lsr.l #8,%d0
	mov3q.l #1,%d2
	move.l -64(%fp),%a1
	move.l %d0,%a3
	move.l -36(%fp),%d0
	add.l %d6,%d0
	eor.l %d2,%d0
	addq.l #1,%d6
	mvz.b (%a1,%d0.l),%d0
	eor.l %d1,%d0
	move.l %a3,%d1
	mvz.b %d0,%d0
	move.l (%a2,%d0.l*4),%d0
	eor.l %d0,%d1
	jra .L1198
.L1215:
	clr.l -64(%fp)
	jra .L1182
.L1218:
	clr.l %d0
	jra .L1202
.L1217:
	mov3q.l #1,%d2
.L1184:
	move.l sw+40,%d0
	cmp.l sw+44.l,%d0
	jhi .L1180
.L1204:
	tst.l %d2
	jne .L1180
	jsr sw_gen
	move.l sw+984,%d1
	move.l sw+28,%d0
	cmp.l sw+972.l,%d1
	jeq .L1206
	clr.l -(%sp)
	move.l %d0,-(%sp)
	mov3q.l #4,-(%sp)
	pea 102.w
	jsr sw_nack
	lea (16,%sp),%sp
	addq.l #1,sw+988
.L1180:
	tst.l sw+48
	jeq .L1159
	tst.l -60(%fp)
	jeq .L1210
	mvz.w sw+350,%d0
	cmp.l #26368,%d0
	jne .L1210
	mvz.b sw+353,%d0
	move.l %d0,-(%sp)
	mvz.b sw+352,%d0
	move.l %d0,-(%sp)
	mov3q.l #1,-(%sp)
	pea 103.w
	jsr sw_nack
	lea (16,%sp),%sp
.L1210:
	move.l sw+992,%d0
	tst.l %d0
	jeq .L1211
	subq.l #1,%d0
	move.l %d0,sw+992
.L1212:
	addq.l #1,sw+72
	jra .L1159
.L1206:
	move.l %d0,-(%sp)
	clr.l -(%sp)
	pea 102.w
	jsr sw_head
	lea sw+88,%a2
	clr.l %d2
	lea sw_w,%a3
	mov3q.l #2,%d0
	and.l sw+32,%d0
	lea sw+39,%a0
	lea sw+43,%a1
	move.b (%a0),sw+353
	move.b (%a1),sw+354
	move.l %d0,-(%sp)
	pea sw+355
	jsr sw_genf
	lea (20,%sp),%sp
.L1207:
	cmp.l sw+40.l,%d2
	jcs .L1209
	move.l %d0,%a0
	move.b #-9,(%a0)+
	clr.l sw+24
	sub.l #sw+344,%a0
	move.l %a0,sw+48
	addq.l #1,sw+52
	jra .L1180
.L1209:
	move.l (%a2)+,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	mov3q.l #2,%d1
	and.l sw+32,%d1
	tst.l %d1
	jne .L1219
	move.l 60(%a2),%d1
.L1208:
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a3)
	move.l 124(%a2),-(%sp)
	addq.l #1,%d2
	move.l %d0,-(%sp)
	jsr (%a3)
	move.l 188(%a2),-(%sp)
	move.l %d0,-(%sp)
	jsr (%a3)
	lea (24,%sp),%sp
	jra .L1207
.L1219:
	clr.l %d1
	jra .L1208
.L1211:
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L1212
	tst.l rui_quiet
	jne .L1212
	move.l #1094562372,%a2
	tst.l (%a2)
	jne .L1212
	move.l #1123449384,-(%sp)
	move.l sw+48,%d2
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jeq .L1212
	tst.l (%a2)
	jne .L1213
	move.l %d2,%d0
	add.l 1094562392,%d0
	cmp.l #4027,%d0
	jgt .L1213
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jne .L1214
.L1213:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #4,%sp
	jra .L1212
.L1214:
	pea sw+344
	move.l %d2,-(%sp)
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	clr.l sw+48
	addq.l #1,sw+68
	lea (12,%sp),%sp
	jra .L1159
	.size	sw_tick, .-sw_tick
	.align	2
	.type	pmo_mph_end.constprop.0, @function
pmo_mph_end.constprop.0:
	move.l %d2,-(%sp)
	move.l #-1171354716,%d2
	move.l 8(%sp),%d1
	move.l %d1,%d0
	sub.l #pmo+3464,%d0
	asr.l #2,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #pmo+10108,%a0
	tst.l (%a0)
	jeq .L1247
	clr.l (%a0)
	subq.l #1,pmo+10096
.L1247:
	move.l 12(%sp),-(%sp)
	clr.l -(%sp)
	move.l %d1,-(%sp)
	jsr pmo_mix
	lea (12,%sp),%sp
	move.l (%sp)+,%d2
	rts
	.size	pmo_mph_end.constprop.0, .-pmo_mph_end.constprop.0
	.align	2
	.type	pmo_fade, @function
pmo_fade:
	lea (-12,%sp),%sp
	movem.l #3076,(%sp)
	lea pmo+3464,%a2
	clr.l %d2
	lea pmo_off,%a3
.L1249:
	cmp.l pmo+104.l,%d2
	jcs .L1252
	movem.l (%sp),#3076
	lea (12,%sp),%sp
	rts
.L1252:
	move.b (%a2),%d0
	jeq .L1250
	mvz.b %d0,%d0
	move.l 16(%sp),%d1
	subq.l #1,%d0
	btst %d0,%d1
	jeq .L1250
	move.l 20(%sp),-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l pmo+10096
	jeq .L1251
	move.l 20(%sp),-(%sp)
	move.l %a2,-(%sp)
	jsr (pmo_mph_end.constprop.0)
	addq.l #8,%sp
.L1250:
	addq.l #1,%d2
	lea (44,%a2),%a2
	jra .L1249
.L1251:
	move.l 20(%sp),-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr pmo_mix
	lea (12,%sp),%sp
	jra .L1250
	.size	pmo_fade, .-pmo_fade
	.align	2
	.type	ms_stock_key.constprop.0, @function
ms_stock_key.constprop.0:
	lea (-32,%sp),%sp
	clr.l %d0
	move.l 40(%sp),%a0
.L1260:
	lea (%a0,%d0.l),%a1
	moveq #32,%d1
	move.l (%a1),(%sp,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L1260
	moveq #-124,%d0
	move.b %d0,15(%sp)
	moveq #-2,%d0
	and.l 16(%sp),%d0
	or.l 44(%sp),%d0
	move.l %d0,16(%sp)
	pea 0(%sp)
	move.l 40(%sp),-(%sp)
	jsr 1074397898
	lea (40,%sp),%sp
	rts
	.size	ms_stock_key.constprop.0, .-ms_stock_key.constprop.0
	.align	2
	.type	report_mode.constprop.0, @function
report_mode.constprop.0:
	mvz.b 7(%sp),%d0
	move.l %d0,-(%sp)
	jsr lp_other
	mvz.w #256,%d0
	lea (11,%sp),%a0
	addq.l #4,%sp
	move.l %d0,st+296
	moveq #1,%d0
	move.b (%a0),st+993
	move.b %d0,st+161
	moveq #1,%d0
	move.w %d0,st+162
	rts
	.size	report_mode.constprop.0, .-report_mode.constprop.0
	.align	2
	.type	prf_tabs.isra.0, @function
prf_tabs.isra.0:
	lea (-104,%sp),%sp
	movem.l #31996,(%sp)
	move.l -2147457096,%d2
	moveq #127,%d4
	moveq #31,%d3
	lea prf,%a0
	and.l %d2,%d4
	and.l %d3,%d2
	move.l %d4,%d0
	lsr.l #5,%d0
	move.l 84(%a0,%d0.l*4),%d1
	lsr.l %d2,%d1
	mov3q.l #1,%d2
	and.l %d1,%d2
	btst #0,%d1
	jeq .L1264
	move.l %d4,%d2
.L1265:
	lsl.l #2,%d0
	mov3q.l #1,%d3
	move.l %d0,%a6
	moveq #31,%d0
	and.l %d2,%d0
	add.l #prf+84,%a6
	lsl.l %d0,%d3
	move.l %d3,%d0
	not.l %d0
#APP
| 9028 "rui.c" 1
	and.l %d0,(%a6)
| 0 "" 2
#NO_APP
	mvz.w #2531,%d0
	moveq #25,%d1
	lea prf_num,%a0
	clr.l %d6
	add.l %d2,%a0
	muls.l %d2,%d0
	move.b %d2,59(%sp)
	move.b (%a0),60(%sp)
	move.l #-260222380,%d7
	move.l %sp,%d5
	add.l #52,%d5
	move.l %d7,52(%sp)
	mov3q.l #1,44(%sp)
	move.l %d0,%a3
	add.l #1092968577,%a3
	move.w #11521,%d0
	lea prf_field,%a4
	lea send,%a5
	move.b %d1,58(%sp)
	move.w %d0,56(%sp)
.L1279:
	sub.l %a1,%a1
	lea (63,%sp),%a2
.L1277:
	move.b 3(%a3),%d1
	move.b 2(%a3),%d0
	mvz.b %d1,%d1
	mvz.b %d0,%d0
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	move.l %a1,56(%sp)
	jsr (%a4)
	addq.l #8,%sp
	move.b (%a3),%d7
	moveq #11,%d1
	move.l 48(%sp),%a1
	move.w %d7,%a0
	mvz.b 4(%a3),%d7
	cmp.l %d7,%d1
	jcs .L1273
	tst.l %d0
	jlt .L1273
	mvs.b %a0,%d1
	move.l %a0,%d7
	tst.b %d7
	jpl .L1275
	moveq #64,%d7
	or.l %d7,%d0
	moveq #-128,%d7
	cmp.l %d1,%d7
	jeq .L1281
	neg.l %d1
.L1275:
	move.b 2(%a3),(%a2)
	move.b %d0,1(%a2)
	addq.l #1,%a1
	addq.l #4,%a2
	move.b 4(%a3),-2(%a2)
	move.b %d1,-1(%a2)
.L1273:
	addq.l #1,%d6
	addq.l #5,%a3
	moveq #48,%d0
	cmp.l %d6,%d0
	jeq .L1276
	moveq #10,%d1
	cmp.l %a1,%d1
	jne .L1277
.L1276:
	moveq #48,%d7
	cmp.l %d6,%d7
	seq %d0
	neg.l %d0
	add.l %d0,%d0
	or.l 44(%sp),%d0
	move.b %d0,61(%sp)
	move.w %a1,%d0
	move.b %d0,62(%sp)
	move.b #-9,(%a2)+
	sub.l %d5,%a2
	move.l %a2,-(%sp)
	move.l %d5,-(%sp)
	jsr (%a5)
	addq.l #8,%sp
	tst.l %d0
	jeq .L1278
	clr.l 44(%sp)
	cmp.l %d6,%d7
	jne .L1279
	addq.l #1,prf+100
	cmp.l %d4,%d2
	jne .L1263
	mov3q.l #2,%d1
	cmp.l prf_kx+4.l,%d1
	jne .L1263
	clr.l prf_kx+4
	jra .L1263
.L1267:
	addq.l #1,%d2
	mov3q.l #4,%d7
	cmp.l %d2,%d7
	jeq .L1266
.L1264:
	tst.l 84(%a0,%d2.l*4)
	jeq .L1267
.L1266:
	mov3q.l #2,%d0
	cmp.l prf_kx+4.l,%d0
	jne .L1268
	clr.l prf_kx+4
.L1268:
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	jeq .L1263
	lsl.l #5,%d2
.L1270:
	moveq #31,%d1
	and.l %d2,%d1
	move.l %d2,%d0
	lsr.l #5,%d0
	move.l 84(%a0,%d0.l*4),%d3
	btst %d1,%d3
	jne .L1265
	addq.l #1,%d2
	jra .L1270
.L1281:
	moveq #127,%d1
	jra .L1275
.L1278:
#APP
| 9030 "rui.c" 1
	or.l %d3,(%a6)
| 0 "" 2
#NO_APP
.L1263:
	movem.l (%sp),#31996
	lea (104,%sp),%sp
	rts
	.size	prf_tabs.isra.0, .-prf_tabs.isra.0
	.align	2
	.type	pj_list_step.isra.0, @function
pj_list_step.isra.0:
	lea (-160,%sp),%sp
	movem.l #19468,(%sp)
	jsr pj_table
	move.l %d0,%a6
	tst.l %d0
	jeq .L1310
	move.b pj+180,%d0
	jpl .L1298
	move.l %a6,%a0
	clr.l %d0
	lea (3072,%a6),%a1
.L1299:
	tst.b (%a0)
	sne %d1
	lea (24,%a0),%a0
	mvs.b %d1,%d1
	sub.l %d1,%d0
	cmp.l %a1,%a0
	jne .L1299
.L1297:
	clr.l -(%sp)
	move.l %d0,-(%sp)
	pea 9.w
	jsr pj_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1296
	addq.l #1,pj+184
	tst.l %a6
	jeq .L1301
	move.b pj+181,%d0
	mvz.b %d0,%d1
	lsr.l #1,%d1
	jeq .L1301
	clr.b %d3
	subq.l #1,%d0
	move.b %d0,pj+181
	move.b %d3,pj+180
.L1296:
	movem.l (%sp),#19468
	lea (160,%sp),%sp
	rts
.L1310:
	mvz.w #16383,%d0
	jra .L1297
.L1301:
	clr.b %d0
	move.b %d0,pj+181
	jra .L1296
.L1298:
	move.l #-260222380,%d1
	addq.l #1,%d0
	move.l %d1,20(%sp)
	mvz.b %d0,%d1
	asr.l #7,%d1
	moveq #8,%d3
	move.w #19201,%d2
	move.b %d1,27(%sp)
	moveq #127,%d1
	and.l %d1,%d0
	clr.l %d1
	move.b %d3,26(%sp)
	move.b %d3,29(%sp)
	move.w %d2,24(%sp)
	move.l %sp,%d2
	add.l #20,%d2
	move.l %d2,%a0
	move.b %d0,28(%sp)
	lea (10,%a0),%a0
.L1309:
	mvz.b pj+180,%d0
	sub.l %a1,%a1
	add.l %d1,%d0
	muls.w #24,%d0
	lea (%a6,%d0.l),%a2
	tst.b (%a2)
	sne %d0
	lea (8,%a2),%a3
	neg.l %d0
	move.b %d0,(%a0)
.L1303:
	move.b (%a2),%d0
	jeq .L1302
	move.b (%a3,%a1.l),%d0
	moveq #127,%d3
	and.l %d3,%d0
.L1302:
	addq.l #1,%a1
	move.b %d0,(%a0,%a1.l)
	moveq #15,%d0
	cmp.l %a1,%d0
	jne .L1303
	sub.l %a1,%a1
.L1304:
	move.l %a1,%a2
	addq.l #1,%a1
	tst.b (%a0,%a1.l)
	jne .L1306
.L1307:
	moveq #15,%d3
	cmp.l %a2,%d3
	jeq .L1305
	clr.b %d0
	addq.l #1,%a2
	move.b %d0,(%a0,%a2.l)
	jra .L1307
.L1306:
	moveq #15,%d3
	cmp.l %a1,%d3
	jne .L1304
.L1305:
	addq.l #1,%d1
	lea (16,%a0),%a0
	moveq #8,%d0
	cmp.l %d1,%d0
	jne .L1309
	moveq #-9,%d1
	move.b %d1,158(%sp)
	pea 139.w
	move.l %d2,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1296
	move.b pj+180,%d0
	addq.l #8,%d0
	move.b %d0,pj+180
	jra .L1296
	.size	pj_list_step.isra.0, .-pj_list_step.isra.0
	.align	2
	.type	pmf_fall.isra.0, @function
pmf_fall.isra.0:
	move.l %d2,-(%sp)
	move.l #pmo,%d1
	lea pmf+16,%a0
.L1330:
	tst.w (%a0)
	jne .L1331
	clr.b %d0
	move.l (%sp)+,%d2
	addq.l #1,pmf+296
	move.b %d0,pmf
	rts
.L1331:
	mvz.b 3(%a0),%d0
	moveq #44,%d2
	move.l %d1,%a1
	lea (16,%a0),%a0
	muls.l %d2,%d0
	add.l %d0,%a1
	move.l -12(%a0),3468(%a1)
	move.l -8(%a0),3472(%a1)
	move.l -4(%a0),3476(%a1)
	move.b -14(%a0),3466(%a1)
	jra .L1330
	.size	pmf_fall.isra.0, .-pmf_fall.isra.0
	.align	2
	.globl	rui_sysex
	.type	rui_sysex, @function
rui_sysex:
	link.w %fp,#-92
	move.l -66650100,%d1
	movem.l #15612,(%sp)
	move.l 12(%fp),%d2
	mov3q.l #6,%d3
	move.l %d1,-38(%fp)
	cmp.l %d2,%d3
	jge .L1336
	move.l 8(%fp),%a0
	mvz.b 5(%a0),%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L1336
	mvz.b -1(%a0,%d2.l),%d0
	cmp.l #247,%d0
	jeq .L1334
.L1336:
	addq.l #1,rx_bad
	jra .L1335
.L1334:
	move.l 8(%fp),%a0
	move.l %d2,%d4
	moveq #50,%d1
	subq.l #7,%d4
	move.b 4(%a0),%d3
	move.l %d3,%d0
	add.l #-40,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcs .L1336
	move.w .L1338(%pc,%d0.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&51
.L1338:
	.word .L1357-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1356-.L1338
	.word .L1355-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1354-.L1338
	.word .L1336-.L1338
	.word .L1353-.L1338
	.word .L1352-.L1338
	.word .L1351-.L1338
	.word .L1350-.L1338
	.word .L1349-.L1338
	.word .L1336-.L1338
	.word .L1348-.L1338
	.word .L1347-.L1338
	.word .L1346-.L1338
	.word .L1345-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1344-.L1338
	.word .L1343-.L1338
	.word .L1342-.L1338
	.word .L1341-.L1338
	.word .L1336-.L1338
	.word .L1340-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1339-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1336-.L1338
	.word .L1337-.L1338
.L1351:
	mov3q.l #4,%d3
	cmp.l %d4,%d3
	jge .L1358
	move.l 8(%fp),%a0
	moveq #15,%d0
	move.b 7(%a0),%d1
	mvz.b %d1,%d4
	cmp.l %d4,%d0
	jcs .L1358
	mvz.b 8(%a0),%d5
	mov3q.l #7,%d3
	cmp.l %d5,%d3
	jcs .L1358
	move.b 9(%a0),%d0
	jeq .L1358
	move.b 10(%a0),%d3
	jeq .L1358
	mvz.b %d0,%d6
	add.l %d6,%d4
	moveq #16,%d6
	cmp.l %d4,%d6
	jlt .L1358
	mvz.b %d3,%d4
	move.l %d5,%a0
	moveq #8,%d7
	add.l %d4,%a0
	cmp.l %a0,%d7
	jlt .L1358
	ext.w %d3
	ext.w %d0
	mov3q.l #7,%d7
	add.l #-12,%d2
	muls.w %d3,%d0
	lsl.l #3,%d0
	move.l %d0,%d3
	addq.l #6,%d3
	divs.l %d7,%d3
	add.l %d0,%d3
	cmp.l %d2,%d3
	jne .L1358
	mvs.b %d1,%d1
	move.l 8(%fp),%a2
	lsl.l #6,%d1
	lea (11,%a2),%a2
	move.l %d1,%a0
	add.l %d5,%a0
	add.l #staging,%a0
	clr.l %d1
.L1362:
	move.l %d0,%a1
	mov3q.l #7,%d2
	cmp.l %d0,%d2
	jge .L1359
	mov3q.l #7,%a1
.L1359:
	move.l %a2,%a3
	sub.l %a1,%d0
	mvz.b (%a3)+,%d3
	clr.l %d2
.L1361:
	move.l %d3,%d5
	lsr.l #1,%d3
	move.b 1(%a2,%d2.l),%d6
	lsl.l #7,%d5
	or.l %d6,%d5
	move.b %d5,(%a0,%d1.l)
	addq.l #1,%d1
	cmp.l %d4,%d1
	jne .L1360
	addq.l #8,%a0
	clr.l %d1
.L1360:
	addq.l #1,%d2
	cmp.l %a1,%d2
	jne .L1361
	lea (%a3,%a1.l),%a2
	tst.l %d0
	jgt .L1362
.L1622:
	move.l 8(%fp),%a0
	moveq #1,%d0
	lea (6,%a0),%a1
	move.b (%a1),st_seq
	jra .L1620
.L1358:
	clr.b %d1
	addq.l #1,rx_bad
	move.b %d1,st_valid
.L1335:
	move.l -66650100,%d0
	addq.l #1,mt_calls
	sub.l -38(%fp),%d0
	add.l %d0,mt_sum
	cmp.l mt_max.l,%d0
	jls .L1553
	move.l %d0,mt_max
.L1553:
	movem.l -92(%fp),#15612
	mov3q.l #1,%d0
	unlk %fp
	rts
.L1350:
	tst.l %d4
	jeq .L1336
	tst.b st_valid.l
	jeq .L1365
	move.l 8(%fp),%a0
	mvz.b st_seq,%d0
	mvz.b 6(%a0),%d1
	cmp.l %d1,%d0
	jne .L1365
	addq.l #1,sh_seq
	pea 256.w
	pea staging
	pea shadow
	lea copy32,%a2
	jsr (%a2)
	pea 704.w
	pea txt_st
	pea txt_sh
	jsr (%a2)
	move.l #-66650100,%a1
	lea (24,%sp),%sp
	addq.l #1,sh_seq
	addq.l #1,commits
	move.l (%a1),t_commit
.L1365:
	clr.b %d0
.L1620:
	move.b %d0,st_valid
.L1363:
	addq.l #1,rx
	jra .L1335
.L1349:
	mov3q.l #1,%d1
	cmp.l %d4,%d1
	jge .L1336
	move.l 8(%fp),%a0
	tst.b 7(%a0)
	jeq .L1367
	moveq #1,%d0
	move.b %d0,host_open
	jra .L1363
.L1367:
	move.l 8(%fp),%a0
	mvz.b 6(%a0),%d0
	move.l %d0,-(%sp)
	jsr host_shut
	addq.l #4,%sp
	jra .L1363
.L1348:
	tst.l %d4
	jeq .L1363
	move.l 8(%fp),%a1
	move.b 6(%a1),%d0
	btst #0,%d0
	jeq .L1363
	addq.l #1,host_rehello
	jra .L1363
.L1337:
	move.l qp+56,%d5
	tst.l %d4
	jeq .L1368
	move.l 8(%fp),%a2
	mov3q.l #1,%d3
	move.b 6(%a2),%d0
	move.l %d0,%d1
	add.l #-102,%d1
	mvz.b %d1,%d1
	mvz.b %d0,%d0
	cmp.l %d1,%d3
	jcs .L1369
	moveq #102,%d6
	cmp.l %d0,%d6
	jne .L1370
	move.l %d2,%d1
	add.l #-11,%d1
	cmp.l %d1,%d3
	jcs .L1369
.L1615:
	clr.l %d0
	lea sw+4,%a0
.L1372:
	move.l 8(%fp),%a1
	lea 6(%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d4,%d0
	jlt .L1372
	lea sw,%a0
	move.l %d4,sw+16
	addq.l #1,(%a0)
.L1394:
	addq.l #1,qp+72
	jra .L1363
.L1370:
	moveq #10,%d7
	cmp.l %d4,%d7
	jeq .L1615
.L1369:
	move.l 8(%fp),%d6
	mov3q.l #2,%d1
	addq.l #6,%d6
	cmp.l %d4,%d1
	jne .L1373
	moveq #96,%d3
	cmp.l %d0,%d3
	jne .L1374
	move.l 8(%fp),%a0
	move.b 7(%a0),%d0
	jeq .L1375
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jne .L1376
	addq.l #1,lm
	jra .L1394
.L1375:
	addq.l #1,lm+4
	jra .L1394
.L1373:
	moveq #109,%d1
	cmp.l %d0,%d1
	jne .L1378
.L1514:
	move.l %d4,-(%sp)
	move.l %d6,-(%sp)
	jsr fxo_cmd
	addq.l #8,%sp
	tst.l %d0
	jne .L1394
.L1378:
	add.l #-9,%d2
	lsr.l #1,%d2
	jne .L1379
.L1376:
	move.l 8(%fp),%a0
	moveq #100,%d1
	mvz.b 6(%a0),%d0
	cmp.l %d0,%d1
	jne .L1379
	move.l %d4,-(%sp)
	move.l %d6,-(%sp)
	jsr icl_cmd
	addq.l #8,%sp
	tst.l %d0
	jne .L1394
.L1379:
	move.l 8(%fp),%a0
	moveq #13,%d0
	move.b 6(%a0),%d3
	mvz.b %d3,%d2
	cmp.l %d2,%d0
	jne .L1380
	move.l %d4,-(%sp)
	move.l %d6,-(%sp)
	jsr lf2_cmd
	addq.l #8,%sp
	tst.l %d0
	jeq .L1394
.L1381:
	addq.l #1,qp+72
	tst.l %d0
	jeq .L1428
	addq.l #1,qp+76
.L1428:
	move.l %d5,%d1
	sub.l qp+60,%d1
	lsr.l #2,%d1
	jeq .L1429
	addq.l #1,qp+80
	tst.l %d0
	jeq .L1363
	tst.l %d4
	jeq .L1520
	move.l 8(%fp),%a0
	moveq #127,%d1
	move.b 6(%a0),%d0
	and.l %d1,%d0
.L1430:
	move.l %d0,qp+88
	addq.l #1,qp+92
	jra .L1363
.L1380:
	mov3q.l #2,%d1
	cmp.l %d4,%d1
	jne .L1382
	moveq #126,%d0
	moveq #14,%d6
	and.l %d3,%d0
	cmp.l %d0,%d6
	jne .L1382
	move.l 8(%fp),%a0
	mov3q.l #1,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcc .L1383
	mov3q.l #4,%d3
	cmp.l %d0,%d3
	jne .L1384
.L1383:
	moveq #14,%d6
	cmp.l %d2,%d6
	jne .L1385
	move.l %d0,-(%sp)
	jsr prf_cmd
.L1618:
	addq.l #4,%sp
.L1386:
	clr.l %d0
	jra .L1381
.L1385:
	move.l %d0,-(%sp)
	jsr vo_cmd
	jra .L1618
.L1382:
	move.l %d3,%d0
	subq.l #4,%d0
	mvz.b %d0,%d0
	lsr.l #2,%d0
	jeq .L1515
	move.l %d3,%d0
	add.l #-9,%d0
	mvz.b %d0,%d0
	lsr.l #1,%d0
	jne .L1384
.L1515:
	clr.l %d0
.L1389:
	move.l 8(%fp),%a0
	tst.b 6(%a0,%d0.l)
	jlt .L1388
	addq.l #1,%d0
	cmp.l %d4,%d0
	jlt .L1389
	moveq #9,%d0
	cmp.l %d2,%d0
	jeq .L1390
	moveq #10,%d1
	cmp.l %d2,%d1
	jeq .L1391
	mov3q.l #6,%d6
	cmp.l %d2,%d6
	jeq .L1392
	mov3q.l #7,%d7
	cmp.l %d2,%d7
	jne .L1393
	mov3q.l #1,%d0
	cmp.l %d4,%d0
	jne .L1388
	addq.l #1,pmo+64
.L1617:
	moveq #1,%d1
	move.b %d1,hook_gate+1
	jra .L1394
.L1392:
	mov3q.l #5,%d6
	cmp.l %d4,%d6
	jne .L1388
	move.l 8(%fp),%a0
	mvz.b 10(%a0),%d0
	lsr.l #6,%d0
	jeq .L1395
.L1388:
	addq.l #1,pmo+20
.L1368:
	mov3q.l #1,%d0
	jra .L1381
.L1390:
	move.l 8(%fp),%a0
	moveq #19,%d6
	move.b 8(%a0),%d0
	mvz.b %d0,%d7
	move.l %d7,%d1
	subq.l #1,%d1
	cmp.l %d1,%d6
	jcs .L1388
	ext.w %d0
	muls.w #7,%d0
	addq.l #3,%d0
	cmp.l %d4,%d0
	jne .L1388
	move.l %a0,%a2
	clr.l %d6
	lea (9,%a2),%a2
	lea pmo_word_ok,%a3
.L1396:
	mvz.b 1(%a2),%d0
	moveq #63,%d1
	cmp.l %d0,%d1
	jcs .L1388
	mvz.b 2(%a2),%d1
	move.l %d1,%a0
	mov3q.l #3,%d1
	cmp.l %a0,%d1
	jcs .L1388
	mov3q.l #5,-(%sp)
	move.l %d0,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1388
	addq.l #1,%d6
	addq.l #7,%a2
	cmp.l %d7,%d6
	jlt .L1396
.L1395:
	moveq #127,%d0
	and.l -2147457096,%d0
	move.l 8(%fp),%a0
	mvz.b 7(%a0),%d1
	cmp.l %d1,%d0
	jeq .L1401
	addq.l #1,pmo+8
	jra .L1394
.L1391:
	mov3q.l #5,%d6
	cmp.l %d4,%d6
	jne .L1388
	jra .L1395
.L1393:
	mov3q.l #4,%d7
	cmp.l %d2,%d7
	jne .L1516
	mov3q.l #4,%d6
.L1397:
	mov3q.l #3,%d0
	cmp.l %d4,%d0
	jge .L1388
	move.l 8(%fp),%a0
	move.b 9(%a0),%d0
	mvz.b %d0,%d7
	tst.b %d0
	jeq .L1388
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	jne .L1517
	moveq #28,%d1
.L1398:
	cmp.l %d7,%d1
	jlt .L1388
	ext.w %d0
	muls.w %d6,%d0
	addq.l #4,%d0
	cmp.l %d4,%d0
	jne .L1388
	move.l 8(%fp),%a2
	sub.l %a5,%a5
	lea pmo_word_ok,%a4
	lea (10,%a2),%a2
.L1400:
	move.b 1(%a2),%d0
	move.l %d2,-(%sp)
	move.w %d0,%a3
	moveq #63,%d0
	move.l %a3,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	jsr (%a4)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1388
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	jne .L1399
	move.l %a3,%d0
	btst #6,%d0
	jne .L1388
.L1399:
	addq.l #1,%a5
	add.l %d6,%a2
	cmp.l %d7,%a5
	jlt .L1400
	jra .L1395
.L1516:
	mov3q.l #5,%d6
	jra .L1397
.L1517:
	moveq #22,%d1
	jra .L1398
.L1401:
	move.l 8(%fp),%a2
	move.l #1100784300,%a1
	move.l (%a1),pmo+60
	mov3q.l #6,%d1
	move.b 7(%a2),%d0
	move.b 8(%a2),%d5
	move.b %d0,-33(%fp)
	cmp.l %d2,%d1
	jeq .L1402
	moveq #10,%d4
	cmp.l %d2,%d4
	jne .L1403
.L1402:
	mov3q.l #1,%a2
.L1404:
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	seq %d0
	move.l 8(%fp),%a0
	lea (9,%a0),%a0
	neg.l %d0
	tst.b %d0
	jeq .L1406
	mov3q.l #4,-42(%fp)
.L1407:
	move.l 8(%fp),%a1
	clr.l -46(%fp)
	lea pmo,%a3
	lea (10,%a1),%a1
.L1408:
	cmp.l -46(%fp),%a2
	jeq .L1617
	mov3q.l #6,%d4
	cmp.l %d2,%d4
	jne .L1409
	move.l 8(%fp),%a4
	mvz.b 10(%a4),%d1
	mvz.b 9(%a4),%d0
	lsl.l #7,%d1
	or.l %d1,%d0
.L1616:
	clr.b %d4
	clr.b %d7
	sub.l %a5,%a5
	jra .L1410
.L1403:
	moveq #9,%d6
	cmp.l %d2,%d6
	jne .L1405
	mvz.b %d5,%d7
	move.l %d7,%a2
	jra .L1404
.L1405:
	move.l 8(%fp),%a0
	mvz.b 9(%a0),%d0
	move.l %d0,%a2
	jra .L1404
.L1406:
	mov3q.l #5,-42(%fp)
	jra .L1407
.L1409:
	moveq #9,%d0
	cmp.l %d2,%d0
	jne .L1411
	move.b (%a0),%d1
	mvz.b 3(%a0),%d0
	moveq #14,%d4
	move.b 1(%a0),%d7
	move.b 5(%a0),%d5
	lsl.l #7,%d0
	move.w %d1,%a5
	mvz.b 2(%a0),%d1
	lsl.l %d4,%d1
	move.b 6(%a0),%d4
	or.l %d0,%d1
	mvz.b 4(%a0),%d0
	or.l %d1,%d0
.L1410:
	move.l pmo+56,%a4
	move.l %a4,%d1
	sub.l pmo+80,%d1
	lsr.l #8,%d1
	jeq .L1413
	addq.l #1,pmo+4
.L1414:
	add.l -42(%fp),%a1
	addq.l #1,-46(%fp)
	addq.l #7,%a0
	jra .L1408
.L1411:
	moveq #10,%d6
	cmp.l %d2,%d6
	jne .L1412
	move.l 8(%fp),%a4
	mvz.b 8(%a4),%d1
	mvz.b 9(%a4),%d0
	move.b 10(%a4),%d5
	lsl.l #7,%d1
	or.l %d1,%d0
	jra .L1616
.L1412:
	move.b (%a1),%d0
	mvz.b 2(%a1),%d1
	move.b 1(%a1),%d7
	lsl.l #7,%d1
	move.w %d0,%a5
	mvz.b 3(%a1),%d0
	or.l %d1,%d0
	mov3q.l #5,%d1
	cmp.l %d2,%d1
	jne .L1518
	move.b 4(%a1),%d4
	jra .L1410
.L1518:
	clr.b %d4
	jra .L1410
.L1413:
	move.l %a4,%d6
	mvz.b %d6,%d6
	move.w %a5,%d1
	move.l %d6,-50(%fp)
	add.l #177,%d6
	lsl.l #3,%d6
	move.b %d1,(%a3,%d6.l)
	move.l -50(%fp),%d1
	move.b %d7,1(%a3,%d6.l)
	lsl.l #3,%d1
	add.l %a3,%d1
	move.l %d1,%a5
	move.w %d0,1420(%a5)
	move.b -33(%fp),%d0
	move.b %d3,1418(%a5)
	move.b %d5,1419(%a5)
	move.b %d4,1422(%a5)
	move.b %d0,1423(%a5)
#APP
| 5263 "rui.c" 1
	addq.l #1,pmf+8
| 0 "" 2
#NO_APP
	addq.l #1,%a4
	move.l %a4,pmo+56
	jra .L1414
.L1384:
	mov3q.l #1,%d3
	cmp.l %d2,%d3
	jne .L1416
	mov3q.l #5,%d6
	cmp.l %d4,%d6
	jne .L1416
	move.l 8(%fp),%a0
	clr.l %d6
	mvz.b 8(%a0),%d3
	mvz.b 10(%a0),%d2
	mvz.b 7(%a0),%d0
	lsl.l #7,%d3
	lsl.l #7,%d2
	and.l #3968,%d3
	and.l #3968,%d2
	or.l %d0,%d3
	mvz.b 9(%a0),%d0
	or.l %d0,%d2
	or.l %d3,%d2
.L1418:
	btst %d6,%d2
	jeq .L1417
	jsr 1075312702
	mov3q.l #1,%d7
	clr.l -(%sp)
	move.l %d3,%d1
	lsr.l %d6,%d1
	move.l %d0,%a0
	and.l %d1,%d7
	move.l %d7,-(%sp)
	move.l %d6,-(%sp)
	pea 48(%a0)
	jsr 1074493548
	lea (16,%sp),%sp
.L1417:
	addq.l #1,%d6
	moveq #12,%d0
	cmp.l %d6,%d0
	jne .L1418
	jra .L1386
.L1416:
	mov3q.l #2,%d1
	cmp.l %d4,%d1
	jne .L1419
	cmp.l %d2,%d1
	jne .L1420
	move.l 8(%fp),%a0
	moveq #12,%d0
	mvz.b 7(%a0),%d2
	cmp.l %d2,%d0
	jcs .L1368
	jsr 1075312702
	clr.l -(%sp)
	move.l %d2,%a0
	pea -1(%a0)
	move.l %d0,%a1
	pea 352(%a1)
	jsr 1074429188
.L1619:
	lea (12,%sp),%sp
	jra .L1386
.L1419:
	mov3q.l #3,%d0
	cmp.l %d4,%d0
	jne .L1421
	cmp.l %d2,%d0
	jne .L1422
	move.l 8(%fp),%a0
	moveq #11,%d1
	move.b 7(%a0),%d2
	move.l %d2,%d0
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcs .L1368
	move.b 8(%a0),%d3
	jmi .L1368
	lsl.l #8,%d3
	jsr 1075398792
	mvz.b %d2,%d2
	move.l %d2,%a0
	and.l #65280,%d3
	move.l %d3,-(%sp)
	pea -1(%a0)
	move.l %d0,-(%sp)
	jsr 1074499748
	jra .L1619
.L1420:
	moveq #11,%d0
	cmp.l %d2,%d0
	jne .L1368
	move.l 8(%fp),%a0
	mov3q.l #1,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1368
	move.l %d0,ms
	jra .L1386
.L1421:
	mov3q.l #2,%d3
	cmp.l %d4,%d3
	jge .L1368
.L1422:
	subq.l #8,%d2
	tst.l %d2
	jne .L1368
	move.l 8(%fp),%a0
	move.b 7(%a0),%d0
	move.l %d0,%d1
	subq.l #1,%d1
	mvz.b %d1,%d1
	lsr.l #4,%d1
	jne .L1368
	mvz.b %d0,%d0
	move.l %d0,%d1
	addq.l #2,%d1
	cmp.l %d4,%d1
	jne .L1368
	clr.l %d1
.L1423:
	move.l 8(%fp),%a0
	move.b 8(%a0,%d1.l),%d2
	add.l #-32,%d2
	mvz.b %d2,%d2
	lsr.l #6,%d2
	jne .L1424
	addq.l #1,%d1
	cmp.l %d0,%d1
	jlt .L1423
.L1424:
	cmp.l %d0,%d1
	jne .L1368
	addq.l #1,ms+160
	clr.l %d0
	move.l #ms,%d1
.L1426:
	move.l 8(%fp),%a3
	mvz.b 7(%a3),%d2
	cmp.l %d0,%d2
	jgt .L1427
	clr.b %d0
	add.l %d2,%d1
	move.l %d1,%a0
	move.b %d0,164(%a0)
	addq.l #1,ms+160
	jra .L1386
.L1427:
	move.l 8(%fp),%a1
	move.l %d1,%a0
	add.l %d0,%a0
	lea 8(%a1,%d0.l),%a2
	addq.l #1,%d0
	move.b (%a2),164(%a0)
	jra .L1426
.L1520:
	clr.l %d0
	jra .L1430
.L1429:
	tst.l %d4
	jeq .L1521
	move.l 8(%fp),%a0
	moveq #127,%d2
	move.b 6(%a0),%d1
	and.l %d2,%d1
.L1431:
	mov3q.l #3,%d2
	and.l %d5,%d2
	lea qp,%a0
	move.b %d1,64(%a0,%d2.l*2)
	move.b %d0,65(%a0,%d2.l*2)
	addq.l #1,%d5
	move.l %d5,qp+56
	jra .L1363
.L1521:
	clr.b %d1
	jra .L1431
.L1340:
	mov3q.l #2,%d3
	cmp.l %d4,%d3
	jne .L1432
	move.l 8(%fp),%a0
	moveq #127,%d1
	mvz.b 6(%a0),%d0
	cmp.l %d0,%d1
	jne .L1433
	mvz.b 7(%a0),%d0
	mov3q.l #1,%d2
	cmp.l %d0,%d2
	jcs .L1434
	move.l %d0,ls_host_presets
	jra .L1363
.L1433:
	moveq #125,%d3
	cmp.l %d0,%d3
	jne .L1434
	move.l 8(%fp),%a0
	mov3q.l #1,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1434
	move.l %d0,ls_host_p13
	jra .L1363
.L1432:
	mov3q.l #1,%d2
	cmp.l %d4,%d2
	jge .L1336
.L1434:
	move.l 8(%fp),%a0
	moveq #126,%d1
	mvz.b 6(%a0),%d0
	cmp.l %d0,%d1
	jne .L1436
	move.b 7(%a0),%d0
	mov3q.l #1,%d2
	mov3q.l #1,%d3
	lea st+8,%a0
	and.l %d0,%d2
	lsr.l #1,%d0
	and.l %d0,%d3
	move.l %d2,fk_claim
	move.l %d3,lp_claim
	move.l (%a0),lp_claim_at
	jra .L1363
.L1436:
	subq.l #2,%d4
	tst.l %d4
	jne .L1336
	moveq #11,%d2
	cmp.l %d0,%d2
	jcs .L1336
	move.l 8(%fp),%a0
	mvz.b 7(%a0),%d0
	lsr.l #1,%d0
	jne .L1336
	move.l 8(%fp),%a0
	mvz.w 6(%a0),%d0
	move.l %d0,ls_in_v
	addq.l #1,ls_in_gen
	jra .L1363
.L1357:
	subq.l #6,%d4
	tst.l %d4
	jne .L1336
	move.l 8(%fp),%a0
	addq.l #6,%a0
	move.l 8(%fp),%d0
	add.l #12,%d0
.L1440:
	tst.b (%a0)
	jlt .L1336
	addq.l #1,%a0
	cmp.l %d0,%a0
	jne .L1440
	addq.l #1,pc_seq
	clr.l %d0
	lea pc_req,%a0
.L1441:
	move.l 8(%fp),%a1
	mov3q.l #6,%d1
	lea 6(%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1441
	addq.l #1,pc_seq
	jra .L1363
.L1354:
	tst.l %d4
	jeq .L1336
	move.l 8(%fp),%a0
	mov3q.l #1,%d2
	move.b 6(%a0),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jcs .L1336
	jne .L1443
	moveq #17,%d3
	cmp.l %d4,%d3
	jne .L1336
	move.l 8(%fp),%a0
	addq.l #7,%a0
	move.l 8(%fp),%d1
	add.l #23,%d1
.L1446:
	mvz.b (%a0),%d2
	moveq #111,%d4
	cmp.l %d2,%d4
	jcs .L1336
	addq.l #1,%a0
	cmp.l %a0,%d1
	jne .L1446
.L1443:
	addq.l #1,led_gen
	move.b %d0,led_req_mode
	clr.l %d0
	lea led_req,%a0
.L1447:
	move.l 8(%fp),%a3
	mvz.b 6(%a3),%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L1448
	moveq #16,%d3
	cmp.l %d0,%d3
	jne .L1449
.L1448:
	addq.l #1,led_gen
	jra .L1363
.L1449:
	move.l 8(%fp),%a1
	move.l %d0,%d1
	addq.l #1,%d1
	lea 6(%a1,%d1.l),%a2
	move.b (%a2),(%a0,%d0.l)
	move.l %d1,%d0
	jra .L1447
.L1356:
	moveq #14,%d5
	cmp.l %d2,%d5
	jcs .L1336
	mvz.w #21504,%d0
	btst %d2,%d0
	jeq .L1336
	move.l 8(%fp),%a0
	moveq #31,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1336
	mov3q.l #4,%d2
	cmp.l %d4,%d2
	jge .L1451
	mvz.b 10(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1336
	mov3q.l #7,%d3
	cmp.l %d4,%d3
	jne .L1451
	mvz.b 12(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1336
.L1451:
	addq.l #1,sq_gen
	clr.l %d0
	lea sq_req,%a0
.L1453:
	cmp.l %d4,%d0
	jge .L1522
	moveq #127,%d2
	move.l 8(%fp),%a1
	move.b 6(%a1,%d0.l),%d1
	and.l %d2,%d1
.L1452:
	move.b %d1,(%a0,%d0.l)
	addq.l #1,%d0
	mov3q.l #7,%d3
	cmp.l %d0,%d3
	jne .L1453
	addq.l #1,sq_gen
	jra .L1363
.L1522:
	clr.b %d1
	jra .L1452
.L1343:
	subq.l #2,%d4
	tst.l %d4
	jne .L1336
	move.l 8(%fp),%a0
	moveq #31,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L1336
	lsl.l #7,%d0
	move.l 8(%fp),%a0
	addq.l #1,pin+56
	mvz.b 6(%a0),%d1
	or.l %d0,%d1
	move.l %d1,pin+4
	jra .L1363
.L1342:
	move.l %d2,%d0
	moveq #14,%d1
	add.l #-10,%d0
	rems.l %d1,%d6:%d0
	tst.l %d6
	jne .L1523
	mov3q.l #3,%d0
.L1456:
	mov3q.l #2,%d3
	cmp.l %d4,%d3
	jge .L1457
	move.l 8(%fp),%a0
	move.b 6(%a0),%d1
	mvz.b %d1,%d5
	cmp.l %d5,%d3
	jcs .L1457
	move.b 7(%a0),%d3
	mvz.b %d3,%d7
	move.l %d7,%a0
	mov3q.l #1,%d7
	cmp.l %a0,%d7
	jcs .L1457
	tst.l %d6
	jeq .L1458
	add.l #-11,%d2
	moveq #14,%d7
	rems.l %d7,%d6:%d2
	tst.l %d6
	jne .L1457
.L1458:
	mov3q.l #4,%d2
	cmp.l %d0,%d2
	jne .L1459
	move.l 8(%fp),%a0
	mvz.b 9(%a0),%d2
	lsr.l #3,%d2
	jeq .L1459
.L1457:
	addq.l #1,ux+12
	jra .L1336
.L1523:
	mov3q.l #4,%d0
	jra .L1456
.L1459:
	ext.w %d1
	tst.b %d3
	jne .L1460
	move.l %d5,%a0
	add.l #ux,%a0
	mvz.b 3948(%a0),%d2
	mov3q.l #4,%d7
	cmp.l %d0,%d7
	jne .L1461
	move.l 8(%fp),%a0
	mvz.b 9(%a0),%d3
	cmp.l %d2,%d3
	jeq .L1462
.L1460:
	move.w %d1,%d2
	move.w #128,%a1
	mulu.w #1280,%d2
	move.l %d2,%a0
	add.l #ux+40,%a0
.L1463:
	clr.b (%a0)
	subq.l #1,%a1
	lea (10,%a0),%a0
	tst.l %a1
	jne .L1463
	mov3q.l #4,%d2
	cmp.l %d0,%d2
	jne .L1524
.L1462:
	move.l 8(%fp),%a0
	move.b 9(%a0),%d3
.L1464:
	lea ux,%a0
	lea (%a0,%d5.l),%a1
	move.b %d3,3948(%a1)
	move.l 8(%fp),%a1
	moveq #127,%d3
	mulu.w #1280,%d1
	move.l %a1,%a2
	add.l %d0,%a2
	move.b 8(%a1),%d2
	addq.l #1,%d0
	add.l #40,%d1
	and.l %d3,%d2
	move.b %d2,36(%a0,%d5.l)
.L1465:
	move.l %d0,%a0
	lea (12,%a0),%a0
	cmp.l %d4,%a0
	jlt .L1470
	addq.l #1,ux+8
	jra .L1363
.L1524:
	clr.b %d3
	jra .L1464
.L1470:
	move.b 6(%a2),%d2
	jmi .L1466
	ext.w %d2
	sub.l %a0,%a0
	mulu.w #10,%d2
	move.l %d2,%a1
	add.l %d1,%a1
	add.l #ux,%a1
.L1467:
	move.b 7(%a2,%a0.l),%d3
	moveq #94,%d6
	move.l %d3,%d2
	add.l #-32,%d2
	mvz.b %d2,%d2
	cmp.l %d2,%d6
	jcs .L1468
	move.b %d3,(%a1,%a0.l)
	addq.l #1,%a0
	moveq #9,%d5
	cmp.l %a0,%d5
	jne .L1467
.L1468:
	clr.b %d7
	move.b %d7,(%a1,%a0.l)
.L1466:
	lea (14,%a2),%a2
	add.l #14,%d0
	jra .L1465
.L1339:
	move.l 8(%fp),%a0
	moveq #96,%d0
	moveq #64,%d1
	move.b 6(%a0),%d2
	and.l %d2,%d0
	cmp.l %d0,%d1
	jne .L1525
	tst.l %d4
	jeq .L1336
	mov3q.l #1,%a0
	mov3q.l #2,%d1
.L1471:
	cmp.l %d4,%d1
	jne .L1336
	mvz.b %d2,%d0
	moveq #111,%d3
	cmp.l %d0,%d3
	jcs .L1336
	moveq #-128,%d0
	or.l %d2,%d0
	move.l 8(%fp),%a1
	lea (7,%a1),%a2
	move.b %d0,-32(%fp)
	move.b (%a2),-31(%fp)
	tst.l %a0
	jne .L1526
	move.b 8(%a1),%d1
.L1474:
	move.b %d1,-30(%fp)
	moveq #16,%d3
	move.l 1094559344,%d1
	move.l 1094559356,%a1
	move.w -66825036,%d0
	mvz.w %d0,%d0
	sub.l %a1,%d0
	add.l %d1,%d0
	mvz.w -66825028,%d1
	move.w #4096,%a1
	sub.l %d1,%d0
	and.l #4095,%d0
	move.l 1094559352,%d1
	add.l %d4,%d1
	sub.l %d0,%a1
	moveq #112,%d0
	and.l %d0,%d2
	cmp.l %d2,%d3
	jne .L1475
	tst.l %a0
	jne .L1529
	move.l 8(%fp),%a0
	tst.b 8(%a0)
	jeq .L1529
	mvz.w #512,%d0
.L1476:
	add.l %d1,%d0
	cmp.l %d0,%a1
	jge .L1477
	addq.l #1,din_drop
	jra .L1363
.L1525:
	sub.l %a0,%a0
	mov3q.l #3,%d1
	jra .L1471
.L1526:
	clr.b %d1
	jra .L1474
.L1475:
	lsr.l #5,%d2
	jeq .L1529
	mvz.w #1536,%d0
	jra .L1476
.L1529:
	moveq #8,%d0
	jra .L1476
.L1477:
	mov3q.l #3,-(%sp)
	pea -32(%fp)
	move.l %d4,-(%sp)
	jsr 1074288478
	lea (12,%sp),%sp
	addq.l #1,din_sent
	jra .L1363
.L1344:
	subq.l #3,%d4
	tst.l %d4
	jne .L1336
	move.l 8(%fp),%a0
	moveq #11,%d0
	mvz.b 6(%a0),%d2
	cmp.l %d2,%d0
	jcs .L1336
	move.b 7(%a0),%d1
	jmi .L1336
	move.b 8(%a0),%d0
	mvz.b %d0,%d3
	lsr.l #3,%d3
	jne .L1336
	ext.w %d0
	ext.w %d1
	moveq #127,%d3
	and.l -2147457096,%d3
	lsl.l #7,%d0
	lea ar,%a0
	move.b %d3,48(%a0,%d2.l)
	or.l %d1,%d0
	or.l #-32768,%d0
	move.w %d0,24(%a0,%d2.l*2)
	jra .L1363
.L1341:
	move.l ux+3880,%d3
	add.l #-10,%d2
	mov3q.l #2,%d5
	cmp.l %d2,%d5
	jcs .L1336
	move.l 8(%fp),%a0
	moveq #11,%d2
	move.b 6(%a0),%d1
	mvz.b %d1,%d0
	cmp.l %d0,%d2
	jcs .L1336
	mvz.b 7(%a0),%d0
	lsr.l #4,%d0
	jne .L1336
	tst.b 8(%a0)
	jlt .L1336
	mov3q.l #3,%d6
	cmp.l %d4,%d6
	jge .L1482
	tst.b 9(%a0)
	jlt .L1336
	mov3q.l #5,%d7
	cmp.l %d4,%d7
	jne .L1482
	tst.b 10(%a0)
	jlt .L1336
.L1482:
	move.l %d3,%d0
	sub.l ux+3884,%d0
	lea ux,%a0
	lsr.l #3,%d0
	jeq .L1483
	addq.l #1,ux+28
	jra .L1363
.L1483:
	mov3q.l #7,%d0
	and.l %d3,%d0
	move.l 8(%fp),%a2
	lea (7,%a2),%a3
	lea (8,%a2),%a4
	move.l %d0,%a1
	lea (972,%a1),%a1
	move.b %d1,(%a0,%a1.l*4)
	lea (%a0,%d0.l*4),%a1
	mov3q.l #3,%d1
	move.b (%a3),3889(%a1)
	move.b (%a4),3890(%a1)
	cmp.l %d4,%d1
	jlt .L1484
	clr.b %d2
	move.b %d2,3891(%a1)
.L1485:
	clr.b %d1
.L1487:
	add.l %d0,%a0
	addq.l #1,%d3
	move.b %d1,3952(%a0)
	move.l %d3,ux+3880
	addq.l #1,ux+16
	jra .L1363
.L1484:
	move.l 8(%fp),%a2
	subq.l #5,%d4
	lea (9,%a2),%a3
	move.b (%a3),3891(%a1)
	tst.l %d4
	jne .L1485
	move.l 8(%fp),%a1
	move.b 10(%a1),%d1
	jra .L1487
.L1355:
	subq.l #4,%d4
	tst.l %d4
	jne .L1336
	move.l 8(%fp),%a0
	addq.l #6,%a0
	move.l 8(%fp),%d1
	add.l #10,%d1
.L1490:
	mvz.b (%a0),%d0
	moveq #111,%d2
	cmp.l %d0,%d2
	jcc .L1489
	moveq #127,%d3
	cmp.l %d0,%d3
	jne .L1336
.L1489:
	addq.l #1,%a0
	cmp.l %d1,%a0
	jne .L1490
	addq.l #1,pg_gen
	clr.l %d0
	lea pg_req,%a0
.L1491:
	move.l 8(%fp),%a1
	mov3q.l #4,%d1
	lea 6(%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1491
	addq.l #1,pg_gen
	jra .L1363
.L1353:
	tst.l %d4
	jeq .L1336
	move.l 8(%fp),%a0
	moveq #127,%d1
	move.b 6(%a0),%d0
	and.l %d1,%d0
	bset #8,%d0
	move.l %d0,splash_req
	jra .L1363
.L1352:
	add.l #-10,%d2
	moveq #37,%d3
	cmp.l %d2,%d3
	jcs .L1336
	move.l 8(%fp),%a0
	moveq #127,%d1
	clr.l -32(%fp)
	moveq #127,%d4
	clr.l -28(%fp)
	moveq #14,%d3
	clr.l -24(%fp)
	clr.l -20(%fp)
	clr.l -16(%fp)
	clr.l -12(%fp)
	clr.l -8(%fp)
	clr.l -4(%fp)
	mov3q.l #1,%a1
	move.b 8(%a0),%d0
	and.l %d1,%d0
	move.b 7(%a0),%d1
	lsl.l %d3,%d0
	and.l %d4,%d1
	lsl.l #7,%d1
	or.l %d1,%d0
	move.b 6(%a0),%d1
	and.l %d4,%d1
	or.l %d1,%d0
	clr.l %d1
.L1494:
	cmp.l %d1,%d2
	jgt .L1497
	mvz.w %d0,%d0
	lea (-32,%fp),%a0
	lea mask_keys,%a1
	move.l %d0,mask_enc
	clr.l %d0
.L1498:
	move.l (%a0)+,(%a1,%d0.l*4)
	moveq #8,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1498
	mov3q.l #1,mask_set
	addq.l #1,masks
	jra .L1363
.L1497:
	move.w %d1,%d3
	move.l 8(%fp),%a0
	clr.l %d4
	mvz.b 9(%a0,%d1.l),%d6
	mulu.w #7,%d3
.L1496:
	btst %d4,%d6
	jeq .L1495
	cmp.l #255,%d3
	jgt .L1495
	moveq #31,%d5
	and.l %d3,%d5
	move.l %a1,%d7
	lsl.l %d5,%d7
	move.l %d3,%d5
	asr.l #5,%d5
	or.l %d7,-32(%fp,%d5.l*4)
.L1495:
	addq.l #1,%d4
	addq.l #1,%d3
	mov3q.l #7,%d7
	cmp.l %d4,%d7
	jne .L1496
	addq.l #1,%d1
	jra .L1494
.L1347:
	mov3q.l #5,%d3
	cmp.l %d4,%d3
	jge .L1499
	move.l 8(%fp),%a0
	moveq #63,%d3
	move.b 7(%a0),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d3
	jcs .L1499
	move.b 8(%a0),%d4
	jmi .L1499
	mvz.b 9(%a0),%d3
	lsr.l #6,%d3
	jne .L1499
	mvz.b 10(%a0),%d3
	moveq #16,%d6
	cmp.l %d3,%d6
	jcs .L1499
	add.l #-13,%d2
	moveq #32,%d7
	cmp.l %d2,%d7
	jge .L1530
.L1499:
	clr.b %d0
	addq.l #1,rx_bad
	move.b %d0,st_valid
	jra .L1335
.L1502:
	move.l 8(%fp),%a0
	moveq #94,%d5
	move.b 12(%a0,%a1.l),%d3
	add.l #-32,%d3
	mvz.b %d3,%d3
	cmp.l %d3,%d5
	jcc .L1501
	clr.b %d6
	addq.l #1,rx_bad
	move.b %d6,st_valid
	jra .L1335
.L1501:
	addq.l #1,%a1
.L1500:
	cmp.l %d2,%a1
	jlt .L1502
	moveq #44,%d7
	ext.w %d0
	muls.l %d7,%d1
	lea txt_st,%a1
	move.l 8(%fp),%a0
	mulu.w #44,%d0
	lea (9,%a0),%a3
	lea (10,%a0),%a4
	move.b %d4,(%a1,%d1.l)
	lea (%a1,%d1.l),%a2
	lea (11,%a0),%a5
	move.l %d0,%a0
	clr.l %d0
	add.l %a1,%a0
	move.b (%a3),1(%a2)
	move.b (%a4),2(%a2)
	move.b (%a5),3(%a2)
	move.b %d2,4(%a2)
.L1503:
	cmp.l %d2,%d0
	jlt .L1504
	clr.b %d0
	add.l %d1,%a1
	move.b %d0,8(%a1,%d2.l)
	jra .L1622
.L1530:
	sub.l %a1,%a1
	jra .L1500
.L1504:
	move.l 8(%fp),%a2
	lea 12(%a2,%d0.l),%a3
	move.b (%a3),8(%a0,%d0.l)
	addq.l #1,%d0
	jra .L1503
.L1346:
	tst.l %d4
	jeq .L1336
	lea txt_st+4,%a0
	moveq #64,%d0
.L1506:
	clr.b (%a0)
	subq.l #1,%d0
	lea (44,%a0),%a0
	tst.l %d0
	jne .L1506
	jra .L1622
.L1345:
	mov3q.l #5,%d1
	cmp.l %d4,%d1
	jge .L1336
	move.l 8(%fp),%a0
	moveq #15,%d4
	move.b 6(%a0),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d4
	jcs .L1336
	add.l #-13,%d2
	moveq #11,%d5
	cmp.l %d2,%d5
	jlt .L1336
	move.l 8(%fp),%a0
	lea bind_gen,%a1
	addq.l #1,(%a1,%d1.l*4)
	move.b 7(%a0),%d4
	mvz.b %d4,%d5
	lsr.l #6,%d5
	jeq .L1509
	st %d4
.L1509:
	moveq #20,%d7
	ext.w %d0
	muls.l %d7,%d1
	lea bind_in,%a0
	move.l 8(%fp),%a2
	mulu.w #20,%d0
	lea (8,%a2),%a3
	lea (9,%a2),%a4
	move.b %d4,(%a0,%d1.l)
	add.l %d1,%a0
	lea (10,%a2),%a5
	move.b (%a3),1(%a0)
	lea (11,%a2),%a3
	move.b (%a4),2(%a0)
	move.b (%a5),3(%a0)
	move.b (%a3),4(%a0)
	move.b %d2,5(%a0)
	move.l %d0,%a0
	clr.l %d0
	add.l #bind_in,%a0
.L1510:
	cmp.l %d2,%d0
	jlt .L1512
	move.l 8(%fp),%a0
	mvz.b 6(%a0),%d0
	addq.l #1,(%a1,%d0.l*4)
	jra .L1363
.L1512:
	move.l 8(%fp),%a4
	moveq #94,%d5
	move.b 12(%a4,%d0.l),%d1
	move.l %d1,%d4
	add.l #-32,%d4
	mvz.b %d4,%d4
	cmp.l %d4,%d5
	jcc .L1511
	move.b %d3,%d1
.L1511:
	move.b %d1,6(%a0,%d0.l)
	addq.l #1,%d0
	jra .L1510
.L1461:
	tst.l %d2
	jne .L1460
	jra .L1464
.L1374:
	moveq #109,%d1
	cmp.l %d0,%d1
	jne .L1376
	jra .L1514
	.size	rui_sysex, .-rui_sysex
	.align	2
	.type	pmf_free, @function
pmf_free:
	lea (-28,%sp),%sp
	clr.l %d1
	movem.l #15388,(%sp)
	lea pmf+16,%a0
.L1624:
	tst.w (%a0)
	jne .L1627
	lea pmf,%a4
	mvz.b (%a4),%d0
	cmp.l %d0,%d1
	jeq .L1628
	clr.b %d0
	lea pmo,%a3
	move.l (%a3),%d3
	move.l pmo+9096,%d2
	lea pmf+16,%a0
	move.l %a0,%a1
.L1629:
	tst.w (%a1)
	jne .L1635
	tst.b %d0
	jeq .L1636
	move.l %d2,pmo+9096
	move.l %d3,(%a3)
.L1636:
	clr.w (%a0)
	clr.b %d1
	sub.l #pmf+16,%a0
	move.l %a0,%d0
	asr.l #4,%d0
	lea pmo+3464,%a0
	move.b %d0,(%a4)
	move.l pmo+104,%d0
.L1639:
	tst.l %d0
	jne .L1637
	tst.b %d1
	jeq .L1638
	clr.l pmo+104
.L1638:
	lea pmf+3,%a0
	mov3q.l #1,%d0
	move.b (%a0),pmf+1
	jra .L1623
.L1627:
	move.b 2(%a0),%d0
	mvz.b %d0,%d2
	lsr.l #1,%d2
	jne .L1640
	tst.b %d0
	jeq .L1626
	tst.l 12(%a0)
	seq %d0
.L1651:
	mvs.b %d0,%d0
	neg.l %d0
.L1625:
	add.l %d0,%d1
	lea (16,%a0),%a0
	jra .L1624
.L1626:
	tst.l 4(%a0)
	seq %d0
	jra .L1651
.L1640:
	clr.l %d0
	jra .L1625
.L1628:
	jsr (pmf_fall.isra.0)
	clr.l %d0
.L1623:
	movem.l (%sp),#15388
	lea (28,%sp),%sp
	rts
.L1635:
	move.b 2(%a1),%d1
	mvz.b %d1,%d4
	move.l %d4,%a2
	mov3q.l #1,%d4
	cmp.l %a2,%d4
	jcs .L1631
	tst.b %d1
	jeq .L1632
	tst.l 12(%a1)
	jeq .L1633
.L1631:
	move.l (%a1),(%a0)
	move.l 4(%a1),4(%a0)
	move.l 8(%a1),8(%a0)
	move.l 12(%a1),12(%a0)
	lea (16,%a0),%a0
	jra .L1634
.L1632:
	tst.l 4(%a1)
	jne .L1631
.L1633:
	mvz.b 3(%a1),%d0
	moveq #44,%d1
	subq.l #1,%d3
	clr.b %d4
	muls.l %d1,%d0
	lea (%a3,%d0.l),%a2
	mvz.b 3464(%a2),%d0
	mvz.b 3465(%a2),%d1
	lea (3464,%a2),%a5
	move.b %d4,3466(%a2)
	subq.l #1,%d0
	lsl.l #6,%d0
	clr.l 3468(%a2)
	clr.b (%a5)
	add.l %a3,%d0
	add.l %d1,%d0
	move.l %d0,%a2
	move.b 3(%a1),%d0
	move.b %d4,584(%a2)
	lea (%a3,%d2.l),%a2
	addq.l #1,%d2
	move.b %d0,9100(%a2)
	moveq #1,%d0
.L1634:
	lea (16,%a1),%a1
	jra .L1629
.L1641:
	moveq #1,%d1
	move.l %d2,%d0
	jra .L1639
.L1637:
	move.l %d0,%d2
	moveq #44,%d3
	subq.l #1,%d2
	muls.l %d2,%d3
	tst.b (%a0,%d3.l)
	jeq .L1641
	tst.b %d1
	jeq .L1638
	move.l %d0,pmo+104
	jra .L1638
	.size	pmf_free, .-pmf_free
	.align	2
	.type	ov_suffix, @function
ov_suffix:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l 16(%sp),%d1
	clr.l %d0
.L1653:
	move.l 20(%sp),%a0
	tst.b (%a0,%d0.l)
	jne .L1654
	cmp.l %d1,%d0
	jle .L1659
.L1657:
	clr.l %d0
.L1652:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L1654:
	addq.l #1,%d0
	jra .L1653
.L1658:
	move.l 20(%sp),%a2
	mvs.b (%a0,%a1.l),%d2
	mvs.b (%a2,%a1.l),%d1
	cmp.l %d2,%d1
	jne .L1657
	addq.l #1,%a1
.L1655:
	cmp.l %a1,%d0
	jne .L1658
	mov3q.l #1,%d0
	jra .L1652
.L1659:
	add.l 12(%sp),%d1
	sub.l %a1,%a1
	move.l %d1,%a0
	sub.l %d0,%a0
	jra .L1655
	.size	ov_suffix, .-ov_suffix
	.text
.LC0:
	.string	"List"
.LC1:
	.string	"Browser"
.LC2:
	.string	"MenuView"
.LC3:
	.string	"QuickMuteMenuView"
.LC4:
	.string	"Window"
.LC5:
	.string	"ListView"
	.text
	.align	2
	.type	overlay, @function
overlay:
	lea (-20,%sp),%sp
	move.l 24(%sp),%d0
	movem.l #7180,(%sp)
	cmp.l ov_vt.l,%d0
	jne .L1661
.L1673:
	move.l ov_is,%d0
	jra .L1660
.L1661:
	move.l %d0,%d1
	add.l #-1073742852,%d1
	move.l %d0,ov_vt
	clr.l ov_is
	clr.l ov_list
	addq.l #1,ov_n
	cmp.l #2997243,%d1
	jls .L1663
.L1664:
	clr.l %d0
.L1660:
	movem.l (%sp),#7180
	lea (20,%sp),%sp
	rts
.L1663:
	mov3q.l #3,%d1
	and.l %d0,%d1
	tst.l %d1
	jne .L1664
	move.l %d0,%a0
	move.l -4(%a0),%d0
	move.l %d0,%d1
	add.l #-1073742848,%d1
	cmp.l #2997247,%d1
	jhi .L1664
	btst #0,%d0
	jne .L1664
	move.l %d0,%a0
	move.l 4(%a0),%a2
	move.l %a2,%d0
	add.l #-1073742848,%d0
	cmp.l #2997247,%d0
	jhi .L1664
.L1665:
	move.b (%a2),%d0
	moveq #9,%d1
	add.l #-48,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcc .L1666
	clr.l %d2
.L1667:
	tst.b (%a2,%d2.l)
	jne .L1668
	pea .LC5
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	lea ov_suffix,%a3
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jne .L1670
	pea .LC0
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jne .L1670
	pea .LC1
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
.L1670:
	pea .LC2
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	move.l %d0,ov_list
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1671
	moveq #17,%d1
	cmp.l %d2,%d1
	jne .L1672
	pea .LC3
	pea 17.w
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
.L1672:
	move.l %d0,ov_is
	jra .L1673
.L1666:
	addq.l #1,%a2
	jra .L1665
.L1668:
	addq.l #1,%d2
	moveq #48,%d0
	cmp.l %d2,%d0
	jne .L1667
	jra .L1664
.L1671:
	pea .LC4
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1674
	mov3q.l #1,ov_is
	jra .L1673
.L1674:
	lea ov_names,%a4
	clr.l %d3
.L1678:
	move.l (%a4)+,%a0
	clr.l %d0
.L1675:
	tst.b (%a0,%d0.l)
	jne .L1676
	cmp.l %d0,%d2
	jne .L1677
	move.l %a0,-(%sp)
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1677
	mov3q.l #1,ov_is
.L1677:
	addq.l #1,%d3
	moveq #14,%d0
	cmp.l %d3,%d0
	jne .L1678
	jra .L1673
.L1676:
	addq.l #1,%d0
	jra .L1675
	.size	overlay, .-overlay
	.text
.LC6:
	.string	"PageView"
	.text
	.align	2
	.type	lp_is_view, @function
lp_is_view:
	move.l 4(%sp),%a0
	move.l (%a0),%d0
	move.l %d0,%d1
	add.l #-1073742852,%d1
	cmp.l #2997243,%d1
	jls .L1690
.L1692:
	clr.l %d0
.L1689:
	rts
.L1690:
	mov3q.l #3,%d1
	and.l %d0,%d1
	tst.l %d1
	jne .L1692
	move.l %d0,%a1
	move.l -4(%a1),%d0
	move.l %d0,%d1
	add.l #-1073742848,%d1
	cmp.l #2997247,%d1
	jhi .L1692
	mov3q.l #3,%d1
	and.l %d0,%d1
	tst.l %d1
	jne .L1692
	move.l %d0,%a1
	move.l 4(%a1),%a0
	move.l %a0,%d0
	add.l #-1073742848,%d0
	cmp.l #2997247,%d0
	jhi .L1692
.L1693:
	move.b (%a0),%d0
	moveq #9,%d1
	add.l #-48,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcc .L1694
	clr.l %d0
.L1695:
	tst.b (%a0,%d0.l)
	jne .L1696
	pea .LC6
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	jsr ov_suffix
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1689
	move.l 4(%sp),%a0
	moveq #53,%d1
	cmp.l 136(%a0),%d1
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L1689
.L1694:
	addq.l #1,%a0
	jra .L1693
.L1696:
	addq.l #1,%d0
	moveq #48,%d1
	cmp.l %d0,%d1
	jne .L1695
	jra .L1692
	.size	lp_is_view, .-lp_is_view
	.align	2
	.type	sv_tick, @function
sv_tick:
	lea (-52,%sp),%sp
	movem.l #31996,(%sp)
	move.l 56(%sp),%a4
	sub.l %a5,%a5
	clr.l sv+80
	clr.l sv+128
	move.l 28(%a4),%a3
	clr.l %d7
	clr.l sv+148
	clr.l %d5
	clr.l %d3
	move.b 1093765506,%d6
	move.l %a4,-(%sp)
	jsr pick_view
	addq.l #4,%sp
	clr.l lp+4
	mov3q.l #1,sv+144
	lea (20,%a4),%a0
	sub.l %a6,%a6
	move.l %d0,sv+152
	clr.l 44(%sp)
	clr.l %d0
	mvz.b %d6,%d4
	move.l %a0,48(%sp)
.L1708:
	tst.l %a3
	jeq .L1722
	cmp.l 48(%sp),%a3
	jeq .L1722
	move.l 8(%a3),%a2
	tst.l %a2
	jne .L1709
.L1731:
	clr.l %d2
.L1710:
	move.l sv+128,%a2
	tst.l %a2
	jeq .L1736
	addq.l #1,sv+136
	tst.l sv+144
	jne .L1737
	tst.l 140(%a2)
	jeq .L1737
	moveq #11,%d0
	cmp.l %d4,%d0
	jlt .L1737
	move.b %d6,%d1
	moveq #127,%d0
	and.l -2147457096,%d0
	ext.w %d1
	mulu.w #2531,%d0
	mulu.w #152,%d1
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	move.l %d0,-(%sp)
	move.l %d4,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L1737
	move.l (%a2),%a0
	clr.l -(%sp)
	move.l %a2,-(%sp)
	move.l 96(%a0),%a0
	jsr (%a0)
	moveq #1,%d0
	addq.l #1,sv+140
	addq.l #8,%sp
	move.b %d0,32(%a4)
.L1737:
	lea (140,%a2),%a2
	move.l (%a2),sv+132
.L1736:
	tst.l %d2
	jne .L1738
	move.l %d4,%d0
	addq.l #1,%d0
	cmp.l ls_smpl.l,%d0
	jne .L1740
	moveq #11,%d1
	cmp.l %d4,%d1
	jlt .L1740
	move.l sv+148,%d2
	tst.l %d2
	jeq .L1740
.L1763:
	move.b %d6,%d1
	moveq #127,%d0
	and.l -2147457096,%d0
	ext.w %d1
	mulu.w #2531,%d0
	mulu.w #152,%d1
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	move.b (%a0),%d3
	mvz.b %d3,%d5
	move.l %d5,-(%sp)
	move.l %d4,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L1740
	tst.b sv.l
	jeq .L1741
	mvz.b sv+1,%d0
	cmp.l %d4,%d0
	jne .L1741
	mvz.b sv+2,%d0
	cmp.l %d0,%d5
	jeq .L1742
.L1741:
	moveq #1,%d4
	move.w #257,%d0
	move.b %d6,sv+1
	move.b %d3,sv+2
	move.b %d6,sv+5
	lea commits,%a0
	move.l (%a0),sv+12
	addq.l #1,sv+56
	move.b %d4,sv
	move.b %d4,sv+4
	move.w %d0,sv+6
.L1742:
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	seq %d4
	move.b sv,%d5
	neg.l %d4
	move.b %d4,sv+3
	tst.b %d5
	jeq .L1745
	mov3q.l #1,%d1
	cmp.l %d2,%d1
	jeq .L1746
.L1745:
	mov3q.l #-1,%d0
.L1747:
	move.l 60(%sp),%a0
	move.l %d0,sv+116
	cmp.l sv+20.l,%a0
	jeq .L1753
	clr.l sv+16
	sub.l %a0,%a0
.L1754:
	move.l 60(%sp),%d1
	move.l st+4,%a1
	move.l %d1,sv+20
	move.l sv+12,%d1
	move.l st+972,%d7
	tst.b %d5
	jeq .L1755
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jne .L1756
.L1755:
	clr.l %d3
.L1757:
	cmp.l commits.l,%d1
	sne %d0
	tst.l %a1
	sne %d1
	tst.l %d7
	sne %d7
	add.l %d4,%d4
	move.b %d3,%d6
	move.b %d3,sv+8
	neg.l %d0
	neg.l %d1
	lsl.l #4,%d1
	lsl.l #2,%d0
	neg.l %d7
	lsl.l #5,%d7
	or.l %d1,%d0
	or.l %d5,%d0
	or.l %d7,%d0
	or.l %d4,%d0
	moveq #19,%d4
	cmp.l %a0,%d4
	scs %d1
	mvz.b sv+101,%d4
	neg.l %d1
	lsl.l #3,%d1
	or.l %d1,%d0
	move.l %d3,%d1
	lsl.l #6,%d1
	or.l %d1,%d0
	mvz.b %d0,%d1
	cmp.l %d4,%d1
	jne .L1758
	move.l sv+104,%a0
	cmp.l sv+88.l,%a0
	jne .L1758
	tst.l %d2
	jeq .L1759
	move.l st+8,%d1
	moveq #19,%d4
	sub.l sv+108,%d1
	cmp.l %d1,%d4
	jge .L1759
.L1758:
	moveq #1,%d1
	move.b %d1,sv+102
.L1759:
	move.b %d0,sv+100
	mvz.b %d6,%d0
	mvz.b sv+9,%d1
	cmp.l %d0,%d1
	jeq .L1707
	tst.l %d3
	jeq .L1761
	addq.l #1,sv+72
	mov3q.l #-1,st+20
	mov3q.l #1,st+344
.L1762:
	moveq #1,%d0
	move.b %d6,sv+9
	move.b %d0,32(%a4)
.L1707:
	movem.l (%sp),#31996
	lea (52,%sp),%sp
	rts
.L1709:
	move.l (%a2),%d2
	tst.l %d3
	jeq .L1711
	cmp.l #1075718412,%d2
	jeq .L1712
	cmp.l #1075712228,%d2
	jeq .L1712
	cmp.l #1075719596,%d2
	jeq .L1712
	cmp.l #1075717140,%d2
	jne .L1711
.L1712:
	move.l (%a3),%a3
.L1713:
	addq.l #1,%d7
	moveq #16,%d1
	cmp.l %d7,%d1
	jne .L1708
.L1722:
	cmp.l sv+84.l,%d0
	jne .L1726
	cmp.l sv+88.l,%a5
	jeq .L1727
.L1726:
	move.l %d0,sv+84
	move.l %a5,sv+88
	clr.l sv+96
.L1728:
	move.l %d7,sv+92
	tst.l %d5
	jeq .L1729
	moveq #16,%d0
	cmp.l %d7,%d0
	jeq .L1729
	tst.l %a3
	jne .L1730
.L1729:
	clr.l sv+80
	jra .L1731
.L1711:
	move.l %a2,-(%sp)
	jsr lp_is_view
	move.l %d2,%a5
	addq.l #4,%sp
	tst.l %d0
	jeq .L1714
	move.l %a2,lp+4
.L1714:
	cmp.l #1075721468,%d2
	jne .L1715
	move.l %a2,sv+80
	mov3q.l #1,%d5
.L1716:
	tst.l %d3
	jeq .L1718
	lea sv_covers,%a1
	clr.l %d0
.L1719:
	cmp.l (%a1),%d2
	jne .L1721
.L1767:
	move.l %d3,%a6
.L1718:
	cmp.l #1076055292,%d2
	seq %d2
	move.l (%a3),%a3
	move.l %a2,%d0
	mvs.b %d2,%d2
	neg.l %d2
	or.l %d2,%d3
	jra .L1713
.L1715:
	cmp.l #1075720560,%d2
	jne .L1717
	mov3q.l #2,%d0
	or.l %d0,%d5
	move.l %a2,sv+128
	jra .L1716
.L1717:
	cmp.l #1075628548,%d2
	jne .L1716
	tst.b 127(%a2)
	sne %d0
	move.l %a6,%d1
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d1
	move.l %d1,%a6
	jra .L1716
.L1721:
	addq.l #4,%a1
	addq.l #1,%d0
	moveq #8,%d1
	cmp.l %d0,%d1
	jne .L1719
	move.l %d2,-(%sp)
	jsr overlay
	addq.l #4,%sp
	tst.l %d0
	jne .L1767
	move.l %d3,44(%sp)
	jra .L1718
.L1727:
	move.l sv+96,%d0
	cmp.l #65534,%d0
	jhi .L1728
	addq.l #1,%d0
	move.l %d0,sv+96
	jra .L1728
.L1730:
	mov3q.l #1,%d1
	eor.l %d1,%d3
	move.l %a6,%d0
	or.l %d0,%d3
	tst.l 44(%sp)
	jeq .L1733
	cmp.l #1076055292,%a5
	jeq .L1733
	moveq #59,%d1
	cmp.l sv+96.l,%d1
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d3
.L1733:
	mov3q.l #1,%d2
	and.l %d5,%d2
	move.l %d3,sv+144
	btst #0,%d5
	jne .L1735
	addq.l #1,%d3
	clr.l sv+80
	move.l %d3,sv+148
	jra .L1710
.L1735:
	move.l %d3,%d2
	addq.l #1,%d2
	jra .L1710
.L1746:
	move.l 1100949720,%a2
	move.l %a2,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L1745
	jsr sq_grid
	tst.l %d0
	jeq .L1745
	move.l 348(%a2),%d1
	tst.l %d1
	jeq .L1823
	clr.l %d0
	jra .L1748
.L1750:
	addq.l #1,%d0
.L1748:
	btst %d0,%d1
	jeq .L1750
	jra .L1747
.L1823:
	move.l 344(%a2),%d1
	clr.l %d0
	tst.l %d1
	jeq .L1745
.L1751:
	btst %d0,%d1
	jeq .L1752
	add.l #32,%d0
	jra .L1747
.L1752:
	addq.l #1,%d0
	jra .L1751
.L1753:
	move.l sv+16,%a0
	cmp.l #65534,%a0
	jhi .L1754
	addq.l #1,%a0
	move.l %a0,sv+16
	jra .L1754
.L1756:
	cmp.l commits.l,%d1
	jeq .L1755
	moveq #19,%d0
	cmp.l %a0,%d0
	jcs .L1755
	move.l %a1,%d3
	or.l %d7,%d3
	seq %d3
	mvs.b %d3,%d3
	neg.l %d3
	jra .L1757
.L1761:
	subq.l #2,%d2
	tst.l %d2
	jne .L1762
	addq.l #1,sv+76
	jra .L1762
.L1738:
	moveq #11,%d1
	cmp.l %d4,%d1
	jge .L1763
	clr.l %d2
.L1740:
	tst.b sv.l
	jeq .L1742
	clr.b %d1
	moveq #1,%d4
	lea sv+1,%a0
	move.b (%a0),sv+5
	addq.l #1,sv+60
	move.b %d1,sv
	move.b %d4,sv+4
	move.b %d1,sv+6
	jra .L1742
	.size	sv_tick, .-sv_tick
	.align	2
	.type	leave, @function
leave:
	tst.l st+4
	jeq .L1824
	clr.l st+4
	jsr ovl_pub
	addq.l #1,st+52
	clr.l st+1038
	clr.l st+1058
	clr.l st+196
	tst.l nk
	jeq .L1826
	moveq #-33,%d0
	moveq #32,%d1
	and.l %d0,st+240
	or.l %d1,st+272
	clr.l nk
.L1826:
	clr.l %d0
	lea kq_nodown,%a1
	lea kq_owed,%a0
.L1827:
	clr.l (%a1,%d0.l)
	moveq #32,%d1
	clr.l (%a0,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L1827
	lea commits,%a0
	moveq #1,%d1
	mvs.b 11(%sp),%d0
	clr.l kq_owes
	move.l (%a0),sv+12
	move.l %d0,st+296
	clr.b %d0
	move.b %d1,st+161
	move.b 11(%sp),%d1
	move.b %d0,st+163
	move.b %d0,st+993
	move.b %d1,st+162
	tst.l sq+408
	jne .L1828
	clr.l st+1006
	jsr led_restore
.L1828:
	moveq #1,%d0
	move.l 4(%sp),%a0
	move.b %d0,32(%a0)
.L1824:
	rts
	.size	leave, .-leave
	.align	2
	.type	isr_send, @function
isr_send:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d0
	move.l 12(%sp),%d1
	tst.l rui_quiet
	jne .L1832
	mov3q.l #1,%d2
	cmp.l 1094562388.l,%d2
	jne .L1832
	move.l %d1,12(%sp)
	move.l %d0,8(%sp)
	move.l (%sp)+,%d2
	jra (isr_send_any.part.0)
.L1832:
	move.l (%sp)+,%d2
	clr.l %d0
	rts
	.size	isr_send, .-isr_send
	.align	2
	.type	enter, @function
enter:
	tst.l st+4
	jne .L1834
	tst.l st
	jeq .L1834
	tst.l st+972
	jeq .L1836
	clr.l st+972
	mov3q.l #6,st+988
.L1836:
	mov3q.l #1,st+4
	jsr ovl_pub
	clr.l st+12
	mov3q.l #-1,st+20
	lea commits,%a0
	moveq #16,%d0
	move.l (%a0),st+24
	addq.l #1,st+48
	lea st+96,%a0
.L1837:
	clr.l (%a0)+
	subq.l #1,%d0
	tst.l %d0
	jne .L1837
	lea st+408,%a0
.L1838:
	clr.l (%a0)+
	moveq #16,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1838
	mvz.b 15(%sp),%d0
	clr.l st+196
	move.l %d0,-(%sp)
	jsr lp_other
	addq.l #4,%sp
	move.w #4095,%a0
	mvz.b 11(%sp),%d0
	move.b 11(%sp),%d1
	bset #8,%d0
	move.w %a0,ar+60
	move.l 4(%sp),%a0
	move.b %d1,st+162
	moveq #1,%d1
	move.l %d0,st+296
	moveq #1,%d0
	move.b %d1,mr+13
	move.b %d1,mr+19
	move.b %d0,st+161
	move.b %d0,st+163
	move.b 15(%sp),%d0
	move.b %d0,st+993
	move.b %d1,32(%a0)
.L1834:
	rts
	.size	enter, .-enter
	.align	2
	.type	queue_key, @function
queue_key:
	lea (-20,%sp),%sp
	movem.l #1084,(%sp)
	move.l 24(%sp),%d3
	tst.l txsx_test
	jeq .L1842
	move.l st+8,%d0
	mov3q.l #1,txsx_test_on
	add.l txsx_test,%d0
	clr.l txsx_test
	move.l %d0,txsx_test_end
.L1842:
	tst.l kq_owes
	jeq .L1843
	jsr (kq_owed_in.part.0)
.L1843:
	moveq #31,%d1
	mov3q.l #1,%d0
	and.l %d3,%d1
	move.l %d3,%d2
	lsr.l #5,%d2
	lea kq_nodown,%a0
	move.l (%a0,%d2.l*4),%d4
	lsl.l %d1,%d0
	tst.l 28(%sp)
	jeq .L1844
	move.l %d0,%d1
	not.l %d1
	and.l %d4,%d1
	move.l %d1,(%a0,%d2.l*4)
	tst.l kq_owes
	jne .L1845
	move.l st+196,%d1
	moveq #15,%d5
	move.l %d1,%a1
	addq.l #6,%a1
	cmp.l %a1,%d5
	jcc .L1846
.L1845:
	or.l %d0,%d4
	addq.l #1,st+44
	move.l %d4,(%a0,%d2.l*4)
.L1841:
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	rts
.L1844:
	move.l %d4,%d1
	and.l %d0,%d1
	tst.l %d1
	jeq .L1848
	not.l %d0
	and.l %d4,%d0
	move.l %d0,(%a0,%d2.l*4)
	jra .L1841
.L1848:
	move.l st+196,%d1
	moveq #15,%d4
	cmp.l %d1,%d4
	jcc .L1846
	move.l %d1,%a1
	subq.l #1,%a1
	lea st+164,%a0
.L1849:
	tst.l %a1
	jlt .L1850
	mvz.b (%a0,%a1.l*2),%d4
	cmp.l %d4,%d3
	jne .L1851
	move.l %a1,%d3
	add.l %d3,%d3
	move.l %d3,%d4
	add.l #st,%d4
	move.l %d4,%a2
	tst.b 165(%a2)
	jeq .L1850
	add.l %d3,%a0
.L1852:
	addq.l #1,%a1
	cmp.l %d1,%a1
	jlt .L1853
	subq.l #1,%d1
	move.l %d1,st+196
	addq.l #1,st+44
	jra .L1841
.L1851:
	subq.l #1,%a1
	jra .L1849
.L1853:
	addq.l #2,%a0
	move.b (%a0),-2(%a0)
	move.b 1(%a0),-1(%a0)
	jra .L1852
.L1850:
	lea kq_owed,%a0
	move.l (%a0,%d2.l*4),%d1
	move.l %d1,%d3
	and.l %d0,%d3
	tst.l %d3
	jne .L1841
	or.l %d0,%d1
	addq.l #1,kq_owes
	move.l %d1,(%a0,%d2.l*4)
	jra .L1841
.L1846:
	lea st,%a0
	move.l %d1,%d0
	add.l #82,%d0
	move.b %d3,(%a0,%d0.l*2)
	lea (%a0,%d1.l*2),%a0
	addq.l #1,%d1
	move.l %d1,st+196
	move.b 31(%sp),165(%a0)
	jra .L1841
	.size	queue_key, .-queue_key
	.align	2
	.type	flush, @function
flush:
	link.w %fp,#-44
	movem.l #15372,(%sp)
	tst.b st+992.l
	jeq .L1858
	move.l st+8,%d0
	cmp.l #16383,%d0
	jls .L1859
	mvz.w #16383,%d0
.L1859:
	move.l #-260222380,%d1
	move.l %d1,-13(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	move.w #13569,%d3
	move.b %d1,-7(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.w %d3,-9(%fp)
	move.w #32575,%d3
	move.b %d0,-6(%fp)
	moveq #2,%d0
	move.w %d3,-5(%fp)
	move.b %d0,-3(%fp)
	tst.b fxg+4.l
	sne %d0
	neg.l %d0
	lsl.l #4,%d0
	tst.b lf2.l
	jeq .L1887
	tst.b fxg+4.l
	sne %d1
	mvs.b %d1,%d1
	neg.l %d1
	lsl.l #5,%d1
.L1860:
	or.l %d1,%d0
	moveq #9,%d1
	moveq #-9,%d3
	clr.l ms
	or.l %d1,%d0
	move.b %d3,-1(%fp)
	move.b %d0,-2(%fp)
	tst.l st+1106
	jeq .L1861
	clr.l ms+152
	clr.l ms+16
	clr.l ms+60
	clr.l ms+4
	clr.l ms+8
.L1861:
	pea 13.w
	pea -13(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1857
	clr.b %d0
	addq.l #1,st+968
	addq.l #1,qp+8
	mov3q.l #1,qp+48
	mov3q.l #1,qp+100
	move.b %d0,st+992
	tst.l st+1106
	jeq .L1858
	moveq #1,%d1
	addq.l #1,pmo+68
	clr.l st+1106
	move.b %d1,hook_gate+1
.L1858:
	tst.b st+161.l
	jeq .L1865
	move.w st+162,%d1
	move.w #12289,%a0
	lea st+993,%a1
	move.b (%a1),-7(%fp)
	pea 10.w
	move.l #-260222380,%d3
	pea -13(%fp)
	move.l %d3,-13(%fp)
	mvz.w %d1,%d0
	lsl.l #8,%d1
	lsr.l #8,%d0
	move.w %a0,-9(%fp)
	add.l %d1,%d0
	move.w %d0,-6(%fp)
	moveq #-9,%d0
	move.b %d0,-4(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1857
	clr.b %d1
	move.b %d1,st+161
.L1865:
	move.w #18945,%a5
	lea ls+4,%a3
	sub.l %a2,%a2
	move.l %fp,%d2
	add.l #-13,%d2
	move.l %a3,-20(%fp)
	lea send,%a4
.L1867:
	cmp.l ls+28.l,%a2
	jcs .L1871
.L1870:
	move.l ls+28,%d3
	move.l %a2,%d0
	clr.l %d1
	move.l %d3,-20(%fp)
.L1872:
	cmp.l -20(%fp),%d0
	jcs .L1874
	move.l -20(%fp),%d1
	sub.l %a2,%d1
	move.l %d1,-20(%fp)
	move.l %d1,ls+28
	tst.l %d1
	jne .L1857
	lea st+164,%a2
	move.l %a2,%a3
	lea send3,%a4
.L1875:
	move.l -20(%fp),%d3
	cmp.l st+196.l,%d3
	jcc .L1879
	move.b (%a3),%d0
	mvz.b 1(%a3),%d1
	moveq #127,%d3
	move.l %d1,-(%sp)
	mov3q.l #1,%d1
	and.l %d0,%d3
	lsr.l #7,%d0
	and.l %d0,%d1
	move.l %d3,-(%sp)
	move.l %d1,-(%sp)
	pea 49.w
	jsr (%a4)
	lea (16,%sp),%sp
	tst.l %d0
	jne .L1876
.L1879:
	move.l st+196,%d0
	move.l -20(%fp),%d1
.L1877:
	cmp.l %d0,%d1
	jcs .L1880
	sub.l -20(%fp),%d0
	move.l %d0,st+196
	tst.l %d0
	jne .L1857
	move.l kq_owes,%d2
	tst.l %d2
	jeq .L1881
	movem.l -44(%fp),#15372
	unlk %fp
	jra (kq_owed_in.part.0)
.L1887:
	clr.l %d1
	jra .L1860
.L1871:
	move.w #-2304,%d0
	move.l -20(%fp),%a0
	move.l #-260222380,%d3
	move.w %a5,-9(%fp)
	move.l %d3,-13(%fp)
	lea (1,%a0),%a1
	move.b (%a1),-6(%fp)
	lea (2,%a0),%a1
	move.b (%a0),-7(%fp)
	move.w %d0,-2(%fp)
	move.b 5(%a0),%d0
	move.b (%a1),-5(%fp)
	lea (3,%a0),%a1
	move.b (%a1),-4(%fp)
	lea (4,%a0),%a1
	move.b (%a1),-3(%fp)
	tst.b %d0
	jeq .L1888
	moveq #-9,%d1
	move.b %d0,-2(%fp)
	moveq #13,%d0
	move.b %d1,-1(%fp)
.L1868:
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
	tst.l %d0
	jeq .L1870
	addq.l #6,-20(%fp)
	addq.l #1,%a2
	jra .L1867
.L1888:
	moveq #12,%d0
	jra .L1868
.L1874:
	mov3q.l #6,%d2
	muls.l %d0,%d2
	move.l %a3,%a1
	sub.l %a0,%a0
	sub.l %d1,%a1
.L1873:
	lea (%a1,%d1.l),%a5
	addq.l #1,%a0
	move.b (%a5,%d2.l),(%a1)+
	mov3q.l #6,%d3
	cmp.l %a0,%d3
	jne .L1873
	addq.l #1,%d0
	subq.l #6,%d1
	jra .L1872
.L1876:
	addq.l #2,%a3
	addq.l #1,-20(%fp)
	jra .L1875
.L1880:
	move.l -20(%fp),%a0
	addq.l #1,%d1
	move.b (%a2,%a0.l*2),(%a2)
	lea 1(%a2,%a0.l*2),%a1
	addq.l #2,%a2
	move.b (%a1),-1(%a2)
	jra .L1877
.L1881:
	lea st+96,%a3
	lea send3,%a4
.L1886:
	move.l (%a3)+,-20(%fp)
	tst.l -20(%fp)
	jeq .L1882
	moveq #-63,%d0
	cmp.l -20(%fp),%d0
	jle .L1883
	moveq #-63,%d1
.L1903:
	move.l %d1,-20(%fp)
.L1884:
	mvz.b st+160,%d0
	move.l %d2,%d3
	mvz.b %d3,%d3
	move.l %d0,-(%sp)
	move.l -20(%fp),%d0
	add.l #64,%d0
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	move.l %d3,-(%sp)
	pea 50.w
	jsr (%a4)
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L1857
	move.l -20(%fp),%d1
	sub.l %d1,-4(%a3)
	move.l st+64,%d1
	tst.l %d1
	jeq .L1882
	move.l -66650100,%d0
	sub.l %d1,%d0
	move.l %d0,st+68
	add.l %d0,st+316
	addq.l #1,st+320
	cmp.l st+324.l,%d0
	jls .L1885
	move.l %d0,st+324
.L1885:
	clr.l st+64
.L1882:
	addq.l #1,%d2
	moveq #16,%d3
	cmp.l %d2,%d3
	jne .L1886
.L1857:
	movem.l -44(%fp),#15372
	unlk %fp
	rts
.L1883:
	moveq #63,%d3
	cmp.l -20(%fp),%d3
	jge .L1884
	moveq #63,%d1
	jra .L1903
	.size	flush, .-flush
	.text
.LC7:
	.string	"NOT LOCKABLE"
	.text
	.align	2
	.type	ls_enc, @function
ls_enc:
	lea (-20,%sp),%sp
	movem.l #124,(%sp)
	move.b ls,%d3
	move.l 24(%sp),%d2
	move.l 28(%sp),%d5
	tst.b %d3
	jeq .L1905
	tst.l ls+40
	jeq .L1906
	move.b ls+2,%d0
	add.l #-40,%d0
	mvz.b %d0,%d0
	lsr.l #1,%d0
	jeq .L1906
	mov3q.l #7,%d0
	cmp.l %d2,%d0
	jne .L1906
	add.l %d5,st+124
.L1933:
	jsr flush
	jra .L1907
.L1906:
	mvz.b ls+129,%d0
	cmp.l %d0,%d2
	jeq .L1905
	mov3q.l #3,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L1920:
	clr.l %d0
	jra .L1904
.L1905:
	moveq #-5,%d0
	and.l %d2,%d0
	lea st,%a0
	or.l st+972,%d0
	jne .L1920
	tst.b %d3
	jne .L1910
	tst.l %d2
	jne .L1911
	tst.b sv.l
	jeq .L1920
	tst.b sv+8.l
	jeq .L1920
	move.b sv+2,%d6
	mvz.b %d6,%d4
	move.l %d4,-(%sp)
	jsr ls_banked
	addq.l #4,%sp
	tst.l %d0
	jne .L1914
	moveq #45,%d1
	cmp.l %d4,%d1
	jeq .L1914
	moveq #43,%d1
	cmp.l %d4,%d1
	jne .L1904
.L1914:
	lea sv+1,%a0
	moveq #45,%d0
	move.b (%a0),ls+1
	move.b %d6,ls+2
	cmp.l %d4,%d0
	jeq .L1919
	moveq #43,%d1
	cmp.l %d4,%d1
	jne .L1915
.L1919:
	moveq #10,%d3
.L1915:
	move.b %d3,ls+128
.L1916:
	tst.l ms
	jeq .L1917
	tst.l ms+16
	jeq .L1917
	clr.l ls_smpl
	tst.l %d5
	jeq .L1920
	pea .LC7
	addq.l #1,ms+248
	jsr ms_say
	addq.l #4,%sp
.L1907:
	mov3q.l #1,%d0
.L1904:
	movem.l (%sp),#124
	lea (20,%sp),%sp
	rts
.L1911:
	jsr ls_p13
	tst.l %d0
	jeq .L1904
	moveq #46,%d1
	move.b 1093765506,%d0
	move.b %d1,ls+2
	moveq #12,%d1
	move.b %d0,ls+1
	mvz.b %d0,%d0
	addq.l #1,%d0
	move.l %d0,ls_smpl
	move.b %d1,ls+128
	jra .L1916
.L1917:
	moveq #1,%d0
	lea st+8,%a0
	move.l (%a0),ls+130
	clr.l -(%sp)
	mov3q.l #1,-(%sp)
	move.b %d2,ls+129
	addq.l #1,ls+80
	move.b %d0,ls
	jsr ls_queue
	jsr flush
	addq.l #8,%sp
	jra .L1907
.L1910:
	mvz.b ls+129,%d0
	addq.l #1,ls+88
	add.l %d5,96(%a0,%d0.l*4)
	jra .L1933
	.size	ls_enc, .-ls_enc
	.align	2
	.type	fxo_build, @function
fxo_build:
	lea (-176,%sp),%sp
	movem.l #31996,(%sp)
	clr.l 58(%sp)
	moveq #127,%d6
	clr.l 62(%sp)
	move.l 1079807120,%a4
	and.l -2147457096,%d6
	tst.l %a4
	sne %d5
	move.l 1076395164,%d3
	and.l #2097151,%d3
	mulu.w #2531,%d6
	move.l %d5,%d1
	neg.l %d1
	mvz.b %d1,%d7
	move.l %d1,44(%sp)
	move.l %d6,48(%sp)
	tst.l fxo+60
	jeq .L1935
	cmp.l fxo+64.l,%d7
	jeq .L1936
.L1935:
	mov3q.l #1,%d2
.L1937:
	tst.l %a4
	jne .L1938
	tst.l -2147418904
	jeq .L1938
	move.l #-2147423060,%a0
	mov3q.l #1,%d4
.L1943:
	mvz.w (%a0),%d0
	moveq #17,%d5
	move.l %d0,%d1
	add.l #-539,%d1
	cmp.l %d1,%d5
	jcc .L1939
	add.l #-26,%d0
	cmp.l #503,%d0
	jhi .L1940
	moveq #42,%d6
	mov3q.l #1,%d5
	remu.l %d6,%d1:%d0
	divu.l %d6,%d0
	move.l %d1,%a1
	lea (-40,%a1),%a1
	cmp.l %a1,%d5
	jcc .L1941
	moveq #38,%d6
	cmp.l %d1,%d6
	jne .L1940
	mulu.w #3,%d0
	mov3q.l #2,%d1
.L1942:
	move.l %d0,%a1
	lea 19(%a1,%d1.l),%a1
	move.l %a1,%d1
.L1939:
	move.l %d1,%d0
	moveq #31,%d5
	and.l %d5,%d1
	move.l %d4,%d6
	lsr.l #5,%d0
	lsl.l %d1,%d6
	or.l %d6,58(%sp,%d0.l*4)
.L1940:
	addq.l #2,%a0
	cmp.l #-2147422964,%a0
	jne .L1943
.L1938:
	mvz.w #1884,%d4
	sub.l %a6,%a6
	lea fxo_tw,%a5
	lea fxo_off,%a3
.L1953:
	move.l %a6,%d0
	moveq #17,%d1
	add.l #-19,%d0
	cmp.l %a6,%d1
	jcs .L1944
	lea (539,%a6),%a0
.L1945:
	tst.l %a4
	jne .L1946
	move.l %a6,%d1
	lsr.l #5,%d1
	moveq #31,%d5
	move.l 58(%sp,%d1.l*4),%a1
	move.l %a6,%d1
	move.l %a1,%d6
	and.l %d5,%d1
	btst %d1,%d6
	jeq .L1947
.L1946:
	mvz.w %a0,%d0
	add.l %d0,%d0
	move.l %d0,%a0
	add.l #-2147420300,%a0
	mvs.w (%a0),%d1
.L1948:
	tst.l %d1
	jge .L1962
.L1951:
	clr.w %d0
	jra .L1952
.L1936:
	cmp.l fxo+68.l,%d3
	sne %d2
	mvs.b %d2,%d2
	neg.l %d2
	jra .L1937
.L1941:
	moveq #40,%d5
	cmp.l %d1,%d5
	sne %d1
	mulu.w #3,%d0
	mvs.b %d1,%d1
	neg.l %d1
	jra .L1942
.L1944:
	moveq #18,%d5
	cmp.l %a6,%d5
	jeq .L1963
	mov3q.l #3,%d6
	move.l %d0,%d1
	remu.l %d6,%d5:%d1
	divu.l %d6,%d1
	mulu.w #42,%d1
	mvz.b (%a5,%d5.l),%d6
	move.l %d6,%a0
	lea 26(%a0,%d1.l),%a0
	jra .L1945
.L1963:
	move.w #24,%a0
	jra .L1945
.L1947:
	moveq #17,%d1
	cmp.l %a6,%d1
	jcc .L1964
	moveq #18,%d5
	cmp.l %a6,%d5
	jeq .L1965
	mov3q.l #3,%d6
	remu.l %d6,%d1:%d0
	divu.l %d6,%d0
	mulu.w #152,%d0
	mvz.b (%a5,%d1.l),%d1
	move.l %d0,%a2
	lea 62(%a2,%d1.l*2),%a1
.L1949:
	add.l 48(%sp),%a1
	add.l #1092966627,%a1
	move.b (%a1),%d1
	mvz.b 1(%a1),%d0
	lsl.l #8,%d1
	or.l %d0,%d1
	moveq #18,%d0
	mvs.w %d1,%d1
	cmp.l %a6,%d0
	jeq .L1948
	move.l %d1,-(%sp)
	move.l %a6,-(%sp)
	move.l %a0,-(%sp)
	move.l %d1,64(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	mov3q.l #2,%d5
	move.l %d0,%a0
	addq.l #1,%a0
	move.l 52(%sp),%d1
	cmp.l %a0,%d5
	jcc .L1948
	add.l %d0,%d1
	tst.l %d1
	jlt .L1951
	move.w #32766,%d0
	cmp.l #32767,%d1
	jgt .L1952
.L1962:
	move.l %d1,%d0
	and.l #32766,%d0
.L1952:
	lea fxo-1812,%a0
	move.w (%a0,%d4.l),%d1
	move.w %d0,66(%sp,%a6.l*2)
	addq.l #1,%a6
	addq.l #2,%d4
	eor.l %d0,%d1
	moveq #55,%d0
	tst.w %d1
	sne %d1
	mvs.b %d1,%d1
	neg.l %d1
	or.l %d1,%d2
	cmp.l %a6,%d0
	jne .L1953
	tst.l %d2
	jne .L1954
	move.l st+8,%d0
	moveq #19,%d1
	sub.l fxo+52,%d0
	cmp.l %d0,%d1
	jcc .L1934
.L1954:
	moveq #127,%d0
	moveq #14,%d1
	and.l fxo+48,%d0
	move.l #-260222380,%d2
	move.l %d2,fxo+182
	moveq #127,%d2
	lea (47,%sp),%a0
	move.b (%a0),fxo+191
	move.l #755068417,%d4
	move.l %d4,fxo+186
	lea fxo+195,%a0
	move.b %d0,fxo+190
	move.l %d3,%d0
	lsr.l %d1,%d0
	clr.l %d1
	move.b %d0,fxo+192
	move.l %d3,%d0
	lsr.l #7,%d0
	and.l %d2,%d0
	move.b %d0,fxo+193
	moveq #127,%d0
	and.l %d3,%d0
	move.b %d0,fxo+194
.L1956:
	move.w 66(%sp,%d1.l),%d0
	moveq #127,%d4
	addq.l #2,%a0
	addq.l #2,%d1
	moveq #110,%d5
	move.l %d0,%d2
	lsr.l #8,%d2
	lsr.l #1,%d0
	and.l %d4,%d2
	and.l %d4,%d0
	move.b %d2,-2(%a0)
	move.b %d0,-1(%a0)
	cmp.l %d1,%d5
	jne .L1956
	moveq #-9,%d6
	move.l fxo+56,%d0
	move.b %d6,fxo+305
	tst.l %d0
	jeq .L1957
	subq.l #1,%d0
	move.l %d0,fxo+56
.L1958:
	addq.l #1,fxo+44
.L1934:
	movem.l (%sp),#31996
	lea (176,%sp),%sp
	rts
.L1964:
	move.l %d4,%a1
	jra .L1949
.L1965:
	move.w #40,%a1
	jra .L1949
.L1957:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L1958
	tst.l rui_quiet
	jne .L1958
	move.l #1094562372,%a2
	tst.l (%a2)
	jne .L1958
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jeq .L1958
	move.l (%a2),%d2
	tst.l %d2
	jne .L1959
	mvz.w #2140,%d1
	cmp.l 1094562392.l,%d1
	jlt .L1959
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jne .L1960
.L1959:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #4,%sp
	jra .L1958
.L1960:
	pea fxo+182
	pea 124.w
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	lea (12,%sp),%sp
	lea fxo+72,%a0
.L1961:
	lea 66(%sp,%d2.l),%a1
	moveq #110,%d0
	move.w (%a1),(%a0,%d2.l)
	addq.l #2,%d2
	cmp.l %d2,%d0
	jne .L1961
	lea st+8,%a0
	move.l %d7,fxo+64
	move.l %d3,fxo+68
	mov3q.l #1,fxo+60
	move.l (%a0),fxo+52
	addq.l #1,fxo+48
	addq.l #1,fxo+40
	jra .L1934
	.size	fxo_build, .-fxo_build
	.align	2
	.type	fxo_tick, @function
fxo_tick:
	lea (-68,%sp),%sp
	movem.l #17420,(%sp)
	move.l 1100784300,%a6
	move.l -66650100,%d1
	move.l fxo,%d0
	move.l %d1,16(%sp)
	tst.l st
	jeq .L1981
	mov3q.l #1,%d2
	cmp.l 1094562388.l,%d2
	jne .L1981
	tst.l st+960
	jeq .L1981
	move.l st+968,%a0
	tst.l %a0
	jeq .L1981
	move.l rui_quiet,%d1
	tst.l %d1
	jeq .L1982
.L1981:
	move.l %d0,fxo+8
	move.l fxo+4,%d0
	lsr.l #8,%d0
	clr.l fxo+16
	move.l %d0,fxo+328
.L1983:
	tst.b fxg+4.l
	jeq .L2002
	mov3q.l #1,%d1
	cmp.l fxo+12.l,%d1
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L1998:
	move.b %d0,fxg
	addq.l #1,fxo+320
	move.l -66650100,%d0
	sub.l 16(%sp),%d0
	cmp.l fxo+324.l,%d0
	jls .L1999
	move.l %d0,fxo+324
.L1999:
	cmp.l 1100784300.l,%a6
	jne .L1980
	add.l %d0,fxo+308
	addq.l #1,fxo+316
	cmp.l fxo+312.l,%d0
	jls .L1980
	move.l %d0,fxo+312
.L1980:
	movem.l (%sp),#17420
	lea (68,%sp),%sp
	rts
.L1982:
	tst.b st+992.l
	jne .L1983
	cmp.l fxo+20.l,%a0
	jeq .L1984
	move.l %a0,fxo+20
	clr.l fxo+60
.L1984:
	cmp.l fxo+8.l,%d0
	jeq .L1985
	move.l %d0,fxo+8
	move.l fxo+4,%d0
	move.l %d0,%d2
	lsr.l #8,%d2
	cmp.l fxo+328.l,%d2
	jne .L1986
.L2026:
	mov3q.l #1,fxo+16
	jra .L1985
.L1986:
	mvz.b %d0,%d0
	move.l %d2,fxo+328
	tst.l 1079807120
	jeq .L1987
	tst.b fxg+4.l
	jeq .L1988
	mov3q.l #1,%d3
	cmp.l %d0,%d3
	jeq .L1988
	mov3q.l #2,%d2
	cmp.l %d0,%d2
	jne .L1987
	tst.l fxo+12
	jne .L1989
.L1988:
	addq.l #1,fxo+32
	mov3q.l #2,fxo+16
.L1985:
	move.l fxo+16,%d0
	tst.l %d0
	jeq .L1992
	move.w #11521,%a0
	move.l #-260222380,%d3
	subq.l #2,%d0
	move.l %d3,21(%sp)
	move.w %a0,25(%sp)
	tst.l %d0
	jne .L1993
	move.w #4205,%d3
	moveq #2,%d0
	lea (30,%sp),%a0
	move.w %d3,27(%sp)
	move.b %d0,29(%sp)
.L1994:
	move.b #-9,(%a0)+
	move.l %sp,%d0
	add.l #21,%d0
	sub.l %d0,%a0
	move.l %a0,-(%sp)
	move.l %d0,-(%sp)
	jsr lm_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1983
	clr.l fxo+16
.L1992:
	tst.l fxo+12
	jeq .L1983
	jsr fxo_build
	jra .L1983
.L1987:
	tst.l %d0
	jeq .L1990
.L1989:
	addq.l #1,fxo+24
.L1991:
	move.l %d0,fxo+12
	clr.l fxo+60
	jra .L2026
.L1990:
	addq.l #1,fxo+28
	jra .L1991
.L1993:
	move.w #27904,%d2
	move.b fxg+4,%d0
	lea fxo+15,%a0
	move.b (%a0),29(%sp)
	move.w %d2,27(%sp)
	tst.b %d0
	jeq .L1995
	move.b fxg+1,%d0
.L1995:
	move.b %d0,30(%sp)
	lea fxo+24,%a2
	sub.l %a1,%a1
	lea (31,%sp),%a0
.L1996:
	moveq #14,%d3
	addq.l #3,%a0
	move.l (%a2)+,%d0
	move.l %d0,%d2
	lsr.l %d3,%d2
	moveq #127,%d3
	addq.l #1,%a1
	and.l %d3,%d2
	move.b %d2,-3(%a0)
	move.l %d0,%d2
	lsr.l #7,%d2
	and.l %d3,%d0
	and.l %d3,%d2
	move.b %d2,-2(%a0)
	move.b %d0,-1(%a0)
	mov3q.l #6,%d0
	cmp.l %a1,%d0
	jne .L1996
	tst.b fxg+4.l
	jeq .L2001
	lea fxg+24,%a2
	lea (49,%sp),%a0
.L1997:
	moveq #14,%d3
	addq.l #3,%a0
	move.l (%a2)+,%d0
	move.l %d0,%d2
	lsr.l %d3,%d2
	moveq #127,%d3
	addq.l #1,%d1
	and.l %d3,%d2
	move.b %d2,-3(%a0)
	move.l %d0,%d2
	lsr.l #7,%d2
	and.l %d3,%d0
	and.l %d3,%d2
	mov3q.l #6,%d3
	move.b %d2,-2(%a0)
	move.b %d0,-1(%a0)
	cmp.l %d1,%d3
	jne .L1997
	lea (67,%sp),%a0
	jra .L1994
.L2001:
	lea (49,%sp),%a0
	jra .L1994
.L2002:
	clr.l %d0
	jra .L1998
	.size	fxo_tick, .-fxo_tick
	.align	2
	.globl	cu_setup
	.type	cu_setup, @function
cu_setup:
	lea (-28,%sp),%sp
	movem.l #15388,(%sp)
	move.l 32(%sp),%d2
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L2027
	move.l %d2,-(%sp)
	jsr cu_src_setup
	mvz.b cu+1,%d0
	move.l %d2,%d4
	addq.l #4,%sp
	add.l #-43,%d4
	cmp.l %d0,%d2
	jne .L2029
	move.l 1075597888,%d0
	cmp.l 4(%a2),%d0
	jne .L2029
	move.l 1075596172,%d0
	cmp.l 116(%a2),%d0
	jne .L2029
	move.l 1075597884,%d1
	moveq #9,%d0
	cmp.l %d4,%d0
	jcs .L2033
	lea CSWTCH.845,%a0
	move.l (%a0,%d4.l*4),%d0
.L2030:
	cmp.l %d0,%d1
	jeq .L2027
.L2029:
	lea cu_p2,%a3
	clr.l %d3
	lea CSWTCH.845,%a5
	lea cu_knob,%a4
.L2032:
	moveq #9,%d0
	cmp.l %d4,%d0
	jcs .L2034
	move.l (%a5,%d4.l*4),%d0
.L2031:
	move.l %d0,-(%sp)
	mvz.w %d3,%d0
	addq.l #1,%d3
	lsl.l #4,%d0
	pea (%a2,%d0.l)
	mvs.w (%a3)+,%d0
	move.l %d0,-(%sp)
	jsr (%a4)
	lea (12,%sp),%sp
	moveq #8,%d0
	cmp.l %d3,%d0
	jne .L2032
	move.w cu+2,%d0
	move.b %d2,cu+1
	addq.l #1,%d0
	move.w %d0,cu+2
.L2027:
	movem.l (%sp),#15388
	lea (28,%sp),%sp
	rts
.L2033:
	move.l #cu_fm_short,%d0
	jra .L2030
.L2034:
	move.l #cu_fm_short,%d0
	jra .L2031
	.size	cu_setup, .-cu_setup
	.align	2
	.globl	rin_slow
	.type	rin_slow, @function
rin_slow:
	clr.b %d0
	link.w %fp,#-124
	movem.l #15388,(%sp)
	move.b %d0,hook_gate+2
	addq.l #1,rin+4
	lea rin,%a3
	tst.b hook_gate+4.l
	jeq .L2040
	clr.b %d1
	mvz.w #450,%d3
	move.l %d3,rin
	move.b %d1,hook_gate+4
.L2040:
	tst.l 1094562372
	jne .L2041
	mov3q.l #1,txsx_gap
.L2041:
	move.l rin+12,%d2
	tst.l %d2
	jeq .L2042
	subq.l #1,rin+12
	mov3q.l #1,%d2
.L2042:
	move.l 1100784300,%d0
	mvz.b %d0,%d0
	tst.l %d0
	jne .L2043
	addq.l #1,rin+8
	lea fp,%a4
	tst.l fp+8
	jeq .L2043
	move.l (%a4),%d0
	addq.l #1,%d0
	move.l %d0,(%a4)
	moveq #12,%d4
	cmp.l %d0,%d4
	jcc .L2043
	move.l fp+8,%a2
	move.l (%a4),%d4
	move.l 1123449124,%d3
	tst.l fp+12
	jeq .L2044
	move.l (%a4),%d0
	moveq #28,%d1
	sub.l fp+12,%d0
	cmp.l %d0,%d1
	jcc .L2043
.L2044:
	lea (-90,%fp),%a5
	clr.l %d0
	move.l %a5,%a0
.L2046:
	clr.l (%a0)+
	moveq #9,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L2046
	cmp.l %a2,%d3
	jeq .L2047
	mov3q.l #1,%d1
	move.l 72(%a2),%d0
	and.l %d0,%d1
	btst #0,%d0
	jne .L2048
	move.l %d0,%a0
	add.l #-1073741824,%a0
	cmp.l #129892303,%a0
	jhi .L2048
	add.l #1073741828,%a0
.L2049:
	lea (%a0,%d1.l),%a1
	moveq #36,%d0
	move.l (%a1),(%a5,%d1.l)
	addq.l #4,%d1
	cmp.l %d1,%d0
	jne .L2049
.L2048:
	move.l #-260222380,%d1
	move.l %d1,-54(%fp)
	move.l %d4,%d0
	cmp.l %a2,%d3
	seq %d1
	move.w #19969,%d4
	lsl.l #8,%d0
	neg.l %d1
	move.w %d4,-50(%fp)
	move.b %d1,-48(%fp)
	cmp.l #191999,%d0
	jhi .L2066
	mvz.w #1500,%d3
	divu.l %d3,%d0
.L2050:
	move.b %d0,-47(%fp)
	lea (-46,%fp),%a0
	clr.l %d1
.L2051:
	moveq #28,%d4
	addq.l #1,%d1
	move.l (%a5)+,%d0
	move.l %d0,%d3
	lsr.l %d4,%d3
	moveq #21,%d4
	addq.l #5,%a0
	move.b %d3,-5(%a0)
	move.l %d0,%d3
	lsr.l %d4,%d3
	moveq #127,%d4
	and.l %d4,%d3
	moveq #14,%d4
	move.b %d3,-4(%a0)
	move.l %d0,%d3
	lsr.l %d4,%d3
	moveq #127,%d4
	and.l %d4,%d3
	move.b %d3,-3(%a0)
	move.l %d0,%d3
	lsr.l #7,%d3
	and.l %d4,%d0
	and.l %d4,%d3
	move.b %d0,-1(%a0)
	moveq #9,%d0
	move.b %d3,-2(%a0)
	cmp.l %d1,%d0
	jne .L2051
	moveq #-9,%d1
	mov3q.l #1,%d3
	move.b %d1,-1(%fp)
	cmp.l 1094562388.l,%d3
	jne .L2043
	pea 54.w
	pea -54(%fp)
	jsr (isr_send_any.part.0)
	addq.l #8,%sp
	tst.l %d0
	jeq .L2043
	move.l (%a4),fp+12
	addq.l #1,fp+16
	jra .L2043
.L2047:
	move.l %a5,-(%sp)
	jsr fp_where
	addq.l #4,%sp
	tst.l %d0
	jne .L2048
.L2043:
	move.l 1123623180,%d4
	move.l %d4,-96(%fp)
	move.l qp,%d4
	move.l qp+8,%d3
	tst.l qp+12
	jne .L2052
	mov3q.l #1,qp+12
	move.l #1123623184,%a0
	move.l -96(%fp),%d1
	move.l %d1,qp+16
	tst.l %d1
	sne %d0
	move.l (%a0),qp+20
	mov3q.l #-1,qp+28
	mvs.b %d0,%d0
	neg.l %d0
	move.l %d0,qp+24
.L2052:
	tst.l qp+24
	jne .L2053
	move.l -96(%fp),%d1
	cmp.l qp+16.l,%d1
	jne .L2054
	move.l qp+20,%a0
	cmp.l 1123623184.l,%a0
	jeq .L2053
.L2054:
	mov3q.l #1,qp+24
.L2053:
	tst.l qp+4
	jeq .L2056
	tst.l rui_quiet
	jne .L2056
	move.l -96(%fp),%d1
	mvz.b %d1,%d1
	move.l %d1,-(%sp)
	move.l %d1,%a5
	jsr qp_word
	addq.l #4,%sp
	move.l %d0,%a2
	cmp.l qp+28.l,%d0
	jne .L2058
	cmp.l qp+36.l,%d3
	jeq .L2056
.L2058:
	move.l #1100784300,%a4
	moveq #11,%d1
	move.l (%a4),%d0
	sub.l qp+32,%d0
	cmp.l %d0,%d1
	jcs .L2059
.L2060:
	mov3q.l #1,%d2
.L2056:
	move.l (%a3),%d0
	tst.l %d0
	jeq .L2063
	subq.l #1,%d0
	move.l %d0,(%a3)
.L2064:
	moveq #1,%d0
	move.b %d0,hook_gate+2
	jra .L2039
.L2066:
	moveq #127,%d0
	jra .L2050
.L2059:
	move.l %d4,%d0
	move.l #-260222380,%d1
	and.l #4095,%d0
	move.l %d1,-54(%fp)
	moveq #127,%d1
	and.l -96(%fp),%d1
	move.w #11521,%a1
	pea 13.w
	pea -54(%fp)
	move.l %d0,%a0
	moveq #14,%d0
	move.b %d1,-46(%fp)
	mov3q.l #7,%d1
	move.w %a1,-50(%fp)
	move.b %d0,-48(%fp)
	move.l %a5,%d0
	lsr.l #7,%d0
	move.b %d0,-47(%fp)
	moveq #127,%d0
	and.l %d4,%d0
	moveq #-9,%d4
	move.b %d0,-45(%fp)
	move.l %a0,%d0
	lsr.l #7,%d0
	move.b %d4,-42(%fp)
	move.b %d0,-44(%fp)
	move.l %a2,%d0
	and.l %d1,%d0
	move.b %d0,-43(%fp)
	jsr isr_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2060
	move.l qp+40,%d0
	tst.l %d0
	jeq .L2061
	move.l qp+84,%a0
	move.l qp+32,%d1
	tst.l %a0
	jeq .L2062
	move.l (%a4),%a1
	sub.l %d1,%a1
	cmp.l %a0,%a1
	jcc .L2061
.L2062:
	move.l 1100784300,%d4
	sub.l %d1,%d4
	move.l %d4,qp+84
.L2061:
	move.l %a2,qp+28
	move.l #1100784300,%a0
	move.l %d3,qp+36
	move.l (%a0),qp+32
	addq.l #1,%d0
	move.l %d0,qp+40
	jra .L2056
.L2063:
	tst.l %d2
	jne .L2064
.L2039:
	movem.l -124(%fp),#15388
	unlk %fp
	rts
	.size	rin_slow, .-rin_slow
	.align	2
	.globl	smpl_hold
	.type	smpl_hold, @function
smpl_hold:
	move.l 4(%sp),%a0
	move.l #1075720560,%d0
	move.b 1093765506,%d1
	cmp.l (%a0),%d0
	jeq .L2101
.L2103:
	clr.l %d0
.L2102:
	rts
.L2101:
	mvz.b %d1,%d0
	move.l %d0,%a1
	moveq #11,%d0
	cmp.l %a1,%d0
	jlt .L2103
	moveq #127,%d0
	ext.w %d1
	and.l -2147457096,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	move.l %d0,-(%sp)
	move.l %a1,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	eor.l %d1,%d0
	tst.b %d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L2102
	.size	smpl_hold, .-smpl_hold
	.align	2
	.type	smpl_shown, @function
smpl_shown:
	move.l 4(%sp),-(%sp)
	jsr smpl_hold
	addq.l #4,%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
	rts
	.size	smpl_shown, .-smpl_shown
	.align	2
	.globl	rui_uart
	.type	rui_uart, @function
rui_uart:
	lea (-40,%sp),%sp
	movem.l #19468,(%sp)
	tst.b ov_on.l
	jne .L2116
	tst.b ovp_on.l
	jne .L2116
	tst.b ovt_on.l
	jne .L2116
	clr.l %d2
	tst.b ovm_on.l
	jeq .L2117
.L2121:
	move.l 44(%sp),%a0
	subq.l #1,%a0
	sub.l %a6,%a6
	lea uart_byte,%a2
	lea rui_uart_raw,%a3
	move.l %a0,20(%sp)
	jra .L2112
.L2108:
	move.l 48(%sp),%a0
	mvz.b (%a0,%d2.l),%d0
	addq.l #1,%d2
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #4,%sp
.L2107:
	cmp.l 44(%sp),%d2
	jlt .L2108
	clr.l %d0
.L2105:
	movem.l (%sp),#19468
	lea (40,%sp),%sp
	rts
.L2117:
	lea uart_byte,%a2
	jra .L2107
.L2113:
	move.l 48(%sp),%a0
	move.l %d2,%d3
	addq.l #1,%d3
	mvz.b (%a0,%a6.l),%d0
	move.l %d0,-(%sp)
	jsr (%a2)
	move.b %d0,28(%sp,%d2.l)
	addq.l #4,%sp
	moveq #16,%d0
	cmp.l %d3,%d0
	jeq .L2110
	cmp.l 20(%sp),%a6
	jne .L2111
.L2110:
	pea 24(%sp)
	move.l %d3,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	clr.l %d3
.L2111:
	addq.l #1,%a6
	move.l %d3,%d2
.L2112:
	cmp.l 44(%sp),%a6
	jlt .L2113
	mov3q.l #1,%d0
	jra .L2105
.L2116:
	clr.l %d2
	jra .L2121
	.size	rui_uart, .-rui_uart
	.align	2
	.globl	rui_rec_note
	.type	rui_rec_note, @function
rui_rec_note:
	move.w pc+80,%a0
	move.l %d2,-(%sp)
	moveq #11,%d2
	move.l 8(%sp),%d1
	move.l 16(%sp),%d0
	addq.l #1,%a0
	move.w %a0,pc+80
	cmp.l %d1,%d2
	jcc .L2123
.L2127:
	clr.l %d0
.L2122:
	move.l (%sp)+,%d2
	rts
.L2123:
	tst.l sq
	jeq .L2125
	move.l sq+4,%a0
	move.l %a0,%d2
	btst %d1,%d2
	jeq .L2125
	addq.l #1,sq+448
	mov3q.l #1,%d0
	jra .L2122
.L2125:
	tst.l %d0
	jlt .L2128
	moveq #63,%d2
	cmp.l %d0,%d2
	jlt .L2129
.L2126:
	lea pc,%a0
	move.b %d0,48(%a0,%d1.l)
	moveq #1,%d0
	lea st+8,%a1
	move.l (%a1),(%a0,%d1.l*4)
	move.b %d0,60(%a0,%d1.l)
	jra .L2127
.L2128:
	clr.b %d0
	jra .L2126
.L2129:
	moveq #63,%d0
	jra .L2126
	.size	rui_rec_note, .-rui_rec_note
	.align	2
	.globl	sq_fire
	.type	sq_fire, @function
sq_fire:
	lea (-28,%sp),%sp
	moveq #11,%d0
	movem.l #1148,(%sp)
	move.l 32(%sp),%d4
	move.l 36(%sp),%d2
	addq.l #1,sq+364
	lea sq,%a2
	cmp.l %d4,%d0
	jcs .L2136
	mov3q.l #1,%d1
	cmp.l 1079807120.l,%d1
	jeq .L2138
	clr.l sq+540
	clr.l sq+544
.L2136:
	movem.l (%sp),#1148
	lea (28,%sp),%sp
	rts
.L2138:
	move.l %d4,%a0
	add.l #1079807210,%a0
	move.b (%a0),%d3
	move.l sq+540,%a1
	move.l %a1,%d1
	lsr.l %d4,%d1
	mov3q.l #1,%d0
	move.l %d4,%a0
	add.l #sq,%a0
	and.l %d1,%d0
	mvz.b %d3,%d5
	btst #0,%d1
	jeq .L2140
	mvz.b 516(%a0),%d1
	cmp.l %d5,%d1
	jeq .L2141
.L2142:
	clr.l %d0
.L2140:
	mov3q.l #1,%d1
	lsl.l %d4,%d1
	move.l %a1,%d6
	move.b %d3,516(%a0)
	move.b %d2,528(%a0)
	or.l %d1,%d6
	move.l sq+360,%d1
	move.l %d6,sq+540
	btst #8,%d1
	jeq .L2144
	tst.l %d0
	jne .L2136
	tst.l %d5
	jeq .L2145
	tst.l sq+544
	jeq .L2146
.L2145:
	mvz.b sq+359,%d0
	move.l 1100784300,-(%sp)
	mov3q.l #2,-(%sp)
	move.l %d0,-(%sp)
	moveq #127,%d0
	and.l %d1,%d0
	move.l %d0,-(%sp)
	mov3q.l #3,-(%sp)
	jsr sq_event
	clr.l sq+360
	clr.l sq+544
	lea (20,%sp),%sp
.L2146:
	lsr.l #7,%d5
	jne .L2136
	tst.l (%a2)
	jeq .L2136
	move.l sq+8,%d0
	btst %d4,%d0
	jeq .L2136
	moveq #127,%d0
	and.l %d2,%d0
	move.l #85760,%d6
	move.l %d4,%a0
	add.l #1079807269,%a0
	move.b (%a0),27(%sp)
	muls.l %d6,%d0
	move.l %d0,%a0
	move.l #85689,%d0
	add.l #1081989347,%a0
	mvz.b (%a0,%d0.l),%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L2147
	mvz.w #917,%d0
	muls.l %d4,%d0
	add.l #709,%d0
	move.b (%a0,%d0.l),%d2
	jpl .L2149
	moveq #127,%d2
.L2149:
	pea 1792.w
	jsr ipl_raise
	addq.l #4,%sp
	move.l %d0,%d5
	move.l sq+268,%d0
	sub.l sq+272,%d0
	lsr.l #5,%d0
	jeq .L2151
	addq.l #1,sq+380
.L2152:
#APP
| 2446 "rui.c" 1
	move.w %d5,%sr
| 0 "" 2
#NO_APP
	jra .L2136
.L2141:
	mvz.b 528(%a0),%d1
	cmp.l %d1,%d2
	jeq .L2142
	addq.l #1,sq+548
	mov3q.l #1,sq+544
	jra .L2140
.L2144:
	tst.l %d0
	jne .L2136
	jra .L2146
.L2147:
	move.l #85683,%d0
	moveq #127,%d6
	move.b (%a0,%d0.l),%d2
	move.l #85684,%d0
	mvz.b (%a0,%d0.l),%d0
	mvz.b %d2,%d2
	lsl.l #8,%d2
	or.l %d0,%d2
	cmp.l %d2,%d6
	jcc .L2149
	moveq #127,%d2
	jra .L2149
.L2151:
	moveq #31,%d1
	and.l sq+268,%d1
	move.l #1100784300,%a1
	move.l %d1,%d0
	addq.l #2,%d1
	lsl.l #3,%d0
	lsl.l #3,%d1
	lea (%a2,%d0.l),%a0
	move.l (%a1),12(%a0)
	move.b %d4,(%a2,%d1.l)
	move.b %d3,1(%a2,%d1.l)
	move.b 27(%sp),%d1
	move.b %d2,18(%a0)
	addq.l #1,sq+268
	addq.l #1,sq+368
	move.b %d1,19(%a0)
	jra .L2152
	.size	sq_fire, .-sq_fire
	.align	2
	.globl	sq_end
	.type	sq_end, @function
sq_end:
	lea (-104,%sp),%sp
	mov3q.l #2,%d0
	movem.l #23612,(%sp)
	move.l 1079807120,%d2
	moveq #127,%d5
	addq.l #1,sq+392
	move.b 1079807236,%d3
	move.l 1100784300,%d4
	move.l -66650100,%d1
	move.l %d1,32(%sp)
	and.l %d3,%d5
	move.l %d5,%d3
	cmp.l %d2,%d0
	jcc .L2163
	clr.l %d2
.L2163:
	tst.l sq+348
	jne .L2164
	move.l %d2,sq+352
	move.l %d3,sq+356
	mov3q.l #1,sq+348
.L2164:
	lea sq,%a6
	tst.l (%a6)
	jeq .L2165
	cmp.l sq+352.l,%d2
	jeq .L2166
	move.l %d2,%d1
	mvz.b %d1,%d1
	move.l %d4,-(%sp)
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l %d1,-(%sp)
	mov3q.l #1,-(%sp)
	jsr sq_event
	lea (20,%sp),%sp
.L2166:
	move.l sq+356,%d0
	cmp.l %d0,%d3
	jeq .L2167
	mov3q.l #1,%d1
	cmp.l %d2,%d1
	jne .L2168
	bset #8,%d0
	move.l %d0,sq+360
.L2165:
	move.l %d3,sq+356
	move.l #sq+276,%d3
	move.l %d2,sq+352
	lea isr_send,%a3
.L2170:
	tst.l sq+344
	jne .L2175
	move.l %sp,%d3
	move.l %sp,%d2
	add.l #42,%d3
	lea blk4,%a2
	add.l #36,%d2
	lea isr_send,%a3
.L2176:
	move.l sq+272,%d5
	cmp.l sq+268.l,%d5
	jne .L2182
.L2181:
	move.l -66650100,%d0
	sub.l 32(%sp),%d0
	cmp.l sq+396.l,%d0
	jls .L2162
	move.l %d0,sq+396
.L2162:
	movem.l (%sp),#23612
	lea (104,%sp),%sp
	rts
.L2168:
	mvz.b %d0,%d0
	move.l %d4,-(%sp)
	mov3q.l #2,-(%sp)
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	mov3q.l #3,-(%sp)
	jsr sq_event
	lea (20,%sp),%sp
.L2169:
	move.l sq+360,%d0
	btst #8,%d0
	jeq .L2165
	moveq #127,%d1
	and.l %d0,%d1
	move.l %d4,-(%sp)
	mov3q.l #2,-(%sp)
	move.l %d5,-(%sp)
	move.l %d1,-(%sp)
	mov3q.l #3,-(%sp)
	jsr sq_event
	clr.l sq+360
	lea (20,%sp),%sp
	jra .L2165
.L2167:
	mov3q.l #1,%d0
	cmp.l %d2,%d0
	jne .L2169
	jra .L2165
.L2175:
	mvz.b sq+340,%d0
	move.l %d0,-(%sp)
	pea sq+276
	jsr (%a3)
	addq.l #8,%sp
	tst.l %d0
	jeq .L2162
	move.l sq+344,%d4
	clr.l %d1
	addq.l #1,sq+376
	lea sq+340,%a0
.L2172:
	cmp.l %d4,%d0
	jlt .L2174
	subq.l #1,%d4
	move.l %d4,sq+344
	jra .L2170
.L2174:
	mvz.w %d0,%d2
	move.l %d3,%a2
	sub.l %a1,%a1
	sub.l %d1,%a2
	lsl.l #4,%d2
.L2173:
	move.l %a2,%d5
	add.l %d1,%d5
	move.l %d5,%a4
	addq.l #1,%a1
	move.b (%a4,%d2.l),(%a2)+
	moveq #16,%d5
	cmp.l %a1,%d5
	jne .L2173
	move.b 1(%a0),(%a0)
	addq.l #1,%a0
	addq.l #1,%d0
	add.l #-16,%d1
	jra .L2172
.L2182:
	moveq #31,%d0
	clr.l %d4
	and.l sq+272,%d0
	move.w #11265,%a4
	move.l #-260222380,%a1
	move.l %a1,36(%sp)
	lsl.l #3,%d0
	move.w %a4,40(%sp)
	move.l 12(%a6,%d0.l),%d5
	move.l %d5,-(%sp)
	move.l %d3,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	move.l %d0,%a0
	addq.l #1,%a0
.L2177:
	move.l sq+272,%d0
	add.l %d4,%d0
	cmp.l sq+268.l,%d0
	jeq .L2178
	moveq #14,%d0
	cmp.l %d4,%d0
	jeq .L2178
	move.l sq+272,%d0
	moveq #31,%d1
	add.l %d4,%d0
	and.l %d1,%d0
	lsl.l #3,%d0
	cmp.l 12(%a6,%d0.l),%d5
	jeq .L2179
.L2178:
	move.b %d4,46(%sp)
	move.b #-9,(%a0)+
	sub.l %d2,%a0
	move.l %a0,-(%sp)
	move.l %d2,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	tst.l %d0
	jeq .L2181
	add.l %d4,sq+272
	addq.l #1,sq+372
	jra .L2176
.L2179:
	move.l sq+272,%d0
	moveq #31,%d1
	add.l %d4,%d0
	and.l %d1,%d0
	addq.l #1,%d4
	move.l %d0,%d1
	addq.l #2,%d1
	lsl.l #3,%d1
	lsl.l #3,%d0
	move.b (%a6,%d1.l),(%a0)
	lea 1(%a6,%d1.l),%a1
	addq.l #4,%a0
	move.b (%a1),-3(%a0)
	lea (%a6,%d0.l),%a1
	move.b 18(%a1),-2(%a0)
	move.b 19(%a1),-1(%a0)
	jra .L2177
	.size	sq_end, .-sq_end
	.align	2
	.globl	pin_frame
	.type	pin_frame, @function
pin_frame:
	lea (-76,%sp),%sp
	movem.l #31996,(%sp)
	move.l #-2147458112,%d0
	cmp.l 80(%sp),%d0
	jne .L2203
	clr.b %d1
	move.b %d1,hook_gate+3
	move.l pin,%d5
	move.l pin+16,%d7
	move.l %d7,%d0
	move.l pin+12,%a6
	move.l %a6,%d1
	or.l %d5,%d0
	move.l pin+4,%d6
	move.l %d5,50(%sp)
	addq.l #1,pin+32
	move.l %d6,68(%sp)
	move.l %d7,54(%sp)
	or.l %d1,%d0
	jeq .L2203
	move.l -66650100,%d5
	move.l pin+20,%a1
	move.l %d5,72(%sp)
	tst.l %a1
	jne .L2205
	move.l 1075766284,%d0
	move.l #1075767148,%a0
	and.l #1048575,%d0
	or.l #-1341128704,%d0
	move.l %d0,pin+20
	move.l %d0,%a1
	move.l (%a0),%d0
	and.l #1048575,%d0
	or.l #-1342177280,%d0
	move.l %d0,pin+24
	move.l (%a0),%d0
	and.l #1048575,%d0
	or.l #805306368,%d0
	move.l %d0,pin+28
.L2205:
	clr.b %d6
	clr.b %d7
	sub.l %a0,%a0
	move.l %a6,%d2
	clr.l %d4
	move.l pin+8,%d3
	clr.l %d1
	move.l pin+48,%a5
	move.b %d6,63(%sp)
	move.b %d7,62(%sp)
.L2219:
	move.l %d4,%a2
	add.l #1076432344,%a2
	move.b (%a2),58(%sp)
	mvz.w %d4,%d5
	lsl.l #3,%d5
	mvz.b 58(%sp),%d0
	move.l %d0,%a4
	mov3q.l #1,%d0
	move.l %d5,%a2
	move.l %d5,%a3
	move.l %d5,46(%sp)
	moveq #11,%d5
	lsl.l %d4,%d0
	add.l #-2147457944,%a2
	add.l #-2147457880,%a3
	cmp.l %a4,%d5
	jcs .L2206
	move.l 50(%sp),%d6
	move.l %a4,%d7
	btst %d7,%d6
	jeq .L2206
	move.b 58(%sp),%d6
	move.l %d0,%d7
	move.l %d0,%d5
	and.l %d3,%d7
	not.l %d5
	and.l %d5,%d2
	move.l %d5,58(%sp)
	move.l 68(%sp),%d5
	or.l %d0,%d1
	ext.w %d6
	move.l %d7,64(%sp)
	move.l %a4,%d7
	mvz.w %d6,%d6
	add.l %d6,%d6
	move.l %d6,%a0
	add.l #-2147457084,%a0
	mvz.w (%a0),%d6
	btst %d7,%d5
	jeq .L2207
	move.l #128,(%a3)
	move.l #128,(%a2)
	move.l %a1,4(%a3)
	move.l %a1,4(%a2)
	tst.l 64(%sp)
	jeq .L2208
	addq.l #1,pin+44
.L2208:
	moveq #1,%d0
	and.l 58(%sp),%d3
	move.b %d0,62(%sp)
.L2209:
	move.l 46(%sp),%a2
	add.l #-2147457816,%a2
	clr.l (%a2)
	cmp.l #32512,%d6
	jeq .L2225
	cmp.l #255,%d6
	jls .L2212
	mvz.w %d4,%d0
	add.l %d0,%d0
	move.l %d0,%a3
	add.l #-2147458102,%a3
	move.w (%a3),%d5
	move.l %d0,%a2
	add.l #-2147458086,%a2
	move.w (%a2),%d0
	mulu.w #32512,%d5
	divu.l %d6,%d5
	cmp.l #65535,%d5
	jls .L2213
	mvz.w #65535,%d5
.L2213:
	mulu.w #32512,%d0
	move.w %d5,(%a3)
	divu.l %d6,%d0
	cmp.l #65535,%d0
	jls .L2214
	mvz.w #65535,%d0
.L2214:
	move.w %d0,(%a2)
.L2212:
	moveq #1,%d0
	move.w #32512,(%a0)
	addq.l #1,%a5
	move.b %d0,63(%sp)
.L2225:
	move.w #1,%a0
	jra .L2211
.L2207:
	tst.l 64(%sp)
	jeq .L2210
	moveq #127,%d0
	moveq #127,%d5
	move.l %d0,(%a3)
	move.l pin+28,%d0
	move.l %d5,(%a2)
	move.l %d0,4(%a3)
	move.l %d0,4(%a2)
	jra .L2209
.L2210:
	moveq #1,%d5
	move.l pin+24,%d7
	move.l #1073741951,(%a3)
	move.l #1073741951,(%a2)
	move.l %d7,4(%a3)
	or.l %d0,%d3
	move.l %d7,4(%a2)
	addq.l #1,pin+40
	move.b %d5,62(%sp)
	jra .L2209
.L2206:
	move.l 54(%sp),%d5
	and.l %d0,%d5
	tst.l %d5
	jeq .L2215
	move.l %d0,%d5
	not.l %d5
	and.l %d5,%d3
	moveq #1,%d5
	or.l %d0,%d2
	move.w #1,%a0
	move.b %d5,62(%sp)
.L2215:
	move.l %d2,%d5
	and.l %d0,%d5
	tst.l %d5
	jeq .L2211
	btst #6,(%a2)
	jeq .L2217
	not.l %d0
	and.l %d0,%d2
	jra .L2225
.L2217:
	move.l #128,(%a3)
	move.l #128,(%a2)
	move.l %a1,4(%a3)
	move.l %a1,4(%a2)
.L2211:
	addq.l #1,%d4
	moveq #8,%d6
	cmp.l %d4,%d6
	jne .L2219
	tst.b 63(%sp)
	jeq .L2220
	move.l %a5,pin+48
.L2220:
	tst.b 62(%sp)
	jeq .L2221
	move.l %d3,pin+8
.L2221:
	move.w %a0,%d7
	tst.b %d7
	jeq .L2222
	move.l %d2,pin+12
	move.l %d2,%a6
.L2222:
	tst.l %d1
	jeq .L2223
	addq.l #1,pin+36
.L2223:
	move.l %d1,pin+16
	or.l 50(%sp),%d1
	move.l %a6,%d0
	or.l %d0,%d1
	jeq .L2224
	moveq #1,%d1
	move.b %d1,hook_gate+3
.L2224:
	move.l -66650100,%d0
	sub.l 72(%sp),%d0
	cmp.l pin+52.l,%d0
	jls .L2203
	move.l %d0,pin+52
.L2203:
	movem.l (%sp),#31996
	lea (76,%sp),%sp
	rts
	.size	pin_frame, .-pin_frame
	.align	2
	.globl	ed_report
	.type	ed_report, @function
ed_report:
	lea (-16,%sp),%sp
	mov3q.l #4,%d1
	movem.l #60,(%sp)
	move.l 20(%sp),%d2
	move.l #1079807236,%a0
	move.l 28(%sp),%d0
	cmp.l %d2,%d1
	jne .L2255
.L2269:
	mvs.b (%a0),%d3
.L2256:
	mov3q.l #3,%d1
	and.l %d1,%d0
	move.l %d2,%d4
.L2261:
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l 44(%sp),%d1
	mvz.b %d1,%d1
	move.l %d1,-(%sp)
	move.l %d4,-(%sp)
	jsr ed_queue_pat
	lea (20,%sp),%sp
	jra .L2254
.L2255:
	moveq #8,%d5
	cmp.l %d2,%d5
	jeq .L2269
	mvs.b (%a0),%d3
	moveq #12,%d1
	cmp.l %d2,%d1
	jeq .L2256
	mov3q.l #3,%d5
	cmp.l %d2,%d5
	jeq .L2259
	move.l %d2,%d0
	move.l %d2,%d4
	subq.l #1,%d0
	mov3q.l #2,%d5
	cmp.l %d0,%d5
	jcs .L2267
.L2262:
	jsr 1075312702
	move.l 24(%sp),%d1
	add.l #-16092,%d1
	sub.l %d0,%d1
	cmp.l #187903,%d1
	jhi .L2267
	mvz.w #1468,%d5
	remu.l %d5,%d0:%d1
	divu.l %d5,%d1
	tst.l %d0
	jne .L2267
	mov3q.l #3,%d0
	cmp.l %d2,%d0
	seq %d2
	move.l %d1,%d3
	mvs.b %d2,%d0
	neg.l %d0
	jra .L2261
.L2259:
	tst.b %d0
	jne .L2264
	addq.l #1,ed+208
	mov3q.l #1,ed+504
.L2254:
	movem.l (%sp),#60
	lea (16,%sp),%sp
	rts
.L2264:
	mov3q.l #3,%d4
	jra .L2262
.L2267:
	clr.l %d0
	jra .L2261
	.size	ed_report, .-ed_report
	.align	2
	.globl	pm_menu_add
	.type	pm_menu_add, @function
pm_menu_add:
	link.w %fp,#-68
	move.l %a3,-(%sp)
	move.l %a2,-(%sp)
	tst.l 8(%fp)
	jeq .L2270
	lea (-64,%fp),%a3
	clr.l %d0
	move.l %a3,%a0
.L2272:
	clr.l 12(%a0)
	clr.l 8(%a0)
	clr.l (%a0)
	clr.l 4(%a0)
	addq.l #1,%d0
	lea (16,%a0),%a0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jne .L2272
	mov3q.l #1,-(%sp)
	jsr 1074276820
	mov3q.l #4,-(%sp)
	move.l #pm_label,%d1
	move.l %d0,-64(%fp)
	move.l #1074764344,%d0
	move.l %d1,-52(%fp)
	move.l %d0,-56(%fp)
	jsr 1074276820
	mov3q.l #1,-(%sp)
	move.l %d0,%a2
	jsr 1074276820
	pea 84.w
	move.l #pm_icon,%d1
	move.l %d0,-32(%fp)
	move.l #1074764518,%d0
	move.l %d0,-24(%fp)
	move.l %d1,-20(%fp)
	jsr 1074276820
	lea (16,%sp),%sp
	move.l %d0,-68(%fp)
	tst.l -64(%fp)
	jeq .L2270
	tst.l %a2
	jeq .L2270
	tst.l -32(%fp)
	jeq .L2270
	tst.l %d0
	jeq .L2270
	move.l 8(%fp),(%a2)
	pea 8.w
	move.l #1074764426,%d0
	mov3q.l #-1,-(%sp)
	move.l #pm_action,%d1
	pea -16(%fp)
	pea -32(%fp)
	pea -48(%fp)
	move.l %a3,-(%sp)
	move.l %a2,-48(%fp)
	move.l %d0,-40(%fp)
	move.l %d1,-36(%fp)
	mov3q.l #3,%a2
	move.l -68(%fp),-(%sp)
	jsr 1074212688
	move.l -68(%fp),-(%sp)
	move.l 8(%fp),-(%sp)
	jsr 1074210694
	lea (36,%sp),%sp
.L2273:
	mvz.w %a2,%d0
	subq.l #1,%a2
	lsl.l #4,%d0
	pea (%a3,%d0.l)
	jsr 1075251654
	addq.l #4,%sp
	mov3q.l #-1,%d0
	cmp.l %a2,%d0
	jne .L2273
	addq.l #1,pm+4
.L2270:
	move.l -76(%fp),%a2
	move.l -72(%fp),%a3
	unlk %fp
	rts
	.size	pm_menu_add, .-pm_menu_add
	.align	2
	.globl	pm_pick
	.type	pm_pick, @function
pm_pick:
	mvz.b 1093765506,%d0
	move.l 4(%sp),%a0
	moveq #11,%d1
	addq.l #1,pm+8
	cmp.l %d0,%d1
	jcc .L2286
	addq.l #1,pm+24
	pea pm_t_track
.L2290:
	move.l %a0,-(%sp)
	jsr pm_popup
	addq.l #8,%sp
	rts
.L2286:
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L2288
	move.l commits,%d1
	cmp.l pm+28.l,%d1
	jne .L2289
.L2288:
	addq.l #1,pm+20
	pea pm_t_none
	jra .L2290
.L2289:
	move.l (%a0),%a1
	addq.l #1,%d0
	move.l %a0,4(%sp)
	move.l %d0,pm
	move.l 128(%a1),%a1
	jmp (%a1)
	.size	pm_pick, .-pm_pick
	.align	2
	.globl	cu_prep
	.type	cu_prep, @function
cu_prep:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d2
	tst.b cu.l
	jeq .L2291
	move.l %d2,-(%sp)
	addq.l #1,cu+12
	jsr cu_src_setup
	addq.l #4,%sp
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-48,%d0
	cmp.l %d0,%d1
	jcc .L2293
	moveq #43,%d0
	cmp.l %d2,%d0
	jne .L2291
.L2293:
	moveq #11,%d1
	cmp.l 12(%sp),%d1
	jcs .L2291
	move.l #1075731444,%a0
	cmp.l sv+88.l,%a0
	jne .L2291
	lea (15,%sp),%a0
	mvz.b cu+30,%d0
	move.b (%a0),cu+10
	lea st+8,%a0
	move.b %d2,cu+9
	move.l (%a0),cu+16
	cmp.l 12(%sp),%d0
	jne .L2295
	move.b cu+28,%d0
.L2294:
	move.b %d0,cu+29
.L2291:
	move.l (%sp)+,%d2
	rts
.L2295:
	clr.b %d0
	jra .L2294
	.size	cu_prep, .-cu_prep
	.align	2
	.globl	cu_mi_settling
	.type	cu_mi_settling, @function
cu_mi_settling:
	mvz.b cu+11,%d1
	move.l 4(%sp),%d0
	addq.l #1,%d0
	cmp.l %d1,%d0
	jne .L2298
	move.l st+8,%d0
	moveq #15,%d1
	sub.l cu+24,%d0
	cmp.l %d0,%d1
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
.L2296:
	rts
.L2298:
	clr.l %d0
	jra .L2296
	.size	cu_mi_settling, .-cu_mi_settling
	.align	2
	.type	tick_body, @function
tick_body:
	link.w %fp,#-128
	move.l #-66650100,%a0
	movem.l #15612,(%sp)
	move.l rx,%d2
	addq.l #1,st+8
	move.l 8(%fp),%a2
	move.l (%a0),st+300
	tst.l st
	jne .L2300
	jsr lf2p_init
	tst.l %d0
	jne .L2299
	tst.b boot_ram.l
	jne .L2302
	pea 1024.w
	pea shadow
	lea ram_zero,%a2
	jsr (%a2)
	pea 1024.w
	pea staging
	jsr (%a2)
	pea 1024.w
	pea comp
	jsr (%a2)
	pea 1024.w
	pea comp_in
	jsr (%a2)
	lea (32,%sp),%sp
	pea 2816.w
	pea txt_st
	jsr (%a2)
	pea 2816.w
	pea txt_sh
	jsr (%a2)
	pea 2816.w
	pea txt_tl
	jsr (%a2)
	pea 3968.w
	pea ux
	jsr (%a2)
	lea (32,%sp),%sp
	jsr fxg_check
	moveq #1,%d0
	move.b %d0,boot_ram
.L2299:
	movem.l -128(%fp),#15612
	unlk %fp
	rts
.L2302:
	jsr lf2_make
	move.l #1381321040,%d3
	move.l %d2,st+16
	move.l #rui_sysex,%d1
	move.l %d1,1075551840
	move.l %d3,1075551836
	mov3q.l #1,st
	jra .L2299
.L2300:
	lea lf2,%a3
	tst.b lf2+2.l
	jeq .L2303
	move.l lf2+40,%d4
	cmp.l pmo+68.l,%d4
	jne .L2304
	move.l lf2+44,%d5
	cmp.l pmo+72.l,%d5
	jeq .L2305
.L2304:
	mov3q.l #1,lf2_rm+12
	moveq #1,%d6
	move.b %d6,hook_gate
.L2303:
	tst.b host_close.l
	jeq .L2307
	mvz.b host_close,%d0
	subq.l #2,%d0
	tst.l %d0
	jne .L2606
	tst.l st+4
	sne %d3
	mvs.b %d3,%d3
	neg.l %d3
.L2308:
	clr.b %d4
	lea commits,%a0
	move.b %d4,host_close
	move.b %d4,host_open
	move.l (%a0),sv+12
	mov3q.l #1,-(%sp)
	move.l %a2,-(%sp)
	jsr leave
	addq.l #8,%sp
	tst.l %d3
	jeq .L2307
	move.l 1100949720,%a4
	jsr sq_grid
	tst.l %d0
	jeq .L2307
	move.b 362(%a4),%d3
	clr.l -(%sp)
	move.l %a4,-(%sp)
	jsr 1073963914
	move.l %a4,-(%sp)
	jsr 1073963780
	lea (12,%sp),%sp
	tst.b %d3
	jeq .L2309
	move.l %a4,-(%sp)
	jsr 1073963072
	addq.l #4,%sp
.L2309:
	addq.l #1,sq+556
.L2307:
	tst.b host_open.l
	jeq .L2310
	clr.b %d0
	clr.l -(%sp)
	mov3q.l #1,-(%sp)
	move.l %a2,-(%sp)
	move.b %d0,host_open
	jsr enter
	lea (12,%sp),%sp
.L2310:
	move.l st+956,%d0
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L2311
	cmp.l #65534,%d0
	jhi .L2312
	tst.l %d0
	jne .L2313
	moveq #50,%d3
	cmp.l st+8.l,%d3
	jcc .L2314
.L2313:
	addq.l #1,%d0
	move.l %d0,st+956
	moveq #10,%d4
	cmp.l %d0,%d4
	jne .L2312
.L2315:
	moveq #1,%d6
	move.w #4095,%d7
	move.l %d2,st+964
	move.l #536813567,%d0
	mov3q.l #1,st+960
	mov3q.l #1,st+1106
	move.b %d6,st+992
	move.b %d6,mr+13
	move.b %d6,mr+19
	move.w %d7,ar+60
#APP
| 3493 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jsr sq_forget
	lea commits,%a0
	move.l (%a0),pm+28
	clr.l ls_host_p13
.L2316:
	move.l host_rehello,%d0
	cmp.l st+1102.l,%d0
	jeq .L2320
	move.l %d0,st+1102
	moveq #9,%d0
	cmp.l st+956.l,%d0
	jcc .L2320
	move.l st+1098,%d1
	move.l st+8,%d0
	tst.l %d1
	jeq .L2321
	move.l %d0,%a0
	sub.l %d1,%a0
	moveq #19,%d1
	cmp.l %a0,%d1
	jcc .L2320
.L2321:
	moveq #1,%d3
	move.w #4095,%d4
	move.l %d0,st+1098
	move.l #536813567,%d0
	addq.l #1,st+1094
	mov3q.l #3,st+960
	move.b %d3,st+992
	move.b %d3,mr+13
	move.b %d3,mr+19
	move.w %d4,ar+60
#APP
| 3503 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jsr sq_forget
	clr.l ls_host_p13
.L2320:
	cmp.l st+1110.l,%d2
	jeq .L2322
	mov3q.l #1,st+1114
.L2322:
	move.l st+1114,%d1
	tst.l %d1
	jne .L2607
	mvz.w #199,%d5
	cmp.l st+956.l,%d5
	scs %d0
	mvs.b %d0,%d0
	neg.l %d0
.L2323:
	cmp.l rui_quiet.l,%d0
	jeq .L2324
	tst.l rui_quiet
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	move.l %d0,rui_quiet
	tst.l rui_quiet
	jeq .L2325
	lea st+8,%a0
	addq.l #1,rui_qn
	move.l (%a0),st+1118
.L2324:
	tst.l rui_quiet
	jeq .L2326
	move.l st+8,%d0
	move.l %d0,%d1
	sub.l st+1118,%d1
	cmp.l #599,%d1
	jls .L2326
	cmp.l #16383,%d0
	jls .L2327
	mvz.w #16383,%d0
.L2327:
	move.l %d0,%d1
	moveq #127,%d6
	and.l %d6,%d0
	move.w #13569,%d5
	move.w #32575,%d7
	lsr.l #7,%d1
	move.l #-260222380,%d4
	move.l %d4,-42(%fp)
	move.b %d1,-36(%fp)
	move.b %d0,-35(%fp)
	moveq #2,%d0
	move.w %d5,-38(%fp)
	move.w %d7,-34(%fp)
	move.b %d0,-32(%fp)
	tst.b fxg+4.l
	sne %d0
	neg.l %d0
	lsl.l #4,%d0
	tst.b (%a3)
	jeq .L2608
	tst.b fxg+4.l
	sne %d1
	mvs.b %d1,%d1
	neg.l %d1
	lsl.l #5,%d1
.L2328:
	or.l %d1,%d0
	moveq #9,%d1
	moveq #-9,%d3
	pea 13.w
	pea -42(%fp)
	or.l %d1,%d0
	move.b %d3,-30(%fp)
	move.b %d0,-31(%fp)
	jsr send_any
	addq.l #8,%sp
	tst.l %d0
	jeq .L2326
	lea st+8,%a0
	move.l (%a0),st+1118
	addq.l #1,st+1122
.L2326:
	tst.b st+992.l
	jeq .L2330
	tst.b sv.l
	jeq .L2330
	lea sv+1,%a0
	moveq #1,%d0
	move.w #257,%a1
	move.b (%a0),sv+5
	move.b %d0,sv+4
	move.w %a1,sv+6
.L2330:
	tst.l splash_req
	jeq .L2332
	move.l splash_req,%d3
	clr.l splash_req
	tst.l st+4
	jne .L2333
	moveq #127,%d0
	and.l %d0,%d3
	tst.l %d3
	jeq .L2334
	tst.l commits
	jne .L2335
.L2333:
	addq.l #1,st+984
.L2332:
	tst.l st+4
	jeq .L2337
	cmp.l st+16.l,%d2
	jeq .L2338
	clr.l st+12
.L2339:
	move.l %d2,st+16
	clr.b %d0
	move.l st+8,%a1
	sub.l %a5,%a5
	lea st+408,%a0
.L2345:
	move.l (%a0)+,%d1
	tst.l %d1
	jeq .L2343
	move.l %a1,%d3
	sub.l %d1,%d3
	jmi .L2343
	moveq #1,%d0
	clr.l -4(%a0)
.L2343:
	addq.l #1,%a5
	moveq #16,%d4
	cmp.l %a5,%d4
	jne .L2345
	tst.b %d0
	jeq .L2346
	mov3q.l #1,st+344
.L2346:
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr sv_tick
	addq.l #8,%sp
	tst.l sv+152
	jne .L2347
	mvs.w #-256,%d5
	and.l %d5,st+224
.L2347:
	tst.b ls.l
	jeq .L2348
	move.l ls_smpl,%d1
	lea sv,%a0
	move.b (%a0),%d0
	tst.l %d1
	jeq .L2349
	tst.b sv+8.l
	jne .L2350
	tst.b %d0
	jeq .L2351
	tst.b sv+3.l
	jne .L2351
	mvz.b sv+1,%d1
	mvz.b ls+1,%d0
	cmp.l %d1,%d0
	jne .L2351
	tst.l st+4
	jne .L2351
	move.l commits,%d6
	cmp.l sv+12.l,%d6
	jne .L2351
	move.l st+8,%d0
	moveq #20,%d7
	sub.l ls+130,%d0
	cmp.l %d0,%d7
	jcc .L2348
.L2351:
	move.l commits,%d3
	cmp.l sv+12.l,%d3
	jne .L2353
	move.l st+8,%d0
	moveq #20,%d4
	sub.l ls+130,%d0
	cmp.l %d0,%d4
	jcc .L2353
	move.l st+968,%d5
	addq.l #1,%d5
	move.l %d5,ls+138
	jra .L2353
.L2305:
	tst.b hook_gate.l
	jne .L2303
	moveq #127,%d0
	and.l -2147457096,%d0
	cmp.l lf2+12.l,%d0
	jne .L2306
	mvz.b fxg+1,%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L2303
	add.l #80,%d0
	tst.w (%a3,%d0.l*2)
	jeq .L2303
.L2306:
	moveq #1,%d0
	move.b %d0,hook_gate
	jra .L2303
.L2606:
	clr.l %d3
	jra .L2308
.L2314:
	move.l st+4,%d0
	tst.l %d0
	jeq .L2312
	moveq #10,%d5
	move.l %d5,st+956
	jra .L2315
.L2312:
	move.l st+960,%d3
	move.l %d3,%d1
	subq.l #1,%d1
	lsr.l #1,%d1
	jne .L2316
	moveq #20,%d1
	moveq #20,%d5
	muls.l %d3,%d1
	cmp.l %d1,%d5
	seq %d1
	neg.l %d1
	tst.b %d1
	jeq .L2317
	moveq #30,%d1
.L2318:
	cmp.l %d1,%d0
	jne .L2316
	cmp.l st+964.l,%d2
	jne .L2319
	moveq #1,%d6
	move.w #4095,%d7
	addq.l #1,%d3
	move.l %d3,st+960
	move.l #536813567,%d0
	mov3q.l #1,st+1106
	move.b %d6,st+992
	move.b %d6,mr+13
	move.b %d6,mr+19
	move.w %d7,ar+60
#APP
| 3495 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jra .L2316
.L2317:
	moveq #50,%d1
	jra .L2318
.L2319:
	mov3q.l #3,st+960
	jra .L2316
.L2607:
	clr.l %d0
	jra .L2323
.L2325:
	tst.l %d1
	jeq .L2324
	move.w #199,%a1
	cmp.l st+956.l,%a1
	jcc .L2324
	moveq #1,%d0
	move.w #4095,%d1
	addq.l #1,rui_qn+4
	mov3q.l #3,st+960
	move.b %d0,st+992
	move.b %d0,mr+13
	move.b %d0,mr+19
	move.w %d1,ar+60
	move.l #536813567,%d0
#APP
| 3515 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	moveq #1,%d3
	move.b %d3,hook_gate+2
	jsr sq_forget
	clr.l ls_host_p13
	jra .L2324
.L2608:
	clr.l %d1
	jra .L2328
.L2311:
	tst.l %d0
	jeq .L2331
	moveq #1,%d0
	addq.l #1,pmo+72
	move.b %d0,hook_gate+1
.L2331:
	clr.b %d1
	mov3q.l #2,rui_quiet
	lea host_rehello,%a0
	move.l (%a0),st+1102
	clr.l qp+4
	lea qp+56,%a1
	move.l (%a1),qp+60
	lea qp+92,%a3
	move.l %d2,st+1110
	move.l (%a3),qp+96
	clr.l ls_host_presets
	clr.l ls_host_p13
	clr.l fk_claim
	clr.l lp_claim
	clr.l st+1114
	clr.l st+956
	clr.l st+960
	clr.l st+1106
	clr.l st+1098
	clr.l qp+100
	clr.l ms
	clr.l ms+152
	clr.l ms+16
	clr.l ms+60
	clr.l ms+4
	clr.l ms+8
	move.b %d1,st+992
	tst.l sq
	jeq .L2330
	jsr sq_forget
	jra .L2330
.L2334:
	mov3q.l #2,-(%sp)
	move.l %a2,-(%sp)
	jsr splash_end
	addq.l #8,%sp
	jra .L2332
.L2335:
	tst.l st+972
	jne .L2336
	mov3q.l #1,st+972
	jsr ovl_pub
	addq.l #1,st+980
	mov3q.l #-1,st+20
	clr.l st+12
	mov3q.l #1,st+344
.L2336:
	move.l %d3,st+976
	jra .L2332
.L2338:
	move.l st+12,%d0
	addq.l #1,%d0
	move.l %d0,st+12
	moveq #19,%d1
	cmp.l %d0,%d1
	jcc .L2339
	mov3q.l #2,-(%sp)
	move.l %a2,-(%sp)
	jsr leave
	clr.l mask_set
.L2947:
	addq.l #8,%sp
	jra .L2339
.L2337:
	tst.l st+972
	jeq .L2339
	cmp.l st+16.l,%d2
	jeq .L2340
	clr.l st+12
.L2341:
	move.l st+976,%d0
	subq.l #1,%d0
	move.l %d0,st+976
	tst.l %d0
	jne .L2339
	mov3q.l #1,-(%sp)
	jra .L2948
.L2340:
	move.l st+12,%d0
	addq.l #1,%d0
	move.l %d0,st+12
	moveq #19,%d3
	cmp.l %d0,%d3
	jcc .L2341
	mov3q.l #3,-(%sp)
.L2948:
	move.l %a2,-(%sp)
	jsr splash_end
	jra .L2947
.L2359:
	tst.b sv.l
	jeq .L2357
	tst.b sv+8.l
	jeq .L2357
	mvz.b sv+1,%d2
	mvz.b 1093765506,%d1
	cmp.l %d2,%d1
	jne .L2357
	mvz.b sv+2,%d1
	cmp.l %d0,%d1
	jne .L2357
	clr.l -(%sp)
	clr.l -(%sp)
	jsr ls_enc
	addq.l #8,%sp
	tst.l %d0
	jeq .L2357
	clr.l u46+8
	addq.l #1,u46+28
	jra .L2357
.L2362:
	move.l %d2,-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr enter
	lea (12,%sp),%sp
	addq.l #1,pm+12
	jra .L2360
.L2609:
	mov3q.l #1,%d3
	jra .L2371
.L2372:
	tst.b %d0
	jeq .L2376
	tst.l st+4
	jne .L2376
.L2374:
	addq.l #1,lp+40
.L2376:
	moveq #1,%d4
	move.l (%a3),%a0
	clr.l -(%sp)
	move.l %a3,-(%sp)
	move.l 96(%a0),%a0
	jsr (%a0)
	addq.l #1,lp+32
	addq.l #8,%sp
	move.b %d4,32(%a2)
.L2370:
	move.l %a3,-(%sp)
	moveq #17,%d5
	jsr (%a4)
	addq.l #4,%sp
	cmp.l %d0,%d5
	jne .L2610
	move.l %a3,%d0
	clr.l %d3
	jra .L2375
.L2610:
	clr.l %d3
	clr.l %d0
	jra .L2375
.L2366:
	clr.l lp+16
	clr.l lp+12
	clr.l %d3
	jra .L2377
.L2611:
	moveq #64,%d0
	jra .L2380
.L2382:
	tst.b lp.l
	jeq .L2384
	mvz.b lp+1,%d1
	cmp.l %d0,%d1
	jeq .L2383
.L2384:
	moveq #1,%d7
	move.l %d0,-(%sp)
	move.b %d2,lp+1
	addq.l #1,lp+24
	move.b %d7,lp
	jsr (report_mode.constprop.0)
	addq.l #4,%sp
	jra .L2383
.L2379:
	tst.b lp.l
	jeq .L2383
	clr.b %d0
	clr.l -(%sp)
	move.l %a2,-(%sp)
	addq.l #1,lp+28
	move.b %d0,lp
	jsr leave
	addq.l #8,%sp
	jra .L2383
.L2388:
	mov3q.l #1,%d2
	and.l %d0,%d2
	lsr.l #1,%d0
	add.l %d2,%a0
	moveq #1,%d2
	jra .L2387
.L2391:
	addq.l #2,%a1
	addq.l #1,%d2
	cmp.l #128,%d2
	jne .L2393
.L2390:
	tst.l %d3
	jeq .L2401
	move.l %d3,-(%sp)
	jsr lp_pid
	addq.l #4,%sp
	moveq #17,%d1
	cmp.l %d0,%d1
	jne .L2401
	move.l lf2p+24,%d2
	moveq #127,%d0
	and.l -2147457096,%d0
	cmp.l lf2+4.l,%d2
	jne .L2402
	cmp.l lf2p+28.l,%d0
	jeq .L2403
.L2402:
	moveq #1,%d3
	move.b %d3,32(%a2)
.L2403:
	lea lf2+4,%a0
	move.l (%a0),lf2p+24
	move.l %d0,lf2p+28
.L2401:
	tst.l st+4
	jeq .L2404
	tst.l st+1058
	jne .L2405
	tst.l sv+96
	jne .L2406
	move.l sv+88,-(%sp)
	jsr overlay
	addq.l #4,%sp
	tst.l %d0
	jeq .L2404
	lea st+8,%a1
	mov3q.l #1,st+1058
	mov3q.l #1,st+1062
	move.l (%a1),st+1066
	addq.l #1,st+1070
	addq.l #1,st+1090
.L2407:
	tst.l st+4
	jne .L2405
	clr.l st+1058
.L2409:
	tst.l st+972
	jne .L2406
	tst.b sv+8.l
	jne .L2406
.L2413:
	move.l st+1082,%d0
	tst.l %d0
	jeq .L2415
	sub.l st+8,%d0
	tst.l %d0
	jgt .L2416
	clr.l st+1082
.L2416:
	moveq #1,%d4
	move.b %d4,32(%a2)
.L2415:
	move.l sq_gen,%d0
	move.b 1093765506,%d2
	cmp.l sq+400.l,%d0
	jeq .L2417
	mov3q.l #1,%d1
	and.l %d0,%d1
	btst #0,%d0
	jne .L2417
	sub.l %a0,%a0
	lea sq_req,%a1
.L2418:
	lea (%a1,%a0.l),%a3
	mov3q.l #7,%d3
	move.b (%a3),-42(%fp,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d3
	jne .L2418
	cmp.l sq_gen.l,%d0
	jne .L2417
	move.l %d0,sq+400
	mvz.b -41(%fp),%d0
	mvz.b -42(%fp),%d3
	lsl.l #7,%d0
	or.l %d3,%d0
	mvz.b -39(%fp),%d3
	and.l #4095,%d0
	move.l %d0,sq+4
	mvz.b -38(%fp),%d0
	lsl.l #7,%d0
	or.l %d3,%d0
	move.b -40(%fp),%d3
	and.l #4095,%d0
	or.l sq+4,%d0
	move.l %d0,sq+8
	move.w %d3,%ccr
	jeq .L2420
	move.l sq+4,%d1
.L2420:
	mvz.b -36(%fp),%d0
	mvz.b -37(%fp),%d4
	lsl.l #7,%d0
	or.l %d4,%d0
	moveq #1,%d4
	and.l #4095,%d0
	or.l %d1,%d0
	move.l %d0,pin
	move.b %d4,hook_gate+3
	tst.l sq
	jeq .L2421
	btst #1,%d3
	jeq .L2422
.L2421:
	mvz.w #255,%d5
	mvz.w #8191,%d6
	addq.l #1,sq+452
	mov3q.l #1,ed+220
	move.l %d5,sq+404
	move.l %d6,ed+388
.L2422:
	mov3q.l #1,sq
.L2417:
	tst.l sq
	jne .L2423
	clr.l sq+408
.L2424:
	move.l st+4,%d0
	move.l led_gen,%d1
	or.l sq+408,%d0
	jeq .L2482
	tst.l sq+468
	jne .L2483
	lea led_gen,%a1
	move.l (%a1),st+1002
	lea pg_gen,%a3
	move.l #2139062143,%a4
	clr.l st+1006
	mov3q.l #1,sq+476
	move.l (%a3),sq+472
	move.l %a4,sq+480
.L2483:
	mov3q.l #1,sq+468
	cmp.l st+1002.l,%d1
	jeq .L2485
	btst #0,%d1
	jne .L2485
	move.b led_req_mode,%d2
	clr.l %d0
	lea led_req,%a0
.L2486:
	lea (%a0,%d0.l),%a1
	moveq #16,%d3
	move.b (%a1),-42(%fp,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d3
	jne .L2486
	cmp.l led_gen.l,%d1
	jne .L2485
	mvz.b %d2,%d2
	move.l %d1,st+1002
	clr.l %d0
	lea st+1022,%a0
	move.l %d2,st+1006
.L2488:
	moveq #16,%d1
	lea -42(%fp,%d0.l),%a1
	move.b (%a1),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L2488
	moveq #1,%d2
	move.b %d2,led_owed
.L2485:
	mov3q.l #1,%d3
	cmp.l st+1006.l,%d3
	jne .L2484
	tst.l sv+152
	jne .L2949
	clr.l led_again
	tst.b ov_on.l
	jeq .L2493
	tst.b led_owed.l
	jeq .L2491
.L2493:
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L2619
	addq.l #1,st+1018
	jra .L2491
.L2394:
	addq.l #1,%d4
	jra .L2392
.L2395:
	move.l -88(%fp),%d7
	lea lf2,%a4
	mvz.w (%a4,%d7.l*2),%d1
	and.l -84(%fp),%d1
	tst.l %d1
	jne .L2397
	mvz.w #16256,%d1
	jra .L2396
.L2400:
	pea 26.w
	pea -42(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2390
	mov3q.l #1,%d0
	add.l #26,%d2
	lsl.l %d4,%d0
	move.w (%a3,%d2.l*2),%d1
	addq.l #1,lf2p+8
	not.l %d0
	and.l %d1,%d0
	move.w %d0,(%a3,%d2.l*2)
	jra .L2390
.L2404:
	tst.l st+1058
	jne .L2407
.L2408:
	tst.l st+4
	jeq .L2409
.L2406:
	tst.l st+1058
	jne .L2413
	move.l commits,%d2
	cmp.l st+20.l,%d2
	jne .L2414
	tst.l st+344
	jeq .L2413
.L2414:
	moveq #1,%d3
	move.b %d3,32(%a2)
	jra .L2413
.L2405:
	move.l sv+88,%d0
	cmp.l #1075650164,%d0
	jeq .L2410
	move.l %d0,-(%sp)
	jsr overlay
	addq.l #4,%sp
	tst.l %d0
	jeq .L2411
.L2410:
	mov3q.l #1,st+1062
	jra .L2408
.L2411:
	tst.l st+1062
	jne .L2412
	move.l st+8,%d0
	moveq #20,%d1
	sub.l st+1066,%d0
	cmp.l %d0,%d1
	jcc .L2408
.L2412:
	clr.l st+1058
	mov3q.l #-1,st+20
	mov3q.l #1,st+344
	jra .L2408
.L2423:
	mvz.b %d2,%d2
	lea sq_grid,%a3
	moveq #11,%d7
	cmp.l %d2,%d7
	jcs .L2425
	move.l sq+4,%d0
	btst %d2,%d0
	jne .L2426
.L2425:
	clr.l %d0
.L2427:
	cmp.l sq+408.l,%d0
	jne .L2428
	tst.l %d0
	jeq .L2429
	cmp.l sq+412.l,%d2
	jeq .L2429
.L2428:
	move.l %d0,sq+408
	mov3q.l #1,%d0
	or.l %d0,sq+404
	move.l %d2,sq+412
.L2429:
	move.l 1093622275,%d1
	move.l 1093622271,%d0
	move.l 1093765539,%a1
	tst.l %d1
	jlt .L2430
	move.l %d1,%d0
.L2431:
	cmp.l #255,%d0
	jhi .L2432
	moveq #20,%d4
	muls.l %d4,%d0
	move.l %d0,%a0
	add.l #1093615249,%a0
	move.b (%a0),%d0
	mvz.b 1(%a0),%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	jra .L2434
.L2426:
	jsr (%a3)
	jra .L2427
.L2430:
	tst.l %a1
	jeq .L2431
	cmp.l #255,%d0
	jhi .L2432
	moveq #20,%d1
	muls.l %d1,%d0
	move.l %d0,%a0
	add.l #1093615231,%a0
	move.b (%a0),%d1
	mvz.b 1(%a0),%d0
	mvz.b %d1,%d1
	lsl.l #8,%d1
	or.l %d1,%d0
	and.l #32768,%d1
	tst.l %d1
	jeq .L2431
	move.b 4(%a0),%d0
	move.b 5(%a0),%d1
	mov3q.l #1,%d2
	cmp.l %a1,%d2
	jeq .L2433
.L2432:
	mov3q.l #-1,%d0
.L2434:
	mov3q.l #1,%d5
	cmp.l 1079807120.l,%d5
	jne .L2436
	tst.l 1079807448
	jeq .L2436
	mvs.b 1079807237,%d0
.L2436:
	move.b 1079807236,%d1
	move.l sq+360,%d2
	moveq #127,%d6
	and.l %d6,%d1
	btst #8,%d2
	jeq .L2438
	move.l %d1,%d0
	moveq #127,%d1
	and.l %d2,%d1
.L2439:
	cmp.l %d1,%d0
	jeq .L2613
.L2440:
	cmp.l sq+420.l,%d1
	jne .L2441
	cmp.l sq+424.l,%d0
	jeq .L2442
.L2441:
	move.l %d0,sq+424
	mov3q.l #4,%d0
	or.l %d0,sq+404
	move.l %d1,sq+420
.L2442:
	jsr 1075320104
	move.l %d0,-(%sp)
	jsr 1073963888
	addq.l #4,%sp
	tst.l %d0
	sne %d2
	mvs.b %d2,%d2
	neg.l %d2
	jsr (%a3)
	cmp.l sq+428.l,%d2
	jne .L2443
	cmp.l sq+432.l,%d0
	jeq .L2444
.L2443:
	moveq #16,%d1
	or.l %d1,sq+404
	move.l %d2,sq+428
	move.l %d0,sq+432
.L2444:
	move.l 1076395164,%d0
	and.l #2097151,%d0
	cmp.l sq+436.l,%d0
	jeq .L2445
	moveq #32,%d2
	or.l %d2,sq+404
	move.l %d0,sq+436
.L2445:
	move.b 1081877443,%d0
	mvz.b 1081877444,%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	and.l #8191,%d0
	cmp.l sq+440.l,%d0
	jeq .L2446
	moveq #8,%d3
	or.l %d3,sq+404
	move.l %d0,sq+440
.L2446:
	move.b 1081877445,%d0
	mvz.b 1081877446,%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	and.l #8191,%d0
	cmp.l sq+552.l,%d0
	jeq .L2447
	mvz.w #128,%d4
	move.l %d0,sq+552
	or.l %d4,sq+404
.L2447:
	mov3q.l #1,%d5
	move.l 1079807120,%d2
	cmp.l %d2,%d5
	jne .L2448
	move.l st+8,%d0
	moveq #19,%d6
	sub.l sq+444,%d0
	cmp.l %d0,%d6
	jcc .L2448
	moveq #64,%d7
	or.l %d7,sq+404
.L2448:
	move.l sq+404,%d0
	btst #0,%d0
	jeq .L2449
	move.l sq+408,%d0
	move.b %d0,-42(%fp)
	tst.l %d0
	jeq .L2614
	move.b sq+415,%d0
.L2450:
	mov3q.l #2,-(%sp)
	pea -42(%fp)
	pea 8.w
	move.b %d0,-41(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-2,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L2449:
	btst #1,%d0
	jeq .L2451
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jcc .L2615
	clr.l %d0
.L2452:
	move.b %d0,-42(%fp)
	move.l 1100784300,-(%sp)
	pea -41(%fp)
	jsr blk4
	mov3q.l #5,-(%sp)
	pea -42(%fp)
	mov3q.l #1,-(%sp)
	jsr sq_send2
	lea (20,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-3,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L2451:
	move.w %d0,%ccr
	jne .L2453
	lea sq+423,%a0
	lea sq+427,%a1
	move.b (%a0),-42(%fp)
	move.b (%a1),-41(%fp)
	mov3q.l #2,-(%sp)
	pea -42(%fp)
	mov3q.l #2,-(%sp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-5,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L2453:
	move.w %d0,%ccr
	jpl .L2454
	move.l sq+440,%d0
	moveq #127,%d1
	mov3q.l #2,-(%sp)
	pea -42(%fp)
	and.l %d0,%d1
	lsr.l #7,%d0
	mov3q.l #5,-(%sp)
	move.b %d1,-42(%fp)
	moveq #63,%d1
	and.l %d1,%d0
	move.b %d0,-41(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-9,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L2454:
	tst.b %d0
	jpl .L2455
	move.l sq+552,%d0
	moveq #127,%d1
	moveq #63,%d3
	mov3q.l #2,-(%sp)
	and.l %d0,%d1
	lsr.l #7,%d0
	pea -42(%fp)
	pea 13.w
	and.l %d3,%d0
	move.b %d1,-42(%fp)
	move.b %d0,-41(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	move.l sq+404,%d0
	bclr #7,%d0
	move.l %d0,sq+404
.L2455:
	btst #4,%d0
	jeq .L2456
	lea sq+431,%a0
	lea sq+435,%a1
	move.b (%a0),-42(%fp)
	move.b (%a1),-41(%fp)
	mov3q.l #2,-(%sp)
	pea -42(%fp)
	mov3q.l #6,-(%sp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-17,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L2456:
	btst #5,%d0
	jeq .L2457
	moveq #14,%d3
	moveq #127,%d4
	move.l sq+436,%d0
	move.l %d0,%d1
	lsr.l %d3,%d1
	mov3q.l #3,-(%sp)
	pea -42(%fp)
	mov3q.l #7,-(%sp)
	and.l %d4,%d1
	move.b %d1,-42(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	and.l %d4,%d0
	and.l %d4,%d1
	move.b %d0,-40(%fp)
	move.b %d1,-41(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-33,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L2457:
	btst #6,%d0
	jeq .L2458
	move.l 1100784300,-(%sp)
	move.l %fp,%d3
	add.l #-42,%d3
	move.l %d3,-(%sp)
	jsr blk4
	addq.l #8,%sp
	mov3q.l #2,%d5
	cmp.l %d2,%d5
	jcc .L2459
	clr.l %d2
.L2459:
	move.b %d2,-38(%fp)
	moveq #127,%d6
	move.w 1079807124,%d0
	subq.l #1,%d0
	and.l %d6,%d0
	move.b %d0,-37(%fp)
	move.l sq+380,%d0
	cmp.l %d0,%d6
	jcc .L2460
	moveq #127,%d0
.L2460:
	mov3q.l #7,-(%sp)
	move.l %d3,-(%sp)
	pea 9.w
	move.b %d0,-36(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	moveq #-65,%d7
	and.l %d7,sq+404
	lea st+8,%a0
	move.l (%a0),sq+444
.L2458:
	move.l sq+360,%d0
	btst #8,%d0
	jeq .L2461
	moveq #127,%d1
	and.l %d1,%d0
.L2462:
	move.l #85760,%d3
	clr.l %d1
	muls.l %d3,%d0
	move.l ed+224,%d4
	move.l #85685,%d5
	lea ed,%a4
	lea ed+228,%a1
	move.l %d4,-80(%fp)
	move.l #85686,%d6
	move.l %d0,%a3
	move.l %d0,%a0
	add.l #1081989347,%a3
	add.l #1081990056,%a0
.L2468:
	move.l #85689,%d7
	moveq #12,%d0
	mvz.b (%a3,%d7.l),%d4
	cmp.l %d1,%d0
	jeq .L2463
	mvz.b (%a0),%d0
	move.b 2(%a0),%d3
.L2464:
	mvz.b %d3,%d3
	cmp.l (%a1),%d0
	jne .L2465
	cmp.l 52(%a1),%d3
	jne .L2465
	cmp.l 104(%a1),%d4
	jne .L2465
	moveq #12,%d2
	cmp.l %d1,%d2
	jne .L2466
	move.l #85685,%d2
	move.b (%a3,%d2.l),%d2
	move.l #85686,%d7
	mvz.b (%a3,%d7.l),%d7
	mvz.b %d2,%d2
	lsl.l #8,%d2
	or.l %d7,%d2
	cmp.l ed+384.l,%d2
	jeq .L2466
.L2465:
	move.l %d3,52(%a1)
	moveq #12,%d3
	move.l %d0,(%a1)
	move.l %d4,104(%a1)
	cmp.l %d1,%d3
	jne .L2467
	move.b (%a3,%d5.l),%d0
	mvz.b (%a3,%d6.l),%d2
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d2,%d0
	move.l %d0,ed+384
.L2467:
	tst.l -80(%fp)
	jeq .L2466
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	or.l %d0,ed+388
.L2466:
	addq.l #1,%d1
	addq.l #4,%a1
	lea (917,%a0),%a0
	moveq #13,%d4
	cmp.l %d1,%d4
	jne .L2468
	move.b 1079807236,%d1
	moveq #127,%d5
	move.l #85760,%d0
	mov3q.l #1,ed+224
	and.l %d5,%d1
	muls.l %d1,%d0
	move.l %d0,%a1
	add.l #1081989344,%a1
	mvz.w #21441,%d0
	cmp.l ed+400.l,%d1
	jeq .L2469
	move.l %d1,ed+400
	clr.l ed+396
	clr.l ed+500
.L2469:
	move.l ed+396,%d2
	move.l %d2,%d3
	addq.l #1,%d3
	move.l %d3,%d1
	moveq #10,%d6
	lsl.l %d6,%d1
	cmp.l %d0,%d1
	jls .L2616
	move.l %d2,%d1
	move.l %d0,%d5
	lsl.l %d6,%d1
	sub.l %d1,%d5
.L2470:
	move.l %d2,%d1
	moveq #12,%d7
	lsl.l %d7,%d1
	clr.l %d4
	add.l %d1,%a1
	clr.l %d1
.L2471:
	move.l %d1,%d6
	addq.l #1,%d4
	add.l %d6,%d6
	subx.l %d6,%d6
	neg.l %d6
	move.l %d6,%a3
	lea (%a3,%d1.l*2),%a0
	move.l %a0,%d1
	add.l (%a1)+,%d1
	cmp.l %d4,%d5
	jne .L2471
	move.l ed+500,%d4
	move.l %d2,%a0
	lea (101,%a0),%a0
	btst %d2,%d4
	jeq .L2472
	lea ed,%a1
	cmp.l (%a1,%a0.l*4),%d1
	jeq .L2472
	mov3q.l #1,ed+504
.L2472:
	lea ed,%a3
	add.l #1023,%d0
	move.l %d1,(%a3,%a0.l*4)
	mov3q.l #1,%d1
	lsl.l %d2,%d1
	or.l %d4,%d1
	move.l %d1,ed+500
	moveq #10,%d1
	lsr.l %d1,%d0
	cmp.l %d3,%d0
	jhi .L2473
	clr.l %d3
.L2473:
	move.l %d3,ed+396
	move.l %fp,%d2
	clr.l %d4
	add.l #-74,%d2
	lea sq_send2,%a3
	mov3q.l #1,%d3
.L2478:
	move.l ed+388,%d0
	btst %d4,%d0
	jeq .L2474
	moveq #12,%d5
	cmp.l %d4,%d5
	jne .L2617
	moveq #127,%d0
.L2475:
	move.b %d0,-74(%fp)
	move.l 228(%a4),%d0
	moveq #127,%d1
	moveq #127,%d6
	moveq #127,%d7
	and.l %d0,%d1
	lsr.l #7,%d0
	and.l %d6,%d0
	move.b %d1,-73(%fp)
	moveq #127,%d1
	move.b %d0,-72(%fp)
	moveq #127,%d0
	and.l 280(%a4),%d0
	move.b %d0,-71(%fp)
	moveq #127,%d0
	and.l 332(%a4),%d0
	move.b %d0,-70(%fp)
	move.l ed+384,%d0
	and.l %d0,%d1
	lsr.l #7,%d0
	and.l %d7,%d0
	move.b %d1,-69(%fp)
	move.b %d0,-68(%fp)
	moveq #12,%d0
	cmp.l %d4,%d0
	jeq .L2618
	mov3q.l #5,%d0
.L2476:
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	mov3q.l #4,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	move.l %d3,%d0
	lsl.l %d4,%d0
	addq.l #1,ed+392
	not.l %d0
	and.l %d0,ed+388
.L2474:
	addq.l #1,%d4
	addq.l #4,%a4
	moveq #13,%d1
	cmp.l %d4,%d1
	jne .L2478
	lea sq_send2,%a3
.L2479:
	move.l ed+196,%d0
	cmp.l ed+192.l,%d0
	jne .L2480
	tst.l ed+220
	jeq .L2481
	lea ed+219,%a0
	move.b (%a0),-74(%fp)
	mov3q.l #1,-(%sp)
	pea -74(%fp)
	pea 12.w
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	clr.l ed+220
.L2481:
	tst.l ed+504
	jeq .L2424
	move.l st+8,%d0
	sub.l ed+508,%d0
	lsr.l #2,%d0
	jeq .L2424
	move.b 1079807236,%d0
	moveq #127,%d2
	mov3q.l #1,-(%sp)
	pea -74(%fp)
	pea 11.w
	and.l %d2,%d0
	move.b %d0,-74(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	lea st+8,%a0
	clr.l ed+504
	move.l (%a0),ed+508
	addq.l #1,ed+512
	jra .L2424
.L2433:
	mvz.b %d0,%d0
	mvz.b %d1,%d1
	moveq #63,%d3
	lsl.l #8,%d0
	or.l %d1,%d0
	cmp.l %d0,%d3
	jcs .L2432
	mulu.w #30,%d0
	move.l %d0,%a0
	add.l #1093620355,%a0
	move.b (%a0),%d0
	mvz.b 1(%a0),%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	jra .L2431
.L2438:
	moveq #127,%d7
	cmp.l %d0,%d7
	jcc .L2439
.L2613:
	moveq #127,%d0
	jra .L2440
.L2614:
	moveq #127,%d0
	jra .L2450
.L2615:
	move.l %d2,%d0
	jra .L2452
.L2461:
	move.b 1079807236,%d0
	moveq #127,%d2
	and.l %d2,%d0
	jra .L2462
.L2463:
	move.l #85683,%d2
	move.b (%a3,%d2.l),%d0
	move.l #85684,%d3
	move.l #85690,%d7
	mvz.b (%a3,%d3.l),%d2
	move.b (%a3,%d7.l),%d3
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d2,%d0
	jra .L2464
.L2616:
	mvz.w #1024,%d5
	jra .L2470
.L2617:
	move.l %d4,%d0
	jra .L2475
.L2618:
	mov3q.l #7,%d0
	jra .L2476
.L2480:
	moveq #24,%d2
	remu.l %d2,%d1:%d0
	pea 8.w
	lsl.l #3,%d1
	add.l #ed,%d1
	move.l %d1,-(%sp)
	pea 10.w
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2424
	addq.l #1,ed+196
	addq.l #1,ed+204
	jra .L2479
.L2482:
	clr.l sq+468
	clr.l st+1006
.L2484:
	clr.b %d4
	move.b %d4,led_owed
.L2949:
	jsr led_restore
	jsr led_again_tick
.L2491:
	move.l pg_gen,%d0
	move.b ovp_on,%d3
	move.l sq+468,%d2
	mvz.b %d3,%d4
	tst.l %d2
	jeq .L2496
	cmp.l sq+472.l,%d0
	jeq .L2497
	btst #0,%d0
	jne .L2497
	move.b pg_req,%d6
	move.b pg_req+1,%d5
	move.b pg_req+2,%d2
	move.b pg_req+3,%d1
	cmp.l pg_gen.l,%d0
	jne .L2497
	move.b %d6,sq+480
	move.b %d5,sq+481
	move.b %d2,sq+482
	move.b %d1,sq+483
	move.l %d0,sq+472
	mov3q.l #1,sq+476
.L2497:
	move.l sv+152,%d2
	tst.l %d2
	jne .L2620
	clr.l %d1
	lea sq+480,%a0
	mov3q.l #1,%a1
.L2501:
	move.b (%a0,%d1.l),%d0
	moveq #111,%d6
	mvz.b %d0,%d7
	cmp.l %d7,%d6
	jcs .L2498
	move.l %a1,%d5
	lsl.l %d1,%d5
	or.l %d5,%d2
	moveq #15,%d5
	and.l %d0,%d5
	move.b %d5,%d0
	jeq .L2499
	moveq #95,%d6
	cmp.l %d7,%d6
	jcc .L2500
	mov3q.l #1,%d7
	cmp.l 1079807120.l,%d7
	jne .L2621
	move.w 1079807124,%d0
	lsr.l #1,%d0
	and.l %d7,%d0
	eor.l %d7,%d0
	lsl.l #2,%d0
.L2499:
	move.b %d0,-42(%fp,%d1.l)
.L2498:
	addq.l #1,%d1
	mov3q.l #4,%d7
	cmp.l %d1,%d7
	jne .L2501
	tst.l %d2
	jeq .L2496
	mov3q.l #1,%d0
	cmp.l st+1006.l,%d0
	jne .L2496
	moveq #47,%d5
	moveq #16,%d1
	or.l %d1,%d2
	move.b %d5,-38(%fp)
.L2496:
	clr.l %d7
	clr.l %d0
	mov3q.l #1,%d1
	lea ovp_col,%a0
.L2508:
	btst %d0,%d2
	jeq .L2505
	btst %d0,%d4
	jeq .L2506
	mvz.b -42(%fp,%d0.l),%d6
	mvz.b (%a0,%d0.l),%d5
	cmp.l %d6,%d5
	jeq .L2505
.L2506:
	move.l %d1,%d5
	lsl.l %d0,%d5
	or.l %d5,%d7
.L2505:
	addq.l #1,%d0
	mov3q.l #5,%d6
	cmp.l %d0,%d6
	jne .L2508
	move.l sq+476,%d0
	cmp.l %d4,%d2
	jne .L2509
	tst.l %d7
	jne .L2509
	tst.l %d0
	jne .L2511
.L2510:
	move.l pg_again,%d0
	tst.l %d0
	jeq .L2520
	move.l st+8,%d1
	sub.l %d0,%d1
	jmi .L2520
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L2521
	addq.l #1,st+1018
.L2520:
	tst.l st+4
	jeq .L2625
	tst.l st+1058
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
.L2522:
	move.l st+8,%d0
	moveq #10,%d3
	divu.l %d3,%d0
	btst #0,%d0
	jeq .L2626
	clr.b %d3
.L2523:
	mvz.b k44+24,%d0
	cmp.l %d2,%d0
	jne .L2524
	tst.l %d2
	jeq .L2525
	mvz.b k44+25,%d1
	mvz.b %d3,%d0
	cmp.l %d1,%d0
	jeq .L2525
.L2524:
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L2526
	addq.l #1,st+1018
.L2525:
	lea ms,%a3
	tst.l (%a3)
	jeq .L2529
	tst.l ms+4
	jne .L2530
.L2529:
	clr.l %d2
.L2531:
	cmp.l ms+212.l,%d2
	jeq .L2532
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L2533
	addq.l #1,st+1018
.L2532:
	move.l ms+160,%d1
	cmp.l ms+184.l,%d1
	jeq .L2536
	btst #0,%d1
	jne .L2536
	clr.l %d0
	lea (-42,%fp),%a0
.L2537:
	lea (%a3,%d0.l),%a1
	moveq #20,%d2
	lea (164,%a1),%a1
	move.b (%a1),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d2
	jne .L2537
	cmp.l ms+160.l,%d1
	jne .L2536
	clr.b %d3
	move.l %a0,-(%sp)
	move.l %d1,ms+184
	move.b %d3,-23(%fp)
	jsr ms_say
	addq.l #4,%sp
.L2536:
	move.l ms+188,%d0
	tst.l %d0
	jeq .L2539
	sub.l st+8,%d0
	tst.l %d0
	jgt .L2540
	clr.l ms+188
.L2540:
	moveq #1,%d4
	move.b %d4,32(%a2)
.L2539:
	tst.l ms+8
	jeq .L2541
	move.l st+8,%d0
	mov3q.l #5,%d5
	sub.l ms+12,%d0
	cmp.l %d0,%d5
	jcc .L2541
	clr.l ms+8
	jsr ms_stock_ok
	tst.l %d0
	jeq .L2542
	pea ms+28
	moveq #16,%d6
	move.l ms+24,-(%sp)
	or.l %d6,st+216
	addq.l #1,ms+224
	jsr 1074397898
	addq.l #8,%sp
.L2541:
	jsr ms_acc_out
	jsr ms_send
	jsr flush
	move.b pc+79,%d2
	move.l pc_seq,%d1
	lea pc,%a2
	tst.b %d2
	jne .L2543
	btst #0,%d1
	jne .L2544
	cmp.l pc+72.l,%d1
	jeq .L2544
	clr.l %d0
	lea pc_req,%a0
.L2545:
	lea (%a0,%d0.l),%a1
	mov3q.l #6,%d3
	move.b (%a1),-42(%fp,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d3
	jne .L2545
	cmp.l pc_seq.l,%d1
	jne .L2544
	move.b -42(%fp),%d4
	move.w pc+82,%d0
	moveq #127,%d6
	move.l %d1,pc+72
	moveq #11,%d7
	mvz.b %d4,%d5
	addq.l #1,%d0
	move.w %d0,pc+82
	move.b %d6,pc+77
	cmp.l %d5,%d7
	jlt .L2547
	jsr 1075320104
	move.l %d0,-(%sp)
	jsr 1073963888
	addq.l #4,%sp
	tst.l %d0
	jne .L2548
.L2547:
	moveq #3,%d2
.L2549:
	move.b %d2,pc+78
	mvz.b %d2,%d2
	moveq #1,%d1
	move.b %d4,pc+76
	add.l #42,%d2
	move.w (%a2,%d2.l*2),%d0
	move.b %d1,pc+79
	addq.l #1,%d0
	move.w %d0,(%a2,%d2.l*2)
.L2543:
	moveq #-9,%d0
	move.w #10242,%d3
	lea pc+76,%a0
	lea pc+78,%a1
	move.w (%a0),-36(%fp)
	move.b (%a1),-34(%fp)
	pea 10.w
	move.l #-260222380,%d2
	pea -42(%fp)
	move.l %d2,-42(%fp)
	move.w %d3,-38(%fp)
	move.b %d0,-33(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2544
	move.w pc+92,%d0
	clr.b %d1
	addq.l #1,%d0
	move.b %d1,pc+79
	move.w %d0,pc+92
.L2544:
	move.b st+992,%d0
	move.b st+161,%d1
	or.l %d1,%d0
	tst.b %d0
	jne .L2299
	lea (-42,%fp),%a3
	sub.l %a1,%a1
	lea mr,%a0
	clr.l %d1
	move.l %a0,-80(%fp)
	move.l %a3,%d2
	move.l %a3,%a2
	move.l %a0,%a4
.L2565:
	moveq #127,%d0
	and.l -2147457096,%d0
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966773,%a0
	move.b (%a0,%a1.l),%d0
	move.l %d2,%a0
	move.b %d0,(%a0)+
	mvz.b %d0,%d0
	move.l %a0,%d2
	move.l -80(%fp),%a0
	addq.l #1,-80(%fp)
	mvz.b (%a0)+,%d3
	cmp.l %d0,%d3
	jeq .L2564
	addq.l #1,%d1
.L2564:
	lea (152,%a1),%a1
	cmp.l #1824,%a1
	jne .L2565
	tst.b mr+12.l
	jne .L2566
	sub.l %a0,%a0
.L2567:
	lea (%a3,%a0.l),%a1
	moveq #12,%d0
	move.b (%a1),(%a4,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L2567
	moveq #127,%d0
	and.l -2147457096,%d0
	moveq #1,%d1
	move.b %d0,mr+18
	move.b %d1,mr+12
.L2568:
	tst.b sv+4.l
	jeq .L2575
	move.w #-2304,%a1
	move.w #10497,%d2
	lea sv+5,%a0
	move.w (%a0),-36(%fp)
	pea 9.w
	move.l #-260222380,%d1
	move.l %a2,-(%sp)
	move.l %d1,-42(%fp)
	move.w %d2,-38(%fp)
	move.w %a1,-34(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2577
	clr.b %d0
	addq.l #1,sv+64
	move.b %d0,sv+4
.L2575:
	tst.b sv+102.l
	jeq .L2578
	moveq #127,%d0
	moveq #127,%d4
	and.l sv+92,%d0
	move.w #11009,%d3
	move.l #-260222380,%d1
	moveq #14,%d5
	move.l %d1,-74(%fp)
	moveq #28,%d1
	move.l sv+88,%d2
	moveq #127,%d6
	lea sv+100,%a0
	move.b (%a0),-68(%fp)
	move.b %d0,-67(%fp)
	move.l %d2,%d0
	lsr.l %d1,%d0
	move.w %d3,-70(%fp)
	moveq #21,%d3
	move.b %d0,-66(%fp)
	move.l %d2,%d0
	lsr.l %d3,%d0
	and.l %d4,%d0
	move.b %d0,-65(%fp)
	move.l %d2,%d0
	lsr.l %d5,%d0
	and.l %d4,%d0
	move.b %d0,-64(%fp)
	move.l %d2,%d0
	lsr.l #7,%d0
	and.l %d4,%d0
	move.b %d0,-63(%fp)
	moveq #127,%d0
	and.l %d2,%d0
	move.b %d0,-62(%fp)
	move.l sv+96,%d0
	cmp.l %d0,%d6
	jcc .L2579
	moveq #127,%d0
.L2579:
	move.b %d0,-61(%fp)
	clr.l %d0
.L2580:
	lea -74(%fp,%d0.l),%a0
	moveq #14,%d1
	move.b (%a0),(%a2,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L2580
	moveq #-9,%d3
	pea 15.w
	move.l %a2,-(%sp)
	move.b %d3,-28(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2577
	clr.b %d4
	lea sv+100,%a0
	move.b (%a0),sv+101
	lea st+8,%a1
	move.l %d2,sv+104
	move.l (%a1),sv+108
	addq.l #1,sv+112
	move.b %d4,sv+102
.L2578:
	tst.b sv.l
	jeq .L2577
	mvz.b sv+1,%d0
	not.l %d0
	move.l %d0,-(%sp)
	jsr cu_steps
	addq.l #4,%sp
	tst.l %d0
	jne .L2577
	move.l sv+120,%a3
	cmp.l sv+116.l,%a3
	jeq .L2582
	moveq #1,%d0
	move.b %d0,sv+7
.L2582:
	move.l %fp,%d6
	add.l #-74,%d6
	lea sv,%a4
	clr.l %d3
	mov3q.l #-1,%d2
	move.l %d6,%a3
	move.l #cu_mi_settling,%d4
.L2587:
	mvz.b sv+1,%d0
	move.l sv+116,-(%sp)
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr sv_word
	lea (12,%sp),%sp
	move.b sv+7,%d5
	move.l %d6,%a0
	move.w %d0,(%a0)
	tst.b %d5
	jne .L2583
	mvz.w %d0,%d1
	mvz.w 24(%a4),%d7
	cmp.l %d1,%d7
	jeq .L2584
.L2583:
	cmp.l %a5,%d3
	jge .L2585
	move.l %d3,%a5
.L2585:
	move.l %d3,%d2
.L2584:
	mov3q.l #7,%d1
	cmp.l %d3,%d1
	jge .L2586
	tst.w %d0
	jeq .L2586
	mvz.b sv+1,%d0
	move.l %d4,%a0
	move.l %d0,-(%sp)
	jsr (%a0)
	addq.l #4,%sp
	tst.l %d0
	jne .L2577
.L2586:
	addq.l #2,%d6
	addq.l #1,%d3
	addq.l #2,%a4
	moveq #16,%d0
	cmp.l %d3,%d0
	jne .L2587
	tst.b %d5
	jne .L2629
	mov3q.l #-1,%d1
	cmp.l %d2,%d1
	jne .L2588
.L2577:
	lea ar,%a3
	sub.l %a4,%a4
	clr.l %d2
	move.l %a3,%a5
	move.l #sc_arp,%d3
	move.l #-260222380,%d5
	mov3q.l #1,%d7
	move.l #send,%d6
.L2602:
	move.l %d2,%d0
	add.l #12,%d0
	move.w (%a5,%d0.l*2),%d1
	jeq .L2598
	clr.w %d4
	move.l #-2147457096,%a0
	lea ar+48,%a1
	move.w %d4,(%a5,%d0.l*2)
	moveq #127,%d0
	and.l (%a0),%d0
	mvz.b (%a1,%d2.l),%d4
	cmp.l %d4,%d0
	jne .L2598
	move.l (%a0),%d0
	move.l %d1,%d4
	moveq #127,%d1
	and.l #1023,%d4
	and.l %d1,%d0
	move.l %d4,-(%sp)
	mulu.w #2531,%d0
	clr.l -(%sp)
	move.l %d0,%a0
	add.l #1092966669,%a0
	pea (%a0,%a4.l)
	move.l %d3,-(%sp)
	jsr core_store_set
	addq.l #1,ar+66
	lea (16,%sp),%sp
.L2598:
	moveq #127,%d4
	move.l -2147457096,%d0
	clr.l -(%sp)
	and.l %d4,%d0
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966669,%a0
	pea (%a0,%a4.l)
	move.l %d3,-(%sp)
	jsr core_store_get
	lea (12,%sp),%sp
	move.l %d0,%d4
	mvz.w (%a3),%d0
	cmp.l %d4,%d0
	jne .L2599
	mvz.w ar+60,%d0
	btst %d2,%d0
	jeq .L2600
.L2599:
	moveq #127,%d0
	and.l %d4,%d0
	move.w #17665,%a0
	move.b %d2,-36(%fp)
	pea 10.w
	move.l %a2,-(%sp)
	move.l %d5,-42(%fp)
	move.b %d0,-35(%fp)
	move.l %d4,%d0
	lsr.l #7,%d0
	move.w %a0,-38(%fp)
	move.l %d6,%a0
	move.b %d0,-34(%fp)
	moveq #-9,%d0
	move.b %d0,-33(%fp)
	jsr (%a0)
	addq.l #8,%sp
	tst.l %d0
	jeq .L2299
	move.w %d4,(%a3)
	move.l %d7,%d0
	lsl.l %d2,%d0
	addq.l #1,ar+62
	move.w ar+60,%d1
	not.l %d0
	and.l %d1,%d0
	move.w %d0,ar+60
.L2600:
	addq.l #1,%d2
	addq.l #2,%a3
	lea (152,%a4),%a4
	moveq #12,%d0
	cmp.l %d2,%d0
	jne .L2602
	jra .L2299
.L2619:
	clr.l %d0
	lea st+1022,%a3
	lea ov_col,%a0
.L2494:
	lea (%a3,%d0.l),%a1
	moveq #16,%d1
	move.b (%a1),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L2494
	moveq #1,%d2
	move.l %fp,%d3
	add.l #-42,%d3
	lea led_send4,%a4
	move.b %d2,ov_on
	clr.l %d2
.L2495:
	move.b (%a3,%d2.l),%d0
	move.l %d3,-(%sp)
	moveq #16,%d4
	move.l %d2,-(%sp)
	addq.l #1,%d2
	move.b %d0,-39(%fp)
	move.b %d0,-40(%fp)
	move.b %d0,-41(%fp)
	move.b %d0,-42(%fp)
	jsr (%a4)
	addq.l #8,%sp
	cmp.l %d2,%d4
	jne .L2495
	clr.b %d5
	move.l #1100088672,-(%sp)
	jsr 1073746414
	addq.l #1,st+1010
	addq.l #4,%sp
	move.b %d5,led_owed
	jra .L2491
.L2500:
	moveq #15,%d6
	cmp.l %d5,%d6
	jeq .L2499
.L2621:
	moveq #4,%d0
	jra .L2499
.L2620:
	clr.l %d2
	jra .L2496
.L2509:
	tst.l %d0
	jeq .L2512
.L2511:
	or.l %d2,%d7
.L2512:
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L2622
	addq.l #1,st+1018
	jra .L2510
.L2622:
	clr.l %d0
	lea ovp_col,%a0
.L2513:
	btst %d0,%d2
	jeq .L2514
	lea -42(%fp,%d0.l),%a1
	move.b (%a1),(%a0,%d0.l)
.L2514:
	addq.l #1,%d0
	mov3q.l #5,%d1
	cmp.l %d0,%d1
	jne .L2513
	move.b %d2,%d5
	move.b %d2,ovp_on
	clr.l %d6
	lea (-74,%fp),%a3
	lea led_send4,%a4
.L2517:
	btst %d6,%d7
	jeq .L2515
	move.b -42(%fp,%d6.l),%d0
	move.b %d0,-71(%fp)
	move.b %d0,-72(%fp)
	move.b %d0,-73(%fp)
	move.b %d0,-74(%fp)
	mov3q.l #4,%d0
	cmp.l %d6,%d0
	jeq .L2623
	move.l %d6,%d0
	add.l #64,%d0
.L2516:
	move.l %a3,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
.L2515:
	addq.l #1,%d6
	mov3q.l #5,%d1
	cmp.l %d6,%d1
	jne .L2517
	not.l %d2
	and.l %d4,%d2
	move.l %d2,-(%sp)
	jsr pg_stock
	move.l #1100088672,-(%sp)
	jsr 1073746414
	clr.l sq+476
	addq.l #8,%sp
	tst.l %d2
	jeq .L2510
	tst.l pg_again
	jeq .L2624
	move.b pg_back,%d0
.L2518:
	not.l %d5
	and.l %d3,%d5
	or.l %d0,%d5
	move.l st+8,%d0
	addq.l #4,%d0
	move.b %d5,pg_back
	tst.l %d0
	jeq .L2519
	move.l %d0,pg_again
	jra .L2510
.L2623:
	moveq #38,%d0
	jra .L2516
.L2624:
	clr.b %d0
	jra .L2518
.L2519:
	mov3q.l #1,pg_again
	jra .L2510
.L2521:
	mvz.b ovp_on,%d0
	mvz.b pg_back,%d1
	clr.b %d2
	not.l %d0
	and.l %d0,%d1
	move.l %d1,-(%sp)
	jsr pg_stock
	move.l #1100088672,-(%sp)
	jsr 1073746414
	clr.l pg_again
	move.b %d2,pg_back
	addq.l #8,%sp
	addq.l #1,pg_agains
	jra .L2520
.L2625:
	clr.l %d2
	jra .L2522
.L2626:
	moveq #111,%d3
	jra .L2523
.L2526:
	move.b %d3,ovt_col
	move.b %d2,%d4
	move.b %d2,ovt_on
	lea led_send4,%a0
	tst.l %d2
	jeq .L2527
	move.b %d3,-39(%fp)
	move.b %d3,-40(%fp)
	move.b %d3,-41(%fp)
	move.b %d3,-42(%fp)
	pea -42(%fp)
	pea 55.w
	jsr (%a0)
	addq.l #1,k44+12
.L2950:
	addq.l #4,%sp
	move.l #1100088672,(%sp)
	jsr 1073746414
	addq.l #4,%sp
	move.b %d4,k44+24
	move.b %d3,k44+25
	jra .L2525
.L2527:
	pea sht
	pea 55.w
	jsr (%a0)
	addq.l #1,k44+16
	jra .L2950
.L2530:
	tst.l st+4
	jne .L2529
	tst.b ov_on.l
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
	jra .L2531
.L2533:
	tst.l %d2
	jeq .L2534
	moveq #47,%d4
	moveq #60,%d5
	moveq #3,%d6
	move.l %fp,%d3
	add.l #-42,%d3
	move.l %d3,-(%sp)
	move.l #791621423,%d7
	pea 14.w
	lea led_send4,%a4
	move.l %d7,-42(%fp)
	move.b %d4,ovm_col
	move.b %d5,ovm_col+1
	move.b %d6,ovm_on
	jsr (%a4)
	move.l %d3,-(%sp)
	pea 15.w
	move.l #1010580540,%a0
	move.l %a0,-42(%fp)
	jsr (%a4)
	lea (16,%sp),%sp
.L2535:
	move.l #1100088672,-(%sp)
	jsr 1073746414
	move.l %d2,ms+212
	addq.l #4,%sp
	jra .L2532
.L2534:
	clr.b %d0
	move.b %d0,ovm_on
	tst.b ov_on.l
	jne .L2535
	pea sh+56
	pea 14.w
	lea led_send4,%a4
	jsr (%a4)
	pea sh+60
	pea 15.w
	jsr (%a4)
	move.b shs+3,%d0
	lea (16,%sp),%sp
	mvz.b %d0,%d1
	cmp.l #255,%d1
	jeq .L2535
	moveq #35,%d1
	pea -42(%fp)
	mov3q.l #2,-(%sp)
	move.b %d0,-41(%fp)
	move.b %d1,-42(%fp)
	jsr rui_uart_raw
	addq.l #8,%sp
	jra .L2535
.L2542:
	moveq #16,%d7
	or.l %d7,st+280
	jra .L2541
.L2548:
	move.b %d4,%d3
	move.l #-2147457096,%a3
	moveq #127,%d0
	and.l (%a3),%d0
	ext.w %d3
	mulu.w #2531,%d0
	move.w %d3,%d6
	move.l %d0,%a0
	mulu.w #152,%d6
	add.l %d6,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	move.l %d0,-(%sp)
	move.l %d5,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L2547
	moveq #127,%d0
	and.l (%a3),%d0
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d6,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	moveq #46,%d6
	cmp.l %d0,%d6
	jeq .L2547
	tst.b 60(%a2,%d5.l)
	jeq .L2550
	move.l st+8,%d0
	moveq #20,%d7
	sub.l (%a2,%d5.l*4),%d0
	cmp.l %d0,%d7
	jcc .L2551
.L2550:
	moveq #1,%d2
	jra .L2549
.L2551:
	lea 48(%a2,%d5.l),%a0
	move.b (%a0),77(%a2)
	jsr 1075312702
	move.l %d0,-(%sp)
	jsr 1074458688
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	jsr 1074442802
	lea (12,%sp),%sp
	move.l %d0,%a3
	move.l 44(%a3),%a4
	tst.l %a4
	jeq .L2547
	move.l (%a4),%a0
	move.l %a4,-(%sp)
	move.l 40(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l 32(%a4),%d1
	move.l %d0,-84(%fp)
	tst.l %d1
	jeq .L2552
	move.l %d1,%d5
	move.l %d1,%a0
	add.l #4752,%d5
	clr.l %d0
.L2556:
	mvz.b (%a0),%d6
	cmp.l #255,%d6
	jeq .L2554
	mvz.b 1(%a0),%d6
	cmp.l #255,%d6
	jeq .L2554
	addq.l #1,%d0
.L2554:
	lea (66,%a0),%a0
	cmp.l %d5,%a0
	jne .L2556
	move.w %d3,%d6
	move.l -84(%fp),%a4
	move.l #1075599904,%a1
	mulu.w #5674,%d6
	add.l %d6,%a4
	mvz.b %d4,%d6
	move.l %d6,-88(%fp)
.L2561:
	mvz.b 3(%a1),%d7
	move.l %d1,%a0
.L2559:
	mvz.b (%a0),%d6
	cmp.l %d6,%d7
	jne .L2557
	mvz.b 1(%a0),%d6
	cmp.l -88(%fp),%d6
	jeq .L2558
.L2557:
	lea (66,%a0),%a0
	cmp.l %d5,%a0
	jne .L2559
	tst.b 5653(%a4)
	jne .L2603
	mov3q.l #1,%a0
	jra .L2604
.L2603:
	mov3q.l #2,%a0
.L2604:
	add.l %a0,%d0
	moveq #71,%d7
	cmp.l %d0,%d7
	jlt .L2627
.L2558:
	addq.l #4,%a1
	addq.l #1,%a4
	cmp.l #1075599920,%a1
	jne .L2561
.L2552:
	mvz.b -41(%fp),%d0
	mulu.w #5674,%d3
	move.l %d0,-(%sp)
	mvz.b pc+77,%d0
	move.l %d0,-(%sp)
	move.l %a3,-(%sp)
	jsr 1074530058
	add.l -84(%fp),%d3
	lea (12,%sp),%sp
	move.l %d3,%a0
	moveq #21,%d3
	lea (5632,%a0),%a0
	move.l %a0,-80(%fp)
.L2562:
	move.l -80(%fp),%a1
	tst.b (%a1,%d3.l)
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	move.l %d0,-(%sp)
	mvz.b -61(%fp,%d3.l),%d0
	lsl.l #8,%d0
	move.l %d0,-(%sp)
	mvz.b pc+77,%d0
	move.l %d3,-(%sp)
	addq.l #1,%d3
	move.l %d0,-(%sp)
	move.l %a3,-(%sp)
	jsr 1074529568
	lea (20,%sp),%sp
	moveq #25,%d0
	cmp.l %d3,%d0
	jne .L2562
	jra .L2549
.L2627:
	moveq #2,%d2
	jra .L2549
.L2566:
	mov3q.l #1,%d2
	cmp.l %d1,%d2
	jge .L2569
	moveq #1,%d3
	move.b %d3,mr+13
.L2570:
	move.l %a3,-(%sp)
	pea 12.w
	clr.l -(%sp)
	jsr mr_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2299
	sub.l %a0,%a0
.L2573:
	lea (%a3,%a0.l),%a1
	moveq #12,%d0
	move.b (%a1),(%a4,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L2573
	move.w mr+16,%d0
	clr.b %d1
	addq.l #1,%d0
	move.b %d1,mr+13
	move.w %d0,mr+16
.L2951:
	jsr kit_tick
	jra .L2568
.L2569:
	clr.l %d2
	tst.b mr+13.l
	jne .L2570
.L2571:
	mvz.b (%a4,%d2.l),%d0
	mvz.b (%a3)+,%d1
	cmp.l %d1,%d0
	jeq .L2574
	move.l %a2,-(%sp)
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr mr_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2299
	lea (-1,%a3),%a0
	move.b (%a0),(%a4,%d2.l)
	move.w mr+14,%d0
	addq.l #1,%d0
	move.w %d0,mr+14
.L2574:
	addq.l #1,%d2
	moveq #12,%d0
	cmp.l %d2,%d0
	jne .L2571
	jra .L2951
.L2629:
	sub.l %a5,%a5
	moveq #15,%d2
.L2588:
	move.l sv+116,%d0
	not.l %d0
	add.l %d0,%d0
	subx.l %d0,%d0
	neg.l %d0
	move.b sv+1,%d1
	move.w #10753,%d4
	move.w %a5,%d5
	move.l #-260222380,%d3
	move.l %d3,-42(%fp)
	lea (-33,%fp),%a0
	lsl.l #6,%d0
	move.w %d4,-38(%fp)
	move.b %d5,-35(%fp)
	or.l %d1,%d0
	move.b %d0,-36(%fp)
	move.l %d2,%d0
	addq.l #1,%d0
	move.l %d0,%d1
	sub.l %a5,%d1
	move.b %d1,-34(%fp)
	move.l %a5,%d1
.L2589:
	cmp.l %d2,%d1
	jle .L2590
	cmp.l %a5,%d0
	sge %d0
	move.l %d0,%d1
	neg.l %d1
	tst.b %d1
	jeq .L2591
	move.l %d2,%d1
	sub.l %a5,%d1
	add.l %d1,%d1
	add.l #11,%d1
.L2592:
	moveq #-9,%d7
	neg.l %d0
	move.b %d7,-42(%fp,%d1.l)
	tst.b %d0
	jeq .L2593
	move.l %d2,%d0
	addq.l #6,%d0
	sub.l %a5,%d0
	add.l %d0,%d0
.L2594:
	move.l %d0,-(%sp)
	move.l %a2,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2577
	lea sv+24,%a0
.L2595:
	cmp.l %d2,%a5
	jle .L2596
	clr.b %d0
	addq.l #1,sv+68
	move.b %d0,sv+7
	move.l sv+116,%d0
	tst.l %d0
	jlt .L2597
	addq.l #1,sv+124
.L2597:
	move.l %d0,sv+120
	jra .L2577
.L2590:
	move.w (%a3,%d1.l*2),%d3
	moveq #127,%d6
	addq.l #1,%d1
	addq.l #2,%a0
	move.l %d3,%d4
	lsr.l #7,%d4
	and.l %d6,%d3
	move.b %d4,-2(%a0)
	move.b %d3,-1(%a0)
	jra .L2589
.L2591:
	moveq #9,%d1
	jra .L2592
.L2593:
	moveq #10,%d0
	jra .L2594
.L2596:
	lea (%a3,%a5.l*2),%a1
	move.w (%a1),(%a0,%a5.l*2)
	addq.l #1,%a5
	jra .L2595
.L2350:
	tst.b %d0
	jeq .L2351
.L2605:
	tst.b sv+8.l
	jeq .L2352
	move.l (%a0),%d0
	move.l ls,%d2
	eor.l %d2,%d0
	and.l #16776960,%d0
	or.l st+4,%d0
	jeq .L2348
.L2352:
	tst.l %d1
	jne .L2351
.L2353:
	mov3q.l #5,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L2348:
	move.l ls_in_gen,%d6
	cmp.l ls+52.l,%d6
	jeq .L2354
	move.l ls_in_v,%d0
	lea ls_in_gen,%a1
	move.l ls+40,%a0
	move.l (%a1),ls+52
	tst.b ls.l
	jeq .L2354
	move.l %d0,%d1
	lsr.l #8,%d1
	mvz.b ls+1,%d2
	cmp.l %d1,%d2
	jne .L2354
	mov3q.l #1,%d1
	and.l %d1,%d0
	tst.l %a0
	jeq .L2355
	tst.l %d0
	jne .L2355
	clr.l st+124
.L2355:
	move.l %d0,ls+40
	mov3q.l #1,ls+44
.L2354:
	tst.l ls+40
	jeq .L2356
	tst.l ls+44
	jne .L2356
	move.l st+8,%d0
	moveq #20,%d2
	sub.l ls+48,%d0
	cmp.l %d0,%d2
	jcc .L2356
	clr.l ls+40
	addq.l #1,ls+60
	clr.l st+124
.L2356:
	move.l u46+8,%d0
	tst.l %d0
	jeq .L2357
	tst.b ls.l
	jne .L2358
	tst.l st+4
	jne .L2358
	move.l st+8,%d1
	moveq #20,%d3
	sub.l %d0,%d1
	cmp.l %d1,%d3
	jcs .L2358
	move.l #1093765506,%a0
	moveq #11,%d4
	mvz.b (%a0),%d0
	cmp.l %d0,%d4
	jcs .L2358
	move.l -2147457096,%d0
	moveq #127,%d5
	mvz.b (%a0),%d1
	and.l %d5,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d1
	move.l u46+12,%d0
	cmp.l %d1,%d0
	jne .L2358
	tst.l ms
	jeq .L2359
	tst.l ms+16
	jeq .L2359
.L2358:
	clr.l u46+8
.L2357:
	move.l pm,%d0
	tst.l %d0
	jeq .L2360
	move.l %d0,%d2
	add.l #31,%d2
	clr.l pm
	tst.b ls.l
	jeq .L2361
	mov3q.l #4,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L2361:
	mvz.b %d2,%d2
	clr.l st+1038
	tst.l st+4
	jeq .L2362
	move.l %d2,-(%sp)
	jsr (report_mode.constprop.0)
	addq.l #4,%sp
	addq.l #1,pm+16
.L2360:
	move.l lp+4,%a3
	jsr lp_ok
	move.l lp+8,%a4
	move.b 1093765506,%d2
	move.l %d0,%d4
	tst.l %a4
	jeq .L2363
	cmp.l %a3,%a4
	jeq .L2364
	move.l %a4,-(%sp)
	jsr lp_is_view
	addq.l #4,%sp
	tst.l %d0
	jeq .L2365
	move.l %a4,-(%sp)
	jsr lp_pid
	addq.l #4,%sp
	mov3q.l #2,%d6
	add.l #-15,%d0
	cmp.l %d0,%d6
	jcs .L2365
	clr.l 140(%a4)
	addq.l #1,lp+32
.L2365:
	clr.l lp+8
.L2363:
	tst.l %a3
	jeq .L2366
.L2364:
	move.l %a3,-(%sp)
	lea lp_pid,%a4
	jsr (%a4)
	addq.l #4,%sp
	tst.b lp+44.l
	jeq .L2945
	move.l %d0,%d1
	add.l #-15,%d1
	lsr.l #1,%d1
	jne .L2368
	move.l (%a3),%a0
	clr.l -(%sp)
	move.l %a3,-(%sp)
	move.l 96(%a0),%a0
	jsr (%a0)
	moveq #1,%d0
	addq.l #1,lp+32
	move.b %d0,32(%a2)
	move.l %a3,-(%sp)
	jsr (%a4)
	lea (12,%sp),%sp
.L2368:
	tst.b lp+44.l
	jne .L2370
.L2945:
	moveq #15,%d1
	cmp.l %d0,%d1
	jeq .L2609
	moveq #16,%d3
	cmp.l %d0,%d3
	jne .L2370
	mov3q.l #2,%d3
.L2371:
	move.b lp,%d0
	tst.l %d4
	jeq .L2372
	tst.b %d0
	jeq .L2373
	tst.l st+4
	jeq .L2374
.L2373:
	move.l %a3,%d0
.L2375:
	lea (140,%a3),%a0
	move.l (%a0),lp+12
	move.l %a3,-(%sp)
	move.l %d0,lp+8
	jsr (%a4)
	addq.l #4,%sp
	move.l %d0,lp+16
.L2377:
	clr.b %d0
	move.l st+4,%d1
	move.b %d0,lp+44
	tst.l %d1
	jne .L2378
	move.b %d0,lp
.L2378:
	move.b %d3,lp+3
	tst.l %d3
	jeq .L2379
	subq.l #1,%d3
	tst.l %d3
	jne .L2611
	moveq #48,%d0
.L2380:
	mvz.b %d2,%d3
	moveq #12,%d5
	cmp.l %d3,%d5
	jcc .L2381
	moveq #12,%d2
.L2381:
	add.l %d0,%d2
	mvz.b %d2,%d0
	tst.l %d1
	jne .L2382
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr enter
	lea (12,%sp),%sp
	tst.l st+4
	jeq .L2383
	moveq #1,%d6
	move.b %d2,lp+1
	addq.l #1,lp+20
	move.b %d6,lp
.L2383:
	move.l lp+4,%d3
	jsr lf2p_flush
	lea lf2p,%a3
	move.l st+968,%d1
	cmp.l lf2p+16.l,%d1
	jne .L2385
	move.l lf2p+20,%d2
	cmp.l pmo+72.l,%d2
	jeq .L2386
.L2385:
	clr.b %d2
	lea pmo+72,%a0
	sub.l %a1,%a1
	move.l (%a0),lf2p+20
	move.l lf2p+12,%a0
	move.l %d1,lf2p+16
	lea lf2p+52,%a4
.L2389:
	mvz.w (%a4),%d0
	clr.w (%a4)+
.L2387:
	tst.l %d0
	jne .L2388
	addq.l #1,%a1
	cmp.l #128,%a1
	jne .L2389
	tst.b %d2
	jeq .L2386
	move.l %a0,lf2p+12
.L2386:
	tst.l st
	jeq .L2390
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L2390
	tst.l st+960
	jeq .L2390
	tst.l %d1
	jeq .L2390
	move.l rui_quiet,%a0
	tst.l %a0
	jne .L2390
	move.b st+992,%d0
	move.b lf2p+35,%d1
	or.l %d1,%d0
	tst.b %d0
	jne .L2390
	lea lf2p+52,%a1
	clr.l %d2
.L2393:
	move.w (%a1),%d0
	jeq .L2391
	mvz.w %d0,%d0
	clr.l %d4
.L2392:
	btst %d4,%d0
	jeq .L2394
	move.l lf2+4,%d6
	move.w %d2,%d0
	move.w #11521,%d5
	moveq #23,%d7
	move.b %d2,-35(%fp)
	move.b %d4,-34(%fp)
	move.l %d2,%a4
	move.l #-260222380,%d1
	lea (80,%a4),%a4
	move.l %d1,-42(%fp)
	lea (-33,%fp),%a1
	move.l %a4,-88(%fp)
	mulu.w #13,%d0
	move.w %d5,-38(%fp)
	mov3q.l #1,%d5
	lsl.l %d4,%d5
	move.b %d7,-36(%fp)
	add.l %d4,%d0
	lsl.l #4,%d0
	move.l %d5,-84(%fp)
	add.l #lf2+416,%d0
.L2398:
	move.l %d0,%d5
	mov3q.l #3,%d1
	addq.l #2,%d0
	cmp.l %a0,%d1
	jeq .L2395
.L2397:
	move.l %d5,%a4
	mvz.w (%a4),%d1
	lsr.l #1,%d1
.L2396:
	move.l %d1,%d5
	lsr.l #7,%d5
	moveq #127,%d7
	addq.l #1,%a0
	addq.l #2,%a1
	and.l %d5,%d7
	moveq #127,%d5
	and.l %d5,%d1
	move.b %d7,-2(%a1)
	moveq #8,%d7
	move.b %d1,-1(%a1)
	cmp.l %a0,%d7
	jne .L2398
	moveq #-9,%d0
	move.b %d0,-17(%fp)
	btst #0,%d6
	jne .L2399
	cmp.l lf2+4.l,%d6
	jeq .L2400
.L2399:
	addq.l #1,lf2p+308
	jra .L2390
.L2349:
	tst.b %d0
	jne .L2605
	jra .L2353
	.size	tick_body, .-tick_body
	.align	2
	.globl	ms_pad
	.type	ms_pad, @function
ms_pad:
	lea (-20,%sp),%sp
	movem.l #124,(%sp)
	move.l ms+16,%d6
	move.l 28(%sp),%d5
	lea ms,%a0
	addq.l #1,ms+260
	tst.l %d6
	jne .L2953
.L2955:
	clr.l %d2
.L2952:
	move.l %d2,%d0
	movem.l (%sp),#124
	lea (20,%sp),%sp
	rts
.L2953:
	tst.l (%a0)
	jeq .L2955
	moveq #27,%d0
	cmp.l %d5,%d0
	jcc .L2956
	move.l %d5,%d0
	add.l #-39,%d0
	cmp.l #429,%d0
	jhi .L2957
.L2956:
	moveq #52,%d0
	moveq #40,%d1
	muls.l %d5,%d0
	move.l %d0,%a0
	add.l #1075575068,%a0
	move.l (%a0),%d4
	move.l %d4,%d0
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcs .L2957
	mov3q.l #5,-(%sp)
	move.l %d4,-(%sp)
	move.l 40(%sp),-(%sp)
	jsr pmo_word_ok
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jne .L2958
.L2957:
	pea .LC7
	addq.l #1,ms+248
	jsr ms_say
	addq.l #4,%sp
	mov3q.l #1,%d2
	jra .L2952
.L2958:
	tst.b 43(%sp)
	sne %d3
	mvs.b %d3,%d3
	neg.l %d3
	tst.l ms+60
	jeq .L2959
	move.l 32(%sp),%a0
	cmp.l ms+68.l,%a0
	jne .L2960
	cmp.l ms+72.l,%d4
	jne .L2960
	cmp.l ms+76.l,%d3
	jne .L2960
	cmp.l ms+64.l,%d6
	jeq .L2961
.L2960:
	jsr ms_acc_out
	jsr ms_acc_drop
	clr.l ms+60
.L2959:
	move.l 24(%sp),%a1
	move.l (%a1),%a0
	mov3q.l #-1,-(%sp)
	move.l %a1,-(%sp)
	move.l 160(%a0),%a0
	jsr (%a0)
	move.l %d0,%a0
	move.l (%a0),%a1
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	move.l 40(%a1),%a0
	jsr (%a0)
	lea (16,%sp),%sp
	move.l %d0,ms+264
	move.l %d0,%d1
	asr.l #1,%d0
	cmp.l #32767,%d1
	jle .L2962
	mvz.w #16383,%d0
.L2963:
	lea ms+16,%a0
	move.l 32(%sp),%d1
	move.l %d0,ms+80
	mov3q.l #1,ms+60
	move.l %d1,ms+68
	move.l %d4,ms+72
	move.l %d3,ms+76
	clr.l ms+84
	move.l (%a0),ms+64
.L2961:
	move.l 36(%sp),%d0
	add.l %d0,ms+84
	jra .L2952
.L2962:
	tst.l %d0
	jge .L2963
	clr.l %d0
	jra .L2963
	.size	ms_pad, .-ms_pad
	.align	2
	.globl	ms_knob
	.type	ms_knob, @function
ms_knob:
	link.w %fp,#-12
	move.l 12(%fp),%a0
	mov3q.l #7,%d0
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%a0),%d2
	mvz.b %d2,%d2
	move.l 16(%fp),%d1
	add.l #-112,%d2
	cmp.l %d2,%d0
	jcs .L2968
	mov3q.l #1,%d3
	and.l 16(%a0),%d3
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	move.l ms+272,%d2
	lea ms,%a1
	tst.l %d3
	jne .L2969
	move.l %d0,%d1
	and.l %d2,%d1
	tst.l %d1
	jeq .L2968
	not.l %d0
	and.l %d2,%d0
	move.l %d0,ms+272
.L2970:
	mov3q.l #1,-12(%fp)
	jra .L2967
.L2969:
	tst.l (%a1)
	jeq .L2971
	tst.l ms+16
	jne .L2972
.L2971:
	not.l %d0
	and.l %d2,%d0
	move.l %d0,ms+272
.L2968:
	clr.l -12(%fp)
.L2967:
	move.l -12(%fp),%d0
	move.l -20(%fp),%d2
	move.l -16(%fp),%d3
	unlk %fp
	rts
.L2972:
	move.l %d0,%d3
	and.l %d2,%d3
	tst.l %d3
	jne .L2970
	or.l %d2,%d0
	move.l %d0,ms+272
	moveq #27,%d0
	cmp.l %d1,%d0
	jcc .L2975
	move.l %d1,%d0
	add.l #-39,%d0
	cmp.l #429,%d0
	jhi .L2979
.L2975:
	moveq #52,%d0
	muls.l %d0,%d1
	move.l %d1,%a0
	add.l #1075575068,%a0
	move.l (%a0),%d2
.L2976:
	move.l 8(%fp),%a0
	move.l 116(%a0),-(%sp)
	jsr 1074489554
	addq.l #4,%sp
	moveq #40,%d1
	move.l %d0,%d3
	move.l %d2,%d0
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcs .L2977
	mov3q.l #5,-(%sp)
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	jsr pmo_word_ok
	lea (12,%sp),%sp
	move.l %d0,-12(%fp)
	tst.l %d0
	jne .L2978
.L2977:
	pea .LC7
	addq.l #1,ms+248
	jsr ms_say
	addq.l #4,%sp
	jra .L2970
.L2979:
	mov3q.l #-1,%d2
	jra .L2976
.L2978:
	jsr ms_acc_out
	jsr ms_acc_drop
	moveq #20,%d0
	pea -8(%fp)
	move.b %d3,-6(%fp)
	move.b %d2,-5(%fp)
	clr.l ms+60
	clr.l -4(%fp)
	move.b %d0,-8(%fp)
	move.l ms+16,%d0
	subq.l #1,%d0
	move.b %d0,-7(%fp)
	jsr ms_push
	addq.l #1,ms+268
	addq.l #4,%sp
	jra .L2967
	.size	ms_knob, .-ms_knob
	.align	2
	.globl	pmf_chk
	.type	pmf_chk, @function
pmf_chk:
	lea (-36,%sp),%sp
	movem.l #7420,(%sp)
	move.l pmo+64,%d2
	moveq #127,%d4
	move.l pmo+68,%a0
	move.l pmo+72,%d1
	move.l pmo+76,%d0
	and.l -2147457096,%d4
	mvz.b pmf+3,%d3
	cmp.l %d4,%d3
	jne .L2987
	add.l %a0,%d2
	add.l %d1,%d2
	add.l %d0,%d2
	move.l pmo+80,%d3
	move.l pmf+4,%d0
	sub.l %d3,%d0
	cmp.l %d0,%d2
	jeq .L2988
.L2987:
	jsr (pmf_fall.isra.0)
	clr.l %d0
.L2986:
	movem.l (%sp),#7420
	lea (36,%sp),%sp
	rts
.L2988:
	move.l pmo+56,%d4
	moveq #64,%d1
	move.l %d4,%d0
	sub.l %d3,%d0
	cmp.l %d0,%d1
	jcs .L2987
	lea pmo,%a4
	lea pmf_new,%a2
	lea pmo_rcp,%a3
.L2990:
	cmp.l %d3,%d4
	jne .L2999
	move.l pmo+60,%d0
	add.l %d2,%d3
	move.l 1100784300,%d1
	move.l %d3,pmf+4
	cmp.l pmo+84.l,%d0
	jne .L3000
	move.l %d1,%d0
	add.l #2147483647,%d0
.L3001:
	move.l %d0,pmf+12
	lea pmf+16,%a0
.L3002:
	tst.w (%a0)
	jne .L3006
	lea pmf+3,%a0
	mov3q.l #1,%d0
	move.b (%a0),pmf+1
	jra .L2986
.L2999:
	move.l %d3,%d1
	mvz.b %d1,%d1
	mvz.b pmf+3,%d0
	move.l %d1,%d5
	lsl.l #3,%d5
	move.l %d5,%a1
	lea (%a4,%d5.l),%a0
	mvz.b 1423(%a0),%d5
	cmp.l %d5,%d0
	jeq .L2991
	addq.l #1,pmo+8
.L2992:
	addq.l #1,%d3
	move.l %d3,pmo+80
	jra .L2990
.L2991:
	mvz.b 1418(%a0),%d0
	subq.l #4,%d0
	tst.l %d0
	jne .L2987
	add.l #177,%d1
	move.l %d1,%d6
	moveq #63,%d0
	lsl.l #3,%d6
	moveq #32,%d7
	move.b 1(%a4,%d6.l),%d5
	and.l %d0,%d5
	move.l %d5,%d0
	add.l #-9,%d0
	cmp.l %d0,%d7
	jcs .L2987
	mvz.b (%a4,%d6.l),%d6
	mvz.w 1420(%a0),%d0
	move.l %d5,%a0
	moveq #18,%d7
	mulu.w #42,%d6
	lsl.l %d7,%d0
	lea 26(%a0,%d6.l),%a0
	asr.l %d7,%d0
	move.l %a0,%d5
	add.l %d5,%d5
	lea pmf+16,%a0
.L2993:
	move.w (%a0),%d6
	jeq .L2994
	mvz.w %d6,%d6
	cmp.l %d6,%d5
	jne .L2995
	moveq #10,%d1
	add.l #pmo+1419,%a1
	lsl.l %d1,%d0
	addq.l #1,pmo+28
	addq.l #1,pmf+300
	move.l %d0,12(%a0)
	move.b (%a1),%d1
	jne .L2998
	clr.b %d5
	move.l %d0,4(%a0)
	move.b %d5,2(%a0)
	jra .L2992
.L2995:
	lea (16,%a0),%a0
	jra .L2993
.L2994:
	tst.l %d0
	jeq .L2997
	lsl.l #3,%d1
	move.l %d0,-(%sp)
	move.l %d5,-(%sp)
	add.l #pmo,%d1
	move.l %d1,-(%sp)
	jsr (%a2)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2987
.L2997:
	addq.l #1,pmo+28
	jra .L2992
.L2998:
	moveq #127,%d5
	moveq #9,%d7
	and.l %d1,%d5
	sub.l 4(%a0),%d0
	move.b %d1,2(%a0)
	asr.l %d7,%d0
	mvz.w (%a3,%d5.l*2),%d5
	muls.l %d5,%d0
	asr.l #6,%d0
	move.l %d0,8(%a0)
	jra .L2992
.L3000:
	sub.l %d0,%d1
	cmp.l #375,%d1
	jhi .L2987
	add.l #375,%d0
	jra .L3001
.L3006:
	move.b 2(%a0),%d0
	mvz.b %d0,%d1
	lsr.l #1,%d1
	jne .L3003
	tst.b %d0
	jeq .L3004
	tst.l 12(%a0)
	jeq .L3005
.L3003:
	lea (16,%a0),%a0
	jra .L3002
.L3004:
	tst.l 4(%a0)
	jne .L3003
.L3005:
	movem.l (%sp),#7420
	lea (36,%sp),%sp
	jra pmf_free
	.size	pmf_chk, .-pmf_chk
	.align	2
	.globl	pmo_pre
	.type	pmo_pre, @function
pmo_pre:
	move.l -66650100,%d1
	moveq #127,%d0
	and.l -2147457096,%d0
	lea (-84,%sp),%sp
	movem.l #31996,(%sp)
	clr.l pmo+116
	move.l #1100784300,%a0
	addq.l #1,pmo+24
	move.l (%a0),pmo+112
	lea pmo+64,%a4
	move.l %d1,60(%sp)
	lea pmo,%a2
	move.l (%a4),pmo+11636
	cmp.l pmo+100.l,%d0
	jne .L3015
	move.l pmo+96,%a5
	cmp.l pmo+76.l,%a5
	jeq .L3016
.L3015:
	lea pmo+76,%a6
	move.l %d0,pmo+100
	move.l (%a6),pmo+96
	tst.l pmo
	jeq .L3016
	lea pmo+584,%a0
	clr.l %d0
.L3017:
	clr.l (%a0)+
	addq.l #1,%d0
	cmp.l #208,%d0
	jne .L3017
	lea pmo+3464,%a0
	clr.l %d0
.L3018:
	clr.b (%a0)
	addq.l #1,%d0
	lea (44,%a0),%a0
	cmp.l #128,%d0
	jne .L3018
	clr.l %d0
.L3019:
	move.l %d0,%d1
	add.l #36,%d1
	clr.l (%a2,%d1.l*4)
	moveq #13,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L3019
	clr.l pmo
	clr.l pmo+104
	clr.l pmo+9096
	clr.l pmo+300
	clr.l pmo+10096
	addq.l #1,pmo+32
.L3016:
	move.l pmo+56,%d7
	move.l pmo+88,%d2
	cmp.l pmo+68.l,%d2
	jne .L3020
	move.l pmo+92,%d3
	cmp.l pmo+72.l,%d3
	jeq .L3098
.L3020:
	move.l %d7,%d0
	mov3q.l #1,%d5
	add.l pmo+9228,%d0
	lea pmo+68,%a0
	move.l (%a0),pmo+88
	lea pmo+72,%a4
	sub.l pmo+80,%d0
	move.l (%a4),pmo+92
	pea 32.w
	pea 8191.w
	move.l %d0,pmo+9228
	move.l %d7,pmo+80
	jsr pmo_fade
	addq.l #8,%sp
.L3021:
	moveq #65,%d6
	sub.l %a3,%a3
	clr.l %d4
	lea pmo_get,%a4
	lea pmo_mix,%a6
.L3022:
	move.l pmo+80,%d3
	cmp.l %d3,%d7
	jeq .L3042
	subq.l #1,%d6
	tst.l %d6
	jne .L3043
.L3042:
	tst.l %d4
	jeq .L3044
.L3026:
	move.l %a3,-(%sp)
	move.l %d4,-(%sp)
	jsr pmo_fade
	addq.l #8,%sp
	mov3q.l #1,%d5
.L3044:
	move.l pmo+10092,%d0
	tst.l %d0
	jeq .L3045
	subq.l #1,%d0
	move.l %d0,pmo+10092
	tst.l %d0
	jeq .L3046
	move.l pmo+10084,%d0
	add.l %d0,pmo+10080
.L3045:
	tst.l pmo
	jne .L3047
.L3088:
	move.l 60(%sp),-(%sp)
	jsr pmo_time
	addq.l #4,%sp
	movem.l (%sp),#31996
	lea (84,%sp),%sp
	rts
.L3098:
	clr.l %d5
	jra .L3021
.L3043:
	mvz.b %d3,%d3
	move.l %d3,%d2
	lsl.l #3,%d2
	lea (%a2,%d2.l),%a0
	mvz.b 1423(%a0),%d0
	cmp.l pmo+100.l,%d0
	jeq .L3023
	addq.l #1,pmo+8
.L3029:
	move.l %d4,%d0
.L3024:
	addq.l #1,pmo+80
	move.l %d0,%d4
	jra .L3022
.L3023:
	mvz.b 1418(%a0),%d0
	mov3q.l #6,%d1
	move.l %d0,%a1
	cmp.l %d0,%d1
	jne .L3025
	mvz.w 1420(%a0),%d0
	mvz.b 1419(%a0),%d2
	addq.l #1,pmo+28
	or.l %d4,%d0
	move.l %d2,%a3
	jra .L3024
.L3025:
	tst.l %d4
	jne .L3026
	add.l #177,%d3
	move.l %d3,%d1
	lsl.l #3,%d1
	move.l %d3,56(%sp)
	addq.l #1,pmo+28
	move.b 1(%a2,%d1.l),%d3
	mvz.b (%a2,%d1.l),%d0
	moveq #63,%d1
	and.l %d3,%d1
	mov3q.l #4,%d3
	move.l %d1,%a5
	cmp.l %a1,%d3
	jne .L3027
	mvz.w 1420(%a0),%d3
	moveq #18,%d1
	lsl.l %d1,%d3
	move.l %d3,%a0
	asr.l %d1,%d3
	tst.l %a0
	jne .L3028
	move.l %d0,%d1
	lsl.l #6,%d1
	move.l %d1,%a0
	add.l %a2,%a0
	add.l %a5,%a0
	tst.b 584(%a0)
	jeq .L3029
.L3028:
	move.l %a5,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
	tst.l %d0
	jne .L3030
	addq.l #1,pmo+16
	mov3q.l #4,pmo+120
	jra .L3029
.L3030:
	move.l %d2,%a0
	moveq #10,%d2
	lsl.l %d2,%d3
	add.l #pmo+1419,%a0
	mvz.b (%a0),%d1
	move.l %d1,-(%sp)
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr pmo_off
.L3188:
	lea (12,%sp),%sp
	jra .L3029
.L3027:
	moveq #10,%d3
	cmp.l %a1,%d3
	jne .L3031
	move.w 1420(%a0),%d1
	moveq #9,%d0
	mvz.w #16383,%d3
	and.l #16383,%d1
	lsl.l %d0,%d1
	move.l %d1,%d0
	add.l #8191,%d0
	divu.l %d3,%d0
	add.l %d1,%d0
	move.b 1419(%a0),%d1
	move.l %d0,pmo+10088
	tst.b %d1
	jne .L3032
	move.l %d0,pmo+10080
	clr.l pmo+10092
	jra .L3029
.L3032:
	sub.l pmo+10080,%d0
	moveq #9,%d2
	lea pmo_rcp,%a0
	asr.l %d2,%d0
	moveq #127,%d2
	and.l %d1,%d2
	mvz.b %d1,%d1
	move.l %d1,pmo+10092
	mvz.w (%a0,%d2.l*2),%d2
	muls.l %d2,%d0
	asr.l #6,%d0
	move.l %d0,pmo+10084
	jra .L3029
.L3031:
	moveq #9,%d3
	cmp.l %a1,%d3
	jne .L3033
	mvz.w 1420(%a0),%d3
	moveq #14,%d1
	lsr.l %d1,%d3
	jne .L3034
	lsl.l #6,%d0
	lea (%a2,%d0.l),%a0
	add.l %a5,%a0
	mvz.b 584(%a0),%d0
	tst.l %d0
	jeq .L3024
	move.l %d0,%d1
	moveq #12,%d0
	subq.l #1,%d1
	muls.l %d1,%d0
	move.l %d0,%a0
	add.l #pmo+10108,%a0
	move.l (%a0),%d0
	tst.l %d0
	jeq .L3024
	mulu.w #44,%d1
	pea 8.w
	add.l #pmo+3464,%d1
	move.l %d1,-(%sp)
	jsr (pmo_mph_end.constprop.0)
	addq.l #8,%sp
	jra .L3029
.L3034:
	move.l %a5,-(%sp)
	move.l %d0,-(%sp)
	jsr pmo_get
	addq.l #8,%sp
	tst.l %d0
	jne .L3035
	moveq #9,%d2
	addq.l #1,pmo+16
	move.l %d2,pmo+120
	jra .L3029
.L3035:
	mvz.w %d3,%d3
	sub.l #pmo+3464,%d0
	asr.l #2,%d0
	move.l #-1171354716,%d1
	move.l %d3,%a5
	move.l #-1171354717,%d3
	muls.l %d0,%d3
	muls.l %d1,%d0
	move.l %d3,%a1
	move.l %d0,%a0
	add.l #pmo+10108,%a0
	move.l (%a0),%d0
	tst.l %d0
	jne .L3036
	mvz.w #2048,%d0
	addq.l #1,pmo+10096
.L3036:
	move.l %a1,%d1
	moveq #12,%d3
	muls.l %d3,%d1
	lea (%a2,%d2.l),%a1
	moveq #-4,%d3
	and.l %d3,%d0
	lea (%a2,%d1.l),%a0
	move.w 1420(%a1),%d1
	move.l %d1,%d2
	and.l #16383,%d2
	mvz.b 1419(%a1),%d1
	lsl.l #7,%d1
	move.l %d2,10100(%a0)
	mvz.b 1422(%a1),%d2
	or.l %d2,%d1
	move.l %d1,10104(%a0)
	move.l %a5,%d1
	or.l %d0,%d1
	move.l %d1,10108(%a0)
	jra .L3029
.L3033:
	move.b 1422(%a0),%d3
	mvz.b %d3,%d1
	move.w %d3,%a1
	moveq #126,%d3
	move.l %d1,%a0
	cmp.l %d1,%d3
	jcs .L3099
	move.w %a1,%d1
	tst.b %d1
	jeq .L3038
	move.l %a0,%d3
	move.l #66052,%d1
	muls.l %d1,%d3
	move.l %d3,%a0
.L3037:
	move.l %a5,-(%sp)
	move.l %d0,-(%sp)
	move.l %a0,60(%sp)
	jsr (%a4)
	addq.l #8,%sp
	move.l %d0,%a1
	move.l 52(%sp),%a0
	tst.l %d0
	jne .L3039
	addq.l #1,pmo+16
	mov3q.l #5,pmo+120
	jra .L3029
.L3038:
	move.l %d0,%d3
	lsl.l #6,%d3
	move.l %d3,%a0
	add.l %a2,%a0
	add.l %a5,%a0
	tst.b 584(%a0)
	jeq .L3029
	sub.l %a0,%a0
	jra .L3037
.L3099:
	move.l #8388608,%a0
	jra .L3037
.L3039:
	move.l %d2,%d0
	add.l #pmo+1420,%d0
	move.l %d0,%a5
	moveq #9,%d1
	mvz.w (%a5),%d0
	lsl.l %d1,%d0
	move.l %d0,24(%a1)
	tst.l 28(%a1)
	jne .L3040
	tst.b 3(%a1)
	jne .L3040
	move.l %d0,16(%a1)
.L3040:
	move.l 56(%sp),%d3
	lsl.l #3,%d3
	move.b 1(%a2,%d3.l),%d0
	btst #6,%d0
	jne .L3100
	add.l #pmo+1419,%d2
	move.l %d2,%a5
	mvz.b (%a5),%d0
.L3041:
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	move.l %a1,-(%sp)
	jsr (%a6)
	jra .L3188
.L3100:
	clr.l %d0
	jra .L3041
.L3046:
	lea pmo+10088,%a0
	move.l (%a0),pmo+10080
	jra .L3045
.L3047:
	tst.l %d5
	jne .L3049
	move.l pmo+84,%a4
	cmp.l pmo+60.l,%a4
	jeq .L3049
	move.l 1100784300,%d0
	sub.l pmo+60,%d0
	cmp.l #375,%d0
	jls .L3049
	lea pmo+60,%a5
	move.l (%a5),pmo+84
	pea 32.w
	pea 8191.w
	addq.l #1,pmo+12
	jsr pmo_fade
	addq.l #8,%sp
.L3049:
	tst.l -2147418904
	jeq .L3050
	lea pmo+512,%a0
	clr.l %d0
.L3051:
	clr.l (%a0)+
	moveq #18,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L3051
	move.l #-2147423060,%a0
	mov3q.l #1,%d2
.L3053:
	move.w (%a0),%d1
	mvz.w %d1,%d0
	cmp.l #571,%d0
	jhi .L3052
	moveq #31,%d3
	lsr.l #5,%d0
	and.l %d3,%d1
	move.l %d2,%d3
	add.l #128,%d0
	lsl.l %d1,%d3
	or.l %d3,(%a2,%d0.l*4)
.L3052:
	addq.l #2,%a0
	cmp.l #-2147422964,%a0
	jne .L3053
.L3050:
	move.l pmo+10096,%d5
	move.l pmo+104,%d1
	clr.l pmo+300
	move.l %d5,64(%sp)
	tst.l %d5
	jeq .L3054
	move.l pmo+10080,%d4
	move.l %d4,%d6
	asr.l #7,%d6
	move.l #8388608,%a4
	clr.l %d3
	lea pmo+3464,%a0
	sub.l %d4,%a4
	lea pmo+10100,%a1
	move.l %d6,56(%sp)
	move.l #8388608,%a5
	lea pmo_rcp,%a3
.L3055:
	cmp.l %d3,%d1
	jne .L3062
.L3054:
	lea pmo,%a3
	clr.l %d3
	lea pmo+3464,%a0
	lea pmo+10108,%a1
	jra .L3077
.L3062:
	move.l 8(%a1),%d5
	mov3q.l #3,%d0
	and.l %d5,%d0
	tst.l %d0
	jeq .L3056
	tst.b (%a0)
	jeq .L3056
	move.l %d5,%d2
	mov3q.l #3,%d7
	lsr.l #8,%d2
	cmp.l %d0,%d7
	jne .L3057
	move.l 56(%sp),%d7
	move.l (%a1),%d6
	move.l 4(%a1),%d0
	sub.l %d6,%d0
	muls.l %d7,%d0
	moveq #15,%d7
	add.l #16384,%d0
	asr.l %d7,%d0
	move.l %d0,%a6
	lea (%a6,%d6.l*2),%a6
	move.l %a6,%d0
	move.l %a5,%a6
.L3058:
	tst.l %d2
	jeq .L3060
	mov3q.l #1,%d7
	cmp.l %d2,%d7
	jeq .L3061
	sub.l 28(%a0),%a6
	moveq #9,%d7
	move.l %a6,%d6
	asr.l %d7,%d6
	move.l %d6,%a6
	moveq #127,%d6
	and.l %d6,%d2
	move.l %a6,%d7
	move.l 28(%a0),%a6
	mvz.w (%a3,%d2.l*2),%d2
	muls.l %d7,%d2
	asr.l #6,%d2
	add.l %d2,%a6
.L3061:
	add.l #-256,%d5
	move.l %d5,8(%a1)
.L3060:
	lsl.l #8,%d0
	move.l %a6,36(%a0)
	move.l %a6,28(%a0)
	move.l %d0,24(%a0)
	move.l %d0,16(%a0)
	clr.b %d0
	move.b %d0,3(%a0)
.L3056:
	addq.l #1,%d3
	lea (44,%a0),%a0
	lea (12,%a1),%a1
	jra .L3055
.L3057:
	subq.l #1,%d0
	tst.l %d0
	jne .L3059
	move.l (%a1),%d0
	move.l %a4,%a6
	add.l %d0,%d0
	jra .L3058
.L3059:
	move.l 4(%a1),%d0
	move.l %d4,%a6
	add.l %d0,%d0
	jra .L3058
.L3078:
	move.b (%a0),%d2
	jeq .L3063
	move.b 2(%a0),%d0
	jeq .L3064
	subq.l #1,%d0
	move.b %d0,2(%a0)
	jeq .L3065
	move.l 8(%a0),%d5
	add.l %d5,4(%a0)
.L3064:
	move.b 3(%a0),%d0
	jeq .L3066
	subq.l #1,%d0
	move.b %d0,3(%a0)
	jeq .L3067
	move.l 20(%a0),%d6
	move.l 32(%a0),%d7
	add.l %d6,16(%a0)
	add.l %d7,28(%a0)
.L3066:
	move.l 4(%a0),%d0
	tst.l %d0
	jne .L3068
	tst.b 2(%a0)
	jne .L3068
	tst.l 28(%a0)
	jne .L3068
	tst.b 3(%a0)
	jne .L3068
	tst.l 64(%sp)
	jeq .L3069
	tst.l (%a1)
	jne .L3068
.L3069:
	mvz.b %d2,%d2
	mvz.b 1(%a0),%d0
	subq.l #1,%d2
	lsl.l #6,%d2
	lea (%a2,%d2.l),%a4
	add.l %d0,%a4
	clr.b %d0
	move.b %d0,584(%a4)
	clr.b (%a0)
	move.l pmo+9096,%d0
	move.l %d0,%d2
	add.l %a2,%d0
	move.l %d0,%a4
	addq.l #1,%d2
	move.b %d3,9100(%a4)
	subq.l #1,(%a2)
	move.l %d2,pmo+9096
.L3063:
	addq.l #1,%d3
	lea (44,%a0),%a0
	lea (12,%a1),%a1
.L3077:
	cmp.l %d3,%d1
	jne .L3078
	clr.b %d0
	lea pmo+3464,%a0
.L3081:
	tst.l %d1
	jne .L3079
	tst.b %d0
	jeq .L3080
	clr.l pmo+104
.L3080:
	mvz.w #32767,%d4
	move.l pmo+300,%d2
	move.l #-2147420170,%a2
	lea pmo,%a0
	clr.l %d1
	move.l #-2147457058,%a1
	jra .L3086
.L3065:
	move.l 12(%a0),4(%a0)
	jra .L3064
.L3067:
	move.l 24(%a0),16(%a0)
	move.l 36(%a0),28(%a0)
	jra .L3066
.L3068:
	move.b 1(%a0),%d4
	moveq #8,%d6
	mvz.b %d4,%d5
	cmp.l %d5,%d6
	jcs .L3070
	move.l 40(%a0),%d2
	move.l %d2,%d4
	add.l %d4,%d4
	move.l 28(%a0),%d5
	move.l %d4,%a4
	add.l #-2147420300,%a4
	mvz.w (%a4),%d4
	tst.l %d5
	jeq .L3073
	tst.l -2147418904
	jeq .L3072
	move.l %d2,%d7
	lsr.l #5,%d7
	lea pmo,%a5
	add.l #128,%d7
	move.l (%a5,%d7.l*4),%a5
	moveq #31,%d7
	and.l %d2,%d7
	move.l %a5,%d6
	btst %d7,%d6
	jeq .L3072
	addq.l #1,pmo+52
	move.l #1100784300,%a5
	move.l (%a5),pmo+108
.L3073:
	asr.l #8,%d0
	add.l %d4,%d0
	tst.l %d0
	jlt .L3101
	cmp.l #32767,%d0
	jgt .L3102
.L3074:
	move.w %d0,(%a4)
	jra .L3063
.L3072:
	lsl.l #2,%d2
	asr.l #8,%d5
	move.l %d2,%a5
	add.l #-2147422588,%a5
	move.l (%a5),%d7
	move.l 16(%a0),%d2
	asr.l #8,%d2
	clr.w %d7
	swap %d7
	sub.l %d7,%d2
	muls.l %d5,%d2
	moveq #15,%d5
	asr.l %d5,%d2
	add.l %d2,%d4
	jra .L3073
.L3101:
	clr.w %d0
	jra .L3074
.L3102:
	move.w #32767,%d0
	jra .L3074
.L3070:
	move.l %d4,%d5
	add.l #-48,%d5
	mvz.b %d5,%d5
	lsr.l #3,%d5
	jne .L3063
	mvz.b %d2,%d2
	move.l pmo+300,%d7
	asr.l #8,%d0
	move.l %d2,%d5
	subq.l #1,%d5
	btst %d5,%d7
	jne .L3075
	mov3q.l #1,%a4
	move.l %a4,%d6
	add.l #18,%d2
	lsl.l %d5,%d6
	lsl.l #4,%d2
	or.l %d7,%d6
	clr.w %d7
	move.l %d6,pmo+300
	move.w %d7,(%a2,%d2.l)
	move.l %d5,%d2
	lsl.l #4,%d2
	move.l %d2,%a4
	add.l #pmo,%a4
	move.w %d7,306(%a4)
	clr.l 308(%a4)
	clr.l 312(%a4)
	clr.l 316(%a4)
.L3075:
	cmp.l #-32768,%d0
	jlt .L3103
	cmp.l #32767,%d0
	jgt .L3104
.L3076:
	lsl.l #3,%d5
	mvz.b %d4,%d4
	move.l %d4,%a5
	lea 104(%a5,%d5.l),%a4
	move.w %d0,(%a2,%a4.l*2)
	jra .L3063
.L3103:
	move.w #-32768,%d0
	jra .L3076
.L3104:
	move.w #32767,%d0
	jra .L3076
.L3105:
	moveq #1,%d0
	move.l %d2,%d1
	jra .L3081
.L3079:
	move.l %d1,%d2
	subq.l #1,%d2
	move.w %d2,%d3
	mulu.w #44,%d3
	tst.b (%a0,%d3.l)
	jeq .L3105
	tst.b %d0
	jeq .L3080
	move.l %d1,pmo+104
	jra .L3080
.L3087:
	btst #0,%d0
	jeq .L3083
	move.l %d1,%d3
	add.l #-536856241,%d3
	lsl.l #2,%d3
	mvz.w -26(%a1),%d0
	move.l %d3,%a6
	btst #3,3(%a6)
	jeq .L3106
	mvs.w (%a2),%d3
.L3084:
	move.l %d0,%d5
	add.l %d3,%d5
	move.l %d5,196(%a0)
	move.l %d5,%d0
	cmp.l #32767,%d5
	jle .L3085
	move.l %d4,%d0
.L3085:
	move.l %d0,196(%a0)
	mvs.w (%a1),%d6
	move.l %d6,248(%a0)
.L3083:
	addq.l #1,%d1
	addq.l #4,%a0
	addq.l #2,%a1
	lea (84,%a2),%a2
.L3086:
	move.l %d2,%d0
	lsr.l %d1,%d0
	jne .L3087
	tst.l %d2
	jeq .L3088
	lea pmo+9248,%a2
	clr.l %d5
	move.l #pmo+304,%d6
	lea pmo,%a6
.L3097:
	mov3q.l #1,%d7
	and.l %d2,%d7
	move.l %d7,68(%sp)
	btst #0,%d2
	jeq .L3089
	move.w %d5,%d0
	mvz.w %d5,%d4
	lea (16,%a2),%a1
	clr.l %d3
	move.l %d6,44(%sp)
	clr.l %d7
	lsl.l #4,%d4
	mulu.w #21,%d0
	add.l #26,%d0
	move.l %d0,72(%sp)
.L3095:
	move.l 44(%sp),%a5
	sub.l %a0,%a0
	lea (-32,%a1),%a4
	move.l %a5,56(%sp)
	move.l %d4,%a5
	add.l #-2147423684,%a5
	move.l %a5,76(%sp)
.L3094:
	move.l 76(%sp),%a5
	move.l (%a5,%a0.l),%d1
	move.l 56(%sp),%a5
	addq.l #2,56(%sp)
	mvz.w %d1,%d1
	mvz.w (%a5)+,%d0
	move.l %d0,48(%sp)
	tst.l %d0
	jeq .L3090
	move.l %d1,%d0
	sub.l 72(%sp),%d0
	move.l %d0,64(%sp)
	subq.l #1,%d0
	move.l %d0,80(%sp)
	moveq #40,%d0
	cmp.l 80(%sp),%d0
	jcc .L3091
.L3090:
	move.l %d1,(%a1,%a0.l)
	move.l %d1,(%a4,%a0.l)
.L3092:
	addq.l #4,%a0
	moveq #16,%d1
	cmp.l %a0,%d1
	jne .L3094
	lea (16,%a1),%a1
	add.l #16,%d4
	addq.l #8,44(%sp)
	subq.l #1,%d7
	tst.l %d7
	jne .L3107
	move.b %d3,10064(%a6)
	btst #0,%d3
	jeq .L3096
	pea -16(%a2)
	move.l 196(%a3),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L3096:
	btst #1,%d3
	jeq .L3089
	move.l %a2,-(%sp)
	move.l 248(%a3),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L3089:
	lsr.l #1,%d2
	addq.l #4,%a3
	lea (64,%a2),%a2
	addq.l #1,%a6
	addq.l #2,%d5
	add.l #16,%d6
	tst.l %d2
	jne .L3097
	jra .L3088
.L3106:
	clr.l %d3
	jra .L3084
.L3107:
	move.l 68(%sp),%d7
	jra .L3095
.L3091:
	move.l 48(%sp),%d0
	swap %d0
	clr.w %d0
	or.l %d1,%d0
	move.l %d0,%a5
	moveq #8,%d0
	cmp.l 64(%sp),%d0
	jcs .L3093
	move.l %a5,(%a4,%a0.l)
	move.l %d1,(%a1,%a0.l)
	mov3q.l #1,%d0
.L3189:
	lsl.l %d7,%d0
	or.l %d0,%d3
	jra .L3092
.L3093:
	move.l %a5,(%a1,%a0.l)
	move.l %d1,(%a4,%a0.l)
	mov3q.l #4,%d0
	jra .L3189
	.size	pmo_pre, .-pmo_pre
	.align	2
	.globl	pmo_post
	.type	pmo_post, @function
pmo_post:
	move.l -66650100,%d0
	lea (-92,%sp),%sp
	movem.l #31804,(%sp)
	move.l %d0,40(%sp)
	lea pmo,%a2
	move.l (%a2),%d0
	tst.l %d0
	jeq .L3191
	lea (44,%sp),%a3
	clr.l %d0
	move.l %a3,%a0
.L3192:
	clr.l (%a0)+
	moveq #12,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L3192
	move.l pmo+104,%d2
	clr.l %d5
	lea pmo+3464,%a6
	lea pmo,%a4
	move.l %d2,36(%sp)
	move.l %a6,%a0
.L3193:
	cmp.l 36(%sp),%d5
	jne .L3202
	move.l pmo+300,%d2
	tst.l %d2
	jeq .L3203
	lea pmo+9280,%a5
	move.l #pmo,%d3
.L3206:
	btst #0,%d2
	jeq .L3204
	move.b 10064(%a4),%d0
	move.w %d0,%ccr
	jne .L3205
	pea -16(%a5)
	move.l %d3,%a0
	move.l 196(%a0),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L3205:
	move.b 10064(%a4),%d0
	move.w %d0,%ccr
	jpl .L3204
	move.l %a5,-(%sp)
	move.l %d3,%a1
	move.l 248(%a1),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L3204:
	lsr.l #1,%d2
	addq.l #1,%a4
	addq.l #4,%d3
	lea (64,%a5),%a5
	tst.l %d2
	jne .L3206
.L3203:
	clr.l %d0
.L3207:
	move.l %d0,%d1
	add.l #36,%d1
	move.l (%a3)+,(%a2,%d1.l*4)
	addq.l #1,%d0
	moveq #12,%d1
	cmp.l %d0,%d1
	jne .L3207
	clr.b %d2
	mov3q.l #1,pmo+140
	moveq #16,%d3
	move.b %d2,pmf
	cmp.l pmo.l,%d3
	jcs .L3208
	move.l pmf+288,%d1
	or.l pmo+10096,%d1
	or.l pmo+10092,%d1
	jne .L3208
	move.l pmo+104,%a3
	clr.l %d2
	lea pmf+16,%a0
.L3209:
	cmp.l %d2,%a3
	jne .L3213
	move.l pmo+100,%d0
	clr.w (%a0)
	move.b %d0,pmf+3
	move.b %d0,%d2
	move.l pmo+80,%d0
	add.l pmo+11636,%d0
	add.l pmo+88,%d0
	add.l pmo+92,%d0
	add.l pmo+96,%d0
	move.l %d0,pmf+4
	move.l pmo+60,%d0
	move.l 1100784300,%a1
	cmp.l pmo+84.l,%d0
	jne .L3214
	move.l %a1,%d0
	add.l #2147483647,%d0
.L3215:
	move.l %d0,pmf+12
	tst.l %d1
	jeq .L3216
.L3223:
	st %d2
.L3216:
	sub.l #pmf+16,%a0
	move.l %a0,%d0
	asr.l #4,%d0
	move.b %d2,pmf+1
	addq.l #1,pmf+292
	move.b %d0,pmf
.L3208:
	move.l 40(%sp),-(%sp)
	jsr pmo_time
	addq.l #4,%sp
	move.l pmo+116,%d0
	cmp.l pmo+36.l,%d0
	jls .L3218
	move.l %d0,pmo+36
.L3218:
	add.l %d0,pmo+40
	move.l (%a2),%d0
	addq.l #1,pmo+44
	or.l 10092(%a2),%d0
	jne .L3190
	clr.b %d2
	move.b %d2,hook_gate+1
	move.l pmo+56,%d3
	cmp.l pmo+80.l,%d3
	jne .L3220
	move.l pmo+88,%d5
	cmp.l pmo+68.l,%d5
	jne .L3220
	move.l pmo+92,%a0
	cmp.l pmo+72.l,%a0
	jne .L3220
	move.l pmo+96,%a1
	cmp.l pmo+76.l,%a1
	jeq .L3190
.L3220:
	moveq #1,%d0
	move.b %d0,hook_gate+1
.L3190:
	movem.l (%sp),#31804
	lea (92,%sp),%sp
	rts
.L3202:
	move.b (%a0),%d1
	jeq .L3194
	mvz.b 1(%a0),%d0
	moveq #41,%d3
	cmp.l %d0,%d3
	jcs .L3195
	moveq #8,%d1
	cmp.l %d0,%d1
	jcc .L3194
	move.l 40(%a0),%d0
	move.l %d0,%d1
	add.l %d1,%d1
	move.l 28(%a0),%d3
	move.l %d1,%a5
	add.l #-2147420300,%a5
	mvz.w (%a5),%d2
	tst.l %d3
	jeq .L3198
	tst.l -2147418904
	jeq .L3197
	move.l %d0,%d1
	lsr.l #5,%d1
	add.l #128,%d1
	move.l (%a2,%d1.l*4),%d4
	moveq #31,%d1
	and.l %d0,%d1
	btst %d1,%d4
	jeq .L3197
	addq.l #1,pmo+52
	move.l #1100784300,%a1
	move.l (%a1),pmo+108
.L3198:
	move.l 4(%a0),%d0
	asr.l #8,%d0
	add.l %d2,%d0
	tst.l %d0
	jlt .L3221
	cmp.l #32767,%d0
	jgt .L3222
.L3199:
	move.w %d0,(%a5)
.L3194:
	addq.l #1,%d5
	lea (44,%a0),%a0
	jra .L3193
.L3197:
	lsl.l #2,%d0
	move.l 16(%a0),%d1
	asr.l #8,%d1
	asr.l #8,%d3
	add.l #-2147422588,%d0
	move.l %d0,%a1
	move.l (%a1),%d0
	clr.w %d0
	swap %d0
	sub.l %d0,%d1
	muls.l %d3,%d1
	moveq #15,%d0
	asr.l %d0,%d1
	add.l %d1,%d2
	jra .L3198
.L3221:
	clr.w %d0
	jra .L3199
.L3222:
	move.w #32767,%d0
	jra .L3199
.L3195:
	moveq #56,%d2
	cmp.l %d0,%d2
	jne .L3194
	move.l 4(%a0),%d0
	asr.l #8,%d0
	cmp.l #32767,%d0
	jle .L3200
	mvz.w #32767,%d0
.L3200:
	mvz.b %d1,%d1
	move.l 16(%a0),%d2
	subq.l #1,%d1
	and.l #8323072,%d2
	cmp.l #-32768,%d0
	jge .L3201
	mvs.w #-32768,%d0
.L3201:
	mvz.w %d0,%d0
	moveq #24,%d3
	or.l %d0,%d2
	mvs.w 28(%a0),%d0
	lsl.l %d3,%d0
	or.l %d0,%d2
	move.l %d2,44(%sp,%d1.l*4)
	jra .L3194
.L3213:
	tst.b (%a6)
	jeq .L3210
	move.b 1(%a6),%d0
	moveq #32,%d5
	add.l #-9,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d5
	jcs .L3208
	move.l 28(%a6),%d0
	tst.l %d0
	jne .L3208
	tst.b 3(%a6)
	jne .L3208
	move.l 40(%a6),%d3
	move.b %d2,3(%a0)
	add.l %d3,%d3
	move.w %d3,(%a0)
	move.b 2(%a6),%d4
	move.b %d4,2(%a0)
	mvz.b %d4,%d5
	move.l %d5,%a4
	mov3q.l #1,%d5
	move.l 4(%a6),%a1
	move.l %a1,4(%a0)
	move.l 8(%a6),8(%a0)
	move.l 12(%a6),%d3
	move.l %d3,12(%a0)
	cmp.l %a4,%d5
	jcs .L3211
	tst.b %d4
	jeq .L3212
	tst.l %d3
	seq %d3
	mvs.b %d3,%d0
.L3255:
	neg.l %d0
.L3211:
	or.l %d0,%d1
	lea (16,%a0),%a0
.L3210:
	addq.l #1,%d2
	lea (44,%a6),%a6
	jra .L3209
.L3212:
	tst.l %a1
	seq %d0
	mvs.b %d0,%d0
	jra .L3255
.L3214:
	sub.l %d0,%a1
	cmp.l #375,%a1
	jhi .L3223
	add.l #375,%d0
	jra .L3215
.L3191:
	tst.l pmo+140
	jeq .L3208
.L3217:
	move.l %d0,%d1
	add.l #36,%d1
	clr.l (%a2,%d1.l*4)
	moveq #12,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L3217
	clr.l pmo+140
	jra .L3208
	.size	pmo_post, .-pmo_post
	.align	2
	.globl	pmo_vel
	.type	pmo_vel, @function
pmo_vel:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	moveq #11,%d2
	move.l 12(%sp),%d1
	move.l 16(%sp),%d0
	cmp.l %d1,%d2
	jcs .L3258
	add.l #36,%d1
	lea pmo,%a0
	move.l (%a0,%d1.l*4),%a0
	tst.l %a0
	jeq .L3258
	move.l %a0,%d1
	moveq #127,%d3
	clr.w %d1
	swap %d1
	move.l %a0,%d2
	addq.l #1,pmo+48
	and.l %d3,%d1
	moveq #24,%d3
	lsr.l %d3,%d2
	sub.l %d0,%d1
	muls.l %d2,%d1
	add.l #64,%d1
	asr.l #7,%d1
	add.l %d1,%d0
	mvs.w %a0,%d1
	add.l #128,%d1
	asr.l #8,%d1
	add.l %d1,%d0
	moveq #127,%d1
	cmp.l %d0,%d1
	jge .L3260
	moveq #127,%d0
.L3258:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L3260:
	tst.l %d0
	jgt .L3258
	mov3q.l #1,%d0
	jra .L3258
	.size	pmo_vel, .-pmo_vel
	.align	2
	.globl	rui_tick
	.type	rui_tick, @function
rui_tick:
	link.w %fp,#-116
	move.l #1123449124,%a0
	movem.l #15612,(%sp)
	move.l 1100784300,%d2
	move.l -66650100,%d3
	move.l (%a0),fp+8
	clr.l fp
	clr.l fp+12
	move.l %d2,-68(%fp)
	move.l %d3,-64(%fp)
	clr.l fp+4
.L3266:
	mov3q.l #1,%d0
	cmp.l fp+20.l,%d0
	jeq .L3266
.L3267:
	mov3q.l #2,%d1
	cmp.l fp+20.l,%d1
	jeq .L3268
	move.l 1100667228,%d0
	cmp.l #cu_text,%d0
	jeq .L3269
	cmp.l 1100664624.l,%d0
	jne .L3269
	move.l #cu_text,%d2
	move.l %d2,1100667228
.L3269:
	move.l #1075731444,%d3
	cmp.l sv+88.l,%d3
	jeq .L3270
	move.l #1093765506,%a1
	moveq #11,%d4
	mvz.b (%a1),%d0
	cmp.l %d0,%d4
	jcs .L3270
	move.l -2147457096,%d0
	moveq #127,%d5
	mvz.b (%a1),%d1
	and.l %d5,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	move.b (%a0),cu+28
	move.b (%a1),cu+30
.L3270:
	tst.b cu.l
	jne .L3271
	move.l #1128813124,%d6
	cmp.l 1073849308.l,%d6
	jne .L3271
	moveq #1,%d7
	pea 52.w
	move.b %d7,cu
	jsr cu_src_setup
	addq.l #4,%sp
	lea cu_steps,%a0
	move.l %a0,1073849316
	lea cu_setup,%a1
	move.l %a1,1073849312
.L3271:
	move.l 8(%fp),-(%sp)
	jsr tick_body
	addq.l #4,%sp
	tst.l st
	jeq .L3273
	move.l #ux,%d6
	lea send3,%a2
.L3272:
	tst.l ux+3944
	jne .L3276
.L3277:
	move.l ux+3880,%d3
	cmp.l ux+3884.l,%d3
	jeq .L3273
	mov3q.l #7,%d4
	cmp.l ux+3944.l,%d4
	jcc .L3300
.L3273:
	mvz.b cu+9,%d2
	tst.l %d2
	jeq .L3301
	move.b cu+10,%d4
	moveq #127,%d0
	and.l -2147457096,%d0
	mvz.b %d4,%d6
	mulu.w #2531,%d0
	move.w %d6,%d1
	move.l %d0,%a0
	mulu.w #152,%d1
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	cmp.l %d2,%d0
	jeq .L3302
	move.l st+8,%d0
	mov3q.l #4,%d5
	sub.l cu+16,%d0
	cmp.l %d0,%d5
	jcc .L3301
.L3306:
	clr.b %d6
	move.b %d6,cu+9
.L3301:
	tst.l st
	jeq .L3307
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L3308
	tst.l st+968
	jeq .L3308
	tst.l rui_quiet
	jne .L3308
	move.l dp,%d0
	move.b 1093765506,%d2
	tst.l %d0
	jeq .L3309
	move.w #18689,%d3
	moveq #1,%d4
	move.w #-2304,%d5
	pea 9.w
	move.l #-260222380,%d1
	pea -56(%fp)
	move.b %d0,-49(%fp)
	move.l %d1,-56(%fp)
	move.w %d3,-52(%fp)
	move.b %d4,-50(%fp)
	move.w %d5,-48(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3311
	clr.l dp
.L3309:
	tst.b k44+20.l
	jeq .L3312
	move.l k44+20,%d0
	and.l #16776960,%d0
	tst.l %d0
	jne .L3312
	tst.l st+4
	jeq .L3313
	tst.l st+1058
	jne .L3312
.L3313:
	move.l st+8,%d0
	sub.l k44,%d0
	lsr.l #3,%d0
	jeq .L3312
	move.l sv+88,-(%sp)
	jsr overlay
	addq.l #4,%sp
	or.l ov_list,%d0
	jne .L3312
	tst.l st+4
	sne %d0
	move.w #257,%d7
	neg.l %d0
	move.b %d0,k44+26
	move.w %d7,k44+22
.L3312:
	move.b k44+23,%d0
	jeq .L3314
	tst.b k44+26.l
	seq %d1
	move.w #18689,%a1
	move.w #-2304,%d3
	pea 9.w
	move.l #-260222380,%a0
	pea -56(%fp)
	move.l %a0,-56(%fp)
	addq.l #5,%d1
	move.b %d1,-50(%fp)
	mov3q.l #1,%d1
	eor.l %d1,%d0
	move.w %a1,-52(%fp)
	move.w %d3,-48(%fp)
	tst.b %d0
	seq %d0
	neg.l %d0
	move.b %d0,-49(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3311
	mvz.b k44+23,%d0
	tst.b k44+26.l
	jeq .L3317
	mov3q.l #1,%d4
	cmp.l %d0,%d4
	jne .L3318
	addq.l #1,k44+28
.L3319:
	clr.b %d0
	move.b %d0,k44+23
.L3314:
	mvz.b %d2,%d1
	moveq #11,%d3
	cmp.l %d1,%d3
	jcs .L3311
	move.b %d2,%d4
	moveq #127,%d0
	and.l -2147457096,%d0
	ext.w %d4
	mulu.w #2531,%d0
	mulu.w #152,%d4
	move.l %d0,%a0
	move.l st+968,%d0
	add.l %d4,%a0
	add.l #1092966773,%a0
	move.b (%a0),%d3
	mvz.b %d3,%d5
	cmp.l dp+8.l,%d0
	jeq .L3322
	clr.b %d6
	move.l %d0,dp+8
	move.b %d6,dp+22
.L3323:
	moveq #52,%d7
	cmp.l %d5,%d7
	jcs .L3445
	move.b %d3,%d0
	move.l #1075572644,%a0
	ext.w %d0
	mvz.w %d0,%d0
	lsl.l #3,%d0
	move.l (%a0,%d0.l),%a0
.L3325:
	moveq #2,%d0
	move.w #18689,%a4
	move.l #-260222380,%a1
	move.b %d2,-49(%fp)
	move.l %a1,-56(%fp)
	move.b %d0,-50(%fp)
	moveq #127,%d0
	and.l %d3,%d0
	move.w %a4,-52(%fp)
	move.b %d0,-48(%fp)
	tst.l %a0
	jeq .L3446
	move.l %a0,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	sls %d0
	mvs.b %d0,%d0
	neg.l %d0
.L3326:
	clr.l %d1
.L3328:
	tst.l %d0
	jeq .L3624
	move.b (%a0,%d1.l),%d6
	move.l %d6,%d7
	subq.l #1,%d7
	mvz.b %d7,%d7
	move.l %d7,%a1
	moveq #125,%d7
	cmp.l %a1,%d7
	jcs .L3448
.L3327:
	move.b %d6,-47(%fp,%d1.l)
	addq.l #1,%d1
	moveq #12,%d6
	cmp.l %d1,%d6
	jne .L3328
	moveq #-9,%d7
	pea 22.w
	pea -56(%fp)
	move.b %d7,-35(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3311
	move.w #257,%a0
	move.b %d2,dp+20
	move.b %d3,dp+21
	addq.l #1,dp+12
	move.w %a0,dp+22
	jra .L3324
.L3268:
	pea 10000.w
	jsr 1074367512
	addq.l #4,%sp
	jra .L3267
.L3276:
	mvz.b ux+3922,%d0
	move.l %d0,-(%sp)
	mvz.b ux+3921,%d0
	move.l %d0,-(%sp)
	mvz.b ux+3920,%d0
	move.l %d0,-(%sp)
	pea 72.w
	jsr (%a2)
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L3273
	move.l ux+3944,%d1
	mov3q.l #1,%d0
	lea ux+3920,%a0
.L3274:
	cmp.l %d0,%d1
	jhi .L3275
	subq.l #1,%d1
	move.l %d1,ux+3944
	addq.l #1,ux+32
	jra .L3272
.L3275:
	addq.l #3,%a0
	move.b (%a0),-3(%a0)
	move.b 1(%a0),-2(%a0)
	move.b 2(%a0),-1(%a0)
	addq.l #1,%d0
	jra .L3274
.L3300:
	mov3q.l #7,%d0
	and.l ux+3884,%d0
	lsl.l #2,%d0
	move.l %d0,%a5
	add.l #ux+3888,%a5
	move.b (%a5),%d0
	move.b 1(%a5),%d7
	mvz.b %d0,%d3
	move.w %d0,%a3
	moveq #127,%d0
	and.l -2147457096,%d0
	mvz.b %d7,%d1
	move.l %d1,%d4
	add.l #9,%d4
	move.l %d1,-72(%fp)
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966773,%a0
	move.w %d3,%d0
	mulu.w #152,%d0
	move.b (%a0,%d0.l),%d5
	mvz.b %d5,%d2
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	jsr 1073770536
	move.l %d2,%a2
	addq.l #8,%sp
	move.l %d0,%a4
	move.l ux+3884,%d0
	tst.l %a4
	jle .L3443
	mvz.b 2(%a5),%d2
	mvz.b 3(%a5),%d1
	lsl.l #8,%d2
	add.l %d1,%d1
	or.l %d1,%d2
	mov3q.l #7,%d1
	cmp.l -72(%fp),%d1
	jlt .L3279
	add.l #-46,%d5
	mvz.b %d5,%d5
	mov3q.l #4,%d1
	cmp.l %d5,%d1
	jcc .L3280
	moveq #52,%d5
	cmp.l %a2,%d5
	jne .L3281
.L3280:
	cmp.l 1075595760.l,%a2
	jne .L3282
.L3281:
	tst.l -72(%fp)
	jne .L3284
.L3285:
	mov3q.l #7,%d5
	and.l %d5,%d0
	move.l %d6,%a0
	add.l %d0,%a0
	move.b 3952(%a0),%d0
	btst #0,%d0
	jeq .L3284
	move.l ls+64,%d0
	or.l ls+68,%d0
	jeq .L3284
	cmp.l ls+72.l,%d3
	jne .L3284
	move.l st+8,%d0
	moveq #20,%d1
	sub.l ls+76,%d0
	cmp.l %d0,%d1
	jcs .L3284
	move.l #1075599820,%a0
	move.l (%a0,%d4.l*4),%d5
	jsr 1075312702
	move.l %d0,-(%sp)
	jsr 1074458688
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr 1074442802
	lea (12,%sp),%sp
	move.l %d0,%a2
	move.l 44(%a2),%a5
	tst.l %a5
	jeq .L3284
	move.l (%a5),%a0
	move.l %a5,-(%sp)
	move.l 40(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l 32(%a5),%d0
	tst.l %d0
	jeq .L3287
	mvz.b %d5,%d5
	move.l %d0,%a0
	add.l #4753,%d0
	addq.l #1,%a0
	move.l %d0,-72(%fp)
	sub.l %a1,%a1
	clr.l %d1
	move.l %d5,-76(%fp)
.L3292:
	mvz.b -1(%a0),%d5
	move.l %d5,%a4
	cmp.l #255,%d5
	jeq .L3289
	mvz.b (%a0),%d0
	cmp.l #255,%d0
	jeq .L3289
	addq.l #1,%d1
.L3289:
	cmp.l -76(%fp),%a4
	jne .L3291
	mvz.b (%a0),%d5
	cmp.l %d5,%d3
	seq %d0
	mvs.b %d0,%d5
	move.l %a1,%d0
	neg.l %d5
	or.l %d5,%d0
	move.l %d0,%a1
.L3291:
	lea (66,%a0),%a0
	cmp.l -72(%fp),%a0
	jne .L3292
	tst.l %a1
	jne .L3287
	moveq #69,%d3
	cmp.l %d1,%d3
	jge .L3287
	moveq #3,%d0
	addq.l #1,ux+3964
.L3278:
	addq.l #1,ux+24
	jra .L3299
.L3279:
	move.l %a2,%d1
	mov3q.l #2,%d5
	add.l #-48,%d1
	cmp.l %d1,%d5
	jcs .L3283
	mvz.b cu+1,%d0
	cmp.l %a2,%d0
	jne .L3282
.L3284:
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr 1074918394
	jsr 1075398168
	move.l %d2,-(%sp)
	move.l %a4,-(%sp)
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr 1073952092
	lea (28,%sp),%sp
	clr.b %d0
	addq.l #1,ux+20
	jra .L3299
.L3283:
	moveq #10,%d1
	cmp.l -72(%fp),%d1
	jne .L3286
	moveq #45,%d5
	cmp.l %a2,%d5
	jeq .L3285
	moveq #43,%d1
.L3623:
	cmp.l %a2,%d1
	jeq .L3285
	jra .L3284
.L3286:
	moveq #12,%d5
	cmp.l -72(%fp),%d5
	jne .L3284
	moveq #46,%d1
	jra .L3623
.L3287:
	move.l %a2,-(%sp)
	jsr 1074529464
	addq.l #4,%sp
	move.l %d0,%d5
	moveq #64,%d0
	cmp.l %d5,%d0
	jge .L3293
	moveq #64,%d5
.L3293:
	clr.l %d3
.L3294:
	cmp.l %d5,%d3
	jlt .L3298
	moveq #4,%d0
	clr.l ls+68
	clr.l ls+64
	addq.l #1,ux+3960
.L3299:
	move.l ux+3944,%a0
	lea (%a0,%a0.l*2),%a1
	move.w %a3,%d2
	addq.l #1,%a0
	move.l %a0,ux+3944
	addq.l #1,ux+3884
	add.l %d6,%a1
	move.b %d2,3920(%a1)
	move.b %d7,3921(%a1)
	move.b %d0,3922(%a1)
	jra .L3277
.L3298:
	moveq #31,%d1
	cmp.l %d3,%d1
	jlt .L3295
	move.l ls+64,%d1
	lsr.l %d3,%d1
.L3296:
	btst #0,%d1
	jeq .L3297
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	move.l %a2,-(%sp)
	jsr 1074529568
	lea (20,%sp),%sp
	addq.l #1,ls+100
.L3297:
	addq.l #1,%d3
	jra .L3294
.L3295:
	move.l %d3,%d0
	add.l #-32,%d0
	move.l ls+68,%d1
	lsr.l %d0,%d1
	jra .L3296
.L3282:
	moveq #1,%d0
	jra .L3278
.L3443:
	moveq #2,%d0
	jra .L3278
.L3302:
	move.l #1075731444,%d7
	cmp.l sv+88.l,%d7
	jeq .L3301
	move.l st+8,%d0
	sub.l cu+16,%d0
	lsr.l #1,%d0
	jeq .L3301
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L3301
	move.l %d2,-(%sp)
	moveq #8,%d3
	jsr cu_setup
	lea (11,%a2),%a2
	addq.l #4,%sp
.L3305:
	move.l %d3,%a3
	move.l %d2,-(%sp)
	lea (9,%a3),%a3
	move.l %a3,-(%sp)
	jsr 1073770536
	addq.l #8,%sp
	move.l %d0,%d5
	tst.l %d0
	jle .L3303
	moveq #43,%d7
	cmp.l %d2,%d7
	jne .L3304
	moveq #10,%d0
	cmp.l %d3,%d0
	jne .L3304
	mvz.b cu+29,%d0
	moveq #45,%d1
	cmp.l %d0,%d1
	jeq .L3303
	cmp.l %d0,%d7
	jeq .L3303
.L3304:
	mvz.b (%a2),%d7
	move.l %a3,-(%sp)
	move.l %d6,-(%sp)
	lsl.l #8,%d7
	move.l %d7,-(%sp)
	jsr 1074918394
	jsr 1075398168
	move.l %d7,-(%sp)
	move.l %d5,-(%sp)
	move.l %d6,-(%sp)
	move.l %d0,-(%sp)
	jsr 1073952092
	lea (28,%sp),%sp
.L3303:
	addq.l #1,%d3
	lea (16,%a2),%a2
	moveq #16,%d5
	cmp.l %d3,%d5
	jne .L3305
	addq.l #1,cu+20
	moveq #50,%d6
	cmp.l %d2,%d6
	jne .L3306
	addq.l #1,%d4
	lea st+8,%a0
	move.b %d4,cu+11
	move.l (%a0),cu+24
	jra .L3306
.L3318:
	addq.l #1,k44+32
.L3320:
	subq.l #2,%d0
	tst.l %d0
	jne .L3319
	clr.b %d7
	move.b %d7,k44+26
	jra .L3319
.L3317:
	mov3q.l #1,%d5
	cmp.l %d0,%d5
	jne .L3321
	addq.l #1,k44+4
	jra .L3319
.L3321:
	addq.l #1,k44+8
	jra .L3320
.L3322:
	tst.b dp+22.l
	jeq .L3323
	mvz.b dp+20,%d0
	cmp.l %d1,%d0
	jne .L3323
	mvz.b dp+21,%d0
	cmp.l %d5,%d0
	jne .L3323
.L3324:
	lea dp,%a3
	sub.l %a2,%a2
	lea dp+32,%a1
	move.l %a1,-72(%fp)
	move.l %a3,%a4
.L3336:
	moveq #43,%d0
	cmp.l %d5,%d0
	jeq .L3449
	moveq #127,%d0
	moveq #127,%d1
	and.l -2147457096,%d0
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d4,%a0
	mvz.w %a2,%d0
	add.l #1092966707,%a0
	move.b (%a0,%d0.l*2),%d3
	and.l %d1,%d3
.L3329:
	move.l %d5,-(%sp)
	pea 9(%a2)
	jsr 1073770536
	addq.l #8,%sp
	tst.l %d0
	jgt .L3330
	clr.l -60(%fp)
.L3331:
	move.b -60(%fp),%d7
	move.b -59(%fp),%d0
	mvz.b %d3,%d6
	move.b -58(%fp),%d1
	move.w %d7,%a1
	mvz.b 24(%a4),%d7
	move.w %d0,%a0
	move.b -57(%fp),%d0
	cmp.l %d7,%d6
	jne .L3334
	move.l -72(%fp),%a5
	mvs.b %a1,%d6
	mvs.b (%a5),%d7
	cmp.l %d7,%d6
	jne .L3334
	mvs.b 1(%a5),%d7
	mvs.b %a0,%d6
	cmp.l %d7,%d6
	jne .L3334
	mvs.b 2(%a5),%d7
	mvs.b %d1,%d6
	cmp.l %d7,%d6
	jne .L3334
	mvs.b 3(%a5),%d7
	mvs.b %d0,%d6
	cmp.l %d7,%d6
	jeq .L3335
.L3334:
	move.b %d3,24(%a4)
	move.w %a1,%d3
	move.l -72(%fp),%a5
	moveq #1,%d6
	move.b %d1,2(%a5)
	move.b %d0,3(%a5)
	move.b %d3,(%a5)
	move.w %a0,%d3
	move.b %d3,1(%a5)
	move.b %d6,dp+23
.L3335:
	addq.l #1,%a2
	addq.l #4,-72(%fp)
	addq.l #1,%a4
	moveq #8,%d7
	cmp.l %a2,%d7
	jne .L3336
	tst.b dp+23.l
	jeq .L3311
	move.w #18689,%a1
	moveq #3,%d0
	move.b %d2,-49(%fp)
	move.l #-260222380,%a0
	move.l %a0,-56(%fp)
	lea dp+24,%a2
	move.w %a1,-52(%fp)
	move.b %d0,-50(%fp)
	lea (-48,%fp),%a1
	moveq #9,%d0
.L3338:
	move.b (%a2)+,(%a1)
	mov3q.l #1,%a0
.L3337:
	lea 31(%a3,%a0.l),%a4
	mov3q.l #5,%d1
	move.b (%a4),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d1
	jne .L3337
	addq.l #5,%a1
	addq.l #5,%d0
	addq.l #4,%a3
	moveq #49,%d2
	cmp.l %d0,%d2
	jne .L3338
	moveq #-9,%d3
	pea 49.w
	pea -56(%fp)
	move.b %d3,-8(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3311
	clr.b %d4
	addq.l #1,dp+16
	move.b %d4,dp+23
.L3311:
	tst.l st
	jeq .L3307
.L3308:
	mov3q.l #1,%d5
	cmp.l 1094562388.l,%d5
	jne .L3307
	tst.l st+968
	jeq .L3307
	tst.l rui_quiet
	jne .L3307
	move.b 1079807565,%d2
	mvs.b %d2,%d0
	lsr.l #7,%d0
	jne .L3451
	addq.l #1,%d2
.L3339:
	mvz.b pj+188,%d0
	mvz.b %d2,%d3
	cmp.l %d0,%d3
	jeq .L3340
	clr.b %d7
	move.b %d7,pj+188
.L3340:
	move.l pj+160,%d0
	cmp.l pj+156.l,%d0
	jeq .L3341
	move.l pj+156,%d4
	sub.l %d0,%d4
	clr.l -(%sp)
	move.l %d4,%d0
	cmp.l #16383,%d4
	jls .L3342
	mvz.w #16383,%d0
.L3342:
	move.l %d0,-(%sp)
	mov3q.l #6,-(%sp)
	jsr pj_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L3370
	moveq #2,%d0
	add.l %d4,pj+160
	move.w %d0,pj+180
.L3341:
	lea pj,%a3
	lea pj_send,%a4
	jra .L3345
.L3445:
	sub.l %a0,%a0
	jra .L3325
.L3446:
	clr.l %d0
	jra .L3326
.L3448:
	clr.l %d0
.L3624:
	clr.b %d6
	jra .L3327
.L3449:
	clr.b %d3
	jra .L3329
.L3330:
	moveq #52,%d6
	muls.l %d6,%d0
	move.l #1075575112,%a0
	clr.l -60(%fp)
	move.l (%a0,%d0.l),%a1
	sub.l %a0,%a0
	move.l %a1,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L3331
.L3332:
	move.b (%a1,%a0.l),%d1
	moveq #125,%d6
	move.l %d1,%d0
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d6
	jcs .L3331
	move.b %d1,-60(%a0,%fp.l)
	addq.l #1,%a0
	mov3q.l #4,%d0
	cmp.l %a0,%d0
	jne .L3332
	jra .L3331
.L3451:
	clr.b %d2
	jra .L3339
.L3346:
	moveq #31,%d0
	and.l pj+4,%d0
	lsl.l #2,%d0
	move.l %d0,%a2
	add.l #pj+8,%a2
	mvz.b 2(%a2),%d0
	move.l %d0,-(%sp)
	mvz.b 1(%a2),%d0
	move.l %d0,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	jsr (%a4)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L3370
	tst.b %d2
	jeq .L3344
	mvz.b 2(%a2),%d0
	cmp.l %d3,%d0
	jne .L3344
	move.b (%a2),%d0
	mov3q.l #2,%d1
	subq.l #2,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcs .L3344
	move.b %d2,pj+188
.L3344:
	addq.l #1,pj+4
	addq.l #1,pj+172
.L3345:
	move.l (%a3),%d4
	cmp.l pj+4.l,%d4
	jne .L3346
	tst.b pj+139.l
	jeq .L3347
	mvz.b pj+138,%d0
	cmp.l %d3,%d0
	jeq .L3348
.L3347:
	clr.l %d0
.L3349:
	move.l #1081903571,%a0
	lea pj-1081903431,%a1
.L3350:
	tst.l %d0
	jne .L3352
.L3353:
	tst.b %d2
	jeq .L3354
	mvz.b pj+188,%d0
	cmp.l %d3,%d0
	jeq .L3354
	jsr pj_table
	move.l %d0,%a0
	tst.l %d0
	jeq .L3354
	move.l %d3,%d0
	subq.l #1,%d0
	muls.w #24,%d0
	tst.b (%a0,%d0.l)
	jeq .L3354
	move.w %d3,%d0
	clr.l %d1
	mulu.w #24,%d0
	lea -16(%a0,%d0.l),%a1
.L3355:
	lea (%a1,%d1.l),%a0
	tst.b (%a0)
	jne .L3358
	tst.l %d1
	jne .L3357
.L3354:
	clr.l %d1
.L3359:
	move.l %d1,%a0
	add.l #1081903571,%a0
	tst.b (%a0)
	jeq .L3357
	addq.l #1,%d1
	moveq #15,%d4
	cmp.l %d1,%d4
	jne .L3359
	jra .L3357
.L3348:
	move.l st+968,%d5
	cmp.l pj+164.l,%d5
	jne .L3347
	move.l st+8,%d0
	moveq #99,%d6
	sub.l pj+168,%d0
	cmp.l %d0,%d6
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L3349
.L3352:
	move.b (%a0),%d4
	move.b (%a0,%a1.l),%d1
	addq.l #1,%a0
	move.l %d4,%d0
	eor.l %d1,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	cmp.l #1081903587,%a0
	jne .L3350
	mvz.b %d4,%d4
	mvz.b %d1,%d1
	cmp.l %d4,%d1
	jne .L3353
	clr.b %d7
	move.b %d7,pj+204
.L3626:
	tst.b pj+181.l
	jeq .L3370
.L3364:
	jsr (pj_list_step.isra.0)
.L3370:
	tst.l st
	jeq .L3374
	mov3q.l #1,%d3
	cmp.l 1094562388.l,%d3
	jne .L3375
	tst.l st+968
	jeq .L3375
	tst.l rui_quiet
	jne .L3375
	move.l st+44,%d1
	move.l txsx_over,%d0
	cmp.l kd_drop.l,%d1
	jne .L3376
	cmp.l kd_over.l,%d0
	jeq .L3377
.L3376:
	move.l st+8,%a0
	moveq #19,%d4
	sub.l kd_t,%a0
	cmp.l %a0,%d4
	jcc .L3377
	cmp.l #16383,%d1
	jls .L3378
	mvz.w #16383,%d1
.L3378:
	cmp.l #16383,%d0
	jls .L3379
	mvz.w #16383,%d0
.L3379:
	move.l %d1,%d2
	moveq #127,%d7
	and.l %d7,%d1
	move.w #19713,%d6
	lsr.l #7,%d2
	pea 11.w
	move.l #-260222380,%d5
	pea -56(%fp)
	move.l %d5,-56(%fp)
	move.b %d2,-50(%fp)
	move.b %d1,-49(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	and.l %d7,%d0
	move.w %d6,-52(%fp)
	move.b %d1,-48(%fp)
	move.b %d0,-47(%fp)
	moveq #-9,%d0
	move.b %d0,-46(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3377
	lea st+44,%a0
	lea txsx_over,%a1
	lea st+8,%a4
	move.l (%a0),kd_drop
	move.l (%a1),kd_over
	move.l (%a4),kd_t
.L3377:
	tst.l st
	jeq .L3374
.L3375:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L3380
	tst.l st+968
	jeq .L3380
	move.l rui_quiet,%d2
	tst.l %d2
	jne .L3380
	jsr 1075312702
	move.l %d0,%d3
	add.l #352,%d3
	move.l %d3,-(%sp)
	move.l %d0,%a2
	jsr 1074425250
	addq.l #4,%sp
	move.l %d0,%d1
	tst.l qp+100
	jeq .L3381
	cmp.l #4095,%d0
	jle .L3382
	mvz.w #4095,%d1
.L3383:
	lea qp,%a3
	move.l %d1,(%a3)
	mov3q.l #1,qp+4
	move.l 1123623180,-(%sp)
	jsr qp_word
	addq.l #4,%sp
	cmp.l qp+28.l,%d0
	jne .L3384
	move.l qp+36,%d1
	cmp.l qp+8.l,%d1
	jeq .L3385
.L3384:
	moveq #1,%d4
	move.b %d4,hook_gate+2
.L3385:
	move.l 352(%a2),%a0
	move.l %d3,-(%sp)
	move.l 52(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L3388
	mvz.b 2430(%a0),%d0
	moveq #11,%d5
	cmp.l %d0,%d5
	jcs .L3388
	move.l %d0,%d2
	addq.l #1,%d2
.L3388:
	move.w #11521,%d7
	move.l #-260222380,%d6
	move.l %d6,-56(%fp)
	move.w %d7,-52(%fp)
	cmp.l qp+44.l,%d2
	jne .L3389
	tst.l qp+48
	jeq .L3390
.L3389:
	moveq #15,%d0
	moveq #-9,%d1
	pea 9.w
	pea -56(%fp)
	move.b %d2,-49(%fp)
	move.b %d0,-50(%fp)
	move.b %d1,-48(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3381
	move.l %d2,qp+44
	clr.l qp+48
	addq.l #1,qp+52
.L3390:
	move.l %fp,%d2
	add.l #-56,%d2
	lea send,%a2
	jra .L3391
.L3358:
	move.b (%a0),%d0
	move.l %d1,%a0
	add.l #1081903571,%a0
	mvz.b (%a0),%d4
	mvz.b %d0,%d0
	cmp.l %d0,%d4
	jne .L3356
	addq.l #1,%d1
	moveq #15,%d0
	cmp.l %d1,%d0
	jne .L3355
.L3357:
	move.l st+968,%d0
	cmp.l pj+164.l,%d0
	jeq .L3366
	cmp.l pj+200.l,%d0
	jeq .L3366
	moveq #2,%d4
	move.l %d0,pj+200
	move.w %d4,pj+180
.L3366:
	moveq #127,%d0
	lsr.l #7,%d3
	move.w #19201,%d6
	clr.b %d7
	and.l %d2,%d0
	move.b %d3,-49(%fp)
	move.l #-260222380,%d5
	sub.l %a0,%a0
	move.l %d5,-56(%fp)
	move.w %d6,-52(%fp)
	move.b %d7,-50(%fp)
	move.b %d0,-48(%fp)
.L3367:
	cmp.l %a0,%d1
	jne .L3368
	moveq #-9,%d4
	move.b %d4,-47(%fp,%a0.l)
	pea 10(%a0)
	pea -56(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3370
	moveq #1,%d5
	clr.b %d0
	move.b %d2,pj+138
	lea st+968,%a0
	lea st+8,%a1
	move.l (%a0),pj+164
	move.l (%a1),pj+168
	move.l #1081903571,%a0
	lea pj-1081903431,%a1
	move.b %d5,pj+139
	move.b %d0,pj+204
.L3369:
	move.b (%a0),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L3369
	addq.l #1,pj+176
	jra .L3370
.L3441:
	moveq #1,%d5
	move.l %d0,pj+196
	move.b %d5,pj+204
.L3361:
	move.l st+968,%d0
	addq.l #1,pj+192
	cmp.l pj+164.l,%d0
	jeq .L3626
	cmp.l pj+200.l,%d0
	jeq .L3626
	move.l %d0,pj+200
	moveq #2,%d7
	move.w %d7,pj+180
	jra .L3364
.L3368:
	move.l #1081903571,%a1
	moveq #127,%d3
	add.l %a0,%a1
	move.b (%a1),%d0
	addq.l #1,%a0
	and.l %d3,%d0
	move.b %d0,-48(%a0,%fp.l)
	jra .L3367
.L3307:
	lea pj,%a0
	move.l (%a0),%d0
.L3371:
	cmp.l pj+4.l,%d0
	jeq .L3370
	moveq #31,%d1
	moveq #10,%d2
	and.l pj+4,%d1
	mvz.b 8(%a0,%d1.l*4),%d1
	cmp.l %d1,%d2
	jeq .L3372
	addq.l #1,pj+156
.L3372:
	addq.l #1,pj+4
	jra .L3371
.L3382:
	tst.l %d0
	jge .L3383
	clr.l %d1
	jra .L3383
.L3392:
	mov3q.l #3,%d4
	and.l %d4,%d0
	moveq #16,%d3
	lea 64(%a3,%d0.l*2),%a0
	lea 65(%a3,%d0.l*2),%a1
	moveq #-9,%d0
	move.b %d3,-50(%fp)
	move.b (%a0),-49(%fp)
	move.b (%a1),-48(%fp)
	move.b %d0,-47(%fp)
	pea 10.w
	move.l %d2,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	tst.l %d0
	jeq .L3381
	addq.l #1,qp+60
.L3391:
	move.l qp+60,%d0
	cmp.l qp+56.l,%d0
	jne .L3392
	move.l qp+92,%d1
	cmp.l qp+96.l,%d1
	jeq .L3381
	move.l qp+92,%d2
	moveq #16,%d3
	move.w #503,%d4
	move.l qp+88,%d0
	pea 10.w
	pea -56(%fp)
	move.b %d0,-49(%fp)
	move.b %d3,-50(%fp)
	move.w %d4,-48(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3381
	move.l %d2,qp+96
.L3381:
	tst.l st
	jeq .L3374
.L3380:
	mov3q.l #1,%d5
	cmp.l 1094562388.l,%d5
	jne .L3374
	tst.l st+968
	jeq .L3374
	tst.l rui_quiet
	jne .L3374
	move.l pmo+64,%d2
	tst.l qp+100
	jeq .L3374
	move.w #11521,%d7
	move.l #-260222380,%d6
	move.l %d6,-56(%fp)
	move.w %d7,-52(%fp)
	cmp.l pmo+124.l,%d2
	jeq .L3394
	move.l pmo+11636,%d1
	cmp.l %d2,%d1
	jeq .L3395
	cmp.l pmo+11640.l,%d2
	jeq .L3395
	move.l %d2,pmo+11640
.L3394:
	move.l pmo+16,%d2
	cmp.l pmo+128.l,%d2
	jeq .L3374
	move.l st+8,%d0
	moveq #19,%d1
	sub.l pmo+132,%d0
	cmp.l %d0,%d1
	jcc .L3374
	move.w #759,%a1
	moveq #16,%d3
	lea pmo+123,%a0
	move.b (%a0),-49(%fp)
	pea 10.w
	pea -56(%fp)
	move.w %a1,-48(%fp)
	move.b %d3,-50(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3374
	lea st+8,%a4
	move.l %d2,pmo+128
	move.l (%a4),pmo+132
.L3374:
	jsr rui_offs
	move.l lm+12,%a5
	cmp.l lm+4.l,%a5
	jeq .L3403
	lea lm+4,%a0
	move.l (%a0),lm+12
	jsr lm_out
	clr.l lm+16
	clr.l lm+32
.L3403:
	lea lm,%a0
	move.l lm+8,%a1
	cmp.l (%a0),%a1
	jeq .L3404
	move.l st+8,%d2
	move.l %d2,%a4
	lea (60,%a4),%a4
	move.l (%a0),lm+8
	move.l %a4,lm+24
	tst.l lm+16
	jeq .L3405
	tst.l lm+40
	jeq .L3406
	move.l %d2,%d0
	moveq #99,%d1
	sub.l lm+180,%d0
	cmp.l %d0,%d1
	jcc .L3406
.L3405:
	move.l icl+16,%d0
	move.l #1074920186,%d3
	move.l -66650100,%d1
	mov3q.l #1,lm+16
	add.l icl+20,%d0
	clr.l lm+32
	clr.l lm+28
	mov3q.l #1,lm+36
	add.l icl+44,%d0
	addq.l #1,lm+92
	move.l %d0,lm+184
	cmp.l 1073742588.l,%d3
	jne .L3407
	move.l #1073742864,%d4
	cmp.l 1073741952.l,%d4
	jeq .L3408
.L3407:
	mov3q.l #1,%d0
.L3409:
	move.l #lmw+32,%d6
	move.l %d6,lmw
	move.l %d1,lmw+4
	move.l %d1,lmw+12
	move.l 1100784300,%a0
	lea lmw+8,%a1
	lea lmw+16,%a4
	lea lmw+20,%a5
	move.l (%a1),lm+52
	move.l (%a4),lm+56
	move.l %d1,lm+44
	move.l (%a5),lm+60
	lea st+328,%a1
	move.l %d0,lm+40
	move.l %d2,lm+180
	clr.l lmw+32
	tst.l 1079807120
	sne %d1
	clr.l lmw+36
	clr.l lmw+40
	clr.l lmw+44
	clr.l lmw+48
	clr.l lmw+52
	clr.l lmw+56
	clr.l lmw+60
	move.l %a0,lm+48
	clr.l lm+72
	mvs.b %d1,%d1
	clr.l lm+80
	clr.l lm+84
	clr.l lm+88
	neg.l %d1
	move.l %d1,lm+68
	move.l %a0,lm+100
	move.l (%a1),lm+64
	tst.l %d0
	jne .L3406
	lea lm_svec,%a4
	move.l %a4,1073742644
	move.l %a4,1073741952
	lea lm_avec,%a5
	move.l %a5,1073742588
	mov3q.l #1,lm+20
.L3404:
	tst.l lm+16
	jeq .L3410
.L3406:
	move.l st+8,%d0
	sub.l lm+24,%d0
	jmi .L3411
	jsr lm_out
	clr.l lm+16
.L3627:
	clr.l lm+32
	jra .L3410
.L3395:
	moveq #17,%d0
	moveq #127,%d3
	move.b %d0,-50(%fp)
	move.l pmo,%d0
	cmp.l %d0,%d3
	jcc .L3396
	moveq #127,%d0
.L3396:
	move.b %d0,-49(%fp)
	move.l pmo+4,%d0
	cmp.l #16383,%d0
	jls .L3397
	mvz.w #16383,%d0
.L3397:
	move.l %d0,%d3
	moveq #127,%d4
	and.l %d4,%d0
	lsr.l #7,%d3
	move.b %d3,-48(%fp)
	move.b %d0,-47(%fp)
	move.l pmo+8,%d0
	cmp.l #16383,%d0
	jls .L3398
	mvz.w #16383,%d0
.L3398:
	move.l %d0,%d3
	moveq #127,%d5
	and.l %d5,%d0
	lsr.l #7,%d3
	move.b %d3,-46(%fp)
	move.b %d0,-45(%fp)
	move.l pmo+12,%d0
	cmp.l %d0,%d5
	jcc .L3399
	moveq #127,%d0
.L3399:
	move.b %d0,-44(%fp)
	tst.l pmo+52
	jeq .L3453
	move.l 1100784300,%d3
	sub.l pmo+108,%d3
	cmp.l #1499,%d3
	sls %d3
	neg.l %d3
.L3400:
	move.l 1100784300,%d0
	sub.l pmo+112,%d0
	lsr.l #1,%d0
	jeq .L3454
	cmp.l %d2,%d1
	seq %d1
	neg.l %d1
	add.l %d1,%d1
.L3401:
	tst.b hook_gate+6.l
	sne %d0
	moveq #127,%d7
	neg.l %d0
	lsl.l #2,%d0
	or.l %d3,%d0
	or.l %d1,%d0
	move.b %d0,-43(%fp)
	move.l pmo+10096,%d0
	cmp.l %d0,%d7
	jcc .L3402
	moveq #127,%d0
.L3402:
	pea -41(%fp)
	move.b %d0,-42(%fp)
	jsr lf2_status
	moveq #-9,%d0
	pea 20.w
	pea -56(%fp)
	move.b %d0,-37(%fp)
	jsr send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L3374
	move.l %d2,pmo+124
	jra .L3394
.L3453:
	clr.b %d3
	jra .L3400
.L3454:
	moveq #2,%d1
	jra .L3401
.L3408:
	move.l #1073742864,%d5
	cmp.l 1073742644.l,%d5
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L3409
.L3411:
	move.l lm+72,%d0
	move.l -66650100,%d2
	tst.l %d0
	jeq .L3412
	move.l %d2,%d1
	sub.l lm+76,%d1
	cmp.l lm+80.l,%d1
	jls .L3412
	move.l %d1,lm+80
.L3412:
	addq.l #1,%d0
	move.l rin,%d1
	move.l %d0,lm+72
	move.l %d2,lm+76
	move.l 1100784300,%d0
	tst.l %d1
	jeq .L3413
	move.w #450,%a0
	sub.l %d1,%a0
	move.l %d0,%d1
	sub.l lm+100,%d1
	cmp.l %a0,%d1
	jcs .L3413
	mov3q.l #1,lm+84
.L3413:
	move.l %d0,lm+100
	tst.l 1079807120
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	cmp.l lm+68.l,%d0
	jeq .L3414
	mov3q.l #1,lm+88
.L3414:
	move.l 1100784300,%d0
	sub.l lm+48,%d0
	cmp.l #749,%d0
	jls .L3415
	lea lmw,%a0
	move.l (%a0),%a3
	tst.l 1079807120
	sne %d4
	mvs.b %d4,%d4
	neg.l %d4
	tst.l lm+20
	jeq .L3416
	cmp.l #lmw+32,%a3
	jne .L3455
	move.l #lmw+48,%d0
.L3417:
	move.l %d0,(%a0)
	move.l 12(%a3),%d0
	or.l lm+36,%d0
	jne .L3416
	jsr lm_out
	mov3q.l #2,lm+40
	lea st+8,%a0
	move.l (%a0),lm+180
.L3416:
	move.l 1100784300,%d0
	move.l %d0,%d6
	sub.l lm+48,%d6
	move.l %d2,%d5
	move.l %d0,lm+48
	sub.l lm+44,%d5
	cmp.l #47999,%d6
	shi %d3
	move.l %d2,lm+44
	mvs.b %d3,%d3
	tst.l lm+88
	jne .L3456
	cmp.l lm+68.l,%d4
	sne %d1
	mvs.b %d1,%d1
	neg.l %d1
	add.l %d1,%d1
.L3418:
	tst.l lm+36
	sne %d0
	tst.l lm+84
	sne %d2
	move.l lm+40,%d7
	mvs.b %d0,%d0
	mvs.b %d2,%d2
	neg.l %d0
	neg.l %d2
	lsl.l #3,%d0
	lsl.l #2,%d2
	or.l %d2,%d0
	or.l %d4,%d0
	or.l %d1,%d0
	mov3q.l #1,%d1
	cmp.l %d7,%d1
	jne .L3419
	moveq #16,%d2
	clr.l %d7
	or.l %d2,%d0
.L3420:
	tst.l icl_info+4
	sne %d2
	move.l icl+12,%a2
	moveq #9,%d1
	move.l icl+16,%a0
	or.l %d3,%d5
	add.l icl+20,%a0
	add.l icl+44,%a0
	mvs.b %d2,%d2
	neg.l %d2
	lsl.l %d1,%d2
	tst.l %a2
	sne %d1
	mvs.b %d1,%d1
	neg.l %d1
	lsl.l #7,%d1
	or.l %d2,%d1
	mov3q.l #2,%d2
	move.l %d1,%a1
	cmp.l %a2,%d2
	seq %d1
	moveq #10,%d2
	lea lm_w,%a2
	mvs.b %d1,%d1
	neg.l %d1
	lsl.l %d2,%d1
	move.l %a1,%d2
	or.l %d1,%d2
	cmp.l #15000,%d6
	shi %d1
	mvs.b %d1,%d1
	neg.l %d1
	lsl.l #6,%d1
	or.l %d1,%d2
	cmp.l lm+184.l,%a0
	sne %d1
	move.l %a0,lm+184
	mvs.b %d1,%d1
	neg.l %d1
	lsl.l #8,%d1
	or.l %d1,%d2
	or.l %d7,%d2
	or.l %d0,%d2
	move.l lm+28,%d0
	move.l %d0,%d7
	addq.l #1,%d7
	move.l %d7,lm+28
	move.l %d0,-(%sp)
	pea lm+113
	jsr (%a2)
	move.l %d2,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l %d6,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	lea (28,%sp),%sp
	move.l 12(%a3),(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l %d3,%d1
	or.l (%a3),%d1
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l 4(%a3),-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l 8(%a3),-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	lea (32,%sp),%sp
	move.l lmw+8,%a0
	move.l lmw+16,%d2
	move.l %d2,%d1
	sub.l lm+56,%d1
	move.l lm+52,%a1
	move.l %d2,lm+56
	move.l %a0,%d2
	sub.l %a1,%d2
	move.l %a0,lm+52
	cmp.l %d2,%d1
	jls .L3457
	sub.l %a0,%d1
	add.l %a1,%d1
.L3421:
	move.l #-260222380,%d2
	or.l %d3,%d1
	moveq #13,%d5
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l lmw+20,%d1
	move.l %d1,%a0
	sub.l lm+60,%a0
	move.l %d1,lm+60
	move.l %a0,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l lm+72,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	or.l lm+80,%d3
	move.l %d3,-(%sp)
	move.l #755064834,%d3
	move.l %d0,-(%sp)
	jsr (%a2)
	lea (28,%sp),%sp
	move.l st+328,%d1
	move.l %d1,%a0
	sub.l lm+64,%a0
	move.l %d1,lm+64
	move.l %a0,(%sp)
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	move.l %d0,%a0
	move.b #-9,(%a0)+
	move.b %d5,lm+112
	move.l %d2,lm+104
	sub.l #lm+104,%a0
	move.l %d3,lm+108
	move.l %a0,lm+32
	clr.l (%a3)
	clr.l 4(%a3)
	clr.l 8(%a3)
	clr.l 12(%a3)
	move.l %d4,lm+68
	clr.l lm+72
	clr.l lm+80
	clr.l lm+84
	clr.l lm+88
	clr.l lm+36
.L3415:
	move.l lm+32,%d0
	tst.l %d0
	jeq .L3410
	move.l %d0,-(%sp)
	pea lm+104
	jsr lm_send
	addq.l #8,%sp
	tst.l %d0
	jne .L3627
.L3410:
	move.l icl+8,%d6
	lea icl,%a0
	cmp.l (%a0),%d6
	jeq .L3422
	move.l (%a0),icl+8
	move.l icl+4,%d4
	move.l %d4,%d2
	and.l #254,%d2
	move.l %d4,%d3
	mvz.b %d3,%d3
	tst.l %d2
	jne .L3423
	move.l %d4,%d5
	lsr.l #8,%d5
#APP
| 6315 "rui.c" 1
	move.w %sr,%d7
  move.w #0x2700,%sr
| 0 "" 2
#NO_APP
	move.l -66650100,%d6
	tst.l %d5
	jeq .L3458
	lea icl_cv1,%a1
.L3424:
	move.l %d3,%d1
#APP
| 6292 "rui.c" 1
	jsr icl_apply
| 0 "" 2
#NO_APP
	move.l -66650100,%d0
#APP
| 6319 "rui.c" 1
	move.w %d7,%sr
| 0 "" 2
#NO_APP
	sub.l %d6,%d0
	move.l %d0,icl+28
	tst.l %d3
	jne .L3425
	clr.l icl+12
	addq.l #1,icl+20
.L3433:
	clr.l %d2
	jra .L3426
.L3455:
	move.l #lmw+32,%d0
	jra .L3417
.L3456:
	mov3q.l #2,%d1
	jra .L3418
.L3419:
	mov3q.l #2,%d1
	cmp.l %d7,%d1
	seq %d7
	mvs.b %d7,%d7
	neg.l %d7
	lsl.l #5,%d7
	jra .L3420
.L3457:
	clr.l %d1
	jra .L3421
.L3458:
	lea icl_cv,%a1
	jra .L3424
.L3425:
	addq.l #1,%d5
	move.l %d5,icl+12
	addq.l #1,icl+16
.L3426:
	move.l icl+24,%d0
	move.l %d0,%d5
	addq.l #1,%d5
	move.l %d3,icl+40
	move.l %d0,-56(%fp)
	move.l icl_info+4,%d0
	move.l %d5,icl+24
	tst.l %d0
	jeq .L3461
	tst.l icl_info+8
	jeq .L3462
	moveq #15,%d1
.L3436:
	move.l %d1,-52(%fp)
	move.l icl+12,%d1
	lea icl+16,%a0
	lea icl+20,%a1
	move.l %d1,-48(%fp)
	lea icl_info,%a4
	subq.l #2,%d1
	move.l (%a0),-44(%fp)
	move.l (%a1),-40(%fp)
	move.l (%a4),-36(%fp)
	tst.l %d1
	jne .L3437
	move.l icl_info+8,%d0
.L3437:
	move.l %d0,-32(%fp)
	move.l icl+60,%d0
	mov3q.l #2,%d6
	move.l %d4,-28(%fp)
	cmp.l %d3,%d6
	jeq .L3438
	subq.l #3,%d3
	tst.l %d3
	jeq .L3463
	clr.l %d2
.L3438:
	move.l %d2,-24(%fp)
	move.l #755065857,%d1
	moveq #14,%d2
	lea icl+28,%a0
	move.l (%a0),-20(%fp)
	lea icl+48,%a1
	lea icl+52,%a4
	lea icl+56,%a5
	move.l %d0,-4(%fp)
	move.l #-260222380,%d0
	move.l (%a1),-16(%fp)
	move.l (%a4),-12(%fp)
	move.l (%a5),-8(%fp)
	move.l %d0,icl+64
	move.l %d1,icl+68
	lea (-56,%fp),%a2
	lea icl+73,%a0
	lea lm_w,%a3
	move.b %d2,icl+72
	clr.l %d2
.L3439:
	move.l (%a2)+,-(%sp)
	move.l %a0,-(%sp)
	moveq #14,%d3
	jsr (%a3)
	addq.l #1,%d2
	addq.l #8,%sp
	move.l %d0,%a0
	cmp.l %d2,%d3
	jne .L3439
	move.b #-9,(%a0)+
	sub.l #icl+64,%a0
	move.l %a0,icl+32
.L3422:
	move.l icl+32,%d0
	tst.l %d0
	jeq .L3440
	move.l %d0,-(%sp)
	pea icl+64
	jsr lm_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L3440
	clr.l icl+32
	addq.l #1,icl+36
.L3440:
	jsr sw_tick
	jsr fxo_tick
	jsr vo_tick
	jsr prf_tick
	move.l -66650100,%d0
	move.l -68(%fp),-(%sp)
	sub.l -64(%fp),%d0
	move.l %d0,-(%sp)
	jsr ui_account
	movem.l -116(%fp),#15612
	addq.l #8,%sp
	unlk %fp
	rts
.L3423:
	mov3q.l #2,%d7
	cmp.l %d3,%d7
	jne .L3427
	moveq #64,%d1
#APP
| 6266 "rui.c" 1
	jsr icl_probe
| 0 "" 2
#NO_APP
	move.l %d0,%d2
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jcc .L3459
	moveq #10,%d1
	move.l iclp+12,%d0
	lsr.l %d1,%d0
	and.l #65280,%d0
.L3428:
	or.l %d2,%d0
	mov3q.l #1,%d5
	move.l %d0,icl+48
	cmp.l %d2,%d5
	jeq .L3429
	mov3q.l #4,%d6
	cmp.l %d2,%d6
	jeq .L3429
	clr.l icl+56
.L3430:
	clr.l %d0
.L3432:
	move.l %d0,icl+52
.L3435:
	addq.l #1,icl+44
	jra .L3426
.L3459:
	clr.l %d0
	jra .L3428
.L3429:
	lea iclp+20,%a0
	mov3q.l #1,%d0
	move.l (%a0),icl+56
	cmp.l %d2,%d0
	jne .L3430
	move.l iclp+24,%d0
	jra .L3432
.L3427:
	mov3q.l #3,%d1
	cmp.l %d3,%d1
	jne .L3433
	tst.l icl+12
	jne .L3460
#APP
| 6260 "rui.c" 1
	jsr icl_spa
| 0 "" 2
#NO_APP
	bset #16,%d0
.L3434:
	move.l icl+12,%d2
	move.l %d0,icl+60
	tst.l %d2
	jeq .L3435
	jra .L3433
.L3460:
	moveq #2,%d0
	swap %d0
	jra .L3434
.L3461:
	clr.l %d1
	jra .L3436
.L3462:
	mov3q.l #7,%d1
	jra .L3436
.L3463:
	move.l %d0,%d2
	jra .L3438
.L3356:
	move.l st+8,%d0
	tst.b pj+204.l
	jeq .L3441
	sub.l pj+196,%d0
	clr.l %d1
	moveq #19,%d6
	cmp.l %d0,%d6
	jcc .L3361
.L3362:
	move.l %d1,%a0
	add.l #1081903571,%a0
	tst.b (%a0)
	jeq .L3357
	addq.l #1,%d1
	moveq #15,%d0
	cmp.l %d1,%d0
	jne .L3362
	jra .L3357
	.size	rui_tick, .-rui_tick
	.text
.LC8:
	.string	"%s"
	.text
	.align	2
	.globl	rui_draw
	.type	rui_draw, @function
rui_draw:
	lea (-256,%sp),%sp
	movem.l #31996,(%sp)
	move.l 1100784300,%d1
	move.l 260(%sp),%a3
	move.l -66650100,%d2
	move.l st+1082,%d0
	move.l 16(%a3),%a6
	move.l %d1,64(%sp)
	move.l %d2,68(%sp)
	tst.l %d0
	jeq .L3629
	sub.l st+8,%d0
	tst.l %d0
	jgt .L3630
.L3629:
	clr.l 56(%sp)
.L3631:
	move.l 16(%a3),%d3
	move.l %d3,48(%sp)
	tst.l st+4
	jne .L3633
	tst.l st+972
	jne .L3634
	tst.b sv+8.l
	jne .L3634
	tst.l 56(%sp)
	jeq .L3636
	jra .L3669
.L3630:
	move.l %a6,%d0
	add.l #566,%d0
	lea (6,%a6),%a0
	lea (116,%sp),%a1
.L3632:
	move.b 1(%a0),(%a1)
	addq.l #8,%a0
	move.b -8(%a0),1(%a1)
	addq.l #2,%a1
	cmp.l %a0,%d0
	jne .L3632
	mov3q.l #1,56(%sp)
	jra .L3631
.L3633:
	tst.l st+1058
	jne .L3636
	move.l commits,%d2
	cmp.l st+24.l,%d2
	jne .L3638
	move.l 48(%sp),%a0
	move.l %a0,%d0
	add.l #1024,%d0
.L3639:
	clr.l (%a0)+
	cmp.l %a0,%d0
	jne .L3639
	move.l %d2,st+20
.L3640:
	tst.l 56(%sp)
	jeq .L3636
	tst.l st+4
	jne .L3664
	tst.l st+972
	jne .L3665
.L3669:
	tst.b sv+8.l
	jne .L3665
.L3636:
	tst.l ms+188
	jeq .L3667
	move.l st+4,%d0
	or.l st+972,%d0
	jne .L3667
	move.l #1098791068,-(%sp)
	jsr 1074207612
	addq.l #4,%sp
	lea (6,%a6),%a0
	move.l %d0,%a1
	mvz.w 6(%a1),%d1
	lea (566,%a6),%a6
.L3668:
	move.b (%a0),%d0
	mov3q.l #1,%d6
	st %d4
	addq.l #8,%a0
	or.l %d6,%d0
	move.b %d4,-7(%a0)
	move.b %d0,-8(%a0)
	cmp.l %a6,%a0
	jne .L3668
	pea ms+192
	moveq #62,%d7
	pea .LC8
	pea ms+192
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	sub.l %d1,%d7
	move.l %d7,-(%sp)
	mov3q.l #2,-(%sp)
	move.l %a1,-(%sp)
	move.l %a3,-(%sp)
	jsr 1074205920
	lea (36,%sp),%sp
	addq.l #1,st+352
.L3667:
	movem.l (%sp),#31996
	move.l -66650100,%d0
	move.l 64(%sp),%a0
	sub.l 68(%sp),%d0
	move.l %a0,264(%sp)
	move.l %d0,260(%sp)
	lea (256,%sp),%sp
	jra ui_account
.L3634:
	move.l commits,%d2
.L3638:
	cmp.l st+340.l,%d2
	jne .L3641
	tst.l st+344
	jeq .L3642
.L3641:
	move.l -66650100,%d4
	lea copy32,%a2
	move.l %d4,72(%sp)
	move.l sh_seq,%d4
	btst #0,%d4
	jne .L3643
	pea 256.w
	pea shadow
	pea comp_in
	jsr (%a2)
	pea 704.w
	pea txt_sh
	pea txt_tl
	jsr (%a2)
	lea (24,%sp),%sp
	cmp.l sh_seq.l,%d4
	jne .L3643
	pea 256.w
	pea comp_in
	pea comp
	jsr (%a2)
	lea (12,%sp),%sp
	tst.l st+872
	jne .L3644
	clr.l -(%sp)
	pea comp
	pea 64.w
	pea 128.w
	pea st+872
	jsr 1074198978
	lea (20,%sp),%sp
.L3644:
	lea txt_tl,%a2
	clr.l %d5
.L3657:
	tst.b 4(%a2)
	jeq .L3645
	lea st+408,%a0
	clr.l %d6
	move.l %a0,60(%sp)
	move.l %a2,%d4
	addq.l #8,%d4
	lea st+552,%a0
.L3656:
	move.l 60(%sp),%a1
	addq.l #4,60(%sp)
	tst.l (%a1)+
	jeq .L3647
	mvz.b (%a0),%d0
	cmp.l %d0,%d5
	jne .L3647
	lea st+472,%a5
	sub.l %a1,%a1
	mvz.b (%a5,%d6.l),%d4
	mvz.b 5(%a0),%d1
	lea (6,%a0),%a4
.L3649:
	cmp.l %d1,%a1
	jlt .L3650
	move.b 4(%a0),%d0
	lea (80,%sp),%a4
	add.l %d1,%a4
	btst #1,%d0
	jeq .L3670
	move.l %d4,%d0
	add.l #-64,%d0
	move.l %d0,52(%sp)
	tst.l %d0
	jle .L3652
	move.b #43,(%a4)
	addq.l #1,%d1
	lea (80,%sp),%a4
	add.l %d1,%a4
.L3671:
	sub.l %a1,%a1
	jra .L3651
.L3650:
	lea (%a4,%a1.l),%a5
	move.b (%a5),80(%sp,%a1.l)
	addq.l #1,%a1
	jra .L3649
.L3652:
	tst.l 52(%sp)
	jeq .L3671
	move.b #45,(%a4)
	moveq #64,%d3
	mov3q.l #1,%a1
	sub.l %d4,%d3
	move.l %d3,52(%sp)
.L3651:
	lea (76,%sp),%a5
	clr.l %d4
.L3654:
	move.l 52(%sp),%d7
	moveq #10,%d0
	addq.l #1,%d4
	rems.l %d0,%d3:%d7
	divs.l %d0,%d7
	move.l %d7,52(%sp)
	move.l %d3,%d7
	add.l #48,%d7
	move.b %d7,(%a5)
	tst.l 52(%sp)
	jeq .L3653
	addq.l #1,%a5
	mov3q.l #4,%d7
	cmp.l %d4,%d7
	jne .L3654
.L3653:
	add.l %a1,%a4
	move.l %d4,%d0
.L3655:
	subq.l #1,%d0
	move.b 76(%sp,%d0.l),(%a4)+
	tst.l %d0
	jne .L3655
	mvz.w #256,%d0
	add.l %sp,%d0
	add.l %d1,%d0
	add.l %d4,%d0
	add.l %d0,%a1
	clr.b %d0
	move.l %sp,%d4
	add.l #80,%d4
	move.b %d0,-176(%a1)
.L3647:
	addq.l #1,%d6
	lea (20,%a0),%a0
	moveq #16,%d1
	cmp.l %d6,%d1
	jne .L3656
	mvz.b 2(%a2),%d0
	lsl.l #3,%d0
	add.l #1098790940,%d0
	move.l %d0,-(%sp)
	jsr 1074207612
	addq.l #4,%sp
	moveq #64,%d1
	move.l %d0,%a0
	mvz.w 6(%a0),%d0
	sub.l %d0,%d1
	mvz.b 1(%a2),%d0
	sub.l %d0,%d1
	mvz.w 4(%a0),%d0
	cmp.l %d1,%d0
	jgt .L3645
	move.b 3(%a2),%d0
	move.l %d4,-(%sp)
	pea .LC8
	move.l %d4,-(%sp)
	mov3q.l #1,%d3
	move.l %d0,%d4
	lsr.l #2,%d4
	and.l %d4,%d3
	mov3q.l #3,%d4
	and.l %d0,%d4
	move.l %d3,-(%sp)
	move.l %d4,-(%sp)
	move.l %d1,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	pea st+872
	jsr 1074205920
	lea (36,%sp),%sp
	addq.l #1,st+352
.L3645:
	addq.l #1,%d5
	lea (44,%a2),%a2
	moveq #64,%d6
	cmp.l %d5,%d6
	jne .L3657
	move.l -66650100,%d0
	move.l %d2,st+340
	addq.l #1,st+348
	sub.l 72(%sp),%d0
	add.l %d0,st+356
	cmp.l st+360.l,%d0
	jls .L3658
	move.l %d0,st+360
.L3658:
	clr.l st+344
.L3642:
	pea 256.w
	pea comp
	move.l 56(%sp),-(%sp)
	jsr copy32
	lea (12,%sp),%sp
	cmp.l st+20.l,%d2
	jeq .L3659
	move.l -66650100,%d0
	addq.l #1,st+308
	sub.l t_commit,%d0
	add.l %d0,st+304
	cmp.l st+312.l,%d0
	jls .L3659
	move.l %d0,st+312
.L3659:
	move.l st+388,%d1
	tst.l %d1
	jeq .L3660
	cmp.l st+392.l,%d2
	jeq .L3660
	move.l -66650100,%d0
	sub.l %d1,%d0
	add.l %d0,st+396
	addq.l #1,st+400
	cmp.l st+404.l,%d0
	jls .L3661
	move.l %d0,st+404
.L3661:
	clr.l st+388
.L3660:
	move.l st+368,%d1
	tst.l %d1
	jeq .L3662
	move.l -66650100,%d0
	sub.l %d1,%d0
	add.l %d0,st+372
	addq.l #1,st+376
	cmp.l st+380.l,%d0
	jls .L3663
	move.l %d0,st+380
.L3663:
	clr.l st+368
.L3662:
	move.l %d2,st+20
	move.l -66650100,%d0
	move.l %d0,st+56
	sub.l t_commit,%d0
	addq.l #1,st+28
	move.l %d0,st+60
	jra .L3640
.L3670:
	move.l %d4,52(%sp)
	jra .L3671
.L3643:
	pea 256.w
	pea comp
	move.l 56(%sp),-(%sp)
	addq.l #1,st+32
	jsr (%a2)
	lea (12,%sp),%sp
	jra .L3640
.L3664:
	tst.l st+1058
	jne .L3636
.L3665:
	move.l %a6,%d2
	add.l #566,%d2
	lea (116,%sp),%a1
	lea (6,%a6),%a0
.L3666:
	move.b (%a1),1(%a0)
	move.b (%a0),%d0
	moveq #-2,%d7
	mov3q.l #1,%d3
	addq.l #2,%a1
	addq.l #8,%a0
	move.b -1(%a1),%d1
	and.l %d7,%d0
	and.l %d3,%d1
	or.l %d1,%d0
	move.b %d0,-8(%a0)
	cmp.l %d2,%a0
	jne .L3666
	jra .L3636
	.size	rui_draw, .-rui_draw
	.align	2
	.globl	rui_key
	.type	rui_key, @function
rui_key:
	lea (-92,%sp),%sp
	movem.l #31996,(%sp)
	move.l 1100784300,%d1
	move.l -66650100,%d2
	move.l 100(%sp),%a4
	move.l %d1,52(%sp)
	move.l %d2,56(%sp)
	move.l 12(%a4),%d5
	move.l %d5,%d2
	mvz.b %d2,%d2
	mov3q.l #1,%d1
	and.l 16(%a4),%d1
	move.l 96(%sp),%a3
	cmp.l #178,%d2
	jne .L3696
	cmp.l ed+216.l,%d1
	jeq .L3696
	move.l %d1,ed+216
	mov3q.l #1,ed+220
.L3696:
	move.l 16(%a4),%d0
	move.l %d1,%d3
	lsl.l #8,%d3
	lea st,%a2
	lsl.l #8,%d0
	and.l #65024,%d0
	or.l %d3,%d0
	or.l %d2,%d0
	move.l %d0,st+72
	tst.l %d1
	jne .L3697
	move.l ms+16,%a0
	tst.l %a0
	jeq .L3698
	move.l %a0,%d0
	add.l #13,%d0
	cmp.l %d2,%d0
	jne .L3698
	pea 127.w
	pea -1(%a0)
	clr.l -(%sp)
	jsr ms_ev
	jsr ms_acc_drop
	clr.l ms+16
	clr.l ms+60
	lea (12,%sp),%sp
.L3698:
	move.l ms+20,%d0
	tst.l %d0
	jeq .L3699
	add.l #13,%d0
	cmp.l %d2,%d0
	jne .L3699
	clr.l ms+20
.L3699:
	cmp.l #132,%d2
	jne .L3700
	tst.l ms+4
	jeq .L3701
	clr.l ms+4
	tst.l ms+8
	jeq .L3701
	mov3q.l #1,-(%sp)
	move.l %a4,-(%sp)
	move.l %a3,-(%sp)
	clr.l ms+8
	addq.l #1,ms+220
	jsr (ms_stock_key.constprop.0)
	lea (12,%sp),%sp
.L3706:
	clr.l %d7
.L3702:
	move.l -66650100,%d0
	move.l 52(%sp),-(%sp)
	sub.l 60(%sp),%d0
	move.l %d0,-(%sp)
	jsr ui_account
	move.l %d7,%d0
	movem.l 8(%sp),#31996
	lea (100,%sp),%sp
	rts
.L3700:
	moveq #66,%d4
	cmp.l %d2,%d4
	jne .L3703
	tst.b k44+20.l
	jeq .L3704
	clr.b %d6
	move.b %d6,k44+20
	tst.b k44+22.l
	jeq .L3704
	moveq #2,%d0
	move.w %d0,k44+22
.L3704:
	clr.l u46
	tst.b u46+48.l
	jeq .L3701
	clr.b %d1
	move.b %d1,u46+48
.L3709:
	mov3q.l #1,%d7
	jra .L3702
.L3703:
	cmp.l #134,%d2
	jne .L3705
	clr.l tk
	tst.l tk+8
	jeq .L3701
	move.l st+248,%d0
	clr.l tk+8
	btst #6,%d0
	jeq .L3706
	moveq #-65,%d4
	and.l %d0,%d4
	move.l %d4,st+248
	tst.l st+4
	jeq .L3706
.L4074:
	clr.l -(%sp)
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
.L4057:
	addq.l #8,%sp
	jra .L3706
.L3705:
	move.l %d2,%d0
	add.l #-68,%d0
	lsr.l #1,%d0
	jne .L3701
	moveq #31,%d1
	mov3q.l #1,%d0
	and.l %d5,%d1
	lsl.l %d1,%d0
	and.l st+208,%d0
	tst.l %d0
	jeq .L3707
	move.l st+200,%d3
	move.l %d3,%d4
	move.l st+220,%d1
	move.l %d1,%d0
	and.l #2097152,%d0
	and.l #786432,%d4
	or.l %d4,%d0
	jeq .L3708
	addq.l #1,nk+16
.L3708:
	and.l #-786433,%d3
	bclr #21,%d1
	move.l %d3,st+200
	move.l %d1,st+220
.L3707:
	moveq #69,%d0
	cmp.l %d2,%d0
	jne .L3701
	tst.l nk
	jeq .L3701
	moveq #-33,%d1
	and.l %d1,st+240
	clr.l nk
	tst.l st+4
	jeq .L3709
	mov3q.l #1,-(%sp)
	pea 69.w
	lea queue_key,%a2
	jsr (%a2)
	clr.l -(%sp)
	pea 69.w
	jsr (%a2)
	jsr flush
.L4060:
	lea (16,%sp),%sp
	jra .L3709
.L3701:
	moveq #31,%d6
	mov3q.l #1,%d3
	and.l %d6,%d5
	move.l %d2,%d1
	lsr.l #5,%d1
	move.l %d3,%d0
	move.l %d1,%a0
	lea (66,%a0),%a0
	lsl.l %d5,%d0
	move.l (%a2,%a0.l*4),%d4
	move.l %d4,%d5
	and.l %d0,%d5
	tst.l %d5
	jeq .L3710
	not.l %d0
	and.l %d4,%d0
	move.l %d0,(%a2,%a0.l*4)
	jra .L3709
.L3710:
	move.l %d2,%d4
	mov3q.l #5,%d5
	add.l #-64,%d4
	cmp.l %d4,%d5
	jcs .L3711
	move.l ls+32,%d5
	btst %d4,%d5
	jeq .L3711
	move.l %d3,%d0
	lsl.l %d4,%d0
	move.l ls+36,%d1
	not.l %d0
	and.l %d0,%d5
	move.l %d5,ls+32
	btst %d4,%d1
	jeq .L3709
	and.l %d1,%d0
	move.l %d0,ls+36
.L4072:
	clr.l -(%sp)
.L4061:
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
	jra .L4058
.L3711:
	move.l %d1,%a1
	move.l %d0,%d4
	lea (121,%a1),%a1
	lea sq,%a0
	move.l (%a0,%a1.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L3712
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a0,%a1.l*4)
	jra .L4072
.L3712:
	move.l %d1,%a0
	move.l %d0,%d4
	lea (50,%a0),%a0
	move.l (%a2,%a0.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L3713
	not.l %d0
	and.l %d3,%d0
	move.l %d2,%d1
	mov3q.l #7,%d6
	add.l #-112,%d1
	move.l %d0,(%a2,%a0.l*4)
	cmp.l %d1,%d6
	jcs .L3706
	tst.l st
	jeq .L3706
	lea ux,%a0
	move.l (%a0),%d3
	btst %d1,%d3
	jeq .L3706
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a0)
	jra .L4074
.L3713:
	move.l %d1,%a0
	move.l %d0,%d4
	lea (226,%a0),%a0
	move.l (%a2,%a0.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L3714
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a2,%a0.l*4)
	move.l st+4,%d0
	or.l sq+408,%d0
	jeq .L3706
	jra .L4074
.L3714:
	add.l #58,%d1
	move.l %d0,%d4
	move.l (%a2,%d1.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L3706
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a2,%d1.l*4)
	tst.l st+4
	jeq .L3709
	clr.l -(%sp)
	move.l %d2,-(%sp)
	jsr queue_key
.L4058:
	addq.l #8,%sp
	jra .L3709
.L3697:
	moveq #31,%d1
	mov3q.l #1,%d3
	and.l %d5,%d1
	move.l %d2,%d0
	lsr.l #5,%d0
	move.l %d0,%a6
	add.l #66,%d0
	move.l (%a2,%d0.l*4),%d0
	lsl.l %d1,%d3
	move.l %d0,%d1
	and.l %d3,%d1
	tst.l %d1
	jne .L3709
	move.l %a6,%d1
	add.l #58,%d1
	move.l (%a2,%d1.l*4),%d1
	and.l %d3,%d1
	tst.l %d1
	jne .L3709
	lea (121,%a6),%a0
	lea sq,%a5
	move.l %d3,%d1
	and.l (%a5,%a0.l*4),%d1
	move.l %a0,44(%sp)
	tst.l %d1
	jne .L3709
	move.l %a6,%d4
	move.l %d3,%d1
	add.l #50,%d4
	and.l (%a2,%d4.l*4),%d1
	tst.l %d1
	jne .L3706
	move.l %a6,%d1
	add.l #226,%d1
	move.l (%a2,%d1.l*4),%d1
	and.l %d3,%d1
	tst.l %d1
	jne .L3706
	cmp.l #132,%d2
	jne .L3715
	tst.l ms+8
	jne .L3709
.L3715:
	move.l ms+16,%a0
	tst.l %a0
	jeq .L3716
	move.l %d5,%d7
	and.l #240,%d7
	tst.l %d7
	jne .L3716
	or.l %d3,%d0
	move.l %d0,st+264
	moveq #11,%d0
	cmp.l %d2,%d0
	jcs .L3709
	move.l %d2,-(%sp)
	pea -1(%a0)
	mov3q.l #2,-(%sp)
	jsr ms_ev
	addq.l #1,ms+236
	jsr ms_send
.L4063:
	lea (12,%sp),%sp
	jra .L3709
.L3716:
	move.l %d1,48(%sp)
	jsr ms_stock_ok
	move.l 48(%sp),%d1
	move.l %d0,%d7
	tst.l %d0
	jeq .L3717
	cmp.l #132,%d2
	jne .L3718
	move.l st+216,%d0
	mov3q.l #1,%d6
	or.l st+248,%d0
	or.l st+920,%d0
	move.l %d0,%a0
	and.l %d6,%d0
	move.l %a0,%d6
	btst #0,%d6
	jne .L3717
	lea st+8,%a0
	move.l (%a0),ms+12
	mov3q.l #1,ms+4
	mov3q.l #1,ms+8
	move.l %a3,ms+24
	lea ms+28,%a0
.L3719:
	lea (%a4,%d0.l),%a1
	moveq #32,%d1
	move.l (%a1),(%a0,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L3719
	addq.l #1,ms+216
	jra .L3702
.L3718:
	move.l %d2,%d0
	mov3q.l #1,%d6
	add.l #-14,%d0
	cmp.l %d0,%d6
	jcs .L3717
	tst.l ms+4
	jeq .L3717
	tst.l ms+8
	jeq .L3720
	clr.l ms+8
.L3721:
	pea 127.w
	moveq #16,%d5
	move.l %d0,-(%sp)
	add.l #-13,%d2
	mov3q.l #1,-(%sp)
	move.l %d2,ms+16
	clr.l ms+60
	or.l %d5,st+280
	or.l %d3,st+264
	addq.l #1,ms+232
	jsr ms_ev
	jsr ms_send
	lea (12,%sp),%sp
	jra .L3702
.L3720:
	move.l st+216,%d1
	btst #4,%d1
	jeq .L3721
	moveq #-17,%d4
	and.l %d1,%d4
	clr.l -(%sp)
	move.l %a4,-(%sp)
	move.l %a3,-(%sp)
	move.l %d0,60(%sp)
	move.l %d4,st+216
	jsr (ms_stock_key.constprop.0)
	lea (12,%sp),%sp
	addq.l #1,ms+252
	move.l 48(%sp),%d0
	jra .L3721
.L3717:
	tst.l ms+8
	jeq .L3723
	mov3q.l #1,-(%sp)
	moveq #16,%d6
	pea ms+28
	move.l %a3,-(%sp)
	move.l %d1,60(%sp)
	clr.l ms+8
	addq.l #1,ms+228
	jsr (ms_stock_key.constprop.0)
	or.l %d6,st+216
	lea (12,%sp),%sp
	move.l 48(%sp),%d1
.L3723:
	move.l st+4,%d0
	tst.l %d0
	jeq .L3724
	tst.l st+1058
	jne .L3724
	tst.l ms
	jeq .L3724
	move.l %d5,%d7
	and.l #240,%d7
	tst.l %d7
	jne .L3724
	move.l %d2,%a1
	mov3q.l #1,%d6
	move.l ms+20,%a0
	lea (-14,%a1),%a1
	cmp.l %a1,%d6
	jcs .L3725
	tst.l %a0
	jne .L3724
	move.l st+248,%d7
	or.l st+920,%d7
	btst #4,%d7
	jne .L3726
.L3724:
	tst.l nk
	jeq .L3728
	move.l %d2,%a0
	mov3q.l #1,%d6
	lea (-18,%a0),%a0
	cmp.l %a0,%d6
	jcc .L3731
	cmp.l #181,%d2
	jne .L3730
.L3731:
	lea (%a4,%d1.l),%a0
	moveq #32,%d0
	move.l (%a0),60(%sp,%d1.l)
	addq.l #4,%d1
	cmp.l %d1,%d0
	jne .L3731
	moveq #69,%d1
	mov3q.l #1,%d2
	or.l %d2,76(%sp)
	moveq #-33,%d5
	and.l %d5,st+240
	or.l %d0,st+208
	clr.l nk
	addq.l #1,nk+4
	move.b %d1,75(%sp)
	pea 60(%sp)
	move.l %a3,-(%sp)
	jsr 1074397898
	or.l %d3,(%a2,%d4.l*4)
	jra .L4057
.L3725:
	tst.l %a0
	jeq .L3724
	moveq #11,%d6
	cmp.l %d2,%d6
	jcs .L3724
.L3727:
	or.l %d3,st+232
	addq.l #1,ms+256
	addq.l #1,st+936
.L4059:
	mov3q.l #1,-(%sp)
	jra .L4061
.L3726:
	move.l %d2,%a0
	lea (-13,%a0),%a0
	move.l %a0,ms+20
	jra .L3727
.L3730:
	clr.l nk
	addq.l #1,nk+8
	tst.l %d0
	jeq .L3728
	mov3q.l #1,-(%sp)
	pea 69.w
	jsr queue_key
	jsr flush
	addq.l #8,%sp
.L3728:
	moveq #66,%d6
	move.l st+4,%d4
	cmp.l %d2,%d6
	jne .L3732
	tst.l %d4
	jeq .L3733
	tst.l st+1058
	jne .L3734
.L3733:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jne .L3734
	move.w #256,%a0
	lea st+8,%a1
	move.l (%a1),k44
	move.w %a0,k44+20
.L3734:
	lea st+8,%a0
	move.l (%a0),u46+4
	tst.l sq+408
	jeq .L4069
	tst.l %d4
	jeq .L3737
	tst.l st+1058
	jeq .L4053
.L4069:
	mov3q.l #2,%d7
	jra .L3786
.L3732:
	cmp.l #128,%d2
	jne .L3735
	lea masks,%a0
	moveq #64,%d7
	move.l (%a0),nk+20
.L3786:
	tst.l st+4
	jeq .L3799
	cmp.l #132,%d2
	jne .L3800
	move.l st+216,%d1
	move.l %d1,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jeq .L3800
	moveq #16,%d5
	or.l %d1,%d5
	move.l %d5,st+216
	tst.l st+1058
	jne .L3801
	lea st+8,%a0
	mov3q.l #1,st+1058
	clr.l st+1062
	move.l (%a0),st+1066
	addq.l #1,st+1070
.L3801:
	moveq #1,%d0
	move.l 32(%a3),%a0
	move.b %d0,32(%a0)
	jra .L3706
.L4053:
	move.l sq+484,%d1
	move.l st+232,%d0
.L3739:
	or.l %d1,%d0
	tst.w %d0
	jeq .L4069
	moveq #1,%d0
	clr.b %d1
	addq.l #1,u46+32
	move.b %d0,u46+48
	move.b %d1,k44+20
	jra .L3709
.L3737:
	move.l sq+484,%d1
	clr.l %d0
	jra .L3739
.L3735:
	moveq #68,%d6
	cmp.l %d2,%d6
	jne .L3740
	move.l tk,%d0
	or.l u46,%d0
	jeq .L3741
	tst.l %d4
	jeq .L3741
	addq.l #1,tk+4
.L4068:
	mov3q.l #4,%d7
	jra .L3786
.L3741:
	move.l st+216,%d0
	moveq #64,%d1
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d0,%d1
	move.l %d1,%a1
	btst #6,%d0
	jne .L3743
	move.l st+240,%d0
	move.l st+208,%a0
	move.l %a0,%d1
	move.l st+912,%d7
	or.l %d0,%d1
	or.l %d7,%d1
	move.w %d1,%ccr
	jeq .L3744
	tst.b u46+48.l
	jeq .L3745
.L3744:
	move.l st+8,%d1
	mov3q.l #2,%d6
	sub.l u46+4,%d1
	cmp.l %d1,%d6
	jcc .L3746
.L3743:
	moveq #16,%d0
	or.l %d0,st+272
	tst.l %a1
	jne .L3747
	moveq #1,%d1
	addq.l #1,u46+20
	addq.l #1,u46+16
	move.b %d1,k44+21
.L3747:
	tst.l %d4
	jeq .L3748
	tst.b k44+22.l
	jeq .L3749
	tst.b k44+26.l
	jne .L3749
	tst.l %a1
	jne .L3749
	clr.l -(%sp)
.L4077:
	jsr (report_mode.constprop.0)
	jra .L4071
.L3749:
	mov3q.l #3,-(%sp)
	move.l 32(%a3),-(%sp)
	jsr leave
	jra .L4058
.L3748:
	clr.l -(%sp)
.L4065:
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	jra .L4063
.L3746:
	move.l %a0,%d4
	move.w %d4,%ccr
	jeq .L3750
.L3745:
	or.l %d7,%d0
	move.w %d0,%ccr
	jeq .L3750
	tst.b u46+48.l
	jeq .L4068
.L3750:
	addq.l #1,u46+40
	jra .L4068
.L3740:
	moveq #53,%d6
	cmp.l %d2,%d6
	jne .L3751
	move.l st+208,%d0
	mov3q.l #4,%d7
	or.l st+240,%d0
	or.l st+912,%d0
	and.l %d0,%d7
	move.w %d0,%ccr
	jeq .L3752
	tst.b u46+48.l
	jeq .L3753
.L3752:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #6,%d0
	jne .L3753
	jsr lp_ok
	tst.l %d0
	jeq .L3753
	moveq #1,%d0
	mov3q.l #1,u46
	move.b %d0,k44+21
.L4070:
	moveq #-11,%d7
	jra .L3786
.L3753:
	move.l st+216,%d0
	move.l st+248,%a1
	move.l st+920,%a0
	btst #6,%d0
	jne .L3755
	move.l %a1,%d6
	move.l %a0,%d1
	or.l %d6,%d1
	moveq #64,%d6
	and.l %d6,%d1
	or.l %d1,%d7
	jne .L3756
	tst.b u46+48.l
	jeq .L4070
.L3757:
	moveq #1,%d1
	mov3q.l #1,u46
	addq.l #1,u46+16
	move.b %d1,k44+21
	jra .L3755
.L3756:
	tst.l %d1
	jeq .L3757
.L3755:
	move.l %a1,%d5
	move.l %a0,%d6
	or.l %d5,%d0
	moveq #32,%d2
	swap %d2
	or.l %d6,%d0
	or.l %d2,st+268
	btst #6,%d0
	jeq .L3758
	mov3q.l #1,tk
.L3758:
	clr.l st+1038
	tst.l %d4
	jeq .L3759
	mov3q.l #1,-(%sp)
	jsr (report_mode.constprop.0)
	addq.l #1,st+998
.L4071:
	jsr flush
.L4064:
	addq.l #4,%sp
	jra .L3709
.L3759:
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	addq.l #1,st+994
	jra .L4063
.L3751:
	moveq #16,%d0
	cmp.l %d2,%d0
	jne .L3736
	move.l st+216,%d1
	move.l st+248,%a1
	move.l st+920,%a0
	btst #6,%d1
	jne .L3760
	move.l %a0,%d6
	move.l %a1,%d7
	or.l %d6,%d7
	moveq #64,%d0
	mov3q.l #4,%d6
	and.l %d0,%d7
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	and.l %d6,%d0
	or.l %d7,%d0
	jne .L3761
	tst.b u46+48.l
	jne .L3762
	moveq #-48,%d7
	jra .L3786
.L3761:
	tst.l %d7
	jne .L3760
.L3762:
	moveq #1,%d0
	mov3q.l #1,u46
	addq.l #1,u46+16
	move.b %d0,k44+21
.L3760:
	move.l %a1,%d5
	move.l %a0,%d6
	or.l %d5,%d1
	moveq #1,%d2
	swap %d2
	or.l %d6,%d1
	or.l %d2,st+264
	btst #6,%d1
	jeq .L3764
	mov3q.l #1,tk
.L3764:
	clr.l st+1038
	tst.l %d4
	jeq .L3765
	mov3q.l #2,-(%sp)
.L4078:
	jsr (report_mode.constprop.0)
	addq.l #1,st+1078
	jra .L4071
.L3765:
	mov3q.l #2,-(%sp)
.L4066:
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	addq.l #1,st+1074
	jra .L4063
.L3736:
	moveq #52,%d0
	cmp.l %d2,%d0
	jne .L3738
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L3766
	tst.b u46+48.l
	jeq .L3767
.L3766:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #6,%d0
	jeq .L3768
.L3767:
	moveq #-12,%d7
	jra .L3786
.L3768:
	tst.l sq+408
	jeq .L3770
	tst.w sq+486.l
	jne .L3767
.L3770:
	tst.w st+202.l
	jne .L3767
	moveq #1,%d1
	moveq #16,%d2
	swap %d2
	mov3q.l #1,u46
	addq.l #1,u46+16
	addq.l #1,u46+44
	clr.l st+1038
	move.b %d1,k44+21
	or.l %d2,st+268
	tst.l %d4
	jeq .L3771
	mov3q.l #3,-(%sp)
	jra .L4078
.L3771:
	mov3q.l #3,-(%sp)
	jra .L4066
.L3738:
	moveq #51,%d6
	cmp.l %d2,%d6
	jne .L3742
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L3772
	tst.b u46+48.l
	jeq .L3773
.L3772:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #6,%d0
	jne .L3773
	tst.l sq+408
	jeq .L3774
	tst.w sq+486.l
	jne .L3773
.L3774:
	tst.w st+202.l
	jne .L3773
	moveq #1,%d0
	moveq #8,%d1
	swap %d1
	mov3q.l #1,u46
	addq.l #1,u46+16
	clr.l st+1038
	move.b %d0,k44+21
	or.l %d1,st+268
	tst.l %d4
	jeq .L3775
	mov3q.l #4,-(%sp)
	jra .L4077
.L3775:
	mov3q.l #4,-(%sp)
	jra .L4065
.L3742:
	moveq #48,%d6
	cmp.l %d2,%d6
	jne .L3754
	move.l st+216,%d1
	move.l st+248,%d7
	move.l st+920,%a1
	btst #6,%d1
	jne .L3776
	move.l %a1,%d0
	moveq #64,%d6
	or.l %d7,%d0
	and.l %d0,%d6
	move.l st+208,%d0
	or.l st+240,%d0
	move.l %d6,%a0
	mov3q.l #4,%d6
	or.l st+912,%d0
	and.l %d6,%d0
	move.l %a0,%d6
	or.l %d6,%d0
	jne .L3777
	tst.b u46+48.l
	jne .L3778
	moveq #-16,%d7
	jra .L3786
.L3777:
	tst.l %a0
	jne .L3776
.L3778:
	moveq #1,%d0
	mov3q.l #1,u46
	addq.l #1,u46+16
	move.b %d0,k44+21
.L3776:
	move.l #1093765506,%a0
	moveq #11,%d2
	mvz.b (%a0),%d0
	cmp.l %d0,%d2
	jcs .L3866
	move.b (%a0),%d0
	add.l #16,%d0
.L3779:
	or.l %d7,%d1
	moveq #1,%d5
	swap %d5
	move.l %a1,%d6
	or.l %d6,%d1
	or.l %d5,st+268
	btst #6,%d1
	jeq .L3780
	mov3q.l #1,tk
.L3780:
	tst.l %d4
	jeq .L3781
	tst.l st+1038
	jeq .L3782
	mov3q.l #3,-(%sp)
	move.l 32(%a3),-(%sp)
	jsr leave
	addq.l #1,st+1050
	jra .L4058
.L3866:
	moveq #16,%d0
	jra .L3779
.L3782:
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	jsr (report_mode.constprop.0)
	mov3q.l #1,st+1038
	addq.l #1,st+1046
	jra .L4071
.L3781:
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	mov3q.l #1,st+1038
	addq.l #1,st+1042
	jra .L4063
.L3754:
	moveq #13,%d0
	cmp.l %d2,%d0
	jcs .L3763
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L3783
	tst.b u46+48.l
	jeq .L3784
.L3783:
	or.l %d3,st+264
	tst.l %d4
	jeq .L3785
	clr.l -(%sp)
	jsr lp_other
	addq.l #4,%sp
.L3785:
	addq.l #1,%d2
	move.l %d2,dp
	addq.l #1,dp+4
.L4067:
	tst.b k44+22.l
	jne .L3709
	moveq #1,%d1
	move.b %d1,k44+21
	jra .L3709
.L3784:
	move.l %d2,%d7
	add.l #-64,%d7
	jra .L3786
.L3763:
	move.l %d2,%d7
	mov3q.l #1,%d6
	add.l #-64,%d7
	cmp.l %d7,%d6
	jcs .L3769
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jne .L3786
	tst.l fk_claim
	jeq .L3788
	move.b ls,%d0
	move.b u46+48,%d1
	or.l %d1,%d0
	tst.b %d0
	jne .L3788
	move.l st+216,%d0
	moveq #65,%d1
	or.l st+972,%d4
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d1,%d0
	or.l %d0,%d4
	jne .L3788
	tst.l sq+408
	jeq .L3789
	tst.w sq+486.l
	jne .L3788
.L3789:
	tst.w st+202.l
	jne .L3788
	move.l sv+88,-(%sp)
	jsr overlay
	addq.l #4,%sp
	or.l ov_list,%d0
	jne .L3788
	or.l %d3,st+272
	moveq #64,%d4
	cmp.l %d2,%d4
	jne .L3867
	moveq #15,%d0
.L3790:
	lea fk,%a0
	addq.l #1,(%a0,%d7.l*4)
	move.l %d0,dp
	addq.l #1,dp+4
	jra .L4067
.L3867:
	moveq #16,%d0
	jra .L3790
.L3788:
	addq.l #1,fk+8
	jra .L3786
.L3773:
	moveq #-13,%d7
	jra .L3786
.L3769:
	moveq #49,%d6
	cmp.l %d2,%d6
	jne .L3786
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L3792
	tst.b u46+48.l
	jeq .L3793
.L3792:
	or.l st+972,%d4
	jne .L3793
	tst.l sq+408
	jeq .L3794
	tst.w sq+486.l
	jne .L3793
.L3794:
	move.l st+200,%d4
	mvz.w %d4,%d4
	tst.l %d4
	jne .L3793
	move.b 1093765506,%d1
	moveq #11,%d0
	mvz.b %d1,%d2
	cmp.l %d2,%d0
	jlt .L3795
	moveq #127,%d0
	ext.w %d1
	and.l -2147457096,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d4
.L3795:
	moveq #1,%d1
	addq.l #1,u46+24
	addq.l #1,u46+16
	move.b %d1,k44+21
	tst.b ls.l
	jeq .L3796
	mov3q.l #4,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L3796:
	clr.l u46+8
	moveq #11,%d5
	cmp.l %d2,%d5
	jlt .L3797
	move.l %d4,-(%sp)
	jsr ls_banked
	addq.l #4,%sp
	tst.l %d0
	jne .L3798
	moveq #45,%d6
	cmp.l %d4,%d6
	jeq .L3798
	moveq #43,%d0
	cmp.l %d4,%d0
	jne .L3797
.L3798:
	move.l %d4,-(%sp)
	move.l %d2,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L3797
	mov3q.l #1,%d2
	or.l st+8,%d2
	move.l %d4,u46+12
	move.l %d2,u46+8
.L3797:
	moveq #2,%d4
	swap %d4
	or.l %d4,st+204
	jra .L3706
.L3793:
	moveq #-15,%d7
	jra .L3786
.L3799:
	tst.b ls.l
	jeq .L3802
	mov3q.l #5,%d1
	cmp.l %d7,%d1
	jcs .L3803
	move.l st+216,%d0
	mov3q.l #1,%d3
	lsl.l %d7,%d3
	mov3q.l #1,%d4
	or.l st+920,%d0
	lea flush,%a2
	moveq #68,%d5
	or.l %d3,ls+32
	or.l st+248,%d0
	and.l %d4,%d0
	cmp.l %d2,%d5
	jne .L3804
	tst.l ls+40
	jne .L3805
	tst.l %d0
	jeq .L3806
	lea st+8,%a0
	lea ls_in_gen,%a1
	move.l (%a0),ls+48
	move.l (%a1),ls+52
	clr.l -(%sp)
	mov3q.l #1,ls+40
	clr.l ls+44
	mov3q.l #3,-(%sp)
	addq.l #1,ls+56
	jsr ls_queue
.L4073:
	jsr (%a2)
	jra .L4058
.L3804:
	moveq #69,%d1
	cmp.l %d2,%d1
	jne .L3805
	tst.l %d0
	jeq .L3807
	move.b ls+2,%d1
	add.l #-40,%d1
	mvz.b %d1,%d1
	lsr.l #1,%d1
	jne .L3805
.L3807:
	tst.l ls+40
	jeq .L3868
.L3805:
	move.l %d0,%a0
	pea 1(%a0)
	or.l %d3,ls+36
	move.l %d2,-(%sp)
	addq.l #1,ls+92
	jsr queue_key
	jra .L4073
.L3806:
	move.l 1100949720,%a3
	move.l %a3,%d0
	clr.l ls+68
	clr.l ls+64
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L3809
	jsr sq_grid
	tst.l %d0
	jeq .L3809
	lea (348,%a3),%a0
	move.l (%a0),ls+64
	lea (344,%a3),%a3
	move.l (%a3),ls+68
.L3809:
	mvz.b ls+1,%d0
	lea st+8,%a1
	move.l (%a1),ls+76
	move.l %d0,ls+72
	moveq #1,%d0
.L3808:
	mov3q.l #3,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	jsr ls_close
.L4062:
	jsr (%a2)
	jra .L4064
.L3868:
	moveq #2,%d0
	jra .L3808
.L3803:
	move.l %d5,%d0
	and.l #240,%d0
	tst.l %d0
	jeq .L3802
	cmp.l #128,%d2
	jeq .L3802
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-80,%d0
	cmp.l %d0,%d1
	jcc .L3802
	add.l #-64,%d0
	moveq #11,%d4
	cmp.l %d0,%d4
	jcc .L3802
	mov3q.l #4,-(%sp)
	jsr ls_close
	addq.l #4,%sp
	tst.l st+4
	jne .L3800
.L3802:
	move.b ls,%d4
	move.l st+972,%d0
	tst.b %d4
	jne .L3810
	moveq #68,%d6
	cmp.l %d2,%d6
	jne .L3810
	tst.l %d0
	jne .L3811
	move.l ls+28,%d0
	mov3q.l #4,%d1
	addq.l #2,%d0
	cmp.l %d0,%d1
	jcs .L3800
	tst.b sv.l
	jeq .L3812
	tst.b sv+8.l
	jeq .L3812
	tst.b sv+3.l
	jne .L3812
	mvz.b sv+1,%d1
	mvz.b 1093765506,%d0
	cmp.l %d1,%d0
	jne .L3812
	mvz.b sv+2,%d7
	move.l %d7,-(%sp)
	jsr ls_banked
	addq.l #4,%sp
	tst.l %d0
	jne .L3813
	moveq #45,%d6
	cmp.l %d7,%d6
	jeq .L3813
	moveq #43,%d0
	cmp.l %d7,%d0
	jeq .L3813
.L3812:
	jsr ls_p13
	tst.l %d0
	jeq .L3800
.L3813:
	tst.l sq+408
	jeq .L3814
	tst.w sq+486.l
	jne .L3800
.L3814:
	move.l st+216,%d0
	or.l st+920,%d0
	or.l st+248,%d0
	btst #0,%d0
	jeq .L3800
	lea flush,%a2
	tst.l ms
	jeq .L3815
	tst.l ms+16
	jeq .L3815
	addq.l #1,ms+248
	pea .LC7
	jsr ms_say
	moveq #16,%d1
	or.l %d1,st+272
	jra .L4062
.L3815:
	jsr ls_p13
	tst.l %d0
	jeq .L3816
	moveq #46,%d2
	move.w #3076,%d4
	move.b 1093765506,%d0
	move.b %d2,ls+2
	move.w %d4,ls+128
	move.b %d0,ls+1
	mvz.b %d0,%d0
	addq.l #1,%d0
	move.l %d0,ls_smpl
.L3817:
	moveq #1,%d5
	lea st+8,%a0
	move.l (%a0),ls+130
	clr.l -(%sp)
	mov3q.l #1,-(%sp)
	lea ls_queue,%a3
	addq.l #1,ls+80
	move.b %d5,ls
	addq.l #1,ls+134
	jsr (%a3)
	mov3q.l #1,ls+40
	clr.l ls+44
	lea st+8,%a1
	lea ls_in_gen,%a0
	move.l (%a1),ls+48
	move.l (%a0),ls+52
	mov3q.l #6,-(%sp)
	mov3q.l #3,-(%sp)
	addq.l #1,ls+56
	jsr (%a3)
	moveq #16,%d0
	or.l %d0,st+272
	jsr (%a2)
	jra .L4060
.L3816:
	mvz.b sv+2,%d0
	lea sv+1,%a0
	moveq #45,%d1
	move.w (%a0),ls+1
	cmp.l %d0,%d1
	jeq .L3870
	moveq #43,%d2
	cmp.l %d0,%d2
	jne .L3818
.L3870:
	moveq #10,%d4
.L3818:
	move.b %d4,ls+128
	clr.b %d4
	move.b %d4,ls+129
	jra .L3817
.L3800:
	move.l st+4,%d0
	tst.l sq+408
	jeq .L3819
	tst.l %d0
	jeq .L3820
	tst.l st+1058
	jne .L3821
.L3820:
	move.l %d2,%d1
	mov3q.l #2,%d4
	add.l #-80,%d1
	cmp.l %d1,%d4
	jcs .L3822
	move.l st+920,%d1
	move.l st+248,%a0
	move.l %a0,%d6
	move.l st+208,%d7
	or.l st+216,%d1
	or.l st+240,%d7
	or.l %d6,%d1
	btst #0,%d1
	jeq .L3823
	move.l sq+484,%d4
	tst.l %d0
	jeq .L3871
	move.l st+232,%d1
.L3824:
	or.l %d4,%d1
	moveq #16,%d6
	and.l sq+500,%d6
	mvz.w %d1,%d1
	or.l %d6,%d1
	jne .L3826
	tst.l %d0
	jeq .L3823
	move.l %a0,%d1
	btst #4,%d1
	jne .L3826
.L3823:
	move.l %d7,%d1
	or.l st+912,%d1
	move.w %d1,%ccr
	jeq .L3828
	tst.b u46+48.l
	jeq .L3829
.L3828:
	move.l sq+484,%d4
	tst.l %d0
	jeq .L3872
	move.l st+232,%d1
.L3830:
	or.l %d4,%d1
	tst.w %d1
	jeq .L3829
.L3826:
	or.l st+912,%d7
	move.w %d7,%ccr
	jeq .L3831
	tst.b u46+48.l
	jeq .L3832
.L3831:
	addq.l #1,u46+36
.L3832:
	tst.l %d0
	jeq .L3833
	move.l st+232,%d0
.L3833:
	or.l %d0,%d4
	move.l %d4,%d1
	mvz.w %d1,%d1
	tst.w %d4
	jeq .L3834
	moveq #80,%d4
	cmp.l %d2,%d4
	jeq .L3873
	moveq #82,%d5
	cmp.l %d2,%d5
	jne .L3874
	moveq #14,%d0
.L3835:
	mvs.b 1079807236,%d2
	or.l %d3,st+272
	move.l %d2,-(%sp)
	move.l %d1,-(%sp)
	mov3q.l #1,-(%sp)
	mov3q.l #1,-(%sp)
	move.l %d0,-(%sp)
	jsr ed_queue_pat
	lea (20,%sp),%sp
	jra .L3709
.L3871:
	clr.l %d1
	jra .L3824
.L3872:
	clr.l %d1
	jra .L3830
.L3834:
	moveq #80,%d6
	cmp.l %d2,%d6
	jeq .L3875
	moveq #82,%d0
	cmp.l %d2,%d0
	jne .L3876
	moveq #10,%d0
	jra .L3835
.L3873:
	moveq #13,%d0
	jra .L3835
.L3874:
	moveq #15,%d0
	jra .L3835
.L3875:
	moveq #9,%d0
	jra .L3835
.L3876:
	moveq #11,%d0
	jra .L3835
.L3865:
	cmp.l #132,%d2
	jne .L3836
	move.l st+216,%d0
	move.l %d0,%d1
	or.l st+920,%d1
	btst #0,%d1
	jeq .L3836
	moveq #16,%d4
	or.l %d0,%d4
	addq.l #1,ed+212
	move.l %d4,st+216
	jra .L3706
.L3837:
	move.l %d5,%d0
	and.l #240,%d0
	tst.l %d0
	jeq .L3839
	and.l #251,%d5
	cmp.l #128,%d5
	jeq .L3839
	moveq #48,%d6
	cmp.l %d2,%d6
	jne .L3840
.L3839:
	move.l %d2,-(%sp)
	move.l %a3,-(%sp)
	jsr pick_key
	addq.l #8,%sp
	tst.l %d0
	jne .L3840
	lea sq,%a0
	addq.l #1,sq+460
	cmp.l #128,%d2
	jne .L3841
	mov3q.l #1,%d0
	or.l %d0,st+920
.L3842:
	mov3q.l #1,-(%sp)
	cmp.l #128,%d2
	sne %d7
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
	addq.l #8,%sp
.L4076:
	mvs.b %d7,%d7
	neg.l %d7
	jra .L3702
.L3841:
	lea (121,%a6),%a6
	or.l %d3,(%a0,%a6.l*4)
	jra .L3842
.L3847:
	move.l %d2,%d0
	add.l #-66,%d0
	lsr.l #1,%d0
	jne .L3850
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jeq .L3849
	move.l masks,%d5
	cmp.l nk+20.l,%d5
	jeq .L3848
.L3849:
	move.l %d2,-(%sp)
	move.l %a3,-(%sp)
	jsr pick_key
	addq.l #8,%sp
	tst.l %d0
	jne .L3855
	move.l %d2,%d0
	mov3q.l #2,%d6
	add.l #-80,%d0
	cmp.l %d0,%d6
	jcc .L3856
	cmp.l #181,%d2
	jne .L3857
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jeq .L3858
.L3857:
	move.l %d2,-(%sp)
	jsr (key_owner.part.0)
	addq.l #4,%sp
	move.l %d0,%d7
	tst.l %d0
	jne .L4055
.L3858:
	addq.l #1,st+940
	jra .L3843
.L3851:
	addq.l #1,nk+24
	jra .L3852
.L3877:
	mov3q.l #1,%d0
	jra .L3853
.L4055:
	addq.l #1,st+936
	mov3q.l #2,%d1
	cmp.l %d0,%d1
	jne .L3860
	lea (226,%a6),%a6
.L4075:
	or.l %d3,(%a2,%a6.l*4)
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
	mov3q.l #2,%d2
	addq.l #8,%sp
	cmp.l %d7,%d2
	sne %d7
	jra .L4076
.L3860:
	lea (58,%a6),%a6
	jra .L4075
.L3810:
	tst.l %d0
	jeq .L3800
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-80,%d0
	cmp.l %d0,%d1
	jcc .L3800
	add.l #-64,%d0
	moveq #11,%d4
	cmp.l %d0,%d4
	jcc .L3800
.L3811:
	mov3q.l #4,-(%sp)
	move.l 32(%a3),-(%sp)
	jsr splash_end
	addq.l #8,%sp
	mov3q.l #5,%d6
	cmp.l %d7,%d6
	jcs .L3800
	or.l %d3,st+272
	jra .L3709
.L3846:
	moveq #69,%d0
	cmp.l %d2,%d0
	jeq .L3858
.L3855:
	add.l #-80,%d2
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jcs .L3858
.L3856:
	addq.l #1,st+944
.L3843:
	lea (50,%a6),%a6
	or.l %d3,(%a2,%a6.l*4)
	jra .L3706
.L3850:
	moveq #69,%d1
	cmp.l %d2,%d1
	jne .L3849
	pea 69.w
	jsr (key_owner.part.0)
	addq.l #4,%sp
	move.l %d0,%d7
	mov3q.l #1,%d0
	cmp.l %d7,%d0
	jne .L3849
	move.w #8,%a0
	lea st+232,%a1
	clr.l %d1
.L3854:
	tst.l (%a1)+
	jne .L3877
	tst.l 668(%a1)
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L3853:
	or.l %d0,%d1
	subq.l #1,%a0
	tst.l %a0
	jne .L3854
	move.l st+216,%d0
	mov3q.l #1,%d4
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d4,%d0
	or.l %d1,%d0
	jne .L3849
	moveq #32,%d5
	or.l %d5,st+240
	addq.l #1,st+936
	mov3q.l #1,nk
	jra .L3702
.L3829:
	tst.l %d0
	jne .L3844
.L3836:
	tst.w sq+486.l
	jeq .L3837
	move.l %d2,%d0
	mov3q.l #5,%d6
	add.l #-48,%d0
	cmp.l %d0,%d6
	jcc .L3838
	moveq #16,%d0
	cmp.l %d2,%d0
	jeq .L3838
	move.l %d2,%d0
	mov3q.l #1,%d1
	add.l #-68,%d0
	cmp.l %d0,%d1
	jcc .L3838
	add.l #-44,%d0
	lsr.l #3,%d0
	jne .L3837
.L3838:
	move.l 44(%sp),%d5
	addq.l #1,st+1054
	or.l %d3,(%a5,%d5.l*4)
	jra .L4059
.L3819:
	tst.l %d0
	jne .L3821
.L3840:
	tst.b sv.l
	jeq .L3821
	moveq #111,%d1
	cmp.l %d2,%d1
	jcc .L3843
	moveq #119,%d4
	cmp.l %d2,%d4
	jcs .L3821
	move.l %d2,%d1
	mov3q.l #1,%d0
	add.l #-112,%d1
	lsl.l %d1,%d0
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	addq.l #1,ux+4
	or.l %d0,ux
	jsr queue_key
	jsr flush
	or.l %d3,st+212
	jra .L4057
.L3822:
	tst.l %d0
	jeq .L3865
.L3821:
	move.l %d2,%d0
	moveq #11,%d5
	add.l #-144,%d0
	cmp.l %d0,%d5
	jcs .L3844
	moveq #64,%d0
	and.l st+248,%d0
	tst.l %d0
	jeq .L3844
	move.l tk+8,%d0
	tst.l %d0
	jne .L3844
.L3845:
	lea (%a4,%d0.l),%a0
	moveq #32,%d1
	move.l (%a0),60(%sp,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L3845
	moveq #-122,%d4
	mov3q.l #1,%d5
	or.l %d5,76(%sp)
	mov3q.l #1,tk+8
	addq.l #1,tk+12
	move.b %d4,75(%sp)
	pea 60(%sp)
	move.l %a3,-(%sp)
	jsr 1074397898
	addq.l #8,%sp
.L3844:
	tst.l st+4
	jeq .L3843
	tst.l st+1058
	jne .L3846
	moveq #68,%d6
	cmp.l %d2,%d6
	jne .L3847
	move.l st+216,%d0
	mov3q.l #1,%d1
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d1,%d0
	move.l st+232,%d1
	mvz.w %d1,%d1
	or.l %d1,%d0
	jeq .L3849
.L3848:
	addq.l #1,st+936
	moveq #68,%d6
	cmp.l %d2,%d6
	jne .L3851
	addq.l #1,nk+12
.L3852:
	or.l %d3,st+240
	jra .L4059
	.size	rui_key, .-rui_key
	.align	2
	.globl	rui_enc
	.type	rui_enc, @function
rui_enc:
	lea (-72,%sp),%sp
	move.l 80(%sp),%a0
	movem.l #23804,(%sp)
	move.l 1100784300,%d1
	lea (4,%a0),%a1
	move.l (%a1),st+76
	lea (8,%a0),%a1
	move.l (%a1),st+80
	lea (12,%a0),%a1
	move.l %d1,44(%sp)
	move.l (%a1),st+84
	lea (16,%a0),%a1
	move.l (%a1),st+88
	lea st,%a2
	mvz.b 20(%a0),%d0
	move.l -66650100,%d3
	move.l %d0,st+92
	move.l 12(%a0),%a6
	move.l 16(%a0),%d2
	move.l %d3,48(%sp)
	tst.l st+4
	jne .L4080
	tst.l sq+408
	jeq .L4081
	tst.w sq+486.l
	jeq .L4081
	mov3q.l #7,%d0
	cmp.l %a6,%d0
	jcs .L4081
	tst.b 20(%a0)
	jne .L4108
	move.l st+216,%d0
	mov3q.l #1,%d1
	or.l st+920,%d0
	and.l %d1,%d0
.L4082:
	add.l %d2,96(%a2,%a6.l*4)
	move.b %d0,st+160
	addq.l #1,sq+464
	jsr flush
.L4083:
	mov3q.l #1,%d2
	jra .L4086
.L4108:
	mov3q.l #1,%d0
	jra .L4082
.L4081:
	move.l %d2,-(%sp)
	move.l %a6,-(%sp)
	jsr ls_enc
	addq.l #8,%sp
	move.l %d0,%d2
	tst.l %d0
	jne .L4086
	moveq #8,%d3
	cmp.l %a6,%d3
	jne .L4085
	tst.b sv+8.l
	jeq .L4085
	move.l st+8,%a0
	addq.l #1,st+1086
	lea (47,%a0),%a0
	move.l %a0,st+1082
.L4085:
	tst.l st+972
	jeq .L4086
	mov3q.l #5,-(%sp)
	move.l 80(%sp),%a1
	move.l 32(%a1),-(%sp)
	jsr splash_end
	addq.l #8,%sp
.L4086:
	move.l -66650100,%d0
	move.l 44(%sp),-(%sp)
	sub.l 52(%sp),%d0
	move.l %d0,-(%sp)
	jsr ui_account
	move.l %d2,%d0
	movem.l 8(%sp),#23804
	lea (80,%sp),%sp
	rts
.L4080:
	tst.l st+1058
	jeq .L4087
	addq.l #1,st+952
.L4088:
	clr.l %d2
	jra .L4086
.L4087:
	tst.l mask_set
	jeq .L4089
	moveq #15,%d0
	cmp.l %a6,%d0
	jcs .L4090
	move.l mask_enc,%d0
	move.l %a6,%d1
	btst %d1,%d0
	jne .L4089
.L4090:
	addq.l #1,st+952
	moveq #8,%d3
	cmp.l %a6,%d3
	jne .L4088
	move.l st+8,%a0
	addq.l #1,st+1086
	lea (47,%a0),%a0
	move.l %a0,st+1082
	jra .L4088
.L4089:
	addq.l #1,st+948
	tst.b 20(%a0)
	jne .L4109
	move.l st+216,%d0
	mov3q.l #1,%d1
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d1,%d0
.L4092:
	move.b %d0,st+160
	moveq #15,%d3
	cmp.l %a6,%d3
	jcs .L4083
	move.l %a6,%d4
	add.l #24,%d4
	add.l %d2,(%a2,%d4.l*4)
	tst.l st+64
	jne .L4094
	move.l #-66650100,%a0
	move.l (%a0),st+64
.L4094:
	tst.l st+388
	jne .L4095
	move.l #-66650100,%a1
	lea commits,%a0
	move.l (%a1),st+388
	move.l (%a0),st+392
.L4095:
	move.l %a6,%d5
	add.l #122,%d5
	lea bind_gen,%a3
	move.l (%a3,%a6.l*4),%d6
	move.l (%a2,%d5.l*4),%a4
	cmp.l %d6,%a4
	jeq .L4098
	btst #0,%d6
	jne .L4098
	moveq #20,%d0
	move.l %a6,%d3
	muls.l %d0,%d3
	mov3q.l #5,-(%sp)
	lea copy32,%a0
	move.l %d3,%d1
	add.l #bind_in,%d1
	move.l %d1,-(%sp)
	move.l %sp,%d7
	add.l #60,%d7
	move.l %d7,-(%sp)
	move.l %a0,52(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	move.l 40(%sp),%a0
	cmp.l (%a3,%a6.l*4),%d6
	jne .L4098
	move.l %d3,%d0
	move.l %a6,%d1
	add.l #st+552,%d0
	add.l #102,%d1
	tst.l (%a2,%d1.l*4)
	jeq .L4110
	move.l %d0,%a1
	move.b 52(%sp),%d3
	move.b (%a1),%d1
	eor.l %d1,%d3
	tst.b %d3
	seq %d3
	mvs.b %d3,%d3
	neg.l %d3
.L4100:
	mov3q.l #5,-(%sp)
	move.l %d7,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	tst.l %d3
	jne .L4101
	lea (%a2,%a6.l),%a0
	move.b 53(%sp),472(%a0)
.L4101:
	move.l %d6,(%a2,%d5.l*4)
	move.l %d6,%a4
.L4098:
	tst.l %a4
	jeq .L4102
	move.l %a6,%d0
	moveq #20,%d3
	muls.l %d3,%d0
	lea (%a2,%d0.l),%a0
	mvz.b 552(%a0),%d1
	lsr.l #6,%d1
	jne .L4102
	lea (102,%a6),%a1
	add.l #st,%a6
	tst.l (%a2,%a1.l*4)
	jne .L4103
	move.b 553(%a0),472(%a6)
.L4103:
	move.l %d0,%a0
	add.l #st+556,%a0
	move.b (%a0),%d1
	mvz.b 472(%a6),%d3
	btst #0,%d1
	jeq .L4111
	tst.b st+160.l
	jne .L4112
.L4111:
	mov3q.l #1,%d1
.L4104:
	muls.l %d1,%d2
	move.l %d0,%a0
	add.l #st+554,%a0
	mvz.b (%a0),%d1
	add.l %d3,%d2
	cmp.l %d2,%d1
	jle .L4105
	move.l %d1,%d2
.L4105:
	move.l %d0,%a0
	add.l #st+555,%a0
	mvz.b (%a0),%d1
	cmp.l %d2,%d1
	jge .L4106
	move.l %d1,%d2
.L4106:
	move.l %d0,%a0
	add.l #st+553,%a0
	move.b %d2,(%a0)
	move.l 8(%a2),%a0
	addq.l #8,%a0
	move.l %a0,(%a2,%a1.l*4)
	move.b %d2,472(%a6)
	mov3q.l #1,st+344
	addq.l #1,st+364
	tst.l st+368
	jne .L4107
	move.l #-66650100,%a1
	move.l (%a1),st+368
.L4107:
	moveq #1,%d0
	move.l 76(%sp),%a1
	move.l 32(%a1),%a0
	move.b %d0,32(%a0)
.L4102:
	jsr flush
	tst.l (%a2,%d4.l*4)
	jne .L4083
	addq.l #1,st+384
	jra .L4083
.L4109:
	mov3q.l #1,%d0
	jra .L4092
.L4110:
	clr.l %d3
	jra .L4100
.L4112:
	moveq #8,%d1
	jra .L4104
	.size	rui_enc, .-rui_enc
	.align	2
	.globl	pj_write
	.type	pj_write, @function
pj_write:
	move.l 4(%sp),%d0
	move.l 8(%sp),%d1
	cmp.l #1074464814,%d0
	jeq .L4122
	cmp.l #1073958730,%d0
	jeq .L4122
	lea pj_push,%a0
	cmp.l #1074076072,%d0
	jne .L4124
	move.l %d1,-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #5,-(%sp)
.L4137:
	jsr (%a0)
	lea (12,%sp),%sp
.L4122:
	rts
.L4124:
	cmp.l #1074076390,%d0
	jeq .L4125
	cmp.l #1074076276,%d0
	jne .L4126
.L4125:
	move.l %d1,-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #3,-(%sp)
	jra .L4137
.L4126:
	cmp.l #1073959500,%d0
	jne .L4127
	mvz.b pj+137,%d0
	move.l %d1,-(%sp)
	move.l %d0,%a1
	pea -1(%a1)
	mov3q.l #2,-(%sp)
	jra .L4137
.L4127:
	move.l %d1,-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #7,-(%sp)
	jra .L4137
	.size	pj_write, .-pj_write
	.align	2
	.globl	pj_delete
	.type	pj_delete, @function
pj_delete:
	move.l 4(%sp),-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #4,-(%sp)
	jsr pj_push
	lea (12,%sp),%sp
	rts
	.size	pj_delete, .-pj_delete
	.align	2
	.globl	pj_copy
	.type	pj_copy, @function
pj_copy:
	move.l 4(%sp),%d0
	moveq #127,%d1
	cmp.l %d0,%d1
	jcs .L4141
	addq.l #1,%d0
.L4140:
	move.b %d0,pj+137
	rts
.L4141:
	clr.b %d0
	jra .L4140
	.size	pj_copy, .-pj_copy
	.align	2
	.globl	pj_save
	.type	pj_save, @function
pj_save:
	move.l 8(%sp),%d0
	tst.l 4(%sp)
	jeq .L4142
	tst.w %d0
	jmi .L4142
	lsr.l #8,%d0
	move.b 1079807565,%d1
	mvz.b %d0,%d0
	mvs.b %d1,%d1
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	mov3q.l #1,-(%sp)
	jsr pj_push
	lea (12,%sp),%sp
.L4142:
	rts
	.size	pj_save, .-pj_save
	.align	2
	.globl	pj_activate
	.type	pj_activate, @function
pj_activate:
	move.l 4(%sp),%d0
	move.l 8(%sp),%a0
	move.l 12(%sp),%d1
	tst.l %d0
	jlt .L4147
	cmp.l #1074457822,%a0
	jne .L4147
	cmp.l #1074479198,%d1
	jne .L4147
	move.l %d0,12(%sp)
	moveq #10,%d0
	mov3q.l #-1,8(%sp)
	move.l %d0,4(%sp)
	jra pj_push
.L4147:
	rts
	.size	pj_activate, .-pj_activate
	.align	2
	.globl	kt_saved
	.type	kt_saved, @function
kt_saved:
	moveq #127,%d0
	moveq #127,%d1
	and.l 8(%sp),%d0
	move.l %d0,-(%sp)
	move.l 8(%sp),%d0
	cmp.l %d0,%d1
	jge .L4150
	moveq #127,%d0
.L4151:
	move.l %d0,-(%sp)
	pea 65.w
	jsr pj_push
	lea (12,%sp),%sp
	rts
.L4150:
	tst.l %d0
	jge .L4151
	clr.l %d0
	jra .L4151
	.size	kt_saved, .-kt_saved
	.align	2
	.globl	kt_reloaded
	.type	kt_reloaded, @function
kt_reloaded:
	moveq #1,%d0
	addq.l #1,pmo+76
	moveq #127,%d1
	move.b %d0,hook_gate+1
	move.l -2147457096,%d0
	mov3q.l #-1,-(%sp)
	and.l %d0,%d1
	move.l %d1,-(%sp)
	mvz.b 15(%sp),%d0
	move.l %d0,-(%sp)
	jsr pj_push
	lea (12,%sp),%sp
	rts
	.size	kt_reloaded, .-kt_reloaded
	.align	2
	.globl	lf2_isr
	.type	lf2_isr, @function
lf2_isr:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	tst.b lf2+2.l
	jeq .L4154
	move.l lf2+8,%d0
	cmp.l lf2+4.l,%d0
	jne .L4154
	moveq #127,%d0
	and.l -2147457096,%d0
	cmp.l lf2+12.l,%d0
	jne .L4154
	mvz.b fxg+1,%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L4154
	move.l lf2_rm+8,%d2
	tst.l %d2
	jeq .L4154
	cmp.l lf2+16.l,%d2
	jne .L4154
	tst.l lf2_rm+12
	jne .L4154
	move.b lf2+3,%d0
	moveq #9,%d1
	and.l %d1,%d0
	tst.b %d0
	jeq .L4155
.L4154:
	jsr lf2_pre
	move.l %d0,%d2
	tst.l %d0
	jeq .L4153
.L4155:
	lea lf2+80,%a1
	move.l %d2,%d1
.L4158:
	btst #0,%d1
	jeq .L4157
	mvz.w (%a1),%d0
	add.l %d0,%d0
	move.l %d0,%a0
	add.l #-2147420300,%a0
	move.w (%a0),2(%a1)
.L4157:
	lsr.l #1,%d1
	addq.l #4,%a1
	tst.l %d1
	jne .L4158
#APP
| 8520 "rui.c" 1
	move.l %macsr,%d3
| 0 "" 2
#NO_APP
	move.l 12(%sp),-(%sp)
	jsr lf2_code+28
#APP
| 8523 "rui.c" 1
	move.l %d3,%macsr
| 0 "" 2
#NO_APP
	lea lf2+82,%a0
	addq.l #4,%sp
.L4160:
	btst #0,%d2
	jeq .L4159
	mvz.w -2(%a0),%d0
	move.w (%a0),%d1
	add.l %d0,%d0
	move.l %d0,%a1
	add.l #-2147420300,%a1
	move.w (%a1),%d0
	sub.l %d1,%d0
	move.w %d0,(%a0)
.L4159:
	lsr.l #1,%d2
	addq.l #4,%a0
	tst.l %d2
	jne .L4160
	move.l #1100784300,%a0
	move.l (%a0),lf2+20
	addq.l #1,lf2+24
.L4153:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
	.size	lf2_isr, .-lf2_isr
	.align	2
	.globl	lf2_tpost
	.type	lf2_tpost, @function
lf2_tpost:
	lea (-40,%sp),%sp
	movem.l #19580,(%sp)
	move.l lf2_k,%d2
	pea 50.w
	lea lf2_op,%a3
	move.l %d2,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	pea 10.w
	move.l %d2,-(%sp)
	move.l %d0,%a6
	jsr (%a3)
	addq.l #8,%sp
	mov3q.l #2,-(%sp)
	move.l %d2,-(%sp)
	move.l %d0,%a2
	jsr (%a3)
	addq.l #8,%sp
	move.l %d0,%a0
	move.l lf2+20,%d0
	cmp.l 1100784300.l,%d0
	jne .L4182
	tst.l lf2+24
	jeq .L4182
	mvz.b fxg+1,%d1
	subq.l #1,%d1
	tst.l %d1
	jeq .L4182
	addq.l #1,lf2+60
.L4182:
	move.b lf2+3,%d1
	btst #1,%d1
	jeq .L4183
	cmp.l 1100784300.l,%d0
	jne .L4183
	tst.l lf2+24
	jeq .L4183
	move.l lf2+76,%d1
	tst.l %d1
	jne .L4184
	move.l lf2_rm+8,%d1
.L4184:
	lea lf2_st,%a3
	clr.l %d2
	clr.l %d4
	clr.l %d3
	sub.l %a6,%a3
.L4185:
	tst.l %d1
	jne .L4189
	move.l (%a2),%a1
	cmp.l lf2_rm.l,%a1
	jne .L4198
	move.l (%a0),%d0
	cmp.l lf2_rm+4.l,%d0
	sne %d1
	mvs.b %d1,%d1
	neg.l %d1
	or.l %d4,%d1
.L4190:
	addq.l #1,lf2+132
	tst.l %d3
	jeq .L4191
	addq.l #1,lf2+136
.L4192:
	tst.l lf2+144
	jne .L4183
	move.l #1100784300,%a1
	move.l (%a1),lf2+144
.L4183:
	move.b lf2+3,%d0
	move.w %d0,%ccr
	jne .L4181
	move.l lf2+148,%d1
	move.l (%a2),32(%sp)
	move.l (%a0),36(%sp)
	tst.l %d1
	jne .L4194
	move.l #-2128831035,%d1
.L4194:
	sub.l %a0,%a0
.L4195:
	mvz.b (%a6,%a0.l),%d0
	addq.l #1,%a0
	eor.l %d0,%d1
	move.l #16777619,%d0
	muls.l %d0,%d1
	cmp.l #520,%a0
	jne .L4195
	clr.l %d0
.L4196:
	mvz.b 32(%sp,%d0.l),%d2
	moveq #8,%d6
	addq.l #1,%d0
	eor.l %d2,%d1
	move.l #16777619,%d2
	muls.l %d2,%d1
	cmp.l %d0,%d6
	jne .L4196
	move.l %d1,lf2+148
.L4181:
	movem.l (%sp),#19580
	lea (40,%sp),%sp
	rts
.L4189:
	mov3q.l #1,%d5
	and.l %d1,%d5
	btst #0,%d1
	jeq .L4186
	mvz.w %d2,%d0
	lea (%a6,%d0.l*4),%a1
	mov3q.l #-1,%d0
.L4188:
	move.l (%a1),%d6
	cmp.l (%a3,%a1.l),%d6
	jeq .L4187
	mov3q.l #2,%d6
	cmp.l %d0,%d6
	jcs .L4197
	move.l %d5,%d4
.L4187:
	addq.l #4,%a1
	addq.l #1,%d0
	moveq #9,%d6
	cmp.l %d0,%d6
	jne .L4188
.L4186:
	lsr.l #1,%d1
	add.l #10,%d2
	jra .L4185
.L4197:
	move.l %d5,%d3
	jra .L4187
.L4198:
	mov3q.l #1,%d1
	jra .L4190
.L4191:
	tst.l %d1
	jeq .L4183
	addq.l #1,lf2+140
	jra .L4192
	.size	lf2_tpost, .-lf2_tpost
	.align	2
	.globl	prf_amount
	.type	prf_amount, @function
prf_amount:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	move.l 12(%sp),%d1
	move.l %d1,%d2
	add.l %d2,%d2
	move.l 16(%sp),%d0
	move.w %d0,6(%sp)
	move.l %d2,%a0
	add.l #-2147424900,%a0
	move.w (%a0),%a1
	move.w %d0,(%a0)
	tst.l prf
	jeq .L4217
	mvz.w %d0,%d0
	mvz.w %a1,%d2
	cmp.l %d0,%d2
	jeq .L4217
	moveq #11,%d0
	cmp.l %d1,%d0
	jcs .L4217
	tst.l prf+4
	jne .L4219
	move.l #1100784300,%a0
	move.l (%a0),prf+12
.L4219:
	move.w %a1,%d0
	jeq .L4220
	tst.w 6(%sp)
	jne .L4221
.L4220:
	mov3q.l #1,%d0
	lsl.l %d1,%d0
#APP
| 8955 "rui.c" 1
	or.l %d0,prf+8
| 0 "" 2
#NO_APP
.L4221:
	mov3q.l #1,%d0
	lsl.l %d1,%d0
#APP
| 8956 "rui.c" 1
	or.l %d0,prf+4
| 0 "" 2
#NO_APP
	moveq #1,%d2
	move.b %d2,prf+42
	tst.l prf+44
	jeq .L4217
	move.l prf+44,%a0
	cmp.l 1123449124.l,%a0
	jeq .L4217
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L4217
	tst.l rui_quiet
	jne .L4217
	clr.l 12(%sp)
	move.l (%sp)+,%d2
	addq.l #4,%sp
	jra prf_out
.L4217:
	move.l (%sp)+,%d2
	addq.l #4,%sp
	rts
	.size	prf_amount, .-prf_amount
	.align	2
	.globl	prf_edit
	.type	prf_edit, @function
prf_edit:
	tst.l prf
	jeq .L4231
	move.l #-2147457096,%a0
	moveq #127,%d0
	cmp.l (%a0),%d0
	jcs .L4231
	move.l (%a0),-(%sp)
	jsr prf_look
	addq.l #4,%sp
.L4231:
	rts
	.size	prf_edit, .-prf_edit
	.align	2
	.globl	prf_push_in
	.type	prf_push_in, @function
prf_push_in:
	tst.l prf
	jeq .L4236
	mov3q.l #1,prf_kx+4
#APP
| 9069 "rui.c" 1
	addq.l #1,prf_kx
| 0 "" 2
#NO_APP
	mvz.w #32768,%d0
#APP
| 9069 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
.L4236:
	rts
	.size	prf_push_in, .-prf_push_in
	.align	2
	.globl	prf_push_out
	.type	prf_push_out, @function
prf_push_out:
	tst.l prf
	jne .L4242
	clr.l prf_kx+4
.L4242:
	tst.l prf_kx+4
	jeq .L4241
	move.l #-2147457096,%a0
	moveq #127,%d0
	cmp.l (%a0),%d0
	jcs .L4244
	move.l (%a0),-(%sp)
	jsr prf_look
	addq.l #4,%sp
.L4244:
	mvz.w #128,%d0
	move.l %d0,prf+108
	mov3q.l #2,prf_kx+4
	move.l prf+44,%d0
	cmp.l 1123449124.l,%d0
	jne .L4241
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L4241
	tst.l rui_quiet
	jne .L4241
	jra (prf_tabs.isra.0)
.L4241:
	rts
	.size	prf_push_out, .-prf_push_out
	.align	2
	.globl	prf_loop
	.type	prf_loop, @function
prf_loop:
	tst.l prf
	jeq .L4248
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L4248
	tst.l rui_quiet
	jne .L4248
	move.b prf+41,%d1
	tst.l -2147422860
	sne %d0
	mvz.b %d1,%d1
	neg.l %d0
	mvz.b %d0,%d0
	cmp.l %d1,%d0
	jeq .L4250
	jsr prf_all
.L4250:
	tst.l prf+4
	jeq .L4251
	tst.l 1100234584
	jeq .L4252
	move.l 1100784300,%d0
	moveq #74,%d1
	sub.l prf+12,%d0
	cmp.l %d0,%d1
	jcc .L4251
.L4252:
	mov3q.l #1,-(%sp)
	jsr prf_out
	addq.l #4,%sp
.L4251:
	jra (prf_tabs.isra.0)
.L4248:
	rts
	.size	prf_loop, .-prf_loop
	.text
	.type	CSWTCH.847, @object
	.size	CSWTCH.847, 7
CSWTCH.847:
	.byte	1
	.byte	0
	.byte	-1
	.byte	0
	.byte	-1
	.byte	-1
	.byte	2
	.zero	1
	.text
	.align	2
	.type	CSWTCH.845, @object
	.size	CSWTCH.845, 40
CSWTCH.845:
	.long	cu_sa_short
	.long	cu_fm_short
	.long	cu_fm_short
	.long	cu_wt_short
	.long	cu_gr_short
	.long	cu_li_short
	.long	cu_cp_short
	.long	cu_mi_name
	.long	cu_fm_short
	.long	cu_ms_short
	.text
	.type	CSWTCH.768, @object
	.size	CSWTCH.768, 6
CSWTCH.768:
	.byte	4
	.byte	5
	.byte	0
	.byte	3
	.byte	1
	.byte	2
	.zero	2
	.text
	.align	2
	.type	ow.0, @object
	.size	ow.0, 56
ow.0:
	.word	0
	.word	8761
	.word	8
	.word	-12103
	.word	14
	.word	9153
	.word	20
	.word	9152
	.word	42
	.word	18425
	.word	48
	.word	17913
	.word	54
	.word	18937
	.word	80
	.word	29547
	.word	82
	.word	4662
	.word	644
	.word	20154
	.word	646
	.word	-646
	.word	836
	.word	18411
	.word	838
	.word	84
	.word	874
	.word	20085
	.local	prf_sig
	.comm	prf_sig,512,2
	.globl	prf_num
	.section	.bss
	.type	prf_num, @object
	.size	prf_num, 128
prf_num:
	.zero	128
	.globl	prf_kx
	.align	16
	.type	prf_kx, @object
	.size	prf_kx, 20
prf_kx:
	.zero	20
	.globl	prf
	.align	4
	.type	prf, @object
	.size	prf, 128
prf:
	.zero	128
	.local	vou
	.comm	vou,40,2
	.text
	.align	2
	.type	vo_when, @object
	.size	vo_when, 10
vo_when:
	.word	0
	.word	30
	.word	75
	.word	150
	.word	375
	.globl	lf2p_locks
	.align	2
	.type	lf2p_locks, @object
	.size	lf2p_locks, 32
lf2p_locks:
	.long	555
	.long	562
	.long	0
	.long	0
	.long	0
	.long	0
	.long	lf2p_label
	.long	lf2p_name
	.globl	lf2p_params
	.align	2
	.type	lf2p_params, @object
	.size	lf2p_params, 20
lf2p_params:
	.long	555
	.long	562
	.long	lf2p_get
	.long	lf2p_delta
	.long	lf2p_text
	.section	.bss,"aw",@nobits
	.align	4
	.type	lf2p, @object
	.size	lf2p, 318
lf2p:
	.zero	318
	.globl	lf2p_looks
	.text
	.align	2
	.type	lf2p_looks, @object
	.size	lf2p_looks, 192
lf2p_looks:
	.long	555
	.long	555
	.long	64
	.long	0
	.long	0
	.long	0
	.long	556
	.long	556
	.long	65
	.long	0
	.long	0
	.long	0
	.long	557
	.long	557
	.long	66
	.long	0
	.long	0
	.long	0
	.long	558
	.long	558
	.long	67
	.long	0
	.long	0
	.long	0
	.long	559
	.long	559
	.long	68
	.long	0
	.long	0
	.long	0
	.long	560
	.long	560
	.long	69
	.long	0
	.long	0
	.long	0
	.long	561
	.long	561
	.long	70
	.long	0
	.long	0
	.long	0
	.long	562
	.long	562
	.long	71
	.long	0
	.long	0
	.long	0
	.globl	lf2p_vp
	.align	2
	.type	lf2p_vp, @object
	.size	lf2p_vp, 24
lf2p_vp:
	.long	4
	.long	17
	.long	lf2p_shown
	.long	9
	.long	17
	.long	lf2p_shown
	.globl	lf2p_page
	.align	2
	.type	lf2p_page, @object
	.size	lf2p_page, 40
lf2p_page:
	.long	17
	.long	n_lf2p
	.long	555
	.long	556
	.long	557
	.long	558
	.long	559
	.long	560
	.long	561
	.long	562
	.type	n_lf2p, @object
	.size	n_lf2p, 6
n_lf2p:
	.string	"LFO 2"
	.type	lf2p_kw, @object
	.size	lf2p_kw, 8
lf2p_kw:
	.base64	"BAAFAwEGAgc="
	.align	2
	.type	lf2_sites, @object
	.size	lf2_sites, 36
lf2_sites:
	.word	2
	.word	4
	.word	10
	.word	4
	.word	16
	.word	4
	.word	22
	.word	4
	.word	44
	.word	4
	.word	50
	.word	4
	.word	56
	.word	4
	.word	80
	.word	4
	.word	838
	.word	2
	.local	lf2
	.comm	lf2,27040,16
	.local	lf2_cfg
	.comm	lf2_cfg,208,16
	.local	lf2_rm
	.comm	lf2_rm,16,16
	.local	lf2_st
	.comm	lf2_st,520,16
	.local	fxo
	.comm	fxo,332,4
	.type	fxo_tw, @object
	.size	fxo_tw, 3
fxo_tw:
	.ascii	"()&"
	.local	fxl
	.comm	fxl,20,4
	.local	x5
	.comm	x5,8,4
	.local	fxg
	.comm	fxg,48,4
	.align	2
	.type	sw_crct, @object
	.size	sw_crct, 1024
sw_crct:
	.long	0
	.long	1996959894
	.long	-301047508
	.long	-1727442502
	.long	124634137
	.long	1886057615
	.long	-379345611
	.long	-1637575261
	.long	249268274
	.long	2044508324
	.long	-522852066
	.long	-1747789432
	.long	162941995
	.long	2125561021
	.long	-407360249
	.long	-1866523247
	.long	498536548
	.long	1789927666
	.long	-205950648
	.long	-2067906082
	.long	450548861
	.long	1843258603
	.long	-187386543
	.long	-2083289657
	.long	325883990
	.long	1684777152
	.long	-43845254
	.long	-1973040660
	.long	335633487
	.long	1661365465
	.long	-99664541
	.long	-1928851979
	.long	997073096
	.long	1281953886
	.long	-715111964
	.long	-1570279054
	.long	1006888145
	.long	1258607687
	.long	-770865667
	.long	-1526024853
	.long	901097722
	.long	1119000684
	.long	-608450090
	.long	-1396901568
	.long	853044451
	.long	1172266101
	.long	-589951537
	.long	-1412350631
	.long	651767980
	.long	1373503546
	.long	-925412992
	.long	-1076862698
	.long	565507253
	.long	1454621731
	.long	-809855591
	.long	-1195530993
	.long	671266974
	.long	1594198024
	.long	-972236366
	.long	-1324619484
	.long	795835527
	.long	1483230225
	.long	-1050600021
	.long	-1234817731
	.long	1994146192
	.long	31158534
	.long	-1731059524
	.long	-271249366
	.long	1907459465
	.long	112637215
	.long	-1614814043
	.long	-390540237
	.long	2013776290
	.long	251722036
	.long	-1777751922
	.long	-519137256
	.long	2137656763
	.long	141376813
	.long	-1855689577
	.long	-429695999
	.long	1802195444
	.long	476864866
	.long	-2056965928
	.long	-228458418
	.long	1812370925
	.long	453092731
	.long	-2113342271
	.long	-183516073
	.long	1706088902
	.long	314042704
	.long	-1950435094
	.long	-54949764
	.long	1658658271
	.long	366619977
	.long	-1932296973
	.long	-69972891
	.long	1303535960
	.long	984961486
	.long	-1547960204
	.long	-725929758
	.long	1256170817
	.long	1037604311
	.long	-1529756563
	.long	-740887301
	.long	1131014506
	.long	879679996
	.long	-1385723834
	.long	-631195440
	.long	1141124467
	.long	855842277
	.long	-1442165665
	.long	-586318647
	.long	1342533948
	.long	654459306
	.long	-1106571248
	.long	-921952122
	.long	1466479909
	.long	544179635
	.long	-1184443383
	.long	-832445281
	.long	1591671054
	.long	702138776
	.long	-1328506846
	.long	-942167884
	.long	1504918807
	.long	783551873
	.long	-1212326853
	.long	-1061524307
	.long	-306674912
	.long	-1698712650
	.long	62317068
	.long	1957810842
	.long	-355121351
	.long	-1647151185
	.long	81470997
	.long	1943803523
	.long	-480048366
	.long	-1805370492
	.long	225274430
	.long	2053790376
	.long	-468791541
	.long	-1828061283
	.long	167816743
	.long	2097651377
	.long	-267414716
	.long	-2029476910
	.long	503444072
	.long	1762050814
	.long	-144550051
	.long	-2140837941
	.long	426522225
	.long	1852507879
	.long	-19653770
	.long	-1982649376
	.long	282753626
	.long	1742555852
	.long	-105259153
	.long	-1900089351
	.long	397917763
	.long	1622183637
	.long	-690576408
	.long	-1580100738
	.long	953729732
	.long	1340076626
	.long	-776247311
	.long	-1497606297
	.long	1068828381
	.long	1219638859
	.long	-670225446
	.long	-1358292148
	.long	906185462
	.long	1090812512
	.long	-547295293
	.long	-1469587627
	.long	829329135
	.long	1181335161
	.long	-882789492
	.long	-1134132454
	.long	628085408
	.long	1382605366
	.long	-871598187
	.long	-1156888829
	.long	570562233
	.long	1426400815
	.long	-977650754
	.long	-1296233688
	.long	733239954
	.long	1555261956
	.long	-1026031705
	.long	-1244606671
	.long	752459403
	.long	1541320221
	.long	-1687895376
	.long	-328994266
	.long	1969922972
	.long	40735498
	.long	-1677130071
	.long	-351390145
	.long	1913087877
	.long	83908371
	.long	-1782625662
	.long	-491226604
	.long	2075208622
	.long	213261112
	.long	-1831694693
	.long	-438977011
	.long	2094854071
	.long	198958881
	.long	-2032938284
	.long	-237706686
	.long	1759359992
	.long	534414190
	.long	-2118248755
	.long	-155638181
	.long	1873836001
	.long	414664567
	.long	-2012718362
	.long	-15766928
	.long	1711684554
	.long	285281116
	.long	-1889165569
	.long	-127750551
	.long	1634467795
	.long	376229701
	.long	-1609899400
	.long	-686959890
	.long	1308918612
	.long	956543938
	.long	-1486412191
	.long	-799009033
	.long	1231636301
	.long	1047427035
	.long	-1362007478
	.long	-640263460
	.long	1088359270
	.long	936918000
	.long	-1447252397
	.long	-558129467
	.long	1202900863
	.long	817233897
	.long	-1111625188
	.long	-893730166
	.long	1404277552
	.long	615818150
	.long	-1160759803
	.long	-841546093
	.long	1423857449
	.long	601450431
	.long	-1285129682
	.long	-1000256840
	.long	1567103746
	.long	711928724
	.long	-1274298825
	.long	-1022587231
	.long	1510334235
	.long	755167117
	.local	sw
	.comm	sw,996,4
	.section	.bss
	.align	4
	.type	pj, @object
	.size	pj, 208
pj:
	.zero	208
	.globl	ui_clean
	.section	.bss
	.align	4
	.type	ui_clean, @object
	.size	ui_clean, 16
ui_clean:
	.zero	16
	.local	kd_t
	.comm	kd_t,4,2
	.local	kd_over
	.comm	kd_over,4,2
	.local	kd_drop
	.comm	kd_drop,4,2
	.globl	iclp
	.align	16
	.type	iclp, @object
	.size	iclp, 192
iclp:
	.zero	192
	.local	lm
	.comm	lm,188,4
	.globl	lmw
	.align	16
	.type	lmw, @object
	.size	lmw, 64
lmw:
	.zero	64
	.local	icl
	.comm	icl,144,4
	.text
	.align	2
	.type	pmo_rcp, @object
	.size	pmo_rcp, 256
pmo_rcp:
	.word	-32768
	.word	-32768
	.word	16384
	.word	10922
	.word	8192
	.word	6553
	.word	5461
	.word	4681
	.word	4096
	.word	3640
	.word	3276
	.word	2978
	.word	2730
	.word	2520
	.word	2340
	.word	2184
	.word	2048
	.word	1927
	.word	1820
	.word	1724
	.word	1638
	.word	1560
	.word	1489
	.word	1424
	.word	1365
	.word	1310
	.word	1260
	.word	1213
	.word	1170
	.word	1129
	.word	1092
	.word	1057
	.word	1024
	.word	992
	.word	963
	.word	936
	.word	910
	.word	885
	.word	862
	.word	840
	.word	819
	.word	799
	.word	780
	.word	762
	.word	744
	.word	728
	.word	712
	.word	697
	.word	682
	.word	668
	.word	655
	.word	642
	.word	630
	.word	618
	.word	606
	.word	595
	.word	585
	.word	574
	.word	564
	.word	555
	.word	546
	.word	537
	.word	528
	.word	520
	.word	512
	.word	504
	.word	496
	.word	489
	.word	481
	.word	474
	.word	468
	.word	461
	.word	455
	.word	448
	.word	442
	.word	436
	.word	431
	.word	425
	.word	420
	.word	414
	.word	409
	.word	404
	.word	399
	.word	394
	.word	390
	.word	385
	.word	381
	.word	376
	.word	372
	.word	368
	.word	364
	.word	360
	.word	356
	.word	352
	.word	348
	.word	344
	.word	341
	.word	337
	.word	334
	.word	330
	.word	327
	.word	324
	.word	321
	.word	318
	.word	315
	.word	312
	.word	309
	.word	306
	.word	303
	.word	300
	.word	297
	.word	295
	.word	292
	.word	289
	.word	287
	.word	284
	.word	282
	.word	280
	.word	277
	.word	275
	.word	273
	.word	270
	.word	268
	.word	266
	.word	264
	.word	262
	.word	260
	.word	258
	.local	cu
	.comm	cu,32,4
	.text
.LC9:
	.string	"Tune"
.LC10:
	.string	"TUNE"
.LC11:
	.string	"Fine Tune"
.LC12:
	.string	"FINE"
.LC13:
	.string	"-"
.LC14:
	.string	"Play Mode"
.LC15:
	.string	"PLAY"
.LC16:
	.string	"Start"
.LC17:
	.string	"STRT"
.LC18:
	.string	"End"
.LC19:
	.string	"END"
.LC20:
	.string	"Loop"
.LC21:
	.string	"LOOP"
.LC22:
	.string	"Level"
.LC23:
	.string	"LEV"
	.text
	.align	2
	.type	cu_sap2k, @object
	.size	cu_sap2k, 128
cu_sap2k:
	.long	.LC9
	.long	.LC10
	.word	39
	.byte	0
	.byte	64
	.word	0
	.byte	4
	.byte	124
	.long	.LC11
	.long	.LC12
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC14
	.long	.LC15
	.word	410
	.byte	33
	.byte	0
	.word	265
	.zero	2
	.long	.LC16
	.long	.LC17
	.word	410
	.byte	0
	.byte	0
	.word	0
	.byte	0
	.byte	120
	.long	.LC18
	.long	.LC19
	.word	410
	.byte	0
	.byte	120
	.word	0
	.byte	0
	.byte	120
	.long	.LC20
	.long	.LC21
	.word	410
	.byte	19
	.byte	0
	.word	0
	.byte	0
	.byte	120
	.long	.LC22
	.long	.LC23
	.word	101
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.text
.LC24:
	.string	"CC 1 Value"
.LC25:
	.string	"VAL1"
.LC26:
	.string	"CC 2 Value"
.LC27:
	.string	"VAL2"
.LC28:
	.string	"CC 3 Value"
.LC29:
	.string	"VAL3"
.LC30:
	.string	"CC 4 Value"
.LC31:
	.string	"VAL4"
.LC32:
	.string	"CC 1 Select"
.LC33:
	.string	"SEL1"
.LC34:
	.string	"CC 2 Select"
.LC35:
	.string	"SEL2"
.LC36:
	.string	"CC 3 Select"
.LC37:
	.string	"SEL3"
.LC38:
	.string	"CC 4 Select"
.LC39:
	.string	"SEL4"
	.text
	.align	2
	.type	cu_mip2k, @object
	.size	cu_mip2k, 128
cu_mip2k:
	.long	.LC24
	.long	.LC25
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC26
	.long	.LC27
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC28
	.long	.LC29
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC30
	.long	.LC31
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC32
	.long	.LC33
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.long	.LC34
	.long	.LC35
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.long	.LC36
	.long	.LC37
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.long	.LC38
	.long	.LC39
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.text
.LC40:
	.string	"Destination"
.LC41:
	.string	"DST"
.LC42:
	.string	"Channel"
.LC43:
	.string	"CHAN"
.LC44:
	.string	"Bank"
.LC45:
	.string	"BANK"
.LC46:
	.string	"Sub Bank"
.LC47:
	.string	"SBNK"
.LC48:
	.string	"Program"
.LC49:
	.string	"PROG"
.LC50:
	.string	"Pitch Bend"
.LC51:
	.string	"PB"
.LC52:
	.string	"Aftertouch"
.LC53:
	.string	"AT"
.LC54:
	.string	"Mod Wheel"
.LC55:
	.string	"MW"
	.text
	.align	2
	.type	cu_mik, @object
	.size	cu_mik, 128
cu_mik:
	.long	.LC40
	.long	.LC41
	.word	410
	.byte	27
	.byte	32
	.word	260
	.zero	2
	.long	.LC42
	.long	.LC43
	.word	410
	.byte	28
	.byte	0
	.word	272
	.zero	2
	.long	.LC44
	.long	.LC45
	.word	410
	.byte	30
	.byte	0
	.word	0
	.zero	2
	.long	.LC46
	.long	.LC47
	.word	410
	.byte	30
	.byte	0
	.word	0
	.zero	2
	.long	.LC48
	.long	.LC49
	.word	410
	.byte	19
	.byte	0
	.word	0
	.zero	2
	.long	.LC50
	.long	.LC51
	.word	410
	.byte	29
	.byte	0
	.word	0
	.zero	2
	.long	.LC52
	.long	.LC53
	.word	410
	.byte	31
	.byte	0
	.word	0
	.zero	2
	.long	.LC54
	.long	.LC55
	.word	410
	.byte	31
	.byte	0
	.word	0
	.zero	2
	.text
.LC56:
	.string	"Stutter"
.LC57:
	.string	"STUT"
.LC58:
	.string	"Stutter Len"
.LC59:
	.string	"SLEN"
.LC60:
	.string	"Tape"
.LC61:
	.string	"TAPE"
.LC62:
	.string	"Tape Time"
.LC63:
	.string	"TTIM"
.LC64:
	.string	"Attack"
.LC65:
	.string	"ATK"
.LC66:
	.string	"Decay"
.LC67:
	.string	"DEC"
.LC68:
	.string	"Direction"
.LC69:
	.string	"DIR"
	.text
	.align	2
	.type	cu_cpp2k, @object
	.size	cu_cpp2k, 128
cu_cpp2k:
	.long	.LC56
	.long	.LC57
	.word	410
	.byte	20
	.byte	0
	.word	272
	.zero	2
	.long	.LC58
	.long	.LC59
	.word	410
	.byte	25
	.byte	0
	.word	0
	.zero	2
	.long	.LC60
	.long	.LC61
	.word	410
	.byte	22
	.byte	0
	.word	260
	.zero	2
	.long	.LC62
	.long	.LC63
	.word	410
	.byte	25
	.byte	0
	.word	0
	.zero	2
	.long	.LC64
	.long	.LC65
	.word	410
	.byte	25
	.byte	0
	.word	0
	.zero	2
	.long	.LC66
	.long	.LC67
	.word	410
	.byte	26
	.byte	0
	.word	0
	.zero	2
	.long	.LC68
	.long	.LC69
	.word	410
	.byte	23
	.byte	0
	.word	259
	.zero	2
	.long	.LC20
	.long	.LC21
	.word	410
	.byte	24
	.byte	0
	.word	260
	.zero	2
	.text
.LC70:
	.string	"Sample"
.LC71:
	.string	"SRC"
.LC72:
	.string	"Slice"
.LC73:
	.string	"SLC"
.LC74:
	.string	"Morph"
.LC75:
	.string	"MRPH"
.LC76:
	.string	"Shuffle Seed"
.LC77:
	.string	"SEED"
.LC78:
	.string	"Neighbour"
.LC79:
	.string	"NBR"
.LC80:
	.string	"Velocity"
.LC81:
	.string	"VEL"
	.text
	.align	2
	.type	cu_cpk, @object
	.size	cu_cpk, 128
cu_cpk:
	.long	.LC70
	.long	.LC71
	.word	410
	.byte	9
	.byte	10
	.word	2944
	.zero	2
	.long	.LC72
	.long	.LC73
	.word	410
	.byte	16
	.byte	0
	.word	320
	.zero	2
	.long	.LC9
	.long	.LC10
	.word	40
	.byte	17
	.byte	64
	.word	0
	.zero	2
	.long	.LC74
	.long	.LC75
	.word	410
	.byte	18
	.byte	0
	.word	0
	.zero	2
	.long	.LC76
	.long	.LC77
	.word	410
	.byte	19
	.byte	0
	.word	0
	.zero	2
	.long	.LC78
	.long	.LC79
	.word	410
	.byte	18
	.byte	0
	.word	0
	.zero	2
	.long	.LC80
	.long	.LC81
	.word	410
	.byte	18
	.byte	64
	.word	0
	.zero	2
	.long	.LC22
	.long	.LC23
	.word	101
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.text
.LC82:
	.string	"Release"
.LC83:
	.string	"REL"
	.text
	.align	2
	.type	cu_lip2k, @object
	.size	cu_lip2k, 128
cu_lip2k:
	.long	.LC82
	.long	.LC83
	.word	410
	.byte	0
	.byte	77
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC13
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.text
.LC84:
	.string	"Input"
.LC85:
	.string	"INPT"
.LC86:
	.string	"Gain"
.LC87:
	.string	"GAIN"
.LC88:
	.string	"Gate"
.LC89:
	.string	"GATE"
.LC90:
	.string	"Hold"
.LC91:
	.string	"HOLD"
.LC92:
	.string	"Monitor"
.LC93:
	.string	"MON"
.LC94:
	.string	"Sustain"
.LC95:
	.string	"SUS"
	.text
	.align	2
	.type	cu_lik, @object
	.size	cu_lik, 128
cu_lik:
	.long	.LC84
	.long	.LC85
	.word	410
	.byte	13
	.byte	80
	.word	260
	.zero	2
	.long	.LC86
	.long	.LC87
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC88
	.long	.LC89
	.word	101
	.byte	15
	.byte	0
	.word	0
	.zero	2
	.long	.LC90
	.long	.LC91
	.word	410
	.byte	0
	.byte	28
	.word	0
	.zero	2
	.long	.LC92
	.long	.LC93
	.word	410
	.byte	14
	.byte	0
	.word	258
	.zero	2
	.long	.LC64
	.long	.LC65
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC66
	.long	.LC67
	.word	410
	.byte	0
	.byte	77
	.word	0
	.zero	2
	.long	.LC94
	.long	.LC95
	.word	101
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.text
.LC96:
	.string	"Hold/Freeze"
.LC97:
	.string	"Animate"
.LC98:
	.string	"ANIM"
.LC99:
	.string	"Chord"
.LC100:
	.string	"CHD"
.LC101:
	.string	"Inversion"
.LC102:
	.string	"INV"
.LC103:
	.string	"Spread"
.LC104:
	.string	"SPR"
.LC105:
	.string	"Voices"
.LC106:
	.string	"VOI"
	.text
	.align	2
	.type	cu_grp2k, @object
	.size	cu_grp2k, 128
cu_grp2k:
	.long	.LC64
	.long	.LC65
	.word	410
	.byte	0
	.byte	10
	.word	0
	.zero	2
	.long	.LC82
	.long	.LC83
	.word	410
	.byte	0
	.byte	60
	.word	0
	.zero	2
	.long	.LC96
	.long	.LC91
	.word	410
	.byte	10
	.byte	0
	.word	0
	.zero	2
	.long	.LC97
	.long	.LC98
	.word	410
	.byte	11
	.byte	0
	.word	0
	.zero	2
	.long	.LC99
	.long	.LC100
	.word	410
	.byte	3
	.byte	0
	.word	1552
	.zero	2
	.long	.LC101
	.long	.LC102
	.word	410
	.byte	4
	.byte	0
	.word	1540
	.zero	2
	.long	.LC103
	.long	.LC104
	.word	410
	.byte	5
	.byte	0
	.word	1539
	.zero	2
	.long	.LC105
	.long	.LC106
	.word	410
	.byte	6
	.byte	0
	.word	1543
	.zero	2
	.text
.LC107:
	.string	"Source"
.LC108:
	.string	"Position"
.LC109:
	.string	"POS"
.LC110:
	.string	"Spray"
.LC111:
	.string	"SPRY"
.LC112:
	.string	"Grain Size"
.LC113:
	.string	"SIZE"
.LC114:
	.string	"Density"
.LC115:
	.string	"DENS"
.LC116:
	.string	"Pitch Rand"
.LC117:
	.string	"PRND"
.LC118:
	.string	"Reverse"
.LC119:
	.string	"REV"
.LC120:
	.string	"WIN"
	.text
	.align	2
	.type	cu_grk, @object
	.size	cu_grk, 128
cu_grk:
	.long	.LC107
	.long	.LC71
	.word	410
	.byte	9
	.byte	10
	.word	2944
	.zero	2
	.long	.LC108
	.long	.LC109
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC110
	.long	.LC111
	.word	410
	.byte	0
	.byte	20
	.word	0
	.zero	2
	.long	.LC112
	.long	.LC113
	.word	410
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC114
	.long	.LC115
	.word	410
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC116
	.long	.LC117
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC118
	.long	.LC119
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC4
	.long	.LC120
	.word	410
	.byte	8
	.byte	0
	.word	260
	.zero	2
	.text
.LC121:
	.string	"Env>Pos"
.LC122:
	.string	"ENV"
.LC123:
	.string	"Table B"
.LC124:
	.string	"TBLB"
.LC125:
	.string	"Position B"
.LC126:
	.string	"POSB"
.LC127:
	.string	"Mix A-B"
.LC128:
	.string	"MIX"
.LC129:
	.string	"Filter Type"
.LC130:
	.string	"FTYP"
	.text
	.align	2
	.type	cu_wtp2k, @object
	.size	cu_wtp2k, 128
cu_wtp2k:
	.long	.LC64
	.long	.LC65
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC66
	.long	.LC67
	.word	410
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC94
	.long	.LC95
	.word	410
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.long	.LC121
	.long	.LC122
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC123
	.long	.LC124
	.word	410
	.byte	12
	.byte	0
	.word	2944
	.zero	2
	.long	.LC125
	.long	.LC126
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC127
	.long	.LC128
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC129
	.long	.LC130
	.word	410
	.byte	34
	.byte	0
	.word	264
	.zero	2
	.text
.LC131:
	.string	"Table"
.LC132:
	.string	"TBL"
.LC133:
	.string	"Warp"
.LC134:
	.string	"WARP"
.LC135:
	.string	"Amount"
.LC136:
	.string	"AMT"
.LC137:
	.string	"Unison"
.LC138:
	.string	"UNI"
.LC139:
	.string	"Sub Osc"
.LC140:
	.string	"SUB"
.LC141:
	.string	"Cutoff"
.LC142:
	.string	"CUT"
.LC143:
	.string	"Resonance"
.LC144:
	.string	"RES"
	.text
	.align	2
	.type	cu_wtk, @object
	.size	cu_wtk, 128
cu_wtk:
	.long	.LC131
	.long	.LC132
	.word	410
	.byte	12
	.byte	1
	.word	2944
	.zero	2
	.long	.LC108
	.long	.LC109
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC133
	.long	.LC134
	.word	410
	.byte	7
	.byte	0
	.word	265
	.zero	2
	.long	.LC135
	.long	.LC136
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC137
	.long	.LC138
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC139
	.long	.LC140
	.word	101
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC141
	.long	.LC142
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC143
	.long	.LC144
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.align	2
	.type	cu_p2k, @object
	.size	cu_p2k, 128
cu_p2k:
	.long	.LC9
	.long	.LC10
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC11
	.long	.LC12
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC16
	.long	.LC17
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC20
	.long	.LC21
	.word	410
	.byte	2
	.byte	0
	.word	259
	.zero	2
	.long	.LC99
	.long	.LC100
	.word	410
	.byte	3
	.byte	0
	.word	1552
	.zero	2
	.long	.LC101
	.long	.LC102
	.word	410
	.byte	4
	.byte	0
	.word	1540
	.zero	2
	.long	.LC103
	.long	.LC104
	.word	410
	.byte	5
	.byte	0
	.word	1539
	.zero	2
	.long	.LC105
	.long	.LC106
	.word	410
	.byte	6
	.byte	0
	.word	1543
	.zero	2
	.text
.LC145:
	.string	"Instrument"
.LC146:
	.string	"INST"
.LC147:
	.string	"Release Trig"
.LC148:
	.string	"RTRG"
	.text
	.align	2
	.type	cu_srck, @object
	.size	cu_srck, 128
cu_srck:
	.long	.LC145
	.long	.LC146
	.word	410
	.byte	12
	.byte	0
	.word	2944
	.zero	2
	.long	.LC80
	.long	.LC81
	.word	410
	.byte	0
	.byte	127
	.word	0
	.zero	2
	.long	.LC22
	.long	.LC23
	.word	101
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.long	.LC147
	.long	.LC148
	.word	410
	.byte	1
	.byte	0
	.word	258
	.zero	2
	.long	.LC64
	.long	.LC65
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC66
	.long	.LC67
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC94
	.long	.LC95
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC82
	.long	.LC83
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.type	cu_fmt_spr, @object
	.size	cu_fmt_spr, 6
cu_fmt_spr:
	.string	"SPR%d"
	.type	cu_fmt_inv, @object
	.size	cu_fmt_inv, 6
cu_fmt_inv:
	.string	"INV%d"
	.type	cu_fmt_bk, @object
	.size	cu_fmt_bk, 7
cu_fmt_bk:
	.string	"%c%03d"
	.type	cu_fmt_d, @object
	.size	cu_fmt_d, 3
cu_fmt_d:
	.string	"%d"
	.type	cu_fmt_s, @object
	.size	cu_fmt_s, 3
cu_fmt_s:
	.string	"%s"
	.type	cu_fm_short, @object
	.size	cu_fm_short, 4
cu_fm_short:
	.string	"6OP"
	.type	cu_fmt_pct, @object
	.size	cu_fmt_pct, 5
cu_fmt_pct:
	.string	"%d%%"
	.type	cu_fmt_x, @object
	.size	cu_fmt_x, 4
cu_fmt_x:
	.string	"X%d"
	.type	cu_fmt_pd, @object
	.size	cu_fmt_pd, 4
cu_fmt_pd:
	.string	"+%d"
	.type	cu_fmt_db, @object
	.size	cu_fmt_db, 5
cu_fmt_db:
	.string	"%dDB"
	.type	cu_dst, @object
	.size	cu_dst, 20
cu_dst:
	.string	"OFF"
	.zero	1
	.string	"DIN"
	.zero	1
	.string	"USBC"
	.string	"USBA"
	.type	cu_cloop, @object
	.size	cu_cloop, 20
cu_cloop:
	.string	"SLC"
	.zero	1
	.string	"OFF"
	.zero	1
	.string	"FWD"
	.zero	1
	.string	"PING"
	.type	cu_dir, @object
	.size	cu_dir, 12
cu_dir:
	.string	"SLC"
	.string	"FWD"
	.string	"REV"
	.type	cu_tape, @object
	.size	cu_tape, 20
cu_tape:
	.string	"SLC"
	.zero	1
	.string	"OFF"
	.zero	1
	.string	"STOP"
	.string	"SPIN"
	.type	cu_hold, @object
	.size	cu_hold, 5
cu_hold:
	.string	"HOLD"
	.type	cu_slc, @object
	.size	cu_slc, 4
cu_slc:
	.string	"SLC"
	.type	cu_mon, @object
	.size	cu_mon, 10
cu_mon:
	.string	"ALW"
	.zero	1
	.string	"TRIG"
	.type	cu_inpt, @object
	.size	cu_inpt, 16
cu_inpt:
	.string	"L"
	.zero	2
	.string	"R"
	.zero	2
	.string	"L+R"
	.string	"STR"
	.type	cu_play, @object
	.size	cu_play, 54
cu_play:
	.string	"FWD"
	.zero	2
	.string	"REV"
	.zero	2
	.string	"FLP"
	.zero	2
	.string	"RLP"
	.zero	2
	.string	"SLICE"
	.string	"GRAIN"
	.string	"STRCH"
	.string	"PLUCK"
	.string	"WAVE"
	.zero	1
	.globl	cu_sa_short
	.type	cu_sa_short, @object
	.size	cu_sa_short, 5
cu_sa_short:
	.string	"SMPR"
	.globl	cu_sa_name
	.type	cu_sa_name, @object
	.size	cu_sa_name, 8
cu_sa_name:
	.string	"SAMPLER"
	.globl	cu_mi_name
	.type	cu_mi_name, @object
	.size	cu_mi_name, 5
cu_mi_name:
	.string	"MIDI"
	.globl	cu_cp_short
	.type	cu_cp_short, @object
	.size	cu_cp_short, 5
cu_cp_short:
	.string	"CHOP"
	.globl	cu_cp_name
	.type	cu_cp_name, @object
	.size	cu_cp_name, 5
cu_cp_name:
	.string	"CHOP"
	.globl	cu_li_short
	.type	cu_li_short, @object
	.size	cu_li_short, 5
cu_li_short:
	.string	"LVIN"
	.globl	cu_li_name
	.type	cu_li_name, @object
	.size	cu_li_name, 8
cu_li_name:
	.string	"LIVE IN"
	.globl	cu_gr_short
	.type	cu_gr_short, @object
	.size	cu_gr_short, 5
cu_gr_short:
	.string	"GRAN"
	.globl	cu_gr_name
	.type	cu_gr_name, @object
	.size	cu_gr_name, 9
cu_gr_name:
	.string	"GRANULAR"
	.globl	cu_wt_short
	.type	cu_wt_short, @object
	.size	cu_wt_short, 5
cu_wt_short:
	.string	"WTBL"
	.globl	cu_wt_name
	.type	cu_wt_name, @object
	.size	cu_wt_name, 10
cu_wt_name:
	.string	"WAVETABLE"
	.globl	cu_ms_short
	.type	cu_ms_short, @object
	.size	cu_ms_short, 5
cu_ms_short:
	.string	"MSMP"
	.globl	cu_ms_name
	.type	cu_ms_name, @object
	.size	cu_ms_name, 10
cu_ms_name:
	.string	"MULTISAMP"
	.type	cu_off, @object
	.size	cu_off, 4
cu_off:
	.string	"OFF"
	.type	cu_frz, @object
	.size	cu_frz, 4
cu_frz:
	.string	"FRZ"
	.type	cu_anim, @object
	.size	cu_anim, 40
cu_anim:
	.string	"8BAR"
	.string	"4BAR"
	.string	"2BAR"
	.string	"1BAR"
	.string	"1/2"
	.zero	1
	.string	"1/4"
	.zero	1
	.string	"1/8"
	.zero	1
	.string	"1/16"
	.type	cu_win, @object
	.size	cu_win, 24
cu_win:
	.string	"HANN"
	.zero	1
	.string	"TRI"
	.zero	2
	.string	"TUKEY"
	.string	"PERC"
	.zero	1
	.type	cu_ftyp, @object
	.size	cu_ftyp, 40
cu_ftyp:
	.string	"DJ"
	.zero	2
	.string	"LP12"
	.string	"LP24"
	.string	"BP12"
	.string	"BP24"
	.string	"HP12"
	.string	"HP24"
	.string	"LDR"
	.zero	1
	.type	cu_warp, @object
	.size	cu_warp, 45
cu_warp:
	.string	"OFF"
	.zero	1
	.string	"SYNC"
	.string	"PWM"
	.zero	1
	.string	"FM"
	.zero	2
	.string	"FRMT"
	.string	"QNT"
	.zero	1
	.string	"BEND"
	.string	"SQZE"
	.string	"RM"
	.zero	2
	.type	cu_loop, @object
	.size	cu_loop, 15
cu_loop:
	.string	"AUTO"
	.string	"OFF"
	.zero	1
	.string	"ON"
	.zero	2
	.type	cu_chd, @object
	.size	cu_chd, 80
cu_chd:
	.string	"OFF"
	.zero	1
	.string	"MAJ"
	.zero	1
	.string	"MIN"
	.zero	1
	.string	"SUS2"
	.string	"SUS4"
	.string	"7"
	.zero	3
	.string	"MAJ7"
	.string	"MIN7"
	.string	"DIM"
	.zero	1
	.string	"AUG"
	.zero	1
	.string	"6"
	.zero	3
	.string	"MIN6"
	.string	"9"
	.zero	3
	.string	"ADD9"
	.string	"MIN9"
	.string	"5"
	.zero	3
	.align	2
	.type	cu_src, @object
	.size	cu_src, 16
cu_src:
	.word	398
	.word	443
	.word	399
	.word	400
	.word	401
	.word	402
	.word	406
	.word	407
	.align	2
	.type	cu_p2, @object
	.size	cu_p2, 16
cu_p2:
	.word	438
	.word	457
	.word	458
	.word	459
	.word	460
	.word	403
	.word	404
	.word	405
	.local	boot_ram
	.comm	boot_ram,1,1
	.type	pm_t_track, @object
	.size	pm_t_track, 18
pm_t_track:
	.string	"SOUND TRACKS ONLY"
	.type	pm_t_none, @object
	.size	pm_t_none, 11
pm_t_none:
	.string	"NO SIDECAR"
	.globl	pm_text
	.type	pm_text, @object
	.size	pm_text, 12
pm_text:
	.string	"POLY CONFIG"
	.section	.bss
	.align	4
	.type	ls, @object
	.size	ls, 142
ls:
	.zero	142
	.globl	fp_a6
	.section	.bss
	.align	4
	.type	fp_a6, @object
	.size	fp_a6, 4
fp_a6:
	.zero	4
	.section	.bss
	.align	4
	.type	pc, @object
	.size	pc, 94
pc:
	.zero	94
	.local	led_owed
	.comm	led_owed,1,1
	.local	uart_sub
	.comm	uart_sub,4,4
	.local	uart_bytes
	.comm	uart_bytes,4,4
	.local	ps_id
	.comm	ps_id,1,1
	.local	ps_pos
	.comm	ps_pos,1,1
	.local	ps_hdr
	.comm	ps_hdr,1,1
	.local	ps_left
	.comm	ps_left,1,1
	.local	ovm_col
	.comm	ovm_col,2,1
	.local	ovm_on
	.comm	ovm_on,1,1
	.local	sht
	.comm	sht,4,1
	.local	ovt_col
	.comm	ovt_col,1,1
	.local	ovt_on
	.comm	ovt_on,1,1
	.local	pg_agains
	.comm	pg_agains,4,2
	.local	pg_again
	.comm	pg_again,4,2
	.local	pg_back
	.comm	pg_back,1,1
	.text
	.type	shps, @object
	.size	shps, 2
shps:
	.ascii	"\377\377"
	.local	shp
	.comm	shp,20,1
	.local	ovp_col
	.comm	ovp_col,5,1
	.local	ovp_on
	.comm	ovp_on,1,1
	.local	led_again
	.comm	led_again,4,2
	.type	shs, @object
	.size	shs, 4
shs:
	.base64	"/////w=="
	.local	sh
	.comm	sh,64,1
	.local	ov_col
	.comm	ov_col,16,1
	.local	ov_on
	.comm	ov_on,1,1
	.local	din_drop
	.comm	din_drop,4,2
	.local	din_sent
	.comm	din_sent,4,2
	.globl	smpl_view_page
	.text
	.align	2
	.type	smpl_view_page, @object
	.size	smpl_view_page, 12
smpl_view_page:
	.long	1
	.long	5
	.long	smpl_shown
	.section	.bss
	.align	4
	.type	lp, @object
	.size	lp, 52
lp:
	.zero	52
	.globl	lp_vp
	.text
	.align	2
	.type	lp_vp, @object
	.size	lp_vp, 48
lp_vp:
	.long	4
	.long	15
	.long	lp_shown
	.long	4
	.long	16
	.long	lp_shown
	.long	9
	.long	15
	.long	lp_shown
	.long	9
	.long	16
	.long	lp_shown
	.globl	lp_pages
	.align	2
	.type	lp_pages, @object
	.size	lp_pages, 80
lp_pages:
	.long	15
	.long	n_lp1
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	16
	.long	n_lp2
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.type	n_lp2, @object
	.size	n_lp2, 14
n_lp2:
	.string	"SIDECAR LFO 2"
	.type	n_lp1, @object
	.size	n_lp1, 14
n_lp1:
	.string	"SIDECAR LFO 1"
	.local	ov_list
	.comm	ov_list,4,2
	.local	ov_n
	.comm	ov_n,4,2
	.local	ov_is
	.comm	ov_is,4,2
	.local	ov_vt
	.comm	ov_vt,4,2
	.text
.LC149:
	.string	"SoundBrowser"
.LC150:
	.string	"KitBrowserView"
.LC151:
	.string	"SongBrowserView"
.LC152:
	.string	"NameView"
.LC153:
	.string	"TapTempoView"
.LC154:
	.string	"ProjectManager"
.LC155:
	.string	"SoundManager"
.LC156:
	.string	"SampleManager"
.LC157:
	.string	"SongEditView"
.LC158:
	.string	"SoundSlotListView"
.LC159:
	.string	"SampleListView"
.LC160:
	.string	"TwoColumnMenu"
.LC161:
	.string	"SceneEditView"
.LC162:
	.string	"PerformanceEditView"
	.text
	.align	2
	.type	ov_names, @object
	.size	ov_names, 56
ov_names:
	.long	.LC149
	.long	.LC150
	.long	.LC151
	.long	.LC152
	.long	.LC153
	.long	.LC154
	.long	.LC155
	.long	.LC156
	.long	.LC157
	.long	.LC158
	.long	.LC159
	.long	.LC160
	.long	.LC161
	.long	.LC162
	.align	2
	.type	sv_picks, @object
	.size	sv_picks, 32
sv_picks:
	.long	1075629260
	.long	1075650164
	.long	1075665376
	.long	1075629048
	.long	1075660840
	.long	1075642012
	.long	1076038980
	.long	1075652868
	.align	2
	.type	sv_covers, @object
	.size	sv_covers, 32
sv_covers:
	.long	1075731444
	.long	1075721968
	.long	1075664348
	.long	1075670552
	.long	1075670916
	.long	1075736788
	.long	1076038980
	.long	1075650164
	.section	.bss
	.align	4
	.type	sv, @object
	.size	sv, 156
sv:
	.zero	156
	.local	ar
	.comm	ar,70,2
	.align	4
	.type	mr, @object
	.size	mr, 22
mr:
	.zero	22
	.text
	.type	mr_flag, @object
	.size	mr_flag, 18
mr_flag:
	.string	"PX`hpH\b@ "
	.string	" (8x\030"
	.ascii	"\0200"
	.type	mr_voice, @object
	.size	mr_voice, 12
mr_voice:
	.base64	"AAIHBwEDBQUEBAYG"
	.local	kq_owes
	.comm	kq_owes,4,2
	.local	kq_owed
	.comm	kq_owed,32,2
	.local	kq_nodown
	.comm	kq_nodown,32,2
	.section	.bss
	.align	16
	.type	pmf, @object
	.size	pmf, 304
pmf:
	.zero	304
	.align	16
	.type	pmo, @object
	.size	pmo, 11644
pmo:
	.zero	11644
	.local	ms
	.comm	ms,276,4
	.local	qp
	.comm	qp,104,4
	.local	rin
	.comm	rin,16,4
	.local	fp
	.comm	fp,24,4
	.local	txsx_test_on
	.comm	txsx_test_on,4,2
	.local	txsx_test_end
	.comm	txsx_test_end,4,2
	.local	txsx_test
	.comm	txsx_test,4,2
	.local	txsx_gap
	.comm	txsx_gap,4,2
	.local	txsx_over
	.comm	txsx_over,4,2
	.local	txsx_on
	.comm	txsx_on,4,2
	.local	txsx_t0
	.comm	txsx_t0,4,2
	.align	4
	.type	fk, @object
	.size	fk, 12
fk:
	.zero	12
	.align	4
	.type	k44, @object
	.size	k44, 36
k44:
	.zero	36
	.align	4
	.type	dp, @object
	.size	dp, 64
dp:
	.zero	64
	.globl	ux
	.section	.bss
	.align	4
	.type	ux, @object
	.size	ux, 3968
ux:
	.zero	3968
	.local	pg_req
	.comm	pg_req,4,1
	.local	pg_gen
	.comm	pg_gen,4,4
	.section	.bss
	.align	4
	.type	ed, @object
	.size	ed, 520
ed:
	.zero	520
	.align	4
	.type	pin, @object
	.size	pin, 60
pin:
	.zero	60
	.local	sq_req
	.comm	sq_req,7,1
	.local	sq_gen
	.comm	sq_gen,4,4
	.align	4
	.type	sq, @object
	.size	sq, 560
sq:
	.zero	560
	.align	4
	.type	pm, @object
	.size	pm, 32
pm:
	.zero	32
	.align	4
	.type	u46, @object
	.size	u46, 50
u46:
	.zero	50
	.local	nk
	.comm	nk,28,4
	.local	tk
	.comm	tk,16,4
	.local	st
	.comm	st,1128,4
	.local	led_req
	.comm	led_req,16,1
	.local	led_req_mode
	.comm	led_req_mode,1,1
	.local	led_gen
	.comm	led_gen,4,4
	.local	splash_req
	.comm	splash_req,4,4
	.local	masks
	.comm	masks,4,4
	.local	mask_set
	.comm	mask_set,4,4
	.local	mask_enc
	.comm	mask_enc,4,4
	.local	mask_keys
	.comm	mask_keys,32,4
	.local	mt_calls
	.comm	mt_calls,4,2
	.local	mt_max
	.comm	mt_max,4,2
	.local	mt_sum
	.comm	mt_sum,4,2
	.local	st_valid
	.comm	st_valid,1,1
	.local	st_seq
	.comm	st_seq,1,1
	.local	ls_in_gen
	.comm	ls_in_gen,4,4
	.local	ls_in_v
	.comm	ls_in_v,4,2
	.local	fk_claim
	.comm	fk_claim,4,2
	.local	lp_claim_at
	.comm	lp_claim_at,4,2
	.local	lp_claim
	.comm	lp_claim,4,2
	.local	ls_smpl
	.comm	ls_smpl,4,2
	.local	ls_host_p13
	.comm	ls_host_p13,4,2
	.local	ls_host_presets
	.comm	ls_host_presets,4,2
	.local	pc_req
	.comm	pc_req,6,1
	.local	pc_seq
	.comm	pc_seq,4,4
	.local	t_commit
	.comm	t_commit,4,4
	.local	host_rehello
	.comm	host_rehello,4,2
	.globl	rui_qn
	.section	.bss
	.align	4
	.type	rui_qn, @object
	.size	rui_qn, 8
rui_qn:
	.zero	8
	.globl	rui_quiet
	.align	4
	.type	rui_quiet, @object
	.size	rui_quiet, 4
rui_quiet:
	.zero	4
	.local	host_close
	.comm	host_close,1,1
	.local	host_open
	.comm	host_open,1,1
	.local	rx_bad
	.comm	rx_bad,4,4
	.local	rx
	.comm	rx,4,4
	.local	commits
	.comm	commits,4,4
	.local	sh_seq
	.comm	sh_seq,4,4
	.local	bind_gen
	.comm	bind_gen,64,4
	.local	bind_in
	.comm	bind_in,320,4
	.globl	txt_tl
	.align	4
	.type	txt_tl, @object
	.size	txt_tl, 2816
txt_tl:
	.zero	2816
	.globl	txt_sh
	.align	4
	.type	txt_sh, @object
	.size	txt_sh, 2816
txt_sh:
	.zero	2816
	.globl	txt_st
	.align	4
	.type	txt_st, @object
	.size	txt_st, 2816
txt_st:
	.zero	2816
	.globl	comp_in
	.align	4
	.type	comp_in, @object
	.size	comp_in, 1024
comp_in:
	.zero	1024
	.globl	comp
	.align	4
	.type	comp, @object
	.size	comp, 1024
comp:
	.zero	1024
	.globl	staging
	.align	4
	.type	staging, @object
	.size	staging, 1024
staging:
	.zero	1024
	.globl	shadow
	.align	4
	.type	shadow, @object
	.size	shadow, 1024
shadow:
	.zero	1024
	.ident	"GCC: (GNU) 16.2.0"
