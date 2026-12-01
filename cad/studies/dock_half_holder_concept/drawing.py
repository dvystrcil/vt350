# vt350#330: the half holders' (slots 1, 2, 5) concept sheet from sections_fc.py's dwg.json (see there for how to run).
#   python3 drawing.py <dir with dwg.json> [out.html]   (out: <dir>/half-holder-drawing.html; a .html under
#   notes/reference/ gets a full standalone page, with doctype and charset, for the pages workflow)
# The drafting helpers (sections, leaders, balloons, cut lines, dimensions) are the pair sheet's, in its drawing.py.
import json, os, sys
S = sys.argv[1]; O = json.load(open(f"{S}/dwg.json"))
OUT = sys.argv[2] if len(sys.argv) > 2 else f"{S}/half-holder-drawing.html"
HERE = os.path.dirname(os.path.abspath(__file__))


def path(wires, f):
    return " ".join("M" + " L".join(f"{u:.3f},{-v:.3f}" for u, v in (f(p) for p in w)) + " Z" for w in wires)
def poly(w, f): return "M" + " L".join(f"{u:.3f},{-v:.3f}" for u, v in (f(p) for p in w))
class View:
    def __init__(s, u0, u1, v0, v1, scale=5.4): s.b = (u0, u1, v0, v1); s.el = []; s.k = scale
    def add(s, x): s.el.append(x)
    def svg(s, title, sub):
        u0, u1, v0, v1 = s.b
        return (f'<figure><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="{title}" style="width:{(u1 - u0) * s.k:.0f}px">'
                + "".join(s.el) + f'</svg><figcaption><b>{title}</b><span>{sub}</span></figcaption></figure>')
def sect(wires, f, cls): return f'<path class="{cls}" fill-rule="evenodd" d="{path(wires, f)}"/>' if wires else ""
def text(u, v, t, anchor="start", cls="lbl"): return f'<text class="{cls}" x="{u:.2f}" y="{-v:.2f}" text-anchor="{anchor}">{t}</text>'
def lead(u, v, tu, tv, t, anchor="start"):
    return (f'<path class="lead" d="M{tu:.2f},{-tv:.2f} L{u:.2f},{-v:.2f}"/><circle class="dot" cx="{u:.2f}" cy="{-v:.2f}" r="0.55"/>'
            + text(tu + (0.8 if anchor == "start" else -0.8), tv - 0.9, t, anchor))
def ball(u, v, tu, tv, n):
    return (f'<path class="lead" d="M{tu:.2f},{-tv:.2f} L{u:.2f},{-v:.2f}"/><circle class="dot" cx="{u:.2f}" cy="{-v:.2f}" r="0.55"/>'
            f'<circle class="ball" cx="{tu:.2f}" cy="{-tv:.2f}" r="3.2"/>' + text(tu, tv - 1.3, str(n), "middle", "bn"))
def cutline(a, b, name, arrow):
    (u0, v0), (u1, v1) = a, b; du, dv = arrow
    s = f'<path class="cut" d="M{u0:.2f},{-v0:.2f} L{u1:.2f},{-v1:.2f}"/>'
    for (u, v) in (a, b):
        s += f'<path class="cutend" d="M{u:.2f},{-v:.2f} L{u + du * 5:.2f},{-(v + dv * 5):.2f}"/>'
        s += f'<path class="arrow" d="M{u + du * 5:.2f},{-(v + dv * 5):.2f} l{-du * 2 - dv * 1:.2f},{dv * 2 - du * 1:.2f} l{dv * 2:.2f},{du * 2:.2f} Z"/>'
        s += text(u + du * 8.5, v + dv * 8.5 - 1.2, name, "middle", "cutname")
    return s
