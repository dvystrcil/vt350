# This computer's settings for the print chain, for partchain.sh and printcheck.sh in platform/ (they source it). The chain itself,
# in Print Preflight (fc-print-preflight), has no defaults of its own.
# FreeCAD: FREECAD_APPIMAGE, else the values file's "freecad_appimage" (../freecad/batchvalues.py), else the one the chain finds. The printer: PRINT_PROFILE,
# else this checkout's cad/data/print-profile.json. HEAVY_RUN: the heavy-job queue, when it exists.
_P="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
_A="$(cd "$_P/freecad" && python3 -c 'import batchvalues; print(batchvalues.setting("freecad_appimage", env="FREECAD_APPIMAGE", default=""))')"
if [[ -n "$_A" ]]; then export FREECAD_APPIMAGE="$_A"; fi
export PRINT_PROFILE="${PRINT_PROFILE:-$_P/../cad/data/print-profile.json}" HEAVY_RUN="${HEAVY_RUN:-$HOME/.claude/scripts/heavy-run.sh}"
