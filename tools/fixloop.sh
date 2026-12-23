#!/bin/bash
# tools/fixloop.sh [-j N] [--no-build] TAG TEST... - the small-fix loop: build, verify, the base, the named tests in
# parallel (SUITE:T1,T2 or SUITE), one summary line. See tools/fixloop.py (the steps, the emulator pool, the files).
cd "$(dirname "$0")/.." || exit 1
py=.venv/bin/python; [ -x "$py" ] || py=python3
exec "$py" tools/fixloop.py "$@"
