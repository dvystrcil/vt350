# SPDX-License-Identifier: GPL-3.0-or-later
# Cradles that hold an A4Tv2 cowl under a heat-set insert press, left and right, with a practice block and its holder
# (vt350#442; owner 2026-12-31: "build a proper insert press ... then print a jig for the part being worked on so it is
# perpendicular to the iron"). They replace the clip-on guide of PR #443: no hot metal slides through plastic.
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/cowl_insert_cradle_fc.py
#   CRADLE_PART=left|right|practice ...   one of them (all three at once: cowl_insert_cradle_run.sh)
#   CRADLE_FROM=<edited cowl_cradle_left.FCStd> ...   take that file's sheet values for both cradles, rebuild, check, export
#   CRADLE_RED=flat|low|tight|swap   red runs, checks must fail: no tilt / the bar 1 mm low / a plug too big / the other side's cradle
# Out ($CRADLE_OUT, default ~/Documents/VT350/prints/cowl-insert-cradle): per part .FCStd (history + Baked_), .step, .stl and
# .print.json as printed, slice-<part>/; per side an -assembly.FCStd. Log: cad/data/logs/cowl_insert_cradle_<part>.log.
# Reads the two cowls as breps (cad/studies/dock_extract_fc.py takes them out of lite-N); opens and saves no model.
#
# Why: a cowl's three insert pockets all lean the same 10 deg off its flat outer face. The cradle holds the cowl tilted by
# that, so all three point straight up: slide the cradle under the iron, never change an angle.
# How: the cowl lies on a bar under its flat ledge (pockets B and C) and on a pad under the solid wall below pocket A, so
# every push goes straight down into the bench. A plug in the blower's opening and a stop outside the wall place it.
# The cowls are mirror images, SHIFT apart along the lean; check_cowl() measures that on both.
#
# Frames. Cowl (u, v, w): the outer face at w = 0, w up out of it, u along the lean (downhill), the intake's centre at u = v = 0
# (left cowl). Press = print (x, y, z): z up, the bench and the print bed at z = 0, the intake's centre at z = FACE_Z.
import json, math, os, subprocess, sys, traceback
import FreeCAD, Part, numpy as np
_REPO = os.environ.get("VT350_REPO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import preflight  # noqa: F401
import floating, paramdoc as pd, printchamfer, teardrop as td
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = os.environ.get("CRADLE_OUT", os.path.expanduser("~/Documents/VT350/prints/cowl-insert-cradle"))
BREPS = os.path.join(os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review")), "breps")
COWLS = {"left": ("A4Tv014", 1), "right": ("A4Tv073", -1)}      # lite-91's object names; which way v runs
FROM, RED, PART = os.environ.get("CRADLE_FROM"), os.environ.get("CRADLE_RED", ""), os.environ.get("CRADLE_PART", "")
PROF = os.path.join(_REPO, "cad/data/print-profile.json"); CH = printchamfer.profile(PROF); TD = td.profile(PROF)
LICENSE, LICENSE_URL = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html"
INSERT_L, INSERT_D, TIP_L = 3.0, 5.0, 4.6                       # YuGtcen M3x3x5; the owner's iron tip is dia 4.75 x 4.6
SEAT, POCKET_R, POCKET_L, SPOT_R = 0.685, 2.4, 3.4, 2.75        # lite-68: spot-face floor along the axis from the outer face
SHIFT = {"left": 0.0, "right": 8.4}                             # the right cowl's intake sits this much further along u
POCKETS = {"A": (12.233, -23.347), "B": (-6.552, 24.403), "C": (13.756, 24.403)}     # at the outer face, left cowl
SHEET = {
    "TILT": (10.0, "pocket axis off the cowl's outer face, deg"), "FACE_Z": (26.0, "the intake's centre above the bench"),
    "BASE_T": (4.8, "base plate thickness"), "BASE_X0": (-29.0, "base: uphill end"), "BASE_X1": (25.0, "base: downhill end"),
    "BASE_Y": (34.0, "base: half width"), "BASE_R": (4.0, "base: corner round"),
    "LEDGE_W": (-6.0, "the cowl's ledge under pockets B and C, below its face"), "RIM_W": (-15.0, "the cowl's wall under pocket A, below its face"),
    "BAR_U0": (-22.0, "bar: uphill end"), "BAR_U1": (20.5, "bar: downhill end; past the ledge, so the leaning end is still solid under pocket C"), "BAR_V0": (22.0, "bar: clear of the wall at 21.6"), "BAR_V1": (28.4, "bar: outer side"),
    "PAD_U0": (2.0, "pad: uphill end"), "PAD_U1": (16.7, "pad: clear of the cowl's small tab at 17.08"), "PAD_V0": (-26.0, "pad: outer side"), "PAD_V1": (-20.4, "pad: inner side"), "EAR_U1": (20.5, "pad beside the tab: downhill end"), "EAR_V1": (-23.3, "pad beside the tab: clear of it, -22.94"),
    "PLUG_W": (-9.0, "plug: its top, below the blower's screw bosses at -7.2"), "PLUG_U0": (-14.0, "plug: uphill end"),
    "CAV_U": (16.0, "blower opening: its downhill wall"), "CAV_V": (20.0, "blower opening: half width"), "FIT": (0.2, "clearance, each side, plug and stop"),
    "PLUG_R": (2.0, "plug: corner round"),
    "SIDE_U": (18.84, "the downhill wall's outside"), "STOP_T": (4.0, "stop: thickness"), "STOP_W": (-11.4, "stop: its top"), "STOP_V0": (-9.0, "stop: one end"), "STOP_V1": (15.0, "stop: other end"),
}
BLOCK = {   # five of the cowl's own pockets in a bar; the holder tilts it like a cowl. u, v, w as above, the first pocket at u = 0
    "TILT": (10.0, "pocket axis off the block's face, deg"), "PITCH": (12.0, "pocket pitch"), "BLK_U0": (-8.0, "block's uphill end"), "BLK_U1": (56.0, "block's downhill end"),
    "BLK_V": (8.0, "block half width"), "BLK_H": (9.0, "block height"),
    "FACE_Z": (23.2, "the first pocket's mouth above the bench"), "FIT": (0.2, "nest clear of the block, each side"), "LIP_W": (3.0, "nest wall"), "LIP_H": (3.0, "nest wall height"),
}
LEAD = 1.0          # lead-in on the plug's and stop's top edges
LOG = open(os.path.join(_REPO, f"cad/data/logs/cowl_insert_cradle{'_' + PART if PART else ''}{'_red_' + RED if RED else ''}.log"), "w"); ERR = []; DATA = {}
def say(*a): LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()
def check(ok, msg):
    say(("ok   " if ok else "FAIL ") + msg)
    if not ok: ERR.append(msg)


def tilt(p, u=0.0, v=0.0, w=0.0):
    """a point of the cowl's frame, in the press frame"""
    t = math.radians(p["TILT"]); return V(u * math.cos(t) + w * math.sin(t), v, p["FACE_Z"] + w * math.cos(t) - u * math.sin(t))


def plane(sk, P, p, w):
    """put a sketch on the cowl-parallel plane at height w, its height bound to the sheet (the angle is set by the script)"""
    t = math.radians(p["TILT"]); sk.Placement = pd.frame(tilt(p, w=pd._v(w)), V(math.cos(t), 0, -math.sin(t)), V(0, 1, 0))
    if isinstance(w, pd.Ref):
        sk.setExpression("Placement.Base.x", f"({w.expr}) * sin({P.TILT.expr} * 1 deg)"); sk.setExpression("Placement.Base.z", f"{P.FACE_Z.expr} + ({w.expr}) * cos({P.TILT.expr} * 1 deg)")
    return sk


def rect(u0, u1, v0, v1, s=1, r=None):
    if s < 0: v0, v1 = -v1, -v0
    return [((u0, v0), r), ((u1, v0), r), ((u1, v1), r), ((u0, v1), r)]


def trim(b, name="Cut_Below"):
    """nothing under the bench: the leaning posts run through the base"""
    pd.pocket(b, pd.outline(b, "Below", pd.frame(V(), V(1, 0, 0), V(0, 1, 0)), rect(-200, 200, -200, 200)), depth=60.0, name=name)


def cradle(doc, side, p):
    s = COWLS[side][1]; P = pd.params(doc, {k: (p[k], SHEET[k][1]) for k in SHEET}); b = doc.addObject("PartDesign::Body", f"Cradle_{side}")
    flat = lambda z=0.0: pd.frame(V(0, 0, z), V(1, 0, 0), V(0, 1, 0))
    pd.pad(b, pd.outline(b, "Base", flat(), rect(P.BASE_X0, P.BASE_X1, -P.BASE_Y, P.BASE_Y, r=P.BASE_R)), P.BASE_T, name="Pad_Base")
    def post(n, w, *r, **k): pd.pad(b, plane(pd.outline(b, n, flat(), rect(*r, s, **k)), P, p, w), 40.0, reversed=True, name="Pad_" + n)
    post("Bar", P.LEDGE_W - (1.0 if RED == "low" else 0.0), P.BAR_U0, P.BAR_U1, P.BAR_V0, P.BAR_V1)
    post("PadA", P.RIM_W, P.PAD_U0, P.PAD_U1, P.PAD_V0, P.PAD_V1)
    post("PadA_ear", P.RIM_W, P.PAD_U0 + 5.0, P.EAR_U1, P.PAD_V0, P.EAR_V1)
    post("Plug", P.PLUG_W, P.PLUG_U0, P.CAV_U - P.FIT, P.FIT - P.CAV_V, P.CAV_V - P.FIT, r=P.PLUG_R)
    post("Stop", P.STOP_W, P.SIDE_U + P.FIT, P.SIDE_U + P.FIT + P.STOP_T, P.STOP_V0, P.STOP_V1)
    # which one is it: one hole in the base for the left, two for the right
    pd.pocket(b, pd.circles(b, "Mark", flat(p["BASE_T"]), [(-20.0 + 5.0 * k, -29.0 * s) for k in range(1 if s > 0 else 2)], 1.5), depth=1.0, name="Cut_Mark")
    trim(b); doc.recompute(); return b


def practice(doc):
    p = {k: t[0] for k, t in BLOCK.items()}; P = pd.params(doc, BLOCK); b = doc.addObject("PartDesign::Body", "PracticeBlock"); f0 = pd.frame(V(), V(1, 0, 0), V(0, 1, 0))
    pd.pad(b, pd.outline(b, "Block", f0, rect(P.BLK_U0, P.BLK_U1, -P.BLK_V, P.BLK_V)), P.BLK_H, reversed=True, name="Pad_Block")
    t = math.radians(p["TILT"]); d = V(math.sin(t), 0, -math.cos(t))             # into the block
    for i in range(5):
        for n, r, depth in (("Spot", SPOT_R, SEAT), ("Pocket", POCKET_R, SEAT + POCKET_L)):
            pd.pocket(b, pd.circles(b, f"{n}_{i + 1}", pd.frame(V(12.0 * i, 0, 0) - d * 2, V(math.cos(t), 0, math.sin(t)), V(0, 1, 0)), [(0, 0)], r), depth=depth + 2.0, name=f"Cut_{n}_{i + 1}")
    doc.recompute(); return b


def holder(doc):
    p = {k: t[0] for k, t in BLOCK.items()}; P = pd.params(doc, BLOCK); b = doc.addObject("PartDesign::Body", "PracticeHolder"); f0 = pd.frame(V(), V(1, 0, 0), V(0, 1, 0))
    v = P.BLK_V + P.FIT; u1 = P.BLK_U1 + P.FIT
    pd.pad(b, plane(pd.outline(b, "Wedge", f0, rect(P.BLK_U0, u1 + P.LIP_W, -v - P.LIP_W, v + P.LIP_W)), P, p, P.LIP_H - P.BLK_H), 40.0, reversed=True, name="Pad_Wedge")
    pd.pocket(b, plane(pd.outline(b, "Nest", f0, rect(P.BLK_U0 - 5.0, u1, -v, v)), P, p, P.LIP_H - P.BLK_H), depth=P.LIP_H, name="Cut_Nest")
    trim(b); doc.recompute(); return b, p


def cowl_press(side, p):
    """the cowl in the press frame as the cradle holds it, and what check_cowl() needs: measured on the solid"""
    s = Part.Shape(); s.importBrep(os.path.join(BREPS, COWLS[side][0] + ".brep"))
    F = max((f for f in s.Faces if isinstance(f.Surface, Part.Plane)), key=lambda f: f.Area); Z = F.normalAt(0, 0)
    pk = [f for f in s.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - POCKET_R) < 0.02]
    ic = min((e.Curve for w in F.Wires for e in w.Edges if isinstance(e.Curve, Part.Circle) and e.Curve.Radius > 10), key=lambda c: abs(c.Radius - 15.1))
    ax = [(f.Surface.Axis * (-1 if f.Surface.Axis.dot(Z) > 0 else 1)).normalize() for f in pk]          # into the cowl
    X = (ax[0] - Z * ax[0].dot(Z)).normalize(); M = FreeCAD.Placement(ic.Center, FreeCAD.Rotation(X, Z.cross(X), Z, "ZXY")).inverse()
    pts = []
    for f, a in zip(pk, ax):
        c, d = M.multVec(f.Surface.Center), M.Rotation.multVec(a); q = c - d * (c.z / d.z); pts.append((q.x - SHIFT[side], q.y * COWLS[side][1]))
    T = FreeCAD.Placement(V(0, 0, p["FACE_Z"]), FreeCAD.Rotation(V(0, 1, 0), p["TILT"])).multiply(FreeCAD.Placement(V(-SHIFT[side], 0, 0), FreeCAD.Rotation())).multiply(M)
    L = s.copy(); L.Placement = T.multiply(L.Placement)              # not transformShape: it broke this imported shape (LESSONS)
    return L, pts, [T.Rotation.multVec(a) for a in ax]


def cloud(shape, step=0.8):
    """points all over a shape's surface: the corners of its triangles and points inside the large ones"""
    P, T = shape.tessellate(0.03); out = {(round(q.x, 3), round(q.y, 3), round(q.z, 3)) for q in P}
    for t in T:
        a, b, c = (P[k] for k in t); m = max(1, int(max((a - b).Length, (b - c).Length, (c - a).Length) / step))
        for i in range(m + 1):
            for j in range(m + 1 - i):
                q = a + (b - a) * (i / m) + (c - a) * (j / m); out.add((round(q.x, 3), round(q.y, 3), round(q.z, 3)))
    return np.array(list(out))


def tris(shape):
    P, T = shape.tessellate(0.03); return np.array([[tuple(P[k]) for k in t] for t in T])


CELL = 2.0
def cross(Q, T, how):
    """for each point, over the mesh T's crossings z on the vertical line through it: how(z above?, z) reduced"""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    k = np.abs(d) > 1e-12; a, b, c, d = a[k], b[k], c[k], d[k]; lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    out = [None] * len(Q); cell = np.floor(Q[:, :2] / CELL).astype(int); order = np.lexsort(cell.T); cuts = np.flatnonzero(np.diff(cell[order], axis=0).any(1)) + 1
    for g in np.split(order, cuts) if len(Q) else []:                # one CELL x CELL column at a time: only the triangles over it
        x0, y0 = cell[g[0]] * CELL; n = (lo[:, 0] <= x0 + CELL + 1e-3) & (hi[:, 0] >= x0) & (lo[:, 1] <= y0 + CELL + 1e-3) & (hi[:, 1] >= y0)
        A, B, C, D = a[n], b[n], c[n], d[n]; x, y = (Q[g, j][:, None] + (1.3e-5, 0.7e-5)[j] for j in range(2))        # off the mesh's own edges
        u = ((x - A[:, 0]) * (C[:, 1] - A[:, 1]) - (y - A[:, 1]) * (C[:, 0] - A[:, 0])) / D; v = ((B[:, 0] - A[:, 0]) * (y - A[:, 1]) - (B[:, 1] - A[:, 1]) * (x - A[:, 0])) / D
        h = (u >= 0) & (v >= 0) & (u + v <= 1); z = A[:, 2] + u * (B[:, 2] - A[:, 2]) + v * (C[:, 2] - A[:, 2])
        for i, gi in enumerate(g): out[gi] = how(z[i][h[i]], Q[gi, 2])
    return out


STRAY = []
def inside(Q, T):
    """how many points are inside the closed mesh T. A ray that grazes an edge can miscount, so a point counts only when a
    vertical ray and a level one agree; the ones they disagree on are kept in STRAY, for the log"""
    odd = lambda z, q: bool((z > q).sum() % 2)
    hit = Q[np.array(cross(Q, T, odd), bool)] if len(Q) else Q
    if not len(hit): return 0
    turn = [1, 2, 0]; both = np.array(cross(hit[:, turn], T[:, :, turn], odd), bool); STRAY.extend(np.round(hit[~both], 3).tolist()); return int(both.sum())


def bite(jig, cowl, move=V(), turn=0.0):
    """how many surface points of either part (points, mesh) are inside the other, the cowl moved and turned about z"""
    r = math.radians(turn); R = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]); m = np.array(tuple(move))
    (jp, jt), (cp, ct) = jig, cowl; q = cp @ R.T + m; w = (jp - m) @ R; lo, hi = jt.min((0, 1)), jt.max((0, 1)); l2, h2 = ct.min((0, 1)), ct.max((0, 1))
    return inside(q[((q > lo) & (q < hi)).all(1)], jt) + inside(w[((w > l2) & (w < h2)).all(1)], ct)


