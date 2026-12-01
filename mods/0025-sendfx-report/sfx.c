/*
 * 0025-sendfx-report: a read-only reporter for the Sidecar send FX
 * (rytm-teensy docs/superpowers/specs/2026-10-16-sidecar-send-fx-storage.md).
 * Every audio block it compares the words the trig loop last wrote to the
 * per-track trig array (trig_sound_array, 0x8000e5b0 + 84 t: after p-locks,
 * before the LFO), as the message halves below, with what it last sent, and sends a changed track to the USB
 * host as host-link SysEx 0x20 SENDFX (rytm-teensy sim/protocol.py):
 *
 *   F0 7D 52 54 20 <ver 1> <track 0..11> <hi> <lo> F7          sound index 0
 *   F0 7D 52 54 20 <ver 1> 0C <hi lo> x 6 F7                   FX words 0, 29,
 *                                                              38, 39, 40, 41
 *
 * hi = word bits 8..14, lo = word bits 1..7: the two 7-bit halves a stock
 * p-lock writes (a lock slot's value and its 0x80 0x80 fine slot). So a lock
 * on a step arrives in the block its trig plays. Every track is sent again when
 * the port comes up and when the host asks (0026's hello and re-hello).
 *
 * The dirty gate (design.md "The dirty gate"): the stub compares only when it has a reason. Everything that writes
 * the 18 words sets the track's bit in the gate (0021's hook_gate + 8, one or.l): the trig loop's block copy and its
 * p-lock overlay, the knob word writer (three detours below), 0029's FX 38..41 writer, 0026's hello. With the gate 0
 * and the active kit the one last seen the stub runs the displaced instructions and nothing else. Every 16th block
 * it compares all 13 tracks anyway (the sweep): a change it finds on a track nobody marked is sent then and counted
 * in sfx_missed (hook_gate + 6), which every test wants 0.
 *
 * It writes nothing the firmware reads. It runs in the audio interrupt
 * (level 5), from the block driver right after fx_generate (detour at
 * 0x401213a0, 0006's site), so it never waits. It calls the OS's USB MIDI
 * sender (0x400029e0) only when that is safe from here, with 0021's tests
 * [measured, OS 1.73, mods/0021-ext/ext.c]: the sender's mutex (0x42f67a28)
 * free, its SysEx state (0x413db244) idle, its 4 KB ring fill (0x413db258)
 * under 3800, at least two free USB requests in the pool (head 0x413db390,
 * next at +52), and a host has configured the port (0x413db254 == 1: else the
 * sender would drop it and the shadow would claim it sent). Otherwise the
 * track stays pending for the next block. At most P_MAXB messages a block.
 *
 * A kit switch (a pattern on another kit, while stopped or before a track's next trig) leaves the trig array on the
 * old kit's sounds until each track trigs: the trig loop copies the kit only then (trig_kit_copied != the trig's
 * kit). So from an active kit change on, each track reports its words from the active kit itself (live kit k at
 * 0x412558e3 + 2531 k: sound t's words at + 42 + 152 t + 20, the FX track's at + 1866) until its trig_kit_copied is
 * the active kit (its first trig has copied it, its p-locks on top). RELOAD KIT / RELOAD ALL / LOAD need none of
 * this: kit_push (0x4011f89e) copies every track's sound into the trig array itself [code; measured, rytm-emu].
 */
#include <stdint.h>

typedef void (*send_fn)(int32_t len, const uint8_t *data);
#define USB_MIDI_SEND  ((send_fn)0x400029e0u)
#define SENDER_MUTEX   (*(volatile uint32_t *)0x42f67a28u)
#define SYSEX_STATE    (*(volatile uint32_t *)0x413db244u)
#define PORT_STATE     (*(volatile uint32_t *)0x413db254u)
#define RING_FILL      (*(volatile uint32_t *)0x413db258u)
#define POOL_HEAD      (*(const volatile uint32_t *const volatile *)0x413db390u)

