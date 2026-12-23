| Mod 0021 - external voice machines (PLAITS, DAISYSP) reporting trigs and P1..P16 over USB.
| GENERATED from ext.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os, EXT_SLOTS=1 and 0); edit ext.c.
	.ifne P_SLOTS
#NO_APP
	.file	"ext.c"
	.text
#APP
	.section .ext4,"ax",@progbits
	.globl	ext_page_record_id
	.align	2
ext_page_record_id:
	move.l	12(%sp),-(%sp)
	move.l	4(%sp),-(%sp)
	move.l	16(%sp),-(%sp)
	jsr	ext_page_record_k
	lea	16(%sp),%sp
	rts
	.text

	.globl us_off_tgen
.set us_off_tgen, 40
.globl us_off_layer
.set us_off_layer, 53
.globl us_off_ch
.set us_off_ch, 63
.globl us_off_wb
.set us_off_wb, 36
.globl us_wb_pslot
.set us_wb_pslot, 3
.globl us_wb_pgen
.set us_wb_pgen, 22
.globl us_wb_size
.set us_wb_size, 28
.globl us_off_en
.set us_off_en, 500

	  .section .us3,"ax"
  .globl us_src_table
  .align 2
us_src_table:
  move.l 4(%sp),%d0
  lea us,%a1
  move.l (%a1,%d0.l*4),%a1
  move.l %d0,%d1
  lsl.l #3,%d1
  add.l #334,%d1
  mulu.w #36,%d0
  add.l #0x40287ccc+36*35,%d0
  move.l %d0,%a0
  tst.l %a1
  jeq 2f
  moveq #1,%d0
  cmp.b 1(%a1),%d0
  jne 3f
  lea 36(%a1),%a1
  jra 2f
3: sub.l %a1,%a1
2: moveq #8,%d0
1: move.l %d1,(%a0)
  tst.l %a1
  jeq 4f
  tst.b (%a1)
  jeq 6f
  tst.b 8(%a1)
  jne 5f
6: clr.l (%a0)
5: lea 28(%a1),%a1
4: addq.l #4,%a0
  addq.l #1,%d1
  subq.l #1,%d0
  jne 1b
  rts

	  .section .us4,"ax"
  .globl us_menu_thunk
us_menu_thunk:
  movel %sp@(132),%sp@-
  jsr us_menu_add
  addql #4,%sp
  lea %sp@(128),%sp
  rts
  .globl us_label_1
us_label_1: moveq #0,%d0
  bras us_label
  moveq #1,%d0
  bras us_label
  moveq #2,%d0
  bras us_label
  moveq #3,%d0
  bras us_label
  moveq #4,%d0
us_label:
  link %fp,#-4
  movel %a2,%sp@-
  movel %a0,%a2
  movel %d0,%sp@-
  jsr us_label_text
  addql #4,%sp
  pea %fp@(-1)
  movel %d0,%sp@-
  movel %a2,%sp@-
  jsr 0x401bcd4c
  lea %sp@(12),%sp
  movel %a2,%d0
  movel %sp@+,%a2
  unlk %fp
  rts
  .globl us_action_1
us_action_1: moveq #0,%d0
  bras us_action
  moveq #1,%d0
  bras us_action
  moveq #2,%d0
  bras us_action
  moveq #3,%d0
  bras us_action
  moveq #4,%d0
us_action:
  moveal %sp@(4),%a0
  moveal %a0@,%a0
  movel %d0,%sp@-
  movel %a0@,%sp@-
  jsr us_menu_action
  addql #8,%sp
  rts
  .globl us_icon
us_icon:
  rts
  .globl us_close_thunk
us_close_thunk:
  moveq #0,%d0
  moveb %d2,%d0
  movel %d0,%sp@-
  jsr us_confirm
  addql #4,%sp
  moveal %fp@(8),%a2
  movel %a2,%sp@-
  jmp 0x400dea94
  .section .us5,"ax"
  .globl us_prev_thunk
us_prev_thunk:
  movel %d2,%sp@-
  jsr 0x400bd14e
  movel %sp@(64),%sp@-
  movel %d3,%sp@-
  jsr us_step
  addql #8,%sp
  jmp 0x400bee46
  .globl us_open_thunk
us_open_thunk:
  clrb us+us_off_ch
  jmp 0x400def0a
  .globl us_load_thunk
us_load_thunk:
  jsr us_loaded
  lea %sp@(-12),%sp
  moveal %sp@(16),%a1
  jmp 0x4011f6c4

	.pushsection	.us7,"ax",@progbits
	.align	2
sp_sounds:
	lea	-28(%sp),%sp
	movem.l	%d2-%d5/%a2-%a4,(%sp)
	move.l	%d1,%d5
	lea	12(%a0),%a2
1:	mvz.b	0x68(%a1),%d0
	moveq	#-35,%d1
	add.l	%d1,%d0
	moveq	#4,%d1
	cmp.l	%d1,%d0
	bhi.s	9f
	mvz.b	0x7a(%a1),%d2
	mvz.b	0x77(%a1),%d1
	moveq	#0x3f,%d3
	and.l	%d3,%d1
	move.l	%d1,%d3
	or.l	%d2,%d3
	beq.s	9f
	add.l	%d1,%d1
	move.l	%d2,%d3
	lsr.l	#7,%d3
	or.l	%d3,%d1
	addq.l	#1,%d0
	lsl.l	#8,%d0
	or.l	%d1,%d0
	lsl.l	#8,%d0
	moveq	#0x7f,%d3
	and.l	%d3,%d2
	or.l	%d2,%d0
	lsl.l	#8,%d0
	mvz.b	11(%a0),%d3
	move.l	%a2,%a3
	moveq	#0,%d4
2:	cmp.l	%d3,%d4
	bcc.s	4f
	move.l	(%a3),%d1
	cmp.l	%d0,%d1
	bcc.s	3f
	addq.l	#4,%a3
	addq.l	#1,%d4
	bra.s	2b
3:	eor.l	%d0,%d1
	lsr.l	#8,%d1
	bne.s	4f
	mvz.b	3(%a3),%d2
	moveq	#127,%d1
	cmp.l	%d1,%d2
	bcc.s	9f
	addq.l	#1,(%a3)
	bra.s	9f
4:	moveq	#16,%d1
	cmp.l	%d1,%d3
	bne.s	5f
	moveq	#1,%d1
	move.b	%d1,10(%a0)
	bra.s	9f
5:	lea	(%a2,%d3.l*4),%a4
6:	cmp.l	%a3,%a4
	bls.s	7f
	move.l	-(%a4),4(%a4)
	bra.s	6b
7:	addq.l	#1,%d0
	move.l	%d0,(%a3)
	addq.l	#1,%d3
	move.b	%d3,11(%a0)
9:	lea	152(%a1),%a1
	subq.l	#1,%d5
	bne.w	1b
	movem.l	(%sp),%d2-%d5/%a2-%a4
	lea	28(%sp),%sp
	rts
	.globl	sp_tick
sp_tick:
	lea	-96(%sp),%sp
	movem.l	%d2-%d3/%a2-%a3,80(%sp)
	lea	sp,%a2
	mvz.b	us+64,%d0
	lea	0x407c89d3,%a0
	moveq	#16,%d2
1:	mvz.b	(%a0)+,%d1
	beq.s	2f
	moveq	#31,%d3
	muls.l	%d3,%d0
	add.l	%d1,%d0
	subq.l	#1,%d2
	bne.s	1b
2:	cmp.l	(%a2),%d0
	beq.s	3f
	move.l	%d0,(%a2)
	moveq	#10,%d0
	move.b	%d0,8(%a2)
	moveq	#5,%d0
	move.b	%d0,10(%a2)
	bra.w	9f
3:	mvz.b	8(%a2),%d0
	beq.s	4f
	subq.l	#1,%d0
	move.b	%d0,8(%a2)
	bne.w	9f
4:	moveq	#20,%d0
	move.b	%d0,8(%a2)
	clr.w	10(%sp)
	move.l	%sp,%a0
	lea	0x4125590d,%a3
	moveq	#64,%d3
	add.l	%d3,%d3
5:	move.l	%a3,%a1
	moveq	#12,%d1
	bsr	sp_sounds
	lea	2531(%a3),%a3
	subq.l	#1,%d3
	bne.s	5b
	lea	0x41313c47,%a1
	moveq	#64,%d1
	add.l	%d1,%d1
	bsr	sp_sounds
	mvz.b	10(%sp),%d0
	addq.l	#1,%d0
	mvz.b	11(%sp),%d2
	lea	12(%sp),%a0
	move.l	%d2,%d3
	beq.s	6f
5:	moveq	#31,%d1
	muls.l	%d1,%d0
	add.l	(%a0)+,%d0
	subq.l	#1,%d3
	bne.s	5b
6:	cmp.l	4(%a2),%d0
	beq.s	7f
	move.l	%d0,4(%a2)
	mvz.b	9(%a2),%d0
	addq.l	#1,%d0
	moveq	#0x7f,%d1
	and.l	%d1,%d0
	move.b	%d0,9(%a2)
	moveq	#5,%d0
	move.b	%d0,10(%a2)
7:	mvz.b	10(%a2),%d0
	moveq	#5,%d1
	cmp.l	%d1,%d0
	bcc.s	8f
	addq.l	#1,%d0
	move.b	%d0,10(%a2)
	cmp.l	%d1,%d0
	bcs.w	9f
8:
	moveq	#4,%d0
	move.b	%d0,8(%a2)
	jsr	ext_ui_lock
	tst.l	%d0
	bne.s	12f
	moveq	#1,%d0
	cmp.l	rui_quiet,%d0
	beq.s	13f
	moveq	#1,%d0
	cmp.l	0x413db254,%d0
	beq.s	9f
13:	moveq	#20,%d0
	move.b	%d0,8(%a2)
	bra.s	9f
12:
	move.l	0x413db258,%d0
	cmp.l	#3891,%d0
	bhi.s	10f
	pea	8.w
	jsr	usb_free
	addq.l	#4,%sp
	tst.l	%d0
	bne.s	11f
10:	jsr	0x40002924
	bra.s	9f
11:	moveq	#-16,%d0
	move.l	%d0,(%sp)
	move.l	#0x7d525425,%d0
	move.l	%d0,4(%sp)
	moveq	#1,%d0
	move.b	%d0,8(%sp)
	move.b	9(%a2),9(%sp)
	move.l	%d2,%d0
	lsl.l	#2,%d0
	lea	12(%sp),%a0
	moveq	#-9,%d1
	move.b	%d1,(%a0,%d0.l)
	moveq	#10,%d1
	add.l	%d1,%d0
	move.l	%d0,-(%sp)
	pea	7(%sp)
	jsr	us_assign_send
	addq.l	#8,%sp
	clr.w	10(%a2)
	moveq	#20,%d0
	move.b	%d0,8(%a2)
9:	movem.l	80(%sp),%d2-%d3/%a2-%a3
	lea	96(%sp),%sp
	rts
	.popsection

#NO_APP
	.section	.ext2,"ax",@progbits
	.align	2
	.globl	ext_engine_text
	.type	ext_engine_text, @function
ext_engine_text:
	move.l 8(%sp),%d1
	move.l %d1,%d0
	lsl.l #4,%d0
	move.l 12(%sp),%a0
	add.l %d1,%d0
	moveq #15,%d1
	asr.l %d1,%d0
	moveq #16,%d1
	cmp.l %d0,%d1
	jge .L2
	moveq #16,%d0
