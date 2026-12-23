#!/usr/bin/env python3
"""The emulator suites, picked by what changed, run up to N at once, one line a suite.

    tools/emu/suites.py TAG --changed REV       the suites covering what differs from REV (commits, the working tree's
                                                edits, untracked files); REV may be a range A..B
    tools/emu/suites.py TAG --host-changed REV  the host checkout (RYTM_TEENSY) differs from REV: its sim/protocol.py or
                                                sim/remote_ui.py -> rui, pm, sv, bk (alone, or together with --changed)
    tools/emu/suites.py TAG --full              every suite (once, before a flash)
    tools/emu/suites.py TAG SUITE [SUITE ...]   these suites
    tools/emu/suites.py TAG SUITE --tests T,T   these tests of one suite, as one job (named tests)
    ... --plan                                  print the jobs (why each, its command, its estimate) and run nothing

    -j N            jobs at once (default 6; the machine has 10 cores and sq / rui run threads of their own)
    --retry-alone S suites rerun once alone when they fail in the parallel phase (default "rui": real-time host
                    threads, flaky under load); "none" turns it off. The alone result is the verdict.
    --no-shard      run every suite as one process (as build/suites/run.sh does)
    --fails N       FAIL lines printed a failing suite (default 8; the full log has them all)
    --keep-snaps    keep each job's end snapshots (otherwise deleted when the job ends; a failing --tests run keeps them)
    --out DIR       the logs, summaries, est.json and job dirs in DIR, not build/suites and build/emu_jobs (with
                    --tests the default is build/suites-named: named tests never replace a full run's files)

Without --out, while the external SSD is mounted (tools/emu/ssdpath.py: SIDECAR_SSD or ~/.config/sidecar/ssd), the logs,
summaries and job dirs go to $SIDECAR_SSD/out/<tree>/<tag>/suites (named tests: suites-named), and one line says so;
A run that would leave less than 20 GB free on the SSD's volume (it holds other data too; the size of the tag's
last run there, at least 3 GB, counts, and so do what other running suite runs reserved) writes to the internal disk,
and the line says why. The check holds the SSD's write lock (diskclean and make_job.sh write under it too; one held
LOCK_WAIT seconds by another writer: the internal disk), and the run then reserves its estimate there until it exits
(ssdpath.reserve), so two writers never pass the floor together. est.json stays in
build/suites, build/suites/LATEST names the SSD folder, and the earlier internal run's *.log,
*.times and summary.* move to build/suites/stale/ (no old log reads as this run's). An SSD that is configured but
not mounted: the internal disk, and a line says that.

Stdout: one line a suite (name, verdict ok / SKIP (passed, with skips) / KNOWN (only failures that tools/emu/known_failures.json
lists failed: each is printed under the line with its reason; a listed check that passed is reported as UNEXPECTED PASS) / FAIL, PASS / FAIL / SKIP counts, the link
resets at the restore its guard relabelled (linkreset.py, summed over its shards) / the suite's limit for them
(suite_limit: 1 % of its continued runs, at least 4; '-': a suite without the guard; 'no summary': a guarded shard
that ended without linkreset's summary line, a failure), wall seconds, log), why a suite failed besides its FAIL
lines (a crashed shard and its tests that did not run, more relabels than the suite's limit, a shard without its
summary, in a --full run a skip not on SKIP_ALLOW), the SKIP lines (a passing suite's too), the FAIL lines of a
failing suite, the allowed skips (--full), the wall clock. Nothing else: the PASS lines stay in the logs. Read a log only when its suite failed.

Files (build/suites/, as build/suites/run.sh writes them): SUITE.log the full output (a sharded suite: its shards'
logs one after another), SUITE.N.log each shard's, SUITE.times (seconds since the job's start, then the line: where the
time goes), summary.txt ("SUITE rc=N" sorted, then "done"), summary.json (counts, times, shards).

Isolation as run.sh's: a job gets build/emu_jobs/JOB/ as RYTM_OUT_ROOT (the manifests and .elf objects of every
build/emu/*/ copied in) and as TMPDIR; ports are ephemeral; the shared base cards are only read.

Shards: a suite whose tests share nothing between them (no state on the Emu object, no module cache another test needs
unmade) runs as several processes, each a subset of its tests (SPLITS: us, sfu, sfx, md, sq, bk, ms, pj, skips, icl; rled also, for
stockupkeys / stockup, a subset of the keys through the suites' own UPKEYS / STOCKUP_KEYS). Every check still runs; a
sharded rled repeats a few baseline runs per shard (and stockup's one menu control check runs in both its shards). A
shard table that no longer matches the script's TESTS (a test in no shard, an unknown test in one) stops suites.py at startup.

Before any job: the build's base (tools/emu/us_base.sh TAG) and every reference build the selected tests boot (an
older build a test compares with: Emu("rui1043"), MENU_PREV's rui1048base, ...; read from the suite scripts) must be
there: build/emu/REF/manifest.json, the emulator's fw/AR173_us_REF.syx and sections/us_REF.{snap,json,img}. Else
nothing starts and each missing file is named with how to get it (--plan lists them as MISSING).

Estimates: build/suites/est.json keeps each passing job's seconds from its last run (keyed by the job and what it runs);
--plan and the longest-first order use them, then the table's est.
"""
import argparse
import ast
import atexit
import functools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import ssdpath

ssd_dir = ssdpath.ssd_dir   # (the tests replace it)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_DEFAULTS = {   # as build/suites/run.sh
    "RYTM_EMU": "../rytm-emu",
    "RYTM_TEENSY": "../rytm-teensy",
}

# ---- what covers what
# mods: the mods a suite exercises (its docstring and symbols); imports: the suite scripts it imports (a change to
# one reruns this one too); est: a suite's wall seconds as one process, measured 2026-11-19 (OS 1.74, --full -j 4,
# before the shards), for the longest-first order and the plan's estimate when build/suites/est.json has no entry.
SUITES = {
    # 0029: its ev_key subscriber (order 5, ahead of 0026's) takes a page key's press on a user effect's SEND FX page
    "rled": dict(mods={"0031", "0026", "0029"}, est=6099),   # one process, 2026-10-29 (its shards: RLED_SHARDS)
    "us":   dict(mods={"0021", "0029", "0023", "0014", "0004"}, est=1890),
    "sfu":  dict(mods={"0029", "0021", "0025"}, imports={"us", "sfx"}, est=1369),
    "pj":   dict(mods={"0026"}, est=922),
    "sfx":  dict(mods={"0025"}, imports={"us"}, est=1010),
    "bk":   dict(mods={"0029", "0026"}, imports={"sv", "rui"}, est=915),
    "sq":   dict(mods={"0031", "0026", "0021"}, est=888),
    "cu":   dict(mods={"0021", "0029", "0026"}, imports={"pc"}, est=387),
    "sp":   dict(mods={"0021", "0029"}, imports={"us", "sfx"}, est=233),
    "rui":  dict(mods={"0031", "0026", "0029"}, est=276),   # (0029: the key subscriber, as for rled)
    "sv":   dict(mods={"0026", "0029", "0021"}, imports={"rui"}, est=239),
    "pc":   dict(mods={"0026", "0021", "0022"}, est=109),
    "mrep": dict(mods={"0026", "0021"}, est=93),
    "md":   dict(mods={"0021", "0029"}, imports={"us", "sfx"}, est=1520),
    "mi":   dict(mods={"0021", "0026", "0022"}, imports={"pc", "cu"}, est=168),
    "ar":   dict(mods={"0021", "0026", "0022"}, imports={"us"}, est=236),
    "fxin": dict(mods={"0030", "0022", "0024"}, est=66),
    "td":   dict(mods={"0023"}, imports={"us"}, est=37),
    "frz":  dict(mods={"0029", "0026"}, est=40),
    "din":  dict(mods={"0032"}, est=310),   # needs an emulator with DIN MIDI OUT at the wire's rate: RYTM_EMU_DIN, else RYTM_EMU; elsewhere (a machine without that build) it is a SKIP
    "sa44": dict(mods={"0021", "0026", "0014"}, imports={"us", "sfx"}, est=87),   # 0.5.0: SAMPLER on a 0.4.4 Rytm (needs build/emu/f44b)
    # 0.5.0: the Rytm's own params modulated (ops 04..07). Its fastcost (in `all`) needs the timing emulator with its
    # function probe: RYTM_EMU_TIMING, default rytm-emu-timing beside RYTM_EMU's checkout (skips_emu.py's cost harness);
    # without it fastcost FAILs. est 900: 874 s measured for pm all (2026-12-13; fastexact's two runs of 94 dtboot segments
    # and its peeks, fastcost's timing windows)
    "pm":   dict(mods={"0031", "0026"}, imports={"rui", "us", "skips"}, est=900),
    "icl":  dict(mods={"0026"}, est=600),   # a test build's I-cache half lock in 0026 (5A 01 64), under the 8 KB cache model
    "ms":   dict(mods={"0026"}, imports={"sq", "rled"}, est=1100),   # the scene edit on stock pages (scene morph); its declared stock-fact probes print STOCK, not FAIL
    "ram":  dict(mods={"0026", "0029"}, imports={"rui", "sfu"}, est=120),   # the UI-task buffers in the bundle's DDR region (dirty DDR)
    # 0031-remote-keys (dev builds only, RUI_DEV=1): skipped for a tag without it (build/rui_TAG.mods)
    "rk":   dict(mods={"0031"}, imports={"rui", "sq"}, est=620),
    # core-ar2's exact skips, on at boot from 0027 (busy, heldtrig and the core trim's costvoice / costlfo / costmeter
    # need the timing emulator with its function probe: RYTM_EMU_TIMING, default rytm-emu-timing beside RYTM_EMU's checkout);
    # est 1100: 557 s measured for skips all on trim build 3 (2026-12-04, then with cost, now named-only, and without nolfo),
    # plus costfxdelay, delaytail and costsites
    "skips": dict(mods={"0027", "0021"}, imports={"us"}, est=1250),
    # 0026's built-in load meter (5A 01 60, 2D 01 60 version 2): off at boot, its reports, the lease, the flags, the
    # sound unchanged with it on (its `cost`, the timing emulator's part, is named only)
    "lm":   dict(mods={"0026"}, imports={"us", "skips"}, est=260),
    # 0026's slot read (5A 01 66 / 67, 2D 01 66 / 67) and the hello's room (layout, caps3); its `cost` (the timing
    # emulator) is named only
    "sw":   dict(mods={"0026"}, imports={"us", "skips", "lag"}, est=300),
    # 0026's FX report (5A 01 6D, 2D 01 6D / 6E, hello caps3 bit 3): the FX track's words, the sends and the tempo from the UI
    # task while FX OFFLOAD is on; its `cost` (the timing emulator) is named only
    "fxo":  dict(mods={"0026"}, imports={"us", "skips", "sfx", "sw", "lag"}, est=900),
    # 0026's FX gate (mode 1 skips the Rytm's own send FX, hello caps3 bit 4): the four call sites, the state, the
    # sound open / closed / flushing, the accumulators; its `cost`, `sitebase` and `flagoff` (other builds, the timing
    # emulator) are named only
    "fxg":  dict(mods={"0026"}, imports={"fxo", "us", "skips", "sw", "lag", "pj", "pm"}, est=1500),
    # 0026's SIDECAR LFO 1 / 2 behind the stock LFO key (lp, 0.6.0): the cycle, stock without the claim, the FX track,
    # a track change, the keys under the page, a pop-up over it, the host gone, UP + LFO
    "lpg":  dict(mods={"0026"}, imports={"sv", "rui"}, est=420),
    # 0026's LFO 2 (5A 01 0D, hello caps3 bit 5): the clone of the LFO pass bit-exact against LFO 1, the stops and their
    # fade, the refusals, the cache push; its `cost` and `budget` (the timing emulator) are named only
    # 0025's and 0026's owner of a shared voice (5A 01 0F, 2D 01 1A): one message a change, its block, the repeats, drops
    "own":  dict(mods={"0025", "0026"}, imports={"sfx", "us", "pj"}, est=330),
    # 0026's PERF amounts for the Sidecar's parameters (5A 01 0E, 2D 01 18): every source, the mute, drops, a busy project
    "prf":  dict(mods={"0025", "0026", "0029"}, imports={"sfx", "us", "pj", "skips"}, est=860),
    "lfo2": dict(mods={"0026"}, imports={"fxo", "fxg", "us", "skips"}, est=900),
}
# rled's 24 tests by their dtboot runs (rel0-3-0's job dir): stockupkeys 254, stockup 116, stocktrigup 44, upstock 38,
# menustock 23 (long runs), upamp 20, the rest 6..18 each. Every rled test is independent (Emu keeps no run state;
# stock_kw makes sections/rled_stock.snap only when it is missing: then rled is not sharded, see shards()).
RLED_UPKEYS = ["TRIG", "SRC", "SMPL", "FLTR", "AMP", "LFO", "FX", "YES", "NO", "RECORD", "PLAY", "STOP", "PAGE",
               "BD", "SD", "RS", "CP", "BT", "LT", "MT", "HT", "CH", "OH", "CY", "CB", "T14", "T15", "T16", "LEFT", "RIGHT"]
