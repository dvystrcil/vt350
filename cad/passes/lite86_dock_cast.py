# GUI pass: vt350-lite-85 -> vt350-lite-86   (headless = dry run, never saves)
# vt350#330 (owner 2026-11-26): "give the cast iron/milled face treatment to the dock parts we created, and if need do
# the same for the remixed part only to keep a consistent look". The style is parts/printed/README.md's "cast part":
# outside corners rounded R3-R4 (thin walls fully round), inside corners blended, mating faces flat with a 0.5 edge
# break only, bores sharp, and the print rules (0.5 first-layer chamfer, never a fillet on the bed, 1.0 top chamfer in
# 0.2 layers, nothing hangs) in each part's PRINT ORIENTATION, settled here (owner 2026-11-30, the orientation survey):
#  - side brackets, slots 1, 2, 5: on their FRONT face (+Y up); the only face looking down is the leg's front over
#    the bar's channel, a 20 mm bridge between the web and the bar bridge;
#  - the bar end brackets: standing as fitted (+Z up), on the floor that sits on the bar;
#  - the slots 3+4 pair hanger and its filler are NOT touched here: the owner saw them exploded (2026-11-30) and
#    asked for a redesign ("this will not print properly, nor do I see a way to afix the parts together"), which is
#    lite-87's job. They stay as lite-85 has them; the parts here are checked clear of them.
# The treatment is found from the part itself, not drawn: a face is MATING when it touches a neighbour (the bar, a
# keyslot plate, an upright, another of these parts) over > 1 mm2; the edges then get, in this order (LESSONS.md,
# "Rounding a printed part": inside blends while the rims are still sharp):
#  1. inside (concave) edges between two free faces: blended R_IN (dropped where the blend would touch a neighbour);
#  2. outside edges between two free faces: rounded R_OUT, at most half the local wall width (thin walls fully round),
#     and kept clear of each screw head's seat;
#  3. outside edges on a mating or downward face: a MATE chamfer;
#  4. the first layer: MATE as a 45 degree taper band (rounds run down to the bed);
#  5. any top edge still sharp: printchamfer's 1.0 in whole layers.
# Checks (refuses to save on any): each part one valid solid inside its lite-85 self plus the inside blends; every
# mating face still flat where it bears (its contact area kept within MATE edge breaks); each screw head's seat flat;
# no sharp edge left; nothing faces down past 45 degrees in the print frame but the named bridge / support faces; no
# new overlap with the printer; each slot's carried head clears every part by >= 2 mm at lite-33's 38 dock poses;
# solids and labels unchanged.
import FreeCAD, Part, math, os, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import preflight
import litelib, printchamfer as pc
from litelib import MODELS

V = FreeCAD.Vector
SRC, DST = f"{MODELS}/vt350-lite-85.FCStd", f"{MODELS}/vt350-lite-86.FCStd"
_PV = os.environ.get("LITE86_PREVIEW")          # a preview save for the owner's look, never over the working copy
if _PV: DST = f"{_PV}/vt350-lite-86-preview.FCStd"
R_OUT, R_IN, MATE = 3.0, 2.0, 0.5
TOUCH = 1.0                 # mm2 of contact that makes a face a mating face
E = 1e-4
HEAD_R = {2.75: 4.6}        # clearance hole R -> the head's seat R kept flat (M5 SHCS head D 8.5, + 0.35)
SIDE = ("Dock bracket slot 1 (L) (keyslot plate to bar)", "Dock bracket slot 2 (L) (keyslot plate to bar)",
        "Dock bracket slot 5 (R) (keyslot plate to bar)")
HANGER, FILLER = "Dock pair hanger slots 3+4 (keyslot pair to bar)", "Dock pair filler slots 3+4 (prints with both keyslot plates)"
ENDS = ("Dock bar end bracket (left)", "Dock bar end bracket (right)")
OURS = SIDE + (HANGER, FILLER) + ENDS
# print frame: the rotation taking the model's up-in-print direction to +Z
UP = {**{s: V(0, 1, 0) for s in SIDE}, HANGER: V(0, 0, -1), FILLER: V(1, 0, 0), **{s: V(0, 0, 1) for s in ENDS}}
# red runs (a check must be seen failing before its pass means anything): seat = the rounds ignore the screw heads'
# seats; taper = the first-layer taper drafts the holes too (lite-86's first save: bores closed 0.5 at the bed)
RED = os.environ.get("LITE86_RED", "")


def to_print(up):
    """the Placement that turns a model shape so `up` points to +Z (about the origin; the pass moves it back)"""
    return FreeCAD.Placement(V(), FreeCAD.Rotation(up, V(0, 0, 1)))


def rigid(sh, pl):
    """sh moved by placement pl, its surfaces kept (transformGeometry would turn planes into B-splines)"""
    t = sh.copy(); t.transformShape(pl.toMatrix(), True, False)
    return t


def isline(e):
    try: return isinstance(e.Curve, Part.Line)
    except Exception: return False


def normal(f, p=None):
    p = f.CenterOfMass if p is None else p
    return f.normalAt(*f.Surface.parameter(p))


def contact(f, nbrs):
    """the area of planar face f touching any of nbrs (f pushed 0.05 out along its normal, intersected)"""
    if not isinstance(f.Surface, Part.Plane): return 0.0
    g = f.translated(normal(f) * 0.05); a = 0.0
    gb = g.BoundBox
    for t in nbrs:
        if not gb.intersect(t.BoundBox): continue
        try: a += g.common(t).Area
        except Exception: pass
    return a


def width_at(f, e, cap=40.0, step=0.1):
    """the face's width from edge e's midpoint straight across it (perpendicular to e, in f's plane)"""
    m = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
    t = e.tangentAt((e.FirstParameter + e.LastParameter) / 2); n = normal(f, m)
    d = n.cross(t); d.normalize()
    if not f.isInside(m + d * 0.05, 1e-4, True): d = d * -1
    s = 0.05
    while s < cap and f.isInside(m + d * s, 1e-4, True): s += step
    return s


