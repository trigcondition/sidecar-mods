/*
 * 0025-sendfx-report: a read-only reporter for the Sidecar send FX
 * (rytm-teensy docs/superpowers/specs/2026-10-16-sidecar-send-fx-storage.md).
 * Every audio block it compares the words the trig loop last wrote to the
 * per-track trig array (trig_sound_array, 0x8000e5b0 + 84 t: after p-locks,
 * before the LFO), as the message halves below, with what it last sent, and sends a changed track to the USB
 * host as host-link SysEx 0x20 SENDFX (rytm-teensy sim/protocol.py):
 *
 *   F0 7D 52 54 20 <ver 1> <track 0..11> <hi> <lo> F7          SFX1 / SFX2 (0029's
 *                                                              sc_sfx1 / sc_sfx2)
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
                uint16_t hotm, kch; int16_t lk[8];      /* hotm: the tracks held (bit t: hot[t] looks left); kch: marked
                                                          by a kit change; lk: core's 8 FX lock values at the last look */
                int16_t lks[12][2];                     /* (2026-12-13) SFX1 / SFX2's lock + 1 (0: none) of the trig
                                                          tracks 0..11 play (sfx_take, from 0029's latch) */
                uint32_t spwatch;                       /* (#71) the watch's calls that found a scene change */
                uint32_t kxw, kx; };                    /* (prf) prf_kx.want as last seen; a begin owed (1), or its end (2) */
struct sfx_st sfx_st = {{0}, 0, 0, 0, 1, 0, 0, 0, 0, {0}, 0, 0, 0, 0, 0, {0}};
/* the tests and tools/emu/sfxmiss.py read these by offset */
_Static_assert(__builtin_offsetof(struct sfx_st, km) == 40 && __builtin_offsetof(struct sfx_st, port) == 51 &&
               __builtin_offsetof(struct sfx_st, nosweep) == 52 && __builtin_offsetof(struct sfx_st, missed) == 80 &&
               __builtin_offsetof(struct sfx_st, sweeps) == 84 && __builtin_offsetof(struct sfx_st, runs) == 88 &&
               __builtin_offsetof(struct sfx_st, hotm) == 92, "sfx_st offsets (sfx_emu.py SFX_ST, sfxmiss.py)");
#define st sfx_st
#define sh st.sh
#define next_t st.next_t

static const uint8_t fxw[6] = {0, 29, 38, 39, 40, 41};

/* core-ar2 0.22 mod p-locks (2026-11-29): FX words 38..41 are 8 core-ar2 lockable kit fields (0029: a hi
   and a lo half a word), so a lock on one is core's (a row with the field's code), never in the trig array. While a
   trig plays, core keeps its locks per track (core_lock_now: set by core_rows_trig in the sequencer clock's level-2
   interrupt, at each trig record, and cleared by core_rows_now_reset at a load, CREATE NEW or a stopped kit change); a half
   with a lock reports the lock, else the trig array's (the kit's). Plain reads: core_lock_value_code reads
   core_lock_now; the codes are 0029's sfu_codes (hi 38..41, lo 38..41; core_lock_code, worked out in the UI task: its
   first call builds core's hash), 1 until 0029's first tick (no code: core answers -1). A base edit since the trig
   (0029 marks the half in the trig array's word: bit 15 hi, bit 0 lo, bits the word never uses; 0029 clears them at
   the FX track's next trig) is heard over the lock: a marked half reports the trig array's (2026-11-30). A lock value is
   masked to 7 bits (a SysEx data byte). */
int core_lock_value_code(int track, int code);
extern volatile uint8_t sfu_codes[10];
/* SFX1 / SFX2 (2026-12-13, sidecar-mods#29): each half is a lockable sound field of its own (0029's sc_sfx1 / sc_sfx2,
   codes sfu_codes[8] / [9]), no longer sound index 0's halves. A track's report reads them from the sound the trig plays
   (core_track_sound: the kit's sound or a sound lock's pool sound, the item core filed at the push; the live kit's sound
   after a kit change until the track's trig copied it), core's bytes at +0x6d / +0x6e (sound scope bits 0..6 and 7..13),
   and core's lock of the trig playing on top, as the FX track's words 38..41. A base edit since the trig (0029 marks it in
   the track's trig-array word 0: bit 15 SFX1, bit 0 SFX2) is heard over the lock. */
