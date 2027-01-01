#!/usr/bin/env python3
"""STUDY figure for rear-docks.md: side view and plan of the turned gantry with the two bundle ideas.
    python3 cad/studies/rear_docks_fig.py <walks.pkl> [parts.json]     # matplotlib; REAR_CACHE's pickle from verify"""
import json, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import rear_docks as rd, rear_dock_bundles as rb
import __main__; __main__.Cfg = rb.Cfg
W = pickle.load(open(sys.argv[1], "rb"))
P = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/Documents/VT350/vt350-lite-92.parts.json")))["parts"]
P = [p for p in P if not p["consumed"] and "Sweep stand-in" not in p["label"] and not any(k in rd._where(p) + p["label"] for k in ("Bowden", "O2S cable", "O2S USB", "paint"))]
INK, GREY, PARK, ACT = "#1c2629", "#aab4b6", "#8a5a00", "#006d9c"
pick = lambda t, L: next(c for c in {k[0] for k in W} if (c.tilt, c.L) == (t, L) and c.wire == ("0.8" if L else "none"))
CASES = [("A. Fixed 740 mm bundle + 0.8 wire: needs the roof ~230 mm higher", pick(90, 740)),
         ("B. Sliding bundle, 0.42 N pull, no wire: today's roof", pick(0, 0))]


def rects(ax, ps, a, b, turn, **kw):
    for p in ps:
        q = rd.turn_box(p["bbox"]) if turn else p["bbox"]
        ax.add_patch(Rectangle((q[a + "min"], q[b + "min"]), q[a + "max"] - q[a + "min"], q[b + "max"] - q[b + "min"], **kw))


frame = [p for p in P if "VT Frame" in rd._where(p) and p["bbox"]["xmax"] < 31 and "panel" not in p["label"].lower() and not rd.is_head(p)]
heads, gan = [p for p in P if rd.is_head(p)], [p for p in P if rd.is_gantry(p)]
bed = [p for p in P if "build plate" in p["label"]]; roof = [p for p in P if p["label"] in ("Roof panel (3 mm)",)]
emu = [p for p in P if p["label"].startswith("EMU envelope")]
fig, axs = plt.subplots(2, 2, figsize=(15, 13), gridspec_kw=dict(height_ratios=[1.15, 1]))
for col, (title, c) in enumerate(CASES):
    w = {s: W[(c, s, 2000.0)] for s in range(1, 6)}
    for row, (a, b) in enumerate((("y", "z"), ("x", "y"))):
        ax = axs[row][col]; i, j = "xyz".index(a), "xyz".index(b)
        rects(ax, [p for p in frame if row == 0 or p["bbox"]["zmax"] > 420], a, b, False, fc="#eef1f1", ec=GREY, lw=.5)
        rects(ax, bed, a, b, False, fc="#dfe7e4", ec=INK, lw=.8)
        rects(ax, gan, a, b, True, fc="none", ec="#6b7d80", lw=.35); rects(ax, heads, a, b, True, fc="none", ec="#b9a37c", lw=.3)
        if row == 0:
            rects(ax, emu, a, b, False, fc="#f3eef7", ec="#7a5a99", lw=1, ls="--"); rects(ax, roof, a, b, False, fc=INK, ec=INK)
            ax.text(60, 1000, "EMU", color="#7a5a99")
        walk = w[1]
        for p in walk[1::3]:
            if p["ok"]: X = np.array(p["X"]); ax.plot(X[:, i], X[:, j], "-", color=ACT, lw=.9, alpha=.55)
        for s in range(2, 6): X = np.array(w[s][0]["X"]); ax.plot(X[:, i], X[:, j], "--", color=PARK, lw=2)
        ax.plot([], [], "-", color=ACT, label="T0 printing (solid)"); ax.plot([], [], "--", color=PARK, lw=2, label="T1-T4 parked (dashed)")
        ax.set_aspect("equal"); ax.set_xlabel(f"{a.upper()} mm"); ax.set_ylabel(f"{b.upper()} mm"); ax.legend(loc="lower left", fontsize=9)
        ax.set_title(title if row == 0 else "From above", fontsize=12)
        if row == 0: ax.set_xlim(-135, 540); ax.set_ylim(200, 1045); ax.text(-125, 215 if False else 330, "door side", color=INK); ax.text(440, 330, "rear", color=INK)
        else: ax.set_xlim(-530, 40); ax.set_ylim(-135, 540)
fig.tight_layout(); out = os.path.join(HERE, "rear-docks.png"); fig.savefig(out, dpi=95); print("rear-docks-fig: OK", out)
