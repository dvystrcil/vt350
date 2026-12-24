#!/usr/bin/env python3
"""Tests for print-rules.py: every part of ours that is new or changed has a passing receipt (vt350#450).

Run: python3 platform/parts/test_print_rules.py     (stdlib only; no FreeCAD)
"""
import csv
import hashlib
import importlib.util
import json
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("print_rules", os.path.join(HERE, "print-rules.py"))
pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pr)
sha = lambda b: hashlib.sha256(b).hexdigest()
NOTE = {"up": [0, 0, 1], "why_up": "flat", "loads": "none: a cover", "fits": "none: it lies on the desk"}
PROFILE = {"layer_height": 0.2, "chamfer": {"first_layer": 0.5}, "teardrop": {"apex": 0.2}, "wall": {"min_lines": 2}}


class PrintRules(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.root = self.t.name; self.rows = []
        self.write("cad/data/print-profile.json", json.dumps(PROFILE)); self.known({})
        self.part("ours/a.stl", b"A")

    def tearDown(self): self.t.cleanup()

    def write(self, rel, text):
        p = os.path.join(self.root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write(text)

    def known(self, d): self.write("parts/printed/rules-known.json", json.dumps({"parts": d}))

    def part(self, path, body, repo="me/mine"):
        self.rows = [r for r in self.rows if r["path"] != path] + [dict(path=path, repo=repo, sha256=sha(body))]
        p = os.path.join(self.root, "parts/printed/manifest.csv"); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", newline="") as f:
            w = csv.DictWriter(f, ["path", "repo", "sha256"]); w.writeheader(); w.writerows(self.rows)

    def receipt(self, body, path="ours/a", **kw):
        d = dict(result="OK", fails=[], warns=[], note=NOTE, profile=PROFILE, stl_sha256=sha(body)); d.update(kw)
        self.write(f"parts/printed/{path}.receipt.json", json.dumps(d))

    def run_(self, base=None): return pr.check(self.root, "me/mine", base_known=base)

    def test_the_slicer_is_no_reason_for_a_part_of_ours_to_start_in_mid_air(self):
        air = dict(rule="air", text="starts in mid-air, 8.0 above the bed", at=[1, 2, 3]); self.receipt(b"A", note=dict(NOTE, support="slicer"), warns=[air]); bad, _ = self.run_(); self.assertIn("mid-air", " ".join(bad)); self.assertIn("exception", " ".join(bad))
        self.receipt(b"A", note=dict(NOTE, support="slicer")); self.assertEqual(self.run_()[0], [])                    # nothing hangs: the line does no harm
        self.receipt(b"A", warns=[dict(air, text="6.8 mm of wall hangs in air 24.6 above the bed")]); self.assertEqual(self.run_()[0], [])      # as before

    def test_a_new_part_without_a_receipt_fails_and_says_what_to_run(self):
        bad, _ = self.run_()
        self.assertEqual(len(bad), 1); self.assertIn("ours/a.stl", bad[0]); self.assertIn("partchain.sh", bad[0])

    def test_a_passing_receipt_for_this_stl_is_enough(self):
        self.receipt(b"A"); self.assertEqual(self.run_()[0], [])

    def test_a_receipt_for_an_older_stl_does_not_count(self):
        self.receipt(b"OLD"); self.assertIn("another STL", self.run_()[0][0])

    def test_a_failed_receipt_names_the_failure(self):
        self.receipt(b"A", result="FAILED", fails=[dict(rule="wall", text="wall 0.40 thick", at=[1, 2, 3])])
        self.assertIn("wall 0.40 thick", self.run_()[0][0])

    def test_ok_with_failures_listed_is_not_believed(self):
        self.receipt(b"A", fails=[dict(rule="bed", text="sharp", at=None)]); self.assertEqual(len(self.run_()[0]), 1)

    def test_the_note_in_the_receipt_is_checked_again(self):
        self.receipt(b"A", note=dict(NOTE, why_up="")); self.assertIn("why_up", self.run_()[0][0])

    def test_a_receipt_that_is_not_json_fails(self):
        self.write("parts/printed/ours/a.receipt.json", "{"); self.assertIn("can't read", self.run_()[0][0])

    def test_an_older_part_passes_until_it_changes(self):
        self.known({"ours/a.stl": sha(b"A")}); bad, info = self.run_()
        self.assertEqual(bad, []); self.assertEqual(info["known"], ["ours/a.stl"])
        self.part("ours/a.stl", b"B"); self.assertIn("changed", self.run_()[0][0])

    def test_a_known_part_that_now_has_a_receipt_must_leave_the_list(self):
        self.known({"ours/a.stl": sha(b"A")}); self.receipt(b"A"); self.assertIn("take it off", self.run_()[0][0])

    def test_a_known_part_that_is_gone_must_leave_the_list(self):
        self.receipt(b"A"); self.known({"ours/gone.stl": "x"}); self.assertIn("ours/gone.stl", self.run_()[0][0])

    def test_the_known_list_may_only_get_shorter(self):
        self.known({"ours/a.stl": sha(b"A")})
        self.assertEqual(self.run_(base={"ours/a.stl": sha(b"A"), "ours/b.stl": "y"})[0], [])
        self.assertIn("shorter", self.run_(base={})[0][0])
        self.assertIn("shorter", self.run_(base={"ours/a.stl": "other"})[0][0])

    def test_upstream_parts_are_left_alone(self):
        self.receipt(b"A"); self.part("voron/x.stl", b"X", repo="VoronDesign/Voron-Trident")
        self.assertEqual(self.run_()[0], [])

    def test_other_printer_numbers_are_a_warning(self):
        self.receipt(b"A", profile=dict(PROFILE, layer_height=0.3)); bad, info = self.run_()
        self.assertEqual(bad, []); self.assertEqual(len(info["warn"]), 1)


if __name__ == "__main__":
    unittest.main()
