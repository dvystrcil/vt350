# vt350#357/#54: the Beacon cord standoff route for the owner's decision, as one FreeCAD file for fc-viewer (subject
# beacon-standoffs, the revision after #407's). Unlike standoffs_fc.py (#407), it uses lite-90's rebuilt carriage and
# runs the lower standoff to the carriage's TRUE left face (optimalBoundingBox; #407's BoundBox was 1.7 mm loose),
# and shows the two slanted bores the lower standoff then covers, and where they cross the standoff and its cord bore.
# Every standoff is its own object (not fused to the carriage), so the viewer can hide it and show the bores behind.
#   heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/route_fcv_fc.py
#   FC_VIEWER_URL=https://fc-viewer.sirddail.net python3 platform/fcviewer/fcvpush.py beacon-standoffs \
#       ~/Documents/VT350/fcv/beacon-standoffs-route.FCStd -m "..."
import os, json, FreeCAD, Part
V = FreeCAD.Vector
S = os.path.expanduser("~/.cache/vt350/beacon_cord")
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-90.FCStd"))
OUT = os.environ.get("FCV_OUT", os.path.expanduser("~/Documents/VT350/fcv/beacon-standoffs-route.FCStd"))
FRONT, CORD, BORE, OPEN = 251.225, (-283.0, 239.5), 4.65, 3.6      # #408's clip: bore 4.65, opening 3.6
LOW_Z, EMBED = (395.0, 405.0), 0.5
PIN_Y, PIN_D, PIN_DIR = 255.22, 3.3, V(-0.866, 0, -0.5)               # pin_conflict_fc.py: the bores' axes (30 deg)
PINS = ((-269.23, 399.83, "lower"), (-272.63, 405.72, "upper"))


def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


doc = FreeCAD.openDocument(MODEL)
o = [c for c in doc.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in c.InListRecursive)][0]
C = o.Shape.copy(); C.Placement = o.getGlobalPlacement()
xl = C.optimalBoundingBox(True, False).XMin
print("ROUTE carriage", os.path.basename(MODEL), "vol", round(C.Volume, 2), "true left face X", round(xl, 3),
      "loose", round(C.BoundBox.XMin, 3))
zc = sum(LOW_Z) / 2
low = box(-289.0, xl + EMBED, FRONT, 262.0, *LOW_Z)
low = low.cut(Part.makeCylinder(BORE / 2, 13, V(CORD[0], FRONT - 1, zc), V(0, 1, 0)))
low = low.cut(box(-290.0, CORD[0], FRONT - 1, 263.0, zc - OPEN / 2, zc + OPEN / 2)).removeSplitter()
up = box(xl, -267.5, 254.0, 262.0, 455.65 - EMBED, 462.5).fuse(box(-290.0, -267.5, FRONT, 262.0, 462.0, 469.0))
up = up.cut(Part.makeCylinder(1.7, 13, V(CORD[0], FRONT - 1, 464.5), V(0, 1, 0))).removeSplitter()
d = FreeCAD.newDocument("beacon_standoffs_route")


def add(sh, label):
    q = d.addObject("Part::Feature", "P"); q.Shape = sh; q.Label = label; return q


add(C, "Carriage (lite-90, rebuilt #357) - no standoffs")
add(low, f"Lower standoff (#407 route, run to the true left face X {xl:.2f}; cord bore Ø{BORE} at Z {zc})")
add(up, "Upper standoff: riser + arm (#407 route), M3 clearance at Z 464.5")
for cx, cz, nm in PINS:
    c = V(cx, PIN_Y, cz)
    pin = Part.makeCylinder(PIN_D / 2, 30, c - PIN_DIR * 12, PIN_DIR)        # 12 mm into the carriage, 18 mm out
    add(pin, f"Slanted bore, {nm} (Ø~{PIN_D}, 30°): probably a metal pin, pressed in from outside (inference)")
    hit = pin.common(low)
    print("ROUTE", nm, "bore x lower standoff", round(hit.Volume, 2), "mm3")
    if hit.Volume > 1e-3: add(hit, f"CONFLICT: the {nm} bore's line inside the lower standoff ({hit.Volume:.0f} mm³)")
cb = Part.makeCylinder(BORE / 2, 10.775, V(CORD[0], FRONT, zc), V(0, 1, 0))
pu = Part.makeCylinder(PIN_D / 2, 30, V(PINS[1][0], PIN_Y, PINS[1][1]) - PIN_DIR * 12, PIN_DIR)
print("ROUTE upper bore x cord bore", round(pu.common(cb).Volume, 2), "mm3")
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
for s, l in zip(loc.childShapes(), J["labels"]):
    if l != "COMPOUND": add(s, l + " (cut to the carriage's region)")
bea = Part.Shape(); bea.read(S + "/beacon.brep"); add(bea, "Beacon RevH")
P = [V(*p) for p in json.load(open(S + "/side_route.json"))["path"]][::6]
segs = []
for a, b in zip(P[:-1], P[1:]):
    if (b - a).Length > 1e-6: segs += [Part.makeCylinder(2.55, (b - a).Length, a, b - a), Part.makeSphere(2.55, b)]
add(segs[0].multiFuse(segs[1:]).removeSplitter(), "Beacon cord, jacket Ø5.1 (the #407 route)")
T = V(3.42, 277.72, -0.315)
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    s = s.copy(); s.translate(T); add(s, "carried head: " + l)
d.recompute(); os.makedirs(os.path.dirname(OUT), exist_ok=True); d.saveAs(OUT); print("ROUTE saved", OUT, len(d.Objects))
