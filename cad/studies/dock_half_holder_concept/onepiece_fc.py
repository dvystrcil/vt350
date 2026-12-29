# vt350#330, owner 2026-12-01, on the half holder's isometric assembly: "we can print the hanger and the dock as one
# piece ... the green can be removed [the plate's lower M3 holes]. if we make it one piece then we no longer need the
# screws in blue [the tongue's M3s]. and the parts in red are practicly touching, just join them [keel and the plate's
# pad lobes]. More importantly, we can now optimize this part." Decided the same day: print on the PLATE'S OUTER FACE
# (as upstream prints the keyslot plate: outer face down, pads up, no supports), optimise for least plastic at the same
# stiffness, and leave the slots 3+4 pair as lite-87 has it.
# The single dock in one piece (concept rev B), for slot 1 (slot 2 the same, slot 5 the mirror):
#  - the keyslot plate as upstream, its 8 M3 heat-set holes filled (no screws left);
#  - no tongue: nothing passes the plate's outer face, which is the print bed;
#  - a front plate on the bar's front face and a cap on its top, both from the outer face inward, one M5 each into a
#    drop-in T-nut, counterbored flush; the bores lie flat in print, so they are teardrops pointing up (away from the bed);
#  - the keel in front of the plate, from the front plate down to the foot, reaching back into the plate's two pad lobes
#    (it stops 0.65 mm short of their magnet holes);
#  - rev F: a leg behind the bar, from the plate's top into the cap, so the part rings the bar (FEM study, PR #365).
# Writes <out>/onepiece.json: four views and an isometric assembly (as views_fc.py), the clearances and the volumes.
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/onepiece_fc.py
import FreeCAD, Part, os, sys, json, math
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "cad/studies/dock_half_holder_concept")
sys.path.insert(0, _HERE)
os.environ["HALF_HOLDER_AS_LIB"] = "1"
import sections_fc as hh
import TechDraw
V = FreeCAD.Vector
SLOT = int(os.environ.get("ONEPIECE_SLOT", "1"))
W = 20.5                     # front plate and cap width from the outer face (rev D, owner: more plastic past the top
                             # teardrop's point, where the seam goes: 5 mm past the c'bore's tip, was 2)
M5_U = 8.75                  # the M5s' distance from the outer face (rev B's, kept when the edge moved out)
FRONT_Z0 = 461.0             # the front plate's foot (the keel runs on below it)
KEEL_BACK = -92.6            # the keel's back face: 0.25-0.76 into the lobes, 0.65 clear of the upper lobe's magnet hole
B, YF = hh.B, hh.YF
box, cyl = hh.box, hh.cyl
plate = hh.gshape(hh.leaf(hh.SLOTS[SLOT][0])); pb = plate.BoundBox; s = hh.SLOTS[SLOT][2]
xo = pb.XMin if s > 0 else pb.XMax; win = pb.XLength
X = lambda u: xo + s * u
up = V(s, 0, 0)              # away from the bed, in print


sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "platform/freecad"))
import preflight
import teardrop as td
TD = td.profile(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "cad/data/print-profile.json"))


def teardrop(c, axis, r, length):
    """a cylinder along axis from c with #364's slight point toward `up` (print-profile.json: flanks 50 deg from
    horizontal, a 0.2 flat cap), so its apex prints round; rev F and before had a full 45 deg point (owner 2026-12-01)"""
    a = V(axis); a.normalize()
    return td.point(c, a, up, r, length, TD["apex"]).fuse(Part.makeCylinder(r, length, c, a)).removeSplitter()


holes8 = [(y, z) for y in (-74.26, -65.26) for z in (385.3, 391.3, 469.3, 475.3)]
# fill the 8 M3 heat-set holes with a block per row over the plate body's own thickness (the holes' X span), so the
# block's faces lie in the plate's and merge with them (an oversize cylinder leaves seam circles)
hx = [f.BoundBox for f in plate.Faces if (isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.35) < 0.01)
      or (isinstance(f.Surface, Part.Cone) and abs(f.BoundBox.Center.y + 74.26) < 3.5 or isinstance(f.Surface, Part.Cone) and abs(f.BoundBox.Center.y + 65.26) < 3.5)]   # the holes and their 0.2 inner chamfers
hx0, hx1 = min(b.XMin for b in hx), max(b.XMax for b in hx)
plate_f = plate
for z0 in (385.3, 469.3):
    plate_f = plate_f.fuse(box(hx0, hx1, -74.26 - 3.0, -65.26 + 3.0, z0 - 3.0, z0 + 6.0 + 3.0))
plate_f = plate_f.removeSplitter()
plate_k = plate_f            # what a cast keeps as upstream drew it (lite-88's keep): without the edge fill below
# the upper magnet hex's back wall (owner 2026-12-02: "too thin it will break as soon as the magnet is placed"):
# upstream's plate has a 45 deg ~2.4 mm chamfer round its outer face, and on the back edge it runs into that hex's
# mouth, leaving 0.31 mm at the face (0.62 one layer in). Squared locally (owner's choice: the back edge from the
# notch's top to the plate's top, not the whole rim): the plate's own outline at EDGE_U, past the chamfer, carried
# out to the outer face, so the hex and the outline stay as upstream draws them. A cast then gives it its 0.5 first
# layer chamfer (the fill is not in plate_k), which leaves ~2.5 mm.
EDGE_U, EDGE_Y0, EDGE_Z = 2.7, -65.5, (442.3, 462.3)
# EDGE_C (default 0, square): a residual 45 deg chamfer left at the face, for trials only. Square, slot 1's carried
# head (its right duct, detach pose x+5 y-6) passes 1.55 mm from this corner beside slot 2, under the sweep's 2.0;
# no chamfer gets both >= 2.0 (2026-12-03: 1.0 gives the duct 1.86 and the wall 0.85 at the bed, 1.2 gives 1.81 and
# 1.86 one layer up): the duct and the hex wall want the same material. The owner decides (PR #367).
EDGE_CH, EDGE_C = 2.4, float(os.environ.get("ONEPIECE_EDGE_C", "0"))
_sec = plate.slice(V(1, 0, 0), X(EDGE_U))
edge_sq = Part.makeFace(_sec, "Part::FaceMakerBullseye").extrude(V(-s * EDGE_U, 0, 0)).common(
    box(X(0), X(EDGE_U), EDGE_Y0, pb.YMax + 1.0, *EDGE_Z))       # square: the outline at EDGE_U carried to the face
