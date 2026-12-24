"""tools/emu/linkreset.py - a link reset at the restore: the harness's event, not the Rytm's.

The emulator's USB host is not in a snapshot: a run that continues one (--load) starts with a fresh enumeration
(stock clears usb_midi_port_state 0x413db254 and sets it again). At some snapshot points that becomes a link reset to
the mods: a UI tick lands in the moment the port reads "not configured" (0026 then sends its port-up hellos, 2D 35),
or the first MIDI-IN transfer after it is never primed and stock's 50 ms stall check drops the port (0x400025dc..e2,
the same code at the same addresses in 1.73 and 1.74), once or more. The mods rightly take either as a new link (the
queued messages flushed, sq's 2E mask forgotten, the reports owed again), so the test's link state is gone: a failure
that comes and goes with the snapshot point (a layout change moves it), not with the code under test. A real Rytm on a
running link never sees that bus reset.

guard() runs a run's dtboot command with a counter on the stall check's drop. When the run shows a sign of a link reset
(a stall drop, a port-up hello from a snapshot with the link up, a second hello from one without), the run's first
PROBE_M M are run again (with its events: the stuck transfer is whichever comes first): a stall drop there, or 0026's
port_ticks lower at its end than in the snapshot (a UI tick saw the port down), is the restore's re-enumeration. The
run prints "HARNESS: link reset at restore" and is run once more from a cut CUT_M M later (the run that saved the
snapshot replayed CUT_M M longer; for a snapshot saved before the link came up, CUT_M M on from it), its events CUT_M M
later. The cut's first PROBE_M M are checked the same way: a link reset there
too is no one-off of the snapshot point (a test whose silent host always loses the port at a restore, or one its own
early events cause): the run stands as it ran and its checks decide. A sign later in the run is never relabelled,
except at the end of a --usb-host-gone window (the caller gives the snapshot's clock): the host's return is a second
enumeration, and the same stall check can drop the port PROBE_M M after it (a UI tick or the first transfer after it
unprimed). The run is cut at the end and PROBE_M M on from it (the counter's difference is the drops there); a stall
drop in that stretch is the return's re-enumeration: the run goes again with the end of the window and every clock after
it CUT_M M later (the run ends that much later, as a run from the cut does), checked the same way, counted in the
same LIMIT. A restore's probe leaves out a window that begins inside it (the port is down on purpose there).
Runs a test compares with each other go from one point: when one of them moved to the cut, us_emu.aligned() runs the
others from the same cut (guard's at_cut). The emulator's USB model is unchanged. LINK_GUARD=0: the label is printed, the run is not rerun.

The relabels are counted: at its end every process that imported this prints "HARNESS: summary: N relabelled ..."
(also with no continued run: suites.py adds them up per suite, fails a suite above its own limit for the sum, and takes
a guarded shard without the line for one that died), and more than LIMIT in one process are not relabelled: the run
stands and the suite's check fails, so a reset the build itself causes now and then cannot be relabelled every time. tools/test_linkreset.py tests
the decisions (no emulator), the option table against dtboot's and PORT_TICKS against rui.c's layout.
"""
import atexit
import os
import re
import shutil
import subprocess
import tempfile

# the stall check's drop path (after its second bls; it clears usb_midi_port_state at 0x400025e2): a counter fires at
# the start of a block, not inside one
STALL_DROP = 0x400025dc
PORT_STATE = 0x413db254
# 0026's st.port_ticks: UI ticks the port has been up, 0 from a tick that saw it down. A copy (the build has no symbol
# for a field): tools/test_linkreset.py fails when it is not rui.c's offset (by the compiler) or rui_emu.py's SPL
PORT_TICKS = 956
HELLO = bytes.fromhex("f07d525435")   # 0026's hello (2D 35 01 ...)
PROBE_M = 150   # the restore's enumeration, the stall check (26 M after it) and a port-up hello (0.5 s, 100 M) lie in it
# the cut: half a UI tick (50 ms, 10 M) later, so a tick that read the port mid-enumeration reads it outside (a window
# under 5 M wide). 1 M was measured too little: the snapshot that an earlier dev build's fillwrite read cut at 1306 M saves resets at
# 1307 M too, at 1308, 1309 and 1311 M not.
CUT_M = 5
# the relabels one process may make: that build reset at 8 of 58 cut points at its busiest point (fillwrite's read end, a
# dump answer in flight: about one in seven), most continued runs start at quiet points (rled combo from the base: 0
# of 35 shifts), and the whole suites on the I-cache lock build relabelled 3 at most in one suite (us, skips; md 1).
# Four lets a build at the harness's own rate through; a fifth fails the suite (LINK_GUARD_LIMIT: another limit)
LIMIT = int(os.environ.get("LINK_GUARD_LIMIT", "4"))

