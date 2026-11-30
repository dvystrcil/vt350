# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# lite-83 (vt350#336, owner 2026-11-29): the Nitehawk Hexa holder in the cast style.
#
#   headless:  VT350_REPO=$PWD $APP freecadcmd $PWD/cad/passes/lite83_hexa_cast.py   (dry run, never saves)
#   GUI:       PASS_GUI_NOTICE=none xvfb-run -a $APP $PWD/cad/passes/lite83_hexa_cast.py (saves lite-83)
#   LITE83_PREVIEW=<dir>: a GUI run saves <dir>/vt350-lite-83-preview.FCStd instead (renders before the pass is final)
#
# lite-82 built the holder (one part: a plate and two arms on one flat bottom) with the print chamfers only. Every
# printed part we design gets the cast look from the start (parts/printed/README.md), so this pass rebuilds it, same
# place and same fit, as a casting:
#  - inside corners blended R 2: where each beam meets its foot and the plate (the beam's top and its inner side);
#  - the plate's and the feet's rims fully round (R 1.95 on the 4 mm plate; the fillet runs on round the feet and the
#    beams' tops as one tangent chain), the plate's and the feet's top corners R 4 seen from the back;
#  - the bosses: diamonds as before, their long edges R 1, the seat under the board flat with a 0.5 chamfer; each pair
#    built up from the bed by a rib 6 wide with a round front (owner 2026-11-29: "so we can remove supports ... build up to mounting
#    standoffs"), 0.5 short of the board's back, blended R 1 into the plate and the bosses;
#  - the milled faces stay flat with a 0.5 chamfer only: the feet's backs on the 4040 and the boss seats;
#  - the bed face flat, its 0.5 first-layer chamfer as a 45 degree taper band (LESSONS.md, "Rounding a printed part").
# The arms are 14 wide (lite-82: 12): with R 2 rims a 12 foot leaves 8 flat, less than an M5 head (8.5); the check
# below wants each head's circle on flat.
#
# Checks (refuses to save on any): the holder found (one Part::Feature in lite-82's Hexa group); the rebuilt sharp
# holder (lite-82's numbers) has lite-82's box, so the frame is right; every cast step valid; one valid solid; one flat
# bottom at Z 632; the feet's backs flat on Y 520 (the 4040's back) round each M5 hole; the 4 boss seats flat at the
# board's back, one on each board hole; each M5 head's circle on the foot's flat front; no sharp edge left (two
# planes meeting at 60 degrees or more), but in the pin relief; nothing faces down steeper than 45 degrees (no
# supports; small holes and R 1 rounds aside); clear of the ports' pins; the bed fit; nothing new
# collides (the cables by distance: they are compounds of overlapping solids); solids unchanged.
import FreeCAD, Part, os, sys, math, json
_REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_REPO, "platform/freecad"), os.path.join(_REPO, "platform/render"),
                os.path.join(_REPO, "cad/passes"), os.path.join(_REPO, "cad/scripts")]