edge_fill = edge_sq.common(plate.translated(V(-s * (EDGE_CH - EDGE_C), 0, 0))) if EDGE_C > 0 else edge_sq
plate_f = plate_f.fuse(edge_fill).removeSplitter()
# ---- rev C (owner markup 2026-12-01 on rev B's front and side views; green = add, red = trim): the part is built
# from blocks, then trimmed to two outlines, the front view's (u, z') and the side view's (y', z'), each extruded
# through the part. u from the outer face inward, y' back from the front face, z' up from the plate's foot.
Z0 = pb.ZMin
FOOT, WEB_TOP = 5.0, 81.0         # red: 5 mm off the foot; red: the plate trimmed down to the old front plate's line
WEB_T = 6.0                        # green hatch: the keel-to-plate gap filled at the plate body's thickness, on the bed
R_CAP, R_FOOT, R_STEP = 8.0, 7.0, 12.0      # front view: the cap's outer corner, the foot's pad-side corner, the
STEP_ZC = 75.0                               # concave sweep from the front plate down into the keel (centre z')
R_BLEND, R_BACK_TOP, R_BACK_FOOT = 8.0, 10.0, 10.0   # rev D: the back corners run into the plate's back-edge contour
# rev F (FEM study #365, owner approved 2026-12-01 22:00 PST): a leg behind the bar closes a ring round it (the part
# slides on from the bar's end), 6.5x / 5.6x / 3.6x the screwed dock's stiffness (Z/X/Y) at 46.0 cm3. On the bed side
# (u), behind the bar (y'), from just under the bar's foot up into the cap (z'); its top-back edge rounds R_LEG_TOP into
# the cap's top, and a concave R_LEG_FOOT runs its front face into the plate's top (WEB_TOP). Owner: keep the keel (looks).
# The head only reaches z' 70-86 behind the bar: 4.2 mm to the Crossbow lever at slots 1/2, 3.8 to the knurled nut at 5.
LEG_U, LEG_Y, LEG_Z = (0.0, 6.0), (30.0, 40.0), (79.0, 128.0)
R_LEG_TOP, R_LEG_FOOT = 9.0, 8.0
R_LOBE = 5.0                       # rev D: concave blends where the keel meets the pad lobes (pad-side layer)   # side view: front plate into the new top edge; the plate's back corners
# a study can try other values without editing this file: ONEPIECE_PARAMS='{"WEB_TOP": 90}' (onepiece_fem_fc.py)
_over = json.loads(os.environ.get("ONEPIECE_PARAMS", "{}"))
for _k, _v in _over.items():
    if _k not in globals(): raise KeyError(f"ONEPIECE_PARAMS: no constant {_k}")
    globals()[_k] = _v
YBACK = pb.YMax - YF
yk = KEEL_BACK - YF
def P3f(u, z): return V(X(u), YF - 5.0, Z0 + z)
def P3s(y, z): return V(xo - s * 5.0, YF + y, Z0 + z)
def outline(segs, P3):
    es = []
    for g in segs:
        es.append(Part.LineSegment(P3(*g[0]), P3(*g[1])).toShape() if len(g) == 2 else Part.Arc(P3(*g[0]), P3(*g[1]), P3(*g[2])).toShape())
    return Part.Face(Part.Wire(es))
def arcmid(c, r, a0, a1):
    a = math.radians((a0 + a1) / 2); return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
zt_ = B.ZMax + hh.CAP_T - Z0
cs = (win + R_STEP, STEP_ZC); aE = math.degrees(math.acos((W - cs[0]) / R_STEP)); zE = cs[1] + R_STEP * math.sin(math.radians(aE))
fr = [((0, FOOT), (0, zt_)), ((0, zt_), (W - R_CAP, zt_)),
      ((W - R_CAP, zt_), arcmid((W - R_CAP, zt_ - R_CAP), R_CAP, 90, 0), (W, zt_ - R_CAP)),
      ((W, zt_ - R_CAP), (W, zE)),
      ((W, zE), arcmid(cs, R_STEP, aE, 180), (win, STEP_ZC)),
      ((win, STEP_ZC), (win, FOOT + R_FOOT)),
      ((win, FOOT + R_FOOT), arcmid((win - R_FOOT, FOOT + R_FOOT), R_FOOT, 0, -90), (win - R_FOOT, FOOT)),
      ((win - R_FOOT, FOOT), (0, FOOT))]
