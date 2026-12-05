"""vt350#54/#357: the Beacon cord channel through the carriage, as hatched sections (drafting style)."""
import json, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.path import Path; from matplotlib.patches import PathPatch, Circle, Rectangle, Polygon as MPoly
S = sys.argv[1]; OUT = sys.argv[2]
import glob
R = {"planes": {}, "sec": {}}
for f in sorted(glob.glob(S + "/top_*.json")):
    _r = json.load(open(f)); R["planes"].update(_r["planes"]); R["sec"].update(_r["sec"])
_x = json.load(open(S + "/secs_x.json")); R["planes"].update(_x["planes"]); R["sec"].update(_x["sec"])
B = json.load(open(S + "/band_bare.json")); P = np.array(B["path"])
J = json.load(open(S + "/band_jacket.json")); PJ = np.array(J["path"])
STY = [("COMPOUND", dict(fc="#f7e3a1", hatch="////", ec="#7a5c00", label="carriage (printed): section")),
       ("MadMax magnet", dict(fc="#d9534f", hatch="", ec="k", label="magnet 6x3")),
       ("MGN_12_H", dict(fc="#b9b9a0", hatch="xx", ec="#444", label="MGN12H block")),
       ("MGN12-", dict(fc="#d0d0d0", hatch="xx", ec="#444", label="MGN12 rail")),
       ("Carbonara", dict(fc="#9a9a9a", hatch="..", ec="#333", label="X beam")),
       ("GT2", dict(fc="#222222", hatch="", ec="k", label="belt")),
       ("Beacon", dict(fc="#e8e8e8", hatch="", ec="#555", label="Beacon RevH")),
       ("head: ", dict(fc="#cfe3f3", hatch="", ec="#4a7aa0", label="carried head (slot 3)"))]
def sty(l):
    for k, s in STY:
        if l.startswith(k): return k, s
    return "head: ", STY[-1][1]
SCREWS = [(-255.29, 429.68), (-255.29, 449.68), (-235.29, 429.68), (-235.29, 449.68)]
def draw(ax, key, win, title, path_axes, mark=None):
    a, v = R["planes"][key]; i, j = {"z": (0, 1), "y": (0, 2), "x": (1, 2)}[a]
    by = {}
    for l, ps in R["sec"][key]: by.setdefault(sty(l)[0], []).append(ps)
    seen = set()
    for k, s in STY:
        loops = by.get(k, [])
        if not loops: continue
        verts, codes = [], []
        for ps in loops:
            verts += [(p[i], p[j]) for p in ps] + [(ps[0][i], ps[0][j])]; codes += [Path.MOVETO] + [Path.LINETO] * (len(ps) - 1) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), fc=s["fc"], ec=s["ec"], hatch=s["hatch"], lw=0.6, label=s["label"]))
    if a == "y":   # the screws and the nut, cut on this plane (they are holes in the carriage; draw the steel)
        for sx, sz in SCREWS: ax.add_patch(Circle((sx, sz), 1.5, fc="#555", ec="k", lw=0.5))
        ax.add_patch(MPoly([(-245 + 3.175 * np.cos(t), 438.94 + 3.175 * np.sin(t)) for t in np.radians(np.arange(30, 390, 60))], fc="#777", ec="k", lw=0.5))
        ax.add_patch(Circle((-245, 438.94), 1.5, fc="#555", ec="k", lw=0.5))
        ax.plot([], [], "s", color="#555", label="M3 screws / centre nut (steel)")
    pi, pj = path_axes
    w_bare = 3.0
    ax.plot(PJ[:, pi], PJ[:, pj], color="#1f5fbf", lw=1.0, ls=(0, (5, 3)), label="jacketed Ø5.1 cord (centre line): R ~5 at the screw", zorder=5)
    ax.plot(P[:, pi], P[:, pj], color="#c0392b", lw=1.2, zorder=6, label="bare-core bundle Ø3.0 (centre line)")
    # bundle width, as a band
    ax.plot(P[:, pi], P[:, pj], color="#c0392b", lw=1, alpha=0.0)
    t = np.gradient(P[:, [pi, pj]], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]
    for sgn, ls in ((1.5, "-"), (-1.5, "-"), (1.75, ":"), (-1.75, ":")):
        e = P[:, [pi, pj]] + sgn * n
        ax.plot(e[:, 0], e[:, 1], color="#c0392b", lw=0.6 if abs(sgn) > 1.6 else 0.9, ls=ls, zorder=6)
    ax.plot([], [], color="#c0392b", lw=0.6, ls=":", label="channel Ø3.5")
    if mark is not None:
        for zz in mark:
            k = np.argmin(abs(P[:, 2] - zz)); ax.add_patch(Circle((P[k, 0], P[k, 1]), 1.75, fc="none", ec="#c0392b", lw=1.4, ls=":", zorder=7))
            ax.add_patch(Circle((P[k, 0], P[k, 1]), 1.5, fc="#c0392b", ec="none", alpha=0.7, zorder=7))
    ax.set_xlim(win[0], win[1]); ax.set_ylim(win[2], win[3]); ax.set_aspect("equal")
    ax.grid(lw=0.25, color="#bbb"); ax.set_title(title, fontsize=11, loc="left")
    ax.set_xlabel({"z": "X", "y": "X", "x": "Y"}[a] + " (mm)"); ax.set_ylabel({"z": "Y", "y": "Z", "x": "Z"}[a] + " (mm)")
    return ax
