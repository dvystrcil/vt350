# Study step 4: swap the refined 9 mm donor into the lite-24 carriage (lite-25's swap, gantry copy only) and mesh-check it.
import FreeCAD, Part, Mesh, sys, time, traceback, collections
sys.path.insert(0, "/home/dan/Code/vt350-l90/platform/freecad")
from meshcheck import clean_mesh, report_text, mesh_report, shape_mesh
V = FreeCAD.Vector
OUT = "/tmp/claude-1000/s/690045214355/scratchpad/refine"
R_BOXES = [((-1.0, 1.5, -1.0), (12.5, 31.0, 13.6)), ((41.9, 1.5, -1.0), (55.4, 31.0, 13.6))]
L = open(OUT + "/swap89.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def tri(s): return sum(1 for f in s.Faces if len(f.Edges) == 3)
def rep(tag, s):
    say(f"{tag}: valid={s.isValid()} solids={len(s.Solids)} faces={len(s.Faces)} triangles={tri(s)} vol={s.Volume:.2f} "
        f"kinds={dict(collections.Counter(type(f.Surface).__name__ for f in s.Faces))}")
def matrix(rows, t):
    M = FreeCAD.Matrix()
    (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = rows
    M.A14, M.A24, M.A34 = t
    return M
def xf(sh, M): r = sh.copy(); r.transformShape(M, True); return r
try:
    doc = FreeCAD.openDocument("/home/dan/Documents/VT350/vt350-lite-89.FCStd"); say("opened lite-89")
    car = [o for o in doc.getObjectsByLabel("COMPOUND") if any(p.Label == "Carriage (1)" for p in o.InListRecursive)]
    say("candidates", len(car))
    o = car[0]; C = o.Shape.copy(); C.Placement = o.getGlobalPlacement()
    rep("lite-89 carriage C", C)
    cb = C.BoundBox
    M = matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)), (cb.XMin, cb.YMin, cb.ZMax))
    Rm = Part.makeCompound([xf(Part.makeBox(*(h[i]-l[i] for i in range(3)), V(*l)), M) for l, h in R_BOXES])
    outside = C.cut(Rm); rep("C outside the swap boxes", outside)
    don = xf(Part.read(OUT + "/donor_refined.step"), M)
    don = Part.makeCompound(don.Solids) if len(don.Solids) > 1 else don.Solids[0]
    rep("refined donor in model frame", don)
    for i, a in enumerate(outside.Solids):
        for j, d in enumerate(don.Solids):
            if not a.BoundBox.intersect(d.BoundBox): continue
            try:
                r = a.fuse(d); say(f"  pair {i}x{j}: null={r.isNull()} vol={0 if r.isNull() else r.Volume:.2f}")
            except Exception as e: say(f"  pair {i}x{j}: {e}")
    try:
        d0 = don.Solids[0]; ck = d0.check(True); say("donor check ok")
    except Exception as e: say("donor check:", str(e)[:400])
    try:
        g = outside.generalFuse([don]); say("generalFuse:", None if g[0].isNull() else (len(g[0].Solids), g[0].Volume))
    except Exception as e: say("generalFuse:", e)
    say("outside solids:", [round(x.Volume,1) for x in outside.Solids])
    main = outside.Solids[0]
    for d in don.Solids:
        main = main.fuse(d)
        say(f"  after fusing one pocket: null={main.isNull()} solids={len(main.Solids)} vol={main.Volume:.2f}")
    main = main.Solids[0] if len(main.Solids) == 1 else main
    C2 = Part.makeCompound([main] + list(outside.Solids[1:]))
    rep("swapped (fuse)", C2)
    C3 = C2.removeSplitter(); rep("swapped + refine", C3)
    C3 = C3.Solids[0] if len(C3.Solids) == 1 else C3
    for tag, s in (("swapped", C2), ("swapped+refine", C3)):
        m, (ld, ad), r, tried = clean_mesh(s, f"{OUT}/carriage89_{tag}.stl")
        say(f"MESH {tag}: deflection {ld}/{ad}: {report_text(r)}; tried {len(tried) if hasattr(tried,'__len__') else tried}")
    # the same check on lite-25's own way (raw triangle donor), for comparison
    m9 = Mesh.Mesh("/home/dan/Documents/VT350/downloads/upstream/madmax-6bf670d/Carriage_MGN12H_9mm.stl"); b = m9.BoundBox
    m9.translate(-b.XMin, -b.YMin, -b.ZMin)
    sh = Part.Shape(); sh.makeShapeFromMesh(m9.Topology, 0.05); raw = Part.Solid(Part.Shell(sh.Faces))
    if raw.Volume < 0: raw.reverse()
    Rs = Part.makeCompound([Part.makeBox(*(h[i]-l[i] for i in range(3)), V(*l)) for l, h in R_BOXES])
    draw = xf(raw.common(Rs), M)
    m25 = outside.Solids[0]
    for d in draw.Solids: m25 = m25.fuse(d)
    C25 = Part.makeCompound([m25.Solids[0] if len(m25.Solids)==1 else m25] + list(outside.Solids[1:])); rep("lite-25 way (raw donor)", C25)
    m, (ld, ad), r, tried = clean_mesh(C25, f"{OUT}/carriage89_lite25way.stl")
    say(f"MESH lite-25 way: deflection {ld}/{ad}: {report_text(r)}")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
