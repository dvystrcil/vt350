# vt350#330, owner 2026-12-01: the half holders for slots 1, 2 and 5 (option A of the 2026-12-01 comment), as a
# drafting sheet, like the slots 3+4 pair's (cad/studies/dock_hanger_concept). Read-only: builds the proposed holder
# for each slot from the real keyslot plate and dock bar, checks it against every visible part near it, and writes the
# sections, a hidden-line front view and the clearances to <out>/dwg.json.
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/sections_fc.py
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/views_fc.py   (the part alone, four views)
#   python3 cad/studies/dock_half_holder_concept/drawing.py <dir> notes/reference/dock-half-holder-concept.html
# Option A: the pair hanger's top half. A 10 mm front plate on the bar's front face (flush M5), a 10 mm cap on the
# bar's top (flush M5), and a 6 mm tongue beside the plate's outer face, ONLY over the plate's top 4 M3 holes, because
# below Z ~459 the Y belt's front idler stack (slots 1, 5) or the parked duct (slot 2) is within 2 mm. The KEEL runs
# down in front of the plate's own front edge to its foot and touches it, so it braces the plate. The concept only:
# lite-88 builds the real part (cast treatment, checks, dock sweep).
import FreeCAD, Part, os, sys, json
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "cad/studies/dock_half_holder_concept")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "platform/freecad")]
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
S = os.environ.get("DWG_OUT", "/tmp/vt350-dock-half-holder-concept"); os.makedirs(S, exist_ok=True)
d = FreeCAD.openDocument(os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/preview/vt350-lite-87-preview.FCStd"))
leaf = lambda lab: [o for o in d.Objects if is_leaf(o) and o.Label.startswith(lab)][0]
bar = gshape(leaf("2020 dock bar"))
SLOTS = {1: ("Dock Asembly, standoff pads left (MadMax", "Dock bracket slot 1", +1),
         2: ("Dock Asembly, standoff pads left Dock slot 2", "Dock bracket slot 2", +1),
         5: ("Dock Asembly, standoff pads right", "Dock bracket slot 5", -1)}
TONGUE_T, FRONT_T, CAP_T = 6.0, 10.0, 10.0
TONGUE_Z0 = 461.0           # the tongue's foot: the top 4 M3 holes (Z 469.3, 475.3) less the counterbore, and 2.5 mm
                            # over the idler stack's top (VT9-FIA, Z 458.5)
OUT_W = 10.0                # the front plate reaches this far outside the plate's outer face (the tongue + 4 for R4)
CB3_R, CB3_D, M3_CL = 2.9, 3.2, 1.7
CB5_R, CB5_D, M5_CL = 4.75, 5.2, 2.75
KEEL_R = 4.0                # the keel's foot corners
box = lambda x0, x1, y0, y1, z0, z1: Part.makeBox(abs(x1 - x0), y1 - y0, z1 - z0, V(min(x0, x1), y0, z0))
cyl = lambda r, p, dv, h: Part.makeCylinder(r, h, V(*p), V(*dv))
B = bar.BoundBox
YF = B.YMin - FRONT_T       # the front face: the print bed, as on the pair hanger


def m3_top_holes(sh):
    out = set()
    for f in sh.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - 2.35) < 0.01 and abs(abs(s.Axis.x) - 1) < 1e-6:
            c = f.BoundBox.Center
            if c.z > 460: out.add((round(c.y, 2), round(c.z, 2)))
    return sorted(out)


