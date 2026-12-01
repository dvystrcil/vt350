#!/usr/bin/env python3
"""Tests for toolhead_reach.py (vt350#323): it reads each head's dock and reach from the sweep log, refuses an
unfinished or incomplete log, and the committed page and index entry carry the committed JSON's numbers. Plain python:

  python3 cad/studies/test_toolhead_reach.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolhead_reach as tr  # noqa: E402

LOG = """[    0.1s] model /work/vt350-lite-86-20261201t052351-bcd7-sweep/in/vt350-lite-86.FCStd (read-only)
[   27.5s] Left: docked nozzle tip (-409.70, -52.46, 390.90)
[   27.5s] Right: docked nozzle tip (-80.30, -52.46, 390.90)
[   27.5s] Left carried: nozzle tip Z 390.58; bed top dZ +102.42 (PEI sheet top 288.16 -> 390.58); nozzle Y reach -71.93 .. 370.69 (print square Y 30.5 .. 380.5)
[   27.5s] Right carried: nozzle tip Z 390.59; bed top dZ +102.42 (PEI sheet top 288.16 -> 390.59); nozzle Y reach -71.93 .. 370.69 (print square Y 30.5 .. 380.5)
[  228.9s]    Left head, left side: first nozzle X with no new overlap -416.0 (print square edge -420.0)
[  228.9s]    Left head, right side: first nozzle X with no new overlap -74.0 (print square edge -70.0)
[  469.7s]    Right head, left side: first nozzle X with no new overlap -415.0 (print square edge -420.0)
[  469.7s]    Right head, right side: first nozzle X with no new overlap -74.0 (print square edge -70.0)
[  479.4s] done (read-only, nothing saved)
"""


class Parse(unittest.TestCase):
    def test_reads_each_head(self):
        d = tr.parse(LOG)
        self.assertEqual((d["lite"], d["chain"]), (86, "vt350-lite-86-20261201t052351-bcd7"))
        self.assertEqual(sorted(d["heads"]), ["Left", "Right"])
        r = d["heads"]["Right"]
        self.assertEqual(r["dock"], (-80.3, -52.46, 390.9))
        self.assertEqual(r["y"], (-71.93, 370.69))
        self.assertEqual((r["x_left"], r["edge_left"], r["x_right"]), (-415.0, -420.0, -74.0))

    def test_refuses_an_unfinished_log(self):
        with self.assertRaises(SystemExit):
            tr.parse(LOG.replace("done (read-only, nothing saved)", "killed"))

    def test_refuses_a_head_without_its_x_reach(self):
        with self.assertRaises(SystemExit) as c:
            tr.parse("\n".join(l for l in LOG.splitlines() if "Right head, left side" not in l))
        self.assertIn("Right", str(c.exception))

    def test_writes_page_and_json_without_touching_the_index(self):
        with tempfile.TemporaryDirectory() as d:
            log, out, js = (os.path.join(d, f) for f in ("s.log", "r.html", "r.json"))
            open(log, "w").write(LOG)
            before = open(tr.INDEX, encoding="utf-8").read()
            with contextlib.redirect_stdout(io.StringIO()):
                tr.main(["--log", log, "--out", out, "--json", js])
            page = open(out, encoding="utf-8").read()
            self.assertIn("-80.30, -52.46", page); self.assertIn("-415.0 .. -74.0", page)
            self.assertEqual(json.load(open(js))["printable"]["width"], 341.0)     # the tightest head: Right, -415
            self.assertNotIn("print-area.svg", page)                               # a scratch page doesn't copy it
            self.assertEqual(open(tr.INDEX, encoding="utf-8").read(), before)


class Committed(unittest.TestCase):
    def test_page_and_index_match_the_json(self):
        d = json.load(open(tr.JSON_OUT, encoding="utf-8"))
        page = open(tr.OUT, encoding="utf-8").read()
        index = open(tr.INDEX, encoding="utf-8").read()
        li = index[index.index('<a href="toolhead-reach.html">'):]
        li = li[:li.index("</li>")]
        area = f"{d['printable']['width']:.1f} × {d['printable']['depth']:.1f} mm"
        self.assertIn(area, page); self.assertIn(area, li)
        self.assertIn(f"lite-{d['lite']}", page)
        for h, r in d["heads"].items():
            self.assertIn(f"{r['dock'][0]:.2f}, {r['dock'][1]:.2f}", page, h)
        if d["svg"]:
            self.assertTrue(os.path.isfile(os.path.join(tr.IMG_DIR, "print-area.svg")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
