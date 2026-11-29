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
# two close-ups (6 px/mm), top view: at first touch, and fully engaged. The lever's outline is its real plan shape
# (cad/data/crossbow_post_probe.json "lever_profile": per 1 mm of Y from the nozzle, its X span, through its Z band)
prof = json.load(open(REPO + "/cad/data/crossbow_post_probe.json"))["lever_profile"]
import math
piv = P.get("pivot_rel")                # the lever's pivot (its Ø4.58 bore), relative to the nozzle
ang = P["post"].get("angle_full", 0.0)  # how far the lever turns about it at full press (deg)
def lever_pts(nxp, turn=0.0):          # plate coords of the lever outline, nozzle at plate X nxp, turned `turn` deg
    a = [(nxp + q["xmin"], ycut + q["y"] - 0.5) for q in prof] + [(nxp + prof[-1]["xmin"], ycut + prof[-1]["y"] + 0.5)]
    b = [(nxp + q["xmax"], ycut + q["y"] + 0.5) for q in reversed(prof)] + [(nxp + prof[0]["xmax"], ycut + prof[0]["y"] - 0.5)]
    pts = a + b
    if not turn or not piv: return pts
    cx, cy = nxp + piv[0], ycut + piv[1]
    def rot(t):
        c, s_ = math.cos(math.radians(t)), math.sin(math.radians(t))
        return [(cx + (x - cx) * c - (y - cy) * s_, cy + (x - cx) * s_ + (y - cy) * c) for x, y in pts]
    tip = lambda q: min(x for x, _ in q)
    return max(rot(turn), rot(-turn), key=tip)   # the direction that pushes the tip +X
K, WX0, WX1, WY0, WY1 = 5.5, -34.0, 44.0, ycut - 31.0, ycut + 15.0
def inset(ox, oy, title, nxp, solid_at, ghost_at=None, note="", turn=0.0):
    X = lambda x: ox + K * (x - WX0); Y = lambda y: oy + K * (WY1 - y)
    w, h = K * (WX1 - WX0), K * (WY1 - WY0)
    cid = f"c{int(ox)}"
    o = [f'<clipPath id="{cid}"><rect x="{ox}" y="{oy}" width="{w}" height="{h}"/></clipPath>',
         f'<rect x="{ox}" y="{oy}" width="{w}" height="{h}" fill="#ffffff" stroke="#333" stroke-width="1.2"/>',
         f'<g clip-path="url(#{cid})">']
    def r(x0, y0, x1, y1, **a):
        at = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in a.items())
        return f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{K * (x1 - x0):.1f}" height="{K * (y1 - y0):.1f}" {at}/>'
    o.append(r(6.5, WY0, WX1, WY1, fill="#2e9e5b", fill_opacity="0.25"))                       # printable
    o.append(r(n0, n1, n2 + 1.0, n3 + 1.0, fill="#c62828", fill_opacity="0.30"))               # the patch
    o.append(f'<line x1="{X(2.5):.1f}" y1="{oy}" x2="{X(2.5):.1f}" y2="{oy + h}" stroke="#333" stroke-dasharray="6 4"/>')
    o.append(f'<line x1="{X(0):.1f}" y1="{oy}" x2="{X(0):.1f}" y2="{oy + h}" stroke="#777"/>')
    o.append(r(ax0, ay0, ax1, ay1, fill="#f28c0f", stroke="#a85a00", stroke_width="1.5"))      # the post arm
    if ghost_at is not None:
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in lever_pts(ghost_at))
        o.append(f'<polygon points="{pts}" fill="none" stroke="#2bb0a8" stroke-width="1.5" stroke-dasharray="4 3"/>')
    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in lever_pts(solid_at, turn))
    o.append(f'<polygon points="{pts}" fill="#2bb0a8" fill-opacity="0.85" stroke="#1a7a74" stroke-width="1.2"/>')
    if piv:
        o.append(f'<circle cx="{X(solid_at + piv[0]):.1f}" cy="{Y(ycut + piv[1]):.1f}" r="{K * 2.29:.1f}" fill="#ffffff" stroke="#1a7a74" stroke-width="1.2"/>')
        o.append(f'<text x="{X(solid_at + piv[0]) + 14:.1f}" y="{Y(ycut + piv[1]) + 4:.1f}" font-size="10" fill="#1a7a74">pivot</text>')
    o.append(f'<circle cx="{X(nxp):.1f}" cy="{Y(ycut):.1f}" r="5" fill="#111"/>')
    o.append(f'<text x="{X(nxp) + 8:.1f}" y="{Y(ycut) + 4:.1f}" font-size="12" font-weight="bold">nozzle X {nxp - 2.5:.1f}, Y {ycut - 2.5:.1f}</text>')
    o.append("</g>")
    o.append(f'<text x="{ox}" y="{oy - 8}" font-size="13" font-weight="bold">{title}</text>')
    o.append(f'<text x="{X(ax1) + 4:.1f}" y="{Y(ay1) - 4:.1f}" font-size="10" fill="#a85a00">post face X {ax1 - 2.5:.1f}</text>')
    for i, line in enumerate(note.split("|")):
        o.append(f'<text x="{ox}" y="{oy + h + 16 + 15 * i}" font-size="11.5" fill="#333">{line}</text>')
    o.append(f'<text x="{X(2.5) + 3:.1f}" y="{oy + h - 6}" font-size="10" fill="#333">print square X 0</text>')
    return "".join(o)
lx0, ly0 = 40, 1000                    # below the print-area drawing
ins = (inset(lx0, ly0, "1. First touch (printer coordinates)", xt, xt,
             note="The lever's tip just meets the post face.|The nozzle is 13.0 mm inside the print square.")
       + inset(lx0 + K * (WX1 - WX0) + 40, ly0, "2. Fully engaged: cutting", xf, xf, ghost_at=xf, turn=ang,
             note=f"The head moved {xt - xf:.0f} mm further (-X). The post turned the lever {ang:.1f} deg|about its pivot (dashed: where it sits unpressed).|The nozzle is at X {xf - 2.5:.1f}, the travel limit."))
src = open(SRC).read()
m = re.match(r'(<svg[^>]*>)(.*)</svg>\s*$', src, re.S)
head, body = m.group(1), m.group(2)
W, H = 850 + SHIFT, 1430
head = re.sub(r'width="\d+" height="\d+" viewBox="0 0 \d+ \d+"', f'width="{W:.0f}" height="{H}" viewBox="0 0 {W:.0f} {H}"', head)
legend = [text(20, 1378, "Option G (vt350#78): orange = the Crossbow post on the left Y 2040 (base + arm), from cad/data/crossbow_ypost_probe.json.", fill="#111"),
          text(20, 1396, "Black arrow = the cut stroke at nozzle Y " + f"{ycut - 2.5:.1f}" + " (printer), z-hop 5 mm first. Red = nozzle positions the head can't print at.", fill="#111"),
          text(20, 1414, "Plate coordinates as the drawing above (plate corner 0,0); printer (Klipper) X/Y = plate - 2.5 (cad/klipper/printer.cfg).", fill="#555")]
out = (head + '<rect width="100%" height="100%" fill="#ffffff"/>'
       + '<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#111"/></marker></defs>'
       + f'<g transform="translate({SHIFT},0)">' + body + "".join(g) + "</g>" + ins + "".join(legend) + "</svg>\n")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(out)
print("wrote", OUT)
