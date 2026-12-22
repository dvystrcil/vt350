# SPDX-License-Identifier: GPL-3.0-or-later
# Guides for setting the A4Tv2 cowls' three dock heat-set inserts square, left and right, plus a bore coupon and a
# practice block (vt350#442; owner 2026-12-03: "getting the heat inserts aligned perfectly will be very difficult. we
# will need to figure out a jig"). Built as editable histories (paramdoc).
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/cowl_insert_guide_fc.py
#   GUIDE_PART=left|right|coupon ...   one of them (three processes in one heavy-run job: cowl_insert_guide_run.sh)
#   GUIDE_FROM=<edited cowl_insert_guide_left.FCStd> ...   take that part's sheet values, rebuild, check, export
#   GUIDE_RED=shift|deep   red runs: a bore 1 mm off its pocket / a plate too thick for the iron's tip; checks must fail
# Out ($GUIDE_OUT, default ~/Documents/VT350/prints/cowl-insert-guide): per part .FCStd (history + Baked_), .stl and .step
# as printed, slice-<part>/; per side an -assembly.FCStd (cowl, guide, inserts) for fc-viewer.
# Reads the two cowls as breps (cad/studies/dock_extract_fc.py takes them out of lite-N); opens and saves no model.
#
# Why: the pockets (dia 4.8 x 3.4, lite-68) are square to the dock screws, and the cowl's flat outer face is 10 deg off
# that. Pressed square to the face, an insert goes in 10 deg crooked, into a pocket with ~1 mm of cowl round it.
#
# The guide lies on the outer face. A ring drops into the cowl's round fan intake (its throat, dia 28.6) and places it; lips on the
# cowl's two straight sides stop it turning. A bore over each pocket, on the pocket's own axis, holds the insert upright.
# The iron's tip (owner: dia 4.75 x 4.6) follows it down and reaches the seat before its shoulder meets the plate.
# The frame of every body: Z = 0 on the cowl's outer face, +Z into the cowl, the intake's centre at X = Y = 0, X along
# the pockets' lean. Print: the plate's outer face on the bed (+Z up); the practice block pocket side up (-Z up).
import FreeCAD, Part, json, numpy as np, math, os, subprocess, sys, time, traceback
_REPO = os.environ.get("VT350_REPO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import paramdoc as pd, printchamfer, floating
import teardrop as td
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = os.environ.get("GUIDE_OUT", os.path.expanduser("~/Documents/VT350/prints/cowl-insert-guide"))
BREPS = os.path.join(os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review")), "breps")
COWLS = {"left": "A4Tv014", "right": "A4Tv073"}        # lite-91's object names
FROM, RED, PART = os.environ.get("GUIDE_FROM"), os.environ.get("GUIDE_RED", ""), os.environ.get("GUIDE_PART", "")   # PART: left, right or coupon
PROF = os.path.join(_REPO, "cad/data/print-profile.json"); CH = printchamfer.profile(PROF); TD = td.profile(PROF)
LICENSE, LICENSE_URL = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html"
INSERT_L, INSERT_D, TIP_L, TIP_D, TIP_SPARE = 3.0, 5.0, 4.6, 4.75, 0.3    # YuGtcen M3x3x5; the owner's iron tip
SEAT, POCKET_R, POCKET_L, SPOT_R = 0.685, 2.4, 3.4, 2.75    # lite-68: spot-face floor along the axis from the outer face
EDGE_LEAD = 0.4                                             # lead-in on the ring's outer top edge
COMMON = {
    "PLATE_T": (3.0, "plate thickness"), "BORE_D": (5.1, "guide bore: insert OD 5.0 + 0.1 (pick from the coupon)"),
    "TILT": (10.0, "pocket axis off the cowl's outer face normal, deg"),
}
SIDES = {   # measured on lite-91's cowls in the frame above; main() re-measures the pockets and the intake
    "left": {"PKA_X": 12.233, "PKA_Y": 23.347, "PKB_X": -6.552, "PKB_Y": -24.403, "PKC_X": 13.756, "PKC_Y": -24.403,
             "SIDE_N": -24.2, "SIDE_P": 17.541},
    "right": {"PKA_X": 20.633, "PKA_Y": -23.347, "PKB_X": 1.848, "PKB_Y": 24.403, "PKC_X": 22.156, "PKC_Y": 24.403,
              "SIDE_N": -15.8, "SIDE_P": 25.941},
}
NOTES = {"PKA": "single pocket", "PKB": "pair, inner", "PKC": "pair, outer", "SIDE_N": "cowl's side at -X, 1 mm in",
         "SIDE_P": "cowl's side at +X, 2 mm in (it flares)"}
GUIDE = {
    "INTAKE_R": (14.3, "cowl's fan intake, radius at its throat 1 mm in"), "LOC_CLEAR": (0.1, "ring and lips clear of the cowl by this, each side"),
    "RING_W": (2.6, "ring wall"), "LOC_H": (2.0, "ring and lip height"), "LIP_W": (2.5, "lip width"),
    "LIP_P0": (9.0, "+X lips: from this |Y|"), "LIP_P1": (18.0, "to this"), "LIP_N0": (6.0, "-X lips: from this |Y|"), "LIP_N1": (13.0, "to this"),
    "HALF_Y": (30.5, "plate half length"), "CORNER": (4.0, "plate corner round"),
}
SIZES = (4.9, 5.0, 5.1, 5.2, 5.3)
COUPON = {"PITCH": (12.0, "station pitch"), "BLK_X0": (-8.0, "block's end"), "BLK_X1": (56.0, "block's other end"), "BLK_Y": (8.0, "block half width"),
          "FIT": (0.15, "lips clear of the block"), "LIP_W": (2.5, "lip width"), "LIP_H": (3.0, "lip height"), "BLK_H": (9.0, "block height")}
LOG = open(os.path.join(_REPO, f"cad/data/logs/cowl_insert_guide{'_' + PART if PART else ''}{'_red' if RED else ''}.log"), "w"); T0 = time.time(); ERR = []; DATA = {}
def say(*a): LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()
def check(ok, msg):
    say(("ok   " if ok else "FAIL ") + msg)
    if not ok: ERR.append(msg)
def axis(deg): return V(math.sin(math.radians(deg)), 0, math.cos(math.radians(deg)))


def rect(x0, y0, x1, y1, r=None): return [((x0, y0), r), ((x1, y0), r), ((x1, y1), r), ((x0, y1), r)]


def bore(body, P, name, x, y, dia, depth=None, back=None):
    """a hole on the tilted axis through (x, y) on the cowl's face: through all, or `depth` deep from `back` along the axis"""
    a = axis(P.TILT.value); o = V(pd._v(x), pd._v(y), 0)
    if back is not None: o = o + a * back
    sk = pd.circles(body, name, pd.frame(o, V(a.z, 0, -a.x), V(0, 1, 0)), [(0, 0)], dia / 2)
    if back is None:
        for k, r in (("x", x), ("y", y)):
            if isinstance(r, pd.Ref): sk.setExpression(f"Placement.Base.{k}", r.expr)
    pd.pocket(body, sk, depth=depth, reversed=depth is not None, name="Cut_" + name)


def guide(doc, side, vals):
    p = {**COMMON, **GUIDE, **{k: (v, NOTES.get(k[:3], NOTES.get(k, "")) + (" (cowl's face, mm)" if k[:2] == "PK" else "")) for k, v in SIDES[side].items()}}
    p = {k: ((vals[k], t[1]) if k in vals else t) for k, t in p.items()}
    P = pd.params(doc, p); b = doc.addObject("PartDesign::Body", f"Guide_{side}")
    X, Y = V(1, 0, 0), V(0, 1, 0); f0 = pd.frame(V(), X, Y)
    xn, xp = P.SIDE_N - P.LOC_CLEAR, P.SIDE_P + P.LOC_CLEAR
    pd.pad(b, pd.outline(b, "Plate", f0, rect(xn - P.LIP_W, -P.HALF_Y, xp + P.LIP_W, P.HALF_Y, P.CORNER)), P.PLATE_T, reversed=True, name="Pad_Plate")
    pd.pad(b, pd.circles(b, "Ring", f0, [(0, 0)], P.INTAKE_R - P.LOC_CLEAR), P.LOC_H, name="Pad_Ring")
    pd.pocket(b, pd.circles(b, "Window", f0, [(0, 0)], P.INTAKE_R - P.LOC_CLEAR - P.RING_W), name="Cut_Window")
    for n, x0, x1, y0, y1 in (("LipP1", xp, xp + P.LIP_W, P.LIP_P0, P.LIP_P1), ("LipP2", xp, xp + P.LIP_W, -P.LIP_P1, -P.LIP_P0),
                              ("LipN1", xn - P.LIP_W, xn, P.LIP_N0, P.LIP_N1), ("LipN2", xn - P.LIP_W, xn, -P.LIP_N1, -P.LIP_N0)):
        pd.pad(b, pd.outline(b, n, f0, rect(x0, y0, x1, y1)), P.LOC_H, name="Pad_" + n)
    for n in ("PKA", "PKB", "PKC"):
        bore(b, P, "Bore_" + n, getattr(P, n + "_X") + (1.0 if RED == "shift" and n == "PKA" else 0.0), getattr(P, n + "_Y"), P.BORE_D)
    # which guide is it: one hole by the plate's corner for the left, two for the right
    sgn = 1 if side == "left" else -1
    pd.pocket(b, pd.circles(b, "Mark", f0, [(xn + 3.0 + 3.5 * k, 26.0 * sgn) for k in range(1 if side == "left" else 2)], 0.9), name="Cut_Mark")
    doc.recompute(); return b, {k: v[0] for k, v in p.items()}


def coupon(doc):
    p = {**COMMON, **COUPON}; P = pd.params(doc, p); b = doc.addObject("PartDesign::Body", "Coupon")
    f0 = pd.frame(V(), V(1, 0, 0), V(0, 1, 0)); a0, a1, w = P.BLK_X0 - P.FIT, P.BLK_X1 + P.FIT, P.BLK_Y + P.FIT
    pd.pad(b, pd.outline(b, "Plate", f0, rect(a0 - P.LIP_W, -w - P.LIP_W, a1 + P.LIP_W, w + P.LIP_W, 3.0)), P.PLATE_T, reversed=True, name="Pad_Plate")
    pd.pad(b, pd.outline(b, "Rim", f0, rect(a0 - P.LIP_W, -w - P.LIP_W, a1 + P.LIP_W, w + P.LIP_W, 3.0)), P.LIP_H, name="Pad_Rim")
    pd.pocket(b, pd.outline(b, "Nest", f0, rect(a0, -w, a1, w)), depth=P.LIP_H, reversed=True, name="Cut_Nest")
    for i, d in enumerate(SIZES):
        bore(b, P, f"Bore_{int(d * 10)}", P.PITCH * i, 0, d)
        pd.pocket(b, pd.circles(b, f"Dots_{int(d * 10)}", f0, [(12.0 * i - 1.1 * i + 2.2 * k, -6.0) for k in range(i + 1)], 0.6), name=f"Cut_Dots_{int(d * 10)}")
    doc.recompute(); return b, {k: v[0] for k, v in p.items()}


def block(doc):
    p = {**COMMON, **COUPON}; P = pd.params(doc, p); b = doc.addObject("PartDesign::Body", "PracticeBlock")
    f0 = pd.frame(V(), V(1, 0, 0), V(0, 1, 0))
    pd.pad(b, pd.outline(b, "Block", f0, rect(P.BLK_X0, -P.BLK_Y, P.BLK_X1, P.BLK_Y)), P.BLK_H, name="Pad_Block")
    for i in range(len(SIZES)):
        bore(b, P, f"Spot_{i + 1}", P.PITCH * i, 0, 2 * SPOT_R, depth=SEAT + 2.0, back=-2.0)
        bore(b, P, f"Pocket_{i + 1}", P.PITCH * i, 0, 2 * POCKET_R, depth=SEAT + POCKET_L + 2.0, back=-2.0)
    doc.recompute(); return b, {k: v[0] for k, v in p.items()}


def cowl_local(side):
    """the cowl in the guide's frame, with its pockets' axes and intake as measured on the solid"""
    s = Part.Shape(); s.importBrep(os.path.join(BREPS, COWLS[side] + ".brep"))
    F = max((f for f in s.Faces if isinstance(f.Surface, Part.Plane)), key=lambda f: f.Area); Z = -F.normalAt(0, 0)
    pk = [f for f in s.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - POCKET_R) < 0.02]
    # the intake is bevelled: 15.1 at the face, its throat (the narrowest cylinder, coaxial) ~1 mm in: that one places the ring
    ic = min((e.Curve for w in F.Wires for e in w.Edges if isinstance(e.Curve, Part.Circle) and e.Curve.Radius > 10), key=lambda c: abs(c.Radius - 15.1))
    throat = min(f.Surface.Radius for f in s.Faces if isinstance(f.Surface, Part.Cylinder) and 12 < f.Surface.Radius < 16
                 and f.Surface.Axis.cross(Z).Length < 1e-6 and (f.Surface.Center - ic.Center).cross(Z).Length < 1e-3)
    ax = [(f.Surface.Axis * (1 if f.Surface.Axis.dot(Z) > 0 else -1)).normalize() for f in pk]
    X = (ax[0] - Z * ax[0].dot(Z)).normalize(); M = FreeCAD.Placement(ic.Center, FreeCAD.Rotation(X, Z.cross(X), Z, "ZXY")).inverse()
    L = s.copy(); L.Placement = M.multiply(L.Placement)     # not transformShape: it broke this imported shape (LESSONS)
    pts = []
    for f, a in zip(pk, ax):
        c, d = M.multVec(f.Surface.Center), M.Rotation.multVec(a); q = c - d * (c.z / d.z)
        pts.append((q.x, q.y, math.degrees(d.getAngle(V(0, 0, 1)))))
    return L, sorted(pts), throat


def cloud(shape, step=0.8, zmax=None):
    """points all over a shape's surface: the corners of its triangles and points inside the large ones"""
    P, T = shape.tessellate(0.03); out = {(round(q.x, 3), round(q.y, 3), round(q.z, 3)) for q in P}
    for t in T:
        a, b, c = (P[k] for k in t); m = max(1, int(max((a - b).Length, (b - c).Length, (c - a).Length) / step))
        if zmax is not None and min(a.z, b.z, c.z) > zmax: continue
        for i in range(m + 1):
            for j in range(m + 1 - i):
                q = a + (b - a) * (i / m) + (c - a) * (j / m); out.add((round(q.x, 3), round(q.y, 3), round(q.z, 3)))
    return np.array([q for q in out if zmax is None or q[2] <= zmax])


CELL = 2.0


def tris(shape):
    P, T = shape.tessellate(0.03); return np.array([[tuple(P[k]) for k in t] for t in T])


def inside(Q, T):
    """which points are inside the closed mesh T: a ray along +Z from each crosses it an odd number of times (the
    solid's own isInside took minutes for the few thousand points a fit needs)"""
    out = np.zeros(len(Q), bool)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    k = np.abs(d) > 1e-12; a, b, c, d = a[k], b[k], c[k], d[k]
    lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    cell = np.floor(Q[:, :2] / CELL).astype(int); order = np.lexsort(cell.T); cuts = np.flatnonzero(np.diff(cell[order], axis=0).any(1)) + 1
    for g in np.split(order, cuts) if len(Q) else []:                  # one CELL x CELL column at a time: only the triangles over it
        x0, y0 = cell[g[0]] * CELL
        n = (lo[:, 0] <= x0 + CELL + 1e-3) & (hi[:, 0] >= x0) & (lo[:, 1] <= y0 + CELL + 1e-3) & (hi[:, 1] >= y0) & (hi[:, 2] >= Q[g, 2].min())
        A, B, C, D = a[n], b[n], c[n], d[n]; x, y, z = (Q[g, j][:, None] + (1.3e-5, 0.7e-5, 0)[j] for j in range(3))      # off the mesh's own edges
        u = ((x - A[:, 0]) * (C[:, 1] - A[:, 1]) - (y - A[:, 1]) * (C[:, 0] - A[:, 0])) / D
        v = ((B[:, 0] - A[:, 0]) * (y - A[:, 1]) - (B[:, 1] - A[:, 1]) * (x - A[:, 0])) / D
        h = (u >= 0) & (v >= 0) & (u + v <= 1) & (A[:, 2] + u * (B[:, 2] - A[:, 2]) + v * (C[:, 2] - A[:, 2]) > z)
        out[g] = h.sum(1) % 2 == 1
    return out


def bite(gp, gt, cp, ct, x=0.0, y=0.0, z=0.0, a=0.0):
    """how many surface points of either part (gp, cp) are inside the other's mesh (ct, gt), the guide moved and turned"""
    r = math.radians(a); R = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]); t = np.array([x, y, z])
    q = gp @ R.T + t; q = q[q[:, 2] > 0]; w = (cp - t) @ R
    lo, hi = gt.min((0, 1)), gt.max((0, 1)); w = w[((w > lo) & (w < hi)).all(1)]
    return int(inside(q, ct).sum() + inside(w, gt).sum())


