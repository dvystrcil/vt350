# SPDX-License-Identifier: GPL-3.0-or-later
# The five docks and the keyslot test piece as editable histories (paramdoc): parameter sheet, constrained sketches, pads and
# pockets. A proposal (cad/studies/dock-as-printed-review.md): opens and saves no lite-N model.
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/dock_plates_fc.py
#   DOCK_PART=slot1|slot2|slot3|slot4|slot5|test   one of them (cad/studies/dock_print_fixes_run.sh runs all, then every check)
#   DOCK_FROM=<edited slot4.FCStd>                 take a file you edited (sheet or sketches), rebuild, re-check, export
# Out ($DOCK_FIX_OUT, default ~/Documents/VT350/prints/dock-print-fixes): <part>.FCStd (history + Baked_), <part>-fixed.stl/.step (the part),
# <part>-print.stl (the part with its built-in supports: slice this one, supports off).
#
# Sized for the printer (owner 2026-12-22: "not applying the understanding of how the 3d printer will work"). The sheet holds the
# slicer's line widths and layer height (parts/slice/orca: classic walls, 0.42 outer, 0.45 inner, 0.2 layers); WALL4 and
# WALL6 are what 4 and 6 lines really come to, and thin walls are made one of those. Heights that matter are whole layers.
# Frame: Z = 0 the back (the bed), +Z to the head; the origin is the rear-top magnet; X runs down the plate on a left dock
# and up on a right one (its mirror); Y as the model's.
import FreeCAD, Part, Sketcher, json, math, os, sys, time, traceback
_REPO = os.environ.get("VT350_REPO") or os.getcwd(); sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
import preflight
import builtin_support as bs, paramdoc as pd, printchamfer, floating, teardrop as td
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = os.environ.get("DOCK_FIX_OUT", os.path.expanduser("~/Documents/VT350/prints/dock-print-fixes")); os.makedirs(OUT, exist_ok=True)
PROF = os.path.join(_REPO, "cad/data/print-profile.json"); CH = printchamfer.profile(PROF); TD = td.profile(PROF); BS = bs.profile(PROF)
FROM, PART = os.environ.get("DOCK_FROM"), os.environ.get("DOCK_PART", "slot4")
ORIGIN_Y, ORIGIN_Z = -61.261, 452.3                      # the rear-top magnet in the model
KIND = {"slot1": ("L", "single"), "slot2": ("L", "single"), "slot3": ("R", "pair3"), "slot4": ("L", "pair4"), "slot5": ("R", "single"), "test": ("L", "test")}
SHEET = {
    "LINE_OUT": (0.42, "slicer: outer wall line width"), "LINE_IN": (0.45, "slicer: inner wall line width"), "LAYER": (0.2, "slicer: layer height"),
    "WALL4": ("=2*(LINE_OUT-0.2146*LAYER)/2 + LINE_OUT + 2*(LINE_IN-0.2146*LAYER)", "4 lines side by side (they overlap a little)"),
    "WALL6": ("=2*(LINE_OUT-0.2146*LAYER)/2 + LINE_OUT + 4*(LINE_IN-0.2146*LAYER)", "6 lines side by side"),
    **bs.rows(BS), "SUP_DIA": (4.8, "support tube in a magnet hole, outside"),
    "PLATE_T": (6.0, "plate thickness"), "TOP_CH": ("=5*LAYER", "top edges' chamfer (print-profile.json), whole layers"),
    "HEAD_CLEAR": (0.0, "keyslot wider by this each side (test piece: 0, 0.1, 0.2)"),
    "NECK_HW": (2.25, "keyslot: half width at the lip"), "NECK_LAYERS": (2, "lip's straight part, whole layers"),
    "FLARE_DEG": (40.0, "lip's underside off vertical (supports start at 45)"), "SLOT_HW": (3.25, "keyslot: half width behind the lip"),
    "SLOT_LAYERS": (10, "keyslot depth, whole layers"), "ENTRY_RAD": (3.65, "round the screw head goes in by"), "ENTRY_Y": (6.0, "entry below the magnet"),
    "HEX_AF": (5.82, "magnet hole across flats: press fit on a 6 mm magnet"), "GRIP_A": (3.5, "press fit length before the owner's correction"),
    "GRIP": ("=GRIP_A - 2*LAYER", "press fit length: 3.5 less 2 layers (magnet 3.0)"),
}
HOOKS = {"FT_X": (0.0, "front-top magnet"), "FT_Y": (-20.0, ""), "FT_H": (13.6, "front-top pad height, whole layers (standoff wants 13.69)"),
         "RB_X": (47.75, "rear-bottom magnet"), "RB_Y": (-18.5, ""), "RB_H": (13.4, "rear-bottom pad height, whole layers (standoff wants 13.42)"), "RT_H": (6.0, "rear-top pad height (standoff wants 6.16: the owner dropped that 0.16 pad, lite-72)")}
