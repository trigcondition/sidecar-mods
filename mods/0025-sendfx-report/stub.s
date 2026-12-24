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
	.globl	sfx_hook, sfx_copy_det, sfx_lock_det, sfx_knob_det, sfx_play_det
	.balign	16
sfx_hook:
	move.l	%d0,-(%sp)
	move.l	voice_owner_track+4,%d0
	cmp.l	vo,%d0
	bne.w	6f
5:	subq.l	#1,hook_gate+12
	ble.w	1f
	move.l	0x800067b8,%d0
	cmp.b	hook_gate+5,%d0
	bne.w	1f
	tst.l	hook_gate+8
	bne.w	1f
	move.l	sp_wt,%d0
	beq.w	9f
	move.l	%a0,-(%sp)
	movea.l	%d0,%a0
	move.b	(%a0),%d0
	cmp.b	sp_wt+4,%d0
	bne.w	8f
	movea.l	(%sp)+,%a0
9:	move.l	(%sp)+,%d0
	addq.l	#4,%sp
	clr.l	%d1
	lea	0x8000e508,%a1
	jmp	0x401213aa
8:	movea.l	(%sp)+,%a0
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
6:	move.l	audio_block_count,%d1
	move.l	%d1,%d0
	sub.l	vo+8,%d0
	move.l	%d1,vo+8
	subq.l	#1,%d0
	beq.s	7f
	move.l	%d1,vo+4
	bra.w	5b
7:	sub.l	vo+4,%d1
	subq.l	#2,%d1
	blt.w	5b
	tst.l	voice_start_mask
	bne.w	5b
	move.l	%a0,-(%sp)
	jsr	vo_send
	movea.l	(%sp)+,%a0
	bra.w	5b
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
sfx_play_det:
	moveq	#1,%d1
	lsl.l	%d2,%d1
	and.l	#0x1fff,%d1
	or.l	%d1,hook_gate+8
	or.l	%d1,sfx_cp
	lea	0x800067a4,%a3
	jmp	0x40120474

#NO_APP
	.align	2
	.type	sp_on, @function
sp_on:
	move.b sp_cur,%d1
	lea (-20,%sp),%sp
	movem.l #3100,(%sp)
	mov3q.l #1,%d2
	mvz.w #226,%d4
	move.l 32(%sp),%d0
	lea sp_tabs,%a1
	and.l %d1,%d2
	move.l %d2,%d1
	muls.l %d4,%d1
	cmp.l (%a1,%d1.l),%d0
	jne .L1
	moveq #127,%d3
	cmp.l %d0,%d3
	jcs .L1
	add.l %d1,%a1
	mvz.w 6(%a1),%d1
	move.l 24(%sp),%d4
	btst %d4,%d1
	jeq .L1
	mvz.w #2531,%d1
	mvz.w #226,%d4
	addq.l #4,%a1
	muls.l %d1,%d0
	muls.l %d4,%d2
	move.l %d0,%a0
	add.l #1092969057,%a0
	mvs.b (%a0),%d3
	move.l %d2,%a0
	clr.l %d2
	add.l #sp_tabs+34,%a0
.L3:
	mvz.w (%a1),%d0
	cmp.l %d2,%d0
	jgt .L8
.L1:
	movem.l (%sp),#3100
	lea (20,%sp),%sp
	rts
.L8:
	mvz.b (%a0),%d0
	cmp.l 24(%sp),%d0
	jne .L4
	mvz.b 2(%a0),%d0
	cmp.l %d3,%d0
	jne .L4
	move.b 1(%a0),%d1
	moveq #12,%d4
	mvz.b %d1,%d0
	cmp.l 24(%sp),%d4
	jne .L6
	mov3q.l #3,%d4
	cmp.l %d0,%d4
	jcs .L7
	addq.l #2,%d1
	mvs.b %d1,%d0
	add.l %d0,%d0
.L6:
	move.l 28(%sp),%a2
	lea (3,%a0),%a3
	move.b (%a3),(%a2,%d0.l)
.L4:
	addq.l #1,%d2
	addq.l #4,%a0
	jra .L3
.L7:
	add.l %d0,%d0
	subq.l #3,%d0
	jra .L6
	.size	sp_on, .-sp_on
	.align	2
	.type	kx_msg, @function
