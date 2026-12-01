#!/usr/bin/env python3
"""The bed's Z travel as a reference page: its limits, what sets each one, and the Klipper numbers (vt350#323).

  python3 cad/studies/z_travel.py [--log cad/data/logs/z_sweep.log] [--out notes/reference/z-travel.html]

Plain Python, read-only on its input: z_sweep.log (refresh step z_sweep, cad/studies/z_sweep.py), which measures every
limit by boolean contact or ray probe and prints them as key=value lines with what set each. Writes
notes/reference/z-travel.html, its entry in notes/reference/index.html (platform/docs/refindex.py) and
cad/data/z_travel.json. Refuses (exit 1, nothing written) a log that didn't finish or has problems. Prints
"z-travel: OK" last. Tests: cad/studies/test_z_travel.py.
"""
import argparse
import html
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(REPO, "platform", "docs")]
from printer_dimensions import CSS  # noqa: E402
import refindex  # noqa: E402

LOG = os.path.join(REPO, "cad", "data", "logs", "z_sweep.log")
OUT = os.path.join(REPO, "notes", "reference", "z-travel.html")
JSON_OUT = os.path.join(REPO, "cad", "data", "z_travel.json")
INDEX = os.path.join(REPO, "notes", "reference", "index.html")
KEYS = ("z_lower_limit", "z_upper_limit", "print_height", "klipper_position_max", "z_negative_limit", "z_travel",
        "klipper_position_max_configured")
T = r"^\[ *[\d.]+s\] "                                         # the log's time stamp


def parse(text):
    """-> dict(lite, chain, values {key: (mm, why)}, heads [...], top {...}, surface {...}); SystemExit on a log
    that isn't a finished, clean z_sweep run"""
    if not re.search(T + r"z_sweep: done", text, re.M) or not re.search(T + r"verify: 0 problems", text, re.M):
        raise SystemExit("z_travel: z_sweep.log didn't finish cleanly (no 'z_sweep: done' or 'verify: 0 problems')")
    m = re.search(r"vt350-lite-(\d+)\.FCStd", text)
    c = re.search(r"/work/([\w.-]+?)-sweep/", text)
    vals = {}
    for k, v, why in re.findall(T + r"(\w+)_mm=(-?[\d.]+) \((.*)\)$", text, re.M):
        vals[k] = (float(v), why)
    missing = [k for k in KEYS if k not in vals]
    if missing:
        raise SystemExit(f"z_travel: z_sweep.log has no {', '.join(k + '_mm=' for k in missing)}")
    heads = [dict(head=h, dz=float(dz), surface=s, touches=t, print_height=float(ph)) for h, dz, s, t, ph in re.findall(
        T + r"(\w+) head carried over the centre: bed dZ ([+-][\d.]+), (.*?) touches (.*); print height ([\d.]+)$",
        text, re.M)]
    top = re.search(T + r"mechanical upper stop with nothing over the bed: bed dZ ([+-][\d.]+), (.*?) touches (.*?); "
                    r"rail top ends: (.*)$", text, re.M)
    surf = re.search(T + r"print-surface \((.*?)\) top at the model pose ([\d.]+): lower stop ([\d.]+), upper stop "
                     r"([\d.]+)$", text, re.M)
    return dict(lite=int(m.group(1)) if m else None, chain=c.group(1) if c else None, values=vals, heads=heads,
                top=dict(dz=float(top.group(1)), surface=top.group(2), touches=top.group(3), rails=top.group(4))
                if top else None,
                surface=dict(name=surf.group(1), model=float(surf.group(2)), lower=float(surf.group(3)),
                             upper=float(surf.group(4))) if surf else None)


