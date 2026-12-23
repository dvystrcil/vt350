#!/usr/bin/env bash
# partchain.sh with this computer's FreeCAD and this checkout's printer (settings.sh). The script itself, and its --help:
# platform/freecad-workbench/partchain.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; source "$HERE/settings.sh"
exec "$HERE/../freecad-workbench/partchain.sh" "$@"
