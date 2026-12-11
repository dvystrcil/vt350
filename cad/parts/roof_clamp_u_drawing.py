# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: the roof clamp's (U row) drawing sheet: the base and the cap, four views each (third angle), dimensioned
# from the history file's own sheet, the print bed marked; parts list, roof holes, notes. Plain python.
#   /usr/bin/python3 cad/parts/roof_clamp_u_drawing.py [<dir with roof_clamp_u_views.json>] [out.html]
# The views come from roof_clamp_u_views_fc.py (run it first). Default dir: ~/Documents/VT350/parts/roof-clamp-u/drawing.
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "studies", "dock_half_holder_concept"))
from drawlib import text, lead, dim, qdimv, bedmark
S = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Documents/VT350/parts/roof-clamp-u/drawing")
Q = json.load(open(os.path.join(S, "roof_clamp_u_views.json")))
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(S, "roof-clamp-u.html")
P = Q["params"]; KQ = 9.0
f = lambda x: f"{x:g}" if abs(x - round(x, 2)) < 1e-9 else f"{x:.2f}"
TX, CX = -P["CABLE_D"] / 2, P["TUBE_D"] / 2                    # tube centre -X, cable centre +X (touching)
TB, CB = P["TUBE_D"] + 2 * P["BORE_CLR"], P["CABLE_D"] + 2 * P["BORE_CLR"]


def pl(w, o, cls):
    return f'<path class="{cls}" d="M' + " L".join(f"{p[0] + o[0]:.3f},{-(p[1] + o[1]):.3f}" for p in w) + '"/>'


def ext(vw):
    ps = [p for w in vw["vis"] for p in w]
    return min(p[0] for p in ps), max(p[0] for p in ps), min(p[1] for p in ps), max(p[1] for p in ps)


def lay(vws, G=22.0, gr=20.0):
    """third-angle offsets: top above front, right side right of front, iso up right"""
    fx0, fx1, fz0, fz1 = ext(vws["front"]); tx0, tx1, ty0, ty1 = ext(vws["top"]); ry0, ry1, rz0, rz1 = ext(vws["right"])
    ix0, ix1, iy0, iy1 = ext(vws["iso"])
    off = {"front": (0, 0), "top": (0, fz1 + G - ty0), "right": (fx1 + gr - ry0, 0)}
    off["iso"] = (off["right"][0] + ry1 + 18 - ix0, off["top"][1] + (ty0 + ty1) / 2 - (iy0 + iy1) / 2)
    el = []
    for n in ("front", "top", "right", "iso"):
        o = off[n]
        if n != "iso": el += [pl(w, o, "qh") for w in vws[n]["hid"]]
        el += [pl(w, o, "qs") for w in vws[n]["smooth"]] + [pl(w, o, "qv") for w in vws[n]["vis"]]
    lab = lambda u, v, t: text(u, v, t, "middle", "qlab")
    el.append(lab((fx0 + fx1) / 2, fz0 - 21, "FRONT")); el.append(lab((tx0 + tx1) / 2, off["top"][1] + ty1 + 13, "TOP"))
    el.append(lab(off["right"][0] + (ry0 + ry1) / 2, rz0 - 21, "RIGHT SIDE"))
    el.append(lab(off["iso"][0] + (ix0 + ix1) / 2, off["iso"][1] + iy0 - 6, "ISOMETRIC"))
    return off, el, dict(f=(fx0, fx1, fz0, fz1), t=(tx0, tx1, ty0, ty1), r=(ry0, ry1, rz0, rz1), i=(ix0, ix1, iy0, iy1))


def figure(el, off, E, title, sub, extra_r=70, extra_b=0):
    fx0, fx1, fz0, fz1 = E["f"]; ry0, ry1, rz0, rz1 = E["r"]; ix0, ix1, iy0, iy1 = E["i"]; ty1 = E["t"][3]
    u0 = fx0 - 34; u1 = max(off["right"][0] + ry1 + extra_r, off["iso"][0] + ix1 + 6)
    v0 = min(fz0, rz0) - 30 - extra_b; v1 = max(off["top"][1] + ty1 + 18, off["iso"][1] + iy1 + 4)
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="{title}" '
            f'style="width:{(u1 - u0) * KQ:.0f}px">' + "".join(el) + f'</svg><figcaption><b>{title}</b><span>{sub}</span></figcaption></figure>')


