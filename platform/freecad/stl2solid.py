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
#   Several bodies in one STL (an exporter that didn't join them: closed pieces that overlap, so the whole mesh
#   crosses itself) are made into one solid each and fused with a CAD boolean; slivers
#   (< 4 facets) are dropped and counted. With repair, each body is repaired alone (overlaps are not damage).
#   Every body must be closed and clean on its own, or nothing is written.
#   Units: STL has none. A part under 1 unit across was almost surely written in metres: refused unless a scale
#   is given (STL2SOLID_SCALE=1000 for metres -> mm, 25.4 for inches).
#
# Run headless, through the heavy-job queue (or use stl2solid.sh, which also pushes to fc-viewer):
#   STL2SOLID_IN=<part.stl> STL2SOLID_OUT=<base or base.step or base.FCStd> \
#     heavy-run.sh $FREECAD_APPIMAGE freecadcmd $PWD/platform/freecad/stl2solid.py
#   optional: STL2SOLID_REPAIR=1   STL2SOLID_REFINE=0   STL2SOLID_SCALE=1000   STL2SOLID_MAX_FACETS=200000
#   OUT with no extension writes both <base>.FCStd and <base>.step.
# Prints "stl2solid: OK ..." or "stl2solid: FAILED ..." (exit 0 / 1).
#
# Generic (platform): no printer names. Tests: test_stl2solid_fc.py.
import os, sys

_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "platform/freecad")
sys.path.insert(0, _HERE)
import FreeCAD, Part, Mesh
import preflight
import meshcheck

MAX_FACETS = 200_000      # makeShapeFromMesh + removeSplitter get slow and memory-hungry above this
VOLUME_TOL = 0.001        # the solid's volume must match the mesh's to 0.1 %
TINY = 1.0                # a part whose largest side is under this (file units) is taken to be in metres


def say(line):
    """to the process's real stdout (freecadcmd's print can be lost before os._exit; LESSONS.md)"""
    os.write(1, (line + "\n").encode())


def repair(mesh):
    """a repaired copy of the mesh, and the list of what changed. Fills only holes of up to 10 edges: a bigger
    opening is a real gap, and a guessed patch there would hide it"""
    m = mesh.copy(); done = []
    def step(name, fn):
        n0, p0 = m.CountFacets, m.CountPoints
        if n0 == 0: return                   # FreeCAD's mesh fixes segfault on an empty mesh (fixIndices did)
        fn()
        if (m.CountFacets, m.CountPoints) != (n0, p0): done.append(f"{name} ({n0}->{m.CountFacets} facets)")
    step("duplicate points", m.removeDuplicatedPoints)
    step("duplicate facets", m.removeDuplicatedFacets)
    step("degenerate facets", m.fixDegenerations)
    step("bad indices", m.fixIndices)
    step("non-manifolds", m.removeNonManifolds)
    step("self-intersections", m.fixSelfIntersections)     # removes the crossing facets; the holes left are filled next
    step("small holes", lambda: m.fillupHoles(10))
    if m.CountFacets == 0: return m, done + ["nothing left"]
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


def bodies(mesh, do_repair=False, log=say):
    """the mesh's separate pieces as clean closed meshes, slivers dropped -> (list of meshes, problems)"""
    pieces = sorted(mesh.getSeparateComponents(), key=lambda c: -c.CountFacets)
    slivers = [c for c in pieces if c.CountFacets < 4]          # a closed solid needs at least 4 facets
    keep = [c for c in pieces if c.CountFacets >= 4]
    if slivers: log(f"  {len(pieces)} pieces: dropped {len(slivers)} slivers (< 4 facets, area {sum(c.Area for c in slivers):.2f} mm2)")
    bad = []
    for i, c in enumerate(keep):
        if do_repair:
            c, done = repair(c); keep[i] = c
            if done: log(f"  body {i} repair: {', '.join(done)}")
        r = meshcheck.mesh_report(c)
        b = c.BoundBox
        log(f"  body {i}: {meshcheck.report_text(r)}, {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f}")
        if not r["ok"]: bad.append(i)
    return keep, bad


def fused_solid(meshes, refine=True):
    """each closed mesh made a solid, then all fused (a CAD boolean, not a mesh repair)"""
    solids = [to_solid(m, refine=False) for m in meshes]
    s = solids[0].multiFuse(solids[1:]) if len(solids) > 1 else solids[0]
    if refine: s = s.removeSplitter()
    if s.ShapeType == "Compound" and len(s.Solids) == 1: s = s.Solids[0]
    return s, solids


