#!/usr/bin/env python3
"""STUDY figure for no-arm-ideas.md: what passes through tool 3's lane at the height of its parts.   python3 cad/studies/no_arm_solids_fig.py
Side views. Only the pieces of the OTHER tools' bundles that lie within the part's width are drawn. matplotlib; about half a minute."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import no_arm_solids as s
INK, OK, BAD, NEW = "#1c2629", "#006d9c", "#b3261e", "#c9a227"; L = 3; STEP = 50
ba = s.ba; x0 = ba.dock_lock(L)[0]


def main():
    from multiprocessing import Pool
    names = ["runway R35 2000", "runway R25 2000"]; Ds = np.arange(0, 560, s.DD)
    with Pool(int(os.environ.get("ARMS_WORKERS", "6"))) as p:
        T = p.map_async(s.span, [(n, D) for D in Ds[::-1] for n in names], 2); hook = dict(p.map(s.rub, [(k, STEP) for k in range(1, 6)], 1)); R = {(n, D): r for n, D, r in T.get()}
    runs = {"Coat hook, as in the bench kit": (hook, None)} | {f"Runway, {n.split()[1].replace('R', 'R ')} bell": (s.walk(n, [R[n, D] for D in Ds], STEP), n) for n in names}
    fig, axs = plt.subplots(1, 3, figsize=(21, 5), sharey=True)
    for ax, (title, (W, n)) in zip(axs, runs.items()):
        if n is None: half = s.HALF; gap = lambda X: s.plate_gap(X, x0, s.HANGERS["kit"]) - s.BR
        else: _, Rb, zt, _ = s.CASES[n]; t = np.array([x0, s.MOUTH_Y, zt]); half = Rb; gap = lambda X: s.bell_gap(X, t, Rb) - s.BR - s.WALL / 2
        hits = 0
        for r, o in W.items():
            for q in o[1:] if r != L else ():
                if q is None: continue
                P = s.dense(q["X"], 12); bad = gap(q["X"]) < 0; hits += bad; P = np.where((np.abs(P[:, 0] - x0) < half + s.BR)[:, None], P, np.nan)
                ax.plot(P[:, 1], P[:, 2], color=BAD if bad else OK, lw=2.6 if bad else 1.1, ls="--" if bad else "-", alpha=.9 if bad else .45, zorder=4 if bad else 2)
        if n is None: ax.fill(*zip(*s.HANGERS["kit"]), fc="#f3e6b0", ec=INK, lw=1.6, zorder=3, alpha=.85)
        else:
            c = s.channel(x0, Rb)[:, 1:]; g = np.gradient(c, axis=0); g[0] = (-1, 0); g /= np.linalg.norm(g, axis=1)[:, None]; m = s.CH_R * np.column_stack([-g[:, 1], g[:, 0]])
            ax.fill(*np.vstack([c + m, (c - m)[::-1]]).T, fc="#f3e6b0", ec=INK, lw=1.6, zorder=3, alpha=.85)
            a = np.linspace(0, math.pi / 2, 30); r = Rb - s.BR; u, z = Rb - r * np.cos(a), zt - r * np.sin(a)
            ax.fill(np.concatenate([s.MOUTH_Y - u[::-1], s.MOUTH_Y + u]), np.concatenate([z[::-1], z]), fc="#f3e6b0", ec=INK, lw=1.6, zorder=3, alpha=.85)
        ax.axhline(679, color=INK, lw=3); ax.text(315, 683, "ceiling", ha="right", fontsize=11); ax.axhline(560, color=INK, lw=1, ls=":"); ax.text(315, 551, "top of the heads", ha="right", fontsize=11)
        ax.set_title(f"{title}: {hits} hits on this one" if hits else f"{title}: no hits", fontsize=15, loc="left"); ax.set(xlim=(-10, 320), ylim=(540, 695), aspect="equal", xlabel="Y mm (door at the left)")
    axs[0].set_ylabel("Z mm")
    for c, w, l, t in ((BAD, 2.6, "--", "another tool's bundle, hitting the part (dashed)"), (OK, 1.1, "-", "another tool's bundle, clear (thin, solid)")): axs[0].plot([], [], color=c, lw=w, ls=l, label=t)
    axs[0].legend(loc="lower left", fontsize=10, bbox_to_anchor=(0, -0.38), frameon=False)
    fig.suptitle("What passes through tool 3's lane while another tool prints (stiffness 2000, heads every 50 mm)", fontsize=16, x=.01, ha="left"); fig.subplots_adjust(left=.035, right=.995, top=.86, bottom=.24, wspace=.03)
    fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-arm-solids.png"), dpi=75)


if __name__ == "__main__": main()
