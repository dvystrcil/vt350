# GUI pass: vt350-lite-87 -> vt350-lite-88   (headless = dry run, never saves)
# vt350#330: the single docks (slots 1, 2 and 5) become ONE PIECE each, keyslot plate and holder printed together on
# the plate's outer face (owner 2026-12-01, concept rev B..E, #362), with a leg behind the bar that rings it (rev F,
# approved 22:00 after the FEM study, #365): notes/reference/dock-single-concept.html and dock-single-fem.html.
# The shape is built by cad/studies/dock_half_holder_concept/onepiece_fc.py (as a library, on this pass's own model),
# so the pass and the drawing can't drift apart. Slot 2 is slot 1's shape at its own plate; slot 5 is the mirror.
#  - The plate object (upstream's keyslot plate with our standoff pads, "Dock Asembly, standoff pads ...") takes the
#    one piece's shape and a new label that keeps the "Dock Asembly" prefix every dock filter uses; the side bracket
#    ("Dock bracket slot N ...") goes. The plate's 8 M3 heat-set holes are filled: no M3 screws or inserts.
#  - Per dock 2 x M5x10 SHCS (ISO 4762), heads flush in D9.5 x 5.2 counterbores, into drop-in T-nuts: one through the
#    front plate into the bar's front slot, one down through the cap into its top slot (as lite-87's pair hanger).
#  - The M5 bores and counterbores lie flat in print: #364's shallow point (print-profile.json "teardrop": straight
#    flanks tangent to the circle, a sharp tip 0.2 above it, no flat; fc-print-preflight/print_preflight/chain/teardrop.py, #369) instead of
#    rev F's full 45 deg point.
#  - lite-86's cast treatment on the holder only (owner 2026-12-02): upstream's plate and every edge on it kept as
#    upstream drew it (cast(keep=plate, protect=keyslots)); the plate's surface is unchanged within 0.01 mm but for
#    4 non-contact specks <= 0.26 mm. OCC refuses rounds and breaks on 2 holder edges (slots 1, 2) and 4 (slot 5):
#    left sharp, listed in the log, for the owner to judge in the renders.
# Checks (refuses to save on any): each one piece one valid solid, nothing past the bed face, keyslots and magnet holes
# open; every bore that bridges in print has its point (teardrop.missing); no new overlap with the printer beyond the
# old plate's and bracket's own; the new parts clear of each other; lite-33's dock poses: every carried head clears the
# holder (the one piece less upstream's plate) and the fasteners by >= 2 mm; solids: -3 brackets + 12 fasteners.
# Speed (owner 2026-12-03, "how can we make the chain run faster?"): each cast part and what the checks measure on it
# are cached (LITE88_CACHE, default ~/.cache/vt350/lite88; "off" for none), keyed on the raw one piece's BREP, the
# source model and the cast and measuring code, so a rerun that changes no dock shape skips the casts; every check
# still runs on the cached numbers. Slot 2's raw part is slot 1's moved along the bar: when its vertices say so, its
# cast is slot 1's moved (no second cast). The surface, sharp-edge and plate-distance checks run on the worker pool.
import FreeCAD, Part, json, os, runpy, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
sys.path.insert(0, os.path.join(_REPO, "cad/passes")); sys.path.insert(0, os.path.join(_REPO, "platform/render"))
import litelib
from litelib import MODELS
os.environ["LITE86_AS_LIB"] = "1"; os.environ["LITE78_AS_LIB"] = "1"; os.environ["LITE87_AS_LIB"] = "1"
import lite86_dock_cast as l86
import lite87_dock_hanger as l87
import preflight
import teardrop as td

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE88_SRC", f"{MODELS}/vt350-lite-87.FCStd"), f"{MODELS}/vt350-lite-88.FCStd"
_PV = os.environ.get("LITE88_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-88-preview.FCStd"
ONEPIECE = os.path.join(_REPO, "cad/studies/dock_half_holder_concept/onepiece_fc.py")
TD = td.profile(os.path.join(_REPO, "cad/data/print-profile.json"))
# slot: (dock group, side for the label)
DOCKS = {1: ("Left Dock", "L"), 2: ("Dock slot 2 (L)", "L"), 5: ("Right Dock", "R")}
# LITE88_SLOTS="1,2": a preview of some slots only. A save to the working copy needs all three. (Slot 5 failed its hole
# check until 2026-12-02: not a filled pocket, a vertex removeSplitter left 9.85 mm out of tolerance; LESSONS.md.)
_ONLY = os.environ.get("LITE88_SLOTS")
if _ONLY: DOCKS = {n: v for n, v in DOCKS.items() if str(n) in _ONLY.split(",")}
LABEL = "Dock Asembly, one piece with holder, slot {n} ({k}) (MadMax remix, GPL-3.0)"
FIX_GROUP = "Dock slot {n} fixings"
# the tall end brackets (owner 2026-12-02, option A: the one M5 into each upright was a hinge the tool bar could swivel
# forward on; now a 46 mm wall with 2 x M5 + T-nuts one above the other in the upright's slot; a lip down the bar's
# front with its own M5 at the left only, since slot 5's one piece is the right end's hook): built by
# cad/studies/dock_end_bracket/endbracket_tall_fc.py as a library, printed on the wall
ENDB = os.path.join(_REPO, "cad/studies/dock_end_bracket/endbracket_tall_fc.py")
EB_LABEL = "Dock bar end bracket ({side})"
EB_FIX_GROUP = "Dock bar end bracket fixings ({side})"
HEX_WALL_MIN = 2.0               # mm: a magnet hex's wall to the outline at the bed (upstream's back one: 0.31)
# owner-accepted approaches under CLEAR (head slot, part label prefix, holder slot) -> the floor it must stay above.
# Slot 2's upper magnet hex edge, squared for its wall (owner 2026-12-03: "go with square", over a 1.2 chamfer that
# gave the duct 1.81 and the wall 1.86): slot 1's right duct passes it at 1.64 mm (x+5 y-6), upstream's plate 2.02.
OWNER_OK = {(1, "[a]_Duct-4010-right", "holder slot 2"): 1.60}
CAP_CH = 1.0                     # mm, 45 deg: the cap's back bottom edge on the bar's top (owner 2026-12-03, circled), as the
                                 # bar's own 1 mm corner break under it
MAGNET_R = 3.65                  # upstream's magnet pockets: round by design (they locate the magnets), never pointed


def _grown(p, sh, raw, step=0.3, allow=1.0):
    """sh's surface points (tessellated, every 2nd) more than `allow` outside raw. The cast takes material away but
    for its inside blends, which add at most R(1 - 1/sqrt 2) = 0.88 mm at R 3; a first layer put back where the part
    has none hangs out by the outline's trim (5 mm off the foot). Surface points, not a grid: a 20^3 grid missed that
    0.5 mm skin (lite-88 preview, 2026-12-02). On the worker pool, the faces in chunks.
    -> (points beyond allow, the largest distance outside)"""
    nf = len(sh.Faces); k = max(1, nf // (4 * max(1, p.workers)))
    res = p.map(litelib._t_outside, [(sh, raw, i, min(nf, i + k), step, allow) for i in range(0, nf, k)])
    bad = [r for r in res if isinstance(r, litelib._Err)]
    if bad: raise RuntimeError(f"the surface check failed on the pool: {bad[:2]}")
    far = sorted((tuple(x) for r in res for x in r[0]), reverse=True)
    return far, round(max([r[1] for r in res] + [0.0]), 3)


def cast_piece(raw, g, nb, side):
    """raw one piece -> (cast part, cast info, cast log): lite-86's cast on the holder only, then the cap's chamfer"""
    # keep = the plate with its 8 M3 heat-set holes filled (what the one piece is built from): with upstream's
    # plate as drawn, the cast put its first layer back with the holes' mouths, 0.5 mm recesses in the bed face
    # (owner 2026-12-02: "what are these artifacts?")
    # ... and trimmed as the one piece trims it (the outline prisms): with the whole plate, the cast put its first
    # layer back where the outline cut the plate away, a 0.5 mm skin off the foot and the top corner
    # ... and without the plate's squared back edge at the upper magnet hex (onepiece_fc.py's edge_fill, owner
    # 2026-12-02): that fill is the holder's, so the cast gives it a first-layer chamfer
    keep = g.get("plate_k", g["plate_f"]).common(g["PF"]).common(g["PS"])
    clog = []
    sh, cinfo = l86.cast(raw, g["up"], nb, log=clog, keep=keep, protect=g["slots"])
    sh, dv, el = cap_chamfer(sh, g["hh"].B, side)
    cinfo = dict(cinfo); cinfo["chamfer"] = (dv, el)
    return sh, cinfo, clog


def measure(p, sh, raw, g, nb):
    """everything the checks read off a cast part, the slow parts on the worker pool -> a dict (JSON, for the cache)"""
    m = {"rec": _bed_recesses(sh, g["up"])}
    m["grown"], m["worst"] = _grown(p, sh, raw)
    m["walls"] = _hex_walls(sh, g["up"], depths=(0.6, 1.0, 1.5, 2.0))
    m["band"] = _hex_walls(sh, g["up"], depths=(0.1, 0.3))
    sharp, _m, _s = l86.convex_sharp(sh, nb)
    # on upstream's plate: 2 of 5 points along the edge on a plate face. The edge by its midpoint and length, as
    # convex_sharp gives them (a nearest-edge search by distToShape over every edge took 3 min a slot)
    mids = [(l86._mid(e), round(e.Length, 2), e) for e in sh.Edges]
    def _edge(rec):
        c = [e for mid, ln, e in mids if ln == rec[3] and max(abs(a_ - b_) for a_, b_ in zip(mid, rec[:3])) < 0.051]
        return c[0] if c else min(sh.Edges, key=lambda x: x.distToShape(Part.Vertex(V(*rec[:3])))[0])
    PF = Part.Compound(g["plate"].Faces)
    tasks = []
    for rec in sharp:
        e = _edge(rec); a, b = e.FirstParameter, e.LastParameter
        tasks.append((PF, [tuple(e.valueAt(a + (b - a) * k / 4)) for k in range(5)], 1e-3))
    near = p.map(litelib._t_near, tasks)
    if any(isinstance(x, litelib._Err) for x in near): raise RuntimeError(f"sharp edges vs the plate: {near}")
    m["sharp_n"] = len(sharp)
    m["holder_sharp"] = [tuple(round(x, 1) for x in s_[:4]) for s_, k in zip(sharp, near) if k < 2]
    excl = lambda centre, axis, r: abs(r - MAGNET_R) < 0.01
    rep = td.classify(sh, g["up"], **TD, exclude=excl)
    m["bores"] = [r_ for r_, _ in rep]; m["pointed"] = len([r_ for r_, c_ in rep if c_ is not None])
    m["missing"] = td.missing(sh, g["up"], **TD, exclude=excl)
    bad, okh = l86.overhangs(sh, g["up"], [])
    m["overhangs"] = len(bad)
    return m


# ---- the cache (LITE88_CACHE: a directory, default ~/.cache/vt350/lite88; "off" for none): a cast part and its
# measurements, keyed on everything they come from: the raw one piece itself (its BREP), the source model, and the
# code from the cast on. A raw part that changes for any reason (onepiece_fc, sections_fc, the plates) misses.
CACHE = os.environ.get("LITE88_CACHE", os.path.expanduser("~/.cache/vt350/lite88"))
CACHE_CODE = [os.path.join(_REPO, "cad/passes/lite86_dock_cast.py"), preflight.file("printchamfer"), preflight.file("teardrop"),
              os.path.join(_REPO, "cad/data/print-profile.json")]
CACHE_FNS = ("cast_piece", "cap_chamfer", "measure", "_grown", "_bed_recesses", "_hex_walls")


def _file_sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""): h.update(blk)
    return h.hexdigest()


def _code_sha():
    import ast, hashlib
    h = hashlib.sha256()
    me = os.path.join(_REPO, "cad/passes/lite88_single_docks.py"); src = open(me).read()
    for nd in ast.parse(src).body:
        if isinstance(nd, ast.FunctionDef) and nd.name in CACHE_FNS: h.update(ast.get_source_segment(src, nd).encode())
    for f in CACHE_CODE: h.update(_file_sha(f).encode())
    h.update(repr((CAP_CH, MAGNET_R, TD)).encode())
    return h.hexdigest()


def _cache_key(raw, src_sha):
    import hashlib
    return hashlib.sha256((raw.exportBrepToString() + src_sha + _code_sha()).encode()).hexdigest()


def _cache_get(key):
    if CACHE == "off": return None
    b, j = os.path.join(CACHE, key + ".brep"), os.path.join(CACHE, key + ".json")
    if not (os.path.exists(b) and os.path.exists(j)): return None
    sh = Part.Shape(); sh.importBrep(b)
    return sh, json.load(open(j))


def _cache_put(key, sh, m):
    if CACHE == "off": return
    os.makedirs(CACHE, exist_ok=True)
    sh.exportBrep(os.path.join(CACHE, key + ".brep")); json.dump(m, open(os.path.join(CACHE, key + ".json"), "w"))


def _twin(raw, other, tol=2e-3):
    """the move taking `other` onto raw when raw is other moved: the same vertex count, each moved vertex within tol
    of one of raw's, the volumes within 1e-6 of each other (slot 1's and 2's cast parts differ by 0.005 mm3 of
    rounding, 2026-12-03: a 1e-3 mm3 bound missed the match) -> the move, else None"""
    if other is None or len(raw.Vertexes) != len(other.Vertexes) or abs(raw.Volume - other.Volume) > 1e-6 * raw.Volume: return None
    dx = raw.Solids[0].CenterOfMass - other.Solids[0].CenterOfMass
    pa = [v.Point + dx for v in other.Vertexes]; pb = [v.Point for v in raw.Vertexes]
    for q in pa:
        if min((q - r).Length for r in pb) > tol: return None
    return dx


def _bed_recesses(sh, up):
    """faces parallel to the bed lying 0.05 .. 1 mm in from it: a first-layer step or recess (none on a flat bed face)"""
    u = V(up); u.normalize()
    bed = min(v.Point.dot(u) for v in sh.Vertexes)
    out = {}
    for f in sh.Faces:
        if not isinstance(f.Surface, Part.Plane): continue
        u0, u1, v0, v1 = f.ParameterRange
        if abs(abs(f.normalAt((u0 + u1) / 2, (v0 + v1) / 2).dot(u)) - 1) > 1e-6: continue
        h = f.Vertexes[0].Point.dot(u) - bed
        if 0.05 < h < 1.0: out[round(h, 2)] = round(out.get(round(h, 2), 0) + f.Area, 1)
    return out


def _hex_walls(sh, up, depths=(0.1, 0.3, 0.6, 1.0)):
    """the thinnest wall between each magnet hex's mouth (a hole 5.5-8.5 mm across in a section parallel to the bed)
    and the part's outline, in sections just above the bed face of an up = +-X part -> [(y, z, wall mm)], by hex"""
    u = V(up); u.normalize()
    bed = min(v.Point.dot(u) for v in sh.Vertexes)
    walls = {}
    for d in depths:
        x = (bed + d) * (1 if u.x > 0 else -1)
        ws = sh.slice(V(1, 0, 0), x)
        if not ws:      # slice() came back empty in slot 5's first-layer band, solid as it is there (2026-12-03): a
            # thin slab's face on the plane instead
            t = sh.common(Part.makeBox(0.002, 1000, 1000, V(x - 0.001, -500, -500)))
            fs = [f for f in t.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(f.Surface.Axis.x) - 1) < 1e-6]
            ws = [w for f in fs for w in f.Wires] if fs else []
        if not ws: continue
        outer = max(ws, key=lambda w: w.BoundBox.DiagonalLength)
        for h in ws:
            b = h.BoundBox
            if h is outer or not (5.5 < b.YLength < 8.5 and 5.5 < b.ZLength < 8.5): continue
            k = (round(b.Center.y), round(b.Center.z))
            walls[k] = min(walls.get(k, 99.0), round(outer.distToShape(h)[0], 2))
    return sorted((k[0], k[1], w) for k, w in walls.items())


