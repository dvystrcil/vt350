"""Where the bundle goes, seen from the ramp arm (vt350#312). Plain python3 + numpy + matplotlib; reads the swing-arm
study's saved shapes, opens no model, solves nothing.

    python3 cad/studies/ramp_arm_envelope.py     # ~1 min; writes cad/data/ramp_arm_envelope.json, the page below

Why: the first concept of the ramp arm (cad/parts/ramp_arm_concept_fc.py, #425) put a 10 x 8 bar from the pivot to the
tip ring at the study's arm line (Z 670). The study treats the arm as a line: the bundle runs free from the roof exit
to a ring at the tip, and from there to the head. A real bar takes room, and two things went unchecked:
  1. the bar ends in the tip ring's rear face, across its bore, so the bundle can't enter the ring at all;
  2. where the bundle runs between the roof exit and the tip, relative to the arm.
This study answers 2 (1 needs no study): every solved position of the ramp arm (all 5 tools, parked and every lock
position of the walk) is turned into the arm's own frame (r along the arm from the pivot axis, lateral across it, z
up from the trunnion axis, Z 670 docked; the arm's swing and tilt undone), and the bundle, 9.2 mm round, is laid into
a 1 mm grid. Each cell counts the positions whose bundle passes through it. Then candidate arm bodies are scored:
how many positions' bundles they touch (feed span: roof exit to tip; head span: tip to head).

Three feeds (bowden_swing_arm.py, SWING_FEED, ramp 112 20 10 25, EI 2000, 160 mm spine), the saved shapes of each:
  roof      the roof exit clamp (Y 449, Z 679) pointing 45 deg down: the pick (#423)
  roofmouth the roof exit with a free mouth (the bundle leaves where its shape takes it)
  rearlow   a feed low behind the pivot (Y 478, Z 645)
Writes: cad/data/ramp_arm_envelope.json (the scores), notes/reference/ramp-arm-envelope.html and its pictures in
notes/reference/ramp-arm-envelope/. Log: cad/data/logs/ramp_arm_envelope.log."""
import json, math, os, sys, time

import numpy as np

