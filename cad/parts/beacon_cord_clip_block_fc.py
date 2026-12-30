# The Beacon cord's upper clip block (vt350#357, #408), built as an editable history (paramdoc, owner 2026-12-04).
# A separate printed part: it sits on the front face of the carriage's upper arm (lite-91), M3 x 16 from behind through
# the arm into a CNC Kitchen M3x5x4 heat-set insert. The cord (Ø4.43) clips into a vertical Ø4.65 bore through a 3.6
# opening (the owner's test print, #408). Printed on its bottom face (model +Z up); the insert's hole lies flat in print,
# so it gets a point.
#   ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/beacon_cord_clip_block_fc.py
#   CLIP_BLOCK_FROM=<edited .FCStd> ...   rebuild from a hand-edited history (its sheet and sketches), then bake and check
# Out ($CLIP_BLOCK_OUT, default ~/Documents/VT350/parts/beacon-cord-clip-block): beacon_cord_clip_block.FCStd (the history +
# Baked_ClipBlock), .stl and .step as printed, -inplace.step in the printer's frame; the slice check's report.
# The history is the part's geometry; print preparation (the insert's point, print chamfers, the mouth's lead-in) is
# baked onto its result here and saved beside it, never in the tree (paramdoc.py).
# Checks: every sketch fully constrained and every feature recomputes; as built (not from an edited file) the baked part
# is lite-91's clip block (cad/passes/lite91_cord_holders.py clip_block(), copied below: a pass can't be imported);
# bore and opening widths; no bridge left without its point; nothing starts in mid air; the slice.
import FreeCAD, Part, MeshPart, math, os, subprocess, sys, time, traceback
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import preflight
import paramdoc as pd, printchamfer, floating
import teardrop as td
from meshcheck import clean_mesh, report_text

