#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The docks' print fixes, everything: the five plates (dock_print_fixes.py), the hanger (FreeCAD), then a slice check of each.
#   ~/.claude/scripts/heavy-run.sh cad/studies/dock_print_fixes_run.sh       (VENV: a python with trimesh, manifold3d, shapely)
cd "$(dirname "$0")/../.." || exit 1
export VT350_REPO=$PWD OMP_NUM_THREADS=2; APP=${FREECAD_APPIMAGE:-$HOME/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage}
O=${DOCK_FIX_OUT:-$HOME/Documents/VT350/prints/dock-print-fixes}; L=cad/data/logs; rc=0; rm -f $L/dock_print_fixes{,_hanger}.log
"$APP" freecadcmd "$PWD/cad/studies/dock_print_fixes_fc.py" >/dev/null 2>&1 &
"${VENV:-$HOME/.cache/vt350-dock-venv}/bin/python" cad/studies/dock_print_fixes.py >/dev/null 2>"$O/err.txt" & wait
grep -qx "dock print fixes: OK" $L/dock_print_fixes.log && echo "plates: OK" || { echo "plates: FAILED"; rc=1; }
grep -qx "dock print fixes hanger: OK" $L/dock_print_fixes_hanger.log && echo "hanger: OK" || { echo "hanger: FAILED"; rc=1; }
P="slot1 slot2 slot3 slot4 slot5 hanger keyslot-test"
for p in $P; do python3 platform/parts/slice-check.py "$O/$p-fixed.stl" --out "$O/slice-$p" --max-bridge 5 >"$O/$p-slice.txt" 2>&1 & done; wait
for p in $P; do grep -h -E 'support (no|yes)|bridge at|FAILED|OK' "$O/$p-slice.txt"; done | tee $L/dock_print_fixes_slices.log; exit $rc