cap_y = B.YMax - YF; bar_y0 = B.YMin - YF; bar_z1 = B.ZMax - Z0
cb = (bar_y0 + R_BLEND, WEB_TOP + R_BLEND)
sd = [((0, FOOT), (0, zt_)), ((0, zt_), (cap_y, zt_)), ((cap_y, zt_), (cap_y, bar_z1)), ((cap_y, bar_z1), (bar_y0, bar_z1)),
      ((bar_y0, bar_z1), (bar_y0, cb[1])),
      ((bar_y0, cb[1]), arcmid(cb, R_BLEND, 180, 270), (cb[0], WEB_TOP)),
      ((cb[0], WEB_TOP), (YBACK - R_BACK_TOP, WEB_TOP)),
      ((YBACK - R_BACK_TOP, WEB_TOP), arcmid((YBACK - R_BACK_TOP, WEB_TOP - R_BACK_TOP), R_BACK_TOP, 90, 0), (YBACK, WEB_TOP - R_BACK_TOP)),
      ((YBACK, WEB_TOP - R_BACK_TOP), (YBACK, FOOT + R_BACK_FOOT)),
      ((YBACK, FOOT + R_BACK_FOOT), arcmid((YBACK - R_BACK_FOOT, FOOT + R_BACK_FOOT), R_BACK_FOOT, 0, -90), (YBACK - R_BACK_FOOT, FOOT)),
      ((YBACK - R_BACK_FOOT, FOOT), (0, FOOT))]
PF = outline(fr, P3f).extrude(V(0, YBACK + 15.0, 0))
PS = outline(sd, P3s).extrude(V(s * (W + 15.0), 0, 0))
# the keyslots through the lobe roots (the plate's through holes, X' 0.3-12): their outlines from a slice, as prisms
ws = plate.slice(V(1, 0, 0), X(3.0)); outer = max(ws, key=lambda w: w.BoundBox.DiagonalLength)
slots = []
for w_ in ws:
    if w_ is outer or w_.BoundBox.YMin >= -79.0: continue     # the keyslots (to Y -82.7, -84.2), not the heat-set holes
    f_ = Part.Face(w_); f_.translate(V(X(-1.0) - X(3.0), 0, 0)); slots.append(f_.extrude(V(s * (WEB_T + 2.0), 0, 0)))
PLATE_FRONT = -78.26                         # the plate's straight front edge between the lobes
front = box(X(0), X(W), YF, B.YMin, FRONT_Z0 - 10.0, B.ZMax)
cap = box(X(0), X(W), YF, B.YMax, B.ZMax, B.ZMax + hh.CAP_T)
keel = box(X(0), X(win), YF, KEEL_BACK, Z0, FRONT_Z0 + 1)
web = box(X(0), X(WEB_T), KEEL_BACK - 0.5, PLATE_FRONT + 1.0, Z0, Z0 + WEB_TOP + 1.0)
blend_s = box(X(0), X(WEB_T), B.YMin, B.YMin + R_BLEND + 0.5, Z0 + WEB_TOP - 0.5, Z0 + WEB_TOP + R_BLEND + 0.5)
blend_f = box(X(win), X(W), YF, B.YMin, Z0 + STEP_ZC - 0.5, FRONT_Z0 + 0.5)
add = web.fuse(blend_s)
for sl in slots: add = add.cut(sl)
part = plate_f.fuse(front).fuse(cap).fuse(keel).fuse(add).fuse(blend_f).common(PF).common(PS).removeSplitter()
TOL_MAX = 0.05      # mm: upstream's plates carry 0.0098-0.0103
def merged(sh):
    """sh.removeSplitter() if it stays valid and tight, else sh as it is (its faces left unmerged). On slot 5's plate
    removeSplitter came back valid with a vertex 6.1 mm out of tolerance, 9.85 after the M5 bores: isInside then took
    the magnet bore's empty space for material (the pass's hole check failed on it, lite-88 preview, 2026-12-02)."""
    # on a deep copy: the merge raised the shared vertex's tolerance in the ORIGINAL shape too (OCC shares sub-shapes
    # between a shape and its results), so a refused merge still left slot 5 loose
    r = sh.copy(True).removeSplitter()
    return r if r.isValid() and r.getTolerance(1) <= TOL_MAX else sh


def fuse_checked(a, b):
    """a.fuse(b), refused if it lost volume: with the edge fill's residual chamfer the leg's fuse came back valid and
    EMPTY (slot 2, 2026-12-03). Tries b.fuse(a) and a fuzzy fuse before giving up."""
    lo, hi = max(a.Volume, b.Volume) - 1e-3, a.Volume + b.Volume + 1e-3
    tries = [("plain", lambda: a.fuse(b)), ("reversed", lambda: b.fuse(a)), ("fuzzy 1e-4", lambda: a.fuse(b, 1e-4)),
             ("copies", lambda: a.copy(True).fuse(b.copy(True)))]
    for tag, f in tries:
        try: r = f()
        except Exception: continue
        if r.isValid() and len(r.Solids) == 1 and lo <= r.Volume <= hi:
            if tag != "plain": print(f"fuse_checked: the plain fuse lost volume; {tag} kept it", flush=True)
            return r
    if os.environ.get("ONEPIECE_DUMP"):
        a.exportBrep(os.environ["ONEPIECE_DUMP"] + "/fuse_a.brep"); b.exportBrep(os.environ["ONEPIECE_DUMP"] + "/fuse_b.brep")
    raise RuntimeError(f"fuse_checked: every fuse lost volume ({a.Volume:.1f} + {b.Volume:.1f} mm3)")


def _tol(tag, sh=None):          # ONEPIECE_TOLTRACE=1: the largest tolerance after each step (a 9.85 mm vertex, slot 5)
    if os.environ.get("ONEPIECE_TOLTRACE"):
        sh = part if sh is None else sh
        print(f"TOL {tag}: {sh.getTolerance(1):.4f} (vertex {sh.getTolerance(1, Part.Vertex):.4f}) valid {sh.isValid()}", flush=True)
