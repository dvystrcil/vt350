# vt350#330, owner 2026-11-30: the slots 3+4 dock hanger REDESIGN CONCEPT (rev F), as a drafting sheet. Read-only.
# Cuts sections of the real keyslot plates and dock bar from a model, builds the proposed hanger (2 mm tongue between
# the plates, 44 mm front plate + keel on the bar's front face, 5 mm cap on its top) and writes the sections, a
# hidden-line front view (TechDraw.projectEx) and a few clearance numbers to <out>/dwg.json and <out>/dwg.txt.
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_hanger_concept/sections_fc.py
#   python3 cad/studies/dock_hanger_concept/drawing.py <dir> notes/reference/dock-hanger-concept.html
# The concept only: lite-87 builds the real part (cast treatment, checks, dock sweep).
import FreeCAD, Part, os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "cad/studies/dock_hanger_concept")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "platform/freecad")]
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
S = os.environ.get("DWG_OUT", "/tmp/vt350-dock-hanger-concept"); os.makedirs(S, exist_ok=True)
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/preview/vt350-lite-86-preview.FCStd"))
g = lambda lab: gshape([o for o in d.Objects if is_leaf(o) and o.Label.startswith(lab)][0])
p3, p4, bar = g("Dock Asembly(Mirror)001"), g("Dock Asembly, standoff pads left Dock slot 4 (L)"), g("2020 dock bar")
box = lambda x0, x1, y0, y1, z0, z1: Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
cyl = lambda r, p, dv, h: Part.makeCylinder(r, h, V(*p), V(*dv))
XA, XB = -203.42, -201.42; XC = (XA + XB) / 2
HOLES = [(y, z) for y in (-74.3, -65.3) for z in (385.3, 391.3, 469.3, 475.3)]
# proposed hanger: 2 mm tongue (the gap, plate outline in Y/Z) + front plate on the bar's front face
tongue = box(XA, XB, -100.53, -55.26, 381.3, 479.3)
front = box(XC - 22.0, XC + 22.0, -100.53, -95.53, 455.0, 499.3)
TOP_T = 5.0
topf = box(XC - 22.0, XC + 22.0, -100.53, -75.53, 499.3, 499.3 + TOP_T)      # owner 11-30: cap over the bar's top
# keel (owner 11-30 sketch): the front plate tapers down to the tongue, in the front-face plane
KB, KR = 386.3, 5.0
kp = Part.Face(Part.makePolygon([V(XC - 22.0, -100.53, 455.0), V(XC + 22.0, -100.53, 455.0), V(XC + KR, -100.53, KB), V(XC - KR, -100.53, KB), V(XC - 22.0, -100.53, 455.0)]))
keel = kp.extrude(V(0, 5.0, 0)).fuse(cyl(KR, (XC, -100.53, KB), (0, 1, 0), 5.0))
hang = tongue.fuse(front).fuse(topf).fuse(keel)
hang = hang.cut(cyl(2.75, (XC, -85.53, 498.0), (0, 0, 1), TOP_T + 3))
for y, z in HOLES: hang = hang.cut(cyl(1.7, (XA - 1, y, z), (1, 0, 0), 4))
for x in (-214.4, -190.4): hang = hang.cut(cyl(2.75, (x, -101.5, 489.3), (0, 1, 0), 7)).cut(cyl(4.6, (x, -101.5, 489.3), (0, 1, 0), 1 + 2.5))
hang = hang.removeSplitter()
# cast look on the front face's outline (owner 11-30): edges along Y (vertical in print, front face down) — R4 outside, R2 inside
def yline(e): return isinstance(e.Curve, Part.Line) and abs(abs(e.Curve.Direction.y) - 1) < 1e-6 and e.Length > 4
outs = [e for e in hang.Edges if yline(e) and abs(abs(e.BoundBox.Center.x - XC) - 22.0) < 1e-3]
ins = [e for e in hang.Edges if yline(e) and abs(e.BoundBox.Center.z - 455.0) < 1e-3 and abs(abs(e.BoundBox.Center.x - XC) - 1.0) < 1e-3]
nfil = (len(outs), len(ins))
def sel(sh, x_off, z):
    return [e for e in sh.Edges if yline(e) and abs(abs(e.BoundBox.Center.x - XC) - x_off) < 1e-3 and abs(e.BoundBox.Center.z - z) < 1e-3]
for x_off, z, r in ((22.0, 504.3, 4.0), (22.0, 455.0, 6.0)):
    es = sel(hang, x_off, z)
    try:
        f = hang.makeFillet(r, es)
        if f.isValid(): hang = f; nfil = nfil + (f"z{z} R{r} x{len(es)} ok",)
        else: nfil = nfil + (f"z{z} invalid",)
    except Exception as ex: nfil = nfil + (f"z{z} R{r}: {str(ex)[:40]}",)
# slot 3 plate (pair variant): heat-set holes -> 3.4 clearance + 5.8 counterbore 3.2 deep from its inner (pad) side
p3v = p3
for y, z in HOLES: p3v = p3v.cut(cyl(2.9, (-209.22 - 1, y, z), (1, 0, 0), 1 + 3.2))
kz = keel.BoundBox; kzone = Part.makeBox(kz.XLength + 4, 30, kz.ZLength + 4, V(kz.XMin - 2, -100.53, kz.ZMin - 2))
kn = []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True) or o.Label.startswith(("Dock pair", "2020 dock bar", "Dock Asembly")): continue
    try: sh = gshape(o)
    except Exception: continue
    if sh.isNull() or not sh.BoundBox.intersect(kzone.BoundBox): continue
    dd = sh.distToShape(keel)[0]
    if dd < 15: kn.append((o.Label[:50], round(dd, 2), round(sh.BoundBox.YMin, 1)))
