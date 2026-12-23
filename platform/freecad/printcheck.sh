#!/usr/bin/env bash
# printcheck.sh with this computer's FreeCAD and this checkout's printer (settings.sh). The script itself, and its --help:
# platform/freecad-workbench/printcheck.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; source "$HERE/../chain/settings.sh"
exec "$HERE/../freecad-workbench/printcheck.sh" "$@"