RLED_REST = ["levelhdr", "stocktrktrig", "stocktrkfx", "stockyes", "kit", "hostclose", "stockcombo", "combo", "leds",
             "ledexit", "bad", "trigs", "trkled", "upmap", "menustock", "upmappage", "stocklockpush", "upmaplist",
             "upmapmenu", "upt14", "uplr", "uplrclaim", "stockuparrows", "pgback", "pick", "pgleds"]
RLED_SHARDS = [   # (tests, env, est s after the stock_state peek change)
    (["stockupkeys"], {"UPKEYS": ",".join(RLED_UPKEYS[0:10])}, 260),
    (["stockupkeys"], {"UPKEYS": ",".join(RLED_UPKEYS[10:19])}, 240),
    (["stockupkeys"], {"UPKEYS": ",".join(RLED_UPKEYS[19:30])}, 290),
    (["stockup"], {"STOCKUP_KEYS": "6-9"}, 170),
    (["stockup", "stocktrigup"], {"STOCKUP_KEYS": "10-14"}, 290),
    (["upstock", "upamp"] + RLED_REST[:7], {}, 330),
    (RLED_REST[7:], {}, 260),
]

# Suites whose tests share nothing (each runs from the base snapshot; no state on the Emu object; a lazy cache is only
# made inside the tests that use it, so those stay in one shard: sfu's pages + names, sq's pin + pinvel) run as several
# processes. (tests, est s): the tests by their seconds in a full OS 1.74 run (.times files), balanced to about 500 s
# a shard, in the suite's own order. The runner checks the table against the script's TESTS and falls back to one
# process, with a note, when they differ (a test added to a script and not here).
SPLITS = {
    "us": [
        (["old16", "dspmod", "strict", "stale", "tagpower", "assigntrig", "installfail", "shortpart", "kitguard", "isrtag",
          "pvtcore", "taglive", "tagseq"], 600),
        (["base", "exciter", "names", "writeback", "page2", "stock", "choose", "tag", "tagkeep", "tag14"], 487),
        (["takeover", "enum", "enum36", "labels", "texts", "poweroff", "assign", "sound", "tagpool", "choosetrig",
          "assigngen"], 491),
        (["variants", "unused", "junopat", "menu", "load", "window", "taglock", "tagname", "untagged", "install",
          "tagkit1", "freshtrig"], 486),
        (["smplpage_u1", "smplayer", "smpvoices", "smpnoise", "smpswitch", "smpseq", "smplong", "smpcpu", "smpref",
          "smpshared", "smpall", "smpcore", "smpskip", "heldp2", "heldcore"], 800),   # the sample-layer tests (0.5.2): the table missed them, so us ran as one process (2,661 s)
        (["smpidle", "smpstate", "smpwav", "smpoff"], 620),   # the idle sample skip (core-ar2's on this line; 0.5.3 tests adapted)
    ],
    "sfu": [
        (["labels", "locks", "pretick", "save", "stock"], 560),   # stock reads save's (and locks') result: same shard
        (["enumlock", "enumkit", "ext", "bw", "bw2"], 441),
        (["fmname", "enum", "typelist", "cost", "bwwrap", "pages", "names", "kits"], 407),
        (["fullnames", "xpages", "xmisc", "xlock"], 430),   # the full names and the extra SEND FX pages (estimates, 2026-11-24)
        (["xkeys", "xcopy"], 340),
        (["xreset"], 370),
        (["xfix", "xcc"], 450),
        (["coresites", "uitick", "fxmarkbyte"], 130),   # core-ar2's sites 0029 hands its ids to; 0021's tick on every Sidecar page
        (["nolock"], 260),   # a refused scene / PERF lock says so, once a hold and parameter
        (["coreexact", "coreguard"], 200),   # core-ar2's patched lookups against the unpatched, id by id; the page_info guard
        (["halves", "sfxconv", "sfxdump"], 260),   # SFX1 / SFX2 as their own lockable fields; an old project's values and locks converted
        (["first12", "stoppad", "trigless", "sfxpaste", "sfxsnd"], 330),   # SFX1 / SFX2's drum-track timing (PLAY's step 1, STOP), trigless, paste, SysEx sound
    ],
    "sfx": [
        (["fx38", "lockbase", "stock"], 679),   # stock reads fx38's result: same shard (fx38 alone is ~470 s)
        (["nokit", "report", "migrate", "migrate2", "sendlock", "reload", "kitswitch"], 471),
        (["gate", "sweep", "resend", "dirtyknob", "dirtytrig", "dirtycore", "dirtystop"], 659),   # 0025's dirty gate
        (["dirtykm", "dirtykm2", "dirtyfx", "dirtysnd", "dirtyload"], 600),
        (["quiet", "quietwake", "quietback", "quietlate"], 700),   # 0.5.3 quiet: they share busy()'s cold-booted project
        (["scenepf"], 240),   # (#71) scene locks on the Sidecar's fields reported (performance depths do not play)
    ],
    "md": [
        (["fresh", "nohost", "kitload", "convert", "hold", "dspold"], 503),
        (["list", "labels", "kit", "tracks", "stuck", "dspmix", "switch"], 502),
        (["sound", "stops", "ask", "plock", "paste", "old", "marker", "same030", "samecmp"], 503),
    ],
    "sq": [
        (["recout", "recouts", "bankbook", "ledload", "savereload", "fill", "pause", "stock", "rec", "state", "scale", "dirty", "freezeprobe", "freezeframe", "freezeport", "trktrig", "trkyes",
          "playmode", "disp", "seqpage", "upcombo", "upseq", "fillwrite", "fillpersist", "fillqueue", "otherplay_live",
          "otherprobe"], 480),
        (["nextpat", "pingate", "recleds", "jump", "ticks", "switch", "mode", "solo", "hello", "pin", "pinvel", "edits", "seqedit", "fetch",
          "fetchrace", "noreload", "yestime", "trkfx", "lockkeys", "yes", "trigkey", "trkpad", "otherplay",
          "otherfm", "bankcopy", "bankclear", "bankmany"], 530),   # (the bank tests' seconds added)
    ],
    "bk": [
        (["range", "lock", "browse", "salist", "sa2a", "sabusy", "upt", "nrpn", "popups", "dspknob", "dsplistlock",
          "dspnrpn", "upsrc", "latehost", "polymenu", "uplrlist", "wtwarp", "wtbank"], 540),
        (["preset", "knob", "text", "list", "browsefunc", "browseknob", "saopen", "listlock", "scale", "banka", "tbldef",
          "dsplist", "dspbrowse", "dsptext", "dsplock", "dspold", "wtftyp"], 520),
        (["srcside", "tblblist", "tblbbrowse", "tblblock", "tblbold", "tblbguard", "tblbcover", "tblbgate", "tblbnodraw"], 528),
    ],
    "ms": [   # pagekeys is one test over 13 contexts (PAGECTX, as rled's UPKEYS): a shard each group; the rest in one
        (["pagekeys"], 300, {"PAGECTX": "main,grid,gridtrig"}),
        (["pagekeys"], 300, {"PAGECTX": "src,fltr,trig"}),
        (["pagekeys"], 300, {"PAGECTX": "chro,scne,perf"}),
        (["pagekeys"], 450, {"PAGECTX": "mute,bank,menu,fx"}),
        (["mute", "qpmute", "padword", "padtrig", "padbase", "pagelen", "pagecatch", "leds", "hdr", "edcap", "edfx", "edgrid",
          "edpick", "edpage", "edleds", "edread", "edhello", "edhold", "edrehello", "edclear", "edclr", "m2", "pagelat", "pagefast",
          "pagechord", "pageplay", "pageunarm", "edrate"], 980),
    ],
    "skips": [   # the tests by their seconds in a full OS 1.74 run (.times), the shards as measured at -j 2 (1369 s wall; 2705 s as one process)
        (["paramrange", "boot", "nolfo"], 684),
        (["paramexact", "heldtrig"], 685),   # heldtrig makes skips_stockob_* once (skips_emu.stockob_base holds a lock for it)
        (["fxblock", "null", "costvoice", "costlfo", "delaytail"], 599),
        (["fxplay", "busy", "costmeter", "costfxdelay", "costsites"], 666),
    ],
    "icl": [   # stale and held1 are ~400 s each; the rest of the 1329 s as one process in two shards
        (["stale"], 425),
        (["routine", "answer", "refuse", "meter", "notable", "empty", "spills", "window", "values", "cachectl", "probe",
          "held1"], 504),
        (["null", "gap", "spa", "slotread", "tables", "table1", "switch", "tabrefuse", "oldhost", "meter1", "state2"], 410),
    ],
    "pj": [
        (["hello", "saveto_empty", "copypaste", "clear", "locked", "init", "renameactive", "createnew", "setters",
          "loadshort"], 520),
        (["saveas", "saveto", "clearactive", "delete", "rename", "load", "loadsave", "lock", "reloadactive", "nohost",
          "kits", "pastenohost"], 530),
    ],
}
DEFAULT_EST = 300   # a suite script not in SUITES yet (see pick)
# the link resets at the restore linkreset.py may relabel in one suite, its shards' summed (each process: its LIMIT, 4):
# SUITE_RATE of the suite's continued runs (linkreset's summary lines count them), at least SUITE_FLOOR.
# Measured (the full suites on the I-cache lock build, one run): us 3 of 720 continued runs (0.42 %, the highest),
# skips 3 of 939, md 1 of 205, sfx 2 of 100, the rest 0; 9 of about 3750 in all. The base build's busiest test reset
# at 8 of 58 cut points (14 %), quiet points 0 of 35. 1 % is 2.4 times the highest suite rate: taking 0.42 % as a
# healthy suite's rate (Poisson), a healthy us (limit 8) fails about 0.4 % of runs, skips (10) 0.2 %, rled (7) 0.5 %,
# md / sq (the floor, 4) 0.2 % / 0.1 %: about 2 % for a whole --full run. A build that resets at 2 % of its restores
# fails us 95 % of the time, at the busiest test's 14 % always; at 1 % us catches it about a third of the time, and a
# small suite (under 400 runs: the floor) catches only a high rate. The floor is the per-process LIMIT: under it the
# count is too small for a rate. LINK_GUARD_SUITE_RATE (a fraction) / LINK_GUARD_SUITE_FLOOR: others
SUITE_RATE = float(os.environ.get("LINK_GUARD_SUITE_RATE", "0.01"))
SUITE_FLOOR = int(os.environ.get("LINK_GUARD_SUITE_FLOOR", "4"))


