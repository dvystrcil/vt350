# Study v3 (#357, 2026-12-06): the 9 mm-belt carriage rebuilt with a real B-rep donor, the owner's Fusion export of
# MadMax_Core_Configured_v11 row MGN12H-DB-9mm (not in git: upstream's licence).
#   lite-24 carriage (andrewmcgr's Beacon remix of the 6 mm carriage, a B-rep) - R + (donor n R)      = lite-25's swap
#   moved to lite-89's pose (the transform measured on vertices, not boxes)
#   lite-62's trim plane (the lowest point of lite-89's carriage) and lite-73's Beacon ceiling cut (the board solid, as
#   lite73_dav.py picks it: the largest footprint under 3 mm thick; 0.30 deeper)
# Compared with lite-89 by point sampling outside the swap boxes, and meshed with meshcheck.clean_mesh.
#   DONOR=<step, in the STEP export's frame> OUT=<dir> heavy-run.sh $APP freecadcmd $PWD/.../rebuild3_fc.py
import FreeCAD, Part, os, sys, time, traceback, random
REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350-l90")
sys.path.insert(0, REPO + "/platform/freecad")
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = os.environ.get("OUT", "/tmp")
DONOR = os.environ["DONOR"]
MODELS = "/home/dan/Documents/VT350"
R_BOXES = [((-1.0, 1.5, -1.0), (12.5, 31.0, 13.6)), ((41.9, 1.5, -1.0), (55.4, 31.0, 13.6))]   # lite-25, STL frame
BEACON_UP = 0.30                                                                                # lite-73
L = open(OUT + "/rebuild3.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def bb(b): return f"X {b.XMin:.3f}..{b.XMax:.3f} Y {b.YMin:.3f}..{b.YMax:.3f} Z {b.ZMin:.3f}..{b.ZMax:.3f}"
def xf(sh, M): r = sh.copy(); r.transformShape(M, True); return r
def gshape(o): s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); return s
def tight(s):
    try: return s.optimalBoundingBox(True, False)
    except Exception: return s.BoundBox
def carriage(doc):
    return [o for o in doc.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in o.InListRecursive)][0]
