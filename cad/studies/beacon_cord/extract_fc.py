# vt350#54: cut the parts around the Beacon's connector out of the model, once, so the route studies run without it.
# Writes <out>/local.brep (one compound) + local.json (label per solid, in the same order) and the Beacon's own solids.
#   VT350_MODEL=<lite-N> BEACON_CORD_OUT=<dir> $APP freecadcmd $PWD/cad/studies/beacon_cord/extract_fc.py
import FreeCAD, Part, os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, os.path.join(HERE, "../../../platform/freecad"))
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
OUT = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
os.makedirs(OUT, exist_ok=True)
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-89.FCStd"))
BOX = FreeCAD.BoundBox(-320, 215, 380, -170, 320, 520)
sols, labs, info = [], [], []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try:
        # cheap reject on the link's own bbox before the global shape
        s = gshape(o)
    except Exception:
        continue
    if s.isNull() or not s.BoundBox.intersect(BOX): continue
    c = s.common(Part.makeBox(BOX.XLength, BOX.YLength, BOX.ZLength, V(BOX.XMin, BOX.YMin, BOX.ZMin)))
    if c.isNull() or c.Volume < 1e-3: continue
    sols.append(c); labs.append(o.Label)
    b = s.BoundBox
    info.append([o.Label, round(c.Volume, 2), [round(x, 2) for x in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)]])
Part.makeCompound(sols).exportBrep(OUT + "/local.brep")
bea = [o for o in d.Objects if is_leaf(o) and o.Label.startswith("Beacon RevH")][0]
bs = gshape(bea); bs.exportBrep(OUT + "/beacon.brep")
binfo = [[round(x, 3) for x in (so.Volume, so.BoundBox.XMin, so.BoundBox.XMax, so.BoundBox.YMin, so.BoundBox.YMax, so.BoundBox.ZMin, so.BoundBox.ZMax)] for so in bs.Solids]
json.dump({"labels": labs, "info": info, "beacon_solids": binfo}, open(OUT + "/local.json", "w"), indent=1)
print("extract: done", len(sols))