def _depth(a, b):
    """how far a's surface points (tessellated) go inside b: 0 when they only touch"""
    BF = Part.Compound(b.Faces); worst = 0.0
    for f in a.Faces:
        try: P = f.tessellate(0.1)[0]
        except Exception: continue
        for q in P[::2]:
            if b.isInside(q, 1e-3, False): worst = max(worst, BF.distToShape(Part.Vertex(q))[0])
    return worst


def cap_chamfer(sh, B, side, c=CAP_CH):
    """the cap's back bottom edge, where it sits on the bar's top at the bar's back face (owner 2026-12-03: "add a
    chamfer to where it mates to the extrusion"), from the leg's inside blend out through the cap's round end.
    makeChamfer refuses this edge (StdFail_NotDone, all three slots), so a 45 deg wedge is cut along it. Returns
    (shape, removed mm3, edge length) or raises."""
    es = [e for e in sh.Edges if isinstance(e.Curve, Part.Line) and e.Length > 5
          and all(abs(v.Z - B.ZMax) < 0.01 and -0.7 < v.Y - B.YMax < -0.3 for v in e.Vertexes)]
    if len(es) != 1: raise RuntimeError(f"cap edge: {len(es)} candidates")
    e = es[0]; bb = sh.BoundBox
    x0, x1 = (e.BoundBox.XMin, bb.XMax + 1.0) if side == "L" else (bb.XMin - 1.0, e.BoundBox.XMax)   # the leg's end stays
    y, z, k = B.YMax, B.ZMax, 0.5
    tri = Part.Face(Part.makePolygon([V(x0, y - c - k, z - k), V(x0, y + k, z - k), V(x0, y + k, z + c + k), V(x0, y - c - k, z - k)]))
    w = tri.extrude(V(x1 - x0, 0, 0))
    r = sh.cut(w)
    if not r.isValid() or len(r.Solids) != 1: raise RuntimeError(f"cap chamfer cut: valid {r.isValid()}, {len(r.Solids)} solids")
    return r.removeSplitter(), sh.Volume - r.Volume, e.Length


