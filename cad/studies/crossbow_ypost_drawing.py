# SPDX-License-Identifier: GPL-3.0-or-later
"""vt350#78, option G on the print-area drawing: cad/data/print-area.svg (plate, print square, printable area, Beacon
mesh) with the post on the left Y 2040, the XY left joint's path under its arm, the cut stroke (the head moves rearward
into the post, which pushes the lever's tip forward: the way it cuts) and the patch the head can't print in, all from cad/data/crossbow_ypost_probe.json. Plain python3, read-only on the model.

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
xn = P["post"]["nozzle_x"] + MX                       # the cut happens at this nozzle X (the travel limit)
yt, yf = P["post"]["nozzle_touch_y"] + MY, P["post"]["nozzle_full_y"] + MY
nb = P["notch_box"]; n0, n1, n2, n3 = nb[0] + MX, nb[1] + MY, nb[2] + MX, nb[3] + MY
ex0, ex1 = -520.0 + MX, -480.0 + MX           # the left Y 2040 (part index, "2040 (3)001")
j0, j1 = -473.5 + MX, -431.5 + MX             # the XY left joint (VC9-JLA) in X; it travels in Y
pr = lambda v: v - 2.5                         # plate -> printer (Klipper)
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
g.append(f'<line x1="{sx(xn):.1f}" y1="{sy(yt):.1f}" x2="{sx(xn + tipx):.1f}" y2="{sy(yt):.1f}" stroke="#2bb0a8" stroke-width="3"/>')
g.append(f'<line x1="{sx(xn) + 6:.1f}" y1="{sy(yt - 8):.1f}" x2="{sx(xn) + 6:.1f}" y2="{sy(yf):.1f}" stroke="#111" stroke-width="2" marker-end="url(#ah)"/>')
for y, c in ((yt, "#111"), (yf, "#c62828")):
    g.append(f'<circle cx="{sx(xn):.1f}" cy="{sy(y):.1f}" r="3.5" fill="{c}"/>')
lx = sx(60)                                    # callouts in the plate's empty middle
calls = [(sy(yt) - 136, "teal: the lever, its tip 38.1 mm left of the nozzle, reaches under the post's arm", sx(xn - 20), sy(yt) - 2),
         (sy(yt) - 114, f"post: front face Y {pr(ay0):.1f}, reaching to X {pr(ax1):.1f} (printer), outside the print square", sx(ax1), sy(ay0)),
         (sy(yt) - 92, f"first touch: nozzle X {pr(xn):.1f}, Y {pr(yt):.1f} (printer)", sx(xn), sy(yt)),
         (sy(yt) - 70, f"full press: nozzle Y {pr(yf):.1f}; the head moves REARWARD (+Y) into the post", sx(xn), sy(yf)),
         (sy(yt) - 48, f"no print here: X {pr(n0):.0f}-{pr(n2):.0f}, Y {pr(n1):.0f}-{pr(n3):.0f} (printer)", sx(n2 + 1), sy(n3))]
for y, s_, px, py in calls:
    g.append(f'<line x1="{lx - 4:.1f}" y1="{y - 4:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="#444" stroke-width="0.8"/>')
    g.append(text(lx, y, s_, fill="#111", font_weight="bold"))
# two close-ups, top view: at first touch, and fully engaged. The lever's outline is its real plan shape
# (cad/data/crossbow_post_probe.json "lever_profile": per 1 mm of Y from the nozzle, its X span, through its Z band)
prof = json.load(open(REPO + "/cad/data/crossbow_post_probe.json"))["lever_profile"]
import math
piv = P.get("pivot_rel")                # the lever's pivot (its Ø4.58 bore), relative to the nozzle
turn_full = P["post"]["sign"] * P["post"]["angle_full"]   # deg, + = counter-clockwise seen from above (as FreeCAD)
def lever_pts(nxp, nyp, turn=0.0):     # plate coords of the lever outline, nozzle at (nxp, nyp), turned `turn` deg
    a = [(nxp + q["xmin"], nyp + q["y"] - 0.5) for q in prof] + [(nxp + prof[-1]["xmin"], nyp + prof[-1]["y"] + 0.5)]
    b = [(nxp + q["xmax"], nyp + q["y"] + 0.5) for q in reversed(prof)] + [(nxp + prof[0]["xmax"], nyp + prof[0]["y"] - 0.5)]
    pts = a + b
    if not turn: return pts
    cx, cy = nxp + piv[0], nyp + piv[1]
    c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(cx + (x - cx) * c - (y - cy) * s_, cy + (x - cx) * s_ + (y - cy) * c) for x, y in pts]
K, WX0, WX1, WY0, WY1 = 5.5, -40.0, 38.0, yt - 30.0, yt + 18.0
def inset(ox, oy, title, nyp, turn=0.0, ghost=False, note=""):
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
    o.append(r(ax0, ay0, ax1, ay1, fill="#f28c0f", stroke="#a85a00", stroke_width="1.5"))      # the post arm
    if ghost:
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in lever_pts(xn, nyp))
        o.append(f'<polygon points="{pts}" fill="none" stroke="#2bb0a8" stroke-width="1.5" stroke-dasharray="4 3"/>')
    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in lever_pts(xn, nyp, turn))
    o.append(f'<polygon points="{pts}" fill="#2bb0a8" fill-opacity="0.85" stroke="#1a7a74" stroke-width="1.2"/>')
    o.append(f'<circle cx="{X(xn + piv[0]):.1f}" cy="{Y(nyp + piv[1]):.1f}" r="{K * 2.29:.1f}" fill="#ffffff" stroke="#1a7a74" stroke-width="1.2"/>')
    o.append(f'<text x="{X(xn + piv[0]) + 14:.1f}" y="{Y(nyp + piv[1]) + 4:.1f}" font-size="10" fill="#1a7a74">pivot</text>')
    o.append(f'<circle cx="{X(xn):.1f}" cy="{Y(nyp):.1f}" r="5" fill="#111"/>')
    o.append(f'<text x="{X(xn) + 8:.1f}" y="{Y(nyp) + 4:.1f}" font-size="12" font-weight="bold">nozzle X {pr(xn):.1f}, Y {pr(nyp):.1f}</text>')
    o.append("</g>")
    o.append(f'<text x="{ox}" y="{oy - 8}" font-size="13" font-weight="bold">{title}</text>')
    o.append(f'<text x="{X(ax1) + 6:.1f}" y="{Y(ay0) - 4:.1f}" font-size="10" fill="#a85a00">post arm: front face Y {pr(ay0):.1f}, end X {pr(ax1):.1f}</text>')
    for i, line in enumerate(note.split("|")):
        o.append(f'<text x="{ox}" y="{oy + h + 16 + 15 * i}" font-size="11.5" fill="#333">{line}</text>')
    o.append(f'<text x="{X(2.5) + 3:.1f}" y="{oy + h - 6}" font-size="10" fill="#333">print square X 0</text>')
    return "".join(o)
lx0, ly0 = 40, 1000                    # below the print-area drawing
ins = (inset(lx0, ly0, "1. First touch (printer coordinates)", yt,
             note="The tip's rear edge just meets the post's front face.|The nozzle is at the travel limit, X 4.0.")
       + inset(lx0 + K * (WX1 - WX0) + 40, ly0, "2. Fully engaged: cutting", yf, turn=turn_full, ghost=True,
             note=f"The head moved {yf - yt:.0f} mm rearward (+Y). The post held the tip, so the lever|turned {abs(turn_full):.1f} deg about its pivot, tip forward: the cutting way.|Dashed: where the lever sits unpressed (it would be inside the post)."))
src = open(SRC).read()
m = re.match(r'(<svg[^>]*>)(.*)</svg>\s*$', src, re.S)
head, body = m.group(1), m.group(2)
W, H = 850 + SHIFT, 1430
head = re.sub(r'width="\d+" height="\d+" viewBox="0 0 \d+ \d+"', f'width="{W:.0f}" height="{H}" viewBox="0 0 {W:.0f} {H}"', head)
legend = [text(20, 1378, "Option G (vt350#78): orange = the Crossbow post on the left Y 2040 (base + arm), from cad/data/crossbow_ypost_probe.json.", fill="#111"),
          text(20, 1396, f"Black arrow = the cut stroke, rearward (+Y) at nozzle X {pr(xn):.1f} (printer), z-hop 5 mm first. Red = nozzle positions the head can't print at.", fill="#111"),
          text(20, 1414, "Plate coordinates as the drawing above (plate corner 0,0); printer (Klipper) X/Y = plate - 2.5 (cad/klipper/printer.cfg).", fill="#555")]
out = (head + '<rect width="100%" height="100%" fill="#ffffff"/>'
       + '<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#111"/></marker></defs>'
       + f'<g transform="translate({SHIFT},0)">' + body + "".join(g) + "</g>" + ins + "".join(legend) + "</svg>\n")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(out)
print("wrote", OUT)
