| Mod 0023 - the Sidecar's SD card as a folder SIDECAR in the file browser (core-ar2's mod folders).
| GENERATED from teensy_drive.c by build.sh (m68k-elf-gcc -mcpu=5475 -Os, TD_SLOTS=1 and 0); edit teensy_drive.c.
	.ifne P_SLOTS
#NO_APP
	.file	"teensy_drive.c"
	.text
#APP
	  .section .td5,"ax"
  .align 2
  .globl td_pick_entry
td_pick_entry:
  movel %sp@(12),%d0
  andil #0x1000,%d0
  jeq 4f
  movel %sp@(12),%sp@-
  movel %sp@(12),%sp@-
  jsr td_assign
  addql #8,%sp
  rts
4:
  jmp 0x400b712e
  .globl td_empty_stock
td_empty_stock:
  moveq #127,%d1
  movel %sp@(8),%d0
  jmp 0x400b812c
  .globl td_name_entry
td_name_entry:
  movel %a0,%sp@-
  movel %sp@(12),%sp@-
  jsr td_pool_name
  addql #4,%sp
  moveal %sp@+,%a0
  tstl %d0
  jne 1f
  jmp 0x400b80ae
1:
  subql #4,%sp
  movel %a0,%sp@-
  pea %sp@(4)
  movel %d0,%sp@-
  movel %a0,%sp@-
  jsr 0x401bcd4c
  lea %sp@(12),%sp
  movel %sp@+,%d0
  addql #4,%sp
  rts
  .globl td_browse_entry
td_browse_entry:
  jsr td_pool_ctx
  tstl %d0
  jeq 2f
  movel %sp@(8),%d0
  oril #0x1000,%d0
  movel %d0,%sp@(8)
2:
  jmp 0x400e37fe
  .globl td_slotref_entry
td_slotref_entry:
  movel %sp@(8),%d0
  andil #0x1000,%d0
  jne 3f
  jmp 0x400b7228
3:
  moveq #-1,%d0
  movel %d0,%a0@
  clrl %a0@(4)
  clrl %a0@(8)
  clrl %a0@(12)
  movel %a0,%d0
  rts
  .globl td_mark_entry
td_mark_entry:
  movel %sp@(8),%d0
  andil #0xFF000000,%d0
  cmpil #0x7E000000,%d0
  jeq 4f
  jmp 0x400b8348
4:
  movel %sp@(8),%sp@-
  jsr td_mark
  addql #4,%sp
  rts

#NO_APP
	.section	.td5,"ax",@progbits
	.align	2
	.type	td_alloc, @function
td_alloc:
	tst.l td_cache+16
	jeq .L2
.L5:
	mov3q.l #1,%d0
.L1:
	rts
.L2:
	pea 16384.w
	jsr 1074276820
	addq.l #4,%sp
	tst.l %d0
	jeq .L1
	move.l %d0,%d1
	move.l %d0,%a0
	add.l #16384,%d1
.L4:
	clr.l (%a0)+
	cmp.l %a0,%d1
	jne .L4
	move.l %d0,td_cache+16
	jra .L5
	.size	td_alloc, .-td_alloc
	.section	.td,"ax",@progbits
	.align	2
	.globl	td_entry
	.type	td_entry, @function
td_entry:
	move.l 8(%sp),%d0
	move.l 12(%sp),%a1
	tst.b td_cache+8.l
	jne .L9
.L11:
	mov3q.l #1,%d0
.L8:
	rts
.L9:
	move.l td_cache+16,%a0
	tst.l %a0
	jeq .L11
	mvz.w td_cache,%d1
	cmp.l 4(%sp),%d1
	jne .L11
	mvz.w td_cache+6,%d1
	cmp.l %d1,%d0
	jcc .L11
	cmp.l #511,%d0
	jhi .L11
	lsl.l #5,%d0
	add.l %d0,%a0
	move.l %a0,%d0
	addq.l #8,%d0
	move.l %d0,(%a1)
	move.l 4(%a0),4(%a1)
	tst.b (%a0)
	jeq .L13
	move.w 2(%a0),%d0
	and.l #1023,%d0
.L12:
	move.l %d0,8(%a1)
	clr.l %d0
	jra .L8
.L13:
	mov3q.l #-1,%d0
	jra .L12
	.size	td_entry, .-td_entry
	.align	2
	.globl	td_parent
	.type	td_parent, @function
td_parent:
	move.l 4(%sp),%d0
	tst.l %d0
	jne .L18
.L20:
	mov3q.l #-1,%d0
.L17:
	rts
.L18:
	tst.b td_cache+8.l
	jeq .L20
	mvz.w td_cache,%d1
	cmp.l %d1,%d0
	jne .L20
	mvz.w td_cache+2,%d0
	jra .L17
	.size	td_parent, .-td_parent
	.section	.td5
	.align	2
	.type	td_lower, @function
td_lower:
	move.l %d2,-(%sp)
	moveq #25,%d2
	move.l 8(%sp),%d0
	move.l %d0,%d1
	add.l #-65,%d1
	cmp.l %d1,%d2
	jcs .L22
	add.l #32,%d0
.L22:
	move.l (%sp)+,%d2
	rts
	.size	td_lower, .-td_lower
	.align	2
	.type	td_same, @function
td_same:
	lea (-16,%sp),%sp
	movem.l #1036,(%sp)
	clr.l %d3
	lea td_lower,%a2
.L24:
	move.l 24(%sp),%a0
	move.b (%a0,%d3.l),%d2
	move.l 20(%sp),%a0
	move.b (%a0,%d3.l),%d0
	tst.b %d2
	jne .L26
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L23:
	movem.l (%sp),#1036
	lea (16,%sp),%sp
	rts
.L26:
	mvz.b %d0,%d0
	mvz.b %d2,%d2
	addq.l #1,%d3
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l %d2,(%sp)
	move.l %d0,16(%sp)
	jsr (%a2)
	addq.l #4,%sp
	cmp.l 12(%sp),%d0
	jeq .L24
	clr.l %d0
	jra .L23
	.size	td_same, .-td_same
	.text
.LC0:
	.string	"mods"
	.section	.td5
	.align	2
	.type	td_slot, @function
td_slot:
	mvs.b (slot.1),%d0
	lea (-60,%sp),%sp
	moveq #-2,%d1
	movem.l #31756,(%sp)
	cmp.l %d0,%d1
	jne .L28
	st %d3
	lea core_drive_folders,%a6
	clr.l %d2
	lea td_same,%a2
	move.b %d3,(slot.1)
.L31:
	move.l (%a6),%a3
	tst.l %a3
	jeq .L41
	moveq #8,%d3
	cmp.l %d2,%d3
	jeq .L41
	move.l (%a3),%a4
	tst.l %a4
	jeq .L32
	tst.b (%a4)
	jeq .L32
	tst.l 4(%a3)
	jeq .L32
	tst.l 8(%a3)
	jeq .L32
	pea .LC0
	move.l %a4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
	sub.l %a0,%a0
.L33:
	tst.l %d0
	jeq .L36
	move.b (%a4,%a0.l),%d1
	jne .L35
.L36:
	lea (28,%sp),%a5
	clr.l %d3
	jra .L37
.L35:
	moveq #22,%d3
	cmp.l %a0,%d3
	scc %d0
	moveq #47,%d3
	addq.l #1,%a0
	eor.l %d3,%d1
	neg.l %d0
	tst.b %d1
	sne %d1
	neg.l %d1
	and.l %d1,%d0
	mvz.b %d0,%d0
	jra .L33
.L39:
	move.l (%a5)+,%a0
	addq.l #1,%d3
	move.l (%a0),-(%sp)
	move.l %a4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
.L37:
	tst.l %d0
	jeq .L38
	cmp.l %d2,%d3
	jne .L39
	cmp.l #td_folder,%a3
	jne .L58
	move.b %d2,(slot.1)
.L41:
	mvs.b (slot.1),%d0
.L28:
	movem.l (%sp),#31756
	lea (60,%sp),%sp
	rts
.L32:
	clr.l %d0
	jra .L36
.L58:
	move.l %a3,28(%sp,%d2.l*4)
	addq.l #1,%d2
.L38:
	addq.l #4,%a6
	jra .L31
	.size	td_slot, .-td_slot
	.align	2
	.type	td_file_of, @function
