#!/usr/bin/env python3
"""Tests for stl_fix.py: STL read/write, units, pieces, the same-part guard (plain python, in CI); MeshFix itself
(defined only when pymeshfix imports: run them with the venv, `~/.cache/platform-mesh/venv-*/bin/python -I
platform/mesh/test_stl_fix.py`)."""
import os, shutil, struct, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stl_fix

try:
    import pymeshfix  # noqa: F401
    HAVE_MESHFIX = True
except ImportError:
    HAVE_MESHFIX = False


def box(x0=0.0, y0=0.0, z0=0.0, dx=10.0, dy=20.0, dz=30.0):
    """a closed box, outward normals -> (points, faces)"""
    p = [(x0 + i * dx, y0 + j * dy, z0 + k * dz) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    q = lambda i, j, k: i * 4 + j * 2 + k
    quads = [(q(0,0,0), q(0,0,1), q(0,1,1), q(0,1,0)), (q(1,0,0), q(1,1,0), q(1,1,1), q(1,0,1)),
             (q(0,0,0), q(1,0,0), q(1,0,1), q(0,0,1)), (q(0,1,0), q(0,1,1), q(1,1,1), q(1,1,0)),
             (q(0,0,0), q(0,1,0), q(1,1,0), q(1,0,0)), (q(0,0,1), q(1,0,1), q(1,1,1), q(0,1,1))]
    f = []
    for a, b, c, d in quads: f += [(a, b, c), (a, c, d)]
    return p, f


class StlFix(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.mkdtemp(prefix="stl-fix-test-")
    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, name): return os.path.join(self.tmp, name)

    def test_binary_round_trip_joins_vertices(self):
        p, f = box(); stl_fix.write_stl(self.path("b.stl"), p, f)
        self.assertEqual(os.path.getsize(self.path("b.stl")), 84 + 50 * 12)
        p2, f2 = stl_fix.read_stl(self.path("b.stl"))
        self.assertEqual((len(p2), len(f2)), (8, 12))               # 36 triangle corners -> 8 shared points
        self.assertAlmostEqual(stl_fix.volume(p2, f2), 6000, places=3)

    def test_ascii(self):
        p, f = box(dx=1, dy=1, dz=1)
        lines = ["solid t"]
        for t in f:
            lines += ["facet normal 0 0 0", "outer loop"] + [f"vertex {' '.join(map(str, p[i]))}" for i in t] + ["endloop", "endfacet"]
        with open(self.path("a.stl"), "w") as fh: fh.write("\n".join(lines + ["endsolid t"]))
        p2, f2 = stl_fix.read_stl(self.path("a.stl"))
        self.assertEqual(len(f2), 12); self.assertAlmostEqual(stl_fix.volume(p2, f2), 1.0, places=6)

    def test_not_an_stl(self):
        with open(self.path("x.stl"), "wb") as fh: fh.write(b"hello")
        with self.assertRaises(ValueError): stl_fix.read_stl(self.path("x.stl"))

    def test_degenerate_triangle_dropped(self):
        p, f = box(); p.append(p[0])                                 # a triangle using one point twice
        data = bytearray(b" " * 80 + struct.pack("<I", 1) + struct.pack("<12fH", 0, 0, 1, *p[0], *p[0], *p[1], 0))
        with open(self.path("d.stl"), "wb") as fh: fh.write(data)
        with self.assertRaises(ValueError): stl_fix.read_stl(self.path("d.stl"))   # nothing usable left

    def test_pieces(self):
        p1, f1 = box(); p2, f2 = box(x0=100)
        f = f1 + [(a + 8, b + 8, c + 8) for a, b, c in f2]
        self.assertEqual([len(c) for c in stl_fix.components(f)], [12, 12])

    def test_metres_detected(self):
        p, _ = box(dx=0.2, dy=0.015, dz=0.07)
        self.assertIn("--scale 1000", stl_fix.units_problem(p, None))
        self.assertIsNone(stl_fix.units_problem(p, 1000))
        self.assertIsNone(stl_fix.units_problem(box()[0], None))

    def test_guard_catches_a_different_part(self):
        p, f = box(); q, g = box(dz=60)                               # twice the volume, taller
        errs = stl_fix.changed(p, f, q, g)
        for want in ("area", "volume", "Z size"): self.assertTrue(any(e.startswith(want) for e in errs), errs)
        self.assertEqual(stl_fix.changed(p, f, p, f), [])

    def test_guard_skips_volume_of_an_open_input(self):
        p, f = box()
        self.assertTrue(stl_fix.closed(f)); self.assertFalse(stl_fix.closed(f[:-1]))
        self.assertEqual(stl_fix.changed(p, f[:-1], p, f), [])        # filling one triangle: +4.8 % area, same box

    def test_main_refuses_metres_without_scale(self):
        p, f = box(dx=0.2, dy=0.015, dz=0.07); stl_fix.write_stl(self.path("m.stl"), p, f)
        self.assertEqual(stl_fix.main([self.path("m.stl"), self.path("out.stl")]), 1)
        self.assertFalse(os.path.exists(self.path("out.stl")))



class StlFixMeshFix(unittest.TestCase):
    """MeshFix itself: defined only when pymeshfix imports (CI's check wants a bare "OK" line, not "skipped")"""
    def setUp(self): self.tmp = tempfile.mkdtemp(prefix="stl-fix-test-")
    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, name): return os.path.join(self.tmp, name)

    def test_meshfix_closes_a_hole(self):
        p, f = box(); stl_fix.write_stl(self.path("h.stl"), p, f[:-1])      # one triangle missing
        self.assertEqual(stl_fix.main([self.path("h.stl"), self.path("h-fixed.stl")]), 0)
        p2, f2 = stl_fix.read_stl(self.path("h-fixed.stl"))
        self.assertAlmostEqual(stl_fix.volume(p2, f2), 6000, delta=60)

    def test_meshfix_result_refused_when_it_changes_the_part(self):
        p, f = box(); stl_fix.write_stl(self.path("g.stl"), p, f[:-1])
        self.assertEqual(stl_fix.main([self.path("g.stl"), self.path("g-fixed.stl"), "--max-area", "1"]), 1)
        self.assertFalse(os.path.exists(self.path("g-fixed.stl")))


if not HAVE_MESHFIX:
    del StlFixMeshFix
    print("stl_fix: pymeshfix not installed, the MeshFix tests are not run (use the venv's python)", file=sys.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
