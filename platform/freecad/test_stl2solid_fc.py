# Tests for stl2solid.py: an STL becomes a checked solid, written as FCStd and STEP; a broken mesh is refused. Needs
# FreeCAD:
#
#   heavy-run.sh $FREECAD_APPIMAGE freecadcmd $PWD/platform/freecad/test_stl2solid_fc.py   # "Ran N tests" + OK/FAILED
#
# Not in CI (no FreeCAD there). Fixtures, written to a temp folder: a box with a through hole (flat faces + a faceted
# bore); the same mesh with one facet removed (open); the box with its normals flipped; a mesh bigger than the cap.
import os, shutil, sys, tempfile, traceback, unittest

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "platform/freecad")
sys.path.insert(0, HERE)
import FreeCAD, Part, Mesh
import preflight
import meshcheck, stl2solid

V = FreeCAD.Vector
TMP = tempfile.mkdtemp(prefix="stl2solid-test-")
LOG = []


def holed_box():
    return Part.makeBox(20, 30, 10).cut(Part.makeCylinder(4, 10, V(10, 15, 0)))


def write_stl(mesh, name):
    p = os.path.join(TMP, name); mesh.write(p); return p


class Stl2Solid(unittest.TestCase):
    def setUp(self): LOG.clear()

    def test_clean_mesh_both_files(self):
        mesh = meshcheck.shape_mesh(holed_box(), linear=0.05, angular=0.2)
        stl = write_stl(mesh, "box.stl")
        ok, files = stl2solid.convert(stl, os.path.join(TMP, "box"), log=LOG.append)
        self.assertTrue(ok, LOG)
        self.assertEqual([os.path.basename(f) for f in files], ["box.FCStd", "box.step"])
        for f in files:
            s = Part.read(f) if f.endswith(".step") else None
            if s is None:
                doc = FreeCAD.openDocument(f); s = doc.Objects[0].Shape
                self.assertEqual(doc.Objects[0].Label, "box"); FreeCAD.closeDocument(doc.Name)
            self.assertTrue(s.isValid()); self.assertEqual(len(s.Solids), 1)
            self.assertAlmostEqual(s.Volume, abs(Mesh.Mesh(stl).Volume), delta=0.01 * s.Volume)

    def test_refine_merges_flat_sides(self):
        mesh = meshcheck.shape_mesh(Part.makeBox(10, 20, 30))
        raw = stl2solid.to_solid(mesh, refine=False); ref = stl2solid.to_solid(mesh)
        self.assertEqual(len(raw.Faces), mesh.CountFacets)
        self.assertEqual(len(ref.Faces), 6)           # a box: six flat sides, whatever the triangles were
        self.assertAlmostEqual(ref.Volume, 6000, delta=0.01)

    def test_open_mesh_refused(self):
        mesh = meshcheck.shape_mesh(holed_box()); mesh.removeFacets([0])
        stl = write_stl(mesh, "open.stl")
        ok, files = stl2solid.convert(stl, os.path.join(TMP, "open.step"), log=LOG.append)
        self.assertFalse(ok); self.assertEqual(files, [])
        self.assertFalse(os.path.exists(os.path.join(TMP, "open.step")))
        self.assertIn("STL2SOLID_REPAIR", LOG[-1])

    def test_repair_fills_a_small_hole(self):
        mesh = meshcheck.shape_mesh(Part.makeBox(10, 20, 30)); mesh.removeFacets([0])
        stl = write_stl(mesh, "hole.stl")
        ok, _ = stl2solid.convert(stl, os.path.join(TMP, "hole.step"), do_repair=True, log=LOG.append)
        self.assertTrue(ok, LOG)
        self.assertAlmostEqual(Part.read(os.path.join(TMP, "hole.step")).Volume, 6000, delta=1)

    def test_inside_out_mesh(self):
        mesh = meshcheck.shape_mesh(Part.makeBox(10, 20, 30)); mesh.flipNormals()
        stl = write_stl(mesh, "flipped.stl")
        ok, _ = stl2solid.convert(stl, os.path.join(TMP, "flipped.step"), do_repair=True, log=LOG.append)
        self.assertTrue(ok, LOG)
        self.assertAlmostEqual(Part.read(os.path.join(TMP, "flipped.step")).Volume, 6000, delta=1)

    def test_too_many_facets_refused(self):
        stl = write_stl(meshcheck.shape_mesh(holed_box()), "big.stl")
        ok, _ = stl2solid.convert(stl, os.path.join(TMP, "big.step"), max_facets=10, log=LOG.append)
        self.assertFalse(ok); self.assertIn("STL2SOLID_MAX_FACETS", LOG[-1])

    def test_unknown_output_type_refused(self):
        stl = write_stl(meshcheck.shape_mesh(Part.makeBox(5, 5, 5)), "cube.stl")
        ok, _ = stl2solid.convert(stl, os.path.join(TMP, "cube.obj"), log=LOG.append)
        self.assertFalse(ok); self.assertIn("unknown output type", LOG[-1])