def base_sheet():
    pt = Q["parts"]["base"]; off, el, E = lay(pt["views"])
    fx0, fx1, fz0, fz1 = E["f"]; oy = off["top"][1]; orx = off["right"][0]; ry0, ry1, rz0, rz1 = E["r"]
    H = P["FL_T"] + P["CL_H"]; zi = P["FL_T"] + P["M3_Z"]
    # the print bed: the flange's underside (front, right)
    el += [bedmark(fx0, 0, fx1, 0), bedmark(orx + ry0, 0, orx + ry1, 0), text(fx0 - 2, -4.5, "print bed: 0.5 chamfer only", "start", "note")]
    # FRONT: widths, heights, the inserts' place
    el.append(dim((-P["FL_HW"], 0), (P["FL_HW"], 0), -9, f(2 * P["FL_HW"])))
    el.append(dim((-P["BLK_HW"], H), (P["BLK_HW"], H), H + 5, f(2 * P["BLK_HW"])))
    el.append(qdimv(fx0, 0, P["FL_T"], fx0 - 5, f(P["FL_T"])))
    el.append(qdimv(fx0, 0, H, fx0 - 13, f(H)))
    el.append(dim((-P["M3_DX"], zi), (P["M3_DX"], zi), -15, f(2 * P["M3_DX"])))
    el.append(qdimv(P["BLK_HW"], 0, zi, fx1 + 5, f(zi)))
    # TOP: the flange, the block, the bores, the M5s (all from the leg's line, Y 0)
    el.append(qdimv(fx1, oy + P["FL_Y0"], oy + P["FL_Y1"], fx1 + 16, f(P["FL_Y1"] - P["FL_Y0"])))
    el.append(qdimv(fx1, oy + P["FL_Y0"], oy, fx1 + 6, f(-P["FL_Y0"])))
    el.append(qdimv(P["M5_DX"], oy, oy + P["SLOT_DY"], fx1 + 6, f(P["SLOT_DY"])))
    el.append(dim((-P["M5_DX"], oy + P["SLOT_DY"]), (P["M5_DX"], oy + P["SLOT_DY"]), oy + P["FL_Y1"] + 5, f(2 * P["M5_DX"])))
    el.append(qdimv(-P["BLK_HW"], oy - P["BLK_D"], oy, fx0 - 6, f(P["BLK_D"])))
    el.append(lead(-P["M5_DX"] - P["M5_D"] / 2 * 0.7, oy + P["SLOT_DY"] + P["M5_D"] / 2 * 0.7, fx0 - 6, oy + P["FL_Y1"] + 4,
                   f"A: 2 × Ø{f(P['M5_D'])} thru", "end"))
    # the bores, called out below the front view
    el.append(lead(TX - TB / 2 * 0.7, oy - TB / 2 * 0.7, fx0 - 6, oy + P["FL_Y0"] - 3, f"B: Ø{f(TB)} thru", "end"))
    el.append(lead(CX + CB / 2 * 0.7, oy - CB / 2 * 0.7, fx1 + 3, oy + P["FL_Y0"] - 3, f"C: Ø{f(CB)} thru"))
    # RIGHT: the insert holes' depth from the split face
    el.append(dim((orx - P["SPLIT"] - P["INS_HOLE"], zi), (orx - P["SPLIT"], zi), H + 5, f(P["INS_HOLE"])))
    el.append(dim((orx + P["FL_Y0"], 0), (orx + P["FL_Y1"], 0), -9, f(P["FL_Y1"] - P["FL_Y0"])))
    el.append(lead(orx - P["SPLIT"] - P["INS_HOLE"] / 2, zi + P["INS_D"] / 2, orx + ry1 + 3, zi + 8,
                   f"D: 2 × Ø{f(P['INS_D'])} × {f(P['INS_HOLE'])} deep"))
    sub = (f"third-angle projection, mm; hidden edges dashed; the heavy line is the print bed (it prints flange down, as "
           f"fitted). X across (tube −X, cable +X), Y back from the leg's line, Z up from the roof's top. Outside rounds "
           f"R{f(P['BLK_R'])} (block), R{f(P['FL_R'])} (flange), R2 blend where the block meets the flange; 1.0 chamfer in 0.2 "
           f"steps on top edges. The split face is {f(P['SPLIT'])} in front of the leg's line. {pt['volume'] / 1000:.1f} cm³.")
    return figure(el, off, E, "Base: print 5", sub, extra_r=95)