def dim(a, b, off, t, horiz=True):
    (ua, va), (ub, vb) = a, b
    if horiz:
        y = off; s = f'<path class="ext" d="M{ua:.2f},{-va:.2f} L{ua:.2f},{-y:.2f} M{ub:.2f},{-vb:.2f} L{ub:.2f},{-y:.2f}"/>'
        s += f'<path class="dimln" d="M{min(ua, ub) - 4:.2f},{-y:.2f} L{max(ua, ub) + 4:.2f},{-y:.2f}"/>'
        s += f'<path class="arrow" d="M{min(ua, ub):.2f},{-y:.2f} l-2,-0.6 l0,1.2 Z M{max(ua, ub):.2f},{-y:.2f} l2,-0.6 l0,1.2 Z"/>'
        return s + text(max(ua, ub) + 5, y - 1.1, t, "start", "dimtx")
    x = off; s = f'<path class="ext" d="M{ua:.2f},{-va:.2f} L{x:.2f},{-va:.2f} M{ub:.2f},{-vb:.2f} L{x:.2f},{-vb:.2f}"/>'
    s += f'<path class="dimln" d="M{x:.2f},{-va:.2f} L{x:.2f},{-vb:.2f}"/>'
    s += f'<path class="arrow" d="M{x:.2f},{-min(va, vb):.2f} l-0.6,2 l1.2,0 Z M{x:.2f},{-max(va, vb):.2f} l-0.6,-2 l1.2,0 Z"/>'
    return s + text(x + 1.5, (va + vb) / 2 - 1.1, t, "start", "dimtx")


def secs(V_, sd, f, ctx=True):
    if ctx: V_.add('<g class="thin">' + "".join(f'<path d="{path([w], f)}"/>' for w in sd["ctx"]) + "</g>")
    V_.add(sect(sd["bar"], f, "hbar")); V_.add(sect(sd["plate"], f, "h45")); V_.add(sect(sd["hold"], f, "hnew"))
    V_.add('<g class="screw">' + "".join(sect(w, f, "") for w in sd["screws"]) + "</g>")


s1, s2, s5 = O["slots"]["1"], O["slots"]["2"], O["slots"]["5"]
fv = lambda p: (p[1], -p[0])           # projectEx along -Y: (a, b) -> X = b, Z = -a
xo, xi, xs, xk = s1["xo"], s1["xi"], s1["xs"], s1["xk"]
YF = O["yf"]
# ---------- 1 front view, slot 1 (the idler stack and end bracket thin, the holder heavy)
F = View(-488, -416, 374, 524)
F.add('<g class="thin">' + "".join(f'<path d="{poly(w, fv)}"/>' for w in s1["front_vis"]) + "</g>")
F.add('<g class="hold">' + "".join(f'<path d="{poly(w, fv)}"/>' for w in s1["front_hold"]) + "</g>")
F.add(cutline((xs, 456), (xs, 515), "B", (-1, 0)))
F.add(cutline((-470, 469.3), (-438, 469.3), "C", (0, 1)))
F.add(cutline((-470, 440), (-438, 440), "D", (0, 1)))
F.add(ball(xk, 420, -432, 400, 1)); F.add(lead(xk, 400, -470, 392, "keel (1)", "end"))
F.add(lead(xo - 3, 506, -483, 517, "cap (1)", "start")); F.add(lead(-470, 508, -484, 512, "end bracket", "start"))
F.add(lead(-466, 445, -484, 452, "Y idler stack", "start"))
F.add(dim((xo, 461), (xo, 381.3), -431, "", horiz=False))
F.add(text(-430, 425, "keel", "start", "dimtx")); F.add(text(-430, 422, "to foot", "start", "dimtx"))
# ---------- 2 front view, slot 5 (mirrored)
F5 = View(-60, -2, 374, 524)
F5.add('<g class="thin">' + "".join(f'<path d="{poly(w, fv)}"/>' for w in s5["front_vis"]) + "</g>")
F5.add('<g class="hold">' + "".join(f'<path d="{poly(w, fv)}"/>' for w in s5["front_hold"]) + "</g>")
F5.add(lead(s5["xk"], 420, -14, 400, "keel (1)", "start")); F5.add(lead(-22, 445, -8, 452, "Y idler stack", "end"))
F5.add(lead(-24, 508, -6, 516, "end bracket", "end"))
# ---------- 3 section B-B through the tongue (X = xs), seen from outside (-X): u = -Y (front on the right), v = Z
B = View(40, 150, 410, 522)
bv = lambda p: (-p[1], p[2])
secs(B, s1["sec"]["x_tongue"], bv)
B.add('<path class="bed" d="M105.53,-412 L105.53,-512"/>' + "".join(f'<path class="bedh" d="M105.53,{-v:.1f} l2.2,2.2"/>' for v in range(414, 512, 3)))
B.add(text(110, 440, "print bed: this face down", "start", "note")); B.add(text(110, 436.4, "0.5 chamfer only", "start", "lbl"))
B.add(lead(66, 472, 44, 500, "tongue, 6 (1)", "start")); B.add(lead(70, 475.3, 44, 492, "M3×8 SHCS ×4 (3)", "start"))
B.add(lead(85.5, 489.3, 70, 516, "bar (5)", "start")); B.add(lead(100, 504, 108, 517, "cap (1)", "start"))
B.add(lead(100, 470, 110, 478, "front plate, 10 (1)", "start"))
B.add(lead(88, 445, 44, 418, "idler stack, beside", "start"))
# ---------- 4 section C-C at Z 469.3, from above: u = X, v = Y
C = View(-478, -416, -114, -44)
cv = lambda p: (p[0], p[1])
secs(C, s1["sec"]["z_top"], cv)
C.add(lead(xo - 3, -60, -474, -52, "tongue (1)")); C.add(lead(xo - 1.6, -74.26, -474, -84, "M3 head flush, Ø5.8 × 3.2"))
C.add(lead(-448, -80, -440, -50, "slot 1 plate (2)", "start"))
C.add(text((xo + xi) / 2, -110, "front", "middle", "note"))
C.add(dim((xo - 6, -55.3), (xo, -55.3), -49, "6.0"))
# ---------- 5 section D-D at Z 440, from above: the keel in front of the plate, the idler stack beside it
D = View(-478, -416, -114, -44)
secs(D, s1["sec"]["z_low"], cv)
D.add(lead(xk, -100, -440, -108, "keel (1)", "start")); D.add(lead(-448, -75, -440, -52, "slot 1 plate (2)", "start"))
D.add(lead(-462, -95, -474, -50, "Y idler stack", "start"))
D.add(dim((xo - 0.75, -64), (xo, -64), -47.5, "0.75"))
D.add(text((xo + xi) / 2, -110, "front", "middle", "note"))
# ---------- 6 slot 2, section E-E at Z 440: the parked head's duct beside the plate (option B's 1.6 mm)
x2 = s2["xo"]
E = View(-398, -322, -114, -38)
secs(E, s2["sec"]["z_low"], cv)
E.add(lead(s2["xk"], -100, -356, -108, "keel (1)", "start")); E.add(lead(-363, -75, -356, -46, "slot 2 plate (2)", "start"))
E.add(lead(-380, -60, -394, -44, "slot 1 head's duct, docked", "start"))
r2 = [r for r in s2["room"] if r[0] == 417.0][0][2]
E.add(dim((x2 - r2, -88), (x2, -88), -42.5, f"{r2:.2f}"))
E.add(text((x2 + s2["xi"]) / 2, -110, "front", "middle", "note"))


