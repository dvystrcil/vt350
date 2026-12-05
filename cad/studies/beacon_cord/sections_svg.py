"""vt350#54: draw sections_fc.py's polygons as hatched SVG panels (plain python3), one per plane, coloured by part.
    python3 cad/studies/beacon_cord/sections_svg.py <dir with sections.json>   -> <dir>/sections_<plane>.svg"""
import json, sys, os, hashlib
D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/vt350/beacon_cord")
SRC = sys.argv[2] if len(sys.argv) > 2 else "sections.json"
R = json.load(open(os.path.join(D, SRC)))
TAG = os.path.splitext(SRC)[0]
PAL = {"head: Orbitool": "#7fb3d5", "head: ": "#aed6f1", "Beacon": "#e0e0e0", "COMPOUND": "#f2c14e", "Carbonara": "#555555", "MGN12": "#8a8a8a", "GT2": "#222222",
       "SpeedClip": "#c96", "4mm Gap": "#c96"}
def colour(l):
    for k, c in PAL.items():
        if l.startswith(k) or k in l: return c
    h = hashlib.md5(l.encode()).hexdigest(); return "#" + h[:6]
OVER = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cord_path_front.json"))) if TAG == "sections2" else []
OD_PX = 5.1
VIEWS = {"x": (1, 2, "Y", "Z", True), "y": (0, 2, "X", "Z", True), "z": (0, 1, "X", "Y", True)}
WIN = {"x": (236.0, 300.0, 385.0, 470.0), "y": (-310.0, -200.0, 385.0, 570.0), "z": (-310.0, -200.0, 236.0, 300.0)}
if TAG == "sections2": WIN["z"] = (-310.0, -200.0, 185.0, 300.0)
for k, polys in R["sec"].items():
    ax, val = R["planes"][k]
    i, j, hl, vl, _ = VIEWS[ax]
    if not polys: continue
    xs = [p[i] for _, ps in polys for p in ps]; ys = [p[j] for _, ps in polys for p in ps]
    # window: around the connector and the beam's front
    lo_h, hi_h, lo_v, hi_v = WIN[ax]
    if ax == "x" and TAG == "sections2": hi_v = 570.0
    K = 9.0 if TAG == "sections" else 5.0; W = (hi_h - lo_h) * K; H = (hi_v - lo_v) * K
    P = lambda a, b: (40 + (a - lo_h) * K, 60 + (hi_v - b) * K)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+300:.0f}" height="{H+110:.0f}"><rect width="100%" height="100%" fill="white"/>',
         f'<clipPath id="c"><rect x="40" y="60" width="{W:.0f}" height="{H:.0f}"/></clipPath>',
         f'<text x="40" y="30" font-size="17" font-family="sans-serif" font-weight="bold">{k}: section at {ax.upper()} {val:.2f}</text>',
         f'<rect x="40" y="60" width="{W:.0f}" height="{H:.0f}" fill="none" stroke="#999"/><g clip-path="url(#c)">']
    seen = {}
    for l, ps in polys:
        d = "M" + " L".join(f"{P(p[i], p[j])[0]:.1f},{P(p[i], p[j])[1]:.1f}" for p in ps) + " Z"
        s.append(f'<path d="{d}" fill="{colour(l)}" fill-opacity="0.55" stroke="black" stroke-width="1"/>')
        seen[(l[:6] + '…') if l.startswith('head: ') and not l.startswith('head: Orbitool') else l[:60]] = colour(l)
    # grid every 5 mm
    for g in range(int(lo_h // 5) * 5, int(hi_h) + 1, 5):
        x, _ = P(g, lo_v); s.append(f'<line x1="{x:.1f}" y1="60" x2="{x:.1f}" y2="{60+H:.0f}" stroke="#ccc" stroke-width="{0.8 if g % 10 == 0 else 0.3}"/>')
    for g in range(int(lo_v // 5) * 5, int(hi_v) + 1, 5):
        _, y = P(lo_h, g); s.append(f'<line x1="40" y1="{y:.1f}" x2="{40+W:.0f}" y2="{y:.1f}" stroke="#ccc" stroke-width="{0.8 if g % 10 == 0 else 0.3}"/>')
    for name, pts in OVER:
        d = "M" + " L".join(f"{P(q[i], q[j])[0]:.1f},{P(q[i], q[j])[1]:.1f}" for q in pts)
        s.append(f'<path d="{d}" fill="none" stroke="#c0392b" stroke-opacity="0.35" stroke-width="{OD_PX * K:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
        s.append(f'<path d="{d}" fill="none" stroke="#c0392b" stroke-width="1.6" stroke-dasharray="7,3"/>')
        seen[name] = "#c0392b"
    s.append("</g>")
    for g in range(int(lo_h // 10) * 10 + 10, int(hi_h) + 1, 10):
        x, _ = P(g, lo_v); s.append(f'<text x="{x:.1f}" y="{60+H+16:.0f}" font-size="11" text-anchor="middle" font-family="sans-serif">{g}</text>')
    for g in range(int(lo_v // 10) * 10 + 10, int(hi_v) + 1, 10):
        _, y = P(lo_h, g); s.append(f'<text x="34" y="{y+4:.1f}" font-size="11" text-anchor="end" font-family="sans-serif">{g}</text>')
    s.append(f'<text x="{40+W/2:.0f}" y="{60+H+36:.0f}" font-size="13" text-anchor="middle" font-family="sans-serif">{hl} (mm)</text>')
    for n, (l, c) in enumerate(sorted(seen.items())):
        s.append(f'<rect x="{W+55:.0f}" y="{70+n*18}" width="12" height="12" fill="{c}" fill-opacity="0.6" stroke="black"/><text x="{W+72:.0f}" y="{80+n*18}" font-size="11" font-family="sans-serif">{l[:38]}</text>')
    s.append("</svg>")
    open(os.path.join(D, f"{TAG}_{k}.svg"), "w").write("\n".join(s))
print("svg: done")