extern const volatile uint16_t trig_sound_array[];   /* 13 x 42 words */
#define ACTIVE_KIT  (*(const volatile int32_t *)0x800067b8u)
extern volatile uint8_t hook_gate[16];               /* 0021's gate line (ext.c "Per-block gates"), zero at boot */
#define G_KIT   hook_gate[5]                         /* the active kit last seen, its low byte (the stub's compare) */
#define G_MISS  hook_gate[6]                         /* sfx_missed, held at 255 */
#define G_SFX   (*(volatile uint32_t *)(void *)(hook_gate + 8))   /* bit t: look at track t; bit 16 + t: send it whatever
                                                                     the shadow says (a resend) */
#define G_DIV   (*(volatile int32_t *)(void *)(hook_gate + 12))   /* blocks to the next sweep (the stub counts it down) */
#define SWEEP   16
#define G_HOLD  0x8000u                              /* in G_SFX: some track is held (st.hotm not 0): the stub looks */
#define HOT     4                                    /* blocks a marked track that shows no change is looked at again (a
                                                        writer marks at its entry: the store follows) */
#define HOT_KM  3000                                 /* the same for a track that reads the live kit: the UI task's bank
                                                        drain writes it up to half a second after the knob writer ran
                                                        [measured: 670 blocks]; 2 s */
#define KIT_COPIED  ((const volatile int32_t *)0x8000fc58u)   /* per track: the kit its trig array holds (-1: none) */
#define LIVE_KITS   ((const volatile uint8_t *)0x412558e3u)   /* live kit k at + 2531 k (all 128 resident) */

#define TW 42                                        /* words a track */
#define FX 12

/* Written at run time: the shadows (the message bytes last sent: track t < 12 at 2 t, two; the FX track at 24,
   twelve); the active kit last seen and the tracks that read it (bit t) instead of the trig array; the track the scan
   starts at; port: the host's port was up at the last look; nosweep: tests only (--poke), the sweep off; hot: per
   track, the looks left while it is held; missed: changes only the sweep found; sweeps, runs: counts.
   (pend, rr_div, rr_t: the round robin's, gone with the dirty gate; kept so the fields after them stay.) */
struct sfx_st { uint8_t sh[24 + 12]; uint32_t pend, km; int32_t kit; uint8_t rr_div, rr_t, next_t;
                uint8_t port, nosweep; uint16_t hot[13]; uint32_t missed, sweeps, runs;
                uint16_t hotm, kch; };   /* hotm: the tracks held (bit t: hot[t] looks left); kch: marked by a kit change */
struct sfx_st sfx_st = {{0}, 0, 0, 0, 1, 0, 0, 0, 0, {0}, 0, 0, 0, 0, 0};
/* the tests and tools/emu/sfxmiss.py read these by offset */
_Static_assert(__builtin_offsetof(struct sfx_st, km) == 40 && __builtin_offsetof(struct sfx_st, port) == 51 &&
               __builtin_offsetof(struct sfx_st, nosweep) == 52 && __builtin_offsetof(struct sfx_st, missed) == 80 &&
               __builtin_offsetof(struct sfx_st, sweeps) == 84 && __builtin_offsetof(struct sfx_st, runs) == 88 &&
               __builtin_offsetof(struct sfx_st, hotm) == 92, "sfx_st offsets (sfx_emu.py SFX_ST, sfxmiss.py)");
#define st sfx_st
#define sh st.sh
#define next_t st.next_t

static const uint8_t fxw[6] = {0, 29, 38, 39, 40, 41};

/* 0.5.3 (0026 design.md "quiet"): 1 while no Sidecar host has spoken on the USB link (0026's UI tick writes it): the
   link counts as down (sfx_block below); when the host speaks every track is sent again (st.port, 0026's resend). */
extern volatile uint32_t rui_quiet;

static int can_send(void) {
  const volatile uint32_t *h;
  int n = 2;
  if (SENDER_MUTEX != 0 || SYSEX_STATE != 0 || PORT_STATE != 1 || RING_FILL > 3800)
    return 0;
  h = POOL_HEAD;
  while (n-- > 0) {
    if (!h) return 0;
    h = (const volatile uint32_t *)h[13];
  }
  return 1;
}

