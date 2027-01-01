#!/usr/bin/env python3
"""Tests for rear_dock_ways.py and for the pull the front-arm study applies.
    python3 cad/studies/test_rear_dock_ways.py        # numpy + scipy; opens no model"""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bowden_swing_arm as sw


class FrontArm(unittest.TestCase):
    def test_the_pull_does_not_depend_on_the_printers_height(self):
        """bowden_swing_arm.sane: lifting both ends together must not change the length the bundle settles at"""
        L = []
        for up in (0, 500):
            R = sw.ba.Span(2000.0, 30, g0=None, g1=sw.ba.DOWN, w=sw.ba.lrod.W_LIN, z_ceil=3000.0)
            s = sw.sane(R, np.array([-245.0, 300, 650 + up]), np.array([-245.0, 50, 560 + up]), None); L.append(s[0][-1])
        self.assertAlmostEqual(L[0], L[1], delta=0.5)


class Ways(unittest.TestCase):
    def setUp(self):
        import rear_dock_ways; self.w = rear_dock_ways

    def test_capstan(self):
        out, back = self.w.ends_pull(0.42, [90, 90], 0.2)
        self.assertAlmostEqual(out, 0.42 * math.exp(0.2 * math.pi)); self.assertAlmostEqual(out * back, 0.42**2)

    def test_roof_ring_moves_less_bundle_than_rear_ring(self):
        far, near = np.array([-74, 30.0, 560]), np.array([-409, 399.0, 560])
        d = lambda way: np.ptp([np.linalg.norm(way.exit(1) - p) for p in (far, near)])
        self.assertLess(d(self.w.Way("F", 270, 0.5, 0, "none")), d(self.w.Way("D", 470, 1, 0, "none")))

    def test_G_keeps_todays_front_docks(self):
        g = self.w.Way("G", 50, 1, 0, "none"); P = g.path(1, 170)
        self.assertAlmostEqual(P[0][1], self.w.rb.ba.dock_lock(1)[1]); self.assertAlmostEqual(P[0][0], g.exit(1)[0])
        self.assertGreater(max(p[1] for p in P), 400)          # and prints to today's rear limit

    def test_mouth_turn_of_a_level_bundle_is_zero_at_the_rear_ring(self):
        self.assertAlmostEqual(self.w.mouth_turn("D", np.array([[0, 470, 660.0], [0, 440, 660]])), 0)
        self.assertAlmostEqual(self.w.mouth_turn("F", np.array([[0, 270, 678.0], [0, 240, 678]])), 90)


if __name__ == "__main__": unittest.main(verbosity=1)