_tol("plate_f", plate_f); _tol("outline fuse")
# rev D/E: concave R_LOBE blends where the keel's back meets the pad lobes, in the pad-side layer (owner markups). Per
# lobe: its top, bottom and pad face measured R_LOBE behind the keel; the 0.7 mm gap to the keel filled, and an R_LOBE
# quarter round above and below, all flush with that lobe's pad face (rev E, owner: "I would like to see the green parts
# flush"). The magnet holes are cut back where a blend fills them (below), so they stay as upstream draws them.
def magnet_pockets(pl):
    """each magnet bore of the plate (a cylinder R 3.65 along X) with the faces sharing its axis (the mouth's cone):
    -> [(bore face, (y, z) of the axis, X min, X max, the largest radius of those faces)]"""
    out = []
    for f in pl.Faces:
        sf = f.Surface
        if not (isinstance(sf, Part.Cylinder) and abs(abs(sf.Axis.x) - 1) < 1e-6 and abs(sf.Radius - 3.65) < 0.01): continue
        ay, az = sf.Center.y, sf.Center.z
        coax = []
        for g in pl.Faces:
            sg = g.Surface
            if not isinstance(sg, (Part.Cylinder, Part.Cone, Part.Toroid)): continue
            a_ = sg.Axis; c_ = sg.Center if hasattr(sg, "Center") else sg.Apex
            if abs(abs(a_.x) - 1) < 1e-6 and math.hypot(c_.y - ay, c_.z - az) < 0.01: coax.append(g)
        xa = min(g.BoundBox.XMin for g in coax); xb = max(g.BoundBox.XMax for g in coax)
        rmax = max(math.hypot(v.Point.y - ay, v.Point.z - az) for g in coax for v in g.Vertexes)
        rmax = max(rmax, max(math.hypot(p_.y - ay, p_.z - az) for g in coax for e in g.Edges for p_ in e.discretize(8)))
        out.append((f, (ay, az), xa, xb, rmax))
    return out


TRIM = []
OGEE_END = 23.3            # Y' where the S-curve lands: on the lobe top's flat (Y' 21-23.5 at the pad layer, measured)
OGEE = {}
def ogee_top(zt_l, u1p):
    import math as m_
    yc, zc = YF + bar_y0 + R_BLEND, Z0 + WEB_TOP + R_BLEND           # the R8 sweep's centre (absolute)
    zp = Z0 + WEB_TOP                                                # the plate's top
    ye = YF + OGEE_END
    zl = plate.common(box(X(9.0), X(10.0), ye - 0.3, ye - 0.28, zt_l - 10.0, zt_l + 1.0)).BoundBox.ZMax   # the lobe's flat
    h, Lr = zp - zl, ye - yc
    r = (Lr * Lr + h * h) / (4 * h); th = m_.asin(Lr / (2 * r))       # two equal arcs, tangent at both ends
    # from the front plate's back face (Y' 10), the whole R8 sweep: the keel stops at Z' 75.7 (the front plate's fixing
    # zone), and starting at the keel's back left a pocket between them, the notch (owner 2026-12-01)
    y0 = YF + bar_y0; z0 = zc
    am = -3 * m_.pi / 4
    xs = X(6.0); P_ = lambda y, z: V(xs, y, z)
    zbot = zl - 1.5                                                  # into the lobe, above its pocket (Z' 69.65)
    yi = y0                                                          # flush, so no overlap into the front plate
    zk = zbot - 2.0      # in the keel (Y' 10-12.93), well clear of where the front plate's R12 sweep meets the keel
    #   plane (Z' 70.00): a bottom edge 0.02 from it left a zero-area face and an open mesh
    segs = [Part.LineSegment(P_(yi, zk), P_(yi, z0)),
            Part.Arc(P_(y0, z0), P_(yc + R_BLEND * m_.cos(am), zc + R_BLEND * m_.sin(am)), P_(yc, zp)),
            Part.Arc(P_(yc, zp), P_(yc + r * m_.sin(th / 2), zp - r * (1 - m_.cos(th / 2))), P_(yc + Lr / 2, zp - h / 2)),
            Part.Arc(P_(yc + Lr / 2, zp - h / 2), P_(ye - r * m_.sin(th / 2), zl + r * (1 - m_.cos(th / 2))), P_(ye, zl)),
            Part.LineSegment(P_(ye, zl), P_(ye, zbot)),
            Part.LineSegment(P_(ye, zbot), P_(KEEL_BACK, zbot)), Part.LineSegment(P_(KEEL_BACK, zbot), P_(KEEL_BACK, zk)),
            Part.LineSegment(P_(KEEL_BACK, zk), P_(yi, zk))]
    f = Part.Face(Part.Wire([e.toShape() for e in segs]))
    OGEE.update(r=round(r, 2), drop=round(h, 2), lands_z=round(zl - Z0 - FOOT, 2), end_y=OGEE_END)
    # flush with the keel's plane, not built proud: the front plate narrows along its R12 sweep at Y' 10, so the proud
    # part poked out of it there (plane-to-plane, the flush fuse merges; the proud trick was for upstream's B-spline)
    return f.extrude(V(s * (win - 6.0), 0, 0))
