# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: the loop arm's parts (r6) made ready to print: each part in its print pose, print chamfers (0.5 first
# layer, 1.0 top in 0.2 steps), a point on every hole whose top would print as a bridge, checks, one STL per part.
# Owner 2026-12-11: "I accept the split and poses for now. I will print them out to confirm".
#   bracket: on its back face (the face on the 4040), so -Y up
#   arm:     flat on its bottom (Z 639), +Z up
#   yoke:    two halves split at the pins' axis (Z 650), each on its cut face
# Reads the STEPs loop_arm_concept_fc.py wrote for one slot (in the printer's frame), so run that first.
#   VT350_REPO=$PWD LOOP_ARM_IN=~/Documents/VT350/parts/loop-arm-concept/r6/slot3 \
#     ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/loop_arm_print_fc.py
# Out ($LOOP_ARM_PRINT_OUT, default <in>/print): loop_arm_<part>.stl (as printed, on Z 0), loop_arm_print.FCStd.
# Then slice: /usr/bin/python3 platform/parts/slice-check.py <stl> --out <dir> --max-bridge 5
# Log: cad/data/logs/loop_arm_print.log, ending OK or FAILED.
import os, sys, traceback

REPO = os.environ.get("VT350_REPO", os.path.expanduser("~/Code/vt350"))
sys.path.insert(0, os.path.join(REPO, "platform/freecad"))
IN = os.path.expanduser(os.environ.get("LOOP_ARM_IN", "~/Documents/VT350/parts/loop-arm-concept/r6/slot3"))
OUT = os.path.expanduser(os.environ.get("LOOP_ARM_PRINT_OUT", os.path.join(IN, "print")))
os.makedirs(os.path.join(REPO, "cad/data/logs"), exist_ok=True)
_log = open(os.path.join(REPO, "cad/data/logs/loop_arm_print.log"), "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()


def main():
    import FreeCAD, Part, MeshPart, printchamfer, teardrop as td, floating
    V = FreeCAD.Vector
    fails = []
    def check(ok, msg):
        log(("ok    " if ok else "FAIL  ") + msg)
        if not ok: fails.append(msg)
    prof = os.path.join(REPO, "cad/data/print-profile.json")
    CH, TD = printchamfer.profile(prof), td.profile(prof)
    os.makedirs(OUT, exist_ok=True)
    log(f"in {IN}; out {OUT}")

    # (part, rotation axis, angle) that brings the chosen up to +Z
    POSES = (("bracket", V(1, 0, 0), -90.0), ("arm", V(1, 0, 0), 0.0),
             ("yoke_lo", V(1, 0, 0), 180.0), ("yoke_hi", V(1, 0, 0), 0.0))   # the yoke's halves, each on its cut face
    doc = FreeCAD.newDocument("LoopArmPrint")
    doc.License, doc.LicenseURL, doc.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
    UP = V(0, 0, 1)
    for nm, ax, ang in POSES:
        sh = Part.read(os.path.join(IN, f"loop_arm_{nm}.step"))
        sh = Part.Solid(sh.Solids[0]) if len(sh.Solids) == 1 else sh
        if ang: sh.rotate(V(0, 0, 0), ax, ang)
        b = sh.BoundBox; sh.translate(V(-b.Center.x, -b.Center.y, -b.ZMin))
        check(sh.isValid() and len(sh.Solids) == 1, f"{nm}: read, one valid solid ({sh.Volume:.0f} mm3), "
              f"{sh.BoundBox.XLength:.1f} x {sh.BoundBox.YLength:.1f} x {sh.BoundBox.ZLength:.1f} as printed")
        try:
            sc, info = printchamfer.chamfer(sh, UP, CH["bottom"], CH["top"], CH["step"])
        except Exception as ex:
            sc, info = sh, {"bottom": 0, "top": 0, "reduced": []}; check(False, f"{nm}: print chamfers refused ({ex})")
        st, tds = td.teardrop(sc, UP, **TD)
        st = st.removeSplitter()
        acted = [(r["kind"], r["action"]) for r in tds if r["action"] != "none"]
        log(f"info {nm}: chamfers {info['bottom']} bottom + {info['top']} top (reduced {len(info['reduced'])}); points {acted}")
        check(st.isValid() and len(st.Solids) == 1, f"{nm}: print-prepared, one valid solid ({st.Volume:.0f} mm3)")
        check(abs(st.BoundBox.ZMin) < 1e-6, f"{nm}: on the bed (Z min {st.BoundBox.ZMin:.3f})")
        left = printchamfer.unchamfered(sh, st, UP, CH["bottom"], CH["top"], CH["step"])
        log(f"{'info' if left else 'ok  '}  {nm}: print chamfer edges left sharp: {len(left)}")
        miss = td.missing(st, UP, **TD)
        check(not miss, f"{nm}: every bridged hole has its point ({len(miss)} without)")
        # hanging_edges tests every edge: the ramp's loft (a section per 0.5 deg) has hundreds and ran 15+ min
        # without ending; there the slice's bridge report (--max-bridge 5) is the check
        if len(st.Edges) <= 400:
            hang = floating.hanging_edges(st, 0.0)
            check(not hang, f"{nm}: no edge hangs in the air ({len(hang)}: {hang[:4]})")
        else: log(f"info  {nm}: hanging-edge check skipped ({len(st.Edges)} edges); the slice's bridges judge it")
        m = MeshPart.meshFromShape(Shape=st, LinearDeflection=0.02, AngularDeflection=0.1)
        fl = floating.floating_starts([V(p.x, p.y, p.z) for p in m.Points], [f.PointIndices for f in m.Facets], 0.0)
        check(not fl, f"{nm}: nothing starts in mid-air ({len(fl)}: {fl[:4]})")
        m.write(os.path.join(OUT, f"loop_arm_{nm}.stl"))
        f = doc.addObject("Part::Feature", f"Print_{nm}"); f.Shape = st
        f.Label = f"{nm}, as printed (chamfers, points; regenerate with the script, don't edit)"
    doc.recompute(); doc.saveAs(os.path.join(OUT, "loop_arm_print.FCStd"))
    log(f"STLs in {OUT}")
    log("loop_arm_print: " + ("OK" if not fails else f"FAILED ({len(fails)})"))


try: main()
except Exception: log("FAILED\n" + traceback.format_exc())
finally:
    _log.flush(); os._exit(0)
