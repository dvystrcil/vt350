# vt350#54/#357: side sections (X planes) of the carriage, rail block, beam and Beacon, without the head. -> secs_x.json
import os, sys, FreeCAD, Part, json
V = FreeCAD.Vector
S = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
parts = list(zip(loc.childShapes(), J["labels"]))
bea = Part.Shape(); bea.read(S + "/beacon.brep"); parts += [(s, "Beacon") for s in bea.Solids]
planes = {"x-252.5": ("x", -252.5), "x-251": ("x", -251.0), "x-256": ("x", -256.0)}
R = {"planes": planes, "sec": {}}
for k, (ax, v) in planes.items():
    n = V(0, 1, 0) if ax == "y" else V(1, 0, 0); out = []
    for s, l in parts:
        for so in (s.Solids or [s]):
            try: ws = so.slice(n, v)
            except Exception: continue
            for w in ws:
                pts = [[round(c, 3) for c in (p.x, p.y, p.z)] for p in w.discretize(Deflection=0.05)]
                if len(pts) > 2: out.append([l, pts])
    R["sec"][k] = out
json.dump(R, open(S + "/secs_x.json", "w")); print("secs: done")
