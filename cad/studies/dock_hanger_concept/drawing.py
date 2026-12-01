# vt350#330: the slots 3+4 hanger concept sheet from sections_fc.py's dwg.json (see there for how to run).
#   python3 drawing.py <dir with dwg.json> [out.html]   (out: <dir>/hanger-pair-drawing.html; a .html under
#   notes/reference/ gets a full standalone page, with doctype and charset, for the pages workflow)
import json, os, sys
S = sys.argv[1]; O = json.load(open(f"{S}/dwg.json"))
OUT = sys.argv[2] if len(sys.argv) > 2 else f"{S}/hanger-pair-drawing.html"
HERE = os.path.dirname(os.path.abspath(__file__))
def path(wires, f):
    out = []
    for w in wires:
        pts = [f(p) for p in w]
        out.append("M" + " L".join(f"{u:.3f},{-v:.3f}" for u, v in pts) + " Z")
    return " ".join(out)
def poly(w, f):
    return "M" + " L".join(f"{u:.3f},{-v:.3f}" for u, v in (f(p) for p in w))
class View:
    def __init__(s, u0, u1, v0, v1): s.b = (u0, u1, v0, v1); s.el = []
    def add(s, x): s.el.append(x)
    def svg(s, title, sub):
        u0, u1, v0, v1 = s.b
        return (f'<figure><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="{title}" style="width:{(u1 - u0) * 5.4:.0f}px">'
                + "".join(s.el) + f'</svg><figcaption><b>{title}</b><span>{sub}</span></figcaption></figure>')
def sect(wires, f, cls): return f'<path class="{cls}" fill-rule="evenodd" d="{path(wires, f)}"/>'
def text(u, v, t, anchor="start", cls="lbl"): return f'<text class="{cls}" x="{u:.2f}" y="{-v:.2f}" text-anchor="{anchor}">{t}</text>'
def lead(u, v, tu, tv, t, anchor="start"):
    return (f'<path class="lead" d="M{tu:.2f},{-tv:.2f} L{u:.2f},{-v:.2f}"/><circle class="dot" cx="{u:.2f}" cy="{-v:.2f}" r="0.55"/>'
            + text(tu + (0.8 if anchor == "start" else -0.8), tv - 0.9, t, anchor))
def ball(u, v, tu, tv, n):
    return (f'<path class="lead" d="M{tu:.2f},{-tv:.2f} L{u:.2f},{-v:.2f}"/><circle class="dot" cx="{u:.2f}" cy="{-v:.2f}" r="0.55"/>'
            f'<circle class="ball" cx="{tu:.2f}" cy="{-tv:.2f}" r="3.2"/>' + text(tu, tv - 1.3, str(n), "middle", "bn"))
def cutline(a, b, name, arrow):   # a, b: (u, v) ends; arrow: (du, dv) viewing direction
    (u0, v0), (u1, v1) = a, b; du, dv = arrow
    s = f'<path class="cut" d="M{u0:.2f},{-v0:.2f} L{u1:.2f},{-v1:.2f}"/>'
    for (u, v) in (a, b):
        s += f'<path class="cutend" d="M{u:.2f},{-v:.2f} L{u + du * 5:.2f},{-(v + dv * 5):.2f}"/>'
        s += f'<path class="arrow" d="M{u + du * 5:.2f},{-(v + dv * 5):.2f} l{-du * 2 - dv * 1:.2f},{dv * 2 - du * 1:.2f} l{dv * 2:.2f},{du * 2:.2f} Z"/>'
        s += text(u + du * 8.5, v + dv * 8.5 - 1.2, name, "middle", "cutname")
    return s
def dim(a, b, off, t, horiz=True):  # linear dimension between points a and b (u, v), offset in v (horiz) or u
    (ua, va), (ub, vb) = a, b
    if horiz:
        y = off; s = f'<path class="ext" d="M{ua:.2f},{-va:.2f} L{ua:.2f},{-y:.2f} M{ub:.2f},{-vb:.2f} L{ub:.2f},{-y:.2f}"/>'
        s += f'<path class="dimln" d="M{ua - 4:.2f},{-y:.2f} L{ub + 4:.2f},{-y:.2f}"/>'
        s += f'<path class="arrow" d="M{ua:.2f},{-y:.2f} l-2,-0.6 l0,1.2 Z M{ub:.2f},{-y:.2f} l2,-0.6 l0,1.2 Z"/>'
        return s + text(ub + 5, y - 1.1, t, "start", "dimtx")
    x = off; s = f'<path class="ext" d="M{ua:.2f},{-va:.2f} L{x:.2f},{-va:.2f} M{ub:.2f},{-vb:.2f} L{x:.2f},{-vb:.2f}"/>'
    s += f'<path class="dimln" d="M{x:.2f},{-va:.2f} L{x:.2f},{-vb:.2f}"/>'
    s += f'<path class="arrow" d="M{x:.2f},{-va:.2f} l-0.6,-2 l1.2,0 Z M{x:.2f},{-vb:.2f} l-0.6,2 l1.2,0 Z"/>'
    return s + text(x + 1.5, (va + vb) / 2 - 1.1, t, "start", "dimtx")
