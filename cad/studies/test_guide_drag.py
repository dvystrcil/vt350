#!/usr/bin/env python3
"""Tests for guide_drag.py.   python3 cad/studies/test_guide_drag.py   # numpy + scipy; opens no model"""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guide_drag as g


class Load(unittest.TestCase):
    def test_a_limp_bundle_presses_with_pull_times_angle(self):
        """capstan: wall load = pull x angle, whatever the radius"""
        self.assertAlmostEqual(g.load(1.0, 0.42, [(25, 90, True)]) / (0.42 * math.pi / 2), 1.0, delta=0.05)

    def test_an_open_saddle_adds_no_pinch(self):
        """nothing outside the bend to push back, so stiffness adds nothing: the capstan load, its most, whatever EI"""
        for EI in (200, 2000, 6000): self.assertAlmostEqual(g.load(EI, 0.42, [(33, 107, False)]), 0.42 * math.radians(107), places=6)

    def test_a_tight_tunnel_pinches_a_stiff_bundle(self):
        self.assertGreater(g.load(2000, 0.42, [(25, 90, True)]), 5 * 0.42 * math.pi / 2)

    def test_more_spare_room_and_a_wider_bend_pinch_less(self):
        N = lambda R, c: g.load(2000, 0.42, [(R, 90, True)], c)
        self.assertGreater(N(25, 0.3), N(25, 1.5)); self.assertGreater(N(25, 0.3), N(70, 0.3))

    def test_settled(self):
        """a finer grid gives the same load"""
        A, B = (g.load(2000, 0.42, [(25, 90, True)], ds=d) for d in (1.0, 0.5)); self.assertLess(abs(A - B) / B, 0.1)


class Head(unittest.TestCase):
    def test_limp_bundle_gives_the_capstan_factor(self):
        self.assertAlmostEqual(g.through(1.0, 0.42, [(25, 90, True)], 0.2) / 0.42, math.exp(0.2 * math.pi / 2), delta=0.03)


if __name__ == "__main__": unittest.main()