def suite_limit(runs):
    """the relabels a suite with RUNS continued runs may have"""
    return max(SUITE_FLOOR, math.ceil(SUITE_RATE * runs - 1e-9))

# files -> suites. ALL: everything in the image or every harness reads it. NONE: nothing a suite runs.
ALL_PATHS = ("mods/0000-shared/", "mods/0027-elekloader/", "mods/0028-elek-hello/", "registry/", "re/symbols.toml",
             "re/os/",   # the OS ports' address maps: every suite runs on a ported tree
             
             "stock/", "tools/build.py", "tools/layout.py", "tools/symbols.py", "tools/icl_table.py", "tools/cacr_sites.py",
             "Makefile", "tools/emu/us_base.sh",
             "tools/emu/us_ui.json", "tools/emu/us_window.py", "tools/emu/sidecar_host.py", "tools/emu/linkreset.py",
             "build/suites/run.sh", "VERSION",
             "re/os/")   # the port's address map: every 1.74 suite runs through it

NONE_PATHS = ("docs/", "re/subsystems/", "re/ghidra/", "tools/comp/", "tools/test_", "tools/cavescan.py",
              "tools/verify.py", "tools/release_check.py", "tools/voice_dac_timing.py", "tools/us_records.py",
              "tools/emu/suites.py", "tools/emu/README.md", "tools/fixloop.", "tools/emu/el_area.py", "tools/emu/sfxmiss.py", "LICENSE", "NOTICE", ".gitignore",
              "requirements.txt", "README.md", "CLAUDE.md", ".github/")
# measurement scripts (the locked ways' contents / machine-list lag), not suites; no suite imports them
NONE_PATHS += ("tools/emu/lag_emu.py", "tools/emu/lag_base.sh", "tools/emu/mll_emu.py", "tools/emu/soak_emu.py",
               "tools/emu/keytime_emu.py", "tools/emu/hostcost_emu.py", "tools/emu/modcost_emu.py",
               "tools/emu/boot_emu.py", "tools/emu/ssdpath.py")
PATH_SUITES = {"tools/build_rui.sh": set(SUITES),
               "tools/emu/snapclean.py": set(SUITES),   # every suite script imports it (end snapshots, the exit path)
               "tools/emu/obclient.py": {"fxin", "sv"},   # fxin and sv import it; pick() adds every importer of sv_emu (bk, lpg ...: their hosts use it too)
               "tools/emu/known_failures.json": {"rled", "lm", "sv"},   # the suites whose verdicts it changes (an entry for another suite adds it here) "tools/looper_base.sh": set(SUITES),
               "tools/emu/sfu_pretick.s": {"sfu"},   # sfu_emu pretick's stub
               "tools/emu/core_probe.s": {"sfu"},    # sfu_emu coreexact / coreguard's stub
               "tools/emu/core_guardcall.s": {"sfu"},   # sfu_emu coreguard's (warm) stub
               "tools/rkeys_client.sh": {"rk"},
               "tools/emu/fixtures/same030-reports.json": {"md"},   # md_emu samecmp's dumped reports
               "tools/emu/own_dist.py": {"own"},                    # a measuring tool, no suite
               "tools/emu/fixtures/stoplfo-rows.json": {"fxo"},     # fxo_emu stopband's dumped rows
               # 0026's LFO 2 clone entry (build/lf2_clone.inc): tools/build.py imports it on every build and refuses
               # the build on a bad entry, as build.py itself
               "tools/lf2_clone.py": set(SUITES)}
# the mods every image carries (enabled by default, stock sites) that no suite is about: the quick suites that boot
# the image and drive its UI, as a smoke test (the full set runs before a flash)
SMOKE = ["frz", "td", "fxin", "rui", "sv"]
STOCK_SITE_MODS = {"0002", "0003", "0004", "0006", "0008", "0009", "0010", "0012", "0013", "0020"}


HOST_FILES = ("sim/protocol.py", "sim/remote_ui.py")   # RYTM_TEENSY's modules the rui family imports


def carries_0031(tag):
    """Does TAG's build carry 0031-remote-keys (build/rui_TAG.mods, tools/build_rui.sh's list)? None: unknown."""
    path = os.path.join(ROOT, "build", f"rui_{tag}.mods")
    if not os.path.exists(path):
        return None
    return "0031-remote-keys" in open(path).read().split()


def importers(name):
    """name and every suite importing it, transitively."""
    out, todo = {name}, [name]
    while todo:
        n = todo.pop()
        for s, d in SUITES.items():
            if n in d.get("imports", ()) and s not in out:
                out.add(s)
                todo.append(s)
    return out


def pick(files):
    """-> ({suite: [reason]}, [notes])."""
    why, notes = {}, []

    def add(suites, reason):
        for s in suites:
            why.setdefault(s, []).append(reason)

    for f in files:
        if f in PATH_SUITES:
            add(PATH_SUITES[f], f)
            if f == "tools/emu/obclient.py":
                add(importers("sv"), f)
        elif f.startswith(ALL_PATHS):
            add(SUITES, f)
        elif f.startswith(NONE_PATHS) or f.endswith(".md"):
            continue
        elif f.startswith("tools/emu/") and f.endswith("_emu.py"):
            name = f[10:-7]
            if name in SUITES:
                add(importers(name), f)
            else:   # not a registered suite (a new script, or one run by hand: imp, upg): no run names it; --tests runs it
                notes.append(f"{f}: not in SUITES (suites.py), so no suite runs for it; register it there (mods, imports, est)")
        elif f.startswith("mods/"):
            mod = f.split("/")[1][:4]
            hit = [s for s, d in SUITES.items() if mod in d["mods"]]
            if hit:
                add(hit, f)
            elif mod in STOCK_SITE_MODS:
                add(SMOKE, f + " (smoke)")
                notes.append(f"{f}: no suite is about mod {mod}; the smoke set runs (and --full before a flash)")
            else:
                add(SUITES, f + " (unknown mod)")
        else:
            add(SUITES, f + " (unmapped path)")
            notes.append(f"{f}: not in suites.py's map, so every suite; map it (ALL_PATHS / NONE_PATHS)")
    return why, notes