PLATE = {"PLATE_XA": (-27.0, "plate end, bar side"), "PLATE_XB": (71.0, "plate end, bottom"), "PLATE_YA": (-17.0, "plate front edge"), "PLATE_YB": (2.0, "plate rear edge"),
         "HUMP_Y": (5.7, "humps' top: 0.3 lower than the old plate, so slot 1's head passes slot 2's back as before"), "HUMP": (7.5, "hump half width"), "HUMP_XB": (54.0, "second hump")}
PAIR = {"SCR_XA": (-17.0, "pair screws, bar end"), "SCR_XB": (61.0, "pair screws, bottom end"), "CB_RAD": (2.9, "counterbore (M3 head 5.5)"),
        "CB_LAYERS": (16, "counterbore depth, whole layers (head 3.0)"), "M3_RAD": (1.7, "M3 clearance"), "INS_RAD": (2.35, "slot 4: heat-set insert hole")}
RING = {"BAR": (20.0, "2020 bar"), "BAR_X": (-47.0, "bar's top face"), "BAR_Y": (-34.27, "bar's front face"), "RING_GAP": (0.25, "clearance on the bar"), "SQUISH": (0.5, "window's first-layer chamfer (print-profile.json)"),
        "RELIEF_RAD": (1.0, "corner relief: cylinder radius"), "RELIEF_CUT": (0.5, "corner relief: how far past each face"),
        "LEG_T": (10.0, "ring thickness"), "WINDOW_X": (-10.0, "window's far end"), "FOOT_X": (66.0, "bottom end"), "RAIL_Y": (-31.54, "front rail, inside"),
        "CAP_H": (20.6, "ring height at the cap, whole layers"), "CAP_CH": ("=4*LAYER", "the cap's top edges: its smallest corner is a 1.0 round"), "LUG_X": (-12.5, "tall part ends"), "M5_X": (-37.0, "front M5"), "M5_Z": (8.75, "both M5s above the back"),
        "M5_RAD": (2.75, "M5 clearance"), "M5CB_RAD": (4.75, "M5 counterbore"), "M5CB_D": (5.2, "its depth")}
LIB = bool(os.environ.get("DOCK_AS_LIB")); BREP = os.environ.get("DOCK_BREP")      # DOCK_BREP=<file>: only the finished shape, for cad/passes/lite92_docks.py
LOG = open(os.devnull if LIB or BREP else os.path.join(_REPO, f"cad/data/logs/dock_plates_{PART}.log"), "w"); ERR = []
def say(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()
def check(ok, m):
    say(("ok   " if ok else "FAIL ") + m)
    if not ok: ERR.append(m)


def sheet(doc, vals):
    """the sheet; a value starting with = is a formula in its cell"""
    P = pd.params(doc, {k: (0.0 if isinstance(v, str) else v, n) for k, (v, n) in vals.items()}); sh = P.sheet
    for k, (v, _) in vals.items():
        if isinstance(v, str): sh.set(sh.getCellFromAlias(k), v)
    doc.recompute()
    for k in vals: P._values[k] = float(sh.get(k))
    return P


def poly(body, name, pl, pts):
    """a closed polygon, every corner placed by two dimensions on the sheet"""
    sk = pd._sketch(body, name, pl); n = len(pts); q = [V(pd._v(x), pd._v(y), 0) for x, y in pts]
    for i in range(n): sk.addGeometry(Part.LineSegment(q[i], q[(i + 1) % n]), False)
    for i in range(n): sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % n, 1))
    for i, (x, y) in enumerate(pts):
        pd._distance(sk, "DistanceX", i, 1, x, f"{name}_{i}_x"); pd._distance(sk, "DistanceY", i, 1, y, f"{name}_{i}_y")
    return sk


