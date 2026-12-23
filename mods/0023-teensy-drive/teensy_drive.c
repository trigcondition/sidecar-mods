/* Mod 0023 - the Sidecar's SD card as a folder SIDECAR in the Rytm's own file
 * browser (design.md), through core-ar2's mod folders (analog-rytm-mk2/drive.h,
 * core 0.15+): mod.toml contributes td_folder to core_drive_folders, and core
 * owns every stock filesystem site this needs - readdir, the node calls, the
 * guards that keep the folder read-only, LOAD TO PROJ's file reference and the
 * load. This file keeps the listings (asked for over SysEx, cached) and answers
 * core's four calls from the cache; it never waits.
 *   list(folder)        the cached count, or -1 (the ask goes out)
 *   entry(folder, i, e) entry i of the cached listing
 *   parent(folder)      the cached listing's parent
 *   load(folder, i)     LOAD TO PROJ: 10 <project>, 0F <folder> <file> (the pool)
 * Nothing here writes to the card.
 */
#include <stdint.h>
#include <analog-rytm-mk2/drive.h>   /* core-ar2's SDK (build.sh: -I the pinned elekloader's sdk/include) */

#define TD __attribute__((section(".td")))
#define TDD __attribute__((section(".tdd")))   /* constant data */
#define TDS __attribute__((section(".tds")))   /* the cache (written) */
#define TD2 __attribute__((section(".td2"), noinline))   /* the Sidecar side: ask, 0E */

/* The Sidecar's listings. Core reads a folder in one go (the browser's fill, UI task) and must not wait: the first
 * read of a folder not in the cache sends 0D and answers -1 (empty); when the 0E listing is complete, td_sysex
 * (MIDI task) calls core_drive_refill and core reads the folder again at the browser's next UI tick. One folder is
 * cached at a time, up to kCap entries, in a buffer from the firmware's allocator (0x400829d4).
 *   Rytm -> Sidecar  F0 7D 52 54 0D <folder hi> <lo> F7
 *   Sidecar -> Rytm  F0 7D 52 54 0E <folder hi lo> <parent hi lo> <first hi lo>
 *                    <total hi lo> { <kind> <id hi lo> <size 4 x 7 bits, high
 *                    first> <name length> <name> } F7
 * kind 1: a subfolder (id: its folder number), 0: a file (id: its position).
 * Folder numbers are the Sidecar index's (0: /Samples = SIDECAR). The SysEx
 * reaches td_sysex through 0022's router, which calls the hook in the mailbox at
 * 0x401b9a74 (magic 'TDRV', registry patches) when it is there. The mailbox is
 * 12 B with slots=1: magic, td_hook (0E listings, 14 pool tables; MIDI task) and
 * td_pool_tab (0021's pool knobs read the project's pool table through it, UI
 * task). */
#define kCap 512
#define NEW ((void *(*)(uint32_t))0x400829d4u)
typedef void (*void_fn)(void);
typedef void (*send_fn)(int32_t len, const uint8_t *data);
/* At least n free USB requests (free list 0x413db390, next at +52): else the
   sender waits for the host, freezing this task (review 2026-10-09). */
#define USB_FREE(n) td_usb_free(n)
int td_usb_free(int n);
#define MIDI_LOCK    ((void_fn)0x40002914u)
#define MIDI_UNLOCK  ((void_fn)0x40002924u)
#define USB_MIDI_SEND ((send_fn)0x400029e0u)

struct tentry { uint8_t kind, pad; uint16_t id; uint32_t size; char name[24]; };   /* 32 B */
struct tcache {
  uint16_t folder, parent, total, received;
  uint8_t valid, pad[3];
  uint32_t t_ask;                    /* US_NOW() of the last 0D sent */
  struct tentry *e;
};
/* The audio block counter, 1500 a second (48 kHz / 32) [measured, OS 1.73: +1500 per 200M instructions; 0021's
   US_NOW]: the clock of the asks. */
