# vt350#330: a dock bar end bracket's quadrant sheet (four views, third angle) from endbracket_views_fc.py's
# endbracket.json. Styles from the one-piece dock's sheet, so the two read alike.
#   python3 endbracket_drawing.py <dir with endbracket.json> [out.html]
# Also from <dir>, if there: fem/endbracket_fem.json (endbracket_fem_fc.py), screws.json (the measured stack-ups) and
# right-front-left.jpg / right-front.jpg / right-rear.jpg (the right end with slot 5's one piece). IMG_PREFIX: where
# the page finds the images (the reference page: "dock-end-bracket/").
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dock_half_holder_concept"))
from drawlib import text, lead, dim, qdimv, bedmark
S = sys.argv[1]; Q = json.load(open(f"{S}/endbracket.json"))
OUT = sys.argv[2] if len(sys.argv) > 2 else f"{S}/endbracket-drawing.html"
vw = Q["views"]; X, Y, Z = Q["size"]
KQ = 9.0                                     # px per mm: a small part, drawn large


def pl(w, o, cls):
    return f'<path class="{cls}" d="M' + " L".join(f"{p[0] + o[0]:.3f},{-(p[1] + o[1]):.3f}" for p in w) + '"/>'


def ext(n):
    ps = [p for w in vw[n]["vis"] for p in w]
    return min(p[0] for p in ps), max(p[0] for p in ps), min(p[1] for p in ps), max(p[1] for p in ps)


def bore(axis):
    return next(b for b in Q["bores"] if b["axis"] == axis)


