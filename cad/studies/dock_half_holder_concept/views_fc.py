# vt350#330, owner 2026-12-01: "that drawing is not describing the entire shape of the part. lets try a quadrant
# drawing with top, side, front and isometric. choose a side which will provide the best detail".
# The slot 5 half holder alone (slots 1 and 2 take its mirror), by hidden-line projection (TechDraw.projectEx), third
# angle: top above the front, the RIGHT side (slot 5's outer face: the tongue and its M3 counterbores) right of it, and
# an isometric from the front, right and above. Writes <out>/views.json for drawing.py.
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/views_fc.py
import FreeCAD, Part, os, sys, json, math
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "cad/studies/dock_half_holder_concept")
sys.path.insert(0, _HERE)
os.environ["HALF_HOLDER_AS_LIB"] = "1"
import sections_fc as hh
import TechDraw
V = FreeCAD.Vector
SLOT = 5
plate = hh.gshape(hh.leaf(hh.SLOTS[SLOT][0]))
h, screws, m5, info = None, None, None, None
pb = plate.BoundBox; xo = pb.XMax
cap_out = hh.OUT_W
for o in hh.d.Objects:
    if hh.is_leaf(o) and o.Label.startswith("Dock bar end bracket"):
        eb = hh.gshape(o).BoundBox; gap = eb.XMin - xo
        if -0.5 < gap < hh.OUT_W + 0.5: cap_out = min(cap_out, round(gap - 0.5, 2))
h, screws, m5, info = hh.build(SLOT, plate, cap_out)
bb = h.BoundBox
# the part in its own frame: X 0 at the plate's outer face (+X outward), Y 0 at the front face (+Y back), Z 0 at the foot
h.translate(V(-xo, -hh.YF, -bb.ZMin))
info["z0"] = bb.ZMin
# view frames: u right, v up, w toward the viewer
VIEWS = {"front": (V(1, 0, 0), V(0, 0, 1)), "top": (V(1, 0, 0), V(0, 1, 0)), "right": (V(0, 1, 0), V(0, 0, 1))}
w = V(1, -1, 1).normalize(); up = V(0, 0, 1); vv = (up - w * up.dot(w)).normalize(); VIEWS["iso"] = (vv.cross(w), vv)


def to_view(sh, u, v):
    """rotate sh so that u -> +X, v -> +Y, w = u x v -> +Z (the viewer)"""
    wv = u.cross(v)
    m = FreeCAD.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, wv.x, wv.y, wv.z, 0, 0, 0, 0, 1)
    return sh.transformGeometry(m)


def pts(c):
    if c is None or c.isNull(): return []
    return [[(p.x, p.y) for p in e.discretize(Deflection=0.02)] for e in c.Edges]


O = {"info": {k: (v if not isinstance(v, float) else round(v, 3)) for k, v in info.items() if k != "holes"},
     "holes": [[round(y - hh.YF, 3), round(z - bb.ZMin, 3)] for y, z in info["holes"]], "views": {},
     "size": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)], "volume": round(h.Volume, 1)}
for name, (u, v) in VIEWS.items():
    t = to_view(h, u, v); tb = t.BoundBox
    r = TechDraw.projectEx(t, V(0, 0, 1))
    vis = pts(r[0]) + pts(r[3]); smooth = pts(r[1]); hid = pts(r[5]) + pts(r[8])
    # projectEx's 2D frame: find the axis swap / flips that put its points on the rotated part's X and Y ranges
    allp = [p for w_ in vis for p in w_]
    ax = (min(p[0] for p in allp), max(p[0] for p in allp)); ay = (min(p[1] for p in allp), max(p[1] for p in allp))
    best = None
    for sw in (False, True):
        for fx in (1, -1):
            for fy in (1, -1):
                rx, ry = (ay, ax) if sw else (ax, ay)
                rx = sorted((fx * rx[0], fx * rx[1])); ry = sorted((fy * ry[0], fy * ry[1]))
                e = abs(rx[0] - tb.XMin) + abs(rx[1] - tb.XMax) + abs(ry[0] - tb.YMin) + abs(ry[1] - tb.YMax)
                if best is None or e < best[0]: best = (e, sw, fx, fy)
    e, sw, fx, fy = best
    f = lambda p: ((fx * (p[1] if sw else p[0])), (fy * (p[0] if sw else p[1])))
    conv = lambda ws: [[tuple(round(c, 3) for c in f(p)) for p in w_] for w_ in ws]
    O["views"][name] = {"vis": conv(vis), "smooth": conv(smooth), "hid": conv(hid), "fit_err": round(e, 3),
                        "box": [round(tb.XMin, 3), round(tb.XMax, 3), round(tb.YMin, 3), round(tb.YMax, 3)]}
    print(name, "frame", sw, fx, fy, "err", round(e, 3), "edges", len(vis), len(hid))
# ---- the isometric assembly (owner 2026-12-01: "an isometric assembly view which includes the bolts, extrusion and
# dock"): the holder, slot 5's keyslot plate, the bar out to its end, the 4 M3 and 2 M5 screws with their T-nuts
def socket(head_end, d, af, depth):
    """a hex socket in a cap screw's head: across flats af, from head_end along d (into the head)"""
    import Part as P
    n = d.normalize(); a = V(1, 0, 0) if abs(n.x) < 0.9 else V(0, 1, 0); e1 = n.cross(a).normalize(); e2 = n.cross(e1)
    r = af / math.sqrt(3)
    pts = [head_end + e1 * (r * math.cos(math.radians(60 * k))) + e2 * (r * math.sin(math.radians(60 * k))) for k in range(7)]
    return P.Face(P.makePolygon(pts)).extrude(n * depth)