/* The track's words now as message bytes (hi, lo each) in b: one word for t < 12, six for the FX track (fxw[0] is 0:
   sound index 0 too). From the trig array, or after a kit change from the active kit k until the track's trig has
   copied it. Returns the byte count. */
static int bytes(int t, uint8_t *b, int32_t k) {
  const volatile uint8_t *p = (const volatile uint8_t *)(trig_sound_array + TW * t);
  int i, n = t < FX ? 2 : 12;
  if (st.km >> t & 1) {
    if (KIT_COPIED[t] == k)
      st.km &= ~(1u << t);
    else
      p = LIVE_KITS + 2531 * k + 42 + 152 * t + (t < FX ? 20 : 0);
  }
  for (i = 0; i < n; i += 2) {
    const volatile uint8_t *q = p + 2 * fxw[i >> 1];
    b[i] = q[0] & 0x7f;
    b[i + 1] = q[1] >> 1;
  }
  return n;
}

void sfx_block(void) {
  uint8_t m[20];
  int k, t, i, n, d, sent = 0, maxb, sweep = 0;
  uint32_t g, scan, bit;
  uint8_t *s;
  int32_t kit = ACTIVE_KIT;
  st.runs++;
  if (G_DIV <= 0) {                           /* the stub's count ran out (or the first block after boot) */
    G_DIV = SWEEP;
    if (!st.nosweep) { sweep = 1; st.sweeps++; }
  }
  if (kit != st.kit) {
    st.kit = kit;
    G_KIT = (uint8_t)kit;
    st.km = 0x1fff;                           /* every track reads the new kit until its trig */
    G_SFX |= 0x1fff;
    st.kch = 0x1fff;                          /* (the kit is there already: the short hold, not the drain's) */
  }
  if (PORT_STATE != 1 || rui_quiet) {         /* nobody to tell: the port is down, or 0026 is quiet (0.5.3: no Sidecar host has
                                                 spoken on this link). Nothing compared, nothing sent, the marks dropped:
                                                 the stub is back on its fast path. When the port comes up, or the host
                                                 speaks, every track is sent (st.port, and 0026's resend at its hello) */
    st.port = 0;
    st.hotm = 0;
    G_SFX = 0;
    return;
  }
  if (!st.port) { st.port = 1; G_SFX |= 0x1fff1fffu; }
  g = G_SFX;
  scan = sweep ? 0x1fff : ((g | g >> 16) & 0x1fff) | st.hotm;
  __asm__("moveq #P_MAXB,%0" : "=d"(maxb));   /* build param, range-checked in stub */
  t = next_t;
  for (k = 0; k <= FX; k++, t = (t == FX ? 0 : t + 1)) {
    bit = 1u << t;
    if (!(scan & bit))
      continue;
    n = bytes(t, m + 7, kit);
    s = sh + 2 * t;
    d = g >> 16 >> t & 1;
    for (i = 0; i < n; i++)
      if (s[i] != m[7 + i]) d = 1;
    if (!d) {
      if (g & bit) {                          /* a mark, nothing yet: the mark is taken and the track held: looked at
                                                 for a while more. A new mark while it is held starts the hold again
                                                 (review M1: one bit for both let the second mark inherit the time left) */
        G_SFX &= ~bit;
        st.hotm |= (uint16_t)bit;
        st.hot[t] = (st.kch & bit) ? HOT : (st.km & bit) ? HOT_KM : HOT;
        st.kch &= (uint16_t)~bit;
      } else if ((st.hotm & bit) && !--st.hot[t]) {
        st.hotm &= (uint16_t)~bit;
      }
      continue;
    }
    if (!((g | g >> 16 | st.hotm) & bit)) {   /* only the sweep saw it: a writer without a mark */
      st.missed++;
      if (G_MISS != 255) G_MISS++;
    }
    G_SFX |= bit;                             /* (it stays marked should the send below be refused) */
    st.kch &= (uint16_t)~bit;                 /* (a change: the kit-change mark has served, sent now or next block) */
    if (sent >= maxb || !can_send())
      break;                                  /* marked: retried next block */
    m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x20; m[5] = 1; m[6] = t;
    m[7 + n] = 0xf7;
    USB_MIDI_SEND(8 + n, m);
    for (i = 0; i < n; i++)
      s[i] = m[7 + i];
    st.hotm &= (uint16_t)~bit;
    G_SFX &= ~(bit | bit << 16);
    sent++;
  }
  next_t = t;                                 /* round robin over refused sends */
  if (st.hotm) G_SFX |= G_HOLD; else G_SFX &= ~G_HOLD;
}

