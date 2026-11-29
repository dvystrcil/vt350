# SPDX-License-Identifier: GPL-3.0-or-later
"""vt350#78, option G on the print-area drawing: cad/data/print-area.svg (plate, print square, printable area, Beacon
mesh) with the post on the left Y 2040, the XY left joint's path under its arm, the cut stroke and the patch the head
can't print in, all from cad/data/crossbow_ypost_probe.json. Plain python3, read-only on the model.

    python3 cad/studies/crossbow_ypost_drawing.py     # -> cad/renders/c78-depressor/print-area-ypost.svg
"""
import json, os, re
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = REPO + "/cad/data/print-area.svg"
OUT = REPO + "/cad/renders/c78-depressor/print-area-ypost.svg"
P = json.load(open(REPO + "/cad/data/crossbow_ypost_probe.json"))
# print-area.svg: 2 px per mm, plate corner (0, 0) at svg (70, 780), Y up. Plate = model + (422.5, -28.0)
# (print square corner = model (-420.0, 30.5) = plate (2.5, 2.5); cad/klipper/printer.cfg)
S, OX, OY, SHIFT = 2.0, 70.0, 780.0, 130.0
MX, MY = 422.5, -28.0
def sx(px): return OX + S * px
def sy(py): return OY - S * py
def rect(x0, y0, x1, y1, **a):   # plate mm
    at = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in a.items())
    return f'<rect x="{sx(x0):.1f}" y="{sy(y1):.1f}" width="{S * (x1 - x0):.1f}" height="{S * (y1 - y0):.1f}" {at}/>'
def text(x, y, s, **a):
    at = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in a.items())
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="12" {at}>{s}</text>'
arm, base = P["post"]["arm"], P["post"]["base"]
pl = lambda b: (b[0] + MX, b[1] + MY, b[3] + MX, b[4] + MY)
ax0, ay0, ax1, ay1 = pl(arm); bx0, by0, bx1, by1 = pl(base)
ycut = P["y_cut"] + MY
xt, xf = P["post"]["nozzle_touch"] + MX, P["post"]["nozzle_full"] + MX
nb = P["notch_box"]; n0, n1, n2, n3 = nb[0] + MX, nb[1] + MY, nb[2] + MX, nb[3] + MY
ex0, ex1 = -520.0 + MX, -480.0 + MX           # the left Y 2040 (part index, "2040 (3)001")
j0, j1 = -473.5 + MX, -431.5 + MX             # the XY left joint (VC9-JLA) in X; it travels in Y
g = []
g.append(rect(ex0, -40, ex1, 395, fill="#9aa3ad", stroke="#5b636b", stroke_width="1"))
g.append(text(sx((ex0 + ex1) / 2), sy(395) - 6, "left Y 2040", text_anchor="middle", fill="#3b4249"))
g.append(rect(j0, -40, j1, 395, fill="#1f5fbf", fill_opacity="0.10", stroke="#1f5fbf", stroke_width="1", stroke_dasharray="3 3"))
jx, jy = sx((j0 + j1) / 2) + 4, sy(-20)
g.append(f'<text x="{jx:.1f}" y="{jy:.1f}" font-size="12" fill="#1f5fbf" transform="rotate(-90 {jx:.1f} {jy:.1f})">XY left joint\'s path along Y (it passes under the arm)</text>')
g.append(rect(bx0, by0, bx1, by1, fill="#f28c0f", stroke="#a85a00", stroke_width="1.5"))
g.append(rect(ax0, ay0, ax1, ay1, fill="#f28c0f", stroke="#a85a00", stroke_width="1.5"))
g.append(rect(n0, n1, n2 + 1.0, n3 + 1.0, fill="#c62828", fill_opacity="0.45", stroke="#c62828", stroke_width="1.5"))
tipx = -38.06                                   # the lever tip, relative to the nozzle (the probe's log)
g.append(f'<line x1="{sx(xt):.1f}" y1="{sy(ycut) - 1:.1f}" x2="{sx(xt + tipx):.1f}" y2="{sy(ycut) - 1:.1f}" stroke="#2bb0a8" stroke-width="3"/>')
g.append(f'<line x1="{sx(xt + 6):.1f}" y1="{sy(ycut):.1f}" x2="{sx(xf):.1f}" y2="{sy(ycut):.1f}" stroke="#111" stroke-width="2" marker-end="url(#ah)"/>')
for x, c in ((xt, "#111"), (xf, "#c62828")):
    g.append(f'<circle cx="{sx(x):.1f}" cy="{sy(ycut):.1f}" r="3.5" fill="{c}"/>')
lx = sx(60)                                    # callouts above the post, in the plate's empty middle
calls = [(sy(ycut) - 114, f"teal: the lever, its tip 38.1 mm left of the nozzle; it reaches out to the post", sx(xt - 20), sy(ycut) - 2),
         (sy(ycut) - 92, f"post face X {ax1 - 2.5:.1f} (printer), outside the print square", sx(ax1), sy(ay1)),
         (sy(ycut) - 70, f"first touch: nozzle X {xt - 2.5:.1f}, Y {ycut - 2.5:.1f} (printer)", sx(xt), sy(ycut)),
         (sy(ycut) - 48, f"full press: nozzle X {xf - 2.5:.1f} (printer position_min)", sx(xf), sy(ycut)),
         (sy(ycut) - 26, f"no print here: X {n0 - 2.5:.0f}-{n2 - 2.5:.0f}, Y {n1 - 2.5:.0f}-{n3 - 2.5:.0f} (printer); the lever would hit the post", sx(n2 + 1), sy(n1))]
for y, s, px, py in calls:
    g.append(f'<line x1="{lx - 4:.1f}" y1="{y - 4:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="#444" stroke-width="0.8"/>')
    g.append(text(lx, y, s, fill="#111", font_weight="bold"))
src = open(SRC).read()
m = re.match(r'(<svg[^>]*>)(.*)</svg>\s*$', src, re.S)
head, body = m.group(1), m.group(2)
W, H = 850 + SHIFT, 1010
head = re.sub(r'width="\d+" height="\d+" viewBox="0 0 \d+ \d+"', f'width="{W:.0f}" height="{H}" viewBox="0 0 {W:.0f} {H}"', head)
legend = [text(20, 968, "Option G (vt350#78): orange = the Crossbow post on the left Y 2040 (base + arm), from cad/data/crossbow_ypost_probe.json.", fill="#111"),
          text(20, 986, "Black arrow = the cut stroke at nozzle Y " + f"{ycut - 2.5:.1f}" + " (printer), z-hop 5 mm first. Red = nozzle positions the head can't print at.", fill="#111"),
          text(20, 1004, "Plate coordinates as the drawing above (plate corner 0,0); printer (Klipper) X/Y = plate - 2.5 (cad/klipper/printer.cfg).", fill="#555")]
out = (head + '<rect width="100%" height="100%" fill="#ffffff"/>'
       + '<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#111"/></marker></defs>'
       + f'<g transform="translate({SHIFT},0)">' + body + "".join(g) + "</g>" + "".join(legend) + "</svg>\n")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(out)
print("wrote", OUT)
