# GUI pass: vt350-lite-86 -> vt350-lite-87   (headless = dry run, never saves)
# vt350#330 (owner 2026-11-30, on lite-86's exploded view of the slots 3+4 pair): "we need to redesign that part. The
# shape of it was good, but now that I can see the individual parts I know this will not print properly, nor do I see
# a way to afix the parts together. also I cannot see a way to add the magnets". The agreed design is the rev F
# drawing (notes/reference/dock-hanger-concept.html, cad/studies/dock_hanger_concept/):
#  - the two back-to-back keyslot plates (slot 3 R, slot 4 L) print SEPARATELY again, like the other docks (outer face
#    down, pads up, no supports), and take their magnets from the back as upstream (corrected 2026-12-21; this said pad side);
#  - lite-32's 2 mm filler and its hanger go. A new hanger's 2 mm TONGUE fills the gap between the plates' outer
#    faces; the plates' 8 M3 holes line up through both plates, so 8 x M3x10 SHCS go from slot 3's inner (pad) side,
#    heads flush in a D5.8 x 3.2 counterbore, through slot 3 (D3.4, its heat-set holes filled and re-drilled: a pair
#    variant of the plate), through the tongue, into slot 4's own heat-sets (5.4 mm of thread);
#  - the hanger's FRONT PLATE is on the bar's front face, 44 mm wide (owner markup: the old 34 mm left 0.4 mm of wall
#    outside the M5 counterbores; "it also provides some space to make it look cast"), 2 x M5 SHCS into front-slot
#    T-nuts, heads counterbored flush (the plate 10 mm; owner 2026-11-30); a 10 mm CAP over the bar's top (owner markup) with 1 x M5 SHCS down into a top-slot
#    T-nut; below the bar a KEEL (owner sketch) tapers the front face from the full width down to the tongue's foot;
#  - print: FRONT FACE DOWN (+Y up; owner markup: "the side highlighted in green will face the plate"): the tongue and
#    cap rise as walls, the keel and front plate are the base; only the small horizontal holes (M3 D3.4, the cap's M5
#    D5.5) face down, and they bridge. Front-face outline corners R4/R6 (owner: "build in some fillets, especially on
#    front face"); the rest by lite-86's cast routine.
# Checks (refuses to save on any): the plates' M3 holes coaxial in both plates (8); the hanger one valid solid, cast
# (no sharp edge, seats flat), nothing facing down in print but the named bridge holes; the tongue touching both plates'
# outer faces over >= 80 % of its overlap; no new overlap with the printer (screws, T-nuts, slot 3 variant included);
# each counterbore clear of slot 3's pads; slot 3's magnet pockets untouched; lite-33's 38 dock poses: every carried
# head clears the hanger and the fasteners by >= 2 mm; solids: -1 (the filler) + the 14 fasteners.
import FreeCAD, Part, math, os, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
sys.path.insert(0, os.path.join(_REPO, "cad/passes")); sys.path.insert(0, os.path.join(_REPO, "platform/render"))
import litelib
from litelib import MODELS
os.environ["LITE86_AS_LIB"] = "1"; os.environ["LITE78_AS_LIB"] = "1"
import lite86_dock_cast as l86

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE87_SRC", f"{MODELS}/vt350-lite-86.FCStd"), f"{MODELS}/vt350-lite-87.FCStd"   # LITE87_SRC: test against a preview
_PV = os.environ.get("LITE87_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-87-preview.FCStd"
RED = os.environ.get("LITE87_RED", "")      # red runs: hole = the tongue's M3 holes left out; keel = keel 8 mm deeper; cbore = no M5 counterbores
OLD_HANGER, FILLER = l86.HANGER, l86.FILLER
HANGER = "Dock pair hanger slots 3+4 (tongue between the keyslot plates, to bar)"
S3_LABEL = "Dock Asembly, pair slot 3 (R) (MadMax remix, GPL-3.0)"
FIX_GROUP = "Dock pair fixings slots 3+4"
HALF_W, FRONT_T, FRONT_DROP, CAP_T = 22.0, 10.0, 24.3, 10.0  # front plate half width, thickness, below the bar; cap
# (front plate and cap 5 -> 10 mm, owner 2026-11-30: M5 heads counterbored flush; the plate grows away from the bar.
# 9 mm left 3.8 under the head and an M5x10 reached 6.2 into the slot, 0.17 into the 2020's core: 10 mm -> 5.2)
CB5_R, CB5_D = 4.75, 5.2                      # M5 counterbore D9.5 x 5.2: an ISO 4762 M5 head (D8.5 x 5) 0.2 under
LAYER = 0.2                                   # the print layer (cad/data/print-profile.json): the bridge steps
KEEL_R = 5.0                                  # the keel's foot: an R5 round on the tongue's centreline
M3_CL, CB_R, CB_D = 1.7, 2.9, 3.2             # M3 clearance R, counterbore R and depth (SHCS head D5.5 x 3)
M5_CL = 2.75
M5_DX = 12.0                                  # the front M5s at +-12 from the tongue (lite-32's)
OUT_R, KEEL_IN_R = 4.0, 6.0                   # front-face outline: R4 outside corners, R6 where the keel meets
UP = V(0, 1, 0)                               # print frame: the front face on the bed
STEEL, BLACK = (0.25, 0.25, 0.27), (0.1, 0.1, 0.11)
# fasteners: ISO 4762 SHCS; drop-in T-nut as lite-85
M3_HEAD_R, M3_HEAD_H, M3_L = 2.75, 3.0, 10.0
M5_HEAD_R, M5_HEAD_H, M5_L = 4.25, 5.0, 10.0
LIP, NUT_W, NUT_L, NUT_T = 2.0, 7.4, 10.0, 3.0


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = min(x0, x1), max(x0, x1)
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, p, d, h): return Part.makeCylinder(r, h, p, d)