def changed_files(rev):
    """Files differing from rev (a commit: plus the working tree's edits and untracked files; a range A..B: only it)."""
    git = ["git", "-C", ROOT]
    out = subprocess.run(git + ["diff", "--name-only", rev], capture_output=True, text=True, check=True).stdout.split()
    if ".." not in rev:
        out += subprocess.run(git + ["ls-files", "--others", "--exclude-standard"], capture_output=True, text=True,
                              check=True).stdout.split()
    return sorted(set(out))


# ---- the jobs
def cmd(py, suite, tag, tests):
    return [py, os.path.join("tools", "emu", f"{suite}_emu.py"), tag] + (tests or ["all"])


def script_names(suite, var):
    """A suite script's TESTS keys (var "TESTS") or a list literal (var "UPKEYS"), read without importing it."""
    tree = ast.parse(open(os.path.join(ROOT, "tools", "emu", f"{suite}_emu.py")).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == var for t in node.targets):
            v = node.value
            if isinstance(v, ast.Call):   # dict(a=t_a, ...)
                return [k.arg for k in v.keywords]
            if isinstance(v, ast.Dict):
                return [k.value for k in v.keys]
            return [x.elts[0].value if isinstance(x, ast.Tuple) else x.value for x in v.elts]   # (CTX: (name, events), ...)
    return None


def table_problems():
    """[problem]: the shard tables against the suite scripts, each a line. The shards of a suite together must run exactly the
    tests its script's `all` runs (TESTS): a test in no shard (it would silently not run), a shard naming a test the script
    does not have, a test in two shards (an env shard repeats its test on purpose: ms pagekeys, one PAGECTX each), and for ms
    the PAGECTX groups against the script's CTX, for rled the UPKEYS against its script's. main() stops on any of these."""
    out = []
    for suite, ents in SPLITS.items():
        names = script_names(suite, "TESTS")
        if names is None:
            out.append(f"SPLITS[{suite!r}]: {suite}_emu.py has no TESTS table to compare with")
            continue
        plain = [t for e in ents if not (e[2] if len(e) > 2 else {}) for t in e[0]]
        withenv = [t for e in ents if (e[2] if len(e) > 2 else {}) for t in e[0]]
        got = set(plain) | set(withenv)
        for what, bad in (("a test in no shard", sorted(set(names) - got)),
                          ("a shard names a test that is not in TESTS", sorted(got - set(names))),
                          ("a test in two shards", sorted({t for t in plain if plain.count(t) > 1} | (set(plain) & set(withenv))))):
            if bad:
                out.append(f"SPLITS[{suite!r}] vs {suite}_emu.py's TESTS: {what}: {' '.join(bad)}")
    ctx = script_names("ms", "CTX")
    if ctx is not None:
        used = [c for e in SPLITS["ms"] if len(e) > 2 and "PAGECTX" in e[2] for c in e[2]["PAGECTX"].split(",")]
        if sorted(used) != sorted(ctx):
            out.append(f"SPLITS['ms']: the PAGECTX groups {sorted(used)} are not ms_emu.py's CTX {sorted(ctx)}")
    tests = [t for ts, _, _ in RLED_SHARDS for t in ts]
    names = script_names("rled", "TESTS") or []
    if set(tests) != set(names):
        out.append(f"RLED_SHARDS vs rled_emu.py's TESTS: in no shard {sorted(set(names) - set(tests))}, "
                   f"not in TESTS {sorted(set(tests) - set(names))}")
    if script_names("rled", "UPKEYS") != RLED_UPKEYS:
        out.append("RLED_UPKEYS differs from rled_emu.py's UPKEYS")
    return out


def shards(suite, emu, shard, notes):
    """[(job name, tests or None for all, extra env, est s)]"""
    if suite == "rled" and shard:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ostarget                        # the tree's OS: rled_emu.py's STOCK_BASE
        base = "rled_stock" + ("" if ostarget.tree_os() == "1.73" else "_os" + ostarget.tree_os())
        if not os.path.exists(os.path.join(emu, "sections", base + ".snap")):
            notes.append(f"rled not sharded: sections/{base}.snap is missing (its first run makes it)")
        else:
            return [(f"rled.{i + 1}", t, e, est) for i, (t, e, est) in enumerate(RLED_SHARDS)]
    elif suite in SPLITS and shard:   # (table_problems() has stopped the run before here when a table is wrong)
        return [(f"{suite}.{i + 1}", e[0], e[2] if len(e) > 2 else {}, e[1]) for i, e in enumerate(SPLITS[suite])]
    est = SUITES.get(suite, {}).get("est", DEFAULT_EST) if suite != "rled" else 1700   # rled unsharded (estimate)
    return [(suite, None, {}, est)]


def est_key(j):
    """A job's key in build/suites/est.json: its name and what it runs (a changed shard table is a new key)."""
    return j["name"] + "|" + ",".join(j["tests"] or ["all"]) + "|" + ",".join(f"{k}={v}" for k, v in j["env"].items())


def load_est(sdir):
    try:
        return json.load(open(os.path.join(sdir, "est.json")))
    except (OSError, ValueError):
        return {}


MADE_HERE = {"ffstock"}   # bases a suite makes itself when missing (sfx's StockEmu: us_ffstock from stock/), not needed
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


@functools.lru_cache(maxsize=None)
def module_index(mod):
    """tools/emu/MOD.py read: ({function: (refs, calls)}, refs outside any function, {test: function}). refs:
    {(tag, env var or None, files or None)}: an Emu(...) (files None: the whole build: its manifest, firmware and base),
    or files read directly ("emu:sections/us_rel0-3-1.img", "root:build/emu/{tag}/smpref.bin"); calls: {(module,
    function)} it calls in tools/emu modules (H.f with H an imported module, f imported from one, a local f)"""
    path = os.path.join(ROOT, "tools", "emu", f"{mod}.py")
    if not os.path.exists(path):
        return {}, set(), {}
    tree = ast.parse(open(path).read())
    here = lambda m: os.path.exists(os.path.join(ROOT, "tools", "emu", f"{m}.py"))   # noqa: E731
    mods, names = {}, {}   # alias -> module; name -> (module, name) (from M import name)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update({a.asname or a.name: a.name for a in n.names if here(a.name)})
        elif isinstance(n, ast.ImportFrom) and n.module and here(n.module):
            names.update({a.asname or a.name: (n.module, a.name) for a in n.names})
    local = {n.name for n in tree.body if isinstance(n, FUNCS)}

    def val(n, bound):
        """(tag, var) of a string, an os.environ.get(VAR[, default]) or a name bound to either; else None"""
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value, None
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and \
                "environ" in ast.unparse(n.func.value) and 1 <= len(n.args) <= 2 and \
                all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in n.args):
            return (n.args[1].value if len(n.args) == 2 else None), n.args[0].value
        return bound.get(n.id) if isinstance(n, ast.Name) else None

    def emu_file(parts):
        """a path inside the emulator from os.path.join's string parts ("sections", "us_x.img" / "sections/led.img")"""
        s = "/".join(parts)
        m = re.search(r"(?:^|/)((?:sections|fw)/((?:AR173_)?us_([\w.-]+?)\.(?:img|snap|json|syx)|led\.img))$", s)
        if not m or (m.group(3) in MADE_HERE):
            return None
        return m.group(3), None, ("emu:" + m.group(1),)

    def scan(node):
        bound = {x.targets[0].id: r for x in ast.walk(node) if isinstance(x, ast.Assign) and len(x.targets) == 1
                 and isinstance(x.targets[0], ast.Name) and (r := val(x.value, {}))}
        refs, calls = set(), set()
        for x in ast.walk(node):
            if not isinstance(x, ast.Call):
                continue
            f = x.func
            if (getattr(f, "id", None) == "Emu" or getattr(f, "attr", None) == "Emu") and x.args and \
                    (r := val(x.args[0], bound)) and (r[0] or r[1]):
                refs.add((r[0], r[1], None))
            elif ast.unparse(f) == "os.path.join":
                parts = [a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else None for a in x.args]
                consts = [p for p in parts if p is not None]
                if (r := emu_file(consts)):
                    refs.add(r)
                k = next((k for k in range(len(parts) - 3) if parts[k:k + 2] == ["build", "emu"]), None)
                if k is not None and parts[k + 3] is not None and (v := val(x.args[k + 2], bound)):
                    refs.add((v[0], v[1], (f"root:build/emu/{{tag}}/{parts[k + 3]}",)))
            if isinstance(f, ast.Name):
                if f.id in local:
                    calls.add((mod, f.id))
                elif f.id in names:
                    calls.add(names[f.id])
            elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in mods:
                calls.add((mods[f.value.id], f.attr))
        for x in ast.walk(node):   # a literal path not in a join ("sections/led.img")
            if isinstance(x, ast.Constant) and isinstance(x.value, str) and "/" in x.value and (r := emu_file([x.value])):
                refs.add(r)
        return refs, calls
    funcs = {n.name: scan(n) for n in tree.body if isinstance(n, FUNCS)}
    rest = set()
    for n in tree.body:
        if not isinstance(n, FUNCS):
            rest |= scan(n)[0]
    tests = {}
    for n in tree.body:   # TESTS = dict(name=t_name, ...) or {"name": t_name, ...}
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "TESTS" for t in n.targets):
            v = n.value
            pairs = [(k.arg, k.value) for k in v.keywords] if isinstance(v, ast.Call) else \
                [(k.value, x) for k, x in zip(v.keys, v.values)] if isinstance(v, ast.Dict) else []
            tests = {k: x.id for k, x in pairs if isinstance(x, ast.Name)}
    return funcs, rest, tests


def reach(mod, func):
    """the refs of MOD.FUNC and of every tools/emu function it calls, transitively"""
    out, seen, todo = set(), set(), [(mod, func)]
    while todo:
        m, f = todo.pop()
        if (m, f) in seen:
            continue
        seen.add((m, f))
        refs, calls = module_index(m)[0].get(f, (set(), set()))
        out |= refs
        todo += calls
    return out


