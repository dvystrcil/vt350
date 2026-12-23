# Which overhangs could a small slope under them do away with, so that the part needs no support? (vt350#453, the owner's order of
# 2026-12-23: alter the shape a little first, then ask who holds up the rest.) A study: numbers and pictures, no treatment yet.
#
# From the part's layers (print_preflight/chain/layers.py), so no second way to measure an overhang:
#   hangs   what a layer lays further out than the layer below can hold at 45 degrees (the profile's overhang_deg)
#   reach   how far it goes out from the wall beside it (mm)
#   slope   under it, from its far edge back down to that wall, at 45 and at 60 degrees from horizontal
# A place with no wall beside it, or whose slope comes out on nothing, gets none: "no wall". A slope that runs into the bed: "bed".
# Held on both sides, the two slopes meet as a roof.
#
#   OUT=<dir> PARTS="name|file|x,y,z;..." $APP freecadcmd $PWD/cad/studies/no_support_slope/slope_fc.py        numbers: slope.txt, slope.json
# file: .FCStd (its first body), .stl or .step; or "chin", "counterbore": the owner's two examples. CYD_CAD: the
# folder with cyd_plate.py. SHOTS='[{...}]' in a window: the pictures (see pictures()). ORDER=1: the air check on the owner's two
# shapes, and the order of the treatments. The findings are in the pull request and on vt350#453.
import json, math, os, sys, time, traceback

import FreeCAD as App, Mesh, Part
import shapely
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../../.."); sys.path.insert(0, os.path.join(ROOT, "platform/freecad-workbench"))
from print_preflight.chain import layers, receipt as rc
OUT = os.environ["OUT"]; V = App.Vector; PROFILE = rc.load(os.path.join(ROOT, "cad/data/print-profile.json")); LEAST, SPECK = 0.42, 0.5      # mm: less than a line out lies on something; mm2
LOG = open(os.path.join(OUT, "slope.txt"), "w")


