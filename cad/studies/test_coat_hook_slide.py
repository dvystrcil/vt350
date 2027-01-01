#!/usr/bin/env python3
"""python3 cad/studies/test_coat_hook_slide.py   (numpy + scipy; a few seconds)"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coat_hook_slide as ch


class Slide(unittest.TestCase):
    def test_free_collar_matches_the_3d_rod_model(self):
        q = ch.solve(2000.0, 0.42, 167.5, 0)["q"]                       # the 3D rod: (130.0, 630.5) with 36 chords, (127.0, 633.0) with 72
        self.assertLess(abs(q[0] - 124.1), 1.5); self.assertLess(abs(q[1] - 635.5), 1.5)

    def test_collar_stays_on_the_rail_and_slides_to_where_nothing_pushes_it(self):
        rail = ch.line((100, 670), (187.5, 636)); r = ch.solve(2000.0, 0.42, 167.5, 0, rail=rail)
        self.assertAlmostEqual(r["q"][1], rail(r["q"][0]), places=2)
        for dy in (-3, 3):                                              # held a little to either side it costs more
            self.assertGreater(ch.solve(2000.0, 0.42, 167.5, 0, at=(r["q"][0] + dy, rail(r["q"][0] + dy)))["E"], r["E"])

    def test_soft_and_stiff_collars_both_land_on_the_lip_and_reach_the_top(self):
        for EI, T, arc in (ch.CASES[0], ch.CASES[-1]):
            P = ch.dock(EI, T, arc)
            self.assertFalse(P[0]["on"], "starts clear of the rail"); self.assertTrue(P[-1]["on"])
            self.assertLess(P[-1]["q"][0], 112); self.assertGreater(P[-1]["q"][1], 664)
            self.assertTrue(all(p["q"][1] >= ch.RAIL(p["q"][0]) - .05 for p in P if p["q"][0] <= ch.LIP[0]))


if __name__ == "__main__": unittest.main()
