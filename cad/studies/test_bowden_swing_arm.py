"""Tests for the swing-arm study (vt350#312, cad/studies/bowden_swing_arm.py). Plain python3 + numpy + scipy.

    python3 cad/studies/test_bowden_swing_arm.py"""
import math, os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bowden_swing_arm as sw


def torque(slot, head, La, delta):
    """Moment about the pivot (z) of a pull from the tip towards the head, the arm turned delta (rad) off its pose."""
    u = sw.arm_dir(slot, head); c, s = math.cos(delta), math.sin(delta)
    t = sw.pivot(slot) + La * np.array([c * u[0] - s * u[1], s * u[0] + c * u[1]])
    F = head[:2] - t; r = t - sw.pivot(slot)
    return r[0] * F[1] - r[1] * F[0], delta


class TestPose(unittest.TestCase):
    def test_pointing_at_the_head_is_stable(self):
        # head beyond the tip and inside the arm's reach: a turn off the pose is met by a moment back
        for head, La in (([-200.0, 150.0, 560.0], 112.0), ([-330.0, 420.0, 560.0], 112.0)):
            head = np.array(head)
            for d in (0.05, -0.05):
                m, d = torque(2, head, La, d)
                self.assertLess(m * d, 0.0)
            self.assertAlmostEqual(torque(2, head, La, 0.0)[0], 0.0, places=9)

    def test_tip_and_swing(self):
        s = 3; p = sw.pivot(s)
        ahead = np.array([p[0], p[1] - 300.0, 560.0])
        np.testing.assert_allclose(sw.tip(s, ahead, 112.0, 650.0), [p[0], p[1] - 112.0, 650.0])
        self.assertAlmostEqual(sw.swing_deg(s, ahead), 0.0)
        self.assertAlmostEqual(sw.swing_deg(s, np.array([p[0] + 100.0, p[1], 560.0])), 90.0)

    def test_long_arm_meets_the_side_frame(self):
        # arm 220 on T1's pivot pointing at the rear-left corner puts the tip at X ~-513, past the inner face (-480)
        head = np.array([-416.0, 414.0, 560.0])
        self.assertFalse(sw.inside(sw.tip(2, head, 220.0, 650.0)))
        self.assertTrue(sw.inside(sw.tip(2, head, 112.0, 650.0)))

    def test_pivots_over_the_roof_exits(self):
        for s in sw.SLOTS:
            self.assertEqual(sw.pivot(s)[0], sw.lrod.EXIT_X[s])
        self.assertLess(sw.PIVOT_Y, sw.lrod.Y_WALL[1])                  # in front of the rear top bar
        self.assertLessEqual(max(sw.LEVELS) + sw.ARM_T / 2, sw.lrod.Z_CEIL - 5.0)   # the top arm under the felt


class TestGaps(unittest.TestCase):
    def setUp(self):
        sw._W.clear()

    def walk(self, slot, La, z, heads):
        out = []
        for h in heads:
            h = np.array(h, float); t = sw.tip(slot, h, La, z)
            X = np.linspace(t, h, 31)
            out.append(dict(ok=True, tip=t.tolist(), X=X.tolist()))
        return out

    def test_crossing_arms_gap_is_vertical(self):
        # tool 2 swings right across tool 3's parked arm, 10 mm higher: arm/arm gap = 10 - 8 thick = 2
        p3 = sw.pivot(3)
        sw._W[(3, 160.0, 640.0)] = self.walk(3, 160.0, 640.0, [[p3[0], -10.0, 560.0]])
        p2 = sw.pivot(2)
        head = [p3[0] + 40.0, p2[1] - 120.0, 560.0]
        sw._W[(2, 160.0, 650.0)] = self.walk(2, 160.0, 650.0, [[p2[0], -10.0, 560.0], head])
        _, g = sw.pair_gaps((2, 650.0, 3, 640.0, 160.0))
        self.assertEqual(g.shape, (1, 5))
        self.assertAlmostEqual(g[0, 0], 2.0, places=6)

    def test_apart_arms_gap_is_horizontal(self):
        p1, p5 = sw.pivot(1), sw.pivot(5)
        sw._W[(5, 62.0, 640.0)] = self.walk(5, 62.0, 640.0, [[p5[0], -10.0, 560.0]])
        sw._W[(1, 62.0, 650.0)] = self.walk(1, 62.0, 650.0, [[p1[0], -10.0, 560.0], [p1[0], 100.0, 560.0]])
        _, g = sw.pair_gaps((1, 650.0, 5, 640.0, 62.0))
        self.assertAlmostEqual(g[0, 0], abs(p5[0] - p1[0]) - sw.ARM_W, places=6)
        self.assertGreater(g[0, 4], 0.0)                                  # far from tool 5's bracket

    def test_clashes_counts_touching_positions(self):
        n = 4
        G = {}
        for s in sw.SLOTS:
            for o in sw.SLOTS:
                if o == s: continue
                for zs in sw.LEVELS:
                    for zo in sw.LEVELS:
                        if zs == zo: continue
                        a = np.full((n, 5), 5.0)
                        if s == 1 and o == 2: a[0, 3] = -1.0                # one position of tool 0 touches
                        G[(s, zs, o, zo, 112.0)] = a
        order = dict(zip(sw.SLOTS, sw.LEVELS))
        c = sw.clashes(G, order, 112.0)
        self.assertAlmostEqual(c[1]["touch_pct"], 25.0)
        self.assertAlmostEqual(c[2]["touch_pct"], 0.0)
        self.assertAlmostEqual(c[1]["span_span"], -1.0)


if __name__ == "__main__":
    unittest.main()