.L3:
	mvz.w %d0,%d0
	move.l %a0,4(%sp)
	lsl.l #3,%d0
	add.l #ext_engine_names,%d0
	move.l %d0,12(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,8(%sp)
	jmp 1074365954
.L2:
	tst.l %d0
	jge .L3
	clr.l %d0
	jra .L3
	.size	ext_engine_text, .-ext_engine_text
	.align	2
	.type	copy_desc, @function
copy_desc:
	move.l %a2,-(%sp)
	moveq #84,%d1
	move.l 8(%sp),%d0
	sub.l %a0,%a0
	muls.l %d1,%d0
	move.l %d0,%a1
	add.l #1100630152,%a1
	move.w 14(%sp),%d0
	mulu.w #84,%d0
	add.l #1100630152,%d0
.L5:
	lea (%a0,%d0.l),%a2
	moveq #84,%d1
	move.l (%a2),(%a1,%a0.l)
	addq.l #4,%a0
	cmp.l %a0,%d1
	jne .L5
	move.l (%sp)+,%a2
	rts
	.size	copy_desc, .-copy_desc
	.section	.ext5,"ax",@progbits
	.align	2
	.globl	dsp_engine_text
	.type	dsp_engine_text, @function
dsp_engine_text:
	move.l %d2,-(%sp)
	moveq #15,%d2
	move.l 12(%sp),%a0
	move.l 16(%sp),%d1
	lea (%a0,%a0.l*2),%a0
	move.l %a0,%d0
	asr.l %d2,%d0
	mov3q.l #2,%d2
	cmp.l %d0,%d2
	jge .L8
	mov3q.l #2,%d0
.L9:
	mvz.w %d0,%d0
	move.l %d1,8(%sp)
	lsl.l #3,%d0
	add.l #dsp_engine_names,%d0
	move.l %d0,16(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	jmp 1074365954
.L8:
	tst.l %d0
	jge .L9
	clr.l %d0
	jra .L9
	.size	dsp_engine_text, .-dsp_engine_text
	.align	2
	.globl	dsp_input_text
	.type	dsp_input_text, @function
dsp_input_text:
	move.l %d2,-(%sp)
	moveq #11,%d2
	move.l 12(%sp),%d0
	move.l 16(%sp),%d1
	muls.l %d2,%d0
	moveq #15,%d2
	asr.l %d2,%d0
	moveq #10,%d2
	cmp.l %d0,%d2
	jge .L11
	moveq #10,%d0
.L12:
	mulu.w #6,%d0
	move.l %d1,8(%sp)
	add.l #dsp_input_names,%d0
	move.l %d0,16(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	jmp 1074365954
.L11:
	tst.l %d0
	jge .L12
	clr.l %d0
	jra .L12
	.size	dsp_input_text, .-dsp_input_text
	.section	.ext4,"ax",@progbits
	.align	2
	.type	ext_view_machine, @function
ext_view_machine:
	move.l %a2,-(%sp)
	move.l 8(%sp),%a2
	move.l (%a2),%a0
	move.l %a2,-(%sp)
	move.l 144(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	tst.l %d0
	jge .L14
	move.l 116(%a2),-(%sp)
	jsr 1074489554
	move.l %d0,-(%sp)
	move.l 120(%a2),-(%sp)
	jsr 1074423646
	lea (12,%sp),%sp
.L15:
	move.l %d0,8(%sp)
	move.l (%sp)+,%a2
	jmp 1074514544
.L14:
	move.l %d0,-(%sp)
	move.l 104(%a2),-(%sp)
	jsr 1074455700
	addq.l #8,%sp
	jra .L15
	.size	ext_view_machine, .-ext_view_machine
	.section	.extd,"ax",@progbits
	.align	2
	.type	dd_name_knobs, @function
dd_name_knobs:
	move.w 6(%sp),%d0
	move.l #1075595396,%a0
	mulu.w #7,%d0
	move.l %d0,%a1
	add.l #dd_label,%a1
.L17:
	mvz.b (%a1)+,%d0
	lea (52,%a0),%a0
	mulu.w #5,%d0
	add.l #dd_pool,%d0
	move.l %d0,-4(%a0)
	move.l %d0,-12(%a0)
	cmp.l #1075595760,%a0
	jne .L17
	rts
	.size	dd_name_knobs, .-dd_name_knobs
	.align	2
	.globl	dd_engine_text
	.type	dd_engine_text, @function
dd_engine_text:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	move.l 20(%sp),%d0
	move.l 16(%sp),%d2
	move.l %d0,4(%sp)
	moveq #11,%d0
	muls.l %d0,%d2
	moveq #15,%d0
	asr.l %d0,%d2
	moveq #10,%d0
	cmp.l %d2,%d0
	jge .L20
	moveq #10,%d2
.L21:
	move.l %d2,-(%sp)
	jsr dd_name_knobs
	mulu.w #7,%d2
	addq.l #4,%sp
	move.l #ext_fmt_s,%d0
	move.l %d0,16(%sp)
	move.l 4(%sp),%d0
	add.l #dd_names,%d2
	move.l %d2,20(%sp)
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	addq.l #4,%sp
	jmp 1074365954
.L20:
	tst.l %d2
	jge .L21
	clr.l %d2
	jra .L21
	.size	dd_engine_text, .-dd_engine_text
	.section	.ext7,"ax",@progbits
	.align	2
	.globl	dsp_out_text
	.type	dsp_out_text, @function
dsp_out_text:
	move.w #16383,%a0
	move.l 12(%sp),%d1
	cmp.l 8(%sp),%a0
	slt %d0
	neg.l %d0
	tst.b %d0
	jeq .L23
	mov3q.l #6,%d0
.L24:
	add.l #dsp_out_names,%d0
	move.l %d0,12(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,8(%sp)
	move.l %d1,4(%sp)
	jmp 1074365954
.L23:
	clr.l %d0
	jra .L24
	.size	dsp_out_text, .-dsp_out_text
	.section	.exto,"ax",@progbits
	.align	2
	.type	mod_text, @function
mod_text:
	lea (-16,%sp),%sp
	move.l 24(%sp),%d1
	move.l %d1,%d0
	lsl.l #3,%d0
	movem.l #3084,(%sp)
	move.l 28(%sp),%a0
	mov3q.l #6,%d3
	sub.l %d1,%d0
	moveq #15,%d1
	asr.l %d1,%d0
	cmp.l %d0,%d3
	jge .L26
	mov3q.l #6,%d0
.L27:
	move.l %d0,%a3
	moveq #10,%d3
	lea (%a3,%d0.l*2),%a1
	lea mod_label,%a2
	move.b (%a1,%a2.l),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L31
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #2,%d1
	add.l #mod_pool,%d1
.L28:
	move.l %d1,1075598252
	moveq #10,%d3
	move.l %d1,1075598244
	move.b 1(%a2,%a1.l),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L32
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #2,%d1
	add.l #mod_pool,%d1
.L29:
	move.l %d1,1075598304
	moveq #10,%d3
	move.l %d1,1075598296
	move.b 2(%a2,%a1.l),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L33
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #2,%d1
	add.l #mod_pool,%d1
.L30:
	move.l %d1,1075598356
	move.l %d1,1075598348
	lea ext_fmt_s,%a3
	move.l %a3,24(%sp)
	mulu.w #6,%d0
	move.l %a0,20(%sp)
	movem.l (%sp),#3084
	add.l #mod_names,%d0
	move.l %d0,28(%sp)
	lea (16,%sp),%sp
	jmp 1074365954
.L26:
	tst.l %d0
	jge .L27
	clr.l %d0
	jra .L27
.L31:
	move.l #jn_empty,%d1
	jra .L28
.L32:
	move.l #jn_empty,%d1
	jra .L29
.L33:
	move.l #jn_empty,%d1
	jra .L30
	.size	mod_text, .-mod_text
	.section	.extx,"ax",@progbits
	.align	2
	.type	us_copy, @function
us_copy:
	move.l %a2,-(%sp)
	move.l 8(%sp),%a0
	clr.l %d0
	move.l 12(%sp),%a1
.L35:
	lea (%a1,%d0.l),%a2
	move.b (%a2),(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l 16(%sp),%d0
	jne .L35
	move.l (%sp)+,%a2
	rts
	.size	us_copy, .-us_copy
	.section	.extz,"ax",@progbits
	.align	2
	.type	us_zero, @function
us_zero:
	move.l 4(%sp),%a0
	clr.l %d0
.L38:
	clr.b %d1
	move.b %d1,(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l 8(%sp),%d0
	jne .L38
	rts
	.size	us_zero, .-us_zero
	.section	.exty,"ax",@progbits
	.align	2
	.type	us_text_in, @function
us_text_in:
	move.l 4(%sp),%a0
	clr.l %d0
	move.l 8(%sp),%a1
.L41:
	move.b (%a1,%d0.l),%d1
	jeq .L42
	move.b %d1,(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l 12(%sp),%d0
	jne .L41
.L42:
	clr.b %d1
	move.b %d1,(%a0,%d0.l)
	rts
	.size	us_text_in, .-us_text_in
	.section	.us1,"ax",@progbits
	.align	2
	.type	us_pool_text, @function
us_pool_text:
	tst.l 4(%sp)
	jne .L46
	pea us_off
.L57:
	pea ext_fmt_s
.L56:
	move.l 16(%sp),-(%sp)
	jsr 1074365954
	lea (12,%sp),%sp
	rts
.L46:
	move.l #1413763670,%d0
	cmp.l 1075550836.l,%d0
	jne .L48
	move.l #1075550844,%a0
	tst.l (%a0)
	jeq .L48
	move.l (%a0),%a0
	jsr (%a0)
	move.l %d0,%a0
	tst.l %d0
	jeq .L48
	move.w 6(%sp),%d1
	muls.w #18,%d1
	lea 4(%a0,%d1.l),%a0
	tst.b (%a0)
	jne .L49
	lea us_none,%a0
.L49:
	move.l %a0,-(%sp)
	jra .L57
.L48:
	move.l 4(%sp),-(%sp)
	pea us_fmt_d
	jra .L56
	.size	us_pool_text, .-us_pool_text
	.align	2
	.type	us_record, @function
us_record:
	lea (-12,%sp),%sp
	move.l 20(%sp),%d0
	movem.l #3076,(%sp)
	lea us,%a0
	move.l (%a0,%d0.l*4),%a2
	move.l 24(%sp),%d2
	tst.l %a2
	jeq .L59
	tst.b (%a2)
	jne .L60
.L61:
	sub.l %a2,%a2
.L59:
	move.l 16(%sp),%d0
	moveq #52,%d1
	muls.l %d1,%d0
	move.l %d0,%a3
	add.l #1075575064,%a3
	tst.l %a2
	jeq .L67
	move.b 1(%a2),%d0
	mov3q.l #3,%d1
	and.l %d1,%d0
.L62:
	lea us_look_rec,%a0
	mvs.w (%a0,%d0.l*2),%d0
	move.l %d0,-(%sp)
	move.l 20(%sp),-(%sp)
	jsr copy_desc
	move.l 24(%sp),%d0
	moveq #84,%d1
	lea (36,%sp),%a1
	addq.l #8,%sp
	move.l #1100630184,%a0
	muls.l %d1,%d0
	move.l (%a1),(%a0,%d0.l)
	tst.l %a2
	jeq .L63
	move.l %a2,%d0
	addq.l #8,%d0
.L64:
	move.l %d0,40(%a3)
	lea us_snames,%a0
	move.l 20(%sp),%d0
	lea (%a0,%d0.l*4),%a1
	move.l (%a1),44(%a3)
	tst.l %a2
	jeq .L65
	lea (21,%a2),%a0
	move.l %a0,48(%a3)
	mvz.b 4(%a2),%d0
	lsl.l #8,%d0
	move.l %d0,8(%a3)
	mvz.b 5(%a2),%d0
	lsl.l #8,%d0
	move.l %d0,12(%a3)
	mvz.b 6(%a2),%d0
	lsl.l #8,%d0
.L66:
	move.l %d0,16(%a3)
	movem.l (%sp),#3076
	lea (12,%sp),%sp
	rts
.L60:
	moveq #28,%d0
	muls.l %d2,%d0
	tst.b 36(%a2,%d0.l)
	jeq .L61
	move.w %d2,%d0
	mulu.w #28,%d0
	lea 36(%a2,%d0.l),%a2
	jra .L59
.L67:
	clr.l %d0
	jra .L62
.L63:
	mvz.w %d2,%d0
	lsl.l #2,%d0
	add.l #us_pn,%d0
	jra .L64
.L65:
	mvz.w %d2,%d2
	move.w #32512,%a1
	mvz.w #16384,%d0
	clr.l 8(%a3)
	lsl.l #2,%d2
	move.l %a1,12(%a3)
	add.l #us_pn,%d2
	move.l %d2,48(%a3)
	jra .L66
	.size	us_record, .-us_record
	.align	2
	.type	us_params, @function
us_params:
	move.l 4(%sp),%d0
	lea us,%a0
	move.l (%a0,%d0.l*4),%a0
	tst.l %a0
	jne .L72
.L74:
	clr.l %d0
.L71:
	rts
.L72:
	tst.b (%a0)
	jeq .L74
	mvz.b 1(%a0),%d0
	mov3q.l #1,%d1
	cmp.l %d0,%d1
	jne .L74
	move.b 2(%a0),%d0
	and.l %d1,%d0
	jra .L71
	.size	us_params, .-us_params
	.section	.us2,"ax",@progbits
	.align	2
	.type	us_meta_in, @function
us_meta_in:
	lea (-40,%sp),%sp
	mov3q.l #2,%d1
	movem.l #7420,(%sp)
	move.l 44(%sp),%a3
	move.l 48(%sp),%d2
	move.l us+32,%a2
	mvz.b 6(%a3),%d0
	move.l %d0,%d4
	add.l #-64,%d4
	cmp.l %d4,%d1
	jcc .L76
	tst.l %a2
	jeq .L75
	subq.l #1,%d0
	mov3q.l #4,%d3
	cmp.l %d0,%d3
	jcs .L75
.L89:
	move.b 3(%a2),%d5
	mvz.b %d5,%d1
	cmp.l #255,%d1
	jeq .L75
	mvz.b 8(%a3),%d3
	moveq #127,%d1
	cmp.l %d3,%d1
	jeq .L75
	move.b 7(%a3),%d1
	tst.l %d3
	jne .L79
	moveq #40,%d3
	cmp.l %d2,%d3
	jge .L75
	move.b 12(%a3),%d3
	mov3q.l #4,%d5
	subq.l #1,%d3
	mvz.b %d3,%d3
	cmp.l %d3,%d5
	jcs .L75
	addq.l #1,%d0
	move.b %d1,1(%a2)
	move.b %d0,(%a2)
	moveq #1,%d0
	lea us_text_in,%a4
	move.b 12(%a3),2(%a2)
	move.b %d1,4(%a2)
	move.b %d0,3(%a2)
	move.b 9(%a3),5(%a2)
	move.b 10(%a3),6(%a2)
	move.b 11(%a3),7(%a2)
	pea 10.w
	pea 13(%a3)
	pea 8(%a2)
	jsr (%a4)
	mov3q.l #4,-(%sp)
	pea 23(%a3)
	pea 19(%a2)
	jsr (%a4)
	pea 13.w
	pea 27(%a3)
	pea 24(%a2)
	jsr (%a4)
	lea (36,%sp),%sp
	moveq #42,%d1
	cmp.l %d2,%d1
	jge .L91
	mvz.b 40(%a3),%d0
	move.b 41(%a3),%d1
	moveq #127,%d2
	lsl.l #7,%d0
	and.l %d2,%d1
	and.l #16256,%d0
	or.l %d1,%d0
.L80:
	move.w %d0,38(%a2)
	mov3q.l #2,%d3
	cmp.l %d4,%d3
	jcs .L81
	mvz.b 6(%a3),%d0
	add.l #-64,%d0
	move.w %d0,38(%a2)
.L81:
	move.l %a2,%d0
	add.l #488,%d0
	lea (40,%a2),%a0
.L82:
	clr.b (%a0)
	lea (28,%a0),%a0
	cmp.l %d0,%a0
	jne .L82
.L83:
	mvz.b 2(%a2),%d1
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	mvz.b 3(%a2),%d1
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d1,%d0
	jne .L75
	st %d3
	move.b %d3,3(%a2)
.L75:
	movem.l (%sp),#7420
	lea (40,%sp),%sp
	rts
.L91:
	clr.w %d0
	jra .L80
.L79:
	mvz.b (%a2),%d4
	addq.l #1,%d0
	cmp.l %d4,%d0
	jne .L75
	mvz.b %d1,%d1
	mvz.b 1(%a2),%d0
	cmp.l %d1,%d0
	jne .L75
	btst #0,%d5
	jeq .L75
	mvz.b 2(%a2),%d0
	cmp.l %d3,%d0
	jls .L75
	moveq #10,%d4
	cmp.l %d2,%d4
	jge .L75
	move.l %d2,%d0
	moveq #24,%d5
	add.l #-10,%d0
	rems.l %d5,%d1:%d0
	tst.l %d1
	jne .L75
	subq.l #1,%d2
	move.l %d2,36(%sp)
	moveq #32,%d5
	lea (9,%a3),%a3
	lea us_text_in,%a4
.L84:
	cmp.l 36(%sp),%d5
	jlt .L88
	mov3q.l #1,%d0
	move.b 3(%a2),%d1
	lsl.l %d3,%d0
	or.l %d1,%d0
	move.b %d0,3(%a2)
	jra .L83
.L88:
	move.b (%a3),%d1
	move.l %d1,%d0
	subq.l #1,%d0
	mvz.b %d0,%d0
	lsr.l #4,%d0
	jne .L85
	mvz.b %d1,%d4
	moveq #28,%d0
	subq.l #1,%d4
	muls.l %d4,%d0
	lea (%a2,%d0.l),%a0
	move.b %d1,40(%a0)
	lea (45,%a0),%a0
	move.b 1(%a3),-4(%a0)
	move.b 2(%a3),-3(%a0)
	move.b 3(%a3),-2(%a0)
	move.b 4(%a3),%d6
	move.b %d6,-1(%a0)
	mvz.b %d6,%d2
	move.b 5(%a3),%d1
	mvz.b %d1,%d7
	cmp.l %d7,%d2
	jls .L86
	move.b %d6,%d1
.L86:
	move.b %d1,(%a0)
	lea (%a2,%d0.l),%a0
	moveq #36,%d2
	lea (47,%a0),%a0
	move.b 6(%a3),-1(%a0)
	move.b 7(%a3),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jcc .L87
	moveq #36,%d0
.L87:
	move.b %d0,(%a0)
	mulu.w #28,%d4
	pea 12.w
	pea 8(%a3)
	pea 48(%a2,%d4.l)
	jsr (%a4)
	mov3q.l #4,-(%sp)
	pea 20(%a3)
	pea 61(%a2,%d4.l)
	jsr (%a4)
	lea (24,%sp),%sp
.L85:
	add.l #24,%d5
	lea (24,%a3),%a3
	jra .L84
.L76:
	tst.l %a2
	jeq .L75
	mov3q.l #7,%d0
	jra .L89
	.size	us_meta_in, .-us_meta_in
	.align	2
	.type	us_list_in, @function
us_list_in:
	lea (-28,%sp),%sp
	moveq #11,%d0
	movem.l #3196,(%sp)
	move.l 36(%sp),%d5
	move.l 32(%sp),%a2
	cmp.l %d5,%d0
	jge .L110
	move.b 7(%a2),%d3
	move.b 6(%a2),%d0
	moveq #15,%d4
	mvz.b %d3,%d1
	mvz.b %d0,%d2
	move.l %d1,%a0
	move.l %d2,%a1
	subq.l #1,%a1
	move.b 8(%a2),%d1
	cmp.l %a0,%d4
	jlt .L112
	mov3q.l #4,%d6
	cmp.l %a1,%d6
	jcs .L113
	lea us,%a3
	move.l (%a3,%a1.l*4),%a3
.L114:
	tst.l %a3
	jeq .L110
	mvz.b %d1,%d4
	mvz.b (%a3),%d0
	cmp.l %d4,%d0
	jne .L110
	clr.l %d2
	lea (484,%a3),%a1
.L115:
	mvz.b (%a1,%d2.l),%d0
	cmp.l %a0,%d0
	jeq .L116
	addq.l #1,%d2
	moveq #8,%d1
	cmp.l %d2,%d1
	jne .L115
.L116:
	move.b 9(%a2),%d0
	moveq #8,%d6
	cmp.l %d2,%d6
	jne .L118
	tst.b %d0
	jeq .L110
	clr.l %d2
.L119:
	mvz.b (%a1,%d2.l),%d0
	cmp.l #255,%d0
	jne .L120
.L121:
	move.w %d2,%d0
	pea 288.w
	moveq #36,%d6
	mulu.w #288,%d0
	add.l #500,%d0
	pea (%a3,%d0.l)
	jsr us_zero
	move.b 10(%a2),%d0
	addq.l #8,%sp
	lea (%a3,%d2.l),%a0
	mvz.b %d0,%d1
	cmp.l %d1,%d6
	jcc .L123
	moveq #36,%d0
.L123:
	move.b %d0,492(%a0)
	move.b %d3,484(%a0)
	jra .L122
.L113:
	add.l #-64,%d2
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jcs .L110
	move.l us+28,%a3
	jra .L114
.L120:
	addq.l #1,%d2
	moveq #8,%d0
	cmp.l %d2,%d0
	jne .L119
.L110:
	movem.l (%sp),#3196
	lea (28,%sp),%sp
	rts
.L118:
	tst.b %d0
	jne .L121
.L122:
	move.l %d5,%d1
	moveq #12,%d3
	move.w %d2,%d5
	subq.l #1,%d1
	lea (11,%a2),%a2
	mulu.w #36,%d5
.L124:
	move.l %d3,%d0
	add.l #12,%d0
	cmp.l %d1,%d0
	jlt .L129
	mvz.b (%a3),%d0
	cmp.l %d4,%d0
	jeq .L110
	st %d0
	add.l %d2,%a3
	move.b %d0,484(%a3)
	jra .L110
.L129:
	mvz.b (%a2),%d0
	moveq #35,%d6
	cmp.l %d0,%d6
	jcs .L125
	add.l %d5,%d0
	mvz.w %d0,%d0
	sub.l %a1,%a1
	lsl.l #3,%d0
	move.l %d0,%a0
	lea (500,%a0),%a0
	add.l %a3,%a0
.L126:
	move.b 1(%a2,%a1.l),%d0
	jeq .L127
	move.b %d0,(%a0,%a1.l)
	addq.l #1,%a1
	mov3q.l #7,%d0
	cmp.l %a1,%d0
	jne .L126
.L127:
	clr.b %d6
	move.b %d6,(%a0,%a1.l)
.L125:
	add.l #14,%d3
	lea (14,%a2),%a2
	jra .L124
.L112:
	moveq #33,%d2
	cmp.l %a0,%d2
	jeq .L141
	moveq #32,%d4
	cmp.l %a0,%d4
	jne .L110
	mov3q.l #4,%d6
	cmp.l %a1,%d6
	jcs .L110
	add.l #16,%d0
	tst.b %d0
	jeq .L110
.L130:
	tst.b 9(%a2)
	jeq .L131
	move.w #127,%a0
	lea jn_mailbox+37,%a1
.L132:
	clr.b (%a1)
	subq.l #1,%a0
	lea (10,%a1),%a1
	tst.l %a0
	jne .L132
	move.b 10(%a2),%d2
	jpl .L133
	moveq #127,%d2
.L133:
	move.b %d0,jn_mailbox+19
	moveq #1,%d0
	move.b %d2,jn_mailbox+9
	move.b %d1,jn_mailbox+20
	move.b %d0,jn_mailbox+8
.L134:
	move.l %d5,%d1
	moveq #12,%d2
	subq.l #1,%d1
	lea (11,%a2),%a2
.L135:
	move.l %d2,%d0
	add.l #12,%d0
	cmp.l %d1,%d0
	jge .L110
	move.b (%a2),%d0
	moveq #126,%d4
	mvz.b %d0,%d3
	cmp.l %d3,%d4
	jcs .L136
	ext.w %d0
	sub.l %a1,%a1
	mulu.w #10,%d0
	move.l %d0,%a0
	add.l #jn_mailbox+37,%a0
.L137:
	move.b 1(%a2,%a1.l),%d0
	jeq .L138
	move.b %d0,(%a0,%a1.l)
	addq.l #1,%a1
	moveq #9,%d6
	cmp.l %a1,%d6
	jne .L137
.L138:
	clr.b %d0
	move.b %d0,(%a0,%a1.l)
.L136:
	add.l #14,%d2
	lea (14,%a2),%a2
	jra .L135
.L141:
	moveq #32,%d0
	jra .L130
.L131:
	mvz.b %d0,%d0
	mvz.b jn_mailbox+19,%d2
	cmp.l %d0,%d2
	jne .L110
	mvz.b %d1,%d1
	mvz.b jn_mailbox+20,%d0
	cmp.l %d1,%d0
	jne .L110
	jra .L134
	.size	us_list_in, .-us_list_in
	.align	2
	.type	us_knobs_in, @function
us_knobs_in:
	move.l us+36,%a0
	lea (-24,%sp),%sp
	movem.l #1148,(%sp)
	move.l 28(%sp),%a1
	tst.l %a0
	jeq .L167
	move.b 6(%a1),%d0
	mov3q.l #7,%d1
	moveq #11,%d2
	and.l %d1,%d0
	move.l #1076432344,%d1
	move.l %d0,%a2
	move.b (%a2,%d1.l),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jcs .L167
	move.b 7(%a1),%d3
	mov3q.l #4,%d4
	move.l %d3,%d1
	subq.l #1,%d1
	mvz.b %d1,%d1
	cmp.l %d1,%d4
	jcs .L167
	mvz.b 8(%a1),%d2
	moveq #16,%d6
	cmp.l %d2,%d6
	jlt .L167
	move.l %d2,%d1
	addq.l #5,%d1
	add.l %d1,%d1
	cmp.l 32(%sp),%d1
	jgt .L167
	ext.w %d0
	mov3q.l #1,%d1
	lea (9,%a1),%a1
	mov3q.l #1,%d5
	mulu.w #28,%d0
	add.l %d0,%a0
	move.b 1(%a0),%d0
	or.l %d1,%d0
	clr.l %d1
	move.b %d0,1(%a0)
	move.b %d3,(%a0)
	clr.l %d3
.L169:
	cmp.l %d3,%d2
	jgt .L170
	move.w %d1,4(%a0)
	move.b 1(%a0),%d0
	addq.l #1,%d0
	move.b %d0,1(%a0)
.L167:
	movem.l (%sp),#1148
	lea (24,%sp),%sp
	rts
.L170:
	move.b (%a1),%d0
	moveq #15,%d4
	moveq #127,%d6
	addq.l #1,%d3
	addq.l #2,%a1
	and.l %d4,%d0
	move.b -1(%a1),%d4
	and.l %d6,%d4
	move.b %d4,6(%a0,%d0.l)
	move.l %d5,%d4
	lsl.l %d0,%d4
	or.l %d4,%d1
	jra .L169
	.size	us_knobs_in, .-us_knobs_in
	.align	2
	.type	us_slots_in, @function
us_slots_in:
	move.l %a2,-(%sp)
	moveq #12,%d0
	move.l %d2,-(%sp)
	move.l 16(%sp),%d1
	move.l 12(%sp),%a0
	cmp.l %d1,%d0
	jge .L174
	clr.l %d0
	lea us+40,%a1
.L176:
	lea 6(%a0,%d0.l),%a2
	mov3q.l #5,%d2
	move.b (%a2),(%a1,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d2
	jne .L176
	moveq #1,%d0
	lea (11,%a0),%a1
	moveq #14,%d2
	move.b (%a1),us+45
	move.b %d0,us+46
	cmp.l %d1,%d2
	jge .L174
	move.b 12(%a0),%d0
	mov3q.l #4,%d1
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcs .L174
	lea (13,%a0),%a1
	move.b (%a1),us+59
	lea (12,%a0),%a0
	move.b (%a0),us+58
.L174:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
	.size	us_slots_in, .-us_slots_in
	.section	.us6,"ax",@progbits
	.align	2
	.type	us_names, @function
us_names:
	lea (-12,%sp),%sp
	move.l 16(%sp),%d0
	lea us_lnames,%a0
	movem.l #3076,(%sp)
	move.l (%a0,%d0.l*4),%a1
	lea us_snames,%a0
	move.l (%a0,%d0.l*4),%a2
	lea us,%a0
	move.l (%a0,%d0.l*4),%a0
	tst.l %a0
	jeq .L179
	tst.b (%a0)
	jne .L180
.L179:
	move.l %d0,%d2
	addq.l #1,%d2
	move.l %d2,-(%sp)
	move.l #1074365954,%a3
	pea us_fmt_user
	move.l %a1,-(%sp)
	jsr (%a3)
	move.l %d2,-(%sp)
	pea us_fmt_u
.L212:
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (24,%sp),%sp
.L178:
	movem.l (%sp),#3076
	lea (12,%sp),%sp
	rts
.L180:
	move.b 1(%a0),%d1
	jne .L182
	move.l %d0,%d2
	addq.l #1,%d2
	move.l %d2,-(%sp)
	move.l #1074365954,%a3
	pea us_fmt_empty
	move.l %a1,-(%sp)
	jsr (%a3)
	move.l %d2,-(%sp)
	pea us_fmt_uempty
	jra .L212
.L182:
	mvz.b %d1,%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L183
	mvz.b us+65,%d1
	addq.l #1,%d0
	cmp.l %d1,%d0
	jne .L196
.L183:
	move.b #33,(%a2)
	move.b #33,(%a1)
	clr.l %d0
.L190:
	move.b 4(%a0,%d0.l),%d1
	jeq .L191
	addq.l #1,%d0
	move.b %d1,(%a1,%d0.l)
	moveq #10,%d1
	cmp.l %d0,%d1
	jne .L190
.L191:
	clr.b %d2
	move.b %d2,1(%a1,%d0.l)
	clr.l %d0
.L193:
	move.b 15(%a0,%d0.l),%d1
	jeq .L194
	addq.l #1,%d0
	move.b %d1,(%a2,%d0.l)
	mov3q.l #3,%d1
	cmp.l %d0,%d1
	jne .L193
.L194:
	clr.b %d2
	move.b %d2,1(%a2,%d0.l)
	jra .L178
.L196:
	clr.l %d0
.L184:
	move.b 4(%a0,%d0.l),%d1
	jeq .L185
	move.b %d1,(%a1,%d0.l)
	addq.l #1,%d0
	moveq #10,%d1
	cmp.l %d0,%d1
	jne .L184
.L185:
	clr.b %d2
	move.b %d2,(%a1,%d0.l)
	clr.l %d0
.L187:
	move.b 15(%a0,%d0.l),%d1
	jeq .L188
	move.b %d1,(%a2,%d0.l)
	addq.l #1,%d0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jne .L187
.L188:
	clr.b %d2
	move.b %d2,(%a2,%d0.l)
	jra .L178
	.size	us_names, .-us_names
	.section	.us2
	.align	2
	.type	us_has_enum, @function
us_has_enum:
	move.l 4(%sp),%d0
	move.l %d0,%a0
	lea (484,%a0),%a0
	add.l #492,%d0
.L215:
	mvz.b (%a0),%d1
	cmp.l 8(%sp),%d1
	jeq .L216
	addq.l #1,%a0
	cmp.l %a0,%d0
	jne .L215
	clr.l %d0
.L213:
	rts
.L216:
	mov3q.l #1,%d0
	jra .L213
	.size	us_has_enum, .-us_has_enum
	.section	.us6
	.align	2
	.type	us_kit_sound, @function
us_kit_sound:
	move.l -2147457096,%a1
	mvz.b us+64,%d0
	move.l %d2,-(%sp)
	move.l 8(%sp),%d1
	move.l %d0,%a0
	mvz.b 19(%sp),%d0
	cmp.l %a0,%d0
	jne .L223
	move.l %d1,%a0
	add.l #-2147423744,%a0
	mvz.b (%a0),%d2
	move.l 12(%sp),%d0
	add.l #35,%d0
	move.l %d2,%a0
	cmp.l %d2,%d0
	jeq .L220
.L223:
	clr.l %d0
	jra .L218
.L220:
	move.l -2147418996,%d0
	cmp.l %d0,%a1
	jne .L223
	moveq #127,%d2
	and.l %d2,%d0
	mvz.w #152,%d2
	muls.l %d2,%d1
	mulu.w #2531,%d0
	add.l #1092966689,%d0
	add.l %d1,%d0
	move.l %d0,%a1
	mvz.b 84(%a1),%d1
	cmp.l %a0,%d1
	jne .L223
.L218:
	move.l (%sp)+,%d2
	rts
	.size	us_kit_sound, .-us_kit_sound
	.section	.us8,"ax",@progbits
	.align	2
	.type	us_pend, @function
us_pend:
	move.l %d2,-(%sp)
	moveq #11,%d1
	move.l 8(%sp),%d0
	cmp.l %d0,%d1
	jcs .L224
	move.l #-2147423744,%a0
	move.b (%a0,%d0.l),%d1
	mvz.b %d1,%d2
	move.l %d2,%a0
	mov3q.l #4,%d2
	lea (-35,%a0),%a0
	cmp.l %a0,%d2
	jcs .L226
.L228:
	move.l us+36,%a0
	tst.l %a0
	jne .L232
.L224:
	move.l (%sp)+,%d2
	rts
.L226:
	mov3q.l #7,%d2
	cmp.l %a0,%d2
	jne .L224
	jra .L228
.L232:
	moveq #28,%d2
	add.l #-34,%d1
	muls.l %d2,%d0
	move.l #1100784300,%a1
	add.l %d0,%a0
	clr.b %d0
	move.b %d1,3(%a0)
	move.b %d0,22(%a0)
	move.l (%a1),24(%a0)
	jra .L224
	.size	us_pend, .-us_pend
	.section	.us4,"ax",@progbits
	.align	2
	.type	us_popup, @function
us_popup:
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
	jeq .L234
	tst.l %d0
	jeq .L234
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
.L234:
	move.l %d3,-(%sp)
	jsr 1075557020
	move.l -32(%fp),%d2
	addq.l #4,%sp
	move.l -28(%fp),%d3
	unlk %fp
	rts
	.size	us_popup, .-us_popup
	.section	.us3,"ax",@progbits
	.align	2
	.type	us_same, @function
us_same:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a0
	clr.l %d0
	move.l 16(%sp),%a1
.L244:
	mvs.b (%a1,%d0.l),%d2
	move.b (%a0,%d0.l),%d1
	mvs.b %d1,%d3
	cmp.l %d3,%d2
	jne .L246
	tst.b %d1
	jne .L243
.L245:
	mov3q.l #1,%d0
.L241:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L243:
	addq.l #1,%d0
	moveq #9,%d1
	cmp.l %d0,%d1
	jne .L244
	jra .L245
.L246:
	clr.l %d0
	jra .L241
	.size	us_same, .-us_same
	.section	.us4
	.align	2
	.type	md_list_open, @function
md_list_open:
	move.l %a2,-(%sp)
	moveq #32,%d0
	move.l %d2,-(%sp)
	move.l 12(%sp),%a1
	lea (20,%a1),%a1
	move.l 8(%a1),%a0
.L249:
	cmp.l %a1,%a0
	jeq .L253
	move.l 8(%a0),%d1
	tst.l %d1
	jeq .L250
	move.l #1075731444,%d2
	move.l %d1,%a2
	cmp.l (%a2),%d2
	jeq .L254
.L250:
	move.l (%a0),%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L249
.L253:
	clr.l %d0
.L248:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L254:
	mov3q.l #1,%d0
	jra .L248
	.size	md_list_open, .-md_list_open
	.text
	.align	2
	.type	md_old, @function
md_old:
	moveq #127,%d0
	and.l -2147457096,%d0
	move.l %d2,-(%sp)
	move.l #1093765506,%a0
	mvz.b (%a0),%d1
	moveq #11,%d2
	mulu.w #2531,%d0
	cmp.l %d1,%d2
	jcs .L261
	mvz.b (%a0),%d1
	mulu.w #152,%d1
.L260:
	clr.l -(%sp)
	move.l %d0,%a0
	add.l #1092966669,%a0
	pea (%a0,%d1.l)
	pea sc_tag
	jsr core_store_get
	lea (12,%sp),%sp
	move.l (%sp)+,%d2
	cmp.l #8781,%d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	rts
.L261:
	clr.l %d1
	jra .L260
	.size	md_old, .-md_old
	.section	.us1
	.align	2
	.type	us_slot_records, @function
us_slot_records:
	lea (-16,%sp),%sp
	movem.l #7172,(%sp)
	move.l 20(%sp),%d2
	move.l %d2,%d0
	lsl.l #3,%d0
	sub.l %a2,%a2
	lea us_record,%a4
	move.l %d0,%a3
	lea (334,%a3),%a3
.L263:
	pea us_text
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	pea (%a3,%a2.l)
	jsr (%a4)
	addq.l #1,%a2
	lea (16,%sp),%sp
	moveq #8,%d0
	cmp.l %a2,%d0
	jne .L263
	move.l %d2,20(%sp)
	movem.l (%sp),#7172
	lea (16,%sp),%sp
	jra us_src_table
	.size	us_slot_records, .-us_slot_records
	.section	.us2
	.align	2
	.type	us_commit, @function
us_commit:
	lea (-28,%sp),%sp
	mov3q.l #4,%d0
	movem.l #15388,(%sp)
	move.l us+32,%a3
	mvz.b (%a3),%d4
	move.l %d4,%d3
	subq.l #1,%d3
	cmp.l %d3,%d0
	jcc .L266
	mov3q.l #7,%d1
	cmp.l %d3,%d1
	jne .L267
.L266:
	lea us,%a4
	move.l (%a4,%d3.l*4),%a2
	tst.l %a2
	jeq .L267
	mov3q.l #7,%d0
	cmp.l %d3,%d0
	jne .L268
	tst.b (%a2)
	jne .L269
.L268:
	clr.l %d2
.L270:
	pea 36.w
	pea 4(%a3)
	move.l %a2,-(%sp)
	lea us_copy,%a5
	jsr (%a5)
	pea 448.w
	pea 40(%a3)
	pea 36(%a2)
	jsr (%a5)
	lea (24,%sp),%sp
	tst.l %d2
	jne .L271
	mov3q.l #-1,484(%a2)
	mov3q.l #-1,488(%a2)
.L271:
	mov3q.l #7,%d1
	cmp.l %d3,%d1
	jeq .L272
	mov3q.l #1,%d1
	mvz.b 1(%a2),%d0
	cmp.l %d0,%d1
	jne .L276
	move.b 2(%a2),%d0
	not.l %d0
	and.l %d1,%d0
.L273:
	move.b %d0,53(%a4,%d3.l)
	move.l %d3,-(%sp)
	jsr us_names
	clr.b %d0
	addq.l #4,%sp
	move.b %d0,47(%a4,%d3.l)
.L274:
	move.l %d3,-(%sp)
	jsr us_slot_records
	addq.l #4,%sp
	jra .L275
.L269:
	move.w 34(%a2),%d2
	move.w 38(%a3),%d0
	eor.l %d0,%d2
	tst.w %d2
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
	jra .L270
.L276:
	clr.l %d0
	jra .L273
.L272:
	mvz.b md+4,%d0
	subq.l #2,%d0
	tst.l %d0
	jeq .L274
.L275:
	mvz.b us+60,%d0
	cmp.l %d4,%d0
	jne .L267
	clr.b %d0
	move.b %d0,us+60
.L267:
	clr.b %d1
	move.b %d1,3(%a3)
	movem.l (%sp),#15388
	lea (28,%sp),%sp
	rts
	.size	us_commit, .-us_commit
	.align	2
	.type	us_init, @function
us_init:
	lea (-20,%sp),%sp
	moveq #1,%d0
	movem.l #15364,(%sp)
	pea 488.w
	move.b %d0,us+62
	jsr 1074276820
	addq.l #4,%sp
	move.l %d0,%d2
	tst.l %d0
	jeq .L281
	pea 488.w
	move.l %d0,-(%sp)
	jsr us_zero
	addq.l #8,%sp
.L281:
	move.l %d2,us+32
	pea 336.w
	jsr 1074276820
	addq.l #4,%sp
	move.l %d0,%d2
	tst.l %d0
	jeq .L282
	pea 336.w
	move.l %d0,-(%sp)
	jsr us_zero
	addq.l #8,%sp
.L282:
	move.l %d2,us+36
	move.l #1075595352,%a0
	lea md_rec,%a1
.L283:
	move.l (%a0),(%a1)
	move.l 4(%a0),4(%a1)
	lea (52,%a0),%a0
	move.l -44(%a0),8(%a1)
	lea (12,%a1),%a1
	cmp.l #1075595768,%a0
	jne .L283
	clr.l %d2
	lea us_zero,%a5
	lea us,%a3
	lea us_slot_records,%a4
.L287:
	pea 2804.w
	jsr 1074276820
	addq.l #4,%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L284
	pea 2804.w
	move.l %d0,-(%sp)
	jsr (%a5)
	mov3q.l #-1,484(%a2)
	mov3q.l #-1,488(%a2)
	addq.l #8,%sp
.L284:
	move.l %a2,(%a3,%d2.l*4)
	move.l %d2,-(%sp)
	jsr (%a4)
	addq.l #4,%sp
	mov3q.l #4,%d0
	cmp.l %d2,%d0
	jeq .L288
	addq.l #1,%d2
	moveq #8,%d0
	cmp.l %d2,%d0
	jne .L287
	movem.l (%sp),#15364
	lea (20,%sp),%sp
	rts
.L288:
	mov3q.l #7,%d2
	jra .L287
	.size	us_init, .-us_init
	.section	.us8
	.align	2
	.type	us_untag, @function
us_untag:
	move.l %d2,-(%sp)
#APP
| 2159 "ext.c" 1
	move.w %sr,%d2
	move.l %d2,%d1
	ori.l #0x0700,%d1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	mvz.b us+64,%d0
	move.l %d0,-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	jsr us_kit_sound
	lea (12,%sp),%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L300
	clr.l -(%sp)
	clr.l -(%sp)
	pea -20(%a0)
	pea sc_tag
	jsr core_store_set
	lea (16,%sp),%sp
.L300:
#APP
| 2163 "ext.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	move.l (%sp)+,%d2
	rts
	.size	us_untag, .-us_untag
	.align	2
	.type	us_choose, @function
us_choose:
	move.l %d3,-(%sp)
	moveq #11,%d0
	move.l %d2,-(%sp)
	move.l 12(%sp),%d2
	cmp.l %d2,%d0
	jcs .L308
	move.l #-2147423744,%a0
	mvz.b (%a0,%d2.l),%d3
	add.l #-35,%d3
.L305:
	move.l %d2,-(%sp)
	jsr us_pend
	addq.l #4,%sp
	mov3q.l #4,%d0
	cmp.l %d3,%d0
	jcs .L306
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr us_untag
	addq.l #8,%sp
.L304:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L308:
	mov3q.l #-1,%d3
	jra .L305
.L306:
	subq.l #7,%d3
	tst.l %d3
	jne .L304
	move.l us+36,%a0
	tst.l %a0
	jeq .L304
	moveq #28,%d0
	muls.l %d0,%d2
	clr.b %d0
	move.b %d0,23(%a0,%d2.l)
	jra .L304
	.size	us_choose, .-us_choose
	.section	.us1
	.align	2
	.type	us_which.constprop.0, @function
us_which.constprop.0:
	move.l %d2,-(%sp)
	moveq #39,%d2
	move.l 8(%sp),%d1
	move.l %d1,%d0
	move.l 12(%sp),%a1
	add.l #-334,%d0
	cmp.l %d0,%d2
	jcs .L313
	mov3q.l #7,%d1
	and.l %d0,%d1
	asr.l #3,%d0
	move.l %d1,(%a1)
.L312:
	move.l (%sp)+,%d2
	rts
.L313:
	move.l %d1,%d0
	mov3q.l #7,%d2
	add.l #-390,%d0
	cmp.l %d0,%d2
	jcs .L315
	move.l %d0,(%a1)
	mov3q.l #7,%d0
	jra .L312
.L315:
	lea us_p2rec,%a0
	clr.l %d0
.L318:
	mvs.w (%a0),%d2
	cmp.l %d1,%d2
	jne .L316
	addq.l #8,%d0
	move.l %d0,(%a1)
	move.l #1093765506,%a0
	mvz.b (%a0),%d0
	moveq #11,%d1
	cmp.l %d0,%d1
	jcs .L319
	mvz.b (%a0),%d0
	move.l %d0,%a0
	add.l #-2147423744,%a0
.L317:
	mvz.b (%a0),%d0
	mov3q.l #4,%d2
	add.l #-35,%d0
	cmp.l %d0,%d2
	jcc .L312
	mov3q.l #7,%d1
	cmp.l %d0,%d1
	jeq .L312
.L324:
	mov3q.l #-1,%d0
	jra .L312
.L319:
	move.l #-2147423744,%a0
	jra .L317
.L316:
	addq.l #2,%a0
	addq.l #1,%d0
	moveq #8,%d2
	cmp.l %d0,%d2
	jne .L318
	jra .L324
	.size	us_which.constprop.0, .-us_which.constprop.0
	.section	.us6
	.align	2
	.type	ext_steps_us, @function
ext_steps_us:
	link.w %fp,#-8
	move.l 12(%fp),%d1
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	pea -4(%fp)
	move.l 8(%fp),%d2
	mov3q.l #-1,%d3
	move.l %d1,-8(%fp)
	clr.l -4(%fp)
	move.l %d2,-(%sp)
	jsr (us_which.constprop.0)
	addq.l #8,%sp
	cmp.l %d0,%d3
	jne .L326
	tst.l 1073849316
	jeq .L327
	move.l 1073849316,%a1
	move.l %d2,8(%fp)
	move.l -16(%fp),%d2
	move.l -12(%fp),%d3
	unlk %fp
	jmp (%a1)
.L326:
	lea us,%a0
	move.l (%a0,%d0.l*4),%a0
	tst.l %a0
	jeq .L327
	move.b (%a0),%d1
	jeq .L327
	move.l -4(%fp),%d2
	moveq #28,%d3
	muls.l %d2,%d3
	move.l %d3,%a1
	add.l %a0,%a1
	tst.b 36(%a1)
	jeq .L327
	mvz.b 38(%a1),%d3
	move.l %d3,%a1
	mov3q.l #2,%d3
	cmp.l %a1,%d3
	jne .L351
	clr.l %d0
	lea (484,%a0),%a1
.L328:
	mvz.b (%a1,%d0.l),%d1
	cmp.l %d2,%d1
	jne .L330
	add.l %a0,%d0
	move.l %d0,%a0
	mov3q.l #1,%d1
	mvz.b 492(%a0),%d0
	cmp.l %d0,%d1
	jcc .L327
	bset #8,%d0
.L325:
	move.l -16(%fp),%d2
	move.l -12(%fp),%d3
	unlk %fp
	rts
.L330:
	addq.l #1,%d0
	moveq #8,%d1
	cmp.l %d0,%d1
	jne .L328
.L327:
	clr.l %d0
	jra .L325
.L351:
	mov3q.l #6,%d2
	cmp.l %a1,%d2
	jne .L333
	tst.l -8(%fp)
	jne .L334
.L338:
	mvz.w #896,%d0
	jra .L325
.L334:
	mvz.b jn_mailbox+19,%d2
	add.l #17,%d0
	cmp.l %d2,%d0
	jne .L338
	mvz.b %d1,%d1
	mvz.b jn_mailbox+20,%d0
	cmp.l %d1,%d0
	jne .L338
	move.l -8(%fp),%d0
	bset #9,%d0
	jra .L325
.L333:
	mov3q.l #7,%d3
	cmp.l %a1,%d3
	jne .L327
	jra .L338
	.size	ext_steps_us, .-ext_steps_us
	.section	.exto
	.align	2
	.globl	usb_free
	.type	usb_free, @function
usb_free:
	move.l 4(%sp),%d0
	move.l 1094562704,%a0
.L354:
	tst.l %d0
	jgt .L356
	mov3q.l #1,%d0
.L353:
	rts
.L356:
	tst.l %a0
	jeq .L357
	move.l 52(%a0),%a0
	subq.l #1,%d0
	jra .L354
.L357:
	clr.l %d0
	jra .L353
	.size	usb_free, .-usb_free
	.section	.ext9,"ax",@progbits
	.align	2
	.type	ext_try_send, @function
ext_try_send:
	subq.l #4,%sp
	tst.l rui_quiet
	jne .L364
	tst.l 1123449384
	jeq .L360
.L361:
	clr.l %d0
.L358:
	addq.l #4,%sp
	rts
.L360:
	tst.l 1094562372
	jne .L361
	mvz.w #3800,%d0
	cmp.l 1094562392.l,%d0
	jcs .L361
	mov3q.l #2,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L358
	move.l 8(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l %d0,8(%sp)
	jsr 1073752544
	addq.l #8,%sp
	move.l (%sp),%d0
	jra .L358
.L364:
	mov3q.l #1,%d0
	jra .L358
	.size	ext_try_send, .-ext_try_send
	.section	.extp,"ax",@progbits
	.align	2
	.type	ext_project, @function
ext_project:
	link.w %fp,#-28
	lea ext_proj,%a0
	move.l %d2,-(%sp)
	move.l (%a0),%d1
	addq.l #1,%d1
	move.l %d1,(%a0)
	tst.b %d1
	jne .L365
	move.l #1081903571,%a0
	mov3q.l #1,%a1
.L367:
	move.l #ext_proj-1081903567,%d2
	addq.l #1,%a0
	move.b -1(%a0,%d2.l),%d2
	move.b -1(%a0),%d0
	eor.l %d2,%d0
	move.l %a1,%d2
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	and.l %d0,%d2
	move.l %d2,%a1
	cmp.l #1081903587,%a0
	jne .L367
	tst.l %d2
	jeq .L368
	and.l #16383,%d1
	tst.l %d1
	jne .L365
.L368:
	moveq #16,%d0
	move.l #-260222380,%a1
	mov3q.l #5,%a0
	move.l %a1,-22(%fp)
	move.l #1081903566,%a1
	move.b %d0,-18(%fp)
.L369:
	move.b (%a0,%a1.l),%d0
	jeq .L370
	moveq #127,%d1
	addq.l #1,%a0
	and.l %d1,%d0
	moveq #20,%d2
	move.b %d0,-23(%a0,%fp.l)
	cmp.l %a0,%d2
	jne .L369
.L370:
	moveq #-9,%d0
	move.b %d0,-22(%fp,%a0.l)
	pea 1(%a0)
	pea -22(%fp)
	jsr ext_try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L365
	move.l #1081903571,%a0
.L372:
	lea ext_proj-1081903567,%a1
	move.b (%a0),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L372
.L365:
	move.l -32(%fp),%d2
	unlk %fp
	rts
	.size	ext_project, .-ext_project
	.section	.extq,"ax",@progbits
	.align	2
	.type	diag_text, @function
diag_text:
	lea (-16,%sp),%sp
	moveq #12,%d0
	movem.l #1052,(%sp)
	move.l 24(%sp),%d3
	asr.l %d0,%d3
	mov3q.l #7,%d0
	and.l %d0,%d3
	moveq #11,%d0
	mvz.b 1093765506,%d2
	cmp.l %d2,%d0
	jge .L385
	clr.l %d2
.L385:
	mov3q.l #6,%d0
	cmp.l %d3,%d0
	jcs .L386
	move.w .L388(%pc,%d3.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&7
.L388:
	.word .L394-.L388
	.word .L397-.L388
	.word .L392-.L388
	.word .L391-.L388
	.word .L390-.L388
	.word .L389-.L388
	.word .L387-.L388
.L394:
	move.l ext_diag_max,%d2
.L387:
	lea diag_key,%a0
	mvs.b (%a0,%d3.l),%d3
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	pea diag_fmt
	move.l 40(%sp),-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#1052
	lea (32,%sp),%sp
	rts
.L397:
	clr.l %d4
	lea usb_free,%a2
.L393:
	move.l %d4,%d2
	addq.l #1,%d4
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #4,%sp
	tst.l %d0
	jeq .L387
	moveq #40,%d0
	cmp.l %d4,%d0
	jne .L393
	moveq #40,%d2
	jra .L387
.L392:
	move.l 1079807120,%d2
	jra .L387
.L391:
	moveq #127,%d0
	and.l -2147457096,%d0
	mulu.w #152,%d2
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966707,%a0
.L399:
	mvz.b (%a0,%d2.l),%d2
	jra .L387
.L390:
	move.l #-2147423744,%a0
	jra .L399
.L389:
	move.l 1094562392,%d2
	jra .L387
.L386:
	clr.l ext_diag_max
	clr.l %d2
	jra .L387
	.size	diag_text, .-diag_text
	.section	.us2
	.align	2
	.globl	ext_ui_lock
	.type	ext_ui_lock, @function
ext_ui_lock:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jeq .L401
.L403:
	clr.l %d0
.L400:
	rts
.L401:
	tst.l rui_quiet
	jne .L403
	move.l 1094562392,%d0
	add.l #64,%d0
	cmp.l #4091,%d0
	jhi .L403
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L400
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	jra .L400
	.size	ext_ui_lock, .-ext_ui_lock
	.align	2
	.type	us_send.constprop.0, @function
us_send.constprop.0:
	jsr ext_ui_lock
	tst.l %d0
	jeq .L407
	move.l 4(%sp),-(%sp)
	pea 11.w
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
	mov3q.l #1,%d0
.L407:
	rts
	.size	us_send.constprop.0, .-us_send.constprop.0
	.align	2
	.type	us_ask, @function
us_ask:
	link.w %fp,#-12
	move.l #-260222380,%d0
	move.l %d0,-11(%fp)
	move.w #6401,%d0
	pea -11(%fp)
	move.b 11(%fp),-5(%fp)
	move.b 15(%fp),-4(%fp)
	move.b 19(%fp),-3(%fp)
	move.b 23(%fp),-2(%fp)
	move.w %d0,-7(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr (us_send.constprop.0)
	addq.l #4,%sp
	unlk %fp
	rts
	.size	us_ask, .-us_ask
	.section	.us1
	.align	2
	.type	us_preset_text, @function
us_preset_text:
	lea (-16,%sp),%sp
	movem.l #3084,(%sp)
	move.l 20(%sp),%a2
	lea us,%a3
	move.l 24(%sp),%d2
	move.l %a3,%d1
	move.l (%a3,%a2.l*4),%a0
	move.l 28(%sp),%d3
	tst.l %a0
	jeq .L414
	tst.b jn_mailbox+8.l
	jeq .L415
	mvz.b jn_mailbox+19,%d0
	move.l %d0,%a1
	move.l %a2,%d0
	add.l #17,%d0
	cmp.l %a1,%d0
	jne .L415
	mvz.b jn_mailbox+20,%d0
	move.l %d0,%a1
	mvz.b (%a0),%d0
	cmp.l %a1,%d0
	jne .L415
	move.b jn_mailbox+9,%d0
	jne .L416
	move.l #us_none,%d0
	move.l %d0,28(%sp)
.L433:
	move.l #ext_fmt_s,%d0
.L432:
	move.l %d3,20(%sp)
	movem.l (%sp),#3084
	move.l %d0,24(%sp)
	lea (16,%sp),%sp
	jmp 1074365954
.L416:
	mvz.b %d0,%d0
	cmp.l %d0,%d2
	jlt .L417
	move.l %d0,%d2
	subq.l #1,%d2
.L417:
	moveq #10,%d0
	muls.l %d2,%d0
	move.l %d0,%a1
	add.l #jn_mailbox+37,%a1
	tst.b (%a1)
	jeq .L422
	mulu.w #10,%d2
	add.l #jn_mailbox+37,%d2
	move.l %d2,28(%sp)
	jra .L433
.L415:
	clr.l %d0
.L418:
	tst.b us+52.l
	jne .L414
	tst.b 47(%a2,%d1.l)
	jne .L414
	tst.l %d0
	jeq .L421
	move.l %d2,%d0
	asr.l #4,%d0
.L421:
	move.l %d0,-(%sp)
	mov3q.l #2,-(%sp)
	mvz.b (%a0),%d0
	move.l %d0,-(%sp)
	pea 1(%a2)
	jsr us_ask
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L414
	moveq #10,%d0
	move.b %d0,us+52
	moveq #50,%d0
	move.b %d0,47(%a3,%a2.l)
.L414:
	move.l %d2,28(%sp)
	move.l #us_fmt_d,%d0
	jra .L432
.L422:
	mov3q.l #1,%d0
	jra .L418
	.size	us_preset_text, .-us_preset_text
	.align	2
	.globl	us_text
	.type	us_text, @function
us_text:
	link.w %fp,#-28
	move.l 16(%fp),%d1
	movem.l #1036,(%sp)
	move.l 8(%fp),%d0
	moveq #84,%d3
	move.l %d1,-16(%fp)
	add.l #-1100630172,%d0
	divs.l %d3,%d0
	pea -12(%fp)
	move.l 12(%fp),%d2
	asr.l #8,%d2
	clr.l -12(%fp)
	move.l %d0,-(%sp)
	jsr (us_which.constprop.0)
	addq.l #8,%sp
	move.l %d0,%a0
	mov3q.l #-1,%d0
	cmp.l %a0,%d0
	jeq .L459
	lea us,%a1
	move.l (%a1,%a0.l*4),%a1
	tst.l %a1
	jeq .L460
	tst.b (%a1)
	jne .L436
.L460:
	sub.l %a2,%a2
	jra .L435
.L436:
	move.l -12(%fp),%d0
	moveq #28,%d1
	muls.l %d1,%d0
	tst.b 36(%a1,%d0.l)
	jeq .L460
	lea 36(%a1,%d0.l),%a2
.L435:
	move.l %d2,%d1
	moveq #127,%d3
	cmp.l %d2,%d3
	jge .L438
	moveq #127,%d1
.L439:
	tst.l %a2
	jne .L440
.L441:
	lea us_fmt_d,%a0
	move.l %d1,16(%fp)
	move.l %a0,12(%fp)
	jra .L474
.L459:
	sub.l %a1,%a1
	jra .L460
.L438:
	tst.l %d2
	jge .L439
	clr.l %d1
	jra .L439
.L440:
	move.b 2(%a2),%d0
	mov3q.l #6,%d3
	subq.l #1,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d3
	jcs .L441
	move.w .L443(%pc,%d0.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&7
.L443:
	.word .L447-.L443
	.word .L446-.L443
	.word .L441-.L443
	.word .L445-.L443
	.word .L441-.L443
	.word .L444-.L443
	.word .L442-.L443
.L446:
	move.l -12(%fp),%d0
	sub.l %a0,%a0
	lea (484,%a1),%a2
.L448:
	mvz.b (%a2,%a0.l),%d2
	cmp.l %d2,%d0
	jne .L450
	lea (%a1,%a0.l),%a2
	mvz.b 492(%a2),%d0
	tst.l %d0
	jeq .L441
	move.l %d0,%d2
	subq.l #1,%d2
	muls.w %d1,%d0
	asr.l #7,%d0
	cmp.l %d0,%d2
	jge .L452
	move.l %d2,%d0
.L452:
	move.w %a0,%d1
	mulu.w #36,%d1
	add.l %d1,%d0
	mvz.w %d0,%d0
	lsl.l #3,%d0
	move.l %d0,%a0
	clr.l %d0
	lea (500,%a0),%a0
	add.l %a1,%a0
.L453:
	move.b (%a0,%d0.l),%d1
	jeq .L454
	move.b %d1,-8(%fp,%d0.l)
	addq.l #1,%d0
	mov3q.l #7,%d3
	cmp.l %d0,%d3
	jne .L453
.L454:
	clr.b %d1
	move.b %d1,-8(%fp,%d0.l)
	tst.l %d0
	jeq .L462
	move.l %fp,%d0
	subq.l #8,%d0
.L456:
	move.l %d0,-(%sp)
	pea ext_fmt_s
	move.l -16(%fp),-(%sp)
	jsr 1074365954
	lea (12,%sp),%sp
.L434:
	movem.l -28(%fp),#1036
	unlk %fp
	rts
.L447:
	add.l #-64,%d1
	moveq #64,%d0
	cmp.l %d2,%d0
	jge .L461
	move.l #us_fmt_pd,%d0
.L449:
	move.l %d1,16(%fp)
	move.l %d0,12(%fp)
.L474:
	movem.l -28(%fp),#1036
	move.l -16(%fp),%d1
	move.l %d1,8(%fp)
	unlk %fp
	jmp 1074365954
.L461:
	move.l #us_fmt_d,%d0
	jra .L449
.L450:
	addq.l #1,%a0
	moveq #8,%d2
	cmp.l %a0,%d2
	jne .L448
	jra .L441
.L462:
	move.l #us_none,%d0
	jra .L456
.L445:
	moveq #12,%d2
	rems.l %d2,%d0:%d1
	divs.l %d2,%d1
	mulu.w #3,%d0
	move.l %d1,%a0
	pea -1(%a0)
	add.l #us_notes,%d0
	move.l %d0,-(%sp)
	pea us_fmt_note
	move.l -16(%fp),-(%sp)
	jsr 1074365954
	lea (16,%sp),%sp
	jra .L434
.L444:
	move.l -16(%fp),%d2
	move.l %d1,12(%fp)
	move.l %a0,8(%fp)
	move.l %d2,16(%fp)
	movem.l -28(%fp),#1036
	unlk %fp
	jra us_preset_text
.L442:
	move.l -16(%fp),%d3
	move.l %d1,8(%fp)
	move.l %d3,12(%fp)
	movem.l -28(%fp),#1036
	unlk %fp
	jra us_pool_text
	.size	us_text, .-us_text
	.section	.us3
	.align	2
	.type	us_wait, @function
us_wait:
	lea (-20,%sp),%sp
	movem.l #7172,(%sp)
	move.l 28(%sp),%d2
	move.l 24(%sp),%d1
	addq.l #1,%d1
	move.l %d1,16(%sp)
	lea us_ask,%a4
	lea us,%a2
	lea jn_mailbox,%a3
.L479:
	tst.l 24(%sp)
	jge .L476
	tst.b 46(%a2)
	jeq .L477
	tst.b 8(%a3)
	jeq .L477
	mvz.b 19(%a3),%d0
	moveq #32,%d1
	cmp.l %d0,%d1
	jne .L477
	mvz.b 20(%a3),%d1
	mvz.b 45(%a2),%d0
	cmp.l %d1,%d0
	jne .L477
.L478:
	move.l %d2,%d0
	addq.l #1,%d0
	jra .L475
.L476:
	mvz.b 58(%a2),%d0
	cmp.l 16(%sp),%d0
	jeq .L478
.L481:
	pea 10000.w
	jsr 1074367512
	addq.l #1,%d2
	addq.l #4,%sp
	cmp.l #200,%d2
	jne .L479
	clr.l %d0
.L475:
	movem.l (%sp),#7172
	lea (20,%sp),%sp
	rts
.L477:
	tst.l %d2
	jne .L481
	clr.l -(%sp)
	mov3q.l #3,-(%sp)
	clr.l -(%sp)
	clr.l -(%sp)
	jsr (%a4)
	lea (16,%sp),%sp
	tst.l %d0
	jne .L481
	jra .L475
	.size	us_wait, .-us_wait
	.section	.ext4
	.align	2
	.type	us_live_ask.constprop.0, @function
us_live_ask.constprop.0:
	lea (-12,%sp),%sp
	movem.l #3076,(%sp)
	lea us,%a3
	clr.l %d2
	move.l %a3,%a2
.L487:
	move.l (%a3)+,%a0
	tst.l %a0
	jeq .L488
	mvz.b (%a0),%d1
.L484:
	move.b 47(%a2),%d0
	addq.l #1,%d2
	tst.b %d0
	jeq .L485
	subq.l #1,%d0
.L493:
	move.b %d0,47(%a2)
.L486:
	addq.l #1,%a2
	mov3q.l #5,%d0
	cmp.l %d2,%d0
	jne .L487
	movem.l (%sp),#3076
	lea (12,%sp),%sp
	rts
.L488:
	clr.l %d1
	jra .L484
.L485:
	tst.b us+46.l
	jeq .L486
	mvz.b 40(%a2),%d0
	cmp.l %d0,%d1
	jeq .L486
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l %d1,-(%sp)
	move.l %d2,-(%sp)
	jsr us_ask
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L486
	moveq #50,%d0
	jra .L493
	.size	us_live_ask.constprop.0, .-us_live_ask.constprop.0
	.section	.extd
	.align	2
	.globl	dd_descriptors
	.type	dd_descriptors, @function
dd_descriptors:
	lea (-12,%sp),%sp
	movem.l #3076,(%sp)
	mvz.w #390,%d2
	move.l #1075595388,%a2
	lea copy_desc,%a3
.L495:
	pea 410.w
	move.l %d2,-(%sp)
	jsr (%a3)
	move.l #dd_short,(%a2)
	addq.l #1,%d2
	lea (52,%a2),%a2
	addq.l #8,%sp
	cmp.l #1075595804,%a2
	jne .L495
	move.l #dd_eng,%d0
	move.l %d0,1075595392
	move.l #1076395164,%a2
	move.l %d0,1075595384
	move.l #dd_engine_text,%d0
	move.l %d0,1100662944
	clr.l -(%sp)
	jsr dd_name_knobs
	mvz.w #390,%d0
	addq.l #4,%sp
	lea md_rec,%a1
	move.l #1075595344,%a0
.L496:
	mvz.w %d0,%d1
	move.l (%a1),8(%a0)
	move.l 4(%a1),12(%a0)
	move.l 8(%a1),16(%a0)
	move.l %d0,(%a2,%d1.l*4)
	lea (12,%a1),%a1
	addq.l #1,%d0
	lea (52,%a0),%a0
	cmp.l #398,%d0
	jne .L496
	movem.l (%sp),#3076
	lea (12,%sp),%sp
	rts
	.size	dd_descriptors, .-dd_descriptors
	.section	.extj,"ax",@progbits
	.align	2
	.globl	jn_patch_text
	.type	jn_patch_text, @function
jn_patch_text:
	move.l %d2,-(%sp)
	moveq #127,%d2
	move.l 12(%sp),%d1
	asr.l #8,%d1
	move.l %d1,%d0
	cmp.l %d1,%d2
	jge .L500
	moveq #127,%d0
.L501:
	mov3q.l #7,%d2
	and.l %d0,%d2
	asr.l #3,%d0
	move.l %d2,%a0
	mov3q.l #7,%d2
	and.l %d2,%d0
	addq.l #1,%a0
	moveq #63,%d2
	addq.l #1,%d0
	cmp.l %d1,%d2
	jlt .L503
	moveq #65,%d1
.L502:
	move.l %a0,-(%sp)
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	pea jn_fmt
	move.l 32(%sp),-(%sp)
	jsr 1074365954
	lea (20,%sp),%sp
	move.l (%sp)+,%d2
	rts
.L500:
	tst.l %d1
	jge .L501
	clr.l %d0
	jra .L501
.L503:
	moveq #66,%d1
	jra .L502
	.size	jn_patch_text, .-jn_patch_text
	.section	.ext9
	.align	2
	.type	pat_text, @function
pat_text:
	lea (-52,%sp),%sp
	movem.l #17468,(%sp)
	move.b 71(%sp),%d3
	move.b jn_mailbox+19,%d0
	move.l 60(%sp),%d4
	move.l %d4,%d5
	asr.l #8,%d5
	move.l 56(%sp),%d1
	move.l #1081903571,%a0
	move.l 64(%sp),%d2
	lea jn_mailbox-1081903550,%a2
	move.l %d1,24(%sp)
	move.l %d5,%a6
	eor.l %d3,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L505:
	move.b (%a2,%a0.l),%d1
	move.b (%a0)+,%d5
	move.w %d5,%a1
	move.l %a1,%d5
	eor.l %d5,%d1
	tst.b %d1
	seq %d1
	mvs.b %d1,%d1
	neg.l %d1
	and.l %d1,%d0
	cmp.l #1081903587,%a0
	jne .L505
	move.b jn_mailbox+8,%d1
	tst.l %d0
	jne .L506
	tst.b %d1
	jeq .L507
	move.b %d0,jn_mailbox+10
.L507:
	clr.b %d1
	move.b %d1,jn_mailbox+8
.L508:
	move.b jn_mailbox+10,%d0
	jeq .L510
	subq.l #1,%d0
	move.b %d0,jn_mailbox+10
.L511:
	tst.b %d3
	jeq .L520
	move.l #fm_fmt_d,%d5
	move.l %a6,64(%sp)
	move.l %d5,60(%sp)
	jra .L537
.L506:
	tst.b %d1
	jeq .L508
	move.b jn_mailbox+9,%d1
	jeq .L511
	move.l %a6,%d0
	tst.l %a6
	jge .L517
	clr.l %d0
.L517:
	mvz.b %d1,%d1
	cmp.l %d1,%d0
	jlt .L518
	move.l %d1,%d0
	subq.l #1,%d0
.L518:
	moveq #10,%d1
	muls.l %d0,%d1
	move.l %d1,%a0
	add.l #jn_mailbox+37,%a0
	tst.b (%a0)
	jeq .L522
	mulu.w #10,%d0
	add.l #jn_mailbox+37,%d0
.L519:
	move.l #ext_fmt_s,%d1
	move.l %d0,64(%sp)
	move.l %d1,60(%sp)
.L537:
	move.l %d2,56(%sp)
	movem.l (%sp),#17468
	lea (52,%sp),%sp
	jmp 1074365954
.L510:
	jsr ext_ui_lock
	tst.l %d0
	jeq .L511
	moveq #16,%d0
	move.l #-260222380,%d5
	mov3q.l #5,%a0
	move.l %d5,30(%sp)
	move.l #1081903566,%a1
	move.b %d0,34(%sp)
.L512:
	move.b (%a0,%a1.l),%d0
	jeq .L513
	moveq #127,%d1
	addq.l #1,%a0
	and.l %d1,%d0
	moveq #20,%d5
	move.b %d0,29(%a0,%sp.l)
	cmp.l %a0,%d5
	jne .L512
.L513:
	moveq #-9,%d1
	move.l %a0,%d0
	addq.l #1,%d0
	move.b %d1,30(%sp,%a0.l)
	move.l #1081903571,%a0
.L515:
	move.b (%a0),(%a2,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L515
	moveq #-56,%d5
	lea (30,%sp),%a2
	move.l %a2,-(%sp)
	move.l %d0,-(%sp)
	move.b %d5,jn_mailbox+10
	jsr 1073752544
	addq.l #8,%sp
	tst.b %d3
	jeq .L521
	moveq #24,%d0
.L516:
	move.b %d0,34(%sp)
	moveq #-9,%d0
	move.b %d0,35(%sp)
	move.l %a2,-(%sp)
	mov3q.l #6,-(%sp)
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
	jra .L511
.L521:
	moveq #19,%d0
	jra .L516
.L522:
	move.l #jn_empty,%d0
	jra .L519
.L520:
	move.l %d2,64(%sp)
	move.l %d4,60(%sp)
	movem.l (%sp),#17468
	move.l 24(%sp),%d1
	move.l %d1,56(%sp)
	lea (52,%sp),%sp
	jra jn_patch_text
	.size	pat_text, .-pat_text
	.align	2
	.globl	jn_pat_text
	.type	jn_pat_text, @function
jn_pat_text:
	clr.l -(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	jsr pat_text
	lea (16,%sp),%sp
	rts
	.size	jn_pat_text, .-jn_pat_text
	.align	2
	.globl	fm_pat_text
	.type	fm_pat_text, @function
fm_pat_text:
	mov3q.l #1,-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	jsr pat_text
	lea (16,%sp),%sp
	rts
	.size	fm_pat_text, .-fm_pat_text
	.section	.extl,"ax",@progbits
	.align	2
	.globl	jn_descriptors
	.type	jn_descriptors, @function
jn_descriptors:
	lea (-24,%sp),%sp
	movem.l #3132,(%sp)
	move.l #jn_long,%d4
	mov3q.l #-1,%d2
	move.l #jn_short,%d3
	move.l #1075594928,%a2
	lea copy_desc,%a3
.L542:
	move.l %d2,%d1
	mov3q.l #5,%d5
	mvz.w #410,%d0
	add.l #383,%d1
	cmp.l %d2,%d5
	jcs .L541
	moveq #40,%d0
.L541:
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	jsr (%a3)
	move.l %d4,40(%a2)
	move.l %d3,48(%a2)
	addq.l #1,%d2
	move.l #jn_name,%d0
	add.l #11,%d4
	move.l %d0,44(%a2)
	lea (52,%a2),%a2
	addq.l #4,%d3
	addq.l #8,%sp
	mov3q.l #7,%d5
	cmp.l %d2,%d5
	jne .L542
	movem.l (%sp),#3132
	move.l #jn_pat_text,%d0
	move.l %d0,1100662272
	lea (24,%sp),%sp
	rts
	.size	jn_descriptors, .-jn_descriptors
	.section	.exto
	.align	2
	.globl	ext_gate
	.type	ext_gate, @function
ext_gate:
	link.w %fp,#-12
	move.l 8(%fp),%d0
	mov3q.l #7,%d1
	move.l %d2,-(%sp)
	move.l #1076432344,%a0
	lea ext_state,%a1
	mov3q.l #-1,%d2
	and.l %d0,%d1
	mvz.b (%a0,%d0.l),%d0
	mulu.w #12,%d0
	move.l %d0,%a0
	moveq #70,%d0
	muls.l %d1,%d0
	add.l #-2147418536,%a0
	cmp.l (%a0),%d2
	jne .L546
	cmp.l 8(%a0),%d2
	jne .L546
	cmp.l 4(%a0),%d2
	jeq .L547
	tst.l 1079807120
	jeq .L547
.L546:
	moveq #1,%d1
	move.b %d1,69(%a1,%d0.l)
.L548:
	move.l -16(%fp),%d2
	unlk %fp
	jra ext_project
.L547:
	add.l %d0,%a1
	lea (69,%a1),%a0
	move.l %a0,-12(%fp)
	tst.b (%a0)
	jeq .L548
	tst.b 66(%a1)
	jne .L548
	move.l #-260222380,%d0
	move.l %d0,-7(%fp)
	moveq #-9,%d0
	moveq #17,%d2
	mov3q.l #7,-(%sp)
	pea -7(%fp)
	move.b %d1,-2(%fp)
	move.b %d0,-1(%fp)
	move.b %d2,-3(%fp)
	jsr ext_try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L548
	move.l -12(%fp),%a0
	clr.b (%a0)
	jra .L548
	.size	ext_gate, .-ext_gate
	.section	.ext7
	.align	2
	.globl	dsp_excite
	.type	dsp_excite, @function
dsp_excite:
	lea (-124,%sp),%sp
	movem.l #23676,(%sp)
	move.l 136(%sp),%a3
	mvz.b 8(%a3),%d0
	muls.w #11,%d0
	asr.l #7,%d0
	move.l %d0,%a6
	mov3q.l #1,%d0
	cmp.l %a6,%d0
	jne .L560
	move.l #1076432344,%a0
	move.l 128(%sp),%a1
	mvz.b (%a1,%a0.l),%d0
	move.l #1075573068,%a0
	move.l (%a0,%d0.l*4),%d2
.L561:
	clr.l %d0
	lea (40,%sp),%a2
.L563:
	lea (%a3,%d0.l),%a0
	moveq #84,%d1
	move.w (%a0),(%a2,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d1
	jne .L563
	move.l %d2,%d0
	clr.l %d1
	lsl.l #5,%d0
	lea dsp_x_word,%a4
	move.l %d0,%a1
	add.l #1094563324,%a1
.L567:
	move.l (%a1),%d0
	tst.l %d0
	jle .L564
	moveq #52,%d3
	mov3q.l #4,%d4
	muls.l %d3,%d0
	move.l %d0,%a0
	add.l #1075575064,%a0
	cmp.l %d1,%d4
	jge .L565
	move.l 16(%a0),%d0
.L566:
	move.w %d0,(%a2,%d1.l*2)
.L564:
	addq.l #1,%d1
	addq.l #4,%a1
	moveq #8,%d5
	cmp.l %d1,%d5
	jne .L567
	move.l #1076429692,%a0
	move.l 140(%sp),-(%sp)
	move.l (%a0,%d2.l*4),%a0
	move.l %a2,-(%sp)
	move.l 140(%sp),-(%sp)
	move.l 140(%sp),-(%sp)
	jsr (%a0)
	lea (16,%sp),%sp
.L559:
	move.l %a6,%d0
	movem.l (%sp),#23676
	lea (124,%sp),%sp
	rts
.L560:
	mov3q.l #2,%d0
	cmp.l %a6,%d0
	jne .L568
	moveq #15,%d2
	jra .L561
.L565:
	move.l 8(%a0),%d0
	moveq #127,%d6
	move.l 12(%a0),%a0
	sub.l %d0,%a0
	move.l %a0,%d5
	divs.l %d6,%d5
	mvz.b (%a4,%d1.l),%d3
	mvz.b (%a3,%d3.l*2),%d3
	muls.l %d5,%d3
	add.l %d3,%d0
	jra .L566
.L568:
	sub.l %a6,%a6
	jra .L559
	.size	dsp_excite, .-dsp_excite
	.section	.extc,"ax",@progbits
	.align	2
	.globl	fm_descriptors
	.type	fm_descriptors, @function
fm_descriptors:
	lea (-24,%sp),%sp
	movem.l #7196,(%sp)
	mvz.w #374,%d4
	lea fm_look,%a3
	move.l #fm_long,%d3
	move.l #fm_short,%d2
	move.l #1075594512,%a2
	lea copy_desc,%a4
.L572:
	mvs.w (%a3)+,%d0
	lea (52,%a2),%a2
	move.l %d0,-(%sp)
	move.l %d4,-(%sp)
	jsr (%a4)
	move.l %d3,-12(%a2)
	move.l %d2,-4(%a2)
	addq.l #1,%d4
	move.l #fm_sname,%d0
	add.l #9,%d3
	move.l %d0,-8(%a2)
	addq.l #4,%d2
	addq.l #8,%sp
	cmp.l #1075594928,%a2
	jne .L572
	move.l #fm_pat_text,%d0
	movem.l (%sp),#7196
	move.l %d0,1100661600
	lea (24,%sp),%sp
	rts
	.size	fm_descriptors, .-fm_descriptors
	.section	.ext9
	.align	2
	.globl	jn_sysex
	.type	jn_sysex, @function
jn_sysex:
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.l 16(%sp),%a0
	moveq #21,%d3
	move.l 20(%sp),%d1
	move.b 4(%a0),%d0
	mvz.b %d0,%d2
	cmp.l %d2,%d3
	jne .L575
	moveq #12,%d4
	cmp.l %d1,%d4
	jge .L576
	move.b 5(%a0),%d0
	mov3q.l #7,%d1
	move.l #1076432344,%a1
	moveq #11,%d2
	and.l %d1,%d0
	move.b (%a1,%d0.l),%d3
	mvz.b %d3,%d0
	cmp.l %d0,%d2
	jcs .L576
	move.l #-2147423744,%a1
	moveq #41,%d4
	mvz.b (%a1,%d0.l),%d0
	cmp.l %d0,%d4
	jne .L576
	move.b jn_mailbox+11,%d0
	addq.l #1,%d0
	move.b %d0,jn_mailbox+11
	clr.l %d1
	lea jn_mailbox+13,%a1
.L577:
	move.b 6(%a0,%d1.l),%d2
	moveq #127,%d4
	addq.l #1,%d1
	and.l %d4,%d2
	move.b %d2,-1(%a1,%d1.l)
	mov3q.l #6,%d2
	cmp.l %d1,%d2
	jne .L577
	move.b %d3,jn_mailbox+12
	addq.l #1,%d0
	move.b %d0,jn_mailbox+11
.L576:
	movem.l (%sp),#28
	mov3q.l #1,%d0
	lea (12,%sp),%sp
	rts
.L575:
	move.l %d0,%d2
	add.l #-22,%d2
	mvz.b %d2,%d2
	lsr.l #1,%d2
	jne .L576
	mov3q.l #7,%d4
	cmp.l %d1,%d4
	jge .L576
	tst.b 5(%a0)
	jeq .L578
	lea jn_mailbox+37,%a1
	moveq #127,%d0
.L579:
	clr.b (%a1)
	subq.l #1,%d0
	lea (10,%a1),%a1
	tst.l %d0
	jne .L579
	move.b 6(%a0),%d0
	jpl .L580
	moveq #127,%d0
.L580:
	move.b %d0,jn_mailbox+9
	move.b 4(%a0),%d0
	add.l #-22,%d0
	move.b %d0,jn_mailbox+19
	moveq #1,%d0
	move.b %d0,jn_mailbox+8
.L581:
	subq.l #1,%d1
	addq.l #7,%a0
	moveq #8,%d2
.L582:
	move.l %d2,%d0
	add.l #12,%d0
	cmp.l %d1,%d0
	jge .L576
	move.b (%a0),%d0
	moveq #126,%d4
	mvz.b %d0,%d3
	cmp.l %d3,%d4
	jcs .L583
	ext.w %d0
	mulu.w #10,%d0
	move.l %d0,%a1
	clr.l %d0
	add.l #jn_mailbox+37,%a1
.L584:
	move.b 1(%a0,%d0.l),%d3
	jeq .L585
	move.b %d3,(%a1,%d0.l)
	addq.l #1,%d0
	moveq #9,%d3
	cmp.l %d0,%d3
	jne .L584
.L585:
	clr.b %d4
	move.b %d4,(%a1,%d0.l)
.L583:
	add.l #14,%d2
	lea (14,%a0),%a0
	jra .L582
.L578:
	moveq #22,%d2
	eor.l %d2,%d0
	mvz.b jn_mailbox+19,%d2
	tst.b %d0
	sne %d0
	neg.l %d0
	mvz.b %d0,%d0
	cmp.l %d2,%d0
	jne .L576
	jra .L581
	.size	jn_sysex, .-jn_sysex
	.section	.exto
	.align	2
	.globl	us_set
	.type	us_set, @function
us_set:
	subq.l #4,%sp
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 24(%sp),%d1
	move.l 16(%sp),%d2
	move.l %d1,8(%sp)
	move.l 28(%sp),%d3
	move.l 20(%sp),-(%sp)
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	jsr 1074918394
	jsr 1075398168
	lea (12,%sp),%sp
	move.l %d3,28(%sp)
	move.l %d2,20(%sp)
	move.l 8(%sp),%d1
	move.l %d0,16(%sp)
	move.l %d1,24(%sp)
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	addq.l #4,%sp
	jmp 1073952092
	.size	us_set, .-us_set
	.section	.us2
	.align	2
	.type	us_writeback, @function
us_writeback:
	lea (-56,%sp),%sp
	movem.l #31868,(%sp)
	clr.l %d4
	clr.l %d5
	lea us,%a4
.L605:
	move.l us+36,%a0
	add.l %d4,%a0
	move.b 1(%a0),%d1
	btst #0,%d1
	jne .L595
	mvz.b 2(%a0),%d0
	mvz.b %d1,%d3
	cmp.l %d0,%d3
	jeq .L595
	move.w 4(%a0),%d2
	move.b (%a0),%d0
	move.w %d0,%a6
	clr.l %d0
.L596:
	lea 6(%a0,%d0.l),%a1
	moveq #16,%d6
	move.b (%a1),40(%sp,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d6
	jne .L596
	mvz.b 1(%a0),%d0
	cmp.l %d0,%d3
	jne .L595
	move.b %d1,2(%a0)
	move.w %a6,%d0
	move.l #-2147423744,%a0
	mvz.b (%a0,%d5.l),%d1
	mvz.b %d0,%d3
	move.l %d3,%d0
	add.l #34,%d0
	cmp.l %d1,%d0
	jne .L595
	add.l #-35,%d0
	move.l (%a4,%d0.l*4),%a2
	tst.l %a2
	jeq .L595
	move.l %d0,-(%sp)
	jsr us_params
	addq.l #4,%sp
	tst.l %d0
	jne .L597
	mvz.b %d2,%d2
.L597:
	lsl.l #3,%d3
	mvz.w %d2,%d2
	lea us_p2rec,%a3
	sub.l %a6,%a6
	lea (36,%a2),%a2
	lea us_set,%a5
	add.l #326,%d3
.L604:
	move.l %a6,%d0
	btst %d0,%d2
	jeq .L598
	mvz.b 40(%sp,%a6.l),%d1
	tst.b (%a2)
	jeq .L606
	mvz.b 4(%a2),%d0
	cmp.l %d0,%d1
	jlt .L600
	mvz.b 5(%a2),%d0
.L599:
	cmp.l %d0,%d1
	jge .L600
	move.l %d1,%d0
.L600:
	lsl.l #8,%d0
	mov3q.l #7,%d1
	cmp.l %a6,%d1
	jlt .L602
	move.l %d3,%d1
	add.l %a6,%d1
.L603:
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	pea 9(%a6)
	move.l %d5,-(%sp)
	jsr (%a5)
	lea (16,%sp),%sp
.L598:
	addq.l #1,%a6
	addq.l #2,%a3
	lea (28,%a2),%a2
	moveq #16,%d6
	cmp.l %a6,%d6
	jne .L604
.L595:
	addq.l #1,%d5
	add.l #28,%d4
	moveq #12,%d0
	cmp.l %d5,%d0
	jne .L605
	movem.l (%sp),#31868
	lea (56,%sp),%sp
	rts
.L606:
	moveq #127,%d0
	jra .L599
.L602:
	mvs.w -16(%a3),%d1
	jra .L603
	.size	us_writeback, .-us_writeback
	.section	.us6
	.align	2
	.type	us_defaults, @function
us_defaults:
	lea (-48,%sp),%sp
	movem.l #31996,(%sp)
	move.l 56(%sp),%d3
	lea us,%a0
	move.l (%a0,%d3.l*4),%a3
	move.l %d3,-(%sp)
	lea (36,%a3),%a2
	jsr us_params
	addq.l #4,%sp
	tst.l %d0
	jeq .L624
	moveq #16,%d6
.L617:
	mvz.w %d3,%d4
	move.w 34(%a3),%a3
	move.w #18,%a4
	mvz.b 63(%sp),%d5
	lsl.l #3,%d4
	sub.l %a6,%a6
	lea us_p2rec-34,%a5
	move.w %a3,46(%sp)
	lea us_kit_sound,%a3
	add.l #334,%d4
.L622:
	tst.b (%a2)
	jeq .L625
	move.b 6(%a2),%d2
.L618:
#APP
| 2184 "ext.c" 1
	move.w %sr,%d7
	move.l %d7,%d1
	ori.l #0x0700,%d1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	move.l %d5,-(%sp)
	move.l %d3,-(%sp)
	move.l 60(%sp),-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	move.l %a6,%d1
	add.l #9,%d1
	move.l %d0,%a1
	tst.l %d0
	jeq .L619
	clr.b %d0
	move.b %d2,(%a1,%a4.l)
	move.b %d0,1(%a1,%a4.l)
.L619:
#APP
| 2189 "ext.c" 1
	move.w %d7,%sr
| 0 "" 2
#NO_APP
	mvz.b %d2,%d2
	mov3q.l #7,%d0
	lsl.l #8,%d2
	cmp.l %a6,%d0
	jlt .L620
	move.l %d4,%d0
	add.l %a6,%d0
.L621:
	move.l %d2,-(%sp)
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	move.l 64(%sp),-(%sp)
	jsr us_set
	addq.l #1,%a6
	lea (28,%a2),%a2
	addq.l #2,%a4
	lea (16,%sp),%sp
	cmp.l %d6,%a6
	jne .L622
#APP
| 2218 "ext.c" 1
	move.w %sr,%d2
	move.l %d2,%d1
	ori.l #0x0700,%d1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	move.l %d5,-(%sp)
	move.l %d3,-(%sp)
	move.l 60(%sp),-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L623
	move.w 46(%sp),-(%sp)
	clr.w -(%sp)
	clr.l -(%sp)
	pea -20(%a0)
	pea sc_tag
	jsr core_store_set
	lea (16,%sp),%sp
.L623:
#APP
| 2222 "ext.c" 1
	move.w %d2,%sr
| 0 "" 2
#NO_APP
	movem.l (%sp),#31996
	lea (48,%sp),%sp
	rts
.L624:
	moveq #8,%d6
	jra .L617
.L625:
	moveq #64,%d2
	jra .L618
.L620:
	mvs.w (%a5,%a4.l),%d0
	jra .L621
	.size	us_defaults, .-us_defaults
	.align	2
	.type	md_store.constprop.0, @function
md_store.constprop.0:
	lea (-16,%sp),%sp
	move.l 20(%sp),%d0
	addq.l #1,%d0
	movem.l #15360,(%sp)
	move.b %d0,md_wr
#APP
| 2990 "ext.c" 1
	move.w %sr,%d0
	move.l %d0,%d1
	ori.l #0x0700,%d1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	move.l %d0,%a3
	mvz.b 31(%sp),%d0
	move.l %d0,-(%sp)
	mov3q.l #7,-(%sp)
	move.l 28(%sp),-(%sp)
	jsr us_kit_sound
	lea (12,%sp),%sp
	move.l %d0,%a2
	tst.l %d0
	jne .L634
	move.l %a3,%d1
#APP
| 2998 "ext.c" 1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
.L635:
	tst.l %a2
	sne %d0
	clr.b %d1
	movem.l (%sp),#15360
	mvs.b %d0,%d0
	move.b %d1,md_wr
	neg.l %d0
	lea (16,%sp),%sp
	rts
.L634:
	lea (18,%a2),%a0
	clr.l %d0
.L637:
	move.l 24(%sp),%a1
	moveq #14,%d1
	move.b (%a1,%d0.l),(%a0)
	cmp.l %d0,%d1
	jeq .L643
	moveq #15,%d1
	cmp.l %d0,%d1
	jne .L644
	moveq #68,%d1
.L636:
	move.b %d1,1(%a0)
	addq.l #1,%d0
	addq.l #2,%a0
	moveq #16,%d1
	cmp.l %d0,%d1
	jne .L637
	pea 8781.w
	clr.l -(%sp)
	pea -20(%a2)
	pea sc_tag
	jsr core_store_set
	move.l %a3,%d0
#APP
| 2998 "ext.c" 1
	move.w %d0,%sr
| 0 "" 2
#NO_APP
	lea us_p2rec,%a4
	sub.l %a3,%a3
	lea (16,%sp),%sp
	lea us_set,%a5
.L642:
	move.l 24(%sp),%a0
	moveq #14,%d1
	mvz.b (%a0,%a3.l),%d0
	lsl.l #8,%d0
	cmp.l %a3,%d1
	jne .L638
	moveq #77,%d1
.L647:
	or.l %d1,%d0
.L639:
	mvs.w -16(%a4),%d1
	jra .L641
.L643:
	moveq #77,%d1
	jra .L636
.L644:
	clr.b %d1
	jra .L636
.L638:
	moveq #15,%d1
	cmp.l %a3,%d1
	jne .L640
	moveq #68,%d1
	jra .L647
.L640:
	mov3q.l #7,%d1
	cmp.l %a3,%d1
	jlt .L639
	move.l %a3,%d1
	add.l #390,%d1
.L641:
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	pea 9(%a3)
	move.l 32(%sp),-(%sp)
	jsr (%a5)
	addq.l #1,%a3
	addq.l #2,%a4
	lea (16,%sp),%sp
	moveq #16,%d0
	cmp.l %a3,%d0
	jne .L642
	jra .L635
	.size	md_store.constprop.0, .-md_store.constprop.0
	.align	2
	.type	md_setup, @function
md_setup:
	lea (-32,%sp),%sp
	movem.l #19460,(%sp)
	move.l 40(%sp),%a2
	pea 16.w
	lea (20,%sp),%a3
	move.l %a3,-(%sp)
	jsr us_zero
	addq.l #8,%sp
	tst.l %a2
	jeq .L653
	move.b 18(%a2),%d0
	moveq #127,%d1
	moveq #11,%d2
	and.l %d1,%d0
	muls.l %d2,%d0
	lsr.l #7,%d0
	lsl.l #2,%d0
	move.l %d0,%a6
	add.l #md_map,%a6
	move.b (%a6),%d0
.L649:
	mvz.b %d0,%d0
	pea 8.w
	lsl.l #3,%d0
	add.l #md_defaults,%d0
	move.l %d0,-(%sp)
	move.l %a3,-(%sp)
	jsr us_copy
	lea (12,%sp),%sp
	tst.l %a2
	jeq .L650
	lea (20,%a2),%a2
	clr.l %d0
.L651:
	mvz.b 3(%a6),%d1
	cmp.l %d1,%d0
	jlt .L652
.L650:
	move.b 1(%a6),24(%sp)
	moveq #100,%d0
	move.b 2(%a6),25(%sp)
	move.b %d0,26(%sp)
	mvz.b 47(%sp),%d0
	move.l %d0,-(%sp)
	move.l %a3,-(%sp)
	move.l 44(%sp),-(%sp)
	jsr (md_store.constprop.0)
	movem.l 12(%sp),#19460
	lea (44,%sp),%sp
	rts
.L653:
	clr.b %d0
	lea md_map,%a6
	jra .L649
.L652:
	move.b (%a2),%d1
	moveq #127,%d2
	addq.l #2,%a2
	and.l %d2,%d1
	move.b %d1,(%a3,%d0.l)
	addq.l #1,%d0
	jra .L651
	.size	md_setup, .-md_setup
	.align	2
	.type	md_tick.constprop.0, @function
md_tick.constprop.0:
	lea (-44,%sp),%sp
	movem.l #31996,(%sp)
	move.l us+36,%a4
	move.b us+64,%d5
	tst.l %a4
	jeq .L658
	move.l us+28,%a3
	tst.l %a3
	jeq .L658
	addq.l #3,%a4
	clr.l %d3
	sub.l %a5,%a5
	move.l #sc_tag,%d4
	lea core_store_get,%a6
.L668:
	move.l #-2147423744,%d7
	move.b (%a5,%d7.l),%d1
	move.l %a5,%d6
	moveq #42,%d7
	move.b (%a4),%d2
	move.l -2147457096,%d0
	addq.l #1,%a5
	mvz.b %d1,%d1
	cmp.l %d1,%d7
	jeq .L660
	mvz.b %d2,%d2
	mov3q.l #5,%d0
	cmp.l %d2,%d0
	jcc .L661
.L667:
	clr.b (%a4)
	jra .L661
.L660:
	moveq #127,%d1
	moveq #42,%d7
	and.l %d1,%d0
	mulu.w #2531,%d0
	add.l %d3,%d0
	move.l %d0,%a2
	add.l #1092966689,%a2
	mvz.b 84(%a2),%d1
	cmp.l %d1,%d7
	jne .L661
	mvz.b us+63,%d1
	cmp.l %d1,%a5
	jeq .L661
	clr.l -(%sp)
	add.l #1092966669,%d0
	move.l %d0,-(%sp)
	move.l %d4,-(%sp)
	jsr (%a6)
	lea (12,%sp),%sp
	cmp.l #8781,%d0
	jeq .L663
	tst.b 46(%a2)
	jne .L663
	mvz.b 47(%a2),%d0
	moveq #77,%d1
	cmp.l %d0,%d1
	jne .L663
	tst.b 48(%a2)
	jne .L663
	mvz.b 49(%a2),%d0
	moveq #68,%d7
	cmp.l %d0,%d7
	jne .L663
#APP
| 3049 "ext.c" 1
	move.w %sr,%d0
	move.l %d0,%d1
	ori.l #0x0700,%d1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	move.l %d0,%a2
	mvz.b %d5,%d0
	move.l %d0,-(%sp)
	mov3q.l #7,-(%sp)
	move.l %d6,-(%sp)
	jsr us_kit_sound
	lea (12,%sp),%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L665
	pea 8781.w
	clr.l -(%sp)
	pea -20(%a0)
	move.l %d4,-(%sp)
	jsr core_store_set
	lea (16,%sp),%sp
.L665:
	move.l %a2,%d1
#APP
| 3051 "ext.c" 1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	moveq #127,%d0
	and.l -2147457096,%d0
	mulu.w #2531,%d0
	move.l %d0,%a2
	add.l #1092966689,%a2
	add.l %d3,%a2
.L663:
	mvz.b %d2,%d2
	mov3q.l #5,%d7
	cmp.l %d2,%d7
	jcc .L661
	moveq #9,%d0
	cmp.l %d2,%d0
	jne .L678
	clr.l -(%sp)
	pea -20(%a2)
	move.l %d4,-(%sp)
	jsr (%a6)
	lea (12,%sp),%sp
	cmp.l #8781,%d0
	jeq .L667
.L666:
	mvz.b %d5,%d0
	move.l %d0,-(%sp)
	move.l %a2,-(%sp)
	move.l %d6,-(%sp)
	jsr md_setup
	lea (12,%sp),%sp
	tst.l %d0
	jne .L667
.L661:
	lea (28,%a4),%a4
	add.l #152,%d3
	moveq #12,%d1
	cmp.l %a5,%d1
	jne .L668
	mvz.b 1093765506,%d1
	moveq #11,%d2
	cmp.l %d1,%d2
	jge .L669
	clr.l %d1
.L669:
	move.l #-2147423744,%a0
	moveq #42,%d3
	mvz.b (%a0,%d1.l),%d2
	move.l -2147457096,%d0
	cmp.l %d2,%d3
	jne .L658
	mvz.b us+63,%d2
	move.l %d1,%a0
	addq.l #1,%a0
	cmp.l %d2,%a0
	jeq .L658
	moveq #127,%d7
	and.l %d7,%d0
	mulu.w #152,%d1
	clr.l -(%sp)
	lea md,%a4
	mulu.w #2531,%d0
	move.l %d0,%d2
	add.l %d1,%d2
	move.l %d2,%a0
	add.l #1092966669,%a0
	move.l %a0,-(%sp)
	pea sc_tag
	jsr core_store_get
	mvz.b md+4,%d1
	lea (12,%sp),%sp
	cmp.l #8781,%d0
	jeq .L670
	subq.l #1,%d1
	tst.l %d1
	jeq .L658
	clr.b %d2
	moveq #1,%d1
	move.b %d2,us+60
	movem.l (%sp),#31996
	move.b %d1,md+4
	lea (44,%sp),%sp
	jra dd_descriptors
.L678:
	sub.l %a2,%a2
	jra .L666
.L670:
	move.l %d2,%a2
	subq.l #2,%d1
	add.l #1092966689,%a2
	tst.l %d1
	jeq .L671
	moveq #2,%d7
	mov3q.l #7,-(%sp)
	move.b %d7,md+4
	jsr us_slot_records
	clr.w %d0
	addq.l #4,%sp
	move.w %d0,md
.L671:
	move.b 36(%a2),%d1
	move.b 34(%a2),%d0
	moveq #127,%d2
	mov3q.l #3,%d3
	and.l %d2,%d1
	and.l %d2,%d0
	muls.l %d3,%d0
	mvz.w (%a4),%d3
	move.l %d0,%d2
	asr.l #7,%d2
	move.l %d2,%d0
	lsl.l #8,%d0
	or.l %d1,%d0
	bset #15,%d0
	cmp.l %d0,%d3
	jeq .L672
	clr.b %d7
	move.w %d0,(%a4)
	move.b %d7,md+2
.L672:
	move.b md+2,%d0
	jeq .L673
	subq.l #1,%d0
.L712:
	move.b %d0,md+2
.L674:
	move.b md+3,%d0
	jeq .L675
	subq.l #1,%d0
.L713:
	move.b %d0,md+3
.L658:
	movem.l (%sp),#31996
	lea (44,%sp),%sp
	rts
.L673:
	move.l %d1,-(%sp)
	clr.l -(%sp)
	mvz.b (%a3),%d0
	move.l %d2,%a0
	move.l %d0,-(%sp)
	pea 64(%a0)
	jsr us_ask
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L674
	moveq #40,%d0
	jra .L712
.L675:
	move.b (%a3),%d3
	jeq .L658
	mvz.w 34(%a3),%d0
	cmp.l %d0,%d2
	jne .L658
	mvz.b 1(%a3),%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L658
	tst.b 267(%a3)
	jeq .L676
	pea 8.w
	move.l %a3,-(%sp)
	jsr us_has_enum
	addq.l #8,%sp
	tst.l %d0
	jeq .L680
.L676:
	tst.b 295(%a3)
	jeq .L658
	pea 9.w
	move.l %a3,-(%sp)
	jsr us_has_enum
	addq.l #8,%sp
	tst.l %d0
	jne .L658
	moveq #9,%d0
.L677:
	mvz.b %d3,%d3
	move.l %d0,-(%sp)
	mov3q.l #1,-(%sp)
	move.l %d2,%a0
	move.l %d3,-(%sp)
	pea 64(%a0)
	jsr us_ask
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L658
	moveq #4,%d0
	jra .L713
.L680:
	moveq #8,%d0
	jra .L677
	.size	md_tick.constprop.0, .-md_tick.constprop.0
	.section	.extq
	.align	2
	.globl	diag_desc
	.type	diag_desc, @function
diag_desc:
	pea 410.w
	pea 444.w
	jsr copy_desc
	addq.l #8,%sp
	move.l #diag_text,%d0
	move.l %d0,1100667480
	rts
	.size	diag_desc, .-diag_desc
	.section	.exto
	.align	2
	.globl	mod_desc
	.type	mod_desc, @function
mod_desc:
	pea 410.w
	pea 444.w
	jsr copy_desc
	addq.l #8,%sp
	move.l #mod_text,%d0
	move.l %d0,1100667480
	move.l #mod_long,%d0
	move.l %d0,1075598192
	move.l #mod_short,%d0
	move.l %d0,1075598200
	rts
	.size	mod_desc, .-mod_desc
	.section	.ext7
	.align	2
	.globl	dsp_descriptors2
	.type	dsp_descriptors2, @function
dsp_descriptors2:
	lea (-12,%sp),%sp
	movem.l #7168,(%sp)
	move.w #430,%a3
	lea copy_desc,%a4
	move.l %a4,%a2
.L717:
	pea 410.w
	move.l %a3,-(%sp)
	jsr (%a4)
	addq.l #1,%a3
	addq.l #8,%sp
	cmp.l #438,%a3
	jne .L717
	move.l #dsp_out_text,%d0
	mov3q.l #6,%a3
	move.l %d0,1100666556
	lea dsps_rec,%a4
.L718:
	pea 410.w
	mvs.w (%a4)+,%d0
	subq.l #1,%a3
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	tst.l %a3
	jne .L718
	move.l #dsp_engine_text,%d0
	move.l %d0,1100665128
	pea 100.w
	pea 420.w
	jsr (%a2)
	pea 101.w
	move.w #441,%a3
	pea 421.w
	jsr (%a2)
	lea (16,%sp),%sp
.L719:
	pea -402(%a3)
	move.l %a3,-(%sp)
	jsr (%a2)
	addq.l #1,%a3
	addq.l #8,%sp
	cmp.l #449,%a3
	jne .L719
	pea 410.w
	pea 443.w
	jsr (%a2)
	pea 410.w
	pea 441.w
	jsr (%a2)
	mvz.w #441,%d0
	clr.l 1075597908
	lea (16,%sp),%sp
	move.l %d0,1076396832
#APP
| 896 "ext.c" 1
	movel #P_DIAG,%d0
| 0 "" 2
#NO_APP
	tst.l %d0
	jeq .L720
	movem.l (%sp),#7168
	lea (12,%sp),%sp
	jra diag_desc
.L720:
	movem.l (%sp),#7168
	lea (12,%sp),%sp
	jra mod_desc
	.size	dsp_descriptors2, .-dsp_descriptors2
	.section	.ext5
	.align	2
	.globl	dsp_descriptors
	.type	dsp_descriptors, @function
dsp_descriptors:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	mvz.w #449,%d2
	lea copy_desc,%a2
.L725:
	pea 410.w
	move.l %d2,-(%sp)
	jsr (%a2)
	addq.l #1,%d2
	addq.l #8,%sp
	cmp.l #455,%d2
	jne .L725
	move.l #dsp_engine_text,%d0
	move.l %d0,1100667900
	move.l #dsp_input_text,%d0
	move.l %d0,1100668236
	pea 100.w
	move.l %d2,-(%sp)
	jsr (%a2)
	pea 101.w
	pea 456.w
	jsr (%a2)
	lea (16,%sp),%sp
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	jra dsp_descriptors2
	.size	dsp_descriptors, .-dsp_descriptors
	.section	.ext2
	.align	2
	.globl	ext_descriptors
	.type	ext_descriptors, @function
ext_descriptors:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	pea 410.w
	pea 408.w
	lea copy_desc,%a2
	jsr (%a2)
	mvz.w #424,%d2
	move.l #ext_engine_text,%d0
	move.l %d0,1100664456
	pea 410.w
	pea 409.w
	jsr (%a2)
	pea 100.w
	pea 414.w
	jsr (%a2)
	pea 101.w
	pea 415.w
	jsr (%a2)
	lea (32,%sp),%sp
	pea 40.w
	pea 422.w
	jsr (%a2)
	pea 40.w
	pea 423.w
	jsr (%a2)
	lea (16,%sp),%sp
.L728:
	pea 410.w
	move.l %d2,-(%sp)
	jsr (%a2)
	addq.l #1,%d2
	addq.l #8,%sp
	cmp.l #429,%d2
	jne .L728
	pea 101.w
	move.l %d2,-(%sp)
	jsr (%a2)
	jsr dsp_descriptors
	jsr jn_descriptors
	addq.l #8,%sp
	moveq #1,%d0
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	move.b %d0,ext_desc_done
	rts
	.size	ext_descriptors, .-ext_descriptors
	.section	.extw,"ax",@progbits
	.align	2
	.globl	ext_vflag
	.type	ext_vflag, @function
ext_vflag:
	move.l 4(%sp),%d0
	moveq #17,%d1
	add.l #-35,%d0
	cmp.l %d0,%d1
	jcs .L732
	lea us_flag_tab,%a0
	mvz.b (%a0,%d0.l),%d0
.L730:
	rts
.L732:
	clr.l %d0
	jra .L730
	.size	ext_vflag, .-ext_vflag
	.section	.us1
	.align	2
	.globl	ext_midi_hold
	.type	ext_midi_hold, @function
ext_midi_hold:
	move.l 1073849316,%a1
	move.l 4(%sp),%d0
	tst.l %a1
	jeq .L734
	not.l %d0
	move.l %d0,4(%sp)
	jmp (%a1)
.L734:
	clr.l %d0
	rts
	.size	ext_midi_hold, .-ext_midi_hold
	.align	2
	.globl	us_page_record
	.type	us_page_record, @function
us_page_record:
	lea (-24,%sp),%sp
	moveq #12,%d1
	movem.l #7196,(%sp)
	move.l 28(%sp),%d4
	move.l %d4,%d0
	move.l 32(%sp),%d2
	add.l #-40,%d0
	cmp.l %d0,%d1
	jcs .L736
	mvz.w #6081,%d1
	btst %d0,%d1
	jeq .L736
	move.l 1073849312,%a0
	tst.l %a0
	jeq .L736
	clr.b %d0
	move.l %d4,-(%sp)
	move.b %d0,us+60
	jsr (%a0)
	addq.l #4,%sp
	moveq #40,%d1
	cmp.l %d4,%d1
	jne .L755
	mov3q.l #3,%d0
	cmp.l %d2,%d0
	jcc .L738
.L755:
	lea us_p2rec,%a0
	mvs.w (%a0,%d2.l*2),%d0
	jra .L735
.L736:
	move.l %d4,%d3
	moveq #16,%d1
	add.l #-35,%d3
	cmp.l %d3,%d1
	jcs .L738
	move.w .L741(%pc,%d3.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&17
.L741:
	.word .L746-.L741
	.word .L746-.L741
	.word .L746-.L741
	.word .L746-.L741
	.word .L746-.L741
	.word .L738-.L741
	.word .L738-.L741
	.word .L745-.L741
	.word .L744-.L741
	.word .L743-.L741
	.word .L742-.L741
	.word .L738-.L741
	.word .L738-.L741
	.word .L738-.L741
	.word .L738-.L741
	.word .L738-.L741
	.word .L740-.L741
.L744:
	move.l 1073849312,%a0
	tst.l %a0
	jeq .L747
	clr.b %d0
	pea 43.w
	move.b %d0,us+60
	jsr (%a0)
	addq.l #4,%sp
.L747:
	mov3q.l #-1,%d0
	jra .L735
.L743:
	lea ext_p2_order,%a0
.L770:
	move.l (%a0,%d2.l*4),%d0
.L735:
	movem.l (%sp),#7196
	lea (24,%sp),%sp
	rts
.L740:
	lea dsp_p2_order,%a0
	jra .L770
.L742:
	lea dsps_p2_order,%a0
	jra .L770
.L745:
	tst.l us+28
	jne .L748
.L738:
	clr.l %d0
	jra .L735
.L748:
	jsr md_old
	tst.l %d0
	jne .L738
.L751:
	mvz.b us+60,%d0
	lea us,%a0
	add.l #-34,%d4
	move.l (%a0,%d3.l*4),%a2
	cmp.l %d0,%d4
	jne .L749
	mvz.b us+61,%d1
	mvz.b (%a2),%d0
	cmp.l %d1,%d0
	jne .L749
.L753:
	subq.l #7,%d3
	tst.l %d3
	jne .L754
	tst.b (%a2)
	jne .L754
	mov3q.l #2,%d0
	cmp.l %d2,%d0
	jcc .L755
	jra .L747
.L746:
	move.l %d3,-(%sp)
	jsr us_params
	addq.l #4,%sp
	tst.l %d0
	jne .L751
	jra .L735
.L749:
	lea us_p2rec,%a3
	moveq #8,%d4
	lea us_record,%a4
.L752:
	mvs.w (%a3)+,%d1
	pea us_text
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	move.l %d1,-(%sp)
	jsr (%a4)
	addq.l #1,%d4
	lea (16,%sp),%sp
	moveq #16,%d0
	cmp.l %d4,%d0
	jne .L752
	move.l %d3,%d0
	addq.l #1,%d0
	move.b %d0,us+60
	move.b (%a2),us+61
	jra .L753
.L754:
	move.l %d2,%d0
	moveq #28,%d1
	addq.l #8,%d0
	muls.l %d1,%d0
	add.l %d0,%a2
	tst.b 36(%a2)
	jeq .L747
	tst.b 44(%a2)
	jne .L755
	jra .L747
	.size	us_page_record, .-us_page_record
	.section	.ext4
	.align	2
	.globl	ext_page_record_k
	.type	ext_page_record_k, @function
ext_page_record_k:
	move.l %d2,-(%sp)
	move.l 16(%sp),%d2
	move.l 8(%sp),-(%sp)
	jsr ext_view_machine
	move.l %d2,-(%sp)
	move.l %d0,-(%sp)
	jsr us_page_record
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L772
	jge .L771
	clr.l %d0
.L771:
	move.l (%sp)+,%d2
	rts
.L772:
	move.l #1074787700,%d0
	addq.l #1,%d2
	move.l #1076397116,%a0
	move.l %d0,%a1
	mvz.w (%a1),%d1
	lsl.l #2,%d2
	cmp.l #29195,%d1
	jeq .L775
	move.l 12(%sp),-(%sp)
	move.l %d0,%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l %d0,%a0
	move.l (%a0,%d2.l),%d0
	jra .L771
.L775:
	move.l 12(%sp),%d0
	moveq #36,%d1
	muls.l %d1,%d0
	add.l %d0,%a0
	move.l (%a0,%d2.l),%d0
	jra .L771
	.size	ext_page_record_k, .-ext_page_record_k
	.section	.us1
	.align	2
	.globl	us_page_title
	.type	us_page_title, @function
us_page_title:
	move.l %d2,-(%sp)
	moveq #16,%d0
	move.l 8(%sp),%d2
	add.l #-35,%d2
	cmp.l %d2,%d0
	jcs .L777
	move.w .L779(%pc,%d2.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&17
.L779:
	.word .L783-.L779
	.word .L783-.L779
	.word .L783-.L779
	.word .L783-.L779
	.word .L783-.L779
	.word .L777-.L779
	.word .L777-.L779
	.word .L782-.L779
	.word .L777-.L779
	.word .L781-.L779
	.word .L780-.L779
	.word .L777-.L779
	.word .L777-.L779
	.word .L777-.L779
	.word .L777-.L779
	.word .L777-.L779
	.word .L778-.L779
.L777:
	clr.l %d0
.L776:
	move.l (%sp)+,%d2
	rts
.L781:
	move.l #ext_p2_title,%d0
	jra .L776
.L778:
	move.l #dsp_p2_title,%d0
	jra .L776
.L780:
	move.l #dsps_p2_title,%d0
	jra .L776
.L782:
	jsr md_old
	tst.l %d0
	jne .L777
	mov3q.l #7,-(%sp)
	jsr us_params
	addq.l #4,%sp
	tst.l %d0
	jeq .L785
	move.l us+28,%d0
	move.l %d0,%a0
	tst.b 20(%a0)
	jeq .L785
.L793:
	add.l #20,%d0
	jra .L776
.L785:
	move.l #dd_long,%d0
	jra .L776
.L783:
	move.l %d2,-(%sp)
	jsr us_params
	addq.l #4,%sp
	tst.l %d0
	jeq .L776
	lea us,%a0
	move.l (%a0,%d2.l*4),%d0
	move.l %d0,%a0
	tst.b 20(%a0)
	jne .L793
	addq.l #4,%d0
	jra .L776
	.size	us_page_title, .-us_page_title
	.section	.ext4
	.align	2
	.globl	ext_page_title
	.type	ext_page_title, @function
ext_page_title:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a2
	move.l (%a2),%a0
	move.l %a2,-(%sp)
	move.l 104(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l %d0,%d2
	subq.l #4,%d0
	lsr.l #1,%d0
	jeq .L795
.L797:
	move.l %d2,-(%sp)
	jsr 1074787700
	addq.l #4,%sp
	move.l %d0,%a0
	move.l (%a0),%d0
.L794:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L795:
	move.l %a2,-(%sp)
	jsr ext_view_machine
	move.l %d0,-(%sp)
	jsr us_page_title
	addq.l #8,%sp
	tst.l %d0
	jeq .L797
	jra .L794
	.size	ext_page_title, .-ext_page_title
	.section	.us1
	.align	2
	.globl	us_param_record
	.type	us_param_record, @function
us_param_record:
	lea (-12,%sp),%sp
	moveq #16,%d1
	movem.l #28,(%sp)
	move.l 16(%sp),%d2
	move.l %d2,%d3
	move.l 20(%sp),%d4
	add.l #-17,%d3
	move.l %d4,%d0
	add.l #-35,%d0
	cmp.l %d0,%d1
	jcs .L802
	move.w .L804(%pc,%d0.l*2),%d1
	ext.l %d1
	jmp %pc@(2,%d1:l)
	.balignw 2,0x284c
	.swbeg	&17
.L804:
	.word .L808-.L804
	.word .L808-.L804
	.word .L808-.L804
	.word .L808-.L804
	.word .L808-.L804
	.word .L802-.L804
	.word .L802-.L804
	.word .L802-.L804
	.word .L807-.L804
	.word .L806-.L804
	.word .L805-.L804
	.word .L802-.L804
	.word .L802-.L804
	.word .L802-.L804
	.word .L802-.L804
	.word .L802-.L804
	.word .L803-.L804
.L806:
	add.l #405,%d2
.L801:
	move.l %d2,%d0
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L803:
	add.l #413,%d2
	jra .L801
.L805:
	tst.l %d3
	jeq .L816
	subq.l #2,%d3
	tst.l %d3
	jne .L810
.L811:
	mvz.w #441,%d2
	jra .L801
.L810:
	add.l #424,%d2
	jra .L801
.L807:
	mov3q.l #2,%d1
	cmp.l %d3,%d1
	jeq .L811
.L815:
	lea us_p2rec,%a0
	mvs.w (%a0,%d3.l*2),%d2
	jra .L801
.L808:
	move.l %d0,-(%sp)
	jsr us_params
	addq.l #4,%sp
	tst.l %d0
	jne .L815
.L812:
	tst.l 1073849312
	jeq .L814
	moveq #52,%d1
	cmp.l %d4,%d1
	jeq .L815
	move.l %d4,%d0
	mov3q.l #4,%d1
	add.l #-46,%d0
	cmp.l %d0,%d1
	jcc .L815
	moveq #40,%d0
	cmp.l %d4,%d0
	jne .L814
	mov3q.l #3,%d1
	cmp.l %d3,%d1
	jlt .L815
.L814:
	add.l #22,%d2
	jra .L801
.L802:
	moveq #42,%d0
	cmp.l %d4,%d0
	jne .L812
	jsr md_old
	tst.l %d0
	jne .L812
	jra .L815
.L816:
	moveq #39,%d2
	jra .L801
	.size	us_param_record, .-us_param_record
	.section	.ext4
	.align	2
	.globl	ext_param_record
	.type	ext_param_record, @function
ext_param_record:
	move.l %d2,-(%sp)
	moveq #41,%d2
	move.l 8(%sp),%d0
	move.l 12(%sp),%d1
	cmp.l %d0,%d2
	jcc .L833
.L836:
	clr.l %d0
.L832:
	move.l (%sp)+,%d2
	rts
.L833:
	move.l %d0,%a0
	mov3q.l #7,%d2
	lea (-9,%a0),%a0
	cmp.l %a0,%d2
	jcs .L835
	moveq #52,%d2
	cmp.l %d1,%d2
	jcs .L836
	lsl.l #3,%d1
	move.l #1094563324,%a0
	add.l %d1,%d0
	move.l -36(%a0,%d0.l*4),%d0
	jra .L832
.L835:
	move.l %d0,%a0
	mov3q.l #7,%d2
	lea (-17,%a0),%a0
	cmp.l %a0,%d2
	jcs .L837
	move.l %d1,12(%sp)
	move.l %d0,8(%sp)
	move.l (%sp)+,%d2
	jra us_param_record
.L837:
	move.l #1094563156,%a0
	move.l (%a0,%d0.l*4),%d0
	jra .L832
	.size	ext_param_record, .-ext_param_record
	.section	.us2
	.align	2
	.globl	us_sysex
	.type	us_sysex, @function
us_sysex:
	move.l %d2,-(%sp)
	moveq #23,%d2
	move.l 8(%sp),%a0
	move.l 12(%sp),%d0
	mvz.b 4(%a0),%d1
	cmp.l %d1,%d2
	jcs .L839
	move.l %d0,12(%sp)
	move.l %a0,8(%sp)
	move.l (%sp)+,%d2
	jra jn_sysex
.L839:
	mov3q.l #7,%d2
	cmp.l %d0,%d2
	jge .L840
	mvz.b 5(%a0),%d2
	move.l %d2,%a1
	mov3q.l #1,%d2
	cmp.l %a1,%d2
	jne .L840
	moveq #26,%d2
	cmp.l %d1,%d2
	jne .L841
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	jsr us_meta_in
.L844:
	addq.l #8,%sp
.L840:
	mov3q.l #1,%d0
	move.l (%sp)+,%d2
	rts
.L841:
	moveq #27,%d2
	cmp.l %d1,%d2
	jne .L842
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	jsr us_list_in
	jra .L844
.L842:
	moveq #28,%d2
	cmp.l %d1,%d2
	jne .L843
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	jsr us_knobs_in
	jra .L844
.L843:
	moveq #29,%d2
	cmp.l %d1,%d2
	jne .L840
	move.l %d0,-(%sp)
	move.l %a0,-(%sp)
	jsr us_slots_in
	jra .L844
	.size	us_sysex, .-us_sysex
	.align	2
	.globl	us_fetch
	.type	us_fetch, @function
us_fetch:
	lea (-32,%sp),%sp
	movem.l #31756,(%sp)
	move.l us+32,%a2
	move.l 36(%sp),%d3
	lea us,%a4
	tst.l %a2
	jeq .L845
	move.l (%a4,%d3.l*4),%a3
	tst.l %a3
	jeq .L845
	move.l %d3,%d1
	addq.l #1,%d1
	clr.l %d2
	lea us_commit,%a5
	move.l %d1,28(%sp)
	lea us_ask,%a6
.L850:
	mvz.b 3(%a2),%d0
	cmp.l #255,%d0
	jne .L847
	jsr (%a5)
.L847:
	mvz.b 40(%a4,%d3.l),%d1
	mvz.b (%a3),%d0
	cmp.l %d0,%d1
	jeq .L845
	tst.l %d2
	jeq .L848
	moveq #25,%d1
	cmp.l %d2,%d1
	jne .L849
.L848:
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l %d0,-(%sp)
	move.l 40(%sp),-(%sp)
	jsr (%a6)
	lea (16,%sp),%sp
.L849:
	pea 10000.w
	jsr 1074367512
	addq.l #1,%d2
	addq.l #4,%sp
	moveq #50,%d0
	cmp.l %d2,%d0
	jne .L850
.L845:
	movem.l (%sp),#31756
	lea (32,%sp),%sp
	rts
	.size	us_fetch, .-us_fetch
	.section	.ust,"ax",@progbits
	.align	2
	.globl	us_adopt
	.type	us_adopt, @function
us_adopt:
	lea (-16,%sp),%sp
	mov3q.l #1,%d0
	movem.l #3084,(%sp)
	move.l 24(%sp),%a3
	move.l 28(%sp),%a2
	move.l 32(%sp),%d2
	cmp.l 20(%sp),%d0
	jne .L861
	tst.l %d2
	jeq .L863
	cmp.l #1474274827,%d2
	jeq .L863
	cmp.l #-788180868,%d2
	jne .L861
.L863:
	mvz.w 120(%a2),%d0
	move.l %d0,%d1
	subq.l #1,%d1
	cmp.l #1022,%d1
	jhi .L864
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l %a3,-(%sp)
	pea sc_arp
	jsr core_store_set
	lea (16,%sp),%sp
.L864:
	moveq #42,%d3
	mvz.b 124(%a2),%d1
	mvz.w 122(%a2),%d0
	cmp.l %d1,%d3
	jne .L865
	cmp.l #8781,%d0
	jne .L861
.L866:
	move.l #sc_tag,%d3
	move.l %a3,24(%sp)
	move.l %d3,20(%sp)
	movem.l (%sp),#3084
	move.l %d0,32(%sp)
	clr.l 28(%sp)
	lea (16,%sp),%sp
	jra core_store_set
.L865:
	add.l #-35,%d1
	mov3q.l #4,%d3
	cmp.l %d1,%d3
	jcs .L861
	tst.l %d0
	jne .L867
	tst.l %d2
	jne .L861
	move.b 110(%a2),%d0
	move.b 111(%a2),%d1
	or.l %d1,%d0
	tst.b %d0
	jeq .L861
	move.w 110(%a2),%d1
	move.b %d2,20(%a3)
	move.b %d2,21(%a3)
	move.b %d2,110(%a2)
	move.b %d2,111(%a2)
	and.l #16383,%d1
	move.l %d1,%d2
	lsr.l #8,%d2
	mvz.w %d1,%d0
	move.b %d2,122(%a2)
	move.b %d1,123(%a2)
.L867:
	move.l %d0,%d1
	subq.l #1,%d1
	cmp.l #16382,%d1
	jls .L866
.L861:
	movem.l (%sp),#3084
	lea (16,%sp),%sp
	rts
	.size	us_adopt, .-us_adopt
	.align	2
	.globl	us_track_tag
	.type	us_track_tag, @function
us_track_tag:
	move.l 4(%sp),-(%sp)
	jsr core_track_sound
	addq.l #4,%sp
	move.l %d0,%a0
	tst.l %d0
	jne .L878
.L881:
	clr.w %d0
.L877:
	rts
.L878:
	mvz.b 104(%a0),%d0
	mov3q.l #4,%d1
	add.l #-35,%d0
	cmp.l %d0,%d1
	jcc .L880
	mvz.b 104(%a0),%d0
	moveq #42,%d1
	cmp.l %d0,%d1
	jne .L881
.L880:
	move.b 119(%a0),%d0
	mvz.b 122(%a0),%d1
	lsl.l #8,%d0
	and.l #16128,%d0
	or.l %d1,%d0
	jra .L877
	.size	us_track_tag, .-us_track_tag
	.section	.us1
	.align	2
	.globl	ext_layer_kept
	.type	ext_layer_kept, @function
ext_layer_kept:
	move.l %d2,-(%sp)
	moveq #120,%d0
	and.l 8(%sp),%d0
	moveq #64,%d1
	cmp.l %d0,%d1
	jne .L883
	move.l 12(%sp),%a1
	move.l #1076432344,%a0
	mvz.b (%a1,%a0.l),%d0
	move.l %d0,-(%sp)
	jsr us_track_tag
	addq.l #4,%sp
	eor.l #8781,%d0
	tst.w %d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L882:
	move.l (%sp)+,%d2
	rts
.L883:
	move.l %d0,%d1
	moveq #32,%d2
	add.l #-80,%d1
	cmp.l %d1,%d2
	jcs .L885
	asr.l #3,%d0
	lea us,%a0
	mvz.b 43(%a0,%d0.l),%d0
	jra .L882
.L885:
	clr.l %d0
	jra .L882
	.size	ext_layer_kept, .-ext_layer_kept
	.text
	.align	2
	.globl	ext_render_body
	.type	ext_render_body, @function
ext_render_body:
	lea (-132,%sp),%sp
	movem.l #31996,(%sp)
	move.l 136(%sp),%d5
	move.l %d5,%d0
	lsl.l #5,%d0
	move.l %d5,%a6
	add.l #1076432344,%a6
	move.l #-2147423744,%a0
	mov3q.l #7,%d2
	and.l %d5,%d2
	move.l 140(%sp),%d7
	move.l 144(%sp),%a4
	move.l 148(%sp),%d4
	move.l %d0,%a2
	add.l #-2147418376,%a2
	mvz.b (%a6),%d0
	move.l (%a2),%a5
	move.l %d2,%d3
	move.b (%a0,%d0.l),%d0
	move.b %d0,47(%sp)
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	jsr ext_vflag
	addq.l #4,%sp
	moveq #16,%d1
	or.l %d0,%d3
	moveq #120,%d0
	and.l %d3,%d0
	move.b %d3,%d6
	cmp.l %d0,%d1
	jne .L887
	move.l %d4,-(%sp)
	move.l %a4,-(%sp)
	move.l %d7,-(%sp)
	move.l %d5,-(%sp)
	jsr dsp_excite
	lea (16,%sp),%sp
	move.l %d0,%a3
	tst.l %d0
	jne .L888
.L887:
	clr.l (%a2)
	move.l %d4,-(%sp)
	move.l %a4,-(%sp)
	move.l %d7,-(%sp)
	move.l %d5,-(%sp)
	jsr 1074872060
	mov3q.l #1,(%a2)
	lea (16,%sp),%sp
	sub.l %a3,%a3
.L888:
	move.l %d5,-(%sp)
	jsr ext_gate
	addq.l #4,%sp
	mov3q.l #2,%d7
	cmp.l %a3,%d7
	jeq .L889
	move.l %d3,%d0
	mvz.b %d0,%d0
	move.l %d5,-(%sp)
	move.l %d0,-(%sp)
	jsr ext_layer_kept
	addq.l #8,%sp
	tst.l %d0
	jne .L889
	move.l %d2,%d0
	add.l #-268431872,%d0
	lsl.l #3,%d0
	moveq #17,%d1
	move.l %d0,%a0
	move.l %d2,%d0
	lsl.l #3,%d0
	clr.l (%a0)
	move.l %d0,%a0
	add.l #-2147454972,%a0
	clr.l (%a0)
	move.l #-2147423744,%a0
	mvz.b (%a6),%d0
	mvz.b (%a0,%d0.l),%d0
	add.l #-35,%d0
	cmp.l %d0,%d1
	jcs .L889
	moveq #1,%d7
	lea core_sample_mute,%a0
	move.b %d7,(%a0,%d2.l)
.L889:
	move.w %d2,%d5
	mvz.b 47(%sp),%d0
	lea (56,%sp),%a1
	sub.l %a0,%a0
	clr.l %d1
	move.l %d0,52(%sp)
	mulu.w #70,%d5
	move.l %d5,%a2
	add.l #ext_state,%a2
	move.l %a2,%a3
.L893:
	mvz.w (%a4,%d1.l*2),%d0
	lsr.l #1,%d0
	and.l #16383,%d0
	move.w %d0,%d7
	move.w %d0,(%a1)+
	moveq #43,%d0
	cmp.l 52(%sp),%d0
	jne .L891
	mov3q.l #7,%d0
	cmp.l %d1,%d0
	jlt .L891
	clr.w %d7
	move.w %d7,-2(%a1)
.L891:
	move.w (%a3)+,%d0
	addq.l #1,%d1
	eor.l %d7,%d0
	move.l %a0,%d7
	tst.w %d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d7
	moveq #16,%d0
	move.l %d7,%a0
	cmp.l %d1,%d0
	jne .L893
	tst.l %a5
	jne .L894
	moveq #70,%d0
	muls.l %d2,%d0
	moveq #1,%d1
	move.l #-2147457084,%a1
	move.l %d0,%a0
	move.l %d4,%d0
	swap %d0
	ext.l %d0
	moveq #127,%d4
	add.l #ext_state,%a0
	move.b %d1,66(%a0)
	and.l %d4,%d0
	move.b %d0,64(%a0)
	mvz.b (%a6),%d0
	move.b (%a1,%d0.l*2),%d0
	and.l %d4,%d0
	move.b %d0,65(%a0)
.L895:
	move.l %d5,%a0
	clr.l %d0
	add.l #ext_state,%a0
.L897:
	lea 56(%sp,%d0.l),%a1
	moveq #32,%d1
	move.w (%a1),32(%a0,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d1
	jne .L897
	moveq #70,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #ext_state+67,%a0
	move.b #1,(%a0)
	jra .L896
.L894:
	tst.l %d7
	jne .L895
	moveq #70,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #ext_state+66,%a0
	tst.b (%a0)
	jne .L895
.L896:
	moveq #70,%d4
	muls.l %d4,%d2
	lea ext_state,%a4
	lea 68(%a4,%d2.l),%a0
	move.b (%a0),%d0
	jeq .L899
	subq.l #1,%d0
	move.b %d0,(%a0)
.L899:
	lea (%a4,%d2.l),%a0
	tst.b 67(%a0)
	jeq .L886
	tst.b 66(%a0)
	jne .L901
	tst.b 68(%a0)
	jne .L886
.L901:
	mvz.b (%a6),%d0
	mvz.b md_wr,%d7
	move.l %d0,%d1
	addq.l #1,%d1
	cmp.l %d7,%d1
	jeq .L886
	tst.b %d6
	jge .L902
	move.l %d0,-(%sp)
	jsr ext_midi_hold
	addq.l #4,%sp
	tst.l %d0
	jeq .L902
	clr.w %d7
	move.w %d7,66(%a4,%d2.l)
.L886:
	movem.l (%sp),#31996
	lea (132,%sp),%sp
	rts
.L902:
	lea (88,%sp),%a3
	tst.b 66(%a4,%d2.l)
	jeq .L903
	move.b (%a6),%d1
	moveq #11,%d4
	mvz.b %d1,%d0
	move.l %d0,%a1
	cmp.l %d0,%d4
	jcs .L903
	move.b %d1,%d0
	lea us_ar,%a5
	ext.w %d0
	move.w %d0,%d7
	mulu.w #152,%d0
	mulu.w #56,%d7
	move.l %d7,%a0
	add.l #1118691636,%a0
	move.b (%a0),%d7
	move.w %d7,%a0
	moveq #127,%d7
	move.l %a0,%d4
	move.l %d0,%a0
	and.l %d7,%d4
	mvz.w #2531,%d7
	add.l #1092966778,%a0
	muls.l %d7,%d4
	add.l %d4,%a0
	move.b 4(%a0),%d7
	mvz.b 7(%a0),%d0
	lsl.l #8,%d7
	and.l #768,%d7
	or.l %d0,%d7
	mvz.w (%a5,%a1.l*2),%d0
	cmp.l %d0,%d7
	jeq .L903
	move.w #17665,%d0
	move.b %d1,94(%sp)
	moveq #-9,%d1
	move.l #-260222380,%a0
	move.l %a0,88(%sp)
	move.w %d0,92(%sp)
	moveq #127,%d0
	and.l %d7,%d0
	move.b %d1,97(%sp)
	move.b %d0,95(%sp)
	move.l %d7,%d0
	lsr.l #7,%d0
	move.b %d0,96(%sp)
	pea 10.w
	move.l %a3,-(%sp)
	move.l %a1,56(%sp)
	jsr ext_try_send
	addq.l #8,%sp
	move.l 48(%sp),%a1
	tst.l %d0
	jeq .L886
	move.w %d7,(%a5,%a1.l*2)
.L903:
	move.l #-260222380,%d4
	moveq #127,%d7
	and.l %d7,%d3
	move.l %d4,88(%sp)
	tst.b 66(%a4,%d2.l)
	jeq .L905
	tst.b %d6
	jge .L912
	moveq #68,%d0
.L906:
	move.w #8,%a5
	move.b %d0,92(%sp)
	move.b %d3,93(%sp)
	lea 64(%a4,%d2.l),%a0
	move.w (%a0),94(%sp)
.L907:
	move.l %d5,%a0
	clr.l %d0
	lea (%a3,%a5.l),%a1
	add.l #ext_state,%a0
.L909:
	move.w 32(%a0,%d0.l),%d1
	moveq #127,%d3
	addq.l #2,%d0
	addq.l #2,%a1
	moveq #32,%d4
	move.l %d1,%d5
	lsr.l #7,%d5
	and.l %d3,%d1
	and.l %d3,%d5
	move.b %d1,-1(%a1)
	move.b %d5,-2(%a1)
	cmp.l %d0,%d4
	jne .L909
	mvz.b 47(%sp),%d4
	move.l %a5,%d5
	moveq #43,%d7
	add.l #32,%d5
	cmp.l %d4,%d7
	jeq .L914
	mvz.b (%a6),%d0
	move.l %d0,-(%sp)
	jsr us_track_tag
	addq.l #4,%sp
.L910:
	move.l %d0,%d1
	lsr.l #7,%d1
	moveq #-9,%d3
	move.b %d1,88(%sp,%d5.l)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d3,122(%sp,%a5.l)
	move.b %d0,121(%sp,%a5.l)
	pea 35(%a5)
	move.l %a3,-(%sp)
	jsr ext_try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L886
	clr.l %d0
.L911:
	move.w 32(%a2),(%a2)
	addq.l #2,%a2
	addq.l #1,%d0
	moveq #16,%d4
	cmp.l %d0,%d4
	jne .L911
	clr.w %d7
	moveq #16,%d0
	move.w %d7,66(%a4,%d2.l)
	move.b %d0,68(%a4,%d2.l)
	jra .L886
.L912:
	moveq #4,%d0
	jra .L906
.L905:
	tst.b %d6
	jge .L913
	moveq #67,%d0
.L908:
	move.b %d0,92(%sp)
	move.b %d3,93(%sp)
	mov3q.l #6,%a5
	jra .L907
.L913:
	moveq #3,%d0
	jra .L908
.L914:
	move.w #10689,%d0
	jra .L910
	.size	ext_render_body, .-ext_render_body
	.section	.extw
	.align	2
	.globl	ext_render
	.type	ext_render, @function
ext_render:
	subq.l #4,%sp
	move.l %a2,-(%sp)
	move.l #-66617332,%a2
	move.l (%a2),4(%sp)
	move.l 24(%sp),-(%sp)
	move.l 24(%sp),-(%sp)
	move.l 24(%sp),-(%sp)
	move.l 24(%sp),-(%sp)
	jsr ext_render_body
	move.l (%a2),%d0
	sub.l 20(%sp),%d0
	lea (16,%sp),%sp
	cmp.l ext_diag_max.l,%d0
	jls .L932
	move.l %d0,ext_diag_max
.L932:
	move.l (%sp)+,%a2
	addq.l #4,%sp
	rts
	.size	ext_render, .-ext_render
	.section	.us3
	.align	2
	.globl	us_confirm
	.type	us_confirm, @function
us_confirm:
	clr.b %d1
	move.b us+63,%d0
	move.l %d2,-(%sp)
	move.b %d1,us+63
	tst.l 8(%sp)
	jeq .L935
	mvz.b %d0,%d0
	moveq #11,%d2
	subq.l #1,%d0
	cmp.l %d0,%d2
	jcs .L936
	move.l %d0,8(%sp)
.L947:
	move.l (%sp)+,%d2
	jra us_choose
.L935:
	move.l us+36,%d0
	tst.l %d0
	jeq .L934
	move.l %d0,%a0
	add.l #359,%d0
	lea (23,%a0),%a0
.L938:
	clr.b (%a0)
	lea (28,%a0),%a0
	cmp.l %a0,%d0
	jne .L938
.L934:
	move.l (%sp)+,%d2
	rts
.L936:
	move.b 1093765506,%d0
	moveq #11,%d2
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jlt .L934
	move.l #-2147423744,%a0
	mvz.b (%a0,%d1.l),%d2
	move.l %d2,%a0
	moveq #42,%d2
	cmp.l %a0,%d2
	jne .L934
	move.l us+36,%a0
	tst.l %a0
	jeq .L934
	ext.w %d0
	mulu.w #28,%d0
	add.l %d0,%a0
	tst.b 23(%a0)
	jeq .L939
	move.l %d1,8(%sp)
	jra .L947
.L939:
	moveq #9,%d0
	move.b %d0,3(%a0)
	jra .L934
	.size	us_confirm, .-us_confirm
	.section	.us5,"ax",@progbits
	.align	2
	.globl	us_step
	.type	us_step, @function
us_step:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	move.l 16(%sp),%d0
	move.l 12(%sp),%d2
	cmp.l #1074610394,%d0
	jne .L949
	move.l %d2,%d0
	addq.l #1,%d0
	move.b %d0,us+63
	moveq #11,%d0
	cmp.l %d2,%d0
	jcs .L948
	move.l us+36,%a0
	tst.l %a0
	jeq .L948
	move.l #-2147423744,%a1
	moveq #28,%d1
	move.b (%a1,%d2.l),%d0
	muls.l %d2,%d1
	moveq #42,%d2
	eor.l %d2,%d0
	tst.b %d0
	seq %d0
	neg.l %d0
	move.b %d0,23(%a0,%d1.l)
.L948:
	move.l (%sp)+,%d2
	addq.l #4,%sp
	rts
.L949:
	cmp.l #1074722430,%d0
	jne .L948
	move.l 1073849316,%a1
	move.l %d2,-(%sp)
	move.l %a1,8(%sp)
	jsr us_choose
	addq.l #4,%sp
	move.l 4(%sp),%a1
	tst.l %a1
	jeq .L948
	moveq #-13,%d0
	sub.l %d2,%d0
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	addq.l #4,%sp
	jmp (%a1)
	.size	us_step, .-us_step
	.align	2
	.globl	us_loaded
	.type	us_loaded, @function
us_loaded:
	move.b us+64,%d0
	move.l us+36,%a0
	addq.l #1,%d0
	move.b %d0,us+64
	clr.b %d0
	move.b %d0,us+63
	tst.l %a0
	jeq .L957
	addq.l #3,%a0
	moveq #12,%d0
.L959:
	clr.b %d1
	clr.b (%a0)
	lea (28,%a0),%a0
	subq.l #1,%d0
	move.b %d1,-8(%a0)
	tst.l %d0
	jne .L959
.L957:
	rts
	.size	us_loaded, .-us_loaded
	.section	.us6
	.align	2
	.globl	us_tick3
	.type	us_tick3, @function
us_tick3:
	lea (-32,%sp),%sp
	moveq #11,%d0
	movem.l #3196,(%sp)
	lea us,%a2
	mvz.b 1093765506,%d3
	cmp.l %d3,%d0
	jge .L965
	clr.l %d3
.L965:
	move.l #-2147423744,%a0
	move.b (%a0,%d3.l),%d2
	clr.l -(%sp)
	mvz.b %d2,%d0
	move.l %d0,%d4
	add.l #-35,%d4
	move.l %d0,-(%sp)
	jsr us_page_record
	addq.l #8,%sp
	mov3q.l #4,%d1
	cmp.l %d4,%d1
	jcs .L966
	move.l (%a2,%d4.l*4),%a3
	tst.l %a3
	jne .L967
.L966:
	clr.b %d2
.L968:
	move.b 65(%a2),%d1
	mvz.b %d2,%d3
	mvz.b %d1,%d0
	cmp.l %d0,%d3
	jeq .L969
	move.b %d2,65(%a2)
	tst.b %d1
	jeq .L970
	move.l %d0,%a0
	pea -1(%a0)
	jsr us_names
	addq.l #4,%sp
.L970:
	tst.b %d2
	jeq .L969
	move.l %d3,%a0
	pea -1(%a0)
	jsr us_names
	addq.l #4,%sp
.L969:
	tst.l 36(%a2)
	jeq .L964
	clr.l %d4
	move.b 64(%a2),%d0
	clr.l %d2
	move.b %d0,31(%sp)
.L976:
	move.l 36(%a2),%a0
	add.l %d4,%a0
	move.b 3(%a0),%d0
	mov3q.l #4,%d3
	move.l %d0,%d1
	subq.l #1,%d1
	mvz.b %d1,%d1
	cmp.l %d1,%d3
	jcs .L972
	move.l 1100784300,%d1
	sub.l 24(%a0),%d1
	cmp.l #89999,%d1
	jhi .L973
	mvz.b %d0,%d0
	move.l %d2,%a3
	add.l #-2147423744,%a3
	mvz.b (%a3),%d1
	move.l %d0,%d5
	add.l #34,%d5
	cmp.l %d1,%d5
	jeq .L974
.L973:
	clr.b %d6
	move.b %d6,3(%a0)
.L972:
	addq.l #1,%d2
	add.l #28,%d4
	moveq #12,%d6
	cmp.l %d2,%d6
	jne .L976
.L964:
	movem.l (%sp),#3196
	lea (32,%sp),%sp
	rts
.L967:
	tst.w 34(%a3)
	jeq .L966
	move.l -2147457096,%d0
	moveq #127,%d6
	mulu.w #152,%d3
	clr.l -(%sp)
	and.l %d6,%d0
	mulu.w #2531,%d0
	move.l %d0,%a0
	add.l #1092966669,%a0
	pea (%a0,%d3.l)
	pea sc_tag
	jsr core_store_get
	lea (12,%sp),%sp
	tst.w %d0
	jeq .L966
	mvz.w 34(%a3),%d1
	mvz.w %d0,%d0
	cmp.l %d1,%d0
	jeq .L966
	add.l #-34,%d2
	jra .L968
.L974:
	subq.l #1,%d0
	move.l (%a2,%d0.l*4),%a1
	tst.l %a1
	jeq .L972
	move.b (%a1),%d1
	jeq .L972
	tst.b 46(%a2)
	jeq .L975
	mvz.b 40(%a2,%d0.l),%d6
	mvz.b %d1,%d3
	cmp.l %d3,%d6
	jne .L972
.L975:
	mvz.b 1(%a1),%d3
	subq.l #2,%d3
	tst.l %d3
	jeq .L972
	mvz.b %d1,%d1
	mvz.b 22(%a0),%d3
	cmp.l %d1,%d3
	jeq .L972
	clr.b %d1
	move.b %d1,3(%a0)
	mvz.b 1(%a1),%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L972
	mvz.b 64(%a2),%d1
	mvz.b 31(%sp),%d3
	cmp.l %d1,%d3
	jne .L972
	mvz.b (%a3),%d3
	cmp.l %d5,%d3
	jne .L972
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	jsr us_defaults
	lea (12,%sp),%sp
	jra .L972
	.size	us_tick3, .-us_tick3
	.section	.us2
	.align	2
	.globl	us_tick
	.type	us_tick, @function
us_tick:
	lea (-40,%sp),%sp
	movem.l #31804,(%sp)
	tst.b us+62.l
	jne .L998
	jsr us_init
.L998:
	move.l us+32,%a0
	tst.l %a0
	jeq .L999
	mvz.b 3(%a0),%d0
	cmp.l #255,%d0
	jne .L999
	jsr us_commit
.L999:
	tst.l us+36
	jeq .L1000
	jsr us_writeback
.L1000:
	jsr us_tick3
	lea us,%a5
	lea us+47,%a6
	move.l %a5,%d4
	move.l %a6,%a0
	clr.l %d1
.L1002:
	move.b (%a0)+,%d0
	jeq .L1001
	subq.l #1,%d0
	move.b %d0,-1(%a0)
.L1001:
	addq.l #1,%d1
	mov3q.l #5,%d0
	cmp.l %d1,%d0
	jne .L1002
	move.b us+52,%d0
	jeq .L1003
	subq.l #1,%d0
	move.b %d0,us+52
.L997:
	movem.l (%sp),#31804
	lea (40,%sp),%sp
	rts
.L1003:
	move.b us+46,%d1
	sub.l %a2,%a2
	move.b %d1,39(%sp)
.L1013:
	move.l (%a5),%a3
	tst.l %a3
	jeq .L1014
	mvz.b (%a3),%d3
.L1005:
	tst.b (%a6)+
	jne .L1006
	tst.b 39(%sp)
	jne .L1007
.L1009:
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	move.l %d3,-(%sp)
	pea 1(%a2)
	jsr us_ask
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L997
	moveq #-56,%d0
.L1034:
	moveq #10,%d1
	move.b %d0,47(%a2,%d4.l)
	move.b %d1,us+52
	jra .L997
.L1014:
	clr.l %d3
	jra .L1005
.L1007:
	mvz.b -8(%a6),%d0
	cmp.l %d0,%d3
	jne .L1009
	tst.l %a3
	jeq .L1006
	mvz.b 1(%a3),%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L1006
	lea (36,%a3),%a4
	clr.l %d2
	move.l #us_has_enum,%d5
.L1012:
	tst.b (%a4)
	jeq .L1011
	mvz.b 2(%a4),%d0
	subq.l #2,%d0
	tst.l %d0
	jne .L1011
	tst.b 7(%a4)
	jeq .L1011
	move.l %d2,-(%sp)
	move.l %a3,-(%sp)
	move.l %d5,%a0
	jsr (%a0)
	addq.l #8,%sp
	tst.l %d0
	jne .L1011
	pea 255.w
	move.l %a3,-(%sp)
	move.l %d5,%a0
	jsr (%a0)
	addq.l #8,%sp
	tst.l %d0
	jeq .L1011
	move.l %d2,-(%sp)
	mov3q.l #1,-(%sp)
	move.l %d3,-(%sp)
	pea 1(%a2)
	jsr us_ask
	lea (16,%sp),%sp
	tst.l %d0
	jeq .L997
	moveq #50,%d0
	jra .L1034
.L1011:
	addq.l #1,%d2
	lea (28,%a4),%a4
	moveq #16,%d0
	cmp.l %d2,%d0
	jne .L1012
.L1006:
	addq.l #4,%a5
	addq.l #1,%a2
	mov3q.l #5,%d1
	cmp.l %a2,%d1
	jne .L1013
	jra .L997
	.size	us_tick, .-us_tick
	.section	.exto
	.align	2
	.globl	ext_ui_tick
	.type	ext_ui_tick, @function
ext_ui_tick:
	lea (-20,%sp),%sp
	movem.l #17412,(%sp)
	tst.b ext_desc_done.l
	jne .L1036
	jsr ext_descriptors
	jsr fm_descriptors
.L1036:
	jsr us_tick
	lea jn_mailbox,%a0
	move.b 11(%a0),%d0
	btst #0,%d0
	jne .L1035
	mvz.b 1307(%a0),%d2
	mvz.b %d0,%d1
	cmp.l %d2,%d1
	jeq .L1035
	move.l 12(%a0),12(%sp)
	move.l 16(%a0),16(%sp)
	mvz.b 11(%a0),%d2
	cmp.l %d2,%d1
	jne .L1035
	mvz.b 12(%sp),%d2
	move.b %d0,1307(%a0)
	moveq #11,%d0
	cmp.l %d2,%d0
	jcs .L1035
	move.l #-2147423744,%a0
	moveq #41,%d1
	mvz.b (%a0,%d2.l),%d0
	cmp.l %d0,%d1
	jne .L1035
	mov3q.l #1,%a6
	lea us_set,%a2
.L1038:
	mvz.b 12(%a6,%sp.l),%d0
	lsl.l #8,%d0
	move.l %d0,-(%sp)
	pea 382(%a6)
	pea 9(%a6)
	move.l %d2,-(%sp)
	jsr (%a2)
	addq.l #1,%a6
	lea (16,%sp),%sp
	mov3q.l #7,%d0
	cmp.l %a6,%d0
	jne .L1038
.L1035:
	movem.l (%sp),#17412
	lea (20,%sp),%sp
	rts
	.size	ext_ui_tick, .-ext_ui_tick
	.section	.ext2
	.align	2
	.type	ext_pvt_text, @function
ext_pvt_text:
	jsr ext_ui_tick
	clr.l %d0
	rts
	.size	ext_pvt_text, .-ext_pvt_text
	.section	.us4
	.align	2
	.globl	us_label_text
	.type	us_label_text, @function
us_label_text:
	move.l 4(%sp),%a0
	lea us,%a1
	move.l (%a1,%a0.l*4),%a1
	tst.l %a1
	jne .L1042
.L1044:
	move.l #us_unknown,%d0
.L1043:
	move.l %d0,-(%sp)
	pea 1(%a0)
	pea us_fmt_item
	pea us_lbuf
	jsr 1074365954
	lea (16,%sp),%sp
	move.l #us_lbuf,%d0
	rts
.L1042:
	tst.b (%a1)
	jeq .L1044
	tst.b 1(%a1)
	jeq .L1045
	lea us_lnames,%a1
	move.l (%a1,%a0.l*4),%d0
	jra .L1043
.L1045:
	move.l #us_none,%d0
	jra .L1043
	.size	us_label_text, .-us_label_text
	.section	.us5
	.align	2
	.globl	us_assign_send
	.type	us_assign_send, @function
us_assign_send:
	moveq #16,%d1
	link.w %fp,#-24
	move.l #-260222380,%d0
	mov3q.l #5,%a0
	move.l %d0,-21(%fp)
	move.l #1081903566,%a1
	move.b %d1,-17(%fp)
.L1047:
	move.b (%a0,%a1.l),%d0
	jeq .L1048
	moveq #127,%d1
	addq.l #1,%a0
	and.l %d1,%d0
	move.b %d0,-22(%a0,%fp.l)
	moveq #20,%d0
	cmp.l %a0,%d0
	jne .L1047
.L1048:
	moveq #-9,%d1
	move.b %d1,-21(%fp,%a0.l)
	pea -21(%fp)
	pea 1(%a0)
	jsr 1073752544
	move.l 8(%fp),-(%sp)
	move.l 12(%fp),-(%sp)
	jsr 1073752544
	jsr 1073752356
	lea (16,%sp),%sp
	unlk %fp
	rts
	.size	us_assign_send, .-us_assign_send
	.section	.us3
	.align	2
	.globl	us_menu_action
	.type	us_menu_action, @function
us_menu_action:
	link.w %fp,#-52
	movem.l #7420,(%sp)
	move.l 12(%fp),%d2
	lea us,%a2
	move.l (%a2,%d2.l*4),%a3
	move.b us+66,%d3
	tst.l %a3
	jeq .L1054
	tst.b (%a3)
	jne .L1055
.L1054:
	clr.l %d6
.L1056:
	clr.b %d0
	lea us_wait,%a4
	move.b %d0,66(%a2)
	clr.l -(%sp)
	mov3q.l #-1,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
	move.l %d0,%d4
	tst.l %d0
	jeq .L1057
	tst.l %d6
	jeq .L1058
	mvz.b 1(%a3),%d0
	subq.l #3,%d0
	tst.l %d0
	jne .L1059
	move.b 2(%a3),%d0
	btst #1,%d0
	jeq .L1059
	mvz.b %d3,%d3
	move.l %d2,%d0
	addq.l #1,%d0
	cmp.l %d3,%d0
	jne .L1073
.L1059:
	move.l %a3,%d6
	move.l #jn_mailbox+37,%d3
	mvz.b jn_mailbox+9,%d7
	clr.l -16(%fp)
	move.l #us_same,%d5
	addq.l #4,%d6
	jra .L1061
.L1055:
	tst.b 1(%a3)
	sne %d6
	mvs.b %d6,%d6
	neg.l %d6
	jra .L1056
.L1062:
	add.l #10,%d3
.L1061:
	cmp.l -16(%fp),%d7
	jle .L1074
	move.l %d6,-(%sp)
	move.l %d3,-(%sp)
	move.l %d5,%a0
	jsr (%a0)
	addq.l #8,%sp
	move.l -16(%fp),%d1
	addq.l #1,%d1
	move.l %d1,-16(%fp)
	tst.l %d0
	jeq .L1062
	move.l %d1,%d6
.L1058:
	mvz.b jn_mailbox+9,%d0
	cmp.l %d0,%d6
	jge .L1075
	clr.l %d3
.L1060:
	clr.b %d0
	move.w #7681,%a0
	move.l #-260222380,%d1
	move.l %d2,%d5
	addq.l #1,%d5
	move.b %d5,-5(%fp)
	move.b %d3,-4(%fp)
	move.b %d6,-3(%fp)
	move.l %d1,-11(%fp)
	move.b %d0,58(%a2)
	moveq #-9,%d0
	move.w %a0,-7(%fp)
	lea jn_mailbox+20,%a0
	move.b (%a0),-2(%fp)
	move.b %d0,-1(%fp)
	cmp.l #170,%d4
	jle .L1063
.L1057:
	lea us_t_none,%a0
	move.l %a0,-16(%fp)
.L1064:
	move.l -16(%fp),-(%sp)
	move.l 8(%fp),-(%sp)
	jsr us_popup
	addq.l #8,%sp
	movem.l -52(%fp),#7420
	unlk %fp
	rts
.L1074:
	clr.l %d6
	jra .L1058
.L1073:
	mov3q.l #2,%d3
.L1114:
	clr.l %d6
	jra .L1060
.L1075:
	mov3q.l #1,%d3
	jra .L1114
.L1063:
	mvz.b jn_mailbox+19,%d0
	moveq #32,%d1
	cmp.l %d0,%d1
	jne .L1057
	mvz.b jn_mailbox+20,%d1
	mvz.b 45(%a2),%d0
	cmp.l %d1,%d0
	jne .L1057
	jsr ext_ui_lock
	tst.l %d0
	jeq .L1057
	pea 11.w
	pea -11(%fp)
	jsr us_assign_send
	addq.l #8,%sp
	mov3q.l #2,%d0
	cmp.l %d3,%d0
	jne .L1065
	move.b %d5,66(%a2)
.L1065:
	move.l %d4,-(%sp)
	move.l %d2,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
	tst.l %d0
	jeq .L1057
	move.b 59(%a2),%d0
	mov3q.l #6,%d4
	mvz.b %d0,%d1
	cmp.l %d1,%d4
	jlt .L1076
	ext.w %d0
	mvz.w %d0,%d0
	lsl.l #4,%d0
	add.l #us_t_res,%d0
	move.l %d0,-16(%fp)
	tst.l %d1
	jeq .L1067
	cmp.l %d1,%d4
	jne .L1066
.L1067:
	clr.b %d0
	move.b %d0,66(%a2)
.L1066:
	clr.b %d0
	move.b %d0,47(%a2,%d2.l)
	tst.l %d3
	jne .L1069
	tst.l %d1
	jeq .L1070
	subq.l #6,%d1
	tst.l %d1
	jne .L1069
.L1070:
	move.l %d2,%d6
	clr.l %d4
	add.l #35,%d6
	move.l #-2147423744,%d5
	lea us_pend,%a4
.L1072:
	move.l %d3,%a0
	mvz.b (%a0,%d5.l),%d0
	cmp.l %d0,%d6
	jne .L1071
	move.l %d3,-(%sp)
	jsr (%a4)
	addq.l #4,%sp
	move.l 36(%a2),%a0
	tst.l %a0
	jeq .L1071
	tst.l %a3
	jeq .L1071
	move.b (%a3),22(%a0,%d4.l)
.L1071:
	addq.l #1,%d3
	add.l #28,%d4
	moveq #12,%d0
	cmp.l %d3,%d0
	jne .L1072
.L1069:
	move.l %d2,-(%sp)
	jsr us_fetch
	addq.l #4,%sp
	jra .L1064
.L1076:
	lea us_t_res+80,%a0
	move.l %a0,-16(%fp)
	jra .L1066
	.size	us_menu_action, .-us_menu_action
	.section	.us4
	.align	2
	.globl	us_menu_add
	.type	us_menu_add, @function
us_menu_add:
	lea (-92,%sp),%sp
	movem.l #19516,(%sp)
	move.l %sp,%d3
	move.l %sp,%d4
	move.l %sp,%d5
	sub.l %a6,%a6
	lea (28,%sp),%a2
	add.l #76,%d3
	add.l #60,%d4
	add.l #44,%d5
.L1116:
	move.l %a2,%a0
	clr.l %d0
.L1117:
	clr.l 12(%a0)
	clr.l 8(%a0)
	clr.l (%a0)
	clr.l 4(%a0)
	addq.l #1,%d0
	lea (16,%a0),%a0
	mov3q.l #4,%d1
	cmp.l %d0,%d1
	jne .L1117
	mov3q.l #1,-(%sp)
	move.l #1074276820,%a3
	jsr (%a3)
	move.l %a6,%d1
	add.l #us_label_1,%d1
	move.l %d0,32(%sp)
	move.l #1074764344,%d0
	move.l %d1,44(%sp)
	move.l %d0,40(%sp)
	mov3q.l #4,-(%sp)
	jsr (%a3)
	move.l %a6,%d1
	add.l #us_action_1,%d1
	move.l %d0,%a0
	move.l 104(%sp),(%a0)
	move.l %d0,52(%sp)
	move.l #1074764426,%d0
	move.l %d1,64(%sp)
	move.l %d0,60(%sp)
	mov3q.l #1,-(%sp)
	jsr (%a3)
	move.l #us_icon,%d1
	move.l %d0,72(%sp)
	move.l #1074764518,%d0
	move.l %d1,84(%sp)
	move.l %d0,80(%sp)
	pea 84.w
	jsr (%a3)
	pea 8.w
	mov3q.l #-1,-(%sp)
	move.l %d3,-(%sp)
	move.l %d4,-(%sp)
	move.l %d5,-(%sp)
	move.l %a2,-(%sp)
	move.l %d0,%d2
	move.l %d0,-(%sp)
	jsr 1074212688
	lea (40,%sp),%sp
	move.l %d2,(%sp)
	mov3q.l #3,%d2
	move.l 100(%sp),-(%sp)
	jsr 1074210694
	addq.l #8,%sp
.L1118:
	mvz.w %d2,%d0
	subq.l #1,%d2
	lsl.l #4,%d0
	pea (%a2,%d0.l)
	jsr 1075251654
	addq.l #4,%sp
	mov3q.l #-1,%d0
	cmp.l %d2,%d0
	jne .L1118
	addq.l #4,%a6
	moveq #20,%d1
	cmp.l %a6,%d1
	jne .L1116
	movem.l (%sp),#19516
	lea (92,%sp),%sp
	rts
	.size	us_menu_add, .-us_menu_add
	.section	.us3
	.align	2
	.globl	ext_steps
	.type	ext_steps, @function
ext_steps:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d1
	cmp.l #390,%d1
	jne .L1123
	mvz.b md+4,%d0
	subq.l #1,%d0
	tst.l %d0
	jeq .L1132
.L1138:
	clr.l %d0
	jra .L1122
.L1123:
	cmp.l #408,%d1
	jeq .L1133
	cmp.l #449,%d1
	jeq .L1134
	cmp.l #416,%d1
	jeq .L1135
	cmp.l #453,%d1
	jeq .L1136
	cmp.l #433,%d1
	jeq .L1137
	cmp.l #444,%d1
	jne .L1126
#APP
| 2637 "ext.c" 1
	movel #P_DIAG,%d0
| 0 "" 2
#NO_APP
	tst.l %d0
	jne .L1138
	mov3q.l #5,%d0
.L1125:
	lea ext_step_tab,%a0
	mvz.w 2(%a0,%d0.l*4),%d0
.L1122:
	move.l (%sp)+,%d2
	rts
.L1133:
	clr.l %d0
	jra .L1125
.L1134:
	mov3q.l #1,%d0
	jra .L1125
.L1135:
	mov3q.l #2,%d0
	jra .L1125
.L1136:
	mov3q.l #3,%d0
	jra .L1125
.L1137:
	mov3q.l #4,%d0
	jra .L1125
.L1126:
	tst.b jn_mailbox+8.l
	jeq .L1127
	mvz.b jn_mailbox+9,%d0
	cmp.l #382,%d1
	jeq .L1128
	cmp.l #374,%d1
	jne .L1129
.L1128:
	tst.l %d0
	jne .L1130
.L1131:
	mvz.w #896,%d0
	jra .L1122
.L1130:
	cmp.l #374,%d1
	seq %d1
	mvz.b jn_mailbox+19,%d2
	neg.l %d1
	mvz.b %d1,%d1
	cmp.l %d2,%d1
	jne .L1131
	bset #9,%d0
	jra .L1122
.L1132:
	mvz.w #267,%d0
	jra .L1122
.L1127:
	cmp.l #382,%d1
	jeq .L1131
	cmp.l #374,%d1
	jeq .L1131
	clr.l %d0
.L1129:
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	jsr ext_steps_us
	addq.l #8,%sp
	jra .L1122
	.size	ext_steps, .-ext_steps
	.section	.us4
	.align	2
	.globl	us_live
	.type	us_live, @function
us_live:
	subq.l #4,%sp
	tst.b us+63.l
	jeq .L1149
	move.l 8(%sp),-(%sp)
	jsr md_list_open
	addq.l #4,%sp
	tst.l %d0
	jne .L1150
	move.b %d0,us+63
.L1149:
	jsr sp_tick
.L1150:
	tst.b us+62.l
	jeq .L1155
	move.l us+32,%a0
	tst.l %a0
	jne .L1152
.L1154:
	clr.l %d0
.L1153:
	move.l %d0,(%sp)
	jsr (us_live_ask.constprop.0)
	jsr (md_tick.constprop.0)
	move.l (%sp),%d0
.L1148:
	addq.l #4,%sp
	rts
.L1152:
	mvz.b 3(%a0),%d0
	cmp.l #255,%d0
	jne .L1154
	jsr us_commit
	mov3q.l #1,%d0
	jra .L1153
.L1155:
	clr.l %d0
	jra .L1148
	.size	us_live, .-us_live
	.section	.usd,"a"
	.type	md_map, @object
	.size	md_map, 44
md_map:
	.base64	"AAAABw=="
	.base64	"AQAQBw=="
	.base64	"AgAgBw=="
	.base64	"AwAwBw=="
	.base64	"BABABw=="
	.base64	"BQBQBw=="
	.base64	"BgBgBw=="
	.base64	"BwBwBw=="
	.base64	"FVYoAw=="
	.base64	"FlYyAw=="
	.base64	"G1ZjBg=="
	.type	md_defaults, @object
	.size	md_defaults, 240
md_defaults:
	.base64	"AEAgfyMOQBg="
	.base64	"GzwOTwAFfx0="
	.base64	"GTJ/bwUETwA="
	.base64	"Mih/GHMkVwg="
	.base64	"QwoIDyYZOwA="
	.string	"6=\\8\021p*"
	.base64	"GjYaLwBWXUs="
	.string	"@H`\\- @"
	.string	"@#d"
	.base64	"f2QAAA=="
	.string	"@@\n(ZPP"
	.base64	"FBR/f39QWkA="
	.base64	"AEB/AAAAAAA="
	.string	"Z"
	.string	"H`@"
	.zero	2
	.string	"Z0@@@@"
	.string	""
	.base64	"QEZgIH9/QH8="
	.base64	"QEZaIH9/QH8="
	.base64	"QEZkHn9/PH8="
	.string	"@@"
	.base64	"AAAAAAA="
	.base64	"IwcAQH8AZFo="
	.string	"F\0312\036@ "
	.string	""
	.string	"2d\007\177(@"
	.ascii	"Z"
	.string	"2"
	.string	"2"
	.base64	"AAAAAA=="
	.base64	"ZDJ/fwAAAAA="
	.base64	"AAgAfwAAAAA="
	.string	"2<\b\177"
	.base64	"AAAA"
	.base64	"fwAAfwB/AAA="
	.string	"  "
	.base64	"AEBAQEA="
	.string	"@ @"
	.string	"@"
	.zero	2
	.string	"@  d"
	.base64	"AAAA"
	.ascii	"<A)>[,8:"
	.globl	sp
	.section	.usr,"aw"
	.align	4
	.type	sp, @object
	.size	sp, 12
sp:
	.zero	12
	.section	.usd
	.align	2
	.type	ext_step_tab, @object
	.size	ext_step_tab, 24
ext_step_tab:
	.word	408
	.word	273
	.word	449
	.word	259
	.word	416
	.word	259
	.word	453
	.word	267
	.word	433
	.word	258
	.word	444
	.word	263
	.globl	us_lbuf
	.section	.usr
	.type	us_lbuf, @object
	.size	us_lbuf, 20
us_lbuf:
	.zero	20
	.section	.usd
	.type	us_unknown, @object
	.size	us_unknown, 2
us_unknown:
	.string	"?"
	.type	us_fmt_item, @object
	.size	us_fmt_item, 7
us_fmt_item:
	.string	"U%d %s"
	.type	us_t_none, @object
	.size	us_t_none, 11
us_t_none:
	.string	"NO SIDECAR"
	.type	us_t_res, @object
	.size	us_t_res, 112
us_t_res:
	.string	"READY"
	.zero	10
	.string	"NOT INSTALLED"
	.zero	2
	.string	"NO ROOM"
	.zero	8
	.string	"STOP TO INSTALL"
	.string	"NOT ON CARD"
	.zero	4
	.string	"BAD"
	.zero	12
	.string	"LOADING"
	.zero	8
	.globl	us_ar
	.section	.usr
	.align	2
	.type	us_ar, @object
	.size	us_ar, 24
us_ar:
	.zero	24
	.globl	hook_gate
	.align	16
	.type	hook_gate, @object
	.size	hook_gate, 16
hook_gate:
	.zero	16
	.section	.usd
	.type	us_flag_tab, @object
	.size	us_flag_tab, 18
us_flag_tab:
	.string	"PX`hpH\b@ "
	.base64	"ICg4eBiAEDA="
	.type	us_none, @object
	.size	us_none, 4
us_none:
	.string	"---"
	.type	us_off, @object
	.size	us_off, 4
us_off:
	.string	"OFF"
	.type	us_fmt_uempty, @object
	.size	us_fmt_uempty, 6
us_fmt_uempty:
	.string	"U%d--"
	.type	us_fmt_empty, @object
	.size	us_fmt_empty, 12
us_fmt_empty:
	.string	"USER %d ---"
	.type	us_fmt_u, @object
	.size	us_fmt_u, 4
us_fmt_u:
	.string	"U%d"
	.type	us_fmt_user, @object
	.size	us_fmt_user, 8
us_fmt_user:
	.string	"USER %d"
	.type	us_fmt_note, @object
	.size	us_fmt_note, 5
us_fmt_note:
	.string	"%s%d"
	.type	us_fmt_pd, @object
	.size	us_fmt_pd, 4
us_fmt_pd:
	.string	"+%d"
	.type	us_fmt_d, @object
	.size	us_fmt_d, 3
us_fmt_d:
	.string	"%d"
	.type	us_notes, @object
	.size	us_notes, 36
us_notes:
	.string	"C"
	.zero	1
	.string	"C#"
	.string	"D"
	.zero	1
	.string	"D#"
	.string	"E"
	.zero	1
	.string	"F"
	.zero	1
	.string	"F#"
	.string	"G"
	.zero	1
	.string	"G#"
	.string	"A"
	.zero	1
	.string	"A#"
	.string	"B"
	.zero	1
	.type	us_pn, @object
	.size	us_pn, 64
us_pn:
	.string	"P1"
	.zero	1
	.string	"P2"
	.zero	1
	.string	"P3"
	.zero	1
	.string	"P4"
	.zero	1
	.string	"P5"
	.zero	1
	.string	"P6"
	.zero	1
	.string	"P7"
	.zero	1
	.string	"P8"
	.zero	1
	.string	"P9"
	.zero	1
	.string	"P10"
	.string	"P11"
	.string	"P12"
	.string	"P13"
	.string	"P14"
	.string	"P15"
	.string	"P16"
	.align	2
	.type	us_look_rec, @object
	.size	us_look_rec, 8
us_look_rec:
	.word	410
	.word	40
	.word	101
	.word	410
	.align	2
	.type	us_p2rec, @object
	.size	us_p2rec, 16
us_p2rec:
	.word	438
	.word	457
	.word	458
	.word	459
	.word	460
	.word	403
	.word	404
	.word	405
	.align	4
	.type	us_snames, @object
	.size	us_snames, 32
us_snames:
	.long	us_s1
	.long	us_s2
	.long	us_s3
	.long	us_s4
	.long	us_s5
	.long	0
	.long	0
	.long	dd_short
	.align	4
	.type	us_lnames, @object
	.size	us_lnames, 20
us_lnames:
	.long	us_l1
	.long	us_l2
	.long	us_l3
	.long	us_l4
	.long	us_l5
	.globl	us_s5
	.section	.usr
	.type	us_s5, @object
	.size	us_s5, 5
us_s5:
	.string	"U5"
	.zero	2
	.globl	us_s4
	.type	us_s4, @object
	.size	us_s4, 5
us_s4:
	.string	"U4"
	.zero	2
	.globl	us_s3
	.type	us_s3, @object
	.size	us_s3, 5
us_s3:
	.string	"U3"
	.zero	2
	.globl	us_s2
	.type	us_s2, @object
	.size	us_s2, 5
us_s2:
	.string	"U2"
	.zero	2
	.globl	us_s1
	.type	us_s1, @object
	.size	us_s1, 5
us_s1:
	.string	"U1"
	.zero	2
	.globl	us_l5
	.type	us_l5, @object
	.size	us_l5, 12
us_l5:
	.string	"USER 5"
	.zero	5
	.globl	us_l4
	.type	us_l4, @object
	.size	us_l4, 12
us_l4:
	.string	"USER 4"
	.zero	5
	.globl	us_l3
	.type	us_l3, @object
	.size	us_l3, 12
us_l3:
	.string	"USER 3"
	.zero	5
	.globl	us_l2
	.type	us_l2, @object
	.size	us_l2, 12
us_l2:
	.string	"USER 2"
	.zero	5
	.globl	us_l1
	.type	us_l1, @object
	.size	us_l1, 12
us_l1:
	.string	"USER 1"
	.zero	5
	.globl	md_wr
	.type	md_wr, @object
	.size	md_wr, 1
md_wr:
	.zero	1
	.globl	md
	.align	2
	.type	md, @object
	.size	md, 6
md:
	.zero	6
	.globl	md_rec
	.align	2
	.type	md_rec, @object
	.size	md_rec, 96
md_rec:
	.zero	96
	.globl	us
	.align	4
	.type	us, @object
	.size	us, 68
us:
	.zero	68
	.section	.extg,"a"
	.type	mod_short, @object
	.size	mod_short, 4
mod_short:
	.string	"MOD"
	.type	mod_long, @object
	.size	mod_long, 5
mod_long:
	.string	"Mode"
	.type	mod_label, @object
	.size	mod_label, 21
mod_label:
	.base64	"AAEC"
	.base64	"AAEC"
	.base64	"AAED"
	.base64	"BAUG"
	.base64	"AAEH"
	.base64	"AAgJ"
	.base64	"BAsK"
	.section	.ext8,"a"
	.type	mod_pool, @object
	.size	mod_pool, 44
mod_pool:
	.string	"STA"
	.string	"END"
	.string	"LOP"
	.string	"SLC"
	.string	"POS"
	.string	"SIZ"
	.string	"DNS"
	.string	"SPD"
	.string	"DEC"
	.string	"BRI"
	.string	"CYC"
	.section	.ext3,"a"
	.type	mod_names, @object
	.size	mod_names, 42
mod_names:
	.string	"ONE"
	.zero	2
	.string	"LOOP"
	.zero	1
	.string	"SLICE"
	.string	"GRAIN"
	.string	"STRCH"
	.string	"PLUCK"
	.string	"WAVE"
	.zero	1
	.type	diag_fmt, @object
	.size	diag_fmt, 5
diag_fmt:
	.string	"%c%d"
	.type	diag_key, @object
	.size	diag_key, 8
diag_key:
	.ascii	"TUPKMRSC"
	.globl	ext_diag_max
	.section	.exts,"aw"
	.align	2
	.type	ext_diag_max, @object
	.size	ext_diag_max, 4
ext_diag_max:
	.zero	4
	.section	.extk,"a"
	.type	jn_empty, @object
	.size	jn_empty, 4
jn_empty:
	.string	"---"
	.globl	jn_mailbox
	.section	.usr
	.align	4
	.type	jn_mailbox, @object
	.size	jn_mailbox, 1308
jn_mailbox:
	.zero	1308
	.section	.extr,"a"
	.align	2
	.type	fm_look, @object
	.size	fm_look, 16
fm_look:
	.word	410
	.word	40
	.word	40
	.word	410
	.word	410
	.word	100
	.word	101
	.word	410
	.type	fm_fmt_d, @object
	.size	fm_fmt_d, 3
fm_fmt_d:
	.string	"%d"
	.globl	fm_sname
	.type	fm_sname, @object
	.size	fm_sname, 4
fm_sname:
	.string	"6OP"
	.globl	fm_name
	.type	fm_name, @object
	.size	fm_name, 8
fm_name:
	.string	"6-OP FM"
	.type	fm_short, @object
	.size	fm_short, 32
fm_short:
	.string	"PAT"
	.string	"TIM"
	.string	"MOR"
	.string	"DEC"
	.string	"LPG"
	.string	"TUN"
	.string	"LEV"
	.string	"LEN"
	.type	fm_long, @object
	.size	fm_long, 72
fm_long:
	.string	"Voice"
	.zero	3
	.string	"Timbre"
	.zero	2
	.string	"Morph"
	.zero	3
	.string	"Decay"
	.zero	3
	.string	"LPG Col"
	.zero	1
	.string	"Tune"
	.zero	4
	.string	"Level"
	.zero	3
	.string	"Gate"
	.zero	4
	.section	.ext8
	.type	dsp_x_word, @object
	.size	dsp_x_word, 5
dsp_x_word:
	.base64	"DQgJDA4="
	.globl	dsps_s_fld
	.type	dsps_s_fld, @object
	.size	dsps_s_fld, 4
dsps_s_fld:
	.string	"DGN"
	.globl	dsps_n_fld
	.type	dsps_n_fld, @object
	.size	dsps_n_fld, 14
dsps_n_fld:
	.string	"Diag TUPKMRSC"
	.globl	dsps_n_smp
	.type	dsps_n_smp, @object
	.size	dsps_n_smp, 12
dsps_n_smp:
	.string	"Card Sample"
	.globl	dsps_s5
	.type	dsps_s5, @object
	.size	dsps_s5, 4
dsps_s5:
	.string	"MIX"
	.globl	dsps_n5
	.type	dsps_n5, @object
	.size	dsps_n5, 4
dsps_n5:
	.string	"Mix"
	.globl	dsps_p2_title
	.type	dsps_p2_title, @object
	.size	dsps_p2_title, 10
dsps_p2_title:
	.string	"SD SAMPLE"
	.globl	dsps_p2_order
	.align	2
	.type	dsps_p2_order, @object
	.size	dsps_p2_order, 32
dsps_p2_order:
	.long	39
	.long	442
	.long	444
	.long	416
	.long	445
	.long	446
	.long	447
	.long	448
	.align	2
	.type	dsps_rec, @object
	.size	dsps_rec, 16
dsps_rec:
	.word	416
	.word	417
	.word	418
	.word	419
	.word	439
	.word	440
	.word	420
	.word	421
	.globl	dsps_short
	.type	dsps_short, @object
	.size	dsps_short, 5
dsps_short:
	.string	"DSPS"
	.globl	dsps_long
	.type	dsps_long, @object
	.size	dsps_long, 11
dsps_long:
	.string	"DSP SAMPLE"
	.type	dsp_out_names, @object
	.size	dsp_out_names, 12
dsp_out_names:
	.string	"VOICE"
	.string	"MAIN"
	.zero	1
	.globl	dsp_p2_order
	.align	2
	.type	dsp_p2_order, @object
	.size	dsp_p2_order, 32
dsp_p2_order:
	.long	433
	.long	432
	.long	435
	.long	430
	.long	431
	.long	434
	.long	436
	.long	437
	.globl	dsp_s16
	.type	dsp_s16, @object
	.size	dsp_s16, 4
dsp_s16:
	.string	"WID"
	.globl	dsp_s15
	.type	dsp_s15, @object
	.size	dsp_s15, 4
dsp_s15:
	.string	"XP5"
	.globl	dsp_s14
	.type	dsp_s14, @object
	.size	dsp_s14, 4
dsp_s14:
	.string	"XLV"
	.globl	dsp_s13
	.type	dsp_s13, @object
	.size	dsp_s13, 4
dsp_s13:
	.string	"XP4"
	.globl	dsp_s12
	.type	dsp_s12, @object
	.size	dsp_s12, 4
dsp_s12:
	.string	"OUT"
	.globl	dsp_s11
	.type	dsp_s11, @object
	.size	dsp_s11, 5
dsp_s11:
	.string	"SEED"
	.globl	dsp_s10
	.type	dsp_s10, @object
	.size	dsp_s10, 4
dsp_s10:
	.string	"XDC"
	.globl	dsp_s9
	.type	dsp_s9, @object
	.size	dsp_s9, 4
dsp_s9:
	.string	"XTN"
	.globl	dsp_n16
	.type	dsp_n16, @object
	.size	dsp_n16, 6
dsp_n16:
	.string	"Width"
	.globl	dsp_n15
	.type	dsp_n15, @object
	.size	dsp_n15, 12
dsp_n15:
	.string	"Exc Param 5"
	.globl	dsp_n14
	.type	dsp_n14, @object
	.size	dsp_n14, 10
dsp_n14:
	.string	"Exc Level"
	.globl	dsp_n13
	.type	dsp_n13, @object
	.size	dsp_n13, 12
dsp_n13:
	.string	"Exc Param 4"
	.globl	dsp_n12
	.type	dsp_n12, @object
	.size	dsp_n12, 7
dsp_n12:
	.string	"Output"
	.globl	dsp_n11
	.type	dsp_n11, @object
	.size	dsp_n11, 5
dsp_n11:
	.string	"Seed"
	.globl	dsp_n10
	.type	dsp_n10, @object
	.size	dsp_n10, 10
dsp_n10:
	.string	"Exc Decay"
	.globl	dsp_n9
	.type	dsp_n9, @object
	.size	dsp_n9, 9
dsp_n9:
	.string	"Exc Tune"
	.globl	dsp_p2_title
	.type	dsp_p2_title, @object
	.size	dsp_p2_title, 8
dsp_p2_title:
	.string	"EXCITER"
	.globl	ext_proj
	.section	.exts
	.align	2
	.type	ext_proj, @object
	.size	ext_proj, 20
ext_proj:
	.zero	20
	.section	.extk
	.type	jn_fmt, @object
	.size	jn_fmt, 7
jn_fmt:
	.string	"%c%d%d"
	.globl	jn_name
	.type	jn_name, @object
	.size	jn_name, 5
jn_name:
	.string	"JUNO"
	.type	jn_short, @object
	.size	jn_short, 32
jn_short:
	.string	"PAT"
	.string	"CUT"
	.string	"RES"
	.string	"ENV"
	.string	"ATK"
	.string	"DEC"
	.string	"REL"
	.string	"LEN"
	.section	.extm,"a"
	.type	jn_long, @object
	.size	jn_long, 88
jn_long:
	.string	"Patch"
	.zero	5
	.string	"Cutoff"
	.zero	4
	.string	"Resonance"
	.zero	1
	.string	"Env Amount"
	.string	"Attack"
	.zero	4
	.string	"Decay"
	.zero	5
	.string	"Release"
	.zero	3
	.string	"Gate"
	.zero	6
	.section	.exte,"a"
	.type	dd_eng, @object
	.size	dd_eng, 4
dd_eng:
	.string	"ENG"
	.globl	dd_short
	.type	dd_short, @object
	.size	dd_short, 3
dd_short:
	.string	"MD"
	.globl	dd_long
	.type	dd_long, @object
	.size	dd_long, 3
dd_long:
	.string	"MD"
	.type	dd_label, @object
	.size	dd_label, 77
dd_label:
	.base64	"AAECGhscHQ=="
	.base64	"AAEFHhscHQ=="
	.base64	"AAECGhscHQ=="
	.base64	"AAEfIBscHQ=="
	.base64	"AAEbDSEiIw=="
	.base64	"AAEJJBscHQ=="
	.base64	"AAElJhscHQ=="
	.base64	"AAEkDRscHQ=="
	.base64	"AAEWEBAQEA=="
	.base64	"AAEXCgcQEA=="
	.base64	"AAEYFwsZEA=="
	.type	dd_pool, @object
	.size	dd_pool, 195
dd_pool:
	.string	"PTCH"
	.string	"DEC"
	.zero	1
	.string	"RAMP"
	.string	"HOLD"
	.string	"TICK"
	.string	"NOIS"
	.string	"DIRT"
	.string	"BUMP"
	.string	"BENV"
	.string	"SNAP"
	.string	"TONE"
	.string	"TUNE"
	.string	"GAP"
	.zero	1
	.string	"HPF"
	.zero	1
	.string	"LPF"
	.zero	1
	.string	"MTAL"
	.string	"-"
	.zero	3
	.string	"RICH"
	.string	"TOP"
	.zero	1
	.string	"TTUN"
	.string	"SIZE"
	.string	"PEAK"
	.string	"DIST"
	.string	"ENH"
	.zero	1
	.string	"DUAL"
	.string	"CLIC"
	.string	"RDEC"
	.string	"MOD"
	.zero	1
	.string	"MFRQ"
	.string	"MDEC"
	.string	"NDEC"
	.string	"CLPS"
	.string	"CDEC"
	.string	"SNAR"
	.string	"SPTC"
	.string	"SDEC"
	.string	"FB"
	.zero	2
	.string	"TREM"
	.string	"TFRQ"
	.section	.extg
	.type	dd_names, @object
	.size	dd_names, 77
dd_names:
	.string	"EFM-BD"
	.string	"EFM-SD"
	.string	"EFM-XT"
	.string	"EFM-CP"
	.string	"EFM-RS"
	.string	"EFM-CB"
	.string	"EFM-HH"
	.string	"EFM-CY"
	.string	"TRX-RS"
	.string	"TRX-CB"
	.string	"TRX-CL"
	.globl	ext_pvt_param
	.section	.rodata
	.align	2
	.type	ext_pvt_param, @object
	.size	ext_pvt_param, 20
ext_pvt_param:
	.long	-2147483648
	.long	468
	.long	0
	.long	0
	.long	ext_pvt_text
	.globl	ext_p2_title
	.section	.ext3
	.type	ext_p2_title, @object
	.size	ext_p2_title, 14
ext_p2_title:
	.string	"PLAITS PAGE 2"
	.align	2
	.type	ext_p2_order, @object
	.size	ext_p2_order, 32
ext_p2_order:
	.long	425
	.long	426
	.long	422
	.long	424
	.long	423
	.long	427
	.long	428
	.long	429
	.section	.ext6,"a"
	.type	dsp_input_names, @object
	.size	dsp_input_names, 66
dsp_input_names:
	.string	"INT"
	.zero	2
	.string	"NAT"
	.zero	2
	.string	"NOISE"
	.string	"BD"
	.zero	3
	.string	"SD"
	.zero	3
	.string	"RS/CP"
	.string	"BT"
	.zero	3
	.string	"LT"
	.zero	3
	.string	"MT/HT"
	.string	"CH/OH"
	.string	"CY/CB"
	.type	dsp_engine_names, @object
	.size	dsp_engine_names, 24
dsp_engine_names:
	.string	"MODAL"
	.zero	2
	.string	"STRING"
	.zero	1
	.string	"RESON"
	.zero	2
	.globl	ext_desc_done
	.section	.exts
	.type	ext_desc_done, @object
	.size	ext_desc_done, 1
ext_desc_done:
	.zero	1
	.section	.ext3
	.type	ext_fmt_s, @object
	.size	ext_fmt_s, 3
ext_fmt_s:
	.string	"%s"
	.type	ext_engine_names, @object
	.size	ext_engine_names, 136
ext_engine_names:
	.string	"VA VCF"
	.zero	1
	.string	"PHASDST"
	.string	"WAVTERR"
	.string	"STRMACH"
	.string	"CHIPTUN"
	.string	"VA"
	.zero	5
	.string	"WAVSHAP"
	.string	"2OP FM"
	.zero	1
	.string	"GRANULR"
	.string	"HARMONC"
	.string	"WAVETBL"
	.string	"CHORDS"
	.zero	1
	.string	"SPEECH"
	.zero	1
	.string	"SWARM"
	.zero	2
	.string	"PARTICL"
	.string	"STRING"
	.zero	1
	.string	"MODAL"
	.zero	2
	.globl	ext_state
	.section	.exts
	.align	2
	.type	ext_state, @object
	.size	ext_state, 560
ext_state:
	.zero	560
	.globl	ext_s16
	.section	.ext3
	.type	ext_s16, @object
	.size	ext_s16, 4
ext_s16:
	.string	"VOL"
	.globl	ext_s15
	.type	ext_s15, @object
	.size	ext_s15, 4
ext_s15:
	.string	"GLD"
	.globl	ext_s14
	.type	ext_s14, @object
	.size	ext_s14, 4
ext_s14:
	.string	"VEL"
	.globl	ext_s13
	.type	ext_s13, @object
	.size	ext_s13, 4
ext_s13:
	.string	"MMD"
	.globl	ext_s12
	.type	ext_s12, @object
	.size	ext_s12, 4
ext_s12:
	.string	"TMD"
	.globl	ext_s11
	.type	ext_s11, @object
	.size	ext_s11, 4
ext_s11:
	.string	"AUX"
	.globl	ext_s10
	.type	ext_s10, @object
	.size	ext_s10, 4
ext_s10:
	.string	"FIN"
	.globl	ext_s9
	.type	ext_s9, @object
	.size	ext_s9, 3
ext_s9:
	.string	"FM"
	.globl	ext_n16
	.type	ext_n16, @object
	.size	ext_n16, 7
ext_n16:
	.string	"Volume"
	.globl	ext_n15
	.type	ext_n15, @object
	.size	ext_n15, 6
ext_n15:
	.string	"Glide"
	.globl	ext_n14
	.type	ext_n14, @object
	.size	ext_n14, 9
ext_n14:
	.string	"Velocity"
	.globl	ext_n13
	.type	ext_n13, @object
	.size	ext_n13, 10
ext_n13:
	.string	"Morph Env"
	.globl	ext_n12
	.type	ext_n12, @object
	.size	ext_n12, 11
ext_n12:
	.string	"Timbre Env"
	.globl	ext_n11
	.type	ext_n11, @object
	.size	ext_n11, 8
ext_n11:
	.string	"Aux Mix"
	.globl	ext_n10
	.type	ext_n10, @object
	.size	ext_n10, 10
ext_n10:
	.string	"Fine Tune"
	.globl	ext_n9
	.type	ext_n9, @object
	.size	ext_n9, 10
ext_n9:
	.string	"Pitch Env"
	.globl	ext_s8
	.text
	.type	ext_s8, @object
	.size	ext_s8, 4
ext_s8:
	.string	"LEV"
	.globl	ext_s7
	.type	ext_s7, @object
	.size	ext_s7, 4
ext_s7:
	.string	"TUN"
	.globl	ext_s6
	.type	ext_s6, @object
	.size	ext_s6, 4
ext_s6:
	.string	"LPG"
	.globl	ext_s5
	.type	ext_s5, @object
	.size	ext_s5, 4
ext_s5:
	.string	"DEC"
	.globl	ext_s4
	.type	ext_s4, @object
	.size	ext_s4, 4
ext_s4:
	.string	"MOR"
	.globl	ext_s3
	.type	ext_s3, @object
	.size	ext_s3, 4
ext_s3:
	.string	"TIM"
	.globl	ext_s2
	.type	ext_s2, @object
	.size	ext_s2, 4
ext_s2:
	.string	"HRM"
	.globl	ext_s1
	.type	ext_s1, @object
	.size	ext_s1, 4
ext_s1:
	.string	"ENG"
	.globl	ext_n8
	.type	ext_n8, @object
	.size	ext_n8, 6
ext_n8:
	.string	"Level"
	.globl	ext_n7
	.type	ext_n7, @object
	.size	ext_n7, 5
ext_n7:
	.string	"Tune"
	.globl	ext_n6
	.type	ext_n6, @object
	.size	ext_n6, 11
ext_n6:
	.string	"LPG Colour"
	.globl	ext_n5
	.type	ext_n5, @object
	.size	ext_n5, 6
ext_n5:
	.string	"Decay"
	.globl	ext_n4
	.type	ext_n4, @object
	.size	ext_n4, 6
ext_n4:
	.string	"Morph"
	.globl	ext_n3
	.type	ext_n3, @object
	.size	ext_n3, 7
ext_n3:
	.string	"Timbre"
	.globl	ext_n2
	.type	ext_n2, @object
	.size	ext_n2, 10
ext_n2:
	.string	"Harmonics"
	.globl	ext_n1
	.type	ext_n1, @object
	.size	ext_n1, 7
ext_n1:
	.string	"Engine"
	.globl	ext_short
	.type	ext_short, @object
	.size	ext_short, 5
ext_short:
	.string	"PLTS"
	.globl	ext_long
	.type	ext_long, @object
	.size	ext_long, 7
ext_long:
	.string	"PLAITS"
	.globl	dsp_s6
	.section	.ext6
	.type	dsp_s6, @object
	.size	dsp_s6, 4
dsp_s6:
	.string	"EXC"
	.globl	dsp_s5
	.type	dsp_s5, @object
	.size	dsp_s5, 4
dsp_s5:
	.string	"INP"
	.globl	dsp_s4
	.type	dsp_s4, @object
	.size	dsp_s4, 4
dsp_s4:
	.string	"DMP"
	.globl	dsp_s3
	.type	dsp_s3, @object
	.size	dsp_s3, 4
dsp_s3:
	.string	"BRI"
	.globl	dsp_s2
	.type	dsp_s2, @object
	.size	dsp_s2, 4
dsp_s2:
	.string	"STR"
	.globl	dsp_n6
	.type	dsp_n6, @object
	.size	dsp_n6, 8
dsp_n6:
	.string	"Exciter"
	.globl	dsp_n5
	.type	dsp_n5, @object
	.size	dsp_n5, 6
dsp_n5:
	.string	"Input"
	.globl	dsp_n4
	.type	dsp_n4, @object
	.size	dsp_n4, 8
dsp_n4:
	.string	"Damping"
	.globl	dsp_n3
	.type	dsp_n3, @object
	.size	dsp_n3, 11
dsp_n3:
	.string	"Brightness"
	.globl	dsp_n2
	.type	dsp_n2, @object
	.size	dsp_n2, 10
dsp_n2:
	.string	"Structure"
	.globl	dsp_short
	.type	dsp_short, @object
	.size	dsp_short, 4
dsp_short:
	.string	"DSP"
	.globl	dsp_long
	.type	dsp_long, @object
	.size	dsp_long, 8
dsp_long:
	.string	"DAISYSP"
	.ident	"GCC: (GNU) 16.2.0"
	.else
#NO_APP
	.file	"ext.c"
	.text
	.section	.ext2,"ax",@progbits
	.align	2
	.globl	ext_engine_text
	.type	ext_engine_text, @function
ext_engine_text:
	move.l 8(%sp),%d1
	move.l %d1,%d0
	lsl.l #4,%d0
	move.l 12(%sp),%a0
	add.l %d1,%d0
	moveq #15,%d1
	asr.l %d1,%d0
	moveq #16,%d1
	cmp.l %d0,%d1
	jge .L2
	moveq #16,%d0
.L3:
	mvz.w %d0,%d0
	move.l %a0,4(%sp)
	lsl.l #3,%d0
	add.l #ext_engine_names,%d0
	move.l %d0,12(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,8(%sp)
	jmp 1074365954
.L2:
	tst.l %d0
	jge .L3
	clr.l %d0
	jra .L3
	.size	ext_engine_text, .-ext_engine_text
	.align	2
	.type	copy_desc, @function
copy_desc:
	move.l %a2,-(%sp)
	move.w 10(%sp),%d0
	sub.l %a0,%a0
	mulu.w #84,%d0
	move.l %d0,%a1
	add.l #1100630152,%a1
	move.w 14(%sp),%d0
	mulu.w #84,%d0
	add.l #1100630152,%d0
.L5:
	lea (%a0,%d0.l),%a2
	moveq #84,%d1
	move.l (%a2),(%a1,%a0.l)
	addq.l #4,%a0
	cmp.l %a0,%d1
	jne .L5
	move.l (%sp)+,%a2
	rts
	.size	copy_desc, .-copy_desc
	.section	.ext5,"ax",@progbits
	.align	2
	.globl	dsp_engine_text
	.type	dsp_engine_text, @function
dsp_engine_text:
	move.l %d2,-(%sp)
	moveq #15,%d2
	move.l 12(%sp),%a0
	move.l 16(%sp),%d1
	lea (%a0,%a0.l*2),%a0
	move.l %a0,%d0
	asr.l %d2,%d0
	mov3q.l #2,%d2
	cmp.l %d0,%d2
	jge .L8
	mov3q.l #2,%d0
.L9:
	mvz.w %d0,%d0
	move.l %d1,8(%sp)
	lsl.l #3,%d0
	add.l #dsp_engine_names,%d0
	move.l %d0,16(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	jmp 1074365954
.L8:
	tst.l %d0
	jge .L9
	clr.l %d0
	jra .L9
	.size	dsp_engine_text, .-dsp_engine_text
	.align	2
	.globl	dsp_input_text
	.type	dsp_input_text, @function
dsp_input_text:
	move.l %d2,-(%sp)
	moveq #11,%d2
	move.l 12(%sp),%d0
	move.l 16(%sp),%d1
	muls.l %d2,%d0
	moveq #15,%d2
	asr.l %d2,%d0
	moveq #10,%d2
	cmp.l %d0,%d2
	jge .L11
	moveq #10,%d0
.L12:
	mulu.w #6,%d0
	move.l %d1,8(%sp)
	add.l #dsp_input_names,%d0
	move.l %d0,16(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	jmp 1074365954
.L11:
	tst.l %d0
	jge .L12
	clr.l %d0
	jra .L12
	.size	dsp_input_text, .-dsp_input_text
	.section	.ext4,"ax",@progbits
	.align	2
	.type	ext_view_machine, @function
ext_view_machine:
	move.l %a2,-(%sp)
	move.l 8(%sp),%a2
	move.l (%a2),%a0
	move.l %a2,-(%sp)
	move.l 144(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	tst.l %d0
	jge .L14
	move.l 116(%a2),-(%sp)
	jsr 1074489554
	move.l %d0,-(%sp)
	move.l 120(%a2),-(%sp)
	jsr 1074423646
	lea (12,%sp),%sp
.L15:
	move.l %d0,8(%sp)
	move.l (%sp)+,%a2
	jmp 1074514544
.L14:
	move.l %d0,-(%sp)
	move.l 104(%a2),-(%sp)
	jsr 1074455700
	addq.l #8,%sp
	jra .L15
	.size	ext_view_machine, .-ext_view_machine
	.section	.extd,"ax",@progbits
	.align	2
	.type	dd_name_knobs, @function
dd_name_knobs:
	move.w 6(%sp),%d0
	move.l #1075595396,%a0
	mulu.w #7,%d0
	move.l %d0,%a1
	add.l #dd_label,%a1
.L17:
	mvz.b (%a1)+,%d0
	lea (52,%a0),%a0
	mulu.w #5,%d0
	add.l #dd_pool,%d0
	move.l %d0,-4(%a0)
	move.l %d0,-12(%a0)
	cmp.l #1075595760,%a0
	jne .L17
	rts
	.size	dd_name_knobs, .-dd_name_knobs
	.align	2
	.globl	dd_engine_text
	.type	dd_engine_text, @function
dd_engine_text:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	move.l 20(%sp),%d0
	move.l 16(%sp),%d2
	move.l %d0,4(%sp)
	moveq #11,%d0
	muls.l %d0,%d2
	moveq #15,%d0
	asr.l %d0,%d2
	moveq #10,%d0
	cmp.l %d2,%d0
	jge .L20
	moveq #10,%d2
.L21:
	move.l %d2,-(%sp)
	jsr dd_name_knobs
	mulu.w #7,%d2
	addq.l #4,%sp
	move.l #ext_fmt_s,%d0
	move.l %d0,16(%sp)
	move.l 4(%sp),%d0
	add.l #dd_names,%d2
	move.l %d2,20(%sp)
	move.l %d0,12(%sp)
	move.l (%sp)+,%d2
	addq.l #4,%sp
	jmp 1074365954
.L20:
	tst.l %d2
	jge .L21
	clr.l %d2
	jra .L21
	.size	dd_engine_text, .-dd_engine_text
	.section	.ext7,"ax",@progbits
	.align	2
	.globl	dsp_out_text
	.type	dsp_out_text, @function
dsp_out_text:
	move.w #16383,%a0
	move.l 12(%sp),%d1
	cmp.l 8(%sp),%a0
	slt %d0
	neg.l %d0
	tst.b %d0
	jeq .L23
	mov3q.l #6,%d0
.L24:
	add.l #dsp_out_names,%d0
	move.l %d0,12(%sp)
	move.l #ext_fmt_s,%d0
	move.l %d0,8(%sp)
	move.l %d1,4(%sp)
	jmp 1074365954
.L23:
	clr.l %d0
	jra .L24
	.size	dsp_out_text, .-dsp_out_text
	.section	.ext9,"ax",@progbits
	.align	2
	.globl	jn_sysex
	.type	jn_sysex, @function
jn_sysex:
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.l 16(%sp),%a0
	moveq #21,%d3
	move.l 20(%sp),%d1
	move.b 4(%a0),%d0
	mvz.b %d0,%d2
	cmp.l %d2,%d3
	jne .L26
	moveq #12,%d4
	cmp.l %d1,%d4
	jge .L27
	move.b 5(%a0),%d0
	mov3q.l #7,%d1
	move.l #1076432344,%a1
	moveq #11,%d3
	and.l %d1,%d0
	move.b (%a1,%d0.l),%d2
	mvz.b %d2,%d0
	cmp.l %d0,%d3
	jcs .L27
	move.l #-2147423744,%a1
	moveq #41,%d4
	mvz.b (%a1,%d0.l),%d0
	cmp.l %d0,%d4
	jne .L27
	clr.l %d0
	lea jn_mailbox+13,%a1
.L28:
	move.b 6(%a0,%d0.l),%d1
	moveq #127,%d3
	addq.l #1,%d0
	mov3q.l #6,%d4
	and.l %d3,%d1
	move.b %d1,-1(%a1,%d0.l)
	cmp.l %d0,%d4
	jne .L28
	moveq #1,%d0
	move.b %d2,jn_mailbox+12
	move.b %d0,jn_mailbox+11
.L27:
	movem.l (%sp),#28
	mov3q.l #1,%d0
	lea (12,%sp),%sp
	rts
.L26:
	move.l %d0,%d2
	add.l #-22,%d2
	mvz.b %d2,%d2
	lsr.l #1,%d2
	jne .L27
	mov3q.l #7,%d4
	cmp.l %d1,%d4
	jge .L27
	tst.b 5(%a0)
	jeq .L29
	lea jn_mailbox+36,%a1
	moveq #127,%d0
.L30:
	clr.b (%a1)
	subq.l #1,%d0
	lea (10,%a1),%a1
	tst.l %d0
	jne .L30
	move.b 6(%a0),%d0
	jpl .L31
	moveq #127,%d0
.L31:
	move.b %d0,jn_mailbox+9
	move.b 4(%a0),%d0
	add.l #-22,%d0
	move.b %d0,jn_mailbox+19
	moveq #1,%d0
	move.b %d0,jn_mailbox+8
.L32:
	subq.l #1,%d1
	addq.l #7,%a0
	moveq #8,%d2
.L33:
	move.l %d2,%d0
	add.l #12,%d0
	cmp.l %d1,%d0
	jge .L27
	move.b (%a0),%d0
	moveq #126,%d4
	mvz.b %d0,%d3
	cmp.l %d3,%d4
	jcs .L34
	ext.w %d0
	mulu.w #10,%d0
	move.l %d0,%a1
	clr.l %d0
	add.l #jn_mailbox+36,%a1
.L35:
	move.b 1(%a0,%d0.l),%d3
	jeq .L36
	move.b %d3,(%a1,%d0.l)
	addq.l #1,%d0
	moveq #9,%d3
	cmp.l %d0,%d3
	jne .L35
.L36:
	clr.b %d4
	move.b %d4,(%a1,%d0.l)
.L34:
	add.l #14,%d2
	lea (14,%a0),%a0
	jra .L33
.L29:
	moveq #22,%d2
	eor.l %d2,%d0
	mvz.b jn_mailbox+19,%d2
	tst.b %d0
	sne %d0
	neg.l %d0
	mvz.b %d0,%d0
	cmp.l %d2,%d0
	jne .L27
	jra .L32
	.size	jn_sysex, .-jn_sysex
	.section	.exto,"ax",@progbits
	.align	2
	.type	mod_text, @function
mod_text:
	lea (-16,%sp),%sp
	move.l 24(%sp),%d1
	move.l %d1,%d0
	lsl.l #3,%d0
	movem.l #3084,(%sp)
	move.l 28(%sp),%a0
	mov3q.l #6,%d3
	sub.l %d1,%d0
	moveq #15,%d1
	asr.l %d1,%d0
	cmp.l %d0,%d3
	jge .L45
	mov3q.l #6,%d0
.L46:
	move.l %d0,%a3
	moveq #10,%d3
	lea (%a3,%d0.l*2),%a1
	lea mod_label,%a2
	move.b (%a1,%a2.l),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L50
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #2,%d1
	add.l #mod_pool,%d1
.L47:
	move.l %d1,1075598252
	moveq #10,%d3
	move.l %d1,1075598244
	move.b 1(%a2,%a1.l),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L51
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #2,%d1
	add.l #mod_pool,%d1
.L48:
	move.l %d1,1075598304
	moveq #10,%d3
	move.l %d1,1075598296
	move.b 2(%a2,%a1.l),%d1
	mvz.b %d1,%d2
	cmp.l %d2,%d3
	jcs .L52
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #2,%d1
	add.l #mod_pool,%d1
.L49:
	move.l %d1,1075598356
	move.l %d1,1075598348
	lea ext_fmt_s,%a3
	move.l %a3,24(%sp)
	mulu.w #6,%d0
	move.l %a0,20(%sp)
	movem.l (%sp),#3084
	add.l #mod_names,%d0
	move.l %d0,28(%sp)
	lea (16,%sp),%sp
	jmp 1074365954
.L45:
	tst.l %d0
	jge .L46
	clr.l %d0
	jra .L46
.L50:
	move.l #jn_empty,%d1
	jra .L47
.L51:
	move.l #jn_empty,%d1
	jra .L48
.L52:
	move.l #jn_empty,%d1
	jra .L49
	.size	mod_text, .-mod_text
	.align	2
	.globl	usb_free
	.type	usb_free, @function
usb_free:
	move.l 4(%sp),%d0
	move.l 1094562704,%a0
.L54:
	tst.l %d0
	jgt .L56
	mov3q.l #1,%d0
.L53:
	rts
.L56:
	tst.l %a0
	jeq .L57
	move.l 52(%a0),%a0
	subq.l #1,%d0
	jra .L54
.L57:
	clr.l %d0
	jra .L53
	.size	usb_free, .-usb_free
	.section	.ext9
	.align	2
	.type	ext_try_send, @function
ext_try_send:
	subq.l #4,%sp
	tst.l 1123449384
	jeq .L59
.L61:
	clr.l %d0
.L58:
	addq.l #4,%sp
	rts
.L59:
	tst.l 1094562372
	jne .L61
	mvz.w #3800,%d0
	cmp.l 1094562392.l,%d0
	jcs .L61
	mov3q.l #2,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L58
	move.l 8(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l %d0,8(%sp)
	jsr 1073752544
	addq.l #8,%sp
	move.l (%sp),%d0
	jra .L58
	.size	ext_try_send, .-ext_try_send
	.section	.extp,"ax",@progbits
	.align	2
	.type	ext_project, @function
ext_project:
	link.w %fp,#-28
	lea ext_proj,%a0
	move.l %d2,-(%sp)
	move.l (%a0),%d1
	addq.l #1,%d1
	move.l %d1,(%a0)
	tst.b %d1
	jne .L66
	move.l #1081903571,%a0
	mov3q.l #1,%a1
.L68:
	move.l #ext_proj-1081903567,%d2
	addq.l #1,%a0
	move.b -1(%a0,%d2.l),%d2
	move.b -1(%a0),%d0
	eor.l %d2,%d0
	move.l %a1,%d2
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	and.l %d0,%d2
	move.l %d2,%a1
	cmp.l #1081903587,%a0
	jne .L68
	tst.l %d2
	jeq .L69
	and.l #16383,%d1
	tst.l %d1
	jne .L66
.L69:
	moveq #16,%d0
	move.l #-260222380,%a1
	mov3q.l #5,%a0
	move.l %a1,-22(%fp)
	move.l #1081903566,%a1
	move.b %d0,-18(%fp)
.L70:
	move.b (%a0,%a1.l),%d0
	jeq .L71
	moveq #127,%d1
	addq.l #1,%a0
	and.l %d1,%d0
	moveq #20,%d2
	move.b %d0,-23(%a0,%fp.l)
	cmp.l %a0,%d2
	jne .L70
.L71:
	moveq #-9,%d0
	move.b %d0,-22(%fp,%a0.l)
	pea 1(%a0)
	pea -22(%fp)
	jsr ext_try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L66
	move.l #1081903571,%a0
.L73:
	lea ext_proj-1081903567,%a1
	move.b (%a0),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L73
.L66:
	move.l -32(%fp),%d2
	unlk %fp
	rts
	.size	ext_project, .-ext_project
	.section	.extq,"ax",@progbits
	.align	2
	.type	diag_text, @function
diag_text:
	lea (-16,%sp),%sp
	moveq #12,%d0
	movem.l #1052,(%sp)
	move.l 24(%sp),%d3
	asr.l %d0,%d3
	mov3q.l #7,%d0
	and.l %d0,%d3
	moveq #11,%d0
	mvz.b 1093765506,%d2
	cmp.l %d2,%d0
	jge .L86
	clr.l %d2
.L86:
	mov3q.l #6,%d0
	cmp.l %d3,%d0
	jcs .L87
	move.w .L89(%pc,%d3.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&7
.L89:
	.word .L95-.L89
	.word .L98-.L89
	.word .L93-.L89
	.word .L92-.L89
	.word .L91-.L89
	.word .L90-.L89
	.word .L88-.L89
.L95:
	move.l ext_diag_max,%d2
.L88:
	lea diag_key,%a0
	mvs.b (%a0,%d3.l),%d3
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	pea diag_fmt
	move.l 40(%sp),-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#1052
	lea (32,%sp),%sp
	rts
.L98:
	clr.l %d4
	lea usb_free,%a2
.L94:
	move.l %d4,%d2
	addq.l #1,%d4
	move.l %d4,-(%sp)
	jsr (%a2)
	addq.l #4,%sp
	tst.l %d0
	jeq .L88
	moveq #40,%d0
	cmp.l %d4,%d0
	jne .L94
	moveq #40,%d2
	jra .L88
.L93:
	move.l 1079807120,%d2
	jra .L88
.L92:
	mulu.w #152,%d2
	move.l %d2,%a0
	add.l #1092966707,%a0
	mvz.b (%a0),%d2
	jra .L88
.L91:
	move.l #-2147423744,%a0
	mvz.b (%a0,%d2.l),%d2
	jra .L88
.L90:
	move.l 1094562392,%d2
	jra .L88
.L87:
	clr.l ext_diag_max
	clr.l %d2
	jra .L88
	.size	diag_text, .-diag_text
	.section	.ext4
	.align	2
	.globl	ext_page_record
	.type	ext_page_record, @function
ext_page_record:
	lea (-12,%sp),%sp
	movem.l #1036,(%sp)
	move.l 16(%sp),%a2
	move.l 20(%sp),%d2
	move.l (%a2),%a0
	move.l %a2,-(%sp)
	move.l 104(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l %d0,%d3
	mov3q.l #7,%d0
	cmp.l %d2,%d0
	jcs .L105
	move.l %d3,%d0
	subq.l #4,%d0
	lsr.l #1,%d0
	jne .L102
	move.l %a2,-(%sp)
	jsr ext_view_machine
	addq.l #4,%sp
	moveq #44,%d1
	cmp.l %d0,%d1
	jne .L103
	lea ext_p2_order,%a0
.L106:
	move.l (%a0,%d2.l*4),%d0
.L100:
	movem.l (%sp),#1036
	lea (12,%sp),%sp
	rts
.L103:
	moveq #51,%d1
	cmp.l %d0,%d1
	jne .L104
	lea dsp_p2_order,%a0
	jra .L106
.L104:
	moveq #45,%d1
	cmp.l %d0,%d1
	jne .L102
	lea dsps_p2_order,%a0
	jra .L106
.L102:
	move.l %d3,-(%sp)
	jsr 1074787700
	addq.l #1,%d2
	mvz.w %d2,%d2
	addq.l #4,%sp
	move.l %d0,%a0
	move.l (%a0,%d2.l*4),%d0
	jra .L100
.L105:
	clr.l %d0
	jra .L100
	.size	ext_page_record, .-ext_page_record
	.align	2
	.globl	ext_page_title
	.type	ext_page_title, @function
ext_page_title:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a2
	move.l (%a2),%a0
	move.l %a2,-(%sp)
	move.l 104(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l %d0,%d2
	subq.l #4,%d0
	lsr.l #1,%d0
	jne .L108
	move.l %a2,-(%sp)
	jsr ext_view_machine
	addq.l #4,%sp
	moveq #44,%d1
	cmp.l %d0,%d1
	jne .L109
	move.l #ext_p2_title,%d0
.L107:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L109:
	moveq #51,%d1
	cmp.l %d0,%d1
	jne .L111
	move.l #dsp_p2_title,%d0
	jra .L107
.L111:
	moveq #45,%d1
	cmp.l %d0,%d1
	jne .L108
	move.l #dsps_p2_title,%d0
	jra .L107
.L108:
	move.l %d2,-(%sp)
	jsr 1074787700
	addq.l #4,%sp
	move.l %d0,%a0
	move.l (%a0),%d0
	jra .L107
	.size	ext_page_title, .-ext_page_title
	.align	2
	.globl	ext_param_record
	.type	ext_param_record, @function
ext_param_record:
	move.l %d2,-(%sp)
	moveq #41,%d1
	move.l 8(%sp),%a0
	move.l 12(%sp),%d0
	cmp.l %a0,%d1
	jcc .L113
.L116:
	clr.l %d0
.L112:
	move.l (%sp)+,%d2
	rts
.L113:
	move.l %a0,%d1
	add.l #-9,%d1
	lsr.l #3,%d1
	jne .L115
	moveq #52,%d1
	cmp.l %d0,%d1
	jcs .L116
	lsl.l #3,%d0
	add.l %a0,%d0
	move.l #1094563324,%a0
	move.l -36(%a0,%d0.l*4),%d0
	jra .L112
.L115:
	moveq #45,%d2
	cmp.l %d0,%d2
	jne .L117
	moveq #17,%d1
	cmp.l %a0,%d1
	jeq .L120
	moveq #19,%d2
	cmp.l %a0,%d2
	jeq .L121
.L117:
	move.l %a0,%d1
	add.l #-17,%d1
	lsr.l #3,%d1
	jne .L118
	moveq #45,%d1
	cmp.l %d0,%d1
	jeq .L122
	moveq #51,%d2
	cmp.l %d0,%d2
	jeq .L123
	moveq #44,%d1
	cmp.l %d0,%d1
	jeq .L124
	move.w #39,%a1
.L119:
	lea -17(%a1,%a0.l),%a0
	move.l %a0,%d0
	jra .L112
.L122:
	move.w #441,%a1
	jra .L119
.L123:
	move.w #430,%a1
	jra .L119
.L124:
	move.w #422,%a1
	jra .L119
.L118:
	move.l #1094563156,%a1
	move.l (%a1,%a0.l*4),%d0
	jra .L112
.L120:
	moveq #39,%d0
	jra .L112
.L121:
	mvz.w #441,%d0
	jra .L112
	.size	ext_param_record, .-ext_param_record
	.section	.extd
	.align	2
	.globl	dd_descriptors
	.type	dd_descriptors, @function
dd_descriptors:
	lea (-12,%sp),%sp
	movem.l #3076,(%sp)
	mvz.w #390,%d2
	move.l #1075595388,%a2
	lea copy_desc,%a3
.L126:
	pea 410.w
	move.l %d2,-(%sp)
	jsr (%a3)
	move.l #dd_short,(%a2)
	addq.l #1,%d2
	lea (52,%a2),%a2
	addq.l #8,%sp
	cmp.l #1075595804,%a2
	jne .L126
	move.l #dd_eng,%d0
	move.l %d0,1075595392
	move.l %d0,1075595384
	move.l #dd_engine_text,%d0
	move.l %d0,1100662944
	clr.l -(%sp)
	jsr dd_name_knobs
	movem.l 4(%sp),#3076
	lea (16,%sp),%sp
	rts
	.size	dd_descriptors, .-dd_descriptors
	.section	.extj,"ax",@progbits
	.align	2
	.globl	jn_patch_text
	.type	jn_patch_text, @function
jn_patch_text:
	move.l %d2,-(%sp)
	moveq #127,%d2
	move.l 12(%sp),%d1
	asr.l #8,%d1
	move.l %d1,%d0
	cmp.l %d1,%d2
	jge .L129
	moveq #127,%d0
.L130:
	mov3q.l #7,%d2
	and.l %d0,%d2
	asr.l #3,%d0
	move.l %d2,%a0
	mov3q.l #7,%d2
	and.l %d2,%d0
	addq.l #1,%a0
	moveq #63,%d2
	addq.l #1,%d0
	cmp.l %d1,%d2
	jlt .L132
	moveq #65,%d1
.L131:
	move.l %a0,-(%sp)
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	pea jn_fmt
	move.l 32(%sp),-(%sp)
	jsr 1074365954
	lea (20,%sp),%sp
	move.l (%sp)+,%d2
	rts
.L129:
	tst.l %d1
	jge .L130
	clr.l %d0
	jra .L130
.L132:
	moveq #66,%d1
	jra .L131
	.size	jn_patch_text, .-jn_patch_text
	.section	.ext9
	.align	2
	.type	pat_text, @function
pat_text:
	lea (-56,%sp),%sp
	movem.l #17468,(%sp)
	move.b 75(%sp),%d3
	move.b jn_mailbox+19,%d0
	move.l 64(%sp),%d4
	move.l %d4,%d5
	asr.l #8,%d5
	move.l 60(%sp),%d1
	move.l #1081903571,%a0
	move.l 68(%sp),%d2
	lea jn_mailbox-1081903551,%a2
	move.l %d1,28(%sp)
	move.l %d5,%a6
	eor.l %d3,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L134:
	move.b (%a0,%a2.l),%d1
	move.b (%a0)+,%d5
	move.w %d5,%a1
	move.l %a1,%d5
	eor.l %d5,%d1
	tst.b %d1
	seq %d1
	mvs.b %d1,%d1
	neg.l %d1
	and.l %d1,%d0
	cmp.l #1081903587,%a0
	jne .L134
	tst.l %d0
	jne .L135
	move.b %d0,jn_mailbox+8
.L136:
	move.b jn_mailbox+10,%d0
	jeq .L138
	subq.l #1,%d0
	move.b %d0,jn_mailbox+10
.L139:
	tst.b %d3
	jeq .L148
	move.l #fm_fmt_d,%d0
	move.l %a6,68(%sp)
	move.l %d0,64(%sp)
	jra .L162
.L135:
	tst.b jn_mailbox+8.l
	jeq .L136
	move.b jn_mailbox+9,%d1
	jeq .L139
	move.l %a6,%d0
	tst.l %a6
	jge .L145
	clr.l %d0
.L145:
	mvz.b %d1,%d1
	cmp.l %d1,%d0
	jlt .L146
	move.l %d1,%d0
	subq.l #1,%d0
.L146:
	moveq #10,%d1
	muls.l %d0,%d1
	move.l %d1,%a0
	add.l #jn_mailbox+36,%a0
	tst.b (%a0)
	jeq .L150
	mulu.w #10,%d0
	add.l #jn_mailbox+36,%d0
.L147:
	lea ext_fmt_s,%a1
	move.l %d0,68(%sp)
	move.l %a1,64(%sp)
.L162:
	move.l %d2,60(%sp)
	movem.l (%sp),#17468
	lea (56,%sp),%sp
	jmp 1074365954
.L138:
	mov3q.l #4,-(%sp)
	jsr usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L139
	moveq #16,%d5
	move.l #-260222380,%d1
	mov3q.l #5,%a0
	move.l %d1,34(%sp)
	move.l #1081903566,%a1
	move.b %d5,38(%sp)
.L140:
	move.b (%a0,%a1.l),%d0
	jeq .L141
	moveq #127,%d1
	addq.l #1,%a0
	and.l %d1,%d0
	moveq #20,%d5
	move.b %d0,33(%a0,%sp.l)
	cmp.l %a0,%d5
	jne .L140
.L141:
	moveq #-9,%d0
	lea (1,%a0),%a1
	move.l %a1,24(%sp)
	move.b %d0,34(%sp,%a0.l)
	move.l #1081903571,%a0
.L143:
	move.b (%a0),(%a2,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L143
	moveq #-56,%d1
	lea (34,%sp),%a2
	move.b %d1,jn_mailbox+10
	jsr 1073752340
	move.l %a2,-(%sp)
	move.l 28(%sp),-(%sp)
	jsr 1073752544
	addq.l #8,%sp
	tst.b %d3
	jeq .L149
	moveq #24,%d0
.L144:
	moveq #-9,%d5
	move.b %d0,38(%sp)
	move.b %d5,39(%sp)
	move.l %a2,-(%sp)
	mov3q.l #6,-(%sp)
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
	jra .L139
.L149:
	moveq #19,%d0
	jra .L144
.L150:
	move.l #jn_empty,%d0
	jra .L147
.L148:
	move.l %d2,68(%sp)
	move.l %d4,64(%sp)
	movem.l (%sp),#17468
	move.l 28(%sp),%d1
	move.l %d1,60(%sp)
	lea (56,%sp),%sp
	jra jn_patch_text
	.size	pat_text, .-pat_text
	.align	2
	.globl	jn_pat_text
	.type	jn_pat_text, @function
jn_pat_text:
	clr.l -(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	jsr pat_text
	lea (16,%sp),%sp
	rts
	.size	jn_pat_text, .-jn_pat_text
	.align	2
	.globl	fm_pat_text
	.type	fm_pat_text, @function
fm_pat_text:
	mov3q.l #1,-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	jsr pat_text
	lea (16,%sp),%sp
	rts
	.size	fm_pat_text, .-fm_pat_text
	.section	.extl,"ax",@progbits
	.align	2
	.globl	jn_descriptors
	.type	jn_descriptors, @function
jn_descriptors:
	lea (-24,%sp),%sp
	movem.l #3132,(%sp)
	move.l #jn_long,%d4
	mov3q.l #-1,%d2
	move.l #jn_short,%d3
	move.l #1075594928,%a2
	lea copy_desc,%a3
.L167:
	move.l %d2,%d1
	mov3q.l #5,%d5
	mvz.w #410,%d0
	add.l #383,%d1
	cmp.l %d2,%d5
	jcs .L166
	moveq #40,%d0
.L166:
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	jsr (%a3)
	move.l %d4,40(%a2)
	move.l %d3,48(%a2)
	addq.l #1,%d2
	move.l #jn_name,%d0
	add.l #11,%d4
	move.l %d0,44(%a2)
	lea (52,%a2),%a2
	addq.l #4,%d3
	addq.l #8,%sp
	mov3q.l #7,%d5
	cmp.l %d2,%d5
	jne .L167
	movem.l (%sp),#3132
	move.l #jn_pat_text,%d0
	move.l %d0,1100662272
	lea (24,%sp),%sp
	rts
	.size	jn_descriptors, .-jn_descriptors
	.section	.exto
	.align	2
	.globl	ext_gate
	.type	ext_gate, @function
ext_gate:
	link.w %fp,#-12
	move.l 8(%fp),%d0
	mov3q.l #7,%d1
	move.l %d2,-(%sp)
	move.l #1076432344,%a0
	lea ext_state,%a1
	mov3q.l #-1,%d2
	and.l %d0,%d1
	mvz.b (%a0,%d0.l),%d0
	mulu.w #12,%d0
	move.l %d0,%a0
	moveq #70,%d0
	muls.l %d1,%d0
	add.l #-2147418536,%a0
	cmp.l (%a0),%d2
	jne .L171
	cmp.l 8(%a0),%d2
	jne .L171
	cmp.l 4(%a0),%d2
	jeq .L172
	tst.l 1079807120
	jeq .L172
.L171:
	moveq #1,%d1
	move.b %d1,69(%a1,%d0.l)
.L173:
	move.l -16(%fp),%d2
	unlk %fp
	jra ext_project
.L172:
	add.l %d0,%a1
	lea (69,%a1),%a0
	move.l %a0,-12(%fp)
	tst.b (%a0)
	jeq .L173
	tst.b 66(%a1)
	jne .L173
	move.l #-260222380,%d0
	move.l %d0,-7(%fp)
	moveq #-9,%d0
	moveq #17,%d2
	mov3q.l #7,-(%sp)
	pea -7(%fp)
	move.b %d1,-2(%fp)
	move.b %d0,-1(%fp)
	move.b %d2,-3(%fp)
	jsr ext_try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L173
	move.l -12(%fp),%a0
	clr.b (%a0)
	jra .L173
	.size	ext_gate, .-ext_gate
	.section	.ext7
	.align	2
	.globl	dsp_excite
	.type	dsp_excite, @function
dsp_excite:
	lea (-124,%sp),%sp
	movem.l #23676,(%sp)
	move.l 136(%sp),%a3
	mvz.b 8(%a3),%d0
	muls.w #11,%d0
	asr.l #7,%d0
	move.l %d0,%a6
	mov3q.l #1,%d0
	cmp.l %a6,%d0
	jne .L185
	move.l #1076432344,%a0
	move.l 128(%sp),%a1
	mvz.b (%a1,%a0.l),%d0
	move.l #1075573068,%a0
	move.l (%a0,%d0.l*4),%d2
.L186:
	clr.l %d0
	lea (40,%sp),%a2
.L188:
	lea (%a3,%d0.l),%a0
	moveq #84,%d1
	move.w (%a0),(%a2,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d1
	jne .L188
	move.l %d2,%d0
	clr.l %d1
	lsl.l #5,%d0
	lea dsp_x_word,%a4
	move.l %d0,%a1
	add.l #1094563324,%a1
.L192:
	move.l (%a1),%d0
	tst.l %d0
	jle .L189
	moveq #52,%d3
	mov3q.l #4,%d4
	muls.l %d3,%d0
	move.l %d0,%a0
	add.l #1075575064,%a0
	cmp.l %d1,%d4
	jge .L190
	move.l 16(%a0),%d0
.L191:
	move.w %d0,(%a2,%d1.l*2)
.L189:
	addq.l #1,%d1
	addq.l #4,%a1
	moveq #8,%d5
	cmp.l %d1,%d5
	jne .L192
	move.l #1076429692,%a0
	move.l 140(%sp),-(%sp)
	move.l (%a0,%d2.l*4),%a0
	move.l %a2,-(%sp)
	move.l 140(%sp),-(%sp)
	move.l 140(%sp),-(%sp)
	jsr (%a0)
	lea (16,%sp),%sp
.L184:
	move.l %a6,%d0
	movem.l (%sp),#23676
	lea (124,%sp),%sp
	rts
.L185:
	mov3q.l #2,%d0
	cmp.l %a6,%d0
	jne .L193
	moveq #15,%d2
	jra .L186
.L190:
	move.l 8(%a0),%d0
	moveq #127,%d6
	move.l 12(%a0),%a0
	sub.l %d0,%a0
	move.l %a0,%d5
	divs.l %d6,%d5
	mvz.b (%a4,%d1.l),%d3
	mvz.b (%a3,%d3.l*2),%d3
	muls.l %d5,%d3
	add.l %d3,%d0
	jra .L191
.L193:
	sub.l %a6,%a6
	jra .L184
	.size	dsp_excite, .-dsp_excite
	.text
	.align	2
	.globl	ext_render_body
	.type	ext_render_body, @function
ext_render_body:
	lea (-108,%sp),%sp
	moveq #11,%d1
	movem.l #23580,(%sp)
	move.l 112(%sp),%a3
	move.l %a3,%d0
	lsl.l #5,%d0
	move.l %a3,%d2
	move.l #1076432344,%a2
	add.l %a3,%a2
	move.l #-2147423744,%a0
	move.l %d0,%a4
	mov3q.l #7,%d0
	and.l %d0,%d2
	mvz.b (%a2),%d0
	add.l #-2147418376,%a4
	move.l (%a4),%a6
	move.b (%a0,%d0.l),%d0
	move.b %d2,%d3
	add.l #-40,%d0
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jcs .L197
	move.w .L199(%pc,%d0.l*2),%d0
	ext.l %d0
	jmp %pc@(2,%d0:l)
	.balignw 2,0x284c
	.swbeg	&12
.L199:
	.word .L203-.L199
	.word .L202-.L199
	.word .L201-.L199
	.word .L197-.L199
	.word .L197-.L199
	.word .L200-.L199
	.word .L197-.L199
	.word .L197-.L199
	.word .L197-.L199
	.word .L197-.L199
	.word .L197-.L199
	.word .L198-.L199
.L198:
	move.l 124(%sp),-(%sp)
	move.l 124(%sp),-(%sp)
	move.l 124(%sp),-(%sp)
	move.l %a3,-(%sp)
	moveq #16,%d3
	jsr dsp_excite
	lea (16,%sp),%sp
	or.l %d2,%d3
	tst.l %d0
	jeq .L197
.L204:
	move.l %a3,-(%sp)
	move.l %d0,32(%sp)
	jsr ext_gate
	addq.l #4,%sp
	move.l 28(%sp),%d0
	subq.l #2,%d0
	tst.l %d0
	jeq .L205
	moveq #120,%d0
	moveq #64,%d1
	and.l %d3,%d0
	cmp.l %d0,%d1
	jeq .L205
	move.l %d2,%d0
	add.l #-268431872,%d0
	lsl.l #3,%d0
	move.l %d0,%a0
	move.l %d2,%d0
	lsl.l #3,%d0
	clr.l (%a0)
	move.l %d0,%a0
	add.l #-2147454972,%a0
	clr.l (%a0)
.L205:
	move.w %d2,%d0
	clr.l %d1
	sub.l %a0,%a0
	mulu.w #70,%d0
	move.l %d0,%a3
	add.l #ext_state,%a3
.L206:
	move.l 120(%sp),%a1
	mvz.w (%a1,%d1.l),%d0
	move.w (%a3,%d1.l),%a1
	addq.l #2,%d1
	lsr.l #1,%d0
	and.l #16383,%d0
	move.l %a1,%d4
	move.w %d0,30(%sp,%d1.l)
	eor.l %d4,%d0
	move.l %a0,%d4
	tst.w %d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d4
	moveq #32,%d0
	move.l %d4,%a0
	cmp.l %d1,%d0
	jne .L206
	tst.l %a6
	jne .L207
	moveq #70,%d0
	moveq #127,%d4
	muls.l %d2,%d0
	moveq #1,%d1
	move.l #-2147457084,%a1
	move.l %d0,%a0
	add.l #ext_state,%a0
	move.l 124(%sp),%d0
	swap %d0
	ext.l %d0
	move.b %d1,66(%a0)
	and.l %d4,%d0
	move.b %d0,64(%a0)
	mvz.b (%a2),%d0
	move.b (%a1,%d0.l*2),%d0
	and.l %d4,%d0
	move.b %d0,65(%a0)
.L208:
	clr.l %d0
.L210:
	lea 32(%sp,%d0.l),%a0
	moveq #32,%d1
	move.w (%a0),32(%a3,%d0.l)
	addq.l #2,%d0
	cmp.l %d0,%d1
	jne .L210
	moveq #70,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #ext_state+67,%a0
	move.b #1,(%a0)
	jra .L209
.L200:
	moveq #32,%d3
.L239:
	or.l %d2,%d3
.L197:
	clr.l (%a4)
	move.l 124(%sp),-(%sp)
	move.l 124(%sp),-(%sp)
	move.l 124(%sp),-(%sp)
	move.l %a3,-(%sp)
	jsr 1074872060
	mov3q.l #1,(%a4)
	lea (16,%sp),%sp
	clr.l %d0
	jra .L204
.L201:
	moveq #64,%d3
	jra .L239
.L202:
	moveq #8,%d3
	jra .L239
.L203:
	moveq #72,%d3
	jra .L239
.L207:
	tst.l %d4
	jne .L208
	moveq #70,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #ext_state+66,%a0
	tst.b (%a0)
	jne .L208
.L209:
	moveq #70,%d4
	muls.l %d4,%d2
	lea ext_state,%a2
	lea 68(%a2,%d2.l),%a0
	move.b (%a0),%d0
	jeq .L212
	subq.l #1,%d0
	move.b %d0,(%a0)
.L212:
	lea (%a2,%d2.l),%a0
	tst.b 67(%a0)
	jeq .L196
	move.b 66(%a0),%d0
	jne .L214
	tst.b 68(%a0)
	jne .L196
.L214:
	move.l #-260222380,%a0
	move.l %a0,64(%sp)
	tst.b %d0
	jeq .L215
	moveq #4,%d0
	lea 64(%a2,%d2.l),%a0
	move.b %d3,69(%sp)
	move.b %d0,68(%sp)
	move.w (%a0),70(%sp)
	move.w #8,%a0
.L216:
	lea (64,%sp),%a4
	clr.l %d0
	lea (%a4,%a0.l),%a1
.L217:
	move.w 32(%a3,%d0.l),%d1
	moveq #127,%d4
	addq.l #2,%d0
	addq.l #2,%a1
	move.l %d1,%d3
	lsr.l #7,%d3
	and.l %d4,%d1
	and.l %d4,%d3
	move.b %d1,-1(%a1)
	moveq #32,%d1
	move.b %d3,-2(%a1)
	cmp.l %d0,%d1
	jne .L217
	moveq #-9,%d3
	move.b %d3,96(%sp,%a0.l)
	pea 33(%a0)
	move.l %a4,-(%sp)
	jsr ext_try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L196
	clr.l %d0
.L218:
	move.w 32(%a3),(%a3)
	addq.l #2,%a3
	addq.l #1,%d0
	moveq #16,%d4
	cmp.l %d0,%d4
	jne .L218
	clr.w %d0
	moveq #16,%d1
	move.w %d0,66(%a2,%d2.l)
	move.b %d1,68(%a2,%d2.l)
.L196:
	movem.l (%sp),#23580
	lea (108,%sp),%sp
	rts
.L215:
	moveq #3,%d0
	move.b %d3,69(%sp)
	mov3q.l #6,%a0
	move.b %d0,68(%sp)
	jra .L216
	.size	ext_render_body, .-ext_render_body
	.section	.extc,"ax",@progbits
	.align	2
	.globl	fm_descriptors
	.type	fm_descriptors, @function
fm_descriptors:
	lea (-24,%sp),%sp
	movem.l #7196,(%sp)
	mvz.w #374,%d4
	lea fm_look,%a3
	move.l #fm_long,%d3
	move.l #fm_short,%d2
	move.l #1075594512,%a2
	lea copy_desc,%a4
.L241:
	mvs.w (%a3)+,%d0
	lea (52,%a2),%a2
	move.l %d0,-(%sp)
	move.l %d4,-(%sp)
	jsr (%a4)
	move.l %d3,-12(%a2)
	move.l %d2,-4(%a2)
	addq.l #1,%d4
	move.l #fm_sname,%d0
	add.l #9,%d3
	move.l %d0,-8(%a2)
	addq.l #4,%d2
	addq.l #8,%sp
	cmp.l #1075594928,%a2
	jne .L241
	move.l #fm_pat_text,%d0
	movem.l (%sp),#7196
	move.l %d0,1100661600
	lea (24,%sp),%sp
	rts
	.size	fm_descriptors, .-fm_descriptors
	.section	.extw,"ax",@progbits
	.align	2
	.globl	ext_render
	.type	ext_render, @function
ext_render:
	subq.l #4,%sp
	move.l %a2,-(%sp)
	move.l #-66617332,%a2
	move.l (%a2),4(%sp)
	move.l 24(%sp),-(%sp)
	move.l 24(%sp),-(%sp)
	move.l 24(%sp),-(%sp)
	move.l 24(%sp),-(%sp)
	jsr ext_render_body
	move.l (%a2),%d0
	sub.l 20(%sp),%d0
	lea (16,%sp),%sp
	cmp.l ext_diag_max.l,%d0
	jls .L243
	move.l %d0,ext_diag_max
.L243:
	move.l (%sp)+,%a2
	addq.l #4,%sp
	rts
	.size	ext_render, .-ext_render
	.section	.extq
	.align	2
	.globl	diag_desc
	.type	diag_desc, @function
diag_desc:
	pea 410.w
	pea 444.w
	jsr copy_desc
	addq.l #8,%sp
	move.l #diag_text,%d0
	move.l %d0,1100667480
	rts
	.size	diag_desc, .-diag_desc
	.section	.exto
	.align	2
	.globl	mod_desc
	.type	mod_desc, @function
mod_desc:
	pea 410.w
	pea 444.w
	jsr copy_desc
	addq.l #8,%sp
	move.l #mod_text,%d0
	move.l %d0,1100667480
	move.l #mod_long,%d0
	move.l %d0,1075598192
	move.l #mod_short,%d0
	move.l %d0,1075598200
	rts
	.size	mod_desc, .-mod_desc
	.section	.ext7
	.align	2
	.globl	dsp_descriptors2
	.type	dsp_descriptors2, @function
dsp_descriptors2:
	lea (-12,%sp),%sp
	movem.l #7168,(%sp)
	move.w #430,%a3
	lea copy_desc,%a4
	move.l %a4,%a2
.L248:
	pea 410.w
	move.l %a3,-(%sp)
	jsr (%a4)
	addq.l #1,%a3
	addq.l #8,%sp
	cmp.l #438,%a3
	jne .L248
	move.l #dsp_out_text,%d0
	mov3q.l #6,%a3
	move.l %d0,1100666556
	lea dsps_rec,%a4
.L249:
	pea 410.w
	mvs.w (%a4)+,%d0
	subq.l #1,%a3
	move.l %d0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	tst.l %a3
	jne .L249
	move.l #dsp_engine_text,%d0
	move.l %d0,1100665128
	pea 100.w
	pea 420.w
	jsr (%a2)
	pea 101.w
	move.w #441,%a3
	pea 421.w
	jsr (%a2)
	lea (16,%sp),%sp
.L250:
	pea -402(%a3)
	move.l %a3,-(%sp)
	jsr (%a2)
	addq.l #1,%a3
	addq.l #8,%sp
	cmp.l #449,%a3
	jne .L250
	pea 410.w
	pea 443.w
	jsr (%a2)
	pea 410.w
	pea 441.w
	jsr (%a2)
	lea (16,%sp),%sp
#APP
| 896 "ext.c" 1
	movel #P_DIAG,%d0
| 0 "" 2
#NO_APP
	tst.l %d0
	jeq .L251
	movem.l (%sp),#7168
	lea (12,%sp),%sp
	jra diag_desc
.L251:
	movem.l (%sp),#7168
	lea (12,%sp),%sp
	jra mod_desc
	.size	dsp_descriptors2, .-dsp_descriptors2
	.section	.ext5
	.align	2
	.globl	dsp_descriptors
	.type	dsp_descriptors, @function
dsp_descriptors:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	mvz.w #449,%d2
	lea copy_desc,%a2
.L256:
	pea 410.w
	move.l %d2,-(%sp)
	jsr (%a2)
	addq.l #1,%d2
	addq.l #8,%sp
	cmp.l #455,%d2
	jne .L256
	move.l #dsp_engine_text,%d0
	move.l %d0,1100667900
	move.l #dsp_input_text,%d0
	move.l %d0,1100668236
	pea 100.w
	move.l %d2,-(%sp)
	jsr (%a2)
	pea 101.w
	pea 456.w
	jsr (%a2)
	lea (16,%sp),%sp
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	jra dsp_descriptors2
	.size	dsp_descriptors, .-dsp_descriptors
	.section	.ext2
	.align	2
	.globl	ext_descriptors
	.type	ext_descriptors, @function
ext_descriptors:
	move.l %a2,-(%sp)
	move.l %d2,-(%sp)
	pea 410.w
	pea 408.w
	lea copy_desc,%a2
	jsr (%a2)
	mvz.w #424,%d2
	move.l #ext_engine_text,%d0
	move.l %d0,1100664456
	pea 410.w
	pea 409.w
	jsr (%a2)
	pea 100.w
	pea 414.w
	jsr (%a2)
	pea 101.w
	pea 415.w
	jsr (%a2)
	lea (32,%sp),%sp
	pea 40.w
	pea 422.w
	jsr (%a2)
	pea 40.w
	pea 423.w
	jsr (%a2)
	lea (16,%sp),%sp
.L259:
	pea 410.w
	move.l %d2,-(%sp)
	jsr (%a2)
	addq.l #1,%d2
	addq.l #8,%sp
	cmp.l #429,%d2
	jne .L259
	pea 101.w
	move.l %d2,-(%sp)
	jsr (%a2)
	jsr dsp_descriptors
	jsr dd_descriptors
	jsr jn_descriptors
	moveq #1,%d0
	addq.l #8,%sp
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	move.b %d0,ext_desc_done
	rts
	.size	ext_descriptors, .-ext_descriptors
	.section	.exto
	.align	2
	.globl	ext_ui_tick
	.type	ext_ui_tick, @function
ext_ui_tick:
	move.l %a3,-(%sp)
	move.l %a2,-(%sp)
	tst.b ext_desc_done.l
	jne .L262
	jsr ext_descriptors
	jsr fm_descriptors
.L262:
	tst.b jn_mailbox+11.l
	jeq .L261
	clr.b %d0
	moveq #11,%d1
	move.b %d0,jn_mailbox+11
	mvz.b jn_mailbox+12,%d0
	cmp.l %d0,%d1
	jcs .L261
	move.l #-2147423744,%a0
	moveq #41,%d1
	mvz.b (%a0,%d0.l),%d0
	cmp.l %d0,%d1
	jne .L261
	sub.l %a2,%a2
	lea jn_mailbox+13,%a3
.L264:
	mvz.b jn_mailbox+12,%d0
	move.b (%a2,%a3.l),%d1
	mulu.w #76,%d0
	add.l %a2,%d0
	mvz.w %d0,%d0
	add.l %d0,%d0
	move.l %d0,%a0
	add.l #1092966709,%a0
	clr.b %d0
	move.b %d1,(%a0)
	lsl.l #8,%d1
	move.b %d0,1(%a0)
	and.l #65280,%d1
	pea 10(%a2)
	mvz.b jn_mailbox+12,%d0
	addq.l #1,%a2
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	jsr 1074918394
	lea (12,%sp),%sp
	mov3q.l #6,%d1
	cmp.l %a2,%d1
	jne .L264
.L261:
	move.l (%sp)+,%a2
	move.l (%sp)+,%a3
	rts
	.size	ext_ui_tick, .-ext_ui_tick
	.section	.ext2
	.align	2
	.type	ext_pvt_text, @function
ext_pvt_text:
	jsr ext_ui_tick
	clr.l %d0
	rts
	.size	ext_pvt_text, .-ext_pvt_text
	.section	.extg,"a"
	.type	mod_short, @object
	.size	mod_short, 4
mod_short:
	.string	"MOD"
	.type	mod_long, @object
	.size	mod_long, 5
mod_long:
	.string	"Mode"
	.type	mod_label, @object
	.size	mod_label, 21
mod_label:
	.base64	"AAEC"
	.base64	"AAEC"
	.base64	"AAED"
	.base64	"BAUG"
	.base64	"AAEH"
	.base64	"AAgJ"
	.base64	"BAsK"
	.section	.ext8,"a"
	.type	mod_pool, @object
	.size	mod_pool, 44
mod_pool:
	.string	"STA"
	.string	"END"
	.string	"LOP"
	.string	"SLC"
	.string	"POS"
	.string	"SIZ"
	.string	"DNS"
	.string	"SPD"
	.string	"DEC"
	.string	"BRI"
	.string	"CYC"
	.section	.ext3,"a"
	.type	mod_names, @object
	.size	mod_names, 42
mod_names:
	.string	"ONE"
	.zero	2
	.string	"LOOP"
	.zero	1
	.string	"SLICE"
	.string	"GRAIN"
	.string	"STRCH"
	.string	"PLUCK"
	.string	"WAVE"
	.zero	1
	.type	diag_fmt, @object
	.size	diag_fmt, 5
diag_fmt:
	.string	"%c%d"
	.type	diag_key, @object
	.size	diag_key, 8
diag_key:
	.ascii	"TUPKMRSC"
	.globl	ext_diag_max
	.section	.exts,"aw"
	.align	2
	.type	ext_diag_max, @object
	.size	ext_diag_max, 4
ext_diag_max:
	.zero	4
	.section	.extk,"a"
	.type	jn_empty, @object
	.size	jn_empty, 4
jn_empty:
	.string	"---"
	.globl	jn_mailbox
	.section	.extn,"aw"
	.align	2
	.type	jn_mailbox, @object
	.size	jn_mailbox, 1306
jn_mailbox:
	.long	1247104591
	.long	jn_sysex
	.byte	0
	.byte	0
	.byte	0
	.byte	0
	.byte	0
	.zero	2
	.zero	4
	.byte	0
	.zero	2
	.zero	14
	.zero	2
	.zero	8
	.zero	1260
	.section	.extr,"a"
	.align	2
	.type	fm_look, @object
	.size	fm_look, 16
fm_look:
	.word	410
	.word	40
	.word	40
	.word	410
	.word	410
	.word	100
	.word	101
	.word	410
	.type	fm_fmt_d, @object
	.size	fm_fmt_d, 3
fm_fmt_d:
	.string	"%d"
	.globl	fm_sname
	.type	fm_sname, @object
	.size	fm_sname, 4
fm_sname:
	.string	"6OP"
	.globl	fm_name
	.type	fm_name, @object
	.size	fm_name, 8
fm_name:
	.string	"6-OP FM"
	.type	fm_short, @object
	.size	fm_short, 32
fm_short:
	.string	"PAT"
	.string	"TIM"
	.string	"MOR"
	.string	"DEC"
	.string	"LPG"
	.string	"TUN"
	.string	"LEV"
	.string	"LEN"
	.type	fm_long, @object
	.size	fm_long, 72
fm_long:
	.string	"Voice"
	.zero	3
	.string	"Timbre"
	.zero	2
	.string	"Morph"
	.zero	3
	.string	"Decay"
	.zero	3
	.string	"LPG Col"
	.zero	1
	.string	"Tune"
	.zero	4
	.string	"Level"
	.zero	3
	.string	"Gate"
	.zero	4
	.section	.ext8
	.type	dsp_x_word, @object
	.size	dsp_x_word, 5
dsp_x_word:
	.base64	"DQgJDA4="
	.globl	dsps_s_fld
	.type	dsps_s_fld, @object
	.size	dsps_s_fld, 4
dsps_s_fld:
	.string	"DGN"
	.globl	dsps_n_fld
	.type	dsps_n_fld, @object
	.size	dsps_n_fld, 14
dsps_n_fld:
	.string	"Diag TUPKMRSC"
	.globl	dsps_n_smp
	.type	dsps_n_smp, @object
	.size	dsps_n_smp, 12
dsps_n_smp:
	.string	"Card Sample"
	.globl	dsps_s5
	.type	dsps_s5, @object
	.size	dsps_s5, 4
dsps_s5:
	.string	"MIX"
	.globl	dsps_n5
	.type	dsps_n5, @object
	.size	dsps_n5, 4
dsps_n5:
	.string	"Mix"
	.globl	dsps_p2_title
	.type	dsps_p2_title, @object
	.size	dsps_p2_title, 10
dsps_p2_title:
	.string	"SD SAMPLE"
	.globl	dsps_p2_order
	.align	2
	.type	dsps_p2_order, @object
	.size	dsps_p2_order, 32
dsps_p2_order:
	.long	39
	.long	442
	.long	444
	.long	441
	.long	445
	.long	446
	.long	447
	.long	448
	.align	2
	.type	dsps_rec, @object
	.size	dsps_rec, 16
dsps_rec:
	.word	416
	.word	417
	.word	418
	.word	419
	.word	439
	.word	440
	.word	420
	.word	421
	.globl	dsps_short
	.type	dsps_short, @object
	.size	dsps_short, 5
dsps_short:
	.string	"DSPS"
	.globl	dsps_long
	.type	dsps_long, @object
	.size	dsps_long, 11
dsps_long:
	.string	"DSP SAMPLE"
	.type	dsp_out_names, @object
	.size	dsp_out_names, 12
dsp_out_names:
	.string	"VOICE"
	.string	"MAIN"
	.zero	1
	.globl	dsp_p2_order
	.align	2
	.type	dsp_p2_order, @object
	.size	dsp_p2_order, 32
dsp_p2_order:
	.long	433
	.long	432
	.long	435
	.long	430
	.long	431
	.long	434
	.long	436
	.long	437
	.globl	dsp_s16
	.type	dsp_s16, @object
	.size	dsp_s16, 4
dsp_s16:
	.string	"WID"
	.globl	dsp_s15
	.type	dsp_s15, @object
	.size	dsp_s15, 4
dsp_s15:
	.string	"XP5"
	.globl	dsp_s14
	.type	dsp_s14, @object
	.size	dsp_s14, 4
dsp_s14:
	.string	"XLV"
	.globl	dsp_s13
	.type	dsp_s13, @object
	.size	dsp_s13, 4
dsp_s13:
	.string	"XP4"
	.globl	dsp_s12
	.type	dsp_s12, @object
	.size	dsp_s12, 4
dsp_s12:
	.string	"OUT"
	.globl	dsp_s11
	.type	dsp_s11, @object
	.size	dsp_s11, 3
dsp_s11:
	.string	"FB"
	.globl	dsp_s10
	.type	dsp_s10, @object
	.size	dsp_s10, 4
dsp_s10:
	.string	"XDC"
	.globl	dsp_s9
	.type	dsp_s9, @object
	.size	dsp_s9, 4
dsp_s9:
	.string	"XTN"
	.globl	dsp_n16
	.type	dsp_n16, @object
	.size	dsp_n16, 6
dsp_n16:
	.string	"Width"
	.globl	dsp_n15
	.type	dsp_n15, @object
	.size	dsp_n15, 12
dsp_n15:
	.string	"Exc Param 5"
	.globl	dsp_n14
	.type	dsp_n14, @object
	.size	dsp_n14, 10
dsp_n14:
	.string	"Exc Level"
	.globl	dsp_n13
	.type	dsp_n13, @object
	.size	dsp_n13, 12
dsp_n13:
	.string	"Exc Param 4"
	.globl	dsp_n12
	.type	dsp_n12, @object
	.size	dsp_n12, 7
dsp_n12:
	.string	"Output"
	.globl	dsp_n11
	.type	dsp_n11, @object
	.size	dsp_n11, 9
dsp_n11:
	.string	"Feedback"
	.globl	dsp_n10
	.type	dsp_n10, @object
	.size	dsp_n10, 10
dsp_n10:
	.string	"Exc Decay"
	.globl	dsp_n9
	.type	dsp_n9, @object
	.size	dsp_n9, 9
dsp_n9:
	.string	"Exc Tune"
	.globl	dsp_p2_title
	.type	dsp_p2_title, @object
	.size	dsp_p2_title, 8
dsp_p2_title:
	.string	"EXCITER"
	.globl	ext_proj
	.section	.exts
	.align	2
	.type	ext_proj, @object
	.size	ext_proj, 20
ext_proj:
	.zero	20
	.section	.extk
	.type	jn_fmt, @object
	.size	jn_fmt, 7
jn_fmt:
	.string	"%c%d%d"
	.globl	jn_name
	.type	jn_name, @object
	.size	jn_name, 5
jn_name:
	.string	"JUNO"
	.type	jn_short, @object
	.size	jn_short, 32
jn_short:
	.string	"PAT"
	.string	"CUT"
	.string	"RES"
	.string	"ENV"
	.string	"ATK"
	.string	"DEC"
	.string	"REL"
	.string	"LEN"
	.section	.extm,"a"
	.type	jn_long, @object
	.size	jn_long, 88
jn_long:
	.string	"Patch"
	.zero	5
	.string	"Cutoff"
	.zero	4
	.string	"Resonance"
	.zero	1
	.string	"Env Amount"
	.string	"Attack"
	.zero	4
	.string	"Decay"
	.zero	5
	.string	"Release"
	.zero	3
	.string	"Gate"
	.zero	6
	.section	.exte,"a"
	.type	dd_eng, @object
	.size	dd_eng, 4
dd_eng:
	.string	"ENG"
	.globl	dd_short
	.type	dd_short, @object
	.size	dd_short, 5
dd_short:
	.string	"DDRM"
	.globl	dd_long
	.type	dd_long, @object
	.size	dd_long, 9
dd_long:
	.string	"DIGIDRUM"
	.type	dd_label, @object
	.size	dd_label, 77
dd_label:
	.base64	"AAECGhscHQ=="
	.base64	"AAEFHhscHQ=="
	.base64	"AAECGhscHQ=="
	.base64	"AAEfIBscHQ=="
	.base64	"AAEbDSEiIw=="
	.base64	"AAEJJBscHQ=="
	.base64	"AAElJhscHQ=="
	.base64	"AAEkDRscHQ=="
	.base64	"AAEWEBAQEA=="
	.base64	"AAEXCgcQEA=="
	.base64	"AAEYFwsZEA=="
	.type	dd_pool, @object
	.size	dd_pool, 195
dd_pool:
	.string	"PTCH"
	.string	"DEC"
	.zero	1
	.string	"RAMP"
	.string	"HOLD"
	.string	"TICK"
	.string	"NOIS"
	.string	"DIRT"
	.string	"BUMP"
	.string	"BENV"
	.string	"SNAP"
	.string	"TONE"
	.string	"TUNE"
	.string	"GAP"
	.zero	1
	.string	"HPF"
	.zero	1
	.string	"LPF"
	.zero	1
	.string	"MTAL"
	.string	"-"
	.zero	3
	.string	"RICH"
	.string	"TOP"
	.zero	1
	.string	"TTUN"
	.string	"SIZE"
	.string	"PEAK"
	.string	"DIST"
	.string	"ENH"
	.zero	1
	.string	"DUAL"
	.string	"CLIC"
	.string	"RDEC"
	.string	"MOD"
	.zero	1
	.string	"MFRQ"
	.string	"MDEC"
	.string	"NDEC"
	.string	"CLPS"
	.string	"CDEC"
	.string	"SNAR"
	.string	"SPTC"
	.string	"SDEC"
	.string	"FB"
	.zero	2
	.string	"TREM"
	.string	"TFRQ"
	.section	.extg
	.type	dd_names, @object
	.size	dd_names, 77
dd_names:
	.string	"EFM-BD"
	.string	"EFM-SD"
	.string	"EFM-XT"
	.string	"EFM-CP"
	.string	"EFM-RS"
	.string	"EFM-CB"
	.string	"EFM-HH"
	.string	"EFM-CY"
	.string	"TRX-RS"
	.string	"TRX-CB"
	.string	"TRX-CL"
	.globl	ext_pvt_param
	.section	.rodata
	.align	2
	.type	ext_pvt_param, @object
	.size	ext_pvt_param, 20
ext_pvt_param:
	.long	-2147483648
	.long	468
	.long	0
	.long	0
	.long	ext_pvt_text
	.globl	ext_p2_title
	.section	.ext3
	.type	ext_p2_title, @object
	.size	ext_p2_title, 14
ext_p2_title:
	.string	"PLAITS PAGE 2"
	.align	2
	.type	ext_p2_order, @object
	.size	ext_p2_order, 32
ext_p2_order:
	.long	425
	.long	426
	.long	422
	.long	424
	.long	423
	.long	427
	.long	428
	.long	429
	.section	.ext6,"a"
	.type	dsp_input_names, @object
	.size	dsp_input_names, 66
dsp_input_names:
	.string	"INT"
	.zero	2
	.string	"NAT"
	.zero	2
	.string	"NOISE"
	.string	"BD"
	.zero	3
	.string	"SD"
	.zero	3
	.string	"RS/CP"
	.string	"BT"
	.zero	3
	.string	"LT"
	.zero	3
	.string	"MT/HT"
	.string	"CH/OH"
	.string	"CY/CB"
	.type	dsp_engine_names, @object
	.size	dsp_engine_names, 24
dsp_engine_names:
	.string	"MODAL"
	.zero	2
	.string	"STRING"
	.zero	1
	.string	"RESON"
	.zero	2
	.globl	ext_desc_done
	.section	.exts
	.type	ext_desc_done, @object
	.size	ext_desc_done, 1
ext_desc_done:
	.zero	1
	.section	.ext3
	.type	ext_fmt_s, @object
	.size	ext_fmt_s, 3
ext_fmt_s:
	.string	"%s"
	.type	ext_engine_names, @object
	.size	ext_engine_names, 136
ext_engine_names:
	.string	"VA VCF"
	.zero	1
	.string	"PHASDST"
	.string	"WAVTERR"
	.string	"STRMACH"
	.string	"CHIPTUN"
	.string	"VA"
	.zero	5
	.string	"WAVSHAP"
	.string	"2OP FM"
	.zero	1
	.string	"GRANULR"
	.string	"HARMONC"
	.string	"WAVETBL"
	.string	"CHORDS"
	.zero	1
	.string	"SPEECH"
	.zero	1
	.string	"SWARM"
	.zero	2
	.string	"PARTICL"
	.string	"STRING"
	.zero	1
	.string	"MODAL"
	.zero	2
	.globl	ext_state
	.section	.exts
	.align	2
	.type	ext_state, @object
	.size	ext_state, 560
ext_state:
	.zero	560
	.globl	ext_s16
	.section	.ext3
	.type	ext_s16, @object
	.size	ext_s16, 4
ext_s16:
	.string	"VOL"
	.globl	ext_s15
	.type	ext_s15, @object
	.size	ext_s15, 4
ext_s15:
	.string	"GLD"
	.globl	ext_s14
	.type	ext_s14, @object
	.size	ext_s14, 4
ext_s14:
	.string	"VEL"
	.globl	ext_s13
	.type	ext_s13, @object
	.size	ext_s13, 4
ext_s13:
	.string	"MMD"
	.globl	ext_s12
	.type	ext_s12, @object
	.size	ext_s12, 4
ext_s12:
	.string	"TMD"
	.globl	ext_s11
	.type	ext_s11, @object
	.size	ext_s11, 4
ext_s11:
	.string	"AUX"
	.globl	ext_s10
	.type	ext_s10, @object
	.size	ext_s10, 4
ext_s10:
	.string	"FIN"
	.globl	ext_s9
	.type	ext_s9, @object
	.size	ext_s9, 3
ext_s9:
	.string	"FM"
	.globl	ext_n16
	.type	ext_n16, @object
	.size	ext_n16, 7
ext_n16:
	.string	"Volume"
	.globl	ext_n15
	.type	ext_n15, @object
	.size	ext_n15, 6
ext_n15:
	.string	"Glide"
	.globl	ext_n14
	.type	ext_n14, @object
	.size	ext_n14, 9
ext_n14:
	.string	"Velocity"
	.globl	ext_n13
	.type	ext_n13, @object
	.size	ext_n13, 10
ext_n13:
	.string	"Morph Env"
	.globl	ext_n12
	.type	ext_n12, @object
	.size	ext_n12, 11
ext_n12:
	.string	"Timbre Env"
	.globl	ext_n11
	.type	ext_n11, @object
	.size	ext_n11, 8
ext_n11:
	.string	"Aux Mix"
	.globl	ext_n10
	.type	ext_n10, @object
	.size	ext_n10, 10
ext_n10:
	.string	"Fine Tune"
	.globl	ext_n9
	.type	ext_n9, @object
	.size	ext_n9, 10
ext_n9:
	.string	"Pitch Env"
	.globl	ext_s8
	.text
	.type	ext_s8, @object
	.size	ext_s8, 4
ext_s8:
	.string	"LEV"
	.globl	ext_s7
	.type	ext_s7, @object
	.size	ext_s7, 4
ext_s7:
	.string	"TUN"
	.globl	ext_s6
	.type	ext_s6, @object
	.size	ext_s6, 4
ext_s6:
	.string	"LPG"
	.globl	ext_s5
	.type	ext_s5, @object
	.size	ext_s5, 4
ext_s5:
	.string	"DEC"
	.globl	ext_s4
	.type	ext_s4, @object
	.size	ext_s4, 4
ext_s4:
	.string	"MOR"
	.globl	ext_s3
	.type	ext_s3, @object
	.size	ext_s3, 4
ext_s3:
	.string	"TIM"
	.globl	ext_s2
	.type	ext_s2, @object
	.size	ext_s2, 4
ext_s2:
	.string	"HRM"
	.globl	ext_s1
	.type	ext_s1, @object
	.size	ext_s1, 4
ext_s1:
	.string	"ENG"
	.globl	ext_n8
	.type	ext_n8, @object
	.size	ext_n8, 6
ext_n8:
	.string	"Level"
	.globl	ext_n7
	.type	ext_n7, @object
	.size	ext_n7, 5
ext_n7:
	.string	"Tune"
	.globl	ext_n6
	.type	ext_n6, @object
	.size	ext_n6, 11
ext_n6:
	.string	"LPG Colour"
	.globl	ext_n5
	.type	ext_n5, @object
	.size	ext_n5, 6
ext_n5:
	.string	"Decay"
	.globl	ext_n4
	.type	ext_n4, @object
	.size	ext_n4, 6
ext_n4:
	.string	"Morph"
	.globl	ext_n3
	.type	ext_n3, @object
	.size	ext_n3, 7
ext_n3:
	.string	"Timbre"
	.globl	ext_n2
	.type	ext_n2, @object
	.size	ext_n2, 10
ext_n2:
	.string	"Harmonics"
	.globl	ext_n1
	.type	ext_n1, @object
	.size	ext_n1, 7
ext_n1:
	.string	"Engine"
	.globl	ext_short
	.type	ext_short, @object
	.size	ext_short, 5
ext_short:
	.string	"PLTS"
	.globl	ext_long
	.type	ext_long, @object
	.size	ext_long, 7
ext_long:
	.string	"PLAITS"
	.globl	dsp_s6
	.section	.ext6
	.type	dsp_s6, @object
	.size	dsp_s6, 4
dsp_s6:
	.string	"EXC"
	.globl	dsp_s5
	.type	dsp_s5, @object
	.size	dsp_s5, 4
dsp_s5:
	.string	"INP"
	.globl	dsp_s4
	.type	dsp_s4, @object
	.size	dsp_s4, 4
dsp_s4:
	.string	"DMP"
	.globl	dsp_s3
	.type	dsp_s3, @object
	.size	dsp_s3, 4
dsp_s3:
	.string	"BRI"
	.globl	dsp_s2
	.type	dsp_s2, @object
	.size	dsp_s2, 4
dsp_s2:
	.string	"STR"
	.globl	dsp_n6
	.type	dsp_n6, @object
	.size	dsp_n6, 8
dsp_n6:
	.string	"Exciter"
	.globl	dsp_n5
	.type	dsp_n5, @object
	.size	dsp_n5, 6
dsp_n5:
	.string	"Input"
	.globl	dsp_n4
	.type	dsp_n4, @object
	.size	dsp_n4, 8
dsp_n4:
	.string	"Damping"
	.globl	dsp_n3
	.type	dsp_n3, @object
	.size	dsp_n3, 11
dsp_n3:
	.string	"Brightness"
	.globl	dsp_n2
	.type	dsp_n2, @object
	.size	dsp_n2, 10
dsp_n2:
	.string	"Structure"
	.globl	dsp_short
	.type	dsp_short, @object
	.size	dsp_short, 4
dsp_short:
	.string	"DSP"
	.globl	dsp_long
	.type	dsp_long, @object
	.size	dsp_long, 8
dsp_long:
	.string	"DAISYSP"
	.ident	"GCC: (GNU) 16.2.0"
	.endif
