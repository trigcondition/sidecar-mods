#!/usr/bin/env python3
"""The release gate for the elekloader bundle (docs/ELEKLOADER.md, mods/0027-elekloader/design.md).

    .venv/bin/python tools/release_check.py --dir build/release/0.3.0 --expect build/mainos_rel-0.3.0.bin

Takes ONLY what we publish (the folder's core-*.elemod and rytm-sidecar-*.elemod, checked against its
SHA256SUMS) and the user's stock .syx, and builds them the two ways a user would, with upstream's own code
at the pinned vendor/elekloader:

- the command line: `elekloader.lint`, `elekloader.patch --check`, `elekloader.patch --out`;
- the web page: web/bridge.py, the module the page's worker runs under Pyodide (gui.LoaderModel,
  gui.with_requirements, patch.build / patch.save), run here in CPython on a scratch folder in place of
  its in-memory /work. The files are added as the page adds a user's own files (add_mod: the page lists
  no Rytm core for OS 1.73; on 1.74 its own cores are newer ones, which the bundle refuses), the bundle is ticked
  (its requirements tick the core), checked and built, once with the OS's version (what the docs say to type) and
  once with the page's default version.

Each image must have our build's MAIN OS byte for byte (--expect), and sections 1, 2 (the bootstrap,
also by its pinned sha256, docs/HAZARDS.md), 5 and 8 as stock. Then the refusals: the bundle without a
core, and with each core of re/os/<os>.toml refuse_cores (core-ar2 0.2 from upstream's 92a99c9, the last 1.73 core;
on 1.74 also 0.6, 0.13 and the pinned elekloader's own, 0.19) are refused (an overlap, or a core older than the
storage fields ask for).

The OS is the tree's (re/symbols.toml [meta] target): run it in build/os/1.74 for the 1.74 release (make release-check
OS=1.74 does).

A build with the FX gate on fails unless --fxgate-signoff (registry/fxgate-signoff) has a line for the .syx's own sha256.

Writes only under --work (default build/release_check). Exit status 0: every check passed.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

if os.environ.get("ELEK_CORE_ELEMOD"):
    # build.py's TEST-ONLY core (the core-ar2 port): nothing built with it is checked for a release
    sys.exit("release_check: ELEK_CORE_ELEMOD is set: a build on a test-only core is never released; unset it")

ROOT = Path(__file__).resolve().parent.parent
ELEK_DIR = Path(os.environ.get("ELEK_DIR") or ROOT / "vendor" / "elekloader").resolve()   # as build.py
EFT = ROOT / "vendor" / "elektron-firmware-tool" / "elektron-firmware-tool"
sys.path.insert(0, str(ROOT / "tools"))
import ostarget                                          # noqa: E402
OS = ostarget.info()
OSV = OS["os"]
STOCK_SYX = OS["stock_path"]
BOOTSTRAP_SHA256 = OS["bootstrap_sha256"]               # docs/HAZARDS.md; 1.73's and 1.74's are the same
# core-ar2 0.1 as elekloader built it from core_rev (on 1.73 8972d70, as the rui builds since rui1051 carry it)
CORE_SHA256 = OS["core_sha256"]
REFUSE_CORES = OS["refuse_cores"]   # [(upstream commit, version)]: cores with mod storage (docs/CORES.md)
STOCK_SECTIONS = (1, 2, 5, 8)
MAIN_SECTION = 3

failures = []



def sha256(b):
    return hashlib.sha256(b).hexdigest()


def refusal_reason(out):
    """The lines of elekloader.patch's output that say why a core is refused: an overlap, or a core older than the
    bundle needs (tools/test_core_env.py)."""
    return [l for l in out.splitlines() if "overlap" in l or "needs core" in l]


def layout_problem(syx):
    """Step 3b: None when the storage lockfile the .syx carries (elekloader.patch.lock_from_build) is the committed
    one (build.LOCKFILE), else what differs (tools/test_lockfile.py)."""
    if str(ELEK_DIR) not in sys.path:
        sys.path.insert(0, str(ELEK_DIR))
    from elekloader.patch import lock_from_build
    from build import lock_moved
    return lock_moved(lock_from_build(str(syx)))


# Dev-only mods: never in a release (0031-remote-keys, REMOTE KEYS: decided 2026-10-29 and 2026-11-19; built only
# by RUI_DEV=1 tools/build_rui.sh). Checked on what is published and on our build's MAIN OS.
DEV_ONLY = ("0031-remote-keys",)


def dev_only_claims(root=ROOT):
    """The registry's claims (detours, patches, caves) owned by a dev-only mod: [(owner, addr, len, stock sha256)]."""
    import tomllib
    reg = tomllib.loads((root / "registry" / "allocations.toml").read_text())
    return [(c["owner"], c["addr"], c.get("expect_len", c.get("size")), c.get("expect_sha256"))
            for v in reg.values() if isinstance(v, list) for c in v
            if isinstance(c, dict) and c.get("owner") in DEV_ONLY]


