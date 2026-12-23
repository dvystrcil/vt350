#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The picture of the docks' built-in supports: a cut through a magnet hole, the lip's first layer without and with the support, and
the support itself. Reads what dock_print_fixes_run.sh wrote.   ~/.cache/vt350-dock-venv/bin/python cad/studies/dock_support_fig.py"""
import importlib.util, os, numpy as np, trimesh, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from shapely.ops import unary_union
sp = importlib.util.spec_from_file_location("sc", "platform/parts/slice-check.py"); sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc)
O = os.path.expanduser("~/Documents/VT350/prints/dock-print-fixes/"); OUT = "cad/renders/dock-as-printed/7-built-in-support.png"
PART, SUP, MAG = "#7fa8cc", "#e8731a", "#8a8a8a"
f = plt.figure(figsize=(17, 12))
def cut(ax, m, x, c):
    s = m.section([1, 0, 0], [x, 0, 0]); P, T = s.to_planar(to_2D=np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -x], [0, 0, 0, 1.]]))
    for g in P.polygons_full: ax.fill(*np.array(g.exterior.coords).T, fc=c, ec="k", lw=.8); [ax.fill(*np.array(h.coords).T, fc="w", ec="k", lw=.8) for h in g.interiors]
B = trimesh.load(O + "slot4-print.stl").split(only_watertight=False); B = sorted(B, key=lambda b: -b.volume); body = B[0]
sup = min(B[1:], key=lambda b: abs(b.centroid[0] + 404.57)); cx, cy = sup.bounds[:, 0].mean(), sup.bounds[:, 1].mean()
ax = f.add_subplot(2, 2, 1); cut(ax, body, cx, PART); cut(ax, sup, cx, SUP); ax.set(xlim=(cy - 8, cy + 8), ylim=(-1.2, 16.5), aspect="equal"); ax.axhline(0, color="k", lw=3)
ax.set_title("As printed: cut through one magnet hole of slot 4", fontsize=13); top = sup.bounds[1, 2]
note = lambda t, xy, at: ax.annotate(t, xy, at, fontsize=11, arrowprops=dict(arrowstyle="->"), bbox=dict(fc="w", ec="none", alpha=.85), ha="center")
note("the lip the magnet\nseats against", (cy + 2.3, 11.6), (cy + 5, 14.6)); note("one empty layer:\nit snaps here", (cy + 1.9, top + .1), (cy + 5.9, 9.6)); note("support, 2 lines thick", (cy - 2, 5), (cy - 5.4, 6.5)); note("one-layer foot on the bed", (cy - 2.6, .1), (cy - 4.6, 2.4))
ax = f.add_subplot(2, 2, 2); cut(ax, body, cx, PART); lip = 11.42; ax.fill([cy - 2.9, cy + 2.9, cy + 2.9, cy - 2.9], [lip - 5, lip - 5, lip, lip], fc=MAG, ec="k"); ax.text(cy, lip - 2.7, "magnet", ha="center", color="w", fontsize=12)
ax.plot([cy + 1.2, cy + 2.9], [lip, lip - 1.7], "r--", lw=2.5); ax.annotate("a built-up slope would go here,\nand hold the magnet off the lip", (cy + 2.3, lip - 1.1), (cy + 2.6, 14.6), fontsize=11, color="r", ha="center", arrowprops=dict(arrowstyle="->", color="r"), bbox=dict(fc="w", ec="none", alpha=.85))
ax.set(xlim=(cy - 8, cy + 8), ylim=(-1.2, 16.5), aspect="equal"); ax.set_title("In use: why this one can't be built up (magnet drawn as a plain block)", fontsize=13)
S = sc.parse_gcode(open(O + "slice-keyslot-test/keyslot-test-print.gcode").read())["segments"]; M, _ = sc.to_stl_map(sc.stl_points(O + "keyslot-test-print.stl"), S)
for k, (x0, t) in enumerate(((54, "hole 4, no support"), (0, "hole 1, with support"))):
    ax = f.add_axes([0.05 + .235 * k, 0.05, .22, .40])
    for z, c, w, a in ((5.8, SUP, 6, .45), (6.0, PART, 6, .8), (6.2, "k", 1.3, 1)):
        for s in S:
            if round(s[5], 2) != z or sc.is_support(s[0]): continue
            p, q = M(s[1], s[2], z), M(s[3], s[4], z)
            if min(abs(p[0] - x0), abs(q[0] - x0)) < 6 and (z != 5.8 or max(np.hypot(p[0] - x0, p[1]), np.hypot(q[0] - x0, q[1])) < 2.7): ax.plot([p[0], q[0]], [p[1], q[1]], color=c, lw=w, alpha=a, solid_capstyle="round")
    ax.set(xlim=(x0 - 5, x0 + 5), ylim=(-5, 5.5), aspect="equal"); ax.set_xticks([]); ax.set_yticks([]); ax.set_title("The lip's first layer:\n" + t, fontsize=12)
f.text(.27, .035, "black: the lines being laid   blue: the layer under them   orange: the support, one empty layer down", ha="center", fontsize=11)
ax = f.add_subplot(2, 2, 4, projection="3d"); L = np.array([.3, -.6, .75]); L /= np.linalg.norm(L)
sh = .4 + .6 * (sup.face_normals @ L).clip(0); ax.add_collection3d(Poly3DCollection(sup.triangles, facecolors=np.clip(np.outer(sh, matplotlib.colors.to_rgb(SUP)), 0, 1)))
lo, hi = sup.bounds; ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(0, hi[2])); ax.set_box_aspect(hi - lo); ax.view_init(38, -60); ax.set_axis_off(); ax.set_title(f"The support itself: {hi[0] - lo[0]:.1f} wide at the foot, {hi[2]:.1f} tall", fontsize=13)
f.savefig(OUT, dpi=75, bbox_inches="tight"); print(OUT)