def references(suite):
    """{test: {(tag, env var or None, files or None)}}: the other builds and emulator files SUITE's tests need, read
    from its script and the functions they call in it and in the suite modules it imports (module_index). A ref
    outside a function, or in a function of the script that no test reaches (called some other way), is every
    test's ("*"); one in another module's function no test reaches does not count."""
    funcs, rest, tests = module_index(f"{suite}_emu")
    out = {t: r for t, f in tests.items() if (r := reach(f"{suite}_emu", f))}
    used = set()
    todo = [(f"{suite}_emu", f) for f in tests.values()]
    while todo:
        m, f = todo.pop()
        if (m, f) not in used:
            used.add((m, f))
            todo += module_index(m)[0].get(f, (set(), set()))[1]
    rest |= set().union(set(), *(r for f, (r, _) in funcs.items() if (f"{suite}_emu", f) not in used))
    if rest:
        out["*"] = rest
    return out


def needs(suite, tests, env):
    """{(tag, file or None): [who needs it]}: the reference builds (file None: its manifest, firmware and base) and the
    files SUITE's tests (None: all of them) need, env's overrides applied; a ref only an unset variable names (US_REF)
    is none"""
    out = {}
    for t, refs in references(suite).items():
        if t == "*" or tests is None or t in tests:
            for tag, var, files in refs:
                tag = env.get(var, tag) if var else tag
                if var and not tag:
                    continue
                for f in files or (None,):
                    w = out.setdefault((tag, f.replace("{tag}", tag or "") if f else None), [])
                    w.append(f"{suite} {'(its helpers)' if t == '*' else t}{f' ({var})' if var else ''}")
    return out


def missing(jobs, tag, root, emu, env):
    """The files the jobs need that are not there, a line each with how to get it: the build's own base (manifest in
    build/emu/TAG/, firmware and snapshot in the emulator: tools/emu/us_base.sh TAG), each reference build's (other
    builds a test boots) and the files a test reads directly (references())"""
    who = {}
    for j in jobs:
        for k, ws in needs(j["suite"], j["tests"], env).items():
            who.setdefault(k, [])
            who[k] += [w for w in ws if w not in who[k]]
    out = []
    builds = [tag] + sorted({t for t, f in who if f is None} - {tag})
    for t in builds:
        man = os.path.join(root, "build", "emu", t, "manifest.json")
        base = [f for f in [os.path.join(emu, "fw", f"AR173_us_{t}.syx")] + [os.path.join(emu, "sections", f"us_{t}.{x}")
                                                                           for x in ("snap", "json", "img")]
                if not os.path.exists(f)]
        by = ", ".join(who.get((t, None), []))
        if t == tag:
            out += [f"{f}: the base of {tag}: make it with tools/emu/us_base.sh {tag} (right after building it)"
                    for f in ([] if os.path.exists(man) else [man]) + base]
            continue
        if not os.path.exists(man):
            out.append(f"{man}: reference build {t}, for {by}: copy build/emu/{t}/ (manifest.json and its .elf files) "
                       f"from an older mods worktree that has it")
        if base:
            out.append(f"{', '.join(base)}: reference build {t}'s base in the emulator, for {by}: copy them from an "
                       f"emulator checkout that has them, or run tools/emu/us_base.sh {t} in a mods worktree that has "
                       f"{t}'s .syx and manifest")
    for (t, f), ws in sorted(who.items(), key=lambda kv: (kv[0][0] or "", kv[0][1] or "")):
        if f is None:
            continue
        where_, rel = f.split(":", 1)
        path = os.path.join(emu if where_ == "emu" else root, rel)
        if os.path.exists(path) or (t in builds and where_ == "emu" and re.search(rf"us_{re.escape(t)}\.", rel)):
            continue   # (a build's own base files: named with the build above)
        how = (f"copy it from an emulator checkout that has it" + (f", or run tools/emu/us_base.sh {t} in a mods "
               f"worktree that has {t}'s .syx and manifest" if t else "")) if where_ == "emu" else \
            f"run those tests on {t} first (they write it), or copy build/emu/{t}/ from a worktree that has it"
        out.append(f"{path}: read by {', '.join(ws)}: {how}")
    return out


def setup(jobdir):
    """A fresh job dir: the manifests and symbol objects of every build, nothing else (run.sh's setup)."""
    shutil.rmtree(jobdir, ignore_errors=True)
    os.makedirs(os.path.join(jobdir, "tmp"))
    src = os.path.join(ROOT, "build", "emu")
    for t in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        if not os.path.isdir(os.path.join(src, t)):
            continue
        os.makedirs(os.path.join(jobdir, t), exist_ok=True)
        for f in os.listdir(os.path.join(src, t)):
            if f == "manifest.json" or f.endswith(".elf"):
                shutil.copy(os.path.join(src, t, f), os.path.join(jobdir, t, f))


def counts(path):
    p = f = 0
    for line in open(path, errors="replace"):
        s = line.lstrip()
        if s.startswith(("PASS ", "PASS:")):
            p += 1
        elif s.startswith(("FAIL ", "FAIL:")):
            f += 1
    return p, f


# a check or a test a suite skipped, in every wording the suite scripts print: "  SKIP  answer: ..." (icl), "-- xpages:
# SKIP: ..." (sfu), "    host drop: skipped (...)" (sfu), "    re-plug: skipped (...)" / "    skipped (...)" (rui),
# "    busy: not run: no usable timing emulator (...)" (skips, lm). Not a line that only mentions skips ("voice-blocks
# skipped: on 3", "delay skipped 0", "core skips")
SKIP = re.compile(r"\s*SKIP\b|-- \w+: SKIP\b|\s+(?:[\w -]+: )?skipped \(|\s+\w+: not run:")
# the skips a --full run (the flash candidate's) lets through, (suite, test): why. Any other skip fails a --full run;
# the list is printed at its end
XHOST_WHY = ("SEND FX pages 2 / 3 on the host side (protocol.sendfx_xknobs, 22 ver 3): the host piece exists on no "
             "release line's host tree, only on an unmerged host branch; the Pi's host cannot drive these pages yet")
SKIP_ALLOW = {("sfu", t): XHOST_WHY for t in ("xpages", "xmisc", "xlock", "xkeys", "xcopy", "xreset", "xfix", "xcc")}
SKIP_ALLOW[("icl", "answer")] = ("the masked-time bound needs the timing emulator (DTEMU_TIMING); the icl gap test "
                                 "checks the same bound there")
SKIP_ALLOW.update({("din", t): "needs an emulator that sends DIN MIDI at the wire's rate (RYTM_EMU_DIN); only one machine has it: "
                              "a flash candidate needs this suite's run from there" for t in ("race", "wire", "clock")})
# An allowed test is allowed for its own skip line only: sfu's x-tests for the "-- t: SKIP: ..." line the host-side check
# prints, icl's answer for its "SKIP  answer: ..." line. Any other skip in the same test (sfu xreset and xfix also print
# "host drop: skipped" when the dtboot cannot drop the host) still fails a --full run.
SKIP_ALLOW_LINE = {"sfu": re.compile(r"-- \w+: SKIP\b"), "icl": re.compile(r"\s*SKIP\b"), "din": re.compile(r"\s*SKIP\b")}


def skip_allowed(suite, test, line):
    return (suite, test) in SKIP_ALLOW and bool(SKIP_ALLOW_LINE[suite].match(line))


def skip_list(path):
    """[(test, line)]: the skips in a job's log, each with the test it is in (its header, or the last before it)"""
    out, test = [], None
    for x in open(path, errors="replace"):
        m = re.match(r"(?:== |-- )(\w+)", x)
        test = m.group(1) if m else test
        if SKIP.match(x):
            out.append((test, x.strip()))
    return out


def harness(path):
    """the link resets at the restore the job's guard relabelled (linkreset.py's summary lines), None without one"""
    n = [int(m.group(1)) for m in re.finditer(r"^HARNESS: summary: (\d+) relabelled", open(path, errors="replace").read(),
                                              re.M)]
    return sum(n) if n else None


def continued(path):
    """the continued runs the job's guard looked at (linkreset.py's summary lines: 'of R continued runs')"""
    return sum(int(x) for x in re.findall(r"^HARNESS: summary: .*? of (\d+) continued runs", open(path, errors="replace")
                                         .read(), re.M))


HEADER = re.compile(r"^(?:== |-- )(\w+)|^(\w+):$", re.M)   # a test's first line ("== combo", "-- routine: ...", "name:")
# a suite script's last line: "ALL PASS" or its FAILED form ("FAILED: ...", "2 FAILED: [...]", "PASS: 0 failed",
# "FAIL: 1 failed: ...", "1 FAIL: ...", ar's "ar: ..."); a shard that exits 1 without it stopped before its end
END = re.compile(r"(?:\w+: )?(?:ALL PASS|FAILED\b|\d+ FAILED\b|\d+ FAIL:|PASS: \d+ failed|FAIL: \d+ failed)")


def unhandled(tail):
    """Do these lines (a log's, the summary lines and blanks left out) end in the interpreter's report of an
    unhandled exception: its 'Traceback (most recent call last):', indented frames, then the exception's line?"""
    i = max((k for k, x in enumerate(tail) if x.startswith("Traceback (most recent call last):")), default=None)
    rest = tail[i + 1:] if i is not None else []
    return bool(rest) and all(x.startswith(" ") for x in rest[:-1]) and \
        re.match(r"[A-Za-z_][\w.]*(:|$)", rest[-1]) is not None


def crash(job, rc, path):
    """Did the job crash: an unhandled exception at the log's end (a non-zero exit), a kill, an exit above 1, or exit 1
    without the suite's end line (sys.exit("no link") after an earlier FAIL)? A traceback a test prints and goes on
    from is none. -> None, or {why, at: the test it was in (its last test header; None before the first), not_run: the
    job's tests after it (the tests whose header never came)}"""
    text = open(path, errors="replace").read()
    tail = [x for x in text.splitlines() if x.strip() and not x.startswith("HARNESS: summary:")]
    last = tail[-1].strip() if tail else ""
    why = "a traceback" if rc != 0 and unhandled(tail) else f"killed (signal {-rc})" if rc < 0 else \
        f"exit {rc}" if rc > 1 else f"exit 1 before the end line: {last[:120]}" if rc == 1 and not END.match(last) \
        else None
    if not why:
        return None
    tests = job["tests"] or script_names(job["suite"], "TESTS") or []
    seen = [t for t in dict.fromkeys(a or b for a, b in HEADER.findall(text)) if t in tests]
    return dict(why=why, at=seen[-1] if seen else None, not_run=[t for t in tests if t not in seen])