def heads(sh):
    """each clearance hole in HEAD_R: {r: the seat's R, axis, ends: the axis points at the hole's two ends}. The seat is
    the end that opens on a free face (the other opens on the part it's screwed to): cast() and seats() pick it."""
    out = []
    for f in sh.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cylinder) or not pc.is_bore(f): continue
        r = next((R for r0, R in HEAD_R.items() if abs(s.Radius - r0) < 0.05), None)
        if r is None: continue
        a = V(s.Axis); a.normalize()
        ends = sorted({round(v.Point.dot(a), 3) for v in f.Vertexes})
        c0 = s.Center - a * s.Center.dot(a)
        out.append(dict(r=r, axis=a, ends=[c0 + a * k for k in (ends[0], ends[-1])]))
    return out


def cast(sh, up, nbrs, support=(), log=None, keep=None, protect=()):
    """The cast copy of model shape sh printed with `up` up; nbrs: neighbour shapes (model frame) for mating faces and
    blend clearance; support: model-frame boxes whose downward faces may be supported. keep (lite-88): a shape sh will
    contains and that stays as it is (upstream's keyslot plate in a one-piece dock): every edge lying on it is left
    alone (the plate's own, and the holder's joints with it), and the plate's first layer is put back after the
    taper, so only the holder is cast. protect: more shapes (model frame) whose faces' edges are left alone too
    (lite-88: the keyslots, which the one piece cuts on through its holder, past upstream's plate). -> (new, info)"""
    log = log if log is not None else []
    P = to_print(up); Pi = P.inverse()
    s0 = rigid(sh, P); nb = [rigid(t, P) for t in nbrs]
    kp = rigid(keep, P) if keep is not None else None
    if kp is not None: nb.append(kp)

    kshell = Part.Compound(kp.Faces + [f for s_ in protect for f in rigid(s_, P).Faces]) if kp is not None else None
    onk_seen = {}
    def onk(e):
        """the edge lies on the keep shape: at least 2 of 5 points along it within 1e-3 of keep's faces (a distance, not
        isInside: on upstream's B-spline faces isInside at 1e-4 missed edges, lite-88 slot 1)"""
        if kp is None: return False
        a, b = e.FirstParameter, e.LastParameter
        key = _mid(e) + (round(e.Length, 2),)
        if key not in onk_seen:
            # two of five points on it, not all: an edge partly on upstream's plate is the plate's own edge carried on
            # into the holder (the keyslots, the lobes run up to the keel's pad plane), and stays as it is too
            onk_seen[key] = sum(kshell.distToShape(Part.Vertex(e.valueAt(a + (b - a) * k / 4)))[0] < 1e-3 for k in range(5)) >= 2
        return onk_seen[key]
    z0 = s0.BoundBox.ZMin
    mate = {i for i, f in enumerate(s0.Faces) if contact(f, nb) > TOUCH}
    bed = {i for i, f in enumerate(s0.Faces) if isinstance(f.Surface, pc.Part.Plane) and normal(f).z < -1 + 1e-6 and f.BoundBox.ZMax < z0 + E}
    down = {i for i, f in enumerate(s0.Faces) if isinstance(f.Surface, Part.Plane) and normal(f).z < -0.7 and i not in bed}
    hd = []
    for h in heads(s0):
        # the head side: the end whose face (the planar face the hole opens on) isn't mating
        for c in h["ends"]:
            on = [i for i, f in enumerate(s0.Faces) if isinstance(f.Surface, Part.Plane) and abs(abs(normal(f).dot(h["axis"])) - 1) < 1e-6
                  and abs((c - f.CenterOfMass).dot(h["axis"])) < 1e-3 and f.distToShape(Part.Vertex(c))[0] < h["r"]]
            if on and not (set(on) & mate): hd.append((c, h["axis"], h["r"]))
    info = dict(mate=len(mate), bed=len(bed), down=len(down), heads=len(hd), failed=[], dropped=[])
    log.append(f"  faces {len(s0.Faces)}: mating {sorted(mate)}, bed {sorted(bed)}, downward {sorted(down)}; head seats {len(hd)}")

    def fidx(shape, f): return next((i for i, g in enumerate(shape.Faces) if g.isSame(f)), None)
    def head_cap(e):
        """the largest round/blend that keeps clear of every head seat: the gap from the edge to the seat's rim"""
        cap = 99.0
        if RED == "seat": return cap
        for c, a, r in hd:
            # the seat disc, a thin cylinder on the seat plane
            disc = Part.Face(Part.Wire(Part.makeCircle(r, c, a)))
            d = e.distToShape(disc)[0]
            cap = min(cap, d - 0.2)
        return cap

    def classify(shape, mset, bset, dset, orig):
        """map the current shape's faces to free / mating / bed / down by matching the original faces (same surface)"""
        tag = {}
        for i, f in enumerate(shape.Faces):
            for j, g in enumerate(orig.Faces):
                if f.Surface.__class__ is g.Surface.__class__ and isinstance(f.Surface, Part.Plane) and \
                        abs(normal(f).dot(normal(g)) - 1) < 1e-6 and abs((f.CenterOfMass - g.CenterOfMass).dot(normal(g))) < 1e-4 and \
                        f.BoundBox.intersect(g.BoundBox):
                    if j in bset: tag[i] = "bed"           # the bed first: a bed face that also sits on the bar is the bed
                    elif j in mset: tag[i] = "mate"
                    elif j in dset: tag[i] = "down"
                    else: tag[i] = tag.get(i, "free")
            tag.setdefault(i, "bore" if pc.is_bore(f) else ("free" if isinstance(f.Surface, Part.Plane) else "round"))
        return tag

    # ---- 1. inside blends
    cur = s0
    tag = classify(cur, mate, bed, down, s0)
    inside = []
    for e in cur.Edges:
        if not isline(e): continue
        inf = pc._edge_info(cur, e)
        if inf is None or inf[4] or inf[5] < 30 or onk(e): continue
        f1, f2 = inf[0], inf[1]
        t1, t2 = tag[fidx(cur, f1)], tag[fidx(cur, f2)]
        if t1 != "free" or t2 != "free": continue
        r = min(R_IN, head_cap(e))
        if r < 0.5: info["dropped"].append(("blend", _mid(e), "head seat")); continue
        inside.append((e, r))
    if inside:
        ok = []
        for e, r in inside:        # each blend alone: valid and clear of every neighbour, else dropped
            try:
                t = cur.makeFillet(r, [e])
                add = t.cut(cur)
                hit = sum(add.common(n).Volume for n in nb if add.BoundBox.intersect(n.BoundBox)) if add.Solids else 0.0
                if good(t) and hit < 1e-3: ok.append((e, r))
                else: info["dropped"].append(("blend", _mid(e), f"hits a neighbour {hit:.3f}" if hit >= 1e-3 else "invalid"))
            except Exception as ex: info["dropped"].append(("blend", _mid(e), str(ex)[:40]))
        if ok:
            cur = fillet_each(cur, ok, info, "blend")
            log.append(f"  inside blends: {len(ok)} of {len(inside)}")
    if kp is not None or os.environ.get("CAST_DEBUG"): log.append(f"  tol {cur.getTolerance(1):.4f} valid before step 2: {cur.isValid()}")
    # ---- 2. outside rounds
    # faces merged first where that stays good: a coplanar split left by the build (lite-88 slot 5: two stub edges,
    # 0.27 and 2.0, meeting the leg's back corner) makes OCC refuse every round that ends there, at any radius, and
    # the 1.0 top chamfer then takes the edge (owner 2026-12-02: "there is this strange bevel"). Merged, slot 5's
    # refused rounds went from 10 to the 2 that slots 1 and 2 also have.
    u = cur.removeSplitter()
    if good(u) and len(u.Faces) < len(cur.Faces):
        log.append(f"  faces merged before the rounds: {len(cur.Faces)} -> {len(u.Faces)}"); cur = u
    tag = classify(cur, mate, bed, down, s0)
    rounds = []
    for e in cur.Edges:
        if not isline(e): continue
        inf = pc._edge_info(cur, e)
        if inf is None or not inf[4] or inf[5] < 30 or onk(e): continue
        f1, f2 = inf[0], inf[1]
        t1, t2 = tag[fidx(cur, f1)], tag[fidx(cur, f2)]
        if "bore" in (t1, t2) or "round" in (t1, t2): continue
        if "bed" in (t1, t2): continue                         # the taper does the bed's edges
        if t1 == "free" and t2 == "free":
            r = min(R_OUT, width_at(f1, e) / 2 - 0.05, width_at(f2, e) / 2 - 0.05, head_cap(e))
            if r >= 0.6: rounds.append((e, r)); continue
    if rounds:
        cur = fillet_each(cur, rounds, info, "round")
        log.append(f"  outside rounds: {len(rounds)} (R {min(r for _, r in rounds):.2f}..{max(r for _, r in rounds):.2f})")
    if kp is not None or os.environ.get("CAST_DEBUG"): log.append(f"  tol {cur.getTolerance(1):.4f} valid before step 3: {cur.isValid()}")
    # ---- 3. mating / downward edge breaks: MATE chamfer on the edges still sharp
    tag = classify(cur, mate, bed, down, s0)
    ch = []
    for e in cur.Edges:
        if not isline(e): continue
        inf = pc._edge_info(cur, e)
        if inf is None or not inf[4] or inf[5] < 30 or onk(e): continue
        t1, t2 = tag[fidx(cur, inf[0])], tag[fidx(cur, inf[1])]
        if "bore" in (t1, t2) or "bed" in (t1, t2): continue
        if min(width_at(inf[0], e), width_at(inf[1], e)) < 2 * MATE + 0.2: info["dropped"].append(("chamfer", _mid(e), "narrow")); continue
        ch.append(e)
    if ch:
        n0 = len(ch); cur = chamfer_each(cur, ch, MATE, info)
        log.append(f"  edge breaks {MATE}: {n0}")
    if kp is not None or os.environ.get("CAST_DEBUG"): log.append(f"  tol {cur.getTolerance(1):.4f} valid before step 4: {cur.isValid()}")
    # ---- 4. the first layer: a taper band
    if os.environ.get("CAST_DUMP"):          # debugging: the shape and keep the taper gets (print frame)
        cur.exportBrep(os.environ["CAST_DUMP"] + "/pre_taper.brep")
        if kp is not None: kp.exportBrep(os.environ["CAST_DUMP"] + "/keep.brep")
    cur, ok = taper(cur, z0, MATE, keep=kp)
    if not ok: info["failed"].append(("taper", "", ""))
    if kp is not None or os.environ.get("CAST_DEBUG"): log.append(f"  tol {cur.getTolerance(1):.4f} valid before step 5: {cur.isValid()}")
    # ---- 5. top chamfers on edges still sharp
    if os.environ.get("CAST_DUMP"): cur.exportBrep(os.environ["CAST_DUMP"] + "/pre_top.brep")
    cur2, ci = pc.chamfer(cur, V(0, 0, 1), bottom=MATE, top=1.0, step=0.2, leave=lambda e: e.BoundBox.ZMin < z0 + MATE + 1e-3 or onk(e))
    if good(cur2): cur = cur2
    log.append(f"  top chamfers: {ci['top']} (reduced {len(ci['reduced'])}, skipped {len(ci['skipped'])}, failed {len(ci.get('failed', []))})")
    if kp is not None or os.environ.get("CAST_DEBUG"): log.append(f"  tol {cur.getTolerance(1):.4f} valid before step 6: {cur.isValid()}")
    # ---- 6. any outside edge still sharp (a narrow face's, one OCC refused above): the smallest break that takes
    left = []
    for e in cur.Edges:
        if not isline(e) or e.Length < 0.5: continue
        inf = pc._edge_info(cur, e)
        if inf is None or not inf[4] or inf[5] <= 60.0 or pc.is_bore(inf[0]) or pc.is_bore(inf[1]) or onk(e): continue
        left.append(e)
    for e in left:
        x = _find(cur, e)
        if x is None: continue
        for how, dd in (("chamfer", 0.3), ("fillet", 0.3), ("chamfer", 0.2), ("fillet", 0.2)):
            try:
                _trace(f"{how} {dd}", [x]); o = cur.makeChamfer(dd, [x]) if how == "chamfer" else cur.makeFillet(dd, [x])
                if good(o) and _find(o, e) is None:
                    cur = o; info.setdefault("breaks", []).append((_mid(e), how, dd)); break
            except Exception: pass
    if left: log.append(f"  last edge breaks: {len(left)} {info.get('breaks', [])[-len(left):]}")
    if kp is not None or os.environ.get("CAST_DEBUG"): log.append(f"  tol {cur.getTolerance(1):.4f} valid before step 7: {cur.isValid()}")
    out = rigid(cur, Pi)
    if not out.isValid() and cur.isValid():
        # the move back can break a valid solid's fillet edges (LESSONS.md: transformShape copy=True and offset
        # curves); fix() repairs it (lite-88's one piece, 2026-12-02)
        out.fix(1e-7, 1e-7, 1e-7); info["refixed"] = out.isValid()
    return out, info


