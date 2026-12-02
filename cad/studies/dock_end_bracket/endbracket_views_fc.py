# vt350#330 (owner 2026-12-02: "I want to see this corner holder ... a quadrant drawing"): the four views of a dock bar
# end bracket (lite-32's corner bracket, cast in lite-86) for endbracket_drawing.py. Read-only.
#   VT350_MODEL=<lite-N.FCStd> [END=left|right] DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_end_bracket/endbracket_views_fc.py
# Writes <DWG_OUT>/endbracket.json: the hidden-line views (front, top, right, iso; third angle), the bores, the size.
# Frame: X 0 at the face on the upright, Y 0 at the front, Z 0 on the bar's top (the print bed: it prints standing as
# fitted, lite-86). The right-hand bracket is drawn mirrored, as the left.
import FreeCAD, Part, TechDraw, os, sys, json, math, traceback
R = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(R, "platform/freecad")]
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
END = os.environ.get("END", "left"); OUT = os.environ["DWG_OUT"]; os.makedirs(OUT, exist_ok=True)
LABEL = f"Dock bar end bracket ({END})"
try:
    d = FreeCAD.openDocument(os.environ["VT350_MODEL"])
    obs = [o for o in d.Objects if is_leaf(o) and o.Label == LABEL]
    if len(obs) != 1: raise RuntimeError(f"{LABEL}: {len(obs)} objects")
    sh = gshape(obs[0]).copy(); bb = sh.BoundBox
    up_face = [o for o in d.Objects if is_leaf(o) and o.Label.startswith("2020 dock bar")]
    bar = gshape(up_face[0]).BoundBox if up_face else None
    if END == "left": sh.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    else:
        sh.translate(V(-bb.XMax, -bb.YMin, -bb.ZMin)); sh = sh.mirror(V(0, 0, 0), V(1, 0, 0))
    P = sh; pb = P.BoundBox
    VIEWS = {"front": (V(1, 0, 0), V(0, 0, 1)), "top": (V(1, 0, 0), V(0, 1, 0)), "right": (V(0, 1, 0), V(0, 0, 1))}
    w = V(1, -1, 1).normalize(); upz = V(0, 0, 1); vv = (upz - w * upz.dot(w)).normalize(); VIEWS["iso"] = (vv.cross(w), vv)
    def to_view(s, u, v):
        wv = u.cross(v)
        return s.transformGeometry(FreeCAD.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, wv.x, wv.y, wv.z, 0, 0, 0, 0, 1))
    def pts(c):
        if c is None or c.isNull(): return []
        return [[(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.02)] for e in c.Edges]
    O = {"label": LABEL, "model": os.path.basename(os.environ["VT350_MODEL"]), "valid": P.isValid(), "solids": len(P.Solids),
         "size": [round(pb.XLength, 2), round(pb.YLength, 2), round(pb.ZLength, 2)], "volume": round(P.Volume, 1), "views": {}, "bores": []}
    for name, (u, v) in VIEWS.items():
        r = TechDraw.projectEx(to_view(P, u, v), V(0, 0, 1))
        O["views"][name] = {"vis": pts(r[0]) + pts(r[3]), "smooth": pts(r[1]), "hid": pts(r[5]) + pts(r[8])}
    # the bores: concave cylinders wrapping > 200 deg, by axis and radius (once per bore)
    seen = []
    for f in P.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cylinder) or f.Orientation != "Reversed" and False: continue
        if not isinstance(s, Part.Cylinder): continue
        a = s.Axis; c = s.Center; r = s.Radius
        u0, u1, _, _ = f.ParameterRange
        if (u1 - u0) < math.radians(200): continue
        # concave: the normal points at the axis
        p = f.valueAt((u0 + u1) / 2, (f.ParameterRange[2] + f.ParameterRange[3]) / 2); n = f.normalAt((u0 + u1) / 2, (f.ParameterRange[2] + f.ParameterRange[3]) / 2)
        to_axis = (c + a * (p - c).dot(a)) - p
        if n.dot(to_axis) <= 0: continue
        fb = f.BoundBox; mid = V((fb.XMin + fb.XMax) / 2, (fb.YMin + fb.YMax) / 2, (fb.ZMin + fb.ZMax) / 2)
        ax = max(range(3), key=lambda k: abs((a.x, a.y, a.z)[k]))
        key = (ax, round(r, 2), tuple(round(x, 1) for k, x in enumerate((mid.x, mid.y, mid.z)) if k != ax))
        if key in seen: continue
        seen.append(key)
        O["bores"].append({"axis": "XYZ"[ax], "d": round(2 * r, 2), "centre": [round(mid.x, 2), round(mid.y, 2), round(mid.z, 2)],
                           "span": [round((fb.XMin, fb.YMin, fb.ZMin)[ax], 2), round((fb.XMax, fb.YMax, fb.ZMax)[ax], 2)]})
    json.dump(O, open(os.path.join(OUT, "endbracket.json"), "w"))
    P.exportStl(os.path.join(OUT, f"endbracket-{END}.stl"))
    print("endbracket views: ok", O["size"], O["volume"], O["bores"])
except Exception:
    traceback.print_exc()
finally:
    os._exit(0)
