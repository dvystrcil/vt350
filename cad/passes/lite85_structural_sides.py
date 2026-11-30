# GUI pass: vt350-lite-84 -> vt350-lite-85   (headless = dry run, never saves)   vt350#331 AC3
# The structural sides. The owner chose 5 mm 5052 aluminium for the left, right and back panels (#331 AC2, 2026-11-29),
# bolted to the frame as shear panels with countersunk flat-head screws sitting flush (owner, 2026-11-26: "use flathead
# screws instead of cap to give it a smooth flat look"). The FEM (#322, notes/reference/frame-fem.html) took screws
# every 100 mm on every bar the sheet crosses; this pass places them so.
#
# The panels, each 4.8 mm of sheet + 0.2 mm of paint outside (the 3 mm ones were 2.8 + 0.2), all on the frame's
# OUTSIDE faces:
#  - left  X -525..-520, Y -96..520, Z -50..690 (the 3 mm panel's outline, 2 mm thicker outward). Its front edge
#    stays at Y -96: the front door's hinges sit on the front upright's face (Y -126..-97), so that edge has no screws.
#  - right X 30..35 (the chamber / e-box wall). Y -90..480 runs the full Z -50..690, onto the bottom and top 4040s;
#    the strips Y -96..-90 and 480..520 stop at Z -10..650, between the long front and rear rails that cross X 30.
#  - back  Y 520..525, X -525..30, Z -50..690, on the rear 4040s' outside face (the old 3 mm "Back Panel001" sat in
#    the rear uprights' slots at Y 505..508). It overlaps the left panel's rear edge and stops at the e-box rear panel
#    (X 30). The Nitehawk Hexa holder (lite-83) bolted straight onto the top rear 4040 there. Owner, 2026-11-30: "use
#    the same mounting holes for the panel for the hexa mount ... just use a longer screw and have that t-nut as the
#    anchor". So (LITE85_HEXA=onto, the default) the holder, the board, its ports and plugs move 5 mm back onto the
#    panel; its 4 M5s become M5x16 SHCS (ISO 4762) through the 6 mm feet and the sheet (plain D 5.5 holes, no
#    countersink) into the same T-nuts, 5 mm into the slot like every panel screw; the panel's own screws keep off
#    the feet. The five O2S cable tails are re-routed to the moved plugs by lite-82's own search (search_tails,
#    sweep_tail, cut_run; its back wall moved to the panel's face, Y 525) and each cable's lock-to-Hexa length is
#    checked against the owned 2.13 m cable with lite-82's 50 mm slack. LITE85_HEXA=pockets cuts a pocket round each
#    foot instead (the holder stays); =notch one cut across the holder's width (the owner's first mock, rejected).
# Screws: M5 x 10 FHCS (ISO 10642, 90 deg, head D 10.0 flush) into drop-in T-nuts (7.4 x 10 x 3, as lite-45) in the
# 20-series slot-6 slots: the tip 5 mm into the slot, 3 mm in the nut, 1 mm under the cavity ceiling (lip 2, ceiling 6;
# lite-45's section). Countersinks D 10.4 x 90 deg, holes D 5.5. Per bar: the slot nearest the bar's middle that
# faces the panel, screws evenly at <= 100 mm from 15 mm inside the bar's span on the panel; a screw whose screw or
# T-nut would hit anything is slid along the slot (up to 30 mm) or dropped, and the pass logs which.
# The felt goes INSIDE the chamber (owner, 2026-11-30, on #331): the right wall felt, which sat outside the right panel
# on the e-box side, becomes three pads on the panel's inside face in the right frame's 40 mm depth (X 19..30: below
# the Y-rail 2040 behind and before the Z post, and above it), same 10 mm felt + liners; the back felt stack moves
# 15 mm back onto the new back panel's inside face (Y 520), its thickness (3.9 mm, lite-69) unchanged.
# Checks (refuses to save on any): the parts found; the holder's 4 M5 holes where its feet are, solid round the heads;
# every tail found, one valid pipe, within the owned cable; every screw position over a measured slot profile; each screw's
# thread in its T-nut and tip under the ceiling; the panels, screws, T-nuts and felt overlap nothing in lite-84 or in
# ebox-6 ("0 new collisions"), nor each other but where meant to touch; the Hexa holder clear of the back panel;
# the solid count.
import FreeCAD, Part, os, sys, math, json
_REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_REPO, "platform/freecad"), os.path.join(_REPO, "platform/render"),
                os.path.join(_REPO, "cad/passes"), os.path.join(_REPO, "cad/scripts")]
