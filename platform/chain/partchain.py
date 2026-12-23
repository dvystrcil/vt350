# partchain: one FreeCAD project through the print chain (vt350#450). By hand: platform/chain/partchain.sh <project.FCStd>.
# Generic: any project, any FDM printer; every size comes from the print profile. The rules: ../freecad/PRINT-RULES.md.
#
#   1 rebuild   open the project, rebuild every feature from its sketches; stop at one with an error
#   2 note      read each part's print note (print direction, loads, fits, exceptions)
#   3 prepare   add the points on lying bores (teardrop.py) and the print chamfers (printchamfer.py)
#   4 check     printcheck.py, how the printer will lay it down (layers.py), and pieces that start in mid-air (floating.py)
#   5 write     <part>.step, <part>.stl turned so it lies as printed, and <part>.receipt.json (receipt.py)
#
#   import partchain as ch
#   receipts = ch.run("bracket.FCStd", notes, profile, "out")      # notes(label, only) -> the note, or None
#
# A part is a PartDesign Body. A project without one: each finished solid nothing else uses. Such a solid can't be
# rebuilt, so it gets a warning; one made of flat facets (an STL turned into a solid) is refused, because its bores aren't
# round any more and no helper can see them. An STL or STEP has one way in: turn it into a project first.
# Never saves the project. A part with failures still gets its STEP, STL and receipt, to look at, unless it can't be built.
import FreeCAD, Part, hashlib, json, os, sys, traceback

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.join(_HERE, "../freecad")]
import floating, layers, meshcheck, printcheck as pk, printchamfer as pc, printnote as pn, receipt as rc, teardrop as td

V = FreeCAD.Vector
FACET_DEG, FACET_EDGES = (1.0, 25.0), 12      # flat faces meeting this gently, this many times: a curve cut into facets


