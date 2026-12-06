# vt350#357/#54 (owner 2026-12-06): the lower cord holder printed IN ONE PIECE with the carriage, its pinch bore tilted
# ANGLE deg up toward the front so the cord leaves it already climbing and bends once (radius rb) to the upper clip.
# One FreeCAD file per angle for fc-viewer (beacon-lower-holder r1 35, r2 40, r3 45 deg on 2026-12-06):
#   ANGLE=35 Z_TOP=414 DEPTH=5 PIN_CLEAR=2.5 heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/holder_angle_fc.py
#   ANGLE=40 Z_TOP=413 ...;  ANGLE=45 Z_TOP=411.5 ...;  then $S2 holder_sweep.py 35_d5 40_d5 45_d5
# What bounds it, on the left side of lite-90's carriage (measured 2026-12-06):
#   - the gantry end at the far-left stop sweeps Z 422..458 left of the carriage from Y 245 rearward (side2_all). With
#     one bend to vertical at Y 239.5 the cord passes under that corner only if the bore exits low: Z_TOP <= ~414 (35),
#     413 (40), 411.5 (45). A holder up at Z 420 clears the pins but its cord hits the corner at any angle.
#   - the Maxwell pins (steel lower, acetal upper) are pressed in from outside along 30 deg lines that drop outward:
#     the holder is notched (PIN_CLEAR) along them. At these heights the upper pin's notch opens into the cord bore:
#     the pin goes in before the cord is clipped, so the bore wall gets a hole (logged and labelled NOTE).
#   - two blind slots on the face (Z 413.9..416.9, 420.65..423.65; probably zip-tie anchors): logged
#   - the lower belt (Z 428.75.., Y 257.51..258.89): kept clear by a cut above Z 428.25.
# Print pose: the front face (Y 251.225) on the bed: the bore prints ANGLE deg from vertical, the holder leans ANGLE.
# Study geometry: no cast rounds or print chamfers yet.
import os, json, math, FreeCAD, Part, MeshPart
import numpy as np  # noqa: F401 (linspace)
V = FreeCAD.Vector
S = os.path.expanduser("~/.cache/vt350/beacon_cord")
ANGLE = float(os.environ.get("ANGLE", "40"))
DEPTH = float(os.environ.get("DEPTH", "7"))   # the holder's depth in Y, from the front face
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-90.FCStd"))
OUT = os.environ.get("FCV_OUT", os.path.expanduser(f"~/Documents/VT350/fcv/beacon-lower-holder-{ANGLE:g}.FCStd"))
LOG = os.environ.get("HOLDER_LOG", os.path.expanduser(f"~/.cache/vt350/beacon_cord/holder_{ANGLE:g}_d{DEPTH:g}.log"))
FRONT = 251.225                            # the carriage's front face (the bed in the print pose)
REAR = FRONT + DEPTH
CORD_X, BORE, OPEN, WALL = -283.0, 4.65, 3.6, 1.8   # #408's clip: bore 4.65, opening 3.6
X0, EMBED = -289.0, 0.5
Z_TOP = float(os.environ.get("Z_TOP", "420.25"))                            # the holder's top at the front: the gantry end at the far-left stop sweeps
                                           # Z 422..458 left of the carriage (side2_all), 0.75 under it as #407
BELT = (-274.5, 257.0, 428.25)             # keep-out: X <= -274.5, Y >= 257.0, Z >= 428.25 (belt -0.5)
TOP = (CORD_X, 239.5)                      # the upper clip's vertical bore (clip_trial_fc / #408)
PIN_CLEAR = float(os.environ.get("PIN_CLEAR", "3.0"))                           # radius of the notch along each pin's press-in line
PINS = ((-269.23, 399.83), (-272.63, 405.72)); PIN_Y, PIN_DIR = 255.22, V(-0.866, 0, -0.5)
L = open(LOG, "w")


def say(*a):
    t = " ".join(str(x) for x in a); L.write(t + "\n"); L.flush(); print("HOLDER", t)


def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


th = math.radians(ANGLE)
u = V(0, -math.cos(th), math.sin(th))      # along the bore, toward the front and up (the cord's direction of travel)
Z_EXIT = Z_TOP - (BORE / 2 + WALL) / math.cos(th)     # the bore axis where it leaves the front face
def axis(y): return V(CORD_X, y, Z_EXIT - (y - FRONT) * math.tan(th))


CAR = os.path.join(S, os.path.basename(MODEL)[:-len(".FCStd")] + "-carriage.brep")   # cached: the model takes ~9 GB
if not os.path.exists(CAR):
    doc = FreeCAD.openDocument(MODEL)
    o = [c for c in doc.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in c.InListRecursive)][0]
    C = o.Shape.copy(); C.Placement = o.getGlobalPlacement(); C = max(C.Solids, key=lambda s: s.Volume)
    C.exportBrep(CAR); FreeCAD.closeDocument(doc.Name)