def _mid(e): return tuple(round(c, 1) for c in e.valueAt((e.FirstParameter + e.LastParameter) / 2))


def _find(shape, e):
    """the edge of shape on e's line, or None"""
    return pc._on_line(e, shape)


def fillet_each(cur, items, info, kind):
    """all at once if OCC takes it, else one at a time (longest first), each at r, else r/2"""
    by_r = {}
    for e, r in items: by_r.setdefault(round(r, 2), []).append(e)
    try:
        doc = FreeCAD.newDocument("lite86_scratch", hidden=True)
    except TypeError:
        doc = FreeCAD.newDocument("lite86_scratch")
    try:
        b = doc.addObject("Part::Feature", "B"); b.Shape = cur
        f = doc.addObject("Part::Fillet", "F"); f.Base = b
        idx = []
        for e, r in items:
            i = next((k for k, x in enumerate(cur.Edges) if x.isSame(e)), None)
            if i is not None: idx.append((i + 1, r, r))
        f.Edges = idx; doc.recompute()
        o = f.Shape.copy()
    finally:
        FreeCAD.closeDocument(doc.Name)
    if good(o) and all(_find(o, e) is None for e, _ in items):
        return o
    for e, r in sorted(items, key=lambda t: -t[0].Length):
        x = _find(cur, e)
        if x is None: continue
        for rr in (r, r / 2):
            try:
                o = cur.makeFillet(rr, [x])
                if good(o): cur = o; break
            except Exception: pass
        else: info["failed"].append((kind, _mid(e), r))
    return cur


