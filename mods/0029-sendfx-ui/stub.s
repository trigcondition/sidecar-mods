| Mod 0029 - Sidecar send FX pages: AMPLITUDE 2 (SEND FX 1/2) and the SEND FX 1/2 pages behind DELAY/REVERB.
| GENERATED from sfu.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os); edit sfu.c.
#NO_APP
	.file	"sfu.c"
	.text
#APP
	.text
	.globl	sfu_dump_det
	.align	2
sfu_dump_det:
	move.l	%d2,-(%sp)
	jsr	sfu_dump_conv
	addq.l	#4,%sp
	move.l	(%sp)+,%d2
	move.l	(%sp)+,%d3
	jmp	0x40009146

	  .text
  .globl sfu_getv, sfu_s_lget0, sfu_s_lset0, sfu_f_lget0, sfu_f_lset0
  .align 2
sfu_getv:
  move.l 20(%sp),%d0
  moveq #-14,%d1
  add.l %d1,%d0
  moveq #13,%d1
  cmp.l %d0,%d1
  bcc.s 1f
  move.l 20(%sp),-(%sp)
  jsr sfu_isext
  addq.l #4,%sp
  tst.l %d0
  bne.s 1f
  movea.l 16(%sp),%a2
  move.l 20(%sp),%d2
  jmp 0x40038472
1:
  lea 12(%sp),%sp
  bra.w sfu_get
  .align 2
sfu_s_lget0:
  lea -16(%sp),%sp
  movem.l %d2-%d4/%a2,(%sp)
  jmp 0x400a9850
  .align 2
sfu_s_lset0:
  lea -20(%sp),%sp
  movem.l %d2-%d5/%a2,(%sp)
  jmp 0x400a98c2
  .align 2
sfu_f_lget0:
  lea -16(%sp),%sp
  movem.l %d2-%d4/%a2,(%sp)
  jmp 0x400a99c2
  .align 2
sfu_f_lset0:
  lea -16(%sp),%sp
  movem.l %d2-%d4/%a2,(%sp)
  jmp 0x400a9a34

	  .text
  .globl sfu_tls_det, sfu_tg_det, sfu_tk_det, sfu_pg_det
  .align 2
sfu_tls_det:
  pea 12(%sp)
  jsr sfu_tls
  addq.l #4,%sp
  tst.l %d0
  bne.s 1f
  movea.l 16(%sp),%a2
  move.l 20(%sp),%d2
  jmp 0x400c0530
1:
  lea 12(%sp),%sp
  moveq #0,%d0
  rts
  .align 2
sfu_tg_det:
  move.l -72(%fp),-(%sp)
  move.l %a2,-(%sp)
  jsr sfu_tgpaste
  addq.l #8,%sp
  tst.l %d0
  bne.s 1f
  movea.l -72(%fp),%a0
  clr.l %d2
  jmp 0x400c39ea
1:
  pea -12(%fp)
  jsr 0x401a0018
  addq.l #4,%sp
  moveq #0,%d2
  jmp 0x400c3bf6
  .align 2
sfu_tk_det:
  move.l -16(%fp),-(%sp)
  move.l %a2,-(%sp)
  jsr sfu_tkpaste
  addq.l #8,%sp
  tst.l %d0
  bne.s 1f
  movea.l (%a2),%a0
  moveq #1,%d2
  move.l %a2,-(%sp)
  jmp 0x400c4840
1:
  jmp 0x400c4922
  .align 2
sfu_pg_det:
  move.l %a0,-(%sp)
  move.l %a2,-(%sp)
  jsr sfu_pgpaste
  addq.l #8,%sp
  tst.l %d0
  bne.s 1f
  movea.l -16(%fp),%a0
  move.l 6596(%a0),%d3
  movea.l %d5,%a0
  jmp 0x400c3452
1:
  jmp 0x400c35dc

	  .text
  .globl sfu_hturn_det, sfu_hpush_det
  .align 2
sfu_hturn_det:
  move.l 56(%sp),-(%sp)
  move.l 56(%sp),-(%sp)
  jsr sfu_held_refuse
  addq.l #8,%sp
  tst.l %d0
  bne.s 1f
  movea.l 52(%sp),%a3
  move.l 56(%sp),%d4
  jmp 0x40038608
1:
  lea 48(%sp),%sp
  moveq #1,%d0
  rts
  .align 2
sfu_hpush_det:
  move.l 56(%sp),-(%sp)
  move.l 56(%sp),-(%sp)
  jsr sfu_held_refuse
  addq.l #8,%sp
  tst.l %d0
  bne.s 1f
  movea.l 52(%sp),%a2
  move.l 56(%sp),%d3
  jmp 0x400387ca
1:
  lea 48(%sp),%sp
  moveq #0,%d0
  rts

	  .text
  .globl sfu_box_det
  .align 2
sfu_box_det:
  tst.b %d0
  bne.s 1f
  lea -12(%sp),%sp
  movem.l %d1/%a0-%a1,(%sp)
  move.l %d2,-(%sp)
  move.l 96(%sp),-(%sp)
  move.l %a3,-(%sp)
  jsr sfu_box
  lea 12(%sp),%sp
  movem.l (%sp),%d1/%a0-%a1
  lea 12(%sp),%sp
  tst.l %d0
  beq.s 1f
  move.l %d0,%d3
  lsr.l #8,%d3
  andi.l #0xff,%d0
  move.l %d0,%d2
  moveq #1,%d0
1:
  lea 20(%sp),%sp
  tst.b %d0
  jmp 0x40039684

	  .text
  .globl sfu_hrel_det
  .align 2
sfu_hrel_det:
  move.l 40(%sp),-(%sp)
  move.l 40(%sp),-(%sp)
  jsr sfu_held_rm
  addq.l #8,%sp
  tst.l %d0
  bne.s 1f
  movea.l 36(%sp),%a2
  move.l 40(%sp),%d3
  jmp 0x40038510
1:
  moveq #1,%d2
  jmp 0x400385ec

#NO_APP
	.align	2
	.type	timed, @function
timed:
	move.l -66650100,%d0
	sub.l 4(%sp),%d0
	tst.l 8(%sp)
	jeq .L2
	add.l %d0,sfu_x+2176
	addq.l #1,sfu_x+2184
	cmp.l sfu_x+2180.l,%d0
	jls .L1
	move.l %d0,sfu_x+2180
.L1:
	rts
.L2:
	add.l %d0,sfu_x+2164
	addq.l #1,sfu_x+2172
	cmp.l sfu_x+2168.l,%d0
	jls .L1
	move.l %d0,sfu_x+2168
	jra .L1
	.size	timed, .-timed
	.align	2
	.type	half_of, @function
half_of:
	mov3q.l #1,%d1
	and.l 4(%sp),%d1
	move.l 8(%sp),%d0
	tst.l %d1
	jeq .L5
	lsl.l #7,%d0
.L5:
	and.l #32512,%d0
	rts
	.size	half_of, .-half_of
	.align	2
	.type	merge, @function
merge:
	move.l %d2,-(%sp)
	move.l 16(%sp),%d0
	move.l 12(%sp),%d1
	cmp.l #32512,%d0
	jle .L8
	mvz.w #32512,%d0
.L9:
	move.l 8(%sp),%d2
	btst #0,%d2
	jeq .L10
	asr.l #7,%d0
	and.l #32512,%d1
	and.l #254,%d0
.L12:
	or.l %d1,%d0
	move.l (%sp)+,%d2
	rts
.L8:
	tst.l %d0
	jge .L9
	clr.l %d0
	jra .L9
.L10:
	and.l #32512,%d0
	and.l #254,%d1
	jra .L12
	.size	merge, .-merge
	.align	2
	.type	tcache, @function
tcache:
	lea (-28,%sp),%sp
	movem.l #3132,(%sp)
	move.l 32(%sp),%d1
	lea sfu_x,%a2
	move.l 36(%sp),%d2
	lea (%a2,%d1.l),%a0
	move.l sfu_x+2456,%d4
	addq.l #1,%d4
	mvz.b 2578(%a0),%d0
	cmp.l %d0,%d2
	jeq .L14
.L17:
	move.l sfu_x+2452,%d0
	mov3q.l #-1,%a1
	mov3q.l #1,%d3
	lea sfu_x+2324,%a3
	move.l %d0,24(%sp)
	clr.l %d0
.L15:
	cmp.l 24(%sp),%d0
	jne .L20
	move.b %d2,2578(%a0)
	mov3q.l #-1,%d0
	cmp.l %a1,%d0
	jne .L21
	move.w #255,%a1
.L21:
	move.w %a1,%d0
	add.l #646,%d1
	move.l %d4,(%a2,%d1.l*4)
	move.b %d3,2582(%a0)
	move.b %d0,2580(%a0)
	jra .L13
.L14:
	move.l %d1,%d0
	add.l #646,%d0
	cmp.l (%a2,%d0.l*4),%d4
	jne .L17
.L13:
	movem.l (%sp),#3132
	lea (28,%sp),%sp
	rts
.L20:
	mvz.b (%a3,%d0.l),%d5
	cmp.l %d5,%d2
	jne .L18
	move.l %d0,%a1
.L19:
	addq.l #1,%d0
	jra .L15
.L18:
	tst.l %d0
	jeq .L19
	cmp.l %d5,%d2
	jle .L19
	addq.l #1,%d3
	jra .L19
	.size	tcache, .-tcache
	.align	2
	.type	tid, @function
tid:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d2
	move.l 12(%sp),-(%sp)
	move.l %d2,-(%sp)
	jsr tcache
	addq.l #8,%sp
	lea sfu_x,%a1
	lea (%a1,%d2.l),%a0
	move.b 2580(%a0),%d0
	move.l sfu_x+2452,%d2
	move.l %d0,%d1
	not.l %d1
	tst.b %d1
	seq %d1
	mvs.b %d1,%d1
	sub.l %d1,%d2
	move.l 16(%sp),%d1
	tst.l %d1
	jge .L26
	clr.l %d1
.L26:
	cmp.l %d1,%d2
	jgt .L27
	move.l %d2,%d1
	subq.l #1,%d1
.L27:
	mvz.b %d0,%d0
	cmp.l #255,%d0
	jne .L31
	mvz.b 2582(%a0),%d0
	cmp.l %d0,%d1
	jeq .L29
	jle .L31
	subq.l #1,%d1
.L31:
	add.l %d1,%a1
	mvz.b 2324(%a1),%d0
	move.l %d0,12(%sp)
.L29:
	move.l 12(%sp),%d0
	move.l (%sp)+,%d2
	rts
	.size	tid, .-tid
	.align	2
	.type	to_knob, @function
to_knob:
	lea (-24,%sp),%sp
	move.l 28(%sp),%d1
	movem.l #1084,(%sp)
	move.l 32(%sp),%d0
	mov3q.l #1,%d2
	cmp.l %d1,%d2
	jge .L36
	move.l %d0,%d3
	asr.l #8,%d3
	move.l %d1,%d2
	subq.l #2,%d2
	move.l %d2,%d4
	mov3q.l #6,%d5
	move.l %d3,%a1
	rems.l %d5,%d3:%d4
	move.l %d3,%d2
	tst.l %d3
	jne .L34
	mov3q.l #7,%d4
	cmp.l %d1,%d4
	slt %d2
	move.l %a1,-(%sp)
	mvs.b %d2,%d2
	neg.l %d2
	move.l %d2,-(%sp)
	jsr tcache
	addq.l #8,%sp
	move.l %d2,%a0
	add.l #sfu_x,%a0
	move.b 2580(%a0),%d0
	mvz.b %d0,%d1
	cmp.l #255,%d1
	jne .L35
	move.b 2582(%a0),%d0
.L35:
	mvz.b %d0,%d0
.L42:
	lsl.l #8,%d0
.L36:
	movem.l (%sp),#1084
	lea (24,%sp),%sp
	rts
.L34:
	mov3q.l #1,%d5
	cmp.l %d3,%d5
	jne .L37
	moveq #63,%d1
	cmp.l %a1,%d1
	slt %d0
	mvs.b %d0,%d0
	neg.l %d0
	jra .L42
.L37:
	mov3q.l #7,%d3
	cmp.l %d1,%d3
	slt %d1
	subq.l #2,%d2
	move.l %d2,%a2
	neg.l %d1
	move.b %d1,23(%sp)
	mvz.b %d1,%d1
	lea (%a2,%d1.l*4),%a0
	add.l #sfu_x+2460,%a0
	mvz.b (%a0),%d1
	tst.l %d1
	jeq .L36
	move.l %d1,%d0
	subq.l #1,%d0
	tst.b 23(%sp)
	jeq .L39
	moveq #48,%d1
.L40:
	mulu.w #12,%d2
	add.l %d2,%d1
	move.l %d1,%a0
	add.l #sfu_x+2468,%a0
.L41:
	tst.l %d0
	jeq .L42
	mvz.b (%a0,%d0.l),%d1
	cmp.l %d1,%a1
	jge .L42
	subq.l #1,%d0
	jra .L41
.L39:
	clr.l %d1
	jra .L40
	.size	to_knob, .-to_knob
	.align	2
	.type	to_half, @function
to_half:
	lea (-24,%sp),%sp
	move.l 28(%sp),%d1
	movem.l #3132,(%sp)
	move.l 32(%sp),%d0
	mov3q.l #1,%d2
	cmp.l %d1,%d2
	jge .L49
	move.l %d0,%d2
	asr.l #8,%d2
	move.l %d2,%a1
	tst.l %d2
	jge .L50
	sub.l %a1,%a1
.L50:
	move.l %d1,%a2
	subq.l #2,%a2
	move.l %a2,%d3
	mov3q.l #6,%d4
	rems.l %d4,%d5:%d3
	move.l %d5,%a0
	tst.l %d5
	jne .L51
	mov3q.l #7,%d0
	cmp.l %d1,%d0
	slt %d1
	move.l %a1,-(%sp)
	move.l 40(%sp),-(%sp)
	mvs.b %d1,%d1
	neg.l %d1
	move.l %d1,-(%sp)
	jsr tid
	lea (12,%sp),%sp
	lsl.l #8,%d0
.L49:
	movem.l (%sp),#3132
	lea (24,%sp),%sp
	rts
.L51:
	mov3q.l #1,%d3
	cmp.l %d5,%d3
	jne .L52
	tst.l %d2
	jle .L55
	mvz.w #32512,%d0
	jra .L49
.L52:
	mov3q.l #7,%d4
	cmp.l %d1,%d4
	slt %d1
	lea sfu_x,%a2
	subq.l #2,%a0
	mvs.b %d1,%d1
	neg.l %d1
	lea (%a2,%d1.l*4),%a3
	move.l %a3,%d2
	add.l %a0,%d2
	move.l %d2,%a3
	mvz.b 2460(%a3),%d2
	tst.l %d2
	jeq .L49
	cmp.l %a1,%d2
	jgt .L54
	move.l %d2,%a1
	subq.l #1,%a1
.L54:
	move.l %a0,%d0
	moveq #12,%d2
	moveq #48,%d3
	muls.l %d2,%d0
	muls.l %d3,%d1
	addq.l #1,sfu_x+2592
	move.l %d0,%a0
	add.l %d1,%a0
	add.l %a2,%a0
	add.l %a1,%a0
	mvz.b 2468(%a0),%d0
	lsl.l #8,%d0
	jra .L49
.L55:
	clr.l %d0
	jra .L49
	.size	to_half, .-to_half
	.align	2
	.type	xmode, @function
xmode:
	lea (-32,%sp),%sp
	moveq #126,%d0
	movem.l #7292,(%sp)
	move.l 36(%sp),%d3
	move.l %d3,%d4
	add.l #-334,%d4
	cmp.l %d4,%d0
	jcc .L60
.L62:
	clr.l %d0
.L59:
	movem.l (%sp),#7292
	lea (32,%sp),%sp
	rts
.L60:
	tst.b sfu_st+1026.l
	jeq .L62
	move.l #1481856080,%d1
	cmp.l 1073848892.l,%d1
	jne .L62
	move.l %d4,%d5
	move.l #sfu_x,%d2
	lsl.l #2,%d5
	move.l sfu_st+1034,%d0
	move.l %d2,%a0
	move.l %d4,%a2
	addq.l #1,%d0
	add.l %d2,%a2
	add.l %d5,%a0
	cmp.l 2854(%a0),%d0
	jeq .L63
	move.l 1073848896,%a0
	mov3q.l #3,%d6
	move.l %d3,-(%sp)
	jsr (%a0)
	addq.l #1,sfu_x+6410
	addq.l #4,%sp
	move.l %d0,%d1
	asr.l #8,%d1
	move.b %d0,2727(%a2)
	and.l %d6,%d1
	moveq #10,%d6
	move.b %d1,2600(%a2)
	move.l %d0,%d1
	asr.l %d6,%d1
	mov3q.l #1,%d6
	and.l %d6,%d1
	moveq #11,%d6
	move.b %d1,6430(%a2)
	move.l %d0,%d1
	asr.l %d6,%d1
	mov3q.l #1,%d6
	mvz.b %d0,%d0
	and.l %d6,%d1
	move.b %d1,6557(%a2)
	cmp.l %d0,%d6
	jcs .L64
	clr.b %d0
	move.b %d0,2600(%a2)
.L64:
	move.l sfu_st+1034,%d1
	move.l %d2,%a0
	addq.l #1,%d1
	add.l %d5,%a0
	move.l %d1,2854(%a0)
.L63:
	move.w %d3,%d0
	mulu.w #52,%d3
	move.l %d3,%a1
	add.l #1075575064,%a1
	mulu.w #84,%d0
	move.l %d0,%a0
	add.l #1100630152,%a0
	move.l 32(%a0),%d0
	tst.b 2600(%a2)
	jeq .L65
	cmp.l #sfu_xtext,%d0
	jeq .L66
	moveq #20,%d6
	muls.l %d6,%d4
	move.l %d2,%a3
	add.l %d5,%d2
	lea (32,%a0),%a4
	move.l #sfu_xtext,%d0
	add.l %d4,%a3
	move.l (%a0),3870(%a3)
	move.l 4(%a0),3874(%a3)
	move.l 8(%a0),3878(%a3)
	move.l 16(%a0),3882(%a3)
	move.l 48(%a0),3886(%a3)
	move.l %d2,%a3
	move.l (%a4),3362(%a3)
	move.l 1100634268,(%a0)
	move.l #1100634272,%a3
	move.l (%a3),4(%a0)
	move.l #1100634276,%a4
	move.l #1100634284,%a3
	move.l (%a4),8(%a0)
	lea sfu_draw,%a4
	move.l (%a3),16(%a0)
	move.l %a4,48(%a0)
	move.l %d0,32(%a0)
	addq.l #1,sfu_x+6414
.L66:
	mvz.b 2727(%a2),%d0
	subq.l #1,%d0
	lsl.l #8,%d0
	tst.b 6557(%a2)
	jeq .L69
	mvz.w #224,%d1
.L67:
	or.l %d1,%d0
.L72:
	move.l %d0,12(%a1)
.L68:
	mvz.b 2600(%a2),%d0
	jra .L59
.L69:
	clr.l %d1
	jra .L67
.L65:
	cmp.l #sfu_xtext,%d0
	jne .L68
	moveq #20,%d1
	muls.l %d1,%d4
	move.l %d2,%a3
	add.l %d5,%d2
	mvz.w #32512,%d0
	add.l %d4,%a3
	move.l 3870(%a3),(%a0)
	move.l 3874(%a3),4(%a0)
	move.l 3878(%a3),8(%a0)
	move.l 3882(%a3),16(%a0)
	move.l 3886(%a3),48(%a0)
	move.l %d2,%a3
	lea (3362,%a3),%a4
	move.l (%a4),32(%a0)
	jra .L72
	.size	xmode, .-xmode
	.align	2
	.type	x_knob, @function
x_knob:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	moveq #127,%d2
	move.l 12(%sp),%a0
	add.l #sfu_x-334,%a0
	mvz.b 2727(%a0),%d0
	move.l 16(%sp),%d1
	move.l %d0,%a1
	move.l %d1,%d0
	asr.l #8,%d0
	cmp.l %d0,%d2
	jge .L74
	moveq #127,%d0
.L75:
	mvz.b 2600(%a0),%d2
	mov3q.l #1,%d3
	cmp.l %d2,%d3
	jne .L76
	move.w %a1,%d2
	muls.w %d2,%d0
	asr.l #7,%d0
.L77:
	lsl.l #8,%d0
	tst.b 6557(%a0)
	jeq .L82
	and.l #224,%d1
.L80:
	or.l %d1,%d0
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L74:
	tst.l %d0
	jge .L75
	clr.l %d0
	jra .L75
.L76:
	subq.l #2,%d2
	tst.l %d2
	jne .L77
	cmp.l %d0,%a1
	jgt .L77
	tst.b 6430(%a0)
	jne .L81
	move.l %a1,%d0
	subq.l #1,%d0
	jra .L77
.L81:
	clr.l %d0
	jra .L77
.L82:
	clr.l %d1
	jra .L80
	.size	x_knob, .-x_knob
	.align	2
	.type	x_half, @function
x_half:
	lea (-16,%sp),%sp
	movem.l #3084,(%sp)
	move.l 20(%sp),%a2
	add.l #sfu_x-334,%a2
	move.l 24(%sp),%a0
	mvz.b 2727(%a2),%d0
	move.l %d0,%a1
	move.l %a0,%d0
	asr.l #8,%d0
	tst.l %a0
	jge .L84
	clr.l %d0
.L84:
	mvz.b 2600(%a2),%d1
	cmp.l %a1,%d0
	jlt .L85
	tst.b 6430(%a2)
	jeq .L86
	mov3q.l #2,%d2
	cmp.l %d1,%d2
	jeq .L89
.L86:
	move.l %a1,%d0
	subq.l #1,%d0
.L85:
	subq.l #1,%d1
	tst.l %d1
	jne .L87
	lsl.l #7,%d0
	move.l %a1,%d2
	lea -1(%a1,%d0.l),%a3
	move.l %a3,%d0
	divs.l %d2,%d0
.L87:
	lsl.l #8,%d0
	addq.l #1,sfu_x+2592
	tst.b 6557(%a2)
	jeq .L90
	move.l %a0,%d1
	and.l #224,%d1
.L88:
	or.l %d1,%d0
	movem.l (%sp),#3084
	lea (16,%sp),%sp
	rts
.L89:
	clr.l %d0
	jra .L87
.L90:
	clr.l %d1
	jra .L88
	.size	x_half, .-x_half
	.align	2
	.type	xname, @function
xname:
	lea (-16,%sp),%sp
	movem.l #60,(%sp)
	move.l 20(%sp),%d3
	moveq #84,%d5
	move.l %d3,%d1
	add.l #-1100630172,%d1
	divu.l %d5,%d1
	move.l 24(%sp),%d0
	move.l 28(%sp),%d4
	moveq #126,%d2
	move.l %d1,%a0
	lea (-334,%a0),%a0
	cmp.l %a0,%d2
	jcs .L92
	move.l %a0,%d5
	move.l #sfu_x,%d2
	lsl.l #2,%d5
	move.l %d2,%a1
	add.l %d5,%a1
	tst.l 3362(%a1)
	jeq .L92
	add.l %d2,%a0
	tst.b 2600(%a0)
	jeq .L95
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	jsr x_half
	subq.l #1,sfu_x+2592
	addq.l #8,%sp
.L95:
	move.l %d4,28(%sp)
	move.l %d3,20(%sp)
	move.l %d2,%a0
	add.l %d5,%a0
	movem.l (%sp),#60
	move.l %d0,24(%sp)
	move.l 3362(%a0),%a1
	lea (16,%sp),%sp
	jmp (%a1)
.L92:
	asr.l #8,%d0
	move.l %d0,-(%sp)
	pea s_empty
	pea fmt_d
	move.l %d4,-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#60
	lea (32,%sp),%sp
	rts
	.size	xname, .-xname
	.align	2
	.globl	sfu_xtext
	.type	sfu_xtext, @function
sfu_xtext:
	lea (-16,%sp),%sp
	movem.l #1052,(%sp)
	move.l 20(%sp),%d2
	moveq #84,%d4
	move.l %d2,%d0
	add.l #-1100630172,%d0
	divu.l %d4,%d0
	move.l 24(%sp),%a1
	move.l 28(%sp),%d3
	move.l %d0,%a0
	moveq #126,%d0
	lea (-334,%a0),%a0
	cmp.l %a0,%d0
	jcs .L98
	move.l #sfu_x,%d0
	move.l %d0,%a2
	lea (%a2,%a0.l*4),%a2
	tst.l 3362(%a2)
	jeq .L98
	add.l %d0,%a0
	move.b 2600(%a0),%d1
	move.l %d1,%d0
	subq.l #1,%d0
	mvz.b %d0,%d0
	lsr.l #1,%d0
	jne .L98
	move.l %a1,%d0
	asr.l #8,%d0
	tst.l %a1
	jge .L99
	clr.l %d0
.L99:
	mvz.b 2727(%a0),%d2
	cmp.l %d2,%d0
	jlt .L100
	tst.b 6430(%a0)
	jeq .L101
	mvz.b %d1,%d1
	subq.l #2,%d1
	tst.l %d1
	jeq .L103
.L101:
	move.l %d2,%d0
	subq.l #1,%d0
.L100:
	move.l %d0,%a0
	pea 1(%a0)
	pea s_empty
	pea fmt_d
	move.l %d3,-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#1052
	lea (32,%sp),%sp
	rts
.L103:
	clr.l %d0
	jra .L100
.L98:
	move.l %d3,28(%sp)
	move.l %d2,20(%sp)
	movem.l (%sp),#1052
	move.l %a1,24(%sp)
	lea (16,%sp),%sp
	jra xname
	.size	sfu_xtext, .-sfu_xtext
	.align	2
	.type	snd_of, @function