def convert(stl, out, do_repair=False, refine=True, max_facets=MAX_FACETS, scale=None, log=say):
    """STL -> checked solid -> out (.FCStd, .step/.stp, or no extension = both). Returns (ok, written files)"""
    mesh = Mesh.Mesh(stl)
    if mesh.CountFacets == 0: log(f"stl2solid: FAILED {stl}: no facets (not an STL?)"); return False, []
    b = mesh.BoundBox
    if scale is None and max(b.XLength, b.YLength, b.ZLength) < TINY:
        log(f"stl2solid: FAILED {stl}: the part is {b.XLength:.3g} x {b.YLength:.3g} x {b.ZLength:.3g} units, under "
            f"{TINY:g} mm: it was probably written in metres. Set STL2SOLID_SCALE=1000 (metres -> mm), or 1 to keep it")
        return False, []
    if scale and scale != 1:
        m = FreeCAD.Matrix(); m.scale(scale, scale, scale); mesh.transform(m)
        log(f"  scaled x{scale:g}")
    if mesh.CountFacets > max_facets:
        log(f"stl2solid: FAILED {stl}: {mesh.CountFacets} facets > {max_facets} (raise STL2SOLID_MAX_FACETS, "
            f"or decimate the mesh first)"); return False, []
    r = meshcheck.mesh_report(mesh)
    log(f"  read {os.path.basename(stl)}: {meshcheck.report_text(r)}")
    multi = mesh.countComponents() > 1
    if do_repair and not multi:              # several bodies: each is repaired alone (their overlaps aren't damage)
        mesh, done = repair(mesh)
        log(f"  repair: {', '.join(done) if done else 'nothing to do'}")
        r = meshcheck.mesh_report(mesh); log(f"  after repair: {meshcheck.report_text(r)}")
    errs = []
    if r["ok"]:
        s = to_solid(mesh, refine=refine)
        want = abs(mesh.Volume)
        if abs(s.Volume - want) > VOLUME_TOL * want: errs.append(f"volume {s.Volume:.2f} != mesh {want:.2f}")
    elif multi:
        log("  the mesh as a whole is not clean, and it has several pieces: trying each body on its own")
        meshes, bad = bodies(mesh, do_repair, log)
        if bad:
            log(f"stl2solid: FAILED {stl}: body {', '.join(map(str, bad))} is not a closed, manifold, non-intersecting "
                f"solid on its own{'' if do_repair else ' (try STL2SOLID_REPAIR=1)'}; platform/mesh/stl_fix.sh can "
                f"try MeshFix"); return False, []
        s, parts = fused_solid(meshes, refine)
        vols = [p.Volume for p in parts]
        want = sum(vols)                                  # the fused volume lies between the biggest and the sum
        if not (max(vols) * (1 - VOLUME_TOL) <= s.Volume <= want * (1 + VOLUME_TOL)):
            errs.append(f"fused volume {s.Volume:.2f} outside {max(vols):.2f}..{want:.2f}")
        log(f"  fused {len(parts)} bodies: overlap removed {want - s.Volume:.2f} mm3")
    else:
        log(f"stl2solid: FAILED {stl}: the mesh is not a closed, manifold, non-intersecting solid"
            f"{'' if do_repair else ' (try STL2SOLID_REPAIR=1)'}"); return False, []
    if not s.isValid(): errs.append("the solid is not valid")
    if len(s.Solids) != 1: errs.append(f"{len(s.Solids)} solids, want 1")
    log(f"  solid: valid {s.isValid()}, solids {len(s.Solids)}, faces {len(s.Faces)} (from {mesh.CountFacets} "
        f"facets{', refined' if refine else ''}), volume {s.Volume:.2f}")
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
    if abs(back.Volume - s.Volume) > VOLUME_TOL * s.Volume or not back.isValid():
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
                    max_facets=int(os.environ.get("STL2SOLID_MAX_FACETS", MAX_FACETS)),
                    scale=float(os.environ["STL2SOLID_SCALE"]) if os.environ.get("STL2SOLID_SCALE") else None)
    return 0 if ok else 1


if __name__ in ("__main__", "stl2solid") and os.environ.get("STL2SOLID_IN") is not None:
    os._exit(main())