void *core_track_sound(int32_t track);
/* The trig a track plays, not the one the clock filed (2026-12-13, owner: rc1's timing). Core sets a trig's locks
   (core_lock_now) when the clock files its trig record into the track's trig queue, about a step before the trig loop
   plays it. 0029 latches SFX1 / SFX2's lock values per queue slot at the filing (ev_seq_step: 0x800067a4 + t, bits
   0..3, the slots in use); the trig loop marks the track in sfx_cp where it empties a slot to play it (sfx_play_det)
   and this block takes the values of the slot it emptied (emptied since the filing look, or seen emptied there:
   `done`; the latest filed of them). So a drum track's SFX changes come with the trig that plays, as rc1's stock lock
   of sound index 0 did; a kit load takes nothing (the values stay). (Fix round, review M2) A played slot the latch never
   saw (a pad, after STOP) takes the sound's own values, and STOP or a project load drops them (0029's clr). */
struct sfu_latch { uint8_t mirror[12], done[12]; uint16_t seq; uint16_t sq[12][4]; uint8_t v[12][4][2];
                   uint8_t p2[12], pv[12][2], clr; };   /* (fix round: p2 / pv step 2's held values at PLAY, clr) */
extern volatile struct sfu_latch sfu_lt;
#define QUEUED ((const volatile uint8_t *)0x800067a4)
volatile uint32_t sfx_cp = 0;   /* bit t: the trig loop played a queued trig of track t (sfx_play_det) */
static void sfx_take(int t) {
  uint32_t gone = ((sfu_lt.mirror[t] & ~QUEUED[t]) | sfu_lt.done[t]) & 15u, left;
  int s, b = -1;
  if (!gone) {                                /* (review M2) a played slot the latch never saw (a pad, after STOP): the */
    st.lks[t][0] = st.lks[t][1] = 0;          /* sound's own values, as rc1 (stock restored the trig array) */
  } else {
    for (s = 0; s < 4; s++)
      if (gone >> s & 1 && (b < 0 || (int16_t)(sfu_lt.sq[t][s] - sfu_lt.sq[t][b]) > 0)) b = s;
    st.lks[t][0] = sfu_lt.v[t][b][0];
    st.lks[t][1] = sfu_lt.v[t][b][1];
    sfu_lt.mirror[t] &= (uint8_t)~gone;
    sfu_lt.done[t] = 0;
    if (sfu_lt.p2[t]) {                       /* (review M1) PLAY's step 1 played: the slot still queued is step 2 */
      left = sfu_lt.mirror[t] & 15u;
      for (s = 0; s < 4; s++)
        if (left >> s & 1) {
          sfu_lt.v[t][s][0] = sfu_lt.pv[t][0];
          sfu_lt.v[t][s][1] = sfu_lt.pv[t][1];
        }
      sfu_lt.p2[t] = 0;
    }
  }
  {                                           /* the trig ends a base edit's hold: 0029's marks (word 0 bit 15 / bit 0) */
    volatile uint8_t *p = (volatile uint8_t *)(0x8000e5b0u + 84u * (uint32_t)t);   /* (trig_sound_array + TW t) */
    p[0] &= 0x7f;
    p[1] &= 0xfe;
  }
}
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

