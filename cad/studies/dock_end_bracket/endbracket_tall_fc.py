# vt350#330 (owner 2026-12-02): the dock bar end bracket's one M5 into the upright is a pivot: both ends' screws lie on
# one line along X, so the whole tool bar can swivel forward about them. Owner chose "A": a taller wall on the upright
# with TWO M5s + T-nuts one above the other in its inner slot (the slot holds both T-nuts, so the wall can't turn; both
# still slide in Z for the bar's height). Read-only study: builds both end brackets as lite-32 does (end_bracket()),
# the wall WALL_H tall with bores at Z_BORES, #364's shallow point on the bores that lie flat in print, then lite-86's
# cast treatment; checks; writes the views (as endbracket_views_fc.py) for endbracket_drawing.py.
#   VT350_MODEL=<lite-N.FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_end_bracket/endbracket_tall_fc.py
# ENDBRACKET_AS_LIB=1: build only (`new`: {"left": shape, "right": shape} in model coordinates, `checks`), for a pass.
import FreeCAD, Part, TechDraw, os, sys, json, math, traceback
R = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(R, "platform/freecad"), os.path.join(R, "cad/passes")]
os.environ.setdefault("LITE86_AS_LIB", "1")
from linkgeo import gshape, is_leaf
import preflight
import teardrop as td
import lite86_dock_cast as l86
V = FreeCAD.Vector
END_T, END_L = 5.0, 22.0            # lite-32's wall/floor thickness and the floor's length along the bar
WALL_H = 46.0                       # the wall on the upright, up from the bar's top (lite-32: 20)
Z_BORES = (12.5, 37.5)              # the two M5s into the upright's slot, up from the bar's top (lite-32: one, at 12.5)
GUSSET_H = 20.0                     # the front gusset stays lite-32's height
# owner 2026-12-02: "hook over the tool bar and have another t-nut there": a lip down the bar's front face, an M5 into
# its front slot. Left only: on the right, slot 5's front plate sits on the same stretch of the bar's front face, 10 mm
# from the end (the lip overlapped its bracket by 923 mm3), so slot 5's one piece is the right end's hook (owner: "yes")
HOOK_SIDES = os.environ.get("ENDBRACKET_HOOK", "left").split(",")
HOOK = "left" in HOOK_SIDES
LIP_T = 10.0                        # the lip's thickness: the docks' front plate, so its M5 sits flush in the same
                                    # counterbore (D9.5 x 5.2) and its face lines up with the one pieces' fronts
CB_R, CB_D = 4.75, 5.2              # lite-87's flush M5 counterbore
# the print orientation (owner 2026-12-02, marking the face on the upright: "the new positioning on the plate"): on that
# face, so its two M5s print upright and round; ENDBRACKET_UP=z is lite-86's, standing on the floor
UP_MODE = os.environ.get("ENDBRACKET_UP", "wall")
TD = td.profile(os.path.join(R, "cad/data/print-profile.json"))
OUT = os.environ.get("DWG_OUT")
LIB = bool(os.environ.get("ENDBRACKET_AS_LIB"))
checks, new, notes, geo = {}, {}, [], {}   # geo: where each bracket sits, for a pass to place its fasteners


def bx(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), V(min(x0, x1), min(y0, y1), min(z0, z1)))


d = FreeCAD.openDocument(os.environ["VT350_MODEL"])
leaves = [o for o in d.Objects if is_leaf(o)]
lab = lambda s: [o for o in leaves if o.Label.startswith(s)]
bar = gshape(lab("2020 dock bar")[0]).BoundBox
for side, o in (("left", +1), ("right", -1)):
    old = gshape(lab(f"Dock bar end bracket ({side})")[0]); ob = old.BoundBox
    xf = ob.XMin if o > 0 else ob.XMax
    vy = (ob.YMin, ob.YMin + 20.0)      # lite-32: the wall spans the upright's 20 mm face (Y -110..-90 in lite-87)
    z0 = bar.ZMax; yc = (vy[0] + vy[1]) / 2
    geo[side] = dict(o=o, xf=xf, yc=yc, z0=z0, hook=side in HOOK_SIDES)
    s = bx(xf, xf + o * END_T, vy[0], vy[1], z0, z0 + WALL_H)                       # the wall on the upright
    s = s.fuse(bx(xf, xf + o * END_L, vy[0], ob.YMax, z0, z0 + END_T))              # the floor on the bar's top
    s = s.fuse(bx(xf, xf + o * END_L, vy[0], vy[0] + END_T, z0, z0 + GUSSET_H))     # the front gusset
    for zb in Z_BORES:
        a = V(o, 0, 0)
        s = s.cut(Part.makeCylinder(2.75, END_T + 2, V(xf - o, yc, z0 + zb), a))
    s = s.cut(Part.makeCylinder(2.75, END_T + 2, V(xf + o * (END_L - 8), (bar.YMin + bar.YMax) / 2, z0 - 1), V(0, 0, 1)))
    if side in HOOK_SIDES:
        yl = bar.YMin; xm = xf + o * END_L / 2; zm = (bar.ZMin + bar.ZMax) / 2
        s = s.fuse(bx(xf, xf + o * END_L, yl - LIP_T, yl, bar.ZMin, z0 + END_T))        # the lip, the floor's width
        s = s.cut(Part.makeCylinder(2.75, LIP_T + 2, V(xm, yl - LIP_T - 1, zm), V(0, 1, 0)))
        s = s.cut(Part.makeCylinder(CB_R, CB_D + 1, V(xm, yl - LIP_T - 1, zm), V(0, 1, 0)))
    s = s.removeSplitter()
    up = V(o, 0, 0) if UP_MODE == "wall" else V(0, 0, 1)
    s, rep = td.teardrop(s, up, **TD)
    nb = []
    for x in leaves:
        if x.Label.startswith("Dock bar end bracket"): continue
        try: sh = gshape(x)
        except Exception: continue
        if sh.BoundBox.intersect(s.BoundBox) and l86.box_gap(sh.BoundBox, s.BoundBox) < l86.NEAR: nb.append((x.Label, sh))
    lines = []
    out, info = l86.cast(s, up, [sh for _, sh in nb], log=lines)
    sharp, milled, stubs = l86.convex_sharp(out, [sh for _, sh in nb])
    hits = []
    for lbl, sh in nb:
        try: v = out.common(sh).Volume
        except Exception: v = -1.0
        if v > l86.CONTACT_TOL: hits.append((lbl[:60], round(v, 3)))
    old_hits = []
    for lbl, sh in nb:
        try: v = old.common(sh).Volume
        except Exception: v = -1.0
        if v > l86.CONTACT_TOL: old_hits.append((lbl[:60], round(v, 3)))
    checks[side] = {"tol_max": round(out.getTolerance(1), 4), "box": [round(out.BoundBox.XLength, 2), round(out.BoundBox.YLength, 2), round(out.BoundBox.ZLength, 2)],
                    "box_optimal": [round(x, 2) for x in (out.optimalBoundingBox().XLength, out.optimalBoundingBox().YLength, out.optimalBoundingBox().ZLength)],
                    "valid": out.isValid(), "solids": len(out.Solids), "volume": round(out.Volume, 1), "old_volume": round(old.Volume, 1),
                    "bores": [(r_["kind"], r_["action"], r_["r"]) for r_ in rep], "missing_points": len(td.missing(out, up, **TD)),
                    "seats": len(l86.heads(out)), "sharp": len(sharp), "stubs": len(stubs), "failed": info["failed"][:6],
                    "overlaps": hits, "old_overlaps": old_hits, "neighbours": [lbl[:60] for lbl, _ in nb]}
    notes.append((side, lines))
    new[side] = out
    print(side, json.dumps(checks[side]), flush=True)
    for ln in lines: print("  ", ln, flush=True)