def _f(rule, text, at=None): return dict(rule=rule, text=text, at=list(at) if at else None)
def _sha(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()


def rebuild(doc):
    """rebuild everything; -> [problem]"""
    for o in doc.Objects: o.touch()
    doc.recompute()
    return [f"{o.Label}: {o.getStatusString()}" for o in doc.Objects if "Invalid" in o.State or not o.isValid()]


def parts(doc):
    """[(object, has a history)]: the bodies, else the solids nothing else uses"""
    b = [o for o in doc.Objects if o.isDerivedFrom("PartDesign::Body") and o.Group]
    if b: return [(o, True) for o in b]
    return [(o, not o.TypeId == "Part::Feature") for o in doc.Objects
            if o.isDerivedFrom("Part::Feature") and not o.isDerivedFrom("Sketcher::SketchObject") and o.Shape.Solids and not o.InList]


def loose(body):
    """the sketches of a body that aren't fully constrained"""
    return [o.Label for o in body.Group if o.isDerivedFrom("Sketcher::SketchObject") and not getattr(o, "FullyConstrained", True)]


def facets(sh):
    """edges between flat faces that meet at a few degrees"""
    n = 0
    for e in sh.Edges:
        fs = sh.ancestorsOfType(e, Part.Face)
        if len(fs) != 2 or not all(isinstance(f.Surface, Part.Plane) for f in fs): continue
        a = fs[0].normalAt(0, 0).getAngle(fs[1].normalAt(0, 0)) * 57.29578
        n += FACET_DEG[0] < min(a, 180 - a) < FACET_DEG[1]
    return n


def prepare(sh, up, note, profile):
    """the part as printed: points, then chamfers. The note's exceptions stay as drawn, and an edge or a bore the
    designer already treated isn't treated twice. -> (shape, info)"""
    ex = dict(exceptions=note.get("exceptions", []))
    t = {k: float(profile["teardrop"][k]) for k in ("flank_deg", "apex", "overhang_deg")}; c = profile["chamfer"]
    need = {(tuple(b["centre"]), b["r"]) for b in td.missing(sh, up, **t)}
    near = lambda p, q: V(*p).distanceToPoint(V(*q)) < 0.05
    skip = lambda ctr, a, r: pn.excepted(ex, "bore", tuple(ctr)) or not any(near(q, tuple(ctr)) and abs(s - r) < 0.02 for q, s in need)
    new, rep = td.teardrop(sh, up, exclude=skip, **t)
    def leave(e):
        inf = pc._edge_info(new, e)
        return (inf is not None and inf[5] <= 60) or pn.excepted(ex, "bed", tuple(pc._midv(e)))
    choice, top = pn.top_chamfer(note, profile); out, info = pc.chamfer(new, up, float(c["first_layer"]), top, float(c["top_step"]), leave=leave, exact=choice == "bed")
    did = dict(points=len(need) - sum(pn.excepted(ex, "bore", q) for q, _ in need), bed_chamfers=info["bottom"], top_chamfers=info["top"],
                     left_sharp=len(info["skipped"]), chamfers_refused=len(info.get("failed", [])))
    # only for a note that makes the choice: a note without one gives the same receipt as before there was a choice
    if "top_chamfer" in note: did["top_chamfer"] = dict(choice=choice, size=top, smaller=sum(k == "top" for k, *_ in info["reduced"]))
    return out, did


def as_printed(sh, up):
    """the placement that puts the part on the bed: up is +Z, the lowest point at 0, the middle at X0 Y0"""
    s = sh.copy(); s.Placement = FreeCAD.Placement(V(), FreeCAD.Rotation(up, V(0, 0, 1))).multiply(s.Placement)
    b = s.optimalBoundingBox(); m = V(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin)
    return FreeCAD.Placement(m, FreeCAD.Rotation(up, V(0, 0, 1)))


def one(o, history, label, note, profile, out, name):
    """one part's receipt; writes its files"""
    r = dict(version=rc.VERSION, part=label, note=note, profile=rc.used(profile), freecad=".".join(FreeCAD.Version()[:3]), fails=[], warns=[], result="FAILED")
    sh = o.Shape.copy(); r["drawn_volume"] = round(sh.Volume, 3)
    if note is None: r["fails"].append(_f("note", "no print note: make one with partchain.sh --init")); return r
    if len(sh.Solids) != 1 or not sh.isValid(): r["fails"].append(_f("rebuild", f"one valid solid, please: {len(sh.Solids)} solids, valid {sh.isValid()}")); return r
    if len(sh.Solids) == 1: sh = sh.Solids[0]
    if not history: r["warns"].append(_f("source", "a finished solid, no sketches: it can't be changed or rebuilt"))
    else: r["warns"] += [_f("source", f"sketch {s}: not fully constrained, so a rebuild may move it") for s in (loose(o) if hasattr(o, "Group") else [])]
    n = facets(sh)
    if n >= FACET_EDGES: r["fails"].append(_f("source", f"its curves are flat facets ({n} edges), from an STL: no helper can see its bores. Draw it again with real circles")); return r
    try: up = V(*note["up"]); up.normalize()
    except Exception: r["fails"] += [_f("note", p) for p in pn.problems(note)]; return r
    new, r["prepared"] = prepare(sh, up, note, profile)
    got = pk.check(new, note, profile); r["fails"] += got["fails"]; r["warns"] += got["warns"]
    r["warns"] += [f for f in layers.check(new, up, profile) if not pn.excepted(note, f["rule"], f["at"])]
    pl = as_printed(new, up); done = new.copy(); done.Placement = pl.multiply(done.Placement); b = done.optimalBoundingBox()
    r["measured"] = dict(volume=round(done.Volume, 3), area=round(done.Area, 3), size=[round(x, 3) for x in (b.XLength, b.YLength, b.ZLength)])
    os.makedirs(out, exist_ok=True); stl = os.path.join(out, name + ".stl")
    done.exportStep(os.path.join(out, name + ".step")); mesh, _, mr, _ = meshcheck.clean_mesh(done, stl)
    if not mr["ok"]: r["fails"].append(_f("mesh", f"the STL isn't clean: {meshcheck.report_text(mr)}"))
    back = pl.inverse(); pts, tris = mesh.Topology
    for z, (x0, x1, y0, y1), _n in floating.floating_starts([tuple(p) for p in pts], tris):
        at = tuple(round(c, 2) for c in back.multVec(V((x0 + x1) / 2, (y0 + y1) / 2, z)))
        if not pn.excepted(note, "air", at): r["fails"].append(_f("air", f"starts in mid-air, {z:.1f} above the bed: build the part up to it", at))
    r["fails"] = [dict(f, at=list(f["at"]) if f.get("at") else None) for f in r["fails"]]; r["warns"] = [dict(f, at=list(f["at"]) if f.get("at") else None) for f in r["warns"]]
    r["stl_sha256"] = _sha(stl); r["result"] = "FAILED" if r["fails"] else "OK"
    return r


def run(path, notes, profile, out):
    """[receipt], one per part, each also written to out/<name>.receipt.json"""
    stem = os.path.splitext(os.path.basename(path))[0]; src = dict(project=os.path.basename(path), project_sha256=_sha(path))
    doc = FreeCAD.openDocument(path, True); got = []
    try:
        bad = rebuild(doc); ps = parts(doc)
        if bad or not ps:
            text = [_f("rebuild", f"doesn't rebuild: {b}") for b in bad] or [_f("rebuild", "no part in it: no body and no solid")]
            return [dict(src, version=rc.VERSION, part=stem, fails=text, warns=[], result="FAILED")]
        for o, h in ps:
            name = stem if len(ps) == 1 else f"{stem}-{o.Label}".replace("/", "_")
            r = json.loads(json.dumps(dict(src, **one(o, h, o.Label, notes(o.Label, len(ps) == 1), profile, out, name)))); got.append(r)
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, name + ".receipt.json"), "w") as f: json.dump(r, f, indent=1); f.write("\n")
    finally: FreeCAD.closeDocument(doc.Name)
    return got


