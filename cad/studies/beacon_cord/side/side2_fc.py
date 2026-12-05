# vt350#54: free space beside the carriage's left side (carriage frame), Z-sliced, per pose:
#   carried  = the carried slot-3 head (model pose)
#   xend     = gantry left end at the far-left stop (fixed parts +171 in X)
#   pick_k   = everything at the dock row, seen from the carriage at slot k's pickup (and +-5 detach)
import os, sys, json, FreeCAD, Part
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "platform", "freecad"))
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector; OUT = os.path.expanduser("~/.cache/vt350/beacon_cord")
REG = FreeCAD.BoundBox(-335, 205, 393, -262, 395, 482)
RB = Part.makeBox(REG.XLength, REG.YLength, REG.ZLength, V(REG.XMin, REG.YMin, REG.ZMin))
d = FreeCAD.openDocument("/home/dan/Documents/VT350/vt350-lite-89.FCStd")
SLOTS = [-409.7, -324.54, -248.42, -156.42, -80.3]
allp = []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try: s = gshape(o)
    except Exception: continue
    if s.isNull(): continue
    allp.append((o.Label, s))
print("SIDE parts", len(allp))
poses = {}
# carried head: slot-3 docked head moved by T
T = V(3.42, 277.72, -0.315)
hd = Part.Shape(); hd.read(OUT + "/head3.brep"); H = json.load(open(OUT + "/head3.json"))
poses["carried"] = [(l, s.copy().translate(T) or s) for s, l in zip(hd.childShapes(), H["labels"]) if not any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger"))]
poses["carried"] = []
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    c = s.copy(); c.translate(T); poses["carried"].append((l, c))
EX = ("GT2", "Carbonara", "MGN12-400", "COMPOUND", "MGN_12_H", "MadMax magnet", "Beacon")
poses["xend"] = []
for l, s in allp:
    if l.startswith(EX): continue
    b = s.BoundBox
    if b.XMin > -380 or b.YMin > 300 or b.YMax < 200: continue
    c = s.copy(); c.translate(V(171, 0, 0)); poses["xend"].append((l, c))
front = [(l, s) for l, s in allp if s.BoundBox.YMax < 80 and s.BoundBox.ZMax > 300 and not l.startswith(EX)]
print("SIDE front parts", len(front))
DET = {1: 1, 2: 1, 3: -1, 4: 1, 5: -1}
for k, xk in enumerate(SLOTS):
    for dd in range(0, 6):
        det = dd * DET[k + 1]
        sh = V(-245.0 - xk - det, 277.72, -0.315)
        lst = []
        for l, s in front:
            b = s.BoundBox
            if not FreeCAD.BoundBox(b.XMin + sh.x, b.YMin + sh.y, b.ZMin + sh.z, b.XMax + sh.x, b.YMax + sh.y, b.ZMax + sh.z).intersect(REG): continue
            c = s.copy(); c.translate(sh); lst.append((l, c))
        poses[f"pick{k+1}_d{det:+d}"] = lst
for kk in ("carried", "xend"): poses.pop(kk, None)
import MeshPart
LOG = open(OUT + "/side2_log.txt", "w")
for name, lst in poses.items():
    dd = OUT + "/side2/" + name; os.makedirs(dd, exist_ok=True); n = 0
    for l, s in lst:
        try:
            if not s.BoundBox.intersect(REG): continue
            c = s.common(RB)
            if c.isNull() or c.Volume < 1e-3: continue
        except Exception:
            c = s
        m = MeshPart.meshFromShape(Shape=c, LinearDeflection=0.05, AngularDeflection=0.3)
        m.write(f"{dd}/{n:04d}.stl"); n += 1
    LOG.write(f"SIDE pose {name} {n}\n"); LOG.flush()
LOG.write("SIDE done\n"); LOG.close()