/* The detour at 0x401213a0 (addql #4,%sp; clrl %d1; lea 0x8000e508,%a1). The gate first, on one data line
   (hook_gate) and the active kit's: the sweep's count, the kit against the one last seen, the marks; nothing to do:
   the displaced instructions and back at 0x401213aa. Else sfx_block with d0/d1/a0/a1 kept, then the same. sfx_block
   is a C function (d2-d7/a2-a6 callee-saved); it uses no EMAC.
   The three markers (registry: 0x4011da62, 0x40120968, 0x4011f3fa; each 6 B of two whole instructions with nothing
   pc-relative, re-emitted): one or.l into the gate, atomic against the interrupt that clears.
   - sfx_copy_det, the entry of the trig array's only block copy (src, track): d0 / d1 are free at a C entry;
   - sfx_lock_det, the trig loop's p-lock overlay, per lock record: d6 = the record's track after the first
     instruction; d7 is free (the next instruction loads it);
   - sfx_knob_det, the entry of the knob word writer (value, track, index). */
__asm__(
"	.if	(P_MAXB < 1) + (P_MAXB > 8)\n"
"	.error	\"0025 maxb: 1..8\"\n"
"	.endif\n"
"	.align	2\n"
"	.globl	sfx_hook, sfx_copy_det, sfx_lock_det, sfx_knob_det\n"
"	.balign	16\n"
"sfx_hook:\n"
"	move.l	%d0,-(%sp)\n"
"	subq.l	#1,hook_gate+12\n"
"	ble.s	1f\n"
"	move.l	0x800067b8,%d0\n"
"	cmp.b	hook_gate+5,%d0\n"
"	bne.s	1f\n"
"	tst.l	hook_gate+8\n"
"	bne.s	1f\n"
"	move.l	(%sp)+,%d0\n"
"	addq.l	#4,%sp\n"
"	clr.l	%d1\n"
"	lea	0x8000e508,%a1\n"
"	jmp	0x401213aa\n"
"1:	move.l	(%sp)+,%d0\n"
"	lea	-16(%sp),%sp\n"
"	movem.l	%d0-%d1/%a0-%a1,(%sp)\n"
"	jsr	sfx_block\n"
"	movem.l	(%sp),%d0-%d1/%a0-%a1\n"
"	lea	16(%sp),%sp\n"
"	addq.l	#4,%sp\n"                          /* displaced, verbatim */
"	clr.l	%d1\n"
"	lea	0x8000e508,%a1\n"
"	jmp	0x401213aa\n"
"sfx_copy_det:\n"
"	move.l	8(%sp),%d0\n"
"	moveq	#1,%d1\n"
"	lsl.l	%d0,%d1\n"
"	and.l	#0x1fff,%d1\n"                       /* (a track above 12 marks nothing: the routine refuses it itself) */
"	or.l	%d1,hook_gate+8\n"
"	lea	-16(%sp),%sp\n"                       /* displaced, verbatim */
"	moveq	#12,%d0\n"
"	jmp	0x4011da68\n"
"sfx_lock_det:\n"
"	move.w	(%a0),%d6\n"                         /* displaced, verbatim */
"	move.w	4(%a0),%d4\n"
"	moveq	#1,%d7\n"
"	lsl.l	%d6,%d7\n"                           /* (the count is d6's low 6 bits: the track) */
"	and.l	#0x1fff,%d7\n"
"	or.l	%d7,hook_gate+8\n"
"	jmp	0x4012096e\n"
"sfx_knob_det:\n"
"	move.l	8(%sp),%d0\n"
"	moveq	#1,%d1\n"
"	lsl.l	%d0,%d1\n"
"	and.l	#0x1fff,%d1\n"
"	or.l	%d1,hook_gate+8\n"
"	move.l	8(%sp),%d0\n"                        /* displaced, verbatim */
"	moveq	#42,%d1\n"
"	jmp	0x4011f400\n");