/* (#71 option B, 0.6.1) Scene locks on the Sidecar's fields. core-ar2 keeps them in the active kit's scene list of 48
   entries {value 8.8, track, code, scene} (scenes.c: the live kit + 2190), the fields' entries with their lock codes
   (0029's sfu_codes: FX P2..P5's halves 0..7 on track 12, SFX1 / SFX2 8 / 9 on the drum tracks). As core_scene_value
   (and stock for its own parameters): the active scene's lock (kit + 0x97e, 0..11, 0xff none) replaces the value (the
   kit's or the trig's lock). Performance depths on these fields do not play: the cost of following a moving amount in
   the audio interrupt missed the bar (design.md "Scene locks", round 2), so 0029 refuses those entries.
   Cost: the interrupt never walks the list. The UI task does (sfx_sp_build: 0029's tick, ~20 Hz, and its scene set
   hook, at once): our entries into a compact table (sp_tabs, double-buffered: built in the other, then sp_cur flipped),
   each track's entries' signature against the last build (a changed track marked before the flip: a compare in
   between finds no change and holds the track, HOT, so it is never the sweep's alone), and the scene byte's address
   for the stub (sp_wt.scn, 0 while no scene entry of ours exists). The stub (sfx_hook) compares the scene byte with
   the last look in its fast path; a change goes to sfx_block, whose sp_watch takes it and looks at the tracks once. */
#define KIT_SCENE  0x97e
#define KIT_SCN    2190
#define SP_MAX     48

struct sp_ent { uint8_t t, j, pad, v; };   /* track, slot, scene, the lock (a whole step) */
struct sp_tab { int32_t kit; uint16_t n, spt; uint16_t sig[13]; struct sp_ent e[SP_MAX]; };
struct sp_tab sp_tabs[2];
volatile uint8_t sp_cur;
/* the stub's watch (offsets used in sfx_hook): the scene byte's address (0: no scene entry of ours) and the scene at
   the last look */
struct sp_wt { const volatile uint8_t *scn; uint8_t sc, pad_[3]; } __attribute__((aligned(4)));
struct sp_wt sp_wt;
_Static_assert(__builtin_offsetof(struct sp_wt, scn) == 0 && __builtin_offsetof(struct sp_wt, sc) == 4, "sp_wt (sfx_hook)");

/* the slot of lock code c on track t (FX: 0..7 = sfu_codes[0..7]; a drum track: 0 / 1 = SFX1 / SFX2), else -1 */
static int sp_slot(int t, int c) {
  int j;
  if (c < 42) return -1;                      /* (sfu_codes are 1 until 0029's first tick) */
  if (t == FX) {
    for (j = 0; j < 8; j++)
      if (c == sfu_codes[j]) return j;
  } else if (t < FX) {
    if (c == sfu_codes[8]) return 0;
    if (c == sfu_codes[9]) return 1;
  }
  return -1;
}

/* (UI task: 0029's tick and its scene set hook) the table of our entries in the active kit's scene list, published.
   UI task only: every set of the scene list runs there (0029 design.md); a call while one runs (it should never
   happen) returns at once and the next tick builds the table (review L2). */
static volatile uint8_t sp_busy;
void sfx_sp_build(void) {
  int32_t k = ACTIVE_KIT;
  const volatile uint8_t *kit = (uint32_t)k < 128u ? LIVE_KITS + 2531 * k : 0, *e;
  struct sp_tab *o = &sp_tabs[sp_cur & 1], *nb = &sp_tabs[(sp_cur & 1) ^ 1];
  uint32_t d = 0;
  int i, t, j, n = 0;
  uint16_t spt = 0;
  if (sp_busy) return;
  sp_busy = 1;
  for (t = 0; t <= FX; t++) nb->sig[t] = 0;
  if (kit)
    for (i = 0, e = kit + KIT_SCN; i < 48; i++, e += 5) {
      if ((t = e[2]) > FX || e[4] > 11 || (j = sp_slot(t, e[3])) < 0 || n >= SP_MAX) continue;
      nb->e[n].t = (uint8_t)t, nb->e[n].j = (uint8_t)j, nb->e[n].pad = e[4], nb->e[n].v = e[0] & 0x7f;
      nb->sig[t] = (uint16_t)((nb->sig[t] << 3 | nb->sig[t] >> 13) ^ (e[0] << 8 | e[1]) ^ (e[3] << 4 | e[4]) ^ i << 9) + 1;
      spt |= (uint16_t)(1u << t);
      n++;
    }
  for (t = 0; t <= FX; t++)
    if (nb->sig[t] != (o->kit == k ? o->sig[t] : 0) || (o->kit != k && (o->spt >> t & 1))) d |= 1u << t;
  nb->kit = k, nb->n = (uint16_t)n, nb->spt = spt;
  if (d) __asm__ volatile("or.l %0,hook_gate+8" : : "d"(d) : "memory");   /* (before the flip: see above) */
  sp_cur = (uint8_t)((sp_cur & 1) ^ 1);
  sp_wt.scn = spt && kit ? kit + KIT_SCENE : 0;
  sp_busy = 0;
}