DEV_MARK = "rkdev"      # tools/build.py: a bundle with a dev-only mod in it carries this in its version and file name


def dev_only_problems(bundle, main, claims, base=ostarget.BASE, names=()):
    """What of a dev-only mod is in a release: its source in the bundle's build or its name in the description, the
    dev marker (tools/build.py's -rkdev) in the bundle's version or in a file name of `names`, a bundle site on one
    of its claims, or a claim's bytes in the MAIN OS (`main`, loaded at `base`; None: not checked, as
    combine_release has none) not stock. A claim with no stock hash cannot be checked: that is a problem."""
    bad = [f"bundle built from {s}" for s in bundle.get("build", {}).get("sources", {})
           if any(s.startswith(m) for m in DEV_ONLY)]
    bad += [f"bundle description names {m}" for m in DEV_ONLY if m in bundle.get("description", "")]
    bad += [f"{what} carries the dev marker {DEV_MARK}" for what in
            [f"bundle version {bundle.get('version')!r}"] + [f"file {n}" for n in names]
            if DEV_MARK in what]
    sites = [(int(s["addr"], 16), s["len"]) for s in bundle.get("sites", [])]
    for owner, addr, n, want in claims:
        bad += [f"bundle site 0x{a:08x} on {owner}'s claim 0x{addr:08x}" for a, ln in sites if a < addr + n and addr < a + ln]
        if main is None:
            continue
        if not want:
            bad.append(f"{owner}'s claim 0x{addr:08x} has no stock hash: the MAIN OS cannot be checked there")
        elif sha256(main[addr - base:addr - base + n]) != want:
            bad.append(f"MAIN OS at {owner}'s claim 0x{addr:08x} ({n} B) is not stock")
    return bad


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)
    return ok


# Build params that exist for tests only: a release image must carry every one at 0 (0021 diag; 0014 test). (0.5.3's
# 0021 idleaudit left with 0021's idle sample skip: on this line the skip is core-ar2's.)
TEST_ONLY_PARAMS = (("0021-ext", "diag"), ("0014-hidden-machines", "test"))


def test_only_params(manifest):
    """the test-only params a build manifest carries with a value other than 0: [(mod, param, value)]"""
    params = manifest.get("params", {})
    return [(m, p, params[m][p]) for m, p in TEST_ONLY_PARAMS if params.get(m, {}).get(p, 0) != 0]


# The FX gate (0026-remote-ui, param fxgate; docs/HAZARDS.md): a release with the gate on needs a sign-off for that
# exact image, written only after the unit checks the docs name were done on a real unit with that build.
FXGATE_SIGNOFF = ROOT / "registry" / "fxgate-signoff"      # one line per signed image: <sha256 of the .syx> <YYYY-MM-DD>
FXGATE_DEFAULT = 1                                         # mods/0026-remote-ui/mod.toml, when a manifest does not list it


