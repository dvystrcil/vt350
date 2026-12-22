# SPDX-License-Identifier: GPL-3.0-or-later
# One marked picture per finding of cad/studies/dock-as-printed-review.md: sections of today's part beside the proposal.
#   python3 cad/studies/dock_as_printed_figs.py      after dock_print_fixes.py (same python); writes cad/renders/dock-as-printed/
import math, os, sys
import numpy as np, trimesh, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dock_print_fixes as F
D = os.path.join(F.REPO, "cad/renders/dock-as-printed"); os.makedirs(D, exist_ok=True)
GREY, RED, INK, HOOK, MAG = "#c9ccd1", "#c62828", "#222222", "#4f7cac", "#8d6e63"
load = lambda n: trimesh.load(os.path.join(F.OUT, n + ".stl"))
def cutx(m, x):
    s = m.section([1, 0, 0], [x, 0, 0]); T = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -x], [0, 0, 0, 1.0]]); return F.unary_union(s.to_2D(T)[0].polygons_full)
def cuty(m, y):
    s = m.section([0, 1, 0], [0, y, 0]); T = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -y], [0, 0, 0, 1.0]]); return F.unary_union(s.to_2D(T)[0].polygons_full)
def fill(a, p, c=GREY, e=INK, z=1, al=1.0):
    for g in F.polys(p):
        v, k = [], []
        for r in [g.exterior, *g.interiors]: q = np.asarray(r.coords); v += list(q); k += [Path.MOVETO] + [Path.LINETO] * (len(q) - 2) + [Path.CLOSEPOLY]
        a.add_patch(PathPatch(Path(v, k), fc=c, ec=e, lw=0.8, zorder=z, alpha=al))
def note(a, txt, xy, at, c=RED): a.annotate(txt, xy, at, color=c, fontsize=11, ha="center", va="center", arrowprops=dict(arrowstyle="->", color=c, lw=1.6), zorder=9, bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
def fig(n, w=13, h=6): f, a = plt.subplots(1, n, figsize=(w, h)); return f, np.atleast_1d(a)
def frame(a, t, x, y): a.set_aspect("equal"); a.set_xlim(*x); a.set_ylim(*y); a.set_title(t, fontsize=12); a.set_xlabel("mm"); a.tick_params(labelsize=8); [a.spines[k].set_visible(False) for k in ("top", "right")]
def save(f, n): f.tight_layout(); f.savefig(os.path.join(D, n + ".png"), dpi=95); plt.close(f); print(n)


up = trimesh.load(os.path.join(F.REPO, "parts/printed/madmax/andrewmcgr/Dock Asembly.stl")); up.apply_translation(-up.bounds[0]); up.apply_transform(np.diag([1, -1, -1, 1.0]))
now, fix = {k: load(k + "-now") for k in ("slot1", "slot3", "slot4")}, {k: load(k + "-fixed") for k in ("slot1", "slot3", "slot4")}
y4, z4, (h4, _), (l4, _) = F.HOOKS["front-top"]; x4 = -z4                       # slot 4 (L), front-top

# 1 the keyslot, across the slide, 1.6 mm short of the magnet: MadMax, today, proposed, with the hook's head in it
f, a = fig(3, 15, 5.6)
for ax, sec, t in ((a[0], cutx(up, 26 + 1.6), "MadMax's own keyslot"), (a[1], cuty(now["slot4"], y4 - 1.6), "Today (all 15 keyslots)"), (a[2], cuty(fix["slot4"], y4 - 1.6), "Proposed")):
    c, top = (-71, 0) if ax is a[0] else (x4, h4)
    from shapely.affinity import translate
    fill(ax, translate(sec, -c, -top)); r = 3.0; H = F.Polygon([(-1.5, 0), (-3, -1.5), (-3, -1.86), (3, -1.86), (3, -1.5), (1.5, 0)])
    fill(ax, H, HOOK, z=3, al=0.9); fill(ax, F.box(-2.5, 0.02, 2.5, 2.6), "#b0c4de", z=2); frame(ax, t, (-7.5, 7.5), (-5, 5.6))
    ax.text(0, -1.3, "M3 head", color="white", ha="center", fontsize=9, zorder=5); ax.text(0, 1.3, "standoff", ha="center", fontsize=9, zorder=5)
note(a[0], "neck 4.3 wide:\nholds the 6.0 head", (2.15, -0.25), (4.4, 4.4), "#2e7d32"); note(a[1], "straight walls, 6.04 wide:\nthe head comes straight out", (3.05, -0.4), (3.2, 4.4)); note(a[2], "neck 4.5 wide:\nholds the head", (2.27, -0.2), (4.4, 4.4), "#2e7d32")
save(f, "1-keyslot-undercut")

# 2 the paired counterbores of slot 3
f, a = fig(2, 13, 6); m = now["slot3"]; P = F.section(m, 4.5)
cb = [F.Polygon(i).centroid for g in F.polys(P) for i in g.interiors if abs(F.Polygon(i).area - math.pi * 2.9 ** 2) < 0.4]; c = min(cb, key=lambda q: (round(q.x), q.y)); near = [q for q in cb if q.distance(c) < 20]; cx, cy = np.mean([q.x for q in near]), np.mean([q.y for q in near])
for ax, mm, t in ((a[0], m, "Slot 3, today"), (a[1], fix["slot3"], "Proposed: each pair is one slot")): fill(ax, F.section(mm, 4.5)); frame(ax, t + " (seen from the head)", (cx - 11, cx + 11), (cy - 12, cy + 12))
note(a[0], "wall 0.20 mm", (c.x + 3.0, c.y), (cx, cy)); save(f, "2-counterbore-walls")

# 3 + 4 magnet: section along the slide through the hex
f, a = fig(2, 14, 7)
for ax, mm, t in ((a[0], now["slot4"], "Today"), (a[1], fix["slot4"], "Proposed")): fill(ax, cutx(mm, x4)); fill(ax, F.box(y4 - 3, l4 - 3, y4 + 3, l4), MAG, z=3); frame(ax, t + ": section through the front-top magnet", (y4 - 12, y4 + 11), (-3.5, 15)); ax.text(y4, l4 - 1.5, "magnet", color="white", ha="center", va="center", fontsize=9, zorder=5); ax.annotate("", (y4, 2.5), (y4, -3), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2), zorder=6); ax.text(y4 + 0.5, -2.7, "in from the BACK", fontsize=10)
note(a[0], "lip: 6 mm magnet can't\nenter from this side", (y4 + 2.0, l4 + 0.1), (y4 + 6.5, 14.2)); note(a[0], "press fit all the way,\n8.7 mm of travel", (y4 - 2.9, 4), (y4 - 8, 4)); note(a[1], "0.38 wider here", (y4 - 3.1, 4), (y4 - 8, 4), "#2e7d32"); note(a[1], "press fit on 3.5 only", (y4 - 2.9, 10), (y4 - 8.2, 11), "#2e7d32"); save(f, "3-magnet-side")
f, a = fig(2, 13, 6.2)
for ax, mm, t in ((a[0], now["slot4"], "Today"), (a[1], fix["slot4"], "Proposed")): fill(ax, F.section(mm, 9.5)); frame(ax, t + ": front-top pad, 9.5 mm up", (x4 - 9, x4 + 9), (y4 - 12, y4 + 7))
note(a[0], "wall 0.83", (x4 - 2.6, y4 + 3.3), (x4 - 6, y4 + 6)); note(a[1], "wall 1.4 or more", (x4 - 3.0, y4 + 3.5), (x4 - 5.5, y4 + 6.2), "#2e7d32"); save(f, "4-magnet-wall")