# ---------- the quadrant: the slot 5 holder alone, third angle (views_fc.py's views.json)
def quadrant(Q):
    G = 30.0                                    # the gap between views, mm
    vw = Q["views"]
    def ext(n):
        ps = [p for w in vw[n]["vis"] for p in w]
        return min(p[0] for p in ps), max(p[0] for p in ps), min(p[1] for p in ps), max(p[1] for p in ps)
    fx0, fx1, fz0, fz1 = ext("front"); tx0, tx1, ty0, ty1 = ext("top"); ry0, ry1, rz0, rz1 = ext("right"); ix0, ix1, iy0, iy1 = ext("iso")
    off = {"front": (0, 0), "top": (0, fz1 + G - ty0), "right": (fx1 + G - ry0, 0)}
    ri = off["right"][0] + ry1                  # the iso: over the side view, its foot level with the top view's
    off["iso"] = (off["right"][0] + (ry0 + ry1) / 2 - (ix0 + ix1) / 2, off["top"][1] + ty0 - iy0 - 8)
    el = []
    def pl(w, o, cls):
        return f'<path class="{cls}" d="M' + " L".join(f"{p[0] + o[0]:.3f},{-(p[1] + o[1]):.3f}" for p in w) + '"/>'
    for n in ("front", "top", "right", "iso"):
        o = off[n]
        if n != "iso": el += [pl(w, o, "qh") for w in vw[n]["hid"]]
        el += [pl(w, o, "qs") for w in vw[n]["smooth"]] + [pl(w, o, "qv") for w in vw[n]["vis"]]
    lab = lambda u, v, t: text(u, v, t, "middle", "qlab")
    el.append(lab((fx0 + fx1) / 2, fz0 - 25, "FRONT")); el.append(lab((tx0 + tx1) / 2, off["top"][1] + ty0 - 14, "TOP"))
    el.append(lab(off["right"][0] + (ry0 + ry1) / 2, rz0 - 25, "RIGHT SIDE (outer face)"))
    el.append(lab(off["iso"][0] + (ix0 + ix1) / 2, off["iso"][1] + iy0 - 6, "ISOMETRIC"))
    I = Q["info"]; zt = Q["size"][2]; ztg = 461.0 - I["z0"]; zb0 = O["bar"][4] - I["z0"]; zb1 = O["bar"][5] - I["z0"]
    # front: overall width and height, the keel's height, the keel's width, the front M5
    el.append(dim((fx0, fz0), (fx1, fz0), fz0 - 7, f"{fx1 - fx0:.1f}"))
    el.append(qdimv(fx0, 0, ztg, fx0 - 7, f"{ztg:.1f}")); el.append(qdimv(fx0, ztg, zt, fx0 - 7, f"{zt - ztg:.1f}"))
    el.append(qdimv(fx0, 0, zt, fx0 - 16, f"{zt:.1f}"))
    el.append(dim((-I["win"], 0), (0, 0), fz0 - 14, f"{I['win']:.2f} keel"))
    # top: overall depth, the tongue, the cap's depth
    oy = off["top"][1]
    el.append(qdimv(tx1, oy + ty0, oy + ty1, tx1 + 7, f"{ty1 - ty0:.2f}"))
    el.append(dim((0, oy + ty1), (6, oy + ty1), oy + ty1 + 6, "6.0 tongue"))
    el.append(qdimv(tx0, oy + 0, oy + 10, tx0 - 6, "10"))
    # right side: the tongue's height, the M3 holes
    orx = off["right"][0]
    el.append(qdimv(orx + ry1, ztg, zb0, orx + ry1 + 7, f"{zb0 - ztg:.1f}"))
    hz = sorted({h[1] for h in Q["holes"]}); hy = sorted({h[0] for h in Q["holes"]})
    el.append(qdimv(orx + ry1, hz[0], hz[1], orx + ry1 + 16, f"{hz[1] - hz[0]:.1f}"))
    el.append(dim((orx + hy[0], hz[1] + 3), (orx + hy[1], hz[1] + 3), zb1 + 14, f"{hy[1] - hy[0]:.1f}"))
    for y, z in Q["holes"]:
        el.append(f'<path class="ctr" d="M{orx + y - 4:.2f},{-z:.2f} L{orx + y + 4:.2f},{-z:.2f} M{orx + y:.2f},{-(z - 4):.2f} L{orx + y:.2f},{-(z + 4):.2f}"/>')
    el.append(lead(orx + hy[1] + 2.4, hz[0] - 1.6, orx + ry1 + 4, hz[0] - 22, "4 × Ø3.4 THRU, c'bore Ø5.8 × 3.2", "start"))
    el.append(text(orx + ry0, -16, "print bed: the front face (Y 0), 0.5 chamfer only", "start", "note"))
    u0 = fx0 - 26; u1 = max(orx + ry1 + 60, off["iso"][0] + ix1 + 6); v0 = rz0 - 32; v1 = max(oy + ty1 + 16, off["iso"][1] + iy1 + 4)
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="Half holder, four views" '
            f'style="width:{(u1 - u0) * 4.6:.0f}px">' + "".join(el) + '</svg><figcaption><b>Slot 5 half holder, four views</b>'
            f'<span>third-angle projection, 1:1 mm; hidden edges dashed. Slots 1 and 2 take its mirror. {Q["size"][0]:.1f} × {Q["size"][1]:.1f} × {Q["size"][2]:.1f} mm, {Q["volume"] / 1000:.1f} cm³</span></figcaption></figure>')


