"""vt350#54: draw beacon_cord_pick.json: the Beacon cord (red) and the active bowden bundle (blue) at the study's worst
poses, parked bundles grey; plan (X-Y) and side (Y-Z), the frame's inner faces dashed. Plain python3 -> SVG.
    python3 cad/studies/beacon_cord/route_draw.py <out dir>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, "..", "..", "data", "beacon_cord_pick.json")))
OUT = sys.argv[1]
d = J["design"]
TITLES = {"gap_active": "closest to the active bundle", "L_max": "longest cord (most slack used)", "L_min": "shortest cord",
          "minR_clip": "tightest bend above the clip"}
def panel(ox, oy, w, h, xr, yr, ij, pose, title):
    i, j = ij; K = min(w / (xr[1] - xr[0]), h / (yr[1] - yr[0]))
    P = lambda q: (ox + (q[i] - xr[0]) * K, oy + h - (q[j] - yr[0]) * K)
    pl = lambda X, col, wd, op=1, dash="": f'<polyline points="{" ".join("%.1f,%.1f" % P(q) for q in X)}" fill="none" stroke="{col}" stroke-width="{wd}" stroke-opacity="{op}" {dash}/>'
    s = [f'<rect x="{ox}" y="{oy}" width="{(xr[1]-xr[0])*K:.0f}" height="{(yr[1]-yr[0])*K:.0f}" fill="#fafafa" stroke="#999"/>',
         f'<text x="{ox}" y="{oy-6}" font-size="13" font-family="sans-serif">{title}</text>']
    if ij == (0, 1):
        for x in (-480, -10): s.append(pl([(x, -70, 0), (x, 480, 0)], "#666", 1, 1, 'stroke-dasharray="5,4"'))
        for y in (-70, 480): s.append(pl([(-480, y, 0), (-10, y, 0)], "#666", 1, 1, 'stroke-dasharray="5,4"'))
    else:
        s.append(pl([(0, -70, 679), (0, 480, 679)], "#666", 1, 1, 'stroke-dasharray="5,4"'))
        s.append(pl([(0, 273.5 + pose["lock"][1] - 268.64, 430), (0, 293.5 + pose["lock"][1] - 268.64, 430), (0, 293.5 + pose["lock"][1] - 268.64, 450), (0, 273.5 + pose["lock"][1] - 268.64, 450), (0, 273.5 + pose["lock"][1] - 268.64, 430)], "#444", 1.5))
    for sl, X in J["poses"]["parked"].items():
        if int(sl) != pose["slot"]: s.append(pl(X, "#aaa", 3))
    if pose.get("bundle"): s.append(pl(pose["bundle"], "#2e86c1", 4))
    s.append(pl(pose["cord"], "#c0392b", 3))
    hx, hz = 490.0, 640.0
    loop = (d["x"], d["loop"][0], d["loop"][1])
    s.append(pl([(d["x"], hx, hz), loop], "#7d6608", 5, 0.8))
    lp = P(loop); s.append(f'<circle cx="{lp[0]:.1f}" cy="{lp[1]:.1f}" r="4" fill="#7d6608"/>')
    lk = P(pose["lock"]); s.append(f'<rect x="{lk[0]-4:.1f}" y="{lk[1]-4:.1f}" width="8" height="8" fill="#2e86c1"/>')
    return s
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="{120 + 380 * 3}"><rect width="100%" height="100%" fill="white"/>',
       f'<text x="20" y="30" font-size="18" font-weight="bold" font-family="sans-serif">Beacon cord arm (vt350#54): {d["name"]}</text>',
       '<text x="20" y="54" font-size="13" font-family="sans-serif">red = Beacon cord (clip on the carriage\'s left, X -282, Z 470, to the arm loop); blue = active bowden bundle (square = its O2S lock); grey = parked bundles; olive = Beacon arm (hinge Y 490 Z 640); dashed = frame inner faces / ceiling Z 679; black box (side) = X beam</text>']
for n, k in enumerate(("gap_active", "L_max", "minR_clip")):
    pose = J["poses"][k]; y0 = 90 + 380 * n
    t = f'{TITLES[k]}: slot {pose["slot"]}, lock X {pose["lock"][0]:.0f} Y {pose["lock"][1]:.0f}'
    svg += panel(20, y0 + 10, 640, 340, (-490, 0), (-80, 490), (0, 1), pose, "plan, " + t)
    svg += panel(720, y0 + 10, 740, 340, (-80, 500), (400, 690), (1, 2), pose, "side (looking -X), " + t)
svg.append("</svg>")
open(os.path.join(OUT, "beacon_cord_route.svg"), "w").write("\n".join(svg))
print("ok")
