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
        np.testing.assert_allclose(sw.tip(s, ahead, "swing 112", 650.0), [p[0], p[1] - 112.0, 650.0])
        self.assertAlmostEqual(sw.swing_deg(s, ahead), 0.0)
        self.assertAlmostEqual(sw.swing_deg(s, np.array([p[0] + 100.0, p[1], 560.0])), 90.0)

    def test_long_arm_meets_the_side_frame(self):
        # arm 220 on T1's pivot pointing at the rear-left corner puts the tip at X ~-513, past the inner face (-480)
        head = np.array([-416.0, 414.0, 560.0])
        self.assertFalse(sw.inside(sw.tip(2, head, "swing 220", 650.0)))
        self.assertTrue(sw.inside(sw.tip(2, head, "swing 112", 650.0)))

    def test_pivots_over_the_roof_exits(self):
        for s in sw.SLOTS:
            self.assertEqual(sw.pivot(s)[0], sw.lrod.EXIT_X[s])
        self.assertLess(sw.PIVOT_Y, sw.lrod.Y_WALL[1])                  # in front of the rear top bar
        self.assertLessEqual(max(sw.LEVELS) + sw.ARM_T / 2, sw.lrod.Z_CEIL - 5.0)   # the top arm under the felt


class TestFixedAndWire(unittest.TestCase):
    def test_fixed_bracket_points_forward(self):
        s = 4; p = sw.pivot(s); head = np.array([-400.0, 200.0, 560.0])
        np.testing.assert_allclose(sw.tip(s, head, "fixed 112", 640.0), [p[0], p[1] - 112.0, 640.0])
        np.testing.assert_allclose(sw.tip(s, head, "fixed 0", 640.0), [p[0], p[1], 640.0])

    def test_cam_loop_raised_when_parked(self):
        s = 2; head = np.array([-300.0, 200.0, 560.0])
        up, down = sw.tip(s, head, "cam 240", 999.0, parked=True), sw.tip(s, head, "cam 240", 999.0)
        np.testing.assert_allclose(up[1:], sw.CAM["loop_up"]); np.testing.assert_allclose(down[1:], sw.CAM["loop_down"])
        u = sw.arm_u3(s, head, "cam 240", 0.0)
        self.assertAlmostEqual(np.linalg.norm(u), 1.0); self.assertLess(u[1], 0.0)     # forward from the hinge

    def test_dock_arm_drops_when_released(self):
        s = 3; p = sw.pivot(s); head = np.array([p[0] + 100.0, 200.0, 560.0])
        up = sw.tip(s, head, "dock 112 30", 670.0, parked=True); down = sw.tip(s, head, "dock 112 30", 670.0)
        self.assertEqual(up[2], 670.0); self.assertEqual(down[2], 640.0)
        np.testing.assert_allclose(down[:2], sw.tip(s, head, "swing 112", 670.0)[:2])     # swivels as the swing arm
        u = sw.arm_u3(s, head, "dock 112 30", 670.0)
        self.assertAlmostEqual(u[2], -30.0 / math.hypot(112.0, 30.0), places=6)

    def test_ramp_lifts_by_swivel(self):
        s = 3; p = sw.pivot(s)
        ahead = np.array([p[0], 100.0, 560.0])                              # straight forward: up, docked or not
        self.assertEqual(sw.tip(s, ahead, "ramp 112 20 10 30", 670.0)[2], 670.0)
        side = np.array([p[0] + 300.0, p[1] - 10.0, 560.0])                 # ~88 deg: down on the stop
        self.assertEqual(sw.tip(s, side, "ramp 112 20 10 30", 670.0)[2], 650.0)
        self.assertAlmostEqual(sw.ramp_drop("ramp 112 20 10 30", 20.0), 0.5)

    def test_wire_EI_and_stress(self):
        d = 0.032 * 25.4                                                  # the Discord user's 0.81: 0.032 in
        self.assertAlmostEqual(sw.E_WIRE * math.pi * d ** 4 / 64, 4285.0, delta=1.0)
        old = sw.WIRE_D
        try:
            sw.WIRE_D = d
            self.assertAlmostEqual(sw.stress(55.0), 200000.0 * d / 2 / 55.0)
            sw.WIRE_D = 0.0
            self.assertEqual(sw.stress(55.0), 0.0)
        finally:
            sw.WIRE_D = old

    def test_zero_bracket_has_no_arm_terms(self):
        sw._W.clear()
        for s_, z in ((1, 650.0), (2, 640.0)):
            p = sw.pivot(s_); t = [p[0], p[1], z]
            heads = [[p[0], -10.0, 560.0], [p[0] + 30.0, 200.0, 560.0]]
            sw._W[(s_, "fixed 0", z)] = [dict(ok=True, tip=t, X=np.linspace(t, h, 31).tolist()) for h in heads]
        _, g = sw.pair_gaps((1, 650.0, 2, 640.0, "fixed 0"))
        self.assertTrue(np.isinf(g[0, [0, 1, 2, 4]]).all())
        self.assertTrue(np.isfinite(g[0, 3]))


