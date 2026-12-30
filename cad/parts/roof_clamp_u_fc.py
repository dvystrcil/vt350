# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312, the U row's roof exits: a plain vertical clamp on the roof per tool (r2: the editable history, sliced).
#
# Run:  ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/roof_clamp_u_fc.py      (~3 min; opens lite-91, saves nothing in it)
#       ROOF_CLAMP_FROM=<an edited roof_clamp_u_history.FCStd> ...   rebuilds from the owner's edit (its sheet, its sketches)
# Out ($ROOF_CLAMP_OUT, default ~/Documents/VT350/parts/roof-clamp-u):
#   roof_clamp_u_history.FCStd  the parts' history: the sheet "Params", the bodies "Base" and "Cap" (sketches, pads,
#                               pockets), each in its own frame (origin on the bundle's line at the roof's top / the
#                               cap's bottom), and the print-prepared solids beside them (Baked_Base, Baked_Cap)
#   roof_clamp_u.FCStd          the five clamps in place with their screws, the bundles, and the roof round them from
#                               lite-91 with the new holes cut; a STEP per part (in place, slot 3)
#   roof_clamp_u_{base,cap}.stl as printed (the five tools' parts are the same: print 5 of each), sliced into slice/
# Log: cad/data/logs/roof_clamp_u.log
#
# The U row (owner 2026-12-09, #312 comment-7575992918): each tool's static leg hangs plumb from the roof at
# (EXIT_X[slot], LEG_Y) to its clock wheel; it is clamped, so it goes nowhere (owner 2026-12-08: "if its clamped at the
# top its going nowhere"). On the leg the bundle's PTFE 4 and O2S cable lie side by side in the wheel's plane (X): the
# cable on the wheel's side (+X), the tube outside (-X). Above the roof the tube goes on to the EMU and the cable to
# the Hexa (their routes up there are a later pass: emu-N and lite-82's search).
#
# Per tool, two printed parts:
#  - BASE: a flange flat on the roof panel (Z 693), 2 x M5x12 SHCS through it and the roof panel into drop-in T-nuts in
#    the rear top 4040's front top slot (Y 490, as lite-36's clamp); the front half of the clamp stands on it, its
#    split face at LEG_Y, the bores' front halves in it, two M3 heat-set inserts (horizontal, along Y). Prints flange
#    down (up +Z).
#  - CAP: the back half of the clamp, 2 x M3x12 SHCS through it into the base's inserts, heads in counterbores. Prints
#    on its back face (up -Y), so the half bores open upward. Its back corners are sharp (the bed's 0.5 chamfer):
#    R3 there overhung the bed and Orca supported it; on its split face the half bores bridged 5.5 mm.
# Bores: tube 4.12 / cable 5.1 (lite-36's measures) + 0.1, centres touching (no wall between: the halves squeeze
# both), split 0.3 so the screws squeeze them. Under the clamp the bundle passes a stadium hole (1 mm clear all round)
# in the roof panel, the felt strip and its liners (and a 5.5 hole in the panel for each M5): nothing moves there.
# Checks (fails the run): each part one valid solid; the flange on the roof's top; the bores on the leg's line; the M5
# in the slot (clear of the 4040's solid), 5 mm into it; the M3s through their inserts; the insert walls; nothing of
# lite-91 hit (but the roof and felt it cuts, the old 45-deg clamps and the old bundle routes, which go); the bundle
# clear of the cut roof by the hole's clearance; neighbours apart; print chamfers and teardrops none missed.
# The owner accepted the shape (2026-12-10: "looks good"), so it is built as a history (fc-print-preflight/print_preflight/chain/paramdoc.py):
# outlines, bores and holes are sketches on the sheet; the cast rounds of the outline are in the sketches; the blend
# where the block meets the flange, the print chamfers and the teardrops are baked onto the result, outside the tree.
import math, os, re, sys, traceback