def groove(body, sk, name):
    g = body.newObject("PartDesign::Groove", name); g.Profile = sk; g.ReferenceAxis = (sk, ["V_Axis"]); g.Angle = 360; sk.Visibility = False; return g


def place(sk, **k):
    for ax, r in k.items():
        if isinstance(r, pd.Ref): sk.setExpression(f"Placement.Base.{ax}", r.expr)
    return sk


class Dock:
    def __init__(s, doc, name, side, vals):
        s.P, s.m, s.doc = sheet(doc, vals), 1 if side == "L" else -1, doc; s.b = doc.addObject("PartDesign::Body", name)
    def x(s, r): return r if s.m == 1 else -r
    def pts(s, c):
        """corners given for a left dock, counter-clockwise; mirrored and turned round for a right one"""
        return c if s.m == 1 else [((-x if isinstance(x, pd.Ref) else -float(x), y), r) for (x, y), r in reversed(c)]
    def f(s, z=0.0): return pd.frame(V(0, 0, pd._v(z)), V(1, 0, 0), V(0, 1, 0))
    def out(s, n, c, h, cut=False, z=0.0):
        sk = place(pd.outline(s.b, n, s.f(z), s.pts(c)), z=z)
        return pd.pocket(s.b, sk, name="Cut_" + n) if cut else pd.pad(s.b, sk, h, name="Pad_" + n)
    def edge(s, n, size, want=lambda e: True):
        """a chamfer round the top of the pad just made, while its outline is still whole: added at the end, OCC refuses half of them"""
        s.doc.recompute(); pad = s.b.Tip; flat = [f for f in pad.Shape.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(f.Surface.Axis.z) - 1) < 1e-6]
        z = max(f.CenterOfMass.z for f in flat); f = max((f for f in flat if f.CenterOfMass.z > z - 1e-6), key=lambda f: f.Area)
        c = s.b.newObject("PartDesign::Chamfer", "Edge_" + n); c.Base = (pad, [f"Edge{i + 1}" for i, e in enumerate(pad.Shape.Edges) if any(e.isSame(q) for q in f.Edges) and want(e)])
        c.Size = size.value; c.setExpression("Size", size.expr); pad.Visibility = False; s.doc.recompute(); s.b.Tip = c; return c
    def rnd(s, n, cs, r, h=None, cut=None, z=0.0):
        sk = place(pd.circles(s.b, n, s.f(z), [(s.x(x), y) for x, y in cs], r), z=z)
        return pd.pad(s.b, sk, h, name="Pad_" + n) if h is not None else pd.pocket(s.b, sk, depth=cut, name="Cut_" + n)

    def pad_shape(s, n, x, y, h):
        """a hook's pad: straight sides 6 lines off the magnet hole, its end 4, a round 6 lines off the entry"""
        P = s.P; rc = P.HEX_AF * 0.57735 + 0.05; w, e = rc + P.WALL6, rc + P.WALL4
        s.out(n + "Pad", [((x - w, y - P.ENTRY_Y), None), ((x + w, y - P.ENTRY_Y), None), ((x + w, y + e), 4.0), ((x - w, y + e), 4.0)], h)
        s.rnd(n + "Entry", [(x, y - P.ENTRY_Y)], P.ENTRY_RAD + P.WALL6, h=h); return w

    def keyslot(s, n, x, y, h, end, grow=0.0):
        """the undercut slot, the magnet's hex, and the wider way in from the back"""
        P = s.P; x = s.x(x); dep = P.LAYER * P.SLOT_LAYERS; nk = P.LAYER * P.NECK_LAYERS; g = P.HEAD_CLEAR + grow
        t = 1 / math.tan(math.radians(P.FLARE_DEG.value)); fl = pd.Ref((P.SLOT_HW.value - P.NECK_HW.value) * t, f"(({P.SLOT_HW.expr}) - ({P.NECK_HW.expr})) / tan({P.FLARE_DEG.expr} * 1 deg)")
        a, b = P.NECK_HW + g, P.SLOT_HW + g
        ent = place(pd.circles(s.b, n + "In", s.f(h), [(x, y - P.ENTRY_Y)], P.ENTRY_RAD + g), z=h); pd.pocket(s.b, ent, depth=dep, name="Cut_" + n + "In")
        sec = [(-b, -dep), (b, -dep), (b, -(nk + fl)), (a, -nk), (a, 0.0), (-a, 0.0), (-a, -nk), (-b, -(nk + fl))]
        o = V(pd._v(x), pd._v(y - P.ENTRY_Y), pd._v(h)); sk = place(poly(s.b, n + "Section", pd.frame(o, V(1, 0, 0), V(0, 0, 1)), sec), x=x, y=y - P.ENTRY_Y, z=h)
        pd.pocket(s.b, sk, depth=P.ENTRY_Y - end, name="Cut_" + n + "Slot")     # the frame's normal is -Y; a pocket runs against it, to the magnet
        o = V(pd._v(x), pd._v(y - end), pd._v(h)); half = [(0.0, -dep), (b, -dep), (b, -(nk + fl)), (a, -nk), (a, 0.0), (0.0, 0.0)]
        groove(s.b, place(poly(s.b, n + "End", pd.frame(o, V(1, 0, 0), V(0, 0, 1)), half), x=x, y=y - end, z=h), "Cut_" + n + "End")
        rc = (P.HEX_AF + grow * 2) * 0.57735; af = (P.HEX_AF + grow * 2) / 2; lip = h - dep
        hx = [(x + rc, y), (x + rc / 2, y + af), (x - rc / 2, y + af), (x - rc, y), (x - rc / 2, y - af), (x + rc / 2, y - af)]
        pd.pocket(s.b, poly(s.b, n + "Hex", s.f(), hx), depth=lip, reversed=True, name="Cut_" + n + "Hex")
        # the way in: a round just outside the hex's corners, then a 45 deg lead ending just inside its flats (0.05: a round
        # exactly on the corners is tangent to six edges, and the mesh comes out crossed)
        o = V(pd._v(x), pd._v(y), 0); top = lip - P.GRIP; ro, ri = rc + 0.05, af - 0.05; z0 = top - (rc - af); z1 = top + 0.05
        groove(s.b, place(poly(s.b, n + "WayIn", pd.frame(o, V(1, 0, 0), V(0, 0, 1)), [(0.0, -1.0), (ro, -1.0), (ro, z0 - 0.05), (ri, z1), (0.0, z1)]), x=x, y=y), "Cut_" + n + "WayIn")


