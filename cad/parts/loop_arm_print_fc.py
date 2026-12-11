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


FLANK = 50.0     # deg from horizontal: Orca (threshold 45) leaves it; 50 not 55, so a capped point keeps its flat short (Orca
                 # supported a whole bore under a 2.7 mm flat, #312)
SKIN = 1.0       # a point that would come within this of the outside stops there, flat


def steep_points(sh, up):
    """a point with FLANK flanks over every bore that lies flat (the profile's shallow point still got support), cut flat
    SKIN under the outside where the wall above is thinner than the point. -> (shape, [(r, wall, 'full'|flat width)])"""
    import math, FreeCAD, Part, teardrop as td
    V = FreeCAD.Vector
    fa = math.radians(FLANK); out = []; cuts = []
    for foot, a, r, ivs in td.bores(sh):
        if abs(a.dot(up)) > 1e-3: continue
        t = up - a * up.dot(a); t.normalize(); n = a.cross(t)
        for t0, t1 in ivs:
            wall, open_ = 1e9, False
            for k in range(7):
                c = foot + a * (t0 + (t1 - t0) * (0.05 + 0.9 * k / 6)); p0 = c + t * (r + 0.05)
                if not sh.isInside(p0, 1e-6, True): open_ = True; break      # open above, or already pointed
                xs = sorted((v.Point - p0).dot(t) for v in sh.section(Part.makeLine(p0, p0 + t * 60)).Vertexes)
                wall = min(wall, (xs[0] if xs else 60.0) + 0.05)
            if open_: out.append((round(r, 2), "open above or pointed: left")); continue
            full = r / math.cos(fa)                                # the tip's height over the centre
            h = min(full, r + wall - SKIN)
            xt, zt = r * math.sin(fa), r * math.cos(fa); xf = max(xt - (h - zt) / math.tan(fa), 0.0)
            pts2 = [(-xt, zt - 0.3), (xt, zt - 0.3), (xt, zt), (xf, h)] + ([(-xf, h)] if xf > 1e-6 else []) + [(-xt, zt), (-xt, zt - 0.3)]
            c0 = foot + a * t0
            f = Part.Face(Part.makePolygon([c0 + n * u + t * v for u, v in pts2]))
            cuts.append(f.extrude(a * (t1 - t0)))
            out.append((round(r, 2), round(wall, 1), "full" if xf < 1e-6 else f"flat {2 * xf:.1f}"))
    for c_ in cuts: sh = sh.cut(c_)
    return sh.removeSplitter(), out