kx_msg:
	link.w %fp,#-12
	move.l #-260222380,%d0
	move.l %d0,-12(%fp)
	move.w #11521,%d0
	lea prf_num,%a0
	move.w %d0,-8(%fp)
	moveq #27,%d0
	move.b %d0,-6(%fp)
	moveq #127,%d0
	and.l 8(%fp),%d0
	add.l %d0,%a0
	move.b (%a0),-4(%fp)
	move.b %d0,-5(%fp)
	tst.l -2147422860
	sne %d0
	pea -12(%fp)
	pea 11.w
	neg.l %d0
	add.l %d0,%d0
	or.l 12(%fp),%d0
	move.b %d0,-3(%fp)
	moveq #-9,%d0
	move.b %d0,-2(%fp)
	jsr 1073752544
	addq.l #8,%sp
	unlk %fp
	rts
	.size	kx_msg, .-kx_msg
	.align	2
	.type	can_send, @function
can_send:
	tst.l 1123449384
	jeq .L14
.L16:
	clr.l %d0
.L13:
	rts
.L14:
	tst.l 1094562372
	jne .L16
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L16
	mvz.w #3800,%d0
	cmp.l 1094562392.l,%d0
	jcs .L16
	move.l 1094562704,%a0
	tst.l %a0
	jeq .L16
	move.l 52(%a0),%a0
	tst.l %a0
	jeq .L16
	move.l 52(%a0),%d0
	mov3q.l #1,%d0
	jra .L13
	.size	can_send, .-can_send
	.align	2
	.globl	sfx_sp_build
	.type	sfx_sp_build, @function
sfx_sp_build:
	lea (-72,%sp),%sp
	moveq #127,%d0
	movem.l #31996,(%sp)
	move.l -2147457096,%d5
	cmp.l %d5,%d0
	jcs .L43
	mvz.w #2531,%d0
	muls.l %d5,%d0
	move.l %d0,%a1
	add.l #1092966627,%a1
.L24:
	move.b sp_cur,%d1
	move.b sp_cur,%d0
	tst.b sp_busy.l
	jne .L23
	mov3q.l #1,%d2
	and.l %d1,%d2
	not.l %d0
	mov3q.l #1,%d6
	and.l %d6,%d0
	moveq #1,%d1
	move.l %d2,64(%sp)
	move.l %d2,60(%sp)
	move.w %d0,%d2
	move.b %d1,sp_busy
	clr.l %d1
	mulu.w #226,%d2
	move.l %d2,%a3
	add.l #sp_tabs+8,%a3
	move.l %d2,56(%sp)
	move.l %a3,%a0
.L26:
	clr.w (%a0)+
	addq.l #1,%d1
	moveq #13,%d4
	cmp.l %d1,%d4
	jne .L26
	tst.l %a1
	jeq .L44
	mvz.w #226,%d6
	clr.w %d7
	clr.w %d3
	moveq #113,%d1
	sub.l %a2,%a2
	muls.l %d0,%d6
	muls.l %d0,%d1
	lea (2190,%a1),%a0
	lea sp_tabs,%a4
	move.l %d6,48(%sp)
	move.l %d1,68(%sp)
.L34:
	move.b 2(%a0),%d2
	moveq #12,%d4
	mvz.b %d2,%d6
	move.w %d2,%a6
	cmp.l %d6,%d4
	jlt .L29
	mvz.b 4(%a0),%d1
	moveq #11,%d2
	cmp.l %d1,%d2
	jcs .L29
	mvz.b 3(%a0),%d2
	moveq #41,%d4
	cmp.l %d2,%d4
	jge .L29
	moveq #12,%d1
	cmp.l %d6,%d1
	jne .L31
	clr.l %d1
.L33:
	lea sfu_codes,%a5
	mvz.b (%a5,%d1.l),%d4
	cmp.l %d2,%d4
	jeq .L32
	addq.l #1,%d1
	moveq #8,%d4
	cmp.l %d1,%d4
	jne .L33
.L29:
	move.l %d7,%d1
	add.l #512,%d1
	move.w %d1,%d7
	mvz.w %d1,%d1
	addq.l #5,%a0
	cmp.l #24576,%d1
	jne .L34
.L27:
	mvz.w #226,%d2
	move.l 60(%sp),%d4
	clr.l %d1
	lea sp_tabs,%a0
	move.l 64(%sp),%d7
	muls.l %d2,%d4
	muls.l %d2,%d7
	clr.l %d2
	lea 6(%a0,%d4.l),%a4
	move.l (%a0,%d4.l),%d6
	move.l %d6,52(%sp)
.L39:
	mvz.w (%a3),%d4
	cmp.l 52(%sp),%d5
	jne .L35
	move.l %a3,%a5
	sub.l 56(%sp),%a5
	mvz.w (%a5,%d7.l),%d6
	cmp.l %d4,%d6
	jne .L36
