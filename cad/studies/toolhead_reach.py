#!/usr/bin/env python3
"""Where each toolhead's nozzle reaches, its dock, and the printable area, as a reference page (vt350#323).

  python3 cad/studies/toolhead_reach.py [--log cad/data/logs/sweep_toolhead.log] [--out notes/reference/toolhead-reach.html]

Plain Python, read-only on its inputs: the sweep log (refresh step sweep, cad/studies/sweep_toolhead.py), the print
square in sweep_toolhead.py, and print_area.py's cad/data/print-area.svg (refresh step print_area). Writes
notes/reference/toolhead-reach.html, a copy of the SVG in notes/reference/toolhead-reach/, its entry in
notes/reference/index.html (platform/docs/refindex.py) and cad/data/toolhead_reach.json. Refuses (exit 1, nothing
written) a log that didn't finish or lacks a head's reach. Prints "toolhead-reach: OK" last.
Tests: cad/studies/test_toolhead_reach.py.
"""
import argparse
import html
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(REPO, "platform", "docs")]
import print_area  # noqa: E402
import refindex  # noqa: E402
from printer_dimensions import CSS  # noqa: E402

LOG = os.path.join(REPO, "cad", "data", "logs", "sweep_toolhead.log")
SWEEP_SRC = os.path.join(HERE, "sweep_toolhead.py")
SVG = os.path.join(REPO, "cad", "data", "print-area.svg")
OUT = os.path.join(REPO, "notes", "reference", "toolhead-reach.html")
IMG_DIR = os.path.join(REPO, "notes", "reference", "toolhead-reach")
JSON_OUT = os.path.join(REPO, "cad", "data", "toolhead_reach.json")
INDEX = os.path.join(REPO, "notes", "reference", "index.html")
NUM = r"(-?[\d.]+)"
T = r"^\[ *[\d.]+s\] +"


def parse(text):
    """-> dict(lite, chain, heads {name: {dock, y, x_left, x_right, square_y, square_x}}); SystemExit on an unfinished
    or incomplete log"""
    if not re.search(T + r"done \(read-only, nothing saved\)", text, re.M):
        raise SystemExit("toolhead_reach: sweep_toolhead.log didn't finish (no 'done (read-only, nothing saved)')")
    m = re.search(r"vt350-lite-(\d+)\.FCStd", text)
    c = re.search(r"/work/([\w.-]+?)-sweep/", text)
    heads = {}
    for h, x, y, z in re.findall(T + rf"(\w+): docked nozzle tip \({NUM}, {NUM}, {NUM}\)$", text, re.M):
        heads.setdefault(h, {})["dock"] = (float(x), float(y), float(z))
    for h, a, b, s0, s1 in re.findall(T + rf"(\w+) carried: .*nozzle Y reach {NUM} \.\. {NUM} \(print square Y {NUM} \.\. "
                                      rf"{NUM}\)$", text, re.M):
        heads.setdefault(h, {}).update(y=(float(a), float(b)), square_y=(float(s0), float(s1)))
    for h, side, v, edge in re.findall(T + rf"(\w+) head, (left|right) side: first nozzle X with no new overlap {NUM} "
                                       rf"\(print square edge {NUM}\)$", text, re.M):
        heads.setdefault(h, {})[f"x_{side}"] = float(v)
        heads[h][f"edge_{side}"] = float(edge)
    need = ("dock", "y", "x_left", "x_right")
    bad = sorted(h for h, d in heads.items() if any(k not in d for k in need))
    if not heads or bad:
        raise SystemExit(f"toolhead_reach: sweep log incomplete for {bad or 'every head'}")
    return dict(lite=int(m.group(1)) if m else None, chain=c.group(1) if c else None, heads=heads)


