# vt350#54: sections around the connector WITH the slot-3 head carried (moved from its dock by the magnets' fit:
# +3.42, +277.72, -0.315; carried nozzle tip (-245.0, 225.26, 380.49) as carriage_clearance.log), so the cord's room
# beside the carriage is seen with the head on. Writes sections2.json for sections_svg.py.
import FreeCAD, Part, os, json
V = FreeCAD.Vector
OUT = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
T = V(3.42, 277.72, -0.315)
loc = Part.Shape(); loc.read(OUT + "/local.brep"); J = json.load(open(OUT + "/local.json"))
hd = Part.Shape(); hd.read(OUT + "/head3.brep"); H = json.load(open(OUT + "/head3.json"))
parts = list(zip(loc.childShapes(), J["labels"]))
skip = ("Dock", "slot 3+4 pair", "pair hanger")
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in skip): continue
    s = s.copy(); s.translate(T); parts.append((s, "head: " + l))
bea = Part.Shape(); bea.read(OUT + "/beacon.brep"); parts += [(s, "Beacon") for s in bea.Solids]
hb = FreeCAD.BoundBox()
for s, l in parts:
    if l.startswith("head: "): hb.add(s.BoundBox)
planes = {"x_m280": ("x", -280.0), "x_m290": ("x", -290.0), "y_262": ("y", 262.5), "z_418": ("z", 418.0), "z_440": ("z", 440.0), "z_470": ("z", 470.0), "z_500": ("z", 500.0), "z_540": ("z", 540.0)}
R = {"head_box": [hb.XMin, hb.XMax, hb.YMin, hb.YMax, hb.ZMin, hb.ZMax], "planes": {k: list(v) for k, v in planes.items()}, "sec": {}}
for k, (ax, val) in planes.items():
    n = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[ax]
    out = []
    for s, l in parts:
        for so in (s.Solids or [s]):
            try: ws = so.slice(n, val)
            except Exception: continue
            for w in ws:
                pts = [[round(c, 3) for c in (p.x, p.y, p.z)] for p in w.discretize(Deflection=0.05)]
                if len(pts) > 2: out.append([l, pts])
    R["sec"][k] = out
# the head's extent per Z band, for Y >= 240 (what a cord rising beside the carriage meets)
bands = []
for z0 in range(455, 560, 10):
    box = Part.makeBox(400, 60, 10, V(-450, 240, z0))
    xs = []
    for s, l in parts:
        if not l.startswith("head: "): continue
        c = s.common(box)
        if not c.isNull() and c.Volume > 1e-3: xs.append((round(c.BoundBox.XMin, 1), round(c.BoundBox.XMax, 1), round(c.BoundBox.YMax, 1), l[6:40]))
    bands.append([z0, xs])
R["bands"] = bands
json.dump(R, open(OUT + "/sections2.json", "w"))
print("sections2: head box", [round(x, 1) for x in R["head_box"]])
for z0, xs in bands: print("Z", z0, xs)
