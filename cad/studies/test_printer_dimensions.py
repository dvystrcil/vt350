#!/usr/bin/env python3
"""Tests for printer_dimensions.py (vt350#323): the committed page carries its JSON's numbers, and the renders fall back
to the newest earlier lite-N when the model has no full render yet. Plain python:

  python3 cad/studies/test_printer_dimensions.py
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import printer_dimensions as pd  # noqa: E402


class Renders(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.old = pd.MODELS
        pd.MODELS = self.d.name

    def tearDown(self):
        pd.MODELS = self.old
        self.d.cleanup()

    def run_dir(self, n, stamp, glamour=True):
        out = os.path.join(self.d.name, "renders", f"vt350-lite-{n}-{stamp}", "out")
        os.makedirs(out)
        if glamour:
            open(os.path.join(out, f"vt350-lite-{n}-glamour.jpg"), "wb").write(b"j")
        return out

    def test_own_render_wins(self):
        self.run_dir(84, "20261128T000000Z")
        own = self.run_dir(86, "20261130T000000Z")
        self.assertEqual(pd.newest_renders(86), (own, 86))

    def test_falls_back_to_the_newest_earlier_model_and_its_newest_run(self):
        self.run_dir(80, "20261126T181955Z")
        late = self.run_dir(80, "20261126T225434Z")
        self.run_dir(84, "20261128T000000Z", glamour=False)      # an unfinished run doesn't count
        self.run_dir(90, "20261210T000000Z")                     # a later model's render never stands in
        self.assertEqual(pd.newest_renders(86), (late, 80))

    def test_lite_100_sorts_after_lite_99(self):
        self.run_dir(99, "20270101T000000Z")
        r = self.run_dir(100, "20261201T000000Z")
        self.assertEqual(pd.newest_renders(100), (r, 100))

    def test_none(self):
        self.assertEqual(pd.newest_renders(86), (None, None))


class CommittedPage(unittest.TestCase):
    """AC2 of #323: the page in notes/reference says what cad/data/printer_dimensions.json says"""

    def test_page_numbers_match_the_json(self):
        d = json.load(open(pd.JSON_OUT, encoding="utf-8"))
        page = open(pd.OUT, encoding="utf-8").read()
        W, D, H = d["outside"]["printer"]
        pr = d["print"]
        for want in (f"{W:.0f} × {D:.0f} × {H:.0f} mm", f"{pr['width']:.1f} × {pr['depth']:.1f} mm",
                     f"{pr['height']:.1f} mm", f"{pr['volume_l']:.1f} L", f"lite-{d['model']}"):
            self.assertIn(want, page)
        index = open(pd.INDEX, encoding="utf-8").read()
        li = index[index.index('<a href="printer-dimensions.html">'):]
        li = li[:li.index("</li>")]
        for want in (f"{W} × {D} × {H} mm", f"{pr['volume_l']} L", f"lite-{d['model']} ·"):
            self.assertIn(want, li)                                # the index's entry says the same
        for img in [l for l in page.split('src="printer-dimensions/')[1:]]:
            self.assertTrue(os.path.isfile(os.path.join(pd.IMG_DIR, img.split('"')[0])), img[:40])


if __name__ == "__main__":
    unittest.main(verbosity=2)
