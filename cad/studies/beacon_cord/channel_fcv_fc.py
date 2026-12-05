# vt350#54/#357: the channel study as one FreeCAD file for fc-viewer (subject beacon-channel): the carriage with the
# bare-core channel cut, the bundle, the jacket and clip stand-in, the rail block, rail, beam, belts, magnets, the
# Beacon and the carried slot-3 head. Needs extract_fc, head_probe_fc and channel_relax (band_bare.json) first.
#   heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_fcv_fc.py
#   python3 platform/fcviewer/fcvpush.py beacon-channel ~/Documents/VT350/fcv/beacon-channel-study.FCStd -m "..."
import os, json, FreeCAD, Part
V = FreeCAD.Vector
S = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
OUT = os.environ.get("FCV_OUT", os.path.expanduser("~/Documents/VT350/fcv/beacon-channel-study.FCStd"))
P = [V(*p) for p in json.load(open(S + "/band_bare.json"))["path"]]
def tube(pts, r):
    segs = []
    for a, b in zip(pts[:-1], pts[1:]):
        if (b - a).Length < 1e-6: continue
        segs.append(Part.makeCylinder(r, (b - a).Length, a, b - a)); segs.append(Part.makeSphere(r, b))
    t = segs[0].multiFuse(segs[1:]); return t.removeSplitter()
pts = P[::2] + [P[-1]]
chan, cord = tube(pts, 1.75), tube(pts, 1.5)
clip = V(-282.0, 252.0, 470.0)
d = FreeCAD.newDocument("beacon_channel")
def add(sh, label):
    o = d.addObject("Part::Feature", "P"); o.Shape = sh; o.Label = label; return o
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
for s, l in zip(loc.childShapes(), J["labels"]):
    if l == "COMPOUND":
        cut = s.cut(chan); add(cut, "Carriage (lite-89) with the Beacon bare-core channel Ø3.5 (study #54/#357)")
        print("FCV channel removes", round(s.Volume - cut.Volume, 1), "mm3")
    else: add(s, l + " (cut to the carriage's region)")
bea = Part.Shape(); bea.read(S + "/beacon.brep"); add(bea, "Beacon RevH")
add(cord, "Beacon cord: bare cores, Ø3.0 bundle (plug to clip)")
add(Part.makeCylinder(2.55, 45, clip, V(0, 0, 1)), "Beacon cord: jacket Ø5.1 from the clip up")
add(Part.makeCylinder(4.5, 8, clip + V(0, 0, -2), V(0, 0, 1)).cut(Part.makeCylinder(2.6, 8, clip + V(0, 0, -2), V(0, 0, 1))), "Clip (stand-in), arm study spot")
T = V(3.42, 277.72, -0.315)
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    s = s.copy(); s.translate(T); add(s, "carried head: " + l)
d.recompute(); os.makedirs(os.path.dirname(OUT), exist_ok=True); d.saveAs(OUT); print("FCV saved", OUT, len(d.Objects))