snd_of:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a0
	move.l 24(%a0),%d0
	tst.l %d0
	jeq .L105
	move.l %d0,%a1
	move.l (%a1),%a0
	move.l %d0,-(%sp)
	move.l 40(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	move.l %d0,%d1
	add.l #-1092966669,%d1
	cmp.l #323967,%d1
	jls .L107
.L108:
	clr.l %d0
.L105:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L107:
	mvz.w #2531,%d2
	remu.l %d2,%d3:%d1
	mvz.w #152,%d2
	move.l %d3,%a0
	remu.l %d2,%d1:%d3
	tst.l %d1
	jne .L108
	cmp.l #1823,%a0
	jls .L105
	jra .L108
	.size	snd_of, .-snd_of
	.align	2
	.type	snd_mark, @function
snd_mark:
	mvz.w #2531,%d1
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a0
	move.l %a0,%d0
	add.l #-1092966669,%d0
	remu.l %d1,%d2:%d0
	divu.l %d1,%d0
	cmp.l -2147457096.l,%d0
	jne .L112
	mvz.w #152,%d3
	move.l %d2,%d1
	remu.l %d3,%d0:%d1
	divu.l %d3,%d1
	tst.l %d0
	jne .L112
	cmp.l #1823,%d2
	jhi .L112
	tst.b sfu_nomark.l
	jne .L112
	move.l 16(%sp),%d0
	tst.b %d0
	jpl .L114
	move.w %d1,%d0
	moveq #-128,%d2
	mulu.w #84,%d0
	move.l %d0,%a1
	add.l #-2147424848,%a1
	mvz.b 109(%a0),%d0
	lsr.l #1,%d0
	or.l %d2,%d0
	move.b %d0,(%a1)
.L114:
	move.l 16(%sp),%d3
	btst #0,%d3
	jeq .L115
	move.w %d1,%d0
	moveq #64,%d2
	mov3q.l #1,%d3
	mulu.w #84,%d0
	move.l %d0,%a1
	add.l #-2147424847,%a1
	move.b 109(%a0),%d0
	lsl.l #6,%d0
	and.l %d2,%d0
	mvz.b 110(%a0),%d2
	lsr.l #2,%d2
	or.l %d2,%d0
	add.l %d0,%d0
	or.l %d3,%d0
	move.b %d0,(%a1)
.L115:
	move.l %d1,%d0
	add.l #537,%d0
	lea sfu_st,%a1
	lea (109,%a0),%a0
	move.w (%a0),(%a1,%d0.l*2)
	mov3q.l #1,%d0
	lsl.l %d1,%d0
#APP
| 519 "sfu.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
.L112:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
	.size	snd_mark, .-snd_mark
	.align	2
	.type	see_fxset, @function
see_fxset:
	move.l 4(%sp),%d0
	tst.l sfu_st+1034
	jeq .L122
	move.l sfu_x+2132,%d1
	cmp.l %d1,%d0
	jeq .L122
	tst.l %d1
	jeq .L124
	addq.l #1,sfu_x+2140
.L124:
	move.l %d0,sfu_x+2132
.L122:
	rts
	.size	see_fxset, .-see_fxset
	.align	2
	.type	mark_trig, @function
mark_trig:
	move.l %d2,-(%sp)
	mvz.w 10(%sp),%d0
	move.l 12(%sp),%d1
	add.l %d0,%d0
	move.l %d0,%a0
	add.l #-2147423840,%a0
	move.l 16(%sp),%d0
	tst.w %d0
	jpl .L129
	move.l %d1,%d0
	lsr.l #8,%d0
	moveq #-128,%d2
	or.l %d2,%d0
	move.b %d0,(%a0)
.L129:
	move.l 16(%sp),%d0
	btst #0,%d0
	jeq .L130
	mov3q.l #1,%d2
	or.l %d2,%d1
	move.b %d1,1(%a0)
.L130:
	mvz.w #4096,%d0
#APP
| 629 "sfu.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	move.l (%sp)+,%d2
	rts
	.size	mark_trig, .-mark_trig
	.align	2
	.type	latch_forget, @function
latch_forget:
	move.l %d2,-(%sp)
#APP
| 697 "sfu.c" 1
	move.w %sr,%d1
	move.w #0x2700,%sr
| 0 "" 2
#NO_APP
	clr.l %d0
	lea sfu_lt,%a0
.L138:
	lea (%a0,%d0.l),%a1
	clr.b %d2
	move.b %d2,218(%a1)
	move.b %d2,12(%a0,%d0.l)
	move.b %d2,(%a0,%d0.l)
	addq.l #1,%d0
	moveq #12,%d2
	cmp.l %d0,%d2
	jne .L138
	moveq #1,%d0
	move.b %d0,sfu_lt+254
#APP
| 700 "sfu.c" 1
	move.w %d1,%sr
| 0 "" 2
#NO_APP
	move.l (%sp)+,%d2
	rts
	.size	latch_forget, .-latch_forget
	.align	2
	.type	track_rows, @function
track_rows:
	lea (-20,%sp),%sp
	movem.l #1084,(%sp)
	move.l 32(%sp),%a0
	mov3q.l #1,%d3
	move.l 24(%sp),%d0
	move.l %d0,%a1
	move.l %d0,%d1
	add.l #5716,%d1
	lea (84,%a1),%a1
	clr.l 4(%a0)
	clr.l (%a0)
.L144:
	tst.l (%a1)
	jle .L141
	lea (-84,%a1),%a2
	clr.l %d0
.L143:
	tst.w (%a2,%d0.l*2)
	jlt .L142
	moveq #31,%d5
	and.l %d0,%d5
	move.l %d0,%d2
	lsr.l #3,%d2
	move.l %d3,%d4
	and.l #262140,%d2
	lsl.l %d5,%d4
	or.l %d4,(%a0,%d2.l)
.L142:
	addq.l #1,%d0
	moveq #42,%d2
	cmp.l %d0,%d2
	jne .L143
.L141:
	lea (88,%a1),%a1
	cmp.l %a1,%d1
	jne .L144
	clr.l %d0
	clr.l %d1
.L147:
	move.l %d1,%d2
	lsr.l #3,%d2
	and.l #262140,%d2
	move.l (%a0,%d2.l),%d3
	moveq #31,%d2
	and.l %d1,%d2
	btst %d2,%d3
	jeq .L145
	move.l 28(%sp),%a1
	tst.b (%a1,%d1.l)
	jeq .L148
	mov3q.l #2,%a1
.L146:
	add.l %a1,%d0
.L145:
	addq.l #1,%d1
	moveq #42,%d2
	cmp.l %d1,%d2
	jne .L147
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	rts
.L148:
	mov3q.l #1,%a1
	jra .L146
	.size	track_rows, .-track_rows
	.align	2
	.type	pat_locks, @function
pat_locks:
	move.l 4(%sp),%a1
	move.l 44(%a1),%a0
	tst.l %a0
	jeq .L155
	moveq #12,%d0
	cmp.l 64(%a1),%d0
	jcs .L155
	move.l (%a0),%a1
	move.l %a0,4(%sp)
	move.l 40(%a1),%a1
	jmp (%a1)
.L155:
	clr.l %d0
	rts
	.size	pat_locks, .-pat_locks
	.align	2
	.type	rows_but, @function
rows_but:
	lea (-28,%sp),%sp
	movem.l #19468,(%sp)
	move.l 32(%sp),%a2
	move.l %a2,%d2
	add.l #-1081915508,%d2
	move.l %d2,%d1
	move.l #85760,%d3
	remu.l %d3,%d0:%d1
	divu.l %d3,%d1
	tst.l %d0
	jeq .L162
.L164:
	sub.l %a6,%a6
.L163:
	clr.l %d2
	lea track_rows,%a3
.L168:
	cmp.l 36(%sp),%d2
	jeq .L167
	pea 20(%sp)
	pea 5632(%a2)
	move.l %a2,-(%sp)
	jsr (%a3)
	lea (12,%sp),%sp
	add.l %d0,%a6
.L167:
	addq.l #1,%d2
	lea (5674,%a2),%a2
	moveq #13,%d3
	cmp.l %d2,%d3
	jne .L168
	move.l %a6,%d0
	movem.l (%sp),#19468
	lea (28,%sp),%sp
	rts
.L162:
	cmp.l #11063039,%d2
	jhi .L164
	mulu.w #13101,%d1
	sub.l %a6,%a6
	move.l %d1,%a0
	add.l #1079816137,%a0
.L166:
	move.b (%a0,%d0.l),%d1
	moveq #85,%d2
	add.l #-42,%d1
	mvz.b %d1,%d1
	cmp.l %d1,%d2
	jcs .L165
	addq.l #1,%a6
.L165:
	add.l #66,%d0
	cmp.l #4752,%d0
	jne .L166
	jra .L163
	.size	rows_but, .-rows_but
	.align	2
	.type	type_text, @function
type_text:
	lea (-12,%sp),%sp
	movem.l #1036,(%sp)
	move.l 20(%sp),%d0
	asr.l #8,%d0
	move.l 16(%sp),%d2
	move.l %d2,%a0
	move.l 24(%sp),%d3
	add.l #sfu_x,%a0
	move.l %d0,-(%sp)
	mvz.b 2088(%a0),%d0
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	jsr tid
	lea (12,%sp),%sp
	moveq #127,%d1
	move.l %d0,%a1
	cmp.l %d0,%d1
	jge .L172
	move.w #127,%a1
.L172:
	mvz.w %a1,%d1
	lsl.l #3,%d1
	move.l %d1,%a0
	add.l #sfu_st,%a0
	tst.b (%a0)
	jne .L173
	moveq #63,%d1
	cmp.l %d0,%d1
	jge .L177
	lea (-63,%a1),%a1
	move.l #s_ufx,%d0
.L174:
	move.l %a1,-(%sp)
	move.l %d0,-(%sp)
	pea fmt_d
	move.l %d3,-(%sp)
	jsr 1074365954
	movem.l 16(%sp),#1036
	lea (28,%sp),%sp
	rts
.L177:
	move.l #s_fx,%d0
	jra .L174
.L173:
	add.l #sfu_st,%d2
	move.l %d2,%a2
	mvz.b 1024(%a2),%d0
	cmp.l %d0,%a1
	jne .L178
	move.l #fmt_bang,%d0
.L176:
	move.l %d3,16(%sp)
	movem.l (%sp),#1036
	move.l %a0,24(%sp)
	move.l %d0,20(%sp)
	lea (12,%sp),%sp
	jmp 1074365954
.L178:
	move.l #fmt_s,%d0
	jra .L176
	.size	type_text, .-type_text
	.align	2
	.globl	sfu_type1_text
	.type	sfu_type1_text, @function
sfu_type1_text:
	clr.l 4(%sp)
	jra type_text
	.size	sfu_type1_text, .-sfu_type1_text
	.align	2
	.globl	sfu_type2_text
	.type	sfu_type2_text, @function
sfu_type2_text:
	mov3q.l #1,4(%sp)
	jra type_text
	.size	sfu_type2_text, .-sfu_type2_text
	.align	2
	.globl	sfu_route_text
	.type	sfu_route_text, @function
sfu_route_text:
	move.l 8(%sp),%d0
	asr.l #8,%d0
	move.l 12(%sp),%d1
	tst.l %d0
	jeq .L184
	move.l #s_post,%d0
.L183:
	move.l %d0,12(%sp)
	move.l #fmt_s,%d0
	move.l %d0,8(%sp)
	move.l %d1,4(%sp)
	jmp 1074365954
.L184:
	move.l #s_pre,%d0
	jra .L183
	.size	sfu_route_text, .-sfu_route_text
	.align	2
	.type	lab_of, @function
lab_of:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d1
	clr.l %d0
	addq.l #1,%d1
	lea sfu_x,%a0
.L188:
	mvz.b (%a0),%d2
	cmp.l %d2,%d1
	jne .L186
	mulu.w #130,%d0
	add.l #sfu_x,%d0
.L185:
	move.l (%sp)+,%d2
	rts
.L186:
	addq.l #1,%d0
	lea (130,%a0),%a0
	moveq #16,%d2
	cmp.l %d0,%d2
	jne .L188
	clr.l %d0
	jra .L185
	.size	lab_of, .-lab_of
	.align	2
	.type	ptext, @function
ptext:
	lea (-40,%sp),%sp
	movem.l #1276,(%sp)
	move.l #sfu_x,%d6
	move.l 44(%sp),%d3
	move.l %d6,%a0
	add.l %d3,%a0
	move.l 52(%sp),%d1
	move.l 48(%sp),%d5
	move.l 56(%sp),%d4
	move.l %d1,36(%sp)
	move.l 60(%sp),%d2
	mvz.b 2090(%a0),%d0
	move.l %d0,-(%sp)
	jsr lab_of
	addq.l #4,%sp
	move.l %d6,%a1
	move.l %d4,%d1
	lea (%a1,%d3.l*4),%a0
	asr.l #8,%d1
	add.l %d5,%a0
	mvz.b 2460(%a0),%d7
	tst.l %d4
	jge .L191
	clr.l %d1
.L191:
	tst.l %d7
	jeq .L192
	cmp.l %d1,%d7
	jgt .L193
	move.l %d7,%d1
	subq.l #1,%d1
.L193:
	moveq #48,%d7
	muls.l %d7,%d3
	moveq #12,%d7
	muls.l %d5,%d7
	move.l %d7,%a0
	add.l %d3,%a0
	add.l %d6,%a0
	add.l %d1,%a0
	mvz.b 2468(%a0),%d1
.L192:
	move.l %d1,%a0
	moveq #127,%d1
	cmp.l %a0,%d1
	jge .L194
	move.w #127,%a0
.L194:
	tst.l %d0
	jeq .L195
	move.l %d0,%a1
	clr.l %d1
	mvz.b 1(%a1),%d3
	lea (22,%a1),%a1
	move.l %d3,28(%sp)
	mov3q.l #-1,%d3
.L196:
	cmp.l 28(%sp),%d1
	jge .L198
	moveq #12,%d6
	cmp.l %d1,%d6
	jne .L199
.L198:
	mov3q.l #-1,%d7
	cmp.l %d3,%d7
	jeq .L195
	move.l %d3,%d1
	lsl.l #3,%d1
	add.l %d3,%d1
	move.l %d0,%d3
	add.l %d1,%d3
	move.l %d3,%a1
	move.l %d3,%a2
	mvz.b 23(%a1),%d4
	mvz.b 24(%a2),%d3
	move.l %a0,%a1
	sub.l %d4,%a1
	add.l %d3,%a1
	moveq #99,%d3
	cmp.l %a1,%d3
	jlt .L208
	moveq #9,%d6
	cmp.l %a1,%d6
	jge .L209
	mov3q.l #2,%d3
.L200:
	move.l %d0,%a0
	lea 25(%a0,%d1.l),%a0
	move.l %a0,%d4
	move.l %d0,%a0
	add.l %d1,%a0
	move.b 22(%a0),%d0
	move.w %d0,%ccr
	jne .L201
	clr.l %d0
.L202:
	tst.b 25(%a0,%d0.l)
	jeq .L203
	addq.l #1,%d0
	mov3q.l #5,%d1
	cmp.l %d0,%d1
	jne .L202
.L203:
	move.l %d3,%a2
	lea 1(%a2,%d0.l),%a0
	mov3q.l #7,%d0
	cmp.l %a0,%d0
	jlt .L210
	move.l #fmt_sn,%d0
.L205:
	move.l %a1,56(%sp)
	move.l %d4,52(%sp)
	move.l %d0,48(%sp)
.L223:
	move.l %d2,44(%sp)
	movem.l (%sp),#1276
	lea (40,%sp),%sp
	jmp 1074365954
.L199:
	move.b (%a1),%d6
	mov3q.l #3,%d7
	and.l %d7,%d6
	cmp.l %d6,%d5
	jne .L197
	mvz.b 1(%a1),%d6
	cmp.l %d6,%a0
	jlt .L197
	move.l %d1,%d3
.L197:
	addq.l #1,%d1
	lea (9,%a1),%a1
	jra .L196
.L208:
	mov3q.l #3,%d3
	jra .L200
.L209:
	mov3q.l #1,%d3
	jra .L200
.L201:
	move.l %d4,52(%sp)
	move.l %d2,44(%sp)
	movem.l (%sp),#1276
	lea fmt_s,%a1
	move.l %a1,48(%sp)
	lea (40,%sp),%sp
	jmp 1074365954
.L210:
	move.l #fmt_n,%d0
	jra .L205
.L195:
	move.l sfu_x+2136,%a1
	tst.l %a1
	jeq .L206
	move.l %d2,52(%sp)
	move.l %d4,48(%sp)
	movem.l (%sp),#1276
	move.l 36(%sp),%d1
	move.l %d1,44(%sp)
	lea (40,%sp),%sp
	jmp (%a1)
.L206:
	move.l #s_empty,%d3
	move.l #fmt_d,%d6
	move.l %a0,56(%sp)
	move.l %d3,52(%sp)
	move.l %d6,48(%sp)
	jra .L223
	.size	ptext, .-ptext
	.align	2
	.globl	sfu_p00_text
	.type	sfu_p00_text, @function
sfu_p00_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	clr.l -(%sp)
	clr.l -(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p00_text, .-sfu_p00_text
	.align	2
	.globl	sfu_p01_text
	.type	sfu_p01_text, @function
sfu_p01_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	mov3q.l #1,-(%sp)
	clr.l -(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p01_text, .-sfu_p01_text
	.align	2
	.globl	sfu_p02_text
	.type	sfu_p02_text, @function
sfu_p02_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	mov3q.l #2,-(%sp)
	clr.l -(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p02_text, .-sfu_p02_text
	.align	2
	.globl	sfu_p03_text
	.type	sfu_p03_text, @function
sfu_p03_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	mov3q.l #3,-(%sp)
	clr.l -(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p03_text, .-sfu_p03_text
	.align	2
	.globl	sfu_p10_text
	.type	sfu_p10_text, @function
sfu_p10_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	clr.l -(%sp)
	mov3q.l #1,-(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p10_text, .-sfu_p10_text
	.align	2
	.globl	sfu_p11_text
	.type	sfu_p11_text, @function
sfu_p11_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	mov3q.l #1,-(%sp)
	mov3q.l #1,-(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p11_text, .-sfu_p11_text
	.align	2
	.globl	sfu_p12_text
	.type	sfu_p12_text, @function
sfu_p12_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	mov3q.l #2,-(%sp)
	mov3q.l #1,-(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p12_text, .-sfu_p12_text
	.align	2
	.globl	sfu_p13_text
	.type	sfu_p13_text, @function
sfu_p13_text:
	move.l -66650100,%d0
	subq.l #8,%sp
	move.l %d0,4(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	mov3q.l #3,-(%sp)
	mov3q.l #1,-(%sp)
	jsr ptext
	clr.l -(%sp)
	move.l 28(%sp),-(%sp)
	move.l %d0,28(%sp)
	jsr timed
	move.l 28(%sp),%d0
	lea (36,%sp),%sp
	rts
	.size	sfu_p13_text, .-sfu_p13_text
	.align	2
	.type	set_rec, @function
set_rec:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	moveq #52,%d2
	move.l 12(%sp),%d0
	move.l %d0,%d1
	add.l #14,%d1
	muls.l %d2,%d1
	mov3q.l #1,%d3
	move.l %d1,%a0
	add.l #1075575064,%a0
	cmp.l %d0,%d3
	jge .L242
	move.l %d0,%d1
	mov3q.l #6,%d3
	subq.l #2,%d1
	divs.l %d3,%d1
	tst.l %d1
	jne .L243
	move.w #57,%a1
.L233:
	move.l %a1,(%a0)
	lea k_cidx,%a1
	mvz.b (%a1,%d0.l),%d2
	move.w #32512,%a1
	clr.l 8(%a0)
	move.l %d2,4(%a0)
	move.l %a1,12(%a0)
	lea k_word,%a1
	moveq #1,%d2
	mvz.b (%a1,%d0.l),%d3
	move.l %d3,%a1
	moveq #37,%d3
	cmp.l %a1,%d3
	jcc .L234
	clr.b %d2
.L234:
	mov3q.l #1,%d3
	cmp.l %d0,%d3
	slt %d3
	clr.l 16(%a0)
	mov3q.l #-1,24(%a0)
	mov3q.l #-1,28(%a0)
	clr.l 36(%a0)
	move.w %d3,%a1
	move.l %a1,%d3
	and.l %d3,%d2
	mov3q.l #1,%d3
	and.l %d2,%d3
	mov3q.l #-1,%d2
	move.l %d3,20(%a0)
	cmp.l %d1,%d2
	jne .L235
	tst.l %d0
	jeq .L236
	move.l #l_sfx2,%d3
	move.l %d3,40(%a0)
	move.l #s_sfx2,%d0
.L238:
	move.l (%sp)+,%d2
	move.l #s_empty,%d3
	move.l %d3,44(%a0)
	move.l %d0,48(%a0)
	move.l (%sp)+,%d3
	rts
.L242:
	move.w #53,%a1
	mov3q.l #-1,%d1
	jra .L233
.L243:
	move.w #56,%a1
	jra .L233
.L236:
	lea l_sfx1,%a1
	move.l %a1,1075575832
	move.l #s_sfx1,%d0
	jra .L238
.L235:
	subq.l #2,%d0
	mov3q.l #6,%d2
	rems.l %d2,%d3:%d0
	move.l %d3,%a1
	tst.l %d1
	jeq .L244
	move.l #l_fx2,%d0
.L239:
	move.l %d0,40(%a0)
	tst.l %a1
	jeq .L240
	mov3q.l #1,%d0
	cmp.l %a1,%d0
	jne .L241
	move.l #s_route,%d0
	jra .L238
.L244:
	move.l #l_fx1,%d0
	jra .L239
.L241:
	lea -10(%a1,%a1.l*4),%a1
	moveq #20,%d2
	muls.l %d2,%d1
	move.l %a1,%d0
	add.l %d1,%d0
	add.l #sfu_x+2092,%d0
	jra .L238
.L240:
	move.l #s_type,%d0
	jra .L238
	.size	set_rec, .-set_rec
	.align	2
	.type	set_bw_rec, @function
set_bw_rec:
	move.l %d2,-(%sp)
	moveq #52,%d2
	move.l 8(%sp),%d1
	move.l %d1,%d0
	addq.l #1,%d0
	muls.l %d2,%d0
	move.l %d0,%a0
	mov3q.l #1,%d0
	add.l #1075575064,%a0
	cmp.l %d1,%d0
	jlt .L250
	move.w #57,%a1
	moveq #29,%d0
.L246:
	move.l %d0,4(%a0)
	mov3q.l #1,%d0
	and.l %d1,%d0
	mvz.w #32512,%d2
	move.l %a1,(%a0)
	clr.l 8(%a0)
	move.l %d2,12(%a0)
	move.l %d0,%a1
	btst #0,%d1
	jeq .L251
	move.l %d2,%d0
.L247:
	move.l %d0,16(%a0)
	clr.l 20(%a0)
	mov3q.l #-1,24(%a0)
	mov3q.l #-1,28(%a0)
	clr.l 36(%a0)
	mov3q.l #1,%d2
	cmp.l %d1,%d2
	jlt .L252
	move.l #l_fx1,%d0
.L248:
	move.l %d0,40(%a0)
	move.l #s_empty,%d0
	move.l %d0,44(%a0)
	tst.l %a1
	jeq .L253
	move.l #s_wid,%d0
.L249:
	move.l %d0,48(%a0)
	move.l (%sp)+,%d2
	rts
.L250:
	move.w #56,%a1
	clr.l %d0
	jra .L246
.L251:
	clr.l %d0
	jra .L247
.L252:
	move.l #l_fx2,%d0
	jra .L248
.L253:
	move.l #s_base,%d0
	jra .L249
	.size	set_bw_rec, .-set_bw_rec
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
.L255:
	lea (%a0,%d0.l),%a2
	moveq #84,%d1
	move.l (%a2),(%a1,%a0.l)
	addq.l #4,%a0
	cmp.l %a0,%d1
	jne .L255
	move.l (%sp)+,%a2
	rts
	.size	copy_desc, .-copy_desc
	.align	2
	.type	set_look, @function
set_look:
	lea (-16,%sp),%sp
	move.l 24(%sp),%a1
	move.l 20(%sp),%a0
	move.l %a0,%d0
	movem.l #7172,(%sp)
	move.l 28(%sp),%d1
	add.l #14,%d0
	tst.l %a1
	jeq .L264
	mov3q.l #1,%d2
	cmp.l %d1,%d2
	jge .L265
	subq.l #1,%d1
	lsl.l #8,%d1
	move.l #1100634268,%a2
.L258:
	moveq #52,%d2
	muls.l %d0,%d2
	move.l #1075575076,%a4
	move.l %d2,%a3
	move.l %d1,(%a3,%a4.l)
	move.l %a0,%a3
	add.l #sfu_x,%a3
	mvz.b 2564(%a3),%d1
	cmp.l %d1,%a1
	jeq .L257
	moveq #84,%d1
	muls.l %d1,%d0
	move.l %d0,%a0
	add.l #1100630152,%a0
	move.l (%a2),(%a0)
	move.l 4(%a2),4(%a0)
	move.l 8(%a2),8(%a0)
	move.l 16(%a2),16(%a0)
	tst.l %a1
	jne .L260
	move.l 1100664640,%d0
.L261:
	move.w %a1,%d1
	move.l %d0,48(%a0)
	move.b %d1,2564(%a3)
.L257:
	movem.l (%sp),#7172
	lea (16,%sp),%sp
	rts
.L264:
	mvz.w #32512,%d1
	move.l #1100664592,%a2
	jra .L258
.L265:
	mvz.w #256,%d1
	move.l #1100634268,%a2
	jra .L258
.L260:
	mov3q.l #2,%d2
	cmp.l %a1,%d2
	jne .L262
	move.l 1100633980,%d0
	jra .L261
.L262:
	mov3q.l #3,%d0
	cmp.l %a1,%d0
	jne .L263
	move.l 1100637004,%d0
	jra .L261
.L263:
	move.l #sfu_draw,%d0
	jra .L261
	.size	set_look, .-set_look
	.align	2
	.type	restore_recs, @function
restore_recs:
	lea (-40,%sp),%sp
	movem.l #7420,(%sp)
	move.l 44(%sp),%d2
	move.w %d2,%d6
	muls.w #6,%d6
	move.l %d6,%d0
	addq.l #2,%d0
	move.l %d0,36(%sp)
	btst #0,%d2
	jeq .L267
	move.l #sfu_type2_text,%d7
.L268:
	move.w %d2,%d4
	mvz.w %d2,%d3
	clr.l %d5
	lea set_rec,%a4
	move.l #1100631360,%a3
	move.l %d3,%d0
	lsl.l #4,%d0
	mulu.w #6,%d4
	move.l %d0,%a2
	add.l #ptexts,%a2
	addq.l #2,%d4
.L271:
	move.l %d4,-(%sp)
	jsr (%a4)
	addq.l #4,%sp
	tst.l %d5
	jeq .L274
	mov3q.l #1,%d0
	cmp.l %d5,%d0
	jeq .L270
	move.l -8(%a2),%d0
.L269:
	moveq #84,%d1
	addq.l #1,%d5
	muls.l %d4,%d1
	addq.l #1,%d4
	addq.l #4,%a2
	move.l %d0,(%a3,%d1.l)
	mov3q.l #6,%d0
	cmp.l %d5,%d0
	jne .L271
	mvs.w %d2,%d4
	mov3q.l #2,-(%sp)
	mov3q.l #1,-(%sp)
	move.l 44(%sp),-(%sp)
	add.l %d4,%d4
	lea set_look,%a2
	addq.l #1,%d2
	jsr (%a2)
	mov3q.l #2,-(%sp)
	mov3q.l #3,-(%sp)
	mulu.w #40,%d2
	move.l %d6,%a0
	pea 3(%a0)
	jsr (%a2)
	lea set_bw_rec,%a2
	move.l %d4,-(%sp)
	jsr (%a2)
	move.l %d4,%a0
	pea 1(%a0)
	jsr (%a2)
	lea (32,%sp),%sp
	move.l %d3,%d0
	move.l %d2,%a0
	add.l %d0,%d0
	lsl.l #2,%d3
	add.l #sfu_pages+8,%a0
	clr.l %d1
	subq.l #5,%d0
	add.l #21,%d3
.L273:
	mov3q.l #5,%d2
	cmp.l %d1,%d2
	jlt .L275
	move.l %d3,%a1
	add.l %d0,%a1
.L272:
	move.l %a1,(%a0)+
	moveq #8,%d2
	addq.l #1,%d1
	addq.l #1,%d0
	cmp.l %d1,%d2
	jne .L273
	movem.l (%sp),#7420
	lea (40,%sp),%sp
	rts
.L267:
	move.l #sfu_type1_text,%d7
	jra .L268
.L270:
	move.l #sfu_route_text,%d0
	jra .L269
.L274:
	move.l %d7,%d0
	jra .L269
.L275:
	move.l %d0,%a1
	jra .L272
	.size	restore_recs, .-restore_recs
	.align	2
	.globl	sfu_draw
	.type	sfu_draw, @function
sfu_draw:
	move.l -66650100,%d1
	lea (-40,%sp),%sp
	movem.l #16396,(%sp)
	move.l 44(%sp),%d0
	add.l #-1100630188,%d0
	move.l %d1,12(%sp)
	moveq #84,%d3
	move.l %d0,%d1
	divu.l %d3,%d1
	clr.b %d2
	move.l 48(%sp),%a0
	moveq #126,%d3
	lea (16,%sp),%a6
	move.l %d1,%a1
	lea (-334,%a1),%a1
	move.b %d2,16(%sp)
	cmp.l %a1,%d3
	jcs .L279
	moveq #84,%d0
	muls.l %d0,%d1
	move.l %a6,-(%sp)
	move.l %a0,-(%sp)
	add.l #1100630172,%d1
	move.l %d1,-(%sp)
	jsr xname
.L285:
	lea (12,%sp),%sp
.L280:
	clr.b %d0
	move.b %d0,24(%sp)
	tst.b 16(%sp)
	jeq .L284
	move.l %a6,%d2
.L283:
	move.l #1098791068,-(%sp)
	jsr 1074207612
	move.l %a6,-(%sp)
	pea fmt_s
	move.l %d2,-(%sp)
	clr.l -(%sp)
	mov3q.l #1,-(%sp)
	move.l 84(%sp),%d1
	subq.l #2,%d1
	move.l %d1,-(%sp)
	move.l 84(%sp),-(%sp)
	move.l %d0,-(%sp)
	move.l 88(%sp),-(%sp)
	jsr 1074205920
	lea (36,%sp),%sp
	clr.l (%sp)
	move.l 16(%sp),-(%sp)
	jsr timed
	movem.l 8(%sp),#16396
	clr.l %d0
	lea (48,%sp),%sp
	rts
.L279:
	add.l #-16,%d1
	moveq #11,%d2
	cmp.l %d1,%d2
	jcs .L280
	mov3q.l #6,%d3
	rems.l %d3,%d2:%d1
	cmp.l #1847,%d0
	shi %d0
	move.l %d2,%a1
	mvs.b %d0,%d0
	neg.l %d0
	tst.l %d2
	jne .L281
	move.l %a6,-(%sp)
	move.l %a0,-(%sp)
	move.l %d0,-(%sp)
	jsr type_text
	jra .L285
.L281:
	mov3q.l #1,%d3
	cmp.l %d2,%d3
	jne .L282
	move.l %a6,-(%sp)
	move.l %a0,-(%sp)
	clr.l -(%sp)
	jsr sfu_route_text
	jra .L285
.L282:
	move.l %a6,-(%sp)
	move.l %a0,-(%sp)
	clr.l -(%sp)
	pea -2(%a1)
	move.l %d0,-(%sp)
	jsr ptext
	lea (20,%sp),%sp
	jra .L280
.L284:
	move.l #s_wide,%d2
	jra .L283
	.size	sfu_draw, .-sfu_draw
	.align	2
	.type	top_page, @function
top_page:
	lea (-16,%sp),%sp
	movem.l #1052,(%sp)
	move.l sfu_p+4308,%d3
	move.l 20(%sp),%a1
	tst.l %d3
	jeq .L287
	move.l 28(%a1),%a0
	moveq #16,%d4
	clr.l %d2
	clr.l %d0
	lea (20,%a1),%a1
.L288:
	tst.l %a0
	jeq .L295
	cmp.l %a0,%a1
	jeq .L295
	move.l 8(%a0),%a2
	tst.l %a2
	jne .L289
.L287:
	clr.l %d0
.L286:
	movem.l (%sp),#1052
	lea (16,%sp),%sp
	rts
.L289:
	move.l (%a2),%d1
	tst.l %d0
	jeq .L291
	cmp.l #1075718412,%d1
	jeq .L293
	cmp.l #1075712228,%d1
	jeq .L293
	cmp.l #1075719596,%d1
	jeq .L293
	cmp.l #1075717140,%d1
	jne .L287
.L293:
	move.l (%a0),%a0
	subq.l #1,%d4
	tst.l %d4
	jne .L288
.L295:
	tst.l %d0
	jeq .L286
	tst.l %d2
	jeq .L298
	move.l sfu_p+4312,%a0
	clr.l -(%sp)
	move.l %d3,-(%sp)
	move.l 156(%a0),%a0
	jsr (%a0)
	addq.l #8,%sp
	moveq #16,%d1
	cmp.l %d0,%d1
	jne .L299
.L298:
	move.l %d2,%d0
	jra .L286
.L291:
	cmp.l #1076055292,%d1
	jeq .L300
	cmp.l %d3,%a2
	jne .L293
	cmp.l sfu_p+4312.l,%d1
	seq %d1
	mvs.b %d1,%d1
	neg.l %d1
	or.l %d1,%d2
	jra .L293
.L300:
	mov3q.l #1,%d0
	jra .L293
.L299:
	moveq #22,%d1
	cmp.l %d0,%d1
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	add.l %d0,%d0
	jra .L286
	.size	top_page, .-top_page
	.align	2
	.type	retitle, @function
retitle:
	link.w %fp,#-8
	move.l %a2,-(%sp)
	move.l 8(%fp),%a2
	clr.l -4(%fp)
	move.l (%a2),%a0
	move.l %a2,-(%sp)
	move.l 76(%a0),%a0
	jsr (%a0)
	pea -5(%fp)
	move.l %d0,-(%sp)
	pea -4(%fp)
	jsr 1075563852
	pea -4(%fp)
	move.l 108(%a2),-(%sp)
	jsr 1073962984
	pea -4(%fp)
	jsr 1075557020
	lea (28,%sp),%sp
	move.l -12(%fp),%a2
	addq.l #1,sfu_p+4304
	unlk %fp
	rts
	.size	retitle, .-retitle
	.align	2
	.type	sfx_relabel, @function
sfx_relabel:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%a0
	clr.l %d0
	clr.l %d1
.L333:
	moveq #41,%d3
	mvz.b (%a0),%d2
	cmp.l %d2,%d3
	jne .L328
	move.b 1(%a0),%d2
	moveq #11,%d3
	move.w %d2,%a1
	mvz.b %d2,%d2
	cmp.l %d2,%d3
	jcs .L328
	move.b 19(%sp),(%a0)
	moveq #71,%d2
	cmp.l %d1,%d2
	jeq .L331
	mvz.b 66(%a0),%d2
	cmp.l #128,%d2
	jne .L331
	mvz.b 67(%a0),%d2
	cmp.l #128,%d2
	jne .L331
	move.w %a1,%d3
	move.b 23(%sp),66(%a0)
	addq.l #1,%d1
	lea (66,%a0),%a0
	move.b %d3,1(%a0)
.L331:
	addq.l #1,%d0
.L328:
	addq.l #1,%d1
	lea (66,%a0),%a0
	moveq #72,%d2
	cmp.l %d1,%d2
	jne .L333
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
	.size	sfx_relabel, .-sfx_relabel
	.align	2
	.type	nl_say, @function
nl_say:
	move.l sfu_st+1126,%d1
	move.l %d2,-(%sp)
	move.l 8(%sp),%a0
	move.l %a0,%d0
	btst %d0,%d1
	jne .L335
	move.l %a0,%d2
	mov3q.l #1,%d0
	lea (15,%sp),%a0
	lsl.l %d2,%d0
	move.b (%a0),sfu_st+1124
	or.l %d1,%d0
	move.l %d0,sfu_st+1126
.L335:
	move.l (%sp)+,%d2
	rts
	.size	nl_say, .-nl_say
	.align	2
	.type	rd, @function
rd:
	lea (-20,%sp),%sp
	movem.l #3100,(%sp)
	move.l 28(%sp),%d0
	moveq #13,%d2
	move.l %d0,%d1
	add.l #-14,%d1
	move.l 24(%sp),%a0
	cmp.l %d1,%d2
	jcs .L338
	lea k_word,%a1
	mvz.b (%a1,%d1.l),%d3
	moveq #37,%d1
	cmp.l %d3,%d1
	jcs .L341
.L338:
	movem.l (%sp),#3100
	move.l %d0,28(%sp)
	move.l %a0,24(%sp)
	lea (20,%sp),%sp
	jmp 1074433680
.L341:
	move.l 20(%a0),%a0
	lea (f.1),%a3
	lea core_store_get,%a2
	move.l (%a0),%a1
	move.l %a0,-(%sp)
	move.l 40(%a1),%a0
	jsr (%a0)
	clr.l -(%sp)
	move.l %d0,%d4
	add.l #-1866,%d4
	move.l %d4,-(%sp)
	move.l %d3,%d0
	add.l #-38,%d0
	move.l (%a3,%d0.l*4),-(%sp)
	jsr (%a2)
	clr.l -(%sp)
	move.l %d4,-(%sp)
	add.l #-34,%d3
	move.l %d0,%d2
	move.l (%a3,%d3.l*4),-(%sp)
	jsr (%a2)
	lsl.l #8,%d2
	add.l %d0,%d0
	or.l %d2,%d0
	movem.l 28(%sp),#3100
	lea (48,%sp),%sp
	rts
	.size	rd, .-rd
	.align	2
	.type	core_ids, @function
core_ids:
	lea (-24,%sp),%sp
	movem.l #15372,(%sp)
	lea sfu_lp,%a2
	clr.l %d2
	lea lp_rec,%a5
	lea core_lock_code,%a3
	lea sfu_codes,%a4
.L345:
	mvz.b (%a5,%d2.l),%d0
	mov3q.l #1,%d1
	mov3q.l #7,%d3
	cmp.l %d0,%d3
	jcs .L344
	clr.l %d1
.L344:
	add.l #sfu_p,%d1
	move.l %d1,%a0
	tst.b 4240(%a0)
	jne .L346
	add.l #14,%d0
.L343:
	move.l %d0,4(%a2)
	move.l (%a2),-(%sp)
	jsr (%a3)
	lea (24,%a2),%a2
	addq.l #4,%sp
	move.b %d0,(%a4,%d2.l)
	addq.l #1,%d2
	moveq #8,%d0
	cmp.l %d2,%d0
	jne .L345
	pea sc_sfx1
	jsr (%a3)
	pea sc_sfx2
	move.b %d0,sfu_codes+8
	jsr (%a3)
	movem.l 8(%sp),#15372
	move.b %d0,sfu_codes+9
	lea (32,%sp),%sp
	rts
.L346:
	clr.l %d0
	jra .L343
	.size	core_ids, .-core_ids
	.text
.LC0:
	.string	"ON"
.LC1:
	.string	"OFF"
	.text
	.align	2
	.type	relabel, @function
relabel:
	lea (-104,%sp),%sp
	movem.l #31996,(%sp)
	lea sfu_x+2088,%a0
	clr.l %d2
	lea sfu_p+4240,%a2
	move.l %a0,52(%sp)
	move.l #sfu_pages+44,%d3
	lea sfu_p+4668,%a6
	move.l %a2,%a3
	move.l %a0,%a4
	lea lab_of,%a5
.L361:
	mvz.b (%a4)+,%d4
	move.l %d4,-(%sp)
	jsr (%a5)
	addq.l #4,%sp
	tst.l %d0
	jne .L349
.L351:
	clr.b %d1
	moveq #1,%d0
.L350:
	move.b %d1,4(%a3)
	move.b (%a3),%d1
	move.b %d0,2(%a3)
	tst.b %d1
	jeq .L352
	mvz.b %d0,%d0
	mvz.b %d1,%d1
	cmp.l %d0,%d1
	jcc .L353
	mvz.b 1(%a4),%d0
	cmp.l %d4,%d0
	jeq .L354
.L353:
	clr.b (%a3)
	jsr core_ids
	move.l %d2,-(%sp)
	jsr restore_recs
	move.b sfu_p+4724,%d1
	addq.l #1,sfu_p+4300
	addq.l #4,%sp
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	or.l %d1,%d0
	move.b %d0,sfu_p+4724
.L352:
	mvz.b 2(%a3),%d0
	lsr.l #1,%d0
	jeq .L355
.L354:
	tst.l %d2
	jeq .L406
	move.l #n_fx2,%d4
.L356:
	move.l %a6,%a1
	sub.l %a0,%a0
.L357:
	move.b (%a0,%d4.l),%d0
	move.l %a0,%d1
	addq.l #1,%d1
	tst.b %d0
	jne .L358
	move.b #32,(%a1)
	moveq #47,%d4
	clr.b %d5
	move.b (%a3),%d0
	add.l #49,%d0
	move.b %d0,(%a6,%d1.l)
	move.b %d4,2(%a6,%a0.l)
	move.b 2(%a3),%d0
	move.b %d5,4(%a6,%a0.l)
	add.l #48,%d0
	move.b %d0,3(%a6,%a0.l)
	move.l %d3,%a0
	move.l %a6,(%a0)
.L359:
	addq.l #1,%a3
	lea (16,%a6),%a6
	add.l #40,%d3
	subq.l #1,%d2
	tst.l %d2
	jne .L408
	lea sfu_x+2460,%a0
	moveq #18,%d1
	lea sfu_p+4396,%a1
	clr.l %d7
	lea sfu_p+4316,%a6
	move.l %a0,64(%sp)
	move.l %a1,76(%sp)
	move.l %a6,72(%sp)
	clr.l 68(%sp)
	clr.l 60(%sp)
	move.l %d1,56(%sp)
.L404:
	move.l 52(%sp),%a0
	addq.l #1,52(%sp)
	mvz.b (%a0)+,%d0
	move.l %d0,-(%sp)
	jsr lab_of
	addq.l #4,%sp
	move.l #-1057222719,%d1
	move.l %d0,%a3
	sub.l #sfu_x,%d0
	asr.l #1,%d0
	muls.l %d1,%d0
	mov3q.l #1,%d1
	lsl.l %d0,%d1
	move.l %d1,88(%sp)
	tst.l %d7
	jeq .L362
	lea l_fx2,%a0
	move.l %a0,80(%sp)
.L363:
	sub.l %d7,%d0
	moveq #68,%d1
	moveq #48,%d3
	muls.l %d0,%d1
	muls.l %d7,%d3
	move.l 68(%sp),%a4
	clr.l %d2
	move.l 56(%sp),%d6
	add.l #sfu_x+7796,%a4
	move.l 60(%sp),%a5
	add.l #-14,%d6
	add.l #sfu_x+2092,%a5
	move.l %d1,92(%sp)
	move.l %d3,100(%sp)
.L388:
	clr.b (%a4)
	tst.l %a3
	jeq .L364
	sub.l %a0,%a0
	move.w %d2,%d0
	mulu.w #5,%d0
	lea (%a3,%d0.l),%a1
.L365:
	move.b 2(%a1,%a0.l),%d0
	jeq .L366
	move.b %d0,(%a5,%a0.l)
	addq.l #1,%a0
	mov3q.l #4,%d4
	cmp.l %a0,%d4
	jne .L365
.L366:
	clr.b %d5
	move.b %d5,(%a5,%a0.l)
	mvz.w sfu_x+7794,%d0
	and.l 88(%sp),%d0
	tst.l %d0
	jeq .L368
	move.l 92(%sp),%a1
	sub.l %a0,%a0
	lea (-1090,%a1),%a1
	add.l %a4,%a1
.L369:
	move.b (%a1,%a0.l),%d0
	move.b %d0,(%a4,%a0.l)
	jeq .L368
	addq.l #1,%a0
	moveq #17,%d0
	cmp.l %a0,%d0
	jne .L369
.L368:
	moveq #12,%d1
	clr.l %d4
	muls.l %d2,%d1
	lea (22,%a3),%a1
	clr.l %d0
	sub.l %a0,%a0
	add.l 100(%sp),%d1
	add.l #sfu_x,%d1
.L370:
	mvz.b 1(%a3),%d3
	cmp.l %d3,%a0
	jge .L372
	moveq #12,%d3
	cmp.l %a0,%d3
	jne .L373
.L372:
	tst.l %d4
	jeq .L448
	mov3q.l #1,%d5
	cmp.l %d0,%d5
	jge .L448
.L374:
	clr.b %d1
	move.l 64(%sp),%a0
	move.l %a2,96(%sp)
	move.b %d1,16(%a4)
	move.b %d0,(%a0,%d2.l)
	tst.b (%a2)
	jne .L376
	tst.b (%a4)
	jeq .L410
	move.l %a4,%d1
.L377:
	moveq #52,%d3
	muls.l %d6,%d3
	move.l #1075575832,%a1
	move.l %d1,(%a1,%d3.l)
	tst.l %d0
	jeq .L411
	mov3q.l #2,%d1
	cmp.l %d0,%d1
	jne .L412
	lea (22,%a3),%a1
	clr.l %d1
	mvz.b 1(%a3),%d3
	sub.l %a0,%a0
	move.l %d3,84(%sp)
.L379:
	cmp.l 84(%sp),%a0
	jge .L386
	moveq #12,%d4
	cmp.l %a0,%d4
	jne .L387
.L386:
	mov3q.l #2,%d5
	cmp.l %d1,%d5
	seq %d1
	mvs.b %d1,%d1
	neg.l %d1
	jra .L384
.L408:
	mov3q.l #1,%d2
	jra .L361
.L349:
	sub.l #sfu_x,%d0
	jmi .L351
	mov3q.l #1,%d1
	cmp.l 1094562388.l,%d1
	jne .L351
	asr.l #1,%d0
	move.l #-1057222719,%d5
	muls.l %d5,%d0
	mov3q.l #4,%d5
	move.l %d0,%a0
	add.l #sfu_p,%a0
	move.b 4224(%a0),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d5
	jcc .L351
	subq.l #4,%d0
	move.b %d0,%d1
	mvz.b %d0,%d0
	moveq #8,%d5
	cmp.l %d0,%d5
	scc %d0
	addq.l #3,%d0
	jra .L350
.L406:
	move.l #n_fx1,%d4
	jra .L356
.L358:
	move.b %d0,(%a1)+
	move.l %d1,%a0
	jra .L357
.L355:
	tst.l %d2
	jeq .L407
	move.l #n_fx2,%d0
.L360:
	move.l %d3,%a1
	move.l %d0,(%a1)
	jra .L359
.L407:
	move.l #n_fx1,%d0
	jra .L360
.L419:
	mov3q.l #1,%d7
	jra .L404
.L362:
	lea l_fx1,%a1
	move.l %a1,80(%sp)
	jra .L363
.L373:
	move.b (%a1),%d3
	mov3q.l #3,%d5
	and.l %d3,%d5
	cmp.l %d5,%d2
	jne .L371
	moveq #8,%d5
	and.l %d5,%d3
	move.l %d1,%a6
	add.l %d0,%a6
	move.b 1(%a1),2468(%a6)
	addq.l #1,%d0
	or.l %d3,%d4
.L371:
	addq.l #1,%a0
	lea (9,%a1),%a1
	jra .L370
.L364:
	clr.b %d4
	move.l %d2,%d0
	add.l #50,%d0
	move.b #80,(%a5)
	move.b %d0,1(%a5)
	move.b %d4,2(%a5)
.L448:
	clr.l %d0
	jra .L374
.L410:
	move.l 80(%sp),%d1
	jra .L377
.L387:
	move.b (%a1),%d3
	mov3q.l #3,%d4
	and.l %d4,%d3
	cmp.l %d3,%d2
	jne .L380
	lea (3,%a1),%a6
	move.l %a6,48(%sp)
	tst.l %d1
	jeq .L413
	lea .LC0,%a6
.L449:
	move.l %a6,44(%sp)
	clr.l %d5
.L383:
	move.l 44(%sp),%a6
	move.b (%a6,%d5.l),%d4
	move.l 48(%sp),%a6
	move.b (%a6,%d5.l),%d3
	tst.b %d4
	jeq .L382
	mvs.b %d4,%d4
	mvs.b %d3,%d3
	addq.l #1,%d5
	cmp.l %d4,%d3
	jeq .L383
.L385:
	clr.l %d1
.L384:
	addq.l #1,%d1
.L378:
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	move.l %d6,-(%sp)
	jsr set_look
	lea (12,%sp),%sp
.L376:
	addq.l #1,%d2
	lea (17,%a4),%a4
	addq.l #1,%d6
	addq.l #5,%a5
	mov3q.l #4,%d0
	cmp.l %d2,%d0
	jne .L388
	move.l 52(%sp),%a0
	addq.l #1,%a2
	move.l 96(%sp),%a1
	move.b -1(%a0),%d0
	move.b %d0,1(%a0)
	tst.b (%a1)
	jeq .L389
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	jsr lab_of
	addq.l #4,%sp
	tst.l %d0
	jeq .L414
	sub.l #sfu_x,%d0
	move.l %d0,%d1
	asr.l #1,%d1
	move.l #-1057222719,%d2
	muls.l %d2,%d1
	tst.l %d0
	jlt .L415
	mvz.w sfu_x+7794,%d4
	mov3q.l #1,%d3
	asr.l %d1,%d4
	and.l %d4,%d3
	move.l %d3,96(%sp)
.L390:
	move.l %d7,%d0
	move.l %d7,%d3
	lsl.l #5,%d0
	mvz.w #204,%d5
	moveq #60,%d4
	clr.l %d6
	add.l %d3,%d3
	muls.l %d1,%d4
	muls.l %d1,%d5
	move.l 72(%sp),%a3
	move.l 76(%sp),%a4
	move.l %d0,%a5
	move.l %d7,%d0
	lsl.l #2,%d0
	move.l %d4,84(%sp)
	subq.l #5,%d3
	move.l %d5,88(%sp)
	add.l #sfu_pages,%a5
	add.l #21,%d0
	move.l %d0,92(%sp)
.L403:
	mov3q.l #5,%d0
	cmp.l %d6,%d0
	jlt .L416
	move.l 92(%sp),%d5
	add.l %d3,%d5
.L391:
	move.l %d5,48(%sp)
	mvz.b -1(%a2),%d1
	clr.b (%a4)
	clr.b (%a3)
	subq.l #1,%d1
	lsl.l #3,%d1
	move.l %d1,%d2
	add.l %d6,%d2
	move.w %d5,%d1
	mulu.w #52,%d1
	move.l %d1,%a0
	add.l #1075575064,%a0
	tst.l 96(%sp)
	jeq .L392
	mvz.b 3(%a2),%d1
	cmp.l %d2,%d1
	jle .L393
	move.l %d2,%a1
	lea (%a1,%d2.l*4),%a6
	sub.l %a1,%a1
	add.l 84(%sp),%a6
	add.l #sfu_p,%a6
.L394:
	move.b (%a6,%a1.l),%d1
	jeq .L395
	move.b %d1,(%a3,%a1.l)
	addq.l #1,%a1
	mov3q.l #4,%d0
	cmp.l %a1,%d0
	jne .L394
.L395:
	clr.b %d1
	move.b %d1,(%a3,%a1.l)
	move.l %d2,%d1
	sub.l %a1,%a1
	lsl.l #4,%d1
	move.l %d1,%a6
	add.l %d2,%a6
	add.l 88(%sp),%a6
	add.l #sfu_p+960,%a6
.L397:
	move.b (%a6,%a1.l),%d1
	jeq .L398
	move.b %d1,(%a4,%a1.l)
	addq.l #1,%a1
	moveq #16,%d4
	cmp.l %a1,%d4
	jne .L397
.L398:
	clr.b %d0
	move.b %d0,(%a4,%a1.l)
.L392:
	mvz.b 3(%a2),%d1
	cmp.l %d2,%d1
	jle .L393
	tst.b (%a3)
	jne .L393
	move.l %d2,%a1
	addq.l #5,%a1
	move.l %a1,%d1
	moveq #10,%d4
	rems.l %d4,%d0:%d1
	divs.l %d4,%d1
	move.b #80,(%a3)
	add.l #48,%d1
	move.b %d1,1(%a3)
	move.l %d0,%d1
	add.l #48,%d1
	move.b %d1,2(%a3)
	clr.b %d1
	move.b %d1,3(%a3)
.L393:
	move.l %a3,48(%a0)
	tst.b (%a4)
	jeq .L417
	move.l %a4,%d1
.L400:
	mvz.w #32512,%d4
	move.l %d1,40(%a0)
	clr.l 16(%a0)
	mov3q.l #5,%d0
	move.l %d4,12(%a0)
	cmp.l %d6,%d0
	jlt .L401
	clr.l -(%sp)
	move.l %d5,%a0
	clr.l -(%sp)
	mulu.w #84,%d5
	pea -14(%a0)
	jsr set_look
	lea sfu_x+2136,%a6
	lea (12,%sp),%sp
	move.l #1100630184,%a1
	move.l (%a6),(%a1,%d5.l)
.L401:
	mvz.b 3(%a2),%d1
	cmp.l %d2,%d1
	jgt .L402
	clr.l 48(%sp)
.L402:
	move.l 48(%sp),%d0
	addq.l #1,%d6
	lea (17,%a4),%a4
	addq.l #5,%a3
	moveq #8,%d1
	move.l %d0,68(%a5,%d3.l*4)
	addq.l #1,%d3
	cmp.l %d6,%d1
	jne .L403
.L389:
	mvz.w #136,%d4
	moveq #20,%d2
	moveq #68,%d3
	moveq #40,%d5
	subq.l #1,%d7
	addq.l #4,64(%sp)
	addq.l #6,56(%sp)
	add.l %d2,60(%sp)
	add.l %d3,68(%sp)
	add.l %d4,76(%sp)
	add.l %d5,72(%sp)
	tst.l %d7
	jne .L419
	movem.l (%sp),#31996
	addq.l #1,sfu_x+2160
	lea (104,%sp),%sp
	rts
.L413:
	lea .LC1,%a6
	jra .L449
.L382:
	tst.b %d3
	jne .L385
	addq.l #1,%d1
	mov3q.l #2,%d3
	cmp.l %d1,%d3
	jlt .L385
.L380:
	addq.l #1,%a0
	lea (9,%a1),%a1
	jra .L379
.L411:
	clr.l %d1
	jra .L378
.L412:
	mov3q.l #1,%d1
	jra .L378
.L414:
	mov3q.l #-1,%d1
.L415:
	clr.l 96(%sp)
	jra .L390
.L416:
	move.l %d3,%d5
	jra .L391
.L417:
	move.l 80(%sp),%d1
	jra .L400
	.size	relabel, .-relabel
	.align	2
	.type	pad_held, @function
pad_held:
	move.l sfu_p+4308,%a0
	tst.l %a0
	jne .L451
.L454:
	move.l sfu_st+1112,%a0
	tst.l %a0
	jne .L452
.L455:
	clr.l %d0
.L450:
	rts
.L451:
	move.l sfu_p+4312,%d0
	cmp.l (%a0),%d0
	jne .L454
	move.l %a0,-(%sp)
	jsr core_held_kind
	addq.l #4,%sp
	tst.l %d0
	jeq .L454
	jra .L450
.L452:
	move.l sfu_st+1116,%d0
	cmp.l (%a0),%d0
	jne .L455
	move.l %a0,-(%sp)
	jsr core_held_kind
	addq.l #4,%sp
	jra .L450
	.size	pad_held, .-pad_held
	.align	2
	.type	pq, @function
pq:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	moveq #11,%d2
	move.l 12(%sp),%d0
	move.l %d0,%d1
	add.l #-16,%d1
	cmp.l %d1,%d2
	jcs .L460
	moveq #21,%d3
	mov3q.l #6,%d2
	cmp.l %d0,%d3
	slt %d0
	mvs.b %d0,%d0
	neg.l %d0
	move.l %d0,%a0
	move.l %d1,%d0
	rems.l %d2,%d3:%d0
	move.l %d3,%d1
.L461:
	move.l 16(%sp),%a1
	move.l %a0,(%a1)
	tst.l sfu_st+1034
	jeq .L464
	add.l #sfu_p,%a0
	move.b 4240(%a0),%d0
	jeq .L464
	mvz.b %d0,%d0
	subq.l #1,%d0
	lsl.l #3,%d0
	add.l %d1,%d0
	mvz.b 4244(%a0),%d1
	cmp.l %d1,%d0
	jlt .L459
	moveq #-2,%d0
	jra .L459
.L460:
	subq.l #1,%d0
	mov3q.l #3,%d1
	cmp.l %d0,%d1
	jcc .L462
.L464:
	mov3q.l #-1,%d0
.L459:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L462:
	move.l %d0,%d2
	mov3q.l #1,%d3
	and.l %d3,%d0
	asr.l #1,%d2
	move.l %d2,%a0
	move.l %d0,%d1
	addq.l #6,%d1
	jra .L461
	.size	pq, .-pq
	.align	2
	.type	sfu_ctext, @function
sfu_ctext:
	link.w %fp,#-20
	moveq #13,%d0
	movem.l #1036,(%sp)
	move.l 8(%fp),%a2
	move.l 4(%a2),%d2
	move.l %d2,%a0
	lea (-14,%a0),%a0
	move.l %a0,-8(%fp)
	cmp.l %a0,%d0
	jcc .L470
.L472:
	clr.l %d0
.L469:
	movem.l -20(%fp),#1036
	unlk %fp
	rts
.L470:
	move.l -8(%fp),%d1
	moveq #37,%d3
	lea k_word,%a0
	mvz.b (%a0,%d1.l),%d0
	cmp.l %d0,%d3
	jcc .L472
	tst.l sfu_st+1034
	jeq .L472
	pea -4(%fp)
	move.l %d2,-(%sp)
	jsr pq
	addq.l #8,%sp
	addq.l #1,%d0
	tst.l %d0
	jne .L472
	mov3q.l #7,%d3
	cmp.l -8(%fp),%d3
	slt %d0
	add.l #-16,%d2
	mov3q.l #6,%d3
	rems.l %d3,%d1:%d2
	mvs.b %d0,%d0
	move.l 12(%a2),-(%sp)
	move.l 8(%a2),-(%sp)
	move.l (%a2),-(%sp)
	neg.l %d0
	move.l %d1,%a0
	lea -2(%a0,%d0.l*4),%a1
	lea ptexts,%a0
	move.l (%a0,%a1.l*4),%a0
	jsr (%a0)
	lea (12,%sp),%sp
	mov3q.l #1,%d0
	jra .L469
	.size	sfu_ctext, .-sfu_ctext
	.align	2
	.type	held_entry, @function
held_entry:
	move.l %d3,-(%sp)
	move.l sfu_st+1034,%d0
	move.l %d2,-(%sp)
	move.l 12(%sp),%a0
	move.l 16(%sp),%d1
	move.l 20(%sp),%d3
	tst.l %d0
	jeq .L473
	tst.l %a0
	jne .L475
.L476:
	clr.l %d0
.L473:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L475:
	tst.l %d1
	jeq .L476
	lea sfu_lp+4,%a1
	clr.l %d0
.L477:
	cmp.l (%a1),%d1
	jne .L478
	mov3q.l #7,%d1
	cmp.l %d0,%d1
	jge .L482
	moveq #11,%d1
	cmp.l %d3,%d1
	jcs .L476
.L480:
	lea sfu_codes,%a1
	mvz.b (%a1,%d0.l),%d2
	moveq #41,%d0
	cmp.l %d2,%d0
	jge .L476
	move.l (%a0),%a1
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	move.l %a0,-(%sp)
	move.l 28(%a1),%a0
	jsr (%a0)
	lea (12,%sp),%sp
	tst.b %d0
	jeq .L476
	move.l %d2,%d0
	lsl.l #8,%d0
	or.l %d3,%d0
	jra .L473
.L478:
	addq.l #1,%d0
	lea (24,%a1),%a1
	moveq #10,%d2
	cmp.l %d0,%d2
	jne .L477
	jra .L476
.L482:
	moveq #12,%d3
	jra .L480
	.size	held_entry, .-held_entry
	.align	2
	.type	our_entry, @function
our_entry:
	move.l %a2,-(%sp)
	moveq #12,%d0
	move.l %d2,-(%sp)
	move.l 12(%sp),%d1
	move.l 16(%sp),%a1
	cmp.l %d1,%d0
	jcs .L498
	moveq #41,%d2
	cmp.l %a1,%d2
	jlt .L499
.L498:
	clr.l %d0
.L497:
	move.l (%sp)+,%d2
	move.l (%sp)+,%a2
	rts
.L499:
	tst.l sfu_st+1034
	jeq .L498
	moveq #12,%d2
	cmp.l %d1,%d2
	sne %d0
	seq %d1
	mvs.b %d0,%d0
	neg.l %d1
	neg.l %d0
	lsl.l #3,%d0
	tst.b %d1
	jeq .L501
	move.w #8,%a0
.L502:
	lea sfu_codes,%a2
.L503:
	cmp.l %d0,%a0
	jeq .L498
	move.b (%a2,%d0.l),%d1
	addq.l #1,%d0
	mvz.b %d1,%d1
	cmp.l %a1,%d1
	jne .L503
	jra .L497
.L501:
	move.w #10,%a0
	jra .L502
	.size	our_entry, .-our_entry
	.align	2
	.type	kitsig, @function
kitsig:
	lea (-16,%sp),%sp
	movem.l #7172,(%sp)
	tst.l sfu_x+2132
	jeq .L508
	move.w 22(%sp),%d1
	sub.l %a2,%a2
	clr.l %d0
	lea rd,%a4
	mulu.w #6,%d1
	move.l %d1,%a3
	lea (16,%a3),%a3
.L507:
	pea (%a3,%a2.l)
	move.l #-1640531535,%d2
	muls.l %d0,%d2
	move.l sfu_x+2132,-(%sp)
	jsr (%a4)
	addq.l #1,%a2
	addq.l #8,%sp
	mov3q.l #6,%d1
	add.l %d2,%d0
	cmp.l %a2,%d1
	jne .L507
.L505:
	movem.l (%sp),#7172
	lea (16,%sp),%sp
	rts
.L508:
	clr.l %d0
	jra .L505
	.size	kitsig, .-kitsig
	.align	2
	.type	try_send, @function
try_send:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L511
	tst.l rui_quiet
	jne .L511
	move.l #1123449384,-(%sp)
	jsr 1073746332
	addq.l #4,%sp
	tst.l %d0
	jne .L512
	addq.l #1,sfu_x+2156
.L510:
	rts
.L512:
	mvz.w #4027,%d0
	cmp.l 1094562392.l,%d0
	jlt .L514
	move.l 1094562704,%a0
	mov3q.l #4,%d0
.L515:
	tst.l %a0
	jeq .L514
	move.l 52(%a0),%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L515
	move.l 4(%sp),-(%sp)
	move.l 12(%sp),-(%sp)
	jsr 1073752544
	move.l #1123449384,-(%sp)
	jsr 1073746414
	lea (12,%sp),%sp
	mov3q.l #1,%d0
	jra .L510
.L514:
	move.l #1123449384,-(%sp)
	jsr 1073746414
	addq.l #1,sfu_x+2156
	addq.l #4,%sp
.L511:
	clr.l %d0
	jra .L510
	.size	try_send, .-try_send
	.align	2
	.type	perf_refuse.isra.0, @function
perf_refuse.isra.0:
	jsr pad_held
	subq.l #2,%d0
	tst.l %d0
	jne .L522
	mov3q.l #2,-(%sp)
	move.l 8(%sp),%a0
	lea (17,%a0),%a0
	move.l %a0,-(%sp)
	jsr nl_say
	addq.l #8,%sp
.L522:
	rts
	.size	perf_refuse.isra.0, .-perf_refuse.isra.0
	.align	2
	.globl	sfu_sysex
	.type	sfu_sysex, @function
sfu_sysex:
	lea (-52,%sp),%sp
	move.l -66650100,%d1
	move.l 60(%sp),%d0
	movem.l #15612,(%sp)
	move.l 56(%sp),%a0
	moveq #10,%d2
	move.l %d1,44(%sp)
	cmp.l %d0,%d2
	jge .L525
	mvz.b 4(%a0),%d1
	moveq #34,%d3
	cmp.l %d1,%d3
	jne .L526
	mvz.b 5(%a0),%d1
	subq.l #3,%d1
	tst.l %d1
	jne .L527
	mvz.b 6(%a0),%d2
	mov3q.l #1,%d5
	cmp.l %d2,%d5
	jcs .L526
	mvz.b 7(%a0),%d3
	mov3q.l #4,%d6
	cmp.l %d3,%d6
	jcc .L526
	move.b 8(%a0),%d1
	jeq .L526
	mvz.b %d1,%d1
	moveq #17,%d7
	add.l %d1,%d3
	cmp.l %d3,%d7
	jlt .L526
	add.l #9,%d1
	cmp.l %d0,%d1
	jge .L526
	move.l %d2,%d0
	add.l #2135,%d0
	lea sfu_p,%a2
	tst.w (%a2,%d0.l*2)
	jne .L528
	add.l #-1065,%d0
	move.l (%a2,%d0.l*4),%d0
	tst.l %d0
	jeq .L601
	move.l -66650100,%d1
	sub.l %d0,%d1
	cmp.l #65999999,%d1
	jhi .L601
.L528:
	addq.l #1,sfu_p+4292
.L533:
	mov3q.l #1,-(%sp)
	move.l 48(%sp),-(%sp)
	jsr timed
	movem.l 8(%sp),#15612
	mov3q.l #1,%d0
	lea (60,%sp),%sp
	rts
.L532:
	mvz.b 7(%a0),%d3
	move.b 9(%a0,%a1.l),%d0
	moveq #127,%d2
	lea -5(%a1,%d3.l),%a3
	and.l %d0,%d2
	add.l %a2,%a3
	mvz.b 4246(%a3),%d3
	lea (4246,%a3),%a3
	cmp.l %d2,%d3
	jeq .L530
	move.b %d2,(%a3)
	mov3q.l #1,%d1
.L530:
	addq.l #1,%a1
.L531:
	mvz.b 8(%a0),%d0
	cmp.l %a1,%d0
	jgt .L532
	tst.l %d1
	jeq .L528
	moveq #1,%d5
	move.b %d5,sfu_p+4274
	jra .L528
.L601:
	moveq #12,%d4
	clr.l %d1
	muls.l %d4,%d2
	sub.l %a1,%a1
	add.l %d2,%a2
	jra .L531
.L525:
	moveq #10,%d6
	cmp.l %d0,%d6
	jne .L534
	mvz.b 4(%a0),%d1
	moveq #34,%d7
	cmp.l %d1,%d7
	jne .L526
.L527:
	mvz.b 5(%a0),%d1
	subq.l #2,%d1
	tst.l %d1
	jne .L526
	mvz.b 6(%a0),%d0
	mov3q.l #1,%d3
	cmp.l %d0,%d3
	jcs .L533
	mvz.b sfu_x+6688,%d1
	lea sfu_x,%a1
	btst %d0,%d1
	jne .L535
	lea (%a1,%d0.l*4),%a2
	move.l 6698(%a2),%d1
	tst.l %d1
	jeq .L536
	move.l -66650100,%d2
	sub.l %d1,%d2
	cmp.l #65999999,%d2
	jls .L535
.L536:
	move.b 7(%a0),%d1
	moveq #127,%d3
	moveq #127,%d5
	move.l %d0,%d2
	add.l #3342,%d2
	mvz.b (%a1,%d2.l*2),%d4
	and.l %d1,%d3
	cmp.l %d4,%d3
	jne .L537
	lea (%a1,%d0.l*2),%a2
	move.b 8(%a0),%d0
	mvz.b 6685(%a2),%d1
	and.l %d5,%d0
	cmp.l %d1,%d0
	jeq .L535
.L537:
	move.b %d3,(%a1,%d2.l*2)
	moveq #127,%d6
	moveq #1,%d7
	mvz.b 6(%a0),%d0
	lea (%a1,%d0.l*2),%a1
	move.b 8(%a0),%d0
	move.b %d7,sfu_x+6689
	and.l %d6,%d0
	move.b %d0,6685(%a1)
.L535:
	addq.l #1,sfu_x+6694
	jra .L533
.L534:
	mov3q.l #7,%d1
	cmp.l %d0,%d1
	jge .L533
.L526:
	mvz.b 5(%a0),%d1
	subq.l #1,%d1
	tst.l %d1
	jne .L533
	mvz.b 4(%a0),%d1
	moveq #33,%d3
	cmp.l %d1,%d3
	jne .L538
	addq.l #1,sfu_x+2320
	tst.b 6(%a0)
	jeq .L539
	clr.b %d4
	mov3q.l #1,sfu_x+2316
	lea sfu_st,%a1
	clr.l %d1
	move.b %d4,sfu_x+2188
.L540:
	clr.b (%a1)
	addq.l #1,%d1
	addq.l #8,%a1
	cmp.l #128,%d1
	jne .L540
	lea sfu_x,%a1
	clr.l %d1
.L541:
	clr.b (%a1)
	addq.l #1,%d1
	lea (130,%a1),%a1
	moveq #16,%d5
	cmp.l %d1,%d5
	jne .L541
	move.l #1330005504,%d6
	addq.l #1,sfu_x+2080
	move.l %d6,sfu_st
.L539:
	subq.l #1,%d0
	addq.l #8,%a0
	moveq #9,%d3
	lea sfu_st,%a3
	lea sfu_x+2188,%a4
.L542:
	move.l %d3,%d1
	add.l #12,%d1
	cmp.l %d0,%d1
	jlt .L551
	moveq #2,%d0
	addq.l #1,sfu_x+2596
	addq.l #1,sfu_x+2320
	move.b %d0,sfu_st+1027
	jra .L533
.L551:
	move.b (%a0),%d2
	jmi .L543
	move.b %d2,%d1
	sub.l %a2,%a2
	ext.w %d1
	mvz.w %d1,%d1
	lsl.l #3,%d1
	move.l %d1,%a1
	add.l #sfu_st,%a1
.L547:
	move.b 1(%a0,%a2.l),%d1
	moveq #94,%d7
	move.l %d1,%d4
	add.l #-32,%d4
	mvz.b %d4,%d4
	cmp.l %d4,%d7
	jcs .L544
	move.b %d1,(%a1,%a2.l)
.L545:
	addq.l #1,%a2
	mov3q.l #7,%d5
	cmp.l %a2,%d5
	jne .L547
	jra .L546
.L544:
	clr.b %d4
	move.b %d4,(%a1,%a2.l)
	tst.b %d1
	jne .L545
.L546:
	mvz.b %d2,%d4
	clr.b %d6
	sub.l %a1,%a1
	move.l %d4,%d1
	lsl.l #3,%d1
	move.b %d6,7(%a3,%d1.l)
	move.l sfu_x+2316,%d1
.L548:
	cmp.l %a1,%d1
	jle .L549
	mvz.b (%a4,%a1.l),%d5
	cmp.l %d4,%d5
	jne .L550
.L549:
	cmp.l %d1,%a1
	jne .L543
	cmp.l #128,%d1
	jeq .L543
	move.l %d1,%d7
	add.l #sfu_x,%d1
	move.l %d1,%a1
	addq.l #1,%d7
	move.b %d2,2188(%a1)
	move.l %d7,sfu_x+2316
.L543:
	lea (14,%a0),%a0
	add.l #14,%d3
	jra .L542
.L550:
	addq.l #1,%a1
	jra .L548
.L538:
	moveq #36,%d2
	cmp.l %d1,%d2
	jne .L552
	moveq #23,%d3
	cmp.l %d0,%d3
	jge .L553
	mov3q.l #7,%d1
	and.l %d0,%d1
	tst.l %d1
	jne .L553
	move.b 6(%a0),%d3
	moveq #127,%d4
	mvz.b %d3,%d1
	cmp.l %d1,%d4
	jge .L554
.L553:
	addq.l #1,sfu_x+2144
	jra .L533
.L554:
	lea sfu_x,%a2
	addq.l #1,%d1
	move.l %a2,%a3
	clr.l %d2
.L557:
	mvz.b (%a3),%d4
	move.l %a3,%a1
	cmp.l %d4,%d1
	jeq .L555
	sub.l %a1,%a1
.L555:
	addq.l #1,%d2
	moveq #16,%d5
	cmp.l %d2,%d5
	jeq .L603
	lea (130,%a3),%a3
	tst.l %a1
	jeq .L557
.L603:
	clr.l %d1
.L559:
	tst.l %a1
	jeq .L561
.L562:
	tst.b (%a1)
	jne .L563
	move.l %a1,%d1
	sub.l #sfu_x,%d1
	asr.l #1,%d1
	move.l #-1057222719,%d7
	mov3q.l #1,%d2
	move.w sfu_x+7794,%d4
	muls.l %d7,%d1
	lsl.l %d1,%d2
	move.l %d1,%a2
	add.l #sfu_p,%a2
	clr.b %d1
	not.l %d2
	and.l %d4,%d2
	move.b %d1,4224(%a2)
	move.w %d2,sfu_x+7794
.L563:
	move.l %a1,%a4
	sub.l %a3,%a3
.L564:
	mvz.w %a3,%d1
	sub.l %a2,%a2
	lea (%a0,%d1.l*4),%a5
.L566:
	move.b 7(%a5,%a2.l),%d2
	moveq #94,%d4
	move.l %d2,%d1
	add.l #-32,%d1
	mvz.b %d1,%d1
	cmp.l %d1,%d4
	jcs .L565
	move.b %d2,2(%a4,%a2.l)
	addq.l #1,%a2
	mov3q.l #4,%d5
	cmp.l %a2,%d5
	jne .L566
.L565:
	lea (%a3,%a3.l*4),%a5
	clr.b %d6
	addq.l #1,%a3
	addq.l #5,%a4
	mov3q.l #4,%d7
	add.l %a1,%a5
	move.b %d6,2(%a2,%a5.l)
	cmp.l %a3,%d7
	jne .L564
	moveq #127,%d1
	cmp.l %d0,%d1
	jlt .L604
	asr.l #3,%d0
	subq.l #3,%d0
.L568:
	lea (23,%a0),%a0
	clr.l %d1
	lea (22,%a1),%a2
.L569:
	cmp.l %d1,%d0
	jne .L572
	addq.l #1,%d3
	move.b %d1,1(%a1)
	move.b %d3,(%a1)
	addq.l #1,sfu_x+2148
.L652:
	addq.l #1,sfu_x+2080
	jra .L533
.L561:
	tst.b (%a2)
	jne .L558
	move.l %a2,%a1
.L558:
	addq.l #1,%d1
	lea (130,%a2),%a2
	moveq #16,%d6
	cmp.l %d1,%d6
	jne .L559
	tst.l %a1
	jne .L562
	jra .L553
.L604:
	moveq #12,%d0
	jra .L568
.L572:
	move.b (%a0),%d2
	moveq #15,%d4
	moveq #127,%d5
	sub.l %a3,%a3
	lea (-22,%a2),%a4
	and.l %d4,%d2
	move.b %d2,(%a2)
	move.b 1(%a0),%d2
	and.l %d5,%d2
	move.b %d2,1(%a2)
	move.b 2(%a0),%d2
	and.l %d5,%d2
	move.b %d2,2(%a2)
.L571:
	move.b 3(%a0,%a3.l),%d4
	moveq #94,%d6
	move.l %d4,%d2
	add.l #-32,%d2
	mvz.b %d2,%d2
	cmp.l %d2,%d6
	jcs .L570
	move.b %d4,25(%a4,%a3.l)
	addq.l #1,%a3
	mov3q.l #5,%d7
	cmp.l %a3,%d7
	jne .L571
.L570:
	move.l %d1,%d2
	addq.l #8,%a0
	lsl.l #3,%d2
	lea (9,%a2),%a2
	move.l %d2,%a4
	add.l %d1,%a4
	clr.b %d2
	add.l %a1,%a4
	addq.l #1,%d1
	move.b %d2,25(%a3,%a4.l)
	jra .L569
.L552:
	moveq #81,%d3
	cmp.l %d1,%d3
	jne .L573
	moveq #9,%d4
	cmp.l %d0,%d4
	jge .L574
	mvz.b 6(%a0),%d2
	moveq #127,%d5
	cmp.l %d2,%d5
	jlt .L574
	move.b 7(%a0),%d3
	move.l %d3,%d1
	subq.l #1,%d1
	mvz.b %d1,%d1
	lsr.l #4,%d1
	jne .L574
	move.b 8(%a0),%d1
	move.l %d1,%d4
	subq.l #1,%d4
	mvz.b %d4,%d4
	lsr.l #2,%d4
	jne .L574
	mvz.b %d1,%d4
	ext.w %d1
	move.l %d4,48(%sp)
	muls.w #20,%d1
	add.l #9,%d1
	cmp.l %d0,%d1
	jlt .L575
.L574:
	addq.l #1,sfu_x+7936
	jra .L533
.L575:
	addq.l #1,%d2
	lea sfu_x,%a1
	clr.l %d1
.L578:
	mvz.b (%a1),%d4
	move.l %a1,%d0
	cmp.l %d4,%d2
	jeq .L576
	clr.l %d0
.L576:
	addq.l #1,%d1
	moveq #16,%d5
	cmp.l %d1,%d5
	jeq .L577
	lea (130,%a1),%a1
	tst.l %d0
	jeq .L578
.L579:
	sub.l #sfu_x,%d0
	asr.l #1,%d0
	move.l #-1057222719,%d1
	mov3q.l #1,%d2
	move.w sfu_x+7794,%d5
	mvz.b %d3,%d3
	muls.l %d0,%d1
	move.l #1123299140,%d6
	move.l #991146300,%d7
	move.l %d3,%a1
	move.l #991146300,%d3
	muls.l %d0,%d3
	muls.l %d0,%d6
	muls.l %d0,%d7
	lsl.l %d1,%d2
	subq.l #1,%a1
	lea (13,%a0),%a0
	move.l %d3,%a4
	clr.l %d3
	add.l #sfu_x+6706,%d6
	move.l %d7,40(%sp)
	move.l %d2,%d4
	not.l %d4
	and.l %d5,%d4
	move.l #-925069876,%d5
	muls.l %d0,%d5
	add.l #sfu_p+892,%d5
	move.w %d4,sfu_x+7794
	move.l #sfu_p,%d4
	move.l %d4,%a3
	add.l %d4,%a4
	add.l %d1,%a3
.L580:
	move.l %a1,%d1
	moveq #17,%d7
	muls.l %d7,%d1
	mov3q.l #3,%d0
	cmp.l %a1,%d0
	jlt .L582
	move.l %d6,%a2
.L651:
	add.l %d1,%a2
	clr.l %d1
.L585:
	move.b (%a0,%d1.l),%d7
	move.l %d7,%a5
	lea (-32,%a5),%a5
	move.w %a5,%d0
	mvz.b %d0,%d0
	move.l %d0,%a5
	moveq #94,%d0
	cmp.l %a5,%d0
	jcs .L586
	move.b %d7,(%a2,%d1.l)
	addq.l #1,%d1
	moveq #16,%d7
	cmp.l %d1,%d7
	jne .L585
.L586:
	tst.l %d1
	jeq .L606
	mvs.b -1(%a2,%d1.l),%d7
	move.l %d1,%a5
	moveq #32,%d0
	cmp.l %d7,%d0
	jeq .L588
.L587:
	clr.b %d1
	mov3q.l #3,%d7
	move.b %d1,(%a2,%a5.l)
	cmp.l %a1,%d7
	jge .L589
	lea (%a1,%a1.l*4),%a2
	clr.l %d1
	lea (%a2,%a4.l),%a5
.L591:
	move.b -4(%a0,%d1.l),%d7
	move.l %d7,%a2
	lea (-32,%a2),%a2
	move.w %a2,%d0
	mvz.b %d0,%d0
	move.l %d0,%a2
	moveq #94,%d0
	cmp.l %a2,%d0
	jcs .L590
	move.b %d7,-20(%a5,%d1.l)
	addq.l #1,%d1
	mov3q.l #4,%d7
	cmp.l %d1,%d7
	jne .L591
.L590:
	lea -20(%a1,%a1.l*4),%a2
	clr.b %d0
	add.l 40(%sp),%a2
	add.l %d4,%a2
	move.b %d0,(%a2,%d1.l)
.L589:
	mvz.b 4224(%a3),%d1
	cmp.l %d1,%a1
	jlt .L592
	move.l %a1,%d1
	addq.l #1,%d1
	move.b %d1,4224(%a3)
.L592:
	addq.l #1,%d3
	cmp.l 48(%sp),%d3
	jge .L581
	addq.l #1,%a1
	lea (20,%a0),%a0
	moveq #16,%d0
	cmp.l %a1,%d0
	jne .L580
.L581:
	move.w sfu_x+7794,%d0
	addq.l #1,sfu_x+7932
	or.l %d0,%d2
	move.w %d2,sfu_x+7794
	jra .L652
.L577:
	tst.l %d0
	jne .L579
	jra .L574
.L582:
	move.l %d5,%a2
	jra .L651
.L588:
	subq.l #1,%d1
	jra .L586
.L606:
	sub.l %a5,%a5
	jra .L587
.L573:
	moveq #34,%d2
	cmp.l %d1,%d2
	jne .L533
	moveq #8,%d3
	cmp.l %d0,%d3
	jeq .L533
	mvz.b 6(%a0),%d4
	mov3q.l #1,%d5
	cmp.l %d4,%d5
	jcs .L533
	mvz.b 8(%a0),%d2
	move.b 7(%a0),%d1
	subq.l #3,%d2
	tst.l %d2
	jne .L607
	move.b %d1,%d3
.L594:
	move.l #sfu_st,%d2
	move.l %d2,%a1
	add.l %d4,%a1
	move.b %d3,1024(%a1)
	move.l %d2,%a1
	mvz.b 8(%a0),%d3
	subq.l #3,%d3
	tst.l %d3
	jne .L533
	tst.b %d1
	jlt .L533
	mvz.b %d1,%d3
	lsl.l #3,%d3
	tst.b (%a1,%d3.l)
	jne .L533
	ext.w %d1
	subq.l #1,%d0
	sub.l %a2,%a2
	mvz.w %d1,%d1
	lsl.l #3,%d1
	move.l %d1,%a1
	moveq #9,%d1
	add.l %d2,%a1
.L595:
	cmp.l %d0,%d1
	jge .L597
	move.b (%a0,%d1.l),%d5
	moveq #94,%d6
	move.l %d5,%d4
	add.l #-32,%d4
	mvz.b %d4,%d4
	cmp.l %d4,%d6
	jcs .L597
	move.b %d5,(%a1,%a2.l)
	addq.l #1,%a2
	addq.l #1,%d1
	mov3q.l #7,%d7
	cmp.l %a2,%d7
	jne .L595
.L597:
	clr.b %d0
	add.l %d3,%d2
	move.b %d0,(%a2,%d2.l)
	jra .L533
.L607:
	st %d3
	jra .L594
	.size	sfu_sysex, .-sfu_sysex
	.align	2
	.type	refuse.isra.0, @function
refuse.isra.0:
	addq.l #1,sfu_st+1038
	tst.l sfu_st+1042
	jne .L653
	moveq #1,%d0
	move.b %d0,sfu_st+1046
.L653:
	rts
	.size	refuse.isra.0, .-refuse.isra.0
	.align	2
	.type	full_check.isra.0, @function
full_check.isra.0:
	lea (-20,%sp),%sp
	mov3q.l #1,%d0
	movem.l #1084,(%sp)
	move.l 24(%sp),%d2
	cmp.l %d2,%d0
	jlt .L656
	tst.l %d2
	jeq .L667
	move.l #sc_sfx2,%d0
.L658:
	move.l %d0,-(%sp)
	jsr core_lock_code
	addq.l #4,%sp
	move.l %d0,%d4
	mov3q.l #1,%d0
	cmp.l %d2,%d0
	jge .L659
	move.l sfu_p+4308,%a2
	moveq #12,%d3
	move.l sfu_p+4312,%d5
.L660:
	move.l sfu_st+1048,%d1
	move.l -66650100,%d0
	sub.l %d1,%d0
	clr.l sfu_st+1048
	addq.l #1,sfu_st+1056
	cmp.l #2640000,%d0
	jhi .L655
	jsr core_rows_current
	move.l %d0,%d2
	cmp.l #128,%d0
	jhi .L655
	moveq #41,%d1
	cmp.l %d4,%d1
	jge .L655
	moveq #12,%d0
	cmp.l %d3,%d0
	jcs .L655
	tst.l %a2
	jeq .L662
	cmp.l (%a2),%d5
	jne .L662
	move.l %a2,-(%sp)
	jsr core_held_kind
	addq.l #4,%sp
	tst.l %d0
	jne .L655
.L662:
	mvz.w #13101,%d1
	clr.l %d0
	muls.l %d1,%d2
	add.l #1079816137,%d2
	move.l %d2,%a0
	add.l #4753,%d2
	addq.l #1,%a0
.L666:
	mvz.b -1(%a0),%d1
	cmp.l #255,%d1
	jne .L663
	mvz.b (%a0),%d5
	cmp.l %d5,%d1
	jeq .L664
.L663:
	cmp.l %d4,%d1
	jne .L665
	mvz.b (%a0),%d1
	cmp.l %d3,%d1
	jeq .L655
.L665:
	addq.l #1,%d0
.L664:
	lea (66,%a0),%a0
	cmp.l %a0,%d2
	jne .L666
	moveq #70,%d1
	cmp.l %d0,%d1
	jge .L655
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	jra (refuse.isra.0)
.L667:
	move.l #sc_sfx1,%d0
	jra .L658
.L656:
	mov3q.l #1,%d1
	and.l %d2,%d1
	lea k_word,%a0
	mvz.b (%a0,%d2.l),%d0
	move.l %d0,%a2
	move.l %d1,%a0
	lea -38(%a2,%a0.l*4),%a1
	lea (f.1),%a0
	move.l (%a0,%a1.l*4),%d0
	jra .L658
.L659:
	jsr core_current_track
	move.l sfu_st+1112,%a2
	move.l sfu_st+1116,%d5
	move.l %d0,%d3
	jra .L660
.L655:
	movem.l (%sp),#1084
	lea (20,%sp),%sp
	rts
	.size	full_check.isra.0, .-full_check.isra.0
	.align	2
	.type	sc_show, @function
sc_show:
	lea (-12,%sp),%sp
	moveq #13,%d0
	movem.l #28,(%sp)
	move.l 20(%sp),%d3
	move.l 16(%sp),%d1
	move.l %d1,%d2
	add.l #-14,%d2
	lsl.l #8,%d3
	cmp.l %d2,%d0
	jcs .L680
	mov3q.l #1,%d4
	cmp.l %d2,%d4
	jlt .L677
	tst.l sfu_st+1034
	jeq .L680
	tst.l sfu_st+1048
	jeq .L680
	mvz.b sfu_st+1060,%d1
	mvz.b %d2,%d0
	cmp.l %d1,%d0
	jne .L680
	move.l %d2,-(%sp)
	jsr (full_check.isra.0)
	addq.l #4,%sp
.L680:
	move.l %d3,%d0
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L677:
	lea k_word,%a0
	moveq #37,%d4
	mvz.b (%a0,%d2.l),%d0
	cmp.l %d0,%d4
	jcc .L680
	tst.l sfu_st+1034
	jeq .L680
	tst.l sfu_st+1048
	jeq .L679
	add.l #-16,%d1
	mov3q.l #6,%d4
	rems.l %d4,%d0:%d1
	mvz.b sfu_st+1060,%d1
	mvz.b %d0,%d0
	cmp.l %d1,%d0
	jne .L679
	move.l %d2,-(%sp)
	jsr (full_check.isra.0)
	addq.l #4,%sp
.L679:
	move.l %d3,20(%sp)
	move.l %d2,16(%sp)
	movem.l (%sp),#28
	lea (12,%sp),%sp
	jra to_knob
	.size	sc_show, .-sc_show
	.align	2
	.type	sc_unshow, @function
sc_unshow:
	move.l %d3,-(%sp)
	moveq #13,%d1
	move.l %d2,-(%sp)
	move.l 12(%sp),%d0
	move.l %d0,%d2
	add.l #-14,%d2
	cmp.l %d2,%d1
	jcs .L682
	mov3q.l #1,%d3
	cmp.l %d2,%d3
	jlt .L683
	tst.l sfu_st+1034
	jeq .L682
	tst.l sfu_st+1048
	jeq .L682
	mvz.b sfu_st+1060,%d1
	mvz.b %d2,%d0
	cmp.l %d1,%d0
	jne .L682
	move.l %d2,-(%sp)
	jsr (full_check.isra.0)
	addq.l #4,%sp
.L682:
	move.l 16(%sp),%d0
	asr.l #8,%d0
.L681:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L683:
	lea k_word,%a0
	moveq #37,%d3
	mvz.b (%a0,%d2.l),%d1
	cmp.l %d1,%d3
	jcc .L682
	tst.l sfu_st+1034
	jeq .L682
	tst.l sfu_st+1048
	jeq .L685
	add.l #-16,%d0
	mov3q.l #6,%d3
	rems.l %d3,%d1:%d0
	mvz.b sfu_st+1060,%d0
	mvz.b %d1,%d1
	cmp.l %d0,%d1
	jne .L685
	move.l %d2,-(%sp)
	jsr (full_check.isra.0)
	addq.l #4,%sp
.L685:
	clr.l -(%sp)
	move.l 20(%sp),-(%sp)
	move.l %d2,-(%sp)
	jsr to_half
	lea (12,%sp),%sp
	asr.l #8,%d0
	jra .L681
	.size	sc_unshow, .-sc_unshow
	.align	2
	.type	sync, @function
sync:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l #1074433680,%d2
	pea 16.w
	move.l 16(%sp),-(%sp)
	move.l %d2,%a0
	jsr (%a0)
	pea 22.w
	move.l 24(%sp),-(%sp)
	move.l %d2,%a0
	move.l %d0,%d3
	asr.l #8,%d3
	moveq #127,%d0
	and.l %d0,%d3
	jsr (%a0)
	lea (16,%sp),%sp
	move.l sfu_x+2084,%a0
	move.l %d0,%d2
	asr.l #8,%d2
	moveq #127,%d0
	and.l %d0,%d2
	move.b %d3,sfu_x+2088
	move.b %d2,sfu_x+2089
	cmp.l sfu_x+2080.l,%a0
	jne .L687
	mvz.b sfu_x+2090,%d0
	cmp.l %d0,%d3
	jne .L687
	mvz.b sfu_x+2091,%d0
	cmp.l %d0,%d2
	jeq .L688
.L687:
	lea sfu_x+2080,%a0
	move.l (%a0),sfu_x+2084
	jsr relabel
.L688:
	tst.b sfu_p+4240.l
	jne .L689
	move.l %d3,-(%sp)
	clr.l -(%sp)
	jsr tcache
	move.b sfu_x+2580,%d0
	addq.l #8,%sp
	move.l sfu_x+2452,%d1
	not.l %d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	sub.l %d0,%d1
	lsl.l #8,%d1
	add.l #-256,%d1
	move.l %d1,1075575908
.L689:
	tst.b sfu_p+4241.l
	jne .L686
	move.l %d2,-(%sp)
	mov3q.l #1,-(%sp)
	jsr tcache
	move.b sfu_x+2581,%d0
	addq.l #8,%sp
	move.l sfu_x+2452,%d1
	not.l %d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	sub.l %d0,%d1
	lsl.l #8,%d1
	add.l #-256,%d1
	move.l %d1,1075576220
.L686:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
	.size	sync, .-sync
	.align	2
	.type	page_set, @function
page_set:
	lea (-16,%sp),%sp
	movem.l #3084,(%sp)
	move.l 20(%sp),%d3
	lea sfu_p,%a3
	move.l 24(%sp),%d2
	lea (%a3,%d3.l),%a2
	mvz.b 4242(%a2),%d0
	cmp.l %d0,%d2
	jlt .L692
	move.l %d0,%d2
	subq.l #1,%d2
.L692:
	move.b 4240(%a2),%d0
	mvz.b %d0,%d1
	cmp.l %d1,%d2
	jeq .L691
	tst.l %d2
	jeq .L694
	tst.b %d0
	jne .L694
	move.l #-2147457096,%a0
	move.l %d3,%d0
	add.l #1177,%d0
	move.l (%a0),(%a3,%d0.l*4)
	move.l %d3,-(%sp)
	jsr kitsig
	addq.l #4,%sp
	move.l %d3,%d1
	add.l #1179,%d1
	move.l %d0,(%a3,%d1.l*4)
.L694:
	move.b %d2,4240(%a2)
	jsr core_ids
	tst.l %d2
	jne .L695
	move.l %d3,-(%sp)
	jsr restore_recs
	addq.l #4,%sp
.L695:
	jsr relabel
	move.l sfu_x+2132,%d0
	tst.l %d0
	jeq .L691
	movem.l (%sp),#3084
	move.l %d0,20(%sp)
	lea (16,%sp),%sp
	jra sync
.L691:
	movem.l (%sp),#3084
	lea (16,%sp),%sp
	rts
	.size	page_set, .-page_set
	.align	2
	.globl	sfu_isext
	.type	sfu_isext, @function
sfu_isext:
	move.l %d2,-(%sp)
	move.l 8(%sp),%d0
	move.l %d0,%d1
	subq.l #1,%d1
	lsr.l #2,%d1
	jeq .L704
	move.l %d0,-(%sp)
	jsr xmode
	addq.l #4,%sp
	tst.l %d0
	sne %d0
	mvs.b %d0,%d0
	neg.l %d0
.L702:
	move.l (%sp)+,%d2
	rts
.L704:
	mov3q.l #1,%d0
	jra .L702
	.size	sfu_isext, .-sfu_isext
	.align	2
	.globl	sfu_s_read
	.type	sfu_s_read, @function
sfu_s_read:
	lea (-12,%sp),%sp
	mov3q.l #1,%d1
	movem.l #28,(%sp)
	move.l 20(%sp),%d3
	move.l %d3,%d4
	move.l 16(%sp),%d0
	add.l #-14,%d4
	cmp.l %d4,%d1
	jcs .L706
	move.l %d0,-(%sp)
	jsr snd_of
	addq.l #4,%sp
	tst.l %d0
	jeq .L710
	moveq #14,%d1
	cmp.l %d3,%d1
	jeq .L711
	move.l #sc_sfx2,%d1
.L708:
	clr.l -(%sp)
	move.l %d0,-(%sp)
	move.l %d1,-(%sp)
	jsr core_store_get
	lea (12,%sp),%sp
	move.l %d0,%d2
	lsl.l #8,%d2
.L705:
	move.l %d2,%d0
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L711:
	move.l #sc_sfx1,%d1
	jra .L708
.L706:
	move.l %d3,-(%sp)
	move.l %d0,-(%sp)
	jsr 1074433530
	addq.l #8,%sp
	move.l %d0,%d2
	moveq #13,%d0
	cmp.l %d4,%d0
	jcs .L709
	move.l %d2,20(%sp)
	move.l %d4,16(%sp)
	movem.l (%sp),#28
	lea (12,%sp),%sp
	jra half_of
.L709:
	move.l %d3,-(%sp)
	jsr xmode
	addq.l #4,%sp
	tst.l %d0
	jeq .L705
	move.l %d2,20(%sp)
	move.l %d3,16(%sp)
	movem.l (%sp),#28
	lea (12,%sp),%sp
	jra x_knob
.L710:
	clr.l %d2
	jra .L705
	.size	sfu_s_read, .-sfu_s_read
	.align	2
	.globl	sfu_f_read
	.type	sfu_f_read, @function
sfu_f_read:
	link.w %fp,#-8
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	pea -4(%fp)
	move.l 12(%fp),%d2
	move.l %d2,-(%sp)
	move.l 8(%fp),%d3
	jsr pq
	addq.l #8,%sp
	mov3q.l #-1,%d1
	cmp.l %d0,%d1
	jeq .L716
	tst.l %d0
	jge .L717
.L720:
	clr.l -8(%fp)
.L715:
	move.l -8(%fp),%d0
	move.l -16(%fp),%d2
	move.l -12(%fp),%d3
	unlk %fp
	rts
.L717:
	move.l -4(%fp),%d1
	moveq #12,%d2
	muls.l %d2,%d1
	add.l %d1,%d0
	move.l %d0,%a0
	add.l #sfu_p+4246,%a0
.L723:
	mvz.b (%a0),%d0
	lsl.l #8,%d0
	move.l %d0,-8(%fp)
	jra .L715
.L716:
	move.l %d2,%d0
	mov3q.l #3,%d1
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcs .L719
	tst.l sfu_st+1034
	jeq .L720
	add.l #sfu_x+6684,%d0
	move.l %d0,%a0
	jra .L723
.L719:
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	jsr rd
	move.l %d3,-(%sp)
	add.l #-14,%d2
	move.l %d0,-8(%fp)
	jsr see_fxset
	lea (12,%sp),%sp
	moveq #13,%d0
	cmp.l %d2,%d0
	jcs .L715
	tst.l sfu_st+1034
	jne .L721
	move.l -8(%fp),%d1
	move.l %d2,8(%fp)
	move.l -16(%fp),%d2
	move.l -12(%fp),%d3
	move.l %d1,12(%fp)
	unlk %fp
	jra half_of
.L721:
	tst.b sfu_st+1026.l
	jeq .L722
	move.l %d3,-(%sp)
	jsr sync
	addq.l #4,%sp
.L722:
	move.l -8(%fp),-(%sp)
	move.l %d2,-(%sp)
	jsr half_of
	addq.l #8,%sp
	move.l %d2,8(%fp)
	move.l -16(%fp),%d2
	move.l -12(%fp),%d3
	move.l %d0,12(%fp)
	unlk %fp
	jra to_knob
	.size	sfu_f_read, .-sfu_f_read
	.align	2
	.globl	sfu_s_write
	.type	sfu_s_write, @function
sfu_s_write:
	lea (-24,%sp),%sp
	move.l 40(%sp),%d0
	movem.l #60,(%sp)
	move.l 32(%sp),%d4
	move.l %d4,%d3
	move.l %d0,16(%sp)
	move.l 44(%sp),%d0
	add.l #-14,%d3
	move.l 28(%sp),%d5
	move.l 36(%sp),%d2
	move.l %d0,20(%sp)
	mov3q.l #1,%d0
	cmp.l %d3,%d0
	jcs .L725
	move.l %d5,-(%sp)
	addq.l #1,sfu_st+1030
	jsr snd_of
	addq.l #4,%sp
	move.l %d0,%d4
	tst.l %d0
	jeq .L727
	asr.l #8,%d2
	moveq #127,%d0
	cmp.l %d2,%d0
	jge .L728
	moveq #127,%d2
.L729:
	tst.l %d3
	jeq .L737
	move.l #sc_sfx2,%d1
.L730:
	move.l %d2,-(%sp)
	clr.l -(%sp)
	move.l %d4,-(%sp)
	move.l %d1,-(%sp)
	jsr core_store_set
	lea (16,%sp),%sp
	tst.l %d3
	jeq .L738
	mov3q.l #1,%d1
.L731:
	move.l %d1,-(%sp)
	move.l %d4,-(%sp)
	jsr snd_mark
	addq.l #8,%sp
.L727:
	mov3q.l #1,%d0
	movem.l (%sp),#60
	lea (24,%sp),%sp
	rts
.L728:
	tst.l %d2
	jge .L729
	clr.l %d2
	jra .L729
.L737:
	move.l #sc_sfx1,%d1
	jra .L730
.L738:
	mvz.w #128,%d1
	jra .L731
.L725:
	moveq #13,%d0
	cmp.l %d3,%d0
	jcs .L733
	move.l %d4,-(%sp)
	move.l %d5,-(%sp)
	addq.l #1,sfu_st+1030
	jsr 1074433530
	move.l %d2,-(%sp)
	move.l %d0,-(%sp)
	move.l %d3,-(%sp)
	jsr merge
	lea (20,%sp),%sp
	move.l %d0,%d2
.L734:
	move.l %d2,36(%sp)
	move.l %d4,32(%sp)
	move.l %d5,28(%sp)
	movem.l (%sp),#60
	move.l 20(%sp),%d0
	move.l %d0,44(%sp)
	move.l 16(%sp),%d0
	move.l %d0,40(%sp)
	lea (24,%sp),%sp
	jmp 1074438046
.L733:
	move.l %d4,-(%sp)
	jsr xmode
	addq.l #4,%sp
	tst.l %d0
	jeq .L734
	move.l %d4,-(%sp)
	move.l %d5,-(%sp)
	jsr 1074433530
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	move.l %d0,%d3
	jsr x_half
	lea (16,%sp),%sp
	move.l %d4,%a0
	add.l #sfu_x,%a0
	move.l %d0,%d2
	tst.b 6223(%a0)
	jeq .L734
	tst.l %d3
	jlt .L734
	and.l #32512,%d2
	and.l #224,%d3
	or.l %d3,%d2
	jra .L734
	.size	sfu_s_write, .-sfu_s_write
	.align	2
	.globl	sfu_transport
	.type	sfu_transport, @function
sfu_transport:
	tst.l 4(%sp)
	jne .L742
	jra latch_forget
.L742:
	rts
	.size	sfu_transport, .-sfu_transport
	.align	2
	.globl	sfu_seq_step
	.type	sfu_seq_step, @function
sfu_seq_step:
	lea (-64,%sp),%sp
	movem.l #23804,(%sp)
	tst.l sfu_st+1034
	jeq .L745
	tst.l 68(%sp)
	jge .L762
	tst.l 72(%sp)
	jne .L747
.L749:
	move.l 72(%sp),%d5
.L746:
#APP
| 662 "sfu.c" 1
	move.w %sr,%d4
	move.w #0x2700,%sr
| 0 "" 2
#NO_APP
	sub.l %a6,%a6
	lea (40,%sp),%a3
	lea sfu_lt,%a2
	lea core_lock_value_code,%a4
.L759:
	move.l #-2147457116,%a0
	moveq #15,%d1
	add.l %a6,%a0
	move.b (%a0),%d0
	move.b (%a2,%a6.l),%d2
	move.b 12(%a2,%a6.l),%d3
	and.l %d1,%d0
	move.l %d0,%d1
	not.l %d1
	and.l %d2,%d1
	or.l %d3,%d1
	move.l %d0,%d3
	and.l %d2,%d3
	not.l %d2
	and.l %d0,%d2
	move.b %d1,12(%a2,%a6.l)
	move.l %d2,%d0
	not.l %d0
	move.b 12(%a2,%a6.l),%d1
	and.l %d1,%d0
	move.b %d0,12(%a2,%a6.l)
	tst.l %d2
	jeq .L753
	mvz.b sfu_codes+8,%d0
	move.l %d0,-(%sp)
	move.l %a6,-(%sp)
	jsr (%a4)
	move.l %d0,%d6
	addq.l #1,%d6
	mvz.b sfu_codes+9,%d0
	move.l %d0,-(%sp)
	move.l %a6,-(%sp)
	jsr (%a4)
	lea (16,%sp),%sp
	move.l %a6,%d1
	addq.l #1,%d0
	btst %d1,%d5
	jeq .L754
	move.l %d2,%d1
	subq.l #1,%d1
	and.l %d2,%d1
	tst.l %d1
	jne .L755
.L754:
	move.l %d6,%d1
.L756:
	move.l %a6,%d7
	sub.l %a0,%a0
	lsl.l #2,%d7
.L758:
	move.l %a0,%d6
	btst %d6,%d2
	jeq .L757
	move.l %d7,%d6
	add.l %a0,%d6
	move.b %d1,122(%a2,%d6.l*2)
	move.b %d0,123(%a2,%d6.l*2)
	move.w sfu_lt+24,%a1
	addq.l #1,%a1
	move.w %a1,sfu_lt+24
	move.w %a1,26(%a2,%d6.l*2)
.L757:
	addq.l #1,%a0
	mov3q.l #4,%d6
	cmp.l %a0,%d6
	jne .L758
.L753:
	or.l %d2,%d3
	addq.l #2,%a3
	moveq #12,%d0
	move.b %d3,(%a2,%a6.l)
	addq.l #1,%a6
	cmp.l %a6,%d0
	jne .L759
#APP
| 689 "sfu.c" 1
	move.w %d4,%sr
| 0 "" 2
#NO_APP
.L745:
	move.l 72(%sp),%d1
	btst #12,%d1
	jeq .L744
	move.l #-2147423764,%a0
.L761:
	move.w (%a0),%d0
	and.l #32766,%d0
	move.w %d0,(%a0)+
	cmp.l #-2147423756,%a0
	jne .L761
	mvz.w #4096,%d0
#APP
| 712 "sfu.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
.L744:
	movem.l (%sp),#23804
	lea (64,%sp),%sp
	rts
.L747:
	jsr core_pattern_now
	move.b sfu_codes+8,%d2
	move.b sfu_codes+9,%d3
	lea (40,%sp),%a0
	clr.l %d1
.L748:
	clr.b %d4
	clr.b (%a0)
	addq.l #1,%d1
	addq.l #2,%a0
	moveq #12,%d6
	move.b %d4,-1(%a0)
	cmp.l %d1,%d6
	jne .L748
	tst.l %d0
	jlt .L749
	mvz.b %d2,%d2
	moveq #41,%d1
	cmp.l %d2,%d1
	jcc .L749
	mvz.b %d3,%d4
	cmp.l %d4,%d1
	jcc .L749
	mvz.w #13101,%d6
	addq.l #1,%d0
	muls.l %d6,%d0
	move.l %d0,%a0
	add.l #1079816137,%a0
	lea (4752,%a0),%a1
.L752:
	move.b (%a0),%d0
	mvz.b %d0,%d1
	cmp.l %d2,%d1
	jeq .L750
	cmp.l %d4,%d1
	jne .L751
.L750:
	move.b 1(%a0),%d1
	moveq #11,%d6
	mvz.b %d1,%d5
	cmp.l %d5,%d6
	jcs .L751
	move.b 2(%a0),%d5
	jmi .L751
	eor.l %d3,%d0
	ext.w %d1
	addq.l #1,%d5
	mvz.w %d1,%d1
	lea 64(%sp,%d1.l*2),%a2
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	sub.l %d0,%a2
	move.b %d5,-24(%a2)
.L751:
	lea (66,%a0),%a0
	cmp.l %a0,%a1
	jne .L752
	jra .L749
.L762:
	clr.l %d5
	jra .L746
.L755:
	lea (%a2,%a6.l*2),%a0
	move.l %a6,%d1
	add.l #115,%d1
	move.b %d6,(%a2,%d1.l*2)
	moveq #1,%d6
	mvz.b (%a3),%d1
	move.b %d0,231(%a0)
	lea (%a2,%a6.l),%a0
	mvz.b 1(%a3),%d0
	move.b %d6,218(%a0)
	jra .L756
	.size	sfu_seq_step, .-sfu_seq_step
	.align	2
	.globl	sfu_adopt
	.type	sfu_adopt, @function
sfu_adopt:
	lea (-24,%sp),%sp
	move.l 28(%sp),%d1
	movem.l #15372,(%sp)
	move.l 32(%sp),%d3
	mov3q.l #1,%d2
	move.l 36(%sp),%a2
	move.l 40(%sp),%d0
	cmp.l %d1,%d2
	jne .L781
	tst.l %d0
	jeq .L782
	cmp.l #1474274827,%d0
	jeq .L783
	cmp.l #-788180868,%d0
	jne .L780
.L783:
	move.b 110(%a2),%d0
	moveq #127,%d2
	and.l %d2,%d0
	tst.l %d0
	jeq .L785
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l %d3,-(%sp)
	pea sc_sfx1
	jsr core_store_set
	lea (16,%sp),%sp
.L785:
	mvz.b 111(%a2),%d0
	lsr.l #1,%d0
	jeq .L780
	move.l %d3,32(%sp)
	movem.l (%sp),#15372
	mvs.b %d0,%d0
	clr.l 36(%sp)
	move.l %d0,40(%sp)
	move.l #sc_sfx2,%d0
	move.l %d0,28(%sp)
	lea (24,%sp),%sp
	jra core_store_set
.L782:
	mvz.b 124(%a2),%d0
	mov3q.l #4,%d1
	add.l #-35,%d0
	cmp.l %d0,%d1
	jcs .L783
	move.b 122(%a2),%d0
	move.b 123(%a2),%d1
	or.l %d1,%d0
	tst.b %d0
	jne .L783
	move.b 111(%a2),%d0
	move.b 110(%a2),%d1
	or.l %d1,%d0
	tst.b %d0
	jeq .L783
.L780:
	movem.l (%sp),#15372
	lea (24,%sp),%sp
	rts
.L781:
	subq.l #2,%d1
	tst.l %d1
	jne .L780
	tst.l %d0
	jne .L780
	lea (2070,%a2),%a3
	lea (f.1),%a4
	lea (2078,%a2),%a2
	lea core_store_set,%a5
.L788:
	mvz.b (%a3),%d0
	mvz.b 1(%a3),%d2
	lsl.l #8,%d0
	or.l %d0,%d2
	and.l #32512,%d0
	tst.l %d0
	jeq .L786
	move.l %d2,%d0
	lsr.l #8,%d0
	moveq #127,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	clr.l -(%sp)
	move.l %d3,-(%sp)
	move.l (%a4),-(%sp)
	jsr (%a5)
	lea (16,%sp),%sp
.L786:
	move.l %d2,%d0
	and.l #254,%d0
	tst.l %d0
	jeq .L787
	lsr.l #1,%d2
	moveq #127,%d0
	and.l %d2,%d0
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l %d3,-(%sp)
	move.l 16(%a4),-(%sp)
	jsr (%a5)
	lea (16,%sp),%sp
.L787:
	addq.l #2,%a3
	addq.l #4,%a4
	cmp.l %a2,%a3
	jne .L788
	mvz.w #4096,%d0
#APP
| 766 "sfu.c" 1
	or.l %d0,hook_gate+8
| 0 "" 2
#NO_APP
	jra .L780
	.size	sfu_adopt, .-sfu_adopt
	.align	2
	.globl	sfu_f_write
	.type	sfu_f_write, @function
sfu_f_write:
	link.w %fp,#-32
	movem.l #7196,(%sp)
	move.l 12(%fp),%d3
	pea -4(%fp)
	move.l 8(%fp),%a2
	move.l %d3,-(%sp)
	move.l 16(%fp),%d2
	move.l 20(%fp),%a3
	move.l 24(%fp),%a4
	jsr pq
	addq.l #8,%sp
	mov3q.l #-1,%d1
	cmp.l %d0,%d1
	jeq .L806
	tst.l %d0
	jlt .L811
	asr.l #8,%d2
	moveq #127,%d4
	cmp.l %d2,%d4
	jge .L808
	moveq #127,%d2
.L809:
	move.l -4(%fp),%d3
	moveq #12,%d1
	lea sfu_p,%a1
	muls.l %d3,%d1
	lea (%a1,%d1.l),%a0
	add.l %d0,%a0
	mvz.b 4246(%a0),%d1
	lea (4246,%a0),%a0
	cmp.l %d1,%d2
	jeq .L811
	move.b %d2,(%a0)
	mov3q.l #1,%d2
	lsl.l %d0,%d2
	move.l %d3,%d1
	add.l #2135,%d1
	move.w (%a1,%d1.l*2),%d0
	or.l %d2,%d0
	move.w %d0,(%a1,%d1.l*2)
.L811:
	movem.l -32(%fp),#7196
	mov3q.l #1,%d0
	unlk %fp
	rts
.L808:
	tst.l %d2
	jge .L809
	clr.l %d2
	jra .L809
.L806:
	move.l %d3,%d0
	mov3q.l #3,%d1
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcs .L812
	tst.l sfu_st+1034
	jeq .L811
	asr.l #8,%d2
	moveq #127,%d4
	cmp.l %d2,%d4
	jge .L813
	moveq #127,%d2
.L814:
	move.l %d0,%d1
	move.l %d0,%a0
	add.l #sfu_x+6684,%a0
	mvz.b (%a0),%d0
	asr.l #1,%d1
	cmp.l %d0,%d2
	jeq .L811
	mov3q.l #1,%d0
	lsl.l %d1,%d0
	move.b sfu_x+6688,%d1
	move.b %d2,(%a0)
	or.l %d1,%d0
	move.b %d0,sfu_x+6688
	jra .L811
.L813:
	tst.l %d2
	jge .L814
	clr.l %d2
	jra .L814
.L812:
	move.l %d3,%d1
	add.l #-14,%d1
	move.l %d1,-8(%fp)
	moveq #13,%d4
	cmp.l %d1,%d4
	jcs .L815
	move.l %d3,-(%sp)
	move.l %a2,-(%sp)
	jsr rd
	addq.l #8,%sp
	move.l %d0,%d4
	tst.l sfu_st+1034
	jeq .L811
	move.l %a2,-(%sp)
	addq.l #1,sfu_st+1030
	jsr see_fxset
	move.l %d4,%d0
	asr.l #8,%d0
	moveq #127,%d1
	and.l %d0,%d1
	move.l %d1,-(%sp)
	move.l %d2,-(%sp)
	move.l -8(%fp),-(%sp)
	jsr to_half
	move.l %d0,-(%sp)
	move.l %d4,-(%sp)
	move.l -8(%fp),-(%sp)
	jsr merge
	lea (28,%sp),%sp
	mov3q.l #1,%d4
	move.l %d0,%d2
	cmp.l -8(%fp),%d4
	jge .L816
	move.l %d3,%d0
	mov3q.l #6,%d4
	add.l #-16,%d0
	rems.l %d4,%d1:%d0
	tst.l %d1
	jne .L816
	mov3q.l #7,%d1
	cmp.l -8(%fp),%d1
	slt %d0
	lea sfu_x,%a0
	mvs.b %d0,%d0
	sub.l %d0,%a0
	move.l %d2,%d0
	asr.l #8,%d0
	move.b %d0,2088(%a0)
.L816:
	move.l -8(%fp),%d1
	moveq #37,%d0
	lea k_word,%a0
	mvz.b (%a0,%d1.l),%d4
	cmp.l %d4,%d0
	jcc .L815
	mov3q.l #1,%d0
	and.l %d1,%d0
	move.l 20(%a2),%a0
	move.l %d4,%d3
	lea (f.1),%a4
	add.l #-38,%d3
	lea core_store_set,%a3
	move.l (%a0),%a1
	move.l %a0,-(%sp)
	move.l 40(%a1),%a0
	move.l %d0,-8(%fp)
	jsr (%a0)
	move.l %d0,%a2
	move.l %d2,%d0
	lsr.l #8,%d0
	lea (-1866,%a2),%a2
	move.l %d0,-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	move.l (%a4,%d3.l*4),-(%sp)
	jsr (%a3)
	move.l %d2,%d0
	lsr.l #1,%d0
	moveq #127,%d1
	and.l %d0,%d1
	move.l %d4,%d0
	add.l #-34,%d0
	move.l %d1,-(%sp)
	clr.l -(%sp)
	move.l %a2,-(%sp)
	move.l (%a4,%d0.l*4),-(%sp)
	jsr (%a3)
	lea (36,%sp),%sp
	move.l -2147457096,%d0
	addq.l #1,%d0
	lea sfu_st,%a0
	cmp.l sfu_st+1070.l,%d0
	jne .L817
	move.l %d4,%d0
	add.l #493,%d0
	move.w (%a0,%d0.l*2),%d1
	tst.l -8(%fp)
	jeq .L818
	and.l #32512,%d1
	move.w #254,%d0
.L819:
	and.l %d2,%d0
	add.l #531,%d3
	or.l %d1,%d0
	move.w %d0,(%a0,%d3.l*2)
.L817:
	tst.l -8(%fp)
	jeq .L821
	mov3q.l #1,%d0
.L820:
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	jsr mark_trig
	lea (12,%sp),%sp
	jra .L811
.L818:
	and.l #254,%d1
	move.w #32512,%d0
	jra .L819
.L821:
	mvz.w #32768,%d0
	jra .L820
.L815:
	move.l %a4,24(%fp)
	move.l %a3,20(%fp)
	move.l %d2,16(%fp)
	move.l %d3,12(%fp)
	move.l %a2,8(%fp)
	movem.l -32(%fp),#7196
	unlk %fp
	jmp 1074438172
	.size	sfu_f_write, .-sfu_f_write
	.align	2
	.globl	sfu_s_lget
	.type	sfu_s_lget, @function
sfu_s_lget:
	lea (-16,%sp),%sp
	moveq #13,%d0
	movem.l #60,(%sp)
	move.l 24(%sp),%d3
	move.l %d3,%d4
	move.l 20(%sp),%d1
	add.l #-14,%d4
	move.l 28(%sp),%a0
	cmp.l %d4,%d0
	jcs .L823
	moveq #15,%d5
	cmp.l %d3,%d5
	jlt .L824
.L826:
	mov3q.l #-1,%d2
.L822:
	move.l %d2,%d0
	movem.l (%sp),#60
	lea (16,%sp),%sp
	rts
.L824:
	move.l %d3,%d0
	mov3q.l #6,%d5
	add.l #-16,%d0
	rems.l %d5,%d2:%d0
	mov3q.l #1,%d0
	cmp.l %d2,%d0
	jge .L826
.L823:
	move.l %a0,-(%sp)
	move.l %d3,-(%sp)
	move.l %d1,-(%sp)
	jsr sfu_s_lget0
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jlt .L822
	moveq #13,%d5
	cmp.l %d4,%d5
	jcs .L828
	move.l %d4,20(%sp)
	movem.l (%sp),#60
	move.l %d0,24(%sp)
	lea (16,%sp),%sp
	jra half_of
.L828:
	move.l %d3,-(%sp)
	jsr xmode
	addq.l #4,%sp
	tst.l %d0
	jeq .L822
	move.l %d2,24(%sp)
	move.l %d3,20(%sp)
	movem.l (%sp),#60
	lea (16,%sp),%sp
	jra x_knob
	.size	sfu_s_lget, .-sfu_s_lget
	.align	2
	.globl	sfu_f_lget
	.type	sfu_f_lget, @function
sfu_f_lget:
	link.w %fp,#-28
	move.l 16(%fp),%d1
	movem.l #60,(%sp)
	move.l 12(%fp),%d3
	pea -4(%fp)
	move.l 8(%fp),%d4
	move.l %d3,-(%sp)
	move.l %d1,-8(%fp)
	jsr pq
	addq.l #8,%sp
	move.l %d0,-12(%fp)
	addq.l #1,%d0
	tst.l %d0
	jne .L840
	move.l %d3,%d0
	subq.l #1,%d0
	lsr.l #2,%d0
	jeq .L830
	move.l %d3,%d2
	moveq #13,%d5
	add.l #-14,%d2
	cmp.l %d2,%d5
	jcs .L833
	moveq #15,%d0
	cmp.l %d3,%d0
	jge .L834
	move.l %d3,%d0
	mov3q.l #6,%d5
	add.l #-16,%d0
	rems.l %d5,%d1:%d0
	mov3q.l #1,%d0
	cmp.l %d1,%d0
	jge .L830
.L834:
	lea k_word,%a0
	moveq #37,%d1
	mvz.b (%a0,%d2.l),%d0
	cmp.l %d0,%d1
	jcs .L830
.L833:
	move.l -8(%fp),-(%sp)
	move.l %d3,-(%sp)
	moveq #13,%d5
	move.l %d4,-(%sp)
	jsr sfu_f_lget0
	lea (12,%sp),%sp
	move.l %d0,-12(%fp)
	cmp.l %d2,%d5
	jcs .L830
	tst.l %d0
	jlt .L830
	tst.l sfu_st+1034
	jne .L838
	move.l %d2,8(%fp)
	movem.l -28(%fp),#60
	move.l %d0,12(%fp)
	unlk %fp
	jra half_of
.L838:
	tst.b sfu_st+1026.l
	jeq .L839
	move.l %d4,-(%sp)
	jsr sync
	addq.l #4,%sp
.L839:
	move.l -12(%fp),-(%sp)
	move.l %d2,-(%sp)
	jsr half_of
	addq.l #8,%sp
	move.l %d2,8(%fp)
	movem.l -28(%fp),#60
	move.l %d0,12(%fp)
	unlk %fp
	jra to_knob
.L840:
	mov3q.l #-1,-12(%fp)
.L830:
	movem.l -28(%fp),#60
	move.l -12(%fp),%d0
	unlk %fp
	rts
	.size	sfu_f_lget, .-sfu_f_lget
	.align	2
	.globl	sfu_s_lset
	.type	sfu_s_lset, @function
sfu_s_lset:
	lea (-24,%sp),%sp
	moveq #13,%d0
	movem.l #252,(%sp)
	move.l 32(%sp),%d3
	move.l %d3,%d4
	move.l 28(%sp),%d5
	add.l #-14,%d4
	move.l 36(%sp),%d2
	move.l 40(%sp),%d6
	cmp.l %d4,%d0
	jcs .L842
	moveq #15,%d7
	cmp.l %d3,%d7
	jge .L844
	move.l %d3,%d0
	mov3q.l #6,%d7
	add.l #-16,%d0
	rems.l %d7,%d1:%d0
	mov3q.l #1,%d0
	cmp.l %d1,%d0
	jge .L844
	move.l %d6,-(%sp)
	move.l %d3,-(%sp)
	move.l %d5,-(%sp)
	addq.l #1,sfu_st+1030
	jsr sfu_s_lget0
	lea (12,%sp),%sp
	tst.l %d0
	jge .L846
	move.l %d3,-(%sp)
	move.l %d5,-(%sp)
	jsr 1074433530
	addq.l #8,%sp
.L846:
	move.l %d2,-(%sp)
	move.l %d0,-(%sp)
	move.l %d4,-(%sp)
	jsr merge
	lea (12,%sp),%sp
	move.l %d0,%d2
.L847:
	move.l %d6,40(%sp)
	move.l %d2,36(%sp)
	move.l %d3,32(%sp)
	move.l %d5,28(%sp)
	movem.l (%sp),#252
	lea (24,%sp),%sp
	jra sfu_s_lset0
.L842:
	move.l %d3,-(%sp)
	jsr xmode
	addq.l #4,%sp
	tst.l %d0
	jeq .L847
	move.l %d6,-(%sp)
	move.l %d3,-(%sp)
	move.l %d5,-(%sp)
	jsr sfu_s_lget0
	lea (12,%sp),%sp
	move.l %d0,%d4
	tst.l %d0
	jge .L848
	move.l %d3,-(%sp)
	move.l %d5,-(%sp)
	jsr 1074433530
	addq.l #8,%sp
	move.l %d0,%d4
.L848:
	move.l %d2,-(%sp)
	move.l %d3,-(%sp)
	jsr x_half
	addq.l #8,%sp
	move.l %d3,%a0
	add.l #sfu_x,%a0
	move.l %d0,%d2
	tst.b 6223(%a0)
	jeq .L847
	tst.l %d4
	jlt .L847
	and.l #32512,%d2
	and.l #224,%d4
	or.l %d4,%d2
	jra .L847
.L844:
	movem.l (%sp),#252
	clr.l %d0
	lea (24,%sp),%sp
	rts
	.size	sfu_s_lset, .-sfu_s_lset
	.align	2
	.globl	sfu_tls
	.type	sfu_tls, @function
sfu_tls:
	link.w %fp,#-32
	move.l 8(%fp),%a0
	move.l #1074543510,%a1
	movem.l #1084,(%sp)
	cmp.l (%a0),%a1
	jne .L855
.L857:
	clr.l %d0
.L854:
	movem.l -32(%fp),#1084
	unlk %fp
	rts
.L855:
	move.l 8(%fp),%a0
	moveq #41,%d0
	move.l 12(%a0),%d3
	cmp.l %d3,%d0
	jcs .L857
	moveq #63,%d1
	cmp.l 8(%a0),%d1
	jcs .L857
	tst.w 18(%a0)
	jlt .L857
	move.l 4(%a0),%a0
	move.l 64(%a0),%d5
	move.l %a0,-(%sp)
	jsr pat_locks
	addq.l #4,%sp
	move.l %d0,%d2
	tst.l %d0
	jeq .L857
	mvz.w #5674,%d0
	move.l 8(%fp),%a0
	move.l %d2,%a2
	muls.l %d5,%d0
	add.l %d0,%a2
	tst.b 23(%a0)
	jeq .L860
	mov3q.l #2,%d4
.L858:
	pea -8(%fp)
	pea 5632(%a2)
	move.l %a2,-(%sp)
	jsr track_rows
	lea (12,%sp),%sp
	move.l %d0,-12(%fp)
	move.l %d3,%d0
	asr.l #5,%d0
	move.l -8(%fp,%d0.l*4),%d1
	moveq #31,%d0
	and.l %d3,%d0
	btst %d0,%d1
	jeq .L861
	add.l %d3,%a2
	tst.b 5632(%a2)
	jne .L857
	mov3q.l #1,%d0
	cmp.l %d4,%d0
	jeq .L857
.L859:
	move.l %d5,-(%sp)
	move.l -12(%fp),%d1
	sub.l %d0,%d1
	add.l %d1,%d4
	move.l %d2,-(%sp)
	jsr rows_but
	addq.l #8,%sp
	moveq #71,%d1
	add.l %d4,%d0
	cmp.l %d0,%d1
	jge .L857
	jsr (refuse.isra.0)
	mov3q.l #1,%d0
	jra .L854
.L860:
	mov3q.l #1,%d4
	jra .L858
.L861:
	clr.l %d0
	jra .L859
	.size	sfu_tls, .-sfu_tls
	.align	2
	.globl	sfu_tgpaste
	.type	sfu_tgpaste, @function
sfu_tgpaste:
	link.w %fp,#-100
	move.l 8(%fp),%a0
	movem.l #3324,(%sp)
	move.l 12(%fp),%a1
	clr.l -50(%fp)
	move.l 64(%a0),%d3
	move.l 8(%a1),%d4
	move.l %a0,-(%sp)
	clr.l -46(%fp)
	jsr pat_locks
	addq.l #4,%sp
	move.l %d0,%d2
	tst.l %d0
	jeq .L869
	mvz.w #5674,%d0
	move.l %d2,%a3
	mov3q.l #1,%d5
	pea -58(%fp)
	muls.l %d3,%d0
	add.l %d0,%a3
	lea (5632,%a3),%a2
	move.l %a2,-(%sp)
	move.l %a3,-(%sp)
	jsr track_rows
	lea (12,%sp),%sp
	move.l 12(%fp),%a1
	move.l %d0,-64(%fp)
	move.l 4(%a1),%a0
	move.l %a0,-68(%fp)
.L870:
	cmp.l -68(%fp),%d4
	jne .L873
	clr.l -54(%fp)
	clr.l -58(%fp)
	lea (84,%a3),%a1
	clr.l %d0
	mov3q.l #1,%d5
.L877:
	move.l %d0,%d1
	asr.l #5,%d1
	move.l -50(%fp,%d1.l*4),%d6
	moveq #31,%d1
	and.l %d0,%d1
	btst %d1,%d6
	jne .L874
	tst.l (%a1)
	jle .L874
	lea (-84,%a1),%a3
	clr.l %d1
.L876:
	tst.w (%a3,%d1.l*2)
	jlt .L875
	moveq #31,%d6
	and.l %d1,%d6
	move.l %d6,%d7
	move.l %d5,%d6
	lsl.l %d7,%d6
	move.l %d1,%d7
	asr.l #5,%d7
	move.l %d7,-68(%fp)
	or.l %d6,-58(%fp,%d7.l*4)
.L875:
	addq.l #1,%d1
	moveq #42,%d6
	cmp.l %d1,%d6
	jne .L876
.L874:
	addq.l #1,%d0
	lea (88,%a1),%a1
	moveq #64,%d7
	cmp.l %d0,%d7
	jne .L877
	clr.l %d1
.L878:
	lea (%a2,%d1.l),%a1
	moveq #42,%d0
	move.b (%a1),-42(%fp,%d1.l)
	addq.l #1,%d1
	cmp.l %d1,%d0
	jne .L878
	mov3q.l #1,%d6
.L879:
	cmp.l %a0,%d4
	jne .L885
	clr.l %d4
	clr.l %d1
.L888:
	move.l %d1,%d0
	asr.l #5,%d0
	move.l -58(%fp,%d0.l*4),%d5
	moveq #31,%d0
	and.l %d1,%d0
	btst %d0,%d5
	jeq .L886
	tst.b -42(%fp,%d1.l)
	jeq .L891
	mov3q.l #2,%d0
.L887:
	add.l %d0,%d4
.L886:
	addq.l #1,%d1
	moveq #42,%d6
	cmp.l %d1,%d6
	jne .L888
	cmp.l -64(%fp),%d4
	jgt .L889
.L869:
	clr.l %d0
.L868:
	movem.l -100(%fp),#3324
	unlk %fp
	rts
.L873:
	move.l -68(%fp),%a1
	tst.b 4(%a1)
	jne .L871
	tst.b 5(%a1)
	jeq .L872
.L871:
	move.l -68(%fp),%a1
	moveq #63,%d0
	move.l (%a1),%d1
	cmp.l %d1,%d0
	jcs .L872
	move.l %d1,%d0
	moveq #31,%d6
	and.l %d6,%d1
	move.l %d5,%d6
	asr.l #5,%d0
	lsl.l %d1,%d6
	or.l %d6,-50(%fp,%d0.l*4)
.L872:
	moveq #64,%d7
	add.l %d7,-68(%fp)
	jra .L870
.L885:
	tst.b 4(%a0)
	jne .L880
	tst.b 5(%a0)
	jne .L880
.L884:
	lea (64,%a0),%a0
	jra .L879
.L880:
	move.l 56(%a0),%d1
	move.l 52(%a0),%a1
	move.l %d1,-68(%fp)
.L881:
	cmp.l -68(%fp),%a1
	jeq .L884
	move.l 4(%a1),%d1
	moveq #41,%d5
	cmp.l %d1,%d5
	jcs .L882
	tst.l (%a1)
	jlt .L882
	lea (8,%a1),%a2
	move.b (%a2),-42(%fp,%d1.l)
	tst.w 2(%a1)
	jlt .L882
	move.l %d1,%d0
	moveq #31,%d5
	and.l %d5,%d1
	move.l %d6,%d5
	asr.l #5,%d0
	lsl.l %d1,%d5
	or.l %d5,-58(%fp,%d0.l*4)
.L882:
	lea (12,%a1),%a1
	jra .L881
.L891:
	mov3q.l #1,%d0
	jra .L887
.L889:
	move.l %d3,-(%sp)
	moveq #71,%d7
	move.l %d2,-(%sp)
	jsr rows_but
	addq.l #8,%sp
	add.l %d4,%d0
	cmp.l %d0,%d7
	jge .L869
	jsr (refuse.isra.0)
	mov3q.l #1,%d0
	jra .L868
	.size	sfu_tgpaste, .-sfu_tgpaste
	.align	2
	.globl	sfu_pgpaste
	.type	sfu_pgpaste, @function
sfu_pgpaste:
	link.w %fp,#-48
	move.l 8(%fp),%a0
	movem.l #3324,(%sp)
	move.l 12(%fp),%d6
	move.l %d6,%a1
	move.l 64(%a0),%d3
	move.l 6596(%a1),%d5
	move.l %a0,-(%sp)
	jsr pat_locks
	addq.l #4,%sp
	move.l %d0,%d2
	tst.l %d0
	jeq .L903
	jsr 1075312702
	move.l %d0,-(%sp)
	jsr 1074455590
	move.l %d0,-(%sp)
	jsr 1074490046
	addq.l #8,%sp
	moveq #48,%d1
	move.l %d0,%d7
	move.l %d5,%d0
	lsl.l #4,%d0
	cmp.l %d0,%d1
	jcc .L904
.L903:
	clr.l %d0
.L902:
	movem.l -48(%fp),#3324
	unlk %fp
	rts
.L904:
	move.l %d7,%d0
	moveq #48,%d1
	lsl.l #4,%d0
	cmp.l %d0,%d1
	jcs .L903
	mvz.w #5674,%d0
	move.l %d2,%d4
	pea -8(%fp)
	mulu.w #1408,%d5
	muls.l %d3,%d0
	add.l %d0,%d4
	move.l %d4,%a2
	lea (5632,%a2),%a2
	move.l %a2,-(%sp)
	move.l %d4,-(%sp)
	jsr track_rows
	clr.l -4(%fp)
	clr.l -8(%fp)
	lea (12,%sp),%sp
	move.l %d7,%d1
	neg.l %d1
	move.l %d6,%a0
	add.l %d5,%a0
	move.l %d0,-12(%fp)
	lsl.l #4,%d1
	sub.l %a1,%a1
	lea (921,%a0),%a0
.L911:
	moveq #15,%d6
	cmp.l %d1,%d6
	jcs .L906
	moveq #88,%d0
	muls.l %d1,%d0
	move.l %a0,%d5
	add.l %d0,%d5
.L907:
	move.l %d5,%a3
	tst.l 84(%a3)
	jle .L908
	clr.l %d0
.L910:
	move.l %d5,%a3
	tst.w (%a3,%d0.l*2)
	jlt .L909
	moveq #31,%d6
	mov3q.l #1,%d7
	and.l %d0,%d6
	lsl.l %d6,%d7
	move.l %d0,%d6
	asr.l #5,%d6
	or.l %d7,-8(%fp,%d6.l*4)
.L909:
	addq.l #1,%d0
	moveq #42,%d7
	cmp.l %d0,%d7
	jne .L910
.L908:
	addq.l #1,%d1
	lea (88,%a1),%a1
	cmp.l #5632,%a1
	jne .L911
	clr.l -16(%fp)
	clr.l %d1
.L914:
	move.l %d1,%d0
	asr.l #5,%d0
	move.l -8(%fp,%d0.l*4),%d4
	moveq #31,%d0
	and.l %d1,%d0
	btst %d0,%d4
	jeq .L912
	tst.b (%a2,%d1.l)
	jeq .L915
	mov3q.l #2,%d0
.L913:
	add.l %d0,-16(%fp)
.L912:
	addq.l #1,%d1
	moveq #42,%d0
	cmp.l %d1,%d0
	jne .L914
	move.l -12(%fp),%d1
	cmp.l -16(%fp),%d1
	jge .L903
	move.l %d3,-(%sp)
	moveq #71,%d6
	move.l %d2,-(%sp)
	jsr rows_but
	addq.l #8,%sp
	add.l -16(%fp),%d0
	cmp.l %d0,%d6
	jge .L903
	jsr (refuse.isra.0)
	mov3q.l #1,%d0
	jra .L902
.L906:
	move.l %d4,%d5
	add.l %a1,%d5
	jra .L907
.L915:
	mov3q.l #1,%d0
	jra .L913
	.size	sfu_pgpaste, .-sfu_pgpaste
	.align	2
	.globl	sfu_tkpaste
	.type	sfu_tkpaste, @function
sfu_tkpaste:
	lea (-32,%sp),%sp
	movem.l #16444,(%sp)
	move.l 36(%sp),%a0
	move.l 64(%a0),%d3
	move.l %a0,-(%sp)
	jsr pat_locks
	addq.l #4,%sp
	move.l %d0,%a6
	tst.l %d0
	jne .L926
.L928:
	clr.l %d0
.L925:
	movem.l (%sp),#16444
	lea (32,%sp),%sp
	rts
.L926:
	mvz.w #5674,%d0
	move.l %sp,%d5
	add.l #24,%d5
	move.l %d5,-(%sp)
	move.l #track_rows,%d2
	move.l %d2,%a0
	muls.l %d3,%d0
	add.l %a6,%d0
	move.l %d0,%d4
	add.l #5632,%d4
	move.l %d4,-(%sp)
	move.l %d0,-(%sp)
	jsr (%a0)
	move.l %d0,32(%sp)
	move.l %d5,-(%sp)
	move.l %d4,-(%sp)
	move.l 60(%sp),%a0
	lea (921,%a0),%a0
	move.l %a0,-(%sp)
	move.l %d2,%a0
	jsr (%a0)
	lea (24,%sp),%sp
	move.l %d0,%d2
	cmp.l 20(%sp),%d0
	jle .L928
	move.l %d3,-(%sp)
	move.l %a6,-(%sp)
	jsr rows_but
	addq.l #8,%sp
	moveq #71,%d1
	add.l %d2,%d0
	cmp.l %d0,%d1
	jge .L928
	jsr (refuse.isra.0)
	mov3q.l #1,%d0
	jra .L925
	.size	sfu_tkpaste, .-sfu_tkpaste
	.align	2
	.globl	sfu_f_lset
	.type	sfu_f_lset, @function
sfu_f_lset:
	link.w %fp,#-28
	move.l 12(%fp),%d1
	movem.l #124,(%sp)
	pea -4(%fp)
	move.l %d1,-(%sp)
	move.l 8(%fp),%d5
	move.l 16(%fp),%d3
	move.l %d1,-8(%fp)
	move.l 20(%fp),%d6
	jsr pq
	addq.l #8,%sp
	addq.l #1,%d0
	tst.l %d0
	jne .L931
	move.l -8(%fp),%d0
	subq.l #1,%d0
	lsr.l #2,%d0
	jeq .L931
	move.l -8(%fp),%d4
	moveq #13,%d2
	add.l #-14,%d4
	cmp.l %d4,%d2
	jcs .L933
	moveq #15,%d0
	cmp.l -8(%fp),%d0
	jge .L934
	move.l -8(%fp),%d0
	mov3q.l #6,%d2
	add.l #-16,%d0
	rems.l %d2,%d1:%d0
	mov3q.l #1,%d0
	cmp.l %d1,%d0
	jge .L931
.L934:
	lea k_word,%a0
	moveq #37,%d1
	mvz.b (%a0,%d4.l),%d0
	cmp.l %d0,%d1
	jcs .L931
	tst.l sfu_st+1034
	jeq .L931
	move.l %d6,-(%sp)
	move.l -8(%fp),-(%sp)
	move.l %d5,-(%sp)
	addq.l #1,sfu_st+1030
	jsr sfu_f_lget0
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jge .L935
	move.l -8(%fp),-(%sp)
	move.l %d5,-(%sp)
	jsr 1074433680
	addq.l #8,%sp
	move.l %d0,%d2
.L935:
	clr.l -(%sp)
	move.l %d3,-(%sp)
	move.l %d4,-(%sp)
	jsr to_half
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	jsr merge
	lea (24,%sp),%sp
	move.l %d0,%d3
.L933:
	move.l -8(%fp),%d2
	move.l %d6,20(%fp)
	move.l %d3,16(%fp)
	move.l %d2,12(%fp)
	move.l %d5,8(%fp)
	movem.l -28(%fp),#124
	unlk %fp
	jra sfu_f_lset0
.L931:
	movem.l -28(%fp),#124
	clr.l %d0
	unlk %fp
	rts
	.size	sfu_f_lset, .-sfu_f_lset
	.align	2
	.globl	sfu_get
	.type	sfu_get, @function
sfu_get:
	lea (-20,%sp),%sp
	movem.l #7180,(%sp)
	move.l 24(%sp),%a2
	move.l 28(%sp),%d2
	move.l 32(%sp),%d3
	move.l (%a2),%a0
	mov3q.l #-1,-(%sp)
	move.l %a2,-(%sp)
	move.l 160(%a0),%a0
	jsr (%a0)
	addq.l #8,%sp
	move.l %d0,%a3
	move.l (%a3),%a4
	tst.l sfu_st+1034
	jeq .L937
	move.l %d2,%d0
	moveq #11,%d1
	add.l #-16,%d0
	cmp.l %d0,%d1
	jcc .L938
	add.l #15,%d0
	lsr.l #2,%d0
	jne .L937
.L938:
	move.l %a2,sfu_p+4308
	move.l (%a2),sfu_p+4312
.L939:
	tst.l %d3
	jlt .L940
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l %a3,-(%sp)
	move.l 60(%a4),%a0
	jsr (%a0)
	lea (12,%sp),%sp
	tst.l %d0
	jge .L936
.L940:
	move.l %d2,28(%sp)
	move.l %a3,24(%sp)
	move.l 40(%a4),%a1
	movem.l (%sp),#7180
	lea (20,%sp),%sp
	jmp (%a1)
.L937:
	move.l %d2,%d0
	add.l #-14,%d0
	lsr.l #1,%d0
	jne .L939
	move.l %a2,sfu_st+1112
	move.l (%a2),sfu_st+1116
	jra .L939
.L936:
	movem.l (%sp),#7180
	lea (20,%sp),%sp
	rts
	.size	sfu_get, .-sfu_get
	.align	2
	.globl	sfu_enc
	.type	sfu_enc, @function
sfu_enc:
	move.l 8(%sp),%a0
	addq.l #1,sfu_st+1052
	tst.l %a0
	jeq .L943
	move.l 12(%a0),%d0
	mov3q.l #5,%d1
	cmp.l %d0,%d1
	jcs .L943
	move.b %d0,sfu_st+1060
	mov3q.l #1,%d0
	or.l -66650100,%d0
	move.l %d0,sfu_st+1048
.L943:
	clr.l %d0
	rts
	.size	sfu_enc, .-sfu_enc
	.align	2
	.globl	sfu_key
	.type	sfu_key, @function
sfu_key:
	move.l -66650100,%d1
	lea (-24,%sp),%sp
	movem.l #124,(%sp)
	move.l 32(%sp),%a0
	move.l %d1,20(%sp)
	tst.b sfu_st+1026.l
	jeq .L969
	move.l 12(%a0),%d0
	mov3q.l #1,%d3
	and.l 16(%a0),%d3
	moveq #49,%d1
	mvz.b %d0,%d0
	cmp.l %d0,%d1
	jeq .L970
	moveq #50,%d1
	cmp.l %d0,%d1
	jeq .L971
	cmp.l #128,%d0
	jeq .L972
	moveq #66,%d1
	cmp.l %d0,%d1
	jne .L951
	mov3q.l #2,%d1
.L950:
	move.b sfu_p+4278,%d0
	tst.l %d3
	jeq .L952
	or.l %d1,%d0
.L953:
	move.b %d0,sfu_p+4278
.L951:
	clr.l %d6
.L954:
	clr.l -(%sp)
	move.l 24(%sp),-(%sp)
	jsr timed
	addq.l #8,%sp
.L947:
	move.l %d6,%d0
	movem.l (%sp),#124
	lea (24,%sp),%sp
	rts
.L972:
	mov3q.l #1,%d1
	jra .L950
.L952:
	not.l %d1
	and.l %d1,%d0
	jra .L953
.L970:
	clr.l %d2
.L949:
	move.b sfu_p+4276,%d4
	move.b sfu_p+4277,%d1
	move.l #sfu_p,%d5
	tst.l %d3
	jne .L955
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	mvz.b %d1,%d3
	asr.l %d2,%d3
	mov3q.l #1,%d6
	and.l %d3,%d6
	not.l %d0
	and.l %d0,%d4
	move.b %d4,sfu_p+4276
	btst #0,%d3
	jeq .L954
	and.l %d1,%d0
	move.b %d0,sfu_p+4277
	jra .L954
.L971:
	mov3q.l #1,%d2
	jra .L949
.L955:
	mvz.b %d4,%d0
	asr.l %d2,%d0
	mov3q.l #1,%d6
	and.l %d0,%d6
	btst #0,%d0
	jeq .L958
	mvz.b %d1,%d1
	asr.l %d2,%d1
	mov3q.l #1,%d6
	and.l %d1,%d6
	jra .L954
.L958:
	mov3q.l #1,%d3
	lsl.l %d2,%d3
	move.l %d3,%d0
	not.l %d0
	and.l %d1,%d0
	or.l %d3,%d4
	move.b %d0,sfu_p+4277
	move.b %d4,sfu_p+4276
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L959
	tst.b sfu_p+4278.l
	jne .L954
	tst.l sfu_p+4704
	jne .L954
	move.l sfu_p+4700,%d4
	tst.l %d4
	jeq .L962
	move.l %d5,%a0
	add.l %d2,%a0
	mvz.b 4242(%a0),%d0
	lsr.l #1,%d0
	jeq .L962
	move.l sfu_p+4308,%a0
	tst.l %a0
	jeq .L962
	move.l sfu_p+4312,%a1
	cmp.l (%a0),%a1
	jne .L962
	move.l %a0,-(%sp)
	jsr core_held_kind
	addq.l #4,%sp
	tst.l %d0
	jeq .L959
	move.l %d4,%a1
	moveq #16,%d0
	move.l 28(%a1),%a0
	add.l #20,%d4
	move.l sfu_p+4308,%d1
.L963:
	tst.l %a0
	jeq .L959
	cmp.l %a0,%d4
	jeq .L959
	cmp.l 8(%a0),%d1
	jne .L964
	move.l sfu_p+4312,%a0
	clr.l -(%sp)
	move.l %d1,-(%sp)
	move.l 156(%a0),%a0
	jsr (%a0)
	addq.l #8,%sp
	tst.l %d2
	jne .L966
	moveq #16,%d1
.L967:
	cmp.l %d0,%d1
	jeq .L965
.L959:
	tst.b sfu_p+4278.l
	jne .L954
	tst.l sfu_p+4704
	jne .L954
.L962:
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L954
	move.l sfu_p+4700,%d1
	tst.l %d1
	jeq .L954
	move.l %d5,%d4
	add.l %d2,%d4
	move.l %d4,%a0
	mvz.b 4240(%a0),%d0
	mvz.b 4242(%a0),%d5
	addq.l #1,%d0
	cmp.l %d0,%d5
	jle .L954
	move.l %d1,-(%sp)
	jsr top_page
	addq.l #4,%sp
	move.l %d2,%d1
	addq.l #1,%d1
	cmp.l %d0,%d1
	jne .L954
	move.l %d4,%a1
	mov3q.l #1,%d6
	mvz.b 4240(%a1),%d0
	move.l %d0,%a0
	pea 1(%a0)
	move.l %d2,-(%sp)
	jsr page_set
	move.b sfu_p+4277,%d0
	move.l sfu_p+4308,-(%sp)
	addq.l #1,sfu_p+4296
	or.l %d0,%d3
	move.b %d3,sfu_p+4277
	jsr 1074234644
	move.l sfu_p+4308,-(%sp)
	jsr retitle
	lea (16,%sp),%sp
	jra .L954
.L966:
	moveq #22,%d1
	jra .L967
.L964:
	move.l (%a0),%a0
	subq.l #1,%d0
	tst.l %d0
	jne .L963
	jra .L959
.L965:
	mov3q.l #3,-(%sp)
	move.l %d2,%a0
	pea 28(%a0)
	jsr nl_say
	addq.l #8,%sp
	jra .L959
.L969:
	clr.l %d6
	jra .L947
	.size	sfu_key, .-sfu_key
	.align	2
	.globl	sfu_project
	.type	sfu_project, @function
sfu_project:
	jsr latch_forget
	tst.l 4(%sp)
	jeq .L991
	moveq #1,%d0
	move.b %d0,sfu_st+1102
.L991:
	rts
	.size	sfu_project, .-sfu_project
	.align	2
	.globl	sfu_dump_conv
	.type	sfu_dump_conv, @function
sfu_dump_conv:
	move.l %d2,-(%sp)
	move.l 8(%sp),%a0
	move.b sfu_codes+8,%d0
	move.b sfu_codes+9,%d1
	tst.l %a0
	jeq .L996
	mvz.b %d0,%d0
	moveq #41,%d2
	cmp.l %d0,%d2
	jge .L996
	mvz.b %d1,%d1
	cmp.l %d1,%d2
	jge .L996
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	pea 8337(%a0)
	jsr sfx_relabel
	lea (12,%sp),%sp
	add.l %d0,sfu_st+1120
.L996:
	move.l (%sp)+,%d2
	rts
	.size	sfu_dump_conv, .-sfu_dump_conv
	.align	2
	.globl	sfu_tick
	.type	sfu_tick, @function
sfu_tick:
	link.w %fp,#-68
	move.l sfu_st+1034,%d0
	movem.l #15420,(%sp)
	move.l -66650100,%d3
	tst.l %d0
	jne .L1002
	clr.l %d1
.L1003:
	move.l %d1,%a0
	add.l #sfu_x,%a0
	clr.l (%a0)
	addq.l #4,%d1
	cmp.l #7940,%d1
	jne .L1003
.L1004:
	move.l %d0,%a0
	add.l #sfu_p,%a0
	clr.l (%a0)
	addq.l #4,%d0
	cmp.l #4736,%d0
	jne .L1004
.L1002:
	addq.l #1,sfu_st+1034
	tst.b sfu_st+1026.l
	jne .L1005
	tst.l 1100664624
	jeq .L1006
	tst.l 1100635224
	jeq .L1006
	mvz.w #410,%d2
	lea copy_desc,%a3
	sub.l %a2,%a2
	lea set_rec,%a5
	move.l %a3,%a4
.L1008:
	move.l %a2,-(%sp)
	jsr (%a5)
	addq.l #4,%sp
	mov3q.l #1,%d0
	cmp.l %a2,%d0
	jlt .L1064
	moveq #60,%d0
.L1007:
	move.l %d0,-(%sp)
	pea 14(%a2)
	jsr (%a3)
	addq.l #1,%a2
	addq.l #8,%sp
	moveq #14,%d1
	cmp.l %a2,%d1
	jne .L1008
	clr.l %d2
	lea set_bw_rec,%a2
.L1009:
	move.l %d2,-(%sp)
	jsr (%a2)
	pea 410.w
	addq.l #1,%d2
	move.l %d2,-(%sp)
	jsr (%a4)
	lea (12,%sp),%sp
	mov3q.l #4,%d4
	cmp.l %d2,%d4
	jne .L1009
	tst.l sfu_x+6694
	jne .L1010
	moveq #127,%d5
	move.b %d5,sfu_x+6687
	move.b %d5,sfu_x+6685
.L1010:
	move.l #1100664624,%a0
	move.l (%a0),sfu_x+2136
	move.l #sfu_p10_text,%d4
	move.l %d4,1100632200
	move.l #sfu_route_text,%d1
	clr.b %d4
	lea sfu_type1_text,%a1
	move.l #sfu_type2_text,%d0
	move.l #sfu_p00_text,%d2
	move.l %a1,1100631528
	move.l #sfu_p01_text,%d5
	lea sfu_p11_text,%a0
	lea sfu_p02_text,%a1
	move.l %d0,1100632032
	move.l #sfu_p12_text,%d0
	move.l %d1,1100631612
	move.l %d1,1100632116
	move.l #sfu_p03_text,%d1
	move.l %d2,1100631696
	move.l #sfu_p13_text,%d2
	move.l %a0,1100632284
	move.l %a1,1100631864
	move.l %d0,1100632368
	move.l %d1,1100631948
	move.l %d2,1100632452
	move.l %d5,1100631780
	lea sfu_st,%a0
	clr.l %d2
	lea sfu_x,%a1
	move.l sfu_x+2316,%d1
	move.l %d1,%d0
.L1012:
	tst.b (%a0)
	jeq .L1011
	lea (%a1,%d0.l),%a2
	addq.l #1,%d0
	move.b %d2,2188(%a2)
	moveq #1,%d4
.L1011:
	addq.l #1,%d2
	addq.l #8,%a0
	cmp.l #128,%d2
	jne .L1012
	tst.b %d4
	jeq .L1013
	move.l %d0,sfu_x+2316
	move.l %d0,%d1
.L1013:
	lea sfu_x+2188,%a0
	clr.l %d0
.L1014:
	cmp.l %d0,%d1
	jgt .L1015
	move.l %d1,sfu_x+2452
	clr.l %d0
	lea sfu_x+2564,%a0
.L1016:
	clr.b %d4
	moveq #14,%d5
	move.b %d4,(%a0,%d0.l)
	addq.l #1,%d0
	cmp.l %d0,%d5
	jne .L1016
	mov3q.l #2,-(%sp)
	mov3q.l #1,-(%sp)
	mov3q.l #2,-(%sp)
	lea set_look,%a2
	jsr (%a2)
	mov3q.l #2,-(%sp)
	mov3q.l #1,-(%sp)
	pea 8.w
	jsr (%a2)
	mov3q.l #2,-(%sp)
	mov3q.l #3,-(%sp)
	mov3q.l #3,-(%sp)
	jsr (%a2)
	lea (32,%sp),%sp
	mov3q.l #2,(%sp)
	mov3q.l #3,-(%sp)
	pea 9.w
	jsr (%a2)
	jsr relabel
	lea (12,%sp),%sp
	moveq #1,%d0
	lea sfu_sysex,%a0
	move.l %a0,1075551832
	move.l #1397119061,%a1
	move.l %a1,1075551828
	move.b %d0,sfu_st+1026
.L1005:
	move.l sfu_x+2320,%d0
	mov3q.l #1,%d1
	and.l %d0,%d1
	btst #0,%d0
	jne .L1017
	cmp.l sfu_x+2456.l,%d0
	jeq .L1017
	move.l sfu_x+2316,%a0
	lea sfu_x+2188,%a1
.L1018:
	cmp.l %a0,%d1
	jeq .L1019
	cmp.l #128,%d1
	jne .L1020
.L1019:
	cmp.l sfu_x+2320.l,%d0
	jne .L1017
	tst.l %a0
	jeq .L1017
	moveq #1,%d1
	move.l %a0,sfu_x+2452
	move.l 8(%fp),%a0
	move.l %d0,sfu_x+2456
	move.b %d1,32(%a0)
.L1017:
	move.l sfu_x+2132,%d0
	tst.l %d0
	jeq .L1021
	move.l %d0,-(%sp)
	move.l sfu_x+2160,%d2
	jsr sync
	addq.l #4,%sp
	cmp.l sfu_x+2160.l,%d2
	jeq .L1022
.L1156:
	moveq #1,%d0
	move.l 8(%fp),%a0
	move.b %d0,32(%a0)
.L1022:
	move.l 8(%fp),%a1
	clr.l %d2
	lea sfu_p,%a2
	move.l %a2,%a3
	move.l %a1,-(%sp)
	move.l %a1,sfu_p+4700
	jsr top_page
	addq.l #4,%sp
	lea sfu_p+4240,%a4
	move.b %d0,sfu_p+4275
.L1025:
	move.l %d2,%d4
	addq.l #1,%d4
	tst.b (%a4,%d2.l)
	jeq .L1023
	mvz.b sfu_p+4275,%d0
	cmp.l %d0,%d4
	jne .L1024
	mov3q.l #1,%d0
	cmp.l 1094562388.l,%d0
	jne .L1024
	move.l 4708(%a3),%d1
	cmp.l -2147457096.l,%d1
	jne .L1024
	move.l %d2,-(%sp)
	jsr kitsig
	addq.l #4,%sp
	cmp.l 4716(%a3),%d0
	jeq .L1023
.L1024:
	clr.l -(%sp)
	move.l %d2,-(%sp)
	jsr page_set
	move.b sfu_p+4724,%d1
	addq.l #8,%sp
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	moveq #1,%d2
	move.l 8(%fp),%a0
	addq.l #1,sfu_p+4300
	or.l %d1,%d0
	move.b %d0,sfu_p+4724
	move.b %d2,32(%a0)
.L1023:
	addq.l #4,%a3
	mov3q.l #1,%d2
	subq.l #2,%d4
	tst.l %d4
	jne .L1025
	move.l #1094562388,%a0
	cmp.l (%a0),%d2
	seq %d0
	mvz.b sfu_p+4725,%d1
	mvs.b %d0,%d0
	neg.l %d0
	cmp.l %d0,%d1
	jeq .L1026
	cmp.l (%a0),%d2
	seq %d0
	neg.l %d0
	move.b %d0,sfu_p+4725
	jsr relabel
	move.b sfu_p+4724,%d0
	move.l 8(%fp),%a0
	mov3q.l #3,%d1
	or.l %d1,%d0
	move.b %d0,sfu_p+4724
	move.b %d2,32(%a0)
.L1026:
	move.b sfu_p+4724,%d0
	btst #0,%d0
	jeq .L1027
	moveq #-2,%d1
	and.l %d1,%d0
	move.b %d0,sfu_p+4724
	mvz.b sfu_p+4275,%d0
	subq.l #1,%d0
	tst.l %d0
	jne .L1027
	move.l sfu_p+4308,-(%sp)
	jsr retitle
	addq.l #4,%sp
.L1027:
	move.b sfu_p+4724,%d0
	btst #1,%d0
	jeq .L1028
	moveq #-3,%d4
	and.l %d4,%d0
	move.b %d0,sfu_p+4724
	mvz.b sfu_p+4275,%d0
	subq.l #2,%d0
	tst.l %d0
	jne .L1028
	move.l sfu_p+4308,-(%sp)
	jsr retitle
	addq.l #4,%sp
.L1028:
	tst.b sfu_p+4274.l
	jeq .L1029
	clr.b %d0
	moveq #1,%d1
	move.l 8(%fp),%a0
	move.b %d0,sfu_p+4274
	move.b %d1,32(%a0)
.L1029:
	move.l sfu_p+4280,%d0
	tst.l %d0
	jeq .L1030
	move.l -66650100,%d1
	sub.l %d0,%d1
	cmp.l #65999999,%d1
	jls .L1030
	clr.l sfu_p+4280
.L1030:
	move.l sfu_p+4284,%d0
	tst.l %d0
	jeq .L1031
	move.l -66650100,%d1
	sub.l %d0,%d1
	cmp.l #65999999,%d1
	jls .L1031
	clr.l sfu_p+4284
.L1031:
	lea sfu_p+4270,%a3
	clr.l %d2
	lea sfu_p+4246,%a4
.L1037:
	tst.w (%a3)+
	jeq .L1032
	lea sfu_p+4244,%a0
	move.b (%a0,%d2.l),%d1
	jeq .L1032
	move.w #8707,%d4
	moveq #5,%d5
	move.b %d2,-16(%fp)
	move.b %d1,-14(%fp)
	mvz.b %d1,%d0
	move.l #-260222380,%a1
	sub.l %a0,%a0
	move.l %a1,-22(%fp)
	move.w %d4,-18(%fp)
	move.b %d5,-15(%fp)
.L1033:
	lea (%a4,%a0.l),%a1
	addq.l #1,%a0
	move.b (%a1),-14(%a0,%fp.l)
	cmp.l %d0,%a0
	jlt .L1033
	moveq #-9,%d1
	move.l %d0,%a0
	move.b %d1,-13(%fp,%d0.l)
	pea 10(%a0)
	pea -22(%fp)
	jsr try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1036
	clr.w %d0
	mov3q.l #1,%d1
	or.l -66650100,%d1
	move.w %d0,-2(%a3)
	move.l %d1,4280(%a2)
	addq.l #1,sfu_p+4288
.L1035:
	addq.l #4,%a2
	lea (12,%a4),%a4
	subq.l #1,%d2
	tst.l %d2
	jne .L1065
.L1036:
	tst.b sfu_x+6689.l
	jeq .L1038
	clr.b %d0
	moveq #1,%d1
	move.l 8(%fp),%a0
	move.b %d0,sfu_x+6689
	move.b %d1,32(%a0)
.L1038:
	move.l sfu_x+6698,%d0
	tst.l %d0
	jeq .L1039
	move.l -66650100,%d1
	sub.l %d0,%d1
	cmp.l #65999999,%d1
	jls .L1039
	clr.l sfu_x+6698
.L1039:
	move.l sfu_x+6702,%d0
	tst.l %d0
	jeq .L1040
	move.l -66650100,%d1
	sub.l %d0,%d1
	cmp.l #65999999,%d1
	jls .L1040
	clr.l sfu_x+6702
.L1040:
	lea sfu_x,%a3
	clr.l %d2
	lea sfu_x+6684,%a2
.L1044:
	mvz.b sfu_x+6688,%d0
	btst %d2,%d0
	jeq .L1041
	move.w #8706,%d0
	moveq #-9,%d1
	move.b (%a2),-15(%fp)
	move.b 1(%a2),-14(%fp)
	pea 10.w
	move.l #-260222380,%a1
	pea -22(%fp)
	move.b %d2,-16(%fp)
	move.l %a1,-22(%fp)
	move.w %d0,-18(%fp)
	move.b %d1,-13(%fp)
	jsr try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1043
	mov3q.l #1,%d0
	lsl.l %d2,%d0
	move.b sfu_x+6688,%d1
	mov3q.l #1,%d4
	or.l -66650100,%d4
	not.l %d0
	and.l %d1,%d0
	move.b %d0,sfu_x+6688
	move.l %d4,6698(%a3)
	addq.l #1,sfu_x+6690
.L1041:
	addq.l #4,%a3
	addq.l #2,%a2
	subq.l #1,%d2
	tst.l %d2
	jne .L1066
.L1043:
	mvz.b sfu_st+1027,%d0
	lsr.l #1,%d0
	jne .L1006
	move.w sfu_st+1028,%d0
	moveq #99,%d2
	mvz.w %d0,%d1
	cmp.l %d1,%d2
	jcs .L1045
	addq.l #1,%d0
	move.w %d0,sfu_st+1028
	mvz.w %d0,%d0
	moveq #100,%d4
	cmp.l %d0,%d4
	jne .L1006
.L1045:
	mov3q.l #7,-(%sp)
	pea (m.0)
	jsr try_send
	addq.l #8,%sp
	tst.l %d0
	jeq .L1006
	clr.w %d5
	addq.l #1,sfu_x+2152
	move.w %d5,sfu_st+1028
.L1006:
	clr.l -(%sp)
	move.l %d3,-(%sp)
	jsr timed
	addq.l #8,%sp
	tst.b sfu_st+1061.l
	jne .L1046
	jsr core_ids
	moveq #1,%d0
	move.b %d0,sfu_st+1061
.L1046:
	tst.b sfu_st+1102.l
	jeq .L1047
	jsr core_rows_current
	pea sc_sfx1
	lea core_lock_code,%a2
	move.l %d0,-36(%fp)
	jsr (%a2)
	pea sc_sfx2
	move.l %d0,%d4
	jsr (%a2)
	addq.l #8,%sp
	moveq #41,%d1
	move.l %d0,%d5
	cmp.l %d4,%d1
	jge .L1047
	cmp.l %d0,%d1
	jge .L1047
	clr.b %d2
	move.l #1081915508,%a3
	move.l #1079816137,%d3
	lea sfx_relabel,%a5
	move.b %d2,sfu_st+1102
	clr.l %d2
.L1049:
	move.l %d5,-(%sp)
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	jsr (%a5)
	lea (12,%sp),%sp
	move.l %d0,%a2
	tst.l %d0
	jeq .L1048
	move.l %d3,-(%sp)
	move.l #1073778584,%a4
	move.l %a3,-(%sp)
	jsr (%a4)
	addq.l #1,sfu_st+1108
	addq.l #8,%sp
	move.l %a2,%d0
	add.l %d0,sfu_st+1104
	tst.l %d2
	jeq .L1048
	cmp.l -36(%fp),%d2
	jne .L1048
	move.l %d3,-(%sp)
	move.l #1081915508,-(%sp)
	jsr (%a4)
	addq.l #8,%sp
.L1048:
	addq.l #1,%d2
	add.l #13101,%d3
	add.l #85760,%a3
	cmp.l #129,%d2
	jne .L1049
.L1047:
	tst.b sfu_st+1026.l
	jeq .L1050
	move.l -2147457096,%d3
	moveq #127,%d1
	cmp.l %d3,%d1
	jcs .L1051
	mvz.w #2531,%d0
	lea sfu_st+1062,%a3
	moveq #38,%d4
	muls.l %d3,%d0
	addq.l #1,%d3
	move.l %d0,%a2
	add.l #1092968569,%a2
.L1053:
	move.b (%a2),%d1
	mvz.b 1(%a2),%d0
	mvz.b %d1,%d1
	lsl.l #8,%d1
	or.l %d0,%d1
	mvz.w (%a3),%d0
	and.l #32766,%d1
	move.w %d1,(%a3)+
	cmp.l %d1,%d0
	jeq .L1052
	cmp.l sfu_st+1070.l,%d3
	jne .L1052
	eor.l %d1,%d0
	moveq #15,%d5
	move.l %d0,%d2
	and.l #32512,%d2
	and.l #254,%d0
	tst.l %d2
	sne %d2
	tst.l %d0
	sne %d0
	mvs.b %d2,%d2
	mvs.b %d0,%d0
	neg.l %d2
	lsl.l %d5,%d2
	neg.l %d0
	or.l %d0,%d2
	move.l %d2,-(%sp)
	move.l %d1,-(%sp)
	move.l %d4,-(%sp)
	jsr mark_trig
	lea (12,%sp),%sp
.L1052:
	addq.l #2,%a2
	addq.l #1,%d4
	moveq #42,%d0
	cmp.l %d4,%d0
	jne .L1053
	move.l %d3,sfu_st+1070
.L1051:
	move.l -2147457096,%d4
	moveq #127,%d1
	cmp.l %d4,%d1
	jcs .L1050
	mvz.w #2531,%d3
	lea sfu_st+1074,%a3
	clr.l %d5
	lea snd_mark,%a2
	muls.l %d4,%d3
	addq.l #1,%d4
	add.l #1092966669,%d3
.L1055:
	move.l %d3,%a0
	add.l %d5,%a0
	move.b 109(%a0),%d2
	mvz.b 110(%a0),%d0
	mvz.b %d2,%d2
	lsl.l #8,%d2
	or.l %d0,%d2
	mvz.w (%a3)+,%d0
	cmp.l %d2,%d0
	jeq .L1054
	cmp.l sfu_st+1098.l,%d4
	jne .L1054
	eor.l %d2,%d0
	move.l %d0,%d1
	and.l #65024,%d1
	and.l #508,%d0
	tst.l %d1
	sne %d1
	tst.l %d0
	sne %d0
	mvs.b %d1,%d1
	mvs.b %d0,%d0
	neg.l %d1
	lsl.l #7,%d1
	neg.l %d0
	or.l %d0,%d1
	move.l %d1,-(%sp)
	move.l %a0,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
.L1054:
	add.l #152,%d5
	move.w %d2,-2(%a3)
	cmp.l #1824,%d5
	jne .L1055
	move.l %d4,sfu_st+1098
.L1050:
	tst.l sfu_st+1034
	jeq .L1056
	jsr sfx_sp_build
.L1056:
	move.l sfu_st+1042,%d0
	tst.l %d0
	jeq .L1057
	move.l -66650100,%d1
	sub.l %d0,%d1
	cmp.l #65999999,%d1
	jls .L1057
	clr.l sfu_st+1042
.L1057:
	tst.b sfu_st+1046.l
	jeq .L1058
	tst.l sfu_st+1042
	jne .L1058
	mov3q.l #1,%d2
	or.l -66650100,%d2
	clr.b %d4
	clr.l -(%sp)
	clr.l -(%sp)
	move.l %d2,sfu_st+1042
	move.b %d4,sfu_st+1046
	jsr 1074449254
	addq.l #8,%sp
.L1058:
	move.b sfu_st+1124,%d0
	jeq .L1059
	tst.l sfu_st+1042
	jne .L1059
	mov3q.l #1,%d5
	or.l -66650100,%d5
	mvz.b %d0,%d0
	pea -31(%fp)
	move.l #1074276820,%a2
	lea nl_text,%a0
	move.l %fp,%d3
	add.l #-30,%d3
	move.l -4(%a0,%d0.l*4),-(%sp)
	move.l %d3,-(%sp)
	move.l %d5,sfu_st+1042
	jsr 1075563852
	pea 160.w
	jsr (%a2)
	pea 16.w
	move.l %d0,%d2
	jsr (%a2)
	lea (20,%sp),%sp
	move.l %d0,%a2
	tst.l %d2
	jeq .L1060
	tst.l %d0
	jeq .L1060
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr 1074226920
	move.l #1075628724,(%a2)
	mov3q.l #1,4(%a2)
	mov3q.l #1,8(%a2)
	move.l %d2,12(%a2)
	clr.l -(%sp)
	pea -22(%fp)
	move.l %d2,-22(%fp)
	move.l %a2,-18(%fp)
	move.l 8(%fp),-(%sp)
	jsr 1074238454
	pea -18(%fp)
	jsr 1075251724
	lea (24,%sp),%sp
	addq.l #1,sfu_st+1130
.L1060:
	move.l %d3,-(%sp)
	jsr 1075557020
	clr.b %d0
	addq.l #4,%sp
	move.b %d0,sfu_st+1124
.L1059:
	tst.l sfu_st+1126
	jeq .L1061
	tst.b sfu_st+1124.l
	jne .L1061
	jsr pad_held
	tst.l %d0
	jne .L1061
	clr.l sfu_st+1126
.L1061:
	tst.b sfu_st+1026.l
	jeq .L1001
	move.l #1481856080,%d1
	cmp.l 1073848892.l,%d1
	jne .L1001
	move.l #1073848900,%a0
	tst.l (%a0)
	jeq .L1001
	move.l #-66650100,%a2
	move.l (%a2),%d2
	move.l (%a0),%a0
	move.l 8(%fp),-(%sp)
	jsr (%a0)
	addq.l #4,%sp
	tst.l %d0
	jeq .L1063
	moveq #1,%d4
	move.l 8(%fp),%a0
	move.b %d4,32(%a0)
.L1063:
	move.l (%a2),%d0
	sub.l %d2,%d0
	add.l %d0,sfu_x+6418
	addq.l #1,sfu_x+6426
	cmp.l sfu_x+6422.l,%d0
	jls .L1001
	move.l %d0,sfu_x+6422
.L1001:
	movem.l -68(%fp),#15420
	unlk %fp
	rts
.L1064:
	move.l %d2,%d0
	jra .L1007
.L1015:
	move.b (%a0)+,%d2
	addq.l #1,%d0
	move.b %d2,135(%a0)
	jra .L1014
.L1020:
	move.b (%a1)+,%d2
	addq.l #1,%d1
	move.b %d2,135(%a1)
	jra .L1018
.L1021:
	move.l sfu_x+2084,%a1
	cmp.l sfu_x+2080.l,%a1
	jeq .L1022
	lea sfu_x+2080,%a0
	move.l (%a0),sfu_x+2084
	jsr relabel
	jra .L1156
.L1065:
	mov3q.l #1,%d2
	jra .L1037
.L1032:
	clr.w %d4
	move.w %d4,-2(%a3)
	jra .L1035
.L1066:
	mov3q.l #1,%d2
	jra .L1044
	.size	sfu_tick, .-sfu_tick
	.align	2
	.globl	sfu_held_refuse
	.type	sfu_held_refuse, @function
sfu_held_refuse:
	lea (-12,%sp),%sp
	moveq #13,%d1
	movem.l #28,(%sp)
	move.l 20(%sp),%d3
	move.l %d3,%d2
	move.l 16(%sp),%d0
	add.l #-14,%d2
	cmp.l %d2,%d1
	jcc .L1158
	move.l %d3,%d1
	subq.l #1,%d1
	lsr.l #2,%d1
	jeq .L1158
.L1160:
	clr.l %d0
.L1157:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L1158:
	tst.l %d0
	jeq .L1160
	move.l %d0,-(%sp)
	jsr core_held_kind
	addq.l #4,%sp
	tst.l %d0
	jeq .L1157
	moveq #13,%d1
	cmp.l %d2,%d1
	jcc .L1161
	move.l %d3,%d2
	add.l #13,%d2
.L1161:
	mvz.b %d0,%d0
	move.l %d0,-(%sp)
	move.l %d2,-(%sp)
	jsr nl_say
	addq.l #8,%sp
	mov3q.l #1,%d0
	jra .L1157
	.size	sfu_held_refuse, .-sfu_held_refuse
	.align	2
	.globl	sfu_box
	.type	sfu_box, @function
sfu_box:
	move.l %d2,-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	move.l 16(%sp),-(%sp)
	jsr held_entry
	lea (12,%sp),%sp
	move.l %d0,%d2
	tst.l %d0
	jeq .L1168
	tst.l prf
	jne .L1168
	move.l 8(%sp),%a1
	move.l (%a1),%a0
	move.l %a1,-(%sp)
	move.l 32(%a0),%a0
	jsr (%a0)
	addq.l #4,%sp
	tst.b %d0
	jeq .L1168
	clr.l %d2
.L1168:
	move.l %d2,%d0
	move.l (%sp)+,%d2
	rts
	.size	sfu_box, .-sfu_box
	.align	2
	.globl	sfu_scene_set
	.type	sfu_scene_set, @function
sfu_scene_set:
	subq.l #4,%sp
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	move.l 20(%sp),-(%sp)
	jsr 1074497784
	move.l %d0,16(%sp)
	move.l 32(%sp),-(%sp)
	move.l 32(%sp),-(%sp)
	jsr our_entry
	lea (24,%sp),%sp
	tst.l %d0
	jeq .L1173
	jsr sfx_sp_build
.L1173:
	move.l (%sp),%d0
	addq.l #4,%sp
	rts
	.size	sfu_scene_set, .-sfu_scene_set
	.align	2
	.globl	sfu_perf_set
	.type	sfu_perf_set, @function
sfu_perf_set:
	lea (-24,%sp),%sp
	movem.l #3132,(%sp)
	move.l 36(%sp),%d4
	move.l 32(%sp),%d3
	move.l 28(%sp),%a2
	move.l 40(%sp),%d2
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	jsr our_entry
	addq.l #8,%sp
	move.l %d0,%d5
	tst.l %d0
	jne .L1179
.L1198:
	move.l %d2,40(%sp)
	move.l %d4,36(%sp)
	move.l %d3,32(%sp)
	move.l %a2,28(%sp)
	movem.l (%sp),#3132
	lea (24,%sp),%sp
	jmp 1074450914
.L1179:
	tst.l prf
	jeq .L1180
	move.l %d2,-(%sp)
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	move.l %a2,-(%sp)
	jsr 1074450914
	move.l %d0,%d2
	jsr prf_edit
	lea (16,%sp),%sp
.L1178:
	move.l %d2,%d0
	movem.l (%sp),#3132
	lea (24,%sp),%sp
	rts
.L1180:
	move.l (%a2),%a3
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	move.l %a2,-(%sp)
	move.l 28(%a3),%a0
	jsr (%a0)
	lea (12,%sp),%sp
	tst.b %d0
	jne .L1182
.L1197:
	move.l %d5,-(%sp)
	jsr (perf_refuse.isra.0)
	addq.l #4,%sp
	clr.l %d2
	jra .L1178
.L1182:
	move.l %d4,-(%sp)
	move.l %d3,-(%sp)
	move.l %a2,-(%sp)
	move.l 24(%a3),%a0
	jsr (%a0)
	mvs.w %d2,%d1
	asr.l #8,%d1
	lea (12,%sp),%sp
	tst.w %d1
	jeq .L1183
	eor.l %d0,%d2
	tst.w %d2
	jlt .L1190
	move.w %d1,%a0
	tst.w %d1
	jge .L1186
	move.l %d1,%d2
	neg.l %d2
	move.l %d2,%a0
.L1186:
	mvs.w %d0,%d2
	asr.l #8,%d2
	move.w %d2,%d0
	jpl .L1187
	move.l %d2,%d0
	neg.l %d0
.L1187:
	mvz.w %a0,%d2
	mvz.w %d0,%d0
	cmp.l %d2,%d0
	jcs .L1197
.L1183:
	mvs.w %d1,%d2
.L1184:
	jsr pad_held
	tst.l %d0
	jeq .L1189
	add.l #17,%d5
	mov3q.l #1,%d0
	lsl.l %d5,%d0
	or.l %d0,sfu_st+1126
.L1189:
	lsl.l #8,%d2
	jra .L1198
.L1190:
	clr.l %d2
	jra .L1184
	.size	sfu_perf_set, .-sfu_perf_set
	.align	2
	.globl	sfu_held_rm
	.type	sfu_held_rm, @function
sfu_held_rm:
	lea (-12,%sp),%sp
	movem.l #7168,(%sp)
	move.l 16(%sp),%a2
	tst.l %a2
	jeq .L1205
	move.l %a2,-(%sp)
	lea core_held_kind,%a4
	jsr (%a4)
	addq.l #4,%sp
	tst.l %d0
	jeq .L1199
	move.l 108(%a2),-(%sp)
	jsr 1073964598
	move.l 116(%a2),-(%sp)
	move.l %d0,%a3
	jsr 1074489554
	move.l %d0,-(%sp)
	move.l 32(%sp),-(%sp)
	move.l %a3,-(%sp)
	jsr held_entry
	lea (20,%sp),%sp
	tst.l %d0
	jne .L1201
	move.l 20(%sp),%d0
	moveq #13,%d1
	add.l #-14,%d0
	cmp.l %d0,%d1
	jcs .L1202
.L1209:
	mov3q.l #1,%d0
	jra .L1199
.L1202:
	move.l 20(%sp),%d0
	mov3q.l #3,%d1
	subq.l #1,%d0
	cmp.l %d0,%d1
	scc %d0
	mvs.b %d0,%d0
	neg.l %d0
.L1199:
	movem.l (%sp),#7168
	lea (12,%sp),%sp
	rts
.L1201:
	move.l %d0,%d1
	lsr.l #8,%d1
	mvz.b %d0,%d0
	move.l (%a3),%a0
	move.l %d1,-(%sp)
	move.l %d0,-(%sp)
	move.l %a3,-(%sp)
	move.l 12(%a0),%a0
	jsr (%a0)
	move.l %a2,-(%sp)
	jsr (%a4)
	lea (16,%sp),%sp
	subq.l #2,%d0
	tst.l %d0
	jne .L1203
	jsr prf_edit
	jra .L1209
.L1203:
	jsr sfx_sp_build
	jra .L1209
.L1205:
	clr.l %d0
	jra .L1199
	.size	sfu_held_rm, .-sfu_held_rm
	.text
	.type	m.0, @object
	.size	m.0, 7
m.0:
	.base64	"8H1SVCMB9w=="
	.align	2
	.type	f.1, @object
	.size	f.1, 32
f.1:
	.long	sc_fx38h
	.long	sc_fx39h
	.long	sc_fx40h
	.long	sc_fx41h
	.long	sc_fx38l
	.long	sc_fx39l
	.long	sc_fx40l
	.long	sc_fx41l
	.text
.LC2:
	.string	"NO SCENE LOCK HERE"
.LC3:
	.string	"NO PERF LOCK HERE"
.LC4:
	.string	"PAGE 2+: NO LOCKS"
	.text
	.align	2
	.type	nl_text, @object
	.size	nl_text, 12
nl_text:
	.long	.LC2
	.long	.LC3
	.long	.LC4
	.globl	sfu_cparams
	.align	2
	.type	sfu_cparams, @object
	.size	sfu_cparams, 20
sfu_cparams:
	.long	18
	.long	27
	.long	0
	.long	0
	.long	sfu_ctext
	.globl	sfu_scale3
	.align	2
	.type	sfu_scale3, @object
	.size	sfu_scale3, 20
sfu_scale3:
	.long	14
	.long	15
	.long	sc_show
	.long	sc_unshow
	.long	0
	.globl	sfu_scale2
	.align	2
	.type	sfu_scale2, @object
	.size	sfu_scale2, 20
sfu_scale2:
	.long	24
	.long	27
	.long	sc_show
	.long	sc_unshow
	.long	0
	.globl	sfu_scale1
	.align	2
	.type	sfu_scale1, @object
	.size	sfu_scale1, 20
sfu_scale1:
	.long	18
	.long	21
	.long	sc_show
	.long	sc_unshow
	.long	0
	.globl	sfu_codes
	.text
	.type	sfu_codes, @object
	.size	sfu_codes, 10
sfu_codes:
	.base64	"AQEBAQEBAQEBAQ=="
	.text
	.type	lp_rec, @object
	.size	lp_rec, 8
lp_rec:
	.base64	"BAYKDAUHCw0="
	.globl	sfu_lp
	.text
	.align	2
	.type	sfu_lp, @object
	.size	sfu_lp, 240
sfu_lp:
	.long	sc_fx38h
	.long	18
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx39h
	.long	20
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx40h
	.long	24
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx41h
	.long	26
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx38l
	.long	19
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx39l
	.long	21
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx40l
	.long	25
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_fx41l
	.long	27
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_sfx1
	.long	14
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.long	sc_sfx2
	.long	15
	.word	0
	.word	127
	.long	0
	.long	0
	.long	0
	.text
	.align	2
	.type	ptexts, @object
	.size	ptexts, 32
ptexts:
	.long	sfu_p00_text
	.long	sfu_p01_text
	.long	sfu_p02_text
	.long	sfu_p03_text
	.long	sfu_p10_text
	.long	sfu_p11_text
	.long	sfu_p12_text
	.long	sfu_p13_text
	.globl	sfu_lt
	.section	.bss
	.align	2
	.type	sfu_lt, @object
	.size	sfu_lt, 256
sfu_lt:
	.zero	256
	.globl	sfu_nomark
	.type	sfu_nomark, @object
	.size	sfu_nomark, 1
sfu_nomark:
	.zero	1
	.globl	sfu_p
	.align	4
	.type	sfu_p, @object
	.size	sfu_p, 4736
sfu_p:
	.zero	4736
	.globl	sfu_x
	.align	4
	.type	sfu_x, @object
	.size	sfu_x, 7940
sfu_x:
	.zero	7940
	.globl	sfu_st
	.text
	.align	2
	.type	sfu_st, @object
	.size	sfu_st, 1134
sfu_st:
	.string	"OFF"
	.zero	4
	.string	"CHORUS"
	.zero	1
	.string	"COMB"
	.zero	3
	.string	"DELAY"
	.zero	2
	.string	"PINGPNG"
	.string	"TAPEDLY"
	.string	"RINGS"
	.zero	2
	.string	"S4 RESO"
	.string	"CLDSEED"
	.string	"PLASMA"
	.zero	1
	.string	"PLATE"
	.zero	2
	.string	"HALL"
	.zero	3
	.string	"SHIMMER"
	.string	"FLANGER"
	.string	"PHASER"
	.zero	1
	.zero	904
	.ascii	"\377\377"
	.byte	0
	.byte	0
	.word	0
	.long	0
	.long	0
	.long	0
	.long	0
	.zero	88
	.globl	sfu_view_rev
	.text
	.align	2
	.type	sfu_view_rev, @object
	.size	sfu_view_rev, 12
sfu_view_rev:
	.long	6
	.long	14
	.long	0
	.globl	sfu_view_del
	.align	2
	.type	sfu_view_del, @object
	.size	sfu_view_del, 12
sfu_view_del:
	.long	5
	.long	13
	.long	0
	.globl	sfu_view_amp
	.align	2
	.type	sfu_view_amp, @object
	.size	sfu_view_amp, 12
sfu_view_amp:
	.long	3
	.long	12
	.long	0
	.globl	sfu_pages
	.text
	.align	2
	.type	sfu_pages, @object
	.size	sfu_pages, 120
sfu_pages:
	.long	12
	.long	n_amp2
	.long	14
	.long	15
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	0
	.long	13
	.long	n_fx1
	.long	16
	.long	17
	.long	18
	.long	19
	.long	20
	.long	21
	.long	1
	.long	2
	.long	14
	.long	n_fx2
	.long	22
	.long	23
	.long	24
	.long	25
	.long	26
	.long	27
	.long	3
	.long	4
	.text
	.type	n_fx2, @object
	.size	n_fx2, 10
n_fx2:
	.string	"SEND FX 2"
	.type	n_fx1, @object
	.size	n_fx1, 10
n_fx1:
	.string	"SEND FX 1"
	.type	n_amp2, @object
	.size	n_amp2, 12
n_amp2:
	.string	"AMPLITUDE 2"
	.type	s_wid, @object
	.size	s_wid, 4
s_wid:
	.string	"WID"
	.type	s_base, @object
	.size	s_base, 5
s_base:
	.string	"BASE"
	.type	s_ufx, @object
	.size	s_ufx, 4
s_ufx:
	.string	"UFX"
	.type	s_fx, @object
	.size	s_fx, 3
s_fx:
	.string	"FX"
	.type	s_wide, @object
	.size	s_wide, 5
s_wide:
	.string	"XXXX"
	.type	fmt_d, @object
	.size	fmt_d, 5
fmt_d:
	.string	"%s%d"
	.type	fmt_bang, @object
	.size	fmt_bang, 4
fmt_bang:
	.string	"!%s"
	.type	fmt_s, @object
	.size	fmt_s, 3
fmt_s:
	.string	"%s"
	.type	s_empty, @object
	.size	s_empty, 1
s_empty:
	.zero	1
	.type	l_fx2, @object
	.size	l_fx2, 10
l_fx2:
	.string	"Send FX 2"
	.type	l_fx1, @object
	.size	l_fx1, 10
l_fx1:
	.string	"Send FX 1"
	.type	l_sfx2, @object
	.size	l_sfx2, 10
l_sfx2:
	.string	"Send FX 2"
	.type	l_sfx1, @object
	.size	l_sfx1, 10
l_sfx1:
	.string	"Send FX 1"
	.type	fmt_sn, @object
	.size	fmt_sn, 6
fmt_sn:
	.string	"%s %d"
	.type	fmt_n, @object
	.size	fmt_n, 5
fmt_n:
	.string	"%s%d"
	.type	s_post, @object
	.size	s_post, 5
s_post:
	.string	"POST"
	.type	s_pre, @object
	.size	s_pre, 4
s_pre:
	.string	"PRE"
	.type	s_route, @object
	.size	s_route, 5
s_route:
	.string	"ROUT"
	.type	s_type, @object
	.size	s_type, 5
s_type:
	.string	"TYPE"
	.type	s_sfx2, @object
	.size	s_sfx2, 5
s_sfx2:
	.string	"SFX2"
	.type	s_sfx1, @object
	.size	s_sfx1, 5
s_sfx1:
	.string	"SFX1"
	.type	k_cidx, @object
	.size	k_cidx, 14
k_cidx:
	.base64	"f38dHX9/f38AAH9/f38="
	.type	k_word, @object
	.size	k_word, 14
k_word:
	.base64	"AAAdHSYmJycAACgoKSk="
	.ident	"GCC: (GNU) 16.2.0"
