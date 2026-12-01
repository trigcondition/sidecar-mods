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
sfx_copy_det:
	move.l	8(%sp),%d0
	moveq	#1,%d1
	lsl.l	%d0,%d1
	or.l	%d1,hook_gate+8
	lea	-16(%sp),%sp
	moveq	#12,%d0
	jmp	0x4011da68
sfx_lock_det:
	move.w	(%a0),%d6
	move.w	4(%a0),%d4
	moveq	#1,%d7
	lsl.l	%d6,%d7
	or.l	%d7,hook_gate+8
	jmp	0x4012096e
sfx_knob_det:
	move.l	8(%sp),%d0
	moveq	#1,%d1
	lsl.l	%d0,%d1
	or.l	%d1,hook_gate+8
	move.l	8(%sp),%d0
	moveq	#42,%d1
	jmp	0x4011f400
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
	clr.l %d1
.L4:
	cmp.l sfx_st+44.l,%d4
	jeq .L5
	move.b %d4,hook_gate+5
	mvz.w #8191,%d2
	move.l %d4,sfx_st+44
	lea sfx_st+54,%a0
	clr.l %d0
	move.l %d2,sfx_st+40
	or.l %d2,hook_gate+8
.L6:
	move.w #2,(%a0)+
	addq.l #1,%d0
	moveq #13,%d7
	cmp.l %d0,%d7
	jne .L6
.L5:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jeq .L7
	clr.b %d1
	clr.l hook_gate+8
	move.b %d1,sfx_st+51
.L1:
	movem.l (%sp),#31996
	lea (88,%sp),%sp
	rts
.L3:
	addq.l #1,sfx_st+84
	mov3q.l #1,%d1
	jra .L4
.L7:
	tst.b sfx_st+51.l
	jne .L9
	moveq #1,%d2
	move.l #536813567,%d7
	or.l %d7,hook_gate+8
	move.b %d2,sfx_st+51
.L9:
	move.l hook_gate+8,%d5
	tst.l %d1
	jne .L32
	move.l %d5,%d0
	clr.w %d0
	swap %d0
	or.l %d5,%d0
	and.l #8191,%d0
.L57:
	move.l %d0,52(%sp)
	moveq #13,%d6
	move.l %d5,%d0
	sub.l %a4,%a4
	clr.w %d0
	swap %d0
	mvz.w #2531,%d7
#APP
| 146 "sfx.c" 1
	moveq #P_MAXB,%d1
| 0 "" 2
#NO_APP
	mvz.b sfx_st+50,%d2
	move.l %d1,56(%sp)
	muls.l %d4,%d7
	lea fxw,%a6
	lea sfx_st,%a3
	move.l %d0,44(%sp)
	or.l %d5,%d0
	move.l %d7,60(%sp)
	move.l %d0,64(%sp)
.L31:
	mov3q.l #1,%d3
	lsl.l %d2,%d3
	move.l 52(%sp),%d0
	and.l %d3,%d0
	tst.l %d0
	jeq .L23
	moveq #84,%d0
	moveq #11,%d1
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #trig_sound_array,%a0
	cmp.l %d2,%d1
	jlt .L33
	mov3q.l #2,%a2
.L12:
	move.l sfx_st+40,%d0
	btst %d2,%d0
	jeq .L14
	move.l %d2,%d1
	lsl.l #2,%d1
	move.l %d1,%a1
	add.l #-2147419048,%a1
	cmp.l (%a1),%d4
	jne .L15
	move.l %d3,%d1
	not.l %d1
	and.l %d0,%d1
	move.l %d1,sfx_st+40
.L14:
	lea (75,%sp),%a1
	clr.l %d0
.L18:
	move.l %d0,%d1
	asr.l #1,%d1
	moveq #127,%d7
	addq.l #2,%d0
	addq.l #2,%a1
	mvz.b (%a6,%d1.l),%d1
	lea (%a0,%d1.l*2),%a5
	move.b (%a5),%d1
	and.l %d7,%d1
	move.b %d1,-2(%a1)
	move.l %d1,48(%sp)
	mvz.b 1(%a5),%d1
	lsr.l #1,%d1
	move.b %d1,-1(%a1)
	cmp.l %d0,%a2
	jgt .L18
	move.l %d2,%d0
	sub.l %a0,%a0
	add.l %d0,%d0
	move.l 44(%sp),%d1
	lsr.l %d2,%d1
	move.l %d0,%a5
	mov3q.l #1,%d0
	and.l %d0,%d1
	add.l #sfx_st,%a5
.L19:
	move.b 75(%a0,%sp.l),%d0
	move.b (%a5,%a0.l),%d7
	addq.l #1,%a0
	move.w %d0,%a1
	move.l %a1,%d0
	eor.l %d0,%d7
	tst.b %d7
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,%d1
	cmp.l %a0,%a2
	jne .L19
	tst.l %d1
	jne .L20
	move.l %d5,%d0
	and.l %d3,%d0
	tst.l %d0
	jeq .L23
	lea sfx_st,%a0
	move.l %d2,%d1
	add.l #27,%d1
	move.w (%a0,%d1.l*2),%d0
	jne .L21
	and.l sfx_st+40,%d3
	tst.l %d3
	jeq .L35
	move.w #3000,%d0
