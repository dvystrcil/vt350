#!/usr/bin/env python3
"""Every GitHub workflow must load. One that doesn't runs nothing, and its failure isn't in a pull request's list of checks:
refresh-chain.yml ran nothing from 2026-12-23 to 12-24 (vt350#453), because a command held ": " outside quotes.
test-tmp.yml runs this, with every other test file: a broken workflow can't report itself.

Run: python3 platform/testing/test_workflows.py   (needs PyYAML)"""
import glob
import os
import re
import unittest

import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
REQUIRED = {"check", "gitleaks", "lint", "test"}   # the checks main's ruleset requires (GitHub: Settings > Rules); keep in step


def load(name):
    with open(os.path.join(ROOT, ".github/workflows", name), encoding="utf-8") as f: return yaml.safe_load(f)


class Workflows(unittest.TestCase):
    def test_every_workflow_loads_and_has_jobs(self):
        found = sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.y*ml"))); self.assertGreater(len(found), 5); bad = []
        for p in found:
            try:
                with open(p, encoding="utf-8") as f: d = yaml.safe_load(f)
                if not (isinstance(d, dict) and d.get("jobs")): bad.append(f"{os.path.basename(p)}: no jobs")
            except yaml.YAMLError as e: bad.append(f"{os.path.basename(p)}: line {e.problem_mark.line + 1}: {e.problem}")
        self.assertEqual(bad, [])

    def test_a_job_that_starts_a_branchs_checks_starts_every_required_one(self):
        """GitHub holds a bot PR's own checks for approval, so a job that starts them (gh workflow run) must start all
        that main requires, or the PR stays blocked (vt350#505 waited for gitleaks and lint)."""
        starters, bad = 0, []
        for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.y*ml"))):
            for job, d in load(os.path.basename(p))["jobs"].items():
                runs = "\n".join(s.get("run", "") for s in d.get("steps", []))
                started = re.findall(r"^\s*gh workflow run (\S+)", runs, re.M)
                if not started: continue
                starters += 1; have = set(); where = f"{os.path.basename(p)} {job}"
                for name in started:
                    w = load(name); have |= set(w["jobs"])
                    # PyYAML reads the key `on` as True
                    if "workflow_dispatch" not in w[True]: bad.append(f"{where}: {name} has no workflow_dispatch")
                if REQUIRED - have: bad.append(f"{where}: doesn't start {sorted(REQUIRED - have)}")
        self.assertGreaterEqual(starters, 2)   # repin and renovate-fixup: a search that finds none proves nothing
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
