# vt350#54/#357: the gantry's left end, per 5 mm Z band: the rightmost X of fixed parts in Y 246..266 (where a cord at
# the carriage's side would run). It spans Z 420..460 only, so a cord may leave the carriage's X envelope below or above.
# the gantry's left end: for each Z band, the rightmost X of fixed material in Y 246..266 (where the cord would run)
import FreeCAD, Part, os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "platform", "freecad"))
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-89.FCStd"))
BOX = FreeCAD.BoundBox(-490, 240, 380, -400, 272, 600)
fixed = []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try: s = gshape(o)
    except Exception: continue
    if s.isNull() or not s.BoundBox.intersect(BOX): continue
    if o.Label.startswith(("GT2", "Carbonara", "MGN12-400")): continue      # belts/beam/rail ride along (beam, rail: fixed but in Y>265)
    fixed.append((o.Label, s))
print("XPROF parts", [l for l, s in fixed])
for z in range(400, 600, 5):
    best = (-999, "")
    for l, s in fixed:
        c = s.common(Part.makeBox(90, 26, 5, V(-490, 246, z)))
        if c.isNull() or c.Volume < 1e-3: continue
        if c.BoundBox.XMax > best[0]: best = (round(c.BoundBox.XMax, 2), l[:40])
    print("XPROF", z, z + 5, best)
