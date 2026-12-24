/*
 * 0026-remote-ui: the Rytm as a dumb terminal for pages the Sidecar draws (milestone M1).
 * rytm-teensy docs/superpowers/specs/2026-10-16-remote-ui-research.md; design.md here.
 *
 * Code in elekloader's DDR area (area = "elek"), on core-ar2's events only - no patch site of its own:
 *   ev_tick (UI task, 20 Hz): enter/leave, the 1 s timeout, reports out (coalesced encoder turns), and a
 *           redraw request when the Sidecar committed a new frame;
 *   ev_draw (after the stock drawAll, before the panel diff): in remote mode the 1 KB shadow over the canvas,
 *           so the stock double-buffer diff sends only the tiles that changed;
 *   ev_key / ev_enc: in remote mode the keys and encoders the Sidecar's catch mask (37) names go to it (31 / 32), the
 *           rest to stock as on the stock screen; PLAY, STOP and RECORD always to stock, TRK + YES always 0026's; a
 *           key's owner is taken at its press, so its release goes to the same side (also across a new mask and leaving).
 *           Before any 37 (and for a host that never sends one): every key and encoder caught but the transport.
 * 1023, the connect splash: when the USB port comes up 0026 says hello (35, with its uptime); a host that wants to
 *           greet sends a frame and 36 <ticks>, and the screen shows it for that long while every key and knob stays
 *           stock's (none goes to the host); a navigation key or another non-playing key or a turn ends it early,
 *           transport and pads play under it. Never while the page is open.
 * Host -> Rytm through 0022's SysEx router (rui=1): 0x30..0x3F -> the 8 B mailbox 'RUIP' at 0x401b9e5c.
 *
 * Messages (F0 7D 52 54 <cmd> <ver 1> ... F7; rytm-teensy sim/protocol.py):
 *   host -> Rytm  38 1 <seq> <col0 0..15> <page0 0..7> <ncols 1..16> <npages 1..8> <packed>   a rectangle of
 *                      framebuffer bytes (column-major, byte = page + 8 x column) into staging
 *                 39 1 <seq>          commit: staging -> shadow (if seq is the last 38's)
 *                 3A 1 <page> <on>    open (on 1) / close (0) remote mode
 *                 3C 1                keepalive (every valid 3x counts)
 *                 28 1 <track> <root> <CHD> <INV> <SPR> <VOI>   1030: the chord write-back (below, "1030"; 0022's
 *                      router passes 28 here); answered 28 2 <track> <step | 7F> <status>
 *                 37 1 <e0> <e1> <e2> <k0 .. k36>   1022: the catch mask; encoder i caught: bit i % 7 of e(i / 7)
 *                      (0..15), key code c caught: bit c % 7 of k(c / 7) (0..255; keys past the last byte sent: passed)
 *                 36 1 <ticks 0..127>   1023: show the last committed frame as a splash for ticks x 50 ms (0: end it)
 *                 34 1 <mode> [<c1> .. <c16>]   1026: the trig keys' LEDs while the page is open: mode 0 stock's,
 *                      1 the host's, c the palette colour 0..111 of T1..T16 (below, "1026")
 *   Rytm -> host  30 1 <page> <on> <reason 0 user, 1 host, 2 timeout, 3 local escape>   1026: page, the page to show
 *                      on an open: 0 the host's default (SIDECAR), 1 LFO (TRK + LFO; again while open: go there),
 *                      1036: 0x10 + track the SEQ page of that track (1037: TRK + TRIG; again: leave),
 *                      1041: 2 INSERT (TRK + FX; again while open: go there), 1047: 3 INSERT on its OUT view (UP + AMP;
 *                      an older host takes an unknown page as 0)
 *                 31 1 <code >> 7> <code & 0x7f> <down>   (the firmware's key code, e.g. TRK 0x86 = 1 6)
 *                 32 1 <encoder> <delta + 64> <func>   (0.5.0: knob H as 32 7 while the host's browser is open, ls_enc)
 *                 35 1 <uptime >> 7> <uptime & 0x7f> <caps>   1023: hello, 0.5 s after the USB port came up (again
 *                      1 s and 2 s later while no valid host message came; 0.4.4: at a boot not before the UI loop's
 *                      3rd second, HELLO_UP, unless a page opens): uptime in ticks since 0026 started
 *                      (saturated at 16383), caps bit 0: 36 understood, bit 1 (1049): 16 send FX label tables kept
 *                      (0029's 24s; before, 8: a host sends the labels of 8 TYPEs at most to an older build), bit 2
 *                      (1052): the project slot reports 4B (below, "1052"), bit 3 (7ae): 45, bit 4 (0.5.0): the host
 *                      command 5A and the reports 2D 01 0E / 0F / 10 (below, "0.5.0"), bit 5 (0.5.0): a list / browser
 *                      key pressed with FUNC held comes as 31 .. 2 (below, "ls_key")
 *                 3B 1 <kit 0..127>   1026: the active kit, after the snapshot of each 35 and each open, and when it
 *                      changes
 *                 33 1 <t0> <n> {<machine> <vb>} x n   1025: the tracks' machines (a change: n 1; the snapshot: t0 0,
 *                      n 12, when the page opens and with each 35); vb 0021's voice byte or 0x7F (below, "1025")
 * packed: groups of up to 7 bytes, each a byte of their MSBs (bit i = byte i's bit 7) then the 7 low parts.
 *
 * Tasks: rui_sysex runs in the MIDI task and is the only writer of staging and the shadow (seqlock: odd while
 * copying); everything else runs in the UI task. Nothing here waits: reports go out only through a try-lock of
 * the USB MIDI mutex, with the sender's own wait conditions checked first; otherwise they wait for the next tick
 * (keys in a small queue, turns summed) and the UI goes on.
 */
#include <stdint.h>
#include <analog-rytm-mk2/pages.h>   /* core-ar2's SDK (build.sh: -I the pinned elekloader's sdk/include) */

typedef void (*send_fn)(int32_t len, const uint8_t *data);
typedef int32_t (*trylock_fn)(void *m);
typedef void (*unlock_fn)(void *m);
#define MIDI_MUTEX   ((void *)0x42f67a28u)          /* what MIDI_LOCK 0x40002914 / UNLOCK 0x40002924 pass   */
#define MUTEX_TRY    ((trylock_fn)0x4000119cu)      /* owner 0 -> current task, 1; else 0 (no wait)         */
#define MUTEX_GIVE   ((unlock_fn)0x400011eeu)       /* MIDI_UNLOCK's callee                                  */
#define MIDI_SEND    ((send_fn)0x400029e0u)
#define PORT_STATE   (*(volatile uint32_t *)0x413db254u)   /* 1: configured (the sender's first test)      */
#define TX_LEVEL     (*(volatile int32_t *)0x413db258u)    /* the sender spins while level + n > 4091      */
#define USB_POOL     (*(const volatile uint32_t *const volatile *)0x413db390u)  /* free requests, next +52 */
#define TIMER        (*(volatile uint32_t *)0xfc07000cu)   /* DTCN0, the OS's free-running bus-clock count  */
#define MBOX         ((volatile uint32_t *)0x401b9e5cu)    /* 'RUIP', rui_sysex                             */
/* The Rytm's own text drawing, called at runtime (nothing of it copied): text_draw 0x400714e0 (bitmap, font, x, y,
   align 0 left / 1 centre / 2 right, box 0 none / 1 inverted, width string, fmt, ...) [code + measured, design.md
   section 9], as 0029's enum knobs and stock's PRE / POST draw call it; the font from text_font(ctx) 0x40071b7c, ctx
   one of the 17 font objects at 0x417e381c + 8 i (vtable, font data; set up at boot by 0x4018947a) [code]; a bitmap
   over our own 1 KB by bitmap_ctor 0x4006f9c2 (bitmap, w, h, pixels, mask) [code], the stock canvas's geometry. */
typedef void (*tdraw_fn)(void *bmp, void *font, int32_t x, int32_t y, int32_t align, int32_t box, const char *w,
                         const char *fmt, ...);
typedef void *(*font_fn)(void *ctx);
typedef void (*bmctor_fn)(void *bmp, int32_t w, int32_t h, void *pixels, void *mask);
#define TEXT_DRAW    ((tdraw_fn)0x400714e0u)
#define TEXT_FONT    ((font_fn)0x40071b7cu)
#define BITMAP_CTOR  ((bmctor_fn)0x4006f9c2u)
#define FONT_CTX(i)  ((void *)(0x417e381cu + 8u * (uint32_t)(i)))
#define NFONT  17
#define NTXT   64                                   /* text slots (3D) */
#define TXTLEN 32
#define NBIND  16                                   /* encoders with a local echo (3F) */
#define ECHO_TICKS 8                                /* a local echo holds 400 ms after its last turn */

#define K_TRK  0x86
#define K_FUNC 0x80
#define K_REC  0x50       /* RECORD 0x50, PLAY 0x51, STOP 0x52 [measured, rytm-emu panel.rs RYTM_KEYS] */
#define K_STOP 0x52
#define K_PAGE 0x84       /* 1032: PAGE [measured: panel.rs RYTM_KEYS] */
#define K_FILL 0xb2       /* 1033: FILL [measured: panel.rs RYTM_KEYS] */
#define K_LFO  0x35       /* 1026: LFO [measured: panel.rs RYTM_KEYS; stock 1.73's TRK + LFO = LFO alone, rytm-emu] */
#define PG_LFO 1          /* 30's page: the Sidecar's LFO page */
#define PG_INSOUT 3       /* 1047: 30's page 3: the INSERT page opened on its OUT view (UP + AMP; an older host: its SIDECAR page) */
#define PG_INS 2          /* 1041: 30's page 2: the Sidecar's INSERT page (TRK + FX; rytm-teensy core/ui/remote.cpp kPageIns) */
#define PG_SEQ 0x10       /* 1036: 30's page 0x10 + track (16..27): the Sidecar's SEQ page of that track (1037: TRK + TRIG) */
#define PG_ARP 4          /* 7ae: 30's page 4: the ARP page of the selected track (UP + FLTR; an older host: its SIDECAR page) */
#define PG_POLY 0x20      /* 1048: 30's page 0x20 + track (32..43): the POLY CONFIG page of that track (the track menu's
                             item; an older host reads it as 0, its SIDECAR page) */
#define K_PLAYMODE 0xb5   /* 1037b: PLAY MODE (the pads' play mode; FUNC + it = the KIT menu) [panel.rs RYTM_KEYS] */
#define K_BANK0 0xc0      /* BANK_A .. BANK_H 0xc0..0xc7 [panel.rs RYTM_KEYS] */
#define K_TRIG 0x30       /* 1037: TRIG [panel.rs RYTM_KEYS; stock 1.73's TRK + TRIG = TRIG alone, rytm-emu] */
#define K_AMP  0x34       /* 1047: AMP [panel.rs RYTM_KEYS] */
#define K_FLTR 0x33       /* 7ae: FLTR [panel.rs RYTM_KEYS] */
#define K_SRC  0x31       /* 1046: SRC, SMPL [panel.rs RYTM_KEYS] */
#define K_SMPL 0x32
#define K_NO   0x45
#define K_SCNE 0x13       /* 1052d: NO + SCNE / CHRO / PLAYMODE reload the pattern / track / kit (YES + them save) [measured,
                             rytm-emu rui1052: 0x400af5e0 / 0x400af64a / 0x400af0d2 once each; panel.rs RYTM_KEYS] */
#define K_CHRO 0x12
#define K_PG0  0x30       /* 1036: the page keys TRIG SRC SMPL FLTR AMP LFO 0x30..0x35 and FX 0x10 [panel.rs RYTM_KEYS] */
#define K_FX   0x10
#define K_PUSH0 0x70      /* 1036: the encoders' pushes PUSH_A .. PUSH_H 0x70..0x77 */
#define K_PUSH7 0x77
#define K_DOWN 0x43       /* 1052d: DOWN [panel.rs RYTM_KEYS] */
#define K_UP   0x42       /* 1036b: UP held + T1..T5: the Pi display's page (49 1) - no stock combo [measured] */
#define K_LEFT  0x40      /* fk (0.5.0): UP + LEFT / RIGHT, the host's GENERATOR / FILL [panel.rs RYTM_KEYS] */
#define K_RIGHT 0x41
#define LED_MUTEX ((void *)0x41920560u)   /* led_set 0x40095d2c / led_colour 0x40095f54 lock it around their sends */
#define LED_NCOL  112     /* 34's colours: palette 0..111 (the OS animates 0x74..0x78 [measured]); 112.. refused */
#ifndef ENC_IDX_OFF
#define ENC_IDX_OFF 12    /* [measured] --turn 2:-3: +12 = 2, +16 = -3, +8 a time stamp, +20 FUNC */
#define ENC_DELTA_OFF 16
#endif
#ifndef K_YES
#define K_YES  0x44       /* [measured] YES 0x44, NO 0x45 (key event +12) */
#endif
#define NENC   16
#define NKQ    16
#define TIMEOUT_TICKS 20                            /* 1 s of the 20 Hz tick without a host message */
#define HELLO_TICKS 10                              /* 35 this long after the port came up (the host reads by then) */
#define HELLO_UP    60                              /* 0.4.4: and not before the UI loop has run 3 s (the host's splash rule) */
#define QUIET_TICKS 200                             /* 0.5.3 quiet: no host message this long after the port came up (10 s,
                                                       past the hellos and their burst): the mods send nothing */
#define BEACON_TICKS 600                            /* 0.5.3 quiet: one hello every 30 s while quiet, so a host that missed the
                                                       window (any Pi version) answers it and wakes the link: 2 x 11 B a minute */
#define K_NAV0 0x40       /* LEFT RIGHT UP DOWN YES NO 0x40..0x45 */
#define K_NAV1 0x45
#define K_PAD0 0x90       /* the 12 pads 0x90..0x9b */
#define K_PAD1 0x9b

enum { R_USER, R_HOST, R_TIMEOUT, R_ESCAPE };
enum { S_TIME = 1, S_HOST, S_IDLE, S_KEY, S_ENC, S_OPEN };   /* why the splash ended */

/* ---- big-ram (design.md "big-ram"): the large buffers of the UI and MIDI tasks live in the bundle's DDR region (registry
   [[buffer]] claims of the pool sidecar_buffers, 0x47C00000-0x47F00000), not in elekloader's 128 KB area. build.py gives
   this mod RAM_<CLAIM> (the claim's address) and RAM_<CLAIM>_SIZE as assembler symbols; DDR() declares the buffer as an
   absolute symbol of its own name, so every access, and the emulator suites' peeks, keep the name. One DDR() line a
   buffer: to put a buffer back in .bss, replace its line by `static <decl>;` (and drop its ZERO() in ram_init).
   Nothing zeroes this RAM at boot (only the area's .bss is): ram_init, in the first UI tick, zeroes each buffer before
   rui_sysex is published, and st.init (in .bss) is the flag. What the audio interrupt reads (pmo) stays in .bss. */
/* (core-ar2 0.23: the buffers are plain .bss of the linked RAM again. The reserved DDR region lies inside that core's
   area, where a +Drive loader would run through it; the linker counts .bss in the RAM's end. The macro keeps each
   buffer's line and its name; ram_init still zeroes them, as before.) */
#define DDR(decl, name, claim) decl
DDR(uint8_t shadow[1024] __attribute__((aligned(4))), shadow, RUI_SHADOW);
DDR(uint8_t staging[1024] __attribute__((aligned(4))), staging, RUI_STAGING);
DDR(uint8_t comp[1024] __attribute__((aligned(4))), comp, RUI_COMP);          /* UI task: the shadow with the text drawn over it */
DDR(uint8_t comp_in[1024] __attribute__((aligned(4))), comp_in, RUI_COMP_IN);   /* UI task: the shadow's copy, checked before comp takes it */

/* A text slot (3D): glass x, top y, font 0..16, flags (bits 0-1 align, bit 2 inverted), len, the characters. */
struct txt { uint8_t x, y, font, flags, len, pad[3]; char s[TXTLEN + 4]; };   /* 44 B */
DDR(struct txt txt_st[NTXT] __attribute__((aligned(4))), txt_st, RUI_TXT_ST);   /* MIDI task: staging */
DDR(struct txt txt_sh[NTXT] __attribute__((aligned(4))), txt_sh, RUI_TXT_SH);   /* committed with the shadow (same seqlock) */
DDR(struct txt txt_tl[NTXT] __attribute__((aligned(4))), txt_tl, RUI_TXT_TL);   /* UI task: compose's copy of txt_sh */
/* An encoder's local echo (3F): the slot it writes, the value, range, flags (bit 0 FUNC x 8, bit 1 shown -64..63),
   the prefix. Written by the MIDI task under gen (odd while writing). */
struct bind { uint8_t slot, value, lo, hi, flags, plen; char pre[14]; };   /* 20 B */
static struct bind bind_in[NBIND] __attribute__((aligned(4)));
static volatile uint32_t bind_gen[NBIND] __attribute__((aligned(4)));

/* MIDI task -> UI task */
static volatile uint32_t sh_seq __attribute__((aligned(4)));      /* seqlock over shadow: odd while the MIDI task copies */
static volatile uint32_t commits __attribute__((aligned(4)));     /* frames committed */
static volatile uint32_t rx __attribute__((aligned(4)));        /* valid host messages */
static volatile uint32_t rx_bad __attribute__((aligned(4)));      /* malformed / out of range */
static volatile uint8_t host_open, host_close;   /* host_close 2: and out of GRID REC */
/* 0.5.3 quiet (design.md "quiet"): 1 while no Sidecar host has spoken on this link and QUIET_TICKS have passed since the
   port came up, and while the port is down: every sender of the mods (0021, 0025, 0026, 0029, 0030) then sends nothing
   and 0025's per-block loop stops. The UI task's tick is its only writer; the audio interrupt and the other mods read it.
   1: quiet on a link that is up; 2: the port down (stale for up to one tick after the port comes up: 0021's slot prints
   take only 1 as "no Sidecar", so a port-up's first scan retries as soon as with a host). */
volatile uint32_t rui_quiet __attribute__((aligned(4)));
uint32_t rui_qn[2] __attribute__((aligned(4)));   /* quiet periods begun, ended by a host (global: the tests read them by symbol) */
static volatile uint32_t host_rehello;   /* 0.5.2 re-hello: 3C with flags bit 0 counted (the MIDI task is the only writer; the UI task's tick compares it with st.rh_seen: a request is never lost) */
#define REHELLO_TICKS 20   /* at most one answer a second (50 ms ticks) */
static volatile uint32_t t_commit __attribute__((aligned(4)));    /* TIMER at the last commit */
static volatile uint32_t pc_seq __attribute__((aligned(4)));      /* 1030: odd while a 28 1 chord is copied, +2 each */
static volatile uint8_t pc_req[6];                                /* 1030: the chord request (pc_tick takes it) */
static volatile uint32_t ls_host_presets;   /* 0.4.0: the host's 4A 7F 1: it draws JUNO's / 6-OP FM's preset list; off with the port */
static volatile uint32_t ls_host_p13;       /* TBLB: the host's 4A 7D 1: it draws WAVETABLE's P13 list (the 4A frame's 6th byte 12); off with the port */
static uint32_t ls_smpl;                    /* TBLB: P13's list (ls below) is open: its track + 1, else 0; the view (29 1) is on over the SMPL page for as long (sv_tick) */
static volatile uint32_t lp_claim;          /* lp (0.6.0): the same 4A 7E's bit 1: the host draws SIDECAR LFO 1 / 2 (the LFO key's pages 2 and 3); off with the port */
static volatile uint32_t lp_claim_at;       /* the tick of the latest 4A 7E: the host says it again every 2 s, and a claim older than LP_CLAIM_TICKS has lapsed */
static volatile uint32_t fk_claim;          /* fk (0.5.0): the host's 4A 7E <flags>, bit 0: it takes UP + LEFT / RIGHT; off with the port */
static volatile uint32_t ls_in_v, ls_in_gen __attribute__((aligned(4)));   /* 1040: the host's 4A <track> <browse> (ls_tick) */
static uint8_t st_seq, st_valid;     /* MIDI task only: the 38s' seq since the last commit */
static uint32_t mt_sum, mt_max, mt_calls;   /* MIDI task: TIMER counts inside rui_sysex */
/* 1022: the catch mask (37), written by the MIDI task word by word (a key's decision reads one word); mask_set 0: none
   yet (the default: everything caught but the transport) - cleared again when the page leaves by the timeout. */
static volatile uint32_t mask_keys[8] __attribute__((aligned(4)));
static volatile uint32_t mask_enc __attribute__((aligned(4)));
static volatile uint32_t mask_set __attribute__((aligned(4)));
static volatile uint32_t masks __attribute__((aligned(4)));        /* 37s taken */
/* 1023: a 36 for the UI task: 0x100 | ticks (one word: the newest wins) */
static volatile uint32_t splash_req __attribute__((aligned(4)));

/* 1026: the host's 34 for the UI task (seqlock: led_gen odd while the MIDI task writes) */
static volatile uint32_t led_gen __attribute__((aligned(4)));
static volatile uint8_t led_req_mode, led_req[16];

/* UI task */
struct rui {
  uint32_t init, active, ticks, idle, rx_seen, shown, enter_commits;
  uint32_t blits, torn, tx_ok, tx_busy, tx_drop, enters, leaves;
  uint32_t t_blit, lat_commit_blit, t_enc, lat_enc_report;   /* TIMER stamps (bus clocks) */
  uint32_t last_key, last_enc[5];                            /* the last raw events (diagnostics) */
  int32_t acc[NENC];
  uint8_t func, pend_open, pend_reason, pend_on;
  uint8_t kq[NKQ][2];
  uint32_t kq_n;
  uint32_t stock_down[8], our_down[8], eat[8];   /* key code bitmaps: whose release goes where */
  uint32_t last_reason, t_tick;      /* t_tick: TIMER at the last tick (calibration) */
  uint32_t cb_sum, cb_n, cb_max, er_sum, er_n, er_max;   /* commit -> blit, first turn -> report (TIMER) */
  uint32_t ui_sum, ui_max, ui_calls;   /* TIMER counts inside the UI-task entries (ISRs included: upper bounds) */
  /* 1021: text and the local echo (after the fields rui_emu.py reads by offset) */
  uint32_t composed, need_comp, comps, texts_drawn, comp_sum, comp_max;   /* commits composed; TIMER inside compose */
  uint32_t echoes, t_echo, ee_sum, ee_n, ee_max;   /* turns echoed; turn -> the blit showing it (TIMER) */
  uint32_t enc_sent_now;                           /* turns reported at the event (not at the next tick) */
  uint32_t t_e2e, e2e_c, e2e_sum, e2e_n, e2e_max;  /* a turn -> the first blit of a frame committed after it */
  uint32_t echo_until[NBIND];                      /* tick until which the echo holds (0: none) */
  uint8_t echo_val[NBIND];
  uint32_t echo_gen[NBIND];                        /* bind_gen copied into echo_bind */
  struct bind echo_bind[NBIND] __attribute__((aligned(4)));
  uint32_t bm[8];                                  /* the bitmap over comp (28 B, bitmap_ctor) */
  /* 1022 (after every field the tests read by offset) */
  uint32_t both_down[8];                           /* a caught FUNC: stock's and the host's */
  uint32_t k_caught, k_passed, k_transport, e_caught, e_passed;   /* presses / turns by where they went */
  /* 1023: the connect splash (after every field the tests read by offset) */
  uint32_t port_ticks, hello_n, hello_rx, hellos;  /* ticks the port is up; 35s queued and sent; rx at the first */
  uint32_t splash_on, splash_left, splashes, splash_ignored, splash_why;
  uint8_t pend_hello;
  /* 1026 (after every field the tests read by offset) */
  uint8_t pend_page;
  uint32_t lfo_opens, lfo_hints;                   /* TRK + LFO: opened on the LFO page; sent again while open */
  uint32_t led_seen, led_want, led_paints, led_restores, led_busy;   /* the host's 34 (gen), applied, try-lock misses */
  uint8_t led_col[16];
  /* 1036 (after every field the tests read by offset) */
  uint32_t seq_view;                               /* the page shows (or was sent to) the SEQ page by TRK + TRIG */
  uint32_t tt_opens, tt_hints, tt_closes;          /* 1037 TRK + TRIG (1036 FUNC + LFO): opened, sent again, closed */
  uint32_t lock_keys;                              /* seq mode, page closed, a trig held: page keys / NO / YES / pushes */
  /* 1038 (after every field the tests read by offset): FUNC + PAGE with the page open - stock's SCALE menu shown, the
     page aside until it closes */
  uint32_t aside, aside_seen, aside_tick, asides;
  /* 1041 (after every field the tests read by offset) */
  uint32_t ins_opens, ins_hints;                   /* TRK + FX: opened on the INSERT page; sent again while open */
  uint32_t hdr_until, hdrs;                        /* the stock header's TRK LEVEL readout over the page: until, turns */
  /* 1042 (after every field the tests read by offset) */
  uint32_t ov_asides;                              /* the page stepped aside for a stock overlay (TEMPO, a menu, ...) */
  /* 0.5.2 re-hello (after every field the tests read by offset) */
  uint32_t rehellos, rh_t;                         /* re-hellos answered; the tick of the last answer (0: none yet) */
  uint32_t rh_seen, pm_hello;                      /* host_rehello as the tick last saw it; a port-up hello is to fade param modulation (a re-hello's is not) */
  /* 0.5.3 quiet (after every field the tests read by offset) */
  uint32_t q_rx, q_host;                           /* rx at the port's last drop; a host spoke on this link */
  uint32_t q_beacon, q_beacons;                    /* the tick of the last beacon hello (or the quiet's start); beacons sent */
};
static struct rui st __attribute__((aligned(4)));
/* 1037b: TRK + TRIG / TRK + LFO used this TRK hold (cleared at TRK's release); YES on the page they opened is the page's
   while TRK is still held (yes_page counts those), not TRK + YES's leave */
static struct { uint32_t used, yes_page, stock_trk, injects; } tk __attribute__((aligned(4)));
/* 1052d, the user's key rules (2026-10-27): NO + a reload key under a page, YES's timing. no_def: NO pressed on the
   page (caught, nothing else of the page's held) kept back until its release (the page's back then) or the next key;
   combos: NO + SCNE / CHRO / PLAYMODE handed to stock; no_late: NO sent at the next key; yes_host: YES the host's
   because FUNC or a page trig was down */
static struct { uint32_t no_def, combos, no_late, yes_host, unbooked, func_masks, updn_host; } nk __attribute__((aligned(4)));
/* 1046: UP the one Sidecar modifier (the user: TRK is stock's busiest key, UP held alone shows the map already). UP +
   TRIG / LFO / FX / YES as TRK's (kept as aliases), UP + SRC the source list, on a poly track with a trig held UP +
   RECORD / STOP / PLAY the steps' copy / paste / clear. up_used: an UP + key opened the page this hold (YES on it is
   the page's, as tk.used); up_d0: UP's press tick; seq: UP taken on a poly track with a trig held (never stock's);
   src_t / src_m: UP + SRC waiting for the view to open its list (the tick | 1, the machine) */
#define HELD(k) (BIT(st.stock_down, k) || BIT(st.our_down, k) || BIT(st.both_down, k))
#define UPH() (HELD(K_UP) || u46.seq)   /* UP held: stock's, the page's, or taken on a poly track */
#define UP_YES_TICKS 3          /* UP held >= 100..150 ms before YES: a menu's UP-then-YES rolled over stays stock's */
static struct {
  uint32_t up_used, up_d0, src_t, src_m;
  uint32_t combos, yes, src, src_lists, seq_ups, seq_ops, yes_early, amp;   /* diagnostics */
  uint8_t seq;
} u46 __attribute__((section(".bss"), aligned(4)));
/* 1048: POLY CONFIG, an item of stock's track menu (FUNC + CHRO; "1048" below). owed: track + 1 whose POLY CONFIG page
   the next tick opens (30 page PG_POLY + track); the rest diagnostics */
static struct {
  uint32_t owed, adds, picks, opens, hints, nohost, notrack;
  uint32_t c_hello;                    /* commits at the port's first hello: a host that drew since has more */
} pm __attribute__((section(".bss"), aligned(4)));
/* 1040: stock's key handler, the call the ev_key site makes (0x400a47cc: jsr 0x400a02ca with (brain, ev), the event
   built by 0x40071e10 [code, the stock image]); 0026 calls it once to give stock a caught TRK's press (TRK + pad) */
#define STOCK_KEY ((int32_t (*)(void *, void *))0x400a02cau)

/* 1032: the sequencer link (below, "1032"). sq.mask / sq.on: the UI task writes them (from the host's 2E), the
   sequencer interrupt and the UI task read them (one word each). */
#define SQ_NQ 32
struct sq_tick { uint32_t blk; uint8_t t, step, len, spd; };
static struct {
  volatile uint32_t on, mask, ticks;   /* reports on (a 2E since the last hello); the seq tracks; the ticked tracks */
  /* the sequencer interrupt (level 2) */
  struct sq_tick q[SQ_NQ];             /* step ticks not sent yet: q[qt % SQ_NQ] .. q[(qh - 1) % SQ_NQ] */
  volatile uint32_t qh, qt;
  uint8_t ev[4][16];                   /* 2D 01 / 03 from the interrupt, whole messages (ev_n of them) */
  uint8_t ev_len[4];
  uint32_t ev_n;
  uint32_t init, last_play, last_pat, sw_from;   /* sw_from: a switch seen, its 03 owed at the new pattern's step 0 (| 0x100) */
  uint32_t fires, queued, sent2c, sentev, drops, ev_drops, busy, ends, isr_max;   /* diagnostics */
  /* the UI task */
  uint32_t seen, owed, mode, mode_track, play, pat, next, live, grid, tempo, mutes, pos_tick, refused, resyncs;
  uint32_t s2d, keys, encs, own_was, pg_seen, pg_fresh;
  uint8_t pg_col[4];
  uint32_t down[8];                    /* keys pressed in seq mode (the host's): their releases go there too */
  /* 1042 (after every field the tests read by offset): each track's last call (its starting step, the pattern trig_fire
     scheduled from), the tracks with one; a pattern jump's re-schedule seen; ticks not pushed (re-schedules, no step) */
  uint8_t lprev[12], lpat[12];
  uint32_t lvalid, jumped, rescheds;
  uint32_t solos;                      /* 1049: the soloed tracks last sent (2D 0D) */
  uint32_t recoffs;                    /* tests: GRID RECs ended by a 3A 1 0 */
} sq __attribute__((section(".bss"), aligned(4)));
static volatile uint32_t sq_gen __attribute__((aligned(4)));   /* 2E (MIDI task; seqlock: odd while writing) */
static volatile uint8_t sq_req[7];
/* 1033: the analog pin (Mod B, rytm-teensy docs/POLYPHONY.md 5; below, "1033"). mask: the UI task (2E), silent: the
   MIDI task (46); the transport hook (the audio interrupt) reads both, one word each. */
static struct {
  volatile uint32_t mask, silent;      /* pinned tracks; of them, the ones the host says sound nothing (VCA closed) */
  uint32_t open, closing, was;         /* the transport hook's: voices opened, closing (unpinned), pinned last block */
  uint32_t decay, attack, hold;        /* the records' second words: stock's decay at DEC 40, attack and hold at ATK 0 */
  uint32_t calls, blocks, starts, closes, vel_fix, isr_max, silents;   /* diagnostics */
} pin __attribute__((section(".bss"), aligned(4)));
/* 1033: the edit reports (2D 0A), queued by the stock edit functions' wrappers (UI task), sent by sq_tick */
#define ED_NQ 24                       /* a BANK paste or clear reports each target (16) in one go: 8 lost the rest */
static struct {
  uint8_t q[ED_NQ][8];                 /* op pattern track ok src a0 a1 a2 */
  uint32_t qh, qt, drops, sent, calls, scale_keys, fill, fill_owed;
  uint32_t sc_seen, sc_len[13], sc_spd[13], sc_mode[13], sc_chg, sc_owed, sc_sent;   /* 2D 04 SCALE (13: the pattern) */
  uint32_t dk_pos, dk_pat, dk_sum[24], dk_init, dirty, dirty_tick, dirty_sent, dirty_pat;   /* 2D 0B DIRTY */
} ed __attribute__((section(".bss"), aligned(4)));
static volatile uint32_t pg_gen __attribute__((aligned(4)));   /* 2F (MIDI task; seqlock) */
static volatile uint8_t pg_req[4];
/* 1036: the SRC view's encoder pushes (31, not caught), the source lists' names (47), the host's parameter writes (48) */
#define NM_LISTS 3                     /* 0 GRANULAR SRC, 1 WAVETABLE TBL, 2 MULTISAMPLE INST */
#define NM_LEN 10                      /* 9 characters kept of the 13 sent (0021's JN_NAME: what a knob shows) */
#define WQ_N 8
struct ux_t {
  uint32_t push;                       /* pushes reported at their press (their release goes too) */
  uint32_t pushes, nm_msgs, nm_bad, w_rx, w_done, w_refused, w_drop, w_sent;   /* diagnostics */
  uint8_t nm_total[NM_LISTS], pad;
  char nm[NM_LISTS][128][NM_LEN];      /* the names, by the knob's value (0..127) */
  volatile uint32_t wq_h, wq_t;        /* 48s: the MIDI task writes q[h % WQ_N] then h++; the UI task takes up to h */
  uint8_t wq[WQ_N][4];                 /* track, param, value, fraction */
  uint8_t wr[WQ_N][3];                 /* the replies owed (48 1 <track> <param> <status>) */
  uint32_t wr_n;
  /* 1038 (appended: the fields above keep their offsets for sv_emu.py) */
  uint8_t nm_bank[NM_LISTS], pad3;     /* the bank (0..7, A..H) whose names nm[l] holds (47's bank byte; 0 an old 47) */
  uint8_t wq_flags[WQ_N];              /* 48's fifth byte (bit 0: from the bank list) */
  uint32_t w_locked, w_full;           /* 48s that locked the held steps; refused for a full lock budget */
};
DDR(struct ux_t ux __attribute__((aligned(4))), ux, RUI_UX);   /* MIDI task writes, UI task reads */
/* 1036b: the Pi display (49): UP + T1..T5 asks for its page; the selected track, its machine and name, its P1..P8 with
   their labels, for the display's voice view (polled at the UI tick, sent on a change and after each hello) */
static struct {
  uint32_t page_req, pages, hellos, sent2, sent3;
  uint8_t t, m, valid, owed3;
  uint8_t v[8];
  char lab[8][4];
} dp __attribute__((section(".bss"), aligned(4)));

/* 1044 (rytm-teensy UX review N3, R5): UP held alone on the stock screen asks the host for its combo map (49 1 4 1 at
   UP_MAP_TICKS, 49 1 4 0 at UP's release); TRK's LED blinks slowly while the page has the keys */
#define UP_MAP_TICKS 8          /* 400 ms */
#define TRK_LED   55            /* TRK's LED [rytm-emu panel.rs RYTM_LEDS: a mode key lights its own, measured on 1.73] */
#define TRK_ON    0x6f          /* the play position's white (stock's own bright colour on the keys) */
#define TRK_BLINK 10            /* ticks a half (1 Hz) */
static struct {
  uint32_t up_t0, map_on, map_off, trk_paints, trk_restores;
  uint8_t up_on, up_trig, up_map, map_req;      /* UP down (stock's, page closed), a trig with it, the map asked, 49 owed */
  uint8_t trk_on, trk_col;                      /* TRK's LED the host's now, its colour on the glass */
  uint8_t map_page;                             /* 1050: the map asked over the open page (49 1 5), not the stock screen */
  uint8_t pad50;
  uint32_t pmap_on, pmap_off;                   /* 1050: 49 1 5 1 / 0 sent */
} k44 __attribute__((section(".bss"), aligned(4)));
/* fk (0.5.0): UP + LEFT / RIGHT as page requests 15 / 16 (the host's GENERATOR / FILL), only while the host claims them
   (fk_claim): reqs[0] LEFT's, reqs[1] RIGHT's sent; stock: the presses left to stock while UP was held (no claim or a
   guard) - diagnostics */
static struct { uint32_t reqs[2], stock; } fk __attribute__((section(".bss"), aligned(4)));

#define BIT(m, k) ((m)[(k) >> 5] & (1u << ((k) & 31)))
#define SET(m, k) ((m)[(k) >> 5] |= (1u << ((k) & 31)))
#define CLR(m, k) ((m)[(k) >> 5] &= ~(1u << ((k) & 31)))

static void copy32(uint32_t *d, const volatile uint32_t *s, int32_t n) {
  while (n-- > 0) *d++ = *s++;
}

/* ---- out: never waits ------------------------------------------------------------------------------ */
static int32_t usb_free(int32_t n) {
  const volatile uint32_t *h = USB_POOL;
  while (n-- > 0) {
    if (!h) return 0;
    h = (const volatile uint32_t *)h[13];
  }
  return 1;
}

/* 1 sent; 0 not now (the port, the mutex, a stock SysEx under way, the ring or the request pool) - the caller keeps it
   for later. 1052d: a stock dump (a pattern / kit / sound dump) gives the mutex back between its parts while the
   sender's SysEx state (0x413db244, SQ_SYSEX below; isr_send tests it too) stays set: a message sent then lands inside
   the dump and cuts it (the sq fetch race, found by the REMOTE KEYS work), so the message waits for the next tick */
#define TX_SYSEX (*(const volatile uint32_t *)0x413db244u)
/* round 5 (M2) / round 6 (N1, N2): the wait is bounded by the sender's progress - the flag seen set at every look for
   TXSX_TICKS (a dump cut by a cable pull or a port reset could leave it set) and 0026 sends anyway, so its output
   never stops for good (txsx_over counts those). The flag is set and cleared per stock message [measured, --watch]; the
   audio interrupt's entry handler (rin_slow: every block while txsx_wait waits and RIN_TXSX blocks after its last look,
   see "Per-block gates") notes any moment it is clear (txsx_gap), which restarts the count: back-to-back stock messages (a C6 transfer) are waited out whole, only a flag that stays set runs it out.
   txsx_on: the count running (its own flag: t0 may be any tick, N1). txsx_test (tests, --poke): the flag held this many
   ticks from the next key queued, with no gap (the key queue's overflow and the bound can be driven in rytm-emu). */
#define TXSX_TICKS 40                 /* 2 s of the 20 Hz tick with the flag never seen clear */
static uint32_t txsx_t0, txsx_on, txsx_over;
static volatile uint32_t txsx_gap;    /* the audio interrupt's: the flag seen clear */
static volatile uint32_t txsx_test;
static uint32_t txsx_test_end, txsx_test_on;
/* Freeze probe (2026-10-29, the user's rel0-3-0 froze twice: the UI task stopped, audio and the sequencer went on). The
   audio interrupt's entry counts blocks (1500 a second); rui_tick (the UI task) notes the count and its own TCB. When
   the UI task has not ticked for 2 s, the probe reads where it is: blocked (another task runs) - its saved stack
   pointer (TCB + 72: the context switch saves d0-sp at TCB + 12 [code, 0x4000041e]) and from that stack the PC it
   will resume at and the next 8 long words (its callers' return addresses among them); or running (it is the current
   task: a loop in it) - and sends them to the host from the interrupt, every 5 s while it stays so:
   4E 01 <running 0/1> <stalled s> {<word: 5 x 7 bits>} x 9 (rytm-teensy host_link logs it). A running task's words: the
   interrupted PC and its return addresses (fp_where). fp.test (tests, --poke):
   1 the UI task spins in rui_tick, 2 it sleeps there in a loop (blocked). */
/* Per-block gates (design.md "Per-block gates"). 0021's hook_gate is one cache line (16 bytes on a 16-byte boundary,
   zero at boot); bytes 0..3 are this mod's, one per hook that runs every audio block (0: G_LF2, LFO 2 at the LFO call
   with pm's G_PMO; 4: G_PAN). A
   byte not 0: the hook has work this block; 0: its stub runs the stock code alone (one test, no call). Who sets one
   writes its state first and the byte after; the audio interrupt, the only one that clears, writes the byte 0 first
   and looks at the state after, setting it again when something is there: a wake is never lost. */
extern volatile uint8_t hook_gate[16];
/* 0025's dirty gate (its design.md): hook_gate + 8, bit t = look at track t, bit 16 + t = send it whatever was sent
   before. The host asked for everything again (a hello, a re-hello): one or.l, atomic against the interrupt. */
#define SFX_RESEND() __asm__ volatile("or.l %0,hook_gate+8" : : "d"(0x1fff1fffu) : "memory")
#define G_PMO hook_gate[1]           /* pmo_lfo_det: pmo_pre / pmo_post (pm) */
#define G_LF2 hook_gate[0]           /* pmo_lfo_det: lf2_isr, LFO 2 before LFO 1 (lf2, at the end; its fast path tests
                                        this byte and G_PMO in one tst.w) */
#define G_RIN hook_gate[2]           /* rui_render_in: rin_slow (the QUICK PERF report, the stock SysEx flag's gaps) */
#define G_PAN hook_gate[4]           /* a panel message came (the panel receiver's exit, rin_panel_det, writes it before
                                        G_RIN): rin_slow takes it after clearing G_RIN and lingers. Its own byte: a
                                        task's wake (rin_wake) writes G_RIN only and cannot wipe it */
#define G_PIN hook_gate[3]           /* pin_det: pin_frame (the analog pin): a track pinned, a voice pinned last block
                                        or closing */
#define SQ_BLK (*(const volatile uint32_t *)0x419ca2acu)   /* the OS's audio block counter: +1 a block in the audio
                                        interrupt, after every hook of this mod in that block (so one value a block) */
#define FP_TCB (*(volatile uint32_t *)0x42f67924u)   /* the running task's TCB [code, 0x40000418 / 0x4000044a] */
#define FP_SLEEP ((void (*)(uint32_t))0x40098c18u)  /* task sleep (0021's US_SLEEP) */
/* Per-block gates: the probe no longer counts blocks itself. rui_render_in's stub lets the handler in every 256th audio
   block (the OS counter's low byte 0: a look, 0.17 s) and fp.looks counts the looks since the UI task last ticked:
   over FP_LOOKS of them (2.05 s; the report 2.05..2.22 s after the last tick) is "stuck", FP_AGAIN looks between two
   reports (4.95 s). (looks, sent_look: the fields that were blocks, sent_blk; spare: the looks fp_where waited; fp.test stays at + 20.) */
#define FP_LOOKS 12u
#define FP_AGAIN 29u
static struct { volatile uint32_t looks, spare, ui_tcb, sent_look, probes, test; } fp __attribute__((aligned(4)));
/* rui_render_in's own state (the audio interrupt's, but txsx: the UI task writes it, the interrupt counts it down) */
#define RIN_LINGER 450u              /* blocks (300 ms) the handler keeps running after a panel message: what the key
                                        or knob leads to in the UI task (the QUICK PERF mute) is seen per block. A UI
                                        tick on a loaded unit is 66..84 ms apart and a key's effect can take two */
#define RIN_TXSX   450u              /* blocks it watches the stock SysEx flag after txsx_wait last found it set (the
                                        same margin: txsx_wait looks once a UI tick) */
static struct { uint32_t linger, runs, looks; volatile uint32_t txsx; } rin __attribute__((aligned(4)));
static void rin_wake(void) { G_RIN = 1; }   /* (a task's: after the state it wants looked at; one store) */
static void fp_check(void);
/* 0.5.0 (design.md "0.5.0"): the QUICK PERF knob (2D 01 0E, from the audio interrupt), the Rytm's scene (0F, the UI
   task), the host command (5A, the MIDI task; its 10 answers sent by the UI task). owe_n: the UI task's count of
   reports owed (each hello), owes the interrupt's copy of it sent; live: a hello has gone out on this port and the
   UI tick has read the mask since. hello: this connection's hello has gone out (cleared when the port drops, Phase 7
   review L4: no 0E / 0F / 10 before the new hello). A refusal the full ack ring would drop is kept as ref_op / ref_n
   and sent apart (L1: the host falls back to CCs on a refusal; a dropped "done" tells it nothing). */
#define QP_NACK 4
static struct {
  volatile uint32_t mask, live, owe_n;   /* UI task: the macros on the knob (12 bits), the host there, reports owed */
  uint32_t init, pos0, stamp0, moved, last, blk, owes, sent;   /* audio interrupt */
  uint32_t scn, scn_owe, scns;           /* UI task: the scene last reported (1..12, 0 none), one owed, sent */
  volatile uint32_t ack_h;               /* MIDI task: ack[h % QP_NACK] then h++; the UI task sends up to h */
  uint32_t ack_t;
  uint8_t ack[QP_NACK][2];               /* op, status */
  uint32_t cmds, refused, ack_drop;      /* diagnostics */
  uint32_t gmin;                         /* the fewest blocks between two QPERF reports (0: under two sent) */
  volatile uint32_t ref_op, ref_n;       /* MIDI task: a refusal the ring had no room for (its op), counted */
  uint32_t ref_t, hello;                 /* UI task: the refusals sent of those; this connection's hello gone out */
} qp __attribute__((aligned(4)));
/* ms (scene morph; design.md "ms"): the MORPH scene edit on the Rytm's own pages, momentary (decided
   2026-11-14): hold PAGE + T15 (scene A) or PAGE + T16 (scene B) and turn: the turn is reported to the host (2D 01 12),
   never written to the kit (the param_apply_delta detour, ms_pad); T1..T12 while the side is held pick that side's
   scene (2D 01 13); a DATA ENTRY knob pressed under the side removes that parameter's lock (2D 01 14 <side> <t> <w>:
   the page's key handler, ms_knob). Armed by the host (5A 01 0B 1; a hello clears it). On a stock page PAGE's press is kept back until
   it is let go alone (stock gets press and release then), another key comes (PAGE first) or MS_PAGE_TICKS pass (its
   popup); PAGE + T15 / T16 never reach stock (a PAGE given late is let go for stock at once: its popup gone). The
   host's own pages: T15 / T16 go to the host while it holds PAGE, T1..T12 while that side is held, whatever its mask
   says yet (review M2: the mask that claims them came one round trip late). T15 blue / T16 yellow while PAGE is held
   on a stock page. The readout (5A 01 08 <n> <ASCII>, or 0026's own NOT LOCKABLE) is drawn over stock's header for
   MS_HDR_TICKS. */
#define MS_PAGE_TICKS 6                  /* 300 ms: PAGE held alone, then its press is stock's (the popup) */
#define MS_HDR_TICKS  20                 /* 1 s: a readout */
#define MS_REC   0x401bf918u             /* the ROM parameter records, stride 0x34: +4 the sound word [P0 padword] */
#define MS_NREC  469                     /* records in the table (the first whose label pointer is not code: 469) */
#define MS_T15   0x0e
#define MS_T16   0x0f
#define MS_BLUE   47                     /* T15's colour, T16's [P0 leds] */
#define MS_YELLOW 60
#define MS_NQ 8
static struct {
  volatile uint32_t on;                  /* MIDI task: 5A 01 0B (the UI task clears it at a hello / a port drop) */
  uint32_t page_held, pdef, pt0;         /* PAGE down on a stock page under the mode; its press kept back; since */
  uint32_t side;                         /* the gesture's side key held: 1 A (T15), 2 B (T16); 0 none */
  uint32_t hside;                        /* a host page: the side key the PAGE rule gave the host (1 / 2), 0 none */
  void *brain;
  uint32_t pev[8];                       /* PAGE's press event (stock gets it late from the tick) */
  uint32_t acc_on, acc_side, acc_t, acc_w, acc_f, acc_base;   /* the turn being coalesced (one UI tick) */
  int32_t acc_d;                         /* its delta, 1/256 step (stock's units) */
  uint8_t q[MS_NQ][8];                   /* reports owed, in order: kind 12 / 13 and its data */
  uint32_t qn, qdrop;
  volatile uint32_t rd_gen;              /* MIDI task: odd while it writes rd_in */
  volatile uint8_t rd_in[20];
  uint32_t rd_seen, rd_until;
  char rd[20];                           /* the readout drawn (UI task) */
  uint32_t led_on;                       /* T15 / T16 painted */
  uint32_t defers, fwd_alone, fwd_late, fwd_key, gestures, picks, caps, sent, nolock, cut, m2, gates, base_raw;
  uint32_t clrs;                         /* knob presses under a side reported (2D 01 14) */
  uint32_t pushd;                        /* bit i: the press of knob i (PUSH_A + i) was eaten; its release is too */
} ms __attribute__((aligned(4)));
/* the offsets ms_emu.py peeks (MS_OFF) */
_Static_assert(__builtin_offsetof(__typeof__(ms), side) == 16 && __builtin_offsetof(__typeof__(ms), rd_until) == 188 &&
               __builtin_offsetof(__typeof__(ms), led_on) == 212 && __builtin_offsetof(__typeof__(ms), defers) == 216 &&
               __builtin_offsetof(__typeof__(ms), base_raw) == 264 && __builtin_offsetof(__typeof__(ms), clrs) == 268 &&
               __builtin_offsetof(__typeof__(ms), pushd) == 272, "ms_emu.py's ms offsets");
static void ms_tick(void *ctrl);
/* pm (0.5.0, below "pm"): the param modulation's state */
#define PMO_SLOTS   128
#define PMO_RING    256u
#define PMO_TIMEOUT 375u           /* audio blocks: 250 ms */
#define PMO_FADE    32             /* blocks: 21 ms */
#define PMO_DRAIN   64             /* records a block at most */
#define PMO_MREL    8              /* blocks: a removed morph part's value ramps out, a new one's mix in (P3) */
#define PMO_EFF     ((volatile uint16_t *)0x8000f774u)          /* the effective words, g = 26 + 42 t + w (8.8)  */
#define PMO_STATE   ((const volatile uint32_t *)0x8000ee84u)    /* the smoother's state, value << 16: the base   */
#define PMO_SCN_G   ((const volatile uint16_t *)0x8000ecacu)    /* the active scene's 48 locks' g (25: none)     */
#define PMO_SCN_ON  (*(const volatile uint32_t *)0x8000fce8u)   /* a scene engaged: stage D writes its locks     */
#define PMO_TVEL    ((const volatile uint16_t *)0x800067c4u)    /* the last trig's velocity << 8, per track      */
#define PMO_AT      ((const volatile int16_t *)0x800067deu)     /* the aftertouch, per track                     */
#define PMO_ACC     ((const volatile uint32_t *)0x8000e53cu)    /* bit 3: stage E adds eff word 39 (accent)      */
#define PMO_ROUTES(t) ((const volatile uint32_t *)(0x8000ea3cu + 32u * (t)))   /* VM 0..3, AT 4..7: {amount, g} */
#define PMO_ROUTE4  ((void (*)(int32_t, const uint32_t *))0x4011ddbeu)  /* stage E's: eff[g] = sat(eff[g] + src x amt) */
struct pmo_rec { uint8_t t, w, op, ramp; uint16_t v; uint8_t mix, pad; };   /* 8 B; op 6: v the track mask; op 9: v a |
                                   flags << 14, ramp b's high 7, mix its low 7; op 10: v the fader (P3, "pm morph") */
struct pmo_mph { int32_t a, b; uint32_t fl; };   /* a morph part (P3): a, b 1/128 step; fl 1 has A, 2 has B, 0 none;
                                                    fl >> 8: the blocks of its mix's ramp-in left (review M3) */
struct pmo_ent {                   /* off, ovr: 8.8 << 8; mix: 1 << 23 = 1.0; n_*: blocks of ramp left */
  uint8_t tp1, w, n_off, n_ovr;    /* tp1: track + 1, 0 free */
  int32_t off, off_st, off_tg, ovr, ovr_st, ovr_tg, mix, mix_st, mix_tg;
  uint32_t g;                      /* 26 + 42 t + w */
};
static struct {
  uint32_t used, ring_drop, kit_drop, timeouts, full, refused, runs, recs, clears, t_max, t_sum, t_n, vel_n, scn_skips;
  volatile uint32_t rh, last_blk, stat_req, hello_n, lost_n, reload_n;   /* the MIDI / UI tasks write these */
  uint32_t rt, to_last, hello_s, lost_s, reload_s, kit, top, scn_blk, ran, t0, full_op;   /* the interrupt's */
  uint32_t stat_t, full_sent, full_tick;                                 /* the UI task's */
  uint32_t spare0;                 /* (0.5.0 pre-review: an override count; kept so the fields after stay where tests peek) */
  uint32_t vel_on;                 /* the interrupt's: velw written since the entries were last all gone */
  volatile uint32_t velw[13];      /* trig_fire's word per track: s16 offset (velocity << 8) | ovr << 16 | mix128 << 24 */
  int32_t src[13];                 /* this block's route sources (VM, then AT in src2) */
  int32_t src2[13];
  uint32_t vmmask;                 /* tracks with a route-amount entry this block */
  int16_t dam[13][8];              /* their amount changes */
  uint32_t smask[18];              /* the scene's locked g, a bit each (572) */
  uint8_t idx[13][64];             /* slot + 1 of (t, w), 0 none */
  struct pmo_rec ring[PMO_RING];
  struct pmo_ent ent[PMO_SLOTS];
  uint32_t nfree;                  /* the interrupt's: free slots below top on the stack */
  uint8_t fstk[PMO_SLOTS];         /* their indices */
  uint32_t link_drop;              /* the interrupt's: records discarded at a hello / port drop (the old link's) */
  uint32_t rtab[13][2][2][4];      /* S-pre's route tables per track: [into 1..8 / 9..41][VM / AT][route] {amount, g} */
  uint8_t rany[13];                /* bit 0 / 1 VM / AT into 1..8, bit 2 / 3 into 9..41 */
  /* P3 (scene morph, "pm morph"), the interrupt's: the fader (1 << 23 = 1.0, ramped), the morph parts in use, a part per
     slot (an entry's: freed with it) */
  uint8_t mpad[3];                 /* (fad on a 4-byte boundary: 10080) */
  int32_t fad, fad_st, fad_tg;
  uint32_t fad_n, mused;
  struct pmo_mph mph[PMO_SLOTS];
  uint32_t stat_ran;               /* the interrupt's: stat_req as pmo_pre last saw it (07's "the hook ran") */
  uint32_t stat_def;               /* the UI task's: the 07 whose answer waited a tick for the hook's block */
} pmo __attribute__((section(".bss"), aligned(16)));   /* (16: the counters at 64..79 one cache line) */
/* the offsets pm_emu.py peeks (PMO_RH, PMO_RT, PMO_HELLO_N, PMO_SMASK, PMO_RING; fastexact's end state: PMO_TO_LAST,
   PMO_TOP, PMO_NFREE with fstk after it, PMO_LINK_DROP, PMO_IDX) */
_Static_assert(__builtin_offsetof(__typeof__(pmo), rh) == 56 && __builtin_offsetof(__typeof__(pmo), rt) == 80 &&
               __builtin_offsetof(__typeof__(pmo), hello_n) == 68 && __builtin_offsetof(__typeof__(pmo), smask) == 512 &&
               __builtin_offsetof(__typeof__(pmo), ring) == 1416 && __builtin_offsetof(__typeof__(pmo), idx) == 584 &&
               __builtin_offsetof(__typeof__(pmo), ent) == 3464 && sizeof(struct pmo_ent) == 44 &&
               __builtin_offsetof(__typeof__(pmo), link_drop) == 9228 && __builtin_offsetof(__typeof__(pmo), nfree) == 9096 &&
               __builtin_offsetof(__typeof__(pmo), top) == 104 && __builtin_offsetof(__typeof__(pmo), to_last) == 84 &&
               __builtin_offsetof(__typeof__(pmo), fad) == 10080 && __builtin_offsetof(__typeof__(pmo), mused) == 10096,
               "pm_emu.py's pmo offsets");
/* the fast path (design.md "pm fast path"): while every live entry is a plain offset on a word 9..41 (no override mix
   or its ramp, morph part, fader ramp, route amount, VEL word, word 1..8), pmo_lfo_det runs its checks, the stock LFO
   call and the fast loop (out of line in the gated stubs' group) instead of pmo_pre / pmo_post. The entries are packed
   here, one 16-byte line each, after a header line. A block's checks read that line and pmo's counters line (64..79).
   pmo_post arms it (n); pmf_chk (something to take, the kit, the count run out) takes the records it can or hands the
   block back to the full path (n 0, pmo.ent brought up to date first). */
#define PMF_N 16
struct pmf_ent {                   /* g2: 2 g, the effective word's byte offset (0: the end); n: n_off; slot: pmo.ent's */
  uint16_t g2;
  uint8_t n, slot;
  int32_t off, st, tg;             /* pmo_ent's off, off_st, off_tg */
};
static struct {
  uint8_t n, kit, busy, k;         /* entries (0: off); the kit the checks compare (k, or 0xff: the next block's check
                                      fails); 1 from the stub's decision to the loop's end (pm_emu.py mid_isr); pmo.kit */
  uint32_t sum;                    /* rt + stat_ran + hello_s + lost_s + reload_s: what the interrupt has taken */
  volatile uint32_t wr;            /* rh's mirror: pmo_cmd's + 1 before each record's rh (PMF_WR) */
  uint32_t dl;                     /* the 250 ms timeout's deadline, the OS block (SQ_BLK) it falls after: until then
                                      the stub needs no pmf_chk for it (as pmo_pre's compare, whatever blocks the site
                                      did not run) */
  struct pmf_ent e[PMF_N + 1];
  uint32_t force;                  /* 1: never armed (pm_emu.py fastexact's full run) */
  uint32_t arms, falls, takes;     /* (diagnostics) */
} pmf __attribute__((section(".bss"), aligned(16), used));
/* the offsets the stubs read (and pm_emu.py: PMF_BUSY, PMF_WR, PMF_FORCE) */
_Static_assert(__builtin_offsetof(__typeof__(pmf), sum) == 4 && __builtin_offsetof(__typeof__(pmf), wr) == 8 &&
               __builtin_offsetof(__typeof__(pmf), dl) == 12 && __builtin_offsetof(__typeof__(pmf), e) == 16 &&
               __builtin_offsetof(__typeof__(pmf), kit) == 1 && __builtin_offsetof(__typeof__(pmf), busy) == 2 &&
               __builtin_offsetof(__typeof__(pmf), force) == 288 && sizeof(struct pmf_ent) == 16 &&
               __builtin_offsetof(struct pmf_ent, n) == 2 && __builtin_offsetof(struct pmf_ent, off) == 4 &&
               __builtin_offsetof(struct pmf_ent, st) == 8 && __builtin_offsetof(struct pmf_ent, tg) == 12 &&
               __builtin_offsetof(__typeof__(pmo), stat_req) == 64 && __builtin_offsetof(__typeof__(pmo), reload_n) == 76,
               "the fast path's offsets");
/* pmo_cmd, before it publishes a record (pmo.rh = h + 1): wr + 1, one instruction (the tasks interrupt each other).
   wr runs ahead of rh or equals it, so wr == rt (in sum) only while the ring has nothing new and no push is under way:
   the check sees every record the full path would drain in the same block. */
#define PMF_WR() __asm__ volatile("addq.l #1,%0" : "+m"(pmf.wr) : : "memory")
static int32_t qp_isr(void);
/* ev_render_in's handler is the stub rui_render_in (below): it comes here only with the gate set or at a look. The
   gate byte is cleared first and set again at the end while anything still needs the next block: the QUICK PERF
   compare holds a change it could not send yet, a panel message was less than RIN_LINGER blocks ago, or txsx_wait is
   waiting for a gap in a stock dump. Whoever wakes it (the panel receiver's exit, qp_tick, txsx_wait) has written its
   state before the byte, so the compare below sees it. */
void rin_slow(void);
void rin_slow(void) {
  uint32_t keep = 0;
  G_RIN = 0;
  __asm__ volatile("" ::: "memory");
  rin.runs++;
  if (G_PAN) { G_PAN = 0; rin.linger = RIN_LINGER; }   /* (a message between the test and the clear set G_RIN again
                                                          after G_PAN: the next block lingers from there) */
  if (!TX_SYSEX) txsx_gap = 1;
  if (rin.txsx) { rin.txsx--; keep = 1; }
  if (!(SQ_BLK & 0xffu)) {             /* a look */
    rin.looks++;
    if (fp.ui_tcb && ++fp.looks > FP_LOOKS) fp_check();
  }
  if (qp_isr()) keep = 1;
  if (rin.linger) { rin.linger--; keep = 1; }
  if (keep) G_RIN = 1;
}
/* The three gated stubs back to back, from a 16-byte boundary: with every gate 0 a block runs 58 bytes of them, in four
   code lines (apart they were seven), and reads one data line (hook_gate; the OS counter's line is the OS's own later
   in the block). The paths with work are out of line behind them. */
__asm__(
    "  .text\n"
    "  .balign 16\n"
    "  .globl rui_render_in, pmo_lfo_det, pin_det\n"
    /* core's ev_render_in call (the audio interrupt's entry, every block): the gate byte (G_RIN), then the OS block
       counter's low byte (the look every 256th block; the counter is the OS's own, read here before its increment
       later in the same interrupt); neither: back to core at once */
    "rui_render_in:\n"
    "  tst.b hook_gate+2\n"
    "  bne.s 9f\n"
    "  tst.b 0x419ca2ac+3\n"
    "  beq.s 9f\n"
    "  rts\n"
    /* the audio interrupt's `jsr lfo_block` (0x40120fae, 6 B; its argument on the stack). The gates G_LF2 and G_PMO
       (one word, one test) 0: pm and LFO 2 have nothing this block: the stock call alone, returning straight to the
       site's next instruction. Else (8:) pm's paths when G_PMO is set (the fast path's checks, the fast path or the full
       path: S-pre, the LFO call, S-post), or LFO 2 alone (3:). The LFO call in every one of them is 1: LFO 2 (lf2_isr)
       when G_LF2 is set, then LFO 1 with its argument. Back to the site's `addq.l #4,%sp` (0x40120fb4). d0 / d1 / a0 /
       a1 are a call's scratch there. */
    "pmo_lfo_det:\n"
    "  tst.w hook_gate\n"
    "  bne.s 8f\n"
    "  pea 0x40120fb4\n"
    "  jmp 0x4009e790\n"
    /* 1033: the transport entry's detour (0x4007a538, registry: `lea %sp@(-20),%sp; moveq #1,%d0`, 6 B, nothing
       pc-relative). The gate (G_PIN) 0: nothing pinned, nothing closing: the two displaced instructions and
       0x4007a53e. Else pin_frame(frame) from its argument first. */
    "pin_det:\n"
    "  tst.b hook_gate+3\n"
    "  bne.s 7f\n"
    "6:\n"
    "  .short 0x4fef,0xffec,0x7001\n"
    "  jmp 0x4007a53e\n"
    "9:\n"
    "  move.l %a6,fp_a6\n"          /* the audio interrupt's own frame (its linkw): the freeze probe's fp_where */
    "  jmp rin_slow\n"
    "7:\n"
    "  move.l 4(%sp),-(%sp)\n"
    "  jsr pin_frame\n"
    "  addq.l #4,%sp\n"
    "  bra.s 6b\n"
    /* G_PMO set: the fast path's checks failed (below): pmf_chk, which takes plain offset records itself (1: the fast
       path after all) or hands the block to the full path (0); the fast path not armed: the full path, S-pre, the LFO
       call (1:), S-post */
    ".Lpmf_chk:\n"
    "  jsr pmf_chk\n"
    "  tst.l %d0\n"
    "  bne.s .Lpmf_go\n"
    ".Lpmo_full:\n"
    "  jsr pmo_pre\n"
    "  bsr.w 1f\n"                     /* LFO 2 and LFO 1, back here */
    "  jsr pmo_post\n"
    "  jmp 0x40120fb4\n"
    /* The gate word set: G_PMO 0, LFO 2 alone (3:). G_PMO set: the fast path armed (pmf.n), its checks: what the tasks wrote, all taken (the ring's head mirror wr and
       pmo's counters stat_req, hello_n, lost_n, reload_n, each only grows, against sum: rt and what pmo_pre took of
       them); the kit as armed (and no entry ending: kit 0xff); the OS block counter not past the 250 ms timeout's
       deadline (dl - SQ_BLK not negative: the full path's compare, in OS blocks). Then busy, the
       stock call with its argument (with G_LF2 set: the LFO call 1:, out of line), the loop (pmf_run, a label: the timing probe's), back to the site's
       `addq.l #4,%sp`. One run of code from a 16-byte boundary, the rare paths behind it. */
    "  .balign 16\n"
    "8:\n"
    "  tst.b hook_gate+1\n"           /* G_PMO? */
    "  beq.w 3f\n"
    "  lea pmf,%a1\n"
    "  tst.b (%a1)\n"
    "  beq.s .Lpmo_full\n"
    "  lea pmo+64,%a0\n"
    "  move.l (%a0)+,%d0\n"
    "  add.l (%a0)+,%d0\n"
    "  add.l (%a0)+,%d0\n"
    "  add.l (%a0),%d0\n"
    "  add.l 8(%a1),%d0\n"
    "  cmp.l 4(%a1),%d0\n"
    "  bne.s .Lpmf_chk\n"
    "  moveq #127,%d0\n"
    "  and.l 0x800067b8,%d0\n"
    "  mvz.b 1(%a1),%d1\n"
    "  cmp.l %d1,%d0\n"
    "  bne.s .Lpmf_chk\n"
    "  move.l 12(%a1),%d0\n"
    "  sub.l 0x419ca2ac,%d0\n"
    "  bmi.s .Lpmf_chk\n"
    ".Lpmf_go:\n"
    "  moveq #1,%d0\n"
    "  move.b %d0,pmf+2\n"
    "  tst.b hook_gate\n"              /* G_LF2: the LFO call (1:), out of line */
    "  bne.w .Lpmf_lf2\n"
    "  move.l (%sp),-(%sp)\n"
    "  jsr 0x4009e790\n"
    "  addq.l #4,%sp\n"
    /* the fast loop: per entry the ramp's step as pmo_pre's (the last step lands on the target); when the entry's
       next step lands on 0 (one step left and the target 0), where pmo_pre frees it, the kit byte 0xff: the next
       block's check fails and its pmf_chk frees it (pmf_free; an entry at 0 here, which pmf_chk frees first and the
       loop never sees, would be marked the same way); then pmo_word's add without the override: eff[g] + (off >> 8), clamped to 0..0x7fff.
       The entries end at g2 0. d2 saved; d0 / d1 / a0 / a1 the site's scratch. */
    "  .globl pmf_run\n"
    "pmf_run:\n"
    "  move.l %d2,-(%sp)\n"
    "  lea pmf+16,%a0\n"
    "  lea 0x8000f774,%a1\n"
    ".Lpr_ent:\n"
    "  mvz.b 2(%a0),%d0\n"
    "  beq.s .Lpr_hold\n"
    "  subq.l #1,%d0\n"
    "  move.b %d0,2(%a0)\n"
    "  beq.s .Lpr_last\n"
    "  move.l 8(%a0),%d1\n"
    "  add.l %d1,4(%a0)\n"
    "  subq.l #1,%d0\n"
    "  beq.s .Lpr_one\n"
    ".Lpr_word:\n"
    "  mvz.w (%a0),%d0\n"
    "  mvz.w 0(%a1,%d0.l),%d1\n"
    "  move.l 4(%a0),%d2\n"
    "  asr.l #8,%d2\n"
    "  add.l %d1,%d2\n"
    "  bmi.s .Lpr_neg\n"
    "  cmpi.l #0x7fff,%d2\n"
    "  bgt.s .Lpr_high\n"
    ".Lpr_put:\n"
    "  move.w %d2,0(%a1,%d0.l)\n"
    "  lea 16(%a0),%a0\n"
    "  tst.w (%a0)\n"
    "  bne.s .Lpr_ent\n"
    "  move.l (%sp)+,%d2\n"
    "  clr.b pmf+2\n"
    "  jmp 0x40120fb4\n"
    ".Lpr_hold:\n"
    "  tst.l 4(%a0)\n"
    "  bne.s .Lpr_word\n"
    "  bra.s .Lpr_end\n"
    ".Lpr_last:\n"
    "  move.l 12(%a0),4(%a0)\n"
    "  bne.s .Lpr_word\n"
    "  bra.s .Lpr_end\n"
    ".Lpr_one:\n"
    "  tst.l 12(%a0)\n"
    "  bne.s .Lpr_word\n"
    ".Lpr_end:\n"
    "  moveq #-1,%d1\n"
    "  move.b %d1,pmf+1\n"
    "  bra.s .Lpr_word\n"
    ".Lpr_neg:\n"
    "  moveq #0,%d2\n"
    "  bra.s .Lpr_put\n"
    ".Lpr_high:\n"
    "  move.w #0x7fff,%d2\n"
    "  bra.s .Lpr_put\n"
    ".Lpmf_lf2:\n"
    "  bsr.s 1f\n"
    "  bra.w pmf_run\n"
    "3:\n"
    "  pea 0x40120fb4\n"               /* no pm: LFO 2 and LFO 1, then back to the site */
    "1:\n"                             /* (%sp) the return, 4(%sp) the argument */
    "  tst.b hook_gate\n"              /* G_LF2 */
    "  beq.s 2f\n"
    "  move.l 4(%sp),-(%sp)\n"
    "  jsr lf2_isr\n"
    "  addq.l #4,%sp\n"
    "  tst.b lf2+3\n"                  /* lf2.test (0 in every build; tests poke it): LFO 1, then lf2_tpost */
    "  bne.s 4f\n"
    "2:\n"
    "  jmp 0x4009e790\n"               /* LFO 1, as the caller left the stack */
    "4:\n"
    "  move.l 4(%sp),-(%sp)\n"
    "  jsr 0x4009e790\n"
    "  addq.l #4,%sp\n"
    "  jmp lf2_tpost\n"
    /* the panel receiver's exit for a finished message (0x400824bc, registry: `moveq #1,%d6; move.b %d6,<its idle
       flag>`, 8 B; a header byte leaves by 0x400824c4 and never comes here): every key, knob, pad and QUICK PERF pot
       message has been stored by now (the pot's position by the kind-4 case, a key's state by the button driver), so
       the panel byte (G_PAN) and then the gate are set after the state, and the audio block that follows reports it as
       it did before the gate. d6 is
       the receiver's own (restored by its epilogue at 0x400824c4); the flags leave as the displaced pair left them
       (a positive byte moved). */
    "  .globl rin_panel_det\n"
    "rin_panel_det:\n"
    "  moveq #1,%d6\n"
    "  move.b %d6,0x40285600\n"
    "  move.b %d6,hook_gate+4\n"
    "  move.b %d6,hook_gate+2\n"
    "  jmp 0x400824c4\n");
static int32_t txsx_wait(void) {
  int32_t held;
  if (txsx_test_on && (int32_t)(st.ticks - txsx_test_end) >= 0) txsx_test_on = 0;
  held = TX_SYSEX != 0 || txsx_test_on;
  if (!held) { txsx_on = 0; txsx_gap = 0; return 0; }
  rin.txsx = RIN_TXSX;                 /* the audio interrupt watches the flag's gaps while this waits (and RIN_TXSX */
  rin_wake();                          /* blocks after the last look here) */
  if (!txsx_on || (txsx_gap && !txsx_test_on)) { txsx_on = 1; txsx_t0 = st.ticks; txsx_gap = 0; }
  if ((int32_t)(st.ticks - txsx_t0) < TXSX_TICKS) return 1;
  txsx_over++;
  return 0;
}
static int32_t send_any(const uint8_t *m, int32_t n) {   /* also while quiet: the beacon hello */
  if (PORT_STATE != 1) return 0;   /* the sender returns at once on its own tests (this, 0xfc0b01c4) */
  if (txsx_wait()) { st.tx_busy++; return 0; }
  if (!MUTEX_TRY(MIDI_MUTEX)) { st.tx_busy++; return 0; }
  if (txsx_wait() || TX_LEVEL + 64 > 4091 || !usb_free(4)) {
    MUTEX_GIVE(MIDI_MUTEX);
    st.tx_busy++;
    return 0;
  }
  MIDI_SEND(n, m);
  MUTEX_GIVE(MIDI_MUTEX);
  st.tx_ok++;
  return 1;
}
static int32_t send(const uint8_t *m, int32_t n) {
  return rui_quiet ? 0 : send_any(m, n);   /* quiet: as a port that is down (the caller tries again) */
}
/* the hello: 35 1 <uptime 14 bits> <caps> <caps2> <layout> <caps3> (HELLO_N bytes). Hosts read caps from 3 data bytes
   and caps2 from 4 and ignore the rest, so the hello grows by appending. The slot read (sw, below) added <layout> 2 =
   "caps3 follows" and caps3 (bit 0: slot info / slot pull, 5A 66 / 67). The bit table: docs/HELLO-OPS.md. */
#define HELLO_N 13
static uint32_t fxg_caps3(void);       /* fxg (at the end): caps3 bit 4, the FX gate, once its boot self-check passed */
static uint32_t lf2_caps3(void);       /* lf2 (at the end): caps3 bit 5, LFO 2, once its boot clone passed and the gate's */
static void hello_bytes(uint8_t *h) {
  uint32_t up = st.ticks < 16383 ? st.ticks : 16383;
  h[0] = 0xf0; h[1] = 0x7d; h[2] = 0x52; h[3] = 0x54; h[4] = 0x35; h[5] = 0x01;
  h[6] = (uint8_t)(up >> 7); h[7] = (uint8_t)(up & 0x7f); h[8] = 127; h[9] = 63; h[10] = 2;
  h[11] = (uint8_t)(1 | 8 | fxg_caps3() | lf2_caps3()); h[12] = 0xf7;
}

static int32_t send3(uint8_t cmd, uint8_t a, uint8_t b, uint8_t c) {
  uint8_t m[10] = {0xf0, 0x7d, 0x52, 0x54, cmd, 0x01, a, b, c, 0xf7};
  return send(m, 10);
}

static int32_t ls_flush(void);
static uint32_t kq_nodown[8], kq_owed[8], kq_owes;   /* 1052d (round 5, M2): queue_key below */
static void kq_owed_in(void);
static void flush(void) {
  uint32_t i, k;
  if (st.pend_hello) {
    uint8_t h[HELLO_N];
    hello_bytes(h);
    ms.on = 0;                         /* ms (scene morph): every hello clears the arm, a re-hello too: the host arms again after each hello (an older host that does not leaves PAGE + T15 / T16 stock's, not swallowed) */
    if (st.pm_hello) {                 /* a port-up hello (a new link) also clears the owed reports and a held gesture, before it goes */
      ms.qn = 0;
      ms.side = 0; ms.acc_on = 0; ms.page_held = 0; ms.pdef = 0;   /* (review L1). A re-hello (the link stayed up) keeps the gesture: the owed let-go and a PAGE kept back are still the link's */
    }
    if (!send(h, HELLO_N)) return;   /* caps: 36, 1049's 16 label tables, 1052's 4B, 7ae's 45, 0.5.0's host command (16), FUNC in
                                   the browser (32), pm: param modulation (64: 5A 04..07); fk (0.5.0): caps2, the 4th byte:
                                   bit 0 UP + LEFT / RIGHT as 49 1 1 15 / 16 once the host claims them (4A 7E 1);
                                   bit 1 (scene morph) the 0E report's flags bit 2 = the QUICK PERF macros muted;
                                   bit 2 (scene morph) the scene edit on stock pages: 5A 01 0B / 08, 2D 01 12 / 13 ("ms");
                                   bit 3 (scene morph) the Rytm-side morph: 5A 01 09 / 0A ("pm morph");
                                   bit 4 (16): answers 3C with flags bit 0 with this hello again (0.5.2);
                                   bit 5 (32): TBLB's list (4A 7D 1 from the host, then the 4A frame's 6th byte) */
    st.pend_hello = 0;
    st.hellos++;
    qp.owe_n++; qp.scn_owe = 1;        /* 0.5.0: the knob's and the scene's reports again (qp_tick: live) */
    qp.hello = 1;
    if (st.pm_hello) { st.pm_hello = 0; pmo.hello_n++; G_PMO = 1; }   /* pm: a new link: the old one's modulation fades out (a re-hello: the link is the same, nothing fades) */
  }
  if (st.pend_open) {
    uint8_t m[10] = {0xf0, 0x7d, 0x52, 0x54, 0x30, 0x01, st.pend_page, st.pend_on, st.pend_reason, 0xf7};
    if (!send(m, 10)) return;    /* in order: 30 before the keys and turns after it */
    st.pend_open = 0;
  }
  if (!ls_flush()) return;           /* 1038: the bank list's 4A, before its keys and turns */
  for (k = 0; k < st.kq_n; ++k)
    if (!send3(0x31, st.kq[k][0] >> 7, st.kq[k][0] & 0x7f, st.kq[k][1])) break;
  for (i = k; i < st.kq_n; ++i) { st.kq[i - k][0] = st.kq[i][0]; st.kq[i - k][1] = st.kq[i][1]; }
  st.kq_n -= k;
  if (st.kq_n) return;
  if (kq_owes) { kq_owed_in(); return; }   /* 1052d: owed releases, at the next flush */
  for (i = 0; i < NENC; ++i) {
    int32_t d = st.acc[i];
    if (!d) continue;
    if (d > 63) d = 63;
    if (d < -63) d = -63;
    if (!send3(0x32, (uint8_t)i, (uint8_t)(d + 64), st.func)) return;
    st.acc[i] -= d;
    if (st.t_enc) {
      uint32_t l = TIMER - st.t_enc;
      st.lat_enc_report = l;
      st.er_sum += l; st.er_n++;
      if (l > st.er_max) st.er_max = l;
      st.t_enc = 0;
    }
  }
}

static void lp_other(uint8_t page);   /* lp (0.6.0): another host page asked over SIDECAR LFO 1 / 2 (below) */
static void report_mode(uint8_t on, uint8_t reason, uint8_t page) {
  if (on) lp_other(page);
  st.last_reason = (uint32_t)on << 8 | reason;
  st.pend_open = 1; st.pend_on = on; st.pend_reason = reason;   /* the newest replaces an unsent one */
  st.pend_page = page;
}

/* 1052d (round 5, M2): a release is never dropped - a key the host saw go down would stay down there. A press is
   dropped (counted) when fewer than KQ_REL places are left (they are the releases'), and then its release too (the
   pair, kq_nodown). A release that finds the queue full: its own press still queued is taken out with it (the pair);
   else it is owed (kq_owed) and goes first as room comes (kq_owed_in, before anything newer). */
#define KQ_REL 6
static void kq_owed_in(void) {
  uint32_t c;
  if (!kq_owes) return;
  for (c = 0; c < 256 && st.kq_n < NKQ; ++c)
    if (BIT(kq_owed, c)) {
      CLR(kq_owed, c);
      kq_owes--;
      st.kq[st.kq_n][0] = (uint8_t)c;
      st.kq[st.kq_n][1] = 0;
      st.kq_n++;
    }
}
static void queue_key(uint32_t code, uint32_t down) {
  if (txsx_test) { txsx_test_end = st.ticks + txsx_test; txsx_test_on = 1; txsx_test = 0; }   /* (tests) */
  kq_owed_in();
  if (down) {
    CLR(kq_nodown, code);
    if (kq_owes || st.kq_n + KQ_REL >= NKQ) { st.tx_drop++; SET(kq_nodown, code); return; }
  } else if (BIT(kq_nodown, code)) {   /* its press was dropped: the pair */
    CLR(kq_nodown, code);
    return;
  } else if (st.kq_n >= NKQ) {
    int32_t i;
    for (i = (int32_t)st.kq_n - 1; i >= 0 && st.kq[i][0] != code; --i) {}
    if (i >= 0 && st.kq[i][1]) {   /* its press not sent yet: both out */
      for (; i + 1 < (int32_t)st.kq_n; ++i) { st.kq[i][0] = st.kq[i + 1][0]; st.kq[i][1] = st.kq[i + 1][1]; }
      st.kq_n--;
      st.tx_drop++;
      return;
    }
    if (!BIT(kq_owed, code)) { SET(kq_owed, code); kq_owes++; }
    return;
  }
  st.kq[st.kq_n][0] = (uint8_t)code;
  st.kq[st.kq_n][1] = (uint8_t)down;   /* 0 release, 1 press, 2 a press with FUNC held (ls_key) */
  st.kq_n++;
}

/* ---- mode ------------------------------------------------------------------------------------------- */
/* ---- 1025: the tracks' machines, for the Sidecar's voice pages -----------------------------------------------
 * Rytm -> host  33 1 <t0> <n> {<machine> <vb>} x n   track t0 + i is set to `machine` (0..52: the active kit's sound
 *               of the track, as its SRC page shows it; the SRC list's preview (the cursor, before YES), its YES / NO,
 *               a kit, sound or project load all move it [measured, rytm-emu rui1025]); vb the voice byte its 0021
 *               03 / 04 reports carry (voice | 0021's machine flag), or 0x7F: not a Sidecar machine.
 *               n = 1: one track changed; t0 = 0, n = 12: the snapshot - when the page opens (TRK + YES or the host's
 *               3A), with each hello (35: the port came up), and when more than one track changed in one tick.
 * Polled every tick (20 Hz, ~12 byte compares), sent through the same try-lock as the rest: a change goes out at the
 * next tick, or the tick after while the sender is busy (the shadow keeps what the host was last told). */
/* the active kit's sound of track t, its machine byte: kit k's sound at 0x4125590d + 2531 k + 152 t (the trig's copy
   source, 0x40120670), +104 the machine [measured, rytm-emu rui1025: kit 0 / kit 1's BD 0x15 / 0x1c there, and the
   SRC list's preview writes it as it does the live byte 0x8000ea00, which a kit load only moves at the track's next
   trig]; the active kit 0x800067b8 (an int, <= 127) */
#define ACTIVE_KIT    (*(const volatile uint32_t *)0x800067b8u)
#define MACHINE_OF(t) (*(const volatile uint8_t *)(0x4125590du + 2531u * (ACTIVE_KIT & 127u) + 152u * (uint32_t)(t) + 104u))
#define ENGINE(m)     (((const volatile uint32_t *)0x4029037cu)[m])   /* machine_engine_table */
/* track -> voice, 1027: the voice owner table 0x40290dd8 (voice v's track) = 00 04 01 05 08 06 0a 02 [measured], so BD 0,
   SD 2, RS/CP 7, BT 1, LT 3, MT/HT 5, CH/OH 4, CY/CB 6 (1025's table was the panel order, wrong for SD..CY) */
static const uint8_t mr_voice[12] = {0, 2, 7, 7, 1, 3, 5, 5, 4, 4, 6, 6};   /* BD SD RS CP BT LT MT HT CH OH CY CB */
/* 0021's voice flags (ext.c us_flag_tab, machines 35..52; 0x7F: not one of its machines there; 1031: 52 MULTISAMPLE 0x30;
   1034: 46 WAVETABLE 0x28, 47 GRANULAR 0x38; 1051: 48 LIVE IN 0x78, 49 CHOP 0x18) */
/* 7o: 50 MIDI has no flag (0x00 here, the host goes by the machine byte, 33's first); its reports are 44 / 43 */
/* 0.5.0: 43 SAMPLER 0x20 (DSP SAMPLE's; its reports carry the tag 0x29C1, 0021) */
static const uint8_t mr_flag[18] = {0x50, 0x58, 0x60, 0x68, 0x70, 0x48, 0x08, 0x40, 0x20, 0x00, 0x20,
                                    0x28, 0x38, 0x78, 0x18, 0x00, 0x10, 0x30};
static struct {
  uint8_t m[12];       /* the machine the host was last told (or the boot's) */
  uint8_t init, all;   /* all: a snapshot owed */
  uint16_t sent1, sentall;   /* reports sent (diagnostics) */
  uint8_t kit, kit_owed;     /* 1026: the kit the host was last told (3B); a 3B owed (hello, open) */
  uint16_t kits;             /* 3Bs sent */
} mr __attribute__((section(".bss"), aligned(4)));

/* A Sidecar machine: 0021's ext_render in the machine's engine entry (machine 44, PLAITS, is one in every 0021 build;
   35..39 only with its user slots, else 0020's) */
static uint8_t mr_vb(int32_t t, uint32_t m) {
  uint8_t f;
  if (m < 35 || m > 52 || ENGINE(m) != ENGINE(44)) return 0x7f;
  f = mr_flag[m - 35];
  return f == 0x7f ? 0x7f : (uint8_t)(mr_voice[t] | f);
}

static int32_t mr_send(int32_t t0, int32_t n, const uint8_t *cur) {
  uint8_t b[33];
  int32_t i, k = 0;
  b[k++] = 0xf0; b[k++] = 0x7d; b[k++] = 0x52; b[k++] = 0x54; b[k++] = 0x33; b[k++] = 0x01;
  b[k++] = (uint8_t)t0; b[k++] = (uint8_t)n;
  for (i = t0; i < t0 + n; ++i) {
    b[k++] = cur[i] & 0x7f;
    b[k++] = mr_vb(i, cur[i]);
  }
  b[k++] = 0xf7;
  return send(b, k);
}

/* 1026, the active kit for the host's per-kit settings: 3B 1 <kit 0..127> (8 bytes) after each hello's and each open's snapshot,
   and whenever the active kit changes (polled with the machines, behind them) */
static void kit_tick(void) {
  uint8_t k = (uint8_t)(ACTIVE_KIT & 127u);
  uint8_t m[8] = {0xf0, 0x7d, 0x52, 0x54, 0x3b, 0x01, 0, 0xf7};
  if (!mr.kit_owed && k == mr.kit) return;
  m[6] = k;
  if (!send(m, 8)) return;
  mr.kit = k;
  mr.kit_owed = 0;
  mr.kits++;
}

/* the arpeggiator's code (the Sidecar firmware's core/arp/arp.h): 10 bits in the active kit's sound, the host's to read; since the core storage step
   0021's core storage field sc_arp (core-ar2 0.20+, pinned to stored slot 46: 0021 mod.toml).
   Host -> Rytm 45 01 <track> <lo7> <hi3>: the MIDI task queues it, this (the UI task) sets the field in the live sound
   (core_store_set writes the project copy too: power-off keeps that one). Rytm -> host the same bytes after a hello or
   an open, and when the active kit's sound has another code: a kit or pattern change, a load, a paste, a reload all land
   here, one scan of 12 sounds a tick. */
extern char sc_arp[];   /* elekloader's analog-rytm-mk2/store.h: the field's descriptor */
unsigned core_store_get(unsigned field, void *item, int index);
void core_store_set(unsigned field, void *item, int index, unsigned value);
#define ARP_SND(t) ((void *)(0x4125590du + 2531u * (ACTIVE_KIT & 127u) + 152u * (uint32_t)(t)))   /* the live sound */
static struct { uint16_t sent[12]; volatile uint16_t wr[12]; uint8_t wk[12]; uint16_t owed; uint32_t reports, writes; } ar;
static void arp_tick(void) {
  uint32_t t;
  for (t = 0; t < 12; ++t) {
    uint32_t q = ar.wr[t], c;
    if (q) {
      ar.wr[t] = 0;
      if (ar.wk[t] == (uint8_t)(ACTIVE_KIT & 127u)) {   /* (the kit moved under it: the edit was for the sound the host showed, not this one) */
        core_store_set((unsigned)(uintptr_t)sc_arp, ARP_SND(t), 0, q & 0x3ff);
        ar.writes++;
      }
    }
    c = core_store_get((unsigned)(uintptr_t)sc_arp, ARP_SND(t), 0);
    if (c != ar.sent[t] || (ar.owed >> t & 1)) {
      uint8_t m[10] = {0xf0, 0x7d, 0x52, 0x54, 0x45, 0x01, (uint8_t)t, (uint8_t)(c & 0x7f), (uint8_t)(c >> 7), 0xf7};
      if (!send(m, 10)) return;
      ar.sent[t] = (uint16_t)c;
      ar.owed &= (uint16_t)~(1u << t);
      ar.reports++;
    }
  }
}

static int32_t mr_tick(void) {   /* 1: nothing left to send */
  uint8_t cur[12];
  int32_t t, nch = 0;
  for (t = 0; t < 12; ++t) {
    cur[t] = MACHINE_OF(t);
    if (cur[t] != mr.m[t]) nch++;
  }
  if (!mr.init) {
    for (t = 0; t < 12; ++t) mr.m[t] = cur[t];
    mr.kit = (uint8_t)(ACTIVE_KIT & 127u);
    mr.init = 1;
    return 1;
  }
  if (nch > 1) mr.all = 1;
  if (mr.all) {
    if (!mr_send(0, 12, cur)) return 0;
    for (t = 0; t < 12; ++t) mr.m[t] = cur[t];
    mr.all = 0;
    mr.sentall++;
    kit_tick();
    return 1;
  }
  for (t = 0; t < 12; ++t)
    if (cur[t] != mr.m[t]) {
      if (!mr_send(t, 1, cur)) return 0;
      mr.m[t] = cur[t];
      mr.sent1++;
    }
  kit_tick();
  return 1;
}

/* ---- 1027: the SRC view - the host's page over the stock SRC page of a Sidecar machine ---------------------------
 * When the stock SRC page (SynthPageView) is the screen and the selected track's machine is a Sidecar machine (vb not
 * 0x7F), 0026 shows the host's last committed frame (with its 3D text) over the stock page - every key and knob stays
 * stock's, nothing is caught. Rytm -> host:
 *   29 1 <track 0..11> <on 0/1>              the SRC view of track t started (1) / ended (0); 1 again for a new track
 *                                            or machine, and after each hello (35) while it is on
 *   2A 1 <track> <first 0..15> <n> {<hi> <lo>} x n   P(first+1) .. P(first+n) of the track: P1..P8 the SRC knobs (kit
 *                                            words 0..7), P9..P16 the SMPL page (kit words 8..15), 0021's order; hi =
 *                                            the value 0..127, lo = the top 7 bits of its fraction (as 0021's 03 / 04);
 *                                            all 16 after each 29 1, then each tick the changed span (n 1: one knob)
 * The frame shows only once the host committed a frame (39) since the view's 29 1 (or since the TRK + YES page or a
 * 3A x 0 gave the screen back), while host messages keep coming (1 s timeout), and while nothing covers the page
 * (another view stacked on the list - the machine list, a popup, TRK held - or the pattern selection): then stock's
 * screen, the frame back when the cover goes. The TRK + YES page and the splash take precedence.
 * The view list [measured, rytm-emu rui1026]: drawAll 0x40079086 draws ctrl's views from *(ctrl + 28) along node +0 up
 * to ctrl + 20, the view at node +8; on the SRC page they are MainScreenView, TransportView, PatternGridView,
 * KeyboardView, SynthPageView (vtable 0x401e34fc), PatternSelectionView (0x401cca04), HelpBubbleView, QuickPerformanceView,
 * SamplerLedView (0x40234cfc) - the last drawn. SMPL / FLTR swap the page view (SamplePageView / SoundPageView); the
 * machine list, TRK held, TEMPO, PERF add a view after SamplerLedView; a menu (GLOBAL, the SOUND menu) replaces the list.
 * PatternSelectionView's byte +0x7f holds the BANK keys held, a bit a key (BANK_E 0x10, BANK_H 0x80); its byte +0x84 is
 * set by a BANK key and cleared only when a pattern is picked, so a BANK tapped and left (its menu, BankSelectMenuView,
 * goes after ~3.5 s) kept it 1 for good: 1027d's cover on +0x84 then hid the view until a restart [measured, rytm-emu
 * mfxdev, sv_emu.py bank; hardware report 2026-11-03: 2B "on covered", 9 views, SamplerLedView on top]. */
#define SEL_TRACK    (*(const volatile uint8_t *)0x41318982u)   /* the selected track (0021's US_SEL_TRACK) */
#define VT_SYNTHPAGE 0x401e34fcu
#define VT_PATSEL    0x401cca04u
#define VT_SAMPLELED 0x40234cfcu
#define VT_SCALEMENU 0x401d1e74u   /* 1038: ScaleMenuView, stacked on top while FUNC + PAGE's SCALE menu is open [measured] */
#define VT_SAMPLEPAGE 0x401e3170u  /* 1045: SamplePageView, the SMPL page (its typeinfo "14SamplePageView" [code]) */
#define DSPS_M 45     /* 1045: DSP SAMPLE (0021), its SMP P11 banked; 7h: on knob A of its SRC page, ENG on SMPL D */
#define DSPS_P 10
#define SA_M 43       /* 0.5.0 SAMPLER (0021): SMP (P11) on knob A of its SRC page, as DSP SAMPLE's */
#define SMP_M(m) ((m) == DSPS_M || (m) == SA_M)   /* the machines whose SMP (P11) is knob A's list */
/* rui1027b: P1..P8 as the page itself shows them, by its own methods (the knob loop's): knob -> record id by the view's
   vtable +0x9c (0x400d3544 on SynthPageView; 0 an unused knob), the value by vtable +0x54 (page_get_value 0x40038462,
   lock -1: the sound's own value, not a p-lock) [code]. The kit word lags a turn by the bank's drain (~0.5..1.3 s while
   the knob moves [measured, rytm-emu rui1027: word 1 stayed 0x40 for 1.3 s of turning]); the page's value does not. */
typedef int32_t (*pv_id_fn)(void *view, int32_t knob);
/* 1027c: 0021's list knobs are stepped by 0029 (its page_get_value wrapper answers the step index); ext_steps(record) via
   0021's ext_stepbox ('XSTP', ext_steps, us_live at 0x4001a23c): 0 continuous, else mode << 8 | N - 1 zones (stored
   ceil(128 k / N)), 2 list, 3 all 128 (stored as the index) [code: ext.c, 0029 sfu.c] */
#define XBOX ((const volatile uint32_t *)0x4001a23cu)
typedef int32_t (*pv_get_fn)(void *view, int32_t id, int32_t lock);
#define KWORD(t, w)  ((const volatile uint8_t *)(0x41255933u + 2531u * (ACTIVE_KIT & 127u) + 152u * (uint32_t)(t) + 2u * (uint32_t)(w)))
static struct {
  uint8_t on, track, mach, covered;    /* the view (logically: the SRC page of a Sidecar track), its track and machine */
  uint8_t pend29, p_track, p_on, vals_all;   /* a 29 owed (the newest replaces an unsent one); all 16 values owed */
  uint8_t show, was_show, pad0, pad;   /* the host's frame on the glass now / at the last tick */
  uint32_t base, idle, rx_seen;        /* commits at the view's start (or the last give-back); ticks without a message */
  uint16_t val[16];                    /* the values the host was last told */
  uint32_t starts, ends, s29, s2a, shows, covers;   /* diagnostics */
  void *view;                          /* the SynthPageView this tick (0: none) */
  /* 1027d: the cover decision and the 2B diagnostic */
  const void *top;                     /* the last view drawn (this tick) */
  uint32_t top_vt, nviews, top_age;    /* its vtable; the list's length; ticks since the top view changed */
  uint8_t diag, diag_sent, diag_owed, pad2;   /* 2B's state byte now / last sent; 2B owed */
  uint32_t diag_vt_sent_w;             /* the top vtable in the last 2B */
  uint32_t diag_tick, d2b;             /* tick of the last 2B; 2Bs sent */
  int32_t lock, lock_sent;             /* 1027e: the step held in GRID REC (0..63, -1 none): the values are its; as last sent */
  uint32_t s2al;                       /* 1027e: 2As of a held step's values */
  /* 0.5.2: the SMPL page's sub-page index (SamplePageView +0x8c), for the tests (new fields at the end) */
  void *smpl;                          /* the SamplePageView this tick (0: not in the view list) */
  uint32_t smpl_idx, smpl_seen, smpl_fix;   /* its index after this tick; ticks it was seen; ticks the normaliser put a Sidecar machine's track back to index 0 */
  uint32_t smpl_cov;                   /* 0.5.2 (F9 review A): the SMPL page is covered (a menu, PATSEL held ...): left alone (the normaliser waits) */
  uint32_t spage;                      /* TBLB: the SMPL page is the screen (1) / there but covered (2), else 0 (sv_page) */
  uint32_t pick;                       /* a stock view has the trig keys and their LEDs: a BANK key held, or one of sv_picks on top (sv_page) */
} sv __attribute__((section(".bss"), aligned(4)));

/* 0 not the SRC page, 1 the SRC page is the screen, 2 the SRC page is there but covered */
/* 1027d: a view stacked after SamplerLedView covers the page when it is one of the stock covers measured or found by
   class name (vtables by their typeinfo in the stock image [code]), or, any other class, for its first UNKNOWN_TICKS
   (3 s): a transient popup of an unlisted class still shows, and a view that stays on top without drawing (hardware
   report rui1027c: after a USB replug the view never came back while TRK + YES worked - a stock view stacked at the
   re-enumeration [inferred; 2B names it]) no longer blocks the view for good. */
#define UNKNOWN_TICKS 60
static const uint32_t sv_covers[] = {
  0x401e5bf4u,   /* MachineListView (SRC twice) [measured] */
  0x401e36f0u,   /* TrackSelectionView (TRK held) [measured] */
  0x401d55dcu,   /* TempoMenuView (TEMPO) [measured] */
  0x401d6e18u,   /* PopupWindow [code] */
  0x401d6f84u,   /* TextWindow [code] */
  0x401e70d4u,   /* SampleListView [code] */
  0x40230d44u,   /* QuickPerformanceSelectionView [code] */
  VT_SCALEMENU,  /* 1038: ScaleMenuView (FUNC + PAGE) [measured] */
};
/* the stock views that use the trig keys and light them their own way in GRID REC, by class name [measured, rytm-emu: every
   key held, tapped and with FUNC, T1..T16's colours against the grid's; no other key changes them on the same track]. While
   one is on top the trig keys and their LEDs are stock's, not the host's steps (sv.pick) */
static const uint32_t sv_picks[] = {
  0x401cccccu,   /* BankSelectMenuView: a BANK tapped, the pattern (~3.5 s) */
  0x401d1e74u,   /* ScaleMenuView: FUNC + PAGE, the length */
  0x401d59e0u,   /* TrigMuteMenuView: FUNC + BANK_E */
  0x401ccbf8u,   /* AccentMenuView: FUNC + BANK_F */
  0x401d4828u,   /* SwingMenuView: FUNC + BANK_G */
  0x401cfe9cu,   /* ParamSlideMenuView: FUNC + BANK_H */
  0x40230d44u,   /* QuickPerformanceSelectionView: QPER held, the macros */
  0x401d2904u,   /* SoundBrowser: FUNC + LEVEL's push */
};
/* 1041 (hardware report on rui1040: the SRC view came seconds late in MUTE, CHRO and SCENE pad mode, never in PERF):
   each pad mode other than PLAY stacks its own view on top of SamplerLedView for as long as the mode lasts -
   QuickMuteMenuView (MUTE), ChromPadsView (CHRO), SceneSelectView (SCNE), PerformanceView (PERF) [measured, rytm-emu
   rui1041, 2B; the class names by typeinfo in the stock image]. They draw nothing over the SRC page: the stock SRC
   screen in each pad mode equals the PLAY mode's, 0.2 / 0.6 / 1.7 s after the mode key and with a pad held [measured,
   sv_emu.py padmode]. 1027d counted an unlisted one as a cover for its first 3 s (the late view) and PerformanceView
   (1027's PERF, then taken for a screen) as a cover always (never). They are skipped, as if not stacked. */
static const uint32_t sv_padviews[] = { 0x401e290cu, 0x401e10e4u, 0x401e2dacu, 0x401e2414u };
/* 1042: a stock overlay - a menu, a popup window, a browser, a prompt - by its class name (the vtable's typeinfo at
   vtable - 4, its name at typeinfo + 4: MAIN OS keeps RTTI [code: TempoMenuView 0x401d55dc -> "13TempoMenuView"]).
   Every class whose name ends in MenuView (but QuickMuteMenuView, the MUTE pad mode's view, 1041) or Window, and the
   browsers, managers, name editor and tap tempo. The probe of every stock key and FUNC + key the host's mask leaves to
   stock, with the page open [measured, rytm-emu rui1042, bk_emu.py popups]: TEMPO TempoMenuView, FUNC + TEMPO
   TapTempoView, FUNC + BANK PopupWindow (PTN: SEQUENTIAL), FUNC + REC / PLAY PopupWindow (COPY / CLEAR PATTERN), FUNC +
   FIX FixSetupMenuView, FUNC + RTRG MetronomeMenuView, FUNC + MUTE SoundMenuView, FUNC + PERF SongMenuView, FUNC + SCNE
   PatternMenuView (RELOAD / SAVE PATTERN), FUNC + CHRO TrackMenuView, FUNC + LEVEL's push SoundBrowser; each was drawn
   under the page, hidden, its keys the host's. The last answer is kept (one compare a tick). */
static const char *const ov_names[] = { "SoundBrowser", "KitBrowserView", "SongBrowserView", "NameView", "TapTempoView",
  "ProjectManager", "SoundManager", "SampleManager", "SongEditView", "SoundSlotListView", "SampleListView",
  "TwoColumnMenu", "SceneEditView", "PerformanceEditView" };
static uint32_t ov_vt, ov_is, ov_n, ov_list;   /* ov_list (1051): a stock list whose cursor UP moves (below) */
static int32_t ov_len(const char *x) { int32_t m = 0; while (x[m]) m++; return m; }
static int32_t ov_suffix(const char *s, int32_t n, const char *x) {
  int32_t m = ov_len(x), i;
  if (m > n) return 0;
  for (i = 0; i < m; ++i) if (s[n - m + i] != x[i]) return 0;
  return 1;
}
static int32_t overlay(uint32_t vt) {
  uint32_t ti, nm;
  const char *s;
  int32_t n = 0, j;
  if (vt == ov_vt) return (int32_t)ov_is;
  ov_vt = vt; ov_is = 0; ov_list = 0; ov_n++;
  if (vt < 0x40000404u || vt >= 0x402dc000u || (vt & 3)) return 0;
  ti = *(const uint32_t *)(vt - 4);
  if (ti < 0x40000400u || ti >= 0x402dc000u || (ti & 1)) return 0;
  nm = *(const uint32_t *)(ti + 4);
  if (nm < 0x40000400u || nm >= 0x402dc000u) return 0;
  s = (const char *)nm;
  while (*s >= '0' && *s <= '9') s++;
  while (n < 48 && s[n]) n++;
  if (n >= 48) return 0;
  /* 1051 (a hardware report on rui1049: UP held to scroll the machine list popped the host's map): a list view - the
     machine list (MachineListView, SRC twice) and every class ending in ListView or List - takes UP as its cursor and
     its held UP as stock's auto-repeat: no map there (up_cursor). Not an overlay for the page (the SRC view's covers
     keep their own rule, sv_covers). */
  ov_list = ov_suffix(s, n, "ListView") || ov_suffix(s, n, "List") || ov_suffix(s, n, "Browser");
  if (ov_suffix(s, n, "MenuView")) ov_is = !(n == 17 && ov_suffix(s, n, "QuickMuteMenuView"));
  else if (ov_suffix(s, n, "Window")) ov_is = 1;
  else
    for (j = 0; j < (int32_t)(sizeof ov_names / sizeof ov_names[0]); ++j)
      if (ov_len(ov_names[j]) == n && ov_suffix(s, n, ov_names[j])) ov_is = 1;
  return (int32_t)ov_is;
}
/* lp (0.6.0): SIDECAR LFO 1 and 2, pages 2 and 3 of the stock LFO key (design.md "lp"). Two pages with no knobs on
   core-ar2's routes (mod.toml [elek] contribute: core_pages, and core_view_pages for the voice tracks' LFO view and the
   FX track's): the page key's cycle (core_cycle) steps to them while lp_shown answers 1, which is only while the port
   is up and the host has said it draws them (4A 7E, flags bit 1; lp_ok). While one is the view's page, lp_tick opens the
   host's page over it (the 30 with page byte 0x30 + t for LFO 1, 0x40 + t for LFO 2; t 0..11 the track, 12 the FX
   track), re-aims it at a track or page change, and closes it when the view's page is stock's again or the view left. */
#define LP_PAGE1 15                    /* page ids: stock has 0..11, 0029 12..14 */
#define LP_PAGE2 16
#define LF2P_PAGE 17                   /* lf2p: LFO 2's page, the LFO key's page 2 (at the end) */
static const char n_lp1[] = "SIDECAR LFO 1", n_lp2[] = "SIDECAR LFO 2";
const struct core_page lp_pages[2] = { {LP_PAGE1, n_lp1, {0, 0, 0, 0, 0, 0, 0, 0}}, {LP_PAGE2, n_lp2, {0, 0, 0, 0, 0, 0, 0, 0}} };
static int32_t lp_shown(void *view);
const struct core_view_page lp_vp[4] = { {CORE_VIEW_LFO, LP_PAGE1, lp_shown}, {CORE_VIEW_LFO, LP_PAGE2, lp_shown},
                                         {CORE_VIEW_FX_LFO, LP_PAGE1, lp_shown}, {CORE_VIEW_FX_LFO, LP_PAGE2, lp_shown} };
static struct {
  uint8_t open, byte, jump, k;         /* the page mode is these pages'; the 30's page byte last sent; (unused: UP + LFO's
                                          jump to SIDECAR LFO 1 went, kept for the tests' offsets); the view's page now (0
                                          stock's, 1, 2) */
  void *view;                          /* the LFO view in the view list this tick (0: the LFO page is not the screen) */
  void *last;                          /* the LFO view left on one of our pages (put back to stock's when it leaves the screen) */
  uint32_t idx, pid;                   /* the view's page index (+140) and that page's id, after the tick */
  uint32_t enters, aims, leaves, resets, jumps, gone;   /* tests: 30s that opened / re-aimed / closed; indexes put back; (unused:
                                          UP + LFO jumps); closes not ours */
  uint8_t drop, pad_[3];               /* another host page took the screen: lp_tick puts the view back on stock's page */
  uint32_t drops;                      /* tests: those */
} lp __attribute__((section(".bss"), aligned(4)));
/* another host page asked while ours is open - a 30 with another page byte (TRK + TRIG's SEQ page, UP + FX / AMP / FLTR,
   TRK + LFO's page 1, UP + YES's SIDECAR, POLY CONFIG) or UP + T1..T14's page request: ours is dropped. lp_tick puts the
   view back on the Rytm's own LFO page under the new page; nothing re-aims it, key_owner's page-key rule is off again
   (the new page's mask decides), and leaving the LFO view no longer closes the new page. */
static void lp_other(uint8_t page) {
  if (lp.open && page != lp.byte) { lp.open = 0; lp.drop = 1; lp.drops++; }
}
/* the page view of the LFO key: a class whose name ends in PageView (the voice tracks' SoundPageView, the FX track's
   ParameterPageView [measured, rytm-emu lp probe: 13SoundPageView 0x401e3574, 17ParameterPageView 0x401cc370 on 1.74])
   whose key (+136) is LFO's. FLTR and AMP are SoundPageViews too, with their own keys there. */
static int32_t lp_is_view(const uint32_t *v) {
  uint32_t vt = v[0], ti, nm;
  const char *s;
  int32_t n = 0;
  if (vt < 0x40000404u || vt >= 0x402dc000u || (vt & 3)) return 0;
  ti = *(const uint32_t *)(vt - 4);
  if (ti < 0x40000400u || ti >= 0x402dc000u || (ti & 3)) return 0;   /* (a word read at ti + 4 below: 4-aligned) */
  nm = *(const uint32_t *)(ti + 4);
  if (nm < 0x40000400u || nm >= 0x402dc000u) return 0;
  s = (const char *)nm;
  while (*s >= '0' && *s <= '9') s++;
  while (n < 48 && s[n]) n++;
  if (n >= 48 || !ov_suffix(s, n, "PageView")) return 0;
  return v[136 / 4] == K_LFO;
}
/* the host is there for the pages: the port up and its claim no older than 6 s (it repeats the claim every 2 s; a host
   that hangs with the port up would else leave the LFO key stepping to a page nobody draws) */
#define LP_CLAIM_TICKS 120
static int32_t lp_ok(void) { return st.port_ticks && lp_claim && (uint32_t)(st.ticks - lp_claim_at) < LP_CLAIM_TICKS; }
static int32_t lp_shown(void *view) {
  (void)view;
  return lp_ok();
}
/* 1051: UP is a stock cursor on this view (a menu, a window, a browser, a list): a held UP is stock's auto-repeat, no map */
static int32_t up_cursor(uint32_t vt) { return overlay(vt) || (int32_t)ov_list; }
/* 1: a stock view has the trig keys now: a BANK key held (PatternSelectionView +0x7f), or one of sv_picks is the top view
   (a pad mode's view over it does not count) */
static uint32_t pick_view(void *ctrl) {
  const uint8_t *c = (const uint8_t *)ctrl;
  const uint32_t *n = *(const uint32_t *const *)(c + 28);
  uint32_t top = 0;
  int32_t k, j;
  for (k = 0; k < 16 && n && (const uint8_t *)n != c + 20; ++k, n = (const uint32_t *)n[0]) {
    const uint32_t *v = (const uint32_t *)n[2];
    if (!v) return 0;
    if (v[0] == VT_PATSEL && ((const uint8_t *)v)[0x7f]) return 1;
    for (j = 0; j < (int32_t)(sizeof sv_padviews / 4) && sv_padviews[j] != v[0]; ++j) ;
    if (j == (int32_t)(sizeof sv_padviews / 4)) top = v[0];
  }
  for (j = 0; j < (int32_t)(sizeof sv_picks / 4); ++j)
    if (sv_picks[j] == top) return 1;
  return 0;
}
static int32_t sv_page(void *ctrl) {
  const uint8_t *c = (const uint8_t *)ctrl;
  const uint32_t *n = *(const uint32_t *const *)(c + 28);
  const uint32_t *top = 0;
  uint32_t last = 0;
  int32_t k, j, found = 0, cov = 0, after = 0, unknown = 0;
  sv.view = 0;
  sv.smpl = 0;
  sv.spage = 0;
  sv.pick = pick_view(ctrl);
  lp.view = 0;
  sv.smpl_cov = 1;                     /* until the walk below says the page is the plain screen */
  for (k = 0; k < 16 && n && (const uint8_t *)n != c + 20; ++k) {
    const uint32_t *v = (const uint32_t *)n[2];
    if (!v) return 0;
    if (after) {                       /* 1041: a pad mode's view: not a cover, not the top */
      for (j = 0; j < (int32_t)(sizeof sv_padviews / 4) && sv_padviews[j] != v[0]; ++j) ;
      if (j < (int32_t)(sizeof sv_padviews / 4)) { n = (const uint32_t *)n[0]; continue; }
    }
    last = v[0];
    top = v;
    if (lp_is_view(v)) lp.view = (void *)v;   /* lp (0.6.0): the LFO key's page view */
    if (last == VT_SYNTHPAGE) { found = 1; sv.view = (void *)v; }
    if (last == VT_SAMPLEPAGE) { found |= 2; sv.smpl = (void *)v; }   /* 1045: the SMPL page */
    if (last == VT_PATSEL && ((const uint8_t *)v)[0x7f]) cov = 1;   /* a BANK key held (not +0x84: above) */
    if (after) {
      for (j = 0; j < (int32_t)(sizeof sv_covers / 4) && sv_covers[j] != last; ++j) ;
      if (j < (int32_t)(sizeof sv_covers / 4) || overlay(last)) cov = 1; else unknown = 1;   /* 1042: any overlay */
    }
    if (last == VT_SAMPLELED) after = 1;
    n = (const uint32_t *)n[0];
  }
  if (top != sv.top || last != sv.top_vt) { sv.top = top; sv.top_vt = last; sv.top_age = 0; }
  else if (sv.top_age < 0xffff) sv.top_age++;
  sv.nviews = (uint32_t)k;
  if (!found || k == 16 || !n) { sv.view = 0; return 0; }
  if (!after) cov = 1;                 /* SamplerLedView gone: not the plain SRC screen */
  if (unknown && last != VT_SAMPLELED && sv.top_age < UNKNOWN_TICKS) cov = 1;
  sv.smpl_cov = (uint32_t)cov;
  if (!(found & 1)) { sv.view = 0; sv.spage = cov ? 2 : 1; return 0; }   /* the SMPL page, not the view (TBLB: sv.spage) */
  return cov ? 2 : 1;
}

static uint16_t sv_word(int32_t t, int32_t i, int32_t lock) {
  const volatile uint8_t *w = KWORD(t, i);   /* P1..P16 contiguous: 0021's knob word 9 + i at sound + 18 + 2 i */
  int32_t knob = i;
  if (MACHINE_OF(t) == SA_M && i < 8) return 0;   /* 0.5.0: SAMPLER has no P1..P8: 0 in the 2A, as in its 03 / 04 */
  if (MACHINE_OF(t) == DSPS_M) knob = i == DSPS_P ? 0 : i == 0 ? 8 : i;   /* 7h: knob A is SMP (P11); ENG (P1) on the SMPL page */
  else if (MACHINE_OF(t) == SA_M) knob = i == DSPS_P ? 0 : i == 12 ? 1 : i == 13 ? 2 : i == 11 ? 3 : i == 8 ? 4 : i == 9 ? 5 : i > 13 ? i - 8 : 8;
                                    /* 0.5.0: SAMPLER's SRC page (registry's row): SMP STRT END PLAY / TUNE FINE LOOP LEV =
                                       P11 P13 P14 P12 / P9 P10 P15 P16; P1..P8 none. The P is the word (17..24), not the knob */
  if (knob < 8 && sv.view) {           /* the page's own value (8.8, as the kit word) */
    const uint32_t *vt = *(const uint32_t *const *)sv.view;
    int32_t id = ((pv_id_fn)vt[0x9c / 4])(sv.view, knob);
    if (id > 0) {
      int32_t v = -1, lk = 0;
      if (lock >= 0) {                 /* 1027e: the held step's lock (the page's parameter set, vtable +160 / its +0x3c, as
                                          0029's sfu_get); page_get_value's own third argument is a sound, not a step */
        void **set = ((void **(*)(void *, int32_t))vt[160 / 4])(sv.view, -1);
        if (set) v = ((int32_t (*)(void *, int32_t, int32_t))((const uint32_t *)*set)[0x3c / 4])(set, id, lock);
        lk = v >= 0;
      }
      if (v < 0) v = ((pv_get_fn)vt[0x54 / 4])(sv.view, id, -1);
      if (XBOX[0] == 0x58535450u) {    /* 0021's list knob: 0029's wrapper answers the step index, not the word */
        int32_t m = ((int32_t (*)(int32_t))XBOX[1])(id), md = m >> 8, n = m & 0xff, k = (v >> 8) & 0xff, kv = w[0] & 0x7f;
        if (md >= 1 && md <= 3 && n > 0) {
          if (!lk && (md == 1 ? kv * n / 128 : kv) == k) return (uint16_t)(kv << 7 | (w[1] >> 1));   /* the word, exact
                                          (not for a lock: the word is the sound's, a banked lock's bank its own, 1027e) */
          {                                                                                  /* the step's stored value */
            int32_t f = md == 3 ? (v & 0xe0) >> 1 : 0;   /* 1038: a banked knob's value keeps its bank (0029 bit 11) */
            v = md == 1 ? (128 * k + n - 1) / n : k;
            return (uint16_t)((v > 127 ? 127 : v) << 7 | f);
          }
        }
      }
      return (uint16_t)(((v >> 8) & 0x7f) << 7 | ((v & 0xff) >> 1));
    }
  }
  return (uint16_t)((w[0] & 0x7f) << 7 | (w[1] >> 1));
}

static int32_t sv_held_step(void);
static void sv_tick(void *ctrl, uint32_t r) {
  int32_t t = SEL_TRACK, pg = sv_page(ctrl), on;
  uint8_t m = 0;
  if (sv.smpl) {                       /* 0.5.2 (F9): never the stock waveform sub-page on a Sidecar machine's track */
    uint32_t *v = (uint32_t *)sv.smpl;
    sv.smpl_seen++;
    if (!sv.smpl_cov && v[0x8c / 4] && t <= 11 && mr_vb(t, MACHINE_OF(t)) != 0x7f) {   /* index 1: SMPL WAVEFORM, the muted sound's own sample */
      ((int32_t (*)(void *, int32_t))((const uint32_t *)v[0])[0x60 / 4])(v, 0);   /* the view's set_page_index(0): store + refresh */
      *((volatile uint8_t *)ctrl + 0x20) = 1;
      sv.smpl_fix++;
    }
    sv.smpl_idx = v[0x8c / 4];
  }
  if (!pg && ls_smpl == (uint32_t)t + 1 && sv.spage) pg = sv.spage;   /* TBLB: P13's list over WAVETABLE's SMPL page */
  if (t > 11) pg = 0;
  if (pg) m = MACHINE_OF(t);
  on = pg && mr_vb(t, m) != 0x7f;
  if (on && (!sv.on || sv.track != t || sv.mach != m)) {
    sv.on = 1; sv.track = (uint8_t)t; sv.mach = m;
    sv.base = commits;
    sv.pend29 = 1; sv.p_track = (uint8_t)t; sv.p_on = 1; sv.vals_all = 1;
    sv.starts++;
  } else if (!on && sv.on) {
    sv.on = 0;
    sv.pend29 = 1; sv.p_track = sv.track; sv.p_on = 0;
    sv.ends++;
  }
  sv.covered = pg == 2;
  sv.lock = sv.on && pg == 1 ? sv_held_step() : -1;   /* 1027e */
  if (r != sv.rx_seen) sv.idle = 0; else if (sv.idle < 0xffff) sv.idle++;
  sv.rx_seen = r;
  sv.show = sv.on && !sv.covered && commits != sv.base && sv.idle < TIMEOUT_TICKS && !st.active && !st.splash_on;
  {                                    /* 1027d: 2B's state byte; owed on a change, and each second on the SRC page */
    uint8_t d = (uint8_t)(sv.on | sv.covered << 1 | (commits != sv.base) << 2 | (sv.idle >= TIMEOUT_TICKS) << 3 |
                          (st.active ? 1 : 0) << 4 | (st.splash_on ? 1 : 0) << 5 | sv.show << 6);
    if (d != sv.diag_sent || sv.top_vt != sv.diag_vt_sent_w || (pg && (int32_t)(st.ticks - sv.diag_tick) >= 20)) sv.diag_owed = 1;
    sv.diag = d;
  }
  if (sv.show != sv.was_show) {        /* in or out: the views redraw (stock's, then ours over them) */
    if (sv.show) { sv.shows++; st.shown = 0xffffffffu; st.need_comp = 1; } else if (sv.covered) sv.covers++;
    sv.was_show = sv.show;
    *((volatile uint8_t *)ctrl + 0x20) = 1;
  }
}

/* 0.5.2 (F9): the page key's cycle. Since the core-ar2 port core-ar2's core_cycle (0x4003ab86) steps the page key and asks each
   page's shown: this core_view_pages entry (mod.toml [elek] contribute) gives the SAMPLE view's stock page 5 (SMPL
   WAVEFORM) a shown that answers 0 on a Sidecar machine's track, so the index stays 0 there and core pushes SAMPLE to the
   header; the second SMPL press does nothing, no frame of SMPL WAVEFORM. Everywhere else the stock cycle. (Until the core-ar2 port: the
   detour smpl_cycle_det at that site made d1 0, and 0029's title detour pushed the header.) */
uint32_t smpl_hold(const uint32_t *view) {
  int32_t t = SEL_TRACK;
  return view[0] == VT_SAMPLEPAGE && t <= 11 && mr_vb(t, MACHINE_OF(t)) != 0x7f;
}
static int32_t smpl_shown(void *view) { return !smpl_hold((const uint32_t *)view); }
const struct core_view_page smpl_view_page = {CORE_VIEW_SAMPLE, 5, smpl_shown};   /* page 5: SMPL WAVEFORM */

int32_t cu_steps(int32_t r);
int32_t cu_mi_settling(int32_t t);
/* behind the 33s: the 29, then the values (nothing waits: what does not go now goes at a later tick) */
static void sv_flush(void) {
  uint8_t b[9 + 32 + 1];               /* header 9, 16 values, F7 */
  uint16_t cur[16];
  int32_t i, lo = 16, hi = -1, k = 0;
  if (sv.pend29) {
    uint8_t m[10] = {0xf0, 0x7d, 0x52, 0x54, 0x29, 0x01, sv.p_track, sv.p_on, 0xf7};
    if (!send(m, 9)) return;
    sv.pend29 = 0;
    sv.s29++;
  }
  if (sv.diag_owed) {                  /* 1027d: F0 7D 52 54 2B 01 <state> <views> <vt 5 x 7 bits, MSB first> <age> F7 */
    uint32_t v = sv.top_vt;
    uint8_t m[14] = {0xf0, 0x7d, 0x52, 0x54, 0x2b, 0x01, sv.diag, (uint8_t)(sv.nviews & 0x7f),
                     (uint8_t)(v >> 28 & 0x0f), (uint8_t)(v >> 21 & 0x7f), (uint8_t)(v >> 14 & 0x7f),
                     (uint8_t)(v >> 7 & 0x7f), (uint8_t)(v & 0x7f), (uint8_t)(sv.top_age > 127 ? 127 : sv.top_age)};
    uint8_t e[15];
    for (i = 0; i < 14; ++i) e[i] = m[i];
    e[14] = 0xf7;
    if (!send(e, 15)) return;
    sv.diag_owed = 0; sv.diag_sent = sv.diag; sv.diag_vt_sent_w = v; sv.diag_tick = st.ticks; sv.d2b++;
  }
  if (!sv.on) return;
  if (cu_steps(-1 - (int32_t)sv.track)) return;   /* 7o: MIDI being set up: the old machine's words are no CCs (the host feeds a 2A to the machine) */
  if (sv.lock != sv.lock_sent) sv.vals_all = 1;   /* 1027e: a step held, another, or let go: all 16, flagged as they are */
  for (i = 0; i < 16; ++i) {
    cur[i] = sv_word(sv.track, i, sv.lock);
    if (sv.vals_all || cur[i] != sv.val[i]) { if (i < lo) lo = i; hi = i; }
    /* ... and the kit's words lag the live ones cu_defs_tick wrote (kit_param_changed's drain: 300-350 ms [measured, us_ui.json]): page 2's are all 0 by then */
    if (i >= 8 && cur[i] && cu_mi_settling(sv.track)) return;
  }
  if (sv.vals_all) { lo = 0; hi = 15; }
  if (hi < 0) return;
  b[k++] = 0xf0; b[k++] = 0x7d; b[k++] = 0x52; b[k++] = 0x54; b[k++] = 0x2a; b[k++] = 0x01;
  b[k++] = (uint8_t)(sv.track | (sv.lock >= 0 ? 0x40 : 0)); b[k++] = (uint8_t)lo; b[k++] = (uint8_t)(hi - lo + 1);
  for (i = lo; i <= hi; ++i) { b[k++] = (uint8_t)(cur[i] >> 7); b[k++] = (uint8_t)(cur[i] & 0x7f); }
  b[k++] = 0xf7;
  if (!send(b, k)) return;
  for (i = lo; i <= hi; ++i) sv.val[i] = cur[i];
  sv.vals_all = 0;
  sv.s2a++;
  if (sv.lock >= 0) sv.s2al++;
  sv.lock_sent = sv.lock;
}

static void led_restore(void);

/* fix round 1 (0029, review M2): 0029's page key (SRC / SMPL's further press on a user effect's SEND FX page) must not page
   the stock page hidden under this page or its splash, so it is told: sfu_p's ovl word (0x47C071F0, the claim 0029 zeroes
   in its first tick; 0029's mailbox magic 'SFXU' is set after that zeroing, so the write waits for it). Nonzero while the
   page or the splash is the screen; written at every change of either. */
extern uint8_t sfu_p[];       /* 0029's page state (its .bss): ovl is at + 4704, which 0029's sfu.c asserts */
#define SFU_OVL (sfu_p + 4704)
static void ovl_pub(void) {
  if (*(volatile uint32_t *)0x401b9e54u == 0x53465855u) *(volatile uint32_t *)SFU_OVL = st.active | st.splash_on;
}

static void enter(void *ctrl, uint8_t reason, uint8_t page) {
  int32_t i;
  if (st.active || !st.init) return;   /* (big-ram: the page draws from buffers the first tick zeroes) */
  if (st.splash_on) { st.splash_on = 0; st.splash_why = S_OPEN; }
  st.active = 1;
  ovl_pub();
  st.idle = 0;
  st.enter_commits = commits;
  st.shown = 0xffffffffu;
  st.enters++;
  for (i = 0; i < NENC; ++i) st.acc[i] = 0;
  for (i = 0; i < NBIND; ++i) st.echo_until[i] = 0;
  st.kq_n = 0;
  report_mode(1, reason, page);
  /* 1026: the LEDs stay stock's until a 34 sent after this open (1032: led_own, unless seq mode had them) */
  mr.all = 1;                          /* 1025: the machines' snapshot after the 30 */
  mr.kit_owed = 1;                     /* 1026: and the kit (3B) after it */
  ar.owed = 0xfff;                     /* 7ae: and every sound's arpeggiator code */
  *((volatile uint8_t *)ctrl + 0x20) = 1;
}

static void splash_end(void *ctrl, uint32_t why) {
  if (!st.splash_on) return;
  st.splash_on = 0;
  ovl_pub();
  st.splash_why = why;
  *((volatile uint8_t *)ctrl + 0x20) = 1;     /* the stock views redraw, as after leaving */
}

static void leave(void *ctrl, uint8_t reason) {
  if (!st.active) return;
  st.active = 0;
  ovl_pub();
  st.leaves++;
  st.seq_view = 0;                     /* 1036 */
  st.aside = 0;                        /* 1038 */
  st.kq_n = 0;
  if (nk.no_def) {                     /* 1052d (round 5, L7): a NO kept back: its release eaten (no back on a page */
    nk.no_def = 0;                     /* opened again before it) */
    CLR(st.our_down, K_NO);
    SET(st.eat, K_NO);
  }
  {                                    /* (the keys owed to the page go with its queue) */
    int32_t i;
    for (i = 0; i < 8; ++i) kq_owed[i] = kq_nodown[i] = 0;
    kq_owes = 0;
  }
  report_mode(0, reason, 0);
  sv.base = commits;                   /* 1027: the SRC view shows stock until the host commits again */
  if (!sq.mode) {                      /* 1026: the LEDs back to stock's (the tick retries a busy lock); 1032: not in seq mode */
    st.led_want = 0;
    led_restore();
  }
  *((volatile uint8_t *)ctrl + 0x20) = 1;     /* the stock views redraw; the diff repaints what differs */
}

/* lp (0.6.0): the tick's rule for SIDECAR LFO 1 / 2 (after sv_tick: sv_page has walked the view list, lp.view).
   - Another host page took over (lp.drop, lp_other): the view, still on one of our pages under it, back to stock's page.
   - The view on one of our pages without the port or the host's claim: back to stock's page (its own setter, vtable
     +0x60: store and refresh, as the SMPL page's normaliser), so the LFO key is stock's one page again.
   - A view left on one of our pages or on LFO 2's (lf2p) that is no longer the screen (another page key, another
     track's LFO view): its index back to 0 (a plain store: nothing of it is drawn; only while it still reads as that view on our page), so the
     LFO key always starts on the Rytm's own LFO.
   - The page mode opened here and closed by someone else (the host's 1 s timeout, the host's own close): stock's page.
   - On one of our pages: the host's page opened (30, page byte 0x30 + t / 0x40 + t), or re-aimed when the byte changed
     or another host page had the screen; off them: the page we opened closed (stock's screen is already right: stock
     handled the key). A pop-up over the page is the page mode's own business (aside, 1042): nothing here. */
static void lp_set(void *ctrl, uint32_t *v, int32_t i) {
  ((int32_t (*)(void *, int32_t))((const uint32_t *)v[0])[0x60 / 4])(v, i);
  *((volatile uint8_t *)ctrl + 0x20) = 1;
}
static uint32_t lp_pid(const uint32_t *v) {
  uint32_t n = (v[128 / 4] - v[124 / 4]) / 4, i = v[140 / 4];
  return i < n ? ((const uint32_t *)v[124 / 4])[i] : 0;
}
static void lp_tick(void *ctrl) {
  uint32_t *v = (uint32_t *)lp.view;
  int32_t ok = lp_ok(), k = 0, t = SEL_TRACK;
  if (lp.last && lp.last != (void *)v) {
    /* (the view is not in the list any more: before the store, it must still be the LFO key's page view on one of our
       pages - should stock ever free a page view, nothing is written into what took its place) */
    uint32_t *o = (uint32_t *)lp.last, op = lp_is_view(o) ? lp_pid(o) : 0;
    if (op == LP_PAGE1 || op == LP_PAGE2 || op == LF2P_PAGE) { o[140 / 4] = 0; lp.resets++; }
    lp.last = 0;
  }
  if (v) {
    uint32_t pid = lp_pid(v);
    if (lp.drop && (pid == LP_PAGE1 || pid == LP_PAGE2)) {   /* another host page has the screen: ours is not under it */
      lp_set(ctrl, v, 0);
      lp.resets++;
      pid = lp_pid(v);
    }
    k = lp.drop ? 0 : pid == LP_PAGE1 ? 1 : pid == LP_PAGE2 ? 2 : 0;
    if (k && (!ok || (lp.open && !st.active))) {   /* no host for the page, or the page mode ended without us */
      if (lp.open && !st.active) lp.gone++;
      lp_set(ctrl, v, 0);
      lp.resets++;
      k = 0;
    }
    lp.last = k || lp_pid(v) == LF2P_PAGE ? (void *)v : 0;   /* (LFO 2's page: stock's drawing, no host page; left, it
                                                                 goes back to stock's page as ours do) */
    lp.idx = v[140 / 4];
    lp.pid = lp_pid(v);
  } else {
    lp.idx = lp.pid = 0;
  }
  lp.drop = 0;
  if (!st.active) lp.open = 0;
  lp.k = (uint8_t)k;
  if (k) {
    uint8_t b = (uint8_t)((k == 1 ? 0x30 : 0x40) + (t > 12 ? 12 : t));
    if (!st.active) {
      enter(ctrl, R_USER, b);
      if (st.active) { lp.open = 1; lp.byte = b; lp.enters++; }
    } else if (!lp.open || lp.byte != b) {
      lp.open = 1; lp.byte = b; lp.aims++;
      report_mode(1, R_USER, b);       /* (after the byte: report_mode's lp_other sees our own page) */
    }
  } else if (lp.open) {
    lp.open = 0;
    lp.leaves++;
    leave(ctrl, R_USER);
  }
}

/* ---- host -> Rytm (MIDI task, through 0022's router) --------------------------------------------- */
static int32_t unpack_rect(const uint8_t *p, int32_t n, int32_t c0, int32_t p0, int32_t nc, int32_t np) {
  int32_t left = nc * 8 * np, pg = 0;
  uint8_t *col = staging + c0 * 64 + p0;    /* byte = page + 8 x column, column = 8 c0 + .. */
  if (n != left + (left + 6) / 7) return 0;  /* exactly the packed size */
  while (left > 0) {
    int32_t g = left < 7 ? left : 7;
    uint32_t hi = *p++;
    left -= g;
    while (g-- > 0) {
      col[pg] = (uint8_t)(*p++ | (hi & 1) << 7);
      hi >>= 1;
      if (++pg == np) { pg = 0; col += 8; }
    }
  }
  return 1;
}

/* 7o: the Rytm's DIN OUT. 0x4008575e(len, data, port) is the OS's port switch: 3 DIN only [code: the OS's note-on calls it, port 1 = GLOBAL's
   setting; 3 goes to the DIN sender 0x40001dea alone, without the USB mutex; it returns at once while MIDI is not up (0x419f28a8)]. The
   sender's 4 KB DMA ring masks interrupts while it writes and spins while full: DIN_FREE is that wait's own sum, read only. */
#define DIN_SEND(n, m, port) ((void (*)(int32_t, const uint8_t *, int32_t))0x4008575eu)((n), (m), (port))
#define DIN_PENDING (*(const volatile uint32_t *)0x413da678u)
static int32_t DIN_FREE(void) {
  uint32_t used = *(const volatile uint32_t *)0x413da670u - *(const volatile uint32_t *)0x413da67cu;
  used += (uint32_t)*(const volatile uint16_t *)0xfc0454b4u - (uint32_t)*(const volatile uint16_t *)0xfc0454bcu;
  return 4096 - (int32_t)(used & 4095u);
}
static uint32_t din_sent, din_drop;

static void qp_cmd(const uint8_t *b, int32_t n);
/* 3A <b> 0: bit 0 of b: and out of GRID REC (NO on the SEQ page); a plain close after it does not take that back */
__attribute__((noinline)) static void host_shut(uint32_t b) {
  uint8_t c = (uint8_t)(1 + (b & 1));
  if (host_close < c) host_close = c;
}
static int32_t sysex_body(const uint8_t *d, int32_t len) {
  int32_t n = len - 7;               /* bytes between <ver> and F7 */
  const uint8_t *b = d + 6;
  if (len < 7 || d[5] != 1 || d[len - 1] != 0xf7) { rx_bad++; return 1; }
  switch (d[4]) {
  case 0x38:
    if (n < 5 || b[1] > 15 || b[2] > 7 || b[3] < 1 || b[4] < 1 || b[1] + b[3] > 16 || b[2] + b[4] > 8 ||
        !unpack_rect(b + 5, n - 5, b[1], b[2], b[3], b[4])) { rx_bad++; st_valid = 0; return 1; }
    st_seq = b[0];
    st_valid = 1;
    break;
  case 0x39:
    if (n < 1) { rx_bad++; return 1; }
    if (st_valid && b[0] == st_seq) {
      /* the barriers keep the plain stores to shadow / txt_sh between the two increments even if copy32 is ever
         inlined (today the call itself is the barrier); ColdFire is one core, so a compiler barrier is enough */
      sh_seq++;
      __asm__ volatile("" ::: "memory");
      copy32((uint32_t *)shadow, (const volatile uint32_t *)staging, 256);
      copy32((uint32_t *)txt_sh, (const volatile uint32_t *)txt_st, sizeof txt_sh / 4);
      __asm__ volatile("" ::: "memory");
      sh_seq++;
      commits++;
      t_commit = TIMER;
    }
    st_valid = 0;
    break;
  case 0x3a:
    if (n < 2) { rx_bad++; return 1; }
    if (b[1]) host_open = 1;
    else host_shut(b[0]);
    break;
  case 0x3c:     /* keepalive; 0.5.2: flags bit 0 (b[0]) asks for the hello again (caps2 bit 4). An older mod reads no payload. */
    if (n >= 1 && (b[0] & 1)) host_rehello++;
    break;
  case 0x5a:     /* 0.5.0: <op> ...: the host command (qp_cmd, below), answered 2D 01 10 <op> <status> */
    qp_cmd(b, n);
    break;
  case 0x4a:     /* 1040: <track 0..11> <browse 0/1>: the host's file browser over the bank list (YES / NO its own while 1) */
    if (n == 2 && b[0] == 0x7f && b[1] <= 1) { ls_host_presets = b[1]; break; }
    if (n == 2 && b[0] == 0x7d && b[1] <= 1) { ls_host_p13 = b[1]; break; }   /* TBLB: the host draws the P13 list */
    if (n >= 2 && b[0] == 0x7e) { fk_claim = b[1] & 1; lp_claim = (b[1] >> 1) & 1; lp_claim_at = st.ticks; break; }   /* fk (0.5.0): the host's key claims (bits 1..6 and any later
                                                                     bytes for later claims: read the first only) */
    if (n != 2 || b[0] > 11 || b[1] > 1) { rx_bad++; return 1; }
    ls_in_v = (uint32_t)b[0] << 8 | b[1];
    ls_in_gen++;
    break;
  case 0x28: {   /* 1030: <track> <root> <CHD> <INV> <SPR> <VOI>: the chord write-back (the UI task applies it) */
    int32_t i;
    if (n != 6) { rx_bad++; return 1; }
    for (i = 0; i < 6; ++i)
      if (b[i] > 0x7f) { rx_bad++; return 1; }
    pc_seq++;
    for (i = 0; i < 6; ++i) pc_req[i] = b[i];
    pc_seq++;
    break;
  }
  case 0x34: {   /* 1026: <mode> [<c1> .. <c16>]: the trig keys' LEDs (taken by the UI task at its next tick) */
    int32_t i;
    if (n < 1 || b[0] > 1 || (b[0] == 1 && n != 17)) { rx_bad++; return 1; }
    for (i = 0; b[0] == 1 && i < 16; ++i)
      if (b[1 + i] >= LED_NCOL) { rx_bad++; return 1; }
    led_gen++;
    led_req_mode = b[0];
    for (i = 0; b[0] == 1 && i < 16; ++i) led_req[i] = b[1 + i];
    led_gen++;
    break;
  }
  case 0x2e: {   /* 1032: <mask lo7> <mask hi5> <flags> [<clock lo7> <clock hi5> [<pin lo7> <pin hi5>]]: the seq tracks
                    (taken by the UI task at its next tick); 1033: the pin mask (more tracks pinned: the host's poly ones) */
    int32_t i;
    if ((n != 3 && n != 5 && n != 7) || b[1] > 0x1f || (n >= 5 && b[4] > 0x1f) || (n == 7 && b[6] > 0x1f)) {
      rx_bad++;
      return 1;
    }
    sq_gen++;
    for (i = 0; i < 7; ++i) sq_req[i] = i < n ? b[i] & 0x7f : 0;
    sq_gen++;
    break;
  }
  case 0x46:     /* 1033: <silent lo7> <silent hi5>: the pinned tracks on which nothing of the host's sounds (VCA closed) */
    if (n != 2 || b[1] > 0x1f) { rx_bad++; return 1; }
    pin.silent = ((uint32_t)b[0] | (uint32_t)b[1] << 7) & 0xfffu;
    pin.silents++;
    break;
  case 0x47: {   /* 1036: <list> <replace> <total> [<bank>] {<slot> <13 name bytes>} x 0..8: the source lists' names
                    (list 0 GRANULAR SRC, 1 WAVETABLE TBL, 2 MULTISAMPLE INST), the value texts of those knobs (cu_text);
                    1038: the bank byte (0..7; without it bank A): one bank's names per list, another bank's replace them */
    int32_t i, j, l, h0 = (n - 3) % 14 == 0 ? 3 : 4;   /* 1038: a bank byte after total (4 + 14 k), else bank A */
    if (n < 3 || b[0] >= NM_LISTS || b[1] > 1 || ((n - 3) % 14 && (n - 4) % 14) || (h0 == 4 && b[3] > 7)) {
      ux.nm_bad++; rx_bad++; return 1;
    }
    l = b[0];
    if (b[1] || ux.nm_bank[l] != (h0 == 4 ? b[3] : 0))
      for (i = 0; i < 128; ++i) ux.nm[l][i][0] = 0;
    ux.nm_bank[l] = h0 == 4 ? b[3] : 0;
    ux.nm_total[l] = b[2] & 0x7f;
    for (i = h0; i + 14 <= n; i += 14) {
      char *o;
      if (b[i] > 127) continue;
      o = ux.nm[l][b[i]];
      for (j = 0; j < NM_LEN - 1 && b[i + 1 + j] >= 0x20 && b[i + 1 + j] < 0x7f; ++j) o[j] = (char)b[i + 1 + j];
      o[j] = 0;
    }
    ux.nm_msgs++;
    break;
  }
  case 0x4f: {   /* 7o, the MIDI machine's DIN destination: <status & 7F> <d1> [<d2>]: one channel message on the Rytm's MIDI OUT */
    uint8_t m[3];
    int32_t two = (b[0] & 0x60) == 0x40 && n >= 1;   /* C0..DF: 2 bytes */
    if (n != (two ? 2 : 3) || b[0] > 0x6f) { rx_bad++; return 1; }
    m[0] = b[0] | 0x80; m[1] = b[1]; m[2] = two ? 0 : b[2];
    /* the OS's sender would spin on a full ring, in the MIDI task: dropped short of it. Values leave the ring's last 1536 B to notes, note-ons the last
       512 to note-offs, so a slow or stuck port sheds in that order */
    if (DIN_FREE() < (int32_t)DIN_PENDING + n + ((b[0] & 0x70) == 0x10 && !two && b[2] ? 512 : (b[0] & 0x70) < 0x20 ? 8 : 1536)) din_drop++;
    else { DIN_SEND(n, m, 3); din_sent++; }
    break;
  }
  case 0x45:     /* 7ae: <track 0..11> <code & 7F> <code >> 7>: arp_tick writes it */
    if (n != 3 || b[0] > 11 || b[1] > 0x7f || b[2] > 7) { rx_bad++; return 1; }
    ar.wk[b[0]] = (uint8_t)(ACTIVE_KIT & 127u);
    ar.wr[b[0]] = (uint16_t)(0x8000u | b[2] << 7 | b[1]);
    break;
  case 0x48: {   /* 1036: <track 0..11> <param 0..15> <value 0..127> [<fraction 0..127> [<flags>]]: P(param + 1) of the
                    track's sound set as a knob turn sets it (the UI task: the live copy and the kit, through 0021's
                    writer); 1038: flags bit 0, the bank list's commit: the steps held at its YES get a lock instead */
    uint32_t h = ux.wq_h;
    if ((n < 3 || n > 5) || b[0] > 11 || b[1] > 15 || b[2] > 0x7f || (n >= 4 && b[3] > 0x7f) || (n == 5 && b[4] > 0x7f)) {
      rx_bad++;
      return 1;
    }
    if (h - ux.wq_t >= WQ_N) { ux.w_drop++; break; }
    ux.wq[h % WQ_N][0] = b[0]; ux.wq[h % WQ_N][1] = b[1]; ux.wq[h % WQ_N][2] = b[2];
    ux.wq[h % WQ_N][3] = n >= 4 ? b[3] : 0;
    ux.wq_flags[h % WQ_N] = n == 5 ? b[4] : 0;   /* 1038: bit 0 the bank list's YES (locks the steps held then) */
    ux.wq_h = h + 1;
    ux.w_rx++;
    break;
  }
  case 0x2f: {   /* 1032: <page 1> .. <page 4>: the PAGE LEDs' colours (0..111, 7F stock's) */
    int32_t i;
    if (n != 4) { rx_bad++; return 1; }
    for (i = 0; i < 4; ++i)
      if (b[i] >= LED_NCOL && b[i] != 0x7f) { rx_bad++; return 1; }
    pg_gen++;
    for (i = 0; i < 4; ++i) pg_req[i] = b[i];
    pg_gen++;
    break;
  }
  case 0x36:   /* <ticks>: the splash (taken by the UI task at its next tick) */
    if (n < 1) { rx_bad++; return 1; }
    splash_req = 0x100u | (b[0] & 0x7f);
    break;
  case 0x37: {   /* <e0 e1 e2> <k0 .. k36>: the catch mask, 7 bits a byte */
    uint32_t e = 0, k[8];
    int32_t i, j;
    if (n < 3 || n > 3 + 37) { rx_bad++; return 1; }
    for (i = 0; i < 8; ++i) k[i] = 0;   /* not an initialiser: gcc makes that a memset call */
    for (i = 0; i < 3; ++i) e |= (uint32_t)(b[i] & 0x7f) << (7 * i);
    for (j = 0; j < n - 3; ++j)
      for (i = 0; i < 7; ++i)
        if (b[3 + j] >> i & 1 && 7 * j + i < 256) k[(7 * j + i) >> 5] |= 1u << ((7 * j + i) & 31);
    mask_enc = e & 0xffff;
    for (i = 0; i < 8; ++i) mask_keys[i] = k[i];
    mask_set = 1;
    masks++;
    break;
  }
  case 0x3d: {   /* <seq> <slot> <x> <y> <font> <flags> <chars> */
    struct txt *t;
    int32_t i, k = n - 6;
    if (n < 6 || b[1] >= NTXT || b[2] > 127 || b[3] > 63 || b[4] >= NFONT || k > TXTLEN) { rx_bad++; st_valid = 0; return 1; }
    for (i = 0; i < k; ++i)
      if (b[6 + i] < 0x20 || b[6 + i] > 0x7e) { rx_bad++; st_valid = 0; return 1; }
    t = &txt_st[b[1]];
    t->x = b[2]; t->y = b[3]; t->font = b[4]; t->flags = b[5]; t->len = (uint8_t)k;
    for (i = 0; i < k; ++i) t->s[i] = (char)b[6 + i];
    t->s[k] = 0;
    st_seq = b[0];
    st_valid = 1;
    break;
  }
  case 0x3e: {   /* <seq>: every staging text slot empty (a whole frame follows) */
    int32_t i;
    if (n < 1) { rx_bad++; return 1; }
    for (i = 0; i < NTXT; ++i) txt_st[i].len = 0;
    st_seq = b[0];
    st_valid = 1;
    break;
  }
  case 0x3f: {   /* <enc> <slot | 7F none> <value> <lo> <hi> <flags> <prefix> */
    struct bind *w;
    int32_t i, k = n - 6;
    if (n < 6 || b[0] >= NBIND || k > 11) { rx_bad++; return 1; }
    w = &bind_in[b[0]];
    bind_gen[b[0]]++;
    w->slot = b[1] < NTXT ? b[1] : 0xff; w->value = b[2]; w->lo = b[3]; w->hi = b[4]; w->flags = b[5];
    w->plen = (uint8_t)k;
    for (i = 0; i < k; ++i) w->pre[i] = (char)(b[6 + i] >= 0x20 && b[6 + i] <= 0x7e ? b[6 + i] : '?');
    bind_gen[b[0]]++;
    break;
  }
  default:
    rx_bad++;
    return 1;
  }
  rx++;
  return 1;
}

int32_t rui_sysex(const uint8_t *d, int32_t len);

/* ---- 1026: the trig keys' LEDs ----------------------------------------------------------------------------
 * The panel MCU at the end of UART8 (rytm-emu panel.rs): every LED has four colour slots (B0..B3 <id> <colour>, or
 * B4 <id> <c0..c3> for all four) and a 2-bit selector (2g / 3g, four LEDs a byte) naming the slot it shows; colours are
 * indices into a 128-entry palette the OS loads at boot (B5 <i> <r> <g> <b>, 5 bits each) [measured, rytm-emu]. The
 * trig keys are LEDs 0..15 (T1..T16) [measured]. Stock shows trigs red 0x0f, the play position white 0x6f, off 0x00
 * (palette (1,1,1)) on them [measured, stock 1.73 in rytm-emu], so they are RGB [inferred].
 * Every byte for the panel passes the UART8 writer 0x400019e4 (the tile writer and the selector sender call it a byte
 * or a few at a time [code]), so 0026 sits there (a detour) and follows the stream with the MCU's own message lengths:
 * it keeps what stock last sent to each slot of LEDs 0..15 (sh), and while the host owns the LEDs it rewrites the
 * colour bytes of those messages to the host's colour as they pass (the stream itself never changes length, so the
 * MCU stays in step whatever stock sends, and the selectors can do what they like: every slot holds the host's colour).
 * Leaving gives stock's colours back (B4 <id> sh[id]), exactly what stock believes the panel shows. Locks: the LED mutex
 * stock's LED senders take (0x41920560), only by a try-lock; a miss waits for the next tick. Nothing here touches USB. */
typedef void (*uart_fn)(int32_t len, const uint8_t *msg);
void rui_uart_raw(int32_t len, const uint8_t *msg);   /* the stock writer past the detour (asm below) */
static volatile uint8_t ov_on, ov_col[16];   /* the host's colours on the glass (UI task writes, the writer reads) */
static uint8_t sh[16][4];                    /* stock's last colour per slot of LEDs 0..15 (0: never sent) */
/* 1051: stock's last selector byte of groups 0..3 (LEDs 0..15, 2 bits each: which slot shows), 0xff never sent, and the
   tick a second restore is owed at (0: none) */
static uint8_t shs[4] = {0xff, 0xff, 0xff, 0xff};
static uint32_t led_again;
/* 1032, pgl: the PATTERN PAGE LEDs 1:4 .. 4:4 (panel LEDs 64..67) and the TRIG key's (38), the same way: stock's last slot
   colours, and while the host owns one (bit i of ovp_on: page i + 1, bit 4 TRIG) its colour. [measured, rytm-emu: GRID REC
   with 64 steps, PAGE steps the bright one 64 .. 67; the painter 0x4003c194 calls the red-only setter 0x400a05ca for the
   OS's LEDs 0x70 .. 0x73, which its table 0x40287b14 puts on 64 .. 67; LEDs 43..40, which 1032 had, are LFO AMP FLTR SMPL] */
#define NPG 5
#define PG_TRIG 4
#define PG_BLUE 47         /* the trig LEDs' blue for a note (the host's kLedNote) */
static volatile uint8_t ovp_on, ovp_col[NPG];
static uint8_t shp[NPG][4];
/* pgb: their hand-back said again PG_AGAIN ticks later, as the trig LEDs' (1051's LED_AGAIN), with stock's selector bytes of
   their groups (pages 0x30, TRIG 0x29): a hand-back lost to the UART's queue while stock repaints the panel ends with what
   stock last sent. shps: those selector bytes (ff: none seen); pg_back: the LEDs handed back (as ovp_on); pg_again: the tick
   of the second pass (0: none); pg_agains: second passes sent (the tests) */
static uint8_t shps[2] = {0xff, 0xff}, pg_back;
static uint32_t pg_again, pg_agains;
#define PG_AGAIN 4
/* 1044: TRK's LED, the same way: stock's last slot colours, and while the page has the keys the host side's colour */
static volatile uint8_t ovt_on, ovt_col;
static uint8_t sht[4];
/* ms (scene morph): T15 / T16 alone (bit 0: LED 14, bit 1: LED 15), while ov_on is off */
static volatile uint8_t ovm_on, ovm_col[2];
#define PG_LED(i) ((i) == PG_TRIG ? 38 : 64 + (i))
static uint8_t ps_left, ps_hdr, ps_pos, ps_id;   /* the stream: bytes left in the message, its header, the byte's place */
static uint32_t uart_bytes __attribute__((aligned(4))), uart_sub __attribute__((aligned(4)));   /* diagnostics: bytes seen, colour bytes rewritten */

/* the MCU's message length by header (rytm-emu panel.rs, read from the MCU's own parser) */
static int32_t msg_len(uint32_t h) {
  switch (h >> 4) {
  case 0x0: return 1;
  case 0x1: return 10;
  case 0xb:
    if (h <= 0xb3 || h == 0xb6) return 3;
    if (h == 0xb4) return 6;
    if (h == 0xb5) return 5;
    if (h == 0xb8) return 1;
    return 2;
  default: return 2;
  }
}

/* one byte through the stream: the byte to send (the host's colour for a trig LED's slot while it owns them) */
static uint8_t uart_byte(uint8_t b) {
  uart_bytes++;
  if (!ps_left) {
    ps_hdr = b;
    ps_pos = 0;
    ps_left = (uint8_t)(msg_len(b) - 1);
    return b;
  }
  ps_left--;
  ps_pos++;
  if (ps_hdr >= 0x20 && ps_hdr <= 0x23) { shs[ps_hdr & 3] = b; return b; }   /* 1051: a trig LED group's selector */
  if (ps_hdr == 0x30) { shps[0] = b; return b; }                             /* pgb: the selector of LEDs 64..67 */
  if (ps_hdr == 0x29) { shps[1] = b; return b; }                             /* and of 36..39 (TRIG's) */
  if (ps_hdr < 0xb0 || ps_hdr > 0xb4) return b;
  if (ps_pos == 1) { ps_id = b; return b; }
  if (ps_id == TRK_LED) {               /* 1044: TRK's LED */
    sht[ps_hdr == 0xb4 ? ps_pos - 2 : ps_hdr & 3] = b;
    if (!ovt_on) return b;
    uart_sub++;
    return ovt_col;
  }
  if ((ps_id >= 64 && ps_id <= 67) || ps_id == 38) {   /* 1032: a page LED, or TRIG's */
    int32_t i = ps_id == 38 ? PG_TRIG : ps_id - 64;
    shp[i][ps_hdr == 0xb4 ? ps_pos - 2 : ps_hdr & 3] = b;
    if (!(ovp_on >> i & 1)) return b;
    uart_sub++;
    return ovp_col[i];
  }
  if (ps_id >= 16) return b;
  sh[ps_id][ps_hdr == 0xb4 ? ps_pos - 2 : ps_hdr & 3] = b;
  if (!ov_on && ps_id >= 14 && (ovm_on >> (ps_id - 14) & 1)) { uart_sub++; return ovm_col[ps_id - 14]; }
  if (!ov_on) return b;
  uart_sub++;
  return ov_col[ps_id];
}

/* the detour's C half: 1 sent here (rewritten), 0 the stock writer sends the caller's bytes as they are */
int32_t rui_uart(int32_t len, const uint8_t *m) {
  uint8_t buf[16];
  int32_t i, k = 0;
  if (!ov_on && !ovp_on && !ovt_on && !ovm_on) {
    for (i = 0; i < len; ++i) uart_byte(m[i]);
    return 0;
  }
  for (i = 0; i < len; ++i) {
    buf[k++] = uart_byte(m[i]);
    if (k == 16 || i == len - 1) { rui_uart_raw(k, buf); k = 0; }
  }
  return 1;
}

static void led_send4(int32_t id, const uint8_t *c) {
  uint8_t m[6];
  m[0] = 0xb4; m[1] = (uint8_t)id; m[2] = c[0]; m[3] = c[1]; m[4] = c[2]; m[5] = c[3];
  rui_uart_raw(6, m);
}

/* the host's colours on T1..T16 (1 done; 0 the lock was busy: the next tick tries again) */
static int32_t led_paint(void) {
  int32_t i;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return 0; }
  for (i = 0; i < 16; ++i) ov_col[i] = st.led_col[i];
  ov_on = 1;                           /* stock's slot messages from now on carry the host's colour */
  for (i = 0; i < 16; ++i) {
    uint8_t c[4];
    c[0] = c[1] = c[2] = c[3] = st.led_col[i];
    led_send4(i, c);
  }
  MUTEX_GIVE(LED_MUTEX);
  st.led_paints++;
  return 1;
}

/* stock's slot colours and selectors of T1..T16 as stock last sent them (the lock held) */
static void led_stock(void) {
  int32_t i;
  for (i = 0; i < 16; ++i) led_send4(i, sh[i]);
  for (i = 0; i < 4; ++i)
    if (shs[i] != 0xff) { uint8_t m[2]; m[0] = (uint8_t)(0x20 | i); m[1] = shs[i]; rui_uart_raw(2, m); }
}

/* stock's own colours back on T1..T16. 1051 (the hardware report on rui1050: GRID REC's red left on all 16 after REC
   off on a seq track, until stock changed each LED itself): the selectors are written back too, and the whole of it a
   second time LED_AGAIN ticks later, so a hand-back that crossed stock's own repaint of the same moment (REC off) ends
   with what stock last sent, whatever order the two went out in. Not reproduced in rytm-emu (seq_e2e recleds and
   sq_emu recleds pass before and after): defensive. */
#define LED_AGAIN 4
static void led_restore(void) {
  if (!ov_on) return;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return; }
  ov_on = 0;
  led_stock();
  MUTEX_GIVE(LED_MUTEX);
  led_again = st.ticks + LED_AGAIN;
  if (!led_again) led_again = 1;
  st.led_restores++;
}

static void led_again_tick(void) {
  if (!led_again || ov_on || (int32_t)(st.ticks - led_again) < 0) return;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return; }
  led_stock();
  MUTEX_GIVE(LED_MUTEX);
  led_again = 0;
}

/* 1032: the host owns the LEDs while the page is open or seq mode is on; from the moment it takes them, only a 34 / 2F
   sent after that counts */
static void led_own(void) {
  uint32_t own = st.active || sq.mode;
  int32_t i;
  if (own && !sq.own_was) {
    st.led_seen = led_gen;
    st.led_want = 0;
    sq.pg_seen = pg_gen;
    for (i = 0; i < 4; ++i) sq.pg_col[i] = 0x7f;
    sq.pg_fresh = 1;
  }
  sq.own_was = own;
}

/* 1051 (the hardware report on rui1050: GRID REC stopped, PAGE moved the PAGE LEDs, the trig LEDs stayed on page 1): a 34
   whose paint missed the LED lock was dropped (fresh lasted one tick), so the trig LEDs kept the last 34 painted until
   the next one (while playing the playhead sends one every step: it looked right). Owed now until painted, as pg_tick's
   pg_fresh. */
static uint8_t led_owed;
static void led_tick(void) {
  uint32_t g = led_gen;
  int32_t i, fresh = 0;
  led_own();
  if (sq.own_was && g != st.led_seen && !(g & 1)) {   /* a 34 since the page opened (or since the last one) */
    uint8_t md = led_req_mode, c[16];
    for (i = 0; i < 16; ++i) c[i] = led_req[i];
    if (led_gen == g) {
      st.led_seen = g;
      st.led_want = md;
      for (i = 0; i < 16; ++i) st.led_col[i] = c[i];
      fresh = 1;
    }
  }
  if (!sq.own_was) st.led_want = 0;
  if (fresh) led_owed = 1;
  if (st.led_want != 1) { led_owed = 0; led_restore(); led_again_tick(); return; }
  if (sv.pick) { led_restore(); led_again_tick(); return; }   /* stock's pattern selection and the like: its colours, ours again after */
  led_again = 0;
  if ((!ov_on || led_owed) && led_paint()) led_owed = 0;
}

/* 1044 (UX review R5): TRK's LED blinks slowly (white / off, 1 Hz) while the page has the keys - open and not stepped
   aside for a stock view - so "the Sidecar has my keys" can be told from "stock has them" at a glance; stock's own
   colours back when it does not (B4 TRK sht, what stock believes the panel shows). Try-lock as the others. */
static void trk_tick(void) {
  uint32_t want = st.active && !st.aside;
  uint8_t col = (st.ticks / TRK_BLINK) & 1 ? 0 : TRK_ON, c[4];
  if (want == k44.trk_on && (!want || col == k44.trk_col)) return;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return; }
  ovt_col = col;
  ovt_on = (uint8_t)want;
  if (want) { c[0] = c[1] = c[2] = c[3] = col; led_send4(TRK_LED, c); k44.trk_paints++; }
  else { led_send4(TRK_LED, sht); k44.trk_restores++; }
  MUTEX_GIVE(LED_MUTEX);
  k44.trk_on = (uint8_t)want;
  k44.trk_col = col;
}

/* ms (scene morph): T15 blue / T16 yellow while PAGE is held on a stock page under the mode (only those two LEDs: stock's
   step 15 / 16 and playhead otherwise), stock's slot colours and selectors back at PAGE's release. Try-lock as above. */
static void ms_led_tick(void) {
  uint32_t want = ms.on && ms.page_held && !st.active && !ov_on;
  uint8_t c[4];
  if (want == ms.led_on) return;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return; }
  if (want) {
    ovm_col[0] = MS_BLUE; ovm_col[1] = MS_YELLOW;
    ovm_on = 3;
    c[0] = c[1] = c[2] = c[3] = MS_BLUE; led_send4(14, c);
    c[0] = c[1] = c[2] = c[3] = MS_YELLOW; led_send4(15, c);
  } else {
    ovm_on = 0;
    if (!ov_on) {
      led_send4(14, sh[14]); led_send4(15, sh[15]);
      if (shs[3] != 0xff) { c[0] = 0x23; c[1] = shs[3]; rui_uart_raw(2, c); }
    }
  }
  MUTEX_GIVE(LED_MUTEX);
  ms.led_on = want;
}

/* stock's colours (and selectors) on the LEDs of mask (bits as ovp_on), the lock held */
static void pg_stock(uint32_t mask) {
  int32_t i;
  for (i = 0; i < NPG; ++i)
    if (mask >> i & 1) led_send4(PG_LED(i), shp[i]);
  for (i = 0; i < 2; ++i)
    if ((mask & (i ? 1u << PG_TRIG : 15u)) && shps[i] != 0xff) {
      uint8_t m[2];
      m[0] = i ? 0x29 : 0x30; m[1] = shps[i];
      rui_uart_raw(2, m);
    }
}

#define SQ_PLAY      (*(const volatile uint32_t *)0x405c8c90u)
#define SQ_MSTEP     (*(const volatile uint16_t *)0x405c8c94u)
/* pgl: the page LEDs are red only: the host's colour as stock shows it in GRID REC - full (the page viewed) 0x0f, white (the
   page playing) dim and off by turns every two steps, any other dim, off off [measured] */
static uint8_t pg_red(uint8_t c) {
  if (!(c & 15)) return 0;
  if (c >= 96) return SQ_PLAY == 1 && (SQ_MSTEP & 2) ? 0 : 4;
  return (c & 15) == 15 ? 15 : 4;
}

/* 1032: the PAGE LEDs (2F): page i + 1 the host's while it owns the LEDs and its 2F names a colour (7F: stock's). pgl: the
   TRIG key blue with them while the trig keys show the host's steps (34) */
static void pg_tick(void) {
  uint32_t g = pg_gen, want = 0, old = ovp_on, chg = 0;
  uint8_t col[NPG];
  int32_t i;
  if (sq.own_was && g != sq.pg_seen && !(g & 1)) {
    uint8_t c[4];
    for (i = 0; i < 4; ++i) c[i] = pg_req[i];
    if (pg_gen == g) {
      sq.pg_seen = g;
      for (i = 0; i < 4; ++i) sq.pg_col[i] = c[i];
      sq.pg_fresh = 1;
    }
  }
  if (sq.own_was && !sv.pick)
    for (i = 0; i < 4; ++i)
      if (sq.pg_col[i] < LED_NCOL) { want |= 1u << i; col[i] = pg_red(sq.pg_col[i]); }
  if (want && st.led_want == 1) { want |= 1u << PG_TRIG; col[PG_TRIG] = PG_BLUE; }
  for (i = 0; i < NPG; ++i)
    if ((want >> i & 1) && (!(old >> i & 1) || col[i] != ovp_col[i])) chg |= 1u << i;
  if (want == old && !chg && !sq.pg_fresh) return;
  if (sq.pg_fresh) chg |= want;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return; }
  for (i = 0; i < NPG; ++i)
    if (want >> i & 1) ovp_col[i] = col[i];
  ovp_on = (uint8_t)want;
  for (i = 0; i < NPG; ++i)
    if (chg >> i & 1) {
      uint8_t c[4];
      c[0] = c[1] = c[2] = c[3] = col[i];
      led_send4(PG_LED(i), c);
    }
  pg_stock(old & ~want);
  MUTEX_GIVE(LED_MUTEX);
  sq.pg_fresh = 0;
  if (old & ~want) {                   /* pgb: some LED handed back: again in PG_AGAIN ticks */
    pg_back = (uint8_t)((pg_again ? pg_back : 0) | (old & ~want));
    pg_again = st.ticks + PG_AGAIN;
    if (!pg_again) pg_again = 1;
  }
}

/* pgb: the second pass: stock's last colours (and selectors) on the LEDs handed back, if the host has not taken them
   again; a busy lock tries again next tick */
static void pg_again_tick(void) {
  if (!pg_again || (int32_t)(st.ticks - pg_again) < 0) return;
  if (!MUTEX_TRY(LED_MUTEX)) { st.led_busy++; return; }
  pg_stock(pg_back & ~(uint32_t)ovp_on);
  MUTEX_GIVE(LED_MUTEX);
  pg_again = 0;
  pg_back = 0;
  pg_agains++;
}

/* ---- 1030: the chord write-back (poly chord, proof of concept) ----------------------------------------------------
 * host -> Rytm  28 1 <track 0..11> <root 0..127> <CHD> <INV> <SPR> <VOI>   (13 B; 0022's router passes 28 to 0026 with
 *               rui=1; like every valid host message it also counts for the 1 s host timeout)
 * Rytm -> host  28 2 <track> <step | 7F> <status>   status 0 ok, 1 no step live-recorded on the track in the last 1 s,
 *               2 the pattern's lock slots full (nothing written), 3 not live recording / not a Sidecar track / track > 11
 * While the Rytm live-records (RECORD + PLAY), stock's live-record writer rec_trig 0x400b45e0 (this, track, note, vel,
 * step, micro, len, d7) [measured, rytm-emu rui1027: its only caller 0x400a13e2 is the UI task's record-event handler,
 * gated by rec_active 0x40036370(0x40181528()); a CHRO pad on BD at step 7 passed (0, 0x3c, 0x7f, 7, -9, -1, -1)] places
 * the trig, its note (track_note_set 0x400c070a), velocity, micro timing and length. 0026's detour at its entry notes
 * (track, step, tick) first. A 28 1 within 20 ticks (1 s) of that sets the step's NOTE to <root> with track_note_set
 * and locks sound words 21..24 (P13..P16) to CHD, INV, SPR, VOI (value << 8, 8.8 as stored) with track_lock_set
 * 0x400c0520, the writer stock's live knob recording calls (live_lock_rec 0x400af6f6 -> 0x400af7ca [measured]), so the
 * live dense array, the change posts and the pattern's stored lock slots are stock's. Lock slots: stock's incremental
 * mirror update 0x4000940c refuses a new (type, track) when used + cost > 71 (cost 2 with the fine flag) and the lock
 * then lives only until the next save [code]; 0026 makes the same count first over the mirror's 72 slots (the lock
 * pool's +0x20 [measured]) and writes nothing when one of the four would not fit (status 2). The fine flag is the one
 * the track already has for the word (live pool +5632 + 5674 t + k), so a hand-made fine lock keeps its slot pair.
 * MIDI task: the request (seqlock pc_seq); UI task (rec_trig's detour, the tick): everything else. */
typedef void *(*vp_fn)(void);
typedef void *(*vpp_fn)(void *);
typedef void *(*trk_fn)(void *pat, int32_t track);
typedef int32_t (*rec_fn)(void *);
typedef void (*note_fn)(void *blk, int32_t step, int32_t note);
typedef int32_t (*lock_fn)(void *blk, int32_t step, int32_t k, int32_t value, int32_t flag);
#define PROJECT       ((vp_fn)0x4017f83eu)        /* project_singleton */
#define PAT_ACTIVE    ((vpp_fn)0x400af040u)       /* the active pattern (as the lock wrapper 0x400a98ba gets it) */
#define PAT_TRACK     ((trk_fn)0x400ab232u)       /* pattern_track */
#define REC_STATE     ((vp_fn)0x40181528u)
#define REC_ACTIVE    ((rec_fn)0x40036370u)       /* live recording on (both stock record paths test it) */
#define NOTE_SET      ((note_fn)0x400c070au)      /* track_note_set: +0x80 + step, posts the change */
#define LOCK_SET      ((lock_fn)0x400c0520u)      /* track_lock_set */
#define LOCK_TYPE(k)  (((const int32_t *)0x401c59ccu)[k])   /* sound index -> stored lock type, voice tracks [code] */
#define PC_TICKS 20
static struct {
  uint32_t tick[12];          /* st.ticks at the track's last live-recorded trig */
  uint8_t step[12], have[12];
  uint32_t seen;              /* the last request taken */
  uint8_t rep[3], rep_owed;   /* the reply */
  uint16_t recs, reqs, done[4], replies;   /* diagnostics: rec_trig calls, requests, by status, replies sent */
} pc __attribute__((section(".bss"), aligned(4)));

int32_t rui_rec_note(int32_t track, int32_t note, int32_t step);
int32_t rui_rec_note(int32_t track, int32_t note, int32_t step) {
  (void)note;
  pc.recs++;
  if (track < 0 || track > 11) return 0;
  if (sq.on && (sq.mask >> track & 1)) { sq.refused++; return 1; }   /* 1032: a seq track: stock records nothing */
  pc.step[track] = (uint8_t)(step < 0 ? 0 : step > 63 ? 63 : step);   /* rec_trig's own clamp */
  pc.tick[track] = st.ticks;
  pc.have[track] = 1;
  return 0;
}

static uint8_t pc_apply(const uint8_t *q, uint8_t *step) {
  int32_t t = q[0], i, j, used = 0;
  uint8_t *blk, *pool, *mirror, *live;
  *step = 0x7f;
  if (t > 11 || !REC_ACTIVE(REC_STATE()) || mr_vb(t, MACHINE_OF(t)) == 0x7f || MACHINE_OF(t) == 46) return 3;   /* 0.5.2: not WAVETABLE (P13..P16 are TBLB POSB MIX FTYP) */
  if (!pc.have[t] || st.ticks - pc.tick[t] > PC_TICKS) return 1;
  *step = pc.step[t];
  blk = (uint8_t *)PAT_TRACK(PAT_ACTIVE(PROJECT()), t);
  pool = *(uint8_t **)(blk + 44);
  if (!pool) return 3;
  live = (uint8_t *)((vpp_fn)(*(void ***)pool)[10])(pool);   /* vtable +40: the dense array, as lock_pool_set */
  mirror = *(uint8_t **)(pool + 0x20);
  if (mirror) {
    for (j = 0; j < 72; ++j)
      if (mirror[66 * j] != 0xff && mirror[66 * j + 1] != 0xff) used++;
    for (i = 0; i < 4; ++i) {
      int32_t k = 21 + i, ty = LOCK_TYPE(k), have = 0;
      for (j = 0; j < 72; ++j)
        if (mirror[66 * j] == (uint8_t)ty && mirror[66 * j + 1] == t) { have = 1; break; }
      if (have) continue;
      used += live[5674 * t + 5632 + k] ? 2 : 1;
      if (used > 71) return 2;
    }
  }
  NOTE_SET(blk, *step, q[1]);
  for (i = 0; i < 4; ++i)
    LOCK_SET(blk, *step, 21 + i, (int32_t)q[2 + i] << 8, live[5674 * t + 5632 + 21 + i] ? 1 : 0);
  return 0;
}

static void pc_tick(void) {
  uint32_t s = pc_seq;
  if (!pc.rep_owed && !(s & 1) && s != pc.seen) {
    uint8_t q[6];
    int32_t i;
    for (i = 0; i < 6; ++i) q[i] = pc_req[i];
    if (pc_seq == s) {
      pc.seen = s;
      pc.reqs++;
      pc.rep[2] = pc_apply(q, &pc.rep[1]);
      pc.rep[0] = q[0];
      pc.done[pc.rep[2] & 3]++;
      pc.rep_owed = 1;
    }
  }
  if (pc.rep_owed) {                 /* the reply; the sender busy: the next tick (a newer request waits behind it) */
    uint8_t m[10] = {0xf0, 0x7d, 0x52, 0x54, 0x28, 0x02, pc.rep[0], pc.rep[1], pc.rep[2], 0xf7};
    if (send(m, 10)) { pc.rep_owed = 0; pc.replies++; }
  }
}

/* ---- 1032: the sequencer link (Sidecar seq MVP; rytm-teensy docs/SEQUENCER.md, design.md "1032") -------------------
 * host -> Rytm  2E 1 <mask lo7: tracks 0..6> <mask hi5: tracks 7..11> <flags> [<clock lo7> <clock hi5>]   the tracks
 *               the Sidecar sequences (ticked, seq mode, no live record); the optional clock mask: tracks only ticked
 *               (2C) for the host's clock; flags bit 1: a resync now (bit 0 reserved, 0). Any 2E turns the reports on
 *               (a resync follows the first); the Rytm forgets it at its hello (35) and when the port goes down.
 *               2F 1 <page 1> <page 2> <page 3> <page 4>   the PAGE LEDs (64 .. 67, pgl) while the host owns the LEDs (the
 *               page open or seq mode on): palette 0..111, 7F stock's
 * Rytm -> host  2C 1 <blk4> <n> {<track> <step> <len> <speed>} x n   step ticks of one audio block
 *               2D 1 <kind> ...   01 TRANSPORT <0 stop 1 play 2 pause> <blk4>, 02 PATTERN <now> <next | 7F>, 03 SWITCH
 *               <from> <to> <blk4>, 05 MUTES <lo7> <hi6>, 0D SOLO <lo7> <hi6> (1049: the soloed tracks, bit t =
 *               track t; none soloed 0 0: then the mutes alone say who is heard; an older host ignores 0D), 06 REC <live> <grid>, 07 TEMPO <bpm x 120: 3 x 7 bits>,
 *               08 SEQMODE <on> <track | 7F>, 09 POS <blk4> <play> <master step & 7F> <dropped ticks, 127 max>
 *               (09's master step: 0x405c8c94 - 1, the counter holds the next step and moves one 24-PPQN tick before
 *               the tracks' steps fire [measured]: for display and resync; 2C is the exact one)
 * blk4: the audio block counter 0x419ca2ac (1500 a second, the one 0021's 60 s window reads) as 4 x 7 bits, MSB first.
 * Step ticks: a detour at trig_fire's entry (0x4009a9bc, (track, pattern, step, slot); called once per track per step,
 * trig or not, from the sequencer clock 0x4009b048, a software interrupt at level 2 [measured, rytm-emu: 221 calls =
 * 13 x 17 steps in 2 s; the clock 203/s at 127 BPM, its only exit 0x4009bf9e (movem, lea, rte) 610 / 3 s]) queues
 * (block, track, step, length, speed) for the seq tracks; a detour at the clock's exit polls transport (0x405c8c90:
 * 0 stop, 1 play, 2 pause [measured]) and the active pattern (0x405c8d04) and sends what is queued, the 2D 01 / 03
 * first. That send obeys 0021's interrupt rules (no task holds the USB MIDI mutex, the sender not inside a SysEx, the
 * ring under 3800, 2 free requests), at IPL 5 so 0021's own sender in the audio interrupt cannot cut in; else the
 * ticks wait for the next clock call (5 ms at 127 BPM). A full queue drops and counts (2D 09). Nothing else changes in
 * the clock. The rest (02, 05..09) is polled in the 20 Hz UI tick and goes through 0026's try-lock as all its reports.
 * Seq mode: reports on, the selected track (0x41318982) one of the mask's and GRID REC on (the grid object's +360
 * while +353 is set, as 0x4003625c reads it; the object at 0x419f28d8 [measured, rytm-emu: RECORD writes +360 1 / 0,
 * 0x4003625c's argument]). Then T1..T16 and PAGE are the host's (31, press and release, the page open or not), FUNC
 * both sides' (stock keeps its combos), and encoders A..H while one of those trig keys is held (32); the host owns
 * the trig LEDs (34) and the PAGE LEDs (2F). On a seq track, live recording writes nothing (rec_trig's detour returns
 * at once); the pads still play and report as always. */
#define SQ_PAT       (*(const volatile int8_t *)0x405c8d04u)
#define SQ_SPEED(t)  (((const volatile uint8_t *)0x405c8d25u)[t])
#define SQ_PREV(t)   (((const volatile uint8_t *)0x405c8ceau)[t])   /* the step starting now (cur - 1) [measured] */
#define SQ_PATD(p)   ((const volatile uint8_t *)(0x407dd8e3u + 85760u * (uint32_t)(p)))   /* as trig_fire's base */
/* the next pattern: stock's table of 256 rows of 20 B, +0 the row after it (BE word, < 0: the section's last), +4 its
   section, +18 the pattern; the row it is on and the row queued over it (< 0: none), as its provider 0x40099e70 reads them
   [code]. Row 0 is right only until a chain or a song has moved the row (it stays there, also back in pattern mode) */
#define SQ_ROWS      ((const volatile uint8_t *)0x412f3e7fu)
#define SQ_ROW       (*(const volatile uint32_t *)0x412f59ffu)
#define SQ_ROWQ      (*(const volatile int32_t *)0x412f5a03u)
#define SQ_SECT1(s)  ((const volatile uint8_t *)(0x412f5283u + 30u * (uint32_t)(s)))   /* BE word: section s's first row */
#define SQ_CHMODE    (*(const volatile uint32_t *)0x413189a3u)  /* 0 pattern, 1 chain, 2 song [measured] */
#define SQ_SCHED     (*(const volatile uint32_t *)0x405c8dd8u)  /* 1 in the last ~4 ticks before the loop's end: the row has moved on */
#define SQ_PATQ      (*(const volatile int8_t *)0x405c8d05u)    /* and this is the pattern that starts then */
#define SQ_TEMPO     (*(const volatile uint32_t *)0x40287c9cu)  /* 1/120 BPM [measured, re/subsystems/tempo.md] */
#define SQ_MUTES     ((const volatile uint8_t *)0x407c23c3u)   /* BE word, bit t = track t [measured, SEQUENCER.md] */
#define SQ_SOLOS     ((const volatile uint8_t *)0x407c23c5u)   /* 1049: BE word, bit t = track t soloed [measured, rytm-emu:
                                                                  CC 93 (Track Solo) 1 on SD's channel -> 0x0002, on BD's
                                                                  0x0001; mirrors 0x8000ed9e, 0x4131899d] */
#define SQ_GRIDOBJ   (*(const volatile uint32_t *)0x419f28d8u)
#define SQ_SENDER    (*(const volatile uint32_t *)0x42f67a28u)  /* the USB MIDI mutex's owner (0: free) */
#define SQ_SYSEX     (*(const volatile uint32_t *)0x413db244u)  /* the sender's SysEx state (0021's SYSEX_STATE) */
enum { Q_MODE = 1, Q_TRANS = 2, Q_PAT = 4, Q_MUTES = 8, Q_REC = 16, Q_TEMPO = 32, Q_POS = 64, Q_SOLO = 128, Q_ALL = 255 };

static uint32_t ipl_raise(uint32_t lvl) {   /* the old SR; the mask raised to lvl (0x0500 / 0x0700) if lower */
  uint32_t sr, n;
  __asm__ volatile("move.w %%sr,%0" : "=d"(sr));
  sr &= 0xffff;
  if ((sr & 0x0700) < lvl) {
    n = (sr & ~0x0700u) | lvl;
    __asm__ volatile("move.w %0,%%sr" : : "d"(n) : "memory");
  }
  return sr;
}
static void ipl_restore(uint32_t sr) {
  __asm__ volatile("move.w %0,%%sr" : : "d"(sr) : "memory");
}

static uint8_t *blk4(uint8_t *o, uint32_t b) {
  o[0] = (uint8_t)(b >> 21 & 0x7f); o[1] = (uint8_t)(b >> 14 & 0x7f); o[2] = (uint8_t)(b >> 7 & 0x7f);
  o[3] = (uint8_t)(b & 0x7f);
  return o + 4;
}

static uint8_t sq_cap(uint32_t v) { return (uint8_t)(v > 127 ? 127 : v); }

/* the length the step wraps at: the track's (+0x2c5) when the pattern's scale mode byte (+85689) is 1 (per track),
   else the pattern's (+85683, a word) [code: trig_fire 0x4009aa5a, the step loop] */
static uint8_t sq_len(int32_t p, int32_t t) {
  const volatile uint8_t *d = SQ_PATD(p & 127);
  if (d[85689] == 1) return sq_cap(d[917 * t + 0x2c5]);
  return sq_cap((uint32_t)d[85683] << 8 | d[85684]);
}

static void sq_push(int32_t t, int32_t step, uint8_t len, uint8_t spd) {
  uint32_t sr = ipl_raise(0x0700);
  if (sq.qh - sq.qt >= SQ_NQ) sq.drops++;
  else {
    struct sq_tick *e = &sq.q[sq.qh % SQ_NQ];
    e->blk = SQ_BLK; e->t = (uint8_t)t; e->step = (uint8_t)(step & 0x7f); e->len = len; e->spd = spd;
    sq.qh++;
    sq.queued++;
  }
  ipl_restore(sr);
}

static void sq_event(uint8_t kind, uint8_t a, uint8_t b, int32_t nargs, uint32_t blk);

/* trig_fire's detour (C half): a seq track's step. trig_fire runs one step ahead (it schedules the step it is given,
   the current step byte, for the track's next step boundary [code: the time (ticks - 1) x 900 000 at 0x4009b5c4]),
   so the step that starts now is the byte before (0x405c8cea + t) [measured: with 0x04 trig reports of 6-OP FM on
   BD, 2D 01's play block = the first tick's]; called with play 0 / 2 too (STOP's reset): only while playing. */
void sq_fire(int32_t t, int32_t p, int32_t step);
/* 1042: the pattern modes [measured, rytm-emu rui1042, FUNC + BANK_A..D = SEQUENTIAL / DIRECT START / DIRECT JUMP /
   TEMP JUMP, BANK_A + T2 at BD's step 7]. SEQUENTIAL: the new pattern's step 0 at the bar (as 1032). DIRECT START:
   trig_fire is called at once with the new pattern and a starting-step byte 0xff (no step yet: was reported as a tick
   of step 127), then step 0 at the next boundary. DIRECT JUMP / TEMP JUMP: called at once with the new pattern and the
   same starting step as the call before (a re-schedule of the next step: was reported as that step again), the new
   pattern's steps from the next boundary at the old position - its step 0 only a bar or more later, so 03 came that
   late (DIRECT JUMP, 2 s at 127 BPM) or never (TEMP JUMP: back to the old pattern before its step 0). Now a
   re-schedule call is no tick, and after one 03 goes at the next boundary (the next call with a new starting step). */
void sq_fire(int32_t t, int32_t p, int32_t step) {
  uint32_t pv, dup = 0;
  sq.fires++;
  (void)step;
  if (t < 0 || t > 11) return;
  if (SQ_PLAY != 1) { sq.lvalid = 0; sq.jumped = 0; return; }
  pv = SQ_PREV(t);
  if ((sq.lvalid >> t & 1) && pv == sq.lprev[t] && (uint32_t)p != sq.lpat[t]) {   /* a jump's re-schedule: no new step
                                          (the same step again of the same pattern stays a tick: a 1-step track) */
    dup = 1;
    sq.rescheds++;
    sq.jumped = 1;
  }
  sq.lprev[t] = (uint8_t)pv; sq.lpat[t] = (uint8_t)p; sq.lvalid |= 1u << t;
  if ((sq.sw_from & 0x100) && !dup && (pv == 0 || sq.jumped)) {   /* the new pattern's first step: step 0, or a jump's */
    sq_event(0x03, (uint8_t)(sq.sw_from & 0x7f), (uint8_t)sq.last_pat, 2, SQ_BLK);
    sq.sw_from = 0;
    sq.jumped = 0;
  }
  if (dup || pv > 127) return;
  if (!sq.on || !(sq.ticks >> t & 1)) return;
  sq_push(t, (int32_t)pv, sq_len(p, t), SQ_SPEED(t));
}

/* 1: sent (the sequencer interrupt, level 2: 0021's rules, at IPL 5). isr_send_any: also while quiet (the freeze
   report: a stuck UI task never ticks, so rui_quiet keeps the value it had) */
static int32_t isr_send_any(const uint8_t *m, int32_t n) {
  uint32_t sr;
  int32_t ok = 0;
  if (PORT_STATE != 1) return 0;
  sr = ipl_raise(0x0500);
  if (SQ_SENDER == 0 && SQ_SYSEX == 0 && TX_LEVEL + n <= 3800 && usb_free(2)) {
    MIDI_SEND(n, m);
    ok = 1;
  }
  ipl_restore(sr);
  if (!ok) sq.busy++;
  return ok;
}
static int32_t isr_send(const uint8_t *m, int32_t n) {
  return rui_quiet ? 0 : isr_send_any(m, n);
}

static void fp_word(uint8_t *o, uint32_t v) {
  o[0] = (uint8_t)(v >> 28 & 0x0f); o[1] = (uint8_t)(v >> 21 & 0x7f); o[2] = (uint8_t)(v >> 14 & 0x7f);
  o[3] = (uint8_t)(v >> 7 & 0x7f); o[4] = (uint8_t)(v & 0x7f);
}
/* A RUNNING UI task (2026-12-23, design.md "The freeze probe: where a running task is"): the context the audio interrupt took. The
   interrupt's first instruction is `linkw %fp,#-180`, so its exception frame is at its a6 + 4, exactly: <format 4..7> <vector 191:
   the audio interrupt's, INTC1's source 63> <SR>, then the interrupted PC. rui_render_in's stub keeps that a6 (fp_a6) before
   any compiled code of ours runs; core's core_render_in and stock's instructions before it leave a6 alone. (Not searched for: dead slots
   of the interrupt's own 180 bytes hold what the task left there, an old frame of the same vector too.) Then up to 8 return addresses above
   the frame: longs that point behind a call. */
#define FP_FRAME(w)  (((w) & 0xcffc2000u) == 0x42fc2000u)   /* the frame's first long; SR's supervisor bit, as every task has it */
#define FP_CODE(x)   (!((x) & 1) && (((x) >= 0x40000400u && (x) < 0x40200000u) || ((x) >= 0x47b00000u && (x) < 0x47be0000u)))   /* the OS's code or the mods' area */
uint32_t fp_a6 __attribute__((aligned(4)));
#define FP_DEEP   192                  /* longs of the task's stack looked through for return addresses */
#define FP_WAIT   6u                   /* looks (1 s) it waits for one that does not land in another interrupt */
static int32_t fp_ret(uint32_t x) {    /* a return address: a jsr (every form) or bsr before it */
  const volatile uint16_t *c = (const volatile uint16_t *)x;
  if (!FP_CODE(x)) return 0;
  return c[-3] == 0x4eb9u || c[-3] == 0x61ffu || (c[-2] >= 0x4ea8u && c[-2] <= 0x4ebbu && c[-2] != 0x4eb9u) || c[-2] == 0x6100u ||
         (c[-1] & 0xfff8u) == 0x4e90u || (c[-1] > 0x6100u && c[-1] < 0x61ffu);
}
static __attribute__((noinline)) int32_t fp_where(uint32_t *w) {   /* (apart from rin_slow, which fp_check is inlined in: that one saves no more registers for it) w[0] the PC, w[1..8] the return addresses, nearest first; 0: in another interrupt, look again */
  uint32_t i, n;
  const volatile uint32_t *p = (const volatile uint32_t *)(fp_a6 + 4u);
  if ((fp_a6 & 3) || fp_a6 < 0x40000000u || fp_a6 >= 0x48000000u - 12u || !FP_FRAME(p[0]) || !FP_CODE(p[1])) return 1;   /* not the frame: the words stay 0 */
  if ((*p & 0x0700u) && fp.spare < FP_WAIT) { fp.spare++; return 0; }
  fp.spare = 0;
  w[0] = p[1];
  p += 2;
  for (i = 0, n = 1; i < FP_DEEP && n < 9 && (uint32_t)p < 0x48000000u; ++i, ++p)
    if (fp_ret(*p)) w[n++] = *p;
  return 1;
}
static void fp_check(void) {   /* the audio interrupt: the UI task has not ticked for over 2 s */
  uint8_t m[54];
  uint32_t tcb = fp.ui_tcb, sp, w[9], s = fp.looks * 256u / 1500u;
  int32_t i, run = FP_TCB == tcb;
  if (fp.sent_look && fp.looks - fp.sent_look < FP_AGAIN) return;   /* every 5 s while it lasts */
  for (i = 0; i < 9; ++i) w[i] = 0;
  if (!run) {
    sp = *(const volatile uint32_t *)(tcb + 72u);
    if (!(sp & 1) && sp >= 0x40000000u && sp < 0x47be0000u - 48u)
      for (i = 0; i < 9; ++i) w[i] = *(const volatile uint32_t *)(sp + 4u + 4u * (uint32_t)i);   /* PC, then 8 */
  } else if (!fp_where(w)) return;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x4e; m[5] = 0x01;
  m[6] = (uint8_t)run; m[7] = (uint8_t)(s > 127 ? 127 : s);
  for (i = 0; i < 9; ++i) fp_word(m + 8 + 5 * i, w[i]);
  m[53] = 0xf7;
  if (isr_send_any(m, 54)) { fp.sent_look = fp.looks; fp.probes++; }
}

static void sq_event(uint8_t kind, uint8_t a, uint8_t b, int32_t nargs, uint32_t blk) {
  uint8_t *m, *o;
  if (sq.ev_n >= 4) { sq.ev_drops++; return; }
  m = o = sq.ev[sq.ev_n];
  *o++ = 0xf0; *o++ = 0x7d; *o++ = 0x52; *o++ = 0x54; *o++ = 0x2d; *o++ = 0x01; *o++ = kind; *o++ = a;
  if (nargs > 1) *o++ = b;
  o = blk4(o, blk);
  *o++ = 0xf7;
  sq.ev_len[sq.ev_n++] = (uint8_t)(o - m);
}

/* the clock's exit, every sequencer clock call (96 PPQN), at the clock's own level: core-ar2's ev_seq_tick (the core-ar2 port;
   until then the detour sq_end_det at 0x4009bf9e) */
void sq_end(void);
void sq_end(void) {
  uint32_t pl = SQ_PLAY, pt = (uint32_t)SQ_PAT & 0x7f, blk = SQ_BLK, t0 = TIMER, dt;
  int32_t i;
  sq.ends++;
  if (pl > 2) pl = 0;
  if (!sq.init) { sq.last_play = pl; sq.last_pat = pt; sq.init = 1; }
  if (sq.on) {
    if (pl != sq.last_play) sq_event(0x01, (uint8_t)pl, 0, 1, blk);
    if (pt != sq.last_pat) {           /* written a step ahead (trig_fire schedules the new pattern's step 0 while the
                                          old one's last step starts [measured]): 03 at that step 0 (sq_fire); stopped: now */
      if (pl == 1) sq.sw_from = 0x100 | sq.last_pat;
      else sq_event(0x03, (uint8_t)sq.last_pat, (uint8_t)pt, 2, blk);
    }
    if (pl != 1 && (sq.sw_from & 0x100)) {   /* stopped before that step: the switch is done now */
      sq_event(0x03, (uint8_t)(sq.sw_from & 0x7f), (uint8_t)pt, 2, blk);
      sq.sw_from = 0;
    }
  }
  sq.last_play = pl;
  sq.last_pat = pt;
  while (sq.ev_n) {                    /* the 2D first, in order */
    if (!isr_send(sq.ev[0], sq.ev_len[0])) return;
    sq.sentev++;
    for (i = 1; i < (int32_t)sq.ev_n; ++i) {
      int32_t k;
      for (k = 0; k < 16; ++k) sq.ev[i - 1][k] = sq.ev[i][k];
      sq.ev_len[i - 1] = sq.ev_len[i];
    }
    sq.ev_n--;
  }
  while (sq.qh != sq.qt) {             /* then the ticks, a message per audio block */
    uint8_t m[6 + 4 + 1 + 4 * 14 + 1], *o = m + 6;
    const struct sq_tick *e = &sq.q[sq.qt % SQ_NQ];
    uint32_t b = e->blk, k = 0;
    m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2c; m[5] = 0x01;
    o = blk4(o, b);
    o++;                               /* n */
    while (sq.qt + k != sq.qh && k < 14 && sq.q[(sq.qt + k) % SQ_NQ].blk == b) {
      e = &sq.q[(sq.qt + k) % SQ_NQ];
      *o++ = e->t; *o++ = e->step; *o++ = e->len; *o++ = e->spd;
      k++;
    }
    m[10] = (uint8_t)k;
    *o++ = 0xf7;
    if (!isr_send(m, (int32_t)(o - m))) break;
    sq.qt += k;
    sq.sent2c++;
  }
  dt = TIMER - t0;
  if (dt > sq.isr_max) sq.isr_max = dt;
}

/* ---- 1033: the analog pin (Mod B; rytm-teensy docs/POLYPHONY.md 5) ------------------------------------------------
 * On a pinned track (a seq track, unless 2E's flags bit 2; and the 2E pin mask's tracks: the host's poly ones) the voice's
 * analog chain is a static path for the Sidecar's audio: its amp envelope held open, its filter envelope depth 0 and its
 * VCA at velocity 127, so an EMPTY Rytm track sounds and every note's envelope is the host's. A detour at the transport
 * entry 0x4007a538 (the control frame's sender: every block path calls it after the filter and amp consumers wrote the
 * frame [code, POLYPHONY.md 5.1]) rewrites, per voice v whose owner track (0x40290dd8[v], the amp consumer's own table
 * [code: 0x401098fe]) is pinned: the amp records +168+8v / +232+8v = 0000007f 00000000 (held at 127, rate 0 [measured:
 * stock's held ATK 0 / DEC INF record; its second word stock's ATK-0 hold, mode 3], the first block 4000007f (stock's
 * trig record at ATK 0: the start command, a mode-B ramp; once); every stock retrig's
 * start command is masked by that; the filter record's first word +296+8v = 0 (stock's ENV 64: no envelope
 * [measured]); the track's velocity word 0x800067c4 + 2t = 0x7f00, which the amp consumer multiplies into the VCA words
 * +10/+26+2v every block [code: 0x401099c6; measured: VCA linear in velocity] (in a trig's own block the words are
 * rescaled x 0x7f00 / vel, so a softer trig never dips the ringing notes). The host's 46 marks pinned tracks silent: the
 * amp records then carry stock's decay (00000080, 0xb0100000 | rate: the consumer's DEC case [code: 0x40109b82], the
 * rate its table 0x401ee36c at DEC 40) every block, closing the VCA (the open voice's hiss); not silent again: one
 * start, then held. A voice that stops being pinned (the mask, an owner change of a shared voice, a hello) gets the
 * same decay until stock starts it again (a record with the start command). Shared voices follow their owner track.
 * OVR, FRQ, RES, the filter type, level, pan and sends stay stock's. */
#define PIN_OWNER(v)  (((const volatile uint8_t *)0x40290dd8u)[v])
#define PIN_VEL       ((volatile uint16_t *)0x800067c4u)
#define PIN_DECTAB    ((const uint32_t *)0x401ee36cu)   /* the consumer's DEC rates [code: 0x40109b82] */
#define PIN_ATKTAB    ((const uint32_t *)0x401ee76cu)   /* its ATK rates [code: 0x40109ae2] */
void pin_frame(uint8_t *f);
void pin_frame(uint8_t *f) {
  uint32_t m, sil, now = 0, v, t0, dt;
  if ((uint32_t)f != 0x800063c0u) return;   /* the voices' frame only (other callers send test / calibration frames) */
  G_PIN = 0;                           /* the gate: the byte first, then the mask a 2E may have written meanwhile */
  __asm__ volatile("" ::: "memory");
  m = pin.mask; sil = pin.silent;
  pin.calls++;                         /* (calls with the gate set: pin_det does not come here while it is 0) */
  if (!m && !pin.was && !pin.closing) return;
  t0 = TIMER;
  if (!pin.decay) {                    /* the amp consumer's own encodings [code: 0x40109ae2..0x40109b9c] */
    pin.decay = (PIN_DECTAB[40] & 0xfffffu) | 0xb0100000u;
    pin.attack = (PIN_ATKTAB[0] & 0xfffffu) | 0xb0000000u;
    pin.hold = (PIN_ATKTAB[0] & 0xfffffu) | 0x30000000u;
  }
  for (v = 0; v < 8; ++v) {
    uint32_t t = PIN_OWNER(v), bit = 1u << v;
    volatile uint32_t *al = (volatile uint32_t *)(f + 168 + 8 * v), *ar = (volatile uint32_t *)(f + 232 + 8 * v);
    if (t < 12 && (m >> t & 1)) {
      uint32_t vel = PIN_VEL[t];
      now |= bit;
      pin.closing &= ~bit;
      if (sil >> t & 1) {
        al[0] = ar[0] = 0x00000080u;
        al[1] = ar[1] = pin.decay;
        if (pin.open & bit) pin.closes++;
        pin.open &= ~bit;
      } else if (pin.open & bit) {     /* held: stock's ATK-0 hold (target 127, mode 3) */
        al[0] = ar[0] = 0x0000007fu;
        al[1] = ar[1] = pin.hold;
      } else {                         /* opened: stock's trig record at ATK 0 (start command, mode B ramp to 127) */
        al[0] = ar[0] = 0x4000007fu;
        al[1] = ar[1] = pin.attack;
        pin.open |= bit;
        pin.starts++;
      }
      *(volatile uint32_t *)(f + 296 + 8 * v) = 0;
      if (vel != 0x7f00u) {
        if (vel >= 0x100u) {
          volatile uint16_t *vl = (volatile uint16_t *)(f + 10 + 2 * v), *vr = (volatile uint16_t *)(f + 26 + 2 * v);
          uint32_t l = (uint32_t)*vl * 0x7f00u / vel, r = (uint32_t)*vr * 0x7f00u / vel;
          *vl = (uint16_t)(l > 0xffffu ? 0xffffu : l);
          *vr = (uint16_t)(r > 0xffffu ? 0xffffu : r);
        }
        PIN_VEL[t] = 0x7f00u;
        pin.vel_fix++;
      }
    } else {
      if (pin.was & bit) { pin.closing |= bit; pin.open &= ~bit; }
      if (pin.closing & bit) {
        if (al[0] & 0x40000000u) pin.closing &= ~bit;   /* stock starts it: stock's from here */
        else { al[0] = ar[0] = 0x00000080u; al[1] = ar[1] = pin.decay; }
      }
    }
  }
  if (now) pin.blocks++;
  pin.was = now;
  if (m | now | pin.closing) G_PIN = 1;   /* work next block too: pinned, or a voice still closing */
  dt = TIMER - t0;
  if (dt > pin.isr_max) pin.isr_max = dt;
}

/* ---- 1033: the edit reports (2D 0A), SCALE (2D 04), pattern dirty (2D 0B) ------------------------------------------
 * The stock edit functions (re/symbols.toml; rytm-teensy docs/SEQUENCER.md 2 [measured: each tied to its gesture]) are
 * wrapped (detours at their entries, below): the stock function runs, then ed_report(op, arg1, arg2, result) queues
 *   2D 0A <op> <pattern 0..127> <track 0..11 | 7F> <ok 0/1> <src 0 stock / 1 seq mode> <a0> <a1> <a2>
 * pattern = the working pattern (0x405c8d04), except COPY / PASTE / CLEAR PAT: the pattern they were given (their first
 * argument, the slot record project + 16092 + 1468 p, 0x400ae510: the BANK menu's copy 0x400406ec, paste 0x4003f296 and
 * clear 0x4003f1d8 pass the held trigs' patterns, FUNC + REC / STOP / PLAY the working one [measured, bankcopy, bankclear]),
 * track = the selected track for track / page / trig ops (they act on current_track_pattern), 7F for pattern ops;
 * ok = the function's result byte (a paste with nothing copied, an undo with nothing to undo: 0); a0..a2 a 21-bit arg:
 * the undo kind (1 clear, 2 paste: the kind the function was asked to undo), the held trig mask (src 1), CLEAR PAT 1 (the
 * pattern named is the one cleared), else 0. Ops:
 * 1 COPY PAT, 2 PASTE PAT, 3 CLEAR PAT, 4 UNDO PAT, 5 COPY TRK, 6 PASTE TRK, 7 CLEAR TRK, 8 UNDO TRK, 9 COPY PAGE,
 * 10 PASTE PAGE, 11 CLEAR PAGE, 12 UNDO PAGE, 13 COPY TRIGS, 14 PASTE TRIGS, 15 CLEAR TRIGS; 1042: 16 RELOAD PAT
 * (0x400af5e0), 17 SAVE PAT (0x400ae588), 18 RELOAD TRK (0x400af64a), 19 SAVE TRK (0x400ae614) [measured, rytm-emu: each
 * function ran once for its menu item, FUNC + SCNE's PATTERN menu and FUNC + CHRO's TRACK menu; ok their d0, not a
 * success flag]. 2D 0C FILL <held 0/1>: the
 * FILL key (seen in ev_key before stock; stock keeps it). src 1: seq mode's own
 * gesture (a host trig or PAGE held + FUNC + REC / STOP / PLAY: caught, stock does nothing, the host applies it to its
 * page / held steps). Stock's UI shows UNDO when the undo function returns 1: the host undoes when ok = 1. */
static int32_t sq_send2(uint8_t kind, const uint8_t *a, int32_t n);
enum { ED_PCOPY = 1, ED_PPASTE, ED_PCLEAR, ED_PUNDO, ED_TCOPY, ED_TPASTE, ED_TCLEAR, ED_TUNDO, ED_GCOPY, ED_GPASTE,
       ED_GCLEAR, ED_GUNDO, ED_RCOPY, ED_RPASTE, ED_RCLEAR, ED_PRELOAD, ED_PSAVE, ED_TRELOAD, ED_TSAVE };
static void ed_queue_pat(uint32_t op, uint32_t ok, uint32_t src, uint32_t arg, uint32_t pat);
static void ed_queue(uint32_t op, uint32_t ok, uint32_t src, uint32_t arg) {
  ed_queue_pat(op, ok, src, arg, (uint32_t)SQ_PAT);
}
static void ed_queue_pat(uint32_t op, uint32_t ok, uint32_t src, uint32_t arg, uint32_t pat) {
  uint8_t *e;
  ed.calls++;
  ed.dirty = 1;                        /* the pattern changed: 0B at once */
  if (!sq.on) return;
  if (ed.qh - ed.qt >= ED_NQ) { ed.drops++; return; }
  e = ed.q[ed.qh % ED_NQ];
  e[0] = (uint8_t)op;
  e[1] = (uint8_t)(pat & 0x7f);
  e[2] = op <= ED_PUNDO || op == ED_PRELOAD || op == ED_PSAVE ? 0x7f : (uint8_t)(SEL_TRACK < 12 ? SEL_TRACK : 0x7f);
  e[3] = (uint8_t)(ok ? 1 : 0);
  e[4] = (uint8_t)src;
  e[5] = (uint8_t)(arg & 0x7f); e[6] = (uint8_t)(arg >> 7 & 0x7f); e[7] = (uint8_t)(arg >> 14 & 0x7f);
  ed.qh++;
}
/* the wrappers' C half (UI task): op, the stock function's first two arguments (CLEAR PAT: the first and the third), its result (d0) */
void ed_report(int32_t op, uint32_t a1, uint32_t a2, uint32_t res);
void ed_report(int32_t op, uint32_t a1, uint32_t a2, uint32_t res) {
  uint32_t undo = op == ED_PUNDO || op == ED_TUNDO || op == ED_GUNDO;
  uint32_t pat = (uint32_t)SQ_PAT;
  uint32_t arg = undo ? (a2 & 3) : 0;
  if (op == ED_PCLEAR && !(a2 & 0xff)) { ed.calls++; ed.dirty = 1; return; }   /* not a user's clear: the loop over all 128 patterns as the +Drive is made */
  if (op == ED_PCOPY || op == ED_PPASTE || op == ED_PCLEAR) {   /* a1 = the pattern's slot record: project + 16092 + 1468 p (0x400ae510) */
    uint32_t o = a1 - (uint32_t)PROJECT() - 16092u;
    if (o < 128u * 1468u && o % 1468u == 0) {
      pat = o / 1468u;
      if (op == ED_PCLEAR) arg = 1;    /* "the pattern named is the one cleared": without it a host cannot tell (before this the report always named the working one) */
    }
  }
  ed_queue_pat((uint32_t)op, res & 0xff, 0, arg, pat);
}

/* the SCALE poll (UI tick): per track (+0x2c5 length, +0x2c7 speed index) and the pattern's (+85683 length, a BE word;
   +85690 speed; +85689 mode, 1 = per-track lengths; +85685 change length, a BE word: in that mode a queued pattern
   starts at a multiple of it [code: 0x4009baae..0x4009bada, 0x4009bfa8]) of the working pattern. 2D 04:
   <track 0..11 | 7F the pattern> <len lo7> <len hi7> <speed> <mode> [<chg lo7> <chg hi7>: the pattern's only] */
static void sc_poll(void) {
  uint32_t p = sq.sw_from & 0x100 ? sq.sw_from & 0x7f : (uint32_t)SQ_PAT & 127;   /* the playing one (as 02) */
  const volatile uint8_t *d = SQ_PATD(p);
  uint32_t t;
  for (t = 0; t < 13; ++t) {
    uint32_t len, spd, mode = d[85689];
    if (t < 12) { len = d[917 * t + 0x2c5]; spd = d[917 * t + 0x2c7]; }
    else { len = (uint32_t)d[85683] << 8 | d[85684]; spd = d[85690]; }
    if (len != ed.sc_len[t] || spd != ed.sc_spd[t] || mode != ed.sc_mode[t] ||
        (t == 12 && ((uint32_t)d[85685] << 8 | d[85686]) != ed.sc_chg)) {
      ed.sc_len[t] = len; ed.sc_spd[t] = spd; ed.sc_mode[t] = mode;
      if (t == 12) ed.sc_chg = (uint32_t)d[85685] << 8 | d[85686];
      if (ed.sc_seen) ed.sc_owed |= 1u << t;
    }
  }
  ed.sc_seen = 1;
}

/* pattern dirty: a rolling checksum of the working pattern (85760 B), 4 KB a UI tick (a pass in 1.05 s); a chunk whose
   sum moved (any writer: the trig keys, the encoders' locks, live record, SysEx, a stock edit) marks it dirty; 2D 0B
   <pattern> then goes out at most every 4 ticks (200 ms). The host refetches the pattern (its SysEx dump) on it.
   1037b: summed a long word at a time over the aligned span around the pattern (it starts at an odd address, so up to
   3 bytes of the patterns either side are in it: those change only when that pattern is written), 1024 loads a tick
   instead of 4096 byte loads [measured: 0026's UI-task time per tick, the hardware report "the UI slow with the SEQ
   page playing"; design.md 1037b] */
#define DK_CHUNK 1024u                 /* long words a tick */
static void dk_poll(void) {
  uint32_t p = (uint32_t)SQ_PAT & 127, i, k, sum = 0, n, a = (uint32_t)SQ_PATD(p);
  uint32_t a0 = a & ~3u, nw = (((a + 85760u + 3u) & ~3u) - a0) >> 2;
  const volatile uint32_t *d = (const volatile uint32_t *)a0;
  if (p != ed.dk_pat) { ed.dk_pat = p; ed.dk_pos = 0; ed.dk_init = 0; }   /* another pattern: a fresh pass (2D 02 says it) */
  k = ed.dk_pos;
  n = k * DK_CHUNK + DK_CHUNK > nw ? nw - k * DK_CHUNK : DK_CHUNK;
  d += k * DK_CHUNK;
  for (i = 0; i < n; ++i) sum = (sum << 1 | sum >> 31) + d[i];
  if ((ed.dk_init >> k & 1) && sum != ed.dk_sum[k]) ed.dirty = 1;
  ed.dk_sum[k] = sum;
  ed.dk_init |= 1u << k;
  ed.dk_pos = k + 1 >= (nw + DK_CHUNK - 1) / DK_CHUNK ? 0 : k + 1;
}

/* the UI tick's 1033 sends, after 1032's (seq mode, pattern first): SCALE, the edits, dirty; 0 when the sender is busy */
static int32_t ed_send(void) {
  uint8_t a[8];
  uint32_t t;
  for (t = 0; t < 13; ++t) {
    if (!(ed.sc_owed >> t & 1)) continue;
    a[0] = t < 12 ? (uint8_t)t : 0x7f;
    a[1] = (uint8_t)(ed.sc_len[t] & 0x7f); a[2] = (uint8_t)(ed.sc_len[t] >> 7 & 0x7f);
    a[3] = (uint8_t)(ed.sc_spd[t] & 0x7f); a[4] = (uint8_t)(ed.sc_mode[t] & 0x7f);
    a[5] = (uint8_t)(ed.sc_chg & 0x7f); a[6] = (uint8_t)(ed.sc_chg >> 7 & 0x7f);
    if (!sq_send2(0x04, a, t < 12 ? 5 : 7)) return 0;
    ed.sc_owed &= ~(1u << t);
    ed.sc_sent++;
  }
  while (ed.qt != ed.qh) {
    if (!sq_send2(0x0a, ed.q[ed.qt % ED_NQ], 8)) return 0;
    ed.qt++;
    ed.sent++;
  }
  if (ed.fill_owed) {                  /* FILL held (the key; a latched fill is not followed) */
    a[0] = (uint8_t)ed.fill;
    if (!sq_send2(0x0c, a, 1)) return 0;
    ed.fill_owed = 0;
  }
  if (ed.dirty && st.ticks - ed.dirty_tick >= 4) {
    a[0] = (uint8_t)((uint32_t)SQ_PAT & 0x7f);
    if (!sq_send2(0x0b, a, 1)) return 0;
    ed.dirty = 0;
    ed.dirty_tick = st.ticks;
    ed.dirty_sent++;
  }
  return 1;
}

/* GRID REC on: the grid object's +360 while +353 is set (0x4003625c) */
static uint32_t sq_grid(void) {
  uint32_t o = SQ_GRIDOBJ;
  const volatile uint8_t *g = (const volatile uint8_t *)o;
  if (o < 0x40000000u || o >= 0x44000000u) return 0;
  return g[353] && g[360] ? 1 : 0;
}

/* GRID REC off as stock's RECORD key does it (its handler 0x400418da: live record off, then the grid object's own toggle, which
   also ends step record, lets the held trigs go and tells the object's views) */
#define REC_LIVE_SET ((void (*)(void *, int32_t))0x4003638au)
#define REC_GRID_TOG ((void (*)(void *))0x40036304u)
#define REC_PAD0     ((void (*)(void *))0x40036040u)     /* +76 back to 0 (a pad sets it in step record [measured]) */
static void rec_off(void) {
  void *o = (void *)SQ_GRIDOBJ;
  uint32_t step;
  if (!sq_grid()) return;
  step = ((const volatile uint8_t *)o)[362];   /* step record (RECORD + STOP): RECORD's other branch, 0x40041896 */
  REC_LIVE_SET(o, 0);
  REC_GRID_TOG(o);
  if (step) REC_PAD0(o);
  sq.recoffs++;
}

static int32_t sq_send2(uint8_t kind, const uint8_t *a, int32_t n) {
  uint8_t m[16];
  int32_t i, k = 0;
  m[k++] = 0xf0; m[k++] = 0x7d; m[k++] = 0x52; m[k++] = 0x54; m[k++] = 0x2d; m[k++] = 0x01; m[k++] = kind;
  for (i = 0; i < n; ++i) m[k++] = a[i];
  m[k++] = 0xf7;
  if (!send(m, k)) return 0;
  sq.s2d++;
  return 1;
}

/* the pattern stock plays after this one (128 or more: none, or not known), as its provider 0x40099e70 will say it at the
   end of the loop. A song's section end (its repeats, then the next section) is not followed: none. */
#define SQ_NONE 0xffffffffu
static uint32_t sq_word(const volatile uint8_t *w) { return (uint32_t)w[0] << 8 | w[1]; }
static uint32_t sq_row_next(void) {
  int32_t q = SQ_ROWQ;
  uint32_t r = SQ_ROW, m = SQ_CHMODE;
  if (q >= 0) r = (uint32_t)q;
  else if (m) {
    const volatile uint8_t *w = SQ_ROWS + 20u * r;
    if (r > 255) return SQ_NONE;
    r = sq_word(w);
    if (r & 0x8000u) {                 /* the section's last row: a chain starts it again */
      uint32_t s = sq_word(w + 4);
      if (m != 1 || s > 63) return SQ_NONE;
      r = sq_word(SQ_SECT1(s));
    }
  }
  return r > 255 ? SQ_NONE : sq_word(SQ_ROWS + 20u * r + 18);
}
static uint32_t sq_next(void) {
  uint32_t n = sq_row_next();
  /* (last: the sequencer's interrupt may have moved the row on meanwhile, a few ticks before the pattern) */
  return SQ_PLAY == 1 && SQ_SCHED ? (uint32_t)(int32_t)SQ_PATQ : n;
}

/* the UI task, every tick */
static void sq_tick(void) {
  uint32_t g = sq_gen, v, mode, trk = SEL_TRACK, b;
  uint8_t a[9];
  if (g != sq.seen && !(g & 1)) {      /* a 2E */
    uint8_t q[7];
    int32_t i;
    for (i = 0; i < 7; ++i) q[i] = sq_req[i];
    if (sq_gen == g) {
      sq.seen = g;
      sq.mask = ((uint32_t)q[0] | (uint32_t)q[1] << 7) & 0xfffu;
      sq.ticks = sq.mask | (((uint32_t)q[3] | (uint32_t)q[4] << 7) & 0xfffu);
      pin.mask = ((q[2] & 4) ? 0 : sq.mask) | (((uint32_t)q[5] | (uint32_t)q[6] << 7) & 0xfffu);   /* 1033 */
      G_PIN = 1;                       /* after the mask: pin_frame looks at the next voice frame */
      if (!sq.on || (q[2] & 2)) { sq.owed = Q_ALL; sq.resyncs++; ed.sc_owed = 0x1fffu; ed.fill_owed = 1; }   /* 1033: + SCALE, FILL */
      sq.on = 1;
    }
  }
  if (!sq.on) { sq.mode = 0; return; }
  mode = trk < 12 && (sq.mask >> trk & 1) && sq_grid();
  if (mode != sq.mode || (mode && trk != sq.mode_track)) { sq.mode = mode; sq.mode_track = trk; sq.owed |= Q_MODE; }
  v = sq_next();
  b = (uint32_t)SQ_PAT & 0x7f;
  if (sq.sw_from & 0x100) {            /* 1033: the active pattern is written a step before the switch (its 03 at the new
                                          step 0): until that 03 the playing pattern is still the old one, the new the next */
    v = b;
    b = sq.sw_from & 0x7f;
  }
  v = v < 128 && v != b ? v : 0x7f;
  if (b != sq.pat || v != sq.next) { sq.pat = b; sq.next = v; sq.owed |= Q_PAT; }
  v = REC_ACTIVE(REC_STATE()) ? 1 : 0;
  b = sq_grid();
  if (v != sq.live || b != sq.grid) { sq.live = v; sq.grid = b; sq.owed |= Q_REC; }
  v = SQ_TEMPO & 0x1fffff;
  if (v != sq.tempo) { sq.tempo = v; sq.owed |= Q_TEMPO; }
  v = ((uint32_t)SQ_MUTES[0] << 8 | SQ_MUTES[1]) & 0x1fff;
  if (v != sq.mutes) { sq.mutes = v; sq.owed |= Q_MUTES; }
  v = ((uint32_t)SQ_SOLOS[0] << 8 | SQ_SOLOS[1]) & 0x1fff;   /* 1049 */
  if (v != sq.solos) { sq.solos = v; sq.owed |= Q_SOLO; }
  v = SQ_PLAY;
  if (v == 1 && st.ticks - sq.pos_tick >= 20) sq.owed |= Q_POS;
  if (sq.owed & Q_MODE) {
    a[0] = (uint8_t)sq.mode; a[1] = sq.mode ? (uint8_t)sq.mode_track : 0x7f;
    if (!sq_send2(0x08, a, 2)) return;
    sq.owed &= ~(uint32_t)Q_MODE;
  }
  if (sq.owed & Q_TRANS) {             /* a resync's: the state now (the moment's own goes from the interrupt) */
    a[0] = (uint8_t)(v > 2 ? 0 : v);
    blk4(a + 1, SQ_BLK);
    if (!sq_send2(0x01, a, 5)) return;
    sq.owed &= ~(uint32_t)Q_TRANS;
  }
  if (sq.owed & Q_PAT) {
    a[0] = (uint8_t)sq.pat; a[1] = (uint8_t)sq.next;
    if (!sq_send2(0x02, a, 2)) return;
    sq.owed &= ~(uint32_t)Q_PAT;
  }
  if (sq.owed & Q_MUTES) {
    a[0] = (uint8_t)(sq.mutes & 0x7f); a[1] = (uint8_t)(sq.mutes >> 7 & 0x3f);
    if (!sq_send2(0x05, a, 2)) return;
    sq.owed &= ~(uint32_t)Q_MUTES;
  }
  if (sq.owed & Q_SOLO) {              /* 1049: the host follows solo as it follows the mutes */
    a[0] = (uint8_t)(sq.solos & 0x7f); a[1] = (uint8_t)(sq.solos >> 7 & 0x3f);
    if (!sq_send2(0x0d, a, 2)) return;
    sq.owed &= ~(uint32_t)Q_SOLO;
  }
  if (sq.owed & Q_REC) {
    a[0] = (uint8_t)sq.live; a[1] = (uint8_t)sq.grid;
    if (!sq_send2(0x06, a, 2)) return;
    sq.owed &= ~(uint32_t)Q_REC;
  }
  if (sq.owed & Q_TEMPO) {
    a[0] = (uint8_t)(sq.tempo >> 14 & 0x7f); a[1] = (uint8_t)(sq.tempo >> 7 & 0x7f); a[2] = (uint8_t)(sq.tempo & 0x7f);
    if (!sq_send2(0x07, a, 3)) return;
    sq.owed &= ~(uint32_t)Q_TEMPO;
  }
  if (sq.owed & Q_POS) {
    blk4(a, SQ_BLK);
    a[4] = (uint8_t)(v > 2 ? 0 : v); a[5] = (uint8_t)((SQ_MSTEP - 1) & 0x7f); a[6] = sq_cap(sq.drops);
    if (!sq_send2(0x09, a, 7)) return;
    sq.owed &= ~(uint32_t)Q_POS;
    sq.pos_tick = st.ticks;
  }
  sc_poll();                           /* 1033: SCALE, the edits, dirty */
  dk_poll();
  ed_send();
}

/* the hello (and the port going down): the host must say again what it sequences */
static void sq_forget(void) {
  sq.on = 0;
  sq.mask = 0;
  pin.mask = 0;                        /* 1033: every pinned voice closes (the transport hook's closing) */
  pin.silent = 0;
  G_PIN = 1;                           /* pin_frame looks once (and keeps the gate while a voice closes) */
  sq.ticks = 0;
  sq.owed = 0;
  sq.mode = 0;
}

/* ---- 1038: the source banks' list (rytm-teensy docs/SRC-BANKS.md; design.md "1038") ------------------------------
 * GRANULAR SRC, WAVETABLE TBL, MULTISAMPLE INST: P1's word = index << 8 | bank << 5 (index 0..127, bank 0..7 = A..H).
 * Turning knob A on the SRC view of such a track (the host draws the view: sv.show) opens the Sidecar's list, as stock's
 * SMPL knob D opens its SAMPLE SLOT list [measured, rytm-emu: the first turn opens it on the current entry without moving,
 * later turns move the cursor, NO closes with nothing changed, the list stays open without a key]. The turn that opens it
 * is not stock's (the value does not move); the host draws the list over the view (its frames, as the view's):
 *   Rytm -> host  4A 1 <track> <on> <hi> <lo> <why>   on 1: opened (why 0, a turn of knob A), hi.lo P1's 14-bit value then;
 *                                                     on 0: closed - why 1 YES (the host commits its cursor with 48 ..
 *                                                     <flags 1>), 2 NO, 3 another knob turned, 4 another key, 5 the view
 *                                                     ended (a page, a track or machine change, the TRK + YES page, the
 *                                                     host gone); hi.lo P1 then
 * While it is open: knob A's turns go to the host (32 0 ...), LEFT RIGHT UP DOWN too (31, press and release: bank -/+,
 * row -/+); YES and NO close it (4A 0 1 / 2; their release eaten); another knob or key closes it (4A 0 3 / 4) and goes
 * to stock as before. Transport, pads, trig keys and FUNC stay stock's and keep it open. Trigs held at the YES (GRID REC,
 * the grid object's 64-bit held-trig bitmap +0x158 / +0x15c [measured, rytm-emu: T1 T2 T4 T7 T9 held -> 0x14b]) make the
 * host's 48 (flags bit 0) a p-lock of P1 on those steps (track_lock_set, fine), not a kit write. Seq mode with a trig
 * held keeps 1032's rule (the turns are the host's anyway: no list).
 * 1045, 7h: DSP SAMPLE's SMP (P11, word 19, record 441: index << 8 | bank << 5 like P1 above, the SAMPLES pool's eight
 * banks) is knob A of its SRC page as the others' P1, so the same turn opens the same list (4A with P11's value, the host's
 * 32 0, the 48 naming P11; with trigs held it locks P11, k 19). ENG is knob D of its SMPL page; the words did not move.
 * 1049: FUNC + YES on the SRC view of such a track or of a DSP SAMPLE track (the host draws the view, the list closed;
 * the hardware pass 2026-10-23: "FUNC + YES on DSP SAMPLE's SRC page opens nothing", the pool empty so SMP only stepped
 * through empty rows) opens the list on the current entry (4A 1 .. why 0; DSP SAMPLE: P11) with the host's file
 * browser at once (4A 3 .. why 6: the host aims it at the first free row of the bank when the entry is OFF). Then as
 * 1040's FUNC + YES in the list: YES on a file sets the row, the list stays; YES commits it (48). The YES is eaten (its
 * release too); stock 1.73 binds nothing to FUNC + YES there. */
#define LS_NQ 4
static struct {
  uint8_t on, track, mach, pad;
  uint8_t q[LS_NQ][6];                 /* 4A owed: track on hi lo why param (TBLB: 12 for P13's list, else 0: no 6th byte) */
  uint32_t qn;
  uint32_t down;                       /* the nav keys 0x40..0x45 pressed while open: their releases (to the host / eaten) */
  uint32_t fwd;                        /* 1040: of those, the ones whose press went to the host (31): their release too */
  uint32_t browse, br_ack, br_tick, br_gen, browses, br_timeouts;   /* 1040: FUNC + YES's file browser (the host's) */
  uint32_t lk_lo, lk_hi, lk_track, lk_tick;   /* the trigs held at the last YES (steps 0..31, 32..63), its track, tick */
  uint32_t opens, closes, turns, keys, drops, locks, why[6];   /* diagnostics */
  uint8_t p, knob;                     /* 1045: the list's parameter (0 P1, 10 DSP SAMPLE's P11), the knob that opened it */
  uint32_t tick0;                      /* its open tick */
  uint32_t srcyes;                     /* 1049: lists opened by FUNC + YES on the SRC view (the browser at once) */
  uint32_t nd_hello;                   /* TBLB: st.hellos + 1 of a host that announced but drew no P13 list (none: 0) */
} ls __attribute__((section(".bss"), aligned(4)));
#define LS_HELD_HI(o) (*(const volatile uint32_t *)((o) + 0x158u))
#define LS_HELD_LO(o) (*(const volatile uint32_t *)((o) + 0x15cu))
/* 1027e: the first step held now in GRID REC (stock's own held steps, as its lock page has them), -1 none */
static int32_t sv_held_step(void) {
  uint32_t o = SQ_GRIDOBJ, h;
  int32_t i;
  if (o < 0x40000000u || o >= 0x44000000u || !sq_grid()) return -1;
  h = LS_HELD_LO(o);
  if (h) { for (i = 0; !(h >> i & 1); ++i) ; return i; }
  h = LS_HELD_HI(o);
  if (h) { for (i = 0; !(h >> i & 1); ++i) ; return 32 + i; }
  return -1;
}
#define PAT_LEN       ((rec_fn)0x400c04b8u)   /* pattern_length(track pattern) */
#define CU_WT_M 46    /* WAVETABLE, GRANULAR, MULTISAMPLE (CU_WT / CU_GR / CU_MS below) */
#define CU_GR_M 47
#define CU_MS_M 52
#define CU_CP_M 49    /* 1051: CHOP's SRC is a SAMPLES row too (the bank list, its browser) */

/* 0.4.0: 6-OP FM (40) and JUNO (41) too when the host says it draws their preset list (its 4A 7F 1 at each 29); else, an older
   host or no frame, their own stepped PAT knob (0029) */
static int32_t ls_banked(uint32_t m) { return m == CU_WT_M || m == CU_GR_M || m == CU_MS_M || m == CU_CP_M ||
                                             ((m == 40 || m == 41) && ls_host_presets); }
#define TBLB_P 12     /* TBLB: WAVETABLE's table B (P13, SMPL knob E): the P13 list's parameter byte and its sound index - 9 */
static void ls_queue(uint8_t on, uint8_t why) {
  uint16_t v = sv_word(ls.track, ls.p, -1);
  if (ls.qn >= LS_NQ) { ls.drops++; return; }
  ls.q[ls.qn][0] = ls.track; ls.q[ls.qn][1] = on; ls.q[ls.qn][2] = (uint8_t)(v >> 7); ls.q[ls.qn][3] = (uint8_t)(v & 0x7f);
  ls.q[ls.qn][4] = why;
  ls.q[ls.qn][5] = ls.p == TBLB_P ? TBLB_P : 0;
  ls.qn++;
}

#define LS_PREV_KNOB 7                 /* 0.5.0: knob H, the host's browser's preview level (ls_enc) */

/* in flush(), after the 30, before the keys and turns */
static int32_t ls_flush(void) {
  uint32_t i, k;
  for (k = 0; k < ls.qn; ++k) {
    uint8_t m[13] = {0xf0, 0x7d, 0x52, 0x54, 0x4a, 0x01, ls.q[k][0], ls.q[k][1], ls.q[k][2], ls.q[k][3], ls.q[k][4], 0xf7, 0};
    if (ls.q[k][5]) { m[11] = ls.q[k][5]; m[12] = 0xf7; }   /* TBLB: P13's list names its parameter; every other frame is the 12 bytes */
    if (!send(m, ls.q[k][5] ? 13 : 12)) break;
  }
  for (i = k; i < ls.qn; ++i) { int32_t j; for (j = 0; j < 6; ++j) ls.q[i - k][j] = ls.q[i][j]; }
  ls.qn -= k;
  return ls.qn == 0;
}

static void ls_close(uint8_t why) {
  if (!ls.on) return;
  ls.on = 0;
  ls.browse = 0;                       /* 1040: the host's browser ends with the list (its 4A 0 tells it) */
  ls.closes++;
  ls.why[why < 6 ? why : 5]++;
  ls_smpl = 0;                         /* TBLB: the view over the SMPL page ends with it */
  st.acc[ls.knob] = 0;                 /* turns not yet sent belong to the list that closed */
  st.acc[LS_PREV_KNOB] = 0;            /* (and knob H's, the browser's preview level) */
  ls_queue(0, why);
}

/* TBLB: may knob E (or FUNC + YES) open P13's list here: WAVETABLE's SMPL page, not covered, the host up and having said it
   draws that list (4A 7D 1 since the last hello): else knob E stays stock's banked step */
static int32_t ls_p13(void) {
  int32_t t = SEL_TRACK;
  return ls_host_p13 && t <= 11 && sv.spage == 1 && MACHINE_OF(t) == CU_WT_M && mr_vb(t, CU_WT_M) != 0x7f && !st.active &&
         !st.splash_on && PORT_STATE == 1 && sv.idle < TIMEOUT_TICKS && commits && ls.nd_hello != st.hellos + 1;
}

static void ms_say(const char *t);
/* ev_enc, the page closed: 1 the list's (the turn eaten) */
static int32_t ls_enc(int32_t idx, int32_t delta) {
  if (ls.on && ls.browse && ls.mach != 40 && ls.mach != 41 && idx == LS_PREV_KNOB) {   /* 0.5.0: knob H in the host's
                                       sample browser, its preview level (FM's / JUNO's preset browser: as any knob) */
    st.acc[LS_PREV_KNOB] += delta;
    flush();
    return 1;
  }
  if (ls.on && idx != ls.knob) { ls_close(3); return 0; }
  if ((idx != 0 && idx != 4) || st.splash_on) return 0;
  if (!ls.on) {
    if (idx == 0 && sv.on && sv.show && (ls_banked(sv.mach) || SMP_M(sv.mach))) {   /* 7h: DSP SAMPLE's knob A is SMP (P11); 0.5.0 SAMPLER's */
      ls.track = sv.track; ls.mach = sv.mach; ls.p = SMP_M(sv.mach) ? DSPS_P : 0;
    } else if (idx == 4 && ls_p13()) {   /* TBLB: knob E on WAVETABLE's SMPL page */
      ls.track = (uint8_t)SEL_TRACK; ls.mach = CU_WT_M; ls.p = TBLB_P;
      ls_smpl = (uint32_t)ls.track + 1;
    } else return 0;
    if (ms.on && ms.side) {            /* 0.5.2 rc4: under a held MORPH side the source is NOT LOCKABLE (a morph of it
                                          would sweep through the pool): no list, the turn eaten, the source unchanged */
      ls_smpl = 0;
      if (!delta) return 0;            /* (1046's UP + SRC asks with 0: nothing to say) */
      ms.nolock++;
      ms_say("NOT LOCKABLE");
      return 1;
    }
    ls.on = 1; ls.knob = (uint8_t)idx; ls.tick0 = st.ticks;
    ls.opens++;
    ls_queue(1, 0);
    flush();
    return 1;                          /* the opening turn moves nothing (as stock's list) */
  }
  st.acc[ls.knob] += delta;
  ls.turns++;
  flush();
  return 1;
}

/* ev_key, the page closed, a press: 1 the list's */
static int32_t ls_key(uint32_t code) {
  if (!ls.on) return 0;
  if (code >= K_NAV0 && code <= K_NAV1) {
    uint32_t fn = BIT(st.stock_down, K_FUNC) || BIT(st.both_down, K_FUNC) || BIT(st.our_down, K_FUNC);
    ls.down |= 1u << (code - K_NAV0);
    /* 1040: FUNC + YES on a row: the host's file browser for that row (4A on 3; stock's sample list has the same
       Fn + YES hint). YES's press and release are eaten; stock had FUNC alone (nothing on its own). Until the host
       answers 4A <track> 1 (within a second, else the list's YES / NO again: an older host) and while its browser is
       open, YES and NO go to the host as 31 like LEFT RIGHT UP DOWN; its 4A <track> 0 gives them back to the list. */
    if (code == K_YES && !ls.browse && fn) {
      ls.browse = 1; ls.br_ack = 0; ls.br_tick = st.ticks; ls.br_gen = ls_in_gen; ls.browses++;
      ls_queue(3, 0);
      flush();
      return 1;
    }
    /* 0.5.0: FUNC + NO in a sample list is the host's (below); in FM's / JUNO's preset list it closes as NO */
    if ((code == K_YES || (code == K_NO && (!fn || ls.mach == 40 || ls.mach == 41))) && !ls.browse) {
      if (code == K_YES) {             /* the trigs held now: the host's 48 (flags 1) locks them */
        uint32_t o = SQ_GRIDOBJ;
        ls.lk_lo = ls.lk_hi = 0;
        if (o >= 0x40000000u && o < 0x44000000u && sq_grid()) { ls.lk_lo = LS_HELD_LO(o); ls.lk_hi = LS_HELD_HI(o); }
        ls.lk_track = ls.track;
        ls.lk_tick = st.ticks;
      }
      ls_close(code == K_YES ? 1 : 2);
      flush();
      return 1;
    }
    ls.keys++;
    ls.fwd |= 1u << (code - K_NAV0);
    queue_key(code, fn ? 2 : 1);       /* 0.5.0 (browser FUNC): FUNC held -> 31 <code> 2 (an older host reads a press) */
    flush();
    return 1;
  }
  if (code <= 0x0f || code == K_FUNC || (code >= K_REC && code <= K_STOP) || (code >= K_PAD0 && code <= K_PAD1)) return 0;
  ls_close(4);
  return 0;
}

/* ev_key, a release: 1 eaten (a nav key pressed while the list was open: LEFT..DOWN's release to the host) */
static int32_t ls_release(uint32_t code) {
  if (code < K_NAV0 || code > K_NAV1 || !(ls.down >> (code - K_NAV0) & 1)) return 0;
  ls.down &= ~(1u << (code - K_NAV0));
  if (ls.fwd >> (code - K_NAV0) & 1) { ls.fwd &= ~(1u << (code - K_NAV0)); queue_key(code, 0); flush(); }
  return 1;
}

/* the UI tick, after sv_tick: the view gone (another page, a cover, another track or machine, the page, the host gone) */
static void ls_tick(void) {
  /* 1045: opened on the SMPL page the view comes on a tick after (29 1) and shows at the host's first frame: closed
     when it never showed within a second (a host that draws nothing: knob E stock's until the next hello), or stopped showing */
  if (ls.on && ls_smpl && !sv.show && sv.on && !sv.covered && sv.track == ls.track && !st.active &&
      commits == sv.base && st.ticks - ls.tick0 <= 20) {
    /* TBLB: P13's list opened on the SMPL page: the view came on this tick, the host's first frame is on its way */
  } else if (ls.on && (!sv.on || !sv.show || sv.track != ls.track || sv.mach != ls.mach || st.active)) {
    if (ls_smpl && commits == sv.base && st.ticks - ls.tick0 > 20) ls.nd_hello = st.hellos + 1;   /* TBLB: it drew nothing: not asked again until the next hello */
    ls_close(5);
  }
  if (ls_in_gen != ls.br_gen) {        /* 1040: the host's 4A <track> <browse> */
    uint32_t v = ls_in_v;
    ls.br_gen = ls_in_gen;
    if (ls.on && (v >> 8) == ls.track) {
      if (ls.browse && !(v & 1)) st.acc[LS_PREV_KNOB] = 0;   /* knob H's turns not yet sent: the browser's that ended */
      ls.browse = v & 1; ls.br_ack = 1;
    }
  }
  if (ls.browse && !ls.br_ack && st.ticks - ls.br_tick > 20) { ls.browse = 0; ls.br_timeouts++; st.acc[LS_PREV_KNOB] = 0; }   /* no answer in 1 s */
}

/* 1046, the UI tick after ls_tick: UP + SRC's list, opened once the view shows the host's frame for that track (or,
   as the knob's first turn opens it; given up after a
   second, or when the page, another track or a list came first */
static void u46_tick(void) {
  int32_t ok;
  if (!u46.src_t) return;
  if (ls.on || st.active || st.ticks - u46.src_t > 20 || SEL_TRACK > 11 || MACHINE_OF(SEL_TRACK) != u46.src_m ||
      (ms.on && ms.side)) {            /* 0.5.2 rc4: asked under a held MORPH side: dropped (no list after it lets go) */
    u46.src_t = 0;
    return;
  }
  ok = sv.on && sv.show && sv.track == SEL_TRACK && sv.mach == u46.src_m;
  if (ok && ls_enc(0, 0)) { u46.src_t = 0; u46.src_lists++; }
}

/* 48 with flags bit 0 (the list's commit), in wr_tick: lock P1 on the steps held at the YES (one second at most ago, the
   same track); 0 locked, 3 the pattern's lock slots full (nothing written), -1 nothing held (a kit write) */
static int32_t ls_lock(int32_t t, int32_t v, int32_t ix) {   /* 1045: ix the sound index (9 P1, 19 DSP SAMPLE's SMP) */
  uint8_t *blk, *pool, *mirror, *live;
  int32_t s, len, j, ty = LOCK_TYPE(ix), used = 0, have = 0;
  if ((!ls.lk_lo && !ls.lk_hi) || (int32_t)ls.lk_track != t || st.ticks - ls.lk_tick > 20) return -1;
  blk = (uint8_t *)PAT_TRACK(PAT_ACTIVE(PROJECT()), t);
  pool = *(uint8_t **)(blk + 44);
  if (!pool) return -1;
  live = (uint8_t *)((vpp_fn)(*(void ***)pool)[10])(pool);
  mirror = *(uint8_t **)(pool + 0x20);
  if (mirror) {                        /* stock's mirror refuses a new (type, track) past 71 slots: check first (1030's rule) */
    for (j = 0; j < 72; ++j) {
      if (mirror[66 * j] != 0xff && mirror[66 * j + 1] != 0xff) used++;
      if (mirror[66 * j] == (uint8_t)ty && mirror[66 * j + 1] == t) have = 1;
    }
    if (!have && used + 2 > 71) return 3;
  }
  (void)live;
  len = PAT_LEN(blk);
  if (len > 64) len = 64;
  for (s = 0; s < len; ++s)
    if ((s < 32 ? ls.lk_lo >> s : ls.lk_hi >> (s - 32)) & 1) { LOCK_SET(blk, s, ix, v, 1); ls.locks++; }
  ls.lk_lo = ls.lk_hi = 0;
  return 0;
}

/* ---- 1048: POLY CONFIG in stock's track menu (FUNC + CHRO) -------------------------------------------------------
 * The track menu (TrackMenuView, vtable 0x401ec0fc) is built once, at boot, by its constructor 0x400f9b38, called from
 * one site, 0x400cb5b8 (jsr; `this` in d6, also pushed) [code; measured, rytm-emu rui1048base cold boot: the break at
 * 0x400cb5be is reached once, a7 = 0x41bfad40 = the new view]. Its items are a vector of shared_ptr<MenuItem> at +4,
 * each built from four std::function objects (label, action, icon, empty) by menu_item_ctor 0x40072f50 and appended by
 * 0x40072786 (re/symbols.toml, 0012's and 0021's items the same way). After 0021's U1..U5 (its own detour in the
 * constructor's epilogue) the menu reads TRIGS SETUP, PAD SCALE, RELOAD TRACK, SAVE TRACK, U1 .. U5 [measured].
 * pm_menu_det (a detour at the caller's `lea %sp@(24),%sp; tstl %d6` after the constructor returned, registry) appends
 * POLY CONFIG last, the same way, with SAVE TRACK's std::function managers (their captures match: nothing for the label
 * and icon, the menu for the action); the stock items and 0021's are untouched. The detour is the constructor's caller,
 * not its epilogue, so 0012's and 0021's chain there stays as it is and nothing names another mod.
 * YES on it (pm_pick, the UI task, as any menu action): a sound track selected and a host there that has drawn (the
 * port up and a commit since the port's first hello: an idle host sends nothing while the page is closed, so no
 * timeout is tested; rui_e2e polycfg with the real core) -> the menu closes (its vtable +128, as SAVE TRACK's
 * action closes it) and the next tick opens the page on 30 page PG_POLY + track (with the page already open, aside
 * under the menu: the 30 again). Otherwise a popup says why (NO SIDECAR / SOUND TRACKS ONLY) and the menu stays. */
struct pm_fn { void *storage; uint32_t pad; void *manager; void *invoker; };   /* std::function, 16 B */
#define PM_ITEM_CTOR ((void (*)(void *, struct pm_fn *, struct pm_fn *, struct pm_fn *, struct pm_fn *, int32_t, int32_t))0x40072f50u)
#define PM_APPEND     ((void (*)(void *, void *))0x40072786u)
#define PM_FN_DTOR    ((void (*)(struct pm_fn *))0x401709c6u)
#define PM_NEW        ((void *(*)(uint32_t))0x400829d4u)
#define PM_STR        ((void (*)(void *, const char *, void *))0x401bcd4cu)
#define PM_STR_DTOR   ((void (*)(void *))0x401bb29cu)
#define PM_POPUP      ((void (*)(void *, void *))0x400766e8u)
#define PM_SHOW       ((void (*)(void *, void *, int32_t))0x400793f6u)
#define PM_SP_RELEASE ((void (*)(void *))0x40170a0cu)
#define PM_MGR_LABEL  ((void *)0x400f9a38u)   /* SAVE TRACK's managers (re/symbols.toml) */
#define PM_MGR_ACTION ((void *)0x400f9a8au)
#define PM_MGR_ICON   ((void *)0x400f9ae6u)
#define PM_SP_VT      0x401ccab4u             /* shared_ptr's control block vtable, as SAVE TRACK's popup */
const char pm_text[] = "POLY CONFIG";        /* the item (pm_label, below) */
static const char pm_t_none[] = "NO SIDECAR";
static const char pm_t_track[] = "SOUND TRACKS ONLY";
extern const uint8_t pm_label[], pm_action[], pm_icon[];
void pm_menu_add(void *menu);
void pm_pick(void *menu);

void pm_menu_add(void *menu) {
  struct pm_fn f[4];
  void **cap, *item;
  int32_t i;
  if (!menu) return;                   /* (the constructor's caller tests d6 the same way) */
  for (i = 0; i < 4; ++i) f[i].storage = f[i].manager = f[i].invoker = 0, f[i].pad = 0;
  f[0].storage = PM_NEW(1); f[0].manager = PM_MGR_LABEL; f[0].invoker = (void *)pm_label;
  cap = (void **)PM_NEW(4);
  f[2].storage = PM_NEW(1); f[2].manager = PM_MGR_ICON; f[2].invoker = (void *)pm_icon;
  item = PM_NEW(0x54);
  if (!f[0].storage || !cap || !f[2].storage || !item) return;   /* the heap is out at boot: no item */
  *cap = menu;
  f[1].storage = cap; f[1].manager = PM_MGR_ACTION; f[1].invoker = (void *)pm_action;
  PM_ITEM_CTOR(item, &f[0], &f[1], &f[2], &f[3], -1, 8);
  PM_APPEND(menu, item);
  for (i = 3; i >= 0; --i) PM_FN_DTOR(&f[i]);
  pm.adds++;
}

/* A popup over the menu, as SAVE TRACK shows its own (a std::string, the popup, a shared_ptr, the view manager +100). */
static void pm_popup(void *menu, const char *text) {
  uint32_t str[2], sp[2], *cb;
  char alloc;
  void *p;
  PM_STR(str, text, &alloc);
  p = PM_NEW(0xa0);
  cb = (uint32_t *)PM_NEW(0x10);
  if (p && cb) {
    PM_POPUP(p, str);
    cb[0] = PM_SP_VT; cb[1] = 1; cb[2] = 1; cb[3] = (uint32_t)p;
    sp[0] = (uint32_t)p; sp[1] = (uint32_t)cb;
    PM_SHOW(((void **)menu)[25], sp, 0);
    PM_SP_RELEASE(&sp[1]);
  }
  PM_STR_DTOR(str);
}

void pm_pick(void *menu) {
  uint32_t t = SEL_TRACK;
  pm.picks++;
  if (t > 11) { pm.notrack++; pm_popup(menu, pm_t_track); return; }
  if (!(PORT_STATE == 1 && commits != pm.c_hello)) { pm.nohost++; pm_popup(menu, pm_t_none); return; }
  pm.owed = t + 1;
  (*(void (**)(void *))(*(uint8_t **)menu + 128))(menu);   /* close the menu (its vtable +128) */
}

/* the tick after the pick: the page opens on that track's POLY CONFIG (or goes there, open and stepped aside) */
static void pm_tick(void *ctrl) {
  uint32_t o = pm.owed;
  uint8_t pg;
  if (!o) return;
  pm.owed = 0;
  pg = (uint8_t)(PG_POLY + o - 1);
  if (ls.on) ls_close(4);
  st.seq_view = 0;
  if (st.active) { report_mode(1, R_USER, pg); pm.hints++; }
  else { enter(ctrl, R_USER, pg); pm.opens++; }
}

/* the thunks: the detour after the constructor's call (`this` in d6; d0 / d1 / a0 / a1 are free there: the constructor
   returned), its displaced `lea %sp@(24),%sp; tstl %d6` and the rejoin at the `beqs` that tests it; the label's invoker
   (a0: the std::string to build, as SAVE TRACK's label takes it); the action's (sp + 4: the functor, its storage the
   menu); the icon (none) */
__asm__(
    "  .text\n"
    "  .globl pm_menu_det, pm_label, pm_action, pm_icon\n"
    "  .align 2\n"
    "pm_menu_det:\n"
    "  move.l %d6,-(%sp)\n"
    "  jsr pm_menu_add\n"
    "  addq.l #4,%sp\n"
    "  lea 24(%sp),%sp\n"
    "  tst.l %d6\n"
    "  jmp 0x400cb5c4\n"
    "  .align 2\n"
    "pm_label:\n"
    "  link.w %fp,#-4\n"
    "  move.l %a2,-(%sp)\n"
    "  move.l %a0,%a2\n"
    "  pea -1(%fp)\n"
    "  pea pm_text\n"
    "  move.l %a2,-(%sp)\n"
    "  jsr 0x401bcd4c\n"
    "  lea 12(%sp),%sp\n"
    "  move.l %a2,%d0\n"
    "  move.l (%sp)+,%a2\n"
    "  unlk %fp\n"
    "  rts\n"
    "  .align 2\n"
    "pm_action:\n"
    "  move.l 4(%sp),%a0\n"
    "  move.l (%a0),%a0\n"
    "  move.l (%a0),-(%sp)\n"
    "  jsr pm_pick\n"
    "  addq.l #4,%sp\n"
    "  rts\n"
    "  .align 2\n"
    "pm_icon:\n"
    "  rts\n");

/* big-ram: zero each buffer of the DDR region (it holds noise at power-on). The assembler refuses a registry claim
   smaller than its buffer. One ZERO() a DDR() line. */
static void ram_zero(void *a, uint32_t n) {
  volatile uint32_t *p = a;
  for (n = (n + 3) >> 2; n; --n) *p++ = 0;   /* (m68k aligns ints to 2: a size may be 2 mod 4) */
}
#define ZERO(name, claim) ram_zero((void *)&name, sizeof name)
static void ram_init(void) {
  ZERO(shadow, RUI_SHADOW); ZERO(staging, RUI_STAGING); ZERO(comp, RUI_COMP); ZERO(comp_in, RUI_COMP_IN);
  ZERO(txt_st, RUI_TXT_ST); ZERO(txt_sh, RUI_TXT_SH); ZERO(txt_tl, RUI_TXT_TL); ZERO(ux, RUI_UX);
  __asm__ volatile("" ::: "memory");   /* the zeros before the mailbox publishes rui_sysex and st.init is set */
}

static void fxg_check(void) __attribute__((noinline));   /* fxg (at the end): the FX gate's boot self-check */
static void lf2_make(void) __attribute__((noinline));    /* lf2 (at the end): LFO 2's boot clone */
static void lf2_wake(void);                              /* lf2: the UI task's look for the interrupt's slow path */
static int32_t lf2p_init(void) __attribute__((noinline));   /* lf2p (at the end): LFO 2's page, the tables' defaults */
static void lf2p_tick(void *ctrl);                       /* lf2p: the put-off edit, the reports, the redraw */

/* ---- UI task ------------------------------------------------------------------------------------------ */
static uint8_t boot_ram;              /* the boot's ram_init / fxg_check tick done (tick_body) */
static void tick_body(void *ctrl) {
  uint32_t r = rx;
  int32_t i;
  st.ticks++;
  st.t_tick = TIMER;
  if (!st.init) {
    /* the boot's work in three ticks: in one, the call is long enough to take two audio blocks inside (rui_emu.py cost:
       over its 200 k worst call with them) */
    if (lf2p_init()) return;        /* lf2p: LFO 2's tables at the stock LFO's defaults, every track off, once; before
                                       lf2_make (its 26 KB of stores would push the clone's lines out of the data cache
                                       themselves: lfo2_emu.py cache's no-push control would see no stale fetch) */
    if (!boot_ram) {
      ram_init();                   /* big-ram: before rui_sysex is published (nothing writes the buffers before) */
      fxg_check();                  /* fxg: the four call sites hold the gate's wrappers */
      boot_ram = 1;
      return;
    }
    lf2_make();                     /* lf2: the clone of the LFO pass, before any host can hello (so before any lock) */
    MBOX[1] = (uint32_t)rui_sysex;
    MBOX[0] = 0x52554950u;          /* 'RUIP' */
    st.init = 1;
    st.rx_seen = r;
    return;
  }
  lf2_wake();                       /* lf2: a sleeping LFO 2 (another kit, the gate, a new link or a drop) */
  if (host_close) {                  /* 1027: also the view's */
    uint32_t out = host_close == 2 && st.active;   /* (a page already closed: nothing for NO to leave) */
    host_close = 0; host_open = 0;
    sv.base = commits;
    leave(ctrl, R_HOST);
    if (out) rec_off();
  }
  if (host_open) { host_open = 0; enter(ctrl, R_HOST, 0); }
  /* the hello: the port up for HELLO_TICKS, then again at +1 s and +2 s while the host has said nothing */
  if (PORT_STATE == 1) {
    /* 0.4.4: a port up at the Rytm's boot (the host attached at power on) counts from the UI loop's 3rd second, so
       the hello's uptime is >= HELLO_UP and the host greets it with its splash; a page opened before that: at once */
    if (st.port_ticks < 0xffff) {
      if (st.port_ticks || st.ticks > HELLO_UP - HELLO_TICKS) st.port_ticks++;
      else if (st.active) st.port_ticks = HELLO_TICKS;
    }
    if (st.port_ticks == HELLO_TICKS) { st.hello_rx = r; st.hello_n = 1; st.pend_hello = 1; st.pm_hello = 1; mr.all = 1; mr.kit_owed = 1; ar.owed = 0xfff; SFX_RESEND(); sq_forget(); pm.c_hello = commits; ls_host_p13 = 0; }   /* TBLB: the host announces after every hello */
    else if (st.hello_n && st.hello_n < 3 && st.port_ticks == HELLO_TICKS + 20 * st.hello_n) {
      if (r == st.hello_rx) { st.hello_n++; st.pend_hello = 1; st.pm_hello = 1; mr.all = 1; mr.kit_owed = 1; ar.owed = 0xfff; SFX_RESEND(); } else st.hello_n = 3;
    }
    uint32_t rq = host_rehello;         /* (read once: the copy below is what was compared, so a request in between is seen next tick) */
    if (rq != st.rh_seen) {             /* 0.5.2: a host that missed the port-up hellos asks again: one hello, as the port-up's, at most 1 s apart */
      st.rh_seen = rq;
      if (st.port_ticks >= HELLO_TICKS && (!st.rh_t || st.ticks - st.rh_t >= REHELLO_TICKS)) {
        st.rh_t = st.ticks; st.rehellos++;
        st.hello_n = 3;   /* no port-up repeat on top of it */
        st.pend_hello = 1; mr.all = 1; mr.kit_owed = 1; ar.owed = 0xfff; SFX_RESEND(); sq_forget();
        ls_host_p13 = 0;                /* TBLB: the host announces again after this hello (not after the port-up repeats: they would race it) */
      }
    }
    if (r != st.q_rx) st.q_host = 1;    /* 0.5.3 quiet: a valid host message on this link: a Sidecar */
    if ((uint32_t)(!st.q_host && st.port_ticks >= QUIET_TICKS) != rui_quiet) {
      rui_quiet = !rui_quiet;
      if (rui_quiet) { rui_qn[0]++; st.q_beacon = st.ticks; }
      else if (st.q_host && st.port_ticks >= QUIET_TICKS) {   /* the host spoke after this link's quiet began: the hello and
                                           the owed reports, as a re-hello (not at a port-up: its own hellos follow) */
        rui_qn[1]++;
        st.hello_n = 3;
        st.pend_hello = 1; mr.all = 1; mr.kit_owed = 1; ar.owed = 0xfff; SFX_RESEND(); rin_wake(); sq_forget();   /* (0025's
                                           13 tracks again; the QUICK PERF compare, held while quiet, runs again) */
        ls_host_p13 = 0;
      }
    }
    if (rui_quiet && st.ticks - st.q_beacon >= BEACON_TICKS) {   /* the beacon: only the hello's bytes (a host that answers
                                           wakes the link, and the wake's own hello does the hello's work) */
      uint8_t h[HELLO_N];
      hello_bytes(h);
      if (send_any(h, HELLO_N)) { st.q_beacon = st.ticks; st.q_beacons++; }
    }
    if (st.pend_hello && sv.on) { sv.pend29 = 1; sv.p_track = sv.track; sv.p_on = 1; sv.vals_all = 1; }   /* 1027 */
  } else {
    if (st.port_ticks) { pmo.lost_n++; G_PMO = 1; }   /* pm: the port dropped: the modulation fades out (once a drop) */
    st.q_rx = r; st.q_host = 0;        /* 0.5.3 quiet: the next link starts without a host, quiet until its port-up */
    rui_quiet = 2;
    st.port_ticks = 0;
    st.hello_n = 0;
    st.pend_hello = 0;
    st.pm_hello = 0;
    st.rh_t = 0;                       /* L2: the 1 s limit is the old link's */
    st.rh_seen = host_rehello;         /* a request pending at the drop is the old link's */
    qp.live = 0;                       /* 0.5.0: no QPERF report until the next hello */
    qp.hello = 0;                      /* (L4: qp_tick waits for this connection's hello) */
    qp.ack_t = qp.ack_h; qp.ref_t = qp.ref_n;   /* the old connection's answers: not for the next host */
    ls_host_presets = 0;               /* 0.4.0: another host may come */
    ls_host_p13 = 0;                   /* TBLB: the same */
    fk_claim = 0;                      /* fk (0.5.0): UP + LEFT / RIGHT stock's until the next host claims them */
    lp_claim = 0;                      /* lp (0.6.0): the LFO key is stock's one page again (lp_tick puts the view back) */
    ms.on = 0; ms.qn = 0;              /* ms (scene morph): the mode off until the next host arms it; nothing owed */
    ms.side = 0; ms.acc_on = 0; ms.page_held = 0; ms.pdef = 0;   /* a held gesture ends too (review L1) */
    if (sq.on) sq_forget();            /* 1032 */
  }
  if (splash_req) {
    uint32_t q = splash_req, t = q & 0x7f;
    splash_req = 0;
    if (st.active || (t && !commits)) st.splash_ignored++;   /* the page is the user's; or nothing to show */
    else if (!t) splash_end(ctrl, S_HOST);
    else {
      if (!st.splash_on) {
        st.splash_on = 1;
        ovl_pub();
        st.splashes++;
        st.shown = 0xffffffffu;
        st.idle = 0;
        st.need_comp = 1;
      }
      st.splash_left = t;
    }
  }
  if (st.active) {
    if (r != st.rx_seen) st.idle = 0;
    else if (++st.idle >= TIMEOUT_TICKS) { leave(ctrl, R_TIMEOUT); mask_set = 0; }   /* host gone: the default again */
  } else if (st.splash_on) {
    if (r != st.rx_seen) st.idle = 0;
    else st.idle++;
    if (st.idle >= TIMEOUT_TICKS) splash_end(ctrl, S_IDLE);   /* host gone mid-splash: stock */
    else if (!--st.splash_left) splash_end(ctrl, S_TIME);
  }
  st.rx_seen = r;
  for (i = 0; i < NBIND; ++i)
    if (st.echo_until[i] && (int32_t)(st.ticks - st.echo_until[i]) >= 0) {
      st.echo_until[i] = 0;          /* the host's own text again (it has the value by now) */
      st.need_comp = 1;
    }
  sv_tick(ctrl, r);                  /* 1027: the SRC view */
  if (!sv.pick) st.stock_down[K_BANK0 >> 5] &= ~(0xffu << (K_BANK0 & 31));   /* no selection open: no BANK press stays booked
                                        (a release stock took itself, as SCNE's; a later one still goes to stock) */
  ls_tick();                         /* 1038: the bank list closes with the view */
  u46_tick();                        /* 1046: UP + SRC's list */
  pm_tick(ctrl);                     /* 1048: POLY CONFIG picked in the track menu */
  lp_tick(ctrl);                     /* lp (0.6.0): SIDECAR LFO 1 / 2 behind the LFO key */
  lf2p_tick(ctrl);                   /* lf2p: LFO 2's page (after lp_tick: lp.view) */
  /* 1042: any stock overlay coming on top while the page is open (TEMPO's menu, a FUNC + key menu, a toast, a prompt)
     steps the page aside as 1038's SCALE menu does: stock draws, every key and knob is stock's, the page back when no
     overlay is on top any more (one that was on top when the page opened does not count: only a new top) */
  if (st.active && !st.aside && sv.top_age == 0 && overlay(sv.top_vt)) {
    st.aside = 1; st.aside_seen = 1; st.aside_tick = st.ticks; st.asides++; st.ov_asides++;
  }
  if (st.aside) {                    /* 1038: the SCALE menu came (its view on top), then went: the page back */
    if (!st.active) st.aside = 0;
    else if (sv.top_vt == VT_SCALEMENU || overlay(sv.top_vt)) st.aside_seen = 1;
    else if (st.aside_seen || st.ticks - st.aside_tick > 20) {
      st.aside = 0;
      st.shown = 0xffffffffu;
      st.need_comp = 1;
    }
  }
  if ((st.active || st.splash_on || sv.show) && !st.aside && (commits != st.shown || st.need_comp))
    *((volatile uint8_t *)ctrl + 0x20) = 1;
  if (st.hdr_until) {                /* 1041: the header readout: drawn each tick while it lasts, the page's at its end */
    if ((int32_t)(st.hdr_until - st.ticks) <= 0) st.hdr_until = 0;
    *((volatile uint8_t *)ctrl + 0x20) = 1;
  }
  sq_tick();                         /* 1032: the 2E, seq mode, the 2D reports (seq mode before the LEDs' owner) */
  led_tick();
  pg_tick();                         /* 1032: the PAGE LEDs */
  pg_again_tick();                   /* pgb: and their hand-back once more */
  trk_tick();                        /* 1044: TRK's LED while the page has the keys */
  ms_led_tick();                     /* ms (scene morph): T15 / T16 while PAGE is held */
  ms_tick(ctrl);                     /* ms: the readout, PAGE kept back, the reports */
  flush();
  pc_tick();                         /* 1030: the chord write-back */
  if (!st.pend_hello && !st.pend_open && mr_tick()) {   /* 1025: behind the hello and the 30; 1027 behind those */
    sv_flush();
    arp_tick();
  }
}

/* ---- text: the shadow + the committed text slots (+ the local echoes) drawn by the Rytm's own text_draw ---------- */
static int32_t utoa(char *o, int32_t v) {   /* -999..999, the sign when negative */
  char t[4];
  int32_t n = 0, k = 0;
  if (v < 0) { o[n++] = '-'; v = -v; }
  do { t[k++] = (char)('0' + v % 10); v /= 10; } while (v && k < 4);
  while (k) o[n++] = t[--k];
  return n;
}

static void echo_text(int32_t e, char *o) {
  const struct bind *w = &st.echo_bind[e];
  int32_t n = w->plen, v = st.echo_val[e];
  int32_t i;
  for (i = 0; i < n; ++i) o[i] = w->pre[i];
  if (w->flags & 2) {
    v -= 64;
    if (v > 0) o[n++] = '+';
  }
  n += utoa(o + n, v);
  o[n] = 0;
}

static void draw_txt(const struct txt *t, const char *str) {
  void *font = TEXT_FONT(FONT_CTX(t->font));
  int32_t h = *(const uint16_t *)((const uint8_t *)font + 6);     /* font +4: (descent, height) [code, 0x40071506] */
  int32_t d = *(const uint16_t *)((const uint8_t *)font + 4);
  int32_t y = 64 - h - t->y;                                       /* glass top -> the canvas's y (0 at the bottom) */
  if (y - d < 0) return;            /* below the screen: not drawn (the glyph writer clips x and y itself [code]) */
  TEXT_DRAW(st.bm, font, t->x, y, t->flags & 3, (t->flags >> 2) & 1, str, "%s", str);
  st.texts_drawn++;
}

/* 1: comp holds the newest committed frame with its text (and the echoes); 0: the MIDI task was copying, comp is the
   last whole frame still. fix/popup-covered: the shadow is copied into comp_in and taken only when the seqlock held over
   the copy. Before, it was copied into comp itself, so a commit landing mid-copy (the MIDI task's 39 preempting this
   draw) left comp half old, half new and without its text, and the torn path blitted that: one frame of the page
   without its labels and values, as often as commits meet draws - an animated page (a playhead, a moving value) commits
   at up to 40 Hz [read; not reproduced in rytm-emu: torn 0 over thousands of frames, see the popup report]. */
static int32_t compose(uint32_t c) {
  char eb[TXTLEN + 4];
  uint32_t s0, t0 = TIMER, dt;
  int32_t i, e;
  s0 = sh_seq;
  if (s0 & 1) return 0;
  copy32((uint32_t *)comp_in, (const volatile uint32_t *)shadow, 256);
  copy32((uint32_t *)txt_tl, (const volatile uint32_t *)txt_sh, sizeof txt_tl / 4);
  if (sh_seq != s0) return 0;
  copy32((uint32_t *)comp, (const volatile uint32_t *)comp_in, 256);
  if (!st.bm[0]) BITMAP_CTOR(st.bm, 128, 64, comp, 0);
  for (i = 0; i < NTXT; ++i) {
    const char *str = txt_tl[i].s;
    if (!txt_tl[i].len) continue;
    for (e = 0; e < NBIND; ++e)
      if (st.echo_until[e] && st.echo_bind[e].slot == i) { echo_text(e, eb); str = eb; }
    draw_txt(&txt_tl[i], str);
  }
  st.composed = c;
  st.comps++;
  dt = TIMER - t0;
  st.comp_sum += dt;
  if (dt > st.comp_max) st.comp_max = dt;
  return 1;
}

/* 1041: the stock header's readout over the page (the hardware report: turning LEVEL with the page open changed the
   level, but stock's "TRK LEVEL 100" in the header was hidden). Stock 1.73 shows it in the header's left field - glass
   rows 0..8, columns 0..69, the separator at 70, BPM to its right unchanged - from the turn until ~2.4 s after the last
   one (shown 2.36 s after, gone 2.56 s after) [measured, rytm-emu, the stock image: LEVEL 3 x +3 on the main screen].
   Stock keeps drawing its whole screen under the page every draw (drawAll before this), so for that time that field of
   the canvas stays stock's: its own text, font and value, nothing for the host to know. Layout (core/ui/canvas.cpp):
   byte 8 x + 7 - (y >> 3), bit y & 7. */
#define ENC_LEVEL 8                    /* the LEVEL / DATA encoder [measured: rytm-emu encoder 8] */
#define HDR_TICKS 47                   /* 2.35 s: within stock's own time, so the field never shows stock's plain header */
#define HDR_COLS 70
static void hdr_save(const uint32_t *px, uint8_t *keep) {
  const uint8_t *b = (const uint8_t *)px;
  int32_t x;
  for (x = 0; x < HDR_COLS; ++x) keep[2 * x] = b[8 * x + 7], keep[2 * x + 1] = b[8 * x + 6];
}
static void hdr_put(uint32_t *px, const uint8_t *keep) {
  uint8_t *b = (uint8_t *)px;
  int32_t x;
  for (x = 0; x < HDR_COLS; ++x) b[8 * x + 7] = keep[2 * x], b[8 * x + 6] = (uint8_t)((b[8 * x + 6] & 0xfe) | (keep[2 * x + 1] & 1));
}
static void draw_page(void *bmp, void *ctrl);
static void draw_body(void *bmp, void *ctrl) {
  uint8_t keep[2 * HDR_COLS];
  uint32_t *px = *(uint32_t **)((uint8_t *)bmp + 16);   /* canvas(+4 w, +8 h, +16 pixels) 0x4006f9c2 */
  int32_t hdr = st.hdr_until && (int32_t)(st.hdr_until - st.ticks) > 0;
  if (hdr) hdr_save(px, keep);
  draw_page(bmp, ctrl);
  if (hdr && (st.active || st.splash_on || sv.show) && !(st.active && st.aside)) hdr_put(px, keep);
  if (ms.rd_until && !st.active && !st.splash_on) {   /* ms: the readout over stock's header (0.5.2 rc4: and the SRC view's) */
    void *font = TEXT_FONT(FONT_CTX(16));
    int32_t h = *(const uint16_t *)((const uint8_t *)font + 6), x;
    uint8_t *b = (uint8_t *)px;
    for (x = 0; x < HDR_COLS; ++x) b[8 * x + 7] = 0xff, b[8 * x + 6] |= 1;   /* the field lit, stock's text gone (review M3) */
    TEXT_DRAW(bmp, font, 2, 64 - h - 2, 0, 1, ms.rd, "%s", ms.rd);
    st.texts_drawn++;
  }
}
static void draw_page(void *bmp, void *ctrl) {
  uint32_t *px = *(uint32_t **)((uint8_t *)bmp + 16);   /* canvas(+4 w, +8 h, +16 pixels) 0x4006f9c2 */
  uint32_t c;
  int32_t i;
  (void)ctrl;
  if (!st.active && !st.splash_on && !sv.show) return;
  if (st.active && st.aside) return;   /* 1038: stock's SCALE menu on the glass */
  c = commits;
  if (st.active && c == st.enter_commits) {
    for (i = 0; i < 256; ++i) px[i] = 0;               /* nothing committed yet: a blank page */
    st.shown = c;
    return;
  }
  if (c != st.composed || st.need_comp) {
    if (!compose(c)) {             /* the MIDI task is copying: the last frame again, the new one next tick */
      st.torn++;
      copy32(px, (const volatile uint32_t *)comp, 256);
      return;
    }
    st.need_comp = 0;
  }
  copy32(px, (const volatile uint32_t *)comp, 256);
  if (c != st.shown) {             /* a new frame's first blit: commit -> pixels (the diff follows) */
    uint32_t l = TIMER - t_commit;
    st.cb_sum += l; st.cb_n++;
    if (l > st.cb_max) st.cb_max = l;
  }
  if (st.t_e2e && c != st.e2e_c) {   /* the host's answer to a turn reaches the pixels */
    uint32_t l = TIMER - st.t_e2e;
    st.e2e_sum += l; st.e2e_n++;
    if (l > st.e2e_max) st.e2e_max = l;
    st.t_e2e = 0;
  }
  if (st.t_echo) {                 /* a turn's echo reaches the pixels */
    uint32_t l = TIMER - st.t_echo;
    st.ee_sum += l; st.ee_n++;
    if (l > st.ee_max) st.ee_max = l;
    st.t_echo = 0;
  }
  st.shown = c;
  st.blits++;
  st.t_blit = TIMER;
  st.lat_commit_blit = st.t_blit - t_commit;
  return;
}

/* Where a key pressed on the page goes: 0 stock, 1 the host, 2 both (a caught FUNC: stock keeps it held, so FUNC + PLAY
   stays stock's combo, and the host still sees it). A caught TRK is the host's alone, as in 1021: stock opens a screen
   on a second TRK within ~1 s [measured, rytm-emu 2026-10-18], which a quick TRK + YES in and out would do. */
static int32_t key_owner(uint32_t code) {
  if (code >= K_REC && code <= K_STOP) return 0;             /* RECORD, PLAY, STOP: always stock's */
  /* 1037b: PLAY MODE without FUNC is a pad-mode key like MUTE / CHRO (passed by every host mask): always stock's, so it
     leaves MUTE mode with the page open (the host's masks caught it: "from MUTE mode PLAY needs MUTE again", the hardware
     report on rui1037 with seq mode's page open) [measured: stock 1.73 MUTE then PLAYMODE = play mode again, LED 50;
     rui1037 with the page open: MUTE mode stays]. FUNC + PLAY MODE (the KIT menu, which would open under the page)
     stays the mask's. */
  if (code == K_PLAYMODE && !BIT(st.stock_down, K_FUNC) && !BIT(st.our_down, K_FUNC) && !BIT(st.both_down, K_FUNC))
    return 0;
  /* lp (0.6.0): under SIDECAR LFO 1 / 2 the page keys (TRIG SRC SMPL FLTR AMP LFO, FX) are stock's whatever the mask says,
     also in the moment before the host's mask for the page arrives: the LFO key steps the pages, the others leave */
  if (lp.open && ((code >= K_PG0 && code <= K_LFO) || code == K_FX)) return 0;
  if (mask_set && !(mask_keys[code >> 5] >> (code & 31) & 1)) return 0;
  return code == K_FUNC ? 2 : 1;
}

/* a trig key, PAGE (SCALE's pages, the TRIG MUTE .. SLIDE menus' step page) or TRIG while a stock view has them, read at the
   key, not at the last tick: stock's, not the host's */
static int32_t pick_key(void *brain, uint32_t code) {
  return (code <= 0x0f || code == K_PAGE || code == K_TRIG) && pick_view(*(void **)((uint8_t *)brain + 32));
}

/* ms (scene morph): stock gets a key event as its own (a copy of ev, the code and its down bit set) */
static void ms_stock_key(void *brain, const void *ev, uint32_t code, uint32_t down) {
  uint32_t e2[8];
  int32_t i;
  for (i = 0; i < 8; ++i) e2[i] = ((const uint32_t *)ev)[i];
  e2[3] = (e2[3] & ~0xffu) | code;
  e2[4] = (e2[4] & ~1u) | down;
  STOCK_KEY(brain, e2);
}
/* the mode acts on this stock page (not a host page, the splash, the bank list, seq mode's keys) */
static int32_t ms_stock_ok(void) {
  return ms.on && !st.active && !st.splash_on && !ls.on && !sq.mode;
}
/* a report owed, after those before it (the turn being coalesced goes first) */
static void ms_acc_out(void);
static void ms_push(const uint8_t *d) {
  int32_t i;
  /* the last slot is a let-go's (review: a dropped let-go left the host in EDIT): at most one is owed at a time */
  if (ms.qn >= (d[0] == 0x13 && d[1] == 0 ? MS_NQ : MS_NQ - 1)) { ms.qdrop++; return; }
  for (i = 0; i < 8; ++i) ms.q[ms.qn][i] = d[i];
  ms.qn++;
}
static void ms_ev(uint32_t ev, uint32_t side, uint32_t n) {
  uint8_t d[8] = {0x13, (uint8_t)ev, (uint8_t)side, (uint8_t)n, 0, 0, 0, 0};
  ms_acc_out();
  ms_push(d);
}
/* the coalesced turn as a report: whole detents (256 a step, 16 with FUNC: stock's fine), at most 63 a report, the
   rest kept for the next */
static void ms_acc_out(void) {
  int32_t u = ms.acc_f ? 16 : 256, d;
  uint8_t r[8];
  if (!ms.acc_on) return;
  d = ms.acc_d / u;
  if (d > 63) d = 63;
  if (d < -63) d = -63;
  if (!d) return;
  if (ms.qn >= MS_NQ - 1) return;      /* (kept: the next tick; the last slot is a let-go's) */
  ms.acc_d -= d * u;
  r[0] = 0x12; r[1] = (uint8_t)(ms.acc_side - 1); r[2] = (uint8_t)ms.acc_t; r[3] = (uint8_t)ms.acc_w;
  r[4] = (uint8_t)(d & 0x7f); r[5] = (uint8_t)ms.acc_f; r[6] = (uint8_t)(ms.acc_base >> 7 & 0x7f);
  r[7] = (uint8_t)(ms.acc_base & 0x7f);
  ms_push(r);
  ms.caps++;
}
static void ms_say(const char *t) {
  int32_t i;
  for (i = 0; i < 19 && t[i]; ++i) ms.rd[i] = t[i];
  ms.rd[i] = 0;
  ms.rd_until = st.ticks + MS_HDR_TICKS;
  if (!ms.rd_until) ms.rd_until = 1;
}
/* the side let go (or the gesture dropped): its last turn, then the release */
/* review L8: a coalesced turn ended while the queue had no room for it (ms_acc_out kept it): counted as a drop */
static void ms_acc_drop(void) {
  if (ms.acc_on && ms.acc_d / (ms.acc_f ? 16 : 256)) ms.qdrop++;
}
static void ms_side_end(void) {
  if (!ms.side) return;
  ms_ev(0, ms.side - 1, 0x7f);
  ms_acc_drop();
  ms.side = 0;
  ms.acc_on = 0;
}
/* the owed reports, in order: 2D 01 12 <side> <t> <w> <delta s7> <func> <base hi7> <lo7>, 2D 01 13 <ev> <side> <n>,
   2D 01 14 <side> <t> <w> (a knob press: that parameter's scene lock removed) */
static void ms_send(void) {
  uint8_t m[15];
  uint32_t k = 0, i, n;
  while (k < ms.qn) {
    const uint8_t *d = ms.q[k];
    m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = d[0];
    n = d[0] == 0x12 ? 7u : 3u;
    for (i = 0; i < n; ++i) m[7 + i] = d[1 + i];
    m[7 + n] = 0xf7;
    if (!send(m, (int32_t)(8 + n))) break;
    k++;
    ms.sent++;
  }
  for (i = k; i < ms.qn; ++i)
    for (n = 0; n < 8; ++n) ms.q[i - k][n] = ms.q[i][n];
  ms.qn -= k;
}
/* the UI tick: the host's readout taken, the readout's time, PAGE kept back too long (stock's now: its popup), the
   coalesced turn out */
static void ms_tick(void *ctrl) {
  uint32_t g = ms.rd_gen;
  int32_t i;
  if (g != ms.rd_seen && !(g & 1)) {
    char t[20];
    for (i = 0; i < 20; ++i) t[i] = (char)ms.rd_in[i];
    if (ms.rd_gen == g) { ms.rd_seen = g; t[19] = 0; ms_say(t); }
  }
  if (ms.rd_until) {
    if ((int32_t)(ms.rd_until - st.ticks) <= 0) ms.rd_until = 0;
    *((volatile uint8_t *)ctrl + 0x20) = 1;   /* drawn each tick while it lasts, stock's header again at its end */
  }
  if (ms.pdef && st.ticks - ms.pt0 >= MS_PAGE_TICKS) {
    ms.pdef = 0;
    if (ms_stock_ok()) {
      ms.fwd_late++;
      SET(st.stock_down, K_PAGE);
      STOCK_KEY(ms.brain, ms.pev);
    } else SET(st.eat, K_PAGE);      /* a host page (or the list) came meanwhile: PAGE is nobody's, its release eaten */
  }
  ms_acc_out();
  ms_send();
}

static int32_t key_body(void *brain, void *ev) {
  uint32_t code = *(uint32_t *)((uint8_t *)ev + 12) & 0xff;
  uint32_t down = *(uint32_t *)((uint8_t *)ev + 16) & 1;
  int32_t o;
  (void)brain;
  if (code == K_FILL && down != ed.fill) { ed.fill = down; ed.fill_owed = 1; }   /* 1033: 2D 0C FILL (stock keeps it) */
  st.last_key = code | down << 8 | (*(uint32_t *)((uint8_t *)ev + 16) & 0xfe) << 8;
  if (!down) {   /* a release goes where its press went, whatever the mask or the mode is now */
    if (ms.side && code == 13 + ms.side) ms_side_end();   /* ms: the side let go (its release eaten below) */
    if (ms.hside && code == 13 + ms.hside) ms.hside = 0;  /* ms: the host's side key (its release the host's below) */
    if (code == K_PAGE && ms.page_held) {
      ms.page_held = 0;
      if (ms.pdef) {                 /* ms: PAGE kept back, let go alone: stock's press now, this release stock's */
        ms.pdef = 0;
        ms.fwd_alone++;
        ms_stock_key(brain, ev, K_PAGE, 1);
        return 0;
      }
    }
    if (code == K_UP && k44.up_on) {  /* 1044: the combo map goes with UP */
      k44.up_on = 0;
      if (k44.up_map) { k44.up_map = 0; k44.map_req = 2; }
    }
    if (code == K_UP) {               /* 1046 */
      u46.up_used = 0;
      if (u46.seq) { u46.seq = 0; return 1; }   /* taken on a poly track: its release too */
    }
    if (code == K_TRK) tk.used = 0;   /* 1037b: the next TRK hold starts fresh */
    if (code == K_TRK && tk.stock_trk) {   /* 1040: stock had this TRK's press (TRK + pad): its release too */
      tk.stock_trk = 0;
      if (BIT(st.our_down, code)) { CLR(st.our_down, code); if (st.active) { queue_key(code, 0); flush(); } }
      return 0;
    }
    if ((code == K_NO || code == K_YES) && BIT(st.stock_down, code)) {   /* 1052d: stock's NO / YES + SCNE / CHRO /
      PLAYMODE (its reloads and quick saves) takes that key's release before 0026 sees it [measured, rytm-emu: the page
      open or not, the key stayed in stock_down]: unbooked at NO's / YES's release - only when NO / YES was stock's (the
      combo stock ran: round 5, L5) - a later release of it still goes to stock (a press nobody booked) */
      if (BIT(st.stock_down, K_SCNE) || BIT(st.stock_down, K_CHRO) || BIT(st.stock_down, K_PLAYMODE)) nk.unbooked++;
      CLR(st.stock_down, K_SCNE); CLR(st.stock_down, K_CHRO); CLR(st.stock_down, K_PLAYMODE);
    }
    if (code == K_NO && nk.no_def) {  /* 1052d: NO kept back, released alone: the page's back (press and release) */
      nk.no_def = 0;
      CLR(st.our_down, code);
      if (st.active) { queue_key(code, 1); queue_key(code, 0); flush(); }
      return 1;
    }
    if (BIT(st.eat, code)) { CLR(st.eat, code); return 1; }               /* the combo's YES: never seen */
    if (ls_release(code)) return 1;   /* 1038: a nav key pressed while the bank list was open */
    if (BIT(sq.down, code)) { CLR(sq.down, code); queue_key(code, 0); flush(); return 1; }   /* 1032: seq mode's */
    if (BIT(st.stock_down, code)) {   /* pressed before: stock's */
      CLR(st.stock_down, code);
      if (code >= K_PUSH0 && code <= K_PUSH7 && st.init && (ux.push >> (code - K_PUSH0) & 1)) {   /* 1036: the SRC view's push */
        ux.push &= ~(1u << (code - K_PUSH0));
        queue_key(code, 0);
        flush();
      }
      return 0;
    }
    if (BIT(st.both_down, code)) {
      CLR(st.both_down, code);
      if (st.active || sq.mode) { queue_key(code, 0); flush(); }
      return 0;
    }
    if (BIT(st.our_down, code)) {
      CLR(st.our_down, code);
      if (st.active) queue_key(code, 0);
      return 1;                     /* ours (or the combo's): eaten, also after leaving */
    }
    return 0;                       /* a press nobody booked (before boot's init): stock's */
  }
  if (BIT(st.eat, code)) return 1;
  if (BIT(st.our_down, code) || BIT(sq.down, code)) return 1;   /* a repeat of a held key: to whoever took its press */
  if (BIT(st.stock_down, code) || BIT(st.both_down, code)) return 0;
  if (code == K_PAGE && ms.pdef) return 1;   /* ms: a repeat of PAGE kept back (its 300 ms run on) */
  /* ms (scene morph): the scene edit on a stock page. Under a held side every trig is the gesture's (T1..T12 pick that
     side's scene); PAGE kept back (not with FUNC: FUNC + PAGE is stock's SCALE); PAGE + T15 / T16 the side */
  if (ms.side && code <= 15) {
    SET(st.eat, code);
    if (code < 12) { ms_ev(2, ms.side - 1, code); ms.picks++; ms_send(); }
    return 1;
  }
  if (ms_stock_ok()) {
    if (code == K_PAGE && !HELD(K_FUNC)) {
      int32_t i;
      ms.page_held = 1; ms.pdef = 1; ms.pt0 = st.ticks; ms.brain = brain;
      for (i = 0; i < 8; ++i) ms.pev[i] = ((const uint32_t *)ev)[i];
      ms.defers++;
      return 1;
    }
    if ((code == MS_T15 || code == MS_T16) && ms.page_held) {
      if (ms.pdef) ms.pdef = 0;                       /* PAGE never reaches stock */
      else if (BIT(st.stock_down, K_PAGE)) {          /* given late (its popup up): let go for stock now */
        CLR(st.stock_down, K_PAGE);
        ms_stock_key(brain, ev, K_PAGE, 0);
        ms.cut++;
      }
      SET(st.eat, K_PAGE);
      SET(st.eat, code);
      ms.side = code - 13;
      ms.gestures++;
      ms.acc_on = 0;
      ms_ev(1, ms.side - 1, 0x7f);
      ms_send();
      return 1;
    }
  }
  if (ms.pdef) {                     /* another key while PAGE is kept back: stock has PAGE first (the order kept) */
    ms.pdef = 0;
    ms.fwd_key++;
    ms_stock_key(brain, ms.pev, K_PAGE, 1);
    SET(st.stock_down, K_PAGE);
  }
  /* ms, a host page (review M2): T15 / T16 while the host holds PAGE, T1..T12 while that side is held, are the host's
     whatever its mask says yet (its claim comes a round trip after PAGE) */
  if (st.active && !st.aside && ms.on && code <= 15 &&
      (((code == MS_T15 || code == MS_T16) && !ms.hside && (BIT(st.our_down, K_PAGE) || BIT(st.both_down, K_PAGE))) ||
       (ms.hside && code < 12))) {
    if (code >= MS_T15) ms.hside = code - 13;
    ms.m2++;
    st.k_caught++;
    SET(st.our_down, code);
    queue_key(code, 1);
    flush();
    return 1;
  }
  /* 1052d (the user): NO held on a page + a reload key (SCNE the pattern, CHRO the track, PLAYMODE the kit): both are
     stock's, so its NO + key reload works under the page - NO's press given to stock now (it never went to the host:
     kept back below), its release then stock's too; the key stock's. Any other key while NO is kept back: NO's press to
     the host first (its order kept), then that key as always. */
  if (nk.no_def && (code == K_SCNE || code == K_CHRO || code == K_PLAYMODE)) {
    uint32_t e2[8];
    int32_t i;
    for (i = 0; i < 8; ++i) e2[i] = ((const uint32_t *)ev)[i];
    e2[3] = (e2[3] & ~0xffu) | K_NO;
    e2[4] |= 1;
    nk.no_def = 0;
    nk.combos++;
    CLR(st.our_down, K_NO);
    SET(st.stock_down, K_NO);
    STOCK_KEY(brain, e2);              /* NO down, as stock would have had it */
    SET(st.stock_down, code);
    return 0;
  }
  if (nk.no_def) {
    nk.no_def = 0;
    nk.no_late++;
    if (st.active) { queue_key(K_NO, 1); flush(); }   /* (NO stays the host's: its release goes there) */
  }
  /* 1044: UP pressed with the page closed (it goes to stock below, as before): held alone for UP_MAP_TICKS, the host is
     asked for its combo map (dp_tick); a trig meanwhile (UP + Tn) is a combo, no map */
  /* 1050: with the page open too (not stepped aside under a stock overlay: UP is that menu's cursor then): 49 1 5, the
     map over the page (the host shows that page again at the release; UP alone still steps no page there) */
  if (code == K_UP && !(st.active && st.aside) && !HELD(K_FUNC)) {   /* (round 5, L6: FUNC + UP is no map) */
    k44.up_on = 1; k44.up_trig = 0; k44.up_t0 = st.ticks;
  }
  if (code == K_FUNC) nk.func_masks = masks;   /* 1052d: the masks taken when FUNC went down (the UP / DOWN rule) */
  if (code == K_UP) u46.up_d0 = st.ticks;
  /* 1046: on a poly track (seq mode) with a trig held (the host's: sq.down, or the page's with the SEQ page open) UP is
     the Sidecar's at once (the user: stock's held trig + arrow is of no use there - stock never saw that trig): never
     stock's nor the host's page's, no map; RECORD / STOP / PLAY with it below are the steps' copy / paste / clear */
  if (code == K_UP && sq.mode && !(st.active && st.aside) && ((sq.down[0] | (st.active ? st.our_down[0] : 0)) & 0xffffu)) {
    u46.seq = 1; u46.seq_ups++;
    k44.up_on = 0;
    return 1;
  }
  /* 1037b: YES pressed while TRK is still held after TRK + TRIG / TRK + LFO opened the page (its make prompt) is the
     page's YES, below: the hardware report rui1037 "the make prompt's YES did nothing" - a TRK still down from TRK + TRIG
     made it TRK + YES, which left the page unanswered (no seq track), and GRID REC's trigs then went to stock's own
     track [measured, rytm-emu + the real core, sq_emu.py trkyes] */
  /* 1046: UP + YES as TRK + YES (UP held UP_YES_TICKS first: a menu's UP then YES pressed a little early stays
     stock's; u46.yes_early counts those). With UP's map on the glass (the host's KEYS page, opened by UP held) it is
     the SIDECAR page, not a leave: the map's release then leaves it open. */
  if (code == K_YES && (tk.used || u46.up_used) && st.active) tk.yes_page++;
  else if (code == K_YES && (HELD(K_TRK) || (UPH() && st.ticks - u46.up_d0 >= UP_YES_TICKS))) {
    SET(st.eat, code);              /* TRK + YES: in or out, never forwarded, nor its release */
    if (!HELD(K_TRK)) { u46.yes++; u46.combos++; k44.up_trig = 1; }
    if (st.active && k44.up_map && !k44.map_page && !HELD(K_TRK)) { report_mode(1, R_USER, 0); flush(); }   /* 1050: over a page: out */
    else if (st.active) leave(*(void **)((uint8_t *)brain + 32), R_ESCAPE);
    else enter(*(void **)((uint8_t *)brain + 32), R_USER, 0);
    return 1;
  }
  else if (code == K_YES && UPH()) u46.yes_early++;
  /* 1026, TRK + LFO: the page opens on the Sidecar's LFO page; while open, the host goes there (the 30 again). The LFO
     press and release never reach stock (its LFO page would open under ours) nor the host. */
  /* lp (0.6.0, decided 2026-12-05): with the host's claim of the LFO pages the LFO key is the only way in - UP + LFO
     is no shortcut: UP held + LFO is the LFO key (stock's UP held + a page key = the key alone [rled_emu.py
     stockupkeys]), the press goes on below as LFO alone would; only UP's map does not come up for this hold, and UP
     counts as used (a YES with UP still held is then the page's, not UP + YES's leave [lpg_emu.py upyes]). Without the
     claim (an older host, which has no pages), and for the legacy TRK + LFO, as before: the 30 with page 1. */
  if (code == K_LFO && UPH() && !HELD(K_TRK) && lp_ok()) { u46.up_used = 1; k44.up_trig = 1; }
  else if (code == K_LFO && (HELD(K_TRK) || UPH())) {   /* 1046: UP + LFO the same */
    if (!HELD(K_TRK)) { u46.up_used = 1; u46.combos++; k44.up_trig = 1; }
    SET(st.eat, code);
    if (HELD(K_TRK)) tk.used = 1;                     /* 1037b */
    st.seq_view = 0;                   /* 1036: the LFO page now, not TRK + TRIG's SEQ */
    if (st.active) { report_mode(1, R_USER, PG_LFO); st.lfo_hints++; flush(); }
    else { enter(*(void **)((uint8_t *)brain + 32), R_USER, PG_LFO); st.lfo_opens++; }
    return 1;
  }
  /* 1041, TRK + FX: as TRK + LFO, on the Sidecar's INSERT page (30 page 2). Stock 1.73 binds nothing to TRK + FX: on
     the main screen and in GRID REC it leaves what FX alone leaves (plus TRK's own LED), and on the FX page TRK held +
     FX is TRK then FX, each key's own action [measured, rytm-emu, rled_emu.py stocktrkfx]. The FX press and release
     reach neither stock (its FX page would open under ours) nor the host. Before seq mode's held-trig keys, so a held
     trig + FX without TRK stays the host's FX lock key. */
  if (code == K_FX && (HELD(K_TRK) || UPH())) {   /* 1046: UP + FX the same */
    if (!HELD(K_TRK)) { u46.up_used = 1; u46.combos++; k44.up_trig = 1; }
    SET(st.eat, code);
    if (HELD(K_TRK)) tk.used = 1;                     /* 1037b: YES on its page while TRK is held is the page's */
    st.seq_view = 0;
    if (st.active) { report_mode(1, R_USER, PG_INS); st.ins_hints++; flush(); }
    else { enter(*(void **)((uint8_t *)brain + 32), R_USER, PG_INS); st.ins_opens++; }
    return 1;
  }
  /* 1047, UP + AMP: the Sidecar's INSERT page opened on its OUT view (the stereo / POST route: OUT, LEV, PAN, WID, DEC),
     for the selected track: 30 page 3, as UP + FX's 30 page 2 (again while open: go there). Stock 1.73 leaves UP + AMP
     free in all four measured contexts [rled_emu.py stockupkeys]; AMP is eaten, neither stock's AMP page nor the host's
     sees it. UP only (TRK + AMP stays stock's); not under a held trig (the lock page's AMP: seq mode's or stock's). */
  if (code == K_AMP && UPH() && !HELD(K_TRK) && !(sq.mode && (sq.down[0] & 0xffffu)) && !(st.stock_down[0] & 0xffffu)) {
    u46.up_used = 1; u46.combos++; u46.amp++; k44.up_trig = 1;
    SET(st.eat, code);
    st.seq_view = 0;
    if (st.active) { report_mode(1, R_USER, PG_INSOUT); st.ins_hints++; flush(); }
    else { enter(*(void **)((uint8_t *)brain + 32), R_USER, PG_INSOUT); st.ins_opens++; }
    return 1;
  }
  /* 7ae, UP + FLTR: the Sidecar's ARP page for the selected track, 30 page 4, as UP + AMP's (again while open: go there). Stock 1.73 leaves
     UP + FLTR free [rled_emu.py stockupkeys, UPKEYS=FLTR]. UP only, not under a held trig (the lock page's FLTR). */
  if (code == K_FLTR && UPH() && !HELD(K_TRK) && !(sq.mode && (sq.down[0] & 0xffffu)) && !(st.stock_down[0] & 0xffffu)) {
    u46.up_used = 1; u46.combos++; k44.up_trig = 1;
    SET(st.eat, code);
    st.seq_view = 0;
    if (st.active) { report_mode(1, R_USER, PG_ARP); flush(); }
    else enter(*(void **)((uint8_t *)brain + 32), R_USER, PG_ARP);
    return 1;
  }
  /* 1037, TRK + TRIG (1036's FUNC + LFO, which is stock's again): the page opens on the Sidecar's SEQ page of the
     selected track (30 page 0x10 + track); with the page open it goes there (the 30 again), and when TRK + TRIG sent it
     there, TRK + TRIG leaves (reason 3, as TRK + YES). Stock 1.73's TRK + TRIG is TRIG alone (TRK alone changes only
     its own LED) on the main screen, in GRID REC and on the TRIG page [measured, rytm-emu, rled_emu.py stocktrktrig]:
     the TRIG press and release reach neither stock nor the host; TRK stays whose it was. Before seq mode's held-trig
     keys, so a held trig still opens the SEQ page; TRIG without TRK under a held trig stays the host's lock key. */
  if (code == K_TRIG && (HELD(K_TRK) || UPH())) {   /* 1046: UP + TRIG the same */
    if (!HELD(K_TRK)) { u46.up_used = 1; u46.combos++; k44.up_trig = 1; }
    uint8_t pg = (uint8_t)(PG_SEQ + (SEL_TRACK < 12 ? SEL_TRACK : 0));
    SET(st.eat, code);
    if (HELD(K_TRK)) tk.used = 1;                     /* 1037b */
    if (st.active && st.seq_view) { leave(*(void **)((uint8_t *)brain + 32), R_ESCAPE); st.tt_closes++; }
    else if (st.active) { report_mode(1, R_USER, pg); st.seq_view = 1; st.tt_hints++; flush(); }
    else { enter(*(void **)((uint8_t *)brain + 32), R_USER, pg); st.seq_view = 1; st.tt_opens++; }
    return 1;
  }
  /* 1036b, UP held + T1..T5: the Pi display's page (1 HOME, 2 SEQ, 3 PAT, 4 VOICE, 5 SET; 49 1 <page>). Stock 1.73 has no
     UP + trig combo: on the main screen, in GRID REC, on FLTR, in CHRO and MUTE mode UP + T3 / T5 leave exactly what the
     trig alone leaves, and UP alone changes nothing on the main screen or in GRID REC [measured, rytm-emu]. The trig's
     press and release are eaten (no trig placed, nothing to the host's seq), UP stays whose it was. 1038: T6..T10 too
     (6 INSERT FX, 7 SAMPLE / AUTO, 8 REC, 9 SCOPE, 10 SIDECAR; stock's UP + T6..T10 = T alone [measured, rled_emu.py
     stockup]). 1046: T11..T13 too (11 SONG, 12 PROJECT, 13 POOL; stock's UP + T11..T13 = T alone, a menu open too
     [measured, stockup]); the page map is the host's (49 1 carries the trig's number only). t14 (0.5.0): T14 too (14
     MORPH; stock's UP + T14 = T alone [measured, stockup, stockupkeys]; a host without page 14 counts 49 1 1 14 as a bad
     message and does nothing). T15 / T16 stay stock's: no host page asks for them. */
  if (code <= 13 && UPH()) {
    SET(st.eat, code);
    if (st.active) lp_other(0);       /* lp (0.6.0): the host puts that page up over SIDECAR LFO 1 / 2 */
    dp.page_req = code + 1;
    dp.pages++;
    if (!k44.up_map) k44.up_trig = 1;   /* 1044: a combo, not the map (a trig while the map shows: both) */
    return 1;
  }
  /* fk (0.5.0): UP held + LEFT / RIGHT, the host's GENERATOR / FILL: page requests 49 1 1 15 / 16 (the next codes after
     T14's), only while the host claims them (4A 7E 1, sent after each hello by a host that has the pages; the hello's caps2
     bit 0 says this build can). Otherwise and wherever stock or a page may use an arrow with UP held, the arrow stays
     where it went before: the page open (the page's 31s: a host page reads UP + RIGHT itself), the splash, the bank list
     (its nav keys), a stock menu / window / browser / list on top (up_cursor: UP and the arrows are its cursor), TRK or
     FUNC held, a trig held (stock's in GRID REC: its micro timing / popup; seq mode's: the poly track's UP). The arrow's
     press and release are eaten (SET eat), UP stays stock's (UP alone changes nothing on the main screen [stockup]). */
  if ((code == K_LEFT || code == K_RIGHT) && HELD(K_UP)) {
    if (fk_claim && !st.active && !st.splash_on && !ls.on && !u46.seq && !HELD(K_TRK) && !HELD(K_FUNC) &&
        !(sq.mode && (sq.down[0] & 0xffffu)) && !(st.stock_down[0] & 0xffffu) && !up_cursor(sv.top_vt)) {
      SET(st.eat, code);
      dp.page_req = code == K_LEFT ? 15 : 16;
      dp.pages++;
      fk.reqs[code - K_LEFT]++;
      if (!k44.up_map) k44.up_trig = 1;   /* a combo, not the map (as UP + Tn) */
      return 1;
    }
    fk.stock++;
  }
  /* 1046, UP + SRC (the page closed, no host trig held: a held trig + SRC stays the host's lock page): the selected
     track's source list in one press. SRC goes to stock (its SRC page: the 1027 view on a Sidecar machine); on
     GRANULAR / WAVETABLE / MULTISAMPLE the bank list opens on knob A once the view shows the host's frame (u46_tick,
     within a second), as knob A's first turn would. On DSP SAMPLE (its SMP on the SMPL page, 1045) stock gets SMPL
     instead (a press and release of its own) and the list opens on knob D. Any other track: SRC alone. A trig held
     (seq mode's, or stock's in GRID REC: its lock page) leaves SRC to them. */
  if (code == K_SRC && UPH() && !st.active && !st.splash_on && !(sq.mode && (sq.down[0] & 0xffffu)) &&
      !(st.stock_down[0] & 0xffffu)) {   /* (a stock trig held: SRC is its lock page, stock's) */
    int32_t t = SEL_TRACK;
    uint32_t m = t <= 11 ? MACHINE_OF(t) : 0;
    u46.src++; u46.combos++;
    k44.up_trig = 1;
    if (ls.on) ls_close(4);
    u46.src_t = 0;
    if (t <= 11 && (ls_banked(m) || SMP_M(m)) && mr_vb(t, m) != 0x7f) { u46.src_t = st.ticks | 1; u46.src_m = m; }
    SET(st.stock_down, code);
    return 0;
  }
  /* 1038: FUNC + PAGE with the page open (hardware report rui1037: on a seq track in GRID REC the host's SEQ page hid
     stock's SCALE menu): PAGE goes to stock, which opens SCALE (its ScaleMenuView on top [measured]); the page steps
     aside - stock draws, every key and knob is stock's - until that view goes (NO, FUNC + PAGE again), then the host's
     last frame is back. 2D 04 reports the new scale as always (sc_poll). */
  if (st.active && code == K_PAGE && (BIT(st.stock_down, K_FUNC) || BIT(st.our_down, K_FUNC) || BIT(st.both_down, K_FUNC))) {
    SET(st.stock_down, code);
    if (!st.aside) { st.aside = 1; st.aside_seen = 0; st.aside_tick = st.ticks; st.asides++; }
    *((volatile uint8_t *)*(void **)((uint8_t *)brain + 32) + 0x20) = 1;
    return 0;
  }
  /* 1038: the bank list open (the page closed): the nav keys are the list's, another key closes it and goes on */
  if (!st.active && ls_key(code)) return 1;
  /* 1049: FUNC + YES on a banked machine's or DSP SAMPLE's SRC view (the host's): the list with the host's browser */
  if (!st.active && !ls.on && code == K_YES && !st.splash_on && ls.qn + 2 <= LS_NQ &&
      ((sv.on && sv.show && !sv.covered && (int32_t)sv.track == SEL_TRACK && (ls_banked(sv.mach) || SMP_M(sv.mach))) || ls_p13()) &&
      !(sq.mode && (sq.down[0] & 0xffffu)) &&
      (BIT(st.stock_down, K_FUNC) || BIT(st.both_down, K_FUNC) || BIT(st.our_down, K_FUNC))) {
    if (ms.on && ms.side) {            /* 0.5.2 rc4: under a held MORPH side the source is NOT LOCKABLE (as ls_enc's
                                          turn): no list, no browser, YES and its release eaten */
      ms.nolock++;
      ms_say("NOT LOCKABLE");
      SET(st.eat, code);
      flush();
      return 1;
    }
    if (ls_p13()) {                    /* TBLB: WAVETABLE's SMPL page: P13's list, knob E's */
      ls.track = (uint8_t)SEL_TRACK; ls.mach = CU_WT_M; ls.p = TBLB_P; ls.knob = 4;
      ls_smpl = (uint32_t)ls.track + 1;
    } else {
      ls.track = sv.track; ls.mach = sv.mach; ls.p = SMP_M(sv.mach) ? DSPS_P : 0; ls.knob = 0;
    }
    ls.on = 1; ls.tick0 = st.ticks;
    ls.opens++; ls.srcyes++;
    ls_queue(1, 0);
    ls.browse = 1; ls.br_ack = 0; ls.br_tick = st.ticks; ls.br_gen = ls_in_gen; ls.browses++;
    ls_queue(3, 6);
    SET(st.eat, code);
    flush();
    return 1;
  }
  /* the splash: playing keys (transport, pads) play under it; any other key ends it, a navigation key only that (a
     confirm or cancel under a hidden menu never happens blind), the rest also reach stock */
  if (!st.active && st.splash_on && !(code >= K_REC && code <= K_STOP) && !(code >= K_PAD0 && code <= K_PAD1)) {
    splash_end(*(void **)((uint8_t *)brain + 32), S_KEY);
    if (code >= K_NAV0 && code <= K_NAV1) { SET(st.eat, code); return 1; }
  }
  /* 1033, seq mode: a host-held trig or PAGE + FUNC + RECORD / STOP / PLAY is the host's copy / paste / clear of those
     steps or of its page (2D 0A, src 1): caught (stock would copy / paste / clear the whole Rytm track, or its locks),
     the release eaten too. Without a held trig or PAGE, FUNC + RECORD / STOP / PLAY stays stock's (the track's, reported
     by the wrappers). FUNC + PAGE (SCALE) stays stock's: PAGE with FUNC held is not caught. */
  /* 1040: also with the page open (the hardware report on rui1039: "step copy breaks out of the seq track"). Seq mode
     opens the host's SEQ page (core/seq on 2D 08 1), so the trigs and PAGE held are the page's (st.our_down, its catch
     mask), not sq.down, and RECORD / STOP / PLAY went to stock (key_owner: always stock's): stock's FUNC + REC in GRID
     REC is COPY TRK, FUNC + STOP PASTE TRK, FUNC + PLAY CLEAR TRK of the whole track (2D 0A ops 5 / 6 / 7, src 0), and
     the host applied them to its whole track (CLEAR wiped every step) [measured, rytm-emu rui1039 + the real core]. Not
     with SCALE aside (every key stock's there). */
  /* 1046: UP + RECORD / STOP / PLAY the same with a trig held (the user's one-handed form; UP taken at its press,
     u46.seq): without a held trig UP + RECORD / STOP / PLAY is stock's transport as always, nothing new */
  if (sq.mode && !(st.active && st.aside) && code >= K_REC && code <= K_STOP &&
      (((BIT(st.both_down, K_FUNC) || BIT(st.stock_down, K_FUNC) || BIT(st.our_down, K_FUNC)) &&
        (((sq.down[0] | (st.active ? st.our_down[0] : 0)) & 0xffffu) || BIT(sq.down, K_PAGE) ||
         (st.active && BIT(st.our_down, K_PAGE)))) ||
       (UPH() && ((sq.down[0] | (st.active ? st.our_down[0] : 0)) & 0xffffu)))) {
    if (UPH()) u46.seq_ops++;
    uint32_t trigs = (sq.down[0] | (st.active ? st.our_down[0] : 0)) & 0xffffu;
    uint32_t op = trigs ? (code == K_REC ? ED_RCOPY : code == K_STOP ? ED_RPASTE : ED_RCLEAR)
                        : (code == K_REC ? ED_GCOPY : code == K_STOP ? ED_GPASTE : ED_GCLEAR);
    SET(st.eat, code);
    ed_queue(op, 1, 1, trigs);
    return 1;
  }
  if (!st.active && sq.mode && code == K_PAGE && (BIT(st.both_down, K_FUNC) || BIT(st.stock_down, K_FUNC))) {
    SET(st.stock_down, code);          /* 1033: FUNC + PAGE: stock's SCALE menu, also on a seq track in GRID REC */
    ed.scale_keys++;
    return 0;
  }
  /* 1036, seq mode with the page closed and a host trig held: the page keys (TRIG SRC SMPL FLTR AMP LFO, FX), NO and the
     encoders' pushes are the host's too (its p-lock pages: hold trig + SRC + turn locks the held steps; NO / a push clears),
     not stock's (its page would open with the sound's own values, and the turns, the host's under a held trig, would
     edit nothing there). The release goes where the press went (sq.down). 1037: YES too (the host's step preview: hold
     trig + YES plays the held steps' notes). Stock 1.73's trig held + YES is YES alone, in GRID REC and outside it
     [measured, rytm-emu, rled_emu.py stockyes]; seq mode is a Sidecar seq track selected in GRID REC, so other tracks
     keep stock's YES. */
  if (!st.active && sq.mode && (sq.down[0] & 0xffffu) &&
      ((code >= K_PG0 && code <= K_LFO) || code == K_FX || code == K_NO || code == K_YES ||
       (code >= K_PUSH0 && code <= K_PUSH7))) {
    st.lock_keys++;
    SET(sq.down, code);
    queue_key(code, 1);
    flush();
    return 1;
  }
  /* 1032, seq mode with the page closed: T1..T16 and PAGE the host's, FUNC both sides' (the page open: its mask).
     1040: TRIG too (the user's request after rui1039: on a seq track TRIG shows the Sidecar's SEQ page, again its trig
     values, as stock's TRIG page beside the grid; the host opens the page on it). TRK + TRIG (the SEQ page in / out)
     is above and never gets here. */
  if (!st.active && sq.mode && (code <= 0x0f || code == K_PAGE || code == K_FUNC || code == K_TRIG) &&
      !pick_key(brain, code)) {
    sq.keys++;
    if (code == K_FUNC) SET(st.both_down, code); else SET(sq.down, code);
    queue_key(code, 1);
    flush();
    return code == K_FUNC ? 0 : 1;
  }
  /* 1036, the SRC view: an encoder's push goes to the host (31 down / up) and to stock, as before (nothing caught):
     the host's source list (GRANULAR SRC, WAVETABLE TBL, MULTISAMPLE INST) stays open while P1's push is held */
  if (!st.active && sv.on && code >= K_PUSH0 && code <= K_PUSH7) {
    ux.push |= 1u << (code - K_PUSH0);
    ux.pushes++;
    queue_key(code, 1);
    flush();
    SET(st.stock_down, code);
    return 0;
  }
  /* 1040 (hardware report on rui1039: "TRK + pad does not select the track in seq mode"): with the page open TRK is the
     host's alone (key_owner), so stock saw the pad without TRK - in CHRO mode or outside GRID REC a plain pad, no
     selection [measured, rytm-emu rui1039: seq mode on BD, CHRO, TRK + SD -> SD's chromatic note, still BD]. A pad
     pressed while that TRK is held gives stock the TRK press first (its own handler, a copy of this event as TRK down),
     then the pad: stock's TRK + pad (track select) as without the page; TRK's release then goes to stock as well. */
  if (code >= K_PAD0 && code <= K_PAD1 && BIT(st.our_down, K_TRK) && !tk.stock_trk) {
    uint32_t e2[8];
    int32_t i;
    for (i = 0; i < 8; ++i) e2[i] = ((const uint32_t *)ev)[i];
    e2[3] = (e2[3] & ~0xffu) | K_TRK;
    e2[4] |= 1;
    tk.stock_trk = 1;
    tk.injects++;
    STOCK_KEY(brain, e2);
  }
  /* 1052d, the YES timing rule (ux1027's review): on the page YES is the host's whenever FUNC or a page trig is down
     (FUNC + YES the Sidecar's UNDO, trig + YES its preview) - also inside the moment before the host's mask has YES;
     YES pressed with neither down goes by the mask as before, so YES held + SCNE / PLAYMODE / CHRO (stock's quick saves)
     works under a page whose mask leaves YES out. The release follows the press (our_down). The same for UP / DOWN
     with FUNC down (the controller, 2026-10-28: the poly SEQ page leaves UP / DOWN to the Rytm - CHRO's octave shift -
     and its track menu is FUNC + DOWN): FUNC then DOWN / UP is the host's even before its mask with them arrives;
     UP / DOWN without FUNC go by the mask. Round 5 (L6): UP / DOWN only until the host's next mask (masks unchanged
     since FUNC went down: the moment before the host can answer FUNC), then the mask decides; a host page only. */
  if (st.active && !st.aside && ((code == K_YES && (HELD(K_FUNC) || (st.our_down[0] & 0xffffu))) ||
                                 ((code == K_DOWN || code == K_UP) && HELD(K_FUNC) && masks == nk.func_masks))) {
    st.k_caught++;
    if (code == K_YES) nk.yes_host++; else nk.updn_host++;
    SET(st.our_down, code);
    queue_key(code, 1);
    flush();
    return 1;
  }
  /* 1052d: NO on the page (the mask catches it, no other key of the page's held): kept back to its release or the next
     key (above), so NO + a reload key can still be stock's; NO alone is the page's back as before, at its release */
  if (code == K_NO && st.active && !st.aside && key_owner(K_NO) == 1) {
    int32_t i, any = 0;
    for (i = 0; i < 8; ++i) any |= st.our_down[i] != 0 || st.both_down[i] != 0;   /* (round 5, M1: a caught FUNC too) */
    if (!any && !HELD(K_FUNC)) {   /* (FUNC + NO is the host's: its NOTE EDIT delete, never held back) */
      st.k_caught++;
      nk.no_def = 1;
      SET(st.our_down, code);
      return 1;
    }
  }
  o = st.active && !st.aside && !pick_key(brain, code) ? key_owner(code) : 0;   /* 1038: the SCALE menu aside: stock's */
  if (o == 0) {
    if (st.active) { if (code >= K_REC && code <= K_STOP) st.k_transport++; else st.k_passed++; }
    SET(st.stock_down, code);
    return 0;
  }
  st.k_caught++;
  if (o == 2) SET(st.both_down, code); else SET(st.our_down, code);
  queue_key(code, 1);
  flush();
  return o == 2 ? 0 : 1;
}

/* The local echo: an encoder the host bound (3F) shows its new value at the next render, before the round trip. */
static void echo(void *brain, int32_t e, int32_t delta) {
  struct bind *w = &st.echo_bind[e];
  uint32_t g = bind_gen[e];
  int32_t v;
  if (g != st.echo_gen[e] && !(g & 1)) {   /* the host's binding changed: take it (and its value unless echoing) */
    struct bind nb __attribute__((aligned(4)));
    copy32((uint32_t *)&nb, (const volatile uint32_t *)&bind_in[e], sizeof nb / 4);
    if (bind_gen[e] == g) {
      int32_t keep = st.echo_until[e] && nb.slot == w->slot;
      copy32((uint32_t *)w, (const volatile uint32_t *)&nb, sizeof nb / 4);
      if (!keep) st.echo_val[e] = nb.value;
      st.echo_gen[e] = g;
    }
  }
  if (!st.echo_gen[e] || w->slot >= NTXT) return;
  if (!st.echo_until[e]) st.echo_val[e] = w->value;
  v = st.echo_val[e] + delta * ((w->flags & 1) && st.func ? 8 : 1);
  if (v < w->lo) v = w->lo;
  if (v > w->hi) v = w->hi;
  st.echo_val[e] = (uint8_t)v;
  w->value = (uint8_t)v;
  st.echo_until[e] = st.ticks + ECHO_TICKS;
  st.need_comp = 1;
  st.echoes++;
  if (!st.t_echo) st.t_echo = TIMER;
  *((volatile uint8_t *)*(void **)((uint8_t *)brain + 32) + 0x20) = 1;   /* the render redraws */
}

static int32_t enc_body(void *brain, void *ev) {
  const uint8_t *e = (const uint8_t *)ev;
  int32_t idx, delta;
  (void)brain;
  st.last_enc[0] = *(const uint32_t *)(e + 4);
  st.last_enc[1] = *(const uint32_t *)(e + 8);
  st.last_enc[2] = *(const uint32_t *)(e + 12);
  st.last_enc[3] = *(const uint32_t *)(e + 16);
  st.last_enc[4] = e[20];
  idx = *(const int32_t *)(e + ENC_IDX_OFF);
  delta = *(const int32_t *)(e + ENC_DELTA_OFF);
  if (!st.active && sq.mode && (sq.down[0] & 0xffffu) && idx >= 0 && idx < 8) {   /* 1032: a seq trig held: A..H */
    st.func = e[20] || BIT(st.stock_down, K_FUNC) || BIT(st.both_down, K_FUNC) ? 1 : 0;
    st.acc[idx] += delta;
    sq.encs++;
    flush();
    return 1;
  }
  if (!st.active) {
    if (ls_enc(idx, delta)) return 1;   /* 1038: the bank list (opened by knob A on a banked SRC view) */
    if (idx == ENC_LEVEL && sv.show) st.hdr_until = st.ticks + HDR_TICKS, st.hdrs++;   /* 1041: over the SRC view too */
    if (st.splash_on) splash_end(*(void **)((uint8_t *)brain + 32), S_ENC);   /* the turn reaches stock, seen at once */
    return 0;
  }
  if (st.aside) { st.e_passed++; return 0; }   /* 1038: the SCALE menu's */
  if (mask_set && !(idx >= 0 && idx < NENC && (mask_enc >> idx & 1))) {   /* stock's knob */
    st.e_passed++;
    if (idx == ENC_LEVEL) st.hdr_until = st.ticks + HDR_TICKS, st.hdrs++;   /* 1041: its header readout over the page */
    return 0;
  }
  st.e_caught++;
  /* FUNC held: the event's +20, or FUNC down in 0026's own books (every key event passes here, whoever owns it: a
     FUNC passed to stock still steps x 8) [measured: +20 stayed 0 with FUNC held in rytm-emu, stock or caught] */
  st.func = e[20] || BIT(st.stock_down, K_FUNC) || BIT(st.our_down, K_FUNC) || BIT(st.both_down, K_FUNC) ? 1 : 0;
  if (idx >= 0 && idx < NENC) {
    st.acc[idx] += delta;
    if (!st.t_enc) st.t_enc = TIMER;
    if (!st.t_e2e) { st.t_e2e = TIMER; st.e2e_c = commits; }
    if (idx < NBIND) echo(brain, idx, delta);
    flush();                          /* the turn goes out now, not at the next tick (in order behind 30 and keys) */
    if (!st.acc[idx]) st.enc_sent_now++;
  }
  return 1;
}

int32_t rui_sysex(const uint8_t *d, int32_t len) {
  uint32_t t0 = TIMER, dt;
  int32_t r = sysex_body(d, len);
  dt = TIMER - t0;
  mt_sum += dt; mt_calls++;
  if (dt > mt_max) mt_max = dt;
  return r;
}

/* ---- 1031: 6-OP FM's chord knobs and MULTISAMPLE's labels (0021's us_cubox) -----------------------------------------
 * MULTISAMPLE is machine 52 (CB TEST; 0021: ext_render, voice flag 0x30 = rytm-teensy core/machines.h kMultiMachine).
 * Its SRC knobs are records 398 443 399 400 401 402 406 407 (BT IMPROVED's five, DSP SAMPLE's unused word-19 copy,
 * FUNC. GEN.'s last two; numbers, CCs and defaults by registry patch): INST VEL LEV RTRG ATK DEC SUS REL
 * (rytm-teensy core/msamp/msamp.h). Their names and looks are set once here. Page 2 (SMPL) of MULTISAMPLE and the E..H
 * knobs of 6-OP FM's are 0021's shared page-2 records (us_p2rec, also the user slots'): 0021's us_page_record calls
 * cu_setup(machine) for these two machines (and forgets its own slot set-up), which writes TUNE FINE STRT LOOP CHD INV
 * SPR VOI over them unless they still hold them. The value texts are the host's (core/poly.cpp value_text, sim/protocol.py
 * chord_value_text): CHD OFF MAJ MIN SUS2 SUS4 7 MAJ7 MIN7 DIM AUG 6 MIN6 9 ADD9 MIN9 5, INV0..3, SPR0..2, VOI AUTO 1..6,
 * each its value as the index, out of range the first; LOOP AUTO / OFF / ON in three zones (msamp.h), RTRG OFF / ON
 * (>= 64). cu_steps answers 0021's ext_steps for them (0029's stepped list knobs): the chord knobs lists of 16 4 3 7,
 * LOOP 3 zones, RTRG 2 zones, INST all 128. */
typedef int32_t (*cu_printf_fn)(void *str, const char *fmt, ...);
#define CU_PRINTF  ((cu_printf_fn)0x40098602u)
#define CU_REC(r)  ((uint32_t *)(0x401bf918u + 0x34u * (uint32_t)(r)))
#define CU_DESC(r) ((uint32_t *)(0x419a4888u + 84u * (uint32_t)(r)))
#define CUBOX      ((volatile uint32_t *)0x4001a3dcu)   /* 0021's us_cubox (.ush): 'CHRD', setup, steps */
#define CU_IDS     ((volatile uint32_t *)0x413db5fcu)   /* sound_param_id_for_index's per-machine table: [m * 8 + index - 9] */
#define CU_DIAL 410      /* 0021's REC_DIAL: a plain dial */
#define CU_BIPOLAR 40    /* SMPL FIN: centred dial */
#define CU_LEVEL 101     /* BD HARD LEV: fader */
#define CU_FM 40
#define CU_WT 46         /* 1034: WAVETABLE (RS TEST; 0021: ext_render, voice flag 0x28) */
#define CU_GR 47         /* 1034: GRANULAR (BT TEST; 0021: ext_render, voice flag 0x38) */
#define CU_LI 48         /* 1051: LIVE IN (LT TEST; 0021: ext_render, voice flag 0x78; rytm-teensy docs/LIVE-IN.md 4) */
#define CU_CP 49         /* 1051: CHOP (MT TEST; 0021: ext_render, voice flag 0x18; rytm-teensy docs/CHOP.md) */
#define CU_MI 50         /* 7o: MIDI (HH TEST; 0021: ext_render, reports 44 / 43; rytm-teensy core/midim/midim.h) */
#define CU_MS 52
#define CU_SA 43         /* 0.5.0: SAMPLER (FUNC. GEN.; 0021: ext_render, voice flag 0x20, tag 0x29C1): page "2" = its SRC row */
/* steps: 0021's ext_steps answer (0029's stepped knobs: mode << 8 | N; 0 continuous). lo / hi (0.5.0, in the padding): the
   record's range lo..hi when hi is not 0 (else 0..127) */
struct cu_knob { const char *lng, *sht; int16_t look; uint8_t text, def; uint16_t steps; uint8_t lo, hi; };
static const int16_t cu_p2[8] = {438, 457, 458, 459, 460, 403, 404, 405};   /* 0021's us_p2rec: sample words 17..24 */
static const int16_t cu_src[8] = {398, 443, 399, 400, 401, 402, 406, 407};  /* MULTISAMPLE / WAVETABLE / GRANULAR P1..P8 */
static const char cu_chd[16][5] = {"OFF", "MAJ", "MIN", "SUS2", "SUS4", "7", "MAJ7", "MIN7",
                                   "DIM", "AUG", "6", "MIN6", "9", "ADD9", "MIN9", "5"};
static const char cu_loop[3][5] = {"AUTO", "OFF", "ON"};
/* 1034: the host's value texts (rytm-teensy docs/WAVETABLE.md 6, docs/GRANULAR.md 5) */
static const char cu_warp[9][5] = {"OFF", "SYNC", "PWM", "FM", "FRMT", "QNT", "BEND", "SQZE", "RM"};   /* 0.5.2: nine zones */
static const char cu_ftyp[8][5] = {"DJ", "LP12", "LP24", "BP12", "BP24", "HP12", "HP24", "LDR"};   /* 0.5.2: WAVETABLE's FTYP */
static const char cu_win[4][6] = {"HANN", "TRI", "TUKEY", "PERC"};
static const char cu_anim[8][5] = {"8BAR", "4BAR", "2BAR", "1BAR", "1/2", "1/4", "1/8", "1/16"};
static const char cu_frz[] = "FRZ", cu_off[] = "OFF";
const char cu_ms_name[] = "MULTISAMP";   /* machine 52's names (registry patches); MULTISAMPLE is clipped in the list */
const char cu_ms_short[] = "MSMP";
const char cu_wt_name[] = "WAVETABLE";   /* 1034: machine 46's names (registry patches) */
const char cu_wt_short[] = "WTBL";
const char cu_gr_name[] = "GRANULAR";    /* 1034: machine 47's names (registry patches) */
const char cu_gr_short[] = "GRAN";
const char cu_li_name[] = "LIVE IN";     /* 1051: machine 48's names (registry patches) */
const char cu_li_short[] = "LVIN";
const char cu_cp_name[] = "CHOP";        /* 1051: machine 49's names (registry patches) */
const char cu_cp_short[] = "CHOP";
const char cu_mi_name[] = "MIDI";        /* 7o: machine 50's names (registry patches) */
const char cu_sa_name[] = "SAMPLER";     /* 0.5.0: machine 43's names (registry patches) */
const char cu_sa_short[] = "SMPR";
static const char cu_play[9][6] = {"FWD", "REV", "FLP", "RLP", "SLICE", "GRAIN", "STRCH", "PLUCK", "WAVE"};   /* the host's 9 zones */
/* 1051: LIVE IN's and CHOP's list texts (rytm-teensy docs/LIVE-IN.md 4, docs/CHOP.md "On the Rytm") */
static const char cu_inpt[4][4] = {"L", "R", "L+R", "STR"};
static const char cu_mon[2][5] = {"ALW", "TRIG"};
static const char cu_slc[] = "SLC";
static const char cu_hold[] = "HOLD";   /* 1051: CHOP's DEC fully up (the host: no decay) */
static const char cu_tape[4][5] = {"SLC", "OFF", "STOP", "SPIN"};
static const char cu_dir[3][4] = {"SLC", "FWD", "REV"};
static const char cu_cloop[4][5] = {"SLC", "OFF", "FWD", "PING"};
static const char cu_dst[4][5] = {"OFF", "DIN", "USBC", "USBA"};   /* 7o, in the host's order (midim.h) */
static const char cu_fmt_db[] = "%dDB", cu_fmt_pd[] = "+%d", cu_fmt_x[] = "X%d", cu_fmt_pct[] = "%d%%";
static const char cu_fm_short[] = "6OP";
static const char cu_fmt_s[] = "%s", cu_fmt_d[] = "%d", cu_fmt_bk[] = "%c%03d", cu_fmt_inv[] = "INV%d", cu_fmt_spr[] = "SPR%d";
/* text: 0 the look's own, 1 OFF / ON, 2 LOOP, 3 CHD, 4 INV, 5 SPR, 6 VOI, 7 WARP (9 zones since 0.5.2), 34 FTYP (8), 8 WIN (4 zones),
   9 SRC (the host's names (47), else names 0..11, a number above), 12 TBL / INST (the host's names, else a number),
   10 HOLD (0..119: v x 99 / 119, 120..127 FRZ), 11 ANIM (0 OFF, then 8BAR 4BAR 2BAR
   1BAR 1/2 1/4 1/8 1/16 by 16s) */
#define CU_CHORD                                                                                                      \
  {"Chord", "CHD", CU_DIAL, 3, 0, 0x610}, {"Inversion", "INV", CU_DIAL, 4, 0, 0x604},                                 \
      {"Spread", "SPR", CU_DIAL, 5, 0, 0x603}, {"Voices", "VOI", CU_DIAL, 6, 0, 0x607}
/* the chord lists of 16 4 3 7; bit 10: a value beyond the end reads as entry 0 (0029), as the host's idx() */
/* 1038, the source banks (docs: rytm-teensy docs/SRC-BANKS.md): GRANULAR SRC, WAVETABLE TBL and MULTISAMPLE INST hold
   index 0..127 in the word's integer byte and the bank 0..7 (A..H) in the fraction's top 3 bits (index << 8 | bank << 5).
   Their knob steps one index a detent (0029 mode 3, all 128) and keeps the bank (bit 11, new in 0029: the stored word's
   fraction bits 0xe0 survive a turn and a lock); the record gets the fine flag (+0x14 = 1, as stock's STA / END), so a
   saved p-lock keeps the fraction (stock's second lock sequence) [measured, rytm-emu: without the flag a saved lock
   keeps 7 bits], and the range 0..0x7fe0 lets bank H's index 127 through. */
#define CU_BANKED 0xb80
#define CU_KEEP   0x800
/* 1045: DSP SAMPLE's SMP (0021's record 441, word 19; fine flag and range by registry patch) banked the same way: its
   value text the SAMPLES list's names (list 0, as GRANULAR SRC), its step 0029's banked one */
#define CU_DSPS_SMP 441
static const struct cu_knob cu_srck[8] = {   /* MULTISAMPLE (rytm-teensy core/msamp/msamp.h) */
    {"Instrument", "INST", CU_DIAL, 12, 0, CU_BANKED}, {"Velocity", "VEL", CU_DIAL, 0, 127, 0},
    {"Level", "LEV", CU_LEVEL, 0, 100, 0},        {"Release Trig", "RTRG", CU_DIAL, 1, 0, 0x102},
    {"Attack", "ATK", CU_BIPOLAR, 0, 64, 0},      {"Decay", "DEC", CU_BIPOLAR, 0, 64, 0},
    {"Sustain", "SUS", CU_BIPOLAR, 0, 64, 0},     {"Release", "REL", CU_BIPOLAR, 0, 64, 0}};
static const struct cu_knob cu_p2k[8] = {
    {"Tune", "TUNE", CU_BIPOLAR, 0, 64, 0}, {"Fine Tune", "FINE", CU_BIPOLAR, 0, 64, 0},
    {"Start", "STRT", CU_DIAL, 0, 0, 0},    {"Loop", "LOOP", CU_DIAL, 2, 0, 0x103}, CU_CHORD};
/* 1034: WAVETABLE and GRANULAR (the host's docs above: names, looks, defaults, lists); 1043: TBL's default 1 (A001, the host's
   BASIC in its wavetable list template), was 0 */
static const struct cu_knob cu_wtk[8] = {
    {"Table", "TBL", CU_DIAL, 12, 1, CU_BANKED},           {"Position", "POS", CU_DIAL, 0, 0, 0},
    {"Warp", "WARP", CU_DIAL, 7, 0, 0x109},       {"Amount", "AMT", CU_DIAL, 0, 0, 0},
    {"Unison", "UNI", CU_DIAL, 0, 0, 0},          {"Sub Osc", "SUB", CU_LEVEL, 0, 0, 0},
    {"Cutoff", "CUT", CU_BIPOLAR, 0, 64, 0},      {"Resonance", "RES", CU_DIAL, 0, 0, 0}};
static const struct cu_knob cu_wtp2k[8] = {
    {"Attack", "ATK", CU_DIAL, 0, 0, 0},          {"Decay", "DEC", CU_DIAL, 0, 64, 0},
    {"Sustain", "SUS", CU_DIAL, 0, 100, 0},       {"Env>Pos", "ENV", CU_BIPOLAR, 0, 64, 0},
    {"Table B", "TBLB", CU_DIAL, 12, 0, CU_BANKED}, {"Position B", "POSB", CU_DIAL, 0, 0, 0},
    {"Mix A-B", "MIX", CU_DIAL, 0, 0, 0},         {"Filter Type", "FTYP", CU_DIAL, 34, 0, 0x108}};
static const struct cu_knob cu_grk[8] = {
    {"Source", "SRC", CU_DIAL, 9, 10, CU_BANKED},         {"Position", "POS", CU_DIAL, 0, 0, 0},
    {"Spray", "SPRY", CU_DIAL, 0, 20, 0},         {"Grain Size", "SIZE", CU_DIAL, 0, 64, 0},
    {"Density", "DENS", CU_DIAL, 0, 64, 0},       {"Pitch Rand", "PRND", CU_DIAL, 0, 0, 0},
    {"Reverse", "REV", CU_DIAL, 0, 0, 0},         {"Window", "WIN", CU_DIAL, 8, 0, 0x104}};
static const struct cu_knob cu_grp2k[8] = {   /* integ-0.3: P11 HOLD (FRZ + FB merged), P12 ANIM; both continuous */
    {"Attack", "ATK", CU_DIAL, 0, 10, 0},         {"Release", "REL", CU_DIAL, 0, 60, 0},
    {"Hold/Freeze", "HOLD", CU_DIAL, 10, 0, 0},   {"Animate", "ANIM", CU_DIAL, 11, 0, 0}, CU_CHORD};
/* p1m / p2m: the machine the SRC / page-2 records were last set up for */
/* 1051: LIVE IN (P1..P8 INPT GAIN GATE HOLD MON ATK DEC SUS, page 2 P9 REL) and CHOP (SRC SLC TUNE MRPH SEED NBR VEL LEV,
   page 2 STUT SLEN TAPE TTIM ATK DEC DIR LOOP: fully down the slice's own setting). Texts: 13 INPT (4 zones), 14 MON (2),
   15 GATE (0 OFF, then -80..-20 DB), 16 SLC (1..64: v / 2 + 1), 17 TUNE (-24..+24), 18 a percentage, 19 SEED (0 OFF),
   20 STUT (SLC, then X2..X16), 22 TAPE (SLC OFF STOP SPIN), 23 DIR (SLC FWD REV), 24 LOOP (SLC OFF FWD PING), 25 SLC
   at 0 else the number (the host's CHOP page shows the time), 26 DEC: 25 with HOLD at 127 (no decay) */
static const struct cu_knob cu_lik[8] = {
    {"Input", "INPT", CU_DIAL, 13, 80, 0x104},    {"Gain", "GAIN", CU_BIPOLAR, 0, 64, 0},
    {"Gate", "GATE", CU_LEVEL, 15, 0, 0},         {"Hold", "HOLD", CU_DIAL, 0, 28, 0},
    {"Monitor", "MON", CU_DIAL, 14, 0, 0x102},    {"Attack", "ATK", CU_DIAL, 0, 0, 0},
    {"Decay", "DEC", CU_DIAL, 0, 77, 0},          {"Sustain", "SUS", CU_LEVEL, 0, 0, 0}};
static const struct cu_knob cu_lip2k[8] = {
    {"Release", "REL", CU_DIAL, 0, 77, 0},        {"-", "-", CU_DIAL, 0, 0, 0}, {"-", "-", CU_DIAL, 0, 0, 0},
    {"-", "-", CU_DIAL, 0, 0, 0},                 {"-", "-", CU_DIAL, 0, 0, 0}, {"-", "-", CU_DIAL, 0, 0, 0},
    {"-", "-", CU_DIAL, 0, 0, 0},                 {"-", "-", CU_DIAL, 0, 0, 0}};
static const struct cu_knob cu_cpk[8] = {
    {"Sample", "SRC", CU_DIAL, 9, 10, CU_BANKED}, {"Slice", "SLC", CU_DIAL, 16, 0, 0x140},
    {"Tune", "TUNE", CU_BIPOLAR, 17, 64, 0},      {"Morph", "MRPH", CU_DIAL, 18, 0, 0},
    {"Shuffle Seed", "SEED", CU_DIAL, 19, 0, 0},  {"Neighbour", "NBR", CU_DIAL, 18, 0, 0},
    {"Velocity", "VEL", CU_DIAL, 18, 64, 0},      {"Level", "LEV", CU_LEVEL, 0, 100, 0}};
static const struct cu_knob cu_cpp2k[8] = {
    {"Stutter", "STUT", CU_DIAL, 20, 0, 0x110},   {"Stutter Len", "SLEN", CU_DIAL, 25, 0, 0},
    {"Tape", "TAPE", CU_DIAL, 22, 0, 0x104},      {"Tape Time", "TTIM", CU_DIAL, 25, 0, 0},
    {"Attack", "ATK", CU_DIAL, 25, 0, 0},         {"Decay", "DEC", CU_DIAL, 26, 0, 0},
    {"Direction", "DIR", CU_DIAL, 23, 0, 0x103},  {"Loop", "LOOP", CU_DIAL, 24, 0, 0x104}};
/* 7o, MIDI: P1..P8 DST CHAN BANK SBNK PROG PB AT MW, P9..P16 VAL1..4 SEL1..4 (rytm-teensy core/midim/midim.h). Texts: 27 DST (4 zones), 28 CHAN
   (16 zones, 1..16), 29 PB (0 OFF, then -63..+63), 30 BANK / SBNK (0 OFF, then 0..126), 31 AT / MW (0 OFF, then 0..127 as sent), 32 SEL (0 OFF, then
   the CC number). PROG: 19 (0 OFF, then the program as a synth's 1..127; sent as n - 1). */
static const struct cu_knob cu_mik[8] = {
    {"Destination", "DST", CU_DIAL, 27, 32, 0x104}, {"Channel", "CHAN", CU_DIAL, 28, 0, 0x110},
    {"Bank", "BANK", CU_DIAL, 30, 0, 0},            {"Sub Bank", "SBNK", CU_DIAL, 30, 0, 0},
    {"Program", "PROG", CU_DIAL, 19, 0, 0},         {"Pitch Bend", "PB", CU_DIAL, 29, 0, 0},
    {"Aftertouch", "AT", CU_DIAL, 31, 0, 0},        {"Mod Wheel", "MW", CU_DIAL, 31, 0, 0}};
static const struct cu_knob cu_mip2k[8] = {
    {"CC 1 Value", "VAL1", CU_DIAL, 0, 0, 0},       {"CC 2 Value", "VAL2", CU_DIAL, 0, 0, 0},
    {"CC 3 Value", "VAL3", CU_DIAL, 0, 0, 0},       {"CC 4 Value", "VAL4", CU_DIAL, 0, 0, 0},
    {"CC 1 Select", "SEL1", CU_DIAL, 32, 0, 0},     {"CC 2 Select", "SEL2", CU_DIAL, 32, 0, 0},
    {"CC 3 Select", "SEL3", CU_DIAL, 32, 0, 0},     {"CC 4 Select", "SEL4", CU_DIAL, 32, 0, 0}};
/* 0.5.0 SAMPLER: knobs B..H of its SRC page are the shared records of words 17..24 (cu_p2), so its table is page 2's in
   word order: TUNE FINE (word 19: SMP, on 441 instead; record 458 labelled "-", its default SMP's 0) PLAY STRT END LOOP LEV. TUNE the stock SMPL TUNE look
   (39: -60..+60 over 4..124), PLAY 9 zones (text 33: FWD REV FLP RLP SLICE GRAIN STRCH PLUCK WAVE), STRT END LOOP 0..120
   (LOOP 0 = OFF, text 19) */
static const struct cu_knob cu_sap2k[8] = {
    {"Tune", "TUNE", 39, 0, 64, 0, 4, 124},            {"Fine Tune", "FINE", CU_BIPOLAR, 0, 64, 0},
    {"-", "-", CU_DIAL, 0, 0, 0},                      {"Play Mode", "PLAY", CU_DIAL, 33, 0, 0x109},
    {"Start", "STRT", CU_DIAL, 0, 0, 0, 0, 120},       {"End", "END", CU_DIAL, 0, 120, 0, 0, 120},
    {"Loop", "LOOP", CU_DIAL, 19, 0, 0, 0, 120},       {"Level", "LEV", CU_LEVEL, 0, 100, 0}};
/* dm / dt / dtick (1051): a choice of LIVE IN or CHOP waiting for its page-2 defaults (cu_defs_tick) */
/* mi_t / mi_tick (7o): the track whose MIDI defaults were just written, its reports held until the words have settled (the live copy glides) */
/* home / dfrom (0.5.0): the selected track's machine while no machine list is up / when a choice was noted (SAMPLER keeps SMP from 45 or 43) */
static struct { uint8_t init, p2m; uint16_t setups; uint32_t texts; uint8_t p1m, dm, dt, mi_t; uint32_t preps, dtick, defs, mi_tick;
                uint8_t home, dfrom, home_t; } cu
    __attribute__((aligned(4)));

/* machine m's knobs: SRC (p2 0) or page 2 (p2 1); 0: not ours (6-OP FM: page 2 only, MULTISAMPLE's, E..H shown) */
static const struct cu_knob *cu_tab(int32_t m, int32_t p2) {
  if (m == CU_WT) return p2 ? cu_wtp2k : cu_wtk;
  if (m == CU_GR) return p2 ? cu_grp2k : cu_grk;
  if (m == CU_MS) return p2 ? cu_p2k : cu_srck;
  if (m == CU_LI) return p2 ? cu_lip2k : cu_lik;   /* 1051 */
  if (m == CU_CP) return p2 ? cu_cpp2k : cu_cpk;
  if (m == CU_MI) return p2 ? cu_mip2k : cu_mik;   /* 7o */
  if (m == CU_SA) return p2 ? cu_sap2k : 0;         /* 0.5.0: no SRC records of its own (cu_src stays) */
  return m == CU_FM && p2 ? cu_p2k : 0;
}
static const char *cu_grp(int32_t m) {
  return m == CU_MS ? cu_ms_short : m == CU_WT ? cu_wt_short : m == CU_GR ? cu_gr_short : m == CU_LI ? cu_li_short
       : m == CU_CP ? cu_cp_short : m == CU_MI ? cu_mi_name : m == CU_SA ? cu_sa_short : cu_fm_short;
}

/* the value text of our records (functor = the record's descriptor + 20, as 0021's R1 measured) */
int32_t cu_text(void *functor, int32_t value, void *str) {
  int32_t r = (int32_t)(((uint32_t)functor - 0x419a4888u - 20u) / 84u), v = value >> 8, i, kind = 0;
  const struct cu_knob *s = cu_tab(cu.p1m, 0), *p = cu_tab(cu.p2m, 1);
  for (i = 0; i < 8; ++i) {
    if (cu_src[i] == r && s) kind = s[i].text;
    if (cu_p2[i] == r && p) kind = p[i].text;
  }
  if (r == CU_DSPS_SMP) kind = 12;   /* 1045 */
  if (v < 0) v = 0;
  if (v > 127) v = 127;
  cu.texts++;
  switch (kind) {
    case 1: return CU_PRINTF(str, cu_fmt_s, v >= 64 ? cu_loop[2] : cu_loop[1]);
    case 2: return CU_PRINTF(str, cu_fmt_s, cu_loop[(v * 3) >> 7]);
    case 3: return CU_PRINTF(str, cu_fmt_s, cu_chd[v < 16 ? v : 0]);
    case 4: return CU_PRINTF(str, cu_fmt_inv, v < 4 ? v : 0);
    case 5: return CU_PRINTF(str, cu_fmt_spr, v < 3 ? v : 0);
    case 6: return v >= 1 && v <= 6 ? CU_PRINTF(str, cu_fmt_d, v) : CU_PRINTF(str, cu_fmt_s, cu_loop[0]);
    case 7: return CU_PRINTF(str, cu_fmt_s, cu_warp[(v * 9) >> 7]);
    case 8: return CU_PRINTF(str, cu_fmt_s, cu_win[(v * 4) >> 7]);
    case 10: return v < 120 ? CU_PRINTF(str, cu_fmt_d, v * 99 / 119) : CU_PRINTF(str, cu_fmt_s, cu_frz);
    case 11: return v ? CU_PRINTF(str, cu_fmt_s, cu_anim[v >> 4]) : CU_PRINTF(str, cu_fmt_s, cu_off);
    case 13: return CU_PRINTF(str, cu_fmt_s, cu_inpt[(v * 4) >> 7]);   /* 1051: LIVE IN, CHOP */
    case 14: return CU_PRINTF(str, cu_fmt_s, cu_mon[(v * 2) >> 7]);
    case 15: return v ? CU_PRINTF(str, cu_fmt_db, -80 + ((v - 1) * 60 + 63) / 126) : CU_PRINTF(str, cu_fmt_s, cu_off);   /* (rounded as the host) */
    case 16: return CU_PRINTF(str, cu_fmt_d, v / 2 + 1);
    case 17: {
      int32_t st = v >= 64 ? ((v - 64) * 48 + 63) / 126 : -(((64 - v) * 48 + 63) / 126);
      return CU_PRINTF(str, st > 0 ? cu_fmt_pd : cu_fmt_d, st);
    }
    case 18: return CU_PRINTF(str, cu_fmt_pct, (v * 100 + 63) / 127);
    case 19: return v ? CU_PRINTF(str, cu_fmt_d, v) : CU_PRINTF(str, cu_fmt_s, cu_off);
    case 20: return (v * 16) >> 7 ? CU_PRINTF(str, cu_fmt_x, ((v * 16) >> 7) + 1) : CU_PRINTF(str, cu_fmt_s, cu_slc);
    case 22: return CU_PRINTF(str, cu_fmt_s, cu_tape[(v * 4) >> 7]);
    case 23: return CU_PRINTF(str, cu_fmt_s, cu_dir[(v * 3) >> 7]);
    case 24: return CU_PRINTF(str, cu_fmt_s, cu_cloop[(v * 4) >> 7]);
    case 25: return v ? CU_PRINTF(str, cu_fmt_d, v) : CU_PRINTF(str, cu_fmt_s, cu_slc);
    case 27: return CU_PRINTF(str, cu_fmt_s, cu_dst[(v * 4) >> 7]);   /* 7o: MIDI */
    case 28: return CU_PRINTF(str, cu_fmt_d, ((v * 16) >> 7) + 1);
    case 29: return v ? CU_PRINTF(str, v > 64 ? cu_fmt_pd : cu_fmt_d, v - 64) : CU_PRINTF(str, cu_fmt_s, cu_off);
    case 30: return v ? CU_PRINTF(str, cu_fmt_d, v - 1) : CU_PRINTF(str, cu_fmt_s, cu_off);
    case 31: return v ? CU_PRINTF(str, cu_fmt_d, (v - 1) * 127 / 126) : CU_PRINTF(str, cu_fmt_s, cu_off);
    case 32: return v ? CU_PRINTF(str, cu_fmt_d, v - 1) : CU_PRINTF(str, cu_fmt_s, cu_off);
    case 33: return CU_PRINTF(str, cu_fmt_s, cu_play[(v * 9) >> 7]);   /* 0.5.0: SAMPLER's PLAY */
    case 34: return CU_PRINTF(str, cu_fmt_s, cu_ftyp[v >> 4]);   /* 0.5.2: WAVETABLE's FTYP (8 zones) */
    case 26: return v >= 127 ? CU_PRINTF(str, cu_fmt_s, cu_hold) : v ? CU_PRINTF(str, cu_fmt_d, v) : CU_PRINTF(str, cu_fmt_s, cu_slc);
    case 9:
    case 12: {   /* 1036: the host's names (47) for GRANULAR SRC / WAVETABLE TBL / MULTISAMPLE INST. 1038: the bank
                    (value bits 5..7). 1043: every bank A..H alike: index 0 OFF, the host's name when it sent that bank's
                    names (bank A: a 47 with bank byte 0, or an old 47 without one) and the row has one, else A005 / B005
                    (no more min(v, total - 1) or GRANULAR's built-in IN MAIN .. texts for bank A) */
      int32_t l = r == CU_DSPS_SMP || cu.p1m == CU_GR || cu.p1m == CU_CP ? 0 : cu.p1m == CU_WT ? 1 : cu.p1m == CU_MS ? 2 : -1,
              bk = value >> 5 & 7;   /* (1051: CHOP's SRC the SAMPLES list's, as GRANULAR's) */
      if (!v) return CU_PRINTF(str, cu_fmt_s, cu_off);
      if (l >= 0 && st.init && ux.nm_bank[l] == bk && ux.nm[l][v][0])   /* (a bank's names: its rows that hold a file) */
        return CU_PRINTF(str, cu_fmt_s, ux.nm[l][v]);
      return CU_PRINTF(str, cu_fmt_bk, 'A' + bk, v);
    }
    default: return CU_PRINTF(str, cu_fmt_d, v);
  }
}

/* record r as knob k: look, value text, names; its range 0..127 and default, as 0021's us_record writes them */
static void cu_knob(int32_t r, const struct cu_knob *k, const char *grp) {
  uint32_t *rec = CU_REC(r), *d = CU_DESC(r);
  const uint32_t *s = CU_DESC(k->look);
  int32_t i;
  for (i = 0; i < 21; ++i) d[i] = s[i];
  if (k->text) d[8] = (uint32_t)cu_text;
  rec[10] = (uint32_t)k->lng;
  rec[11] = (uint32_t)grp;
  rec[12] = (uint32_t)k->sht;
  rec[2] = (uint32_t)k->lo << 8;
  rec[3] = k->hi ? (uint32_t)k->hi << 8 : k->steps & CU_KEEP ? 0x7fe0 : 0x7f00;
  rec[4] = (uint32_t)k->def << 8;
  if (k->steps & CU_KEEP) rec[5] = 1;   /* 1038: the fine flag (+0x14): saved locks keep the bank */
}

/* 1034: MULTISAMPLE, WAVETABLE and GRANULAR share the SRC records cu_src (no free records left: 334..460 are all
   0021's). Machine 46's and 47's SRC pages list them (0021's registry patches); sound_param_id_for_index's table gets
   machine 52's ids for 46 and 47 too (param_tables_build filled it at boot from the records' machine field, 52), and
   the records are set up (names, looks, texts, defaults, the machine field +0x00 = m) for the machine that uses them:
   the selected track's (cu_setup, every UI tick) and the one set_machine is about to give a track (cu_prep: its
   defaults are then this machine's). */
static void cu_src_setup(int32_t m) {
  const struct cu_knob *k = cu_tab(m, 0);
  int32_t j;
  if (!k || m == CU_FM) return;
  for (j = 0; j < 8; ++j)   /* (1051: LIVE IN 48 and CHOP 49 too) */
    CU_IDS[CU_WT * 8 + j] = CU_IDS[CU_GR * 8 + j] = CU_IDS[CU_LI * 8 + j] = CU_IDS[CU_CP * 8 + j] = CU_IDS[CU_MI * 8 + j] = CU_IDS[CU_MS * 8 + j];
  if (cu.p1m == m && CU_REC(cu_src[0])[12] == (uint32_t)k[0].sht && CU_REC(cu_src[7])[12] == (uint32_t)k[7].sht &&
      CU_REC(cu_src[0])[0] == (uint32_t)m)
    return;
  for (j = 0; j < 8; ++j) {
    cu_knob(cu_src[j], &k[j], cu_grp(m));
    CU_REC(cu_src[j])[0] = (uint32_t)m;
  }
  cu.p1m = (uint8_t)m;
}

/* 0021's us_page_record, machine 40, 46, 47 or 52 (UI task): the SRC records (not 6-OP FM's) and page 2's shared records
   as this machine's, unless they still are */
void cu_setup(int32_t m) {
  const struct cu_knob *k = cu_tab(m, 1);
  int32_t j;
  if (!k) return;
  cu_src_setup(m);
  if (cu.p2m == m && CU_REC(cu_p2[0])[12] == (uint32_t)k[0].sht && CU_REC(cu_p2[7])[12] == (uint32_t)k[7].sht &&
      CU_REC(cu_p2[0])[11] == (uint32_t)cu_grp(m))
    return;
  for (j = 0; j < 8; ++j) cu_knob(cu_p2[j], &k[j], cu_grp(m));
  cu.p2m = (uint8_t)m;
  cu.setups++;
}

/* 1034: set_machine's entry (0x400bd14e, registry detour cu_setm_det): the SRC records as machine m's before it writes
   the machine's defaults (sound_init_defaults reads them through the records) */
void cu_prep(int32_t m, int32_t t) {
  if (!cu.init) return;
  cu.preps++;
  cu_src_setup(m);
  /* 1051: LIVE IN and CHOP want page 2's defaults too, which set_machine leaves as the stock sample page's words (TUN 64,
     LOP 100 ... [measured, cu_emu]): CHOP's page 2 is per-hit overrides whose fully-down zone is the slice's own, so those
     words would stutter, tape-stop, reverse and loop every hit. Noted here, written by cu_defs_tick once the choice stays
     (the machine list closed: its cursor's previews call set_machine too) */
  /* (only a choice made in the machine list: a kit / sound / project load that calls set_machine keeps its own words) */
  if ((m == CU_LI || m == CU_CP || m == CU_MI || m == CU_SA) && (uint32_t)t < 12u && sv.top_vt == 0x401e5bf4u) {
    cu.dm = (uint8_t)m; cu.dt = (uint8_t)t; cu.dtick = st.ticks; cu.dfrom = t == cu.home_t ? cu.home : 0;
  }
}

/* 0021's ext_steps for a record no user slot owns: ours stepped (mode << 8 | N), 0 continuous */
int32_t cu_steps(int32_t r) {
  int32_t t = SEL_TRACK, m, i;
  const struct cu_knob *k;
  if (r < -12) {   /* 7o, 0021's us_step, the UI task: track -13 - r chose its machine in the SOUND menu, which has no list view for cu_prep to see */
    t = -13 - r;
    m = MACHINE_OF(t);
    if ((uint32_t)t < 12u && (m == CU_LI || m == CU_CP || m == CU_MI || m == CU_SA)) { cu.dm = (uint8_t)m; cu.dt = (uint8_t)t; cu.dtick = st.ticks; cu.dfrom = t == cu.home_t ? cu.home : 0; }
    return 0;
  }
  if (r < 0) {   /* 7o, ext_render (the audio interrupt, reads only): track -1 - r on MIDI is being set up: chosen, or its defaults not settled */
    if (cu.dm == CU_MI && cu.dt == -1 - r) return 1;
    return cu.mi_t == -r && st.ticks - cu.mi_tick < 4;
  }
  k = cu_tab(cu.p1m, 0);
  if (r == CU_DSPS_SMP) return CU_BANKED;   /* 1045 */
  for (i = 0; i < 8; ++i)
    if (cu_src[i] == r) return k ? k[i].steps : 0;
  if (t > 11) t = 0;
  m = MACHINE_OF(t);
  if (m != cu.p2m || !(k = cu_tab(m, 1)) || CU_REC(cu_p2[7])[12] != (uint32_t)k[7].sht) return 0;
  for (i = 0; i < 8 && cu_p2[i] != r; ++i) ;
  if (i == 8 || (m == CU_FM && i < 4)) return 0;   /* 6-OP FM: E..H only */
  return k[i].steps;
}

int32_t cu_mi_settling(int32_t t) { return cu.mi_t == t + 1 && st.ticks - cu.mi_tick < 16; }

static void cu_tick(void) {
  uint32_t *d = CU_DESC(CU_DSPS_SMP);
  /* 1045: SMP's value text ours, once 0021 has given the record its dial (ext_descriptors, at its first value text);
     0029 then wraps it (keeping ours as the record's own text) */
  if (d[8] != (uint32_t)cu_text && d[8] == CU_DESC(CU_DIAL)[8]) d[8] = (uint32_t)cu_text;
  if (sv.top_vt != 0x401e5bf4u && SEL_TRACK <= 11) {   /* 0.5.0: frozen while the machine list is up; SMP is kept only for that track */
    cu.home = (uint8_t)MACHINE_OF(SEL_TRACK);
    cu.home_t = (uint8_t)SEL_TRACK;
  }
  if (cu.init || CUBOX[0] != 0x43485244u) return;   /* once; not with a 0021 without us_cubox */
  cu.init = 1;
  cu_src_setup(CU_MS);
  CUBOX[2] = (uint32_t)cu_steps;
  CUBOX[1] = (uint32_t)cu_setup;
}

__asm__(
    "  .text\n"
    "  .globl cu_setm_det\n"
    "  .align 2\n"
    "cu_setm_det:\n"                 /* set_machine(sound, machine, track, flag): machine at 8(%sp), track at 12(%sp) */
    "  move.l 12(%sp),-(%sp)\n"      /* 1051: cu_prep(machine, track) */
    "  move.l 12(%sp),-(%sp)\n"
    "  jsr cu_prep\n"
    "  addq.l #8,%sp\n"
    "  link.w %fp,#-40\n"            /* displaced */
    "  movem.l %d2-%d6/%a2-%a4,(%sp)\n"   /* displaced */
    "  jmp 0x400bd156\n");

/* 1036: the host's 48 (a touchscreen's pick of a source / table / instrument) in the UI task: P(k + 1) of track t as a
   knob turn writes it - 0021's us_set: the live copy (SET_PARAM 0x4011f3fa, container index 9 + k) and kit_param_changed
   (0x4003355c) on the KitBank with the parameter's record (sound_param_id_for_index 0x40007028(9 + k, machine)), whose
   drain writes the kit word and the project's copy (saved, kept over a power-off). The drain keeps a record of the
   track's machine only: on MULTISAMPLE / WAVETABLE / GRANULAR (1051: LIVE IN and CHOP, their page 2 too), whose SRC
   records are shared (1034), the records must be
   set up for the track's machine (the selected track's; else refused: status 1). Answered 48 1 <track> <param>
   <status 0 written / 1 refused / 2 no such parameter on its machine>. 1038: a fifth byte, flags; bit 0 = the bank list's
   commit: when trigs were held at its YES (ls_lock) P1 is locked on those steps instead (status 4 locked, 3 the
   pattern's lock slots full: nothing written). */
typedef int32_t (*spid_fn)(int32_t index, int32_t machine);
typedef void (*setp_fn)(int32_t value, int32_t track, int32_t index);
#define SPID       ((spid_fn)0x40007028u)
#define SET_PARAM  ((setp_fn)0x4011f3fau)
#define US_BANK    ((void *(*)(void))0x40194618u)
#define US_COMMIT  ((void (*)(void *bank, int32_t track, int32_t record, int32_t value))0x4003355cu)
static void wr_tick(void) {
  while (ux.wr_n) {   /* the replies first (in order) */
    if (!send3(0x48, ux.wr[0][0], ux.wr[0][1], ux.wr[0][2])) return;
    uint32_t i;
    for (i = 1; i < ux.wr_n; ++i) { ux.wr[i - 1][0] = ux.wr[i][0]; ux.wr[i - 1][1] = ux.wr[i][1]; ux.wr[i - 1][2] = ux.wr[i][2]; }
    ux.wr_n--;
    ux.w_sent++;
  }
  while (ux.wq_t != ux.wq_h && ux.wr_n < WQ_N) {
    const uint8_t *q = ux.wq[ux.wq_t % WQ_N];
    int32_t t = q[0], k = q[1], m = MACHINE_OF(t), rec = SPID(9 + k, m), v = (int32_t)q[2] << 8 | (int32_t)q[3] << 1;
    uint8_t status = 0, fl = ux.wq_flags[ux.wq_t % WQ_N];
    int32_t lk = -1;
    if (rec <= 0) status = 2;
    else if (k < 8 && (m == CU_WT || m == CU_GR || m == CU_MS || m == CU_LI || m == CU_CP || m == CU_MI) &&
             CU_REC(cu_src[0])[0] != (uint32_t)m) status = 1;   /* (1051: LIVE IN and CHOP share the SRC records too) */
    else if (k >= 8 && (m == CU_LI || m == CU_CP || m == CU_MI) && cu.p2m != (uint32_t)m)
      status = 1;   /* 1051: their page 2 too. 0.5.0: never SAMPLER: SMP is 441 (DSP SAMPLE's own) and the shared page-2
                       records' kind is 0x36 (>= 53), so the drain writes the word whatever they are set up for, unclamped */
    else if ((k == 0 || (k == DSPS_P && SMP_M(m)) || (k == TBLB_P && m == CU_WT)) && (fl & 1) && (lk = ls_lock(t, v, 9 + k)) >= 0) {   /* 1038: the
                                                                     list's YES with trigs held: locks (1045: P11 too) */
      status = lk ? 3 : 4;
      if (lk) ux.w_full++; else ux.w_locked++;
    } else {
      SET_PARAM(v, t, 9 + k);
      US_COMMIT(US_BANK(), t, rec, v);
      ux.w_done++;
    }
    if (status && status != 4) ux.w_refused++;
    ux.wr[ux.wr_n][0] = (uint8_t)t; ux.wr[ux.wr_n][1] = (uint8_t)k; ux.wr[ux.wr_n][2] = status;
    ux.wr_n++;
    ux.wq_t++;
  }
}

/* 1051: LIVE IN's / CHOP's page-2 defaults (cu_prep noted the choice): once the track still plays that machine and the
   machine list has closed (MachineListView 0x401e5bf4 not on top), P9..P16 written as knob turns (us_set's way, as the
   host's 48: the live copy and kit_param_changed) from the shared records set up for it; a choice that went (NO, the
   cursor moved on) is dropped. */
static void cu_defs_tick(void) {
  int32_t t = cu.dt, m = cu.dm, k;
  const struct cu_knob *kn;
  if (!m) return;
  if (MACHINE_OF(t) != m) { if (st.ticks - cu.dtick > 4) cu.dm = 0; return; }
  if (sv.top_vt == 0x401e5bf4u || st.ticks - cu.dtick < 2 || !(kn = cu_tab(m, 1))) return;
  cu_setup(m);
  for (k = 8; k < 16; ++k) {
    int32_t rec = SPID(9 + k, m), v = (int32_t)kn[k - 8].def << 8;
    if (rec <= 0) continue;
    if (m == CU_SA && k == 10 && SMP_M(cu.dfrom)) continue;   /* 0.5.0: from DSP SAMPLE or SAMPLER its sample (word 19) stays */
    SET_PARAM(v, t, 9 + k);
    US_COMMIT(US_BANK(), t, rec, v);
  }
  cu.defs++;
  if (m == CU_MI) { cu.mi_t = (uint8_t)(t + 1); cu.mi_tick = st.ticks; }   /* 7o: before dm clears: no gap in the hold */
  cu.dm = 0;
}

/* 1036b: the Pi display's reports (49), after everything else of the tick:
     49 1 1 <page 1..5>                              UP + T1..T5
     49 1 4 <on>                                     1044: UP held alone (1), let go (0): the host's combo map
     49 1 2 <track> <machine> <name 12 B>            the selected track, its machine (0..52) and long name: on a change, a
                                                     hello
     49 1 3 <track> {<value 0..127> <label 4 B>} x 8 its P1..P8 (the kit words, the SRC page's knobs) and their short
                                                     names (the records'): on a change, a hello
   The names: the machine table 0x401befa4 + 8 m (long, short; 0026's own for 46, 47, 52 by registry patch) [code]; the
   labels: the record (sound_param_id_for_index(9 + k, m)) +0x30 (its short name pointer, as cu_knob sets it). */
#define MNAME(m)  (*(const char *const *)(0x401befa4u + 8u * (uint32_t)(m)))
static int32_t dp_ptr_ok(const char *p) { return (uint32_t)p >= 0x40000000u && (uint32_t)p < 0x44000000u; }
static void dp_tick(void) {
  uint8_t m[56];
  int32_t t = SEL_TRACK, mc, i, k, n;
  if (dp.page_req) {
    uint8_t b[10] = {0xf0, 0x7d, 0x52, 0x54, 0x49, 0x01, 0x01, (uint8_t)dp.page_req, 0xf7, 0};
    if (!send(b, 9)) return;
    dp.page_req = 0;
  }
  /* 1044: 49 1 4 <1 / 0>: UP held alone on the stock screen (not in a stock menu: UP is its cursor there) / let go */
  /* 1050: 49 1 5 <1 / 0>: the same with the page open (not aside): the host shows the map over its page and that page
     again at the release. A new sub-id, so an older host (which would close its page at 49 1 4 0) ignores it. */
  if (k44.up_on && !k44.up_map && !k44.up_trig && !(st.active && st.aside) && st.ticks - k44.up_t0 >= UP_MAP_TICKS &&
      !up_cursor(sv.top_vt)) {   /* (1051: not in a stock list either: the machine list's held UP scrolls) */
    k44.up_map = 1;
    k44.map_page = st.active ? 1 : 0;
    k44.map_req = 1;
  }
  if (k44.map_req) {
    uint8_t b[10] = {0xf0, 0x7d, 0x52, 0x54, 0x49, 0x01, (uint8_t)(k44.map_page ? 0x05 : 0x04), (uint8_t)(k44.map_req == 1),
                     0xf7, 0};
    if (!send(b, 9)) return;
    if (k44.map_page) { if (k44.map_req == 1) k44.pmap_on++; else k44.pmap_off++; }
    else if (k44.map_req == 1) k44.map_on++; else k44.map_off++;
    if (k44.map_req == 2) k44.map_page = 0;
    k44.map_req = 0;
  }
  if (t < 0 || t > 11) return;
  mc = MACHINE_OF(t);
  if (dp.hellos != st.hellos) { dp.hellos = st.hellos; dp.valid = 0; }
  if (!dp.valid || dp.t != t || dp.m != mc) {
    const char *nm = mc >= 0 && mc <= 52 ? MNAME(mc) : 0;
    n = 0;
    m[n++] = 0xf0; m[n++] = 0x7d; m[n++] = 0x52; m[n++] = 0x54; m[n++] = 0x49; m[n++] = 0x01; m[n++] = 0x02;
    m[n++] = (uint8_t)t; m[n++] = (uint8_t)(mc & 0x7f);
    for (i = 0, k = nm && dp_ptr_ok(nm); i < 12; ++i) {   /* up to the NUL, then NULs */
      if (k && !(nm[i] > 0 && nm[i] < 0x7f)) k = 0;
      m[n + i] = (uint8_t)(k ? nm[i] : 0);
    }
    n += 12;
    m[n++] = 0xf7;
    if (!send(m, n)) return;
    dp.t = (uint8_t)t; dp.m = (uint8_t)mc; dp.valid = 1; dp.owed3 = 1;
    dp.sent2++;
  }
  for (k = 0; k < 8; ++k) {
    uint8_t v = mc == SA_M ? 0 : (uint8_t)(*KWORD(t, k) & 0x7f);   /* 0.5.0: SAMPLER's P1..P8 0, as its 03 / 04 */
    int32_t rec = SPID(9 + k, mc);
    const char *l = rec > 0 ? (const char *)CU_REC(rec)[12] : 0;
    char lb[4] = {0, 0, 0, 0};
    for (i = 0; i < 4 && l && dp_ptr_ok(l) && l[i] > 0 && l[i] < 0x7f; ++i) lb[i] = l[i];
    if (v != dp.v[k] || lb[0] != dp.lab[k][0] || lb[1] != dp.lab[k][1] || lb[2] != dp.lab[k][2] || lb[3] != dp.lab[k][3]) {
      dp.v[k] = v;
      for (i = 0; i < 4; ++i) dp.lab[k][i] = lb[i];
      dp.owed3 = 1;
    }
  }
  if (!dp.owed3) return;
  n = 0;
  m[n++] = 0xf0; m[n++] = 0x7d; m[n++] = 0x52; m[n++] = 0x54; m[n++] = 0x49; m[n++] = 0x01; m[n++] = 0x03; m[n++] = (uint8_t)t;
  for (k = 0; k < 8; ++k) {
    m[n++] = dp.v[k];
    for (i = 0; i < 4; ++i) m[n++] = (uint8_t)dp.lab[k][i];
  }
  m[n++] = 0xf7;
  if (!send(m, n)) return;
  dp.owed3 = 0;
  dp.sent3++;
}

/* ---- 0.5.0: the QUICK PERF knob, the Rytm's scene, the host command (design.md "0.5.0"; rytm-teensy sim/protocol.py
 * SEQ_QPERF, SEQ_SCENE, HOST_CMD; core/mod/scene.h, core/mod/rytm_out.h)
 * Rytm -> host  2D 01 0E <pos >> 7> <pos & 7F> <mask lo7> <mask hi5> <flags>   the knob 0..255 (the OS's word, the panel
 *               MCU's last message), the PERF macros on it (the kit's 12 bits), flags bit 0 FUNC held, bit 1 the knob has
 *               sent since the Rytm booted (its word or time stamp changed, or not 0 at the first block: until then pos
 *               means nothing), bit 2 the macros muted (scene morph: QP_MUTED,
 *               the gate 0x8000ed74; caps2 bit 1 says the build sends it). On a change, at most one per QP_GAP audio blocks
 *               (8 ms), the newest when its time comes (a value in between may be skipped, the last never), from the audio
 *               interrupt by isr_send (polled every block: 1500 a second); again after each hello.
 *               2D 01 0F <n>   the active scene 1..12, 0 none (the kit's byte), on a change by any path (pads, CC 92,
 *               the host command, a kit load) at the next UI tick, and after each hello.
 *               2D 01 10 <op> <status>   the host command's answer: 0 done, 1 refused (a bad op or value).
 * host -> Rytm  5A 01 01 <set lo7> <set hi5> <clr lo7> <clr hi5>   MUTE: the tracks in set muted, those in clr (and not
 *               in set) unmuted, by the OS's own setter (mute_set, as CC 94: no toggle, no CC out)
 *               5A 01 02 <n 0..12>   SCENE: n engaged, 0 none (scene_set, as CC 92)
 *               5A 01 03 <macro 1..12> <value 0..127>   PERF: the macro's amount value << 8 (as a PERF CC)
 *               Run in the MIDI task (0022's router -> rui_sysex), the task the OS runs those CCs in [measured]. */
#define QP_POS    (*(const volatile uint32_t *)0x42f9210cu)   /* the pot, 0..255, never cleared [measured, 1.73 + 1.74] */
#define QP_STAMP  (*(const volatile uint32_t *)0x42f92110u)   /* its message's time stamp (cleared once posted) [code] */
#define QP_FUNC   (*(const volatile uint8_t *)0x418d1346u & 0x20u)   /* panel key state group 6 bit 5 [measured] */
#define QP_MUTED  (*(const volatile uint32_t *)0x8000ed74u)   /* stage G's gate: the QUICK PERF macros muted (nonzero),
                                                                 the active kit's + 2495 copied by 0x4011f816 [measured] */
#define QP_GAP    12u                                         /* audio blocks: 8 ms */
#define QP_APP    ((uint8_t *(*)(void))0x4017f83eu)           /* the app singleton (CC 92 / 94's) */
#define QP_MASK   ((int32_t (*)(void *))0x400a6da2u)          /* (app + 352): the kit's macros on the pot (the type-5 handler's) */
#define QP_SCENE  ((void (*)(void *, int32_t, int32_t))0x400a7d04u)            /* scene_set(app + 352, 0..11 / -1, send) */
#define QP_MUTE   ((void (*)(void *, int32_t, int32_t, int32_t))0x400b786cu)   /* mute_set(app + 48, track, on, send) */
#define QP_PERFO  ((void *(*)(void))0x40194888u)                               /* the macros' owner (a PERF CC's) */
#define QP_PERF   ((void (*)(void *, int32_t, int32_t))0x400b90a4u)            /* (object, macro 0..11, value << 8) */
#define QP_KSCENE 0x97eu                                      /* kit + 0x97e: the scene 0..11, 0xff none [measured] */
typedef uint8_t *(*qp_kit_fn)(void *);

/* the report's word: what the 0E says (the audio interrupt's compare, and qp_tick's) */
static uint32_t qp_word(uint32_t pos) {
  return (pos & 0xffu) << 16 | (qp.mask & 0xfffu) << 4 | (QP_MUTED ? 4u : 0u) | (qp.moved ? 2u : 0u) | (QP_FUNC ? 1u : 0u);
}
/* the audio interrupt (rin_slow): the knob's report. 1: a change is waiting (its 8 ms, or the sender): the next block
   again; 0: nothing to say (rin_slow may close the gate) */
static int32_t qp_isr(void) {
  uint32_t pos = QP_POS, mk = qp.mask & 0xfffu, v, o = qp.owe_n;
  uint8_t m[13];
  if (!qp.init) { qp.init = 1; qp.pos0 = pos; qp.stamp0 = QP_STAMP; qp.moved = pos != 0; qp.last = 0xffffffffu; }
  if (!qp.moved && (pos != qp.pos0 || QP_STAMP != qp.stamp0)) qp.moved = 1;
  if (!qp.live || rui_quiet) return 0;   /* quiet: compared again at the wake (qp.last kept) */
  pos &= 0xffu;
  v = qp_word(pos);
  if (v == qp.last && o == qp.owes) return 0;
  if (SQ_BLK - qp.blk < QP_GAP) return 1;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = 0x0e;
  m[7] = (uint8_t)(pos >> 7); m[8] = (uint8_t)(pos & 0x7f); m[9] = (uint8_t)(mk & 0x7f); m[10] = (uint8_t)(mk >> 7);
  m[11] = (uint8_t)(v & 7u); m[12] = 0xf7;
  if (!isr_send(m, 13)) return 1;        /* the next block */
  if (qp.sent && (!qp.gmin || SQ_BLK - qp.blk < qp.gmin)) qp.gmin = SQ_BLK - qp.blk;
  qp.last = v; qp.owes = o; qp.blk = SQ_BLK; qp.sent++;
  return 0;
}

/* ---- pm (0.5.0): the Sidecar modulates the Rytm's own sound parameters (design.md "pm", and
 * the param-mod contract in the maintainer's design notes). Per (track t 0..12, word w) an entry: an OFFSET (the host's summed
 * sources) and an OVERRIDE with a mix (it replaces the base: the smoother's state, a Rytm p-lock included). They act in
 * the stage S around the audio interrupt's LFO call (pmo_lfo_det, registry: 0x40120fae `jsr lfo_block`): pmo_pre on
 * words 1..8 (LFO 1's own settings, read by it), the stock LFO, pmo_post on 9..41, then the VELOCITY MOD /
 * AFTERTOUCH route amounts (w 48..55: the stock route4 again with the amount's change, as stage E applies the stored
 * amount) and the trig velocity (w 56: pmo_vel_det in trig_fire, registry 0x4009afa0). S writes only the effective
 * array, which stage A rebuilds from the state every block: never the kit, the sound, the screen.
 * host -> Rytm  5A 01 04 <kit> <ramp> <n> {<t> <w> <hi> <lo>} x n      OFFSET, v 14-bit two's complement, 1/64 step
 *               5A 01 05 <kit> <ramp> <n> {<t> <w | jump << 6> <hi> <lo> <mix>} x n   OVERRIDE, v 1/128 step, mix /127
 *               5A 01 06 <kit> <ramp> <mask lo7> <mask hi6>           CLEAR the tracks in the mask (offset, mix -> 0)
 *               5A 01 07                                              STATUS
 *               5A 01 09 <kit> <n 1..20> {<t> <w> <flags: 1 A, 2 B> <a hi lo> <b hi lo>} x n   MORPH-SET (P3), 1/128 step;
 *                                                                     flags 0 removes the part (design.md "pm morph")
 *               5A 01 0A <kit> <f hi7> <lo7> <ramp>                   FADER (P3), f 0..16383
 * Rytm -> host  2D 01 10 <op> 1 (refused), 2D 01 10 <op> 2 (slots full, at most once a second), a done op nothing;
 *               2D 01 11 <slots, 127 max> <ring drops hi lo> <kit drops hi lo> <timeouts> <flags: 1 an override skipped
 *               for a scene lock in the last second, 2 the hook ran in the last block> <morph parts, 127 max (P3)>
 *               <LFO 2: flags> <mask lo7> <mask hi6> <why> (lf2_status, at the end; a host reads the bytes it knows)
 * The MIDI task checks a message and queues its records (ring: one writer, one reader); the audio interrupt drains the
 * ring, owns the entries and the ramps. 250 ms without a 04..06, a USB port drop or a hello: everything fades out over
 * 32 blocks; a kit change or reload: everything freed at once. */
/* (the pm state, its defines and records: above, after qp) */

static int32_t pmo_word_ok(uint32_t t, uint32_t w, uint32_t op) {
  if (t > 12) return 0;
  if (w >= 1 && w <= 41) return w != 4 && !(t == 12 && (w == 29 || w >= 38));   /* 0 / 4 / the FX's 29, 38..41 never */
  if (w >= 48 && w <= 55) return t < 12 && op == 4;                             /* VM1..4, AT1..4: offsets only */
  return w == 56 && t < 12;                                                      /* VEL */
}

/* ms (scene morph): param_apply_delta at +0x1c (0x400378c2: the track resolved; ms_pad_det below). 1: the turn is the
   scene edit's - reported (coalesced, ms_acc_out), never written; or refused (NOT LOCKABLE), never written either -
   and stock skips it; 0: stock's, unchanged. Lockable: words 1..41 by the ROM record's +4 as pm's rules (not 0 / 4,
   not the FX's 29 / 38..41), never the TRIG page's ids 28..38 (their +4 collide with sound words) nor a record whose
   +4 is -1 (0029's pages) [P0 padword]. The base: stock's own stored value of that id on the view's parameter set
   (vtable +160 with -1, then the set's read at +0x28, as 0029's sfu_get) [measured: ms_emu.py edbase]. A later gate
   (CTRL ALL) is reserved here: one function for both. */
typedef void **(*ms_set_fn)(void *, int32_t);
typedef int32_t (*ms_rd_fn)(void *, int32_t);
int32_t ms_pad(void **view, uint32_t id, uint32_t track, int32_t delta, uint32_t func) {
  int32_t w;
  ms.gates++;
  if (!ms.side || !ms.on) return 0;
  w = id < 28 || (id > 38 && id < MS_NREC) ? *(const volatile int32_t *)(MS_REC + 0x34u * id + 4u) : -1;
  if (w < 1 || w > 41 || !pmo_word_ok(track, (uint32_t)w, 5)) { ms.nolock++; ms_say("NOT LOCKABLE"); return 1; }
  func = (func & 0xff) ? 1u : 0u;
  if (ms.acc_on && (ms.acc_t != track || ms.acc_w != (uint32_t)w || ms.acc_f != func || ms.acc_side != ms.side)) {
    ms_acc_out();
    ms_acc_drop();
    ms.acc_on = 0;
  }
  if (!ms.acc_on) {
    void **set = ((ms_set_fn)((uint32_t *)*view)[160 / 4])(view, -1);
    int32_t v = ((ms_rd_fn)((uint32_t *)*set)[0x28 / 4])(set, (int32_t)id);
    ms.base_raw = (uint32_t)v;
    v >>= 1;                       /* 8.8 -> 7.7 */
    ms.acc_base = v < 0 ? 0u : v > 0x3fff ? 0x3fffu : (uint32_t)v;
    ms.acc_on = 1; ms.acc_t = track; ms.acc_w = (uint32_t)w; ms.acc_f = func; ms.acc_side = ms.side; ms.acc_d = 0;
  }
  ms.acc_d += delta;
  return 1;
}
__asm__(
    "  .text\n"
    "  .globl ms_pad_det\n"
    "  .align 2\n"
    /* param_apply_delta at 0x400378c2 (6 B: `moveal %a2@,%a0; pea 0xffffffff`, where 0013's hpf_delta rejoins), the
       track lookup's argument still pushed: 0 it, 4..12 d2 / d3 / a2, 16 the return, 20 view, 24 id, 28 delta, 32 func;
       d0 the track. ms_pad(view, id, track, delta, func): 0 -> d0 back, the two displaced instructions, 0x400378c8;
       1 -> param_apply_delta's own epilogue (its argument and the saved d0 dropped first). */
    "ms_pad_det:\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 36(%sp),-(%sp)\n"
    "  move.l 36(%sp),-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 40(%sp),-(%sp)\n"
    "  move.l 40(%sp),-(%sp)\n"
    "  jsr ms_pad\n"
    "  lea 20(%sp),%sp\n"
    "  tst.l %d0\n"
    "  bne.s 1f\n"
    "  move.l (%sp)+,%d0\n"
    "  movea.l (%a2),%a0\n"
    "  pea 0xffffffff\n"
    "  jmp 0x400378c8\n"
    "1:\n"
    "  addq.l #8,%sp\n"
    "  movem.l (%sp),%d2-%d3/%a2\n"
    "  lea 12(%sp),%sp\n"
    "  moveq #0,%d0\n"
    "  rts\n");

/* ms: a DATA ENTRY knob's press under a held side removes that parameter's scene lock (2026-11-26: as the
   Octatrack's trig + knob press removes a p-lock). The page's key handler (0x4003a544, the one every stock page class
   has at vtable +12) takes PUSH_A..H (0x70..0x77) at 0x4003a5d6: idx = key - 0x70, id = the page's vtable +156 (view,
   idx), word = the ROM record's +4 (as the turn's param_apply_delta gets the same id [measured: ms_emu.py edclr
   notes]); at 0x4003a5fc, after both, ms_knob_det asks ms_knob. 1: eaten (stock's press - its p-lock clear under a held
   trig, its popup - never runs) and, for a lockable word, reported (2D 01 14 <side> <t> <w>: the track as the turn's,
   0x400b693e of the view's +116); a word that is not lockable (the same rule as ms_pad's) shows NOT LOCKABLE and
   sends nothing. A press with no side held is stock's, unchanged. The release of an eaten press is eaten too (ms.pushd:
   also after the side let go: stock would clear a lock on a release it never had the press of); a repeat of the held
   press under the side is eaten without a second report. */
int32_t ms_knob(void *view, const uint32_t *ev, uint32_t id) {
  uint32_t idx = (ev[3] & 0xff) - K_PUSH0, bit = 1u << (idx & 31);
  int32_t w;
  uint32_t track;
  uint8_t d[8];
  if (idx > 7) return 0;
  if (!(ev[4] & 1)) {                  /* a release goes where its press went */
    if (!(ms.pushd & bit)) return 0;
    ms.pushd &= ~bit;
    return 1;
  }
  if (!ms.on || !ms.side) {            /* stock's press (a stale bit of a release that never came: dropped) */
    ms.pushd &= ~bit;
    return 0;
  }
  if (ms.pushd & bit) return 1;        /* a repeat of the eaten press */
  ms.pushd |= bit;
  w = id < 28 || (id > 38 && id < MS_NREC) ? *(const volatile int32_t *)(MS_REC + 0x34u * id + 4u) : -1;
  track = ((uint32_t (*)(uint32_t))0x400b68d2u)(*(const uint32_t *)((const uint8_t *)view + 116));
  if (w < 1 || w > 41 || !pmo_word_ok(track, (uint32_t)w, 5)) { ms.nolock++; ms_say("NOT LOCKABLE"); return 1; }
  ms_acc_out();                        /* a turn of the knob still being coalesced goes first */
  ms_acc_drop();
  ms.acc_on = 0;
  d[0] = 0x14; d[1] = (uint8_t)(ms.side - 1); d[2] = (uint8_t)track; d[3] = (uint8_t)w;
  d[4] = d[5] = d[6] = d[7] = 0;
  ms_push(d);
  ms.clrs++;
  return 1;
}
__asm__(
    "  .text\n"
    "  .globl ms_knob_det\n"
    "  .align 2\n"
    /* the page key handler at 0x4003a5fc (6 B: `movel %d0,%fp@(-20); tstl %d4`, nothing pc-relative; the beqw behind it
       at 0x4003a602 takes the flags): a2 the page, d2 the event, d4 the param id (0: none), d0 the record's word. 0 ->
       the two displaced instructions, back at 0x4003a602; 1 -> the handler's own end with d3 = 1 (as its "no id" exit,
       0x4003a91c: moveq #1,%d3 and 0x4003ac56's epilogue, the frame is a6's). */
    "ms_knob_det:\n"
    "  lea -16(%sp),%sp\n"
    "  movem.l %d0-%d1/%a0-%a1,(%sp)\n"
    "  move.l %d4,-(%sp)\n"
    "  move.l %d2,-(%sp)\n"
    "  move.l %a2,-(%sp)\n"
    "  jsr ms_knob\n"
    "  lea 12(%sp),%sp\n"
    "  tst.l %d0\n"
    "  bne.s 1f\n"
    "  movem.l (%sp),%d0-%d1/%a0-%a1\n"
    "  lea 16(%sp),%sp\n"
    "  move.l %d0,-20(%fp)\n"
    "  tst.l %d4\n"
    "  jmp 0x4003a602\n"
    "1:\n"
    "  lea 16(%sp),%sp\n"
    "  moveq #1,%d3\n"
    "  jmp 0x4003ac56\n");

/* the MIDI task: 0 done (or dropped for another kit), 1 refused */
static int32_t pmo_cmd(const uint8_t *b, int32_t n) {
  int32_t i, k, cnt, sz;
  uint32_t h, op = b[0];
  struct pmo_rec r;
  for (i = 0; i < n; ++i)
    if (b[i] > 0x7f) return 1;     /* (USB-MIDI does not enforce 7-bit SysEx data) */
  if (op == 7) {
    if (n != 1) return 1;
    pmo.stat_req++;
    G_PMO = 1;                     /* the answer says whether the hook ran: it runs a block for it */
    return 0;
  }
  if (op == 6) {
    if (n != 5 || b[4] > 0x3f) return 1;
  } else if (op == 9) {            /* P3: <kit> <n> {<t> <w> <flags> <a hi lo> <b hi lo>}: continuous words (the host's) */
    cnt = b[2];
    if (cnt < 1 || cnt > 20 || n != 3 + 7 * cnt) return 1;
    for (i = 0; i < cnt; ++i) {
      const uint8_t *q = b + 3 + 7 * i;
      if (q[1] > 0x3f || q[2] > 3 || !pmo_word_ok(q[0], q[1], 5)) return 1;
    }
  } else if (op == 10) {           /* P3: <kit> <f hi7> <lo7> <ramp> */
    if (n != 5) return 1;
  } else if (op == 4 || op == 5) {
    sz = op == 4 ? 4 : 5;
    if (n < 4) return 1;
    cnt = b[3];
    if (cnt < 1 || cnt > (op == 4 ? 28 : 22) || n != 4 + sz * cnt) return 1;
    for (i = 0; i < cnt; ++i) {
      const uint8_t *q = b + 4 + sz * i;
      if (!pmo_word_ok(q[0], q[1] & 0x3fu, op) || (op == 4 && (q[1] & 0x40))) return 1;
    }
  } else return 1;                 /* review L2: an op pm does not know is refused here, never stored as a 05 */
  if (b[1] != (ACTIVE_KIT & 127u)) { pmo.kit_drop++; return 0; }   /* a message for the kit before: not a refusal */
  pmo.last_blk = SQ_BLK;
  r.op = (uint8_t)op; r.ramp = b[2]; r.pad = b[1];   /* pad: the kit (the drain drops it after a kit change) */
  cnt = op == 6 || op == 10 ? 1 : op == 9 ? b[2] : b[3];
  for (k = 0; k < cnt; ++k) {
    if (op == 6) { r.t = 0; r.w = 0; r.v = (uint16_t)(b[3] | b[4] << 7); r.mix = 0; }
    else if (op == 9) {
      const uint8_t *q = b + 3 + 7 * k;
      r.t = q[0]; r.w = q[1]; r.v = (uint16_t)(q[2] << 14 | q[3] << 7 | q[4]); r.ramp = q[5]; r.mix = q[6];
    } else if (op == 10) { r.t = 0; r.w = 0; r.v = (uint16_t)(b[2] << 7 | b[3]); r.ramp = b[4]; r.mix = 0; }
    else {
      const uint8_t *q = b + 4 + (op == 4 ? 4 : 5) * k;
      r.t = q[0]; r.w = q[1]; r.v = (uint16_t)(q[2] << 7 | q[3]); r.mix = op == 5 ? q[4] : 0;
    }
    h = pmo.rh;
    if (h - pmo.rt >= PMO_RING) { pmo.ring_drop++; continue; }
    pmo.ring[h % PMO_RING] = r;
    __asm__ volatile("" ::: "memory");   /* the record before the index that publishes it */
    PMF_WR();
    pmo.rh = h + 1;
  }
  G_PMO = 1;                       /* after the records: the next audio block drains them */
  return 0;
}

/* the audio interrupt from here on */
/* a ramp's step without a divide (divs.l is some 35 cycles on the V4e; a fade of 128 entries did 384): (d >> 9) x
   32768 / ramp >> 6, |d| < 2^25, so the product stays under 2^31; the last step snaps to the target anyway */
static const uint16_t pmo_rcp[128] = {
#define R4(i) 32768u / ((i) ? (i) : 1), 32768u / ((i) + 1), 32768u / ((i) + 2), 32768u / ((i) + 3)
  R4(0), R4(4), R4(8), R4(12), R4(16), R4(20), R4(24), R4(28), R4(32), R4(36), R4(40), R4(44), R4(48), R4(52), R4(56),
  R4(60), R4(64), R4(68), R4(72), R4(76), R4(80), R4(84), R4(88), R4(92), R4(96), R4(100), R4(104), R4(108), R4(112),
  R4(116), R4(120), R4(124)
#undef R4
};
static inline __attribute__((always_inline)) int32_t pmo_step(int32_t d, uint32_t ramp) {   /* (inlined: P3 made -Os call it) */
  return ((d >> 9) * (int32_t)pmo_rcp[ramp & 127u]) >> 6; }
static void pmo_set(int32_t *cur, int32_t *st, int32_t tg, uint8_t *n, uint32_t ramp) {
  if (!ramp) { *cur = tg; *n = 0; return; }
  *st = pmo_step(tg - *cur, ramp);
  *n = (uint8_t)ramp;
}
static void pmo_off(struct pmo_ent *e, int32_t tg, uint32_t ramp) {
  e->off_tg = tg;
  pmo_set(&e->off, &e->off_st, tg, &e->n_off, ramp);
}
static void pmo_mix(struct pmo_ent *e, int32_t tg, uint32_t ramp) {   /* the mix (the override's value ramps too) */
  e->mix_tg = tg;
  if (!ramp) { e->ovr = e->ovr_tg; e->mix = tg; e->n_ovr = 0; return; }
  e->ovr_st = pmo_step(e->ovr_tg - e->ovr, ramp);
  e->mix_st = pmo_step(tg - e->mix, ramp);
  e->n_ovr = (uint8_t)ramp;
}
static void pmo_free_all(void) {
  uint32_t i;
  uint32_t *p = (uint32_t *)pmo.idx;
  for (i = 0; i < sizeof pmo.idx / 4; ++i) p[i] = 0;
  for (i = 0; i < PMO_SLOTS; ++i) pmo.ent[i].tp1 = 0;
  for (i = 0; i < 13; ++i) pmo.velw[i] = 0;
  pmo.used = 0; pmo.top = 0; pmo.nfree = 0; pmo.vmmask = 0;
  pmo.mused = 0;                   /* (a slot's part is reset when the slot is taken again: pmo_get) */
  pmo.clears++;
}
/* P3: a morph part ends (removed, faded, or the entry cleared): its last value stays as a plain override, whose mix the
   caller ramps to its target (as a 05 release) */
static void pmo_mph_end(struct pmo_ent *e, int32_t tg, uint32_t ramp) {
  struct pmo_mph *m = &pmo.mph[e - pmo.ent];
  if (m->fl) { m->fl = 0; pmo.mused--; }
  pmo_mix(e, tg, ramp);
}
static void pmo_fade(uint32_t mask, uint32_t ramp) {   /* the tracks in mask: offset and mix to 0 */
  uint32_t i;
  for (i = 0; i < pmo.top; ++i) {
    struct pmo_ent *e = &pmo.ent[i];
    if (e->tp1 && (mask >> (e->tp1 - 1) & 1)) {
      pmo_off(e, 0, ramp);
      if (pmo.mused) pmo_mph_end(e, 0, ramp); else pmo_mix(e, 0, ramp);   /* (no part: the fade as before P3) */
    }
  }
}
static struct pmo_ent *pmo_get(uint32_t t, uint32_t w) {
  uint32_t i, s = pmo.idx[t][w];
  struct pmo_ent *e;
  if (s) return &pmo.ent[s - 1];
  while (pmo.nfree && pmo.fstk[pmo.nfree - 1] >= pmo.top) pmo.nfree--;   /* (the top shrank past them) */
  if (pmo.nfree) i = pmo.fstk[--pmo.nfree];   /* a hole below the top (O(1)), else the next slot */
  else if (pmo.top < PMO_SLOTS) i = pmo.top;
  else return 0;
  e = &pmo.ent[i];
  e->tp1 = (uint8_t)(t + 1); e->w = (uint8_t)w; e->n_off = e->n_ovr = 0; e->g = 26u + 42u * t + w;
  e->off = e->off_tg = e->ovr = e->ovr_tg = e->mix = e->mix_tg = 0;
  pmo.mph[i].fl = 0;
  pmo.idx[t][w] = (uint8_t)(i + 1);
  pmo.used++;
  if (i + 1 > pmo.top) pmo.top = i + 1;
  return e;
}
static void pmo_take(const struct pmo_rec *r) {
  uint32_t t = r->t, w = r->w & 0x3fu;
  struct pmo_ent *e;
  pmo.recs++;
  if (r->op == 4) {
    int32_t v = (int32_t)((uint32_t)r->v << 18) >> 18;   /* 14-bit two's complement, 1/64 step */
    if (!v && !pmo.idx[t][w]) return;
    if (!(e = pmo_get(t, w))) { pmo.full++; pmo.full_op = 4; return; }
    pmo_off(e, v << 10, r->ramp);                           /* 8.8 x 4, << 8 */
  } else if (r->op == 10) {        /* P3 FADER: f 0..16383 -> 0..1 << 23 (16383 exactly 1.0; one divide a record) */
    uint32_t f = r->v & 0x3fffu, x = f << 9;
    pmo.fad_tg = (int32_t)(x + (x + 8191u) / 16383u);
    if (!r->ramp) { pmo.fad = pmo.fad_tg; pmo.fad_n = 0; }
    else { pmo.fad_st = pmo_step(pmo.fad_tg - pmo.fad, r->ramp); pmo.fad_n = r->ramp; }
  } else if (r->op == 9) {         /* P3 MORPH-SET: the part of (t, w); flags 0 removes it (its value ramps out) */
    uint32_t fl = (uint32_t)r->v >> 14, s = pmo.idx[t][w];
    struct pmo_mph *m;
    if (!fl) {
      if (s && pmo.mph[s - 1].fl) pmo_mph_end(&pmo.ent[s - 1], 0, PMO_MREL);
      return;
    }
    if (!(e = pmo_get(t, w))) { pmo.full++; pmo.full_op = 9; return; }
    m = &pmo.mph[e - pmo.ent];
    if (!m->fl) { pmo.mused++; m->fl = PMO_MREL << 8; }   /* review M3: a new part's mix ramps in (pmo_pre; fl >> 8) */
    m->a = r->v & 0x3fff; m->b = r->ramp << 7 | r->mix; m->fl = (m->fl & ~3u) | fl;
  } else {
    int32_t mix = r->mix >= 127 ? 1 << 23 : r->mix * 66052;
    if (!mix && !pmo.idx[t][w]) return;
    if (!(e = pmo_get(t, w))) { pmo.full++; pmo.full_op = 5; return; }
    e->ovr_tg = (int32_t)r->v << 9;                         /* 1/128 step: 8.8 x 2, << 8 */
    if (!e->mix && !e->n_ovr) e->ovr = e->ovr_tg;           /* a new override: its value at once, the mix ramps */
    pmo_mix(e, mix, (r->w & 0x40) ? 0 : r->ramp);
  }
}
static inline __attribute__((always_inline)) void pmo_word(struct pmo_ent *e) {   /* one sound word's entry */
  uint32_t g = e->g;
  int32_t v = PMO_EFF[g];
  if (e->mix) {
    if (PMO_SCN_ON && (pmo.smask[g >> 5] >> (g & 31) & 1)) { pmo.scn_skips++; pmo.scn_blk = SQ_BLK; }
    else v += ((e->mix >> 8) * ((e->ovr >> 8) - (int32_t)(PMO_STATE[g] >> 16))) >> 15;
  }
  v += e->off >> 8;
  PMO_EFF[g] = (uint16_t)(v < 0 ? 0 : v > 0x7fff ? 0x7fff : v);
}
/* the route amounts' changes (VM / AT entries): S-pre reads each track's 8 routes once and builds both halves, the
   routes into words 1..8 (route4 now, before the LFO reads them) and into 9..41 (route4 in S-post) */
static void pmo_routes_pre(void) {
  uint32_t t, k, j, m = pmo.vmmask, base = 26u;
  for (t = 0; m; ++t, m >>= 1, base += 42u) {
    const volatile uint32_t *rt = PMO_ROUTES(t);
    uint32_t any = 0;
    if (!(m & 1)) continue;
    for (k = 0; k < 2; ++k) {
      uint32_t *pre = pmo.rtab[t][0][k], *post = pmo.rtab[t][1][k];
      for (j = 0; j < 4; ++j) {
        uint32_t g = rt[4 * k + j] & 0xffffu, wd = g - base;
        uint32_t d = (uint32_t)(uint16_t)pmo.dam[t][4 * k + j];
        if (!d || wd < 1 || wd > 41) { pre[j] = post[j] = g; continue; }
        if (wd <= 8) { pre[j] = d << 16 | g; post[j] = g; any |= 1u << k; }
        else { post[j] = d << 16 | g; pre[j] = g; any |= 4u << k; }
      }
    }
    pmo.rany[t] = (uint8_t)any;
    if (any & 1) PMO_ROUTE4(pmo.src[t], pmo.rtab[t][0][0]);
    if (any & 2) PMO_ROUTE4(pmo.src2[t], pmo.rtab[t][0][1]);
  }
}
static void pmo_routes_post(void) {
  uint32_t t, m = pmo.vmmask;
  for (t = 0; m; ++t, m >>= 1) {
    if (!(m & 1)) continue;
    if (pmo.rany[t] & 4) PMO_ROUTE4(pmo.src[t], pmo.rtab[t][1][0]);
    if (pmo.rany[t] & 8) PMO_ROUTE4(pmo.src2[t], pmo.rtab[t][1][1]);
  }
}
static void pmo_time(uint32_t t0) {
  uint32_t dt = TIMER - t0;
  pmo.t0 += dt;
}
/* the fast path's cold side ("pm fast path"). pmf_fall: the packed entries' ramps back into pmo.ent, the fast path off:
   the full path takes this block exactly where the fast blocks left it */
static int32_t pmf_fall(void) {
  struct pmf_ent *p;
  for (p = pmf.e; p->g2; ++p) {
    struct pmo_ent *e = &pmo.ent[p->slot];
    e->off = p->off; e->off_st = p->st; e->off_tg = p->tg; e->n_off = p->n;
  }
  pmf.n = 0;
  pmf.falls++;
  return 0;
}
/* the 250 ms timeout's deadline for the next blocks' checks (the stub: SQ_BLK past it -> pmf_chk): 0 when it falls
   this block (the full path's block), else 1 */
static inline __attribute__((always_inline)) int32_t pmf_next(void) {
  uint32_t lb = pmo.last_blk, s = SQ_BLK, d = s + 0x7fffffffu;
  if (lb != pmo.to_last) {         /* (the timeout fell for this last_blk already: none before a newer one) */
    if (s - lb > PMO_TIMEOUT) return 0;
    d = lb + PMO_TIMEOUT;
  }
  pmf.dl = d;
  return 1;
}
/* an entry whose step this block lands on 0 (no ramp and off 0, or one step left to a target 0): pmo_pre frees it */
static inline __attribute__((always_inline)) int32_t pmf_ends(const struct pmf_ent *p) { return p->n <= 1 && !(p->n ? p->tg : p->off); }
static void pmf_cp(struct pmf_ent *d, const struct pmf_ent *s) {   /* (word by word: a struct copy is a memcpy call) */
  uint32_t *x = (uint32_t *)d;
  const uint32_t *y = (const uint32_t *)s;
  x[0] = y[0]; x[1] = y[1]; x[2] = y[2]; x[3] = y[3];
}
/* pmf_chk's rare cases, out of its line. pmf_new: a 04 of v (not 0) on no entry, w 9..41: the entry as pmo_take makes
   it (pmo_get, pmo_off), packed in slot order; 0 when it does not fit (the full path's) */
static __attribute__((noinline)) int32_t pmf_new(const struct pmo_rec *r, uint32_t g2, int32_t v) {
  struct pmo_ent *e;
  struct pmf_ent *p, *q;
  uint32_t m;
  if (pmf.n >= PMF_N || !(e = pmo_get(r->t, r->w & 0x3fu))) return 0;
  pmo_off(e, v << 10, r->ramp);
  m = (uint32_t)(e - pmo.ent);
  for (p = pmf.e; p->g2 && p->slot < m; ++p) ;
  for (q = pmf.e + pmf.n; q >= p; --q) pmf_cp(q + 1, q);
  p->g2 = (uint16_t)g2; p->slot = (uint8_t)m; p->n = e->n_off;
  p->off = e->off; p->st = e->off_st; p->tg = e->off_tg;
  pmf.n++;
  return 1;
}
/* pmf_free: the entries this block's step ends, freed as pmo_pre's loop frees them (in slot order, then the top);
   0 when that is all of them (the full path's block: the gate closes there) */
static __attribute__((noinline)) int32_t pmf_free(void) {
  struct pmf_ent *p, *q;
  uint32_t m = 0;
  for (p = pmf.e; p->g2; ++p) m += (uint32_t)pmf_ends(p);
  if (m == pmf.n) return pmf_fall();
  for (p = q = pmf.e; p->g2; ++p) {
    if (pmf_ends(p)) {
      struct pmo_ent *e = &pmo.ent[p->slot];
      e->off = 0; e->n_off = 0;
      pmo.idx[e->tp1 - 1][e->w] = 0;
      e->tp1 = 0;
      pmo.used--;
      pmo.fstk[pmo.nfree++] = p->slot;
    } else pmf_cp(q++, p);
  }
  q->g2 = 0;
  pmf.n = (uint8_t)(q - pmf.e);
  while (pmo.top && !pmo.ent[pmo.top - 1].tp1) pmo.top--;
  pmf.kit = pmf.k;
  return 1;
}
/* the stub's checks failed: 1 the fast path takes the block after all, 0 the full path does (pmf_fall). What pmo_pre
   would see first: the kit, a reload, a hello, a port drop or a 07 (pmo's counters against what sum holds of them) ->
   the full path. Then the ring (its head, then the barrier that pairs with pmo_cmd's) in order, at most PMO_DRAIN, as
   pmo_take: a 04 on a packed entry (its ramp set as pmo_off), a 04 of 0 on no entry (nothing), a 04 on a new entry
   (pmf_new), another kit's (kit_drop); anything else hands the block over at that record (rt there: the full path
   drains on from it). Then the timeout (the full path's) and the entries this block's step ends (pmf_free). */
int32_t pmf_chk(void);
int32_t pmf_chk(void) {
  uint32_t h, rt = pmo.rt, ctr;
  struct pmf_ent *p;
  ctr = pmo.stat_req + pmo.hello_n + pmo.lost_n + pmo.reload_n;
  if ((ACTIVE_KIT & 127u) != pmf.k || ctr != pmf.sum - rt) return pmf_fall();
  h = pmo.rh;
  __asm__ volatile("" ::: "memory");
  if (h - rt > PMO_DRAIN) return pmf_fall();
  for (; rt != h; pmo.rt = ++rt) {
    const struct pmo_rec *r = &pmo.ring[rt % PMO_RING];
    uint32_t w = r->w & 0x3fu, g2;
    int32_t v;
    if (r->pad != pmf.k) { pmo.kit_drop++; continue; }   /* (as pmo_pre's; hardly reached: pmo_cmd drops another
                                                            kit's message at the push, and a kit change falls above) */
    if (r->op != 4 || w - 9u > 32u) return pmf_fall();
    v = (int32_t)((uint32_t)r->v << 18) >> 18;
    g2 = 2u * (26u + 42u * r->t + w);
    for (p = pmf.e; p->g2 && p->g2 != g2; ++p) ;   /* (every live entry is packed: none here, pmo.idx 0) */
    if (!p->g2) {
      if (v && !pmf_new(r, g2, v)) return pmf_fall();
      pmo.recs++;
      continue;
    }
    pmo.recs++;
    pmf.takes++;
    p->tg = v << 10;
    if (!r->ramp) { p->off = p->tg; p->n = 0; }
    else { p->st = pmo_step(p->tg - p->off, r->ramp); p->n = r->ramp; }
  }
  pmf.sum = rt + ctr;
  if (!pmf_next()) return pmf_fall();
  for (p = pmf.e; p->g2; ++p)
    if (pmf_ends(p)) return pmf_free();
  pmf.kit = pmf.k;
  return 1;
}
/* pmo_post's end, entries live: armed when each is a plain offset on 9..41 (no mix, no override ramp, no morph part, no
   fader ramp) and they fit. sum from what this block took (a task's write since then differs from it: the next block's
   check sees it); the kit byte 0xff when an entry ends next block (its pmf_chk frees it) */
static void pmf_arm(void) {
  uint32_t i, end = 0;
  struct pmf_ent *p = pmf.e;
  pmf.n = 0;
  if (pmf.force || pmo.used > PMF_N || pmo.mused || pmo.fad_n) return;
  for (i = 0; i < pmo.top; ++i) {
    const struct pmo_ent *e = &pmo.ent[i];
    if (!e->tp1) continue;
    if (e->w < 9 || e->w > 41 || e->mix || e->n_ovr) return;
    p->g2 = (uint16_t)(2u * e->g); p->slot = (uint8_t)i; p->n = e->n_off;
    p->off = e->off; p->st = e->off_st; p->tg = e->off_tg;
    end |= (uint32_t)pmf_ends(p);
    ++p;
  }
  p->g2 = 0;
  pmf.k = (uint8_t)pmo.kit;
  pmf.sum = pmo.rt + pmo.stat_ran + pmo.hello_s + pmo.lost_s + pmo.reload_s;
  pmf.kit = !pmf_next() || end ? 0xff : pmf.k;   /* (0xff: the next block's check fails, its pmf_chk looks) */
  pmf.n = (uint8_t)(p - pmf.e);
  pmf.arms++;
}
void pmo_pre(void) {
  uint32_t t0 = TIMER, i, n, kit = ACTIVE_KIT & 127u, h, fmask, framp, faded;
  int32_t f7;
  uint32_t mu;
  pmo.t0 = 0;
  pmo.runs++;
  pmo.ran = SQ_BLK;
  pmo.stat_ran = pmo.stat_req;
  if (kit != pmo.kit || pmo.reload_n != pmo.reload_s) {   /* another kit, or the kit reloaded: all at once */
    pmo.kit = kit; pmo.reload_s = pmo.reload_n;
    if (pmo.used) pmo_free_all();
  }
  h = pmo.rh;
  __asm__ volatile("" ::: "memory");
  fmask = 0; framp = 0; faded = 0;
  if (pmo.hello_n != pmo.hello_s || pmo.lost_n != pmo.lost_s) {   /* a new link or none: fade out, and the old link's */
    pmo.hello_s = pmo.hello_n; pmo.lost_s = pmo.lost_n;              /* records still in the ring go (no drain: one */
    pmo.link_drop += h - pmo.rt;                                     /* fade a block at most) */
    pmo.rt = h;
    pmo_fade(0x1fffu, PMO_FADE);
    faded = 1;
  }
  for (n = 0; pmo.rt != h && n < PMO_DRAIN; ++n, pmo.rt++) {
    const struct pmo_rec *r = &pmo.ring[pmo.rt % PMO_RING];
    if (r->pad != pmo.kit) { pmo.kit_drop++; continue; }   /* pushed for the kit before a change */
    if (r->op == 6) { fmask |= r->v; framp = r->ramp; pmo.recs++; continue; }   /* CLEARs in a row: one fade */
    if (fmask) break;              /* a record after CLEARs: the next block (one CLEAR pass a block at most) */
    pmo_take(r);
  }
  if (fmask) { pmo_fade(fmask, framp); faded = 1; }
  if (pmo.fad_n) { if (--pmo.fad_n) pmo.fad += pmo.fad_st; else pmo.fad = pmo.fad_tg; }   /* P3: the fader's ramp */
  if (!pmo.used) { pmo_time(t0); return; }
  if (!faded && pmo.last_blk != pmo.to_last && SQ_BLK - pmo.last_blk > PMO_TIMEOUT) {   /* the host silent 250 ms
                                    (else of the other fades: a later block takes it) */
    pmo.to_last = pmo.last_blk;
    pmo.timeouts++;
    pmo_fade(0x1fffu, PMO_FADE);
  }
  if (PMO_SCN_ON) {                 /* O3: a Rytm scene lock beats an override on its word (an override may be new) */
    for (i = 0; i < 18; ++i) pmo.smask[i] = 0;
    for (i = 0; i < 48; ++i) { uint32_t g = PMO_SCN_G[i]; if (g < 572) pmo.smask[g >> 5] |= 1u << (g & 31); }
  }
  pmo.vmmask = 0;
  f7 = pmo.fad >> 7;                /* P3: the fader 0..65536 for the parts below */
  mu = pmo.mused;
  for (i = 0; mu && i < pmo.top; ++i) {   /* P3: a morph part is its entry's override this block (8.8 << 8, mix 1 << 23;
                                             its own pass: the loop below stays as before P3) */
    struct pmo_ent *e = &pmo.ent[i];
    struct pmo_mph *m = &pmo.mph[i];
    uint32_t fl = m->fl & 3u, n = m->fl >> 8;
    int32_t o, x;
    if (!fl || !e->tp1) continue;
    if (fl == 3) { o = 2 * m->a + (((m->b - m->a) * f7 + (1 << 14)) >> 15); x = 1 << 23; }   /* a + (b - a) f */
    else if (fl == 1) { o = 2 * m->a; x = (1 << 23) - pmo.fad; }                              /* A: mix 1 - f */
    else { o = 2 * m->b; x = pmo.fad; }                                                       /* B: mix f */
    if (n) {                        /* review M3: a new part's mix 1 / n of the way a block (n blocks left; Q15) */
      if (n > 1) x = e->mix + pmo_step(x - e->mix, n);
      m->fl -= 1u << 8;
    }
    e->ovr = e->ovr_tg = o << 8; e->mix = e->mix_tg = x; e->n_ovr = 0;
  }
  for (i = 0; i < pmo.top; ++i) {   /* the ramps (a finished entry at 0 is freed), the route amounts, words 1..8 */
    struct pmo_ent *e = &pmo.ent[i];
    if (!e->tp1) continue;
    if (e->n_off) { if (--e->n_off) e->off += e->off_st; else e->off = e->off_tg; }
    if (e->n_ovr) {
      if (--e->n_ovr) { e->ovr += e->ovr_st; e->mix += e->mix_st; } else { e->ovr = e->ovr_tg; e->mix = e->mix_tg; }
    }
    if (!e->off && !e->n_off && !e->mix && !e->n_ovr && !(mu && pmo.mph[i].fl)) {
      pmo.idx[e->tp1 - 1][e->w] = 0;
      e->tp1 = 0;
      pmo.used--;
      pmo.fstk[pmo.nfree++] = (uint8_t)i;
      continue;
    }
    if (e->w <= 8) pmo_word(e);     /* (S-pre writes only 1..8: stage E's sources below are unchanged) */
    else if (e->w >= 48 && e->w <= 55) {
      int32_t d = e->off >> 8;
      uint32_t t = e->tp1 - 1u;
      if (!(pmo.vmmask >> t & 1)) { pmo.vmmask |= 1u << t; for (h = 0; h < 8; ++h) pmo.dam[t][h] = 0; }
      pmo.dam[t][e->w - 48] = (int16_t)(d < -32768 ? -32768 : d > 32767 ? 32767 : d);
    }
  }
  while (pmo.top && !pmo.ent[pmo.top - 1].tp1) pmo.top--;
  for (i = 0; pmo.vmmask >> i; ++i) {   /* the sources as stage E took them (the accent word 39 read here, after
                                          stages F / G: CONTROL IN or PERF on ACC shifts it a little from stage E's) */
    int32_t s;
    if (!(pmo.vmmask >> i & 1)) continue;
    s = (int32_t)PMO_TVEL[i] + ((PMO_ACC[i] & 8) ? (int16_t)PMO_EFF[26 + 42 * i + 39] : 0);
    pmo.src[i] = s < -32768 ? -32768 : s > 32767 ? 32767 : s;
    pmo.src2[i] = PMO_AT[i];
  }
  if (pmo.vmmask) pmo_routes_pre();
  pmo_time(t0);
}
void pmo_post(void) {
  uint32_t t0 = TIMER, i, vw[12];
  if (pmo.used) {
    for (i = 0; i < 12; ++i) vw[i] = 0;
    for (i = 0; i < pmo.top; ++i) {
      struct pmo_ent *e = &pmo.ent[i];
      if (!e->tp1) continue;
      if (e->w <= 41) { if (e->w >= 9) pmo_word(e); }
      else if (e->w == 56) {
        int32_t o = e->off >> 8;
        o = o < -32768 ? -32768 : o > 32767 ? 32767 : o;
        vw[e->tp1 - 1] = ((uint32_t)o & 0xffffu) | (uint32_t)((e->ovr >> 16) & 0x7f) << 16 | (uint32_t)(e->mix >> 16) << 24;
      }
    }
    if (pmo.vmmask) pmo_routes_post();
    for (i = 0; i < 12; ++i) pmo.velw[i] = vw[i];
    pmo.vel_on = 1;
    pmf_arm();                      /* (velw all 0 now if no VEL entry lives: the fast blocks leave them so) */
  } else if (pmo.vel_on) {          /* the last entry gone: no track keeps a VEL word */
    for (i = 0; i < 12; ++i) pmo.velw[i] = 0;
    pmo.vel_on = 0;
  }
  pmo_time(t0);
  if (pmo.t0 > pmo.t_max) pmo.t_max = pmo.t0;
  pmo.t_sum += pmo.t0; pmo.t_n++;
  if (!pmo.used && !pmo.fad_n) {   /* nothing lives (no entry, so no VEL word; the fader at rest): the gate closes */
    G_PMO = 0;
    __asm__ volatile("" ::: "memory");   /* the byte first, then what a task may have written meanwhile */
    if (pmo.rt != pmo.rh || pmo.hello_n != pmo.hello_s || pmo.lost_n != pmo.lost_s || pmo.reload_n != pmo.reload_s)
      G_PMO = 1;
  }
}
/* trig_fire (the sequencer clock's interrupt): the trig's velocity 0..127 with the track's VEL entry, 1..127 (a
   VEL word set turns a velocity 0 trig into 1 at least: the contract's range) */
int32_t pmo_vel(uint32_t t, int32_t vel) {
  uint32_t w;
  int32_t v, m;
  if (t > 11 || !(w = pmo.velw[t])) return vel;
  m = (int32_t)(w >> 24);
  v = vel + ((m * ((int32_t)(w >> 16 & 0x7f) - vel) + 64) >> 7) + (((int32_t)(int16_t)w + 128) >> 8);
  pmo.vel_n++;
  return v < 1 ? 1 : v > 127 ? 127 : v;
}
/* the UI task, after the hello: 07's answer, the "full" notice (at most once a second) */
static void lf2_status(uint8_t *p) __attribute__((noinline));   /* lf2 (at the end): its 4 bytes of 07's answer */
static void pmo_tick(void) {
  uint8_t m[20];
  uint32_t q = pmo.stat_req, x;
  if (!qp.hello) return;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01;
  if (q != pmo.stat_t && pmo.stat_ran != q && pmo.stat_def != q) pmo.stat_def = q;   /* the request's audio block has
                                      not come yet (the gate: the hook runs for it): the answer at the next tick */
  else if (q != pmo.stat_t) {
    m[6] = 0x11;
    m[7] = (uint8_t)(pmo.used > 127 ? 127 : pmo.used);
    x = pmo.ring_drop > 16383 ? 16383 : pmo.ring_drop;
    m[8] = (uint8_t)(x >> 7); m[9] = (uint8_t)(x & 0x7f);
    x = pmo.kit_drop > 16383 ? 16383 : pmo.kit_drop;
    m[10] = (uint8_t)(x >> 7); m[11] = (uint8_t)(x & 0x7f);
    m[12] = (uint8_t)(pmo.timeouts > 127 ? 127 : pmo.timeouts);
    m[13] = (uint8_t)((pmo.scn_skips && SQ_BLK - pmo.scn_blk < 1500u ? 1 : 0) |
                      (SQ_BLK - pmo.ran < 2u || pmo.stat_ran == q ? 2 : 0) |
                      (hook_gate[6] ? 4 : 0));   /* bit 2: 0025's sweep found a change nobody marked (sfx_missed) */
    m[14] = (uint8_t)(pmo.mused > 127 ? 127 : pmo.mused);   /* P3: the morph parts in use */
    lf2_status(m + 15);
    m[19] = 0xf7;
    if (!send(m, 20)) return;
    pmo.stat_t = q;
  }
  x = pmo.full;
  if (x != pmo.full_sent && st.ticks - pmo.full_tick >= 20) {
    m[6] = 0x10; m[7] = (uint8_t)pmo.full_op; m[8] = 2; m[9] = 0xf7;
    if (!send(m, 10)) return;
    pmo.full_sent = x; pmo.full_tick = st.ticks;
  }
}
__asm__(
    "  .text\n"
    "  .globl pmo_vel_det\n"
    "  .align 2\n"
    /* (pmo_lfo_det, the audio interrupt's `jsr lfo_block` detour: with the gated stubs, after rin_slow) */
    "  .align 2\n"
    /* trig_fire where the velocity is final (0x4009afa0, 6 B: `movel %sp@(60),%d0; addal %a2,%a3`): d0 =
       pmo_vel(track 92(sp), velocity 60(sp)) after the two displaced instructions; the step's own velocity 72(sp)
       (-1: none) rewritten as 0003 did; back at 0x4009afa6. d1 / a0 / a1 are written there before they are read. */
    "pmo_vel_det:\n"
    "  move.l 60(%sp),%d0\n"
    "  adda.l %a2,%a3\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 96(%sp),-(%sp)\n"
    "  jsr pmo_vel\n"
    "  addq.l #8,%sp\n"
    "  moveq #-1,%d1\n"
    "  cmp.l 72(%sp),%d1\n"
    "  beq.s 1f\n"
    "  move.l %d0,%d1\n"
    "  lsl.l #8,%d1\n"
    "  move.l %d1,72(%sp)\n"
    "1:\n"
    "  jmp 0x4009afa6\n");

/* icl's state (the half lock, below; the meter labels its windows with it) */
#define ICL_NW 14
extern const uint32_t icl_info[3];
static struct {
  volatile uint32_t req, cmd;          /* the MIDI task: a command seen (req counts them; cmd the latest) */
  uint32_t done, state, applies, offs, seq, t_apply, pend, sent, last;
  uint32_t probes, p_res, p_sram, p_ddr;   /* the SRAM fetch probe: how many, the last one's result and times */
  uint32_t spa;                            /* the cache-push check's last result (0: never run) */
  uint8_t msg[10 + 5 * ICL_NW];
} icl __attribute__((aligned(4)));
/* ---- lm: the built-in load meter (design.md "lm: the built-in load meter") -----------------------------------------
 * Off (the state at boot, and whenever no host asks): nothing of it runs in the audio interrupt or at a context
 * switch; the UI tick compares two counters. On (the host's 5A 01 60 2, a 3 s lease each): the UI task points three
 * exception vectors (RAM, the table at 0x40000000) at the wrappers below, and back when the lease ends:
 *   - vector 191, the audio interrupt (stock's handler LM_AUDIO_ISR): lm_avec notes the time and builds a second
 *     exception frame under stock's, so stock's own rte lands in lm_aexit with interrupts masked; that takes
 *     the block's time (its sum, the window's longest), the gap since the block before (its longest), the part that
 *     hit the idle task, and returns through the real frame. 32 instructions a block, two data lines.
 *   - vectors 32 (trap #0) and 205, both stock's context switch (LM_SW_ISR, whose first instruction masks every
 *     interrupt: lm_svec's first instruction is the same one, since only a handler's first instruction runs before
 *     interrupts are sampled again): the idle task's time, and a count.
 * Every window (750 audio blocks, 0.5 s) the UI task swaps the audio wrapper's slot (one store: the interrupt writes
 * the other one from its next block, so a slot read here is complete and nothing is lost between two windows) and
 * sends 2D 01 60 <ver 2> <nw 13> {<word: 5 x 7 bits, MSB first>} x 13:
 *   seq, flags, win_t (DTCN0 counts), win_blk, r_n (blocks measured), r_sum, r_max, g_max, idle (the idle task's time
 *   less the audio interrupt's part of it), sw_n, ui_n, ui_gap (the longest gap between two UI ticks), ui_own (0026's
 *   time in the UI entries).
 * flags: bit 0 playing at the window's end, bit 1 the transport changed in the window, bit 2 the panel was used in it
 * (a key, knob or pad message came between two of its UI ticks), bit 3 the first window (shorter), bit 4 the vectors are
 * not stock's (nothing measured: another build's or mod's handler is there), bit 5 no block was measured in a whole
 * window (the vectors written are not the live ones): the meter takes its wrappers out again; after either, a renewal
 * 5 s later starts it again (LM_RETRY). Bit 6: the window is over 10 s long (the UI task stalled); over 32 s its
 * time, block sum, idle and UI gap words are 2^32 - 1 (saturated; the 32-bit counter wraps at 32.5 s). Bit 7: the
 * I-cache half lock (icl) is on at the window's end; bit 8: it was applied or switched off in the window; bit 9: this
 * firmware has the half lock for this OS (icl_info's table: the host may ask 5A 01 64 without being refused); bit 10:
 * the lock on at the window's end holds the second table (icl's state 2). */
#define LM_VEC_AUDIO (*(volatile uint32_t *)0x400002fcu)   /* vector 191 */
#define LM_VEC_TRAP  (*(volatile uint32_t *)0x40000080u)   /* vector 32, trap #0 */
#define LM_VEC_SWI   (*(volatile uint32_t *)0x40000334u)   /* vector 205 */
#define LM_AUDIO_ISR 0x4011fafau     /* stock's audio interrupt (its entry; skips_emu.py ISR) */
#define LM_SW_ISR    0x40000410u     /* stock's context switch */
#define LM_IDLE_TCB  0x419b2324u     /* the idle task's TCB (re/os data idle_tcb) */
#define LM_WIN_BLK   750u            /* audio blocks a window: 0.5 s */
#define LM_LEASE     60u             /* UI ticks: 3 s */
#define LM_RETRY     100u            /* UI ticks: 5 s; a meter that refused (flag 16) or measured no block (32) starts
                                        again on a renewal this long after (a vector put back since) */
#define LM_LONG_BLK  15000u          /* blocks: 10 s; a window this long (the UI task stalled) says so (flag 64) */
#define LM_SAT_BLK   48000u          /* blocks: 32 s; past it the count words (2^32 counts: 32.5 s at 132 MHz) are
                                        sent saturated (2^32 - 1), never wrapped */
#define LM_NW        13
struct lm_slot { uint32_t r_sum, r_max, g_max, r_n; };
/* the wrappers' words (their offsets: the asm below, the asserts): cur the slot the audio wrapper writes; t_prev the
   last block's start; idle_isr the audio interrupt's time taken from the idle task; sw_t the last switch; idle_acc the
   idle task's time; sw_n switches */
struct lm_wr { struct lm_slot *volatile cur; volatile uint32_t t_prev, idle_isr, sw_t, idle_acc, sw_n; uint32_t pad[2];
               struct lm_slot slot[2]; };
struct lm_wr lmw __attribute__((aligned(16)));
_Static_assert(__builtin_offsetof(struct lm_wr, t_prev) == 4 && __builtin_offsetof(struct lm_wr, idle_isr) == 8 &&
               __builtin_offsetof(struct lm_wr, sw_t) == 12 && __builtin_offsetof(struct lm_wr, idle_acc) == 16 &&
               __builtin_offsetof(struct lm_wr, sw_n) == 20 && __builtin_offsetof(struct lm_wr, slot) == 32 &&
               __builtin_offsetof(struct lm_slot, r_max) == 4 && __builtin_offsetof(struct lm_slot, g_max) == 8 &&
               __builtin_offsetof(struct lm_slot, r_n) == 12, "lm_avec / lm_aexit / lm_svec's offsets");
static struct {
  volatile uint32_t req, off;          /* the MIDI task: 5A 01 60 2 / 0 seen */
  uint32_t req_s, off_s, on, in, until, seq, pend, first, bad;   /* the UI task: on (reporting), in (the wrappers in) */
  uint32_t b_t, b_blk, b_ii, b_ia, b_sw, b_us, play;   /* the window's start */
  uint32_t ui_n, ui_t, ui_gap, edit, tr_chg;
  uint32_t starts, sent;
  uint32_t t_blk;                      /* the block count at the last tick while on */
  uint8_t msg[10 + 5 * LM_NW];
  uint32_t bad_t;                      /* st.ticks when bad was set */
  uint32_t icl_ops;                    /* icl's applies + offs at the window's start (flag 256) */
} lm __attribute__((aligned(4)));
_Static_assert(__builtin_offsetof(__typeof__(lm), on) == 16 && __builtin_offsetof(__typeof__(lm), seq) == 28 &&
               __builtin_offsetof(__typeof__(lm), bad) == 40 && __builtin_offsetof(__typeof__(lm), starts) == 92 &&
               __builtin_offsetof(__typeof__(lm), msg) == 104,
               "lm_emu.py's lm offsets");
void lm_avec(void);
void lm_svec(void);
__asm__(
    "  .text\n"
    "  .balign 16\n"
    "  .globl lm_avec, lm_aexit, lm_svec\n"
    /* vector 191 while the meter is on. sp: stock's frame. Pushed: the time, then a frame (format 4, the vector's
       number as in the real one, the status register as it is now but with every interrupt masked) whose pc is
       lm_aexit: stock's rte lands there with nothing able to come between it and the second time read (an interrupt
       held back while stock ran masked would otherwise run first and be counted as the block's); they run after
       lm_aexit's own rte, 21 instructions later than without the meter. */
    "lm_avec:\n"
    "  move.l 0xfc07000c,-(%sp)\n"
    "  pea lm_aexit\n"
    "  subq.l #4,%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),%d0\n"
    "  andi.l #0x03fc0000,%d0\n"
    "  move.w %sr,%d0\n"
    "  ori.l #0x40000700,%d0\n"
    "  move.l %d0,4(%sp)\n"
    "  move.l (%sp)+,%d0\n"
    "  jmp 0x4011fafa\n"
    /* stock's rte comes here. sp: the time, the real frame. */
    "lm_aexit:\n"
    "  lea -8(%sp),%sp\n"
    "  movem.l %d0/%a0,(%sp)\n"
    "  move.l 0xfc07000c,%d0\n"
    "  sub.l 8(%sp),%d0\n"
    "  movea.l 0x42f67924,%a0\n"
    "  cmpa.l #0x419b2324,%a0\n"
    "  bne.s 1f\n"
    "  add.l %d0,lmw+8\n"
    "1:\n"
    "  movea.l lmw,%a0\n"
    "  add.l %d0,(%a0)\n"
    "  addq.l #1,12(%a0)\n"
    "  cmp.l 4(%a0),%d0\n"
    "  bls.s 2f\n"
    "  move.l %d0,4(%a0)\n"
    "2:\n"
    "  move.l 8(%sp),%d0\n"
    "  sub.l lmw+4,%d0\n"
    "  cmp.l 8(%a0),%d0\n"
    "  bls.s 3f\n"
    "  move.l %d0,8(%a0)\n"
    "3:\n"
    "  move.l 8(%sp),%d0\n"
    "  move.l %d0,lmw+4\n"
    "  movem.l (%sp),%d0/%a0\n"
    "  lea 12(%sp),%sp\n"
    "  rte\n"
    /* vectors 32 and 205 while the meter is on: stock's first instruction first (see above), the idle task's time
       when it is the one going out (0x42f67924 names the outgoing task here), the switch's time and count, then stock's
       handler with every register as it came. */
    "lm_svec:\n"
    "  move.w #0x2700,%sr\n"
    "  lea -8(%sp),%sp\n"
    "  movem.l %d0-%d1,(%sp)\n"
    "  move.l 0xfc07000c,%d0\n"
    "  move.l 0x42f67924,%d1\n"
    "  cmp.l #0x419b2324,%d1\n"
    "  bne.s 1f\n"
    "  move.l %d0,%d1\n"
    "  sub.l lmw+12,%d1\n"
    "  add.l %d1,lmw+16\n"
    "1:\n"
    "  move.l %d0,lmw+12\n"
    "  addq.l #1,lmw+20\n"
    "  movem.l (%sp),%d0-%d1\n"
    "  lea 8(%sp),%sp\n"
    "  jmp 0x40000410\n");
/* the wrappers out (only where the vector still holds ours) */
static void lm_out(void) {
  if (LM_VEC_AUDIO == (uint32_t)lm_avec) LM_VEC_AUDIO = LM_AUDIO_ISR;
  if (LM_VEC_TRAP == (uint32_t)lm_svec) LM_VEC_TRAP = LM_SW_ISR;
  if (LM_VEC_SWI == (uint32_t)lm_svec) LM_VEC_SWI = LM_SW_ISR;
  lm.in = 0;
}
static void lm_stop(void) { lm_out(); lm.on = 0; lm.pend = 0; }
static void lm_start(uint32_t now) {
  uint32_t i;
  lm.on = 1; lm.pend = 0; lm.seq = 0; lm.first = 1; lm.starts++; lm.icl_ops = icl.applies + icl.offs + icl.probes;
  lm.bad = !(LM_VEC_AUDIO == LM_AUDIO_ISR && LM_VEC_TRAP == LM_SW_ISR && LM_VEC_SWI == LM_SW_ISR);
  lm.bad_t = st.ticks;
  for (i = 0; i < 2; ++i) { lmw.slot[i].r_sum = 0; lmw.slot[i].r_max = 0; lmw.slot[i].g_max = 0; lmw.slot[i].r_n = 0; }
  lmw.cur = &lmw.slot[0];
  lmw.t_prev = now; lmw.sw_t = now;
  lm.b_t = now; lm.b_blk = SQ_BLK; lm.b_ii = lmw.idle_isr; lm.b_ia = lmw.idle_acc; lm.b_sw = lmw.sw_n; lm.b_us = st.ui_sum;
  lm.play = SQ_PLAY != 0; lm.ui_n = 0; lm.ui_gap = 0; lm.edit = 0; lm.tr_chg = 0; lm.t_blk = lm.b_blk;
  if (lm.bad) return;
  __asm__ volatile("" ::: "memory");   /* the wrappers' words before the vectors */
  LM_VEC_SWI = (uint32_t)lm_svec; LM_VEC_TRAP = (uint32_t)lm_svec; LM_VEC_AUDIO = (uint32_t)lm_avec;
  lm.in = 1;
}
static uint8_t *lm_w(uint8_t *p, uint32_t v) {
  p[0] = (uint8_t)(v >> 28 & 0x0f); p[1] = (uint8_t)(v >> 21 & 0x7f); p[2] = (uint8_t)(v >> 14 & 0x7f);
  p[3] = (uint8_t)(v >> 7 & 0x7f); p[4] = (uint8_t)(v & 0x7f);
  return p + 5;
}
#define LM_D(cur, base) (v = (cur), d = v - (base), (base) = v, d)
/* the window that ends now as 2D 01 60 (its length in lm.pend) */
static void lm_close(uint32_t now) {
  struct lm_slot *s = lmw.cur;
  uint8_t *p = lm.msg + 9;
  uint32_t v, d, ii, wt, wb, sat, play = SQ_PLAY != 0, fl;
  if (lm.in) {
    lmw.cur = s == &lmw.slot[0] ? &lmw.slot[1] : &lmw.slot[0];   /* the other slot (zeroed) from the next block on */
    __asm__ volatile("" ::: "memory");
    if (!s->r_n && !lm.first) { lm_out(); lm.bad = 2; lm.bad_t = st.ticks; }
  }
  wt = LM_D(now, lm.b_t); wb = LM_D(SQ_BLK, lm.b_blk);
  sat = wb >= LM_SAT_BLK ? 0xffffffffu : 0u;   /* (a stalled UI task: the 32-bit counts would have wrapped) */
  fl = play | (lm.tr_chg || play != lm.play ? 2u : 0u) | (lm.edit ? 4u : 0u) | (lm.first ? 8u : 0u) |
       (lm.bad == 1 ? 16u : 0u) | (lm.bad == 2 ? 32u : 0u) | (wb > LM_LONG_BLK ? 64u : 0u) |
       (icl.state ? 128u : 0u) | (icl.applies + icl.offs + icl.probes != lm.icl_ops ? 256u : 0u) |
       (icl_info[1] ? 512u : 0u) | (icl.state == 2 ? 1024u : 0u);
  lm.icl_ops = icl.applies + icl.offs + icl.probes;
  p = lm_w(p, lm.seq++); p = lm_w(p, fl);
  p = lm_w(p, wt | sat); p = lm_w(p, wb);
  p = lm_w(p, s->r_n); p = lm_w(p, s->r_sum | sat); p = lm_w(p, s->r_max); p = lm_w(p, s->g_max);
  ii = LM_D(lmw.idle_isr, lm.b_ii);
  d = LM_D(lmw.idle_acc, lm.b_ia);
  p = lm_w(p, (d > ii ? d - ii : 0) | sat);
  p = lm_w(p, LM_D(lmw.sw_n, lm.b_sw));
  p = lm_w(p, lm.ui_n); p = lm_w(p, lm.ui_gap | sat);
  p = lm_w(p, LM_D(st.ui_sum, lm.b_us));
  *p++ = 0xf7;
  lm.msg[0] = 0xf0; lm.msg[1] = 0x7d; lm.msg[2] = 0x52; lm.msg[3] = 0x54; lm.msg[4] = 0x2d; lm.msg[5] = 0x01;
  lm.msg[6] = 0x60; lm.msg[7] = 2; lm.msg[8] = LM_NW;
  lm.pend = (uint32_t)(p - lm.msg);
  s->r_sum = 0; s->r_max = 0; s->g_max = 0; s->r_n = 0;   /* (no longer the interrupt's) */
  lm.play = play; lm.ui_n = 0; lm.ui_gap = 0; lm.edit = 0; lm.tr_chg = 0; lm.first = 0;
}
#undef LM_D
/* the report's sender: send_any's tests, with room for the whole message in the ring */
static int32_t lm_send(const uint8_t *m, int32_t n) {
  if (PORT_STATE != 1 || rui_quiet || TX_SYSEX) return 0;
  if (!MUTEX_TRY(MIDI_MUTEX)) return 0;
  if (TX_SYSEX || TX_LEVEL + n + 64 > 4091 || !usb_free(4)) { MUTEX_GIVE(MIDI_MUTEX); return 0; }
  MIDI_SEND(n, m);
  MUTEX_GIVE(MIDI_MUTEX);
  lm.sent++;
  return 1;
}
/* the UI task, every tick. Off: the two compares. On: the lease, the tick's gap, the window (a report not sent waits
   for the next tick; a newer one replaces it). */
static void lm_tick(void) {
  uint32_t now, v, blk;
  if (lm.off != lm.off_s) { lm.off_s = lm.off; lm_stop(); }
  if (lm.req != lm.req_s) {
    lm.req_s = lm.req; lm.until = st.ticks + LM_LEASE;
    if (!lm.on || (lm.bad && st.ticks - lm.bad_t >= LM_RETRY)) lm_start(TIMER);
  }
  if (!lm.on) return;
  if ((int32_t)(st.ticks - lm.until) >= 0) { lm_stop(); return; }   /* (a dropped port: no renewal reaches it) */
  now = TIMER;
  if (lm.ui_n && now - lm.ui_t > lm.ui_gap) lm.ui_gap = now - lm.ui_t;
  lm.ui_t = now; lm.ui_n++;
  v = rin.linger;                      /* a panel message since the last tick here: its linger (RIN_LINGER at the
                                          message, one less a block) is younger than that tick */
  blk = SQ_BLK;
  if (v && RIN_LINGER - v <= blk - lm.t_blk) lm.edit = 1;
  lm.t_blk = blk;
  if ((uint32_t)(SQ_PLAY != 0) != lm.play) lm.tr_chg = 1;
  if (SQ_BLK - lm.b_blk >= LM_WIN_BLK) lm_close(now);
  if (lm.pend && lm_send(lm.msg, (int32_t)lm.pend)) lm.pend = 0;
}

/* ---- icl: the I-cache half lock (design.md "icl: the I-cache half lock"; a test build's switch) ----------------
 * icl_apply: d1 = on (0 / not 0), a1 = a table's block (icl_cv or icl_cv1); uses d0 d1 a0 a1. With every interrupt
 * masked by SR alone (0x2700: no INTC or module mask register is written, errata SECF180): CACR = 0xA40CE100 (stock's
 * 0xA50CE100 without DCINVA: the half lock off, the instruction and branch caches invalidated, dirty data kept), then
 * for on: INTOUCH every line of the block's table (build/icl_table.inc / icl_table1.inc from re/os/<os>.toml
 * [icache_lock] lines / lines1: 2 lines a set, into the empty ways 0 and 1) and CACR = 0xA408E800 (stock's bits, IHLCK
 * set, nothing invalidated); SR back. The first write always clears IHLCK and invalidates every way, so a second apply
 * loads the ways again, with either table (with IHLCK set nothing enters ways 0 and 1, INTOUCH included): a switch from
 * one table to the other goes through that clean off and never leaves lines of both. Off is the first write alone: an
 * invalidated, unlocked cache. 40 bytes from a 16-aligned start: 3 lines in ordinary cached memory, which the
 * routine's own fetches after the invalidate put into way 0 of their sets (at most 3 table lines then not locked;
 * option (c)). icl_cv / icl_cv1: the off value, table 0 / 1, 0 (its end), the on value (both blocks the same values).
 * Run only by the UI task on the host's request (icl_tick); never at boot, never from the audio interrupt. */
__asm__(
    "  .text\n"
    "  .balign 16\n"
    "  .globl icl_apply, icl_end, icl_cv, icl_cv1, icl_info\n"
    "icl_apply:\n"
    "  move.w %sr,%d0\n"
    "  move.w #0x2700,%sr\n"
    "  movea.l (%a1)+,%a0\n"
    "icl_w1:\n"
    "  movec %a0,%cacr\n"
    "  nop\n"
    "  tst.l %d1\n"
    "  beq.s 2f\n"
    "1:\n"
    "  move.l (%a1)+,%d1\n"
    "  beq.s 3f\n"
    "  movea.l %d1,%a0\n"
    "icl_it:\n"
    "  .word 0xf428\n"             /* intouch (%a0): cpushl with no cache selected, as the manual encodes it */
    "  bra.s 1b\n"
    "3:\n"
    "  movea.l (%a1),%a0\n"
    "icl_w2:\n"
    "  movec %a0,%cacr\n"
    "  nop\n"
    "2:\n"
    "  move.w %d0,%sr\n"
    "  rts\n"
    "icl_end:\n"
    "  .balign 4\n"
    "icl_cv:\n"
    "  .long 0xa40ce100\n"
    "  .include \"icl_table.inc\"\n"
    "  .long 0\n"
    "  .long 0xa408e800\n"
    "icl_cv1:\n"                  /* table 1, the host's choice (5A 01 64 1 1) */
    "  .long 0xa40ce100\n"
    "  .include \"icl_table1.inc\"\n"
    "  .long 0\n"
    "  .long 0xa408e800\n"
    "icl_info:\n"                 /* the tables' OS (its minor version; 0: none), table 0's lines, table 1's lines */
    "  .long icl_os, icl_n, icl_n1\n");

/* ---- the SRAM fetch probe (design.md "icl", the probe): can the CPU fetch code from the internal SRAM? The boot loader
 * sets RAMBAR, which nobody can read back; if it masks code fetches there, a jump into the SRAM faults. On the host's
 * 5A 01 64 2 only (never at boot), from the UI task, with every interrupt masked by SR alone, icl_probe:
 *   1. saves the 64 bytes at ICL_SRAM (0x80002b00: a run no stock path was seen to touch in 51 logged emulator runs) and
 *      the 24 exception vectors a bad fetch can take (access error 2, address error 3, illegal 4, privilege 8, line A 10,
 *      line F 11, format 14, TRAP #0..15 32..47, unsupported instruction 61; the RAM table at 0x40000000 the OS's VBR
 *      points at, as lm's wrappers use; vector 32 may be lm's wrapper then: whatever is there is put back);
 *   2. copies icl_lp (a 64-byte position-independent timing loop) there and reads it back as data: a difference ends
 *      the probe before any jump (result 2; nothing else changed);
 *   3. notes SP and the phase, points those 24 vectors at icl_prec, then runs the loop from DDR and from the SRAM, each
 *      timed with DTCN0 (the meter's clock), d1 = ICL_PROBE_N rounds of 28 instructions;
 *   4. puts the vectors and the 64 bytes back and SR back. Result 1: both ran (times in p_ddr, p_sram).
 * icl_prec, the recovery stub: notes the frame's format/vector word and PC, takes SP back to what it was before the jump
 * (one stack: CACR[EUSP] is clear in stock's value, and the UI task runs in supervisor mode: icl_apply's SR write) and
 * goes on at step 4 with result 3 (a fault in the DDR run) or 4 (in the SRAM run: "no"). Proven in the emulator with
 * DTEMU_SRAM_NOFETCH=1 (vector 2 at the SRAM's first fetch). What it cannot catch: a masked fetch that does not fault
 * but reads something else (the manual routes a masked SRAM access to the system bus, where 0x80000000 decodes to
 * nothing and ends in an access error; that is the case this stub handles; garbage that decodes to a TRAP or an
 * unsupported instruction lands in the stub too). Not hooked: trace (9: SR's T bit is clear in the UI task), spurious
 * (24) and the interrupt vectors (SR 0x2700 holds levels 1..6 off), level 7. iclp: [0] SP, [1] SR, [2] phase (1 DDR, 2
 * SRAM), [3] the frame's first word, [4] its PC, [5] DDR counts, [6] SRAM counts, [7..30] the vectors, [32..47] the
 * SRAM's bytes. Refused on an OS without the lock's table (0x80002b00 being free is known for 1.74 only). */
#define ICL_SRAM "0x80002b00"
#define ICL_PROBE_N 64
uint32_t iclp[48] __attribute__((aligned(16)));
__asm__(
    "  .text\n"
    "  .balign 16\n"
    "  .globl icl_lp, icl_lpe, icl_probe, icl_prec\n"
    "icl_lp:\n"                   /* d1 = rounds; uses d0; position independent, 64 bytes (4 lines) */
    "  move.l %d1,%d0\n"
    "1:\n"
    "  .rept 26\n"
    "  .word 0x51fc\n"            /* tpf: no operation that does not wait for the pipeline (as nop does) */
    "  .endr\n"
    "  subq.l #1,%d0\n"
    "  .word 0x6600, 1b - . \n"     /* bne.w 1b, the word displacement written out (the assembler would shorten it) */
    "  .word 0x51fc\n"
    "  rts\n"
    "icl_lpe:\n"
    "  .if icl_lpe - icl_lp - 64\n"
    "  .error \"icl_lp must be 64 bytes\"\n"
    "  .endif\n"
    "  .balign 4\n"
    "icl_pvo:\n"                  /* the vectors' places in the RAM table: 2 3 4 8 10 11 14, 32..47, 61 */
    "  .long 0x40000008, 0x4000000c, 0x40000010, 0x40000020, 0x40000028, 0x4000002c, 0x40000038\n"
    "  .long 0x40000080, 0x40000084, 0x40000088, 0x4000008c, 0x40000090, 0x40000094, 0x40000098, 0x4000009c\n"
    "  .long 0x400000a0, 0x400000a4, 0x400000a8, 0x400000ac, 0x400000b0, 0x400000b4, 0x400000b8, 0x400000bc\n"
    "  .long 0x400000f4\n"
    "icl_probe:\n"                /* d1 = rounds; returns d0 = the result; uses d0 d1 a0 a1 (d2 a2 saved) */
    "  lea -8(%sp),%sp\n"
    "  movem.l %d2/%a2,(%sp)\n"
    "  move.l %d1,%d2\n"
    "  move.w %sr,%d0\n"
    "  move.l %d0,iclp+4\n"
    "  move.w #0x2700,%sr\n"
    "  lea " ICL_SRAM ",%a0\n"     /* 1: the SRAM's bytes and the vectors saved */
    "  lea iclp+128,%a1\n"
    "  moveq #15,%d0\n"
    "1: move.l (%a0)+,(%a1)+\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 1b\n"
    "  lea icl_pvo,%a2\n"
    "  lea iclp+28,%a1\n"
    "  moveq #23,%d0\n"
    "2: movea.l (%a2)+,%a0\n"
    "  move.l (%a0),(%a1)+\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 2b\n"
    "  lea " ICL_SRAM ",%a0\n"     /* 2: the loop copied and read back */
    "  lea icl_lp,%a1\n"
    "  moveq #15,%d0\n"
    "3: move.l (%a1)+,(%a0)+\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 3b\n"
    "  lea " ICL_SRAM ",%a0\n"
    "  lea icl_lp,%a1\n"
    "  moveq #15,%d0\n"
    "4: move.l (%a0)+,%d1\n"
    "  cmp.l (%a1)+,%d1\n"
    "  bne icl_pbad\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 4b\n"
    "  move.l %sp,iclp\n"          /* 3: SP and the phase first (the stub reads them), the stub on the 24 vectors, */
    "  moveq #1,%d0\n"            /*    then the two runs */
    "  move.l %d0,iclp+8\n"
    "  lea icl_pvo,%a2\n"
    "  lea icl_prec,%a1\n"
    "  moveq #23,%d0\n"
    "5: movea.l (%a2)+,%a0\n"
    "  move.l %a1,(%a0)\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 5b\n"
    "  move.l %d2,%d1\n"
    "  movea.l 0xfc07000c,%a2\n"
    "  jsr icl_lp\n"
    "  move.l 0xfc07000c,%d0\n"
    "  sub.l %a2,%d0\n"
    "  move.l %d0,iclp+20\n"
    "  moveq #2,%d0\n"
    "  move.l %d0,iclp+8\n"
    "  move.l %d2,%d1\n"
    "  movea.l 0xfc07000c,%a2\n"
    "  jsr " ICL_SRAM "\n"
    "  move.l 0xfc07000c,%d0\n"
    "  sub.l %a2,%d0\n"
    "  move.l %d0,iclp+24\n"
    "  moveq #1,%d0\n"
    "icl_pres:\n"                 /* 4: the vectors back (d0 = the result) */
    "  lea icl_pvo,%a2\n"
    "  lea iclp+28,%a1\n"
    "  moveq #23,%d1\n"
    "6: movea.l (%a2)+,%a0\n"
    "  move.l (%a1)+,(%a0)\n"
    "  subq.l #1,%d1\n"
    "  bpl.s 6b\n"
    "icl_pres2:\n"                /* the SRAM's bytes back, SR back */
    "  lea " ICL_SRAM ",%a0\n"
    "  lea iclp+128,%a1\n"
    "  moveq #15,%d1\n"
    "7: move.l (%a1)+,(%a0)+\n"
    "  subq.l #1,%d1\n"
    "  bpl.s 7b\n"
    "  move.l iclp+4,%d1\n"
    "  move.w %d1,%sr\n"
    "  movem.l (%sp),%d2/%a2\n"
    "  lea 8(%sp),%sp\n"
    "  rts\n"
    "icl_pbad:\n"                 /* the read-back differs: no jump, the vectors never changed */
    "  moveq #2,%d0\n"
    "  bra icl_pres2\n"
    "icl_prec:\n"                 /* the recovery stub (any of the 24 vectors during the runs) */
    "  move.l (%sp),%d0\n"
    "  move.l %d0,iclp+12\n"
    "  move.l 4(%sp),%d0\n"
    "  move.l %d0,iclp+16\n"
    "  movea.l iclp,%sp\n"
    "  move.l iclp+8,%d0\n"
    "  addq.l #2,%d0\n"           /* 3: the DDR run faulted, 4: the SRAM run ("no") */
    "  bra icl_pres\n");
/* ---- the cache-push check (design.md "icl", the push check): does CPUSHL take its address register as a line's
 * address (CACR[SPA], set in stock's value: the manual's "search by physical address") or as a set and way (as core-ar2's
 * pushes count it)? On the host's 5A 01 64 3 only, with the lock off (the check invalidates the instruction cache), from
 * the UI task, masked: iclp[16..19] (16 bytes alone in a line of ordinary cached memory; part of the probe's saved
 * vectors otherwise, which nothing reads after a probe) gets `moveq #1,%d0; rts`, pushed both
 * ways, the instruction cache invalidated (CACR 0xA40CE100 as icl_w1) and the code called once; then A: `moveq #2`
 * written (dirty in the data cache), pushed by set and way (the set from the address's bits 12..4, all 4 ways, as
 * core_page_info_guard does), invalidated, called: 2 = the push reached memory, 1 = it did nothing; then B: `moveq #3`,
 * pushed by its address, invalidated, called: 3 = reached memory. Result A | B << 8 | 0x10000 (0x20000: not run, the
 * lock is on). Read it from A: B runs after A, so once A has put 2 in memory B can only read 2 or 3 (a set-and-way
 * CPUSHL takes B's address as way 0 of the same set: 3 when the line sits there). A 2: by set and way (B tells nothing;
 * a line that never stayed dirty in the data cache gives A 2 too, as the emulator without its cache model: 0x10302);
 * A 1 and B 3: by its address; A 1 and B 1: neither reached memory. The instructions: icl_sw (4 x cpushl dc), icl_sa
 * (1), icl_si (MOVEC to CACR). */
__asm__(
    "  .text\n"
    "  .globl icl_spa, icl_sw, icl_sa, icl_si\n"
    "icl_spa:\n"                  /* returns d0 = A | B << 8; uses d0 d1 a0 a1 */
    "  move.w %sr,%d0\n"
    "  move.l %d0,iclp+4\n"
    "  move.w #0x2700,%sr\n"
    "  lea iclp+64,%a1\n"         /* iclp[16..19]: a line of its own (the probe's saved vectors, free here) */
    "  move.l #0x70014e75,(%a1)\n" /* moveq #1,%d0; rts */
    "  bsr icl_sw\n"
    "  bsr icl_sa\n"
    "  bsr icl_si\n"
    "  jsr (%a1)\n"                /* the old code now in the instruction cache, and in memory */
    "  move.l #0x70024e75,(%a1)\n" /* A: moveq #2 */
    "  bsr icl_sw\n"
    "  bsr icl_si\n"
    "  jsr (%a1)\n"
    "  move.l %d0,iclp+8\n"
    "  move.l #0x70034e75,(%a1)\n" /* B: moveq #3 */
    "  bsr icl_sa\n"
    "  bsr icl_si\n"
    "  jsr (%a1)\n"
    "  lsl.l #8,%d0\n"
    "  or.l iclp+8,%d0\n"
    "  move.l iclp+4,%d1\n"
    "  move.w %d1,%sr\n"
    "  rts\n"
    "icl_sw:\n"                   /* a1's line pushed by set and way, as core_page_info_guard */
    "  move.l %a1,%d1\n"
    "  andi.l #0x1FF0,%d1\n"
    "  movea.l %d1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  addq.l #1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  addq.l #1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  addq.l #1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  nop\n"
    "  rts\n"
    "icl_sa:\n"                   /* a1's line pushed by its address */
    "  cpushl %dc,(%a1)\n"
    "  nop\n"
    "  rts\n"
    "icl_si:\n"                   /* the instruction and branch caches invalidated (the lock off: icl_w1's value) */
    "  move.l #0xa40ce100,%d1\n"
    "  movec %d1,%cacr\n"
    "  nop\n"
    "  rts\n");
static uint32_t icl_spa_run(void) {
  register uint32_t d0 __asm__("d0");
  __asm__ volatile("jsr icl_spa" : "=d"(d0) : : "d1", "a0", "a1", "cc", "memory");
  return d0;
}
static uint32_t icl_probe_run(void) {
  register uint32_t d1 __asm__("d1") = ICL_PROBE_N;
  register uint32_t d0 __asm__("d0");
  __asm__ volatile("jsr icl_probe" : "=d"(d0), "+d"(d1) : : "a0", "a1", "cc", "memory");
  return d0;
}
/* the switch: the host's 5A 01 64 <cmd> [<table>] (the MIDI task notes it; the UI task does it on its next tick and
   answers 2D 01 64 <ver 1> <nw 14> {<word: 5 x 7 bits, MSB first>} x 14; a refusal is the host command's
   2D 01 10 64 1; 64 because the host reads 2D 01 61 as an older test build's report and 62 / 63 are taken in its
   plans):
     cmd 0 lock off, 1 lock on (again: loads the ways again), 2 the SRAM fetch probe, 3 the cache-push check (both
     above), 4 the state only. Lock on takes an optional table byte: 0 table 0 (the default, as without the byte), 1
     table 1 (icl_cv1); a host that sends no table byte gets table 0, as before. On while locked with either table
     runs the whole routine again (its first write: the clean off), so a switch never leaves lines of both tables.
   words: seq (answers since boot), caps (bit 0: the lock, this build's table; bit 1: the probe; bit 2: the push
   check; bit 3: table 1, the table byte), state (0 off, 1 on with table 0, 2 on with table 1: a host that never
   sends a table byte never sees 2), applies (lock on so far, either table), offs, tab_os (74; 0: none), tab_n (the
   lines of the table locked: table 1's in state 2, else table 0's), cmd (the one answered: the command | the table
   byte << 8), res (0 done; for 2 the probe's result), t_apply (DTCN0 counts the last apply took, masked), p_res (the
   last probe: its result 1 ran, 2 read-back differs, 3 / 4 a fault in the DDR / SRAM run, | the frame's vector << 8;
   0 never run), p_sram, p_ddr (its two runs' DTCN0 counts), spa (the cache-push check, cmd 3, below: A | B << 8 |
   0x10000; 0x20000 not run, the lock on; 0 never run). cmd 3 counts in the meter's flag 256 as a probe does.
   Off after every boot (the state is .bss; nothing is stored). Refused (state unchanged): another cmd, 0..3 when the
   OS has no table (caps 0 then), a table byte on another cmd than 1, a table other than 0 / 1, table 1 when the OS
   has none. */
extern const uint32_t icl_cv[], icl_cv1[];
static void icl_run(uint32_t on, const uint32_t *tab) {
  register uint32_t d1 __asm__("d1") = on;
  register const uint32_t *a1 __asm__("a1") = tab;
  __asm__ volatile("jsr icl_apply" : "+d"(d1), "+a"(a1) : : "d0", "a0", "cc", "memory");
}
/* (the MIDI task) 5A 01 64 <cmd> [<table>]: a command this build does is noted for the UI task (1; answered 2D 01 64
   there), anything else is left to the refusal (0): 0..3 only with the OS's table, the table byte only after 1 */
static int32_t icl_cmd(const uint8_t *b, int32_t n) __attribute__((noinline));
static int32_t icl_cmd(const uint8_t *b, int32_t n) {
  uint32_t c = b[1], t = n == 3 ? b[2] : 0;
  if (n == 3 ? c != 1 || t > 1 || !icl_info[1] || (t && !icl_info[2]) : c != 4 && (c > 3 || !icl_info[1])) return 0;
  icl.cmd = c | t << 8;
  __asm__ volatile("" ::: "memory");
  icl.req++;
  return 1;
}
static void icl_tick(void) {
  uint32_t c, tb, t0, t1, w[ICL_NW], i, r = 0, sr;
  uint8_t *p;
  if (icl.req != icl.done) {
    icl.done = icl.req;
    __asm__ volatile("" ::: "memory");
    tb = icl.cmd;
    c = tb & 0xffu;
    tb >>= 8;   /* the table (0 / 1; only with lock on) */
    if (c <= 1) {   /* timed with every interrupt masked around it too: an interrupt due meanwhile runs after t1 */
      __asm__ volatile("move.w %%sr,%0\n  move.w #0x2700,%%sr" : "=d"(sr) : : "memory");
      t0 = TIMER;
      icl_run(c, tb ? icl_cv1 : icl_cv);
      t1 = TIMER;
      __asm__ volatile("move.w %0,%%sr" : : "d"(sr) : "memory", "cc");
      icl.t_apply = t1 - t0;
      icl.state = c ? 1 + tb : 0;
      if (c) icl.applies++; else icl.offs++;
    } else if (c == 2) {
      r = icl_probe_run();
      icl.p_res = r | (r >= 3 ? (iclp[3] >> 18 & 0xffu) << 8 : 0u);
      icl.p_ddr = r == 1 || r == 4 ? iclp[5] : 0;
      icl.p_sram = r == 1 ? iclp[6] : 0;
      icl.probes++;
    } else if (c == 3) {
      icl.spa = icl.state ? 0x20000u : icl_spa_run() | 0x10000u;   /* (the lock on: not run, it would empty it) */
      if (!icl.state) icl.probes++;
    }
    icl.last = c;
    w[0] = icl.seq++; w[1] = icl_info[1] ? (icl_info[2] ? 15u : 7u) : 0u; w[2] = icl.state; w[3] = icl.applies;
    w[4] = icl.offs; w[5] = icl_info[0]; w[6] = icl.state == 2 ? icl_info[2] : icl_info[1]; w[7] = c | tb << 8;
    w[8] = c == 2 ? r : c == 3 ? icl.spa : 0; w[9] = icl.t_apply;
    w[10] = icl.p_res; w[11] = icl.p_sram; w[12] = icl.p_ddr; w[13] = icl.spa;
    p = icl.msg;
    *p++ = 0xf0; *p++ = 0x7d; *p++ = 0x52; *p++ = 0x54; *p++ = 0x2d; *p++ = 0x01; *p++ = 0x64; *p++ = 1; *p++ = ICL_NW;
    for (i = 0; i < ICL_NW; ++i) p = lm_w(p, w[i]);
    *p++ = 0xf7;
    icl.pend = (uint32_t)(p - icl.msg);
  }
  if (icl.pend && lm_send(icl.msg, (int32_t)icl.pend)) { icl.pend = 0; icl.sent++; }
}

static int32_t sw_cmd(const uint8_t *b, int32_t n);   /* the slot read (sw, at the end of this file) */
static void sw_tick(void) __attribute__((noinline));   /* its own function: rui_tick keeps its size and layout */
static int32_t fxo_cmd(const uint8_t *b, int32_t n) __attribute__((noinline));   /* the FX report (fxo, at the end): its own
                                                           function, as icl_cmd, so the dispatch line is all rui_sysex gains (its
                                                           code still moves: the cache guard's count in registry/ follows it) */
static void fxo_tick(void) __attribute__((noinline));
static void rui_offs(void) __attribute__((noinline));   /* fxo (at the end): every clear of FX OFFLOAD's mode */
static int32_t lf2_cmd(const uint8_t *b, int32_t n) __attribute__((noinline));   /* lf2 (at the end): 5A 01 0D */
static void vo_cmd(uint32_t mode) __attribute__((noinline));   /* vo (at the end): 5A 01 0F */
static void vo_tick(void) __attribute__((noinline));
static void prf_cmd(uint32_t mode) __attribute__((noinline));   /* prf (at the end): 5A 01 0E */
static void prf_tick(void) __attribute__((noinline));
/* the MIDI task: one host command, answered by the UI task */
static void qp_cmd(const uint8_t *b, int32_t n) {
  uint32_t h = qp.ack_h, set, clr;
  int32_t i, s = 1;
  if (n >= 1 && (b[0] == 0x66 || b[0] == 0x67) && sw_cmd(b, n)) {   /* sw: slot info / slot pull, answered 2D 66 / 67 by
                                                                       the UI task (a malformed one: refused below) */
    qp.cmds++;
    return;
  }
  if (n == 2 && b[0] == 0x60 && (b[1] == 0 || b[1] == 2)) {   /* lm: the load meter off / on (a 3 s lease, report
                                                                 version 2); done, not answered. Any other mode (1:
                                                                 the test builds' report) is refused below */
    if (b[1]) lm.req++; else lm.off++;
    qp.cmds++;
    return;
  }
  if (n >= 1 && b[0] == 0x6d && fxo_cmd(b, n)) {   /* fxo: FX OFFLOAD off / on / state; answered by the UI task (2D 01 6D),
                                                       not here. Anything else is refused below */
    qp.cmds++;
    return;
  }
  if ((n == 2 || n == 3) && b[0] == 0x64 && icl_cmd(b, n)) {   /* icl: the half lock off / on (a table byte after on:
                                                                   0 / 1) / state; answered by the UI task (2D 01 64),
                                                                   not here. Anything else is refused below */
    qp.cmds++;
    return;
  }
  if (n >= 1 && b[0] == 0x0d) {   /* lf2: LFO 2's settings; a done 0D is not answered (as pm's ops), a refusal is: 1
                                     malformed, 2 not available */
    s = lf2_cmd(b, n);
    if (!s) { qp.cmds++; return; }
  } else if (n == 2 && (b[0] & 0x7eu) == 0x0e && (b[1] <= 1 || b[1] == 4)) {   /* off / on / state: 0E prf, the PERF amounts told;
                                                                     0F vo, a shared voice's owner told */
    if (b[0] == 0x0e) prf_cmd(b[1]); else vo_cmd(b[1]);
    s = 0;
  } else if (n >= 1 && ((b[0] >= 4 && b[0] <= 7) || b[0] == 9 || b[0] == 10)) {   /* pm: 04..07, P3's 09 / 0A: a done op is
                                                                               not answered */
    s = pmo_cmd(b, n);
    if (!s) { qp.cmds++; return; }
    pmo.refused++;
  } else if (n >= 1 && b[0] == 1 && n == 5) {
    set = (uint32_t)b[1] | (uint32_t)(b[2] & 0x1f) << 7;
    clr = ((uint32_t)b[3] | (uint32_t)(b[4] & 0x1f) << 7) & ~set;
    for (i = 0; i < 12; ++i)
      if ((set | clr) >> i & 1) QP_MUTE(QP_APP() + 48, i, (int32_t)(set >> i & 1), 0);
    s = 0;
  } else if (n == 2 && b[0] == 2 && b[1] <= 12) {
    QP_SCENE(QP_APP() + 352, (int32_t)b[1] - 1, 0);
    s = 0;
  } else if (n == 3 && b[0] == 3 && b[1] >= 1 && b[1] <= 12 && b[2] <= 0x7f) {   /* L2: a 7-bit value only */
    QP_PERF(QP_PERFO(), (int32_t)b[1] - 1, (int32_t)b[2] << 8);
    s = 0;
  } else if (n == 2 && b[0] == 0x0b && b[1] <= 1) {   /* ms (scene morph): the scene edit armed / off */
    ms.on = b[1];
    s = 0;
  } else if (n >= 3 && b[0] == 8 && b[1] >= 1 && b[1] <= 16 && n == 2 + b[1]) {   /* ms: the readout, ASCII 20..5F */
    for (i = 0; i < b[1] && b[2 + i] >= 0x20 && b[2 + i] <= 0x5f; ++i) {}
    if (i == b[1]) {
      ms.rd_gen++;
      __asm__ volatile("" ::: "memory");
      for (i = 0; i < b[1]; ++i) ms.rd_in[i] = b[2 + i];
      ms.rd_in[b[1]] = 0;
      __asm__ volatile("" ::: "memory");
      ms.rd_gen++;
      s = 0;
    }
  }
  qp.cmds++;
  if (s) qp.refused++;
  if (h - qp.ack_t >= QP_NACK) {         /* the ring full: a "done" is dropped, a refusal kept apart (L1) */
    qp.ack_drop++;
    if (s) {
      qp.ref_op = n >= 1 ? b[0] & 0x7fu : 0;
      __asm__ volatile("" ::: "memory");
      qp.ref_n++;
    }
    return;
  }
  qp.ack[h % QP_NACK][0] = n >= 1 ? b[0] & 0x7f : 0;   /* (a data byte in the answer whatever came) */
  qp.ack[h % QP_NACK][1] = (uint8_t)s;
  __asm__ volatile("" ::: "memory");     /* L3: the entry's stores before the index that publishes it (as case 0x39) */
  qp.ack_h = h + 1;
}

/* the UI task, after the hello: the macros on the knob (for the interrupt's report), the scene's report, the answers */
static void qp_tick(void) {
  uint8_t m[10], *app = QP_APP(), *kit;
  void *o = app + 352;
  int32_t mk = QP_MASK(o);
  uint32_t s;
  if (!qp.hello) return;                 /* L4: the port came back, its hello not out yet */
  qp.mask = mk < 0 ? 0u : mk > 0xfff ? 0xfffu : (uint32_t)mk;
  qp.live = 1;                           /* the interrupt's reports from now on, with the kit's mask */
  if (qp_word(QP_POS) != qp.last || qp.owe_n != qp.owes) rin_wake();   /* the gate: something to report (the mask, the
                                            hello's owed report, the mute; the pot and FUNC wake it at the panel
                                            receiver, this is also their net) */
  kit = (*(qp_kit_fn *)(*(uint32_t *)o + 52u))(o);
  s = kit ? kit[QP_KSCENE] : 0xffu;
  s = s < 12 ? s + 1 : 0;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01;
  if (s != qp.scn || qp.scn_owe) {
    m[6] = 0x0f; m[7] = (uint8_t)s; m[8] = 0xf7;
    if (!send(m, 9)) return;
    qp.scn = s; qp.scn_owe = 0; qp.scns++;
  }
  while (qp.ack_t != qp.ack_h) {
    m[6] = 0x10; m[7] = qp.ack[qp.ack_t % QP_NACK][0]; m[8] = qp.ack[qp.ack_t % QP_NACK][1]; m[9] = 0xf7;
    if (!send(m, 10)) return;
    qp.ack_t++;
  }
  if (qp.ref_t != qp.ref_n) {            /* L1: a refusal the ring dropped (the op of the latest one) */
    s = qp.ref_n;
    __asm__ volatile("" ::: "memory");
    m[6] = 0x10; m[7] = (uint8_t)qp.ref_op; m[8] = 1; m[9] = 0xf7;
    if (!send(m, 10)) return;
    qp.ref_t = s;
  }
}

static void pj_tick(void);
static void pj_drain(void);
/* round 6 (N2): 4D 01 <dropped hi lo>: the key presses 0026 dropped (st.tx_drop, its queue full: each with its
   release, never a release alone) and <over hi lo> the times the stock-dump wait ran out (txsx_over), sent when either
   changed, at most once a second, so the host can say so (rytm-teensy host_link logs it) */
static uint32_t kd_drop, kd_over, kd_t;
static void kd_tick(void) {
  uint8_t m[12];
  uint32_t d = st.tx_drop, o = txsx_over;
  if ((d == kd_drop && o == kd_over) || st.ticks - kd_t < 20) return;
  if (d > 16383) d = 16383;
  if (o > 16383) o = 16383;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x4d; m[5] = 0x01;
  m[6] = (uint8_t)(d >> 7); m[7] = (uint8_t)(d & 0x7f); m[8] = (uint8_t)(o >> 7); m[9] = (uint8_t)(o & 0x7f); m[10] = 0xf7;
  if (!send(m, 11)) return;
  kd_drop = st.tx_drop; kd_over = txsx_over; kd_t = st.ticks;
}
/* (the core-ar2 port fixes) The UI entries' cost without the audio interrupt: a call that an audio block (SQ_BLK, the
   OS's own block counter; 0.5.3's gates took the probe's own count, fp.blocks, out of the audio interrupt) ran inside goes to drop, the rest to sum/max/calls. TIMER counts (bus clocks), as st.ui_sum. */
volatile struct { uint32_t sum, max, calls, drop; } ui_clean __attribute__((aligned(4)));
static void ui_account(uint32_t dt, uint32_t b0) {
  st.ui_sum += dt; st.ui_calls++;
  if (dt > st.ui_max) st.ui_max = dt;
  if (SQ_BLK != b0) { ui_clean.drop++; return; }
  ui_clean.sum += dt; ui_clean.calls++;
  if (dt > ui_clean.max) ui_clean.max = dt;
}

void rui_tick(void *ctrl) {
  uint32_t b0 = SQ_BLK, t0 = TIMER, dt;
  fp.ui_tcb = FP_TCB;          /* the freeze probe: this task, ticking now */
  fp.looks = 0;
  fp.sent_look = 0;
  fp.spare = 0;
  while (fp.test == 1) {}      /* (tests: a loop in the UI task) */
  while (fp.test == 2) FP_SLEEP(10000);   /* (tests: the UI task blocked) */
  cu_tick();
  tick_body(ctrl);
  if (st.init) wr_tick();     /* 1036 */
  cu_defs_tick();             /* 1051 */
  if (st.init && PORT_STATE == 1 && st.hellos && !rui_quiet) dp_tick();   /* 1036b: after the first hello went out */
  if (st.init && PORT_STATE == 1 && st.hellos && !rui_quiet) pj_tick();   /* 1052: the project slot reports, after the first hello */
  else pj_drain();                                          /* 1052b: no host: nothing stale kept for one later */
  if (st.init && PORT_STATE == 1 && st.hellos && !rui_quiet) kd_tick();   /* round 6: keys dropped / dump waits run out */
  if (st.init && PORT_STATE == 1 && st.hellos && !rui_quiet) qp_tick();   /* 0.5.0: the scene, the knob's macros, the answers */
  if (st.init && PORT_STATE == 1 && st.hellos && !rui_quiet) pmo_tick();  /* pm: 07's answer, the "full" notice */
  rui_offs();                  /* fxo: the clears of FX OFFLOAD's mode, the link's quiet and the gate's self-clear (a few compares) */
  lm_tick();                   /* lm: the load meter's lease, window and report (off: two compares) */
  icl_tick();                  /* icl: the half lock's switch (nothing asked: a compare) */
  sw_tick();                   /* sw: the slot read (no host or no request: a few compares) */
  fxo_tick();                  /* fxo: the FX report (off, nothing asked: a few compares) */
  vo_tick();                   /* vo: the shared voices' owners as states (off, nothing asked: a few compares) */
  prf_tick();                  /* prf: the PERF amounts (off, nothing asked: a few compares) */
  dt = TIMER - t0;
  ui_account(dt, b0);
}

void rui_draw(void *bmp, void *ctrl) {
  uint32_t b0 = SQ_BLK, t0 = TIMER, dt;
  draw_body(bmp, ctrl);
  dt = TIMER - t0;
  ui_account(dt, b0);
}

int32_t rui_key(void *brain, void *ev) {
  uint32_t b0 = SQ_BLK, t0 = TIMER, dt;
  int32_t r = key_body(brain, ev);
  dt = TIMER - t0;
  ui_account(dt, b0);
  return r;
}

int32_t rui_enc(void *brain, void *ev) {
  uint32_t b0 = SQ_BLK, t0 = TIMER, dt;
  int32_t r = enc_body(brain, ev);
  dt = TIMER - t0;
  ui_account(dt, b0);
  return r;
}

/* 1026: the UART8 writer's detour (0x400019e4, registry): rui_uart(len, msg) sends the rewritten bytes itself (1) or
   the stock writer goes on with the caller's (0). rui_uart_raw: the stock writer past the detour, for 0026's own
   messages (its two displaced instructions, then 0x400019ec) - called as a function: the same frame as the entry. */
__asm__(
    "  .text\n"
    "  .globl rui_uart_det, rui_uart_raw\n"
    "  .align 2\n"
    "rui_uart_det:\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  jsr rui_uart\n"
    "  addq.l #8,%sp\n"
    "  tst.l %d0\n"
    "  beq.s rui_uart_raw\n"
    "  rts\n"
    "  .align 2\n"
    "rui_uart_raw:\n"
    "  lea -12(%sp),%sp\n"
    "  movem.l %d2-%d4,(%sp)\n"
    "  jmp 0x400019ec\n");

/* 1030: rec_trig's detour (0x400b45e0, registry): rui_rec_note(track, note, step) from the caller's arguments (this at
   4(%sp), track 8, note 12, vel 16, step 20), then rec_trig's two displaced instructions and 0x400b45e6. d0/d1/a0/a1
   are scratch at a function's entry. */
__asm__(
    "  .text\n"
    "  .globl rui_rec_det\n"
    "  .align 2\n"
    "rui_rec_det:\n"
    "  move.l 20(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  jsr rui_rec_note\n"
    "  lea 12(%sp),%sp\n"
    "  tst.l %d0\n"
    "  beq.s 1f\n"
    "  rts\n"                       /* 1032: refused (a seq track): rec_trig returns at once; its caller ignores d0 */
    "1:\n"
    "  link.w %fp,#-48\n"
    "  moveq #12,%d0\n"
    "  jmp 0x400b45e6\n");

/* 1032: trig_fire's detour (0x4009a9bc, registry): sq_fire(track, pattern, step) from its arguments (track 4(%sp),
   pattern 8, step 12, slot 16), then its two displaced instructions and 0x4009a9c4. d0/d1/a0/a1 are scratch at a
   function's entry. The clock's exit (0x4009bf9e) is core-ar2's site since the core-ar2 port: sq_end is its ev_seq_tick
   (mod.toml [elek]), at the same place, in the clock's interrupt. */
__asm__(
    "  .text\n"
    "  .globl sq_fire_det\n"
    "  .align 2\n"
    "sq_fire_det:\n"
    "  move.l 12(%sp),-(%sp)\n"
    "  move.l 12(%sp),-(%sp)\n"
    "  move.l 12(%sp),-(%sp)\n"
    "  jsr sq_fire\n"
    "  lea 12(%sp),%sp\n"
    "  lea -88(%sp),%sp\n"
    "  move.l 96(%sp),%d0\n"
    "  jmp 0x4009a9c4\n");

/* 1033: the edit wrappers (registry: a detour at each stock edit function's entry, 8 B displaced: its linkw and the
   instruction after it, nothing pc-relative). ed_X_det copies six argument words (the functions read two or three),
   calls the stock function through ed_X_orig (the displaced instructions, then the rest of it), keeps its d0 and calls
   ed_report(op, arg1, arg2, d0); the caller gets d0 back. d1 / a0 / a1 are scratch across a call, the rest the stock
   function and ed_report keep. */
__asm__(
    "  .text\n"
    "  .globl ed_pcopy_det\n"
    "  .align 2\n"
    "ed_pcopy_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_pcopy_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #1,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_pcopy_orig:\n"
    "  .short 0x4e56,0xffdc,0x48d7,0x1c0c\n"
    "  jmp 0x400abde8\n"
    "  .globl ed_ppaste_det\n"
    "  .align 2\n"
    "ed_ppaste_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_ppaste_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #2,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_ppaste_orig:\n"
    "  .short 0x4e56,0xffd4,0x48d7,0x3c04\n"
    "  jmp 0x400abffe\n"
    "  .globl ed_pclear_det\n"
    "  .align 2\n"
    "ed_pclear_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_pclear_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 20(%sp),-(%sp)\n"         /* (the third argument, not the second: a menu's or a key's clear) */
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #3,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_pclear_orig:\n"
    "  .short 0x4e56,0xffd8,0x48d7,0x3c0c\n"
    "  jmp 0x400ac124\n"
    "  .globl ed_pundo_det\n"
    "  .align 2\n"
    "ed_pundo_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_pundo_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #4,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_pundo_orig:\n"
    "  .short 0x4e56,0xffe4,0x48d7,0x0c04\n"
    "  jmp 0x400abec8\n"
    "  .globl ed_tcopy_det\n"
    "  .align 2\n"
    "ed_tcopy_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_tcopy_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #5,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_tcopy_orig:\n"
    "  .short 0x4e56,0xffd8,0x48d7,0x3c0c\n"
    "  jmp 0x400c2f04\n"
    "  .globl ed_tpaste_det\n"
    "  .align 2\n"
    "ed_tpaste_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_tpaste_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #6,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_tpaste_orig:\n"
    "  .short 0x4e56,0xffc4,0x48d7,0x3c7c\n"
    "  jmp 0x400c475c\n"
    "  .globl ed_tclear_det\n"
    "  .align 2\n"
    "ed_tclear_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_tclear_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #7,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_tclear_orig:\n"
    "  .short 0x4e56,0xffd4,0x48d7,0x3c1c\n"
    "  jmp 0x400c4952\n"
    "  .globl ed_tundo_det\n"
    "  .align 2\n"
    "ed_tundo_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_tundo_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #8,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_tundo_orig:\n"
    "  .short 0x4e56,0xffd0,0x48d7,0x3c3c\n"
    "  jmp 0x400c3810\n"
    "  .globl ed_gcopy_det\n"
    "  .align 2\n"
    "ed_gcopy_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_gcopy_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #9,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_gcopy_orig:\n"
    "  .short 0x4e56,0xffd8,0x48d7,0x3c0c\n"
    "  jmp 0x400c4628\n"
    "  .globl ed_gpaste_det\n"
    "  .align 2\n"
    "ed_gpaste_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_gpaste_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #10,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_gpaste_orig:\n"
    "  .short 0x4e56,0xffb8,0x48d7,0x3cfc\n"
    "  jmp 0x400c334a\n"
    "  .globl ed_gclear_det\n"
    "  .align 2\n"
    "ed_gclear_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_gclear_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #11,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_gclear_orig:\n"
    "  .short 0x4e56,0xffc8,0x48d7,0x3cfc\n"
    "  jmp 0x400c4456\n"
    "  .globl ed_gundo_det\n"
    "  .align 2\n"
    "ed_gundo_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_gundo_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #12,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_gundo_orig:\n"
    "  .short 0x4e56,0xffc8,0x48d7,0x3cfc\n"
    "  jmp 0x400c3602\n"
    "  .globl ed_rcopy_det\n"
    "  .align 2\n"
    "ed_rcopy_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_rcopy_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #13,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_rcopy_orig:\n"
    "  .short 0x4e56,0xff84,0x48d7,0x3cfc\n"
    "  jmp 0x400c4ad4\n"
    "  .globl ed_rpaste_det\n"
    "  .align 2\n"
    "ed_rpaste_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_rpaste_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #14,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_rpaste_orig:\n"
    "  .short 0x4e56,0xff90,0x41ee,0xffb8\n"
    "  jmp 0x400c3972\n"
    /* 1042: RELOAD / SAVE PATTERN (the PATTERN menu, FUNC + SCNE), RELOAD / SAVE TRACK (the TRACK menu, FUNC + CHRO) */
    "  .globl ed_preload_det\n"
    "  .align 2\n"
    "ed_preload_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_preload_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #16,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_preload_orig:\n"
    "  .short 0x4fef,0xfff4,0x48d7,0x0c04\n"
    "  jmp 0x400af5e8\n"
    "  .globl ed_psave_det\n"
    "  .align 2\n"
    "ed_psave_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_psave_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #17,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_psave_orig:\n"
    "  .short 0x4fef,0xfff4,0x48d7,0x040c\n"
    "  jmp 0x400ae590\n"
    "  .globl ed_treload_det\n"
    "  .align 2\n"
    "ed_treload_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_treload_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #18,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_treload_orig:\n"
    "  .short 0x4fef,0xffe8,0x48d7,0x3c0c\n"
    "  jmp 0x400af652\n"
    "  .globl ed_tsave_det\n"
    "  .align 2\n"
    "ed_tsave_det:\n"
    "  lea -24(%sp),%sp\n"
    "  move.l 28(%sp),(%sp)\n"
    "  move.l 32(%sp),4(%sp)\n"
    "  move.l 36(%sp),8(%sp)\n"
    "  move.l 40(%sp),12(%sp)\n"
    "  move.l 44(%sp),16(%sp)\n"
    "  move.l 48(%sp),20(%sp)\n"
    "  jsr ed_tsave_orig\n"
    "  lea 24(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l 16(%sp),-(%sp)\n"
    "  move.l #19,-(%sp)\n"
    "  jsr ed_report\n"
    "  lea 16(%sp),%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "ed_tsave_orig:\n"
    "  .short 0x4fef,0xffe8,0x48d7,0x3c0c\n"
    "  jmp 0x400ae61c\n"
    );

/* (1033: pin_det, the transport entry's detour at 0x4007a538: with the gated stubs, after rin_slow) */

/* ---- 1052: the project slot reports (4B; rytm-teensy docs/superpowers/specs/2026-10-27-project-slot-keys-design.md) -----
 * The Sidecar keys a project's files by the Rytm's project slot (128 fixed slots, no ID inside a project: the slot is the
 * identity [measured, the research of 2026-10-26]). Rytm -> host, F0 7D 52 54 4B 01 <op> ... F7, slots 1-based in two
 * 7-bit bytes (hi = n >> 7, lo = n & 0x7f; 0 none):
 *   4B 1 00 <slot hi lo> <name>            ACTIVE: the active slot (0x405c8e4d, 0-based, -1 none) and the project's name
 *                                          (0x407c89d3, up to 15 characters): on a change, after each hello, every 5 s
 *   4B 1 01 <from hi lo> <to hi lo>        SAVE at save's entry (0x400b0738, slot >= 0): from the active slot then
 *   4B 1 02 <src hi lo> <dst hi lo>        PASTE (the paste's slot write): src the slot the last COPY (0x4003502c) took
 *   4B 1 03 / 04 / 05 <0 0> <slot hi lo>   CLEAR (the clear job's or the init job's slot write), DELETE (0x40034a54),
 *                                          RENAME (the rename job's slot write)
 *   4B 1 06 <n hi lo> <0 0>                LOST: n events dropped (the ring full, or a second task at the same instant)
 *   4B 1 07 <0 0> <slot hi lo>             WRITE: a slot write from a caller none of the above (logged by the host)
 *   4B 1 08 <first hi lo> <n> {<occ> <name 15>} x n   LIST: the slots' names (1052b), 8 a message, after the ACTIVE
 *                                          that follows a hello and after a LOST; occ 1 a project there, 0 none
 *   4B 1 09 <count hi lo> <0 0>            LIST END: the projects listed (0x3fff: the table not readable, no list)
 *   4B 1 0A <0 0> <slot hi lo>             LOAD: the active-slot setter 0x400fa694 called from LOAD PROJECT (the same
 *                                          slot too; 1052c: a save's or CREATE NEW's set filtered by its caller)
 * With no host (the port down, or no hello yet) the ring is drained into LOST: the host resyncs from the LIST.
 * The hooks (registry detours) run in the project job task [measured stacks]: they note three bytes in a ring under a TAS
 * lock (a second producer at once counts as LOST, never spins); pj_tick (UI task) sends through send()'s try-lock, events
 * first in order, the ACTIVE only when none waits. The hello's caps bit 2 says this build sends them. */
#define PJ_ACTIVE (*(volatile int8_t *)0x405c8e4du)          /* signed, 0-based, -1 none; its one setter 0x400fa694 */
#define PJ_NAME   ((const volatile uint8_t *)0x407c89d3u)    /* the active project's name (0021's PROJECT_NAME) */
#define PJ_RET_RENAME 0x400519a8u   /* write-slot's callers, by their return address [code; measured in the research's  */
#define PJ_RET_CLEAR  0x40051ae6u   /* break-point stacks and counts]: the rename job, the clear job (CLEAR, INIT NEW),  */
#define PJ_RET_INIT   0x40051a74u   /* the init job (FUNC + PLAY), the paste (0x40035248's jsr), save's own write        */
#define PJ_RET_PASTE  0x4003524cu
#define PJ_RET_SAVE   0x400b082eu
#define PJ_RET_SELF   0x40034f4au   /* write-slot's own call of itself (0x40034f46) */
enum { PJ_OP_ACTIVE = 0, PJ_OP_SAVE, PJ_OP_PASTE, PJ_OP_CLEAR, PJ_OP_DELETE, PJ_OP_RENAME, PJ_OP_LOST, PJ_OP_WRITE,
       PJ_OP_LIST, PJ_OP_LIST_END, PJ_OP_LOAD };
/* 1052d: the kit reports, 4C 01 <op> <kit hi lo> <src hi lo> (kits 1-based, 0 none), through the same ring as the 4B
   events (in order with them: a LOAD PROJECT's own kit work comes after its LOAD): KT_SAVE <target> <the active kit
   before> (SAVE KIT, YES + KIT: SAVE KIT to another kit makes that kit the active one [measured]), KT_RELOAD <kit>
   (RELOAD KIT, NO + KIT), KT_RELOAD_ALL <the active kit> (the KIT menu's RELOAD set to ALL). KT_RESTORE (03) is kept
   for 0010-kit-ab's EDITS RESTORED (its edits kept aside back), which cannot be in a build with 0021 (excluded since
   fix-1020: cave7) - so not in the rui set, and nothing sends it today. In the ring an op | 0x40 is a 4C one. */
enum { KT_SAVE = 0x41, KT_RELOAD, KT_RESTORE, KT_RELOAD_ALL };
/* 1052b: the slots' header table the project manager keeps in RAM: a pointer in .bss at 0x419f2888 (to 0x41b81340 in
   rytm-emu, every snapshot of the 1052 runs), the header of slot n (0-based) at +12 + 24 n: byte 0 1 a project there
   (0 empty or deleted), the name at +8 (16 B) [measured, rytm-emu rui1052: base, SAVE AS, PASTE, CLEAR, INIT, DELETE,
   RENAME each matched the card's slots]. Read only when the pointer is in DDR, aligned, and every flag 0 or 1. */
#define PJ_TABLE_PTR (*(const volatile uint32_t *)0x419f2888u)   /* inferred (re/symbols.toml project_slot_table_ptr) */
#define PJ_RET_LOADSITE 0x400b405eu   /* 1052c: 0x400aecc0's call from the LOAD PROJECT path (jsr at 0x400b405a) [measured] */
#define PJ_RET_HELPER   0x400aecdeu   /* 1052d: the setter's call inside the helper 0x400aecc0 (jsr at 0x400aecd8) [code] */
#define PJ_LIST_ROUNDS 2              /* 1052c: each LIST sent twice: the host acts only on two that agree */
#define PJ_LIST_N 8
#define PJ_RING  32
#define PJ_EVERY 100                /* the ACTIVE again after 5 s unchanged (a host that restarted) */
#define PJ_HOLD  20                 /* an ACTIVE held at most 1 s (2 x the load's 0.5 s gap), then the
                                       RAM name as before */
static struct {
  volatile uint32_t wr, rd;         /* wr: the job task's (under lock), rd: the UI task's */
  uint8_t ev[PJ_RING][4];           /* op, a, b (slots 1-based, 0 none) */
  uint8_t lock;                     /* TAS */
  uint8_t clip;                     /* the slot COPY took, 1-based (0 none) */
  uint8_t sent_slot, sent_ok;       /* the last ACTIVE sent: its slot (1-based) and whether one was */
  uint8_t sent_name[16];
  volatile uint32_t lost;           /* events dropped (the job task's) */
  uint32_t lost_sent;
  uint32_t hellos, last_tick;       /* st.hellos at the last ACTIVE, its tick */
  uint32_t n_ev, n_act;             /* sent: events, ACTIVEs (the emulator tests read them) */
  uint8_t list_pos, list_on;        /* 1052b: the LIST being sent (next slot, 0-based); 1052c: the rounds left */
  uint8_t pad2[2];
  uint32_t n_list;                  /* LISTs completed */
  /* 0.6.0, the ACTIVE's name (design.md "The ACTIVE's name"; after every field the tests read by offset) */
  uint8_t raw_slot;                 /* 1-based: a CLEAR / INIT / PASTE / DELETE of this slot while it was the active
                                       one; its ACTIVE carries the RAM name as it is until the active slot changes */
  uint8_t pad3[3];
  uint32_t n_hold;                  /* ticks an ACTIVE was held (the RAM name did not begin with the slot's name) */
  /* the hold is bounded, and the LIST does not wait for it */
  uint32_t hold_t0;                 /* st.ticks when the hold began (hold_on) */
  uint32_t list_hello;              /* st.hellos whose LIST was started */
  uint8_t hold_on, pad4[3];
} pj __attribute__((section(".bss"), aligned(4)));

static int32_t pj_take(void) {      /* 1: the ring is this task's until pj.lock = 0 */
  uint8_t was;
  __asm__ volatile("tas %1\n\tsmi %0" : "=d"(was), "+m"(pj.lock) : : "cc", "memory");
  return was == 0;
}
static void pj_push(uint8_t op, int32_t a, int32_t b) {   /* a, b 0-based slots, -1 none */
  uint32_t w;
  if (!pj_take()) { pj.lost++; return; }
  w = pj.wr;
  if (w - pj.rd >= PJ_RING) pj.lost++;
  else {
    uint8_t *e = pj.ev[w % PJ_RING];
    e[0] = op;
    e[1] = (uint8_t)(a >= 0 && a < 128 ? a + 1 : 0);
    e[2] = (uint8_t)(b >= 0 && b < 128 ? b + 1 : 0);
    __asm__ volatile("" : : : "memory");
    pj.wr = w + 1;
  }
  __asm__ volatile("" : : : "memory");
  pj.lock = 0;
}
/* the detours' C halves (the project job task) */
void pj_write(uint32_t ret, int32_t slot) {
  if (ret == PJ_RET_SAVE || ret == PJ_RET_SELF) return;   /* save's own write: its SAVE went at its entry */
  if (ret == PJ_RET_RENAME) pj_push(PJ_OP_RENAME, -1, slot);
  else if (ret == PJ_RET_CLEAR || ret == PJ_RET_INIT) pj_push(PJ_OP_CLEAR, -1, slot);
  else if (ret == PJ_RET_PASTE) pj_push(PJ_OP_PASTE, (int32_t)pj.clip - 1, slot);
  else pj_push(PJ_OP_WRITE, -1, slot);
}
void pj_delete(int32_t slot) { pj_push(PJ_OP_DELETE, -1, slot); }
void pj_copy(int32_t slot) { pj.clip = (uint8_t)(slot >= 0 && slot < 128 ? slot + 1 : 0); }
/* ev_project_save (core-ar2 0.10, the core-ar2 port; until then the detour pj_save_det at save's entry 0x400b0738, the same
   routine): pre 1 before the save writes anything (the active slot still the one before it), the slot in how's bits 8..15
   (255: none). */
void pj_save(uint32_t pre, uint32_t how) {
  uint32_t slot = how >> 8 & 255;
  if (pre && slot < 128) pj_push(PJ_OP_SAVE, PJ_ACTIVE, (int32_t)slot);
}
/* 1052c/d: the setter reports LOAD only for the LOAD PROJECT path's call through the helper 0x400aecc0 (obj, slot) - a
   save's (SAVE, SAVE AS, SAVE TO set the slot too, without reloading it), CREATE NEW's and the other 6 sites (not
   driven) are filtered. Read from the setter's own stack (1052d, no global: nothing stale when the helper's check
   fails, nothing another task can overwrite between the helper and the setter): at the setter's entry (sp) is its
   return address, 0x400aecde when the helper called it, and the helper (no frame, no saved registers [code]) has its
   own return address at 8(sp), above the slot argument. ret: (sp); caller: 8(sp). */
void pj_activate(int32_t slot, uint32_t ret, uint32_t caller) {
  if (slot >= 0 && ret == PJ_RET_HELPER && caller == PJ_RET_LOADSITE) pj_push(PJ_OP_LOAD, -1, slot);
}
/* 1052d: the kit functions' C halves (the UI task; kit_save also from 0x40103b62 / 0x40103f46 [code: callers not
   driven]). kit_save 0x400b119c (project, index, flag): index clamped 0..127 as it does [code]; pre: the active kit
   (0x800067b8) at its entry. kit_reload 0x400af0d2 (project) and the reload of every kit 0x400b131a (project): the
   active kit after. */
void kt_saved(int32_t index, uint32_t pre) {
  pj_push(KT_SAVE, index < 0 ? 0 : index > 127 ? 127 : index, (int32_t)(pre & 127u));
}
void kt_reloaded(uint32_t op) { pmo.reload_n++; G_PMO = 1; pj_push((uint8_t)op, (int32_t)(ACTIVE_KIT & 127u), -1); }   /* pm: freed */
/* 1052b: no host - the ring drained into LOST (one LOST at the next hello instead of stale events) */
static void pj_drain(void) {   /* (a LOAD needs no host: the ACTIVE after the hello says where the Rytm is) */
  uint32_t w = pj.wr;
  for (; pj.rd != w; pj.rd++)
    if (pj.ev[pj.rd % PJ_RING][0] != PJ_OP_LOAD) pj.lost++;
}
static int32_t pj_send(uint8_t op, uint32_t a, uint32_t b);
static const volatile uint8_t *pj_table(void) {   /* the slots' headers, or 0 when they do not look right */
  uint32_t p = PJ_TABLE_PTR, i;
  if ((p & 3) || p < 0x40000000u || p >= 0x47be0000u) return 0;
  for (i = 0; i < 128; ++i)
    if (((const volatile uint8_t *)p)[12 + 24 * i] > 1) return 0;
  return (const volatile uint8_t *)p + 12;
}
static int32_t pj_list_step(void) {   /* one LIST message (8 slots) or the END; 1 when it went */
  const volatile uint8_t *t = pj_table();
  uint8_t m[12 + 16 * PJ_LIST_N];
  int32_t i, k, n = 0;
  if (!t || pj.list_pos >= 128) {
    for (i = 0; t && i < 128; ++i) n += t[24 * i] ? 1 : 0;
    if (!pj_send(PJ_OP_LIST_END, t ? (uint32_t)n : 0x3fffu, 0)) return 0;
    pj.n_list++;
    if (t && pj.list_on > 1) { pj.list_on--; pj.list_pos = 0; }   /* 1052c: the second round */
    else pj.list_on = 0;
    return 1;
  }
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x4b; m[5] = 0x01; m[6] = PJ_OP_LIST;
  m[7] = (uint8_t)((pj.list_pos + 1) >> 7); m[8] = (uint8_t)((pj.list_pos + 1) & 0x7f); m[9] = PJ_LIST_N;
  for (i = 0; i < PJ_LIST_N; ++i) {
    const volatile uint8_t *e = t + 24 * (pj.list_pos + i);
    uint8_t *o = m + 10 + 16 * i;
    o[0] = e[0] ? 1 : 0;
    for (k = 0; k < 15; ++k) o[1 + k] = (uint8_t)(e[0] && k < 15 ? e[8 + k] & 0x7f : 0);
    for (k = 0; k < 15 && o[1 + k]; ++k) {}
    for (; k < 15; ++k) o[1 + k] = 0;   /* (past the NUL: the tail is not cleared on a rename [the research]) */
  }
  m[10 + 16 * PJ_LIST_N] = 0xf7;
  if (!send(m, 11 + 16 * PJ_LIST_N)) return 0;
  pj.list_pos += PJ_LIST_N;
  return 1;
}

static int32_t pj_send(uint8_t op, uint32_t a, uint32_t b) {
  uint8_t m[12] = {0xf0, 0x7d, 0x52, 0x54, (uint8_t)(op & 0x40 ? 0x4c : 0x4b), 0x01, (uint8_t)(op & 0x3f),
                   (uint8_t)(a >> 7 & 0x7f), (uint8_t)(a & 0x7f),
                   (uint8_t)(b >> 7 & 0x7f), (uint8_t)(b & 0x7f), 0xf7};
  return send(m, 12);
}
/* 0.6.0: a CLEAR / INIT (the clear op) / PASTE / DELETE of the active slot leaves the RAM project and its name as they
   were while the slot's header changes: from then on until the active slot changes, the ACTIVE carries the RAM name as
   it is (design.md "The ACTIVE's name"). e: a ring entry, s1 the active slot (1-based, 0 none). */
static void pj_note(const uint8_t *e, uint8_t s1) {
  if (s1 && e[2] == s1 && (e[0] == PJ_OP_CLEAR || e[0] == PJ_OP_PASTE || e[0] == PJ_OP_DELETE)) pj.raw_slot = s1;
}
/* 0.6.0, the ACTIVE's name (design.md "The ACTIVE's name"): stock's LOAD PROJECT copies the new name over the old one
   without its NUL (a shorter name keeps the old one's tail), and writes it about 0.5 s before the active slot [measured,
   the research of 2026-12-02]. So the ACTIVE goes only when the RAM name begins with the active slot's header name (the
   LIST's: 16 B, NUL-terminated), cut to that name's length; otherwise it is held (during a load until the slot is set:
   then the new slot and its own name go as one). As before (the RAM name to its first NUL): no slot, no readable table,
   an empty slot or header name, and the slot after a CLEAR / INIT / PASTE / DELETE of it while active (pj_note).
   Answers the length to send, or -1: hold. */
static int32_t pj_name_len(uint8_t s1) {
  const volatile uint8_t *t, *h;
  int32_t n;
  if (s1 && pj.raw_slot != s1 && (t = pj_table()) != 0 && t[24 * (s1 - 1)]) {
    h = t + 24 * (s1 - 1) + 8;
    for (n = 0; n < 15 && h[n]; ++n)
      if (h[n] != PJ_NAME[n]) return -1;
    if (n) return n;
  }
  for (n = 0; n < 15 && PJ_NAME[n]; ++n) {}
  return n;
}
static void pj_tick(void) {
  int32_t i, n, same, slot = PJ_ACTIVE;
  uint8_t m[26], s1 = (uint8_t)(slot >= 0 && slot < 128 ? slot + 1 : 0);
  if (pj.raw_slot != s1) pj.raw_slot = 0;   /* the active slot changed since the CLEAR / PASTE / DELETE */
  if (pj.lost != pj.lost_sent) {
    uint32_t n = pj.lost - pj.lost_sent;
    if (!pj_send(PJ_OP_LOST, n < 16383 ? n : 16383, 0)) return;
    pj.lost_sent += n;
    pj.list_on = PJ_LIST_ROUNDS, pj.list_pos = 0;   /* 1052b: the host resyncs from the LIST */
  }
  while (pj.rd != pj.wr) {
    const uint8_t *e = pj.ev[pj.rd % PJ_RING];
    __asm__ volatile("" : : : "memory");
    if (!pj_send(e[0], e[1], e[2])) return;   /* in order: the rest at the next tick */
    pj_note(e, s1);
    pj.rd++;
    pj.n_ev++;
  }
  same = pj.sent_ok && pj.sent_slot == s1 && pj.hellos == st.hellos && st.ticks - pj.last_tick < PJ_EVERY;
  for (i = 0; i < 16 && same; ++i)
    if (PJ_NAME[i] != pj.sent_name[i]) same = 0;
  if (same) {
    pj.hold_on = 0;
    if (pj.list_on) pj_list_step();   /* 1052b: one LIST message a tick, behind the events and the ACTIVE */
    return;
  }
  n = pj_name_len(s1);
  if (n < 0) {   /* the name does not fit the slot (yet): no ACTIVE this tick, at most PJ_HOLD ticks */
    if (!pj.hold_on) pj.hold_on = 1, pj.hold_t0 = st.ticks;
    if (st.ticks - pj.hold_t0 < PJ_HOLD) {
      pj.n_hold++;
      /* the LIST does not wait for a held ACTIVE: a hello's LIST starts and steps as without the hold */
      if (pj.hellos != st.hellos && pj.list_hello != st.hellos)
        pj.list_on = PJ_LIST_ROUNDS, pj.list_pos = 0, pj.list_hello = st.hellos;
      if (pj.list_on) pj_list_step();
      return;
    }
    for (n = 0; n < 15 && PJ_NAME[n]; ++n) {}   /* held long enough: the RAM name to its first NUL, as before */
  }
  if (pj.hellos != st.hellos && pj.list_hello != st.hellos)   /* 1052b: a LIST after each hello's ACTIVE */
    pj.list_on = PJ_LIST_ROUNDS, pj.list_pos = 0, pj.list_hello = st.hellos;   /* (or already started while held) */
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x4b; m[5] = 0x01; m[6] = PJ_OP_ACTIVE;
  m[7] = s1 >> 7; m[8] = s1 & 0x7f;
  for (i = 0; i < n; ++i) m[9 + i] = PJ_NAME[i] & 0x7f;
  m[9 + i] = 0xf7;
  if (!send(m, 10 + i)) return;
  pj.sent_ok = 1; pj.sent_slot = s1; pj.hellos = st.hellos; pj.last_tick = st.ticks;
  pj.hold_on = 0;
  for (i = 0; i < 16; ++i) pj.sent_name[i] = PJ_NAME[i];
  pj.n_act++;
}

/* 1052: the detours (registry; displaced bytes re-emitted as words, as pin_det's). write-slot 0x40034e98 (lib, slot):
   `lea -32(sp),sp; moveq #127,d1` (6 B), its caller's return address at 0(sp); delete 0x40034a54 (lib, slot):
   `move.l d2,-(sp); moveq #-1,d0; move.l 12(sp),d2` (8 B); copy 0x4003502c (lib, slot): `link.w fp,#-28;
   movem.l d2-d3/a2,(sp)` (8 B); (save 0x400b0738: core-ar2's st_proj_save since the core-ar2 port, pj_save its ev_project_save).
   d0 / d1 / a0 / a1 are scratch at a function's entry; the C halves keep the rest. */
__asm__(
    "  .text\n"
    "  .globl pj_write_det, pj_delete_det, pj_copy_det, pj_act_det\n"
    "  .globl kt_save_det, kt_reload_det, kt_all_det\n"
    "  .align 2\n"
    "pj_write_det:\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  move.l 4(%sp),-(%sp)\n"
    "  jsr pj_write\n"
    "  addq.l #8,%sp\n"
    "  .short 0x4fef,0xffe0,0x727f\n"
    "  jmp 0x40034e9e\n"
    "  .align 2\n"
    "pj_delete_det:\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  jsr pj_delete\n"
    "  addq.l #4,%sp\n"
    "  .short 0x2f02,0x70ff,0x242f,0x000c\n"
    "  jmp 0x40034a5c\n"
    "  .align 2\n"
    "pj_copy_det:\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  jsr pj_copy\n"
    "  addq.l #4,%sp\n"
    "  .short 0x4e56,0xffe4,0x48d7,0x040c\n"
    "  jmp 0x40035034\n"
    "  .align 2\n"
    "pj_act_det:\n"                 /* 1052b: the active-slot setter 0x400fa694 (slot): `mvs.b 0x405c8e4d,d1` (6 B) */
    "  move.l 8(%sp),-(%sp)\n"     /* caller: the helper's return address (entry 8(sp)) */
    "  move.l 4(%sp),-(%sp)\n"     /* ret: the setter's return address (entry (sp)) */
    "  move.l 12(%sp),-(%sp)\n"    /* slot (entry 4(sp)) */
    "  jsr pj_activate\n"
    "  lea 12(%sp),%sp\n"
    "  .short 0x7339,0x405c,0x8e4d\n"
    "  jmp 0x400fa69a\n"
    /* 1052d: kit_save 0x400b119c `lea -60(sp),sp; movem.l d2-d7/a2-fp,(sp)` (8 B): the stock function runs (called with
       its 3 arguments and one more copied), then kt_saved(index, the active kit at the entry) */
    "  .align 2\n"
    "kt_save_det:\n"
    "  move.l 0x800067b8,-(%sp)\n"   /* pre (the active kit), above the return address */
    "  lea -16(%sp),%sp\n"
    "  move.l 24(%sp),(%sp)\n"
    "  move.l 28(%sp),4(%sp)\n"
    "  move.l 32(%sp),8(%sp)\n"
    "  move.l 36(%sp),12(%sp)\n"
    "  jsr kt_save_orig\n"
    "  lea 16(%sp),%sp\n"
    "  move.l %d0,-(%sp)\n"          /* (pre at 4, the index at 16) */
    "  move.l 4(%sp),-(%sp)\n"
    "  move.l 20(%sp),-(%sp)\n"
    "  jsr kt_saved\n"
    "  addq.l #8,%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  addq.l #4,%sp\n"
    "  rts\n"
    "kt_save_orig:\n"
    "  .short 0x4fef,0xffc4,0x48d7,0x7cfc\n"
    "  jmp 0x400b11a4\n"
    /* kit_reload 0x400af0d2 `lea -20(sp),sp; movem.l d2-d4/a2-a3,(sp)` (8 B) and the reload of every kit 0x400b131a
       `lea -28(sp),sp; movem.l d2-d4/a2-a5,(sp)` (8 B): the stock function (its argument and one more), then
       kt_reloaded(op) */
    "  .align 2\n"
    "kt_reload_det:\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  jsr kt_reload_orig\n"
    "  addq.l #8,%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  pea 0x42\n"
    "  jsr kt_reloaded\n"
    "  addq.l #4,%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "kt_reload_orig:\n"
    "  .short 0x4fef,0xffec,0x48d7,0x0c1c\n"
    "  jmp 0x400af0da\n"
    "  .align 2\n"
    "kt_all_det:\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  move.l 8(%sp),-(%sp)\n"
    "  jsr kt_all_orig\n"
    "  addq.l #8,%sp\n"
    "  move.l %d0,-(%sp)\n"
    "  pea 0x44\n"
    "  jsr kt_reloaded\n"
    "  addq.l #4,%sp\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n"
    "kt_all_orig:\n"
    "  .short 0x4fef,0xffe4,0x48d7,0x3c1c\n"
    "  jmp 0x400b1322\n"
    );

/* Stock's USB request-queue add (0x40005a00), its append: `movea.l tail,%a1; move.l %a0,tail; move.l %a0,52(%a1)`.
   Stock's port reset (0x40005c3c) clears the queue's head (0x402d7394) and tail (0x402d7390) to 0, and a request the
   USB code appends after that reset, before the next list start (type 2), finds the tail 0 and writes 52(0): the
   strict fault "pc 40005ab6 write page 00000000 first 00000034" of a host brown-out (frz gone). usbq_link appends as
   stock does; with the tail 0 it clears the request's +52 (its ring successor) and starts the list as a type 2 add
   does (head, then tail = the request), then rejoins stock at 0x40005aba. The transfer loop that appended (0x400060d8)
   then walks its old list into the request, ends at the cleared +52 and stores head 0 (0x40006110): the queue idle
   until the host's next list start, as stock's reset leaves it (frz gone-outage). Not in the audio
   interrupt: the USB task's and the USB interrupt's queue only. */
__asm__(
    "  .text\n"
    "  .align 2\n"
    "  .globl usbq_link, usbq_link_null\n"
    "usbq_link:\n"
    "  movea.l 0x402d7390,%a1\n"
    "  tst.l %a1\n"
    "  beq.s usbq_link_null\n"
    "  move.l %a0,0x402d7390\n"
    "  move.l %a0,52(%a1)\n"
    "  jmp 0x40005aba\n"
    "usbq_link_null:\n"
    "  clr.l 52(%a0)\n"
    "  move.l %a0,0x402d7394\n"
    "  move.l %a0,0x402d7390\n"
    "  jmp 0x40005aba\n"
    );

/* ---- sw: the slot read, `slot info` and `slot pull` (the sample offload's first Rytm step; design.md "sw") ---------
 * Read-only, in the UI task. The host (the Sidecar's sample store, core/mod/rytm_slotwire.h) asks with the host
 * command, 5A 01 <op> ..., and every request carries an id (0..127) echoed in its answer:
 *   5A 01 66 <id> <first 1..127> <count 1..16> [<reserved>]    slot info (in any transport state)
 *   5A 01 67 <id> <slot> <offset, frames, 5 x 7 bits> <frames lo7 hi7, 1..256>   slot pull (stopped only)
 * answered
 *   2D 01 66 0 <id> <first> <count> <gen 5> <flags> {<frames 5> <fp 5> <hash 5> <size 5>} x count
 *   2D 01 67 0 <id> <slot> <offset 5> <frames 2> <crc 5> <gen 5> <flags> <the samples, 16-bit little-endian, 7-bit packed>
 *   2D 01 66 <status> <id> / 2D 01 67 <status> <id> <slot>     a NACK: 1 playing or paused (pull), 2 no such slot,
 *                                                              3 range, 4 busy (the slots changed during the info)
 * 5-byte fields are 32 bits, 7 bits a byte, low first. frames: the sample table's length (0: an empty slot, its entry
 * the OFF sample's). fp: CRC-32 (zlib's) of the little-endian byte image's first 4 KB, last 4 KB and 64 windows of 64
 * bytes spread evenly (at (bytes - 64) * k / 63), over the audio data only (the table points at the first sample).
 * hash, size: the slot's stock row {inode, hash, size in bytes, inode} at SW_ROW (the +Drive file's own hash: a cheap
 * change check, not an identity). gen: the load generation, moved whenever the table's pointers and lengths or the
 * rows' hashes and sizes changed since the slot read last looked (a load, a recording, a project change); the host
 * keeps a read (an info and its pulls) only while every answer carries the same gen. flags: bit 0 busy (such a change
 * seen in the last SW_SETTLE ticks: ask again later), bit 1 (info) no fingerprint read: the transport ran during it,
 * every fp is 0. Packing: each group of up to 7 bytes as its low 7 bits, then one byte of their top bits (bit j = byte
 * j's), as the host's pack7. crc: CRC-32 of the unpacked bytes.
 * One request at a time: a newer request replaces one not answered yet (the host waits for its own id). An info
 * reads sample RAM only while the transport is stopped, for SW_TIME a tick at most (wall time: on a busy project the
 * audio interrupt takes most of it), in pieces of 64 bytes, and goes on at the next tick; while playing or paused it
 * reads only the table and the rows, all slots in one tick. Sample RAM is the uncached alias, read a longword a bus
 * read. A pull is one chunk (512 bytes) in one tick. A port drop or the quiet forgets the request.
 * Nothing here runs in the audio interrupt. All of the slot read's state is in `sw`. */
#define SW_TAB      0x41329e70u   /* the sample table, 16 B a slot: +0 the samples (16-bit, big-endian), +8 frames
                                     (re/os data smp_table) */
#define SW_ROW      0x41940cd0u   /* the slots' +Drive rows, 16 B a slot (re/os data smp_rows) */
#define SW_INFOMAX  16
#define SW_CHUNK    256           /* frames in one pull */
#define SW_TIME     264000u       /* TIMER counts (132 MHz: 2 ms) an info reads sample RAM for in one tick, at most */
#define SW_DDR0     0x40000000u   /* the samples must lie in the DDR (256 MB) */
#define SW_DDR1     0x50000000u
#define SW_SETTLE   10u           /* UI ticks (0.5 s) an answer says busy after the slots changed */
/* the answers' offsets in sw.msg, which the writers use (sw_head, sw_pull, sw_info): no other number places a field */
#define SW_HEAD     9             /* every answer: F0 7D 52 54 2D 01 <op> <status> <id> */
#define SW_PULL_CRC 17            /* a pull's crc, after its slot, offset 5, frames 2 */
#define SW_PULL_GEN 22            /* a pull's gen 5 and flags, after its crc */
#define SW_PULLHEAD 28            /* a pull answer before its samples: F0 7D 52 54 2D 01 67 status id, slot, offset 5,
                                     frames 2, crc 5, gen 5, flags */
#define SW_INFOHEAD 17            /* an info answer before its slots: ... id, first, count, gen 5, flags */
#define SW_SLOTN    20            /* an info answer's bytes a slot: frames, fp, hash, size, 5 each */
#define SW_MSG      (SW_PULLHEAD + 2 * SW_CHUNK + (2 * SW_CHUNK + 6) / 7 + 1)   /* the longest answer: a pull's (615) */
_Static_assert(SW_HEAD == 9 && SW_PULL_CRC == SW_HEAD + 1 + 5 + 2 && SW_PULL_GEN == SW_PULL_CRC + 5 &&
               SW_PULLHEAD == SW_PULL_GEN + 5 + 1 && SW_PULLHEAD == 28, "sw's pull answer layout");
_Static_assert(SW_INFOHEAD == SW_HEAD + 1 + 1 + 5 + 1 && SW_INFOHEAD == 17, "sw's info answer layout");
_Static_assert(SW_HEAD + 2 <= SW_MSG, "a NACK (its slot and F7 after the head) fits sw.msg");
_Static_assert(SW_INFOHEAD + SW_SLOTN * SW_INFOMAX + 1 <= SW_MSG, "the longest info answer fits sw.msg");
_Static_assert(SW_MSG + 64 <= 4091, "the longest answer fits the sender's ring with sw_send's margin");
static struct {
  volatile uint32_t req;               /* MIDI task: requests taken (rq / rqn written before it moves) */
  uint8_t rq[12];                      /* the latest request (op first) */
  uint32_t rqn;
  uint32_t seen;                       /* UI task: req as last taken */
  uint32_t op, id, flags, first, count, at;   /* the info under way (op 0: none); at: the next slot of it */
  uint32_t pend;                       /* the answer in msg not sent yet (its length) */
  uint32_t infos, pulls, nacks, playing, sent, busy, drops, bad;   /* answers built (info, pull), NACKs (playing of
                                          them), sent, a send that had to wait, requests replaced, slots refused as
                                          outside the DDR */
  uint32_t bytes;                      /* sample RAM bytes read, in all */
  uint32_t fr[SW_INFOMAX], fp[SW_INFOMAX], hash[SW_INFOMAX], size[SW_INFOMAX];   /* the info's slots so far */
  uint8_t msg[SW_MSG];
  uint32_t k, c;                       /* the info's slot under way: its fingerprint's next piece, its CRC register */
  uint32_t sig, gen, chg, seeded;      /* the slots' signature as last taken, the load generation, st.ticks when it
                                          last moved, the first signature taken */
  uint32_t gen0, busyn;                /* the info's gen at its start; infos refused busy */
  uint32_t tbusy;                      /* (tests, --poke) the next this many sends find no room */
} sw __attribute__((aligned(4)));
_Static_assert(__builtin_offsetof(__typeof__(sw), msg) == 344 && __builtin_offsetof(__typeof__(sw), k) == 960 &&
               __builtin_offsetof(__typeof__(sw), gen) == 972 && __builtin_offsetof(__typeof__(sw), tbusy) == 992,
               "sw's offsets (tools/emu/sw_emu.py SW)");

/* the MIDI task: a well-formed request is kept for the UI task (1); anything else is refused by qp_cmd (0) */
static int32_t sw_cmd(const uint8_t *b, int32_t n) {
  int32_t i;
  if (!(b[0] == 0x66 && (n == 4 || n == 5)) && !(b[0] == 0x67 && n == 10)) return 0;
  for (i = 0; i < n; ++i) sw.rq[i] = b[i];
  sw.rqn = (uint32_t)n;
  __asm__ volatile("" ::: "memory");   /* the request's bytes before the count that publishes it */
  sw.req++;
  return 1;
}

static const uint32_t sw_crct[256] = {   /* CRC-32 (reflected 0xEDB88320), a byte at a time */
  0x00000000u, 0x77073096u, 0xee0e612cu, 0x990951bau, 0x076dc419u, 0x706af48fu, 0xe963a535u, 0x9e6495a3u,
  0x0edb8832u, 0x79dcb8a4u, 0xe0d5e91eu, 0x97d2d988u, 0x09b64c2bu, 0x7eb17cbdu, 0xe7b82d07u, 0x90bf1d91u,
  0x1db71064u, 0x6ab020f2u, 0xf3b97148u, 0x84be41deu, 0x1adad47du, 0x6ddde4ebu, 0xf4d4b551u, 0x83d385c7u,
  0x136c9856u, 0x646ba8c0u, 0xfd62f97au, 0x8a65c9ecu, 0x14015c4fu, 0x63066cd9u, 0xfa0f3d63u, 0x8d080df5u,
  0x3b6e20c8u, 0x4c69105eu, 0xd56041e4u, 0xa2677172u, 0x3c03e4d1u, 0x4b04d447u, 0xd20d85fdu, 0xa50ab56bu,
  0x35b5a8fau, 0x42b2986cu, 0xdbbbc9d6u, 0xacbcf940u, 0x32d86ce3u, 0x45df5c75u, 0xdcd60dcfu, 0xabd13d59u,
  0x26d930acu, 0x51de003au, 0xc8d75180u, 0xbfd06116u, 0x21b4f4b5u, 0x56b3c423u, 0xcfba9599u, 0xb8bda50fu,
  0x2802b89eu, 0x5f058808u, 0xc60cd9b2u, 0xb10be924u, 0x2f6f7c87u, 0x58684c11u, 0xc1611dabu, 0xb6662d3du,
  0x76dc4190u, 0x01db7106u, 0x98d220bcu, 0xefd5102au, 0x71b18589u, 0x06b6b51fu, 0x9fbfe4a5u, 0xe8b8d433u,
  0x7807c9a2u, 0x0f00f934u, 0x9609a88eu, 0xe10e9818u, 0x7f6a0dbbu, 0x086d3d2du, 0x91646c97u, 0xe6635c01u,
  0x6b6b51f4u, 0x1c6c6162u, 0x856530d8u, 0xf262004eu, 0x6c0695edu, 0x1b01a57bu, 0x8208f4c1u, 0xf50fc457u,
  0x65b0d9c6u, 0x12b7e950u, 0x8bbeb8eau, 0xfcb9887cu, 0x62dd1ddfu, 0x15da2d49u, 0x8cd37cf3u, 0xfbd44c65u,
  0x4db26158u, 0x3ab551ceu, 0xa3bc0074u, 0xd4bb30e2u, 0x4adfa541u, 0x3dd895d7u, 0xa4d1c46du, 0xd3d6f4fbu,
  0x4369e96au, 0x346ed9fcu, 0xad678846u, 0xda60b8d0u, 0x44042d73u, 0x33031de5u, 0xaa0a4c5fu, 0xdd0d7cc9u,
  0x5005713cu, 0x270241aau, 0xbe0b1010u, 0xc90c2086u, 0x5768b525u, 0x206f85b3u, 0xb966d409u, 0xce61e49fu,
  0x5edef90eu, 0x29d9c998u, 0xb0d09822u, 0xc7d7a8b4u, 0x59b33d17u, 0x2eb40d81u, 0xb7bd5c3bu, 0xc0ba6cadu,
  0xedb88320u, 0x9abfb3b6u, 0x03b6e20cu, 0x74b1d29au, 0xead54739u, 0x9dd277afu, 0x04db2615u, 0x73dc1683u,
  0xe3630b12u, 0x94643b84u, 0x0d6d6a3eu, 0x7a6a5aa8u, 0xe40ecf0bu, 0x9309ff9du, 0x0a00ae27u, 0x7d079eb1u,
  0xf00f9344u, 0x8708a3d2u, 0x1e01f268u, 0x6906c2feu, 0xf762575du, 0x806567cbu, 0x196c3671u, 0x6e6b06e7u,
  0xfed41b76u, 0x89d32be0u, 0x10da7a5au, 0x67dd4accu, 0xf9b9df6fu, 0x8ebeeff9u, 0x17b7be43u, 0x60b08ed5u,
  0xd6d6a3e8u, 0xa1d1937eu, 0x38d8c2c4u, 0x4fdff252u, 0xd1bb67f1u, 0xa6bc5767u, 0x3fb506ddu, 0x48b2364bu,
  0xd80d2bdau, 0xaf0a1b4cu, 0x36034af6u, 0x41047a60u, 0xdf60efc3u, 0xa867df55u, 0x316e8eefu, 0x4669be79u,
  0xcb61b38cu, 0xbc66831au, 0x256fd2a0u, 0x5268e236u, 0xcc0c7795u, 0xbb0b4703u, 0x220216b9u, 0x5505262fu,
  0xc5ba3bbeu, 0xb2bd0b28u, 0x2bb45a92u, 0x5cb36a04u, 0xc2d7ffa7u, 0xb5d0cf31u, 0x2cd99e8bu, 0x5bdeae1du,
  0x9b64c2b0u, 0xec63f226u, 0x756aa39cu, 0x026d930au, 0x9c0906a9u, 0xeb0e363fu, 0x72076785u, 0x05005713u,
  0x95bf4a82u, 0xe2b87a14u, 0x7bb12baeu, 0x0cb61b38u, 0x92d28e9bu, 0xe5d5be0du, 0x7cdcefb7u, 0x0bdbdf21u,
  0x86d3d2d4u, 0xf1d4e242u, 0x68ddb3f8u, 0x1fda836eu, 0x81be16cdu, 0xf6b9265bu, 0x6fb077e1u, 0x18b74777u,
  0x88085ae6u, 0xff0f6a70u, 0x66063bcau, 0x11010b5cu, 0x8f659effu, 0xf862ae69u, 0x616bffd3u, 0x166ccf45u,
  0xa00ae278u, 0xd70dd2eeu, 0x4e048354u, 0x3903b3c2u, 0xa7672661u, 0xd06016f7u, 0x4969474du, 0x3e6e77dbu,
  0xaed16a4au, 0xd9d65adcu, 0x40df0b66u, 0x37d83bf0u, 0xa9bcae53u, 0xdebb9ec5u, 0x47b2cf7fu, 0x30b5ffe9u,
  0xbdbdf21cu, 0xcabac28au, 0x53b39330u, 0x24b4a3a6u, 0xbad03605u, 0xcdd70693u, 0x54de5729u, 0x23d967bfu,
  0xb3667a2eu, 0xc4614ab8u, 0x5d681b02u, 0x2a6f2b94u, 0xb40bbe37u, 0xc30c8ea1u, 0x5a05df1bu, 0x2d02ef8du};
#define SW_CRC1(c, v) ((c) = ((c) >> 8) ^ sw_crct[((c) ^ (v)) & 0xffu])
/* the CRC register (zlib's, before its final inversion) over n bytes of the little-endian image of the 16-bit
   big-endian samples at pcm, from byte off: little-endian byte i is the byte at pcm + (i ^ 1). Sample RAM is read
   through the uncached alias: one bus read a longword (an aligned big-endian b0 b1 b2 b3 is image bytes b1 b0 b3 b2),
   bytes only at the ends. */
static uint32_t sw_crc(uint32_t c, const volatile uint8_t *pcm, uint32_t off, uint32_t n) {
  while (n && ((uint32_t)(pcm + off) & 3u)) { SW_CRC1(c, pcm[off ^ 1u]); off++; n--; }
  for (; n >= 4; off += 4, n -= 4) {
    uint32_t w = *(const volatile uint32_t *)(pcm + off);
    SW_CRC1(c, w >> 16); SW_CRC1(c, w >> 24); SW_CRC1(c, w); SW_CRC1(c, w >> 8);
  }
  while (n--) { SW_CRC1(c, pcm[off ^ 1u]); off++; }
  return c;
}
static uint8_t *sw_w(uint8_t *p, uint32_t v) {   /* 32 bits as 5 x 7, low first */
  int32_t i;
  for (i = 0; i < 5; ++i) { *p++ = (uint8_t)(v & 0x7f); v >>= 7; }
  return p;
}
static uint32_t sw_r(const uint8_t *p) {
  return (uint32_t)p[0] | (uint32_t)p[1] << 7 | (uint32_t)p[2] << 14 | (uint32_t)p[3] << 21 | (uint32_t)(p[4] & 15) << 28;
}
/* a slot's samples and frames (0: empty, the OFF sample's entry, or outside the DDR) */
static const volatile uint8_t *sw_slot(uint32_t slot, uint32_t *frames) {
  const volatile uint32_t *e = (const volatile uint32_t *)(SW_TAB + 16u * slot);
  uint32_t a = e[0], n = e[2];
  *frames = 0;
  if (a == ((const volatile uint32_t *)SW_TAB)[0] || !n) return 0;
  if ((a & 1u) || a < SW_DDR0 || n > (SW_DDR1 - SW_DDR0) / 2u || a > SW_DDR1 - 2u * n) { sw.bad++; return 0; }
  *frames = n;
  return (const volatile uint8_t *)a;
}
/* the fingerprint (as the host's slotwire::fingerprint): the first and the last 4 KB in pieces of 64 bytes, then the
   64 windows; from piece sw.k on with the CRC register sw.c, until it is done (1) or the tick's reading time since t0
   is up after a piece (0: the rest at the next tick) */
static int32_t sw_fp(const volatile uint8_t *pcm, uint32_t frames, uint32_t t0) {
  uint32_t bytes = frames * 2u, edge = bytes < 4096u ? bytes : 4096u, win = bytes < 64u ? bytes : 64u;
  uint32_t e = (edge + 63u) / 64u, q = (bytes - win) / 63u, r = (bytes - win) % 63u, off, n, k;
  while (sw.k < 2u * e + 64u) {
    if (sw.k < 2u * e) {
      k = sw.k < e ? sw.k : sw.k - e;
      off = (sw.k < e ? 0 : bytes - edge) + 64u * k;
      n = edge - 64u * k < 64u ? edge - 64u * k : 64u;
    } else {
      k = sw.k - 2u * e;
      off = q * k + r * k / 63u;      /* = (bytes - win) * k / 63, no overflow */
      n = win;
    }
    sw.c = sw_crc(sw.c, pcm, off, n);
    sw.bytes += n;
    sw.k++;
    if (TIMER - t0 >= SW_TIME && sw.k < 2u * e + 64u) return 0;
  }
  return 1;
}
/* the words a load, a recording or a project change rewrites: each slot's pointer and length, its row's hash and size,
   508 words in slot order. Each word is mixed in by a multiply and a shift, so a word's place counts: contents swapped
   between any two slots or reordered move it (a rotate-xor came back to the same value every 8 slots). About 4700
   instructions a call (37 a slot in its loop; the rotate-xor's 30, about 3800), measured with the audio interrupts that
   land in it at 336 us a call on the idle base and 633 us on project A stopped, the longest 1.3 ms (tools/emu/sw_emu.py
   cost); called when a request is taken, when an info's slots are all read (at a tick that read no sample RAM) and
   after a pull's read: twice a UI tick at most (an info taken and answered in one tick: playing, or no slot with
   samples), twice an info */
#define SW_MIX(h, v) ((h) = ((h) ^ (v)) * 0x9e3779b1u, (h) ^= (h) >> 16)
static uint32_t sw_sig(void) __attribute__((noinline));
static uint32_t sw_sig(void) {
  const volatile uint32_t *t = (const volatile uint32_t *)(SW_TAB + 16u), *w = (const volatile uint32_t *)(SW_ROW + 16u);
  uint32_t h = 0x811c9dc5u, i;
  for (i = 1; i < 128; ++i, t += 4, w += 4) {
    SW_MIX(h, t[0]); SW_MIX(h, t[2]); SW_MIX(h, w[1]); SW_MIX(h, w[2]);
  }
  return h;
}
/* the load generation now: moved (and busy for SW_SETTLE ticks) when the signature differs from the one last taken */
static void sw_gen(void) {
  uint32_t h = sw_sig();
  if (!sw.seeded) { sw.seeded = 1; sw.sig = h; sw.gen = 1; sw.chg = st.ticks - SW_SETTLE; return; }
  if (h != sw.sig) { sw.sig = h; sw.gen++; sw.chg = st.ticks; }
}
static uint8_t *sw_genf(uint8_t *p, uint32_t f) {   /* <gen 5> <flags>: busy is bit 0 */
  p = sw_w(p, sw.gen);
  *p++ = (uint8_t)(f | (st.ticks - sw.chg < SW_SETTLE ? 1u : 0u));
  return p;
}
static void sw_head(uint32_t op, uint32_t status, uint32_t id) {
  uint8_t *m = sw.msg;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01;
  m[6] = (uint8_t)op; m[7] = (uint8_t)status; m[8] = (uint8_t)id;
}
static void sw_nack(uint32_t op, uint32_t status, uint32_t id, uint32_t slot) {
  sw_head(op, status, id);
  sw.msg[SW_HEAD] = (uint8_t)slot;
  sw.msg[op == 0x67 ? SW_HEAD + 1 : SW_HEAD] = 0xf7;
  sw.pend = op == 0x67 ? SW_HEAD + 2 : SW_HEAD + 1;
  sw.op = 0;
  sw.nacks++;
  if (status == 1) sw.playing++;
}
/* one pull, built now (the caller checked the transport) */
static void sw_pull(uint32_t id, uint32_t slot, uint32_t off, uint32_t n) {
  const volatile uint8_t *pcm;
  uint32_t frames = 0, c = 0xffffffffu, i, j, g;
  uint8_t *p, top;
  pcm = slot >= 1 && slot <= 127 ? sw_slot(slot, &frames) : 0;
  if (!pcm) { sw_nack(0x67, 2, id, slot); return; }
  if (n < 1 || n > SW_CHUNK || off >= frames || n > frames - off) { sw_nack(0x67, 3, id, slot); return; }
  sw_head(0x67, 0, id);
  p = sw.msg + SW_HEAD;
  *p++ = (uint8_t)slot;
  p = sw_w(p, off);
  *p++ = (uint8_t)(n & 0x7f); *p++ = (uint8_t)(n >> 7);
  p += SW_PULLHEAD - SW_PULL_CRC;      /* p is at SW_PULL_CRC: the CRC, gen and flags (SW_PULL_GEN), below */
  pcm += 2u * off;
  for (i = 0; i < 2u * n; i += 7) {    /* the packed bytes and their CRC */
    g = 2u * n - i < 7 ? 2u * n - i : 7;
    top = 0;
    for (j = 0; j < g; ++j) {
      uint8_t v = pcm[(i + j) ^ 1u];
      SW_CRC1(c, v);
      *p++ = v & 0x7f;
      top |= (uint8_t)((v >> 7) << j);
    }
    *p++ = top;
  }
  sw_w(sw.msg + SW_PULL_CRC, c ^ 0xffffffffu);
  sw_gen();                            /* after the read: a change during it moves gen in this answer */
  sw_genf(sw.msg + SW_PULL_GEN, 0);
  *p++ = 0xf7;
  sw.pend = (uint32_t)(p - sw.msg);
  sw.bytes += 2u * n;
  sw.pulls++;
}
/* the info under way: the slots read (their fingerprints while stopped, up to SW_TIME a tick); the answer built when
   all are, or refused busy when the slots changed since the info began. The signature is taken once all are read, in
   a tick that read no sample RAM (the next one, if this one did: the reading's 2 ms, the signature and the send never
   add up in one tick), not on the ticks between: a change on any of them is still there then (gen counts up, never
   back), so gen0 against the gen now refuses it. Only a change undone before that tick (every table and row word back
   as it was) goes unseen; a slot read in between may then show the passing state, which the host's closing info (a
   later read) does not */
static void sw_info(uint32_t t0, uint32_t play) {
  uint32_t i, rd = 0;
  uint8_t *p;
  if (play) sw.flags |= 2;             /* the transport ran: no fingerprint in this answer */
  while (sw.at < sw.count) {
    uint32_t s = sw.first + sw.at, fr;
    const volatile uint8_t *pcm = sw_slot(s, &fr);
    if (sw.flags & 2) pcm = 0;
    if (pcm && sw.k == 0 && sw.at && TIMER - t0 >= SW_TIME) break;   /* the next slot at the next tick */
    if (pcm) rd = 1;
    if (pcm && !sw_fp(pcm, fr, t0)) break;                            /* this one's rest at the next tick */
    sw.fr[sw.at] = fr;
    sw.fp[sw.at] = pcm ? sw.c ^ 0xffffffffu : 0;
    sw.hash[sw.at] = ((const volatile uint32_t *)(SW_ROW + 16u * s))[1];
    sw.size[sw.at] = ((const volatile uint32_t *)(SW_ROW + 16u * s))[2];
    sw.at++; sw.k = 0; sw.c = 0xffffffffu;
  }
  if (sw.at < sw.count || rd) return;   /* the signature and the answer at a tick that read no sample RAM */
  sw_gen();
  if (sw.gen != sw.gen0) { sw_nack(0x66, 4, sw.id, 0); sw.busyn++; return; }   /* old and new slots mixed */
  sw_head(0x66, 0, sw.id);
  p = sw.msg + SW_HEAD;
  *p++ = (uint8_t)sw.first; *p++ = (uint8_t)sw.count;
  p = sw_genf(p, sw.flags & 2);
  for (i = 0; i < sw.count; ++i) {
    p = sw_w(p, sw.fr[i]); p = sw_w(p, sw.flags & 2 ? 0 : sw.fp[i]); p = sw_w(p, sw.hash[i]); p = sw_w(p, sw.size[i]);
  }
  *p++ = 0xf7;
  sw.pend = (uint32_t)(p - sw.msg);
  sw.op = 0;
  sw.infos++;
}
/* the answer's sender: send_any's tests, with room for the whole message in the ring */
static int32_t sw_send(const uint8_t *m, int32_t n) {
  if (sw.tbusy) { sw.tbusy--; return 0; }
  if (PORT_STATE != 1 || rui_quiet || TX_SYSEX) return 0;
  if (!MUTEX_TRY(MIDI_MUTEX)) return 0;
  if (TX_SYSEX || TX_LEVEL + n + 64 > 4091 || !usb_free(4)) { MUTEX_GIVE(MIDI_MUTEX); return 0; }
  MIDI_SEND(n, m);
  MUTEX_GIVE(MIDI_MUTEX);
  return 1;
}
/* the UI task, every tick: the newest request, the info under way, the answer */
static void sw_tick(void) {
  uint32_t g = sw.req, n, i, play, t0 = TIMER;
  uint8_t r[12];
  if (!(st.init && PORT_STATE == 1 && st.hellos && !rui_quiet)) {   /* no host: nothing kept for a later one */
    sw.seen = g; sw.op = 0; sw.pend = 0;
    return;
  }
  play = SQ_PLAY != 0;                 /* playing or paused: pulls refused, infos without fingerprints */
  if (g != sw.seen) {
    __asm__ volatile("" ::: "memory");
    n = sw.rqn;
    for (i = 0; i < n && i < 12; ++i) r[i] = sw.rq[i];
    __asm__ volatile("" ::: "memory");
    if (sw.req != g) return;           /* another came while it was copied: the newest, next tick */
    sw.seen = g;
    if (sw.op || sw.pend) sw.drops++;  /* the one not answered yet is replaced */
    sw.op = 0; sw.pend = 0;
    if (r[0] == 0x66) {
      if (r[2] < 1 || r[3] < 1 || r[3] > SW_INFOMAX || r[2] + r[3] > 128) sw_nack(0x66, 2, r[1], 0);
      else {
        sw.op = 0x66; sw.id = r[1]; sw.first = r[2]; sw.count = r[3]; sw.flags = 0; sw.at = 0;
        sw.k = 0; sw.c = 0xffffffffu;
        sw_gen(); sw.gen0 = sw.gen;
      }
    } else if (play) {
      sw_nack(0x67, 1, r[1], r[2]);
    } else {
      sw_pull(r[1], r[2], sw_r(r + 3), (uint32_t)r[8] | (uint32_t)r[9] << 7);
    }
  }
  if (sw.op == 0x66) sw_info(t0, play);
  if (sw.pend) {
    if (play && sw.msg[SW_HEAD - 3] == 0x67 && sw.msg[SW_HEAD - 2] == 0)   /* a pull built while stopped, not out before
                                                                              PLAY: refused */
      sw_nack(0x67, 1, sw.msg[SW_HEAD - 1], sw.msg[SW_HEAD]);
    if (sw_send(sw.msg, (int32_t)sw.pend)) { sw.pend = 0; sw.sent++; }
    else sw.busy++;
  }
}

/* ---- fxg: the FX gate (design.md "fxg"; the wire: docs/HELLO-OPS.md "The FX gate"). With FX OFFLOAD in mode 1 the audio
 * interrupt skips the Rytm's own send FX, the FX pre-block and the FX block, at their four call sites: the jsr operands
 * (registry, 0026's [params] fxgate) point at fxg_pre and fxg_stage (the end of this file), which tail-jump to stock's
 * routine while the gate is open, so the caller's frame, its argument and its return are untouched. The UI task writes
 * `want` (fxo_tick, every tick: ok and mode 1), the interrupt `state` (only fxg_pre, which runs first in every block on both
 * paths: one decision a block). An opening runs the flush: the Rytm's FX again with their outputs zeroed, at least
 * FXG_FLUSH_MIN blocks, then until the delay's offset held still SETTLE blocks, at most 2 x FXG_FLUSH_MIN. Offsets:
 * tools/emu/fxg_emu.py FXG (normative). */
#define FXG_FLUSH_MIN 3000            /* audio blocks (2.0 s): the shortest flush; the cap is twice it */
#define FXG_SETTLE    16              /* blocks the delay's offset holds still before the flush may end */
#define FXG_STR_(x) #x
#define FXG_STR(x) FXG_STR_(x)
static struct {
  volatile uint8_t want;               /* UI task: 1 asks the interrupt to close the gate */
  volatile uint8_t state;              /* the interrupt: 0 open, 1 closed, 2 flushing */
  volatile uint8_t done;               /* the interrupt: the flush may end */
  volatile uint8_t cleared;            /* the interrupt: 0 at a close, 1 once both FX outputs are zeroed */
  volatile uint8_t ok;                 /* the boot self-check: the four sites call the wrappers */
  uint8_t pad_[3];
  volatile uint32_t flush, run, e1c4, still;   /* the flush: blocks left of the minimum, blocks flushed, the delay's read offset, blocks it held */
  volatile uint32_t closes, opens, settled, capped, qplay, mismatch;   /* the state answer's counters 7..12, in its order */
} fxg __attribute__((aligned(4), used));
_Static_assert(__builtin_offsetof(__typeof__(fxg), state) == 1 && __builtin_offsetof(__typeof__(fxg), ok) == 4 &&
               __builtin_offsetof(__typeof__(fxg), flush) == 8 && __builtin_offsetof(__typeof__(fxg), run) == 12 &&
               __builtin_offsetof(__typeof__(fxg), still) == 20 && __builtin_offsetof(__typeof__(fxg), closes) == 24 &&
               __builtin_offsetof(__typeof__(fxg), mismatch) == 44 && sizeof fxg == 48,
               "fxg's offsets (tools/emu/fxg_emu.py FXG)");
/* ---- x5: the gated slot (design.md "x5"). Audio work that FX OFFLOAD pays for runs in
 * fxg_stage's closed path only: in a block whose FX block the gate skipped, never in a flush block and never with the gate
 * open, so it can never overlap the Rytm's own FX (one decision a block, fxg_pre's). Today the slot holds only a stand-in
 * for the budget test (tools/emu/fxg_emu.py budget, x5gate): `spin` loop turns a closed block, counted in `ran`. `spin` is 0
 * in every build and no message sets it (only the emulator pokes it), so a shipped build tests it and goes on. Offsets:
 * tools/emu/fxg_emu.py X5. */
static struct {
  volatile uint32_t spin;              /* the stand-in's loop turns a closed block (0: none) */
  volatile uint32_t ran;               /* the interrupt: closed blocks the stand-in ran in */
} x5 __attribute__((aligned(4), used));
_Static_assert(__builtin_offsetof(__typeof__(x5), ran) == 4 && sizeof x5 == 8, "x5's offsets (tools/emu/fxg_emu.py X5)");
/* the hello's caps3 bit 4: the gate passed its boot self-check */
static uint32_t fxg_caps3(void) {
  return fxg.ok ? 16u : 0u;
}
/* ---- fxl: the self-clear (design.md "fxg"; HELLO-OPS "The FX gate"). On a build with the gate, while the mode is 1, the UI
 * tick counts `silent`, the ticks since the host's last FX request (a well-formed 5A 01 6D, which fxo_cmd counts in `req`; no
 * other host message feeds it), in every port state; at FXG_HOST_TICKS rui_offs clears the mode. Apart from fxg, so no
 * offset of fxg moves. Offsets: tools/emu/fxg_emu.py FXL. */
#define FXG_HOST_TICKS 200u          /* UI ticks (10 s): the self-clear (the value of QUIET_TICKS, its own name) */
static struct {
  volatile uint32_t req;               /* MIDI task (fxo_cmd): well-formed FX requests */
  uint32_t reqn;                       /* UI task: req as last seen */
  uint32_t silent;                     /* UI task: ticks since that request, counted while the mode is 1 */
  uint32_t dropclears, silentclears;   /* UI task: self-clears with the port down, with it up */
} fxl __attribute__((aligned(4), used));
_Static_assert(__builtin_offsetof(__typeof__(fxl), reqn) == 4 && __builtin_offsetof(__typeof__(fxl), silent) == 8 &&
               __builtin_offsetof(__typeof__(fxl), silentclears) == 16 && sizeof fxl == 20, "fxl's offsets (tools/emu/fxg_emu.py FXL)");

/* ---- fxo: the FX report (FX OFFLOAD). While the mode is on, the UI task reports the words the stock send FX read, so a
 * host can run the delay and the reverb itself; nothing in the audio interrupt: it reads memory and sends a message.
 *   5A 01 6D <mode>   0 off, 1 on, 2 report only (with the gate: fxg), 4 state. Accepted while the transport is stopped (on
 *                     and off); 4 at any time; with the gate 0 at any time, 2 at any time from mode 1 (only a close needs
 *                     the transport stopped). Answered 2D 01 6D (below); a malformed request (not 2 bytes, another mode,
 *                     2 without the gate) 2D 01 10 6D 01, a refused one while the transport plays or is paused 2D 01 10
 *                     6D 02 (the mode unchanged, counted). One answer a UI tick: requests within a tick, behind an owed
 *                     answer or behind a waiting re-hello fold, the latest switch applied (a 4 cancels none).
 *   2D 01 6D <st 0> <mode> <gate 0> {<counter: 3 x 7 bits, high first>} x 6   29 bytes. st and gate are reserved
 *                     (0). Counters, appended only, never reordered: ons, offs, refused while playing, quiet clears,
 *                     reports sent, reports deferred. With the gate: 47 bytes, gate = fxg.state, then fxg's six
 *                     counters (closes, opens, settled, capped, self-clears while playing, mismatches); counter 4
 *                     counts every self-clear.
 *   2D 01 6E <ver 1> <seq> <flags> <tempo 3 x 7 bits> {<word: hi lo>} x 18 <level: hi lo> {<DEL, REV, PAN: hi lo each>} x 12
 *                     124 bytes with the framing. A word w is sent as hi = w >> 8 & 0x7f, lo = w >> 1 & 0x7f (bit 0, a fine bit the
 *                     stage reads too, is not carried; bit 15 is never set: the words are clamped to 0..0x7fff). seq: reports sent, mod 128 (a deferred report moves
 *                     nothing). flags: bit 0 the transport plays or is paused, bit 1 reserved (0), bits 2..6 0. tempo:
 *                     SQ_TEMPO, 1/120 BPM. The 18 words are the FX track's words 9..26 (TIM, X, WID, FDB, DHPF, DLPF, DREV,
 *                     DVOL, DOV, DROUTE, PRE, RDEC, RFRQ, GAI, RHPF, RLPF, RVOL, RROUTE), the level the FX track's LEV
 *                     (0x8000f7a4, effective-word index 24: the stage multiplies it into both returns), then each voice
 *                     track's words 40 (DEL), 41 (REV) and 38 (PAN). Playing or paused they are read from the effective
 *                     words (PMO_EFF, g = 26 + 42 t + w): what the stage reads (its loads are 0x8000fbaa..fbcc and
 *                     0x8000f7a4), with the p-locks, LFOs, scene, PERF and pm offsets in. A report may mix two audio
 *                     blocks' words (the interrupt can write between two loads): at most one block apart. While the
 *                     transport is stopped they are read from the live kit instead (FXO_LIVE: the active kit's FX track
 *                     at + 1866, a voice track at + 62 + 152 t, the level at + 40): the array keeps the old kit's words
 *                     after a LOAD KIT or a pattern on another kit until the FX track's first trig, the live kit has
 *                     the new ones at once, and a knob turn or CC reaches both. Stopped, the live offsets are added
 *                     (the stopped offsets): a word is the kit's word + (effective word - the smoother's state >> 16, PMO_STATE: what
 *                     stage A follows; +/- 1 is rounding, no offset): the PERF, LFO, route and pm offsets; a word under
 *                     an engaged scene lock (PMO_SCN_ON, its g in PMO_SCN_G) is the effective word itself (stage D
 *                     replaces it); the level is the kit's. Clamped to 0..0x7fff. An LFO on a word makes a report each
 *                     UI tick while stopped too. Known limits: a pm override (or morph) is exact only once the track
 *                     trigged since the kit load; an offset that saturated the old kit's word is not recovered. A
 *                     later field is appended after the tracks; a host reads the bytes it knows (at least 116 data
 *                     bytes).
 * Sent when anything differs from the last one sent and at least once every FXO_BEAT ticks (1 s), at most one a tick, after
 * the slot read's answer, with the lowest ring ceiling of the senders (FXO_CEIL): with the ring busy it is deferred
 * (counted), never queued: the next tick builds a fresh one from the live words. Nothing is built while the port is down,
 * before the hello is out, or while quiet. The mode is RAM (.bss): off after every boot, kept through a port drop and a
 * project load, cleared by a quiet (the port came up and no host message has come on it for 10 s: rui_quiet is 1 then; a
 * port that is down reads 2, which must not clear it) and by power off. A host that spoke once since the port came up and
 * then died with the port still up is not quiet: the mode stays on and the reports go on (once a second at least) until the
 * port drops or the unit is powered off; with the gate, mode 1 clears itself 10 s after the host's last FX request in any
 * port state (rui_offs, fxl). The first report after an ON and after every hello is a full one. */
#define FXO_NFX     18             /* the FX words 9..26 */
#define FXO_NW      55             /* the words in a report: 18 FX, the level, 12 x (DEL, REV, PAN) */
#define FXO_MSG     124
#define FXO_BEAT    20u            /* UI ticks between two reports of nothing new */
#define FXO_CEIL    2264           /* the ring level a report may bring to (the others' 3800 / 4091 stay free for them) */
#define FXO_G(t, w) (26 + 42 * (t) + (w))   /* PMO_EFF's index of track t's word w; the level is index 24 */
static const uint8_t fxo_tw[3] = {40, 41, 38};   /* a voice track's words in the report: DEL, REV, PAN */
/* the live kit, read while the transport is stopped: kit k at FXO_LIVE + 2531 k [measured, mods 0025]; the FX track's word w
   at + 1866 + 2 w, a voice track t's at + 62 + 152 t + 2 w, the FX level (the word the stage multiplies into both returns) at
   + 40. 16-bit big-endian words at odd addresses: read as two bytes. */
#define FXO_LIVE    ((const volatile uint8_t *)0x412558e3u)
#define FXO_LK_FX   1866u
#define FXO_LK_LEV  40u
static uint32_t fxo_kw(const volatile uint8_t *a) { return (uint32_t)a[0] << 8 | a[1]; }
static struct {
  volatile uint32_t req;               /* MIDI task: requests taken (cmd is written before it moves) */
  volatile uint32_t cmd;               /* MIDI task: the latest switch, its count << 8 | its mode (one word: a 4 leaves it) */
  uint32_t seen;                       /* UI task: req as last taken */
  uint32_t mode;                       /* 0 off, 1 on: written by the UI task only */
  uint32_t owe;                        /* an answer owed: 0 none, 1 the state, 2 the refusal "playing" */
  uint32_t hellos;                     /* st.hellos as last seen: a new hello makes the next report a full one */
  uint32_t ons, offs, refused, qclears, sent, deferred;   /* the state's counters, in its order */
  uint32_t seq;                        /* the next report's sequence (reports sent) */
  uint32_t last;                       /* st.ticks when the last report went out */
  uint32_t tbusy;                      /* (tests, --poke) the next this many report sends find no room */
  uint32_t valid;                      /* sh / flags / tempo hold the last report sent */
  uint32_t flags, tempo;               /* the last report's */
  uint16_t sh[FXO_NW];                 /* its words, masked */
  uint8_t msg[FXO_MSG];
  uint16_t pad_;                       /* (the time's words on a 4-byte boundary: 308) */
  uint32_t t_sum, t_max, t_calls;      /* fxo_tick's own time, TIMER counts: the calls no audio block ran inside (sum, longest, how many) */
  uint32_t t_all, t_maxall;            /* and every call (how many, longest: an audio block inside it counts) */
  uint32_t cseen;                      /* UI task: cmd's count as last taken */
} fxo __attribute__((aligned(4)));
_Static_assert(__builtin_offsetof(__typeof__(fxo), mode) == 12 && __builtin_offsetof(__typeof__(fxo), ons) == 24 &&
               __builtin_offsetof(__typeof__(fxo), deferred) == 44 && __builtin_offsetof(__typeof__(fxo), tbusy) == 56 &&
               __builtin_offsetof(__typeof__(fxo), valid) == 60 &&
               __builtin_offsetof(__typeof__(fxo), t_sum) == 308 && __builtin_offsetof(__typeof__(fxo), t_maxall) == 324 &&
               __builtin_offsetof(__typeof__(fxo), cseen) == 328,
               "fxo's offsets (tools/emu/fxo_emu.py FXO)");

/* the MIDI task: a well-formed request is kept for the UI task (1); anything else is refused by qp_cmd (0). A switch (0, 1,
   2) goes into cmd with its own count, so a state ask after it in the same fold cancels nothing */
static int32_t fxo_cmd(const uint8_t *b, int32_t n) {
  if (n != 2 || (b[1] > 2 && b[1] != 4) || (b[1] == 2 && !fxg.ok)) return 0;
  if (b[1] != 4) fxo.cmd = ((fxo.cmd >> 8) + 1) << 8 | b[1];
  __asm__ volatile("" ::: "memory");
  fxo.req++;
  fxl.req++;                           /* fxl: the self-clear's feed (only here) */
  return 1;
}

/* the report's sender: the ceiling is the lowest of all senders'; busy ring, port down or a stock dump under way: no */
static int32_t fxo_send(const uint8_t *m, int32_t n) {
  if (fxo.tbusy) { fxo.tbusy--; return 0; }
  if (PORT_STATE != 1 || rui_quiet || TX_SYSEX) return 0;
  if (!MUTEX_TRY(MIDI_MUTEX)) return 0;
  if (TX_SYSEX || TX_LEVEL + n > FXO_CEIL || !usb_free(4)) { MUTEX_GIVE(MIDI_MUTEX); return 0; }
  MIDI_SEND(n, m);
  MUTEX_GIVE(MIDI_MUTEX);
  return 1;
}
static uint8_t *fxo_c21(uint8_t *p, uint32_t c) {
  *p++ = (uint8_t)(c >> 14 & 0x7f); *p++ = (uint8_t)(c >> 7 & 0x7f); *p++ = (uint8_t)(c & 0x7f);
  return p;
}
/* the owed answer: the state, or the refusal (the transport plays). Built when it goes: the mode and the gate as they are
   now. With the gate: its state (as the interrupt last set it) and its six counters after the FX report's */
static int32_t fxo_answer(void) {
  uint8_t m[47], *p = m;
  uint32_t i;
  *p++ = 0xf0; *p++ = 0x7d; *p++ = 0x52; *p++ = 0x54; *p++ = 0x2d; *p++ = 0x01;
  if (fxo.owe == 2) {
    *p++ = 0x10; *p++ = 0x6d; *p++ = 2;
  } else {
    *p++ = 0x6d; *p++ = 0; *p++ = (uint8_t)fxo.mode; *p++ = fxg.ok ? fxg.state : 0;
    for (i = 0; i < 6; ++i) p = fxo_c21(p, (&fxo.ons)[i]);
    if (fxg.ok)
      for (i = 0; i < 6; ++i) p = fxo_c21(p, (&fxg.closes)[i]);
  }
  *p++ = 0xf7;
  return lm_send(m, (int32_t)(p - m));
}
/* the stopped report's offset of word g (report index i, kit word v): eff - state >> 16 of one audio block. The state is read
   again: if it moved (an audio block between the loads, a glide), the offset that keeps the word at its last report's value
   this tick (no retry; the next tick sends it; before a first report: 0). Its own function (noinline), called only stopped
   with the report on, so fxo_tick's code with the report off is the same as before the re-read */
static int32_t fxo_off(uint32_t g, uint32_t i, int32_t v) __attribute__((noinline));
static int32_t fxo_off(uint32_t g, uint32_t i, int32_t v) {
  uint32_t s0 = PMO_STATE[g], e0 = PMO_EFF[g];
  if (PMO_STATE[g] != s0) return fxo.valid ? (int32_t)fxo.sh[i] - v : 0;
  return (int32_t)e0 - (int32_t)(s0 >> 16);
}
static void fxo_build(void) __attribute__((noinline));
static void fxo_run(void) {
  uint32_t g = fxo.req, c, t;
  if (!(st.init && PORT_STATE == 1 && st.hello_n && st.hellos && !rui_quiet)) {
    fxo.seen = g; fxo.cseen = fxo.cmd >> 8; fxo.owe = 0;   /* no host, or no hello out yet: a request is not kept for a later link */
    return;
  }
  if (st.pend_hello) return;           /* a re-hello is stuck (the ring did not take it): a request waits, answered behind it */
  if (fxo.hellos != st.hellos) { fxo.hellos = st.hellos; fxo.valid = 0; }
  if (g != fxo.seen) {
    fxo.seen = g;
    __asm__ volatile("" ::: "memory");
    c = fxo.cmd;
    if (c >> 8 == fxo.cseen) fxo.owe = 1;   /* state asks only */
    else {
      fxo.cseen = c >> 8;
      t = c & 0xff;                    /* the latest switch (a 4 after it in the fold cancelled nothing) */
      if (SQ_PLAY != 0 && (!fxg.ok || t == 1 || (t == 2 && !fxo.mode))) { fxo.refused++; fxo.owe = 2; }   /* playing or
                                         paused: only a close needs the transport stopped (without the gate: 0 and 1 both) */
      else {
        if (t) fxo.ons++; else fxo.offs++;
        fxo.mode = t;
        fxo.valid = 0;
        fxo.owe = 1;
      }
    }
  }
  if (fxo.owe) {
    if (!fxo_answer()) return;         /* kept owed; the report waits for it */
    fxo.owe = 0;
  }
  if (fxo.mode) fxo_build();
}
/* the report, built and sent (the mode on). Its own function (noinline): fxo_tick's code and frame with the mode off do
   not depend on the report's, so a change here cannot move the UI task's timing while the report is off */
static void fxo_build(void) {
  uint32_t i, play, stopped, tempo, diff, sm[2] = {0, 0};
  const volatile uint8_t *lk;
  uint16_t w[FXO_NW];
  uint8_t *p;
  play = SQ_PLAY != 0;
  stopped = !play;
  lk = FXO_LIVE + 2531u * (ACTIVE_KIT & 127u);
  tempo = SQ_TEMPO & 0x1fffffu;
  diff = !fxo.valid || play != fxo.flags || tempo != fxo.tempo;
  if (stopped && PMO_SCN_ON)           /* the report's words under an engaged scene lock, a bit each (sm) */
    for (i = 0; i < 48; ++i) {
      uint32_t gs = PMO_SCN_G[i], u = gs - 26u, ts = u / 42u, ws = u - 42u * ts, j;
      if (gs >= (uint32_t)FXO_G(12, 9) && gs < (uint32_t)FXO_G(12, 9 + FXO_NFX)) j = gs - (uint32_t)FXO_G(12, 9);
      else if (ts < 12u && (ws == 40u || ws == 41u || ws == 38u)) j = FXO_NFX + 1u + 3u * ts + (ws == 40u ? 0u : ws == 41u ? 1u : 2u);
      else continue;                   /* (25: no lock; the level and other words are not in the report) */
      sm[j >> 5] |= 1u << (j & 31);
    }
  for (i = 0; i < FXO_NW; ++i) {
    uint32_t k = i - FXO_NFX - 1;   /* (the tracks' words, from the level on) */
    uint32_t gi = i < FXO_NFX ? FXO_G(12, 9 + i) : i == FXO_NFX ? 24 : FXO_G(k / 3, fxo_tw[k % 3]);
    int32_t v, d;
    if (!stopped || (sm[i >> 5] >> (i & 31) & 1)) v = (int16_t)PMO_EFF[gi];   /* playing; stopped, a scene lock: the stage's word */
    else {                             /* stopped: the live kit's word + the live offsets (eff - the smoother's state) */
      v = (int16_t)fxo_kw(lk + (i < FXO_NFX ? FXO_LK_FX + 2 * (9 + i) : i == FXO_NFX ? FXO_LK_LEV
                                : 62 + 152 * (k / 3) + 2 * fxo_tw[k % 3]));
      d = i == FXO_NFX ? 0 : fxo_off(gi, i, v);   /* (the level: the kit's) */
      if (d < -1 || d > 1) v += d;     /* eff = round(state): +/- 1 is no offset */
    }
    w[i] = v < 0 ? 0 : v > 0x7fff ? 0x7ffe : (uint16_t)(v & 0x7ffe);
    if (w[i] != fxo.sh[i]) diff = 1;
  }
  if (!diff && st.ticks - fxo.last < FXO_BEAT) return;
  p = fxo.msg;
  *p++ = 0xf0; *p++ = 0x7d; *p++ = 0x52; *p++ = 0x54; *p++ = 0x2d; *p++ = 0x01; *p++ = 0x6e;
  *p++ = 1; *p++ = (uint8_t)(fxo.seq & 0x7f); *p++ = (uint8_t)play;
  p = fxo_c21(p, tempo);
  for (i = 0; i < FXO_NW; ++i) { *p++ = (uint8_t)(w[i] >> 8 & 0x7f); *p++ = (uint8_t)(w[i] >> 1 & 0x7f); }
  *p++ = 0xf7;
  if (!fxo_send(fxo.msg, FXO_MSG)) { fxo.deferred++; return; }
  for (i = 0; i < FXO_NW; ++i) fxo.sh[i] = w[i];
  fxo.flags = play; fxo.tempo = tempo; fxo.valid = 1; fxo.last = st.ticks;
  fxo.seq++; fxo.sent++;
}
/* every clear of the mode, once a UI tick before fxo_tick: the gate's self-clear (fxl: mode 1 on a build with the gate,
   FXG_HOST_TICKS with no FX request; the request count is read first, so one taken this tick resets the count) and the
   link's real quiet (rui_quiet 1, any mode; a port that is down reads 2). Both in one tick count once. Counted as a
   self-clear (counter 4, counter 11 while the transport plays); a self-clear with the port up owes the host the state message
   (fxo_run sends it once the hello is out; a quiet link sends nothing). fxo_tick then writes `want` in the same tick */
static void rui_offs(void) {
  uint32_t r = fxl.req, c = 0;
  if (r != fxl.reqn) { fxl.reqn = r; fxl.silent = 0; }
  else if (fxg.ok && fxo.mode == 1 && ++fxl.silent >= FXG_HOST_TICKS) c = PORT_STATE == 1 ? 2 : 1;
  if (!c && rui_quiet == 1 && fxo.mode) c = 3;
  if (!c) return;
  fxo.mode = 0; fxo.qclears++; fxo.valid = 0; fxl.silent = 0;
  if (SQ_PLAY != 0) fxg.qplay++;       /* (the gate's counter 11) */
  if (c == 1) fxl.dropclears++;
  else if (c == 2) { fxl.silentclears++; fxo.owe = 1; }
}
/* "FX OFFLOAD is on in this project", the one read-only state the UI task's feature code checks (a gated control:
   "NEEDS FX OFFLOAD" when it is 0): the gate's own level. It stays 1 through a port drop (the mode is kept) until the
   self-clear (rui_offs); audio work checks the gate itself, by running in the gated slot (x5, fxg_stage). */
static inline int fx_room(void) {
  return fxg.ok && fxo.mode == 1;
}
/* the tick, with its own time kept as ui_account keeps the UI entries' (TIMER counts, the 132 MHz bus clock): the calls no audio
   block ran inside are the task's own cost, the longest of all of them is an upper bound */
static void fxo_tick(void) {
  uint32_t b0 = SQ_BLK, t0 = TIMER, dt;
  fxo_run();
  fxg.want = fx_room();                 /* fxg: a level from the mode, every tick, after fxo_run (which returns early with no
                                           host: a clear there still opens the gate in this tick) */
  dt = TIMER - t0;
  fxo.t_all++;
  if (dt > fxo.t_maxall) fxo.t_maxall = dt;
  if (SQ_BLK != b0) return;
  fxo.t_sum += dt;
  fxo.t_calls++;
  if (dt > fxo.t_max) fxo.t_max = dt;
}

/* the wrappers (the audio interrupt). Fast path, the gate open and nothing asked: one test of `want` and `state` together
   (one word: ColdFire has no or.b), a branch not taken, the tail jump; nothing else is touched (the CCR only). Each starts
   a cache line (.balign 16), so its fast path (14 bytes) is one line; the slow path follows it.
   fxg_pre's slow path makes the block's one decision, `state` from `want`: closed (0 or 2 -> 1) when want is 1 (a close, or
   a re-close during a flush: `cleared` 0, closes + 1); from closed an opening when want is 0 (1 -> 2: the flush, its
   counts set, opens + 1); a flush whose `done` fxg_stage set ends (2 -> 0). Closed, it returns with MACSR 0x20 (what
   stock's pre-block leaves) without running the pre-block; open or flushing, the tail jump. fxg_stage's slow path: closed,
   it zeroes both FX outputs once after a close (fx_reverb_out and fx_delay_out lie back to back: 128 longs), then returns
   with MACSR 0x20 (what stock's FX block leaves) without running the FX block; flushing, it runs the FX block (the block
   argument pushed again), zeroes both outputs after it (the next block's return mixers hear nothing), counts the block,
   follows the delay's offset (fx_delay_offset, which the pre-block writes) and sets `done` once the minimum has run and
   the offset held still FXG_SETTLE blocks, or at 2 x FXG_FLUSH_MIN blocks (the cap: `run` ends exactly there), counting
   which. The slow paths keep every register they use (pushed and popped: the caller of stock's routine is not asked to
   give any up; MACSR and the accumulators after a flush block are the FX block's own). No EMAC instruction but the two
   MACSR stores. */
__asm__(
    "  .text\n"
    "  .include \"symbols.inc\"\n"
    "  .globl fxg_pre, fxg_stage\n"
    "  .balign 16\n"
    "fxg_pre:\n"                       /* in place of fx_pre_block() at both of its jsr's */
    "  tst.w fxg\n"                    /* want, state */
    "  bne.s 1f\n"
    "  jmp fx_pre_block\n"
    "1:\n"
    "  move.l %d0,-(%sp)\n"
    "  move.b fxg+1,%d0\n"             /* state: 0 open, 1 closed, 2 flushing */
    "  tst.b fxg\n"                    /* want */
    "  beq.s 2f\n"
    "  cmpi.b #1,%d0\n"
    "  beq.s 5f\n"                     /* closed already */
    "  moveq #1,%d0\n"                 /* a close, or a re-close during the flush */
    "  move.b %d0,fxg+1\n"             /* the latch: fxg_stage reads it in this block */
    "  clr.b fxg+3\n"                  /* the outputs are owed their zeros */
    "  addq.l #1,fxg+24\n"             /* closes */
    "  bra.s 5f\n"
    "2:\n"                             /* want 0, state 1 or 2 */
    "  cmpi.b #1,%d0\n"
    "  bne.s 3f\n"
    "  moveq #2,%d0\n"                 /* an opening: the flush */
    "  move.b %d0,fxg+1\n"
    "  clr.b fxg+2\n"                  /* done */
    "  move.l #" FXG_STR(FXG_FLUSH_MIN) ",%d0\n"
    "  move.l %d0,fxg+8\n"             /* flush: the blocks left of the minimum */
    "  clr.l fxg+12\n"                 /* run */
    "  clr.l fxg+20\n"                 /* still */
    "  addq.l #1,fxg+28\n"             /* opens */
    "  bra.s 4f\n"
    "3:\n"                             /* flushing */
    "  tst.b fxg+2\n"
    "  beq.s 4f\n"
    "  clr.b fxg+1\n"                  /* done: open */
    "4:\n"
    "  move.l (%sp)+,%d0\n"
    "  jmp fx_pre_block\n"             /* open or flushing: stock's pre-block */
    "5:\n"
    "  move.l (%sp)+,%d0\n"
    "  move.l #0x20,%macsr\n"          /* closed: MACSR as stock's pre-block leaves it */
    "  rts\n"
    "  .balign 16\n"
    "fxg_stage:\n"                     /* in place of fx_generate(block) at both of its jsr's: the block still at 4(%sp) */
    "  tst.b fxg+1\n"                  /* state: fxg_pre's decision for this block */
    "  bne.s 1f\n"
    "  jmp fx_generate\n"
    "1:\n"
    "  move.l %d0,-(%sp)\n"
    "  move.l %a0,-(%sp)\n"
    "  move.b fxg+1,%d0\n"
    "  cmpi.b #2,%d0\n"
    "  beq.s 4f\n"
    "  tst.b fxg+3\n"                  /* closed */
    "  bne.s 3f\n"                     /* the outputs are zero already */
    "  lea fx_reverb_out,%a0\n"        /* both outputs 0: fx_reverb_out, then fx_delay_out right after it */
    "  moveq #31,%d0\n"
    "12:\n"
    "  clr.l (%a0)\n"
    "  clr.l 4(%a0)\n"
    "  clr.l 8(%a0)\n"
    "  clr.l 12(%a0)\n"
    "  lea 16(%a0),%a0\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 12b\n"
    "  moveq #1,%d0\n"
    "  move.b %d0,fxg+3\n"             /* cleared */
    "3:\n"                             /* x5: the gated slot (closed blocks only) */
    "  move.l x5,%d0\n"                /* spin: the stand-in's loop turns, 0 in every build */
    "  beq.s 14f\n"
    "  addq.l #1,x5+4\n"               /* ran */
    "15:\n"
    "  subq.l #1,%d0\n"
    "  bne.s 15b\n"
    "14:\n"
    "  move.l (%sp)+,%a0\n"
    "  move.l (%sp)+,%d0\n"
    "  move.l #0x20,%macsr\n"          /* closed: MACSR as stock's FX block leaves it */
    "  rts\n"
    "4:\n"                             /* flushing: the FX block, muted */
    "  move.l 12(%sp),-(%sp)\n"        /* the block (a0, d0 and the return above it) */
    "  jsr fx_generate\n"
    "  addq.l #4,%sp\n"
    "  lea fx_reverb_out,%a0\n"        /* both outputs 0: fx_reverb_out, then fx_delay_out right after it */
    "  moveq #31,%d0\n"
    "13:\n"
    "  clr.l (%a0)\n"
    "  clr.l 4(%a0)\n"
    "  clr.l 8(%a0)\n"
    "  clr.l 12(%a0)\n"
    "  lea 16(%a0),%a0\n"
    "  subq.l #1,%d0\n"
    "  bpl.s 13b\n"
    "  addq.l #1,fxg+12\n"             /* run */
    "  tst.l fxg+8\n"
    "  beq.s 5f\n"
    "  subq.l #1,fxg+8\n"              /* flush: one block less of the minimum */
    "5:\n"
    "  move.l fx_delay_offset,%d0\n"
    "  cmp.l fxg+16,%d0\n"
    "  bne.s 6f\n"
    "  addq.l #1,fxg+20\n"             /* still: the offset held */
    "  bra.s 7f\n"
    "6:\n"
    "  move.l %d0,fxg+16\n"            /* e1c4: the offset last read */
    "  clr.l fxg+20\n"
    "7:\n"
    "  tst.l fxg+8\n"
    "  bne.s 8f\n"                     /* the minimum not run yet */
    "  moveq #" FXG_STR(FXG_SETTLE) ",%d0\n"
    "  cmp.l fxg+20,%d0\n"
    "  bhi.s 8f\n"                     /* still < FXG_SETTLE */
    "  addq.l #1,fxg+32\n"             /* settled */
    "  bra.s 10f\n"
    "8:\n"
    "  move.l fxg+12,%d0\n"
    "  cmpi.l #" FXG_STR(FXG_FLUSH_MIN) "*2,%d0\n"
    "  bcs.s 11f\n"                    /* run < the cap */
    "  addq.l #1,fxg+36\n"             /* capped */
    "10:\n"
    "  moveq #1,%d0\n"
    "  move.b %d0,fxg+2\n"             /* done: fxg_pre opens in the next block */
    "11:\n"
    "  move.l (%sp)+,%a0\n"
    "  move.l (%sp)+,%d0\n"
    "  rts\n");

/* the boot self-check (the UI task, once, at 0026's init): the four jsr operands (registry) call the wrappers. All four:
   ok. Any other (a partial patch; a build with fxgate 0, whose operands are stock's): ok stays 0, and the gate is never
   asked to close. */
extern void fxg_pre(void), fxg_stage(void);
#define FXG_OPERAND(a) (*(const volatile uint32_t *)(a))
static void fxg_check(void) {
  fxg.ok = FXG_OPERAND(0x40120c8au) == (uint32_t)fxg_pre && FXG_OPERAND(0x4011fda0u) == (uint32_t)fxg_pre &&   /* fx_pre_block's: normal, short path */
           FXG_OPERAND(0x4012139cu) == (uint32_t)fxg_stage && FXG_OPERAND(0x4011fdecu) == (uint32_t)fxg_stage;  /* fx_generate's */
}

/* ---- lf2: LFO 2 (design.md "lf2"; the wire: docs/HELLO-OPS.md "LFO 2"). The Rytm's own LFO pass, a second time a block
 * over LFO 2's own state (lf2_st), settings (lf2_cfg, words 1..8 a track) and random words (lf2_rm.r), on the tracks of
 * the active kit's mask only. lf2_make copies the pass, with the random helper it calls pc-relative right before it, from
 * the RUNNING OS at 0026's first tick (lf2_clone.inc: where, how long, the FNV-1a 32 of the bytes; re/os/<os>.toml
 * [lfo2_clone], tools/lf2_clone.py) and changes 9 sites: the random words' 4 operands, the settings base, the state, the
 * latch, the settings' stride (84 -> 16) and the loop head (-> lf2_head, which skips a track outside the mask to the
 * clone's own tail and ends the pass after the last one). The audio interrupt's LFO call (pmo_lfo_det) runs lf2_isr while
 * G_LF2 is set, before LFO 1; LFO 2 adds into the same effective words as LFO 1 does. It runs only in a block whose FX the
 * gate skipped (fxg.state 1: X5's room); a port drop, a new link or the gate opening after it ran stop it with a fade of
 * PMO_FADE blocks to the base. The host's 5A 01 0D writes the tables (lf2_cmd, the MIDI task); the interrupt copies the
 * active kit's on an even gen. Offsets: tools/emu/lfo2_emu.py LF2 (normative). */
#define LF2_LEN  876                  /* the clone: the random helper (+0x000) and the pass (+0x01c .. the rts at +0x36a) */
#define LF2_PASS 0x1c
#define LF2_TAIL 0x340                /* the pass's tail: every pointer one track on, then the loop's compare */
#define LF2_EPI  0x362                /* the pass's epilogue */
#define LF2_DROP  1                   /* lf2.stop_why */
#define LF2_HELLO 2
#define LF2_ROOM  3
#define LF2_TMIR   1                  /* lf2.test (0 in every build; only the emulator pokes it): mirror into LFO 1 */
#define LF2_TCMP   2                  /* compare with LFO 1 after it (lf2_tpost) */
#define LF2_TCHAIN 4                  /* hash LFO 1's state after it */
#define LF2_TKEEP  8                  /* hold G_LF2 with nothing to do */
#define LF2_TNOPUSH 16                /* lf2_make leaves the clone in the data cache (the cache test's control) */
#define LF2_TNORND 32                 /* with the mirror: LFO 1's tracks outside the mask off RND (to TRI), so LFO 1 draws
                                         only where LFO 2 does */
#define LF2_TOPEN 64                  /* the slow path runs without room (the open_runs count's control) */
#define LF2_TRBK 128                  /* lf2_make changes a byte of the copy before the read-back (why 3's test) */
extern const uint32_t lf2_k[3];       /* lf2_clone.inc: the clone's first byte in the running OS (0: none), its hash, OS */
extern uint8_t lf2_code[];            /* the clone (written at boot) */
extern uint8_t lf2_head[];            /* its loop head's stub */
void lf2_push(const void *p, uint32_t lines);   /* the data cache's lines pushed, by address and by set and way */
void lf2_inv(void);                   /* the instruction and branch caches invalidated (CACR: icl_w1's value) */
__asm__(
    "  .text\n"
    "  .include \"lf2_clone.inc\"\n"
    "  .globl lf2_k, lf2_code, lf2_head, lf2_push, lf2_inv\n"
    "  .balign 4\n"
    "lf2_k:\n"
    "  .long lf2_lo, lf2_fnv, lf2_os\n"
    "  .balign 16\n"
    "lf2_code:\n"                 /* 55 lines; zeros in the image */
    "  .space 880\n"
    "lf2_head:\n"                 /* from clone+0x50 (bra.w): sp the pass's frame, d0 / d1 free (written before read) */
    "  move.l lf2_rm+8,%d0\n"     /* the active mask (the interrupt's copy) */
    "  move.l %sp@(48),%d1\n"     /* t */
    "  lsr.l %d1,%d0\n"
    "  beq.s 9f\n"                /* no track at or after t: the epilogue */
    "  btst #0,%d0\n"
    "  beq.s 8f\n"                /* t not in the mask: the tail */
    "  mvs.w %a3@(4662),%d1\n"    /* the instruction the bra.w displaced (SPD) */
    "  bra.w lf2_code+0x54\n"
    "8:\n"
    "  bra.w lf2_code+0x340\n"
    "9:\n"
    "  bra.w lf2_code+0x362\n"
    "lf2_push:\n"                 /* 4(%sp) the first line, 8(%sp) lines; uses d0 d1 a0 a1 */
    "  movea.l 4(%sp),%a1\n"
    "  move.l 8(%sp),%d0\n"
    "1:\n"
    "  cpushl %dc,(%a1)\n"        /* by its address */
    "  move.l %a1,%d1\n"          /* and by set and way, all 4 ways, as icl_sw */
    "  andi.l #0x1FF0,%d1\n"
    "  movea.l %d1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  addq.l #1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  addq.l #1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  addq.l #1,%a0\n"
    "  cpushl %dc,(%a0)\n"
    "  lea 16(%a1),%a1\n"
    "  subq.l #1,%d0\n"
    "  bne.s 1b\n"
    "  nop\n"
    "  rts\n"
    "lf2_inv:\n"                  /* uses d0 d1 */
    "  move.w %sr,%d0\n"
    "  move.w #0x2700,%sr\n"
    "  move.l #0xa40ce100,%d1\n"
    "  movec %d1,%cacr\n"
    "  nop\n"
    "  move.w %d0,%sr\n"
    "  rts\n");
static uint32_t lf2_st[130] __attribute__((aligned(16), used));        /* 13 x 40 B: LFO 2's state */
static struct { uint32_t r[2], mask, req; } lf2_rm __attribute__((aligned(16), used));   /* one line: the random
                                         words; the active mask (lf2_head reads it at +8); req: the UI task's, the next
                                         block takes the slow path (a new link or a drop to look at) */
static uint16_t lf2_cfg[13][8] __attribute__((aligned(16), used));     /* the active kit's words 1..8, stride 16 */
static struct {
  volatile uint8_t ok, why, on, test;  /* ok: the clone is in place; why: the refusal (1 hash, 2 a word or operand, 3 the
                                          read-back, 4 no clone for this OS); on: the host's tables in force (MIDI task;
                                          the interrupt clears it at a stop); test: LF2_T* */
  volatile uint32_t gen;               /* the MIDI task's: odd while it writes the tables */
  uint32_t gen_seen, kit;              /* the interrupt's: the copy's gen and kit */
  uint32_t rmask, ran_blk, runs, fade_n;   /* the interrupt's: the tracks that ran last, SQ_BLK of the last run, runs
                                          (a counter), blocks of fade left (with the above: the steady block's lines) */
  uint32_t live, fmask;                /* the interrupt's: ran since on; the tracks fading */
  volatile uint32_t hello_s, lost_s;   /* pmo.hello_n / lost_n at the last table (the MIDI task's) */
  uint32_t stop_why, loads, kit_lag, open_runs, sets, stops, refused;   /* the last stop; counters (open_runs: the
                                          clone's runs in a block whose gate was not closed, counted by lf2_tpost) */
  uint32_t t_cmp;                      /* the tests' (lf2_tpost) */
  struct { uint16_t g; int16_t d; } gd[13];   /* the interrupt's: each track's word (26 + 42 t + DST, lf2_gset: at
                                          the copy, except the tracks that ran or fade, which keep theirs until the next
                                          run or the fade's end) and LFO 2's step on it in the last run (0..0x7fff) */
  uint32_t t_n, t_mis, t_misr, t_first, t_hash, t_done, pad_;       /* the tests' (lf2_tpost) */
  uint16_t mask[128];                  /* the MIDI task's: per kit, the tracks with DST <= 41 */
  uint16_t tab[128][13][8];            /* per kit and track, words 1..8 (the stock word) */
} lf2 __attribute__((aligned(16), used));
_Static_assert(__builtin_offsetof(__typeof__(lf2), gen) == 4 && __builtin_offsetof(__typeof__(lf2), rmask) == 16 &&
               __builtin_offsetof(__typeof__(lf2), live) == 32 && __builtin_offsetof(__typeof__(lf2), stop_why) == 48 &&
               __builtin_offsetof(__typeof__(lf2), t_cmp) == 76 && __builtin_offsetof(__typeof__(lf2), gd) == 80 &&
               __builtin_offsetof(__typeof__(lf2), t_n) == 132 && __builtin_offsetof(__typeof__(lf2), mask) == 160 &&
               __builtin_offsetof(__typeof__(lf2), tab) == 416 && sizeof lf2_rm == 16 && sizeof lf2_cfg == 208 &&
               __builtin_offsetof(__typeof__(lf2), ran_blk) == 20 && __builtin_offsetof(__typeof__(lf2), runs) == 24 &&
               __builtin_offsetof(__typeof__(lf2_rm), mask) == 8 && __builtin_offsetof(__typeof__(lf2_rm), req) == 12 &&
               sizeof lf2.gd[0] == 4 && __builtin_offsetof(__typeof__(lf2.gd[0]), d) == 2,
               "lf2's offsets (tools/emu/lfo2_emu.py LF2; lf2_head)");
static uint32_t lf2_op(const uint8_t *p, uint32_t o) {   /* the long at p + o, as words (any alignment) */
  const uint16_t *w = (const uint16_t *)(const void *)(p + o);
  return (uint32_t)w[0] << 16 | w[1];
}
static void lf2_put(uint32_t o, uint32_t v) {
  uint16_t *w = (uint16_t *)(void *)(lf2_code + o);
  w[0] = (uint16_t)(v >> 16); w[1] = (uint16_t)v;
}
static uint32_t lf2_fnv(const uint8_t *p, uint32_t n, uint32_t h) {
  while (n--) h = (h ^ *p++) * 0x01000193u;
  return h;
}
static void lf2_clear(uint32_t t) {   /* a track's state as stock's clear leaves LFO 1's: 0, the fade 0x3fffffff */
  uint32_t *s = lf2_st + 10 * t, i;
  for (i = 0; i < 10; ++i) s[i] = 0;
  s[4] = 0x3fffffffu;
}
/* the 9 sites: offset in the clone, bytes */
static const uint16_t lf2_sites[9][2] = { {0x002, 4}, {0x00a, 4}, {0x010, 4}, {0x016, 4}, {0x02c, 4}, {0x032, 4},
                                          {0x038, 4}, {0x050, 4}, {0x346, 2} };
static void lf2_make(void) {
  const uint8_t *src = (const uint8_t *)lf2_k[0];
  static const uint16_t ow[] = { 0x000, 0x2239, 0x008, 0xd0b9, 0x00e, 0x23c1, 0x014, 0x23c0, 0x02a, 0x47f9, 0x030, 0x45f9,
                                 0x036, 0x49f9, 0x050, 0x736b, 0x052, 0x1236, 0x284, 0x4eba, 0x286, 0xfd7a, 0x344, 0x47eb,
                                 0x346, 0x0054, 0x36a, 0x4e75 };
  uint32_t i, k, r0, r1, head = (uint32_t)lf2_head - ((uint32_t)lf2_code + 0x52);
  if (!src) { lf2.why = 4; return; }
  if (lf2_fnv(src, LF2_LEN, 0x811c9dc5u) != lf2_k[1]) { lf2.why = 1; return; }
  for (i = 0; i < sizeof ow / sizeof ow[0]; i += 2)
    if (*(const uint16_t *)(const void *)(src + ow[i]) != ow[i + 1]) { lf2.why = 2; return; }
  r0 = lf2_op(src, 0x00a); r1 = lf2_op(src, 0x002);
  if (lf2_op(src, 0x016) != r1 || lf2_op(src, 0x010) != r0 || r1 != r0 + 4 || lf2_op(src, 0x02c) != lf2_op(src, 0x2f2) ||
      lf2_op(src, 0x038) != lf2_op(src, 0x032) + 0x18 || head > 0x7fffu) { lf2.why = 2; return; }
  lf2_rm.r[0] = *(const volatile uint32_t *)r0;   /* LFO 1's random words now: a pair at 0 / 0 stays 0 for good */
  lf2_rm.r[1] = *(const volatile uint32_t *)r1;
  if (!lf2_rm.r[0] && !lf2_rm.r[1]) { lf2.why = 2; return; }
  for (i = 0; i < LF2_LEN; ++i) lf2_code[i] = src[i];
  if (lf2.test & LF2_TRBK) lf2_code[0x100] ^= 1;   /* test: the read-back must see it */
  lf2_put(0x002, (uint32_t)&lf2_rm.r[1]); lf2_put(0x016, (uint32_t)&lf2_rm.r[1]);
  lf2_put(0x00a, (uint32_t)&lf2_rm.r[0]); lf2_put(0x010, (uint32_t)&lf2_rm.r[0]);
  lf2_put(0x02c, (uint32_t)lf2_cfg - 4654u);
  lf2_put(0x032, (uint32_t)lf2_st);
  lf2_put(0x038, (uint32_t)lf2_st + 0x18u);
  lf2_put(0x050, 0x60000000u | head);
  *(uint16_t *)(void *)(lf2_code + 0x346) = 16;
  for (i = 0; i < LF2_LEN; ++i) {   /* the read-back: the source's bytes outside the 9 sites */
    for (k = 0; k < 9 && (i < lf2_sites[k][0] || i >= lf2_sites[k][0] + lf2_sites[k][1]); ++k) {}
    if (k == 9 && lf2_code[i] != src[i]) { lf2.why = 3; return; }
  }
  if (lf2_op(lf2_code, 0x002) != (uint32_t)&lf2_rm.r[1] || lf2_op(lf2_code, 0x016) != (uint32_t)&lf2_rm.r[1] ||
      lf2_op(lf2_code, 0x00a) != (uint32_t)&lf2_rm.r[0] || lf2_op(lf2_code, 0x010) != (uint32_t)&lf2_rm.r[0] ||
      lf2_op(lf2_code, 0x02c) != (uint32_t)lf2_cfg - 4654u || lf2_op(lf2_code, 0x032) != (uint32_t)lf2_st ||
      lf2_op(lf2_code, 0x038) != (uint32_t)lf2_st + 0x18u || lf2_op(lf2_code, 0x050) != (0x60000000u | head) ||
      *(const uint16_t *)(const void *)(lf2_code + 0x346) != 16) { lf2.why = 3; return; }
  for (i = 0; i < 13; ++i) lf2_clear(i);
  __asm__ volatile("" ::: "memory");
  if (!(lf2.test & LF2_TNOPUSH)) lf2_push(lf2_code, 55);
  lf2_inv();
  __asm__ volatile("" ::: "memory");
  lf2.ok = 1;
}
static uint32_t lf2_caps3(void) {
  return lf2.ok && fxg.ok ? 32u : 0u;
}
static void lf2_stop(uint32_t why) {   /* the interrupt's: off, and a fade to the base if it ran */
  lf2.on = 0;
  lf2.stop_why = why; lf2.stops++;
  if (lf2.live && lf2.rmask) { lf2.fmask = lf2.rmask; lf2.fade_n = PMO_FADE; }
  lf2.live = 0; lf2.rmask = 0;
}
#define LF2_EFF(g) PMO_EFF[g]
/* each track's word g from lf2_cfg (26 + 42 t + DST: a track off, DST 127, gives a word outside its own 42); the
   tracks in keep (that ran, or fading) keep the word they moved, which a fade goes on with */
static void lf2_gset(uint32_t keep) {
  uint32_t t;
  for (t = 0; t < 13; ++t)
    if (!(keep >> t & 1)) lf2.gd[t].g = (uint16_t)(26 + 42 * t + (lf2_cfg[t][3] >> 8));
}
/* The slow path: everything but the steady run (the tables' copy, the stops, a track new to the mask, the test's
   mirror, the fade). It returns the mask to run this block (0: none). With nothing to run and no fade it leaves G_LF2
   clear: LFO 2 sleeps (nothing in the audio interrupt) until the MIDI task's next table, or the UI task's lf2_wake
   (another kit, the gate closed over a waiting table, a new link or a drop). */
static uint32_t lf2_pre(void) __attribute__((noinline));
static uint32_t lf2_pre(void) {
  uint32_t kit = ACTIVE_KIT & 127u, gen = lf2.gen, m, t, b, w, room;
  G_LF2 = 0;
  lf2_rm.req = 0;
  __asm__ volatile("" ::: "memory");
  room = fxg.state == 1 || (lf2.test & LF2_TOPEN);
  if (lf2.on && (pmo.hello_n != lf2.hello_s || pmo.lost_n != lf2.lost_s))   /* a new link or none */
    lf2_stop(pmo.lost_n != lf2.lost_s ? LF2_DROP : LF2_HELLO);
  if (!lf2.on) { lf2.live = 0; lf2.rmask = 0; }   /* the host's off: a step */
  if (!(gen & 1) && (gen != lf2.gen_seen || kit != lf2.kit)) {   /* even: the tables whole */
    const uint32_t *s = (const uint32_t *)(const void *)lf2.tab[kit];
    uint32_t *d = (uint32_t *)(void *)lf2_cfg;
    for (t = 0; t < 52; ++t) d[t] = s[t];
    lf2_gset((lf2.fade_n ? lf2.fmask : 0) | lf2.rmask);   /* the word each track moves; the words of the tracks that
                                                             ran or are fading stay until the next run or the fade's end
                                                             (a stop below fades them on the words they moved) */
    lf2_rm.mask = lf2.mask[kit];
    lf2.gen_seen = gen; lf2.kit = kit; lf2.loads++;
  }
  if (kit != lf2.kit) lf2.kit_lag++;
  m = lf2_rm.mask;
  if (lf2.on && room && m && lf2.ok) {   /* (ok: on is set only after it; the clone is never entered before) */
    uint32_t nw = m & ~lf2.rmask;
    for (t = 0, b = nw; b; ++t, b >>= 1)   /* a track new to LFO 2 starts from the clear state */
      if (b & 1) lf2_clear(t);
    if (lf2.test & LF2_TMIR) {   /* test: LFO 1 on the same settings; once, LFO 2 from LFO 1's state and random words */
      for (t = 0, b = m; b; ++t, b >>= 1)
        if (b & 1) for (w = 0; w < 8; ++w) LF2_EFF(26 + 42 * t + 1 + w) = lf2_cfg[t][w];
      if (lf2.test & LF2_TNORND)
        for (t = 0; t < 13; ++t)
          if (!(m >> t & 1) && LF2_EFF(26 + 42 * t + 2) >= 0x600) LF2_EFF(26 + 42 * t + 2) = 0;
      if (!lf2.t_done) {
        const uint32_t *s1 = (const uint32_t *)lf2_op((const uint8_t *)lf2_k[0], 0x032);
        for (t = 0; t < 130; ++t) lf2_st[t] = s1[t];
        lf2_rm.r[0] = *(const volatile uint32_t *)lf2_op((const uint8_t *)lf2_k[0], 0x00a);
        lf2_rm.r[1] = *(const volatile uint32_t *)lf2_op((const uint8_t *)lf2_k[0], 0x002);
        lf2.t_done = 1;
      }
    }
    lf2.fade_n = 0;                    /* a run ends a fade (a step on the tracks still fading) */
    lf2_gset(0);
    lf2.rmask = m; lf2.live = 1;
    G_LF2 = 1;
    return m;
  }
  if (lf2.on && !room && lf2.live) lf2_stop(LF2_ROOM);   /* the gate opened after LFO 2 ran: off until the next table */
  else if (lf2.on && !m) { lf2.live = 0; lf2.rmask = 0; }   /* this kit has no LFO 2 track: a step, as stock's LFO at a
                                                               kit change; a kit with tracks starts them cleared */
  if (lf2.fade_n) {   /* PMO_FADE blocks: the last step scaled down, the base in the last */
    if (--lf2.fade_n) {
      for (t = 0, b = lf2.fmask; b; ++t, b >>= 1)
        if ((b & 1) && (uint32_t)(lf2.gd[t].g - 26 - 42 * t) <= 41u) {   /* only the track's own words (<= 571) */
          int32_t v = (int32_t)LF2_EFF(lf2.gd[t].g) + (((int32_t)lf2.gd[t].d * (int32_t)lf2.fade_n) >> 5);
          LF2_EFF(lf2.gd[t].g) = (uint16_t)(v < 0 ? 0 : v > 0x7fff ? 0x7fff : v);
        }
    } else lf2_gset(0);
  }
  if (lf2.fade_n || (lf2.test & LF2_TKEEP)) G_LF2 = 1;
  return 0;
}
/* The audio interrupt's (pmo_lfo_det, while G_LF2): the steady block (on, the same tables and kit, the gate closed, the
   same tracks as the last run, nothing for the slow path, no test bit 1 or 8) runs the clone alone; anything else goes
   through lf2_pre first. Kept short: its code and data lines are what LFO 2 costs a block besides the clone. */
void lf2_isr(uint32_t arg);
void lf2_isr(uint32_t arg) {
  uint32_t m = lf2_rm.mask, t, b, w;
  if (!lf2.on || lf2.gen != lf2.gen_seen || lf2.kit != (ACTIVE_KIT & 127u) || fxg.state != 1 || !m || m != lf2.rmask ||
      lf2_rm.req || (lf2.test & (LF2_TMIR | LF2_TKEEP))) {
    m = lf2_pre();
    if (!m) return;
  }
  for (t = 0, b = m; b; ++t, b >>= 1)
    if (b & 1) lf2.gd[t].d = (int16_t)LF2_EFF(lf2.gd[t].g);
  __asm__ volatile("move.l %%macsr,%0" : "=d"(w));   /* the pass's MACs leave the condition flags: LFO 1 gets them as
                                                        they were */
  ((void (*)(uint32_t))(void *)(lf2_code + LF2_PASS))(arg);
  __asm__ volatile("move.l %0,%%macsr" : : "d"(w) : "cc");
  for (t = 0, b = m; b; ++t, b >>= 1)
    if (b & 1) lf2.gd[t].d = (int16_t)((int32_t)LF2_EFF(lf2.gd[t].g) - lf2.gd[t].d);
  lf2.ran_blk = SQ_BLK; lf2.runs++;
}
/* The UI task's, every tick (50 ms): wakes the slow path for what the steady block does not look at */
static void lf2_wake(void) {
  uint32_t kit;
  if (!lf2.on) return;
  if (pmo.hello_n != lf2.hello_s || pmo.lost_n != lf2.lost_s) {   /* a new link or a drop: lf2_pre stops it */
    lf2_rm.req = 1;
    __asm__ volatile("" ::: "memory");
    G_LF2 = 1;
    return;
  }
  if (G_LF2) return;
  kit = ACTIVE_KIT & 127u;
  if (kit != lf2.kit || (fxg.state == 1 && lf2.mask[kit])) G_LF2 = 1;   /* another kit; the gate closed over a table */
}
/* test only (lf2.test != 0; pmo_lfo_det calls it after LFO 1): open_runs, the compare and the chain */
void lf2_tpost(void);
void lf2_tpost(void) {
  const uint8_t *src = (const uint8_t *)lf2_k[0];
  const uint32_t *s1 = (const uint32_t *)lf2_op(src, 0x032);
  const volatile uint32_t *q0 = (const volatile uint32_t *)lf2_op(src, 0x00a), *q1 = (const volatile uint32_t *)lf2_op(src, 0x002);
  uint32_t t, k, b, mis = 0, rnd = 0;
  if (lf2.ran_blk == SQ_BLK && lf2.runs && fxg.state != 1) lf2.open_runs++;   /* the clone ran with the gate not closed
                                          (fxg.state is this block's: fx_pre_block decided it before the LFO call) */
  if ((lf2.test & LF2_TCMP) && lf2.ran_blk == SQ_BLK && lf2.runs) {
    b = lf2.t_cmp ? lf2.t_cmp : lf2_rm.mask;
    for (t = 0; b; ++t, b >>= 1)
      if (b & 1)
        for (k = 0; k < 10; ++k)
          if (lf2_st[10 * t + k] != s1[10 * t + k]) { if (k >= 1 && k <= 3) rnd = 1; else mis = 1; }
    if (lf2_rm.r[0] != *q0 || lf2_rm.r[1] != *q1) rnd = 1;
    lf2.t_n++;
    if (mis) lf2.t_mis++; else if (rnd) lf2.t_misr++;
    if ((mis || rnd) && !lf2.t_first) lf2.t_first = SQ_BLK;
  }
  if (lf2.test & LF2_TCHAIN) {
    uint32_t r[2];
    r[0] = *q0; r[1] = *q1;
    lf2.t_hash = lf2_fnv((const uint8_t *)r, 8, lf2_fnv((const uint8_t *)s1, 520, lf2.t_hash ? lf2.t_hash : 0x811c9dc5u));
  }
}
/* the MIDI task: 5A 01 0D, LFO 2's tables (docs/HELLO-OPS.md "LFO 2"). 00: off. 01 <kit> <t> {hi lo} x 8: one track.
   02 <kit> <mask lo7> <mask hi6> {{hi lo} x 8} x the mask's tracks: a kit's (the others off). A value is the stock word
   >> 1 (w = v << 1); MUL <= 23, WAV <= 6, MOD <= 4, DST <= 41 (127: the track off). Returns 0 done, 1 malformed, 2 not
   available (no clone, no gate) */
static int32_t lf2_words(const uint8_t *p, uint16_t *w) {   /* 8 words from 16 bytes; 0: malformed */
  uint32_t k;
  for (k = 0; k < 8; ++k) {
    if (p[2 * k] > 0x7f || p[2 * k + 1] > 0x7f) return 0;
    w[k] = (uint16_t)(((uint32_t)p[2 * k] << 7 | p[2 * k + 1]) << 1);
  }
  return (w[0] >> 8) <= 23 && (w[1] >> 8) <= 6 && (w[2] >> 8) <= 4 && ((w[3] >> 8) <= 41 || (w[3] >> 8) == 127);
}
static int32_t lf2_cmd(const uint8_t *b, int32_t n) {
  uint16_t w[8];
  uint32_t kit, m, nm = 0, t, i, k;
  int32_t s = 1;
  if (n == 2 && b[1] == 0) s = 0;
  else if (n == 20 && b[1] == 1 && b[2] <= 127 && b[3] <= 12) s = lf2_words(b + 4, w) ? 0 : 1;
  else if (n >= 5 && b[1] == 2 && b[2] <= 127 && b[3] <= 0x7f && b[4] <= 0x3f) {
    m = (uint32_t)b[3] | (uint32_t)b[4] << 7;
    for (k = 0, t = m; t; t >>= 1) k += t & 1;
    if (n == 5 + 16 * (int32_t)k) {
      s = 0;
      for (i = 0; i < k && !s; ++i) s = lf2_words(b + 5 + 16 * i, w) ? 0 : 1;
    }
  }
  if (!s && (!lf2.ok || !fxg.ok)) s = 2;
  if (s) { lf2.refused++; return s; }
  lf2.gen++;                          /* odd: the interrupt keeps its copy */
  __asm__ volatile("" ::: "memory");
  if (b[1] == 0) {
    for (kit = 0; kit < 128; ++kit) lf2.mask[kit] = 0;
  } else if (b[1] == 1) {
    kit = b[2]; t = b[3];
    lf2_words(b + 4, w);
    for (k = 0; k < 8; ++k) lf2.tab[kit][t][k] = w[k];
    lf2.mask[kit] = (uint16_t)((lf2.mask[kit] & ~(1u << t)) | ((w[3] >> 8) <= 41 ? 1u << t : 0u));
  } else {
    kit = b[2]; m = (uint32_t)b[3] | (uint32_t)b[4] << 7;
    for (t = 0, i = 0; t < 13; ++t) {
      if (!(m >> t & 1)) continue;
      lf2_words(b + 5 + 16 * i++, w);
      for (k = 0; k < 8; ++k) lf2.tab[kit][t][k] = w[k];
      if ((w[3] >> 8) <= 41) nm |= 1u << t;
    }
    lf2.mask[kit] = (uint16_t)nm;
  }
  __asm__ volatile("" ::: "memory");
  lf2.gen++;                          /* even: whole */
  lf2.hello_s = pmo.hello_n; lf2.lost_s = pmo.lost_n;
  __asm__ volatile("" ::: "memory");
  lf2.on = b[1] != 0;
  lf2.sets++;
  __asm__ volatile("" ::: "memory");
  G_LF2 = 1;
  return 0;
}
/* 07's answer, 4 bytes after pm's: flags (bit 0 ok, 1 refused, 2 on, 3 room: the gate closed, 4 ran in the last
   block, 5 fading), the active mask lo7 hi6, why */
static void lf2_status(uint8_t *p) {
  uint32_t m = lf2_rm.mask;
  p[0] = (uint8_t)((lf2.ok ? 1 : 0) | (lf2.why ? 2 : 0) | (lf2.on ? 4 : 0) | (fxg.state == 1 ? 8 : 0) |
                   (lf2.runs && SQ_BLK - lf2.ran_blk < 2u ? 16 : 0) | (lf2.fade_n ? 32 : 0));
  p[1] = (uint8_t)(m & 0x7f); p[2] = (uint8_t)(m >> 7 & 0x3f); p[3] = lf2.why & 0x7f;
}

/* lf2p: LFO 2's page (design.md "lf2p"), the LFO key's page 2 on the voice tracks' LFO view and the FX track's, before
   SIDECAR LFO 1 / 2. Stock draws it as its own LFO page: eight own knob ids (LF2P_ID0.., core_params) each looking like
   the stock LFO knob in its place (core_knob_looks: the graphic, the steps, the range), with that knob's label and name
   (core_param_locks), its value's text stock's (CORE_TEXT_STOCK with the stock id). The values are LFO 2's table of the
   active kit and the selected track (lf2.tab, the stock words). A turn writes the table as the host's 0D does: one
   writer at a time (the MIDI task's lf2_cmd is the other: gen odd while it writes; the UI task never interrupts it
   mid-write unseen: an edit then waits for the next tick, bound to its kit and track), then on (from off: the link's
   counters), G_LF2: LFO 2 runs it while a host's FX offload closes the gate, as the host's table. An edit made with no
   host does not run: the host's hello stops LFO 2 and its tables replace the Rytm's. The host learns of it by 2D 01 17
   (lf2p_tick), kept per kit and track and sent with the table's words at send time (under one even gen); owed reports
   are dropped at any hello or a drop (the host's tables win at its hello). A turn's value is stock's own for the stock knob (lf2p_delta); DST steps through the stock LFO's destination
   list of the track in place: stock's list window is not opened (core's CORE_KNOB_LIST commits an own id through
   stock's setter). None is 127, off. */
#define LF2P_ID0 555                   /* knobs A..H: SPD MUL FAD DST WAV SPH MOD DEP = stock ids 64..71 */
#define LF2P_OFF 0x7f00u               /* DST 127: the track off */
static const uint8_t lf2p_kw[8] = { 4, 0, 5, 3, 1, 6, 2, 7 };   /* knob j's word in the table (the container index - 1) */
static const char n_lf2p[] = "LFO 2";
const struct core_page lf2p_page = { LF2P_PAGE, n_lf2p, {LF2P_ID0, LF2P_ID0 + 1, LF2P_ID0 + 2, LF2P_ID0 + 3,
                                                         LF2P_ID0 + 4, LF2P_ID0 + 5, LF2P_ID0 + 6, LF2P_ID0 + 7} };
static int32_t lf2p_shown(void *view) {
  (void)view;
  return lf2.ok && fxg.ok;
}
const struct core_view_page lf2p_vp[2] = { {CORE_VIEW_LFO, LF2P_PAGE, lf2p_shown}, {CORE_VIEW_FX_LFO, LF2P_PAGE, lf2p_shown} };
const struct core_knob_look lf2p_looks[8] = {
  {LF2P_ID0, LF2P_ID0, 64, 0, 0, 0}, {LF2P_ID0 + 1, LF2P_ID0 + 1, 65, 0, 0, 0}, {LF2P_ID0 + 2, LF2P_ID0 + 2, 66, 0, 0, 0},
  {LF2P_ID0 + 3, LF2P_ID0 + 3, 67, 0, 0, 0}, {LF2P_ID0 + 4, LF2P_ID0 + 4, 68, 0, 0, 0}, {LF2P_ID0 + 5, LF2P_ID0 + 5, 69, 0, 0, 0},
  {LF2P_ID0 + 6, LF2P_ID0 + 6, 70, 0, 0, 0}, {LF2P_ID0 + 7, LF2P_ID0 + 7, 71, 0, 0, 0} };
static struct {
  uint32_t edits, deferred, reports, dropped;   /* tests: tables written, edits put off (gen odd), 17s sent, owed dropped */
  uint32_t hello_s, lost_s;            /* st.hellos / pmo.lost_n the owed reports belong to */
  uint32_t gen_seen, kit_seen;         /* the table drawn last (a host's write redraws the page) */
  uint8_t pend, pkit, pt;              /* an edit not written yet (gen was odd): its kit and track, its words; pend's bits
                                          the words it changed (only those are written: a host's write of the others since
                                          stays) */
  uint8_t test;                        /* 0 in every build; tests: 1 holds the 17s back (as a port that takes nothing) */
  uint16_t pw[8];
  uint16_t owed[128];                  /* per kit, the tracks whose 17 is owed */
  uint32_t held, busy;                 /* tests: 17s put off (the MIDI task mid-write), turns not taken (another track's
                                          edit still put off) */
  uint8_t filled;                      /* the tables at their defaults (the boot's first UI tick; once) */
} lf2p __attribute__((section(".bss"), aligned(4)));
/* the record of a stock id. The base goes through a register gcc cannot see into: folded with an offset (MS_REC + 52 x
   a constant) it would be a decimal tools/ostarget.py translates by the shift of the address it lands on, not by
   MS_REC's (the port moved such a sum 12 bytes off: the flags read as the name) */
static const uint32_t *lf2p_rec(uint32_t id) {
  uint32_t b = MS_REC;
  __asm__("" : "+d"(b));
  return (const uint32_t *)(b + 0x34u * id);
}
static uint32_t lf2p_track(void) { uint32_t t = SEL_TRACK; return t > 12 ? 12 : t; }
static int32_t lf2p_init(void) {   /* 1: filled now (a row of 4 longs at a time); 0: done before */
  union { uint16_t w[8]; uint32_t l[4]; } d;
  uint32_t j, n, *p = (uint32_t *)(void *)lf2.tab;
  if (lf2p.filled) return 0;
  lf2p.filled = 1;
  for (j = 0; j < 8; ++j) d.w[lf2p_kw[j]] = (uint16_t)lf2p_rec(64 + j)[0x10 / 4];
  d.w[3] = LF2P_OFF;
  for (n = 128 * 13; n; --n, p += 4) { p[0] = d.l[0]; p[1] = d.l[1]; p[2] = d.l[2]; p[3] = d.l[3]; }
  return 1;
}
/* the words of kit's track t as the page edits them: an edit not written yet, else the table; a track not in the
   kit's mask is off (the host's 00 clears the masks only: its DST stays in the table) */
static void lf2p_words(uint32_t kit, uint32_t t, uint16_t *w) {
  uint32_t k;
  if (lf2p.pend && lf2p.pkit == kit && lf2p.pt == t) { for (k = 0; k < 8; ++k) w[k] = lf2p.pw[k]; return; }
  for (k = 0; k < 8; ++k) w[k] = lf2.tab[kit][t][k];
  if (!(lf2.mask[kit] >> t & 1) || (w[3] >> 8) > 41) w[3] = LF2P_OFF;
}
/* the edit into the table, unless the MIDI task is mid-write (then the next tick) */
static void lf2p_flush(void) {
  uint32_t sr, kit = lf2p.pkit, t = lf2p.pt, k;
  if (!lf2p.pend) return;
  sr = ipl_raise(0x0700);
  if (lf2.gen & 1) { ipl_restore(sr); lf2p.deferred++; return; }
  lf2.gen++;
  __asm__ volatile("" ::: "memory");
  for (k = 0; k < 8; ++k)
    if (lf2p.pend >> k & 1) lf2.tab[kit][t][k] = lf2p.pw[k];
  if (lf2p.pend & 8)                   /* DST: the track on or off (else as it was: a track off stays off) */
    lf2.mask[kit] = (uint16_t)((lf2.mask[kit] & ~(1u << t)) | ((lf2p.pw[3] >> 8) <= 41 ? 1u << t : 0u));
  __asm__ volatile("" ::: "memory");
  lf2.gen++;
  if (!lf2.on) { lf2.hello_s = pmo.hello_n; lf2.lost_s = pmo.lost_n; }   /* on: a new link or a drop not seen yet stays
                                          for lf2_pre to stop (the edit then waits for the next table or edit) */
  __asm__ volatile("" ::: "memory");
  if (lf2.ok) lf2.on = 1;
  ipl_restore(sr);
  G_LF2 = 1;
  lf2p.pend = 0;
  lf2p.owed[kit] |= (uint16_t)(1u << t);
  lf2p.edits++;
}
static int lf2p_get(int32_t id, int32_t *value) {
  uint16_t w[8];
  uint32_t j = (uint32_t)(id - LF2P_ID0);
  lf2p_words(ACTIVE_KIT & 127u, lf2p_track(), w);
  *value = j == 3 && w[3] == LF2P_OFF ? 0 : w[lf2p_kw[j]];
  return 1;
}
/* A turn: the new value is the one stock's own turn would give the stock knob on this view (the parameter set's +32,
   new value (set, id, value, delta), as stock's apply-delta 0x400a9648 asks it: value + delta in the record's range,
   skipping values the set does not take; for DST (67) stock's destination step, 0x400aa546: the delta's whole steps
   through the destinations of the set - the container indexes whose id has both of the flags 0x600, in order - held at
   the list's ends). It only reads (the list is a heap vector it frees). FUNC's fine path (a UI record's +76) is not
   taken: the LFO knobs have none. */
static int lf2p_delta(void *view, int32_t id, int32_t delta, int32_t func) {
  const uint32_t *v = (const uint32_t *)view, *set;
  uint16_t w[8];
  uint32_t j = (uint32_t)(id - LF2P_ID0), kit = ACTIVE_KIT & 127u, t = lf2p_track(), k = lf2p_kw[j];
  int32_t x;
  (void)func;
  if (lf2p.pend && (lf2p.pkit != kit || lf2p.pt != t)) {   /* another track's put-off edit: written first, to its track */
    lf2p_flush();
    if (lf2p.pend) { lf2p.busy++; return 1; }   /* still put off (gen odd): this turn is not taken */
  }
  if (!v || v[0] < 0x40000404u || v[0] >= 0x402dc000u || (v[0] & 3)) return 1;
  set = (const uint32_t *)((void *(*)(const void *, int32_t))((const uint32_t *)v[0])[160 / 4])(view, -1);
  if (!set) return 1;
  lf2p_words(kit, t, w);
  x = ((int32_t (*)(const void *, int32_t, int32_t, int32_t))((const uint32_t *)set[0])[32 / 4])
        (set, (int32_t)(64 + j), j == 3 && w[3] == LF2P_OFF ? 0 : (int32_t)w[k], delta);
  if (j == 3) {
    w[3] = x >> 8 <= 0 || x >> 8 > 41 ? (uint16_t)LF2P_OFF : (uint16_t)(x & 0x7f00);
  } else {
    const uint32_t *r = lf2p_rec(64 + j);
    if (x < (int32_t)r[8 / 4]) x = (int32_t)r[8 / 4];
    if (x > (int32_t)r[0xc / 4]) x = (int32_t)r[0xc / 4];
    w[k] = (uint16_t)x;
  }
  for (k = 0; k < 8; ++k) lf2p.pw[k] = w[k];
  lf2p.pkit = (uint8_t)kit; lf2p.pt = (uint8_t)t; lf2p.pend |= (uint8_t)(1u << lf2p_kw[j]);
  lf2p_flush();
  return 1;
}
static int lf2p_text(struct core_text *t) {
  t->id = 64 + (t->id - LF2P_ID0);
  return CORE_TEXT_STOCK;
}
const struct core_param lf2p_params = { LF2P_ID0, LF2P_ID0 + 7, lf2p_get, lf2p_delta, lf2p_text };
static const char *lf2p_label(int32_t id) { return (const char *)lf2p_rec(64 + (uint32_t)(id - LF2P_ID0))[0x30 / 4]; }
static const char *lf2p_name(int32_t id) { return (const char *)lf2p_rec(64 + (uint32_t)(id - LF2P_ID0))[0x28 / 4]; }
const struct core_param_lock lf2p_locks = { LF2P_ID0, LF2P_ID0 + 7, 0, 0, 0, 0, lf2p_label, lf2p_name };
/* the UI tick: the put-off edit; the owed 17s (one a tick: 2D 01 17 <kit> <t> {hi lo} x 8, the table's words now),
   dropped at any hello or a drop; the page redrawn when a host's table changed it */
static void lf2p_tick(void *ctrl) {
  const uint32_t *v = (const uint32_t *)lp.view;
  uint32_t kit, t, k, x, g;
  uint8_t m[26];
  lf2p_flush();
  if (st.hellos != lf2p.hello_s || pmo.lost_n != lf2p.lost_s) {   /* any hello (the host sends its tables after each) */
    lf2p.hello_s = st.hellos; lf2p.lost_s = pmo.lost_n;
    for (kit = 0; kit < 128; ++kit)
      for (x = lf2p.owed[kit], lf2p.owed[kit] = 0; x; x >>= 1) lf2p.dropped += x & 1;
  }
  if (st.init && PORT_STATE == 1 && st.hello_n && st.hellos && !rui_quiet && !st.pend_hello && !lf2p.test)
    for (kit = 0; kit < 128; ++kit) {
      if (!lf2p.owed[kit]) continue;
      for (t = 0; !(lf2p.owed[kit] >> t & 1); ++t) {}
      g = lf2.gen;                     /* the words under one even gen (the MIDI task mid-write: owed, the next tick) */
      __asm__ volatile("" ::: "memory");
      m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = 0x17;
      m[7] = (uint8_t)kit; m[8] = (uint8_t)t;
      for (k = 0; k < 8; ++k) {
        x = lf2.tab[kit][t][k] >> 1;
        if (k == 3 && !(lf2.mask[kit] >> t & 1)) x = LF2P_OFF >> 1;
        m[9 + 2 * k] = (uint8_t)(x >> 7 & 0x7f); m[10 + 2 * k] = (uint8_t)(x & 0x7f);
      }
      m[25] = 0xf7;
      __asm__ volatile("" ::: "memory");
      if ((g & 1) || lf2.gen != g) { lf2p.held++; break; }
      if (send(m, 26)) { lf2p.owed[kit] &= (uint16_t)~(1u << t); lf2p.reports++; }
      break;
    }
  if (v && lp_pid(v) == LF2P_PAGE) {
    kit = ACTIVE_KIT & 127u;
    if (lf2.gen != lf2p.gen_seen || kit != lf2p.kit_seen) *((volatile uint8_t *)ctrl + 0x20) = 1;
    lf2p.gen_seen = lf2.gen; lf2p.kit_seen = kit;
  }
}

/* ---- vo: the owner of a shared voice (2026-12-22; 0025 design.md "The owner of a shared voice"). 0025's part of the
   audio interrupt tells a change (2D 01 1A <owners> <block>); here are the switch, 5A 01 0F <0 off, 1 on, 4 state>
   (answered 2D 01 10 0F <0>, malformed: refused), and the states: the same message with 40h set in the owners and the
   last block that ended as its block, so "these owners hold after that block". They go out
   - after an on, a state ask, a hello and when the port comes up: at once and after 50, 100 and 250 ms. The host learns from them how long a
     message takes (their block is the time they were read), and they bring a new or a deaf host up to date;
   - after a change: 20 ms (in the next UI tick then) and 250 ms after it, as a message can be lost in the sender's ring
     when the port drops for less than a UI tick, which neither side sees;
   - at once when the interrupt found the sender busy for 8 blocks (vo.owe).
   A state is only sent when no change waits in the interrupt and the last one is 10 blocks old: the host then tells by the blocks which
   of a change and a state is the newer one, whatever order they arrive in (it drops a state read within 8 blocks of
   the last change or before it). The switch stays on over a port drop, so a host is right again with the first tick after it, before any
   hello; it goes off with a quiet link (no Sidecar spoke for 10 s). A host that never asked and gets them ignores them. */
extern const volatile uint32_t voice_owner_track[2];
struct vo_st { uint32_t raw, at, seen, told, on, owe, sent, refused, gave; };   /* (0025's sfx.c) */
extern volatile struct vo_st vo;
/* vo's and prf's switches after a hello: UI ticks (4 s) for the host to ask again. Every Sidecar that knows an op asks for it at each hello, at once and
   six times in 3 s; one that does not (an older one on the same cable) is told nothing after that. Counted from the hello of a link that is up, so
   a drop alone never runs it out: with a drop every few seconds each new hello starts it again. */
#define OP_LEASE 80u
static const uint16_t vo_when[5] = {0, 30, 75, 150, 375};   /* blocks from `base`: 0, 20, 50, 100, 250 ms */
#define VO_ALL   0x1du
#define VO_AGAIN 0x12u
static struct { volatile uint32_t cmd; uint32_t seen, hellos, n, due, base, states, busy, down, asked; } vou;
/* answering 0F promises sqn's 2D 02 (the right next pattern: the host predicts a chain's first pass by it): never ship one without the other */
static void vo_cmd(uint32_t mode) { vou.cmd = ((vou.cmd >> 8) + 1) << 8 | mode; }   /* (the MIDI task) */
static void vo_tick(void) {
  uint32_t c = vou.cmd, b, r, i, el;
  uint8_t m[11];
  if (rui_quiet == 1) vo.on = 0;
  if (!st.init || PORT_STATE != 1 || rui_quiet) {
    vou.seen = c; vou.down = 1;        /* (a request is not kept for a later link) */
    return;
  }
  if (c != vou.seen) {
    vou.seen = c;
    c &= 0xff;
    if (c != 4) vo.on = c;
    vou.due = vo.on ? VO_ALL : 0;
    vou.base = SQ_BLK;
    vou.asked = 0; vou.hellos = st.hellos; vou.down = 0;   /* (this ask answers the hellos so far) */
  }
  if (!vo.on) return;
  if (vou.hellos != st.hellos) vou.asked = st.ticks | 1;   /* the hello of a link: the host asks again, or it is one that does not know the op */
  if (vou.asked && (int32_t)(st.ticks - vou.asked) >= (int32_t)OP_LEASE) { vou.asked = 0; vo.on = 0; return; }
  if (vou.down || vou.hellos != st.hellos) { vou.down = 0; vou.hellos = st.hellos; vou.due = VO_ALL; vou.base = SQ_BLK; }
  if (vou.n != vo.sent) { vou.n = vo.sent; vou.due |= VO_AGAIN; vou.base = vo.told; }
  if (vo.owe) { vo.owe = 0; vou.due |= 1; }
  if (!vou.due) return;
  b = SQ_BLK;
  r = voice_owner_track[1];
  el = b - vou.base;
  for (i = 0; !(vou.due >> i & 1); ++i) {}
  if (el < vo_when[i] || r != vo.raw || b - vo.told < 10 || SQ_BLK != b) return;   /* (a change waits: it tells) */
  --b;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = 0x1a;
  m[7] = (uint8_t)(0x40 | (r & 1) | (r >> 15 & 2) | (r >> 22 & 4) | (r >> 5 & 8));
  m[8] = (uint8_t)(b >> 7 & 0x7f); m[9] = (uint8_t)(b & 0x7f); m[10] = 0xf7;
  if (!send(m, 11)) { vou.busy++; return; }
  vou.states++;
  for (i = 0; i < 5; ++i)
    if (el >= vo_when[i]) vou.due &= ~(1u << i);
}

/* ---- prf: PERF on the Sidecar's parameters (2026-12-22; design.md "prf"). Stock keeps one final amount a PERF macro, 12 words at 0x8000e57c, and
   stores them in one place: perf_amount (0x400b90a4) calls 0x4011f698, whatever moved the macro (a pad and QUICK PERF: the UI task; a CC, an NRPN,
   5A 01 03: the MIDI task; Overbridge). The registry points that call at prf_amount, which makes the store and marks the macro. While a host asked
   for it (5A 01 0E <0 off, 1 on, 4 state>, answered 2D 01 10 0E <0>) the marked macros go out as
     2D 01 18 <0> <flags: 1 the macros muted> <mask hi5> <mask lo7> {<amount hi7> <amount lo7>} x n
   and only ever from a task: at the UI loop's top (prf_loop, before the loop waits for its next event: after each event it handled and 60 times a second),
   or at once from the task that set the amount when that is not the UI task (a busy project makes the UI late). At most one message a PRF_GAP blocks, a macro
   that leaves or reaches 0 after PRF_EDGE. All 12 go out (one message) after an on, a state ask, the port's return and a mute
   change, and once 250 ms after the last change (a message can be lost in the sender's ring when the port drops for a moment).
   The marks are cleared before the amounts are read, so a change in between is marked again; `in` keeps two tasks from building a message at the same
   time (the one that read first could send last): the second one leaves its marks to the UI loop. */
#define PRF_AMT   ((volatile uint16_t *)0x8000e57cu)
#define PRF_GAP   20u                 /* blocks between two messages: 13 ms, so 60 a second from the idle UI loop */
#define PRF_EDGE  12u                 /* 8 ms: a press from 0, a let-go to 0 */
#define PRF_WAIT  75u                 /* 50 ms: with more UI events queued those go first (the newest amounts), so long at most */
#define PRF_AGAIN 375u                /* 250 ms */
#define UI_QUEUED (*(const volatile uint32_t *)0x41943f58u)   /* the UI task's event queue: how many wait (its + 4) */
struct prf_st { uint32_t on, owed, edge, mark, blk, sent, refused, direct, isr, stray;
                volatile uint8_t in, mute, again, down; uint32_t uitcb, cmd, seen, hellos; uint16_t told[12];
                uint32_t tosend[4], ntab, rr, fast, kseen, kagain, pseen, asked; };   /* (the depths, below) */
volatile struct prf_st prf __attribute__((aligned(4)));
_Static_assert(__builtin_offsetof(struct prf_st, isr) == 32, "prf (prf_emu.py PRF_ISR)");
#define PRF_OR(f, v)  __asm__ volatile("or.l %1,%0" : "+m"(prf.f) : "d"((uint32_t)(v)))
#define PRF_AND(f, v) __asm__ volatile("and.l %1,%0" : "+m"(prf.f) : "d"((uint32_t)(v)))
static void prf_cmd(uint32_t mode) { prf.cmd = ((prf.cmd >> 8) + 1) << 8 | mode; }   /* (the MIDI task) */

/* any task but the UI's: as lm_send, without send_any's bookkeeping (the UI task's) */
static int32_t prf_send(const uint8_t *m, int32_t n) {
  if (PORT_STATE != 1 || rui_quiet || TX_SYSEX) return 0;
  if (!MUTEX_TRY(MIDI_MUTEX)) return 0;
  if (TX_SYSEX || TX_LEVEL + n + 64 > 4091 || !usb_free(4)) { MUTEX_GIVE(MIDI_MUTEX); return 0; }
  MIDI_SEND(n, m);
  MUTEX_GIVE(MIDI_MUTEX);
  return 1;
}
static void prf_out(uint32_t ui) __attribute__((noinline));
static void prf_out(uint32_t ui) {
  uint8_t m[36], *o = m + 11, was;
  uint32_t i, w, e, b = SQ_BLK, sr;
  if (b - prf.blk < (prf.edge ? PRF_EDGE : PRF_GAP)) return;
  __asm__ volatile("bset.b #0,(%1)\n  sne %0" : "=&d"(was) : "a"(&prf.in) : "cc", "memory");
  if (was) return;
  w = prf.owed & 0xfffu; e = prf.edge & 0xfffu;
  PRF_AND(edge, ~e);
  PRF_AND(owed, ~w);
  for (i = 0; i < 12; ++i)
    if (w >> i & 1) {
      uint32_t v = PRF_AMT[i];
      prf.told[i] = (uint16_t)v;
      *o++ = (uint8_t)(v >> 8 & 0x7f); *o++ = (uint8_t)(v >> 1 & 0x7f);
    }
  prf.mute = QP_MUTED != 0;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = 0x18; m[7] = 0;
  m[8] = prf.mute; m[9] = (uint8_t)(w >> 7); m[10] = (uint8_t)(w & 0x7f); *o++ = 0xf7;
  __asm__ volatile("move.w %%sr,%0" : "=d"(sr));
  if (sr & 0x700) prf.isr++;          /* (never: the tests read it) */
  if (!w || (ui ? send(m, (int32_t)(o - m)) : prf_send(m, (int32_t)(o - m)))) {
    if (w) { prf.blk = b; prf.sent++; if (!ui) prf.direct++; }
  } else {
    prf.refused++;
    PRF_OR(owed, w);
    PRF_OR(edge, e);
  }
  prf.in = 0;
}
static uint32_t prf_tabs(void);
static void prf_all(void) {
  if (!prf.owed) prf.mark = SQ_BLK;
  PRF_OR(owed, 0xfff);
}
/* any task: stock's store (0x4011f698: the value's low word) for perf_amount, the only caller */
void prf_amount(int32_t macro, int32_t value) {
  uint16_t v = (uint16_t)value, old = PRF_AMT[macro];
  PRF_AMT[macro] = v;
  if (!prf.on || v == old || (uint32_t)macro > 11u) return;
  if (!prf.owed) prf.mark = SQ_BLK;
  if (!old || !v) PRF_OR(edge, 1u << macro);
  PRF_OR(owed, 1u << macro);
  prf.again = 1;
  if (prf.uitcb && FP_TCB != prf.uitcb && PORT_STATE == 1 && !rui_quiet) prf_out(0);
}
/* The depths. A kit's performance list (live kit + 1950) holds 48 entries {depth 8.8, track, code, macro 0..11} for all parameters; those on
   the Sidecar's 10 fields (0029's sfu_codes) go to the host as the kit's table, ahead of its use, in the list's order, as stock clamps after each:
     2D 01 19 <kit> <num> <1 first part, 2 last> <n 0..10> {<track> <field, 40h: negative> <macro> <|depth|>} x n
   num: 1..127, another one with each change of the kit's table, 0: it has none. The UI tick looks at the active kit and two of the others (a round takes 3 s;
   8 a tick after a load, 0.8 s), 0029's set at once (prf_edit), and the kit copy's end. A change is a mark (tosend); the UI loop sends a table a pass, the active kit's first.
   A kit change. The interrupt puts 2D 01 1B <kit> <num> <flags: 1 the end, 2 muted> before the first 0x20 of the new kit and after the
   last (0025's sfx_block), so the host changes the values and the depths at once. For a pattern on another kit it sees the change itself. For
   a kit or project load the kit copy (0x4011f89e) has two detours (prf_push_a / _b): prf_kx.want asks for a begin at its start, and
   prf_kx.hold keeps the end back until the kit's table is out. After an on, a state ask and the port's return a group goes too, with every track.
   250 ms after a group the UI tick repeats what it said as a state (flags 4), should a drop of the port have swallowed it. */
struct prf_kx { uint32_t want, hold, ended, n, ports; }; /* (0025's sfx.c has the same) */
volatile struct prf_kx prf_kx __attribute__((aligned(16)));
volatile uint8_t prf_num[128];
static uint32_t prf_sig[128];
extern volatile uint8_t sfu_codes[10];
#define PRF_KITS ((const volatile uint8_t *)0x412558e3u)   /* live kit k at + 2531 k */
#define PRF_LIST 1950u
#define PRF_KIT  (*(const volatile int32_t *)0x800067b8u)  /* the active one */
static int32_t prf_field(uint32_t t, uint32_t c) {         /* the field of lock code c on track t, -1: not ours */
  int32_t j, a = t == 12 ? 0 : 8, b = t == 12 ? 8 : 10;
  if (t > 12 || c < 42) return -1;                         /* (sfu_codes are 1 until 0029's first tick) */
  for (j = a; j < b; ++j)
    if (c == sfu_codes[j]) return j - a;
  return -1;
}
static void prf_look(uint32_t k) {                         /* kit k's list against the last look */
  const volatile uint8_t *e = PRF_KITS + 2531u * k + PRF_LIST;
  uint32_t u = 0, i;
  for (i = 0; i < 48; ++i, e += 5) {
    if (e[4] > 11 || prf_field(e[2], e[3]) < 0) continue;
    u = ((u << 5 | u >> 27) ^ ((uint32_t)e[0] << 24 | (uint32_t)e[2] << 16 | (uint32_t)e[3] << 8 | e[4])) * 0x9e3779b1u;
    if (!u) u = 1;                                         /* (0: no entries) */
  }
  if (u == prf_sig[k]) return;
  prf_sig[k] = u;
  prf_num[k] = u ? (uint8_t)(prf_num[k] % 127u + 1u) : 0;
  __asm__ volatile("or.l %1,%0" : "+m"(prf.tosend[k >> 5]) : "d"(1u << (k & 31)));
}
static int32_t prf_tab(uint32_t k) {                       /* the UI task: kit k's whole table; 0: not now (from its first part again) */
  const volatile uint8_t *e = PRF_KITS + 2531u * k + PRF_LIST;
  uint8_t m[52], *o;
  uint32_t i = 0, n, first = 1;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = 0x19; m[7] = (uint8_t)k; m[8] = prf_num[k];
  do {
    for (n = 0, o = m + 11; i < 48 && n < 10; ++i, e += 5) {
      int32_t f = prf_field(e[2], e[3]), d = (int8_t)e[0];
      if (e[4] > 11 || f < 0) continue;
      if (d < 0) { f |= 0x40; d = d < -127 ? 127 : -d; }
      *o++ = e[2]; *o++ = (uint8_t)f; *o++ = e[4]; *o++ = (uint8_t)d;
      ++n;
    }
    m[9] = (uint8_t)(first | (i >= 48 ? 2u : 0u)); m[10] = (uint8_t)n; *o++ = 0xf7;
    if (!send(m, (int32_t)(o - m))) return 0;
    first = 0;
  } while (i < 48);
  prf.ntab++;
  return 1;
}
#define PRF_OWES(k) (prf.tosend[(k) >> 5] >> ((k) & 31) & 1)
/* the UI task: a table that is owed, the active kit's first; then the end of a kit load may go. 1: one went */
static uint32_t prf_tabs(void) {
  uint32_t a = (uint32_t)PRF_KIT & 127u, k = a, w;
  if (!PRF_OWES(a)) {
    for (w = 0; w < 4 && !prf.tosend[w]; ++w) {}
    if (prf_kx.hold == 2) prf_kx.hold = 0;
    if (w == 4) return 0;
    for (k = w << 5; !PRF_OWES(k); ++k) {}
  }
  __asm__ volatile("and.l %1,%0" : "+m"(prf.tosend[k >> 5]) : "d"(~(1u << (k & 31))));   /* (before the list is read) */
  if (!prf_tab(k)) {
    __asm__ volatile("or.l %1,%0" : "+m"(prf.tosend[k >> 5]) : "d"(1u << (k & 31)));
    return 0;
  }
  if (k == a && prf_kx.hold == 2) prf_kx.hold = 0;
  return 1;
}
static void prf_scan(void) {
  uint32_t i, n = 2;
  if ((uint32_t)PRF_KIT < 128u) prf_look((uint32_t)PRF_KIT);
  if (prf.fast) { n = 8; prf.fast -= 8; }
  for (i = 0; i < n; ++i) prf_look(prf.rr++ & 127u);
  /* what the last group said, once more */
  if (prf.kseen != prf_kx.n) { prf.kseen = prf_kx.n; prf.kagain = 1; }
  if (prf.kagain && SQ_BLK - prf_kx.ended >= PRF_AGAIN) {
    uint8_t m[11];
    uint32_t c = prf_kx.want, g = prf_kx.n, k = (uint32_t)PRF_KIT & 127u;
    m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x2d; m[5] = 0x01; m[6] = 0x1b; m[7] = (uint8_t)k; m[8] = prf_num[k];
    m[9] = (uint8_t)(4u | (QP_MUTED ? 2u : 0u)); m[10] = 0xf7;
    if (c == prf_kx.want && g == prf_kx.n && k == ((uint32_t)PRF_KIT & 127u) && send(m, 11)) prf.kagain = 0;
  }
}
/* a begin .. end asked of the interrupt: the count, then 0025's stub awake */
#define PRF_GROUP() do { __asm__ volatile("addq.l #1,%0" : "+m"(prf_kx.want)); \
                         __asm__ volatile("or.l %0,hook_gate+8" : : "d"(0x8000u) : "memory"); } while (0)
static void prf_every(uint32_t tabs) {                     /* the UI tick: a group with every track, and (tabs) every table that is not empty */
  uint32_t k;
  for (k = 0; tabs && k < 128; ++k)
    if (prf_num[k]) __asm__ volatile("or.l %1,%0" : "+m"(prf.tosend[k >> 5]) : "d"(1u << (k & 31)));
  if (tabs) prf.fast = 128;
  PRF_GROUP();
  SFX_RESEND();
}
void prf_edit(void) {                                      /* 0029's sfu_perf_set (the UI task): the depth just set */
  if (prf.on && (uint32_t)PRF_KIT < 128u) prf_look((uint32_t)PRF_KIT);
}
/* the kit copy (0x4011f89e, a task's): near its entry, and when the audio tables are the new kit's */
void prf_push_in(void) {
  if (!prf.on) return;
  prf_kx.hold = 1;
  PRF_GROUP();
}
void prf_push_out(void) {
  if (!prf.on) prf_kx.hold = 0;
  if (!prf_kx.hold) return;
  if ((uint32_t)PRF_KIT < 128u) prf_look((uint32_t)PRF_KIT);
  prf.fast = 128;
  prf_kx.hold = 2;                                         /* until the table is out: prf_tabs */
  if (FP_TCB == prf.uitcb && PORT_STATE == 1 && !rui_quiet) prf_tabs();
}
/* the kit copy (kit_push): two detours in it, as core-ar2 has its entry (8 B, rejoined at 0x4011f8a6): right there `movea.l 28(%sp),%a2; clr.l %d2`,
   rejoin 0x4011f8ac; and after the PERF table, its last own call, `move.l %a2,52(%sp); movem.l 24(%sp),%d2-%d3/%a2-%a5`, rejoin 0x4011f92a (the stack given
   back, then the scene's part as a tail call). Nothing pc-relative, no branch into either; d0-d1/a0-a1 are free at both */
__asm__(
    "  .text\n"
    "  .globl prf_push_a, prf_push_b\n"
    "  .align 2\n"
    "prf_push_a:\n"
    "  jsr prf_push_in\n"
    "  movea.l 28(%sp),%a2\n"
    "  clr.l %d2\n"
    "  jmp 0x4011f8ac\n"
    "prf_push_b:\n"
    "  jsr prf_push_out\n"
    "  move.l %a2,52(%sp)\n"
    "  movem.l 24(%sp),%d2-%d3/%a2-%a5\n"
    "  jmp 0x4011f92a\n");
/* the UI loop's top: its `jsr 0x40001444` at 0x400a468c (the event queue's receive, which waits) goes by prf_recv (registry: the 4-byte target). The
   argument stays on the stack for it; d0-d1/a0-a1 are free, as for any call. Nothing owed: a few compares */
__asm__(
    "  .text\n"
    "  .globl prf_recv\n"
    "  .align 2\n"
    "prf_recv:\n"
    "  tst.l prf\n"
    "  beq.s 1f\n"
    "  jsr prf_loop\n"
    "1:\n"
    "  jmp 0x40001444\n");
void prf_loop(void) {
  if (!prf.on || PORT_STATE != 1 || rui_quiet) return;
  if (prf.mute != (QP_MUTED != 0)) prf_all();
  if (prf.owed && (!UI_QUEUED || SQ_BLK - prf.mark >= PRF_WAIT)) prf_out(1);
  prf_tabs();
}
static void prf_tick(void) {
  uint32_t c = prf.cmd, i;
  prf.uitcb = FP_TCB;
  if (rui_quiet == 1) prf.on = 0;     /* (no Sidecar spoke for 10 s; the switch stays on over a port drop) */
  if (!st.init || PORT_STATE != 1 || rui_quiet) {
    prf.seen = c; prf.down = 1;       /* (a request is not kept for a later link) */
    return;
  }
  if (c != prf.seen) {
    prf.seen = c;
    c &= 0xff;
    if (c != 4) prf.on = c;
    if (prf.on) { prf_all(); prf.again = 1; prf_every(1); }
    prf.asked = 0; prf.hellos = st.hellos; prf.down = 0; prf.pseen = prf_kx.ports;
  }
  if (!prf.on) return;
  if (prf.hellos != st.hellos) { prf.hellos = st.hellos; prf.asked = st.ticks | 1; }   /* (the host asks at the hello: that brings everything) */
  if (prf.asked && (int32_t)(st.ticks - prf.asked) >= (int32_t)OP_LEASE) { prf.asked = 0; prf.on = 0; return; }
  if (prf.down || prf.pseen != prf_kx.ports) {
    /* the port is back. A drop this tick saw: the amounts and the kit now, the tables with the host's ask at the hello to come (no hello yet:
       port_ticks). A shorter one, which only 0025 saw, has no hello: the tables too, as one can have been lost in the ring */
    uint32_t t = !prf.down && st.port_ticks > HELLO_TICKS;
    prf.down = 0; prf.pseen = prf_kx.ports;
    prf_all(); prf.again = 1;
    prf_every(t);
  }
  prf_scan();
  if (prf.again && !prf.owed && SQ_BLK - prf.blk >= PRF_AGAIN) { prf.again = 0; prf_all(); }
  if (!prf.owed)                      /* the net: an amount changed by no path above (none is known) */
    for (i = 0; i < 12; ++i)
      if (PRF_AMT[i] != prf.told[i]) { prf.stray++; prf_all(); break; }
}