def qdimv(u, va, vb, x, t):
    """vertical dimension from (u, va) to (u, vb), its line at x"""
    s_ = f'<path class="ext" d="M{u:.2f},{-va:.2f} L{x:.2f},{-va:.2f} M{u:.2f},{-vb:.2f} L{x:.2f},{-vb:.2f}"/>'
    s_ += f'<path class="dimln" d="M{x:.2f},{-va:.2f} L{x:.2f},{-vb:.2f}"/>'
    s_ += f'<path class="arrow" d="M{x:.2f},{-min(va, vb):.2f} l-0.6,-2 l1.2,0 Z M{x:.2f},{-max(va, vb):.2f} l-0.6,2 l1.2,0 Z"/>'
    return s_ + f'<text class="dimtx" transform="translate({x - 1.2:.2f},{-(va + vb) / 2:.2f}) rotate(-90)" text-anchor="middle">{t}</text>'


QUAD = quadrant(json.load(open(f"{S}/views.json"))) if os.path.exists(f"{S}/views.json") else ""


def assembly(Q):
    A_ = Q.get("assy")
    if not A_: return ""
    ps = [p for _, w in A_["vis"] for p in w]
    u0, u1 = min(p[0] for p in ps) - 40, max(p[0] for p in ps) + 46; v0, v1 = min(p[1] for p in ps) - 8, max(p[1] for p in ps) + 8
    el = []
    order = ["bar", "plate", "nut", "hold", "m5", "m3", "?"]
    for k in order:
        el += [f'<path class="a-{k} sm" d="M' + " L".join(f"{p[0]:.3f},{-p[1]:.3f}" for p in w) + '"/>' for kk, w in A_["smooth"] if kk == k]
        el += [f'<path class="a-{k}" d="M' + " L".join(f"{p[0]:.3f},{-p[1]:.3f}" for p in w) + '"/>' for kk, w in A_["vis"] if kk == k]
    b = A_["balloons"]
    spots = {"hold": (u0 + 14, b["hold"][1] - 10, 1), "plate": (u0 + 14, b["plate"][1] - 30, 2), "m3": (u1 - 14, b["m3"][1] + 8, 3),
             "m5": (u0 + 14, b["m5"][1] + 4, 4), "nut": (u1 - 14, b["nut"][1] + 14, 4), "bar": (u0 + 14, b["bar"][1] + 16, 5)}
    for k, (tu, tv, n) in spots.items():
        el.append(ball(b[k][0], b[k][1], tu, tv, n))
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="Half holder assembly, isometric" '
            f'style="width:{(u1 - u0) * 6.8:.0f}px">' + "".join(el) + '</svg><figcaption><b>Assembly, isometric</b>'
            '<span>slot 5: the holder (1) on the 2020 bar (5) by 2 M5 screws into drop-in T-nuts (4), and the keyslot plate (2) '
            'by 4 M3 screws (3) into its heat-sets. Seen from the front, right and above; the bar is shown broken off at the tongue\'s face (it runs on 25 mm to its end), so the tongue and its screws show. Balloons as the parts list.</span></figcaption></figure>')