def history_ok(body, n):
    sk = [o for o in body.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
    bad += [o.Label for o in body.Group if "Invalid" in o.State or "Error" in o.State]
    check(not bad and body.Shape.isValid() and len(body.Shape.Solids) == 1, f"{n}: history: {len(sk)} sketches fully constrained, every feature recomputes, one valid solid ({bad})")


def finish(doc, body, n, up, leave=None, lead=None):
    """print chamfers, print checks, files; returns the baked shape in the part's own frame"""
    b, info = printchamfer.chamfer(body.Shape, up, leave=leave, **CH)
    if lead:
        es = [e for e in b.Edges if lead(e)]; b = b.makeChamfer(EDGE_LEAD, es)
        check(len(es) == 1, f"{n}: lead-in on the ring's outer edge ({len(es)})")
    check(b.isValid() and len(b.Solids) == 1 and not info.get("failed"), f"{n}: baked: one valid solid {b.Volume / 1000:.2f} cm3; chamfers {info['bottom']} bed, {info['top']} top, failed {info.get('failed')}")
    left = td.missing(b, up, **TD); check(not left, f"{n}: no bore needs a point ({left})")
    pr = b.copy(); pr.transformShape(FreeCAD.Placement(V(), FreeCAD.Rotation(up, V(0, 0, 1))).toMatrix(), True, False)
    bb = pr.optimalBoundingBox(False, False); pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    stl = os.path.join(OUT, n + ".stl"); _, (ld, ad), rpt, _ = clean_mesh(pr, stl); check(rpt["ok"], f"{n}.stl: {report_text(rpt)}")
    fl = floating.floating_starts(*floating.stl_triangles(stl), tol=0.01); hang = floating.hanging_edges(pr, 0.0)
    check(not fl and not hang, f"{n}: nothing starts in mid air ({fl}), no hanging edge ({hang[:4]})")
    pr.exportStep(os.path.join(OUT, n + ".step"))
    o = doc.addObject("Part::Feature", "Baked_" + n); o.Shape = b; o.Label = f"Baked_{n} (print chamfers on the history)"
    doc.License, doc.LicenseURL, doc.CreatedBy = LICENSE, LICENSE_URL, "dvystrcil"
    doc.recompute(); doc.saveAs(os.path.join(OUT, n + ".FCStd"))
    DATA[n] = dict(volume_cm3=round(b.Volume / 1000, 2), size=[round(q, 2) for q in (bb.XLength, bb.YLength, bb.ZLength)])
    return b


def reach_and_hold(shape, n, stations, t, tilt, dia):
    """per bore: the shortest and longest run along the axis from the insert's seat to the plate's outer face"""
    th = math.radians(tilt); c = SEAT + t / math.cos(th); half = dia / 2 * math.tan(th)
    lo, hi = c - half, c + half
    check(lo >= INSERT_L, f"{n}: the whole insert ({INSERT_L}) is inside the guide when it rests on the pocket's mouth: {lo:.2f} at the short side")
    check(hi <= TIP_L - TIP_SPARE, f"{n}: the tip ({TIP_L} long) reaches the seat with {TIP_L - hi:.2f} left before its shoulder meets the plate (>= {TIP_SPARE})")
    lean = math.degrees(math.atan2(dia - INSERT_D, INSERT_L - SEAT))
    say(f"     {n}: insert can lean at most {lean:.1f} deg in the bore as drawn (10 deg if pressed square to the face)")
    DATA.setdefault("fit", {})[n] = dict(short=round(lo, 2), long=round(hi, 2), lean_deg=round(lean, 2))


def main():
    os.makedirs(OUT, exist_ok=True)
    if RED == "deep": COMMON["PLATE_T"] = (3.6, "red run")
    vals = {}; vside = None
    if FROM:
        d = FreeCAD.openDocument(FROM); sh = d.getObject("Params"); vside = "left" if d.getObject("Guide_left") else "right"
        vals = {k: float(sh.get(k)) for k in {**COMMON, **GUIDE, **SIDES[vside]}}; FreeCAD.closeDocument(d.Name); say(f"sheet values from {FROM}")
    for side in ([vside] if vside else [x for x in ("left", "right") if PART in ("", x)]):
        n = f"cowl_insert_guide_{side}"; cowl, pk, ir = cowl_local(side)
        doc = FreeCAD.newDocument(n); body, p = guide(doc, side, vals); history_ok(body, n)
        want = sorted((p[k + "_X"], p[k + "_Y"]) for k in ("PKA", "PKB", "PKC"))
        off = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(sorted(pk), want))
        check(off < 0.01 and all(abs(q[2] - p["TILT"]) < 0.01 for q in pk) and abs(ir - p["INTAKE_R"]) < 0.01, f"{n}: the sheet's pockets, tilt and intake are the cowl's ({off:.4f} mm off, {pk[0][2]:.2f} deg, R {ir:.2f})")
        inner = lambda e: (abs(e.BoundBox.XMin - e.BoundBox.XMax) < 1e-6 and min(abs(e.BoundBox.XMin - (p["SIDE_N"] - p["LOC_CLEAR"])), abs(e.BoundBox.XMin - (p["SIDE_P"] + p["LOC_CLEAR"]))) < 1e-3 and e.BoundBox.ZMax > 0.5)
        ro = p["INTAKE_R"] - p["LOC_CLEAR"]
        ring = lambda e: isinstance(e.Curve, Part.Circle) and abs(e.Curve.Radius - ro) < 1e-3 and abs(e.BoundBox.ZMin - p["LOC_H"]) < 1e-3
        b = finish(doc, body, n, V(0, 0, 1), leave=lambda e: inner(e) or ring(e), lead=ring)
        reach_and_hold(b, n, pk, p["PLATE_T"], p["TILT"], p["BORE_D"])
        # on the real cowl: each bore on its pocket (an insert-size pin down each axis touches nothing), sits, lifts off, locates
        for x, y, *_ in pk:
            pin = Part.makeCylinder(INSERT_D / 2, 9.0, V(x, y, 0) + axis(p["TILT"]) * -8.3, axis(p["TILT"]))
            v = pin.common(b).Volume; check(v < 1e-3, f"{n}: an insert slides down the bore at ({x:.1f}, {y:.1f}) onto its pocket, touching nothing ({v:.4f} mm3)")
        # points, not booleans: common() on this imported cowl returns material 8 mm outside both parts (LESSONS)
        gp, cp = cloud(b), cloud(cowl, zmax=p["LOC_H"] + 1.0)
        gt, ct = tris(b), tris(cowl); bx = ct.reshape(-1, 3); vol = abs(np.einsum("ij,ij->i", ct[:, 0], np.cross(ct[:, 1], ct[:, 2])).sum() / 6)
        check(abs(vol - cowl.Volume) < 0.01 * cowl.Volume and abs(bx[:, 2].min()) < 0.05, f"{n}: the cowl's mesh is the cowl ({vol:.0f} / {cowl.Volume:.0f} mm3, lowest point Z {bx[:, 2].min():.2f})")
        touch = lambda **k: bite(gp, gt, cp, ct, **k)
        ctl = touch(z=1.0); check(ctl > 20, f"{n}: control: pushed 1 mm into the cowl, the fit check sees it ({ctl} points inside)")
        lift = [touch(z=-t) for t in (0.01, 0.5, 1, 1.5, 2, 3)]
        check(not any(lift), f"{n}: sits on the cowl and lifts straight off without touching ({lift} of {len(gp)} + {len(cp)} points)")
        sh_ = min(touch(x=x * 0.3, y=y * 0.3, z=-0.01) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        turn = [next((k / 10 for k in range(1, 16) if touch(z=-0.01, a=s_ * k / 10)), 9.9) for s_ in (1, -1)]; lim = max(turn)
        far = max(math.hypot(x, y) for x, y, *_ in pk); slop = p["LOC_CLEAR"] + math.radians(lim) * far
        check(sh_ > 0 and lim < 1.0, f"{n}: the cowl places it: 0.3 any way or {lim:.1f} deg of turn touches; a bore is at most {slop:.2f} mm off its pocket")
        DATA[n]["bore_off_max_mm"] = round(slop, 2); DATA[n]["cowl_pockets"] = [[round(q, 3) for q in k[:2]] for k in pk]
        # the assembly for fc-viewer: how it goes together
        ad = FreeCAD.newDocument(n + "_assembly")
        def add(nm, s, lab, bom, ex):
            o = ad.addObject("Part::Feature", nm); o.Shape = s; o.Label = lab
            o.addProperty("App::PropertyString", "BOM"); o.BOM = bom; o.addProperty("App::PropertyVector", "ExplodeDirection"); o.ExplodeDirection = ex; return o
        c = add("Cowl", cowl, f"A4Tv2 4010 duct {side}, MadMax dock (DW-Tas remix)", f"A4Tv2 4010 duct {side}", V())
        for k, t in (("License", "CC-BY-NC-SA-4.0"), ("LicenseURL", "https://github.com/DW-Tas/A4Tv2")): c.addProperty("App::PropertyString", k); setattr(c, k, t)
        add("Guide", b, f"Insert guide {side} (as printed)", f"Insert guide {side}", V(0, 0, -30))
        a = axis(p["TILT"])
        for i, (x, y, *_) in enumerate(pk):
            s = Part.makeCylinder(INSERT_D / 2, INSERT_L, V(x, y, 0) + a * SEAT, a).cut(Part.makeCylinder(1.25, INSERT_L, V(x, y, 0) + a * SEAT, a))
            add(f"Insert{i + 1}", s, f"M3x3x5 heat-set insert {i + 1}", "M3x3x5 heat-set insert (3 long, OD 5)", a * -15)
        ad.License, ad.LicenseURL, ad.CreatedBy = LICENSE, LICENSE_URL, "dvystrcil"; ad.recompute(); ad.saveAs(os.path.join(OUT, n + "-assembly.FCStd"))
    if not vside and PART in ("", "coupon"):
        d1 = FreeCAD.newDocument("bore_coupon"); cb, p = coupon(d1); history_ok(cb, "bore_coupon"); c = finish(d1, cb, "bore_coupon", V(0, 0, 1))
        d2 = FreeCAD.newDocument("practice_block"); bb, _ = block(d2); history_ok(bb, "practice_block"); k = finish(d2, bb, "practice_block", V(0, 0, -1))
        for i, d in enumerate(SIZES):
            pin = Part.makeCylinder(min(d, INSERT_D) / 2 - 0.02, 6.0, V(12.0 * i, 0, 0) + axis(10) * (SEAT - 6.0), axis(10))
            v = pin.common(c.fuse(k)).Volume; check(v < 1e-3, f"coupon bore {d} ({i + 1} dots) lines up with the block's pocket ({v:.4f} mm3)")
        hit = max(c.translated(V(0, 0, -t)).common(k).Volume for t in (0, 1, 2, 3)); check(hit < 1e-3, f"the coupon sits on the practice block and lifts off ({hit:.4f} mm3)")
        reach_and_hold(c, "bore_coupon", None, p["PLATE_T"], p["TILT"], max(SIZES))
    if RED or os.environ.get("GUIDE_SLICE") == "0": return
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "APPDIR", "APPIMAGE", "LD_", "QT_"))}
    names = [k for k in DATA if k != "fit"]
    pr = {n: subprocess.Popen(["/usr/bin/python3", os.path.join(_REPO, "platform/parts/slice-check.py"), os.path.join(OUT, n + ".stl"), "--out", os.path.join(OUT, "slice-" + n), "--max-bridge", "5"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env) for n in names}
    for n, q in pr.items():
        o = q.communicate(timeout=300)[0]; l = next((x for x in o.splitlines() if "support" in x and "cm3" in x), o[-300:])
        check(q.returncode == 0 and "support no" in l, f"slice: {l.strip()[:230]}")


try: main()
except Exception: say("ERROR", traceback.format_exc()); ERR.append("exception")
if not RED and not FROM: json.dump(DATA, open(os.path.join(OUT, f"numbers{'_' + PART if PART else ''}.json"), "w"), indent=1)
say("cowl insert guide: " + ("OK" if not ERR else f"FAILED: {len(ERR)} problems")); LOG.close(); os._exit(1 if ERR else 0)