C = Part.Shape(); C.read(CAR); C = C.Solids[0]
xl = C.optimalBoundingBox(True, False).XMin
say(f"angle {ANGLE:g} deg, depth {DEPTH:g}, top {Z_TOP:g}, bore exit axis Z {Z_EXIT:.2f}; carriage {os.path.basename(MODEL)} left face X {xl:.3f}")
# the holder: a band of half-thickness BORE/2 + WALL around the bore axis, Y FRONT..REAR, X X0..the face (+EMBED)
h = BORE / 2 + WALL
a0, a1 = axis(REAR + 1), axis(FRONT - 1)
n = V(0, math.sin(th), math.cos(th))       # perpendicular to the bore in the YZ plane
band = Part.makePolygon([a0 - n * h, a1 - n * h, a1 + n * h, a0 + n * h, a0 - n * h])
band.translate(V(X0 - 1 - CORD_X, 0, 0))
band = Part.Face(band).extrude(V(xl + EMBED - X0 + 2, 0, 0))   # longer than the clip box: no coplanar faces
hold = band.common(box(X0, xl + EMBED, FRONT, REAR, 380, 480))
hold = hold.cut(box(X0 - 1, BELT[0] + 0.01, BELT[1], 270, BELT[2], 480))      # in front of the belt above it
bore = Part.makeCylinder(BORE / 2, 40, axis(REAR + 10), u)
slot = Part.Face(Part.makePolygon([axis(REAR + 10) - n * (OPEN / 2), axis(FRONT - 10) - n * (OPEN / 2),
                                   axis(FRONT - 10) + n * (OPEN / 2), axis(REAR + 10) + n * (OPEN / 2),
                                   axis(REAR + 10) - n * (OPEN / 2)])).extrude(V(-20, 0, 0))
hold = hold.cut(bore).cut(slot)
notch = [Part.makeCylinder(PIN_CLEAR, 40, V(cx, PIN_Y, cz) - PIN_DIR * 2, PIN_DIR) for cx, cz in PINS]
a = hold.Volume; hold = hold.cut(notch[0].fuse(notch[1])).removeSplitter()
say(f"notches along the pin press-in lines (Ø{2 * PIN_CLEAR:g}) remove {a - hold.Volume:.1f} mm3; "
    f"gap notch -> bore {min(n_.distToShape(bore)[0] for n_ in notch):.2f}")
car = C.fuse(hold).removeSplitter()
hb = hold.optimalBoundingBox(True, False)
say(f"holder {hold.Volume:.1f} mm3 X {hb.XMin:.2f}..{hb.XMax:.2f} Y {hb.YMin:.2f}..{hb.YMax:.2f} Z {hb.ZMin:.2f}..{hb.ZMax:.2f}; "
    f"bore length {(REAR - FRONT) / math.cos(th):.1f} along its axis; carriage + holder valid {car.isValid()}, "
    f"solids {len(car.Solids)}, adds {car.Volume - C.Volume:.1f} mm3")
# the cord: the existing route from the Beacon plug to behind the carriage, a Bezier into the bore, straight through,
# then one arc from the bore's angle up to vertical at TOP, and up to the upper clip (Z 470)
R = [V(*p) for p in json.load(open(S + "/side_route.json"))["path"]]
k = 560; p0 = R[k]; t0 = (R[k + 5] - R[k - 5]); t0.normalize()
e_rear = axis(REAR + 4)
bz = Part.BezierCurve(); bz.setPoles([p0, p0 + t0 * 8, e_rear - u * 8, e_rear])
pts = R[:k:4] + [bz.value(i / 30.0) for i in range(31)]
e_front = axis(FRONT)
rb = (e_front.y - TOP[1]) / (1 - math.sin(th))            # one arc from the bore's angle to vertical at TOP
straight = 0.0
p = e_front
pts += [axis(REAR + 4 - i * (REAR + 4 - FRONT) / 10) for i in range(1, 11)] + [p]
# the arc: the travel direction turns from th to 90 deg above horizontal-forward, radius rb
q = p
for i in range(1, 21):
    phi = th + (math.pi / 2 - th) * i / 20.0
    q = V(CORD_X, p.y - rb * (math.sin(phi) - math.sin(th)), p.z + rb * (math.cos(th) - math.cos(phi)))
    pts.append(q)
zv = q.z
pts += [V(CORD_X, q.y, z) for z in np.linspace(zv + 2, 470.0, 6)]
say(f"cord: bore exit {e_front.z:.2f} at Y {FRONT}, straight {straight:.1f}, bend R {rb:.1f}, vertical from Z {zv:.1f} "
    f"at Y {q.y:.2f} (upper clip at Y {TOP[1]})")
# a circle swept along a spline through the points (fusing ~200 cylinders + spheres took > 12 GB)
dd = [pts[0]]
for q2 in pts[1:]:
    if (q2 - dd[-1]).Length > 0.4: dd.append(q2)