class TestSpine(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(3)
        self.a, self.b = np.array([-300.0, 300.0, 670.0]), np.array([-280.0, 150.0, 560.0])
        R = sw.ba.Span(2000.0, 12, g1=sw.ba.DOWN)
        self.v = R.initial(self.a, self.b, None, ta=np.array([0.0, -1.0, 0.0])) + rng.normal(0, 0.3, 3 * 11 + 1)

    def test_no_wire_is_the_plain_span(self):
        R = sw.ba.Span(2000.0, 12, g1=sw.ba.DOWN); S = sw.SpineSpan(2000.0, 12, 4, sw.ba.DOWN, 0.0)
        for L in (None, 260.0):
            v = self.v if L is None else self.v[:-1]
            e1, g1 = R.energy(v, self.a, self.b, L, 0.4); e2, g2 = S.energy(v, self.a, self.b, L, 0.4)
            self.assertAlmostEqual(e1, e2, places=6); np.testing.assert_allclose(g1, g2, atol=1e-8)

    def test_gradient(self):
        S = sw.SpineSpan(2000.0, 12, 4, sw.ba.DOWN, 4285.0)
        f = lambda v: S.energy(v, self.a, self.b, None, 0.4)[0]
        g = S.energy(self.v, self.a, self.b, None, 0.4)[1]
        h = 1e-5
        num = np.array([(f(self.v + h * e) - f(self.v - h * e)) / (2 * h) for e in np.eye(self.v.size)])
        np.testing.assert_allclose(g, num, rtol=1e-4, atol=1e-4)

    def test_stiff_joints_are_the_last_k(self):
        S = sw.SpineSpan(2000.0, 12, 4, sw.ba.DOWN, 4285.0)
        self.assertEqual(int(np.sum(S.EIj > 2000.0)), 3)          # 3 joints + the lock clamp's ghost = 4
        self.assertTrue(np.all(S.EIj[-3:] > 2000.0)); self.assertEqual(S.EIg, 6285.0)


class TestGaps(unittest.TestCase):
    def setUp(self):
        sw._W.clear()

    def walk(self, slot, La, z, heads):
        out = []
        for h in heads:
            h = np.array(h, float); t = sw.tip(slot, h, f"swing {La:g}", z)
            X = np.linspace(t, h, 31)
            out.append(dict(ok=True, tip=t.tolist(), X=X.tolist()))
        return out

    def test_crossing_arms_gap_is_vertical(self):
        # tool 2 swings right across tool 3's parked arm, 10 mm higher: arm/arm gap = 10 - 8 thick = 2
        p3 = sw.pivot(3)
        sw._W[(3, "swing 160", 640.0)] = self.walk(3, 160.0, 640.0, [[p3[0], -10.0, 560.0]])
        p2 = sw.pivot(2)
        head = [p3[0] + 40.0, p2[1] - 120.0, 560.0]
        sw._W[(2, "swing 160", 650.0)] = self.walk(2, 160.0, 650.0, [[p2[0], -10.0, 560.0], head])
        _, g = sw.pair_gaps((2, 650.0, 3, 640.0, "swing 160"))
        self.assertEqual(g.shape, (1, 5))
        self.assertAlmostEqual(g[0, 0], 2.0, places=6)

    def test_apart_arms_gap_is_horizontal(self):
        p1, p5 = sw.pivot(1), sw.pivot(5)
        sw._W[(5, "swing 62", 640.0)] = self.walk(5, 62.0, 640.0, [[p5[0], -10.0, 560.0]])
        sw._W[(1, "swing 62", 650.0)] = self.walk(1, 62.0, 650.0, [[p1[0], -10.0, 560.0], [p1[0], 100.0, 560.0]])
        _, g = sw.pair_gaps((1, 650.0, 5, 640.0, "swing 62"))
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
                        G[(s, zs, o, zo, "swing 112")] = a
        order = dict(zip(sw.SLOTS, sw.LEVELS))
        c = sw.clashes(G, order, "swing 112")
        self.assertAlmostEqual(c[1]["touch_pct"], 25.0)
        self.assertAlmostEqual(c[2]["touch_pct"], 0.0)
        self.assertAlmostEqual(c[1]["span_span"], -1.0)


if __name__ == "__main__":
    unittest.main()
