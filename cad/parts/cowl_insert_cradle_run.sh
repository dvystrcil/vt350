#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Both cowl cradles and the practice parts in parallel, inside one heavy-run job:
#   ~/.claude/scripts/heavy-run.sh cad/parts/cowl_insert_cradle_run.sh      (CRADLE_RED=, CRADLE_SLICE=0 pass through)
# FreeCAD exits 0 even when the script doesn't parse, so each part passes only on its own log's last line, written now.
cd "$(dirname "$0")/../.." || exit 1
export VT350_REPO=$PWD; APP=${FREECAD_APPIMAGE:-$HOME/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage}
parts="left right"; [ -n "$CRADLE_RED" ] || parts="$parts practice"
log() { echo "cad/data/logs/cowl_insert_cradle_$1${CRADLE_RED:+_red_$CRADLE_RED}.log"; }
for part in $parts; do
  rm -f "$(log $part)"; CRADLE_PART=$part "$APP" freecadcmd "$PWD/cad/parts/cowl_insert_cradle_fc.py" >/dev/null 2>&1 &
done
wait; rc=0
for part in $parts; do
  grep -qx 'cowl insert cradle: OK' "$(log $part)" 2>/dev/null && echo "$part: OK" || { echo "$part: FAILED"; rc=1; }
done
exit $rc