V = FreeCAD.Vector
OUT = os.environ.get("CLIP_BLOCK_OUT", os.path.expanduser("~/Documents/VT350/parts/beacon-cord-clip-block"))
FROM = os.environ.get("CLIP_BLOCK_FROM")
NAME = "beacon_cord_clip_block"
PROF = os.path.join(_REPO, "cad/data/print-profile.json")
CH = printchamfer.profile(PROF)
ORIGIN = V(-290.0, 234.5, 460.0)          # the block's corner in the printer's frame (lite-91): X -290, Y 234.5, Z 460
INS_FLANK, LEAD = 50.0, 0.5               # the insert hole's point (flank from horizontal), the mouth's lead-in chamfer
LICENSE, LICENSE_URL = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html"   # vt350's licence
PARAMS = {
    "BLK_X": (13.5, "block width (printer X)"),
    "BLK_Y": (16.725, "block depth, front to the arm's front face (printer Y)"),
    "BLK_Z": (10.0, "block height (printer Z)"),
    "CORNER_R": (3.0, "round on the front outer corner (cast style)"),
    "CORD_CX": (7.0, "cord bore centre from the outer side"),
    "CORD_CY": (5.0, "cord bore centre from the front"),
    "BORE_D": (4.65, "cord bore (cord Ø4.43, owner's calliper, + 0.22; #408 test print)"),
    "OPEN_W": (3.6, "pinch opening to the front (owner's pick of the #408 test print)"),
    "INS_D": (4.5, "heat-set insert hole (CNC Kitchen M3x5x4)"),
    "INS_L": (5.5, "insert hole depth from the back face"),
    "INS_Z": (4.5, "insert axis above the block's bottom (the arm's M3 at Z 464.5)"),
}
LOG = open(os.path.join(_REPO, "cad/data/logs", NAME + ".log"), "w"); T0 = time.time(); ERR = []
def say(*a): LOG.write(f"[{time.time() - T0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); LOG.flush()
def check(ok, msg):
    say(("ok   " if ok else "FAIL ") + msg)
    if not ok: ERR.append(msg)
def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def build(doc):
    """the history: Params sheet, body ClipBlock (placed at ORIGIN), its sketches and features"""
    P = pd.params(doc, PARAMS)
    body = doc.addObject("PartDesign::Body", "ClipBlock")
    body.Placement = FreeCAD.Placement(ORIGIN, FreeCAD.Rotation())
    X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
    sk = pd.outline(body, "Outline", pd.frame(V(0, 0, 0), X, Y),
                    [((0, 0), P.CORNER_R), ((P.BLK_X, 0), None), ((P.BLK_X, P.BLK_Y), None), ((0, P.BLK_Y), None)])
    pd.pad(body, sk, P.BLK_Z, name="Block")
    bore = pd.circles(body, "CordBore", pd.frame(V(0, 0, 0), X, Y), [(P.CORD_CX, P.CORD_CY)], P.BORE_D / 2)
    pd.pocket(body, bore, name="Bore")
    op = pd.outline(body, "Opening", pd.frame(V(0, 0, 0), X, Y),
                    [((P.CORD_CX - P.OPEN_W / 2, -1), None), ((P.CORD_CX + P.OPEN_W / 2, -1), None),
                     ((P.CORD_CX + P.OPEN_W / 2, P.CORD_CY), None), ((P.CORD_CX - P.OPEN_W / 2, P.CORD_CY), None)])
    pd.pocket(body, op, name="Pinch")
    # the insert hole: a sketch on the back face (its normal -Y, into the block), pocketed INS_L deep
    ins = pd.circles(body, "InsertHole", pd.frame(V(0, P.BLK_Y.value, 0), X, Z), [(P.CORD_CX, P.INS_Z)], P.INS_D / 2)
    ins.setExpression("Placement.Base.y", "Params.BLK_Y")
    pd.pocket(body, ins, depth=P.INS_L, reversed=True, name="Insert")
    doc.recompute()
    return body


def check_history(body):
    sk = [o for o in body.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
    check(not bad, f"history: every sketch fully constrained, no conflicts ({bad or len(sk)})")
    broken = [o.Label for o in body.Group if "Invalid" in o.State or "Error" in o.State]
    check(not broken, f"history: every feature recomputes ({broken or len(body.Group)} objects)")


def values(doc):
    sh = doc.getObject("Params")
    return {k: float(sh.get(k)) for k in PARAMS}


def bake(shape, p):
    """print preparation on the history's result (printer frame): the insert hole's point, print chamfers (not on the
    mouth), a lead-in on the mouth's two vertical edges"""
    b = shape.copy(); b.translate(-ORIGIN)
    cx, cy = p["CORD_CX"], p["CORD_CY"]
    c0, ax = V(cx, p["BLK_Y"] - p["INS_L"], p["INS_Z"]), V(0, 1, 0)
    r = p["INS_D"] / 2
    b = b.cut(td.point(c0, ax, V(0, 0, 1), r, p["INS_L"] + 0.01, r * (1 / math.cos(math.radians(INS_FLANK)) - 1))).removeSplitter()
    ow = p["OPEN_W"]
    mouth = lambda e: all(abs(v.X - cx) <= ow / 2 + 0.01 and v.Y <= cy + 0.01 for v in e.Vertexes)
    b, info = printchamfer.chamfer(b, V(0, 0, 1), leave=mouth, **CH)
    lead = [e for e in b.Edges if abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) > 1 and e.Curve.TypeId == "Part::GeomLine"
            and abs(e.Vertexes[0].Y) < 1e-6 and abs(abs(e.Vertexes[0].X - cx) - ow / 2) < 1e-3]
    b = b.makeChamfer(LEAD, lead)
    b.translate(ORIGIN)
    return b, info, len(lead)


def lite91_block(prep=True):
    """lite-91's clip block, as cad/passes/lite91_cord_holders.py clip_block() builds it (copied; keep in step); with
    prep False, its geometry before print preparation (no point, chamfers or lead-in)"""
    BORE, OPEN, INS_D, INS_L, FRONT = 4.65, 3.6, 4.5, 5.5, 251.225
    b = box(0, 13.5, 0, FRONT - 234.5, 0, 10)
    b = b.makeFillet(3.0, [e for e in b.Edges if all(abs(v.X) < 1e-6 and abs(v.Y) < 1e-6 for v in e.Vertexes)])
    cx, cy = 7.0, 5.0
    b = b.cut(Part.makeCylinder(BORE / 2, 13, V(cx, cy, -1), V(0, 0, 1))).cut(box(cx - OPEN / 2, cx + OPEN / 2, -1, cy, -1, 12))
    c0, ax = V(cx, FRONT - 234.5 - INS_L, 4.5), V(0, 1, 0)
    if not prep:
        b = b.cut(Part.makeCylinder(INS_D / 2, INS_L + 0.01, c0, ax)).removeSplitter(); b.translate(ORIGIN); return b
    b = b.cut(Part.makeCylinder(INS_D / 2, INS_L + 0.01, c0, ax).fuse(
        td.point(c0, ax, V(0, 0, 1), INS_D / 2, INS_L + 0.01, INS_D / 2 * (1 / math.cos(math.radians(INS_FLANK)) - 1))))
    b = b.removeSplitter()
    mouth = lambda e: all(abs(v.X - cx) <= OPEN / 2 + 0.01 and v.Y <= cy + 0.01 for v in e.Vertexes)
    b, _ = printchamfer.chamfer(b, V(0, 0, 1), leave=mouth, **CH)
    lead = [e for e in b.Edges if abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) > 1 and e.Curve.TypeId == "Part::GeomLine"
            and abs(e.Vertexes[0].Y) < 1e-6 and abs(abs(e.Vertexes[0].X - cx) - OPEN / 2) < 1e-3]
    b = b.makeChamfer(0.5, lead)
    b.translate(ORIGIN)
    return b