#define US_NOW() (*(volatile const uint32_t *)0x419ca2acu)
#define ASK_BLOCKS 1500u                     /* 1 s: a folder not (fully) answered is asked again at most this often */
int td_sysex(const uint8_t *d, int32_t len);
int td_hook(const uint8_t *d, int32_t len);   /* 0E -> td_sysex, 14 -> the pool */
#if TD_SLOTS   /* build param slots: 1 with 0021's user slots (td_pool_tab in the mailbox's third word) */
struct pslot;
struct pslot *td_pool_tab(void);   /* the project's pool table for 0021's pool knobs (below) */
#define TD_POOL_TAB
#else
#define TD_POOL_TAB static
#endif
struct tcache td_cache TDS = {0, 0, 0, 0, 0, {0, 0, 0}, 0, 0};

static const char td_teensy[] TDD = "SIDECAR";   /* the folder's name (1021: was TEENSY) */

int32_t td_list(uint32_t f);
int32_t td_entry(uint32_t f, uint32_t i, struct core_drive_entry *e);
int32_t td_parent(uint32_t f);
int32_t td_load(uint32_t f, uint32_t i);
const struct core_drive_folder td_folder TDD = {td_teensy, td_list, td_entry, td_parent, td_load};

__attribute__((section(".td5"), noinline)) static void td_ask(uint32_t f) {
  uint8_t m[8] = {0xf0, 0x7d, 0x52, 0x54, 0x0d, (uint8_t)((f >> 7) & 0x7f), (uint8_t)(f & 0x7f), 0xf7};
  if (!USB_FREE(4)) return;
  MIDI_LOCK();
  USB_MIDI_SEND(8, m);
  MIDI_UNLOCK();
}

/* The cache's 16 KB, from the firmware's allocator on first use; 0: none. */
__attribute__((section(".td5"), noinline)) static int td_alloc(void) {
  struct tcache *c = &td_cache;
  int k;
  if (!c->e) {
    uint32_t *w = (uint32_t *)NEW(kCap * sizeof(struct tentry));
    if (!w) return 0;
    for (k = 0; k < kCap * (int)sizeof(struct tentry) / 4; ++k) w[k] = 0;
    c->e = (struct tentry *)w;
  }
  return 1;
}

/* Folder f asked for: the cache emptied for it, 0D out (never waits). td_sysex (MIDI task) may run between any two
   of these stores: the folder is first set to none (0xffff, no 0E matches it) and set to f only after the rest, so an
   0E of the old folder or an early one of f never fills a half-reset cache. */
__attribute__((section(".td5"), noinline)) static void td_start(uint32_t f, uint32_t now) {
  struct tcache *c = &td_cache;
  c->folder = 0xffff;
  __asm__ volatile("" ::: "memory");
  c->valid = 0;
  c->received = 0;
  c->total = 0xffff;
  c->t_ask = now;
  __asm__ volatile("" ::: "memory");
  c->folder = (uint16_t)f;
  td_ask(f);
}

/* core's list(f), UI task: the entries cached for f, or -1 (none yet). Core calls it at every read of the folder and
   of its rows' sizes, and for folder 0 when the +Drive root is listed, which asks for SIDECAR ahead of the user's
   YES. A folder not cached is asked for at once, then again at most once a second until its listing is complete. */
TD int32_t td_list(uint32_t f) {
  struct tcache *c = &td_cache;
  uint32_t now = US_NOW();
  if (f > 0x3fe || !td_alloc()) return -1;   /* core's folder numbers end at 1022 */
  if (c->folder != f) {
    td_start(f, now);
    return -1;
  }
  if (c->valid && c->received >= c->total) return c->received;
  if (now - c->t_ask > ASK_BLOCKS) {
    if (c->valid) {                     /* a part came: keep it, ask for the rest again */
      c->t_ask = now;
      td_ask(f);
    } else {
      td_start(f, now);
    }
  }
  return c->valid ? c->received : -1;
}