if not LIB and OUT:
    os.makedirs(OUT, exist_ok=True)
    # optimalBoundingBox: the cast part's BoundBox came out 160.9 x 73.9 x 79.8 for a 22 x 34.5 x 46 part (loose
    # tolerances from the fillets), which put the views off the frame and the sizes wrong
    P = new["left"].copy(); bb = P.optimalBoundingBox(); P.translate(V(-bb.XMin, -bb.YMin, -bar.ZMax)); pb = P.optimalBoundingBox()
    VIEWS = {"front": (V(1, 0, 0), V(0, 0, 1)), "top": (V(1, 0, 0), V(0, 1, 0)), "right": (V(0, 1, 0), V(0, 0, 1))}
    w = V(1, -1, 1).normalize(); upz = V(0, 0, 1); vv = (upz - w * upz.dot(w)).normalize(); VIEWS["iso"] = (vv.cross(w), vv)
    def to_view(sh, u, v):
        wv = u.cross(v)
        return sh.transformGeometry(FreeCAD.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, wv.x, wv.y, wv.z, 0, 0, 0, 0, 1))
    def pts(c):
        if c is None or c.isNull(): return []
        return [[(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.02)] for e in c.Edges]
    O = {"label": "Dock bar end bracket (left), tall wall (study)", "model": os.path.basename(os.environ["VT350_MODEL"]), "valid": P.isValid(),
         "solids": len(P.Solids), "size": [round(pb.XLength, 2), round(pb.YLength, 2), round(pb.ZLength, 2)], "volume": round(P.Volume, 1),
         "views": {}, "checks": checks, "wall_h": WALL_H, "z_bores": Z_BORES,
         "bores": [{"axis": "X", "d": 5.5, "centre": [2.5, 10.0, zb], "span": [0.0, END_T]} for zb in Z_BORES]
                  + [{"axis": "Z", "d": 5.5, "centre": [END_L - 8, round((bar.YMin + bar.YMax) / 2 - bb.YMin, 2), 2.5], "span": [0.0, END_T]}]
                  + ([{"axis": "Y", "d": 5.5, "cb": [2 * CB_R, CB_D], "centre": [END_L / 2, round(bar.YMin - LIP_T / 2 - bb.YMin, 2), round((bar.ZMin + bar.ZMax) / 2 - bar.ZMax, 2)],
                       "span": [round(bar.YMin - LIP_T - bb.YMin, 2), round(bar.YMin - bb.YMin, 2)]}] if HOOK else []),
         "z_min": round(pb.ZMin, 2), "up_mode": UP_MODE, "hook": HOOK, "lip_t": LIP_T}
    for name, (u, v) in VIEWS.items():
        r = TechDraw.projectEx(to_view(P, u, v), V(0, 0, 1))
        O["views"][name] = {"vis": pts(r[0]) + pts(r[3]), "smooth": pts(r[1]), "hid": pts(r[5]) + pts(r[8])}
    json.dump(O, open(os.path.join(OUT, "endbracket.json"), "w"))
    for k, sh in new.items(): sh.exportBrep(os.path.join(OUT, f"endbracket-tall-{k}.brep"))
    P.exportStl(os.path.join(OUT, "endbracket-tall-left.stl"))
    print("written", OUT, flush=True)
if not LIB: os._exit(0)
