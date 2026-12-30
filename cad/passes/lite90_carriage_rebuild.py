# GUI pass: vt350-lite-89 -> vt350-lite-90   (headless = dry run, never saves)   vt350#357, vt350#54
# 1. The 9 mm-belt carriage rebuilt with real faces. lite-25 swapped andrewmcgr's 6 mm belt-clip pockets for upstream's
#    9 mm ones taken from STL triangles (makeShapeFromMesh), and the printable carriage's mesh has been open since
#    (971 open edges on lite-89's). Here the swap is redone from lite-24 with a B-rep donor:
#      donor  = the owner's Fusion export of MadMax_Core_Configured_v11, row MGN12H-DB-9mm ($LITE90_STEP, not in git:
#               upstream's licence) + every piece of upstream's Carriage_MGN12H_9mm.stl (refined to planes) the export
#               lacks inside lite-25's swap boxes. The export dropped the belt-pocket corner step and ramp at three
#               corners and a diagonal on one side (asymmetric; the STL and upstream's own 6 mm STEP have them;
#               #357, LESSONS.md); a fuzzy cut (FUZZY) recovers them.
#      C      = lite-24's carriage - R + (donor n R), as lite25_carriage_9mm.py (same boxes R, same STL->model frame),
#               moved to lite-89's pose, then lite-62's trim (the plane under lite-89's carriage) and lite-73's Beacon
#               ceiling cut (the board's footprint, BEACON_UP deeper).
# 2. and 3. are HELD (2026-12-06): the lower standoff, run to the carriage's true left face, covers the two slanted
#    bores that open on that face (cad/studies/beacon_cord/side/img/pin_conflict_y255.svg; study #407 framed it on the
#    loose BoundBox, 1.7 mm off the face, and missed them). The owner picks the route first. Until then the pass builds
#    only 1.; LITE90_STANDOFFS=1 runs 2. and 3. as a study (it never saves: its checks still fail on the conflict).
# 2. The Beacon cord's two side standoffs (#54, the owner's idea, study #407; clip size from the #408 test print), one
#    piece with the carriage: the lower one off the left face (Z 395..405) with a pinch clip along Y, and a riser on the
#    top-left with an arm out to X -290 (Z 462..469) and an M3 clearance hole for the clip block's screw. Outside
#    corners R3 (cast style), inside corners blended, print chamfers by the print orientation (the carriage's front
#    face on the bed, model +Y up), bores checked against #364. Upstream's carriage edges are left as they are.
# 3. The clip block, a separate printed part (cad/studies/beacon_cord/side/clip_trial_fc.py's block, opening 3.6, the
#    owner's pick): on the arm's front face, M3 x 16 from behind into a CNC Kitchen M3x5x4 insert.
# The Right Dock's carriage copy (COMPOUND004, a Part) takes the new carriage moved by its pickup offset T (lite-74's
# way); the Left Dock's (COMPOUND003) links the carriage and follows it.
# Checks (refuses to save on any):
#  - donor: the STEP carriage one valid solid; the STL in the STEP's frame (vertex median 0); every STL cross-section
#    point inside the swap boxes within SEC_TOL of the donor's section, at SEC_Z heights; the donor meshes clean;
#  - rebuild: lite-24's vertices on lite-89's carriage after the move; lite-62's and lite-73's cuts remove what their
#    logs say; the result agrees with lite-89 at sampled points (outside and inside the boxes); valid, 2 solids
#    (the carriage + andrewmcgr's breakaway support);
#  - standoffs: they touch the carriage over a full face (one solid), the cord bores and openings as the test print,
#    every new bore that bridges has its point (teardrop.missing), print chamfers done, no new edge hangs in mid air
#    in the print orientation (the riser's own bridge, RISER_BRIDGE long, is known), the printable carriage meshes
#    clean (closed, manifold, no self-intersection);
#  - clearance: no new or worse overlap of the carriage, its two dock copies or the clip block with any part; the new
#    material at least MIN_GAP from every other part in the model, and from the swept volume of everything that moves
#    past it ($LITE90_SWEEP: side2_all.npy of cad/studies/beacon_cord/side/, the five slots' pickups, the carried head
#    and the gantry end at the far-left stop);
#  - every other solid's box unchanged.
# Out (dry run too; they don't touch the model): the printable carriage STL in cad/derived/ and parts/printed/vt350/
# (lite-25's frame), and the clip block STL in its print orientation in $LITE90_STL_OUT.
import FreeCAD, Part, Mesh, MeshPart, math, os, random, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import preflight
import litelib, linkgeo, floating, printchamfer
import teardrop as td
from meshcheck import clean_mesh, mesh_report, report_text
from litelib import MODELS
import numpy as np

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE90_SRC", f"{MODELS}/vt350-lite-89.FCStd"), f"{MODELS}/vt350-lite-90.FCStd"
_PV = os.environ.get("LITE90_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-90-preview.FCStd"
L24 = os.environ.get("LITE90_L24", f"{MODELS}/vt350-lite-24.FCStd")
UPS = os.path.expanduser("~/Documents/VT350/downloads/upstream")
STEP = os.environ.get("LITE90_STEP", f"{UPS}/MadMax_Core_v11_MGN12H-DB-9mm.step")
STL9 = os.path.join(os.environ.get("VT350_MADMAX", f"{UPS}/madmax-6bf670d"), "Carriage_MGN12H_9mm.stl")
SWEEP = os.environ.get("LITE90_SWEEP", os.path.expanduser("~/.cache/vt350/beacon_cord"))
TMP = os.environ.get("LITE90_TMP", f"{MODELS}/tmp/lite90")    # scratch meshes (not in git)
STL_OUT = os.environ.get("LITE90_STL_OUT", f"{MODELS}/prints/carriage-lite90")
CAR_STL = "madmax-andrewmcgr-carriage-beacon/MadMaxCarriage Beacon RevH pocket 9mm belts.stl"   # cad/derived, parts/printed/vt350
PROF = os.path.join(_REPO, "cad/data/print-profile.json")
CH, TD = printchamfer.profile(PROF), td.profile(PROF)

CARRIAGE, CAR_GROUP = "COMPOUND", "Carriage (1)"
COPY, DOCK, LEFT_COPY = "COMPOUND004", "Right Dock", "COMPOUND003"
CLIP = "SpeedClip"                       # the belt clips sit in the pockets (a flush mesh fit, lite-25: <= 5 mm3 each)
STEP_VOL = 18155.3                       # the export's carriage solid (the file also holds the hardware)
R_BOXES = [((-1.0, 1.5, -1.0), (12.5, 31.0, 13.6)), ((41.9, 1.5, -1.0), (55.4, 31.0, 13.6))]   # lite-25, STL frame
FUZZY = 0.005                            # mm: the cut that finds the STL-only pieces (a plain one misses whole corners)
PIECE_MIN, PIECE_MAX = 0.2, 100.0        # mm3: STL-only pieces smaller are facet noise; larger, see donor()
SEC_Z = (-0.1, -0.3, -0.5, -0.7, -0.85, -1.0, -1.25, -1.5, -2.0, -2.3, -2.6, -3.0, -4.0, -6.0, -8.0, -10.0, -11.9, -12.5)
SEC_TOL = 0.08                           # mm: STL section points to the donor's section (z -12.0 is a flat face: skipped)
BEACON_UP = 0.30                         # lite-73
TRIM_LOG, CEIL_LOG = 105.24, 25.08       # mm3 removed by lite-62 and lite-73 (their logs)
NPTS = 1500                              # sample points against lite-89, outside the swap boxes (and NPTS // 3 inside)
# ---- the standoffs (lite-89 model frame; #407 standoffs_fc.py, #408 clip_trial_fc.py)
FRONT = 251.225                          # the carriage's front face = the print bed
UP = V(0, 1, 0)                          # print orientation: model +Y up
CORD = (-283.0, 239.5)                   # the cord's vertical column (X, Y) at the clip block
BORE, OPEN = 4.65, 3.6                   # cord Ø4.43 (owner's calliper): bore + 0.22, pinch opening (owner's pick, #408)
LOW_X0, LOW_Y1, LOW_Z = -289.0, 262.0, (395.0, 405.0)
EMBED = 0.5                              # each standoff runs this far into the carriage
RISER = (None, -267.5, 254.0, 262.0, 462.5)      # X0 (None: flush with the carriage's left face), X1, Y0 (kept back for
#                                                  the docked heads' moves), Y1, top Z
ARM = (-290.0, -267.5, 262.0, 462.0, 469.0)      # X0, X1, Y1, Z0, Z1 (from the front face)
M3_CLEAR, SCREW_Z = 3.4, 464.5           # the clip block's M3 x 16, on the insert's axis (clip_trial_fc.py)
ROUND, BLEND = 3.0, 1.5                  # outside corners (cast style), inside corners
RISER_BRIDGE = 7.0                       # the riser's underside (Y 254) bridges carriage top -> arm: known, <= this long
MIN_GAP = 0.5                            # mm from the new material to everything else (sweep field: +-0.35, its own)
BLOCK = "Beacon cord clip block (separate part, M3 x 16 + M3x5x4 insert)"
INS_D, INS_L, INS_FLANK = 4.5, 5.5, 50.0


def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def xf(sh, M):
    r = sh.copy(); r.transformShape(M, True); return r
def tight(s): return litelib.obb(s)
def com(s):
    vs = [(x.Volume, x.CenterOfMass) for x in s.Solids]; tv = sum(v for v, _ in vs)
    return sum((c * (v / tv) for v, c in vs), V(0, 0, 0))
def refine(s, p, what):
    try: return s.removeSplitter()
    except Exception as e: p.log(f"  {what}: removeSplitter failed ({e}), kept as fused"); return s
def tb(b): return (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)
def grow(b, d): return FreeCAD.BoundBox(b.XMin - d, b.YMin - d, b.ZMin - d, b.XMax + d, b.YMax + d, b.ZMax + d)
def bb(b): return f"X {b.XMin:.2f}..{b.XMax:.2f} Y {b.YMin:.2f}..{b.YMax:.2f} Z {b.ZMin:.2f}..{b.ZMax:.2f}"


def stl_solid(path, tmp):
    """the STL as a solid refined to planes (the study's way, cad/studies/meshfix/carriage_refine/: no fix(), then a STEP
    round trip; without the round trip the fuzzy cut below quietly removed almost nothing)"""
    m = Mesh.Mesh(path); sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05)
    s = Part.Solid(Part.Shell(sh.Faces))
    if s.Volume < 0: s.reverse()
    s.removeSplitter().exportStep(tmp); r = Part.read(tmp)
    return m, max(r.Solids, key=lambda q: q.Volume)