def say(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()


def chin(own):
    """the ESP32 stand's leaning plate (cyd-media-remote, cad/cyd_plate.py), without or with the owner's chins"""
    sys.path.insert(0, os.environ.get("CYD_CAD", os.path.expanduser("~/Code/cyd-media-remote/cad"))); import cyd_plate as cp
    def lean(s): s = s.copy(); s.rotate(V(0, 0, 0), V(1, 0, 0), -cp.TILT); return s
    s = lean(cp.plate())
    if own: s = s.fuse(cp.chins(lean)).removeSplitter()
    b = s.BoundBox; return s.common(Part.makeBox(b.XLength + 2, b.YLength + 40, b.ZLength, V(b.XMin - 1, b.YMin - 20, 1.1)))      # its foot is on the stand's base: cut level, so it stands on the bed


def counterbore(own):
    """a block with the tool head hanger's flush M5 counterbore (cad/passes/lite87_dock_hanger.py): r 4.75, 5.2 deep, a hole r 2.75, open on the bed"""
    cyl = lambda r, z, h: Part.makeCylinder(r, h, V(0, 0, z)); s = Part.makeBox(22, 22, 10, V(-11, -11, 0)).cut(cyl(2.75, -1, 12)).cut(cyl(4.75, -1, 6.2))
    if own: s = s.cut(Part.makeBox(5.5, 9.5, 0.21, V(-2.75, -4.75, 5.19))).cut(Part.makeBox(5.5, 5.5, 0.41, V(-2.75, -2.75, 5.19)))
    return s


def read(f, own=False):
    if f in ("chin", "counterbore"): return globals()[f](own)
    f = os.path.expanduser(f)
    if f.endswith(".FCStd"):
        d = App.openDocument(f, True); s = next(o for o in d.Objects if o.isDerivedFrom("PartDesign::Body")).Shape.copy(); App.closeDocument(d.Name); return s
    if f.endswith(".stl"): p, t = Mesh.Mesh(f).Topology; return [tuple(q) for q in p], [tuple(x) for x in t]
    return Part.read(f)


def polys(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-6]


def flat(g):
    """only its areas, on a fine grid: cuts leave stray lines and points that a union refuses"""
    return shapely.MultiPolygon([q for q in shapely.get_parts(shapely.get_parts(shapely.set_precision(g, 1e-4))) if q.geom_type == "Polygon" and q.area > 1e-6])


def join(a, b): return shapely.union(flat(a), flat(b), grid_size=1e-4)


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
        P, below = s.cut(k), s.cut(k - 1); S = shapely.union_all([flat(x) for x in [P] + [E for _, E in live]], grid_size=1e-4); nxt = {}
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


def table(s, deg, skip, most=14):
    got = sweep(s, deg, skip); say(f"  {deg} deg: {len(got)} places, {sum(q['volume'] for q in got):.0f} mm3")
    for q in got[:most]:
        k = max(q["hang"], key=lambda j: q["hang"][j].area); c = q["hang"][k].representative_point()
        say("    {:<8} z {:>6.1f} down to {:>6.1f}   reach {:>5.2f}   hangs {:>7.1f} mm2   adds {:>8.1f} mm3   at {}".format(q["how"], q["top"] * s.h, q["low"] * s.h, q["reach"], q["area"], q["volume"], s.back(c.x, c.y, k * s.h)))
    if len(got) > most: say(f"    and {len(got) - most} smaller ones")
    return got


def in_a_bore(sh, s):
    """(place) -> is it the top of a lying bore? Those get their points (PRINT-RULES.md 4). An STL has no bores to know them by"""
    if not isinstance(sh, tuple):
        from print_preflight.chain import teardrop as td
        for foot, ax, rad, ivs in td.bores(sh): say(f"  bore r {rad:.2f} along {tuple(round(c, 2) for c in ax)} at {tuple(round(c, 1) for c in foot)}, {ivs}")
    return (lambda *_: False) if isinstance(sh, tuple) else (lambda f: lambda x, y, z: f((x, y, z)))(layers._in_a_bore(sh, s))


def main():
    out = {}
    for p in os.environ["PARTS"].split(";"):
        name, f, up = p.split("|"); up = tuple(float(c) for c in up.split(",")); sh = read(f); s = layers.Sliced(sh, up, PROFILE); vol = sum(s.cut(k).area for k in range(s.count)) * s.h; say(f"\n{name}, up {tuple(round(c, 2) for c in up)}: {s.count} layers, {vol / 1000:.1f} cm3")
        skip = in_a_bore(sh, s); got = {deg: table(s, deg, skip) for deg in (45, 60)}; out[name] = {deg: [{k: v for k, v in q.items() if k not in ("layers", "hang")} for q in g] for deg, g in got.items()}
        if f in ("chin", "counterbore"): own = layers.Sliced(read(f, True), up, PROFILE); more = sum(own.cut(k).area for k in range(own.count)) * own.h - vol; say(f"  the owner's own shape: {more:+.1f} mm3; what hangs in it still:"); table(own, 45, lambda *_: False)
    json.dump(out, open(os.path.join(OUT, "slope.json"), "w"), indent=1)


def order():
    """what the workbench's own air check says of the owner's two shapes, and which order the treatments need"""
    from print_preflight.chain import printchamfer as pc, teardrop as td
    up = (0, 0, 1); most = float(PROFILE["air"]["max_strand"]); c = PROFILE["chamfer"]; t = {k: float(PROFILE["teardrop"][k]) for k in ("flank_deg", "apex", "overhang_deg")}
    air = lambda sh: [f["say"] if "say" in f else f for f in layers.hanging(layers.Sliced(sh, up, PROFILE), most)]
    for f in ("chin", "counterbore"):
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
            lo, hi = (k * h, (k + 1) * h) if key == "layers" else (k * h - 0.03, k * h - 0.03)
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
# name: (title, file, up, eye, the owner's own shape: its heading and words)
SHOTS = json.loads(os.environ.get("SHOTS", "[]"))


def pictures():
    """SHOTS: [{"name", "title", "file", "up", "eye", "at" (printed frame), "tall" (mm), "own": [heading, words] or null}]"""
    import FreeCADGui as Gui
    look_ = App.ParamGet("User parameter:BaseApp/Preferences/View"); look_.SetBool("ShowNaviCube", False); look_.SetBool("CornerCoordSystem", False); look_.SetBool("Simple", True); look_.SetBool("Gradient", False); look_.SetUnsigned("BackgroundColor", 0xFFFFFFFF); mw = Gui.getMainWindow(); mw.move(0, 0); mw.resize(1920, 1080)
    App.newDocument("Pictures"); view = Gui.activeDocument().activeView(); view.setCameraType("Orthographic")
    for c in SHOTS:
        t0 = time.time()
        sh = read(c["file"]); s = layers.Sliced(sh, c["up"], PROFILE); skip = in_a_bore(sh, s); part = s.p[s.t]; got = {d: sweep(s, d, skip) for d in (45, 60)}; cols = []; a = (c["at"], c["tall"], c["eye"])
        total = lambda d: f"adds {sum(q['volume'] for q in got[d]):.0f} mm\u00b3"
        cols.append(("As drawn", look(view, [(part, GREY), (slabs(got[45], "hang", s.h, c["tall"] / 13), RED)], *a), "Red hangs in the air."))
        for d in (45, 60): cols.append((f"Slope of {d}\u00b0", look(view, [(part, GREY), (slabs(got[d], "layers", s.h, c["tall"] / 13), GREEN)], *a), total(d) + c.get("words", "")))
        if c.get("own"): o = layers.Sliced(read(c["file"], True), c["up"], PROFILE); cols.append((c["own"][0], look(view, [(o.p[o.t], BLUE)], *a), c["own"][1]))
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
