#!/usr/bin/env python3
"""tools/test_din_tx.py - the DIN MIDI transmitter as a state model: stock's own, and with 0032-din-tx's detours.

    python3 tools/test_din_tx.py          every order of up to 4 writes (about half a minute)
    DIN_MODEL_WRITES=5 python3 tools/test_din_tx.py      up to 5 (a few minutes)

mods/0032-din-tx/design.md "The model". A task writes messages (W, 3 bytes, by DMA) and real-time bytes (P, by the UART's
interrupt) in some order; up to 3 more real-time bytes come from interrupt level at any moment. Every way these, the two
interrupts and the hardware can interleave is searched. Three things may go wrong: HANG, a writer waits for room that never
comes; LOST, a transfer set up over one that has not gone, or bytes left behind when all is quiet; TWICE, the channel sends a
byte that is not the next one owed (counted on every DMA byte). Stock must show the first two (the model has the fault), with
both detours none may ever happen; din_race alone must end the hangs. The ring is the unit's (4096), never near full with
these writes; two more surveys make it small: 8 bytes (the third write waits for room) and 6 (a transfer of the whole ring, the unit's
4096-byte one). No build, no emulator.
"""
import itertools
import os
import unittest
from collections import deque, namedtuple

RING = 4096
WRITES = int(os.environ.get("DIN_MODEL_WRITES", "4"))

# state 0 idle, 1 a transfer runs, 2 real-time bytes wait; saved; tail, done, pend: the ring's books; queued: real-time bytes;
# saddr, citer, biter: the channel (addresses count from the ring's base); request, DONE, its interrupt's request; uart_int: the
# UART interrupt enabled; thr, shift: a byte in the transmit register / the shifter; time: a byte time may pass (one in a
# masked stretch); unsent: a transfer set up and not a byte gone; lost: a transfer was set up over another; owed: message bytes
# written and not sent; twice: the channel sent a byte that was not the next one owed (not judged after a loss: the count is off then)
S = namedtuple("S", "state saved tail done pend queued saddr citer biter request DONE dma_int uart_int thr shift time unsent lost owed twice")
START = S(*[0] * len(S._fields))._replace(time=1)


def put(s, **kw):
    """a byte into the UART"""
    return s._replace(thr=1, **kw) if s.shift else s._replace(shift=1, **kw)


def setup(s, **kw):
    """a transfer of all pending bytes, as each of stock's four copies of this code does it"""
    lost = 1 if s.unsent or s.citer != s.biter else s.lost
    return s._replace(saddr=s.tail, biter=s.pend, citer=s.pend, tail=(s.tail + s.pend) % RING, pend=0, unsent=1, lost=lost, **kw)


# the code between two points where something else can come in: name -> f(state, detours) -> (state, next name or None).
# Everything but the room test runs with interrupts masked; the hardware goes on in between.
def p_state(s, d):          # the one-byte writer (0x40001f1e)
    return (put(s), None) if s.state == 0 and not s.thr else (s._replace(queued=s.queued + 1), "p_save")


def p_save(s, d):           # site 0x40001f96
    if not ("save" in d and s.state == 2):
        s = s._replace(saved=s.state)
    return s._replace(state=2), "p_stop"


def p_stop(s, d):
    return s._replace(request=0), "p_int"


def p_int(s, d):
    return s._replace(uart_int=1), None


def w_room(s, d):           # din_send's wait (0x40001dfa), interrupts on
    room = RING - (s.tail - s.done + s.citer - s.biter) % RING
    return s, "w_copy" if room >= s.pend + 3 else "w_room"


def w_copy(s, d):
    s = s._replace(pend=s.pend + 3, owed=s.owed + 3)
    return (s, None) if s.state else (setup(s), "go")


def go(s, d):
    return s._replace(request=1, state=1), None


def u_byte(s, d):           # the UART interrupt (0x4000175e)
    if s.thr:
        return s, None
    if s.queued:
        s = put(s, queued=s.queued - 1)
    return s, None if s.queued else "u_back"


def u_back(s, d):
    s = s._replace(state=s.saved)
    if s.saved != 1:
        return (setup(s, state=1), "u_go") if s.pend else (s, "u_off")
    return s, "u_race" if s.DONE else "u_go"


def u_race(s, d):           # site 0x400017fa
    if "race" in d:
        if s.saddr == s.done and (s.tail != s.done or "nocheck" in d):
            return s, "u_go"
        s = s._replace(done=s.tail, dma_int=0)
    return (setup(s, state=1), "u_go") if s.pend else (s._replace(state=0), "u_off")


def u_go(s, d):
    return s._replace(request=1), "u_off"


def u_off(s, d):
    return s._replace(uart_int=0), None


def d_take(s, d):           # the DMA interrupt (0x400018da)
    return s._replace(dma_int=0), "d_book"


def d_book(s, d):
    s = s._replace(done=s.tail)
    if s.state == 2:
        return s._replace(saved=0), None
    return (setup(s), "go") if s.pend else (s._replace(state=0), None)


CODE = {f.__name__: f for f in (p_state, p_save, p_stop, p_int, w_room, w_copy, go, u_byte, u_back, u_race, u_go, u_off, d_take, d_book)}
FIRST = {"P": "p_state", "W": "w_room"}