def history_ok(body, n):
    sk = [o for o in body.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
    bad += [o.Label for o in body.Group if "Invalid" in o.State or "Error" in o.State]
    check(not bad and body.Shape.isValid() and len(body.Shape.Solids) == 1, f"{n}: history: {len(sk)} sketches fully constrained, every feature recomputes, one valid solid ({bad})")


def finish(doc, body, n, note, lead=None, turn=None):
    """lead-ins, print chamfers, print checks, files; returns the baked shape in the part's own frame"""
    b = body.Shape.copy()
    if lead:
        es = [e for e in b.Edges if lead(e)]; b = b.makeChamfer(LEAD, es); check(b.isValid() and len(es) == lead.want, f"{n}: lead-ins on {len(es)} edges (want {lead.want})")
    b, info = printchamfer.chamfer(b, V(0, 0, 1), **{**CH, "top": 0})
    check(b.isValid() and len(b.Solids) == 1 and not info.get("failed") and not info.get("skipped"), f"{n}: baked: one valid solid {b.Volume / 1000:.2f} cm3; {info['bottom']} bed chamfers, failed {info.get('failed')}, skipped {info.get('skipped')}")
    left = td.missing(b, V(0, 0, 1), **TD); check(not left, f"{n}: no bore needs a point ({left})")
    pr = b.copy(); bb = pr.optimalBoundingBox(False, False); pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    stl = os.path.join(OUT, n + ".stl"); _, _, rpt, _ = clean_mesh(pr, stl); check(rpt["ok"], f"{n}.stl: {report_text(rpt)}")
    fl = floating.floating_starts(*floating.stl_triangles(stl), tol=0.01); hang = floating.hanging_edges(pr, 0.0)
    check(not fl and not hang, f"{n}: nothing starts in mid air ({fl}), no hanging edge ({hang[:4]})")
    pr.exportStep(os.path.join(OUT, n + ".step")); json.dump(note, open(os.path.join(OUT, n + ".print.json"), "w"), indent=1)
    o = doc.addObject("Part::Feature", "Baked_" + n); o.Shape = b; o.Label = f"Baked_{n} (lead-ins and print chamfers on the history)"
    doc.License, doc.LicenseURL, doc.CreatedBy = LICENSE, LICENSE_URL, "dvystrcil"; doc.recompute(); doc.saveAs(os.path.join(OUT, n + ".FCStd"))
    DATA[n] = dict(volume_cm3=round(b.Volume / 1000, 2), size=[round(q, 1) for q in (bb.XLength, bb.YLength, bb.ZLength)]); return b


def held(jig_t, part_t, x, y, z, what):
    """straight under a pocket: the part's underside lies on the jig, and the jig is solid down to the bench"""
    pts = np.array([(x + r * math.cos(a), y + r * math.sin(a), z) for r in (0.0, 1.2, 2.3) for a in np.arange(0, 2 * math.pi, math.pi / 6)])
    under = cross(pts, part_t, lambda c, q: min(c[c < q], default=np.nan)); top = cross(pts, jig_t, lambda c, q: (max(c, default=np.nan), len(c)))
    gap = [u - t[0] for u, t in zip(under, top)]; ok = [abs(g) < 0.1 and t[1] == 2 for g, t in zip(gap, top)]
    check(sum(ok) >= 0.8 * len(ok), f"{what}: a push goes straight down: {sum(ok)} of {len(ok)} points under it rest on the jig (gap {np.nanmin(gap):.2f} to {np.nanmax(gap):.2f}), solid to the bench")


COMPRESS = [{"what": "the iron pushes an insert down: the jig is squeezed between the part and the bench", "stretch": [1, 0, 0]}]


def cradles():
    p = {k: t[0] for k, t in SHEET.items()}
    if FROM:
        d = FreeCAD.openDocument(FROM); sh = d.getObject("Params"); p = {k: float(sh.get(k)) for k in SHEET}; FreeCAD.closeDocument(d.Name); say(f"sheet values from {FROM}")
    true = dict(p)
    if RED == "flat": p["TILT"] = 0.0
    if RED == "tight": p["FIT"] = -0.3
    for side in [k for k in COWLS if PART in ("", k)]:
        n = f"cowl_cradle_{side}"; s = COWLS[side][1]; cowl, pk, down = cowl_press(side, p)
        off = max(min(math.hypot(a[0] - b[0], a[1] - b[1]) for b in pk) for a in POCKETS.values())
        check(len(pk) == 3 and off < 0.01, f"{n}: the cowl's three pockets are where the sheet has them, mirrored and {SHIFT[side]} along ({off:.4f} mm off)")
        doc = FreeCAD.newDocument(n); body = cradle(doc, {"left": "right", "right": "left"}[side] if RED == "swap" else side, p); history_ok(body, n)
        lean = max(math.degrees(a.getAngle(V(0, 0, -1))) for a in down); check(lean < 0.01, f"{n}: all three pockets point straight up at the iron ({lean:.3f} deg off)")
        t = math.radians(p["TILT"]); nrm = V(math.sin(t), 0, math.cos(t))
        def lead(e):    # the top edges of the plug (4 straight, 4 round), and the stop's edge toward the cowl
            if e.Length < 1.0: return False
            c = [((q.Point - tilt(p)).dot(V(math.cos(t), 0, -math.sin(t))), q.Point.y, (q.Point - tilt(p)).dot(nrm)) for q in e.Vertexes]
            plug = all(abs(q[2] - p["PLUG_W"]) < 1e-3 and p["PLUG_U0"] - 0.01 < q[0] < p["CAV_U"] - p["FIT"] + 0.01 and abs(q[1]) < p["CAV_V"] - p["FIT"] + 0.01 for q in c)
            return plug or all(abs(q[2] - p["STOP_W"]) < 1e-3 and abs(q[0] - p["SIDE_U"] - p["FIT"]) < 1e-3 for q in c)
        lead.want = 9
        note = {"up": [0, 0, 1], "why_up": "flat on its base: no overhang, and the base that slides on the press is the bed side", "loads": COMPRESS, "top_chamfer": "none", "fits": [
            {"what": "plug in the cowl's blower opening, and the stop outside its wall", "clearance": p["FIT"], "why": "drops on and lifts off by hand; the insert finds its own pocket, so it needs no closer fit"}]}
        b = finish(doc, body, n, note, lead); jig, cw = (cloud(b), tris(b)), (cloud(cowl), tris(cowl))
        vol = abs(np.einsum("ij,ij->i", cw[1][:, 0], np.cross(cw[1][:, 1], cw[1][:, 2])).sum() / 6); check(abs(vol - cowl.Volume) < 0.01 * cowl.Volume, f"{n}: the cowl's mesh is the cowl ({vol:.0f} / {cowl.Volume:.0f} mm3)")
        ctl = bite(jig, cw, nrm * -1.0); check(ctl > 20, f"{n}: control: pushed 1 mm into the cradle, the fit check sees it ({ctl} points inside)")
        STRAY.clear()
        lift = [bite(jig, cw, nrm * k) for k in (0.02, 0.5, 1, 2, 4, 6, 9)]; check(not any(lift), f"{n}: the cowl sits on it and lifts straight off its face without touching ({lift})")
        say(f"     {n}: points the two rays disagree on while lifting: {STRAY[-5:]}")
        free = {}
        for k, m in (("uphill", V(-math.cos(t), 0, math.sin(t))), ("downhill", V(math.cos(t), 0, -math.sin(t))), ("+y", V(0, 1, 0)), ("-y", V(0, -1, 0))):
            free[k] = next((q / 10 for q in range(1, 16) if bite(jig, cw, nrm * 0.02 + m * (q / 10))), 9.9)
        check(max(free.values()) <= 0.4, f"{n}: the cowl can't wander: it touches after {free} mm")
        spin = [next((q / 10 for q in range(1, 41) if bite(jig, cw, nrm * 0.3, a * q / 10)), 9.9) for a in (1, -1)]; check(max(spin) <= 1.5, f"{n}: it can't turn more than {max(spin)} deg")
        for k, (u, v) in POCKETS.items():
            q = tilt(true if RED == "flat" else p, u, v * s); mouth = q.z - SEAT; held(jig[1], cw[1], q.x, q.y, mouth - POCKET_L - 0.05, f"{n}: pocket {k}")
            edge = min(q.x - p["BASE_X0"], p["BASE_X1"] - q.x, p["BASE_Y"] - abs(q.y)); check(edge >= 8, f"{n}: pocket {k} is {edge:.1f} inside the base's edge (>= 8): pushing there can't tip it")
            iron = Part.makeCylinder(8.0, 60, V(q.x, q.y, mouth + TIP_L)); v_ = iron.common(b).Volume; high = inside(np.array([(q.x + 8 * math.cos(a), q.y + 8 * math.sin(a), mouth + TIP_L) for a in np.arange(0, 6.28, 0.2)]), cw[1])
            check(v_ < 1e-3 and not high, f"{n}: pocket {k}: with the insert home, an iron 16 wide above the {TIP_L} tip touches neither cowl nor cradle")
        DATA[n]["reach_mm"] = round(max(min(tilt(p, *q).x - p["BASE_X0"], p["BASE_X1"] - tilt(p, *q).x, p["BASE_Y"] - abs(q[1])) for q in POCKETS.values()), 1)
        ad = FreeCAD.newDocument(n + "_assembly")
        def add(nm, sh, lab, bom, ex):
            o = ad.addObject("Part::Feature", nm); o.Shape = sh; o.Label = lab; o.addProperty("App::PropertyString", "BOM"); o.BOM = bom; o.addProperty("App::PropertyVector", "ExplodeDirection"); o.ExplodeDirection = ex; return o
        add("Cradle", b, f"Cradle {side} (as printed)", f"Cowl cradle {side}", V())
        c = add("Cowl", cowl, f"A4Tv2 4010 duct {side}, MadMax dock (DW-Tas remix)", f"A4Tv2 4010 duct {side}", nrm * 30)
        for k, x in (("License", "CC-BY-NC-SA-4.0"), ("LicenseURL", "https://github.com/DW-Tas/A4Tv2")): c.addProperty("App::PropertyString", k); setattr(c, k, x)
        for k, (u, v) in POCKETS.items():
            q = tilt(p, u, v * s) - V(0, 0, SEAT); i = Part.makeCylinder(INSERT_D / 2, INSERT_L, q - V(0, 0, INSERT_L)).cut(Part.makeCylinder(1.25, INSERT_L, q - V(0, 0, INSERT_L)))
            add(f"Insert{k}", i, f"M3x3x5 heat-set insert, pocket {k}", "M3x3x5 heat-set insert (3 long, OD 5)", nrm * 30 + V(0, 0, 25))
        ad.License, ad.LicenseURL, ad.CreatedBy = LICENSE, LICENSE_URL, "dvystrcil"; ad.recompute(); ad.saveAs(os.path.join(OUT, n + "-assembly.FCStd"))


def practise():
    d1 = FreeCAD.newDocument("practice_block"); bb = practice(d1); history_ok(bb, "practice_block")
    k = finish(d1, bb, "practice_block", {"up": [0, 0, 1], "why_up": "pocket side up, on its flat back", "loads": COMPRESS, "top_chamfer": "none", "fits": [{"what": "M3 insert in its pocket", "clearance": -0.2, "why": "4.8 for a 5.0 insert, the cowl's own pocket: it melts in"}]})
    d2 = FreeCAD.newDocument("practice_holder"); hb, p = holder(d2); history_ok(hb, "practice_holder")
    h = finish(d2, hb, "practice_holder", {"up": [0, 0, 1], "why_up": "flat on its base", "loads": COMPRESS, "top_chamfer": "none", "fits": [{"what": "practice block in its nest", "clearance": p["FIT"], "why": "drops in by hand"}]})
    k.Placement = FreeCAD.Placement(V(0, 0, p["FACE_Z"]), FreeCAD.Rotation(V(0, 1, 0), p["TILT"])); kt, ht = (cloud(k), tris(k)), (cloud(h), tris(h))
    t = math.radians(p["TILT"]); nrm = V(math.sin(t), 0, math.cos(t))
    ax = [f.Surface.Axis for f in k.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - POCKET_R) < 1e-3]
    check(len(ax) == 5 and all(min(math.degrees(a.getAngle(V(0, 0, 1))), math.degrees(a.getAngle(V(0, 0, -1)))) < 0.01 for a in ax), f"practice: its {len(ax)} pockets point straight up in the holder")
    lift = [bite(ht, kt, nrm * q) for q in (0.02, 0.5, 1, 2, 4)]; check(not any(lift) and bite(ht, kt, nrm * -1.0) > 20, f"practice: the block sits in the holder and lifts off ({lift}); control pushed in 1 mm touches")
    for i in range(5):
        q = tilt(p, 12.0 * i); held(ht[1], kt[1], q.x, q.y, q.z - SEAT - POCKET_L - 0.05, f"practice: pocket {i + 1}")


def slices():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "APPDIR", "APPIMAGE", "LD_", "QT_"))}
    pr = {n: subprocess.Popen(["/usr/bin/python3", os.path.join(_REPO, "platform/parts/slice-check.py"), os.path.join(OUT, n + ".stl"), "--out", os.path.join(OUT, "slice-" + n), "--max-bridge", "5"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env) for n in list(DATA)}
    for n, q in pr.items():
        o = q.communicate(timeout=300)[0]; l = next((x for x in o.splitlines() if "support" in x and "cm3" in x), o[-300:]); check(q.returncode == 0 and "support no" in l, f"slice: {l.strip()[:230]}")


try:
    os.makedirs(OUT, exist_ok=True); cradles()
    if not RED and PART in ("", "practice"): practise()
    if not RED and os.environ.get("CRADLE_SLICE") != "0": slices()
except Exception: say("ERROR", traceback.format_exc()); ERR.append("exception")
if not RED and not FROM: json.dump(DATA, open(os.path.join(OUT, f"numbers{'_' + PART if PART else ''}.json"), "w"), indent=1)
say("cowl insert cradle: " + ("OK" if not ERR else f"FAILED: {len(ERR)} problems")); LOG.close(); os._exit(1 if ERR else 0)
