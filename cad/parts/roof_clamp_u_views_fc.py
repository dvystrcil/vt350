# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: the roof clamp's (U row) views for roof_clamp_u_drawing.py: the base and the cap, each in four views
# (front, top, right side, iso; third angle), hidden lines, from the print-prepared solids. Read-only.
#   ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/roof_clamp_u_views_fc.py
# In: $ROOF_CLAMP_HISTORY (default ~/Documents/VT350/parts/roof-clamp-u/roof_clamp_u_history.FCStd): Params,
#     Baked_Base, Baked_Cap (roof_clamp_u_fc.py writes it).
# Out: $DWG_OUT (default <its folder>/drawing)/roof_clamp_u_views.json: per part the views, the size, the volume;
#      the sheet's values (so the drawing's numbers are the file's); the assembly's iso.
# Frames (roof_clamp_u_fc.py): X across (tube -X, cable +X), Y back from the leg's line, Z up. The base's Z 0 is the
# roof's top (its print bed); the cap's Z 0 is its bottom, FL_T + CAP_LIFT over the base's Z 0.
import FreeCAD, TechDraw, os, json, traceback
V = FreeCAD.Vector
SRC = os.environ.get("ROOF_CLAMP_HISTORY", os.path.expanduser("~/Documents/VT350/parts/roof-clamp-u/roof_clamp_u_history.FCStd"))
OUT = os.environ.get("DWG_OUT", os.path.join(os.path.dirname(SRC), "drawing")); os.makedirs(OUT, exist_ok=True)
NAMES = ("TUBE_D", "CABLE_D", "BORE_CLR", "SPLIT", "FL_HW", "FL_Y0", "FL_Y1", "FL_T", "FL_R", "BLK_HW", "BLK_D", "CAP_D",
         "CL_H", "BLK_R", "CAP_LIFT", "M5_DX", "SLOT_DY", "M5_D", "M3_DX", "M3_Z", "M3_D", "M3_CB", "M3_CBD", "INS_D", "INS_HOLE")
try:
    d = FreeCAD.openDocument(SRC)
    sheet = d.getObject("Params")
    P = {n: float(getattr(sheet, n)) for n in NAMES}
    base = d.getObject("Baked_Base").Shape.copy(); cap = d.getObject("Baked_Cap").Shape.copy()
    VIEWS = {"front": (V(1, 0, 0), V(0, 0, 1)), "top": (V(1, 0, 0), V(0, 1, 0)), "right": (V(0, 1, 0), V(0, 0, 1))}
    w = V(1, -1, 1).normalize(); upz = V(0, 0, 1); vv = (upz - w * upz.dot(w)).normalize(); VIEWS["iso"] = (vv.cross(w), vv)

    def to_view(s, u, v):
        wv = u.cross(v)
        return s.transformGeometry(FreeCAD.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, wv.x, wv.y, wv.z, 0, 0, 0, 0, 1))

    def pts(c):
        if c is None or c.isNull(): return []
        return [[(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.01)] for e in c.Edges]

    def views(sh, names):
        o = {}
        for n in names:
            u, v = VIEWS[n]
            r = TechDraw.projectEx(to_view(sh, u, v), V(0, 0, 1))
            o[n] = {"vis": pts(r[0]) + pts(r[3]), "smooth": pts(r[1]), "hid": pts(r[5]) + pts(r[8])}
        return o

    O = {"source": os.path.basename(SRC), "params": P, "parts": {}}
    for nm, sh in (("base", base), ("cap", cap)):
        b = sh.BoundBox
        O["parts"][nm] = {"valid": sh.isValid(), "solids": len(sh.Solids), "volume": round(sh.Volume, 1),
                          "bb": [round(x, 2) for x in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)],
                          "views": views(sh, VIEWS)}
    asm = cap.copy(); asm.translate(V(0, 0, P["FL_T"] + P["CAP_LIFT"]))
    O["assembly"] = views(base.fuse(asm), ["iso"])["iso"]
    json.dump(O, open(os.path.join(OUT, "roof_clamp_u_views.json"), "w"))
    print("roof clamp views: ok", {k: (v["bb"], v["volume"]) for k, v in O["parts"].items()})
except Exception:
    traceback.print_exc()
finally:
    os._exit(0)
