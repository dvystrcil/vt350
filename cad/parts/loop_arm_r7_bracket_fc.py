# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: the loop arm's bracket (the arm holder), r7: r6's functions in one solid body, as an editable history.
# Owner 2026-12-21: "we need to do the same treatment on the arm holder"; "when adding any type of support we need to be
# sure I can remove it safely ... no smaller than what needle nose plyers can get at".
#   kept from r6, exactly: the ramp the roller rides, the pivot, the saddle the bundle bends over, both M5, the heights
#   gone: the shelf's 3.3 thin wings (one ran through an M5's head recess), the 3 mm saddle shell with a gap under it, the
#         ledge beside the ring, the three comb slits and their 1.2 ribs
#   now:  foot, web, spine and hump are solid from the ring to the saddle. The arm never reaches behind Y 458 (its swept
#         volume, all slots, +-95 deg), so nothing had to stay open there.
#   open on purpose: ring to hump (the arm's root and yoke turn in it); the notches beside the ring over Z 634 (the arm's
#         legs swing through); the bundle's channel, now open through the foot's back (the 4040 shuts it), which is where
#         the print support comes out; the next tool's channel in the foot, open to the side by a 45 deg face.
# Frame: X from the pivot, Y and Z the printer's. Prints on its back face (Y 480), so up is -Y.
#   LOOP_ARM_SLOT=3 VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/loop_arm_r7_bracket_fc.py
# Out: r7/slot<N>/loop_arm_r7_bracket{.step,_support.step (in place), .stl (as printed, support in it), _history.FCStd}
import ast, json, math, os, sys, traceback