def build(slot, plate, cap_out):
    """option A for one slot. u = s * (x - xo): 0 at the plate's outer face, + into the plate, - outward"""
    pb = plate.BoundBox; s = SLOTS[slot][2]
    xo = pb.XMin if s > 0 else pb.XMax; xi = pb.XMax if s > 0 else pb.XMin
    X = lambda u: xo + s * u
    win = abs(xi - xo)
    tongue = box(X(-TONGUE_T), X(0), YF, pb.YMax, TONGUE_Z0, pb.ZMax)
    front = box(X(-OUT_W), X(win), YF, B.YMin, TONGUE_Z0, B.ZMax)
    cap = box(X(-cap_out), X(win), YF, B.YMax, B.ZMax, B.ZMax + CAP_T)
    keel = box(X(0), X(win), YF, pb.YMin, pb.ZMin, TONGUE_Z0 + 1)        # in front of the plate's own front edge
    h = tongue.fuse(front).fuse(cap).fuse(keel).removeSplitter()
    holes = m3_top_holes(plate)
    for y, z in holes:
        h = h.cut(cyl(M3_CL, (X(-TONGUE_T - 1), y, z), (s, 0, 0), TONGUE_T + 2))
        h = h.cut(cyl(CB3_R, (X(-TONGUE_T - 1), y, z), (s, 0, 0), CB3_D + 1))
    zs, ys = (B.ZMin + B.ZMax) / 2, (B.YMin + B.YMax) / 2
    uf = (win - OUT_W) / 2; ut = (win - cap_out) / 2           # the M5s on the front plate's and the cap's middle
    h = h.cut(cyl(M5_CL, (X(uf), YF - 1, zs), (0, 1, 0), FRONT_T + 2)).cut(cyl(CB5_R, (X(uf), YF - 1, zs), (0, 1, 0), CB5_D + 1))
    zt = B.ZMax + CAP_T
    h = h.cut(cyl(M5_CL, (X(ut), ys, B.ZMax - 1), (0, 0, 1), CAP_T + 2)).cut(cyl(CB5_R, (X(ut), ys, zt - CB5_D), (0, 0, 1), CB5_D + 1))
    # the front face's outline (edges along Y, vertical in print): R4 at the outside corners and the keel's foot
    def yl(e): return isinstance(e.Curve, Part.Line) and abs(abs(e.Curve.Direction.y) - 1) < 1e-6 and e.Length > 4
    corners = [e for e in h.Edges if yl(e) and abs(e.BoundBox.Center.y - (YF + e.Length / 2)) < 1e-3
               and (abs(e.BoundBox.Center.z - zt) < 1e-3 or abs(e.BoundBox.Center.z - pb.ZMin) < 1e-3
                    or (abs(e.BoundBox.Center.z - TONGUE_Z0) < 1e-3 and abs(e.BoundBox.Center.x - X(-OUT_W)) < 1e-3))]
    try:
        f = h.makeFillet(KEEL_R, corners)
        if f.isValid(): h = f
    except Exception: pass
    screws = []
    for y, z in holes:      # M3x8 SHCS: head flush in the counterbore, 4.8 mm into the plate's heat-set
        x0 = X(-TONGUE_T + CB3_D)
        screws.append(cyl(2.75, (X(-TONGUE_T + CB3_D - 3.0), y, z), (s, 0, 0), 3.0).fuse(cyl(1.5, (x0, y, z), (s, 0, 0), 8.0)))
    m5 = [cyl(4.25, (X(uf), YF + CB5_D - 5.0, zs), (0, 1, 0), 5.0).fuse(cyl(2.5, (X(uf), YF + CB5_D, zs), (0, 1, 0), 10.0)),
          cyl(4.25, (X(ut), ys, zt - CB5_D), (0, 0, 1), 5.0).fuse(cyl(2.5, (X(ut), ys, zt - CB5_D - 10.0), (0, 0, 1), 10.0))]
    return h, screws, m5, dict(xo=xo, xi=xi, s=s, win=win, uf=uf, ut=ut, holes=holes, cap_out=cap_out)


def near_parts(shape, skip, lim=6.0):
    bb = shape.BoundBox; bb.enlarge(lim)
    out = []
    for o in d.Objects:
        if not is_leaf(o) or not getattr(o, "Visibility", True) or any(o.Label.startswith(k) for k in skip): continue
        try: sh = gshape(o)
        except Exception: continue
        if sh.isNull() or not sh.BoundBox.intersect(bb): continue
        dd = sh.distToShape(shape)
        if dd[0] < lim:
            p = dd[1][0][1]
            out.append((o.Label[:60], round(dd[0], 2), round(sh.common(shape).Volume, 3), [round(p.x, 1), round(p.y, 1), round(p.z, 1)]))
    return sorted(out, key=lambda t: t[1])


def sec(sh, n, val):
    return [[tuple(round(c, 3) for c in p) for p in w.discretize(Deflection=0.02)] for w in sh.slice(n, val)]


import TechDraw
def edges(c):
    if c is None or c.isNull(): return []
    return [[(round(p.x, 3), round(p.y, 3)) for p in e.discretize(Deflection=0.03)] for e in c.Edges]


