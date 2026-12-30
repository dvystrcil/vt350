# What hangs once a part lies in its strongest way up, and what could be done about it? (vt350#453.) The owner's order, 2026-12-23:
# 1 position the part for strength, with its loads  2 the treatments: points on lying holes, slopes under what still hangs, chamfers
# 3 look again at what hangs  4 only then ask about supports. A study: numbers and pictures, no treatment yet.
#
# From the workbench's own parts, so no second way to measure: the ranking (chain/orient.py) and the layers (chain/layers.py).
#   hangs   what a layer lays further out than the layer below can hold at 45 degrees (the profile's overhang_deg)
#   slope   under it, from its far edge back down to the wall beside it, at 60 degrees from horizontal
#   wide    the same, as wide as the whole feature it holds up, like the owner's chin on the ESP32 stand
# No slope: a screw head's recess, the ceiling of a closed pocket, a place with no wall beside it.
#
#   OUT=<dir> PARTS='[{...}]' $APP freecadcmd $PWD/cad/studies/no_support_slope/slope_fc.py        numbers: slope.txt (see main())
#   OUT=<dir> SHOTS='[{...}]' $APP $PWD/cad/studies/no_support_slope/slope_fc.py                   pictures (see pictures()); ORDER=1: see order()
# file: .FCStd (its first body), .stl or .step; or "stand", "counterbore": the owner's two examples. CYD_CAD: the folder with cyd_plate.py.
# The findings are in the pull request (vt350#476). No geometry of other people's parts is in here.
import json, math, os, sys, time, traceback

import FreeCAD as App, Mesh, Part
import shapely, shapely.ops
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../../.."); sys.path.insert(0, os.path.join(ROOT, "platform/freecad"))
import preflight
from print_preflight.chain import layers, orient, receipt as rc
OUT = os.environ["OUT"]; V = App.Vector; PROFILE = rc.load(os.path.join(ROOT, "cad/data/print-profile.json")); LEAST, SPECK = 0.42, 0.5      # mm: less than a line out lies on something; mm2
LOG = open(os.path.join(OUT, "slope.txt"), "w")


