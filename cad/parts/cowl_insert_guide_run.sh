#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The insert guides and the coupon in parallel, inside one heavy-run job (one memory cap, one place in the queue):
#   ~/.claude/scripts/heavy-run.sh cad/parts/cowl_insert_guide_run.sh      (GUIDE_RED=, GUIDE_SLICE=0 pass through)
# FreeCAD exits 0 even when the script doesn't parse, so each part passes only on its own log's last line, written now.
cd "$(dirname "$0")/../.." || exit 1
export VT350_REPO=$PWD; APP=${FREECAD_APPIMAGE:-$HOME/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage}
log() { echo "cad/data/logs/cowl_insert_guide_$1${GUIDE_RED:+_red}.log"; }
for part in left right coupon; do
  rm -f "$(log $part)"; GUIDE_PART=$part "$APP" freecadcmd "$PWD/cad/parts/cowl_insert_guide_fc.py" >/dev/null 2>&1 &
done
wait; rc=0
for part in left right coupon; do
  grep -qx 'cowl insert guide: OK' "$(log $part)" 2>/dev/null && echo "$part: OK" || { echo "$part: FAILED"; rc=1; }
done
exit $rc