def _trace(what, edges):
    """CAST_TRACE=<file>: append each chamfer/fillet call before it runs (an OCC segfault can't be caught; the file's
    last line is then the call that crashed: slot 5's holder cast, lite-88)"""
    fn = os.environ.get("CAST_TRACE")
    if fn:
        with open(fn, "a") as f: f.write(f"{what} {[_mid(e) for e in edges][:6]}\n")


def chamfer_each(cur, edges, d, info):
    try:
        _trace(f"chamfer_each all d {d}", edges); o = cur.makeChamfer(d, edges)
        if good(o): return o
    except Exception: pass
    for e in sorted(edges, key=lambda e: -e.Length):
        x = _find(cur, e)
        if x is None: continue
        done = False
        for how, dd in (("chamfer", d), ("chamfer", 0.3), ("fillet", d), ("fillet", 0.3)):   # an edge break, whichever takes
            try:
                _trace(f"{how} {dd}", [x]); o = cur.makeChamfer(dd, [x]) if how == "chamfer" else cur.makeFillet(dd, [x])
                if good(o) and _find(o, e) is None:
                    cur = o; done = True
                    if (how, dd) != ("chamfer", d): info.setdefault("breaks", []).append((_mid(e), how, dd))
                    break
            except Exception: pass
        if not done: info["dropped"].append(("chamfer", _mid(e), "refused; left to step 6"))
    return cur


TAPER_VOL_FRAC = 0.03      # a taper that moves a part's volume more than this has lost or doubled something


def taper(sh, z0, c, keep=None):
    """lite-78's first-layer taper, for any number of bed faces: the bottom c cut off and each bed face, extruded c
    down from z0 + c with a 45 degree inward draft, fused back. Only the face's OUTER wire is drafted: a tapered
    Part::Extrusion drafts the holes too and closes each bore by c at the bed (an M5 clearance hole D5.5 -> D4.5 in the
    first layer; found by lite-87's screw check, 2026-11-30); the holes are cut straight through the band."""
    feet = [f for f in sh.Faces if isinstance(f.Surface, Part.Plane) and f.BoundBox.ZMax < z0 + 1e-6]
    if not feet: return sh, False
    slab = None
    try: doc = FreeCAD.newDocument("lite86_taper", hidden=True)
    except TypeError: doc = FreeCAD.newDocument("lite86_taper")
    bands = []
    try:
        for k, ft in enumerate(feet):
            fo = doc.addObject("Part::Feature", f"foot{k}"); fo.Shape = Part.Face(ft.OuterWire).translated(V(0, 0, c))
            ex = doc.addObject("Part::Extrusion", f"band{k}"); ex.Base = fo; ex.DirMode = "Custom"; ex.Dir = V(0, 0, -1)
            ex.LengthFwd = c; ex.Solid = True; ex.TaperAngle = -45.0
        doc.recompute()
        bands = [doc.getObject(f"band{k}").Shape.copy() for k in range(len(feet))]
        if RED != "taper":
            for k, ft in enumerate(feet):
                for w in ft.Wires:
                    if w.isSame(ft.OuterWire): continue
                    hole = Part.Face(Part.Wire(w.Edges)).extrude(V(0, 0, c + 2)).translated(V(0, 0, -1))
                    bands[k] = bands[k].cut(hole)
    finally:
        FreeCAD.closeDocument(doc.Name)
    bb = sh.BoundBox
    # the slab starts 1 mm under the bed: its face IN the bed plane made the cut come back invalid and uncut (lite-88
    # slot 1 with the squared hex edge, 2026-12-02), and the fuse below then returned keep's first layer alone
    top = sh.cut(Part.makeBox(bb.XLength + 20, bb.YLength + 20, c + 1.0, V(bb.XMin - 10, bb.YMin - 10, z0 - 1.0)))
    if keep is not None:
        # lite-88: sh contains keep (upstream's keyslot plate, kept as it is): keep's own first layer goes back in, so
        # its bed edges stay as upstream draws them and only the rest of sh is tapered (keep against a box only: a
        # boolean between sh and keep, its near-copy, is unreliable, LESSONS.md)
        ks = keep.common(Part.makeBox(bb.XLength + 20, bb.YLength + 20, c + 1e-3, V(bb.XMin - 10, bb.YMin - 10, z0)))
        # keep must lie inside sh: a first layer put back where sh has no material is a 0.5 mm skin hanging off the
        # part (lite-88 preview: upstream's whole plate given as keep, where the one piece trims it; owner 2026-12-02)
        out_ = [p_ for f_ in ks.Faces for p_ in f_.tessellate(0.2)[0][::4] if not sh.isInside(p_, 0.01, True)]
        if out_: raise ValueError(f"taper: keep's first layer is not inside the shape ({len(out_)} points, e.g. {out_[0]})")
    t = top.fuse(bands).removeSplitter()
    if keep is not None:      # after the bands: all in one fuse came back a null shape (lite-88 slot 1, 2026-12-02)
        t = t.fuse(ks).removeSplitter()
    # and by volume: "valid, one solid" passed an 858 mm3 sliver for a 45644 mm3 part (the same run); the taper only
    # trims the first layer's rim, so the part keeps all but a few percent
    vol_ok = top.isValid() and abs(t.Volume - sh.Volume) < TAPER_VOL_FRAC * sh.Volume
    ok = all(b.isValid() and (len(b.Solids) == 1 or keep is not None) for b in bands) and t.isValid() and len(t.Solids) == 1 and vol_ok
    return (t, True) if ok else (sh, False)