# dtboot options whose value holds an absolute clock: after '@', or the whole value (FROM[:TO]) / a number
AT_OPTS = {"--press", "--turn", "--raw", "--qperf", "--qperf-sweep", "--midi", "--midi-file", "--usb-midi",
           "--usb-midi-file", "--usb-upgrade", "--nudge", "--usb-serial"}
SPAN_OPTS = {"--usb-host-gone", "--usb-host-sleep", "--usb-host-noread", "--power-off", "--profile-after",
             "--break-after"}
# --usb-upgrade-press KEY@DELAY: the delay counts from the upgrade's last answered write, not from power on: never
# shifted (the --usb-upgrade it waits for moves with the other events), dropped with them
REL_OPTS = {"--usb-upgrade-press"}
VALUE_OPTS = AT_OPTS | SPAN_OPTS | REL_OPTS | {"--instr", "--every", "--load", "--save", "--card", "--count", "--poke",
                                               "--watch", "--ips", "--break", "--trace", "--wav", "--main-wav",
                                               "--dsp-wav", "--midi-out", "--analog-wav", "--usb-wav", "--audio-in",
                                               "--ob-in", "--ext-in", "--flash", "--ob-link"}
PAIR_OPTS = {"--watch-read"}   # ADDR LEN: two values, no clock
FLAG_OPTS = {"--usb-host", "--usb-midi-real", "--no-masks", "--card-save", "--reboot", "--test-mode"}
NUM = re.compile(r"([0-9][0-9._]*)([kMG]?)")


def count_args():
    return ["--count", f"{STALL_DROP:x}"]


def drops(out):
    """the stall check's port drops in a dtboot run's output (its --count line), 0 without one. A run with status lines
    (--every) prints the count in each, running: the last is the run's"""
    m = re.findall(rf"\b{STALL_DROP:08x}:(\d+)\b", out)
    return int(m[-1]) if m else 0


def _num(s):
    m = NUM.fullmatch(s)
    return float(m.group(1).replace("_", "")) * {"": 1, "k": 1e3, "M": 1e6, "G": 1e9}[m.group(2)]


def _later(s, shift):
    return f"{int(_num(s) + shift)}"


def check_opts(cmd):
    """every option in cmd is one variant() knows (whether its value holds a clock): an option it did not know could
    carry a clock it would not move; ValueError names it"""
    i = 2   # (dtboot, the firmware)
    while i < len(cmd):
        a = cmd[i]
        if a in VALUE_OPTS:
            i += 2
        elif a in PAIR_OPTS:
            i += 3
        elif a in FLAG_OPTS:
            i += 1
        else:
            raise ValueError(f"linkreset: dtboot option {a!r} not known here: list it in AT_OPTS / SPAN_OPTS (its value "
                             f"holds a clock), VALUE_OPTS, PAIR_OPTS or FLAG_OPTS")


def variant(cmd, load=None, shift_m=0, length_m=None, events=True, save=None, after=0, grow_m=0, calm_to=None):
    """cmd (a dtboot argument list) changed: --load, every absolute clock shift_m M later, --instr / --every length_m
    M, the timed events and host actions dropped (events=False), --save to save (None: kept). after: only the clocks
    from there (instructions) move, grow_m: --instr that much longer (a rerun whose later part moved). calm_to: a
    --usb-host-gone window that begins before it (instructions) is left out"""
    check_opts(cmd)
    out, i, shift = cmd[:2], 2, shift_m * 1_000_000
    while i < len(cmd):
        a = cmd[i]
        if a in PAIR_OPTS:
            out += cmd[i:i + 3]
            i += 3
            continue
        v = cmd[i + 1] if a in VALUE_OPTS and i + 1 < len(cmd) else None
        i += 2 if v is not None else 1
        if v is None:
            out.append(a)
            continue
        if a in AT_OPTS | SPAN_OPTS | REL_OPTS and not events:
            continue
        if a == "--usb-host-gone" and calm_to is not None and _num(v.split(":")[0]) < calm_to:
            continue
        if a == "--load" and load:
            v = load
        elif a == "--save" and save:
            v = save
        elif a in ("--instr", "--every") and length_m is not None:
            v = f"{length_m:.3f}".rstrip("0").rstrip(".") + "M"
        elif a == "--instr" and grow_m:
            v = _later(v, grow_m * 1_000_000)
        elif a in AT_OPTS and shift:
            v = re.sub(r"@([0-9][0-9._]*[kMG]?)", lambda m: "@" + (_later(m.group(1), shift) if _num(m.group(1)) >= after
                                                                    else m.group(1)), v)
        elif a in SPAN_OPTS and shift:
            v = ":".join(_later(x, shift) if _num(x) >= after else x for x in v.split(":"))
        out += [a, v]
    if save and "--save" not in out:
        out += ["--save", save]
    return out