/* core's entry(f, i, e): the cached subfolders and files, as the Sidecar listed them. */
TD int32_t td_entry(uint32_t f, uint32_t i, struct core_drive_entry *e) {
  struct tcache *c = &td_cache;
  struct tentry *t;
  if (!c->valid || !c->e || c->folder != f || i >= c->received || i >= kCap) return 1;
  t = &c->e[i];
  e->name = t->name;                    /* NUL-terminated (td_sysex keeps 23 characters at most) */
  e->size = t->size;
  e->folder = t->kind ? (int32_t)(t->id & 0x3ff) : -1;
  return 0;
}

/* core's parent(f): where ".." goes; -1 the +Drive's root. */
TD int32_t td_parent(uint32_t f) {
  struct tcache *c = &td_cache;
  return (f && c->valid && c->folder == f) ? (int32_t)c->parent : -1;
}

/* 0E from the Sidecar (through 0022's router): entries into the cache; a complete listing is shown at once. */
TD2 int td_sysex(const uint8_t *d, int32_t len) {
  struct tcache *c = &td_cache;
  uint32_t f, first, total, k;
  int32_t p;
  if (len < 14 || d[4] != 0x0e || !c->e) return 0;
  f = (uint32_t)d[5] << 7 | d[6];
  first = (uint32_t)d[9] << 7 | d[10];
  total = (uint32_t)d[11] << 7 | d[12];
  if (f != c->folder) return 1;              /* not the folder being read */
  c->parent = (uint16_t)(((uint32_t)d[7] << 7 | d[8]) & 0x3ff);
  c->total = (uint16_t)(total < kCap ? total : kCap);
  for (p = 13, k = first; p + 8 <= len - 1; ++k) {
    struct tentry *e;
    uint32_t n, j;
    if (k >= kCap) break;
    e = &c->e[k];
    e->kind = d[p];
    e->id = (uint16_t)((uint32_t)d[p + 1] << 7 | d[p + 2]);
    e->size = (uint32_t)d[p + 3] << 21 | (uint32_t)d[p + 4] << 14 | (uint32_t)d[p + 5] << 7 | d[p + 6];
    n = d[p + 7];
    p += 8;
    for (j = 0; j < n && j < 23 && p + (int32_t)j < len - 1; ++j) e->name[j] = (char)d[p + j];
    e->name[j] = 0;
    p += n;
    if (k + 1 > c->received) c->received = (uint16_t)(k + 1);
  }
  __asm__ volatile("" ::: "memory");
  if (f != c->folder) {                      /* td_start (UI task) ran meanwhile: leave its reset as it set it */
    c->received = 0;
    c->total = 0xffff;
    return 1;
  }
  c->valid = 1;
  if (c->received >= c->total) core_drive_refill(&td_folder, (int32_t)f);
  return 1;
}

/* ---------------------------------------------------------------------------
 * LOAD TO PROJ on SIDECAR files adds them to the Sidecar's pool (the "static"
 * list, streamed from its card) instead of the Rytm's memory ("flex"). Core's
 * LOAD TO PROJ job asks td_load(folder, i) for each ticked file of the folder:
 * nonzero takes it (core's reference counts as loaded in stock's "N SAMPLES
 * LOADED", nothing read, no Rytm sample memory used), 0 refuses it. Core keeps
 * the folder read-only (no path, CREATE DIR, RENAME, DELETE, MOVE, UPLOAD; no
 * real root entry named SIDECAR) and none of its files reaches stock's loader.
 * ------------------------------------------------------------------------- */

/* 10 <name>: the active project (16 bytes at 0x407c89d3, up to 15 characters
   [measured]), so the Sidecar adds to that project's pool. 0021 sends it too. */
#define TD4 __attribute__((section(".td4"), noinline))
TD4 static void td_project(void) {
  const volatile uint8_t *name = (const volatile uint8_t *)0x407c89d3u;
  uint8_t m[22];
  int i, n = 5;
  m[0] = 0xf0; m[1] = 0x7d; m[2] = 0x52; m[3] = 0x54; m[4] = 0x10;
  for (i = 0; i < 15 && name[i]; ++i) m[n++] = name[i] & 0x7f;
  m[n++] = 0xf7;
  if (!USB_FREE(4)) return;
  MIDI_LOCK();
  USB_MIDI_SEND(n, m);
  MIDI_UNLOCK();
}