# ---------------------------------------------------------------- the pass
# lite-33's dock-move clearance check (its numbers): each slot's carried head (head + MadMax plate + tube + the empty
# carriage at the pickup) at the keyslot slide and detach poses, >= CLEAR from every changed part
PAT = "LLRLR"
SLOTS = [("Left Toolhead", "Left Dock"), ("Toolhead slot 2 (L)", "Dock slot 2 (L)"), ("Toolhead slot 3 (R)", "Dock slot 3 (R)"),
         ("Toolhead slot 4 (L)", "Dock slot 4 (L)"), ("Right Toolhead", "Right Dock")]
CARRIED_DZ, DETACH, CLEAR = -0.315, 5.0, 2.0
DY_DETACH, DY_PARK = range(-6, 61, 2), (-6, -4, -2, 0)
NEAR = 6.0                  # mm: neighbours this close are mating candidates and blend clearance
STUB = 1.05                # mm: a sharp stub this short, where three edge breaks meet, is let through (logged)
CONTACT_TOL = 0.05         # mm3: a face lying on a face reads as a sliver of overlap (LESSONS.md, lite-85)
GROW_MAX = 60.0             # mm3 a part may gain (its inside blends); anything else would be a bug
TOL_MAX = 0.05             # mm: a fillet/chamfer result looser than this is refused like an invalid one (lite-88's end
                           # brackets: one 0.5 edge break came back valid with a 1.96 mm tolerance, and the part's
                           # BoundBox 7 times its size; so did lite-86's three side brackets). Upstream's keyslot plates
                           # carry 0.0103 of their own, hence not 0.01


def good(o):
    """one valid solid, its tolerances tight"""
    return (not o.isNull()) and o.isValid() and len(o.Solids) == 1 and o.getTolerance(1) <= TOL_MAX


def tree(o):
    out = [o]
    for k in (getattr(o, 'Group', []) or []): out += tree(k)
    return out


def box_gap(a, b):
    d = [max(0.0, a.XMin - b.XMax, b.XMin - a.XMax), max(0.0, a.YMin - b.YMax, b.YMin - a.YMax), max(0.0, a.ZMin - b.ZMax, b.ZMin - a.ZMax)]
    return (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** 0.5


def overhangs(sh, up, allowed, max_deg=45.0, n=6):
    """faces of sh (model frame) that, printed with `up` up, face down steeper than max_deg above the first-layer band,
    sampled n x n; holes R <= 3 on a level axis (bridged arcs) left out; a face whose centre lies in an `allowed` box
    (the part's own bridges / owner-approved support) is reported apart. -> (bad, allowed_hits)"""
    P = to_print(up); s = rigid(sh, P); z0 = s.optimalBoundingBox().ZMin      # (BoundBox is loose on fillets: LESSONS.md)
    lim = -math.cos(math.radians(max_deg)) - 1e-3
    bad, ok = [], []
    for f in s.Faces:
        if f.BoundBox.ZMax < z0 + 0.6 or f.Area < 1.0: continue
        srf = f.Surface
        if isinstance(srf, Part.Cylinder) and srf.Radius <= 3.0 + 1e-6 and abs(srf.Axis.z) < 1e-6 and pc.is_bore(f): continue
        u0, u1, v0, v1 = f.ParameterRange; hit = 0
        for i in range(n):
            for j in range(n):
                q = f.valueAt(u0 + (u1 - u0) * (i + 0.5) / n, v0 + (v1 - v0) * (j + 0.5) / n)
                if not f.isInside(q, 1e-6, True) or q.z < z0 + 0.6: continue
                if f.normalAt(*f.Surface.parameter(q)).z < lim: hit += 1
        if not hit: continue
        c = rigid(f, P.inverse()).CenterOfMass
        rec = (type(srf).__name__, round(c.x, 1), round(c.y, 1), round(c.z, 1), round(f.Area, 1))
        (ok if any(b.isInside(c) for b in allowed) else bad).append(rec)
    return bad, ok


def bed_bores_open(sh, up, c=MATE):
    """each bore that opens on the bed face (in the print frame `up` up) clear down through the first layer: a probe
    0.05 under the bore's radius, from below the bed to 0.5 into the bore, meets nothing -> [(r, centre, mm3)] blocked"""
    s = rigid(sh, to_print(up)); z0 = s.optimalBoundingBox().ZMin; bad = []
    for f in s.Faces:
        srf = f.Surface
        if not (isinstance(srf, Part.Cylinder) and abs(abs(srf.Axis.z) - 1) < 1e-6 and pc.is_bore(f)): continue
        if f.BoundBox.ZMin > z0 + c + 0.05: continue
        q = V(srf.Center.x, srf.Center.y, z0 - 1)
        v = Part.makeCylinder(srf.Radius - 0.05, f.BoundBox.ZMin - z0 + 1.5, q, V(0, 0, 1)).common(s).Volume
        if v > 1e-3: bad.append((round(srf.Radius, 2), tuple(round(x, 1) for x in q), round(v, 3)))
    return bad


def grown(new, old, d=1e-5):
    """the volume of new outside old. A cut, common or fuzzy cut of two near-copies sharing faces came back whole or
    empty (lite-86's dry runs: 9942 mm3 for a part that gained 2.8); with old moved 1e-5 off the shared faces the
    boolean works. The smaller of two opposite shifts (each off by ~area x 1e-5)."""
    return min(new.cut(old.translated(V(d, d, d) * k)).Volume for k in (1, -1))


def mating_area(sh, nbrs):
    """the area of sh's planar faces touching any neighbour"""
    return sum(contact(f, nbrs) for f in sh.Faces)


def seats(sh, nbrs):
    """each head seat [(centre, axis, R)] of sh (model frame): the clearance hole's end on a face no neighbour touches"""
    out = []
    for h in heads(sh):
        for c in h["ends"]:
            on = [f for f in sh.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(normal(f).dot(h["axis"])) - 1) < 1e-6
                  and abs((c - f.CenterOfMass).dot(h["axis"])) < 1e-3 and f.distToShape(Part.Vertex(c))[0] < h["r"]]
            if on and not any(contact(f, nbrs) > TOUCH for f in on): out.append((c, h["axis"], h["r"]))
    return out