B = hh.B; T = V(-xo, -hh.YF, -bb.ZMin)
zs, ys = (B.ZMin + B.ZMax) / 2, (B.YMin + B.YMax) / 2
fx = info["xo"] + info["s"] * info["uf"]; tx = info["xo"] + info["s"] * info["ut"]
m3s = []
for sc in screws:
    c = sc.Solids[0] if sc.Solids else sc
    hb = c.BoundBox; head = V(hb.XMax, (hb.YMin + hb.YMax) / 2, (hb.ZMin + hb.ZMax) / 2)     # slot 5: heads outboard, +X
    m3s.append(sc.cut(socket(head + V(0.01, 0, 0), V(-1, 0, 0), 2.5, 2.0)))
fm5 = m5[0].cut(socket(V(fx, hh.YF + hh.CB5_D - 5.0 - 0.01, zs), V(0, 1, 0), 4.0, 3.0))
tm5 = m5[1].cut(socket(V(tx, ys, B.ZMax + hh.CAP_T - hh.CB5_D + 0.01), V(0, 0, -1), 4.0, 3.0))
LIP, NW, NL, NT = 2.0, 7.4, 10.0, 3.0
nut_f = hh.box(fx - NL / 2, fx + NL / 2, B.YMin + LIP, B.YMin + LIP + NT, zs - NW / 2, zs + NW / 2).cut(hh.cyl(2.5, (fx, B.YMin, zs), (0, 1, 0), 8))
nut_t = hh.box(tx - NL / 2, tx + NL / 2, ys - NW / 2, ys + NW / 2, B.ZMax - LIP - NT, B.ZMax - LIP).cut(hh.cyl(2.5, (tx, ys, B.ZMax - 8), (0, 0, 1), 8))
# the bar broken off at the tongue's outer face: past it, the bar hides the tongue and its 4 M3 heads from above
barc = hh.bar.common(hh.box(info["xi"] - 30, xo + hh.TONGUE_T, B.YMin - 1, B.YMax + 1, B.ZMin - 1, B.ZMax + 1))
parts = [("hold", h.copy())]       # h is already in the part frame
for name, sh in [("plate", plate), ("bar", barc), ("m3", Part.makeCompound(m3s)), ("m5", Part.makeCompound([fm5, tm5])),
                 ("nut", Part.makeCompound([nut_f, nut_t]))]:
    sh = sh.copy(); sh.translate(T); parts.append((name, sh))
u, v = VIEWS["iso"]
comp = to_view(Part.makeCompound([sh for _, sh in parts]), u, v)
r = TechDraw.projectEx(comp, V(0, 0, 1))
vis = pts(r[0]) + pts(r[3]); smooth = pts(r[1])
# which part each visible edge belongs to: each part's own projection (all its edges) hashed on a 0.25 mm grid
G_ = 0.25
own = {}
for name, sh in parts:
    rr = TechDraw.projectEx(to_view(sh, u, v), V(0, 0, 1))
    cells = set()
    for k in (0, 1, 3):          # visible edges only: a hidden edge of one part can land on another's visible one
        for w_ in pts(rr[k]):
            for p in w_: cells.add((round(p[0] / G_), round(p[1] / G_)))
    own[name] = cells
def who(w_):
    best = ("?", 0)
    for name, cells in own.items():
        n = sum(1 for p in w_ if any((round(p[0] / G_) + i, round(p[1] / G_) + j) in cells for i in (-1, 0, 1) for j in (-1, 0, 1)))
        if n > best[1]: best = (name, n)
    return best[0]
rnd = lambda ws: [[(round(p[0], 3), round(p[1], 3)) for p in w_] for w_ in ws]
O["assy"] = {"vis": [(who(w_), w_) for w_ in rnd(vis)], "smooth": [(who(w_), w_) for w_ in rnd(smooth)], "balloons": {}}
def proj(p): return (round(p.dot(u), 3), round(p.dot(v), 3))
O["assy"]["balloons"] = {
    "hold": proj(V(-3, 3, 60)), "plate": proj(V(0, 25, 40)),
    "m3": proj(V(hh.TONGUE_T - 0.2, info["holes"][1][0] - hh.YF + 1.5, info["holes"][1][1] - bb.ZMin)),
    "m5": proj(V(fx - xo, hh.YF - hh.YF + 0.2, zs - bb.ZMin)), "bar": proj(V(-40, 6, (B.ZMin + B.ZMax) / 2 - bb.ZMin)),
    "nut": proj(V(tx - xo + 2.5, ys - hh.YF, B.ZMax + hh.CAP_T - hh.CB5_D - bb.ZMin))}
print("assy edges", len(vis), {n: sum(1 for k, _ in O["assy"]["vis"] if k == n) for n, _ in parts})
json.dump(O, open(os.path.join(hh.S, "views.json"), "w"))
print("half-holder views: done", O["size"])