# ---------- 1 front view (projection: (a, b) -> X = b, Z = -a)
F = View(-256, -146, 372, 522)
fv = lambda p: (p[1], -p[0])
F.add('<g class="vis">' + "".join(f'<path d="{poly(w, fv)}"/>' for w in O["front_vis"]) + "</g>")
F.add(cutline((-202.42, 377), (-202.42, 514), "B", (-1, 0)))
F.add(cutline((-252, 469.3), (-152, 469.3), "C", (0, 1)))
F.add(ball(-216.5, 494, -236, 516, 1)); F.add(lead(-198.2, 507, -183, 514, "M5 cap screw, top slot (5)")); F.add(ball(-214.5, 400, -238, 420, 2)); F.add(ball(-190, 400, -165, 420, 3))
F.add(ball(-202.42, 440, -168, 452, 1)); F.add(ball(-190.4, 489.3, -160, 498, 5)); F.add(ball(-240, 486, -250, 503, 6))
F.add(lead(-202.42, 425, -178, 440, "keel, front-face plane (1)"))
# ---------- 2 section A-A at Y -74.3 (u = X, v = Z)
A = View(-262, -150, 372, 488)
av = lambda p: (p[0], p[2])
A.add(sect(O["p3"]["y"], av, "h45")); A.add(sect(O["p4"]["y"], av, "h45b")); A.add(sect(O["hang"]["y"], av, "hnew"))
A.add('<g class="screw">' + "".join(sect(s, av, "") for s in O["screws_y"]) + "</g>")
for z in (385.3, 391.3, 469.3, 475.3): A.add(f'<path class="ctr" d="M-213,{-z} L-191,{-z}"/>')
A.add(lead(-207.6, 475.3, -258, 484, "M3×10 SHCS ×8 (4)", "start"))
A.add(lead(-208.6, 469.3, -258, 462, "head in Ø5.8 × 3.2 c'bore", "start"))
A.add(lead(-198.5, 391.3, -190, 402, "M3 heat-set, as now (3)", "start"))
A.add(lead(-205, 385.3, -258, 376, "Ø3.4 clearance, no insert (2)", "start"))
A.add(lead(-202.4, 430, -190, 440, "tongue (1)", "start"))
A.add(text(-213.5, 430, "2", "middle", "bn2")); A.add(text(-191.5, 430, "3", "middle", "bn2"))
# ---------- 3 section B-B at X -202.4, viewed from -X (u = -Y, v = Z)
B = View(30, 142, 372, 522)
bv = lambda p: (-p[1], p[2])
B.add('<g class="thin">' + "".join(f'<path d="{path([w], bv)}"/>' for w in O["p4"]["x_beyond"]) + "</g>")
B.add(sect(O["bar"]["x"], bv, "hbar")); B.add(sect(O["hang"]["x"], bv, "hnew"))
B.add('<g class="screw">' + sect(O["topscr_x"], bv, "") + "</g>"); B.add(lead(85.53, 507, 96, 516, "M5 cap screw (5)")); B.add(lead(93, 502, 104, 509, "top cap (1)"))
B.add('<path class="bed" d="M101.8,-380 L101.8,-506"/>' + "".join(f'<path class="bedh" d="M101.8,{-v:.1f} l2.2,2.2"/>' for v in range(382, 506, 3)))
B.add(text(106.5, 420, "print bed: this face down", "start", "note"))
B.add(text(106.5, 416.4, "0.5 chamfer only, no fillets", "start", "lbl"))
B.add('<g class="screwx">' + "".join(sect(s, bv, "") for s in O["screws_x"]) + "</g>")
B.add('<path class="m5" d="M95.53,-494.3 L108,-494.3 M95.53,-484.3 L108,-484.3"/>')
B.add(lead(85, 489.3, 104, 505, "bar (6)", "start")); B.add(lead(100.5, 465, 104, 452, "front plate (1)", "start"))
B.add(lead(60, 430, 36, 376, "tongue (1)", "start")); B.add(lead(74.3, 391.3, 92, 380, "M3 ×8 (4)", "start"))

# ---------- 4 section C-C at Z 469.3, looking down (u = X, v = Y)
C = View(-252, -156, -108, -46)
cv = lambda p: (p[0], p[1])
C.add(sect(O["p3"]["z"], cv, "h45")); C.add(sect(O["p4"]["z"], cv, "h45b")); C.add(sect(O["hang"]["z"], cv, "hnew"))
C.add('<g class="screw">' + "".join(sect(s, cv, "") for s in O["screws_z"]) + "</g>")
C.add(cutline((-215, -74.3), (-188, -74.3), "A", (0, -1)))
C.add(dim((-203.42, -55.26), (-201.42, -55.26), -51, "2.00"))
C.add(text(-202.42, -104.5, "front", "middle", "note")); C.add(dim((-224.42, -100.53), (-180.42, -100.53), -106.5, "44.0"))
C.add(lead(-212, -99, -250, -92, "front plate (1)")); C.add(lead(-207, -65.3, -250, -58, "slot 3 plate (2)"))
C.add(lead(-197, -62, -186, -52, "slot 4 plate (3)"))
html = open(f"{HERE}/sheet.html").read()
html = html.replace("%FRONT%", F.svg("Front view", "hidden lines omitted")).replace(
    "%A%", A.svg("Section A–A", "at Y −74.3, through 4 of the 8 screws")).replace(
    "%B%", B.svg("Section B–B", "at X −202.4, through the tongue, seen from the left")).replace(
    "%C%", C.svg("Section C–C", "at Z 469.3, the upper screw row, seen from above"))
if "notes/reference" in os.path.abspath(OUT):     # a standalone page: the skeleton the artifact host adds
    head, body = html.split("</style>", 1)
    html = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + "</style>\n</head>\n<body>" + body + "\n</body>\n</html>\n")
open(OUT, "w").write(html)
print("ok", len(html))