def seat_flat(sh, c, a, r, hole_r, n=24, m=4):
    """the fraction of the seat ring (hole_r..r round the hole, on the seat's plane) that lies on sh's flat faces there,
    sampled (n around x m across; Face.common of two coplanar faces comes back empty here)"""
    fs = [f for f in sh.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(normal(f).dot(a)) - 1) < 1e-6
          and abs((c - f.CenterOfMass).dot(a)) < 1e-3]
    u = a.cross(V(1, 0, 0) if abs(a.x) < 0.9 else V(0, 1, 0)); u.normalize(); w = a.cross(u)
    pts = [c + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * (hole_r + (r - hole_r) * (j + 0.5) / m)
           for i in range(n) for j in range(m)]
    on = sum(1 for q in pts if any(f.isInside(q - normal(f) * (q - f.CenterOfMass).dot(normal(f)), 1e-4, True) for f in fs))
    return on / len(pts)


def convex_sharp(sh, nbrs):
    """line edges (not on a bore) where two faces still meet at > 60 degrees and the edge is convex -> (sharp, milled):
    milled = those between two faces that both bear on a neighbour (at the extrusion's own rounded corner: the break
    OCC refuses there is harmless); stubs = those up to STUB long, left where three edge breaks meet (OCC refuses them)"""
    out, milled, stubs = [], [], []
    for e in sh.Edges:
        if not isline(e) or e.Length < 0.5: continue
        inf = pc._edge_info(sh, e)
        if inf is None or not inf[4] or inf[5] <= 60.0 or pc.is_bore(inf[0]) or pc.is_bore(inf[1]): continue
        rec = _mid(e) + (round(e.Length, 2),)
        if contact(inf[0], nbrs) > TOUCH and contact(inf[1], nbrs) > TOUCH: milled.append(rec)
        elif e.Length <= STUB: stubs.append(rec)
        else: out.append(rec)
    return out, milled, stubs


