# Turn an STL into a checked FreeCAD solid, and write it as FCStd and/or STEP.
#
# An STL is only triangles: no solid, no faces a CAD tool can pick, no units (read as mm). This makes it a solid that
# FreeCAD's booleans, overlap checks and STEP viewers take, and refuses to write anything it can't vouch for:
#   1. read the STL and check it (meshcheck.mesh_report): closed, manifold, no self-intersections
#      (with repair: first remove duplicate points/facets, crossing facets, fix normals, fill small holes, check again)
#   2. one face per triangle (Shape.makeShapeFromMesh), sewn into a solid (Part.makeSolid)
#   3. refine (default on): merge coplanar triangles into one flat face each (removeSplitter). A flat side becomes
#      one pickable face; a curved side stays faceted (this does NOT rebuild real cylinders)
#   4. check: the solid is valid, one solid, and its volume equals the mesh's (within 0.1 %)
#
# Run headless, through the heavy-job queue (or use stl2solid.sh, which also pushes to fc-viewer):
#   STL2SOLID_IN=<part.stl> STL2SOLID_OUT=<base or base.step or base.FCStd> \
#     heavy-run.sh $FREECAD_APPIMAGE freecadcmd $PWD/platform/freecad/stl2solid.py
#   optional: STL2SOLID_REPAIR=1   STL2SOLID_REFINE=0   STL2SOLID_MAX_FACETS=200000 (a bigger mesh is refused)
#   OUT with no extension writes both <base>.FCStd and <base>.step.
# Prints "stl2solid: OK ..." or "stl2solid: FAILED ..." (exit 0 / 1).
#
# Generic (platform): no printer names. Tests: test_stl2solid_fc.py.
import os, sys

_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "platform/freecad")
sys.path.insert(0, _HERE)
import FreeCAD, Part, Mesh
import meshcheck

MAX_FACETS = 200_000      # makeShapeFromMesh + removeSplitter get slow and memory-hungry above this
VOLUME_TOL = 0.001        # the solid's volume must match the mesh's to 0.1 %


def say(line):
    """to the process's real stdout (freecadcmd's print can be lost before os._exit; LESSONS.md)"""
    os.write(1, (line + "\n").encode())


def repair(mesh):
    """a repaired copy of the mesh, and the list of what changed. Fills only holes of up to 10 edges: a bigger
    opening is a real gap, and a guessed patch there would hide it"""
    m = mesh.copy(); done = []
    def step(name, fn):
        n0, p0 = m.CountFacets, m.CountPoints
        fn()
        if (m.CountFacets, m.CountPoints) != (n0, p0): done.append(f"{name} ({n0}->{m.CountFacets} facets)")
    step("duplicate points", m.removeDuplicatedPoints)
    step("duplicate facets", m.removeDuplicatedFacets)
    step("degenerate facets", m.fixDegenerations)
    step("bad indices", m.fixIndices)
    step("non-manifolds", m.removeNonManifolds)
    step("self-intersections", m.fixSelfIntersections)     # removes the crossing facets; the holes left are filled next
    step("small holes", lambda: m.fillupHoles(10))
    m.harmonizeNormals()
    if m.Volume < 0: m.flipNormals(); done.append("normals flipped (they pointed in)")
    return m, done


def to_solid(mesh, tol=0.05, refine=True):
    """the mesh as one Part solid (one face per triangle; refined: coplanar triangles merged)"""
    sh = Part.Shape(); sh.makeShapeFromMesh(mesh.Topology, tol)
    s = Part.makeSolid(sh)
    if s.Volume < 0: s.reverse()
    if refine: s = s.removeSplitter()
    if s.ShapeType == "Compound" and len(s.Solids) == 1: s = s.Solids[0]
    return s


