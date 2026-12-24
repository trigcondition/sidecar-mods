/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Mod 0031 - remote keys: analoghealth's remote keys, encoder turns and pads, one translation unit.
 *
 * ah/ holds analoghealth's C files as published (Iced-Cream/analoghealth 3f71979, 2026-10-26; digihealth by
 * irpina before it), unmodified: see NOTICE. This file sets the device (the Analog Rytm MKII), includes them, so
 * the three link as one assembly file (stub.s, build.sh), and adds the pad lease below. The addresses they
 * reach through fw_* and KEY_* symbols are set in diag.s from re/symbols.toml (1.73's in the sources, 1.74's in
 * the port tools/ostarget.py makes).
 *
 * RK_OS_MINOR: the OS the CAPABILITIES reply names: 1.74, the only OS 0031 is built for (2026-11-19; diag.s
 * refuses to assemble for 1.73). analoghealth's client (tools/keymap.py PRODUCTS) knows the Rytm as (3, 1.74), so
 * it runs unmodified (design.md, "Deviations"). */
#define RK_PRODUCT 3
#ifndef RK_OS_MINOR
#define RK_OS_MINOR 74
#endif
#include "ah/core_candidate.c"
#include "ah/remote_keys.c"
#include "ah/remote_pads.c"

extern void panel_rx(unsigned byte);            /* ah/remote_pads.s */

/* The pad lease (0031's own; review M2). analoghealth holds a PRESS on a 2 s lease and lets an accepted
 * action expire after 2 s - except a pad script (PAD RUN, then PAD NEXT), which runs up to 10 s and can have
 * three more queued behind it. Here a pad action also expires, and the player lets go of every pad and aborts
 * what is queued (rk_tick's cleanup: rp_abort, rp_flush), once the session's host has sent nothing for 2 s:
 * a host that vanishes mid-script leaves nothing down 2 s later. A live client keeps it: analogusb.py asks
 * STATUS every 20 ms while a script plays and PAD NEXT while its queue is full. `heard`: rk_now() of the last
 * key-protocol request naming the open session (its u32 owner, bytes 3..6 of the request, all in the first
 * packed group). Both are called from diag.s and core-ar2's ev_tick in place of rk_receive / rk_tick. */
static unsigned heard;

/* rk_receive writes its reply unbounded (analoghealth's contract); its largest is PAD LOG's (CAPTURE READ): 4 + 9 +
 * 6 x RP_READ_MAX. `room` is the reply buffer's size (diag.s RP_BYTES): too small, the request is not a key one here
 * (0: diag.s answers it as an unknown command) rather than a write past the buffer. */
enum { RK_REPLY_MAX = 4 + 9 + 6 * RP_READ_MAX };

int rk_lease_receive(const unsigned char *packed, unsigned length, unsigned char *reply, unsigned room)
{
    unsigned owner = 0, k, sr;
    if (room < RK_REPLY_MAX)
        return 0;
    if (length >= 8 && !(packed[0] & 0x80)) {
        for (k = 3; k < 7; ++k)
            owner = owner << 8 | ((packed[1 + k] & 0x7f) | ((packed[0] << (k + 1)) & 0x80));
        sr = core_keys_lock();
        if (owner && owner == session)
            heard = rk_now();
        core_keys_unlock(sr);
    }
    return rk_receive(packed, length, reply);
}

/* REMOTE KEYS off (Phase 2, the A2 choice of 2026-11-19: the detours stay installed, with a fast off path).
 * While the row is unticked and nothing of a session is left to undo, the three entries below run the stock
 * code and no interrupt mask, key or pad code; rk_buttons also keeps 0031's own physical[] (below). They read the
 * state without the lock; a stale read only defers to the next call (the UI tick, 20 Hz) or takes the full path,
 * which is always correct. */
static unsigned rk_idle(void)
{
    return rk_off && !cleanup && state != RK_ACCEPTED && !held && !tapping && !owned() &&
           pad_state == RP_IDLE && !key_struck;
}

/* The button driver's entry (registry detour at button_driver), called from the panel receiver, itself the
 * panel UART's interrupt (level 3). Off, no remote key in this group and the pad player idle: the panel's mask
 * goes straight to the stock driver, unmasked, and physical[] (0031's own state, the only write besides the
 * driver's) follows it, so that ticking REMOTE KEYS later merges from the right state. Injection (core_keys_set)
 * runs at IPL 7, from the UI task or, for a pad script's key (type 0) and release_all, from the audio interrupt
 * (level 5, rp_render): while the pad player is not idle the driver is entered masked (core_panel_buttons), so
 * that caller cannot cut into it (review M1; its repeat state and record pool are shared). pad_state cannot
 * leave RP_IDLE while this runs (only rk_receive, in the USB task, starts a script), so the entry test suffices. */
void rk_buttons(unsigned group, unsigned mask)
{
    if (rk_off && pad_state == RP_IDLE && (group >= CORE_KEYS_GROUPS || !synthetic[group])) {
        if (initialized && group < CORE_KEYS_GROUPS)
            physical[group] = mask;
        core_stock_buttons(group, mask);
        return;
    }
    core_panel_buttons(group, mask);
}

/* The panel receiver's entry (registry detour at panel_receiver). Off, no CAPTURE (not gated by REMOTE KEYS)
 * and the pad player idle: the stock parser alone. */
void rk_panel_rx(unsigned byte)
{
    if (rk_off && !capturing && pad_state == RP_IDLE) {
        rp_stock_parser(byte);
        return;
    }
    panel_rx(byte);
}

void rk_lease_tick(void *ctrl)
{
    unsigned sr;
    if (rk_idle())
        return;
    locate();   /* once (about 6.9k iterations, reads the stock key table): here, not in rk_tick's lock */
    sr = core_keys_lock();
    if (!cleanup && state == RK_ACCEPTED && action == RK_PAD &&
        rk_now() - heard >= MAX_HOLD_MS * TICKS_PER_MS)
        cleanup = RK_EXPIRED;
    core_keys_unlock(sr);
    rk_tick(ctrl);
}