# 5 the ring on the bar
f, a = fig(2, 14, 7); xb = -489.3
for ax, mm, t in ((a[0], now["slot1"], "Slot 1, today"), (a[1], fix["slot1"], "Proposed")): fill(ax, F.section(mm, 3.0)); fill(ax, F.box(-499.3, -95.53, -479.3, -75.53), "#e6e0c8", z=0); frame(ax, t + ": the ring round the 2020 bar", (-512, -474), (-108, -70)); ax.text(xb, -85.5, "bar 20.00", ha="center", fontsize=11, zorder=5)
note(a[0], "0.00 clearance", (-490, -75.6), (-483, -72)); note(a[1], "0.25", (-490, -75.4), (-483, -72), "#2e7d32"); save(f, "5-ring-clearance")

# 6 hanger bores
f, a = fig(2, 14, 6)
hn, hf = load("hanger-now"), load("hanger-fixed")
b = hn.bounds
for ax, mm, t in ((a[0], hn, "Hanger, today"), (a[1], hf, "Proposed")):
    for y in np.arange(b[0][1] + 2, b[1][1] - 2, 1.0):
        hs = [F.Polygon(i) for g in F.polys(cuty(mm, y)) for i in g.interiors]
        hs = [q for q in hs if 5 < 2 * math.sqrt(q.area / math.pi) < 11]
        if hs: P = cuty(mm, y); q = hs[0].centroid; break
    fill(ax, P); frame(ax, t + ": an M5 bore, as it lies in print (bed below)", (q.x - 12, q.x + 12), (q.y - 10, q.y + 10)); e = max(hs[0].exterior.coords, key=lambda c: c[1])
    note(ax, "flat bridge at the top" if ax is a[0] else "small point", (e[0], e[1]), (q.x + 6, q.y + 8), RED if ax is a[0] else "#2e7d32")
save(f, "6-hanger-bores")