def donor(p):
    """The 9 mm carriage as B-rep in the STL's frame (bounding-box minimum at 0): the STEP + the STL-only pieces in R."""
    S = min(Part.read(STEP).Solids, key=lambda s: abs(s.Volume - STEP_VOL))
    p.check(abs(S.Volume - STEP_VOL) < 1.0 and S.isValid(), f"donor: the STEP's carriage solid ({S.Volume:.1f} mm3, valid {S.isValid()})")
    sb = tight(S)
    m, R = stl_solid(STL9, os.path.join(TMP, "lite90_stl9_refined.step"))
    F = FreeCAD.Matrix(); F.A22 = -1; F.A33 = -1                   # the STL's frame -> the export's: diag(1, -1, -1)
    R.transformShape(F, True); R.translate(sb.Center - tight(R).Center)
    m.transform(F); mb = m.BoundBox; m.translate(sb.Center.x - mb.Center.x, sb.Center.y - mb.Center.y, sb.Center.z - mb.Center.z)
    random.seed(357); vs = random.sample([v.Point for v in R.Vertexes], 200)
    dd = sorted(S.distToShape(Part.Vertex(q))[0] for q in vs)
    p.check(dd[100] < 0.005, f"donor: the STL in the STEP's frame (vertex distance median {dd[100]:.4f}, p90 {dd[180]:.4f})")
    # R in this frame: STL X -> X - 27.2; STL Y (from the top) -> 16 - Y; STL Z (depth) -> -Z
    BX = [box(-27.2 + l[0], -27.2 + h[0], sb.YMax - h[1], sb.YMax - l[1], -h[2], -l[2]) for l, h in R_BOXES]
    extras = []
    for B in BX:
        e = R.common(B).cut(S, FUZZY)
        # the fuzzy cut also returns a piece about the size of R n B that lies inside the STEP (it adds no volume, but
        # fused it spoils the donor's faces): only the small pieces are the export's missing features
        ps = [s for s in e.Solids if PIECE_MIN < s.Volume < PIECE_MAX]
        big = [s for s in e.Solids if s.Volume >= PIECE_MAX]
        p.check(all(s.Volume > 900 for s in big), f"donor: the cut's large pieces {[round(s.Volume, 1) for s in big]} are R n B "
                f"whole (left out; a boolean against the STEP can't say where they lie: coincident faces, LESSONS.md)")
        p.log(f"  donor: STL-only pieces in {bb(B.BoundBox)}: {[(round(s.Volume, 2), bb(s.BoundBox)) for s in ps]}")
        extras += ps
    D = S.fuse(extras); D = refine(D, p, "donor"); D = D.Solids[0] if len(D.Solids) == 1 else D
    add = sum(s.Volume for s in extras)
    p.check(D.isValid() and len(D.Solids) == 1 and abs(D.Volume - S.Volume - add) < 0.5,
            f"donor: the STEP + {len(extras)} STL-only pieces ({add:.2f} mm3): one valid solid, {D.Volume:.2f} mm3 (each piece added "
            f"whole: {D.Volume - S.Volume:.2f})")
    inb = lambda q: any(b.BoundBox.isInside(V(q.x, q.y, -6.0)) for b in BX)
    far, n = [], 0
    for z in SEC_Z:
        sec = m.crossSections([(V(0, 0, z), V(0, 0, 1))], 1e-4, True)[0]
        ed = Part.makeCompound([e for w in D.slice(V(0, 0, 1), z) for e in w.Edges])
        for poly in sec:
            for q in poly:
                if inb(q):
                    n += 1
                    try: d = ed.distToShape(Part.Vertex(q))[0]
                    except Exception: d = float("inf")
                    if d > SEC_TOL: far.append((round(q.x, 2), round(q.y, 2), z, round(d, 3)))
    p.check(n > 1500 and not far, f"donor: {n} STL cross-section points in the swap boxes at {len(SEC_Z)} heights, all within "
            f"{SEC_TOL} of the donor ({len(far)} off: {far[:5]})")
    D = xf(D, F); db = tight(D); D.translate(V(-db.XMin, -db.YMin, -db.ZMin))
    return D