def fxgate_on(manifest):
    """True when a build manifest's 0026-remote-ui params have the FX gate on (fxgate absent: the mod's default, on)."""
    return manifest.get("params", {}).get("0026-remote-ui", {}).get("fxgate", FXGATE_DEFAULT) != 0


def valid_date(text):
    """True when text is a real calendar date written YYYY-MM-DD."""
    if len(text) != 10:
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def fxgate_problem(manifest, image_sha256, signoff_text):
    """None when the build is fine for a release: the gate is off, or signoff_text (the sign-off file's text, None when
    there is no file) holds a line for exactly this image's sha256 with a date. Else what is missing. The gate's state
    comes from the build manifest next to the .syx (build.py's record of that build), not from the image itself."""
    if manifest is None:
        return "no build manifest beside --expect: the FX gate's state cannot be read"
    if not fxgate_on(manifest):
        return None
    signed = []
    for line in (signoff_text or "").splitlines():
        f = line.split("#", 1)[0].split()
        if len(f) == 2 and len(f[0]) == 64 and valid_date(f[1]):
            signed.append(f[0].lower())
    if image_sha256.lower() in signed:
        return None
    if not signed:
        return ("the FX gate is on and there is no sign-off for this image (" + image_sha256[:16] + "...): "
                "the unit checks of docs/HAZARDS.md come first, then a line <sha256> <date> in registry/fxgate-signoff")
    return (f"the FX gate is on and the sign-off is for another image (this one is {image_sha256[:16]}...): "
            "a sign-off does not carry over to another build")


