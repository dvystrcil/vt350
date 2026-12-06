# vt350#54/#357: the owner's two standoffs with pinch clips on the carriage's left side (2026-12-05). Study geometry
# (boxes with the bores; cast rounds come with the real remix), in the carriage frame (lite-89 model pose).
#   lower standoff  one piece with the carriage, off the left wing below the belts; Ø5.3 pinch bore along Y
#   upper standoff  one piece with the carriage: a riser on the top-left, an arm out to X -290 above Z 462
#   clip block      a separate part bolted to the arm's front face (M3 x 16 from behind + M3 heat-set insert);
#                   it holds the cord vertical at X -283, Y 239.5, in front of the belts
# Writes STLs to ~/.cache/vt350/beacon_cord/standoffs/ (for side_check.py and the renders) and the fc-viewer file.
#   heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/standoffs_fc.py
import os, json, FreeCAD, Part, Mesh, MeshPart
V = FreeCAD.Vector
S = os.path.expanduser("~/.cache/vt350/beacon_cord")
OUT = os.environ.get("FCV_OUT", os.path.expanduser("~/Documents/VT350/fcv/beacon-standoffs-study.FCStd"))
ST = S + "/standoffs"; os.makedirs(ST, exist_ok=True)
FRONT, CAR_X = 251.22, -273.93          # carriage front face (the print-bed face) and left face
CORD = (-283.0, 239.5)                   # the vertical cord column (side2_free.py)
BORE, SLOT = 5.3, 4.3                    # Ø5.1 jacket: bore +0.2, pinch opening 0.8 under the OD


def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def teardrop_y(c, r, y0, y1):
    """bore along Y (prints vertical on the carriage) - no teardrop needed; kept round"""
    return Part.makeCylinder(r, y1 - y0, V(c[0], y0, c[1]), V(0, 1, 0))


# lower standoff: X -289..CAR_X, Y FRONT..262, Z 395..405; bore along Y at Z 400 (the route crosses here at 399.7..401.2)
LZ = 400.0
low = box(-289.0, CAR_X + 0.5, FRONT, 262.0, 395.0, 405.0)
low = low.cut(teardrop_y((CORD[0], LZ), BORE / 2, FRONT - 1, 263))
low = low.cut(box(-290.0, CORD[0], FRONT - 1, 263, LZ - SLOT / 2, LZ + SLOT / 2))            # pinch opening to -X
# upper standoff: riser on the carriage top (kept back to Y 254 for the docked heads' moves) + the arm
up = box(-272.5, -267.5, 254.0, 262.0, 455.0, 462.5).fuse(box(-290.0, -267.5, FRONT, 262.0, 462.0, 469.0))
up = up.cut(Part.makeCylinder(1.7, 13, V(CORD[0], FRONT - 1, 464.5), V(0, 1, 0)))           # M3 clearance (insert axis: clip_trial_fc.py)
up = up.removeSplitter()
# clip block (separate): bore vertical, opening to the front (-Y); M3 heat-set insert hole from its back face
blk = box(-290.0, -276.5, 234.5, FRONT, 460.0, 470.0)         # 10 tall (clip_trial_fc.py: the insert hole's cover)
blk = blk.makeFillet(3.0, [e for e in blk.Edges if all(abs(v.X + 290) < 1e-6 and abs(v.Y - 234.5) < 1e-6 for v in e.Vertexes)])  # R3, as clip_trial_fc
blk = blk.cut(Part.makeCylinder(BORE / 2, 9, V(CORD[0], CORD[1], 461.0), V(0, 0, 1)))
blk = blk.cut(box(CORD[0] - SLOT / 2, CORD[0] + SLOT / 2, 233.5, CORD[1], 461.0, 470.0))
ins = Part.makeCylinder(2.25, 5.5, V(CORD[0], FRONT - 5.5, 464.5), V(0, 1, 0))   # M3x5x4 (Voron) insert: Ø4.5 x 5.5
blk = blk.cut(ins).removeSplitter()
# the cord: the route's centre line (side_de.py), jacket Ø5.1
P = [V(*p) for p in json.load(open(S + "/side_route.json"))["path"]][::6]
segs = []
for a, b in zip(P[:-1], P[1:]):
    if (b - a).Length > 1e-6: segs += [Part.makeCylinder(2.55, (b - a).Length, a, b - a), Part.makeSphere(2.55, b)]
cord = segs[0].multiFuse(segs[1:]).removeSplitter()
d = FreeCAD.newDocument("beacon_standoffs")
def add(sh, label):
    o = d.addObject("Part::Feature", "P"); o.Shape = sh; o.Label = label; return o
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
for s, l in zip(loc.childShapes(), J["labels"]):
    if l == "COMPOUND":
        car = s.fuse([low, up]).removeSplitter()
        MeshPart.meshFromShape(Shape=car, LinearDeflection=0.05, AngularDeflection=0.25).write(f"{ST}/carriage.stl")
        MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.25).write(f"{ST}/carriage_before.stl")
        add(car, "Carriage (lite-89) + two standoffs (study #54/#357)")
        print("STANDOFFS add", round(car.Volume - s.Volume, 1), "mm3 to the carriage", round(s.Volume, 1))
    else: add(s, l + " (cut to the carriage's region)")
bea = Part.Shape(); bea.read(S + "/beacon.brep"); add(bea, "Beacon RevH")
add(blk, "Clip block (separate part, M3 x 16 + insert)")
add(cord, "Beacon cord, jacket Ø5.1 (plug to clips and up)")
add(Part.makeCylinder(1.5, 16, V(CORD[0], 262.0 + 2.9, 464.5), V(0, -1, 0)).fuse(Part.makeCylinder(2.75, 3, V(CORD[0], 262.0, 464.5), V(0, 1, 0))), "M3 x 16 SHCS")
T = V(3.42, 277.72, -0.315)
heads = []
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    s = s.copy(); s.translate(T); add(s, "carried head: " + l); heads.append(s)
for nm, sh in (("lower", low), ("upper", up), ("block", blk), ("cord", cord)):
    m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.05, AngularDeflection=0.2); m.write(f"{ST}/{nm}.stl")
    print("STANDOFFS", nm, "vol", round(sh.Volume, 1), "bb", [round(v, 2) for v in (sh.BoundBox.XMin, sh.BoundBox.XMax, sh.BoundBox.YMin, sh.BoundBox.YMax, sh.BoundBox.ZMin, sh.BoundBox.ZMax)])
MeshPart.meshFromShape(Shape=Part.makeCompound(heads), LinearDeflection=0.1, AngularDeflection=0.3).write(f"{ST}/head.stl")
# the clip block alone in its print pose (cord bore vertical = model Z, bottom face on the bed)
pb = blk.copy(); pb.translate(V(-pb.BoundBox.XMin, -pb.BoundBox.YMin, -pb.BoundBox.ZMin))
MeshPart.meshFromShape(Shape=pb, LinearDeflection=0.02, AngularDeflection=0.2).write(f"{ST}/clip_block_print.stl")
d.recompute(); os.makedirs(os.path.dirname(OUT), exist_ok=True); d.saveAs(OUT); print("STANDOFFS saved", OUT, len(d.Objects))
