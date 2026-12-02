# vt350#330: where the single dock's material works, from onepiece_fem_fc.py's <part>.energy.json files. Plain python3.
# For each part and load case, the strain energy summed through the part along u (the side view, y' across, z' up) and
# along y' (the front view, u across), on a 1 mm grid, coloured by its share of the case's total on a log scale: bright
# cells carry the load, dark cells are along for the ride.
#   python3 onepiece_fem_maps.py <fem dir> <out.svg> [part ...]      (parts default: screwed onepiece)
import json, math, os, sys

SC = 3.2                     # px per mm
STOPS = [(0.0, (24, 22, 58)), (0.35, (118, 36, 120)), (0.65, (226, 92, 44)), (1.0, (252, 236, 120))]
DECADES = 4.5                # the colour scale's span: 1e-6 .. 10^-1.5 of the case's energy per mm column


def colour(t):
    t = max(0.0, min(1.0, t))
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        if t <= b:
            f = (t - a) / (b - a)
            return "#%02x%02x%02x" % tuple(int(ca[i] + (cb[i] - ca[i]) * f) for i in range(3))
    return "#%02x%02x%02x" % STOPS[-1][1]


def grid(elems, across, case):
    """{(i, k): energy} summed over 1 mm cells of (across, z'); across 0 = u, 1 = y'"""
    g, tot = {}, 0.0
    for e in elems:
        k = (math.floor(e[across]), math.floor(e[2])); en = e[4 + case]
        g[k] = g.get(k, 0.0) + en; tot += en
    return g, tot


def panel(elems, across, case, ox, oy, z_top, a_lo):
    g, tot = grid(elems, across, case)
    out = []
    for (a, z), en in g.items():
        t = (math.log10(max(en / tot, 1e-12)) + 6.0) / DECADES
        out.append(f'<rect x="{ox + (a - a_lo) * SC:.1f}" y="{oy + (z_top - z - 1) * SC:.1f}" width="{SC + 0.05:.2f}" '
                   f'height="{SC + 0.05:.2f}" fill="{colour(t)}"/>')
    return out


def main(d, out, parts):
    data = {p: json.load(open(os.path.join(d, p + ".energy.json"))) for p in parts}
    cases = data[parts[0]]["cases"]
    allp = [e for p in parts for e in data[p]["elems"]]
    z_lo, z_hi = math.floor(min(e[2] for e in allp)), math.ceil(max(e[2] for e in allp))
    y_lo, y_hi = math.floor(min(e[1] for e in allp)), math.ceil(max(e[1] for e in allp))
    u_lo, u_hi = math.floor(min(e[0] for e in allp)), math.ceil(max(e[0] for e in allp))
    H = (z_hi - z_lo) * SC; Ws, Wf = (y_hi - y_lo) * SC, (u_hi - u_lo) * SC
    G, TOP, LEFT = 18, 64, 12
    W = LEFT + len(cases) * (Ws + Wf + 3 * G) + G
    svg = [f'<text x="{LEFT}" y="18" class="h">Strain energy per 1 mm column, share of each load case\'s total (log scale; '
           f'bright = the material carries the load)</text>']
    for c, name in enumerate(cases):
        x = LEFT + c * (Ws + Wf + 3 * G)
        svg.append(f'<text x="{x}" y="38" class="h">{name}</text>')
    for r, p in enumerate(parts):
        y = TOP + r * (H + 2 * G + 26)
        svg.append(f'<text x="{LEFT}" y="{y - 8:.0f}" class="h">{p}</text>')
        for c in range(len(cases)):
            x = LEFT + c * (Ws + Wf + 3 * G)
            svg += panel(data[p]["elems"], 1, c, x, y, z_hi, y_lo)
            svg += panel(data[p]["elems"], 0, c, x + Ws + G, y, z_hi, u_lo)
            svg.append(f'<text x="{x}" y="{y + H + 13:.0f}" class="s">side (y\' →, front face at left)</text>')
            svg.append(f'<text x="{x + Ws + G}" y="{y + H + 13:.0f}" class="s">front (u →, bed at left)</text>')
    Ht = TOP + len(parts) * (H + 2 * G + 26) + 30
    for i in range(11):         # the colour key
        t = i / 10
        svg.append(f'<rect x="{LEFT + i * 22}" y="{Ht - 24}" width="22" height="10" fill="{colour(t)}"/>')
    svg.append(f'<text x="{LEFT + 250}" y="{Ht - 15}" class="s">1e-6 … 3e-2 of the case\'s energy per cell</text>')
    style = ("<style>.h{font:600 12px sans-serif;fill:#222}.s{font:10px sans-serif;fill:#444}"
             "@media (prefers-color-scheme:dark){.h,.s{fill:#ddd}}</style>")
    open(out, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges" viewBox="0 0 {W:.0f} {Ht:.0f}" width="{W:.0f}" '
                         f'height="{Ht:.0f}">{style}' + "".join(svg) + "</svg>\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:] or ["screwed", "onepiece"])