# spots that print over air on purpose: the owner's accepted Orca-support spot (2026-12-11, #312), and known small ones
ACCEPTED = [("arm", (-5.0, 50.3, 7.6), "the bridge joining the cheeks, over the gap at the groove (the cheeks can't reach the bed: the arm tips 10 deg); its foot was a thin plate to Z 3.9 until 2026-12-11", 3.0)]
# known and small (2026-12-11): the ring bore's point stops 1.0 under the ramp's docked top (the roller's flat stays
# whole), so its last 1 mm of ceiling (r 8, the inner rim, where the roller never rides) starts in mid-air: a droop at most
ACCEPTED += [("bracket", (-5.5, -7.5, 39.9), "the ring bore's last 1 mm under the ramp's docked top (inner rim, r 8; the roller rides r 9.25-11.75)")]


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
    def accepted(nm, p):
        for an, ap, why, *rad in ACCEPTED:          # (part, point, why[, match radius, default 1.5])
            if an == nm and (V(*p) - V(*ap)).Length < (rad[0] if rad else 1.5):
                log(f"info  {nm}: at {tuple(round(x, 1) for x in p)} {why}: accepted"); return True
        return False
    for nm, ax, ang in POSES:
        sh = Part.read(os.path.join(IN, f"loop_arm_{nm}.step"))
        sup = Part.read(os.path.join(IN, "loop_arm_bracket_support.step")) if nm == "bracket" else None
        sh = Part.Solid(sh.Solids[0]) if len(sh.Solids) == 1 else sh
        if ang:
            sh.rotate(V(0, 0, 0), ax, ang)
            if sup: sup.rotate(V(0, 0, 0), ax, ang)
        b = sh.BoundBox; mv = V(-b.Center.x, -b.Center.y, -b.ZMin); sh.translate(mv)
        if sup: sup.translate(mv)
        check(sh.isValid() and len(sh.Solids) == 1, f"{nm}: read, one valid solid ({sh.Volume:.0f} mm3), "
              f"{sh.BoundBox.XLength:.1f} x {sh.BoundBox.YLength:.1f} x {sh.BoundBox.ZLength:.1f} as printed")
        # the support's slits stay sharp: a chamfer there would close the one-layer gap (and OCC crashed on them)
        leave = (lambda e: any(e.distToShape(r_)[0] < 0.45 for r_ in sup.Solids)) if sup else None
        log(f"info {nm}: print chamfers ...")
        try:
            sc, info = printchamfer.chamfer(sh, UP, CH["bottom"], CH["top"], CH["step"], leave=leave)
        except Exception as ex:
            sc, info = sh, {"bottom": 0, "top": 0, "reduced": []}; check(False, f"{nm}: print chamfers refused ({ex})")
        log(f"info {nm}: steep points ...")
        sc, steep = steep_points(sc, UP)
        log(f"info {nm}: steep points {steep}")
        st, tds = td.teardrop(sc, UP, **TD)
        st = st.removeSplitter()
        acted = [(r["kind"], r["action"]) for r in tds if r["action"] != "none"]
        log(f"info {nm}: chamfers {info['bottom']} bottom + {info['top']} top (reduced {len(info['reduced'])}); points {acted}")
        check(st.isValid() and len(st.Solids) == 1, f"{nm}: print-prepared, one valid solid ({st.Volume:.0f} mm3)")
        check(abs(st.BoundBox.ZMin) < 1e-6, f"{nm}: on the bed (Z min {st.BoundBox.ZMin:.3f})")
        left = printchamfer.unchamfered(sh, st, UP, CH["bottom"], CH["top"], CH["step"], leave=leave)
        log(f"{'info' if left else 'ok  '}  {nm}: print chamfer edges left sharp: {len(left)}")
        miss = td.missing(st, UP, **TD)
        check(not miss, f"{nm}: every bridged hole has its point ({len(miss)} without)")
        # hanging_edges tests every edge: the ramp's loft (a section per 0.5 deg) has hundreds and ran 15+ min
        # without ending; there the slice's bridge report (--max-bridge 5) is the check
        if len(st.Edges) <= 400:
            hang = [h_ for h_ in floating.hanging_edges(st, 0.0) if not accepted(nm, h_[:3])]
            check(not hang, f"{nm}: no edge hangs in the air ({len(hang)}: {hang[:4]})")
        else: log(f"info  {nm}: hanging-edge check skipped ({len(st.Edges)} edges); the slice's bridges judge it")
        m = MeshPart.meshFromShape(Shape=st, LinearDeflection=0.02, AngularDeflection=0.1)
        fl = floating.floating_starts([V(p.x, p.y, p.z) for p in m.Points], [f.PointIndices for f in m.Facets], 0.0)
        # a start one layer over a rib of the designed support is held by it
        held = lambda z, bb: sup is not None and any(r_.isInside(V((bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2, z - 0.3), 0.15, True) for r_ in sup.Solids)
        free = [x for x in fl if not held(x[0], x[1]) and not accepted(nm, ((x[1][0] + x[1][1]) / 2, (x[1][2] + x[1][3]) / 2, x[0]))]
        check(not free, f"{nm}: nothing starts in mid-air ({len(free)}: {free[:4]}; {len(fl) - len(free)} over the support's ribs)")
        if sup:   # the designed support: its own pieces in the same STL, on the bed, one layer clear of the part
            gap = min(st.distToShape(r_.translated(V(0, 0, 0.19)))[0] for r_ in sup.Solids)   # the gap along Z (a layer)
            check(gap > 1e-4 and all(abs(r_.BoundBox.ZMin) < 1e-6 for r_ in sup.Solids),
                  f"{nm}: its print support, {len(sup.Solids)} ribs on the bed, a layer (0.2) clear of the part along Z")
            m.addMesh(MeshPart.meshFromShape(Shape=sup, LinearDeflection=0.02, AngularDeflection=0.1))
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
