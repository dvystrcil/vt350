#!/usr/bin/env python3
"""platform/freecad-workbench is a fixed copy of one release of Print Preflight, whose home is
https://github.com/dvystrcil/fc-print-preflight (#453). Here nobody edits it: preflight_release.sh puts the next release in.
Plain python3 and git: python3 platform/chain/test_preflight_release.py

It compares git's hash of the folder with the one in preflight-release.json. CI also asks the release itself (preflight_release.sh --check)."""
import json, os, re, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(os.path.join(HERE, "../..")); COPY = "platform/freecad-workbench"
OLD = os.path.join(ROOT, "platform/freecad"); CHAIN = os.path.join(ROOT, COPY, "print_preflight/chain")
SHARED = ("floating", "meshcheck", "printchamfer", "printnote", "teardrop")      # our own scripts import these from platform/freecad
HOW = f"{COPY} is a copy of a release. Change it in https://github.com/dvystrcil/fc-print-preflight, then run platform/chain/preflight_release.sh <tag>"


def git(*a): return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()


class Release(unittest.TestCase):
    def test_the_folder_is_the_release(self):
        with open(os.path.join(HERE, "preflight-release.json"), encoding="utf-8") as f: pin = json.load(f)
        self.assertRegex(pin["release"], r"^v\d+\.\d+\.\d+$"); self.assertEqual(git("rev-parse", "HEAD:" + COPY), pin["tree"], HOW)
        with open(os.path.join(ROOT, COPY, "package.xml"), encoding="utf-8") as f: self.assertEqual("v" + re.search(r"<version>([^<]+)", f.read())[1], pin["release"])

    def test_nothing_in_it_is_changed_and_not_committed(self): self.assertEqual(git("status", "--porcelain", "--", COPY), "", HOW)

    def test_renovate_leaves_the_copy_alone(self):
        """it would update the actions in the copy's own workflows, and then the copy isn't the release any more"""
        with open(os.path.join(ROOT, "renovate.json"), encoding="utf-8") as f: rules = json.load(f)["packageRules"]
        self.assertTrue([r for r in rules if r.get("matchFileNames") == [COPY + "/**"] and r.get("enabled") is False])

    def test_the_shared_modules_have_one_home(self):
        for m in SHARED:
            old, new = os.path.join(OLD, m + ".py"), os.path.join(CHAIN, m + ".py"); self.assertTrue(os.path.islink(old), f"{m}: platform/freecad must hold a link, not a second copy")
            self.assertFalse(os.path.isabs(os.readlink(old)), f"{m}: a full path works on one computer only"); self.assertEqual(os.path.realpath(old), os.path.realpath(new)); self.assertTrue(os.path.isfile(new), m)
        mine = {n for n in os.listdir(CHAIN) if n.endswith(".py")} - {"__init__.py"}; self.assertGreater(len(mine), 10)
        for d in (OLD, HERE): self.assertEqual([n for n in sorted(mine) if os.path.isfile(os.path.join(d, n)) and not os.path.islink(os.path.join(d, n))], [], d)

    def test_scripts_can_import_the_shared_modules_from_the_old_place(self):
        """only platform/freecad on the path, as in our own scripts; stand-ins for the modules that need FreeCAD"""
        run = f"import sys; from unittest import mock; sys.modules.update(FreeCAD=mock.MagicMock(), Part=mock.MagicMock()); sys.path.insert(0, {OLD!r})\n" + "".join(f"import {m}\n" for m in SHARED) + "print(floating.floating_starts, meshcheck.clean_mesh, printchamfer.chamfer, printnote.problems, teardrop.V)"
        r = subprocess.run([sys.executable, "-B", "-c", run], cwd="/", capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_path_from_one_computer_in_the_chains_own_scripts(self):
        found = [n for n in os.listdir(HERE) if n.endswith(".sh")]; self.assertGreater(len(found), 2)
        for n in found:
            with open(os.path.join(HERE, n), encoding="utf-8") as f: self.assertIsNone(re.search(r"/home/\w|/Users/\w", f.read()), n)


if __name__ == "__main__": unittest.main()
