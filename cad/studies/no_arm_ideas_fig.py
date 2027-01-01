#!/usr/bin/env python3
"""STUDY figure for no-arm-ideas.md.   python3 cad/studies/no_arm_ideas_fig.py <shapes.json> [<shapes.json> ...]
The SHAPES files of no_arm_ideas.py (needs: rub + hook 100 670, runway_y50_z668, hookloop + hook 100 670); matplotlib."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import rear_docks as rd, no_arm_ideas as na
W = {}
for f in sys.argv[1:]: W |= json.load(open(f))
D = json.load(open(na.OUT))
P = json.load(open(os.path.expanduser("~/Documents/VT350/vt350-lite-92.parts.json")))["parts"]
P = [p for p in P if not p["consumed"] and "Sweep stand-in" not in p["label"]]
INK, GREY, PARK, ACT, NEW = "#1c2629", "#aab4b6", "#8a5a00", "#006d9c", "#8f2d56"
frame = [p for p in P if "VT Frame" in rd._where(p) and p["bbox"]["xmax"] < 31 and "panel" not in p["label"].lower() and not rd.is_head(p)]
heads = [p for p in P if rd.is_head(p)]; bed = [p for p in P if "build plate" in p["label"]]
SX = [na.ba.dock_lock(s)[0] for s in range(1, 6)]
fig, axs = plt.subplots(2, 3, figsize=(21, 13.5)); axs = axs.flat


def box(ax, ps, **kw):
    for p in ps: q = p["bbox"]; ax.add_patch(Rectangle((q["ymin"], q["zmin"]), q["ymax"] - q["ymin"], q["zmax"] - q["zmin"], **kw))


def side(ax, title, emu=(-84, 210)):
    box(ax, frame, fc="#eef1f1", ec=GREY, lw=.5); box(ax, bed, fc="#dfe7e4", ec=INK, lw=.8); box(ax, heads, fc="none", ec="#b9a37c", lw=.3)
    ax.add_patch(Rectangle((-110, 690), 630, 3, fc=INK)); ax.add_patch(Rectangle((emu[0], 693), emu[1] - emu[0], 328, fc="none", ec=GREY, ls="--")); ax.text(emu[0] + 12, 985, "EMU", color="#5b6669")
    ax.set(xlim=(-135, 560), ylim=(230, 1040), xlabel="Y mm (door at the left)", ylabel="Z mm", aspect="equal"); ax.set_title(title, fontsize=14, loc="left")


def bundles(ax, name, parked=None):
    for X in W[name]["1"][1::4]: X = np.array(X); ax.plot(X[:, 1], X[:, 2], color=ACT, lw=1, alpha=.65)
    X = np.array(W[parked or name]["3"][0]); ax.plot(X[:, 1], X[:, 2], "--", color=PARK, lw=2.8)


def ubend(ax, y=474):
    ax.plot([y, y], [678, 330], "-.", color="#5b6669", lw=1.6); ax.text(y + 8, 420, "U and\nweighted\nwheel, as\nplanned", fontsize=9, color="#5b6669")


def note(ax, t, xy, at): ax.annotate(t, xy, at, color=NEW, fontsize=11, arrowprops=dict(arrowstyle="->", color=NEW, lw=1.5), bbox=dict(fc="white", ec="none", pad=1))


a = axs[0]; side(a, "1. Coat hook: two fixed rails per tool, no moving parts"); bundles(a, "rub", "rub + hook 100 670"); ubend(a)
h = D["rub + hook 100 670"]; a.plot([100, h["free"][3][0]], [670, h["free"][3][1]], color=NEW, lw=5, solid_capstyle="round")
note(a, "a collar on the bundle rides up\nthese rails as the head docks", (125, 655), (150, 800))
a = axs[1]; side(a, "2. Runway: a fixed channel under the ceiling"); bundles(a, "runway_y50_z668"); ubend(a)
a.plot([50, 445], [668, 668], color=NEW, lw=5, alpha=.55); note(a, "channel to a rounded mouth\nabove the docks", (200, 668), (190, 800))
a = axs[2]; a.set_title("3. Ceiling drawer, from above", fontsize=14, loc="left")
for k, x in enumerate(np.array(SX) - 30):      # the mouth (dot) sits over its dock
    for y0, c, ls, lw in ((170, ACT, "-", 2), (355, PARK, "--", 2.2)):
        if (k == 1) != (y0 == 170): continue
        t = np.linspace(0, math.pi, 30); a.plot([x + 30, x + 30], [50, y0], ls, color=c, lw=lw); a.plot(x + 30 * np.cos(t), y0 + 30 * np.sin(t), ls, color=c, lw=lw); a.plot([x - 30, x - 30], [y0, 60], ls, color=c, lw=lw)
        a.add_patch(Circle((x, y0), 26, fc="none", ec=NEW, lw=2)); a.plot([x + 30], [50], "o", color=NEW, ms=9)
        a.annotate("", (x, 436), (x, y0 + 36), arrowprops=dict(arrowstyle="-", color=NEW, lw=1.3, ls=":"))
    a.plot([x - 30, x - 30], [60, 449], ":", color="#5b6669", lw=1.4)
a.add_patch(Rectangle((-480, -90), 470, 570, fc="none", ec=GREY)); a.text(-470, -70, "door side; heads park here", color="#5b6669"); a.text(-470, 455, "rear exits", color="#5b6669")
note(a, "wheel on a sled, pulled back by a light spring\n(slot 2 printing, the others parked)", (SX[1] - 30, 190), (-455, 5)); a.set(xlim=(-500, 15), ylim=(-100, 490), xlabel="X mm", ylabel="Y mm", aspect="equal")
a = axs[3]; a.set_title("4. Breathing loop, roof behind the EMU, from above", fontsize=14, loc="left")
a.add_patch(Rectangle((-520, -110), 550, 630, fc="none", ec=GREY)); a.add_patch(Rectangle((-491, -84), 492, 294, fc="#f4f5f5", ec=GREY, ls="--")); a.text(-470, 60, "EMU", color="#5b6669")
for x, n in ((-405, "tools 1, 4"), (-245, "tools 2, 5"), (-85, "tool 3")):
    for r, c, ls, lw in ((80, PARK, "--", 2.5), (32, ACT, "-", 1.6)): a.add_patch(Circle((x, 225 + r), r, fc="none", ec=c, ls=ls, lw=lw))
    a.text(x, 400, n, ha="center", color="#5b6669")
note(a, "one turn per tool: wide when parked,\nsmall at the farthest reach; its own\nstiffness winds it back", (-245, 385), (-500, 445)); a.set(xlim=(-540, 50), ylim=(-125, 530), xlabel="X mm", ylabel="Y mm", aspect="equal")
a = axs[4]; side(a, "5. One tube: only the carried head gets filament"); a.plot([474, 474], [330, 678], "-.", color="#5b6669", lw=1.6)
for X in W["rub"]["3"][1::4]: X = np.array(X); a.plot(X[:, 1], X[:, 2], color=ACT, lw=1, alpha=.65)
note(a, "one tube to the carriage; the EMU swaps\nfilament. Parked heads have no tube", (250, 655), (60, 800))
a = axs[5]; side(a, "6. Swap the roof round: EMU back, exits in front", (195, 489)); bundles(a, "runway_y50_z668")
a.add_patch(Rectangle((-60, 697), 245, 24, fc="none", ec=NEW, lw=2.5)); note(a, "low lid over mouths and\nflat take-ups, 25-30 mm", (20, 721), (-120, 830))
for ax in (axs[0], axs[4]):
    for l, c, ls, w in (("printing (solid)", ACT, "-", 1.2), ("parked (dashed)", PARK, "--", 2.8), ("new part (thick)", NEW, "-", 4)): ax.plot([], [], ls, color=c, lw=w, label=l)
    ax.legend(loc="lower right", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "no-arm-ideas.png"), dpi=80); print("no-arm-ideas-fig: OK")
