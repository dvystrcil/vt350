# SPDX-License-Identifier: GPL-3.0-or-later
# The pair hanger (slots 3+4) of lite-91 with teardrop points on its ten bridging bores: a proposal, not a model change.
# The plates' fixes are in dock_print_fixes.py (mesh booleans: OCC's lost cuts and returned null shapes on these solids).
#   VT350_REPO=$PWD heavy-run.sh $APP freecadcmd $PWD/cad/studies/dock_print_fixes_fc.py
# Reads the breps of cad/studies/dock_extract_fc.py; writes hanger-fixed.stl/.step to ~/Documents/VT350/prints/dock-print-fixes/.
import FreeCAD, Part, os, sys, traceback
REPO = os.environ.get("VT350_REPO") or os.getcwd(); sys.path.insert(0, os.path.join(REPO, "platform/freecad"))
import floating, teardrop as td
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector; W = "hanger"
SRC = os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review"))
OUT = os.environ.get("DOCK_FIX_OUT", os.path.expanduser("~/Documents/VT350/prints/dock-print-fixes")); os.makedirs(OUT, exist_ok=True)
PARTS = {"hanger": ("DockBracket004", None, 0)}
LOG = open(os.path.join(REPO, f"cad/data/logs/dock_print_fixes_{W}.log"), "w"); ERR = []
def say(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()
def check(ok, m):
    say(("ok   " if ok else "FAIL ") + m)
    if not ok: ERR.append(m)
def load(n): s = Part.Shape(); s.importBrep(os.path.join(SRC, "breps", n + ".brep")); return s


def hanger():
    S = load(PARTS[W][0]); up = V(0, 1, 0); pr = td.profile(os.path.join(REPO, "cad/data/print-profile.json"))
    check(len(td.missing(S, up, **pr)) == 10, "today: 10 bores bridge without a point"); N, rep = td.teardrop(S, up, **pr); N = N.removeSplitter()
    m = td.missing(N, up, **pr); check(not m and N.isValid() and len(N.Solids) == 1, f"fixed: every bridging bore has its point ({m}), one valid solid"); return S, N, up


def export(s, up, n):
    q = s.copy(); q.Placement = FreeCAD.Placement(V(), FreeCAD.Rotation(up, V(0, 0, 1))).multiply(q.Placement); b = q.optimalBoundingBox(False, False); q.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    f = os.path.join(OUT, n + ".stl"); _, _, rpt, _ = clean_mesh(q, f); check(rpt["ok"], f"{n}.stl: {report_text(rpt)}")
    if n.endswith("fixed"):
        q.exportStep(os.path.join(OUT, n + ".step")); fl = floating.floating_starts(*floating.stl_triangles(f), tol=0.01); check(not fl, f"{n}: nothing starts in mid air ({fl[:3]})")


try:
    S, N, up = hanger()
    export(S, up, W + "-now"); export(N, up, W + "-fixed"); N.exportBrep(os.path.join(OUT, W + "-fixed.brep"))
except Exception: say("ERROR", traceback.format_exc()); ERR.append("x")
say(f"dock print fixes {W}: " + ("OK" if not ERR else f"FAILED: {len(ERR)} problems") ); LOG.close(); os._exit(1 if ERR else 0)
