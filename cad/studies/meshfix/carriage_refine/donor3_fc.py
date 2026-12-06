# #357 donor v3: STEP export + every piece of upstream's 9 mm STL (refined) the export lacks inside lite-25's swap boxes
# (fuzzy boolean), accepted only if every STL section point in the boxes lies on the donor's section.
import FreeCAD, Part, Mesh, sys, time, traceback
sys.path.insert(0, "/home/dan/Code/vt350-l90/platform/freecad")
from meshcheck import clean_mesh, report_text
V = FreeCAD.Vector
OUT = "/tmp/claude-1000/s/746466419453/scratchpad"
L = open(OUT + "/donor3.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def bb(b): return f"X {b.XMin:.2f}..{b.XMax:.2f} Y {b.YMin:.2f}..{b.YMax:.2f} Z {b.ZMin:.2f}..{b.ZMax:.2f}"
try:
    S = Part.read(OUT + "/9mm_step.step").Solids[0]; sb = S.optimalBoundingBox(True, False)
    R = Part.read("/tmp/claude-1000/s/690045214355/scratchpad/refine/carriage9_refined.step"); R = R.Solids[0]
    M = FreeCAD.Matrix(); M.A22 = -1; M.A33 = -1; R.transformShape(M, True)
    R.translate(sb.Center - R.optimalBoundingBox(True, False).Center)
    # lite-25's swap boxes in this frame: STL X -1..12.5 / 41.9..55.4 -> -28.2..-14.7 / 14.7..28.2; Y 1.5..31 -> 14.5..-15
    BX = [Part.makeBox(13.5, 29.5, 14.6, V(x0, -15.0, -13.6)) for x0 in (-28.2, 14.7)]
    extras = []
    for fz in (0.0, 0.005, 0.02):
        extras = []
        for B in BX:
            e = R.common(B).cut(S, fz) if fz else R.common(B).cut(S)
            ps = [s for s in e.Solids if s.Volume > 0.2]
            say(f"fuzzy {fz}: box {bb(B.BoundBox)}: STL-only {e.Volume:.2f} in {len(e.Solids)} solids; kept {[(round(s.Volume, 2), bb(s.BoundBox)) for s in ps]}")
            extras += ps
        say(f"fuzzy {fz}: kept total {sum(s.Volume for s in extras):.2f}")
        if extras and fz: break
    D = S.fuse(extras).removeSplitter(); D = D.Solids[0] if len(D.Solids) == 1 else D
    say(f"donor: valid {D.isValid()} solids {len(D.Solids)} vol {D.Volume:.2f} (STL {R.Volume:.2f}, STEP {S.Volume:.2f}) faces {len(D.Faces)}")
    m = Mesh.Mesh("/home/dan/Documents/VT350/downloads/upstream/madmax-6bf670d/Carriage_MGN12H_9mm.stl")
    m.transform(M); b = m.BoundBox; m.translate(sb.Center.x - b.Center.x, sb.Center.y - b.Center.y, sb.Center.z - b.Center.z)
    inb = lambda p: 14.7 <= abs(p.x) <= 28.2 and -15 <= p.y <= 14.5
    tot = 0
    for z in (-0.1, -0.3, -0.5, -0.7, -0.85, -1.0, -1.25, -1.5, -2.0, -2.3, -2.6, -3.0, -4.0, -6.0, -8.0, -10.0, -12.0, -12.5):
        sec = m.crossSections([(V(0, 0, z), V(0, 0, 1))], 1e-4, True)[0]
        ed = Part.makeCompound([e for w in D.slice(V(0, 0, 1), z) for e in w.Edges])
        pts = [p for poly in sec for p in poly if inb(p)]
        far = [(round(p.x, 2), round(p.y, 2), round(d, 3)) for p in pts for d in [ed.distToShape(Part.Vertex(p))[0]] if d > 0.08]
        tot += len(far)
        say(f"  z {z}: {len(pts)} STL section points in the boxes, {len(far)} > 0.08 off the donor {far[:6]}")
    say(f"SECTIONS: {tot} STL points off the donor in the boxes")
    _, (ld, ad), r, tried = clean_mesh(D, OUT + "/donor9_v3.stl")
    say(f"MESH {ld}/{ad}: {report_text(r)}")
    D.exportStep(OUT + "/donor9_v3.step"); say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