.L38:
	addq.l #1,%d1
	addq.l #2,%a3
	moveq #13,%d4
	cmp.l %d1,%d4
	jne .L39
	mvz.w #226,%d6
	muls.l %d6,%d0
	move.l %d5,(%a0,%d0.l)
	add.l %d0,%a0
	move.w %a2,4(%a0)
	move.w %d3,6(%a0)
	tst.l %d2
	jeq .L40
#APP
| 242 "sfx.c" 1
	or.l %d2,hook_gate+8
| 0 "" 2
#NO_APP
.L40:
	move.b sp_cur,%d0
	mov3q.l #1,%d1
	not.l %d0
	and.l %d1,%d0
	move.b %d0,sp_cur
	tst.w %d3
	jeq .L46
	tst.l %a1
	jeq .L41
	lea (2430,%a1),%a1
.L41:
	clr.b %d2
	move.l %a1,sp_wt
	move.b %d2,sp_busy
.L23:
	movem.l (%sp),#31996
	lea (72,%sp),%sp
	rts
.L43:
	sub.l %a1,%a1
	jra .L24
.L31:
	mvz.b sfu_codes+8,%d1
	cmp.l %d2,%d1
	jeq .L45
	mvz.b sfu_codes+9,%d1
	cmp.l %d2,%d1
	jne .L29
	mov3q.l #1,%d1
.L32:
	moveq #47,%d2
	cmp.l %a2,%d2
	jlt .L29
	move.l 48(%sp),%a5
	move.w %a6,%d2
	move.l 48(%sp),%a6
	lea (%a5,%a2.l*4),%a5
	lea (%a4,%a5.l),%a5
	move.b %d2,34(%a5)
	move.b %d1,35(%a5)
	lea 36(%a6,%a2.l*4),%a5
	lea (4,%a0),%a6
	moveq #127,%d2
	addq.l #1,%a2
	move.b (%a6),(%a4,%a5.l)
	move.l 68(%sp),%a6
	move.b (%a0),%d1
	and.l %d2,%d1
	move.b %d1,1(%a4,%a5.l)
	lea 4(%a6,%d6.l),%a5
	move.b (%a0),%d1
	move.b 1(%a0),%d4
	move.w (%a4,%a5.l*2),%d2
	move.w %d4,%a6
	move.b 3(%a0),%d4
	move.b %d4,52(%sp)
	move.l %d1,%d4
	lsl.l #8,%d4
	move.w %a6,%d1
	move.l %d4,44(%sp)
	mvz.b %d1,%d4
	mvz.b 4(%a0),%d1
	or.l 44(%sp),%d4
	move.l %d4,%a6
	mvz.b 52(%sp),%d4
	lsl.l #4,%d4
	or.l %d1,%d4
	move.l %a6,%d1
	eor.l %d4,%d1
	move.l %d2,%d4
	lsl.l #3,%d4
	mvz.w %d2,%d2
	eor.l %d7,%d1
	move.l %d1,%a6
	moveq #13,%d1
	lsr.l %d1,%d2
	move.l %a6,%d1
	or.l %d2,%d4
	eor.l %d4,%d1
	addq.l #1,%d1
	move.w %d1,(%a4,%a5.l*2)
	mov3q.l #1,%d1
	lsl.l %d6,%d1
	or.l %d1,%d3
	jra .L29
.L45:
	clr.l %d1
	jra .L32
.L44:
	clr.w %d3
	sub.l %a2,%a2
	jra .L27
.L46:
	sub.l %a1,%a1
	jra .L41
.L35:
	tst.l %d4
	jne .L36
	mvz.w (%a4),%d4
	btst %d1,%d4
	jeq .L38
.L36:
	mov3q.l #1,%d4
	lsl.l %d1,%d4
	or.l %d4,%d2
	jra .L38
	.size	sfx_sp_build, .-sfx_sp_build
	.align	2
	.globl	sfx_block
	.type	sfx_block, @function
sfx_block:
	link.w %fp,#-96
	addq.l #1,sfx_st+88
	movem.l #15612,(%sp)
	move.l -2147457096,%d4
	tst.b sfu_lt+254.l
	jeq .L59
	clr.b %d0
	lea sfx_st+112,%a0
	move.b %d0,sfu_lt+254
	clr.l %d0
.L60:
	clr.w %d1
	clr.w (%a0)
	addq.l #1,%d0
	addq.l #4,%a0
	moveq #12,%d2
	move.w %d1,-2(%a0)
	cmp.l %d0,%d2
	jne .L60
	mvz.w #4095,%d3
	or.l %d3,hook_gate+8
.L59:
	tst.l sfx_cp
	jeq .L61
	move.l sfx_cp,%d2
	move.l #-2147424848,%a3
	clr.l sfx_cp
	lea sfx_st+112,%a2
	clr.l %d1
	lea sfu_lt,%a1
