# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312, the U row's roof exits: a plain vertical clamp on the roof per tool, first concept (r1).
#
# Run:  ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/roof_clamp_u_fc.py      (~2 min; opens lite-91, saves nothing in it)
# Out ($ROOF_CLAMP_OUT, default ~/Documents/VT350/parts/roof-clamp-u): roof_clamp_u.FCStd (the five clamps with their
#     screws, the bundles, and the roof round them from lite-91 with the new holes cut), a STEP per part and slot.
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
#    on its back face (up -Y), so the half bores open upward.
# Bores: tube 4.12 / cable 5.1 (lite-36's measures) + 0.1, centres touching (no wall between: the halves squeeze
# both), split 0.3 so the screws squeeze them. Under the clamp the bundle passes a stadium hole (1 mm clear all round)
# in the roof panel, the felt strip and its liners (and a 5.5 hole in the panel for each M5): nothing moves there.
# Checks (fails the run): each part one valid solid; the flange on the roof's top; the bores on the leg's line; the M5
# in the slot (clear of the 4040's solid), 5 mm into it; the M3s through their inserts; the insert walls; nothing of
# lite-91 hit (but the roof and felt it cuts, the old 45-deg clamps and the old bundle routes, which go); the bundle
# clear of the cut roof by the hole's clearance; neighbours apart; print chamfers and teardrops none missed.
# Plain solids (a concept for the owner's look); the editable history comes when the owner accepts the shape.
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
BAR_Y0, BAR_Y1, BAR_Z1, SLOT_Y = 480.0, 520.0, 690.0, 490.0       # the rear top 4040, its front top slot
R_T, R_C, BORE, SPLIT = 4.12 / 2, 5.1 / 2, 0.05, 0.15
TX, CX = -(R_T + R_C) / 2 - (R_C - R_T) / 2, (R_T + R_C) / 2 - (R_C - R_T) / 2   # tube -X, cable +X; outside edges +-4.61
HOLE_CLR = 1.0
D = dict(FL_HW=22.0, FL_Y0=455.0, FL_Y1=500.0, FL_T=4.0, FL_R=4.0,
         BLK_HW=13.0, BLK_D=11.0, CAP_D=9.0, TOP=30.0, BLK_R=3.0, CAP_LIFT=0.5,
         M5_DX=15.0, M5_D=5.5, M5_L=12.0, M5_HEAD=8.5, M5_HH=5.0,
         M3_DX=8.6, M3_Z=15.0, M3_D=3.4, M3_L=12.0, M3_HEAD=5.5, M3_HH=3.0, M3_CB=6.0, M3_CBD=3.0,
         INS_D=4.0, INS_L=5.7, INS_HOLE=7.0)
OLD = re.compile(r"^Roof exit clamp |^Bowden |^O2S USB cable |^Sweep stand-in for (Bowden|O2S)")
CUT = re.compile(r"^Roof panel \(3 mm\)|^Roof felt strip")


