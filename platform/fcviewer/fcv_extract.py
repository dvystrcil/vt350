# FreeCAD script: cut a small, self-contained .FCStd out of a big model, for fc-viewer (vt350#383).
#
# fc-viewer (a self-hosted CAD viewer with a revision history and a two-revision compare) meshes in the browser,
# so it wants a file of a few MB, not a 50-150 MB printer. This writes the parts a selection names, plus the parts
# near them for context, each as a plain Part::Feature holding its global shape, inside App::Part groups named as
# the source's group path. The same selection run on two models gives two files with the same tree, so
# fc-viewer's compare can pair them up part by part (changed, moved, added, removed).
#
#   FCV_SRC    = the .FCStd to read; more files in the same global frame after it, ':'-separated (an e-box model)
#   FCV_SELECT = a selection file (platform/viewer/rules.py's format), plus two optional keys:
#                "near": mm, also take every part whose box comes within this of a selected part's box (context)
#                "near_exclude": [match], parts never taken as context (the frame's long bars, say)
#                "clip": [x0, x1, y0, y1, z0, z1], cut the context parts to this box (a fixed box, so a part that
#                        didn't change cuts the same in every revision and the compare calls it the same)
#                "standins": true, draw a stand-in's cheap geometry instead of its real part (whole-printer files)
#                "max_parts": n, refuse a selection of more parts than this (default MAX_PARTS; env FCV_MAX_PARTS)
#   FCV_OUT    = the .FCStd to write (overwritten); FCV_LOG = the log (default <FCV_OUT>.log)
#
# Run it as a GUI script under a virtual display to keep the model's colours (headless has no ViewObjects, so every
# part comes out grey):   xvfb-run -a $APP platform/fcviewer/fcv_extract.py
# Headless (freecadcmd) works too, without colours. Prints "fcv-extract: OK <out> ..." and exits; never saves the
# source. Stand-ins (vt350#195): the real part is taken, hidden or not, never its stand-in, unless "standins".
# Hidden parts that aren't real parts behind a stand-in are left out. Meshes are left out (counted).
import FreeCAD, Part, os, sys, json, time, traceback

_UP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # platform/, or a pod's job dir
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))] + [os.path.join(_UP, d) for d in ("freecad", "viewer", "render")]
import linkgeo, rules, colours


LOG = os.environ.get("FCV_LOG") or (os.environ.get("FCV_OUT", "fcv_extract") + ".log")
open(LOG, "w").close()


MAX_PARTS = 1500   # a whole printer (4,196 parts) in one GUI run took 14.5 GB and was OOM-killed


def log(*a):
    """to stdout and to FCV_LOG (default <FCV_OUT>.log): a GUI run's stdout goes nowhere"""
    line = " ".join(["fcv-extract:"] + [str(x) for x in a])
    print(line, flush=True)
    with open(LOG, "a") as f: f.write(line + "\n")


def box_gap(a, b):
    """The gap between two boxes (0 when they touch or overlap)."""
    dx = max(a.XMin - b.XMax, b.XMin - a.XMax, 0.0)
    dy = max(a.YMin - b.YMax, b.YMin - a.YMax, 0.0)
    dz = max(a.ZMin - b.ZMax, b.ZMin - a.ZMax, 0.0)
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def parts_of(doc, use_standins):
    """[(object, its group path, the object whose geometry to draw)] for every part the GUI would show."""
    par = linkgeo.group_parents(doc.Objects)
    by_real = {o.StandInFor: o for o in doc.Objects if getattr(o, "StandInFor", "")}
    real = set(by_real)
    leaves = {o.Name for o in doc.Objects if linkgeo.is_leaf(o)}
    out, n_mesh = [], 0
    for o in doc.Objects:
        if linkgeo.is_mesh(o) and not getattr(o, "StandInFor", ""): n_mesh += 1
        if o.Name not in leaves: continue
        vo = o.ViewObject if FreeCAD.GuiUp else None
        if colours.standin_skip(o.Name, vo is None or vo.isVisible(), getattr(o, "StandInFor", ""), real): continue
        if any(o2.isDerivedFrom('Part::Feature') and o2.Name in leaves for o2 in o.InList if o2.TypeId != 'App::Part'):
            continue                                  # consumed by a feature that is itself a part
        geo = o
        if use_standins and o.Name in by_real and not linkgeo.is_mesh(by_real[o.Name]): geo = by_real[o.Name]
        out.append((o, linkgeo.group_path(o, par), geo))
    return out, n_mesh