/* ---------------------------------------------------------------------------
 * Persistent FX words 38..41 (M1b-b, rytm-teensy 2026-10-16-sidecar-send-fx-storage.md): the four live-only FX words
 * get kit storage (storage 0x816..0x81D, after the FX block's 38 words) and p-lock storage as new lock types on the
 * FX track: 42..45 the hi halves (bits 8..14) of FX 38..41, 46..49 the lo halves (bits 1..7), each a plain 64-step
 * slot, never a 0x80 0x80 continuation. Stock skips types above 41 at load (0x40009040) and drops them at its next
 * full rebuild; it never reads 0x816. Without these hooks a live FX 38..41 lock would be saved by stock as types
 * 9..12 (its reverse map 0x401c589c has 38 entries and runs into the next table): FX 18..21 locks.
 * ------------------------------------------------------------------------- */
#define LOCK_TRACK 5674          /* live lock array: a track's bytes */
#define LOCK_STEP 88             /* a step: 42 words, then the u32 lock count at +84 */
#define LOCK_FINE 5632           /* a track's 42 fine flags */

/* Load (0x40008f98), a slot of type 42..49 on track 12: merge its 64 values into live FX index 38..41. */
void sfx_lock_merge(const volatile uint8_t *slot, volatile uint8_t *live) {
  int ty = slot[0] - 42, k = 38 + (ty & 3), st;
  volatile uint8_t *tr = live + LOCK_TRACK * 12;
  for (st = 0; st < 64; st++) {
    int v = slot[2 + st];
    volatile uint16_t *w = (volatile uint16_t *)(tr + LOCK_STEP * st + 2 * k);
    uint32_t o;
    if (v & 0x80) continue;
    o = *w;
    if (o == 0xffff) {
      o = 0;
      ++*(volatile uint32_t *)(tr + LOCK_STEP * st + 84);
    }
    *w = ty < 4 ? (uint16_t)((o & 0x00ff) | v << 8) : (uint16_t)((o & 0xff00) | v << 1);
  }
  if (ty >= 4) tr[LOCK_FINE + k] = 1;
}

/* Full rebuild (0x40009216) at FX index k >= 38 of track 12, with locks: the hi slot at n, the lo slot at n + 1 when
   the index has its fine flag (exactly the slots stock counted for it). w: the index's word on step 0. */
void sfx_rebuild_c(volatile uint8_t *slots, const volatile int16_t *w, int n, int k4, int fine) {
  volatile uint8_t *h = slots + 66 * n, *l = h + 66;
  int st, k = k4 >> 2;
  h[0] = 42 + k - 38; h[1] = 12;
  if (fine) { l[0] = 46 + k - 38; l[1] = 12; }
  for (st = 0; st < 64; st++, w += LOCK_STEP / 2) {
    int v = *w;
    h[2 + st] = v < 0 ? 0xff : (v >> 8) & 0x7f;
    if (fine) l[2 + st] = v < 0 ? 0xff : (v >> 1) & 0x7f;
  }
}

