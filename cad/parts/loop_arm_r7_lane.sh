#!/bin/bash
# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: submit loop_arm_r7_lane_fc.py (this checkout's HEAD) to the batch lane with r6's STEPs for all five slots.
#   cad/parts/loop_arm_r7_lane.sh dvystrcil/vt350#<n> [more gpu-batch-submit.py options, e.g. --dry-run]
set -eu
REPO=$(cd "$(dirname "$0")/../.." && pwd); R6=${LOOP_ARM_BASE:-$HOME/Documents/VT350/parts/loop-arm-concept}/r6
note=$1; shift; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; in=()
for s in 1 2 3 4 5; do for n in arm bracket yoke; do
  cp "$R6/slot$s/loop_arm_$n.step" "$T/slot${s}_loop_arm_$n.step"; in+=(--input "$T/slot${s}_loop_arm_$n.step"); done; done
"${GPU_BATCH_SUBMIT:-$HOME/Code/homelab/bin/gpu-batch-submit.py}" freecad --vt350 "$REPO" --script cad/parts/loop_arm_r7_lane_fc.py "${in[@]}" \
  --cpu 12 --memory 10Gi --deadline 1500 --marker 'loop_arm_r7 lane: OK' --name loop-arm-r7 --notify "$note" "$@"