def scale_svg(v):
    """a vertical Klipper-Z scale: the mechanical top above, Z0, the configured and the mechanical lower stops below"""
    marks = [(v["z_negative_limit"][0], "mechanical top", "parked toolhead, rail block at its rail's end", "lim"),
             (0.0, "Z0", "the nozzle on the print surface", "z0"),
             (v["klipper_position_max_configured"][0], "position_max (printer.cfg)", "where Klipper stops the bed", "cfg"),
             (v["klipper_position_max"][0], "mechanical lower stop", "measured: the bed can go no lower", "lim")]
    lo, hi = min(m[0] for m in marks), max(m[0] for m in marks)
    top, bot, W, gap = 30, 420, 680, 50                          # gap: a two-line label's height
    y = lambda z: top + (z - lo) / (hi - lo) * (bot - top)
    e = html.escape
    o = [None,
         f'<rect x="60" y="{y(0):.1f}" width="34" height="{y(v["klipper_position_max_configured"][0]) - y(0):.1f}" '
         'class="zprint"/>',
         f'<line x1="77" y1="{top}" x2="77" y2="{bot}" class="zaxis"/>']
    ys = []                                                       # label rows: spread down from the top ...
    for z, *_ in marks:
        ys.append(max(y(z), ys[-1] + gap) if ys else y(z))
    for i in range(len(ys) - 2, -1, -1):                          # ... and pulled up where they pile past the scale
        ys[i] = min(ys[i], ys[i + 1] - gap) if ys[-1] > bot else ys[i]
    for (z, name, why, cls), ty in zip(marks, ys):
        yy = y(z)
        o.append(f'<line x1="52" y1="{yy:.1f}" x2="102" y2="{yy:.1f}" class="zt {cls}"/>'
                 f'<path d="M102 {yy:.1f} L126 {ty:.1f} L136 {ty:.1f}" class="zl"/>'
                 f'<text x="142" y="{ty + 5:.1f}" class="zn">{e(f"{z:.2f}")}  {e(name)}</text>'
                 f'<text x="142" y="{ty + 22:.1f}" class="zw">{e(why)}</text>')
    o.append(f'<text x="44" y="{(y(0) + y(v["klipper_position_max_configured"][0])) / 2:.1f}" class="zw" '
             f'text-anchor="end" transform="rotate(-90 44 {(y(0) + y(v["klipper_position_max_configured"][0])) / 2:.1f})">'
             'printing</text>')
    h = max(bot, ys[-1]) + 36
    o[0] = f'<svg viewBox="0 0 {W} {h:.0f}" role="img" aria-label="The bed\'s Z travel in Klipper Z, top to bottom">'
    o.append("</svg>")
    return "".join(o)


EXTRA_CSS = """
td.why { white-space: normal; min-width: 260px; color: var(--muted); }
.zprint { fill: var(--vol); fill-opacity: .25; stroke: var(--vol); stroke-width: 2; }
.zaxis { stroke: var(--muted); stroke-width: 2; }
.zt { stroke: var(--fg); stroke-width: 3; }
.zt.z0 { stroke: var(--accent); }
.zt.cfg { stroke: var(--vol); }
.zl { fill: none; stroke: var(--muted); stroke-width: 1; }
.zn { fill: var(--fg); font-family: var(--mono); font-size: 17px; }
.zw { fill: var(--muted); font-family: var(--sans); font-size: 14px; }
.scale { background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: 12px; max-width: 760px; }
.scale svg { width: 100%; height: auto; display: block; }
"""