REPO = os.environ.get("VT350_REPO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(REPO, "cad", "data")
PAGE = os.path.join(REPO, "notes", "reference", "ramp-arm-envelope.html")
PICS = os.path.join(REPO, "notes", "reference", "ramp-arm-envelope")
FEEDS = {"roof": "bowden_swing_arm_wire0.8128_feed_roof_spine160_shapes.json",
         "roofmouth": "bowden_swing_arm_wire0.8128_feed_roofmouth_spine160_shapes.json",
         "rearlow": "bowden_swing_arm_wire0.8128_feed_rearlow_spine160_shapes.json"}
CONFIG = "ramp 112 20 10 25"
RB = 4.6                         # the bundle's radius (9.2 mm: PTFE + Nitehawk cable, #312)
ARM_Z = 670.0                    # the trunnion axis (docked): z 0 here
CEIL = 679.0 - ARM_Z             # the roof felt's underside
# the grid, arm frame (mm)
R0, R1, L0, L1, Z0, Z1 = -12, 128, -32, 32, -48, 14
BAR_HW = 5.0                     # the side view counts a band this far either side of the arm's centre line
PLAN_Z = (-20, -14, -8, -4, 0, 4, 7)
LOG = open(os.path.join(DATA, "logs", "ramp_arm_envelope.log"), "w"); T0 = time.time()
def say(*a):
    LOG.write(f"[{time.time() - T0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); LOG.flush()


def poses(shapes):
    """(slot, parked, swing deg, tilt deg, [(r, lat, z) feed, (r, lat, z) head]) for every solved position, arm frame"""
    for slot, e in sorted(shapes.items()):
        O = np.array(e["anchor"])
        for i, w in enumerate([e["parked"]] + [w for w in e["walk"] if w.get("X")]):
            X = np.array(w["X"]).reshape(-1, 3); tip = np.array(w["tip"])
            k = int(np.argmin(np.linalg.norm(X - tip, axis=1)))
            dt = tip - O; s = math.atan2(dt[0], -dt[1]); t = math.asin(-dt[2] / np.linalg.norm(dt))
            spans = []
            for part in (X[:k + 1], X[k:]):
                P = []
                for a, b in zip(part[:-1], part[1:]):
                    m = max(1, int(np.linalg.norm(b - a) / 0.5))
                    P.extend(a + (b - a) * j / m for j in range(m))
                P = np.array(P + [part[-1]]) - O
                al = P[:, 0] * math.sin(s) - P[:, 1] * math.cos(s); la = P[:, 0] * math.cos(s) + P[:, 1] * math.sin(s)
                spans.append((al * math.cos(t) - P[:, 2] * math.sin(t), la, al * math.sin(t) + P[:, 2] * math.cos(t)))
            yield int(slot) + 1, i == 0, math.degrees(s), math.degrees(t), spans


BALL = np.array([(i, j, k) for i in range(-5, 6) for j in range(-5, 6) for k in range(-5, 6)
                 if (max(abs(i) - 0.5, 0) ** 2 + max(abs(j) - 0.5, 0) ** 2 + max(abs(k) - 0.5, 0) ** 2) < RB ** 2])
SHAPE = (R1 - R0, L1 - L0, Z1 - Z0)


def occupancy(P):
    """per-cell counts of positions whose bundle passes through: {feed, head, all} (r, lat, z) int arrays"""
    out = {k: np.zeros(SHAPE, np.int32) for k in ("feed", "head", "all")}
    for slot, parked, s, t, spans in P:
        seen = {}
        for name, (r, l, z) in zip(("feed", "head"), spans):
            c = np.stack([np.floor(r) - R0, np.floor(l) - L0, np.floor(z) - Z0], axis=1).astype(int)
            c = np.unique(c, axis=0)
            idx = (c[:, None, :] + BALL[None, :, :]).reshape(-1, 3)
            ok = np.all((idx >= 0) & (idx < np.array(SHAPE)), axis=1)
            g = np.zeros(SHAPE, bool); g[tuple(idx[ok].T)] = True
            seen[name] = g; out[name] += g
        out["all"] += seen["feed"] | seen["head"]
    return out


def touches(P, boxes, clear=0.0):
    """how many positions' feed / head spans come within `clear` of any box (r0, r1, l0, l1, z0, z1); the closest"""
    n = {"feed": 0, "head": 0}; worst = {"feed": 1e9, "head": 1e9}
    for slot, parked, s, t, spans in P:
        for name, (r, l, z) in zip(("feed", "head"), spans):
            hit = False
            for (r0, r1, l0, l1, z0, z1) in boxes:
                dr = np.maximum(np.maximum(r0 - r, r - r1), 0)
                dl = np.maximum(np.maximum(l0 - l, l - l1), 0); dz = np.maximum(np.maximum(z0 - z, z - z1), 0)
                d = np.sqrt(dr ** 2 + dl ** 2 + dz ** 2) - RB
                worst[name] = min(worst[name], float(d.min()))
                hit |= bool((d < clear).any())
            n[name] += hit
    return n, {k: round(v, 2) for k, v in worst.items()}


TIP_R = 112.0
# candidate arm bodies, arm frame (r0, r1, l0, l1, z0, z1); the tip ring itself is left out (the bundle goes through it)
CANDIDATES = {
    "concept": ("the first concept: a 10 x 8 bar on the arm line, Z 666-674 (#425)",
                [(-9, 16, -8.2, 8.2, -4, 4), (16, TIP_R - 6, -5, 5, -4, 4)]),
    "under_ring": ("a 10 x 6 bar whose top is the tip ring's bore bottom (bore 10.5 on the arm line): Z 658.75-664.75",
                   [(-9, 16, -8.2, 8.2, -4, 4), (16, TIP_R - 6, -5, 5, -11.25, -5.25)]),
    "low_boom": ("a low boom: the root as now, a neck straight down in front of the ramp ring, a 10 x 8 bar at "
                 "Z 648-656 to r 96, a post up to the ring",
                 [(-9, 16, -8.2, 8.2, -4, 4), (14, 22, -5, 5, -22, -4), (22, 96, -5, 5, -22, -14),
                  (96, TIP_R - 6, -5, 5, -22, -6.65)]),
    "low_boom_short_post": ("the low boom with the bar to r 104 and a 6 mm post right under the ring",
                            [(-9, 16, -8.2, 8.2, -4, 4), (14, 22, -5, 5, -22, -4), (22, 104, -5, 5, -22, -14),
                             (104, TIP_R - 6, -3, 3, -22, -6.65)]),
    # the owner's loop (2026-12-07), as on the first arms (bowden_arms.py): the bar beside the bundle, a web to a ring
    "side_bar": ("the loop arm: an 8 x 8 bar 13-21 mm to one side (+X when straight), Z 660-668, from the root to a "
                 "web at the loop; the loop a ring of bore 11, 2 mm wall, round the bundle (the ring itself left out)",
                 [(-9, 16, -8.2, 8.2, -4, 4), (16, TIP_R - 5, 13, 21, -10, -2), (TIP_R - 5, TIP_R + 5, 7.5, 21, -10, -2)]),
    "side_bar_other": ("the loop arm's bar on the other side (-X)",
                       [(-9, 16, -8.2, 8.2, -4, 4), (16, TIP_R - 5, -21, -13, -10, -2), (TIP_R - 5, TIP_R + 5, -21, -7.5, -10, -2)]),
}
SIDE = (13, 21, -10, -2)          # the loop arm's bar: lat 13..21, z -10..-2 (Z 660-668)
LOOP_R, LOOP_IN = 7.5, 5.5        # the loop ring: bore 11, 2 mm wall; its top Z 677.5, 1.5 under the felt (the first
                                  # arms' R 14 / bore 20 ring would reach Z 684, 5 mm into the felt: they hung lower)
HORN_R = 30.0                     # the bundle's bend limit (R 30, #424): the horn's centre-line radius


def tip_turns(P):
    """per position: the bundle's turn at the tip ring (deg, between the last 6 mm in and the first 6 mm out), the
    out direction's elevation (deg) and its largest sideways part (the arm points at the head, so ~0)"""
    out = []
    for slot, parked, s, t, spans in P:
        f = np.stack(spans[0], 1); h = np.stack(spans[1], 1)
        a = f[-1] - f[-13]; b = h[12] - h[0]; a /= np.linalg.norm(a); b /= np.linalg.norm(b)
        out.append((math.degrees(math.acos(float(np.clip(a @ b, -1, 1)))), math.degrees(math.asin(b[2])),
                    abs(float(b[1])), math.degrees(math.atan2(a[1], a[0]))))
    return np.array(out)


def feed_stats(shapes):
    """the swing-arm study's own scores for this feed, from its shapes: walk positions touching another bundle, the
    tightest bend in the feed span, the lock bend, the dancer's travel; and the bundle's direction leaving the roof exit
    (angle from the clamp's 45 deg bore, below horizontal, heading: 0 forward, + toward +X)"""
    n = t = 0; fr, lk, travel, dev, elev, head = [], [], [], [], [], []
    bore = np.array([0, -1, -1]) / math.sqrt(2)
    for slot, e in shapes.items():
        Ls = []
        for i, w in enumerate([e["parked"]] + [w for w in e["walk"] if w.get("X")]):
            X = np.array(w["X"]).reshape(-1, 3); d = X[1] - X[0]; d = d / np.linalg.norm(d)
            dev.append(math.degrees(math.acos(float(np.clip(d @ bore, -1, 1)))))
            elev.append(math.degrees(math.asin(-d[2]))); head.append(math.degrees(math.atan2(d[0], -d[1])))
            if i == 0: continue
            n += 1; t += w.get("gap") is not None and w["gap"] < 0
            if w.get("feed_R") is not None: fr.append(w["feed_R"])
            if w.get("lock") is not None: lk.append(w["lock"])
            Ls.append(w["L"] + w["L_feed"])
        travel.append((max(Ls) - min(Ls)) / 2)
    return dict(walk=n, touching=t, touching_pct=round(100 * t / n, 1), feed_R_min=round(min(fr), 1),
                feed_R_under_30=sum(r < 30 for r in fr), lock_R_min=round(min(lk), 1), travel_max=round(max(travel)),
                exit_from_bore=[round(min(dev)), round(max(dev))], exit_below_horizontal=[round(min(elev)), round(max(elev))],
                exit_heading=[round(min(head)), round(max(head))])


def plots(occ, n, feed):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle, Circle
    cm = LinearSegmentedColormap.from_list("b", [(1, 1, 1, 0), (0.05, 0.44, 0.49, 1)])
    ink, arm, bad = "#1c2629", "#b26b12", "#c7361c"
    os.makedirs(PICS, exist_ok=True)
    files = []
    # side view: positions whose bundle passes through the bar's band (|lat| <= BAR_HW), per (r, z)
    band = slice(int(-BAR_HW - L0), int(BAR_HW - L0))
    for name, label in (("all", "both spans"), ("feed", "roof exit to tip"), ("head", "tip to head")):
        g = (occ[name][:, band, :] > 0)
        side = occ[name][:, band, :].max(axis=1) / n * 100
        fig, ax = plt.subplots(figsize=(12, 4.6), dpi=110)
        im = ax.imshow(side.T, origin="lower", extent=(R0, R1, Z0 + ARM_Z, Z1 + ARM_Z), cmap=cm, vmin=0, vmax=60,
                       aspect="equal", interpolation="nearest")
        cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01); cb.set_label("% of positions with bundle here")
        # the concept (docked): root, bar, tip ring; the fixed parts
        for (r0, r1, z0, z1), lab in (((-8.9, 16, 666, 674), None), ((16, TIP_R - 6, 666, 674), "concept arm (#425)")):
            ax.add_patch(Rectangle((r0, z0), r1 - r0, z1 - z0, fill=False, ec=arm, lw=1.6, label=lab))
        ax.add_patch(Rectangle((TIP_R - 6, 664.5), 12, 11, fill=False, ec=arm, lw=1.6, ls="--"))
        ax.add_patch(Rectangle((8, 662.2), 5, 3.8, fc="#8a989a", ec="none", label="ramp ring (fixed)"))
        ax.add_patch(Rectangle((-12, 675.8), 25, 3.0, fc="#8a989a", ec="none"))
        ax.axhline(CEIL + ARM_Z, color=ink, lw=1, ls=":"); ax.text(R1 - 1, CEIL + ARM_Z + 0.6, "roof felt Z 679", ha="right", fontsize=8)
        ax.add_patch(Circle((19, 679), 1.2, color=bad)); ax.text(21, 680.5, "roof exit", fontsize=8, color=bad)
        ax.set_xlabel("r, along the arm from the pivot axis (mm)"); ax.set_ylabel("Z docked (mm)")
        ax.set_title(f"Side view, {feed} feed, {label}: bundle within {BAR_HW:g} mm of the arm's centre line "
                     f"({n} positions, 5 tools)", fontsize=10)
        ax.legend(loc="lower left", fontsize=8, frameon=False)
        ax.grid(color="#c9d2d0", lw=0.4)
        fn = f"side-{feed}-{name}.png"; fig.tight_layout(); fig.savefig(os.path.join(PICS, fn)); plt.close(fig); files.append(fn)
    # plan views at heights
    fig, axs = plt.subplots(len(PLAN_Z), 1, figsize=(12, 2.3 * len(PLAN_Z)), dpi=100, sharex=True)
    for ax, zc in zip(axs, PLAN_Z):
        k0, k1 = int(zc - 1 - Z0), int(zc + 1 - Z0)
        pl = occ["all"][:, :, k0:k1].max(axis=2) / n * 100
        ax.imshow(pl.T, origin="lower", extent=(R0, R1, L0, L1), cmap=cm, vmin=0, vmax=60, aspect="equal",
                  interpolation="nearest")
        ax.add_patch(Rectangle((-8.9, -8.2), 24.9, 16.4, fill=False, ec=arm, lw=1.2))
        ax.add_patch(Rectangle((16, -5), TIP_R - 22, 10, fill=False, ec=arm, lw=1.2))
        ax.set_ylabel(f"Z {ARM_Z + zc:.0f}\nlateral", fontsize=8); ax.grid(color="#c9d2d0", lw=0.4)
    axs[-1].set_xlabel("r, along the arm from the pivot axis (mm)")
    axs[0].set_title(f"Plan views, {feed} feed, both spans: % of positions with bundle in a 2 mm layer at each height "
                     f"(the concept arm in orange)", fontsize=10)
    fn = f"plan-{feed}.png"; fig.tight_layout(); fig.savefig(os.path.join(PICS, fn)); plt.close(fig); files.append(fn)
    return files


def loop_plots(occ, n, feed, turns):
    """the loop arm over the bundle: side view of the bar's band, side view of the centre band with the loop and horn,
    a plan at the bar's height, and the turn at the tip"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle, Circle, Wedge, Arc
    cm = LinearSegmentedColormap.from_list("b", [(1, 1, 1, 0), (0.05, 0.44, 0.49, 1)])
    ink, arm, bad, horn = "#1c2629", "#b26b12", "#c7361c", "#6b4fa0"
    l0, l1, z0, z1 = SIDE
    fig, axs = plt.subplots(3, 1, figsize=(12, 12.5), dpi=110, gridspec_kw=dict(height_ratios=[1, 1.9, 1.15]))
    # 1. side view of the bar's band (both sides: the worse of +lat and -lat)
    bp = slice(int(l0 - L0), int(l1 - L0)); bm = slice(int(-l1 - L0), int(-l0 - L0))
    side = np.maximum(occ["all"][:, bp, :].max(axis=1), occ["all"][:, bm, :].max(axis=1)) / n * 100
    ax = axs[0]
    im = ax.imshow(side.T, origin="lower", extent=(R0, R1, Z0 + ARM_Z, Z1 + ARM_Z), cmap=cm, vmin=0, vmax=60,
                   aspect="equal", interpolation="nearest")
    ax.add_patch(Rectangle((16, z0 + ARM_Z), TIP_R + 5 - 16, z1 - z0, fill=False, ec=arm, lw=1.8, label="side bar + web"))
    ax.add_patch(Rectangle((-8.9, 666), 24.9, 8, fill=False, ec=arm, lw=1.2, ls="--", label="root (trunnions, on the arm line)"))
    ax.axhline(679, color=ink, lw=1, ls=":")
    ax.set_title(f"1. Side view of the bar's band only ({l0}-{l1} mm to either side of the arm line): no bundle crosses "
                 f"the bar", fontsize=10)
    ax.set_ylabel("Z docked (mm)"); ax.legend(loc="lower left", fontsize=8, frameon=False); ax.grid(color="#c9d2d0", lw=0.4)
    # 2. side view of the centre band with the loop and the horn
    band = slice(int(-BAR_HW - L0), int(BAR_HW - L0))
    ext = (R0, R1 + 40, Z0 + ARM_Z - 40, Z1 + ARM_Z)
    side = occ["all"][:, band, :].max(axis=1) / n * 100
    ax = axs[1]
    ax.imshow(side.T, origin="lower", extent=(R0, R1, Z0 + ARM_Z, Z1 + ARM_Z), cmap=cm, vmin=0, vmax=60,
              aspect="equal", interpolation="nearest")
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    ax.add_patch(Rectangle((TIP_R - 5, ARM_Z - LOOP_R), 10, 2 * LOOP_R, fill=False, ec=arm, lw=1.8, label=f"loop: bore {2 * LOOP_IN:g}, wall {LOOP_R - LOOP_IN:g} (section)"))
    ax.add_patch(Rectangle((TIP_R - 5, ARM_Z - 14), 10, 28, fill=False, ec=bad, lw=1, ls=":",
                           label="the first arms' loop (R 14): into the felt"))
    ax.add_patch(Rectangle((TIP_R - 5, ARM_Z - LOOP_IN), 10, 2 * LOOP_IN, fc="white", ec=arm, lw=0.8))
    tmax = float(turns[:, 0].max())
    c = (TIP_R, ARM_Z - HORN_R)
    ax.add_patch(Wedge(c, HORN_R - RB, 90 - tmax - 5, 90, fc=horn, alpha=0.25, ec=horn, lw=1.2,
                       label=f"horn: the bundle wraps it at R {HORN_R:g} (its centre line), up to {tmax:.0f} deg"))
    for t in (60, 90, tmax):
        th = math.radians(90 - t)
        p = (c[0] + HORN_R * math.cos(th), c[1] + HORN_R * math.sin(th))
        tx, tz = math.cos(math.radians(-t)), math.sin(math.radians(-t))
        ax.add_patch(Arc(c, 2 * HORN_R, 2 * HORN_R, theta1=90 - t, theta2=90, color=horn, lw=1.4))
        ax.plot([p[0], p[0] + 25 * tx], [p[1], p[1] + 25 * tz], color=horn, lw=1, ls="--")
        ax.text(p[0] + 25 * tx + 1, p[1] + 25 * tz, f"{t:.0f} deg", fontsize=8, color=horn)
    ax.plot([16, TIP_R], [ARM_Z, ARM_Z], color=ink, lw=0.8, ls="-.")
    ax.axhline(679, color=ink, lw=1, ls=":"); ax.text(R1 + 38, 680, "roof felt Z 679", ha="right", fontsize=8)
    ax.add_patch(Circle((19, 679), 1.2, color=bad)); ax.text(21, 680.5, "roof exit (free mouth)", fontsize=8, color=bad)
    ax.set_title(f"2. Side view on the arm line (+-{BAR_HW:g} mm): the bundle comes in along the arm and leaves the loop "
                 f"downward; the horn under the loop keeps that turn at R {HORN_R:g}", fontsize=10)
    ax.set_ylabel("Z docked (mm)"); ax.legend(loc="lower left", fontsize=8, frameon=False); ax.grid(color="#c9d2d0", lw=0.4)
    # 3. plan at the bar's height
    k0, k1 = int(z0 - Z0), int(z1 - Z0)
    pl = occ["all"][:, :, k0:k1].max(axis=2) / n * 100
    ax = axs[2]
    ax.imshow(pl.T, origin="lower", extent=(R0, R1, L0, L1), cmap=cm, vmin=0, vmax=60, aspect="equal",
              interpolation="nearest")
    ax.add_patch(Rectangle((16, l0), TIP_R + 5 - 16, l1 - l0, fill=False, ec=arm, lw=1.8))
    ax.add_patch(Rectangle((TIP_R - 5, -LOOP_R), 10, 2 * LOOP_R, fill=False, ec=arm, lw=1.4))
    ax.add_patch(Rectangle((TIP_R - 5, LOOP_R), 10, l1 - LOOP_R, fill=False, ec=arm, lw=1.4))
    ax.add_patch(Rectangle((-8.9, -8.2), 24.9, 16.4, fill=False, ec=arm, lw=1.2, ls="--"))
    ax.set_title(f"3. Plan, Z {ARM_Z + z0:.0f}-{ARM_Z + z1:.0f} (the bar's height): the bar beside the bundle, the web, "
                 f"the loop", fontsize=10)
    ax.set_xlabel("r, along the arm from the pivot axis (mm)"); ax.set_ylabel("lateral (mm)"); ax.grid(color="#c9d2d0", lw=0.4)
    fn1 = f"loop-{feed}.png"; fig.tight_layout(); fig.savefig(os.path.join(PICS, fn1)); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=110)
    ax.hist(turns[:, 0], bins=np.arange(0, 135, 5), color="#0d707d")
    for t in (60, 90): ax.axvline(t, color=ink, lw=0.8, ls=":")
    ax.set_xlabel("the bundle's turn at the loop (deg)"); ax.set_ylabel("positions")
    ax.set_title(f"Turn at the loop, {feed} feed ({len(turns)} positions)", fontsize=10)
    fn2 = f"turn-{feed}.png"; fig.tight_layout(); fig.savefig(os.path.join(PICS, fn2)); plt.close(fig)
    return [fn1, fn2]


def page(res):
    css = open(os.path.join(REPO, "notes", "reference", "bowden-layouts.html")).read()
    css = css[css.index("<style>") + 7: css.index("</style>")]
    css = css[:css.index(".controls")]          # the sheet's colours, type and header only
    r = res["feeds"]
    rows = "".join(
        f"<tr><td>{c}</td><td>{CANDIDATES[c][0]}</td>"
        + "".join(f"<td class=num>{r[f]['candidates'][c]['feed']}</td><td class=num>{r[f]['candidates'][c]['head']}</td>"
                  for f in FEEDS) + "</tr>" for c in CANDIDATES)
    npos = " / ".join(str(r[f]["positions"]) for f in FEEDS)
    pics = "".join(f'<figure><img src="ramp-arm-envelope/{fn}" alt="{fn}"><figcaption>{fn}</figcaption></figure>'
                   for f in FEEDS for fn in r[f]["pictures"])
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VT350 Ramp Arm: Where the Bundle Goes</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{css}
section {{ background: var(--sheet); border: 1px solid var(--line); border-radius: 8px; padding: 16px 20px; }}
h2 {{ font-size: 1.1rem; margin: 0 0 8px; }}
p, li {{ max-width: 80ch; }}
table {{ border-collapse: collapse; font-size: 0.85rem; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 4px 8px; text-align: left; vertical-align: top; }}
td.num {{ font-family: var(--mono); text-align: right; }}
figure {{ margin: 0 0 16px; }} figure img {{ max-width: 100%; background: #fff; border: 1px solid var(--line); }}
figcaption {{ font-family: var(--mono); font-size: 0.75rem; color: var(--muted); }}
</style>
</head>
<body><div class="wrap">
<header>
<span class="eyebrow">vt350#312 · ramp swing arm · study</span>
<h1>Ramp Arm: Where the Bundle Goes</h1>
<p class="lede">The first concept of the ramp arm put a solid bar on the study's arm line. The study treats the arm as a
line, so it never asked where the bundle runs relative to a real bar. This page lays every solved position of the
bundle into the arm's own frame and shows the room it needs.</p>
</header>
<section>
<h2>What it shows</h2>
<ul>
<li><b>The concept's bar is in the bundle's way.</b> Between the roof exit and the tip, the bundle runs from Z 679
down to about Z 665 and back up to the ring at Z 670, right through the bar (Z 666–674). With the roof-exit feed, every
one of the {r['roof']['positions']} positions touches it.</li>
<li><b>The concept's bar also blocks its own tip ring.</b> The bar ends in the ring's rear face, across the bore, so
the bundle could not enter the ring. That needs no study; it is in the concept's geometry.</li>
<li><b>Sideways is no escape.</b> When the arm swings, the bundle comes in from the side: it fills a wedge 24 mm
either side of the arm, from Z 662 up to the felt, along the whole arm (the plan views).</li>
<li><b>Room is left below Z 656</b>, out to about 90 mm from the pivot, and only 2 mm under the felt. Near the tip,
the head span hangs back under the arm in some positions (the head inside the arm's reach).</li>
</ul>
</section>
<section id="loop">
<h2>The loop arm (owner, 2026-12-07)</h2>
<p>The owner asked for a loop at the tip, as on the first arms (<code>cad/studies/bowden_arms.py</code>): the bar runs
beside the bundle, and a short web joins it to a ring round the bundle. The ramp stays, so the arm still drops when it
swings.</p>
<ul>
<li><b>With a free mouth at the roof exit, nothing touches the bar.</b> An 8 x 8 bar 13–21 mm to one side, at
Z 660–668: {r['roofmouth']['candidates']['side_bar']['feed']} of {r['roofmouth']['positions']} positions touch it before
the tip, {r['roofmouth']['candidates']['side_bar']['head']} after it (closest
{r['roofmouth']['candidates']['side_bar']['closest_feed']} mm). Either side works the same
({r['roofmouth']['candidates']['side_bar_other']['feed']} on the other side).</li>
<li><b>With today's 45° clamp, it does not work:</b> {r['roof']['candidates']['side_bar']['feed']} positions touch the
bar. The clamp sends the bundle down from above, and when the arm swings it crosses the bar's side.</li>
<li><b>The loop has to fit under the felt.</b> Docked, the tip is at Z 670, 9 mm under the felt. The first arms' ring
(R 14, bore 20) would reach Z 684. A bore of 11 with a 2 mm wall reaches Z 677.5.</li>
<li><b>The bundle turns hard at the loop.</b> The swing-arm study lets the bundle bend sharply at the tip ring. Measured
here: it comes in along the arm (within {r['roofmouth']['tip_turn']['in_heading'][1]}° either side) and always leaves
in the arm's own up-down plane, because the arm points at the head. The turn is {r['roofmouth']['tip_turn']['median']}°
in the middle position, over 60° in {r['roofmouth']['tip_turn']['over_60']} positions, over 90° in
{r['roofmouth']['tip_turn']['over_90']}, and at most {r['roofmouth']['tip_turn']['max']}°: when the head is behind and
below the tip. A plain ring kinks the bundle there. To keep that turn at R 30, the loop needs a horn underneath: a
curved lip the bundle wraps down over. At the largest turn the bundle reaches about 37 mm in front of the tip and
54 mm below it.</li>
<li><b>Not checked yet:</b> the horn against the gantry and the neighbouring arms; the bundle's shape with a horn
instead of a point at the tip (the study would have to re-solve); a shorter arm, which should make the large turns
rarer.</li>
</ul>
{''.join(f'<figure><img src="ramp-arm-envelope/{fn}" alt="{fn}"><figcaption>{fn}</figcaption></figure>' for fn in r['roofmouth']['loop_pictures'])}
</section>
<section>
<h2>The three feeds, by the swing-arm study's own scores</h2>
<table><thead><tr><th>feed</th><th>walk positions touching another bundle</th><th>tightest feed bend</th>
<th>lock bend</th><th>dancer travel</th><th>leaving the roof exit</th></tr></thead><tbody>
{''.join(f"<tr><td>{f}</td><td class=num>{r[f]['study']['touching']} ({r[f]['study']['touching_pct']} %)</td>"
         f"<td class=num>R {r[f]['study']['feed_R_min']} ({r[f]['study']['feed_R_under_30']} under R 30)</td>"
         f"<td class=num>R {r[f]['study']['lock_R_min']}</td><td class=num>{r[f]['study']['travel_max']} mm</td>"
         f"<td>{r[f]['study']['exit_below_horizontal'][0]}–{r[f]['study']['exit_below_horizontal'][1]}° below horizontal, "
         f"heading {r[f]['study']['exit_heading'][0]}° to {r[f]['study']['exit_heading'][1]}°; "
         f"{r[f]['study']['exit_from_bore'][0]}–{r[f]['study']['exit_from_bore'][1]}° off the clamp's 45° bore</td></tr>"
         for f in FEEDS)}
</tbody></table>
<p>A free mouth scores as well as the 45° clamp on everything the study keeps, and loses the R 30 squeeze at the exit.
Its catch is the mouth itself: the bundle leaves in any heading the arm points, up to
{r['roofmouth']['study']['exit_from_bore'][1]}° off today's 45° bore. A bell that turns it that far at R 30 reaches
{30 * (1 - math.cos(math.radians(r['roofmouth']['study']['exit_from_bore'][1]))):.0f} mm out from the bore and
{30 * math.sin(math.radians(r['roofmouth']['study']['exit_from_bore'][1])):.0f} mm along it.</p>
</section>
<section>
<h2>Candidate arm bodies</h2>
<p>Positions whose bundle touches each body (feed span: roof exit to tip / head span: tip to head). The tip ring itself
is left out: the bundle goes through it. Positions per feed: {npos}.</p>
<table><thead><tr><th>candidate</th><th>body</th>{''.join(f'<th>{f} feed</th><th>{f} head</th>' for f in FEEDS)}</tr></thead>
<tbody>{rows}</tbody></table>
<p>Touching is not the same as failing: a bundle lying on a bar is held, not cut. But the study's bend radii (R 30 at the
roof exit) were solved with nothing in the way; a bar that lifts the bundle changes them, and the study would have to
model it to say by how much.</p>
</section>
<section>
<h2>Ways forward</h2>
<ol>
<li><b>A free mouth at the roof exit, and the bar under the tip ring</b> (<code>under_ring</code>): the feed never touches
it ({r['roofmouth']['candidates']['under_ring']['feed']} of {r['roofmouth']['positions']}, closest
{r['roofmouth']['candidates']['under_ring']['closest_feed']} mm). The head span touches its last 12 mm from below in
{r['roofmouth']['candidates']['under_ring']['head']} positions, where the head is right under the tip and the bundle
drapes over the ring's front lip. Costs: a new mouth on each roof-exit clamp (the bell above), and the arm steps down
7 mm from its root to the bar, so it prints as two pieces (a pivot block and a boom) screwed together. An active
neighbour's dropped ring passes 2.1 mm under a docked bar.</li>
<li><b>Keep the 45° clamp; a low boom</b> (<code>low_boom_short_post</code>, the bar at Z 648–656): the feed only
grazes it ({r['roof']['candidates']['low_boom_short_post']['feed']} positions, closest
{r['roof']['candidates']['low_boom_short_post']['closest_feed']} mm). But an active neighbour's ring, dropped 20 mm,
sweeps through Z 643–657 where it crosses a docked arm, right through a docked low boom.</li>
<li><b>Let the bundle lie on the arm.</b> A bar under the bundle holds it rather than cutting it. The study would have to
model the bar as a support to say what that does to the bends.</li>
</ol>
<p>Not modelled anywhere yet: one tool's bundle against another tool's arm body (the study's clash scores use the arm
lines). That check belongs in the swing-arm study once the arm has a shape.</p>
</section>
<section>
<h2>The pictures</h2>
<p>Side views count a band 5 mm either side of the arm's centre line (the concept bar's width), in the arm's frame
with the swing and tilt undone: Z is as docked. Orange: the concept arm; grey: the fixed ramp ring and top plate.</p>
{pics}
</section>
<section>
<h2>How it was made</h2>
<p><code>python3 cad/studies/ramp_arm_envelope.py</code> reads the swing-arm study's saved shapes
(<code>cad/studies/bowden_swing_arm.py</code>, config <code>{CONFIG}</code>, EI 2000, the 0.032 in music-wire spine,
each feed), turns each into the arm's frame, and lays a {2 * RB:g} mm bundle into a 1 mm grid. Scores in
<code>cad/data/ramp_arm_envelope.json</code>.</p>
</section>
</div></body></html>
"""
    open(PAGE, "w").write(html)


def main():
    res = dict(config=CONFIG, bundle_d=2 * RB, arm_z=ARM_Z, feeds={})
    for feed, fn in FEEDS.items():
        d = json.load(open(os.path.join(DATA, fn)))
        P = list(poses(d["shapes"][CONFIG]))
        st = feed_stats(d["shapes"][CONFIG])
        say(f"{feed}: study scores {st}")
        occ = occupancy(P)
        n = len(P)
        say(f"{feed}: {n} positions, occupancy done")
        cand = {}
        for c, (desc, boxes) in CANDIDATES.items():
            hit, worst = touches(P, boxes)
            cand[c] = dict(feed=hit["feed"], head=hit["head"], closest_feed=worst["feed"], closest_head=worst["head"])
            say(f"  {c:20s} feed {hit['feed']:4d} head {hit['head']:4d} of {n}; closest {worst}")
        # the free room: per r, the highest z below the bundle's band and the lowest z above it (|lat| <= BAR_HW)
        band = slice(int(-BAR_HW - L0), int(BAR_HW - L0))
        col = occ["all"][:, band, :].max(axis=1)
        free = []
        for i in range(0, SHAPE[0], 4):
            zs = np.nonzero(col[i])[0]
            r = R0 + i
            free.append(dict(r=r, lowest=(float(Z0 + zs.min() + ARM_Z) if len(zs) else None),
                             highest=(float(Z0 + zs.max() + 1 + ARM_Z) if len(zs) else None)))
        files = plots(occ, n, feed)
        tt = tip_turns(P)
        turn = dict(max=round(float(tt[:, 0].max()), 1), median=round(float(np.median(tt[:, 0])), 1),
                    over_30=int((tt[:, 0] > 30).sum()), over_60=int((tt[:, 0] > 60).sum()), over_90=int((tt[:, 0] > 90).sum()),
                    out_sideways_max=round(float(tt[:, 2].max()), 3), in_heading=[round(float(tt[:, 3].min())), round(float(tt[:, 3].max()))])
        say(f"{feed}: tip turn {turn}")
        loop = loop_plots(occ, n, feed, tt) if feed in ("roofmouth", "roof") else []
        res["feeds"][feed] = dict(positions=n, study=st, candidates=cand, band_extent=free, pictures=files, tip_turn=turn,
                                  loop_pictures=loop)
    json.dump(res, open(os.path.join(DATA, "ramp_arm_envelope.json"), "w"), indent=1)
    page(res)
    say("wrote", PAGE)
    say("OK")


if __name__ == "__main__":
    main()
