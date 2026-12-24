#!/usr/bin/env python3
"""Every GitHub workflow must load. One that doesn't runs nothing, and its failure isn't in a pull request's list of checks:
refresh-chain.yml ran nothing from 2026-12-23 to 12-24 (vt350#453), because a command held ": " outside quotes.
test-tmp.yml runs this, with every other test file: a broken workflow can't report itself.

Run: python3 platform/testing/test_workflows.py   (needs PyYAML)"""
import glob
import os
import unittest

import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")


class Workflows(unittest.TestCase):
    def test_every_workflow_loads_and_has_jobs(self):
        found = sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.y*ml"))); self.assertGreater(len(found), 5); bad = []
        for p in found:
            try:
                with open(p, encoding="utf-8") as f: d = yaml.safe_load(f)
                if not (isinstance(d, dict) and d.get("jobs")): bad.append(f"{os.path.basename(p)}: no jobs")
            except yaml.YAMLError as e: bad.append(f"{os.path.basename(p)}: line {e.problem_mark.line + 1}: {e.problem}")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
