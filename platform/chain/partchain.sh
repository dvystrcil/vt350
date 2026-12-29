#!/usr/bin/env bash
# partchain.sh with this computer's FreeCAD and this checkout's printer (settings.sh). The script itself, and its --help:
# partchain.sh in Print Preflight (fc-print-preflight; ../freecad/preflight.py finds it)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; source "$HERE/settings.sh"
PP="$(python3 "$HERE/../freecad/preflight.py")"; exec "$PP/partchain.sh" "$@"