__asm__(
"	.align	2\n"
/* 0x40009040 (cmpl %d4,%d6 / bltw 0x40009128; d6 = 41, d4 the slot's type, d2 its track, a2 the slot, a3 the live
   locks): reimplemented, not re-emitted (a pc-relative branch). Types 0..41 go on to 0x40009046 as before; 42..49
   on track 12 are merged, then the next slot with no continuation context (d0 = d1 = -1); anything else is skipped
   as stock skips it (d0/d1 kept). */
"	.globl	sfx_lock_load\n"
"sfx_lock_load:\n"
"	cmp.l	%d4,%d6\n"
"	blt.s	1f\n"
"	jmp	0x40009046\n"
"1:	moveq	#49,%d6\n"
"	cmp.l	%d4,%d6\n"
"	blt.s	2f\n"
"	moveq	#12,%d6\n"
"	cmp.l	%d2,%d6\n"
"	bne.s	2f\n"
"	move.l	%a3,-(%sp)\n"
"	move.l	%a2,-(%sp)\n"
"	jsr	sfx_lock_merge\n"
"	addq.l	#8,%sp\n"
"	moveq	#-1,%d0\n"
"	moveq	#-1,%d1\n"
"2:	jmp	0x40009128\n"
/* 0x400092aa (moveq #12,%d4; cmpl %d1,%d4; bnew 0x40009354), the rebuild's track test, reimplemented (a pc-relative
   branch; the stub's six bytes leave the branch's displacement word dead, nothing branches into it). Not 0x400092b2:
   tracks 0..11 branch back to 0x400092b6. Track 12 (d1): d3 = 4 k, d0 the next slot, a0 the slots, a1 the index's
   word on step 0, d2 1 with the fine flag. k >= 38: our slots, then 0x4000932c (d0 = the count stock reserved,
   sp@(44)) and on to the next track. */
"	.globl	sfx_rebuild\n"
"sfx_rebuild:\n"
"	moveq	#12,%d4\n"
"	cmp.l	%d1,%d4\n"
"	beq.s	1f\n"
"	jmp	0x40009354\n"
"1:	cmp.l	#152,%d3\n"
"	blt.s	2f\n"
"	lea	-12(%sp),%sp\n"
"	movem.l	%d1/%a0-%a1,(%sp)\n"
"	move.l	%d2,-(%sp)\n"
"	move.l	%d3,-(%sp)\n"
"	move.l	%d0,-(%sp)\n"
"	move.l	%a1,-(%sp)\n"
"	move.l	%a0,-(%sp)\n"
"	jsr	sfx_rebuild_c\n"
"	lea	20(%sp),%sp\n"
"	movem.l	(%sp),%d1/%a0-%a1\n"
"	lea	12(%sp),%sp\n"
"	jmp	0x4000932c\n"
"2:	jmp	0x400092b2\n"
/* 0x40009454 (movel %a1@(0,%a0:l:4),%d5; clrl %d4) in the incremental save: d0 = 12, d3 the track, a0 the index.
   FX index >= 38: the save's own tail call into the full rebuild (0x40009572: d1, a2, a4 still its arguments). */
"	.globl	sfx_incr\n"
"sfx_incr:\n"
"	cmp.l	%d0,%d3\n"
"	bne.s	1f\n"
"	moveq	#37,%d2\n"
"	cmp.l	%a0,%d2\n"
"	bcc.s	1f\n"
"	jmp	0x40009572\n"
"1:	move.l	(0,%a1,%a0.l*4),%d5\n"         /* displaced, verbatim */
"	clr.l	%d4\n"
"	jmp	0x4000945a\n"
/* FX loader 0x40007f42 (lsll #8,%d0; movew %d0,%a0@(8)): a0 the live FX words, a1 the storage block (0x7C6): then
   storage +0x50..+0x57 (kit 0x816..0x81D) -> live words 38..41 (+76). */
"	.globl	sfx_kload\n"
"sfx_kload:\n"
"	lsl.l	#8,%d0\n"
"	move.w	%d0,8(%a0)\n"
"	move.l	0x50(%a1),76(%a0)\n"   /* misaligned longs: ColdFire splits them (stock moves words at odd addresses) */
"	move.l	0x54(%a1),80(%a0)\n"
"	jmp	0x40007f48\n"
/* FX saver 0x40007f8c (lsll #8,%d0; movew %d0,%a2@(68)): a2 the storage block, a1 past the 38 live words (live + 76):
   live words 38..41 -> storage +0x50..+0x57. */
"	.globl	sfx_ksave\n"
"sfx_ksave:\n"
"	lsl.l	#8,%d0\n"
"	move.w	%d0,68(%a2)\n"
"	move.l	(%a1),0x50(%a2)\n"
"	move.l	4(%a1),0x54(%a2)\n"
"	jmp	0x40007f92\n");
