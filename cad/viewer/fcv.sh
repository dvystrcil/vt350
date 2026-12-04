#!/usr/bin/env bash
# Show a model change in fc-viewer (vt350#383): cut a subject out of a model and push it as the subject's next
# revision, then print the links (the revision, and the overlay compare with the revision before).
#
#   cad/viewer/fcv.sh <subject> [N | model.FCStd] [-m "message"] [--no-push]
#   cad/viewer/fcv.sh <name> [N | model.FCStd] --whole [-m "message"]
#       A subject with a "subset" list (an assembly: toolbar, arms-dancers, ebox) is copied out of the model with no
#       FreeCAD (platform/fcviewer/fcv_subset.py, seconds), from the model and its extras; several files make one bundle.
#       --whole: no FreeCAD run. Pushes the model as it is plus the files its envelopes name (the e-box, the EMU) as
#       one fc-viewer bundle under <name> (e.g. printer): the whole printer in one tree, ~1-2 min to load.
#       subject = a selection in cad/viewer/fcv/<subject>.json (e.g. end-brackets); default model: the newest lite-N
#       A subject with "extras": true also reads the files the model's envelopes name (the e-box, the EMU), as
#       cad/render/render_full.sh does; VT350_EXTRA overrides the list (':'-separated).
#
# 1. FreeCAD GUI under xvfb-run (no window; the GUI keeps the model's colours) through the heavy-job queue runs
#    platform/fcviewer/fcv_extract.py: the selected parts, their neighbours (cut to the selection's clip box), in the
#    model's group tree. Never saves the model.
# 2. platform/fcviewer/fcvpush.py pushes it to FC_VIEWER_URL (LAN only, so the link works on the home network only).
# Output: ~/Documents/VT350/fcv/<subject>-<model>.FCStd (+ .log). Writes nothing to git.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
APP="${VT350_APP:-/home/dan/FreeCAD/FreeCAD_26.3rc2-Linux-x86_64.AppImage}"
DOCS="${VT350_DOCS:-/home/dan/Documents/VT350}"
QUEUE="${HEAVY_RUN:-$HOME/.claude/scripts/heavy-run.sh}"   # one heavy FreeCAD job at a time; absent: run directly
SUBJ="${1:?usage: fcv.sh <subject> [N | model.FCStd] [-m message] [--no-push | --whole]}"; shift
MODEL=""; MSG=""; PUSH=1; WHOLE=0
while (( $# )); do
    case "$1" in
        -m) MSG="$2"; shift 2 ;;
        --no-push) PUSH=0; shift ;;
        --whole) WHOLE=1; shift ;;
        *) MODEL="$1"; shift ;;
    esac
