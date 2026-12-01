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
json.dump(O, open(os.path.join(hh.S, "views.json"), "w"))
print("half-holder views: done", O["size"])
