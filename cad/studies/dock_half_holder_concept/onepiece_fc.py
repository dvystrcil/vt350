# vt350#330, owner 2026-12-01, on the half holder's isometric assembly: "we can print the hanger and the dock as one
# piece ... the green can be removed [the plate's lower M3 holes]. if we make it one piece then we no longer need the
# screws in blue [the tongue's M3s]. and the parts in red are practicly touching, just join them [keel and the plate's
# pad lobes]. More importantly, we can now optimize this part." Decided the same day: print on the PLATE'S OUTER FACE
# (as upstream prints the keyslot plate: outer face down, pads up, no supports), optimise for least plastic at the same
# stiffness, and leave the slots 3+4 pair as lite-87 has it.
# The single dock in one piece (concept rev B), for slot 1 (slot 2 the same, slot 5 the mirror):
#  - the keyslot plate as upstream, its 8 M3 heat-set holes filled (no screws left);
#  - no tongue: nothing passes the plate's outer face, which is the print bed;
#  - a front plate on the bar's front face and a cap on its top, both from the outer face inward, one M5 each into a
#    drop-in T-nut, counterbored flush; the bores lie flat in print, so they are teardrops pointing up (away from the bed);
#  - the keel in front of the plate, from the front plate down to the foot, reaching back into the plate's two pad lobes
#    (it stops 0.65 mm short of their magnet holes).
# Writes <out>/onepiece.json: four views and an isometric assembly (as views_fc.py), the clearances and the volumes.
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/onepiece_fc.py
import FreeCAD, Part, os, sys, json, math
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "cad/studies/dock_half_holder_concept")
sys.path.insert(0, _HERE)
os.environ["HALF_HOLDER_AS_LIB"] = "1"
import sections_fc as hh
import TechDraw
V = FreeCAD.Vector
SLOT = int(os.environ.get("ONEPIECE_SLOT", "1"))
W = 17.5                     # front plate and cap width from the outer face: a D9.5 counterbore with 4 mm walls
FRONT_Z0 = 461.0             # the front plate's foot (the keel runs on below it)
KEEL_BACK = -92.6            # the keel's back face: 0.25-0.76 into the lobes, 0.65 clear of the upper lobe's magnet hole
B, YF = hh.B, hh.YF
box, cyl = hh.box, hh.cyl
plate = hh.gshape(hh.leaf(hh.SLOTS[SLOT][0])); pb = plate.BoundBox; s = hh.SLOTS[SLOT][2]
xo = pb.XMin if s > 0 else pb.XMax; win = pb.XLength
X = lambda u: xo + s * u
up = V(s, 0, 0)              # away from the bed, in print


def teardrop(c, axis, r, length):
    """a cylinder along axis from c, with a 45-degree point toward `up` so it prints without support"""
    a = axis.normalize(); t = up - a * up.dot(a); t.normalize(); n = a.cross(t)
    k = r / math.sqrt(2)
    pts = [c + t * k + n * k, c + t * (r * math.sqrt(2)), c + t * k - n * k, c - t * k - n * k, c - t * k + n * k, c + t * k + n * k]
    return Part.Face(Part.makePolygon(pts)).extrude(a * length).fuse(Part.makeCylinder(r, length, c, a)).removeSplitter()


holes8 = [(y, z) for y in (-74.26, -65.26) for z in (385.3, 391.3, 469.3, 475.3)]
# fill the 8 M3 heat-set holes with a block per row over the plate body's own thickness (the holes' X span), so the
# block's faces lie in the plate's and merge with them (an oversize cylinder leaves seam circles)
hx = [f.BoundBox for f in plate.Faces if (isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.35) < 0.01)
      or (isinstance(f.Surface, Part.Cone) and abs(f.BoundBox.Center.y + 74.26) < 3.5 or isinstance(f.Surface, Part.Cone) and abs(f.BoundBox.Center.y + 65.26) < 3.5)]   # the holes and their 0.2 inner chamfers
hx0, hx1 = min(b.XMin for b in hx), max(b.XMax for b in hx)
plate_f = plate
for z0 in (385.3, 469.3):
    plate_f = plate_f.fuse(box(hx0, hx1, -74.26 - 3.0, -65.26 + 3.0, z0 - 3.0, z0 + 6.0 + 3.0))
