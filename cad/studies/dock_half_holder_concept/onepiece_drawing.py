# vt350#330: the one-piece single dock's sheet from onepiece_fc.py's onepiece.json (see there for how to run).
#   python3 onepiece_drawing.py <dir with onepiece.json> [out.html]   (a .html under notes/reference/ gets a full
#   standalone page, with doctype and charset, for the pages workflow)
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from drawlib import text, lead, ball, dim, qdimv, bedmark
S = sys.argv[1]; Q = json.load(open(f"{S}/onepiece.json"))
OUT = sys.argv[2] if len(sys.argv) > 2 else f"{S}/onepiece-drawing.html"
L = Q["levels"]; vw = Q["views"]
KQ = 4.6                                    # px per mm on the sheet


def pl(w, o, cls):
    return f'<path class="{cls}" d="M' + " L".join(f"{p[0] + o[0]:.3f},{-(p[1] + o[1]):.3f}" for p in w) + '"/>'


def ext(n):
    ps = [p for w in vw[n]["vis"] for p in w]
    return min(p[0] for p in ps), max(p[0] for p in ps), min(p[1] for p in ps), max(p[1] for p in ps)


def quadrant():
    G = 34.0
    fx0, fx1, fz0, fz1 = ext("front"); tx0, tx1, ty0, ty1 = ext("top"); ry0, ry1, rz0, rz1 = ext("right"); ix0, ix1, iy0, iy1 = ext("iso")
    off = {"front": (0, 0), "top": (0, fz1 + G - ty0), "right": (fx1 + G + 10 - ry0, 0)}
    off["iso"] = (off["right"][0] + (ry0 + ry1) / 2 - (ix0 + ix1) / 2 + 10, off["top"][1] + ty0 - iy0 - 6)
    el = []
    for n in ("front", "top", "right", "iso"):
        o = off[n]
        if n != "iso": el += [pl(w, o, "qh") for w in vw[n]["hid"]]
        el += [pl(w, o, "qs") for w in vw[n]["smooth"]] + [pl(w, o, "qv") for w in vw[n]["vis"]]
    lab = lambda u, v, t: text(u, v, t, "middle", "qlab")
    el.append(lab((fx0 + fx1) / 2, fz0 - 26, "FRONT")); el.append(lab((tx0 + tx1) / 2, off["top"][1] + ty0 - 14, "TOP"))
    el.append(lab(off["right"][0] + (ry0 + ry1) / 2, rz0 - 26, "RIGHT SIDE (pad side)"))
    el.append(lab(off["iso"][0] + (ix0 + ix1) / 2, off["iso"][1] + iy0 - 6, "ISOMETRIC"))
    # the print bed: the plate's outer face, X 0 (front and top views)
    el.append(bedmark(0, fz0, 0, fz1)); oy = off["top"][1]; el.append(bedmark(0, oy + ty0, 0, oy + ty1))
    el.append(text(-3, fz0 + 40, "print bed", "end", "note"))
    zt = Q["size"][2]; zf = L["front_z0"]
    # front: the widths, the heights
    el.append(dim((fx0, fz0), (fx1, fz0), fz0 - 7, f"{fx1 - fx0:.1f}"))
    el.append(dim((0, fz0), (L["win"], fz0), fz0 - 15, f"{L['win']:.2f} keel"))
    el.append(qdimv(fx1, 0, zf, fx1 + 8, f"{zf:.1f}")); el.append(qdimv(fx1, zf, zt, fx1 + 8, f"{zt - zf:.1f}"))
    el.append(qdimv(fx1, 0, zt, fx1 + 17, f"{zt:.1f}"))
    el.append(lead(L["m5_x"] + 3.2, L["m5_front_z"] + 2.5, fx1 + 22, L["m5_front_z"] + 14, "M5: Ø5.5, c'bore Ø9.5 × 5.2, teardrop", "start"))
    # top: the depth, the front plate, the cap
    el.append(qdimv(tx1, oy + ty0, oy + ty1, tx1 + 8, f"{ty1 - ty0:.2f}"))
    el.append(qdimv(tx1, oy + 0, oy + 10, tx1 + 17, "10"))
    el.append(qdimv(tx1, oy + 0, oy + 30, tx1 + 26, "30 cap"))
    # right side (pad side): the keel's depth, the plate's depth
    orx = off["right"][0]
    el.append(dim((orx + 0, 2), (orx + L["keel_back"], 2), -6, f"{L['keel_back']:.1f} keel"))
    el.append(dim((orx + 0, zt), (orx + ry1, zt), zt + 7, f"{ry1:.2f}"))
    el.append(lead(orx + 18, 25, orx + ry1 + 6, 12, "pad lobes and magnet holes as upstream", "start"))
    u0 = fx0 - 14; u1 = max(orx + ry1 + 64, off["iso"][0] + ix1 + 6); v0 = rz0 - 34; v1 = max(oy + ty1 + 12, off["iso"][1] + iy1 + 4)
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="One-piece single dock, four views" '
            f'style="width:{(u1 - u0) * KQ:.0f}px">' + "".join(el) + '</svg><figcaption><b>Slot 1 dock, one piece, four views</b>'
            f'<span>third-angle projection, 1:1 mm; hidden edges dashed; the heavy line is the print bed. Slot 2 the same, slot 5 the mirror. '
            f'{Q["size"][0]:.1f} × {Q["size"][1]:.1f} × {Q["size"][2]:.1f} mm, {Q["volume"] / 1000:.1f} cm³</span></figcaption></figure>')


