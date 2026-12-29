# GUI pass: vt350-lite-90 -> vt350-lite-91   (headless = dry run, never saves)   vt350#357, vt350#54
# The Beacon cord's holders on the carriage's left side (the owner's route, 2026-12-06, after lite-90 held them):
# 1. The lower holder, ONE PIECE with the carriage (owner), its pinch bore tilted ANGLE = 35 deg (owner's pick of
#    35/40/45, fc-viewer beacon-lower-holder r1, study cad/studies/beacon_cord/side/holder_angle_fc.py) up toward the
#    front, so the cord leaves it climbing and bends once (R ~27.5) to the upper clip. Its height is set by the gantry
#    end at the far-left stop, which sweeps Z 422..458 beside the carriage: the bore exits low enough for the cord to
#    pass under that corner (top Z_TOP). It is notched (Ø 2*PIN_CLEAR) along both Maxwell pins' press-in lines (the
#    pins go in from outside, 30 deg, before the cord is clipped); the upper pin's notch opens into the cord bore.
# 2. The upper standoff (#407): a riser on the carriage's top-left and an arm out to X -290 (Z 462..469) with an M3
#    clearance hole for the clip block's screw.
# 3. The clip block, a separate printed part (clip_trial_fc.py's block, opening 3.6, #408): on the arm's front face,
#    M3 x 16 from behind into a CNC Kitchen M3x5x4 insert.
# Outside corners rounded, inside corners blended where FreeCAD can, bores against #364 (teardrop), print chamfers by
# the print orientation (the carriage's front face on the bed, model +Y up), all on the new material only.
# The Right Dock's carriage copy (COMPOUND004, a Part) takes the new carriage moved by its pickup offset T; the Left
# Dock's (COMPOUND003) links the carriage and follows it.
# Checks (refuses to save on any):
#  - the Maxwell pin axes the notches follow are open bores of the carriage at the face; the notches leave the pins'
#    press-in lines (Ø5) free of new material;
#  - the holders join the carriage (one valid solid); the cord bore and opening as the test print (#408) across the
#    tilted bore; every new bore that bridges has its point; print chamfers done; no new edge or region in mid air in
#    the print orientation (the riser's own bridge, RISER_BRIDGE long, is known); the printable carriage meshes clean;
#  - clearance: the new material and the clip block at least MIN_GAP from every other part and from the swept volume
#    of everything that moves past ($LITE91_SWEEP side2_all.npy: the five slots' pickups, the carried head, the gantry
#    end at the far-left stop); no new or worse overlap of the carriage or its dock copies; every other box unchanged.
# Out (dry run too; they don't touch the model): the printable carriage STL in cad/derived/ and parts/printed/vt350/
# (lite-25's frame), and the clip block and the carriage in their print poses in $LITE91_STL_OUT.
import FreeCAD, Part, Mesh, MeshPart, math, os, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import preflight
import litelib, linkgeo, floating, printchamfer
import teardrop as td
from meshcheck import clean_mesh, report_text
from litelib import MODELS
import numpy as np

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE91_SRC", f"{MODELS}/vt350-lite-90.FCStd"), f"{MODELS}/vt350-lite-91.FCStd"
_PV = os.environ.get("LITE91_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-91-preview.FCStd"
SWEEP = os.environ.get("LITE91_SWEEP", os.path.expanduser("~/.cache/vt350/beacon_cord"))
TMP = os.environ.get("LITE91_TMP", f"{MODELS}/tmp/lite91")
STL_OUT = os.environ.get("LITE91_STL_OUT", f"{MODELS}/prints/carriage-lite91")
CAR_STL = "madmax-andrewmcgr-carriage-beacon/MadMaxCarriage Beacon RevH pocket 9mm belts.stl"   # cad/derived, parts/printed/vt350
PROF = os.path.join(_REPO, "cad/data/print-profile.json")
CH, TD = printchamfer.profile(PROF), td.profile(PROF)
CARRIAGE, CAR_GROUP = "COMPOUND", "Carriage (1)"
COPY, LEFT_COPY = "COMPOUND004", "COMPOUND003"
CLIP = "SpeedClip"                       # the belt clips sit in the pockets (a flush mesh fit, lite-25: <= 5 mm3 each)
FRONT = 251.225                          # the carriage's front face = the print bed
UP = V(0, 1, 0)                          # print orientation: model +Y up
CORD = (-283.0, 239.5)                   # the cord's vertical column (X, Y) at the clip block
BORE, OPEN = 4.65, 3.6                   # cord Ø4.43 (owner's calliper): bore + 0.22, pinch opening (owner's pick, #408)
EMBED = 0.5                              # each holder runs this far into the carriage
# the lower holder (holder_angle_fc.py, the owner's 35 deg)
ANGLE, Z_TOP, DEPTH, WALL, LOW_X0 = 35.0, 414.0, 5.0, 1.8, -289.0
PIN_CLEAR = 2.5                          # the notches' radius along the pins' press-in lines
PINS = ((-269.23, 399.83, "steel (lower)"), (-272.63, 405.72, "acetal (upper)"))   # route_fcv_fc.py / pin_conflict_fc.py
PIN_Y, PIN_DIR, PIN_R = 255.22, V(-0.866, 0, -0.5), 1.6
LOW_ROUND = 1.0                          # the lower holder's outer edges (its walls are 2.3 thick beside the opening)
# the upper standoff (#407)
RISER = (None, -267.5, 254.0, 262.0, 462.5)      # X0 (None: flush with the carriage's left face), X1, Y0, Y1, top Z
ARM = (-290.0, -267.5, 262.0, 462.0, 469.0)      # X0, X1, Y1, Z0, Z1 (from the front face)
M3_CLEAR, SCREW_Z = 3.4, 464.5           # the clip block's M3 x 16, on the insert's axis (clip_trial_fc.py)
ROUND, BLEND = 3.0, 1.5                  # the arm's outside corners (cast style), inside corners
RISER_Z0 = 453.2                         # the riser's bottom: the carriage's top-left edge is rounded 453.7..455.65,
#                                          so the riser starts under the round, fills it and stands on full material
RISER_BRIDGE = 7.0                       # the riser's underside (Y 254) bridges carriage top -> arm: known, <= this long
MIN_GAP = 0.5                            # mm from the new material to everything else (sweep field: +-0.35, its own)
BLOCK = "Beacon cord clip block (separate part, M3 x 16 + M3x5x4 insert)"
INS_D, INS_L, INS_FLANK = 4.5, 5.5, 50.0

TH = math.radians(ANGLE)
U = V(0, -math.cos(TH), math.sin(TH))    # along the lower bore: toward the front and up
N = V(0, math.sin(TH), math.cos(TH))     # across it, in the YZ plane
H = BORE / 2 + WALL
Z_EXIT = Z_TOP - H / math.cos(TH)        # the bore axis where it leaves the front face
REAR = FRONT + DEPTH


def axis(y): return V(CORD[0], y, Z_EXIT - (y - FRONT) * math.tan(TH))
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


def carriage_of(pr):
    par = linkgeo.group_parents(pr.doc.Objects)
    def anc(o):
        out, g = [], par.get(o.Name)
        while g is not None: out.append(g.Label); g = par.get(g.Name)
        return out
    return [o for o in pr.leaves if o.Label == CARRIAGE and CAR_GROUP in anc(o)]


def pin_line(cx, cz, r, out=40.0):
    """a cylinder along a Maxwell pin's press-in line, from 2 mm inside its face point outward"""
    return Part.makeCylinder(r, out, V(cx, PIN_Y, cz) - PIN_DIR * 2, PIN_DIR)


def lower_holder(xl, p):
    """the lower holder (model frame), before it is fused: a band of half-thickness H around the tilted bore, Y FRONT..REAR,
    X LOW_X0..the face + EMBED; bore, pinch opening to -X, notches along the pins' press-in lines, outer edges rounded"""
    a0, a1 = axis(REAR + 1), axis(FRONT - 1)
    w = Part.makePolygon([a0 - N * H, a1 - N * H, a1 + N * H, a0 + N * H, a0 - N * H])
    w.translate(V(LOW_X0 - 1 - CORD[0], 0, 0))
    band = Part.Face(w).extrude(V(xl + EMBED - LOW_X0 + 2, 0, 0))     # longer than the clip box: no coplanar faces
    h = band.common(box(LOW_X0, xl + EMBED, FRONT, REAR, 380, 480))
    ed = [e for e in h.Edges if all(abs(v.X - LOW_X0) < 1e-6 for v in e.Vertexes) and e.Length > DEPTH]
    try:
        h = h.makeFillet(LOW_ROUND, ed)
    except Exception as e:
        p.log(f"  lower holder: R{LOW_ROUND} on its {len(ed)} long outer edges failed ({e}); left sharp")
    else:
        p.log(f"  lower holder: R{LOW_ROUND} on its {len(ed)} long outer edges")
    bore = Part.makeCylinder(BORE / 2, 40, axis(REAR + 10), U)
    slot = Part.Face(Part.makePolygon([axis(REAR + 10) - N * (OPEN / 2), axis(FRONT - 10) - N * (OPEN / 2),
                                       axis(FRONT - 10) + N * (OPEN / 2), axis(REAR + 10) + N * (OPEN / 2),
                                       axis(REAR + 10) - N * (OPEN / 2)])).extrude(V(-20, 0, 0))
    h = h.cut(bore).cut(slot)
    # the notches print as horizontal holes (model Y up): each gets its point here, cut from the holder only, so the
    # teardrop step (which would extend a point into upstream's pin seat) leaves them alone
    for cx, cz, _ in PINS:
        c0 = V(cx, PIN_Y, cz) - PIN_DIR * 2
        h = h.cut(pin_line(cx, cz, PIN_CLEAR).fuse(td.point(c0, PIN_DIR, UP, PIN_CLEAR, 40.0, PIN_CLEAR * (math.sqrt(2) - 1))))
    return h.removeSplitter(), bore


def upper_standoff(xl):
    rx0, rx1, ry0, ry1, rz1 = RISER
    rx0 = xl if rx0 is None else rx0
    ax0, ax1, ay1, az0, az1 = ARM
    up = box(rx0, rx1, ry0, ry1, RISER_Z0, rz1).fuse(box(ax0, ax1, FRONT, ay1, az0, az1)).removeSplitter()
    up = up.makeFillet(ROUND, [e for e in up.Edges if abs(e.Vertexes[0].X - ax0) < 1e-6 and abs(e.Vertexes[-1].X - ax0) < 1e-6
                               and abs(e.Vertexes[0].Y - e.Vertexes[-1].Y) > 1])
    return up.cut(Part.makeCylinder(M3_CLEAR / 2, ay1 - FRONT + 2, V(CORD[0], FRONT - 1, SCREW_Z), V(0, 1, 0))).removeSplitter()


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


def set_global(o, NS):
    """o.Shape := NS (global frame), o's Placement and appearance kept"""
    NS = NS.copy(); pl = NS.Placement; NS.Placement = FreeCAD.Placement(); NS.transformShape(pl.toMatrix(), True, False)
    P0 = FreeCAD.Placement(o.Placement); Cg = linkgeo.gplace(o).multiply(o.Placement.inverse())
    ap = list(o.ViewObject.ShapeAppearance) if FreeCAD.GuiUp and hasattr(o.ViewObject, "ShapeAppearance") else None
    NS.transformShape(Cg.multiply(P0).inverse().toMatrix(), True, False); NS.Placement = P0; o.Shape = NS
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
    p.check(os.path.exists(SWEEP + "/side2_all.npy"), f"input there: {SWEEP}/side2_all.npy")
    if p.errs: return p.finish([])
    pr = p.open(SRC); doc = pr.doc
    car = carriage_of(pr)
    cp = [o for o in pr.leaves if o.Label == COPY]
    lk = [o for o in pr.leaves if o.Label == LEFT_COPY]
    p.check(len(car) == 1 and len(cp) == 1 and cp[0].TypeId == "Part::Feature" and len(lk) == 1 and lk[0].TypeId == "App::Link",
            f"the carriage, {COPY} a Part, {LEFT_COPY} a link ({len(car)}, {len(cp)}, {len(lk)})")
    if p.errs: return p.finish([])
    car, cp = car[0], cp[0]
    p.check(linkgeo.link_target(lk[0]) is car, f"{LEFT_COPY} links the carriage")
    C90 = pr.shapes[car.Name]; K90 = pr.shapes[cp.Name]
    T = com(K90) - com(C90); Tm = C90.copy(); Tm.translate(T)
    p.check(abs(K90.Volume - C90.Volume) < 0.5 and max(abs(a - b) for a, b in zip(tb(tight(Tm)), tb(tight(K90)))) < 0.05,
            f"{COPY} is the carriage moved by T ({T.x:.3f}, {T.y:.3f}, {T.z:.3f})")
    main_, sup = sorted(C90.Solids, key=lambda s: -s.Volume)
    cbm = tight(main_); xl = cbm.XMin
    p.check(abs(xl + 272.2) < 0.01 and abs(cbm.ZMax - 455.65) < 1e-3,
            f"the carriage's left face X {xl:.3f} and top Z {cbm.ZMax:.3f} (lite-90's)")
    # the Maxwell pins the notches follow: open bores of the carriage along these lines, just inside the face
    for cx, cz, nm in PINS:
        c = V(cx, PIN_Y, cz)
        probe = [c + PIN_DIR * t for t in (0.5, 1.0, 1.5, 2.0)]
        p.check(not any(main_.isInside(q, 1e-4, True) for q in probe),
                f"Maxwell pin bore, {nm}: open along its line at {[(round(q.x, 2), round(q.z, 2)) for q in probe]}")
    if p.errs: return p.finish([])

    # ---- the holders
    low, lbore = lower_holder(xl, p)
    up = upper_standoff(xl)
    lb = tight(low)
    p.log(f"lower holder {ANGLE:g} deg: {low.Volume:.1f} mm3, X {lb.XMin:.2f}..{lb.XMax:.2f} Y {lb.YMin:.2f}..{lb.YMax:.2f} "
          f"Z {lb.ZMin:.2f}..{lb.ZMax:.2f}; bore exit axis Z {Z_EXIT:.2f}, {DEPTH / math.cos(TH):.1f} long")
    join = low.common(main_).Volume
    p.check(join > 5.0, f"the lower holder runs {EMBED} into the carriage ({join:.2f} mm3 of it inside material)")
    slab = box(xl, RISER[1], RISER[2], RISER[3], RISER_Z0, RISER_Z0 + EMBED)
    top = main_.common(slab).Volume
    p.check(top > 0.98 * slab.Volume,
            f"the riser stands on full material: the slab Z {RISER_Z0}..{RISER_Z0 + EMBED} under it is carriage ({top:.2f} of {slab.Volume:.2f} mm3)")
    for cx, cz, nm in PINS:
        v = pin_line(cx, cz, 2.5, 30).common(low.fuse(up)).Volume
        p.check(v < 1e-3, f"Maxwell pin, {nm}: its press-in line (Ø5, 30 mm out) free of the holders ({v:.4f} mm3)")
    car2 = refine(main_.fuse([low, up]), p, "carriage + holders")
    car2 = car2.Solids[0] if len(car2.Solids) == 1 else car2
    p.check(car2.isValid() and len(car2.Solids) == 1, f"carriage + holders: one valid solid ({len(car2.Solids)}), +{car2.Volume - main_.Volume:.1f} mm3")
    if p.errs: return p.finish([])
    zone = [box(LOW_X0 - 0.1, xl - 0.01, FRONT - 0.1, REAR + 0.1, lb.ZMin - 0.1, lb.ZMax + 0.1),
            box(ARM[0] - 0.1, ARM[1] + 0.1, FRONT - 0.1, ARM[2] + 0.1, cbm.ZMax + 0.01, ARM[4] + 0.1)]
    zb = [z.BoundBox for z in zone]
    def in_zone(e): return any(b.isInside(e.BoundBox) for b in zb)
    # inside corners: the upper standoff's concave edges along Y (as lite-90); the lower holder's join is tilted: tried, logged
    cand = [e for e in car2.Edges if e.Curve.TypeId == "Part::GeomLine" and abs(e.Vertexes[0].Y - e.Vertexes[-1].Y) > 3
            and abs(e.Vertexes[0].X - e.Vertexes[-1].X) < 1e-6 and abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) < 1e-6
            and ((abs(e.Vertexes[0].Z - cbm.ZMax) < 1e-3 and abs(e.Vertexes[0].X - RISER[1]) < 1e-3)
                 or (abs(e.Vertexes[0].Z - ARM[3]) < 1e-3 and abs(e.Vertexes[0].X - xl) < 1e-3))]
    lowj = [e for e in car2.Edges if e.Curve.TypeId == "Part::GeomLine" and e.Length > 3
            and all(abs(v.X - xl) < 1e-3 for v in e.Vertexes) and zb[0].isInside(e.BoundBox)
            and abs(abs((e.Vertexes[-1].Point - e.Vertexes[0].Point).normalize().dot(U)) - 1) < 1e-3]
    done = []
    for e in cand + lowj:
        try:
            t = car2.makeFillet(BLEND, [e])
            if t.isValid() and len(t.Solids) == 1 and t.Volume > car2.Volume: car2, done = t, done + [e]
        except Exception: pass
    p.log(f"inside corners blended R{BLEND}: {len([e for e in done if e in cand])} of {len(cand)} (upper), "
          f"{len([e for e in done if e in lowj])} of {len(lowj)} (lower holder's join along the bore)")
    p.check(len([e for e in done if e in cand]) >= 2, f"the upper standoff's inside corners blended ({len(done)})")
    excl = lambda c, a, r: not any(b.isInside(V(*c)) for b in zb) or abs(V(*a).normalize().dot(PIN_DIR)) > 0.99
    car2, rep = td.teardrop(car2, UP, exclude=excl, **TD)
    left = td.missing(car2, UP, exclude=excl, **TD)
    p.check(not left, f"the holders' bores: {[(r['kind'], r['action'], round(r['r'], 2)) for r in rep if r['action'] != 'excluded']}; "
            f"none that bridges is left without a point ({left})")
    m0 = axis(FRONT)
    def mouth(e):
        if e.BoundBox.XMax > CORD[0] + 0.01: return False
        return all(abs(abs((v.Point - m0).dot(N)) - OPEN / 2) < 0.02 for v in e.Vertexes)
    car2, info = printchamfer.chamfer(car2, UP, leave=lambda e: not in_zone(e) or mouth(e), **CH)
    failed = info.get("failed") or []
    p.log(f"print chamfers: top edges FreeCAD could not chamfer (cosmetic, logged): {[f for f in failed if f[0] == 'top']}")
    p.check(not [f for f in failed if f[0] != "top"] and car2.isValid() and len(car2.Solids) == 1,
            f"print chamfers on the holders: {info['bottom']} bed, {info['top']} top; skipped {len(info.get('skipped') or [])}, "
            f"bed edges failed {[f for f in failed if f[0] != 'top']}")
    # the lower clip as the test print: across the tilted bore at its middle (along N), at the opening and at the bore
    mid = axis(FRONT + DEPTH / 2)
    def span(x):
        """width (along N) of the empty gap that contains the bore's axis at X x"""
        q = lambda k: V(x, mid.y, mid.z) + N * (k / 100)
        if car2.isInside(q(0), 1e-4, True): return 0.0
        hi = next((k for k in range(1, 700) if car2.isInside(q(k), 1e-4, True)), 700)
        lo = next((k for k in range(1, 700) if car2.isInside(q(-k), 1e-4, True)), 700)
        return (hi + lo - 1) / 100
    gw, bw = span(LOW_X0 + 0.6), span(CORD[0])
    p.check(abs(gw - OPEN) < 0.05 and abs(bw - BORE) < 0.05,
            f"lower clip across its tilted bore: opening {gw:.2f} (test print {OPEN}), bore {bw:.2f} (Ø{BORE})")
    # print orientation: no new edge in mid air
    pp, p0 = print_pose(car2), print_pose(main_)
    h_new = floating.hanging_edges(pp, FRONT); h_old = floating.hanging_edges(p0, FRONT)
    key = lambda h: (round(h[0], 1), round(h[1], 1), round(h[2], 1))
    new = [h for h in h_new if key(h) not in {key(x) for x in h_old}]
    bridge = [h for h in new if xl - 0.1 <= h[0] <= RISER[1] + 0.1 and abs(h[2] - RISER[2]) < 0.6 and h[3] <= RISER_BRIDGE]
    p.log(f"the riser's underside bridge (known, print Z {RISER[2]}): {bridge}")
    rest = [h for h in new if h not in bridge]
    p.check(not rest, f"no new edge prints in mid air with the carriage on its front face ({rest[:5]}; upstream's own {len(h_old)})")
    CAR = Part.makeCompound([car2, sup])
    msh, (ld, ad), rpt, _ = clean_mesh(car2, os.path.join(TMP, "lite91_carriage.stl"))
    p.check(rpt["ok"], f"the printable carriage (main body): {report_text(rpt)} at {ld}/{ad}")

    # ---- the clip block
    blk, binfo, nlead = clip_block()
    p.check(blk.isValid() and len(blk.Solids) == 1 and nlead == 2 and not binfo.get("failed"),
            f"clip block: one valid solid {blk.Volume:.1f} mm3, chamfered ({binfo['bottom']} bed, {binfo['top']} top), mouth lead-in {nlead}")
    ov = blk.common(car2).Volume
    p.check(ov < 1e-3 and blk.distToShape(car2)[0] < 1e-3, f"the clip block sits on the arm's front face (overlap {ov:.4f} mm3, touching)")

    # ---- clearance, before writing
    newmat = car2.common(Part.makeCompound(zone))    # the holders' own material (car2 - main_ leaves slivers on old faces)
    p.log(f"new material in the holder zones: {newmat.Volume:.1f} mm3 in {len(newmat.Solids)} solids")
    reach = grow(newmat.BoundBox, 20); reach.add(grow(blk.BoundBox, 20))
    others = {o.Label + "#" + o.Name: pr.shapes[o.Name] for o in pr.leaves
              if o.Name != car.Name and o.Label != LEFT_COPY and pr.boxes[o.Name].intersect(reach)}
    for tag, sh in (("the holders", newmat), ("the clip block", blk)):
        r = p.min_distance(sh, others, f"{tag} at least {MIN_GAP} from every other part", MIN_GAP)
        p.log(f"  {tag}: closest {r.d:.2f}; under {MIN_GAP}: {r.near}")
    for tag, sh in (("holders", newmat), ("clip block", blk)):
        g, where, npt = sweep_gap(sh)
        p.check(g >= MIN_GAP, f"{tag}: {g:.2f} mm from the swept volume of everything that moves past ({npt} points; closest at {where})")
    if p.errs: return p.finish([])

    # ---- write
    before = {o.Name: o.Shape.BoundBox for o in pr.leaves}
    near = [o.Name for o in pr.leaves if o.Name not in (car.Name, cp.Name, lk[0].Name)]   # not the link: it IS the carriage
    def overlaps(shape):
        names = [n for n in near if pr.shapes[n].BoundBox.intersect(shape.BoundBox)]
        return dict(zip(names, p.volumes([(shape, pr.shapes[n]) for n in names])))
    v0 = {"car": overlaps(C90), "copy": overlaps(K90), "left": overlaps(pr.shapes[lk[0].Name])}
    set_global(car, CAR)
    K = CAR.copy(); K.translate(T); set_global(cp, K)
    grp = car.getParentGeoFeatureGroup()
    nb = doc.addObject("Part::Feature", "ClipBlock"); grp.addObject(nb)
    loc = blk.copy(); loc.transformShape(linkgeo.gplace(grp).inverse().toMatrix(), True, False); nb.Shape = loc; nb.Label = BLOCK
    if FreeCAD.GuiUp: nb.ViewObject.ShapeColor = (0.89, 0.4, 0.16)
    doc.recompute(); pr.refresh()
    G, K2, LK = pr.shapes[car.Name], pr.shapes[cp.Name], pr.shapes[lk[0].Name]
    p.check(abs(G.Volume - CAR.Volume) < 1e-3 and (com(G) - com(CAR)).Length < 1e-4, f"the gantry carriage holds the new shape ({G.Volume:.2f} mm3)")
    t1 = com(K2) - com(G)
    p.check((t1 - T).Length < 1e-3 and abs(K2.Volume - G.Volume) < 0.01, f"{COPY}: the new carriage at the same pickup offset ({(t1 - T).Length:.5f} off)")
    p.check(abs(sum(s.Volume for s in LK.Solids) - G.Volume) < 0.01, f"{LEFT_COPY} follows the carriage (link)")
    B2 = pr.shapes[nb.Name]
    p.check((B2.BoundBox.Center - blk.BoundBox.Center).Length < 1e-4, "the clip block where it was built")
    p.no_overlap([("clip block", B2)], pr, "the clip block overlaps nothing", exclude=(nb.Name,))
    worse = []
    for tag, sh in (("car", G), ("copy", K2), ("left", Part.makeCompound(LK.Solids))):
        for n, v in overlaps(sh).items():
            was = v0[tag].get(n, 0.0)
            lab = doc.getObject(n).Label
            if v > was + 0.01 and not (lab.startswith(CLIP) and v <= 5.0) and n != nb.Name: worse.append((tag, lab, round(v, 3), round(was, 3)))
    p.check(not worse, f"no new or worse overlap of the carriage or its dock copies ({worse[:6]})")
    moved_ = [doc.getObject(n).Label for n, b in before.items() if n not in (car.Name, cp.Name, lk[0].Name)
              and (doc.getObject(n) is None or not doc.getObject(n).Shape.BoundBox.isInside(b) or not b.isInside(doc.getObject(n).Shape.BoundBox))]
    p.check(not moved_, f"every other solid's box unchanged ({moved_[:5]})")

    # ---- out: printable STLs (dry run too)
    if not p.errs:
        stl_d = os.path.join(_REPO, "cad/derived", CAR_STL)
        m0_ = Mesh.Mesh(stl_d); sb = m0_.BoundBox
        cb = tight(C90)
        Ms = FreeCAD.Matrix(); (Ms.A11, Ms.A12, Ms.A13), (Ms.A21, Ms.A22, Ms.A23), (Ms.A31, Ms.A32, Ms.A33) = (1, 0, 0), (0, 0, 1), (0, -1, 0)
        Ms.A14, Ms.A24, Ms.A34 = cb.XMin, cb.YMin, cb.ZMax
        smp = [Ms.multiply(V(q.x - sb.XMin, q.y - sb.YMin, q.z - sb.ZMin)) for q in m0_.Points[::max(1, m0_.CountPoints // 40)]]
        dpt = max(C90.distToShape(Part.Vertex(q))[0] for q in smp)
        p.check(dpt < 0.05, f"the committed carriage STL is lite-90's carriage in lite-25's frame ({len(smp)} points within {dpt:.4f})")
        # the new carriage reaches further left than lite-25's frame origin: the frame stays lite-90's (cb), not re-zeroed
        back = xf(CAR, Ms.inverse()); back.translate(V(sb.XMin, sb.YMin, sb.ZMin))
        bmain = max(back.Solids, key=lambda s: s.Volume)
        mm, (ld, ad), rr, _ = clean_mesh(bmain, os.path.join(TMP, "lite91_carriage_stlframe.stl"))
        out = Mesh.Mesh(mm); out.addMesh(MeshPart.meshFromShape(Shape=min(back.Solids, key=lambda s: s.Volume), LinearDeflection=0.01, AngularDeflection=0.1))
        p.check(rr["ok"], f"printable carriage STL: {report_text(rr)} at {ld}/{ad}, + the breakaway support")
        if not p.errs:
            for fn in (stl_d, os.path.join(_REPO, "parts/printed/vt350", CAR_STL)):
                out.write(fn); p.log(f"wrote {os.path.relpath(fn, _REPO)} ({out.CountFacets} facets, {out.Volume:.1f} mm3)")
            os.makedirs(STL_OUT, exist_ok=True)
        if not p.errs:
            pb = blk.copy(); pb.translate(V(-pb.BoundBox.XMin, -pb.BoundBox.YMin, -pb.BoundBox.ZMin))
            fb = os.path.join(STL_OUT, "beacon_cord_clip_block.stl")
            MeshPart.meshFromShape(Shape=pb, LinearDeflection=0.02, AngularDeflection=0.2).write(fb)
            fl = floating.floating_starts(*floating.stl_triangles(fb), tol=0.01)
            p.check(not fl, f"clip block STL ({fb}): nothing starts in mid air ({fl})")
        if not p.errs:
            ref = tight(print_pose(main_))      # one frame for both: lite-90's tight box, the bed at the front face
            def starts(sh, fn):
                q = print_pose(sh); q.translate(V(-ref.XMin, -ref.YMin, -FRONT))
                MeshPart.meshFromShape(Shape=q, LinearDeflection=0.02, AngularDeflection=0.2).write(fn)
                return [(round(z, 2), tuple(round(c, 1) for c in r), n) for z, r, n in floating.floating_starts(*floating.stl_triangles(fn), tol=0.01)]
            fc = os.path.join(STL_OUT, "carriage_print_pose.stl")
            f1 = starts(car2, fc); f0 = starts(main_, os.path.join(TMP, "carriage_lite90_print_pose.stl"))
            p.log(f"lite-90's carriage in its print pose: regions that start in mid air (upstream's own): {f0}")
            onbed = [f for f in f1 if f[0] < 0.1]   # inside the first layer: printed on the bed (a fillet/chamfer junction)
            p.log(f"  starts under 0.1 mm above the bed (taken as on the bed): {onbed}")
            new_f = [f for f in f1 if f[0] >= 0.1 and not any(abs(f[0] - g[0]) < 0.05 and all(abs(a - b) < 0.2 for a, b in zip(f[1], g[1])) for g in f0)]
            p.check(not new_f, f"carriage in its print pose ({fc}): no new region starts in mid air ({new_f}; all {f1})")
    p.dump({"T": [round(T.x, 4), round(T.y, 4), round(T.z, 4)], "carriage_mm3": round(CAR.Volume, 2), "lite90_mm3": round(C90.Volume, 2),
            "holders_mm3": round(car2.Volume - main_.Volume, 2), "clip_block_mm3": round(blk.Volume, 2),
            "lower_holder": {"angle_deg": ANGLE, "top_z": Z_TOP, "depth": DEPTH, "exit_axis_z": round(Z_EXIT, 3)}})
    return p.finish([(doc, DST)])


litelib.Pass("lite91_cord_holders").run(main)