plate_f = plate_f.removeSplitter()
front = box(X(0), X(W), YF, B.YMin, FRONT_Z0, B.ZMax)
cap = box(X(0), X(W), YF, B.YMax, B.ZMax, B.ZMax + hh.CAP_T)
keel = box(X(0), X(win), YF, KEEL_BACK, pb.ZMin, FRONT_Z0 + 1)
part = plate_f.fuse(front).fuse(cap).fuse(keel).removeSplitter()
zs, ys = (B.ZMin + B.ZMax) / 2, (B.YMin + B.YMax) / 2
xm = X(W / 2)
part = part.cut(teardrop(V(xm, YF - 1, zs), V(0, 1, 0), hh.M5_CL, hh.FRONT_T + 2)).cut(teardrop(V(xm, YF - 1, zs), V(0, 1, 0), hh.CB5_R, hh.CB5_D + 1))
zt = B.ZMax + hh.CAP_T
part = part.cut(teardrop(V(xm, ys, B.ZMax - 1), V(0, 0, 1), hh.M5_CL, hh.CAP_T + 2)).cut(teardrop(V(xm, ys, zt - hh.CB5_D), V(0, 0, 1), hh.CB5_R, hh.CB5_D + 1))
part = part.removeSplitter()
# the front face's outline (edges along Y): R4 at the cap's top corners and the keel's foot, R6 inside where the keel
# meets the front plate
def yl(e): return isinstance(e.Curve, Part.Line) and abs(abs(e.Curve.Direction.y) - 1) < 1e-6 and e.Length > 4 and abs(e.BoundBox.YMin - YF) < 1e-3
fil = []
for sel, r in ((lambda c: abs(c.z - zt) < 1e-3 or abs(c.z - pb.ZMin) < 1e-3, 4.0),
               (lambda c: abs(c.z - FRONT_Z0) < 1e-3 and abs(c.x - X(win)) < 1e-3, 6.0)):
    es = [e for e in part.Edges if yl(e) and sel(e.BoundBox.Center) and abs(e.BoundBox.Center.x - xo) > 1e-3]   # not on the bed
    if es:
        try:
            f = part.makeFillet(r, es)
            if f.isValid(): part = f; fil.append((r, len(es), "ok"))
        except Exception as ex: fil.append((r, len(es), str(ex)[:40]))
pbb = part.BoundBox
checks = {"valid": part.isValid(), "solids": len(part.Solids),
          "past_bed": round((xo - pbb.XMin) if s > 0 else (pbb.XMax - xo), 4),     # > 0: something passes the outer face
          "fillets": fil}
# the plate's own holes along X other than the 8 filled ones (magnets, pads): still open?
mag = []
for f in plate.Faces:
    sf = f.Surface
    if isinstance(sf, Part.Cylinder) and abs(abs(sf.Axis.x) - 1) < 1e-6 and abs(sf.Radius - 2.35) > 0.01 and sf.Radius < 3.9:
        c = f.BoundBox.Center
        probe = cyl(sf.Radius - 0.05, (pb.XMin - 1, c.y, c.z), (1, 0, 0), win + 2)
        mag.append([round(c.y, 2), round(c.z, 2), round(sf.Radius, 2), round(probe.common(part).Volume - probe.common(plate).Volume, 3)])
checks["plate_holes_filled_mm3"] = mag
skip = ("Dock bracket slot %d" % SLOT, hh.SLOTS[SLOT][0], "2020 dock bar")
near = hh.near_parts(part, skip, lim=6.0)
checks["near"] = near[:10]
old = hh.gshape(hh.leaf(hh.SLOTS[SLOT][1]))
ha, _, _, _ = hh.build(SLOT, plate, 2.8 if SLOT != 2 else hh.OUT_W)
vols = {"lite86_bracket_plus_plate": round((old.Volume + plate.Volume) / 1000, 2), "optionA_plus_plate": round((ha.Volume + plate.Volume) / 1000, 2),
        "onepiece": round(part.Volume / 1000, 2), "plate": round(plate.Volume / 1000, 2)}
print("checks", checks, "\nvolumes cm3", vols)

# ---- views, as views_fc.py: the part in its own frame (outer face X 0, front face Y 0, foot Z 0), third angle
T = V(-xo, -YF, -pb.ZMin)
def frame(sh):
    sh = sh.copy(); sh.translate(T)
    if s < 0: sh = sh.mirror(V(0, 0, 0), V(1, 0, 0))     # slot 5 drawn as slot 1
    return sh
VIEWS = {"front": (V(1, 0, 0), V(0, 0, 1)), "top": (V(1, 0, 0), V(0, 1, 0)), "right": (V(0, 1, 0), V(0, 0, 1))}
w = V(1, -1, 1).normalize(); upz = V(0, 0, 1); vv = (upz - w * upz.dot(w)).normalize(); VIEWS["iso"] = (vv.cross(w), vv)
def to_view(sh, u, v):
    wv = u.cross(v)
    return sh.transformGeometry(FreeCAD.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, wv.x, wv.y, wv.z, 0, 0, 0, 0, 1))
def pts(c):
    if c is None or c.isNull(): return []
    return [[(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.02)] for e in c.Edges]
