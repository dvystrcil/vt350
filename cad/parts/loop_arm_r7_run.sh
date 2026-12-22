#!/bin/bash
# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: loop_arm_r7_fc.py for the slots given (default: all five), its stages side by side, one log per slot.
#   ~/.claude/scripts/heavy-run.sh cad/parts/loop_arm_r7_run.sh [slot ...]
# Run it through heavy-run.sh: the whole set is then one job under one memory cap. JOBS stages at a time (default 6, up to
# ~0.8 GB each; 12 cores). Logs: cad/data/logs/loop_arm_r7_slot<N>.log. Exits 1 unless every stage of every slot ends OK.
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd); export VT350_REPO=$REPO
APP=${FREECAD_APPIMAGE:-/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage}
STAGES="parts swing- swing+ bundle near1 near2"; [ $# -gt 0 ] || set -- 1 2 3 4 5
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; export REPO APP T
for s in "$@"; do for g in $STAGES; do echo "$s $g"; done; done | xargs -P "${JOBS:-6}" -L1 bash -c '
  t0=$SECONDS; LOOP_ARM_SLOT=$0 LOOP_ARM_STAGE=$1 LOOP_ARM_LOG=$T/$0.$1 "$APP" freecadcmd "$REPO/cad/parts/loop_arm_r7_fc.py" >"$T/$0.$1.out" 2>&1
  echo "slot $0 $1: $((SECONDS - t0)) s"'
rc=0
for s in "$@"; do
  out=$REPO/cad/data/logs/loop_arm_r7_slot$s.log; : >"$out"
  for g in $STAGES; do
    cat "$T/$s.$g" >>"$out" 2>/dev/null
    grep -q "^loop_arm_r7: $g: OK" "$T/$s.$g" 2>/dev/null || { echo "slot $s: $g did not end OK"; rc=1; }
  done
  [ $rc = 0 ] && echo "loop_arm_r7 slot $s: OK" | tee -a "$out"
done
exit $rc
