#!/usr/bin/env python3
"""STUDY figure for rear-docks.md: side views of four ways without arms.
    python3 cad/studies/rear_dock_ways_fig.py <ways.json>      # WAYS_SHAPES of rear_dock_ways.py verify; matplotlib"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import rear_docks as rd
W = {tuple(k): w for k, e, w in json.load(open(sys.argv[1])) if e == 2000.0}
C = json.load(open(os.path.join(HERE, "../data/rear_dock_outside.json")))["C 0.8 shapes"]
P = json.load(open(os.path.expanduser("~/Documents/VT350/vt350-lite-92.parts.json")))["parts"]
P = [p for p in P if not p["consumed"] and "Sweep stand-in" not in p["label"]]
INK, GREY, PARK, ACT, OUT = "#1c2629", "#aab4b6", "#8a5a00", "#006d9c", "#7a5a99"
frame = [p for p in P if "VT Frame" in rd._where(p) and p["bbox"]["xmax"] < 31 and "panel" not in p["label"].lower() and not rd.is_head(p)]
heads = [p for p in P if rd.is_head(p)]; bed = [p for p in P if "build plate" in p["label"]]
emu = [p for p in P if p["label"].startswith("EMU envelope")]; roof = [p for p in P if p["label"] == "Roof panel (3 mm)"]
fig, axs = plt.subplots(2, 2, figsize=(16, 12.5))
def box(ax, ps, turn=False, **kw):
    for p in ps:
        q = rd.turn_box(p["bbox"]) if turn else p["bbox"]; ax.add_patch(Rectangle((q["ymin"], q["zmin"]), q["ymax"] - q["ymin"], q["zmax"] - q["zmin"], **kw))
D = ("D", 470, 1, 0, "none")
CASES = [("C. Rear docks, wire loop outside: sticks in its tube", D), ("D. Rear docks, bell mouth + weighted wheel outside", D),
         ("F. Rear docks, mouths in the roof, take-up above it", ("F", 340, 1, 0, "none")), ("G. TODAY'S gantry and docks, mouths above the docks", ("G", 90, 1, 0, "none"))]
for ax, (title, k) in zip(axs.flat, CASES):
    t = k[0] != "G"; w = W[k]
    box(ax, frame, fc="#eef1f1", ec=GREY, lw=.5); box(ax, bed, fc="#dfe7e4", ec=INK, lw=.8); box(ax, heads, t, fc="none", ec="#b9a37c", lw=.3)
    box(ax, emu, fc="none", ec=OUT, lw=1, ls="--"); box(ax, roof, fc=INK, ec=INK); ax.text(-70, 985, "EMU today", color=OUT)
    for p in w["1"][1::4]: X = np.array(p["X"]); ax.plot(X[:, 1], X[:, 2], color=ACT, lw=1, alpha=.6)
    X = np.array(w["3"][0]["X"]); ax.plot(X[:, 1], X[:, 2], "--", color=PARK, lw=2.6)
    kw = dict(color=OUT, lw=2, ls="-.")
    if title[0] == "C":
        for o in C:
            if o["L"] in (400, 600, 850): X = np.array(o["X"]); ax.plot(525 + (X[0, 1] - X[:, 1]), X[:, 2], **kw)
    elif title[0] == "D":
        ax.plot([470, 545], [660, 660], **kw); ax.plot([580, 580], [625, 260], **kw); ax.plot([650, 650], [260, 690], **kw)
        a = np.linspace(0, np.pi / 2, 20); ax.plot(545 + 35 * np.sin(a), 625 + 35 * np.cos(a), **kw); a = np.linspace(0, np.pi, 30); ax.plot(615 - 35 * np.cos(a), 260 - 35 * np.sin(a), **kw)
        ax.text(662, 250, "wheel,\n245 mm\ntravel", color=OUT, va="center")
    else:
        y = k[1]; ax.annotate("", (y, 830), (y, 690), arrowprops=dict(arrowstyle="->", color=OUT, lw=2)); ax.text(y + 10, 790, "to the take-up\n(~200 mm wheel travel,\nno place found yet)", color=OUT, bbox=dict(fc='white', ec='none', pad=1))
    for h, ls, c, l in ((1, "-", ACT, "slot 1 printing (solid)"), (2.6, "--", PARK, "parked (dashed)"), (2, "-.", OUT, "outside (dash-dot)")): ax.plot([], [], ls, color=c, lw=h, label=l)
    ax.set(xlim=(-135, 900), ylim=(215, 1045), xlabel="Y mm (door at the left)", ylabel="Z mm", aspect="equal"); ax.set_title(title, fontsize=13); ax.legend(loc="upper right", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "rear-dock-ways.png"), dpi=90); print("rear-dock-ways-fig: OK")
