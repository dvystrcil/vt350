#!/usr/bin/env bash
# Turn an STL into a checked solid (FCStd + STEP) with stl2solid.py, and optionally push the STEP to fc-viewer.
#
#   platform/freecad/stl2solid.sh <part.stl> [-o out-base | out.step | out.FCStd] [--repair] [--no-refine]
#                                 [--push <fc-viewer name> [-m "message"]]
#
#   default output: next to the STL, <part>.FCStd and <part>.step
#   --push NAME   push the STEP as NAME's next revision (platform/fcviewer/fcvpush.py) and print its link;
#                 the viewer can then pick faces and measure on it, which a plain STL upload can't.
#                 Server: FC_VIEWER_URL, else the values file's "fc_viewer_url", else localhost:8642
# FreeCAD: FREECAD_APPIMAGE, else the values file's "freecad_appimage" (batchvalues.py). Runs through the
# heavy-job queue (HEAVY_RUN, default ~/.claude/scripts/heavy-run.sh) when it exists, else directly.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
STL=""; OUT=""; REPAIR=0; REFINE=1; PUSH=""; MSG=""
while (( $# )); do
    case "$1" in
        -o) OUT="$2"; shift 2 ;;
        --repair) REPAIR=1; shift ;;
        --no-refine) REFINE=0; shift ;;
        --push) PUSH="$2"; shift 2 ;;
        -m) MSG="$2"; shift 2 ;;
        -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
        *) [[ -z "$STL" ]] || { echo "stl2solid: one STL at a time" >&2; exit 2; }; STL="$1"; shift ;;
    esac
done
[[ -n "$STL" ]] || { echo "usage: stl2solid.sh <part.stl> [-o out] [--repair] [--no-refine] [--push name [-m msg]]" >&2; exit 2; }
[[ -f "$STL" ]] || { echo "stl2solid: no file $STL" >&2; exit 1; }
STL="$(realpath "$STL")"
OUT="${OUT:-${STL%.*}}"; OUT="$(realpath -m "$OUT")"
APP="$(cd "$HERE" && python3 -c 'import batchvalues; print(batchvalues.setting("freecad_appimage", env="FREECAD_APPIMAGE", default="/home/dan/FreeCAD/FreeCAD_26.3rc2-Linux-x86_64.AppImage"))')"
QUEUE="${HEAVY_RUN:-$HOME/.claude/scripts/heavy-run.sh}"; [[ -x "$QUEUE" ]] || QUEUE=""
LOG="$(mktemp)"; trap 'rm -f "$LOG"' EXIT
STL2SOLID_IN="$STL" STL2SOLID_OUT="$OUT" STL2SOLID_REPAIR="$REPAIR" STL2SOLID_REFINE="$REFINE" \
    $QUEUE "$APP" freecadcmd "$HERE/stl2solid.py" >"$LOG" 2>&1 || true
if ! grep -q '^stl2solid: OK ' "$LOG"; then
    grep -q '^stl2solid: FAILED' "$LOG" && grep -E '^  |^stl2solid:' "$LOG" >&2 || { echo "stl2solid: FreeCAD stopped:" >&2; tail -20 "$LOG" >&2; }
    exit 1
fi
grep -E '^  |^stl2solid:' "$LOG"
[[ -n "$PUSH" ]] || exit 0
case "${OUT,,}" in *.fcstd|*.step|*.stp) STEP="$OUT" ;; *) STEP="$OUT.step" ;; esac   # fc-viewer takes either
python3 "$ROOT/platform/fcviewer/fcvpush.py" "$PUSH" "$STEP" -m "${MSG:-from $(basename "$STL")}"
