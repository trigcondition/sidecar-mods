#!/usr/bin/env python3
"""tools/cacr_sites.py - the build guard on the cache control in a built image (mods/0026-remote-ui/design.md "icl: the
I-cache half lock"): every MOVEC to CACR, INTOUCH and CPUSHL dc / ic / bc in the image, against an allow-list.

The half lock (CACR[IHLCK]) is applied once, from the UI task, on the host's request; CACR is write-only, so nothing
on the Rytm can see that someone switched the lock off or emptied it later. What keeps it is that nothing else writes
CACR after boot, and nothing runs `cpushl ic` / `cpushl bc` or INTOUCH: this guard keeps that list closed. A new word
fails the build until it is looked at and listed.

    tools/cacr_sites.py TAG          the check on build/manifest_TAG.json's build (exit 1 on a word not listed)
    tools/cacr_sites.py --stock OS   the stock image's hits by kind (maintainers: what re/os/OS.toml [cacr_sites] lists)

Where it looks, and how:
- the stock part of the patched MAIN OS (BASE .. BASE + the stock size; our cave stubs, detour jumps and patches are
  in there too): every even address, as a word (MOVEC Rn,CACR = 4E7B x002; INTOUCH F428+n, CPUSHL dc / ic / bc
  F468 / F4A8 / F4E8+n). Stock's own hits are listed by address per OS in re/os/OS.toml [cacr_sites], most of them a
  word of another instruction or data (opcode classes and addresses only; nothing of stock is read further).
- core-ar2 (core.o: .boot, .run) and each area or cave mod (its relocatable object): the instructions objdump finds
  there, allowed by owner, symbol and kind with an exact count in registry/cacr_sites.toml ([[allow]]; fewer found
  than listed fails too: a listed instruction objdump no longer sees may be one it now misreads). An opcode word is
  never relocated, so the relocatable objects show every real instruction. Beside it, a raw scan of the same
  sections (every even offset, as for stock, the relocated fields masked: their final values depend on the layout):
  each hit must be an instruction objdump found there, or a word registry/cacr_sites.toml [[operand]] lists (an
  operand or data word, by owner, symbol, kind and exact count, per OS where it is a stock address). objdump reads
  data in a text section as code and can start an instruction late after it, so without the raw scan a real
  instruction right after data could pass as an operand.
The rest of the patched MAIN OS (the elemods' copy that the core's boot code moves to the area) is the same bytes.
"""
import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ostarget   # noqa: E402

ROOT = ostarget.ROOT
BASE = ostarget.BASE
KINDS = {0xF428: "intouch", 0xF468: "cpushl dc", 0xF4A8: "cpushl ic", 0xF4E8: "cpushl bc"}
TOML_KEY = {"movec cacr": "movec_cacr", "intouch": "intouch", "cpushl dc": "cpushl_dc", "cpushl ic": "cpushl_ic",
            "cpushl bc": "cpushl_bc"}
# printed with the refusals: the counts are exact on purpose (a compiler change in a listed function fails here too)
UPDATE = ("to accept a change on purpose: disassemble each word named above (m68k-elf-objdump -d on the object) and "
          "make sure it is no new cache control; then set registry/cacr_sites.toml's count to what was found ([[allow]] "
          "an instruction, [[operand]] an operand or data word, per os where it is a stock address; stock's own: re/os/"
          "OS.toml [cacr_sites], tools/cacr_sites.py --stock OS) in the commit that changed it")


def word_kind(b: bytes, i: int):
    """the kind of the word at b[i] (the same rule for stock and for ours), or None"""
    w = b[i] << 8 | b[i + 1]
    if w == 0x4E7B and i + 3 < len(b) and (b[i + 2] << 8 | b[i + 3]) & 0x0FFF == 0x002:
        return "movec cacr"
    return KINDS.get(w & 0xFFF8)


def scan_words(data: bytes, base: int, end: int | None = None) -> list[tuple[int, str]]:
    """every even address of data (loaded at base, up to end) whose word is one of the kinds"""
    n = len(data) if end is None else min(len(data), end - base)
    out = []
    for i in range(0, n - 1, 2):
        k = word_kind(data, i)
        if k:
            out.append((base + i, k))
    return out


INSN = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4}\s)+\s*(movec\s+%[ad]\d,%cacr|cpushl\s+(nc|dc|ic|bc),)")
LABEL = re.compile(r"^([0-9a-f]+) <([^>]+)>:")
SECTION = re.compile(r"^Disassembly of section (\S+):")


