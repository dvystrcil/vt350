#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The proposed docks, everything: build the histories (cad/parts/dock_plates_fc.py) and the hanger, then the tests, then the slices.
#   ~/.claude/scripts/heavy-run.sh cad/studies/dock_print_fixes_run.sh       (VENV: a python with trimesh, manifold3d, shapely)
cd "$(dirname "$0")/../.." || exit 1
export VT350_REPO=$PWD OMP_NUM_THREADS=2; APP=${FREECAD_APPIMAGE:-$HOME/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage}
O=${DOCK_FIX_OUT:-$HOME/Documents/VT350/prints/dock-print-fixes}; L=cad/data/logs; rc=0; rm -f $L/dock_print_fixes{,_hanger}.log
"$APP" freecadcmd "$PWD/cad/studies/dock_print_fixes_fc.py" >/dev/null 2>&1 &
for p in slot1 slot2 slot3 slot4 slot5 test; do rm -f $L/dock_plates_$p.log; DOCK_PART=$p "$APP" freecadcmd "$PWD/cad/parts/dock_plates_fc.py" >/dev/null 2>&1 & done; wait
for p in slot1 slot2 slot3 slot4 slot5 test; do grep -qx "dock plates $p: OK" $L/dock_plates_$p.log && echo "history $p: OK" || { echo "history $p: FAILED"; rc=1; }; done
"${VENV:-$HOME/.cache/vt350-dock-venv}/bin/python" cad/studies/dock_print_fixes.py >/dev/null 2>"$O/err.txt" &
: >"$O/slice-bad.txt"; P="slot1 slot2 slot3 slot4 slot5 hanger keyslot-test"
# supports off. In air: 5.3 is the top of a flat M5 bore (its shallow point, PRINT-RULES.md 4); the hanger's recess floors close
# in steps, whose first strands are 7.2 long, straight and held at both ends (lite-87). The test
# piece's 4th hole has no support on purpose, to compare: 7.9
for p in $P; do f=$p-print; a=5.5; [[ $p == hanger ]] && { f=hanger-fixed; a=7.5; }; [[ $p == keyslot-test ]] && a=8.0
    python3 platform/parts/slice-check.py "$O/$f.stl" --orca parts/slice/orca/orca-built-in-supports.json --out "$O/slice-$p" --max-air $a >"$O/$p-slice.txt" 2>&1 & done; wait
grep -qx "dock print fixes: OK" $L/dock_print_fixes.log && echo "tests: OK" || { echo "tests: FAILED"; rc=1; }
grep -qx "dock print fixes hanger: OK" $L/dock_print_fixes_hanger.log && echo "hanger: OK" || { echo "hanger: FAILED"; rc=1; }
for p in $P; do grep -h -E 'support (no|yes)|in air|FAILED|OK' "$O/$p-slice.txt"; tail -n1 "$O/$p-slice.txt" | grep -q 'slice-check: OK' || echo "$p" >>"$O/slice-bad.txt"; done | tee $L/dock_print_fixes_slices.log
[[ -s "$O/slice-bad.txt" ]] && { echo "slices: FAILED"; rc=1; } || echo "slices: OK"; exit $rc