.L69:
	btst %d1,%d2
	jeq .L62
	move.l %d1,%a0
	add.l #-2147457116,%a0
	move.b (%a1,%d1.l),%d3
	move.b (%a0),%d0
	moveq #15,%d5
	mvz.b %d3,%d3
	mvz.b %d0,%d0
	not.l %d0
	and.l %d3,%d0
	mvz.b 12(%a1,%d1.l),%d3
	or.l %d3,%d0
	and.l %d5,%d0
	tst.l %d0
	jne .L63
	clr.w %d6
	clr.w (%a2)
	move.w %d6,2(%a2)
.L64:
	move.b (%a3),%d0
	moveq #127,%d3
	moveq #-2,%d5
	and.l %d3,%d0
	move.b %d0,(%a3)
	move.b 1(%a3),%d0
	and.l %d5,%d0
	move.b %d0,1(%a3)
.L62:
	addq.l #1,%d1
	lea (84,%a3),%a3
	addq.l #4,%a2
	moveq #12,%d6
	cmp.l %d1,%d6
	jne .L69
.L61:
	tst.l hook_gate+12
	jgt .L123
	moveq #16,%d0
	move.l %d0,hook_gate+12
	tst.b sfx_st+52.l
	jne .L124
	addq.l #1,sfx_st+84
	mov3q.l #1,%d1
	mov3q.l #1,%d3
.L70:
	cmp.l sfx_st+44.l,%d4
	jeq .L71
	mvz.w #8191,%d2
	move.b %d4,hook_gate+5
	move.w #8191,%d5
	move.l %d4,sfx_st+44
	move.l %d2,sfx_st+40
	mov3q.l #1,sfx_st+168
	or.l %d2,hook_gate+8
	move.w %d5,sfx_st+94
.L71:
	move.l sp_wt,%a0
	tst.l %a0
	jeq .L72
	mvz.b (%a0),%d2
	mvz.b sp_wt+4,%d0
	cmp.l %d2,%d0
	jne .L73
.L72:
	clr.l %d6
.L74:
	mov3q.l #1,%d5
	cmp.l 1094562388.l,%d5
	jne .L75
	tst.l rui_quiet
	jeq .L76
.L75:
	clr.b %d6
	clr.w %d0
	clr.l hook_gate+8
	move.b %d6,sfx_st+51
	move.w %d0,sfx_st+92
.L58:
	movem.l -96(%fp),#15612
	unlk %fp
	rts
.L63:
	move.l %d1,%d6
	mov3q.l #-1,%a0
	lsl.l #2,%d6
	clr.l %d3
.L66:
	btst %d3,%d0
	jeq .L65
	mov3q.l #-1,%d5
	cmp.l %a0,%d5
	jeq .L122
	move.l %d3,%a5
	lea 13(%a5,%d6.l),%a4
	move.w (%a1,%a4.l*2),%d5
	lea 13(%a0,%d6.l),%a4
	move.w (%a1,%a4.l*2),%d7
	sub.l %d7,%d5
	tst.w %d5
	jgt .L122
.L65:
	addq.l #1,%d3
	mov3q.l #4,%d5
	cmp.l %d3,%d5
	jne .L66
	move.l %d1,%d5
	not.l %d0
	lsl.l #2,%d5
	clr.b %d6
	add.l %d5,%a0
	mvz.b 122(%a1,%a0.l*2),%d3
	move.w %d3,(%a2)
	mvz.b 123(%a1,%a0.l*2),%d3
	lea (%a1,%d1.l),%a0
	move.w %d3,2(%a2)
	move.b (%a1,%d1.l),%d3
	and.l %d3,%d0
	move.b %d0,(%a1,%d1.l)
	move.b %d6,12(%a1,%d1.l)
	tst.b 218(%a0)
	jeq .L64
	move.b (%a1,%d1.l),%d3
	lea (%a1,%d1.l*2),%a4
	moveq #15,%d0
	move.l %d1,%d7
	add.l #115,%d7
	and.l %d0,%d3
	clr.l %d0
.L68:
	btst %d0,%d3
	jeq .L67
	lea (%a1,%d7.l*2),%a5
	move.l %d5,%d6
	add.l %d0,%d6
	move.b (%a5),122(%a1,%d6.l*2)
	lea (231,%a4),%a5
	move.b (%a5),123(%a1,%d6.l*2)
.L67:
	addq.l #1,%d0
	mov3q.l #4,%d6
	cmp.l %d0,%d6
	jne .L68
	clr.b %d0
	move.b %d0,218(%a0)
	jra .L64
