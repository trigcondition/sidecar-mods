| Mod 0025 - Sidecar send FX reporter: sound index 0 per track and FX words 0/29/38..41 as host-link SysEx 0x20.
| GENERATED from sfx.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os); edit sfx.c.
	.include "symbols.inc"
#NO_APP
	.file	"sfx.c"
	.text
#APP
	.if	(P_MAXB < 1) + (P_MAXB > 8)
	.error	"0025 maxb: 1..8"
	.endif
	.align	2
	.globl	sfx_hook, sfx_copy_det, sfx_lock_det, sfx_knob_det
	.balign	16
sfx_hook:
	move.l	%d0,-(%sp)
	subq.l	#1,hook_gate+12
	ble.s	1f
	move.l	0x800067b8,%d0
	cmp.b	hook_gate+5,%d0
	bne.s	1f
	tst.l	hook_gate+8
	bne.s	1f
	move.l	(%sp)+,%d0
	addq.l	#4,%sp
	clr.l	%d1
	lea	0x8000e508,%a1
	jmp	0x401213aa
1:	move.l	(%sp)+,%d0
	lea	-16(%sp),%sp
	movem.l	%d0-%d1/%a0-%a1,(%sp)
	jsr	sfx_block
	movem.l	(%sp),%d0-%d1/%a0-%a1
	lea	16(%sp),%sp
	addq.l	#4,%sp
	clr.l	%d1
	lea	0x8000e508,%a1
	jmp	0x401213aa
sfx_copy_det:
	move.l	8(%sp),%d0
	moveq	#1,%d1
	lsl.l	%d0,%d1
	and.l	#0x1fff,%d1
	or.l	%d1,hook_gate+8
	lea	-16(%sp),%sp
	moveq	#12,%d0
	jmp	0x4011da68
sfx_lock_det:
	move.w	(%a0),%d6
	move.w	4(%a0),%d4
	moveq	#1,%d7
	lsl.l	%d6,%d7
	and.l	#0x1fff,%d7
	or.l	%d7,hook_gate+8
	jmp	0x4012096e
sfx_knob_det:
	move.l	8(%sp),%d0
	moveq	#1,%d1
	lsl.l	%d0,%d1
	and.l	#0x1fff,%d1
	or.l	%d1,hook_gate+8
	move.l	8(%sp),%d0
	moveq	#42,%d1
	jmp	0x4011f400

	.align	2
	.globl	sfx_lock_load
sfx_lock_load:
	cmp.l	%d4,%d6
	blt.s	1f
	jmp	0x40009046
1:	moveq	#49,%d6
	cmp.l	%d4,%d6
	blt.s	2f
	moveq	#12,%d6
	cmp.l	%d2,%d6
	bne.s	2f
	move.l	%a3,-(%sp)
	move.l	%a2,-(%sp)
	jsr	sfx_lock_merge
	addq.l	#8,%sp
	moveq	#-1,%d0
	moveq	#-1,%d1
2:	jmp	0x40009128
	.globl	sfx_rebuild
sfx_rebuild:
	moveq	#12,%d4
	cmp.l	%d1,%d4
	beq.s	1f
	jmp	0x40009354
1:	cmp.l	#152,%d3
	blt.s	2f
	lea	-12(%sp),%sp
	movem.l	%d1/%a0-%a1,(%sp)
	move.l	%d2,-(%sp)
	move.l	%d3,-(%sp)
	move.l	%d0,-(%sp)
	move.l	%a1,-(%sp)
	move.l	%a0,-(%sp)
	jsr	sfx_rebuild_c
	lea	20(%sp),%sp
	movem.l	(%sp),%d1/%a0-%a1
	lea	12(%sp),%sp
	jmp	0x4000932c
2:	jmp	0x400092b2
	.globl	sfx_incr
sfx_incr:
	cmp.l	%d0,%d3
	bne.s	1f
	moveq	#37,%d2
	cmp.l	%a0,%d2
	bcc.s	1f
	jmp	0x40009572
1:	move.l	(0,%a1,%a0.l*4),%d5
	clr.l	%d4
	jmp	0x4000945a
	.globl	sfx_kload
sfx_kload:
	lsl.l	#8,%d0
	move.w	%d0,8(%a0)
	move.l	0x50(%a1),76(%a0)
	move.l	0x54(%a1),80(%a0)
	jmp	0x40007f48
	.globl	sfx_ksave