def say(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()


def stand(own):
    """the ESP32 desk stand before its rounding (cyd-media-remote, cad/stand_fc.py): plate, base and two gussets in one piece, without or with the owner's chins"""
    sys.path.insert(0, os.environ.get("CYD_CAD", os.path.expanduser("~/Code/cyd-media-remote/cad"))); import cyd_plate as cp
    t = math.radians(cp.TILT); B, FRONT, BACK, GT, GU = 4.0, 10.0, 50.0, 3.5, 38.0; W, T = cp.PLATE_W, cp.PLATE_T
    def lean(s): s = s.copy(); s.rotate(V(0, 0, 0), V(1, 0, 0), -cp.TILT); s.translate(V(0, 0, B)); return s
    back = lambda u: (T * math.cos(t) + u * math.sin(t), B - T * math.sin(t) + u * math.cos(t)); (ya, _), (yc, zc) = back(0), back(GU)
    tri = [V(0, ya - 0.5, B - 0.01), V(0, BACK - 6, B - 0.01), V(0, yc - 0.5, zc)]; g = Part.Face(Part.makePolygon(tri + [tri[0]])).extrude(V(GT, 0, 0)); g2 = g.copy(); g2.translate(V(W - GT, 0, 0))
    return Part.makeBox(W, FRONT + BACK, B, V(0, -FRONT, 0)).fuse([lean(cp.plate()), g, g2] + (cp.chins(lean) if own else [])).removeSplitter()


def counterbore(own):
    """a block with the tool head hanger's flush M5 counterbore (cad/passes/lite87_dock_hanger.py): r 4.75, 5.2 deep, a hole r 2.75, open on the bed"""
    cyl = lambda r, z, h: Part.makeCylinder(r, h, V(0, 0, z)); s = Part.makeBox(22, 22, 10, V(-11, -11, 0)).cut(cyl(2.75, -1, 12)).cut(cyl(4.75, -1, 6.2))
    if own: s = s.cut(Part.makeBox(5.5, 9.5, 0.21, V(-2.75, -4.75, 5.19))).cut(Part.makeBox(5.5, 5.5, 0.41, V(-2.75, -2.75, 5.19)))
    return s


def read(f, own=False):
    if f in ("stand", "counterbore"): return globals()[f](own)
    f = os.path.expanduser(f)
    if f.endswith(".FCStd"):
        d = App.openDocument(f, True); s = next(o for o in d.Objects if o.isDerivedFrom("PartDesign::Body")).Shape.copy(); App.closeDocument(d.Name); return s
    if f.endswith(".stl"): p, t = Mesh.Mesh(f).Topology; return [tuple(q) for q in p], [tuple(x) for x in t]
    s = Part.read(f); return max(s.Solids, key=lambda x: x.Volume)       # its largest solid: a file can hold a support beside the part


def polys(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-6]


def flat(g):
    """only its areas, on a fine grid: cuts leave stray lines and points that a union refuses"""
    return shapely.MultiPolygon([q for q in shapely.get_parts(shapely.get_parts(shapely.set_precision(g, 1e-4))) if q.geom_type == "Polygon" and q.area > 1e-6])


def union(gs):
    for grid in (1e-4, 1e-3, 5e-3):       # a coarser grid when the lines are too near each other to sort out
        try: return shapely.union_all([shapely.make_valid(shapely.set_precision(flat(g), grid)) for g in gs], grid_size=grid)
        except shapely.errors.GEOSException: continue
    raise RuntimeError("union failed")


def join(a, b): return union([a, b])


def reach(g, below, least):
    """how far a region goes out from the part's outline in the layer below; its inner edge and its middle count too"""
    if below.is_empty: return math.inf
    if g.difference(below.buffer(least)).area < 1e-3: return 0.0
    a, b = least, shapely.hausdorff_distance(shapely.segmentize(g, 1.0), below) + 1.0
    while b - a > 0.01: m = (a + b) / 2; a, b = (m, b) if g.difference(below.buffer(m)).area >= 1e-3 else (a, m)
    return b


def sweep(s, deg, skip=lambda x, y, z: False):
    """from the top down, once: what sticks out over the layer below is carried back towards the wall by one step a layer, until nothing sticks
    out. -> [place], one per overhang, a leaning one too: dict(top, low, reach, area, volume, how, layers {k: region}, hang {k: region})"""
    step = s.h / math.tan(math.radians(deg)); hold = s.h / math.tan(math.radians(float(PROFILE["teardrop"]["overhang_deg"]))) + 0.02; done = []; live = []      # live: [(place, its slope in this layer)]
    for k in range(s.count - 1, 0, -1):
        P, below = s.cut(k), s.cut(k - 1); S = union([P] + [E for _, E in live]); nxt = {}
        for g in polys(S.difference(below)):
            mine = [q for q, E in live if E.distance(g) < 0.01]
            if g.area < 1e-3: continue
            far = reach(g, below, 0.02 if mine else hold)
            if not mine and far <= hold: continue
            new = P.intersection(g).difference(below.buffer(hold)) if far > hold else Polygon()
            if not mine and (far <= LEAST or g.area < SPECK): continue
            c = g.representative_point()
            if not mine and skip(*s.back(c.x, c.y, k * s.h)): continue
            q = mine[0] if mine else dict(top=k, low=k, reach=0.0, area=0.0, volume=0.0, how="ok", layers={}, hang={})
            for o in mine[1:]:                   # two slopes met
                if o is q: continue
                for f in ("layers", "hang"):
                    for j, r in o[f].items(): q[f][j] = join(q[f].get(j, Polygon()), r)
                q.update(top=max(q["top"], o["top"]), reach=max(q["reach"], o["reach"]), area=q["area"] + o["area"], volume=q["volume"] + o["volume"], how=q["how"] if o["how"] == "ok" else o["how"]); done = [d for d in done if d is not o]; nxt = {i: e for i, e in nxt.items() if e[0] is not o}; live = [(q if l is o else l, E) for l, E in live]
            if not any(d is q for d in done): done.append(q)
            if new.area > 0.01: q["hang"][k] = join(q["hang"].get(k, Polygon()), new); q["area"] += new.area
            if below.is_empty or g.distance(below) > 0.01: q["how"] = "no wall"; continue
            q["reach"] = max(q["reach"], far); G = g.intersection(below.buffer(far - step)) if far > step else Polygon(); G = G.difference(below).buffer(-0.03).buffer(0.03, join_style="mitre")      # no slivers
            if G.area < 1e-3: continue
            q["low"] = k - 1; q["layers"][k - 1] = join(q["layers"].get(k - 1, Polygon()), G); q["volume"] += G.area * s.h; e = nxt.get(id(q)); nxt[id(q)] = (q, G if e is None else join(e[1], G))
        live = list(nxt.values())
        if k == 1:
            for q, _ in live: q["how"] = "bed" if q["how"] == "ok" else q["how"]
    return sorted((q for q in done if q["area"] > SPECK), key=lambda q: -q["volume"])


def pocket(q, s):
    """what the place is the ceiling of: "screw" (a hole open below with a smaller hole going on up: a screw head's seat), "pocket" (closed all round, no hole
    going on), or None. A slope in a seat fills the head's place (PRINT-RULES.md 9: a floor that closes in steps)"""
    k = max(q["hang"], key=lambda j: q["hang"][j].area); g = q["hang"][k]
    for p in polys(s.cut(k - 1)):
        for ring in map(shapely.Polygon, p.interiors):
            if ring.buffer(0.05).contains(g): return "screw" if any(ring.contains(shapely.Polygon(u)) for P in polys(s.cut(min(q["top"] + 1, s.count - 1))) for u in P.interiors) else "pocket"
    return None


def in_a_bore(sh, s):
    """(place) -> is it the top of a lying bore? Those get their points (PRINT-RULES.md 4). An STL has no bores to know them by"""
    return (lambda *_: False) if isinstance(sh, tuple) else (lambda f: lambda x, y, z: f((x, y, z)))(layers._in_a_bore(sh, s))


def tris(sh): return [tuple(sh[0][i] for i in t) for t in sh[1]] if isinstance(sh, tuple) else orient.triangles(sh)


def ways(sh, loads):
    """the workbench's own ranking for this part and its loads"""
    return orient.rank(tris(sh), loads, float(PROFILE["teardrop"]["overhang_deg"]), PROFILE["bed_mm"])


def steps(sh, up, deg=60):
    """the owner's order (2026-12-23) for one part, one way up. -> dict(s, first [places], slopes [places], left [(place, why)], air: how many strands the workbench's check names)"""
    s = layers.Sliced(sh, up, PROFILE); first = sweep(s, 45); rest = sweep(s, deg, in_a_bore(sh, s)); say_ = {"screw": "a screw head's recess: a stepped floor", "pocket": "the ceiling of a closed pocket"}; left = []
    for q in rest:
        w = pocket(q, s)
        if w or q["how"] == "no wall": left.append((q, say_.get(w, "nothing beside it to build from")))
    return dict(s=s, first=first, slopes=[q for q in rest if not any(q is o for o, _ in left)], left=left, air=len(layers.hanging(s, float(PROFILE["air"]["max_strand"]))))


def wide(q, s, deg=60):
    """the same slope, as wide as the whole feature it holds up (the owner's chin, 2026-12-23: that also reduces tool head moves). Like the chin: from the
    feature's front edge back to the wall, up to where the feature is at its widest. -> {layer: region}"""
    step = s.h / math.tan(math.radians(deg)); k0 = min(q["hang"]); H = union(list(q["hang"].values())); c = H.centroid; n = shapely.ops.nearest_points(c, s.cut(k0 - 1))[1]
    L = math.hypot(c.x - n.x, c.y - n.y); d = ((c.x - n.x) / L, (c.y - n.y) / L); d = tuple(round(x) if abs(x - round(x)) < 0.05 else x for x in d); w = (-d[1], d[0]); mid = c.x * w[0] + c.y * w[1]; far = 1000.0
    at = lambda u, v: (u * w[0] + v * d[0], u * w[1] + v * d[1]); depth = lambda G: max(x * d[0] + y * d[1] for x, y in shapely.get_coordinates(G))
    def front(k):                                                       # how far out the part goes at each place along the wall
        P = s.cut(k); out = {}
        for i in range(-80, 81):
            u = mid + i * 0.1; l = shapely.LineString([at(u, -far), at(u, far)]).intersection(P)
            if not l.is_empty: out[i] = depth(l)
        return out
    def feature(k):                                                     # from its middle outwards, until the front falls back to the wall beside it
        f = front(k); i = j = 0
        if 0 not in f: return None
        while f.get(i - 1, -far) > f[i] - 0.3 and i > -80: i -= 1
        while f.get(j + 1, -far) > f[j] - 0.3 and j < 80: j += 1
        if i == -80 or j == 80: return None
        return i, j, max(f.get(i - 1, -far), f.get(j + 1, -far)), max(f[x] for x in range(i, j + 1))
    F = {k: f for k in range(k0, min(s.count, q["top"] + int(10 / s.h))) if (f := feature(k))}; most = max(j - i for i, j, *_ in F.values()); kw = next(k for k, f in F.items() if f[1] - f[0] >= most - 1); i, j = F[kw][:2]; out = {}
    for k in range(kw, 0, -1):
        f = F.get(k); wall = f[2] if f else front(k).get(0, -far); D = max(g[3] - max(0, n - k) * step for n, g in F.items() if n >= k)
        if D <= wall or k < q["low"]: break
        a, b = mid + i * 0.1 - 0.05, mid + j * 0.1 + 0.05; G = flat(Polygon([at(a, wall - 1), at(b, wall - 1), at(b, D), at(a, D)]).difference(s.cut(k)))
        if G.area > 1e-3: out[k] = G
    return out


# PARTS: [{"name", "file", "loads": [[x, y, z], ...] the ways they stretch the part, "why": where the loads come from, "also": [x, y, z] a way up on record}]
def main():
    for c in json.loads(os.environ["PARTS"]):
        t0 = time.time(); sh = read(c["file"]); got = ways(sh, c["loads"]); say(f"\n{c['name']}. Loads: {c['why']}")
        for i, w in enumerate(got[:4]): say("  {} up {}  loads across {}  smallest layer {:.0f} mm2  overhang {:.0f} mm2  stands {} fits {}".format(i + 1, tuple(round(x, 2) for x in w["up"]), w["across"], w["weakest"], w["overhang"], w["stands"], w["fits"]))
        for label, up in [("strongest", got[0]["up"])] + ([("on record", max((w["up"] for w in got), key=lambda u: sum(a * b for a, b in zip(u, c["also"]))))] if c.get("also") else []):
            r = steps(sh, up); s = r["s"]; vol = sum(s.cut(k).area for k in range(s.count)) * s.h; m = orient.measure(tris(sh), up, c["loads"])
            say(f"  {label}, up {tuple(round(x, 2) for x in up)}, loads across {m['across']}, overhang {m['overhang']:.0f} mm2, {vol:.0f} mm3: step 1 {len(r['first'])} places hang ({sum(q['area'] for q in r['first']):.0f} mm2), air check names {r['air']}; step 2 {len(r['slopes'])} slopes add {sum(q['volume'] for q in r['slopes']):.0f} mm3; step 3 {len(r['left'])} left")
            for q in r["slopes"][:6]: say("      slope   z {:.1f} to {:.1f}, reach {:.2f}, hangs {:.1f} mm2, adds {:.1f} mm3 {}".format(q["top"] * s.h, q["low"] * s.h, q["reach"], q["area"], q["volume"], q["how"]))
            for q, why in r["left"][:3]: say("      left    z {:.1f}, hangs {:.1f} mm2: {}".format(q["top"] * s.h, q["area"], why))
        if c["file"] == "stand":        # the full width at 60 degrees, next to the owner's chins
            r = steps(sh, (0, 0, 1)); s = r["s"]; o = layers.Sliced(read("stand", True), (0, 0, 1), PROFILE); chin = {k: flat(o.cut(k).difference(s.cut(k).buffer(0.01))) for k in range(s.count)}; A = {}
            for q in r["slopes"]:
                W = wide(q, s); say(f"      full width: {sum(G.area for G in W.values()) * s.h:.0f} mm3, layers {min(W, default=0)} to {max(W, default=0)}")
                for k, G in W.items(): A[k] = union([A.get(k, Polygon()), G])
            v = lambda D: sum(G.area for G in D.values()) * s.h; both = v({k: G.intersection(A.get(k, Polygon())) for k, G in chin.items()})
            say(f"  full width at 60: {v(A):.0f} mm3; the owner's chins {v(chin):.0f} mm3; the same place {both:.0f} mm3")
        if "ubbi" in c["file"]:
            for x in sorted(Part.read(c["file"]).Solids, key=lambda x: -x.Volume): b = x.optimalBoundingBox(); say(f"  solid {x.Volume:.1f} mm3, X {b.XMin:.2f}..{b.XMax:.2f} Y {b.YMin:.2f}..{b.YMax:.2f} Z {b.ZMin:.2f}..{b.ZMax:.2f}, {len(x.Faces)} faces")
        say(f"  ({time.time() - t0:.0f} s)")


def order():
    """what the workbench's own air check says of the owner's two shapes, and which order the treatments need"""
    from print_preflight.chain import printchamfer as pc, teardrop as td
    up = (0, 0, 1); most = float(PROFILE["air"]["max_strand"]); c = PROFILE["chamfer"]; t = {k: float(PROFILE["teardrop"][k]) for k in ("flank_deg", "apex", "overhang_deg")}
    air = lambda sh: [f["say"] if "say" in f else f for f in layers.hanging(layers.Sliced(sh, up, PROFILE), most)]
    for f in ("stand", "counterbore"):
        for own in (False, True): say(f"{f}, {'the owner' + chr(39) + 's' if own else 'as drawn'}: air check:", air(read(f, own)) or "nothing hangs")
    # a wall with a lying hole and a ledge 6 out, 4 above the bed: a 60 degree slope under the ledge reaches the bed
    part = Part.makeBox(30, 14, 30).fuse(Part.makeBox(30, 6, 6, V(0, -6, 4))).cut(Part.makeCylinder(4, 40, V(-5, 7, 20), V(1, 0, 0))).removeSplitter(); x = 6 - 4 / math.tan(math.radians(60))
    wedge = Part.Face(Part.makePolygon([V(0, 0, 0), V(0, -(6 - 0) + (6 - x), 0), V(0, -6, 4), V(0, 0, 4), V(0, 0, 0)])).extrude(V(30, 0, 0))
    for name, sh in (("before the hole has its point", part), ("after", td.teardrop(part, up, **t)[0])): say(f"places for a slope, {name}: solids {len(sh.Solids)},", [(q["how"], round(q["top"] * 0.2, 1), round(q["reach"], 2)) for q in sweep(layers.Sliced(sh, up, PROFILE), 45)])
    do = lambda sh: pc.chamfer(sh, up, float(c["first_layer"]), float(c["top_step"]), float(c["top_step"]))[0]
    for name, sh in (("slope, then chamfers", do(part.fuse(wedge).removeSplitter())), ("chamfers, then slope", do(part).fuse(wedge).removeSplitter())):
        say(f"{name}: valid {sh.isValid()}, {len(sh.Solids)} solid, edges left sharp:", [str(e)[:110] for e in pc.sharp_edges(sh, up)])


# --- the pictures, in the printed frame, seen from below: red what hangs, green what the slope adds, blue the owner's own shape
SIZE = (620, 560)


def slabs(got, key, h, fine=2.0):
    """regions per layer as triangles: (layer by layer, so the slope looks as it prints)"""
    T = []
    for q in got:
        for k, R in q[key].items():
            lo, hi = (k * h, (k + 1) * h) if key == "layers" else (k * h - 0.55 * h, k * h - 0.55 * h)      # a layer is cut at its middle: just below any face it stands for
            for g in polys(R):
                g = g.simplify(0.02); wide = g.buffer(1e-3); shapely.prepare(wide); ts = shapely.get_parts(shapely.delaunay_triangles(shapely.segmentize(g, fine)))
                for t, inside in zip(ts, shapely.contains(wide, shapely.centroid(ts))):
                    if inside:
                        c = list(t.exterior.coords)[:3]; T += [[(x, y, z) for x, y in c] for z in {lo, hi}]
                for ring in (g.exterior, *g.interiors):
                    for a, b in zip(ring.coords, ring.coords[1:]):
                        if hi > lo: T += [[(*a, lo), (*b, lo), (*b, hi)], [(*a, lo), (*b, hi), (*a, hi)]]
    return T


def look(view, sets, at, tall, eye):
    """grab one picture: sets [(triangles, colour)]"""
    from pivy import coin
    from PySide import QtWidgets as W
    import time
    root = coin.SoSeparator(); z = V(*eye).normalize(); x = V(0, 0, 1).cross(z).normalize(); lamp = coin.SoDirectionalLight(); lamp.direction.setValue(-0.4, 0.5, 1); lamp.intensity.setValue(0.25); root.addChild(lamp)
    for T, c in sets:
        if not len(T): continue
        a = coin.SoSeparator(); h = coin.SoShapeHints(); h.vertexOrdering = coin.SoShapeHints.COUNTERCLOCKWISE; h.shapeType = coin.SoShapeHints.UNKNOWN_SHAPE_TYPE; h.creaseAngle = 0.4; m = coin.SoMaterial(); m.diffuseColor.setValue(*c); m.emissiveColor.setValue(*(0.05 * v for v in c))
        pts = [tuple(float(v) for v in p) for t in T for p in t]; q = coin.SoCoordinate3(); q.point.setValues(0, len(pts), pts); f = coin.SoFaceSet(); f.numVertices.setValues(0, len(T), [3] * len(T))
        for n in (h, m, q, f): a.addChild(n)
        root.addChild(a)
    g = view.getSceneGraph(); g.addChild(root); cam = view.getCameraNode(); cam.orientation.setValue(*App.Rotation(x, z.cross(x), z).Q); w = view.graphicsView(); cam.height = tall * w.height() / SIZE[1]; far = 1000; cam.position.setValue(*(V(*at) + z * far)); cam.nearDistance = 1; cam.farDistance = 3000; cam.focalDistance = far
    for _ in range(25): W.QApplication.processEvents(); time.sleep(0.01)
    i = w.grab().toImage(); g.removeChild(root); return i.copy((i.width() - SIZE[0]) // 2, (i.height() - SIZE[1]) // 2, *SIZE)


def sheet(name, title, columns):
    """columns: [(heading, picture, words)] side by side"""
    from PySide import QtCore, QtGui
    w, h = SIZE; img = QtGui.QImage(w * len(columns), h + 210, QtGui.QImage.Format_RGB32); img.fill(QtGui.QColor("white")); p = QtGui.QPainter(img); p.setRenderHint(QtGui.QPainter.Antialiasing)
    def text(x, y, wide, size, words, bold=False): f = QtGui.QFont("Noto Sans"); f.setPixelSize(size); f.setBold(bold); p.setFont(f); p.setPen(QtGui.QColor("#222")); p.drawText(QtCore.QRect(x, y, wide, 130), QtCore.Qt.AlignHCenter | QtCore.Qt.TextWordWrap, words)
    text(0, 10, img.width(), 30, title, True)
    for i, (head, q, words) in enumerate(columns): text(i * w, 58, w, 26, head, True); p.drawImage(i * w, 95, q); text(i * w + 20, h + 105, w - 40, 22, words)
    p.end(); img.save(os.path.join(OUT, name + ".png"))


GREY, RED, GREEN, BLUE = (0.62, 0.65, 0.69), (0.90, 0.15, 0.12), (0.15, 0.65, 0.30), (0.20, 0.45, 0.85)
SHOTS = json.loads(os.environ.get("SHOTS", "[]"))


def pictures():
    """SHOTS: [{"name", "title", "file", "eye", "at" (printed frame; default the part's middle), "tall" (mm; default all of it), "cols": [[what, heading, words, up], ...]}]
    what: hang (step 1), points (step 2, the points alone), slopes and wide (step 2), left (step 3), support (the file's second solid), own (the owner's shape)"""
    import FreeCADGui as Gui
    from print_preflight.chain import teardrop as td
    look_ = App.ParamGet("User parameter:BaseApp/Preferences/View"); look_.SetBool("ShowNaviCube", False); look_.SetBool("CornerCoordSystem", False); look_.SetBool("Simple", True); look_.SetBool("Gradient", False); look_.SetUnsigned("BackgroundColor", 0xFFFFFFFF); mw = Gui.getMainWindow(); mw.move(0, 0); mw.resize(1920, 1080)
    App.newDocument("Pictures"); view = Gui.activeDocument().activeView(); view.setCameraType("Orthographic"); t = {k: float(PROFILE["teardrop"][k]) for k in ("flank_deg", "apex", "overhang_deg")}
    for c in SHOTS:
        t0 = time.time(); sh = read(c["file"]); cols = []; done = {}
        for what, head, words, up in c["cols"]:
            if tuple(up) not in done: u = max((w["up"] for w in ways(sh, [])), key=lambda v: sum(a * b for a, b in zip(v, up))); done[tuple(up)] = (u, steps(sh, u))
            u, r = done[tuple(up)]; s = r["s"]; part = s.p[s.t]; lo, hi = s.p.min(axis=0), s.p.max(axis=0); at = c.get("at") or [float(x) for x in (lo + hi) / 2]; tall = c.get("tall") or float(math.dist(lo, hi)) * 0.95; fine = tall / 13; left = [q for q, _ in r["left"]]; more = []
            if what == "hang": more = [(slabs(r["first"], "hang", s.h, fine), RED)]
            elif what == "points": n = layers.Sliced(td.teardrop(sh, App.Vector(*u), **t)[0], u, PROFILE); part = n.p[n.t]
            elif what == "slopes": more = [(slabs(r["slopes"], "layers", s.h, fine), GREEN)] + ([(slabs(left, "hang", s.h, fine), RED)] if left else [])
            elif what == "left": more = [(slabs(left, "hang", s.h, fine), RED)]
            elif what == "wide": more = [(slabs([dict(layers=wide(q, s)) for q in r["slopes"]], "layers", s.h, fine), GREEN)]
            elif what == "support": x = min(Part.read(os.path.expanduser(c["file"])).Solids, key=lambda x: x.Volume).copy(); x.translate(V(*s.back(0, 0, 0)) * -1); vs, fs = x.tessellate(0.05); more = [([[tuple(vs[i]) for i in f] for f in fs], GREEN)]
            elif what == "own": o = layers.Sliced(read(c["file"], True), u, PROFILE); part = o.p[o.t]
            cols.append((head, look(view, [(part, BLUE if what == "own" else GREY)] + more, at, tall, c["eye"]), words))
        sheet(c["name"], c["title"], cols); say("picture", c["name"], f"{time.time() - t0:.0f} s")


def go():
    ok = False
    try: pictures() if SHOTS else order() if os.environ.get("ORDER") else main(); ok = True
    except Exception: say(traceback.format_exc())
    say("slope:", "OK" if ok else "FAILED"); LOG.close()
    if SHOTS: os._exit(0)


if SHOTS:
    from PySide import QtCore
    QtCore.QTimer.singleShot(2000, go)
else: go()