def cap_sheet():
    pt = Q["parts"]["cap"]; off, el, E = lay(pt["views"], G=18.0)
    fx0, fx1, fz0, fz1 = E["f"]; oy = off["top"][1]; orx = off["right"][0]; ry0, ry1, rz0, rz1 = E["r"]; tx0, tx1, ty0, ty1 = E["t"]
    H = P["CL_H"] - P["CAP_LIFT"]; zm = P["M3_Z"] - P["CAP_LIFT"]
    # the print bed: its back face, Y CAP_D (top view, right side)
    el += [bedmark(tx1, oy + P["CAP_D"], tx0, oy + P["CAP_D"]), bedmark(orx + P["CAP_D"], H, orx + P["CAP_D"], 0)]
    el.append(text(tx1 + 12, oy + P["CAP_D"] + 1, "print bed: 0.5 chamfer only", "start", "note"))
    # FRONT (the split face): width, height, M3s
    el.append(dim((-P["BLK_HW"], 0), (P["BLK_HW"], 0), -7, f(2 * P["BLK_HW"])))
    el.append(qdimv(fx0, 0, H, fx0 - 6, f(H)))
    el.append(dim((-P["M3_DX"], zm), (P["M3_DX"], zm), -13, f(2 * P["M3_DX"])))
    el.append(qdimv(P["BLK_HW"], 0, zm, fx1 + 5, f(zm)))
    el.append(lead(-P["M3_DX"] - P["M3_D"] / 2 * 0.7, zm + P["M3_D"] / 2 * 0.7, fx0 - 6, zm + 8,
                   f"E: 2 × Ø{f(P['M3_D'])} thru", "end"))
    # TOP: depth, the half bores
    el.append(qdimv(fx1, oy + P["SPLIT"], oy + P["CAP_D"], fx1 + 6, f(P["CAP_D"] - P["SPLIT"])))
    el.append(lead(TX - TB / 2 * 0.7, oy + TB / 2 * 0.7, fx0 - 6, oy - 4, f"B, C: half bores", "end"))
    # RIGHT: counterbore depth
    el.append(dim((orx + P["CAP_D"] - P["M3_CBD"], zm), (orx + P["CAP_D"], zm), -7, f(P["M3_CBD"])))
    sub = (f"third-angle projection, mm, drawn as fitted (the same frame as the base, Z from the cap's bottom); the heavy "
           f"line is the print bed: it prints on its back face, so the half bores open upward. The back corners are sharp "
           f"(rounds there overhung the bed); front corners R{f(P['BLK_R'])}. Its bottom sits {f(P['CAP_LIFT'])} over the base's flange. {pt['volume'] / 1000:.1f} cm³.")
    return figure(el, off, E, "Cap: print 5", sub, extra_r=60, extra_b=4)


def asm_fig():
    vw = Q["assembly"]; ps = [p for w in vw["vis"] for p in w]
    u0, u1 = min(p[0] for p in ps) - 4, max(p[0] for p in ps) + 4; v0, v1 = min(p[1] for p in ps) - 4, max(p[1] for p in ps) + 4
    el = [pl(w, (0, 0), "qs") for w in vw["smooth"]] + [pl(w, (0, 0), "qv") for w in vw["vis"]]
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="Assembled" '
            f'style="width:{(u1 - u0) * 6:.0f}px">' + "".join(el) + '</svg><figcaption><b>Assembled, isometric</b><span>base and '
            'cap round the bundle; the screws not drawn.</span></figcaption></figure>')


