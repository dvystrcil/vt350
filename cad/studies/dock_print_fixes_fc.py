# SPDX-License-Identifier: GPL-3.0-or-later
# The pair hanger (slots 3+4) of lite-91 for the proposed docks: four pair screws where there were eight (the
# other holes filled), relief at the inside corner on the bar, and a point on every bore that bridges. A proposal, not a model change.
# The plates' fixes are in dock_print_fixes.py (mesh booleans: OCC's lost cuts and returned null shapes on these solids).
#   VT350_REPO=$PWD heavy-run.sh $APP freecadcmd $PWD/cad/studies/dock_print_fixes_fc.py
# Reads the breps of cad/studies/dock_extract_fc.py; writes hanger-fixed.stl/.step to ~/Documents/VT350/prints/dock-print-fixes/.
import FreeCAD, Part, os, sys, traceback
REPO = os.environ.get("VT350_REPO") or os.getcwd(); sys.path.insert(0, os.path.join(REPO, "platform/freecad"))
import builtin_support as bs, floating, paramdoc as pd, teardrop as td
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector; W = "hanger"
SRC = os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review"))
OUT = os.environ.get("DOCK_FIX_OUT", os.path.expanduser("~/Documents/VT350/prints/dock-print-fixes")); os.makedirs(OUT, exist_ok=True)
SCREWS = [(y, z) for z in (469.3, 391.3) for y in (-72.936, -64.586)]      # as cad/parts/dock_plates_fc.py's PairScrews
RELIEF_RAD, RELIEF_CUT, BAR_Y, BAR_TOP = 1.0, 0.5, -95.53, 499.3
PARTS = {"hanger": ("DockBracket004", None, 0)}
LOG = open(os.path.join(REPO, f"cad/data/logs/dock_print_fixes_{W}.log"), "w"); ERR = []
def say(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()
def check(ok, m):
    say(("ok   " if ok else "FAIL ") + m)
    if not ok: ERR.append(m)
def load(n): s = Part.Shape(); s.importBrep(os.path.join(SRC, "breps", n + ".brep")); return s


def hanger():
    S = load(PARTS[W][0]); up = V(0, 1, 0); pr = td.profile(os.path.join(REPO, "cad/data/print-profile.json"))
    check(len(td.missing(S, up, **pr)) == 10, "today: 10 bores bridge without a point"); cy = lambda r, x, y, z, l: Part.makeCylinder(r, l, V(x, y, z), V(1, 0, 0))
    old = [(f.Surface.Center.y, f.Surface.Center.z, f.BoundBox.XMin, f.BoundBox.XMax) for f in S.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 1.7) < 0.01 and abs(f.Surface.Axis.x) > 0.999]
    check(len(old) == 8, f"today: {len(old)} M3 holes through the tongue"); q = S
    for y, z, a, b in old: q = q.fuse(cy(1.72, a, y, z, b - a))
    for y, z in SCREWS: q = q.cut(cy(1.7, old[0][2] - 1, y, z, old[0][3] - old[0][2] + 2))
    c = RELIEF_RAD - RELIEF_CUT; q = q.cut(cy(RELIEF_RAD, S.BoundBox.XMin - 1, BAR_Y + c, BAR_TOP - c, S.BoundBox.XLength + 2)).removeSplitter()
    n = len([f for f in q.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 1.7) < 0.01 and abs(f.Surface.Axis.x) > 0.999])
    probe = Part.makeBox(30, 0.2, 0.2, V(S.BoundBox.Center.x - 15, BAR_Y - 0.35, BAR_TOP - 0.45)); check(n == 4 and probe.common(q).Volume < 1e-3 < probe.common(S).Volume, f"four M3 holes ({n}); the corner on the bar is relieved past the bar's front face")
    N, rep = td.teardrop(q, up, **pr); N = N.removeSplitter()
    m = td.missing(N, up, **pr); check(not m and N.isValid() and len(N.Solids) == 1, f"fixed: every bridging bore has its point ({m}), one valid solid"); return S, N, up


def export(s, up, n):
    q = s.copy(); q.Placement = FreeCAD.Placement(V(), FreeCAD.Rotation(up, V(0, 0, 1))).multiply(q.Placement); b = q.optimalBoundingBox(False, False); q.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    f = os.path.join(OUT, n + ".stl"); _, _, rpt, _ = clean_mesh(q, f); check(rpt["ok"], f"{n}.stl: {report_text(rpt)}")
    if n.endswith("fixed"):
        q.exportStep(os.path.join(OUT, n + ".step")); fl = floating.floating_starts(*floating.stl_triangles(f), tol=0.01); check(not fl, f"{n}: nothing starts in mid air ({fl[:3]})")


try:
    S, N, up = hanger()
    # built-in supports: a tube in each front M5 recess, under its floor (platform/freecad/builtin_support.py)
    PRINT = FreeCAD.Placement(V(0, 0, -N.BoundBox.YMin), FreeCAD.Rotation(up, V(0, 0, 1))); H = N.copy(); H.Placement = PRINT.multiply(H.Placement)
    cb = sorted({(round(f.Surface.Center.x, 3), round(f.Surface.Center.y, 3)) for f in H.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 4.75) < 0.01 and abs(f.Surface.Axis.z) > 0.999})
    pf = bs.profile(os.path.join(REPO, "cad/data/print-profile.json")); d = FreeCAD.newDocument("hanger_supports"); P = pd.params(d, {**bs.rows(pf), "RECESS": (5.2, "M5 head recess depth"), "SUP_DIA": 8.0})
    sup = [bs.support(d, P, f"M5_{'AB'[i]}", "tube", x, y, under=P.RECESS, w=P.SUP_DIA, foot=0.25) for i, (x, y) in enumerate(cb)]; d.recompute()
    q = bs.check(H, [o.Shape for o in sup], pf); check(len(sup) == 2 and not q, f"{len(sup)} built-in supports in the front M5 recesses: on the bed, one empty layer, they come out of the front ({q}); {bs.boxes(sup)}")
    d.saveAs(os.path.join(OUT, W + "-supports.FCStd")); back = PRINT.inverse(); sup = [o.Shape.copy() for o in sup]
    for t in sup: t.Placement = back.multiply(t.Placement)
    export(Part.makeCompound([N] + sup), up, W + "-print")
    export(S, up, W + "-now"); export(N, up, W + "-fixed"); N.exportBrep(os.path.join(OUT, W + "-fixed.brep"))
except Exception: say("ERROR", traceback.format_exc()); ERR.append("x")
say(f"dock print fixes {W}: " + ("OK" if not ERR else f"FAILED: {len(ERR)} problems") ); LOG.close(); os._exit(1 if ERR else 0)