def top_imports(name):
    """the tools/emu modules tools/emu/NAME.py imports at module level (an import inside a function may not run)"""
    path = os.path.join(ROOT, "tools", "emu", f"{name}.py")
    if not os.path.exists(path):
        return set()
    out, todo = set(), list(ast.parse(open(path).read()).body)
    while todo:
        n = todo.pop()
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module.split(".")[0])
        elif not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            todo += [c for c in ast.iter_child_nodes(n) if isinstance(c, ast.stmt)]
    return {m for m in out if os.path.exists(os.path.join(ROOT, "tools", "emu", f"{m}.py"))}


def guarded(suite):
    """Does every process of SUITE run under the link-reset guard (its script imports linkreset.py at module level,
    itself or through the tools/emu modules it imports so)? Each such process prints linkreset's summary at its end."""
    seen, todo = set(), [f"{suite}_emu"]
    while todo:
        for m in top_imports(todo.pop()) - seen:
            seen.add(m)
            todo.append(m)
    return "linkreset" in seen


KNOWN_FILE = "known_failures.json"


def known_failures(root=None):
    """tools/emu/known_failures.json: [{suite, check, reason, since[, detail][, stem][, flaky]}]. A check FAIL line of that suite
    that names exactly `check` (the check's whole name; with `detail`: and that detail) is KNOWN, not a failure: the suite's
    verdict is KNOWN when nothing else failed, in a check line or in the end line. flaky: it fails only sometimes (a pass
    is expected too); otherwise a PASS line containing `stem` (default: check; the text the check's name has when it passes)
    means the failure is gone and the entry stale, which the summary says."""
    try:
        with open(os.path.join(root or ROOT, "tools", "emu", KNOWN_FILE)) as f:
            return json.load(f)
    except OSError:
        return []


CHECK_FAIL = re.compile(r"\s*FAIL(?!ED)[: ]")   # a check's FAIL line ("FAIL: x", "  FAIL  x"), not "FAILED: ..." / "3 FAIL: ..."
LAST_FAIL = re.compile(r"\s*FAIL: \d+ failed")   # (pc's / md's end line)


def fail_lines(path):
    return [x.rstrip("\n") for x in open(path, errors="replace") if CHECK_FAIL.match(x) and not LAST_FAIL.match(x)]


END_FAIL = re.compile(r"\s*(?:\d+ )?FAILED: (.*)|\s*\d+ FAIL: (.*)")   # the end line naming the failed checks
NAMES_ONLY = re.compile(r"[\s\[\]'\",]*")


def covers(entry, line):
    """does a known_failures entry cover this check FAIL line: the line is exactly the check's name, or the name and its
    detail (" - detail" / "   [detail]"), and with the entry's `detail` the detail is that one"""
    m = re.match(r"\s*FAIL(?::\s+|\s+)(.*)", line)
    rest, name, detail = m.group(1) if m else "", entry["check"], entry.get("detail")
    if rest == name:
        return detail is None
    for pre, post in ((" - ", ""), ("   [", "]")):
        if rest.startswith(name + pre) and rest.endswith(post):
            return detail is None or rest[len(name + pre):len(rest) - len(post)] == detail
    return False


def end_lines_only_known(path, mine):
    """does every end line of the log ("FAILED: [...]", "3 FAIL: a, b") name nothing but checks of `mine`"""
    for x in open(path, errors="replace"):
        m = END_FAIL.match(x)
        if m and not LAST_FAIL.match(x):
            rest = m.group(1) or m.group(2) or ""
            for name in sorted({e["check"] for e in mine}, key=len, reverse=True):
                rest = rest.replace(name, "")
            if not NAMES_ONLY.fullmatch(rest.strip()):
                return False
    return True


def known_of(suite, logs, entries):
    """-> (known, other, stale): this suite's check FAIL lines in the logs that a known_failures entry covers (line, entry),
    those it does not cover (and an end line naming a check no entry covers, as a line of its own), and the non-flaky entries whose check passed in these logs (a PASS line) and failed in none"""
    mine = [e for e in entries if e["suite"] == suite]
    known, other, pass_seen = [], [], set()
    for path in logs:
        for x in fail_lines(path):
            e = next((e for e in mine if covers(e, x)), None)
            (known.append((x, e)) if e else other.append(x))
        if not end_lines_only_known(path, mine):
            other.append(f"(an end line of {os.path.basename(path)} names a failure that is not a known check)")
        text = open(path, errors="replace").read()
        pass_seen |= {i for i, e in enumerate(mine) if re.search(r"^\s*PASS\b.*" + re.escape(e.get("stem", e["check"])), text, re.M)}
    failed = {id(e) for _, e in known}
    stale = [e for i, e in enumerate(mine) if i in pass_seen and id(e) not in failed and not e.get("flaky")]
    return known, other, stale


def judge(suite, jobs, fin, strict=False, known=()):
    """A suite's verdict from its shards (jobs, and fin: each one's final {rc, secs, log}; known: known_failures()'s
    entries): rc (the first non-zero shard's, 1 when only the checks below fail it; 0 when only known failures did and the
    verdict is KNOWN, with `known` their lines and `stale` the entries that passed), passed / failed, skips and skip_lines, harness (the relabels summed over the shards;
    None: no guard), no_summary (a guarded shard without linkreset's summary line: it died), verdict ok / SKIP (passed
    with skips) / FAIL and reasons (a line each), crashed ({shard: crash()}), skip_list [(test, line)] and allowed
    [(test, why)]. strict (a --full run): a skip not on SKIP_ALLOW fails the suite"""
    rc = next((r["rc"] for r in fin if r["rc"] != 0), 0)
    p = f = 0
    for r in fin:
        pp, ff = counts(r["log"])
        p, f = p + pp, f + ff
    sk = [x for r in fin for x in skip_list(r["log"])]
    skipped = [x for _, x in sk]
    allowed = list(dict.fromkeys((t, SKIP_ALLOW[(suite, t)]) for t, x in sk if skip_allowed(suite, t, x)))
    hs = {j["name"]: harness(r["log"]) for j, r in zip(jobs, fin)}
    guard = guarded(suite) or any(h is not None for h in hs.values())
    no_summary = [n for n, h in hs.items() if guard and h is None]
    hn = sum(h for h in hs.values() if h is not None) if guard else None
    runs = sum(continued(r["log"]) for r in fin)
    limit = suite_limit(runs) if guard else None
    crashed = {j["name"]: c for j, r in zip(jobs, fin) if (c := crash(j, r["rc"], r["log"]))}
    reasons = []
    for n, c in crashed.items():
        reasons.append(f"crashed: {n} ({c['why']}) {'in ' + c['at'] if c['at'] else 'before its first test header'}; "
                       + (f"did not run: {' '.join(c['not_run'])}" if c["not_run"] else "no test after it left"))
    if hn is not None and hn > limit:
        reasons.append(f"harness: {hn} link resets at the restore relabelled in {runs} continued runs over the suite's "
                       f"shards, limit {limit} ({SUITE_RATE:.0%} of them, at least {SUITE_FLOOR}: the harness's own rate; "
                       f"more: look at why the link resets)")
    if strict:
        for t, x in sk:
            if not skip_allowed(suite, t, x):
                reasons.append(f"skip in a --full run, not on suites.py's SKIP_ALLOW: {t}: {x}")
    for n in no_summary:
        reasons.append(f"harness: {n} ended without linkreset's summary line (killed, or died before its end): its "
                       f"relabels are not counted")
    bad = rc != 0 or bool(reasons)
    kn, other, stale = known_of(suite, [r["log"] for r in fin], known)
    only_known = bad and rc == 1 and not reasons and bool(kn) and not other   # nothing failed but what known_failures.json lists
    if only_known:
        bad, rc = False, 0
    return dict(rc=rc or int(bad), passed=p, failed=f, skips=len(skipped), skip_lines=skipped, skip_list=sk,
                allowed=allowed, harness=hn, runs=runs, limit=limit,
                no_summary=no_summary, crashed=crashed, reasons=reasons,
                verdict="FAIL" if bad else "KNOWN" if only_known else "SKIP" if skipped else "ok",
                known=[f"{x.strip()[:200]}   [KNOWN since {e['since']}: {e['reason']}]" for x, e in kn],
                stale=[f"UNEXPECTED PASS: {e.get('stem', e['check'])!r} passed, it is listed as known ({e['reason']}): remove it from "
                       f"tools/emu/{KNOWN_FILE}" for e in stale])


def harness_col(v):
    """judge()'s harness for the suite's line: the sum / the suite's limit, '-' (no guard), 'no summary' for shards
    without the line"""
    if v["harness"] is None:
        return "     -"
    return f"{v['harness']:4d}/{v['limit']:<3d}" + (f" ({len(v['no_summary'])} no summary)" if v["no_summary"] else "")


def emu_path(env):
    """The emulator checkout: RYTM_EMU (default ../rytm-emu), ~ expanded, a relative path from the tree's root (the
    jobs run there), whatever the caller's cwd. suites.py hands the jobs and tools/test_linkreset.py this path."""
    return os.path.normpath(os.path.join(ROOT, os.path.expanduser(env.get("RYTM_EMU") or ENV_DEFAULTS["RYTM_EMU"])))


def out_dir(out, tests):
    """Where a run writes its logs, summaries, est.json and job dirs: --out; without it build/suites, or for named
    tests (--tests) build/suites-named, so they never replace a full run's files"""
    return os.path.abspath(out) if out else os.path.join(ROOT, "build", "suites-named" if tests else "suites")