def run_env(cmd, env, own_snap):
    """env for one dtboot run. A snapshot saved under the cache model leaves out the dirty cache lines (rytm-emu
    docs/CACHE.md, "Snapshots"), so memory in it lacks the CPU's last writes and a rerun from it can stall at once.
    The snapshots this module saves for itself (the probe, the cut) are therefore saved without the cache model
    (every DTEMU_CACHE* variable dropped); the run's own snapshot (own_snap) and every run that saves nothing
    keep env as it is."""
    if "--save" not in cmd or cmd[cmd.index("--save") + 1] == own_snap:
        return env
    return {k: v for k, v in env.items() if not k.startswith("DTEMU_CACHE")}


def peek32(emu, fw, snap, addr):
    r = subprocess.run([os.path.join(os.path.abspath(emu), "target", "release", "dtpeek"), snap, "mem", f"{addr:x}", "4"],
                       cwd=emu, env=dict(os.environ, DTEMU_FW=fw), capture_output=True, text=True)
    b = r.stdout.split(":", 1)[-1].split()[:4]
    return int("".join(b), 16) if len(b) == 4 else None


def link_up(emu, fw, snap):
    """usb_midi_port_state in a snapshot: the link was up when it was saved"""
    return peek32(emu, fw, snap, PORT_STATE) == 1


def signs(out, raw, up):
    """(stall drops, port-up hellos beyond a first link's) in a run's dtboot output and USB MIDI bytes"""
    return drops(out), max(0, raw.count(HELLO) - (0 if up else 1))


LAST = dict(cut=0, gone=0)   # the last guard()'s moves: M from the restore's cut (every event), M from the --usb-host-gone ends (the events after them)
LOADED = [None]   # the snapshot the last guarded run went from (its cut's after a rerun from the cut), None: a cold boot
PRODUCER = {}   # a snapshot saved in this process -> (the command that saved it, its run function): a cut replays it


def _key(emu, path):
    return os.path.normpath(os.path.join(os.path.abspath(emu), path))


def _cut(emu, cmd, run, up, tmp):
    """a snapshot CUT_M M after cmd's --load point, or None: the run that saved it run CUT_M M longer (the link as it
    was), or, for a snapshot saved before the link came up, CUT_M M on from it (no link to lose); else none"""
    snap, cut = cmd[cmd.index("--load") + 1], os.path.join(tmp, "cut.snap")
    prod = PRODUCER.get(_key(emu, snap))
    if prod:
        pcmd, prun = prod
        prun(variant(pcmd, length_m=_num(pcmd[pcmd.index("--instr") + 1]) / 1e6 + CUT_M, save=cut))
    elif not up:
        run(variant(cmd, length_m=CUT_M, events=False, save=cut))
    return cut if os.path.exists(cut) else None


STATS = dict(runs=0, relabelled=[], stood=[])   # this process's: continued runs guarded, their names by outcome


def summary():
    """the process's count, printed at the end of every process that imported this: 'HARNESS: summary: N relabelled
    ...' (suites.py reads N; a guarded shard without the line died)"""
    r, st = STATS["relabelled"], STATS["stood"]
    print(f"HARNESS: summary: {len(r)} relabelled (a link reset at the restore, rerun from the cut) of {STATS['runs']} "
          f"continued runs, limit {LIMIT}{': ' + ', '.join(r) if r else ''}; {len(st)} more with a reset at the restore "
          f"that stood{': ' + ', '.join(st) if st else ''}", flush=True)


atexit.register(summary)


