#!/usr/bin/env python3
"""tools/icl_table.py - 0026's I-cache half-lock table (mods/0026-remote-ui/design.md "icl"): re/os/<os>.toml
[icache_lock], checked, and written as build/icl_table.inc for 0026's lock routine.

    tools/icl_table.py check [OS]     the checks on OS's tables (default: the tree's OS); exit 1 on a refusal

The MCF54418's instruction cache is 8 KB: 128 sets of 4 ways, 16-byte lines. With CACR[IHLCK] set, ways 0 and 1 keep
what is in them; the lock routine fills them by INTOUCH, at most 2 lines a set (a third lands in way 2 and is not
locked). The table is a per-OS list of stock addresses (no core or mod line: no build moves it). Checks:
- every line 16-aligned and inside the stock MAIN OS (BASE .. BASE + mainos_size);
- no line twice, at most 2 lines in a set ((address >> 4) & 127), at most 256 lines;
- no line holding code that is written while the OS runs ([icache_lock] written: symbols of the tree's
  re/symbols.toml with a size): a locked line keeps the bytes it was filled with for good.
An OS without [icache_lock] has no table: the include says so (icl_n 0) and 0026 refuses the lock.
A second table, [icache_lock] lines1 (the host's choice: 5A 01 64 1 1), gets the same checks and its own include,
icl_table1.inc (icl_n1, then its lines; icl_n1 0 when the OS has none: 0026 then refuses table 1).

The include (build.py writes it with os_minor.inc; build.py copies it beside a source that names it):
        .equ    icl_os, 74          | the table's OS (its minor version), 0: none
        .equ    icl_n, 256          | lines
        .long   0x........          | x icl_n, the table, in the file's order
"""
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ostarget   # noqa: E402

ROOT = ostarget.ROOT
BASE = ostarget.BASE
SETS = 128          # 8 KB / (4 ways x 16 bytes)
LOCKED_WAYS = 2
LINE = 16


def load(os_ver: str, root=ROOT) -> dict | None:
    return ostarget.load(os_ver, root).get("icache_lock")


def symbol_addr(name: str, root=ROOT) -> int | None:
    """a main-OS symbol's address in the tree's re/symbols.toml (fn or data)"""
    with open(root / "re" / "symbols.toml", "rb") as f:
        syms = tomllib.load(f)
    for kind in ("fn", "data"):
        e = syms.get(kind, {}).get(name)
        if e is not None:
            return e["addr"]
    return None


def problems(os_ver: str, root=ROOT, tab: dict | None = None) -> list[str]:
    """the tables' refusals ([] = good; no table = good: nothing to lock); a second table (lines1) gets the same checks,
    its refusals prefixed "lines1:" """
    tab = load(os_ver, root) if tab is None else tab
    if tab is None:
        return []
    out = table_problems(os_ver, tab.get("lines", []), tab, root)
    if "lines1" in tab:
        out += ["lines1: " + x for x in table_problems(os_ver, tab["lines1"], tab, root)]
    return out


def table_problems(os_ver: str, lines: list, tab: dict, root=ROOT) -> list[str]:
    """one table's refusals: lines against the OS's image and tab's written sites"""
    meta = ostarget.load(os_ver, root)["meta"]
    end = BASE + meta["mainos_size"]
    out = []
    if not lines:
        out.append("[icache_lock] lines is empty")
    if len(lines) > SETS * LOCKED_WAYS:
        out.append(f"{len(lines)} lines: at most {SETS * LOCKED_WAYS} (2 ways of 128 sets)")
    seen, per_set = set(), {}
    for a in lines:
        if not isinstance(a, int):
            out.append(f"{a!r}: not an address")
            continue
        if a % LINE:
            out.append(f"0x{a:08x}: not 16-aligned (a line's address)")
        if not (BASE <= a and a + LINE <= end):
            out.append(f"0x{a:08x}: outside the stock MAIN OS (0x{BASE:08x}..0x{end:08x})")
        if a in seen:
            out.append(f"0x{a:08x}: twice")
        seen.add(a)
        per_set.setdefault(a >> 4 & (SETS - 1), []).append(a)
    for s, v in sorted(per_set.items()):
        if len(v) > LOCKED_WAYS:
            out.append(f"set {s}: {len(v)} lines ({', '.join(f'0x{x:08x}' for x in v)}): a third is not locked")
    for w in tab.get("written", []):
        a = symbol_addr(w["symbol"], root)
        if a is None:
            out.append(f"written: {w['symbol']} is not in re/symbols.toml")
            continue
        a = ostarget.address_in(os_ver, a, root)   # (the tree's symbols as os_ver's image has them)
        for x in lines:
            if isinstance(x, int) and x < a + w["size"] and a < x + LINE:
                out.append(f"0x{x:08x}: holds {w['symbol']} (0x{a:08x}, {w['size']} B), written at run time: the locked "
                           f"line would keep the old bytes")
    return out


def emit(os_ver: str, out_path: Path, root=ROOT) -> int:
    """build/icl_table.inc for os_ver and, beside it, icl_table1.inc (the second table: icl_n1 and its lines; 0 lines
    when the OS has none); refuses a table with problems; returns table 0's number of lines"""
    bad = problems(os_ver, root)
    if bad:
        raise SystemExit("re/os/%s.toml [icache_lock] refused:\n  " % os_ver + "\n  ".join(bad))
    tab = load(os_ver, root)
    lines = tab["lines"] if tab else []
    lines1 = tab.get("lines1", []) if tab else []
    minor = int(os_ver.rsplit(".", 1)[1]) if tab else 0
    head = f"| Generated by tools/icl_table.py from re/os/{os_ver}.toml [icache_lock] - do not edit."
    body = [head, f"        .equ    icl_os, {minor}", f"        .equ    icl_n, {len(lines)}"]
    body += [f"        .long   0x{a:08x}" for a in lines]
    body1 = [head + " Table 1 (lines1).", f"        .equ    icl_n1, {len(lines1)}"]
    body1 += [f"        .long   0x{a:08x}" for a in lines1]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(body) + "\n")
    out_path.with_name("icl_table1.inc").write_text("\n".join(body1) + "\n")
    return len(lines)


def main(argv):
    if len(argv) < 1 or argv[0] != "check":
        print(__doc__.split("\n\n")[1])
        return 2
    os_ver = argv[1] if len(argv) > 1 else ostarget.tree_os()
    tab = load(os_ver)
    bad = problems(os_ver)
    for b in bad:
        print("REFUSED:", b)
    for key in ("lines", "lines1"):
        if tab and key in tab or key == "lines":
            ls = tab[key] if tab else []
            sets = len({a >> 4 & (SETS - 1) for a in ls})
            print(f"icl table {os_ver} {key}: {len(ls)} lines in {sets} sets")
    print(f"icl tables {os_ver}: {'REFUSED' if bad else 'ok'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