/* core's load(f, i): file i of the cached folder f -> 0F <folder hi lo> <file hi lo> (the file's id in the Sidecar's
   listing, not its row). Refused (0) when the host is not reading (the load fails visibly) or the row is not a cached
   file. */
__attribute__((section(".td5"), noinline)) int32_t td_load(uint32_t f, uint32_t i) {
  struct tcache *c = &td_cache;
  uint32_t e;
  if (!c->valid || !c->e || c->folder != f || i >= c->received || i >= kCap || c->e[i].kind) return 0;
  e = c->e[i].id;
  if (!USB_FREE(4)) return 0;
  td_project();
  {
    uint8_t m[10] = {0xf0, 0x7d, 0x52, 0x54, 0x0f, (uint8_t)((f >> 7) & 0x7f), (uint8_t)(f & 0x7f),
                     (uint8_t)((e >> 7) & 0x7f), (uint8_t)(e & 0x7f), 0xf7};
    MIDI_LOCK();
    USB_MIDI_SEND(10, m);
    MIDI_UNLOCK();
  }
  return 1;
}

/* A browser row's or a picked reference's id -> the Sidecar file's folder and id (its id in the listing), 0 when the
   id is not one of SIDECAR's cached files. Core numbers a mod folder's entries 0x7E000000 | slot << 21 | 1 << 20 (a
   file) | folder << 10 | index (core-ar2 0.15..0.22 drive.c, not in the SDK header; design.md "core's ids"), slot
   being the folder's place among the core_drive_folders entries core shows (the same rules as its count(): a valid
   name, list and entry given, the first of one name, at most 8). */
extern const struct core_drive_folder *const core_drive_folders[];

__attribute__((section(".td5"), noinline)) static int td_lower(int ch) {
  return ch >= 'A' && ch <= 'Z' ? ch + 32 : ch;
}

__attribute__((section(".td5"), noinline)) static int td_same(const char *a, const char *b) {
  while (*b) {
    if (td_lower((uint8_t)*a) != td_lower((uint8_t)*b)) return 0;
    a++, b++;
  }
  return *a == 0;
}

/* SIDECAR's slot in core's folders, -1 none (worked out once: the table is fixed after boot). */
__attribute__((section(".td5"), noinline)) static int32_t td_slot(void) {
  static int8_t slot TDS = -2;
  const struct core_drive_folder *seen[8];
  uint32_t k, n = 0, j;
  if (slot != -2) return slot;
  slot = -1;
  for (k = 0; core_drive_folders[k] && n < 8; ++k) {
    const struct core_drive_folder *d = core_drive_folders[k];
    const char *s = d->name;
    int ok = s && s[0] && d->list && d->entry && !td_same(s, "mods");
    for (j = 0; ok && s[j]; ++j)
      if (j >= 23 || s[j] == '/') ok = 0;
    for (j = 0; ok && j < n; ++j)
      if (td_same(s, seen[j]->name)) ok = 0;
    if (!ok) continue;
    if (d == &td_folder) {
      slot = (int8_t)n;
      break;
    }
    seen[n++] = d;
  }
  return slot;
}

__attribute__((section(".td5"), noinline)) static int td_file_of(uint32_t id, uint32_t *f, uint32_t *e) {
  struct tcache *c = &td_cache;
  uint32_t i = id & 0x3ff;
  int32_t s = td_slot();
  if ((id & 0xFF000000u) != 0x7E000000u || !(id & 0x00100000u) || s < 0 || ((id >> 21) & 7) != (uint32_t)s) return 0;
  *f = (id >> 10) & 0x3ff;
  if (!c->valid || !c->e || c->folder != *f || i >= c->received || i >= kCap || c->e[i].kind) return 0;
  *e = c->e[i].id;
  return 1;
}