.L122:
	move.l %d3,%a0
	jra .L65
.L123:
	clr.l %d1
.L188:
	clr.l %d3
	jra .L70
.L124:
	mov3q.l #1,%d1
	jra .L188
.L73:
	move.b (%a0),sp_wt+4
	move.b sp_cur,%d0
	mov3q.l #1,%d6
	mvz.w #226,%d2
	addq.l #1,sfx_st+160
	and.l %d6,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #sp_tabs+6,%a0
	mvz.w (%a0),%d6
	jra .L74
.L76:
	tst.b sfx_st+51.l
	jne .L78
	moveq #1,%d2
	addq.l #1,prf_kx+16
	move.l #536813567,%d5
	or.l %d5,hook_gate+8
	mov3q.l #1,sfx_st+168
	move.b %d2,sfx_st+51
.L78:
	lea prf_kx,%a0
	move.l (%a0),%a5
	cmp.l sfx_st+164.l,%a5
	jeq .L79
	move.l (%a0),sfx_st+164
	mov3q.l #1,sfx_st+168
.L79:
	tst.l %d1
	jeq .L80
	mvz.w #4096,%d7
	lea sfx_st+96,%a2
	clr.l %d5
	clr.l %d2
	lea sfu_codes,%a3
	lea core_lock_value_code,%a4
.L82:
	mvz.b (%a3,%d2.l),%d0
	move.l %d0,-(%sp)
	pea 12.w
	jsr (%a4)
	mvs.w (%a2)+,%d1
	addq.l #8,%sp
	cmp.l %d0,%d1
	jeq .L81
	move.w %d0,-2(%a2)
	move.l %d7,%d5
.L81:
	addq.l #1,%d2
	moveq #8,%d0
	cmp.l %d2,%d0
	jne .L82
	or.l %d5,hook_gate+8
.L80:
	move.l hook_gate+8,%d7
	tst.l %d3
	jne .L125
	move.l %d7,%d0
	clr.w %d0
	swap %d0
	mvz.w sfx_st+92,%d1
	or.l %d7,%d0
	and.l #8191,%d0
	or.l %d1,%d0
	or.l %d6,%d0
	move.l %d0,-36(%fp)
.L83:
	move.l sfx_st+168,%d0
#APP
| 396 "sfx.c" 1
	moveq #P_MAXB,%d2
| 0 "" 2
#NO_APP
	move.l %d2,-32(%fp)
	tst.l %d0
	jeq .L84
	tst.l prf
	jne .L85
	clr.l sfx_st+168
.L84:
	clr.l %d5
.L86:
	mvz.w #2531,%d0
	move.l %d7,%d3
	moveq #13,%d1
	move.l %d6,-44(%fp)
	clr.w %d3
	swap %d3
	muls.l %d4,%d0
	mvz.b sfx_st+50,%d2
	move.l %d1,-40(%fp)
	lea sfx_st,%a3
	add.l #42,%d0
	move.l %d0,-28(%fp)
	move.l %d3,-24(%fp)
.L115:
	mov3q.l #1,%d3
	lsl.l %d2,%d3
	move.l -36(%fp),%d0
	and.l %d3,%d0
	tst.l %d0
	jeq .L88
	move.l %d3,%d1
	not.l %d1
	and.l %d1,-44(%fp)
	move.l %d1,-48(%fp)
	moveq #11,%d0
	cmp.l %d2,%d0
	jlt .L126
	mov3q.l #2,%a2
.L89:
	move.l sfx_st+40,%d1
	btst %d2,%d1
	jeq .L90
	move.l %d2,%d0
	lsl.l #2,%d0
	move.l %d0,%a0
	add.l #-2147419048,%a0
	cmp.l (%a0),%d4
	jne .L91
	and.l -48(%fp),%d1
	move.l %d1,sfx_st+40
.L90:
	moveq #84,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	add.l #trig_sound_array,%a0
	move.l %a0,-52(%fp)
	moveq #11,%d0
	cmp.l %d2,%d0
	jlt .L120
	move.l %d2,-(%sp)
	jsr core_track_sound
	addq.l #4,%sp
	sub.l %a2,%a2
	move.l %d0,%a0
	tst.l %d0
	jne .L95
.L93:
	mvz.w #152,%d0
	move.l -28(%fp),%a0
	muls.l %d2,%d0
	add.l %d0,%a0
	add.l #1092966627,%a0