def convert(stl, out, do_repair=False, refine=True, max_facets=MAX_FACETS, log=say):
    """STL -> checked solid -> out (.FCStd, .step/.stp, or no extension = both). Returns (ok, written files)"""
    mesh = Mesh.Mesh(stl)
    if mesh.CountFacets == 0: log(f"stl2solid: FAILED {stl}: no facets (not an STL?)"); return False, []
    if mesh.CountFacets > max_facets:
        log(f"stl2solid: FAILED {stl}: {mesh.CountFacets} facets > {max_facets} (raise STL2SOLID_MAX_FACETS, "
            f"or decimate the mesh first)"); return False, []
    r = meshcheck.mesh_report(mesh)
    log(f"  read {os.path.basename(stl)}: {meshcheck.report_text(r)}")
    if do_repair:
        mesh, done = repair(mesh)
        log(f"  repair: {', '.join(done) if done else 'nothing to do'}")
        r = meshcheck.mesh_report(mesh); log(f"  after repair: {meshcheck.report_text(r)}")
    if not r["ok"]:
        log(f"stl2solid: FAILED {stl}: the mesh is not a closed, manifold, non-intersecting solid"
            f"{'' if do_repair else ' (try STL2SOLID_REPAIR=1)'}"); return False, []
    s = to_solid(mesh, refine=refine)
    want = abs(mesh.Volume)
    errs = []
    if not s.isValid(): errs.append("the solid is not valid")
    if len(s.Solids) != 1: errs.append(f"{len(s.Solids)} solids, want 1")
    if abs(s.Volume - want) > VOLUME_TOL * want: errs.append(f"volume {s.Volume:.2f} != mesh {want:.2f}")
    log(f"  solid: valid {s.isValid()}, solids {len(s.Solids)}, faces {len(s.Faces)} (from {mesh.CountFacets} "
        f"facets{', refined' if refine else ''}), volume {s.Volume:.2f} (mesh {want:.2f})")
    if errs: log(f"stl2solid: FAILED {stl}: " + "; ".join(errs)); return False, []

    base, ext = os.path.splitext(out); ext = ext.lower()
    targets = [base + ".FCStd", base + ".step"] if ext == "" else [out]
    if ext not in ("", ".fcstd", ".step", ".stp"):
        log(f"stl2solid: FAILED: unknown output type {ext} (.FCStd, .step, .stp or none for both)"); return False, []
    label = os.path.splitext(os.path.basename(stl))[0]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for t in targets:
        if t.lower().endswith(".fcstd"):
            doc = FreeCAD.newDocument("stl2solid")
            o = doc.addObject("Part::Feature", "Solid"); o.Label = label; o.Shape = s
            doc.recompute(); doc.saveAs(t); FreeCAD.closeDocument(doc.Name)
        else:
            s.exportStep(t)
    back = Part.read(targets[-1])           # read what was written: the file, not the shape in memory
    if abs(back.Volume - s.Volume) > VOLUME_TOL * want or not back.isValid():
        log(f"stl2solid: FAILED: {targets[-1]} reads back as volume {back.Volume:.2f}, valid {back.isValid()}")
        return False, targets
    log(f"stl2solid: OK {stl} -> {', '.join(targets)} ({len(s.Faces)} faces, {s.Volume:.1f} mm3)")
    return True, targets


def main():
    stl, out = os.environ.get("STL2SOLID_IN"), os.environ.get("STL2SOLID_OUT")
    if not stl: say("stl2solid: FAILED: set STL2SOLID_IN (and STL2SOLID_OUT)"); return 1
    if not out: out = os.path.splitext(stl)[0]
    ok, _ = convert(stl, out, do_repair=os.environ.get("STL2SOLID_REPAIR") == "1",
                    refine=os.environ.get("STL2SOLID_REFINE", "1") != "0",
                    max_facets=int(os.environ.get("STL2SOLID_MAX_FACETS", MAX_FACETS)))
    return 0 if ok else 1


if __name__ in ("__main__", "stl2solid") and os.environ.get("STL2SOLID_IN") is not None:
    os._exit(main())