def hardware(s):
    out = []
    if s.shift and s.time:      # a byte time: the shifter's byte has gone, the waiting one moves up
        out.append(s._replace(thr=0, shift=s.thr, time=s.time - 1))
    if s.request and not s.thr and s.citer:
        right = s.owed > 0 and s.saddr == (s.tail + s.pend - s.owed) % RING
        s = put(s, saddr=(s.saddr + 1) % RING, unsent=0, owed=max(s.owed - 1, 0), twice=s.twice if right or s.lost else 1)
        if s.citer == 1:        # the last byte: DONE, the interrupt's request, the channel's own request off
            out.append(s._replace(citer=s.biter, DONE=1, dma_int=1, request=0))
        else:
            out.append(s._replace(citer=s.citer - 1, DONE=0))
    return out


def shift_books(s):
    """the same state with the ring turned to tail 0 (its place in the ring does not matter)"""
    return s._replace(tail=0, done=(s.done - s.tail) % RING, saddr=(s.saddr - s.tail) % RING)


def quiet(s):
    """nothing can happen any more but the task"""
    return not (s.uart_int and not s.thr) and not s.dma_int and not hardware(s._replace(time=1))


def search(order, irq_bytes, detours, uart_first=True):
    """(hangs, loses, sends twice) over every interleaving of the task's writes in `order` with irq_bytes real-time bytes"""
    # (state, writes started, the task's place, an interrupt-level writer's, an interrupt's, irq bytes left)
    start = (START, 0, None, None, None, irq_bytes)
    seen, todo, hang, lose, twice = {start}, deque([start]), False, False, False
    while todo:
        s, i, task, irq, isr, left = todo.popleft()
        if s.twice:
            twice = True
            continue
        nxt = [(h, i, task, irq, isr, left) for h in hardware(s)]
        if isr:
            t, n = CODE[isr](s, detours)
            nxt.append((t, i, task, irq, n, left))
        elif irq:
            t, n = CODE[irq](s, detours)
            nxt.append((t, i, task, n, isr, left))
        elif task and task != "w_room":
            t, n = CODE[task](s, detours)
            nxt.append((t, i, n, irq, isr, left))
        else:
            want = [("u_byte", s.uart_int and not s.thr), ("d_take", s.dma_int)]
            first = next((n for n, on in (want if uart_first else want[::-1]) if on), None)
            if first:
                nxt.append((s, i, task, irq, first, left))
            else:
                if left:
                    nxt.append((s, i, task, "p_state", isr, left - 1))
                if task:
                    t, n = CODE[task](s, detours)
                    nxt.append((t, i, n, irq, isr, left))
                elif i < len(order):
                    nxt.append((s, i + 1, FIRST[order[i]], irq, isr, left))
            if not s.time:
                nxt.append((s._replace(time=1), i, task, irq, isr, left))
        for n in nxt:
            n = (shift_books(n[0]),) + n[1:]
            if n not in seen:
                seen.add(n)
                todo.append(n)
        if not irq and not isr and quiet(s):
            if task == "w_room" and w_room(s, detours)[1] == "w_room" and not left:
                hang = True
            if not task and i == len(order) and not left and (s.lost or s.unsent or s.citer != s.biter or s.pend or s.state or s.queued or s.owed):
                lose = True
    return hang, lose, twice


def survey(detours, **kw):
    hangs = loses = twice = n = 0
    for k in range(1, WRITES + 1):
        for order in itertools.product("WP", repeat=k):
            for irq_bytes in range(4):
                h, x, t = search(order, irq_bytes, detours, **kw)
                n, hangs, loses, twice = n + 1, hangs + h, loses + x, twice + t
    print(f"    ring {RING}, {n} orders, detours {'+'.join(detours) or 'none (stock)'}{'' if kw.get('uart_first', True) else ', the DMA interrupt first'}: "
          f"{hangs} can hang, {loses} can lose bytes, {twice} can send some twice", flush=True)
    return hangs, loses, twice


class DinTransmitter(unittest.TestCase):
    def tearDown(self):
        globals()["RING"] = 4096

    def test_stock_hangs_and_loses(self):
        h, x, _ = survey(())
        self.assertGreater(h, 0)
        self.assertGreater(x, 0)

    def test_the_race_detour_alone_ends_the_hangs(self):
        h, x, t = survey(("race",))
        self.assertEqual((h, t), (0, 0))
        self.assertGreater(x, 0)      # the saved state overwritten: the second detour's

    def test_both_detours_none(self):
        self.assertEqual(survey(("race", "save")), (0, 0, 0))

    def test_both_detours_whichever_interrupt_comes_first(self):
        self.assertEqual(survey(("race", "save"), uart_first=False), (0, 0, 0))

    def test_a_ring_that_fills(self):
        globals()["RING"] = 8
        self.assertGreater(survey((), uart_first=False)[0], 0)      # the saved state's fault hangs too, in either order
        self.assertGreater(survey(("race",))[0], 0)
        for first in (True, False):
            self.assertEqual(survey(("race", "save"), uart_first=first), (0, 0, 0))

    def test_a_transfer_of_the_whole_ring_is_never_sent_twice(self):
        globals()["RING"] = 6
        self.assertGreater(survey(("race", "save", "nocheck"))[2], 0)      # without din_race's look at the tail
        for first in (True, False):
            h, _, t = survey(("race", "save"), uart_first=first)      # (it can be lost, as in stock: the room count takes a full ring for empty)
            self.assertEqual((h, t), (0, 0))


if __name__ == "__main__":
    unittest.main()