/* the scene's lock on the message bytes b of track t (FX: b[4..11], words 38..41) */
static void sp_apply(int t, uint8_t *b, int32_t k, const struct sp_tab *tb) {
  int i, scene = (int8_t)LIVE_KITS[2531 * k + KIT_SCENE];
  const struct sp_ent *x;
  for (i = 0, x = tb->e; i < tb->n; i++, x++)
    if (x->t == t && x->pad == scene)
      b[t < FX ? x->j : x->j < 4 ? 4 + 2 * x->j : 5 + 2 * (x->j - 4)] = x->v;
}

/* the table's entries on top of track t's bytes, when the table is the active kit's */
static void sp_on(int t, uint8_t *b, int32_t k) {
  const struct sp_tab *tb = &sp_tabs[sp_cur & 1];
  if (tb->kit == k && (uint32_t)k < 128u && (tb->spt >> t & 1)) sp_apply(t, b, k, tb);
}

/* the watch (sfx_block, every call while a scene entry of ours exists; the stub calls it on a change): the scene
   against the last look, taken; -> the tracks to look at */
static uint32_t sp_watch(void) {
  const volatile uint8_t *p = sp_wt.scn;
  if (!p || *p == sp_wt.sc) return 0;
  sp_wt.sc = *p;
  st.spwatch++;
  return sp_tabs[sp_cur & 1].spt;
}

/* The track's words now as message bytes (hi, lo each) in b: SFX1 / SFX2 for t < 12, six words for the FX track. From
   the trig array (the sound the trig plays for t < 12), or after a kit change from the active kit k until the track's
   trig has copied it. Returns the byte count. */
static int bytes(int t, uint8_t *b, int32_t k) {
  const volatile uint8_t *p = (const volatile uint8_t *)(trig_sound_array + TW * t);
  int i, n = t < FX ? 2 : 12, km = 0;
  if (st.km >> t & 1) {
    if (KIT_COPIED[t] == k)
      st.km &= ~(1u << t);
    else
      km = 1, p = LIVE_KITS + 2531 * k + 42 + 152 * t + (t < FX ? 20 : 0);
  }
  if (t < FX) {
    const volatile uint8_t *s = km ? 0 : (const volatile uint8_t *)core_track_sound(t);
    int v;
    if (!s) s = LIVE_KITS + 2531 * k + 42 + 152 * t;   /* (no push yet, or a kit change: the active kit's sound) */
    b[0] = s[0x6d] >> 1;
    b[1] = (uint8_t)((s[0x6d] & 1) << 6 | s[0x6e] >> 2);
    if (!km) {   /* (the playing trig's, latched: sfx_take) */
      if (!(p[0] & 0x80) && (v = st.lks[t][0])) b[0] = (uint8_t)((v - 1) & 0x7f);
      if (!(p[1] & 0x01) && (v = st.lks[t][1])) b[1] = (uint8_t)((v - 1) & 0x7f);
    }
    sp_on(t, b, k);                           /* (#71) the active scene's lock */
    return 2;
  }
  for (i = 0; i < n; i += 2) {
    const volatile uint8_t *q = p + 2 * fxw[i >> 1];
    b[i] = q[0] & 0x7f;
    b[i + 1] = q[1] >> 1;
  }
  if (t == FX && !(st.km >> FX & 1))   /* the trig array's words: core's locks of the trig playing on top */
    for (i = 0; i < 4; i++) {
      const volatile uint8_t *q = p + 2 * (38 + i);
      int v;
      if (!(q[0] & 0x80) && (v = core_lock_value_code(FX, sfu_codes[i])) >= 0) b[4 + 2 * i] = (uint8_t)(v & 0x7f);
      if (!(q[1] & 0x01) && (v = core_lock_value_code(FX, sfu_codes[4 + i])) >= 0) b[5 + 2 * i] = (uint8_t)(v & 0x7f);
    }
  sp_on(FX, b, k);                            /* (#71) */
  return n;
}