def support(d, n, x, y, h):
    """a break-off tube under the lip over a magnet hole (fc-print-preflight/print_preflight/chain/builtin_support.py), pushed out through the keyslot. A
    build-up won't do here (PRINT-RULES.md 9): the magnet seats flat against that lip, and any slope under it would hold it off"""
    return bs.support(d.doc, d.P, n, "tube", d.x(x), y, under=h - d.P.LAYER * d.P.SLOT_LAYERS, w=d.P.SUP_DIA, closed=False)


def dock(doc, part, vals):
    side, kind = KIND[part]; d = Dock(doc, part, side, vals); P = d.P; w = P.HEX_AF * 0.57735 + 0.05 + P.WALL6
    ft, rb, rt = (P.FT_X, P.FT_Y), (P.RB_X, P.RB_Y), (0.0, 0.0)
    hump = lambda x: [((x + P.HUMP, P.PLATE_YB), 1.7), ((x + P.HUMP, P.HUMP_Y), 1.7), ((x - P.HUMP, P.HUMP_Y), 1.7), ((x - P.HUMP, P.PLATE_YB), 1.7)]
    tab = lambda x, y, y0: [((x - w, y0), 4.0), ((x - w, y), None), ((x + w, y), None), ((x + w, y0), 4.0)]
    if kind.startswith("pair"):
        d.out("Plate", [((P.PLATE_XA, P.PLATE_YA), 4.0), *tab(ft[0], ft[1] - P.ENTRY_Y - 1, P.PLATE_YA), *tab(rb[0], rb[1] - P.ENTRY_Y - 1, P.PLATE_YA), ((P.PLATE_XB, P.PLATE_YA), 4.0),
                        ((P.PLATE_XB, P.PLATE_YB), 4.0), *hump(P.HUMP_XB), *hump(P.FT_X), ((P.PLATE_XA, P.PLATE_YB), 4.0)], P.PLATE_T)
        d.edge("Plate", P.TOP_CH)
    else:
        y0, yb = P.BAR_Y - P.LEG_T, P.BAR_Y + P.BAR; h1 = hump(P.FT_X)[:2]
        d.out("Plate", [((P.BAR_X - P.LEG_T, y0), 3.0), ((P.FOOT_X, y0), 3.0), ((P.FOOT_X, P.PLATE_YB), 2.0), *hump(P.HUMP_XB), *h1, ((P.WINDOW_X, P.HUMP_Y), 8.0),
                        ((P.WINDOW_X, yb + P.LEG_T), 1.9), ((P.BAR_X - P.LEG_T, yb + P.LEG_T), 9.0)], P.PLATE_T)
        d.edge("Plate", P.TOP_CH)
        up = lambda x, y: [((x + w, P.RAIL_Y), 4.0), ((x + w, y), None), ((x - w, y), None), ((x - w, P.RAIL_Y), 4.0)]
        ftu = up(ft[0], ft[1] - 4); ftu[3] = ((ft[0] - w, P.BAR_Y), 4.0)
        d.out("Rail", [((P.BAR_X - P.LEG_T, y0), 3.0), ((P.FOOT_X, y0), 3.0), ((P.FOOT_X, P.RAIL_Y), None), *up(rb[0], rb[1] - 4), *ftu, ((P.BAR_X - P.LEG_T, P.BAR_Y), None)], P.RB_H)
        d.edge("Rail", P.TOP_CH)
        d.out("Cap", [((P.BAR_X - P.LEG_T, y0), 3.0), ((P.LUG_X, y0), 3.0), ((P.LUG_X, P.BAR_Y), 1.0), ((P.BAR_X, P.BAR_Y), None), ((P.BAR_X, yb), 1.0), ((P.BAR_X - P.LEG_T, yb), 3.0)], P.CAP_H)
        d.edge("Cap", P.CAP_CH)
        d.out("Window", [((P.BAR_X, P.BAR_Y), None), ((P.WINDOW_X, P.BAR_Y), 8.0), ((P.WINDOW_X, yb + P.RING_GAP), 8.0), ((P.BAR_X, yb + P.RING_GAP), None)], None, cut=True)
        q = P.SQUISH; led = d.out("WindowLead", [((P.BAR_X - q, P.BAR_Y - q), None), ((P.WINDOW_X + q, P.BAR_Y - q), 8.5), ((P.WINDOW_X + q, yb + P.RING_GAP + q), 8.5), ((P.BAR_X - q, yb + P.RING_GAP + q), None)], None, cut=True)
        led.SideType = "One side"; led.Type = "Length"; led.Length = q.value; led.setExpression("Length", q.expr); led.Reversed = True; led.TaperAngle = -45      # 45 deg, as the outline's
        k = P.RELIEF_RAD - P.RELIEF_CUT
        d.rnd("CornerRelief", [(P.BAR_X + k, P.BAR_Y + k), (P.BAR_X + k, yb + P.RING_GAP - k)], P.RELIEF_RAD)
        for n, o, u, xy in (("M5Front", V(0, pd._v(y0), 0), (V(-1, 0, 0), V(0, 0, 1)), (-d.x(P.M5_X), P.M5_Z)),
                            ("M5Top", V(d.m * pd._v(P.BAR_X - P.LEG_T), 0, 0), (V(0, d.m, 0), V(0, 0, 1)), ((P.BAR_Y + P.BAR / 2) * d.m, P.M5_Z))):
            fr = pd.frame(o, *u); ax = {"y": y0} if n == "M5Front" else {"x": d.x(P.BAR_X - P.LEG_T)}      # normal into the part
            pd.pocket(d.b, place(pd.circles(d.b, n, fr, [xy], P.M5_RAD), **ax), depth=P.LEG_T + 1, reversed=True, name="Cut_" + n)
            pd.pocket(d.b, place(pd.circles(d.b, n + "Head", fr, [xy], P.M5CB_RAD), **ax), depth=P.M5CB_D, reversed=True, name=f"Cut_{n}Head")
    d.pad_shape("FT", *ft, P.FT_H); d.pad_shape("RB", *rb, P.RB_H)
    if side == "R": d.pad_shape("RT", pd.Ref(0, "0"), pd.Ref(0, "0"), P.RT_H)
    d.keyslot("FT", *ft, P.FT_H, 1.65); d.keyslot("RB", *rb, P.RB_H, 1.65); d.keyslot("RT", *rt, P.RT_H, 0.65)
    support(d, "FT", *ft, P.FT_H); support(d, "RB", *rb, P.RB_H)      # the rear-top lip reaches only 0.3 over its hole: none
    if kind.startswith("pair"):
        off = P.CB_RAD + P.WALL6; at = [(x, y) for x in (P.SCR_XA, P.SCR_XB) for y in (P.PLATE_YA + off, P.PLATE_YB - off)]
        d.rnd("PairScrews" if kind == "pair3" else "PairInserts", at, P.M3_RAD if kind == "pair3" else P.INS_RAD)
        if kind == "pair3": d.rnd("PairHeads", at, P.CB_RAD, cut=P.LAYER * P.CB_LAYERS, z=P.PLATE_T)
    return d