def build_end_brackets():
    """both tall end brackets from the study, on this pass's open model"""
    os.environ.update(ENDBRACKET_AS_LIB="1", ENDBRACKET_HOOK="left", ENDBRACKET_UP="wall", VT350_MODEL=SRC)
    os.environ.pop("DWG_OUT", None)
    return runpy.run_path(ENDB, run_name="endbracket_tall")


def eb_fixings(side, gm, bar, g):
    """an end bracket's M5x10 SHCS and drop-in T-nuts: two through the wall into the upright's slot, one down through
    the floor into the bar's top slot, and at the hook side one through the lip's counterbore into the bar's front slot"""
    o, xf, yc, z0 = gm["o"], gm["xf"], gm["yc"], gm["z0"]
    sc = lambda p_, d_: l87.shcs(p_, d_, l87.M5_HEAD_R, l87.M5_HEAD_H, 2.5, l87.M5_L)
    tag = f"dock bar end bracket ({side})"
    fx = []
    for i, zb in enumerate(g["Z_BORES"], 1):
        fx += [(f"M5x10 SHCS (ISO 4762), {tag} upright {i}", sc(V(xf + o * g["END_T"], yc, z0 + zb), V(-o, 0, 0)), l87.STEEL),
               (f"M5 drop-in T-nut, {tag} upright {i}", l87.tnut(V(xf, yc, z0 + zb), V(-o, 0, 0), V(0, 1, 0)), l87.BLACK)]
    xt, yb = xf + o * (g["END_L"] - 8), (bar.YMin + bar.YMax) / 2
    fx += [(f"M5x10 SHCS (ISO 4762), {tag} top", sc(V(xt, yb, z0 + g["END_T"]), V(0, 0, -1)), l87.STEEL),
           (f"M5 drop-in T-nut, {tag} top", l87.tnut(V(xt, yb, bar.ZMax), V(0, 0, -1), V(0, 1, 0)), l87.BLACK)]
    if gm["hook"]:
        xm, zm = xf + o * g["END_L"] / 2, (bar.ZMin + bar.ZMax) / 2
        fx += [(f"M5x10 SHCS (ISO 4762), {tag} front", sc(V(xm, bar.YMin - g["LIP_T"] + g["CB_D"], zm), V(0, 1, 0)), l87.STEEL),
               (f"M5 drop-in T-nut, {tag} front", l87.tnut(V(xm, bar.YMin, zm), V(0, 1, 0), V(0, 0, 1)), l87.BLACK)]
    return fx