.L95:
	mvz.b 109(%a0),%d0
	move.b 109(%a0),%d1
	lsr.l #1,%d0
	move.b %d0,-13(%fp)
	move.l %d1,%d0
	moveq #64,%d1
	lsl.l #6,%d0
	and.l %d1,%d0
	move.l %d0,%a1
	move.l %a1,%d1
	mvz.b 110(%a0),%d0
	lsr.l #2,%d0
	or.l %d0,%d1
	move.b %d1,-12(%fp)
	tst.l %a2
	jne .L96
	move.l -52(%fp),%a0
	tst.b (%a0)
	jlt .L97
	lea sfx_st,%a0
	move.w 112(%a0,%d2.l*4),%d0
	jeq .L97
	subq.l #1,%d0
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-13(%fp)
.L97:
	move.l -52(%fp),%a0
	move.b 1(%a0),%d0
	btst #0,%d0
	jne .L96
	lea sfx_st,%a0
	move.w 114(%a0,%d2.l*4),%d0
	jeq .L96
	subq.l #1,%d0
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-12(%fp)
.L96:
	move.l %d4,-(%sp)
	pea -13(%fp)
	move.l %d2,-(%sp)
	jsr sp_on
	lea (12,%sp),%sp
	mov3q.l #2,%a2
.L98:
	move.l %d2,%d0
	sub.l %a1,%a1
	add.l %d0,%d0
	move.l -24(%fp),%d1
	lsr.l %d2,%d1
	move.l %d0,%a4
	mov3q.l #1,%d0
	and.l %d1,%d0
	add.l #sfx_st,%a4
	move.l %d0,-52(%fp)
.L103:
	move.b (%a4,%a1.l),%d1
	move.b -13(%a1,%fp.l),%d0
	addq.l #1,%a1
	move.w %d1,%a5
	move.w %d0,%a0
	move.l %a5,%d1
	move.l %a0,%d0
	eor.l %d0,%d1
	tst.b %d1
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
	or.l %d0,-52(%fp)
	cmp.l %a1,%a2
	jne .L103
	move.w sfx_st+92,%d0
	tst.l -52(%fp)
	jne .L104
	move.l %d7,%d1
	and.l %d3,%d1
	tst.l %d1
	jeq .L105
	move.l -48(%fp),%d1
	or.l %d3,%d0
	and.l %d1,hook_gate+8
	move.w sfx_st+94,%d1
	move.w %d0,sfx_st+92
	move.l %d3,%d0
	and.l %d1,%d0
	tst.w %d0
	jne .L130
	move.l %d3,%d0
	and.l sfx_st+40,%d0
	tst.l %d0
	jne .L131
.L130:
	moveq #4,%d0
.L106:
	not.l %d3
	and.l %d1,%d3
	move.w %d0,54(%a3,%d2.l*2)
	move.w %d3,sfx_st+94
.L88:
	moveq #12,%d3
	cmp.l %d2,%d3
	jeq .L132
	addq.l #1,%d2
.L114:
	subq.l #1,-40(%fp)
	tst.l -40(%fp)
	jne .L115
	jra .L112
.L125:
	mvz.w #8191,%d1
	move.l %d1,-36(%fp)
	jra .L83
.L85:
	subq.l #1,%d0
	tst.l %d0
	jne .L84
	jsr can_send
	move.l %d0,%d5
	tst.l %d0
	jne .L87
	or.l hook_gate+8,%d6
	bset #15,%d6
	move.l %d6,hook_gate+8
	jra .L58
.L87:
	clr.l -(%sp)
	move.l %d4,-(%sp)
	jsr kx_msg
	mov3q.l #2,sfx_st+168
	addq.l #8,%sp
	jra .L86
.L126:
	move.w #12,%a2
	jra .L89
.L91:
	mvz.w #152,%d1
	moveq #11,%d0
	muls.l %d2,%d1
	cmp.l %d2,%d0
	jlt .L127
	moveq #20,%d0
.L92:
	add.l -28(%fp),%d1
	add.l %d1,%d0
	move.l %d0,%a0
	add.l #1092966627,%a0
	move.l %a0,-52(%fp)
	moveq #11,%d0
	cmp.l %d2,%d0
	jge .L128
.L120:
	lea (-13,%fp),%a0
	clr.l -56(%fp)
	lea fxw,%a4
.L94:
	move.l -56(%fp),%d1
	asr.l #1,%d1
	move.l -52(%fp),%a5
	addq.l #2,%a0
	addq.l #2,-56(%fp)
	mvz.b (%a4,%d1.l),%d1
	lea (%a5,%d1.l*2),%a1
	move.b (%a1),%d0
	move.w %d0,%a5
	moveq #127,%d0
	move.l %a5,%d1
	and.l %d0,%d1
	move.b %d1,-2(%a0)
	mvz.b 1(%a1),%d1
	lsr.l #1,%d1
	move.b %d1,-1(%a0)
	cmp.l -56(%fp),%a2
	jgt .L94
	moveq #12,%d1
	cmp.l %d2,%d1
	jne .L99
	move.l sfx_st+40,%d0
	and.l #4096,%d0
	tst.l %d0
	jne .L99
	move.l -52(%fp),%a5
	sub.l %a4,%a4
	lea (-9,%fp),%a0
	move.l %a0,-52(%fp)
	lea (76,%a5),%a5
