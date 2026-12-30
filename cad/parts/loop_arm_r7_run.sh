#!/bin/bash
# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: loop_arm_r7_bracket_fc.py, then loop_arm_r7_fc.py (which checks the arm against that bracket) for the slots
# given (default: all five), side by side, one log per slot. ONLY=bracket stops after the brackets.
#   ~/.claude/scripts/heavy-run.sh cad/parts/loop_arm_r7_run.sh [slot ...]
# Run it through heavy-run.sh: the whole set is then one job under one memory cap. JOBS stages at a time (default 6, up to
# ~0.8 GB each; 12 cores). Logs: cad/data/logs/loop_arm_r7_slot<N>.log. Exits 1 unless every stage of every slot ends OK.
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd); export VT350_REPO=$REPO
APP=${FREECAD_APPIMAGE:-/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage}
STAGES="parts swing- swing+ bundle near1 near2"; [ $# -gt 0 ] || set -- 1 2 3 4 5
[ "${ONLY:-}" = bracket ] && STAGES=""
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; export REPO APP T
run() { xargs -r -P "${JOBS:-6}" -L1 bash -c '
  t0=$SECONDS; f=loop_arm_r7_fc.py; [ $1 = bracket ] && f=loop_arm_r7_bracket_fc.py
  LOOP_ARM_SLOT=$0 LOOP_ARM_STAGE=$1 LOOP_ARM_LOG=$T/$0.$1 "$APP" freecadcmd "$REPO/cad/parts/$f" >"$T/$0.$1.out" 2>&1
  echo "slot $0 $1: $((SECONDS - t0)) s"'; }
for s in "$@"; do echo "$s bracket"; done | run
for s in "$@"; do for g in $STAGES; do echo "$s $g"; done; done | run
rc=0
for s in "$@"; do
  out=$REPO/cad/data/logs/loop_arm_r7_slot$s.log; : >"$out"
  for g in bracket $STAGES; do
    cat "$T/$s.$g" >>"$out" 2>/dev/null
    grep -q "^loop_arm_r7: $g: OK" "$T/$s.$g" 2>/dev/null || { echo "slot $s: $g did not end OK"; [ -s "$T/$s.$g" ] || tail -5 "$T/$s.$g.out"; rc=1; }
  done
  [ $rc = 0 ] && echo "loop_arm_r7 slot $s: OK" | tee -a "$out"
done
exit $rc