def m3_holes(sh):
    """the plate's M3 heat-set holes along X (R 2.35): [(y, z, x0, x1)]"""
    out = {}
    for f in sh.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - 2.35) < 0.01 and abs(abs(s.Axis.x) - 1) < 1e-6:
            k = (round(f.BoundBox.Center.y, 2), round(f.BoundBox.Center.z, 2))
            b = out.setdefault(k, [1e9, -1e9]); b[0] = min(b[0], f.BoundBox.XMin); b[1] = max(b[1], f.BoundBox.XMax)
    return sorted((y, z, a, b) for (y, z), (a, b) in out.items())


def magnet_pockets(sh):
    """hex pocket walls (small planar faces parallel to X) grouped by centre: [(y, z, n)]"""
    walls = [f for f in sh.Faces if isinstance(f.Surface, Part.Plane) and abs(f.Surface.Axis.x) < 1e-6
             and f.BoundBox.YLength < 4 and f.BoundBox.ZLength < 4]
    g = []
    for f in walls:
        c = f.BoundBox.Center
        for q in g:
            if abs(q[0] - c.y) < 4 and abs(q[1] - c.z) < 4: q[2] += 1; break
        else: g.append([c.y, c.z, 1])
    return [tuple(q) for q in g if q[2] >= 4]


def shcs(p, d, head_r, head_h, r, length):
    """socket head cap screw: head on p (its underside), shank along d"""
    return cyl(head_r, p - d * head_h, d, head_h).fuse(cyl(r, p, d, length)).removeSplitter()


def tnut(c, inward, across):
    """drop-in T-nut centred on c (the slot's lip underside on the screw axis), its plate below the lip"""
    i = inward; a = across; al = i.cross(a)
    o = c + i * LIP - a * (NUT_W / 2) - al * (NUT_L / 2)
    m = FreeCAD.Matrix(a.x, al.x, i.x, o.x, a.y, al.y, i.y, o.y, a.z, al.z, i.z, o.z, 0, 0, 0, 1)
    n = Part.makeBox(NUT_W, NUT_L, NUT_T); n.Placement = FreeCAD.Placement(m)
    return n.cut(cyl(2.55, c, i, LIP + NUT_T + 1))