sfx_ksave:
	lsl.l	#8,%d0
	move.w	%d0,68(%a2)
	move.l	(%a1),0x50(%a2)
	move.l	4(%a1),0x54(%a2)
	jmp	0x40007f92

#NO_APP
	.align	2
	.globl	sfx_block
	.type	sfx_block, @function
sfx_block:
	lea (-88,%sp),%sp
	movem.l #31996,(%sp)
	move.l -2147457096,%d4
	addq.l #1,sfx_st+88
	tst.l hook_gate+12
	jgt .L2
	moveq #16,%d0
	move.l %d0,hook_gate+12
	tst.b sfx_st+52.l
	jeq .L3
.L2:
	clr.l %d0
.L4:
	cmp.l sfx_st+44.l,%d4
	jeq .L5
	move.b %d4,hook_gate+5
	move.w #8191,%d6
	mvz.w #8191,%d1
	move.l %d4,sfx_st+44
	move.l %d1,sfx_st+40
	or.l %d1,hook_gate+8
	move.w %d6,sfx_st+94
.L5:
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L6
	tst.l rui_quiet
	jeq .L7
.L6:
	clr.b %d6
	clr.w %d0
	clr.l hook_gate+8
	move.b %d6,sfx_st+51
	move.w %d0,sfx_st+92
.L1:
	movem.l (%sp),#31996
	lea (88,%sp),%sp
	rts
.L3:
	addq.l #1,sfx_st+84
	mov3q.l #1,%d0
	jra .L4
.L7:
	tst.b sfx_st+51.l
	jne .L9
	moveq #1,%d1
	move.l #536813567,%d6
	or.l %d6,hook_gate+8
	move.b %d1,sfx_st+51
.L9:
	move.l hook_gate+8,%d5
	tst.l %d0
	jne .L33
	move.l %d5,%d0
	clr.w %d0
	swap %d0
	mvz.w sfx_st+92,%d1
	or.l %d5,%d0
	and.l #8191,%d0
	or.l %d1,%d0
	move.l %d0,%a6
.L10:
#APP
| 161 "sfx.c" 1
	moveq #P_MAXB,%d0
| 0 "" 2
#NO_APP
	move.l %d0,60(%sp)
	moveq #13,%d6
	mvz.w #2531,%d1
	move.l %d5,%d0
	clr.l %d7
	clr.w %d0
	swap %d0
	move.l %d6,44(%sp)
	muls.l %d4,%d1
	mvz.b sfx_st+50,%d3
	lea fxw,%a5
	lea sfx_st,%a3
	move.l %d1,64(%sp)
	move.l %d0,56(%sp)
.L31:
	mov3q.l #1,%d2
	lsl.l %d3,%d2
	move.l %a6,%d0
	and.l %d2,%d0
	tst.l %d0
	jeq .L12
	moveq #84,%d0
	moveq #11,%d1
	muls.l %d3,%d0
	move.l %d0,%a0
	add.l #trig_sound_array,%a0
	cmp.l %d3,%d1
	jlt .L34
	mov3q.l #2,%a2
.L13:
	move.l sfx_st+40,%d0
	btst %d3,%d0
	jeq .L15
	move.l %d3,%d1
	lsl.l #2,%d1
	move.l %d1,%a1
	add.l #-2147419048,%a1
	cmp.l (%a1),%d4
	jne .L16
	move.l %d2,%d1
	not.l %d1
	and.l %d0,%d1
	move.l %d1,sfx_st+40
.L15:
	lea (75,%sp),%a1
	clr.l %d0
.L19:
	move.l %d0,%d1
	asr.l #1,%d1
	moveq #127,%d6
	addq.l #2,%d0
	addq.l #2,%a1
	mvz.b (%a5,%d1.l),%d1
	lea (%a0,%d1.l*2),%a4
	move.b (%a4),%d1
	and.l %d6,%d1
	move.b %d1,-2(%a1)
	move.l %d1,48(%sp)
	mvz.b 1(%a4),%d1
	lsr.l #1,%d1
	move.b %d1,-1(%a1)
	cmp.l %d0,%a2
	jgt .L19
	move.l %d3,%d0
	sub.l %a0,%a0
	add.l %d0,%d0
	move.l 56(%sp),%d1
	lsr.l %d3,%d1
	move.l %d0,%a4
	mov3q.l #1,%d0
	and.l %d0,%d1
	add.l #sfx_st,%a4
