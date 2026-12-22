#!/usr/bin/env bash
# Send a FreeCAD project through the print chain, on your own computer. (partchain.py; how-to: platform/chain/README.md)
#
#   platform/chain/partchain.sh --init <project.FCStd> [--body LABEL]    write an empty print note, to fill in
#   platform/chain/partchain.sh <project.FCStd> [--out DIR] [--profile print-profile.json] [--expect old.receipt.json]
#
#   --body    the project holds more than one body: the label of the one this note is for
#   --out     where the STEP, STL and receipt go. Default: <project>-print/ beside the project
#   --profile the printer's data. Default: PRINT_PROFILE, else this checkout's cad/data/print-profile.json
#   --expect  a receipt from an earlier run (yours or somebody else's): fail if this isn't the same part (one-part projects)
# The project is never changed. The last line is "partchain: OK ..." (exit 0) or "partchain: FAILED ..." (exit 1).
# FreeCAD: FREECAD_APPIMAGE, else the values file's "freecad_appimage" (batchvalues.py). Runs through the heavy-job queue
# (HEAVY_RUN, default ~/.claude/scripts/heavy-run.sh) when it exists, else directly.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"; FC="$ROOT/platform/freecad"
P=""; OUT=""; INIT=0; BODY=""; EXPECT=""; PROFILE="${PRINT_PROFILE:-$ROOT/cad/data/print-profile.json}"
while (( $# )); do
    case "$1" in
        --out) OUT="$2"; shift 2 ;;
        --profile) PROFILE="$2"; shift 2 ;;
        --expect) EXPECT="$2"; shift 2 ;;
        --body) BODY="$2"; shift 2 ;;
        --init) INIT=1; shift ;;
        -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
        *) [[ -z "$P" ]] || { echo "partchain: one project at a time" >&2; exit 2; }; P="$1"; shift ;;
    esac
done
[[ -n "$P" ]] || { echo "usage: partchain.sh [--init] <project.FCStd>  (--help for more)" >&2; exit 2; }
fail() { echo "partchain: FAILED: $1" >&2; exit 1; }
[[ -f "$P" ]] || fail "no file $P"
case "${P,,}" in
    *.fcstd) ;;
    *.stl|*.step|*.stp) fail "$P is a finished shape. The chain starts from a FreeCAD project: draw it again as one (platform/chain/README.md, \"I only have an STL or a STEP\")" ;;
    *) fail "$P isn't a FreeCAD project (.FCStd)" ;;
esac
P="$(realpath "$P")"
if (( INIT )); then exec "$FC/printcheck.sh" --init "$P" --note "${P%.*}${BODY:+-$BODY}.print.json"; fi
[[ -f "$PROFILE" ]] || fail "no print profile $PROFILE"
[[ -z "$EXPECT" || -f "$EXPECT" ]] || fail "no receipt $EXPECT"
OUT="${OUT:-${P%.*}-print}"; mkdir -p "$OUT"; OUT="$(realpath "$OUT")"; NAME="$(basename "${P%.*}")"
APP="$(cd "$FC" && python3 -c 'import batchvalues; print(batchvalues.setting("freecad_appimage", env="FREECAD_APPIMAGE", default="/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage"))')"
[[ -x "$APP" ]] || fail "no FreeCAD at $APP: set FREECAD_APPIMAGE to yours"
QUEUE="${HEAVY_RUN:-$HOME/.claude/scripts/heavy-run.sh}"; [[ -x "$QUEUE" ]] || QUEUE=""
LOG="$OUT/partchain.log"; rm -f "$LOG" "$OUT/$NAME.receipt.json"      # an old receipt must not stand in for this run's
PARTCHAIN_PROJECT="$P" PARTCHAIN_PROFILE="$(realpath "$PROFILE")" PARTCHAIN_OUT="$OUT" \
    $QUEUE "$APP" freecadcmd "$HERE/partchain.py" >"$LOG" 2>&1 || true
# FreeCAD exits 0 even when a script fails to load: only the result line counts
grep -q '^partchain: ' "$LOG" || { tail -20 "$LOG" >&2; fail "FreeCAD stopped before a result (all of it: $LOG)"; }
sed -n '/^[^ ].*: \(OK\|FAILED\)$/,$p' "$LOG" | grep -E '^  (added|size|FAIL|warn) |: (OK|FAILED)' | grep -v '^partchain: ' || true
RESULT="$(grep '^partchain: ' "$LOG" | tail -1)"
if [[ -n "$EXPECT" ]]; then
    [[ -f "$OUT/$NAME.receipt.json" ]] || fail "no receipt to compare: $RESULT"
    python3 "$HERE/receipt.py" "$EXPECT" "$OUT/$NAME.receipt.json" || fail "not the part $EXPECT describes"
fi
echo "files: $OUT"; echo "$RESULT"
[[ "$RESULT" == "partchain: OK "* ]]