done
if [[ -z "$MODEL" ]]; then MODEL="$(ls "$DOCS"/vt350-lite-[0-9]*.FCStd | sort -V | tail -1)"
elif [[ "$MODEL" =~ ^[0-9]+$ ]]; then MODEL="$DOCS/vt350-lite-$MODEL.FCStd"; fi
SELECT="$HERE/fcv/$SUBJ.json"
[[ -f "$MODEL" ]] || { echo "fcv: no model $MODEL" >&2; exit 1; }
# the VT350's fc-viewer, unless the env var or a values file names another (fcvpush.py's default is localhost)
[[ -n "${FC_VIEWER_URL+x}" || -n "${GPU_BATCH_VALUES:-}" ]] || export FC_VIEWER_URL="https://fc-viewer.sirddail.net"
SUBSET=0; [[ -f "$SELECT" ]] && grep -q '"subset"' "$SELECT" && SUBSET=1
(( WHOLE )) || [[ -f "$SELECT" ]] || { echo "fcv: no subject $SELECT (see cad/viewer/fcv/)" >&2; exit 1; }
(( WHOLE || SUBSET )) || command -v xvfb-run >/dev/null || { echo "fcv: xvfb-run not found (apt install xvfb)" >&2; exit 1; }
[[ -x "$QUEUE" ]] || QUEUE=""
extras_of() {      # the contents files the model's envelopes name, from its parts.json (render_full.sh's rule)
    local idx="${1%.FCStd}.parts.json" out="" f src
    if [[ -f "$idx" ]]; then src="$(cat "$idx")"     # a model fresh from a pass has no index yet: read its labels
    else src="$(python3 -c 'import sys, zipfile; sys.stdout.write(zipfile.ZipFile(sys.argv[1]).read("Document.xml").decode())' "$1")" \
        || { echo "fcv: can't read $1 to find the e-box / EMU files (set VT350_EXTRA)" >&2; exit 1; }
    fi
    for f in $(grep -o 'contents in vt350-[^ )"]*\.FCStd' <<< "$src" | sed 's/^contents in //' | sort -u); do
        [[ -f "$DOCS/$f" ]] && out="${out:+$out:}$DOCS/$f"
    done
    echo "$out"
}
if (( WHOLE )); then      # the whole model and its contents files, as they are: one bundle, no FreeCAD
    EXTRA="${VT350_EXTRA-$(extras_of "$MODEL")}"
    NAME="$(basename "$MODEL" .FCStd)"; NAME="${NAME#vt350-}"
    FILES=("$MODEL"); IFS=: read -ra MORE <<< "$EXTRA"; FILES+=("${MORE[@]}")
    echo "[$(date +%T)] whole: ${FILES[*]##*/} -> fc-viewer $SUBJ"
    exec python3 "$ROOT/platform/fcviewer/fcvpush.py" "$SUBJ" "${FILES[@]}" -m "${MSG:-$NAME}"
fi
if (( SUBSET )); then     # an assembly copied out of the model and its extras: no FreeCAD, no queue
    EXTRA="${VT350_EXTRA-$(extras_of "$MODEL")}"
    NAME="$(basename "$MODEL" .FCStd)"; NAME="${NAME#vt350-}"
    OD="$DOCS/fcv/$SUBJ-$NAME"; mkdir -p "$OD"; rm -f "$OD"/*.FCStd
    mapfile -t OUTS < <(python3 "$ROOT/platform/fcviewer/fcv_subset.py" "$SELECT" "$MODEL" --extra "$EXTRA" \
        --out-dir "$OD" --name "$SUBJ")
    (( ${#OUTS[@]} )) || { echo "fcv: subset wrote nothing" >&2; exit 1; }
    (( PUSH )) || exit 0
    exec python3 "$ROOT/platform/fcviewer/fcvpush.py" "$SUBJ" "${OUTS[@]}" -m "${MSG:-$NAME}"
fi
SRC="$MODEL"
if python3 -c "import json,sys; sys.exit(0 if json.load(open('$SELECT')).get('extras') else 1)"; then
    EXTRA="${VT350_EXTRA-$(extras_of "$MODEL")}"; SRC="$MODEL${EXTRA:+:$EXTRA}"
fi
NAME="$(basename "$MODEL" .FCStd)"; NAME="${NAME#vt350-}"
OUT="$DOCS/fcv/$SUBJ-$NAME.FCStd"; mkdir -p "$DOCS/fcv"; rm -f "$OUT.log"
echo "[$(date +%T)] extract: $SUBJ from ${SRC//:/ + } -> $OUT"
FCV_SRC="$SRC" FCV_SELECT="$SELECT" FCV_OUT="$OUT" \
    $QUEUE xvfb-run -a -s "-screen 0 1280x1024x24" "$APP" "$ROOT/platform/fcviewer/fcv_extract.py" >"$OUT.out" 2>&1 || true
sed 's/^/  /' "$OUT.log" 2>/dev/null || true
grep -q "^fcv-extract: OK " "$OUT.log" 2>/dev/null || { echo "fcv: extract FAILED; see $OUT.log and $OUT.out" >&2; exit 1; }
rm -f "$DOCS/fcv/$SUBJ-$NAME".*.FCBak            # FreeCAD's backup of the file this run replaced
(( PUSH )) || exit 0
python3 "$ROOT/platform/fcviewer/fcvpush.py" "$SUBJ" "$OUT" -m "${MSG:-$NAME}"
