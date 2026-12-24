#!/usr/bin/env python3
"""What the owner messages (own_emu.py) cost: every audio block's interrupt timed, builds compared block by block.

    tools/emu/own_dist.py run TAG A|B|idle|dense|kit OFFSETS OUT.json [off] [prf] [move|qp] [all]     time 2 s (about 2980 blocks) from each offset (M instructions into the state)
    tools/emu/own_dist.py cmp BASE.json NEW.json [NEW.json ..]   means, the 40 longest blocks of BASE in NEW, the longest one, blocks over 667 us

A / B: skips_emu.py's busy projects, playing; idle: an empty pattern playing; dense: own_emu.py's 12 tracks at 200 BPM, the pairs taking turns; kit: a pattern on another kit
comes some 0.5 s into offset 0's window, both kits with PERF depths and values of their own (prf_emu.py `two`: the PERF op on). The op is asked before the offset ("off": not asked). prf: the PERF
amounts asked too (prf_emu.py); move: 12 macros moving by CCs all the time (100 values a second each); qp: QUICK PERF on three macros, turned all the time; all: the owners and the FX report on
(prf_emu.py `everything`), with prf the PERF amounts too. The same offset and
block number are the same moment of the song in two builds, so the blocks compare one to one. BASE is best a twin: the old code
padded to the new one's size, so that everything after it sits at the same addresses.
Needs a timing emulator (RYTM_EMU_TIMING) that writes one line a call of the probed function (DTEMU_TIMING_FN_LOG)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run(tag, proj, offs, out, on=True, prf=False, what=None, every=False):
    import skips_emu as S
    import us_emu as U
    e = U.Emu(tag)
    e.strict = False
    shim = S.cost_shim(e)
    if every:
        import prf_emu as W
        st = {"play": W.everything(e, proj, prf)}
    elif proj == "dense":
        import own_emu as W
        st = {"play": W.dense(e)}
    elif proj == "kit":
        import prf_emu as W
        s, t, _, _ = W.two(e)
        ev = [(20, "usb", W.ccs([(0, 127), (1, 77)])), (100, "press", "PLAY"), (150, "press", "BANK_A:200M"), (200, "press", "T2")]
        st = {"play": (e.run("od-kit", 370, ev, snap=s, start=t, save=True), t + 370)}
    else:
        st = {s: (n, c) for s, n, c, *_ in (S.idle_states(e) if proj == "idle" else S.level_states(e, proj))}
    snap, c = st["play"]
    ask = [(20, "usb", U.P._msg(0x5A, [0x0F, 1]))] if on else []
    if prf:
        ask += [(24, "usb", U.P._msg(0x5A, [0x0E, 1]))]
    s1 = e.run(f"od-{proj}-on", 60, [] if every else ask, save=True, snap=snap, start=c)
    mv, more = [], []
    if what:
        import prf_emu as W2
    if what == "move":
        mv = [(2 * i, "usb", W2.ccs([(m, (20 + 3 * i + 7 * m) % 128) for m in range(12)])) for i in range(1, 200)]
    if what == "qp":
        s1 = e.run(f"od-{proj}-asg", 300, W2.assign(20), save=True, snap=s1, start=c + 60)
        c += 300
    res = []
    for o in offs:
        s, k = e.run(f"od-{proj}-{o}", o, save=True, snap=s1, start=c + 60), c + 60 + o
        f = os.path.join(e.tmp, f"log-{o}")
        os.environ["DTEMU_TIMING_FN_LOG"] = f
        if what == "qp":   # (0..255..0, a step of 6 each 3.3 M: the pot's 60 messages a second)
            more = [x for j in range(4) for x in ("--qperf-sweep", f"{255 * (j & 1)}:{255 * (1 - (j & 1))}:6@{int((k + (2 + 142 * j) * S.HT_SC) * 1000)}k/{int(3333 * S.HT_SC)}k")]
        S.trun(e, shim, f"odt-{proj}-{o}", S.COST_W, mv, fn=S.ISR, end=S.ISR_END, snap=s, start=k, extra=more)
        del os.environ["DTEMU_TIMING_FN_LOG"]
        own = [m for m in e.sent if m[4] == 0x2d and m[6] == 0x1a]
        rows = [[int(x) for x in ln.split()] for ln in open(f)]
        am = [m for m in e.sent if m[4] == 0x2d and m[6] == 0x18]
        if prf:
            print(f"  {tag} {proj} +{o}: PERF amounts: {len(am)} messages, {len(am) / (len(rows) / 1500):.0f} a second", flush=True)
        if len(rows) > 3100:   # the link guard ran the window again (linkreset.py): two runs in the log, no block numbers to compare by
            print(f"  {tag} {proj} +{o}: {len(rows)} blocks: rerun by the link guard, left out: take another offset", flush=True)
            continue
        print(f"  {tag} {proj} +{o}: {len(rows)} blocks, changes told {sum(not m[7] & 0x40 for m in own)}, states {sum(m[7] >> 6 for m in own)}", flush=True)
        res += [dict(off=o, i=i, us=r[1] / 264) for i, r in enumerate(rows)]
    json.dump(res, open(out, "w"))


def stat(p):
    r = {(x["off"], x["i"]): x["us"] for x in json.load(open(p))}
    u = sorted(r.values(), reverse=True)
    n = len(u)
    print(f"{os.path.basename(p)}: {n} blocks, mean {sum(u) / n:.2f}, p99.9 {u[n // 1000]:.1f}, over 667: {sum(x > 667 for x in u)}, longest " + " ".join(f"{x:.0f}" for x in u[:12]))
    return r


def cmp(base, *new):
    a = stat(base)
    top = sorted(a, key=lambda k: -a[k])[:40]
    for p in new:
        b = stat(p)
        k = [x for x in a if x in b]
        d = [b[x] - a[x] for x in top if x in b]
        print(f"  against {os.path.basename(base)}: mean {sum(b[x] - a[x] for x in k) / len(k):+.2f}, its 40 longest blocks {sum(d) / len(d):+.2f} (max {max(d):+.1f}), "
              f"blocks at least 10 longer {sum(b[x] - a[x] >= 10 for x in k)} (up to {max([b[x] for x in k if b[x] - a[x] >= 10], default=0):.0f}), the longest {max(a.values()):.1f} -> {max(b.values()):.1f} ({max(b.values()) - max(a.values()):+.1f})")


if sys.argv[1:2] == ["run"] and len(sys.argv) > 5:
    run(sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4].split(",")], sys.argv[5], "off" not in sys.argv[6:], "prf" in sys.argv[6:], next((w for w in ("move", "qp") if w in sys.argv[6:]), None), "all" in sys.argv[6:])
elif sys.argv[1:2] == ["cmp"] and len(sys.argv) > 3:
    cmp(*sys.argv[2:])
else:
    sys.exit(__doc__)