def page(d):
    e = lambda s: html.escape(str(s))
    v, n = d["values"], d["lite"]
    rows = [("Print height", "print_height", "the print surface, from the bed's lower stop up to the nozzle"),
            ("Klipper position_max, measured", "klipper_position_max", None),
            ("Klipper position_max, configured", "klipper_position_max_configured", None),
            ("Mechanical top (Klipper Z)", "z_negative_limit", None),
            ("Full bed travel", "z_travel", None),
            ("Plate top at the lower stop", "z_lower_limit", None),
            ("Plate top at the upper stop", "z_upper_limit", None)]
    trs = "\n".join(f'<tr><td>{e(label)}</td><td class="n">{v[k][0]:.2f} mm</td><td class="why">{e(v[k][1])}</td></tr>'
                    for label, k, _ in rows)
    heads = "\n".join(f'<tr><td>{e(h["head"])}</td><td class="n">{h["dz"]:+.2f}</td><td class="n">{h["print_height"]:.2f} mm'
                      f'</td><td class="why">{e(h["surface"])} touches {e(h["touches"])}</td></tr>' for h in d["heads"])
    top = d["top"]
    top_li = (f"<li>With no head over the bed, the bed rises {top['dz']:+.2f} mm before {e(top['surface'])} touches "
              f"{e(top['touches'])}. Rail top ends: {e(top['rails'])}.</li>") if top else ""
    surf = d["surface"]
    surf_li = (f"<li>{e(surf['name'])} top: {surf['model']:.2f} at the model pose, {surf['lower']:.2f} at the lower "
               f"stop, {surf['upper']:.2f} at the upper (model Z).</li>") if surf else ""
    margin = v["klipper_position_max"][0] - v["klipper_position_max_configured"][0]
    src = f"z_sweep.log (lite-{n}" + (f", chain {d['chain']}" if d["chain"] else "") + ")"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>VT350 Z Travel</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{CSS}{EXTRA_CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Reference · vt350-lite-{e(n)} · generated {e(d["generated"])}</div>
  <h1>VT350 Z travel</h1>
  <p>How far the bed moves in <strong>lite-{e(n)}</strong>, what stops it at each end, and the numbers Klipper gets.
  Every limit is measured in the model by boolean contact or a ray probe (<code>cad/studies/z_sweep.py</code>), and
  this page is rewritten from that log on every refresh.</p>
</header>
<div class="stats">
  <div class="stat vol"><small>Print height</small><b>{v["print_height"][0]:.2f} mm</b><small>the nozzle on the print surface down to the lower stop</small></div>
  <div class="stat vol"><small>position_max, configured</small><b>{v["klipper_position_max_configured"][0]:.2f}</b><small>{margin:.2f} mm short of the lower stop ({v["klipper_position_max"][0]:.2f})</small></div>
  <div class="stat out"><small>Mechanical top</small><b>{v["z_negative_limit"][0]:.2f}</b><small>Klipper Z, toolhead parked off the bed</small></div>
  <div class="stat out"><small>Full bed travel</small><b>{v["z_travel"][0]:.2f} mm</b><small>lower stop to mechanical top</small></div>
</div>
<div class="scale">{scale_svg(v)}</div>
<section class="note">
  <h2>The limits, and what sets each</h2>
  <div class="tablewrap"><table>
    <tr><th></th><th>Value</th><th>Set by</th></tr>
    {trs}
  </table></div>
</section>
<section class="note">
  <h2>Each head carried over the bed's centre</h2>
  <div class="tablewrap"><table>
    <tr><th>Head</th><th>Bed dZ from the model pose</th><th>Print height</th><th>First contact</th></tr>
    {heads}
  </table></div>
  <ul>
    <li>Klipper Z is the nozzle's height above the print surface, so Z grows as the bed goes <em>down</em>. Z0 is
    the nozzle on the print surface; the mechanical top is above it, at a negative Z.</li>
    {top_li}
    {surf_li}
  </ul>
</section>
<footer>
  <div>Source: {e(src)}.</div>
  <div>Regenerate: <code>python3 cad/studies/z_travel.py</code> (the refresh's <code>z_travel</code> step). Tracked in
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
    d = parse(open(a.log, encoding="utf-8").read())
    d["generated"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page(d))
    js = dict(d, values={k: {"mm": mm, "why": why} for k, (mm, why) in d["values"].items()})
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(js, f, indent=1)
        f.write("\n")
    v = d["values"]
    if os.path.abspath(a.out) == os.path.abspath(OUT):
        refindex.upsert(INDEX, "z-travel.html", "VT350 Z Travel",
                        f"How far the bed moves and what stops it: print height {v['print_height'][0]:.2f} mm, "
                        f"Klipper position_max {v['klipper_position_max_configured'][0]:.2f} (the lower stop is at "
                        f"{v['klipper_position_max'][0]:.2f}), mechanical top at Z {v['z_negative_limit'][0]:.2f}, "
                        f"full travel {v['z_travel'][0]:.2f} mm. Each limit is measured in the model by contact, and "
                        "each new lite-N rewrites the page.", f"{d['generated'][:10]} · lite-{d['lite']} · vt350#323")
    print(f"lite-{d['lite']}: print height {v['print_height'][0]:.2f} mm, position_max "
          f"{v['klipper_position_max_configured'][0]:.2f} -> {os.path.relpath(a.out, REPO)}")
    print("z-travel: OK")


if __name__ == "__main__":
    main()