ASSY = assembly(json.load(open(f"{S}/views.json"))) if os.path.exists(f"{S}/views.json") else ""

rows = []
fmt = lambda r: "15+ (free)" if r >= 15 else f"{r:.2f}"
for n, so in (("1", s1), ("2", s2), ("5", s5)):
    rm = {r[0]: r for r in so["room"]}
    near = [x for x in so["near"] if x[2] < 1e-3 and x[1] > 0.01]
    rows.append(f'<tr><td class="n">{n}</td><td>{fmt(rm[381.3][2])}</td><td>{rm[417.0][2]:.2f} ({rm[417.0][3] or "free"})</td>'
                f'<td>{so["cap_out"]:.1f}</td><td>{(near[0][0] + f" {near[0][1]:.2f}") if near else "nothing within 6"}</td>'
                f'<td>{so["old_volume"] / 1000:.1f} → {so["volume"] / 1000:.1f}</td></tr>')
html = open(f"{HERE}/sheet.html").read()
html = (html.replace("%QUAD%", QUAD).replace("%ASSY%", ASSY).replace("%FRONT%", F.svg("Front view, slot 1", "option A in place; parts round it thin"))
            .replace("%FRONT5%", F5.svg("Front view, slot 5", "the same holder, mirrored"))
            .replace("%B%", B.svg("Section B–B", f"at X {xs:.1f}, through the tongue, seen from the left"))
            .replace("%C%", C.svg("Section C–C", "at Z 469.3, the upper screw row, from above"))
            .replace("%D%", D.svg("Section D–D", "at Z 440, below the tongue: 0.75 beside the plate, no room for a tongue"))
            .replace("%E%", E.svg("Section E–E, slot 2", f"at Z 440: {r2:.2f} beside the plate, so a 6 tongue (option B) leaves {r2 - 6:.2f}"))
            .replace("%ROWS%", "\n".join(rows)))
if "notes/reference" in os.path.abspath(OUT):
    head, body = html.split("</style>", 1)
    html = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + "</style>\n</head>\n<body>" + body + "\n</body>\n</html>\n")
open(OUT, "w").write(html)
print("ok", len(html))
