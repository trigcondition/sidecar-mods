#!/usr/bin/env python3
"""tools/overlaps.py - where the Sidecar bundle's sites touch core-ar2 0.22's sites (the core-ar2 port).

    .venv/bin/python tools/overlaps.py [--tag rel0-5-2] [--list] [--expect N] [--staged]

The Sidecar's own mods patch the OS where core-ar2 0.22 patches it too; elekloader's linker refuses such a pair
("overlap"). Each port step (a mod moved onto core's routes) removes some. This lists them from the built bundle's
mod.json (build/elek/<tag>/mods/rytm-sidecar/mod.json, written by every `--elek-bundle` build, `make release`) and the
core's mod.json at the pinned elekloader (ELEK_DIR). There is no released core-ar2 0.22 elemod yet: the sites are
those of upstream's SOURCE mod.json at that commit (247d316), which the published file may differ from; run it
again against the elemod once upstream publishes it. It builds and links nothing. It counts site-vs-site pairs only
(two byte spans that share a byte; 38 on rc1, equal to the real linker's count there), with the owner of each of our
sites from the build's manifest, and prints the count per mod.

A count of 0 is NOT "the linker accepts the bundle": the linker also checks table-entry claims, DSP-area claims,
regions, storage names and protected/keep ranges, which this does not. The acceptance of the swap to core's own area is the real link of the
bundle against the pinned core, not this count.

    --list      one line per overlap
    --expect N  exit 1 unless the count is N (a port step's gate)
    --staged    print only the mods with no overlap left (what a bundle for core 0.22 may hold so far)
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = build.ROOT
CORE_VERSION = "0.23"


def span(s):
    a = int(s["addr"], 16)
    return a, a + (s["len"] if "len" in s else len(s["stock"]) // 2)


def check_core(doc):
    if doc.get("id") != "core" or doc.get("version") != CORE_VERSION:
        raise SystemExit(f"the core's mod.json is {doc.get('id')} {doc.get('version')}, not core {CORE_VERSION}: "
                         f"ELEK_DIR must be the pinned checkout")


def find(core_sites, our_sites):
    """Every (our site, core site) pair that shares a byte: [{lo, hi, ours, core}] (lo/hi = the shared bytes)."""
    cs = [(span(c), c) for c in core_sites]
    out = []
    for s in our_sites:
        a, b = span(s)
        for (ca, cb), c in cs:
            if a < cb and ca < b:
                out.append({"lo": max(a, ca), "hi": min(b, cb), "ours": s, "core": c})
    return sorted(out, key=lambda o: (o["lo"], o["hi"]))


def owner_spans(man):
    """[(lo, hi, mod)]: the manifest's detours and patches (the elek ones too)."""
    out = []
    for d in man.get("detours", []):
        out.append((d["addr"], d["addr"] + len(d["displaced"]) // 2, d["mod"]))
    for p in man.get("patches", []):
        out.append((p["addr"], p["addr"] + len(p["expect"]) // 2, p["mod"]))
    for p in man.get("elek", {}).get("patches", []):       # the area mods' pointer patches (op "ptr")
        out.append((p["addr"], p["addr"] + len(p["expect"]) // 2, p["mod"]))
    return out


def owner_of(spans, addr):
    return {m for lo, hi, m in spans if lo <= addr < hi}


def summary(rows, enabled):
    by = Counter()
    for r in rows:
        for m in (r["mods"] or ["?"]):
            by[m] += 1
    return {"total": len(rows), "by_mod": dict(by), "core_sites": len({r["core"] for r in rows}),
            "clean": sorted(m for m in enabled if m not in by)}


def run(tag):
    bundle = ROOT / "build" / "elek" / tag / "mods" / "rytm-sidecar" / "mod.json"
    manifest = ROOT / "build" / f"manifest_{tag}.json"
    for p in (bundle, manifest):
        if not p.exists():
            raise SystemExit(f"{p} missing: build the release first (make release)")
    core_doc = json.loads((build.ELEK_DIR / "mods" / "core-ar2" / "mod.json").read_text())
    check_core(core_doc)
    man = json.loads(manifest.read_text())
    enabled = man["enabled"]
    spans = owner_spans(man)
    rows = []
    for o in find(core_doc["sites"], json.loads(bundle.read_text())["sites"]):
        rows.append({"lo": o["lo"], "hi": o["hi"], "mods": sorted(owner_of(spans, span(o["ours"])[0])),
                     "ours": f"{o['ours'].get('op')} {o['ours'].get('target', o['ours'].get('entry', ''))}".strip(),
                     "core": f"{o['core']['addr']} {o['core'].get('op')} {o['core'].get('target', '')}".strip()})
    return rows, summary(rows, enabled)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tag", default="rel" + (ROOT / "VERSION").read_text().strip().replace(".", "-"))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--expect", type=int)
    ap.add_argument("--staged", action="store_true")
    args = ap.parse_args(argv)
    rows, s = run(args.tag)
    if args.staged:
        print(" ".join(s["clean"]))
    else:
        if args.list:
            for r in rows:
                print(f"0x{r['lo']:08x}-0x{r['hi']:08x} {','.join(r['mods']) or '?':20s} {r['ours']:30s} | core {r['core']}")
        print(f"overlaps with core-ar2 {CORE_VERSION} at elekloader {build.ELEK_REV[:7]}: {s['total']} "
              f"({s['core_sites']} core sites)")
        for m, n in sorted(s["by_mod"].items(), key=lambda x: (-x[1], x[0])):
            print(f"  {n:3d}  {m}")
        print("no overlap: " + (", ".join(s["clean"]) or "none"))
    return 1 if args.expect is not None and s["total"] != args.expect else 0


if __name__ == "__main__":
    sys.exit(main())