# --- sheet 1: front elevation + side section
fig = plt.figure(figsize=(17, 11))
ax1 = fig.add_axes([0.04, 0.08, 0.55, 0.84]); ax2 = fig.add_axes([0.63, 0.40, 0.35, 0.52]); ax3 = fig.add_axes([0.63, 0.06, 0.35, 0.28])
draw(ax1, "y258", (-290, -215, 400, 480), "A. Front elevation, section at Y 258 (looking back, toward the beam). Path projected.", (0, 2))
for xy, txt, xyt in [((-255.29, 449.68), "upper-left rail-block screw\nthe jacketed cord must wrap it (R ~5)", (-287, 446)),
                     ((-266.6, 440), "belt-clip pocket\n(SpeedClip + belt end)", (-288, 432)),
                     ((-245, 459), "head's back-plate lug\n1.5 mm over the carriage top", (-238, 474)),
                     ((-245, 438.94), "centre M3 nut pocket (kept)", (-238, 418)),
                     ((-282, 470), "clip (as in the arm study): the\njacket starts here, strain relief", (-289, 478.5)),
                     ((-245, 413), "Beacon plug", (-236, 405))]:
    ax1.annotate(txt, xy, xyt, fontsize=8.5, arrowprops=dict(arrowstyle="->", lw=0.6), va="center")
ax1.add_patch(Rectangle((-272.3, 426), 11.3, 26, fc="none", ec="#7a5c00", lw=1.0, ls="--"))
ax1.legend(loc="lower left", fontsize=7.5, framealpha=0.95)
draw(ax2, "x-252.5", (238, 296, 400, 475), "B. Side section at X -252.5 (head not shown; path projected)", (1, 2))
ax2.annotate("cord leaves the plug, runs forward\nunder the rail block, then into the channel", (262, 420), (266, 408), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.6))
draw(ax3, "z440", (-285, -212, 244, 278), "C. Plan section at Z 440 (ring: where the cord crosses it; lines: path projected)", (0, 1), mark=[440])
fig.suptitle("vt350#54 → #357: the Beacon cord through the carriage (lite-89 carriage, slot-3 head carried)", fontsize=13, x=0.04, ha="left")
fig.savefig(OUT + "/channel_sheet1.png", dpi=110)
# --- sheet 2: the crux, zoomed
fig, axs = plt.subplots(1, 2, figsize=(16, 8))
draw(axs[0], "y258", (-266, -238, 440, 466), "D. Detail at the top (Y 258): bare cores pass left of the screw; the jacketed cord can't", (0, 2))
axs[0].add_patch(Circle((-255.29, 449.68), 1.6 + 1.5 + 0.5, fc="none", ec="#c0392b", lw=0.6, ls="--"))
axs[0].add_patch(Circle((-255.29, 449.68), 1.6 + 2.55 + 0.4, fc="none", ec="#1f5fbf", lw=0.6, ls="--"))
axs[0].text(-265.5, 465, "dashed rings: how close each cord's centre may come to the screw\n(red: bare Ø3.0 + 0.5; blue: jacket Ø5.1 + 0.4)", fontsize=8, va="top")
axs[0].legend(loc="lower right", fontsize=7.5)
draw(axs[1], "z450", (-285, -212, 244, 278), "E. Plan section at Z 450 (top screws, clip pockets)", (0, 1), mark=[450])
fig.savefig(OUT + "/channel_sheet2.png", dpi=110)
print("drawn")