def ssd_out(tag, tests):
    """(the SSD output directory of a run without --out, or None; the line that says where the output goes, or None when
    no SSD is configured; the directory as $SIDECAR_SSD/..., or None)"""
    ssd, why = ssd_dir()
    if not ssd:
        return None, (f"note: output on the internal disk: {why}" if ssdpath.configured() else None), None
    d = os.path.join(ssd, "out", ssdpath.tree_label(ROOT), tag, "suites-named" if tests else "suites")
    need = max(OUT_EST, dir_size(d))
    if (why := ssdpath.room(ssd, need)):          # (no room: nothing is written there, not even the lock file)
        return None, f"note: output on the internal disk: {why}", None
    held = ssdpath.lock(ssd, LOCK_WAIT)
    if not held:
        return None, f"note: output on the internal disk: another writer kept the SSD's write lock {LOCK_WAIT} s", None
    try:
        if (why := ssdpath.room(ssd, need)):
            return None, f"note: output on the internal disk: {why}", None
        ssdpath.reserve(ssd, need, out=d)
        atexit.register(ssdpath.release, ssd)
    finally:
        held.close()
    return d, f"note: output on the SSD: {ssdpath.show(d, ssd)}", ssdpath.show(d, ssd)


OUT_EST = 3 * 10**9   # bytes a run may write (its job dirs included) when no earlier run of the tag says more
LOCK_WAIT = 120       # seconds to wait for the SSD's write lock (diskclean's copy, make_job's pack) before the internal disk


def dir_size(d):
    """bytes on disk under D (an earlier run's output: what this one will likely write again); 0 when missing"""
    t = 0
    for p, _, files in os.walk(d):
        for n in files:
            try:
                t += os.lstat(os.path.join(p, n)).st_blocks * 512
            except OSError:
                pass
    return t


STALE = re.compile(r".*\.(log|times)$|summary\..*$")


def mark_latest(idir, shown):
    """A run whose output goes to the SSD (SHOWN: that folder as $SIDECAR_SSD/..., else None) leaves IDIR
    (build/suites[-named]) no log or summary that would read as its own: the earlier run's move to IDIR/stale/ (replacing
    older stale ones) and IDIR/LATEST names the SSD folder. A run on the internal disk removes LATEST."""
    latest = os.path.join(idir, "LATEST")
    if not shown:
        if os.path.lexists(latest):
            os.unlink(latest)
        return
    os.makedirs(idir, exist_ok=True)
    old = sorted(n for n in os.listdir(idir) if STALE.fullmatch(n) and os.path.isfile(os.path.join(idir, n)))
    if old:
        stale = os.path.join(idir, "stale")
        if os.path.isdir(stale) and not os.path.islink(stale):
            shutil.rmtree(stale)
        os.makedirs(stale)
        for n in old:
            os.rename(os.path.join(idir, n), os.path.join(stale, n))
    with open(latest, "w") as f:
        f.write(f"This run's logs and summaries: {shown}\n(the SSD folder is SIDECAR_SSD, or the first line of "
                f"~/.config/sidecar/ssd; stale/ holds the internal disk's earlier run)\n")


def where(path):
    """a path as the output shows it: from the tree's root when inside it (--out may lie elsewhere)"""
    rel = os.path.relpath(path, ROOT)
    return path if rel.startswith("..") else rel


def shown_path(path):
    """where(path) for a printed line: the SSD folder as $SIDECAR_SSD"""
    return ssdpath.show(where(path), os.path.normpath(ssdpath.configured() or "/-"))


def linkreset_check(py, env):
    """tools/test_linkreset.py: the link-reset guard's decisions and its copy of st.port_ticks (a guard that decides
    wrong would pass or fail every guarded suite), with the suites' environment (its dtboot.rs is RYTM_EMU's).
    -> (the output's tail when it failed, else None; the skip reasons)"""
    t = subprocess.run([py, os.path.join(ROOT, "tools", "test_linkreset.py"), "-v"], cwd=ROOT, env=env,
                       capture_output=True, text=True)
    out = t.stdout + t.stderr
    return out[-1500:] if t.returncode else None, re.findall(r"\.\.\. skipped '(.*)'$", out, re.M)


def run_job(job, py, tag, env0, keep, suffix="", sdir=None):
    """Run one job, its output to SDIR (build/suites)/JOB[.alone].log and JOB.times. -> rc, seconds."""
    name, suite, tests, env = job["name"], job["suite"], job["tests"], job["env"]
    sdir = sdir or os.path.join(ROOT, "build", "suites")
    jobdir = os.path.join(ROOT, "build", "emu_jobs", name) if sdir == os.path.join(ROOT, "build", "suites") else \
        os.path.join(sdir, "emu_jobs", name)
    setup(jobdir)
    e = dict(env0, RYTM_OUT_ROOT=jobdir, TMPDIR=os.path.join(jobdir, "tmp"), PYTHONUNBUFFERED="1", **env)
    if keep:
        e["KEEP_SNAPS"] = "1"   # (snapclean.py: the suite script's own deletion at its end)
    log_path = os.path.join(sdir, f"{name}{suffix}.log")
    t0 = time.monotonic()
    with open(log_path, "w") as log, open(os.path.join(sdir, f"{name}{suffix}.times"), "w") as tl:
        p = subprocess.Popen(cmd(py, suite, tag, tests), cwd=ROOT, env=e, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, errors="replace")
        for line in p.stdout:
            log.write(line)
            tl.write(f"{time.monotonic() - t0:8.1f}\t{line}")
        rc = p.wait()
    dt = time.monotonic() - t0
    if not keep and not (job.get("named") and rc != 0):   # a failing named run keeps its snapshots: they show why
        for d, _, fs in os.walk(jobdir):
            for f in fs:
                if f.endswith(".snap"):
                    os.remove(os.path.join(d, f))
    shutil.rmtree(os.path.join(jobdir, "tmp"), ignore_errors=True)
    return rc, dt, log_path


