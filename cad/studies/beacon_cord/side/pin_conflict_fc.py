# vt350#357/#54: the lower standoff (#407) against the carriage's left-face pin bores. Section of the rebuilt lite-90
# carriage on the plane Y = PIN_Y (through the slanted bores), with the standoff and its cord bore drawn over it. SVG.
#   CARRIAGE=<step of the rebuilt carriage> heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/pin_conflict_fc.py
import FreeCAD, Part, os
V = FreeCAD.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
C = max(Part.read(os.environ["CARRIAGE"]).Solids, key=lambda s: s.Volume)
PIN_Y = 255.22
X0, X1, Z0, Z1, S = -295.0, -255.0, 390.0, 415.0, 20.0           # window (mm) and scale (px/mm)
def P(x, z): return f"{(x - X0) * S:.1f},{(Z1 - z) * S:.1f}"
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{(X1 - X0) * S:.0f}" height="{(Z1 - Z0) * S + 90:.0f}" '
       'font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="white"/>']
# the carriage's section: a filled face per closed wire (even-odd)
sec = C.slice(V(0, 1, 0), PIN_Y)
d = ""
for w in sec:
    pts = w.discretize(Deflection=0.02)
    d += "M" + " L".join(P(q.x, q.z) for q in pts) + " Z "
out.append(f'<path d="{d}" fill="#c9d3e0" stroke="#2a3b55" stroke-width="1.5" fill-rule="evenodd"/>')
# the standoff as #407 drew it (to the carriage's true left face), its cord bore and pinch opening
xl = C.optimalBoundingBox(True, False).XMin
out.append(f'<rect x="{(-289 - X0) * S}" y="{(Z1 - 405) * S}" width="{(xl + 0.5 + 289) * S}" height="{10 * S}" fill="#f2994a" fill-opacity="0.35" stroke="#d35400" stroke-width="2" stroke-dasharray="6 4"/>')
out.append(f'<circle cx="{(-283 - X0) * S}" cy="{(Z1 - 400) * S}" r="{2.325 * S}" fill="white" stroke="#d35400" stroke-width="2"/>')
# the two slanted bores' axes (30 deg from X), extended into the standoff
for (cx, cz) in ((-269.23, 399.83), (-272.63, 405.72)):
    a = V(-0.866, 0, -0.5); b0 = V(cx, PIN_Y, cz) - a * 8; b1 = V(cx, PIN_Y, cz) + a * 16
    out.append(f'<line x1="{(b0.x - X0) * S}" y1="{(Z1 - b0.z) * S}" x2="{(b1.x - X0) * S}" y2="{(Z1 - b1.z) * S}" stroke="#c0392b" stroke-width="2" stroke-dasharray="10 3 2 3"/>')
out.append(f'<line x1="{(xl - X0) * S}" y1="0" x2="{(xl - X0) * S}" y2="{(Z1 - Z0) * S}" stroke="#888" stroke-dasharray="3 3"/>')
yb = (Z1 - Z0) * S + 20
lines = [f"Section at Y {PIN_Y} (model frame: X right, Z up). Blue: the rebuilt carriage.",
         f"Orange dashed: the lower standoff as #407 drew it, run to the true left face X {xl:.2f}. White circle: its cord bore.",
         "Red dash-dot: the axes of the two slanted (30 deg) bores that open on the left face. Probably the pin bores",
         "upstream's guide says are pressed in 'from the outside' (an inference: not confirmed on the part)."]
out += [f'<text x="10" y="{yb + 18 * i}">{t}</text>' for i, t in enumerate(lines)] + [
        '</svg>']
open(os.path.join(HERE, "img", "pin_conflict_y255.svg"), "w").write("\n".join(out))
print("PINCONFLICT wrote", os.path.join(HERE, "img", "pin_conflict_y255.svg"), "xl", xl)
