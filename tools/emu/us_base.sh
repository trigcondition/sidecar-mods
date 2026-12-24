#!/bin/bash
# tools/emu/us_base.sh TAG - the emulator base for the user-slot tests (tools/emu/us_emu.py): cold boot
# build/Analog-Rytm_MKII_OS<os>_<TAG>.syx (the tree's OS: 1.73, or a port's) in rytm-emu on a fresh card, the startup dialogs answered
# (YES, NO, NO, NO as rytm-emu's tools/looper_base.sh does), then USB CONFIG = OVERBRIDGE and TRANSPORT
# SEND on (GLOBAL > MIDI CONFIG > SYNC), only what is off switched on (its YES toggles), as looper_base.sh
# reads them. Writes, in rytm-emu (all git-ignored there; firmware-derived, never committed):
#   fw/AR173_us_<TAG>.syx          the firmware (a copy)
#   sections/us_<TAG>.img          the card (a copy of sections/led.img, as looper_base.sh starts from)
#   sections/us_<TAG>.snap         the state after the boot and the settings
#   sections/us_<TAG>.json         {"clock": the snapshot's clock in M instructions}
# and in this checkout build/emu/<TAG>/: the build's manifest and its 0021 / 0023 objects (us_emu.py's symbols).
# RYTM_EMU: rytm-emu's checkout (default ../rytm-emu). US_BASE_DIRTY=1: the cold boot over junk in the DDR buffers
# (see below). US_BASE_TICK=1: the base at the UI tick, not at the fixed instruction count (see below).
set -eo pipefail
TAG=${1:?usage: us_base.sh TAG}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
EMU=${RYTM_EMU:-../rytm-emu}
SYX=$(ls "$ROOT"/build/Analog-Rytm_MKII_OS*_"$TAG".syx 2>/dev/null | head -1)
SYX=${SYX:-$ROOT/build/Analog-Rytm_MKII_OS1.73_$TAG.syx}
[ -f "$SYX" ] || { echo "no $SYX: build it first (tools/build.py --tag $TAG ...)"; exit 1; }
# the objects us_emu.py reads symbols from and the manifest (params): build/obj holds the last build's, so this runs
# right after building TAG; they are copied next to the tests' screens (build/emu/TAG, git-ignored)
python3 - "$ROOT" "$TAG" <<'PY'
import hashlib, json, sys
root, tag = sys.argv[1:]
m = json.load(open(f"{root}/build/manifest_{tag}.json"))
syx = open(f"{root}/build/{m['syx']}", "rb").read()
if hashlib.sha256(syx).hexdigest() != m["syx_sha256"]:
    sys.exit(f"build/manifest_{tag}.json is not the .syx's: build {tag} again")
PY
LAST=$(ls -t "$ROOT"/build/manifest_*.json | head -1)
[ "$LAST" = "$ROOT/build/manifest_$TAG.json" ] || { echo "build/obj is $(basename "$LAST")'s, not $TAG's: build $TAG again first"; exit 1; }
mkdir -p "$ROOT/build/emu/$TAG"
cp "$ROOT/build/manifest_$TAG.json" "$ROOT/build/emu/$TAG/manifest.json"
# an area mod's: its object as linked in the area (build.py), so the suites' symbols are run addresses
for m in 0021-ext 0023-teensy-drive; do
  f="$ROOT/build/obj/$m.area.elf"; [ -f "$f" ] || f="$ROOT/build/obj/$m.elf"
  cp "$f" "$ROOT/build/emu/$TAG/$m.elf"
done
cd "$EMU"
FW=fw/AR173_us_$TAG.syx CARD=sections/us_$TAG.img SNAP=sections/us_$TAG.snap
cp "$SYX" "$FW"
cp -c sections/led.img "$CARD"   # an APFS clone, not a 906 MB copy
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
# dtboot RUN...: run dtboot, show its saved/FAULT lines, abort on a FAULT or a failed run
dtboot() {
  ./target/release/dtboot "$@" > "$TMP/log" 2>&1 || { tail -20 "$TMP/log"; echo "dtboot failed"; exit 1; }
  grep -E "saved|FAULT" "$TMP/log" || true
  if grep -q FAULT "$TMP/log"; then echo "FAULT in dtboot"; exit 1; fi
}
# US_BASE_DIRTY=1: the cold boot runs over junk in every DDR buffer claim of the build (tools/emu/ram_emu.py --pokes: the
# registry's [[buffer]] claims, filled before the first instruction), as the DDR is at power-on: a base to run the suites on
DIRTY=()
[ -n "$US_BASE_DIRTY" ] && read -ra DIRTY <<< "$(python3 "$ROOT/tools/emu/ram_emu.py" --pokes "$TAG")"
dtboot "$FW" --instr 4400M --every 4400M --card "$CARD" \
  --press YES@2600M --press NO@3000M --press NO@3400M --press NO@3800M --save "$TMP/cold.snap" "${DIRTY[@]}"
