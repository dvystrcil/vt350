# This computer's settings for the print chain, for partchain.sh and printcheck.sh in platform/ (they source it). The chain itself,
# in platform/freecad-workbench/, has no defaults of its own.
# FreeCAD: FREECAD_APPIMAGE, else the values file's "freecad_appimage" (../freecad/batchvalues.py). The printer: PRINT_PROFILE,
# else this checkout's cad/data/print-profile.json. HEAVY_RUN: the heavy-job queue, when it exists.
_P="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FREECAD_APPIMAGE="$(cd "$_P/freecad" && python3 -c 'import batchvalues; print(batchvalues.setting("freecad_appimage", env="FREECAD_APPIMAGE", default="/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage"))')"
export FREECAD_APPIMAGE PRINT_PROFILE="${PRINT_PROFILE:-$_P/../cad/data/print-profile.json}" HEAVY_RUN="${HEAVY_RUN:-$HOME/.claude/scripts/heavy-run.sh}"