.L20:
	move.b 75(%a0,%sp.l),%d0
	move.b (%a4,%a0.l),%d6
	addq.l #1,%a0
	move.w %d0,%a1
	move.l %a1,%d0
	eor.l %d0,%d6
	tst.b %d6
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d1
	cmp.l %a0,%a2
	jne .L20
	move.w sfx_st+92,%d0
	tst.l %d1
	jne .L21
	move.l %d5,%d1
	and.l %d2,%d1
	tst.l %d1
	jeq .L22
	move.w sfx_st+94,%a1
	or.l %d2,%d0
	move.l %d2,%d1
	not.l %d1
	and.l %d1,hook_gate+8
	move.l %a1,%d6
	and.l %d2,%d6
	move.w %d0,sfx_st+92
	tst.w %d6
	jne .L36
	and.l sfx_st+40,%d2
	tst.l %d2
	jne .L37
.L36:
	move.w #4,%a0
.L23:
	move.l %a1,%d0
	and.l %d0,%d1
	move.w %a0,54(%a3,%d3.l*2)
	move.w %d1,sfx_st+94
.L12:
	moveq #12,%d0
	cmp.l %d3,%d0
	jeq .L38
	addq.l #1,%d3
.L30:
	subq.l #1,44(%sp)
	tst.l 44(%sp)
	jne .L31
.L28:
	move.b %d3,sfx_st+50
	tst.w sfx_st+92.l
	jeq .L32
	mvz.w #32768,%d1
	or.l %d1,hook_gate+8
	jra .L1
.L33:
	move.w #8191,%a6
	jra .L10
.L34:
	move.w #12,%a2
	jra .L13
.L16:
	mvz.w #152,%d0
	moveq #11,%d6
	muls.l %d3,%d0
	cmp.l %d3,%d6
	jlt .L35
	move.w #20,%a0
.L18:
	move.l 64(%sp),%a4
	lea 42(%a4,%d0.l),%a1
	add.l %a1,%a0
	add.l #1092966627,%a0
	jra .L15
.L35:
	sub.l %a0,%a0
	jra .L18
.L37:
	move.w #3000,%a0
	jra .L23
.L22:
	move.l %d2,%d1
	and.l %d0,%d1
	tst.w %d1
	jeq .L12
	move.l %d3,%a0
	lea (27,%a0),%a0
	move.w (%a3,%a0.l*2),%d1
	subq.l #1,%d1
	move.w %d1,(%a3,%a0.l*2)
	jne .L12
	not.l %d2
	and.l %d0,%d2
	move.w %d2,sfx_st+92
	jra .L12
.L21:
	mvz.w %d0,%d0
	or.l 56(%sp),%d0
	or.l %d5,%d0
	and.l %d2,%d0
	tst.l %d0
	jne .L25
	mvz.b hook_gate+6,%d0
	addq.l #1,sfx_st+80
	cmp.l #255,%d0
	jeq .L25
	move.b hook_gate+6,%d0
	addq.l #1,%d0
	move.b %d0,hook_gate+6
.L25:
	move.w sfx_st+94,%d1
	move.l %d2,%d0
	not.l %d0
	or.l %d2,hook_gate+8
	and.l %d0,%d1
	move.w %d1,sfx_st+94
	cmp.l 60(%sp),%d7
	jge .L28
	tst.l 1123449384
	jne .L28
	tst.l 1094562372
	jne .L28
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L28
	mvz.w #3800,%d6
	cmp.l 1094562392.l,%d6
	jcs .L28
	move.l 1094562704,%a0
	tst.l %a0
	jeq .L28
	move.l 52(%a0),%a0
	tst.l %a0
	jeq .L28
	moveq #-9,%d6
	move.l 52(%a0),%d1
	move.l #-260222380,%a0
	move.w #8193,%d1
	move.b %d3,74(%sp)
	move.l %a0,68(%sp)
	move.b %d6,75(%sp,%a2.l)
	move.w %d1,72(%sp)
	pea 68(%sp)
	pea 8(%a2)
	move.l %d0,60(%sp)
	jsr 1073752544
	addq.l #8,%sp
	clr.l %d1
	move.l 52(%sp),%d0
.L29:
	lea 75(%sp,%d1.l),%a0
	move.b (%a0),(%a4,%d1.l)
	addq.l #1,%d1
	cmp.l %d1,%a2
	jne .L29
	move.w sfx_st+92,%d1
	addq.l #1,%d7
	and.l %d1,%d0
	move.w %d0,sfx_st+92
	move.l %d2,%d0
	swap %d0
	clr.w %d0
	or.l %d2,%d0
	not.l %d0
	and.l %d0,hook_gate+8
	jra .L12
