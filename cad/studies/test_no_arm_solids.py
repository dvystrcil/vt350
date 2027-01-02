#!/usr/bin/env python3
"""Tests for no_arm_solids.py.   python3 cad/studies/test_no_arm_solids.py   # numpy + scipy; opens no model"""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import no_arm_solids as s


class Gaps(unittest.TestCase):
    LINE = np.array([[-50.0, 150, 640], [50, 150, 640]])
    def test_a_bundle_through_a_hanger_is_inside_it_and_one_below_is_not(self):
        self.assertLess(s.plate_gap(self.LINE, 0.0, s.HANGERS["kit"]), 0)
        self.assertAlmostEqual(s.plate_gap(self.LINE - [0, 0, 100], 0.0, [(100, 600), (200, 600), (200, 700), (100, 700)]), 60.0, places=6)
        self.assertAlmostEqual(s.plate_gap(self.LINE + [200, 0, 0], 0.0, [(100, 600), (200, 600), (200, 700), (100, 700)]), 150 - s.HALF, places=6)

    def test_bell_shell(self):
        """the lip of an R 35 bell is 35 out and 30.4 below its throat; the axis is clear of it"""
        t = np.array([0.0, 0, 633]); lip = np.array([[35.0, -1, 633 - 30.4], [35, 1, 633 - 30.4]])
        self.assertAlmostEqual(s.bell_gap(lip, t, 35.0), 0.0, delta=0.1)
        self.assertAlmostEqual(s.bell_gap(np.array([[35.0, -1, 590], [35, 1, 590]]), t, 35.0), 12.6, delta=0.1)


class Grid(unittest.TestCase):
    def test_the_finer_grid_reaches_the_hook_run(self):
        self.assertEqual(len(s.rub((3, 200))[1]), len(s.ba.path(3, 200, dz=10.0)))


class Mouth(unittest.TestCase):
    T = np.array([-248.0, 50, 633])
    def test_straight_below_it_leaves_straight_down(self):
        self.assertLess(s.leave(self.T, self.T - [0, 0, 300], 35.0, 2000.0, 0.42)["th"], 2)

    def test_it_rolls_round_the_bell_and_not_through_it(self):
        b = np.array([-248.0, 244, 560]); r = s.leave(self.T, b, 35.0, 2000.0, 0.42); X = r["X"]; d = np.hypot(X[:, 1] - 85, X[:, 2] - 633)
        self.assertGreater(d.min(), 34.7); self.assertLess(d.min(), 35.2)          # touches it, never inside
        free = s.leave(self.T, b, None, 2000.0, 0.42); Y = free["X"]
        self.assertLess(np.hypot(Y[:, 1] - 85, Y[:, 2] - 633).min(), 34)          # without the bell it would cut through
        self.assertGreater(r["E"], free["E"])

    def test_fine_enough(self):
        """the answer doesn't move with twice the segments"""
        b = np.array([-330.0, 244, 560]); A, B = (s.leave(self.T, b, 35.0, 2000.0, 0.42, N=n)["X"] for n in (36, 72))
        self.assertLess(np.linalg.norm(A - B[::2], axis=1).max(), 2.5)

    def test_flat_solver_agrees_with_the_3d_rod(self):
        """no bell, same start and head: same shape as bowden_arms_reach.Span"""
        b = np.array([-330.0, 244, 560]); X = s.leave(self.T, b, None, 2000.0, 0.42)["X"]; ba = s.ba; rod = ba.Span(2000.0, s.rb.N, g0=ba.DOWN, g1=ba.DOWN, z_ceil=679.0)
        v = ba.solve_span(rod, self.T, b, None, 0.42 - rod.w * self.T[2]); Y = rod.unpack(v[0], self.T, b, None)[0]
        self.assertLess(np.linalg.norm(X - Y, axis=1).max(), 1.0)

    def test_between_two_solved_distances(self):
        t = np.array([-248.0, 50, 633]); s.CASES["x"] = ("runway", 35.0, 633.0, 2000.0); tab = [None] * 30
        for k in (20, 21): tab[k] = s.span(("x", k * s.DD))[2]
        b = t + [60, 196.5, s.LOCK_Z - 633]; self.assertTrue(200 < np.hypot(60, 196.5) < 210)
        self.assertLess(np.linalg.norm(s.at(tab, t, b)["X"] - s.leave(t, b, 35.0, 2000.0, 0.42)["X"], axis=1).max(), 0.5)

    def test_the_channel_ends_above_its_bell(self):
        c = s.channel(-248.0, 35.0)
        self.assertTrue(np.allclose(c[0], [-248, 449, 668])); self.assertTrue(np.allclose(c[-1], [-248, 50, 633]))


if __name__ == "__main__": unittest.main(verbosity=1)