td_file_of:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%d2
	jsr td_slot
	move.l %d2,%d1
	and.l #-15728640,%d1
	cmp.l #2114977792,%d1
	jeq .L60
.L62:
	clr.l %d0
.L59:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L60:
	tst.l %d0
	jlt .L62
	moveq #21,%d3
	move.l %d2,%d1
	lsr.l %d3,%d1
	mov3q.l #7,%d3
	and.l %d3,%d1
	cmp.l %d1,%d0
	jne .L62
	moveq #10,%d1
	move.l %d2,%d0
	lsr.l %d1,%d0
	move.l 16(%sp),%a0
	and.l #1023,%d0
	move.l %d0,(%a0)
	tst.b td_cache+8.l
	jeq .L62
	move.l td_cache+16,%a0
	tst.l %a0
	jeq .L62
	mvz.w td_cache,%d1
	cmp.l %d0,%d1
	jne .L62
	move.l %d2,%d0
	and.l #1023,%d0
	mvz.w td_cache+6,%d1
	cmp.l %d1,%d0
	jcc .L62
	btst #9,%d2
	jne .L62
	lsl.l #5,%d0
	add.l %d0,%a0
	tst.b (%a0)
	jne .L62
	mvz.w 2(%a0),%d0
	move.l 20(%sp),%a0
	move.l %d0,(%a0)
	mov3q.l #1,%d0
	jra .L59
	.size	td_file_of, .-td_file_of
	.section	.td2,"ax",@progbits
	.align	2
	.globl	td_sysex
	.type	td_sysex, @function
td_sysex:
	lea (-36,%sp),%sp
	moveq #13,%d0
	move.l 44(%sp),%a1
	movem.l #15484,(%sp)
	move.l 40(%sp),%a0
	cmp.l %a1,%d0
	jge .L67
	mvz.b 4(%a0),%d0
	moveq #14,%d1
	cmp.l %d0,%d1
	jeq .L68
.L67:
	clr.l %d0
.L66:
	movem.l (%sp),#15484
	lea (36,%sp),%sp
	rts
.L68:
	lea td_cache,%a2
	tst.l td_cache+16
	jeq .L67
	mvz.b 5(%a0),%d2
	mvz.b 6(%a0),%d0
	lsl.l #7,%d2
	or.l %d0,%d2
	mvz.w (%a2),%d0
	cmp.l %d0,%d2
	jne .L70
	mvz.b 9(%a0),%d1
	mvz.b 7(%a0),%d4
	mvz.b 10(%a0),%d0
	mvz.b 8(%a0),%d3
	lsl.l #7,%d1
	lsl.l #7,%d4
	mvz.b 12(%a0),%d5
	or.l %d0,%d1
	mvz.b 11(%a0),%d0
	or.l %d4,%d3
	lsl.l #7,%d0
	and.l #1023,%d3
	or.l %d5,%d0
	move.w %d3,td_cache+2
	cmp.l #512,%d0
	jls .L71
	mvz.w #512,%d0
.L71:
	move.w %d0,td_cache+4
	move.l %a1,%d4
	moveq #13,%d0
	subq.l #1,%d4
.L72:
	move.l %d0,%a1
	addq.l #7,%a1
	cmp.l %a1,%d4
	jgt .L78
.L73:
	mvz.w (%a2),%d0
	cmp.l %d0,%d2
	jeq .L79
	move.l #-65536,%d1
	move.l %d1,td_cache+4
.L70:
	mov3q.l #1,%d0
	jra .L66
.L78:
	cmp.l #511,%d1
	jhi .L73
	mvz.w %d1,%d3
	move.l td_cache+16,%a1
	moveq #14,%d6
	lsl.l #5,%d3
	add.l %d3,%a1
	move.b (%a0,%d0.l),(%a1)
	move.l %a1,%a4
	sub.l %d0,%a4
	mvz.b 1(%a0,%d0.l),%d5
	mvz.b 2(%a0,%d0.l),%d3
	lsl.l #7,%d5
	or.l %d5,%d3
	moveq #21,%d5
	move.w %d3,2(%a1)
	mvz.b 3(%a0,%d0.l),%d3
	lsl.l %d5,%d3
	mvz.b 4(%a0,%d0.l),%d5
	lsl.l %d6,%d5
	or.l %d5,%d3
	mvz.b 6(%a0,%d0.l),%d5
	or.l %d5,%d3
	mvz.b 5(%a0,%d0.l),%d5
	lsl.l #7,%d5
	or.l %d5,%d3
	move.l %d0,%d5
	addq.l #8,%d5
	move.l %d5,%a3
	move.l %d3,4(%a1)
	mvz.b 7(%a0,%d0.l),%d6
	clr.l %d3
.L74:
	cmp.l %d3,%d6
	jls .L75
	moveq #23,%d0
	cmp.l %d3,%d0
	jeq .L75
	cmp.l %d4,%a3
	jlt .L76
.L75:
	clr.b %d0
	addq.l #1,%d1
	move.b %d0,8(%a1,%d3.l)
	mvz.w td_cache+6,%d3
	move.l %d6,%d0
	add.l %d5,%d0
	cmp.l %d1,%d3
	jcc .L72
	move.w %d1,td_cache+6
	jra .L72
.L76:
	lea (%a0,%a3.l),%a5
	addq.l #1,%d3
	move.b (%a5),(%a4,%a3.l)
	addq.l #1,%a3
	jra .L74
.L79:
	moveq #1,%d5
	mvz.w td_cache+6,%d1
	mvz.w td_cache+4,%d0
	move.b %d5,td_cache+8
	cmp.l %d1,%d0
	jhi .L70
	move.l %d2,-(%sp)
	pea td_folder
	jsr core_drive_refill
	addq.l #8,%sp
	jra .L70
	.size	td_sysex, .-td_sysex
	.section	.td5
	.align	2
	.globl	td_pool_ctx
	.type	td_pool_ctx, @function
td_pool_ctx:
	mvz.b 1093765506,%d0
	moveq #11,%d1
	cmp.l %d0,%d1
	jcs .L85
	move.l %d0,%a0
	add.l #-2147423744,%a0
	move.b (%a0),%d0
	moveq #45,%d1
	eor.l %d1,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L83:
	rts
.L85:
	clr.l %d0
	jra .L83
	.size	td_pool_ctx, .-td_pool_ctx
	.align	2
	.globl	td_usb_free
	.type	td_usb_free, @function
td_usb_free:
	move.l 4(%sp),%d0
	move.l 1094562704,%a0
.L87:
	tst.l %d0
	jgt .L89
	mov3q.l #1,%d0
.L86:
	rts
.L89:
	tst.l %a0
	jeq .L90
	move.l 52(%a0),%a0
	subq.l #1,%d0
	jra .L87
.L90:
	clr.l %d0
	jra .L86
	.size	td_usb_free, .-td_usb_free
	.align	2
	.type	td_ask, @function