def test(doc, vals):
    d = Dock(doc, "test", "L", vals); P = d.P
    d.out("Block", [((-9.0, -14.0), 2.0), ((63.0, -14.0), 2.0), ((63.0, 9.0), 2.0), ((-9.0, 9.0), 2.0)], P.BLOCK_H)
    for i, g in enumerate((0.0, 0.1, 0.2, 0.0)):       # 4 dots: as 1 dot, but its lip prints with no support, to compare
        d.keyslot(f"K{i + 1}", 18.0 * i, 0.0, P.BLOCK_H, 1.65, grow=g)
        if i < 3: support(d, f"K{i + 1}", 18.0 * i, 0.0, P.BLOCK_H)
        d.rnd(f"Dots{i + 1}", [(18.0 * i + 2 * k - i, 6.8) for k in range(i + 1)], 0.6, cut=1.0, z=P.BLOCK_H)
    return d


def values(part):
    side, kind = KIND[part]; vals = dict(SHEET)
    vals.update({"BLOCK_H": (8.0, "test block height")} if kind == "test" else {**HOOKS, **PLATE, **(PAIR if kind.startswith("pair") else RING)})
    if side == "R": vals["RT_H"] = (10.2, "rear-top pad height, whole layers (standoff wants 10.16)")
    return vals