def report(rs):
    """the lines a person reads; the last one is the result"""
    out = []
    for r in rs:
        out.append(f"{r['part']}: {r['result']}")
        if r.get("prepared"):
            t = r["prepared"].get("top_chamfer"); size = f" ({t['size']:g} mm, " + ("the same as the bed side" if t["choice"] == "bed" else "the printer's size") + (f"; {t['smaller']} smaller for lack of room" if t["smaller"] else "") + ")" if t else ""
            out.append("  added " + ", ".join(f"{v} {k.replace('_', ' ')}" + (size if k == "top_chamfers" else "") for k, v in r["prepared"].items() if k != "top_chamfer"))
        if r.get("measured"): out.append("  size {} x {} x {} mm as printed, {:.1f} cm3".format(*r["measured"]["size"], r["measured"]["volume"] / 1000))
        for k, key in (("FAIL", "fails"), ("warn", "warns")):
            out += [f"  {k} {f['rule']:<8}{f['text']}" + (f"  at {tuple(f['at'])}" if f.get("at") else "") for f in r[key]]
    bad = sum(r["result"] != "OK" for r in rs)
    return out + [f"partchain: {'FAILED' if bad or not rs else 'OK'} {len(rs)} part(s), {bad} with failures"]


if os.environ.get("PARTCHAIN_PROJECT"):                           # run by partchain.sh (freecadcmd has no real __main__)
    E = os.environ; path = E["PARTCHAIN_PROJECT"]
    def _note(label, only):
        p = os.path.splitext(path)[0] + ("" if only else f"-{label}") + ".print.json"
        return pn.load(p) if os.path.isfile(p) else None
    try: lines = report(run(path, _note, rc.load(E["PARTCHAIN_PROFILE"]), E["PARTCHAIN_OUT"]))
    except Exception as e: traceback.print_exc(file=sys.stdout); lines = [f"partchain: FAILED: {type(e).__name__}: {e}"]
    print("\n".join(lines)); sys.stdout.flush(); os._exit(0 if lines[-1].startswith("partchain: OK") else 1)