def page(d):
    e = lambda s: html.escape(str(s))
    n, pa = d["lite"], d["printable"]
    rows = []
    for h, r in sorted(d["heads"].items()):
        lx, rx = r["x_left"] - r["edge_left"], r["edge_right"] - r["x_right"]
        ry = r["square_y"][1] - r["y"][1]
        rows.append(f'<tr><td>{e(h)}</td><td class="n">{r["dock"][0]:.2f}, {r["dock"][1]:.2f}</td>'
                    f'<td class="n">{r["x_left"]:.1f} .. {r["x_right"]:.1f}</td>'
                    f'<td class="n">{r["edge_left"]:.1f} .. {r["edge_right"]:.1f}</td>'
                    f'<td class="n">{r["y"][0]:.2f} .. {r["y"][1]:.2f}</td>'
                    f'<td class="n">{r["square_y"][0]:.1f} .. {r["square_y"][1]:.1f}</td>'
                    f'<td class="n">L {lx:.1f} · R {rx:.1f} · rear {ry:.2f}</td></tr>')
    loss = ", ".join(f"{k} {v}" for k, v in pa["loss"].items())
    src = f"sweep_toolhead.log (lite-{n}" + (f", chain {d['chain']}" if d["chain"] else "") + ")"
    fig = ('<figure class="hero"><img src="toolhead-reach/print-area.svg" alt="The 350 plate, its print square and the '
           'area every head reaches" width="850" height="950" style="max-width:560px;background:#fff">'
           '<figcaption>print_area.py: the plate, the print square (dashed) and the printable area (green)</figcaption>'
           '</figure>') if d["svg"] else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>VT350 Toolhead Reach</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Reference · vt350-lite-{e(n)} · generated {e(d["generated"])}</div>
  <h1>VT350 toolhead reach</h1>
  <p>Where each head's nozzle can go in <strong>lite-{e(n)}</strong> without touching anything, where it docks, and
  the print area every head reaches. Each reach is found by sweeping the head across the bed and checking every part
  for overlap (<code>cad/studies/sweep_toolhead.py</code>); this page is rewritten from that log on every refresh.</p>
</header>
<div class="stats">
  <div class="stat vol"><small>Print area, W × D</small><b>{pa["width"]:.1f} × {pa["depth"]:.1f} mm</b><small>every head reaches it</small></div>
  <div class="stat vol"><small>Lost against the 350 square</small><b>{sum(pa["loss"].values()):.1f} mm</b><small>{e(loss)} mm</small></div>
  <div class="stat out"><small>Heads swept</small><b>{len(d["heads"])}</b><small>{e(", ".join(sorted(d["heads"])))}</small></div>
</div>
<section class="note">
  <h2>Each head's reach (model X, Y; nozzle tip)</h2>
  <div class="tablewrap"><table>
    <tr><th>Head</th><th>Docked at X, Y</th><th>Reaches X</th><th>Print square X</th><th>Reaches Y</th><th>Print square Y</th><th>Short of the square</th></tr>
    {"".join(rows)}
  </table></div>
  <ul>
    <li>The print area is where <em>every</em> head reaches: the tightest head on each side, clamped to the print
    square (<code>print_area.py</code>).</li>
    <li>X reach is the first nozzle X, stepping in from outside the square, where the head adds no overlap with
    another part; Y reach is the carried head's travel between its front and rear stops.</li>
  </ul>
</section>
{fig}
<footer>
  <div>Source: {e(src)}; print square from <code>sweep_toolhead.py</code>.</div>
  <div>Regenerate: <code>python3 cad/studies/toolhead_reach.py</code> (the refresh's <code>reach</code> step). Tracked in
  <a href="https://github.com/dvystrcil/vt350/issues/323">vt350#323</a>.</div>
</footer>
</div>
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log", default=LOG)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--json", default=JSON_OUT)
    a = ap.parse_args(argv)
    text = open(a.log, encoding="utf-8").read()
    d = parse(text)
    pa = print_area.printable(print_area.parse_reach(text), print_area.parse_plate(open(SWEEP_SRC, encoding="utf-8").read()))
    d.update(printable={k: pa[k] for k in ("width", "depth", "loss", "area", "origin")},
             generated=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), svg=False)
    real = os.path.abspath(a.out) == os.path.abspath(OUT)
    if real and os.path.isfile(SVG):
        os.makedirs(IMG_DIR, exist_ok=True)
        shutil.copyfile(SVG, os.path.join(IMG_DIR, "print-area.svg"))
        d["svg"] = True
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page(d))
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    if real:
        refindex.upsert(INDEX, "toolhead-reach.html", "VT350 Toolhead Reach",
                        f"Where each head's nozzle reaches without touching anything, where it docks, and the print "
                        f"area every head reaches: {pa['width']:.1f} × {pa['depth']:.1f} mm for "
                        f"{len(d['heads'])} swept heads. From the toolhead sweep, so each new lite-N rewrites it.",
                        f"{d['generated'][:10]} · lite-{d['lite']} · vt350#323")
    print(f"lite-{d['lite']}: {len(d['heads'])} heads, print area {pa['width']:.1f} x {pa['depth']:.1f} mm "
          f"-> {os.path.relpath(a.out, REPO)}")
    print("toolhead-reach: OK")


if __name__ == "__main__":
    main()