/* core's 8 FX lock values (core_lock_now through core_lock_value_code) against the last look: 1 on a change. They change
   where no stock writer's marker is: core_rows_trig while the clock makes a trig record (playing: 0029's ev_seq_step mark
   comes at the clock's end, after it; stopped: no step at all) and core_rows_now_reset (a load, CREATE NEW, a stopped
   kit change). Looked at in each sweep's block before the compare, in this interrupt (level 5: neither writer can come
   between the look and the compare), so such a change is a mark and never the sweep's alone (review 2026-12-04 M2:
   0029's 20 Hz lock_watch in the UI task lost that race to the 16-block sweep). 8 calls every 16th block, none in
   the other blocks. */
static uint32_t lock_look(void) {
  int i, v;
  uint32_t d = 0;
  for (i = 0; i < 8; i++) {
    v = core_lock_value_code(FX, sfu_codes[i]);
    if (v != st.lk[i]) { st.lk[i] = (int16_t)v; d = 1u << FX; }
  }
  return d;
}

/* PERF (0026 rui.c "prf", 2026-12-22): the host adds the performances' depths to what is reported here, so a kit change takes its values
   and its depths at once: 2D 01 1B <kit> <the number of its depths> <flags: 1 the end, 2 the macros muted> before the first report of the new kit and
   after the last. st.kx: a kit change seen here, the port's return, or asked for by 0026 (prf_kx.want: a kit load, an on, a hello). The end waits until
   no track is marked and, over a kit load, until 0026 let go (prf_kx.hold). Both count as one of the block's messages. */
struct prf_kx { uint32_t want, hold, ended, n, ports; }; /* (0026's rui.c) */
extern volatile struct prf_kx prf_kx;
extern volatile uint32_t prf[];                          /* prf[0]: a host asked */
extern volatile uint8_t prf_num[128];
#define KIT_MUTE (*(const volatile uint32_t *)0x8000ed74u)
extern const volatile uint32_t audio_block_count;
static void kx_msg(int32_t k, uint32_t end) {
  uint8_t m[12];
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 1; m[6] = 0x1b; m[7] = (uint8_t)(k & 0x7f);
  m[8] = prf_num[k & 0x7f]; m[9] = (uint8_t)(end | (KIT_MUTE ? 2u : 0u)); m[10] = 0xf7;
  USB_MIDI_SEND(11, m);
}

