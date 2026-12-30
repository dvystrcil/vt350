# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: a bench jig to measure the pull of a BARE bundle hanging in a U (owner 2026-12-08: test whether the bundle
# alone, with no sheave and no chain, can take the dancer's place). The question it answers: the tension at the bottom
# of the U (T_bot), which the bundle's own stiffness makes; the rest of the pull at the arm is the bundle's weight up the
# return leg (w * height), which a scale gives by weighing the bundle. The dancer gives 0.37-0.47 N at the arm.
#
#   ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/studies/dancer_u_pull_jig_fc.py
#
# Built as a history (fc-print-preflight/print_preflight/chain/paramdoc.py): the saved FCStd opens with its parameter sheet, sketches and
# pads; edit it there and run again with UJIG_FROM=<edited FCStd>. The print preparation (the tunnels' peaked roofs,
# the print chamfers) is baked after the tree, as Baked_Jig. Out ($UJIG_OUT, default ~/Documents/VT350/prints/
# dancer-u-pull-jig/, not in git): dancer_u_pull_jig.FCStd, jig.stl (as printed), jig.step, the slice report, and a
# render set; cad/data/logs/dancer_u_pull_jig.log. The procedure: notes/dancer-u-pull-test.md.
#
# In use (X across, Z up, Y out of the back plate towards you): the jig stands on a kitchen scale. Two legs 107.2 apart
# (the printer's: the dancer's legs, cx -+ 53.6), each held straight by an outer rail the full height (in the printer:
# the outer guide bars) and by tunnels above the U's highest point (the inner bars). The exit leg is stopped at the
# top by a zip tie round the bundle above its upper tunnel (the printer's clamped roof exit); the return leg slides
# free in its tunnels and its end is held from above by something NOT standing on the scale. The scale then reads the
# jig and the bundle less the pull: T = (jig + bundle) - reading. Three ticks on the plate (1, 2, 3 = 10, 20, 30 mm
# long) mark where the U's bottom sits at three depths: if the pull is the same at all three, T_bot doesn't depend on
# the depth, as the hand estimate assumes. Printed lying on its back plate (the plate's back face on the bed).
import json, math, os, sys, traceback

