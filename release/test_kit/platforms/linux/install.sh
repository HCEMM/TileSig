#!/bin/sh
set -eu
KIT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
if command -v python3.12 >/dev/null 2>&1; then
    exec python3.12 "$KIT_ROOT/install.py" "$@"
fi
exec python3 "$KIT_ROOT/install.py" "$@"