void sfx_block(void) {
  uint8_t m[20];
  int k, t, i, n, d, sent = 0, maxb, sweep = 0, look = 0;
  uint32_t g, scan, bit, spd, left;
  uint8_t *s;
  int32_t kit = ACTIVE_KIT;
  st.runs++;
  if (sfu_lt.clr) {                           /* (review M2) STOP or a project load (0029): no taken lock stays */
    sfu_lt.clr = 0;
    for (t = 0; t < FX; t++) st.lks[t][0] = st.lks[t][1] = 0;
    G_SFX |= 0xfffu;                          /* (what is reported changed: the drum tracks compared) */
  }
  if (sfx_cp) {                               /* the trigs played since the last block: the playing trig's SFX locks */
    uint32_t c = sfx_cp;
    sfx_cp = 0;
    for (t = 0; t < FX; t++)
      if (c >> t & 1) sfx_take(t);
  }
  if (G_DIV <= 0) {                           /* the stub's count ran out (or the first block after boot) */
    G_DIV = SWEEP;
    look = 1;                                 /* (core's locks looked at with the sweep off too: tests turn it off) */
    if (!st.nosweep) { sweep = 1; st.sweeps++; }
  }
  if (kit != st.kit) {
    st.kit = kit;
    G_KIT = (uint8_t)kit;
    st.km = 0x1fff;                           /* every track reads the new kit until its trig */
    G_SFX |= 0x1fff;
    st.kch = 0x1fff;                          /* (the kit is there already: the short hold, not the drain's) */
    st.kx = 1;
  }
  spd = sp_watch();                           /* (#71) the scene's tracks: looked at now, once. No mark and no hold: the
                                                 values are read here, no store follows */
  if (PORT_STATE != 1 || rui_quiet) {         /* nobody to tell: the port is down, or 0026 is quiet (0.5.3: no Sidecar host has
                                                 spoken on this link). Nothing compared, nothing sent, the marks dropped:
                                                 the stub is back on its fast path. When the port comes up, or the host
                                                 speaks, every track is sent (st.port, and 0026's resend at its hello) */
    st.port = 0;
    st.hotm = 0;
    G_SFX = 0;
    return;
  }
  if (!st.port) { st.port = 1; st.kx = 1; prf_kx.ports++; G_SFX |= 0x1fff1fffu; }
  if (st.kxw != prf_kx.want) { st.kxw = prf_kx.want; st.kx = 1; }
  if (look) G_SFX |= lock_look();
  g = G_SFX;
  scan = sweep ? 0x1fff : ((g | g >> 16) & 0x1fff) | st.hotm | spd;
  left = spd;
  __asm__("moveq #P_MAXB,%0" : "=d"(maxb));   /* build param, range-checked in stub */
  if (st.kx) {
    if (!prf[0]) st.kx = 0;
    else if (st.kx == 1) {                    /* the begin, before any report (its tracks stay marked; the watch's too) */
      if (!can_send()) {
        G_SFX |= spd | G_HOLD;
        return;
      }
      kx_msg(kit, 0);
      st.kx = 2;
      sent = 1;
    }
  }
  t = next_t;
  for (k = 0; k <= FX; k++, t = (t == FX ? 0 : t + 1)) {
    bit = 1u << t;
    if (!(scan & bit))
      continue;
    left &= ~bit;                             /* (#71) examined: what is left of the watch's tracks at a break is marked */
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
    if (!((g | g >> 16 | st.hotm | spd) & bit)) {   /* only the sweep saw it: a writer without a mark */
      st.missed++;
      if (G_MISS != 255) G_MISS++;
    }
    G_SFX |= bit;                             /* (it stays marked should the send below be refused) */
    st.kch &= (uint16_t)~bit;                 /* (a change: the kit-change mark has served, sent now or next block) */
    if (sent >= maxb || !can_send()) {
      G_SFX |= left;                          /* (#71, review M1) the watch's tracks not examined yet: marked too, so they
                                                 go out in the next blocks (a scene change on more tracks than maxb, or a
                                                 busy sender), not on the sweep alone */
      break;                                  /* marked: retried next block */
    }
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
  if (st.kx && !prf_kx.hold && !st.kch && !(G_SFX & 0x1fff1fffu) && sent < maxb && can_send()) {
    kx_msg(kit, 1);
    st.kx = 0;
    prf_kx.ended = audio_block_count;
    prf_kx.n++;
  }
  if (st.hotm || st.kx) G_SFX |= G_HOLD; else G_SFX &= ~G_HOLD;
}

/* The owner of a shared voice (2026-12-22; design.md "The owner of a shared voice"). RS/CP, MT/HT, CH/OH and CY/CB each
   share a voice, and the voice's owner is the track that trigged last: stock's voice_owner_track, the voices 4..7 in one
   long (CH/OH, MT/HT, CY/CB, RS/CP), the owner's low bit which of the pair. While a host asked for it (0026: 5A 01 0F)
   a change goes out as 2D 01 1A <owners> <block hi7> <block lo7>, the block (audio_block_count, 14 bits) the change's own.
   The stub compares the long with vo.raw each block (one load and a compare) and does the waiting; this runs for the send:
   two blocks after the change at the earliest and never in a block a voice starts its sample in (voice_start_mask), as those are the longest already;
   until the fifth block also not in the block after a start, nor with a 0x20 waiting for its send. A second change while
   one waits keeps the first one's block (early is better than late: the host's design). A sender that stays busy for 8 blocks:
   left to 0026's UI tick (vo.owe). Without a host, or not asked: the change is taken and nothing sent. */
#define VO_LATE  5
#define VO_GIVE  8
extern const volatile uint32_t voice_owner_track[2], voice_start_mask, audio_block_count;
/* raw: the owners last told (or taken); at: the block of the change that waits; seen: the last block a change waited in (not
   the block before this one: none waits, so a new change; an owner that came back within the wait ends it so too); told: the last
   change told's; on, owe: 0026's. (0026 declares the same; raw, at and seen are used in sfx_hook) */
struct vo_st { uint32_t raw, at, seen, told, on, owe, sent, refused, gave; };
volatile struct vo_st vo __attribute__((aligned(16))) = {0, 0, 0, 0, 0, 0, 0, 0, 0};
_Static_assert(__builtin_offsetof(struct vo_st, raw) == 0 && __builtin_offsetof(struct vo_st, at) == 4 &&
               __builtin_offsetof(struct vo_st, seen) == 8, "vo (sfx_hook)");
void vo_send(void) {
  uint32_t r = voice_owner_track[1], b = audio_block_count - vo.at;
  uint8_t m[12];
  if (!vo.on) goto taken;
  if (PORT_STATE != 1 || rui_quiet) { vo.owe = 1; goto taken; }   /* (a drop shorter than a UI tick: only this saw it) */
  if (b < VO_LATE && ((&voice_start_mask)[-1] | (G_SFX & 0x1fff1fffu))) return;
  if (!can_send()) {
    vo.refused++;
    if (b < VO_GIVE) return;
    vo.owe = 1;
    vo.gave++;
    goto taken;
  }
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 1; m[6] = 0x1a;
  m[7] = (uint8_t)((r & 1) | (r >> 15 & 2) | (r >> 22 & 4) | (r >> 5 & 8));
  m[8] = (uint8_t)(vo.at >> 7 & 0x7f); m[9] = (uint8_t)(vo.at & 0x7f); m[10] = 0xf7;
  USB_MIDI_SEND(11, m);
  vo.sent++;
taken:
  vo.raw = r;
  vo.told = vo.at;
  vo.seen -= 0x1000;                          /* none waits: the next change takes its own block */
}

/* The detour at 0x401213a0 (addql #4,%sp; clrl %d1; lea 0x8000e508,%a1). The gate first, on one data line
   (hook_gate) and the active kit's: the sweep's count, the kit against the one last seen, the marks; nothing to do:
   the displaced instructions and back at 0x401213aa. Else sfx_block with d0/d1/a0/a1 kept, then the same. sfx_block
   is a C function (d2-d7/a2-a6 callee-saved); it uses no EMAC.
   The four markers (registry: 0x4011da62, 0x40120968, 0x4011f3fa, 0x4012046e; each 6 B of whole instructions with
   nothing pc-relative, re-emitted): one or.l into the gate, atomic against the interrupt that clears.
   - sfx_copy_det, the entry of the trig array's only block copy (src, track): d0 / d1 are free at a C entry;
   - sfx_lock_det, the trig loop's p-lock overlay, per lock record: d6 = the record's track after the first
     instruction; d7 is free (the next instruction loads it);
   - sfx_knob_det, the entry of the knob word writer (value, track, index);
   - sfx_play_det, the trig loop's `lea 0x800067a4,%a3` where it empties the queue slot it plays (d2 = the track; d1
     is loaded next): also into sfx_cp. */
__asm__(
"	.if	(P_MAXB < 1) + (P_MAXB > 8)\n"
"	.error	\"0025 maxb: 1..8\"\n"
"	.endif\n"
"	.align	2\n"
"	.globl	sfx_hook, sfx_copy_det, sfx_lock_det, sfx_knob_det, sfx_play_det\n"
"	.balign	16\n"
"sfx_hook:\n"
"	move.l	%d0,-(%sp)\n"
"	move.l	voice_owner_track+4,%d0\n"        /* the shared voices' owners against what the host was told (vo_send): */
"	cmp.l	vo,%d0\n"                          /* first, so in the sweep's blocks too */
"	bne.w	6f\n"
"5:	subq.l	#1,hook_gate+12\n"
"	ble.w	1f\n"
"	move.l	0x800067b8,%d0\n"
"	cmp.b	hook_gate+5,%d0\n"
"	bne.w	1f\n"
"	tst.l	hook_gate+8\n"
"	bne.w	1f\n"
"	move.l	sp_wt,%d0\n"                        /* (#71) the watch: no scene entry of ours: on */
"	beq.w	9f\n"
"	move.l	%a0,-(%sp)\n"
"	movea.l	%d0,%a0\n"                          /* the active scene against the last look */
"	move.b	(%a0),%d0\n"
"	cmp.b	sp_wt+4,%d0\n"
"	bne.w	8f\n"
"	movea.l	(%sp)+,%a0\n"
"9:	move.l	(%sp)+,%d0\n"
"	addq.l	#4,%sp\n"
"	clr.l	%d1\n"
"	lea	0x8000e508,%a1\n"
"	jmp	0x401213aa\n"
"8:	movea.l	(%sp)+,%a0\n"                     /* (#71) a change: sfx_block */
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
/* a change waits here (d1 is free: the displaced instructions clear it): this path did not run in the block before: this
   block's; else the blocks since it */
"6:	move.l	audio_block_count,%d1\n"
"	move.l	%d1,%d0\n"
"	sub.l	vo+8,%d0\n"
"	move.l	%d1,vo+8\n"
"	subq.l	#1,%d0\n"
"	beq.s	7f\n"
"	move.l	%d1,vo+4\n"
"	bra.w	5b\n"
"7:	sub.l	vo+4,%d1\n"
"	subq.l	#2,%d1\n"
"	blt.w	5b\n"
"	tst.l	voice_start_mask\n"               /* a voice starts in this block */
"	bne.w	5b\n"
"	move.l	%a0,-(%sp)\n"                      /* (a1 is free too: loaded by the displaced instructions) */
"	jsr	vo_send\n"
"	movea.l	(%sp)+,%a0\n"
"	bra.w	5b\n"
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
"	jmp	0x4011f400\n"
"sfx_play_det:\n"                            /* (2026-12-13) d2 = the track; d1 is free (reloaded next) */
"	moveq	#1,%d1\n"
"	lsl.l	%d2,%d1\n"
"	and.l	#0x1fff,%d1\n"
"	or.l	%d1,hook_gate+8\n"
"	or.l	%d1,sfx_cp\n"
"	lea	0x800067a4,%a3\n"                     /* displaced, verbatim */
"	jmp	0x40120474\n");

/* ---------------------------------------------------------------------------
 * FX words 38..41's storage: kit storage 0x816..0x81D (core-ar2 kit fields, declared by 0029) and, since 0.22, their
 * p-locks as core-ar2's rows (the fields' lock codes, track 12). 0.5.x's lock types 42..49 and their three hooks here
 * (lock load 0x40009040, full rebuild 0x400092aa, incremental save 0x40009454) are gone: no stock lock of words 38..41
 * is made any more (0029's records for them are off stock's container indexes), and core owns codes 42..127 in rows.
 * ------------------------------------------------------------------------- */
