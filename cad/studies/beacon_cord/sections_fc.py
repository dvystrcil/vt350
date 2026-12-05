# vt350#54: sections through the parts around the Beacon's connector (from extract_fc.py's local.brep), as polygons
# per label, for drawing (sections_svg.py). YZ planes: the plug's middle and just beyond each side of the carriage;
# XY planes between the connector and the beam.
import FreeCAD, Part, os, json
V = FreeCAD.Vector
OUT = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
J = json.load(open(OUT + "/local.json"))
comp = Part.Shape(); comp.read(OUT + "/local.brep")
sols = comp.childShapes()
labs = J["labels"]
car = [s for s, l in zip(sols, labs) if l == "COMPOUND"]
cb = car[0].BoundBox if car else None
bea = Part.Shape(); bea.read(OUT + "/beacon.brep")
bb = bea.BoundBox
# the connector: the Beacon's solids above the board's top, at its rear
top = sorted(bea.Solids, key=lambda s: -s.BoundBox.ZMax)
conn = [s for s in bea.Solids if s.BoundBox.ZMin > bb.ZMin + 3.0]
cbx = Part.makeCompound(conn).BoundBox if conn else bb
planes = {"x_plug": ("x", cbx.Center.x), "x_left": ("x", cb.XMin - 4.0), "x_right": ("x", cb.XMax + 4.0),
          "z_conn_top": ("z", cbx.ZMax + 2.0), "z_mid": ("z", 0.5 * (cbx.ZMax + 430.0)), "z_428": ("z", 428.0)}
R = {"conn_box": [cbx.XMin, cbx.XMax, cbx.YMin, cbx.YMax, cbx.ZMin, cbx.ZMax], "carriage_box": [cb.XMin, cb.XMax, cb.YMin, cb.YMax, cb.ZMin, cb.ZMax],
     "planes": {k: [a, v] for k, (a, v) in planes.items()}, "sec": {}}
for k, (ax, val) in planes.items():
    n = V(1, 0, 0) if ax == "x" else V(0, 0, 1)
    out = []
    for s, l in list(zip(sols, labs)) + [(x, "Beacon (connector)") for x in conn]:
        try: ws = s.slice(n, val)
        except Exception: continue
        for w in ws:
            pts = [[round(c, 3) for c in (p.x, p.y, p.z)] for p in w.discretize(Deflection=0.02)]
            if len(pts) > 2: out.append([l, pts])
    R["sec"][k] = out
json.dump(R, open(OUT + "/sections.json", "w"))
print("sections: done", {k: len(v) for k, v in R["sec"].items()}, "conn", [round(x, 2) for x in R["conn_box"]], "carriage", [round(x, 2) for x in R["carriage_box"]])