def main(p):
    import linkgeo
    os.environ["LITE78_AS_LIB"] = "1"
    import lite78_front17 as l78
    sys.path.insert(0, f"{_REPO}/platform/render")
    import colours
    pr = p.open(SRC); doc = pr.doc
    n_before = len(pr.leaves)
    by = {}
    for o in pr.leaves: by.setdefault(o.Label, []).append(o)
    for lab in OURS: p.check(len(by.get(lab, [])) == 1 and by[lab][0].TypeId == "Part::Feature", f"{lab}: one Part::Feature ({len(by.get(lab, []))})")
    if p.errs: return p.finish([])
    obs = {lab: by[lab][0] for lab in OURS}
    old = {lab: pr.shapes[obs[lab].Name] for lab in OURS}
    p.log("the slots 3+4 hanger and filler stay as lite-85 has them (owner 2026-11-30: redesigned in lite-87)")
    todo = [lab for lab in OURS if lab not in (HANGER, FILLER)]
    names = {obs[l].Name for l in OURS}
    allb = FreeCAD.BoundBox()
    for l in OURS: allb.add(old[l].BoundBox)
    allb.enlarge(NEAR)
    region = [o for o in pr.leaves if o.Name not in names and pr.shapes[o.Name].BoundBox.intersect(allb)]
    bar = next(pr.shapes[o.Name] for o in pr.leaves if o.Label.startswith("2020 dock bar")).BoundBox
    new, nbs = {}, {}
    for lab in todo:
        sh = old[lab]; g = FreeCAD.BoundBox(sh.BoundBox); g.enlarge(NEAR)
        nb = [pr.shapes[o.Name] for o in region if pr.shapes[o.Name].BoundBox.intersect(g)]
        nb += [old[l] for l in OURS if l != lab and old[l].BoundBox.intersect(g)]
        nbs[lab] = nb
        log = []
        out, info = cast(sh, UP[lab], nb, log=log)
        p.log(f"{lab}: printed with {tuple(round(c) for c in UP[lab])} up; {len(nb)} neighbours")
        for x in log: p.log(x)
        p.log(f"  failed {info['failed']}; dropped {info['dropped']}")
        p.check(not info["failed"], f"{lab}: every cast step took ({info['failed']})")
        p.check(out.isValid() and len(out.Solids) == 1, f"{lab}: one valid solid, {sh.Volume:.0f} -> {out.Volume:.0f} mm3")
        grow = grown(out, sh)
        p.check(grow < GROW_MAX, f"{lab}: gains only its inside blends outside its lite-85 self ({grow:.1f} mm3 < {GROW_MAX})")
        # the milled faces: the contact with the bar, plates and uprights kept, less the edge breaks
        a0, a1 = mating_area(sh, nb), mating_area(out, nb)
        p.check(a0 > 0 and a1 >= 0.8 * a0, f"{lab}: bears on its neighbours over {a1:.0f} mm2 of {a0:.0f} ({a1 / a0 * 100:.0f}%, >= 80)")
        for c, a, r in seats(sh, nb):
            got = seat_flat(out, c, a, r, 2.75)
            p.check(got > 0.999, f"{lab}: the M5 head's seat at {tuple(round(v, 1) for v in c)} flat (R {r}: {got * 100:.1f}% of its ring)")
        bb_ = bed_bores_open(out, UP[lab])
        p.check(not bb_, f"{lab}: every bore on the bed open through the first layer ({len(bb_)} blocked: {bb_[:4]})")
        sharp, milled, stubs = convex_sharp(out, nb)
        p.check(not sharp, f"{lab}: no sharp outside edge left ({sharp[:6]}); between two milled faces: {milled}; stubs <= {STUB} mm: {stubs}")
        # nothing hangs in print but one named face on the dock bar: the side brackets' bridge (the rear leg's face on
        # the bar's rear face, spanning the bar's channel between the web and the bar bridge)
        sb = sh.BoundBox; m = MATE + 0.1
        if lab in SIDE: allowed = [FreeCAD.BoundBox(sb.XMin, bar.YMax - m, bar.ZMin - m, sb.XMax, bar.YMax + m, bar.ZMax + m)]
        else: allowed = []
        bad, okh = overhangs(out, UP[lab], allowed)
        p.check(not bad, f"{lab}: prints without supports but on its named bridge / support faces {[(r[1], r[2], r[3], r[4]) for r in okh]}: "
                f"{len(bad)} faces hang {bad[:6]}")
        new[lab] = out
    if p.errs: return p.finish([])
    # ---- the dock bar's stray hole (owner 2026-11-30, on the renders: "what is this hole for?"): lite-31 made the bar
    # by moving a copy of the bed frame's 2020 (1), and it kept that bar's D5 cross hole at mid-length (front slot floor
    # into the centre bore). Nothing on the dock bar uses it (BOM: the dock bar is "no machining"): filled, the centre
    # bore cut back through
    bar_o = next(o for o in pr.leaves if o.Label.startswith("2020 dock bar"))
    bar_s = pr.shapes[bar_o.Name]
    p.check(bar_o.TypeId == "Part::Feature", f"the dock bar is a Part::Feature ({bar_o.TypeId})")
    def cross_holes(sh):
        return [f for f in sh.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.5) < 0.01
                and abs(abs(f.Surface.Axis.y) - 1) < 1e-6]
    ch = cross_holes(bar_s)
    p.check(len(ch) >= 1, f"the dock bar's cross hole: {len(ch)} faces at {[tuple(round(v, 1) for v in f.BoundBox.Center) for f in ch]}")
    bores = [f for f in bar_s.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.5) < 0.01 and abs(abs(f.Surface.Axis.x) - 1) < 1e-6]
    if p.errs: return p.finish([])
    hb = FreeCAD.BoundBox()
    for f in ch: hb.add(f.BoundBox)
    c = hb.Center
    # the extrusion is the same profile all along: the 20 mm round the hole replaced by the 20 mm next to it (a plug
    # cylinder left its skin in the profile's hollows: the first try, 4 faces left)
    bb_ = bar_s.BoundBox; W = 20.0
    cut = Part.makeBox(W, bb_.YLength + 2, bb_.ZLength + 2, V(c.x - W / 2, bb_.YMin - 1, bb_.ZMin - 1))
    seg = bar_s.common(cut.translated(V(-W, 0, 0))).translated(V(W, 0, 0))
    p.check(not cross_holes(seg), "the copied length has no cross hole")
    bar_new = bar_s.cut(cut).fuse(seg).removeSplitter()
    bc = bores[0].Surface.Center; ba = bores[0].Surface.Axis; bz = bc + ba * (V(c.x, 0, 0) - bc).dot(ba)    # the bore's axis at the hole's X
    left = cross_holes(bar_new)
    p.check(bar_new.isValid() and len(bar_new.Solids) == 1 and not left,
            f"the dock bar: hole filled ({bar_s.Volume:.1f} -> {bar_new.Volume:.1f} mm3, +{bar_new.Volume - bar_s.Volume:.1f}; cross-hole faces left {len(left)})")
    probe = Part.makeCylinder(2.4, 10.0, V(c.x - 5.0, bz.y, bz.z), V(1, 0, 0))
    p.check(bar_new.common(probe).Volume < 1e-3, f"the dock bar's centre bore still open through the filled spot ({bar_new.common(probe).Volume:.4f} mm3)")
    if p.errs: return p.finish([])
    # ---- the printer: no new overlap (but each part's own old self), no part into another
    # (lite-85's redo: a boolean against a many-solid leaf, a Bowden tube's 499 solids, fails and reads as a hit;
    # it's redone solid by solid; CONTACT_TOL for a face lying on a face)
    cand = [(lab, new[lab], o) for lab in todo for o in pr.leaves if o.Name not in names and pr.boxes[o.Name].intersect(new[lab].BoundBox)]
    vols = p.volumes([(s, pr.shapes[o.Name]) for _, s, o in cand])
    hits, redone = [], 0
    for (lab, s, o), v in zip(cand, vols):
        if v == float("inf"):
            redone += 1; v = 0.0
            for x in pr.shapes[o.Name].Solids:
                if x.BoundBox.intersect(s.BoundBox):
                    try: v += s.common(x).Volume
                    except Exception: v = float("inf"); break
        if v > CONTACT_TOL: hits.append((lab[:28], o.Label[:40], round(v, 3)))
    p.check(not hits, f"{len(hits)} new collisions vs the printer ({len(cand)} pairs checked, {redone} redone solid by solid): {hits[:6]}")
    pairs = [(a, b) for i, a in enumerate(todo) for b in todo[i + 1:] + [HANGER, FILLER] if new[a].BoundBox.intersect((new.get(b) or old[b]).BoundBox)]
    vols = p.volumes([(new[a], new.get(b) or old[b]) for a, b in pairs])
    hit = [(a[:22], b[:22], round(v, 3)) for (a, b), v in zip(pairs, vols) if v > 1e-3]
    p.check(not hit, f"the dock parts clear of each other: {hit}")
    # ---- lite-33's dock moves: every carried head clears every cast part by CLEAR
    obj = lambda lab: next(o for o in doc.Objects if o.Label == lab)
    slots = []
    for i, (h, d) in enumerate(SLOTS, 1):
        ks = [o for o in tree(obj(d)) if litelib.is_leaf(o) and o.Label.startswith("Dock Asembly")]
        p.check(len(ks) == 1, f"{d}: one keyslot plate ({len(ks)})")
        kb = pr.shapes[ks[0].Name].BoundBox
        slots.append(dict(n=i, k=PAT[i - 1], head=obj(h), dock=obj(d), kb=kb))
    if p.errs: return p.finish([])
    tubes = {s["n"]: [o for o in tree(s["head"]) if litelib.is_leaf(o) and o.Label.startswith("Bowden")] for s in slots}
    tubes[1] = [o for o in tubes[1] if o.Label == "Bowden Left"]; tubes[5] = [obj("Bowden Right")]
    car = {s["k"]: (s, [o for c in tree(s["dock"]) if c.TypeId == 'App::Part' and c.Label.startswith("Carriage")
                        for o in tree(c) if litelib.is_leaf(o)]) for s in (slots[0], slots[-1])}
    parts = [(lab, new[lab]) for lab in todo]
    sweep = {}
    for s in slots:
        rs, cl = car[s["k"]]
        cdx = s["kb"].XMin - rs["kb"].XMin
        mine = [o for o in tree(s["head"]) + tree(s["dock"]) if litelib.is_leaf(o) and not o.Label.startswith(("Bowden", "Dock Asembly", "Dock bracket", "Dock pair"))
                and o.Name not in {c.Name for c in cl}] + tubes[s["n"]]
        group = [(o.Label, pr.shapes[o.Name]) for o in mine] + [(o.Label, pr.shapes[o.Name].translated(V(cdx, 0, 0))) for o in cl]
        det = DETACH if s["k"] == "L" else -DETACH
        poses = [(0.0, dy) for dy in DY_PARK] + [(det, dy) for dy in DY_DETACH]
        tasks, keys = [], []
        for dx, dy in poses:
            for lab, sh in group:
                m = sh.BoundBox; mb = FreeCAD.BoundBox(m.XMin + dx, m.YMin + dy, m.ZMin + CARRIED_DZ, m.XMax + dx, m.YMax + dy, m.ZMax + CARRIED_DZ)
                for plab, psh in parts:
                    g = box_gap(mb, psh.BoundBox)
                    if g < CLEAR + 1.0:
                        tasks.append((psh, sh.translated(V(dx, dy, CARRIED_DZ)))); keys.append((f"{lab} @x{dx:+.0f} y{dy:+.0f}", plab, g))
        ds = p.map(litelib._t_dist, tasks)
        res = []
        for (k, plab, g), d in zip(keys, ds):
            if isinstance(d, litelib._Err): raise RuntimeError(f"distToShape failed for {k} vs {plab}: {d.msg}")
            res.append((max(d, g), k, plab))
        dmin = min(res)[0] if res else float("inf")
        near = sorted((round(d, 2), k, plab[:24]) for d, k, plab in res if d < CLEAR)
        sweep[s["n"]] = round(dmin, 2)
        p.log(f"slot {s['n']}: nearest {sorted((round(d, 2), k, plab[:24]) for d, k, plab in res)[:3]}")
        p.check(not near, f"slot {s['n']} ({s['k']}) carried head + carriage, {len(poses)} dock poses ({len(tasks)} pairs): min {dmin:.2f} mm {near[:3]}")
    if p.errs: return p.finish([])
    # ---- write, in each part's own frame
    cmap = colours.load(f"{_REPO}/cad/render/colours.json")
    def gpath(o):
        r, q = [], o.getParentGeoFeatureGroup()
        while q is not None: r.append(q.Label); q = q.getParentGeoFeatureGroup()
        return " / ".join(reversed(r))
    mat = lambda o: getattr(getattr(o, 'ShapeMaterial', None), 'Name', '') or 'Default'
    role0 = {lab: colours.role_of(cmap, obs[lab].Label, gpath(obs[lab]), mat(obs[lab])) for lab in todo}
    for lab in todo:
        o = obs[lab]; o.Shape = l78.to_local(o, new[lab])
    bar_o.Shape = l78.to_local(bar_o, bar_new)
    doc.recompute(); pr.refresh()
    for lab in todo:
        o = obs[lab]; g = linkgeo.gshape(o)
        d = abs(g.Volume - new[lab].Volume) + (g.BoundBox.Center - new[lab].BoundBox.Center).Length
        p.check(d < 1e-3, f"{lab}: written in place ({d:.5f}), under {gpath(o)!r}")
        r_ = colours.role_of(cmap, o.Label, gpath(o), mat(o))
        # (no colour rule names these parts and their material reads Default: they render in their model colour,
        # as before; lite-33's "role printed" check predates lite-63's materials and the colour map)
        p.check(r_ == role0[lab], f"{lab}: material {mat(o)}, role {r_} (unchanged)")
    gb = linkgeo.gshape(bar_o)
    p.check(abs(gb.Volume - bar_new.Volume) < 1e-3 and not cross_holes(gb), f"the dock bar written in place, no cross hole ({gb.Volume:.1f} mm3)")
    p.check(len(pr.leaves) == n_before, f"solids unchanged: {len(pr.leaves)} (lite-85: {n_before})")
    p.dump({"parts": {lab: dict(up=[round(c) for c in UP[lab]], group=gpath(obs[lab]), volume=round(new[lab].Volume, 1),
                                lite85_volume=round(old[lab].Volume, 1)) for lab in todo},
            "pair_hanger_filler": "unchanged; owner 2026-11-30: redesigned in lite-87",
            "dock_bar": f"the bed-frame copy's D5 cross hole at X {c.x:.1f} filled (+{bar_new.Volume - bar_s.Volume:.1f} mm3)",
            "sweep_min_mm": sweep,
            "src": os.path.basename(SRC)})
    p.check(not RED, f"not a red run ({RED!r})")
    return p.finish([(doc, DST)])


if not os.environ.get("LITE86_AS_LIB"): litelib.Pass("lite86_dock_cast").run(main)