REPO = os.environ.get("VT350_REPO", os.getcwd())
sys.path[:0] = [os.path.join(REPO, "platform/freecad")]
import preflight  # noqa: E402,F401  finds Print Preflight: paramdoc, printchamfer, teardrop, floating
SLOT = int(os.environ.get("LOOP_ARM_SLOT", "3"))
BASE = os.path.expanduser(os.environ.get("LOOP_ARM_BASE", "~/Documents/VT350/parts/loop-arm-concept"))
R6 = os.path.join(BASE, f"r6/slot{SLOT}")
OUT = os.path.expanduser(os.environ.get("LOOP_ARM_R7_OUT", os.path.join(BASE, f"r7/slot{SLOT}")))
_log = open(os.environ.get("LOOP_ARM_LOG", os.path.join(REPO, f"cad/data/logs/loop_arm_r7_bracket_slot{SLOT}.log")), "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()

# r6's numbers and its ramp, read from its script (importing it would run it)
R6D = {"math": math, "os": os}
WANT = {"SLOT_X", "HUMP_Y", "DX", "NEXT_DX", "M5_AT", "BW", "D", "tilt_of", "ramp_top", "ramp_env", "RB"}
for n in ast.parse(open(os.path.join(REPO, "cad/parts/loop_arm_concept_fc.py")).read()).body:
    names = {n.name} if isinstance(n, ast.FunctionDef) else {e.id for t in n.targets for e in ast.walk(t) if isinstance(e, ast.Name)} if isinstance(n, ast.Assign) else set()
    if names & WANT: exec(compile(ast.Module([n], []), "r6", "exec"), R6D)
d6, ramp_env = R6D["D"], R6D["ramp_env"]
X0, DX, NX, M5 = R6D["SLOT_X"][SLOT], R6D["DX"][SLOT], R6D["NEXT_DX"][SLOT], R6D["M5_AT"][SLOT]
if SLOT in (1, 2, 3): M5 = (M5[0], M5[1] + 1.5)                     # r6 left 1.0 between the next tool's channel and this M5's head; now 2.5
CHEEK = 3.6                                                      # the thinnest wall beside the bundle's channel
HW = 13.0
PARAMS = {
    "AXIS_Y": (448.0, "the pivot (r6)"), "BACK_Y": (480.0, "the 4040's face"), "FOOT_Y": (470.0, "the foot's front"),
    "BOT_Z": (626.0, "the bottom (r6)"), "FOOT_TOP": (678.5, "under the felt at 679"),
    "FOOT_X0": (min(M5) - 8.0, "foot, left"), "FOOT_X1": (max(M5) + 8.0, "foot, right"),
    "BOLT_XA": (min(M5), "M5, left"), "BOLT_XB": (max(M5), "M5, right"), "BOLT_Z": (660.0, "M5: the 4040's lower slot"),
    "BOLT_R": (2.75, "M5 clearance"), "HEAD_R": (4.75, "M5 head recess"), "HEAD_DEEP": (5.0, "and its depth"),
    "RING_RO": (13.0, "the ramp ring, outside"), "RING_RI": (8.0, "its bore: the yoke and the arm's cheeks turn in it"),
    "BORE_Z": (637.5, "the bore's floor"), "KEY_R": (3.2, "the yoke screw's head and key come up through this"),
    "WEB_Z": (634.0, "the floor beside the ring: the arm's legs swing over it"),
    "HALF_W": (HW, "half width of web, spine and hump: the ring's"), "LEFT_W": (max(HW, R6D["BW"] / 2 + 0.5 - DX + CHEEK), "to the left: the bundle's channel and a cheek of 3.6 at least"),
    "NOSE_X": (8.2, "the spine's flat nose, half width: its corners meet the ring's outside"), "NOSE_Y": (458.1, "its front: the arm's tail reaches 456.9"),
    "HUMP_BOT": (655.5, "over the arm (r6)"), "HUMP_Y": (434.0, "the bend's centre"), "HUMP_Z": (633.0, "the bend's centre"),
    "SADDLE_R": (37.45, "the saddle under the bundle (r6)"), "CHAN_R": (43.05, "the channel's outside: bundle + 0.5"),
    "LIP_R": (39.45, "the hump's top: lips 2 high beside the bundle"),
    "CHAN_X0": (DX - R6D["BW"] / 2 - 0.5, "the bundle's channel"), "CHAN_X1": (DX + R6D["BW"] / 2 + 0.5, "bundle 9.1 + 0.5 a side"),
    "WIN_TOP": (660.9, "the window in the foot's back: the support's way out"), "LEAN": (1.0, "below the bend the channel leans back this much, so the hanging leg is free"),
    "NEXT_Y": (477.05, "the next tool's channel, its floor"), "INSERT_R": (2.0, "M3 heat-set insert for the yoke"), "INSERT_DEEP": (6.0, ""),
    "SUP_GAP": (0.2, "support: one layer under the part"), "SUP_SIDE": (0.5, "support: clear of the channel's walls"),
    "SUP_TOP": (660.4, ""), "TAIL_Z": (612.0, "support: its tail stands 14 out below the bracket, for the pliers"),
    "RIDGE_X0": (1.0, "support: it holds the saddle on three ridges 2 wide"), "RIDGE_X1": (2.55, "with 1.55 between them"), "RIDGE_DEEP": (1.5, ""),
}
END = 106.7                                                      # the saddle's end, deg (r6)


def cam_space(FreeCAD, Part):
    """what is over r6's ramp: a ring from r 6 to 13.6 whose underside is the ramp, as one smooth surface (r6's loft had
    a face per half degree)"""
    V = FreeCAD.Vector; span = int(d6["RAMP_SPAN"])
    A = [-span + k * 0.5 for k in range(4 * span + 1)] + [span + 5.0 * k for k in range(1, int((360 - 2 * span) / 5.0))]
    env = [(ramp_env(8.0, a), ramp_env(13.0, a)) for a in A]
    def ring(r, z):
        c = Part.BSplineCurve()
        c.interpolate(Points=[V(r * math.sin(math.radians(a)), 448.0 - r * math.cos(math.radians(a)), z(e)) for a, e in zip(A, env)],
                      PeriodicFlag=True, Parameters=[(a - A[0]) / 40.0 for a in A] + [9.0])      # 9 long, as the face is 1 across: the mesher needs it even
        return c.toShape()
    ramp = lambda r: ring(r, lambda e: e[0] + (e[1] - e[0]) * (r - 8.0) / 5.0)
    c = [ramp(6.0), ramp(13.6), ring(13.6, lambda e: 652.0), ring(6.0, lambda e: 652.0)]
    s = Part.Solid(Part.Shell([Part.makeRuledSurface(c[i], c[(i + 1) % 4]) for i in range(4)]))
    if s.Volume < 0: s.reverse()
    return s


def history(doc):
    import FreeCAD, Part, paramdoc as pd
    V = FreeCAD.Vector; P = pd.params(doc, PARAMS); val = pd._v
    def at(sk, **k):                                             # a sketch's origin, bound to the sheet
        b = sk.Placement.Base
        for ax, ref in k.items(): setattr(b, ax, val(ref))
        sk.Placement.Base = b
        for ax, ref in k.items():
            if isinstance(ref, pd.Ref): sk.setExpression(f".Placement.Base.{ax}", ref.expr)
        return sk
    xy = lambda: pd.frame(V(), V(1, 0, 0), V(0, 1, 0)); yz = lambda: pd.frame(V(), V(0, 1, 0), V(0, 0, 1)); xz = lambda: pd.frame(V(), V(1, 0, 0), V(0, 0, 1))
    s = lambda *p: [(q, None) for q in p]
    def plan(b, n, z0, z1, pts, kind=pd.pad):                    # an outline seen from above, z0..z1
        return pd.pad(b, at(pd.polygon(b, n, xy(), pts), z=z0), z1 - z0, name=n + "_pad") if kind is pd.pad else pd.pocket(b, at(pd.polygon(b, n, xy(), pts), z=z1), z1 - z0, name=n + "_cut")
    def side(b, n, x0, x1, pts, cut=False):                      # an outline seen from the side, x0..x1
        sk = pd.polygon(b, n, yz(), pts)
        return pd.pocket(b, at(sk, x=x1), x1 - x0, name=n + "_cut") if cut else pd.pad(b, at(sk, x=x0), x1 - x0, name=n + "_pad")
    def turn(b, n, x0, x1, r0, r1, dy=0.0, kind=pd.groove):      # a band round the bend's axis (along X)
        fr = pd.frame(V(), V(0, 0, 1), V(1, 0, 0))               # sketch x = Z (radius), y = X (the axis)
        return kind(b, at(pd.outline(b, n, fr, s((r0, x0), (r1, x0), (r1, x1), (r0, x1))), y=P.HUMP_Y + dy, z=P.HUMP_Z), name=n + "_turn")
    def bore(b, n, z, r, deep, up):
        return pd.pocket(b, at(pd.circles(b, n, xy(), [(0.0, P.AXIS_Y)], r), z=z), deep, reversed=up, name=n + "_cut")

    raw = doc.addObject("Part::Feature", "CamSpace"); raw.Shape = cam_space(FreeCAD, Part); raw.Label = "Over the ramp (from the script: the roller's path)"; raw.Visibility = False
    cam = doc.addObject("PartDesign::Body", "Cam"); cam.Label = "Over the ramp"; cam.BaseFeature = raw
    b = doc.addObject("PartDesign::Body", "Bracket"); b.Label = "Bracket r7"
    pd.pad(b, at(pd.circles(b, "Ring", xy(), [(0.0, P.AXIS_Y)], P.RING_RO), z=P.BOT_Z), 23.0, name="Ring_pad")
    bore(b, "Ring_bore", P.BORE_Z, P.RING_RI, 20.0, True)
    pd.boolean(b, [cam], "Cut", "Ramp")
    side(b, "Foot", P.FOOT_X0, P.FOOT_X1, s((P.FOOT_Y, P.BOT_Z), (P.BACK_Y, P.BOT_Z), (P.BACK_Y, P.FOOT_TOP), (P.FOOT_Y, P.FOOT_TOP)))
    W, L, back = P.HALF_W, P.LEFT_W, P.FOOT_Y + 1.0
    wide = val(L) > val(W) + 0.1                                 # slot 4: a little wider to the left; its web runs out to that in one straight wall
    nose = P.NOSE_Y - P.NOSE_X
    plan(b, "Web", P.BOT_Z, P.WEB_Z, s((W, P.AXIS_Y), (W, back), (L * -1, back), *([(L * -1, nose + L)] if wide else []), (W * -1, P.AXIS_Y)))
    plan(b, "Spine", P.BOT_Z, P.HUMP_BOT, s((P.NOSE_X, P.NOSE_Y), (W, nose + W), (W, back), (L * -1, back), (L * -1, nose + L), (P.NOSE_X * -1, P.NOSE_Y)))
    # the hump: the lips' arc, and from it one straight face, tangent, down to the foot at the hump's bottom
    hy, hz, R = (PARAMS[k][0] for k in ("HUMP_Y", "HUMP_Z", "LIP_R")); fy, fz = PARAMS["FOOT_Y"][0] - hy, PARAMS["HUMP_BOT"][0] - hz
    t0 = math.atan2(fz, fy) + math.acos(R / math.hypot(fy, fz)); t1 = math.radians(END); tm, far = (t0 + t1) / 2, 1 / math.cos((t1 - t0) / 2)
    c1, s1, tail = math.cos(t1), math.sin(t1), 0.3               # the end face is square to the saddle; 0.3 straight past the arc
    corner = (P.HUMP_Y + P.LIP_R * (far * math.cos(tm)), P.HUMP_Z + P.LIP_R * (far * math.sin(tm)))
    side(b, "Hump", L * -1, W, [((P.HUMP_Y + (P.HUMP_BOT - P.HUMP_Z) * (c1 / s1) - tail / s1, P.HUMP_BOT), None), ((P.FOOT_Y, P.HUMP_BOT), None), (corner, P.LIP_R),
                                ((P.HUMP_Y + P.LIP_R * c1 - tail * s1, P.HUMP_Z + P.LIP_R * s1 + tail * c1), None)])
    turn(b, "Channel", P.CHAN_X0, P.CHAN_X1, P.SADDLE_R, P.CHAN_R)
    # the leg's channel below the bend, and the window behind the bend through the foot's back
    mid = [(P.HUMP_Y + 40.0 * math.cos(math.radians(a)), P.HUMP_Z + 40.0 * math.sin(math.radians(a))) for a in (8, 20, 32)]
    end = P.HUMP_Y + 40.0 * math.cos(math.asin((PARAMS["WIN_TOP"][0] - hz) / 40.0)); low = P.HUMP_Y + P.SADDLE_R
    slope = P.LEAN / 7.0
    side(b, "Window", P.CHAN_X0, P.CHAN_X1, s((low - slope * (P.HUMP_Z - P.BOT_Z + 1.0), P.BOT_Z - 1.0), (P.BACK_Y + 1.0, P.BOT_Z - 1.0), (P.BACK_Y + 1.0, P.WIN_TOP), (end, P.WIN_TOP),
                                             *mid[::-1], (low, P.HUMP_Z)), cut=True)
    if NX is not None:                                           # the next tool's leg: its channel in the foot, and a 45 deg face in front of it
        xl, xr = NX - R6D["BW"] / 2 - 0.5, NX + R6D["BW"] / 2 + 0.5; far_x = max(xr, HW + 2.0)
        P2 = [(xl, P.NEXT_Y), (xl, P.FOOT_Y), (far_x, P.FOOT_Y - (far_x - xl))] + ([(far_x, P.FOOT_Y)] if far_x - xr > 0.05 else []) + ([(xr, P.FOOT_Y)] if far_x - xr > 0.05 else []) + [(xr, P.NEXT_Y)]
        plan(b, "Next_leg", P.BOT_Z - 1.0, P.FOOT_TOP + 1.0, s(*P2), kind=pd.pocket)
    bolts = [(P.BOLT_XA, P.BOLT_Z), (P.BOLT_XB, P.BOLT_Z)]
    pd.pocket(b, at(pd.circles(b, "Bolts", xz(), bolts, P.BOLT_R), y=P.FOOT_Y), 11.0, name="Bolts_cut")
    pd.pocket(b, at(pd.circles(b, "Heads", xz(), bolts, P.HEAD_R), y=P.FOOT_Y), P.HEAD_DEEP, name="Heads_cut")
    bore(b, "Key", P.BOT_Z, P.KEY_R, P.BORE_Z - P.BOT_Z + 0.5, True)
    bore(b, "Insert", P.HUMP_BOT, P.INSERT_R, P.INSERT_DEEP, True)

    u = doc.addObject("PartDesign::Body", "Support"); u.Label = "Print support (one block, pull it out by its tail)"
    g = P.SUP_GAP; x0, x1 = P.CHAN_X0 + P.SUP_SIDE, P.CHAN_X1 - P.SUP_SIDE
    side(u, "Block", x0, x1, s((low + g - slope * (P.HUMP_Z - P.TAIL_Z), P.TAIL_Z), (P.BACK_Y, P.TAIL_Z), (P.BACK_Y, P.SUP_TOP), (P.HUMP_Y + 24.0, P.SUP_TOP), (low + g, P.HUMP_Z)))
    turn(u, "Under_saddle", x0 - 1.0, x1 + 1.0, 0.0, P.SADDLE_R, dy=g)
    xc = (P.CHAN_X0 + P.CHAN_X1) / 2.0
    turn(u, "Ridges_a", xc + P.RIDGE_X0, xc + P.RIDGE_X1, 0.0, P.SADDLE_R + P.RIDGE_DEEP, dy=g)
    turn(u, "Ridges_b", xc - P.RIDGE_X1, xc - P.RIDGE_X0, 0.0, P.SADDLE_R + P.RIDGE_DEEP, dy=g)
    doc.recompute()
    return b, u


def main():
    import FreeCAD, Part, MeshPart, printchamfer, teardrop as td, floating
    V = FreeCAD.Vector; fails = []
    def check(ok, msg):
        log(("ok    " if ok else "FAIL  ") + msg)
        if not ok: fails.append(msg)
    os.makedirs(OUT, exist_ok=True)
    doc = FreeCAD.newDocument("LoopArmR7Bracket")
    doc.License, doc.LicenseURL, doc.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
    b, u = history(doc)
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or (o.TypeId == "Sketcher::SketchObject" and (o.solve() != 0 or not o.FullyConstrained))]
    check(not bad, f"the history: every sketch fully constrained, every feature computes {bad}")
    part, sup = b.Shape.removeSplitter(), u.Shape.removeSplitter()
    for n, s in (("bracket", part), ("support", sup)): check(s.isValid() and len(s.Solids) == 1, f"{n}: one valid solid, {s.Volume:.0f} mm3, {len(s.Faces)} faces ({len(s.Solids)} solids)")
    if fails: raise RuntimeError("the solids failed; nothing else to check")
    part, sup = Part.Solid(part.Solids[0]), Part.Solid(sup.Solids[0])
    r6b, yoke = (Part.read(os.path.join(R6, f"loop_arm_{n}.step")) for n in ("bracket", "yoke"))
    for s in (r6b, yoke): s.translate(V(-X0, 0, 0))
    log(f"info  volume {part.Volume / 1000:.1f} cm3 (r6 {r6b.Volume / 1000:.1f}); faces {len(part.Faces)} (r6 {len(r6b.Faces)})")

    # ---- print preparation, in the print pose: back face on the bed, -Y up ----
    prof = os.path.join(REPO, "cad/data/print-profile.json"); CH, TD = printchamfer.profile(prof), td.profile(prof); UP = V(0, -1, 0)
    try: sc, info = printchamfer.chamfer(part, UP, CH["bottom"], CH["top"], CH["step"])
    except Exception as ex: sc, info = part, None; check(False, f"print chamfers refused ({ex})")
    # the ring's bore ends on the ramp, higher at the dock than round the rest: the tool's own point, run out through the peak
    sc = sc.cut(td.point(V(0, 448.0, PARAMS["BORE_Z"][0]), V(0, 0, 1), UP, PARAMS["RING_RI"][0], 14.0, TD["apex"]))
    st, tds = td.teardrop(sc, UP, **TD); st = st.removeSplitter()
    if info: log(f"info  not chamfered: {info['failed']}")
    if info: log(f"info  chamfers {info['bottom']} bottom, {info['top']} top ({len(info['reduced'])} reduced, {len(info['failed'])} refused); points {[(r['kind'], round(r['r'], 2)) for r in tds if r['action'] != 'none']}")
    check(st.isValid() and len(st.Solids) == 1 and 0.95 * part.Volume < st.Volume < part.Volume, f"print-ready: one valid solid ({part.Volume:.0f} -> {st.Volume:.0f} mm3)")
    miss = td.missing(st, UP, **TD); check(not miss, f"every bore that lies flat has its shallow point ({len(miss)} without) {miss}")
    st = Part.Solid(st.Solids[0])

    # ---- what r6's bracket did, this one does ----
    top = lambda s, r, a: max((v.Z for v in s.common(Part.makeLine(V(r * math.sin(math.radians(a)), 448.0 - r * math.cos(math.radians(a)), 640), V(r * math.sin(math.radians(a)), 448.0 - r * math.cos(math.radians(a)), 650))).Vertexes), default=0.0)
    flat8 = lambda r, a: ramp_env(8.0, a) + (ramp_env(13.0, a) - ramp_env(8.0, a)) * (r - 8.0) / 5.0      # r6 built it straight from r 8 to r 13
    w1 = max(abs(top(st, r, a) - flat8(r, a)) for a in range(-93, 94, 3) for r in (9.3, 10.5, 11.7))
    w2 = max(abs(top(st, 10.5, a) - top(r6b, 10.5, a)) for a in (-60, -20.5, -14, -8, -2, 0, 1.5, 6, 10, 17.5, 19, 22, 75))
    check(w1 < 0.01 and w2 < 0.01, f"the ramp under the roller is r6's: largest difference {w1:.4f} mm at 189 points (+-93 deg), and {w2:.4f} against r6's own solid at 13")
    def rot(s, a): s = s.copy(); s.rotate(V(0, 448, 0), V(0, 0, 1), a); return s
    hit = max(rot(yoke, a).common(st).Volume for a in range(-90, 91, 30))
    check(hit < 0.5, f"the yoke turns free in it (overlap {hit:.3f} mm3)")
    check(st.BoundBox.ZMax <= 679.0, f"under the roof felt: top Z {st.BoundBox.ZMax:.2f} <= 679")
    leg = lambda x, z1: Part.makeBox(9.1, 5.1, z1 - 560, V(x - 4.55, 471.45, 560))
    legs = [leg(DX, 630.0)] + ([leg(NX, 679.0)] if NX is not None else [])
    g = min(st.distToShape(l)[0] for l in legs); check(g >= 0.4, f"the hanging legs clear it: this tool's, and the next tool's: {g:.2f}")
    face = Part.makeBox(9.0, 60, 60, V(DX - 4.5, 400, 633)).common(Part.makeCylinder(37.44, 9.0, V(DX - 4.5, 434, 633), V(1, 0, 0))).cut(Part.makeCylinder(37.0, 9.0, V(DX - 4.5, 434, 633), V(1, 0, 0)))
    face = face.cut(Part.makeBox(20, 60, 100, V(DX - 10, 434 - 60 - 37.45 * math.sin(math.radians(END - 90)) + 0.6, 600)))
    under = st.common(face).Volume / face.Volume; over = st.common(Part.makeCylinder(43.0, 9.0, V(DX - 4.5, 434, 633), V(1, 0, 0)).cut(Part.makeCylinder(37.47, 9.0, V(DX - 4.5, 434, 633), V(1, 0, 0)))).Volume
    check(under > 0.985 and over < 0.01, f"the saddle carries the bundle over its whole bend, 0 to {END} deg ({under:.1%} of its face), and nothing stands in the bundle's way ({over:.3f} mm3)")
    sh = json.load(open(os.path.join(REPO, "cad/data/bowden_swing_arm_feed_urow_p448_shapes.json")))["shapes"]["ramp 112 20 6 18"][str(SLOT - 1)]
    near = []
    ahead = lambda s: s.common(Part.makeBox(200, 60, 100, V(-100, 370, 600)))      # past the top of the bend, where it leaves the saddle
    a7, a6 = ahead(st), ahead(r6b)
    for w in [sh["parked"]] + [w for w in sh["walk"] if w.get("X")]:
        X = w["X"]; X = X if isinstance(X[0], list) else [X[j:j + 3] for j in range(0, len(X), 3)]
        p = [V(q[0] - X0, q[1], q[2]) for q in X if 380 < q[1] < 440 and q[2] > 640]
        if len(p) > 1: e = Part.makePolygon(p); near.append(a7.distToShape(e)[0] - a6.distToShape(e)[0])
    check(near and min(near) > -0.05, f"where the bundle leaves the saddle it comes no nearer than on r6's, in {len(near)} positions (difference {min(near):+.2f} at worst)")
    if NX is not None:
        w = min(sum(e.Length for e in st.common(Part.makeLine(V(NX + 4, y, 660), V(max(M5), y, 660))).Edges) for y in (470.9 + 0.2, 472, 474, 474.9))
        check(w >= 2.4, f"the wall between the next tool's channel and the M5's head: {w:.2f} (r6 on slots 1 to 3: 1.0)")
    for x in M5:
        q = st.common(Part.makeCylinder(4.6, 60, V(x, 474.9, 660), V(0, -1, 0))).Volume
        check(q < 0.01, f"M5 at X {x:+.0f}: its head and a straight key are free from the front ({q:.2f} mm3; r6's shelf stood in one)")
    key = Part.makeCylinder(3.0, 11.0, V(0, 448, 626)).fuse(Part.makeCylinder(1.9, 5.9, V(0, 448, 655.55)))
    check(st.common(key).Volume < 0.01, "the yoke's screw and key come up through the web, its insert goes into the hump")

    # ---- the print support: one block, and it comes out with needle-nose pliers ----
    k = sup.copy(); k.translate(V(0, -0.19, 0)); gy = k.distToShape(st)[0]
    check(gy > 1e-4 and abs(sup.BoundBox.YMax - 480) < 1e-6 and abs(st.BoundBox.YMax - 480) < 1e-6, f"the support stands on the bed, one layer (0.2) under the saddle along the print's up")
    pulled = 0.0
    for i in range(1, 31): k = sup.copy(); k.translate(V(0, float(i), 0)); pulled = max(pulled, k.common(st).Volume)
    check(pulled < 1e-6, f"it comes straight out of the back without touching ({pulled:.3f} mm3 at every mm)")
    bb = sup.common(Part.makeBox(100, 100, 13.5, V(-50, 420, 612))).BoundBox
    jaw = [Part.makeBox(5.0, bb.YLength, 13.0, V(x, bb.YMin, 612.2)) for x in (bb.XMin - 5.0, bb.XMax)]
    jawed = max(j.common(st).Volume for j in jaw)
    check(jawed < 1e-6 and bb.XLength >= 6 and bb.YLength >= 6 and bb.ZLength >= 12, f"its tail is a solid {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} grip outside the part, with 5 mm free on both sides for the jaws")

    # ---- STL as printed ----
    def flat(s): s = s.copy(); s.rotate(V(), V(1, 0, 0), -90); return s
    pr, ps = flat(st), flat(sup); c = pr.fuse(ps).BoundBox; mv = V(-c.Center.x, -c.Center.y, -pr.BoundBox.ZMin); pr.translate(mv); ps.translate(mv)
    m = MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.02, AngularDeflection=0.1)
    # FreeCAD also flags neighbours that only touch, so each flagged pair is measured: how far each facet reaches through
    # the other's plane (a real crossing needs both; an exact edge-through-facet test found none, 2026-12-21)
    def through(i, j):
        t, q = ([V(*p) for p in m.Facets[k].Points] for k in (i, j)); n = (q[1] - q[0]).cross(q[2] - q[0])
        if n.Length < 1e-12: return 0.0
        n.normalize(); d = [(p - q[0]).dot(n) for p in t]; return max(0.0, min(max(d), -min(d)))
    pairs = m.getSelfIntersections() if m.hasSelfIntersections() else []; deep = max((min(through(i[0], i[1]), through(i[1], i[0])) for i in pairs), default=0.0)
    check(m.isSolid() and not m.hasNonManifolds() and deep < 0.005, f"its STL is closed and manifold ({m.CountFacets} facets); {len(pairs)} pairs flagged as touching, none deeper than {deep:.4f}")
    fl = floating.floating_starts([V(p.x, p.y, p.z) for p in m.Points], [f.PointIndices for f in m.Facets], 0.0)
    held = lambda z, q: ps.distToShape(Part.Vertex(V((q[0] + q[1]) / 2, (q[2] + q[3]) / 2, z - 0.2)))[0] < 1.0
    free = [(round(z, 1), [round(t, 1) for t in q]) for z, q, *_ in fl if not held(z, q)]
    check(not free, f"nothing starts in mid-air ({free}; {len(fl) - len(free)} on the support)")
    m2 = MeshPart.meshFromShape(Shape=ps, LinearDeflection=0.02, AngularDeflection=0.1); m.addMesh(m2)
    m.write(os.path.join(OUT, "loop_arm_r7_bracket.stl"))
    for n, s in (("", st), ("_support", sup)):
        s = s.copy(); s.translate(V(X0, 0, 0)); s.exportStep(os.path.join(OUT, f"loop_arm_r7_bracket{n}.step"))
    f = doc.addObject("Part::Feature", "Baked_bracket"); f.Shape = st; f.Label = "Bracket, as printed (from the script; don't edit)"
    doc.recompute(); doc.saveAs(os.path.join(OUT, "loop_arm_r7_bracket_history.FCStd"))
    log("loop_arm_r7: bracket: " + ("OK" if not fails else f"FAILED ({len(fails)})"))


try: main()
except Exception: log("FAILED\n" + traceback.format_exc())
finally: _log.flush(); os._exit(0)