REPO = os.environ.get("VT350_REPO", os.getcwd())
sys.path[:0] = [os.path.join(REPO, "platform/freecad")]
OUT = os.environ.get("ROOF_CLAMP_OUT", os.path.expanduser("~/Documents/VT350/parts/roof-clamp-u"))
MODEL = os.environ.get("ROOF_CLAMP_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-91.FCStd"))
LOG = os.path.join(REPO, "cad/data/logs/roof_clamp_u.log")
_log = open(LOG, "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()

EXIT_X = {1: -472.8, 2: -393.6, 3: -314.4, 4: -228.2, 5: -149.0}   # the U row's static legs (#312 comment-7543378872)
LEG_Y = 474.0
ROOF_TOP, ROOF_BOT, FELT_BOT = 693.0, 690.0, 679.0                 # lite-91: panel + paint top, panel bottom, felt strip liner bottom
BAR_Y0, BAR_Y1 = 480.0, 520.0                                     # the rear top 4040 (its front top slot at Y 490)
HOLE_CLR = 1.0
PARAMS = {       # the sheet: each part in its own frame, X across, Y back from the split (the leg's line), Z up
    "TUBE_D": (4.12, "PTFE outside diameter (lite-36's measure)"), "CABLE_D": (5.1, "O2S cable diameter"),
    "BORE_CLR": (0.05, "bore radius over the tube's / cable's"), "SPLIT": (0.15, "each half's face off the leg's line"),
    "FL_HW": (22.0, "flange half width"), "FL_Y0": (-19.0, "flange front edge"), "FL_Y1": (26.0, "flange back edge"),
    "FL_T": (4.0, "flange thickness"), "FL_R": (4.0, "flange corner round"),
    "BLK_HW": (13.0, "clamp half width"), "BLK_D": (11.0, "base's half: depth in front of the leg's line"),
    "CAP_D": (9.0, "cap's depth behind the leg's line"), "CL_H": (30.0, "clamp height over the flange"),
    "BLK_R": (3.0, "clamp's outside corner round"), "CAP_LIFT": (0.5, "cap's bottom over the flange"),
    "M5_DX": (15.0, "M5 either side of the leg"), "SLOT_DY": (16.0, "M5 behind the leg's line: the 4040's front top slot"),
    "M5_D": (5.5, "M5 clearance hole"), "M3_DX": (8.6, "M3 either side of the leg"),
    "M3_Z": (15.0, "M3 height over the flange's top"), "M3_D": (3.4, "M3 clearance hole"),
    "M3_CB": (6.0, "M3 head counterbore diameter"), "M3_CBD": (3.0, "M3 counterbore depth"),
    "INS_D": (4.0, "heat-set insert hole diameter"), "INS_HOLE": (7.0, "insert hole depth from the base's face"),
}
D = {k: v for k, (v, _) in PARAMS.items()}
HW = dict(M5_L=12.0, M5_HEAD=8.5, M5_HH=5.0, M3_L=12.0, M3_HEAD=5.5, M3_HH=3.0, INS_L=5.7)   # bought parts, not on the sheet
OLD = re.compile(r"^Roof exit clamp |^Bowden |^O2S USB cable |^Sweep stand-in for (Bowden|O2S)")
CUT = re.compile(r"^Roof panel \(3 mm\)|^Roof felt strip")


def history(doc):
    """the sheet and the two bodies (paramdoc), each in its own frame; -> (Params, Base, Cap)"""
    import preflight
    import FreeCAD, paramdoc as pd
    V = FreeCAD.Vector
    P = pd.params(doc, PARAMS)
    xy = lambda z=0.0: pd.frame(V(0, 0, z), V(1, 0, 0), V(0, 1, 0))
    xz = lambda y=0.0: pd.frame(V(0, y, 0), V(1, 0, 0), V(0, 0, 1))      # normal -Y
    def at(sk, axis, ref):                                                # a sketch's origin bound to the sheet
        b = sk.Placement.Base; setattr(b, axis, ref.value); sk.Placement.Base = b
        sk.setExpression(f".Placement.Base.{axis}", ref.expr)
        return sk
    t_at, c_at = -P.CABLE_D / 2, P.TUBE_D / 2                            # tube -X, cable +X, touching
    t_r, c_r = P.TUBE_D / 2 + P.BORE_CLR, P.CABLE_D / 2 + P.BORE_CLR
    # BASE: frame origin on the leg's line at the roof's top
    base = doc.addObject("PartDesign::Body", "Base"); base.Label = "Base (roof clamp, U row)"
    fl = pd.outline(base, "Flange", xy(), [((-P.FL_HW, P.FL_Y0), P.FL_R), ((P.FL_HW, P.FL_Y0), P.FL_R),
                                           ((P.FL_HW, P.FL_Y1), P.FL_R), ((-P.FL_HW, P.FL_Y1), P.FL_R)])
    pd.pad(base, fl, P.FL_T, name="Flange_pad")
    blk = at(pd.outline(base, "Block", xy(D["FL_T"]), [((-P.BLK_HW, -P.BLK_D), P.BLK_R), ((P.BLK_HW, -P.BLK_D), P.BLK_R),
                                                       ((P.BLK_HW, -P.SPLIT), None), ((-P.BLK_HW, -P.SPLIT), None)]), "z", P.FL_T)
    pd.pad(base, blk, P.CL_H, name="Block_pad")
    pd.pocket(base, pd.circles(base, "Tube_bore", xy(), [(t_at, 0.0)], t_r), name="Tube_bore")
    pd.pocket(base, pd.circles(base, "Cable_bore", xy(), [(c_at, 0.0)], c_r), name="Cable_bore")
    pd.pocket(base, pd.circles(base, "M5_holes", xy(), [(-P.M5_DX, P.SLOT_DY), (P.M5_DX, P.SLOT_DY)], P.M5_D / 2), name="M5_holes")
    ins = pd.circles(base, "Insert_holes", xz(), [(-P.M3_DX, P.FL_T + P.M3_Z), (P.M3_DX, P.FL_T + P.M3_Z)], P.INS_D / 2)
    pd.pocket(base, ins, depth=P.INS_HOLE + P.SPLIT, reversed=True, name="Insert_holes")
    # CAP: frame origin on the leg's line at the cap's bottom
    cap = doc.addObject("PartDesign::Body", "Cap"); cap.Label = "Cap (roof clamp, U row)"
    co = pd.outline(cap, "Cap_outline", xy(), [((-P.BLK_HW, P.SPLIT), None), ((P.BLK_HW, P.SPLIT), None),
                                              ((P.BLK_HW, P.CAP_D), None), ((-P.BLK_HW, P.CAP_D), None)])   # sharp: the print bed's side
    pd.pad(cap, co, P.CL_H - P.CAP_LIFT, name="Cap_pad")
    pd.pocket(cap, pd.circles(cap, "Tube_bore", xy(), [(t_at, 0.0)], t_r), name="Tube_bore_cap")
    pd.pocket(cap, pd.circles(cap, "Cable_bore", xy(), [(c_at, 0.0)], c_r), name="Cable_bore_cap")
    m3 = [(-P.M3_DX, P.M3_Z - P.CAP_LIFT), (P.M3_DX, P.M3_Z - P.CAP_LIFT)]
    pd.pocket(cap, pd.circles(cap, "M3_holes", xz(), m3, P.M3_D / 2), name="M3_holes")
    cb = at(pd.circles(cap, "M3_counterbores", xz(D["CAP_D"]), m3, P.M3_CB / 2), "y", P.CAP_D)
    pd.pocket(cap, cb, depth=P.M3_CBD, reversed=True, name="M3_counterbores")
    doc.recompute()
    return P, base, cap


def main():
    import preflight
    import FreeCAD, Part, printchamfer, teardrop as td, floating
    V = FreeCAD.Vector
    fails = []
    def check(ok, msg):
        log(("ok    " if ok else "FAIL  ") + msg)
        if not ok: fails.append(msg)
    prof = os.path.join(REPO, "cad/data/print-profile.json")
    CH, TD = printchamfer.profile(prof), td.profile(prof)
    os.makedirs(OUT, exist_ok=True)

    # the history: built, or the owner's edit read back (its sheet drives the checks' numbers)
    src = os.environ.get("ROOF_CLAMP_FROM")
    if src:
        hdoc = FreeCAD.openDocument(src); hdoc.recompute()
        sheet = hdoc.getObject("Params"); changed = []
        for k in PARAMS:
            v = float(sheet.get(k))
            if abs(v - D[k]) > 1e-9: changed.append(f"{k} {D[k]:g} -> {v:g}"); D[k] = v
        base_b, cap_b = hdoc.getObject("Base"), hdoc.getObject("Cap")
        log(f"history from {src}; sheet changes: {changed or 'none'}")
    else:
        hdoc = FreeCAD.newDocument("roof_clamp_u_history")
        hdoc.License, hdoc.LicenseURL, hdoc.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
        _, base_b, cap_b = history(hdoc)
    for b in (base_b, cap_b):
        sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]
        bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
        check(not bad, f"{b.Name} history: every sketch fully constrained, no conflicts ({bad or len(sk)} sketches)")
        broken = [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]
        check(not broken, f"{b.Name} history: every feature recomputes ({broken or len(b.Group)} objects)")
    R_T, R_C, BORE, SPLIT = D["TUBE_D"] / 2, D["CABLE_D"] / 2, D["BORE_CLR"], D["SPLIT"]
    TX, CX = -R_C, R_T
    z0, ztop = ROOF_TOP + D["FL_T"], ROOF_TOP + D["FL_T"] + D["CL_H"]
    base_h, cap_h = base_b.Shape.copy(), cap_b.Shape.copy()
    log(f"history: base {base_h.Volume:.0f} mm3, cap {cap_h.Volume:.0f} mm3")
    # the history's holes are where they should be (a reversed pocket goes the wrong way silently)
    for nm, sh, pts in (("base", base_h, [V(s * D["M3_DX"], -SPLIT - D["INS_HOLE"] + 0.3, D["FL_T"] + D["M3_Z"]) for s in (-1, 1)]
                                         + [V(s * D["M5_DX"], D["SLOT_DY"], D["FL_T"] / 2) for s in (-1, 1)]),
                        ("cap", cap_h, [V(s * (D["M3_DX"] + D["M3_CB"] / 2 - 0.3), D["CAP_D"] - D["M3_CBD"] + 0.3, D["M3_Z"] - D["CAP_LIFT"]) for s in (-1, 1)]
                                       + [V(s * D["M3_DX"], SPLIT + 0.5, D["M3_Z"] - D["CAP_LIFT"]) for s in (-1, 1)])):
        inside = [p for p in pts if sh.isInside(p, 1e-6, True)]
        check(not inside, f"{nm} history: the screw and insert holes are open where they belong ({len(inside)} filled)")

    # print preparation, baked (outside the tree): the block-flange blend, print chamfers, teardrops
    try:
        jn = [e for e in base_h.Edges if abs(e.BoundBox.ZMin - D["FL_T"]) < 1e-6 and abs(e.BoundBox.ZMax - D["FL_T"]) < 1e-6
              and e.BoundBox.YMax < -SPLIT - 1e-6 and e.BoundBox.XMin > -D["BLK_HW"] - 1e-6 and e.BoundBox.XMax < D["BLK_HW"] + 1e-6]
        base_r = base_h.makeFillet(2.0, jn); check(base_r.isValid(), f"base: the block-flange blend R 2 ({len(jn)} edges)")
    except Exception as ex:
        base_r = base_h; check(False, f"base: the block-flange blend refused ({ex})")
    UPB, UPC = V(0, 0, 1), V(0, -1, 0)
    base_c, ib = printchamfer.chamfer(base_r, UPB, CH["bottom"], CH["top"], CH["step"])
    base_c, tb = td.teardrop(base_c, UPB, **TD)
    # the insert holes lie flat in print: the profile's shallow point (apex 0.2) leaves a 4 mm ceiling hanging
    # (floating.hanging_edges found it), and at 45 deg Orca still supported the hole: flanks at 55 deg from horizontal,
    # tangent to the circle, so no wall of the hole overhangs more than 35 deg
    ri = D["INS_D"] / 2; steep = ri / math.cos(math.radians(55)) - ri
    for s in (-1, 1):
        base_c = base_c.cut(td.point(V(s * D["M3_DX"], -SPLIT + 0.01, D["FL_T"] + D["M3_Z"]), V(0, -1, 0), UPB, ri, D["INS_HOLE"], steep))
    base_c = base_c.removeSplitter()
    cap_c, ic = printchamfer.chamfer(cap_h, UPC, CH["bottom"], CH["top"], CH["step"])
    cap_c, tc = td.teardrop(cap_c, UPC, **TD)
    log(f"chamfers base {ib['bottom']}+{ib['top']} (reduced {len(ib['reduced'])}), cap {ic['bottom']}+{ic['top']}; "
        f"teardrops base {[(r['kind'], r['action']) for r in tb if r['action'] != 'none']}, cap {[(r['kind'], r['action']) for r in tc if r['action'] != 'none']}")
    for nm, s0, s1, up in (("base", base_r, base_c, UPB), ("cap", cap_h, cap_c, UPC)):
        check(s1.isValid() and len(s1.Solids) == 1, f"{nm}: one valid solid ({len(s1.Solids)}, {s1.Volume:.0f} mm3)")
        left = printchamfer.unchamfered(s0, s1, up, CH["bottom"], CH["top"], CH["step"])
        check(not left, f"{nm}: no print chamfer missed ({len(left)} left)")
        miss = td.missing(s1, up, **TD)
        check(not miss, f"{nm}: every bridged bore has its point ({len(miss)} without)")
    for nm, o in (("Baked_Base", base_c), ("Baked_Cap", cap_c)):
        f = hdoc.getObject(nm) or hdoc.addObject("Part::Feature", nm); f.Shape = o
        f.Label = f"{nm} (print-prepared: blend, chamfers, teardrops; regenerate with the script, don't edit)"
    hdoc.recompute(); hdoc.saveAs(os.path.join(OUT, "roof_clamp_u_history.FCStd"))
    log(f"saved {os.path.join(OUT, 'roof_clamp_u_history.FCStd')}")

    # as printed: STLs, hanging edges, slice
    rot = FreeCAD.Placement(V(0, 0, 0), FreeCAD.Rotation(V(1, 0, 0), -90))   # the cap's -Y up (its back face down)
    for nm, sh, pl in (("base", base_c, FreeCAD.Placement()), ("cap", cap_c, rot)):
        s = sh.copy(); s.Placement = pl.multiply(s.Placement)
        s.translate(V(0, 0, -s.BoundBox.ZMin))
        hang = floating.hanging_edges(s, 0.0)
        check(not hang, f"{nm} as printed: no edge hangs in the air ({len(hang)}: {hang})")
        import MeshPart
        m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.1)
        m.write(os.path.join(OUT, f"roof_clamp_u_{nm}.stl"))
    log(f"STLs in {OUT} (slice: platform/parts/slice-check.py, run after this script)")

    # in place: the frames moved to each tool's exit
    def placed(sh, x, z):
        s = sh.copy(); s.translate(V(x, LEG_Y, z)); return s

    def stadium(x, za, zb):
        x0, x1 = x + TX - R_T - HOLE_CLR, x + CX + R_C + HOLE_CLR; r = R_C + HOLE_CLR
        s = Part.makeBox(x1 - x0 - 2 * r, 2 * r, zb - za, V(x0 + r, LEG_Y - r, za))
        return s.fuse([Part.makeCylinder(r, zb - za, V(x0 + r, LEG_Y, za)), Part.makeCylinder(r, zb - za, V(x1 - r, LEG_Y, za))]).removeSplitter()

    def screws(x):
        """stand-ins at the outside size: M5x12 SHCS (head on the flange), M3x12 SHCS (head in its counterbore), inserts"""
        out = []
        for s in (-1, 1):
            p = V(x + s * D["M5_DX"], LEG_Y + D["SLOT_DY"], z0)
            out.append((f"M5x12 SHCS {'L' if s < 0 else 'R'}", Part.makeCylinder(HW["M5_HEAD"] / 2, HW["M5_HH"], p).fuse(Part.makeCylinder(2.5, HW["M5_L"], p, V(0, 0, -1)))))
            hb = V(x + s * D["M3_DX"], LEG_Y + D["CAP_D"] - D["M3_CBD"], z0 + D["M3_Z"])
            out.append((f"M3x12 SHCS {'L' if s < 0 else 'R'}", Part.makeCylinder(HW["M3_HEAD"] / 2, HW["M3_HH"], hb, V(0, 1, 0)).fuse(Part.makeCylinder(1.5, HW["M3_L"], hb, V(0, -1, 0)))))
            out.append((f"M3 heat-set insert {'L' if s < 0 else 'R'}", Part.makeCylinder(D["INS_D"] / 2, HW["INS_L"], V(x + s * D["M3_DX"], LEG_Y - SPLIT, z0 + D["M3_Z"]), V(0, -1, 0))))
        return out

    parts = {}
    for n, x in EXIT_X.items():
        parts[n] = dict(x=x, base=placed(base_c, x, ROOF_TOP), cap=placed(cap_c, x, z0 + D["CAP_LIFT"]), screws=screws(x),
                        hole=stadium(x, FELT_BOT - 1, ROOF_TOP + 0.01).fuse([Part.makeCylinder(D["M5_D"] / 2, ROOF_TOP - FELT_BOT + 2, V(x + s * D["M5_DX"], LEG_Y + D["SLOT_DY"], FELT_BOT - 1)) for s in (-1, 1)]),
                        bundle=Part.makeCylinder(R_T, 90, V(x + TX, LEG_Y, 640)).fuse(Part.makeCylinder(R_C, 90, V(x + CX, LEG_Y, 640))))

    # geometry of each clamp on its own
    for n, p in parts.items():
        x, base, cap = p["x"], p["base"], p["cap"]
        check(abs(base.BoundBox.ZMin - ROOF_TOP) < 1e-6, f"slot {n}: flange on the roof (Z {base.BoundBox.ZMin:.2f})")
        bun = p["bundle"]
        for nm, s in (("base", base), ("cap", cap)):
            d = s.distToShape(bun)[0]
            check(abs(d - BORE) < 0.02, f"slot {n} {nm}: bores on the leg's line, {d:.3f} off the bundle (bore {BORE})")
        ov = base.common(cap).Volume
        check(ov < 1e-6, f"slot {n}: base and cap apart (overlap {ov:.4f} mm3, split {2 * SPLIT})")
        for nm, s in p["screws"]:
            for pn, ps in (("base", base), ("cap", cap)):
                o = s.common(ps).Volume
                check(o < 0.05, f"slot {n} {nm} clear of the {pn} ({o:.3f} mm3)")
        for s in (-1, 1):
            into = HW["M3_L"] - (D["CAP_D"] - D["M3_CBD"] - SPLIT) - 2 * SPLIT        # the screw's tip past the base's face
            check(into >= HW["INS_L"] and into <= D["INS_HOLE"] - 0.5, f"slot {n} M3 {'LR'[s > 0]}: {into:.2f} into the base (insert {HW['INS_L']}, hole {D['INS_HOLE']})")
            iw = Part.makeCylinder(D["INS_D"] / 2, D["INS_HOLE"], V(x + s * D["M3_DX"], LEG_Y - SPLIT, z0 + D["M3_Z"]), V(0, -1, 0))
            check(iw.distToShape(bun)[0] >= 1.5, f"slot {n} insert {'LR'[s > 0]}: wall to the bore {iw.distToShape(bun)[0] - BORE:.2f}")
            side = D["BLK_HW"] - D["M3_DX"] - D["INS_D"] / 2
            check(side >= 1.5, f"slot {n} insert {'LR'[s > 0]}: wall to the side {side:.2f}")
    xs = sorted(EXIT_X.values())
    gap = min(b - a for a, b in zip(xs, xs[1:])) - 2 * D["FL_HW"]
    check(gap >= 10, f"neighbouring flanges {gap:.1f} apart")

    # against lite-91
    doc = FreeCAD.openDocument(MODEL)
    box = FreeCAD.BoundBox(min(xs) - 40, 430, 600, max(xs) + 40, 540, 760)
    keep, cut, old = [], [], 0
    for o in doc.Objects:
        if not hasattr(o, "Shape") or o.TypeId in ("App::Part", "App::DocumentObjectGroup"): continue
        if o.InList and any(q.TypeId == "Part::Compound" for q in o.InList): continue
        try: s = Part.getShape(o, "", transform=True)
        except Exception: continue
        if s.isNull() or not s.Solids or s.BoundBox.XLength > 3000 or not s.BoundBox.intersect(box): continue
        if OLD.search(o.Label): old += 1; continue
        (cut if CUT.search(o.Label) else keep).append((o.Label, s))
    log(f"lite-91 ({os.path.basename(MODEL)}): {len(keep)} solids kept, {len(cut)} cut, {old} old clamps / routes left out")
    for n, p in parts.items():
        mine = [("base", p["base"]), ("cap", p["cap"])] + p["screws"]
        worst = None
        for nm, s in mine:
            for lab, k in keep + [(l, c.cut(p["hole"])) for l, c in cut]:
                if not s.BoundBox.intersect(k.BoundBox): continue
                v = s.common(k).Volume
                if v > 1e-3: worst = (nm, lab, v); check(False, f"slot {n} {nm} hits {lab} ({v:.3f} mm3)")
        if worst is None: check(True, f"slot {n}: clamp and screws hit nothing of lite-91")
        bar = [k for lab, k in keep if lab.startswith("4040 (1)004")]
        for s in (-1, 1):
            shank = Part.makeCylinder(2.5, HW["M5_L"] - D["FL_T"] - (ROOF_TOP - ROOF_BOT), V(p["x"] + s * D["M5_DX"], LEG_Y + D["SLOT_DY"], ROOF_BOT), V(0, 0, -1))
            inbar = shank.common(bar[0]).Volume if bar else -1
            depth = HW["M5_L"] - D["FL_T"] - (ROOF_TOP - ROOF_BOT)
            check(bar and inbar < 1e-3 and BAR_Y0 < LEG_Y + D['SLOT_DY'] < BAR_Y1, f"slot {n} M5 {'LR'[s > 0]}: {depth:.1f} into the 4040's top slot, clear of its solid ({inbar:.3f} mm3)")
        dmin = min(p["bundle"].distToShape(c.cut(p["hole"]))[0] for lab, c in cut if c.BoundBox.intersect(p["bundle"].BoundBox))
        check(dmin >= HOLE_CLR - 0.01, f"slot {n}: bundle {dmin:.2f} clear of the cut roof and felt")

    # save: the clamps, screws, bundles and the roof round them, cut
    os.makedirs(OUT, exist_ok=True)
    out = FreeCAD.newDocument("roof_clamp_u")
    holes = parts[1]["hole"].fuse([p["hole"] for p in list(parts.values())[1:]])
    for lab, c in cut:
        o = out.addObject("Part::Feature", "roof"); o.Label = lab + " (cut for the U row)"; o.Shape = c.cut(holes)
    for lab, k in keep:
        if re.search(r"^4040 \(1\)004|^Back panel \(5", lab):
            o = out.addObject("Part::Feature", "ctx"); o.Label = lab; o.Shape = k
    for n, p in parts.items():
        for nm in ("base", "cap"):
            o = out.addObject("Part::Feature", f"{nm}{n}"); o.Label = f"Roof clamp {nm} slot {n} (U row r2, printed, vt350, GPL-3.0-or-later)"; o.Shape = p[nm]
            if n == 3: p[nm].exportStep(os.path.join(OUT, f"roof_clamp_u_{nm}_inplace.step"))
        for nm, s in p["screws"]:
            o = out.addObject("Part::Feature", "scr"); o.Label = f"Roof clamp slot {n} {nm} (stand-in)"; o.Shape = s
        o = out.addObject("Part::Feature", f"bundle{n}"); o.Label = f"Bundle slot {n}: PTFE 4 (-X) + O2S cable 5.1 (+X), static leg"; o.Shape = p["bundle"]
    out.recompute(); out.saveAs(os.path.join(OUT, "roof_clamp_u.FCStd"))
    log(f"saved {os.path.join(OUT, 'roof_clamp_u.FCStd')}")
    log("OK" if not fails else f"FAILED: {len(fails)}")
    return not fails


try:
    ok = main()
except Exception:
    log(traceback.format_exc()); ok = False
_log.close()
os._exit(0 if ok else 1)