def pool(jobs, n, fn):
    """Run fn(job) for every job, at most n at once, in list order (longest first)."""
    sem, threads = threading.Semaphore(n), []

    def one(j):
        try:
            fn(j)
        finally:
            sem.release()

    for j in jobs:
        sem.acquire()
        t = threading.Thread(target=one, args=(j,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()


def port_stale(root=ROOT):
    """In a port's tree (tools/ostarget.py port: port.json beside tools/): the scripts whose source changed since the
    port, or whose ported copy is not the one the port wrote (a source copy put over it runs the sources' OS's
    addresses). [] outside a port's tree."""
    import hashlib
    pj = os.path.join(root, "port.json")
    if not os.path.exists(pj):
        return []
    with open(pj) as f:
        m = json.load(f)
    src = os.path.normpath(os.path.join(root, m["source"]))
    def sha(p):
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    bad = [f"{f}: changed in the tree since the port" for f, h in m["files"].items() if sha(os.path.join(src, f)) != h["src"]]
    bad += [f"{f}: not the ported copy" for f, h in m["files"].items() if sha(os.path.join(root, f)) != h["port"]]
    for d in ("tools/emu",):
        bad += [f"{d}/{n}: new in the tree since the port" for n in sorted(os.listdir(os.path.join(src, d)))
                if n.endswith((".py", ".json", ".sh")) and f"{d}/{n}" not in m["files"]]
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tag")
    ap.add_argument("suites", nargs="*")
    ap.add_argument("--changed", metavar="REV")
    ap.add_argument("--host-changed", metavar="REV",
                    help="the host checkout (RYTM_TEENSY) differs from REV: sim/protocol.py, sim/remote_ui.py -> rui, pm, sv, bk")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("-j", type=int, default=6)
    ap.add_argument("--retry-alone", default="rui")
    ap.add_argument("--no-shard", action="store_true")
    ap.add_argument("--fails", type=int, default=8)
    ap.add_argument("--keep-snaps", action="store_true")
    ap.add_argument("--tests", metavar="T,T", help="with one named suite: only these of its tests, as one job")
    ap.add_argument("--out", metavar="DIR", help="logs, summaries, est.json and the job dirs here, not build/suites")
    a = ap.parse_args()
    if sum(map(bool, (a.changed or a.host_changed, a.full, a.suites))) != 1:
        sys.exit("suites.py: give one of --changed REV and / or --host-changed REV, --full or SUITE names")
    bad = [s for s in a.suites if s not in SUITES]
    if bad:
        sys.exit(f"suites.py: no suite {bad}; known: {' '.join(SUITES)}")
    if a.j < 1:
        sys.exit("suites.py: -j needs a positive number")
    if a.tests:
        names = script_names(a.suites[0], "TESTS") if len(a.suites) == 1 else None
        unknown = [t for t in a.tests.split(",") if t not in (names or ())]
        if names is None or unknown:
            sys.exit(f"suites.py: --tests takes one named suite and its tests{f' (not in it: {unknown})' if names else ''}")
    bad = table_problems()
    if bad:
        sys.exit("suites.py: the shard tables do not match the suite scripts (a test in no shard would not run); fix SPLITS / "
                 "RLED_SHARDS:\n  " + "\n  ".join(bad))
    stale = port_stale()
    if stale:
        sys.exit("suites.py: this port's scripts are stale (run tools/ostarget.py port again in the tree):\n  " +
                 "\n  ".join(stale[:20]))

    notes = []
    if a.full:
        why = {s: ["--full"] for s in SUITES}
    elif a.suites:
        why = {s: ["named"] for s in a.suites}
    else:
        why, notes = {}, []
        if a.changed:
            files = changed_files(a.changed)
            why, notes = pick(files)
            print(f"changed since {a.changed}: {len(files)} file(s) -> {len(why)} suite(s)")

    dropped = []   # suites the run drops for a reason the log must show (a plan says so in its notes; a run in its output and summary.json)
    if "rk" in why and carries_0031(a.tag) is False:
        del why["rk"]
        dropped.append(f"rk: {a.tag} has no 0031-remote-keys (build/rui_{a.tag}.mods; RUI_DEV=1 builds have)")
        notes.append("rk skipped: " + dropped[-1][4:])

    env0 = dict(os.environ)
    for k, v in ENV_DEFAULTS.items():
        env0.setdefault(k, v)
    if a.host_changed:   # the host checkout's protocol modules are what rui and its importers talk to
        host = os.path.expanduser(env0["RYTM_TEENSY"])
        hfiles = subprocess.run(["git", "-C", host, "diff", "--name-only", a.host_changed], capture_output=True,
                                text=True, check=True).stdout.split()
        hit = [f for f in hfiles if f in HOST_FILES]
        for s in importers("rui") if hit else ():
            why.setdefault(s, []).append("host " + hit[0])
        print(f"host changed since {a.host_changed}: {len(hfiles)} file(s) -> {len(hit)} protocol file(s)")
    emu = env0["RYTM_EMU"] = emu_path(env0)   # (one path for the checks, the unit check and every job)
    py = os.path.join(ROOT, ".venv", "bin", "python")
    py = py if os.path.exists(py) else sys.executable
    jobs = []
    for s in why:
        for name, tests, env, est in [(s, a.tests.split(","), {}, DEFAULT_EST)] if a.tests else \
                shards(s, emu, not a.no_shard, notes):
            jobs.append(dict(name=name, suite=s, tests=tests, env=env, est=est, named=bool(a.tests)))
    seen = load_est(os.path.join(ROOT, "build", "suites"))   # the last runs' seconds: the plan tells the truth
    for j in jobs:
        j["est"] = seen.get(est_key(j), j["est"])
    jobs.sort(key=lambda j: -j["est"])   # longest first: the pool stays full to the end

    lack = missing(jobs, a.tag, ROOT, emu, env0)   # the bases and reference builds the jobs boot
    if a.plan:
        for why_skipped in linkreset_check(py, env0)[1]:
            notes.append(f"tools/test_linkreset.py skipped: {why_skipped}")
        for s in sorted(why):
            print(f"{s:5s} <- {', '.join(why[s][:4])}" + (f" (+{len(why[s]) - 4})" if len(why[s]) > 4 else ""))
        for j in jobs:
            env = " ".join(f"{k}={v}" for k, v in j["env"].items())
            print(f"  job {j['name']:8s} ~{j['est']:5d} s  {env + ' ' if env else ''}"
                  f"{' '.join(cmd('PY', j['suite'], a.tag, j['tests'])[1:])}")
        # longest-first list scheduling onto -j slots: the wall clock estimate
        slots = [0.0] * a.j
        for j in jobs:
            i = slots.index(min(slots))
            slots[i] += j["est"]
        print(f"estimate: {max(slots or [0]):.0f} s wall at -j {a.j} ({sum(j['est'] for j in jobs)} s of jobs)")
        for x in lack:
            print("MISSING " + x)
        for n in notes:
            print("note: " + n)
        return 0
    if not jobs:
        print("no suite covers these changes")
        for n in notes:
            print("note: " + n)
        return 0
    if lack:   # (a test that boots a missing build stops its shard with a traceback, the shard's later tests unrun)
        sys.exit("suites.py: missing, nothing started:\n" + "\n".join("  " + x for x in lack))
    failed, skipped = linkreset_check(py, env0)
    if failed:
        sys.exit("suites.py: tools/test_linkreset.py failed:\n" + failed)
    for why_skipped in skipped:
        print(f"note: tools/test_linkreset.py skipped: {why_skipped}")

    for x in dropped:
        print("skipped: " + x)
    sdir = est_dir = out_dir(a.out, a.tests)
    if not a.out:
        ssd, line, shown = ssd_out(a.tag, a.tests)
        if line:
            print(line)
        sdir = ssd or sdir
        mark_latest(est_dir, shown)
    os.makedirs(sdir, exist_ok=True)
    res, lock, t_start = {}, threading.Lock(), time.monotonic()

    def go(j, suffix=""):
        rc, dt, log = run_job(j, py, a.tag, env0, a.keep_snaps, suffix, sdir)
        with lock:
            res[(j["name"], suffix)] = dict(rc=rc, secs=round(dt), log=log)

    pool(jobs, a.j, go)
    retry = set() if a.retry_alone == "none" else set(a.retry_alone.split())
    again = [j for j in jobs if j["suite"] in retry and res[(j["name"], "")]["rc"] != 0]
    if again:
        pool(again, 1, lambda j: go(j, ".alone"))

    # one line a suite: its shards' final verdicts (the alone rerun's where there is one) together
    known = known_failures()
    summary, bad_any, lines, v_skips = {}, False, [], {}
    for s in sorted(why):
        mine = sorted((j for j in jobs if j["suite"] == s), key=lambda j: j["name"])
        fin = [res.get((j["name"], ".alone")) or res[(j["name"], "")] for j in mine]
        v = judge(s, mine, fin, strict=a.full, known=known)
        v_skips[s] = v["skip_lines"]
        rc, p, f, hn = v["rc"], v["passed"], v["failed"], v["harness"]
        secs = max(r["secs"] for r in fin)
        log = fin[0]["log"]
        if len(mine) > 1:   # SUITE.log: the shards' logs in order, for whoever reads build/suites/SUITE.log
            log = os.path.join(sdir, f"{s}.log")
            with open(log, "w") as out:
                for j, r in zip(mine, fin):
                    out.write(f"#### {j['name']} {' '.join(f'{k}={v}' for k, v in j['env'].items())} rc={r['rc']}\n")
                    out.write(open(r["log"], errors="replace").read())
        alone = any((j["name"], ".alone") in res for j in mine)
        note = " (rerun alone)" if alone else ""
        bad_any |= rc != 0
        summary[s] = dict(rc=rc, verdict=v["verdict"], passed=p, failed=f, skips=v["skips"], skip_lines=v["skip_lines"],
                          allowed=v["allowed"], known=v["known"], stale=v["stale"], harness=hn, no_summary=v["no_summary"], crashed=v["crashed"],
                          reasons=v["reasons"],
                          secs=secs, log=where(log),
                          shards={j["name"]: res.get((j["name"], ".alone")) or res[(j["name"], "")] for j in mine},
                          parallel_rc={j["name"]: res[(j["name"], "")]["rc"] for j in mine})
        lines.append(f"{s:5s} {v['verdict']:4s} rc={rc:<3d} {p:4d} pass {f:3d} fail {v['skips']:2d} skip {harness_col(v)} harness {secs:5d} s"
                     f"{f' ({len(mine)} shards)' if len(mine) > 1 else ''}{note}  {shown_path(log)}")
    for s, line in zip(sorted(why), lines):
        print(line)
        for x in summary[s]["reasons"]:
            print("      " + x)
        for x in summary[s]["known"] if summary[s]["verdict"] == "KNOWN" else ():   # (a FAIL suite shows them with its FAIL lines)
            print("      " + x)
        for x in summary[s]["stale"]:
            print("      " + x)
        for x in v_skips[s][:a.fails]:   # (a passing suite's too: what did not run)
            print("      " + x[:300])
        if len(v_skips[s]) > a.fails:
            print(f"      ... {len(v_skips[s]) - a.fails} more SKIP lines in the log")
        if summary[s]["rc"] != 0:
            shown = 0
            for r in summary[s]["shards"].values():
                for x in open(r["log"], errors="replace"):
                    if x.lstrip().startswith(("FAIL", "Traceback")) or "FAILED" in x:
                        if shown < a.fails:
                            e = next((e for e in known if e["suite"] == s and e["check"] in x and CHECK_FAIL.match(x)), None)
                            print("      " + x.strip()[:300] + (f"   [KNOWN since {e['since']}: {e['reason']}]" if e else ""))
                        shown += 1
            if shown > a.fails:
                print(f"      ... {shown - a.fails} more in the log")
            if shown == 0:
                print("      (no FAIL line: the log's tail)")
                for x in open(list(summary[s]["shards"].values())[0]["log"], errors="replace").readlines()[-5:]:
                    print("      " + x.rstrip()[:300])
    wall = round(time.monotonic() - t_start)
    seen = load_est(est_dir)   # passing jobs' seconds (the parallel run's: the alone rerun is not typical)
    seen.update({est_key(j): res[(j["name"], "")]["secs"] for j in jobs if res[(j["name"], "")]["rc"] == 0})
    os.makedirs(est_dir, exist_ok=True)
    tmp = os.path.join(est_dir, f"est.json.{os.getpid()}")   # whole file or none: a reader never sees half of it
    with open(tmp, "w") as f:
        json.dump(seen, f, indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(est_dir, "est.json"))
    with open(os.path.join(sdir, "summary.txt"), "w") as out:
        for s in sorted(summary):
            pr = next((rc for rc in summary[s]["parallel_rc"].values() if rc != 0), 0)
            if any(sfx == ".alone" and n in summary[s]["parallel_rc"] for n, sfx in res):
                out.write(f"{s} rc={pr} (parallel)\n{s} rc={summary[s]['rc']} (alone)\n")
            else:
                out.write(f"{s} rc={summary[s]['rc']}\n")
        out.write("done\n")
    if a.full:   # the skips a flash candidate's run let through, and why
        used = {(s, t) for s in summary for t, _ in summary[s]["allowed"]}
        print("skips allowed in a --full run (SKIP_ALLOW in suites.py):")
        for (s, t), w in SKIP_ALLOW.items():
            print(f"  {s} {t}{' (skipped in this run)' if (s, t) in used else ''}: {w}")
    json.dump(dict(tag=a.tag, j=a.j, wall=wall, why=why, skipped=dropped, suites=summary,
                   skip_allow=[dict(suite=s, test=t, why=w) for (s, t), w in SKIP_ALLOW.items()] if a.full else []),
              open(os.path.join(sdir, "summary.json"), "w"), indent=1)
    for x in dropped:   # (again at the end: the start scrolls off in a long run)
        print("skipped: " + x)
    print(f"wall clock {wall} s, -j {a.j}; {shown_path(os.path.join(sdir, 'summary.json'))}")
    return 1 if bad_any else 0


if __name__ == "__main__":
    sys.exit(main())