css = re.search(r"<style>(.*?)</style>", open(os.path.join(HERE, "..", "studies", "dock_half_holder_concept", "onepiece_sheet.html")).read(), re.S).group(1)
r_ = P["CABLE_D"] / 2 + 1.0; sl = P["CABLE_D"] / 2 + P["TUBE_D"] / 2 + 1.0
html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Roof Clamp (U Row)</title>
<meta name="claude:search" content="A dimensioned drafting sheet for a two-piece printed clamp that holds a PTFE tube and a cable on a 3D printer's roof. Third-angle views of the base and the cap with the print bed marked, a parts list, a hole table and the roof holes to cut.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@400;600&display=swap">
<style>{css}
.quad path.qv {{ stroke-width: .2; }} .quad path.qs {{ stroke-width: .09; }} .quad path.qh {{ stroke-width: .11; stroke-dasharray: .9 .6; }}
path.bed {{ stroke-width: .35; }}
</style>
</head>
<body>
<main>
<header><h1>Roof Clamp, U Row (vt350#312)</h1></header>
{base_sheet()}
{cap_sheet()}
<section>
<h2>What it does</h2>
<p>One per tool, on the roof panel over each tool's static leg (X −472.8 / −393.6 / −314.4 / −228.2 / −149.0, Y 474). The
leg hangs plumb from here to its clock wheel. The clamp holds the PTFE tube and the O2S cable side by side, touching,
so neither moves at the roof. The base's two M5s go through the roof panel into the rear top 4040's front top slot
(Y 490). The cap's two M3s go into heat-set inserts in the base and squeeze both bores ({f(2 * P['SPLIT'])} split).</p>
<h2>Parts list (each clamp; × 5)</h2>
<table><tr><th>part</th><th>qty</th><th>note</th></tr>
<tr><td>Base, printed</td><td>1</td><td>flange down, no support</td></tr>
<tr><td>Cap, printed</td><td>1</td><td>back face down, no support</td></tr>
<tr><td>M5×12 SHCS (ISO 4762)</td><td>2</td><td>through the flange and the roof panel</td></tr>
<tr><td>M5 drop-in T-nut, 4040 slot</td><td>2</td><td>in the rear top 4040's front top slot; 5 mm of thread in it</td></tr>
<tr><td>M3×12 SHCS (ISO 4762)</td><td>2</td><td>heads in the cap's counterbores</td></tr>
<tr><td>M3 heat-set insert, Ø4 hole, 5.7 long</td><td>2</td><td>pressed into the base's split face</td></tr>
</table>
<h2>Holes</h2>
<table><tr><th></th><th>hole</th><th>for</th><th>prints</th></tr>
<tr><td>A</td><td>base: 2 × Ø{f(P['M5_D'])} thru the flange, X ±{f(P['M5_DX'])}, Y +{f(P['SLOT_DY'])}</td><td>M5×12 SHCS into T-nuts in the 4040's front top slot</td><td>upright, round</td></tr>
<tr><td>B</td><td>Ø{f(TB)} thru, centre X {f(TX)} on the leg's line</td><td>PTFE tube 4 × {f(P['TUBE_D'])}</td><td>base: upright; cap: half bore, open upward</td></tr>
<tr><td>C</td><td>Ø{f(CB)} thru, centre X +{f(CX)} on the leg's line</td><td>O2S cable {f(P['CABLE_D'])}</td><td>as B</td></tr>
<tr><td>D</td><td>base: 2 × Ø{f(P['INS_D'])} × {f(P['INS_HOLE'])} deep from the split face, X ±{f(P['M3_DX'])}, {f(P['FL_T'] + P['M3_Z'])} up</td><td>M3 heat-set inserts, 5.7 long</td><td>lying flat: 55° point up</td></tr>
<tr><td>E</td><td>cap: 2 × Ø{f(P['M3_D'])} thru, counterbore Ø{f(P['M3_CB'])} × {f(P['M3_CBD'])} from the back</td><td>M3×12 SHCS into D</td><td>upright, round</td></tr>
</table>
<h2>Holes in the roof (new; the roof is not cut yet)</h2>
<p>Per clamp, through the roof panel, the felt strip and its liners: a slot {f(2 * sl)} × {f(2 * r_)} mm (ends R{f(r_)}),
centred on the leg's line at the leg's X, its long side across (X): 1 mm clear round the bundle. Two Ø{f(P['M5_D'])} holes
at X ±{f(P['M5_DX'])}, Y +{f(P['SLOT_DY'])} from the leg's line (over the 4040's slot).</p>
{asm_fig()}
</section>
<footer><h2>Sources</h2><p>Built from {Q["source"]} (sheet Params, Baked_Base, Baked_Cap) by
<code>cad/parts/roof_clamp_u_fc.py</code> (the part and its checks, log cad/data/logs/roof_clamp_u.log),
<code>roof_clamp_u_views_fc.py</code> (the views) and <code>roof_clamp_u_drawing.py</code> (this page). Owner decisions:
https://github.com/dvystrcil/vt350/issues/312 (U row, 2026-12-09; clamps "looks good" and "approved", 2026-12-10).</p></footer>
</main>
</body>
</html>
"""
# one scale for both parts' sheets: the widest fits the page (1180 px), the others shrink with it
ws = [float(w) for w in re.findall(r'class="quad"><svg [^>]*style="width:(\d+)px"', html)]
k = min(1.0, 1180 / max(ws))
html = re.sub(r'(class="quad"><svg [^>]*style="width:)(\d+)px"', lambda m: f'{m.group(1)}{float(m.group(2)) * k:.0f}px"', html)
open(OUT, "w").write(html)
print("ok", len(html), OUT)
