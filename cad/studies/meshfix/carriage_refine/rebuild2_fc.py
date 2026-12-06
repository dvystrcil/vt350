# Study v2: lite-24 carriage + refined donor (all pieces kept), moved to lite-89's place, then lite-62's trim plane and
# lite-73's Beacon-ceiling box (the Beacon board footprint, 0.30 deep under its lite-89 top), compared by point sampling.
import FreeCAD, Part, sys, time, traceback, random
sys.path.insert(0, "/home/dan/Code/vt350-l90/platform/freecad")
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = "/tmp/claude-1000/s/690045214355/scratchpad/refine"
R_BOXES = [((-1.0, 1.5, -1.0), (12.5, 31.0, 13.6)), ((41.9, 1.5, -1.0), (55.4, 31.0, 13.6))]
L = open(OUT + "/rebuild2.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def tri(s): return sum(1 for f in s.Faces if len(f.Edges) == 3)
def bb(s): b = s.BoundBox; return f"X {b.XMin:.3f}..{b.XMax:.3f} Y {b.YMin:.3f}..{b.YMax:.3f} Z {b.ZMin:.3f}..{b.ZMax:.3f}"
def xf(sh, M): r = sh.copy(); r.transformShape(M, True); return r
def gshape(o): s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); return s
try:
    d24 = FreeCAD.openDocument("/home/dan/Documents/VT350/vt350-lite-24.FCStd")
    C24 = gshape([o for o in d24.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in o.InListRecursive)][0])
    d89 = FreeCAD.openDocument("/home/dan/Documents/VT350/vt350-lite-89.FCStd")
    C89 = gshape([o for o in d89.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in o.InListRecursive)][0])
    bea = [o for o in d89.Objects if o.Label.startswith("Beacon RevH") and o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()]
    say("Beacon candidates:", [(o.Label, bb(gshape(o))) for o in bea][:4])
    m24 = max(C24.Solids, key=lambda s: s.Volume); m89 = max(C89.Solids, key=lambda s: s.Volume)
    b24, b89 = m24.BoundBox, m89.BoundBox
    t = V(b89.XMin - b24.XMin, b89.YMin - b24.YMin, b89.ZMax - b24.ZMax); say(f"move {t}")
    cb = C24.BoundBox
    M = FreeCAD.Matrix(); (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = (1, 0, 0), (0, 0, 1), (0, -1, 0)
    M.A14, M.A24, M.A34 = cb.XMin, cb.YMin, cb.ZMax
    Rm = Part.makeCompound([xf(Part.makeBox(*(h[i]-l[i] for i in range(3)), V(*l)), M) for l, h in R_BOXES])
    don = xf(Part.read(OUT + "/donor_refined.step"), M)
    cut = m24.cut(Rm); say(f"m24 - R: {len(cut.Solids)} solids {[round(s.Volume,2) for s in cut.Solids]}")
    main = cut.Solids[0]
    for s in cut.Solids[1:] + don.Solids:
        main = main.fuse(s)
    main = main.removeSplitter()
    say(f"swapped: solids {len(main.Solids)} vol {main.Volume:.2f} (lite-25 log: 16885.0 incl. supports {C24.Volume - m24.Volume:.2f})")
    main.translate(t)
    zt = b89.ZMin
    trim = Part.makeBox(400, 400, 200, V(b89.XMin - 200, b89.YMin - 200, zt - 200))
    a = main.Volume; main = main.cut(trim); say(f"lite-62 trim below z {zt:.3f}: removed {a - main.Volume:.2f} (log 105.24)")
    # Beacon board = the Beacon's solid whose top is highest under the carriage pocket; use the whole Beacon's top face footprint
    bs = gshape(bea[0]); bt = bs.BoundBox
    board = [s for s in bs.Solids if abs(s.BoundBox.ZMax - bt.ZMax) < 1e-3]
    fb = Part.makeCompound(board).BoundBox if board else bt
    say(f"Beacon top {bt.ZMax:.3f}, board footprint X {fb.XMin:.3f}..{fb.XMax:.3f} Y {fb.YMin:.3f}..{fb.YMax:.3f}")
    CUT = Part.makeBox(fb.XLength, fb.YLength, 0.30 + 0.02, V(fb.XMin, fb.YMin, fb.ZMax - 0.30 - 0.01))
    a = main.Volume; main = main.cut(CUT); say(f"lite-73 ceiling box: removed {a - main.Volume:.3f} (lite-73 ~25)")
    main = main.removeSplitter(); main = main.Solids[0] if len(main.Solids) == 1 else main
    say(f"REBUILT: valid {main.isValid()} solids {len(main.Solids)} vol {main.Volume:.2f} (lite-89 main {m89.Volume:.2f}) "
        f"faces {len(main.Faces)} triangles {tri(main)}", bb(main))
    # point sampling vs lite-89 outside the pockets
    Rm89 = Rm.copy(); Rm89.translate(t)
    random.seed(90); bad = []; n = 0; b = b89
    while n < 4000:
        p = V(random.uniform(b.XMin, b.XMax), random.uniform(b.YMin, b.YMax), random.uniform(b.ZMin, b.ZMax))
        if Rm89.isInside(p, 1e-6, True): continue
        n += 1
        if main.isInside(p, 1e-4, True) != m89.isInside(p, 1e-4, True):
            if min(main.distToShape(Part.Vertex(p))[0], m89.distToShape(Part.Vertex(p))[0]) > 0.02: bad.append(p)
    say(f"outside the pockets: {len(bad)} of {n} sample points disagree with lite-89", [tuple(round(c,2) for c in p) for p in bad[:8]])
    m, (ld, ad), r, tried = clean_mesh(main, OUT + "/carriage_rebuilt.stl")
    say(f"MESH rebuilt: {ld}/{ad}: {report_text(r)}")
    main.exportStep(OUT + "/carriage_rebuilt.step")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
