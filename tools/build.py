#!/usr/bin/env python3
"""Build patched Analog Rytm MKII firmware from stock + the enabled mods.

Every build starts from the pinned stock image and asserts its way forward:
stock checksum, extracted MAIN OS checksum and size, registry layout, the cave
target actually being free, and each detour host still holding its expected
stock bytes. Any mismatch aborts rather than producing a plausible-looking image.

Only MAIN OS (section 3) is ever rewritten. The bootstrap (section 2) is the
recovery path that survives a bad MAIN OS - see docs/HAZARDS.md - and this tool
checks that it comes back out of the rebuilt file unchanged.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cacr_sites
import icl_table
import lf2_clone
import layout
import ostarget
import symbols as symmod

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
# The OS this tree is for (re/symbols.toml [meta] target; a port's tree is another OS's, tools/ostarget.py) and its
# facts: the stock file, elekloader's core for it (re/os/<os>.toml).
OS = ostarget.info()
STOCK_SYX = OS["stock_path"]
EFT_DIR = ROOT / "vendor" / "elektron-firmware-tool"
EFT = EFT_DIR / "elektron-firmware-tool"

MAINOS_SECTION = 3
BOOTSTRAP_SECTION = 2


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(cmd, **kw):
    proc = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if proc.returncode != 0:
        raise SystemExit(f"command failed: {' '.join(map(str, cmd))}\n{proc.stdout}{proc.stderr}")
    return proc.stdout


def check_stock():
    """The target's stock file (only it: a tree for 1.73 needs no 1.74 file, and the other way round), by
    stock/SHA256SUMS and by re/os/<os>.toml."""
    sums = (ROOT / "stock" / "SHA256SUMS").read_text().split()
    want = dict(zip(sums[1::2], sums[0::2]))
    name = STOCK_SYX.name
    if not STOCK_SYX.exists():
        raise SystemExit(f"stock/{name} missing: Elektron's OS {OS['os']} file, as downloaded")
    got = sha256(STOCK_SYX.read_bytes())
    for expect in (want.get(name), OS["syx_sha256"]):
        if got != expect:
            raise SystemExit(f"stock/{name} checksum mismatch\n  want {expect}\n  got  {got}")


def ensure_tool():
    if not EFT.exists():
        run(["make"], cwd=EFT_DIR)
    if not EFT.exists():
        raise SystemExit(f"{EFT} missing; run `git submodule update --init` then `make` there")


def extract_sections(meta) -> bytes:
    """Unpack stock once into build/extract; return the stock MAIN OS."""
    cache = BUILD / "stock_mainos.bin"
    boot = BUILD / "stock_bootstrap.bin"
    if not (cache.exists() and boot.exists()):
        tmp = BUILD / "extract"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        run([EFT, "-i", STOCK_SYX, "-o", tmp])
        src = tmp / f"section_{MAINOS_SECTION}_MAIN_OS.bin"
        if not src.exists():
            raise SystemExit(f"extraction produced no {src.name}; got {list(tmp.iterdir())}")
        shutil.copy(src, cache)
        shutil.copy(tmp / f"section_{BOOTSTRAP_SECTION}_bootstrap.bin", boot)
    data = cache.read_bytes()
    if len(data) != meta["mainos_size"]:
        raise SystemExit(f"MAIN OS is {len(data)} B, expected {meta['mainos_size']}")
    if sha256(data) != meta["mainos_sha256"]:
        raise SystemExit(f"MAIN OS checksum mismatch: {sha256(data)}")
    if sha256(boot.read_bytes()) != meta["bootstrap_sha256"]:
        raise SystemExit(f"bootstrap checksum mismatch: {sha256(boot.read_bytes())}")
    return data


def load_mods(only):
    mods = {}
    for d in sorted((ROOT / "mods").iterdir()):
        f = d / "mod.toml"
        if not f.is_file():
            continue
        with open(f, "rb") as fh:
            m = tomllib.load(fh)
        mod = m["mod"]
        mod["_dir"] = d
        mod["_sources"] = m.get("sources", {})
        mod["_params"] = dict(m.get("params", {}))
        mod["_elek"] = m.get("elek", {})
        mod["_provides"] = bool(mod.get("provides_shared"))
        mod["_needs_shared"] = bool(m.get("requires", {}).get("shared"))
        # mods it needs that no address shows (a mailbox it waits on, data another keeps):
        # the elemods' `requires` (elek_build), next to the references found in the bytes
        mod["_needs_mods"] = list(m.get("requires", {}).get("mods", []))
        if only is not None:
            mod["enabled"] = mod["id"] in only
        mods[mod["id"]] = mod
    if only:
        missing = set(only) - set(mods)
        if missing:
            raise SystemExit(f"unknown mod(s): {', '.join(sorted(missing))}")
    return mods


def emit_shared_inc(syms, owner):
    """Write build/shared.inc: the provider's `shared_*` symbols, for other stubs.

    Only the shared_ prefix is exported, so a provider can keep private labels. The
    file is regenerated every build, and a stub that includes it without the provider
    enabled fails to assemble rather than linking against a stale address.
    """
    lines = [f"| Generated by tools/build.py from {owner} - do not edit.", ""]
    for name, addr in sorted(syms.items(), key=lambda kv: kv[1]):
        if name.startswith("shared_"):
            lines.append(f"        .equ    {name}, 0x{addr:08x}")
    (BUILD / "shared.inc").write_text("\n".join(lines) + "\n")


def assemble(mod, claims, params=None):
    """Assemble and link the stub across its cave claims.

    `claims` is the mod's list of registry cave entries, each naming the section it
    holds (`.text` unless it says otherwise). The pools are separate regions of the
    image and can never merge, so a mod larger than the biggest free run has to be
    split; giving each claim a section is how the linker is told where each part
    landed, and keeps the split visible in the registry rather than implied by size.

    Returns ({section: bytes}, symbols). Detour targets are resolved from `symbols`
    rather than assumed to be the start of the block: a mod may expose several entry
    points, and a detour left pointing at a stale offset is a known way to brick the
    unit.
    """
    stub = mod["_dir"] / mod["_sources"]["stub"]
    objdir = BUILD / "obj"
    objdir.mkdir(parents=True, exist_ok=True)
    obj = objdir / f"{mod['id']}.o"
    elf = objdir / f"{mod['id']}.elf"
    defs = []
    for k, v in sorted((params or {}).items()):
        defs += ["--defsym", f"P_{k.upper()}={int(v)}"]
    # 5475 is ColdFire V4e: ISA_B plus EMAC. The stock image uses both - mvz/mvs and
    # sats.l throughout, and mac/msac/movclr in the audio path - so this is the target
    # the firmware was built for. The earlier 5407 (ISA_A, the older MAC unit) happened
    # to assemble every mod written so far, because none reached past ISA_A; it rejects
    # EMAC outright. Switching produced a byte-identical image for 0000/0002/0003/0004.
    run(["m68k-elf-as", "-mcpu=5475", "-I", BUILD, "-I", ROOT, *defs, "-o", obj, stub])
    placed = []
    for c in claims:
        placed += [f"--section-start={c.get('section', '.text')}=0x{c['addr']:08x}"]
    run(["m68k-elf-ld", "-e", "0", *placed, "-o", elf, obj])
    # Only claimed sections are copied into the image. A section the stub declares
    # but no claim places still links, at an address the linker picks, and its code
    # would then point at memory nobody reserved - found 2026-09-27, when 0010's
    # .kab linked to 0x40139c74 and the build passed.
    claimed = {c.get("section", ".text") for c in claims}
    hdr = run(["m68k-elf-objdump", "-h", elf]).splitlines()
    for i, line in enumerate(hdr):
        f = line.split()
        if len(f) >= 3 and f[0].isdigit() and int(f[2], 16) and f[1] not in claimed \
                and i + 1 < len(hdr) and "ALLOC" in hdr[i + 1]:
            raise SystemExit(f"{mod['id']}: section {f[1]} ({int(f[2], 16)} B) has no cave "
                             f"claim - add one with section = \"{f[1]}\" in "
                             f"registry/allocations.toml")
    sections = {}
    for c in claims:
        name = c.get("section", ".text")
        binf = objdir / f"{mod['id']}{name.replace('.', '_')}.bin"
        run(["m68k-elf-objcopy", "-O", "binary", "--only-section", name, elf, binf])
        sections[name] = binf.read_bytes()
    syms = {}
    for line in run(["m68k-elf-nm", elf]).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1].upper() in ("T", "D", "B", "A", "R"):
            syms[parts[2]] = int(parts[0], 16)
    return sections, syms


def check_excludes(enabled, excludes):
    """Refuse an image with two mods that declare each other in `excludes`.

    layout.validate skips overlaps between such pairs (they deliberately claim the same
    bytes), so without this a combination would only be caught incidentally, by a cave
    or expect collision, if at all. `excludes` is layout.load_excludes' map; it is read
    from both sides so a one-sided map still refuses.
    """
    for a in sorted(enabled):
        for b in sorted(enabled):
            if a < b and (b in excludes.get(a, ()) or a in excludes.get(b, ())):
                raise SystemExit(f"mods {a} and {b} are mutually exclusive")


def check_param_excludes(mods, enabled):
    """Refuse an image in which an enabled mod's `excludes_params` ("MOD:PARAM" in its [mod]
    table) names an enabled mod whose param is on (non-zero).

    For a combination `excludes` cannot express because it depends on a param: 0021's user
    slots take over the parameter records of 0014's FUNC. GEN. (403..405, funcgen) and of LT
    TEST and CB TEST (438, 457..460, test), so a build listing those machines would give them
    the user slots' records. Run after the --param overrides, so an ablation is checked as built.
    """
    for mid in sorted(enabled):
        for spec in mods[mid].get("excludes_params", []):
            who, _, key = spec.partition(":")
            if who in enabled and mods[who]["_params"].get(key):
                raise SystemExit(f"{mid} cannot be built with {who} {key}={mods[who]['_params'][key]} "
                                 f"(its excludes_params: {spec})")


def check_linked_params(mods, enabled):
    """Refuse an image whose enabled mods disagree on a param they all list in `linked_params`.

    One feature can span several mods: 0021's user slots need 0022's router to pass their SysEx
    (1A..1D) and 0023's 12 B mailbox (td_pool_tab, which 0021 calls - with the 8 B mailbox that
    word is 0023's code). Each mod gates its part on its own `slots`; this keeps them in step.
    A linked param set (nonzero) also needs every mod that lists it in the image: 0021 slots=1
    without 0023 would call into whatever sits at td_pool_tab's address, without 0022 its SysEx
    would never arrive.
    """
    seen: dict[str, tuple[str, int]] = {}
    for mid in sorted(enabled):
        for key in mods[mid].get("linked_params", []):
            val = mods[mid]["_params"][key]
            if key in seen and seen[key][1] != val:
                raise SystemExit(f"linked param {key}: {seen[key][0]} has {key}={seen[key][1]} but "
                                 f"{mid} has {key}={val} (pass --param {key}=N to set it on all)")
            seen.setdefault(key, (mid, val))
    for key, (mid, val) in seen.items():
        missing = sorted(m for m in mods if key in mods[m].get("linked_params", []) and m not in enabled)
        if val and missing:
            raise SystemExit(f"linked param {key}={val} ({mid}) needs {', '.join(missing)} in the image too")


# ---------------------------------------------------------------------------
# elekloader (mods/0027-elekloader/design.md). vendor/elekloader is GPL-2.0-or-later
# and is only executed here, like elektron-firmware-tool: nothing of it is copied into
# this repository. The pinned commit is the Makefile's ELEK_REV; build.py refuses another.
# The core is built from its source as it was at ELEK_CORE_REV (the same repository, re/os/<os>.toml core_rev):
# core-ar2 0.23 at the pinned commit, which is also the builder's, with our own patches on it (core_patches, below).
# Its bytes depend on the compiler too, so the build
# compares the core it made with core_sha256 and refuses another (check_core_sha;
# mods/0027-elekloader/design.md "The core is built here from the pinned source").
# ELEK_DIR in the environment: a checkout of ELEK_REV elsewhere, for a worktree whose shared vendor/elekloader is
# at another commit (never check a shared one out: other worktrees are pinned to its HEAD)
ELEK_DIR = Path(os.environ.get("ELEK_DIR") or ROOT / "vendor" / "elekloader").resolve()
ELEK_REV = "a3b106ff71632d03489a42c839b0e8076c93c663"
ELEK_CORE_REV = OS["core_rev"]
ELEK_CORE_VERSION = OS["core_version"]
# Our patches on the core's source (re/os/<os>.toml core_patches: files in this repository, applied in order to the
# source at ELEK_CORE_REV before it is built; each one a fix we also report upstream, dropped when upstream has it).
# core_sha256 is the sha of the PATCHED core. The release's core source archive is the patched tree (with the patch
# files in it), so it rebuilds the published core (mods/0027-elekloader/design.md "Our patches on the core").
ELEK_CORE_PATCHES = [ROOT / q for q in OS.get("core_patches", [])]
ELEK_MOD = "0027-elekloader"
ELEK_CROSS = "m68k-elf-"
ELEK_ID = "rytm-"          # elemod id = this + the mod's id, e.g. rytm-0021-ext

# --elek-bundle: one elemod for the whole set, the file we publish for the elekloader web page
# (docs/ELEKLOADER.md). Its version is the release's, from VERSION (the one version source).
BUNDLE_ID = "rytm-sidecar"
BUNDLE_META = {
    "title": "Sidecar for the Analog Rytm MKII",
    "category": "Sidecar", "author": "trigcondition", "license": "GPL-2.0-or-later",
}
HOMEPAGE = "https://github.com/trigcondition/sidecar-mods"
# A bundle with a dev-only mod in it must never look like or pass as the release: its version and so its
# file name end in -rkdev, its title and description say DEV BUILD (tools/release_check.py and combine_release.py
# refuse the marker, the mod's source and its name).
DEV_ONLY_MODS = ("0031-remote-keys",)
DEV_MARK = "rkdev"


def bundle_identity(members, version):
    """-> (version, title, description prefix) of the --elek-bundle for these members."""
    if not any(m in DEV_ONLY_MODS for m in members):
        return version, BUNDLE_META["title"], ""
    return (f"{version}-{DEV_MARK}", "DEV BUILD, NOT A RELEASE: " + BUNDLE_META["title"],
            f"DEV BUILD, NOT A RELEASE ({', '.join(m for m in members if m in DEV_ONLY_MODS)}: a test feature that opens "
            f"the Rytm's memory and keys to USB). ")



# the core-ar2 port: the Sidecar's own sound and kit bytes are core-ar2 storage fields (0021's sc_arp / sc_tag, 0029's
# sc_fx38..41: their mod.toml [elek] storage, pinned with "offset" to the bits 0.5.x used), adopted from a 0.5.x project
# by their ev_store_adopt handlers. ev_store_adopt is core-ar2 0.20's, so a build with storage asks for that core at least;
# the elekloader linker refuses the fields with an older core. The lockfile that keeps their layout (the layout ID 0.5.x
# projects do not carry) is committed here; a build reads a work copy and says when its layout moved.
STORE_CORE = "0.23"
LOCKFILE = ROOT / "registry" / "analog-rytm-mk2.lock.json"


def lock_moved(lock):
    """The storage lockfile a link wrote (a dict, or None: no storage) against the committed LOCKFILE: None when they
    are the same (or neither exists), else what differs. A moved layout (another ID, a field elsewhere) loads the
    projects of the build before it with an ID it cannot read: their arp codes, tags and FX words 38..41 read 0."""
    committed = json.loads(LOCKFILE.read_text()) if LOCKFILE.exists() else None
    if lock == committed:
        return None
    if committed is None:
        return f"{LOCKFILE.name} is not committed (the link made layout {lock.get('id')})"
    if lock is None:
        return f"the link has no storage lockfile, {LOCKFILE.name} has layout {committed.get('id')}"
    return (f"the link's layout {lock.get('id')} (generation {lock.get('generation')}) is not the committed "
            f"{committed.get('id')} (generation {committed.get('generation')})")


def lock_marks(lock):
    """Why the layout `lock` (a lockfile's dict) cannot be built, or None: no kit field may cover bit 15 or bit 0 of an FX
    word 38..41 (the kit scope's bits 0..63, MSB first). 0029 uses those two bits of the FX track's trig array, which
    stock fills from the kit's words, as the marks of a base edit: a 1 stored there would read as a mark and hide that
    half's lock. The next free kit bit after sc_fx41l is bit 63, such a bit: a new kit field must be placed past it."""
    for f in (lock or {}).get("fields", []):
        if f.get("scope") != "kit":
            continue
        bad = [b for b in range(f["offset"], f["offset"] + f["bits"]) if b < 64 and b % 16 in (0, 15)]
        if bad:
            return (f"kit field {f.get('sym')} (offset {f['offset']}, {f['bits']} bits) covers bit {bad[0]}, a mark bit "
                    f"of FX word {38 + bad[0] // 16} (0029's base-edit marks): give it an offset past 63")
    return None


def check_lockfile(tag, path):
    """After the link: a kit field on a mark bit of FX words 38..41 refuses any tag; a moved storage layout refuses a
    release tag (rel*), else warns."""
    lock = json.loads(Path(path).read_text()) if Path(path).exists() else None
    why = lock_marks(lock)
    if why:
        raise SystemExit(f"REFUSED: {tag}: {why}")
    why = lock_moved(lock)
    if why is None:
        return
    if tag.lower().startswith("rel"):
        raise SystemExit(f"REFUSED: {tag}: {why}: a release keeps the committed layout ({LOCKFILE.relative_to(ROOT)})")
    print(f"WARNING: {why}: if this set is the release's, commit {path} as {LOCKFILE.relative_to(ROOT)}")


def check_elek_area(mods, enabled):
    """A mod's [elek] entries (core's events, tables, storage) exist only in the area: outside it they would be dropped
    silently, and since the core-ar2 port the mod has no site of its own for them (0022's host SysEx is core's ev_sysex_in)."""
    for mid in sorted(enabled):
        el = mods[mid].get("_elek", {})
        has = [k for k in ("subscribe", "contribute", "storage") if el.get(k)]
        if has and mods[mid].get("area") != "elek":
            raise SystemExit(f"{mid} has [elek] {', '.join(has)}, which only the area links: add --area-elek {mid} "
                             f"(and 0027-elekloader)")


def test_core(tag=None):
    """(path, version) of the TEST-ONLY core named by ELEK_CORE_ELEMOD, or None (the pinned core, built from source).
    the test-only core, option A (mods/0027-elekloader/design.md section 12): until the bundle's sites are ported onto core-ar2's
    routes it links only against a core made elsewhere from upstream's source without the sites the bundle overlaps
    (the store kept). Such a build is for the emulator only: the release targets and release_check.py refuse it."""
    name = os.environ.get("ELEK_CORE_ELEMOD", "").strip()
    if not name:
        return None
    if tag is not None and tag.lower().startswith("rel"):
        raise SystemExit(f"ELEK_CORE_ELEMOD: {tag} is a release tag (its files are the release's); "
                         f"a test-only core build takes another tag")
    p = Path(name).resolve()
    if not p.is_file():
        raise SystemExit(f"ELEK_CORE_ELEMOD: {p} is no file")
    doc = json.loads(p.read_text())
    if doc.get("id") != "core" or not doc.get("version"):
        raise SystemExit(f"ELEK_CORE_ELEMOD: {p} is {doc.get('id')} {doc.get('version')}, not a core")
    return p, doc["version"]


def core_toolchain():
    """The compiler that builds the core's C (elekloader's sdk/build.py calls it; the core's sha depends on it)."""
    try:
        return run([ELEK_CROSS + "gcc", "--version"]).splitlines()[0]
    except (OSError, subprocess.CalledProcessError):
        return "no " + ELEK_CROSS + "gcc"


def core_newer(cver, than):
    """Is core version `cver` (e.g. "0.23") at least `than` (a tuple)? 0.2 and newer patch the OS at sites of their
    own; 0.21 and newer link into the large area that also holds the bundle's reserved DDR region."""
    nums = tuple(int(m.group()) for m in (re.match(r"\d+", x) for x in str(cver).split(".")) if m)
    return nums >= than


def apply_core_patches(src):
    """Apply ELEK_CORE_PATCHES (unified diffs, -p1 from the elekloader root) to the core source in src, in order.
    Exact or refused: no fuzz, no offset tolerance beyond patch's own, no reversed hunks, and a patch that is already
    in the source (upstream took it: drop it from core_patches) is refused too."""
    for q in ELEK_CORE_PATCHES:
        if not q.is_file():
            raise SystemExit(f"core patch {q} (re/os/{OS['os']}.toml core_patches) is missing")
        # -N: never reverse; -F0: no fuzz; -r -: no .rej files; --dry-run first, so a refused patch changes nothing
        for dry in (["--dry-run"], []):
            proc = subprocess.run(["patch", "-p1", "-N", "-F0", "-s", "-r", "-", *dry, "-d", str(src), "-i", str(q)],
                                  capture_output=True, text=True)
            if proc.returncode != 0:
                raise SystemExit(f"core patch {q.name} does not apply to {ELEK_CORE_REV[:7]} exactly "
                                 f"(already upstream? then drop it from core_patches):\n{proc.stdout}{proc.stderr}")
        pd = src / "SIDECAR-PATCHES"
        pd.mkdir(exist_ok=True)
        shutil.copy(q, pd / q.name)
        print(f"  core patch {q.name} applied ({sha256(q.read_bytes())[:16]}...)")


# Flags the core's C gets on top of the pinned builder's own, each only when the compiler takes it (asked as the
# builder's sdk/build.py asks for its -fno-fold-mem-offsets): GCC 15 added the late-combine pass, on at -O2; on m68k it
# can fold an address into a post-increment move (GCC PR 123853; elekloader turned it off in 0.12.1, after our pin).
# The flags go into the "cflags" of the core's mod.json in the scratch source the core is built from, so the core
# source archive carries them and rebuilds the same core with the unchanged pinned builder (release_check).
CORE_PROBED_CFLAGS = ("-fno-late-combine-instructions",)


def probed_core_cflags(gcc=None):
    """The CORE_PROBED_CFLAGS the compiler accepts (a compiler without the pass rejects the option)."""
    gcc = gcc or ELEK_CROSS + "gcc"
    took = []
    for f in CORE_PROBED_CFLAGS:
        try:
            r = subprocess.run([gcc, f, "-Werror", "-S", "-x", "c", "-o", os.devnull, "-"], input="int x;\n",
                               capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            continue                        # no compiler: the core's build reports it
        if r.returncode == 0:
            took.append(f)
    return took


def add_core_cflags(mod_json, flags):
    """Write `flags` as the "cflags" of the core's mod.json (a text edit: the file keeps its layout). The core names no
    cflags of its own; if upstream gives it some, this refuses rather than replace them."""
    if not flags:
        return
    text = mod_json.read_text()
    if "cflags" in json.loads(text):
        raise SystemExit(f"{mod_json} has cflags of its own now: merge CORE_PROBED_CFLAGS with them (tools/build.py)")
    key = '\n "license":'
    if text.count(key) != 1:
        raise SystemExit(f"{mod_json}: no single top-level \"license\" line to put \"cflags\" before")
    mod_json.write_text(text.replace(key, '\n "cflags": ' + json.dumps(list(flags)) + "," + key))
    if json.loads(mod_json.read_text()).get("cflags") != list(flags):
        raise SystemExit(f"{mod_json}: the cflags did not go in")
    print(f"  core cflags (the compiler takes them): {' '.join(flags)}")


def note_core_cflags(src, core, flags):
    """Say in the core's source (SIDECAR-PATCHES/CFLAGS.txt, beside the patch files, so in the source archive) that the
    cflags in the core's mod.json are this build's and no patch file's: upstream's source with the patches alone
    builds another core, and a compiler without the option stops on it."""
    if not flags:
        return
    pd = src / "SIDECAR-PATCHES"
    pd.mkdir(exist_ok=True)
    (pd / "CFLAGS.txt").write_text(
        f"mods/{core}/mod.json: \"cflags\": {json.dumps(list(flags))} was added by the Sidecar build (tools/build.py "
        f"add_core_cflags), after the patch files in this folder and by none of them. The build adds each flag only "
        f"when its compiler takes it (-fno-late-combine-instructions: GCC 15 or newer); the core was built with them, "
        f"and upstream's source with the patches but without them gives another core.\n")


# What each core-trim patch takes out of core-ar2, and so what a mod of
# the build must not rely on while that patch is in core_patches: the build refuses it (check_core_trim) instead of
# linking a mod whose feature would silently do nothing. Drop the patch to lift its guard.
CORE_TRIM_GUARDS = {
    # core_lfo_apply's site is not installed and lock.c marks no code an LFO destination: an "lfo" field would never move
    "core-ar2-0.23-no-lfo-apply.patch": dict(lfo=True, syms=()),
    # the silent-voice site is not installed: core_voice_skip_want has no effect, core_voice_skips stays 0
    "core-ar2-0.23-no-voice-site.patch": dict(lfo=False, syms=("core_voice_skip_want", "core_voice_skips")),
    # the load meter is off the render bus: core_audio_load stays 0 ("not busy"), so a mod reading it never sheds work
    "core-ar2-0.23-no-load-meter.patch": dict(lfo=False, syms=("core_audio_load",)),
    # (three files since the split of no-idle-sites.patch, one per owner of what comes back) the reverb's site
    # is not installed (stock's call: core_reverb_clear_want has no effect), nor the delay's (stock's call, no delay
    # skip: core_delay_clear_want has no effect, core_fx_skips stays 0)
    "core-ar2-0.23-no-fx-sites.patch": dict(lfo=False, syms=("core_reverb_clear_want", "core_delay_clear_want",
                                                             "core_fx_skips")),
    # nor the sample intake's (ev_sample_intake's handlers are never called)
    "core-ar2-0.23-no-intake-site.patch": dict(lfo=False, syms=(), events=("ev_sample_intake",)),
    # nor the render's exit site (ev_render_out's neither)
    "core-ar2-0.23-no-render-out.patch": dict(lfo=False, syms=(), events=("ev_render_out",)),
}


def core_trim_refusals(patches, storage_of, undefined_of, subscribe_of=None):
    """Why the build cannot link these mods with the core-trim patches in `patches` (file names), or []: an `"lfo": true`
    storage field while no-lfo-apply is in; a reference to a symbol a trim patch empties (an undefined symbol of the
    mod's object: a write to core_voice_skip_want or core_voice_skips, a read of core_audio_load) while that patch is
    in; a subscriber to an event whose site a trim patch leaves out (its handler would never run). storage_of: {mod:
    its [elek] storage list}; undefined_of: {mod: the undefined symbols of its object}; subscribe_of: {mod: its [elek]
    subscribe list}."""
    out = []
    subscribe_of = subscribe_of or {}
    for name in patches:
        g = CORE_TRIM_GUARDS.get(name)
        if not g:
            continue
        for mid in sorted(set(storage_of) | set(undefined_of) | set(subscribe_of)):
            for x in subscribe_of.get(mid, []):
                if isinstance(x, dict) and x.get("event") in g.get("events", ()):
                    out.append(f"{mid} subscribes {x.get('fn')} to {x.get('event')}, whose site {name} leaves out (the "
                               f"handler would never run): drop the patch from core_patches first")
            if g["lfo"]:
                for f in storage_of.get(mid, []):
                    if isinstance(f, dict) and f.get("lfo") is True:
                        out.append(f"{mid}'s storage field {f.get('sym')} is an LFO destination (\"lfo\": true), "
                                   f"which {name} takes out of the core: drop the patch from core_patches first")
            for sym in g["syms"]:
                if sym in undefined_of.get(mid, ()):
                    out.append(f"{mid} uses {sym}, which {name} leaves without effect: drop the patch from "
                               f"core_patches first")
    return out


def undefined_symbols(mid):
    """The symbols an area mod's assembly (build/obj/<id>.elf, elek_source) uses and does not define."""
    out = run(["m68k-elf-nm", "-u", BUILD / "obj" / f"{mid}.elf"])
    return {l.split()[-1] for l in out.splitlines() if l.split()}


def check_core_trim(mods, elek_mods):
    """Refuse the build (SystemExit) when a mod relies on what a core-trim patch in core_patches takes out."""
    why = core_trim_refusals([q.name for q in ELEK_CORE_PATCHES],
                             {m: mods[m].get("_elek", {}).get("storage", []) for m in elek_mods},
                             {m: undefined_symbols(m) for m in elek_mods},
                             {m: mods[m].get("_elek", {}).get("subscribe", []) for m in elek_mods})
    if why:
        raise SystemExit("REFUSED (core trim): " + "; ".join(why))


def core_source_archive(src, out):
    """The core's corresponding source as built (ELEK_CORE_REV plus our patches, the patch files in SIDECAR-PATCHES/),
    as a reproducible tar.gz: sorted names, fixed times and owners. The release publishes it beside the core."""
    import gzip
    import io
    import tarfile
    prefix = out.name[:-len("-src.tar.gz")]
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for f in sorted(p for p in src.rglob("*")):
            rel = f.relative_to(src).as_posix()
            ti = tarfile.TarInfo(f"{prefix}/{rel}" + ("/" if f.is_dir() else ""))
            ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, "", ""
            if f.is_dir():
                ti.type, ti.mode = tarfile.DIRTYPE, 0o755
                tar.addfile(ti)
            else:
                data = f.read_bytes()
                ti.size, ti.mode = len(data), 0o644
                tar.addfile(ti, io.BytesIO(data))
    with open(out, "wb") as fo, gzip.GzipFile(filename="", mode="wb", fileobj=fo, mtime=0) as gz:
        gz.write(buf.getvalue())


def check_core_sha(core, cver, got, want=None):
    """The pinned core is one file: the same source, builder and toolchain give the same bytes (re/os/<os>.toml
    core_sha256). Another sha is another compiler or assembler: refuse it, never link it silently."""
    want = OS.get("core_sha256") if want is None else want
    if not want:
        raise SystemExit(f"re/os/{OS['os']}.toml names no core_sha256: a core built from source is checked against it, "
                         f"never linked unchecked (this build made {got})")
    if got != want:
        raise SystemExit(f"{core} {cver} built from {ELEK_CORE_REV[:7]} is {got}, not the pinned {want} "
                         f"(re/os/{OS['os']}.toml core_sha256): the toolchain differs from the pinned one "
                         f"(here: {core_toolchain()}); see mods/0027-elekloader/design.md")


def elek_pinning(meta):
    """Both tools must pin the same stock: elekloader's Rytm release of our OS (syx and main
    OS sha256, main OS length) has to be ours (stock/SHA256SUMS, re/symbols.toml meta)."""
    if not (ELEK_DIR / ".git").exists():
        raise SystemExit(f"{ELEK_DIR} missing: make setup")
    rev = run(["git", "-C", ELEK_DIR, "rev-parse", "HEAD"]).strip()
    if rev != ELEK_REV:
        raise SystemExit(f"{ELEK_DIR} is at {rev}, build.py is pinned to {ELEK_REV}")
    # the builder runs from the working tree (the core's source comes by git archive): a changed file is another builder
    dirty = run(["git", "-C", ELEK_DIR, "status", "--porcelain", "--untracked-files=no"]).strip()
    if dirty:
        raise SystemExit(f"{ELEK_DIR} has uncommitted changes ({dirty.splitlines()[0].strip()} ...): "
                         f"the pinned builder is the commit's, unchanged")
    sys.path.insert(0, str(ELEK_DIR))
    try:
        from elekloader.devices import analog_rytm_mk2 as prof
    finally:
        sys.path.pop(0)
    rel = prof.DEVICE.releases.get(OS["os"])
    if rel is None:
        raise SystemExit(f"elekloader {ELEK_REV[:7]} knows no Rytm OS {OS['os']}")
    sums = (ROOT / "stock" / "SHA256SUMS").read_text().split()
    ours = dict(zip(sums[1::2], sums[0::2]))[STOCK_SYX.name]
    for what, theirs, mine in (("stock .syx sha256", rel.syx_sha256, ours),
                               ("MAIN OS sha256", rel.main_sha256, meta["mainos_sha256"]),
                               ("MAIN OS length", rel.main_len, meta["mainos_size"])):
        if theirs != mine:
            raise SystemExit(f"elekloader's Rytm {OS['os']} {what} is {theirs}, ours {mine}")
    if prof.DEVICE.main_load != meta["base"]:
        raise SystemExit(f"elekloader's load address 0x{prof.DEVICE.main_load:08x} != ours")
    return rev, prof.DEVICE.ddr, prof.DEVICE


def change_runs(a: bytes, b: bytes, base: int, mine=lambda va: True):
    """(addr, stock, new) for each run of differing bytes `mine` accepts (by address),
    joined across gaps of < 4 unchanged bytes."""
    out, i, n = [], 0, len(a)
    def hit(k):
        return a[k] != b[k] and mine(base + k)
    while i < n:
        if not hit(i):
            i += 1
            continue
        j = last = i
        while j < n and j - last < 4:
            if hit(j):
                last = j
            elif a[j] != b[j]:
                break                          # another mod's byte: end the run here
            j += 1
        out.append((base + i, a[i:last + 1], b[i:last + 1]))
        i = last + 1
    return out


def owners_of_changes(a: bytes, b: bytes, base: int, claims):
    """{address: owner} for every changed byte, from the applied registry claims (cave,
    detour, patch: (addr, size, owner)). A changed byte no claim covers aborts, as in
    verify.py."""
    out = {}
    for k in range(len(a)):
        if a[k] != b[k]:
            va = base + k
            who = next((o for lo, n, o in claims if lo <= va < lo + n), None)
            if who is None:
                raise SystemExit(f"0x{va:08x} changed but no applied claim covers it")
            out[va] = who
    return out


def elek_source(mod, dst):
    """The stub as elekloader assembles it: every section it names becomes .run (code and
    initialised data, copied to the area at boot), .bss stays .bss. Also assembled here with
    -mcpu=5475 into build/obj/<id>.elf (relocatable), for verify.py's frame check and to keep
    the stub valid for a cave build."""
    import re
    src = (mod["_dir"] / mod["_sources"]["stub"]).read_text()
    out = []
    for line in src.splitlines():
        m = re.match(r"^(\s*)(\.text\b.*|\.data\b.*|\.(?:push)?section\s+(\.[\w.]+).*)$", line)
        if m and not (m.group(3) or "").startswith(".bss") and not line.strip().startswith(".bss"):
            push = ".pushsection" in line.split(",")[0]
            line = m.group(1) + ('.pushsection .run, "ax"' if push else '.section .run, "ax"')
        out.append(line)
    dst.write_text("\n".join(out) + "\n")
    objdir = BUILD / "obj"
    objdir.mkdir(parents=True, exist_ok=True)
    defs = [x for k, v in sorted(mod["_params"].items()) for x in ("--defsym", f"P_{k.upper()}={int(v)}")]
    defs += [x for k, v in sorted(mod.get("_ram", {}).items()) for x in ("--defsym", f"{k}=0x{v:x}")]
    run(["m68k-elf-as", "-mcpu=5475", "-I", BUILD, "-I", ROOT, *defs, "-o",
         objdir / f"{mod['id']}.elf", mod["_dir"] / mod["_sources"]["stub"]])


def buffer_symbols(reg, mods, enabled, bundle):
    """Each enabled mod's [[buffer]] claims (registry pool sidecar_buffers) as assembler symbols in mod["_ram"], as its
    params: RAM_<NAME> (the claim's address) and RAM_<NAME>_SIZE. The block is the bundle's region, so a build with
    claims is a bundle build: a per-mod elemod declares no region, and nothing would refuse another mod's overlap."""
    for mid in enabled:
        mods[mid]["_ram"] = {}
    for c in reg.get("buffer", []):
        if c["owner"] not in enabled or layout.gated_out(c.get("gate"), mods[c["owner"]]["_params"], c["owner"]):
            continue
        if not bundle:
            raise SystemExit(f"{c['owner']} claims the buffer {c['name']} in the bundle's DDR region: build with "
                             f"--elek-bundle (a per-mod elemod declares no region)")
        n = c["name"].upper()
        mods[c["owner"]]["_ram"].update({f"RAM_{n}": c["addr"], f"RAM_{n}_SIZE": c["size"]})


# A literal address in one mod that points into another mod's registry buffer: (reader mod, its source, the #define's
# name, buffer owner, buffer, offset in it). The offset is also a _Static_assert in the owner's C (0029's sfu.c): the
# three agree or the build fails (F1, review of the send FX pages).
# (None now: 0026 reaches 0029's sfu_p by its symbol since the buffers are plain .bss.)
BUFFER_TIES = []


def check_buffer_ties(reg, enabled, ties=BUFFER_TIES, root=None):
    """Errors for a tie whose two mods are both in the build: the reader's #define is not the buffer's claim base + offset."""
    errs = []
    for reader, src, macro, owner, buf, off in ties:
        if reader not in enabled or owner not in enabled:
            continue
        claim = [c for c in reg.get("buffer", []) if c["owner"] == owner and c["name"] == buf]
        text = ((root or ROOT) / "mods" / reader / src).read_text()
        m = re.search(rf"^#define\s+{macro}\s+(0x[0-9a-fA-F]+)u?\b", text, re.M)
        if len(claim) != 1:
            errs.append(f"{reader} {macro}: the registry has no [[buffer]] {owner} {buf}")
        elif not m:
            errs.append(f"{reader} {src}: no '#define {macro} 0x...' (check_buffer_ties)")
        elif int(m.group(1), 16) != claim[0]["addr"] + off:
            errs.append(f"{reader} {src}: {macro} = {m.group(1)}, but {owner}'s buffer {buf} (registry 0x{claim[0]['addr']:x}) "
                        f"+ {off} is 0x{claim[0]['addr'] + off:x}: move the literal or the claim together")
    return errs


def read_version():
    """The release version, from VERSION at the repository's root (the one place it is set)."""
    v = (ROOT / "VERSION").read_text().strip()
    if not v or any(c.isspace() for c in v):
        raise SystemExit(f"VERSION: {v!r} is not a version")
    return v


def cross_refs(blobs, mid, cave_spans):
    """The other mods `mid`'s bytes point into: every 32-bit word, at every even offset of
    its sites' new bytes and its area code, that falls in another enabled mod's cave claim
    (a mailbox, a table, a routine at a fixed address). -> {owner: {addresses}}."""
    out = {}
    for b in blobs:
        for i in range(0, len(b) - 3, 2):
            w = int.from_bytes(b[i:i + 4], "big")
            for lo, hi, owner in cave_spans:
                if lo <= w < hi and owner != mid:
                    out.setdefault(owner, set()).add(w)
    return out


def area_code(mid):
    """The allocated bytes of an area mod's -mcpu=5475 assembly (elek_source), for cross_refs.
    Absolute addresses are in them as assembled: they need no relocation."""
    sys.path.insert(0, str(ELEK_DIR))
    try:
        from elekloader.sdk import elf
    finally:
        sys.path.pop(0)
    e = elf.Elf.load(str(BUILD / "obj" / f"{mid}.elf"))
    return [bytes(x.data) for x in e.sections if x.flags & 2 and x.data]


def check_bundle_names(elek_mods, mods, elek_detours, elek_patches, labels):
    """One link unit: a jmp / ptr / subscriber / contribute's sym: reloc is found by name, so each must be defined by
    one member only. labels: {mid: the labels its object defines} (defined_labels)."""
    for mid in elek_mods:
        names = [d["entry"] for d in elek_detours if d["owner"] == mid] + \
            [q["from_symbol"] for q in elek_patches if q["owner"] == mid] + \
            [x["fn"] for x in mods[mid].get("_elek", {}).get("subscribe", [])] + \
            [r[2][4:] for c in mods[mid].get("_elek", {}).get("contribute", []) for r in c.get("relocs", [])
             if r[2].startswith("sym:")]
        for n in names:
            dup = [o for o in elek_mods if o != mid and n in labels[o]]
            if dup:
                raise SystemExit(f"--elek-bundle: {mid}'s {n} is also defined by {dup}")
    # 0021's core_params entry (ext_pvt_param) sits at order 0 so it runs before any other
    # entry and its value-text tick cannot be skipped by one that answers the id first; a second entry at order <= 0
    # would tie or go first, so the bundle allows only one.
    first = [f"{mid}'s {c.get('relocs', [[0, 0, '?']])[0][2]}" for mid in elek_mods
             for c in mods[mid].get("_elek", {}).get("contribute", [])
             if c.get("to") == "core_params" and int(c.get("order", 50)) <= 0]
    if len(first) > 1:
        raise SystemExit(f"--elek-bundle: only one core_params entry may have order <= 0 (first in line): {first}")


def defined_labels(mid):
    """Labels an area mod's assembly defines in its own sections (not absolute equates)."""
    out = run(["m68k-elf-nm", BUILD / "obj" / f"{mid}.elf"])
    return {f[2] for f in (l.split() for l in out.splitlines()) if len(f) == 3 and f[1] not in "aAU"}


BUFFER_POOL = "sidecar_buffers"      # registry pool (kind = "ddr"); re/os/<os>.toml [pool.sidecar_buffers]
BUFFER_REGION = "sidecar buffers"    # the name the bundle declares it by
BUFFER_FLOOR = 0x47C00000            # the block starts at elekloader's area's end or above, never below (bundle_regions)


# With core-ar2 0.21 and newer the linker's area holds the bundle's region too, and elekloader compares regions only
# with regions: what a +Drive loader lays out and stages after the linked RAM (to the area's end) would run through
# the region. Until the buffers are plain .bss the bundle refuses to be combined with the loader.
DRIVE_LOADERS = ("drive-loader",)


def region_conflicts(cver):
    """The mod ids a bundle with a reserved region conflicts with, for core `cver`."""
    return list(DRIVE_LOADERS) if core_newer(cver, (0, 21)) else []


def region_clear(regions, lay):
    """Why a declared region [{name, lo, hi}] (ints) touches what elekloader linked (.run to the end of .bss, the
    layout `lay`), or None. With core 0.21 and newer the area holds the region, so this is the bound that counts."""
    lo0, hi0 = lay["ddr"][0], lay["bss"][1]
    for g in regions:
        if g["lo"] < hi0 and lo0 < g["hi"]:
            return (f"the region {g['name']} 0x{g['lo']:08x}-0x{g['hi']:08x} overlaps the linked RAM "
                    f"0x{lo0:08x}-0x{hi0:08x} (.run to the end of .bss)")
    return None


def bundle_regions(reg, os_doc, os_ver, dev):
    """The bundle's resources.regions: the Sidecar's DDR block (registry pool sidecar_buffers), as elekloader
    wants them ({name, lo, hi}, hex strings). Refuses when: the registry has no such pool; this OS's file
    (re/os/<os>.toml [pool.sidecar_buffers]) has none, other bounds, or no status or evidence; the block is not
    wholly in the profile's `big` area; it touches elekloader's own area (dev.ddr), where the linker puts the core
    and our code; or it starts below BUFFER_FLOOR (0x47BE0000-0x47C00000 is the area; below it 0x47938000-0x47BE0000
    holds the OS's boot-cleared block and, with core 0.11 and later, the step tags and the linker's own area).
    elekloader itself compares regions only with regions, so the last two checks are ours."""
    pool = next((p for p in reg.get("pool", []) if p["name"] == BUFFER_POOL and p.get("kind") == "ddr"), None)
    if pool is None:
        raise SystemExit(f"registry/allocations.toml has no ddr pool {BUFFER_POOL}")
    lo, hi = pool["start"], pool["end"]
    mine = os_doc.get("pool", {}).get(BUFFER_POOL)
    if mine is None:
        raise SystemExit(f"re/os/{os_ver}.toml has no [pool.{BUFFER_POOL}]: the Sidecar's DDR block "
                         f"0x{lo:08x}-0x{hi:08x} is not established on OS {os_ver}")
    if (mine.get("start"), mine.get("end")) != (lo, hi):
        raise SystemExit(f"the registry's {BUFFER_POOL} (0x{lo:08x}-0x{hi:08x}) and re/os/{os_ver}.toml's "
                         f"(0x{mine.get('start', 0):08x}-0x{mine.get('end', 0):08x}) differ")
    if not mine.get("status") or not mine.get("evidence"):
        raise SystemExit(f"re/os/{os_ver}.toml [pool.{BUFFER_POOL}] needs its status and evidence")
    big = dev.areas.get("big")
    if big is None or not (big[0] <= lo and hi <= big[1]):
        raise SystemExit(f"{BUFFER_POOL} 0x{lo:08x}-0x{hi:08x} is outside elekloader's `big` area "
                         f"({'none' if big is None else f'0x{big[0]:08x}-0x{big[1]:08x}'})")
    if lo < dev.ddr[1] and dev.ddr[0] < hi:
        raise SystemExit(f"{BUFFER_POOL} 0x{lo:08x}-0x{hi:08x} overlaps elekloader's area "
                         f"0x{dev.ddr[0]:08x}-0x{dev.ddr[1]:08x}")
    if lo < BUFFER_FLOOR:
        raise SystemExit(f"{BUFFER_POOL} 0x{lo:08x}-0x{hi:08x} starts below 0x{BUFFER_FLOOR:08x}, where elekloader's "
                         f"area and the OS's own memory are")
    return [{"name": BUFFER_REGION, "lo": f"0x{lo:08x}", "hi": f"0x{hi:08x}"}]


def elek_build(img, stock_img, mods, enabled, elek_detours, tag, meta, syx_out, reg_claims,
               elek_patches, cave_spans, bundle, reg=None):
    """Hand the patched image to elekloader: every byte build.py changed becomes a site
    (its stock bytes pinned by sha256 again), the area = "elek" mods' sources code, their
    elek detours `jmp` sites; elekloader links that code into its DDR area with its core
    (core-ar2), appends the boot copier, repacks and verifies. One format-2 mod per
    rytm-mods mod (rytm-<id>, version = the tag), or with `bundle` one for the whole set
    (BUNDLE_ID, version = VERSION). Returns the manifest's "elek" record, plus "_mainos"
    (the depacked MAIN OS)."""
    rev, ddr, dev = elek_pinning(meta)
    # a bundle reserves the Sidecar's DDR block (the build refuses an OS that has no evidence for it)
    # (only while a mod of the build claims a [[buffer]] in it: since the buffers are plain .bss, none does)
    claims = [c for c in (reg or {}).get("buffer", []) if c["owner"] in enabled
              and not layout.gated_out(c.get("gate"), mods[c["owner"]]["_params"], c["owner"])]
    regions = bundle_regions(reg, ostarget.load(OS["os"]), OS["os"], dev) if bundle and claims else []
    base = meta["base"]
    core = mods[ELEK_MOD].get("_elek", {}).get("core", "core-ar2")
    work = BUILD / "elek" / tag
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    env = dict(os.environ, ELEKLOADER_CROSS=ELEK_CROSS)
    py = sys.executable

    def elek(*args):
        return run([py, "-m", *args], cwd=ELEK_DIR, env=env)

    tcore = test_core(tag)
    if tcore:
        # TEST ONLY: the core elemod ELEK_CORE_ELEMOD names, as it is
        (work / "core").mkdir()
        core_mod = work / "core" / tcore[0].name
        shutil.copy(tcore[0], core_mod)
        cver = tcore[1]
        print(f"  TEST-ONLY core {cver} from ELEK_CORE_ELEMOD ({sha256(core_mod.read_bytes())[:16]}...): never release this")
    else:
        # the core's source at ELEK_CORE_REV: its mod.json names ../core/*.s, so both folders
        src = work / "core-src"
        src.mkdir()
        arc = subprocess.run(["git", "-C", ELEK_DIR, "archive", ELEK_CORE_REV, "mods/core",
                              f"mods/{core}", "LICENSE", "NOTICE"], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", src], input=arc, check=True)
        apply_core_patches(src)
        core_flags = probed_core_cflags()
        add_core_cflags(src / "mods" / core / "mod.json", core_flags)
        note_core_cflags(src, core, core_flags)
        cver = json.loads((src / "mods" / core / "mod.json").read_text())["version"]
        if cver != ELEK_CORE_VERSION:
            raise SystemExit(f"{core} at {ELEK_CORE_REV[:7]} is {cver}, not {ELEK_CORE_VERSION}")
        core_source_archive(src, work / f"elekloader-{ELEK_CORE_REV[:7]}-core-ar2-src.tar.gz")
        elek("elekloader.sdk.build", src / "mods" / core, "--stock", STOCK_SYX,
             "--out", work / "core")
        core_mod = next((work / "core").glob("*.elemod"))
        check_core_sha(core, cver, sha256(core_mod.read_bytes()))
    ddr = dev.ddr_for(cver)    # the linker's area with this core (0.1: 0x47BE0000-0x47C00000; 0.21+: 0x47B48000-)

    # the sites of each rytm-mods mod are the bytes its registry claims changed (each pinned
    # again by elekloader through the stock bytes' sha256); an area = "elek" mod adds its
    # sources, subscriptions and its elek detours (jmp sites elekloader resolves)
    owner_of = owners_of_changes(stock_img, bytes(img), base, reg_claims)
    elek_mods = sorted(m for m in enabled if mods[m].get("area") == "elek")
    shutil.copy(BUILD / "symbols.inc", work / "symbols.inc")
    members = sorted(set(owner_of.values()) | set(elek_mods))
    for mid in elek_mods:
        elek_source(mods[mid], work / f"{mid}.s")
    if not tcore:   # a TEST-ONLY core is built elsewhere, without our patches
        check_core_trim(mods, elek_mods)

    def sites_of(mid):
        sites = [{"addr": f"0x{a:08x}", "stock": st.hex(), "op": "bytes", "new": nw.hex()}
                 for a, st, nw in change_runs(stock_img, bytes(img), base,
                                              lambda va: owner_of.get(va) == mid)]
        if mid in elek_mods:
            for d in elek_detours:
                if d["owner"] == mid:
                    # elek_size: a jmp whose 6 bytes end mid-instruction covers the whole
                    # displaced span (elekloader pads it with nops, never run: the stub rejoins)
                    n = d.get("elek_size", 6)
                    st = stock_img[d["addr"] - base:d["addr"] - base + n]
                    sites.append({"addr": f"0x{d['addr']:08x}", "stock": st.hex(),
                                  "op": "jmp", "target": d["entry"]})
            for q in elek_patches:
                if q["owner"] == mid:
                    sites.append({"addr": f"0x{q['addr']:08x}", "stock": q["expect"],
                                  "op": "ptr", "target": q["from_symbol"]})
        return sites

    # what each mod needs of the others: the addresses its bytes point to (cross_refs) and
    # what its mod.toml names ([requires] mods)
    needs, found = {}, {}
    for mid in members:
        blobs = [nw for a, st, nw in change_runs(stock_img, bytes(img), base,
                                                 lambda va, m=mid: owner_of.get(va) == m)]
        if mid in elek_mods:
            blobs += area_code(mid)
        found[mid] = cross_refs(blobs, mid, cave_spans)
        needs[mid] = set(found[mid]) | set(mods[mid]["_needs_mods"])
        if mods[mid].get("_needs_shared"):
            needs[mid] |= {p for p in enabled if mods[p].get("_provides") and p != mid}
    for mid in members:
        for other in sorted(needs[mid] - enabled):
            print(f"WARNING: {mid} needs {other}, which is not in this build")

    if bundle:
        version = read_version()
        missing = {mid: sorted(needs[mid] - set(members)) for mid in members
                   if needs[mid] - set(members)}
        if missing:
            raise SystemExit(f"--elek-bundle: the bundle lacks what its mods need: {missing}")
        # one link unit: a jmp / ptr / subscriber is found by name, so each must be
        # defined by one member only
        check_bundle_names(elek_mods, mods, elek_detours, elek_patches,
                           {mid: defined_labels(mid) for mid in elek_mods})
        units = [(BUNDLE_ID, bundle_identity(members, version)[0], members)]
    else:
        # a dev-only mod as its own elemod says DEV as the bundle does: version -rkdev, DEV BUILD title
        units = [(ELEK_ID + mid, bundle_identity([mid], tag)[0], [mid]) for mid in members]
    unit_of = {mid: eid for eid, _v, ms in units for mid in ms}

    built, nsites, sources_of = [], 0, {}
    for eid, version, ms in units:
        mdir = work / "mods" / eid
        mdir.mkdir(parents=True)
        sites, sources, subscribe, storage, contribute, defsym = [], [], [], [], [], {}
        for mid in ms:
            sites += sites_of(mid)
            if mid not in elek_mods:
                continue
            subscribe += mods[mid].get("_elek", {}).get("subscribe", [])
            storage += mods[mid].get("_elek", {}).get("storage", [])
            contribute += mods[mid].get("_elek", {}).get("contribute", [])
            prm = {f"P_{k.upper()}": int(v) for k, v in mods[mid]["_params"].items()}
            prm.update(mods[mid].get("_ram", {}))   # its buffer claims' symbols (buffer_symbols)
            if bundle:
                # several stubs in one mod: each gets its own params as .set lines, as
                # elekloader's defsym would give every source all of them
                body = (work / f"{mid}.s").read_text()
                pre = "".join(f"        .set    {k}, {v}\n" for k, v in sorted(prm.items()))
                # each stub's .run padded to 4 with zeros, as the linker pads each mod's
                # section: the members then sit where their own elemods would put them
                pad = '        .section .run, "ax"\n        .balign 4, 0\n'
                (mdir / f"{mid}.s").write_text(f"| {mid}\n" + pre + body + pad)
                sources.append(f"{mid}.s")
            else:
                shutil.copy(work / f"{mid}.s", mdir / "stub.s")
                sources.append("stub.s")
                defsym = prm
        if sources:
            shutil.copy(work / "symbols.inc", mdir / "symbols.inc")
            if (BUILD / "shared.inc").exists():
                shutil.copy(BUILD / "shared.inc", mdir / "shared.inc")
            for inc in ("os_minor.inc", "icl_table.inc", "icl_table1.inc", "lf2_clone.inc"):   # only for a mod that asks (0031; 0026)
                if any(inc in (mdir / x).read_text() for x in sources):
                    shutil.copy(BUILD / inc, mdir / inc)
        requires = (["core"] if sources else []) + \
            sorted({unit_of[o] for mid in ms for o in needs[mid] if o in unit_of} - {eid})
        conflicts = sorted({ELEK_ID + x for mid in ms for x in mods[mid].get("excludes", [])
                            if x not in ms})
        if bundle:
            _v, title, dev = bundle_identity(ms, version)
            modjson = {"id": eid, "version": version, **BUNDLE_META, "title": title,
                       "description": (dev +
                           f"The Sidecar's mods for the Analog Rytm MKII on OS {OS['os']}: "
                           + ", ".join(ms) + f". Use it with core-ar2 {ELEK_CORE_VERSION} "
                           f"(core-{ELEK_CORE_VERSION}{OS['core_suffix']}.elemod, "
                           + (f"published beside it) or newer: the Sidecar's sound and kit data are its "
                              f"storage fields. Source, licence " if storage else
                              f"published beside it) only: core 0.2 and newer keep their mod storage "
                              f"in bytes these mods already use, and are refused. Source, licence ")
                           + f"(GPL-2.0-or-later) and the install guide: {HOMEPAGE} "
                           f"(tag v{version}, docs/ELEKLOADER.md).")}
        else:
            mid = ms[0]
            dev = bundle_identity(ms, version)[2]
            modjson = {"id": eid, "version": version,
                       "title": ("DEV BUILD, NOT A RELEASE: " if dev else "") + mods[mid]["title"],
                       "category": "rytm-mods", "author": BUNDLE_META["author"],
                       "license": BUNDLE_META["license"],
                       "description": (dev + (mods[mid].get("summary") or "").strip()[:900] +
                                       f" Built for this set only (tag {tag}). {HOMEPAGE}")}
        modjson.update({"device": "analog-rytm-mk2", "os": OS["os"], "requires": requires,
                        "conflicts": sorted(set(conflicts) | set(region_conflicts(cver) if bundle and regions else [])),
                        "resources": {**({"core": STORE_CORE if storage else ELEK_CORE_VERSION} if sources else {}),
                                      **({"regions": list(regions)} if bundle and regions else {})},
                        "sources": sources, "subscribe": subscribe, **({"storage": storage} if storage else {}),
                        **({"contribute": contribute} if contribute else {}),
                        "sites": sites,
                        "defsym": defsym})
        (mdir / "mod.json").write_text(json.dumps(modjson, indent=1) + "\n")
        elek("elekloader.sdk.build", mdir, "--stock", STOCK_SYX, "--out", mdir / "out")
        built.append(next((mdir / "out").glob("*.elemod")))
        nsites += len(sites)
        sources_of[eid] = ms
    version = STOCK_SYX.read_bytes()[0x3b:0x3f].decode()   # the stock container's "1.73" / "1.74"
    if version != OS["os"]:
        raise SystemExit(f"{STOCK_SYX.name} says version {version!r}, not {OS['os']}")
    # the mod-storage lockfile: a work copy of the committed one (none yet: the link makes the first)
    lock = work / LOCKFILE.name
    if LOCKFILE.exists():
        shutil.copy(LOCKFILE, lock)
    log = elek("elekloader.patch", "--stock", STOCK_SYX, "--mod", core_mod,
               *[x for b in built for x in ("--mod", b)], "--out", syx_out, "--version", version,
               "--lockfile", lock)
    check_lockfile(tag, lock)
    man = json.loads(Path(str(syx_out) + ".json").read_text())
    smap = {k: int(v, 16) for k, v in
            json.loads(Path(str(syx_out) + ".map.json").read_text()).items()}
    # the depacked MAIN OS, through our own tool (verify.py round-trips it again)
    ext = work / "extract"
    ext.mkdir()
    run([EFT, "-i", syx_out, "-o", ext])
    mainos = (ext / f"section_{MAINOS_SECTION}_MAIN_OS.bin").read_bytes()
    if sha256(mainos) != man["main_sha256"]:
        raise SystemExit("elekloader's main OS and the extracted one differ")
    lay = man["link"]["layout"]
    detours = []
    for d in elek_detours:
        target = smap.get(f"{unit_of[d['owner']]}:{d['entry']}")
        if target is None or not (ddr[0] <= target < ddr[1]):
            raise SystemExit(f"{d['owner']}: {d['entry']} not placed in the area ({target})")
        rejoin = d.get("rejoin", d["addr"] + len(bytes.fromhex(d["expect"])))
        detours.append({"mod": d["owner"], "addr": d["addr"], "entry": d["entry"],
                        "target": target, "displaced": d["expect"], "rejoin": rejoin,
                        "reemit": d.get("reemit", True), "elek": True})
    patches = []
    for q in elek_patches:
        target = smap.get(f"{unit_of[q['owner']]}:{q['from_symbol']}")
        if target is None or not (ddr[0] <= target < ddr[1]):
            raise SystemExit(f"{q['owner']}: {q['from_symbol']} not placed in the area ({target})")
        if target % q.get("align", 1):   # a data operand read as one bus access (0030's fxin_gain)
            raise SystemExit(f"{q['owner']}: {q['from_symbol']} at 0x{target:08x} is not {q['align']}-aligned")
        patches.append({"mod": q["owner"], "addr": q["addr"], "symbol": q["from_symbol"],
                        "expect": q["expect"], "target": target})
    run_base = {}
    if bundle:
        # each member's labels as rytm-<id>:<label>, as its own elemod would name them (the
        # emulator suites and the per-mod manifests use these): its offset in the bundle's
        # .run / .bss is the members before it, in source order, each aligned as ld -r does
        sys.path.insert(0, str(ELEK_DIR))
        try:
            from elekloader.sdk import elf
        finally:
            sys.path.pop(0)
        wdir = work / "mods" / BUNDLE_ID / "out" / f"{BUNDLE_ID}.work"
        at = {sec: lay["sections"][f"{BUNDLE_ID} {sec}"] for sec in (".run", ".bss")
              if f"{BUNDLE_ID} {sec}" in lay["sections"]}
        for mid in elek_mods:
            e = elf.Elf.load(str(wdir / f"{mid}.s.o"))
            base_of = {}
            for x in e.sections:
                if x.name in at:
                    a = max(1, x.align)
                    at[x.name] = (at[x.name] + a - 1) // a * a
                    base_of[x.idx] = (x.name, at[x.name])
                    if x.name == ".run":
                        run_base[mid] = at[x.name]
            for y in e.symbols:
                if y.shndx in base_of and y.name and not y.name.startswith(".L") \
                        and y.type not in (elf.STT_SECTION, elf.STT_FILE):
                    smap.setdefault(f"{ELEK_ID}{mid}:{y.name}", base_of[y.shndx][1] + y.value)
                elif y.shndx == elf.SHN_ABS and y.name and y.type != elf.STT_FILE:
                    smap.setdefault(f"{ELEK_ID}{mid}:{y.name}", y.value)
            for x in e.sections:
                if x.idx in base_of:
                    at[x.name] += x.size
        for k, v in list(smap.items()):    # the computed names must agree with the linker's
            if k.startswith(BUNDLE_ID + ":"):
                n = k.split(":", 1)[1]
                own = [smap[f"{ELEK_ID}{m}:{n}"] for m in elek_mods if f"{ELEK_ID}{m}:{n}" in smap]
                if len(own) == 1 and own[0] != v:
                    raise SystemExit(f"bundle symbol {n}: linker 0x{v:08x}, computed 0x{own[0]:08x}")
    # build/obj/<id>.area.elf: an area mod's own object linked where elekloader placed it, so the emulator suites read
    # its symbols (also the file-local ones) and disassemble it at the run addresses, as they do a cave mod's ELF
    for mid in elek_mods:
        if bundle:
            obj, at_run = work / "mods" / BUNDLE_ID / "out" / f"{BUNDLE_ID}.work" / f"{mid}.s.o", run_base.get(mid)
        else:
            eid = ELEK_ID + mid
            obj, at_run = work / "mods" / eid / "out" / f"{eid}.work" / "stub.s.o", lay["sections"].get(f"{eid} .run")
        if at_run is not None:
            run(["m68k-elf-ld", "--unresolved-symbols=ignore-all", "--no-warn-rwx-segments", f"--section-start=.run={at_run:#x}",
                 "-e", "0", "-o", BUILD / "obj" / f"{mid}.area.elf", obj])
    print("  elekloader:", " | ".join(l.strip() for l in log.splitlines()
                                      if l.startswith(("linked", "verified", "WROTE"))))
    # a reserved region must stay clear of what was linked (with core 0.21+ the area holds both)
    why = region_clear([{"name": g["name"], "lo": int(g["lo"], 16), "hi": int(g["hi"], 16)}
                        for m in man["mods"] for g in m["regions"]], lay)
    if why:
        raise SystemExit(f"{tag}: {why}")
    # what made the bytes: elekloader's builder assembles with the local binutils
    asv = run(["m68k-elf-as", "--version"]).splitlines()[0]
    return {"rev": rev, "core": core, "core_rev": ELEK_CORE_REV,
            "toolchain": {"as": asv, "gcc": core_toolchain(), "python": sys.version.split()[0]},
            "core_elemod": core_mod.name, "core_elemod_sha256": sha256(core_mod.read_bytes()),
            "core_version": cver, **({"test_core": True} if tcore else {}),
            "core_sites": core_newer(cver, (0, 2)), "core_region": core_newer(cver, (0, 21)),
            **({"store": man["store"]} if man.get("store") else {}),   # the mod-storage lockfile the link used
            "bundle": bool(bundle), "units": sources_of,
            "elemods": {b.name: sha256(b.read_bytes()) for b in built}, "sites": nsites,
            "requires": {mid: sorted(needs[mid]) for mid in members},
            "refs": {mid: {o: sorted(f"0x{w:08x}" for w in ws) for o, ws in found[mid].items()}
                     for mid in members if found[mid]},
            "version": version, "layout": lay, "area": list(ddr),
            "regions": [{"name": g["name"], "lo": int(g["lo"], 16), "hi": int(g["hi"], 16), "area": g["area"]}
                        for m in man["mods"] for g in m["regions"]],
            "mods": elek_mods, "detours": detours, "patches": patches,
            "symbols": {k: v for k, v in smap.items()
                        if k.startswith((ELEK_ID, "core:"))},
            "output": {k: man["output"][k] for k in ("flash_end", "flash_headroom")
                       if k in man["output"]},
            "inplace_min_gap": man["output"].get("main", {}).get("inplace_min_gap"),
            "_mainos": mainos}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mods", nargs="*", default=None,
                    help="build only these mod ids (for hardware bisection)")
    ap.add_argument("--tag", default=None, help="output name suffix")
    ap.add_argument("--area-elek", action="append", default=[], metavar="MOD",
                    help="link this mod's code into elekloader's DDR area instead of its caves "
                         "(needs 0027-elekloader; mods/0027-elekloader/design.md)")
    ap.add_argument("--elek-bundle", action="store_true",
                    help="with 0027-elekloader: one elemod for the whole set (rytm-sidecar-<VERSION>), "
                         "not one per mod (docs/ELEKLOADER.md)")
    ap.add_argument("--param", action="append", default=[], metavar="MOD:KEY=VAL",
                    help="override a mod param for an ablation build; KEY=VAL without MOD: "
                         "sets a linked param (linked_params) on every mod that lists it")
    args = ap.parse_args()

    BUILD.mkdir(exist_ok=True)
    syms = symmod.load(ROOT / "re" / "symbols.toml")
    meta = syms["meta"]
    base = meta["base"]
    reg = layout.load(ROOT / "registry" / "allocations.toml")

    check_stock()
    ensure_tool()
    img = bytearray(extract_sections(meta))
    # Kept pristine so a claim in a dead-code pool can be checked against the stock
    # bytes it was analysed on, rather than against zero: those pools hold routines,
    # not padding, so "is it all zeros" is the wrong question there.
    stock_img = bytes(img)
    layout.resolve_expect(reg, stock_img, base)   # the registry's expects, from this image (tools/hash_expect.py)

    reg_pools = reg.get("pool", [])
    # a DDR pool's status on this OS is its re/os/<os>.toml entry's (a pool the OS has no evidence for stays what the
    # registry says; bundle_regions then refuses the build)
    for p in reg_pools:
        mine = ostarget.load(OS["os"]).get("pool", {}).get(p["name"], {})
        if p.get("kind") == "ddr" and mine.get("status"):
            p["status"] = mine["status"]

    def pool_for(c):
        """The pool a claim sits wholly inside, or None. layout.py already proved one
        exists for every claim, so None here only happens for a claim table with no
        pool of its own."""
        lo, hi = c["addr"], c["addr"] + c["size"]
        return next((p for p in reg_pools
                     if p["start"] <= lo and hi <= p["end"]), None)
    original_len = len(img)

    mods = load_mods(set(args.mods) if args.mods is not None else None)
    enabled = {i for i, m in mods.items() if m.get("enabled")}

    # Ablation overrides. Applied after defaults so the manifest records exactly what was
    # assembled, and unknown mods/keys abort rather than silently building the default.
    overrides: dict[str, dict[str, int]] = {}
    for spec in args.param:
        if ":" not in spec and "=" in spec:   # a linked param: every mod that lists it
            key, val = spec.split("=", 1)
            owners = [m for m in mods if key in mods[m].get("linked_params", [])]
            if not owners:
                raise SystemExit(f"--param {spec!r}: no mod lists {key!r} in linked_params")
            for who in owners:
                mods[who]["_params"][key] = int(val, 0)
                overrides.setdefault(who, {})[key] = int(val, 0)
            continue
        try:
            who, kv = spec.split(":", 1)
            key, val = kv.split("=", 1)
        except ValueError:
            raise SystemExit(f"--param must be MOD:KEY=VAL or KEY=VAL, got {spec!r}")
        if who not in mods:
            raise SystemExit(f"--param names unknown mod {who!r}")
        if key not in mods[who]["_params"]:
            known = ", ".join(sorted(mods[who]["_params"])) or "(none)"
            raise SystemExit(f"--param: {who} has no param {key!r}. Known: {known}")
        mods[who]["_params"][key] = int(val, 0)
        overrides.setdefault(who, {})[key] = int(val, 0)

    for mid in args.area_elek:
        if mid not in enabled:
            raise SystemExit(f"--area-elek {mid}: not in the build")
        mods[mid]["area"] = "elek"
    # 0021's user slots are too big for its caves since the MD page: its slots=1 compile has no fixed-address boxes of its
    # own (registry patches) and is only linked in the area (mods/0021-ext/design.md, "0021 in the area")
    if "0021-ext" in enabled and mods["0021-ext"]["_params"].get("slots") and mods["0021-ext"].get("area") != "elek":
        raise SystemExit("0021-ext with slots=1 lives in elekloader's area: add --area-elek 0021-ext (and 0027-elekloader)")
    # this also refuses 0021 with slots=0 outside the area, on purpose: its [elek] entries are
    # unconditional, and since the core-ar2 port its UI tick (ext_ui_tick) comes only from core's value text (a
    # core_params text entry), so no 0021 image works without the area any more
    check_elek_area(mods, enabled)
    # 0021's us_live runs from 0029's ev_tick: without it no MD set-up and no MD page
    if "0021-ext" in enabled and mods["0021-ext"]["_params"].get("slots") and "0029-sendfx-ui" not in enabled:
        raise SystemExit("0021-ext with slots=1 needs 0029-sendfx-ui: its ev_tick runs us_live (machine 42's set-ups and page)")
    excludes = layout.load_excludes(ROOT)
    check_excludes(enabled, excludes)
    check_param_excludes(mods, enabled)
    check_linked_params(mods, enabled)
    for mid in sorted(enabled):   # a mod's known limitation in this tree ([mod] warning), shown with every build of it
        if mods[mid].get("warning"):
            print(f"WARNING: {mid}: {mods[mid]['warning']}")
    problems = layout.validate(reg, enabled,
                               {m: d["_params"] for m, d in mods.items()},
                               excludes)
    if problems:
        for p in problems:
            print("ERROR:", p)
        raise SystemExit(1)

    buffer_symbols(reg, mods, enabled, args.elek_bundle)
    ties = check_buffer_ties(reg, enabled)
    if ties:
        for t in ties:
            print("ERROR:", t)
        raise SystemExit(1)

    symmod.emit_inc(syms, BUILD / "symbols.inc")
    symmod.emit_os_minor(syms, BUILD / "os_minor.inc")
    icl_table.emit(OS["os"], BUILD / "icl_table.inc")   # 0026's I-cache half-lock tables, 0 and 1 (refuses a bad one)
    lf2_clone.emit(OS["os"], extract_sections(meta), BUILD / "lf2_clone.inc")   # 0026's LFO 2 clone (refuses a bad entry)

    caves = {}
    for c in reg.get("cave", []):
        caves.setdefault(c["owner"], []).append(c)
    stub_symbols: dict[str, dict[str, int]] = {}
    applied = []

    # Providers assemble first: their symbols become build/shared.inc, which the
    # stubs that call into them include. Claim addresses are fixed in the registry,
    # so one pass is enough - nothing here depends on a provider's own size.
    providers = sorted(m for m in enabled if mods[m].get("_provides"))
    needs = sorted(m for m in enabled if mods[m].get("_needs_shared"))
    if needs and not providers:
        raise SystemExit(
            f"{', '.join(needs)} require the shared runtime, but no enabled mod "
            f"provides it - enable the provider or disable them"
        )

    for mid in sorted(enabled, key=lambda m: (not mods[m].get("_provides"), m)):
        mod = mods[mid]
        if mod.get("area") == "elek":
            # linked by elekloader into its DDR area (elek_build), not into a cave
            stub_symbols[mid] = {}
            continue
        if not mod["_sources"].get("stub"):
            # a patch-only mod (raw byte edits, no code cave) - nothing to assemble
            stub_symbols[mid] = {}
            continue
        claim = [c for c in caves.get(mid, [])
                 if not layout.gated_out(c.get("gate"), mod["_params"], mid)]
        if not caves.get(mid):
            gone = [u for u in ostarget.load(OS["os"]).get("unavailable", []) if u["owner"] == mid]
            if gone:
                raise SystemExit(
                    f"{mid} cannot be built outside elekloader's area on OS {OS['os']}: its cave (0x{gone[0]['addr']:08x}) "
                    f"is {OS['os']}'s code ({gone[0].get('note', 're/os/' + OS['os'] + '.toml [[unavailable]]')}). "
                    f"Build it in the area: --area-elek {mid}, as the release does.")
            raise SystemExit(f"{mid} is enabled but has no cave claim in the registry")
        if not claim:
            stub_symbols[mid] = {}
            continue
        sections, stub_syms = assemble(mod, claim, mod["_params"])
        stub_symbols[mid] = stub_syms
        if mod.get("_provides"):
            emit_shared_inc(stub_syms, mid)
        for c in claim:
            name = c.get("section", ".text")
            code = sections[name]
            if len(code) > c["size"]:
                raise SystemExit(
                    f"{mid}: {name} is {len(code)} B but its cave claim at "
                    f"0x{c['addr']:08x} reserves {c['size']} B - widen the claim in "
                    f"registry/allocations.toml"
                )
            off = c["addr"] - base
            region = img[off:off + c["size"]]
            home = pool_for(c)
            if home is not None and home.get("stock") == "code":
                # A dead-code pool holds a routine nothing calls, so it is not zeros.
                # Two things are checked instead: the pool still holds the exact bytes
                # the reachability analysis was run on, and nothing has already been
                # written into this claim.
                lo, hi = home["start"] - base, home["end"] - base
                got = hashlib.sha256(stock_img[lo:hi]).hexdigest()
                want = home.get("expect_sha256")
                if want is None:
                    raise SystemExit(
                        f"pool {home['name']} is stock = \"code\" but has no "
                        f"expect_sha256; a dead-code pool has to name the bytes it was "
                        f"analysed on, or the claim is not guarded at all"
                    )
                if got != want:
                    raise SystemExit(
                        f"{mid}: pool {home['name']} does not hold the bytes it was "
                        f"analysed on - sha256 {got}, expected {want}. The pool is not "
                        f"the dead routine cavescan reported; re-run the analysis "
                        f"before putting anything here"
                    )
                if region != stock_img[off:off + c["size"]]:
                    raise SystemExit(
                        f"{mid}: cave at 0x{c['addr']:08x} in {home['name']} has "
                        f"already been written by an earlier claim"
                    )
            elif any(region):
                raise SystemExit(
                    f"{mid}: cave at 0x{c['addr']:08x} is not free - "
                    f"{sum(1 for b in region if b)} non-zero byte(s) already there"
                )
            img[off:off + len(code)] = code
            applied.append({"mod": mid, "stub_addr": c["addr"],
                            "stub_size": len(code), "section": name})

    detours_applied = []
    elek_detours, elek_patches = [], []
    for det in sorted(reg.get("detour", []), key=lambda d: d.get("chain_pos", 0)):
        if det["owner"] not in enabled:
            continue
        if layout.gated_out(det.get("gate"), mods[det["owner"]]["_params"], det["owner"]):
            continue
        off = det["addr"] - base
        # expect covers the full displaced span the stub re-emits; verify all of it,
        # even though only the first `size` bytes are overwritten by the jmp.
        want = bytes.fromhex(det["expect"])
        got = bytes(img[off:off + len(want)])
        if got != want:
            raise SystemExit(
                f"{det['owner']}: detour host 0x{det['addr']:08x} holds {got.hex()}, "
                f"expected {want.hex()} - the address is wrong, the image is not stock, "
                f"or another mod already patched here"
            )
        entry = det["entry"]
        if det.get("elek") or mods[det["owner"]].get("area") == "elek":
            # its entry is in elekloader's area: elek_build hands it over as a jmp site
            if mods[det["owner"]].get("area") != "elek":
                raise SystemExit(f"{det['owner']}: detour 0x{det['addr']:08x} says elek = true "
                                 f"but the mod is not area = \"elek\"")
            elek_detours.append(det)
            continue
        stub_syms = stub_symbols[det["owner"]]
        if entry not in stub_syms:
            raise SystemExit(
                f"{det['owner']}: detour at 0x{det['addr']:08x} names entry {entry!r}, "
                f"which the linked stub does not define. "
                f"Known: {', '.join(sorted(stub_syms)) or '(none)'}"
            )
        target = stub_syms[entry]
        if target % 2:
            raise SystemExit(
                f"{det['owner']}: entry {entry!r} resolved to 0x{target:08x}, an ODD "
                f"address. A detour installs `jmp <target>`, and an odd instruction "
                f"address is an ADDRESS ERROR on ColdFire (VEC 03) the first time the host "
                f"runs. Add `.align 2` before the label, and keep byte-sized state after "
                f"every entry point rather than between them."
            )
        owned = caves[det["owner"]]
        if not any(c["addr"] <= target < c["addr"] + c["size"] for c in owned):
            raise SystemExit(
                f"{det['owner']}: entry {entry!r} resolved to 0x{target:08x}, outside its "
                f"cave claims " + ", ".join(f"0x{c['addr']:08x}+0x{c['size']:x}"
                                            for c in owned)
            )
        img[off:off + 6] = b"\x4e\xf9" + target.to_bytes(4, "big")
        rejoin = det.get("rejoin")
        if rejoin is None:
            # where stock resumes: right past the instructions the stub re-emits
            rejoin = det["addr"] + len(want)
        elif rejoin != "none" and not isinstance(rejoin, int):
            raise SystemExit(
                f"{det['owner']}: detour at 0x{det['addr']:08x} has rejoin {rejoin!r}; "
                f"it must be an address or \"none\""
            )
        detours_applied.append(
            {"mod": det["owner"], "addr": det["addr"], "entry": entry,
             "target": target, "displaced": want.hex(), "rejoin": rejoin,
             "reemit": det.get("reemit", True)}
        )

    patches_applied = []
    for q in reg.get("patch", []):
        if q["owner"] not in enabled:
            continue
        if layout.gated_out(q.get("gate"), mods[q["owner"]]["_params"], q["owner"]):
            continue
        off = q["addr"] - base
        want = bytes.fromhex(q["expect"])
        if q.get("foreign"):
            # written by elekloader (its core's sites); here only checked to be stock
            if bytes(img[off:off + len(want)]) != want:
                raise SystemExit(f"{q['owner']}: foreign site 0x{q['addr']:08x} is not stock "
                                 f"({bytes(img[off:off + len(want)]).hex()}) - a collision")
            continue
        if "from_symbol" in q and mods[q["owner"]].get("area") == "elek":
            # a pointer to a label elekloader places: handed over as a `ptr` site
            if bytes(img[off:off + len(want)]) != want:
                raise SystemExit(f"{q['owner']}: patch site 0x{q['addr']:08x} is not stock")
            elek_patches.append(q)
            continue
        if "from_symbol" in q:
            stub_syms = stub_symbols.get(q["owner"], {})
            if q["from_symbol"] not in stub_syms:
                raise SystemExit(f"{q['owner']}: no symbol `{q['from_symbol']}` in its stub")
            repl = stub_syms[q["from_symbol"]].to_bytes(4, "big")
        else:
            repl = bytes.fromhex(q["replace"])
        got = bytes(img[off:off + len(want)])
        if got != want:
            raise SystemExit(
                f"{q['owner']}: patch site 0x{q['addr']:08x} holds {got.hex()}, "
                f"expected {want.hex()} - wrong address, non-stock image, or a collision"
            )
        img[off:off + len(repl)] = repl
        patches_applied.append({"mod": q["owner"], "addr": q["addr"],
                                "expect": want.hex(), "replace": repl.hex()})

    if len(img) != original_len:
        raise SystemExit(f"image size changed: {original_len} -> {len(img)}")

    tag = args.tag or ("_".join(m.split("-", 1)[0] for m in sorted(enabled)) or "stock")
    if overrides and not args.tag:
        # keep ablation outputs from colliding with the default build's filenames
        tag += "_" + "_".join(f"{k}{v}" for m in sorted(overrides)
                              for k, v in sorted(overrides[m].items()))
    mainos_out = BUILD / f"mainos_{tag}.bin"
    syx_out = BUILD / f"Analog-Rytm_MKII_{meta['target']}_{tag}.syx"
    elek = None
    if ELEK_MOD in enabled:
        claims = [(a["stub_addr"], a["stub_size"], a["mod"]) for a in applied] + \
                 [(d["addr"], 6, d["mod"]) for d in detours_applied] + \
                 [(q["addr"], len(q["replace"]) // 2, q["mod"]) for q in patches_applied]
        cave_spans = [(c["addr"], c["addr"] + c["size"], c["owner"]) for c in reg.get("cave", [])
                      if c["owner"] in enabled and
                      not layout.gated_out(c.get("gate"), mods[c["owner"]]["_params"], c["owner"])]
        elek = elek_build(img, stock_img, mods, enabled, elek_detours, tag, meta, syx_out, claims,
                          elek_patches, cave_spans, args.elek_bundle, reg)
        elek["buffers"] = [{"owner": c["owner"], "name": c["name"], "lo": c["addr"], "hi": c["addr"] + c["size"]}
                           for c in reg.get("buffer", []) if c["owner"] in enabled and
                           not layout.gated_out(c.get("gate"), mods[c["owner"]]["_params"], c["owner"])]
        detours_applied += elek["detours"]
        img = bytearray(elek.pop("_mainos"))   # stock length + the appended .boot and blob
    else:
        if args.elek_bundle:
            raise SystemExit(f"--elek-bundle needs {ELEK_MOD} in the build")
        for mid in sorted(enabled):
            if mods[mid].get("area") == "elek":
                raise SystemExit(f"{mid} is area = \"elek\": it needs {ELEK_MOD} in the image")
        if elek_detours:
            raise SystemExit("elek detours without " + ELEK_MOD)
        mainos_out.write_bytes(img)
        run([EFT, "-i", STOCK_SYX, "-c", str(MAINOS_SECTION), mainos_out, "-o", syx_out])
    mainos_out.write_bytes(img)

    # the cache control in the image against its allow-lists (0026's I-cache half lock: no CACR write, instruction-
    # cache push or INTOUCH but the ones listed); a word not listed fails the build
    elfs, stubs = cacr_sites.build_elfs(BUILD, tag, {"mods": applied, "elek": elek})
    bad, _notes = cacr_sites.check(bytes(img), stock_img, OS["os"], elfs, stubs)
    if bad:
        syx_out.unlink(missing_ok=True)
        raise SystemExit("cache control not listed (tools/cacr_sites.py):\n  " + "\n  ".join(bad) + "\n" +
                         cacr_sites.UPDATE)

    manifest = {
        "target": meta["target"],
        "stock_mainos_sha256": meta["mainos_sha256"],
        "patched_mainos_sha256": sha256(bytes(img)),
        "patched_mainos_size": len(img),
        "syx": syx_out.name,
        "syx_sha256": sha256(syx_out.read_bytes()),
        "mods": [
            {**a, "status": mods[a["mod"]]["status"], "title": mods[a["mod"]]["title"]}
            for a in applied
        ],
        "detours": detours_applied,
        "patches": patches_applied,
        "params": {m: mods[m]["_params"] for m in sorted(enabled) if mods[m]["_params"]},
        "enabled": sorted(enabled),
    }
    if elek:
        manifest["elek"] = elek
    (BUILD / f"manifest_{tag}.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"built {syx_out.relative_to(ROOT)} ({syx_out.stat().st_size:,} B)")
    print(f"  MIDI upgrade (Transfer, or STARTUP menu TRIG 4) -> {syx_out.name}")
    for a in applied:
        print(f"  {a['mod']}: stub 0x{a['stub_addr']:08x} ({a['stub_size']} B) "
              f"[{mods[a['mod']]['status']}]")
        prm = mods[a["mod"]]["_params"]
        if prm:
            marks = " ".join(f"{k}={v}" + ("*" if k in overrides.get(a["mod"], {}) else "")
                             for k, v in sorted(prm.items()))
            print(f"      params {marks}")
        for d in detours_applied:
            if d["mod"] == a["mod"]:
                print(f"      detour 0x{d['addr']:08x} -> {d['entry']} @ 0x{d['target']:08x}")
    for q in patches_applied:
        print(f"  {q['mod']}: patch 0x{q['addr']:08x} {q['expect']} -> {q['replace']}")
    print(f"  MAIN OS {len(img)} B, sha256 {manifest['patched_mainos_sha256'][:16]}...")


if __name__ == "__main__":
    main()