def disasm(elf: Path) -> tuple[list[tuple[str, int, str, str, int]], dict[str, list[tuple[int, str]]]]:
    """objdump -d of elf -> (the cache-control instructions: (section, address, kind, the symbol before it, offset),
    {section: [(address, symbol)] the symbols in address order})"""
    out, syms, sec, sym, at = [], {}, "?", "?", 0
    for line in subprocess.run(["m68k-elf-objdump", "-d", str(elf)], capture_output=True, text=True,
                               check=True).stdout.splitlines():
        m = SECTION.match(line)
        if m:
            sec, sym, at = m.group(1), "?", 0
            continue
        m = LABEL.match(line)
        if m:
            at, sym = int(m.group(1), 16), m.group(2)
            syms.setdefault(sec, []).append((at, sym))
            continue
        m = INSN.match(line)
        if m:
            a = int(m.group(1), 16)
            t = m.group(2)
            # (objdump calls INTOUCH `cpushl nc`: its cache field 00)
            kind = "movec cacr" if t.startswith("movec") else "intouch" if m.group(3) == "nc" else "cpushl " + m.group(3)
            out.append((sec, a, kind, sym, a - at))
    return out, syms


def instructions(elf: Path) -> list[tuple[int, str, str, int]]:
    """the real cache-control instructions objdump finds in elf: (address, kind, the symbol before it, offset)"""
    return [(a, kind, sym, off) for _sec, a, kind, sym, off in disasm(elf)[0]]


RELOC_SIZE = {1: 4, 2: 2, 3: 1, 4: 4, 5: 2, 6: 1}   # R_68K_32, 16, 8, PC32, PC16, PC8


