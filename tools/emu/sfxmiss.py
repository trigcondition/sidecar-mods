#!/usr/bin/env python3
"""sfxmiss.py SUITE TAG TEST [TEST ...]: run tests of a suite (sfx / sfu / us ...) and read 0025's sfx_missed at the end
of every dtboot run (each run is saved for it): a change of a reported word that only the sweep found, i.e. a writer
of the trig array's 18 words (or of the live kit's, for a track that reads it) that marks nothing. Lists every run
whose count went up. A test that pokes those words itself (kit_vals with trig, a live-kit poke) shows here by
design; anything else is a writer the dirty gate does not know (0025 design.md "The dirty gate").
Run from the tree the tag was built in, with RYTM_EMU / RYTM_TEENSY set as for the suite."""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_emu as U   # noqa: E402

suite, tag = sys.argv[1:3]
mod = importlib.import_module(suite + "_emu")
orig = U.Emu.run
rows = []
CUR = [""]


def missed(e, snap, fw=None):
    m = json.load(open(os.path.join(e.out, "manifest.json")))
    a = m["elek"]["symbols"]["rytm-sidecar:sfx_st"] + 80
    return int.from_bytes(e.peek(snap, a, 4, fw=fw), "big")


def run(self, name, length, events=(), count=(), save=False, snap=None, start=None, extra=(), env=None, card=None, fw=None,
        cold=False):
    before = 0
    if not cold and fw is None:
        try:
            before = missed(self, snap or self.snap)
        except Exception:
            before = 0
    r = orig(self, name, length, events, count, True, snap, start, extra, env, card, fw, cold)
    out = os.path.join(self.tmp, f"{name}.snap")
    if fw is None and os.path.exists(out):
        after = missed(self, out)
        rows.append((CUR[0], name, before, after))
    return r if save else None


U.Emu.run = run
e = U.Emu(tag)
e.strict = True
tests = getattr(mod, "TESTS")
for t in (list(tests) if sys.argv[3:] == ["all"] else sys.argv[3:]):
    CUR[0] = t
    print(f"-- {t}", flush=True)
    tests[t](e)
up = [r for r in rows if r[3] > r[2]]
print(f"\nsfxmiss {suite} {tag}: {len(rows)} runs read, sfx_missed went up in {len(up)}")
for t, name, b, a in up:
    print(f"MISS {suite} {t} {name}: {b} -> {a}")
print("test failures:", U.fails or "none")
