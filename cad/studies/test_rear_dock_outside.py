#!/usr/bin/env python3
"""Tests for rear_dock_outside.py (the slack loop behind the printer, and the gland's drag).
    python3 cad/studies/test_rear_dock_outside.py        # numpy + scipy; opens no model"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import rear_dock_outside as ro

E, Z = np.array([0, 1.0, 0]), np.zeros(3)


class Gland(unittest.TestCase):
    def test_a_pure_moment_is_a_couple(self):
        """M on one mouth only: two equal and opposite wall loads, M / length each"""
        self.assertAlmostEqual(ro.wall_load(Z, np.array([60.0, 0, 0]), Z, Z, E, 30), 4.0)

    def test_a_side_force_at_a_mouth_is_carried_there(self):
        self.assertAlmostEqual(ro.wall_load(np.array([1.5, 0, 0]), Z, Z, Z, E, 30), 1.5)
        self.assertAlmostEqual(ro.wall_load(Z, Z, np.array([0, 0, 2.0]), Z, E, 30), 2.0)

    def test_a_straight_pull_loads_no_wall(self):
        self.assertAlmostEqual(ro.wall_load(5 * E, Z, -5 * E, Z, E, 30), 0.0)


class Loop(unittest.TestCase):
    def test_both_loops_pull_the_bundle_out(self):
        for kind, wire in (("C", "0.8"), ("U", "none")):
            self.assertGreater(ro.outside(kind, wire, [600.0])[0]["pull"], 0, kind)

    def test_a_longer_hanging_loop_is_deeper_and_heavier(self):
        o = ro.outside("U", "none", [500.0, 700.0])
        self.assertGreater(o[1]["depth"], o[0]["depth"]); self.assertGreater(o[1]["pull"], o[0]["pull"])

    def test_the_loop_takes_its_lowest_energy_shape(self):
        """a hanging U has two stable shapes: grown from short it hangs 203 deep at 500, shrunk from long only 132"""
        R = ro._rod("U", "none"); a, b = ro.ends("U"); x = None
        for l in (300.0, 350.0, 400.0, 450.0, 500.0): x = ro.rb.settle(R, a, b, l, x)
        grown = ro.GLAND_Z - R.unpack(x, a, b, 500.0)[0][:, 2].min()
        self.assertAlmostEqual(ro.outside("U", "none", [500.0])[0]["depth"], grown, delta=2)

    def test_pull_matches_finite_difference(self):
        R = ro._rod("C", "0.8"); a, b = ro.ends("C"); e = []
        x = ro.rb.settle(R, a, b, 600.0)
        for l in (597.0, 603.0): e.append(R.energy(ro.rb.settle(R, a, b, l, x), a, b, l, 0)[0])
        self.assertAlmostEqual(ro.pull_of(R, x, a, b, 600.0), -(e[1] - e[0]) / 6 + R.w * a[2], delta=0.01)


if __name__ == "__main__": unittest.main(verbosity=1)
