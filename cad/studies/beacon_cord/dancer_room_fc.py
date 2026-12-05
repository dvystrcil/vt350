# vt350#54: what occupies the rear left corner, where a third (Beacon) dancer stack would stand: X -482..-390,
# Y 420..520, full height. Prints every part that reaches into it, with its box.
import FreeCAD, Part, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "platform", "freecad"))
from linkgeo import gshape, is_leaf
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-89.FCStd"))
BOX = FreeCAD.BoundBox(-482, 420, -10, -390, 520, 700)
V = FreeCAD.Vector
cut = Part.makeBox(BOX.XLength, BOX.YLength, BOX.ZLength, V(BOX.XMin, BOX.YMin, BOX.ZMin))
rows = []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try: s = gshape(o)
    except Exception: continue
    if s.isNull() or not s.BoundBox.intersect(BOX): continue
    try: c = s.common(cut)
    except Exception: continue
    if c.isNull() or c.Volume < 1e-2: continue
    b = c.BoundBox
    rows.append((o.Label, round(c.Volume), [round(x, 1) for x in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)]))
for l, v, b in sorted(rows, key=lambda r: r[2][4]): print(f"ROOM {l[:78]:<78} {v:8d} X {b[0]}..{b[1]} Y {b[2]}..{b[3]} Z {b[4]}..{b[5]}")
