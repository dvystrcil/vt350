# Z-slices (0.5 mm) of every hard obstacle around the carriage, in the carriage's frame, for a voxel path search:
# hard = rail block, rail, beam, belts, magnets, Beacon, the carried slot-3 head (no dock parts), and the gantry's left
# end as the carriage sees it at the far left (nozzle X -416: fixed parts moved +171 in X). The carriage apart.
import os, sys, FreeCAD, Part, json, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "platform", "freecad"))
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector; S = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
BOX = Part.makeBox(85, 40, 74, V(-298, 240, 403))
groups = {"hard": [], "carriage": []}
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
for s, l in zip(loc.childShapes(), J["labels"]):
    groups["carriage" if l == "COMPOUND" else "hard"].append(s)
bea = Part.Shape(); bea.read(S + "/beacon.brep"); groups["hard"] += list(bea.Solids)
T = V(3.42, 277.72, -0.315)
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    s = s.copy(); s.translate(T)
    if s.BoundBox.intersect(BOX.BoundBox): groups["hard"].append(s)
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-89.FCStd"))
XB = FreeCAD.BoundBox(-490, 225, 380, -380, 300, 520)
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True): continue
    try: s = gshape(o)
    except Exception: continue
    if s.isNull() or not s.BoundBox.intersect(XB): continue
    if o.Label.startswith(("GT2", "Carbonara", "MGN12-400", "COMPOUND", "MGN_12_H", "MadMax magnet", "Beacon")): continue
    s = s.copy(); s.translate(V(171.0, 0, 0))
    if s.BoundBox.intersect(BOX.BoundBox): groups["hard"].append(s)
R = {}
nbad = [0]
for g, shapes in groups.items():
    cut = []
    for s in shapes:
        ok = False
        try:
            if s.isValid():
                c = s.common(BOX); ok = True
                if not c.isNull() and c.Volume > 1e-4: cut += list(c.Solids) or [c]
        except Exception: ok = False
        if not ok: cut += list(s.Solids) or [s]; nbad[0] += 1
    R[g] = {}
    for k in range(0, 148):
        z = 403.25 + 0.5 * k; out = []
        for so in cut:
            if not (so.BoundBox.ZMin < z < so.BoundBox.ZMax): continue
            try: ws = so.slice(V(0, 0, 1), z)
            except Exception: continue
            for w in ws:
                pts = [[round(p.x, 3), round(p.y, 3)] for p in w.discretize(Deflection=0.03)]
                if len(pts) > 2: out.append(pts)
        R[g][f"{z:.2f}"] = out
    print("VOX", g, len(cut), "unclipped", nbad[0])
json.dump(R, open(S + "/vox.json", "w")); print("VOX done")
