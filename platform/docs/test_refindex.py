#!/usr/bin/env python3
"""Tests for refindex.py (vt350#323): a generated page rewrites only its own entry in the reference index."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refindex  # noqa: E402

INDEX = """<html><body>
  <ul class="pages">
    <li>
      <a href="a.html">A</a>
      <p>about a</p>
      <span class="meta">2026-11-01</span>
    </li>
    <li>
      <a href="dims.html">Dims</a>
      <p>old numbers 719.5</p>
      <span class="meta">2026-11-26 · lite-80</span>
    </li>
    <li>
      <a href="z.html">Z</a>
      <p>about z</p>
      <span class="meta">x</span>
    </li>
  </ul>
</body></html>
"""


class Upsert(unittest.TestCase):
    def test_replaces_only_its_own_entry(self):
        out = refindex.upsert_text(INDEX, "dims.html", "Dims", "new numbers 785.1", "2026-12-01 · lite-86")
        self.assertIn("new numbers 785.1", out)
        self.assertNotIn("719.5", out)
        self.assertIn("about a", out); self.assertIn("about z", out)
        self.assertEqual(out.count("<li>"), 3)
        self.assertLess(out.index("about a"), out.index("new numbers"))      # stays where it was
        self.assertLess(out.index("new numbers"), out.index("about z"))

    def test_adds_a_missing_entry_first(self):
        out = refindex.upsert_text(INDEX, "new.html", "New", "fresh", "m")
        self.assertEqual(out.count("<li>"), 4)
        self.assertLess(out.index("fresh"), out.index("about a"))

    def test_a_link_with_an_anchor_is_the_same_page(self):
        page = INDEX.replace('href="dims.html"', 'href="dims.html#top"')
        out = refindex.upsert_text(page, "dims.html", "Dims", "new", "m")
        self.assertEqual(out.count("<li>"), 3); self.assertNotIn("719.5", out)

    def test_escapes_and_is_idempotent(self):
        a = refindex.upsert_text(INDEX, "dims.html", "Dims", "x < y & z", "m")
        self.assertIn("x &lt; y &amp; z", a)
        self.assertEqual(refindex.upsert_text(a, "dims.html", "Dims", "x < y & z", "m"), a)

    def test_no_list_is_an_error(self):
        with self.assertRaises(ValueError):
            refindex.upsert_text("<html></html>", "dims.html", "D", "t", "m")

    def test_upsert_reports_a_change(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "index.html")
            open(p, "w", encoding="utf-8").write(INDEX)
            self.assertTrue(refindex.upsert(p, "dims.html", "Dims", "new", "m"))
            self.assertFalse(refindex.upsert(p, "dims.html", "Dims", "new", "m"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
