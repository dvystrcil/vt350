# test_screwcheck_fc.py: $APP freecadcmd $PWD/platform/freecad/test_screwcheck_fc.py (needs FreeCAD's Part)
# A stand-in T-slot: a 20 x 20 block with a slot opening 6 wide and 6.3 deep on its top face (the floor 6.3 down), a
# 5 mm plate on it with a clearance hole; M5x10 from the plate's top: grip 5, into 5, clear 1.3. A 12 mm screw: -0.7.
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.getcwd(), "platform/freecad"))
import FreeCAD, Part
import screwcheck as sc
V = FreeCAD.Vector


def tslot():
    blk = Part.makeBox(20, 20, 20, V(-10, -10, -20))
    return blk.cut(Part.makeBox(6, 30, 6.3, V(-3, -15, -6.3)))          # the opening, 6.3 deep: its floor at Z -6.3


def plate():
    return Part.makeBox(20, 20, 5, V(-10, -10, 0)).cut(Part.makeCylinder(2.75, 7, V(0, 0, -1), V(0, 0, 1)))


class T(unittest.TestCase):
    def test_clear(self):
        r = sc.stackup(V(0, 0, 5), V(0, 0, -1), 10.0, plate(), tslot())     # the seat on the axis, as a caller gives it
        self.assertAlmostEqual(r["grip"], 5.0, 3)
        self.assertAlmostEqual(r["into"], 5.0, 3)
        self.assertAlmostEqual(r["floor"], 11.3, 3)
        self.assertAlmostEqual(r["clear"], 1.3, 3)

    def test_bottoms_out(self):
        r = sc.stackup(V(0, 0, 5), V(0, 0, -1), 12.0, plate(), tslot())
        self.assertLess(r["clear"], 0)                  # -0.7: the red case

    def test_no_opening(self):
        solid = Part.makeBox(20, 20, 20, V(-10, -10, -20))
        r = sc.stackup(V(0, 0, 5), V(0, 0, -1), 10.0, plate(), solid)
        self.assertIsNone(r["clear"])

    def test_key(self):
        wall = Part.makeBox(2, 20, 20, V(-1, -10, 10))  # 10..30 above the plate, over the head
        k = sc.key_access(V(0, 0, 5), V(0, 0, -1), 5.0, [("wall", wall)])
        self.assertEqual(k["hit"], "wall")
        self.assertAlmostEqual(k["clear"], 0.0, 2)      # the head's top at Z 10: the wall starts right there
        k = sc.key_access(V(0, 0, 5), V(0, 0, -1), 5.0, [("far", Part.makeBox(2, 2, 2, V(20, 20, 0)))])
        self.assertIsNone(k["hit"])


if __name__ in ("__main__", "test_screwcheck_fc"):     # freecadcmd runs a script as module "test_screwcheck_fc"
    import traceback
    try:
        r = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))
        print("OK" if r.wasSuccessful() else "FAILED")
        code = 0 if r.wasSuccessful() else 1
    except Exception:
        traceback.print_exc(); code = 1
    sys.stdout.flush(); os._exit(code)