def lobe_blends():
    yb = KEEL_BACK + R_LOBE; out = None; zs_ = []
    for zlo, zhi in ((395.0, 415.0), (443.0, 462.0)):
        pr = plate.common(box(X(6.5), X(win + 1.0), yb - 0.05, yb + 0.05, zlo, zhi))
        zb_, zt_l = pr.BoundBox.ZMin, pr.BoundBox.ZMax
        pf = plate.common(box(X(6.5), X(win + 1.0), KEEL_BACK + 0.9, KEEL_BACK + 1.1, zlo, zhi))   # at the lobe's front,
        u1 = (pf.BoundBox.XMax - xo) if s > 0 else (xo - pf.BoundBox.XMin)      # where the blend meets it: its face there
        if abs(u1 - win) < 0.02: u1 = win     # the upper lobe: the keel's own plane, exactly, so the faces merge into one
        #   (owner markup 2026-12-01: keel, blend and upper lobe one plane; the lower lobe is 0.27 under and stays so)
        zs_.append((round(zb_ - Z0 - FOOT, 2), round(zt_l - Z0 - FOOT, 2), round(u1, 2)))
        u1p = u1 + 1.0
        body = box(X(6.0), X(u1p), KEEL_BACK, yb, zb_, zt_l)
        top = box(X(6.0), X(u1p), KEEL_BACK, yb, zt_l, zt_l + R_LOBE).cut(cyl(R_LOBE, (X(5.0), yb, zt_l + R_LOBE), (s, 0, 0), u1p + 2.0))
        bot = box(X(6.0), X(u1p), KEEL_BACK, yb, zb_ - R_LOBE, zb_).cut(cyl(R_LOBE, (X(5.0), yb, zb_ - R_LOBE), (s, 0, 0), u1p + 2.0))
        if zt_l + R_LOBE > Z0 + WEB_TOP:
            # the upper lobe: its R5 top round is taller than the gap to the plate's top and was clipped there, which
            # left a notch (owner 2026-12-01). Instead the pad-side layer follows the web's R8 sweep from the keel down
            # to the plate's top (tangent, as the layer below), then an S-curve (two R_OGEE arcs, tangent at both ends)
            # down onto the lobe's top
            top = ogee_top(zt_l, u1p)
            TRIM.append(None)
        piece = body.fuse(top).fuse(bot)
        # built 1 mm proud, then cut down exactly in the pad face's plane (below): a fuse with a face coplanar to the
        # lobe's left a seam (or, flush, dropped material); a cut in that plane merges with it
        out = piece if out is None else out.fuse(piece)
        # the trim takes only the blend's proud part: behind the keel (Y > KEEL_BACK) down to the lobe's face, and inside
        # the keel's back only past the keel's own face (win): where the lobe's face is lower than the keel's (the lower
        # lobe, 0.27 mm), cutting the keel too left a step down its back (owner markup 2026-12-01)
        za, zb2 = zb_ - R_LOBE - 0.1, zt_l + R_LOBE + 0.1
        TRIM.append(box(X(u1), X(u1 + 3.0), KEEL_BACK, yb + 0.1, za, zb2))   # the blends start at the keel's back face,
        # so the trim stays behind it and never cuts the keel (the lower lobe's face is 0.27 under the keel's)
    # clipped to the plate's side outline and its top: the upper lobe's top round would reach 1.5 mm above the plate's
    # top (Z' 77.5 vs 76) and leave a spike in the R8 sweep (owner markup 2026-12-01)
    # (a cut after the fuse, like the pad-face trim: a common at the plate's top plane left an invalid solid)
    return out, zs_
try:
    lb, lb_area = lobe_blends()
    _tol("lobe blends", lb)
    part = part.fuse(lb); _tol("+ lobe blends")
    for t_ in TRIM:
        if t_ is not None: part = part.cut(t_)
    _tol("trims")
    # the magnet pockets cut back by their own faces: the bore (R 3.65, along X) and every face of the plate on its axis
    # (the mouth's chamfer cone). The space they enclose, less the plate, is the pocket as upstream draws it; take out
    # of the part only what the blends put there. Slot 5: the lower lobe's blend filled the mouth's cone (Y -88.3,
    # Z 452.3), which a cut-back of the bore alone left filled (lite-88 preview; owner 2026-12-02: alter our part)
    for f, ax_c, xa, xb, rmax in magnet_pockets(plate):
        void = Part.makeCylinder(rmax + 0.01, xb - xa + 0.02, V(xa - 0.01, ax_c[0], ax_c[1]), V(1, 0, 0)).cut(plate)
        part = part.cut(void.common(lb))
    _tol("pocket cut-back")
    # slot 5's plate (upstream's right-hand remix, not a mirror of the left) comes out of removeSplitter invalid here,
    # though every cut before it is valid (lite-88 dry run, 2026-12-01): keep the unmerged faces then
    _r = merged(part); merged_ok = _r is not part; part = _r
    _tol("removeSplitter or not")
    lobe_note = f"ok, lobes (z') {lb_area}" + ("" if merged_ok else "; faces left unmerged (removeSplitter invalid or loose)")
    # the upper lobe's face, from upstream's STEP, is a flat B-spline, not a plane, so it never merges with the keel's
    # plane and its edges stay drawn (owner markup 2026-12-01: keel, blend and upper lobe one plane). Swap each such
    # face in the keel's plane for a true plane face on the same edges, then merge. (A slab fused over it instead: the
    # fuse silently returned the slab alone, its walls lying on the lobe's.)
    reps = []
    for f in part.Faces:
        fb = f.BoundBox
        if fb.XLength < 1e-6 and (fb.XMin - X(6.5)) * s > 0 and not isinstance(f.Surface, Part.Plane):
            nf = Part.Face(Part.Plane(V(fb.XMin, fb.Center.y, fb.Center.z), V(1, 0, 0)), f.Wires)
            if nf.normalAt(*nf.Surface.parameter(fb.Center)).dot(f.normalAt(*f.Surface.parameter(fb.Center))) < 0: nf.reverse()
            reps.append((f, nf))
    v0_ = part.Volume
    p2_ = merged(part.replaceShape(reps)) if reps else part
    print("resurface:", len(reps), "faces", round(v0_, 1), round(p2_.Volume, 1), p2_.isValid())
    if p2_.isValid() and p2_.getTolerance(1) <= TOL_MAX and abs(p2_.Volume - v0_) < 1.0: part = p2_
    lobe_note += f"; ogee {OGEE}"
    pad_faces = [f for f in part.Faces if f.BoundBox.XLength < 1e-6 and abs(f.BoundBox.XMin - X(win)) < 1e-3
                 and f.BoundBox.YMax < KEEL_BACK + 20 and f.BoundBox.ZMax < Z0 + WEB_TOP + 0.1]
    lobe_note += f"; faces in the keel's pad plane: {len(pad_faces)}"