try:
    os.makedirs(OUT, exist_ok=True)
    if FROM:
        doc = FreeCAD.openDocument(FROM)
        body = doc.getObject("ClipBlock")
        for o in [o for o in doc.Objects if o.Name.startswith("Baked_")]: doc.removeObject(o.Name)
        doc.recompute()
        say(f"history from {FROM} (edited by hand), recomputed")
    else:
        doc = FreeCAD.newDocument(NAME)
        body = build(doc)
    p = values(doc)
    say("params:", p)
    check_history(body)
    hs = body.Shape
    raw = (p["BLK_X"] * p["BLK_Y"] * p["BLK_Z"] - (4 - math.pi) * p["CORNER_R"] ** 2 * p["BLK_Z"]
           - math.pi * (p["BORE_D"] / 2) ** 2 * p["BLK_Z"] - math.pi * (p["INS_D"] / 2) ** 2 * p["INS_L"])
    check(hs.isValid() and len(hs.Solids) == 1, f"history: one valid solid, {hs.Volume:.2f} mm3")
    check(raw - 150 < hs.Volume < raw,
          f"history: volume {hs.Volume:.1f} under the block less its round, bore and insert hole ({raw:.1f}), by the opening")
    ins_in = hs.isInside(ORIGIN + V(p["CORD_CX"], p["BLK_Y"] - p["INS_L"] / 2, p["INS_Z"]), 1e-4, True)
    check(not ins_in, "history: the insert hole is cut into the block from its back face (not outward)")
    baked, info, nlead = bake(hs, p)
    check(baked.isValid() and len(baked.Solids) == 1 and nlead == 2 and not info.get("failed"),
          f"baked: one valid solid {baked.Volume:.2f} mm3; chamfers {info['bottom']} bed, {info['top']} top; mouth lead-in {nlead}")
    if not FROM:
        ref = lite91_block(prep=False)
        dv = hs.cut(ref).Volume + ref.cut(hs).Volume
        check(dv < 0.01 and abs(hs.Volume - ref.Volume) < 0.01,
              f"as built, the history is lite-91's clip block before print preparation (volumes {hs.Volume:.3f} / {ref.Volume:.3f}, "
              f"symmetric difference {dv:.4f} mm3)")
        rb = lite91_block()
        say(f"  baked vs lite-91's baked block: {baked.Volume:.3f} / {rb.Volume:.3f} mm3; top chamfers reduced here "
            f"(a 1.0 that OCC refused on this topology, cut a layer or two less): {info.get('reduced')}")
    # widths across the bore at its mid height, along X
    o = ORIGIN + V(0, p["CORD_CY"], p["BLK_Z"] / 2)
    def gap(y):
        xs = [k / 100 for k in range(0, int(p["BLK_X"] * 100) + 1) if not baked.isInside(o + V(k / 100, y, 0), 1e-4, True)]
        xs = [x for x in xs if abs(x - p["CORD_CX"]) < 4]
        return max(xs) - min(xs) + 0.01 if xs else 0.0
    check(abs(gap(0) - p["BORE_D"]) < 0.05 and abs(gap(-p["CORD_CY"] + 1.5) - p["OPEN_W"]) < 0.05,
          f"bore {gap(0):.2f} (Ø{p['BORE_D']}), opening {gap(-p['CORD_CY'] + 1.5):.2f} ({p['OPEN_W']})")
    TD = td.profile(PROF)
    left = td.missing(baked, V(0, 0, 1), **TD)
    check(not left, f"every bore that bridges in print has its point ({left})")
    # print orientation: model +Z up, as the block sits; its bottom on the bed
    pr = baked.copy(); pr.translate(V(-pr.BoundBox.XMin, -pr.BoundBox.YMin, -pr.BoundBox.ZMin))
    stl = os.path.join(OUT, NAME + ".stl")
    msh, (ld, ad), rpt, _ = clean_mesh(pr, stl)
    check(rpt["ok"], f"STL {stl}: {report_text(rpt)} at {ld}/{ad}")
    fl = floating.floating_starts(*floating.stl_triangles(stl), tol=0.01)
    check(not fl, f"nothing starts in mid air ({fl})")
    hang = floating.hanging_edges(pr, 0.0)
    check(not hang, f"no edge prints in mid air ({hang[:5]})")
    pr.exportStep(os.path.join(OUT, NAME + ".step")); baked.exportStep(os.path.join(OUT, NAME + "-inplace.step"))
    bo = doc.addObject("Part::Feature", "Baked_ClipBlock"); bo.Shape = baked
    bo.Label = "Baked_ClipBlock (print preparation on the history: insert point, print chamfers, mouth lead-in)"
    doc.License, doc.LicenseURL, doc.CreatedBy = LICENSE, LICENSE_URL, "dvystrcil"
    if FROM:
        doc.save(); fc = FROM
    else:
        fc = os.path.join(OUT, NAME + ".FCStd"); doc.saveAs(fc)
    import zipfile
    xml = zipfile.ZipFile(fc).read("Document.xml").decode()
    check(f'<String value="{LICENSE}"/>' in xml, f"{fc}: saved with License {LICENSE}")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "APPDIR", "APPIMAGE", "LD_"))}
    sl = subprocess.run(["/usr/bin/python3", os.path.join(_REPO, "platform/parts/slice-check.py"), stl,
                         "--out", os.path.join(OUT, "slice"), "--max-bridge", "5"], capture_output=True, text=True, timeout=900, env=env)
    say("slice-check:", (sl.stdout + sl.stderr).strip().replace("\n", " | ")[-900:])
    check(sl.returncode == 0, f"slice check rc {sl.returncode}")
except Exception:
    say("ERROR", traceback.format_exc()); ERR.append("exception")
say("OK" if not ERR else f"FAILED: {len(ERR)} problems")
LOG.close()
os._exit(0)