REPO = os.environ.get("VT350_REPO", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.environ.get("UJIG_OUT", os.path.expanduser("~/Documents/VT350/prints/dancer-u-pull-jig"))
FROM = os.environ.get("UJIG_FROM")
LOG = os.path.join(REPO, "cad/data/logs/dancer_u_pull_jig.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
_log = open(LOG, "w")                              # freecadcmd loses print() under os._exit (LESSONS.md)


def log(*a):
    _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()


PARAMS = {
    "LEG_HALF": (53.6, "half the legs' spacing: the dancer's R (lite-81: legs at cx -+ 53.6)"),
    "BUN_HX": (4.6, "the bundle's half size across the legs' plane, in X (PTFE 4 + cable 5.1 side by side: 9.2)"),
    "BUN_HY": (2.55, "the bundle's half size out of the plane, in Y (the tubes stacked: 5.1)"),
    "TUN_CX": (0.6, "the tunnels' clearance a side in X"),
    "TUN_CY": (1.3, "the tunnels' clearance in Y (all of it)"),
    "PLATE_W": (160.0, "back plate width (X)"),
    "PLATE_H": (190.0, "back plate height (Z)"),
    "PLATE_T": (4.0, "back plate thickness (Y)"),
    "FOOT_D": (60.0, "the foot's depth in front of the plate (Y)"),
    "FOOT_T": (4.0, "the foot's thickness (Z)"),
    "RAIL_T": (3.0, "outer rails' thickness (X)"),
    "RAIL_Y": (20.5, "outer rails' and guide blocks' front face (Y from the plate's back)"),
    "TUN_FLOOR": (1.5, "the tunnels' floor over the plate's face (Y): the bundle hangs clear of the plate"),
    "BLK_WALL": (2.5, "guide blocks' inner wall (X)"),
    "LOW_Z0": (100.0, "lower guide blocks: bottom (Z): the U's top must stay under it"),
    "LOW_Z1": (112.0, "lower guide blocks: top"),
    "UP_Z0": (170.0, "upper guide blocks: bottom"),
    "UP_Z1": (185.0, "upper guide blocks: top (the exit leg's zip tie rests on it)"),
    "RIB_X": (72.0, "the ribs' inner face (X, each side)"),
    "RIB_T": (4.0, "ribs' thickness (X)"),
    "RIB_S": (30.0, "ribs' size up the plate and along the foot"),
    "TICK_H": (1.2, "depth ticks: height (Z)"),
    "TICK_T": (0.8, "depth ticks: how far they stand off the plate"),
    "TICK_Z1": (36.8, "tick 1: the U's bottom with its centre at Z 95"),
    "TICK_Z2": (21.8, "tick 2: centre at Z 80"),
    "TICK_Z3": (6.8, "tick 3: centre at Z 65"),
    "CORNER_R": (4.0, "rounds on the plate's top and the foot's front corners"),
}
TICK_L = {1: 10.0, 2: 20.0, 3: 30.0}               # the ticks' lengths, so they read 1, 2, 3 without text
BRIDGE_MAX = 5.0


def main():
    import FreeCAD, Part
    sys.path.insert(0, os.path.join(REPO, "platform", "freecad"))
    import preflight
    import paramdoc as pd, printchamfer, floating
    V = FreeCAD.Vector
    os.makedirs(OUT, exist_ok=True)
    problems = []

    def check(ok, what):
        log(("ok  " if ok else "FAIL"), what)
        if not ok: problems.append(what)

    if FROM:
        doc = FreeCAD.openDocument(FROM)
        sh = doc.getObject("Params")
        vals = {k: (float(sh.get(k)), n) for k, (v, n) in PARAMS.items()}
        for o in list(doc.Objects):
            if o.Name.startswith("Baked"): doc.removeObject(o.Name)
        body = doc.getObject("Body")
        P = pd.Params(sh, {k: v for k, (v, n) in vals.items()})
        log(f"from {FROM}: the sheet's values")
    else:
        doc = FreeCAD.newDocument("DancerUPullJig")
        P = pd.params(doc, PARAMS)
        body = doc.addObject("PartDesign::Body", "Body")
        X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
        r = P.CORNER_R
        # the back plate, in the XZ plane, padded +Y (a sketch on X, Z faces -Y: reversed)
        sk = pd.outline(body, "PlateSk", pd.frame(V(0, 0, 0), X, Z),
                        [((-P.PLATE_W / 2, 0), None), ((P.PLATE_W / 2, 0), None),
                         ((P.PLATE_W / 2, P.PLATE_H), r), ((-P.PLATE_W / 2, P.PLATE_H), r)])
        pd.pad(body, sk, P.PLATE_T, reversed=True, name="Plate")
        # the foot, in the XY plane at Z 0, padded up
        sk = pd.outline(body, "FootSk", pd.frame(V(0, 0, 0), X, Y),
                        [((-P.PLATE_W / 2, 0), None), ((P.PLATE_W / 2, 0), None),
                         ((P.PLATE_W / 2, P.FOOT_D), r), ((-P.PLATE_W / 2, P.FOOT_D), r)])
        pd.pad(body, sk, P.FOOT_T, name="Foot")
        # two ribs, plate to foot, in YZ planes (sketch on Y, Z faces +X)
        for side, nm in ((-1, "RibL"), (+1, "RibR")):
            x0 = side * P.RIB_X.value - (P.RIB_T.value if side < 0 else 0)
            org = V(x0, 0, 0)
            sk = pd.outline(body, nm + "Sk", pd.frame(org, Y, Z),
                            [((P.PLATE_T, P.FOOT_T), None), ((P.RIB_S, P.FOOT_T), None),
                             ((P.RIB_S, P.RIB_S), None), ((P.PLATE_T, P.RIB_S), None)])
            pd.pad(body, sk, P.RIB_T, name=nm)
        # the outer rails and the guide blocks, on the plate's face, padded out to RAIL_Y
        tw = P.BUN_HX + P.TUN_CX                   # the tunnel's half width in X
        for side, nm in ((-1, "L"), (+1, "R")):
            s = side
            # rail: from the tunnel's outer wall outwards, the foot to the upper block's top
            xa, xb = (P.LEG_HALF + tw, P.LEG_HALF + tw + P.RAIL_T)
            cs = [((xa, P.FOOT_T), None), ((xb, P.FOOT_T), None), ((xb, P.UP_Z1), None), ((xa, P.UP_Z1), None)]
            if s < 0: cs = [((-xb, P.FOOT_T), None), ((-xa, P.FOOT_T), None), ((-xa, P.UP_Z1), None), ((-xb, P.UP_Z1), None)]
            sk = pd.outline(body, f"Rail{nm}Sk", pd.frame(V(0, P.PLATE_T.value, 0), X, Z), cs)
            pd.pad(body, sk, P.RAIL_Y - P.PLATE_T, reversed=True, name=f"Rail{nm}")
            for z0, z1, lev in ((P.LOW_Z0, P.LOW_Z1, "Low"), (P.UP_Z0, P.UP_Z1, "Up")):
                xa, xb = (P.LEG_HALF - tw - P.BLK_WALL, P.LEG_HALF + tw)
                cs = [((xa, z0), None), ((xb, z0), None), ((xb, z1), None), ((xa, z1), None)]
                if s < 0: cs = [((-xb, z0), None), ((-xa, z0), None), ((-xa, z1), None), ((-xb, z1), None)]
                sk = pd.outline(body, f"Blk{lev}{nm}Sk", pd.frame(V(0, P.PLATE_T.value, 0), X, Z), cs)
                pd.pad(body, sk, P.RAIL_Y - P.PLATE_T, reversed=True, name=f"Blk{lev}{nm}")
            # the tunnel through both blocks: a rectangle in the XY plane at the upper blocks' top, pocketed down
            ya, yb = P.PLATE_T + P.TUN_FLOOR, P.PLATE_T + P.TUN_FLOOR + 2 * P.BUN_HY + P.TUN_CY
            cs = [((P.LEG_HALF - tw, ya), None), ((P.LEG_HALF + tw, ya), None), ((P.LEG_HALF + tw, yb), None), ((P.LEG_HALF - tw, yb), None)]
            if s < 0: cs = [((-(P.LEG_HALF + tw), ya), None), ((-(P.LEG_HALF - tw), ya), None), ((-(P.LEG_HALF - tw), yb), None), ((-(P.LEG_HALF + tw), yb), None)]
            sk = pd.outline(body, f"Tun{nm}Sk", pd.frame(V(0, 0, P.UP_Z1.value), X, Y), cs)
            pd.pocket(body, sk, P.UP_Z1 - P.LOW_Z0 + 1, name=f"Tun{nm}")
        # the depth ticks: ridges on the plate's face, centred on X 0
        for k, zt in ((1, P.TICK_Z1), (2, P.TICK_Z2), (3, P.TICK_Z3)):
            h = TICK_L[k] / 2
            sk = pd.outline(body, f"Tick{k}Sk", pd.frame(V(0, P.PLATE_T.value, 0), X, Z),
                            [((-h, zt - P.TICK_H / 2), None), ((h, zt - P.TICK_H / 2), None),
                             ((h, zt + P.TICK_H / 2), None), ((-h, zt + P.TICK_H / 2), None)])
            pd.pad(body, sk, P.TICK_T, reversed=True, name=f"Tick{k}")
    doc.recompute()
    # the history: every sketch fully constrained, every feature recomputed
    bad = [o.Label for o in body.Group if o.TypeId == "Sketcher::SketchObject" and o.solve() != 0]
    dof = [o.Label for o in body.Group if o.TypeId == "Sketcher::SketchObject" and getattr(o, "FullyConstrained", True) is False]
    invalid = [o.Label for o in body.Group if "Invalid" in o.State or "Error" in o.State]
    check(not bad and not dof and not invalid, f"the history: sketches solve ({bad}), fully constrained ({dof}), features ({invalid})")
    v = {k: float(P.__getattr__(k).value) for k in PARAMS}
    jig = body.Shape.copy()
    check(jig.isValid() and len(jig.Solids) == 1, f"the jig is one valid solid ({len(jig.Solids)}), {jig.Volume / 1000:.1f} cm3")
    # print preparation, baked: each tunnel's flat roof (a 10.4 mm bridge as printed, plate down) gets a peak, its flanks at the profile's flank_deg
    tw = v["BUN_HX"] + v["TUN_CX"]; ya = v["PLATE_T"] + v["TUN_FLOOR"]; yb = ya + 2 * v["BUN_HY"] + v["TUN_CY"]
    flank = json.load(open(os.path.join(REPO, "cad/data/print-profile.json")))["teardrop"]["flank_deg"]
    rise = tw * math.tan(math.radians(flank))      # 50 deg: at 45 Orca filled the tunnels with support
    for s in (-1, 1):
        cx = s * v["LEG_HALF"]
        tri = Part.Face(Part.makePolygon([V(cx - tw, yb, 0), V(cx + tw, yb, 0), V(cx, yb + rise, 0), V(cx - tw, yb, 0)]))
        prism = tri.extrude(V(0, 0, v["UP_Z1"] - v["LOW_Z0"] + 2)); prism.translate(V(0, 0, v["LOW_Z0"] - 1))
        jig = jig.cut(prism).removeSplitter()
    peak = yb + rise
    check(peak + 1.2 <= v["RAIL_Y"], f"the tunnels' peaked roofs (apex Y {peak:.1f}) under the blocks' front face "
          f"(Y {v['RAIL_Y']:.1f}): {v['RAIL_Y'] - peak:.1f} mm of wall")
    # the bundle's legs and the U at its three depths, against the jig: the legs in the tunnels, the U clear of it all
    def u_shape(zc):
        L = v["LEG_HALF"]; yc = ya + v["TUN_CY"] / 2 + v["BUN_HY"]
        legs = [Part.makeCylinder(v["BUN_HY"], v["UP_Z1"] + 30 - zc, V(s * L, yc, zc), V(0, 0, 1)) for s in (-1, 1)]
        tor = Part.makeTorus(L, v["BUN_HY"], V(0, yc, zc), V(0, 1, 0))
        half = tor.common(Part.makeBox(2 * L + 20, 20, L + 10, V(-L - 10, yc - 10, zc - L - 10)))
        return legs, half, yc
    for k, zc in ((1, 95.0), (2, 80.0), (3, 65.0)):
        legs, half, yc = u_shape(zc)
        hit = sum(jig.common(s).Volume for s in legs + [half])
        bottom = zc - v["LEG_HALF"] - v["BUN_HX"]
        check(hit < 0.01 and abs(bottom - v[f"TICK_Z{k}"]) < 0.05 and bottom > v["FOOT_T"] + 1.0 and zc + 0.01 < v["LOW_Z0"],
              f"depth {k}: U centre Z {zc:.0f}, its bottom (the bundle's outer edge) at Z {bottom:.1f} = tick {k}, "
              f"{bottom - v['FOOT_T']:.1f} over the foot; the bundle clear of the jig ({hit:.2f} mm3; its 5.1 x 9.2 drawn as 5.1 round)")
    # the jig's back to the bundle: the bundle hangs TUN_FLOOR + clearance off the plate
    check(yc - v["BUN_HY"] - v["PLATE_T"] >= 1.5, f"the bundle hangs {yc - v['BUN_HY'] - v['PLATE_T']:.2f} mm off the plate's face")
    rails = (v["LEG_HALF"] + tw) * 2
    check(abs(rails - (2 * v["LEG_HALF"] + 2 * v["BUN_HX"] + 2 * v["TUN_CX"])) < 1e-6,
          f"the outer rails' inner faces {rails:.1f} apart: the bundle's outer edges ({2 * v['LEG_HALF'] + 2 * v['BUN_HX']:.1f}) + {v['TUN_CX']:g} a side")
    # print: lying on the plate's back face (Y 0 -> the bed), chamfered for it
    prof = printchamfer.profile(os.path.join(REPO, "cad/data/print-profile.json"))
    jig_c, info = printchamfer.chamfer(jig, V(0, -1, 0), **prof)
    check(not info.get("failed"), f"print chamfers: {info['bottom']} bed edges, {info['top']} top edges, failed {info.get('failed')}")
    check(jig_c.isValid() and len(jig_c.Solids) == 1, "the chamfered jig is one valid solid")
    baked = doc.addObject("Part::Feature", "Baked_Jig"); baked.Shape = jig_c
    baked.Label = "Baked_Jig (tunnel roofs peaked, print chamfers; as used: X across, Z up)"
    doc.License, doc.LicenseURL, doc.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
    doc.recompute()
    doc.saveAs(os.path.join(OUT, "dancer_u_pull_jig.FCStd"))
    jig_c.exportStep(os.path.join(OUT, "jig.step"))
    pr = jig_c.copy(); pr.rotate(V(0, 0, 0), V(1, 0, 0), 90)      # use Y -> print Z: the plate's back on the bed
    pr.translate(V(-pr.BoundBox.Center.x, -pr.BoundBox.Center.y, -pr.BoundBox.ZMin))
    bb = pr.BoundBox
    bed = json.load(open(os.path.join(REPO, "cad/data/print-profile.json")))["bed_mm"]
    check(bb.XLength <= bed[0] - 10 and bb.YLength <= bed[1] - 10,
          f"fits the {bed[0]} x {bed[1]} bed with 5 mm a side: {bb.XLength:.0f} x {bb.YLength:.0f}, {bb.ZLength:.0f} tall")
    hang = floating.hanging_edges(pr, bb.ZMin)
    check(not hang, f"no edge prints in mid air held only at its ends: {hang}")
    stl = os.path.join(OUT, "jig.stl"); pr.exportStl(stl)
    fl = floating.floating_starts(*floating.stl_triangles(stl), tol=0.01)
    check(not fl, f"jig.stl: no region starts in mid air: {fl}")
    grams = jig_c.Volume / 1000 * 1.27
    log(f"info the jig ~{grams:.0f} g in PETG; weigh it on the scale anyway (the test uses the scale's number)")
    if os.environ.get("UJIG_SLICE", "1") != "0":
        import importlib.util, subprocess
        sp = importlib.util.spec_from_file_location("slice_check", os.path.join(REPO, "platform/parts/slice-check.py"))
        sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc)
        sd = os.path.join(OUT, "slice")
        env = {k: x for k, x in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH", "LD_PRELOAD",
                                                                "QT_PLUGIN_PATH", "APPDIR", "APPIMAGE")}
        r = subprocess.run(["/usr/bin/env", "python3", os.path.join(REPO, "platform/parts/slice-check.py"), stl, "--out", sd],
                           capture_output=True, text=True, env=env)
        log("slice-check:", r.stdout.strip().replace("\n", "\n  "))
        gc = os.path.join(sd, "jig.gcode")
        if r.returncode or not os.path.exists(gc):
            check(False, f"the jig slices: slice-check failed ({r.returncode}) {r.stderr.strip()[-300:]}")
        else:
            g = sc.parse_gcode(open(gc, encoding="utf-8", errors="replace").read())
            to_stl, turn = sc.to_stl_map(sc.stl_points(stl), g["segments"])
            br = sc.bridges(g["segments"], to_stl)
            for bz, bx_, by_, bl in br: log(f"  Orca bridge at Z {bz}, X {bx_[0]}..{bx_[1]}, Y {by_[0]}..{by_[1]}: lines up to {bl} mm")
            long_ = [x for x in br if x[3] > BRIDGE_MAX]
            check(not long_, f"the jig slices (Orca, Neptune presets) with no bridge line over {BRIDGE_MAX} mm: {long_}")
    # a render set: the jig with the bundle in its U at depth 2
    asm = os.path.join(OUT, "assembled"); os.makedirs(asm, exist_ok=True)
    legs, half, yc = u_shape(80.0)
    zt = Part.makeCylinder(3.5, 3.0, V(-v["LEG_HALF"], yc, v["UP_Z1"]), V(0, 0, 1))
    items = [("jig", jig_c, "printed"), ("bundle", legs[0].fuse([legs[1], half]), "accent"), ("zip_tie_stop", zt, "hardware")]
    json.dump([{"file": n + ".stl", "label": n, "role": role} for n, s, role in items], open(os.path.join(asm, "parts.json"), "w"))
    for n, s, role in items: s.exportStl(os.path.join(asm, n + ".stl"))
    # the same as a model for fc-viewer: the jig, the bundle at depth 2 (drawn 5.1 round), the exit leg's zip-tie stop
    ad = FreeCAD.newDocument("DancerUPullJigAssembled")
    ad.License, ad.LicenseURL, ad.CreatedBy = doc.License, doc.LicenseURL, doc.CreatedBy
    for n, s, lab in ((0, jig_c, "Jig (print it lying on its back plate)"),
                      (1, items[1][1], "Bundle in its U at depth 2 (stand-in: the real one is 9.2 x 5.1)"),
                      (2, zt, "Zip tie round the bundle: the exit leg's stop")):
        f = ad.addObject("Part::Feature", f"P{n}"); f.Shape = s; f.Label = lab
    ad.recompute(); ad.saveAs(os.path.join(OUT, "dancer_u_pull_jig_assembled.FCStd"))
    log("dancer U pull jig:", "OK" if not problems else f"{len(problems)} PROBLEMS")


try:
    main()
except Exception:
    log(traceback.format_exc())
os._exit(0)