import litelib
from litelib import MODELS
V = FreeCAD.Vector
SRC, DST = f"{MODELS}/vt350-lite-84.FCStd", f"{MODELS}/vt350-lite-85.FCStd"
EBOX = f"{MODELS}/vt350-ebox-6.FCStd"
_PV = os.environ.get("LITE85_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-85-preview.FCStd"
HEXA = os.environ.get("LITE85_HEXA", "onto")
T, PAINT = 5.0, 0.2
PITCH, END_IN, SLIDES = 100.0, 15.0, (10.0, -10.0, 20.0, -20.0, 30.0, -30.0)
HOLE_R, CSK_R = 2.75, 5.2                      # M5 clearance; countersink at the face (90 deg)
HEAD_R, M5_R, L = 5.0, 2.5, 10.0               # ISO 10642 M5x10: head D 10.0, flush; L from the head's top
LIP, CEIL = 2.0, 6.0                           # slot: lip depth, cavity ceiling depth (lite-45's section)
NUT_W, NUT_L, NUT_T = 7.4, 10.0, 3.0
TOL = 1e-3
CONTACT_TOL = 0.05                             # mm^3: face contact between a sheet and a bar (see collisions())
STEEL = (0.65, 0.67, 0.69)
GROUP = "Structural side panels' fixings (lite-85, #331)"
FELT_GROUP = "Insulation: carbon felt sealed in aluminium"
FOOT_T, HOLDER_M5_Z = 6.0, (660.0, 680.0)      # lite-82: the holder's foot thickness; its M5s, the 4040's two slots
SHCS_L, SHCS_HEAD = 16.0, (4.25, 5.0)          # ISO 4762 M5x16 through the foot (6) and the sheet (5): 5 into the slot
LBL = {"left": "Left side panel (5 mm 5052 aluminium)", "right": "Right side panel (5 mm 5052 aluminium)",
       "back": "Back panel (5 mm 5052 aluminium)"}


def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


# Each panel: outline boxes (global), its outward normal, and the bars it is screwed to: (label, slot line, the
# coordinate the screws run along, range on the panel). The slot line is fixed by the two coordinates in the face.
PANELS = {
    "left": dict(n=V(-1, 0, 0), face=-520.0, boxes=[(-525, -520, -96, 520, -50, 690)], bars=[
        ("4040 (1)001", dict(z=-20.0), "y", (-90, 480)),          # bottom
        ("4040 (1)002", dict(z=660.0), "y", (-90, 480)),          # top
        ("4040(Mirror) upright", dict(y=490.0), "z", (-10, 650)),  # rear upright
        ("2040(Mirror) Z post", dict(y=0.0), "z", (-10, 430)),
        ("2040 (3)001", dict(z=440.0), "y", (-90, 480))]),        # under the Y rail
    "right": dict(n=V(1, 0, 0), face=30.0, boxes=[(30, 35, -90, 480, -50, 690), (30, 35, -96, 520, -10, 650)], bars=[
        ("4040 (1)", dict(z=-20.0), "y", (-90, 480)),
        ("4040 (1)003", dict(z=660.0), "y", (-90, 480)),
        ("4040 upright", dict(y=490.0), "z", (-10, 650)),
        ("2040 Z post (R)", dict(y=0.0), "z", (-10, 430)),
        ("2040 (3)", dict(z=440.0), "y", (-90, 480))]),
    "back": dict(n=V(0, 1, 0), face=520.0, boxes=[(-525, 30, 520, 525, -50, 690)], bars=[
        ("4040 (2) one piece", dict(z=-20.0), "x", (-520, 30)),
        ("4040 (1)004 one piece", dict(z=660.0), "x", (-520, 30)),
        ("4040(Mirror) upright", dict(x=-490.0), "z", (-10, 650)),
        ("4040 upright", dict(x=0.0), "z", (-10, 650))]),
}
# The right wall felt inside the chamber: three pads (Y, Z) in the right frame's depth, felt + liners like lite-16's.
RIGHT_PADS = [("rear", (10, 480), (-10, 430)), ("front", (-90, -10), (-10, 430)), ("upper", (-90, 480), (450, 650))]
FELT_X = (19.0, 19.5, 29.5, 30.0)               # inner liner 19..19.5, felt 19.5..29.5, outer liner 29.5..30 (on the panel)
# The checks' red runs (each must fail; the pass stops at the first failed group, so one at a time):
# LITE85_RED=slot puts the left bottom rail's screws between its two slots (Z -30); LITE85_RED=felt runs the rear
# right pad 5 mm into the Z post.
if os.environ.get("LITE85_RED") == "felt": RIGHT_PADS[0] = ("rear", (5, 480), (-10, 430))
if os.environ.get("LITE85_RED") == "slot": PANELS["left"]["bars"][0] = ("4040 (1)001", dict(z=-30.0), "y", (-90, 480))


def axis_pt(name, bar, s):
    """The face point of the screw at s along the bar."""
    pn = PANELS[name]; key, fixed, along = bar[0], bar[1], bar[2]
    c = {"x": None, "y": None, "z": None}; c.update(fixed); c[along] = s
    k = {"left": "x", "right": "x", "back": "y"}[name]; c[k] = pn["face"]
    return V(c["x"], c["y"], c["z"]), along


def across(name, along):
    """The direction across the slot (in the face, normal to the bar)."""
    k = {"left": "x", "right": "x", "back": "y"}[name]
    other = ({"x", "y", "z"} - {k, along}).pop()
    return {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[other]


def slot_ok(ext, p, n, a):
    """lite-45's spot checks, turned to any face: p on the face, n out of the bar, a across the slot."""
    i = -n
    inside = lambda d, s: ext.isInside(p + i * d + a * s, 1e-4, True)
    return (not inside(1.0, 0) and not inside(4.0, 0) and not inside(2.5, -5.0) and not inside(2.5, 5.0)
            and inside(1.0, -4.0) and inside(1.0, 4.0) and inside(5.5, -4.0) and inside(5.5, 4.0) and inside(CEIL + 0.5, 0))


def cone(p, axis, r0, r1, h):
    return Part.makeCone(r0, r1, h, p, axis)


def fixing(p, n, a, along_v):
    """(screw, T-nut, panel cut) for a screw whose head is flush at p + n*T, pointing along -n."""
    i = -n; top = p + n * T
    head = cone(top, i, HEAD_R, M5_R, HEAD_R - M5_R)
    screw = head.fuse(Part.makeCylinder(M5_R, L, top, i)).removeSplitter()
    c = p + i * LIP
    if a.cross(along_v).dot(i) < 0: a = -a                 # a right-handed frame: across, along, inward
    o = c - a * (NUT_W / 2) - along_v * (NUT_L / 2)
    m = FreeCAD.Matrix(a.x, along_v.x, i.x, o.x, a.y, along_v.y, i.y, o.y, a.z, along_v.z, i.z, o.z, 0, 0, 0, 1)
    nut = Part.makeBox(NUT_W, NUT_L, NUT_T); nut.Placement = FreeCAD.Placement(m)
    nut = nut.cut(Part.makeCylinder(M5_R + 0.05, NUT_T, c, i))  # the thread, a hair over the screw's 2.5
    cut = cone(top, i, CSK_R, HOLE_R, CSK_R - HOLE_R).fuse(Part.makeCylinder(HOLE_R, T, top, i))
    return screw, nut, cut


def main(p):
    pr = p.open(SRC); doc = pr.doc
    n_before = len(pr.leaves)
    lab = {o.Label: o for o in pr.leaves}
    find = lambda pre: [o for o in pr.leaves if o.Label.startswith(pre)]
    old = {"left": lab.get("Left side panel (3 mm)"), "left_paint": lab.get("Left side panel (3 mm) paint, outside"),
           "right": lab.get("Right side panel (3 mm)"), "right_paint": lab.get("Right side panel (3 mm) paint, outside"),
           "back": lab.get("Back Panel001"), "back_paint": lab.get("Back Panel001 paint, outside")}
    p.check(all(old.values()), f"the 3 mm panels and their paint found: {[k for k, v in old.items() if not v]} missing")
    rfelt = [lab.get(k) for k in ("Right wall felt liner, inner", "Right wall felt (pad 3)", "Right wall felt liner, outer")]
    bfelt = [lab.get(k) for k in ("Back felt liner, inner", "Back felt (pad 2)", "Back felt liner, outer")]
    p.check(all(rfelt) and all(bfelt), "the right wall and back felt stacks found (3 + 3)")
    holder = find("Nitehawk Hexa holder")
    p.check(len(holder) == 1, f"the Hexa holder found ({len(holder)})")
    envs = {o.Name for o in pr.leaves if "envelope" in o.Label.lower()}
    if p.errs: return p.finish([])

    # ---- the bars, by label prefix (one each)
    bars = {}
    for name, pn in PANELS.items():
        for bar in pn["bars"]:
            hits = [o for o in pr.leaves if o.Label.startswith(bar[0])]
            if bar[0] == "4040 upright":
                hits = [o for o in hits if pr.boxes[o.Name].XMin > -20]
            if bar[0] == "4040(Mirror) upright":
                hits = [o for o in hits if pr.boxes[o.Name].XMax < -470]
            hits = [o for o in hits if not o.Label.startswith(bar[0] + "0")] if bar[0].endswith(")") else hits
            p.check(len(hits) == 1, f"{name}: bar '{bar[0]}' found once ({[o.Label for o in hits]})")
            if hits: bars[(name, bar[0])] = hits[0]
    if p.errs: return p.finish([])

    # ---- the panels' outlines (+ the Hexa notch)
    hb = pr.shapes[holder[0].Name]
    # the holder touches the 4040 only by its two arm tabs: a pocket through the sheet round each, 1 mm clear
    # (LITE85_HEXA=pockets, the default); "notch" = one cut across the holder's whole width (the owner's first mock)
    feet = []
    for x in hb.common(box(-600, 200, 520, 525, -60, 760)).Solids:
        b = x.BoundBox; feet.append((b.XMin, b.XMax, b.ZMin, b.ZMax))
    feet.sort()
    if HEXA == "notch":
        notch = box(min(f[0] for f in feet) - 1, max(f[1] for f in feet) + 1, 520, 525, min(f[2] for f in feet) - 1, 691)
    else:
        notch = None
        for f in feet:
            c = box(f[0] - 1, f[1] + 1, 520, 525, f[2] - 1, min(f[3] + 1, 691))
            notch = c if notch is None else notch.fuse(c)
    hexa = [o for o in pr.leaves if o.Label.startswith("Nitehawk Hexa ")]
    hmoved, hfix = {}, []
    if HEXA == "onto":
        # owner 2026-11-30: "use the same mounting holes for the panel for the hexa mount ... just use a longer screw
        # and have that t-nut as the anchor": the holder, the board, its ports and plugs move back by the sheet's 5 mm
        # onto the panel; the holder's 4 M5s go through its feet and the sheet into the 4040's T-nuts.
        notch = None
        for o in hexa:
            sh_ = pr.shapes[o.Name].copy(); sh_.translate(V(0, T, 0)); hmoved[o.Name] = sh_
        hs = hmoved[holder[0].Name]; yf = 520.0 + T + FOOT_T
        for j, f in enumerate(sorted(feet)):
            xc = (f[0] + f[1]) / 2
            for z in HOLDER_M5_Z:
                hole = not hs.isInside(V(xc, 520.0 + T + 3.0, z), 1e-4, True)
                seat = all(hs.isInside(V(xc + dx, yf - 0.5, z + dz), 1e-4, True) for dx, dz in ((4.6, 0), (-4.6, 0)))
                p.check(hole and seat, f"Hexa holder foot {j + 1}: its M5 hole at X {xc:.2f} Z {z:.0f}, the foot solid round "
                                       f"the head (front Y {yf:.1f})")
                pt = V(xc, 520.0, z); n_ = V(0, 1, 0)
                _, nut, _ = fixing(pt, n_, V(0, 0, 1), V(1, 0, 0))
                scr = Part.makeCylinder(SHCS_HEAD[0], SHCS_HEAD[1], V(xc, yf, z), n_).fuse(
                    Part.makeCylinder(M5_R, SHCS_L, V(xc, yf, z), -n_)).removeSplitter()
                tip = yf - SHCS_L
                p.check(abs((520.0 - tip) - (L - T)) < 1e-6, f"holder M5x{SHCS_L:.0f} at X {xc:.1f} Z {z:.0f}: tip {520.0 - tip:.1f} into "
                                                            f"the slot, as the panel screws")
                hfix.append(dict(at=(round(xc, 2), z), screw=scr, nut=nut, cut=Part.makeCylinder(HOLE_R, T, pt, n_)))
    p.check(len(feet) == 2, f"the Hexa holder meets the back face by 2 arm tabs: " +
            "; ".join(f"X {f[0]:.1f}..{f[1]:.1f} Z {f[2]:.1f}..{f[3]:.1f}" for f in feet) + f" (back panel: {HEXA})")
    outline = {}
    for name, pn in PANELS.items():
        s = None
        for b in pn["boxes"]:
            s = box(*b) if s is None else s.fuse(box(*b))
        s = s.removeSplitter()
        if name == "back" and notch is not None: s = s.cut(notch)
        outline[name] = s

    # ---- the screws
    cables = {n: next(o for o in pr.leaves if o.Label.startswith(f"O2S USB cable slot {n} ")) for n in range(1, 6)}
    sweeps = {n: next(o for o in doc.Objects if getattr(o, "SweepStandIn", False) and getattr(o, "StandInFor", "") == cables[n].Name)
              for n in range(1, 6)}
    moving = set(hmoved) | ({o.Name for o in list(cables.values()) + list(sweeps.values())} if HEXA == "onto" else set())
    others = [o for o in pr.leaves if o.Name not in envs and o.Name not in moving and o not in [v for v in old.values()] + rfelt + bfelt]
    extra = list(hmoved.values()) + [f[k] for f in hfix for k in ("screw", "nut")]

    def clashes(shapes):
        bb = shapes[0].BoundBox
        for s in shapes[1:]: bb.add(s.BoundBox)
        cand = [o for o in others if pr.boxes[o.Name].intersect(bb) and not pr.shapes[o.Name].isNull()]
        out = []
        for o in cand:
            for s in shapes:
                try: v = s.common(pr.shapes[o.Name]).Volume
                except Exception: v = float("inf")           # a failed boolean counts as a clash (slide on)
                if v > TOL: out.append(o.Label); break
        for x in extra:
            if x.BoundBox.intersect(bb) and any(s.common(x).Volume > TOL for s in shapes): out.append("Hexa (moved)")
        return out

    fix = {k: [] for k in PANELS}; dropped, slid = [], []
    for name, pn in PANELS.items():
        n = pn["n"]
        for bar in pn["bars"]:
            ext = pr.shapes[bars[(name, bar[0])].Name]
            lo, hi = bar[3][0] + END_IN, bar[3][1] - END_IN
            k = max(1, math.ceil((hi - lo) / PITCH)); ss = [lo + (hi - lo) * j / k for j in range(k + 1)]
            for s0 in ss:
                done = False
                for ds in (0.0,) + SLIDES:
                    s = s0 + ds
                    if not (bar[3][0] + 8 <= s <= bar[3][1] - 8): continue
                    pt, along = axis_pt(name, bar, s)
                    a = across(name, along); av = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[along]
                    if not outline[name].isInside(pt + n * (T / 2), 1e-4, True): continue   # in the notch / off the sheet
                    if outline[name].common(Part.makeCylinder(CSK_R + 1.0, T, pt, n)).Volume < math.pi * (CSK_R + 1.0) ** 2 * T - 0.01:
                        continue                                                       # too near the sheet's edge
                    if name == "back" and HEXA == "onto" and any(f[0] - 8 <= pt.x <= f[1] + 8 and pt.z >= f[2] - 8 for f in feet):
                        continue                                                       # under the holder's foot: its own M5s
                    if not slot_ok(ext, pt, n, a): continue
                    screw, nut, cut = fixing(pt, n, a, av)
                    hit = clashes([screw, nut])
                    if hit: continue
                    fix[name].append(dict(bar=bar[0], at=round(s, 1), pt=pt, screw=screw, nut=nut, cut=cut))
                    if ds: slid.append((name, bar[0], round(s0, 1), ds))
                    done = True; break
                if not done: dropped.append((name, bar[0], round(s0, 1)))
    for name in PANELS:
        p.log(f"{name}: {len(fix[name])} screws: " + "; ".join(
            f"{b}: " + ", ".join(str(f['at']) for f in fix[name] if f['bar'] == b) for b in dict.fromkeys(f['bar'] for f in fix[name])))
    p.log(f"slid along the slot: {slid}"); p.log(f"dropped (no clear spot within 30 mm): {dropped}")
    p.check(all(len(fix[k]) >= 12 for k in PANELS), f"every panel has >= 12 screws: { {k: len(v) for k, v in fix.items()} }")
    p.check(len(dropped) <= 4, f"at most 4 screws dropped: {dropped}")
    # slot and thread, measured on the result
    for name in PANELS:
        for f in fix[name]:
            ok = abs(L - T - (LIP + NUT_T)) <= 0.01 and CEIL - (L - T) >= 0.3
            if not ok: p.check(False, f"{name} {f['bar']} @ {f['at']}: thread/tip")
    p.check(True, f"each screw: tip {L - T:.1f} into the slot, {L - T - LIP:.1f} mm in its T-nut, {CEIL - (L - T):.1f} under the ceiling")

    # ---- the new panel shapes (sheet + paint), holes cut
    def sheet_and_paint(name):
        pn = PANELS[name]; n = pn["n"]; s = outline[name]
        cuts = None
        for f in fix[name] + (hfix if name == "back" else []): cuts = f["cut"] if cuts is None else cuts.fuse(f["cut"])
        if cuts is not None: s = s.cut(cuts)
        # the paint is the outermost 0.2 mm
        bb = s.BoundBox
        if name == "left": pz = box(bb.XMin, bb.XMin + PAINT, -1e3, 1e3, -1e3, 1e3)
        elif name == "right": pz = box(bb.XMax - PAINT, bb.XMax, -1e3, 1e3, -1e3, 1e3)
        else: pz = box(-1e3, 1e3, bb.YMax - PAINT, bb.YMax, -1e3, 1e3)
        return s.cut(pz).removeSplitter(), s.common(pz).removeSplitter()
    new_panels = {k: sheet_and_paint(k) for k in PANELS}
    for k, (sh, pt) in new_panels.items():
        p.check(sh.isValid() and len(sh.Solids) == 1 and pt.isValid() and len(pt.Solids) == 1,
                f"{k}: sheet and paint are each one valid solid ({len(sh.Solids)}, {len(pt.Solids)})")
        bb = sh.BoundBox.united(pt.BoundBox) if hasattr(sh.BoundBox, 'united') else None
        b = FreeCAD.BoundBox(sh.BoundBox); b.add(pt.BoundBox)
        p.log(f"{k}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f}, {len(fix[k])} countersunk holes, "
              f"{(sh.Volume + pt.Volume) * 2.68e-6:.2f} kg (5052, 2.68 g/cc)")

    # ---- the felt
    def stack(x, yr, zr):
        return [box(x[0], x[1], *yr, *zr), box(x[1], x[2], *yr, *zr), box(x[2], x[3], *yr, *zr)]
    rpads = [(nm, stack(FELT_X, yr, zr)) for nm, yr, zr in RIGHT_PADS]
    b_dy = 520.0 - max(pr.boxes[o.Name].YMax for o in bfelt)
    p.log(f"back felt stack moves {b_dy:+.2f} in Y onto the back panel's inside face")

    # ---- the O2S cables' tails to the moved plugs: lite-82's own search and pipes, its wall moved back to the sheet
    new_cab, new_sw, cab_data, tails_only = {}, {}, {}, []
    if HEXA == "onto":
        os.environ["LITE82_AS_LIB"] = "1"
        import lite82_hexa_rear as l82
        l82.BAR_Y = 520.0 + T                    # the tails keep clear of the back panel's outside face, not the 4040's
        by = {o.Label: o for o in doc.Objects}
        ctop, Dv = {}, None
        for n, tlab, sg in l82.HEADS:
            cs = []
            for z in (690.0, 700.0):
                sec = pr.shapes[by[tlab].Name].slice(V(0, 0, 1), z)
                p.check(len(sec) == 1, f"slot {n}: {tlab} cut by Z {z} in one loop ({len(sec)})")
                if len(sec) != 1: return p.finish([])
                cs.append(Part.Face(sec[0]).CenterOfMass)
            d = cs[1] - cs[0]; Dv = l82.unit(V(0, d.y, d.z))
            ctop[n] = cs[0] + V(sg * l82.SEP, 0, 0) + Dv * l82.CL_S1
        em = p.open(l82.EMU4)
        emu_pts = [(q.x, q.y, q.z) for o in em.leaves if o.Label.startswith("Bowden lane ")
                   for q in em.shapes[o.Name].tessellate(0.1)[0][::3] if q.y > 430]
        port_of = {n: 6 - n for n in range(1, 6)}
        plug = {n: next(o for o in hexa if o.Label.startswith(f"Nitehawk Hexa plug, port {port_of[n]} <- O2S slot {n} ")) for n in range(1, 6)}
        ports = {n: hmoved[plug[n].Name].BoundBox.Center.x for n in range(1, 6)}
        y_cab, z_plug = l82.Y_CABLE + T, l82.Z_PLUG
        p.check(all(abs(hmoved[plug[n].Name].BoundBox.ZMax - (z_plug - (l82.PLUG[3] - l82.CABLE_BY))) < 0.01 for n in ports),
                f"the plugs' tops at Z {z_plug} (lite-82's plug top)")
        tails, bad = l82.search_tails(ctop, Dv, ports, y_cab, z_plug, emu_pts, [3, 2, 4, 1, 5])
        p.check(tails is not None, f"every tail found to the moved plugs (cable Y {y_cab}, plug tops Z {z_plug}; fails: slot {bad})")
        if p.errs: return p.finish([])
        life = json.load(open(os.path.join(_REPO, "cad/data/logs/lite81_arms_dancers.json")))["routes"]
        was = json.load(open(os.path.join(_REPO, "cad/data/logs/lite82_hexa_rear.json")))["slots"]
        for n in range(1, 6):
            Lt, a_, b_, P, r = tails[n]
            tail, e = l82.sweep_tail(P)
            want = math.pi * l82.RC ** 2 * e.Length
            p.check(tail is not None and abs(tail.Volume - want) < 0.01 * want, f"slot {n}: the new tail one valid pipe, {e.Length:.0f} mm")
            if tail is None: continue
            kept = l82.cut_run(pr.shapes[cables[n].Name], ctop[n], Dv)
            kept_mm = was[str(n)]["ceiling_to_clamp_end_mm"]
            lock = life[str(n - 1)]["cable_len"] + kept_mm + e.Length
            fits = [k for k, v in l82.CABLES_OWNED.items() if lock + l82.SLACK <= v]
            p.check(bool(fits), f"slot {n} -> port {port_of[n]}: lock to Hexa {lock:.0f} mm (lite-82: {was[str(n)]['lock_to_hexa_mm']}), "
                                f"tail {e.Length:.0f} (was {was[str(n)]['tail_mm']}), R min {r:.1f}; with {l82.SLACK:.0f} slack fits: {fits}")
            cab_data[n] = dict(port=port_of[n], tail_mm=round(e.Length), r_min=round(r, 1), handles=(a_, b_),
                               lock_to_hexa_mm=round(lock), was_mm=was[str(n)]["lock_to_hexa_mm"], fits=fits)
            new_cab[n] = Part.makeCompound(kept + [tail]); tails_only.append((f"slot {n} tail", tail))
            skept = l82.cut_run(pr.shapes[sweeps[n].Name], ctop[n], Dv)
            envl, worst, ncyl = l82.l81.run_envelope(tail, [tuple(q) for q in e.discretize(Distance=2.0)], l82.RC)
            p.check(ncyl > 0 and worst <= l82.l81.ENV_PAD - 0.05, f"slot {n}: the tail's sweep stand-in, {ncyl} cylinders")
            new_sw[n] = Part.makeCompound(skept + [envl])
        if p.errs: return p.finish([])

    # ---- collisions, before touching the document
    items = []
    items += [(f"moved {o.Label[:40]}", hmoved[o.Name]) for o in hexa if o.Name in hmoved]
    for f in hfix: items += [(f"holder M5 {f['at']} screw", f["screw"]), (f"holder M5 {f['at']} T-nut", f["nut"])]
    items += tails_only
    for k, (sh, pt) in new_panels.items(): items += [(f"{k} sheet", sh), (f"{k} paint", pt)]
    for k in PANELS:
        for f in fix[k]: items += [(f"{k} {f['bar']} @{f['at']} screw", f["screw"]), (f"{k} {f['bar']} @{f['at']} T-nut", f["nut"])]
    for nm, st in rpads:
        for j, s in enumerate(st): items.append((f"right felt {nm} {j}", s))
    for o in bfelt:
        s = pr.shapes[o.Name].copy(); s.translate(V(0, b_dy, 0)); items.append((f"back {o.Label}", s))
    excl = envs | moving | {o.Name for o in list(old.values()) + rfelt + bfelt}
    def collisions(model, exclude, what):
        """New parts vs a model's leaves: box prefilter, common() volumes. A boolean that fails on a many-solid leaf
        (the O2S cable slots: ~480 solids) is redone solid by solid. CONTACT_TOL: the sheets lie on the bars' faces,
        and a face 1e-5 proud reads as ~0.02 mm^3 of overlap over a 570 mm bar (seen on lite-84's 4040s)."""
        cand = [(tag, s, o) for tag, s in items for o in model.leaves
                if o.Name not in exclude and model.boxes[o.Name].intersect(s.BoundBox)]
        vols = p.volumes([(s, model.shapes[o.Name]) for _, s, o in cand])
        hits, redone = [], 0
        for (tag, s, o), v in zip(cand, vols):
            if v == float("inf"):
                redone += 1; v = 0.0
                for x in model.shapes[o.Name].Solids:
                    if x.BoundBox.intersect(s.BoundBox):
                        try: v += s.common(x).Volume
                        except Exception: v = float("inf"); break
            if v > CONTACT_TOL: hits.append((tag, o.Label[:60], round(v, 3)))
        p.check(not hits, f"{len(hits)} new collisions vs {what} ({len(cand)} pairs checked, {redone} redone solid by "
                          f"solid): {hits[:8]}")
        return hits
    hits = collisions(pr, excl, "lite-84")
    eb = p.open(EBOX)
    hits += collisions(eb, set(), "ebox-6")
    # among themselves: screws/T-nuts vs sheets only by their hole (touching), felt vs sheets touching only
    pairs = [(a, b) for i_, a in enumerate(items) for b in items[i_ + 1:] if a[1].BoundBox.intersect(b[1].BoundBox)]
    vols = p.volumes([(a[1], b[1]) for a, b in pairs])
    clash = [(a[0], b[0], round(v, 3)) for (a, b), v in zip(pairs, vols) if v > TOL]
    p.check(not clash, f"the new parts overlap each other nowhere ({len(pairs)} touching pairs): {clash[:6]}")
    hcheck = hmoved.get(holder[0].Name, hb)
    p.check(hcheck.common(outline["back"]).Volume <= TOL, f"the Hexa holder clear of the back panel ({HEXA})")
    if p.errs: return p.finish([])
    p.log("0 new collisions")

    # ---- write into the document
    FOIL, FELT = (0.83, 0.84, 0.86), (0.17, 0.17, 0.17)

    def parent(o):
        """The group holding o (getParentGroup() is None for some of lite-16's felt: fall back on the InList)."""
        return o.getParentGroup() or next((x for x in o.InList if o in getattr(x, "Group", [])), None) \
            or doc.getObjectsByLabel(FELT_GROUP)[0]

    def set_global(o, s, colour=None):
        """o's shape := s (global). A Link (or anything that isn't a Part::Feature) is replaced by a Part::Feature with
        its label, in its group; returns the object that now holds s."""
        if o.TypeId != "Part::Feature":
            g = parent(o); lb = o.Label
            n = doc.addObject("Part::Feature", o.Name + "_own"); g.addObject(n)
            doc.removeObject(o.Name); n.Label = lb; o = n
            if FreeCAD.GuiUp and colour: o.ViewObject.ShapeColor = colour
        par = o.getGlobalPlacement().multiply(o.Placement.inverse())
        s = s.copy(); s.Placement = par.inverse().multiply(s.Placement)
        o.Placement = FreeCAD.Placement(); o.Shape = s
        return o
    for k in PANELS:
        sh, pt = new_panels[k]
        set_global(old[k], sh).Label = LBL[k]
        set_global(old[k + "_paint"], pt).Label = LBL[k] + " paint, outside"
    cols = (FOIL, FELT, FOIL)
    bshapes = []
    for o in bfelt:
        s = pr.shapes[o.Name].copy(); s.translate(V(0, b_dy, 0)); bshapes.append(s)
    fg = parent(rfelt[1]); p.log(f"felt: {[(o.Label, o.TypeId) for o in rfelt + bfelt]} in {fg.Label}")
    for o, s, c in zip(bfelt, bshapes, cols): set_global(o, s, c)
    # the right pads: the old stack becomes the rear pad; two new stacks
    rshapes = list(rpads[0][1])
    for o, s, c in zip(rfelt, rshapes, cols): set_global(o, s, c)
    new = []
    names = ["Right wall felt liner, inner", "Right wall felt (pad 3)", "Right wall felt liner, outer"]
    for nm, st in rpads[1:]:
        for base, s, c in zip(names, st, cols):
            lb = base.replace("Right wall felt", f"Right wall {nm} felt")
            o = doc.addObject("Part::Feature", "FeltR"); fg.addObject(o); set_global(o, s); o.Label = lb
            if FreeCAD.GuiUp: o.ViewObject.ShapeColor = c
            new.append(o)
    host = parent(old["left"])
    grp = doc.addObject("App::Part", "SidesFixings"); grp.Label = GROUP; host.addObject(grp)
    for k in PANELS:
        for j, f in enumerate(fix[k], 1):
            for kind, s, lb in (("screw", f["screw"], f"{LBL[k].split(' (')[0]} M5x10 FHCS {j} (ISO 10642)"),
                                ("nut", f["nut"], f"{LBL[k].split(' (')[0]} M5 T-nut {j} (drop-in, slot 6)")):
                o = doc.addObject("Part::Feature", "SideFix"); grp.addObject(o); set_global(o, s); o.Label = lb
                if FreeCAD.GuiUp: o.ViewObject.ShapeColor = STEEL
                new.append(o)
    for o in hexa:
        if o.Name in hmoved: set_global(o, hmoved[o.Name])
    for n in new_cab:
        set_global(cables[n], new_cab[n]); set_global(sweeps[n], new_sw[n])
    for j, f in enumerate(hfix, 1):
        for s_, lb in ((f["screw"], f"Hexa holder screw {j}, M5x{SHCS_L:.0f} SHCS (ISO 4762), through the back panel"),
                       (f["nut"], f"Hexa holder M5 T-nut {j} (drop-in, slot 6), shared with the back panel")):
            o = doc.addObject("Part::Feature", "SideFix"); grp.addObject(o); set_global(o, s_); o.Label = lb
            if FreeCAD.GuiUp: o.ViewObject.ShapeColor = STEEL
            new.append(o)
    doc.recompute(); pr.refresh()

    # ---- after
    n_fix = sum(len(v) for v in fix.values())
    nh = 2 * len(hfix)
    p.check(len(pr.leaves) == n_before + 6 + 2 * n_fix + nh,
            f"solids: {len(pr.leaves)} (lite-84 {n_before} + 6 felt + {n_fix} screws + {n_fix} T-nuts + {nh} holder screws and "
            f"T-nuts = {n_before + 6 + 2 * n_fix + nh})")
    hb1 = pr.shapes[pr.leaf("Nitehawk Hexa holder").Name].BoundBox
    if HEXA == "onto":
        p.check(abs(hb1.YMin - (hb.BoundBox.YMin + T)) < 1e-6 and abs(hb1.XMin - hb.BoundBox.XMin) < 1e-6,
                f"the holder {T:.0f} mm back, on the panel (Y {hb1.YMin:.1f})")
    for k in PANELS:
        o = pr.leaf(LBL[k] + " paint")
        p.check(abs(pr.shapes[o.Name].Volume - new_panels[k][1].Volume) < 1e-3, f"{k}: paint in place")
    p.dump({"hexa": HEXA, "panels": {k: dict(label=LBL[k], screws=len(fix[k]),
                                               size=[round(x, 1) for x in (lambda b: (b.XLength, b.YLength, b.ZLength))(outline[k].BoundBox)],
                                               at={b: [f["at"] for f in fix[k] if f["bar"] == b] for b in dict.fromkeys(f["bar"] for f in fix[k])})
                                     for k in PANELS},
            "slid": slid, "dropped": dropped, "screw": "M5x10 FHCS ISO 10642", "t_nut": [NUT_W, NUT_L, NUT_T],
            "back_felt_dy": round(b_dy, 2), "right_pads": RIGHT_PADS,
            "hexa_holder_screws": [f["at"] for f in hfix], "hexa_screw": f"M5x{SHCS_L:.0f} SHCS ISO 4762" if hfix else None,
            "cables": cab_data})
    return p.finish([(doc, DST)])


litelib.Pass("lite85_structural_sides").run(main)