def carriage_of(pr):
    par = linkgeo.group_parents(pr.doc.Objects)
    def anc(o):
        out, g = [], par.get(o.Name)
        while g is not None: out.append(g.Label); g = par.get(g.Name)
        return out
    return [o for o in pr.leaves if o.Label == CARRIAGE and CAR_GROUP in anc(o)]


def rebuild(p, D, C24, C89, board):
    cb = tight(C24)
    M = FreeCAD.Matrix(); (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = (1, 0, 0), (0, 0, 1), (0, -1, 0)
    M.A14, M.A24, M.A34 = cb.XMin, cb.YMin, cb.ZMax                # lite25_carriage_9mm.py's "proper" frame
    Rm = Part.makeCompound([xf(box(l[0], h[0], l[1], h[1], l[2], h[2]), M) for l, h in R_BOXES])
    DR = xf(D, M).common(Rm)
    out = []
    for so in C24.Solids:
        if so.BoundBox.intersect(Rm.BoundBox) and so.common(Rm).Volume > 1e-6:
            n = refine(so.cut(Rm).fuse(DR), p, "swap"); out += n.Solids
            p.log(f"  swap: {so.Volume:.2f} - {so.common(Rm).Volume:.2f} + {DR.Volume:.2f} -> {[round(s.Volume, 2) for s in n.Solids]}")
        else: out.append(so)
    N = Part.makeCompound(out)
    m24, m89 = max(C24.Solids, key=lambda s: s.Volume), max(C89.Solids, key=lambda s: s.Volume)
    b24, b89 = tight(m24), tight(m89)
    t = V(b89.XMin - b24.XMin, b89.YMin - b24.YMin, b89.ZMax - b24.ZMax)
    Rm89 = Rm.copy(); Rm89.translate(t)
    random.seed(24)
    pts = random.sample([v.Point + t for v in m24.Vertexes if v.Point.z + t.z > b89.ZMin + 14 and not Rm89.isInside(v.Point + t, 0.3, True)], 150)
    dd = sorted(m89.distToShape(Part.Vertex(q))[0] for q in pts)
    p.check(dd[-1] < 1e-3, f"rebuild: lite-24 -> lite-89 is a move by ({t.x:.3f}, {t.y:.3f}, {t.z:.3f}): {len(pts)} lite-24 vertices "
            f"on lite-89's carriage (max {dd[-1]:.5f})")
    N.translate(t)
    a = N.Volume; N = N.cut(box(b89.XMin - 200, b89.XMax + 200, b89.YMin - 200, b89.YMax + 200, b89.ZMin - 200, b89.ZMin))
    p.check(abs(a - N.Volume - TRIM_LOG) < 0.05, f"rebuild: lite-62's trim under Z {b89.ZMin:.3f} removes {a - N.Volume:.2f} mm3 (its log {TRIM_LOG})")
    bt = tight(board)
    a = N.Volume; N = N.cut(box(bt.XMin, bt.XMax, bt.YMin, bt.YMax, bt.ZMax - BEACON_UP - 0.01, bt.ZMax + 0.01))
    p.check(abs(a - N.Volume - CEIL_LOG) < 0.05, f"rebuild: lite-73's Beacon ceiling, {BEACON_UP} over the board ({bb(bt)}), removes "
            f"{a - N.Volume:.3f} mm3 (its log {CEIL_LOG})")
    N = Part.makeCompound([refine(s, p, "rebuilt solid").Solids[0] for s in N.Solids])
    p.check(N.isValid() and len(N.Solids) == len(C89.Solids) and abs(N.Volume - C89.Volume) < 1.0,
            f"rebuild: valid, {len(N.Solids)} solids {[round(s.Volume, 2) for s in N.Solids]}, {N.Volume:.2f} mm3 (lite-89 {C89.Volume:.2f})")
    random.seed(90); bad, badR, n, nR, b = [], [], 0, 0, b89
    while n < NPTS or nR < NPTS // 3:
        q = V(random.uniform(b.XMin, b.XMax), random.uniform(b.YMin, b.YMax), random.uniform(b.ZMin, b.ZMax))
        inR = Rm89.isInside(q, 1e-6, True)
        if (inR and nR >= NPTS // 3) or (not inR and n >= NPTS): continue
        if inR: nR += 1
        else: n += 1
        if N.isInside(q, 1e-4, True) != C89.isInside(q, 1e-4, True) and \
                min(N.distToShape(Part.Vertex(q))[0], C89.distToShape(Part.Vertex(q))[0]) > 0.05:
            (badR if inR else bad).append(tuple(round(c, 2) for c in q))
    p.check(not bad and not badR, f"rebuild: agrees with lite-89 at {n} points outside the swap boxes ({len(bad)} differ {bad[:4]}) "
            f"and {nR} inside ({len(badR)} differ {badR[:4]})")
    return N, Rm89


def standoffs(car_xl):
    """(lower, upper) standoff solids, model frame, before they're fused to the carriage. car_xl: the carriage's left face X."""
    x1 = car_xl + EMBED
    low = box(LOW_X0, x1, FRONT, LOW_Y1, *LOW_Z)
    low = low.makeFillet(ROUND, [e for e in low.Edges if abs(e.Vertexes[0].X - LOW_X0) < 1e-6 and abs(e.Vertexes[-1].X - LOW_X0) < 1e-6
                                 and abs(e.Vertexes[0].Y - e.Vertexes[-1].Y) > 1])
    zc = sum(LOW_Z) / 2
    low = low.cut(Part.makeCylinder(BORE / 2, LOW_Y1 - FRONT + 2, V(CORD[0], FRONT - 1, zc), V(0, 1, 0)))
    low = low.cut(box(LOW_X0 - 1, CORD[0], FRONT - 1, LOW_Y1 + 1, zc - OPEN / 2, zc + OPEN / 2)).removeSplitter()
    rx0, rx1, ry0, ry1, rz1 = RISER
    rx0 = car_xl if rx0 is None else rx0
    ax0, ax1, ay1, az0, az1 = ARM
    up = box(rx0, rx1, ry0, ry1, 455.65 - EMBED, rz1).fuse(box(ax0, ax1, FRONT, ay1, az0, az1)).removeSplitter()
    up = up.makeFillet(ROUND, [e for e in up.Edges if abs(e.Vertexes[0].X - ax0) < 1e-6 and abs(e.Vertexes[-1].X - ax0) < 1e-6
                               and abs(e.Vertexes[0].Y - e.Vertexes[-1].Y) > 1])
    up = up.cut(Part.makeCylinder(M3_CLEAR / 2, ay1 - FRONT + 2, V(CORD[0], FRONT - 1, SCREW_Z), V(0, 1, 0))).removeSplitter()
    return low, up


def clip_block():
    """clip_trial_fc.py's block (opening OPEN, no variant marks), in the model frame: X -290..-276.5, Y 234.5..FRONT, Z 460..470."""
    b = box(0, 13.5, 0, FRONT - 234.5, 0, 10)
    b = b.makeFillet(3.0, [e for e in b.Edges if all(abs(v.X) < 1e-6 and abs(v.Y) < 1e-6 for v in e.Vertexes)])
    cx, cy = 7.0, 5.0
    b = b.cut(Part.makeCylinder(BORE / 2, 13, V(cx, cy, -1), V(0, 0, 1))).cut(box(cx - OPEN / 2, cx + OPEN / 2, -1, cy, -1, 12))
    c0, ax = V(cx, FRONT - 234.5 - INS_L, 4.5), V(0, 1, 0)
    b = b.cut(Part.makeCylinder(INS_D / 2, INS_L + 0.01, c0, ax).fuse(
        td.point(c0, ax, V(0, 0, 1), INS_D / 2, INS_L + 0.01, INS_D / 2 * (1 / math.cos(math.radians(INS_FLANK)) - 1))))
    b = b.removeSplitter()
    mouth = lambda e: all(abs(v.X - cx) <= OPEN / 2 + 0.01 and v.Y <= cy + 0.01 for v in e.Vertexes)
    b, info = printchamfer.chamfer(b, V(0, 0, 1), leave=mouth, **CH)
    lead = [e for e in b.Edges if abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) > 1 and e.Curve.TypeId == "Part::GeomLine"
            and abs(e.Vertexes[0].Y) < 1e-6 and abs(abs(e.Vertexes[0].X - cx) - OPEN / 2) < 1e-3]
    b = b.makeChamfer(0.5, lead)
    b.translate(V(-290.0, 234.5, 460.0))
    return b, info, len(lead)


def print_pose(s):
    """model -> print frame: +Y up becomes +Z (x, y, z) -> (x, -z, y), the bed at Z = FRONT"""
    M = FreeCAD.Matrix(); (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = (1, 0, 0), (0, 0, -1), (0, 1, 0)
    return xf(s, M)


def set_global(o, N):
    """o.Shape := N (global frame), o's Placement and appearance kept"""
    N = N.copy(); pl = N.Placement; N.Placement = FreeCAD.Placement(); N.transformShape(pl.toMatrix(), True, False)
    P0 = FreeCAD.Placement(o.Placement); Cg = linkgeo.gplace(o).multiply(o.Placement.inverse())
    ap = list(o.ViewObject.ShapeAppearance) if FreeCAD.GuiUp and hasattr(o.ViewObject, "ShapeAppearance") else None
    N.transformShape(Cg.multiply(P0).inverse().toMatrix(), True, False); N.Placement = P0; o.Shape = N
    if ap is not None: o.ViewObject.ShapeAppearance = ap


def sweep_gap(shape):
    """min gap (mm) from shape's surface to the side study's swept-volume field (side_check.py's method), and where"""
    from scipy.ndimage import distance_transform_edt, map_coordinates
    S = np.load(SWEEP + "/side2_sweep.npz"); xs, ys, zs = S["xs"], S["ys"], S["zs"]
    D = distance_transform_edt(~np.load(SWEEP + "/side2_all.npy"), sampling=(0.5, 0.5, 1.0))
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2)
    P = np.array([[q.x, q.y, q.z] for q in m.Points] + [[c.x, c.y, c.z] for f in m.Facets for c in [V(*f.InCircle[0])]])
    g = map_coordinates(D, [(P[:, 0] - xs[0]) / 0.5, (P[:, 1] - ys[0]) / 0.5, (P[:, 2] - zs[0]) / 1.0], order=1, mode="nearest") - 0.25
    i = int(g.argmin()); return float(g[i]), P[i].round(1).tolist(), len(P)


def main(p):
    os.makedirs(TMP, exist_ok=True)
    for f in (STEP, STL9, L24, SWEEP + "/side2_all.npy"):
        p.check(os.path.exists(f), f"input there: {f}")
    if p.errs: return p.finish([])
    D = donor(p)
    if p.errs: return p.finish([])
    l24 = p.open(L24)
    c24 = carriage_of(l24)
    pr = p.open(SRC); doc = pr.doc
    car = carriage_of(pr)
    cp = [o for o in pr.leaves if o.Label == COPY]
    lk = [o for o in pr.leaves if o.Label == LEFT_COPY]
    bea = [o for o in pr.leaves if o.Label.startswith("Beacon RevH")]
    p.check(len(c24) == 1 and len(car) == 1 and len(cp) == 1 and cp[0].TypeId == "Part::Feature" and len(bea) == 1,
            f"the carriage in lite-24 and lite-89, {COPY} a Part, one Beacon ({len(c24)}, {len(car)}, {len(cp)}, {len(bea)})")
    if p.errs: return p.finish([])
    car, cp = car[0], cp[0]
    p.check(len(lk) == 1 and lk[0].TypeId == "App::Link" and linkgeo.link_target(lk[0]) is car, f"{LEFT_COPY} links the carriage")
    C89 = pr.shapes[car.Name]; K89 = pr.shapes[cp.Name]
    T = com(K89) - com(C89); Tm = C89.copy(); Tm.translate(T)
    p.check(abs(K89.Volume - C89.Volume) < 0.5 and max(abs(a - b) for a, b in zip(tb(tight(Tm)), tb(tight(K89)))) < 0.05,
            f"{COPY} is the carriage moved by T ({T.x:.3f}, {T.y:.3f}, {T.z:.3f})")
    BS = pr.shapes[bea[0].Name]
    board = max(BS.Solids, key=lambda x: x.BoundBox.XLength * x.BoundBox.YLength * (x.BoundBox.ZLength < 3))
    N, Rm89 = rebuild(p, D, l24.shapes[c24[0].Name], C89, board)
    FreeCAD.closeDocument(l24.doc.Name)
    if p.errs: return p.finish([])
    main_, sup = sorted(N.Solids, key=lambda s: -s.Volume)
    mesh0 = clean_mesh(main_, os.path.join(TMP, "lite90_rebuilt_only.stl"))
    p.check(mesh0[2]["ok"], f"rebuild alone (no standoffs): {report_text(mesh0[2])} at {mesh0[1]}")

    STANDOFFS = os.environ.get("LITE90_STANDOFFS") == "1"
    p.log("the Beacon cord standoffs: " + ("BUILT (LITE90_STANDOFFS=1, a study run)" if STANDOFFS else
          "NOT in this pass: the lower one covers the carriage's two slanted pin bores on its left face (Z ~396-408), "
          "the owner decides the route first (#357); the code stays here for that pass"))
    blk = None
    if not STANDOFFS:
        car2, CAR = main_, N
    else:
            # ---- the standoffs
            cbm = tight(main_)
            zc = sum(LOW_Z) / 2
            slab = box(cbm.XMin, cbm.XMin + EMBED, FRONT, LOW_Y1, *LOW_Z)
            full = main_.common(slab).Volume / slab.Volume
            p.check(full > 0.999, f"the carriage is solid where the lower standoff joins it (X {cbm.XMin:.3f}..+{EMBED}, {full:.4f} of the slab)")
            low, up = standoffs(cbm.XMin)
            top = main_.common(box(cbm.XMin, RISER[1], RISER[2], RISER[3], 455.65 - EMBED, 455.65)).Volume
            p.check(abs(cbm.ZMax - 455.65) < 1e-3 and top > 0.98 * (RISER[1] - cbm.XMin) * (RISER[3] - RISER[2]) * EMBED,
                    f"the riser stands on the carriage's top (Z {cbm.ZMax:.3f}; {top:.2f} mm3 of its {EMBED} embed in material)")
            car2 = main_.fuse([low, up]); car2 = refine(car2, p, "carriage + standoffs")
            car2 = car2.Solids[0] if len(car2.Solids) == 1 else car2
            p.check(car2.isValid() and len(car2.Solids) == 1, f"carriage + standoffs: one valid solid ({len(car2.Solids)}), +{car2.Volume - main_.Volume:.1f} mm3")
            zone = [box(LOW_X0 - 0.1, cbm.XMin - 0.01, FRONT - 0.1, LOW_Y1 + 0.1, LOW_Z[0] - 0.1, LOW_Z[1] + 0.1),
                    box(ARM[0] - 0.1, ARM[1] + 0.1, FRONT - 0.1, ARM[2] + 0.1, cbm.ZMax + 0.01, ARM[4] + 0.1)]
            zb = [z.BoundBox for z in zone]
            def in_zone(e): return any(b.isInside(e.BoundBox) for b in zb)
            # inside corners: the concave edges along Y where a standoff meets the carriage
            cand = [e for e in car2.Edges if e.Curve.TypeId == "Part::GeomLine" and abs(e.Vertexes[0].Y - e.Vertexes[-1].Y) > 3
                    and abs(e.Vertexes[0].X - e.Vertexes[-1].X) < 1e-6 and abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) < 1e-6
                    and ((abs(e.Vertexes[0].X - cbm.XMin) < 1e-3 and min(abs(e.Vertexes[0].Z - z) for z in LOW_Z) < 1e-3)
                         or (abs(e.Vertexes[0].Z - cbm.ZMax) < 1e-3 and abs(e.Vertexes[0].X - RISER[1]) < 1e-3)
                         or (abs(e.Vertexes[0].Z - ARM[3]) < 1e-3 and abs(e.Vertexes[0].X - cbm.XMin) < 1e-3))]
            done = []
            for e in cand:
                try:
                    t = car2.makeFillet(BLEND, [e])
                    if t.isValid() and len(t.Solids) == 1 and t.Volume > car2.Volume: car2, done = t, done + [e]
                except Exception: pass
            p.log(f"inside corners blended R{BLEND}: {len(done)} of {len(cand)} edges "
                  f"{[(round(e.Vertexes[0].X, 2), round(e.Vertexes[0].Z, 2)) for e in cand]}")
            p.check(len(done) >= 3, f"the standoffs' inside corners blended ({len(done)} of {len(cand)})")
            # #364 on the new bores only; the print chamfers on the new edges only (upstream's carriage edges stay as they are)
            excl = lambda c, a, r: not any(b.isInside(V(*c)) for b in zb)
            car2, rep = td.teardrop(car2, UP, exclude=excl, **TD)
            left = td.missing(car2, UP, exclude=excl, **TD)
            p.check(not left, f"the standoffs' bores: {[(r['kind'], r['action'], round(r['r'], 2)) for r in rep if r['action'] != 'excluded']}; "
                    f"none that bridges is left without a point ({left})")
            mouth = lambda e: (abs(e.BoundBox.ZMin - (zc - OPEN / 2)) < 0.01 or abs(e.BoundBox.ZMax - (zc + OPEN / 2)) < 0.01) and e.BoundBox.XMax <= CORD[0] + 0.01
            car2, info = printchamfer.chamfer(car2, UP, leave=lambda e: not in_zone(e) or mouth(e), **CH)
            p.check(not info.get("failed") and car2.isValid() and len(car2.Solids) == 1,
                    f"print chamfers on the standoffs: {info['bottom']} bed, {info['top']} top; skipped {len(info.get('skipped') or [])}, "
                    f"failed {info.get('failed')}")
            # the clips as the test print: bore and opening measured across the lower clip
            ys = (FRONT + LOW_Y1) / 2
            gap = [z / 100 for z in range(int((zc - 4) * 100), int((zc + 4) * 100)) if not car2.isInside(V(LOW_X0 + 0.5, ys, z / 100), 1e-4, True)]
            hole = [x / 100 for x in range(int((CORD[0] - 4) * 100), int((CORD[0] + 4) * 100)) if not car2.isInside(V(x / 100, ys, zc), 1e-4, True)]
            gw = max(gap) - min(gap) + 0.01 if gap else 0; hw = max(hole) - CORD[0] + BORE / 2 if hole else 0
            p.check(abs(gw - OPEN) < 0.05, f"lower clip: opening {gw:.2f} (test print {OPEN}), bore edge at {max(hole):.2f} (Ø{BORE} -> {CORD[0] + BORE / 2:.3f})")
            # print orientation: no new edge in mid air
            pp, p0 = print_pose(car2), print_pose(main_)
            h_new = floating.hanging_edges(pp, FRONT); h_old = floating.hanging_edges(p0, FRONT)
            key = lambda h: (round(h[0], 1), round(h[1], 1), round(h[2], 1))
            new = [h for h in h_new if key(h) not in {key(x) for x in h_old}]
            bridge = [h for h in new if cbm.XMin - 0.1 <= h[0] <= RISER[1] + 0.1 and abs(h[2] - RISER[2]) < 0.6 and h[3] <= RISER_BRIDGE]
            p.log(f"the riser's underside bridge (known, print Z {RISER[2]}): {bridge}")
            rest = [h for h in new if h not in bridge]
            p.check(not rest, f"no new edge prints in mid air with the carriage on its front face ({rest[:5]}; upstream's own {len(h_old)})")
            # the printable carriage (with andrewmcgr's breakaway support): mesh clean
            CAR = Part.makeCompound([car2, sup])
            mshp = os.path.join(TMP, "lite90_carriage.stl")
            msh, (ld, ad), rpt, _ = clean_mesh(car2, mshp)
            p.check(rpt["ok"], f"the printable carriage (main body): {report_text(rpt)} at {ld}/{ad}")

            # ---- the clip block
            blk, binfo, nlead = clip_block()
            p.check(blk.isValid() and len(blk.Solids) == 1 and nlead == 2 and not binfo.get("failed"),
                    f"clip block: one valid solid {blk.Volume:.1f} mm3, chamfered ({binfo['bottom']} bed, {binfo['top']} top), mouth lead-in {nlead}")
            tp = os.path.expanduser("~/Documents/VT350/prints/beacon-clip-test-2/block_3.6.stl")
            if os.path.exists(tp):
                mt = Mesh.Mesh(tp); mb = blk.copy(); mb.translate(V(290.0, -234.5, -460.0))
                p.log(f"clip block vs the test print (block_3.6.stl): volume {blk.Volume:.1f} / {mt.Volume:.1f} mm3 (the print has variant grooves)")
            ov = blk.common(car2).Volume
            p.check(ov < 1e-3 and blk.distToShape(car2)[0] < 1e-3, f"the clip block sits on the arm's front face (overlap {ov:.4f} mm3, touching)")

            # ---- clearance, before writing
            newmat = car2.cut(main_)
            reach = grow(newmat.BoundBox, 20); reach.add(grow(blk.BoundBox, 20))
            others = {o.Label + "#" + o.Name: pr.shapes[o.Name] for o in pr.leaves
                      if o.Name != car.Name and o.Label != LEFT_COPY and pr.boxes[o.Name].intersect(reach)}
            p.min_distance(newmat, others, f"the standoffs at least {MIN_GAP} from every other part", MIN_GAP)
            p.min_distance(blk, {k: v for k, v in others.items()}, f"the clip block at least {MIN_GAP} from every other part", MIN_GAP)
            for tag, sh in (("standoffs", newmat), ("clip block", blk)):
                g, where, npt = sweep_gap(sh)
                p.check(g >= MIN_GAP, f"{tag}: {g:.2f} mm from the swept volume of everything that moves past ({npt} points; closest at {where})")
    if p.errs: return p.finish([])

    # ---- write
    before = {o.Name: o.Shape.BoundBox for o in pr.leaves}
    near = [o.Name for o in pr.leaves if o.Name not in (car.Name, cp.Name)]
    def overlaps(shape):
        names = [n for n in near if pr.shapes[n].BoundBox.intersect(shape.BoundBox)]
        return dict(zip(names, p.volumes([(shape, pr.shapes[n]) for n in names])))
    v0 = {"car": overlaps(C89), "copy": overlaps(K89), "left": overlaps(pr.shapes[lk[0].Name])}
    set_global(car, CAR)
    K = CAR.copy(); K.translate(T); set_global(cp, K)
    nb = None
    if blk is not None:
        grp = car.getParentGeoFeatureGroup()
        nb = doc.addObject("Part::Feature", "ClipBlock"); grp.addObject(nb)
        loc = blk.copy(); loc.transformShape(linkgeo.gplace(grp).inverse().toMatrix(), True, False); nb.Shape = loc; nb.Label = BLOCK
        if FreeCAD.GuiUp: nb.ViewObject.ShapeColor = (0.89, 0.4, 0.16)
    doc.recompute(); pr.refresh()
    G, K2, LK = pr.shapes[car.Name], pr.shapes[cp.Name], pr.shapes[lk[0].Name]
    p.check(abs(G.Volume - CAR.Volume) < 1e-3 and (com(G) - com(CAR)).Length < 1e-4, f"the gantry carriage holds the new shape ({G.Volume:.2f} mm3)")
    t1 = com(K2) - com(G); tl = com(Part.makeCompound(LK.Solids)) - com(G)
    p.check((t1 - T).Length < 1e-3 and abs(K2.Volume - G.Volume) < 0.01, f"{COPY}: the new carriage at the same pickup offset ({(t1 - T).Length:.5f} off)")
    p.check(abs(sum(s.Volume for s in LK.Solids) - G.Volume) < 0.01, f"{LEFT_COPY} follows the carriage (link)")
    if nb is not None:
        B2 = pr.shapes[nb.Name]
        p.check((B2.BoundBox.Center - blk.BoundBox.Center).Length < 1e-4, "the clip block where it was built")
        p.no_overlap([("clip block", B2)], pr, "the clip block overlaps nothing", exclude=(nb.Name,))
    worse = []
    for tag, sh in (("car", G), ("copy", K2), ("left", Part.makeCompound(LK.Solids))):
        for n, v in overlaps(sh).items():
            was = v0[tag].get(n, 0.0)
            lab = doc.getObject(n).Label
            if v > was + 0.01 and not (lab.startswith(CLIP) and v <= 5.0) and (nb is None or n != nb.Name): worse.append((tag, lab, round(v, 3), round(was, 3)))
    p.check(not worse, f"no new or worse overlap of the carriage or its dock copies ({worse[:6]})")
    moved_ = [doc.getObject(n).Label for n, b in before.items() if n not in (car.Name, cp.Name, lk[0].Name)
              and (doc.getObject(n) is None or not doc.getObject(n).Shape.BoundBox.isInside(b) or not b.isInside(doc.getObject(n).Shape.BoundBox))]
    p.check(not moved_, f"every other solid's box unchanged ({moved_[:5]})")

    # ---- out: printable STLs (dry run too)
    if not p.errs:
        stl_d = os.path.join(_REPO, "cad/derived", CAR_STL)
        m0 = Mesh.Mesh(stl_d); sb = m0.BoundBox
        cb = tight(C89)
        Ms = FreeCAD.Matrix(); (Ms.A11, Ms.A12, Ms.A13), (Ms.A21, Ms.A22, Ms.A23), (Ms.A31, Ms.A32, Ms.A33) = (1, 0, 0), (0, 0, 1), (0, -1, 0)
        Ms.A14, Ms.A24, Ms.A34 = cb.XMin, cb.YMin, cb.ZMax
        smp = [Ms.multiply(V(q.x - sb.XMin, q.y - sb.YMin, q.z - sb.ZMin)) for q in m0.Points[::max(1, m0.CountPoints // 40)]]
        dpt = max(C89.distToShape(Part.Vertex(q))[0] for q in smp)
        p.check(dpt < 0.05, f"the committed carriage STL is lite-89's carriage in lite-25's frame ({len(smp)} points within {dpt:.4f})")
        back = xf(CAR, Ms.inverse()); back.translate(V(sb.XMin, sb.YMin, sb.ZMin))
        bmain = max(back.Solids, key=lambda s: s.Volume)
        mm, (ld, ad), rr, _ = clean_mesh(bmain, os.path.join(TMP, "lite90_carriage_stlframe.stl"))
        out = Mesh.Mesh(mm); out.addMesh(MeshPart.meshFromShape(Shape=min(back.Solids, key=lambda s: s.Volume), LinearDeflection=0.01, AngularDeflection=0.1))
        p.check(rr["ok"], f"printable carriage STL: {report_text(rr)} at {ld}/{ad}, + the breakaway support")
        if not p.errs:
            for fn in (stl_d, os.path.join(_REPO, "parts/printed/vt350", CAR_STL)):
                out.write(fn); p.log(f"wrote {os.path.relpath(fn, _REPO)} ({out.CountFacets} facets, {out.Volume:.1f} mm3)")
            os.makedirs(STL_OUT, exist_ok=True)
        if not p.errs and blk is not None:
            pb = blk.copy(); pb.translate(V(-pb.BoundBox.XMin, -pb.BoundBox.YMin, -pb.BoundBox.ZMin))
            fb = os.path.join(STL_OUT, "beacon_cord_clip_block.stl")
            MeshPart.meshFromShape(Shape=pb, LinearDeflection=0.02, AngularDeflection=0.2).write(fb)
            fl = floating.floating_starts(*floating.stl_triangles(fb), tol=0.01)
            p.check(not fl, f"clip block STL ({fb}): nothing starts in mid air ({fl})")
        if not p.errs:
            def starts(sh, fn):
                q = print_pose(sh); q.translate(V(-q.BoundBox.XMin, -q.BoundBox.YMin, -q.BoundBox.ZMin))
                MeshPart.meshFromShape(Shape=q, LinearDeflection=0.02, AngularDeflection=0.2).write(fn)
                return [(round(z, 2), tuple(round(c, 1) for c in r), n) for z, r, n in floating.floating_starts(*floating.stl_triangles(fn), tol=0.01)]
            fc = os.path.join(STL_OUT, "carriage_print_pose.stl")
            f1 = starts(car2, fc); f0 = starts(max(C89.Solids, key=lambda s: s.Volume), os.path.join(TMP, "carriage_lite89_print_pose.stl"))
            p.log(f"lite-89's carriage in its print pose: regions that start in mid air (upstream's own): {f0}")
            new_f = [f for f in f1 if not any(abs(f[0] - g[0]) < 0.05 and all(abs(a - b) < 0.2 for a, b in zip(f[1], g[1])) for g in f0)]
            p.check(not new_f, f"carriage in its print pose ({fc}): no new region starts in mid air ({new_f}; all {f1})")
    p.dump({"T": [round(T.x, 4), round(T.y, 4), round(T.z, 4)], "carriage_mm3": round(CAR.Volume, 2), "lite89_mm3": round(C89.Volume, 2),
            "standoffs_mm3": round(car2.Volume - main_.Volume, 2), "clip_block_mm3": round(blk.Volume, 2) if blk else None})
    return p.finish([(doc, DST)])


litelib.Pass("lite90_carriage_rebuild").run(main)