def quadrant():
    G = 22.0
    fx0, fx1, fz0, fz1 = ext("front"); tx0, tx1, ty0, ty1 = ext("top"); ry0, ry1, rz0, rz1 = ext("right"); ix0, ix1, iy0, iy1 = ext("iso")
    off = {"front": (0, 0), "top": (0, fz1 + G - ty0), "right": (fx1 + G + 14 - ry0, 0)}
    off["iso"] = (off["right"][0] + (ry0 + ry1) / 2 - (ix0 + ix1) / 2 + 34, off["top"][1] + ty0 - iy0 + 4)
    el = []
    for n in ("front", "top", "right", "iso"):
        o = off[n]
        if n != "iso": el += [pl(w, o, "qh") for w in vw[n]["hid"]]
        el += [pl(w, o, "qs") for w in vw[n]["smooth"]] + [pl(w, o, "qv") for w in vw[n]["vis"]]
    lab = lambda u, v, t: text(u, v, t, "middle", "qlab")
    oy = off["top"][1]; orx = off["right"][0]
    el.append(lab((fx0 + fx1) / 2, fz0 - 17, "FRONT")); el.append(lab((tx0 + tx1) / 2, oy + ty1 + 9, "TOP"))
    el.append(lab(orx + (ry0 + ry1) / 2, rz0 - 17, "RIGHT SIDE"))
    el.append(lab(off["iso"][0] + (ix0 + ix1) / 2, off["iso"][1] + iy0 - 5, "ISOMETRIC"))
    WALL = Q.get("up_mode") == "wall"; z0_ = Q.get("z_min", 0.0)
    if WALL:    # the print bed: the face on the upright, X 0 (front and top views; owner 2026-12-02)
        el.append(bedmark(fx0, fz1, fx0, fz0)); el.append(bedmark(tx0, off["top"][1] + ty1, tx0, off["top"][1] + ty0))
        el.append(text(fx0 - 3, fz1 + 3, "print bed", "end", "note"))
    else:       # the floor on the bar's top, Z 0 (front and right views): it prints standing as fitted
        el.append(bedmark(fx0, 0, fx1, 0)); el.append(bedmark(orx + ry0, 0, orx + ry1, 0))
        el.append(text(fx0 - 2, -4.5, "print bed", "end", "note"))
    bz, bx_ = bore("Z"), bore("X"); bxs = sorted((b for b in Q["bores"] if b["axis"] == "X"), key=lambda b: b["centre"][2])
    # front: the width, the height, the wall and floor
    el.append(dim((fx0, fz0), (fx1, fz0), fz0 - 6, f"{X:g}"))
    el.append(qdimv(fx0, z0_, z0_ + Z, fx0 - 9, f"{Z:g}"))
    if z0_ < -0.01: el.append(qdimv(fx0, z0_, 0, fx0 - 4.5, f"{-z0_:g}"))       # the lip, down the bar's front face
    el.append(dim((0, fz1), (bx_["span"][1], fz1), fz1 + 5, f"{bx_['span'][1]:g} wall"))
    el.append(qdimv(fx1, 0, bz["span"][1], fx1 + 6, f"{bz['span'][1]:g}"))
    by_ = next((b for b in Q["bores"] if b["axis"] == "Y"), None)
    if by_:     # the lip's M5, into the bar's front slot: a circle in the front view
        cx_, cz_ = by_["centre"][0], by_["centre"][2]
        el.append(dim((0, cz_), (cx_, cz_), z0_ - 6, f"{cx_:g}"))
        el.append(qdimv(fx1, cz_, 0, fx1 + 13, f"{-cz_:g}"))
        el.append(lead(cx_ - by_["cb"][0] / 2 * 0.7, cz_ - by_["cb"][0] / 2 * 0.7, fx0 - 6, z0_ - 27,
                       f"Ø{by_['d']:g} thru, counterbore Ø{by_['cb'][0]:g} × {by_['cb'][1]:g}: flush M5 into a T-nut in the bar's front slot"))
    el.append(text(fx1 + 8.5, bz["span"][1] / 2 - 1, "floor", "start", "lbl"))
    # top: the depth, the top-slot bore's place
    el.append(qdimv(tx1, oy + ty0, oy + ty1, tx1 + 14, f"{Y:g}"))
    el.append(dim((0, oy + bz["centre"][1]), (bz["centre"][0], oy + bz["centre"][1]), oy + ty0 - 6, f"{bz['centre'][0]:g}"))
    el.append(qdimv(bz["centre"][0], oy + 0, oy + bz["centre"][1], tx1 + 6, f"{bz['centre'][1]:g}"))
    el.append(lead(bz["centre"][0] + bz["d"] / 2 * 0.7, oy + bz["centre"][1] + bz["d"] / 2 * 0.7, tx1 + 4, oy + ty1 + 4,
                   f"Ø{bz['d']:g} thru, M5 into a T-nut in the bar's top slot"))
    # right side: the upright-slot bore's place
    el.append(dim((orx + 0, rz0), (orx + bx_["centre"][1], rz0), rz0 - 6, f"{bx_['centre'][1]:g}"))
    for k_, b_ in enumerate(bxs):
        el.append(qdimv(orx + ry1, 0, b_["centre"][2], orx + ry1 + 6 + 8 * k_, f"{b_['centre'][2]:g}"))
    el.append(dim((orx + ry0, rz0), (orx + ry1, rz0), rz0 - 12, f"{Y:g}"))
    top_b = bxs[-1]; n_ = len(bxs)
    el.append(lead(orx + top_b["centre"][1] + top_b["d"] / 2 * 0.7, top_b["centre"][2] + top_b["d"] / 2 * 0.7, orx + ry1 + 4, (z0_ + Z + 1 if z0_ < -0.01 else Z + 6),
                   (f"{n_} × " if n_ > 1 else "") + f"Ø{top_b['d']:g} thru, " + ("M5s into T-nuts" if n_ > 1 else "M5 into a T-nut")
                   + " in the upright's inner slot" + (", print upright (round)" if WALL else ", shallow point up")))
    u0 = fx0 - 30; u1 = max(orx + ry1 + 80, off["iso"][0] + ix1 + 6); v0 = min(rz0, z0_) - 34; v1 = max(oy + ty1 + 14, off["iso"][1] + iy1 + 4)
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="Dock bar end bracket, four views" '
            f'style="width:{(u1 - u0) * KQ:.0f}px">' + "".join(el) + f'</svg><figcaption><b>{Q["label"]}, four views</b>'
            f'<span>third-angle projection, 1:1 mm; hidden edges dashed; the heavy line is the print bed ('
            + ("it prints on the face on the upright" if Q.get("up_mode") == "wall" else "it prints standing as fitted") + f'). X from the face on the upright, Y from the front, Z up from the bar\'s top. The right-hand bracket is the '
            f'mirror. {X:g} × {Y:g} × {Z:g} mm, {Q["volume"] / 1000:.1f} cm³ ({Q["model"]}).</span></figcaption></figure>')


