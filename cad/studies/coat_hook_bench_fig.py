#!/usr/bin/env python3
"""The bench kit's drilling plan, for coat-hook-bench.md.   python3 cad/studies/coat_hook_bench_fig.py   (matplotlib)
Board corner = model Y -60, Z 440. The screw places come from coat_hook_bench_fc.py's own numbers."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
src = open(os.path.join(HERE, "coat_hook_bench_fc.py")).read(); v = {k: float(x) for k, x in re.findall(r'"([A-Z_]+)": \((-?[\d.]+),', src)}
D = json.load(open(os.path.join(HERE, "..", "data", "coat_hook_slide.json"))); X0, Y0 = -60.0, 440.0
posts = eval(re.search(r"posts = (\[.*?\])\n", src)[1]); x0 = v["LOCK_Y"] - v["BLK_W"] / 2 - v["STOP_T"]; s0 = v["LOCK_Z"] - v["BLK_H"] - v["SHELF_T"]
SCREWS = [("A", *posts[0]), ("B", *posts[1]), ("C", *posts[2]), ("D", x0 + 15, s0 - 9), ("E", x0 + v["LDG_L"] - 15, s0 - 9), ("F", v["ENTRY_Y"], v["ENTRY_Z"] - 24), ("G", v["ENTRY_Y"], v["ENTRY_Z"] + 24), ("H", v["ROL_X"], v["ENTRY_Z"] - v["ROL_R"] + v["ROL_V"])]
if __name__ == "__main__":
    fig, a = plt.subplots(figsize=(17, 8)); INK, NEW, ACT, PARK = "#1c2629", "#8f2d56", "#006d9c", "#8a5a00"; t = lambda x, y: (x - X0, y - Y0)
    a.add_patch(Rectangle((0, 0), 750, 300, fc="#f6f1e8", ec=INK, lw=1.5)); drop = v["COL_FLOOR"] + v["CAB_D"] / 2 - v["PIN_Z"]
    o = [(82, 654), (181, 615), (199, 582), (225, 582), (225, 600.4), (187.5, 631), (93.5, 667.5), (93.5, 677), (225, 666), (225, 700), (82, 700)]
    a.add_patch(Polygon([t(*p) for p in o], fc="#dbe5ea", ec=INK)); a.add_patch(Rectangle(t(x0, s0 - 18), v["LDG_L"], 54, fc="#dbe5ea", ec=INK)); a.add_patch(Rectangle(t(x0, s0), v["LDG_L"], v["SHELF_T"], fc="#9fb4be", ec=INK)); a.add_patch(Rectangle(t(x0, s0), v["STOP_T"], 26, fc="#9fb4be", ec=INK))
    a.add_patch(Rectangle(t(v["ENTRY_Y"] - 15, v["ENTRY_Z"] - 31), 30, 62, fc="#dbe5ea", ec=INK)); a.add_patch(Circle(t(v["ROL_X"], SCREWS[-1][2]), v["ROL_R"], fc="#dbe5ea", ec=INK))
    c = D["cases"][1]; n = len(c["steps"]) - 1
    for i, k, ls, lb in ((0, ACT, "-", "start: head 120 mm short"), (5, "#5b6669", ":", "60 mm short"), (n, PARK, "--", "docked")):
        q = c["steps"][i]; p = [t(*z) for z in q["X"]]; a.plot(*zip(*p), ls, color=k, lw=2.5, label=f"bundle, {lb}"); a.plot(*t(*q["q"]), "o", color=k, ms=9, mfc="white", mew=2)
        b = v["LOCK_Y"] + q["dy"]; a.add_patch(Rectangle(t(b - 15, v["LOCK_Z"] - 50), 30, 50, fc="none", ec=k, ls=ls, lw=1.8))
    a.plot(*zip(t(465, 678), t(640, 678)), color=INK, lw=1); a.plot(*zip(t(652, 669), t(652, 500)), color=INK, lw=1); a.add_patch(Rectangle((702, 30), 20, 30, fc="#777", ec=INK)); a.text(700, 15, "weight", ha="center"); a.text(590, 244, "string", ha="center")
    for m, x, y in SCREWS: p = t(x, y); a.plot(*p, "+", color=NEW, ms=13, mew=2); a.annotate(f"{m}  {p[0]:.0f}, {p[1]:.0f}", p, (7, 8), textcoords="offset points", color=NEW, fontsize=11, weight="bold", bbox=dict(fc="white", ec="none", pad=1, alpha=.85))
    for s, x, y in (("rails", 245, 290), ("ledge; the head slides here", 200, 30), ("rear guide", 509, 285), ("roller", 700, 250)): a.text(x, y, s, ha="center" if x > 400 else "left", fontsize=11)
    a.set(xlim=(-15, 765), ylim=(-15, 312), aspect="equal", xlabel="mm from the board's left edge", ylabel="mm from its bottom edge"); a.set_title("Screw places on an upright 750 x 300 board. Circles: the collar", loc="left", fontsize=14); a.legend(loc="lower center", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "coat-hook-bench-plan.png"), dpi=75); print("coat-hook-bench-fig: OK")
