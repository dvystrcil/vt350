# #357: cross-sections of the 9 mm STL mesh and the 9 mm STEP solid at the belt-pocket corners (STEP frame).
import FreeCAD, Part, Mesh, time, traceback
V = FreeCAD.Vector
UP = "/home/dan/Documents/VT350/downloads/upstream"
OUT = "/tmp/claude-1000/s/746466419453/scratchpad"
L = open(OUT + "/corner_sections.log", "w")
def say(*a): L.write(" ".join(str(x) for x in a) + "\n"); L.flush()
try:
    S = Part.read(OUT + "/9mm_step.step").Solids[0]; sb = S.optimalBoundingBox(True, False)
    S6 = Part.read(OUT + "/6mm_step.step").Solids[0]
    m = Mesh.Mesh(UP + "/madmax-6bf670d/Carriage_MGN12H_9mm.stl")
    M = FreeCAD.Matrix(); M.A22 = -1; M.A33 = -1; m.transform(M)
    b = m.BoundBox; m.translate(sb.Center.x - b.Center.x, sb.Center.y - b.Center.y, sb.Center.z - b.Center.z)
    say("mesh bb", m.BoundBox, "step bb", sb)
    ZS = [-0.1, -0.3, -0.5, -0.7, -0.85, -1.0, -1.5, -2.0, -2.3, -2.5, -3.0]
    secs = m.crossSections([(V(0, 0, z), V(0, 0, 1)) for z in ZS], 1e-4, True)
    for (x0, x1), (y0, y1), tag in (((22.0, 27.3), (3.0, 14.5), "+X+Y"), ((22.0, 27.3), (-14.5, -3.0), "+X-Y"),
                                    ((-27.3, -22.0), (3.0, 14.5), "-X+Y"), ((-27.3, -22.0), (-14.5, -3.0), "-X-Y")):
        say(f"==== corner {tag}")
        for z, sec in zip(ZS, secs):
            # STL: points of the section polylines inside the corner window
            pts = sorted({(round(p.x, 2), round(p.y, 2)) for poly in sec for p in poly if x0 <= p.x <= x1 and y0 <= p.y <= y1})
            ys = sorted({p[1] for p in pts})
            # STEP: section edges' vertices in the window
            def stepsec(Sx):
                w = Sx.slice(V(0, 0, 1), z); q = set()
                for wi in w:
                    for e in wi.Edges:
                        for v in e.Vertexes:
                            if x0 <= v.X <= x1 and y0 <= v.Y <= y1: q.add((round(v.X, 2), round(v.Y, 2)))
                return sorted({p[1] for p in q})
            say(f"  z {z:5.2f}: STL y-breaks {ys[:14]}")
            say(f"           STEP9 y-breaks {stepsec(S)[:14]}")
            say(f"           STEP6 y-breaks {stepsec(S6)[:14]}")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