def main():
    import FreeCAD, Part, printchamfer, teardrop as td
    V = FreeCAD.Vector
    fails = []
    def check(ok, msg):
        log(("ok    " if ok else "FAIL  ") + msg)
        if not ok: fails.append(msg)
    prof = os.path.join(REPO, "cad/data/print-profile.json")
    CH, TD = printchamfer.profile(prof), td.profile(prof)
    z0, ztop = ROOF_TOP + D["FL_T"], ROOF_TOP + D["FL_T"] + D["TOP"]

    def rbox(x0, x1, y0, y1, za, zb, r, edges):
        """a box with its vertical edges at the named corners ('-+' = x0,y1 ...) rounded r"""
        b = Part.makeBox(x1 - x0, y1 - y0, zb - za, V(x0, y0, za))
        want = []
        for e in b.Edges:
            p, q = e.Vertexes[0].Point, e.Vertexes[1].Point
            if abs(p.x - q.x) > 1e-6 or abs(p.y - q.y) > 1e-6: continue
            k = ("-" if abs(p.x - x0) < 1e-6 else "+") + ("-" if abs(p.y - y0) < 1e-6 else "+")
            if k in edges: want.append(e)
        return b.makeFillet(r, want) if want else b

    def bores(x, za, zb, grow=BORE):
        return Part.makeCylinder(R_T + grow, zb - za, V(x + TX, LEG_Y, za)).fuse(Part.makeCylinder(R_C + grow, zb - za, V(x + CX, LEG_Y, za)))

    def stadium(x, za, zb):
        x0, x1 = x + TX - R_T - HOLE_CLR, x + CX + R_C + HOLE_CLR; r = R_C + HOLE_CLR
        s = Part.makeBox(x1 - x0 - 2 * r, 2 * r, zb - za, V(x0 + r, LEG_Y - r, za))
        return s.fuse([Part.makeCylinder(r, zb - za, V(x0 + r, LEG_Y, za)), Part.makeCylinder(r, zb - za, V(x1 - r, LEG_Y, za))]).removeSplitter()

    def build(x):
        f = rbox(x - D["FL_HW"], x + D["FL_HW"], D["FL_Y0"], D["FL_Y1"], ROOF_TOP, z0, D["FL_R"], ("--", "-+", "+-", "++"))
        blk = rbox(x - D["BLK_HW"], x + D["BLK_HW"], LEG_Y - D["BLK_D"], LEG_Y - SPLIT, z0 - 0.01, ztop, D["BLK_R"], ("--", "+-"))
        base = f.fuse(blk).removeSplitter()
        try:
            jn = [e for e in base.Edges if abs(e.BoundBox.ZMin - z0) < 1e-6 and abs(e.BoundBox.ZMax - z0) < 1e-6
                  and e.BoundBox.YMax < LEG_Y - SPLIT - 1e-6 and abs(e.BoundBox.XMin - x) < D["BLK_HW"] + 1e-6 and abs(e.BoundBox.XMax - x) < D["BLK_HW"] + 1e-6]
            base = base.makeFillet(2.0, jn)
        except Exception as ex: log(f"  slot x {x}: the block-flange blend refused ({ex}); left sharp")
        base = base.cut(bores(x, ROOF_TOP - 1, ztop + 1))
        for s in (-1, 1):
            base = base.cut(Part.makeCylinder(D["M5_D"] / 2, D["FL_T"] + 2, V(x + s * D["M5_DX"], SLOT_Y, ROOF_TOP - 1)))
            base = base.cut(Part.makeCylinder(D["INS_D"] / 2, D["INS_HOLE"], V(x + s * D["M3_DX"], LEG_Y - SPLIT + 0.01, z0 + D["M3_Z"]), V(0, -1, 0)))
        cap = rbox(x - D["BLK_HW"], x + D["BLK_HW"], LEG_Y + SPLIT, LEG_Y + D["CAP_D"], z0 + D["CAP_LIFT"], ztop, D["BLK_R"], ("-+", "++"))
        cap = cap.cut(bores(x, z0 - 1, ztop + 1))
        for s in (-1, 1):
            c = V(x + s * D["M3_DX"], LEG_Y + D["CAP_D"] + 0.01, z0 + D["M3_Z"])
            cap = cap.cut(Part.makeCylinder(D["M3_D"] / 2, D["CAP_D"] + 1, c, V(0, -1, 0)))
            cap = cap.cut(Part.makeCylinder(D["M3_CB"] / 2, D["M3_CBD"] + 0.01, c, V(0, -1, 0)))
        return base.removeSplitter(), cap.removeSplitter()

    def screws(x):
        """stand-ins at the outside size: M5x12 SHCS (head on the flange), M3x12 SHCS (head in its counterbore), inserts"""
        out = []
        for s in (-1, 1):
            p = V(x + s * D["M5_DX"], SLOT_Y, z0)
            out.append((f"M5x12 SHCS {'L' if s < 0 else 'R'}", Part.makeCylinder(D["M5_HEAD"] / 2, D["M5_HH"], p).fuse(Part.makeCylinder(2.5, D["M5_L"], p, V(0, 0, -1)))))
            hb = V(x + s * D["M3_DX"], LEG_Y + D["CAP_D"] - D["M3_CBD"], z0 + D["M3_Z"])
            out.append((f"M3x12 SHCS {'L' if s < 0 else 'R'}", Part.makeCylinder(D["M3_HEAD"] / 2, D["M3_HH"], hb, V(0, 1, 0)).fuse(Part.makeCylinder(1.5, D["M3_L"], hb, V(0, -1, 0)))))
            out.append((f"M3 heat-set insert {'L' if s < 0 else 'R'}", Part.makeCylinder(D["INS_D"] / 2, D["INS_L"], V(x + s * D["M3_DX"], LEG_Y - SPLIT, z0 + D["M3_Z"]), V(0, -1, 0))))
        return out

    # the parts
    parts = {}
    for n, x in EXIT_X.items():
        base, cap = build(x)
        log(f"slot {n} X {x}: base {base.Volume:.0f} mm3, cap {cap.Volume:.0f} mm3")
        base_c, ib = printchamfer.chamfer(base, V(0, 0, 1), CH["bottom"], CH["top"], CH["step"])
        base_c, tb = td.teardrop(base_c, V(0, 0, 1), **TD)
        cap_c, ic = printchamfer.chamfer(cap, V(0, -1, 0), CH["bottom"], CH["top"], CH["step"])
        cap_c, tc = td.teardrop(cap_c, V(0, -1, 0), **TD)
        log(f"  chamfers base {ib['bottom']}+{ib['top']} (reduced {len(ib['reduced'])}, failed {len(ib.get('failed', []))}), cap {ic['bottom']}+{ic['top']}; "
            f"teardrops base {[(r['kind'], r['action']) for r in tb if r['action'] not in ('none',)]}, cap {[(r['kind'], r['action']) for r in tc if r['action'] not in ('none',)]}")
        for nm, s0, s1, up in (("base", base, base_c, V(0, 0, 1)), ("cap", cap, cap_c, V(0, -1, 0))):
            check(s1.isValid() and len(s1.Solids) == 1, f"slot {n} {nm}: one valid solid ({len(s1.Solids)})")
            left = printchamfer.unchamfered(s0, s1, up, CH["bottom"], CH["top"], CH["step"])
            check(not left, f"slot {n} {nm}: no print chamfer missed ({len(left)} left)")
            miss = td.missing(s1, up, **TD)
            check(not miss, f"slot {n} {nm}: every bridged bore has its point ({len(miss)} without)")
        parts[n] = dict(x=x, base=base_c, cap=cap_c, screws=screws(x), hole=stadium(x, FELT_BOT - 1, ROOF_TOP + 0.01).fuse([Part.makeCylinder(D["M5_D"] / 2, ROOF_TOP - FELT_BOT + 2, V(x + s * D["M5_DX"], SLOT_Y, FELT_BOT - 1)) for s in (-1, 1)]),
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
            # M3 into the insert: screw tip past the split face
            into = D["M3_L"] - (D["CAP_D"] - D["M3_CBD"] - SPLIT) - 2 * SPLIT
            check(into >= D["INS_L"] and into <= D["INS_HOLE"] - 0.5, f"slot {n} M3 {'LR'[s > 0]}: {into:.2f} into the base (insert {D['INS_L']}, hole {D['INS_HOLE']})")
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
            shank = Part.makeCylinder(2.5, D["M5_L"] - D["FL_T"] - (ROOF_TOP - ROOF_BOT), V(p["x"] + s * D["M5_DX"], SLOT_Y, ROOF_BOT), V(0, 0, -1))
            inbar = shank.common(bar[0]).Volume if bar else -1
            depth = D["M5_L"] - D["FL_T"] - (ROOF_TOP - ROOF_BOT)
            check(bar and inbar < 1e-3 and BAR_Y0 < SLOT_Y < BAR_Y1, f"slot {n} M5 {'LR'[s > 0]}: {depth:.1f} into the 4040's top slot, clear of its solid ({inbar:.3f} mm3)")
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
            o = out.addObject("Part::Feature", f"{nm}{n}"); o.Label = f"Roof clamp {nm} slot {n} (U row r1, printed, vt350, GPL-3.0-or-later)"; o.Shape = p[nm]
            p[nm].exportStep(os.path.join(OUT, f"roof_clamp_u_{nm}_{n}.step"))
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