def bake(d, kind):
    """the finished part: the history's solid with its bore points and print chamfers -> (shape, chamfer info, bores without a point)"""
    up = V(0, 0, 1); S, _ = td.teardrop(d.b.Shape, up, **TD); S = S.removeSplitter()
    # the first layer only: the top edges have theirs in the history (Edge_*). A hook's pad keeps its top edge sharp: the standoff
    # stands on it, and its walls are 4 and 6 lines. The bar's window has its own lead
    ks = [(18.0 * i, 0.0) for i in range(4)] if kind == "test" else [(0.0, 0.0), (d.m * d.P.FT_X.value, d.P.FT_Y.value), (d.m * d.P.RB_X.value, d.P.RB_Y.value)]
    lip = lambda e: any(abs(e.BoundBox.Center.x - x) < 4.2 and y - d.P.ENTRY_Y.value - 4.2 < e.BoundBox.Center.y < y + 4.2 and max(e.BoundBox.XLength, e.BoundBox.YLength) < 9 for x, y in ks)
    win = lambda e: kind == "single" and d.P.BAR_Y.value - 1 < e.BoundBox.Center.y < d.P.BAR_Y.value + 21.3 and -48 < d.m * e.BoundBox.Center.x < -9
    B, info = printchamfer.chamfer(S, up, leave=lambda e: e.BoundBox.ZMax > 0.01 or lip(e) or win(e), **CH)
    return B, info, td.missing(B, up, **TD)


def brep():
    """the finished shape as a .brep, and what the pass checks beside it as .json. DOCK_FT_H=<mm>: another pad height (its red run)"""
    vals = values(PART); h = os.environ.get("DOCK_FT_H")
    if h: vals["FT_H"] = (float(h), "red run")
    d = dock(FreeCAD.newDocument(PART), PART, vals); d.doc.recompute()
    loose = [k.Label for k in d.b.Group if (k.isDerivedFrom("Sketcher::SketchObject") and not k.FullyConstrained) or "Invalid" in k.State]
    B, info, miss = bake(d, KIND[PART][1]); B.exportBrep(BREP)
    json.dump(dict(loose=loose, no_point=[str(m) for m in miss], failed=[str(f) for f in info["failed"]], bottom=info["bottom"], volume=B.Volume), open(BREP + ".json", "w"))


