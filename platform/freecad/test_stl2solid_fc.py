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


try:
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(Stl2Solid))
    code = 0 if res.wasSuccessful() else 1
except Exception:
    traceback.print_exc(); code = 1
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.stdout.flush()
os._exit(code)