try:
    d24 = FreeCAD.openDocument(MODELS + "/vt350-lite-24.FCStd"); C24 = gshape(carriage(d24))
    d89 = FreeCAD.openDocument(MODELS + "/vt350-lite-89.FCStd"); o89 = carriage(d89); C89 = gshape(o89)
    say("lite-24 carriage solids", [round(s.Volume, 2) for s in C24.Solids], bb(tight(C24)))
    say("lite-89 carriage solids", [round(s.Volume, 2) for s in C89.Solids], bb(tight(C89)))
    # STL frame -> lite-24 model frame (lite25_carriage_9mm.py's "proper" frame)
    cb = tight(C24)
    M = FreeCAD.Matrix(); (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = (1, 0, 0), (0, 0, 1), (0, -1, 0)
    M.A14, M.A24, M.A34 = cb.XMin, cb.YMin, cb.ZMax
    # donor: STEP frame -> STL frame (diag(1,-1,-1), bounding-box minimum at 0) -> model
    D = Part.read(DONOR); D = D.Solids[0] if len(D.Solids) == 1 else D
    F = FreeCAD.Matrix(); F.A22 = -1; F.A33 = -1; D = xf(D, F); db = tight(D); D.translate(V(-db.XMin, -db.YMin, -db.ZMin))
    say("donor in STL frame", round(D.Volume, 2), bb(tight(D)), "valid", D.isValid())
    Rm = Part.makeCompound([xf(Part.makeBox(*(h[i] - l[i] for i in range(3)), V(*l)), M) for l, h in R_BOXES])
    DR = xf(D, M).common(Rm)
    say("donor n R", round(DR.Volume, 2), "solids", len(DR.Solids))
    # the swap, per solid (as lite-25)
    out = []
    for so in C24.Solids:
        if so.BoundBox.intersect(Rm.BoundBox) and so.common(Rm).Volume > 1e-6:
            cut = so.cut(Rm); say(f"  solid {so.Volume:.2f} - R: pieces {[round(s.Volume, 2) for s in cut.Solids]}")
            new = cut.fuse(DR)
            try: new = new.removeSplitter()
            except Exception as e: say("  removeSplitter failed after the swap, kept unrefined:", e)
            say(f"  + donor: pieces {[round(s.Volume, 2) for s in new.Solids]}")
            out += new.Solids
        else: out.append(so); say(f"  solid {so.Volume:.2f} untouched (outside R)")
    N = Part.makeCompound(out)
    # lite-24 -> lite-89 pose: a translation (lite-26/78/80 moved the carriage); measured on the largest solid's box top
    m24 = max(C24.Solids, key=lambda s: s.Volume); m89 = max(C89.Solids, key=lambda s: s.Volume)
    b24, b89 = tight(m24), tight(m89)
    t = V(b89.XMin - b24.XMin, b89.YMin - b24.YMin, b89.ZMax - b24.ZMax); say("move", t)
    # verify the move on vertices above the trim/ceiling zone and outside R
    Rm89 = Rm.copy(); Rm89.translate(t)
    pts = [v.Point + t for v in m24.Vertexes if v.Point.z + t.z > b89.ZMin + 14 and not Rm89.isInside(v.Point + t, 0.3, True)]
    random.seed(24); pts = random.sample(pts, min(200, len(pts)))
    dd = sorted(m89.distToShape(Part.Vertex(p))[0] for p in pts)
    say(f"move check: {len(pts)} lite-24 vertices on lite-89's carriage: median {dd[len(dd)//2]:.5f} max {dd[-1]:.5f}")
    N.translate(t)
    trim = Part.makeBox(400, 400, 200, V(b89.XMin - 200, b89.YMin - 200, b89.ZMin - 200))
    a = N.Volume; N = N.cut(trim); say(f"lite-62 trim below z {b89.ZMin:.3f}: removed {a - N.Volume:.2f} (lite-62 log 105.24)")
    bea = [o for o in d89.Objects if o.Label.startswith("Beacon RevH") and o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()]
    BS = gshape(bea[0])
    board = max(BS.Solids, key=lambda x: x.BoundBox.XLength * x.BoundBox.YLength * (x.BoundBox.ZLength < 3))
    bt = tight(board); say("Beacon board", bb(bt), "gap board top -> lite-89 carriage", round(board.distToShape(C89)[0], 4))
    CUT = Part.makeBox(bt.XLength, bt.YLength, BEACON_UP + 0.02, V(bt.XMin, bt.YMin, bt.ZMax - BEACON_UP - 0.01))
    a = N.Volume; N = N.cut(CUT); say(f"lite-73 ceiling: removed {a - N.Volume:.3f}")
    def refine(s):
        try: return s.removeSplitter()
        except Exception as e: say("  removeSplitter failed:", e); return s
    sols = [refine(s) for s in N.Solids]
    sols = [s.Solids[0] if hasattr(s, "Solids") and len(s.Solids) == 1 else s for s in sols]
    N = Part.makeCompound(sols)
    say(f"REBUILT: valid {N.isValid()} solids {[round(s.Volume, 2) for s in N.Solids]} vol {N.Volume:.2f} (lite-89 {C89.Volume:.2f}) "
        f"faces {len(N.Faces)}", bb(tight(N)))
    random.seed(90); bad = []; n = 0; b = b89; badR = 0; nR = 0
    while n < 3000:
        p = V(random.uniform(b.XMin, b.XMax), random.uniform(b.YMin, b.YMax), random.uniform(b.ZMin, b.ZMax))
        inR = Rm89.isInside(p, 1e-6, True)
        if inR: nR += 1
        else: n += 1
        if N.isInside(p, 1e-4, True) != C89.isInside(p, 1e-4, True):
            if min(N.distToShape(Part.Vertex(p))[0], C89.distToShape(Part.Vertex(p))[0]) > 0.05:
                if inR: badR += 1
                else: bad.append(p)
    say(f"outside R: {len(bad)} of {n} points disagree with lite-89", [tuple(round(c, 2) for c in p) for p in bad[:10]])
    say(f"inside R: {badR} of {nR} points disagree with lite-89 (the donor's own differences)")
    main = max(N.Solids, key=lambda s: s.Volume)
    _, (ld, ad), r, tried = clean_mesh(main, OUT + "/carriage_rebuilt3.stl")
    say(f"MESH main solid {ld}/{ad}: {report_text(r)}")
    N.exportStep(OUT + "/carriage_rebuilt3.step")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