/* ---------------------------------------------------------------------------
 * The project's Teensy pool in the stock slot list (2026-10-09; research:
 * rytm-emu docs/smpl-slot-list-research.md). On a DSP SAMPLE track (0021,
 * machine 45) the SMPL page's SMP knob is stock's record 41, so it opens the
 * stock slot list ("0:OFF", "1:name", "2:---", ..). Six of the list's and the
 * slot browser's calls come here (registry patches); on that track they answer
 * with the Teensy pool instead of the Rytm's sample slots:
 *   0x400e3c54  row label, slot empty?       td_empty: the pool slot's
 *   0x400e3cae  row label, slot name         td_name_entry: its name
 *   0x400e44ba  YES: slot empty?             td_empty (empty: the browser)
 *   0x400e45e8  YES/FUNC+YES: new browser    td_browse_entry: slot | 0x1000
 *   0x400e38c8  the browser's slot file      td_slotref_entry: none for
 *                                            | 0x1000 (opens at the root)
 *   0x400e60ac  a row's ">N" mark            td_mark_entry: a SIDECAR file's
 *                                            pool slot
 * Picking a SIDECAR file in such a browser reaches the slot browser's call of
 * the load (0x400e3ab4, td_pick_entry) with slot | 0x1000: td_assign sends
 * 10 <project> and 12 <slot> <f hi lo> <e hi lo>, and puts the file in the
 * table at once. Any other pick goes on to the load (core's site there). The
 * Teensy keeps the pool (slot N = line N-1 of its pool file) and pushes the
 * table: 14 <replace> <count> {<slot> <f hi lo> <e hi lo> <13 name bytes>};
 * asked for with 13 when a list draws a table that is missing or another
 * project's. The table (128 x 18 B) comes from the firmware's allocator, in the
 * UI task (td_pool_sysex, in the MIDI task, drops a table that is not there:
 * the next draw asks again).
 * ------------------------------------------------------------------------- */
#define TD5 __attribute__((section(".td5"), noinline))
#define TD6 __attribute__((section(".td6")))
#define SEL_TRACK (*(volatile uint8_t *)0x41318982u)
#define MACHINE(t) (((volatile uint8_t *)0x8000ea00u)[t])
#define DSPS_MACHINE 45
#define PROJECT ((const volatile uint8_t *)0x407c89d3u)
#define POOL_SLOT 0x1000u
#define NO_FILE 0x3fffu

struct pslot { uint16_t f, e; char name[14]; };   /* 18 B; name[0] 0: empty */
struct pool {
  struct pslot *s;            /* 128, from the allocator */
  uint8_t valid, wait, pad[2];
  uint8_t proj[16];           /* the project the table is for */
};
struct pool td_pool TD6 = {0, 0, 0, {0, 0}, {0}};

TD5 int td_pool_ctx(void) {
  uint8_t t = SEL_TRACK;
  return t < 12 && MACHINE(t) == DSPS_MACHINE;
}

TD5 int td_usb_free(int n) {
  const volatile uint32_t *h = *(const volatile uint32_t *const volatile *)0x413db390u;
  while (n-- > 0) {
    if (!h) return 0;
    h = (const volatile uint32_t *)h[13];
  }
  return 1;
}

TD5 static void td_send(const uint8_t *m, int32_t n) {
  if (!USB_FREE(4)) return;
  MIDI_LOCK();
  USB_MIDI_SEND(n, m);
  MIDI_UNLOCK();
}

/* The table, current or asked for (once in ~200 draws while it is not). */
TD5 TD_POOL_TAB struct pslot *td_pool_tab(void) {
  struct pool *q = &td_pool;
  int k, same = 1;
  if (!q->s) {
    uint32_t *w = (uint32_t *)NEW(128 * sizeof(struct pslot));
    if (!w) return 0;
    for (k = 0; k < 128 * (int)sizeof(struct pslot) / 4; ++k) w[k] = 0;
    q->s = (struct pslot *)w;
  }
  for (k = 0; k < 16; ++k)
    if (q->proj[k] != PROJECT[k]) same = 0;
  if (!same) q->valid = 0;
  if (!q->valid) {
    if (q->wait) {
      --q->wait;
    } else {
      static const uint8_t ask[6] TDD = {0xf0, 0x7d, 0x52, 0x54, 0x13, 0xf7};
      for (k = 0; k < 16; ++k) q->proj[k] = PROJECT[k];
      q->wait = 200;
      td_project();
      td_send(ask, 6);
    }
  }
  return q->s;
}