.L102:
	tst.b (%a5)
	jlt .L100
	lea sfu_codes,%a0
	mvz.b (%a0,%a4.l),%d0
	move.l %d0,-(%sp)
	pea 12.w
	jsr core_lock_value_code
	addq.l #8,%sp
	tst.l %d0
	jlt .L100
	moveq #127,%d1
	and.l %d1,%d0
	move.l -52(%fp),%a0
	move.b %d0,(%a0)
.L100:
	move.b 1(%a5),%d0
	btst #0,%d0
	jne .L101
	lea sfu_codes,%a0
	mvz.b 4(%a0,%a4.l),%d0
	move.l %d0,-(%sp)
	pea 12.w
	jsr core_lock_value_code
	addq.l #8,%sp
	tst.l %d0
	jlt .L101
	moveq #127,%d1
	and.l %d1,%d0
	move.l -52(%fp),%a0
	move.b %d0,1(%a0)
.L101:
	addq.l #1,%a4
	addq.l #2,%a5
	addq.l #2,-52(%fp)
	mov3q.l #4,%d0
	cmp.l %a4,%d0
	jne .L102
.L99:
	move.l %d4,-(%sp)
	pea -13(%fp)
	pea 12.w
	jsr sp_on
	lea (12,%sp),%sp
	jra .L98
.L127:
	clr.l %d0
	jra .L92
.L128:
	mov3q.l #1,%a2
	jra .L93
.L131:
	move.w #3000,%d0
	jra .L106
.L105:
	move.l %d3,%d1
	and.l %d0,%d1
	tst.w %d1
	jeq .L88
	move.l %d2,%a0
	lea (27,%a0),%a0
	move.w (%a3,%a0.l*2),%d1
	subq.l #1,%d1
	move.w %d1,(%a3,%a0.l*2)
	jne .L88
	not.l %d3
	and.l %d0,%d3
	move.w %d3,sfx_st+92
	jra .L88
.L104:
	mvz.w %d0,%d0
	or.l -24(%fp),%d0
	or.l %d7,%d0
	or.l %d6,%d0
	and.l %d3,%d0
	tst.l %d0
	jne .L109
	mvz.b hook_gate+6,%d0
	addq.l #1,sfx_st+80
	cmp.l #255,%d0
	jeq .L109
	move.b hook_gate+6,%d0
	addq.l #1,%d0
	move.b %d0,hook_gate+6
.L109:
	move.l %d3,%d0
	not.l %d0
	move.l %d0,%a5
	move.l %a5,%d1
	move.w sfx_st+94,%d0
	or.l %d3,hook_gate+8
	and.l %d1,%d0
	move.w %d0,sfx_st+94
	cmp.l -32(%fp),%d5
	jge .L110
	jsr can_send
	tst.l %d0
	jne .L111
.L110:
	move.l -44(%fp),%d3
	or.l %d3,hook_gate+8
.L112:
	move.b %d2,sfx_st+50
	tst.l sfx_st+168
	jeq .L116
	tst.l prf_kx+4
	jne .L116
	tst.w sfx_st+94.l
	jne .L116
	move.l hook_gate+8,%d0
	and.l #536813567,%d0
	tst.l %d0
	jne .L116
	cmp.l -32(%fp),%d5
	jge .L116
	jsr can_send
	tst.l %d0
	jeq .L116
	mov3q.l #1,-(%sp)
	move.l %d4,-(%sp)
	jsr kx_msg
	clr.l sfx_st+168
	addq.l #8,%sp
	lea audio_block_count,%a0
	move.l (%a0),prf_kx+8
	addq.l #1,prf_kx+12
.L116:
	tst.w sfx_st+92.l
	jne .L117
	tst.l sfx_st+168
	jeq .L118
.L117:
	mvz.w #32768,%d0
	or.l %d0,hook_gate+8
	jra .L58
.L111:
	moveq #-9,%d1
	move.w #8193,%d0
	move.b %d2,-14(%fp)
	move.l #-260222380,%a0
	move.l %a0,-20(%fp)
	move.b %d1,-13(%fp,%a2.l)
	move.w %d0,-16(%fp)
	pea -20(%fp)
	pea 8(%a2)
	jsr 1073752544
	addq.l #8,%sp
	clr.l %d0