def build(slot):
    """the one piece for a slot, from onepiece_fc.py on this pass's open model (FreeCAD.openDocument returns it)"""
    os.environ.update(ONEPIECE_SLOT=str(slot), ONEPIECE_AS_LIB="1", VT350_MODEL=SRC,
                      DWG_OUT=os.environ.get("LITE88_WORK", "/tmp/vt350-lite88-onepiece"))
    return runpy.run_path(ONEPIECE, run_name=f"onepiece_slot{slot}")


def main(p):
    pr = p.open(SRC); doc = pr.doc
    n_before = len(pr.leaves)
    src_sha = _file_sha(SRC)
    obj = lambda lab: next(o for o in doc.Objects if o.Label == lab)
    found = {}
    for n, (dock, k) in DOCKS.items():
        tr = [o for o in l86.tree(obj(dock)) if litelib.is_leaf(o)]
        ks = [o for o in tr if o.Label.startswith("Dock Asembly")]
        br = [o for o in tr if o.Label.startswith(f"Dock bracket slot {n} ")]
        p.check(len(ks) == 1 and len(br) == 1, f"slot {n}: one keyslot plate {[o.Label for o in ks]} and one side bracket {[o.Label for o in br]}")
        if len(ks) == 1 and len(br) == 1: found[n] = (ks[0], br[0])
    if p.errs: return p.finish([])
    # ---- build each one piece (before the model changes: onepiece_fc reads the plates and brackets)
    parts = {}
    for n in DOCKS:
        try: g = build(n)
        except Exception as ex: p.check(False, f"slot {n}: onepiece_fc built ({ex!r:.200})"); continue
        sh, c = g["part"], g["checks"]
        p.check(c["valid"] and c["solids"] == 1, f"slot {n}: one valid solid ({c['solids']}), {sh.Volume / 1000:.2f} cm3")
        p.check(c["tolerance_mm"] <= 0.05, f"slot {n}: geometry tight (largest tolerance {c['tolerance_mm']} mm; a loose vertex makes isInside and booleans lie)")
        p.check(all(abs(m[3]) < 1e-3 for m in c["magnet_pockets_filled_mm3"]), f"slot {n}: magnet pockets empty by their own faces {c['magnet_pockets_filled_mm3']}")
        p.check(c["past_bed"] <= 1e-3, f"slot {n}: nothing past the bed face ({c['past_bed']:.4f})")
        p.check(abs(c["keyslots_filled_mm3"]) < 1e-3, f"slot {n}: keyslots at the lobe roots open ({c['keyslots_filled_mm3']} mm3)")
        p.check(all(abs(m[3]) < 1e-3 for m in c["plate_holes_filled_mm3"]), f"slot {n}: magnet and pad holes open {c['plate_holes_filled_mm3']}")
        lobe = dict((f[0], f[2]) for f in c["fillets"]).get("lobe blends", "")
        p.check(not str(lobe).startswith("FAILED"), f"slot {n}: the keel's lobe blends built ({str(lobe)[:80]})")
        if p.errs: continue
        # ---- lite-86's cast treatment on the HOLDER only (owner 2026-12-02): upstream's plate and every edge on it
        # kept as it is (keep=plate), the keyslots it cuts on through the holder too (protect)
        skip = {o.Name for o in found[n]}
        nb = [pr.shapes[o.Name] for o in pr.leaves if o.Name not in skip and pr.boxes[o.Name].intersect(sh.BoundBox)
              and l86.box_gap(pr.boxes[o.Name], sh.BoundBox) < l86.NEAR]
        raw = sh
        key = _cache_key(raw, src_sha)
        hit = _cache_get(key)
        if hit:
            sh, m = hit; p.log(f"slot {n}: the cast part and its measurements from the cache ({key[:12]}; {CACHE})")
        else:
            m = None
            twin = _twin(raw, parts.get(1, {}).get("raw")) if n == 2 else None
            if twin is not None:     # slot 2's raw part is slot 1's moved along the bar: its cast is slot 1's moved too
                sh = parts[1]["shape"].translated(twin); cinfo, clog = parts[1]["cinfo"], parts[1]["clog"]
                p.log(f"slot {n}: the raw part is slot 1's moved {tuple(round(c, 3) for c in twin)}: the cast part is slot 1's moved (no cast run)")
            else:
                try: sh, cinfo, clog = cast_piece(raw, g, nb, DOCKS[n][1])
                except Exception as ex: p.check(False, f"slot {n}: cast ({ex!r:.200})"); continue
        if m is None:
            m = measure(p, sh, raw, g, nb); m.update(cinfo=cinfo, clog=clog, chamfer=list(cinfo["chamfer"]))
            m = json.loads(json.dumps(m, default=str))      # as the cache gives it back, so a hit and a miss check alike
            _cache_put(key, sh, m)
        cinfo, clog = m["cinfo"], m["clog"]
        for ln in clog: p.log(f"slot {n} cast: {ln}")
        dv, el = m["chamfer"]
        p.check(0.3 * CAP_CH ** 2 / 2 * el < dv < 2.5 * CAP_CH ** 2 / 2 * el, f"slot {n}: the cap's {CAP_CH} mm chamfer on the bar took "
                f"{dv:.2f} mm3 (its {el:.1f} mm edge: about {CAP_CH ** 2 / 2 * el:.2f})")
        p.check(sh.isValid() and len(sh.Solids) == 1, f"slot {n}: the cast one piece one valid solid ({len(sh.Solids)})")
        p.check(sh.getTolerance(1) <= 0.05, f"slot {n}: the cast geometry tight ({sh.getTolerance(1):.4f} mm)")
        p.check(abs(sh.Volume - raw.Volume) < 0.05 * raw.Volume, f"slot {n}: the cast keeps the part's volume within 5% "
                f"({raw.Volume / 1000:.2f} -> {sh.Volume / 1000:.2f} cm3; a taper once returned 0.86 of 45.6, 2026-12-02)")
        rec = m["rec"]
        p.check(not rec, f"slot {n}: the bed face flat, no recess within 1 mm of it (x, area mm2): {rec}")
        grown, worst = m["grown"], m["worst"]
        p.check(not grown, f"slot {n}: the cast adds nothing but its inside blends (surface <= 1.0 mm outside the raw part; "
                           f"largest {worst} mm; beyond: {len(grown)} points {grown[:4]})")
        # above the first layer's 0.5 chamfer band (owner's print rule): in the band the outline steps in 45 deg and the
        # hex mouth has its 0.3 break, so the wall there is thinner by design (logged, slot 1: 1.42 at 0.1, 2.02 at 0.3)
        walls, band = m["walls"], m["band"]
        p.log(f"slot {n}: magnet hex walls in the first-layer band (0.1-0.3 mm above the bed; y, z, mm): {band}")
        p.check(len(walls) == 3 and all(w[2] >= HEX_WALL_MIN for w in walls), f"slot {n}: every magnet hex has >= {HEX_WALL_MIN} mm of wall to the "
                f"outline above the first-layer band (owner 2026-12-02: upstream's 0.31 'will break as soon as the magnet "
                f"is placed'): (y, z, mm) {walls}")
        hs = m["holder_sharp"]
        p.log(f"slot {n}: sharp convex edges after the cast: {m['sharp_n']}, on upstream's plate (kept) {m['sharp_n'] - len(hs)}, "
              f"on the holder {len(hs)} (x, y, z, length; OCC refused their rounds and breaks; owner judges in the renders): {hs}")
        cast_info = dict(volume_cm3=(round(raw.Volume / 1000, 2), round(sh.Volume / 1000, 2)),
                         failed=cinfo.get("failed", [])[:12], holder_sharp=hs)
        rep, miss = m["bores"], m["missing"]
        for r_ in rep: p.log(f"slot {n} bore: {r_}")
        p.check(not miss, f"slot {n}: every bore that bridges in print has its point ({m['pointed']} pointed; missing {miss})")
        p.check(sum(1 for r_ in rep if r_["action"] == "teardrop") == 4, f"slot {n}: the 4 M5 diameters pointed (bore + counterbore, front and top)")
        p.log(f"slot {n}: faces looking down past 45 deg in print (upstream's keyslot pockets among them; the slicer check judges): {m['overhangs']}")
        # the sweep checks the whole one piece: piece.cut(plate) can't be trusted here (upstream's plates already fail
        # OCC's boolean check, and the cast pieces do too: the cut came back as the whole piece in 22 bits, LESSONS.md).
        # Where upstream's plate is as close at a pose, the piece passes when it is no closer than the plate (below).
        holder = sh
        hh = g["hh"]; B = hh.B
        xm, zs, ys, YF = g["xm"], g["zs"], g["ys"], g["YF"]
        zt = B.ZMax + hh.CAP_T
        side = "L" if DOCKS[n][1] == "L" else "R"
        fx = [(f"M5x10 SHCS (ISO 4762), dock slot {n} front", l87.shcs(V(xm, YF + hh.CB5_D, zs), V(0, 1, 0), l87.M5_HEAD_R, l87.M5_HEAD_H, 2.5, l87.M5_L), l87.STEEL),
              (f"M5 drop-in T-nut, dock slot {n} front", l87.tnut(V(xm, B.YMin, zs), V(0, 1, 0), V(0, 0, 1)), l87.BLACK),
              (f"M5x10 SHCS (ISO 4762), dock slot {n} top", l87.shcs(V(xm, ys, zt - hh.CB5_D), V(0, 0, -1), l87.M5_HEAD_R, l87.M5_HEAD_H, 2.5, l87.M5_L), l87.STEEL),
              (f"M5 drop-in T-nut, dock slot {n} top", l87.tnut(V(xm, ys, B.ZMax), V(0, 0, -1), V(0, 1, 0)), l87.BLACK)]
        for lb, s_, _ in fx:
            if "SHCS" in lb:      # each screw in its bore: the shank clear of the part, the head flush in its counterbore
                ov = s_.common(sh).Volume
                p.check(ov < l86.CONTACT_TOL, f"slot {n}: {lb} clear of the part ({ov:.3f} mm3)")
        parts[n] = dict(shape=sh, holder=holder, fx=fx, up=g["up"], vol=round(sh.Volume / 1000, 2), raw=raw, cinfo=cinfo, clog=clog,
                        bores=rep, near=c["near"][:5], cast=cast_info)
    if p.errs: return p.finish([])
    # ---- the tall end brackets (built on the model as it was: the study reads the bar and the neighbours)
    ebo = {side: obj(EB_LABEL.format(side=side)) for side in ("left", "right")}
    try: ge = build_end_brackets()
    except Exception as ex: p.check(False, f"end brackets: endbracket_tall_fc built ({ex!r:.200})"); return p.finish([])
    ends = {}
    for side, eo in ebo.items():
        sh, c = ge["new"][side], ge["checks"][side]
        p.check(c["valid"] and c["solids"] == 1, f"end bracket ({side}): one valid solid ({c['solids']}), {sh.Volume / 1000:.2f} cm3 (was {c['old_volume'] / 1000:.2f})")
        p.check(c["tol_max"] <= 0.05, f"end bracket ({side}): geometry tight (largest tolerance {c['tol_max']} mm)")
        p.check(c["missing_points"] == 0, f"end bracket ({side}): every bore that bridges in print has its point {c['bores']}")
        p.log(f"end bracket ({side}): cast failed {c['failed']}, sharp convex edges {c['sharp']}, neighbours {c['neighbours']}")
        fx = eb_fixings(side, ge["geo"][side], ge["bar"], ge)
        for lb, s_, _ in fx:
            if "SHCS" in lb:
                ov = s_.common(sh).Volume
                p.check(ov < l86.CONTACT_TOL, f"end bracket ({side}): {lb} clear of the part ({ov:.3f} mm3)")
        ends[side] = dict(shape=sh, fx=fx, obj=eo, vol=round(sh.Volume / 1000, 2), checks=c)
    if p.errs: return p.finish([])
    # ---- collisions: each new part vs the printer, less what the old plate and bracket at that slot already touched
    gone = {o.Name for pl, br in found.values() for o in (pl, br)} | {e["obj"].Name for e in ends.values()}
    news = [(LABEL.format(n=n, k=DOCKS[n][1]), d["shape"], n) for n, d in parts.items()] + \
           [(lb, s_, n) for n, d in parts.items() for lb, s_, _ in d["fx"]] + \
           [(EB_LABEL.format(side=side), e["shape"], side) for side, e in ends.items()] + \
           [(lb, s_, side) for side, e in ends.items() for lb, s_, _ in e["fx"]]
    cand = [(lb, s_, n, o) for lb, s_, n in news for o in pr.leaves if o.Name not in gone and pr.boxes[o.Name].intersect(s_.BoundBox)]
    vols = p.volumes([(s_, pr.shapes[o.Name]) for _, s_, _, o in cand])
    def _old(lb, n):            # what stood there before: the plate and its bracket, the old end bracket, else nothing
        if lb.startswith("Dock Asembly"): return pr.shapes[found[n][0].Name].fuse(pr.shapes[found[n][1].Name])
        if lb.startswith("Dock bar end bracket ("): return pr.shapes[ends[n]["obj"].Name]
        return Part.makeSphere(0.001, V(1e4, 1e4, 1e4))
    olds = p.volumes([(_old(lb, n), pr.shapes[o.Name]) for lb, _, n, o in cand])
    hits = [(lb[:34], o.Label[:40], round(v, 3), round(w, 3)) for (lb, _, _, o), v, w in zip(cand, vols, olds)
            if v == float("inf") or v - (0 if w == float("inf") else w) > l86.CONTACT_TOL]
    p.check(not hits, f"{len(hits)} new overlaps vs the printer ({len(cand)} pairs; new, old): {hits[:6]}")
    # the same without booleans (these parts fail OCC's boolean check, so a common() can come back empty): every new
    # part that touches something has none of its surface points inside it, and the other way round
    deep = []
    for lb, s_, n, o in cand:
        other = pr.shapes[o.Name]
        if o.Name in gone or s_.distToShape(other)[0] > 1e-3: continue
        for a_, b_ in ((s_, other), (other, s_)):
            d_ = _depth(a_, b_)
            if d_ > l86.CONTACT_TOL: deep.append((lb[:34], o.Label[:40], round(d_, 3)))
    p.check(not deep, f"no new part goes into another (surface points, no booleans): {deep[:6]}")
    pairs = [(a, b) for i, a in enumerate(news) for b in news[i + 1:] if a[1].BoundBox.intersect(b[1].BoundBox)]
    pv = p.volumes([(a[1], b[1]) for a, b in pairs])
    hit = [(a[0][:28], b[0][:28], round(v, 3)) for (a, b), v in zip(pairs, pv) if v > l86.CONTACT_TOL]
    p.check(not hit, f"the new parts clear of each other ({len(pairs)} pairs): {hit[:6]}")
    if p.errs: return p.finish([])
    # ---- lite-33's dock moves (lite-87's sweep): every carried head clears each new holder and the fasteners
    slots = []
    for i, (h, d) in enumerate(l86.SLOTS, 1):
        ks = [o for o in l86.tree(obj(d)) if litelib.is_leaf(o) and o.Label.startswith("Dock Asembly")]
        slots.append(dict(n=i, k=l86.PAT[i - 1], head=obj(h), dock=obj(d), kb=pr.shapes[ks[0].Name].BoundBox))
    tubes = {s["n"]: [o for o in l86.tree(s["head"]) if litelib.is_leaf(o) and o.Label.startswith("Bowden")] for s in slots}
    tubes[1] = [o for o in tubes[1] if o.Label == "Bowden Left"]; tubes[5] = [obj("Bowden Right")]
    car = {s["k"]: (s, [o for c in l86.tree(s["dock"]) if c.TypeId == 'App::Part' and c.Label.startswith("Carriage")
                        for o in l86.tree(c) if litelib.is_leaf(o)]) for s in (slots[0], slots[-1])}
    checked = [(f"holder slot {n}", d["holder"]) for n, d in parts.items()] + [(lb, s_) for d in parts.values() for lb, s_, _ in d["fx"]] + \
              [(f"end bracket {side}", e["shape"]) for side, e in ends.items()] + [(lb, s_) for e in ends.values() for lb, s_, _ in e["fx"]]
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
                for plab, psh in checked:
                    gg = l86.box_gap(mb, psh.BoundBox)
                    if gg < l86.CLEAR + 1.0:
                        tasks.append((psh, sh.translated(V(dx, dy, l86.CARRIED_DZ)))); keys.append((f"{lab} @x{dx:+.0f} y{dy:+.0f}", plab, gg))
        ds = p.map(litelib._t_dist, tasks)
        res = []
        for (k, plab, gg), d in zip(keys, ds):
            if isinstance(d, litelib._Err): raise RuntimeError(f"distToShape failed for {k} vs {plab}: {d.msg}")
            res.append((max(d, gg), k, plab))
        dmin = min(res)[0] if res else float("inf")
        # a holder continues upstream's plate (its pad-side face lies in the plate body's plane), and lite-33's sweep
        # never checks the plates (they are the dock): where the plate itself is already closer than CLEAR at the same
        # pose, the holder passes when it is no closer than the plate (lite-87's Crossbow lever: 0.94 mm to the plate
        # at the park poses). Fasteners get no such allowance.
        near, excused, owner_ok = [], [], []
        hp = [i for i, (d, k, plab) in enumerate(res) if d < l86.CLEAR and plab.startswith("holder slot ")]
        dps = p.map(litelib._t_dist, [(pr.shapes[found[int(res[i][2].split()[-1])][0].Name], tasks[i][1]) for i in hp])
        bad = [x for x in dps if isinstance(x, litelib._Err)]
        if bad: raise RuntimeError(f"plate distances failed on the pool: {bad[:2]}")
        dps = dict(zip(hp, dps))
        for i, (d, k, plab) in enumerate(res):
            if d >= l86.CLEAR: continue
            if plab.startswith("holder slot "):
                dp = dps[i]
                if d >= dp - 0.01: excused.append((round(d, 2), round(dp, 2), k)); continue
                ok = [f for (hs, lp, hp), f in OWNER_OK.items() if hs == s["n"] and k.startswith(lp) and plab == hp]
                if ok and d >= ok[0]: owner_ok.append((round(d, 2), round(dp, 2), k, plab)); continue
            near.append((round(d, 2), k, plab[:24]))
        near.sort()
        if excused: p.log(f"slot {s['n']}: {len(excused)} pose pairs under {l86.CLEAR} mm where upstream's plate is as close (holder, plate): {sorted(excused)[:3]}")
        if owner_ok: p.log(f"slot {s['n']}: {len(owner_ok)} pose pairs under {l86.CLEAR} mm the owner accepted (OWNER_OK; holder, plate): {sorted(owner_ok)}")
        sweep.setdefault("owner_ok", {})[s["n"]] = sorted(owner_ok)
        sweep_plate = sweep.setdefault("plate_as_close", {}); sweep_plate[s["n"]] = sorted(excused)[:1]
        sweep[s["n"]] = round(dmin, 2) if res else None
        p.log(f"slot {s['n']}: nearest {sorted((round(d, 2), k, plab[:24]) for d, k, plab in res)[:3]}")
        p.check(not near, f"slot {s['n']} ({s['k']}) carried head, {len(poses)} dock poses ({len(tasks)} pairs): min {dmin:.2f} mm {near[:3]}")
    if p.errs: return p.finish([])
    # ---- write: each plate object takes its one piece and label, the bracket goes, a fixings group per dock
    import lite78_front17 as l78, linkgeo
    for n, (pl, br) in found.items():
        d = parts[n]
        pl.Shape = l78.to_local(pl, d["shape"]); pl.Label = LABEL.format(n=n, k=DOCKS[n][1])
        dock = obj(DOCKS[n][0])
        doc.removeObject(br.Name)
        fg = doc.addObject("App::Part", "DockFixings"); fg.Label = FIX_GROUP.format(n=n); dock.addObject(fg)
        for lb, s_, colr in d["fx"]:
            o = doc.addObject("Part::Feature", "DockFix"); fg.addObject(o)
            par = o.getGlobalPlacement().multiply(o.Placement.inverse())
            t = s_.copy(); t.Placement = par.inverse().multiply(t.Placement); o.Placement = FreeCAD.Placement(); o.Shape = t
            o.Label = lb
            if FreeCAD.GuiUp: o.ViewObject.ShapeColor = colr
    for side, e in ends.items():
        eo = e["obj"]; eo.Shape = l78.to_local(eo, e["shape"])
        par = [x for x in eo.InList if x.TypeId == "App::Part"]
        fg = doc.addObject("App::Part", "EndBracketFixings"); fg.Label = EB_FIX_GROUP.format(side=side)
        if par: par[0].addObject(fg)
        for lb, s_, colr in e["fx"]:
            o = doc.addObject("Part::Feature", "EndBracketFix"); fg.addObject(o)
            pl_ = o.getGlobalPlacement().multiply(o.Placement.inverse())
            t = s_.copy(); t.Placement = pl_.inverse().multiply(t.Placement); o.Placement = FreeCAD.Placement(); o.Shape = t
            o.Label = lb
            if FreeCAD.GuiUp: o.ViewObject.ShapeColor = colr
    doc.recompute(); pr.refresh()
    for side, e in ends.items():
        gsh = linkgeo.gshape(obj(EB_LABEL.format(side=side)))
        dd = abs(gsh.Volume - e["shape"].Volume) + (gsh.Solids[0].CenterOfMass - e["shape"].Solids[0].CenterOfMass).Length
        p.check(dd < 1e-3, f"end bracket ({side}): written in place ({dd:.5f})")
    for n, d in parts.items():
        o = obj(LABEL.format(n=n, k=DOCKS[n][1]))
        gsh = linkgeo.gshape(o)
        # centres of mass, not box centres: a tessellated shape's BoundBox comes from its mesh (the surface checks
        # above mesh it), and moved 0.332 mm against the untessellated copy written here (2026-12-02)
        cm = lambda s_: s_.Solids[0].CenterOfMass
        dd = abs(gsh.Volume - d["shape"].Volume) + (cm(gsh) - cm(d["shape"])).Length
        p.check(dd < 1e-3, f"slot {n}: the one piece written in place ({dd:.5f})")
    n_after = len(pr.leaves)
    nfx = sum(len(d["fx"]) for d in parts.values()) + sum(len(e["fx"]) for e in ends.values())
    p.check(n_after == n_before - len(found) + nfx, f"solids: {n_before} - {len(found)} brackets + {nfx} fasteners = {n_after}")
    p.dump({"one_piece": {n: dict(volume_cm3=d["vol"], up=list(d["up"]), bores=d["bores"], near=d["near"], cast=d["cast"]) for n, d in parts.items()},
            "fasteners": [lb for d in parts.values() for lb, _, _ in d["fx"]] + [lb for e in ends.values() for lb, _, _ in e["fx"]],
            "end_brackets": {side: dict(volume_cm3=e["vol"], **{k: e["checks"][k] for k in ("tol_max", "bores", "failed", "sharp", "overlaps")}) for side, e in ends.items()},
            "sweep_min_mm": sweep, "teardrop": TD,
            "cast": "holder only (keep=upstream's plate, protect=keyslots); owner 2026-12-02", "src": os.path.basename(SRC)})
    p.check(len(DOCKS) == 3 or _PV, f"all three single docks built, or a preview ({sorted(DOCKS)})")
    return p.finish([(doc, DST)])


litelib.Pass("lite88_single_docks").run(main)