def hanger(plates, bar, holes, red=""):
    """the new hanger (global): tongue in the gap, front plate + keel on the bar's front face, cap on its top"""
    s3, s4 = plates
    xa, xb = s3.BoundBox.XMax, s4.BoundBox.XMin               # the plates' outer faces
    xc = (xa + xb) / 2
    yf = bar.YMin - FRONT_T                                   # the front face (the print bed)
    zt, zb = s3.BoundBox.ZMax, s3.BoundBox.ZMin               # the plates' top (= the bar's underside) and foot
    tongue = box(xa, xb, yf, s3.BoundBox.YMax, zb, zt)
    z0 = bar.ZMin - FRONT_DROP
    front = box(xc - HALF_W, xc + HALF_W, yf, bar.YMin, z0, bar.ZMax)
    cap = box(xc - HALF_W, xc + HALF_W, yf, bar.YMax, bar.ZMax, bar.ZMax + CAP_T)
    kd = FRONT_T + (8.0 if red == "keel" else 0.0)
    kf = zb + KEEL_R
    pts = [V(xc - HALF_W, yf, z0), V(xc + HALF_W, yf, z0), V(xc + KEEL_R, yf, kf), V(xc - KEEL_R, yf, kf), V(xc - HALF_W, yf, z0)]
    keel = Part.Face(Part.makePolygon(pts)).extrude(V(0, kd, 0)).fuse(cyl(KEEL_R, V(xc, yf, kf), V(0, 1, 0), kd))
    h = tongue.fuse(front).fuse(cap).fuse(keel).removeSplitter()
    if red != "hole":
        for y, z, _, _ in holes: h = h.cut(cyl(M3_CL, V(xa - 1, y, z), V(1, 0, 0), xb - xa + 2))
    zs = (bar.ZMin + bar.ZMax) / 2; ys = (bar.YMin + bar.YMax) / 2
    for dx in (-M5_DX, M5_DX):
        x = xc + dx
        h = h.cut(cyl(M5_CL, V(x, yf - 1, zs), V(0, 1, 0), FRONT_T + 2))
        if red != "cbore":
            # flush counterbore from the front face (the bed), its floor bridged in two layers so it prints without
            # support and the hole stays open: a slot the hole's width across the counterbore, then a square
            h = h.cut(cyl(CB5_R, V(x, yf - 1, zs), V(0, 1, 0), CB5_D + 1))
            h = h.cut(box(x - M5_CL, x + M5_CL, yf + CB5_D - 0.01, yf + CB5_D + LAYER, zs - CB5_R, zs + CB5_R))
            h = h.cut(box(x - M5_CL, x + M5_CL, yf + CB5_D - 0.01, yf + CB5_D + 2 * LAYER, zs - M5_CL, zs + M5_CL))
    zt_ = bar.ZMax + CAP_T
    h = h.cut(cyl(M5_CL, V(xc, ys, bar.ZMax - 1), V(0, 0, 1), CAP_T + 2))
    if red != "cbore":
        h = h.cut(cyl(CB5_R, V(xc, ys, zt_ - CB5_D), V(0, 0, 1), CB5_D + 1))    # sideways in print: no bridge needed
    h = h.removeSplitter()
    # the front face's outline, edges along Y (vertical in print): R4 at the outside corners, R6 where the keel meets
    def ys_(e): return isinstance(e.Curve, Part.Line) and abs(abs(e.Curve.Direction.y) - 1) < 1e-6 and e.Length > 4
    for sel, r in ((lambda c: abs(abs(c.x - xc) - HALF_W) < 1e-3 and abs(c.z - (bar.ZMax + CAP_T)) < 1e-3, OUT_R),
                   (lambda c: abs(abs(c.x - xc) - HALF_W) < 1e-3 and abs(c.z - z0) < 1e-3, KEEL_IN_R)):
        es = [e for e in h.Edges if ys_(e) and sel(e.BoundBox.Center)]
        if es: h = h.makeFillet(r, es)
    return h, dict(xc=xc, xa=xa, xb=xb, yf=yf, z0=z0, zs=zs, ys=ys)