css = re.search(r"<style>(.*?)</style>", open(os.path.join(HERE, "..", "dock_half_holder_concept", "onepiece_sheet.html")).read(), re.S).group(1)
html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Dock Bar End Bracket</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@400;600&display=swap">
<style>{css}
/* a small part drawn large: thinner lines than the dock's sheet */
.quad path.qv {{ stroke-width: .2; }} .quad path.qs {{ stroke-width: .09; }} .quad path.qh {{ stroke-width: .11; stroke-dasharray: .9 .6; }}
path.bed {{ stroke-width: .35; }}
</style>
</head>
<body>
<main>
<header><h1>{Q["label"]}</h1></header>
{quadrant()}
<section>
<h2>What it does</h2>
<p>One at each end of the 2020 dock bar, sitting on the bar's top against the frame upright (lite-32, vt350#19). It holds
the bar's height: one M5 into a T-nut in the upright's inner slot, which slides in Z when loosened, and one M5 into a
T-nut in the bar's top slot. No machining of the extrusions. Cast style since lite-86 (R3 outside rounds, the faces on
the bar and the upright milled flat).</p>
{{NOTE}}
</section>
<footer><h2>Sources</h2><p>Built from the model ({Q["model"]}) by <code>cad/studies/dock_end_bracket/</code>:
endbracket_tall_fc.py (the part and its checks), endbracket_fem_fc.py (gmsh + CalculiX through platform/fem/solid.py),
endbracket_drawing.py (this page). Owner decisions of 2026-12-02 in https://github.com/dvystrcil/vt350/issues/330 and
https://github.com/dvystrcil/vt350/pull/367. Earlier design: lite-32 (the end bracket), lite-86 (cast style).</p></footer>
</main>
</body>
</html>
"""
NOTE = ""
if len([b for b in Q["bores"] if b["axis"] == "X"]) > 1:
    ck = Q.get("checks", {}).get("left", {})
    NOTE = (f"<h2>Tall wall (owner 2026-12-02)</h2><p>With one M5 into each upright, both ends' screws lie on one line along "
            f"the bar: a hinge, so the whole tool bar could swivel forward on them. The wall is now {Q['wall_h']:g} mm tall "
            f"(was 20) with two M5s into T-nuts one above the other in the upright's inner slot, {Q['z_bores'][1] - Q['z_bores'][0]:g} mm apart: "
            f"the slot holds both T-nuts, so the wall can't turn, and both still slide in Z to set the bar's height. Both bores "
            f"lie flat in print and get the shallow point (#369). Checks: one valid solid, {ck.get('seats', '?')} flat screw seats, "
            f"no sharp edge, no overlap with the upright, the bar or the docks; {Q['volume'] / 1000:.1f} cm³ "
            f"(was {ck.get('old_volume', 0) / 1000:.1f}).</p>")
if Q.get("hook"):
    NOTE += (f"<h2>Hook and print orientation (owner 2026-12-02)</h2><p>A lip runs {-Q['z_min']:g} mm down the bar's front "
             f"face, {Q['lip_t']:g} mm thick like the docks' front plates, with a third M5 into a T-nut in the bar's front "
             f"slot, counterbored flush. The bar now hangs on the bracket by its front as well as its top, so it can't roll "
             f"forward off the floor screw.</p>")
    if Q.get("up_mode") == "wall":
        NOTE += ("<p>It prints on the face that clamps to the upright (the owner's line): that face comes off the bed flat, "
                 "the two M5s into the upright print upright and round, and the floor, the gusset and the lip all rise "
                 "straight from the bed with no overhang. The bar-top and lip bores lie flat and get the shallow point.</p>")
FEM = os.path.join(S, "fem", "endbracket_fem.json")
if os.path.isfile(FEM):
    fr = json.load(open(FEM)); rows = ""
    for cn, c in fr["cases"].items():
        o = list(c["orientations"].values())
        rows += (f"<tr><td>{cn}</td><td>{o[0]['across_layers_p999_MPa']:.2f}</td><td>{o[1]['across_layers_p999_MPa']:.2f}</td>"
                 f"<td>{c['vm_p999_MPa']:.2f}</td></tr>")
    on = list(next(iter(fr["cases"].values()))["orientations"])
    NOTE += (f"<h2>FEM: stress across the layers</h2><p>A print splits along its layers long before the filament breaks, so "
             f"the table gives the tensile stress across the layers for each way of printing it (99.9th percentile of the "
             f"elements, MPa per {fr['load_N']:g} N; the face on the upright held, gmsh + CalculiX, {fr['elements']} elements). "
             f"Linear: double the load, double the stress.</p><table><tr><th>load ({fr['load_N']:g} N)</th><th>{on[0]}</th>"
             f"<th>{on[1]}</th><th>von Mises</th></tr>{rows}</table>{{FEMNOTE}}")
def femnote(fr):
    cs = fr["cases"]; on = list(next(iter(cs.values()))["orientations"])
    g = lambda c, k: cs[c]["orientations"][on[k]]["across_layers_p999_MPa"]
    tw = next(c for c in cs if c.startswith("twist (forward")); twr = next((c for c in cs if c.startswith("twist rearward")), None)
    ratio = [g(c, 1) / g(c, 0) for c in cs if g(c, 0) > 0]
    at15 = 15.0 / g(tw, 1) * fr["load_N"]
    s = (f"<p>The forward twist sets the size. Standing on the floor puts {min(ratio):.1f}–{max(ratio):.1f}× less stress across the layers "
         f"than printing on the wall ({g(tw, 0):.2f} against {g(tw, 1):.2f} MPa per {fr['load_N']:g} N), because the floor's root to the "
         f"wall then runs along the layers. On the wall, a print reaches about 15 MPa (a cautious figure for PET-GF's layer bond; not "
         f"measured) at roughly {at15:.0f} N pulling forward at the docks, about {at15 / 9.81:.0f} kg on one end: far more than a tool "
         f"change puts on it.")
    if twr and "rearward" in cs:
        s += (f" <b>Front or rear lip</b> (owner's question): the bar pulled away from the lip, held only by the lip's M5 pulling on "
              f"the counterbore's floor, is no worse than the bar pushed into it ({g('rearward', 1):.2f} against {g('forward', 1):.2f} MPa; "
              f"the rearward twist {g(twr, 1):.2f} against {g(tw, 1):.2f} forward). The load ends in the face on the upright either way, "
              f"so the lip stays in front, in line with the docks' front plates.")
    return s + (" The single peaks sit under the small patch the bar-top screw's load is put on: an artefact of the load, "
                "not a real stress.</p>")


FN = ""
if os.path.isfile(FEM): FN = femnote(json.load(open(FEM)))
SC = os.path.join(S, "screws.json")
if os.path.isfile(SC):
    sc = json.load(open(SC))
    FN += ("<h2>Screws</h2><p>All M5×10 SHCS (ISO 4762) into drop-in T-nuts, measured along each axis on the model's extrusions "
           "(platform/freecad/screwcheck.py):</p><table><tr><th>screw</th><th>plastic under the head</th><th>into the slot</th>"
           "<th>clear of the slot floor</th></tr>" + "".join(
               f"<tr><td>{r['name']}</td><td>{r['grip']:g}</td><td>{r['into']:g}</td><td><b>{r['clear']:g}</b></td></tr>" for r in sc)
           + "</table><p>None bottoms out.</p>")
IMG = os.environ.get("IMG_PREFIX", "")
if os.path.isfile(os.path.join(S, "right-front-left.jpg")):
    NOTE += ("<h2>Right end: slot 5's one piece is the hook (owner 2026-12-02)</h2><p>On the right, the lip would land on "
             "slot 5's front plate, on the same stretch of the bar's front face 10 mm from the end. So the right bracket keeps "
             "the tall wall (2 × M5 into the upright) and the floor (1 × M5 into the bar's top slot) and has no lip: slot 5's "
             "one piece, its 10 mm front plate and its own M5 in the bar's front slot, holds the bar's front 3.3 mm away. "
             "No overlap between them; the one piece overlaps nothing else in the printer.</p>"
             + "".join(f'<figure><img src="{IMG}{f}" alt="{a}" style="width:100%"><figcaption>{a}.</figcaption></figure>' for f, a in (
                 ("right-front-left.jpg", "The right end from the front left: the end bracket (light orange) on the upright and the bar's top; slot 5's one piece (white) on the bar's front"),
                 ("right-front.jpg", "From the front right"), ("right-rear.jpg", "From the rear"))))
html = html.replace("{NOTE}", NOTE).replace("{FEMNOTE}", FN)
open(OUT, "w").write(html)
print("ok", len(html), OUT)