def guard(name, cmd, run, emu, st=None, check=None, at_cut=False, clock=None, at_gone=False):
    """run(cmd) -> (dtboot's output, the run's USB MIDI out bytes): it runs the command with the suite's environment
    and output files; cmd carries count_args(). emu: the emulator's checkout (cmd's paths are relative to it); st:
    0026's st in the build (None: a build without it); check(name, ok, detail): the suite's, for the LIMIT gate.
    at_cut: the run goes from the cut at once (us_emu.aligned: the run a test compares with this one was moved there).
    clock: the clock (M) of the snapshot the run loads: the ends of its --usb-host-gone windows are guarded too (None: not).
    at_gone: the run goes with every window end (and what follows it) CUT_M later at once, as a run relabelled at them did
    (us_emu.aligned: the run it is compared with moved there). LAST says which of the two moves the run has.
    -> (the output of the run that stands, the M its events moved: CUT_M after a rerun from the cut or from the end of a
    window, else 0; both add up)."""
    check_opts(cmd)
    if "--load" in cmd:
        STATS["runs"] += 1
    out, moved, used = _at_cut(name, cmd, run, emu) if at_cut and "--load" in cmd else \
        _guard(name, cmd, run, emu, st, check, clock)
    cut_m, gone_m = moved, 0
    if clock is not None and "--load" in used and "--usb-host-gone" in used and (drops(out) or at_gone):
        out, gone_m, used = _gone_ends(name, used, run, clock + moved, out, check, force=at_gone)
        moved += gone_m
    LAST.update(cut=cut_m, gone=gone_m)
    LOADED[0] = used[used.index("--load") + 1] if "--load" in used else None
    if "--save" in used:   # (a cut from its snapshot replays this run)
        PRODUCER[_key(emu, used[used.index("--save") + 1])] = (used, run)
    return out, moved


def _at_cut(name, cmd, run, emu):
    """cmd run from its cut (CUT_M M later, every event with it), as a relabelled run of the same snapshot was: no
    probe, not counted as a relabel (the run itself may not reset the link). Without a cut the run goes as it is
    (moved 0), so the caller sees that it could not be aligned."""
    snap, fw = cmd[cmd.index("--load") + 1], cmd[1]
    tmp = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, tmp, True)
    cut = _cut(emu, cmd, run, link_up(emu, fw, snap), tmp)
    if not cut:
        print(f"HARNESS: {name}: no cut for this snapshot: run as it is", flush=True)
        return run(cmd)[0], 0, cmd
    print(f"HARNESS: {name}: run from the cut {CUT_M} M later, as the run it is compared with (every event {CUT_M} M "
          f"later)", flush=True)
    rcmd = variant(cmd, load=cut, shift_m=CUT_M)
    out, raw = run(rcmd)
    d, h = signs(out, raw, link_up(emu, fw, cut))
    if d or h:
        print(f"HARNESS: {name}: {d} stall drop(s), {h} hello(s) in the run from the cut: it stands as it ran", flush=True)
    return out, CUT_M, rcmd


def _guard(name, cmd, run, emu, st, check=None, clock=None):
    out, raw = run(cmd)
    if "--load" not in cmd:
        return out, 0, cmd
    snap, fw = cmd[cmd.index("--load") + 1], cmd[1]
    up = link_up(emu, fw, snap)
    if not any(signs(out, raw, up)):
        return out, 0, cmd
    tmp = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, tmp, True)

    def restore_reset(load, shift):
        """the run's first PROBE_M M from load (with its events: the stuck transfer is whichever comes first): (stall
        drops, 1 if 0026's port_ticks went back: its UI tick saw the port down; a hello alone is no proof, a link may
        still owe its port-up repeats)"""
        probe = os.path.join(tmp, "probe.snap")
        o, _ = run(variant(cmd, load=load, shift_m=shift, length_m=PROBE_M, save=probe,
                           calm_to=None if clock is None else (clock + PROBE_M) * 1_000_000))
        back = 0
        if st and link_up(emu, fw, load):
            p0, p1 = peek32(emu, fw, load, st + PORT_TICKS), peek32(emu, fw, probe, st + PORT_TICKS)
            back = int(p0 is not None and p1 is not None and p1 < p0)
        return drops(o), back
    d, h = restore_reset(snap, 0)
    if not (d or h):
        print(f"  {name}: {signs(out, raw, up)[0]} stall drop(s), {signs(out, raw, up)[1]} hello(s) in the run, no link "
              f"reset at the restore: the run stands", flush=True)
        return run(cmd)[0], 0, cmd   # (the probe's files over the run's: the same run again, deterministic)
    print(f"HARNESS: {name}: link reset at restore ({d} stall drop(s){', the port seen down by 0026' if h else ''} in the "
          f"first {PROBE_M} M: the restore's re-enumeration, not the code under test)", flush=True)
    why = "LINK_GUARD=0" if os.environ.get("LINK_GUARD") == "0" else "the run wrote the card back" if \
        "card written back" in out else None
    cut = None if why else _cut(emu, cmd, run, up, tmp)
    if not why and not cut:
        why = "no cut: the snapshot was saved with the link up by a run this process does not know"
    if why:
        print(f"HARNESS: {name}: not rerun ({why}): the run stands", flush=True)
        STATS["stood"].append(name)
        return run(cmd)[0], 0, cmd
    d2, h2 = restore_reset(cut, CUT_M)
    if d2 or h2:   # not a one-off of this snapshot point: the run as it ran is what the test must judge
        print(f"HARNESS: {name}: a link reset at the restore of the cut {CUT_M} M later too ({d2} stall drop(s), port "
              f"seen down {h2}): not relabelled, the run stands", flush=True)
        STATS["stood"].append(name)
        return run(cmd)[0], 0, cmd
    if len(STATS["relabelled"]) >= LIMIT:   # more than the harness's own rate: the build's resets are looked at
        print(f"HARNESS: {name}: not relabelled: {LIMIT} already in this suite ({', '.join(STATS['relabelled'])}), the "
              f"run stands", flush=True)
        STATS["stood"].append(name)
        if check:
            check(f"harness: at most {LIMIT} link resets at the restore relabelled in one process (a shard of a suite: "
                  f"the harness's own rate; more: look at why the link resets)", False, ", ".join(STATS["relabelled"] + [name]))
        return run(cmd)[0], 0, cmd
    print(f"HARNESS: {name}: rerun once from the cut {CUT_M} M later (every event {CUT_M} M later)", flush=True)
    STATS["relabelled"].append(name)
    rcmd = variant(cmd, load=cut, shift_m=CUT_M)
    return run(rcmd)[0], CUT_M, rcmd