def main(p):
    import linkgeo, colours, lite78_front17 as l78
    pr = p.open(SRC); doc = pr.doc
    n_before = len(pr.leaves)
    obj = lambda lab: next(o for o in doc.Objects if o.Label == lab)
    def plate(dock):
        ks = [o for o in l86.tree(obj(dock)) if litelib.is_leaf(o) and o.Label.startswith("Dock Asembly")]
        p.check(len(ks) == 1, f"{dock}: one keyslot plate ({[o.Label for o in ks]})")
        return ks[0] if ks else None
    o3, o4 = plate("Dock slot 3 (R)"), plate("Dock slot 4 (L)")
    olds = {lab: [o for o in pr.leaves if o.Label == lab] for lab in (OLD_HANGER, FILLER)}
    for lab, os_ in olds.items(): p.check(len(os_) == 1, f"{lab}: found ({len(os_)})")
    if p.errs: return p.finish([])
    s3, s4 = pr.shapes[o3.Name], pr.shapes[o4.Name]
    bar_o = next(o for o in pr.leaves if o.Label.startswith("2020 dock bar")); bar = pr.shapes[bar_o.Name].BoundBox
    p.log(f"slot 3 plate {o3.Label!r} ({o3.TypeId}, linked {getattr(getattr(o3, 'LinkedObject', None), 'Label', '-')}): {s3.BoundBox}")
    p.log(f"slot 4 plate {o4.Label!r} ({o4.TypeId}): {s4.BoundBox}")
    gap = s4.BoundBox.XMin - s3.BoundBox.XMax
    p.check(abs(gap - 2.0) < 0.01, f"slots 3/4 outer faces {gap:.3f} mm apart (lite-32's row: 2.00)")
    h3, h4 = m3_holes(s3), m3_holes(s4)
    p.check(len(h3) == 8 and [(y, z) for y, z, _, _ in h3] == [(y, z) for y, z, _, _ in h4],
            f"the plates' M3 holes: {len(h3)} / {len(h4)}, coaxial: {[(y, z) for y, z, _, _ in h3] == [(y, z) for y, z, _, _ in h4]}")
    p.check(abs(s3.BoundBox.ZMax - bar.ZMin) < 0.01, f"the plates' top on the bar's underside ({s3.BoundBox.ZMax:.2f} / {bar.ZMin:.2f})")
    if p.errs: return p.finish([])
    # ---- slot 3's pair variant: each heat-set hole filled, re-drilled D3.4, counterbored from the inner (pad) side
    inner = min(a for _, _, a, _ in h3)                      # the plate body's inner face X at the holes
    s3n = s3
    for y, z, a, b in h3:
        s3n = s3n.fuse(cyl(2.36, V(a, y, z), V(1, 0, 0), b - a)).cut(cyl(M3_CL, V(a - 1, y, z), V(1, 0, 0), b - a + 2))
        s3n = s3n.cut(cyl(CB_R, V(inner - 10, y, z), V(1, 0, 0), 10 + CB_D))
    s3n = s3n.removeSplitter()
    p.check(s3n.isValid() and len(s3n.Solids) == 1, f"slot 3 pair variant: one valid solid ({s3.Volume:.1f} -> {s3n.Volume:.1f} mm3)")
    pads = []
    for y, z, a, b in h3:                                     # nothing of the plate in front of a counterbore (pads)
        probe = cyl(CB_R, V(s3.BoundBox.XMin - 1, y, z), V(1, 0, 0), inner + CB_D - s3.BoundBox.XMin + 1)
        pads.append(round(probe.common(s3n).Volume, 3))
    p.check(max(pads) < 0.01, f"slot 3's counterbores open to the pad side: material in the way {pads} mm3")
    mp0, mp1 = magnet_pockets(s3), magnet_pockets(s3n)
    p.check(len(mp0) >= 1 and sorted(mp0) == sorted(mp1), f"slot 3's magnet pockets untouched: {len(mp0)} -> {len(mp1)}")
    # ---- the hanger
    try: hs, g = hanger((s3, s4), bar, h3, RED)
    except Exception as ex: p.check(False, f"hanger built ({ex})"); return p.finish([])
    p.check(hs.isValid() and len(hs.Solids) == 1, f"hanger: one valid solid, {hs.Volume:.1f} mm3, bb {hs.BoundBox}")
    for y, z, _, _ in h3:                                     # every screw finds a hole through the tongue
        probe = cyl(1.5, V(g["xa"] - 0.5, y, z), V(1, 0, 0), g["xb"] - g["xa"] + 1)
        p.check(probe.common(hs).Volume < 1e-3, f"M3 at Y{y} Z{z}: clear through the tongue ({probe.common(hs).Volume:.3f} mm3)")
    if p.errs: return p.finish([])
    # cast: lite-86's routine, in the print frame (front face down)
    region = [pr.shapes[o.Name] for o in pr.leaves if o.Name not in {o3.Name, o4.Name, olds[OLD_HANGER][0].Name, olds[FILLER][0].Name}
              and pr.shapes[o.Name].BoundBox.intersect(hs.BoundBox)]
    nb = region + [s3n, s4]
    lines = []
    try: out, info = l86.cast(hs, UP, nb, log=lines)
    except Exception as ex: p.check(False, f"hanger cast ({ex})"); return p.finish([])
    for ln in lines: p.log(ln)
    p.log(f"cast: {info}")
    p.check(out.isValid() and len(out.Solids) == 1, f"hanger cast: one valid solid ({hs.Volume:.1f} -> {out.Volume:.1f} mm3)")
    bb_ = l86.bed_bores_open(out, UP)
    p.check(not bb_, f"hanger: every bore on the bed open through the first layer ({len(bb_)} blocked: {bb_[:4]})")
    sharp, milled, stubs = l86.convex_sharp(out, nb)
    # the bridge steps in the front counterbores (0.2 mm slot and square over the floor) are sharp on purpose
    def in_cb(e): return any(abs(e[0] - (g["xc"] + dx)) <= CB5_R + 0.05 and abs(e[2] - g["zs"]) <= CB5_R + 0.05
                             and g["yf"] + CB5_D - 0.05 <= e[1] <= g["yf"] + CB5_D + 2 * LAYER + 0.05 for dx in (-M5_DX, M5_DX))
    steps = [e for e in sharp if in_cb(e)]; sharp = [e for e in sharp if not in_cb(e)]
    p.log(f"hanger: {len(steps)} bridge-step edges in the front counterbores (sharp on purpose)")
    p.check(not sharp, f"hanger: no sharp outside edge ({sharp[:6]}); milled {milled}; stubs {stubs}")
    def front_cb(c): return any(abs(c.x - (g["xc"] + dx)) < 0.1 and abs(c.z - g["zs"]) < 0.1 for dx in (-M5_DX, M5_DX))
    for dx in (-M5_DX, M5_DX):
        # the head bears on the counterbore floor less the bridge slot: the head's ring (D5.5..D8.5) under the floor
        y0 = g["yf"] + CB5_D; c_ = V(g["xc"] + dx, y0, g["zs"])
        ring = cyl(M5_HEAD_R, c_, V(0, 1, 0), 0.05).cut(cyl(M5_CL, c_ - V(0, 1, 0), V(0, 1, 0), 2))
        fr = ring.common(out).Volume / ring.Volume
        p.check(fr > 0.4, f"hanger: front M5 head at X{c_.x:.1f} bears on {fr * 100:.0f}% of its ring (counterbore floor less the bridge slot; >= 40%)")
    for c, a, r in l86.seats(out, nb):
        if front_cb(c): continue                               # bridged counterbore: checked above
        got = l86.seat_flat(out, c, a, r, M5_CL)
        p.check(got > 0.999, f"hanger: M5 head seat at {tuple(round(v, 1) for v in c)} flat ({got * 100:.1f}%)")
    # nothing faces down in print but the horizontal holes (the tongue's M3s, the cap's M5): bridged
    allowed = [FreeCAD.BoundBox(g["xa"] - 0.5, y - 2.5, z - 2.5, g["xb"] + 0.5, y + 2.5, z + 2.5) for y, z, _, _ in h3]
    allowed.append(FreeCAD.BoundBox(g["xc"] - CB5_R - 0.5, g["ys"] - CB5_R - 0.5, bar.ZMax - 0.5, g["xc"] + CB5_R + 0.5,
                                    g["ys"] + CB5_R + 0.5, bar.ZMax + CAP_T + 0.5))
    for dx in (-M5_DX, M5_DX):        # the front counterbores' floors: bridged in two layers (slot, then square)
        allowed.append(FreeCAD.BoundBox(g["xc"] + dx - CB5_R - 0.1, g["yf"] + CB5_D - 0.1, g["zs"] - CB5_R - 0.1,
                                        g["xc"] + dx + CB5_R + 0.1, g["yf"] + CB5_D + 2 * LAYER + 0.1, g["zs"] + CB5_R + 0.1))
    # the heads flush: each M5 head's outer end at most 0.25 under the face it sits in, never proud
    for c_, d_, face in [(V(g["xc"] + dx, g["yf"], g["zs"]), V(0, 1, 0), g["yf"]) for dx in (-M5_DX, M5_DX)] + \
                        [(V(g["xc"], g["ys"], bar.ZMax + CAP_T), V(0, 0, -1), None)]:  # face: unused, for the reader
        probe = cyl(CB5_R - 0.1, c_ - d_ * 0.5, d_, CB5_D + 0.5).common(out).Volume
        p.check(probe < 1e-3, f"hanger: M5 counterbore at {tuple(round(v, 1) for v in c_)} open {CB5_D} deep for a flush head ({probe:.3f} mm3 in the way)")
    bad, okh = l86.overhangs(out, UP, allowed)
    p.check(not bad, f"hanger, front face down: nothing hangs but {len(okh)} bridged hole faces; {len(bad)} faces hang {bad[:6]}")
    # the tongue bears on both plates' outer faces: of each plate's outer face (the plane at the gap), >= 80 % touches it
    def at_x(sh, x): return [f for f in sh.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(l86.normal(f).x) - 1) < 1e-6
                             and abs(f.CenterOfMass.x - x) < 1e-3]
    for nm, sh, xf in (("slot 3", s3n, g["xa"]), ("slot 4", s4, g["xb"])):
        a_pl = sum(f.Area for f in at_x(sh, xf)); a_h = sum(l86.contact(f, [out]) for f in at_x(sh, xf))
        p.check(a_pl > 0 and a_h > 0.8 * a_pl, f"the tongue bears on {nm}'s outer face: {a_h:.0f} of {a_pl:.0f} mm2")
    if p.errs: return p.finish([])
    # ---- fasteners (global)
    fx = []
    for y, z, _, _ in h3:
        fx.append((f"M3x10 SHCS (ISO 4762), slot 3+4 pair Y{y:.1f} Z{z:.1f}", shcs(V(inner + CB_D, y, z), V(1, 0, 0), M3_HEAD_R, M3_HEAD_H, 1.5, M3_L), STEEL))
    for dx in (-M5_DX, M5_DX):
        c = V(g["xc"] + dx, bar.YMin, g["zs"])
        fx.append((f"M5x10 SHCS (ISO 4762), pair hanger front {'L' if dx < 0 else 'R'}", shcs(V(c.x, g["yf"] + CB5_D, c.z), V(0, 1, 0), M5_HEAD_R, M5_HEAD_H, 2.5, M5_L), STEEL))
        fx.append((f"M5 drop-in T-nut, pair hanger front {'L' if dx < 0 else 'R'}", tnut(c, V(0, 1, 0), V(0, 0, 1)), BLACK))
    c = V(g["xc"], g["ys"], bar.ZMax)
    fx.append(("M5x10 SHCS (ISO 4762), pair hanger top", shcs(V(c.x, c.y, bar.ZMax + CAP_T - CB5_D), V(0, 0, -1), M5_HEAD_R, M5_HEAD_H, 2.5, M5_L), STEEL))
    fx.append(("M5 drop-in T-nut, pair hanger top", tnut(c, V(0, 0, -1), V(0, 1, 0)), BLACK))
    # ---- collisions: the new parts vs the printer (minus what they replace), and each other
    gone = {o3.Name, olds[OLD_HANGER][0].Name, olds[FILLER][0].Name}
    news = [(HANGER, out), (S3_LABEL, s3n)] + [(lb, s) for lb, s, _ in fx]
    cand = [(lb, s, o) for lb, s in news for o in pr.leaves if o.Name not in gone and pr.boxes[o.Name].intersect(s.BoundBox)]
    vols = p.volumes([(s, pr.shapes[o.Name]) for _, s, o in cand])
    hits = []
    for (lb, s, o), v in zip(cand, vols):
        if v == float("inf"):
            v = 0.0
            for x in pr.shapes[o.Name].Solids:
                if x.BoundBox.intersect(s.BoundBox):
                    try: v += s.common(x).Volume
                    except Exception: v = float("inf"); break
        if lb == S3_LABEL and o.Name == o3.Name: continue
        if v > l86.CONTACT_TOL: hits.append((lb[:30], o.Label[:40], round(v, 3)))
    p.check(not hits, f"{len(hits)} new collisions vs the printer ({len(cand)} pairs): {hits[:6]}")
    pairs = [(a, b) for i, a in enumerate(news) for b in news[i + 1:] if a[1].BoundBox.intersect(b[1].BoundBox)]
    vols = p.volumes([(a[1], b[1]) for a, b in pairs])
    hit = [(a[0][:24], b[0][:24], round(v, 3)) for (a, b), v in zip(pairs, vols) if v > l86.CONTACT_TOL]
    p.check(not hit, f"the new parts clear of each other ({len(pairs)} pairs): {hit[:6]}")
    if p.errs: return p.finish([])
    # ---- lite-33's dock moves: every carried head clears the hanger and the fasteners by CLEAR
    slots = []
    for i, (h, d) in enumerate(l86.SLOTS, 1):
        k = plate(d); slots.append(dict(n=i, k=l86.PAT[i - 1], head=obj(h), dock=obj(d), kb=pr.shapes[k.Name].BoundBox))
    tubes = {s["n"]: [o for o in l86.tree(s["head"]) if litelib.is_leaf(o) and o.Label.startswith("Bowden")] for s in slots}
    tubes[1] = [o for o in tubes[1] if o.Label == "Bowden Left"]; tubes[5] = [obj("Bowden Right")]
    car = {s["k"]: (s, [o for c in l86.tree(s["dock"]) if c.TypeId == 'App::Part' and c.Label.startswith("Carriage")
                        for o in l86.tree(c) if litelib.is_leaf(o)]) for s in (slots[0], slots[-1])}
    parts = [(HANGER, out)] + [(lb, s) for lb, s, _ in fx]
    sweep = {}
    for s in slots:
        rs, cl = car[s["k"]]; cdx = s["kb"].XMin - rs["kb"].XMin
        mine = [o for o in l86.tree(s["head"]) + l86.tree(s["dock"]) if litelib.is_leaf(o) and not o.Label.startswith(("Bowden", "Dock Asembly", "Dock bracket", "Dock pair"))
                and o.Name not in {c.Name for c in cl}] + tubes[s["n"]]
        group = [(o.Label, pr.shapes[o.Name]) for o in mine] + [(o.Label, pr.shapes[o.Name].translated(V(cdx, 0, 0))) for o in cl]
        det = l86.DETACH if s["k"] == "L" else -l86.DETACH
        poses = [(0.0, dy) for dy in l86.DY_PARK] + [(det, dy) for dy in l86.DY_DETACH]
        tasks, keys = [], []
        for dx, dy in poses:
            for lab, sh in group:
                m = sh.BoundBox; mb = FreeCAD.BoundBox(m.XMin + dx, m.YMin + dy, m.ZMin + l86.CARRIED_DZ, m.XMax + dx, m.YMax + dy, m.ZMax + l86.CARRIED_DZ)
                for plab, psh in parts:
                    gg = l86.box_gap(mb, psh.BoundBox)
                    if gg < l86.CLEAR + 1.0:
                        tasks.append((psh, sh.translated(V(dx, dy, l86.CARRIED_DZ)))); keys.append((f"{lab} @x{dx:+.0f} y{dy:+.0f}", plab, gg))
        ds = p.map(litelib._t_dist, tasks)
        res = []
        for (k, plab, gg), d in zip(keys, ds):
            if isinstance(d, litelib._Err): raise RuntimeError(f"distToShape failed for {k} vs {plab}: {d.msg}")
            res.append((max(d, gg), k, plab))
        dmin = min(res)[0] if res else float("inf")
        near = sorted((round(d, 2), k, plab[:24]) for d, k, plab in res if d < l86.CLEAR)
        sweep[s["n"]] = round(dmin, 2) if res else None
        p.log(f"slot {s['n']}: nearest {sorted((round(d, 2), k, plab[:24]) for d, k, plab in res)[:3]}")
        p.check(not near, f"slot {s['n']} ({s['k']}) carried head, {len(poses)} dock poses ({len(tasks)} pairs): min {dmin:.2f} mm {near[:3]}")
    if p.errs: return p.finish([])
    # ---- write: the old hanger object takes the new shape and label; the filler goes; slot 3's link becomes the variant
    oh = olds[OLD_HANGER][0]
    oh.Shape = l78.to_local(oh, out); oh.Label = HANGER
    grp = oh.getParentGroup() or next(x for x in oh.InList if oh in getattr(x, "Group", []))
    doc.removeObject(olds[FILLER][0].Name)
    g3 = o3.getParentGroup() or next(x for x in o3.InList if o3 in getattr(x, "Group", []))
    src3 = getattr(o3, "LinkedObject", None) or o3            # a Link's view has no ShapeColor: the linked part's
    col3 = getattr(src3.ViewObject, "ShapeColor", None) if FreeCAD.GuiUp else None
    mat3 = getattr(src3, "ShapeMaterial", None)
    n3 = doc.addObject("Part::Feature", "DockPlatePair3"); g3.addObject(n3)
    doc.removeObject(o3.Name); n3.Label = S3_LABEL
    par = n3.getGlobalPlacement().multiply(n3.Placement.inverse())
    t = s3n.copy(); t.Placement = par.inverse().multiply(t.Placement); n3.Placement = FreeCAD.Placement(); n3.Shape = t
    if mat3 is not None and hasattr(n3, "ShapeMaterial"): n3.ShapeMaterial = mat3
    if FreeCAD.GuiUp and col3: n3.ViewObject.ShapeColor = col3
    fg = doc.addObject("App::Part", "DockPairFixings"); fg.Label = FIX_GROUP; grp.addObject(fg)
    for lb, s, colr in fx:
        o = doc.addObject("Part::Feature", "DockPairFix"); fg.addObject(o)
        par = o.getGlobalPlacement().multiply(o.Placement.inverse())
        t = s.copy(); t.Placement = par.inverse().multiply(t.Placement); o.Placement = FreeCAD.Placement(); o.Shape = t
        o.Label = lb
        if FreeCAD.GuiUp: o.ViewObject.ShapeColor = colr
    doc.recompute(); pr.refresh()
    for lb, s in [(HANGER, out), (S3_LABEL, s3n)]:
        o = next(o for o in doc.Objects if o.Label == lb)
        gsh = linkgeo.gshape(o)
        d = abs(gsh.Volume - s.Volume) + (gsh.BoundBox.Center - s.BoundBox.Center).Length
        p.check(d < 1e-3, f"{lb}: written in place ({d:.5f})")
    n_after = len(pr.leaves)
    p.check(n_after == n_before - 1 + len(fx), f"solids: {n_before} - filler + {len(fx)} fasteners = {n_after}")
    p.dump({"hanger": dict(volume=round(out.Volume, 1), up=[0, 1, 0], half_width=HALF_W, cap=CAP_T, keel_r=KEEL_R),
            "slot3_variant": dict(volume=round(s3n.Volume, 1), holes=len(h3), counterbore=[CB_R * 2, CB_D]),
            "fasteners": [lb for lb, _, _ in fx], "sweep_min_mm": sweep, "src": os.path.basename(SRC)})
    p.check(not RED, f"not a red run ({RED!r})")
    return p.finish([(doc, DST)])


if not os.environ.get("LITE87_AS_LIB"):          # lite-88 imports the screw and T-nut builders
    litelib.Pass("lite87_dock_hanger").run(main)
