#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The printer's numbers this checkout passes to the chain (settings.sh) are ones it takes. Plain python3. Run: python3 platform/chain/test_settings.py"""
import json, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../freecad"))
import preflight
from print_preflight import printer as pr

OURS = os.path.realpath(os.path.join(HERE, "../../cad/data/print-profile.json"))


class Settings(unittest.TestCase):
    def test_the_scripts_pass_our_file_and_the_chain_takes_it(self):
        self.assertIn("cad/data/print-profile.json", open(os.path.join(HERE, "settings.sh")).read()); self.assertIsNone(pr.unusable(OURS))

    def test_it_comes_through_the_printer_form_unchanged(self):
        old = json.load(open(OURS)); self.assertEqual(pr.problems(pr.answers(old)), {}); self.assertEqual(pr.profile(pr.answers(old), old), old)

    def test_no_path_from_one_computer_in_the_scripts(self):
        found = [n for n in os.listdir(HERE) if n.endswith(".sh")]; self.assertGreaterEqual(len(found), 2)
        for n in found:
            with open(os.path.join(HERE, n), encoding="utf-8") as f: self.assertIsNone(re.search(r"/home/\w|/Users/\w", f.read()), n)


if __name__ == "__main__": unittest.main()
