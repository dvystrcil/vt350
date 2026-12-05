# vt350#54: the docked head in slot 3, to place a carried head on the carriage (by its magnets) for the cord's room.
import FreeCAD, Part, os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "platform", "freecad"))
from linkgeo import gshape, is_leaf
OUT = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-89.FCStd"))
BOX = FreeCAD.BoundBox(-300, -140, 300, -195, 60, 620)
rows, sols, labs = [], [], []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try: s = gshape(o)
    except Exception: continue
    if s.isNull(): continue
    b = s.BoundBox
    if not BOX.isInside(b): continue
    rows.append([o.Label, [round(x, 2) for x in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)]])
    sols.append(s); labs.append(o.Label)
Part.makeCompound(sols).exportBrep(OUT + "/head3.brep")
json.dump({"labels": labs, "rows": rows}, open(OUT + "/head3.json", "w"), indent=1)
for l, b in sorted(rows): print(f"{l[:80]:<80} {b}")