[ -f "$TMP/cold.snap" ] || { echo "no cold-boot snapshot"; exit 1; }
byte() { DTEMU_FW="$FW" ./target/release/dtpeek "$TMP/cold.snap" mem $1 1 | sed -n 's/^[0-9a-f]*: \([0-9a-f]*\).*/\1/p'; }
TS=$(byte 407c2d32); USB=$(byte 405c8e4c)
echo "after the cold boot: transport send $TS, usb config $USB"
yes_if_off() { [ "$1" = "01" ] || echo YES; }
# rytm-emu tools/looper_base.sh's walk: GLOBAL > MIDI CONFIG > SYNC (clock send left as it is), then USB CONFIG
KEYS="GLOBAL DOWN DOWN DOWN YES YES DOWN DOWN DOWN $(yes_if_off $TS) NO NO"
KEYS="$KEYS DOWN DOWN DOWN DOWN YES DOWN YES $(yes_if_off $USB) NO NO NO"
P=(); t=4500
for k in $KEYS; do
  P+=(--press "$k@${t}M"); t=$((t+100))
done
END=$((t+600+${US_BASE_SHIFT:-0}))   # US_BASE_SHIFT=N: N M instructions later (a test of the tick alignment below)
dtboot "$FW" --load "$TMP/cold.snap" --card "$CARD" --instr $((END-4400))M --every 100000M --save "$TMP/end.snap" "${P[@]}"
[ -f "$TMP/end.snap" ] || { echo "no snapshot after the settings"; exit 1; }
# The base is taken at a fixed instruction count, ${END}M, wherever the UI tick is. US_BASE_TICK=1 (opt-in): at a fixed
# phase of the UI task instead: at the entry of its next tick (core-ar2's ev_tick site, the stock UI loop's call; every
# 50 ms), then on to the next whole M instructions (under 5 ms: a tenth of a tick), so the clock stays a whole number of
# M: the suites compare the emulator's status lines (at whole M) with it, and a fractional clock broke those windows (rui
# frame). The fixed count lets a build that changes the boot's timing (the idle sample skip) move the tick against every
# test's key and knob times, and tests with no margin for that failed on one build's base and passed on the next (ms
# padword, pm morph_timeout, sfu ext, rui pass, md's knob checks, us old16, sq fillqueue / mode, sp prints; on 2026-12-12
# the fxo, sw, fxin, fxg and pj tests of a build whose tick fell just after a request instead of just before). The aligned
# base does not cure that: it was the default for one day (2026-12-13) and on dsp2 it is one tick (10 M) later than the
# fixed base at the same UI-tick phase (both 0.03 M after a tick entry), and md (6 checks), us old16 / smpoff, sfu xpages,
# cu fm, fxg and fxo knob failed on it and pass on the fixed one: what those tests hit is stock's slower cadences (the
# panel's knob accumulator, the live kit's commit), which the UI tick does not pin (notes: dsp-phase). Such a test is
# made phase-independent (measure from the event it is about, as fxo knob), not the base. US_BASE_FIXED=1 is still
# accepted (the default; it wins over US_BASE_TICK).
clock_of() { python3 - "$TMP/log" <<'PY'
import re, sys
t = open(sys.argv[1]).read()
c = int(re.search(r"restored .* at clock (\d+)", t).group(1)) + int(re.search(r"(\d+) instructions \(", t).group(1))
print(c)
PY
}
if [ -z "$US_BASE_TICK" ] || [ -n "$US_BASE_FIXED" ]; then
  cp "$TMP/end.snap" "$SNAP"
  echo "{\"clock\": $END}" > sections/us_$TAG.json
  echo "base: $EMU/$SNAP at ${END}M"
else
  TICK=0x400a2bee
  dtboot "$FW" --load "$TMP/end.snap" --card "$CARD" --instr 40M --every 100000M --break ${TICK#0x} --save "$TMP/tick.snap"
  grep -q "BREAK at" "$TMP/log" || { echo "no UI tick within 40M of ${END}M"; exit 1; }
  C=$(clock_of)
  PAD=$(( (1000000 - C % 1000000) % 1000000 ))
  dtboot "$FW" --load "$TMP/tick.snap" --card "$CARD" --instr $((PAD > 0 ? PAD : 1000000)) --every 100000M --save "$SNAP"
  [ -f "$SNAP" ] || { echo "no $SNAP"; exit 1; }
  C2=$(clock_of)
  python3 -c "print('{\"clock\": %d, \"tick\": %d}' % ($C2 // 1000000, $C))" > sections/us_$TAG.json
  echo "base: $EMU/$SNAP at $((C2 / 1000000))M (the UI tick entered at instruction $C)"
fi