def colour_of(o):
    """(ShapeAppearance list or None, transparency) the GUI draws o with."""
    try:
        avo = linkgeo.drawn_vo(o) if FreeCAD.GuiUp else None
        return (list(avo.ShapeAppearance), avo.Transparency) if avo is not None else (None, 0)
    except Exception:
        return None, 0


def main():
    srcs = [s for s in os.environ["FCV_SRC"].split(":") if s]
    sel_data = json.load(open(os.environ["FCV_SELECT"]))
    out = os.environ["FCV_OUT"]
    sel = rules.Selection(sel_data)
    near = float(sel_data.get("near", 0) or 0)
    near_ex = rules.Selection({"include": sel_data.get("near_exclude", [])})
    t0 = time.time()
    found = []                                        # (source object, path, geometry object, colour)
    for s in srcs:
        doc = FreeCAD.openDocument(s); log("opened", s)
        ps, n_mesh = parts_of(doc, sel_data.get("standins", False))
        if n_mesh: log(f"{n_mesh} mesh objects left out (fc-viewer reads solids)")
        found += [(o, path, geo) for o, path, geo in ps]
    picked, rest = [], []
    for o, path, geo in found:
        keep, _ = sel.pick(o.Label, path)
        (picked if keep else rest).append((o, path, geo))
    if not picked: raise SystemExit(f"FAILED: the selection {os.environ['FCV_SELECT']} took no part")
    cap = int(os.environ.get("FCV_MAX_PARTS") or sel_data.get("max_parts") or MAX_PARTS)
    if len(picked) > cap:     # a GUI copy of 4,196 parts grew to 14.5 GB and was OOM-killed (LESSONS.md, 2026-12-03)
        raise SystemExit(f"FAILED: the selection took {len(picked)} parts, over the limit of {cap}: copying that many in "
                         f"one run can run the machine out of memory (raise max_parts / FCV_MAX_PARTS only where it fits)")
    shapes = {id(o): linkgeo.gshape(geo) for o, _, geo in picked}
    context = []
    if near > 0:
        boxes = [shapes[id(o)].BoundBox for o, _, _ in picked]
        for o, path, geo in rest:
            if near_ex.pick(o.Label, path)[0]: continue
            b = linkgeo.gshape(geo).BoundBox
            if any(box_gap(b, pb) <= near for pb in boxes):
                context.append((o, path, geo)); shapes[id(o)] = linkgeo.gshape(geo)
    log(f"{len(picked)} selected parts, {len(context)} near them (within {near:g} mm)")
    clip = sel_data.get("clip")
    if clip:                                          # context cut to a fixed box: the subject stays the view's size
        x0, x1, y0, y1, z0, z1 = clip
        cb = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, FreeCAD.Vector(x0, y0, z0))
        bb, n_cut = cb.BoundBox, 0
        for c in list(context):
            s = shapes[id(c[0])]
            if bb.isInside(s.BoundBox.getPoint(0)) and bb.isInside(s.BoundBox.getPoint(6)): continue
            cut = s.common(cb)
            if cut.isNull() or not cut.Solids: context.remove(c); continue
            shapes[id(c[0])] = cut; n_cut += 1
        log(f"clip {clip}: {n_cut} context parts cut to it, {len(context)} kept")
    new = FreeCAD.newDocument("fcv_extract")
    groups = {}

    def group(path):
        if not path: return None
        key = tuple(path)
        if key not in groups:
            g = new.addObject("App::Part", "Part"); g.Label = path[-1]
            up = group(path[:-1])
            if up is not None: up.addObject(g)
            groups[key] = g
        return groups[key]

    for o, path, geo in picked + context:
        f = new.addObject("Part::Feature", "Part"); f.Shape = shapes[id(o)]; f.Label = o.Label
        g = group(path)
        if g is not None: g.addObject(f)          # groups at the origin, so the global shape stays where it is
        app, tr = colour_of(o)
        if app is not None and FreeCAD.GuiUp:
            f.ViewObject.ShapeAppearance = app; f.ViewObject.Transparency = tr
    new.recompute()
    new.saveAs(out)
    mb = os.path.getsize(out) / 2 ** 20
    log(f"OK {out} {len(picked)}+{len(context)} parts, {mb:.1f} MB, {time.time() - t0:.0f} s"
        + ("" if FreeCAD.GuiUp else " (headless: no colours)"))


try: main()                                        # no __name__ guard: freecadcmd runs a script under another name
except SystemExit as e: log(e)
except Exception: log("FAILED\n" + traceback.format_exc())
finally:
    sys.stdout.flush(); os._exit(0)