P = frame(part)
O = {"slot": SLOT, "checks": checks, "volumes": vols, "near": near[:10], "W": W,
     "size": [round(P.BoundBox.XLength, 2), round(P.BoundBox.YLength, 2), round(P.BoundBox.ZLength, 2)], "volume": round(P.Volume, 1),
     "levels": {"front_z0": round(FRONT_Z0 - pb.ZMin, 2), "bar_z0": round(B.ZMin - pb.ZMin, 2), "bar_z1": round(B.ZMax - pb.ZMin, 2),
                "keel_back": round(KEEL_BACK - YF, 2), "plate_t": 6.0, "win": round(win, 2), "m5_x": round(W / 2, 2),
                "m5_front_z": round(zs - pb.ZMin, 2), "m5_top_y": round(ys - YF, 2)}, "views": {}}
for name, (u, v) in VIEWS.items():
    r = TechDraw.projectEx(to_view(P, u, v), V(0, 0, 1))
    O["views"][name] = {"vis": pts(r[0]) + pts(r[3]), "smooth": pts(r[1]), "hid": pts(r[5]) + pts(r[8])}
# ---- the isometric assembly: the part, the bar (broken off past the part), the 2 M5 screws and T-nuts
def socket(head_end, d, af, depth):
    n = d.normalize(); a = V(1, 0, 0) if abs(n.x) < 0.9 else V(0, 1, 0); e1 = n.cross(a).normalize(); e2 = n.cross(e1)
    r = af / math.sqrt(3)
    return Part.Face(Part.makePolygon([head_end + e1 * (r * math.cos(math.radians(60 * k))) + e2 * (r * math.sin(math.radians(60 * k))) for k in range(7)])).extrude(n * depth)
fm5 = cyl(4.25, (xm, YF + hh.CB5_D - 5.0, zs), (0, 1, 0), 5.0).fuse(cyl(2.5, (xm, YF + hh.CB5_D, zs), (0, 1, 0), 10.0)).cut(socket(V(xm, YF + hh.CB5_D - 5.01, zs), V(0, 1, 0), 4.0, 3.0))
tm5 = cyl(4.25, (xm, ys, zt - hh.CB5_D), (0, 0, 1), 5.0).fuse(cyl(2.5, (xm, ys, zt - hh.CB5_D - 10.0), (0, 0, 1), 10.0)).cut(socket(V(xm, ys, zt - hh.CB5_D + 5.01), V(0, 0, -1), 4.0, 3.0))
NW, NL, NT, LIP = 7.4, 10.0, 3.0, 2.0
nut_f = box(xm - NL / 2, xm + NL / 2, B.YMin + LIP, B.YMin + LIP + NT, zs - NW / 2, zs + NW / 2).cut(cyl(2.5, (xm, B.YMin, zs), (0, 1, 0), 8))
nut_t = box(xm - NL / 2, xm + NL / 2, ys - NW / 2, ys + NW / 2, B.ZMax - LIP - NT, B.ZMax - LIP).cut(cyl(2.5, (xm, ys, B.ZMax - 8), (0, 0, 1), 8))
barc = hh.bar.common(box(X(-30), X(W + 30), B.YMin - 1, B.YMax + 1, B.ZMin - 1, B.ZMax + 1))
parts = [("hold", P), ("bar", frame(barc)), ("m5", frame(Part.makeCompound([fm5, tm5]))), ("nut", frame(Part.makeCompound([nut_f, nut_t])))]
u, v = VIEWS["iso"]
r = TechDraw.projectEx(to_view(Part.makeCompound([sh for _, sh in parts]), u, v), V(0, 0, 1))
vis, smooth = pts(r[0]) + pts(r[3]), pts(r[1])
G_ = 0.25; own = {}
for name, sh in parts:
    rr = TechDraw.projectEx(to_view(sh, u, v), V(0, 0, 1)); cells = set()
    for k in (0, 1, 3):
        for w_ in pts(rr[k]):
            for p in w_: cells.add((round(p[0] / G_), round(p[1] / G_)))
    own[name] = cells
def who(w_):
    best = ("?", 0)
    for name, cells in own.items():
        n = sum(1 for p in w_ if any((round(p[0] / G_) + i, round(p[1] / G_) + j) in cells for i in (-1, 0, 1) for j in (-1, 0, 1)))
        if n > best[1]: best = (name, n)
    return best[0]
def proj(p): return (round(p.dot(u), 3), round(p.dot(v), 3))
L = O["levels"]
O["assy"] = {"vis": [(who(w_), w_) for w_ in vis], "smooth": [(who(w_), w_) for w_ in smooth],
             "balloons": {"hold": proj(V(win / 2, 2, 40)), "bar": proj(V(-20, 6, (L["bar_z0"] + L["bar_z1"]) / 2)),
                          "m5": proj(V(W / 2 + 2.5, 0.2, L["m5_front_z"])), "nut": proj(V(W / 2 + 2.5, L["m5_top_y"], L["bar_z1"] + hh.CAP_T - hh.CB5_D)),
                          "plate": proj(V(win, 40, 60))}}
json.dump(O, open(os.path.join(hh.S, "onepiece.json"), "w"))
print("one-piece: done", O["size"], O["volume"])
