#!/usr/bin/env python3
"""Tests for rear_docks.py (geometry) and rear_dock_bundles.py (the wire-stiffened bundle): the gantry turned 180 deg.
    python3 cad/studies/test_rear_docks.py        # numpy + scipy; opens no model"""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rear_docks as rd


def box(x0, x1, y0, y1, z0, z1): return dict(xmin=x0, xmax=x1, ymin=y0, ymax=y1, zmin=z0, zmax=z1)


class Turn(unittest.TestCase):
    def test_turn_keeps_size_and_is_its_own_inverse(self):
        b = box(-448, -375, -86, -25, 391, 466)
        t = rd.turn_box(b)
        self.assertAlmostEqual(t["ymax"] - t["ymin"], 61); self.assertEqual((t["zmin"], t["zmax"]), (391, 466))
        self.assertEqual(rd.turn_box(t), b)

    def test_pivot_puts_the_wrap_round_the_posts_back_where_it_was(self):
        """front stations reach 19 mm past the front posts' inner face; turned, they must reach as far past the rear's"""
        front_past = rd.POST_FRONT - (-109.0)
        self.assertAlmostEqual(rd.turn_y(-109.0) - rd.POST_REAR, front_past)

    def test_reach_is_the_mirrored_reach(self):
        r = rd.reach()
        self.assertAlmostEqual(r["y"][1] - r["y"][0], 370.69 + 71.93, places=6)
        self.assertLess(r["y"][0], 30.5)                     # the front edge of the print square is now inside the stops

    def test_parked_heads_limit_the_rear_not_the_hard_stop(self):
        r = rd.reach()
        self.assertAlmostEqual(r["y_heads"], r["dock_y"] - rd.HEAD_GAP)
        self.assertLess(r["y_heads"], r["y"][1])
        self.assertAlmostEqual(r["depth"], min(r["y_heads"], rd.SQUARE_Y[1]) - max(r["y"][0], rd.SQUARE_Y[0]))

    def test_beacon_follows_the_turn(self):
        r = rd.reach()
        self.assertLess(r["coil_y"][0], r["y"][0])           # the coil now leads the nozzle toward the front


class Clash(unittest.TestCase):
    def test_overlap(self):
        self.assertIsNone(rd.overlap(box(0, 1, 0, 1, 0, 1), box(1, 2, 0, 1, 0, 1)))
        self.assertEqual(rd.overlap(box(0, 10, 0, 10, 0, 10), box(8, 20, 5, 20, -5, 30)), (2, 5, 10))


class Bundle(unittest.TestCase):
    def setUp(s):
        import numpy as np, rear_dock_bundles as rb
        s.np, s.rb = np, rb
        s.c = rb.Cfg(exit_y=470, exit_z=640, tilt=90, L=650, wire="1.0", ceil=1200)

    def test_path_starts_parked_at_the_rear_and_covers_the_print_area(s):
        P = s.rb.path(1, 60)
        s.assertAlmostEqual(P[0][1], rd.reach()["lock_dock_y"]); s.assertLess(min(p[1] for p in P), 0)

    def test_force_on_head_matches_finite_difference(s):
        c = s.c; R = c.rod(2000); b = s.np.array([-245.0, 150.0, s.rb.LOCK_Z]); a = c.exit(3)
        x = s.rb.settle(R, a, b, c.L); F = s.rb.head_force(R, x, a, b, c.L)
        for i in range(3):
            d = s.np.zeros(3); d[i] = 1.0
            e = [R.energy(s.rb.settle(R, a, b + k * d, c.L, x), a, b + k * d, c.L, 0)[0] for k in (1, -1)]
            s.assertAlmostEqual(F[i], -(e[0] - e[1]) / 2, delta=0.02 * max(1, abs(F).max()))

    def test_parked_loop_is_higher_when_longer(s):
        h = []
        for L in (600, 750):
            c = s.c._replace(L=L); R = c.rod(2000); b = s.rb.path(3, 60)[0]; a = c.exit(3)
            h.append(R.unpack(s.rb.settle(R, a, b, L), a, b, L)[0][:, 2].max())
        s.assertGreater(h[1], h[0] + 40)

    def test_sliding_bundle_does_not_care_how_high_the_printer_stands(s):
        """the pull is at the gland: raising gland and head together must not change the length it settles at"""
        L = []
        for up in (0, 500):
            c = s.rb.Cfg(470, 660 + up, 0, 0, "none", 3000); a = c.exit(3); b = s.np.array([-245.0, 150, s.rb.LOCK_Z + up])
            L.append(s.rb.settle(c.rod(2000), a, b, 0)[-1])
        s.assertAlmostEqual(L[0], L[1], delta=0.5)

    def test_neighbours_measures_active_against_parked(s):
        line = lambda x, z=600: dict(ok=True, X=[[x, y, z] for y in range(0, 401, 20)])
        r = s.rb.neighbours({1: [line(0), line(20)], 2: [line(30), line(200)]})     # 1 active: 10 off parked 2
        s.assertAlmostEqual(r["closest"], 10, places=6); s.assertEqual(r["touch_pct"], 0)
        r = s.rb.neighbours({1: [line(0), line(25)], 2: [line(30), line(200)]})
        s.assertAlmostEqual(r["closest"], 5, places=6); s.assertEqual(r["touch_pct"], 50)

    def test_wire_stiffness(s):
        s.assertAlmostEqual(s.rb.WIRES["0.8"][0], 200000 * math.pi * 0.8128**4 / 64, delta=1)


if __name__ == "__main__": unittest.main(verbosity=1)