def elek(*args, ok_codes=(0,)):
    """python -m <elekloader module> ... at the pinned checkout -> (returncode, output)."""
    env = dict(os.environ, ELEKLOADER_CROSS="m68k-elf-")
    p = subprocess.run([sys.executable, "-m", *map(str, args)], cwd=ELEK_DIR, env=env,
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def sections(syx, out):
    """{section id: bytes} of a .syx, extracted by our own elektron-firmware-tool."""
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    subprocess.run([EFT, "-i", syx, "-o", out], check=True, capture_output=True)
    got = {}
    for f in out.iterdir():
        if f.name.startswith("section_") and f.suffix in (".bin", ".raw"):
            got[int(f.name.split("_")[1])] = f.read_bytes()
    return got


# the web page's worker module, run on a folder: bridge.py's source with its /work replaced
WEB = r'''
import json, sys
sys.path.insert(0, ELEK)
src = open(ELEK + "/web/bridge.py").read()
assert "WORK = '/work'" in src
ns = {"__name__": "bridge"}
exec(compile(src.replace("WORK = '/work'", "WORK = %r" % WORK), "web/bridge.py", "exec"), ns)
call = ns["call"]
class Data:                                   # what the worker hands over (a JS buffer: .to_bytes())
    def __init__(self, path): self.raw = open(path, "rb").read()
    def to_bytes(self): return self.raw
def c(name, args, data=None):
    return json.loads(call(name, json.dumps(args), data))
st = c("set_stock", {"name": STOCK.rsplit("/", 1)[-1]}, Data(STOCK))
out = {"stock": {k: st.get(k) for k in ("ok", "error")}, "default_version": st["dev"]["default_version"]}
paths = {}
for f in FILES:
    r = c("add_mod", {"name": f.rsplit("/", 1)[-1]}, Data(f))
    out.setdefault("add", []).append({k: r.get(k) for k in ("ok", "error")})
    paths[f] = r["mod"]["path"]
listed = c("mods", {})
out["mods"] = [{k: d.get(k) for k in ("id", "version", "license", "requires", "status", "error")}
               for d in listed]
enabled = c("tick", {"enabled": [], "path": paths[BUNDLE]})
out["ticked"] = sorted(p.rsplit("/", 1)[-1] for p in enabled)
out["check"] = c("check", {"enabled": enabled})
out["builds"] = {}
for v in VERSIONS:
    out["version_" + v] = c("version", {"version": v, "enabled": enabled})
    b = json.loads(call("build", json.dumps({"enabled": enabled, "version": v, "name": "web-" + v, "store": STORE}), None))
    out["builds"][v] = {k: b.get(k) for k in ("ok", "error", "sha256", "version", "mods", "untouched",
                                              "gap", "flash_end", "files")}
print(json.dumps(out))
'''


def web_build(work, files, bundle, versions, lock):
    """Run the web page's code path with the storage lockfile `lock` as its `store`; -> its result, and
    {version: built .syx path}."""
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    pre = (f"ELEK = {str(ELEK_DIR)!r}\nWORK = {str(work / 'work')!r}\nSTOCK = {str(STOCK_SYX)!r}\n"
           f"FILES = {[str(f) for f in files]!r}\nBUNDLE = {str(bundle)!r}\nVERSIONS = {versions!r}\n"
           f"STORE = {json.loads(Path(lock).read_text())!r}\n")
    p = subprocess.run([sys.executable, "-I", "-c", pre + WEB], cwd=work, capture_output=True, text=True)
    if p.returncode != 0:
        check(False, "web page path ran: " + (p.stdout + p.stderr)[-2000:])
        return None, {}
    res = json.loads(p.stdout.strip().splitlines()[-1])
    built = {}
    for v, b in res["builds"].items():
        if b.get("ok"):
            # bridge.build saves into WORK/out, which it empties per build: keep each one
            src = work / "work" / "out" / ("web-" + v + ".syx")
            dst = work / ("web-" + v + ".syx")
            if check(src.exists(), f"web: build {v!r} wrote {src.name}"):
                shutil.copy(src, dst)
                built[v] = dst
    return res, built


def image_checks(label, syx, expect_main, stock_secs, work):
    secs = sections(syx, work / ("x-" + label))
    main = secs.get(MAIN_SECTION, b"")
    check(main == expect_main, f"{label}: MAIN OS is our build's, byte for byte "
                               f"({sha256(main)[:16]}..., {len(main)} B)")
    for n in STOCK_SECTIONS:
        check(secs.get(n) == stock_secs[n], f"{label}: section {n} as stock")
    check(sha256(secs.get(2, b"")) == BOOTSTRAP_SHA256, f"{label}: bootstrap sha256 {BOOTSTRAP_SHA256[:16]}...")
    return sha256(syx.read_bytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", required=True, type=Path, help="the release folder (what we publish)")
    ap.add_argument("--expect", required=True, type=Path, help="our build's MAIN OS (build/mainos_<tag>.bin)")
    ap.add_argument("--expect-syx", required=True, type=Path,
                    help="the .syx build.py wrote for the release (the one the emulator suites run)")
    ap.add_argument("--fxgate-signoff", type=Path, default=FXGATE_SIGNOFF,
                    help="the FX gate's sign-off file: a build with the gate on passes only with a line for its "
                         "exact .syx sha256 (default registry/fxgate-signoff)")
    ap.add_argument("--doc", type=Path, help="the user guide whose hashes must be this release's")
    ap.add_argument("--work", type=Path, default=ROOT / "build" / "release_check")
    args = ap.parse_args()
    # build.py's TEST-ONLY core (the core-ar2 port) is never released: its manifest says test_core, its core elemod "TEST ONLY"
    man = args.expect.parent / (args.expect.name.replace("mainos_", "manifest_", 1).rsplit(".", 1)[0] + ".json")
    if man.exists() and json.loads(man.read_text()).get("elek", {}).get("test_core"):
        sys.exit(f"release_check: {man.name} was built on a test-only core (test_core): never released")
    for p in args.dir.glob("*.elemod"):
        d = json.loads(p.read_text())
        if "TEST ONLY" in d.get("title", "") + d.get("description", ""):
            sys.exit(f"release_check: {p.name} is a test-only core: never released")

    work = args.work.resolve()
    shutil.rmtree(work, ignore_errors=True)
    (work / "in").mkdir(parents=True)

    # 1. what is published, and nothing else
    sums = dict(reversed(l.split(None, 1)) for l in (args.dir / "SHA256SUMS").read_text().splitlines() if l)
    sums = {k.strip().lstrip("*"): v for k, v in sums.items()}
    elemods = sorted(p.name for p in args.dir.glob("*.elemod"))
    cores = [n for n in elemods if n.startswith("core-")]
    bundles = [n for n in elemods if n.startswith("rytm-sidecar-")]
    check(len(cores) == 1 and len(bundles) == 1 and len(elemods) == 2,
          f"published: one core and one bundle ({', '.join(elemods)})")
    if failures:
        return 1
    for n in elemods:
        raw = (args.dir / n).read_bytes()
        check(sums.get(n) == sha256(raw), f"{n}: sha256 {sha256(raw)} as SHA256SUMS")
        shutil.copy(args.dir / n, work / "in" / n)
    core, bundle = work / "in" / cores[0], work / "in" / bundles[0]
    # the storage lockfile the bundle was linked with is published too, and is the committed one: a link of the two
    # elemods without it packs the fields and gives the lock codes afresh (another layout ID), so every link below
    # takes it, as the user guide's own-link path says to
    from build import LOCKFILE
    pub_lock = args.dir / LOCKFILE.name
    have = pub_lock.exists()
    check(have and sums.get(LOCKFILE.name) == sha256(pub_lock.read_bytes()),
          f"published: the storage lockfile {LOCKFILE.name}, as SHA256SUMS")
    check(have and json.loads(pub_lock.read_text()) == json.loads(LOCKFILE.read_text()),
          f"published: {LOCKFILE.name} is the committed one (registry/)")
    if failures:
        return 1
    lock = work / "in" / LOCKFILE.name          # a copy: elekloader.patch rewrites the file it is given
    shutil.copy(pub_lock, lock)
    doc = json.loads(bundle.read_text())
    cdoc = json.loads(core.read_text())
    check(sha256(core.read_bytes()) == CORE_SHA256, f"core: sha256 is the pinned {CORE_SHA256[:16]}...")
    check(cdoc["id"] == "core" and cdoc["version"] == OS["core_version"] and cdoc["target"]["os"] == OSV
          and doc["target"]["os"] == OSV,
          f"core: {cdoc['id']} {cdoc['version']} for OS {cdoc['target']['os']}, the bundle for {doc['target']['os']}")
    check(doc["license"] == "GPL-2.0-or-later" and doc["author"] == "trigcondition"
          and doc["requires"] == ["core"] and doc.get("resources", {}).get("core") == OS["core_version"],
          f"bundle: {doc['id']} {doc['version']}, {doc['license']}, by {doc['author']}, requires "
          f"{doc['requires']}, core >= {doc.get('resources', {}).get('core')}")

    # the rebuild check: the published core source archive, built with the pinned builder and this toolchain, gives
    # the published core, byte for byte (the same commit and toolchain rebuild it: TOOLCHAIN.txt names both)
    srcs = sorted(p.name for p in args.dir.glob("elekloader-*-core-ar2-src.tar.gz"))
    if check(len(srcs) == 1, f"published: one core source archive ({', '.join(srcs)})"):
        csrc = work / "core-src"
        csrc.mkdir()
        subprocess.run(["tar", "-xzf", str(args.dir / srcs[0]), "-C", str(csrc)], check=True)
        top = next(csrc.iterdir())
        rc, out = elek("elekloader.sdk.build", top / "mods" / "core-ar2", "--stock", STOCK_SYX,
                       "--out", work / "core-rebuilt")
        made = next((work / "core-rebuilt").glob("core-*.elemod"), None) if rc == 0 else None
        got = sha256(made.read_bytes()) if made else "no file (" + out.strip()[-200:] + ")"
        check(made is not None and got == sha256(core.read_bytes()),
              f"core: the published source archive rebuilds the published core ({got[:16]}...)")
    # with core 0.21+ the area holds the bundle's region: the bundle must refuse a +Drive loader beside it
    import build as _build
    need = _build.region_conflicts(cdoc["version"]) if doc.get("resources", {}).get("regions") else []
    check(set(need) <= set(doc.get("conflicts", [])),
          f"bundle: conflicts with {need or 'nothing (no region, or a core whose area does not hold it)'}")

    # the buffers are plain .bss since core-ar2 0.23: the bundle reserves no DDR block of its own (a region inside the
    # core's area would lie in a +Drive loader's way)
    check(not doc.get("resources", {}).get("regions"),
          f"bundle: declares no region ({doc.get('resources', {}).get('regions') or 'none'})")
    # the eight SEND FX lock codes are the seeded ones: 42..45 the hi halves, 46..49 the lo halves, as 0.5.x's lock
    # types (the conversion of older projects' FX locks depends on it; a link without the lockfile numbers by offset)
    codes = {c["sym"]: c["code"] for c in json.loads(pub_lock.read_text()).get("codes", [])}
    seeded = {f"sc_fx{38 + k}{h}": 42 + k + 4 * (h == "l") for k in range(4) for h in "hl"}
    check({k: codes.get(k) for k in seeded} == seeded,      # (a later lockable field has a code of its own)
          f"lockfile: the SEND FX lock codes are 42..45 (hi) and 46..49 (lo) ({sorted(codes.items())[:2]} ...)")

    want = {l.split()[1]: l.split()[0] for l in (ROOT / "stock" / "SHA256SUMS").read_text().splitlines() if l}
    check(sha256(STOCK_SYX.read_bytes()) == want[STOCK_SYX.name], f"stock: {STOCK_SYX.name} as stock/SHA256SUMS")
    stock_secs = sections(STOCK_SYX, work / "x-stock")
    expect_main = args.expect.read_bytes()
    man = args.expect.with_name(args.expect.name.replace("mainos_", "manifest_").replace(".bin", ".json"))
    bad = test_only_params(json.loads(man.read_text())) if man.exists() else None
    check(bad == [], f"{man.name}: no test-only build param is set ({', '.join('%s:%s' % x for x in TEST_ONLY_PARAMS)})"
          + (f": {bad}" if bad else "" if bad == [] else ": no manifest beside --expect"))
    why = fxgate_problem(json.loads(man.read_text()) if man.exists() else None, sha256(args.expect_syx.read_bytes()),
                         args.fxgate_signoff.read_text() if args.fxgate_signoff.exists() else None)
    check(why is None, "FX gate: off, or signed off for this exact image" + (f": {why}" if why else ""))
    results = {"files": {n: sums[n] for n in elemods}}
    dev = dev_only_problems(doc, expect_main, dev_only_claims(), names=sorted(elemods))
    check(not dev, f"no dev-only mod ({', '.join(DEV_ONLY)}) in the bundle or the MAIN OS" +
          (": " + "; ".join(dev[:6]) if dev else ""))

    # 2. the command line
    rc, out = elek("elekloader.lint", bundle, "--stock", STOCK_SYX, "--with", core)
    check(rc == 0, "lint " + bundle.name + " --with " + core.name + ": " +
          " | ".join(l for l in out.splitlines() if l.startswith(("OK", "PROBLEM")))[:400])
    rc, out = elek("elekloader.lint", core, bundle)
    check(rc == 0, "lint of each file on its own")
    rc, out = elek("elekloader.patch", "--stock", STOCK_SYX, "--mod", core, "--mod", bundle, "--check")
    check(rc == 0 and "OK: the mods combine" in out, "patch --check: " + out.strip().splitlines()[-1])
    cli = work / "cli.syx"
    rc, out = elek("elekloader.patch", "--stock", STOCK_SYX, "--mod", core, "--mod", bundle,
                   "--out", cli, "--version", OSV, "--lockfile", lock)
    if check(rc == 0 and cli.exists(), f"patch --out (version {OSV})"):
        print("     " + " | ".join(l.strip() for l in out.splitlines() if l.startswith(("linked", "verified"))))
        results["cli"] = image_checks("cli", cli, expect_main, stock_secs, work)

    # 3. the web page's code path
    res, built = web_build(work / "web", [core, bundle], bundle, [OSV], pub_lock)
    if res:
        dv = res["default_version"]
        if dv != OSV:
            res2, built2 = web_build(work / "web-default", [core, bundle], bundle, [dv], pub_lock)
            if res2:
                res["builds"].update(res2["builds"])
                built.update(built2)
        check(res["stock"]["ok"], "web: the stock file is known")
        check(all(a["ok"] for a in res["add"]), "web: both files added as the user's own")
        check(sorted(res["ticked"]) == sorted([core.name, bundle.name]),
              f"web: ticking the bundle ticks {', '.join(res['ticked'])}")
        ck = res["check"]
        check(isinstance(ck, dict) and ck.get("ok"), "web: live check " +
              json.dumps({k: ck.get(k) for k in ("ok", "headline", "problems") if k in ck})[:300])
        for v, b in res["builds"].items():
            check(bool(b.get("ok")), f"web: build, version {v!r}: {b.get('error') or b.get('mods')}")
            if v in built:
                results["web-" + v] = image_checks("web " + v, built[v], expect_main, stock_secs, work)
        results["web_default_version"] = dv
    ours = sha256(args.expect_syx.read_bytes())
    results["build_py"] = ours
    for k in ("cli", "web-" + OSV):
        check(results.get(k) == ours, f"{k} .syx is build.py's {args.expect_syx.name} ({ours[:16]}...)")

    # 3b. the storage layout: the lockfile build.py's .syx carries is the committed one (build.LOCKFILE)
    why = layout_problem(args.expect_syx)
    check(why is None, "the .syx's storage lockfile is the committed one" + (f": {why}" if why else ""))

    # 4. what must be refused
    rc, out = elek("elekloader.patch", "--stock", STOCK_SYX, "--mod", bundle, "--check")
    check(rc != 0, "refused without a core: " + out.strip().splitlines()[-1][:200])
    for rev, ver in REFUSE_CORES:
        cw = work / f"core{ver}"
        (cw / "src").mkdir(parents=True)
        arc = subprocess.run(["git", "-C", ELEK_DIR, "archive", rev, "mods/core", "mods/core-ar2"],
                             check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", cw / "src"], input=arc, check=True)
        # the old sources build on GCC 15 and later (C23 default) because the pinned builder's device flags carry
        # -std=gnu17 (upstream 247d316, #431): no flag of ours
        rc, out = elek("elekloader.sdk.build", cw / "src" / "mods" / "core-ar2", "--stock", STOCK_SYX,
                       "--out", cw / "out")
        cnew = next((cw / "out").glob(f"core-{ver}*.elemod"), None)
        if check(rc == 0 and cnew is not None, f"core-ar2 {ver} built from {rev[:7]} (for the refusal)"):
            rc, out = elek("elekloader.patch", "--stock", STOCK_SYX, "--mod", cnew, "--mod", bundle, "--check")
            # the bundle asks for the core it was linked with (build.STORE_CORE): an older core is refused by the
            # linker (resources.core: "needs core X or newer", on the line after REFUSED); a newer one must still be
            # refused by an overlap
            why = refusal_reason(out)
            check(rc != 0 and bool(why), f"refused with core {ver}: " +
                  (why[0].strip() if why else out[-300:]))

    # 5. the user guide's hashes are this release's
    if args.doc:
        text = args.doc.read_text()
        for what, h in (("core", sums[cores[0]]), ("bundle", sums[bundles[0]]), ("built .syx", ours)):
            check(h in text, f"{args.doc.name} gives the {what}'s sha256 {h[:16]}...")

    (work / "result.json").write_text(json.dumps(results, indent=1) + "\n")
    print("FAIL: %d check(s)" % len(failures) if failures else "PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
