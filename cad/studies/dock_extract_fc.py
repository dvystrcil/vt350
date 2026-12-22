# SPDX-License-Identifier: GPL-3.0-or-later
# Copies every part round the front dock bar out of a lite-N model, in the model frame, as one brep each plus index.json,
# so the dock studies (magnet side, wall maps, wiper, insert guide) load in seconds instead of opening the 47 MB model.
# Reads the model, never saves it.
#
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/studies/dock_extract_fc.py
#
# VT350_MODEL (default lite-91), DOCK_EXTRACT_OUT (default ~/Documents/VT350/cache/dock-review).
import json, os, sys, traceback
REPO = os.environ.get("VT350_REPO", os.getcwd())
sys.path.insert(0, os.path.join(REPO, "platform/freecad"))
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-91.FCStd"))
OUT = os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review"))
REGION = (-485, 0, -130, -20, 330, 560)      # x0 x1 y0 y1 z0 z1: the five docks, their parked heads and the bar
rc = 1
try:
    import FreeCAD, linkgeo, litelib
    os.makedirs(os.path.join(OUT, "breps"), exist_ok=True)
    doc = FreeCAD.openDocument(MODEL)
    par = linkgeo.group_parents(doc.Objects)
    box = FreeCAD.BoundBox(REGION[0], REGION[2], REGION[4], REGION[1], REGION[3], REGION[5])
    idx = []
    for o in doc.Objects:
        if not litelib.is_leaf(o): continue
        try: s = linkgeo.gshape(o)
        except Exception as e: print("SKIP", o.Name, o.Label, repr(e)[:80]); continue
        if s.isNull() or not s.BoundBox.intersect(box): continue
        s.exportBrep(os.path.join(OUT, "breps", o.Name + ".brep"))
        b = s.BoundBox
        idx.append(dict(name=o.Name, label=o.Label, path=linkgeo.group_path(o, par), solids=len(s.Solids), volume=round(s.Volume, 3),
                        bbox=[round(v, 3) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)]))
    json.dump(dict(model=os.path.basename(MODEL), parts=idx), open(os.path.join(OUT, "index.json"), "w"), indent=0)
    print(f"dock extract: OK {len(idx)} parts from {os.path.basename(MODEL)}", flush=True); rc = 0
except Exception:
    traceback.print_exc()
finally:
    sys.stdout.flush(); os._exit(rc)