def boxes_mesh(*specs):
    """one mesh holding several closed box meshes (x, y, z, dx, dy, dz): an STL whose bodies weren't joined"""
    m = Mesh.Mesh()
    for x, y, z, dx, dy, dz in specs:
        m.addMesh(meshcheck.shape_mesh(Part.makeBox(dx, dy, dz, V(x, y, z))))
    return m


class Stl2SolidBodies(unittest.TestCase):
    """several bodies in one STL; units"""
    def setUp(self): LOG.clear()

    def test_overlapping_bodies_fuse(self):
        stl = write_stl(boxes_mesh((0, 0, 0, 20, 10, 10), (15, 0, 0, 20, 10, 10)), "two.stl")
        self.assertFalse(meshcheck.mesh_report(Mesh.Mesh(stl))["ok"])      # the whole mesh crosses itself
        ok, files = stl2solid.convert(stl, os.path.join(TMP, "two.step"), log=LOG.append)
        self.assertTrue(ok, LOG)
        s = Part.read(files[0])
        self.assertEqual(len(s.Solids), 1); self.assertAlmostEqual(s.Volume, 35 * 10 * 10, delta=1)
        self.assertEqual(len(s.Faces), 6)                                    # one box after the fuse + refine
        self.assertTrue(any("fused 2 bodies" in l for l in LOG), LOG)

    def test_slivers_dropped(self):
        m = boxes_mesh((0, 0, 0, 20, 10, 10), (15, 0, 0, 20, 10, 10))
        m.addFacet(V(50, 0, 0), V(51, 0, 0), V(50, 1, 0))                  # a lone triangle, away from the boxes
        stl = write_stl(m, "sliver.stl")
        ok, _ = stl2solid.convert(stl, os.path.join(TMP, "sliver.step"), log=LOG.append)
        self.assertTrue(ok, LOG); self.assertTrue(any("dropped 1 slivers" in l for l in LOG), LOG)

    def test_one_broken_body_refused(self):
        a = meshcheck.shape_mesh(Part.makeBox(20, 10, 10))
        b = meshcheck.shape_mesh(Part.makeBox(20, 10, 10, V(15, 0, 0))); b.removeFacets([0])
        m = Mesh.Mesh(); m.addMesh(a); m.addMesh(b)
        stl = write_stl(m, "broken-body.stl")
        ok, files = stl2solid.convert(stl, os.path.join(TMP, "broken-body.step"), log=LOG.append)
        self.assertFalse(ok); self.assertEqual(files, [])
        self.assertIn("on its own", LOG[-1])

    def test_metres_refused_then_scaled(self):
        stl = write_stl(meshcheck.shape_mesh(Part.makeBox(0.02, 0.01, 0.005)), "metres.stl")
        ok, _ = stl2solid.convert(stl, os.path.join(TMP, "metres.step"), log=LOG.append)
        self.assertFalse(ok); self.assertIn("STL2SOLID_SCALE=1000", LOG[-1])
        LOG.clear()
        ok, files = stl2solid.convert(stl, os.path.join(TMP, "metres.step"), scale=1000, log=LOG.append)
        self.assertTrue(ok, LOG); self.assertAlmostEqual(Part.read(files[0]).Volume, 20 * 10 * 5, delta=0.5)

    def test_repair_on_empty_piece_does_not_crash(self):
        m = Mesh.Mesh(); m.addFacet(V(0, 0, 0), V(1, 0, 0), V(2, 0, 0))     # degenerate: repair empties it
        r, done = stl2solid.repair(m)
        self.assertEqual(r.CountFacets, 0); self.assertIn("nothing left", done)


try:
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(
        unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (Stl2Solid, Stl2SolidBodies)]))
    code = 0 if res.wasSuccessful() else 1
except Exception:
    traceback.print_exc(); code = 1
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.stdout.flush()
os._exit(code)