kn.sort(key=lambda t: t[1])
hits = {"hanger x p3": hang.common(p3).Volume, "hanger x p4": hang.common(p4).Volume, "hanger x bar": hang.common(bar).Volume}
# what lies on the slot 3 inner face round each counterbore (pads would block a head)
cb = []
for y, z in HOLES:
    probe = cyl(2.9, (-217.2, y, z), (1, 0, 0), 217.2 - 209.22 - 0.05)
    cb.append(round(probe.common(p3).Volume, 2))
def sec(sh, n, val):
    ws = sh.slice(n, val); out = []
    for w in ws:
        pts = [tuple(round(c, 3) for c in p) for p in w.discretize(Deflection=0.02)]
        out.append(pts)
    return out
O = {"nfil": nfil, "hits": hits, "head_side_material": cb, "holes": HOLES}
for name, sh in (("p3", p3v), ("p4", p4), ("bar", bar), ("hang", hang)):
    O[name] = {"x": sec(sh, V(1, 0, 0), XC) if name in ("bar", "hang") else [],
               "x_beyond": sec(sh, V(1, 0, 0), -199.0) if name == "p4" else [],
               "z": sec(sh, V(0, 0, 1), 469.3), "y": sec(sh, V(0, 1, 0), -74.3), "yf": sec(sh, V(0, 1, 0), -98.0 if name == "hang" else -85.0)}
json.dump(O, open(f"{S}/dwg.json", "w"))

# ---- front view by hidden-line projection (TechDraw), with the screws
import TechDraw
scr = []
for y, z in HOLES:                       # M3x10 SHCS from slot 3's inner face: head 5.5x3 in the 3.2 counterbore
    x0 = -209.22 + 0.2
    scr.append(cyl(2.75, (x0, y, z), (1, 0, 0), 3.0).fuse(cyl(1.5, (x0 + 3.0, y, z), (1, 0, 0), 10.0)))
m5 = []
for x in (-214.4, -190.4):               # M5 SHCS: head 8.5x5, 2.5 in the counterbore; T-nut in the bar's front slot
    m5.append(cyl(4.25, (x, -103.03, 489.3), (0, 1, 0), 5.0).fuse(cyl(2.5, (x, -98.03, 489.3), (0, 1, 0), 10.0)))
topscr = cyl(4.25, (XC, -85.53, 499.3 + TOP_T), (0, 0, 1), 5.0).fuse(cyl(2.5, (XC, -85.53, 499.3 + TOP_T - 10.0), (0, 0, 1), 10.0))
m5.append(topscr)
# what else is up there: every visible solid near the flange + head
zone = topf.fuse(cyl(4.25, (XC, -85.53, 499.3 + TOP_T), (0, 0, 1), 5.0)).fuse(cyl(4.25, (XC, -85.53, 499.3 + TOP_T), (0, 0, 1), 15.0))
zb = zone.BoundBox; near = []
for o in d.Objects:
    if not is_leaf(o) or not getattr(o, "Visibility", True) or o.Label.startswith(("Dock pair", "2020 dock bar")): continue
    try: sh = gshape(o)
    except Exception: continue
    if sh.isNull() or not sh.BoundBox.intersect(zb): continue
    dd = sh.distToShape(zone)[0]
    if dd < 5: near.append((o.Label, round(dd, 2)))
O["above_bar"] = sorted(near, key=lambda t: t[1])
O["screws_x"] = None
barc = bar.common(box(-245, -165, -120, -40, 470, 510))
parts = {"p3": p3v, "p4": p4, "bar": barc, "hang": hang}
proj = {}
for name, sh in list(parts.items()) + [("m5_%d" % i, s) for i, s in enumerate(m5)]:
    pass
comp = Part.makeCompound([p3v, p4, barc, hang] + m5)
r = TechDraw.projectEx(comp, V(0, -1, 0))
def edges(c):
    out = []
    if c is None or c.isNull(): return out
    for e in c.Edges: out.append([(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.02)])
    return out
O["front_vis"] = edges(r[0]) + edges(r[1]) + edges(r[3])
O["front_hid"] = edges(r[5]) + edges(r[8])
O["screws_y"] = [s.slice(V(0, 1, 0), -74.3) and [[tuple(round(c, 3) for c in p) for p in w.discretize(Deflection=0.02)] for w in s.slice(V(0, 1, 0), -74.3)] for s in scr[:4]]
O["screws_z"] = [[[tuple(round(c, 3) for c in p) for p in w.discretize(Deflection=0.02)] for w in s.slice(V(0, 0, 1), 469.3)] for s in scr if abs(s.BoundBox.Center.z - 469.3) < 0.5]
O["topscr_x"] = [[tuple(round(c, 3) for c in p) for p in w.discretize(Deflection=0.02)] for w in topscr.slice(V(1, 0, 0), XC + 0.01)]
O["screws_x"] = [[[tuple(round(c, 3) for c in p) for p in w.discretize(Deflection=0.02)] for w in s.slice(V(1, 0, 0), XC)] for s in scr]
O["m5_x"] = []
json.dump(O, open(f"{S}/dwg.json", "w"))

open(f"{S}/dwg.txt", "w").write(json.dumps({"keel_near": kn[:12], "nfil": nfil, "hits": hits, "cb": cb, "above_bar": O["above_bar"]}))