except Exception as ex:
    lobe_note = "FAILED: " + str(ex)[:60]
print("lobe blends:", lobe_note)
zs, ys = (B.ZMin + B.ZMax) / 2, (B.YMin + B.YMax) / 2
xm = X(M5_U)
part = part.cut(teardrop(V(xm, YF - 1, zs), V(0, 1, 0), hh.M5_CL, hh.FRONT_T + 2)).cut(teardrop(V(xm, YF - 1, zs), V(0, 1, 0), hh.CB5_R, hh.CB5_D + 1))
zt = B.ZMax + hh.CAP_T
part = part.cut(teardrop(V(xm, ys, B.ZMax - 1), V(0, 0, 1), hh.M5_CL, hh.CAP_T + 2)).cut(teardrop(V(xm, ys, zt - hh.CB5_D), V(0, 0, 1), hh.CB5_R, hh.CB5_D + 1))
part = merged(part); _tol("M5 bores")
# what-ifs for the FEM study and its sheets, without drawing them properly yet (onepiece_fem_fc.py, #330):
# ONEPIECE_CUTS='[[u0, u1, y0, y1, z0, z1], ...]' takes boxes out, in the part's frame (u from the outer face, y' back
# from the front face, z' up from the plate's foot); ONEPIECE_ADDS fuses boxes on, clipped to the front and side
# outlines (PF, PS) so none pokes past the silhouette, unless a 7th value is 1 (material past the side outline, such as
# a leg behind the bar)
WHATIF = {"cuts": json.loads(os.environ.get("ONEPIECE_CUTS", "[]")), "adds": json.loads(os.environ.get("ONEPIECE_ADDS", "[]"))}
for c in WHATIF["cuts"]:
    part = part.cut(box(X(c[0]), X(c[1]), YF + c[2], YF + c[3], Z0 + c[4], Z0 + c[5]))
for c in WHATIF["adds"]:
    b_ = box(X(c[0]), X(c[1]), YF + c[2], YF + c[3], Z0 + c[4], Z0 + c[5]).common(PF)
    part = part.fuse(b_ if len(c) > 6 and c[6] else b_.common(PS))
# rev F: the leg behind the bar (constants above; ONEPIECE_PARAMS='{"LEG_U": null}' leaves it off, for comparisons)
if LEG_U:
    xa, xb = sorted((X(LEG_U[0]), X(LEG_U[1])))
    y0, y1 = YF + LEG_Y[0], YF + LEG_Y[1]
    z1 = Z0 + LEG_Z[1]
    leg = box(xa, xb, y0, y1, Z0 + LEG_Z[0], z1)
    if R_LEG_TOP:            # a real round, not steps (owner): a box corner less a cylinder
        corner = box(xa - 1, xb + 1, y1 - R_LEG_TOP, y1 + 1, z1 - R_LEG_TOP, z1 + 1)
        leg = leg.cut(corner.cut(Part.makeCylinder(R_LEG_TOP, xb - xa + 4, V(xa - 2, y1 - R_LEG_TOP, z1 - R_LEG_TOP), V(1, 0, 0))))
    if R_LEG_FOOT:           # concave: the box in front of the leg's face over the plate's top, less a cylinder
        fil = box(xa, xb, y0 - R_LEG_FOOT, y0, Z0 + WEB_TOP, Z0 + WEB_TOP + R_LEG_FOOT)
        leg = leg.fuse(fil.cut(Part.makeCylinder(R_LEG_FOOT, xb - xa + 4, V(xa - 2, y0 - R_LEG_FOOT, Z0 + WEB_TOP + R_LEG_FOOT), V(1, 0, 0))))
    part = merged(fuse_checked(part, leg)); _tol("leg")
if WHATIF["cuts"] or WHATIF["adds"]: part = merged(part)
fil = [("outlines", "front + side", "ok"), ("lobe blends", R_LOBE, lobe_note)]
slot_fill = round(sum(sl.common(part).Volume for sl in slots), 3)
pbb = part.BoundBox
checks = {"valid": part.isValid(), "solids": len(part.Solids), "tolerance_mm": round(part.getTolerance(1), 4),
          "past_bed": round((xo - pbb.XMin) if s > 0 else (pbb.XMax - xo), 4),     # > 0: something passes the outer face
          "fillets": fil, "keyslots_filled_mm3": slot_fill, "n_keyslots": len(slots)}
# the plate's own holes along X other than the 8 filled ones (magnets, pads): still open?
mag = []
for f in plate.Faces:
    sf = f.Surface
    if isinstance(sf, Part.Cylinder) and abs(abs(sf.Axis.x) - 1) < 1e-6 and abs(sf.Radius - 2.35) > 0.01 and sf.Radius < 3.9:
        c = f.BoundBox.Center
        probe = cyl(sf.Radius - 0.05, (pb.XMin - 1, c.y, c.z), (1, 0, 0), win + 2)
        mag.append([round(c.y, 2), round(c.z, 2), round(sf.Radius, 2), round(probe.common(part).Volume - probe.common(plate).Volume, 3)])
