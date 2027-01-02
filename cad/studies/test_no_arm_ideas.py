#!/usr/bin/env python3
"""Tests for no_arm_ideas.py.   python3 cad/studies/test_no_arm_ideas.py   # numpy + scipy; opens no model"""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import no_arm_ideas as na


class Loop(unittest.TestCase):
    def test_breathing_loop_radius_and_pull(self):
        """paying out 2 pi x 48 mm shrinks one turn from R 80 to R 32; its pull is EI / 2R^2"""
        self.assertAlmostEqual(na.loop_r(80, 2 * math.pi * 48), 32)
        self.assertAlmostEqual(na.loop_pull(2000, 32), 2000 / (2 * 32**2))

    def test_the_loop_is_smallest_at_the_farthest_reach(self):
        na.STEP = 200; _, _, o = na.walk(("loop", 3)); na.STEP = 85; T = [q["T"] for q in o]; far = max(range(len(o)), key=lambda k: o[k]["L"])
        self.assertEqual(T.index(max(T)), far); self.assertAlmostEqual(max(T), na.loop_pull(2000, na.LOOP_RMIN), delta=0.15)

    def test_loop_pull_is_the_energy_gradient(self):
        E = lambda L: 2000 / 2 * (2 * math.pi / L)**2 * L        # one turn of length L
        L = 2 * math.pi * 50
        self.assertAlmostEqual(na.loop_pull(2000, 50), -(E(L + .1) - E(L - .1)) / .2, places=5)


class Cross(unittest.TestCase):
    A = np.array([[0, 0, 10.0], [100, 0, 10]]); B = np.array([[50, -50, 0.0], [50, 50, 0]])
    def test_which_side(self):
        self.assertAlmostEqual(na.crossing(self.A, self.B)[0], 10)
        self.assertAlmostEqual(na.crossing(self.B, self.A)[0], -10)
        self.assertEqual(na.crossing(self.A, self.B + [0, 200, 0]), [])


class Hook(unittest.TestCase):
    def test_a_hooked_bundle_hangs_from_its_hook(self):
        i = na.IDEAS["hook"]; X = na.parked_on_hook(i, 3, 60.0, 668.0)
        self.assertLess(np.linalg.norm(X - np.array([X[0, 0], 60.0, 668.0]), axis=1).min(), 1.0)
        self.assertLessEqual(X[:, 2].max(), 679.1)


    def test_collar_climbs_to_the_hook_over_its_own_lane(self):
        """as the head docks, the loose bundle's collar point comes in below the hook and straight along its lane"""
        r = na.climb(na.IDEAS["rub"], 3, 70.0, 670.0)
        self.assertLess(abs(r["xs"][0]), 1.0); self.assertLess(r["free"][-1][1], 670.0)
        self.assertGreater(r["lift_J"], 0)

    def test_collar_reaches_the_entry_when_the_bundle_is_short(self):
        pct, past = na.in_entry({1: [None, dict(L=124.0), dict(L=400.0)]}, 168.0)
        self.assertEqual(pct, 50.0); self.assertAlmostEqual(past, 54.0)          # its leading edge, 10 mm ahead of its middle

class Fine(unittest.TestCase):
    def test_fine_setting_doubles_the_points_everywhere(self):
        import subprocess
        c = "import no_arm_ideas as n; print(n.Idea(449, 678).rod().n, n.HOOK_N)"
        o = subprocess.run([sys.executable, "-c", c], cwd=os.path.dirname(os.path.abspath(na.__file__)), env=dict(os.environ, FINE="2"), capture_output=True, text=True).stdout
        self.assertEqual(o.split(), ["72", "48"])

class Scaling(unittest.TestCase):
    def test_same_stiffness_over_pull_gives_nearly_the_same_shape(self):
        b = na.ba.path(3, 85, dz=10.0)[6]; X = []
        for e, t in ((2000.0, 0.42), (6000.0, 1.26)):
            i = na.Idea(449, 678, EI=e, pull=t); X.append(i.rod().unpack(na.solve(i.rod(), i.exit(3), b, i.pull), i.exit(3), b, None)[0])
        self.assertLess(np.abs(X[0] - X[1]).max(), 12)

class Runway(unittest.TestCase):
    def test_mouth_is_over_its_dock_and_below_the_ceiling(self):
        a = na.IDEAS["runway"].exit(2)
        self.assertAlmostEqual(a[0], na.rb.ba.dock_lock(2)[0]); self.assertLess(a[2], 679 - 35)


if __name__ == "__main__": unittest.main(verbosity=1)