td_ask:
	link.w %fp,#-8
	move.l #-260222380,%d1
	move.l %d1,-8(%fp)
	moveq #13,%d1
	mov3q.l #4,-(%sp)
	move.l 8(%fp),%d0
	move.b %d1,-4(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	move.b %d1,-3(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-2(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr td_usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L91
	jsr 1073752340
	pea -8(%fp)
	pea 8.w
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
.L91:
	unlk %fp
	rts
	.size	td_ask, .-td_ask
	.align	2
	.type	td_start, @function
td_start:
	move.l %d2,-(%sp)
	lea td_cache,%a0
	move.w #-1,(%a0)
	move.l 8(%sp),%d0
	move.l 12(%sp),%d1
	move.l #-65536,%d2
	move.l %d2,td_cache+4
	clr.b %d2
	move.l %d1,td_cache+12
	move.b %d2,td_cache+8
	move.l %d0,8(%sp)
	move.l (%sp)+,%d2
	move.w %d0,(%a0)
	jra td_ask
	.size	td_start, .-td_start
	.section	.td
	.align	2
	.globl	td_list
	.type	td_list, @function
td_list:
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.l 16(%sp),%d2
	move.l 1100784300,%d3
	cmp.l #1022,%d2
	jhi .L98
	jsr td_alloc
	tst.l %d0
	jne .L99
.L98:
	mov3q.l #-1,%d0
.L97:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L99:
	mvz.w td_cache,%d0
	cmp.l %d0,%d2
	jeq .L101
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr td_start
	addq.l #8,%sp
	jra .L98
.L101:
	move.b td_cache+8,%d1
	jeq .L102
	mvz.w td_cache+6,%d0
	mvz.w td_cache+4,%d4
	cmp.l %d0,%d4
	jls .L97
.L102:
	move.l %d3,%d0
	sub.l td_cache+12,%d0
	cmp.l #1500,%d0
	jls .L103
	tst.b %d1
	jeq .L104
	move.l %d2,-(%sp)
	move.l %d3,td_cache+12
	jsr td_ask
	addq.l #4,%sp
.L103:
	tst.b td_cache+8.l
	jeq .L98
	mvz.w td_cache+6,%d0
	jra .L97
.L104:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr td_start
	addq.l #8,%sp
	jra .L103
	.size	td_list, .-td_list
	.section	.td4,"ax",@progbits
	.align	2
	.type	td_project, @function
td_project:
	moveq #16,%d1
	link.w %fp,#-28
	move.l #-260222380,%d0
	move.l %d0,-22(%fp)
	mov3q.l #5,-28(%fp)
	move.b %d1,-18(%fp)
.L109:
	move.l -28(%fp),%a0
	add.l #1081903566,%a0
	tst.b (%a0)
	jeq .L110
	move.b (%a0),%d0
	moveq #127,%d1
	addq.l #1,-28(%fp)
	move.l -28(%fp),%a0
	and.l %d1,%d0
	move.b %d0,-23(%a0,%fp.l)
	moveq #20,%d0
	cmp.l %a0,%d0
	jne .L109
.L110:
	moveq #-9,%d1
	move.l -28(%fp),%a0
	move.b %d1,-22(%fp,%a0.l)
	mov3q.l #4,-(%sp)
	jsr td_usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L108
	jsr 1073752340
	pea -22(%fp)
	move.l -28(%fp),%a0
	pea 1(%a0)
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
.L108:
	unlk %fp
	rts
	.size	td_project, .-td_project
	.section	.td5
	.align	2
	.globl	td_load
	.type	td_load, @function
td_load:
	link.w %fp,#-16
	move.l 12(%fp),%d0
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	tst.b td_cache+8.l
	jne .L120
.L122:
	clr.l -16(%fp)
.L119:
	move.l -16(%fp),%d0
	move.l -24(%fp),%d2
	move.l -20(%fp),%d3
	unlk %fp
	rts
.L120:
	move.l td_cache+16,%a0
	tst.l %a0
	jeq .L122
	mvz.w td_cache,%d2
	cmp.l 8(%fp),%d2
	jne .L122
	mvz.w td_cache+6,%d1
	cmp.l %d1,%d0
	jcc .L122
	cmp.l #511,%d0
	jhi .L122
	lsl.l #5,%d0
	add.l %d0,%a0
	tst.b (%a0)
	jne .L122
	move.w 2(%a0),%d3
	mov3q.l #4,-(%sp)
	jsr td_usb_free
	addq.l #4,%sp
	move.l %d0,-16(%fp)
	tst.l %d0
	jeq .L119
	jsr td_project
	moveq #15,%d1
	move.l #-260222380,%d0
	move.l %d0,-10(%fp)
	move.l %d2,%d0
	lsr.l #7,%d0
	move.b %d1,-6(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	and.l %d1,%d2
	move.b %d0,-5(%fp)
	move.l %d3,%d0
	lsr.l #7,%d0
	and.l %d1,%d3
	move.b %d2,-4(%fp)
	and.l %d1,%d0
	move.b %d3,-2(%fp)
	move.b %d0,-3(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr 1073752340
	pea -10(%fp)
	pea 10.w
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
	jra .L119
	.size	td_load, .-td_load
	.align	2
	.type	td_send, @function
td_send:
	subq.l #8,%sp
	move.l 16(%sp),%d0
	move.l 12(%sp),(%sp)
	move.l %d0,4(%sp)
	mov3q.l #4,-(%sp)
	jsr td_usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L130
	jsr 1073752340
	move.l (%sp),-(%sp)
	move.l 8(%sp),-(%sp)
	jsr 1073752544
	lea (16,%sp),%sp
	jmp 1073752356
.L130:
	addq.l #8,%sp
	rts
	.size	td_send, .-td_send
	.align	2
	.globl	td_pool_tab
	.type	td_pool_tab, @function
td_pool_tab:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	tst.l td_pool
	jne .L133
	pea 2304.w
	jsr 1074276820
	addq.l #4,%sp
	tst.l %d0
	jeq .L132
	move.l %d0,%d1
	move.l %d0,%a0
	add.l #2304,%d1
.L135:
	clr.l (%a0)+
	cmp.l %a0,%d1
	jne .L135
	move.l %d0,td_pool
.L133:
	move.l #1081903571,%a0
	mov3q.l #1,%d1
	lea td_pool-1081903563,%a1
.L136:
	move.b (%a0),7(%sp)
	addq.l #1,%a0
	move.b -1(%a0,%a1.l),%d0
	move.b 7(%sp),%d2
	eor.l %d2,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	and.l %d0,%d1
	cmp.l #1081903587,%a0
	jne .L136
	tst.l %d1
	jne .L137
	clr.b %d0
	move.b %d0,td_pool+4
.L138:
	move.b td_pool+5,%d0
	jeq .L141
	subq.l #1,%d0
	move.b %d0,td_pool+5
	jra .L139
.L137:
	tst.b td_pool+4.l
	jeq .L138
.L139:
	move.l td_pool,%d0
.L132:
	move.l (%sp)+,%d2
	addq.l #4,%sp
	rts
.L141:
	move.l #1081903571,%a0
.L140:
	move.b (%a0),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L140
	moveq #-56,%d2
	move.b %d2,td_pool+5
	jsr td_project
	mov3q.l #6,-(%sp)
	pea (ask.0)
	jsr td_send
	addq.l #8,%sp
	jra .L139
	.size	td_pool_tab, .-td_pool_tab
	.align	2
	.globl	td_pool_sysex
	.type	td_pool_sysex, @function
td_pool_sysex:
	lea (-24,%sp),%sp
	mov3q.l #7,%d0
	move.l 32(%sp),%d1
	movem.l #1148,(%sp)
	move.l 28(%sp),%a0
	cmp.l %d1,%d0
	jge .L161
	move.l td_pool,%d2
	tst.l %d2
	jeq .L161
	tst.b 5(%a0)
	jeq .L151
	move.l %d2,%a1
	move.l %d2,%d0
	addq.l #4,%a1
	add.l #2308,%d0
.L152:
	clr.b (%a1)
	lea (18,%a1),%a1
	cmp.l %a1,%d0
	jne .L152
	moveq #1,%d6
	move.b %d6,td_pool+4
.L151:
	mvz.b 6(%a0),%d5
	addq.l #7,%a0
	moveq #12,%d3
	clr.l %d4
	subq.l #1,%d1
.L153:
	cmp.l %d4,%d5
	jle .L161
	move.l %d3,%d0
	add.l #12,%d0
	cmp.l %d1,%d0
	jlt .L158
.L161:
	movem.l (%sp),#1148
	mov3q.l #1,%d0
	lea (24,%sp),%sp
	rts
.L158:
	move.b (%a0),%d0
	jle .L154
	ext.w %d0
	move.l %d2,%a2
	mulu.w #18,%d0
	add.l %d0,%a2
	mvz.b 1(%a0),%d0
	lsl.l #7,%d0
	move.l %d0,%a1
	move.l %a1,%d6
	mvz.b 2(%a0),%d0
	or.l %d6,%d0
	move.w %d0,(%a2)
	mvz.b 3(%a0),%d0
	lsl.l #7,%d0
	move.l %d0,%a1
	move.l %a1,%d6
	mvz.b 4(%a0),%d0
	sub.l %a1,%a1
	or.l %d6,%d0
	move.w %d0,2(%a2)
.L155:
	move.b 5(%a0,%a1.l),%d0
	jeq .L156
	move.b %d0,4(%a2,%a1.l)
	addq.l #1,%a1
	moveq #13,%d0
	cmp.l %a1,%d0
	jne .L155
.L156:
	clr.b %d6
	move.b %d6,4(%a2,%a1.l)
	tst.l %a1
	jne .L154
	move.w #16128,%d0
	move.w %d0,4(%a2)
.L154:
	addq.l #1,%d4
	lea (18,%a0),%a0
	add.l #18,%d3
	jra .L153
	.size	td_pool_sysex, .-td_pool_sysex
	.align	2
	.globl	td_hook
	.type	td_hook, @function
td_hook:
	move.l %d2,-(%sp)
	moveq #20,%d2
	move.l 8(%sp),%a0
	move.l 12(%sp),%d0
	mvz.b 4(%a0),%d1
	move.l %d0,12(%sp)
	move.l %a0,8(%sp)
	cmp.l %d1,%d2
	jne .L168
	move.l (%sp)+,%d2
	jra td_pool_sysex
.L168:
	move.l (%sp)+,%d2
	jra td_sysex
	.size	td_hook, .-td_hook
	.align	2
	.globl	td_empty
	.type	td_empty, @function
td_empty:
	subq.l #4,%sp
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 16(%sp),%d0
	move.l 20(%sp),%d2
	move.l %d0,8(%sp)
	jsr td_pool_ctx
	move.l %d0,%d3
	tst.l %d0
	jne .L170
	move.l 8(%sp),%d0
	move.l %d2,20(%sp)
	move.l %d0,16(%sp)
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	addq.l #4,%sp
	jra td_empty_stock
.L170:
	tst.l %d2
	jeq .L171
	moveq #127,%d0
	cmp.l %d2,%d0
	jcc .L172
.L173:
	move.l %d3,%d2
.L171:
	move.l %d2,%d0
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	addq.l #4,%sp
	rts
.L172:
	jsr td_pool_tab
	move.l %d0,%a0
	tst.l %d0
	jeq .L173
	moveq #18,%d0
	muls.l %d0,%d2
	tst.b 4(%a0,%d2.l)
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
	jra .L171
	.size	td_empty, .-td_empty
	.align	2
	.globl	td_pool_name
	.type	td_pool_name, @function
td_pool_name:
	move.l %d2,-(%sp)
	moveq #126,%d1
	move.l 8(%sp),%d0
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcc .L181
.L183:
	clr.l %d0
.L180:
	move.l (%sp)+,%d2
	rts
.L181:
	jsr td_pool_ctx
	tst.l %d0
	jeq .L183
	jsr td_pool_tab
	tst.l %d0
	jeq .L180
	move.l 8(%sp),%d1
	moveq #18,%d2
	muls.l %d2,%d1
	add.l %d1,%d0
	move.l %d0,%a0
	tst.b 4(%a0)
	jeq .L183
	addq.l #4,%d0
	jra .L180
	.size	td_pool_name, .-td_pool_name
	.align	2
	.globl	td_mark
	.type	td_mark, @function
td_mark:
	link.w %fp,#-12
	move.l %d2,-(%sp)
	move.l td_pool,%d2
	move.l %d2,-12(%fp)
	tst.l %d2
	jne .L191
.L193:
	mov3q.l #-1,%d0
.L190:
	move.l -16(%fp),%d2
	unlk %fp
	rts
.L191:
	jsr td_pool_ctx
	tst.l %d0
	jeq .L193
	pea -4(%fp)
	pea -8(%fp)
	move.l 8(%fp),-(%sp)
	jsr td_file_of
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L193
	move.l -12(%fp),%a0
	move.l -8(%fp),%d1
	move.l -4(%fp),%a1
	lea (18,%a0),%a0
.L195:
	tst.b 4(%a0)
	jeq .L194
	mvz.w (%a0),%d2
	cmp.l %d2,%d1
	jne .L194
	mvz.w 2(%a0),%d2
	cmp.l %d2,%a1
	jeq .L190
.L194:
	addq.l #1,%d0
	lea (18,%a0),%a0
	cmp.l #128,%d0
	jne .L195
	jra .L193
	.size	td_mark, .-td_mark
	.align	2
	.globl	td_assign
	.type	td_assign, @function
td_assign:
	link.w %fp,#-40
	move.l 8(%fp),%a0
	movem.l #1052,(%sp)
	tst.l %a0
	jne .L204
.L206:
	clr.l -24(%fp)
.L203:
	movem.l -40(%fp),#1052
	move.l -24(%fp),%d0
	unlk %fp
	rts
.L204:
	moveq #127,%d2
	and.l 12(%fp),%d2
	tst.l %d2
	jeq .L206
	pea -16(%fp)
	pea -20(%fp)
	move.l (%a0),-(%sp)
	jsr td_file_of
	lea (12,%sp),%sp
	move.l %d0,-24(%fp)
	tst.l %d0
	jeq .L203
	jsr td_project
	moveq #18,%d1
	pea 11.w
	move.l -20(%fp),%d4
	move.l #-260222380,%d0
	move.l %d0,-11(%fp)
	move.l %d4,%d0
	lsr.l #7,%d0
	move.l -16(%fp),%d3
	pea -11(%fp)
	move.b %d2,-6(%fp)
	move.b %d1,-7(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-5(%fp)
	moveq #127,%d0
	and.l %d4,%d0
	move.b %d0,-4(%fp)
	move.l %d3,%d0
	lsr.l #7,%d0
	and.l %d1,%d0
	move.b %d0,-3(%fp)
	moveq #127,%d0
	and.l %d3,%d0
	move.b %d0,-2(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr td_send
	jsr td_pool_tab
	addq.l #8,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L203
	move.w #16128,%d1
	mulu.w #18,%d2
	add.l %d2,%a0
	move.w %d4,(%a0)
	move.w %d3,2(%a0)
	move.w %d1,4(%a0)
	tst.b td_cache+8.l
	jeq .L203
	move.l td_cache+16,%a1
	tst.l %a1
	jeq .L203
	mvz.w td_cache,%d0
	cmp.l %d4,%d0
	jne .L203
	mvz.w td_cache+6,%d0
	clr.l %d1
.L209:
	cmp.l %d0,%d1
	jcc .L203
	cmp.l #512,%d1
	jeq .L203
	tst.b (%a1)
	jne .L210
	mvz.w 2(%a1),%d2
	cmp.l %d3,%d2
	jne .L210
	mvz.w %d1,%d1
	sub.l %a1,%a1
	lsl.l #5,%d1
.L211:
	move.l td_cache+16,%d0
	move.l %d1,%a2
	add.l %a1,%d0
	move.b 8(%a2,%d0.l),%d0
	jeq .L212
	move.b %d0,4(%a0,%a1.l)
	addq.l #1,%a1
	moveq #13,%d0
	cmp.l %a1,%d0
	jne .L211
.L212:
	clr.b %d0
	move.b %d0,4(%a0,%a1.l)
	jra .L203
.L210:
	addq.l #1,%d1
	lea (32,%a1),%a1
	jra .L209
	.size	td_assign, .-td_assign
	.section	.tdd,"a"
	.type	ask.0, @object
	.size	ask.0, 6
ask.0:
	.base64	"8H1SVBP3"
	.globl	td_pool
	.section	.td6,"aw"
	.align	2
	.type	td_pool, @object
	.size	td_pool, 24
td_pool:
	.zero	24
	.section	.tds,"aw"
	.type	slot.1, @object
	.size	slot.1, 1
slot.1:
	.byte	-2
	.globl	td_folder
	.section	.tdd
	.align	2
	.type	td_folder, @object
	.size	td_folder, 20
td_folder:
	.long	td_teensy
	.long	td_list
	.long	td_entry
	.long	td_parent
	.long	td_load
	.type	td_teensy, @object
	.size	td_teensy, 8
td_teensy:
	.string	"SIDECAR"
	.globl	td_cache
	.section	.tds
	.align	2
	.type	td_cache, @object
	.size	td_cache, 20
td_cache:
	.zero	20
	.ident	"GCC: (GNU) 16.2.0"
	.else
#NO_APP
	.file	"teensy_drive.c"
	.text
#APP
	  .section .td5,"ax"
  .align 2
  .globl td_pick_entry
td_pick_entry:
  movel %sp@(12),%d0
  andil #0x1000,%d0
  jeq 4f
  movel %sp@(12),%sp@-
  movel %sp@(12),%sp@-
  jsr td_assign
  addql #8,%sp
  rts
4:
  jmp 0x400b712e
  .globl td_empty_stock
td_empty_stock:
  moveq #127,%d1
  movel %sp@(8),%d0
  jmp 0x400b812c
  .globl td_name_entry
td_name_entry:
  movel %a0,%sp@-
  movel %sp@(12),%sp@-
  jsr td_pool_name
  addql #4,%sp
  moveal %sp@+,%a0
  tstl %d0
  jne 1f
  jmp 0x400b80ae
1:
  subql #4,%sp
  movel %a0,%sp@-
  pea %sp@(4)
  movel %d0,%sp@-
  movel %a0,%sp@-
  jsr 0x401bcd4c
  lea %sp@(12),%sp
  movel %sp@+,%d0
  addql #4,%sp
  rts
  .globl td_browse_entry
td_browse_entry:
  jsr td_pool_ctx
  tstl %d0
  jeq 2f
  movel %sp@(8),%d0
  oril #0x1000,%d0
  movel %d0,%sp@(8)
2:
  jmp 0x400e37fe
  .globl td_slotref_entry
td_slotref_entry:
  movel %sp@(8),%d0
  andil #0x1000,%d0
  jne 3f
  jmp 0x400b7228
3:
  moveq #-1,%d0
  movel %d0,%a0@
  clrl %a0@(4)
  clrl %a0@(8)
  clrl %a0@(12)
  movel %a0,%d0
  rts
  .globl td_mark_entry
td_mark_entry:
  movel %sp@(8),%d0
  andil #0xFF000000,%d0
  cmpil #0x7E000000,%d0
  jeq 4f
  jmp 0x400b8348
4:
  movel %sp@(8),%sp@-
  jsr td_mark
  addql #4,%sp
  rts

#NO_APP
	.section	.td5,"ax",@progbits
	.align	2
	.type	td_alloc, @function
td_alloc:
	tst.l td_cache+16
	jeq .L2
.L5:
	mov3q.l #1,%d0
.L1:
	rts
.L2:
	pea 16384.w
	jsr 1074276820
	addq.l #4,%sp
	tst.l %d0
	jeq .L1
	move.l %d0,%d1
	move.l %d0,%a0
	add.l #16384,%d1
.L4:
	clr.l (%a0)+
	cmp.l %a0,%d1
	jne .L4
	move.l %d0,td_cache+16
	jra .L5
	.size	td_alloc, .-td_alloc
	.section	.td,"ax",@progbits
	.align	2
	.globl	td_entry
	.type	td_entry, @function
td_entry:
	move.l 8(%sp),%d0
	move.l 12(%sp),%a1
	tst.b td_cache+8.l
	jne .L9
.L11:
	mov3q.l #1,%d0
.L8:
	rts
.L9:
	move.l td_cache+16,%a0
	tst.l %a0
	jeq .L11
	mvz.w td_cache,%d1
	cmp.l 4(%sp),%d1
	jne .L11
	mvz.w td_cache+6,%d1
	cmp.l %d1,%d0
	jcc .L11
	cmp.l #511,%d0
	jhi .L11
	lsl.l #5,%d0
	add.l %d0,%a0
	move.l %a0,%d0
	addq.l #8,%d0
	move.l %d0,(%a1)
	move.l 4(%a0),4(%a1)
	tst.b (%a0)
	jeq .L13
	move.w 2(%a0),%d0
	and.l #1023,%d0
.L12:
	move.l %d0,8(%a1)
	clr.l %d0
	jra .L8
.L13:
	mov3q.l #-1,%d0
	jra .L12
	.size	td_entry, .-td_entry
	.align	2
	.globl	td_parent
	.type	td_parent, @function
td_parent:
	move.l 4(%sp),%d0
	tst.l %d0
	jne .L18
.L20:
	mov3q.l #-1,%d0
.L17:
	rts
.L18:
	tst.b td_cache+8.l
	jeq .L20
	mvz.w td_cache,%d1
	cmp.l %d1,%d0
	jne .L20
	mvz.w td_cache+2,%d0
	jra .L17
	.size	td_parent, .-td_parent
	.section	.td5
	.align	2
	.type	td_lower, @function
td_lower:
	move.l %d2,-(%sp)
	moveq #25,%d2
	move.l 8(%sp),%d0
	move.l %d0,%d1
	add.l #-65,%d1
	cmp.l %d1,%d2
	jcs .L22
	add.l #32,%d0
.L22:
	move.l (%sp)+,%d2
	rts
	.size	td_lower, .-td_lower
	.align	2
	.type	td_same, @function
td_same:
	lea (-16,%sp),%sp
	movem.l #1036,(%sp)
	clr.l %d3
	lea td_lower,%a2
.L24:
	move.l 24(%sp),%a0
	move.b (%a0,%d3.l),%d2
	move.l 20(%sp),%a0
	move.b (%a0,%d3.l),%d0
	tst.b %d2
	jne .L26
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L23:
	movem.l (%sp),#1036
	lea (16,%sp),%sp
	rts
.L26:
	mvz.b %d0,%d0
	mvz.b %d2,%d2
	addq.l #1,%d3
	move.l %d0,-(%sp)
	jsr (%a2)
	move.l %d2,(%sp)
	move.l %d0,16(%sp)
	jsr (%a2)
	addq.l #4,%sp
	cmp.l 12(%sp),%d0
	jeq .L24
	clr.l %d0
	jra .L23
	.size	td_same, .-td_same
	.text
.LC0:
	.string	"mods"
	.section	.td5
	.align	2
	.type	td_slot, @function
td_slot:
	mvs.b (slot.1),%d0
	lea (-60,%sp),%sp
	moveq #-2,%d1
	movem.l #31756,(%sp)
	cmp.l %d0,%d1
	jne .L28
	st %d3
	lea core_drive_folders,%a6
	clr.l %d2
	lea td_same,%a2
	move.b %d3,(slot.1)
.L31:
	move.l (%a6),%a3
	tst.l %a3
	jeq .L41
	moveq #8,%d3
	cmp.l %d2,%d3
	jeq .L41
	move.l (%a3),%a4
	tst.l %a4
	jeq .L32
	tst.b (%a4)
	jeq .L32
	tst.l 4(%a3)
	jeq .L32
	tst.l 8(%a3)
	jeq .L32
	pea .LC0
	move.l %a4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
	sub.l %a0,%a0
.L33:
	tst.l %d0
	jeq .L36
	move.b (%a4,%a0.l),%d1
	jne .L35
.L36:
	lea (28,%sp),%a5
	clr.l %d3
	jra .L37
.L35:
	moveq #22,%d3
	cmp.l %a0,%d3
	scc %d0
	moveq #47,%d3
	addq.l #1,%a0
	eor.l %d3,%d1
	neg.l %d0
	tst.b %d1
	sne %d1
	neg.l %d1
	and.l %d1,%d0
	mvz.b %d0,%d0
	jra .L33
.L39:
	move.l (%a5)+,%a0
	addq.l #1,%d3
	move.l (%a0),-(%sp)
	move.l %a4,-(%sp)
	jsr (%a2)
	addq.l #8,%sp
	mov3q.l #1,%d1
	eor.l %d1,%d0
.L37:
	tst.l %d0
	jeq .L38
	cmp.l %d2,%d3
	jne .L39
	cmp.l #td_folder,%a3
	jne .L58
	move.b %d2,(slot.1)
.L41:
	mvs.b (slot.1),%d0
.L28:
	movem.l (%sp),#31756
	lea (60,%sp),%sp
	rts
.L32:
	clr.l %d0
	jra .L36
.L58:
	move.l %a3,28(%sp,%d2.l*4)
	addq.l #1,%d2
.L38:
	addq.l #4,%a6
	jra .L31
	.size	td_slot, .-td_slot
	.align	2
	.type	td_file_of, @function
td_file_of:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 12(%sp),%d2
	jsr td_slot
	move.l %d2,%d1
	and.l #-15728640,%d1
	cmp.l #2114977792,%d1
	jeq .L60
.L62:
	clr.l %d0
.L59:
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	rts
.L60:
	tst.l %d0
	jlt .L62
	moveq #21,%d3
	move.l %d2,%d1
	lsr.l %d3,%d1
	mov3q.l #7,%d3
	and.l %d3,%d1
	cmp.l %d1,%d0
	jne .L62
	moveq #10,%d1
	move.l %d2,%d0
	lsr.l %d1,%d0
	move.l 16(%sp),%a0
	and.l #1023,%d0
	move.l %d0,(%a0)
	tst.b td_cache+8.l
	jeq .L62
	move.l td_cache+16,%a0
	tst.l %a0
	jeq .L62
	mvz.w td_cache,%d1
	cmp.l %d0,%d1
	jne .L62
	move.l %d2,%d0
	and.l #1023,%d0
	mvz.w td_cache+6,%d1
	cmp.l %d1,%d0
	jcc .L62
	btst #9,%d2
	jne .L62
	lsl.l #5,%d0
	add.l %d0,%a0
	tst.b (%a0)
	jne .L62
	mvz.w 2(%a0),%d0
	move.l 20(%sp),%a0
	move.l %d0,(%a0)
	mov3q.l #1,%d0
	jra .L59
	.size	td_file_of, .-td_file_of
	.section	.td2,"ax",@progbits
	.align	2
	.globl	td_sysex
	.type	td_sysex, @function
td_sysex:
	lea (-36,%sp),%sp
	moveq #13,%d0
	move.l 44(%sp),%a1
	movem.l #15484,(%sp)
	move.l 40(%sp),%a0
	cmp.l %a1,%d0
	jge .L67
	mvz.b 4(%a0),%d0
	moveq #14,%d1
	cmp.l %d0,%d1
	jeq .L68
.L67:
	clr.l %d0
.L66:
	movem.l (%sp),#15484
	lea (36,%sp),%sp
	rts
.L68:
	lea td_cache,%a2
	tst.l td_cache+16
	jeq .L67
	mvz.b 5(%a0),%d2
	mvz.b 6(%a0),%d0
	lsl.l #7,%d2
	or.l %d0,%d2
	mvz.w (%a2),%d0
	cmp.l %d0,%d2
	jne .L70
	mvz.b 9(%a0),%d1
	mvz.b 7(%a0),%d4
	mvz.b 10(%a0),%d0
	mvz.b 8(%a0),%d3
	lsl.l #7,%d1
	lsl.l #7,%d4
	mvz.b 12(%a0),%d5
	or.l %d0,%d1
	mvz.b 11(%a0),%d0
	or.l %d4,%d3
	lsl.l #7,%d0
	and.l #1023,%d3
	or.l %d5,%d0
	move.w %d3,td_cache+2
	cmp.l #512,%d0
	jls .L71
	mvz.w #512,%d0
.L71:
	move.w %d0,td_cache+4
	move.l %a1,%d4
	moveq #13,%d0
	subq.l #1,%d4
.L72:
	move.l %d0,%a1
	addq.l #7,%a1
	cmp.l %a1,%d4
	jgt .L78
.L73:
	mvz.w (%a2),%d0
	cmp.l %d0,%d2
	jeq .L79
	move.l #-65536,%d1
	move.l %d1,td_cache+4
.L70:
	mov3q.l #1,%d0
	jra .L66
.L78:
	cmp.l #511,%d1
	jhi .L73
	mvz.w %d1,%d3
	move.l td_cache+16,%a1
	moveq #14,%d6
	lsl.l #5,%d3
	add.l %d3,%a1
	move.b (%a0,%d0.l),(%a1)
	move.l %a1,%a4
	sub.l %d0,%a4
	mvz.b 1(%a0,%d0.l),%d5
	mvz.b 2(%a0,%d0.l),%d3
	lsl.l #7,%d5
	or.l %d5,%d3
	moveq #21,%d5
	move.w %d3,2(%a1)
	mvz.b 3(%a0,%d0.l),%d3
	lsl.l %d5,%d3
	mvz.b 4(%a0,%d0.l),%d5
	lsl.l %d6,%d5
	or.l %d5,%d3
	mvz.b 6(%a0,%d0.l),%d5
	or.l %d5,%d3
	mvz.b 5(%a0,%d0.l),%d5
	lsl.l #7,%d5
	or.l %d5,%d3
	move.l %d0,%d5
	addq.l #8,%d5
	move.l %d5,%a3
	move.l %d3,4(%a1)
	mvz.b 7(%a0,%d0.l),%d6
	clr.l %d3
.L74:
	cmp.l %d3,%d6
	jls .L75
	moveq #23,%d0
	cmp.l %d3,%d0
	jeq .L75
	cmp.l %d4,%a3
	jlt .L76
.L75:
	clr.b %d0
	addq.l #1,%d1
	move.b %d0,8(%a1,%d3.l)
	mvz.w td_cache+6,%d3
	move.l %d6,%d0
	add.l %d5,%d0
	cmp.l %d1,%d3
	jcc .L72
	move.w %d1,td_cache+6
	jra .L72
.L76:
	lea (%a0,%a3.l),%a5
	addq.l #1,%d3
	move.b (%a5),(%a4,%a3.l)
	addq.l #1,%a3
	jra .L74
.L79:
	moveq #1,%d5
	mvz.w td_cache+6,%d1
	mvz.w td_cache+4,%d0
	move.b %d5,td_cache+8
	cmp.l %d1,%d0
	jhi .L70
	move.l %d2,-(%sp)
	pea td_folder
	jsr core_drive_refill
	addq.l #8,%sp
	jra .L70
	.size	td_sysex, .-td_sysex
	.section	.td5
	.align	2
	.globl	td_pool_ctx
	.type	td_pool_ctx, @function
td_pool_ctx:
	mvz.b 1093765506,%d0
	moveq #11,%d1
	cmp.l %d0,%d1
	jcs .L85
	move.l %d0,%a0
	add.l #-2147423744,%a0
	move.b (%a0),%d0
	moveq #45,%d1
	eor.l %d1,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
.L83:
	rts
.L85:
	clr.l %d0
	jra .L83
	.size	td_pool_ctx, .-td_pool_ctx
	.align	2
	.globl	td_usb_free
	.type	td_usb_free, @function
td_usb_free:
	move.l 4(%sp),%d0
	move.l 1094562704,%a0
.L87:
	tst.l %d0
	jgt .L89
	mov3q.l #1,%d0
.L86:
	rts
.L89:
	tst.l %a0
	jeq .L90
	move.l 52(%a0),%a0
	subq.l #1,%d0
	jra .L87
.L90:
	clr.l %d0
	jra .L86
	.size	td_usb_free, .-td_usb_free
	.align	2
	.type	td_ask, @function
td_ask:
	link.w %fp,#-8
	move.l #-260222380,%d1
	move.l %d1,-8(%fp)
	moveq #13,%d1
	mov3q.l #4,-(%sp)
	move.l 8(%fp),%d0
	move.b %d1,-4(%fp)
	move.l %d0,%d1
	lsr.l #7,%d1
	move.b %d1,-3(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-2(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr td_usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L91
	jsr 1073752340
	pea -8(%fp)
	pea 8.w
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
.L91:
	unlk %fp
	rts
	.size	td_ask, .-td_ask
	.align	2
	.type	td_start, @function
td_start:
	move.l %d2,-(%sp)
	lea td_cache,%a0
	move.w #-1,(%a0)
	move.l 8(%sp),%d0
	move.l 12(%sp),%d1
	move.l #-65536,%d2
	move.l %d2,td_cache+4
	clr.b %d2
	move.l %d1,td_cache+12
	move.b %d2,td_cache+8
	move.l %d0,8(%sp)
	move.l (%sp)+,%d2
	move.w %d0,(%a0)
	jra td_ask
	.size	td_start, .-td_start
	.section	.td
	.align	2
	.globl	td_list
	.type	td_list, @function
td_list:
	lea (-12,%sp),%sp
	movem.l #28,(%sp)
	move.l 16(%sp),%d2
	move.l 1100784300,%d3
	cmp.l #1022,%d2
	jhi .L98
	jsr td_alloc
	tst.l %d0
	jne .L99
.L98:
	mov3q.l #-1,%d0
.L97:
	movem.l (%sp),#28
	lea (12,%sp),%sp
	rts
.L99:
	mvz.w td_cache,%d0
	cmp.l %d0,%d2
	jeq .L101
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr td_start
	addq.l #8,%sp
	jra .L98
.L101:
	move.b td_cache+8,%d1
	jeq .L102
	mvz.w td_cache+6,%d0
	mvz.w td_cache+4,%d4
	cmp.l %d0,%d4
	jls .L97
.L102:
	move.l %d3,%d0
	sub.l td_cache+12,%d0
	cmp.l #1500,%d0
	jls .L103
	tst.b %d1
	jeq .L104
	move.l %d2,-(%sp)
	move.l %d3,td_cache+12
	jsr td_ask
	addq.l #4,%sp
.L103:
	tst.b td_cache+8.l
	jeq .L98
	mvz.w td_cache+6,%d0
	jra .L97
.L104:
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	jsr td_start
	addq.l #8,%sp
	jra .L103
	.size	td_list, .-td_list
	.section	.td4,"ax",@progbits
	.align	2
	.type	td_project, @function
td_project:
	moveq #16,%d1
	link.w %fp,#-28
	move.l #-260222380,%d0
	move.l %d0,-22(%fp)
	mov3q.l #5,-28(%fp)
	move.b %d1,-18(%fp)
.L109:
	move.l -28(%fp),%a0
	add.l #1081903566,%a0
	tst.b (%a0)
	jeq .L110
	move.b (%a0),%d0
	moveq #127,%d1
	addq.l #1,-28(%fp)
	move.l -28(%fp),%a0
	and.l %d1,%d0
	move.b %d0,-23(%a0,%fp.l)
	moveq #20,%d0
	cmp.l %a0,%d0
	jne .L109
.L110:
	moveq #-9,%d1
	move.l -28(%fp),%a0
	move.b %d1,-22(%fp,%a0.l)
	mov3q.l #4,-(%sp)
	jsr td_usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L108
	jsr 1073752340
	pea -22(%fp)
	move.l -28(%fp),%a0
	pea 1(%a0)
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
.L108:
	unlk %fp
	rts
	.size	td_project, .-td_project
	.section	.td5
	.align	2
	.globl	td_load
	.type	td_load, @function
td_load:
	link.w %fp,#-16
	move.l 12(%fp),%d0
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	tst.b td_cache+8.l
	jne .L120
.L122:
	clr.l -16(%fp)
.L119:
	move.l -16(%fp),%d0
	move.l -24(%fp),%d2
	move.l -20(%fp),%d3
	unlk %fp
	rts
.L120:
	move.l td_cache+16,%a0
	tst.l %a0
	jeq .L122
	mvz.w td_cache,%d2
	cmp.l 8(%fp),%d2
	jne .L122
	mvz.w td_cache+6,%d1
	cmp.l %d1,%d0
	jcc .L122
	cmp.l #511,%d0
	jhi .L122
	lsl.l #5,%d0
	add.l %d0,%a0
	tst.b (%a0)
	jne .L122
	move.w 2(%a0),%d3
	mov3q.l #4,-(%sp)
	jsr td_usb_free
	addq.l #4,%sp
	move.l %d0,-16(%fp)
	tst.l %d0
	jeq .L119
	jsr td_project
	moveq #15,%d1
	move.l #-260222380,%d0
	move.l %d0,-10(%fp)
	move.l %d2,%d0
	lsr.l #7,%d0
	move.b %d1,-6(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	and.l %d1,%d2
	move.b %d0,-5(%fp)
	move.l %d3,%d0
	lsr.l #7,%d0
	and.l %d1,%d3
	move.b %d2,-4(%fp)
	and.l %d1,%d0
	move.b %d3,-2(%fp)
	move.b %d0,-3(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr 1073752340
	pea -10(%fp)
	pea 10.w
	jsr 1073752544
	jsr 1073752356
	addq.l #8,%sp
	jra .L119
	.size	td_load, .-td_load
	.align	2
	.type	td_send, @function
td_send:
	subq.l #8,%sp
	move.l 16(%sp),%d0
	move.l 12(%sp),(%sp)
	move.l %d0,4(%sp)
	mov3q.l #4,-(%sp)
	jsr td_usb_free
	addq.l #4,%sp
	tst.l %d0
	jeq .L130
	jsr 1073752340
	move.l (%sp),-(%sp)
	move.l 8(%sp),-(%sp)
	jsr 1073752544
	lea (16,%sp),%sp
	jmp 1073752356
.L130:
	addq.l #8,%sp
	rts
	.size	td_send, .-td_send
	.align	2
	.type	td_pool_tab, @function
td_pool_tab:
	subq.l #4,%sp
	move.l %d2,-(%sp)
	tst.l td_pool
	jne .L133
	pea 2304.w
	jsr 1074276820
	addq.l #4,%sp
	tst.l %d0
	jeq .L132
	move.l %d0,%d1
	move.l %d0,%a0
	add.l #2304,%d1
.L135:
	clr.l (%a0)+
	cmp.l %a0,%d1
	jne .L135
	move.l %d0,td_pool
.L133:
	move.l #1081903571,%a0
	mov3q.l #1,%d1
	lea td_pool-1081903563,%a1
.L136:
	move.b (%a0),7(%sp)
	addq.l #1,%a0
	move.b -1(%a0,%a1.l),%d0
	move.b 7(%sp),%d2
	eor.l %d2,%d0
	tst.b %d0
	seq %d0
	mvs.b %d0,%d0
	neg.l %d0
	and.l %d0,%d1
	cmp.l #1081903587,%a0
	jne .L136
	tst.l %d1
	jne .L137
	clr.b %d0
	move.b %d0,td_pool+4
.L138:
	move.b td_pool+5,%d0
	jeq .L141
	subq.l #1,%d0
	move.b %d0,td_pool+5
	jra .L139
.L137:
	tst.b td_pool+4.l
	jeq .L138
.L139:
	move.l td_pool,%d0
.L132:
	move.l (%sp)+,%d2
	addq.l #4,%sp
	rts
.L141:
	move.l #1081903571,%a0
.L140:
	move.b (%a0),(%a1,%a0.l)
	addq.l #1,%a0
	cmp.l #1081903587,%a0
	jne .L140
	moveq #-56,%d2
	move.b %d2,td_pool+5
	jsr td_project
	mov3q.l #6,-(%sp)
	pea (ask.0)
	jsr td_send
	addq.l #8,%sp
	jra .L139
	.size	td_pool_tab, .-td_pool_tab
	.align	2
	.globl	td_pool_sysex
	.type	td_pool_sysex, @function
td_pool_sysex:
	lea (-24,%sp),%sp
	mov3q.l #7,%d0
	move.l 32(%sp),%d1
	movem.l #1148,(%sp)
	move.l 28(%sp),%a0
	cmp.l %d1,%d0
	jge .L161
	move.l td_pool,%d2
	tst.l %d2
	jeq .L161
	tst.b 5(%a0)
	jeq .L151
	move.l %d2,%a1
	move.l %d2,%d0
	addq.l #4,%a1
	add.l #2308,%d0
.L152:
	clr.b (%a1)
	lea (18,%a1),%a1
	cmp.l %a1,%d0
	jne .L152
	moveq #1,%d6
	move.b %d6,td_pool+4
.L151:
	mvz.b 6(%a0),%d5
	addq.l #7,%a0
	moveq #12,%d3
	clr.l %d4
	subq.l #1,%d1
.L153:
	cmp.l %d4,%d5
	jle .L161
	move.l %d3,%d0
	add.l #12,%d0
	cmp.l %d1,%d0
	jlt .L158
.L161:
	movem.l (%sp),#1148
	mov3q.l #1,%d0
	lea (24,%sp),%sp
	rts
.L158:
	move.b (%a0),%d0
	jle .L154
	ext.w %d0
	move.l %d2,%a2
	mulu.w #18,%d0
	add.l %d0,%a2
	mvz.b 1(%a0),%d0
	lsl.l #7,%d0
	move.l %d0,%a1
	move.l %a1,%d6
	mvz.b 2(%a0),%d0
	or.l %d6,%d0
	move.w %d0,(%a2)
	mvz.b 3(%a0),%d0
	lsl.l #7,%d0
	move.l %d0,%a1
	move.l %a1,%d6
	mvz.b 4(%a0),%d0
	sub.l %a1,%a1
	or.l %d6,%d0
	move.w %d0,2(%a2)
.L155:
	move.b 5(%a0,%a1.l),%d0
	jeq .L156
	move.b %d0,4(%a2,%a1.l)
	addq.l #1,%a1
	moveq #13,%d0
	cmp.l %a1,%d0
	jne .L155
.L156:
	clr.b %d6
	move.b %d6,4(%a2,%a1.l)
	tst.l %a1
	jne .L154
	move.w #16128,%d0
	move.w %d0,4(%a2)
.L154:
	addq.l #1,%d4
	lea (18,%a0),%a0
	add.l #18,%d3
	jra .L153
	.size	td_pool_sysex, .-td_pool_sysex
	.align	2
	.globl	td_hook
	.type	td_hook, @function
td_hook:
	move.l %d2,-(%sp)
	moveq #20,%d2
	move.l 8(%sp),%a0
	move.l 12(%sp),%d0
	mvz.b 4(%a0),%d1
	move.l %d0,12(%sp)
	move.l %a0,8(%sp)
	cmp.l %d1,%d2
	jne .L168
	move.l (%sp)+,%d2
	jra td_pool_sysex
.L168:
	move.l (%sp)+,%d2
	jra td_sysex
	.size	td_hook, .-td_hook
	.align	2
	.globl	td_empty
	.type	td_empty, @function
td_empty:
	subq.l #4,%sp
	move.l %d3,-(%sp)
	move.l %d2,-(%sp)
	move.l 16(%sp),%d0
	move.l 20(%sp),%d2
	move.l %d0,8(%sp)
	jsr td_pool_ctx
	move.l %d0,%d3
	tst.l %d0
	jne .L170
	move.l 8(%sp),%d0
	move.l %d2,20(%sp)
	move.l %d0,16(%sp)
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	addq.l #4,%sp
	jra td_empty_stock
.L170:
	tst.l %d2
	jeq .L171
	moveq #127,%d0
	cmp.l %d2,%d0
	jcc .L172
.L173:
	move.l %d3,%d2
.L171:
	move.l %d2,%d0
	move.l (%sp)+,%d2
	move.l (%sp)+,%d3
	addq.l #4,%sp
	rts
.L172:
	jsr td_pool_tab
	move.l %d0,%a0
	tst.l %d0
	jeq .L173
	moveq #18,%d0
	muls.l %d0,%d2
	tst.b 4(%a0,%d2.l)
	seq %d2
	mvs.b %d2,%d2
	neg.l %d2
	jra .L171
	.size	td_empty, .-td_empty
	.align	2
	.globl	td_pool_name
	.type	td_pool_name, @function
td_pool_name:
	move.l %d2,-(%sp)
	moveq #126,%d1
	move.l 8(%sp),%d0
	subq.l #1,%d0
	cmp.l %d0,%d1
	jcc .L181
.L183:
	clr.l %d0
.L180:
	move.l (%sp)+,%d2
	rts
.L181:
	jsr td_pool_ctx
	tst.l %d0
	jeq .L183
	jsr td_pool_tab
	tst.l %d0
	jeq .L180
	move.l 8(%sp),%d1
	moveq #18,%d2
	muls.l %d2,%d1
	add.l %d1,%d0
	move.l %d0,%a0
	tst.b 4(%a0)
	jeq .L183
	addq.l #4,%d0
	jra .L180
	.size	td_pool_name, .-td_pool_name
	.align	2
	.globl	td_mark
	.type	td_mark, @function
td_mark:
	link.w %fp,#-12
	move.l %d2,-(%sp)
	move.l td_pool,%d2
	move.l %d2,-12(%fp)
	tst.l %d2
	jne .L191
.L193:
	mov3q.l #-1,%d0
.L190:
	move.l -16(%fp),%d2
	unlk %fp
	rts
.L191:
	jsr td_pool_ctx
	tst.l %d0
	jeq .L193
	pea -4(%fp)
	pea -8(%fp)
	move.l 8(%fp),-(%sp)
	jsr td_file_of
	lea (12,%sp),%sp
	tst.l %d0
	jeq .L193
	move.l -12(%fp),%a0
	move.l -8(%fp),%d1
	move.l -4(%fp),%a1
	lea (18,%a0),%a0
.L195:
	tst.b 4(%a0)
	jeq .L194
	mvz.w (%a0),%d2
	cmp.l %d2,%d1
	jne .L194
	mvz.w 2(%a0),%d2
	cmp.l %d2,%a1
	jeq .L190
.L194:
	addq.l #1,%d0
	lea (18,%a0),%a0
	cmp.l #128,%d0
	jne .L195
	jra .L193
	.size	td_mark, .-td_mark
	.align	2
	.globl	td_assign
	.type	td_assign, @function
td_assign:
	link.w %fp,#-40
	move.l 8(%fp),%a0
	movem.l #1052,(%sp)
	tst.l %a0
	jne .L204
.L206:
	clr.l -24(%fp)
.L203:
	movem.l -40(%fp),#1052
	move.l -24(%fp),%d0
	unlk %fp
	rts
.L204:
	moveq #127,%d2
	and.l 12(%fp),%d2
	tst.l %d2
	jeq .L206
	pea -16(%fp)
	pea -20(%fp)
	move.l (%a0),-(%sp)
	jsr td_file_of
	lea (12,%sp),%sp
	move.l %d0,-24(%fp)
	tst.l %d0
	jeq .L203
	jsr td_project
	moveq #18,%d1
	pea 11.w
	move.l -20(%fp),%d4
	move.l #-260222380,%d0
	move.l %d0,-11(%fp)
	move.l %d4,%d0
	lsr.l #7,%d0
	move.l -16(%fp),%d3
	pea -11(%fp)
	move.b %d2,-6(%fp)
	move.b %d1,-7(%fp)
	moveq #127,%d1
	and.l %d1,%d0
	move.b %d0,-5(%fp)
	moveq #127,%d0
	and.l %d4,%d0
	move.b %d0,-4(%fp)
	move.l %d3,%d0
	lsr.l #7,%d0
	and.l %d1,%d0
	move.b %d0,-3(%fp)
	moveq #127,%d0
	and.l %d3,%d0
	move.b %d0,-2(%fp)
	moveq #-9,%d0
	move.b %d0,-1(%fp)
	jsr td_send
	jsr td_pool_tab
	addq.l #8,%sp
	move.l %d0,%a0
	tst.l %d0
	jeq .L203
	move.w #16128,%d1
	mulu.w #18,%d2
	add.l %d2,%a0
	move.w %d4,(%a0)
	move.w %d3,2(%a0)
	move.w %d1,4(%a0)
	tst.b td_cache+8.l
	jeq .L203
	move.l td_cache+16,%a1
	tst.l %a1
	jeq .L203
	mvz.w td_cache,%d0
	cmp.l %d4,%d0
	jne .L203
	mvz.w td_cache+6,%d0
	clr.l %d1
.L209:
	cmp.l %d0,%d1
	jcc .L203
	cmp.l #512,%d1
	jeq .L203
	tst.b (%a1)
	jne .L210
	mvz.w 2(%a1),%d2
	cmp.l %d3,%d2
	jne .L210
	mvz.w %d1,%d1
	sub.l %a1,%a1
	lsl.l #5,%d1
.L211:
	move.l td_cache+16,%d0
	move.l %d1,%a2
	add.l %a1,%d0
	move.b 8(%a2,%d0.l),%d0
	jeq .L212
	move.b %d0,4(%a0,%a1.l)
	addq.l #1,%a1
	moveq #13,%d0
	cmp.l %a1,%d0
	jne .L211
.L212:
	clr.b %d0
	move.b %d0,4(%a0,%a1.l)
	jra .L203
.L210:
	addq.l #1,%d1
	lea (32,%a1),%a1
	jra .L209
	.size	td_assign, .-td_assign
	.section	.tdd,"a"
	.type	ask.0, @object
	.size	ask.0, 6
ask.0:
	.base64	"8H1SVBP3"
	.globl	td_pool
	.section	.td6,"aw"
	.align	2
	.type	td_pool, @object
	.size	td_pool, 24
td_pool:
	.zero	24
	.section	.tds,"aw"
	.type	slot.1, @object
	.size	slot.1, 1
slot.1:
	.byte	-2
	.globl	td_folder
	.section	.tdd
	.align	2
	.type	td_folder, @object
	.size	td_folder, 20
td_folder:
	.long	td_teensy
	.long	td_list
	.long	td_entry
	.long	td_parent
	.long	td_load
	.type	td_teensy, @object
	.size	td_teensy, 8
td_teensy:
	.string	"SIDECAR"
	.globl	td_cache
	.section	.tds
	.align	2
	.type	td_cache, @object
	.size	td_cache, 20
td_cache:
	.zero	20
	.ident	"GCC: (GNU) 16.2.0"
	.endif