def sections(elf: Path) -> dict[str, tuple[int, bytes]]:
    """a relocatable (or linked) ELF32 big-endian object's allocated sections with contents -> {name: (address, bytes)},
    each relocated field (its RELA entries) zeroed: what it holds is not known until the link"""
    import struct
    d = elf.read_bytes()
    if d[:4] != b"\x7fELF" or d[4] != 1 or d[5] != 2:
        raise SystemExit(f"cacr sites: {elf} is not an ELF32 big-endian object")
    shoff, = struct.unpack_from(">I", d, 32)
    shentsize, shnum, shstrndx = struct.unpack_from(">HHH", d, 46)
    sh = [struct.unpack_from(">IIIIIIIIII", d, shoff + i * shentsize) for i in range(shnum)]
    strtab = sh[shstrndx]
    name = lambda off: d[strtab[4] + off:d.index(b"\0", strtab[4] + off)].decode()   # noqa: E731
    out = {}
    for i, h in enumerate(sh):
        if h[1] == 1 and h[2] & 2:   # SHT_PROGBITS, SHF_ALLOC
            out[i] = [name(h[0]), h[3], bytearray(d[h[4]:h[4] + h[5]])]
    for h in sh:
        if h[1] == 4 and h[7] in out:   # SHT_RELA for one of them
            b = out[h[7]][2]
            for k in range(h[5] // 12):
                off, info, _add = struct.unpack_from(">IIi", d, h[4] + 12 * k)
                n = RELOC_SIZE.get(info & 0xff, 4)
                b[off:off + n] = bytes(n)
    return {nm: (a, bytes(b)) for nm, a, b in out.values()}


def operands_allowed(os_ver: str, root=ROOT) -> dict[tuple[str, str, str], int]:
    """registry/cacr_sites.toml [[operand]]: (owner, symbol, kind) -> count, the entries for os_ver or for any OS"""
    with open(root / "registry" / "cacr_sites.toml", "rb") as f:
        doc = tomllib.load(f)
    out: dict[tuple[str, str, str], int] = {}
    for a in doc.get("operand", []):
        if a.get("os", os_ver) == os_ver:
            k = (a["owner"], a["symbol"], a["kind"])
            out[k] = out.get(k, 0) + a["count"]
    return out


def stock_allowed(os_ver: str, root=ROOT) -> dict[int, str] | None:
    """re/os/OS.toml [cacr_sites]: address -> kind; None when the OS has no list"""
    doc = ostarget.load(os_ver, root).get("cacr_sites")
    if doc is None:
        return None
    out = {}
    for kind, key in TOML_KEY.items():
        for a in doc.get(key, []):
            out[a] = kind
    return out


def allowed(root=ROOT) -> dict[tuple[str, str, str], int]:
    """registry/cacr_sites.toml: (owner, symbol, kind) -> count"""
    with open(root / "registry" / "cacr_sites.toml", "rb") as f:
        doc = tomllib.load(f)
    return {(a["owner"], a["symbol"], a["kind"]): a["count"] for a in doc.get("allow", [])}


# Our CACR writers that run at boot, before any host can ask for the lock (registry/cacr_sites.toml says when each one
# runs, in its comment; the file has no field for it, so the list is here and each name must be an [[allow]] "movec
# cacr" entry of the registry too). The emulator's staleup-boot check lets a boot CACR write come from stock's start-up
# or from one of these and nothing else: the lock routine's own writes (icl_w1, icl_w2, icl_si) are not on it.
# (owner, symbol, the function's length in bytes: the MOVEC sits inside it, not at the symbol; lf2_inv is 22 bytes)
BOOT_WRITERS = (("0026-remote-ui", "lf2_inv", 22),)


def boot_writers(root=ROOT) -> dict[str, tuple[int, int]]:
    """BOOT_WRITERS' symbols that the registry lists as "movec cacr" -> (the registry's count, the function's length)"""
    reg = allowed(root)
    return {sym: (reg[(own, sym, "movec cacr")], n) for own, sym, n in BOOT_WRITERS if (own, sym, "movec cacr") in reg}


def boot_cacr_ok(writes, stock, boot, value) -> bool:
    """writes [(CACR value, pc)] of a boot: every one is at a stock start-up site, or inside a function of boot
    {(first pc, end pc): count} (boot_writers' symbols at their addresses) with exactly `value` (the instruction cache
    invalidated, nothing locked), no function written more often than its count; at least one write"""
    seen: dict[tuple[int, int], int] = {}
    for v, pc in writes:
        if pc in stock:
            continue
        fn = next((r for r in boot if r[0] <= pc < r[1]), None)
        if fn is None or v != value:
            return False
        seen[fn] = seen.get(fn, 0) + 1
        if seen[fn] > boot[fn]:
            return False
    return bool(writes)


JUMPS = (0x4EF9, 0x4EB9)   # jmp / jsr (xxx).l: a detour's or a core site's jump into the area


def check(mainos: bytes, stock: bytes, os_ver: str, elfs: dict[str, list[Path]], stubs=(), root=ROOT):
    """-> (refusals, notes). mainos: the patched MAIN OS (loaded at BASE); stock: the stock MAIN OS (its length is the
    part compared); elfs: owner -> its objects ("core", an area mod, a cave mod); stubs: (lo, hi) of our cave stubs in
    the stock part (their objects are in elfs: their words are not taken raw)."""
    bad, notes = [], []
    st = stock_allowed(os_ver, root)
    if st is None:
        return [f"re/os/{os_ver}.toml has no [cacr_sites]: list the stock image's hits (tools/cacr_sites.py --stock "
                f"{os_ver}) after looking at each"], notes
    seen = {}
    for a, k in scan_words(mainos, BASE, BASE + len(stock)):
        o = a - BASE
        if any(lo <= a < hi for lo, hi in stubs):
            continue
        if mainos[o:o + 4] != stock[o:o + 4] or mainos[o - 2:o] != stock[o - 2:o]:
            # a word the build wrote: the operand of one of its jumps (detour, core site) is an address, not code
            w2, w4 = (int.from_bytes(mainos[o - d:o - d + 2], "big") for d in (2, 4))
            if w2 in JUMPS or w4 in JUMPS:
                notes.append(f"0x{a:08x}: a {k} word in the address of a jump the build wrote (an operand)")
                continue
        seen[a] = k
    for a, k in sorted(seen.items()):
        if st.get(a) != k:
            bad.append(f"0x{a:08x} {k} in the MAIN OS: not stock's (re/os/{os_ver}.toml [cacr_sites]); a patch of "
                       f"ours writes cache control, or the OS changed")
    for a, k in sorted(st.items()):
        if seen.get(a) != k:
            notes.append(f"0x{a:08x} {k}: listed for stock, not in this image (a patch over it)")
    ok, oper = allowed(root), operands_allowed(os_ver, root)
    got: dict[tuple[str, str, str], list[int]] = {}
    raw: dict[tuple[str, str, str], list[int]] = {}
    for owner, files in sorted(elfs.items()):
        for f in files:
            ins, syms = disasm(f)
            found = set()
            for sec, a, kind, sym, off in ins:
                got.setdefault((owner, sym, kind), []).append(a)
                found.add((sec, a, kind))
            # the raw scan: a hit objdump did not find as an instruction is an operand or data word (or an instruction
            # objdump read wrongly): only a listed one passes
            for sec, (base, data) in sections(f).items():
                for a, kind in scan_words(data, base):
                    if (sec, a, kind) in found:
                        continue
                    before = [s for at, s in syms.get(sec, []) if at <= a]
                    raw.setdefault((owner, before[-1] if before else "?", kind), []).append(a)
    for key, addrs in sorted(got.items()):
        n = ok.get(key, 0)
        if len(addrs) > n:
            bad.append(f"{key[0]}: {len(addrs)} x {key[2]} in {key[1]} ({', '.join(f'0x{a:x}' for a in addrs)}), "
                       f"{n} allowed (registry/cacr_sites.toml)")
    for key, n in sorted(ok.items()):
        if key[0] in elfs and len(got.get(key, [])) < n:
            bad.append(f"{key[0]}: {key[2]} in {key[1]}: {len(got.get(key, []))} found, {n} listed (registry/"
                       f"cacr_sites.toml; objdump may read it wrongly now)")
    for key, addrs in sorted(raw.items()):
        if len(addrs) != oper.get(key, 0):
            bad.append(f"{key[0]}: {len(addrs)} x a {key[2]} word in {key[1]} that is no instruction objdump found "
                       f"({', '.join(f'+0x{a:x}' for a in addrs)}), {oper.get(key, 0)} listed as operand or data "
                       f"(registry/cacr_sites.toml [[operand]], os {os_ver})")
    for key, n in sorted(oper.items()):
        if key[0] in elfs and key not in raw:
            bad.append(f"{key[0]}: 0 x a {key[2]} word in {key[1]}, {n} listed as operand or data (registry/"
                       f"cacr_sites.toml [[operand]], os {os_ver})")
    return bad, notes


def build_elfs(build: Path, tag: str, man: dict) -> tuple[dict[str, list[Path]], list[tuple[int, int]]]:
    """the relocatable objects of a build: core-ar2's core.o, each area and cave mod's build/obj/<id>.elf; and the cave
    stubs' ranges"""
    out: dict[str, list[Path]] = {}
    stubs = []
    for a in man.get("mods", []):
        stubs.append((a["stub_addr"], a["stub_addr"] + a["stub_size"]))
        out.setdefault(a["mod"], [build / "obj" / f"{a['mod']}.elf"])
    el = man.get("elek")
    if not el:
        return out, stubs
    core_o = build / "elek" / tag / "core" / "core.work" / "core.o"
    if not core_o.exists():
        raise SystemExit(f"cacr sites: no {core_o} (a prebuilt core is not scanned): nothing would see a core's CACR "
                         f"write")
    out["core"] = [core_o]
    for mid in el.get("mods", []):
        out[mid] = [build / "obj" / f"{mid}.elf"]
    return out, stubs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("tag", nargs="?")
    ap.add_argument("--stock", metavar="OS")
    a = ap.parse_args()
    if a.stock:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        data = ostarget.extract_mainos(ROOT / "stock" / ostarget.info(a.stock)["stock"])
        by: dict[str, list[int]] = {}
        for addr, k in scan_words(data, BASE):
            by.setdefault(TOML_KEY[k], []).append(addr)
        for key in TOML_KEY.values():
            v = by.get(key, [])
            print(f"{key} = [" + ", ".join(f"0x{x:08x}" for x in v) + f"]   # {len(v)}")
        return 0
    if not a.tag:
        ap.error("TAG or --stock OS")
    build = ROOT / "build"
    man = json.loads((build / f"manifest_{a.tag}.json").read_text())
    mainos = (build / f"mainos_{a.tag}.bin").read_bytes()
    os_ver = ostarget.tree_os()
    elfs, stubs = build_elfs(build, a.tag, man)
    bad, notes = check(mainos, (build / "stock_mainos.bin").read_bytes(), os_ver, elfs, stubs)
    for n in notes:
        print("note:", n)
    for b in bad:
        print("REFUSED:", b)
    if bad:
        print(UPDATE)
    print(f"cacr sites {a.tag}: {'REFUSED' if bad else 'ok'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