def main():
    side, kind = KIND[PART]; vals = values(PART)
    if FROM:                                   # your file as it is: its sheet, its sketches, its features
        doc = FreeCAD.openDocument(FROM); d = Dock.__new__(Dock); d.doc, d.m = doc, 1 if side == "L" else -1; sh = doc.getObject("Params")
        [doc.removeObject(o.Name) for o in list(doc.Objects) if o.Name.startswith("Baked_")]
        doc.recompute(); d.P = pd.Params(sh, {k: float(sh.get(k)) for k in vals}); d.b = doc.getObject(PART); say(f"rebuilt from {FROM}")
    else: doc = FreeCAD.newDocument(PART); d = test(doc, vals) if kind == "test" else dock(doc, PART, vals); doc.recompute()
    b = d.b
    sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)] + [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]
    check(not bad and b.Shape.isValid() and len(b.Shape.Solids) == 1, f"{PART}: {len(sk)} sketches fully constrained, {len(b.Group) - len(sk)} features, one valid solid, {b.Shape.Volume:.0f} mm3 {b.Shape.BoundBox} ({bad})")
    say(f"     4 lines = {d.P.WALL4.value:.3f} mm, 6 lines = {d.P.WALL6.value:.3f} mm, press fit {d.P.GRIP.value:.2f} mm")
    B, info, left = bake(d, kind)
    check(B.isValid() and len(B.Solids) == 1 and not info.get("failed") and not left, f"{PART}: {info['bottom']} first-layer chamfers (failed {info.get('failed')}, skipped {len(info['skipped'])}); bores without a point: {left}")
    if kind == "single":
        at = lambda z: B.common(Part.makeBox(4, 60, 0.02, V(d.m * -30 - 2, -50, z))); wy = lambda z: sum(b_.YLength for b_ in [x.BoundBox for x in at(z).Solids])
        g = [40 - wy(z) for z in (0.02, 0.25, 1.0)]; check(abs(g[0] - g[2] - 0.96 ) < 0.1 and abs(g[1] - g[2] - 0.5) < 0.1 and abs(g[2] - (d.P.BAR + d.P.RING_GAP).value) < 0.01, f"{PART}: the bar's window is {g[2]:.2f} wide, {g[0]:.2f} at the bed")
    pr = B.copy(); pr.translate(V(-ORIGIN_Z * d.m, ORIGIN_Y, 0) if kind != "test" else V())      # as cad/studies/dock_print_fixes.py's print frame
    stl = os.path.join(OUT, ("keyslot-test" if kind == "test" else PART) + "-fixed.stl"); _, _, rpt, _ = clean_mesh(pr, stl); check(rpt["ok"], f"{os.path.basename(stl)}: {report_text(rpt)}")
    fl = floating.floating_starts(*floating.stl_triangles(stl), tol=0.01); check(not fl, f"{PART}: nothing starts in mid air ({fl[:3]})")
    pr.exportStep(stl[:-4] + ".step")
    sup = [o for o in doc.Objects if o.Name.startswith("Support_")]; bad = [k.Label for o in sup for k in o.Group if (k.isDerivedFrom("Sketcher::SketchObject") and not k.FullyConstrained) or "Invalid" in k.State]
    q = bs.check(B, [o.Shape for o in sup], BS, names=[o.Name for o in sup], closed=False); say(f"     supports: {bs.boxes(sup)}")
    check(sup and not bad and not q, f"{PART}: {len(sup)} built-in supports: on the bed, one empty layer under the part, clear at the sides, and they come out of the back ({bad + q})")
    al = Part.makeCompound([B] + [o.Shape for o in sup]); al.translate(V(-ORIGIN_Z * d.m, ORIGIN_Y, 0) if kind != "test" else V())
    f_ = stl.replace("-fixed.stl", "-print.stl"); _, _, rpt, _ = clean_mesh(al, f_); check(rpt["ok"], f"{os.path.basename(f_)}: {report_text(rpt)}")
    o = doc.addObject("Part::Feature", "Baked_" + PART); o.Shape = B; o.Label = f"Baked_{PART} (bore points and print chamfers on the history)"
    doc.License, doc.LicenseURL, doc.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
    doc.recompute(); doc.saveAs(os.path.join(OUT, ("keyslot-test" if kind == "test" else PART) + ".FCStd"))


if not LIB:
    try: brep() if BREP else main()
    except Exception: say("ERROR", traceback.format_exc()); ERR.append("exception")
    say(f"dock plates {PART}: " + ("OK" if not ERR else f"FAILED: {len(ERR)} problems")); LOG.close(); os._exit(1 if ERR else 0)