/* 14 from the Teensy (MIDI task, through 0022's router and td_sysex). */
TD5 int td_pool_sysex(const uint8_t *d, int32_t len) {
  struct pool *q = &td_pool;
  int32_t p, n, k, j;
  if (len < 8 || !q->s) return 1;
  if (d[5]) {
    for (k = 0; k < 128; ++k) q->s[k].name[0] = 0;
    q->valid = 1;
  }
  n = d[6];
  for (p = 7, k = 0; k < n && p + 18 <= len - 1; ++k, p += 18) {
    struct pslot *e;
    if (d[p] == 0 || d[p] > 127) continue;
    e = &q->s[d[p]];
    e->f = (uint16_t)((uint32_t)d[p + 1] << 7 | d[p + 2]);
    e->e = (uint16_t)((uint32_t)d[p + 3] << 7 | d[p + 4]);
    for (j = 0; j < 13 && d[p + 5 + j]; ++j) e->name[j] = (char)d[p + 5 + j];
    e->name[j] = 0;
    if (!j) e->name[0] = '?', e->name[1] = 0;   /* a slot in use shows */
  }
  return 1;
}

TD5 int td_hook(const uint8_t *d, int32_t len) {
  return d[4] == 0x14 ? td_pool_sysex(d, len) : td_sysex(d, len);
}

/* 0x400b8126(acc, i) on the list's two call sites: is slot i empty? */
int32_t td_empty_stock(void *acc, int32_t i);
TD5 int32_t td_empty(void *acc, int32_t i) {
  struct pslot *s;
  if (!td_pool_ctx()) return td_empty_stock(acc, i);
  if (i == 0) return 0;
  if (i < 0 || i > 127) return 1;
  s = td_pool_tab();
  return !s || !s[i].name[0];
}

/* The label's name of slot i, 0: stock's (OFF, the Rytm's slot names). */
TD5 const char *td_pool_name(int32_t i) {
  struct pslot *s;
  if (i <= 0 || i > 127 || !td_pool_ctx()) return 0;
  s = td_pool_tab();
  return s && s[i].name[0] ? s[i].name : 0;
}

/* A mod entry's row mark: on a DSP SAMPLE track the pool slot holding SIDECAR file id (first one), else -1. */
TD5 int32_t td_mark(uint32_t id) {
  struct pslot *s = td_pool.s;
  uint32_t f, e;
  int32_t k;
  if (!s || !td_pool_ctx() || !td_file_of(id, &f, &e)) return -1;
  for (k = 1; k < 128; ++k)
    if (s[k].name[0] && s[k].f == f && s[k].e == e) return k;
  return -1;
}

/* A file picked in a pool slot's browser: a SIDECAR file goes into the slot
   (12 to the Sidecar, and the table at once); a +Drive file is refused (0). */
TD5 int32_t td_assign(const uint32_t *ref, uint32_t slot) {
  uint32_t f, e, k;
  struct pslot *s;
  slot &= 0x7f;
  if (!ref || slot == 0 || !td_file_of(ref[0], &f, &e)) return 0;
  td_project();
  {
    uint8_t m[11] = {0xf0, 0x7d, 0x52, 0x54, 0x12, (uint8_t)slot, (uint8_t)((f >> 7) & 0x7f), (uint8_t)(f & 0x7f),
                     (uint8_t)((e >> 7) & 0x7f), (uint8_t)(e & 0x7f), 0xf7};
    td_send(m, 11);
  }
  s = td_pool_tab();
  if (s) {
    struct tcache *c = &td_cache;
    s[slot].f = (uint16_t)f;
    s[slot].e = (uint16_t)e;
    s[slot].name[0] = '?';
    s[slot].name[1] = 0;
    if (c->valid && c->e && c->folder == f)
      for (k = 0; k < c->received && k < kCap; ++k)
        if (c->e[k].kind == 0 && c->e[k].id == e) {
          int j;
          for (j = 0; j < 13 && c->e[k].name[j]; ++j) s[slot].name[j] = c->e[k].name[j];
          s[slot].name[j] = 0;
          break;
        }
  }
  return 1;
}

