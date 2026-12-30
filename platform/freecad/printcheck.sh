#!/usr/bin/env bash
# printcheck.sh with this computer's FreeCAD and this checkout's printer (settings.sh). The script itself, and its --help:
# printcheck.sh in Print Preflight (fc-print-preflight; preflight.py finds it)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; source "$HERE/../chain/settings.sh"
PP="$(python3 "$HERE/preflight.py")"; exec "$PP/printcheck.sh" "$@"