if os.environ.get("HALF_HOLDER_AS_LIB") != "1":       # views_fc.py imports build() and the model
    O = {"yf": YF, "bar": [B.XMin, B.XMax, B.YMin, B.YMax, B.ZMin, B.ZMax], "slots": {}}
    for slot, (pl, old, s) in SLOTS.items():
        plate = gshape(leaf(pl))
        # the cap reaches past the outer face as far as the bar's end bracket allows (slots 1, 5) or as the front plate
        # (the end bracket sits on the bar's top; its front lip overhangs the front plate, whose top face meets its underside)
        cap_out = OUT_W
        pb = plate.BoundBox; xo = pb.XMin if s > 0 else pb.XMax
        for o in d.Objects:
            if not (is_leaf(o) and o.Label.startswith("Dock bar end bracket")): continue
            eb = gshape(o).BoundBox
            gap = (xo - eb.XMax) if s > 0 else (eb.XMin - xo)         # the end bracket's inner face, outside the plate
            if -0.5 < gap < OUT_W + 0.5 and eb.ZMin >= B.ZMax - 0.01: cap_out = min(cap_out, round(gap - 0.5, 2))
        h, screws, m5, info = build(slot, plate, cap_out)
        endb_hit = sum(gshape(o).common(h).Volume for o in d.Objects if is_leaf(o) and o.Label.startswith("Dock bar end bracket"))
        skip = ("Dock bracket slot %d" % slot, pl, "2020 dock bar")
        near = near_parts(h, skip)
        xs = info["xo"] - info["s"] * TONGUE_T / 2         # the tongue's middle plane
        xk = info["xo"] + info["s"] * info["win"] / 2       # the keel's middle plane
        # what the tongue would meet if it ran the plate's full height (options B, and why A stops): the room beside the
        # plate's outer face, per band of Z
        room = []
        for z0, z1 in ((381.3, 417.0), (417.0, 459.0), (459.0, 479.3)):
            slab = box(info["xo"] - info["s"] * 15, info["xo"], YF, plate.BoundBox.YMax, z0, z1)
            best = (15.0, "")
            for o in d.Objects:
                if not is_leaf(o) or not getattr(o, "Visibility", True) or any(o.Label.startswith(k) for k in skip + ("Dock pair",)): continue
                try: sh = gshape(o)
                except Exception: continue
                if sh.isNull() or not sh.BoundBox.intersect(slab.BoundBox): continue
                c = sh.common(slab)
                if c.Volume < 1e-4: continue
                r = (info["xo"] - c.BoundBox.XMax) if s > 0 else (c.BoundBox.XMin - info["xo"])
                if r < best[0]: best = (round(r, 2), o.Label[:50])
            room.append([z0, z1, best[0], best[1]])
        ctx = []          # context drawn thin in the sections: the idler stack / duct / end bracket nearby
        zone = box(info["xo"] - s * 18, info["xi"] + s * 4, YF - 6, -45, 375, 522)
        for o in d.Objects:
            if not is_leaf(o) or not getattr(o, "Visibility", True) or any(o.Label.startswith(k) for k in skip + ("Dock pair",)): continue
            try: sh = gshape(o)
            except Exception: continue
            if sh.isNull() or not sh.BoundBox.intersect(zone.BoundBox): continue
            c = sh.common(zone)
            if c.Volume > 1e-3: ctx.append(c)
        ctxc = Part.makeCompound(ctx) if ctx else None
        barc = bar.common(box(info["xo"] - s * 20, info["xi"] + s * 6, -120, -40, 470, 512))
        so = O["slots"][str(slot)] = dict(info, room=room, endb_hit=round(endb_hit, 3), near=near[:14], valid=h.isValid(), solids=len(h.Solids),
                                          volume=round(h.Volume, 1), xs=xs, xk=xk,
                                          old_volume=round(gshape(leaf(old)).Volume, 1))
        so["sec"] = {}
        for nm, n, val in (("x_tongue", V(1, 0, 0), xs), ("x_keel", V(1, 0, 0), xk), ("z_top", V(0, 0, 1), 469.3), ("z_low", V(0, 0, 1), 440.0)):
            so["sec"][nm] = {"hold": sec(h, n, val), "plate": sec(plate, n, val), "bar": sec(barc, n, val),
                             "ctx": sec(ctxc, n, val) if ctxc else [],
                             "screws": [sec(x, n, val) for x in screws + m5 if x.BoundBox.isInside(x.BoundBox.Center) and sec(x, n, val)]}
        if slot != 2:
            comp = Part.makeCompound([plate, barc, h] + screws + m5 + ctx)
            r = TechDraw.projectEx(comp, V(0, -1, 0))
            so["front_vis"] = edges(r[0]) + edges(r[1]) + edges(r[3])
            r2 = TechDraw.projectEx(Part.makeCompound([h]), V(0, -1, 0))
            so["front_hold"] = edges(r2[0]) + edges(r2[1]) + edges(r2[3])
        print("slot", slot, "cap_out", cap_out, "endb_hit", round(endb_hit, 3), "valid", h.isValid(), "near", near[:4], "room", room)
    json.dump(O, open(f"{S}/dwg.json", "w"))
    print("half-holder sections: done")