sp = Part.BSplineCurve(); sp.approximate(dd, DegMin=3, DegMax=3, Tolerance=0.05)
path = Part.Wire(sp.toShape())
t = sp.tangent(sp.FirstParameter)[0]
prof = Part.Wire(Part.makeCircle(2.55, dd[0], t))
cord = path.makePipeShell([prof], True, True)
say(f"cord solid valid {cord.isValid()} volume {cord.Volume:.0f} length {path.Length:.0f}")
say('built the cord; checks')
# checks
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
near = {l: s for s, l in zip(loc.childShapes(), J["labels"]) if l != "COMPOUND"}
for l, s in near.items():
    if s.BoundBox.intersect(hold.BoundBox):
        say(f"  holder vs {l[:34]}: gap {hold.distToShape(s)[0]:.2f}")
    if s.BoundBox.intersect(cord.BoundBox) and "Beacon" not in l:
        say(f"  cord vs {l[:34]}: gap {cord.distToShape(s)[0]:.2f}")
for (cx, cz), nm in zip(PINS, ("lower", "upper")):
    acc = Part.makeCylinder(2.5, 30, V(cx, PIN_Y, cz), PIN_DIR)          # the pin's press-in line outward, Ø5
    say(f"  pin {nm}: its press-in line Ø5 inside the holder {acc.common(hold).Volume:.2f} mm3, inside the cord {acc.common(cord).Volume:.2f}")
zt = [box(xl - 0.01, xl + 2.8, 251.96, 260.29, z0, z0 + 3) for z0 in (413.9, 420.65)]
say("  zip-tie slots (probably): openings covered by the holder: " + ", ".join(
    f"Z {z:.1f} {box(xl - 3, xl + 0.01, 251.96, 260.29, z, z + 3).common(hold).Volume > 0.5}" for z in (413.9, 420.65)))
inside = cord.common(C).Volume
say(f"  cord inside the carriage (not the holder): {inside:.2f} mm3; cord vs carriage gap {cord.distToShape(C)[0]:.2f}")
# the docked heads' swept volume is checked outside FreeCAD (holder_sweep.py, numpy + scipy) on these meshes
MD = os.path.join(S, "holder"); os.makedirs(MD, exist_ok=True)
for nm, sh in (("holder", hold), ("cord", cord)):
    MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.05, AngularDeflection=0.2).write(f"{MD}/{nm}_{ANGLE:g}_d{DEPTH:g}.stl")
say(f"  meshes for holder_sweep.py: {MD}/holder_{ANGLE:g}_d{DEPTH:g}.stl")
# the file
d = FreeCAD.newDocument("beacon_lower_holder")
def add(sh, label):
    q = d.addObject("Part::Feature", "P"); q.Shape = sh; q.Label = label; return q
add(car, f"Carriage (lite-90) + integral lower holder, pinch bore {ANGLE:g} deg up toward the front (study)")
add(hold, f"Lower holder alone ({ANGLE:g} deg, bore Ø{BORE}, opening {OPEN} to -X) - for hiding the carriage")
up = box(xl, -267.5, 254.0, 262.0, 455.65 - EMBED, 462.5).fuse(box(-290.0, -267.5, FRONT, 262.0, 462.0, 469.0))
up = up.cut(Part.makeCylinder(1.7, 13, V(CORD_X, FRONT - 1, 464.5), V(0, 1, 0))).removeSplitter()
add(up, "Upper standoff: riser + arm (#407), M3 at Z 464.5")
blk = box(-290.0, -276.5, 234.5, FRONT, 460.0, 470.0).cut(Part.makeCylinder(BORE / 2, 12, V(*TOP, 459), V(0, 0, 1)))
blk = blk.cut(box(TOP[0] - OPEN / 2, TOP[0] + OPEN / 2, 233.5, TOP[1], 459, 471))
add(blk, "Upper clip block (separate, #408; stand-in)")
add(cord, f"Beacon cord, jacket Ø5.1: new route (bore {ANGLE:g} deg, bend R {rb:.0f})")
for (cx, cz), nm in zip(PINS, ("lower: steel", "upper: acetal")):
    add(Part.makeCylinder(1.65, 30, V(cx, PIN_Y, cz) - PIN_DIR * 12, PIN_DIR), f"KEEP CLEAR: Maxwell pin bore, {nm}, pressed in from outside")
for z, sh in zip((413.9, 420.65), zt):
    add(sh, f"Blind slot at Z {z} (probably a zip-tie anchor), covered by the holder")
add(box(-297.0, xl - 0.75, 245.0, 262.0, 422.0, 458.0), "KEEP OUT (approx.): the gantry end at the far-left stop sweeps here (side2_all)")
if min(n_.distToShape(bore)[0] for n_ in notch) < 1e-3:
    add(Part.makeCompound(notch).common(Part.makeCylinder(BORE / 2 + 0.01, 40, axis(REAR + 10), u)),
        "NOTE: the upper pin's notch opens into the cord bore here (the pin is pressed in before the cord is clipped)")
for l, s in near.items(): add(s, l + " (cut to the carriage's region)")
bea = Part.Shape(); bea.read(S + "/beacon.brep"); add(bea, "Beacon RevH")
T = V(3.42, 277.72, -0.315)
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(kk in l for kk in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    s = s.copy(); s.translate(T); add(s, "carried head: " + l)
d.recompute(); os.makedirs(os.path.dirname(OUT), exist_ok=True); d.saveAs(OUT); say("saved", OUT, len(d.Objects))
L.close()