.L38:
	clr.l %d3
	jra .L30
.L32:
	move.l #-32769,%d6
	and.l %d6,hook_gate+8
	jra .L1
	.size	sfx_block, .-sfx_block
	.align	2
	.globl	sfx_lock_merge
	.type	sfx_lock_merge, @function
sfx_lock_merge:
	lea (-20,%sp),%sp
	movem.l #1084,(%sp)
	move.l 24(%sp),%a0
	clr.l %d3
	move.l 28(%sp),%a1
	add.l #68172,%a1
	mvz.b (%a0),%d0
	move.l %d0,%a0
	mov3q.l #3,%d0
	lea (-42,%a0),%a0
	move.l %a0,%d2
	and.l %d0,%d2
	move.l %d2,%d4
	add.l %d4,%d4
.L60:
	move.l 24(%sp),%a2
	move.b 2(%a2,%d3.l),%d1
	jmi .L56
	lea -8(%a1,%d4.l),%a2
	move.w (%a2),%d0
	mvz.w %d0,%d5
	cmp.l #65535,%d5
	jne .L57
	clr.w %d0
	addq.l #1,(%a1)
.L57:
	ext.w %d1
	mov3q.l #3,%d5
	cmp.l %a0,%d5
	jlt .L58
	mvz.b %d0,%d0
	lsl.l #8,%d1
.L63:
	or.l %d1,%d0
	move.w %d0,(%a2)
.L56:
	addq.l #1,%d3
	lea (88,%a1),%a1
	moveq #64,%d0
	cmp.l %d3,%d0
	jne .L60
	mov3q.l #3,%d5
	cmp.l %a0,%d5
	jge .L55
	moveq #1,%d0
	move.l 28(%sp),%a0
	add.l #73758,%d2
	move.b %d0,(%a0,%d2.l)
.L55:
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	rts
.L58:
	and.l #-256,%d0
	add.l %d1,%d1
	jra .L63
	.size	sfx_lock_merge, .-sfx_lock_merge
	.align	2
	.globl	sfx_rebuild_c
	.type	sfx_rebuild_c, @function
sfx_rebuild_c:
	move.l %a2,-(%sp)
	moveq #66,%d1
	move.l %d2,-(%sp)
	move.l 20(%sp),%d0
	moveq #12,%d2
	muls.l %d1,%d0
	move.l 12(%sp),%a0
	move.l 28(%sp),%a1
	add.l %d0,%a0
	move.l 24(%sp),%d0
	asr.l #2,%d0
	move.l %d0,%d1
	addq.l #4,%d1
	move.b %d1,(%a0)
	move.b %d2,1(%a0)
	tst.l %a1
	jeq .L65
	addq.l #8,%d0
	move.b %d0,66(%a0)
	move.b %d2,67(%a0)
.L65:
	lea (68,%a0),%a0
	clr.l %d1
.L69:
	move.l 16(%sp),%a2
	mvs.w (%a2,%d1.l),%d0
	tst.l %d0
	jlt .L70
	move.l %d0,%d2
	asr.l #8,%d2
.L66:
	move.b %d2,-66(%a0)
	tst.l %a1
	jeq .L67
	tst.l %d0
	jlt .L71
	asr.l #1,%d0
	moveq #127,%d2
	and.l %d2,%d0
.L68:
	move.b %d0,(%a0)
.L67:
	add.l #88,%d1
	addq.l #1,%a0
	cmp.l #5632,%d1
	jne .L69
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L70:
	st %d2
	jra .L66
.L71:
	st %d0
	jra .L68
	.size	sfx_rebuild_c, .-sfx_rebuild_c
	.text
	.type	fxw, @object
	.size	fxw, 6
fxw:
	.base64	"AB0mJygp"
	.globl	sfx_st
	.text
	.align	2
	.type	sfx_st, @object
	.size	sfx_st, 96
sfx_st:
	.zero	2
	.zero	34
	.long	0
	.long	0
	.long	0
	.byte	1
	.byte	0
	.byte	0
	.byte	0
	.byte	0
	.zero	1
	.word	0
	.zero	24
	.long	0
	.long	0
	.long	0
	.word	0
	.word	0
	.ident	"GCC: (GNU) 16.2.0"