.L22:
	move.w %d0,(%a0,%d1.l*2)
.L23:
	moveq #12,%d1
	cmp.l %d2,%d1
	jeq .L36
	addq.l #1,%d2
.L30:
	subq.l #1,%d6
	tst.l %d6
	jne .L31
.L28:
	move.b %d2,sfx_st+50
	jra .L1
.L32:
	mvz.w #8191,%d0
	jra .L57
.L33:
	move.w #12,%a2
	jra .L12
.L15:
	mvz.w #152,%d0
	moveq #11,%d7
	muls.l %d2,%d0
	cmp.l %d2,%d7
	jlt .L34
	move.w #20,%a0
.L17:
	move.l 60(%sp),%a5
	lea 42(%a5,%d0.l),%a1
	add.l %a1,%a0
	add.l #1092966627,%a0
	jra .L14
.L34:
	sub.l %a0,%a0
	jra .L17
.L35:
	moveq #2,%d0
	jra .L22
.L21:
	subq.l #1,%d0
	move.w %d0,(%a0,%d1.l*2)
	jne .L23
	not.l %d3
	and.l %d3,hook_gate+8
	jra .L23
.L20:
	move.l 64(%sp),%d0
	and.l %d3,%d0
	tst.l %d0
	jne .L24
	mvz.b hook_gate+6,%d0
	addq.l #1,sfx_st+80
	cmp.l #255,%d0
	jeq .L25
	move.b hook_gate+6,%d0
	addq.l #1,%d0
	move.b %d0,hook_gate+6
.L25:
	or.l %d3,hook_gate+8
.L24:
	cmp.l 56(%sp),%a4
	jge .L28
	tst.l 1123449384
	jne .L28
	tst.l 1094562372
	jne .L28
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L28
	mvz.w #3800,%d7
	cmp.l 1094562392.l,%d7
	jcs .L28
	move.l 1094562704,%a0
	tst.l %a0
	jeq .L28
	move.l 52(%a0),%a0
	tst.l %a0
	jeq .L28
	move.l 52(%a0),%d0
	move.l #-260222380,%a0
	moveq #-9,%d1
	move.w #8193,%d0
	move.b %d2,74(%sp)
	move.l %a0,68(%sp)
	move.b %d1,75(%sp,%a2.l)
	move.w %d0,72(%sp)
	pea 68(%sp)
	pea 8(%a2)
	jsr 1073752544
	addq.l #8,%sp
	clr.l %d0
.L29:
	lea 75(%sp,%d0.l),%a0
	move.b (%a0),(%a5,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%a2
	jne .L29
	clr.w %d0
	addq.l #1,%a4
	move.w %d0,54(%a3,%d2.l*2)
	move.l %d3,%d0
	swap %d0
	clr.w %d0
	or.l %d3,%d0
	not.l %d0
	and.l %d0,hook_gate+8
	jra .L23
.L36:
	clr.l %d2
	jra .L30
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
.L63:
	move.l 24(%sp),%a2
	move.b 2(%a2,%d3.l),%d1
	jmi .L59
	lea -8(%a1,%d4.l),%a2
	move.w (%a2),%d0
	mvz.w %d0,%d5
	cmp.l #65535,%d5
	jne .L60
	clr.w %d0
	addq.l #1,(%a1)
.L60:
	ext.w %d1
	mov3q.l #3,%d5
	cmp.l %a0,%d5
	jlt .L61
	mvz.b %d0,%d0
	lsl.l #8,%d1
.L66:
	or.l %d1,%d0
	move.w %d0,(%a2)
.L59:
	addq.l #1,%d3
	lea (88,%a1),%a1
	moveq #64,%d0
	cmp.l %d3,%d0
	jne .L63
	mov3q.l #3,%d5
	cmp.l %a0,%d5
	jge .L58
	moveq #1,%d0
	move.l 28(%sp),%a0
	add.l #73758,%d2
	move.b %d0,(%a0,%d2.l)
.L58:
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	rts
.L61:
	and.l #-256,%d0
	add.l %d1,%d1
	jra .L66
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
	jeq .L68
	addq.l #8,%d0
	move.b %d0,66(%a0)
	move.b %d2,67(%a0)
.L68:
	lea (68,%a0),%a0
	clr.l %d1
.L72:
	move.l 16(%sp),%a2
	mvs.w (%a2,%d1.l),%d0
	tst.l %d0
	jlt .L73
	move.l %d0,%d2
	asr.l #8,%d2
.L69:
	move.b %d2,-66(%a0)
	tst.l %a1
	jeq .L70
	tst.l %d0
	jlt .L74
	asr.l #1,%d0
	moveq #127,%d2
	and.l %d2,%d0
.L71:
	move.b %d0,(%a0)
.L70:
	add.l #88,%d1
	addq.l #1,%a0
	cmp.l #5632,%d1
	jne .L72
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L73:
	st %d2
	jra .L69
.L74:
	st %d0
	jra .L71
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
	.size	sfx_st, 92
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
	.ident	"GCC: (GNU) 16.2.0"