checks["plate_holes_filled_mm3"] = mag
# each magnet pocket whole: the space its own faces enclose, less the plate, holds none of the part (mm3)
checks["magnet_pockets_filled_mm3"] = [[round(ac[0], 2), round(ac[1], 2), round(rm, 2),
    round(Part.makeCylinder(rm + 0.01, xb_ - xa_ + 0.02, V(xa_ - 0.01, ac[0], ac[1]), V(1, 0, 0)).cut(plate).common(part).Volume, 3)]
    for _f, ac, xa_, xb_, rm in magnet_pockets(plate)]
skip = ("Dock bracket slot %d" % SLOT, hh.SLOTS[SLOT][0], "2020 dock bar")
near = hh.near_parts(part, skip, lim=6.0)
checks["near"] = near[:10]
old = hh.gshape(hh.leaf(hh.SLOTS[SLOT][1]))
ha, _, _, _ = hh.build(SLOT, plate, 2.8 if SLOT != 2 else hh.OUT_W)
vols = {"lite86_bracket_plus_plate": round((old.Volume + plate.Volume) / 1000, 2), "optionA_plus_plate": round((ha.Volume + plate.Volume) / 1000, 2),
        "onepiece": round(part.Volume / 1000, 2), "plate": round(plate.Volume / 1000, 2)}
print("checks", checks, "\nvolumes cm3", vols)