.L113:
	lea -13(%fp,%d0.l),%a0
	move.b (%a0),(%a4,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%a2
	jne .L113
	move.w sfx_st+92,%d0
	move.l %a5,%d1
	addq.l #1,%d5
	and.l %d1,%d0
	move.w %d0,sfx_st+92
	move.l %d3,%d0
	swap %d0
	clr.w %d0
	or.l %d3,%d0
	not.l %d0
	and.l %d0,hook_gate+8
	jra .L88
.L132:
	clr.l %d2
	jra .L114
.L118:
	move.l #-32769,%d1
	and.l %d1,hook_gate+8
	jra .L58
	.size	sfx_block, .-sfx_block
	.align	2
	.globl	vo_send
	.type	vo_send, @function
vo_send:
	link.w %fp,#-16
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l voice_owner_track+4,%d2
	move.l audio_block_count,%d0
	move.l %d0,-16(%fp)
	move.l vo+4,%d0
	tst.l vo+16
	jeq .L190
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L191
	tst.l rui_quiet
	jeq .L192
.L191:
	mov3q.l #1,vo+20
.L190:
	mvs.w #-4096,%d0
	move.l %d2,vo
	lea vo+4,%a0
	move.l (%a0),vo+12
	add.l %d0,vo+8
.L189:
	move.l -24(%fp),%d2
	move.l -20(%fp),%d3
	unlk %fp
	rts
.L192:
	move.l -16(%fp),%d3
	sub.l %d0,%d3
	move.l %d3,-16(%fp)
	mov3q.l #4,%d0
	cmp.l %d3,%d0
	jcs .L193
	move.l voice_start_mask-4,%d1
	move.l hook_gate+8,%d0
	and.l #536813567,%d0
	or.l %d1,%d0
	jne .L189
.L193:
	jsr can_send
	tst.l %d0
	jne .L195
	addq.l #1,vo+28
	mov3q.l #7,%d1
	cmp.l -16(%fp),%d1
	jcc .L189
	mov3q.l #1,vo+20
	addq.l #1,vo+32
	jra .L190
.L195:
	moveq #26,%d0
	moveq #15,%d1
	move.l #-260222380,%d3
	move.l %d3,-12(%fp)
	mov3q.l #2,%d3
	move.w #11521,%a0
	pea -12(%fp)
	pea 11.w
	move.b %d0,-6(%fp)
	move.l %d2,%d0
	lsr.l %d1,%d0
	move.l %d2,%d1
	move.w %a0,-8(%fp)
	and.l %d3,%d0
	moveq #22,%d3
	lsr.l %d3,%d1
	mov3q.l #4,%d3
	and.l %d3,%d1
	moveq #8,%d3
	or.l %d1,%d0
	mov3q.l #1,%d1
	and.l %d2,%d1
	or.l %d1,%d0
	move.l %d2,%d1
	lsr.l #5,%d1
	and.l %d3,%d1
	moveq #-9,%d3
	or.l %d1,%d0
	moveq #127,%d1
	move.b %d3,-2(%fp)
	move.b %d0,-5(%fp)
	move.l vo+4,%d0
	lsr.l #7,%d0
	and.l %d1,%d0
	move.b %d0,-4(%fp)
	moveq #127,%d0
	and.l vo+4,%d0
	move.b %d0,-3(%fp)
	jsr 1073752544
	addq.l #1,vo+24
	addq.l #8,%sp
	jra .L190
	.size	vo_send, .-vo_send
	.globl	vo
	.section	.bss
	.align	16
	.type	vo, @object
	.size	vo, 36
vo:
	.zero	36
	.local	sp_busy
	.comm	sp_busy,1,1
	.globl	sp_wt
	.align	4
	.type	sp_wt, @object
	.size	sp_wt, 8
sp_wt:
	.zero	8
	.globl	sp_cur
	.type	sp_cur, @object
	.size	sp_cur, 1
sp_cur:
	.zero	1
	.globl	sp_tabs
	.align	2
	.type	sp_tabs, @object
	.size	sp_tabs, 452
sp_tabs:
	.zero	452
	.globl	sfx_cp
	.align	2
	.type	sfx_cp, @object
	.size	sfx_cp, 4
sfx_cp:
	.zero	4
	.text
	.type	fxw, @object
	.size	fxw, 6
fxw:
	.base64	"AB0mJygp"
	.globl	sfx_st
	.text
	.align	2
	.type	sfx_st, @object
	.size	sfx_st, 172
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
	.word	0
	.zero	14
	.zero	60
	.ident	"GCC: (GNU) 16.2.0"