def assembly():
    A_ = Q["assy"]
    ps = [p for _, w in A_["vis"] for p in w]
    u0, u1 = min(p[0] for p in ps) - 40, max(p[0] for p in ps) + 46; v0, v1 = min(p[1] for p in ps) - 8, max(p[1] for p in ps) + 8
    el = []
    for k in ["bar", "nut", "hold", "m5", "?"]:
        el += [f'<path class="a-{k} sm" d="M' + " L".join(f"{p[0]:.3f},{-p[1]:.3f}" for p in w) + '"/>' for kk, w in A_["smooth"] if kk == k]
        el += [f'<path class="a-{k}" d="M' + " L".join(f"{p[0]:.3f},{-p[1]:.3f}" for p in w) + '"/>' for kk, w in A_["vis"] if kk == k]
    b = A_["balloons"]
    for k, (tu, tv, n) in {"hold": (u0 + 14, b["hold"][1] - 10, 1), "plate": (u1 - 14, b["plate"][1] - 20, 1), "m5": (u0 + 14, b["m5"][1] + 4, 2),
                           "nut": (u1 - 14, b["nut"][1] + 12, 2), "bar": (u0 + 14, b["bar"][1] + 16, 3)}.items():
        el.append(ball(b[k][0], b[k][1], tu, tv, n))
    return (f'<figure class="quad"><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="One-piece single dock assembly, isometric" '
            f'style="width:{(u1 - u0) * 6.8:.0f}px">' + "".join(el) + '</svg><figcaption><b>Assembly, isometric</b>'
            '<span>slot 1: the dock (1) on the 2020 bar (3) by 2 M5 screws into drop-in T-nuts (2). Seen from the front, right and above, '
            'so the pad side shows. Balloons as the parts list.</span></figcaption></figure>')


c = Q["checks"]; vo = Q["volumes"]
fmt_near = lambda n: f"{n[0]} {n[1]:.2f} mm" if n else "none within 6 mm"
moved = [n for n in Q["near"] if n[1] > 0.01]
rows = [("One solid, valid", "yes" if c["valid"] and c["solids"] == 1 else f"NO ({c['solids']} solids)"),
        ("Anything past the bed face", "nothing" if c["past_bed"] <= 1e-3 else f"{c['past_bed']:.2f} mm"),
        ("Magnet and pad holes left open", "all %d" % len(c["plate_holes_filled_mm3"]) if all(abs(m[3]) < 1e-3 for m in c["plate_holes_filled_mm3"]) else "SOME FILLED"),
        ("Nearest part (all fixed, or the plate's own neighbours as now)", fmt_near(moved[0] if moved else None)),
        ("Plastic: lite-86 bracket + plate", f"{vo['lite86_bracket_plus_plate']:.1f} cm³"),
        ("Plastic: option A holder + plate", f"{vo['optionA_plus_plate']:.1f} cm³"),
        ("Plastic: one piece (before optimising)", f"{vo['onepiece']:.1f} cm³")]
html = open(f"{HERE}/onepiece_sheet.html").read()
html = (html.replace("%QUAD%", quadrant()).replace("%ASSY%", assembly()).replace("%KEELBACK%", f"{L['keel_back']:.1f} mm")
            .replace("%CHECKS%", "\n".join(f"  <tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows)))
if "notes/reference" in os.path.abspath(OUT):
    head, body = html.split("</style>", 1)
    html = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + "</style>\n</head>\n<body>" + body + "\n</body>\n</html>\n")
open(OUT, "w").write(html)
print("ok", len(html))
