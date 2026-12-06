# Study: upstream Carriage_MGN12H_9mm.stl -> shape -> solid -> refine (removeSplitter), whole part and lite-25's pocket boxes.
import FreeCAD, Part, Mesh, time, traceback, collections
UP = "/home/dan/Documents/VT350/downloads/upstream/madmax-6bf670d"
OUT = "/tmp/claude-1000/s/690045214355/scratchpad/refine"
R_BOXES = [((-1.0, 1.5, -1.0), (12.5, 31.0, 13.6)), ((41.9, 1.5, -1.0), (55.4, 31.0, 13.6))]
L = open(OUT + "/refine.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def kinds(s):
    c = collections.Counter(type(f.Surface).__name__ for f in s.Faces); return dict(c)
def tri_faces(s):  # planar faces that are still single triangles
    return sum(1 for f in s.Faces if len(f.Edges) == 3 and type(f.Surface).__name__ == "Plane")
def rep(tag, s):
    say(f"{tag}: valid={s.isValid()} solids={len(s.Solids)} faces={len(s.Faces)} still-triangles={tri_faces(s)} "
        f"vol={s.Volume:.3f} kinds={kinds(s)}")
try:
    m = Mesh.Mesh(UP + "/Carriage_MGN12H_9mm.stl"); b = m.BoundBox
    m.translate(-b.XMin, -b.YMin, -b.ZMin)
    say(f"mesh facets={m.CountFacets} vol={m.Volume:.3f} solid={m.isSolid()} nonmanifold={m.hasNonManifolds()} selfint={m.hasSelfIntersections()}")
    sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05)
    raw = Part.Solid(Part.Shell(sh.Faces))
    if raw.Volume < 0: raw.reverse()
    rep("raw solid (lite-25)", raw)
    ref = raw.removeSplitter(); rep("refined whole", ref)
    R = Part.makeCompound([Part.makeBox(*(hi[i]-lo[i] for i in range(3)), FreeCAD.Vector(*lo)) for lo, hi in R_BOXES])
    don_raw = raw.common(R); rep("donor raw", don_raw)
    don_ref = ref.common(R); rep("donor from refined", don_ref)
    don_ref2 = don_raw.removeSplitter(); rep("donor refined after cut", don_ref2)
    # what's still faceted: group remaining triangle faces by normal direction
    tris = [f for f in don_ref.Faces if len(f.Edges) == 3]
    say(f"donor: {len(tris)} triangle faces remain; area {sum(f.Area for f in tris):.2f} of {don_ref.Area:.2f}")
    planes = [f for f in don_ref.Faces if len(f.Edges) != 3]
    for f in sorted(planes, key=lambda f: -f.Area)[:25]:
        n = f.normalAt(*f.Surface.parameter(f.CenterOfMass)) if hasattr(f.Surface, "parameter") else None
        say(f"   face area={f.Area:8.2f} edges={len(f.Edges):3d} normal={tuple(round(x,3) for x in n) if n else '-'}")
    ref.exportStep(OUT + "/carriage9_refined.step"); don_ref.exportStep(OUT + "/donor_refined.step")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