__asm__(
    "  .section .td5,\"ax\"\n"
    "  .align 2\n"
    /* The slot browser's pick, its jsr 0x400b712e(manager, &ref, slot): a pool
       slot's pick (slot | 0x1000) is td_assign's, any other the load's */
    "  .globl td_pick_entry\n"
    "td_pick_entry:\n"
    "  movel %sp@(12),%d0\n"
    "  andil #0x1000,%d0\n"
    "  jeq 4f\n"
    "  movel %sp@(12),%sp@-\n"
    "  movel %sp@(12),%sp@-\n"
    "  jsr td_assign\n"
    "  addql #8,%sp\n"
    "  rts\n"
    "4:\n"
    "  jmp 0x400b712e\n"
    /* 0x400b8126(acc, i): stock's own first instructions, then back in */
    "  .globl td_empty_stock\n"
    "td_empty_stock:\n"
    "  moveq #127,%d1\n"
    "  movel %sp@(8),%d0\n"
    "  jmp 0x400b812c\n"
    /* 0x400b80ae(acc, i), the std::string out in a0: the pool's name, or stock */
    "  .globl td_name_entry\n"
    "td_name_entry:\n"
    "  movel %a0,%sp@-\n"
    "  movel %sp@(12),%sp@-\n"
    "  jsr td_pool_name\n"
    "  addql #4,%sp\n"
    "  moveal %sp@+,%a0\n"
    "  tstl %d0\n"
    "  jne 1f\n"
    "  jmp 0x400b80ae\n"
    "1:\n"
    "  subql #4,%sp\n"               /* the allocator byte 0x401bcd4c wants */
    "  movel %a0,%sp@-\n"
    "  pea %sp@(4)\n"
    "  movel %d0,%sp@-\n"
    "  movel %a0,%sp@-\n"
    "  jsr 0x401bcd4c\n"
    "  lea %sp@(12),%sp\n"
    "  movel %sp@+,%d0\n"
    "  addql #4,%sp\n"
    "  rts\n"
    /* 0x400e37fe(browser, slot): the pool's slots marked */
    "  .globl td_browse_entry\n"
    "td_browse_entry:\n"
    "  jsr td_pool_ctx\n"
    "  tstl %d0\n"
    "  jeq 2f\n"
    "  movel %sp@(8),%d0\n"
    "  oril #0x1000,%d0\n"
    "  movel %d0,%sp@(8)\n"
    "2:\n"
    "  jmp 0x400e37fe\n"
    /* 0x400b7228(project, slot), the 16-byte file reference out in a0: none
       (-1, as 0x4027c1e8) for a pool slot */
    "  .globl td_slotref_entry\n"
    "td_slotref_entry:\n"
    "  movel %sp@(8),%d0\n"
    "  andil #0x1000,%d0\n"
    "  jne 3f\n"
    "  jmp 0x400b7228\n"
    "3:\n"
    "  moveq #-1,%d0\n"
    "  movel %d0,%a0@\n"
    "  clrl %a0@(4)\n"
    "  clrl %a0@(8)\n"
    "  clrl %a0@(12)\n"
    "  movel %a0,%d0\n"
    "  rts\n"
    /* 0x400b8348(accessor, reference by value): a mod entry's mark is td_mark's
       (a SIDECAR file's pool slot, else none) */
    "  .globl td_mark_entry\n"
    "td_mark_entry:\n"
    "  movel %sp@(8),%d0\n"
    "  andil #0xFF000000,%d0\n"
    "  cmpil #0x7E000000,%d0\n"
    "  jeq 4f\n"
    "  jmp 0x400b8348\n"
    "4:\n"
    "  movel %sp@(8),%sp@-\n"
    "  jsr td_mark\n"
    "  addql #4,%sp\n"
    "  rts\n");

