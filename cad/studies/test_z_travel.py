#!/usr/bin/env python3
"""Tests for z_travel.py (vt350#323): it reads every limit from z_sweep.log, refuses an unfinished or incomplete log,
and the committed page and index entry carry the committed JSON's numbers. Plain python:

  python3 cad/studies/test_z_travel.py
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
import z_travel as zt  # noqa: E402

LOG = """[    0.1s] model /work/vt350-lite-86-20261201t052351-bcd7-sweep/in/vt350-lite-86.FCStd (read-only)
[  924.6s] mechanical upper stop with nothing over the bed: bed dZ +105.23, PEI sheet touches Beacon; rail top ends: A +118.00; B +113.60
[  924.6s] z_lower_limit_mm=43.76 (LDO plate top; the probe bracket lands on the backbone)
[  924.6s] Left head carried over the centre: bed dZ +102.43, PEI sheet touches nozzle (brass V6); print height 344.43
[  924.6s] Right head carried over the centre: bed dZ +102.43, PEI sheet touches nozzle (brass V6)001; print height 344.43
[  924.6s] z_upper_limit_mm=388.19 (LDO plate top; Left head carried)
[  924.6s] print_height_mm=344.43 (print-surface top, from the lower stop to the Left nozzle)
[  924.6s] klipper_position_max_mm=344.43 (Klipper Z at the lower stop)
[  924.6s] z_negative_limit_mm=-11.17 (Klipper Z at the mechanical top)
[  924.6s] z_travel_mm=355.60 (the bed's full travel, lower stop to mechanical top)
[  924.6s] klipper_position_max_configured_mm=339.43 (printer.cfg [stepper_z] position_max: 5.00 mm above the lower stop)
[  924.6s] print-surface (PEI spring-steel sheet) top at the model pose 288.161: lower stop 46.16, upper stop 390.59
[  924.6s] verify: 0 problems
[  924.6s] z_sweep: done (read-only, nothing saved)
"""


class Parse(unittest.TestCase):
    def test_reads_every_limit_and_head(self):
        d = zt.parse(LOG)
        self.assertEqual(d["lite"], 86)
        self.assertEqual(d["chain"], "vt350-lite-86-20261201t052351-bcd7")
        self.assertEqual(d["values"]["z_negative_limit"][0], -11.17)
        self.assertEqual(d["values"]["klipper_position_max_configured"][0], 339.43)
        self.assertEqual(sorted(d["values"]), sorted(zt.KEYS))
        self.assertEqual([h["head"] for h in d["heads"]], ["Left", "Right"])
        self.assertEqual(d["heads"][1]["touches"], "nozzle (brass V6)001")
        self.assertEqual(d["top"]["dz"], 105.23)
        self.assertEqual(d["surface"]["lower"], 46.16)

    def test_refuses_an_unfinished_log(self):
        with self.assertRaises(SystemExit):
            zt.parse(LOG.replace("z_sweep: done", "z_sweep: killed"))
        with self.assertRaises(SystemExit):
            zt.parse(LOG.replace("verify: 0 problems", "verify: 2 problems"))

    def test_refuses_a_missing_limit(self):
        with self.assertRaises(SystemExit) as c:
            zt.parse("\n".join(l for l in LOG.splitlines() if "z_travel_mm=" not in l))
        self.assertIn("z_travel_mm=", str(c.exception))

    def test_writes_page_and_json_without_touching_the_index(self):
        with tempfile.TemporaryDirectory() as d:
            log, out, js = (os.path.join(d, f) for f in ("z.log", "z.html", "z.json"))
            open(log, "w").write(LOG)
            before = open(zt.INDEX, encoding="utf-8").read()
            with contextlib.redirect_stdout(io.StringIO()):
                zt.main(["--log", log, "--out", out, "--json", js])
            page = open(out, encoding="utf-8").read()
            self.assertIn("339.43", page); self.assertIn("-11.17", page); self.assertIn("<svg", page)
            self.assertEqual(json.load(open(js))["values"]["print_height"]["mm"], 344.43)
            self.assertEqual(open(zt.INDEX, encoding="utf-8").read(), before)   # only the real page updates the index


class Committed(unittest.TestCase):
    def test_page_and_index_match_the_json(self):
        d = json.load(open(zt.JSON_OUT, encoding="utf-8"))
        page = open(zt.OUT, encoding="utf-8").read()
        index = open(zt.INDEX, encoding="utf-8").read()
        li = index[index.index('<a href="z-travel.html">'):]
        li = li[:li.index("</li>")]
        for k in ("print_height", "klipper_position_max_configured", "z_negative_limit", "z_travel"):
            want = f"{d['values'][k]['mm']:.2f}"
            self.assertIn(want, page, k); self.assertIn(want, li, k)
        self.assertIn(f"lite-{d['lite']}", page)


if __name__ == "__main__":
    unittest.main(verbosity=2)
