| Mod 0026 - remote UI: the Rytm as a terminal for Sidecar-drawn pages (M1).
| GENERATED from rui.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os); edit rui.c.
#NO_APP
	.file	"rui.c"
	.text
#APP
	.globl shadow
.set shadow, RAM_RUI_SHADOW
	.globl staging
.set staging, RAM_RUI_STAGING
	.globl comp
.set comp, RAM_RUI_COMP
	.globl comp_in
.set comp_in, RAM_RUI_COMP_IN
	.globl txt_st
.set txt_st, RAM_RUI_TXT_ST
	.globl txt_sh
.set txt_sh, RAM_RUI_TXT_SH
	.globl txt_tl
.set txt_tl, RAM_RUI_TXT_TL
	.globl ux
.set ux, RAM_RUI_UX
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
  tst.b hook_gate+1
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
  jmp rin_slow
8:
  jsr pmo_pre
  move.l (%sp),-(%sp)
  jsr 0x4009e790
  addq.l #4,%sp
  jsr pmo_post
  jmp 0x40120fb4
7:
  move.l 4(%sp),-(%sp)
  jsr pin_frame
  addq.l #4,%sp
  bra.s 6b
  .globl rin_panel_det
rin_panel_det:
  moveq #1,%d6
  move.b %d6,0x40285600
  move.b %d6,hook_gate+4
  move.b %d6,hook_gate+2
  jmp 0x400824c4

	  .include "symbols.inc"
  .text
  .globl smpl_cycle_det
  .align 2
smpl_cycle_det:
  move.l 140(%a2),%d1
  addq.l #1,%d1
  lea -16(%sp),%sp
  movem.l %d0-%d1/%a0-%a1,(%sp)
  move.l %a2,-(%sp)
  jsr smpl_hold
  addq.l #4,%sp
  move.l %d0,%d2
  movem.l (%sp),%d0-%d1/%a0-%a1
  lea 16(%sp),%sp
  tst.l %d2
  beq.s 1f
  moveq #0,%d1
1:
  jmp page_cycle_remsl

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
  .globl sq_fire_det, sq_end_det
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
  .align 2
sq_end_det:
  jsr sq_end
  movem.l (%sp),%d0-%fp
  lea 76(%sp),%sp
  jmp 0x4009bfa6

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
  move.l 16(%sp),-(%sp)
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
  .globl pj_write_det, pj_delete_det, pj_copy_det, pj_save_det, pj_act_det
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
pj_save_det:
  move.l 8(%sp),-(%sp)
  jsr pj_save
  addq.l #4,%sp
  .short 0x4fef,0xffd0,0x48d7,0x7c1c
  jmp 0x400b0740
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
	.type	txsx_wait, @function
txsx_wait:
	move.l txsx_test_on,%d0
	tst.l %d0
	jeq .L6
	move.l st+8,%d1
	sub.l txsx_test_end,%d1
	jmi .L6
	clr.l txsx_test_on
	clr.l %d0
.L6:
	move.l 1094562372,%d1
	or.l %d0,%d1
	jne .L8
	clr.l txsx_on
	clr.l txsx_gap
.L13:
	clr.l %d0
.L4:
	rts
.L8:
	mvz.w #450,%d1
	move.l %d1,rin+12
	moveq #1,%d1
	move.b %d1,hook_gate+2
	tst.l txsx_on
	jeq .L10
	tst.l txsx_gap
	jeq .L11
	tst.l %d0
	jne .L11
.L10:
	lea st+8,%a0
	mov3q.l #1,txsx_on
	move.l (%a0),txsx_t0
	clr.l txsx_gap
.L12:
	mov3q.l #1,%d0
	jra .L4
.L11:
	move.l st+8,%d0
	moveq #39,%d1
	sub.l txsx_t0,%d0
	cmp.l %d0,%d1
	jge .L12
	addq.l #1,txsx_over
	jra .L13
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
	jcc .L18
.L20:
	moveq #127,%d0
.L17:
	move.l (%sp)+,%d2
	rts
.L18:
	mvz.w %d0,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #1076429692,%a0
	move.l 1076429868,%d0
	cmp.l (%a0),%d0
	jne .L20
	lea mr_flag,%a0
	moveq #127,%d2
	move.b (%a0,%d1.l),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jeq .L17
	move.l 8(%sp),%d1
	lea mr_voice,%a0
	move.b (%a0,%d1.l),%d1
	or.l %d1,%d0
	jra .L17
	.size	mr_vb, .-mr_vb
	.align	2
	.type	sv_word, @function
sv_word:
	lea (-32,%sp),%sp
	movem.l #3196,(%sp)
	move.w 38(%sp),%d3
	move.l -2147457096,%d1
	moveq #43,%d4
	move.l 40(%sp),%d0
	move.l 44(%sp),%d2
	mulu.w #152,%d3
	move.l %d3,%a1
	moveq #127,%d3
	and.l -2147457096,%d3
	mulu.w #2531,%d3
	move.l %d3,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%a1.l),%d3
	cmp.l %d3,%d4
	jne .L25
	mov3q.l #7,%d5
	cmp.l %d0,%d5
	jge .L45
.L25:
	moveq #127,%d6
	moveq #45,%d3
	and.l %d6,%d1
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966707,%a0
	mvz.w %d0,%d1
	lea (%a0,%d1.l*2),%a2
	moveq #127,%d1
	and.l -2147457096,%d1
	add.l %a1,%a2
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%a1.l),%d1
	cmp.l %d1,%d3
	jne .L27
	moveq #10,%d4
	cmp.l %d0,%d4
	jeq .L46
	tst.l %d0
	jeq .L29
.L30:
	mov3q.l #7,%d4
	cmp.l %d0,%d4
	jge .L28
.L29:
	move.b (%a2),%d0
	mvz.b 1(%a2),%d1
	lsr.l #1,%d1
	lsl.l #7,%d0
	and.l #16256,%d0
	jra .L65
.L27:
	moveq #127,%d1
	moveq #43,%d5
	and.l -2147457096,%d1
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%a1.l),%d1
	cmp.l %d1,%d5
	jne .L30
	move.l %d0,%d1
	mov3q.l #5,%d6
	subq.l #8,%d1
	cmp.l %d1,%d6
	jcs .L32
	lea CSWTCH.527,%a0
	mvs.b (%a0,%d1.l),%d0
.L28:
	move.l sv+80,%a0
	tst.l %a0
	jeq .L29
	move.l (%a0),%a3
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	move.l 156(%a3),%a0
	jsr (%a0)
	addq.l #8,%sp
	move.l %d0,%d4
	tst.l %d0
	jle .L29
	tst.l %d2
	jlt .L33
	mov3q.l #-1,-(%sp)
	move.l 160(%a3),%a0
	move.l sv+80,-(%sp)
	jsr (%a0)
	addq.l #8,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L33
	move.l (%a0),%a1
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	move.l 60(%a1),%a0
	move.l %d0,-(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jge .L47
.L33:
	mov3q.l #-1,-(%sp)
	move.l %d4,-(%sp)
	move.l 84(%a3),%a0
	clr.l %d3
	move.l sv+80,-(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	move.l %d0,%d2
.L34:
	move.l %d2,%d1
	move.l #1481856080,%d5
	asr.l #8,%d1
	cmp.l 1073848892.l,%d5
	jne .L35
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
	move.l %d4,%a1
	subq.l #1,%a1
	move.w %d6,%a0
	cmp.l %a1,%d5
	jcs .L35
	move.l %d0,%d6
	mvz.b %d6,%d6
	move.l %d6,%a1
	tst.b %d0
	jeq .L35
	mvz.b %d1,%d1
	tst.l %d3
	jne .L36
	moveq #127,%d5
	move.l %a0,%d0
	and.l %d5,%d0
	mov3q.l #1,%d5
	cmp.l %d4,%d5
	jne .L37
	move.l %d6,%d2
	muls.l %d0,%d2
	asr.l #7,%d2
	cmp.l %d1,%d2
	jne .L39
.L38:
	move.l %d0,%d1
	lsl.l #7,%d1
	mvz.b 1(%a2),%d0
	lsr.l #1,%d0
.L65:
	or.l %d1,%d0
	jra .L24
.L32:
	moveq #13,%d3
	cmp.l %d0,%d3
	jge .L29
	move.l %d1,%d0
	jra .L30
.L46:
	clr.l %d0
	jra .L28
.L47:
	mov3q.l #1,%d3
	jra .L34
.L37:
	cmp.l %d1,%d0
	jeq .L38
	subq.l #3,%d4
	tst.l %d4
	jne .L42
	jra .L44
.L36:
	mov3q.l #3,%d6
	cmp.l %d4,%d6
	jne .L41
.L44:
	move.l %d2,%d3
	asr.l #1,%d3
	moveq #112,%d0
	and.l %d0,%d3
.L42:
	moveq #127,%d4
	cmp.l %d1,%d4
	jlt .L49
	move.l %d1,%d0
	lsl.l #7,%d0
.L43:
	or.l %d3,%d0
.L24:
	movem.l (%sp),#3196
	lea (32,%sp),%sp
	rts
.L41:
	subq.l #1,%d4
	tst.l %d4
	jne .L48
.L39:
	mvs.w %d1,%d1
	move.l %a1,%d2
	lsl.l #7,%d1
	lea -1(%a1,%d1.l),%a0
	move.l %a0,%d1
	divs.l %d2,%d1
.L48:
	clr.l %d3
	jra .L42
.L49:
	move.w #16256,%d0
	jra .L43
.L35:
	lsl.l #7,%d1
	asr.l #1,%d2
	moveq #127,%d5
	and.l %d5,%d2
	and.l #16256,%d1
	move.l %d1,%d0
	or.l %d2,%d0
	jra .L24
.L45:
	clr.w %d0
	jra .L24
	.size	sv_word, .-sv_word
	.align	2
	.type	uart_byte, @function
uart_byte:
	move.b ps_left,%d0
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.b 15(%sp),%d2
	addq.l #1,uart_bytes
	tst.b %d0
	jne .L67
	move.b %d0,ps_pos
	mvz.b %d2,%d0
	move.b %d2,ps_hdr
	mov3q.l #1,%d3
	move.l %d0,%d1
	lsr.l #4,%d1
	cmp.l %d1,%d3
	jeq .L85
	moveq #11,%d3
	cmp.l %d1,%d3
	jeq .L69
	tst.l %d1
	jne .L86
.L89:
	mov3q.l #1,%d0
	jra .L68
.L69:
	cmp.l #179,%d0
	jhi .L70
.L71:
	mov3q.l #3,%d0
.L68:
	subq.l #1,%d0
	move.b %d0,ps_left
.L72:
	move.b %d2,%d0
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L70:
	cmp.l #182,%d0
	jeq .L71
	cmp.l #180,%d0
	jeq .L87
	cmp.l #181,%d0
	jeq .L88
	cmp.l #184,%d0
	jeq .L89
.L86:
	mov3q.l #2,%d0
	jra .L68
.L85:
	moveq #10,%d0
	jra .L68
.L87:
	mov3q.l #6,%d0
	jra .L68
.L88:
	mov3q.l #5,%d0
	jra .L68
.L67:
	subq.l #1,%d0
	move.b %d0,ps_left
	move.b ps_hdr,%d0
	move.b ps_pos,%d1
	move.l %d0,%a0
	lea (-32,%a0),%a0
	addq.l #1,%d1
	move.w %a0,%d3
	move.b %d1,ps_pos
	mvz.b %d3,%d3
	move.l %d3,%a0
	mov3q.l #3,%d3
	cmp.l %a0,%d3
	jcs .L73
	and.l %d3,%d0
	lea shs,%a0
	move.b %d2,(%a0,%d0.l)
	jra .L72
.L73:
	move.l %d0,%a0
	lea (80,%a0),%a0
	move.w %a0,%d3
	mvz.b %d3,%d3
	move.l %d3,%a0
	mov3q.l #4,%d3
	cmp.l %a0,%d3
	jcs .L72
	mvz.b %d1,%d1
	mov3q.l #1,%d3
	cmp.l %d1,%d3
	jne .L75
	move.b %d2,ps_id
	jra .L72
.L75:
	move.b ps_id,%d3
	move.w %d3,%a1
	mvz.b %d3,%d3
	move.l %d3,%a0
	moveq #55,%d3
	cmp.l %a0,%d3
	jne .L76
	mvz.b %d0,%d3
	cmp.l #180,%d3
	jne .L77
	move.l %d1,%d0
	subq.l #2,%d0
.L78:
	lea sht,%a0
	move.b %d2,(%a0,%d0.l)
	tst.b ovt_on.l
	jeq .L72
	move.b ovt_col,%d2
	addq.l #1,uart_sub
	jra .L72
.L77:
	mov3q.l #3,%d1
	and.l %d1,%d0
	jra .L78
.L76:
	lea (-40,%a1),%a1
	move.w %a1,%d3
	mvz.b %d3,%d3
	move.l %d3,%a1
	mov3q.l #3,%d3
	cmp.l %a1,%d3
	jcs .L79
	move.w #43,%a1
	mvz.b %d0,%d3
	sub.l %a0,%a1
	cmp.l #180,%d3
	jne .L80
	subq.l #2,%d1
.L81:
	move.l %a1,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #shp,%a0
	mvz.b ovp_on,%d0
	move.b %d2,(%a0,%d1.l)
	move.l %a1,%d1
	btst %d1,%d0
	jeq .L72
	addq.l #1,uart_sub
	lea ovp_col,%a0
.L105:
	move.b (%a1,%a0.l),%d2
	jra .L72
.L80:
	mov3q.l #3,%d1
	and.l %d0,%d1
	jra .L81
.L79:
	moveq #15,%d3
	cmp.l %a0,%d3
	jcs .L72
	mvz.b %d0,%d3
	cmp.l #180,%d3
	jne .L82
	subq.l #2,%d1
.L83:
	move.l %a0,%d0
	lsl.l #2,%d0
	move.l %d0,%a1
	add.l #sh,%a1
	move.b %d2,(%a1,%d1.l)
	tst.b ov_on.l
	jne .L84
	moveq #13,%d0
	cmp.l %a0,%d0
	jcc .L84
	mvz.b ovm_on,%d1
	move.l %a0,%d0
	add.l #-14,%d0
	btst %d0,%d1
	jeq .L84
	lea ovm_col,%a0
	move.b (%a0,%d0.l),%d2
	addq.l #1,uart_sub
	jra .L72
.L82:
	mov3q.l #3,%d1
	and.l %d0,%d1
	jra .L83
.L84:
	tst.b ov_on.l
	jeq .L72
	addq.l #1,uart_sub
	lea ov_col,%a1
	jra .L105
	.size	uart_byte, .-uart_byte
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
	.type	sq_event, @function
sq_event:
	move.l sq+344,%d0
	mov3q.l #3,%d1
	move.l %a2,-(%sp)
	cmp.l %d0,%d1
	jcc .L108
	addq.l #1,sq+384
.L107:
	move.l (%sp)+,%a2
	rts
.L108:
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
	jeq .L110
	move.l %a2,%d0
	addq.l #8,%d0
.L111:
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
	jra .L107
.L110:
	move.l %a2,%d0
	add.l #9,%d0
	move.b 19(%sp),8(%a2)
	jra .L111
	.size	sq_event, .-sq_event
	.align	2
	.type	sq_grid, @function
sq_grid:
	move.l 1100949720,%a0
	move.l %a0,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L115
	tst.b 353(%a0)
	jeq .L115
	tst.b 360(%a0)
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L112:
	rts
.L115:
	clr.l %d0
	jra .L112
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
	jcs .L119
	moveq #39,%d1
	cmp.l %d0,%d1
	jcs .L120
.L121:
	clr.l %d0
	jra .L118
.L119:
	move.l %d0,%d1
	mov3q.l #6,%d0
	add.l #-46,%d1
	cmp.l %d1,%d0
	jcs .L121
	moveq #75,%d0
	lsr.l %d1,%d0
	mov3q.l #1,%d1
	and.l %d1,%d0
.L118:
	rts
.L120:
	tst.l ls_host_presets
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L118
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
	jcc .L125
	addq.l #1,ls+96
.L124:
	movem.l (%sp),#1052
	lea (16,%sp),%sp
	rts
.L125:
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
	jeq .L127
	clr.b %d0
.L127:
	addq.l #1,%d1
	move.b %d0,9(%a2,%d2.l)
	move.l %d1,ls+28
	jra .L124
	.size	ls_queue, .-ls_queue
	.align	2
	.type	ls_p13, @function
ls_p13:
	move.b 1093765506,%d1
	tst.l ls_host_p13
	jne .L130
.L132:
	clr.l %d0
.L129:
	rts
.L130:
	mvz.b %d1,%d0
	move.l %d0,%a1
	moveq #11,%d0
	cmp.l %a1,%d0
	jlt .L132
	mov3q.l #1,%d0
	cmp.l sv+148.l,%d0
	jne .L132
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
	jne .L132
	pea 46.w
	move.l %a1,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L132
	move.l st+4,%d0
	or.l st+972,%d0
	jne .L132
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L132
	moveq #19,%d1
	cmp.l sv+16.l,%d1
	jcs .L132
	tst.l commits
	jeq .L132
	move.l st+968,%d0
	addq.l #1,%d0
	cmp.l ls+138.l,%d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L129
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
	jeq .L140
	tst.l %d0
	jeq .L140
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
.L140:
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
.L148:
	mvz.w %d0,%d2
	addq.l #1,%d0
	clr.l (%a0,%d2.l*4)
	cmp.l %d0,%d1
	jne .L148
	move.l (%sp)+,%d2
	rts
	.size	ram_zero, .-ram_zero
	.align	2
	.type	ms_stock_ok, @function
ms_stock_ok:
	tst.l ms
	jne .L151
.L153:
	clr.l %d0
.L150:
	rts
.L151:
	tst.b ls.l
	jne .L153
	move.l st+4,%d0
	or.l st+972,%d0
	or.l sq+408,%d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L150
	.size	ms_stock_ok, .-ms_stock_ok
	.align	2
	.type	ms_say, @function
ms_say:
	move.l 4(%sp),%a0
	clr.l %d0
	lea ms+192,%a1
.L155:
	move.b (%a0,%d0.l),%d1
	jeq .L156
	move.b %d1,(%a1,%d0.l)
	addq.l #1,%d0
	moveq #19,%d1
	cmp.l %d0,%d1
	jne .L155
.L156:
	clr.b %d1
	add.l #ms,%d0
	move.l %d0,%a0
	move.b %d1,192(%a0)
	move.l st+8,%a0
	lea (20,%a0),%a0
	move.l %a0,%d0
	tst.l %a0
	jne .L158
	mov3q.l #1,%d0
.L158:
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
	jcs .L173
	move.w .L165(%pc,%d1.l*2),%d1
	ext.l %d1
	jmp %pc@(2,%d1:l)
	.balignw 2,0x284c
	.swbeg	&13
.L165:
	.word .L172-.L165
	.word .L173-.L165
	.word .L173-.L165
	.word .L171-.L165
	.word .L173-.L165
	.word .L173-.L165
	.word .L170-.L165
	.word .L169-.L165
	.word .L168-.L165
	.word .L167-.L165
	.word .L166-.L165
	.word .L173-.L165
	.word .L164-.L165
.L170:
	tst.l %d0
	jeq .L174
	move.l #cu_wtp2k,%d0
.L162:
	move.l (%sp)+,%d2
	rts
.L169:
	tst.l %d0
	jeq .L175
	move.l #cu_grp2k,%d0
	jra .L162
.L164:
	tst.l %d0
	jne .L181
	move.l #cu_srck,%d0
	jra .L162
.L168:
	tst.l %d0
	jeq .L177
	move.l #cu_lip2k,%d0
	jra .L162
.L167:
	tst.l %d0
	jeq .L178
	move.l #cu_cpp2k,%d0
	jra .L162
.L166:
	tst.l %d0
	jeq .L179
	move.l #cu_mip2k,%d0
	jra .L162
.L171:
	tst.l %d0
	jeq .L162
	move.l #cu_sap2k,%d0
	jra .L162
.L172:
	tst.l %d0
	jeq .L162
.L181:
	move.l #cu_p2k,%d0
	jra .L162
.L173:
	clr.l %d0
	jra .L162
.L174:
	move.l #cu_wtk,%d0
	jra .L162
.L175:
	move.l #cu_grk,%d0
	jra .L162
.L177:
	move.l #cu_lik,%d0
	jra .L162
.L178:
	move.l #cu_cpk,%d0
	jra .L162
.L179:
	move.l #cu_mik,%d0
	jra .L162
	.size	cu_tab, .-cu_tab
	.align	2
	.globl	cu_text
	.type	cu_text, @function
cu_text:
	lea (-48,%sp),%sp
	moveq #84,%d1
	movem.l #15612,(%sp)
	move.l 52(%sp),%d6
	add.l #-1100630172,%d6
	divu.l %d1,%d6
	move.b cu+8,%d5
	move.l 56(%sp),%d4
	move.l %d4,%d3
	move.l 60(%sp),%d2
	asr.l #8,%d3
	lea cu_tab,%a2
	lea cu_src,%a3
	lea cu_p2,%a4
	move.b %d5,43(%sp)
	mvz.b %d5,%d0
	clr.l -(%sp)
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
	move.l %d0,%a2
	clr.l %d1
	add.l #10,%d0
	lea (10,%a1),%a1
.L187:
	mvs.w (%a3,%a0.l),%d5
	cmp.l %d5,%d6
	jne .L183
	tst.l %d7
	jeq .L185
	mvz.b (%a1),%d1
.L185:
	add.l #16,%d0
	lea (16,%a1),%a1
	addq.l #2,%a0
	moveq #16,%d5
	cmp.l %a0,%d5
	jne .L187
	cmp.l #441,%d6
	jne .L188
	moveq #12,%d1
.L188:
	move.l %d3,%d0
	moveq #127,%d5
	cmp.l %d3,%d5
	jge .L189
	moveq #127,%d0
.L190:
	addq.l #1,cu+4
	subq.l #1,%d1
	moveq #33,%d5
	cmp.l %d1,%d5
	jcs .L191
	move.w .L193(%pc,%d1.l*2),%d1
	ext.l %d1
	jmp %pc@(2,%d1:l)
	.balignw 2,0x284c
	.swbeg	&34
.L193:
	.word .L224-.L193
	.word .L223-.L193
	.word .L222-.L193
	.word .L221-.L193
	.word .L220-.L193
	.word .L219-.L193
	.word .L218-.L193
	.word .L217-.L193
	.word .L214-.L193
	.word .L216-.L193
	.word .L215-.L193
	.word .L214-.L193
	.word .L213-.L193
	.word .L212-.L193
	.word .L211-.L193
	.word .L210-.L193
	.word .L209-.L193
	.word .L208-.L193
	.word .L207-.L193
	.word .L206-.L193
	.word .L191-.L193
	.word .L205-.L193
	.word .L204-.L193
	.word .L203-.L193
	.word .L202-.L193
	.word .L201-.L193
	.word .L200-.L193
	.word .L199-.L193
	.word .L198-.L193
	.word .L195-.L193
	.word .L196-.L193
	.word .L195-.L193
	.word .L194-.L193
	.word .L192-.L193
.L183:
	mvs.w (%a4,%a0.l),%d5
	cmp.l %d5,%d6
	jne .L185
	tst.l %a2
	jeq .L185
	move.l %d0,%a5
	mvz.b (%a5),%d1
	jra .L185
.L189:
	tst.l %d3
	jge .L190
	clr.l %d0
	jra .L190
.L224:
	moveq #63,%d0
	cmp.l %d3,%d0
	jge .L241
	move.l #cu_loop+10,%d0
.L275:
	move.l %d0,60(%sp)
	move.l #cu_fmt_s,%d1
.L264:
	move.l %d1,56(%sp)
	jra .L260
.L241:
	move.l #cu_loop+5,%d0
	jra .L275
.L223:
	muls.w #3,%d0
	asr.l #7,%d0
	mulu.w #5,%d0
	add.l #cu_loop,%d0
.L272:
	move.l %d0,60(%sp)
	move.l #cu_fmt_s,%d3
	jra .L266
.L222:
	moveq #15,%d5
	cmp.l %d3,%d5
	jge .L226
	clr.l %d0
.L226:
	mulu.w #5,%d0
	add.l #cu_chd,%d0
.L278:
	move.l %d0,60(%sp)
	lea cu_fmt_s,%a0
	jra .L265
.L221:
	mov3q.l #3,%d1
	cmp.l %d3,%d1
	jge .L227
	clr.l %d0
.L227:
	move.l %d0,60(%sp)
	move.l #cu_fmt_inv,%d3
.L266:
	move.l %d3,56(%sp)
.L260:
	move.l %d2,52(%sp)
	movem.l (%sp),#15612
	lea (48,%sp),%sp
	jmp 1074365954
.L220:
	mov3q.l #2,%d5
	cmp.l %d3,%d5
	jge .L228
	clr.l %d0
.L228:
	move.l %d0,60(%sp)
	lea cu_fmt_spr,%a0
.L265:
	move.l %a0,56(%sp)
	jra .L260
.L219:
	move.l %d0,%d1
	mov3q.l #5,%d3
	subq.l #1,%d1
	cmp.l %d1,%d3
	jcs .L229
.L276:
	move.l %d0,60(%sp)
	move.l #cu_fmt_d,%d5
	jra .L267
.L229:
	lea cu_loop,%a0
	move.l %a0,60(%sp)
.L263:
	lea cu_fmt_s,%a5
	jra .L261
.L218:
	muls.w #9,%d0
	asr.l #7,%d0
	mulu.w #5,%d0
	add.l #cu_warp,%d0
.L268:
	move.l %d0,60(%sp)
	jra .L270
.L217:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #6,%d0
	add.l #cu_win,%d0
	jra .L275
.L216:
	moveq #119,%d5
	cmp.l %d3,%d5
	jlt .L230
	muls.w #99,%d0
	divs.l %d5,%d0
.L269:
	move.l %d0,60(%sp)
	lea cu_fmt_d,%a0
	jra .L265
.L230:
	lea cu_frz,%a5
	move.l %a5,60(%sp)
.L270:
	move.l #cu_fmt_s,%d0
	move.l %d0,56(%sp)
	jra .L260
.L215:
	tst.l %d3
	jle .L231
	asr.l #4,%d0
	mulu.w #5,%d0
	add.l #cu_anim,%d0
	jra .L275
.L213:
	mvs.w %d0,%d0
	lsr.l #3,%d0
	and.l #262140,%d0
	add.l #cu_inpt,%d0
	jra .L278
.L212:
	mvs.w %d0,%d0
	asr.l #6,%d0
	mulu.w #5,%d0
	add.l #cu_mon,%d0
.L262:
	move.l %d0,60(%sp)
	jra .L263
.L211:
	tst.l %d3
	jle .L231
	muls.w #60,%d0
	moveq #126,%d3
	move.l #cu_fmt_db,%d5
	addq.l #3,%d0
	divs.l %d3,%d0
	add.l #-80,%d0
	move.l %d0,60(%sp)
.L267:
	move.l %d5,56(%sp)
	jra .L260
.L210:
	asr.l #1,%d0
	addq.l #1,%d0
	jra .L269
.L209:
	moveq #63,%d1
	cmp.l %d3,%d1
	jge .L232
	muls.w #48,%d0
	moveq #126,%d3
	add.l #-3009,%d0
	divs.l %d3,%d0
	tst.l %d0
	jeq .L246
.L274:
	move.l #cu_fmt_pd,%d1
.L235:
	move.l %d0,60(%sp)
	jra .L264
.L232:
	moveq #64,%d1
	moveq #-126,%d5
	sub.l %d0,%d1
	muls.w #48,%d1
	move.l %d1,%d0
	add.l #63,%d0
	divs.l %d5,%d0
.L246:
	move.l #cu_fmt_d,%d1
	jra .L235
.L208:
	muls.w #100,%d0
	moveq #127,%d3
	move.l #cu_fmt_pct,%d5
	add.l #63,%d0
	divs.l %d3,%d0
	move.l %d0,60(%sp)
	jra .L267
.L207:
	tst.l %d3
	jgt .L269
.L231:
	move.l #cu_off,%d3
.L271:
	move.l %d3,60(%sp)
	jra .L273
.L206:
	mvs.w %d0,%d0
	asr.l #3,%d0
	jeq .L234
	addq.l #1,%d0
	move.l %d0,60(%sp)
	lea cu_fmt_x,%a5
.L261:
	move.l %a5,56(%sp)
	jra .L260
.L205:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #5,%d0
	add.l #cu_tape,%d0
	jra .L272
.L204:
	muls.w #3,%d0
	lsr.l #5,%d0
	and.l #262140,%d0
	add.l #cu_dir,%d0
	move.l %d0,60(%sp)
.L273:
	move.l #cu_fmt_s,%d5
	jra .L267
.L203:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #5,%d0
	add.l #cu_cloop,%d0
	jra .L278
.L202:
	tst.l %d3
	jle .L234
.L191:
	move.l %d0,60(%sp)
	lea cu_fmt_d,%a5
	jra .L261
.L200:
	mvs.w %d0,%d0
	asr.l #5,%d0
	mulu.w #5,%d0
	add.l #cu_dst,%d0
	jra .L268
.L199:
	mvs.w %d0,%d0
	asr.l #3,%d0
	move.l #cu_fmt_d,%d1
	addq.l #1,%d0
	move.l %d0,60(%sp)
	jra .L264
.L198:
	tst.l %d3
	jle .L231
	add.l #-64,%d0
	moveq #64,%d5
	cmp.l %d3,%d5
	jge .L246
	jra .L274
.L196:
	tst.l %d3
	jle .L231
	subq.l #1,%d0
	muls.w #127,%d0
	moveq #126,%d3
	divs.l %d3,%d0
	jra .L276
.L195:
	tst.l %d3
	jle .L231
	subq.l #1,%d0
	jra .L269
.L194:
	muls.w #9,%d0
	asr.l #7,%d0
	mulu.w #6,%d0
	add.l #cu_play,%d0
	jra .L262
.L192:
	asr.l #4,%d0
	mulu.w #5,%d0
	add.l #cu_ftyp,%d0
	jra .L268
.L201:
	moveq #126,%d1
	cmp.l %d3,%d1
	jge .L236
	move.l #cu_hold,%d3
	jra .L271
.L236:
	tst.l %d3
	jgt .L269
.L234:
	move.l #cu_slc,%d0
	jra .L275
.L214:
	cmp.l #441,%d6
	jeq .L247
	move.b 43(%sp),%d5
	mov3q.l #6,%d1
	add.l #-46,%d5
	mvz.b %d5,%d5
	cmp.l %d5,%d1
	jcs .L248
	lea CSWTCH.600,%a0
	mvs.b (%a0,%d5.l),%d1
.L237:
	tst.l %d3
	jle .L231
	asr.l #5,%d4
	mov3q.l #7,%d3
	mov3q.l #-1,%d5
	and.l %d3,%d4
	cmp.l %d1,%d5
	jeq .L238
	tst.l st
	jeq .L238
	lea ux,%a1
	lea (%a1,%d1.l),%a0
	mvz.b 3948(%a0),%d3
	cmp.l %d3,%d4
	jne .L238
	mvz.w #1280,%d3
	moveq #10,%d5
	muls.l %d0,%d5
	muls.l %d1,%d3
	move.l %d5,%a0
	add.l %d3,%a0
	tst.b 40(%a1,%a0.l)
	jeq .L238
	mulu.w #10,%d0
	mulu.w #1280,%d1
	move.l %d0,%a0
	lea 40(%a0,%d1.l),%a0
	move.l %a0,%d0
	add.l %a1,%d0
	jra .L262
.L247:
	clr.l %d1
	jra .L237
.L248:
	mov3q.l #-1,%d1
	jra .L237
.L238:
	move.l %d0,-(%sp)
	move.l %d4,%a0
	pea 65(%a0)
	pea cu_fmt_bk
	move.l %d2,-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#15612
	lea (64,%sp),%sp
	rts
	.size	cu_text, .-cu_text
	.align	2
	.type	cu_knob, @function
cu_knob:
	lea (-16,%sp),%sp
	move.w 22(%sp),%d0
	move.l 24(%sp),%a1
	move.w 22(%sp),%d1
	movem.l #7172,(%sp)
	mulu.w #52,%d0
	mulu.w #84,%d1
	move.l %d0,%a0
	add.l #1075575064,%a0
	move.w 8(%a1),%d0
	add.l #1100630152,%d1
	muls.w #84,%d0
	move.l %d0,%a2
	clr.l %d0
	add.l #1100630152,%a2
.L281:
	lea (%a2,%d0.l),%a4
	moveq #84,%d2
	move.l %d1,%a3
	move.l (%a4),(%a3,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d2
	jne .L281
	tst.b 10(%a1)
	jeq .L282
	lea cu_text,%a2
	move.l %a2,32(%a3)
.L282:
	move.l (%a1),40(%a0)
	move.l 4(%a1),48(%a0)
	move.l 28(%sp),44(%a0)
	mvz.b 14(%a1),%d0
	move.w 12(%a1),%d1
	lsl.l #8,%d0
	and.l #2048,%d1
	move.l %d0,8(%a0)
	move.b 15(%a1),%d0
	jeq .L283
	mvz.b %d0,%d0
	lsl.l #8,%d0
.L284:
	move.l %d0,12(%a0)
	mvz.b 11(%a1),%d0
	lsl.l #8,%d0
	move.l %d0,16(%a0)
	tst.w %d1
	jeq .L280
	mov3q.l #1,20(%a0)
.L280:
	movem.l (%sp),#7172
	lea (16,%sp),%sp
	rts
.L283:
	tst.w %d1
	jeq .L286
	mvz.w #32736,%d0
	jra .L284
.L286:
	mvz.w #32512,%d0
	jra .L284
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
	jeq .L291
	moveq #40,%d0
	cmp.l %d2,%d0
	jeq .L291
	move.l #1094564988,%a0
.L293:
	move.l (%a0),%d0
	addq.l #4,%a0
	move.l %d0,-68(%a0)
	move.l %d0,-100(%a0)
	move.l %d0,-132(%a0)
	move.l %d0,-164(%a0)
	move.l %d0,-196(%a0)
	cmp.l #1094565020,%a0
	jne .L293
	mvz.b cu+8,%d0
	cmp.l %d0,%d2
	jeq .L294
.L296:
	move.l %d2,%d5
	clr.l %d3
	add.l #-43,%d5
	lea cu_src,%a6
	lea CSWTCH.598,%a5
	lea cu_knob,%a4
	move.l #1075575064,%a3
.L295:
	moveq #9,%d0
	cmp.l %d5,%d0
	jcs .L298
	move.l (%a5,%d5.l*4),%d0
.L297:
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
	jne .L295
	move.b %d2,cu+8
	jra .L291
.L294:
	move.l 1075595808,%d0
	cmp.l 4(%a2),%d0
	jne .L296
	move.l 1075596276,%d0
	cmp.l 116(%a2),%d0
	jne .L296
	cmp.l 1075595760.l,%d2
	jne .L296
.L291:
	movem.l (%sp),#31804
	lea (36,%sp),%sp
	rts
.L298:
	move.l #cu_fm_short,%d0
	jra .L297
	.size	cu_src_setup, .-cu_src_setup
	.align	2
	.globl	cu_steps
	.type	cu_steps, @function
cu_steps:
	lea (-12,%sp),%sp
	moveq #-12,%d1
	movem.l #28,(%sp)
	move.l 16(%sp),%d2
	move.b 1093765506,%d0
	cmp.l %d2,%d1
	jle .L308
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
	jgt .L309
	mvz.b %d0,%d2
	mov3q.l #2,%d4
	move.l %d2,%a0
	lea (-48,%a0),%a0
	cmp.l %a0,%d4
	jcc .L310
	moveq #43,%d3
	cmp.l %d2,%d3
	jne .L309
.L310:
	move.b %d0,cu+9
	mvz.b cu+30,%d0
	lea st+8,%a0
	move.b %d1,cu+10
	move.l (%a0),cu+16
	cmp.l %d0,%d1
	jne .L323
	move.b cu+28,%d0
.L311:
	move.b %d0,cu+29
.L309:
	clr.l %d0
.L307:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L323:
	clr.b %d0
	jra .L311
.L308:
	tst.l %d2
	jge .L313
	mvz.b cu+9,%d0
	moveq #50,%d1
	cmp.l %d0,%d1
	jne .L314
	mvz.b cu+10,%d1
	move.l %d2,%d0
	not.l %d0
	cmp.l %d1,%d0
	jeq .L324
.L314:
	mvz.b cu+11,%d0
	neg.l %d2
	cmp.l %d0,%d2
	jne .L309
	move.l st+8,%d0
	mov3q.l #3,%d2
	sub.l cu+24,%d0
	cmp.l %d0,%d2
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L307
.L313:
	cmp.l #441,%d2
	jeq .L325
	lea cu_src,%a0
	clr.l %d3
.L316:
	mvs.w (%a0),%d1
	cmp.l %d1,%d2
	jne .L315
	mvz.b cu+8,%d0
	clr.l -(%sp)
	move.l %d0,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	tst.l %d0
	jeq .L309
	mvz.w %d3,%d3
	move.l %d0,%a0
	lsl.l #4,%d3
	mvz.w 12(%a0,%d3.l),%d0
	jra .L307
.L315:
	addq.l #2,%a0
	addq.l #1,%d3
	moveq #8,%d1
	cmp.l %d3,%d1
	jne .L316
	mvz.b %d0,%d0
	moveq #11,%d3
	cmp.l %d0,%d3
	jge .L317
	clr.l %d0
.L317:
	moveq #127,%d1
	and.l -2147457096,%d1
	mulu.w #152,%d0
	mulu.w #2531,%d1
	move.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0,%d0.l),%d3
	mvz.b cu+1,%d0
	cmp.l %d3,%d0
	jne .L309
	mov3q.l #1,-(%sp)
	move.l %d3,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	tst.l %d0
	jeq .L309
	move.l 1075596172,%d1
	move.l %d0,%a0
	cmp.l 116(%a0),%d1
	jne .L309
	lea cu_p2,%a0
	clr.l %d1
.L318:
	mvs.w (%a0),%d4
	cmp.l %d4,%d2
	jne .L319
	moveq #40,%d2
	cmp.l %d3,%d2
	jne .L322
	mov3q.l #3,%d2
	cmp.l %d1,%d2
	jge .L309
.L322:
	mvz.w %d1,%d1
	move.l %d0,%a0
	lsl.l #4,%d1
	mvz.w 12(%a0,%d1.l),%d0
	jra .L307
.L319:
	addq.l #2,%a0
	addq.l #1,%d1
	moveq #8,%d4
	cmp.l %d1,%d4
	jne .L318
	jra .L309
.L324:
	mov3q.l #1,%d0
	jra .L307
.L325:
	mvz.w #2944,%d0
	jra .L307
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
	jne .L340
	move.l %d0,4(%a0)
.L341:
	move.b %d1,2(%a0)
	move.l (%sp)+,%d2
	rts
.L340:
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
	jra .L341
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
	jne .L343
	move.l %d0,28(%a0)
	clr.b %d0
	move.l %d1,16(%a0)
.L344:
	move.b %d0,3(%a0)
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L343:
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
	jra .L344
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
.L348:
	move.l %d2,-(%sp)
	move.l %a6,-(%sp)
	jsr (%a2)
	addq.l #1,%a6
	addq.l #4,%d2
	addq.l #8,%sp
	moveq #16,%d0
	cmp.l %a6,%d0
	jne .L348
	move.l %sp,%d2
	sub.l %a6,%a6
	lea shs,%a3
	add.l #22,%d2
	lea rui_uart_raw,%a2
.L350:
	move.b (%a3,%a6.l),%d0
	mvz.b %d0,%d1
	cmp.l #255,%d1
	jeq .L349
	move.l %a6,%d1
	moveq #32,%d3
	or.l %d3,%d1
	move.b %d0,23(%sp)
	move.b %d1,22(%sp)
	move.l %d2,-(%sp)
	mov3q.l #2,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
.L349:
	addq.l #1,%a6
	mov3q.l #4,%d0
	cmp.l %a6,%d0
	jne .L350
	movem.l (%sp),#19468
	lea (24,%sp),%sp
	rts
	.size	led_stock, .-led_stock
	.align	2
	.type	send, @function
send:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L357
	lea txsx_wait,%a2
	jsr (%a2)
	move.l %d0,%d2
	tst.l %d0
	jeq .L358
	addq.l #1,st+40
.L357:
	clr.l %d2
.L356:
	move.l %d2,%d0
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L358:
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L360
	addq.l #1,st+40
	jra .L356
.L360:
	jsr (%a2)
	tst.l %d0
	jne .L361
	mvz.w #4027,%d0
	cmp.l 1094562392.l,%d0
	jlt .L361
	move.l 1094562704,%a0
	mov3q.l #4,%d0
.L362:
	tst.l %a0
	jeq .L361
	move.l 52(%a0),%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L362
	move.l 12(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	lea (12,%sp),%sp
	mov3q.l #1,%d2
	addq.l #1,st+36
	jra .L356
.L361:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #1,st+40
	addq.l #4,%sp
	jra .L356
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
	move.w %d1,-29(%fp)
.L371:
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
	jsr mr_vb
	addq.l #1,8(%fp)
	addq.l #8,%sp
	move.b %d0,-1(%a2)
	cmp.l 8(%fp),%d3
	jgt .L371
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
	jne .L374
	mvz.b mr+18,%d0
	cmp.l -12(%fp),%d0
	jeq .L373
.L374:
	pea 8.w
	pea -8(%fp)
	move.b -9(%fp),-2(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L373
	clr.b %d0
	lea (-9,%fp),%a0
	move.b (%a0),mr+18
	move.b %d0,mr+19
	move.w mr+20,%d0
	addq.l #1,%d0
	move.w %d0,mr+20
.L373:
	unlk %fp
	rts
	.size	kit_tick, .-kit_tick
	.align	2
	.type	mr_tick, @function
mr_tick:
	lea (-32,%sp),%sp
	sub.l %a1,%a1
	movem.l #23556,(%sp)
	lea (20,%sp),%a2
	clr.l %d1
	lea mr,%a6
	move.l %a2,%a4
	move.l %a6,%a3
.L381:
	moveq #127,%d0
	and.l -2147457096,%d0
	mvz.b (%a6)+,%d2
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966773,%a0
	move.b (%a0,%a1.l),%d0
	move.b %d0,(%a4)+
	mvz.b %d0,%d0
	cmp.l %d0,%d2
	jeq .L380
	addq.l #1,%d1
.L380:
	lea (152,%a1),%a1
	cmp.l #1824,%a1
	jne .L381
	tst.b mr+12.l
	jne .L382
	sub.l %a0,%a0
.L383:
	lea (%a2,%a0.l),%a1
	moveq #12,%d0
	move.b (%a1),(%a3,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L383
	moveq #127,%d0
	and.l -2147457096,%d0
	move.b %d0,mr+18
	moveq #1,%d0
	move.b %d0,mr+12
.L384:
	mov3q.l #1,%a6
	jra .L379
.L382:
	mov3q.l #1,%d0
	cmp.l %d1,%d0
	jge .L385
	move.b %d0,mr+13
.L386:
	move.l %a2,-(%sp)
	pea 12.w
	clr.l -(%sp)
	jsr mr_send
	lea (12,%sp),%sp
	move.l %d0,%a6
	tst.l %d0
	jeq .L379
	sub.l %a0,%a0
.L389:
	lea (%a2,%a0.l),%a1
	moveq #12,%d0
	move.b (%a1),(%a3,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L389
	clr.b %d0
	move.b %d0,mr+13
	move.w mr+16,%d0
	addq.l #1,%d0
	move.w %d0,mr+16
	jsr kit_tick
.L379:
	move.l %a6,%d0
	movem.l (%sp),#23556
	lea (32,%sp),%sp
	rts
.L385:
	clr.l %d2
	tst.b mr+13.l
	jne .L386
.L387:
	mvz.b (%a3,%d2.l),%d0
	mvz.b (%a2)+,%d1
	cmp.l %d1,%d0
	jeq .L391
	pea 20(%sp)
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr mr_send
	lea (12,%sp),%sp
	move.l %d0,%a6
	tst.l %d0
	jeq .L379
	lea (-1,%a2),%a0
	move.b (%a0),(%a3,%d2.l)
	move.w mr+14,%d0
	addq.l #1,%d0
	move.w %d0,mr+14
.L391:
	addq.l #1,%d2
	moveq #12,%d0
	cmp.l %d2,%d0
	jne .L387
	jsr kit_tick
	jra .L384
	.size	mr_tick, .-mr_tick
	.align	2
	.type	arp_tick, @function
arp_tick:
	lea (-56,%sp),%sp
	movem.l #31996,(%sp)
	lea ar,%a2
	clr.l %d5
	move.l %sp,%d2
	move.l #1081497995,%d4
	sub.l %a6,%a6
	move.l %a2,%a5
	add.l #46,%d2
.L410:
	moveq #127,%d0
	and.l -2147457096,%d0
	move.l %a6,%d1
	add.l #12,%d1
	move.w (%a5,%d1.l*2),%a1
	mulu.w #2531,%d0
	move.w %a1,%d6
	move.l %d0,%a0
	add.l #1092966778,%a0
	mvz.w %a1,%d0
	add.l %d5,%a0
	tst.w %d6
	jeq .L405
	clr.w %d7
	lea ar+48,%a3
	move.w %d7,(%a5,%d1.l*2)
	moveq #127,%d1
	and.l -2147457096,%d1
	mvz.b (%a3,%a6.l),%d6
	cmp.l %d6,%d1
	jne .L405
	move.w %a1,%d1
	lsr.l #8,%d0
	moveq #63,%d6
	mov3q.l #3,%d7
	move.l %d4,%a3
	move.b %d1,(%a0)
	move.b 1(%a0),%d1
	and.l %d6,%d1
	move.l %d0,%d6
	lsl.l #6,%d6
	and.l %d7,%d0
	or.l %d6,%d1
	move.b %d1,1(%a0)
	move.b %d0,(%a3)+
	move.w %a1,%d0
	move.b %d0,(%a3)
	addq.l #1,ar+66
.L405:
	move.b 1(%a0),%d6
	move.b (%a0),%d0
	lsl.l #2,%d6
	mvz.b %d0,%d1
	and.l #768,%d6
	or.l %d1,%d6
	mvz.w (%a2),%d1
	cmp.l %d1,%d6
	jne .L406
	mvz.w ar+60,%d1
	move.l %a6,%d7
	btst %d7,%d1
	jeq .L407
.L406:
	move.w #17665,%d1
	move.w %a6,%d7
	move.l #-260222380,%a3
	move.l %a3,46(%sp)
	move.w %d1,50(%sp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d7,52(%sp)
	moveq #-9,%d7
	move.b %d0,53(%sp)
	move.l %d6,%d0
	lsr.l #7,%d0
	move.b %d7,55(%sp)
	move.b %d0,54(%sp)
	pea 10.w
	move.l %d2,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L404
	move.w %d6,(%a2)
	move.l %a6,%d1
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	addq.l #1,ar+62
	move.w ar+60,%d1
	not.l %d0
	and.l %d1,%d0
	move.w %d0,ar+60
.L407:
	addq.l #1,%a6
	add.l #152,%d5
	addq.l #2,%a2
	add.l #162,%d4
	moveq #12,%d6
	cmp.l %a6,%d6
	jne .L410
.L404:
	movem.l (%sp),#31996
	lea (56,%sp),%sp
	rts
	.size	arp_tick, .-arp_tick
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
.L419:
	lea (%a1,%d0.l),%a2
	move.b (%a2),-9(%fp,%d0.l)
	move.l %d0,%a0
	addq.l #1,%d0
	cmp.l 16(%fp),%d0
	jne .L419
	moveq #-9,%d0
	move.b %d0,-8(%fp,%a0.l)
	pea 9(%a0)
	pea -16(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L418
	addq.l #1,sq+456
.L418:
	move.l -20(%fp),%a2
	unlk %fp
	rts
	.size	sq_send2, .-sq_send2
	.align	2
	.type	ms_send, @function
ms_send:
	lea (-40,%sp),%sp
	movem.l #23564,(%sp)
	lea ms+88,%a2
	sub.l %a6,%a6
	move.l #-260222380,%d2
	lea (25,%sp),%a3
.L426:
	cmp.l ms+152.l,%a6
	jcc .L432
	move.w #11521,%d0
	move.l %d2,25(%sp)
	moveq #18,%d1
	move.w %d0,29(%sp)
	move.b (%a2),%d0
	move.b %d0,31(%sp)
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jne .L435
	mov3q.l #7,%d0
.L427:
	sub.l %a0,%a0
.L428:
	addq.l #1,%a0
	lea (%a2,%a0.l),%a1
	move.b (%a1),31(%a0,%sp.l)
	cmp.l %a0,%d0
	jne .L428
	moveq #-9,%d0
	move.b %d0,32(%sp,%a0.l)
	pea 8(%a0)
	move.l %a3,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jne .L429
.L432:
	move.l ms+152,%a2
	move.l %a6,%d0
	clr.l %d1
.L430:
	cmp.l %a2,%d0
	jcs .L434
	sub.l %a6,%a2
	move.l %a2,ms+152
	movem.l (%sp),#23564
	lea (40,%sp),%sp
	rts
.L435:
	mov3q.l #3,%d0
	jra .L427
.L429:
	addq.l #8,%a2
	addq.l #1,%a6
	addq.l #1,ms+244
	jra .L426
.L434:
	move.l %d0,%d2
	sub.l %a0,%a0
	lsl.l #3,%d2
	lea ms+88,%a1
	sub.l %d1,%a1
.L433:
	lea (%a1,%d1.l),%a3
	addq.l #1,%a0
	move.b (%a3,%d2.l),(%a1)+
	moveq #8,%d3
	cmp.l %a0,%d3
	jne .L433
	addq.l #1,%d0
	subq.l #8,%d1
	jra .L430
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
	.type	kq_owed_in.part.0, @function
kq_owed_in.part.0:
	lea (-32,%sp),%sp
	clr.l %d1
	movem.l #3324,(%sp)
	clr.b %d2
	move.l kq_owes,%a0
	move.l st+196,%d0
	lea kq_owed,%a2
	lea st,%a3
.L442:
	moveq #15,%d3
	cmp.l %d0,%d3
	jcs .L457
	moveq #31,%d6
	mov3q.l #1,%d7
	and.l %d1,%d6
	move.l %d1,%d3
	lsr.l #5,%d3
	move.l (%a2,%d3.l*4),%d4
	lsl.l %d6,%d7
	move.l %d7,%d6
	and.l %d4,%d6
	tst.l %d6
	jeq .L443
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
.L443:
	addq.l #1,%d1
	cmp.l #256,%d1
	jne .L442
.L457:
	tst.b %d2
	jeq .L441
	move.l %a0,kq_owes
	move.l %d0,st+196
.L441:
	movem.l (%sp),#3324
	lea (32,%sp),%sp
	rts
	.size	kq_owed_in.part.0, .-kq_owed_in.part.0
	.align	2
	.type	flush, @function
flush:
	link.w %fp,#-44
	movem.l #15372,(%sp)
	tst.b st+992.l
	jeq .L459
	move.l st+8,%d0
	cmp.l #16383,%d0
	jls .L460
	mvz.w #16383,%d0
.L460:
	move.l #-260222380,%d1
	move.l %d1,-13(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	move.w #13569,%d3
	clr.l ms
	move.b %d1,-7(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.w %d3,-9(%fp)
	move.w #32575,%d3
	move.b %d0,-6(%fp)
	moveq #-9,%d0
	move.w %d3,-5(%fp)
	move.b %d0,-3(%fp)
	tst.l st+1106
	jeq .L461
	clr.l ms+152
	clr.l ms+16
	clr.l ms+60
	clr.l ms+4
	clr.l ms+8
.L461:
	pea 11.w
	pea -13(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L458
	clr.b %d1
	addq.l #1,st+968
	addq.l #1,qp+8
	mov3q.l #1,qp+48
	mov3q.l #1,qp+100
	move.b %d1,st+992
	tst.l st+1106
	jeq .L459
	moveq #1,%d3
	addq.l #1,pmo+68
	clr.l st+1106
	move.b %d3,hook_gate+1
.L459:
	tst.b st+161.l
	jeq .L465
	move.w st+162,%d1
	move.w #12289,%a1
	move.l #-260222380,%a0
	move.l %a0,-13(%fp)
	lea st+993,%a0
	move.b (%a0),-7(%fp)
	pea 10.w
	pea -13(%fp)
	mvz.w %d1,%d0
	lsr.l #8,%d0
	lsl.l #8,%d1
	move.w %a1,-9(%fp)
	add.l %d1,%d0
	move.w %d0,-6(%fp)
	moveq #-9,%d0
	move.b %d0,-4(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L458
	clr.b %d1
	move.b %d1,st+161
.L465:
	move.w #18945,%a4
	lea ls+4,%a0
	sub.l %a2,%a2
	move.l %fp,%d2
	move.l #-260222380,%a3
	move.l %a0,-20(%fp)
	add.l #-13,%d2
.L467:
	cmp.l ls+28.l,%a2
	jcs .L471
.L470:
	move.l ls+28,%d1
	move.l %a2,%d0
	move.l %d1,-20(%fp)
	clr.l %d1
.L472:
	cmp.l -20(%fp),%d0
	jcs .L474
	move.l -20(%fp),%d1
	sub.l %a2,%d1
	move.l %d1,-20(%fp)
	move.l %d1,ls+28
	tst.l %d1
	jne .L458
	lea st+164,%a2
	move.l %a2,%a3
.L475:
	move.l -20(%fp),%d3
	cmp.l st+196.l,%d3
	jcc .L479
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
	jsr send3
	lea (16,%sp),%sp
	tst.l %d0
	jne .L476
.L479:
	move.l st+196,%d0
	move.l -20(%fp),%d1
.L477:
	cmp.l %d0,%d1
	jcs .L480
	sub.l -20(%fp),%d0
	move.l %d0,st+196
	tst.l %d0
	jne .L458
	move.l kq_owes,%d2
	tst.l %d2
	jeq .L481
	movem.l -44(%fp),#15372
	unlk %fp
	jra (kq_owed_in.part.0)
.L471:
	move.l -20(%fp),%a1
	move.l -20(%fp),%a0
	move.w %a4,-9(%fp)
	move.b (%a1),-7(%fp)
	move.b 1(%a1),-6(%fp)
	move.b 2(%a1),-5(%fp)
	move.b 3(%a1),-4(%fp)
	move.b 4(%a1),-3(%fp)
	move.w #-2304,%a1
	move.b 5(%a0),%d0
	move.l %a3,-13(%fp)
	move.w %a1,-2(%fp)
	tst.b %d0
	jeq .L487
	move.b %d0,-2(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	moveq #13,%d0
.L468:
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L470
	addq.l #6,-20(%fp)
	addq.l #1,%a2
	jra .L467
.L487:
	moveq #12,%d0
	jra .L468
.L474:
	mov3q.l #6,%d2
	muls.l %d0,%d2
	lea ls+4,%a1
	sub.l %a0,%a0
	sub.l %d1,%a1
.L473:
	lea (%a1,%d1.l),%a4
	addq.l #1,%a0
	move.b (%a4,%d2.l),(%a1)+
	mov3q.l #6,%d3
	cmp.l %a0,%d3
	jne .L473
	addq.l #1,%d0
	subq.l #6,%d1
	jra .L472
.L476:
	addq.l #2,%a3
	addq.l #1,-20(%fp)
	jra .L475
.L480:
	move.l -20(%fp),%a0
	addq.l #1,%d1
	move.b (%a2,%a0.l*2),(%a2)
	lea 1(%a2,%a0.l*2),%a1
	addq.l #2,%a2
	move.b (%a1),-1(%a2)
	jra .L477
.L481:
	lea st+96,%a3
.L486:
	move.l (%a3)+,-20(%fp)
	tst.l -20(%fp)
	jeq .L482
	moveq #-63,%d0
	cmp.l -20(%fp),%d0
	jle .L483
	moveq #-63,%d1
.L502:
	move.l %d1,-20(%fp)
.L484:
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
	jsr send3
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L458
	move.l -20(%fp),%d1
	sub.l %d1,-4(%a3)
	move.l st+64,%d1
	tst.l %d1
	jeq .L482
	move.l -66650100,%d0
	sub.l %d1,%d0
	move.l %d0,st+68
	add.l %d0,st+316
	addq.l #1,st+320
	cmp.l st+324.l,%d0
	jls .L485
	move.l %d0,st+324
.L485:
	clr.l st+64
.L482:
	addq.l #1,%d2
	moveq #16,%d3
	cmp.l %d2,%d3
	jne .L486
.L458:
	movem.l -44(%fp),#15372
	unlk %fp
	rts
.L483:
	moveq #63,%d3
	cmp.l -20(%fp),%d3
	jge .L484
	moveq #63,%d1
	jra .L502
	.size	flush, .-flush
	.align	2
	.type	ovl_pub, @function
ovl_pub:
	move.l #1397119061,%d0
	cmp.l 1075551828.l,%d0
	jne .L503
	move.l st+4,%d0
	or.l st+972,%d0
	move.l %d0,1203794416
.L503:
	rts
	.size	ovl_pub, .-ovl_pub
	.align	2
	.type	splash_end, @function
splash_end:
	tst.l st+972
	jeq .L505
	clr.l st+972
	jsr ovl_pub
	moveq #1,%d0
	lea (8,%sp),%a0
	move.l (%a0),st+988
	move.l 4(%sp),%a0
	move.b %d0,32(%a0)
.L505:
	rts
	.size	splash_end, .-splash_end
	.align	2
	.type	ed_queue_pat, @function
ed_queue_pat:
	move.l %d2,-(%sp)
	move.l 8(%sp),%a1
	move.l 20(%sp),%d1
	addq.l #1,ed+80
	mov3q.l #1,ed+376
	tst.l sq
	jeq .L507
	move.l ed+64,%d0
	move.l %d0,%a0
	mov3q.l #7,%d2
	sub.l ed+68,%a0
	cmp.l %a0,%d2
	jcc .L509
	addq.l #1,ed+72
.L507:
	move.l (%sp)+,%d2
	rts
.L509:
	mov3q.l #7,%d2
	and.l %d2,%d0
	mov3q.l #4,%d2
	lsl.l #3,%d0
	move.l %d0,%a0
	add.l #ed,%a0
	move.w %a1,%d0
	move.b %d0,(%a0)
	moveq #127,%d0
	and.l 24(%sp),%d0
	move.b %d0,1(%a0)
	cmp.l %a1,%d2
	jcc .L510
	lea (-16,%a1),%a1
	mov3q.l #1,%d0
	cmp.l %a1,%d0
	jcc .L510
	mvz.b 1093765506,%d0
	moveq #11,%d2
	cmp.l %d0,%d2
	jcc .L511
.L510:
	moveq #127,%d0
.L512:
	move.b %d0,2(%a0)
	tst.l 12(%sp)
	sne %d0
	moveq #127,%d2
	move.b 19(%sp),4(%a0)
	neg.l %d0
	move.b %d0,3(%a0)
	moveq #127,%d0
	and.l %d1,%d0
	move.b %d0,5(%a0)
	move.l %d1,%d0
	lsr.l #7,%d0
	and.l %d2,%d0
	move.b %d0,6(%a0)
	moveq #14,%d0
	lsr.l %d0,%d1
	move.b %d1,7(%a0)
	addq.l #1,ed+64
	jra .L507
.L511:
	move.b 1093765506,%d0
	jra .L512
	.size	ed_queue_pat, .-ed_queue_pat
	.align	2
	.type	ls_close, @function
ls_close:
	lea ls,%a0
	tst.b ls.l
	jeq .L516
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
.L516:
	rts
	.size	ls_close, .-ls_close
	.text
.LC0:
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
	jeq .L519
	tst.l ls+40
	jeq .L520
	move.b ls+2,%d0
	add.l #-40,%d0
	mvz.b %d0,%d0
	lsr.l #1,%d0
	jeq .L520
	mov3q.l #7,%d0
	cmp.l %d2,%d0
	jne .L520
	add.l %d5,st+124
.L547:
	jsr flush
	jra .L521
.L520:
	mvz.b ls+129,%d0
	cmp.l %d0,%d2
	jeq .L519
	mov3q.l #3,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L534:
	clr.l %d0
	jra .L518
.L519:
	moveq #-5,%d0
	and.l %d2,%d0
	lea st,%a0
	or.l st+972,%d0
	jne .L534
	tst.b %d3
	jne .L524
	tst.l %d2
	jne .L525
	tst.b sv.l
	jeq .L534
	tst.b sv+8.l
	jeq .L534
	move.b sv+2,%d6
	mvz.b %d6,%d4
	move.l %d4,-(%sp)
	jsr ls_banked
	addq.l #4,%sp
	tst.l %d0
	jne .L528
	moveq #45,%d1
	cmp.l %d4,%d1
	jeq .L528
	moveq #43,%d1
	cmp.l %d4,%d1
	jne .L518
.L528:
	lea sv+1,%a0
	moveq #45,%d0
	move.b (%a0),ls+1
	move.b %d6,ls+2
	cmp.l %d4,%d0
	jeq .L533
	moveq #43,%d1
	cmp.l %d4,%d1
	jne .L529
.L533:
	moveq #10,%d3
.L529:
	move.b %d3,ls+128
.L530:
	tst.l ms
	jeq .L531
	tst.l ms+16
	jeq .L531
	clr.l ls_smpl
	tst.l %d5
	jeq .L534
	pea .LC0
	addq.l #1,ms+248
	jsr ms_say
	addq.l #4,%sp
.L521:
	mov3q.l #1,%d0
.L518:
	movem.l (%sp),#124
	lea (20,%sp),%sp
	rts
.L525:
	jsr ls_p13
	tst.l %d0
	jeq .L518
	moveq #46,%d1
	move.b 1093765506,%d0
	move.b %d1,ls+2
	moveq #12,%d1
	move.b %d0,ls+1
	mvz.b %d0,%d0
	addq.l #1,%d0
	move.l %d0,ls_smpl
	move.b %d1,ls+128
	jra .L530
.L531:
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
	jra .L521
.L524:
	mvz.b ls+129,%d0
	addq.l #1,ls+88
	add.l %d5,96(%a0,%d0.l*4)
	jra .L547
	.size	ls_enc, .-ls_enc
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
	jne .L553
	tst.b 1(%a1)
	jeq .L554
.L553:
	mov3q.l #7,%d0
.L549:
	cmp.l %d1,%d0
	jhi .L550
	addq.l #1,ms+156
.L548:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L554:
	moveq #8,%d0
	jra .L549
.L550:
	move.l %d1,%d0
	lsl.l #3,%d0
	move.l %d0,%a0
	clr.l %d0
	add.l #ms,%a0
.L552:
	lea (%a1,%d0.l),%a2
	moveq #8,%d2
	move.b (%a2),88(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d2
	jne .L552
	addq.l #1,%d1
	move.l %d1,ms+152
	jra .L548
	.size	ms_push, .-ms_push
	.align	2
	.type	ms_acc_out, @function
ms_acc_out:
	link.w %fp,#-12
	move.l ms+76,%a1
	move.l %d2,-(%sp)
	tst.l %a1
	jeq .L560
	moveq #16,%d1
.L557:
	tst.l ms+60
	jeq .L556
	move.l ms+84,%a0
	move.l %a0,%d0
	divs.l %d1,%d0
	moveq #63,%d2
	cmp.l %d0,%d2
	jlt .L561
	moveq #-63,%d2
	cmp.l %d0,%d2
	jgt .L562
	tst.l %d0
	jeq .L556
.L559:
	mov3q.l #6,%d2
	cmp.l ms+152.l,%d2
	jcs .L556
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
.L556:
	move.l -16(%fp),%d2
	unlk %fp
	rts
.L560:
	mvz.w #256,%d1
	jra .L557
.L561:
	moveq #63,%d0
	jra .L559
.L562:
	moveq #-63,%d0
	jra .L559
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
	jeq .L567
	move.l ms+84,%d0
	tst.l ms+76
	jeq .L570
	moveq #16,%d1
.L569:
	divs.l %d1,%d0
	tst.l %d0
	jeq .L567
	addq.l #1,ms+156
.L567:
	move.l (%sp)+,%d2
	rts
.L570:
	mvz.w #256,%d1
	jra .L569
	.size	ms_acc_drop, .-ms_acc_drop
	.align	2
	.type	pmo_word_ok, @function
pmo_word_ok:
	move.l %d2,-(%sp)
	moveq #12,%d2
	move.l 8(%sp),%d0
	move.l 12(%sp),%d1
	cmp.l %d0,%d2
	jcc .L575
.L578:
	clr.l %d0
.L574:
	move.l (%sp)+,%d2
	rts
.L575:
	move.l %d1,%a0
	moveq #40,%d2
	subq.l #1,%a0
	cmp.l %a0,%d2
	jcs .L577
	mov3q.l #4,%d2
	cmp.l %d1,%d2
	jeq .L578
	moveq #12,%d2
	cmp.l %d0,%d2
	jne .L580
	moveq #29,%d0
	cmp.l %d1,%d0
	jeq .L578
	moveq #37,%d2
	cmp.l %d1,%d2
	scc %d1
	mvs.b %d1,%d0
.L591:
	neg.l %d0
	jra .L574
.L577:
	move.l %d1,%a0
	mov3q.l #7,%d2
	lea (-48,%a0),%a0
	cmp.l %a0,%d2
	jcs .L579
	moveq #12,%d1
	cmp.l %d0,%d1
	jeq .L578
	mov3q.l #4,%d2
	cmp.l 16(%sp),%d2
	seq %d0
.L590:
	mvs.b %d0,%d0
	jra .L591
.L579:
	moveq #56,%d2
	cmp.l %d1,%d2
	jne .L578
	moveq #12,%d1
	cmp.l %d0,%d1
	sne %d0
	jra .L590
.L580:
	mov3q.l #1,%d0
	jra .L574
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
	jne .L593
	clr.b %d1
	move.l pmo+104,%d5
	move.l pmo+9096,%d0
	lea pmo+9100,%a0
.L594:
	tst.l %d0
	jne .L596
	tst.b %d1
	jeq .L597
	clr.l pmo+9096
.L597:
	moveq #127,%d0
	cmp.l %d5,%d0
	jcc .L603
	clr.l %d0
	jra .L592
.L593:
	mulu.w #44,%d0
	add.l #pmo+3420,%d0
.L592:
	movem.l (%sp),#1148
	lea (24,%sp),%sp
	rts
.L596:
	subq.l #1,%d0
	moveq #1,%d1
	mvz.b (%a0,%d0.l),%d2
	cmp.l %d2,%d5
	jls .L594
	lea (%a1,%d0.l),%a0
	mvz.b 9100(%a0),%d2
	move.l %d0,pmo+9096
	jra .L601
.L603:
	move.l %d5,%d2
.L601:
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
	jls .L592
	move.l %d2,pmo+104
	jra .L592
	.size	pmo_get, .-pmo_get
	.align	2
	.type	pj_push, @function
pj_push:
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.l 20(%sp),%d1
	move.l 24(%sp),%a1
#APP
| 5770 "rui.c" 1
	tas pj+136
	smi %d2
| 0 "" 2
#NO_APP
	tst.b %d2
	jeq .L609
	addq.l #1,pj+156
.L608:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L609:
	move.l pj,%d3
	move.l %d3,%d0
	sub.l pj+4,%d0
	lsr.l #5,%d0
	jeq .L611
	addq.l #1,pj+156
.L612:
	clr.b %d0
	move.b %d0,pj+136
	jra .L608
.L611:
	moveq #31,%d0
	and.l %d3,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #pj+8,%a0
	move.b 19(%sp),(%a0)
	moveq #127,%d0
	cmp.l %d1,%d0
	jcs .L615
	move.l %d1,%d0
	addq.l #1,%d0
.L613:
	move.b %d0,1(%a0)
	moveq #127,%d4
	cmp.l %a1,%d4
	jcs .L614
	move.l %a1,%d2
	addq.l #1,%d2
.L614:
	move.b %d2,2(%a0)
	addq.l #1,%d3
	move.l %d3,pj
	jra .L612
.L615:
	clr.b %d0
	jra .L613
	.size	pj_push, .-pj_push
	.align	2
	.type	led_restore, @function
led_restore:
	tst.b ov_on.l
	jeq .L616
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L618
	addq.l #1,st+1018
.L616:
	rts
.L618:
	clr.b %d0
	move.b %d0,ov_on
	jsr led_stock
	move.l #1100088672,-(%sp)
	jsr 1073746414
	addq.l #4,%sp
	move.l st+8,%d0
	addq.l #4,%d0
	tst.l %d0
	jne .L619
	mov3q.l #1,%d0
.L619:
	move.l %d0,led_again
	addq.l #1,st+1014
	jra .L616
	.size	led_restore, .-led_restore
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
	jeq .L624
	clr.l (%a0)
	subq.l #1,pmo+10096
.L624:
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
.L626:
	cmp.l pmo+104.l,%d2
	jcs .L629
	movem.l (%sp),#3076
	lea (12,%sp),%sp
	rts
.L629:
	move.b (%a2),%d0
	jeq .L627
	mvz.b %d0,%d0
	move.l 16(%sp),%d1
	subq.l #1,%d0
	btst %d0,%d1
	jeq .L627
	move.l 20(%sp),-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l pmo+10096
	jeq .L628
	move.l 20(%sp),-(%sp)
	move.l %a2,-(%sp)
	jsr (pmo_mph_end.constprop.0)
	addq.l #8,%sp
.L627:
	addq.l #1,%d2
	lea (44,%a2),%a2
	jra .L626
.L628:
	move.l 20(%sp),-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr pmo_mix
	lea (12,%sp),%sp
	jra .L627
	.size	pmo_fade, .-pmo_fade
	.align	2
	.type	ms_stock_key.constprop.0, @function
ms_stock_key.constprop.0:
	lea (-32,%sp),%sp
	clr.l %d0
	move.l 40(%sp),%a0
.L637:
	lea (%a0,%d0.l),%a1
	moveq #32,%d1
	move.l (%a1),(%sp,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L637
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
	.type	sq_tick, @function
sq_tick:
	link.w %fp,#-68
	move.l sq_gen,%d0
	movem.l #15612,(%sp)
	move.b 1093765506,%d2
	cmp.l sq+400.l,%d0
	jeq .L640
	mov3q.l #1,%d3
	and.l %d0,%d3
	btst #0,%d0
	jne .L640
	clr.l %d1
	lea sq_req,%a0
.L641:
	lea (%a0,%d1.l),%a1
	mov3q.l #7,%d4
	move.b (%a1),-9(%fp,%d1.l)
	addq.l #1,%d1
	cmp.l %d1,%d4
	jne .L641
	cmp.l sq_gen.l,%d0
	jne .L640
	move.l %d0,sq+400
	mvz.b -8(%fp),%d0
	mvz.b -9(%fp),%d1
	lsl.l #7,%d0
	or.l %d1,%d0
	mvz.b -6(%fp),%d1
	and.l #4095,%d0
	move.l %d0,sq+4
	mvz.b -5(%fp),%d0
	lsl.l #7,%d0
	or.l %d1,%d0
	move.b -7(%fp),%d1
	and.l #4095,%d0
	or.l sq+4,%d0
	move.l %d0,sq+8
	move.w %d1,%ccr
	jeq .L643
	move.l sq+4,%d3
.L643:
	mvz.b -3(%fp),%d0
	mvz.b -4(%fp),%d4
	moveq #1,%d5
	lsl.l #7,%d0
	or.l %d4,%d0
	and.l #4095,%d0
	or.l %d3,%d0
	move.l %d0,pin
	move.b %d5,hook_gate+3
	tst.l sq
	jeq .L644
	btst #1,%d1
	jeq .L645
.L644:
	move.w #255,%a0
	move.w #8191,%a1
	addq.l #1,sq+452
	mov3q.l #1,ed+92
	move.l %a0,sq+404
	move.l %a1,ed+260
.L645:
	mov3q.l #1,sq
.L640:
	tst.l sq
	jne .L646
	clr.l sq+408
.L639:
	movem.l -68(%fp),#15612
	unlk %fp
	rts
.L646:
	mvz.b %d2,%d2
	lea sq_grid,%a2
	moveq #11,%d0
	cmp.l %d2,%d0
	jcs .L648
	move.l sq+4,%d0
	btst %d2,%d0
	jne .L649
.L648:
	clr.l %d0
.L650:
	cmp.l sq+408.l,%d0
	jne .L651
	tst.l %d0
	jeq .L652
	cmp.l sq+412.l,%d2
	jeq .L652
.L651:
	mov3q.l #1,%d1
	or.l %d1,sq+404
	move.l %d0,sq+408
	move.l %d2,sq+412
.L652:
	move.b 1093615249,%d0
	move.b 1093615250,%d2
	moveq #127,%d3
	move.b 1079807236,%d1
	and.l %d3,%d1
	move.l sq+360,%d3
	btst #8,%d3
	jeq .L653
	move.l %d1,%a0
	moveq #127,%d1
	and.l %d3,%d1
.L654:
	cmp.l %d1,%a0
	jne .L655
	move.w #127,%a0
.L655:
	cmp.l sq+420.l,%d1
	jne .L656
	cmp.l sq+424.l,%a0
	jeq .L657
.L656:
	mov3q.l #4,%d5
	or.l %d5,sq+404
	move.l %d1,sq+420
	move.l %a0,sq+424
.L657:
	jsr 1075320104
	move.l %d0,-(%sp)
	jsr 1073963888
	addq.l #4,%sp
	tst.l %d0
	sne %d2
	mvs.b %d2,%d2
	neg.l %d2
	jsr (%a2)
	cmp.l sq+428.l,%d2
	jne .L658
	cmp.l sq+432.l,%d0
	jeq .L659
.L658:
	move.l %d0,sq+432
	moveq #16,%d0
	or.l %d0,sq+404
	move.l %d2,sq+428
.L659:
	move.l 1076395164,%d0
	and.l #2097151,%d0
	cmp.l sq+436.l,%d0
	jeq .L660
	moveq #32,%d1
	or.l %d1,sq+404
	move.l %d0,sq+436
.L660:
	move.b 1081877443,%d0
	mvz.b 1081877444,%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	and.l #8191,%d0
	cmp.l sq+440.l,%d0
	jeq .L661
	moveq #8,%d2
	or.l %d2,sq+404
	move.l %d0,sq+440
.L661:
	move.b 1081877445,%d0
	mvz.b 1081877446,%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	and.l #8191,%d0
	cmp.l sq+552.l,%d0
	jeq .L662
	mvz.w #128,%d3
	move.l %d0,sq+552
	or.l %d3,sq+404
.L662:
	mov3q.l #1,%d4
	move.l 1079807120,%d2
	cmp.l %d2,%d4
	jne .L663
	move.l st+8,%d0
	moveq #19,%d5
	sub.l sq+444,%d0
	cmp.l %d0,%d5
	jcc .L663
	moveq #64,%d0
	or.l %d0,sq+404
.L663:
	move.l sq+404,%d0
	btst #0,%d0
	jeq .L664
	move.l sq+408,%d0
	move.b %d0,-9(%fp)
	tst.l %d0
	jeq .L699
	move.b sq+415,%d0
.L665:
	mov3q.l #2,-(%sp)
	pea -9(%fp)
	pea 8.w
	move.b %d0,-8(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-2,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L664:
	btst #1,%d0
	jeq .L666
	mov3q.l #2,%d1
	cmp.l %d2,%d1
	jcc .L700
	clr.l %d0
.L667:
	move.b %d0,-9(%fp)
	move.l 1100784300,-(%sp)
	pea -8(%fp)
	jsr blk4
	mov3q.l #5,-(%sp)
	pea -9(%fp)
	mov3q.l #1,-(%sp)
	jsr sq_send2
	lea (20,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-3,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L666:
	move.w %d0,%ccr
	jne .L668
	lea sq+423,%a0
	lea sq+427,%a1
	move.b (%a0),-9(%fp)
	move.b (%a1),-8(%fp)
	mov3q.l #2,-(%sp)
	pea -9(%fp)
	mov3q.l #2,-(%sp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-5,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L668:
	move.w %d0,%ccr
	jpl .L669
	move.l sq+440,%d0
	moveq #127,%d1
	mov3q.l #2,-(%sp)
	pea -9(%fp)
	and.l %d0,%d1
	lsr.l #7,%d0
	mov3q.l #5,-(%sp)
	move.b %d1,-9(%fp)
	moveq #63,%d1
	and.l %d1,%d0
	move.b %d0,-8(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-9,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L669:
	tst.b %d0
	jpl .L670
	move.l sq+552,%d0
	moveq #127,%d1
	moveq #63,%d3
	mov3q.l #2,-(%sp)
	and.l %d0,%d1
	lsr.l #7,%d0
	pea -9(%fp)
	pea 13.w
	and.l %d3,%d0
	move.b %d1,-9(%fp)
	move.b %d0,-8(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	move.l sq+404,%d0
	bclr #7,%d0
	move.l %d0,sq+404
.L670:
	btst #4,%d0
	jeq .L671
	lea sq+431,%a0
	lea sq+435,%a1
	move.b (%a0),-9(%fp)
	move.b (%a1),-8(%fp)
	mov3q.l #2,-(%sp)
	pea -9(%fp)
	mov3q.l #6,-(%sp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-17,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L671:
	btst #5,%d0
	jeq .L672
	moveq #14,%d3
	moveq #127,%d4
	move.l sq+436,%d0
	move.l %d0,%d1
	lsr.l %d3,%d1
	mov3q.l #3,-(%sp)
	pea -9(%fp)
	mov3q.l #7,-(%sp)
	and.l %d4,%d1
	move.b %d1,-9(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	and.l %d4,%d0
	and.l %d4,%d1
	move.b %d0,-7(%fp)
	move.b %d1,-8(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-33,%d0
	and.l sq+404,%d0
	move.l %d0,sq+404
.L672:
	btst #6,%d0
	jeq .L673
	move.l 1100784300,-(%sp)
	move.l %fp,%d3
	add.l #-9,%d3
	move.l %d3,-(%sp)
	jsr blk4
	addq.l #8,%sp
	mov3q.l #2,%d5
	cmp.l %d2,%d5
	jcc .L674
	clr.l %d2
.L674:
	move.b %d2,-5(%fp)
	moveq #127,%d1
	move.w 1079807124,%d0
	subq.l #1,%d0
	and.l %d1,%d0
	move.b %d0,-4(%fp)
	move.l sq+380,%d0
	cmp.l %d0,%d1
	jcc .L675
	moveq #127,%d0
.L675:
	mov3q.l #7,-(%sp)
	move.l %d3,-(%sp)
	pea 9.w
	move.b %d0,-3(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	moveq #-65,%d2
	and.l %d2,sq+404
	lea st+8,%a0
	move.l (%a0),sq+444
.L673:
	move.l sq+360,%d0
	btst #8,%d0
	jeq .L676
	moveq #127,%d1
	and.l %d1,%d0
.L677:
	move.l #85760,%d3
	clr.l %d1
	muls.l %d3,%d0
	move.l ed+96,%a1
	move.l #85685,%d7
	lea ed,%a2
	move.l %a2,%a3
	move.l %a1,-24(%fp)
	lea ed+100,%a1
	move.l %d0,%a0
	add.l #1081989347,%a0
	move.l %a0,-28(%fp)
	lea (709,%a0),%a0
.L683:
	move.l -28(%fp),%a4
	move.l #85689,%a5
	moveq #12,%d0
	mvz.b (%a4,%a5.l),%d4
	cmp.l %d1,%d0
	jeq .L678
	mvz.b (%a0),%d0
	move.b 2(%a0),%d3
.L679:
	mvz.b %d3,%d3
	cmp.l (%a1),%d0
	jne .L680
	cmp.l 52(%a1),%d3
	jne .L680
	cmp.l 104(%a1),%d4
	jne .L680
	moveq #12,%d2
	cmp.l %d1,%d2
	jne .L681
	move.l -28(%fp),%a4
	move.l #85685,%d2
	move.l #85686,%a5
	move.b (%a4,%d2.l),%d2
	mvz.b (%a4,%a5.l),%d5
	mvz.b %d2,%d2
	lsl.l #8,%d2
	or.l %d5,%d2
	cmp.l ed+256.l,%d2
	jeq .L681
.L680:
	move.l %d0,(%a1)
	moveq #12,%d0
	move.l %d3,52(%a1)
	move.l %d4,104(%a1)
	cmp.l %d1,%d0
	jne .L682
	move.l #85686,%a5
	move.l -28(%fp),%a4
	move.b (%a4,%d7.l),%d0
	mvz.b (%a4,%a5.l),%d2
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d2,%d0
	move.l %d0,ed+256
.L682:
	tst.l -24(%fp)
	jeq .L681
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	or.l %d0,ed+260
.L681:
	addq.l #1,%d1
	addq.l #4,%a1
	lea (917,%a0),%a0
	moveq #13,%d0
	cmp.l %d1,%d0
	jne .L683
	move.b 1079807236,%d1
	moveq #127,%d2
	move.l #85760,%d0
	mov3q.l #1,ed+96
	and.l %d2,%d1
	muls.l %d1,%d0
	move.l %d0,%a1
	add.l #1081989344,%a1
	mvz.w #21441,%d0
	cmp.l ed+272.l,%d1
	jeq .L684
	move.l %d1,ed+272
	clr.l ed+268
	clr.l ed+372
.L684:
	move.l ed+268,%d2
	move.l %d2,%d3
	addq.l #1,%d3
	move.l %d3,%d1
	moveq #10,%d4
	lsl.l %d4,%d1
	cmp.l %d0,%d1
	jls .L701
	move.l %d2,%d1
	move.l %d0,%d5
	lsl.l %d4,%d1
	sub.l %d1,%d5
.L685:
	moveq #12,%d4
	move.l %d2,%d1
	lsl.l %d4,%d1
	clr.l %d4
	add.l %d1,%a1
	clr.l %d1
.L686:
	move.l %d1,%d6
	addq.l #1,%d4
	add.l %d6,%d6
	subx.l %d6,%d6
	neg.l %d6
	move.l %d6,%a4
	lea (%a4,%d1.l*2),%a0
	move.l %a0,%d1
	add.l (%a1)+,%d1
	cmp.l %d4,%d5
	jne .L686
	move.l ed+372,%d4
	move.l %d2,%a0
	lea (69,%a0),%a0
	btst %d2,%d4
	jeq .L687
	cmp.l (%a3,%a0.l*4),%d1
	jeq .L687
	mov3q.l #1,ed+376
.L687:
	move.l %d1,(%a3,%a0.l*4)
	mov3q.l #1,%d1
	add.l #1023,%d0
	lsl.l %d2,%d1
	or.l %d4,%d1
	move.l %d1,ed+372
	moveq #10,%d1
	lsr.l %d1,%d0
	cmp.l %d3,%d0
	jhi .L688
	clr.l %d3
.L688:
	move.l %d3,ed+268
	move.l %fp,%d3
	clr.l %d2
	add.l #-17,%d3
.L693:
	move.l ed+260,%d0
	btst %d2,%d0
	jeq .L689
	moveq #12,%d5
	cmp.l %d2,%d5
	jne .L702
	moveq #127,%d0
.L690:
	move.b %d0,-17(%fp)
	move.l 100(%a2),%d0
	moveq #127,%d1
	moveq #127,%d5
	and.l %d0,%d1
	lsr.l #7,%d0
	move.b %d1,-16(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-15(%fp)
	moveq #127,%d0
	and.l 152(%a2),%d0
	move.b %d0,-14(%fp)
	moveq #127,%d0
	and.l 204(%a2),%d0
	move.b %d0,-13(%fp)
	move.l ed+256,%d0
	and.l %d0,%d1
	lsr.l #7,%d0
	and.l %d5,%d0
	move.b %d1,-12(%fp)
	move.b %d0,-11(%fp)
	moveq #12,%d0
	cmp.l %d2,%d0
	jeq .L703
	mov3q.l #5,%d0
.L691:
	move.l %d0,-(%sp)
	move.l %d3,-(%sp)
	mov3q.l #4,-(%sp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	addq.l #1,ed+264
	not.l %d0
	and.l %d0,ed+260
.L689:
	addq.l #1,%d2
	addq.l #4,%a2
	moveq #13,%d1
	cmp.l %d2,%d1
	jne .L693
.L694:
	move.l ed+68,%d0
	cmp.l ed+64.l,%d0
	jne .L695
	tst.l ed+92
	jeq .L696
	lea ed+91,%a0
	move.b (%a0),-17(%fp)
	mov3q.l #1,-(%sp)
	pea -17(%fp)
	pea 12.w
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	clr.l ed+92
.L696:
	tst.l ed+376
	jeq .L639
	move.l st+8,%d0
	sub.l ed+380,%d0
	lsr.l #2,%d0
	jeq .L639
	move.b 1079807236,%d0
	moveq #127,%d2
	mov3q.l #1,-(%sp)
	pea -17(%fp)
	pea 11.w
	and.l %d2,%d0
	move.b %d0,-17(%fp)
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	lea st+8,%a0
	clr.l ed+376
	move.l (%a0),ed+380
	addq.l #1,ed+384
	jra .L639
.L649:
	jsr (%a2)
	jra .L650
.L653:
	mvz.b %d0,%d0
	mvz.b %d2,%d2
	move.w #127,%a0
	moveq #127,%d4
	lsl.l #8,%d0
	or.l %d2,%d0
	cmp.l %d0,%d4
	jlt .L655
	move.l %d0,%a0
	jra .L654
.L699:
	moveq #127,%d0
	jra .L665
.L700:
	move.l %d2,%d0
	jra .L667
.L676:
	move.b 1079807236,%d0
	moveq #127,%d2
	and.l %d2,%d0
	jra .L677
.L678:
	move.l -28(%fp),%a4
	move.l #85683,%a5
	move.l #85684,%d3
	move.l #85690,%d5
	move.b (%a4,%a5.l),%d0
	mvz.b (%a4,%d3.l),%d2
	move.b (%a4,%d5.l),%d3
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d2,%d0
	jra .L679
.L701:
	mvz.w #1024,%d5
	jra .L685
.L702:
	move.l %d2,%d0
	jra .L690
.L703:
	mov3q.l #7,%d0
	jra .L691
.L695:
	mov3q.l #7,%d2
	and.l %d2,%d0
	pea 8.w
	lsl.l #3,%d0
	add.l #ed,%d0
	move.l %d0,-(%sp)
	pea 10.w
	jsr sq_send2
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L639
	addq.l #1,ed+68
	addq.l #1,ed+76
	jra .L694
	.size	sq_tick, .-sq_tick
	.align	2
	.globl	rui_sysex
	.type	rui_sysex, @function
rui_sysex:
	link.w %fp,#-92
	move.l -66650100,%d1
	move.l 12(%fp),%d0
	movem.l #15612,(%sp)
	move.l %d1,-38(%fp)
	mov3q.l #6,%d2
	cmp.l %d0,%d2
	jge .L790
	move.l 8(%fp),%a0
	mvz.b 5(%a0),%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L790
	mvz.b -1(%a0,%d0.l),%d1
	cmp.l #247,%d1
	jeq .L788
.L790:
	addq.l #1,rx_bad
	jra .L789
.L788:
	move.l 8(%fp),%a0
	move.l %d0,%d4
	moveq #50,%d2
	subq.l #7,%d4
	move.b 4(%a0),%d3
	move.l %d3,%d1
	add.l #-40,%d1
	mvz.b %d1,%d1
	cmp.l %d1,%d2
	jcs .L790
	move.w .L792(%pc,%d1.l*2),%d1
	ext.l %d1
	jmp %pc@(2,%d1:l)
	.balignw 2,0x284c
	.swbeg	&51
.L792:
	.word .L811-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L810-.L792
	.word .L809-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L808-.L792
	.word .L790-.L792
	.word .L807-.L792
	.word .L806-.L792
	.word .L805-.L792
	.word .L804-.L792
	.word .L803-.L792
	.word .L790-.L792
	.word .L802-.L792
	.word .L801-.L792
	.word .L800-.L792
	.word .L799-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L798-.L792
	.word .L797-.L792
	.word .L796-.L792
	.word .L795-.L792
	.word .L790-.L792
	.word .L794-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L793-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L790-.L792
	.word .L791-.L792
.L805:
	mov3q.l #4,%d3
	cmp.l %d4,%d3
	jge .L812
	move.l 8(%fp),%a0
	moveq #15,%d1
	move.b 7(%a0),%d2
	mvz.b %d2,%d4
	cmp.l %d4,%d1
	jcs .L812
	mvz.b 8(%a0),%d5
	mov3q.l #7,%d3
	cmp.l %d5,%d3
	jcs .L812
	move.b 9(%a0),%d1
	jeq .L812
	move.b 10(%a0),%d3
	jeq .L812
	mvz.b %d1,%d6
	add.l %d6,%d4
	moveq #16,%d6
	cmp.l %d4,%d6
	jlt .L812
	mvz.b %d3,%d4
	move.l %d5,%a0
	moveq #8,%d7
	add.l %d4,%a0
	cmp.l %a0,%d7
	jlt .L812
	ext.w %d3
	ext.w %d1
	mov3q.l #7,%d7
	add.l #-12,%d0
	muls.w %d3,%d1
	lsl.l #3,%d1
	move.l %d1,%d3
	addq.l #6,%d3
	divs.l %d7,%d3
	add.l %d1,%d3
	cmp.l %d0,%d3
	jne .L812
	mvs.b %d2,%d2
	move.l 8(%fp),%a2
	clr.l %d0
	lsl.l #6,%d2
	lea (11,%a2),%a2
	move.l %d2,%a0
	add.l %d5,%a0
	add.l #staging,%a0
.L816:
	move.l %d1,%a1
	mov3q.l #7,%d2
	cmp.l %d1,%d2
	jge .L813
	mov3q.l #7,%a1
.L813:
	move.l %a2,%a3
	sub.l %a1,%d1
	mvz.b (%a3)+,%d3
	clr.l %d2
.L815:
	move.l %d3,%d5
	lsr.l #1,%d3
	move.b 1(%a2,%d2.l),%d6
	lsl.l #7,%d5
	or.l %d6,%d5
	move.b %d5,(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d4,%d0
	jne .L814
	addq.l #8,%a0
	clr.l %d0
.L814:
	addq.l #1,%d2
	cmp.l %a1,%d2
	jne .L815
	lea (%a3,%a1.l),%a2
	tst.l %d1
	jgt .L816
.L1048:
	move.l 8(%fp),%a0
	moveq #1,%d0
	lea (6,%a0),%a1
	move.b (%a1),st_seq
	jra .L1046
.L812:
	clr.b %d1
	addq.l #1,rx_bad
	move.b %d1,st_valid
.L789:
	move.l -66650100,%d0
	addq.l #1,mt_calls
	sub.l -38(%fp),%d0
	add.l %d0,mt_sum
	cmp.l mt_max.l,%d0
	jls .L988
	move.l %d0,mt_max
.L988:
	movem.l -92(%fp),#15612
	mov3q.l #1,%d0
	unlk %fp
	rts
.L804:
	tst.l %d4
	jeq .L790
	tst.b st_valid.l
	jeq .L819
	move.l 8(%fp),%a0
	mvz.b st_seq,%d0
	mvz.b 6(%a0),%d1
	cmp.l %d1,%d0
	jne .L819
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
.L819:
	clr.b %d0
.L1046:
	move.b %d0,st_valid
.L817:
	addq.l #1,rx
	jra .L789
.L803:
	mov3q.l #1,%d1
	cmp.l %d4,%d1
	jge .L790
	move.l 8(%fp),%a0
	tst.b 7(%a0)
	jeq .L821
	moveq #1,%d0
	move.b %d0,host_open
	jra .L817
.L821:
	moveq #1,%d1
	move.b %d1,host_close
	jra .L817
.L802:
	tst.l %d4
	jeq .L817
	move.l 8(%fp),%a0
	move.b 6(%a0),%d0
	btst #0,%d0
	jeq .L817
	addq.l #1,host_rehello
	jra .L817
.L791:
	move.l qp+56,%d5
	tst.l %d4
	jeq .L822
	move.l 8(%fp),%a1
	move.b 6(%a1),%d3
	move.l %d3,%d0
	subq.l #4,%d0
	mvz.b %d0,%d0
	lsr.l #2,%d0
	jeq .L953
	move.l %d3,%d0
	add.l #-9,%d0
	mvz.b %d0,%d0
	lsr.l #1,%d0
	jne .L824
.L953:
	clr.l %d0
.L826:
	move.l 8(%fp),%a0
	tst.b 6(%a0,%d0.l)
	jlt .L825
	addq.l #1,%d0
	cmp.l %d4,%d0
	jlt .L826
	mvz.b %d3,%d2
	moveq #9,%d0
	cmp.l %d2,%d0
	jeq .L827
	moveq #10,%d1
	cmp.l %d2,%d1
	jeq .L828
	mov3q.l #6,%d6
	cmp.l %d2,%d6
	jeq .L829
	mov3q.l #7,%d7
	cmp.l %d2,%d7
	jne .L830
	mov3q.l #1,%d0
	cmp.l %d4,%d0
	jne .L825
	addq.l #1,pmo+64
.L1044:
	moveq #1,%d1
	move.b %d1,hook_gate+1
	jra .L831
.L829:
	mov3q.l #5,%d6
	cmp.l %d4,%d6
	jne .L825
	move.l 8(%fp),%a0
	mvz.b 10(%a0),%d0
	lsr.l #6,%d0
	jeq .L832
.L825:
	addq.l #1,pmo+20
.L822:
	mov3q.l #1,%d0
	jra .L861
.L827:
	move.l 8(%fp),%a0
	moveq #19,%d6
	move.b 8(%a0),%d0
	mvz.b %d0,%d7
	move.l %d7,%d1
	subq.l #1,%d1
	cmp.l %d1,%d6
	jcs .L825
	ext.w %d0
	muls.w #7,%d0
	addq.l #3,%d0
	cmp.l %d4,%d0
	jne .L825
	lea (9,%a0),%a2
	clr.l %d6
.L833:
	mvz.b 1(%a2),%d0
	moveq #63,%d1
	cmp.l %d0,%d1
	jcs .L825
	mvz.b 2(%a2),%d1
	move.l %d1,%a0
	mov3q.l #3,%d1
	cmp.l %a0,%d1
	jcs .L825
	mov3q.l #5,-(%sp)
	move.l %d0,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	jsr pmo_word_ok
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L825
	addq.l #1,%d6
	addq.l #7,%a2
	cmp.l %d7,%d6
	jlt .L833
.L832:
	moveq #127,%d0
	and.l -2147457096,%d0
	move.l 8(%fp),%a0
	mvz.b 7(%a0),%d1
	cmp.l %d1,%d0
	jeq .L838
	addq.l #1,pmo+8
.L831:
	addq.l #1,qp+72
	jra .L817
.L828:
	mov3q.l #5,%d6
	cmp.l %d4,%d6
	jne .L825
	jra .L832
.L830:
	mov3q.l #4,%d7
	cmp.l %d2,%d7
	jne .L954
	mov3q.l #4,%d6
.L834:
	mov3q.l #3,%d0
	cmp.l %d4,%d0
	jge .L825
	move.l 8(%fp),%a0
	move.b 9(%a0),%d0
	mvz.b %d0,%d7
	tst.b %d0
	jeq .L825
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	jne .L955
	moveq #28,%d1
.L835:
	cmp.l %d7,%d1
	jlt .L825
	ext.w %d0
	muls.w %d6,%d0
	addq.l #4,%d0
	cmp.l %d4,%d0
	jne .L825
	move.l 8(%fp),%a2
	sub.l %a5,%a5
	lea (10,%a2),%a2
.L837:
	move.b 1(%a2),%d0
	move.l %d2,-(%sp)
	move.w %d0,%a3
	moveq #63,%d0
	move.l %a3,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	jsr pmo_word_ok
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L825
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	jne .L836
	move.l %a3,%d0
	btst #6,%d0
	jne .L825
.L836:
	addq.l #1,%a5
	add.l %d6,%a2
	cmp.l %d7,%a5
	jlt .L837
	jra .L832
.L954:
	mov3q.l #5,%d6
	jra .L834
.L955:
	moveq #22,%d1
	jra .L835
.L838:
	move.l 8(%fp),%a2
	move.l #1100784300,%a1
	move.l (%a1),pmo+60
	mov3q.l #6,%d1
	move.b 7(%a2),%d0
	move.b 8(%a2),%d5
	move.b %d0,-33(%fp)
	cmp.l %d2,%d1
	jeq .L839
	moveq #10,%d4
	cmp.l %d2,%d4
	jne .L840
.L839:
	mov3q.l #1,%a2
.L841:
	mov3q.l #4,%d1
	cmp.l %d2,%d1
	seq %d0
	move.l 8(%fp),%a0
	lea (9,%a0),%a0
	neg.l %d0
	tst.b %d0
	jeq .L843
	mov3q.l #4,-42(%fp)
.L844:
	move.l 8(%fp),%a1
	clr.l -46(%fp)
	lea pmo,%a3
	lea (10,%a1),%a1
.L845:
	cmp.l -46(%fp),%a2
	jeq .L1044
	mov3q.l #6,%d4
	cmp.l %d2,%d4
	jne .L846
	move.l 8(%fp),%a4
	mvz.b 10(%a4),%d1
	mvz.b 9(%a4),%d0
	lsl.l #7,%d1
	or.l %d1,%d0
.L1043:
	clr.b %d4
	clr.b %d7
	sub.l %a5,%a5
	jra .L847
.L840:
	moveq #9,%d6
	cmp.l %d2,%d6
	jne .L842
	mvz.b %d5,%d7
	move.l %d7,%a2
	jra .L841
.L842:
	move.l 8(%fp),%a0
	mvz.b 9(%a0),%d0
	move.l %d0,%a2
	jra .L841
.L843:
	mov3q.l #5,-42(%fp)
	jra .L844
.L846:
	moveq #9,%d0
	cmp.l %d2,%d0
	jne .L848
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
.L847:
	move.l pmo+56,%a4
	move.l %a4,%d1
	sub.l pmo+80,%d1
	lsr.l #8,%d1
	jeq .L850
	addq.l #1,pmo+4
.L851:
	add.l -42(%fp),%a1
	addq.l #1,-46(%fp)
	addq.l #7,%a0
	jra .L845
.L848:
	moveq #10,%d6
	cmp.l %d2,%d6
	jne .L849
	move.l 8(%fp),%a4
	mvz.b 8(%a4),%d1
	mvz.b 9(%a4),%d0
	move.b 10(%a4),%d5
	lsl.l #7,%d1
	or.l %d1,%d0
	jra .L1043
.L849:
	move.b (%a1),%d0
	mvz.b 2(%a1),%d1
	move.b 1(%a1),%d7
	lsl.l #7,%d1
	move.w %d0,%a5
	mvz.b 3(%a1),%d0
	or.l %d1,%d0
	mov3q.l #5,%d1
	cmp.l %d2,%d1
	jne .L956
	move.b 4(%a1),%d4
	jra .L847
.L956:
	clr.b %d4
	jra .L847
.L850:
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
	lea (%a3,%d1.l),%a5
	move.b %d3,1418(%a5)
	move.b %d5,1419(%a5)
	move.w %d0,1420(%a5)
	move.b %d4,1422(%a5)
	move.b -33(%fp),1423(%a5)
	addq.l #1,%a4
	move.l %a4,pmo+56
	jra .L851
.L824:
	mvz.b %d3,%d3
	mov3q.l #1,%d2
	cmp.l %d3,%d2
	jne .L853
	mov3q.l #5,%d6
	cmp.l %d4,%d6
	jne .L853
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
.L855:
	btst %d6,%d2
	jeq .L854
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
.L854:
	addq.l #1,%d6
	moveq #12,%d0
	cmp.l %d6,%d0
	jne .L855
.L856:
	clr.l %d0
.L861:
	addq.l #1,qp+72
	tst.l %d0
	jeq .L867
	addq.l #1,qp+76
.L867:
	move.l %d5,%d1
	sub.l qp+60,%d1
	lsr.l #2,%d1
	jeq .L868
	addq.l #1,qp+80
	tst.l %d0
	jeq .L817
	tst.l %d4
	jeq .L958
	move.l 8(%fp),%a0
	moveq #127,%d1
	move.b 6(%a0),%d0
	and.l %d1,%d0
.L869:
	move.l %d0,qp+88
	addq.l #1,qp+92
	jra .L817
.L853:
	mov3q.l #2,%d1
	cmp.l %d4,%d1
	jne .L857
	cmp.l %d3,%d1
	jne .L858
	move.l 8(%fp),%a0
	moveq #12,%d0
	mvz.b 7(%a0),%d2
	cmp.l %d2,%d0
	jcs .L822
	jsr 1075312702
	clr.l -(%sp)
	move.l %d2,%a0
	pea -1(%a0)
	move.l %d0,%a1
	pea 352(%a1)
	jsr 1074429188
.L1045:
	lea (12,%sp),%sp
	jra .L856
.L857:
	mov3q.l #3,%d0
	cmp.l %d4,%d0
	jne .L859
	cmp.l %d3,%d0
	jne .L860
	move.l 8(%fp),%a0
	moveq #11,%d1
	move.b 7(%a0),%d2
	move.l %d2,%d0
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcs .L822
	move.b 8(%a0),%d3
	jmi .L822
	lsl.l #8,%d3
	jsr 1075398792
	mvz.b %d2,%d2
	move.l %d2,%a0
	and.l #65280,%d3
	move.l %d3,-(%sp)
	pea -1(%a0)
	move.l %d0,-(%sp)
	jsr 1074499748
	jra .L1045
.L858:
	moveq #11,%d0
	cmp.l %d3,%d0
	jne .L822
	move.l 8(%fp),%a0
	mov3q.l #1,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L822
	move.l %d0,ms
	jra .L856
.L859:
	mov3q.l #2,%d2
	cmp.l %d4,%d2
	jge .L822
.L860:
	subq.l #8,%d3
	tst.l %d3
	jne .L822
	move.l 8(%fp),%a0
	move.b 7(%a0),%d0
	move.l %d0,%d1
	subq.l #1,%d1
	mvz.b %d1,%d1
	lsr.l #4,%d1
	jne .L822
	mvz.b %d0,%d0
	move.l %d0,%d1
	addq.l #2,%d1
	cmp.l %d4,%d1
	jne .L822
	clr.l %d1
.L862:
	move.l 8(%fp),%a0
	move.b 8(%a0,%d1.l),%d2
	add.l #-32,%d2
	mvz.b %d2,%d2
	lsr.l #6,%d2
	jne .L863
	addq.l #1,%d1
	cmp.l %d0,%d1
	jlt .L862
.L863:
	cmp.l %d0,%d1
	jne .L822
	addq.l #1,ms+160
	clr.l %d0
	move.l #ms,%d1
.L865:
	move.l 8(%fp),%a3
	mvz.b 7(%a3),%d2
	cmp.l %d0,%d2
	jgt .L866
	clr.b %d0
	add.l %d2,%d1
	move.l %d1,%a0
	move.b %d0,164(%a0)
	addq.l #1,ms+160
	jra .L856
.L866:
	move.l 8(%fp),%a1
	move.l %d1,%a0
	add.l %d0,%a0
	lea 8(%a1,%d0.l),%a2
	addq.l #1,%d0
	move.b (%a2),164(%a0)
	jra .L865
.L958:
	clr.l %d0
	jra .L869
.L868:
	tst.l %d4
	jeq .L959
	move.l 8(%fp),%a0
	moveq #127,%d2
	move.b 6(%a0),%d1
	and.l %d2,%d1
.L870:
	mov3q.l #3,%d2
	and.l %d5,%d2
	lea qp,%a0
	move.b %d1,64(%a0,%d2.l*2)
	move.b %d0,65(%a0,%d2.l*2)
	addq.l #1,%d5
	move.l %d5,qp+56
	jra .L817
.L959:
	clr.b %d1
	jra .L870
.L794:
	mov3q.l #2,%d3
	cmp.l %d4,%d3
	jne .L871
	move.l 8(%fp),%a0
	moveq #127,%d1
	mvz.b 6(%a0),%d0
	cmp.l %d0,%d1
	jne .L872
	mvz.b 7(%a0),%d0
	mov3q.l #1,%d2
	cmp.l %d0,%d2
	jcs .L873
	move.l %d0,ls_host_presets
	jra .L817
.L872:
	moveq #125,%d3
	cmp.l %d0,%d3
	jne .L873
	move.l 8(%fp),%a0
	mov3q.l #1,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L873
	move.l %d0,ls_host_p13
	jra .L817
.L871:
	mov3q.l #1,%d2
	cmp.l %d4,%d2
	jge .L790
.L873:
	move.l 8(%fp),%a0
	moveq #126,%d1
	mvz.b 6(%a0),%d0
	cmp.l %d0,%d1
	jne .L875
	move.b 7(%a0),%d0
	mov3q.l #1,%d2
	and.l %d0,%d2
	move.l %d2,fk_claim
	jra .L817
.L875:
	subq.l #2,%d4
	tst.l %d4
	jne .L790
	moveq #11,%d4
	cmp.l %d0,%d4
	jcs .L790
	move.l 8(%fp),%a0
	mvz.b 7(%a0),%d0
	lsr.l #1,%d0
	jne .L790
	move.l 8(%fp),%a0
	mvz.w 6(%a0),%d0
	move.l %d0,ls_in_v
	addq.l #1,ls_in_gen
	jra .L817
.L811:
	subq.l #6,%d4
	tst.l %d4
	jne .L790
	move.l 8(%fp),%a0
	addq.l #6,%a0
	move.l 8(%fp),%d0
	add.l #12,%d0
.L879:
	tst.b (%a0)
	jlt .L790
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L879
	addq.l #1,pc_seq
	clr.l %d0
	lea pc_req,%a0
.L880:
	move.l 8(%fp),%a1
	mov3q.l #6,%d1
	lea 6(%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L880
	addq.l #1,pc_seq
	jra .L817
.L808:
	tst.l %d4
	jeq .L790
	move.l 8(%fp),%a0
	mov3q.l #1,%d2
	move.b 6(%a0),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jcs .L790
	jne .L882
	moveq #17,%d3
	cmp.l %d4,%d3
	jne .L790
	move.l 8(%fp),%a0
	addq.l #7,%a0
	move.l 8(%fp),%d1
	add.l #23,%d1
.L885:
	mvz.b (%a0),%d2
	moveq #111,%d4
	cmp.l %d2,%d4
	jcs .L790
	addq.l #1,%a0
	cmp.l %a0,%d1
	jne .L885
.L882:
	addq.l #1,led_gen
	move.b %d0,led_req_mode
	clr.l %d0
	lea led_req,%a0
.L886:
	move.l 8(%fp),%a3
	mvz.b 6(%a3),%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L887
	moveq #16,%d3
	cmp.l %d0,%d3
	jne .L888
.L887:
	addq.l #1,led_gen
	jra .L817
.L888:
	move.l 8(%fp),%a1
	lea 7(%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	jra .L886
.L810:
	moveq #14,%d5
	cmp.l %d0,%d5
	jcs .L790
	mvz.w #21504,%d1
	btst %d0,%d1
	jeq .L790
	move.l 8(%fp),%a0
	moveq #31,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L790
	mov3q.l #4,%d2
	cmp.l %d4,%d2
	jge .L890
	mvz.b 10(%a0),%d0
	cmp.l %d0,%d1
	jcs .L790
	mov3q.l #7,%d3
	cmp.l %d4,%d3
	jne .L890
	mvz.b 12(%a0),%d0
	cmp.l %d0,%d1
	jcs .L790
.L890:
	addq.l #1,sq_gen
	clr.l %d0
	lea sq_req,%a0
.L892:
	cmp.l %d4,%d0
	jge .L960
	moveq #127,%d2
	move.l 8(%fp),%a1
	move.b 6(%a1,%d0.l),%d1
	and.l %d2,%d1
.L891:
	move.b %d1,(%a0,%d0.l)
	addq.l #1,%d0
	mov3q.l #7,%d3
	cmp.l %d0,%d3
	jne .L892
	addq.l #1,sq_gen
	jra .L817
.L960:
	clr.b %d1
	jra .L891
.L797:
	subq.l #2,%d4
	tst.l %d4
	jne .L790
	move.l 8(%fp),%a0
	moveq #31,%d1
	mvz.b 7(%a0),%d0
	cmp.l %d0,%d1
	jcs .L790
	lsl.l #7,%d0
	move.l 8(%fp),%a0
	addq.l #1,pin+56
	mvz.b 6(%a0),%d1
	or.l %d0,%d1
	move.l %d1,pin+4
	jra .L817
.L796:
	move.l %d0,%d1
	moveq #14,%d2
	add.l #-10,%d1
	rems.l %d2,%d6:%d1
	tst.l %d6
	jne .L961
	mov3q.l #3,%d1
.L895:
	mov3q.l #2,%d3
	cmp.l %d4,%d3
	jge .L896
	move.l 8(%fp),%a0
	mov3q.l #2,%d2
	move.b 6(%a0),%d3
	mvz.b %d3,%d5
	cmp.l %d5,%d2
	jcs .L896
	move.b 7(%a0),%d2
	mvz.b %d2,%d7
	move.l %d7,%a0
	mov3q.l #1,%d7
	cmp.l %a0,%d7
	jcs .L896
	tst.l %d6
	jeq .L897
	add.l #-11,%d0
	moveq #14,%d7
	rems.l %d7,%d6:%d0
	tst.l %d6
	jne .L896
.L897:
	mov3q.l #4,%d0
	cmp.l %d1,%d0
	jne .L898
	move.l 8(%fp),%a0
	mvz.b 9(%a0),%d0
	lsr.l #3,%d0
	jeq .L898
.L896:
	addq.l #1,ux+12
	jra .L790
.L961:
	mov3q.l #4,%d1
	jra .L895
.L898:
	ext.w %d3
	tst.b %d2
	jne .L899
	move.l %d5,%a0
	add.l #ux,%a0
	mvz.b 3948(%a0),%d0
	mov3q.l #4,%d7
	cmp.l %d1,%d7
	jne .L900
	move.l 8(%fp),%a0
	mvz.b 9(%a0),%d2
	cmp.l %d0,%d2
	jeq .L901
.L899:
	move.w %d3,%d0
	mulu.w #1280,%d0
	move.l %d0,%a0
	add.l #ux+40,%a0
	mvz.w #128,%d0
.L902:
	clr.b (%a0)
	subq.l #1,%d0
	lea (10,%a0),%a0
	tst.l %d0
	jne .L902
	mov3q.l #4,%d0
	cmp.l %d1,%d0
	jne .L962
.L901:
	move.l 8(%fp),%a0
	move.b 9(%a0),%d2
.L903:
	lea ux,%a0
	lea (%a0,%d5.l),%a1
	move.b %d2,3948(%a1)
	move.l 8(%fp),%a1
	moveq #127,%d2
	mulu.w #1280,%d3
	move.b 8(%a1),%d0
	lea (%a1,%d1.l),%a2
	addq.l #1,%d1
	and.l %d2,%d0
	move.b %d0,36(%a0,%d5.l)
.L904:
	move.l %d1,%d0
	add.l #12,%d0
	cmp.l %d4,%d0
	jlt .L909
	addq.l #1,ux+8
	jra .L817
.L962:
	clr.b %d2
	jra .L903
.L909:
	move.b 6(%a2),%d0
	jmi .L905
	ext.w %d0
	move.l %d3,%a0
	mulu.w #10,%d0
	lea 40(%a0,%d0.l),%a1
	sub.l %a0,%a0
	add.l #ux,%a1
.L906:
	move.b 7(%a2,%a0.l),%d2
	moveq #94,%d5
	move.l %d2,%d0
	add.l #-32,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d5
	jcs .L907
	move.b %d2,(%a1,%a0.l)
	addq.l #1,%a0
	moveq #9,%d0
	cmp.l %a0,%d0
	jne .L906
.L907:
	clr.b %d6
	move.b %d6,(%a1,%a0.l)
.L905:
	lea (14,%a2),%a2
	add.l #14,%d1
	jra .L904
.L793:
	move.l 8(%fp),%a0
	moveq #96,%d0
	moveq #64,%d2
	move.b 6(%a0),%d1
	and.l %d1,%d0
	cmp.l %d0,%d2
	jne .L963
	tst.l %d4
	jeq .L790
	mov3q.l #1,%a1
	mov3q.l #2,%d0
.L910:
	cmp.l %d4,%d0
	jne .L790
	mvz.b %d1,%d0
	moveq #111,%d3
	cmp.l %d0,%d3
	jcs .L790
	moveq #-128,%d0
	or.l %d1,%d0
	move.l 8(%fp),%a0
	move.b %d0,-32(%fp)
	move.b 7(%a0),-31(%fp)
	tst.l %a1
	jne .L964
	move.b 8(%a0),%d0
.L913:
	move.b %d0,-30(%fp)
	moveq #16,%d3
	move.l 1094559344,%a0
	move.l 1094559356,%d2
	move.w -66825036,%d0
	mvz.w %d0,%d0
	sub.l %d2,%d0
	mvz.w -66825028,%d2
	add.l %a0,%d0
	move.l 1094559352,%a0
	add.l %d4,%a0
	sub.l %d2,%d0
	and.l #4095,%d0
	mvz.w #4096,%d2
	sub.l %d0,%d2
	moveq #112,%d0
	and.l %d0,%d1
	cmp.l %d1,%d3
	jne .L914
	tst.l %a1
	jne .L967
	move.l 8(%fp),%a1
	tst.b 8(%a1)
	jeq .L967
	mvz.w #512,%d0
.L915:
	add.l %a0,%d0
	cmp.l %d0,%d2
	jge .L916
	addq.l #1,din_drop
	jra .L817
.L963:
	sub.l %a1,%a1
	mov3q.l #3,%d0
	jra .L910
.L964:
	clr.b %d0
	jra .L913
.L914:
	lsr.l #5,%d1
	jeq .L967
	mvz.w #1536,%d0
	jra .L915
.L967:
	moveq #8,%d0
	jra .L915
.L916:
	mov3q.l #3,-(%sp)
	pea -32(%fp)
	move.l %d4,-(%sp)
	jsr 1074288478
	lea (12,%sp),%sp
	addq.l #1,din_sent
	jra .L817
.L798:
	subq.l #3,%d4
	tst.l %d4
	jne .L790
	move.l 8(%fp),%a0
	moveq #11,%d1
	mvz.b 6(%a0),%d0
	cmp.l %d0,%d1
	jcs .L790
	tst.b 7(%a0)
	jlt .L790
	mvz.b 8(%a0),%d1
	lsr.l #3,%d1
	jne .L790
	moveq #127,%d1
	and.l -2147457096,%d1
	lea ar,%a0
	move.l 8(%fp),%a1
	move.b %d1,48(%a0,%d0.l)
	mvz.b 8(%a1),%d1
	mvz.b 7(%a1),%d0
	mvz.b 6(%a1),%d2
	lsl.l #7,%d1
	or.l %d1,%d0
	or.l #-32768,%d0
	move.w %d0,24(%a0,%d2.l*2)
	jra .L817
.L795:
	move.l ux+3880,%d2
	add.l #-10,%d0
	mov3q.l #2,%d1
	cmp.l %d0,%d1
	jcs .L790
	move.l 8(%fp),%a0
	moveq #11,%d3
	move.b 6(%a0),%d1
	mvz.b %d1,%d0
	cmp.l %d0,%d3
	jcs .L790
	mvz.b 7(%a0),%d0
	lsr.l #4,%d0
	jne .L790
	tst.b 8(%a0)
	jlt .L790
	mov3q.l #3,%d6
	cmp.l %d4,%d6
	jge .L921
	tst.b 9(%a0)
	jlt .L790
	mov3q.l #5,%d7
	cmp.l %d4,%d7
	jne .L921
	tst.b 10(%a0)
	jlt .L790
.L921:
	move.l %d2,%d0
	sub.l ux+3884,%d0
	lea ux,%a0
	lsr.l #3,%d0
	jeq .L922
	addq.l #1,ux+28
	jra .L817
.L922:
	mov3q.l #7,%d0
	and.l %d2,%d0
	move.l 8(%fp),%a2
	move.l %d0,%a1
	lea (972,%a1),%a1
	move.b %d1,(%a0,%a1.l*4)
	lea (%a0,%d0.l*4),%a1
	mov3q.l #3,%d1
	move.b 7(%a2),3889(%a1)
	move.b 8(%a2),3890(%a1)
	cmp.l %d4,%d1
	jlt .L923
	clr.b %d3
	move.b %d3,3891(%a1)
.L924:
	clr.b %d1
.L926:
	add.l %d0,%a0
	addq.l #1,%d2
	move.b %d1,3952(%a0)
	move.l %d2,ux+3880
	addq.l #1,ux+16
	jra .L817
.L923:
	move.l 8(%fp),%a2
	subq.l #5,%d4
	move.b 9(%a2),3891(%a1)
	tst.l %d4
	jne .L924
	move.l 8(%fp),%a1
	move.b 10(%a1),%d1
	jra .L926
.L809:
	subq.l #4,%d4
	tst.l %d4
	jne .L790
	move.l 8(%fp),%a0
	addq.l #6,%a0
	move.l 8(%fp),%d1
	add.l #10,%d1
.L929:
	mvz.b (%a0),%d0
	moveq #111,%d2
	cmp.l %d0,%d2
	jcc .L928
	moveq #127,%d3
	cmp.l %d0,%d3
	jne .L790
.L928:
	addq.l #1,%a0
	cmp.l %d1,%a0
	jne .L929
	addq.l #1,pg_gen
	clr.l %d0
	lea pg_req,%a0
.L930:
	move.l 8(%fp),%a1
	mov3q.l #4,%d1
	lea 6(%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L930
	addq.l #1,pg_gen
	jra .L817
.L807:
	tst.l %d4
	jeq .L790
	move.l 8(%fp),%a0
	moveq #127,%d1
	move.b 6(%a0),%d0
	and.l %d1,%d0
	bset #8,%d0
	move.l %d0,splash_req
	jra .L817
.L806:
	add.l #-10,%d0
	moveq #37,%d2
	cmp.l %d0,%d2
	jcs .L790
	move.l 8(%fp),%a0
	moveq #127,%d2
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
	move.b 8(%a0),%d1
	and.l %d2,%d1
	move.b 7(%a0),%d2
	lsl.l %d3,%d1
	and.l %d4,%d2
	lsl.l #7,%d2
	or.l %d2,%d1
	move.b 6(%a0),%d2
	and.l %d4,%d2
	or.l %d2,%d1
	clr.l %d2
.L933:
	cmp.l %d2,%d0
	jgt .L936
	mvz.w %d1,%d1
	lea (-32,%fp),%a0
	clr.l %d0
	lea mask_keys,%a1
	move.l %d1,mask_enc
.L937:
	move.l (%a0)+,(%a1,%d0.l*4)
	moveq #8,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L937
	mov3q.l #1,mask_set
	addq.l #1,masks
	jra .L817
.L936:
	move.w %d2,%d3
	move.l 8(%fp),%a0
	clr.l %d4
	mvz.b 9(%a0,%d2.l),%d6
	mulu.w #7,%d3
.L935:
	btst %d4,%d6
	jeq .L934
	cmp.l #255,%d3
	jgt .L934
	moveq #31,%d5
	mov3q.l #1,%d7
	and.l %d3,%d5
	lsl.l %d5,%d7
	move.l %d3,%d5
	asr.l #5,%d5
	or.l %d7,-32(%fp,%d5.l*4)
.L934:
	addq.l #1,%d4
	addq.l #1,%d3
	mov3q.l #7,%d7
	cmp.l %d4,%d7
	jne .L935
	addq.l #1,%d2
	jra .L933
.L801:
	mov3q.l #5,%d2
	cmp.l %d4,%d2
	jge .L938
	move.l 8(%fp),%a0
	moveq #63,%d3
	move.b 7(%a0),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L938
	move.b 8(%a0),%d4
	jmi .L938
	mvz.b 9(%a0),%d3
	lsr.l #6,%d3
	jne .L938
	mvz.b 10(%a0),%d3
	moveq #16,%d6
	cmp.l %d3,%d6
	jcs .L938
	add.l #-13,%d0
	moveq #32,%d7
	cmp.l %d0,%d7
	jge .L968
.L938:
	clr.b %d0
	addq.l #1,rx_bad
	move.b %d0,st_valid
	jra .L789
.L941:
	move.l 8(%fp),%a1
	moveq #94,%d5
	move.b 12(%a1,%a0.l),%d3
	add.l #-32,%d3
	mvz.b %d3,%d3
	cmp.l %d3,%d5
	jcc .L940
	clr.b %d6
	addq.l #1,rx_bad
	move.b %d6,st_valid
	jra .L789
.L940:
	addq.l #1,%a0
.L939:
	cmp.l %d0,%a0
	jlt .L941
	moveq #44,%d7
	ext.w %d1
	muls.l %d7,%d2
	lea txt_st,%a1
	move.l 8(%fp),%a2
	mulu.w #44,%d1
	lea (9,%a2),%a3
	lea (10,%a2),%a4
	move.b %d4,(%a1,%d2.l)
	lea (11,%a2),%a5
	lea (%a1,%d1.l),%a0
	clr.l %d1
	move.b (%a3),1(%a1,%d2.l)
	move.b (%a4),2(%a1,%d2.l)
	move.b (%a5),3(%a1,%d2.l)
	move.b %d0,4(%a1,%d2.l)
.L942:
	cmp.l %d0,%d1
	jlt .L943
	clr.b %d1
	add.l %d2,%a1
	move.b %d1,8(%a1,%d0.l)
	jra .L1048
.L968:
	sub.l %a0,%a0
	jra .L939
.L943:
	move.l 8(%fp),%a2
	lea 12(%a2,%d1.l),%a3
	move.b (%a3),8(%a0,%d1.l)
	addq.l #1,%d1
	jra .L942
.L800:
	tst.l %d4
	jeq .L790
	lea txt_st+4,%a0
	moveq #64,%d0
.L945:
	clr.b (%a0)
	subq.l #1,%d0
	lea (44,%a0),%a0
	tst.l %d0
	jne .L945
	jra .L1048
.L799:
	mov3q.l #5,%d1
	cmp.l %d4,%d1
	jge .L790
	move.l 8(%fp),%a0
	moveq #15,%d4
	move.b 6(%a0),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d4
	jcs .L790
	add.l #-13,%d0
	moveq #11,%d5
	cmp.l %d0,%d5
	jlt .L790
	move.l 8(%fp),%a0
	lea bind_gen,%a1
	addq.l #1,(%a1,%d2.l*4)
	move.b 7(%a0),%d4
	mvz.b %d4,%d5
	lsr.l #6,%d5
	jeq .L948
	st %d4
.L948:
	moveq #20,%d7
	ext.w %d1
	muls.l %d7,%d2
	lea bind_in,%a0
	move.l 8(%fp),%a2
	mulu.w #20,%d1
	lea (8,%a2),%a3
	lea (9,%a2),%a4
	move.b %d4,(%a0,%d2.l)
	lea (10,%a2),%a5
	move.b (%a3),1(%a0,%d2.l)
	lea (11,%a2),%a3
	move.b (%a4),2(%a0,%d2.l)
	move.b (%a5),3(%a0,%d2.l)
	move.b (%a3),4(%a0,%d2.l)
	move.b %d0,5(%a0,%d2.l)
	move.l %d1,%a0
	clr.l %d1
	add.l #bind_in,%a0
.L949:
	cmp.l %d0,%d1
	jlt .L951
	move.l 8(%fp),%a0
	mvz.b 6(%a0),%d0
	addq.l #1,(%a1,%d0.l*4)
	jra .L817
.L951:
	move.l 8(%fp),%a4
	moveq #94,%d5
	move.b 12(%a4,%d1.l),%d2
	move.l %d2,%d4
	add.l #-32,%d4
	mvz.b %d4,%d4
	cmp.l %d4,%d5
	jcc .L950
	move.b %d3,%d2
.L950:
	move.b %d2,6(%a0,%d1.l)
	addq.l #1,%d1
	jra .L949
.L900:
	tst.l %d0
	jne .L899
	jra .L903
	.size	rui_sysex, .-rui_sysex
	.align	2
	.type	ov_suffix, @function
ov_suffix:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l 16(%sp),%d1
	clr.l %d0
.L1050:
	move.l 20(%sp),%a0
	tst.b (%a0,%d0.l)
	jne .L1051
	cmp.l %d1,%d0
	jle .L1056
.L1054:
	clr.l %d0
.L1049:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L1051:
	addq.l #1,%d0
	jra .L1050
.L1055:
	move.l 20(%sp),%a2
	mvs.b (%a0,%a1.l),%d2
	mvs.b (%a2,%a1.l),%d1
	cmp.l %d2,%d1
	jne .L1054
	addq.l #1,%a1
.L1052:
	cmp.l %a1,%d0
	jne .L1055
	mov3q.l #1,%d0
	jra .L1049
.L1056:
	add.l 12(%sp),%d1
	sub.l %a1,%a1
	move.l %d1,%a0
	sub.l %d0,%a0
	jra .L1052
	.size	ov_suffix, .-ov_suffix
	.text
.LC1:
	.string	"List"
.LC2:
	.string	"Browser"
.LC3:
	.string	"MenuView"
.LC4:
	.string	"QuickMuteMenuView"
.LC5:
	.string	"Window"
.LC6:
	.string	"ListView"
	.text
	.align	2
	.type	overlay, @function
overlay:
	lea (-20,%sp),%sp
	move.l 24(%sp),%d0
	movem.l #7180,(%sp)
	cmp.l ov_vt.l,%d0
	jne .L1058
.L1070:
	move.l ov_is,%d0
	jra .L1057
.L1058:
	move.l %d0,%d1
	add.l #-1073742852,%d1
	move.l %d0,ov_vt
	clr.l ov_is
	clr.l ov_list
	addq.l #1,ov_n
	cmp.l #2997243,%d1
	jls .L1060
.L1061:
	clr.l %d0
.L1057:
	movem.l (%sp),#7180
	lea (20,%sp),%sp
	rts
.L1060:
	mov3q.l #3,%d1
	and.l %d0,%d1
	tst.l %d1
	jne .L1061
	move.l %d0,%a0
	move.l -4(%a0),%d0
	move.l %d0,%d1
	add.l #-1073742848,%d1
	cmp.l #2997247,%d1
	jhi .L1061
	btst #0,%d0
	jne .L1061
	move.l %d0,%a0
	move.l 4(%a0),%a2
	move.l %a2,%d0
	add.l #-1073742848,%d0
	cmp.l #2997247,%d0
	jhi .L1061
.L1062:
	move.b (%a2),%d0
	moveq #9,%d1
	add.l #-48,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcc .L1063
	clr.l %d2
.L1064:
	tst.b (%a2,%d2.l)
	jne .L1065
	pea .LC6
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	lea ov_suffix,%a3
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jne .L1067
	pea .LC1
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jne .L1067
	pea .LC2
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
.L1067:
	pea .LC3
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	move.l %d0,ov_list
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1068
	moveq #17,%d1
	cmp.l %d2,%d1
	jne .L1069
	pea .LC4
	pea 17.w
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
.L1069:
	move.l %d0,ov_is
	jra .L1070
.L1063:
	addq.l #1,%a2
	jra .L1062
.L1065:
	addq.l #1,%d2
	moveq #48,%d0
	cmp.l %d2,%d0
	jne .L1064
	jra .L1061
.L1068:
	pea .LC5
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1071
	mov3q.l #1,ov_is
	jra .L1070
.L1071:
	lea ov_names,%a4
	clr.l %d3
.L1075:
	move.l (%a4)+,%a0
	clr.l %d0
.L1072:
	tst.b (%a0,%d0.l)
	jne .L1073
	cmp.l %d0,%d2
	jne .L1074
	move.l %a0,-(%sp)
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L1074
	mov3q.l #1,ov_is
.L1074:
	addq.l #1,%d3
	moveq #14,%d0
	cmp.l %d3,%d0
	jne .L1075
	jra .L1070
.L1073:
	addq.l #1,%d0
	jra .L1072
	.size	overlay, .-overlay
	.align	2
	.type	sv_tick, @function
sv_tick:
	lea (-52,%sp),%sp
	clr.l %d1
	movem.l #31996,(%sp)
	move.l 56(%sp),%a4
	sub.l %a5,%a5
	clr.l sv+80
	clr.l sv+128
	move.l 28(%a4),%a2
	sub.l %a6,%a6
	lea (20,%a4),%a0
	clr.l %d0
	clr.l sv+148
	mov3q.l #1,sv+144
	clr.l %d7
	clr.l %d5
	clr.l %d3
	move.b 1093765506,%d6
	move.l %a0,48(%sp)
	mvz.b %d6,%d4
.L1087:
	tst.l %a2
	jeq .L1100
	cmp.l 48(%sp),%a2
	jeq .L1100
	move.l 8(%a2),%a3
	tst.l %a3
	jne .L1088
.L1109:
	clr.l %d2
.L1089:
	move.l sv+128,%a2
	tst.l %a2
	jeq .L1114
	addq.l #1,sv+136
	tst.l sv+144
	jne .L1115
	tst.l 140(%a2)
	jeq .L1115
	moveq #11,%d0
	cmp.l %d4,%d0
	jlt .L1115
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
	jeq .L1115
	move.l (%a2),%a0
	clr.l -(%sp)
	move.l %a2,-(%sp)
	move.l 96(%a0),%a0
	jsr (%a0)
	moveq #1,%d0
	addq.l #1,sv+140
	addq.l #8,%sp
	move.b %d0,32(%a4)
.L1115:
	lea (140,%a2),%a2
	move.l (%a2),sv+132
.L1114:
	tst.l %d2
	jne .L1116
	move.l %d4,%d0
	addq.l #1,%d0
	cmp.l ls_smpl.l,%d0
	jne .L1118
	moveq #11,%d1
	cmp.l %d4,%d1
	jlt .L1118
	move.l sv+148,%d2
	tst.l %d2
	jeq .L1118
.L1141:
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
	jeq .L1118
	tst.b sv.l
	jeq .L1119
	mvz.b sv+1,%d0
	cmp.l %d4,%d0
	jne .L1119
	mvz.b sv+2,%d0
	cmp.l %d0,%d5
	jeq .L1120
.L1119:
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
.L1120:
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	seq %d4
	move.b sv,%d5
	neg.l %d4
	move.b %d4,sv+3
	tst.b %d5
	jeq .L1123
	mov3q.l #1,%d1
	cmp.l %d2,%d1
	jeq .L1124
.L1123:
	mov3q.l #-1,%d0
.L1125:
	move.l 60(%sp),%a0
	move.l %d0,sv+116
	cmp.l sv+20.l,%a0
	jeq .L1131
	clr.l sv+16
	sub.l %a0,%a0
.L1132:
	move.l 60(%sp),%d1
	move.l st+4,%a1
	move.l %d1,sv+20
	move.l sv+12,%d1
	move.l st+972,%d7
	tst.b %d5
	jeq .L1133
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jne .L1134
.L1133:
	clr.l %d3
.L1135:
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
	jne .L1136
	move.l sv+104,%a0
	cmp.l sv+88.l,%a0
	jne .L1136
	tst.l %d2
	jeq .L1137
	move.l st+8,%d1
	moveq #19,%d4
	sub.l sv+108,%d1
	cmp.l %d1,%d4
	jge .L1137
.L1136:
	moveq #1,%d1
	move.b %d1,sv+102
.L1137:
	move.b %d0,sv+100
	mvz.b %d6,%d0
	mvz.b sv+9,%d1
	cmp.l %d0,%d1
	jeq .L1086
	tst.l %d3
	jeq .L1139
	addq.l #1,sv+72
	mov3q.l #-1,st+20
	mov3q.l #1,st+344
.L1140:
	moveq #1,%d0
	move.b %d6,sv+9
	move.b %d0,32(%a4)
.L1086:
	movem.l (%sp),#31996
	lea (52,%sp),%sp
	rts
.L1088:
	move.l (%a3),%d2
	tst.l %d3
	jeq .L1090
	cmp.l #1075718412,%d2
	jeq .L1091
	cmp.l #1075712228,%d2
	jeq .L1091
	cmp.l #1075719596,%d2
	jeq .L1091
	cmp.l #1075717140,%d2
	jne .L1090
.L1091:
	move.l (%a2),%a2
.L1092:
	addq.l #1,%d7
	moveq #16,%d2
	cmp.l %d7,%d2
	jne .L1087
.L1100:
	cmp.l sv+84.l,%d0
	jne .L1104
	cmp.l sv+88.l,%a6
	jeq .L1105
.L1104:
	move.l %d0,sv+84
	move.l %a6,sv+88
	clr.l sv+96
.L1106:
	move.l %d7,sv+92
	tst.l %d5
	jeq .L1107
	moveq #16,%d0
	cmp.l %d7,%d0
	jeq .L1107
	tst.l %a2
	jne .L1108
.L1107:
	clr.l sv+80
	jra .L1109
.L1090:
	move.l %d2,%a6
	cmp.l #1075721468,%d2
	jne .L1093
	move.l %a3,sv+80
	mov3q.l #1,%d5
.L1094:
	tst.l %d3
	jeq .L1096
	lea sv_covers,%a0
	sub.l %a1,%a1
.L1097:
	cmp.l (%a0),%d2
	jne .L1099
.L1145:
	move.l %d3,%d1
.L1096:
	cmp.l #1076055292,%d2
	seq %d2
	move.l (%a2),%a2
	move.l %a3,%d0
	mvs.b %d2,%d2
	neg.l %d2
	or.l %d2,%d3
	jra .L1092
.L1093:
	cmp.l #1075720560,%d2
	jne .L1095
	mov3q.l #2,%d0
	or.l %d0,%d5
	move.l %a3,sv+128
	jra .L1094
.L1095:
	cmp.l #1075628548,%d2
	jne .L1094
	tst.b 127(%a3)
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d1
	jra .L1094
.L1099:
	addq.l #4,%a0
	addq.l #1,%a1
	moveq #8,%d0
	cmp.l %a1,%d0
	jne .L1097
	move.l %d2,-(%sp)
	move.l %d1,48(%sp)
	jsr overlay
	addq.l #4,%sp
	move.l 44(%sp),%d1
	tst.l %d0
	jne .L1145
	move.l %d3,%a5
	jra .L1096
.L1105:
	move.l sv+96,%d0
	cmp.l #65534,%d0
	jhi .L1106
	addq.l #1,%d0
	move.l %d0,sv+96
	jra .L1106
.L1108:
	mov3q.l #1,%d2
	eor.l %d2,%d3
	or.l %d1,%d3
	tst.l %a5
	jeq .L1111
	cmp.l #1076055292,%a6
	jeq .L1111
	moveq #59,%d1
	cmp.l sv+96.l,%d1
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d3
.L1111:
	mov3q.l #1,%d2
	and.l %d5,%d2
	move.l %d3,sv+144
	btst #0,%d5
	jne .L1113
	addq.l #1,%d3
	clr.l sv+80
	move.l %d3,sv+148
	jra .L1089
.L1113:
	move.l %d3,%d2
	addq.l #1,%d2
	jra .L1089
.L1124:
	move.l 1100949720,%a2
	move.l %a2,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L1123
	jsr sq_grid
	tst.l %d0
	jeq .L1123
	move.l 348(%a2),%d1
	tst.l %d1
	jeq .L1198
	clr.l %d0
	jra .L1126
.L1128:
	addq.l #1,%d0
.L1126:
	btst %d0,%d1
	jeq .L1128
	jra .L1125
.L1198:
	move.l 344(%a2),%d1
	clr.l %d0
	tst.l %d1
	jeq .L1123
.L1129:
	btst %d0,%d1
	jeq .L1130
	add.l #32,%d0
	jra .L1125
.L1130:
	addq.l #1,%d0
	jra .L1129
.L1131:
	move.l sv+16,%a0
	cmp.l #65534,%a0
	jhi .L1132
	addq.l #1,%a0
	move.l %a0,sv+16
	jra .L1132
.L1134:
	cmp.l commits.l,%d1
	jeq .L1133
	moveq #19,%d0
	cmp.l %a0,%d0
	jcs .L1133
	move.l %a1,%d3
	or.l %d7,%d3
	seq %d3
	mvs.b %d3,%d3
	neg.l %d3
	jra .L1135
.L1139:
	subq.l #2,%d2
	tst.l %d2
	jne .L1140
	addq.l #1,sv+76
	jra .L1140
.L1116:
	moveq #11,%d1
	cmp.l %d4,%d1
	jge .L1141
	clr.l %d2
.L1118:
	tst.b sv.l
	jeq .L1120
	clr.b %d1
	moveq #1,%d4
	lea sv+1,%a0
	move.b (%a0),sv+5
	addq.l #1,sv+60
	move.b %d1,sv
	move.b %d4,sv+4
	move.b %d1,sv+6
	jra .L1120
	.size	sv_tick, .-sv_tick
	.align	2
	.type	enter, @function
enter:
	tst.l st+4
	jne .L1199
	tst.l st
	jeq .L1199
	tst.l st+972
	jeq .L1201
	clr.l st+972
	mov3q.l #6,st+988
.L1201:
	mov3q.l #1,st+4
	jsr ovl_pub
	clr.l st+12
	mov3q.l #-1,st+20
	lea commits,%a0
	moveq #16,%d0
	move.l (%a0),st+24
	addq.l #1,st+48
	lea st+96,%a0
.L1202:
	clr.l (%a0)+
	subq.l #1,%d0
	tst.l %d0
	jne .L1202
	lea st+408,%a0
.L1203:
	clr.l (%a0)+
	moveq #16,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1203
	mvz.b 11(%sp),%d0
	move.b 11(%sp),%d1
	lea (15,%sp),%a0
	move.b (%a0),st+993
	bset #8,%d0
	move.l 4(%sp),%a0
	clr.l st+196
	move.b %d1,st+162
	moveq #1,%d1
	move.l %d0,st+296
	moveq #1,%d0
	move.b %d0,st+161
	move.b %d0,st+163
	move.b %d0,mr+13
	move.b %d0,mr+19
	move.w #4095,%d0
	move.w %d0,ar+60
	move.b %d1,32(%a0)
.L1199:
	rts
	.size	enter, .-enter
	.align	2
	.type	leave, @function
leave:
	tst.l st+4
	jeq .L1206
	clr.l st+4
	jsr ovl_pub
	addq.l #1,st+52
	clr.l st+1038
	clr.l st+1058
	clr.l st+196
	tst.l nk
	jeq .L1208
	moveq #-33,%d0
	moveq #32,%d1
	and.l %d0,st+240
	or.l %d1,st+272
	clr.l nk
.L1208:
	clr.l %d0
	lea kq_nodown,%a1
	lea kq_owed,%a0
.L1209:
	clr.l (%a1,%d0.l)
	moveq #32,%d1
	clr.l (%a0,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L1209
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
	jne .L1210
	clr.l st+1006
	jsr led_restore
.L1210:
	moveq #1,%d0
	move.l 4(%sp),%a0
	move.b %d0,32(%a0)
.L1206:
	rts
	.size	leave, .-leave
	.align	2
	.type	queue_key, @function
queue_key:
	lea (-20,%sp),%sp
	movem.l #1084,(%sp)
	move.l 24(%sp),%d3
	tst.l txsx_test
	jeq .L1213
	move.l st+8,%d0
	mov3q.l #1,txsx_test_on
	add.l txsx_test,%d0
	clr.l txsx_test
	move.l %d0,txsx_test_end
.L1213:
	tst.l kq_owes
	jeq .L1214
	jsr (kq_owed_in.part.0)
.L1214:
	moveq #31,%d1
	mov3q.l #1,%d0
	and.l %d3,%d1
	move.l %d3,%d2
	lsr.l #5,%d2
	lea kq_nodown,%a0
	move.l (%a0,%d2.l*4),%d4
	lsl.l %d1,%d0
	tst.l 28(%sp)
	jeq .L1215
	move.l %d0,%d1
	not.l %d1
	and.l %d4,%d1
	move.l %d1,(%a0,%d2.l*4)
	tst.l kq_owes
	jne .L1216
	move.l st+196,%d1
	moveq #15,%d5
	move.l %d1,%a1
	addq.l #6,%a1
	cmp.l %a1,%d5
	jcc .L1217
.L1216:
	or.l %d0,%d4
	addq.l #1,st+44
	move.l %d4,(%a0,%d2.l*4)
.L1212:
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	rts
.L1215:
	move.l %d4,%d1
	and.l %d0,%d1
	tst.l %d1
	jeq .L1219
	not.l %d0
	and.l %d4,%d0
	move.l %d0,(%a0,%d2.l*4)
	jra .L1212
.L1219:
	move.l st+196,%d1
	moveq #15,%d4
	cmp.l %d1,%d4
	jcc .L1217
	move.l %d1,%a1
	subq.l #1,%a1
	lea st+164,%a0
.L1220:
	tst.l %a1
	jlt .L1221
	mvz.b (%a0,%a1.l*2),%d4
	cmp.l %d4,%d3
	jne .L1222
	move.l %a1,%d3
	add.l %d3,%d3
	move.l %d3,%d4
	add.l #st,%d4
	move.l %d4,%a2
	tst.b 165(%a2)
	jeq .L1221
	add.l %d3,%a0
.L1223:
	addq.l #1,%a1
	cmp.l %d1,%a1
	jlt .L1224
	subq.l #1,%d1
	move.l %d1,st+196
	addq.l #1,st+44
	jra .L1212
.L1222:
	subq.l #1,%a1
	jra .L1220
.L1224:
	addq.l #2,%a0
	move.b (%a0),-2(%a0)
	move.b 1(%a0),-1(%a0)
	jra .L1223
.L1221:
	lea kq_owed,%a0
	move.l (%a0,%d2.l*4),%d1
	move.l %d1,%d3
	and.l %d0,%d3
	tst.l %d3
	jne .L1212
	or.l %d0,%d1
	addq.l #1,kq_owes
	move.l %d1,(%a0,%d2.l*4)
	jra .L1212
.L1217:
	lea st,%a0
	move.l %d1,%d0
	add.l #82,%d0
	move.b %d3,(%a0,%d0.l*2)
	lea (%a0,%d1.l*2),%a0
	addq.l #1,%d1
	move.l %d1,st+196
	move.b 31(%sp),165(%a0)
	jra .L1212
	.size	queue_key, .-queue_key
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
	jeq .L1228
	move.l %d2,-(%sp)
	jsr cu_src_setup
	mvz.b cu+1,%d0
	move.l %d2,%d4
	addq.l #4,%sp
	add.l #-43,%d4
	cmp.l %d0,%d2
	jne .L1230
	move.l 1075597888,%d0
	cmp.l 4(%a2),%d0
	jne .L1230
	move.l 1075596172,%d0
	cmp.l 116(%a2),%d0
	jne .L1230
	move.l 1075597884,%d1
	moveq #9,%d0
	cmp.l %d4,%d0
	jcs .L1234
	lea CSWTCH.598,%a0
	move.l (%a0,%d4.l*4),%d0
.L1231:
	cmp.l %d0,%d1
	jeq .L1228
.L1230:
	lea cu_p2,%a3
	clr.l %d3
	lea CSWTCH.598,%a5
	lea cu_knob,%a4
.L1233:
	moveq #9,%d0
	cmp.l %d4,%d0
	jcs .L1235
	move.l (%a5,%d4.l*4),%d0
.L1232:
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
	jne .L1233
	move.w cu+2,%d0
	move.b %d2,cu+1
	addq.l #1,%d0
	move.w %d0,cu+2
.L1228:
	movem.l (%sp),#15388
	lea (28,%sp),%sp
	rts
.L1234:
	move.l #cu_fm_short,%d0
	jra .L1231
.L1235:
	move.l #cu_fm_short,%d0
	jra .L1232
	.size	cu_setup, .-cu_setup
	.align	2
	.type	isr_send, @function
isr_send:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 16(%sp),%d1
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jeq .L1241
.L1249:
	clr.l %d0
.L1240:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L1241:
#APP
| 2014 "rui.c" 1
	move.w %sr,%d0
| 0 "" 2
#NO_APP
	move.l %d0,%d3
	move.l %d0,%d2
	and.l #1792,%d3
	mvz.w %d2,%d2
	cmp.l #1279,%d3
	jhi .L1243
	and.l #63743,%d0
	or.l #1280,%d0
#APP
| 2018 "rui.c" 1
	move.w %d0,%sr
| 0 "" 2
#NO_APP
.L1243:
	tst.l 1123449384
	jeq .L1244
.L1246:
#APP
| 2023 "rui.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	addq.l #1,sq+388
	jra .L1249
.L1244:
	tst.l 1094562372
	jne .L1246
	move.l %d1,%d0
	add.l 1094562392,%d0
	cmp.l #3800,%d0
	jgt .L1246
	move.l 1094562704,%a0
	tst.l %a0
	jeq .L1246
	move.l 52(%a0),%a0
	tst.l %a0
	jeq .L1246
	move.l 52(%a0),%d0
	move.l 12(%sp),-(%sp)
	move.l %d1,-(%sp)
	jsr 1073752544
#APP
| 2023 "rui.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	mov3q.l #1,%d0
	addq.l #8,%sp
	jra .L1240
	.size	isr_send, .-isr_send
	.align	2
	.globl	rin_slow
	.type	rin_slow, @function
rin_slow:
	clr.b %d0
	link.w %fp,#-120
	movem.l #1148,(%sp)
	move.b %d0,hook_gate+2
	addq.l #1,rin+4
	tst.b hook_gate+4.l
	jeq .L1257
	clr.b %d1
	mvz.w #450,%d3
	move.l %d3,rin
	move.b %d1,hook_gate+4
.L1257:
	tst.l 1094562372
	jne .L1258
	mov3q.l #1,txsx_gap
.L1258:
	move.l rin+12,%d2
	tst.l %d2
	jeq .L1259
	subq.l #1,rin+12
	mov3q.l #1,%d2
.L1259:
	move.l 1100784300,%d0
	mvz.b %d0,%d0
	tst.l %d0
	jne .L1260
	addq.l #1,rin+8
	tst.l fp+8
	jeq .L1260
	move.l fp,%d0
	addq.l #1,%d0
	move.l %d0,fp
	moveq #12,%d1
	cmp.l %d0,%d1
	jcc .L1260
	move.l fp+8,%a0
	lea fp,%a1
	move.l (%a1),%d0
	move.l 1123449124,%d3
	tst.l fp+12
	jeq .L1261
	move.l (%a1),%d1
	moveq #28,%d4
	sub.l fp+12,%d1
	cmp.l %d1,%d4
	jcc .L1260
.L1261:
	cmp.l %a0,%d3
	seq %d4
	lsl.l #8,%d0
	lea (-90,%fp),%a1
	clr.l %d1
	move.l %a1,%d5
	neg.l %d4
.L1262:
	move.l %d5,%a2
	addq.l #1,%d1
	clr.l (%a2)+
	moveq #9,%d6
	move.l %a2,%d5
	cmp.l %d1,%d6
	jne .L1262
	cmp.l %a0,%d3
	jeq .L1263
	mov3q.l #1,%d1
	move.l 72(%a0),%d3
	and.l %d3,%d1
	btst #0,%d3
	jne .L1263
	move.l %d3,%a0
	add.l #-1073741824,%a0
	cmp.l #129892303,%a0
	jhi .L1263
.L1264:
	move.l %d3,%a0
	moveq #36,%d5
	lea 4(%a0,%d1.l),%a2
	move.l (%a2),(%a1,%d1.l)
	addq.l #4,%d1
	cmp.l %d1,%d5
	jne .L1264
.L1263:
	move.w #19969,%a0
	move.l #-260222380,%d6
	move.b %d4,-48(%fp)
	move.l %d6,-54(%fp)
	move.w %a0,-50(%fp)
	cmp.l #191999,%d0
	jhi .L1281
	mvz.w #1500,%d3
	divu.l %d3,%d0
.L1265:
	move.b %d0,-47(%fp)
	lea (-46,%fp),%a0
	clr.l %d1
.L1266:
	moveq #28,%d4
	moveq #21,%d5
	move.l (%a1)+,%d0
	move.l %d0,%d3
	lsr.l %d4,%d3
	moveq #127,%d6
	moveq #14,%d4
	addq.l #1,%d1
	addq.l #5,%a0
	move.b %d3,-5(%a0)
	move.l %d0,%d3
	lsr.l %d5,%d3
	moveq #9,%d5
	and.l %d6,%d3
	move.b %d3,-4(%a0)
	move.l %d0,%d3
	lsr.l %d4,%d3
	and.l %d6,%d3
	move.b %d3,-3(%a0)
	move.l %d0,%d3
	lsr.l #7,%d3
	and.l %d6,%d0
	and.l %d6,%d3
	move.b %d0,-1(%a0)
	move.b %d3,-2(%a0)
	cmp.l %d1,%d5
	jne .L1266
	moveq #-9,%d6
	pea 54.w
	pea -54(%fp)
	move.b %d6,-1(%fp)
	jsr isr_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1260
	lea fp,%a0
	move.l (%a0),fp+12
	addq.l #1,fp+16
.L1260:
	move.l 1123623180,%d1
	move.l qp,%d3
	move.l %d1,-96(%fp)
	move.l qp+8,%d6
	tst.l qp+12
	jne .L1268
	tst.l %d1
	sne %d0
	mov3q.l #1,qp+12
	move.l #1123623184,%a0
	move.l %d1,qp+16
	move.l (%a0),qp+20
	mov3q.l #-1,qp+28
	mvs.b %d0,%d0
	neg.l %d0
	move.l %d0,qp+24
.L1268:
	tst.l qp+24
	jne .L1269
	move.l -96(%fp),%d1
	cmp.l qp+16.l,%d1
	jne .L1270
	move.l qp+20,%d4
	cmp.l 1123623184.l,%d4
	jeq .L1269
.L1270:
	mov3q.l #1,qp+24
.L1269:
	tst.l qp+4
	jeq .L1273
	move.l -96(%fp),%d4
	mvz.b %d4,%d4
	move.l %d4,-(%sp)
	jsr qp_word
	addq.l #4,%sp
	move.l %d0,%d5
	cmp.l qp+28.l,%d0
	jne .L1272
	cmp.l qp+36.l,%d6
	jeq .L1273
.L1272:
	move.l 1100784300,%d0
	moveq #11,%d1
	sub.l qp+32,%d0
	cmp.l %d0,%d1
	jcs .L1274
.L1275:
	mov3q.l #1,%d2
.L1273:
	move.l rin,%d0
	tst.l %d0
	jeq .L1278
	subq.l #1,%d0
	move.l %d0,rin
.L1279:
	moveq #1,%d0
	move.b %d0,hook_gate+2
	jra .L1256
.L1281:
	moveq #127,%d0
	jra .L1265
.L1274:
	moveq #14,%d0
	lsr.l #7,%d4
	move.l %d3,%d1
	move.l #-260222380,%a0
	and.l #4095,%d1
	move.w #11521,%a1
	move.b %d4,-47(%fp)
	moveq #127,%d4
	and.l %d4,%d3
	pea 13.w
	pea -54(%fp)
	move.b %d0,-48(%fp)
	moveq #127,%d0
	move.l %a0,-54(%fp)
	lsr.l #7,%d1
	and.l -96(%fp),%d0
	move.w %a1,-50(%fp)
	move.b %d3,-45(%fp)
	move.b %d1,-44(%fp)
	move.b %d0,-46(%fp)
	mov3q.l #7,%d0
	and.l %d5,%d0
	move.b %d0,-43(%fp)
	moveq #-9,%d0
	move.b %d0,-42(%fp)
	jsr isr_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1275
	move.l qp+40,%d0
	tst.l %d0
	jeq .L1276
	move.l qp+84,%a0
	move.l qp+32,%d1
	tst.l %a0
	jeq .L1277
	move.l 1100784300,%a1
	sub.l %d1,%a1
	cmp.l %a0,%a1
	jcc .L1276
.L1277:
	move.l 1100784300,%d3
	sub.l %d1,%d3
	move.l %d3,qp+84
.L1276:
	move.l %d5,qp+28
	move.l #1100784300,%a0
	move.l %d6,qp+36
	move.l (%a0),qp+32
	addq.l #1,%d0
	move.l %d0,qp+40
	jra .L1273
.L1278:
	tst.l %d2
	jne .L1279
.L1256:
	movem.l -120(%fp),#1148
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
	jeq .L1316
.L1318:
	clr.l %d0
.L1317:
	rts
.L1316:
	mvz.b %d1,%d0
	move.l %d0,%a1
	moveq #11,%d0
	cmp.l %a1,%d0
	jlt .L1318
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
	jra .L1317
	.size	smpl_hold, .-smpl_hold
	.align	2
	.globl	rui_uart
	.type	rui_uart, @function
rui_uart:
	lea (-40,%sp),%sp
	movem.l #19468,(%sp)
	tst.b ov_on.l
	jne .L1330
	tst.b ovp_on.l
	jne .L1330
	tst.b ovt_on.l
	jne .L1330
	clr.l %d2
	tst.b ovm_on.l
	jeq .L1321
.L1335:
	move.l 44(%sp),%a0
	subq.l #1,%a0
	sub.l %a6,%a6
	lea rui_uart_raw,%a3
	move.l %a0,20(%sp)
	jra .L1326
.L1322:
	move.l 48(%sp),%a0
	mvz.b (%a0,%d2.l),%d0
	addq.l #1,%d2
	move.l %d0,-(%sp)
	jsr uart_byte
	addq.l #4,%sp
.L1321:
	cmp.l 44(%sp),%d2
	jlt .L1322
	clr.l %d0
.L1319:
	movem.l (%sp),#19468
	lea (40,%sp),%sp
	rts
.L1327:
	move.l 48(%sp),%a0
	move.l %d2,%d3
	addq.l #1,%d3
	mvz.b (%a0,%a6.l),%d0
	move.l %d0,-(%sp)
	jsr uart_byte
	move.b %d0,28(%sp,%d2.l)
	addq.l #4,%sp
	moveq #16,%d0
	cmp.l %d3,%d0
	jeq .L1324
	cmp.l 20(%sp),%a6
	jne .L1325
.L1324:
	pea 24(%sp)
	move.l %d3,-(%sp)
	jsr (%a3)
	addq.l #8,%sp
	clr.l %d3
.L1325:
	addq.l #1,%a6
	move.l %d3,%d2
.L1326:
	cmp.l 44(%sp),%a6
	jlt .L1327
	mov3q.l #1,%d0
	jra .L1319
.L1330:
	clr.l %d2
	jra .L1335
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
	jcc .L1337
.L1341:
	clr.l %d0
.L1336:
	move.l (%sp)+,%d2
	rts
.L1337:
	tst.l sq
	jeq .L1339
	move.l sq+4,%a0
	move.l %a0,%d2
	btst %d1,%d2
	jeq .L1339
	addq.l #1,sq+448
	mov3q.l #1,%d0
	jra .L1336
.L1339:
	tst.l %d0
	jlt .L1342
	moveq #63,%d2
	cmp.l %d0,%d2
	jlt .L1343
.L1340:
	lea pc,%a0
	move.b %d0,48(%a0,%d1.l)
	moveq #1,%d0
	lea st+8,%a1
	move.l (%a1),(%a0,%d1.l*4)
	move.b %d0,60(%a0,%d1.l)
	jra .L1341
.L1342:
	clr.b %d0
	jra .L1340
.L1343:
	moveq #63,%d0
	jra .L1340
	.size	rui_rec_note, .-rui_rec_note
	.align	2
	.globl	sq_fire
	.type	sq_fire, @function
sq_fire:
	lea (-24,%sp),%sp
	moveq #11,%d0
	movem.l #3132,(%sp)
	move.l 28(%sp),%d2
	addq.l #1,sq+364
	lea sq,%a2
	cmp.l %d2,%d0
	jcs .L1350
	mov3q.l #1,%d1
	cmp.l 1079807120.l,%d1
	jeq .L1352
	clr.l sq+540
	clr.l sq+544
.L1350:
	movem.l (%sp),#3132
	lea (24,%sp),%sp
	rts
.L1352:
	move.l %d2,%a0
	add.l #1079807210,%a0
	move.b (%a0),%d3
	move.l sq+540,%a1
	move.l %a1,%d1
	lsr.l %d2,%d1
	mov3q.l #1,%d0
	move.l %d2,%a0
	add.l #sq,%a0
	and.l %d1,%d0
	mvz.b %d3,%d4
	btst #0,%d1
	jeq .L1354
	mvz.b 516(%a0),%d1
	cmp.l %d4,%d1
	jeq .L1355
.L1356:
	clr.l %d0
.L1354:
	mov3q.l #1,%d1
	lsl.l %d2,%d1
	move.l %a1,%d5
	move.b %d3,516(%a0)
	move.b 35(%sp),528(%a0)
	or.l %d1,%d5
	move.l sq+360,%d1
	move.l %d5,sq+540
	btst #8,%d1
	jeq .L1358
	tst.l %d0
	jne .L1350
	tst.l %d4
	jeq .L1359
	tst.l sq+544
	jeq .L1360
.L1359:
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
.L1360:
	lsr.l #7,%d4
	jne .L1350
	tst.l (%a2)
	jeq .L1350
	move.l sq+8,%d0
	btst %d2,%d0
	jeq .L1350
	moveq #127,%d0
	and.l 32(%sp),%d0
	move.l #85760,%d1
	move.l %d2,%a0
	add.l #1079807269,%a0
	move.b (%a0),%d5
	muls.l %d1,%d0
	move.w %d5,%a1
	move.l %d0,%a0
	move.l #85689,%d0
	add.l #1081989347,%a0
	mvz.b (%a0,%d0.l),%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L1361
	mvz.w #917,%d0
	muls.l %d2,%d0
	add.l #709,%d0
	move.b (%a0,%d0.l),%d0
	jpl .L1363
	moveq #127,%d0
.L1363:
#APP
| 2014 "rui.c" 1
	move.w %sr,%d1
| 0 "" 2
#NO_APP
	move.l %d1,%d5
	move.l %d1,%d4
	and.l #1792,%d5
	mvz.w %d4,%d4
	cmp.l #1792,%d5
	jeq .L1365
	and.l #63743,%d1
	or.l #1792,%d1
#APP
| 2018 "rui.c" 1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
.L1365:
	move.l sq+268,%d1
	sub.l sq+272,%d1
	lsr.l #5,%d1
	jeq .L1366
	addq.l #1,sq+380
.L1367:
#APP
| 2023 "rui.c" 1
	move.w %d4,%sr
| 0 "" 2
#NO_APP
	jra .L1350
.L1355:
	mvz.b 528(%a0),%d1
	cmp.l 32(%sp),%d1
	jeq .L1356
	addq.l #1,sq+548
	mov3q.l #1,sq+544
	jra .L1354
.L1358:
	tst.l %d0
	jne .L1350
	jra .L1360
.L1361:
	move.l #85683,%d0
	move.b (%a0,%d0.l),%d0
	move.l #85684,%d1
	mvz.b (%a0,%d1.l),%d1
	mvz.b %d0,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	moveq #127,%d1
	cmp.l %d0,%d1
	jcc .L1363
	moveq #127,%d0
	jra .L1363
.L1366:
	moveq #31,%d1
	and.l sq+268,%d1
	move.l #1100784300,%a3
	move.l %d1,%d5
	addq.l #2,%d1
	lsl.l #3,%d5
	lsl.l #3,%d1
	move.l (%a3),12(%a2,%d5.l)
	move.b %d0,18(%a2,%d5.l)
	move.w %a1,%d0
	move.b %d2,(%a2,%d1.l)
	move.b %d3,1(%a2,%d1.l)
	addq.l #1,sq+268
	addq.l #1,sq+368
	move.b %d0,19(%a2,%d5.l)
	jra .L1367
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
	jcc .L1381
	clr.l %d2
.L1381:
	tst.l sq+348
	jne .L1382
	move.l %d2,sq+352
	move.l %d3,sq+356
	mov3q.l #1,sq+348
.L1382:
	lea sq,%a6
	tst.l (%a6)
	jeq .L1383
	cmp.l sq+352.l,%d2
	jeq .L1384
	move.l %d2,%d1
	mvz.b %d1,%d1
	move.l %d4,-(%sp)
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l %d1,-(%sp)
	mov3q.l #1,-(%sp)
	jsr sq_event
	lea (20,%sp),%sp
.L1384:
	move.l sq+356,%d0
	cmp.l %d0,%d3
	jeq .L1385
	mov3q.l #1,%d1
	cmp.l %d2,%d1
	jne .L1386
	bset #8,%d0
	move.l %d0,sq+360
.L1383:
	move.l %d2,sq+352
	move.l %d3,sq+356
.L1388:
	tst.l sq+344
	jne .L1393
	move.l %sp,%d3
	move.l %sp,%d2
	add.l #42,%d3
	add.l #36,%d2
.L1394:
	move.l sq+272,%d4
	cmp.l sq+268.l,%d4
	jne .L1400
.L1399:
	move.l -66650100,%d0
	sub.l 32(%sp),%d0
	cmp.l sq+396.l,%d0
	jls .L1380
	move.l %d0,sq+396
.L1380:
	movem.l (%sp),#23612
	lea (104,%sp),%sp
	rts
.L1386:
	mvz.b %d0,%d0
	move.l %d4,-(%sp)
	mov3q.l #2,-(%sp)
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	mov3q.l #3,-(%sp)
	jsr sq_event
	lea (20,%sp),%sp
.L1387:
	move.l sq+360,%d0
	btst #8,%d0
	jeq .L1383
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
	jra .L1383
.L1385:
	mov3q.l #1,%d0
	cmp.l %d2,%d0
	jne .L1387
	jra .L1383
.L1393:
	mvz.b sq+340,%d0
	move.l %d0,-(%sp)
	pea sq+276
	jsr isr_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1380
	move.l sq+344,%d3
	clr.l %d1
	addq.l #1,sq+376
	lea sq+340,%a0
.L1390:
	cmp.l %d3,%d0
	jlt .L1392
	subq.l #1,%d3
	move.l %d3,sq+344
	jra .L1388
.L1392:
	mvz.w %d0,%d2
	lea sq+276,%a2
	sub.l %a1,%a1
	sub.l %d1,%a2
	lsl.l #4,%d2
.L1391:
	move.l %a2,%d4
	add.l %d1,%d4
	move.l %d4,%a4
	addq.l #1,%a1
	move.b (%a4,%d2.l),(%a2)+
	moveq #16,%d4
	cmp.l %a1,%d4
	jne .L1391
	move.b 1(%a0),(%a0)
	addq.l #1,%a0
	addq.l #1,%d0
	add.l #-16,%d1
	jra .L1390
.L1400:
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
	jsr blk4
	addq.l #8,%sp
	move.l %d0,%a0
	addq.l #1,%a0
.L1395:
	move.l sq+272,%d0
	add.l %d4,%d0
	cmp.l sq+268.l,%d0
	jeq .L1396
	moveq #14,%d0
	cmp.l %d4,%d0
	jeq .L1396
	move.l sq+272,%d0
	moveq #31,%d1
	add.l %d4,%d0
	and.l %d1,%d0
	lsl.l #3,%d0
	cmp.l 12(%a6,%d0.l),%d5
	jeq .L1397
.L1396:
	move.b %d4,46(%sp)
	move.b #-9,(%a0)+
	sub.l %d2,%a0
	move.l %a0,-(%sp)
	move.l %d2,-(%sp)
	jsr isr_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1399
	add.l %d4,sq+272
	addq.l #1,sq+372
	jra .L1394
.L1397:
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
	jra .L1395
	.size	sq_end, .-sq_end
	.align	2
	.globl	pin_frame
	.type	pin_frame, @function
pin_frame:
	lea (-76,%sp),%sp
	movem.l #31996,(%sp)
	move.l #-2147458112,%d0
	cmp.l 80(%sp),%d0
	jne .L1421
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
	jeq .L1421
	move.l -66650100,%d5
	move.l pin+20,%a1
	move.l %d5,72(%sp)
	tst.l %a1
	jne .L1423
	move.l 1075766284,%d0
	and.l #1048575,%d0
	or.l #-1341128704,%d0
	move.l %d0,%a1
	move.l %d0,pin+20
	move.l 1075767148,%d0
	and.l #1048575,%d0
	or.l #-1342177280,%d0
	move.l %d0,pin+24
	move.l 1075767148,%d0
	and.l #1048575,%d0
	or.l #805306368,%d0
	move.l %d0,pin+28
.L1423:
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
.L1437:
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
	jcs .L1424
	move.l 50(%sp),%d6
	move.l %a4,%d7
	btst %d7,%d6
	jeq .L1424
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
	jeq .L1425
	move.l #128,(%a3)
	move.l #128,(%a2)
	move.l %a1,4(%a3)
	move.l %a1,4(%a2)
	tst.l 64(%sp)
	jeq .L1426
	addq.l #1,pin+44
.L1426:
	moveq #1,%d0
	and.l 58(%sp),%d3
	move.b %d0,62(%sp)
.L1427:
	move.l 46(%sp),%a2
	add.l #-2147457816,%a2
	clr.l (%a2)
	cmp.l #32512,%d6
	jeq .L1443
	cmp.l #255,%d6
	jls .L1430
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
	jls .L1431
	mvz.w #65535,%d5
.L1431:
	mulu.w #32512,%d0
	move.w %d5,(%a3)
	divu.l %d6,%d0
	cmp.l #65535,%d0
	jls .L1432
	mvz.w #65535,%d0
.L1432:
	move.w %d0,(%a2)
.L1430:
	moveq #1,%d0
	move.w #32512,(%a0)
	addq.l #1,%a5
	move.b %d0,63(%sp)
.L1443:
	move.w #1,%a0
	jra .L1429
.L1425:
	tst.l 64(%sp)
	jeq .L1428
	moveq #127,%d0
	moveq #127,%d5
	move.l %d0,(%a3)
	move.l pin+28,%d0
	move.l %d5,(%a2)
	move.l %d0,4(%a3)
	move.l %d0,4(%a2)
	jra .L1427
.L1428:
	moveq #1,%d5
	move.l pin+24,%d7
	move.l #1073741951,(%a3)
	move.l #1073741951,(%a2)
	move.l %d7,4(%a3)
	or.l %d0,%d3
	move.l %d7,4(%a2)
	addq.l #1,pin+40
	move.b %d5,62(%sp)
	jra .L1427
.L1424:
	move.l 54(%sp),%d5
	and.l %d0,%d5
	tst.l %d5
	jeq .L1433
	move.l %d0,%d5
	not.l %d5
	and.l %d5,%d3
	moveq #1,%d5
	or.l %d0,%d2
	move.w #1,%a0
	move.b %d5,62(%sp)
.L1433:
	move.l %d2,%d5
	and.l %d0,%d5
	tst.l %d5
	jeq .L1429
	btst #6,(%a2)
	jeq .L1435
	not.l %d0
	and.l %d0,%d2
	jra .L1443
.L1435:
	move.l #128,(%a3)
	move.l #128,(%a2)
	move.l %a1,4(%a3)
	move.l %a1,4(%a2)
.L1429:
	addq.l #1,%d4
	moveq #8,%d6
	cmp.l %d4,%d6
	jne .L1437
	tst.b 63(%sp)
	jeq .L1438
	move.l %a5,pin+48
.L1438:
	tst.b 62(%sp)
	jeq .L1439
	move.l %d3,pin+8
.L1439:
	move.w %a0,%d7
	tst.b %d7
	jeq .L1440
	move.l %d2,pin+12
	move.l %d2,%a6
.L1440:
	tst.l %d1
	jeq .L1441
	addq.l #1,pin+36
.L1441:
	move.l %d1,pin+16
	or.l 50(%sp),%d1
	move.l %a6,%d0
	or.l %d0,%d1
	jeq .L1442
	moveq #1,%d1
	move.b %d1,hook_gate+3
.L1442:
	move.l -66650100,%d0
	sub.l 72(%sp),%d0
	cmp.l pin+52.l,%d0
	jls .L1421
	move.l %d0,pin+52
.L1421:
	movem.l (%sp),#31996
	lea (76,%sp),%sp
	rts
	.size	pin_frame, .-pin_frame
	.align	2
	.globl	ed_report
	.type	ed_report, @function
ed_report:
	lea (-16,%sp),%sp
	moveq #12,%d0
	movem.l #60,(%sp)
	move.l 20(%sp),%d3
	cmp.l %d3,%d0
	jcs .L1478
	mvz.w #4368,%d2
	lsr.l %d3,%d2
	mov3q.l #1,%d1
	and.l %d1,%d2
.L1473:
	move.l %d3,%d0
	subq.l #1,%d0
	lsr.l #1,%d0
	mvs.b 1079807236,%d4
	tst.l %d0
	jne .L1476
	jsr 1075312702
	move.l 24(%sp),%d1
	add.l #-16092,%d1
	sub.l %d0,%d1
	cmp.l #187903,%d1
	jhi .L1476
	mvz.w #1468,%d5
	remu.l %d5,%d0:%d1
	divu.l %d5,%d1
	tst.l %d0
	jne .L1476
	move.l %d1,%d4
.L1476:
	tst.l %d2
	jeq .L1479
	mov3q.l #3,%d0
	and.l 28(%sp),%d0
.L1477:
	move.l %d4,-(%sp)
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l 44(%sp),%d0
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	move.l %d3,-(%sp)
	jsr ed_queue_pat
	movem.l 20(%sp),#60
	lea (36,%sp),%sp
	rts
.L1478:
	clr.l %d2
	jra .L1473
.L1479:
	clr.l %d0
	jra .L1477
	.size	ed_report, .-ed_report
	.align	2
	.globl	pm_menu_add
	.type	pm_menu_add, @function
pm_menu_add:
	link.w %fp,#-68
	move.l %a3,-(%sp)
	move.l %a2,-(%sp)
	tst.l 8(%fp)
	jeq .L1480
	lea (-64,%fp),%a2
	clr.l %d0
	move.l %a2,%a0
.L1482:
	clr.l 12(%a0)
	clr.l 8(%a0)
	clr.l (%a0)
	clr.l 4(%a0)
	addq.l #1,%d0
	lea (16,%a0),%a0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jne .L1482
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
	move.l %d0,%a3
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
	jeq .L1480
	tst.l %a3
	jeq .L1480
	tst.l -32(%fp)
	jeq .L1480
	tst.l %d0
	jeq .L1480
	move.l 8(%fp),(%a3)
	pea 8.w
	move.l #1074764426,%d0
	mov3q.l #-1,-(%sp)
	move.l #pm_action,%d1
	pea -16(%fp)
	pea -32(%fp)
	pea -48(%fp)
	move.l %a2,-(%sp)
	move.l %d0,-40(%fp)
	move.l %d1,-36(%fp)
	move.l %a3,-48(%fp)
	move.l -68(%fp),-(%sp)
	jsr 1074212688
	move.l -68(%fp),-(%sp)
	move.l 8(%fp),-(%sp)
	jsr 1074210694
	lea (36,%sp),%sp
	mov3q.l #3,-68(%fp)
.L1483:
	mvz.w -66(%fp),%d0
	lsl.l #4,%d0
	pea (%a2,%d0.l)
	jsr 1075251654
	subq.l #1,-68(%fp)
	addq.l #4,%sp
	mov3q.l #-1,%d0
	cmp.l -68(%fp),%d0
	jne .L1483
	addq.l #1,pm+4
.L1480:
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
	jcc .L1496
	addq.l #1,pm+24
	pea pm_t_track
.L1500:
	move.l %a0,-(%sp)
	jsr pm_popup
	addq.l #8,%sp
	rts
.L1496:
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L1498
	move.l commits,%d1
	cmp.l pm+28.l,%d1
	jne .L1499
.L1498:
	addq.l #1,pm+20
	pea pm_t_none
	jra .L1500
.L1499:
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
	jeq .L1501
	move.l %d2,-(%sp)
	addq.l #1,cu+12
	jsr cu_src_setup
	addq.l #4,%sp
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-48,%d0
	cmp.l %d0,%d1
	jcc .L1503
	moveq #43,%d0
	cmp.l %d2,%d0
	jne .L1501
.L1503:
	moveq #11,%d1
	cmp.l 12(%sp),%d1
	jcs .L1501
	move.l #1075731444,%a0
	cmp.l sv+88.l,%a0
	jne .L1501
	lea (15,%sp),%a0
	mvz.b cu+30,%d0
	move.b (%a0),cu+10
	lea st+8,%a0
	move.b %d2,cu+9
	move.l (%a0),cu+16
	cmp.l 12(%sp),%d0
	jne .L1505
	move.b cu+28,%d0
.L1504:
	move.b %d0,cu+29
.L1501:
	move.l (%sp)+,%d2
	rts
.L1505:
	clr.b %d0
	jra .L1504
	.size	cu_prep, .-cu_prep
	.align	2
	.globl	cu_mi_settling
	.type	cu_mi_settling, @function
cu_mi_settling:
	mvz.b cu+11,%d1
	move.l 4(%sp),%d0
	addq.l #1,%d0
	cmp.l %d1,%d0
	jne .L1508
	move.l st+8,%d0
	moveq #15,%d1
	sub.l cu+24,%d0
	cmp.l %d0,%d1
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
.L1506:
	rts
.L1508:
	clr.l %d0
	jra .L1506
	.size	cu_mi_settling, .-cu_mi_settling
	.align	2
	.globl	ms_pad
	.type	ms_pad, @function
ms_pad:
	lea (-20,%sp),%sp
	movem.l #124,(%sp)
	move.l ms+16,%d6
	move.l 28(%sp),%d5
	addq.l #1,ms+260
	tst.l %d6
	jne .L1510
.L1512:
	clr.l %d2
.L1509:
	move.l %d2,%d0
	movem.l (%sp),#124
	lea (20,%sp),%sp
	rts
.L1510:
	tst.l ms
	jeq .L1512
	moveq #27,%d0
	cmp.l %d5,%d0
	jcc .L1513
	move.l %d5,%d0
	add.l #-39,%d0
	cmp.l #429,%d0
	jhi .L1514
.L1513:
	moveq #52,%d0
	moveq #40,%d1
	muls.l %d5,%d0
	move.l %d0,%a0
	add.l #1075575068,%a0
	move.l (%a0),%d4
	move.l %d4,%d0
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcs .L1514
	mov3q.l #5,-(%sp)
	move.l %d4,-(%sp)
	move.l 40(%sp),-(%sp)
	jsr pmo_word_ok
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jne .L1515
.L1514:
	pea .LC0
	addq.l #1,ms+248
	jsr ms_say
	addq.l #4,%sp
	mov3q.l #1,%d2
	jra .L1509
.L1515:
	tst.b 43(%sp)
	sne %d3
	mvs.b %d3,%d3
	neg.l %d3
	tst.l ms+60
	jeq .L1516
	move.l 32(%sp),%a0
	cmp.l ms+68.l,%a0
	jne .L1517
	cmp.l ms+72.l,%d4
	jne .L1517
	cmp.l ms+76.l,%d3
	jne .L1517
	cmp.l ms+64.l,%d6
	jeq .L1518
.L1517:
	jsr ms_acc_out
	jsr ms_acc_drop
	clr.l ms+60
.L1516:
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
	cmp.l #32767,%d0
	jle .L1519
	mvz.w #16383,%d0
.L1520:
	move.l 32(%sp),%d1
	lea ms+16,%a0
	move.l %d0,ms+80
	mov3q.l #1,ms+60
	move.l %d1,ms+68
	move.l %d4,ms+72
	move.l %d3,ms+76
	clr.l ms+84
	move.l (%a0),ms+64
.L1518:
	move.l 36(%sp),%d0
	add.l %d0,ms+84
	jra .L1509
.L1519:
	asr.l #1,%d0
	jpl .L1520
	clr.l %d0
	jra .L1520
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
	jcs .L1525
	mov3q.l #1,%d3
	and.l 16(%a0),%d3
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	move.l ms+272,%d2
	tst.l %d3
	jne .L1526
	move.l %d0,%d1
	and.l %d2,%d1
	tst.l %d1
	jeq .L1525
	not.l %d0
	and.l %d2,%d0
	move.l %d0,ms+272
.L1527:
	mov3q.l #1,-12(%fp)
	jra .L1524
.L1526:
	tst.l ms
	jeq .L1528
	tst.l ms+16
	jne .L1529
.L1528:
	not.l %d0
	and.l %d2,%d0
	move.l %d0,ms+272
.L1525:
	clr.l -12(%fp)
.L1524:
	move.l -12(%fp),%d0
	move.l -20(%fp),%d2
	move.l -16(%fp),%d3
	unlk %fp
	rts
.L1529:
	move.l %d0,%d3
	and.l %d2,%d3
	tst.l %d3
	jne .L1527
	or.l %d2,%d0
	move.l %d0,ms+272
	moveq #27,%d0
	cmp.l %d1,%d0
	jcc .L1532
	move.l %d1,%d0
	add.l #-39,%d0
	cmp.l #429,%d0
	jhi .L1536
.L1532:
	moveq #52,%d0
	muls.l %d0,%d1
	move.l %d1,%a0
	add.l #1075575068,%a0
	move.l (%a0),%d2
.L1533:
	move.l 8(%fp),%a0
	move.l 116(%a0),-(%sp)
	jsr 1074489554
	addq.l #4,%sp
	moveq #40,%d1
	move.l %d0,%d3
	move.l %d2,%d0
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcs .L1534
	mov3q.l #5,-(%sp)
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	jsr pmo_word_ok
	lea (12,%sp),%sp
	move.l %d0,-12(%fp)
	tst.l %d0
	jne .L1535
.L1534:
	pea .LC0
	addq.l #1,ms+248
	jsr ms_say
	addq.l #4,%sp
	jra .L1527
.L1536:
	mov3q.l #-1,%d2
	jra .L1533
.L1535:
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
	jra .L1524
	.size	ms_knob, .-ms_knob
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
	jne .L1544
	move.l pmo+96,%a5
	cmp.l pmo+76.l,%a5
	jeq .L1545
.L1544:
	lea pmo+76,%a6
	move.l %d0,pmo+100
	move.l (%a6),pmo+96
	tst.l pmo
	jeq .L1545
	lea pmo+584,%a0
	clr.l %d0
.L1546:
	clr.l (%a0)+
	addq.l #1,%d0
	cmp.l #208,%d0
	jne .L1546
	lea pmo+3464,%a0
	clr.l %d0
.L1547:
	clr.b (%a0)
	addq.l #1,%d0
	lea (44,%a0),%a0
	cmp.l #128,%d0
	jne .L1547
	clr.l %d0
.L1548:
	move.l %d0,%d1
	add.l #36,%d1
	clr.l (%a2,%d1.l*4)
	moveq #13,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1548
	clr.l pmo
	clr.l pmo+104
	clr.l pmo+9096
	clr.l pmo+300
	clr.l pmo+10096
	addq.l #1,pmo+32
.L1545:
	move.l pmo+56,%d7
	move.l pmo+88,%d2
	cmp.l pmo+68.l,%d2
	jne .L1549
	move.l pmo+92,%d3
	cmp.l pmo+72.l,%d3
	jeq .L1627
.L1549:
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
.L1550:
	moveq #65,%d6
	sub.l %a3,%a3
	clr.l %d4
	lea pmo_get,%a4
	lea pmo_mix,%a6
.L1551:
	move.l pmo+80,%d3
	cmp.l %d3,%d7
	jeq .L1571
	subq.l #1,%d6
	tst.l %d6
	jne .L1572
.L1571:
	tst.l %d4
	jeq .L1573
.L1555:
	move.l %a3,-(%sp)
	move.l %d4,-(%sp)
	jsr pmo_fade
	addq.l #8,%sp
	mov3q.l #1,%d5
.L1573:
	move.l pmo+10092,%d0
	tst.l %d0
	jeq .L1574
	move.l %d0,%a6
	subq.l #1,%a6
	move.l %a6,pmo+10092
	subq.l #1,%d0
	tst.l %d0
	jeq .L1575
	move.l pmo+10084,%d2
	add.l %d2,pmo+10080
.L1574:
	tst.l pmo
	jne .L1576
.L1617:
	move.l 60(%sp),-(%sp)
	jsr pmo_time
	addq.l #4,%sp
	movem.l (%sp),#31996
	lea (84,%sp),%sp
	rts
.L1627:
	clr.l %d5
	jra .L1550
.L1572:
	mvz.b %d3,%d3
	move.l %d3,%d2
	lsl.l #3,%d2
	lea (%a2,%d2.l),%a0
	mvz.b 1423(%a0),%d0
	cmp.l pmo+100.l,%d0
	jeq .L1552
	addq.l #1,pmo+8
.L1558:
	move.l %d4,%d0
.L1553:
	addq.l #1,pmo+80
	move.l %d0,%d4
	jra .L1551
.L1552:
	mvz.b 1418(%a0),%d0
	mov3q.l #6,%d1
	move.l %d0,%a1
	cmp.l %d0,%d1
	jne .L1554
	mvz.w 1420(%a0),%d0
	mvz.b 1419(%a0),%d2
	addq.l #1,pmo+28
	or.l %d4,%d0
	move.l %d2,%a3
	jra .L1553
.L1554:
	tst.l %d4
	jne .L1555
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
	jne .L1556
	mvz.w 1420(%a0),%d3
	moveq #18,%d1
	lsl.l %d1,%d3
	move.l %d3,%a0
	asr.l %d1,%d3
	tst.l %a0
	jne .L1557
	move.l %d0,%d1
	lsl.l #6,%d1
	lea (%a2,%d1.l),%a0
	add.l %a5,%a0
	tst.b 584(%a0)
	jeq .L1558
.L1557:
	move.l %a5,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
	tst.l %d0
	jne .L1559
	addq.l #1,pmo+16
	mov3q.l #4,pmo+120
	jra .L1558
.L1559:
	move.l %d2,%a0
	moveq #10,%d2
	lsl.l %d2,%d3
	add.l #pmo+1419,%a0
	mvz.b (%a0),%d1
	move.l %d1,-(%sp)
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr pmo_off
.L1717:
	lea (12,%sp),%sp
	jra .L1558
.L1556:
	moveq #10,%d3
	cmp.l %a1,%d3
	jne .L1560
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
	jne .L1561
	move.l %d0,pmo+10080
	clr.l pmo+10092
	jra .L1558
.L1561:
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
	jra .L1558
.L1560:
	moveq #9,%d3
	cmp.l %a1,%d3
	jne .L1562
	mvz.w 1420(%a0),%d3
	moveq #14,%d1
	lsr.l %d1,%d3
	jne .L1563
	lsl.l #6,%d0
	lea (%a2,%d0.l),%a0
	add.l %a5,%a0
	mvz.b 584(%a0),%d0
	tst.l %d0
	jeq .L1553
	move.l %d0,%d1
	moveq #12,%d0
	subq.l #1,%d1
	muls.l %d1,%d0
	move.l %d0,%a0
	add.l #pmo+10108,%a0
	move.l (%a0),%d0
	tst.l %d0
	jeq .L1553
	mulu.w #44,%d1
	pea 8.w
	add.l #pmo+3464,%d1
	move.l %d1,-(%sp)
	jsr (pmo_mph_end.constprop.0)
	addq.l #8,%sp
	jra .L1558
.L1563:
	move.l %a5,-(%sp)
	move.l %d0,-(%sp)
	jsr pmo_get
	addq.l #8,%sp
	tst.l %d0
	jne .L1564
	moveq #9,%d2
	addq.l #1,pmo+16
	move.l %d2,pmo+120
	jra .L1558
.L1564:
	mvz.w %d3,%d3
	sub.l #pmo+3464,%d0
	asr.l #2,%d0
	move.l %d3,%a5
	move.l #-1171354716,%d3
	muls.l %d0,%d3
	move.l %d3,%a0
	add.l #pmo+10108,%a0
	move.l (%a0),%d3
	tst.l %d3
	jne .L1565
	mvz.w #2048,%d3
	addq.l #1,pmo+10096
.L1565:
	move.l #-1171354716,%d1
	muls.l %d1,%d0
	lea (%a2,%d2.l),%a1
	move.l %a5,%d1
	lea (%a2,%d0.l),%a0
	move.w 1420(%a1),%d0
	move.l %d0,%d2
	and.l #16383,%d2
	mvz.b 1419(%a1),%d0
	lsl.l #7,%d0
	move.l %d2,10100(%a0)
	mvz.b 1422(%a1),%d2
	or.l %d2,%d0
	move.l %d0,10104(%a0)
	moveq #-4,%d0
	and.l %d0,%d3
	or.l %d3,%d1
	move.l %d1,10108(%a0)
	jra .L1558
.L1562:
	move.b 1422(%a0),%d3
	mvz.b %d3,%d1
	move.w %d3,%a1
	moveq #126,%d3
	move.l %d1,%a0
	cmp.l %d1,%d3
	jcs .L1628
	move.w %a1,%d1
	tst.b %d1
	jeq .L1567
	move.l %a0,%d3
	move.l #66052,%d1
	muls.l %d1,%d3
	move.l %d3,%a0
.L1566:
	move.l %a5,-(%sp)
	move.l %d0,-(%sp)
	move.l %a0,60(%sp)
	jsr (%a4)
	addq.l #8,%sp
	move.l %d0,%a1
	move.l 52(%sp),%a0
	tst.l %d0
	jne .L1568
	addq.l #1,pmo+16
	mov3q.l #5,pmo+120
	jra .L1558
.L1567:
	move.l %d0,%d3
	lsl.l #6,%d3
	lea (%a2,%d3.l),%a0
	add.l %a5,%a0
	tst.b 584(%a0)
	jeq .L1558
	sub.l %a0,%a0
	jra .L1566
.L1628:
	move.l #8388608,%a0
	jra .L1566
.L1568:
	move.l %d2,%d0
	add.l #pmo+1420,%d0
	move.l %d0,%a5
	moveq #9,%d1
	mvz.w (%a5),%d0
	lsl.l %d1,%d0
	move.l %d0,24(%a1)
	tst.l 28(%a1)
	jne .L1569
	tst.b 3(%a1)
	jne .L1569
	move.l %d0,16(%a1)
.L1569:
	move.l 56(%sp),%d3
	lsl.l #3,%d3
	move.b 1(%a2,%d3.l),%d0
	btst #6,%d0
	jne .L1629
	add.l #pmo+1419,%d2
	move.l %d2,%a5
	mvz.b (%a5),%d0
.L1570:
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	move.l %a1,-(%sp)
	jsr (%a6)
	jra .L1717
.L1629:
	clr.l %d0
	jra .L1570
.L1575:
	lea pmo+10088,%a0
	move.l (%a0),pmo+10080
	jra .L1574
.L1576:
	tst.l %d5
	jne .L1578
	move.l pmo+84,%a4
	cmp.l pmo+60.l,%a4
	jeq .L1578
	move.l 1100784300,%d0
	sub.l pmo+60,%d0
	cmp.l #375,%d0
	jls .L1578
	lea pmo+60,%a5
	move.l (%a5),pmo+84
	pea 32.w
	pea 8191.w
	addq.l #1,pmo+12
	jsr pmo_fade
	addq.l #8,%sp
.L1578:
	tst.l -2147418904
	jeq .L1579
	lea pmo+512,%a0
	clr.l %d0
.L1580:
	clr.l (%a0)+
	moveq #18,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1580
	move.l #-2147423060,%a0
.L1582:
	move.w (%a0),%d1
	mvz.w %d1,%d0
	cmp.l #571,%d0
	jhi .L1581
	moveq #31,%d3
	lsr.l #5,%d0
	and.l %d3,%d1
	mov3q.l #1,%d3
	add.l #128,%d0
	lsl.l %d1,%d3
	or.l %d3,(%a2,%d0.l*4)
.L1581:
	addq.l #2,%a0
	cmp.l #-2147422964,%a0
	jne .L1582
.L1579:
	move.l pmo+10096,%d3
	move.l pmo+104,%a1
	clr.l pmo+300
	tst.l %d3
	jeq .L1583
	move.l pmo+10080,%d4
	move.l %d4,%d5
	asr.l #7,%d5
	lea pmo+3464,%a0
	clr.l %d2
	lea pmo+10100,%a3
	lea pmo_rcp,%a4
	move.l %d5,56(%sp)
.L1584:
	cmp.l %d2,%a1
	jne .L1591
.L1583:
	lea pmo,%a3
	clr.l %d2
	lea pmo+3464,%a0
	lea pmo+10108,%a4
	jra .L1606
.L1591:
	move.l 8(%a3),%d5
	mov3q.l #3,%d0
	and.l %d5,%d0
	tst.l %d0
	jeq .L1585
	tst.b (%a0)
	jeq .L1585
	move.l %d5,%d1
	mov3q.l #3,%d6
	lsr.l #8,%d1
	cmp.l %d0,%d6
	jne .L1586
	move.l 56(%sp),%d7
	moveq #15,%d6
	move.l (%a3),%a5
	move.l 4(%a3),%d0
	sub.l %a5,%d0
	muls.l %d7,%d0
	add.l #16384,%d0
	asr.l %d6,%d0
	move.l %d0,%a6
	move.l #8388608,%d0
	lea (%a6,%a5.l*2),%a6
	move.l %a6,%d7
.L1587:
	tst.l %d1
	jeq .L1589
	mov3q.l #1,%d6
	cmp.l %d1,%d6
	jeq .L1590
	move.l 28(%a0),%a5
	moveq #9,%d6
	sub.l %a5,%d0
	asr.l %d6,%d0
	moveq #127,%d6
	and.l %d6,%d1
	mvz.w (%a4,%d1.l*2),%d1
	muls.l %d1,%d0
	asr.l #6,%d0
	add.l %a5,%d0
.L1590:
	add.l #-256,%d5
	move.l %d5,8(%a3)
.L1589:
	lsl.l #8,%d7
	move.l %d0,36(%a0)
	move.l %d0,28(%a0)
	move.l %d7,24(%a0)
	move.l %d7,16(%a0)
	clr.b %d7
	move.b %d7,3(%a0)
.L1585:
	addq.l #1,%d2
	lea (44,%a0),%a0
	lea (12,%a3),%a3
	jra .L1584
.L1586:
	subq.l #1,%d0
	tst.l %d0
	jne .L1588
	move.l (%a3),%d0
	move.l %d0,%d7
	add.l %d7,%d7
	move.l #8388608,%d0
	sub.l %d4,%d0
	jra .L1587
.L1588:
	move.l 4(%a3),%d0
	move.l %d0,%d7
	add.l %d7,%d7
	move.l %d4,%d0
	jra .L1587
.L1607:
	move.b (%a0),%d1
	jeq .L1592
	move.b 2(%a0),%d0
	jeq .L1593
	subq.l #1,%d0
	move.b %d0,2(%a0)
	jeq .L1594
	move.l 8(%a0),%d0
	add.l %d0,4(%a0)
.L1593:
	move.b 3(%a0),%d0
	jeq .L1595
	subq.l #1,%d0
	move.b %d0,3(%a0)
	jeq .L1596
	move.l 20(%a0),%d4
	move.l 32(%a0),%d5
	add.l %d4,16(%a0)
	add.l %d5,28(%a0)
.L1595:
	move.l 4(%a0),%d0
	tst.l %d0
	jne .L1597
	tst.b 2(%a0)
	jne .L1597
	tst.l 28(%a0)
	jne .L1597
	tst.b 3(%a0)
	jne .L1597
	tst.l %d3
	jeq .L1598
	tst.l (%a4)
	jne .L1597
.L1598:
	mvz.b %d1,%d1
	clr.b %d6
	mvz.b 1(%a0),%d0
	subq.l #1,%d1
	lsl.l #6,%d1
	lea (%a2,%d1.l),%a5
	add.l %d0,%a5
	move.b %d6,584(%a5)
	clr.b (%a0)
	move.l pmo+9096,%d0
	move.l %d0,%d7
	addq.l #1,%d7
	subq.l #1,(%a2)
	lea (%a2,%d0.l),%a5
	move.b %d2,9100(%a5)
	move.l %d7,pmo+9096
.L1592:
	addq.l #1,%d2
	lea (44,%a0),%a0
	lea (12,%a4),%a4
.L1606:
	cmp.l %d2,%a1
	jne .L1607
	clr.b %d0
	lea pmo+3464,%a0
.L1610:
	tst.l %a1
	jne .L1608
	tst.b %d0
	jeq .L1609
	clr.l pmo+104
.L1609:
	move.l pmo+300,%d2
	move.l #-2147420170,%a2
	lea pmo,%a0
	clr.l %d1
	move.l #-2147457058,%a1
	jra .L1615
.L1594:
	move.l 12(%a0),4(%a0)
	jra .L1593
.L1596:
	move.l 24(%a0),16(%a0)
	move.l 36(%a0),28(%a0)
	jra .L1595
.L1597:
	move.b 1(%a0),%d4
	moveq #8,%d6
	mvz.b %d4,%d5
	cmp.l %d5,%d6
	jcs .L1599
	move.l 40(%a0),%d1
	move.l %d1,%d4
	add.l %d4,%d4
	move.l 28(%a0),%d5
	move.l %d4,%a5
	add.l #-2147420300,%a5
	mvz.w (%a5),%d4
	tst.l %d5
	jeq .L1602
	tst.l -2147418904
	jeq .L1601
	move.l %d1,%d6
	lsr.l #5,%d6
	lea pmo,%a6
	add.l #128,%d6
	move.l (%a6,%d6.l*4),%d7
	moveq #31,%d6
	and.l %d1,%d6
	btst %d6,%d7
	jeq .L1601
	addq.l #1,pmo+52
	move.l #1100784300,%a6
	move.l (%a6),pmo+108
.L1602:
	asr.l #8,%d0
	add.l %d4,%d0
	tst.l %d0
	jlt .L1630
	cmp.l #32767,%d0
	jgt .L1631
.L1603:
	move.w %d0,(%a5)
	jra .L1592
.L1601:
	lsl.l #2,%d1
	asr.l #8,%d5
	move.l %d1,%a6
	add.l #-2147422588,%a6
	move.l (%a6),%d6
	move.l 16(%a0),%d1
	asr.l #8,%d1
	clr.w %d6
	swap %d6
	sub.l %d6,%d1
	muls.l %d5,%d1
	moveq #15,%d5
	asr.l %d5,%d1
	add.l %d1,%d4
	jra .L1602
.L1630:
	clr.w %d0
	jra .L1603
.L1631:
	move.w #32767,%d0
	jra .L1603
.L1599:
	move.l %d4,%d5
	add.l #-48,%d5
	mvz.b %d5,%d5
	lsr.l #3,%d5
	jne .L1592
	mvz.b %d1,%d1
	move.l pmo+300,%d6
	asr.l #8,%d0
	move.l %d1,%d5
	subq.l #1,%d5
	btst %d5,%d6
	jne .L1604
	mov3q.l #1,%d7
	lsl.l %d5,%d7
	add.l #18,%d1
	lsl.l #4,%d1
	or.l %d6,%d7
	move.l %d7,pmo+300
	clr.w %d7
	move.w %d7,(%a2,%d1.l)
	move.l %d5,%d1
	lsl.l #4,%d1
	move.l %d1,%a5
	add.l #pmo,%a5
	move.w %d7,306(%a5)
	clr.l 308(%a5)
	clr.l 312(%a5)
	clr.l 316(%a5)
.L1604:
	cmp.l #-32768,%d0
	jlt .L1632
	cmp.l #32767,%d0
	jgt .L1633
.L1605:
	lsl.l #3,%d5
	mvz.b %d4,%d4
	move.l %d4,%a6
	lea 104(%a6,%d5.l),%a5
	move.w %d0,(%a2,%a5.l*2)
	jra .L1592
.L1632:
	move.w #-32768,%d0
	jra .L1605
.L1633:
	move.w #32767,%d0
	jra .L1605
.L1634:
	moveq #1,%d0
	move.l %d1,%a1
	jra .L1610
.L1608:
	move.l %a1,%d1
	subq.l #1,%d1
	move.w %d1,%d2
	mulu.w #44,%d2
	tst.b (%a0,%d2.l)
	jeq .L1634
	tst.b %d0
	jeq .L1609
	move.l %a1,pmo+104
	jra .L1609
.L1616:
	btst #0,%d0
	jeq .L1612
	move.l %d1,%d3
	add.l #-536856241,%d3
	lsl.l #2,%d3
	mvz.w -26(%a1),%d0
	move.l %d3,%a4
	btst #3,3(%a4)
	jeq .L1635
	mvs.w (%a2),%d3
.L1613:
	move.l %d0,%a5
	add.l %d3,%a5
	move.l %a5,196(%a0)
	move.l %a5,%d0
	cmp.l #32767,%a5
	jle .L1614
	mvz.w #32767,%d0
.L1614:
	move.l %d0,196(%a0)
	mvs.w (%a1),%d0
	move.l %d0,248(%a0)
.L1612:
	addq.l #1,%d1
	addq.l #4,%a0
	addq.l #2,%a1
	lea (84,%a2),%a2
.L1615:
	move.l %d2,%d0
	lsr.l %d1,%d0
	jne .L1616
	tst.l %d2
	jeq .L1617
	lea pmo+9248,%a2
	clr.l %d5
	move.l #pmo+304,%d6
	lea pmo,%a6
.L1626:
	mov3q.l #1,%d1
	and.l %d2,%d1
	move.l %d1,68(%sp)
	btst #0,%d2
	jeq .L1618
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
.L1624:
	move.l %d4,%a5
	add.l #-2147423684,%a5
	lea (-32,%a1),%a4
	sub.l %a0,%a0
	move.l 44(%sp),56(%sp)
	move.l %a5,76(%sp)
.L1623:
	move.l 76(%sp),%a5
	move.l (%a5,%a0.l),%d1
	move.l 56(%sp),%a5
	addq.l #2,56(%sp)
	mvz.w %d1,%d1
	mvz.w (%a5)+,%d0
	move.l %d0,48(%sp)
	tst.l %d0
	jeq .L1619
	move.l %d1,%d0
	sub.l 72(%sp),%d0
	move.l %d0,64(%sp)
	subq.l #1,%d0
	move.l %d0,80(%sp)
	moveq #40,%d0
	cmp.l 80(%sp),%d0
	jcc .L1620
.L1619:
	move.l %d1,(%a1,%a0.l)
	move.l %d1,(%a4,%a0.l)
.L1621:
	addq.l #4,%a0
	moveq #16,%d1
	cmp.l %a0,%d1
	jne .L1623
	lea (16,%a1),%a1
	add.l #16,%d4
	addq.l #8,44(%sp)
	subq.l #1,%d7
	tst.l %d7
	jne .L1636
	move.b %d3,10064(%a6)
	btst #0,%d3
	jeq .L1625
	pea -16(%a2)
	move.l 196(%a3),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L1625:
	btst #1,%d3
	jeq .L1618
	move.l %a2,-(%sp)
	move.l 248(%a3),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L1618:
	lsr.l #1,%d2
	addq.l #4,%a3
	lea (64,%a2),%a2
	addq.l #1,%a6
	addq.l #2,%d5
	add.l #16,%d6
	tst.l %d2
	jne .L1626
	jra .L1617
.L1635:
	clr.l %d3
	jra .L1613
.L1636:
	move.l 68(%sp),%d7
	jra .L1624
.L1620:
	move.l 48(%sp),%d0
	swap %d0
	clr.w %d0
	or.l %d1,%d0
	move.l %d0,%a5
	moveq #8,%d0
	cmp.l 64(%sp),%d0
	jcs .L1622
	move.l %a5,(%a4,%a0.l)
	move.l %d1,(%a1,%a0.l)
	mov3q.l #1,%d0
.L1718:
	lsl.l %d7,%d0
	or.l %d0,%d3
	jra .L1621
.L1622:
	move.l %a5,(%a1,%a0.l)
	move.l %d1,(%a4,%a0.l)
	mov3q.l #4,%d0
	jra .L1718
	.size	pmo_pre, .-pmo_pre
	.align	2
	.globl	pmo_post
	.type	pmo_post, @function
pmo_post:
	move.l -66650100,%d0
	lea (-92,%sp),%sp
	movem.l #31804,(%sp)
	move.l %d0,40(%sp)
	lea pmo,%a3
	move.l (%a3),%d0
	tst.l %d0
	jeq .L1720
	move.w #12,%a6
	lea (44,%sp),%a2
	move.l %a2,%a0
.L1721:
	clr.l (%a0)+
	subq.l #1,%a6
	tst.l %a6
	jne .L1721
	move.l pmo+104,%d1
	clr.l %d5
	lea pmo,%a4
	lea pmo+3464,%a0
	move.l %d1,36(%sp)
.L1722:
	cmp.l 36(%sp),%d5
	jne .L1731
	move.l pmo+300,%d2
	tst.l %d2
	jeq .L1736
	lea pmo+9280,%a5
	move.l #pmo,%d3
.L1735:
	btst #0,%d2
	jeq .L1733
	move.b 10064(%a4),%d0
	move.w %d0,%ccr
	jne .L1734
	pea -16(%a5)
	move.l %d3,%a0
	move.l 196(%a0),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L1734:
	move.b 10064(%a4),%d0
	move.w %d0,%ccr
	jpl .L1733
	move.l %a5,-(%sp)
	move.l %d3,%a1
	move.l 248(%a1),-(%sp)
	jsr 1074912702
	addq.l #8,%sp
.L1733:
	lsr.l #1,%d2
	addq.l #1,%a4
	addq.l #4,%d3
	lea (64,%a5),%a5
	tst.l %d2
	jne .L1735
.L1736:
	move.l %a6,%d0
	add.l #36,%d0
	move.l (%a2)+,(%a3,%d0.l*4)
	addq.l #1,%a6
	moveq #12,%d0
	cmp.l %a6,%d0
	jne .L1736
	mov3q.l #1,pmo+140
.L1737:
	move.l 40(%sp),-(%sp)
	jsr pmo_time
	addq.l #4,%sp
	move.l pmo+116,%d0
	cmp.l pmo+36.l,%d0
	jls .L1739
	move.l %d0,pmo+36
.L1739:
	add.l %d0,pmo+40
	move.l (%a3),%d0
	addq.l #1,pmo+44
	or.l 10092(%a3),%d0
	jne .L1719
	clr.b %d2
	move.b %d2,hook_gate+1
	move.l pmo+56,%d3
	cmp.l pmo+80.l,%d3
	jne .L1741
	move.l pmo+88,%a0
	cmp.l pmo+68.l,%a0
	jne .L1741
	move.l pmo+92,%a1
	cmp.l pmo+72.l,%a1
	jne .L1741
	move.l pmo+96,%d0
	cmp.l pmo+76.l,%d0
	jeq .L1719
.L1741:
	moveq #1,%d1
	move.b %d1,hook_gate+1
.L1719:
	movem.l (%sp),#31804
	lea (92,%sp),%sp
	rts
.L1731:
	move.b (%a0),%d1
	jeq .L1723
	mvz.b 1(%a0),%d0
	moveq #41,%d2
	cmp.l %d0,%d2
	jcs .L1724
	moveq #8,%d3
	cmp.l %d0,%d3
	jcc .L1723
	move.l 40(%a0),%d0
	move.l %d0,%d1
	add.l %d1,%d1
	move.l 28(%a0),%d3
	move.l %d1,%a5
	add.l #-2147420300,%a5
	mvz.w (%a5),%d2
	tst.l %d3
	jeq .L1727
	tst.l -2147418904
	jeq .L1726
	move.l %d0,%d1
	lsr.l #5,%d1
	add.l #128,%d1
	move.l (%a3,%d1.l*4),%d4
	moveq #31,%d1
	and.l %d0,%d1
	btst %d1,%d4
	jeq .L1726
	addq.l #1,pmo+52
	move.l #1100784300,%a1
	move.l (%a1),pmo+108
.L1727:
	move.l 4(%a0),%d0
	asr.l #8,%d0
	add.l %d2,%d0
	tst.l %d0
	jlt .L1742
	cmp.l #32767,%d0
	jgt .L1743
.L1728:
	move.w %d0,(%a5)
.L1723:
	addq.l #1,%d5
	lea (44,%a0),%a0
	jra .L1722
.L1726:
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
	jra .L1727
.L1742:
	clr.w %d0
	jra .L1728
.L1743:
	move.w #32767,%d0
	jra .L1728
.L1724:
	moveq #56,%d2
	cmp.l %d0,%d2
	jne .L1723
	move.l 4(%a0),%d0
	asr.l #8,%d0
	cmp.l #32767,%d0
	jle .L1729
	mvz.w #32767,%d0
.L1729:
	mvz.b %d1,%d1
	move.l 16(%a0),%d2
	subq.l #1,%d1
	and.l #8323072,%d2
	cmp.l #-32768,%d0
	jge .L1730
	mvs.w #-32768,%d0
.L1730:
	mvz.w %d0,%d0
	moveq #24,%d3
	or.l %d0,%d2
	mvs.w 28(%a0),%d0
	lsl.l %d3,%d0
	or.l %d0,%d2
	move.l %d2,44(%sp,%d1.l*4)
	jra .L1723
.L1720:
	tst.l pmo+140
	jeq .L1737
.L1738:
	move.l %d0,%d1
	add.l #36,%d1
	clr.l (%a3,%d1.l*4)
	moveq #12,%d1
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1738
	clr.l pmo+140
	jra .L1737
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
	jcs .L1774
	add.l #36,%d1
	lea pmo,%a0
	move.l (%a0,%d1.l*4),%a0
	tst.l %a0
	jeq .L1774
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
	jge .L1776
	moveq #127,%d0
.L1774:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L1776:
	tst.l %d0
	jgt .L1774
	mov3q.l #1,%d0
	jra .L1774
	.size	pmo_vel, .-pmo_vel
	.align	2
	.globl	rui_tick
	.type	rui_tick, @function
rui_tick:
	link.w %fp,#-228
	move.l #1123449124,%a0
	move.l -66650100,%d1
	movem.l #15612,(%sp)
	move.l (%a0),fp+8
	move.l 8(%fp),%a2
	clr.l fp
	move.l %d1,-176(%fp)
	clr.l fp+12
.L1782:
	mov3q.l #1,%d0
	cmp.l fp+20.l,%d0
	jeq .L1782
.L1783:
	mov3q.l #2,%d1
	cmp.l fp+20.l,%d1
	jeq .L1784
	move.l 1100667228,%d0
	cmp.l #cu_text,%d0
	jeq .L1785
	cmp.l 1100664624.l,%d0
	jne .L1785
	move.l #cu_text,%d2
	move.l %d2,1100667228
.L1785:
	move.l #1075731444,%d3
	cmp.l sv+88.l,%d3
	jeq .L1786
	move.l #1093765506,%a1
	moveq #11,%d4
	mvz.b (%a1),%d0
	cmp.l %d0,%d4
	jcs .L1786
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
.L1786:
	tst.b cu.l
	jne .L1787
	move.l #1128813124,%d6
	cmp.l 1073849308.l,%d6
	jne .L1787
	moveq #1,%d7
	pea 52.w
	move.b %d7,cu
	jsr cu_src_setup
	addq.l #4,%sp
	lea cu_steps,%a0
	move.l %a0,1073849316
	lea cu_setup,%a1
	move.l %a1,1073849312
.L1787:
	move.l rx,%d2
	move.l #-66650100,%a3
	addq.l #1,st+8
	move.l (%a3),st+300
	tst.l st
	jne .L1788
#APP
| 2936 "rui.c" 1
	.if RAM_RUI_SHADOW_SIZE < 1024
.error "registry buffer RUI_SHADOW is too small"
.endif
| 0 "" 2
#NO_APP
	pea 1024.w
	pea shadow
	lea ram_zero,%a2
	jsr (%a2)
#APP
| 2936 "rui.c" 1
	.if RAM_RUI_STAGING_SIZE < 1024
.error "registry buffer RUI_STAGING is too small"
.endif
| 0 "" 2
#NO_APP
	pea 1024.w
	pea staging
	jsr (%a2)
#APP
| 2936 "rui.c" 1
	.if RAM_RUI_COMP_SIZE < 1024
.error "registry buffer RUI_COMP is too small"
.endif
| 0 "" 2
#NO_APP
	pea 1024.w
	pea comp
	jsr (%a2)
#APP
| 2936 "rui.c" 1
	.if RAM_RUI_COMP_IN_SIZE < 1024
.error "registry buffer RUI_COMP_IN is too small"
.endif
| 0 "" 2
#NO_APP
	pea 1024.w
	pea comp_in
	jsr (%a2)
#APP
| 2937 "rui.c" 1
	.if RAM_RUI_TXT_ST_SIZE < 2816
.error "registry buffer RUI_TXT_ST is too small"
.endif
| 0 "" 2
#NO_APP
	lea (32,%sp),%sp
	pea 2816.w
	pea txt_st
	jsr (%a2)
#APP
| 2937 "rui.c" 1
	.if RAM_RUI_TXT_SH_SIZE < 2816
.error "registry buffer RUI_TXT_SH is too small"
.endif
| 0 "" 2
#NO_APP
	pea 2816.w
	pea txt_sh
	jsr (%a2)
#APP
| 2937 "rui.c" 1
	.if RAM_RUI_TXT_TL_SIZE < 2816
.error "registry buffer RUI_TXT_TL is too small"
.endif
| 0 "" 2
#NO_APP
	pea 2816.w
	pea txt_tl
	jsr (%a2)
#APP
| 2937 "rui.c" 1
	.if RAM_RUI_UX_SIZE < 3968
.error "registry buffer RUI_UX is too small"
.endif
| 0 "" 2
#NO_APP
	pea 3968.w
	pea ux
	jsr (%a2)
	move.l #rui_sysex,%d0
	move.l %d0,1075551840
	move.l #1381321040,%d1
	move.l %d1,1075551836
	mov3q.l #1,st
	move.l %d2,st+16
	lea (32,%sp),%sp
.L1789:
	move.l #ux,%d6
	jra .L1945
.L1784:
	pea 10000.w
	jsr 1074367512
	addq.l #4,%sp
	jra .L1783
.L1788:
	tst.b host_close.l
	jeq .L1790
	clr.b %d3
	lea commits,%a0
	move.b %d3,host_close
	move.b %d3,host_open
	move.l (%a0),sv+12
	mov3q.l #1,-(%sp)
	move.l %a2,-(%sp)
	jsr leave
	addq.l #8,%sp
.L1790:
	tst.b host_open.l
	jeq .L1791
	clr.b %d0
	clr.l -(%sp)
	mov3q.l #1,-(%sp)
	move.l %a2,-(%sp)
	move.b %d0,host_open
	jsr enter
	lea (12,%sp),%sp
.L1791:
	move.l st+956,%d0
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L1792
	cmp.l #65534,%d0
	jhi .L1793
	tst.l %d0
	jne .L1794
	moveq #50,%d3
	cmp.l st+8.l,%d3
	jcc .L1795
.L1794:
	addq.l #1,%d0
	move.l %d0,st+956
	moveq #10,%d4
	cmp.l %d0,%d4
	jne .L1793
.L1796:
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
| 2965 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jsr sq_forget
	lea commits,%a0
	move.l (%a0),pm+28
	clr.l ls_host_p13
.L1797:
	move.l host_rehello,%d0
	cmp.l st+1102.l,%d0
	jeq .L1801
	move.l %d0,st+1102
	moveq #9,%d0
	cmp.l st+956.l,%d0
	jcc .L1801
	move.l st+1098,%d1
	move.l st+8,%d0
	tst.l %d1
	jeq .L1802
	move.l %d0,%a0
	sub.l %d1,%a0
	moveq #19,%d1
	cmp.l %a0,%d1
	jcc .L1801
.L1802:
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
| 2975 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jsr sq_forget
	clr.l ls_host_p13
.L1801:
	tst.b st+992.l
	jeq .L1803
	tst.b sv.l
	jeq .L1803
	moveq #1,%d5
	lea sv+1,%a0
	move.w #257,%a1
	move.b (%a0),sv+5
	move.b %d5,sv+4
	move.w %a1,sv+6
.L1803:
	tst.l splash_req
	jeq .L1805
	move.l splash_req,%d3
	clr.l splash_req
	tst.l st+4
	jne .L1806
	moveq #127,%d0
	and.l %d0,%d3
	tst.l %d3
	jeq .L1807
	tst.l commits
	jne .L1808
.L1806:
	addq.l #1,st+984
.L1805:
	tst.l st+4
	jeq .L1810
	cmp.l st+16.l,%d2
	jeq .L1811
	clr.l st+12
.L1812:
	move.l %d2,st+16
	clr.b %d0
	move.l st+8,%a1
	lea st+408,%a0
	clr.l -184(%fp)
.L1818:
	move.l (%a0)+,%d1
	tst.l %d1
	jeq .L1816
	move.l %a1,%d3
	sub.l %d1,%d3
	jmi .L1816
	moveq #1,%d0
	clr.l -4(%a0)
.L1816:
	addq.l #1,-184(%fp)
	moveq #16,%d4
	cmp.l -184(%fp),%d4
	jne .L1818
	tst.b %d0
	jeq .L1819
	mov3q.l #1,st+344
.L1819:
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr sv_tick
	addq.l #8,%sp
	tst.b ls.l
	jeq .L1820
	move.l ls_smpl,%d1
	lea sv,%a0
	move.b (%a0),%d0
	tst.l %d1
	jeq .L1821
	tst.b sv+8.l
	jne .L1822
	tst.b %d0
	jeq .L1823
	tst.b sv+3.l
	jne .L1823
	mvz.b sv+1,%d1
	mvz.b ls+1,%d0
	cmp.l %d1,%d0
	jne .L1823
	tst.l st+4
	jne .L1823
	move.l commits,%d5
	cmp.l sv+12.l,%d5
	jne .L1823
	move.l st+8,%d0
	moveq #20,%d6
	sub.l ls+130,%d0
	cmp.l %d0,%d6
	jcc .L1820
.L1823:
	move.l commits,%a0
	cmp.l sv+12.l,%a0
	jne .L1825
	move.l st+8,%d0
	moveq #20,%d1
	sub.l ls+130,%d0
	cmp.l %d0,%d1
	jcc .L1825
	move.l st+968,%d2
	addq.l #1,%d2
	move.l %d2,ls+138
	jra .L1825
.L1795:
	move.l st+4,%d0
	tst.l %d0
	jeq .L1793
	moveq #10,%d5
	move.l %d5,st+956
	jra .L1796
.L1793:
	move.l st+960,%d3
	move.l %d3,%d1
	subq.l #1,%d1
	lsr.l #1,%d1
	jne .L1797
	moveq #20,%d1
	moveq #20,%d5
	muls.l %d3,%d1
	cmp.l %d1,%d5
	seq %d1
	neg.l %d1
	tst.b %d1
	jeq .L1798
	moveq #30,%d1
.L1799:
	cmp.l %d1,%d0
	jne .L1797
	cmp.l st+964.l,%d2
	jne .L1800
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
| 2967 "rui.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jra .L1797
.L1798:
	moveq #50,%d1
	jra .L1799
.L1800:
	mov3q.l #3,st+960
	jra .L1797
.L1792:
	tst.l %d0
	jeq .L1804
	moveq #1,%d0
	addq.l #1,pmo+72
	move.b %d0,hook_gate+1
.L1804:
	clr.b %d1
	lea host_rehello,%a0
	move.l (%a0),st+1102
	clr.l qp+4
	lea qp+56,%a1
	move.l (%a1),qp+60
	lea qp+92,%a3
	clr.l st+956
	move.l (%a3),qp+96
	clr.l ls_host_presets
	clr.l ls_host_p13
	clr.l fk_claim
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
	jeq .L1803
	jsr sq_forget
	jra .L1803
.L1807:
	mov3q.l #2,-(%sp)
	move.l %a2,-(%sp)
	jsr splash_end
	addq.l #8,%sp
	jra .L1805
.L1808:
	tst.l st+972
	jne .L1809
	mov3q.l #1,st+972
	jsr ovl_pub
	addq.l #1,st+980
	mov3q.l #-1,st+20
	clr.l st+12
	mov3q.l #1,st+344
.L1809:
	move.l %d3,st+976
	jra .L1805
.L1811:
	move.l st+12,%d0
	addq.l #1,%d0
	move.l %d0,st+12
	moveq #19,%d1
	cmp.l %d0,%d1
	jcc .L1812
	mov3q.l #2,-(%sp)
	move.l %a2,-(%sp)
	jsr leave
	clr.l mask_set
.L2364:
	addq.l #8,%sp
	jra .L1812
.L1810:
	tst.l st+972
	jeq .L1812
	cmp.l st+16.l,%d2
	jeq .L1813
	clr.l st+12
.L1814:
	move.l st+976,%d0
	subq.l #1,%d0
	move.l %d0,st+976
	tst.l %d0
	jne .L1812
	mov3q.l #1,-(%sp)
	jra .L2365
.L1813:
	move.l st+12,%d0
	addq.l #1,%d0
	move.l %d0,st+12
	moveq #19,%d3
	cmp.l %d0,%d3
	jcc .L1814
	mov3q.l #3,-(%sp)
.L2365:
	move.l %a2,-(%sp)
	jsr splash_end
	jra .L2364
.L1831:
	tst.b sv.l
	jeq .L1829
	tst.b sv+8.l
	jeq .L1829
	mvz.b sv+1,%d2
	mvz.b 1093765506,%d1
	cmp.l %d2,%d1
	jne .L1829
	mvz.b sv+2,%d1
	cmp.l %d0,%d1
	jne .L1829
	clr.l -(%sp)
	clr.l -(%sp)
	jsr ls_enc
	addq.l #8,%sp
	tst.l %d0
	jeq .L1829
	clr.l u46+8
	addq.l #1,u46+28
	jra .L1829
.L1834:
	mvz.b %d2,%d2
	move.l %d2,-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	jsr enter
	lea (12,%sp),%sp
	addq.l #1,pm+12
.L1832:
	tst.l st+4
	jne .L1835
.L1836:
	tst.l st+1058
	jne .L1837
.L1838:
	tst.l st+4
	jeq .L1840
.L1844:
	tst.l st+1058
	jne .L1845
	move.l commits,%d2
	cmp.l st+20.l,%d2
	jne .L1846
	tst.l st+344
	jeq .L1845
.L1846:
	moveq #1,%d3
	move.b %d3,32(%a2)
	jra .L1845
.L1839:
	move.l sv+88,%d0
	cmp.l #1075650164,%d0
	jeq .L1841
	move.l %d0,-(%sp)
	jsr overlay
	addq.l #4,%sp
	tst.l %d0
	jeq .L1842
.L1841:
	mov3q.l #1,st+1062
	jra .L1838
.L1842:
	tst.l st+1062
	jne .L1843
	move.l st+8,%d0
	moveq #20,%d1
	sub.l st+1066,%d0
	cmp.l %d0,%d1
	jcc .L1838
.L1843:
	clr.l st+1058
	mov3q.l #-1,st+20
	mov3q.l #1,st+344
	jra .L1838
.L1849:
	clr.l sq+468
	clr.l st+1006
.L1851:
	clr.b %d4
	move.b %d4,led_owed
	jsr led_restore
	move.l led_again,%d0
	tst.l %d0
	jeq .L1858
	tst.b ov_on.l
	jne .L1858
	move.l st+8,%d1
	sub.l %d0,%d1
	jmi .L1858
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L1859
.L2366:
	addq.l #1,st+1018
.L1858:
	move.l sq+468,%d2
	move.l pg_gen,%d0
	mvz.b ovp_on,%d4
	tst.l %d2
	jeq .L1863
	cmp.l sq+472.l,%d0
	jeq .L1864
	btst #0,%d0
	jne .L1864
	move.b pg_req,%d5
	move.b pg_req+1,%d3
	move.b pg_req+2,%d2
	move.b pg_req+3,%d1
	cmp.l pg_gen.l,%d0
	jne .L1864
	move.b %d5,sq+480
	move.b %d3,sq+481
	move.b %d2,sq+482
	move.b %d1,sq+483
	move.l %d0,sq+472
	mov3q.l #1,sq+476
.L1864:
	clr.l %d2
	clr.l %d0
	lea sq+480,%a0
.L1866:
	mvz.b (%a0,%d0.l),%d3
	moveq #111,%d6
	cmp.l %d3,%d6
	jcs .L1865
	mov3q.l #1,%d3
	lsl.l %d0,%d3
	or.l %d3,%d2
.L1865:
	addq.l #1,%d0
	mov3q.l #4,%d7
	cmp.l %d0,%d7
	jne .L1866
.L1863:
	cmp.l %d4,%d2
	jne .L1867
	tst.l sq+476
	jeq .L1868
.L1867:
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L2082
	addq.l #1,st+1018
.L1868:
	tst.l st+4
	jeq .L2083
	tst.l st+1058
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
.L1876:
	move.l st+8,%d0
	moveq #10,%d7
	divu.l %d7,%d0
	btst #0,%d0
	jeq .L2084
	clr.b %d3
.L1877:
	mvz.b k44+24,%d0
	cmp.l %d2,%d0
	jne .L1878
	tst.l %d2
	jeq .L1879
	mvz.b k44+25,%d1
	mvz.b %d3,%d0
	cmp.l %d1,%d0
	jeq .L1879
.L1878:
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L1880
	addq.l #1,st+1018
.L1879:
	lea ms,%a3
	tst.l (%a3)
	jeq .L1883
	tst.l ms+4
	jne .L1884
.L1883:
	clr.l %d2
.L1885:
	cmp.l ms+212.l,%d2
	jeq .L1886
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L1887
	addq.l #1,st+1018
.L1886:
	move.l ms+160,%d1
	cmp.l ms+184.l,%d1
	jeq .L1890
	btst #0,%d1
	jne .L1890
	clr.l %d0
	lea (-140,%fp),%a0
.L1891:
	lea (%a3,%d0.l),%a1
	moveq #20,%d2
	lea (164,%a1),%a1
	move.b (%a1),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d2
	jne .L1891
	cmp.l ms+160.l,%d1
	jne .L1890
	clr.b %d3
	move.l %a0,-(%sp)
	move.l %d1,ms+184
	move.b %d3,-121(%fp)
	jsr ms_say
	addq.l #4,%sp
.L1890:
	move.l ms+188,%d0
	tst.l %d0
	jeq .L1893
	sub.l st+8,%d0
	tst.l %d0
	jgt .L1894
	clr.l ms+188
.L1894:
	moveq #1,%d4
	move.b %d4,32(%a2)
.L1893:
	tst.l ms+8
	jeq .L1895
	move.l st+8,%d0
	mov3q.l #5,%d5
	sub.l ms+12,%d0
	cmp.l %d0,%d5
	jcc .L1895
	clr.l ms+8
	jsr ms_stock_ok
	tst.l %d0
	jeq .L1896
	pea ms+28
	moveq #16,%d6
	move.l ms+24,-(%sp)
	or.l %d6,st+216
	addq.l #1,ms+224
	jsr 1074397898
	addq.l #8,%sp
.L1895:
	jsr ms_acc_out
	jsr ms_send
	jsr flush
	move.b pc+79,%d2
	move.l pc_seq,%d1
	lea pc,%a2
	tst.b %d2
	jne .L1897
	btst #0,%d1
	jne .L1898
	cmp.l pc+72.l,%d1
	jeq .L1898
	clr.l %d0
	lea pc_req,%a0
	lea (-140,%fp),%a3
.L1899:
	lea (%a0,%d0.l),%a1
	mov3q.l #6,%d3
	move.b (%a1),(%a3,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d3
	jne .L1899
	cmp.l pc_seq.l,%d1
	jne .L1898
	move.b -140(%fp),%d3
	move.w pc+82,%d0
	moveq #127,%d4
	move.l %d1,pc+72
	moveq #11,%d6
	mvz.b %d3,%d5
	addq.l #1,%d0
	move.w %d0,pc+82
	move.b %d4,pc+77
	cmp.l %d5,%d6
	jlt .L1901
	jsr 1075320104
	move.l %d0,-(%sp)
	jsr 1073963888
	addq.l #4,%sp
	tst.l %d0
	jne .L1902
.L1901:
	moveq #3,%d2
.L1903:
	move.b %d2,pc+78
	mvz.b %d2,%d2
	move.b %d3,pc+76
	add.l #42,%d2
	move.w (%a2,%d2.l*2),%d0
	addq.l #1,%d0
	move.w %d0,(%a2,%d2.l*2)
	moveq #1,%d0
	move.b %d0,pc+79
.L1897:
	moveq #-9,%d0
	move.w #10242,%d2
	lea pc+76,%a0
	lea pc+78,%a1
	move.w (%a0),-134(%fp)
	move.b (%a1),-132(%fp)
	pea 10.w
	move.l #-260222380,%d1
	pea -140(%fp)
	move.l %d1,-140(%fp)
	move.w %d2,-136(%fp)
	move.b %d0,-131(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1898
	move.w pc+92,%d0
	clr.b %d1
	addq.l #1,%d0
	move.b %d1,pc+79
	move.w %d0,pc+92
.L1898:
	move.b st+992,%d0
	move.b st+161,%d1
	or.l %d1,%d0
	tst.b %d0
	jne .L1918
	jsr mr_tick
	tst.l %d0
	jeq .L1918
	tst.b sv+4.l
	jeq .L1919
	move.w #-2304,%a1
	move.w #10497,%d3
	lea sv+5,%a0
	move.w (%a0),-134(%fp)
	pea 9.w
	move.l #-260222380,%d2
	pea -140(%fp)
	move.l %d2,-140(%fp)
	move.w %d3,-136(%fp)
	move.w %a1,-132(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1921
	clr.b %d0
	addq.l #1,sv+64
	move.b %d0,sv+4
.L1919:
	tst.b sv+102.l
	jeq .L1922
	moveq #127,%d0
	moveq #127,%d4
	and.l sv+92,%d0
	move.w #11009,%d3
	move.l #-260222380,%d1
	moveq #14,%d5
	move.l %d1,-172(%fp)
	moveq #28,%d1
	move.l sv+88,%d2
	moveq #127,%d6
	lea sv+100,%a0
	move.b (%a0),-166(%fp)
	move.b %d0,-165(%fp)
	move.l %d2,%d0
	lsr.l %d1,%d0
	move.w %d3,-168(%fp)
	moveq #21,%d3
	move.b %d0,-164(%fp)
	move.l %d2,%d0
	lsr.l %d3,%d0
	and.l %d4,%d0
	move.b %d0,-163(%fp)
	move.l %d2,%d0
	lsr.l %d5,%d0
	and.l %d4,%d0
	move.b %d0,-162(%fp)
	move.l %d2,%d0
	lsr.l #7,%d0
	and.l %d4,%d0
	move.b %d0,-161(%fp)
	moveq #127,%d0
	and.l %d2,%d0
	move.b %d0,-160(%fp)
	move.l sv+96,%d0
	cmp.l %d0,%d6
	jcc .L1923
	moveq #127,%d0
.L1923:
	move.b %d0,-159(%fp)
	clr.l %d0
	lea (-140,%fp),%a0
	lea (-172,%fp),%a1
.L1924:
	lea (%a1,%d0.l),%a2
	moveq #14,%d1
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1924
	moveq #-9,%d3
	pea 15.w
	move.l %a0,-(%sp)
	move.b %d3,-126(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1921
	clr.b %d4
	lea sv+100,%a0
	move.b (%a0),sv+101
	lea st+8,%a1
	move.l %d2,sv+104
	move.l (%a1),sv+108
	addq.l #1,sv+112
	move.b %d4,sv+102
.L1922:
	tst.b sv.l
	jeq .L1921
	mvz.b sv+1,%d0
	not.l %d0
	move.l %d0,-(%sp)
	jsr cu_steps
	addq.l #4,%sp
	tst.l %d0
	jne .L1921
	move.l sv+120,%a2
	cmp.l sv+116.l,%a2
	jeq .L1926
	moveq #1,%d0
	move.b %d0,sv+7
.L1926:
	lea (-172,%fp),%a3
	clr.l %d3
	lea sv,%a4
	mov3q.l #-1,%d2
	move.l %a3,%a2
.L1931:
	mvz.b sv+1,%d0
	move.l sv+116,-(%sp)
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr sv_word
	lea (12,%sp),%sp
	move.b sv+7,%d4
	move.w %d0,(%a3)
	tst.b %d4
	jne .L1927
	mvz.w %d0,%d1
	mvz.w 24(%a4),%d6
	cmp.l %d1,%d6
	jeq .L1928
.L1927:
	cmp.l -184(%fp),%d3
	jge .L1929
	move.l %d3,-184(%fp)
.L1929:
	move.l %d3,%d2
.L1928:
	mov3q.l #7,%d1
	cmp.l %d3,%d1
	jge .L1930
	tst.w %d0
	jeq .L1930
	mvz.b sv+1,%d0
	move.l %d0,-(%sp)
	jsr cu_mi_settling
	addq.l #4,%sp
	tst.l %d0
	jne .L1921
.L1930:
	addq.l #2,%a3
	addq.l #1,%d3
	addq.l #2,%a4
	moveq #16,%d0
	cmp.l %d3,%d0
	jne .L1931
	tst.b %d4
	jne .L2086
	mov3q.l #-1,%d1
	cmp.l %d2,%d1
	jne .L1932
.L1921:
	jsr arp_tick
.L1918:
	tst.l st
	jne .L1789
.L1942:
	mvz.b cu+9,%d2
	tst.l %d2
	jeq .L1972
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
	jeq .L1973
	move.l st+8,%d0
	mov3q.l #4,%d4
	sub.l cu+16,%d0
	cmp.l %d0,%d4
	jcc .L1972
.L1977:
	clr.b %d5
	move.b %d5,cu+9
.L1972:
	tst.l st
	jeq .L1978
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L1979
	tst.l st+968
	jeq .L1979
	move.l dp,%d0
	move.b 1093765506,%d2
	tst.l %d0
	jeq .L1980
	move.w #18689,%d3
	moveq #1,%d4
	move.w #-2304,%d5
	pea 9.w
	move.l #-260222380,%d1
	pea -140(%fp)
	move.b %d0,-133(%fp)
	move.l %d1,-140(%fp)
	move.w %d3,-136(%fp)
	move.b %d4,-134(%fp)
	move.w %d5,-132(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1982
	clr.l dp
.L1980:
	tst.b k44+20.l
	jeq .L1983
	move.l k44+20,%d0
	and.l #16776960,%d0
	tst.l %d0
	jne .L1983
	tst.l st+4
	jeq .L1984
	tst.l st+1058
	jne .L1983
.L1984:
	move.l st+8,%d0
	sub.l k44,%d0
	lsr.l #3,%d0
	jeq .L1983
	move.l sv+88,-(%sp)
	jsr overlay
	addq.l #4,%sp
	or.l ov_list,%d0
	jne .L1983
	tst.l st+4
	sne %d0
	move.w #257,%d7
	neg.l %d0
	move.b %d0,k44+26
	move.w %d7,k44+22
.L1983:
	move.b k44+23,%d0
	jeq .L1985
	tst.b k44+26.l
	seq %d1
	move.w #18689,%a1
	move.w #-2304,%d3
	pea 9.w
	move.l #-260222380,%a0
	pea -140(%fp)
	move.l %a0,-140(%fp)
	addq.l #5,%d1
	move.b %d1,-134(%fp)
	mov3q.l #1,%d1
	eor.l %d1,%d0
	move.w %a1,-136(%fp)
	move.w %d3,-132(%fp)
	tst.b %d0
	seq %d0
	neg.l %d0
	move.b %d0,-133(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1982
	mvz.b k44+23,%d0
	tst.b k44+26.l
	jeq .L1988
	mov3q.l #1,%d4
	cmp.l %d0,%d4
	jne .L1989
	addq.l #1,k44+28
.L1990:
	clr.b %d0
	move.b %d0,k44+23
.L1985:
	mvz.b %d2,%d1
	moveq #11,%d3
	cmp.l %d1,%d3
	jcs .L1982
	move.b %d2,%d4
	moveq #127,%d0
	and.l -2147457096,%d0
	ext.w %d4
	mulu.w #2531,%d0
	mulu.w #152,%d4
	move.l %d4,%a0
	add.l %d0,%a0
	add.l #1092966773,%a0
	move.b (%a0),%d3
	move.l st+968,%d0
	move.l %d4,-180(%fp)
	mvz.b %d3,%d5
	cmp.l dp+8.l,%d0
	jeq .L1993
	clr.b %d4
	move.l %d0,dp+8
	move.b %d4,dp+22
.L1994:
	moveq #52,%d6
	cmp.l %d5,%d6
	jcs .L2089
	move.b %d3,%d0
	move.l #1075572644,%a0
	ext.w %d0
	mvz.w %d0,%d0
	lsl.l #3,%d0
	move.l (%a0,%d0.l),%a0
.L1996:
	moveq #2,%d0
	move.w #18689,%a1
	move.l #-260222380,%d7
	move.b %d2,-133(%fp)
	move.l %d7,-140(%fp)
	move.b %d0,-134(%fp)
	moveq #127,%d0
	and.l %d3,%d0
	move.w %a1,-136(%fp)
	move.b %d0,-132(%fp)
	tst.l %a0
	jeq .L2090
	move.l %a0,%d0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	sls %d0
	mvs.b %d0,%d0
	neg.l %d0
.L1997:
	clr.l %d1
	lea (-140,%fp),%a1
.L1999:
	tst.l %d0
	jeq .L2370
	move.b (%a0,%d1.l),%d6
	move.l %d6,%d7
	subq.l #1,%d7
	mvz.b %d7,%d4
	moveq #125,%d7
	cmp.l %d4,%d7
	jcs .L2092
.L1998:
	move.b %d6,9(%a1,%d1.l)
	addq.l #1,%d1
	moveq #12,%d4
	cmp.l %d1,%d4
	jne .L1999
	moveq #-9,%d6
	pea 22.w
	move.l %a1,-(%sp)
	move.b %d6,-119(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1982
	move.w #257,%d7
	move.b %d2,dp+20
	move.b %d3,dp+21
	addq.l #1,dp+12
	move.w %d7,dp+22
	jra .L1995
.L1859:
	jsr led_stock
	move.l #1100088672,-(%sp)
	jsr 1073746414
	clr.l led_again
.L2367:
	addq.l #4,%sp
	jra .L1858
.L2082:
	clr.l %d0
	lea sq+480,%a0
	lea ovp_col,%a1
.L1869:
	btst %d0,%d2
	jeq .L1870
	lea (%a0,%d0.l),%a3
	move.b (%a3),(%a1,%d0.l)
.L1870:
	addq.l #1,%d0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jne .L1869
	move.b %d2,ovp_on
	or.l %d2,%d4
	move.l %fp,%d5
	clr.l %d3
	lea shp,%a3
	add.l #-140,%d5
	lea sq+480,%a4
	lea rui_uart_raw,%a5
.L1875:
	btst %d3,%d4
	jeq .L1871
	moveq #-76,%d6
	moveq #43,%d0
	mov3q.l #1,%d7
	sub.l %d3,%d0
	move.b %d0,-139(%fp)
	move.l %d2,%d0
	lsr.l %d3,%d0
	sub.l %a0,%a0
	and.l %d7,%d0
	move.b %d6,-140(%fp)
.L1874:
	tst.l %d0
	jeq .L1872
	move.b (%a4,%d3.l),%d1
.L1873:
	move.b %d1,2(%a0,%d5.l)
	addq.l #1,%a0
	mov3q.l #4,%d1
	cmp.l %a0,%d1
	jne .L1874
	move.l %d5,-(%sp)
	mov3q.l #6,-(%sp)
	jsr (%a5)
	addq.l #8,%sp
.L1871:
	addq.l #1,%d3
	addq.l #4,%a3
	mov3q.l #4,%d6
	cmp.l %d3,%d6
	jne .L1875
	move.l #1100088672,-(%sp)
	jsr 1073746414
	clr.l sq+476
	addq.l #4,%sp
	jra .L1868
.L1872:
	move.b (%a3,%a0.l),%d1
	jra .L1873
.L2083:
	clr.l %d2
	jra .L1876
.L2084:
	moveq #111,%d3
	jra .L1877
.L1880:
	move.b %d3,ovt_col
	move.b %d2,%d4
	move.b %d2,ovt_on
	lea led_send4,%a0
	tst.l %d2
	jeq .L1881
	move.b %d3,-137(%fp)
	move.b %d3,-138(%fp)
	move.b %d3,-139(%fp)
	move.b %d3,-140(%fp)
	pea -140(%fp)
	pea 55.w
	jsr (%a0)
	addq.l #1,k44+12
.L2368:
	addq.l #4,%sp
	move.l #1100088672,(%sp)
	jsr 1073746414
	addq.l #4,%sp
	move.b %d4,k44+24
	move.b %d3,k44+25
	jra .L1879
.L1881:
	pea sht
	pea 55.w
	jsr (%a0)
	addq.l #1,k44+16
	jra .L2368
.L1884:
	tst.l st+4
	jne .L1883
	tst.b ov_on.l
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
	jra .L1885
.L1887:
	tst.l %d2
	jeq .L1888
	moveq #47,%d0
	moveq #60,%d1
	moveq #3,%d3
	move.l #791621423,%d4
	lea led_send4,%a4
	move.l %d4,-140(%fp)
	move.l #1010580540,%d5
	move.b %d0,ovm_col
	move.b %d1,ovm_col+1
	move.b %d3,ovm_on
	move.l %fp,%d3
	add.l #-140,%d3
	move.l %d3,-(%sp)
	pea 14.w
	jsr (%a4)
	move.l %d3,-(%sp)
	pea 15.w
	move.l %d5,-140(%fp)
	jsr (%a4)
	lea (16,%sp),%sp
.L1889:
	move.l #1100088672,-(%sp)
	jsr 1073746414
	move.l %d2,ms+212
	addq.l #4,%sp
	jra .L1886
.L1888:
	clr.b %d6
	move.b %d6,ovm_on
	tst.b ov_on.l
	jne .L1889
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
	jeq .L1889
	moveq #35,%d7
	pea -140(%fp)
	mov3q.l #2,-(%sp)
	move.b %d0,-139(%fp)
	move.b %d7,-140(%fp)
	jsr rui_uart_raw
	addq.l #8,%sp
	jra .L1889
.L1896:
	moveq #16,%d7
	or.l %d7,st+280
	jra .L1895
.L1902:
	move.b %d3,%d4
	moveq #127,%d0
	moveq #127,%d7
	and.l -2147457096,%d0
	ext.w %d4
	mulu.w #2531,%d0
	move.w %d4,%d6
	move.l %d0,%a0
	mulu.w #152,%d6
	add.l %d6,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	move.l %d0,-(%sp)
	move.l %d5,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	mvz.b %d0,%d0
	cmp.l %d0,%d7
	jeq .L1901
	moveq #127,%d0
	moveq #46,%d1
	and.l -2147457096,%d0
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d6,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d0
	cmp.l %d0,%d1
	jeq .L1901
	tst.b 60(%a2,%d5.l)
	jeq .L1904
	move.l st+8,%d0
	moveq #20,%d6
	sub.l (%a2,%d5.l*4),%d0
	cmp.l %d0,%d6
	jcc .L1905
.L1904:
	moveq #1,%d2
	jra .L1903
.L1905:
	lea 48(%a2,%d5.l),%a0
	move.b (%a0),77(%a2)
	jsr 1075312702
	move.l %d0,-(%sp)
	jsr 1074458688
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	jsr 1074442802
	lea (12,%sp),%sp
	move.l %d0,%a4
	move.l 44(%a4),%a5
	tst.l %a5
	jeq .L1901
	move.l (%a5),%a0
	move.l %a5,-(%sp)
	move.l 40(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l 32(%a5),%a1
	move.l %d0,-180(%fp)
	tst.l %a1
	jeq .L1906
	move.l %a1,%d5
	move.l %a1,%a0
	add.l #4752,%d5
	clr.l %d1
.L1910:
	mvz.b (%a0),%d6
	cmp.l #255,%d6
	jeq .L1908
	mvz.b 1(%a0),%d6
	cmp.l #255,%d6
	jeq .L1908
	addq.l #1,%d1
.L1908:
	lea (66,%a0),%a0
	cmp.l %d5,%a0
	jne .L1910
	mulu.w #5674,%d4
	mvz.b %d3,%d0
	move.l #1075599904,%a5
	add.l -180(%fp),%d4
.L1915:
	mvz.b 3(%a5),%d6
	move.l %a1,%a0
.L1913:
	mvz.b (%a0),%d7
	cmp.l %d7,%d6
	jne .L1911
	mvz.b 1(%a0),%d7
	cmp.l %d0,%d7
	jeq .L1912
.L1911:
	lea (66,%a0),%a0
	cmp.l %d5,%a0
	jne .L1913
	move.l %d4,%a0
	tst.b 5653(%a0)
	jne .L2078
	mov3q.l #1,%a0
	jra .L2079
.L2078:
	mov3q.l #2,%a0
.L2079:
	add.l %a0,%d1
	moveq #71,%d6
	cmp.l %d1,%d6
	jlt .L2085
.L1912:
	addq.l #4,%a5
	addq.l #1,%d4
	cmp.l #1075599920,%a5
	jne .L1915
.L1906:
	mvz.b -139(%fp),%d1
	moveq #21,%d4
	move.l %d1,-(%sp)
	mvz.b pc+77,%d1
	move.l %d1,-(%sp)
	move.l %a4,-(%sp)
	jsr 1074530058
	move.b %d3,%d1
	lea (12,%sp),%sp
	move.l -180(%fp),%d0
	ext.w %d1
	mulu.w #5674,%d1
	add.l %d1,%d0
	move.l %d0,%a5
	lea (5632,%a5),%a5
.L1916:
	tst.b (%a5,%d4.l)
	sne %d1
	mvz.b pc+77,%d0
	moveq #25,%d7
	mvs.b %d1,%d1
	neg.l %d1
	move.l %d1,-(%sp)
	mvz.b -19(%a3,%d4.l),%d1
	lsl.l #8,%d1
	move.l %d1,-(%sp)
	move.l %d4,-(%sp)
	move.l %d0,-(%sp)
	move.l %a4,-(%sp)
	jsr 1074529568
	addq.l #1,%d4
	lea (20,%sp),%sp
	cmp.l %d4,%d7
	jne .L1916
	jra .L1903
.L2085:
	moveq #2,%d2
	jra .L1903
.L2086:
	clr.l -184(%fp)
	moveq #15,%d2
.L1932:
	move.l sv+116,%d0
	not.l %d0
	add.l %d0,%d0
	subx.l %d0,%d0
	neg.l %d0
	move.b sv+1,%d1
	move.l #-260222380,%d3
	move.w #10753,%d4
	move.b -181(%fp),-133(%fp)
	lea (-140,%fp),%a0
	move.l %d3,-140(%fp)
	lea (9,%a0),%a1
	lsl.l #6,%d0
	move.w %d4,-136(%fp)
	or.l %d1,%d0
	move.l %d2,%d1
	addq.l #1,%d1
	move.b %d0,-134(%fp)
	move.l %d1,%d0
	sub.l -184(%fp),%d0
	move.b %d0,-132(%fp)
	move.l -184(%fp),%d0
.L1933:
	cmp.l %d2,%d0
	jle .L1934
	cmp.l -184(%fp),%d1
	sge %d1
	move.l %d1,%d0
	neg.l %d0
	tst.b %d0
	jeq .L1935
	move.l %d2,%d0
	sub.l -184(%fp),%d0
	add.l %d0,%d0
	add.l #11,%d0
.L1936:
	moveq #-9,%d6
	lea (%fp,%d0.l),%a1
	neg.l %d1
	move.b %d6,-140(%a1)
	tst.b %d1
	jeq .L1937
	move.l %d2,%d0
	addq.l #6,%d0
	sub.l -184(%fp),%d0
	add.l %d0,%d0
.L1938:
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1921
	lea sv+24,%a0
.L1939:
	cmp.l -184(%fp),%d2
	jge .L1940
	clr.b %d2
	move.l sv+116,%d0
	addq.l #1,sv+68
	move.b %d2,sv+7
	tst.l %d0
	jlt .L1941
	addq.l #1,sv+124
.L1941:
	move.l %d0,sv+120
	jra .L1921
.L1934:
	move.w (%a2,%d0.l*2),%d3
	moveq #127,%d5
	addq.l #1,%d0
	addq.l #2,%a1
	move.l %d3,%d4
	lsr.l #7,%d4
	and.l %d5,%d3
	move.b %d4,-2(%a1)
	move.b %d3,-1(%a1)
	jra .L1933
.L1935:
	moveq #9,%d0
	jra .L1936
.L1937:
	moveq #10,%d0
	jra .L1938
.L1940:
	move.l -184(%fp),%d1
	lea (%a2,%d1.l*2),%a3
	move.w (%a3),(%a0,%d1.l*2)
	addq.l #1,%d1
	move.l %d1,-184(%fp)
	jra .L1939
.L1946:
	mvz.b ux+3922,%d0
	move.l %d0,-(%sp)
	mvz.b ux+3921,%d0
	move.l %d0,-(%sp)
	mvz.b ux+3920,%d0
	move.l %d0,-(%sp)
	pea 72.w
	jsr send3
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L1942
	move.l ux+3944,%d1
	mov3q.l #1,%d0
	lea ux+3920,%a0
.L1943:
	cmp.l %d0,%d1
	jhi .L1944
	subq.l #1,%d1
	move.l %d1,ux+3944
	addq.l #1,ux+32
.L1945:
	tst.l ux+3944
	jne .L1946
.L1947:
	move.l ux+3880,%d2
	cmp.l ux+3884.l,%d2
	jeq .L1942
	mov3q.l #7,%d3
	cmp.l ux+3944.l,%d3
	jcs .L1942
	mov3q.l #7,%d0
	and.l ux+3884,%d0
	lsl.l #2,%d0
	move.l %d0,%a2
	add.l #ux+3888,%a2
	move.b 1(%a2),%d7
	moveq #127,%d0
	and.l -2147457096,%d0
	move.b (%a2),%d3
	mvz.b %d7,%d4
	mulu.w #2531,%d0
	move.w %d3,%a3
	move.l %d4,%a1
	move.l %a1,%d5
	mvz.b %d3,%d4
	add.l #9,%d5
	move.l %d0,%a0
	add.l #1092966773,%a0
	move.w %d4,%d0
	mulu.w #152,%d0
	move.b (%a0,%d0.l),%d0
	mvz.b %d0,%d2
	move.w %d0,%a4
	move.l %d2,-(%sp)
	move.l %d5,-(%sp)
	move.l %a1,-188(%fp)
	jsr 1073770536
	addq.l #8,%sp
	move.l ux+3884,%a0
	move.l -188(%fp),%a1
	move.l %d0,%a5
	tst.l %d0
	jle .L2087
	mvz.b 2(%a2),%d3
	mvz.b 3(%a2),%d0
	lsl.l #8,%d3
	add.l %d0,%d0
	or.l %d0,%d3
	mov3q.l #7,%d0
	cmp.l %a1,%d0
	jlt .L1949
	move.l %a4,%d0
	add.l #-46,%d0
	mvz.b %d0,%d0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jcc .L1950
	moveq #52,%d0
	cmp.l %d2,%d0
	jne .L1951
.L1950:
	cmp.l 1075595760.l,%d2
	jne .L1952
.L1951:
	tst.l %a1
	jne .L1954
.L1955:
	move.l %a0,%d1
	mov3q.l #7,%d2
	and.l %d2,%d1
	move.l %d6,%a0
	add.l %d1,%a0
	move.b 3952(%a0),%d0
	btst #0,%d0
	jeq .L1954
	move.l ls+64,%d0
	or.l ls+68,%d0
	jeq .L1954
	cmp.l ls+72.l,%d4
	jne .L1954
	move.l st+8,%d0
	moveq #20,%d1
	sub.l ls+76,%d0
	cmp.l %d0,%d1
	jcs .L1954
	move.l #1075599820,%a0
	move.l (%a0,%d5.l*4),%d2
	jsr 1075312702
	move.l %d0,-(%sp)
	jsr 1074458688
	move.l %d4,-(%sp)
	move.l %d0,-(%sp)
	jsr 1074442802
	lea (12,%sp),%sp
	move.l %d0,%a2
	move.l 44(%a2),%a4
	tst.l %a4
	jeq .L1954
	move.l (%a4),%a0
	move.l %a4,-(%sp)
	move.l 40(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l 32(%a4),%d0
	tst.l %d0
	jeq .L1957
	mvz.b %d2,%d2
	move.l %d0,%a0
	add.l #4753,%d0
	addq.l #1,%a0
	move.l %d0,-180(%fp)
	sub.l %a4,%a4
	sub.l %a1,%a1
.L1962:
	mvz.b -1(%a0),%d1
	cmp.l #255,%d1
	jeq .L1959
	mvz.b (%a0),%d0
	cmp.l #255,%d0
	jeq .L1959
	addq.l #1,%a1
.L1959:
	cmp.l %d1,%d2
	jne .L1961
	mvz.b (%a0),%d1
	move.l %a4,%d0
	cmp.l %d1,%d4
	seq %d1
	mvs.b %d1,%d1
	neg.l %d1
	or.l %d1,%d0
	move.l %d0,%a4
.L1961:
	lea (66,%a0),%a0
	cmp.l -180(%fp),%a0
	jne .L1962
	tst.l %a4
	jne .L1957
	moveq #69,%d1
	cmp.l %a1,%d1
	jlt .L1963
.L1957:
	move.l %a2,-(%sp)
	moveq #64,%d2
	jsr 1074529464
	addq.l #4,%sp
	move.l %d0,%d4
	cmp.l %d0,%d2
	jge .L1964
	moveq #64,%d4
.L1964:
	clr.l %d2
.L1965:
	cmp.l %d4,%d2
	jlt .L1969
	moveq #4,%d0
	clr.l ls+68
	clr.l ls+64
	addq.l #1,ux+3960
.L1970:
	move.l ux+3944,%a0
	lea (%a0,%a0.l*2),%a1
	move.w %a3,%d1
	addq.l #1,%a0
	move.l %a0,ux+3944
	addq.l #1,ux+3884
	add.l %d6,%a1
	move.b %d1,3920(%a1)
	move.b %d7,3921(%a1)
	move.b %d0,3922(%a1)
	jra .L1947
.L1944:
	addq.l #3,%a0
	move.b (%a0),-3(%a0)
	move.b 1(%a0),-2(%a0)
	move.b 2(%a0),-1(%a0)
	addq.l #1,%d0
	jra .L1943
.L1949:
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-48,%d0
	cmp.l %d0,%d1
	jcs .L1953
	mvz.b cu+1,%d0
	cmp.l %d2,%d0
	jne .L1952
.L1954:
	move.l %d5,-(%sp)
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	jsr 1074918394
	jsr 1075398168
	move.l %d3,-(%sp)
	move.l %a5,-(%sp)
	move.l %d4,-(%sp)
	move.l %d0,-(%sp)
	jsr 1073952092
	lea (28,%sp),%sp
	clr.b %d0
	addq.l #1,ux+20
	jra .L1970
.L1953:
	moveq #10,%d0
	cmp.l %a1,%d0
	jne .L1956
	moveq #45,%d1
	cmp.l %d2,%d1
	jeq .L1955
	moveq #43,%d0
.L2369:
	cmp.l %d2,%d0
	jeq .L1955
	jra .L1954
.L1956:
	moveq #12,%d1
	cmp.l %a1,%d1
	jne .L1954
	moveq #46,%d0
	jra .L2369
.L1969:
	moveq #31,%d0
	cmp.l %d2,%d0
	jlt .L1966
	move.l ls+64,%d1
	lsr.l %d2,%d1
.L1967:
	btst #0,%d1
	jeq .L1968
	mov3q.l #1,-(%sp)
	move.l %d3,-(%sp)
	move.l %d5,-(%sp)
	move.l %d2,-(%sp)
	move.l %a2,-(%sp)
	jsr 1074529568
	lea (20,%sp),%sp
	addq.l #1,ls+100
.L1968:
	addq.l #1,%d2
	jra .L1965
.L1966:
	move.l %d2,%d0
	add.l #-32,%d0
	move.l ls+68,%d1
	lsr.l %d0,%d1
	jra .L1967
.L1963:
	moveq #3,%d0
	addq.l #1,ux+3964
.L1948:
	addq.l #1,ux+24
	jra .L1970
.L1952:
	moveq #1,%d0
	jra .L1948
.L2087:
	moveq #2,%d0
	jra .L1948
.L1973:
	move.l #1075731444,%d7
	cmp.l sv+88.l,%d7
	jeq .L1972
	move.l st+8,%d0
	sub.l cu+16,%d0
	lsr.l #1,%d0
	jeq .L1972
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr cu_tab
	addq.l #8,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L1972
	move.l %d2,-(%sp)
	moveq #8,%d3
	jsr cu_setup
	lea (11,%a2),%a2
	addq.l #4,%sp
.L1976:
	move.l %d3,%a3
	move.l %d2,-(%sp)
	lea (9,%a3),%a3
	move.l %a3,-(%sp)
	jsr 1073770536
	addq.l #8,%sp
	move.l %d0,%d5
	tst.l %d0
	jle .L1974
	moveq #43,%d7
	cmp.l %d2,%d7
	jne .L1975
	moveq #10,%d0
	cmp.l %d3,%d0
	jne .L1975
	mvz.b cu+29,%d0
	moveq #45,%d1
	cmp.l %d0,%d1
	jeq .L1974
	cmp.l %d0,%d7
	jeq .L1974
.L1975:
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
.L1974:
	addq.l #1,%d3
	lea (16,%a2),%a2
	moveq #16,%d5
	cmp.l %d3,%d5
	jne .L1976
	addq.l #1,cu+20
	moveq #50,%d6
	cmp.l %d2,%d6
	jne .L1977
	addq.l #1,%d4
	lea st+8,%a0
	move.b %d4,cu+11
	move.l (%a0),cu+24
	jra .L1977
.L1989:
	addq.l #1,k44+32
.L1991:
	subq.l #2,%d0
	tst.l %d0
	jne .L1990
	clr.b %d7
	move.b %d7,k44+26
	jra .L1990
.L1988:
	mov3q.l #1,%d5
	cmp.l %d0,%d5
	jne .L1992
	addq.l #1,k44+4
	jra .L1990
.L1992:
	addq.l #1,k44+8
	jra .L1991
.L1993:
	tst.b dp+22.l
	jeq .L1994
	mvz.b dp+20,%d0
	cmp.l %d1,%d0
	jne .L1994
	mvz.b dp+21,%d0
	cmp.l %d5,%d0
	jne .L1994
.L1995:
	lea dp,%a4
	sub.l %a3,%a3
	lea dp+32,%a2
	move.l %a4,%a5
.L2007:
	moveq #43,%d0
	cmp.l %d5,%d0
	jeq .L2093
	moveq #127,%d0
	moveq #127,%d1
	and.l -2147457096,%d0
	move.l -180(%fp),%a0
	mulu.w #2531,%d0
	add.l %d0,%a0
	mvz.w %a3,%d0
	add.l #1092966707,%a0
	move.b (%a0,%d0.l*2),%d3
	and.l %d1,%d3
.L2000:
	move.l %d5,-(%sp)
	pea 9(%a3)
	jsr 1073770536
	addq.l #8,%sp
	tst.l %d0
	jgt .L2001
	clr.l -172(%fp)
.L2002:
	mvz.b 24(%a5),%d4
	move.b -172(%fp),%d7
	move.b -171(%fp),%d6
	move.l %d4,%a1
	mvz.b %d3,%d4
	move.b -170(%fp),%d1
	move.b -169(%fp),%d0
	cmp.l %a1,%d4
	jne .L2005
	mvs.b (%a2),%d4
	move.l %d4,%a1
	mvs.b %d7,%d4
	cmp.l %a1,%d4
	jne .L2005
	mvs.b 1(%a2),%d4
	move.l %d4,%a1
	mvs.b %d6,%d4
	cmp.l %a1,%d4
	jne .L2005
	mvs.b 2(%a2),%d4
	move.l %d4,%a1
	mvs.b %d1,%d4
	cmp.l %a1,%d4
	jne .L2005
	mvs.b 3(%a2),%d4
	move.l %d4,%a1
	mvs.b %d0,%d4
	cmp.l %a1,%d4
	jeq .L2006
.L2005:
	move.b %d3,24(%a5)
	move.b %d6,1(%a2)
	moveq #1,%d6
	move.b %d7,(%a2)
	move.b %d1,2(%a2)
	move.b %d0,3(%a2)
	move.b %d6,dp+23
.L2006:
	addq.l #1,%a3
	addq.l #4,%a2
	addq.l #1,%a5
	moveq #8,%d7
	cmp.l %a3,%d7
	jne .L2007
	tst.b dp+23.l
	jeq .L1982
	move.w #18689,%a1
	moveq #3,%d0
	move.b %d2,-133(%fp)
	move.l #-260222380,%a0
	move.l %fp,%d1
	add.l #-140,%d1
	move.l %a0,-140(%fp)
	lea dp+24,%a2
	move.w %a1,-136(%fp)
	move.b %d0,-134(%fp)
	move.l %d1,%a1
	moveq #9,%d0
	addq.l #8,%a1
.L2009:
	move.b (%a2)+,(%a1)
	mov3q.l #1,%a0
.L2008:
	lea 31(%a4,%a0.l),%a3
	mov3q.l #5,%d2
	move.b (%a3),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d2
	jne .L2008
	addq.l #5,%a1
	addq.l #5,%d0
	addq.l #4,%a4
	moveq #49,%d3
	cmp.l %d0,%d3
	jne .L2009
	moveq #-9,%d4
	pea 49.w
	move.l %d1,-(%sp)
	move.b %d4,-92(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1982
	clr.b %d5
	addq.l #1,dp+16
	move.b %d5,dp+23
.L1982:
	tst.l st
	jeq .L1978
.L1979:
	mov3q.l #1,%d6
	cmp.l 1094562388.l,%d6
	jne .L1978
	tst.l st+968
	jeq .L1978
	move.b 1079807565,%d2
	mvs.b %d2,%d0
	lsr.l #7,%d0
	jne .L2095
	addq.l #1,%d2
.L2010:
	move.l pj+160,%d0
	cmp.l pj+156.l,%d0
	jeq .L2014
	move.l pj+156,%d3
	sub.l %d0,%d3
	clr.l -(%sp)
	move.l %d3,%d0
	cmp.l #16383,%d3
	jls .L2012
	mvz.w #16383,%d0
.L2012:
	move.l %d0,-(%sp)
	mov3q.l #6,-(%sp)
	jsr pj_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2044
	moveq #2,%d0
	add.l %d3,pj+160
	move.w %d0,pj+180
.L2014:
	move.l pj,%d1
	cmp.l pj+4.l,%d1
	jne .L2015
	tst.b pj+139.l
	jeq .L2016
	mvz.b pj+138,%d1
	mvz.b %d2,%d0
	cmp.l %d1,%d0
	jeq .L2017
.L2016:
	clr.l %d0
.L2018:
	move.l #1081903571,%a0
	lea pj-1081903431,%a1
.L2019:
	tst.l %d0
	jne .L2021
.L2022:
	move.l st+968,%d6
	cmp.l pj+164.l,%d6
	jeq .L2039
	moveq #2,%d7
	move.w %d7,pj+180
.L2039:
	clr.b %d0
	move.w #19201,%a1
	move.l #-260222380,%a0
	move.l %a0,-140(%fp)
	sub.l %a0,%a0
	move.b %d0,-134(%fp)
	mvz.b %d2,%d0
	lsr.l #7,%d0
	move.w %a1,-136(%fp)
	lea (-140,%fp),%a1
	move.b %d0,-133(%fp)
	moveq #127,%d0
	and.l %d2,%d0
	move.b %d0,-132(%fp)
.L2040:
	move.l #1081903571,%a2
	add.l %a0,%a2
	tst.b (%a2)
	jeq .L2041
	move.b (%a2),%d0
	moveq #127,%d1
	moveq #15,%d3
	and.l %d1,%d0
	move.b %d0,9(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l %a0,%d3
	jne .L2040
.L2041:
	moveq #-9,%d4
	lea (%fp,%a0.l),%a2
	move.b %d4,-131(%a2)
	pea 10(%a0)
	move.l %a1,-(%sp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2044
	moveq #1,%d5
	move.b %d2,pj+138
	lea st+968,%a0
	lea st+8,%a1
	move.l (%a0),pj+164
	move.l (%a1),pj+168
	move.l #1081903571,%a0
	lea pj-1081903431,%a1
	move.b %d5,pj+139
.L2043:
	move.b (%a0),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L2043
	addq.l #1,pj+176
	jra .L2044
.L2089:
	sub.l %a0,%a0
	jra .L1996
.L2090:
	clr.l %d0
	jra .L1997
.L2092:
	clr.l %d0
.L2370:
	clr.b %d6
	jra .L1998
.L2093:
	clr.b %d3
	jra .L2000
.L2001:
	moveq #52,%d4
	muls.l %d4,%d0
	move.l #1075575112,%a0
	move.l (%a0,%d0.l),%d4
	clr.l -172(%fp)
	move.l %d4,%d0
	sub.l %a0,%a0
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L2002
.L2003:
	moveq #125,%d6
	move.b (%a0,%d4.l),%d1
	move.l %d1,%d0
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d6
	jcs .L2002
	lea (-172,%a0),%a1
	mov3q.l #4,%d0
	move.b %d1,(%a1,%fp.l)
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L2003
	jra .L2002
.L2095:
	clr.b %d2
	jra .L2010
.L2015:
	moveq #31,%d0
	and.l pj+4,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #pj+8,%a0
	mvz.b 2(%a0),%d0
	move.l %d0,-(%sp)
	mvz.b 1(%a0),%d0
	move.l %d0,-(%sp)
	mvz.b (%a0),%d0
	move.l %d0,-(%sp)
	jsr pj_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2044
	addq.l #1,pj+4
	addq.l #1,pj+172
	jra .L2014
.L2017:
	move.l st+968,%d3
	cmp.l pj+164.l,%d3
	jne .L2016
	move.l st+8,%d0
	moveq #99,%d4
	sub.l pj+168,%d0
	cmp.l %d0,%d4
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L2018
.L2021:
	move.b (%a0),%d3
	move.b (%a0,%a1.l),%d1
	addq.l #1,%a0
	move.l %d3,%d0
	eor.l %d1,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	cmp.l #1081903587,%a0
	jne .L2019
	mvz.b %d3,%d3
	mvz.b %d1,%d1
	cmp.l %d3,%d1
	jne .L2022
	tst.b pj+181.l
	jeq .L2044
	move.l 1100949640,%d0
	mov3q.l #3,%d1
	and.l %d0,%d1
	tst.l %d1
	jne .L2023
	move.l %d0,%d1
	add.l #-1073741824,%d1
	cmp.l #129892351,%d1
	jhi .L2023
	move.l %d0,%a0
	add.l #1073744908,%d1
	lea (12,%a0),%a0
	move.l %a0,%a1
.L2026:
	mvz.b (%a1),%d0
	lsr.l #1,%d0
	jeq .L2024
.L2023:
	mvz.w #16383,%d0
	clr.l %d3
.L2025:
	clr.l -(%sp)
	move.l %d0,-(%sp)
	pea 9.w
	jsr pj_send
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L2044
	addq.l #1,pj+184
	tst.l %d3
	jeq .L2030
	move.b pj+181,%d0
	mvz.b %d0,%d1
	lsr.l #1,%d1
	jeq .L2030
	clr.b %d7
	subq.l #1,%d0
	move.b %d0,pj+181
	move.b %d7,pj+180
.L2044:
	tst.l st
	jeq .L2048
	mov3q.l #1,%d3
	cmp.l 1094562388.l,%d3
	jne .L2049
	tst.l st+968
	jeq .L2049
	move.l st+44,%d1
	move.l txsx_over,%d0
	cmp.l kd_drop.l,%d1
	jne .L2050
	cmp.l kd_over.l,%d0
	jeq .L2051
.L2050:
	move.l st+8,%a0
	moveq #19,%d4
	sub.l kd_t,%a0
	cmp.l %a0,%d4
	jcc .L2051
	cmp.l #16383,%d1
	jls .L2052
	mvz.w #16383,%d1
.L2052:
	cmp.l #16383,%d0
	jls .L2053
	mvz.w #16383,%d0
.L2053:
	move.l %d1,%d2
	moveq #127,%d7
	and.l %d7,%d1
	move.w #19713,%d6
	lsr.l #7,%d2
	pea 11.w
	move.l #-260222380,%d5
	pea -140(%fp)
	move.l %d5,-140(%fp)
	move.b %d2,-134(%fp)
	move.b %d1,-133(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	and.l %d7,%d0
	move.w %d6,-136(%fp)
	move.b %d1,-132(%fp)
	move.b %d0,-131(%fp)
	moveq #-9,%d0
	move.b %d0,-130(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2051
	lea st+44,%a0
	lea txsx_over,%a1
	lea st+8,%a2
	move.l (%a0),kd_drop
	move.l (%a1),kd_over
	move.l (%a2),kd_t
.L2051:
	tst.l st
	jeq .L2048
.L2049:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L2054
	tst.l st+968
	jeq .L2054
	jsr 1075312702
	move.l %d0,%d2
	add.l #352,%d2
	move.l %d2,-(%sp)
	move.l %d0,%a3
	jsr 1074425250
	addq.l #4,%sp
	tst.l qp+100
	jeq .L2055
	cmp.l #4095,%d0
	jle .L2056
	mvz.w #4095,%d0
.L2057:
	lea qp,%a2
	move.l %d0,(%a2)
	mov3q.l #1,qp+4
	move.l 1123623180,-(%sp)
	jsr qp_word
	addq.l #4,%sp
	cmp.l qp+28.l,%d0
	jne .L2058
	move.l qp+36,%d1
	cmp.l qp+8.l,%d1
	jeq .L2059
.L2058:
	moveq #1,%d3
	move.b %d3,hook_gate+2
.L2059:
	move.l 352(%a3),%a0
	move.l %d2,-(%sp)
	move.l 52(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	tst.l %d0
	jeq .L2060
	move.l %d0,%a0
	moveq #11,%d0
	mvz.b 2430(%a0),%d2
	cmp.l %d2,%d0
	jcc .L2061
.L2060:
	clr.l %d2
.L2062:
	move.w #11521,%d3
	move.l #-260222380,%d1
	move.l %d1,-140(%fp)
	move.w %d3,-136(%fp)
	cmp.l qp+44.l,%d2
	jne .L2063
	tst.l qp+48
	jeq .L2064
.L2063:
	moveq #15,%d4
	moveq #-9,%d5
	pea 9.w
	pea -140(%fp)
	move.b %d2,-133(%fp)
	move.b %d4,-134(%fp)
	move.b %d5,-132(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2055
	move.l %d2,qp+44
	clr.l qp+48
	addq.l #1,qp+52
.L2064:
	move.l %fp,%d2
	add.l #-140,%d2
	jra .L2065
.L2024:
	lea (24,%a1),%a1
	cmp.l %d1,%a1
	jne .L2026
	move.b pj+180,%d0
	move.l %a0,%d3
	tst.b %d0
	jge .L2027
	clr.l %d0
.L2028:
	tst.b (%a0)
	sne %d2
	lea (24,%a0),%a0
	mvs.b %d2,%d2
	sub.l %d2,%d0
	cmp.l %d1,%a0
	jne .L2028
	jra .L2025
.L2030:
	clr.b %d0
	move.b %d0,pj+181
	jra .L2044
.L2027:
	move.l #-260222380,%d1
	addq.l #1,%d0
	move.l %d1,-140(%fp)
	moveq #127,%d4
	mvz.b %d0,%d1
	moveq #8,%d3
	and.l %d4,%d0
	asr.l #7,%d1
	move.w #19201,%d2
	move.b %d1,-133(%fp)
	clr.l %d1
	move.b %d3,-134(%fp)
	move.b %d0,-132(%fp)
	move.b %d3,-131(%fp)
	move.w %d2,-136(%fp)
	move.l %fp,%d2
	add.l #-140,%d2
	move.l %d2,%a2
	lea (10,%a2),%a2
.L2038:
	mvz.b pj+180,%d0
	sub.l %a3,%a3
	add.l %d1,%d0
	muls.w #24,%d0
	lea (%a0,%d0.l),%a1
	tst.b (%a1)
	sne %d0
	neg.l %d0
	move.b %d0,(%a2)
.L2032:
	move.b (%a1),%d0
	jeq .L2031
	move.b 8(%a1,%a3.l),%d0
	moveq #127,%d5
	and.l %d5,%d0
.L2031:
	addq.l #1,%a3
	move.b %d0,(%a2,%a3.l)
	moveq #15,%d6
	cmp.l %a3,%d6
	jne .L2032
	sub.l %a1,%a1
.L2033:
	move.l %a1,%a3
	addq.l #1,%a1
	tst.b (%a2,%a1.l)
	jne .L2035
.L2036:
	moveq #15,%d3
	cmp.l %a3,%d3
	jeq .L2034
	clr.b %d0
	addq.l #1,%a3
	move.b %d0,(%a2,%a3.l)
	jra .L2036
.L2035:
	moveq #15,%d7
	cmp.l %a1,%d7
	jne .L2033
.L2034:
	addq.l #1,%d1
	lea (16,%a2),%a2
	moveq #8,%d4
	cmp.l %d1,%d4
	jne .L2038
	moveq #-9,%d5
	pea 139.w
	move.l %d2,-(%sp)
	move.b %d5,-2(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2044
	move.b pj+180,%d0
	addq.l #8,%d0
	move.b %d0,pj+180
	jra .L2044
.L1978:
	lea pj,%a0
	move.l (%a0),%d0
.L2045:
	cmp.l pj+4.l,%d0
	jeq .L2044
	moveq #31,%d1
	moveq #10,%d2
	and.l pj+4,%d1
	mvz.b 8(%a0,%d1.l*4),%d1
	cmp.l %d1,%d2
	jeq .L2046
	addq.l #1,pj+156
.L2046:
	addq.l #1,pj+4
	jra .L2045
.L2056:
	tst.l %d0
	jge .L2057
	clr.l %d0
	jra .L2057
.L2061:
	addq.l #1,%d2
	jra .L2062
.L2066:
	mov3q.l #3,%d7
	and.l %d7,%d0
	moveq #16,%d6
	lea 64(%a2,%d0.l*2),%a0
	lea 65(%a2,%d0.l*2),%a1
	moveq #-9,%d0
	move.b %d6,-134(%fp)
	move.b (%a0),-133(%fp)
	move.b (%a1),-132(%fp)
	pea 10.w
	move.l %d2,-(%sp)
	move.b %d0,-131(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2055
	addq.l #1,qp+60
.L2065:
	move.l qp+60,%d0
	cmp.l qp+56.l,%d0
	jne .L2066
	move.l qp+92,%d1
	cmp.l qp+96.l,%d1
	jeq .L2055
	move.l qp+92,%d2
	moveq #16,%d3
	move.w #503,%d4
	move.l qp+88,%d0
	pea 10.w
	pea -140(%fp)
	move.b %d0,-133(%fp)
	move.b %d3,-134(%fp)
	move.w %d4,-132(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2055
	move.l %d2,qp+96
.L2055:
	tst.l st
	jeq .L2048
.L2054:
	mov3q.l #1,%d5
	cmp.l 1094562388.l,%d5
	jne .L2048
	tst.l st+968
	jeq .L2048
	move.l pmo+64,%d2
	tst.l qp+100
	jeq .L2048
	move.w #11521,%d7
	move.l #-260222380,%d6
	move.l %d6,-140(%fp)
	move.w %d7,-136(%fp)
	cmp.l pmo+124.l,%d2
	jeq .L2068
	move.l pmo+11636,%d1
	cmp.l %d2,%d1
	jeq .L2069
	cmp.l pmo+11640.l,%d2
	jeq .L2069
	move.l %d2,pmo+11640
.L2068:
	move.l pmo+16,%d2
	cmp.l pmo+128.l,%d2
	jeq .L2048
	move.l st+8,%d0
	moveq #19,%d1
	sub.l pmo+132,%d0
	cmp.l %d0,%d1
	jcc .L2048
	move.w #759,%a1
	moveq #16,%d3
	lea pmo+123,%a0
	move.b (%a0),-133(%fp)
	pea 10.w
	pea -140(%fp)
	move.w %a1,-132(%fp)
	move.b %d3,-134(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2048
	lea st+8,%a2
	move.l %d2,pmo+128
	move.l (%a2),pmo+132
.L2048:
	move.l -66650100,%d0
	addq.l #1,st+336
	sub.l -176(%fp),%d0
	add.l %d0,st+328
	cmp.l st+332.l,%d0
	jls .L1781
	move.l %d0,st+332
.L1781:
	movem.l -228(%fp),#15612
	unlk %fp
	rts
.L2069:
	moveq #17,%d0
	moveq #127,%d3
	move.b %d0,-134(%fp)
	move.l pmo,%d0
	cmp.l %d0,%d3
	jcc .L2070
	moveq #127,%d0
.L2070:
	move.b %d0,-133(%fp)
	move.l pmo+4,%d0
	cmp.l #16383,%d0
	jls .L2071
	mvz.w #16383,%d0
.L2071:
	move.l %d0,%d3
	moveq #127,%d4
	and.l %d4,%d0
	lsr.l #7,%d3
	move.b %d3,-132(%fp)
	move.b %d0,-131(%fp)
	move.l pmo+8,%d0
	cmp.l #16383,%d0
	jls .L2072
	mvz.w #16383,%d0
.L2072:
	move.l %d0,%d3
	moveq #127,%d5
	and.l %d5,%d0
	lsr.l #7,%d3
	move.b %d3,-130(%fp)
	move.b %d0,-129(%fp)
	move.l pmo+12,%d0
	cmp.l %d0,%d5
	jcc .L2073
	moveq #127,%d0
.L2073:
	move.b %d0,-128(%fp)
	tst.l pmo+52
	jeq .L2096
	move.l 1100784300,%d3
	sub.l pmo+108,%d3
	cmp.l #1499,%d3
	sls %d3
	neg.l %d3
.L2074:
	move.l 1100784300,%d0
	sub.l pmo+112,%d0
	lsr.l #1,%d0
	jeq .L2097
	cmp.l %d2,%d1
	seq %d1
	neg.l %d1
	add.l %d1,%d1
.L2075:
	tst.b hook_gate+6.l
	sne %d0
	moveq #127,%d7
	neg.l %d0
	lsl.l #2,%d0
	or.l %d3,%d0
	or.l %d1,%d0
	move.b %d0,-127(%fp)
	move.l pmo+10096,%d0
	cmp.l %d0,%d7
	jcc .L2076
	moveq #127,%d0
.L2076:
	move.b %d0,-126(%fp)
	moveq #-9,%d0
	pea 16.w
	pea -140(%fp)
	move.b %d0,-125(%fp)
	jsr send
	addq.l #8,%sp
	tst.l %d0
	jeq .L2048
	move.l %d2,pmo+124
	jra .L2068
.L2096:
	clr.b %d3
	jra .L2074
.L2097:
	moveq #2,%d1
	jra .L2075
.L1821:
	tst.b %d0
	jeq .L1825
.L2080:
	tst.b sv+8.l
	jeq .L1824
	move.l (%a0),%d0
	move.l ls,%d7
	eor.l %d7,%d0
	and.l #16776960,%d0
	or.l st+4,%d0
	jeq .L1820
.L1824:
	tst.l %d1
	jne .L1823
.L1825:
	mov3q.l #5,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L1820:
	move.l ls_in_gen,%d3
	cmp.l ls+52.l,%d3
	jeq .L1826
	move.l ls_in_v,%d0
	lea ls_in_gen,%a1
	move.l ls+40,%a0
	move.l (%a1),ls+52
	tst.b ls.l
	jeq .L1826
	move.l %d0,%d1
	lsr.l #8,%d1
	mvz.b ls+1,%d2
	cmp.l %d1,%d2
	jne .L1826
	mov3q.l #1,%d1
	and.l %d1,%d0
	tst.l %a0
	jeq .L1827
	tst.l %d0
	jne .L1827
	clr.l st+124
.L1827:
	move.l %d0,ls+40
	mov3q.l #1,ls+44
.L1826:
	tst.l ls+40
	jeq .L1828
	tst.l ls+44
	jne .L1828
	move.l st+8,%d0
	moveq #20,%d2
	sub.l ls+48,%d0
	cmp.l %d0,%d2
	jcc .L1828
	clr.l ls+40
	addq.l #1,ls+60
	clr.l st+124
.L1828:
	move.l u46+8,%d0
	tst.l %d0
	jeq .L1829
	tst.b ls.l
	jne .L1830
	tst.l st+4
	jne .L1830
	move.l st+8,%d1
	moveq #20,%d3
	sub.l %d0,%d1
	cmp.l %d1,%d3
	jcs .L1830
	mvz.b 1093765506,%d0
	moveq #11,%d4
	cmp.l %d0,%d4
	jcs .L1830
	move.l -2147457096,%d0
	moveq #127,%d5
	mvz.b 1093765506,%d1
	and.l %d5,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d1
	move.l u46+12,%d0
	cmp.l %d1,%d0
	jne .L1830
	tst.l ms
	jeq .L1831
	tst.l ms+16
	jeq .L1831
.L1830:
	clr.l u46+8
.L1829:
	move.l pm,%d2
	tst.l %d2
	jeq .L1832
	clr.l pm
	add.l #31,%d2
	tst.b ls.l
	jeq .L1833
	mov3q.l #4,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L1833:
	clr.l st+1038
	tst.l st+4
	jeq .L1834
	moveq #1,%d7
	mvz.w #256,%d6
	moveq #1,%d0
	move.b %d2,st+993
	addq.l #1,pm+16
	move.l %d6,st+296
	move.b %d7,st+161
	move.w %d0,st+162
.L1835:
	tst.l st+1058
	jne .L1837
	tst.l sv+96
	jne .L1838
	move.l sv+88,-(%sp)
	jsr overlay
	addq.l #4,%sp
	tst.l %d0
	jeq .L1836
	lea st+8,%a0
	mov3q.l #1,st+1058
	mov3q.l #1,st+1062
	move.l (%a0),st+1066
	addq.l #1,st+1070
	addq.l #1,st+1090
.L1837:
	tst.l st+4
	jne .L1839
	clr.l st+1058
.L1840:
	tst.l st+972
	jne .L1844
	tst.b sv+8.l
	jne .L1844
.L1845:
	move.l st+1082,%d0
	tst.l %d0
	jeq .L1847
	sub.l st+8,%d0
	tst.l %d0
	jgt .L1848
	clr.l st+1082
.L1848:
	moveq #1,%d4
	move.b %d4,32(%a2)
.L1847:
	jsr sq_tick
	move.l st+4,%d0
	move.l led_gen,%d1
	or.l sq+408,%d0
	jeq .L1849
	tst.l sq+468
	jne .L1850
	lea led_gen,%a0
	move.l (%a0),st+1002
	lea pg_gen,%a1
	move.l #2139062143,%a3
	clr.l st+1006
	mov3q.l #1,sq+476
	move.l (%a1),sq+472
	move.l %a3,sq+480
.L1850:
	mov3q.l #1,sq+468
	cmp.l st+1002.l,%d1
	jeq .L1852
	btst #0,%d1
	jne .L1852
	move.b led_req_mode,%d2
	clr.l %d0
	lea led_req,%a0
.L1853:
	lea (%a0,%d0.l),%a3
	moveq #16,%d3
	lea (-140,%fp),%a1
	move.b (%a3),(%a1,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d3
	jne .L1853
	cmp.l led_gen.l,%d1
	jne .L1852
	mvz.b %d2,%d2
	move.l %d1,st+1002
	clr.l %d0
	lea st+1022,%a0
	move.l %d2,st+1006
.L1855:
	lea (-140,%fp),%a1
	moveq #16,%d1
	lea (%a1,%d0.l),%a3
	move.b (%a3),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1855
	moveq #1,%d2
	move.b %d2,led_owed
.L1852:
	mov3q.l #1,%d3
	cmp.l st+1006.l,%d3
	jne .L1851
	clr.l led_again
	tst.b ov_on.l
	jeq .L1860
	tst.b led_owed.l
	jeq .L1858
.L1860:
	move.l #1100088672,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jeq .L2366
	clr.l %d0
	lea st+1022,%a3
	lea ov_col,%a0
.L1861:
	lea (%a3,%d0.l),%a1
	moveq #16,%d1
	move.b (%a1),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d1
	jne .L1861
	moveq #1,%d2
	move.l %fp,%d3
	add.l #-140,%d3
	lea led_send4,%a4
	move.b %d2,ov_on
	clr.l %d2
.L1862:
	move.b (%a3,%d2.l),%d0
	move.l %d3,-(%sp)
	moveq #16,%d4
	move.l %d2,-(%sp)
	addq.l #1,%d2
	move.b %d0,-137(%fp)
	move.b %d0,-138(%fp)
	move.b %d0,-139(%fp)
	move.b %d0,-140(%fp)
	jsr (%a4)
	addq.l #8,%sp
	cmp.l %d2,%d4
	jne .L1862
	clr.b %d5
	move.l #1100088672,-(%sp)
	jsr 1073746414
	addq.l #1,st+1010
	move.b %d5,led_owed
	jra .L2367
.L1822:
	tst.b %d0
	jne .L2080
	jra .L1823
	.size	rui_tick, .-rui_tick
	.text
.LC7:
	.string	"%s"
	.text
	.align	2
	.globl	rui_draw
	.type	rui_draw, @function
rui_draw:
	lea (-248,%sp),%sp
	move.l -66650100,%d1
	move.l 252(%sp),%a0
	move.l st+1082,%d0
	movem.l #31996,(%sp)
	move.l 16(%a0),%a6
	move.l %d1,60(%sp)
	tst.l %d0
	jeq .L2372
	sub.l st+8,%d0
	tst.l %d0
	jgt .L2373
.L2372:
	clr.l 44(%sp)
.L2374:
	move.l 252(%sp),%a1
	move.l 16(%a1),%a1
	move.l %a1,52(%sp)
	tst.l st+4
	jne .L2376
	tst.l st+972
	jne .L2377
	tst.b sv+8.l
	jne .L2377
	tst.l 44(%sp)
	jeq .L2379
	jra .L2413
.L2373:
	move.l %a6,%d0
	add.l #566,%d0
	lea (6,%a6),%a0
	lea (108,%sp),%a1
.L2375:
	move.b 1(%a0),(%a1)
	addq.l #8,%a0
	move.b -8(%a0),1(%a1)
	addq.l #2,%a1
	cmp.l %a0,%d0
	jne .L2375
	mov3q.l #1,44(%sp)
	jra .L2374
.L2376:
	tst.l st+1058
	jne .L2379
	move.l commits,%d2
	cmp.l st+24.l,%d2
	jne .L2381
	move.l 52(%sp),%a0
	move.l %a0,%d0
	add.l #1024,%d0
.L2382:
	clr.l (%a0)+
	cmp.l %a0,%d0
	jne .L2382
	move.l %d2,st+20
.L2383:
	tst.l 44(%sp)
	jeq .L2379
	tst.l st+4
	jne .L2407
	tst.l st+972
	jne .L2408
.L2413:
	tst.b sv+8.l
	jne .L2408
.L2379:
	tst.l ms+188
	jeq .L2410
	move.l st+4,%d0
	or.l st+972,%d0
	jne .L2410
	move.l #1098791068,-(%sp)
	jsr 1074207612
	addq.l #4,%sp
	lea (6,%a6),%a0
	move.l %d0,%a1
	mvz.w 6(%a1),%d1
	lea (566,%a6),%a6
.L2411:
	move.b (%a0),%d0
	mov3q.l #1,%d2
	st %d6
	addq.l #8,%a0
	or.l %d2,%d0
	move.b %d6,-7(%a0)
	move.b %d0,-8(%a0)
	cmp.l %a6,%a0
	jne .L2411
	pea ms+192
	moveq #62,%d3
	pea .LC7
	pea ms+192
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	sub.l %d1,%d3
	move.l %d3,-(%sp)
	mov3q.l #2,-(%sp)
	move.l %a1,-(%sp)
	move.l 284(%sp),-(%sp)
	jsr 1074205920
	lea (36,%sp),%sp
	addq.l #1,st+352
.L2410:
	move.l -66650100,%d0
	addq.l #1,st+336
	sub.l 60(%sp),%d0
	add.l %d0,st+328
	cmp.l st+332.l,%d0
	jls .L2371
	move.l %d0,st+332
.L2371:
	movem.l (%sp),#31996
	lea (248,%sp),%sp
	rts
.L2377:
	move.l commits,%d2
.L2381:
	cmp.l st+340.l,%d2
	jne .L2384
	tst.l st+344
	jeq .L2385
.L2384:
	move.l -66650100,%a4
	move.l sh_seq,%d4
	lea copy32,%a2
	move.l %a4,64(%sp)
	btst #0,%d4
	jne .L2386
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
	jne .L2386
	pea 256.w
	pea comp_in
	pea comp
	jsr (%a2)
	lea (12,%sp),%sp
	tst.l st+872
	jne .L2387
	clr.l -(%sp)
	pea comp
	pea 64.w
	pea 128.w
	pea st+872
	jsr 1074198978
	lea (20,%sp),%sp
.L2387:
	lea txt_tl,%a2
	clr.l %d5
.L2400:
	tst.b 4(%a2)
	jeq .L2388
	move.l %a2,%d4
	clr.l %d7
	addq.l #8,%d4
	lea st+408,%a5
	lea st+552,%a0
.L2399:
	tst.l (%a5)+
	jeq .L2390
	mvz.b (%a0),%d0
	cmp.l %d0,%d5
	jne .L2390
	lea st+472,%a1
	mvz.b 5(%a0),%d1
	mvz.b (%a1,%d7.l),%d4
	lea (6,%a0),%a3
	sub.l %a1,%a1
.L2392:
	cmp.l %d1,%a1
	jlt .L2393
	move.b 4(%a0),%d0
	lea 72(%sp,%d1.l),%a3
	btst #1,%d0
	jeq .L2414
	move.l %d4,%d0
	add.l #-64,%d0
	move.l %d0,56(%sp)
	tst.l %d0
	jle .L2395
	move.b #43,(%a3)
	addq.l #1,%d1
	lea 72(%sp,%d1.l),%a3
.L2415:
	sub.l %a1,%a1
	jra .L2394
.L2393:
	lea (%a3,%a1.l),%a4
	move.b (%a4),72(%sp,%a1.l)
	addq.l #1,%a1
	jra .L2392
.L2395:
	tst.l 56(%sp)
	jeq .L2415
	move.b #45,(%a3)
	moveq #64,%d3
	mov3q.l #1,%a1
	sub.l %d4,%d3
	move.l %d3,56(%sp)
.L2394:
	lea (68,%sp),%a4
	clr.l %d4
.L2397:
	move.l 56(%sp),%d6
	moveq #10,%d0
	addq.l #1,%d4
	rems.l %d0,%d3:%d6
	divs.l %d0,%d6
	add.l #48,%d3
	move.b %d3,(%a4)
	move.l %d6,56(%sp)
	tst.l %d6
	jeq .L2396
	addq.l #1,%a4
	mov3q.l #4,%d6
	cmp.l %d4,%d6
	jne .L2397
.L2396:
	add.l %a1,%a3
	move.l %d4,%d0
.L2398:
	subq.l #1,%d0
	move.b 68(%sp,%d0.l),(%a3)+
	tst.l %d0
	jne .L2398
	mvz.w #248,%d0
	add.l %sp,%d0
	add.l %d1,%d0
	add.l %d4,%d0
	add.l %d0,%a1
	clr.b %d0
	move.l %sp,%d4
	add.l #72,%d4
	move.b %d0,-176(%a1)
.L2390:
	addq.l #1,%d7
	lea (20,%a0),%a0
	moveq #16,%d1
	cmp.l %d7,%d1
	jne .L2399
	mvz.b 2(%a2),%d0
	lsl.l #3,%d0
	add.l #1098790940,%d0
	move.l %d0,-(%sp)
	jsr 1074207612
	addq.l #4,%sp
	move.l %d0,%a0
	moveq #64,%d0
	mvz.w 6(%a0),%d1
	sub.l %d1,%d0
	mvz.b 1(%a2),%d1
	sub.l %d1,%d0
	mvz.w 4(%a0),%d1
	cmp.l %d0,%d1
	jgt .L2388
	move.b 3(%a2),%d1
	move.l %d4,-(%sp)
	pea .LC7
	move.l %d4,-(%sp)
	mov3q.l #1,%d3
	mov3q.l #3,%d6
	move.l %d1,%d4
	lsr.l #2,%d4
	and.l %d1,%d6
	and.l %d4,%d3
	move.l %d3,-(%sp)
	move.l %d6,-(%sp)
	move.l %d0,-(%sp)
	mvz.b (%a2),%d0
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	pea st+872
	jsr 1074205920
	lea (36,%sp),%sp
	addq.l #1,st+352
.L2388:
	addq.l #1,%d5
	lea (44,%a2),%a2
	moveq #64,%d0
	cmp.l %d5,%d0
	jne .L2400
	move.l -66650100,%d0
	move.l %d2,st+340
	addq.l #1,st+348
	sub.l 64(%sp),%d0
	add.l %d0,st+356
	cmp.l st+360.l,%d0
	jls .L2401
	move.l %d0,st+360
.L2401:
	clr.l st+344
.L2385:
	pea 256.w
	pea comp
	move.l 60(%sp),-(%sp)
	jsr copy32
	lea (12,%sp),%sp
	cmp.l st+20.l,%d2
	jeq .L2402
	move.l -66650100,%d0
	addq.l #1,st+308
	sub.l t_commit,%d0
	add.l %d0,st+304
	cmp.l st+312.l,%d0
	jls .L2402
	move.l %d0,st+312
.L2402:
	move.l st+388,%d1
	tst.l %d1
	jeq .L2403
	cmp.l st+392.l,%d2
	jeq .L2403
	move.l -66650100,%d0
	sub.l %d1,%d0
	add.l %d0,st+396
	addq.l #1,st+400
	cmp.l st+404.l,%d0
	jls .L2404
	move.l %d0,st+404
.L2404:
	clr.l st+388
.L2403:
	move.l st+368,%d1
	tst.l %d1
	jeq .L2405
	move.l -66650100,%d0
	sub.l %d1,%d0
	add.l %d0,st+372
	addq.l #1,st+376
	cmp.l st+380.l,%d0
	jls .L2406
	move.l %d0,st+380
.L2406:
	clr.l st+368
.L2405:
	move.l %d2,st+20
	move.l -66650100,%d0
	move.l %d0,st+56
	sub.l t_commit,%d0
	addq.l #1,st+28
	move.l %d0,st+60
	jra .L2383
.L2414:
	move.l %d4,56(%sp)
	jra .L2415
.L2386:
	pea 256.w
	pea comp
	move.l 60(%sp),-(%sp)
	addq.l #1,st+32
	jsr (%a2)
	lea (12,%sp),%sp
	jra .L2383
.L2407:
	tst.l st+1058
	jne .L2379
.L2408:
	move.l %a6,%d2
	add.l #566,%d2
	lea (108,%sp),%a1
	lea (6,%a6),%a0
.L2409:
	move.b (%a0),%d0
	move.b (%a1),1(%a0)
	moveq #-2,%d1
	mov3q.l #1,%d3
	addq.l #2,%a1
	addq.l #8,%a0
	and.l %d1,%d0
	move.b -1(%a1),%d1
	and.l %d3,%d1
	or.l %d1,%d0
	move.b %d0,-8(%a0)
	cmp.l %d2,%a0
	jne .L2409
	jra .L2379
	.size	rui_draw, .-rui_draw
	.align	2
	.globl	rui_key
	.type	rui_key, @function
rui_key:
	lea (-96,%sp),%sp
	movem.l #31996,(%sp)
	move.l 104(%sp),%a4
	move.l -66650100,%d1
	move.l 100(%sp),%a3
	move.l 12(%a4),%d4
	move.l %d4,%d2
	mvz.b %d2,%d2
	move.l %d1,60(%sp)
	mov3q.l #1,%d1
	and.l 16(%a4),%d1
	cmp.l #178,%d2
	jne .L2440
	cmp.l ed+88.l,%d1
	jeq .L2440
	move.l %d1,ed+88
	mov3q.l #1,ed+92
.L2440:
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
	jne .L2441
	move.l ms+16,%a0
	tst.l %a0
	jeq .L2442
	move.l %a0,%d0
	add.l #13,%d0
	cmp.l %d2,%d0
	jne .L2442
	pea 127.w
	pea -1(%a0)
	clr.l -(%sp)
	jsr ms_ev
	jsr ms_acc_drop
	clr.l ms+16
	clr.l ms+60
	lea (12,%sp),%sp
.L2442:
	move.l ms+20,%d0
	tst.l %d0
	jeq .L2443
	add.l #13,%d0
	cmp.l %d2,%d0
	jne .L2443
	clr.l ms+20
.L2443:
	cmp.l #132,%d2
	jne .L2444
	tst.l ms+4
	jeq .L2445
	clr.l ms+4
	tst.l ms+8
	jeq .L2445
	mov3q.l #1,-(%sp)
	move.l %a4,-(%sp)
	move.l %a3,-(%sp)
	clr.l ms+8
	addq.l #1,ms+220
	jsr (ms_stock_key.constprop.0)
	lea (12,%sp),%sp
.L2450:
	clr.l %d7
.L2446:
	move.l -66650100,%d0
	addq.l #1,st+336
	sub.l 60(%sp),%d0
	add.l %d0,st+328
	cmp.l st+332.l,%d0
	jls .L2439
	move.l %d0,st+332
.L2439:
	move.l %d7,%d0
	movem.l (%sp),#31996
	lea (96,%sp),%sp
	rts
.L2444:
	moveq #66,%d5
	cmp.l %d2,%d5
	jne .L2447
	tst.b k44+20.l
	jeq .L2448
	clr.b %d7
	move.b %d7,k44+20
	tst.b k44+22.l
	jeq .L2448
	moveq #2,%d0
	move.w %d0,k44+22
.L2448:
	clr.l u46
	tst.b u46+48.l
	jeq .L2445
	clr.b %d1
	move.b %d1,u46+48
.L2453:
	mov3q.l #1,%d7
	jra .L2446
.L2447:
	cmp.l #134,%d2
	jne .L2449
	clr.l tk
	tst.l tk+8
	jeq .L2445
	move.l st+248,%d0
	clr.l tk+8
	btst #6,%d0
	jeq .L2450
	moveq #-65,%d4
	and.l %d0,%d4
	move.l %d4,st+248
	tst.l st+4
	jeq .L2450
.L2810:
	clr.l -(%sp)
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
.L2798:
	addq.l #8,%sp
	jra .L2450
.L2449:
	move.l %d2,%d0
	add.l #-68,%d0
	lsr.l #1,%d0
	jne .L2445
	moveq #31,%d1
	mov3q.l #1,%d0
	and.l %d4,%d1
	lsl.l %d1,%d0
	and.l st+208,%d0
	tst.l %d0
	jeq .L2451
	move.l st+200,%d3
	move.l %d3,%d5
	move.l st+220,%d1
	move.l %d1,%d0
	and.l #2097152,%d0
	and.l #786432,%d5
	or.l %d5,%d0
	jeq .L2452
	addq.l #1,nk+16
.L2452:
	and.l #-786433,%d3
	bclr #21,%d1
	move.l %d3,st+200
	move.l %d1,st+220
.L2451:
	moveq #69,%d7
	cmp.l %d2,%d7
	jne .L2445
	tst.l nk
	jeq .L2445
	moveq #-33,%d0
	and.l %d0,st+240
	clr.l nk
	tst.l st+4
	jeq .L2453
	mov3q.l #1,-(%sp)
	pea 69.w
	lea queue_key,%a2
	jsr (%a2)
	clr.l -(%sp)
	pea 69.w
	jsr (%a2)
	jsr flush
.L2800:
	lea (16,%sp),%sp
	jra .L2453
.L2445:
	moveq #31,%d7
	mov3q.l #1,%d0
	and.l %d7,%d4
	move.l %d2,%d1
	lsr.l #5,%d1
	move.l %d1,%a0
	lea (66,%a0),%a0
	lsl.l %d4,%d0
	move.l (%a2,%a0.l*4),%d5
	move.l %d5,%d4
	and.l %d0,%d4
	tst.l %d4
	jeq .L2454
	not.l %d0
	and.l %d5,%d0
	move.l %d0,(%a2,%a0.l*4)
	jra .L2453
.L2454:
	move.l %d2,%d4
	mov3q.l #5,%d5
	add.l #-64,%d4
	cmp.l %d4,%d5
	jcs .L2455
	move.l ls+32,%d5
	btst %d4,%d5
	jeq .L2455
	mov3q.l #1,%d0
	lsl.l %d4,%d0
	move.l ls+36,%d1
	not.l %d0
	and.l %d0,%d5
	move.l %d5,ls+32
	btst %d4,%d1
	jeq .L2453
	and.l %d1,%d0
	move.l %d0,ls+36
.L2811:
	clr.l -(%sp)
.L2801:
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
	jra .L2799
.L2455:
	move.l %d1,%a1
	move.l %d0,%d4
	lea (121,%a1),%a1
	lea sq,%a0
	move.l (%a0,%a1.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L2456
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a0,%a1.l*4)
	jra .L2811
.L2456:
	move.l %d1,%a0
	move.l %d0,%d4
	lea (50,%a0),%a0
	move.l (%a2,%a0.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L2457
	not.l %d0
	and.l %d3,%d0
	move.l %d2,%d1
	mov3q.l #7,%d7
	add.l #-112,%d1
	move.l %d0,(%a2,%a0.l*4)
	cmp.l %d1,%d7
	jcs .L2450
	tst.l st
	jeq .L2450
	move.l ux,%d3
	btst %d1,%d3
	jeq .L2450
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	not.l %d0
	and.l %d3,%d0
	move.l %d0,ux
	jra .L2810
.L2457:
	move.l %d1,%a0
	move.l %d0,%d4
	lea (226,%a0),%a0
	move.l (%a2,%a0.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L2458
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a2,%a0.l*4)
	move.l st+4,%d0
	or.l sq+408,%d0
	jeq .L2450
	jra .L2810
.L2458:
	add.l #58,%d1
	move.l %d0,%d4
	move.l (%a2,%d1.l*4),%d3
	and.l %d3,%d4
	tst.l %d4
	jeq .L2450
	not.l %d0
	and.l %d3,%d0
	move.l %d0,(%a2,%d1.l*4)
	tst.l st+4
	jeq .L2453
	clr.l -(%sp)
	move.l %d2,-(%sp)
	jsr queue_key
.L2799:
	addq.l #8,%sp
	jra .L2453
.L2441:
	moveq #31,%d1
	mov3q.l #1,%d3
	and.l %d4,%d1
	move.l %d2,%d0
	lsr.l #5,%d0
	move.l %d0,%a6
	add.l #66,%d0
	move.l (%a2,%d0.l*4),%d0
	lsl.l %d1,%d3
	move.l %d1,56(%sp)
	move.l %d0,%d1
	and.l %d3,%d1
	tst.l %d1
	jne .L2453
	lea (58,%a6),%a0
	move.l %d3,%d1
	and.l (%a2,%a0.l*4),%d1
	move.l %a0,52(%sp)
	tst.l %d1
	jne .L2453
	lea sq,%a5
	move.l %a6,%d6
	move.l %d3,%d1
	add.l #121,%d6
	and.l (%a5,%d6.l*4),%d1
	tst.l %d1
	jne .L2453
	move.l %a6,%d1
	add.l #50,%d1
	move.l (%a2,%d1.l*4),%d1
	and.l %d3,%d1
	tst.l %d1
	jne .L2450
	move.l %a6,%d1
	move.l %d3,%d5
	add.l #226,%d1
	and.l (%a2,%d1.l*4),%d5
	tst.l %d5
	jne .L2450
	cmp.l #132,%d2
	jne .L2459
	tst.l ms+8
	jne .L2453
.L2459:
	move.l ms+16,%a0
	tst.l %a0
	jeq .L2460
	move.l %d4,%d7
	and.l #240,%d7
	tst.l %d7
	jne .L2460
	or.l %d3,%d0
	move.l %d0,st+264
	moveq #11,%d0
	cmp.l %d2,%d0
	jcs .L2453
	move.l %d2,-(%sp)
	pea -1(%a0)
	mov3q.l #2,-(%sp)
	jsr ms_ev
	addq.l #1,ms+236
	jsr ms_send
.L2804:
	lea (12,%sp),%sp
	jra .L2453
.L2460:
	jsr ms_stock_ok
	move.l %d0,%d7
	tst.l %d0
	jeq .L2461
	cmp.l #132,%d2
	jne .L2462
	move.l st+216,%d1
	mov3q.l #1,%d0
	or.l st+248,%d1
	or.l st+920,%d1
	and.l %d1,%d0
	btst #0,%d1
	jne .L2461
	lea st+8,%a0
	move.l (%a0),ms+12
	mov3q.l #1,ms+4
	mov3q.l #1,ms+8
	move.l %a3,ms+24
	lea ms+28,%a0
.L2463:
	lea (%a4,%d0.l),%a1
	moveq #32,%d1
	move.l (%a1),(%a0,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L2463
	addq.l #1,ms+216
	jra .L2446
.L2462:
	move.l %d2,%d0
	mov3q.l #1,%d1
	add.l #-14,%d0
	cmp.l %d0,%d1
	jcs .L2461
	tst.l ms+4
	jeq .L2461
	tst.l ms+8
	jeq .L2464
	clr.l ms+8
.L2465:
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
	jra .L2446
.L2464:
	move.l st+216,%d1
	btst #4,%d1
	jeq .L2465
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
	jra .L2465
.L2461:
	tst.l ms+8
	jeq .L2467
	mov3q.l #1,-(%sp)
	moveq #16,%d7
	pea ms+28
	move.l %a3,-(%sp)
	clr.l ms+8
	addq.l #1,ms+228
	jsr (ms_stock_key.constprop.0)
	or.l %d7,st+216
	lea (12,%sp),%sp
.L2467:
	move.l st+4,%d0
	tst.l %d0
	jeq .L2468
	tst.l st+1058
	jne .L2468
	tst.l ms
	jeq .L2468
	move.l %d4,%d7
	and.l #240,%d7
	tst.l %d7
	jne .L2468
	move.l %d2,%a1
	mov3q.l #1,%d1
	move.l ms+20,%a0
	lea (-14,%a1),%a1
	cmp.l %a1,%d1
	jcs .L2469
	tst.l %a0
	jne .L2468
	move.l st+248,%d7
	or.l st+920,%d7
	btst #4,%d7
	jne .L2470
.L2468:
	tst.l nk
	jeq .L2472
	move.l %d2,%a0
	mov3q.l #1,%d1
	lea (-18,%a0),%a0
	cmp.l %a0,%d1
	jcc .L2475
	cmp.l #181,%d2
	jne .L2474
.L2475:
	lea (%a4,%d5.l),%a0
	moveq #32,%d0
	move.l (%a0),64(%sp,%d5.l)
	addq.l #4,%d5
	cmp.l %d5,%d0
	jne .L2475
	moveq #69,%d1
	mov3q.l #1,%d2
	or.l %d2,80(%sp)
	moveq #-33,%d4
	and.l %d4,st+240
	or.l %d0,st+208
	clr.l nk
	addq.l #1,nk+4
	move.b %d1,79(%sp)
	pea 64(%sp)
	move.l %a3,-(%sp)
	jsr 1074397898
	lea (50,%a6),%a6
	or.l %d3,(%a2,%a6.l*4)
	jra .L2798
.L2469:
	tst.l %a0
	jeq .L2468
	moveq #11,%d7
	cmp.l %d2,%d7
	jcs .L2468
.L2471:
	or.l %d3,st+232
	addq.l #1,ms+256
	addq.l #1,st+936
.L2803:
	mov3q.l #1,-(%sp)
	jra .L2801
.L2470:
	move.l %d2,%a0
	lea (-13,%a0),%a0
	move.l %a0,ms+20
	jra .L2471
.L2474:
	clr.l nk
	addq.l #1,nk+8
	tst.l %d0
	jeq .L2472
	mov3q.l #1,-(%sp)
	pea 69.w
	jsr queue_key
	jsr flush
	addq.l #8,%sp
.L2472:
	moveq #66,%d5
	cmp.l %d2,%d5
	jne .L2476
	move.l st+4,%d1
	tst.l %d1
	jeq .L2477
	tst.l st+1058
	jne .L2478
.L2477:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jne .L2478
	move.w #256,%d7
	lea st+8,%a0
	move.l (%a0),k44
	move.w %d7,k44+20
.L2478:
	lea st+8,%a0
	move.l (%a0),u46+4
	tst.l sq+408
	jeq .L2505
	tst.l %d1
	jeq .L2481
	tst.l st+1058
	jne .L2505
	move.l sq+484,%d0
	move.l st+232,%d1
.L2483:
	or.l %d1,%d0
	tst.w %d0
	jeq .L2505
	moveq #1,%d0
	clr.b %d1
	addq.l #1,u46+32
	move.b %d0,u46+48
	move.b %d1,k44+20
	jra .L2453
.L2476:
	cmp.l #128,%d2
	jne .L2479
	lea masks,%a1
	move.l (%a1),nk+20
.L2505:
	move.l %d2,%d5
	mov3q.l #1,%d0
	move.l st+4,%d1
	add.l #-64,%d5
	cmp.l %d5,%d0
	jcs .L2524
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jne .L2523
	tst.l fk_claim
	jeq .L2526
	move.b ls,%d0
	move.b u46+48,%d7
	or.l %d7,%d0
	tst.b %d0
	jne .L2526
	move.l st+216,%d0
	moveq #65,%d7
	or.l st+972,%d1
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d7,%d0
	or.l %d1,%d0
	jne .L2526
	tst.l sq+408
	jeq .L2527
	tst.w sq+486.l
	jne .L2526
.L2527:
	tst.w st+202.l
	jne .L2526
	move.l sv+88,-(%sp)
	jsr overlay
	addq.l #4,%sp
	or.l ov_list,%d0
	jne .L2526
	or.l %d3,st+272
	moveq #64,%d0
	cmp.l %d2,%d0
	jne .L2611
	moveq #15,%d0
.L2528:
	lea fk,%a0
	addq.l #1,(%a0,%d5.l*4)
	move.l %d0,dp
	addq.l #1,dp+4
	jra .L2809
.L2481:
	move.l sq+484,%d0
	jra .L2483
.L2479:
	moveq #68,%d5
	cmp.l %d2,%d5
	jne .L2484
	move.l tk,%d0
	or.l u46,%d0
	jeq .L2485
	tst.l st+4
	jeq .L2485
	addq.l #1,tk+4
	jra .L2505
.L2485:
	move.l st+216,%d0
	moveq #64,%d7
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d0,%d7
	move.l %d7,%a1
	btst #6,%d0
	jne .L2487
	move.l st+240,%d0
	move.l st+208,%d5
	move.l %d5,%d1
	move.l st+912,%d7
	or.l %d0,%d1
	or.l %d7,%d1
	move.w %d1,%ccr
	jeq .L2488
	tst.b u46+48.l
	jeq .L2489
.L2488:
	move.l st+8,%a0
	mov3q.l #2,%d1
	sub.l u46+4,%a0
	cmp.l %a0,%d1
	jcc .L2490
.L2487:
	moveq #16,%d2
	or.l %d2,st+272
	tst.l %a1
	jne .L2491
	moveq #1,%d4
	addq.l #1,u46+20
	addq.l #1,u46+16
	move.b %d4,k44+21
.L2491:
	tst.l st+4
	jeq .L2492
	tst.b k44+22.l
	jeq .L2493
	tst.b k44+26.l
	jne .L2493
	tst.l %a1
	jne .L2493
	moveq #1,%d7
	moveq #1,%d0
	clr.b %d1
	mvz.w #256,%d5
	move.l %d5,st+296
	move.b %d7,st+161
	move.w %d0,st+162
	move.b %d1,st+993
.L2805:
	jsr flush
	jra .L2453
.L2493:
	mov3q.l #3,-(%sp)
	move.l 32(%a3),-(%sp)
	jsr leave
	jra .L2799
.L2492:
	clr.l -(%sp)
.L2806:
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	jra .L2804
.L2490:
	move.w %d5,%ccr
	jeq .L2494
.L2489:
	or.l %d7,%d0
	move.w %d0,%ccr
	jeq .L2494
	tst.b u46+48.l
	jeq .L2505
.L2494:
	addq.l #1,u46+40
	jra .L2505
.L2484:
	moveq #53,%d5
	cmp.l %d2,%d5
	jne .L2495
	move.l st+216,%d7
	move.l st+248,%a1
	move.l st+920,%d5
	move.l %d7,44(%sp)
	btst #6,%d7
	jne .L2496
	move.l %a1,%d7
	moveq #64,%d0
	or.l %d5,%d7
	mov3q.l #4,%d1
	and.l %d0,%d7
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	and.l %d1,%d0
	or.l %d7,%d0
	jne .L2497
	tst.b u46+48.l
	jeq .L2505
.L2498:
	moveq #1,%d2
	mov3q.l #1,u46
	addq.l #1,u46+16
	move.b %d2,k44+21
	jra .L2496
.L2497:
	tst.l %d7
	jeq .L2498
.L2496:
	move.l %a1,%d1
	or.l 44(%sp),%d1
	moveq #32,%d4
	swap %d4
	or.l %d5,%d1
	or.l %d4,st+268
	btst #6,%d1
	jeq .L2500
	mov3q.l #1,tk
.L2500:
	clr.l st+1038
	tst.l st+4
	jeq .L2501
	moveq #1,%d7
	mvz.w #256,%d5
	moveq #1,%d0
	moveq #1,%d1
	move.l %d5,st+296
	addq.l #1,st+998
	move.b %d7,st+161
	move.w %d0,st+162
	move.b %d1,st+993
	jra .L2805
.L2501:
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	addq.l #1,st+994
	jra .L2804
.L2495:
	moveq #16,%d5
	cmp.l %d2,%d5
	jne .L2480
	move.l st+216,%d7
	move.l st+248,%a1
	move.l st+920,%d5
	move.l %d7,44(%sp)
	btst #6,%d7
	jne .L2502
	move.l %a1,%d7
	moveq #64,%d0
	or.l %d5,%d7
	mov3q.l #4,%d1
	and.l %d0,%d7
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	and.l %d1,%d0
	or.l %d7,%d0
	jne .L2503
	tst.b u46+48.l
	jeq .L2505
.L2504:
	moveq #1,%d2
	mov3q.l #1,u46
	addq.l #1,u46+16
	move.b %d2,k44+21
	jra .L2502
.L2503:
	tst.l %d7
	jeq .L2504
.L2502:
	move.l %a1,%d1
	or.l 44(%sp),%d1
	moveq #1,%d4
	swap %d4
	or.l %d5,%d1
	or.l %d4,st+264
	btst #6,%d1
	jeq .L2506
	mov3q.l #1,tk
.L2506:
	clr.l st+1038
	tst.l st+4
	jeq .L2507
	moveq #1,%d7
	mvz.w #256,%d5
	moveq #1,%d0
	moveq #2,%d1
	move.l %d5,st+296
	move.b %d7,st+161
	move.w %d0,st+162
	move.b %d1,st+993
.L2808:
	addq.l #1,st+1078
	jra .L2805
.L2507:
	mov3q.l #2,-(%sp)
.L2807:
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	addq.l #1,st+1074
	jra .L2804
.L2480:
	moveq #52,%d5
	cmp.l %d2,%d5
	jne .L2482
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L2508
	tst.b u46+48.l
	jeq .L2505
.L2508:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #6,%d0
	jne .L2505
	tst.l sq+408
	jeq .L2509
	tst.w sq+486.l
	jne .L2505
.L2509:
	tst.w st+202.l
	jne .L2505
	moveq #1,%d7
	moveq #16,%d0
	swap %d0
	mov3q.l #1,u46
	addq.l #1,u46+16
	addq.l #1,u46+44
	clr.l st+1038
	move.b %d7,k44+21
	or.l %d0,st+268
	tst.l st+4
	jeq .L2510
	moveq #1,%d2
	moveq #3,%d4
	mvz.w #256,%d1
	move.b %d7,st+161
	move.l %d1,st+296
	move.w %d2,st+162
	move.b %d4,st+993
	jra .L2808
.L2510:
	mov3q.l #3,-(%sp)
	jra .L2807
.L2482:
	moveq #51,%d5
	cmp.l %d2,%d5
	jne .L2486
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L2511
	tst.b u46+48.l
	jeq .L2505
.L2511:
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #6,%d0
	jne .L2505
	tst.l sq+408
	jeq .L2512
	tst.w sq+486.l
	jne .L2505
.L2512:
	tst.w st+202.l
	jne .L2505
	moveq #1,%d7
	moveq #8,%d0
	swap %d0
	mov3q.l #1,u46
	addq.l #1,u46+16
	clr.l st+1038
	move.b %d7,k44+21
	or.l %d0,st+268
	tst.l st+4
	jeq .L2513
	moveq #1,%d2
	moveq #4,%d4
	mvz.w #256,%d1
	move.b %d7,st+161
	move.l %d1,st+296
	move.w %d2,st+162
	move.b %d4,st+993
	jra .L2805
.L2513:
	mov3q.l #4,-(%sp)
	jra .L2806
.L2486:
	moveq #48,%d5
	cmp.l %d2,%d5
	jne .L2499
	move.l st+216,%d7
	move.l st+248,%a1
	move.l st+920,%d5
	move.l %d7,44(%sp)
	btst #6,%d7
	jne .L2514
	move.l %a1,%d7
	moveq #64,%d0
	or.l %d5,%d7
	mov3q.l #4,%d1
	and.l %d0,%d7
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	and.l %d1,%d0
	or.l %d7,%d0
	jne .L2515
	tst.b u46+48.l
	jeq .L2505
.L2516:
	moveq #1,%d2
	mov3q.l #1,u46
	addq.l #1,u46+16
	move.b %d2,k44+21
	jra .L2514
.L2515:
	tst.l %d7
	jeq .L2516
.L2514:
	mvz.b 1093765506,%d0
	moveq #11,%d4
	cmp.l %d0,%d4
	jcs .L2610
	move.b 1093765506,%d0
	add.l #16,%d0
.L2517:
	move.l %a1,%d1
	or.l 44(%sp),%d1
	moveq #1,%d7
	swap %d7
	or.l %d5,%d1
	or.l %d7,st+268
	btst #6,%d1
	jeq .L2518
	mov3q.l #1,tk
.L2518:
	tst.l st+4
	jeq .L2519
	tst.l st+1038
	jeq .L2520
	mov3q.l #3,-(%sp)
	move.l 32(%a3),-(%sp)
	jsr leave
	addq.l #1,st+1050
	jra .L2799
.L2610:
	moveq #16,%d0
	jra .L2517
.L2520:
	moveq #1,%d1
	moveq #1,%d2
	move.w #256,%a0
	move.b %d0,st+993
	mov3q.l #1,st+1038
	addq.l #1,st+1046
	move.l %a0,st+296
	move.b %d1,st+161
	move.w %d2,st+162
	jra .L2805
.L2519:
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l 32(%a3),-(%sp)
	jsr enter
	mov3q.l #1,st+1038
	addq.l #1,st+1042
	jra .L2804
.L2499:
	moveq #13,%d5
	cmp.l %d2,%d5
	jcs .L2505
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L2521
	tst.b u46+48.l
	jeq .L2522
.L2521:
	or.l %d3,st+264
	addq.l #1,%d2
	move.l %d2,dp
	addq.l #1,dp+4
.L2809:
	tst.b k44+22.l
	jne .L2453
	moveq #1,%d7
	move.b %d7,k44+21
	jra .L2453
.L2522:
	move.l %d2,%d5
	add.l #-64,%d5
.L2523:
	tst.l st+4
	jeq .L2538
	cmp.l #132,%d2
	jne .L2539
	move.l st+216,%d1
	move.l %d1,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jeq .L2539
	moveq #16,%d5
	or.l %d1,%d5
	move.l %d5,st+216
	tst.l st+1058
	jne .L2540
	lea st+8,%a0
	mov3q.l #1,st+1058
	clr.l st+1062
	move.l (%a0),st+1066
	addq.l #1,st+1070
.L2540:
	moveq #1,%d0
	move.l 32(%a3),%a0
	move.b %d0,32(%a0)
	jra .L2450
.L2611:
	moveq #16,%d0
	jra .L2528
.L2526:
	addq.l #1,fk+8
	jra .L2523
.L2524:
	moveq #49,%d7
	cmp.l %d2,%d7
	jne .L2523
	move.l st+208,%d0
	or.l st+240,%d0
	or.l st+912,%d0
	move.w %d0,%ccr
	jeq .L2531
	tst.b u46+48.l
	jeq .L2532
.L2531:
	move.l %d1,%d0
	or.l st+972,%d0
	jne .L2532
	tst.l sq+408
	jeq .L2533
	tst.w sq+486.l
	jne .L2532
.L2533:
	move.l st+200,%d7
	mvz.w %d7,%d7
	tst.l %d7
	jne .L2532
	move.b 1093765506,%d1
	moveq #11,%d0
	mvz.b %d1,%d2
	cmp.l %d2,%d0
	jlt .L2534
	moveq #127,%d0
	ext.w %d1
	and.l -2147457096,%d0
	mulu.w #152,%d1
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l %d1,%a0
	add.l #1092966773,%a0
	mvz.b (%a0),%d7
.L2534:
	moveq #1,%d1
	addq.l #1,u46+24
	addq.l #1,u46+16
	move.b %d1,k44+21
	tst.b ls.l
	jeq .L2535
	mov3q.l #4,-(%sp)
	jsr ls_close
	addq.l #4,%sp
.L2535:
	clr.l u46+8
	moveq #11,%d4
	cmp.l %d2,%d4
	jlt .L2536
	move.l %d7,-(%sp)
	jsr ls_banked
	addq.l #4,%sp
	tst.l %d0
	jne .L2537
	moveq #45,%d5
	cmp.l %d7,%d5
	jeq .L2537
	moveq #43,%d0
	cmp.l %d7,%d0
	jne .L2536
.L2537:
	move.l %d7,-(%sp)
	move.l %d2,-(%sp)
	jsr mr_vb
	addq.l #8,%sp
	moveq #127,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L2536
	mov3q.l #1,%d2
	or.l st+8,%d2
	move.l %d7,u46+12
	move.l %d2,u46+8
.L2536:
	moveq #2,%d4
	swap %d4
	or.l %d4,st+204
	jra .L2450
.L2532:
	moveq #-15,%d5
	jra .L2523
.L2538:
	tst.b ls.l
	jeq .L2541
	mov3q.l #5,%d1
	cmp.l %d5,%d1
	jcs .L2542
	move.l st+216,%d0
	mov3q.l #1,%d3
	lsl.l %d5,%d3
	mov3q.l #1,%d4
	or.l st+920,%d0
	lea flush,%a3
	moveq #68,%d5
	or.l %d3,ls+32
	or.l st+248,%d0
	and.l %d4,%d0
	cmp.l %d2,%d5
	jne .L2543
	tst.l ls+40
	jne .L2544
	tst.l %d0
	jeq .L2545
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
.L2812:
	jsr (%a3)
	jra .L2799
.L2543:
	moveq #69,%d1
	cmp.l %d2,%d1
	jne .L2544
	tst.l %d0
	jeq .L2546
	move.b ls+2,%d1
	add.l #-40,%d1
	mvz.b %d1,%d1
	lsr.l #1,%d1
	jne .L2544
.L2546:
	tst.l ls+40
	jeq .L2612
.L2544:
	move.l %d0,%a0
	pea 1(%a0)
	or.l %d3,ls+36
	move.l %d2,-(%sp)
	addq.l #1,ls+92
	jsr queue_key
	jra .L2812
.L2545:
	move.l 1100949720,%a2
	move.l %a2,%d0
	clr.l ls+68
	clr.l ls+64
	add.l #-1073741824,%d0
	cmp.l #67108863,%d0
	jhi .L2548
	jsr sq_grid
	tst.l %d0
	jeq .L2548
	lea (348,%a2),%a0
	move.l (%a0),ls+64
	lea (344,%a2),%a2
	move.l (%a2),ls+68
.L2548:
	mvz.b ls+1,%d0
	lea st+8,%a1
	move.l (%a1),ls+76
	move.l %d0,ls+72
	moveq #1,%d0
.L2547:
	mov3q.l #3,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	jsr ls_close
	jsr (%a3)
.L2802:
	addq.l #4,%sp
	jra .L2453
.L2612:
	moveq #2,%d0
	jra .L2547
.L2542:
	move.l %d4,%d0
	and.l #240,%d0
	tst.l %d0
	jeq .L2541
	cmp.l #128,%d2
	jeq .L2541
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-80,%d0
	cmp.l %d0,%d1
	jcc .L2541
	add.l #-64,%d0
	moveq #11,%d7
	cmp.l %d0,%d7
	jcc .L2541
	mov3q.l #4,-(%sp)
	jsr ls_close
	addq.l #4,%sp
	tst.l st+4
	jne .L2539
.L2541:
	move.b ls,%d7
	move.l st+972,%d0
	tst.b %d7
	jne .L2549
	moveq #68,%d1
	cmp.l %d2,%d1
	jne .L2549
	tst.l %d0
	jne .L2550
	move.l ls+28,%d0
	mov3q.l #4,%d5
	addq.l #2,%d0
	cmp.l %d0,%d5
	jcs .L2539
	tst.b sv.l
	jeq .L2551
	tst.b sv+8.l
	jeq .L2551
	tst.b sv+3.l
	jne .L2551
	mvz.b sv+1,%d1
	mvz.b 1093765506,%d0
	cmp.l %d1,%d0
	jne .L2551
	mvz.b sv+2,%d5
	move.l %d5,-(%sp)
	jsr ls_banked
	addq.l #4,%sp
	tst.l %d0
	jne .L2552
	moveq #45,%d0
	cmp.l %d5,%d0
	jeq .L2552
	moveq #43,%d1
	cmp.l %d5,%d1
	jeq .L2552
.L2551:
	jsr ls_p13
	tst.l %d0
	jeq .L2539
.L2552:
	tst.l sq+408
	jeq .L2553
	tst.w sq+486.l
	jne .L2539
.L2553:
	move.l st+216,%d0
	or.l st+920,%d0
	or.l st+248,%d0
	btst #0,%d0
	jeq .L2539
	lea flush,%a2
	tst.l ms
	jeq .L2554
	tst.l ms+16
	jeq .L2554
	pea .LC0
	moveq #16,%d2
	addq.l #1,ms+248
	jsr ms_say
	or.l %d2,st+272
	jsr (%a2)
	jra .L2802
.L2554:
	jsr ls_p13
	tst.l %d0
	jeq .L2555
	moveq #46,%d4
	move.w #3076,%d5
	move.b 1093765506,%d0
	move.b %d4,ls+2
	move.w %d5,ls+128
	move.b %d0,ls+1
	mvz.b %d0,%d0
	addq.l #1,%d0
	move.l %d0,ls_smpl
.L2556:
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
	jra .L2800
.L2555:
	mvz.b sv+2,%d0
	lea sv+1,%a0
	moveq #45,%d1
	move.w (%a0),ls+1
	cmp.l %d0,%d1
	jeq .L2614
	moveq #43,%d2
	cmp.l %d0,%d2
	jne .L2557
.L2614:
	moveq #10,%d7
.L2557:
	clr.b %d4
	move.b %d7,ls+128
	move.b %d4,ls+129
	jra .L2556
.L2539:
	move.l st+4,%d0
	tst.l sq+408
	jeq .L2558
	tst.l %d0
	jeq .L2559
	tst.l st+1058
	jne .L2560
.L2559:
	move.l %d2,%d1
	mov3q.l #2,%d5
	add.l #-80,%d1
	cmp.l %d1,%d5
	jcs .L2561
	move.l st+920,%d1
	move.l st+208,%d5
	move.l st+248,%d7
	or.l st+216,%d1
	or.l st+240,%d5
	or.l %d7,%d1
	move.l %d5,%a1
	btst #0,%d1
	jeq .L2562
	move.l sq+484,%d5
	tst.l %d0
	jeq .L2615
	move.l st+232,%d1
.L2563:
	or.l %d5,%d1
	mvz.w %d1,%d1
	move.l %d1,44(%sp)
	moveq #16,%d1
	and.l sq+500,%d1
	or.l 44(%sp),%d1
	jne .L2565
	tst.l %d0
	jeq .L2562
	btst #4,%d7
	jne .L2565
.L2562:
	move.l %a1,%d1
	or.l st+912,%d1
	move.w %d1,%ccr
	jeq .L2567
	tst.b u46+48.l
	jeq .L2568
.L2567:
	move.l sq+484,%d5
	tst.l %d0
	jeq .L2616
	move.l st+232,%d1
.L2569:
	or.l %d5,%d1
	tst.w %d1
	jeq .L2568
.L2565:
	move.l %a1,%d1
	or.l st+912,%d1
	move.w %d1,%ccr
	jeq .L2570
	tst.b u46+48.l
	jeq .L2571
.L2570:
	addq.l #1,u46+36
.L2571:
	tst.l %d0
	jeq .L2572
	move.l st+232,%d0
.L2572:
	or.l %d5,%d0
	move.l %d0,%d1
	mvz.w %d1,%d1
	tst.w %d0
	jeq .L2573
	moveq #80,%d4
	cmp.l %d2,%d4
	jeq .L2617
	moveq #82,%d5
	cmp.l %d2,%d5
	jne .L2618
	moveq #14,%d0
.L2574:
	mvs.b 1079807236,%d2
	or.l %d3,st+272
	move.l %d2,-(%sp)
	move.l %d1,-(%sp)
	mov3q.l #1,-(%sp)
	mov3q.l #1,-(%sp)
	move.l %d0,-(%sp)
	jsr ed_queue_pat
	lea (20,%sp),%sp
	jra .L2453
.L2615:
	clr.l %d1
	jra .L2563
.L2616:
	clr.l %d1
	jra .L2569
.L2573:
	moveq #80,%d7
	cmp.l %d2,%d7
	jeq .L2619
	moveq #82,%d0
	cmp.l %d2,%d0
	jne .L2620
	moveq #10,%d0
	jra .L2574
.L2617:
	moveq #13,%d0
	jra .L2574
.L2618:
	moveq #15,%d0
	jra .L2574
.L2619:
	moveq #9,%d0
	jra .L2574
.L2620:
	moveq #11,%d0
	jra .L2574
.L2609:
	cmp.l #132,%d2
	jne .L2575
	move.l st+216,%d0
	move.l %d0,%d1
	or.l st+920,%d1
	btst #0,%d1
	jeq .L2575
	moveq #16,%d4
	or.l %d0,%d4
	addq.l #1,ed+84
	move.l %d4,st+216
	jra .L2450
.L2576:
	move.l %d4,%d0
	and.l #240,%d0
	tst.l %d0
	jeq .L2578
	and.l #251,%d4
	cmp.l #128,%d4
	jeq .L2578
	moveq #48,%d7
	cmp.l %d2,%d7
	jne .L2579
.L2578:
	lea sq,%a0
	addq.l #1,sq+460
	cmp.l #128,%d2
	jne .L2580
	mov3q.l #1,%d0
	or.l %d0,st+920
.L2581:
	mov3q.l #1,-(%sp)
	cmp.l #128,%d2
	sne %d7
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
	addq.l #8,%sp
.L2813:
	mvs.b %d7,%d7
	neg.l %d7
	jra .L2446
.L2580:
	lea (121,%a6),%a6
	or.l %d3,(%a0,%a6.l*4)
	jra .L2581
.L2586:
	move.l %d2,%d0
	add.l #-66,%d0
	lsr.l #1,%d0
	jne .L2589
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jeq .L2588
	move.l masks,%d5
	cmp.l nk+20.l,%d5
	jeq .L2587
.L2588:
	cmp.l #181,%d2
	jne .L2593
	move.l st+216,%d0
	or.l st+248,%d0
	or.l st+920,%d0
	btst #0,%d0
	jeq .L2597
.L2593:
	tst.l mask_set
	jeq .L2598
	lea mask_keys,%a0
	move.l (%a0,%a6.l*4),%d0
	move.l 56(%sp),%d1
	btst %d1,%d0
	jeq .L2597
.L2598:
	cmp.l #128,%d2
	jne .L2795
	mov3q.l #2,%d7
	jra .L2599
.L2590:
	addq.l #1,nk+24
	jra .L2591
.L2621:
	mov3q.l #1,%d0
	jra .L2594
.L2796:
	move.l %d2,%d0
	mov3q.l #2,%d7
	add.l #-80,%d0
	cmp.l %d0,%d7
	jcs .L2588
.L2596:
	addq.l #1,st+944
.L2582:
	lea (50,%a6),%a6
	or.l %d3,(%a2,%a6.l*4)
	jra .L2450
.L2795:
	mov3q.l #1,%d7
.L2599:
	addq.l #1,st+936
	mov3q.l #2,%d5
	cmp.l %d7,%d5
	jne .L2601
	lea (226,%a6),%a6
	or.l %d3,(%a2,%a6.l*4)
.L2602:
	mov3q.l #1,-(%sp)
	move.l %d2,-(%sp)
	jsr queue_key
	jsr flush
	addq.l #8,%sp
	mov3q.l #2,%d0
	cmp.l %d7,%d0
	sne %d7
	jra .L2813
.L2601:
	move.l 52(%sp),%a0
	or.l %d3,(%a2,%a0.l*4)
	jra .L2602
.L2549:
	tst.l %d0
	jeq .L2539
	move.l %d2,%d0
	mov3q.l #2,%d1
	add.l #-80,%d0
	cmp.l %d0,%d1
	jcc .L2539
	add.l #-64,%d0
	moveq #11,%d7
	cmp.l %d0,%d7
	jcc .L2539
.L2550:
	mov3q.l #4,-(%sp)
	move.l 32(%a3),-(%sp)
	jsr splash_end
	addq.l #8,%sp
	mov3q.l #5,%d0
	cmp.l %d5,%d0
	jcs .L2539
	or.l %d3,st+272
	jra .L2453
.L2589:
	moveq #69,%d0
	cmp.l %d2,%d0
	jne .L2796
	tst.l mask_set
	jeq .L2592
	lea mask_keys+8,%a0
	btst #5,3(%a0)
	jeq .L2593
.L2592:
	lea st+232,%a1
	clr.l %d1
	sub.l %a0,%a0
.L2595:
	tst.l (%a1)+
	jne .L2621
	tst.l 668(%a1)
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L2594:
	or.l %d0,%d1
	addq.l #1,%a0
	moveq #8,%d0
	cmp.l %a0,%d0
	jne .L2595
	move.l st+216,%d0
	mov3q.l #1,%d4
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d4,%d0
	or.l %d1,%d0
	jne .L2593
	moveq #32,%d5
	or.l %d5,st+240
	addq.l #1,st+936
	mov3q.l #1,nk
	jra .L2453
.L2585:
	moveq #69,%d1
	cmp.l %d2,%d1
	jeq .L2597
	add.l #-80,%d2
	mov3q.l #2,%d4
	cmp.l %d2,%d4
	jcc .L2596
.L2597:
	addq.l #1,st+940
	jra .L2582
.L2558:
	tst.l %d0
	jne .L2560
.L2579:
	tst.b sv.l
	jeq .L2560
	moveq #111,%d1
	cmp.l %d2,%d1
	jcc .L2582
	moveq #119,%d4
	cmp.l %d2,%d4
	jcs .L2560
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
	jra .L2798
.L2568:
	tst.l %d0
	jne .L2583
.L2575:
	tst.w sq+486.l
	jeq .L2576
	move.l %d2,%d0
	mov3q.l #5,%d5
	add.l #-48,%d0
	cmp.l %d0,%d5
	jcc .L2577
	moveq #16,%d7
	cmp.l %d2,%d7
	jeq .L2577
	add.l #-20,%d0
	mov3q.l #1,%d1
	cmp.l %d0,%d1
	jcc .L2577
	add.l #-44,%d0
	lsr.l #3,%d0
	jne .L2576
.L2577:
	or.l %d3,(%a5,%d6.l*4)
	addq.l #1,st+1054
	jra .L2803
.L2561:
	tst.l %d0
	jeq .L2609
.L2560:
	move.l %d2,%d0
	moveq #11,%d5
	add.l #-144,%d0
	cmp.l %d0,%d5
	jcs .L2583
	moveq #64,%d0
	and.l st+248,%d0
	tst.l %d0
	jeq .L2583
	move.l tk+8,%d0
	tst.l %d0
	jne .L2583
.L2584:
	lea (%a4,%d0.l),%a0
	moveq #32,%d1
	move.l (%a0),64(%sp,%d0.l)
	addq.l #4,%d0
	cmp.l %d0,%d1
	jne .L2584
	moveq #-122,%d4
	mov3q.l #1,%d5
	or.l %d5,80(%sp)
	mov3q.l #1,tk+8
	addq.l #1,tk+12
	move.b %d4,79(%sp)
	pea 64(%sp)
	move.l %a3,-(%sp)
	jsr 1074397898
	addq.l #8,%sp
.L2583:
	tst.l st+4
	jeq .L2582
	tst.l st+1058
	jne .L2585
	moveq #68,%d7
	cmp.l %d2,%d7
	jne .L2586
	move.l st+216,%d0
	mov3q.l #1,%d1
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d1,%d0
	move.l st+232,%d1
	mvz.w %d1,%d1
	or.l %d1,%d0
	jeq .L2593
.L2587:
	addq.l #1,st+936
	moveq #68,%d7
	cmp.l %d2,%d7
	jne .L2590
	addq.l #1,nk+12
.L2591:
	or.l %d3,st+240
	jra .L2803
	.size	rui_key, .-rui_key
	.align	2
	.globl	rui_enc
	.type	rui_enc, @function
rui_enc:
	lea (-68,%sp),%sp
	move.l 76(%sp),%a0
	movem.l #23804,(%sp)
	move.l -66650100,%d1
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
	move.l %d0,st+92
	move.l 12(%a0),%a6
	move.l 16(%a0),%d2
	tst.l st+4
	jne .L2815
	tst.l sq+408
	jeq .L2816
	tst.w sq+486.l
	jeq .L2816
	mov3q.l #7,%d0
	cmp.l %a6,%d0
	jcs .L2816
	tst.b 20(%a0)
	jne .L2844
	move.l st+216,%d0
	mov3q.l #1,%d1
	or.l st+920,%d0
	and.l %d1,%d0
.L2817:
	add.l %d2,96(%a2,%a6.l*4)
	move.b %d0,st+160
	addq.l #1,sq+464
	jsr flush
.L2818:
	mov3q.l #1,%d2
	jra .L2821
.L2844:
	mov3q.l #1,%d0
	jra .L2817
.L2816:
	move.l %d2,-(%sp)
	move.l %a6,-(%sp)
	jsr ls_enc
	addq.l #8,%sp
	move.l %d0,%d2
	tst.l %d0
	jne .L2821
	moveq #8,%d3
	cmp.l %a6,%d3
	jne .L2820
	tst.b sv+8.l
	jeq .L2820
	move.l st+8,%a0
	addq.l #1,st+1086
	lea (47,%a0),%a0
	move.l %a0,st+1082
.L2820:
	tst.l st+972
	jeq .L2821
	mov3q.l #5,-(%sp)
	move.l 76(%sp),%a1
	move.l 32(%a1),-(%sp)
	jsr splash_end
	addq.l #8,%sp
.L2821:
	move.l -66650100,%d0
	addq.l #1,st+336
	sub.l 44(%sp),%d0
	add.l %d0,st+328
	cmp.l st+332.l,%d0
	jls .L2814
	move.l %d0,st+332
.L2814:
	move.l %d2,%d0
	movem.l (%sp),#23804
	lea (68,%sp),%sp
	rts
.L2815:
	tst.l st+1058
	jeq .L2822
	addq.l #1,st+952
.L2823:
	clr.l %d2
	jra .L2821
.L2822:
	tst.l mask_set
	jeq .L2824
	moveq #15,%d0
	cmp.l %a6,%d0
	jcs .L2825
	move.l mask_enc,%d0
	move.l %a6,%d1
	btst %d1,%d0
	jne .L2824
.L2825:
	addq.l #1,st+952
	moveq #8,%d3
	cmp.l %a6,%d3
	jne .L2823
	move.l st+8,%a0
	addq.l #1,st+1086
	lea (47,%a0),%a0
	move.l %a0,st+1082
	jra .L2823
.L2824:
	addq.l #1,st+948
	tst.b 20(%a0)
	jne .L2845
	move.l st+216,%d0
	mov3q.l #1,%d1
	or.l st+248,%d0
	or.l st+920,%d0
	and.l %d1,%d0
.L2827:
	move.b %d0,st+160
	moveq #15,%d3
	cmp.l %a6,%d3
	jcs .L2818
	move.l %a6,%d4
	add.l #24,%d4
	add.l %d2,(%a2,%d4.l*4)
	tst.l st+64
	jne .L2829
	move.l #-66650100,%a0
	move.l (%a0),st+64
.L2829:
	tst.l st+388
	jne .L2830
	move.l #-66650100,%a1
	lea commits,%a0
	move.l (%a1),st+388
	move.l (%a0),st+392
.L2830:
	move.l %a6,%d5
	add.l #122,%d5
	lea bind_gen,%a4
	move.l (%a4,%a6.l*4),%d6
	move.l (%a2,%d5.l*4),%a3
	cmp.l %d6,%a3
	jeq .L2833
	btst #0,%d6
	jne .L2833
	moveq #20,%d0
	move.l %a6,%d3
	muls.l %d0,%d3
	mov3q.l #5,-(%sp)
	lea copy32,%a0
	move.l %d3,%d1
	add.l #bind_in,%d1
	move.l %d1,-(%sp)
	move.l %sp,%d7
	add.l #56,%d7
	move.l %d7,-(%sp)
	move.l %a0,52(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	move.l 40(%sp),%a0
	cmp.l (%a4,%a6.l*4),%d6
	jne .L2833
	move.l %d3,%d0
	move.l %a6,%d1
	add.l #st+552,%d0
	add.l #102,%d1
	tst.l (%a2,%d1.l*4)
	jeq .L2846
	move.l %d0,%a1
	move.b 48(%sp),%d3
	move.b (%a1),%d1
	eor.l %d1,%d3
	tst.b %d3
	seq %d3
	mvs.b %d3,%d3
	neg.l %d3
.L2835:
	mov3q.l #5,-(%sp)
	move.l %d7,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a0)
	lea (12,%sp),%sp
	tst.l %d3
	jne .L2836
	lea (%a2,%a6.l),%a0
	move.b 49(%sp),472(%a0)
.L2836:
	move.l %d6,(%a2,%d5.l*4)
	move.l %d6,%a3
.L2833:
	tst.l %a3
	jeq .L2837
	move.l %a6,%d0
	moveq #20,%d3
	muls.l %d3,%d0
	lea (%a2,%d0.l),%a0
	mvz.b 552(%a0),%d1
	lsr.l #6,%d1
	jne .L2837
	lea (102,%a6),%a1
	add.l #st,%a6
	tst.l (%a2,%a1.l*4)
	jne .L2838
	move.b 553(%a0),472(%a6)
.L2838:
	move.l %d0,%a0
	add.l #st+556,%a0
	move.b (%a0),%d1
	mvz.b 472(%a6),%d3
	btst #0,%d1
	jeq .L2847
	tst.b st+160.l
	jne .L2848
.L2847:
	mov3q.l #1,%d1
.L2839:
	muls.l %d1,%d2
	move.l %d0,%a0
	add.l #st+554,%a0
	mvz.b (%a0),%d1
	add.l %d3,%d2
	cmp.l %d2,%d1
	jle .L2840
	move.l %d1,%d2
.L2840:
	move.l %d0,%a0
	add.l #st+555,%a0
	mvz.b (%a0),%d1
	cmp.l %d2,%d1
	jge .L2841
	move.l %d1,%d2
.L2841:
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
	jne .L2842
	move.l #-66650100,%a1
	move.l (%a1),st+368
.L2842:
	moveq #1,%d0
	move.l 72(%sp),%a1
	move.l 32(%a1),%a0
	move.b %d0,32(%a0)
.L2837:
	jsr flush
	tst.l (%a2,%d4.l*4)
	jne .L2818
	addq.l #1,st+384
	jra .L2818
.L2845:
	mov3q.l #1,%d0
	jra .L2827
.L2846:
	clr.l %d3
	jra .L2835
.L2848:
	moveq #8,%d1
	jra .L2839
	.size	rui_enc, .-rui_enc
	.align	2
	.globl	pj_write
	.type	pj_write, @function
pj_write:
	move.l 4(%sp),%d0
	move.l 8(%sp),%d1
	cmp.l #1074464814,%d0
	jeq .L2858
	cmp.l #1073958730,%d0
	jeq .L2858
	lea pj_push,%a0
	cmp.l #1074076072,%d0
	jne .L2860
	move.l %d1,-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #5,-(%sp)
.L2873:
	jsr (%a0)
	lea (12,%sp),%sp
.L2858:
	rts
.L2860:
	cmp.l #1074076390,%d0
	jeq .L2861
	cmp.l #1074076276,%d0
	jne .L2862
.L2861:
	move.l %d1,-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #3,-(%sp)
	jra .L2873
.L2862:
	cmp.l #1073959500,%d0
	jne .L2863
	mvz.b pj+137,%d0
	move.l %d1,-(%sp)
	move.l %d0,%a1
	pea -1(%a1)
	mov3q.l #2,-(%sp)
	jra .L2873
.L2863:
	move.l %d1,-(%sp)
	mov3q.l #-1,-(%sp)
	mov3q.l #7,-(%sp)
	jra .L2873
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
	jcs .L2877
	addq.l #1,%d0
.L2876:
	move.b %d0,pj+137
	rts
.L2877:
	clr.b %d0
	jra .L2876
	.size	pj_copy, .-pj_copy
	.align	2
	.globl	pj_save
	.type	pj_save, @function
pj_save:
	move.l 4(%sp),%d0
	tst.l %d0
	jlt .L2878
	move.b 1079807565,%d1
	move.l %d0,-(%sp)
	mvs.b %d1,%d1
	move.l %d1,-(%sp)
	mov3q.l #1,-(%sp)
	jsr pj_push
	lea (12,%sp),%sp
.L2878:
	rts
	.size	pj_save, .-pj_save
	.align	2
	.globl	pj_activate
	.type	pj_activate, @function
pj_activate:
	move.l 4(%sp),%d0
	tst.l %d0
	jlt .L2880
	move.l #1074457822,%d1
	cmp.l 8(%sp),%d1
	jne .L2880
	move.l #1074479198,%d1
	cmp.l 12(%sp),%d1
	jne .L2880
	move.l %d0,12(%sp)
	moveq #10,%d0
	mov3q.l #-1,8(%sp)
	move.l %d0,4(%sp)
	jra pj_push
.L2880:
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
	jge .L2883
	moveq #127,%d0
.L2884:
	move.l %d0,-(%sp)
	pea 65.w
	jsr pj_push
	lea (12,%sp),%sp
	rts
.L2883:
	tst.l %d0
	jge .L2884
	clr.l %d0
	jra .L2884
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
	.text
	.type	CSWTCH.600, @object
	.size	CSWTCH.600, 7
CSWTCH.600:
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
	.type	CSWTCH.598, @object
	.size	CSWTCH.598, 40
CSWTCH.598:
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
	.type	CSWTCH.527, @object
	.size	CSWTCH.527, 6
CSWTCH.527:
	.byte	4
	.byte	5
	.byte	0
	.byte	3
	.byte	1
	.byte	2
	.zero	2
	.section	.bss,"aw",@nobits
	.align	4
	.type	pj, @object
	.size	pj, 188
pj:
	.zero	188
	.local	kd_t
	.comm	kd_t,4,2
	.local	kd_over
	.comm	kd_over,4,2
	.local	kd_drop
	.comm	kd_drop,4,2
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
.LC8:
	.string	"Tune"
.LC9:
	.string	"TUNE"
.LC10:
	.string	"Fine Tune"
.LC11:
	.string	"FINE"
.LC12:
	.string	"-"
.LC13:
	.string	"Play Mode"
.LC14:
	.string	"PLAY"
.LC15:
	.string	"Start"
.LC16:
	.string	"STRT"
.LC17:
	.string	"End"
.LC18:
	.string	"END"
.LC19:
	.string	"Loop"
.LC20:
	.string	"LOOP"
.LC21:
	.string	"Level"
.LC22:
	.string	"LEV"
	.text
	.align	2
	.type	cu_sap2k, @object
	.size	cu_sap2k, 128
cu_sap2k:
	.long	.LC8
	.long	.LC9
	.word	39
	.byte	0
	.byte	64
	.word	0
	.byte	4
	.byte	124
	.long	.LC10
	.long	.LC11
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC13
	.long	.LC14
	.word	410
	.byte	33
	.byte	0
	.word	265
	.zero	2
	.long	.LC15
	.long	.LC16
	.word	410
	.byte	0
	.byte	0
	.word	0
	.byte	0
	.byte	120
	.long	.LC17
	.long	.LC18
	.word	410
	.byte	0
	.byte	120
	.word	0
	.byte	0
	.byte	120
	.long	.LC19
	.long	.LC20
	.word	410
	.byte	19
	.byte	0
	.word	0
	.byte	0
	.byte	120
	.long	.LC21
	.long	.LC22
	.word	101
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.text
.LC23:
	.string	"CC 1 Value"
.LC24:
	.string	"VAL1"
.LC25:
	.string	"CC 2 Value"
.LC26:
	.string	"VAL2"
.LC27:
	.string	"CC 3 Value"
.LC28:
	.string	"VAL3"
.LC29:
	.string	"CC 4 Value"
.LC30:
	.string	"VAL4"
.LC31:
	.string	"CC 1 Select"
.LC32:
	.string	"SEL1"
.LC33:
	.string	"CC 2 Select"
.LC34:
	.string	"SEL2"
.LC35:
	.string	"CC 3 Select"
.LC36:
	.string	"SEL3"
.LC37:
	.string	"CC 4 Select"
.LC38:
	.string	"SEL4"
	.text
	.align	2
	.type	cu_mip2k, @object
	.size	cu_mip2k, 128
cu_mip2k:
	.long	.LC23
	.long	.LC24
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC25
	.long	.LC26
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC27
	.long	.LC28
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC29
	.long	.LC30
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC31
	.long	.LC32
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.long	.LC33
	.long	.LC34
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.long	.LC35
	.long	.LC36
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.long	.LC37
	.long	.LC38
	.word	410
	.byte	32
	.byte	0
	.word	0
	.zero	2
	.text
.LC39:
	.string	"Destination"
.LC40:
	.string	"DST"
.LC41:
	.string	"Channel"
.LC42:
	.string	"CHAN"
.LC43:
	.string	"Bank"
.LC44:
	.string	"BANK"
.LC45:
	.string	"Sub Bank"
.LC46:
	.string	"SBNK"
.LC47:
	.string	"Program"
.LC48:
	.string	"PROG"
.LC49:
	.string	"Pitch Bend"
.LC50:
	.string	"PB"
.LC51:
	.string	"Aftertouch"
.LC52:
	.string	"AT"
.LC53:
	.string	"Mod Wheel"
.LC54:
	.string	"MW"
	.text
	.align	2
	.type	cu_mik, @object
	.size	cu_mik, 128
cu_mik:
	.long	.LC39
	.long	.LC40
	.word	410
	.byte	27
	.byte	32
	.word	260
	.zero	2
	.long	.LC41
	.long	.LC42
	.word	410
	.byte	28
	.byte	0
	.word	272
	.zero	2
	.long	.LC43
	.long	.LC44
	.word	410
	.byte	30
	.byte	0
	.word	0
	.zero	2
	.long	.LC45
	.long	.LC46
	.word	410
	.byte	30
	.byte	0
	.word	0
	.zero	2
	.long	.LC47
	.long	.LC48
	.word	410
	.byte	19
	.byte	0
	.word	0
	.zero	2
	.long	.LC49
	.long	.LC50
	.word	410
	.byte	29
	.byte	0
	.word	0
	.zero	2
	.long	.LC51
	.long	.LC52
	.word	410
	.byte	31
	.byte	0
	.word	0
	.zero	2
	.long	.LC53
	.long	.LC54
	.word	410
	.byte	31
	.byte	0
	.word	0
	.zero	2
	.text
.LC55:
	.string	"Stutter"
.LC56:
	.string	"STUT"
.LC57:
	.string	"Stutter Len"
.LC58:
	.string	"SLEN"
.LC59:
	.string	"Tape"
.LC60:
	.string	"TAPE"
.LC61:
	.string	"Tape Time"
.LC62:
	.string	"TTIM"
.LC63:
	.string	"Attack"
.LC64:
	.string	"ATK"
.LC65:
	.string	"Decay"
.LC66:
	.string	"DEC"
.LC67:
	.string	"Direction"
.LC68:
	.string	"DIR"
	.text
	.align	2
	.type	cu_cpp2k, @object
	.size	cu_cpp2k, 128
cu_cpp2k:
	.long	.LC55
	.long	.LC56
	.word	410
	.byte	20
	.byte	0
	.word	272
	.zero	2
	.long	.LC57
	.long	.LC58
	.word	410
	.byte	25
	.byte	0
	.word	0
	.zero	2
	.long	.LC59
	.long	.LC60
	.word	410
	.byte	22
	.byte	0
	.word	260
	.zero	2
	.long	.LC61
	.long	.LC62
	.word	410
	.byte	25
	.byte	0
	.word	0
	.zero	2
	.long	.LC63
	.long	.LC64
	.word	410
	.byte	25
	.byte	0
	.word	0
	.zero	2
	.long	.LC65
	.long	.LC66
	.word	410
	.byte	26
	.byte	0
	.word	0
	.zero	2
	.long	.LC67
	.long	.LC68
	.word	410
	.byte	23
	.byte	0
	.word	259
	.zero	2
	.long	.LC19
	.long	.LC20
	.word	410
	.byte	24
	.byte	0
	.word	260
	.zero	2
	.text
.LC69:
	.string	"Sample"
.LC70:
	.string	"SRC"
.LC71:
	.string	"Slice"
.LC72:
	.string	"SLC"
.LC73:
	.string	"Morph"
.LC74:
	.string	"MRPH"
.LC75:
	.string	"Shuffle Seed"
.LC76:
	.string	"SEED"
.LC77:
	.string	"Neighbour"
.LC78:
	.string	"NBR"
.LC79:
	.string	"Velocity"
.LC80:
	.string	"VEL"
	.text
	.align	2
	.type	cu_cpk, @object
	.size	cu_cpk, 128
cu_cpk:
	.long	.LC69
	.long	.LC70
	.word	410
	.byte	9
	.byte	10
	.word	2944
	.zero	2
	.long	.LC71
	.long	.LC72
	.word	410
	.byte	16
	.byte	0
	.word	320
	.zero	2
	.long	.LC8
	.long	.LC9
	.word	40
	.byte	17
	.byte	64
	.word	0
	.zero	2
	.long	.LC73
	.long	.LC74
	.word	410
	.byte	18
	.byte	0
	.word	0
	.zero	2
	.long	.LC75
	.long	.LC76
	.word	410
	.byte	19
	.byte	0
	.word	0
	.zero	2
	.long	.LC77
	.long	.LC78
	.word	410
	.byte	18
	.byte	0
	.word	0
	.zero	2
	.long	.LC79
	.long	.LC80
	.word	410
	.byte	18
	.byte	64
	.word	0
	.zero	2
	.long	.LC21
	.long	.LC22
	.word	101
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.text
.LC81:
	.string	"Release"
.LC82:
	.string	"REL"
	.text
	.align	2
	.type	cu_lip2k, @object
	.size	cu_lip2k, 128
cu_lip2k:
	.long	.LC81
	.long	.LC82
	.word	410
	.byte	0
	.byte	77
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC12
	.long	.LC12
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.text
.LC83:
	.string	"Input"
.LC84:
	.string	"INPT"
.LC85:
	.string	"Gain"
.LC86:
	.string	"GAIN"
.LC87:
	.string	"Gate"
.LC88:
	.string	"GATE"
.LC89:
	.string	"Hold"
.LC90:
	.string	"HOLD"
.LC91:
	.string	"Monitor"
.LC92:
	.string	"MON"
.LC93:
	.string	"Sustain"
.LC94:
	.string	"SUS"
	.text
	.align	2
	.type	cu_lik, @object
	.size	cu_lik, 128
cu_lik:
	.long	.LC83
	.long	.LC84
	.word	410
	.byte	13
	.byte	80
	.word	260
	.zero	2
	.long	.LC85
	.long	.LC86
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC87
	.long	.LC88
	.word	101
	.byte	15
	.byte	0
	.word	0
	.zero	2
	.long	.LC89
	.long	.LC90
	.word	410
	.byte	0
	.byte	28
	.word	0
	.zero	2
	.long	.LC91
	.long	.LC92
	.word	410
	.byte	14
	.byte	0
	.word	258
	.zero	2
	.long	.LC63
	.long	.LC64
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC65
	.long	.LC66
	.word	410
	.byte	0
	.byte	77
	.word	0
	.zero	2
	.long	.LC93
	.long	.LC94
	.word	101
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.text
.LC95:
	.string	"Hold/Freeze"
.LC96:
	.string	"Animate"
.LC97:
	.string	"ANIM"
.LC98:
	.string	"Chord"
.LC99:
	.string	"CHD"
.LC100:
	.string	"Inversion"
.LC101:
	.string	"INV"
.LC102:
	.string	"Spread"
.LC103:
	.string	"SPR"
.LC104:
	.string	"Voices"
.LC105:
	.string	"VOI"
	.text
	.align	2
	.type	cu_grp2k, @object
	.size	cu_grp2k, 128
cu_grp2k:
	.long	.LC63
	.long	.LC64
	.word	410
	.byte	0
	.byte	10
	.word	0
	.zero	2
	.long	.LC81
	.long	.LC82
	.word	410
	.byte	0
	.byte	60
	.word	0
	.zero	2
	.long	.LC95
	.long	.LC90
	.word	410
	.byte	10
	.byte	0
	.word	0
	.zero	2
	.long	.LC96
	.long	.LC97
	.word	410
	.byte	11
	.byte	0
	.word	0
	.zero	2
	.long	.LC98
	.long	.LC99
	.word	410
	.byte	3
	.byte	0
	.word	1552
	.zero	2
	.long	.LC100
	.long	.LC101
	.word	410
	.byte	4
	.byte	0
	.word	1540
	.zero	2
	.long	.LC102
	.long	.LC103
	.word	410
	.byte	5
	.byte	0
	.word	1539
	.zero	2
	.long	.LC104
	.long	.LC105
	.word	410
	.byte	6
	.byte	0
	.word	1543
	.zero	2
	.text
.LC106:
	.string	"Source"
.LC107:
	.string	"Position"
.LC108:
	.string	"POS"
.LC109:
	.string	"Spray"
.LC110:
	.string	"SPRY"
.LC111:
	.string	"Grain Size"
.LC112:
	.string	"SIZE"
.LC113:
	.string	"Density"
.LC114:
	.string	"DENS"
.LC115:
	.string	"Pitch Rand"
.LC116:
	.string	"PRND"
.LC117:
	.string	"Reverse"
.LC118:
	.string	"REV"
.LC119:
	.string	"WIN"
	.text
	.align	2
	.type	cu_grk, @object
	.size	cu_grk, 128
cu_grk:
	.long	.LC106
	.long	.LC70
	.word	410
	.byte	9
	.byte	10
	.word	2944
	.zero	2
	.long	.LC107
	.long	.LC108
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC109
	.long	.LC110
	.word	410
	.byte	0
	.byte	20
	.word	0
	.zero	2
	.long	.LC111
	.long	.LC112
	.word	410
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC113
	.long	.LC114
	.word	410
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC115
	.long	.LC116
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC117
	.long	.LC118
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC5
	.long	.LC119
	.word	410
	.byte	8
	.byte	0
	.word	260
	.zero	2
	.text
.LC120:
	.string	"Env>Pos"
.LC121:
	.string	"ENV"
.LC122:
	.string	"Table B"
.LC123:
	.string	"TBLB"
.LC124:
	.string	"Position B"
.LC125:
	.string	"POSB"
.LC126:
	.string	"Mix A-B"
.LC127:
	.string	"MIX"
.LC128:
	.string	"Filter Type"
.LC129:
	.string	"FTYP"
	.text
	.align	2
	.type	cu_wtp2k, @object
	.size	cu_wtp2k, 128
cu_wtp2k:
	.long	.LC63
	.long	.LC64
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC65
	.long	.LC66
	.word	410
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC93
	.long	.LC94
	.word	410
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.long	.LC120
	.long	.LC121
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC122
	.long	.LC123
	.word	410
	.byte	12
	.byte	0
	.word	2944
	.zero	2
	.long	.LC124
	.long	.LC125
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC126
	.long	.LC127
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC128
	.long	.LC129
	.word	410
	.byte	34
	.byte	0
	.word	264
	.zero	2
	.text
.LC130:
	.string	"Table"
.LC131:
	.string	"TBL"
.LC132:
	.string	"Warp"
.LC133:
	.string	"WARP"
.LC134:
	.string	"Amount"
.LC135:
	.string	"AMT"
.LC136:
	.string	"Unison"
.LC137:
	.string	"UNI"
.LC138:
	.string	"Sub Osc"
.LC139:
	.string	"SUB"
.LC140:
	.string	"Cutoff"
.LC141:
	.string	"CUT"
.LC142:
	.string	"Resonance"
.LC143:
	.string	"RES"
	.text
	.align	2
	.type	cu_wtk, @object
	.size	cu_wtk, 128
cu_wtk:
	.long	.LC130
	.long	.LC131
	.word	410
	.byte	12
	.byte	1
	.word	2944
	.zero	2
	.long	.LC107
	.long	.LC108
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC132
	.long	.LC133
	.word	410
	.byte	7
	.byte	0
	.word	265
	.zero	2
	.long	.LC134
	.long	.LC135
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC136
	.long	.LC137
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC138
	.long	.LC139
	.word	101
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC140
	.long	.LC141
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC142
	.long	.LC143
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.align	2
	.type	cu_p2k, @object
	.size	cu_p2k, 128
cu_p2k:
	.long	.LC8
	.long	.LC9
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC10
	.long	.LC11
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC15
	.long	.LC16
	.word	410
	.byte	0
	.byte	0
	.word	0
	.zero	2
	.long	.LC19
	.long	.LC20
	.word	410
	.byte	2
	.byte	0
	.word	259
	.zero	2
	.long	.LC98
	.long	.LC99
	.word	410
	.byte	3
	.byte	0
	.word	1552
	.zero	2
	.long	.LC100
	.long	.LC101
	.word	410
	.byte	4
	.byte	0
	.word	1540
	.zero	2
	.long	.LC102
	.long	.LC103
	.word	410
	.byte	5
	.byte	0
	.word	1539
	.zero	2
	.long	.LC104
	.long	.LC105
	.word	410
	.byte	6
	.byte	0
	.word	1543
	.zero	2
	.text
.LC144:
	.string	"Instrument"
.LC145:
	.string	"INST"
.LC146:
	.string	"Release Trig"
.LC147:
	.string	"RTRG"
	.text
	.align	2
	.type	cu_srck, @object
	.size	cu_srck, 128
cu_srck:
	.long	.LC144
	.long	.LC145
	.word	410
	.byte	12
	.byte	0
	.word	2944
	.zero	2
	.long	.LC79
	.long	.LC80
	.word	410
	.byte	0
	.byte	127
	.word	0
	.zero	2
	.long	.LC21
	.long	.LC22
	.word	101
	.byte	0
	.byte	100
	.word	0
	.zero	2
	.long	.LC146
	.long	.LC147
	.word	410
	.byte	1
	.byte	0
	.word	258
	.zero	2
	.long	.LC63
	.long	.LC64
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC65
	.long	.LC66
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC93
	.long	.LC94
	.word	40
	.byte	0
	.byte	64
	.word	0
	.zero	2
	.long	.LC81
	.long	.LC82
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
	.local	shp
	.comm	shp,16,1
	.local	ovp_col
	.comm	ovp_col,4,1
	.local	ovp_on
	.comm	ovp_on,1,1
	.local	led_again
	.comm	led_again,4,2
	.text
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
	.local	ov_list
	.comm	ov_list,4,2
	.local	ov_n
	.comm	ov_n,4,2
	.local	ov_is
	.comm	ov_is,4,2
	.local	ov_vt
	.comm	ov_vt,4,2
	.text
.LC148:
	.string	"SoundBrowser"
.LC149:
	.string	"KitBrowserView"
.LC150:
	.string	"SongBrowserView"
.LC151:
	.string	"NameView"
.LC152:
	.string	"TapTempoView"
.LC153:
	.string	"ProjectManager"
.LC154:
	.string	"SoundManager"
.LC155:
	.string	"SampleManager"
.LC156:
	.string	"SongEditView"
.LC157:
	.string	"SoundSlotListView"
.LC158:
	.string	"SampleListView"
.LC159:
	.string	"TwoColumnMenu"
.LC160:
	.string	"SceneEditView"
.LC161:
	.string	"PerformanceEditView"
	.text
	.align	2
	.type	ov_names, @object
	.size	ov_names, 56
ov_names:
	.long	.LC148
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
	.size	sv, 152
sv:
	.zero	152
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
	.align	4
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
	.local	pg_req
	.comm	pg_req,4,1
	.local	pg_gen
	.comm	pg_gen,4,4
	.align	4
	.type	ed, @object
	.size	ed, 392
ed:
	.zero	392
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
	.size	sq, 556
sq:
	.zero	556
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
	.comm	st,1112,4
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
	.ident	"GCC: (GNU) 16.2.0"