def gone_ends(cmd):
    """the ends (instructions) of cmd's --usb-host-gone windows, in order"""
    return sorted(int(_num(cmd[i + 1].split(":")[-1])) for i, a in enumerate(cmd[:-1]) if a == "--usb-host-gone")


def _nosave(cmd):
    """cmd without its --save: a probe leaves the run's own snapshot (and the cache model's env) alone"""
    return [x for i, x in enumerate(cmd) if x != "--save" and cmd[i - 1] != "--save"]


def _reset_after(cmd, run, clock, end):
    """the stall drops in the PROBE_M M after the instruction `end` in cmd's run (loaded at clock M): the run cut at the
    end and PROBE_M M on, the second's count less the first's"""
    at = end / 1e6 - clock
    d0 = drops(run(variant(_nosave(cmd), length_m=at))[0])
    return drops(run(variant(_nosave(cmd), length_m=at + PROBE_M))[0]) - d0


def _gone_ends(name, cmd, run, clock, out, check=None, force=False):
    """the run's --usb-host-gone ends, each guarded like a restore (the module doc): -> (the output of the run that
    stands, the M its later events moved, its command). A probe overwrote the run's files: the run that stands goes
    once more. force: every end moves, with no probe (the run it is compared with moved)"""
    moved, probed = 0, False
    for k in range(len(gone_ends(cmd))):
        end = gone_ends(cmd)[k]
        if end / 1e6 <= clock:
            continue
        probed = True
        if force:
            print(f"HARNESS: {name} (end of the window at {end / 1e6:g} M): the window's end and every later event {CUT_M} M "
                  f"later, as the run it is compared with", flush=True)
            cmd, moved = variant(cmd, shift_m=CUT_M, after=end, grow_m=CUT_M), moved + CUT_M
            continue
        d = _reset_after(cmd, run, clock, end)
        if d <= 0:
            continue
        where = f"{name} (end of the window at {end / 1e6:g} M)"
        print(f"HARNESS: {where}: link reset at the host's return ({d} stall drop(s) in the first {PROBE_M} M after the "
              f"window: the re-enumeration, not the code under test)", flush=True)
        why = "LINK_GUARD=0" if os.environ.get("LINK_GUARD") == "0" else "the run wrote the card back" \
            if "card written back" in out else None
        rcmd = variant(cmd, shift_m=CUT_M, after=end, grow_m=CUT_M)
        if not why and _reset_after(rcmd, run, clock, end + CUT_M * 1_000_000) > 0:
            why = f"a link reset {CUT_M} M later too: not a one-off of this point"
        if not why and len(STATS["relabelled"]) >= LIMIT:
            why = f"{LIMIT} already in this suite ({', '.join(STATS['relabelled'])})"
            if check:
                check(f"harness: at most {LIMIT} link resets at the restore relabelled in one process (a shard of a suite: "
                      f"the harness's own rate; more: look at why the link resets)", False,
                      ", ".join(STATS["relabelled"] + [where]))
        if why:
            print(f"HARNESS: {where}: not rerun ({why}): the run stands", flush=True)
            STATS["stood"].append(where)
            continue
        print(f"HARNESS: {where}: rerun once with the window's end and every later event {CUT_M} M later", flush=True)
        STATS["relabelled"].append(where)
        cmd, moved = rcmd, moved + CUT_M
    return (run(cmd)[0] if probed else out), moved, cmd
