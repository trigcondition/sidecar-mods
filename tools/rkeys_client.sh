#!/bin/bash
# tools/rkeys_client.sh ANALOGHEALTH DEST - a client folder for mod 0031-remote-keys (OS 1.74) made of analoghealth's
# own client, unmodified: DEST/tools/ is a copy of ANALOGHEALTH/tools/*.py (its keymap.py takes the Rytm as OS 1.74,
# which 0031's CAPABILITIES names), DEST/keys-*.def and DEST/a4/ are analoghealth's, and DEST/mod.json holds the two
# addresses analogusb.py's `watch` (PanelWatch) reads from "its" mod.json, written from this tree's re/symbols.toml
# (panel_key_state, panel_key_table_ptr: 1.74's in tools/ostarget.py's port, where 0031 is built); everything else
# the client does needs no address.
#   DEST/tools/analogusb.py --port tcp:127.0.0.1:7321 cfw     (an emulator; or --port "Analog Rytm" for a unit)
# Nothing of analoghealth's is run here.
set -euo pipefail
AH=${1:?usage: rkeys_client.sh ANALOGHEALTH DEST}; DEST=${2:?usage: rkeys_client.sh ANALOGHEALTH DEST}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
# 0031 is built for OS 1.74 only: the 1.73 source tree's re/symbols.toml would give the client 1.73's KEY_TABLE
grep -q '^target *= *"OS1.74"' "$ROOT/re/symbols.toml" || { echo "rkeys_client.sh: 0031 is for OS 1.74 only; run it in tools/ostarget.py's port (build/os/1.74), not in the 1.73 tree"; exit 1; }
[ -f "$AH/tools/analogusb.py" ] && [ -f "$AH/keys-ar2.def" ] || { echo "$AH is not an analoghealth checkout"; exit 1; }
mkdir -p "$DEST/tools" "$DEST/a4"
cp "$AH"/tools/*.py "$DEST/tools/"
cp "$AH"/keys-ar2.def "$AH"/keys-a4.def "$DEST/"
cp "$AH"/a4/mod.json "$DEST/a4/"
python3 - "$ROOT/re/symbols.toml" "$DEST/mod.json" <<'PY'
import json, sys, tomllib
syms = tomllib.load(open(sys.argv[1], "rb"))
os_ver = syms["meta"]["target"].removeprefix("OS")
key = {n: syms["data"][n]["addr"] for n in ("panel_key_state", "panel_key_table_ptr")}
json.dump({"id": "rytm-mods-0031-remote-keys",
           "title": f"rytm-mods 0031 remote keys (analoghealth protocol), Analog Rytm MKII OS {os_ver}",
           "description": "Not an elekloader manifest: the two addresses analoghealth's client (tools/analogusb.py "
                          "PanelWatch, `watch`) reads from its checkout's mod.json, written by tools/rkeys_client.sh "
                          "from re/symbols.toml (panel_key_state, panel_key_table_ptr).",
           "device": "analog-rytm-mk2", "os": os_ver, "cflags": [],
           "defsym": {"KEY_STATE": f"0x{key['panel_key_state']:08x}",
                      "KEY_TABLE": f"0x{key['panel_key_table_ptr']:08x}"}},
          open(sys.argv[2], "w"), indent=1)
PY
cmp -s "$AH/keys-ar2.def" "$ROOT/mods/0031-remote-keys/ah/keys-ar2.def" || echo "note: $AH/keys-ar2.def differs from the firmware's (mods/0031-remote-keys/ah)"
echo "client in $DEST (analoghealth $(git -C "$AH" rev-parse --short HEAD 2>/dev/null || echo '?'))"
echo "note: 0031 (DEV BUILD) has no STATS figures: \`stats\` prints zeros (CPU, heap, renders), not readings (flags 0x10, no valid bit)"
