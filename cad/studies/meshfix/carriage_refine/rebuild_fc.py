# Study: rebuild the carriage = lite-24 carriage moved to lite-89's place + refined 9 mm donor, then lite-62/73's box cuts.
import FreeCAD, Part, sys, time, traceback
sys.path.insert(0, "/home/dan/Code/vt350-l90/platform/freecad")
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = "/tmp/claude-1000/s/690045214355/scratchpad/refine"
R_BOXES = [((-1.0, 1.5, -1.0), (12.5, 31.0, 13.6)), ((41.9, 1.5, -1.0), (55.4, 31.0, 13.6))]
L = open(OUT + "/rebuild.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def tri(s): return sum(1 for f in s.Faces if len(f.Edges) == 3)
def bb(s): b = s.BoundBox; return f"X {b.XMin:.3f}..{b.XMax:.3f} Y {b.YMin:.3f}..{b.YMax:.3f} Z {b.ZMin:.3f}..{b.ZMax:.3f}"
def carriage(path):
    d = FreeCAD.openDocument(path)
    o = [o for o in d.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in o.InListRecursive)][0]
    s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); return s
def xf(sh, M): r = sh.copy(); r.transformShape(M, True); return r
try:
    C24 = carriage("/home/dan/Documents/VT350/vt350-lite-24.FCStd"); C89 = carriage("/home/dan/Documents/VT350/vt350-lite-89.FCStd")
    m24 = max(C24.Solids, key=lambda s: s.Volume); m89 = max(C89.Solids, key=lambda s: s.Volume)
    say("lite-24 main", bb(m24), f"vol {m24.Volume:.2f}"); say("lite-89 main", bb(m89), f"vol {m89.Volume:.2f}")
    b24, b89 = m24.BoundBox, m89.BoundBox
    t = V(b89.XMin - b24.XMin, b89.YMin - b24.YMin, b89.ZMax - b24.ZMax); say(f"move {t}")
    # the swap in the lite-24 frame (as lite-25), then move
    cb = C24.BoundBox
    M = FreeCAD.Matrix(); (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = (1, 0, 0), (0, 0, 1), (0, -1, 0)
    M.A14, M.A24, M.A34 = cb.XMin, cb.YMin, cb.ZMax
    Rm = Part.makeCompound([xf(Part.makeBox(*(h[i]-l[i] for i in range(3)), V(*l)), M) for l, h in R_BOXES])
    don = xf(Part.read(OUT + "/donor_refined.step"), M)
    main = m24.cut(Rm); main = max(main.Solids, key=lambda s: s.Volume)
    for d in don.Solids: main = main.fuse(d)
    main = main.removeSplitter(); main = main.Solids[0] if len(main.Solids) == 1 else main
    main.translate(t)
    say(f"swapped+moved: valid {main.isValid()} solids {len(main.Solids)} vol {main.Volume:.2f} triangles {tri(main)}", bb(main))
    # what lite-89 lacks outside the pockets = the later cuts
    Rm89 = Rm.copy(); Rm89.translate(t)
    D = main.cut(m89).cut(Rm89)
    say(f"material lite-89 lacks (outside pockets): {D.Volume:.3f} mm3 in {len(D.Solids)} solids")
    for s in sorted(D.Solids, key=lambda s: -s.Volume)[:12]:
        say(f"   {s.Volume:9.3f} faces {len(s.Faces):3d}", bb(s))
    E = m89.cut(main).cut(Rm89); say(f"material lite-89 has that the rebuild lacks: {E.Volume:.3f} mm3")
    # the two box cuts: trim plane at lite-89's lowest Z; Beacon ceiling box = bounding box of the leftovers above it
    zt = b89.ZMin
    big = 500
    trim = Part.makeBox(2*big, 2*big, big, V(b89.XMin - big, b89.YMin - big, zt - big))
    above = D.cut(trim)
    say(f"leftover above the trim plane z={zt:.3f}: {above.Volume:.3f} mm3 in {len(above.Solids)} solids")
    knives = [trim]
    for s in above.Solids:
        if s.Volume < 0.01: continue
        b = s.BoundBox; e = 0.001
        knives.append(Part.makeBox(b.XLength + 2*e, b.YLength + 2*e, b.ZLength + 2*e, V(b.XMin - e, b.YMin - e, b.ZMin - e)))
        say(f"   ceiling box {bb(s)} vol {s.Volume:.3f} (box {b.XLength*b.YLength*b.ZLength:.3f})")
    C90 = main
    for k in knives: C90 = C90.cut(k)
    C90 = C90.removeSplitter(); C90 = max(C90.Solids, key=lambda s: s.Volume)
    say(f"rebuilt: valid {C90.isValid()} vol {C90.Volume:.2f} (lite-89 {m89.Volume:.2f}) triangles {tri(C90)} faces {len(C90.Faces)}")
    d1 = C90.cut(m89).Volume; d2 = m89.cut(C90).Volume
    d1o = C90.cut(m89).cut(Rm89).Volume; d2o = m89.cut(C90).cut(Rm89).Volume
    say(f"rebuilt vs lite-89: +{d1:.3f} / -{d2:.3f} mm3 overall; outside the pockets +{d1o:.3f} / -{d2o:.3f}")
    full = Part.makeCompound([C90] + [s for s in C89.Solids if s is not m89 and s.Volume < 100])
    m, (ld, ad), r, tried = clean_mesh(C90, OUT + "/carriage_rebuilt.stl")
    say(f"MESH rebuilt main: {ld}/{ad}: {report_text(r)}")
    C90.exportStep(OUT + "/carriage_rebuilt.step")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
