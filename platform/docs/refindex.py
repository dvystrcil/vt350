#!/usr/bin/env python3
"""Keep a generated page's own entry in a reference index current (vt350#323).

A page a refresh step rewrites (its numbers change with each model) also carries a summary in the index page's list.
upsert(index, href, title, text, meta) rewrites that page's <li> in place, or adds one at the top of the list if
there isn't one yet; nothing else in the index changes. Generic (platform/, vt350#122): no printer names; the caller
passes the escaped-as-needed title, text and meta.

The index's list is the first <ul class="pages"> ... </ul>; each entry is
  <li>
    <a href="HREF">TITLE</a>
    <p>TEXT</p>
    <span class="meta">META</span>
  </li>
Test: python3 platform/docs/test_refindex.py
"""
import html
import re


def entry(href, title, text, meta, indent="    "):
    e = lambda s: html.escape(s, quote=False)                  # element text: apostrophes stay readable
    return (f'{indent}<li>\n{indent}  <a href="{html.escape(href)}">{e(title)}</a>\n{indent}  <p>{e(text)}</p>\n'
            f'{indent}  <span class="meta">{e(meta)}</span>\n{indent}</li>\n')


def upsert_text(page, href, title, text, meta):
    """-> the index page's text with HREF's entry replaced (or added first). Raises ValueError without a pages list."""
    m = re.search(r'<ul class="pages">\n', page)
    if not m:
        raise ValueError('no <ul class="pages"> in the index')
    new = entry(href, title, text, meta)
    li = re.compile(r'[ \t]*<li>\s*<a href="' + re.escape(html.escape(href)) + r'(?:#[^"]*)?">.*?</li>\n', re.S)
    found = li.search(page, m.end())
    if found:
        return page[:found.start()] + new + page[found.end():]
    return page[:m.end()] + new + page[m.end():]


def upsert(index_path, href, title, text, meta):
    """rewrite index_path's entry for href; -> True if the file changed"""
    with open(index_path, encoding="utf-8") as f:
        old = f.read()
    new = upsert_text(old, href, title, text, meta)
    if new != old:
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(new)
    return new != old
