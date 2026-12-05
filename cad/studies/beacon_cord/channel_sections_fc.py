# vt350#54/#357: sections around the carriage top with the slot-3 head carried, one plane per run (PL=<name>), so a
# plane that crashes FreeCAD (X planes through the head do, rc 139) costs only itself. Writes <out>/top_<PL>.json.
#   for P in y258 z440 z450; do PL=$P heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_sections_fc.py; done
import os, FreeCAD, Part, json
V = FreeCAD.Vector; S = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
T = V(3.42, 277.72, -0.315)
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
parts = list(zip(loc.childShapes(), J["labels"]))
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
skip = ("Dock", "slot 3+4 pair", "pair hanger")
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in skip): continue
    s = s.copy(); s.translate(T); parts.append((s, "head: " + l))
R = {"planes": {}, "sec": {}}
pl = {"y258": ("y", 258.0), "z440": ("z", 440.0), "z450": ("z", 450.0), "z456.5": ("z", 456.5), "z458": ("z", 458.0), "z461": ("z", 461.0), "z464": ("z", 464.0), "z468": ("z", 468.0),
      "y257": ("y", 257.0), "y263": ("y", 263.0), "x-264": ("x", -264.0), "x-245": ("x", -245.0)}
ONLY=os.environ["PL"]
for k, (ax, v) in pl.items():
    if k != ONLY: continue
    n = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[ax]; out = []
    for s, l in parts:
        for so in (s.Solids or [s]):
            bb = so.BoundBox
            lo, hi = {"x": (bb.XMin, bb.XMax), "y": (bb.YMin, bb.YMax), "z": (bb.ZMin, bb.ZMax)}[ax]
            if not (lo < v < hi): continue
            try: ws = so.slice(n, v)
            except Exception: continue
            for w in ws:
                pts = [[round(c, 3) for c in (p.x, p.y, p.z)] for p in w.discretize(Deflection=0.05)]
                if len(pts) > 2: out.append([l, pts])
    R["planes"][k] = [ax, v]; R["sec"][k] = out
json.dump(R, open(S + "/top_" + ONLY + ".json", "w")); print("top: done")
