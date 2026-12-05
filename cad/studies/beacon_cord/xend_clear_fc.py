# vt350#54: does the cord's carriage-side path (beacon_cord/overlay.json, the front route: under the MGN block, out
# past the left wing, up in front of the belts at X -282, Y 252) clear the gantry's left end (VC9-JL* joint, idler
# stack, belts) when the carriage is at the far left (nozzle X -416) and at slot 1's pickup X (nozzle -409.70)?
# And the carriage itself, for comparison. Distances are surface to surface (the cord as a 5.1 mm tube).
import FreeCAD, Part, os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "platform", "freecad"))
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
SCR = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
path = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cord_path_front.json")))[0][1]
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-89.FCStd"))
BOX = FreeCAD.BoundBox(-490, 225, 380, -380, 300, 520)
fixed, carriage = [], []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try: s = gshape(o)
    except Exception: continue
    if s.isNull() or not s.BoundBox.intersect(BOX): continue
    fixed.append((o.Label, s))
loc = Part.Shape(); loc.read(SCR + "/local.brep"); J = json.load(open(SCR + "/local.json"))
carr = [s for s, l in zip(loc.childShapes(), J["labels"]) if l in ("COMPOUND", "MGN_12_H_CARRAGE v1")]
def tube(pts, dx):
    segs = []
    for a, b in zip(pts[:-1], pts[1:]):
        a = V(a[0] + dx, a[1], a[2]); b = V(b[0] + dx, b[1], b[2]); L = (b - a).Length
        if L < 1e-6: continue
        segs.append(Part.makeCylinder(2.55, L, a, b - a)); segs.append(Part.makeSphere(2.55, b))
    return Part.makeCompound(segs)
def worst(nozzle):
    t = tube(path, nozzle + 245.0); best = (99.0, "")
    for l, s in fixed:
        if not s.BoundBox.intersect(FreeCAD.BoundBox(t.BoundBox.XMin - 3, t.BoundBox.YMin - 3, t.BoundBox.ZMin - 3, t.BoundBox.XMax + 3, t.BoundBox.YMax + 3, t.BoundBox.ZMax + 3)): continue
        dd = s.distToShape(t)[0]
        if dd < best[0]: best = (dd, l)
    return best
lo, hi = -409.70, -386.0                                  # collides at lo, clear at hi
for _ in range(14):
    m = 0.5 * (lo + hi)
    if worst(m)[0] < 1.0: lo = m
    else: hi = m
print(f"XEND limit: the front route keeps >= 1 mm from the gantry's left end down to nozzle X {hi:.2f} (first part: {worst(lo)[1]}); printable reach is -416, slot 1 docks at -409.70")
for name, nozzle in ():
    dx = nozzle + 245.0
    t = tube(path, dx)
    rows = []
    for l, s in fixed:
        if l.startswith(("Carbonara", "MGN12-400")) and False: continue
        if not s.BoundBox.intersect(t.BoundBox.__class__(t.BoundBox.XMin - 6, t.BoundBox.YMin - 6, t.BoundBox.ZMin - 6, t.BoundBox.XMax + 6, t.BoundBox.YMax + 6, t.BoundBox.ZMax + 6)): continue
        dd = s.distToShape(t)[0]
        if dd < 6.0: rows.append((round(dd, 2), l))
    for c in carr:
        c2 = c.copy(); c2.translate(V(dx, 0, 0)); jl = c2.distToShape(t)[0]
        rows.append((round(jl, 2), "(carriage, moved with it)"))
    print(f"XEND {name} (nozzle X {nozzle}, clip X {-282 + dx:.1f}):", sorted(rows)[:8])