# ONEPIECE_AS_LIB=1 stops here: the part is built (`part`, `plate`, model coordinates) for a caller such as
# onepiece_fem_fc.py; the sheet's views, the assembly and the print STL below are left out
if not os.environ.get("ONEPIECE_AS_LIB"):
    # ---- views, as views_fc.py: the part in its own frame (outer face X 0, front face Y 0, foot Z 0), third angle
    Zf = pb.ZMin + FOOT                       # the part's frame: Z 0 at its (new) foot
    T = V(-xo, -YF, -Zf)
    def frame(sh):
        sh = sh.copy(); sh.translate(T)
        if s < 0: sh = sh.mirror(V(0, 0, 0), V(1, 0, 0))     # slot 5 drawn as slot 1
        return sh
    VIEWS = {"front": (V(1, 0, 0), V(0, 0, 1)), "top": (V(1, 0, 0), V(0, 1, 0)), "right": (V(0, 1, 0), V(0, 0, 1))}
    w = V(1, -1, 1).normalize(); upz = V(0, 0, 1); vv = (upz - w * upz.dot(w)).normalize(); VIEWS["iso"] = (vv.cross(w), vv)
    def to_view(sh, u, v):
        wv = u.cross(v)
        return sh.transformGeometry(FreeCAD.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, wv.x, wv.y, wv.z, 0, 0, 0, 0, 1))
    def pts(c):
        if c is None or c.isNull(): return []
        return [[(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.02)] for e in c.Edges]
    P = frame(part)
    O = {"slot": SLOT, "whatif": WHATIF, "params": _over, "checks": checks, "volumes": vols, "near": near[:10], "W": W,
         "size": [round(P.BoundBox.XLength, 2), round(P.BoundBox.YLength, 2), round(P.BoundBox.ZLength, 2)], "volume": round(P.Volume, 1),
         "levels": {"web_top": round(WEB_TOP - FOOT, 2), "bar_z0": round(B.ZMin - Zf, 2), "bar_z1": round(B.ZMax - Zf, 2),
                    "leg": {"u": LEG_U, "y": LEG_Y, "z": LEG_Z, "r_top": R_LEG_TOP, "r_foot": R_LEG_FOOT} if LEG_U else None,
                    "r": {"cap": R_CAP, "step": R_STEP, "foot": R_FOOT, "blend": R_BLEND, "back_top": R_BACK_TOP, "back_foot": R_BACK_FOOT},
                    "step_c": [round(win + R_STEP, 2), round(STEP_ZC - FOOT, 2)], "blend_c": [round(B.YMin - YF + R_BLEND, 2), round(WEB_TOP - FOOT + R_BLEND, 2)], "yback": round(YBACK, 2),
                    "keel_back": round(KEEL_BACK - YF, 2), "plate_t": 6.0, "win": round(win, 2), "m5_x": M5_U,
                    "m5_front_z": round(zs - Zf, 2), "m5_top_y": round(ys - YF, 2)}, "views": {}}
    for name, (u, v) in VIEWS.items():
        r = TechDraw.projectEx(to_view(P, u, v), V(0, 0, 1))
        O["views"][name] = {"vis": pts(r[0]) + pts(r[3]), "smooth": pts(r[1]), "hid": pts(r[5]) + pts(r[8])}
    # ---- the isometric assembly: the part, the bar (broken off past the part), the 2 M5 screws and T-nuts
    def socket(head_end, d, af, depth):
        n = d.normalize(); a = V(1, 0, 0) if abs(n.x) < 0.9 else V(0, 1, 0); e1 = n.cross(a).normalize(); e2 = n.cross(e1)
        r = af / math.sqrt(3)
        return Part.Face(Part.makePolygon([head_end + e1 * (r * math.cos(math.radians(60 * k))) + e2 * (r * math.sin(math.radians(60 * k))) for k in range(7)])).extrude(n * depth)
    fm5 = cyl(4.25, (xm, YF + hh.CB5_D - 5.0, zs), (0, 1, 0), 5.0).fuse(cyl(2.5, (xm, YF + hh.CB5_D, zs), (0, 1, 0), 10.0)).cut(socket(V(xm, YF + hh.CB5_D - 5.01, zs), V(0, 1, 0), 4.0, 3.0))
    tm5 = cyl(4.25, (xm, ys, zt - hh.CB5_D), (0, 0, 1), 5.0).fuse(cyl(2.5, (xm, ys, zt - hh.CB5_D - 10.0), (0, 0, 1), 10.0)).cut(socket(V(xm, ys, zt - hh.CB5_D + 5.01), V(0, 0, -1), 4.0, 3.0))
    NW, NL, NT, LIP = 7.4, 10.0, 3.0, 2.0
    nut_f = box(xm - NL / 2, xm + NL / 2, B.YMin + LIP, B.YMin + LIP + NT, zs - NW / 2, zs + NW / 2).cut(cyl(2.5, (xm, B.YMin, zs), (0, 1, 0), 8))
    nut_t = box(xm - NL / 2, xm + NL / 2, ys - NW / 2, ys + NW / 2, B.ZMax - LIP - NT, B.ZMax - LIP).cut(cyl(2.5, (xm, ys, B.ZMax - 8), (0, 0, 1), 8))
    barc = hh.bar.common(box(X(-30), X(W + 30), B.YMin - 1, B.YMax + 1, B.ZMin - 1, B.ZMax + 1))
    parts = [("hold", P), ("bar", frame(barc)), ("m5", frame(Part.makeCompound([fm5, tm5]))), ("nut", frame(Part.makeCompound([nut_f, nut_t])))]
    u, v = VIEWS["iso"]
    r = TechDraw.projectEx(to_view(Part.makeCompound([sh for _, sh in parts]), u, v), V(0, 0, 1))
    vis, smooth = pts(r[0]) + pts(r[3]), pts(r[1])
    G_ = 0.25; own = {}
    for name, sh in parts:
        rr = TechDraw.projectEx(to_view(sh, u, v), V(0, 0, 1)); cells = set()
        for k in (0, 1, 3):
            for w_ in pts(rr[k]):
                for p in w_: cells.add((round(p[0] / G_), round(p[1] / G_)))
        own[name] = cells
    def who(w_):
        best = ("?", 0)
        for name, cells in own.items():
            n = sum(1 for p in w_ if any((round(p[0] / G_) + i, round(p[1] / G_) + j) in cells for i in (-1, 0, 1) for j in (-1, 0, 1)))
            if n > best[1]: best = (name, n)
        return best[0]
    def proj(p): return (round(p.dot(u), 3), round(p.dot(v), 3))
    L = O["levels"]
    O["assy"] = {"vis": [(who(w_), w_) for w_ in vis], "smooth": [(who(w_), w_) for w_ in smooth],
                 "balloons": {"hold": proj(V(win / 2, 2, 35)), "bar": proj(V(-20, 6, (L["bar_z0"] + L["bar_z1"]) / 2)),
                              "m5": proj(V(M5_U + 2.5, 0.2, L["m5_front_z"])), "nut": proj(V(M5_U + 2.5, L["m5_top_y"], L["bar_z1"] + hh.CAP_T - hh.CB5_D)),
                              "plate": proj(V(win, 40, 60))}}
    # ---- the printable STL (owner 2026-12-01: "run this through the slicer and make sure there are no hidden solids"):
    # the part in print orientation (the plate's outer face on the bed, Z up = away from it), checked as read back
    import Mesh, MeshPart
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "platform/freecad"))
    import meshcheck
    Pp = P.copy(); Pp.rotate(V(0, 0, 0), V(0, 1, 0), -90)          # X (away from the bed) -> +Z
    bb_ = Pp.BoundBox; Pp.translate(V(-bb_.XMin, -bb_.YMin, -bb_.ZMin))
    P.exportBrep(os.path.join(hh.S, "onepiece-P.brep")); frame(plate).exportBrep(os.path.join(hh.S, "plate-P.brep"))
    stl = os.path.join(hh.S, f"dock-slot{SLOT}-onepiece.stl")
    MeshPart.meshFromShape(Shape=Pp, LinearDeflection=0.01, AngularDeflection=0.1).write(stl)
    # upstream's plate alone, same placement: the baseline for the slicer's support report
    Ppl = frame(plate); Ppl.rotate(V(0, 0, 0), V(0, 1, 0), -90); Ppl.translate(V(-bb_.XMin, -bb_.YMin, -bb_.ZMin))
    MeshPart.meshFromShape(Shape=Ppl, LinearDeflection=0.01, AngularDeflection=0.1).write(os.path.join(hh.S, "dock-slot1-plate-upstream.stl"))
    mr = meshcheck.mesh_report(Mesh.Mesh(stl))
    mm = Mesh.Mesh(stl)
    O["print"] = {"stl": stl, "mesh": mr, "mesh_components": mm.countComponents(), "shells": len(P.Shells), "solids": len(P.Solids),
                  "folded_faces": meshcheck.folded_faces(P)[:5], "bed_z0_area": round(sum(f.Area for f in Pp.Faces
                  if abs(f.BoundBox.ZMax) < 1e-6 and abs(f.BoundBox.ZMin) < 1e-6), 1)}
    print("print:", meshcheck.report_text(mr), "| components", O["print"]["mesh_components"], "| shells", O["print"]["shells"],
          "| solids", O["print"]["solids"], "| folded", O["print"]["folded_faces"], "| bed area", O["print"]["bed_z0_area"])
    json.dump(O, open(os.path.join(hh.S, "onepiece.json"), "w"))
    print("one-piece: done", O["size"], O["volume"])