os.environ["LITE78_AS_LIB"] = "1"; os.environ["LITE81_AS_LIB"] = "1"; os.environ["LITE82_AS_LIB"] = "1"
import litelib, linkgeo
import lite78_front17 as l78
import lite82_hexa_rear as l82
from litelib import MODELS
V = FreeCAD.Vector
SRC, DST = f"{MODELS}/vt350-lite-82.FCStd", f"{MODELS}/vt350-lite-83.FCStd"
_PV = os.environ.get("LITE83_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-83-preview.FCStd"
TOL = 1e-3
E = 1e-6
HOLDER = "Nitehawk Hexa holder "
LABEL = ("Nitehawk Hexa holder (cast; plate + 2 arms in one; M5 to the rear top 4040; printed on its flat bottom; "
         "vt350, GPL-3.0-or-later) [lite-83, #336]")
ARM_W = 14.0                     # lite-82: 12 (see above)
R_OUT, R_BLEND, R_BOSS, MATE = 4.0, 2.0, 1.0, 0.5
M5_HEAD_R = 8.5 / 2 + 0.25       # ISO 4762 M5 head + a margin
RIB_W, RIB_GAP = 6.0, 0.5        # the standoffs' ribs: width; short of the board's back (= the seat chamfer, so the
                                 # boss's lowest edge sits on the rib its whole length)
SHARP_DEG = 60.0
MIN_OVERHANG_MM2 = 0.25           # smaller than one 0.4 line's square: seams where two rounds meet, nothing to support


def isline(e):
    try: return isinstance(e.Curve, Part.Line)
    except Exception: return False


def xz_outline(pts, y0, y1):
    """A closed X-Z outline (corners (x, z, r), r = 0 sharp, 90 degree corners only) extruded from Y y0 to y1."""
    n = len(pts); segs = []
    for i, (x, z, r) in enumerate(pts):
        c = V(x, y0, z)
        if r == 0: segs.append((c, c, None)); continue
        xp, zp, _ = pts[i - 1]; xn, zn, _ = pts[(i + 1) % n]
        d1 = V(xp - x, 0, zp - z); d1.normalize(); d2 = V(xn - x, 0, zn - z); d2.normalize()
        bis = d1 + d2; bis.normalize()
        segs.append((c + d1 * r, c + d2 * r, c + bis * (r * math.sqrt(2)) - bis * r))
    edges = []
    for i, (s, t, m) in enumerate(segs):
        if m is not None: edges.append(Part.Arc(s, m, t).toShape())
        nxt = segs[(i + 1) % n][0]
        if (nxt - t).Length > 1e-9: edges.append(Part.LineSegment(t, nxt).toShape())
    return Part.Face(Part.Wire(edges)).extrude(V(0, y1 - y0, 0))


def overhangs(sh, z0, max_deg=45.0, n=6):
    """Faces (above the first-layer band) with a point facing down steeper than max_deg from vertical, sampled on an
    n x n grid: what a slicer would want supports under. Small round holes (cylinders R <= 3 on a horizontal axis,
    which print as bridged arcs; a hole's face faces its axis) are left out. Small rounds are not: a diamond boss's R 1 lowest edge is a line
    cantilevered into the air (lite-83 first draft, the owner's side render)."""
    lim = -math.cos(math.radians(max_deg)) - 1e-3
    out = []
    for f in sh.Faces:
        if f.BoundBox.ZMax < z0 + 0.6 or f.Area < MIN_OVERHANG_MM2: continue
        srf = f.Surface
        if isinstance(srf, (Part.Cylinder, Part.Toroid)):
            r = srf.Radius if isinstance(srf, Part.Cylinder) else srf.MinorRadius
            if isinstance(srf, Part.Cylinder) and r <= 3.0 and abs(srf.Axis.z) < 1e-6:
                u0, u1, v0, v1 = f.ParameterRange; q = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
                d = q - srf.Center; d = d - srf.Axis * d.dot(srf.Axis)
                if f.normalAt((u0 + u1) / 2, (v0 + v1) / 2).dot(d) < 0: continue     # a hole (faces its axis)
        u0, u1, v0, v1 = f.ParameterRange
        hit = 0
        for i in range(n):
            for j in range(n):
                u = u0 + (u1 - u0) * (i + 0.5) / n; v = v0 + (v1 - v0) * (j + 0.5) / n
                if not f.isInside(f.valueAt(u, v), 1e-6, True): continue
                if f.valueAt(u, v).z < z0 + 0.6: continue
                if f.normalAt(u, v).z < lim: hit += 1
        if hit:
            b = f.BoundBox; out.append((type(srf).__name__, round(b.Center.x, 1), round(b.Center.y, 1), round(b.Center.z, 1), round(f.Area, 1)))
    return out


def sharp_edges(sh, skip):
    """Line edges where two planes meet at SHARP_DEG or more (convex or concave), but those `skip` takes."""
    out = []
    for e in sh.Edges:
        if not isline(e) or skip(e.BoundBox): continue
        fs = sh.ancestorsOfType(e, Part.Face)
        if len(fs) != 2 or not all(isinstance(f.Surface, Part.Plane) for f in fs): continue
        m = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
        n = [f.normalAt(*f.Surface.parameter(m)) for f in fs]
        a = math.degrees(math.acos(min(1.0, abs(n[0].dot(n[1])))))
        if a >= SHARP_DEG: b = e.BoundBox; out.append((round(b.Center.x, 1), round(b.Center.y, 1), round(b.Center.z, 1), round(a)))
    return out


def build(F, arm_w, cast=True):
    """The holder in model coordinates. cast=False: lite-82's sharp outline (no rounds), for the frame check."""
    log, failed = [], []
    bz_back = l82.PCB[4]; bz_plate = bz_back - l82.BOSS_GAP
    pbx = (l82.PCB[0] - l82.MARGIN, l82.PCB[1] + l82.MARGIN)
    XA, XB = F.x0 - pbx[1], F.x0 - pbx[0]                  # world X runs against bx
    YPB = F.yf + bz_plate - l82.PLATE_T; YPF = YPB + l82.PLATE_T; YSEAT = F.yf + bz_back
    Y4040, YF = l82.BAR_Y, l82.BAR_Y + l82.FOOT_T
    Z0, ZBEAM = l82.ARM_BEAM_Z; ZFOOT = l82.BAR_Z[1]; ZPLATE = F.zb + l82.PLATE_Z[1]
    r = R_OUT if cast else 0
    plate = xz_outline([(XA, Z0, 0), (XB, Z0, 0), (XB, ZPLATE, r), (XA, ZPLATE, r)], YPB, YPF)
    arms_x = [(XA, XA + arm_w), (XB - arm_w, XB)]
    parts = []
    for x0, x1 in arms_x:
        parts.append(xz_outline([(x0, Z0, 0), (x1, Z0, 0), (x1, ZFOOT, r), (x0, ZFOOT, r)], Y4040, YF))
        parts.append(Part.makeBox(x1 - x0, YPB - Y4040, ZBEAM - Z0, V(x0, Y4040, Z0)))
    body = plate.fuse(parts).removeSplitter()
    def step(name, fn):
        nonlocal body
        try:
            t = fn(body)
            if t.isValid() and len(t.Solids) == 1: body = t; log.append(name); return
        except Exception as ex: log.append(f"{name}: {ex}")
        failed.append(name)
    inner_x = (XA + arm_w, XB - arm_w)
    def blend(e):
        if not isline(e): return False
        b = e.BoundBox; on_y = abs(b.YMin - YF) < E or abs(b.YMin - YPB) < E
        along = b.XLength > E and b.YLength < E and b.ZLength < E and abs(b.ZMin - ZBEAM) < E and on_y
        upright = b.ZLength > E and b.XLength < E and b.YLength < E and b.ZMax < ZBEAM + E and on_y and \
            any(abs(b.XMin - x) < E for x in inner_x)
        return along or upright
    def rim(y, skip):
        return lambda s: [e for e in s.Edges if e.BoundBox.YLength < E and abs(e.BoundBox.YMin - y) < E
                          and e.BoundBox.ZMax > Z0 + E and not skip(e.BoundBox)]
    near_blend = lambda b: b.ZMax < ZBEAM + R_BLEND + 0.3 and (b.XMax < XA + arm_w + R_BLEND + 0.3 or b.XMin > XB - arm_w - R_BLEND - 0.3)
    if cast:
        # 1. inside blends while every rim is still sharp; 2. the feet's backs: flat, MATE chamfer; 3. the rims as
        # tangent chains (the plate's front, then its back, which runs on round the beams' tops and the feet)
        step("inside blends R2", lambda s: s.makeFillet(R_BLEND, [e for e in s.Edges if blend(e)]))
        step("feet's backs: 0.5 chamfer", lambda s: s.makeChamfer(MATE, rim(Y4040, lambda b: False)(s)))
        step("plate front rim", lambda s: s.makeFillet(l82.PLATE_T / 2 - 0.05, rim(YPF, lambda b: False)(s)))
        step("plate back rim (on round the beams and feet)", lambda s: s.makeFillet(l82.PLATE_T / 2 - 0.05, rim(YPB, near_blend)(s)))
    # the bosses: diamonds (45 degree faces print standing), long edges R_BOSS, the seat flat with a MATE chamfer
    h = l82.BOSS_R * math.sqrt(2)
    for x, y in l82.HOLES:
        c = F.pt(x, y, bz_plate - 0.01)
        sq = Part.Face(Part.makePolygon([c + V(h, 0, 0), c + V(0, 0, h), c + V(-h, 0, 0), c + V(0, 0, -h), c + V(h, 0, 0)]))
        boss = sq.extrude(V(0, YSEAT - c.y, 0))
        if cast:
            try:
                b2 = boss.makeFillet(R_BOSS, [e for e in boss.Edges if isline(e) and e.BoundBox.YLength > 1])
                b3 = b2.makeChamfer(MATE, [e for e in b2.Edges if e.BoundBox.YLength < E and abs(e.BoundBox.YMin - YSEAT) < E])
                if b3.isValid() and len(b3.Solids) == 1: boss = b3
                else: failed.append(f"boss ({x}, {y})")
            except Exception as ex: failed.append(f"boss ({x}, {y}): {ex}")
        body = body.fuse(boss)
    # the standoffs built up from the bed (owner 2026-11-29, from a side render: "so we can remove supports ... build
    # up to mounting standoffs"): under each pair of bosses a rib RIB_W wide stands on the bed and climbs the plate's
    # front to the upper boss's centre, RIB_GAP short of the board's back (only the seats touch the board)
    yrib = YSEAT - RIB_GAP
    cols = sorted({x for x, _ in l82.HOLES})
    ribs = []
    for bx in cols:
        cx = F.pt(bx, 0, 0).x; ztop = max(F.pt(bx, y, 0).z for x, y in l82.HOLES if x == bx)
        rib = Part.makeBox(RIB_W, yrib - (YPF - 0.01), ztop - Z0, V(cx - RIB_W / 2, YPF - 0.01, Z0))
        if cast:
            try:
                r2 = rib.makeFillet(RIB_W / 2 - 0.05, [e for e in rib.Edges if isline(e) and e.BoundBox.ZLength > 1 and abs(e.BoundBox.YMin - yrib) < E])
                if r2.isValid() and len(r2.Solids) == 1: rib = r2
                else: failed.append(f"rib bx {bx}")
            except Exception as ex: failed.append(f"rib bx {bx}: {ex}")
        ribs.append((cx, ztop)); body = body.fuse(rib)
    body = body.removeSplitter()
    if cast:   # 4. the bosses' and ribs' feet blended into the plate's front, and each rib's face into its bosses
        def near_standoff(bb):
            return any(abs(bb.Center.x - cx) < h + 0.5 and bb.ZMax < zt + h + 0.5 for cx, zt in ribs)
        def feet(s):
            return [e for e in s.Edges if e.BoundBox.YLength < E and abs(e.BoundBox.YMin - YPF) < E and near_standoff(e.BoundBox)
                    and e.BoundBox.ZMax > Z0 + E]
        step("bosses and ribs blended R1 into the plate", lambda s: s.makeFillet(R_BOSS, feet(s)))
        # the ribs' fronts are fully round (R RIB_W / 2), so they meet the diamonds' faces along curves, not square;
        # those curves stay unblended: makeFillet fails on them at R 1 and R 0.5 (LESSONS.md), and they sit behind
        # the board
    holes = [F.cyl_bz(x, y, l82.INSERT_R, bz_back - l82.INSERT_D, bz_back + 1) for x, y in l82.HOLES]
    holes += [Part.makeCylinder(l82.M5_R, l82.FOOT_T + 2, V((x0 + x1) / 2, Y4040 - 1, z), V(0, 1, 0))
              for x0, x1 in arms_x for z in l82.M5_Z]
    body = body.cut(Part.makeCompound(holes)).removeSplitter()
    relief = [F.box(bx + l82.HEADER[0] - 0.3, bx + l82.HEADER[1] + 0.3, l82.HEADER[2] - 0.3, l82.HEADER[3] + 0.3, l82.PIN_BZ - 0.3, 0.0)
              for bx in l82.PORT_BX]
    body = body.cut(Part.makeCompound(relief)).removeSplitter()
    if cast:
        body, ok = l78.first_layer_taper(body, Z0, MATE)
        if not ok: failed.append("first-layer taper")
    geo = dict(XA=XA, XB=XB, YPB=YPB, YSEAT=YSEAT, Y4040=Y4040, YF=YF, Z0=Z0, arms_x=arms_x, relief=relief)
    return body, log, failed, geo


def main(p):
    pr = p.open(SRC); doc = pr.doc
    n_before = len(pr.leaves)
    hs = [o for o in pr.leaves if o.Label.startswith(HOLDER)]
    p.check(len(hs) == 1 and hs[0].TypeId == "Part::Feature", f"lite-82's Hexa holder, one Part::Feature ({len(hs)})")
    if p.errs: return p.finish([])
    ho = hs[0]; old = pr.shapes[ho.Name]
    j = json.load(open(os.path.join(_REPO, "cad/data/logs/lite82_hexa_rear.json")))["hexa"]
    F = l82.Frame(j["x0"], j["y_cable"] - l82.CABLE_BZ, j["z_plug"] - l82.CABLE_BY)
    # ---- the frame check: lite-82's sharp holder, rebuilt from its numbers, has the saved holder's box
    sharp, _, _, _ = build(F, 12.0, cast=False)
    ob, sb = old.optimalBoundingBox(), sharp.optimalBoundingBox()
    d = max(abs(a - b) for a, b in zip((ob.XMin, ob.XMax, ob.YMin, ob.YMax, ob.ZMin, ob.ZMax), (sb.XMin, sb.XMax, sb.YMin, sb.YMax, sb.ZMin, sb.ZMax)))
    p.check(d < 0.05, f"lite-82's holder rebuilt from its numbers has the saved one's box (worst {d:.4f} mm)")
    # ---- the cast holder
    new, steps, failed, g = build(F, ARM_W)
    p.log(f"cast steps: {steps}")
    p.check(not failed, f"every cast step valid ({failed})")
    p.check(new.isValid() and len(new.Solids) == 1, f"the cast holder: one valid solid, {new.Volume:.0f} mm3 (lite-82: {old.Volume:.0f})")
    nb = new.optimalBoundingBox()
    p.check(abs(nb.ZMin - g["Z0"]) < 1e-6, f"its bottom at Z {nb.ZMin:.3f} (the arms' and the plate's, {g['Z0']})")
    bot = [f for f in new.Faces if isinstance(f.Surface, Part.Plane) and f.BoundBox.ZMax < g["Z0"] + E]
    p.check(len(bot) == 1, f"one flat bottom face, {sum(f.Area for f in bot):.0f} mm2 ({len(bot)})")
    # milled faces
    backs = [f for f in new.Faces if isinstance(f.Surface, Part.Plane) and f.BoundBox.YLength < E and abs(f.BoundBox.YMin - g["Y4040"]) < E]
    m5 = [(V((x0 + x1) / 2, g["Y4040"], z), V((x0 + x1) / 2, g["YF"], z)) for x0, x1 in g["arms_x"] for z in l82.M5_Z]
    def round_hole_on(faces, c, r):
        disc = Part.Face(Part.Wire(Part.makeCircle(r, c, V(0, 1, 0))))
        return sum(f.common(disc).Area for f in faces), disc.Area - math.pi * l82.M5_R ** 2
    bad = []
    for cb, cf in m5:
        a, want = round_hole_on(backs, cb, M5_HEAD_R)
        if abs(a - want) > 0.5: bad.append(("back", round(cb.x, 1), round(cb.z), round(a, 1), round(want, 1)))
    p.check(len(backs) == 2 and not bad, f"the feet's backs: 2 flat faces on Y {g['Y4040']} (the 4040's back), flat round each M5 ({bad})")
    fronts = [f for f in new.Faces if isinstance(f.Surface, Part.Plane) and f.BoundBox.YLength < E and abs(f.BoundBox.YMin - g["YF"]) < E]
    bad = []
    for cb, cf in m5:
        a, want = round_hole_on(fronts, cf, M5_HEAD_R)
        if abs(a - want) > 0.5: bad.append((round(cf.x, 1), round(cf.z), round(a, 1), round(want, 1)))
    p.check(not bad, f"each M5 head (circle R {M5_HEAD_R}) sits on the foot's flat front ({bad})")
    seats = [f for f in new.Faces if isinstance(f.Surface, Part.Plane) and f.BoundBox.YLength < E and abs(f.BoundBox.YMin - g["YSEAT"]) < E]
    # each hole's axis inside one seat's box (the seat next to port 1 has the pins' relief cut out of its side)
    on = [sum(1 for f in seats if f.BoundBox.XMin < F.pt(x, y, 0).x < f.BoundBox.XMax and f.BoundBox.ZMin < F.pt(x, y, 0).z < f.BoundBox.ZMax)
          for x, y in l82.HOLES]
    p.check(len(seats) == 4 and on == [1, 1, 1, 1], f"the 4 boss seats flat at the board's back (Y {g['YSEAT']:.2f}), one on each board hole ({on})")
    rel = Part.makeCompound(g["relief"]).BoundBox; rel.enlarge(0.5)
    sharp_left = sharp_edges(new, lambda b: rel.isInside(b))
    p.check(not sharp_left, f"no sharp edge left (planes at >= {SHARP_DEG:.0f} deg), but in the pins' relief: {sharp_left[:8]}")
    oh = overhangs(new, g["Z0"])
    p.check(not oh, f"prints without supports on its flat bottom: nothing faces down steeper than 45 deg ({oh[:8]})")
    pins = Part.makeCompound([F.box(bx + l82.HEADER[0], bx + l82.HEADER[1], l82.HEADER[2], l82.HEADER[3], l82.PIN_BZ, l82.PCB[4]) for bx in l82.PORT_BX])
    pv = new.common(pins).Volume
    p.check(pv < TOL, f"clear of the ports' pins behind the board ({pv:.3f} mm3)")
    BED = l82.BED
    p.check(nb.XLength <= BED[0] - 10 and nb.YLength <= BED[1] - 10, f"its footprint {nb.XLength:.0f} x {nb.YLength:.0f} fits the {BED[0]:.0f} x {BED[1]:.0f} bed")
    if p.errs: return p.finish([])
    # ---- write
    ho.Shape = l78.to_local(ho, new); ho.Label = LABEL
    doc.recompute(); pr.refresh()
    p.check((linkgeo.gshape(ho).BoundBox.Center - new.BoundBox.Center).Length < 1e-3, "the cast holder in place, in its container's frame")
    standins = {o.Name for o in doc.Objects if getattr(o, "SweepStandIn", False)}
    envs = {o.Name for o in pr.leaves if "envelope" in o.Label.lower()}
    cables = [o for o in pr.leaves if o.Label.startswith("O2S USB cable slot ")]
    p.no_overlap([("holder", pr.shapes[ho.Name])], pr, lambda r: f"the cast holder vs the printer and the Hexa: {r.hits[:8]}",
                 exclude={ho.Name} | standins | envs | {o.Name for o in cables})
    # a cable is a compound of overlapping solids (lite-82's kept run + tail): booleans on it aren't to be trusted
    # (LESSONS.md), so measure the gap instead
    gaps = {o.Label[:22]: pr.shapes[ho.Name].distToShape(pr.shapes[o.Name])[0] for o in cables}
    p.check(len(cables) == 5 and min(gaps.values()) > 0.1, f"the cast holder clear of the 5 O2S cables (gaps {[round(v, 1) for v in gaps.values()]} mm)")
    p.check(len(pr.leaves) == n_before, f"solids unchanged: {len(pr.leaves)} (lite-82: {n_before})")
    p.dump({"holder": {"volume_mm3": round(new.Volume), "lite82_volume_mm3": round(old.Volume), "arm_w": ARM_W,
                       "box": [round(v, 2) for v in (nb.XMin, nb.XMax, nb.YMin, nb.YMax, nb.ZMin, nb.ZMax)],
                       "steps": steps}, "src": os.path.basename(SRC)})
    return p.finish([(doc, DST)])


if not os.environ.get("LITE83_AS_LIB"): litelib.Pass("lite83_hexa_cast").run(main)
