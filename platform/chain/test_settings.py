#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The printer's numbers this checkout passes to the chain (settings.sh, and the workbench when it is linked from here) are ones it
takes. Plain python3. Run: python3 platform/chain/test_settings.py"""
import json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../freecad-workbench"))
from print_preflight import printer as pr, where

OURS = os.path.realpath(os.path.join(HERE, "../../cad/data/print-profile.json"))


class Settings(unittest.TestCase):
    def test_the_workbench_and_the_scripts_use_the_same_file(self):
        self.assertEqual(where.CHECKOUT, OURS); self.assertIn("cad/data/print-profile.json", open(os.path.join(HERE, "settings.sh")).read()); self.assertIsNone(pr.unusable(OURS))

    def test_it_comes_through_the_printer_form_unchanged(self):
        old = json.load(open(OURS)); self.assertEqual(pr.problems(pr.answers(old)), {}); self.assertEqual(pr.profile(pr.answers(old), old), old)


if __name__ == "__main__": unittest.main()
